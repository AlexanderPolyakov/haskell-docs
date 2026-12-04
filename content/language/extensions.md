---
title: Language Extensions
summary: How to enable GHC language extensions, the GHC2021 and Haskell2010 language editions, and what GHC2021 turns on.
group: Extensions
order: 1
links: ext-syntax, ext-types, ext-records-deriving, pragmas
---

A *language extension* is a named, optional change to the Haskell language
that GHC implements on top of the Haskell 2010 standard. GHC 9.6 supports
about 130 of them. Each extension is turned on or off per module, so a
project can use `LambdaCase` in one file and plain Haskell in the next, and
code that compiles with a given set of extensions means the same thing on
every machine.

Most modern Haskell code relies on some extensions. GHC groups the widely
used, uncontroversial ones into a *language edition* called `GHC2021`, which
is the default in GHC 9.6 for both the compiler and GHCi. The rest are
documented on three pages, grouped by what they affect:

- [[ext-syntax:]] covers extensions to expressions, literals, patterns,
  `do` notation, imports and metaprogramming, such as [[LambdaCase]],
  [[OverloadedStrings]] and [[TemplateHaskell]].
- [[ext-types:]] covers extensions to types, kinds and classes, such as
  [[GADTs]], [[TypeFamilies]] and [[RankNTypes]].
- [[ext-records-deriving:]] covers record syntax and `deriving`, such as
  [[OverloadedRecordDot]], [[DerivingVia]] and [[DeriveAnyClass]].

## Enabling an extension

The usual way is a `LANGUAGE` pragma at the top of the source file, before
the `module` line. A pragma can list several extensions separated by commas,
and a file can have several pragmas.

```haskell no-test
{-# LANGUAGE LambdaCase, OverloadedStrings #-}
{-# LANGUAGE DerivingVia #-}
module Shapes (Shape (..), area) where
```

Prefixing an extension with `No` turns it off, which is how you opt out of
something the language edition includes, for example
`{-# LANGUAGE NoImplicitPrelude #-}` or `{-# LANGUAGE NoFieldSelectors #-}`.
When a module turns the same extension on and off, the last occurrence
applies.

The same names work as compiler flags with an `-X` prefix. You can pass
them on the command line (`ghc -XLambdaCase Main.hs`), in an
`{-# OPTIONS_GHC -XLambdaCase #-}` pragma, or in GHCi with `:set`:

```haskell
>>> :set -XLambdaCase
>>> (\case { 0 -> "zero"; _ -> "other" }) 0
"zero"
>>> :set -XNoLambdaCase
```

In GHCi, `:set` applies both to the prompt and to modules loaded afterwards,
and `:seti` applies only to the prompt. `:show language` lists the language
edition and every extension that differs from it, and `:showi language` does
the same for the prompt. `ghc --supported-extensions` prints the name of every
extension the compiler knows.

```haskell
>>> :showi language
base language is: GHC2021
with the following modifiers:
  -XExtendedDefaultRules
  -XNoMonomorphismRestriction
```

In a Cabal package, the `default-language` field of a component chooses the
language edition, and `default-extensions` turns extensions on for every
module of the component. Per-module pragmas are easier to follow, because a
reader of the file sees what is in effect, so many projects keep
`default-extensions` short or empty.

```text
library
  exposed-modules:    Shapes
  build-depends:      base ^>=4.18
  default-language:   GHC2021
  default-extensions: LambdaCase, OverloadedStrings
```

## GHC2021 and Haskell2010

A language edition is a fixed set of extensions with a name. GHC 9.6 knows
three of them.

| edition | meaning |
|---|---|
| `Haskell98` | The Haskell 98 standard. |
| `Haskell2010` | The Haskell 2010 standard, the default before GHC 9.2. |
| `GHC2021` | Haskell 2010 plus 36 extensions, minus three Haskell 2010 features. The default since GHC 9.2. |

GHC 9.10 adds a newer edition, `GHC2024`. A module compiled by GHC directly
uses `GHC2021` unless something selects another edition. Cabal passes
`default-language` to GHC, and many existing packages and project templates
set `Haskell2010`, so a package may build with fewer extensions than GHCi
has on. Code written for `GHC2021` that uses, for example, `TypeApplications`
then fails with an error that suggests turning the extension on.

