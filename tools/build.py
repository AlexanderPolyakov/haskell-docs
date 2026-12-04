#!/usr/bin/env python3
"""Build the static documentation site: content/ -> site/

Usage: python3 tools/build.py [--out site] [--strict]
"""
import html
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import docsrc  # noqa: E402
from mdlite import Renderer, esc, esc_attr  # noqa: E402

ROOT = docsrc.ROOT
SITE_TITLE = "Haskell Docs"
SITE_SUBTITLE = "GHC 9.6 · base 4.18"

SECTION_TITLES = {"guides": "Guides", "language": "Language", "base": "base", "libs": "Libraries"}

# Group display order per section; unknown groups go last in file order.
GROUP_ORDER = {
    "guides": ["", "Getting started", "Concepts", "Practice"],
    "language": ["", "Syntax", "Types", "Modules", "Extensions"],
    "base": ["", "Prelude", "Data", "Control", "Text", "Numbers", "System", "Concurrency", "Index"],
    "libs": ["", "Containers", "Text & bytes", "Monads", "Concurrency", "System", "Other"],
}

KEYWORDS = set("""
case class data default deriving do else foreign if import in infix infixl infixr
instance let module newtype of then type where qualified as hiding forall mdo rec
proc family pattern stock anyclass via
""".split())

# ---------------------------------------------------------------------------
# slugs


OP_NAMES = {"<": "lt", ">": "gt", "=": "eq", "$": "dollar", ".": "dot", "+": "plus", "-": "minus",
            "*": "star", "/": "slash", "|": "bar", "&": "amp", "!": "bang", "?": "q", ":": "colon",
            "^": "caret", "%": "pct", "@": "at", "~": "tilde", "\\": "bslash", "#": "hash"}


def slug(name):
    """Stable, readable HTML anchor for a Haskell name or operator."""
    if re.match(r"^[A-Za-z_][\w']*$", name):
        return name.replace("'", "-prime")
    if all(c in OP_NAMES for c in name):
        return "op-" + "-".join(OP_NAMES[c] for c in name)
    s = re.sub(r"[^A-Za-z0-9_-]", "-", name.replace("'", "-prime"))
    return re.sub(r"-{2,}", "-", s).strip("-") or "op"


def plain(md):
    """Markdown inline text -> plain text (search index, A-Z index)."""
    t = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", r"\2", md)
    t = re.sub(r"\[\[([^\]]+)\]\]", lambda m: m.group(1).split(":", 1)[-1] or m.group(1).rstrip(":"), t)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    t = re.sub(r"(?<![\w*])\*\*?(?![\s*])([^*]+?)(?<![\s*])\*\*?(?!\*)", r"\1", t)
    return t.replace("`", "")


def heading_slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


# ---------------------------------------------------------------------------
# site model


