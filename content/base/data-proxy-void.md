---
title: Proxy, Void, Coerce and Kind
summary: Proxy for passing types as values, the empty type Void, zero-cost newtype conversion with coerce, and the kinds Type and Constraint.
group: Data
order: 23
module: Data.Proxy, Data.Void, Data.Coerce, Data.Kind
imports: import Data.Proxy; import Data.Void; import Data.Coerce; import Data.Kind
links: data-functor, data-monoid
---

This page documents four small modules that deal with types more than with
values. They are mostly used in type-level and generic code, and none of
them is exported by the Prelude.

| module | provides |
|---|---|
| `Data.Proxy` | [[Proxy]], a value that carries only a type, for passing types to functions |
| `Data.Void` | [[Void]], the type with no values, and [[absurd]] for eliminating it |
| `Data.Coerce` | [[coerce]], which converts between types with the same runtime representation |
| `Data.Kind` | [[Type]] and [[Constraint]], the kinds of ordinary types and of class constraints |

```haskell no-test
import Data.Proxy (Proxy (..))
import Data.Void (Void, absurd)
import Data.Coerce (coerce)
import Data.Kind (Type, Constraint)
```

Since the `TypeApplications` extension, which `GHC2021` turns on, many uses
of `Proxy` can be written as a type argument instead, as in `maxBound @Int`.
`Proxy` is still needed when a function has to receive a type as an ordinary
argument, for example to pass it on or to store it.

## Proxy

@type Proxy
data Proxy t = Proxy
module: Data.Proxy

Carries a type parameter and no data, so that a type can be passed to a function as a value.

`t` can have any kind, so `Proxy Int`, `Proxy Maybe` and `Proxy "name"` (with
`DataKinds`) are all valid. Functions that need to know a type without having
a value of it take a `Proxy` argument, as `typeRep` and `symbolVal` do. All
`Proxy t` values are equal, and `Proxy` has the `Eq`, `Ord`, `Show`, `Read`,
`Enum`, `Bounded`, `Semigroup` and `Monoid` instances along with `Functor`,
`Applicative`, `Monad`, `Foldable` and `Traversable`, which treat it as an
empty container.

```haskell
import Data.Typeable (typeRep)

>>> Proxy :: Proxy Int
Proxy
>>> typeRep (Proxy :: Proxy (Maybe Bool))
Maybe Bool
>>> typeRep (Proxy @[Int])
[Int]
>>> length (Proxy :: Proxy Char)
0
```

```haskell
class Named a where
  name :: Proxy a -> String

instance Named Int where
  name _ = "Int"

instance Named Bool where
  name _ = "Bool"

>>> name (Proxy :: Proxy Bool)
"Bool"
>>> name (Proxy @Int)
"Int"
```

see: asProxyTypeOf, KProxy

@type KProxy
data KProxy t = KProxy
module: Data.Proxy

Carries a kind, in the way [[Proxy]] carries a type.

`KProxy` predates `PolyKinds`, which made `Proxy` itself kind-polymorphic.
It is kept for compatibility and new code has no reason to use it.

```haskell
>>> :kind KProxy
KProxy :: * -> *
>>> :t (KProxy :: KProxy Bool)
(KProxy :: KProxy Bool) :: KProxy Bool
```

see: Proxy

@fn asProxyTypeOf
asProxyTypeOf :: a -> proxy a -> a

Returns the first argument unchanged, with its type fixed to the type parameter of the second.

This is `asTypeOf` for proxies. The second argument can be any type
constructor applied to `a`, not only `Proxy`, and it is never evaluated.

```haskell
>>> asProxyTypeOf 3 (Proxy :: Proxy Double)
3.0
>>> maxBound `asProxyTypeOf` (Proxy @Int)
9223372036854775807
>>> asProxyTypeOf 3 (undefined :: Maybe Integer)
3
```

see: Proxy, prelude-core:asTypeOf

## Void

@type Void
data Void
module: Data.Void

Represents the empty type, which has no values other than bottom.

A value of type `Void` cannot be constructed, so a function that returns
`Void` can never return, and a branch that holds a `Void` can never be
reached. This makes `Void` useful as a type argument that rules a case out.
For example, `Either Void a` always holds a `Right`, and an action of type `IO Void` runs
forever or throws. `Void` has `Eq`, `Ord`, `Show`, `Read` and `Semigroup`
instances, which can never be called with a real value.

```haskell
>>> either absurd id (Right 3 :: Either Void Int)
3
>>> :t (undefined :: Void)
(undefined :: Void) :: Void
```

see: absurd, vacuous

@fn absurd
absurd :: Void -> a
module: Data.Void

Returns a value of any type from a value of type `Void`, which cannot exist.

Because there is no `Void` value, `absurd` is never really called. It
completes a `case` or an `either` when the type checker cannot see that a
branch is impossible. Compare the `EmptyCase` extension, which allows
`case v of {}`.

