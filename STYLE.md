# Writing guide

Documentation for Haskell as implemented by GHC 9.6.7, for engineers who
already program in other languages. It is not a tutorial. It covers the
language, `base`, and the libraries that ship with GHC, with every exported
name of each documented module described and tested.

Each page reads like a hexdocs module page or a Rust std page: a short intro,
a summary table, then one entry per name with its type, behaviour, edge cases
and examples.

## Voice

The target is the prose of the Rust standard library docs, the Elixir guides
and module docs on hexdocs, and the Odin overview. Read a page of each before
writing. That prose is plain and a little conversational. It uses complete
sentences of varied length joined with ordinary connectives (*and*, *but*,
*so*, *because*, *which*, *if*, *when*). It does not try to be quotable.

Earlier drafts of these docs read as machine-written even with no banned words
in them. The cause was sentence rhythm, not vocabulary. The patterns below are
the ones to remove.

### Patterns to avoid

| pattern | instead of | write |
|---|---|---|
| Negation stacks | There are no loops, no statements and no mutable variables. | Haskell has no loop statements. Iteration is written with recursion or with library functions such as `map` and `foldr`. |
| Antithesis punchline ("X, not Y") | `foldl` is lazy, not strict: it builds thunks. | `foldl` does not evaluate the accumulator as it goes, so on a long list it builds a chain of thunks that is only evaluated at the end. |
| Colon reveal | Integer division comes in two flavours: `div` rounds down, `quot` rounds toward zero. | `div` rounds the quotient toward negative infinity and `quot` rounds it toward zero, so they differ when exactly one operand is negative. |
| Semicolon chains | `--` starts a line comment; `{- -}` is a block comment; `{-# #-}` is a pragma. | A list, a table, or separate sentences. |
| Verbless fragments | Stable. O(n log n). | The sort is stable and takes *O(n log n)* time. |
| Fragment openers | The whole language on one page. | This page is a condensed tour of the language. |
| "Comes in N shapes", "has three parts:" | Folds come in two shapes. | `base` provides right folds and left folds. |
| Paired-verb formulas | Comments start with `--` and run to the end of the line. | Two dashes begin a comment that continues to the end of the line. Or show it in code. |
| Tricolon adjectives | pure, lazy, and statically typed | Split into sentences that say what each property means. |
| Cute verbs and personification | the left-biased union wins; laziness bites | `union` keeps the value from the left map; an unevaluated thunk causes a space leak |
| Telegraphic imperatives | Prefer foldl'. Never use head. | In most cases `foldl'` is the better choice. / `head` throws on an empty list, so pattern matching is usually safer. |
| Stacked parallel sentences | `M` is for maps. `S` is for sets. `T` is for text. | A table or list, or one sentence: "By convention, `Data.Map` is imported as `M` or `Map`, ..." |

None of these is forbidden in isolation. A single "not" or a colon before a
list is fine. The problem is density: three in one paragraph reads as a
pattern, and readers notice.

### What to do

- Start each page or section with a sentence that has a subject and a verb and
  says what the thing is or does: "A *continuation* represents the rest of a
  computation." "`Data.Map.Strict` provides finite maps from ordered keys to values."
- Entries begin with a verb in the third person: "Returns…", "Applies…", "Throws…".
  The rest of the entry is ordinary prose.
- Address the reader as "you" where it reads naturally ("If you need a stable
  sort, use…"). Avoid "we" and "let's".
- Introduce examples plainly: "For example:", "The following example shows…",
  or a sentence that describes what the code demonstrates.
- Use lists and tables for things that are really lists (escape sequences,
  options, predicates). Do not compress a list into a semicolon chain.
- Explain consequences with "so", "which means", "because". Do not drop the
  connective and leave two bare sentences for the reader to link.
- State complexity, stability and mutation in full sentences: "This sort is
  stable." "The original list may be modified, so use the returned list."
- No filler, enthusiasm, hedging or meta-commentary ("Note that", "It is
  important to", "As you can see", "In this section we will"). No selling
  adjectives (powerful, elegant, seamless, handy). No exclamation marks or
  emoji. No closing summaries.
- Em dashes: rarely.
- Do not explain general programming concepts. Explain what is specific to
  Haskell, and compare with other languages where Haskell will surprise.
- `python3 tools/lint.py <page-id>` flags the commonest problems, including
  most of the patterns above. Passing lint is necessary, not sufficient: read
  the page aloud.

## Source format

One Markdown file per page in `content/<section>/<id>.md`. Sections are
`guides`, `language`, `base` and `libs`. The file name is the page id and the
URL (`<id>.html`).

```
---
title: Data.Maybe
summary: One line for the home page, search and llms.txt (noun phrase).
group: Data                    # sidebar group (see "Page plan")
order: 4                       # position inside the group
module: Data.Maybe             # the module(s) this page documents, comma-separated
package: containers            # libs/ pages only
imports: import Data.Maybe; import qualified Data.Map.Strict as Map
links: data-list               # pages whose entries win when resolving [[name]]
---
```

Reference pages consist of:

1. **Intro** (the "moduledoc"): what the module is for, how to import it
   (qualified or not, and the conventional alias), the data model, and facts
   that apply to every entry (strictness, complexity, what is total and what
   is partial). At most ~300 words plus examples. `##` headings before the
   first entry are sections of the intro.