class Site:
    def __init__(self, pages):
        self.pages = pages
        self.by_id = {}
        for p in pages:
            if p.id in self.by_id:
                warn("duplicate page id %s" % p.id)
            self.by_id[p.id] = p
            p.url = p.id + ".html"
            p.anchor_of = {}
            seen = {}
            for e in p.entries:
                a = slug(e.name)
                if a in seen:
                    warn("%s: duplicate entry %s" % (p.id, e.name))
                    a = a + "-" + str(len(seen))
                seen[a] = e
                e.anchor = a
                e.url = p.url + "#" + a
                p.anchor_of[e.name] = a
                for al in e.aliases:
                    p.anchor_of.setdefault(al, a)
        # global entry index: name -> [entries], base first
        self.entries_by_name = {}
        self.page_by_module = {}
        for p in pages:
            for mod in [x.strip() for x in (p.meta.get("module", "") + "," + p.meta.get("also_modules", "")).split(",") if x.strip()]:
                self.page_by_module.setdefault(mod, p)
        rank = {"base": 0, "libs": 1, "language": 2, "guides": 3}
        for p in sorted(pages, key=lambda p: (rank[p.section], p.order, p.id)):
            for e in p.entries:
                for nm in [e.name] + e.aliases:
                    self.entries_by_name.setdefault(nm, []).append(e)
        self.nav = self._nav()

    def _nav(self):
        nav = {}
        for sec in docsrc.SECTIONS:
            groups = {}
            for p in self.pages:
                if p.section == sec and p.meta.get("hidden") != "true":
                    groups.setdefault(p.meta.get("group", ""), []).append(p)
            order = GROUP_ORDER.get(sec, [])
            keys = sorted(groups, key=lambda g: (order.index(g) if g in order else 99, g))
            nav[sec] = [(g, sorted(groups[g], key=lambda p: (p.order, p.title))) for g in keys]
        return nav

    def linear(self):
        seq = []
        for sec in docsrc.SECTIONS:
            for _g, ps in self.nav[sec]:
                seq.extend(ps)
        return seq

    def module_page(self, mod):
        if mod in self.page_by_module:
            return self.page_by_module[mod]
        for m, p in self.page_by_module.items():
            if m.startswith(mod + "."):
                return p
        return None

    def aliases_for(self, page):
        al = dict(DEFAULT_ALIASES)
        if page is not None:
            for imp in page.meta.get("imports", "").split(";"):
                m = re.match(r"\s*import\s+(?:qualified\s+)?([\w.]+)(?:\s+qualified)?\s+as\s+([\w.]+)", imp)
                if m:
                    al[m.group(2)] = m.group(1)
        return al

    def lookup(self, name, page):
        m = re.match(r"^((?:[A-Z][\w']*\.)+)(.+)$", name)
        if m:
            qual, base = m.group(1)[:-1], m.group(2)
            mod = self.aliases_for(page).get(qual, qual)
            p = self.module_page(mod)
            if p is not None and base in p.anchor_of:
                return [e for e in p.entries if e.name == base or base in e.aliases][0]
            return None
        if page is not None and name in page.anchor_of:
            return [e for e in page.entries if e.name == name or name in e.aliases][0]
        cands = self.entries_by_name.get(name)
        if not cands:
            return None
        if page is not None:
            linked = set(x.strip() for x in page.meta.get("links", "").split(",") if x.strip())
            for e in cands:
                if e.page.id in linked:
                    return e
        return cands[0]


DEFAULT_ALIASES = {
    "M": "Data.Map.Strict", "Map": "Data.Map.Strict", "S": "Data.Set", "Set": "Data.Set",
    "IM": "Data.IntMap.Strict", "IntMap": "Data.IntMap.Strict", "IS": "Data.IntSet",
    "Seq": "Data.Sequence", "T": "Data.Text", "TIO": "Data.Text.IO", "BS": "Data.ByteString",
    "B": "Data.ByteString", "BC": "Data.ByteString.Char8", "BL": "Data.ByteString.Lazy",
    "NE": "Data.List.NonEmpty", "L": "Data.List",
}


WARNINGS = []


def warn(msg):
    WARNINGS.append(msg)


# ---------------------------------------------------------------------------
# highlighting

SYM = r"[!#$%&*+./<=>?@\\^|~:\-]"
TOKEN_RE = re.compile(r"""
  (?P<pragma>\{-\#.*?\#-\})
| (?P<bcomment>\{-.*?-\})
| (?P<comment>--+(?!""" + SYM + r""")[^\n]*)
| (?P<string>"(?:\\.|[^"\\\n])*")
| (?P<qname>(?:[A-Z][\w']*\.)+(?:[a-z_][\w']*|""" + SYM + r"""+))
| (?P<conid>(?:[A-Z][\w']*\.)*[A-Z][\w']*)
| (?P<varid>[a-z_][\w']*)
| (?P<char>'(?:\\[^'\n]{1,8}|[^'\\\n])')
| (?P<num>0[xX][0-9a-fA-F_]+|0[bB][01_]+|0[oO][0-7_]+|\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?)
| (?P<op>""" + SYM + r"""+|`[A-Za-z_][\w'.]*`)
| (?P<punct>[()\[\],;{}])
| (?P<ws>\s+)
| (?P<other>.)
""", re.X | re.S)

RESERVED_OPS = {"=", "::", "->", "<-", "=>", "|", "\\", "@", "~", ".."}


