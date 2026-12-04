---
title: Data.Monoid
summary: The Monoid class, and newtype wrappers such as Sum, Any, First and Endo that select a monoid for a type.
group: Data
order: 20
module: Data.Monoid
imports: import Data.Monoid
links: data-semigroup, data-foldable
---

A *monoid* is a type with an associative binary operation, `<>`, and an
identity element, `mempty`. Lists and strings with concatenation, numbers
with addition, and booleans with `&&` are monoids. Generic code uses the class
to combine any number of values, and `foldMap` from [[data-foldable:]] maps
every element of a structure to a monoid and combines the results.

```haskell
>>> [1, 2] <> [3]
[1,2,3]
>>> mempty :: String
""
>>> mconcat ["ab", "cd", "ef"]
"abcdef"
>>> foldMap show [1, 2, 3]
"123"
```

The Prelude exports `Monoid`, its methods and the `Semigroup` class with
`<>`. Import this module for the newtype wrappers, usually unqualified:

```haskell no-test
import Data.Monoid (Sum (..), Any (..), First (..))
```

## Choosing a monoid with a newtype

Many types are monoids in more than one way. Numbers can be added or
multiplied, and booleans can be combined with `&&` or `||`. A type class can
have only one instance per type, so `base` defines a newtype for each choice.
You wrap the values, combine them, and unwrap the result with the field
accessor:

```haskell
>>> getSum (foldMap Sum [1 .. 10])
55
>>> getProduct (foldMap Product [1 .. 5])
120
>>> getAll (foldMap (All . even) [2, 4, 6])
True
>>> getFirst (foldMap (First . Just) "xyz")
Just 'x'
```

The wrappers are newtypes, so wrapping costs nothing at run time, and
[[data-proxy-void:coerce]] converts whole structures between the wrapped and
unwrapped types without traversing them.

| wrapper | `<>` | `mempty` |
|---|---|---|
| [[Sum]] | `+` | `0` |
| [[Product]] | `*` | `1` |
| [[All]] | `&&` | `True` |
| [[Any]] | `||` | `False` |
| [[First]] | first `Just` | `Nothing` |
| [[Last]] | last `Just` | `Nothing` |
| [[Dual]] | `<>` with the arguments swapped | `mempty` |
| [[Endo]] | function composition | `id` |
| [[Alt]] | `<|>` | `empty` |
| [[Ap]] | `liftA2 (<>)` | `pure mempty` |

`Data.Semigroup` re-exports all of these except `First`, `Last` and `Ap`, and
adds `Min`, `Max` and its own `First` and `Last`, which are only semigroups.
See [[data-semigroup:]].

## The class

@class Monoid
class Semigroup a => Monoid a

Types with an associative operation and an identity element for it.

The methods are [[mempty]], [[mappend]] and [[mconcat]], and the minimal
complete definition is `mempty`. The operation itself is `<>` from the
superclass [[data-semigroup:Semigroup]]. Instances must satisfy these laws:

- Right identity: `x <> mempty == x`
- Left identity: `mempty <> x == x`
- Associativity: `x <> (y <> z) == (x <> y) <> z`, which comes from `Semigroup`
- Concatenation: `mconcat == foldr (<>) mempty`

Important instances include lists, `Ordering` (the first non-`EQ` result),
`()`, `Maybe a` for any `Semigroup a`, tuples of monoids, functions `a -> b`
for a monoid `b` (combining the results pointwise), `IO a` for a monoid `a`,
and the `Map`, `Set`, `Text` and `ByteString` types from the libraries.

```haskell
import Data.List (sortBy)
import Data.Ord (comparing)

>>> mempty :: (String, [Int])
("",[])
>>> mconcat [show, const "!"] 5
"5!"
>>> sortBy (comparing length <> compare) ["bb", "a", "ab", "c"]
["a","c","ab","bb"]
>>> Just [1] <> Nothing <> Just [2]
Just [1,2]
```

The `Ordering` and function instances together let you combine comparison
functions with `<>`, as the `sortBy` example shows. The second comparison
only decides ties in the first.

see: data-semigroup:Semigroup, data-foldable:foldMap

@method mempty
mempty :: Monoid a => a