2. **Groups**: a `## Heading` followed by entries. Group by task
   (Construction, Querying, Folds, Conversion…), in a sensible reading order.
3. **Entries**:

````
@fn fromMaybe
fromMaybe :: a -> Maybe a -> a

Returns the value inside a `Just`, or the default for `Nothing`.

Body: details, laziness, errors. Then examples.

```haskell
>>> fromMaybe 0 (Just 3)
3
>>> fromMaybe 0 Nothing
0
```

see: maybe, fromJust
````

- Kinds: `@fn` function or operator, `@method` class method, `@class` type
  class, `@type` data type / newtype / type synonym / type family, `@ctor`
  data constructor or pattern synonym, `@value` non-function value
  (`pi`, `stdin`), `@syntax` language construct (on `language/` pages),
  `@ext` language extension, `@pragma` pragma.
- The name after `@kind` is the name exactly as written in code, without
  parentheses for operators: `@fn <$>`, `@method >>=`.
- Signature lines follow immediately. For functions and methods, write the
  type exactly as GHCi's `:type` prints it for the module's export, operators
  in parentheses: `(<$>) :: Functor f => (a -> b) -> f a -> f b`. Do not
  specialise `Foldable` types to lists; show the real type and give list
  examples. Keep `forall` out unless it matters. For classes, write the class
  head: `class Functor f => Applicative f`. For types, the declaration head:
  `data Maybe a = Nothing | Just a`, `newtype Sum a`, `type String = [Char]`.
  For syntax, the shape: `case e of { p1 -> e1; ... }`. For extensions:
  `{-# LANGUAGE LambdaCase #-}`.
- Metadata lines may follow the signatures:
  - `module: Data.Foldable` when the entry's module differs from the page's.
  - `alias: a, b` for extra names documented by this same entry (use only for
    names that differ in one detail, like `foldl`/`foldl'` or `isJust`/`isNothing`).
  - `since: base-4.8` when a name is recent enough to matter.
  - `deprecated: text`.
- A blank line ends the header. Then the body.
- The last line of the body may be `see: a, b, c` (rendered as "See also").
- Class entries list the methods and the minimal complete definition, then
  the laws in a short list, then the important instances. Each method gets its
  own `@method` entry right after the class.
- Constructors usually live inside the type's entry; give them `@ctor` entries
  only when they need their own documentation (`Just`, `Left`, `:|`), or list
  them with `alias:` on the type entry.

Guide pages (`guides/`) are plain Markdown with `##`/`###` headings and no entries.
Language pages (`language/`) use `@syntax`, `@ext` and `@pragma` entries.

### Markdown subset

Headings, paragraphs, `-`/`1.` lists, fenced code, `inline code`, **bold**,
*italic* (use *italic* for argument names in prose), `[text](url)`, pipe tables,
and callouts:

```
> **Note:** text            (also Warning, Tip, Portability, Implementation)
```

Write complexity in italics with the variables of the signature: *O(log n)*.

### Cross references

- `[[name]]` links to the entry for that name. Resolution order: this page,
  then the pages listed in `links:`, then any page (base before libraries).