def highlight_hs_code(code, linker=None):
    out = []
    for m in TOKEN_RE.finditer(code):
        kind, t = m.lastgroup, m.group(0)
        if kind in ("comment", "bcomment"):
            out.append('<span class="c">%s</span>' % esc(t))
        elif kind == "pragma":
            out.append('<span class="pr">%s</span>' % esc(t))
        elif kind == "string":
            out.append('<span class="s">%s</span>' % esc(t))
        elif kind == "char":
            out.append('<span class="ch">%s</span>' % esc(t))
        elif kind == "num":
            out.append('<span class="n">%s</span>' % esc(t))
        elif kind == "varid" and t in KEYWORDS:
            out.append('<span class="k">%s</span>' % esc(t))
        elif kind == "op" and t in RESERVED_OPS:
            out.append('<span class="k">%s</span>' % esc(t))
        elif kind in ("varid", "qname", "op", "conid"):
            name = t.strip("`")
            href = linker(name) if linker else None
            cls = {"conid": "t", "op": "o"}.get(kind, "i")
            if kind == "qname":
                cls = "o" if not re.search(r"\.[a-z_][\w']*$", t) else "i"
            if href:
                out.append('<a class="%s" href="%s">%s</a>' % (cls, esc_attr(href), esc(t)))
            else:
                out.append('<span class="%s">%s</span>' % (cls, esc(t)))
        elif kind == "punct":
            out.append('<span class="p">%s</span>' % esc(t))
        else:
            out.append(esc(t))
    return "".join(out)


def highlight_haskell(code, linker=None):
    """Highlight a block: declarations, then >>> inputs with their output."""
    out, buf = [], []
    after_prompt = False

    def flush():
        if buf:
            out.append(highlight_hs_code("".join(buf), linker))
            buf.clear()

    lines = code.split("\n")
    for k, ln in enumerate(lines):
        nl = "\n" if k < len(lines) - 1 else ""
        if ln.startswith(">>>"):
            flush()
            after_prompt = True
            out.append('<span class="prompt">&gt;&gt;&gt;</span>%s%s' % (highlight_hs_code(ln[3:], linker), nl))
        elif after_prompt and ln.strip():
            flush()
            cls = "res res-error" if re.match(r"^(\*\*\* Exception|error)", ln) else "res"
            out.append('<span class="%s">%s</span>%s' % (cls, esc(ln), nl))
        else:
            after_prompt = False
            buf.append(ln + nl)
    flush()
    return "".join(out)


# ---------------------------------------------------------------------------
# rendering


def rel_link(site, page, target_entry):
    if target_entry.page is page:
        return "#" + target_entry.anchor
    return target_entry.url


def make_renderer(site, page):
    def resolve(target, label):
        # [[page:name]] [[page:]] [[page]] [[page#anchor]] [[name]]
        if "#" in target and ":" not in target:
            pid, _, anchor = target.partition("#")
            p = site.by_id.get(pid) if pid else page
            if p is None:
                warn("%s: unresolved ref [[%s]]" % (page.id, target))
                return "<code>%s</code>" % esc(label or target)
            href = ("" if p is page else p.url) + "#" + anchor
            return '<a href="%s">%s</a>' % (esc_attr(href), esc(label or p.title))
        if ":" in target and target.split(":", 1)[0] in site.by_id:
            pid, name = target.split(":", 1)
            p = site.by_id[pid]
            if not name:
                return '<a href="%s">%s</a>' % (p.url, esc(label or p.title))
            if name in p.anchor_of:
                e = [x for x in p.entries if x.name == name or name in x.aliases][0]
                return '<a href="%s"><code>%s</code></a>' % (esc_attr(rel_link(site, page, e)), esc(label or name))
            warn("%s: unresolved ref [[%s]]" % (page.id, target))
            return "<code>%s</code>" % esc(label or name)
        e = site.lookup(target, page)
        if e is None and target in site.by_id:
            p = site.by_id[target]
            return '<a href="%s">%s</a>' % (p.url, esc(label or p.title))
        if e is None:
            cands = site.entries_by_name.get(target)
            if cands:
                e = cands[0]
        if e is None:
            warn("%s: unresolved ref [[%s]]" % (page.id, target))
            return "<code>%s</code>" % esc(label or target)
        return '<a href="%s"><code>%s</code></a>' % (esc_attr(rel_link(site, page, e)), esc(label or target))

    def linker(name):
        e = site.lookup(name, page)
        if e is None:
            return None
        return rel_link(site, page, e)

    def hl(code, lang, attrs):
        lang = lang or "text"
        if lang in ("haskell", "hs"):
            body = highlight_haskell(code, linker)
        else:
            body = esc(code)
        cls = "code lang-" + lang
        label = ""
        return '<div class="codeblock"><pre class="%s"><code>%s</code></pre>%s<button class="copy" type="button" aria-label="Copy code">Copy</button></div>' % (cls, body, label)

    r = Renderer(resolve_ref=resolve, highlight=hl, slugify=heading_slug)
    r.linker = linker
    return r


