---
title: Type System Extensions
summary: GHC extensions to types, kinds and classes, from ScopedTypeVariables and GADTs to type families and QuantifiedConstraints.
group: Extensions
order: 3
links: extensions, ext-syntax, ext-records-deriving, types
---

The extensions on this page let you write types that Haskell 2010 cannot
express. Some of them only lift restrictions that turned out to be
unnecessary (`FlexibleInstances`, `FlexibleContexts`), and `GHC2021` turns
those on. Others, such as `GADTs` and `TypeFamilies`, add features that change
how type inference works, so they stay opt-in.

GHCi in GHC 9.6 starts in `GHC2021`. Examples for extensions that `GHC2021`
includes therefore need no pragma, and an example of what happens without
such an extension turns it off with `:set -XNo...` and on again at the end.
See [[extensions:]] for how to enable extensions and for the full list of
what `GHC2021` turns on, and [[types:]] for the standard type syntax.

## Type variables and polymorphism

@ext ScopedTypeVariables
{-# LANGUAGE ScopedTypeVariables #-}

Brings the type variables of an explicit `forall` into scope in the function body, and allows type annotations on patterns.

In Haskell 2010 every type signature is independent, so the `a` in a local
signature is a fresh variable unrelated to the `a` of the enclosing function.
With `ScopedTypeVariables`, a signature that starts with `forall a.` makes `a`
visible in the definition's body, including `where` clauses and local
signatures. Without the `forall`, variables are not scoped. The extension
also scopes the type variables of class and instance heads over the methods,
and it allows pattern type signatures such as `\(x :: Int) -> ...`, which
can bind type variables too.

`ScopedTypeVariables` is part of `GHC2021` and implies `ExplicitForAll`.

```haskell
pairWithLast :: forall a. [a] -> [(a, a)]
pairWithLast xs = map (\x -> (x, end)) xs
  where
    end :: a
    end = last xs

>>> pairWithLast "abc"
[('a','c'),('b','c'),('c','c')]
>>> (\(n :: Int) -> n * 2) 21
42
```

Without the `forall`, the `a` in the local signature means any type, and the
definition is rejected:

```haskell
>>> :{
>>> bad :: [a] -> [(a, a)]
>>> bad xs = map (\x -> (x, end)) xs where { end :: a; end = last xs }
>>> :}
error: Couldn't match type 'a1' with 'a'
```

see: TypeApplications, types:

@ext TypeApplications
{-# LANGUAGE TypeApplications #-}

Allows explicit type arguments with `@`, as in `read @Int "42"`, to instantiate a polymorphic function's type variables.

The type arguments fill the function's specified type variables in the order
they appear in its signature (or its `forall`), and `@_` skips one. Type
applications replace most uses of type annotations and `Proxy` arguments.
Functions whose type was inferred, rather than given in a signature, have no
specified variables and cannot be applied to types. The `@` must be preceded
by whitespace, which distinguishes it from an as-pattern.

`TypeApplications` is part of `GHC2021`.

```haskell
>>> read @Int "42"
42
>>> show (maxBound @Word)
"18446744073709551615"
>>> :t fmap @Maybe
fmap @Maybe :: (a -> b) -> Maybe a -> Maybe b
>>> :t either @String @Int
either @String @Int
  :: (String -> Int) -> (b -> Int) -> Either String b -> Int
>>> :t fmap @_ @Int
fmap @_ @Int :: Functor w => (Int -> b) -> w Int -> w b
```

In the signature `either :: (a -> c) -> (b -> c) -> Either a b -> c` the
variables appear in the order `a`, `c`, `b`, so the second type argument
above fixes the result type `c`.

Turning the extension off makes `@` a parse error in expressions:

```haskell
>>> :set -XNoTypeApplications
>>> read @Int "42"
error: Illegal visible type application
>>> :set -XTypeApplications
```

see: AllowAmbiguousTypes, ScopedTypeVariables, types:

@ext RankNTypes
{-# LANGUAGE RankNTypes #-}

Allows `forall` inside argument types, so a function can require a polymorphic function as its argument.

In `f :: (forall a. [a] -> Int) -> ([Int], String) -> (Int, Int)` the caller
must pass a function that works for every `a`, and `f` may use it at several
types. This is a rank-2 type. Nesting deeper gives rank-*n* types. GHC cannot
infer such types, so a function with a higher-rank argument needs a
signature. Higher-rank types appear in `runST`, in lens libraries and in
callback APIs that must not leak a resource.

`RankNTypes` is part of `GHC2021` and implies `ExplicitForAll`.

```haskell
lengths :: (forall a. [a] -> Int) -> ([Int], String) -> (Int, Int)
lengths f (xs, s) = (f xs, f s)

>>> lengths length ([1, 2, 3], "ab")
(3,2)
>>> lengths (const 0) ([], "")
(0,0)
```

A function that works for only one element type is rejected:

```haskell
lengths :: (forall a. [a] -> Int) -> ([Int], String) -> (Int, Int)
lengths f (xs, s) = (f xs, f s)

>>> lengths (\xs -> sum (xs :: [Int])) ([1], "a")
error: Couldn't match type 'a' with 'Int'
```

see: control-monad-st:runST, ExistentialQuantification

@ext ExistentialQuantification
{-# LANGUAGE ExistentialQuantification #-}

Allows `forall` before a data constructor, which hides a type inside the value along with any class constraints on it.

`data Showable = forall a. Show a => MkShowable a` packs a value of any
`Show` type. A function that matches on `MkShowable x` can use only what the
constraint provides, because the type of `x` is unknown. This is how you get
heterogeneous collections, similar to a list of interface values in Go or
trait objects in Rust. Record syntax and `deriving` are restricted for
existential constructors, and the [[GADTs]] syntax expresses the same thing
more directly.

`ExistentialQuantification` is part of `GHC2021` and implies `ExplicitForAll`.

```haskell
data Showable = forall a. Show a => MkShowable a

instance Show Showable where
  show (MkShowable x) = show x

>>> [MkShowable (1 :: Int), MkShowable "two", MkShowable (Just True)]
[1,"two",Just True]
```

The hidden type cannot escape the pattern match:

```haskell
data Box = forall a. MkBox a

>>> case MkBox 'x' of MkBox v -> v
error: Couldn't match expected type 'p' with actual type 'a'
```

see: GADTs, RankNTypes

@ext GADTs
{-# LANGUAGE GADTs #-}

Allows data constructors to return a specific instance of their type, which pattern matching then reveals to the type checker.

A generalised algebraic data type is declared with `where` and a signature
for each constructor. When the result types differ, as in `IntE :: Int -> Expr
Int` and `BoolE :: Bool -> Expr Bool`, matching on a constructor tells GHC
what the type parameter is in that branch. This allows a well-typed expression
evaluator with no runtime type tags. Constructors may also carry equality and
class constraints and existential type variables.

`GADTs` is not part of `GHC2021`, which includes only `GADTSyntax`, the
`where` syntax for ordinary data types. `GADTs` implies `GADTSyntax` and
`MonoLocalBinds`. A function that matches on a GADT usually needs a type
signature, because GHC cannot infer the type of each branch.

```haskell
{-# LANGUAGE GADTs #-}

data Expr a where
  IntE  :: Int -> Expr Int
  BoolE :: Bool -> Expr Bool
  Add   :: Expr Int -> Expr Int -> Expr Int
  If    :: Expr Bool -> Expr a -> Expr a -> Expr a
  Eq    :: Expr Int -> Expr Int -> Expr Bool

eval :: Expr a -> a
eval (IntE n)   = n
eval (BoolE b)  = b
eval (Add x y)  = eval x + eval y
eval (If c t e) = if eval c then eval t else eval e
eval (Eq x y)   = eval x == eval y

>>> eval (If (Eq (IntE 2) (Add (IntE 1) (IntE 1))) (IntE 10) (IntE 20))
10
>>> :t If (BoolE True) (IntE 1) (BoolE False)
error: Couldn't match type 'Bool' with 'Int'
```

see: ExistentialQuantification, data-types:

## Kinds and type-level data

@ext KindSignatures
{-# LANGUAGE KindSignatures #-}

Allows kind annotations on type variables, as in `data App (f :: Type -> Type) a`.

A kind signature states what kind of type a variable stands for, which
documents the declaration and fixes kinds that inference would get wrong or
leave too general. `Type` and `Constraint` are imported from `Data.Kind`.
Until `NoStarIsType` is set, `*` also means `Type`, and GHCi prints kinds
with `*`.

`KindSignatures` is part of `GHC2021`. [[TypeFamilies]] and [[PolyKinds]]
imply it.

```haskell
import Data.Kind (Type)

newtype App (f :: Type -> Type) a = App (f a)

>>> :k App
App :: (* -> *) -> * -> *
>>> :k App Maybe Int
App Maybe Int :: *
```

see: StandaloneKindSignatures, PolyKinds, data-proxy-void:

@ext DataKinds
{-# LANGUAGE DataKinds #-}

Promotes data constructors to types and data types to kinds, and enables type-level numbers, strings and lists.

With `DataKinds`, `data Door = Open | Closed` also defines the types `'Open`
and `'Closed` of kind `Door`. The tick can usually be left out, and is needed
only when a type of the same name exists. Type-level natural numbers (`3`)
and strings (`"hi"`) have the kinds `Nat` and `Symbol` from `GHC.TypeLits`,
whose `natVal` and `symbolVal` bring them back to the value level. Lists
`'[a, b]` and tuples `'(a, b)` can be promoted as well. The usual application
is a phantom type parameter that tracks a state or a unit.

`DataKinds` is not part of `GHC2021` and implies no other extension.

```haskell
{-# LANGUAGE DataKinds #-}
import GHC.TypeLits (natVal, symbolVal)
import Data.Proxy (Proxy(..))

data Door = Open | Closed
newtype Handle (s :: Door) = Handle String

close :: Handle 'Open -> Handle 'Closed
close (Handle n) = Handle n

>>> natVal (Proxy @42)
42
>>> symbolVal (Proxy @"hello")
"hello"
>>> :k 'Open
'Open :: Door
>>> case close (Handle "front" :: Handle Open) of Handle n -> n
"front"
>>> close (Handle "front" :: Handle Closed)
error: Couldn't match type 'Closed with 'Open
```

see: KindSignatures, TypeFamilies, PolyKinds

@ext PolyKinds
{-# LANGUAGE PolyKinds #-}

Lets GHC infer kind-polymorphic types, so a type parameter can have any kind.

Without `PolyKinds`, a type variable whose kind is not constrained defaults to
`Type`. With it, GHC generalises the kind, so `data Proxy a = Proxy` gets the
kind `k -> Type` and works for `Proxy Int`, `Proxy Maybe` and `Proxy 3`
alike. Kind variables can also be written explicitly, as in `(a :: k)`.

`PolyKinds` is part of `GHC2021` and implies [[KindSignatures]].

```haskell
data Tag a = Tag

>>> :k Tag
Tag :: k -> *
>>> :k Tag Maybe
Tag Maybe :: *
```

With the extension off, the kind of `a` defaults to `Type`:

```haskell
>>> :set -XNoPolyKinds
>>> data Tag2 a = Tag2
>>> :k Tag2
Tag2 :: * -> *
>>> :set -XPolyKinds
```

see: data-proxy-void:Proxy, DataKinds

@ext StandaloneKindSignatures
{-# LANGUAGE StandaloneKindSignatures #-}

Allows a separate kind signature for a type constructor, as in `type T :: Type -> Type`.

The signature is written with `type` before the declaration it describes,
the way a type signature precedes a function. It gives the full kind of a
data type, class, type family or synonym, which is clearer than annotating
each parameter and is required for some polymorphically recursive types.

`StandaloneKindSignatures` is part of `GHC2021`. It implies `NoCUSKs`, which
turns off the older rule that inferred "complete user-supplied kinds" from
fully annotated declaration heads.

```haskell
import Data.Kind (Type, Constraint)

type Wrap :: (Type -> Type) -> Type -> Type
newtype Wrap f a = Wrap (f a)

type Pretty :: Type -> Constraint
class Pretty a where
  pretty :: a -> String

>>> :k Wrap
Wrap :: (* -> *) -> * -> *
>>> :k Pretty
Pretty :: * -> Constraint
```

see: KindSignatures

@ext TypeOperators
{-# LANGUAGE TypeOperators #-}

Allows operator symbols as names of type constructors and type families, and infix use of type constructors.

With the extension, a declaration such as `data a :+: b = L a | R b` or
`type a + b = Either a b` defines an infix type. Any type constructor can
also be applied infix in backquotes, as in ``a `Either` b``. Since GHC 9.4
the equality constraint `a ~ b` is an ordinary type operator, and using it
without `TypeOperators` produces a warning
(`-Wtype-equality-requires-operators`).

`TypeOperators` is part of `GHC2021` and implies `ExplicitNamespaces`.

```haskell
data a :+: b = L a | R b deriving Show
infixr 5 :+:

type a + b = Either a b

>>> [L 1, R 'x'] :: [Int :+: Char]
[L 1,R 'x']
>>> Left 1 :: Int + Bool
Left 1
```

see: ConstraintKinds

@ext TypeFamilies
{-# LANGUAGE TypeFamilies #-}

Adds type families, which are functions from types to types, and data families.

A type family maps type arguments to a type, and GHC evaluates it during type
checking. There are several kinds:

- A *closed* type family lists all its equations in a `where` block, which are
  tried in order.
- An *open* type family is declared with `type family F a` and extended with
  `type instance` declarations, possibly in other modules.
- An *associated* type is declared inside a class with `type`, and each
  instance gives its equation.
- A *data family* declares a type whose representation each instance chooses
  freely, with `data instance` or `newtype instance`.

Type families are not injective in general, so GHC cannot infer `a` from
`F a`. See [[TypeFamilyDependencies]]. Equality constraints `a ~ b` are often
used together with type families.

`TypeFamilies` is not part of `GHC2021`. It implies `KindSignatures`,
`ExplicitNamespaces` and `MonoLocalBinds`.

```haskell
{-# LANGUAGE TypeFamilies #-}
import qualified Data.Map.Strict as Map

type family Elem c where
  Elem [a] = a
  Elem (Map.Map k v) = v

class Container c where
  type Key c
  lookupC :: Key c -> c -> Maybe (Elem c)

instance Container [a] where
  type Key [a] = Int
  lookupC i xs = if i >= 0 && i < length xs then Just (xs !! i) else Nothing

instance Ord k => Container (Map.Map k v) where
  type Key (Map.Map k v) = k
  lookupC = Map.lookup

>>> lookupC 1 "abc"
Just 'b'
>>> lookupC "b" (Map.fromList [("a", 1), ("b", 2)])
Just 2
>>> :kind! Elem [Bool]
Elem [Bool] :: *
= Bool
```

see: TypeFamilyDependencies, FunctionalDependencies, DataKinds

@ext TypeFamilyDependencies
{-# LANGUAGE TypeFamilyDependencies #-}

Allows injectivity annotations on type families, as in `type family F a = r | r -> a`.

The annotation `r | r -> a` declares that the result determines the argument,
so GHC can infer `a` from `F a` in the same way a functional dependency lets
it infer class parameters. GHC checks the claim and rejects equations that
would map two arguments to the same result.

`TypeFamilyDependencies` is not part of `GHC2021`. It implies
[[TypeFamilies]].

```haskell
{-# LANGUAGE TypeFamilyDependencies #-}

type family Wrapped a = r | r -> a where
  Wrapped Int = Maybe Int
  Wrapped Bool = [Bool]

class Payload a where
  size :: Wrapped a -> Int

instance Payload Int where
  size = maybe 0 (const 1)

instance Payload Bool where
  size = length

>>> size (Just (3 :: Int))
1
>>> size [True, False]
2
```

In the example, `size` mentions `a` only under `Wrapped`. Without the
annotation GHC cannot tell which `a` a call refers to, and it rejects the
method's type as ambiguous:

```haskell
{-# LANGUAGE TypeFamilies #-}

>>> type family Plain a where { Plain Int = Maybe Int; Plain Bool = [Bool] }
>>> class PlainSize a where { psize :: Plain a -> Int }
error: Couldn't match type 'Plain a0' with 'Plain a'
```

see: TypeFamilies, FunctionalDependencies

## Classes and instances

@ext MultiParamTypeClasses
{-# LANGUAGE MultiParamTypeClasses #-}

Allows classes with more than one type parameter, such as `class Convert a b`.

A multi-parameter class describes a relation between types instead of a
property of one type. Without further information GHC often cannot decide
which instance a call uses, because nothing links the parameters, so these
classes are usually combined with [[FunctionalDependencies]], associated
types or type applications.

`MultiParamTypeClasses` is part of `GHC2021` and implies
`ConstrainedClassMethods`.

```haskell
class Convert a b where
  convert :: a -> b

instance Convert Int String where
  convert = show

instance Convert Bool Int where
  convert b = if b then 1 else 0

>>> convert (42 :: Int) :: String
"42"
>>> convert True + (1 :: Int)
2
```

see: FunctionalDependencies, classes:

@ext FunctionalDependencies
{-# LANGUAGE FunctionalDependencies #-}

Allows functional dependencies on multi-parameter classes, as in `class Collection c e | c -> e`.

`| c -> e` declares that the type *c* determines *e*, so there is at most one
instance for each *c*. GHC uses the dependency to infer *e* as soon as it
knows *c*, which removes the ambiguity that plain multi-parameter classes
suffer from. The `mtl` classes use them, as in `MonadState s m | m -> s`.
Associated type families express the same relation, and newer code often
uses them instead.

`FunctionalDependencies` is not part of `GHC2021`. It implies
[[MultiParamTypeClasses]].

```haskell
{-# LANGUAGE FunctionalDependencies #-}

class Collection c e | c -> e where
  cinsert :: e -> c -> c
  ctoList :: c -> [e]

newtype IntBag = IntBag [Int]

instance Collection IntBag Int where
  cinsert x (IntBag xs) = IntBag (x : xs)
  ctoList (IntBag xs) = xs

>>> ctoList (cinsert 1 (cinsert 2 (IntBag [])))
[1,2]
```

In the example, the literals `1` and `2` get the type `Int` from the
dependency. Without it, GHC would report an ambiguous type for them.

see: MultiParamTypeClasses, TypeFamilies, control-monad-state:

@ext FlexibleInstances
{-# LANGUAGE FlexibleInstances #-}

Allows instance heads with concrete types or repeated variables in argument position, such as `instance C [Char]`.

Haskell 2010 requires an instance head to be a type constructor applied to
distinct type variables (`instance C [a]`, `instance C (Maybe a)`).
`FlexibleInstances` lifts that, so you can write `instance C (Maybe Int)` or
`instance C (a, a)`, and instances for type synonyms such as `String`.
Overlap with more general instances is still an error unless the instances
carry overlap pragmas.

`FlexibleInstances` is part of `GHC2021` and implies `TypeSynonymInstances`.

```haskell
class Describe a where
  describe :: a -> String

instance Describe String where
  describe s = "text: " ++ s

instance Describe (Maybe Int) where
  describe m = "maybe an int: " ++ show m

>>> describe "hi"
"text: hi"
>>> describe (Just (3 :: Int))
"maybe an int: Just 3"
```

see: FlexibleContexts, UndecidableInstances, pragmas:OVERLAPPING

@ext FlexibleContexts
{-# LANGUAGE FlexibleContexts #-}

Allows constraints with arbitrary types in contexts, such as `Show [a]` or `MonadState Int m`.

Haskell 2010 only allows constraints of the form `C a` or `C (a t1 ... tn)`
on type variables. Constraints with concrete types appear as soon as you use
multi-parameter classes like the `mtl` ones, and GHC infers them for local
definitions, so this extension is needed in most real code.

`FlexibleContexts` is part of `GHC2021`.

```haskell
showAll :: Show (f Int) => [f Int] -> [String]
showAll = map show

>>> showAll [Just 1, Nothing]
["Just 1","Nothing"]
```

see: FlexibleInstances

@ext UndecidableInstances
{-# LANGUAGE UndecidableInstances #-}

Lifts the termination checks on instance declarations and type family equations.

GHC normally requires that each constraint in an instance context is smaller
than the instance head and that type family equations recurse on smaller
arguments, which guarantees that instance resolution terminates. Some useful
instances break those rules, for example an instance whose context mentions
a type family or a class applied to the same variables. With the extension
GHC accepts them and limits resolution with a depth counter
(`-freduction-depth`) instead. A loop in the instances then shows up as a
"reduction stack overflow" compile error.

`UndecidableInstances` is not part of `GHC2021`.

The example also turns on `MonoLocalBinds`. Without it, GHC warns
(`-Wsimplifiable-class-constraints`) that a `ShowOrd a` constraint in a
signature could be simplified using the instance.

```haskell
{-# LANGUAGE UndecidableInstances, MonoLocalBinds #-}

class (Show a, Ord a) => ShowOrd a
instance (Show a, Ord a) => ShowOrd a

largest :: ShowOrd a => [a] -> String
largest = show . maximum

>>> largest [3, 1, 2]
"3"
```

`ShowOrd` is a class synonym, which combines two classes under one name and
has an instance for every type that has both. Without the extension that
instance is rejected because its context is no smaller than its head:

```haskell
>>> class (Show a, Ord a) => ShowOrd a
>>> instance (Show a, Ord a) => ShowOrd a
error: The constraint 'Show a' is no smaller than the instance head
```

see: FlexibleInstances, ConstraintKinds

@ext ConstraintKinds
{-# LANGUAGE ConstraintKinds #-}

Treats constraints as types of kind `Constraint`, so they can be named with type synonyms and passed as parameters.

`type Textual a = (Show a, Read a)` defines a synonym for a tuple of
constraints, which then works anywhere a constraint does. A type parameter
can also have kind `Constraint`, which lets you abstract over classes.

`ConstraintKinds` is part of `GHC2021`.

```haskell
import Data.Kind (Type, Constraint)

type Textual a = (Show a, Read a)

roundTrip :: Textual a => a -> a
roundTrip = read . show

data Some (c :: Type -> Constraint) where
  Some :: c a => a -> Some c

showSome :: Some Show -> String
showSome (Some x) = show x

>>> roundTrip (3.5 :: Double)
3.5
>>> map showSome [Some 'x', Some True]
["'x'","True"]
```

see: QuantifiedConstraints, data-proxy-void:

@ext QuantifiedConstraints
{-# LANGUAGE QuantifiedConstraints #-}

Allows `forall` in constraints, as in `(forall x. Show x => Show (f x))`, to require an instance for every type.

A quantified constraint is an implication between instances. It is needed for
types parameterised by a type constructor, where the instance for `T f` must
know that `f x` has an instance whatever `x` is. Before the extension such
code used auxiliary classes like `Show1` from `Data.Functor.Classes`.

`QuantifiedConstraints` is not part of `GHC2021`. It implies
`ExplicitForAll`.

```haskell
{-# LANGUAGE QuantifiedConstraints #-}

data Rose f a = Rose a (f (Rose f a))

instance (Show a, forall x. Show x => Show (f x)) => Show (Rose f a) where
  showsPrec d (Rose a kids) =
    showParen (d > 10) (showString "Rose " . showsPrec 11 a . showString " " . showsPrec 11 kids)

>>> Rose 1 [Rose 2 [], Rose 3 []]
Rose 1 [Rose 2 [],Rose 3 []]
>>> Rose 'a' (Just (Rose 'b' Nothing))
Rose 'a' (Just (Rose 'b' Nothing))
```

see: ConstraintKinds, RankNTypes

@ext DefaultSignatures
{-# LANGUAGE DefaultSignatures #-}

Allows a class method's default implementation to have a more specific type than the method, given with `default`.

The `default` signature adds constraints that only the default
implementation needs. An instance that relies on the default must satisfy
them, and an instance that defines the method itself need not. The usual
application is a default built on `Generic`, which lets users write empty
instances or use `deriving anyclass`.

`DefaultSignatures` is not part of `GHC2021`.

```haskell
{-# LANGUAGE DefaultSignatures #-}

class Describe a where
  describe :: a -> String
  default describe :: Show a => a -> String
  describe x = "value " ++ show x

data Color = Red | Green deriving Show
instance Describe Color

newtype Secret = Secret String
instance Describe Secret where
  describe _ = "<hidden>"

>>> describe Green
"value Green"
>>> describe (Secret "pw")
"<hidden>"
```

see: ext-records-deriving:DeriveAnyClass, classes:

@ext InstanceSigs
{-# LANGUAGE InstanceSigs #-}

Allows type signatures for methods inside instance declarations.

The signature must be the method's type specialised to the instance (or more
general than that). It is documentation that the compiler checks, and with
[[ScopedTypeVariables]] it can bind type variables for use in the method
body.

`InstanceSigs` is part of `GHC2021`.

```haskell
newtype Box a = Box a

instance Functor Box where
  fmap :: (a -> b) -> Box a -> Box b
  fmap f (Box x) = Box (f x)

>>> case fmap (+ 1) (Box 41) of Box n -> n
42
```

see: classes:

## Signatures and inference

@ext PartialTypeSignatures
{-# LANGUAGE PartialTypeSignatures #-}

Allows wildcards `_` in type signatures, whose types GHC infers.

Without the extension a wildcard in a signature is an error, but the error
message reports the type GHC inferred for it, which makes `_` a quick way to
ask for a type. With the extension the signature is accepted and GHC emits a
warning (`-Wpartial-type-signatures`) with the inferred type instead. A
wildcard in the constraint position, `_ => a -> String`, lets GHC infer the
whole context.

`PartialTypeSignatures` is not part of `GHC2021`.

```haskell
{-# LANGUAGE PartialTypeSignatures #-}

>>> :set -Wno-partial-type-signatures
>>> :{
>>> addOne :: _ -> Int
>>> addOne x = x + 1
>>> :}
>>> addOne 41
42
>>> :{
>>> label :: _ => a -> String
>>> label x = "<" ++ show x ++ ">"
>>> :}
>>> label True
"<True>"
>>> :set -Wpartial-type-signatures
```

Without the extension the wildcard is reported as an error that names the
inferred type:

```haskell
>>> :{
>>> addOne :: _ -> Int
>>> addOne x = x + 1
>>> :}
error: Found type wildcard '_' standing for 'Int'
```

see: NamedWildCards, types:

@ext NamedWildCards
{-# LANGUAGE NamedWildCards #-}

Treats type variables that start with an underscore, such as `_a`, as named wildcards in partial type signatures.

All occurrences of the same named wildcard stand for the same type, which
lets you say that two parts of a signature are equal without saying what they
are. It only has an effect together with [[PartialTypeSignatures]] (or in the
error messages GHC produces without it). Without `NamedWildCards`, `_a` is an
ordinary type variable. GHC may still generalise a named wildcard to a type
variable, as it does in the following example.

`NamedWildCards` is part of `GHC2021`.

```haskell
{-# LANGUAGE PartialTypeSignatures #-}

>>> :set -Wno-partial-type-signatures
>>> :{
>>> swapSame :: (_t, _t) -> (_t, _t)
>>> swapSame (x, y) = (y, x)
>>> :}
>>> swapSame ('a', 'b')
('b','a')
>>> :t swapSame
swapSame :: (w, w) -> (w, w)
>>> :set -Wpartial-type-signatures
```

see: PartialTypeSignatures

@ext AllowAmbiguousTypes
{-# LANGUAGE AllowAmbiguousTypes #-}

Accepts type signatures in which a type variable cannot be determined from the argument and result types.

In `name :: Named a => String` nothing at a call site tells GHC which `a` is
meant, so the signature is rejected as ambiguous by default. With
`AllowAmbiguousTypes` it is accepted, and callers choose `a` with a type
application. The combination replaces the older idiom of passing a `Proxy`
argument.

`AllowAmbiguousTypes` is not part of `GHC2021`.

```haskell
{-# LANGUAGE AllowAmbiguousTypes #-}

class Named a where
  name :: String

instance Named Int where name = "Int"
instance Named Bool where name = "Bool"

>>> name @Int
"Int"
>>> [name @Bool, name @Int]
["Bool","Int"]
```

see: TypeApplications

@ext ImplicitParams
{-# LANGUAGE ImplicitParams #-}

Adds implicit parameters `?x`, which are dynamically scoped values passed through constraints.

A function that uses `?verbose` gets the constraint `?verbose :: Bool`, and a
caller binds the value with `let ?verbose = True in ...`. The binding is
passed down to every call that needs it, without appearing in the argument
lists in between. `HasCallStack` is implemented with an implicit parameter.
Implicit parameters are rarely used elsewhere because the binding that applies
depends on where a function is called, which is hard to follow.

`ImplicitParams` is not part of `GHC2021`.

```haskell
{-# LANGUAGE ImplicitParams #-}

greet :: (?name :: String) => String
greet = "hello, " ++ ?name

twice :: (?name :: String) => String
twice = greet ++ " / " ++ greet

>>> let ?name = "ada" in twice
"hello, ada / hello, ada"
```

see: RankNTypes