- `[[Map.insert]]`, `[[Data.Map.Strict.insert]]`, `[[T.pack]]` link through a
  module qualifier. Qualifiers can be full module names, the conventional
  aliases (`M`/`Map`, `S`/`Set`, `IM`, `IS`, `Seq`, `T`, `TIO`, `BS`, `BC`, `BL`,
  `NE`, `L`) or aliases declared in the page's `imports:`.
- `[[page-id:name]]` links to an entry on a specific page: `[[data-map:insert]]`.
- `[[page-id:]]` links to a page by id. `[[page-id#heading-slug]]` to a heading.
- `[[target|label]]` overrides the link text.
- Names in code blocks and signatures are linked automatically.
- `python3 tools/build.py` prints a warning for every reference it cannot
  resolve. References to pages that other writers have not finished are fine
  if the id is in the page plan below.

## Entry anatomy

Fixed order:

1. **Summary sentence.** One sentence, at most ~110 characters, verb first.
   It must stand alone in the summary table and search results. Do not repeat
   the name. Predicates: "Returns `True` if …". Classes: "Types whose values
   can be …" is fine for `@class`, but prefer a verb where it reads naturally.
2. **Details.** Only what the type does not already say: which argument is
   which when the type does not tell (`elem x xs`), laziness and strictness
   (in which arguments, to what depth), sharing, complexity when not obvious,
   behaviour on empty and infinite input, ordering and stability, rounding.
3. **Partiality and errors.** Say plainly when a function is partial
   (`head`, `fromJust`, `(!!)`, `div` by zero), what it throws, and what to
   use instead.