```haskell
safeValue :: Either Void Int -> Int
safeValue = either absurd id

>>> safeValue (Right 42)
42
>>> :t absurd :: Void -> String
absurd :: Void -> String :: Void -> String
```

see: Void, vacuous

@fn vacuous
vacuous :: Functor f => f Void -> f a
module: Data.Void

Changes the type of a structure that can hold no values to any element type.

`vacuous` is `fmap absurd`. A structure such as `[Void]` or `Maybe Void` can
only be empty, so it can safely be given any element type.

```haskell
>>> vacuous (Nothing :: Maybe Void) :: Maybe Int
Nothing
>>> vacuous ([] :: [Void]) :: String
""
>>> vacuous (Left "err" :: Either String Void) :: Either String Bool
Left "err"
```

see: absurd

## Coercion

@fn coerce
coerce :: Coercible a b => a -> b
module: Data.Coerce

Converts a value between two types that have the same runtime representation, at no cost.

The typical use is to wrap or unwrap a `newtype`, including inside other
types, without traversing anything. `map getSum xs` walks the list and
allocates a new one, but `coerce xs` returns the same list at a new type. The
conversion is checked at compile time. GHC solves the [[Coercible]]
constraint only if the two types are representationally equal, so
`coerce` between unrelated types is a type error.

```haskell
import Data.Monoid (Sum (..))

>>> coerce (Sum (3 :: Int)) :: Int
3
>>> coerce [Sum 1, Sum 2 :: Sum Int] :: [Int]
[1,2]
>>> coerce (Just (1 :: Int)) :: Maybe (Sum Int)
Just (Sum {getSum = 1})
>>> coerce (1 :: Int) :: Bool
error: Couldn't match representation of type Int with that of Bool
```

The result type usually needs an annotation, because `coerce` alone does not
determine it. With `TypeApplications`, write `coerce @[Sum Int] @[Int]`.

see: Coercible

@class Coercible
class Coercible a b
module: Data.Coerce

Holds when values of type `a` can be converted to type `b` with [[coerce]].

`Coercible` looks like a class but is solved by the compiler, and you cannot
write instances of it. `Coercible a b` holds if `a` and `b` are the same type,
if one is a newtype whose constructor is in scope and whose underlying type
is coercible to the other, or if both are the same type constructor applied
to arguments that are coercible in each position the constructor's *roles*
allow. A type parameter has the role `representational` by default. Types
such as `Map k v` declare their key parameter `nominal`, which means
`Map (Sum Int) v` cannot be coerced to `Map Int v`, because the two key types
could have different `Ord` instances.

```haskell
import Data.Monoid (Sum (..))

toInts :: Coercible a Int => [a] -> [Int]
toInts = coerce

>>> toInts [Sum 4, Sum 5 :: Sum Int]
[4,5]
>>> toInts [1, 2 :: Int]
[1,2]
```

see: coerce

## Kinds

@type Type
type Type = TYPE LiftedRep
module: Data.Kind

Represents the kind of ordinary types, the types that have values.

`Int`, `Maybe Bool` and `[Char] -> Int` all have kind `Type`, while `Maybe`
has kind `Type -> Type`. GHCi prints `Type` as `*`, which is a legacy synonym
that is still enabled by default. Use `Type` in kind signatures.

```haskell
type Wrapper :: (Type -> Type) -> Type -> Type
newtype Wrapper f a = Wrapper (f a)

>>> :kind Int
Int :: *
>>> :kind Maybe
Maybe :: * -> *
>>> :kind Wrapper
Wrapper :: (* -> *) -> * -> *
```

see: Constraint, Proxy

@type Constraint
type Constraint = CONSTRAINT LiftedRep
module: Data.Kind

Represents the kind of class constraints, such as `Eq a` and `Monad m`.

Naming the kind lets you write type synonyms and type families that stand for
constraints, which needs the `ConstraintKinds` extension (on in `GHC2021`).

```haskell
type Textual :: Type -> Constraint
type Textual a = (Show a, Read a)

roundTrip :: Textual a => a -> a
roundTrip = read . show

>>> roundTrip (3 :: Int)
3
>>> :kind Show
Show :: * -> Constraint
```

see: Type

@type FUN
data FUN n a b
module: Data.Kind

Represents the function type constructor, indexed by a multiplicity.

`FUN` exists for the `LinearTypes` extension. `FUN 'Many a b` is the ordinary
function type `a -> b`, and `FUN 'One a b` is the linear function type
`a %1 -> b`. Ordinary code writes the arrows and never mentions `FUN`.

```haskell
{-# LANGUAGE DataKinds #-}
import GHC.Types (Multiplicity (..))

>>> :kind FUN
FUN :: forall (n :: Multiplicity) -> * -> * -> *
>>> (negate :: FUN 'Many Int Int) 3
-3
```

see: Type
