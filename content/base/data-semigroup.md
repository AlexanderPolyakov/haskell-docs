---
title: Data.Semigroup
summary: The Semigroup class with the <> operator, the Min, Max, First and Last semigroups, and Arg for arg-min and arg-max.
group: Data
order: 21
module: Data.Semigroup
imports: import Data.Semigroup; import Data.List.NonEmpty (NonEmpty (..))
links: data-monoid, data-list-nonempty
---

A *semigroup* is a type with an associative binary operation, written `<>`.
Unlike a monoid it needs no identity element, which allows instances for
types such as non-empty lists, minimums of unbounded types, and "the first
value seen", where no sensible empty value exists. Every [[data-monoid:Monoid]]
is a semigroup, and `Semigroup` is a superclass of `Monoid`.

```haskell
>>> "ab" <> "cd"
"abcd"
>>> Min 3 <> Min 1 <> Min 2
Min {getMin = 1}
>>> sconcat ("ab" :| ["cd", "e"])
"abcde"
>>> stimes 3 "ab"
"ababab"
```

The Prelude exports `Semigroup` and `<>`. Import this module, usually
unqualified, for [[sconcat]], [[stimes]] and the wrappers below. It also
re-exports `Sum`, `Product`, `All`, `Any`, `Dual` and `Endo`, which are
documented on [[data-monoid:]].

```haskell no-test
import Data.Semigroup (Max (..), Min (..), sconcat, stimes)
```

This module's [[First]] and [[Last]] are different types from the ones in
`Data.Monoid`. Here they wrap a plain value and have no `Monoid` instance.
`Data.Monoid`'s versions wrap a `Maybe` and use `Nothing` as the identity.
If you need both modules, import one of them qualified.

`foldMap` requires a `Monoid`, so it cannot combine the elements of a list
with a plain semigroup. Use [[sconcat]] on a `NonEmpty`, or wrap each element
in `Just`, which turns any semigroup into a monoid:

```haskell
>>> foldMap (Just . Max) [3, 9, 2]
Just (Max {getMax = 9})
>>> foldMap (Just . Max) ([] :: [Integer])
Nothing
```

## The class

@class Semigroup
class Semigroup a

Types with an associative binary operation.

The methods are [[<>]], [[sconcat]] and [[stimes]], and the minimal complete
definition is either `<>` or `sconcat`. The single law is associativity:

- `x <> (y <> z) == (x <> y) <> z`

The law lets `<>` chains be evaluated in any grouping, so a combination can
be split across threads or computed incrementally. Instances in `base`
include lists, `NonEmpty`, `Ordering`, `()`, `Maybe a` (combining the
contents of `Just` values), `Either a b` (the first `Right`), tuples, functions
returning a semigroup, `IO a`, and the wrappers on this page and on
[[data-monoid:]].

```haskell
newtype MaxLen = MaxLen Int deriving Show

instance Semigroup MaxLen where
  MaxLen a <> MaxLen b = MaxLen (max a b)

>>> MaxLen 3 <> MaxLen 7 <> MaxLen 5
MaxLen 7
>>> Left 1 <> Right 'a' <> Right 'b'
Right 'a'
>>> Just [1] <> Nothing <> Just [2]
Just [1,2]
```

see: data-monoid:Monoid

@method <>
(<>) :: Semigroup a => a -> a -> a

Combines two values with the type's associative operation.

The operator is `infixr 6`, so `a <> b <> c` is `a <> (b <> c)`. For lists
this is `++`, which is lazy in its second argument and takes time linear in
the length of the first. For a `Monoid`, [[data-monoid:mappend]] is the
same function.

```haskell
>>> [1, 2] <> [3]
[1,2,3]
>>> LT <> GT
LT
>>> EQ <> GT
GT
>>> (show <> const "!") 42
"42!"
>>> take 4 ([1, 2] <> [3 ..])
[1,2,3,4]
```

`Ordering`'s `<>` returns the first result that is not `EQ`, which is how
lexicographic comparisons are built with `comparing f <> comparing g`.

see: sconcat, stimes, data-monoid:mappend

@method sconcat
sconcat :: Semigroup a => NonEmpty a -> a

Combines all the values of a non-empty list with `<>`.

The default is a right fold. `sconcat` is the semigroup version of
[[data-monoid:mconcat]]. Because the list cannot be empty, it does not need
an identity element.

```haskell
>>> sconcat ([1] :| [[2, 3], [4]])
[1,2,3,4]
>>> sconcat (Max 5 :| [Max 9, Max 2])
Max {getMax = 9}
>>> sconcat (Just [1] :| [Nothing, Just [2]])
Just [1,2]
```