Returns the identity element of the monoid.

```haskell
>>> mempty :: [Int]
[]
>>> getSum mempty
0
>>> mempty :: Ordering
EQ
>>> (mempty :: Int -> String) 3
""
```

see: mconcat

@method mappend
mappend :: Monoid a => a -> a -> a

Combines two values. It is the same as `<>` and exists for historical reasons.

Before `base-4.11`, `Semigroup` was not a superclass of `Monoid` and
`mappend` was the only way to combine monoid values. It now defaults to
`<>`, and a definition that differs from `<>` is a bug. Use `<>` in new code
and do not define `mappend` in new instances.

```haskell
>>> mappend [1] [2]
[1,2]
>>> mappend "ab" "cd" == "ab" <> "cd"
True
```

see: data-semigroup:<>

@method mconcat
mconcat :: Monoid a => [a] -> a

Combines all the values of a list with `<>`, starting from `mempty`.

The default is `foldr (<>) mempty`, which is lazy in the tail of the list
for monoids whose `<>` is lazy in its second argument, such as lists. Some
instances override it with a faster version. To combine the elements of
another `Foldable`, or to map them first, use `fold` or `foldMap` from
[[data-foldable:]].

```haskell
>>> mconcat [[1], [2, 3], []]
[1,2,3]
>>> mconcat ([] :: [String])
""
>>> take 5 (mconcat (repeat "ab"))
"ababa"
```

see: data-foldable:fold, data-foldable:foldMap, data-semigroup:sconcat

## Numbers

@type Sum
newtype Sum a = Sum {getSum :: a}
alias: getSum

Wraps a number so that `<>` adds and `mempty` is `0`.

`Sum` also has `Num`, `Eq`, `Ord`, `Bounded`, `Show` and `Read` instances,
and it is a `Functor`, `Applicative` and `Monad`. Numeric literals can be
used as `Sum` values because of the `Num` instance.

```haskell
>>> Sum 3 <> Sum 4
Sum {getSum = 7}
>>> getSum (foldMap Sum [1 .. 100])
5050
>>> getSum mempty
0
>>> Sum 3 <> 4
Sum {getSum = 7}
```

`foldMap Sum` is lazy in the accumulator like `foldr`. For long lists,
`foldl'` or `sum` is usually faster.

see: Product, data-foldable:sum

@type Product
newtype Product a = Product {getProduct :: a}
alias: getProduct

Wraps a number so that `<>` multiplies and `mempty` is `1`.

`Product` has the same instances as [[Sum]].

```haskell
>>> Product 3 <> Product 4
Product {getProduct = 12}
>>> getProduct (foldMap Product [1 .. 5])
120
>>> getProduct mempty
1
```

see: Sum, data-foldable:product

## Booleans

@type All
newtype All = All {getAll :: Bool}
alias: getAll

Wraps a `Bool` so that `<>` is `&&` and `mempty` is `True`.

`<>` is lazy in its second argument, so a fold stops at the first `False`.

```haskell
>>> All True <> All False
All {getAll = False}
>>> getAll (foldMap (All . even) [2, 4, 6])
True
>>> getAll mempty
True
>>> getAll (foldMap (All . (< 3)) [1 ..])
False
```

see: Any, data-foldable:all

@type Any
newtype Any = Any {getAny :: Bool}
alias: getAny

Wraps a `Bool` so that `<>` is `||` and `mempty` is `False`.

`<>` is lazy in its second argument, so a fold stops at the first `True`.

```haskell
>>> Any False <> Any True
Any {getAny = True}
>>> getAny (foldMap (Any . odd) [2, 4, 6])
False
>>> getAny mempty
False
>>> getAny (foldMap (Any . (> 3)) [1 ..])
True
```

see: All, data-foldable:any

## Maybe

@type First
newtype First a = First {getFirst :: Maybe a}
alias: getFirst

Wraps a `Maybe` so that `<>` returns the leftmost `Just`, with `Nothing` as the identity.

`<>` is lazy in its second argument when the first is a `Just`. The same
result can be had with `<|>` on `Maybe` or with `asum`, which do not need a
wrapper.

`Data.Semigroup` exports a different type named `First`, which wraps any
value and has no identity. The two clash if both modules are imported
unqualified.

