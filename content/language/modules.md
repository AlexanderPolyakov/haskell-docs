---
title: Modules and Imports
summary: Module headers, export lists, the forms of import, the implicit Prelude, the Main module, and instance visibility.
group: Modules
order: 1
links: pragmas, classes
---

A Haskell program is a set of modules. Each module is one source file that
starts with a `module` header naming it and listing what it exports, followed
by its imports and then its declarations. Module names are hierarchical,
with dot-separated components that each start with an uppercase letter, and
GHC finds the module `Data.Queue` in the file `Data/Queue.hs` under a
source directory.

```haskell no-test
module Data.Queue
  ( Queue        -- the type, without its constructor
  , empty
  , push
  , pop
  ) where

import Data.List (foldl')
import qualified Data.Sequence as Seq

newtype Queue a = Queue (Seq.Seq a)

empty :: Queue a
empty = Queue Seq.empty

push :: a -> Queue a -> Queue a
push x (Queue s) = Queue (s Seq.|> x)

pop :: Queue a -> Maybe (a, Queue a)
pop (Queue s) = case Seq.viewl s of
  Seq.EmptyL -> Nothing
  x Seq.:< rest -> Just (x, Queue rest)
```

Modules are the only unit of encapsulation in Haskell. There are no
`private` or `public` modifiers on declarations, and a name is visible
outside the module exactly when the export list includes it. Exporting a
type without its constructors makes it abstract, so other modules can only
build and inspect its values through the exported functions.

All imports come before the first declaration. Modules may not import each
other in a cycle without extra `.hs-boot` files, so most projects arrange
modules in layers. The packages a module may import from are set in the
project's cabal file (see [[tooling:]]).

GHCi accepts `import` lines at its prompt, with the same syntax as in a
module, and the examples on this page use that. The `module` header itself
only appears in files.

## Module header

@syntax module
module M.N (exports) where

Names the module and lists its exports, at the top of the file before any imports.

The name must match the file path, so `module Data.Queue` lives in
`Data/Queue.hs`. Only comments and file-header pragmas such as
`{-# LANGUAGE ... #-}` and `{-# OPTIONS_GHC ... #-}` may come before the
header. The body after `where` is laid out like any other block, and by
convention its declarations start in column 0.

```haskell no-test
{-# LANGUAGE LambdaCase #-}
-- | Haddock documentation for the module goes here.
module Geometry.Shapes (Shape (..), area) where

data Shape = Circle Double | Rect Double Double

area :: Shape -> Double
area = \case
  Circle r -> pi * r * r
  Rect w h -> w * h
```

If the header is left out, the file is treated as
`module Main (main) where`. That is common for small programs and scripts,
but every module of a library needs a header.

see: export-list, main, import

@syntax export-list
module M (x, T, T (..), T (C1, f1), class C (..), module N) where

Lists the names a module makes visible to modules that import it.

The items of an export list are listed below.

| item | exports |
|---|---|
| `f`, `(+++)` | a function, value or operator (operators in parentheses) |
| `T` | the type `T` without its constructors or field selectors, making it abstract |
| `T (..)` | the type with all its constructors and fields |
| `T (C1, f1)` | the type with only the named constructors and fields |
| `C (..)` | the class with all its methods |
| `C` | the class without its methods, which other modules can then use as a constraint but cannot implement |
| `module N` | everything that is in scope both unqualified and qualified as `N.x`, usually a re-export of an imported module |
| `module M` (the module itself) | everything the module declares |
| `pattern P` | a pattern synonym, with [[ext-syntax:PatternSynonyms]] |

Without an export list (`module M where`), every top-level declaration of
the module is exported, and none of its imports are. Instances are always
exported, whatever the list says (see [[instance-visibility]]).

```haskell no-test
module Data.Stack
  ( Stack          -- abstract: no constructor
  , empty, push, pop
  , module Data.Maybe  -- re-export so users get fromMaybe and friends
  ) where

import Data.Maybe

newtype Stack a = Stack [a]
...
```

A common pattern is a module `Foo` that re-exports a public API from
`Foo.Internal`, which exports everything for testing and for users who
accept unstable details.