see: <>, data-monoid:mconcat, data-list-nonempty:NonEmpty

@method stimes
stimes :: (Semigroup a, Integral b) => b -> a -> a

Combines a value with itself a given number of times.

`stimes n x` is `x <> x <> ... <> x` with *n* copies. The default
implementation uses repeated squaring, so it takes *O(log n)* applications of
`<>`. A count of zero or less is an error for a plain semigroup, because there
is no identity to return. Instances for monoids such as lists and `Maybe`
return `mempty` for zero, and lists throw for a negative count. Idempotent
semigroups such as `Min` and `Max` return the value unchanged.

```haskell
>>> stimes 3 "ab"
"ababab"
>>> stimes 3 (Sum 4)
Sum {getSum = 12}
>>> stimes 0 "ab"
""
>>> stimes 100 (Max 3)
Max {getMax = 3}
>>> getFirst (stimes 0 (First 1))
*** Exception: stimesIdempotent: positive multiplier expected
```

see: mtimesDefault, stimesMonoid, stimesIdempotent, data-list:replicate

## Minimum and maximum

@type Min
newtype Min a = Min {getMin :: a}
alias: getMin

Wraps a value so that `<>` returns the smaller of the two.

`Min` is a `Semigroup` for any `Ord a`. It is a `Monoid` only when `a` is
also `Bounded`, with `maxBound` as `mempty`. When the two values compare
equal, the left one is kept. `Min` also has `Num`, `Enum`, `Bounded`,
`Functor`, `Applicative` and `Monad` instances.

```haskell
>>> Min 3 <> Min 1
Min {getMin = 1}
>>> getMin (foldMap Min [3, 1, 2] :: Min Int)
1
>>> mempty :: Min Int
Min {getMin = 9223372036854775807}
>>> getMin (sconcat (fmap Min ("pear" :| ["fig", "kiwi"])))
"fig"
```

see: Max, Arg, data-foldable:minimum

@type Max
newtype Max a = Max {getMax :: a}
alias: getMax

Wraps a value so that `<>` returns the larger of the two.

`Max` is a `Semigroup` for any `Ord a` and a `Monoid` when `a` is also
`Bounded`, with `minBound` as `mempty`. It has the same instances as [[Min]].

```haskell
>>> Max 'a' <> Max 'z'
Max {getMax = 'z'}
>>> getMax (foldMap Max [3, 9, 2] :: Max Int)
9
>>> mempty :: Max Int
Max {getMax = -9223372036854775808}
```

To find the largest of a list of `Integer` or `Double`, which are not
`Bounded`, use `maximum` or [[sconcat]] on a `NonEmpty`.

see: Min, Arg, data-foldable:maximum

@type Arg
data Arg a b = Arg a b

Pairs a key with a payload so that comparisons look only at the key.

`Eq` and `Ord` compare only the first field, so `Min (Arg k v)` and
`Max (Arg k v)` find the payload with the smallest or largest key. On ties,
`min` and `max` both keep the left argument. `Arg a` is also a `Functor`,
`Foldable`, `Traversable` and `Bifunctor`, which all act on the payload.

```haskell
>>> Arg 1 'z' == Arg 1 'a'
True
>>> minimum [Arg (length w) w | w <- words "the quick brown fox"]
Arg 3 "the"
>>> Min (Arg 3 'c') <> Min (Arg 1 'a')
Min {getMin = Arg 1 'a'}
>>> Max (Arg 3 'c') <> Max (Arg 3 'a')
Max {getMax = Arg 3 'c'}
```

see: ArgMin, ArgMax, data-ord:comparing

@type ArgMin
type ArgMin a b = Min (Arg a b)
alias: ArgMax

Abbreviates `Min (Arg a b)`. `ArgMax` abbreviates `Max (Arg a b)`.

```haskell
shortest :: NonEmpty String -> ArgMin Int String
shortest = sconcat . fmap (\w -> Min (Arg (length w) w))

>>> shortest ("apple" :| ["fig", "kiwi"])
Min {getMin = Arg 3 "fig"}
>>> (Max (Arg 2 'b') <> Max (Arg 5 'e') :: ArgMax Int Char)
Max {getMax = Arg 5 'e'}
```

see: Arg

## First and last

@type First
newtype First a = First {getFirst :: a}
alias: getFirst

Wraps a value so that `<>` returns the left argument.

`<>` ignores its second argument completely, so it is never evaluated. This
`First` has no identity element and therefore no `Monoid` instance, so it is
used with [[sconcat]], `foldr1`, or inside a `Maybe`. For a `Monoid` that
skips `Nothing`, use [[data-monoid:First]].

