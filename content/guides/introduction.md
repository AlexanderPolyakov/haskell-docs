---
title: Introduction
summary: Scope of these docs, how they are organised, how examples are tested, and how to read signatures.
group: Getting started
order: 1
---

These pages document Haskell as implemented by GHC 9.6.7, together with
`base` 4.18 and the libraries that ship with the compiler. They are written
for engineers who already program in another language. The guides explain
what is specific to Haskell, and the reference pages describe every exported
name of each module they cover, with its type, its behaviour on edge cases
and examples.

If you are new to Haskell, read [[tour:]] first and then
[[coming-from:]]. [[tooling:]] explains how to compile and run code.

## Scope

The docs cover one toolchain, so every type, error message and example output
is what that toolchain prints.

| component | version | notes |
|---|---|---|
| GHC | 9.6.7 | compiler and GHCi |
| default language | `GHC2021` | the default in GHCi and `ghc` when no other language is selected |
| `base` | 4.18 | the Prelude and the standard modules |

The libraries below are installed with GHC, so a program can use them
without downloading anything. With Cabal they still have to be listed in
`build-depends`.

| package | modules covered |
|---|---|
| `containers` | `Data.Map.Strict`, `Data.Set`, `Data.IntMap.Strict`, `Data.IntSet`, `Data.Sequence`, `Data.Tree`, `Data.Graph` |
| `text` | `Data.Text`, `Data.Text.IO`, `Data.Text.Encoding`, `Data.Text.Read` |
| `bytestring` | `Data.ByteString`, `Data.ByteString.Char8`, `Data.ByteString.Builder` |
| `mtl` | `Control.Monad.State`, `Control.Monad.Reader`, `Control.Monad.Writer`, `Control.Monad.Except` |
| `transformers` | `Control.Monad.Trans.Class`, `Control.Monad.IO.Class`, `Control.Monad.Trans.Maybe` |
| `stm` | `Control.Concurrent.STM` |
| `directory` | `System.Directory` |
| `filepath` | `System.FilePath` |
| `process` | `System.Process` |
| `time` | `Data.Time` |
| `array` | `Data.Array` |
| `deepseq` | `Control.DeepSeq` |

Packages from Hackage that do not ship with GHC, such as `vector`, `aeson`
or `async`, are outside the scope of these docs. GHC internals (`GHC.*`
modules) appear only where a `base` module re-exports something from them.

## Organisation

The sidebar has four sections.

- **Guides** explain ideas that cut across many modules, such as type
  classes, laziness, monads, effects, errors, strings, concurrency and the
  common idioms. The pages in *Getting started*, including this one, are for
  orientation.
- **Language** is the reference for the syntax and the type system. It
  covers lexical structure, bindings, expressions, patterns, `do` notation, data
  declarations, classes, modules, pragmas and the language extensions.
- **base** documents the modules of the `base` package, grouped by topic.
  The generated [[prelude:]] page lists every name the Prelude exports and
  links each one to its entry. [[module-index:]] lists all modules and [[all:]]
  lists every documented name.
- **Libraries** documents the boot libraries in the table above. Each page
  names the package that provides the module.

A reference page starts with an introduction that says what the module is
for, how it is usually imported and what holds for all of its functions
(strictness, complexity, which functions are partial). A table of all entries
follows, and then one entry per name, grouped by task.

## Examples

Examples are GHCi sessions. A line starting with `>>>` is input, and the
lines under it are what GHCi prints in response.

```haskell
>>> map (* 2) [1, 2, 3]
[2,4,6]
>>> :t map
map :: (a -> b) -> [a] -> [b]
>>> head []
*** Exception: Prelude.head: empty list
```

Some examples define functions first. The definitions come before the
session, and you can paste them into GHCi between `:{` and `:}`, or put
them in a file and load it with `:load`.

```haskell
double :: Int -> Int
double x = x * 2

>>> double 21
42
```

Every example on the site is run in GHCi 9.6.7 by the docs' test suite,
which checks that GHCi prints exactly the output shown on the page. When a result depends on the machine (a time, a random
number, a thread id or a memory address), the example shows a property of
the result instead of the result itself.

Each example block starts with a fresh GHCi state that has the page's usual
imports in scope. The imports are listed in the introduction of each
reference page. A few blocks contain whole modules, Cabal files or shell
commands that cannot be run in GHCi, and those are shown without output.

A compile error is shown as `error:` followed by a short description in
place of GHC's full message, which is long and changes between versions.

```haskell
>>> True + 1
error: No instance for (Num Bool)
```

## Reading signatures

Each entry starts with the name's type, written the way GHCi's `:type`
command prints it, so you can check any signature yourself.

```haskell
>>> :t foldr
foldr :: Foldable t => (a -> b -> b) -> b -> t a -> b
```

The following conventions apply to signatures and entry headers.

- Module qualifiers are removed, so a signature says `HasCallStack` where
  GHCi would print `GHC.Stack.Types.HasCallStack`.
- Operators are written in parentheses, as in `(<$>) :: Functor f => (a -> b) -> f a -> f b`.
- Functions on `Foldable` and `Traversable` keep their general types. The
  examples use lists, but the same function works on `Maybe`, `Map`, `Set`,
  `Seq` and the other instances.
- An explicit `forall` is left out unless the order of the type variables
  matters, which it does for functions that are meant to be used with type
  applications such as `@Int`.
- Type variables follow the usual conventions of the libraries, with `a`, `b`
  and `c` for arbitrary types, `f` for a functor or applicative, `m` for a
  monad, `t` for a container that is `Foldable` or `Traversable`, `k` and `v`
  for map keys and values, `e` for an exception or error type, and `s` for
  state.
- Classes show the class head, such as `class Functor f => Applicative f`,
  where the part before `=>` lists the superclasses. Data types show the
  declaration head, such as `data Maybe a = Nothing | Just a`.

Entries for container operations state their time complexity in italics,
using the variables of the signature, such as *O(log n)* for
[[Map.insert]]. Here *n* is the size of the container and *m* the size of a
second container when there is one.

A function that can throw on some inputs, such as [[head]], [[fromJust]] or
[[div]] with a zero divisor, is called *partial*. Its entry says which
inputs fail, what exception is thrown, and which total function to use
instead.

Some entries carry extra lines under the signature.

| line | meaning |
|---|---|
| module | the entry is defined in a different module from the page's, usually because the page's module re-exports it |
| since | the version of the package that added the name, given for recent additions |
| deprecated | the name is deprecated, with the replacement |
| See also | related entries, at the end of the entry |