see: module, import-list

@syntax main
main :: IO ()

Defines the program's entry point, the `IO` action named `main` in the module `Main`.

An executable needs a module called `Main` that exports `main`. The type is
`IO t` for any `t`, and `IO ()` is the conventional choice. The result is
discarded when the program ends. Command-line arguments and the exit code
are not part of the signature. They come from
[[system-environment:getArgs]] and [[system-exit:exitWith]]. The program
ends when `main` returns, even if other threads are still running.

```haskell no-test
module Main (main) where

import System.Environment (getArgs)

main :: IO ()
main = do
  args <- getArgs
  putStrLn ("Hello, " ++ unwords args)
```

With cabal, the file containing `Main` is named in the `main-is` field of
the executable stanza, and the file name does not have to be `Main.hs`. A
single file can be run directly with `runghc Hello.hs`. GHCi runs `main`
with `:main arg1 arg2`, or as an ordinary expression.

```haskell
main :: IO ()
main = putStrLn "hello"

>>> main
hello
```

see: module, tooling:

## Imports

@syntax import
import M

Brings every name exported by module `M` into scope, both unqualified and qualified as `M.name`.

An import is a declaration at the top of the module, after the header and
before any other declaration. Importing a module twice in different forms is
allowed and common, and the scopes add up. A name that two imported modules
export with different meanings is not an error until it is used
unqualified, and then the use is reported as ambiguous.

```haskell
import Data.Char

>>> toUpper 'a'
'A'
>>> Data.Char.isDigit '7'
True
```

```haskell
import Data.Map

>>> filter even [1, 2, 3]
error: Ambiguous occurrence 'filter'
```

Importing a whole module unqualified is convenient for small, stable
modules like `Data.Char`. For large modules, especially container modules
whose names clash with the Prelude, use an [[import-list]] or a
[[qualified]] import.

see: import-list, qualified, hiding, as

@syntax import-list
import M (x, T, T (..), C (..))

Imports only the listed names from module `M`.

The list uses the same item forms as an [[export-list]]. `T` imports the
type without its constructors, and `T (..)` imports them as well. Listing a
name that `M` does not export is an error. An empty list `import M ()`
imports no names, which is a way to import only the module's instances.

```haskell
import Data.List (sortOn, nub)
import Data.List.NonEmpty (NonEmpty (..))

>>> sortOn negate (nub [3, 1, 3, 2])
[3,2,1]
>>> 1 :| [2, 3]
1 :| [2,3]
>>> intercalate ", " ["a", "b"]
error: Variable not in scope: intercalate
```

Explicit import lists make it obvious where each name comes from, and they
protect a module from new exports added to a library later, which could
otherwise cause ambiguity errors. GHC's `-Wmissing-import-lists` flags
unqualified imports without a list, and many projects use import lists for
everything except a few common modules.

see: import, hiding

@syntax hiding
import M hiding (x, y)

Imports everything that module `M` exports except the listed names.

This is useful when one or two names clash with names from another module.
Hiding a name that `M` does not export is accepted, with a warning. The most
common use is `import Prelude hiding (...)`, which removes Prelude names so
the module can define or import its own versions.

```haskell
import Data.List hiding (insert)
import Data.Map (insert, empty)

>>> insert 1 'a' empty
fromList [(1,'a')]
>>> sort [3, 1, 2]
[1,2,3]
```

see: import, import-list, Prelude

@syntax qualified
import qualified M

Imports module `M` so that its names are only available with the qualifier, as `M.name`.

Qualified imports keep names apart. `Data.Map`, `Data.Set`, `Data.Text` and
`Data.ByteString` export functions called `filter`, `map`, `lookup` and so
on, which clash with the Prelude and with each other, so these modules are
almost always imported qualified with a short alias.

```haskell
import qualified Data.Set

>>> Data.Set.toList (Data.Set.fromList "banana")
"abn"
>>> fromList "banana"
error: Variable not in scope: fromList
```

GHC2021 also accepts the qualifier after the module name, as described
under [[qualified-post]].

see: as, qualified-post

@syntax as
import qualified M as A