```haskell
>>> getFirst (First Nothing <> First (Just 1) <> First (Just 2))
Just 1
>>> getFirst (foldMap (First . Just) "xyz")
Just 'x'
>>> getFirst (mempty :: First Int)
Nothing
>>> getFirst (First (Just 1) <> undefined)
Just 1
```

see: Last, Alt, data-semigroup:First, control-applicative:<|>

@type Last
newtype Last a = Last {getLast :: Maybe a}
alias: getLast

Wraps a `Maybe` so that `<>` returns the rightmost `Just`, with `Nothing` as the identity.

A fold with `Last` has to look at the whole structure, so it does not
terminate on an infinite one.

```haskell
>>> getLast (Last (Just 1) <> Last Nothing <> Last (Just 3))
Just 3
>>> getLast (Last (Just 1) <> Last Nothing)
Just 1
>>> getLast (foldMap (Last . Just) "xyz")
Just 'z'
```

see: First, data-semigroup:Last

## Other wrappers

@type Dual
newtype Dual a = Dual {getDual :: a}
alias: getDual

Wraps a monoid so that `<>` combines its arguments in the opposite order.

`Dual x <> Dual y` is `Dual (y <> x)`. It is used to reverse the order of a
fold, as in the default definition of `foldl` in terms of `foldMap`.

```haskell
>>> getDual (Dual "ab" <> Dual "cd")
"cdab"
>>> getDual (foldMap (Dual . show) [1, 2, 3])
"321"
```

see: Endo

@type Endo
newtype Endo a = Endo {appEndo :: a -> a}
alias: appEndo

Wraps a function from a type to itself so that `<>` composes and `mempty` is `id`.

`Endo f <> Endo g` is `Endo (f . g)`, so the rightmost function is applied
first. `appEndo` applies the composed function. A common use is to collect a
sequence of updates with `foldMap` and apply them all at once. `Endo` has no
`Show` instance, because functions cannot be shown.

```haskell
>>> appEndo (Endo (+ 1) <> Endo (* 2)) 5
11
>>> appEndo (foldMap Endo [(+ 1), (* 2)]) 5
11
>>> appEndo mempty 'x'
'x'
>>> appEndo (foldMap (Endo . (:)) "abc") ""
"abc"
```

The last example builds a list with constant-time appends, which is the idea
behind difference lists and `ShowS`.

see: Dual, data-semigroup:diff, data-function:.

@type Alt
newtype Alt f a = Alt {getAlt :: f a}
alias: getAlt

Wraps an `Alternative` so that `<>` is `<|>` and `mempty` is `empty`.

For `Maybe` this gives the first `Just`, like [[First]]. For lists it
concatenates, which is what the list monoid already does. Use `Alt` when you
want a monoid from the `Alternative` instance of a type, such as a parser.

```haskell
>>> getAlt (Alt Nothing <> Alt (Just 1) <> Alt (Just 2))
Just 1
>>> getAlt (foldMap (Alt . pure) [1, 2, 3]) :: [Int]
[1,2,3]
>>> getAlt (mempty :: Alt Maybe Int)
Nothing
```

see: First, control-applicative:Alternative

@type Ap
newtype Ap f a = Ap {getAp :: f a}
alias: getAp

Wraps an applicative value so that `<>` runs both effects and combines the results.

`Ap x <> Ap y` is `Ap (liftA2 (<>) x y)`, and `mempty` is `Ap (pure mempty)`.
For `Maybe`, the result is `Nothing` if either side is `Nothing`. For `IO`,
both actions run in order and their results are combined.

```haskell
>>> getAp (Ap (Just "a") <> Ap (Just "b"))
Just "ab"
>>> getAp (Ap (Just "a") <> Ap Nothing)
Nothing
>>> getAp (foldMap (Ap . Just . Sum) [1, 2, 3])
Just (Sum {getSum = 6})
>>> getAp (mempty :: Ap Maybe String)
Just ""
```

`IO a` and functions already have this monoid directly, so `Ap` is mostly
needed for types whose own `Semigroup` instance does something else, such as
`Maybe`.

see: Alt, control-applicative:liftA2