```haskell
>>> :set -XHaskell2010
>>> (, 1) 2
error: Illegal tuple section
>>> :set -XGHC2021
>>> (, 1) 2
(2,1)
```

`GHC2021` turns off three things that `Haskell2010` has on:

- `DatatypeContexts`, class constraints on a `data` declaration such as
  `data Ord a => Set a`, which were removed from the language.
- `CUSKs`, an old rule for when a declaration's kind counts as fully
  specified, replaced by [[StandaloneKindSignatures]].
- `DeepSubsumption`, which let GHC accept a function where a more polymorphic
  function was expected by eta-expanding it. Without it, some code with
  higher-rank types needs an explicit lambda, as in `f (\x -> g x)`.

GHCi additionally turns on [[ExtendedDefaultRules]] and turns off the
[[MonomorphismRestriction]] at the prompt, so an expression that GHCi
accepts can still be ambiguous in a compiled module.

## Extensions in GHC2021

The following table lists every extension that `GHC2021` turns on. The ones
marked as Haskell 2010 are also on in `Haskell2010`, because they describe
standard behaviour that GHC lets you turn off.

| extension | effect | Haskell 2010 |
|---|---|---|
| [[BangPatterns]] | `!p` patterns that force evaluation | |
| [[BinaryLiterals]] | `0b1010` literals | |
| [[ConstrainedClassMethods]] | class methods with constraints on the class variable | |
| [[ConstraintKinds]] | constraint synonyms and constraint-kinded parameters | |
| [[DeriveDataTypeable]] | `deriving Data` | |
| [[DeriveFoldable]] | `deriving Foldable` | |
| [[DeriveFunctor]] | `deriving Functor` | |
| [[DeriveGeneric]] | `deriving Generic` | |
| [[DeriveLift]] | `deriving Lift` | |
| [[DeriveTraversable]] | `deriving Traversable` | |
| `DoAndIfThenElse` | `then` and `else` at the same indentation as `if` inside `do` | yes |
| [[EmptyCase]] | `case x of {}` | |
| `EmptyDataDecls` | `data` declarations with no constructors | yes |
| [[EmptyDataDeriving]] | `deriving` clauses on empty data types | |
| [[ExistentialQuantification]] | `forall` before a data constructor | |
| [[ExplicitForAll]] | the `forall` keyword in types | |
| `FieldSelectors` | record fields define selector functions (see [[NoFieldSelectors]]) | yes |
| [[FlexibleContexts]] | arbitrary types in constraints | |
| [[FlexibleInstances]] | concrete types and synonyms in instance heads | |
| `ForeignFunctionInterface` | `foreign import` and `foreign export` declarations | yes |
| [[GADTSyntax]] | `data T where` constructor signatures | |
| [[GeneralizedNewtypeDeriving]] | newtypes derive their underlying type's instances | |
| [[HexFloatLiterals]] | `0x1.8p1` floating-point literals | |
| `ImplicitPrelude` | the implicit `import Prelude` (see [[NoImplicitPrelude]]) | yes |
| [[ImportQualifiedPost]] | `import M qualified as N` | |
| [[InstanceSigs]] | type signatures in instance declarations | |
| [[KindSignatures]] | kind annotations on type variables | |
| [[MonomorphismRestriction]] | no generalisation of constrained pattern bindings | yes |
| [[MultiParamTypeClasses]] | classes with several parameters | |
| [[NamedFieldPuns]] | `C { field }` in patterns and construction | |
| [[NamedWildCards]] | `_a` as a named wildcard in partial signatures | |
| [[NumericUnderscores]] | `1_000_000` literals | |
| `PatternGuards` | `\| Just x <- e` guards | yes |
| [[PolyKinds]] | kind polymorphism | |
| [[PostfixOperators]] | `(e !)` as `((!) e)` | |
| [[RankNTypes]] | `forall` inside argument types | |
| `RelaxedPolyRec` | polymorphic recursion within groups of bindings that have signatures | yes |
| [[ScopedTypeVariables]] | type variables scoped over function bodies, pattern signatures | |
| [[StandaloneDeriving]] | `deriving instance` declarations | |
| [[StandaloneKindSignatures]] | `type T :: kind` declarations | |
| `StarIsType` | `*` means `Type` in kinds | yes |
| `TraditionalRecordSyntax` | record declarations, construction and update | yes |
| [[TupleSections]] | `(, x)` tuple sections | |
| [[TypeApplications]] | `f @Int` type arguments | |
| [[TypeOperators]] | operator names for types | |
| [[TypeSynonymInstances]] | type synonyms in instance heads | |

