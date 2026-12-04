#!/usr/bin/env python3
"""Compare documented entries against what GHC says each module exports.

For every module named in a page's `module:` frontmatter (plus Prelude), asks
GHCi for the export list (:browse) and for where each export is defined (:info).
An export is covered when some entry documents the same entity: the same name
with the same defining module, wherever the entry lives.

Writes tools/exports.json (module -> exported names), which build.py uses for
the Prelude and Module Index pages.

Usage: python3 tools/coverage.py [-v] [module ...]
"""
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import docsrc  # noqa: E402

GHCI = ["ghci", "-v0", "-ignore-dot-ghci"]
SYM = r"[!#$%&*+./<=>?@\\^|~:-]"
QUAL = re.compile(r"(?:\b[a-z][\w-]*-[\d.]+:)?\b(?:[A-Z][\w']*\.)+(?=[a-z_(A-Z]|[!#$%&*+/<=>?@\\^|~:-])")

# Exports that are deliberately not documented, per module.
IGNORE = {}


def ghci(script):
    p = subprocess.run(GHCI, input=script, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, timeout=1800)
    return p.stdout


def unqual(s):
    # strip module qualifiers repeatedly (A.B.c -> c)
    prev = None
    while prev != s:
        prev = s
        s = QUAL.sub("", s)
    return s


def split_alts(rhs):
    depth, alt, alts = 0, [], []
    for ch in rhs:
        if ch in "({[":
            depth += 1
        elif ch in ")}]":
            depth -= 1
        if ch == "|" and depth == 0 and (not alt or alt[-1] == " "):
            alts.append("".join(alt))
            alt = []
        else:
            alt.append(ch)
    alts.append("".join(alt))
    return alts


def parse_browse(text):
    """Names declared by a :browse listing: values, types, classes, methods, constructors, fields."""
    decls = []
    for ln in text.splitlines():
        if not ln.strip():
            continue
        if not ln.startswith(" ") or not decls:
            decls.append([ln])
        else:
            decls[-1].append(ln)
    names = []
    for d in decls:
        d = [unqual(x) for x in d]
        head = d[0]
        full = " ".join(x.strip() for x in d)
        if head.startswith("type role") or head.startswith("{-#"):
            continue
        m = re.match(r"^\((%s+)\)\s*(::|$)" % SYM, full) or re.match(r"^([a-z_][\w']*#*)\s*(::|$)", full)
        if m:
            names.append(m.group(1))
            continue
        if head.startswith("pattern "):
            for n in re.split(r",\s*", full[8:].split("::")[0]):
                names.append(n.strip().strip("()"))
            continue
        m = re.match(r"^type\s+(?:family\s+|data\s+)?(?:\((%s+)\)|([A-Z][\w']*))" % SYM, full)
        if m:
            names.append(m.group(1) or m.group(2))
            continue
        m = re.match(r"^(?:data|newtype)\s+(?:family\s+|instance\s+)?(?:\(.*?\)\s*=>\s*|[A-Z][\w']* \w+ =>\s*)?(?:\((%s+)\)|([A-Z][\w']*))" % SYM, full)
        if m:
            names.append(m.group(1) or m.group(2))
            if " = " in full or full.rstrip().endswith("="):
                rhs = full.split(" = ", 1)[1] if " = " in full else ""
                for a in split_alts(rhs):
                    a = a.strip()
                    a = re.sub(r"^forall [^.]*\.\s*", "", a)
                    if "=>" in a.split("{")[0]:
                        a = a.split("=>", 1)[1].strip()
                    mm = re.match(r"^(?:\((:%s*)\)|([A-Z][\w']*))" % SYM, a)
                    if mm:
                        names.append(mm.group(1) or mm.group(2))
                    else:
                        mm = re.search(r"\s(:%s*)\s" % SYM, " " + a + " ")
                        if mm:
                            names.append(mm.group(1))
                    for f in re.findall(r"[{,]\s*([a-z_][\w']*)\s*::", a):
                        names.append(f)
            continue
        m = re.match(r"^class\s+(?:.*=>\s*)?([A-Z][\w']*)", full.split(" where")[0] + " ")
        if m:
            names.append(m.group(1))
            for ln in d[1:]:
                mm = re.match(r"^  (?:\((%s+)\)|([a-z_][\w']*))\s*::" % SYM, ln)
                if mm:
                    names.append(mm.group(1) or mm.group(2))
                mm = re.match(r"^  (?:type|data)\s+(?:family\s+)?([A-Z][\w']*)", ln)
                if mm:
                    names.append(mm.group(1))
            continue
    seen, out = set(), []
    for n in names:
        if n and n not in seen:
            seen.add(n)
            out.append(n)
    return out


