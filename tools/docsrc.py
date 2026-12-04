"""Parsing of documentation sources (shared by build.py, doctest.py, lint.py).

A source file is:

    ---
    key: value            (frontmatter)
    ---
    markdown intro...

    ## Group title          (optional, groups entries in the summary)

    @fn name                (entry header; kinds: see KINDS)
    name :: type                  signature lines, one or more
    module: Data.List             optional metadata lines (key: value)

    markdown body ...
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content")
SECTIONS = ["guides", "language", "base", "libs"]

KINDS = {
    "fn": "function",
    "method": "method",
    "class": "class",
    "type": "type",
    "ctor": "constructor",
    "syntax": "syntax",
    "ext": "extension",
    "pragma": "pragma",
    "value": "value",
}

ENTRY_RE = re.compile(r"^@(%s)\s+(\S+)\s*$" % "|".join(KINDS))
META_RE = re.compile(r"^(module|alias|deprecated|since|see|note|instances)\s*:\s*(.*)$")


class Page:
    def __init__(self, path, section):
        self.path = path
        self.section = section
        self.id = os.path.splitext(os.path.basename(path))[0]
        self.meta = {}
        self.intro = ""          # markdown before first entry/group
        self.groups = []         # list of Group
        self.entries = []        # flat list of Entry
        self.trailer_groups = [] # groups that only contain prose (no entries)

    @property
    def title(self):
        return self.meta.get("title", self.id)

    @property
    def order(self):
        try:
            return float(self.meta.get("order", "1000"))
        except ValueError:
            return 1000.0


class Group:
    def __init__(self, title, intro=""):
        self.title = title
        self.intro = intro
        self.entries = []


class Entry:
    def __init__(self, kind, name, page, line):
        self.kind = kind
        self.name = name
        self.page = page
        self.line = line
        self.signatures = []
        self.meta = {}
        self.body = ""

    @property
    def aliases(self):
        return [x.strip() for x in self.meta.get("alias", "").split(",") if x.strip()]

    @property
    def lib(self):
        return self.meta.get("module") or self.page.meta.get("module", "")

    @property
    def summary(self):
        """First sentence/paragraph of the body, used in summary tables."""
        para = []
        for ln in self.body.strip().splitlines():
            if not ln.strip():
                break
            if ln.startswith("```") or ln.startswith("|") or ln.startswith(">"):
                break
            para.append(ln.strip())
        text = " ".join(para)
        m = re.match(r"(.+?[.!?])(\s|$)", text)
        return m.group(1) if m else text


def split_frontmatter(text):
    meta = {}
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            for ln in text[4:end].splitlines():
                if ":" in ln:
                    k, v = ln.split(":", 1)
                    v = v.strip()
                    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                        v = v[1:-1]
                    meta[k.strip()] = v
            text = text[end + 4:].lstrip("\n")
    return meta, text


def parse_page(path, section):
    page = Page(path, section)
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    page.meta, text = split_frontmatter(raw)
    lines = text.splitlines()

    intro, cur_group, cur_entry = [], None, None
    buf = intro
    in_code = False
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            in_code = not in_code
            buf.append(ln)
            i += 1
            continue
        if not in_code and ln.startswith("## ") and page.section != "guides":
            if cur_entry is not None:
                cur_entry.body = "\n".join(buf)
            elif cur_group is not None:
                cur_group.intro = "\n".join(buf)
            cur_entry = None
            cur_group = Group(ln[3:].strip())
            page.groups.append(cur_group)
            buf = []
            i += 1
            continue
        m = ENTRY_RE.match(ln) if not in_code else None
        if m:
            if cur_entry is not None:
                cur_entry.body = "\n".join(buf)
            elif cur_group is not None:
                cur_group.intro = "\n".join(buf)
            if cur_group is None:
                cur_group = Group("")
                page.groups.append(cur_group)
            cur_entry = Entry(m.group(1), m.group(2), page, i + 1)
            cur_group.entries.append(cur_entry)
            page.entries.append(cur_entry)
            i += 1
            # signature + metadata lines until blank line
            while i < len(lines) and lines[i].strip():
                s = lines[i].rstrip()
                mm = META_RE.match(s)
                if mm:
                    cur_entry.meta[mm.group(1)] = mm.group(2).strip()
                else:
                    cur_entry.signatures.append(s)
                i += 1
            buf = []
            continue
        buf.append(ln)
        i += 1
    if cur_entry is not None:
        cur_entry.body = "\n".join(buf)
    elif cur_group is not None:
        cur_group.intro = "\n".join(buf)
    # Leading groups without entries are conceptual sections of the intro.
    while page.groups and not page.groups[0].entries and len(page.groups) > 1:
        g = page.groups.pop(0)
        intro.append("\n## %s\n\n%s" % (g.title, g.intro))
    page.intro = "\n".join(intro)
    # trailing "see: a, b" line in an entry body becomes metadata
    for e in page.entries:
        lines_ = e.body.rstrip().splitlines()
        while lines_ and not lines_[-1].strip():
            lines_.pop()
        if lines_ and re.match(r"^see\s*:", lines_[-1]):
            e.meta["see"] = lines_[-1].split(":", 1)[1].strip()
            lines_.pop()
            e.body = "\n".join(lines_)
    return page


def load_all():
    pages = []
    for sec in SECTIONS:
        d = os.path.join(CONTENT, sec)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".md"):
                pages.append(parse_page(os.path.join(d, fn), sec))
    return pages


# ---------------------------------------------------------------------------
# Haskell example blocks
#
# A block is optional declarations (imports, LANGUAGE pragmas, definitions)
# followed by a ghci session in Haddock style:
#
#     >>> expression
#     expected output line(s)
#
# Output runs until the next ">>>" line or a blank line.


def session_parts(src):
    """Split a block into (declarations, [(input, expected_lines)])."""
    lines = src.splitlines()
    k = 0
    while k < len(lines) and not lines[k].startswith(">>>"):
        k += 1
    decls = "\n".join(lines[:k]).rstrip()
    cases = []
    cur = None
    for ln in lines[k:]:
        if ln.startswith(">>>"):
            cur = [ln[4:] if ln[3:4] == " " else ln[3:], []]
            cases.append(cur)
        elif not ln.strip():
            cur = None
        elif cur is not None:
            cur[1].append(ln.rstrip())
        else:
            # prose-like line after a blank inside a session: treat as declaration error
            cases.append([None, [ln]])
    return decls, cases


CODE_FENCE_RE = re.compile(r"^```(\w*)\s*(.*)$")


def code_blocks(markdown):
    """Yield (lang, attrs, code, line_offset) for fenced blocks in markdown."""
    lines = markdown.splitlines()
    i = 0
    while i < len(lines):
        m = CODE_FENCE_RE.match(lines[i])
        if m and lines[i].strip() != "```":
            lang, attrs = m.group(1), m.group(2).split()
            start = i
            i += 1
            body = []
            while i < len(lines) and not lines[i].startswith("```"):
                body.append(lines[i])
                i += 1
            yield lang, attrs, "\n".join(body), start
        i += 1