```haskell
>>> First 1 <> First 2 <> First 3
First {getFirst = 1}
>>> First 'a' <> undefined
First {getFirst = 'a'}
>>> getFirst (sconcat (fmap First ("x" :| ["y"])))
"x"
>>> Just (First 1) <> Nothing <> Just (First 2)
Just (First {getFirst = 1})
```

see: Last, data-monoid:First

@type Last
newtype Last a = Last {getLast :: a}
alias: getLast

Wraps a value so that `<>` returns the right argument.

`Last` is useful with `Map.insertWith`-style combining functions, or inside a
`Maybe` to keep the most recent value. Like [[First]] it is only a semigroup.

```haskell
>>> Last 1 <> Last 2 <> Last 3
Last {getLast = 3}
>>> Just (Last 1) <> Nothing <> Just (Last 2)
Just (Last {getLast = 2})
```

see: First, data-monoid:Last

## Monoid helpers

@type WrappedMonoid
newtype WrappedMonoid m = WrapMonoid {unwrapMonoid :: m}
alias: WrapMonoid, unwrapMonoid

Wraps a `Monoid` and gives it a `Semigroup` instance that uses `mappend`.

The wrapper dates from before `Semigroup` was a superclass of `Monoid`, when a
monoid was not automatically a semigroup. It is rarely needed now.

```haskell
>>> WrapMonoid "ab" <> WrapMonoid "cd"
WrapMonoid {unwrapMonoid = "abcd"}
>>> unwrapMonoid (mempty :: WrappedMonoid [Int])
[]
```

see: data-monoid:Monoid

@fn cycle1
cycle1 :: Semigroup m => m -> m

Combines a value with itself infinitely, `x <> x <> x <> ...`.

The result is only useful when `<>` is lazy in its second argument, as for
lists, where `cycle1` is `cycle`. For a strict semigroup such as `Sum` it
does not terminate.

```haskell
>>> take 7 (cycle1 "abc")
"abcabca"
>>> First 1 <> cycle1 (First 2)
First {getFirst = 1}
```

see: data-list:cycle

@fn diff
diff :: Semigroup m => m -> Endo m

Turns a value into a function that prepends it with `<>`.

`appEndo (diff x) y` is `x <> y`. Composing the functions with `<>` on
[[data-monoid:Endo]] and applying the result once reassociates a chain of
`<>` to the right, which avoids the quadratic cost of left-nested list
appends.

```haskell
>>> appEndo (diff "ab" <> diff "cd") "!"
"abcd!"
>>> appEndo (foldMap diff ["x", "y", "z"]) ""
"xyz"
```

see: data-monoid:Endo

@fn mtimesDefault
mtimesDefault :: (Integral b, Monoid a) => b -> a -> a

Combines a monoid value with itself a given number of times, returning `mempty` for zero.

It is `stimes` for monoids, and it accepts a count of zero. A negative count
throws, as for [[stimes]].

```haskell
>>> mtimesDefault 3 "ab"
"ababab"
>>> mtimesDefault 0 "ab"
""
>>> mtimesDefault 2 (Sum 5)
Sum {getSum = 10}
```

see: stimes, stimesMonoid

## Implementing stimes

These functions are meant for writing the [[stimes]] method of an instance.

@fn stimesMonoid
stimesMonoid :: (Integral b, Monoid a) => b -> a -> a

Implements `stimes` for a monoid by repeated squaring, returning `mempty` for zero.

A negative count throws an exception. Use it as `stimes = stimesMonoid` in
the `Semigroup` instance of a type that also has a `Monoid` instance.

```haskell
>>> stimesMonoid 3 "xy"
"xyxyxy"
>>> stimesMonoid 0 "xy"
""
```

see: stimes, stimesIdempotentMonoid

@fn stimesIdempotent
stimesIdempotent :: Integral b => b -> a -> a

Implements `stimes` for an idempotent semigroup, where `x <> x == x`, by returning the value.

It throws an exception for a count of zero or less.

```haskell
>>> stimesIdempotent 5 (Max 3)
Max {getMax = 3}
>>> getMax (stimesIdempotent 0 (Max 3))
*** Exception: stimesIdempotent: positive multiplier expected
```

see: stimesIdempotentMonoid, stimes

@fn stimesIdempotentMonoid
stimesIdempotentMonoid :: (Integral b, Monoid a) => b -> a -> a

Implements `stimes` for an idempotent monoid, returning the value for a positive count and `mempty` for zero.

It throws an exception for a negative count.

```haskell
>>> stimesIdempotentMonoid 5 (Max 3 :: Max Int)
Max {getMax = 3}
>>> stimesIdempotentMonoid 0 (Max 3 :: Max Int)
Max {getMax = -9223372036854775808}
```

see: stimesIdempotent, stimes