4. **Examples.** See below.
5. **Notes**: performance pitfalls, alternatives ("For random access use
   `Data.Sequence`"), differences from similarly named functions elsewhere.
6. **see:** line.

Length: median ~70 words of prose per entry. Central things (`Monad`,
`foldr`, `IORef`, `bracket`, `forkIO`, `Map.alter`) may use 250+ words and
`###` subheadings. Material longer than that belongs in a guide.

Never ship a stub. Every entry has a summary, the facts that matter, and
(for functions, methods, syntax and extensions) examples.

## Examples

Examples are doctests in Haddock style. `python3 tools/doctest.py <page-id>`
runs every ```` ```haskell ```` block in GHCi 9.6.7 (language GHC2021).

```haskell
import Data.Char (toUpper)

shout :: String -> String
shout = map toUpper

>>> shout "hi"
"HI"
>>> head []
*** Exception: Prelude.head: empty list
>>> True + 1
error: No instance for (Num Bool)
```

- A block is optional declarations followed by a session. Declarations come
  first: `import` lines, `{-# LANGUAGE ... #-}` lines, then definitions. The
  session is `>>> input` lines, each followed by the exact output GHCi prints,
  up to the next `>>>` or a blank line. An input with no output line expects
  no output.
- Output is compared line by line. If that fails, the texts are compared with
  whitespace collapsed, so long types may be wrapped. A line `...` matches any
  number of lines (use it sparingly, for long output).
- `*** Exception: message` matches an exception. GHC's `CallStack` lines are
  ignored, so do not write them.
- Output starting with `error` matches any compile error. Write
  `error: ` and a short description of the error after it; the description is
  for the reader and is not compared. Use this to show type errors that matter.
- `>>> :t expr` shows a type. `>>> :{` ... `>>> :}` (every line prefixed with
  `>>>`) is one multi-line input.
- Each block starts fresh: bindings are cleared, the imports are reset to the
  page's `imports:`, and extensions from the previous block are turned off.
  ```` ```haskell cont ```` continues the previous block.
  ```` ```haskell no-test ```` skips the block. Use it only for code that
  cannot run in GHCi (a whole module with a `module` header, a `main` that
  reads stdin, code that is meant to fail at runtime in a way that hangs, cabal
  files). Never use it to hide a failing example.
- Show values with their `Show` output. `Map` shows as `fromList [...]`,
  `Text` as `"..."`, `Double` as GHC prints it (`0.30000000000000004`).
- 2–5 examples per entry: the typical case first, then each edge case the
  text mentions (empty input, infinite input with `take`, laziness with
  `undefined`, boundaries, the partial case), then the gotcha.
- Do not print infinite or huge structures. Never evaluate anything that does
  not terminate.
- Results that depend on the machine (addresses, timings, random numbers,
  `ThreadId`s, the current time, file system state) are not shown as output.
  Show a property instead (`>>> length xs`, `>>> x > 0`).
- IO actions can be run directly in the session: `>>> readIORef r`. For files,
  use names under `/tmp/hsdocs-<page-id>-*` and clean up.

## Workflow

```
python3 tools/doctest.py <page-id>   # all examples must pass
python3 tools/lint.py <page-id>      # zero problems
python3 tools/coverage.py <Module>   # zero missing names for your modules
python3 tools/build.py               # check warnings that mention your page
```

Check every signature against GHCi before writing it:
`echo ':t Data.Map.Strict.insertWith' | ghci -v0`. For classes and types use
`:info`. For a module's exports use `:browse Module`.

Only edit your own pages. Do not edit `tools/`, `assets/` or other writers'
pages; report problems with them instead. Scratch files go in your own
subdirectory of the scratchpad, never in a shared file name.

## Page plan

Page ids are fixed so that cross-references work before pages exist. A
module listed for a page must be fully covered: every name `:browse` shows
for it is documented somewhere (coverage counts an entry anywhere that
documents the same entity, so `Data.List` re-exports of `Foldable` methods
are covered by the `data-foldable` page and need no second entry; mention
them in the intro instead).

### Guides (`content/guides/`)

| id | title | group |
|---|---|---|
| introduction | Introduction | Getting started |
| tour | Haskell in One Page | Getting started |
| coming-from | Coming from Other Languages | Getting started |
| tooling | GHC, GHCi and Cabal | Getting started |
| type-classes | Type Classes | Concepts |
| laziness | Laziness and Strictness | Concepts |
| monads | Functor, Applicative and Monad | Concepts |
| effects | IO and Monad Transformers | Concepts |
| errors | Errors and Exceptions | Practice |
| strings | String, Text and ByteString | Practice |
| concurrency | Concurrency | Practice |
| idioms | Idioms and Conventions | Practice |

### Language reference (`content/language/`)

| id | title | group | contents |
|---|---|---|---|
| lexical | Lexical Structure | Syntax | comments, identifiers and operators, literals (numeric, char, string, escapes), layout rule, reserved words |
| bindings | Functions and Bindings | Syntax | function definitions and equations, type signatures, guards, `where`, `let`, operator definitions, fixity declarations (`infixl`/`infixr`/`infix`), pattern bindings, local definitions |
| expressions | Expressions | Syntax | application, operators and sections, negation, lambda, `if`, `case`, `let`…`in`, type annotations, list literals, arithmetic sequences, list comprehensions, tuples, `where` vs `let` |
| patterns | Patterns | Syntax | variable, wildcard, literal, constructor, tuple and list patterns, as-patterns `@`, lazy `~`, bang `!`, nested patterns, pattern guards, irrefutability, exhaustiveness warnings |
| do-notation | do Notation | Syntax | `do`, `<-`, `let` in `do`, desugaring to `>>=`, pattern-match failure and `MonadFail`, `mdo`/`rec` |
| data-types | Data Declarations | Types | `data`, `newtype`, `type`, records (fields, construction, update, selectors), strictness annotations, `deriving` clauses, existential and GADT syntax pointers |
| classes | Classes and Instances | Types | `class`, `instance`, superclasses, default methods, `MINIMAL`, deriving strategies (stock, newtype, anyclass, via), standalone deriving, overlapping instances, orphan instances |
| types | Types and Kinds | Types | type syntax, type variables and polymorphism, constraints, `forall`, kinds (`Type`, `Constraint`), type applications `@`, typed holes, defaulting rules, type equality `~` |
| modules | Modules and Imports | Modules | `module` header, export lists, `import` forms (`qualified`, `as`, `hiding`, post-positive `qualified`), implicit Prelude, `Main` and `main`, instance visibility |
| pragmas | Pragmas | Modules | `LANGUAGE`, `OPTIONS_GHC`, `INLINE`, `NOINLINE`, `INLINABLE`, `SPECIALIZE`, `UNPACK`, `MINIMAL`, `COMPLETE`, `OVERLAPPING`/`OVERLAPPABLE`/`OVERLAPS`/`INCOHERENT`, `DEPRECATED`, `WARNING` |
| extensions | Language Extensions | Extensions | how to enable, `GHC2021` and `Haskell2010`, table of what GHC2021 turns on, pointers to the three pages below |
| ext-syntax | Syntax Extensions | Extensions | LambdaCase, MultiWayIf, TupleSections, BlockArguments, OverloadedStrings, OverloadedLists, NumericUnderscores, BinaryLiterals, NegativeLiterals, LexicalNegation, ViewPatterns, PatternSynonyms, BangPatterns, Strict, StrictData, ApplicativeDo, RecursiveDo, ParallelListComp, MonadComprehensions, Arrows (brief), TemplateHaskell (brief), QuasiQuotes (brief), ImportQualifiedPost, PackageImports, NoImplicitPrelude, RebindableSyntax, EmptyCase, PostfixOperators |
| ext-types | Type System Extensions | Extensions | ScopedTypeVariables, TypeApplications, RankNTypes, GADTs, ExistentialQuantification, KindSignatures, DataKinds, PolyKinds, TypeFamilies, TypeFamilyDependencies, MultiParamTypeClasses, FunctionalDependencies, FlexibleInstances, FlexibleContexts, UndecidableInstances, ConstraintKinds, TypeOperators, DefaultSignatures, InstanceSigs, PartialTypeSignatures, NamedWildCards, ImplicitParams, QuantifiedConstraints, StandaloneKindSignatures, AllowAmbiguousTypes |
| ext-records-deriving | Records and Deriving Extensions | Extensions | RecordWildCards, NamedFieldPuns, DuplicateRecordFields, OverloadedRecordDot, NoFieldSelectors, DisambiguateRecordFields, DeriveFunctor, DeriveFoldable, DeriveTraversable, DeriveGeneric, DeriveAnyClass, DeriveDataTypeable, DeriveLift, GeneralizedNewtypeDeriving, DerivingStrategies, DerivingVia, StandaloneDeriving, EmptyDataDeriving |

### base (`content/base/`)

`prelude` (every Prelude export, linked), `modules` (Module Index) and `all`
(Index A–Z) are generated.

| id | title | group | module(s) |
|---|---|---|---|
| prelude-core | Core Prelude Functions | Prelude | Prelude: `seq`, `$!`, `error`, `errorWithoutStackTrace`, `undefined`, `asTypeOf`, `until`, `Bounded` and `Enum` (class and methods), `Show`-free leftovers not owned by any page below |
| numeric | Numbers | Numbers | Prelude numeric types and classes: `Int`, `Integer`, `Word`, `Double`, `Float`, `Rational`, `Num`, `Real`, `Integral`, `Fractional`, `Floating`, `RealFrac`, `RealFloat` and all their methods, `fromIntegral`, `realToFrac`, `gcd`, `lcm`, `^`, `^^`, `even`, `odd`, `subtract` |
| data-ratio | Data.Ratio | Numbers | Data.Ratio |
| data-complex | Data.Complex | Numbers | Data.Complex |
| numeric-module | Numeric | Numbers | Numeric |
| data-fixed | Data.Fixed | Numbers | Data.Fixed |
| data-bits | Data.Bits | Numbers | Data.Bits |
| data-word-int | Data.Word and Data.Int | Numbers | Data.Word, Data.Int |
| data-list | Data.List | Data | Data.List (the Foldable methods are on data-foldable) |
| data-list-nonempty | Data.List.NonEmpty | Data | Data.List.NonEmpty |
| data-char | Data.Char | Data | Data.Char |
| data-string | Data.String | Data | Data.String |
| data-maybe | Data.Maybe | Data | Data.Maybe (model page, written first) |
| data-either | Data.Either | Data | Data.Either |
| data-tuple | Data.Tuple | Data | Data.Tuple |
| data-bool | Data.Bool | Data | Data.Bool |
| data-function | Data.Function | Data | Data.Function |
| data-ord | Data.Eq and Data.Ord | Data | Data.Eq, Data.Ord |
| data-foldable | Data.Foldable | Data | Data.Foldable |
| data-traversable | Data.Traversable | Data | Data.Traversable |
| data-monoid | Data.Monoid | Data | Data.Monoid |
| data-semigroup | Data.Semigroup | Data | Data.Semigroup |
| data-functor | Data.Functor | Control | Data.Functor, Data.Functor.Identity, Data.Functor.Const, Data.Functor.Compose |
| data-bifunctor | Data.Bifunctor | Data | Data.Bifunctor |
| data-proxy-void | Proxy, Void, Coerce and Kind | Data | Data.Proxy, Data.Void, Data.Coerce, Data.Kind |
| data-ioref | Data.IORef | Data | Data.IORef |
| control-monad-st | Control.Monad.ST and Data.STRef | Data | Control.Monad.ST, Data.STRef |
| control-applicative | Control.Applicative | Control | Control.Applicative |
| control-monad | Control.Monad | Control | Control.Monad, Control.Monad.Fail, Control.Monad.Fix, Control.Monad.Zip |
| control-exception | Control.Exception | Control | Control.Exception |
| text-show | Text.Show | Text | Text.Show |
| text-read | Text.Read | Text | Text.Read |
| text-printf | Text.Printf | Text | Text.Printf |
| system-io | System.IO | System | System.IO |
| system-io-error | System.IO.Error | System | System.IO.Error |
| system-environment | System.Environment | System | System.Environment |
| system-exit | System.Exit | System | System.Exit |
| system-timeout | System.Timeout | System | System.Timeout |
| debug-trace | Debug.Trace | System | Debug.Trace |
| control-concurrent | Control.Concurrent | Concurrency | Control.Concurrent |
| control-concurrent-mvar | Control.Concurrent.MVar | Concurrency | Control.Concurrent.MVar |
| control-concurrent-chan | Control.Concurrent.Chan | Concurrency | Control.Concurrent.Chan, Control.Concurrent.QSem, Control.Concurrent.QSemN |

### Libraries (`content/libs/`)

Each page sets `package:` and says in its intro which package provides it
and that it ships with GHC.

| id | title | group | package | module(s) |
|---|---|---|---|---|
| data-map | Data.Map.Strict | Containers | containers | Data.Map.Strict (also_modules: Data.Map) |
| data-set | Data.Set | Containers | containers | Data.Set |
| data-intmap | Data.IntMap.Strict | Containers | containers | Data.IntMap.Strict |
| data-intset | Data.IntSet | Containers | containers | Data.IntSet |
| data-sequence | Data.Sequence | Containers | containers | Data.Sequence |
| data-tree-graph | Data.Tree and Data.Graph | Containers | containers | Data.Tree, Data.Graph |
| data-text | Data.Text | Text & bytes | text | Data.Text |
| data-text-io | Data.Text.IO and Encoding | Text & bytes | text | Data.Text.IO, Data.Text.Encoding, Data.Text.Read |
| data-bytestring | Data.ByteString | Text & bytes | bytestring | Data.ByteString |
| data-bytestring-char8 | Data.ByteString.Char8 | Text & bytes | bytestring | Data.ByteString.Char8 |
| data-bytestring-builder | Data.ByteString.Builder | Text & bytes | bytestring | Data.ByteString.Builder |
| control-monad-state | Control.Monad.State | Monads | mtl | Control.Monad.State |
| control-monad-reader | Control.Monad.Reader | Monads | mtl | Control.Monad.Reader |
| control-monad-writer | Control.Monad.Writer | Monads | mtl | Control.Monad.Writer |
| control-monad-except | Control.Monad.Except | Monads | mtl | Control.Monad.Except |
| monad-transformers | Transformers Basics | Monads | transformers | Control.Monad.Trans.Class, Control.Monad.IO.Class, Control.Monad.Trans.Maybe |
| control-concurrent-stm | Control.Concurrent.STM | Concurrency | stm | Control.Concurrent.STM |
| system-directory | System.Directory | System | directory | System.Directory |
| system-filepath | System.FilePath | System | filepath | System.FilePath |
| system-process | System.Process | System | process | System.Process |
| data-time | Data.Time | System | time | Data.Time |
| data-array | Data.Array | Other | array | Data.Array |
| control-deepseq | Control.DeepSeq | Other | deepseq | Control.DeepSeq |
