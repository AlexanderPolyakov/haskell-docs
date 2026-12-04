---
title: Pragmas
summary: Compiler directives written as {-# ... #-}, for extensions, flags, inlining, specialisation, unpacking, class and pattern checks, and deprecation.
group: Modules
order: 2
links: classes, data-types, modules
---

A *pragma* is an instruction to the compiler written inside `{-#` and `#-}`.
It looks like a block comment, and a compiler that does not recognise a
pragma ignores it (GHC warns about unknown pragma names with
`-Wunrecognised-pragmas`, which is on by default). Pragma names are written
in uppercase by convention, though GHC accepts any case.

Pragmas fall into two groups by position:

- File-header pragmas, `LANGUAGE` and `OPTIONS_GHC`, go at the top of the
  file before the `module` line. They configure how the whole file is
  compiled.
- Declaration pragmas go among the declarations, next to the thing they
  apply to. Most of them refer to a name declared in the same module, such
  as `{-# INLINE f #-}`. `UNPACK` goes inside a constructor declaration, and
  `MINIMAL` and the overlap pragmas go inside a class or instance.

```haskell no-test
{-# LANGUAGE LambdaCase #-}
{-# OPTIONS_GHC -Wall -Wno-name-shadowing #-}
module Data.Counter (Counter, new, tick) where

data Counter = Counter {-# UNPACK #-} !Int

new :: Counter
new = Counter 0

tick :: Counter -> Counter
tick (Counter n) = Counter (n + 1)
{-# INLINE tick #-}
```

The optimisation pragmas (`INLINE`, `NOINLINE`, `INLINABLE`, `SPECIALIZE`,
`UNPACK`) only change performance, and only when the code is compiled with
optimisation (`-O`). GHCi accepts them but runs unoptimised bytecode. GHC
has further pragmas not covered here, among them `RULES` for rewrite rules,
`SCC` for profiling cost centres, `SOURCE` for import cycles, `OPAQUE` and
`ANN`.

## File header

@pragma LANGUAGE
{-# LANGUAGE Ext1, Ext2 #-}

Turns on language extensions for the rest of the file.

Each pragma may list several extensions, and a file may have several
pragmas. Prefixing an extension with `No` turns it off, as in
`{-# LANGUAGE NoImplicitPrelude #-}`. A `LANGUAGE` pragma can also select a
language edition, `Haskell2010` or `GHC2021`, which replaces the default
set. GHC 9.6 uses GHC2021 unless the cabal file sets `default-language`.
Extensions that every module of a package needs can go in the cabal file's
`default-extensions` field instead.

```haskell
{-# LANGUAGE LambdaCase, MultiWayIf #-}

classify :: Int -> String
classify = \case
  0 -> "zero"
  n -> if | n < 0 -> "negative" | otherwise -> "positive"

>>> map classify [0, -3, 5]
["zero","negative","positive"]
```

In GHCi, `:set -XLambdaCase` has the same effect, and `:showi language`
lists the extensions in force. The [[extensions:]] page describes how
extensions and language editions work.

see: OPTIONS_GHC, extensions:

@pragma OPTIONS_GHC
{-# OPTIONS_GHC -flag1 -flag2 #-}

Passes command-line flags to GHC for this file only.

The usual uses are turning warnings on or off for one module and setting
optimisation flags. Flags that affect the whole build, such as package
selection and linking, are not allowed here. Project-wide flags go in the
`ghc-options` field of the cabal file.

```haskell no-test
{-# OPTIONS_GHC -Wall -Werror=incomplete-patterns #-}
{-# OPTIONS_GHC -Wno-orphans #-}
{-# OPTIONS_GHC -O2 -funbox-strict-fields #-}
module Main (main) where
```

GHCi ignores the pragma inside the prompt. Use `:set` there instead.

```haskell
>>> :set -fprint-explicit-foralls
>>> :t id
id :: forall a. a -> a
>>> :set -fno-print-explicit-foralls
```

see: LANGUAGE

## Inlining and specialisation

@pragma INLINE
{-# INLINE f #-}

Asks GHC to inline `f` at every saturated call site, and to keep its unoptimised definition for that purpose.

GHC already inlines small functions on its own. `INLINE` makes it do so for
a function that it would consider too large, and it makes the function's
code available in the interface file so that call sites in other modules
can inline it too. Inlining happens only when the call supplies as many
arguments as there are on the left-hand side of the definition, so
`f = \x -> ...` and `f x = ...` behave differently. Library authors use
`INLINE` on small wrappers and on functions that take higher-order
arguments, so that the function argument can be inlined into the body.

```haskell
applyTwice :: (a -> a) -> a -> a
applyTwice f = f . f
{-# INLINE applyTwice #-}

>>> applyTwice (* 3) 7
63
```

A phase number controls when inlining may happen. `{-# INLINE [1] f #-}`
waits until simplifier phase 1, and `{-# INLINE [~1] f #-}` inlines only
before it, which matters when the function also appears in a `RULES`
pragma. Too much `INLINE` makes code larger and compilation slower, so
measure before adding it.

see: NOINLINE, INLINABLE

@pragma NOINLINE
{-# NOINLINE f #-}

Prevents GHC from inlining `f`.

The main use is a top-level mutable variable created with
`unsafePerformIO`. If the definition were inlined, each use site could get
its own `IORef`, so `NOINLINE` is required to keep it a single shared value.
It is also used to keep rarely executed code, such as error reporting, out
of hot functions.

```haskell
import Data.IORef
import System.IO.Unsafe (unsafePerformIO)

counter :: IORef Int
counter = unsafePerformIO (newIORef 0)
{-# NOINLINE counter #-}

>>> modifyIORef counter (+ 1) >> modifyIORef counter (+ 1)
>>> readIORef counter
2
```

`NOINLINE` does not stop GHC from specialising or otherwise analysing the
function. GHC 9.4 added `OPAQUE`, which also stops specialisation and
worker/wrapper transformations.

see: INLINE, data-ioref:

@pragma INLINABLE
{-# INLINABLE f #-}

Makes `f`'s definition available for inlining and specialisation in other modules, without forcing GHC to inline it.

The main effect is on overloaded functions. A function with a class
constraint is compiled to take the class dictionary as an argument, which
is slow in a tight loop. With `INLINABLE`, a module that calls the function
at a known type, such as `Int`, can create a specialised copy with the
dictionary resolved. GHC exposes small functions automatically, and the
pragma guarantees it for larger ones. The spelling `INLINEABLE` is also
accepted.

```haskell
sumSquares :: Num a => [a] -> a
sumSquares = foldr (\x acc -> x * x + acc) 0
{-# INLINABLE sumSquares #-}

>>> sumSquares [1, 2, 3 :: Int]
14
>>> sumSquares [0.5, 1.5 :: Double]
2.5
```

The `containers` and `text` libraries mark most of their overloaded
functions `INLINABLE` for this reason. The `-fexpose-all-unfoldings` and
`-fspecialise-aggressively` flags apply the same idea to a whole module.

see: SPECIALIZE, INLINE

@pragma SPECIALIZE
{-# SPECIALIZE f :: T1 -> T2 #-}

Asks GHC to compile an extra copy of an overloaded function at the given type, and to use it for calls at that type.

The type must be an instance of the function's general type. The
specialised copy has its class dictionaries resolved, so the arithmetic or
comparisons in it compile to direct operations. The pragma goes in the
module that defines the function. For specialisation at a call site in
another module, use [[INLINABLE]] on the definition instead. The British
spelling `SPECIALISE` is also accepted, and one pragma may list several
types separated by commas.

```haskell
power :: Num a => a -> Int -> a
power x n = product (replicate n x)
{-# SPECIALIZE power :: Int -> Int -> Int #-}
{-# SPECIALISE power :: Double -> Int -> Double #-}

>>> power (2 :: Int) 10
1024
>>> power 1.5 2
2.25
```

`{-# SPECIALIZE instance ... #-}` inside an instance declaration specialises
the instance's methods, and `SPECIALIZE INLINE` both specialises and
inlines.

see: INLINABLE

## Data and classes

@pragma UNPACK
data T = C {-# UNPACK #-} !t

Stores a strict field's contents directly in the constructor, instead of as a pointer to a separate heap object.

The field must be strict (marked `!`) and its type must have a single
constructor, such as `Int`, `Double` or a tuple-like `data` type. Unpacking
an `Int` field saves the pointer and the separate `I#` box, so a
`data V = V !Double !Double` with both fields unpacked is three words
instead of seven. GHC ignores the pragma, with a warning, when the field is
lazy or its type has several constructors.

```haskell
data V2 = V2 {-# UNPACK #-} !Double {-# UNPACK #-} !Double
  deriving Show

>>> V2 1 2
V2 1.0 2.0
>>> data W = W {-# UNPACK #-} Double
...
    • UNPACK pragma lacks '!' on the first argument of ‘W’
...
```

With `-O`, GHC unpacks small strict fields (at most a pointer in size, such
as `Int` and `Double`) without being asked, because `-funbox-small-strict-fields`
is on by default. `{-# NOUNPACK #-}` prevents unpacking. Unpacking can cost
time when the value is used as a whole and has to be re-boxed, for example
when it is passed to a polymorphic function.

see: data-types:strictness-annotation

@pragma MINIMAL
{-# MINIMAL m1, (m2 | m3) #-}

Declares which methods an instance of a class must define, so GHC can warn about instances that define too few.

The pragma goes inside the class declaration. Its argument is a formula
over method names, where a comma means "and" and `|` means "or", and
parentheses group. Without the pragma, GHC derives the requirement from
the methods that have no default. That is wrong when defaults are defined
in terms of each other, as with `Eq`'s `==` and `/=`, because an instance
that defines neither compiles silently and loops at runtime.

```haskell
class Container f where
  empty :: f a
  insert :: a -> f a -> f a
  fromL :: [a] -> f a
  fromL = foldr insert empty
  insert x c = fromL [x]
  {-# MINIMAL empty, (insert | fromL) #-}

newtype Bag a = Bag [a]

>>> :set -Werror=missing-methods
>>> instance Container Bag where empty = Bag []
error: No explicit implementation for either 'insert' or 'fromL'
>>> :set -Wwarn=missing-methods
```

GHCi's `:info` shows the minimal set of a class, and the Haddock page of a
class lists it under "Minimal complete definition".

see: classes:default-method, classes:class

@pragma COMPLETE
{-# COMPLETE P1, P2 #-}

Tells the pattern-match checker that the listed constructors or pattern synonyms together cover every value of their type.

GHC cannot see whether a set of [[ext-syntax:PatternSynonyms]] covers a
type, so a function that matches on them gets a non-exhaustive pattern
warning even when it handles every case. A `COMPLETE` pragma at the top
level of the module that defines the synonyms lists sets that are known to
be exhaustive. A type may have several such sets, and the pragma is
exported with the synonyms.

```haskell no-test
{-# LANGUAGE PatternSynonyms #-}
module Data.Seq.View (pattern Empty, pattern (:<|)) where

import qualified Data.Sequence as Seq

pattern Empty :: Seq.Seq a
pattern Empty <- (Seq.viewl -> Seq.EmptyL)

pattern (:<|) :: a -> Seq.Seq a -> Seq.Seq a
pattern x :<| xs <- (Seq.viewl -> x Seq.:< xs)

{-# COMPLETE Empty, (:<|) #-}
```

The pragma is not checked, so listing a set that is not exhaustive hides a
real missing case. GHCi does not apply `COMPLETE` pragmas to declarations
typed at its prompt, so the effect is only visible in compiled modules.

see: ext-syntax:PatternSynonyms, patterns:

@pragma OVERLAPPING
instance {-# OVERLAPPING #-} C T where ...
alias: OVERLAPPABLE, OVERLAPS, INCOHERENT

Allows an instance to overlap with others, choosing the most specific instance at each use.

The pragma goes right after the `instance` keyword. Two instances overlap
when one head matches all the types the other does, such as `C [a]` and
`C [Char]`. GHC accepts a use at `[Char]` if the more specific instance is
`OVERLAPPING` or the more general one is `OVERLAPPABLE`. The four pragmas
are listed below.

| pragma | meaning |
|---|---|
| `OVERLAPPING` | this instance may overlap more general instances |
| `OVERLAPPABLE` | more specific instances may overlap this one |
| `OVERLAPS` | both of the above |
| `INCOHERENT` | both of the above, and GHC may also pick this instance when it cannot yet tell which one applies |

```haskell
class Describe a where
  describe :: a -> String

instance {-# OVERLAPPABLE #-} Describe a where
  describe _ = "something"

instance {-# OVERLAPPING #-} Describe Bool where
  describe b = "the boolean " ++ show b

>>> describe True
"the boolean True"
>>> describe 'x'
"something"
```

`INCOHERENT` gives up the guarantee that a type always uses the same
instance, so a polymorphic function can end up with a different instance
than a direct call at the same type. It is rarely the right choice.

see: classes:overlapping-instances, classes:instance

## Deprecation

@pragma DEPRECATED
{-# DEPRECATED name "message" #-}

Marks an exported name as deprecated, so modules that use it get a warning with the message.

The pragma goes at the top level of the module that defines the name, and
the warning appears in other modules that import and use it, through the
`-Wdeprecations` flag, which is on by default. Uses inside the defining
module are not reported. Several names can share one pragma
(`{-# DEPRECATED f, g "..." #-}`), and a pragma after the `module` name
deprecates the whole module.

```haskell no-test
module Data.Shapes (area, surface) where

area :: Double -> Double
area r = pi * r * r

surface :: Double -> Double
surface = area
{-# DEPRECATED surface "Use area instead." #-}
```

```haskell no-test
module Old.Utils {-# DEPRECATED "Use Data.Utils instead." #-} where
```

A module that imports `surface` and calls it gets a warning such as
`In the use of 'surface' (imported from Data.Shapes): Deprecated: "Use area instead."`.
Since GHC 9.8 the pragma can also be attached to exports in the export
list, but 9.6 supports it only on declarations and modules.

see: WARNING

@pragma WARNING
{-# WARNING name "message" #-}

Attaches a warning message to an exported name, shown in every module that uses it.

`WARNING` works like [[DEPRECATED]] but reports through the
`-Wwarnings-deprecations` flag, and the message describes some other
concern. Libraries use it for names that are partial, unsafe or
experimental rather than obsolete. Like `DEPRECATED`, it can be attached to a whole module, and it has
no effect on uses inside the defining module.

```haskell no-test
module Data.Config (fromFileUnsafe) where

fromFileUnsafe :: FilePath -> Config
fromFileUnsafe = ...
{-# WARNING fromFileUnsafe "Throws if the file is missing; use fromFile." #-}
```

Warnings from `WARNING` and `DEPRECATED` can be turned into errors with
`-Werror=warnings-deprecations` and `-Werror=deprecations`, or silenced per
module with the matching `-Wno-` flags in an [[OPTIONS_GHC]] pragma.

see: DEPRECATED, OPTIONS_GHC