def render_signature(sig, linker=None):
    m = re.match(r"^(\S+|\([^)]*\))\s+::\s+(.*)$", sig, re.S)
    if m:
        return '<span class="sig-name">%s</span> <span class="sig-p">::</span> <span class="sig-type">%s</span>' % (
            esc(m.group(1)), highlight_hs_code(m.group(2), linker))
    return '<span class="sig-form">%s</span>' % highlight_hs_code(sig, linker)


def short_signature(e):
    sig = e.signatures[0] if e.signatures else e.name
    return sig if len(sig) <= 72 else sig[:70].rstrip() + "…"


def sidebar(site, current):
    tabs = []
    panels = []
    cur_sec = current.section if current is not None else "guides"
    for sec in docsrc.SECTIONS:
        active = " active" if sec == cur_sec else ""
        tabs.append('<button type="button" class="tab%s" data-tab="%s">%s</button>' % (active, sec, SECTION_TITLES[sec]))
        items = []
        for g, ps in site.nav[sec]:
            if g:
                items.append('<li class="nav-group">%s</li>' % esc(g))
            for p in ps:
                is_cur = p is current
                cls = ' class="current"' if is_cur else ""
                sub = ""
                if is_cur:
                    sub = sidebar_sub(site, p)
                label = p.meta.get("nav_title", p.title)
                items.append('<li%s><a href="%s">%s</a>%s</li>' % (cls, p.url, esc(label), sub))
        panels.append('<ul class="nav-panel%s" data-panel="%s">%s</ul>' % (active, sec, "".join(items)))
    return """
<div class="sidebar-header">
  <a class="brand" href="index.html"><span class="lambda">λ</span> %s</a>
  <span class="brand-sub">%s</span>
</div>
<div class="search"><input id="search-input" type="search" placeholder="Search docs  ( / )" autocomplete="off" spellcheck="false" aria-label="Search"></div>
<div id="search-results" class="search-results" hidden></div>
<nav class="sidebar-nav" id="sidebar-nav">
<div class="tabs" role="tablist">%s</div>
%s
</nav>""" % (SITE_TITLE, SITE_SUBTITLE, "".join(tabs), "".join(panels))


def sidebar_sub(site, p):
    lis = []
    if p.section == "guides" or not p.entries:
        for level, hid, text in getattr(p, "toc", []):
            if level == 2:
                lis.append('<li><a href="#%s">%s</a></li>' % (hid, re.sub(r"<[^>]+>", "", Renderer().inline(text))))
    else:
        if getattr(p, "toc", None):
            for level, hid, text in p.toc:
                if level == 2:
                    lis.append('<li><a href="#%s">%s</a></li>' % (hid, re.sub(r"<[^>]+>", "", Renderer().inline(text))))
        lis.append('<li><a href="#summary">Summary</a></li>')
        for g in p.groups:
            if not g.entries:
                continue
            if g.title:
                lis.append('<li class="sub-group">%s</li>' % esc(g.title))
            for e in g.entries:
                lis.append('<li class="entry"><a href="#%s">%s</a></li>' % (e.anchor, esc(e.name)))
    if not lis:
        return ""
    return '<ul class="nav-sub">%s</ul>' % "".join(lis)