Gives an imported module a shorter name to use as the qualifier.

`as` works with qualified and unqualified imports. Several imports may use
the same alias, and their names then share the qualifier. The conventional
aliases are `M` or `Map` for `Data.Map.Strict`, `S` or `Set` for `Data.Set`,
`T` for `Data.Text`, `BS` for `Data.ByteString` and `NE` for
`Data.List.NonEmpty`.

```haskell
import qualified Data.Map.Strict as Map
import Data.Map.Strict (Map)

counts :: String -> Map Char Int
counts = Map.fromListWith (+) . map (\c -> (c, 1))

>>> counts "hello"
fromList [('e',1),('h',1),('l',2),('o',1)]
>>> Map.lookup 'l' (counts "hello")
Just 2
```

The pair of imports above is a common idiom. The type is imported
unqualified, because type names rarely clash and `Map Char Int` reads better
than `Map.Map Char Int`, and the functions are imported qualified.

```haskell
import Data.Char as C

>>> C.toUpper 'a'
'A'
>>> toUpper 'a'
'A'
```

Without `qualified`, an alias adds the qualified names and the unqualified
names stay in scope, as the second example shows.

see: qualified, qualified-post

@syntax qualified-post
import M qualified as A

Writes a qualified import with the `qualified` keyword after the module name.

This form is the [[ext-syntax:ImportQualifiedPost]] extension, which is part
of GHC2021. It means the same as `import qualified M as A`, and it lines up
the module names in a block of imports.

```haskell
import Data.Map.Strict qualified as Map
import Data.Set qualified as Set

>>> Map.toList (Map.fromList [(2, 'b'), (1, 'a')])
[(1,'a'),(2,'b')]
>>> Set.member 3 (Set.fromList [1, 2, 3])
True
```

GHC's `-Wprepositive-qualified-module` warns about the older form, for
projects that standardise on this one.

see: qualified, as

@syntax Prelude
import Prelude

Is imported implicitly into every module, unless the module imports `Prelude` explicitly or turns the implicit import off.

The Prelude provides the standard types, classes and functions such as
`Maybe`, `Show`, `map` and `putStrLn` (see [[prelude:]]). Any explicit
`import Prelude ...` line replaces the implicit import, which is how a
module hides or renames Prelude names. With
[[ext-syntax:NoImplicitPrelude]], no Prelude is imported at all, which is
used by projects that ship an alternative prelude.

```haskell no-test
module Registry where

import Prelude hiding (lookup)
import Data.Map (Map, lookup)

find :: Int -> Map Int String -> Maybe String
find = lookup            -- Data.Map.lookup, because Prelude's is hidden
```

The Prelude's names are also available qualified as `Prelude.name`, which
helps when a module hides one of them and still needs it.

```haskell
>>> Prelude.lookup 1 [(1, "one")]
Just "one"
>>> Prelude.map succ "HAL"
"IBM"
```

In a module, `import qualified Prelude as P` leaves only the qualified
names, so `map` would have to be written `P.map`. GHCi keeps its own
implicit Prelude import regardless.

see: hiding, ext-syntax:NoImplicitPrelude, prelude:

## Instances

@syntax instance-visibility
import M ()

Describes which instances are in scope, namely every instance from every module imported directly or indirectly.

Instances have no names, so import and export lists cannot mention them.
An instance declared in module `A` is visible in every module that imports
`A`, and in every module that imports a module that imports `A`, whatever
the import lists say. `import M ()` imports nothing but still brings `M`'s
instances into scope.

```haskell no-test
-- Data/Pretty/Time.hs
module Data.Pretty.Time () where     -- exports no names, only instances

import Data.Pretty (Pretty (..))
import Data.Time (Day)

instance Pretty Day where
  pretty = show

-- elsewhere
import Data.Pretty.Time ()           -- needed for the instance to be visible
```

Because instances cannot be hidden, the one-instance-per-type rule applies
to the whole program, and a duplicate instance anywhere in the import graph
is an error. This is why [[classes:orphan-instance|orphan instances]] are
discouraged.

see: classes:instance, classes:orphan-instance
