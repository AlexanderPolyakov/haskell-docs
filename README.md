# Haskell Docs

Reference documentation for Haskell as implemented by GHC 9.6.7: the language,
`base` 4.18, and the libraries that ship with GHC (containers, text,
bytestring, mtl, transformers, stm, directory, filepath, process, time, array,
deepseq). Every example is a doctest run in GHCi.

The site is published at <https://alexanderpolyakov.github.io/haskell-docs/>.

```
make            # build the site into site/ (open site/index.html, no server needed)
make check      # lint, doctests, export coverage and a strict build
make serve      # build and serve on http://localhost:8000
```

Content lives in `content/` as Markdown; `STYLE.md` describes the format,
the voice rules and the page plan. The tools in `tools/` are plain Python 3
with no dependencies:

| tool | purpose |
|---|---|
| `build.py` | renders `content/` to `site/` (`--strict` fails on warnings) |
| `doctest.py` | runs every `>>>` example in GHCi and compares the output |
| `coverage.py` | checks that every export of every documented module has an entry; writes `tools/exports.json` |
| `lint.py` | voice and structure checks |

## Publishing

Every push to `master` triggers `.github/workflows/pages.yml`, which runs the
lint and a strict build and then deploys `site/` to GitHub Pages. CI does not
have GHC, so it runs neither the doctests nor the coverage check. Run
`make check` before pushing. Coverage also rewrites `tools/exports.json`,
which the build uses for the Prelude and module index pages, so commit that
file whenever it changes.