def ref(alias, name):
    return "%s.%s" % (alias, name) if re.match(r"^[A-Za-z_]", name) else "(%s.%s)" % (alias, name)


def defined_in(pairs):
    """[(module, name)] -> {(module, name): 'DefiningModule' or None}"""
    mods = sorted(set(m for m, _ in pairs))
    alias = {m: "Q%d" % i for i, m in enumerate(mods)}
    lines = [":set -XMagicHash"] + ["import qualified %s as %s" % (m, alias[m]) for m in mods]
    for k, (m, n) in enumerate(pairs):
        lines.append('Prelude.putStrLn "<<<%d>>>"' % k)
        lines.append(":info %s" % ref(alias[m], n))
    lines.append('Prelude.putStrLn "<<<END>>>"')
    out = ghci("\n".join(lines) + "\n")
    res, cur, k = {}, [], None
    for ln in out.splitlines():
        mm = re.match(r"^<<<(\d+|END)>>>$", ln)
        if mm:
            if k is not None:
                txt = "\n".join(cur)
                d = re.search(r"-- Defined (?:in|at) ‘([^’]+)’", txt)
                res[pairs[k]] = d.group(1) if d else None
            k = None if mm.group(1) == "END" else int(mm.group(1))
            cur = []
        else:
            cur.append(ln)
    return res


def module_list(pages):
    mods = set(["Prelude"])
    for p in pages:
        for mod in [x.strip() for x in p.meta.get("module", "").split(",") if x.strip()]:
            mods.add(mod)
    return sorted(mods)


def browse(mods):
    script = []
    for m in mods:
        script += ['Prelude.putStrLn "<<<MOD %s>>>"' % m, ":browse %s" % m]
    script.append('Prelude.putStrLn "<<<MOD END>>>"')
    out = ghci("\n".join(script) + "\n")
    exports, cur, buf = {}, None, []
    for ln in out.splitlines():
        mm = re.match(r"^<<<MOD (\S+)>>>$", ln)
        if mm:
            if cur:
                exports[cur] = parse_browse("\n".join(buf))
            cur, buf = mm.group(1), []
            if cur == "END":
                cur = None
        else:
            buf.append(ln)
    return exports


def write_exports(exports):
    path = os.path.join(docsrc.ROOT, "tools", "exports.json")
    tmp = "%s.%d" % (path, os.getpid())
    with open(tmp, "w") as f:
        json.dump(exports, f, indent=0, sort_keys=True)
    os.replace(tmp, path)


def main(argv):
    verbose = "-v" in argv
    only = [a for a in argv if not a.startswith("-")]
    pages = docsrc.load_all()
    mods = module_list(pages)
    exports = browse(mods)
    write_exports(exports)

    # each documented name, with the modules it may come from (the entry's
    # module: line, else every module of its page)
    doc_names = []
    for p in pages:
        for e in p.entries:
            mods_ = [x.strip() for x in (e.meta.get("module") or p.meta.get("module", "")).split(",") if x.strip()]
            if mods_ and e.kind not in ("syntax", "ext", "pragma"):
                for n in [e.name] + e.aliases:
                    doc_names.append((mods_, n))
    doc_pairs = [(m, n) for ms, n in doc_names for m in ms]
    exp_pairs = [(m, n) for m in mods for n in exports.get(m, [])]
    ident = defined_in(sorted(set(doc_pairs + exp_pairs)))
    # :browse prints whole data declarations; constructors that are not really
    # exported (Char's C#, Integer's IS, ...) do not resolve and are dropped.
    exports = {m: [n for n in ns if ident.get((m, n))] for m, ns in exports.items()}
    write_exports(exports)
    documented, bad = set(), []
    for ms, n in doc_names:
        ds = [ident.get((m, n)) for m in ms if ident.get((m, n))]
        if not ds:
            bad.append("%s.%s" % ("|".join(ms), n))
        for d in ds:
            documented.add((d, n))
    total = 0
    for m in mods:
        if only and m not in only:
            continue
        names = exports.get(m, [])
        missing = [n for n in names if (ident.get((m, n)), n) not in documented and n not in IGNORE.get(m, ())]
        total += len(missing)
        if missing or verbose:
            print("%-34s %4d exports  %4d missing" % (m, len(names), len(missing)))
            if missing:
                print("    " + " ".join(missing))
    if bad:
        print("entries GHCi cannot find in their module (%d):\n    %s" % (len(bad), " ".join(bad)))
    print("total missing: %d" % total)
    return 1 if total or bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