def render_entry(site, page, e, r):
    sigs = e.signatures or [e.name]
    sig_html = "".join('<div class="sig">%s</div>' % render_signature(s, r.linker) for s in sigs)
    badges = ['<span class="badge kind kind-%s">%s</span>' % (e.kind, docsrc.KINDS[e.kind])]
    if e.lib:
        badges.append('<span class="badge lib">%s</span>' % esc(e.lib))
    extra = ""
    if e.meta.get("deprecated"):
        extra += '<blockquote class="callout callout-deprecated"><p class="callout-title">Deprecated</p>%s</blockquote>' % r.render(e.meta["deprecated"], collect_headings=False)
    body = r.render(e.body, heading_shift=1, collect_headings=False)
    see = ""
    if e.meta.get("see"):
        refs = [x.strip() for x in e.meta["see"].split(",") if x.strip()]
        see = '<p class="see-also"><span>See also</span> %s</p>' % ", ".join(r.resolve_ref(x, None) for x in refs)
    return """
<section class="detail" id="%s">
  <div class="detail-header">
    <a href="#%s" class="detail-link" title="Link to this %s" aria-label="Link to %s">#</a>
    <div class="sigs">%s</div>
    <div class="badges">%s</div>
  </div>
  <div class="docstring">%s%s%s</div>
</section>""" % (e.anchor, e.anchor, docsrc.KINDS[e.kind], esc_attr(e.name), sig_html, "".join(badges), extra, body, see)


def render_summary(site, page, r):
    out = ['<section id="summary" class="summary"><h2 class="section-heading"><a href="#summary" class="hover-link" aria-hidden="true">#</a>Summary</h2>']
    for g in page.groups:
        if not g.entries:
            continue
        if g.title:
            out.append('<h3 class="summary-group"><a href="#%s">%s</a></h3>' % (heading_slug(g.title), esc(g.title)))
        out.append('<div class="summary-table">')
        for e in g.entries:
            short = short_signature(e)
            dep = ' <span class="badge dep">deprecated</span>' if e.meta.get("deprecated") else ""
            kind = "" if e.kind in ("fn", "method") else ' <span class="badge kind kind-%s">%s</span>' % (e.kind, docsrc.KINDS[e.kind])
            out.append('<div class="summary-row"><div class="summary-signature"><a href="#%s">%s</a>%s%s</div><div class="summary-synopsis">%s</div></div>'
                       % (e.anchor, esc(short), kind, dep, r.inline(e.summary)))
        out.append("</div>")
    out.append("</section>")
    return "\n".join(out)


def render_page_body(site, page):
    r = make_renderer(site, page)
    parts = []
    intro_html = r.render(page.intro)
    page.toc = list(r.headings)
    if page.section == "guides" or not page.entries:
        parts.append(intro_html)
        return "\n".join(parts), r
    parts.append('<div class="moduledoc">%s</div>' % intro_html)
    parts.append(render_summary(site, page, r))
    for g in page.groups:
        gid = heading_slug(g.title) if g.title else ""
        if g.title:
            parts.append('<h2 class="section-heading group-heading" id="%s"><a href="#%s" class="hover-link" aria-hidden="true">#</a>%s</h2>' % (gid, gid, esc(g.title)))
        if g.intro.strip():
            parts.append('<div class="group-intro">%s</div>' % r.render(g.intro, heading_shift=1, collect_headings=False))
        for e in g.entries:
            parts.append(render_entry(site, page, e, r))
    return "\n".join(parts), r


PAGE_TMPL = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — {site}</title>
<meta name="description" content="{desc}">
<link rel="stylesheet" href="assets/style.css">
<script>(function(){{try{{var t=localStorage.getItem('theme');if(t==='dark'||(!t&&matchMedia('(prefers-color-scheme: dark)').matches))document.documentElement.classList.add('dark')}}catch(e){{}}}})()</script>
</head>
<body data-page="{pid}">
<div class="layout">
<aside class="sidebar" id="sidebar">{sidebar}</aside>
<main class="content" id="content">
<div class="topbar">
  <button type="button" class="icon-btn menu-btn" id="menu-btn" aria-label="Toggle sidebar">☰</button>
  <div class="crumbs">{crumbs}</div>
  <div class="top-actions">
    <a class="icon-btn" href="{src}" title="View Markdown source">Source</a>
    <button type="button" class="icon-btn" id="theme-btn" aria-label="Toggle theme" title="Toggle dark mode">◐</button>
  </div>
