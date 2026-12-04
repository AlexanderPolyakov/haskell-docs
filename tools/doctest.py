#!/usr/bin/env python3
"""Run the examples in content/ under GHCi.

Every ```haskell block is a test unless its fence line says `no-test`.
A block is optional declarations followed by a Haddock-style session:

    import Data.Char (toUpper)          -- imports run as-is
    {-# LANGUAGE LambdaCase #-}         -- becomes :set -XLambdaCase
    shout :: String -> String           -- the rest is loaded with :{ :}
    shout = map toUpper

    >>> shout "hi"                      -- input
    "HI"                                -- expected output, up to a blank line or the next >>>

Expected output rules:
  * Lines are compared after trimming trailing space. If that fails, the
    whitespace-collapsed texts are compared, so long types may be wrapped.
  * A line `...` matches any number of lines.
  * `*** Exception: msg` matches an exception; the CallStack lines GHC adds
    are ignored.
  * Output starting with `error` matches any GHCi compile error. Text after
    the word is documentation and is not compared.
  * `>>> :{` ... `>>> :}` is one multi-line input.

Each page runs in one GHCi process. Before each block the bindings are
cleared (:load), the import context is reset to the page's `imports:`
frontmatter (semicolon-separated import lines), and extensions enabled by the
previous block are turned off. A block whose fence says `cont` keeps the
previous block's state.

Usage: python3 tools/doctest.py [files or page ids ...] [-j N] [-v]
"""
import concurrent.futures as cf
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import docsrc  # noqa: E402

GHCI = ["ghci", "-v0", "-ignore-dot-ghci"]
MARK = "<<<DOCTEST %d>>>"
TIMEOUT = 180  # seconds per page
MARK_RE = re.compile(r"<<<DOCTEST (\d+)>>>$")
LANG_RE = re.compile(r"^\{-#\s*LANGUAGE\s+(.*?)\s*#-\}\s*$")
CALLSTACK_RE = re.compile(r"^(CallStack \(from|HasCallStack backtrace:)")


def page_imports(meta):
    return [x.strip() for x in meta.get("imports", "").split(";") if x.strip()]


def blocks_for_file(path):
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    meta, _ = docsrc.split_frontmatter(raw)
    rel = os.path.relpath(path, docsrc.ROOT)
    blocks = []
    for lang, attrs, code, line in docsrc.code_blocks(raw):
        if lang not in ("haskell", "hs") or "no-test" in attrs:
            continue
        decls, cases = docsrc.session_parts(code)
        where = "%s:%d" % (rel, line + 1)
        steps = []  # (kind, payload lines, expected lines, where)
        imports, exts, body = [], [], []
        for ln in decls.splitlines():
            m = LANG_RE.match(ln)
            if m:
                exts += [x.strip() for x in m.group(1).split(",") if x.strip()]
            elif ln.startswith("import ") and not "".join(body).strip():
                imports.append(ln)
            else:
                body.append(ln)
        if exts:
            steps.append(("decl", [":set " + " ".join("-X" + e for e in exts)], [], where))
        for imp in imports:
            steps.append(("decl", [imp], [], where))
        if "\n".join(body).strip():
            steps.append(("decl", [":{"] + body + [":}"], [], where))
        pending = None
        for inp, exp in cases:
            if inp is None:
                steps.append(("bad", [], exp, where))
            elif pending is not None:
                pending.append(inp)
                if inp.strip() == ":}":
                    steps.append(("eval", pending, exp, where))
                    pending = None
            elif inp.strip() == ":{":
                pending = [inp]
            else:
                steps.append(("eval", [inp], exp, where))
        if pending is not None:
            steps.append(("bad", [], ["unclosed >>> :{"], where))
        blocks.append({"where": where, "cont": "cont" in attrs, "steps": steps, "exts": exts,
                       "imports": page_imports(meta)})
    return blocks


def segments_for(blocks):
    """Split the page into GHCi runs. A block that follows one which changed
    extensions or flags starts a fresh GHCi, because turning an extension off
    again does not restore GHC2021's defaults or undo implied extensions."""
    segs, steps = [], []
    lines, dirty = None, False
    for b in blocks:
        changes = bool(b["exts"]) or any(st[0] != "bad" and st[1] and st[1][0].lstrip().startswith(":set")
                                         for st in b["steps"])
        if not b["cont"]:
            if lines is None or dirty:
                if lines is not None:
                    segs.append(lines)
                # A GHCi macro prints the markers, so GHCi's `it` is left alone.
                lines = [':def doctestmark (\\s -> Prelude.putStrLn s Prelude.>> Prelude.return "")']
                dirty = False
            else:
                lines += [":load", ":module Prelude"]
            lines += b["imports"]
        dirty = dirty or changes
        for st in b["steps"]:
            steps.append(st)
            if st[0] == "bad":
                continue
            lines.extend(st[1])
            lines.append(":doctestmark " + MARK % (len(steps) - 1))
    if lines is not None:
        segs.append(lines)
    return ["\n".join(x) + "\n" for x in segs], steps