GHC also accepts older names for some of these. `GeneralisedNewtypeDeriving`
is the British spelling, `RecordPuns` is an old name for `NamedFieldPuns`,
`PatternSignatures` for `ScopedTypeVariables`, and `Rank2Types` and
`PolymorphicComponents` for `RankNTypes`.

## Other GHC2021 extensions

@ext ExplicitForAll
{-# LANGUAGE ExplicitForAll #-}

Makes `forall` a keyword in types, so the type variables of a signature can be listed explicitly.

`id :: forall a. a -> a` means the same as `id :: a -> a`. The explicit form
fixes the order of type arguments for [[TypeApplications]] and is required
before [[ScopedTypeVariables]] scopes a variable. On its own the extension
allows only rank-1 types, with the `forall` at the front. [[RankNTypes]],
[[ScopedTypeVariables]] and [[ExistentialQuantification]] imply it.

`ExplicitForAll` is part of `GHC2021`.

```haskell
swap' :: forall b a. (a, b) -> (b, a)
swap' (x, y) = (y, x)

>>> swap' (1, 'x')
('x',1)
>>> :t swap' @Char
swap' @Char :: (a, Char) -> (Char, a)
```

see: types:

@ext GADTSyntax
{-# LANGUAGE GADTSyntax #-}

Allows data types to be declared with `where` and a type signature for each constructor.

The syntax is the one [[GADTs]] use, but `GADTSyntax` alone only permits
ordinary data types, where every constructor returns the type applied to its
parameters. Some people prefer it because each constructor's type is written
out. Record constructors use the form `C :: { field :: T } -> R`.

`GADTSyntax` is part of `GHC2021`. [[GADTs]] implies it.

```haskell
data Shape where
  Circle :: Double -> Shape
  Rect   :: { w :: Double, h :: Double } -> Shape
  deriving Show

>>> [Circle 1, Rect 2 3]
[Circle 1.0,Rect {w = 2.0, h = 3.0}]
>>> w (Rect 2 3)
2.0
```

see: data-types:

@ext HexFloatLiterals
{-# LANGUAGE HexFloatLiterals #-}

Adds hexadecimal floating-point literals such as `0x1.8p1`, with a binary exponent after `p`.

The digits before and after the point are hexadecimal and the exponent is a
power of two in decimal, so `0x1.8p1` is 1.5 × 2¹. These literals denote
exact binary fractions, which makes them useful for writing floating-point
constants without rounding. They have type `Fractional a => a`.

`HexFloatLiterals` is part of `GHC2021`.

```haskell
>>> 0x1.8p1
3.0
>>> 0x1p-2
0.25
>>> 0xA.0p0 :: Double
10.0
```

see: numeric:, NumericUnderscores

@ext ConstrainedClassMethods
{-# LANGUAGE ConstrainedClassMethods #-}

Allows a class method's type to add constraints on the class's own type variable.

Haskell 2010 forbids `class C a where m :: Eq a => a -> a -> Bool`, where a
constraint in the method's type mentions only the class variable. GHC accepts
it with this extension, and the constraint only has to hold where the method
is used, so instances for types without `Eq` remain possible.

`ConstrainedClassMethods` is part of `GHC2021`. [[MultiParamTypeClasses]]
implies it.

```haskell
class Shape a where
  area :: a -> Double
  sameArea :: Eq a => a -> a -> Bool
  sameArea x y = x == y || area x == area y

newtype Square = Square Double deriving Eq

instance Shape Square where
  area (Square s) = s * s

>>> sameArea (Square 2) (Square (-2))
True
>>> sameArea (Square 1) (Square 2)
False
```

see: classes:

@ext TypeSynonymInstances
{-# LANGUAGE TypeSynonymInstances #-}

Allows a type synonym in an instance head, as long as it expands to a valid head.

With only this extension, the expanded head must still have the Haskell 2010
form, a type constructor applied to distinct variables. A synonym in an
instance head must be fully applied, so `type Stack = []` works where
`type Stack a = [a]` would not. Instances for
`String` need [[FlexibleInstances]] as well, because `String` expands to
`[Char]`.

`TypeSynonymInstances` is part of `GHC2021`. [[FlexibleInstances]] implies
it.

```haskell
type Stack = []

class Sized f where
  size :: f a -> Int

instance Sized Stack where
  size = length

>>> size "abc"
3
```

see: FlexibleInstances

## Defaults and inference

@ext MonomorphismRestriction
{-# LANGUAGE MonomorphismRestriction #-}

Prevents GHC from generalising a binding without arguments over a constrained type variable, unless it has a signature.

Under the restriction, `plus = (+)` with no type signature does not get the
type `Num a => a -> a -> a`. Its type variable is instead fixed by the uses
in the module, or by defaulting (to `Integer`), so the binding is computed
once and shared like a constant. A function binding with arguments, such as
`plus x y = x + y`, or a binding with a signature is generalised as usual.

The restriction is part of Haskell 2010 and on in compiled modules, but GHCi
turns it off at the prompt, so the same definition can have a different type
in GHCi and in a module.

```haskell
>>> let plus = (+)
>>> :t plus
plus :: Num a => a -> a -> a
>>> :set -XMonomorphismRestriction
>>> let plus2 = (+)
>>> :t plus2
plus2 :: Integer -> Integer -> Integer
>>> :set -XNoMonomorphismRestriction
```

see: ExtendedDefaultRules, types:

@ext ExtendedDefaultRules
{-# LANGUAGE ExtendedDefaultRules #-}

Relaxes the defaulting rules so that more ambiguous types are resolved, with `()` and lists tried first.

Standard defaulting only resolves an ambiguous type variable if one of its
classes is numeric, and then tries `Integer` and `Double`. With the extended
rules, defaulting also applies to variables constrained by classes such as
`Show`, `Eq`, `Ord` and `Foldable`, and the candidate list starts with `()`
and `[]`. That is why `show []` prints `"[]"` in GHCi instead of reporting an
ambiguous type.

GHCi turns the extension on at the prompt. It is off in compiled modules and
not part of any language edition.

```haskell
>>> show []
"[]"
>>> :t reverse []
reverse [] :: [a]
>>> :set -XNoExtendedDefaultRules
>>> show []
error: Ambiguous type variable 'a0' arising from a use of 'show'
>>> :set -XExtendedDefaultRules
```

see: MonomorphismRestriction, types:

@ext MonoLocalBinds
{-# LANGUAGE MonoLocalBinds #-}

Stops GHC from generalising local bindings that mention variables from an enclosing scope.

A local function in `let` or `where` that uses a variable of the enclosing
function gets a monomorphic type, unless it has a type signature. Local
bindings that only refer to top-level names are still generalised. The
restriction keeps type inference predictable in the presence of type
families and GADTs, so [[GADTs]] and [[TypeFamilies]] imply it. It is not part
of `GHC2021`, and in practice it rarely matters, because the bindings it
affects are seldom used at more than one type.

```haskell
{-# LANGUAGE MonoLocalBinds #-}

>>> :{
>>> pairs x = (g 'a', g True) where { g y = (x, y) }
>>> :}
error: Couldn't match expected type 'Char' with actual type 'Bool'
```

Without the extension the local `g` is polymorphic in `y`:

```haskell
pairs x = (g 'a', g True) where g y = (x, y)

>>> pairs 1
((1,'a'),(1,True))
```

see: GADTs, TypeFamilies