</div>
<article class="content-inner">
<h1>{h1}{h1_badge}</h1>
{lede}
{body}
<nav class="pager">{prev}{next}</nav>
</article>
<footer class="footer">{footer}</footer>
</main>
</div>
<script src="assets/search-index.js"></script>
<script src="assets/app.js"></script>
</body>
</html>
"""


def render_page(site, page, prev_p, next_p):
    body, r = render_page_body(site, page)
    crumbs = '<span>%s</span>' % SECTION_TITLES[page.section]
    if page.meta.get("group"):
        crumbs += ' <span class="sep">/</span> <span>%s</span>' % esc(page.meta["group"])
    h1_badge = ""
    if page.meta.get("module") and page.meta.get("module") != page.title:
        h1_badge = ' <span class="h1-lib">%s</span>' % esc(page.meta["module"])
    if page.meta.get("package"):
        h1_badge += ' <span class="h1-lib">%s</span>' % esc(page.meta["package"])
    lede = ""
    if page.meta.get("spec"):
        specs = []
        for s in page.meta["spec"].split(","):
            s = s.strip()
            m = re.match(r"\[(.+?)\]\((.+?)\)", s)
            if m:
                specs.append('<a class="ext" href="%s" rel="noopener">%s</a>' % (esc_attr(m.group(2)), esc(m.group(1))))
        if specs:
            lede = '<p class="specline">Specification: %s</p>' % " · ".join(specs)
    prev = '<a class="prev" href="%s"><span>Previous</span>%s</a>' % (prev_p.url, esc(prev_p.title)) if prev_p else "<span></span>"
    nxt = '<a class="next" href="%s"><span>Next</span>%s</a>' % (next_p.url, esc(next_p.title)) if next_p else "<span></span>"
    desc = page.meta.get("summary", "")
    sidebar_html = sidebar(site, page)
    return PAGE_TMPL.format(
        title=esc(page.title), site=SITE_TITLE, desc=esc_attr(desc), pid=esc_attr(page.id),
        sidebar=sidebar_html, crumbs=crumbs, src="md/%s.md" % page.id,
        h1=esc(page.title), h1_badge=h1_badge, lede=lede, body=body,
        prev=prev, next=nxt, footer=FOOTER)


FOOTER = 'Every example is checked with GHCi 9.6. · <a href="llms.txt">llms.txt</a> · <a href="all.html">Index A–Z</a>'

# ---------------------------------------------------------------------------
# generated pages


def load_exports():
    path = os.path.join(ROOT, "tools", "exports.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {}


def name_grid(site, names, mod_page=None):
    cells = []
    for n in names:
        e = None
        if mod_page is not None and n in mod_page.anchor_of:
            e = [x for x in mod_page.entries if x.name == n or n in x.aliases][0]
        if e is None:
            cands = site.entries_by_name.get(n)
            e = cands[0] if cands else None
        if e is not None:
            cells.append('<a href="%s"><code>%s</code></a>' % (e.url, esc(n)))
        else:
            cells.append('<span class="missing"><code>%s</code></span>' % esc(n))
    return '<div class="name-grid">' + "".join(cells) + "</div>"


def generated_pages(site):
    """Pages computed from the entry model: Prelude index, module index, A–Z."""
    gens = []
    exports = load_exports()

    if "Prelude" in exports:
        names = sorted(exports["Prelude"], key=lambda n: (not n[:1].isalpha(), n.lower()))
        lines = ["The `Prelude` module is imported implicitly into every module unless the module "
                 "imports it explicitly or enables `NoImplicitPrelude`. It re-exports names defined "
                 "in other modules of `base`. Each name below links to its entry.", "",
                 "%d names." % len(names), "", name_grid(site, names), ""]
        gens.append(("base", "prelude", {"title": "Prelude", "group": "Prelude", "order": "0",
                                         "summary": "Every name the implicit Prelude exports, linked to its entry."},
                     "\n".join(lines)))

    mods = {}
    for p in site.pages:
        if p.section not in ("base", "libs"):
            continue
        for mod in [x.strip() for x in p.meta.get("module", "").split(",") if x.strip()]:
            mods.setdefault(mod, p)
    lines = ["Every documented module, with the names it exports. Names in grey are exported by the "
             "module but documented elsewhere only under another name, or not at all.", ""]
    for sec in ("base", "libs"):
        lines.append("## %s" % ("base" if sec == "base" else "Other packages"))
        lines.append("")
        for mod in sorted(m for m, p in mods.items() if p.section == sec):
            p = mods[mod]
            names = exports.get(mod) or sorted(set(e.name for e in p.entries))
            lines.append("### [%s](%s) {#mod-%s}" % (mod, p.url, heading_slug(mod)))
            lines.append("")
            lines.append(name_grid(site, sorted(names, key=lambda n: (not n[:1].isalpha(), n.lower())), p))
            lines.append("")
    gens.append(("base", "module-index", {"title": "Module Index", "group": "Index", "order": "1",
                                      "summary": "Exports of every documented module."}, "\n".join(lines)))

    allents = sorted(((n, e) for p in site.pages for e in p.entries for n in [e.name] + e.aliases),
                     key=lambda x: (not x[0][:1].isalpha(), x[0].lower(), x[1].page.id))
    lines = ["Every documented name, A–Z. A name defined in several modules is listed once per module.", ""]
    letter = None
    rows = []
    for name, e in allents:
        c = name[:1].upper()
        c = c if c.isalpha() else "#"
        if c != letter:
            if rows:
                lines.append('<div class="az-list">' + "".join(rows) + "</div>\n")
                rows = []
            letter = c
            lines.append("## %s {#letter-%s}" % ("Operators" if c == "#" else c, "sym" if c == "#" else c.lower()))
            lines.append("")
        rows.append('<div class="az-row"><a href="%s"><code>%s</code></a><span class="az-where">%s</span><span class="az-sum">%s</span></div>'
                    % (e.url, esc(name), esc(e.lib or e.page.title), esc(plain(e.summary))))
    if rows:
        lines.append('<div class="az-list">' + "".join(rows) + "</div>\n")
    gens.append(("base", "all", {"title": "Index A–Z", "group": "Index", "order": "2",
                                  "summary": "Every documented name, alphabetically."}, "\n".join(lines)))
    return gens


def add_generated(pages):
    tmp_site = Site(pages)
    out = list(pages)
    for sec, pid, meta, body in generated_pages(tmp_site):
        p = docsrc.Page(os.path.join(ROOT, "content", sec, pid + ".md"), sec)
        p.meta = meta
        p.intro = body
        p.generated = True
        out.append(p)
    return out


def index_html(site):
    cards = []
    blurbs = {
        "guides": "The one-page tour, coming from other languages, type classes, laziness, effects and error handling.",
        "language": "Reference for Haskell syntax, declarations, types, modules and GHC language extensions.",
        "base": "Reference for the modules of the base package: Prelude, Data.*, Control.*, System.* and more.",
        "libs": "Reference for the libraries that ship with GHC: containers, text, bytestring, mtl, stm and others.",
    }
    for sec in docsrc.SECTIONS:
        links = []
        for g, ps in site.nav[sec]:
            for p in ps[:40]:
                links.append('<li><a href="%s">%s</a><span>%s</span></li>' % (p.url, esc(p.meta.get("nav_title", p.title)), esc(p.meta.get("summary", ""))))
        cards.append('<section class="home-section"><h2>%s</h2><p class="home-blurb">%s</p><ul class="home-list">%s</ul></section>'
                     % (SECTION_TITLES[sec], blurbs[sec], "".join(links)))
    page = docsrc.Page(os.path.join(ROOT, "index.md"), "guides")
    page.meta = {"title": SITE_TITLE}
    page.url = "index.html"
    page.toc = []
    body = """