def clean(lines):
    out = []
    skipping = False
    for ln in lines:
        if CALLSTACK_RE.match(ln):
            skipping = True
            continue
        if skipping and ln.startswith("  "):
            continue
        skipping = False
        out.append(ln.rstrip())
    while out and not out[0].strip():
        out.pop(0)
    while out and not out[-1].strip():
        out.pop()
    return out


def match_lines(exp, act):
    """Exact line match with `...` wildcards."""
    if not exp:
        return not act
    if exp[0].strip() == "...":
        return any(match_lines(exp[1:], act[k:]) for k in range(len(act) + 1))
    return bool(act) and exp[0] == act[0] and match_lines(exp[1:], act[1:])


def collapse(lines):
    return " ".join(" ".join(lines).split())


def check(exp, act):
    exp = [e.rstrip() for e in exp]
    if exp and exp[0].startswith("error"):
        return any("error" in a for a in act)
    if match_lines(exp, act):
        return True
    return "..." not in [e.strip() for e in exp] and collapse(exp) == collapse(act)


def run_file(path):
    blocks = blocks_for_file(path)
    rel = os.path.relpath(path, docsrc.ROOT)
    if not blocks:
        return rel, 0, 0, ""
    scripts, steps = segments_for(blocks)
    timed_out = False
    outs = []
    for script in scripts:
        proc = subprocess.Popen(GHCI, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, cwd=os.path.dirname(path))
        try:
            out, _ = proc.communicate(script, timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            proc.kill()
            out, _ = proc.communicate()
            timed_out = True
        outs.append(out)
        if timed_out:
            break
    chunks, cur = {}, []
    for ln in "\n".join(outs).splitlines():
        m = MARK_RE.search(ln)
        if m:
            pre = ln[:m.start()]
            if pre:
                cur.append(pre)
            chunks[int(m.group(1))] = cur
            cur = []
        else:
            cur.append(ln)
    passed = failed = 0
    report = []
    for k, (kind, payload, exp, where) in enumerate(steps):
        if kind == "bad":
            failed += 1
            report.append("FAIL %s: line after a blank line in a session: %r" % (where, exp[0]))
            continue
        act = clean(chunks.get(k, ["<no output: GHCi stopped before this step>"] + cur[-20:]))
        if check(exp, act):
            passed += 1
        else:
            failed += 1
            shown = "\n      ".join(payload[:14])
            report.append("FAIL %s\n   in: %s\n  exp: %s\n  got: %s" % (
                where, shown, "\n       ".join(exp) or "(no output)",
                "\n       ".join(act[:25]) or "(no output)"))
    if timed_out:
        k = len(chunks)
        where = steps[k][3] if k < len(steps) else rel
        shown = steps[k][1][0] if k < len(steps) and steps[k][1] else "?"
        report.append("FAIL %s: TIMEOUT after %ds in step: %s (later steps not run)" % (where, TIMEOUT, shown))
    return rel, passed, failed, "\n".join(report)


def main(argv):
    verbose = "-v" in argv
    jobs = 8
    if "-j" in argv:
        jobs = int(argv[argv.index("-j") + 1])
    targets = [a for a in argv if not a.startswith("-") and not a.isdigit()]
    files = []
    if targets:
        for t in targets:
            if os.path.exists(t):
                files.append(os.path.abspath(t))
            else:
                for sec in docsrc.SECTIONS:
                    cand = os.path.join(docsrc.CONTENT, sec, t + ".md")
                    if os.path.exists(cand):
                        files.append(cand)
    else:
        for sec in docsrc.SECTIONS:
            d = os.path.join(docsrc.CONTENT, sec)
            if os.path.isdir(d):
                files += [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith(".md")]
    tp = tf = 0
    with cf.ThreadPoolExecutor(jobs) as ex:
        for rel, passed, failed, report in ex.map(run_file, files):
            tp += passed
            tf += failed
            if failed or verbose:
                print("%-40s passed %4d  failed %d" % (rel, passed, failed))
            if report:
                print(report)
    print("TOTAL passed %d failed %d" % (tp, tf))
    return 1 if tf else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