<p class="home-lede">Reference documentation for Haskell as implemented by GHC 9.6: the language, the <code>base</code> library and the libraries that ship with the compiler.
It is written for engineers who already know another language and want the types, behaviour and edge cases of each function in one place.</p>
<div class="home-quick">
  <a class="btn primary" href="tour.html">Haskell in one page →</a>
  <a class="btn" href="module-index.html">Module index</a>
  <a class="btn" href="all.html">Index A–Z</a>
</div>
<div class="home-grid">%s</div>
""" % "".join(cards)
    return PAGE_TMPL.format(
        title="Home", site=SITE_TITLE, desc="Haskell reference documentation: language, base and GHC boot libraries.", pid="index",
        sidebar=sidebar(site, None), crumbs="<span>Home</span>", src="llms.txt",
        h1=SITE_TITLE, h1_badge="", lede="", body=body, prev="<span></span>", next="<span></span>", footer=FOOTER)


def search_index(site):
    idx = []
    for p in site.pages:
        idx.append({"n": p.title, "k": "page", "p": SECTION_TITLES[p.section], "u": p.url, "s": plain(p.meta.get("summary", ""))})
        for level, hid, text in getattr(p, "toc", []):
            if level == 2 and not getattr(p, "generated", False):
                idx.append({"n": re.sub(r"`", "", text), "k": "section", "p": p.title, "u": p.url + "#" + hid, "s": ""})
        for e in p.entries:
            for nm in [e.name] + e.aliases:
                idx.append({"n": nm, "k": docsrc.KINDS[e.kind], "p": p.title, "u": e.url, "s": plain(e.summary), "l": e.lib})
    return "window.SEARCH_INDEX=" + json.dumps(idx, ensure_ascii=False, separators=(",", ":")) + ";\n"


def llms_txt(site):
    lines = ["# %s" % SITE_TITLE, "", "> Reference documentation for Haskell (GHC 9.6, base and boot libraries).", ""]
    for sec in docsrc.SECTIONS:
        lines.append("## %s" % SECTION_TITLES[sec])
        lines.append("")
        for g, ps in site.nav[sec]:
            for p in ps:
                lines.append("- [%s](md/%s.md): %s" % (p.title, p.id, p.meta.get("summary", "")))
        lines.append("")
    return "\n".join(lines)


def build(out_dir, strict=False):
    pages = docsrc.load_all()
    pages = add_generated(pages)
    site = Site(pages)
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(os.path.join(out_dir, "assets"))
    os.makedirs(os.path.join(out_dir, "md"))
    for fn in os.listdir(os.path.join(ROOT, "assets")):
        shutil.copy(os.path.join(ROOT, "assets", fn), os.path.join(out_dir, "assets", fn))

    # first pass to compute TOCs (needed for sidebar sub-navigation)
    for p in site.pages:
        render_page_body(site, p)
    seq = site.linear()
    for p in site.pages:
        k = seq.index(p) if p in seq else -1
        prev_p = seq[k - 1] if k > 0 else None
        next_p = seq[k + 1] if 0 <= k < len(seq) - 1 else None
        with open(os.path.join(out_dir, p.url), "w", encoding="utf-8") as f:
            f.write(render_page(site, p, prev_p, next_p))
        src = p.path
        if os.path.exists(src):
            shutil.copy(src, os.path.join(out_dir, "md", p.id + ".md"))
        else:
            with open(os.path.join(out_dir, "md", p.id + ".md"), "w", encoding="utf-8") as f:
                f.write("# %s\n\n%s\n" % (p.title, re.sub(r"<[^>]+>", " ", p.intro)))
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_html(site))
    with open(os.path.join(out_dir, "assets", "search-index.js"), "w", encoding="utf-8") as f:
        f.write(search_index(site))
    with open(os.path.join(out_dir, "llms.txt"), "w", encoding="utf-8") as f:
        f.write(llms_txt(site))
    n_entries = sum(len(p.entries) for p in site.pages)
    print("built %d pages, %d entries -> %s" % (len(site.pages), n_entries, out_dir))
    if WARNINGS:
        seen = set()
        for w in WARNINGS:
            if w not in seen:
                print("warning:", w)
                seen.add(w)
        if strict:
            sys.exit(1)


if __name__ == "__main__":
    out = os.path.join(ROOT, "site")
    args = sys.argv[1:]
    if "--out" in args:
        out = args[args.index("--out") + 1]
    build(out, strict="--strict" in args)
