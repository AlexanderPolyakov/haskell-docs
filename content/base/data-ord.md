---
title: Data.Eq and Data.Ord
summary: The Eq and Ord classes, the Ordering type, and helpers for comparing by key and in reverse.
group: Data
order: 9
module: Data.Ord, Data.Eq
imports: import Data.Ord; import Data.List (sortBy, sortOn)
links: data-list, data-foldable
---

`Eq` and `Ord` are the classes behind `==` and `compare`. Haskell has no
reference equality and no universal comparison, so every comparison goes
through an instance of one of these classes, and comparing values of a type
with no instance is a compile error.

```haskell
>>> (1, "abc") == (1, "abc")
True
>>> compare [1, 2] [1, 3]
LT
>>> id == id
error: No instance for (Eq (a0 -> a0))
```

Both classes, their methods and the `Ordering` type are exported by the
Prelude, and `Data.Eq` exports nothing else. Import `Data.Ord` for
[[comparing]], [[Down]] and [[clamp]].

Most instances are derived. A derived `Eq` compares constructors and then
fields in order, and a derived `Ord` orders values first by the position of
their constructor in the declaration and then lexicographically by their
fields. Lists, tuples, `Maybe` and `Either` use the same rules, so strings
compare lexicographically and `Nothing` is less than any `Just`.

```haskell
data Size = Small | Medium | Large
  deriving (Eq, Ord, Show)

>>> Small < Large
True
>>> maximum [Medium, Small, Large, Small]
Large
>>> compare (Just Small) Nothing
GT
```

Sorting by a key, or in descending order, is done with [[comparing]],
[[Down]] and the `Monoid` instance of [[Ordering]]:

```haskell
>>> sortOn Down [3, 1, 2]
[3,2,1]
>>> sortBy (comparing length <> compare) ["bb", "a", "ab", "c"]
["a","c","ab","bb"]
```

## Equality

@class Eq
class Eq a
module: Data.Eq

Types whose values can be compared for equality with `==` and `/=`.

The minimal complete definition is either `==` or `/=`, and each has a
default in terms of the other. Instances are expected to satisfy these laws,
which the compiler does not check:

- Reflexivity: `x == x` is `True`.
- Symmetry: `x == y` is the same as `y == x`.
- Transitivity: if `x == y` and `y == z`, then `x == z`.
- Negation: `x /= y` is `not (x == y)`.

`Double` and `Float` break reflexivity, because IEEE 754 says that NaN is not
equal to itself. Functions have no `Eq` instance, and neither do `IO`
actions or `IORef` contents, although `IORef` itself has one that compares
references.

```haskell
>>> 'a' == 'a'
True
>>> let nan = 0 / 0 :: Double in nan == nan
False
```

see: Ord

@method ==
(==) :: Eq a => a -> a -> Bool
alias: /=
module: Data.Eq

Returns `True` if the two arguments are equal. `/=` returns `True` if they are not.

Both operators have precedence 4 and are non-associative, so `a == b == c`
does not parse. A derived instance evaluates only as much of each argument as
it needs to find the first difference.

```haskell
>>> [1, 2, 3] == [1, 2, 3]
True
>>> "a" /= "b"
True
>>> [1, undefined] == [2, undefined]
False
>>> 1 == 1 == True
error: Precedence parsing error
```

see: compare, data-foldable:elem

## Ordering

@class Ord
class Eq a => Ord a

Types whose values are totally ordered.

The minimal complete definition is either [[compare]] or [[<=]]. Every
other method has a default in terms of these two. A hand-written instance
usually defines `compare` and, in rare cases, the other methods for speed.
`Ord` has `Eq` as a superclass, and `compare x y == EQ` is expected to agree
with `x == y`. The laws are those of a total order:

- Comparability: `x <= y || y <= x` is `True`.
- Transitivity: if `x <= y` and `y <= z`, then `x <= z`.
- Reflexivity: `x <= x` is `True`.
- Antisymmetry: if `x <= y` and `y <= x`, then `x == y`.

`Double` and `Float` break these laws for NaN. Every comparison with NaN using
`<`, `<=`, `>` or `>=` returns `False`, and `compare` returns `GT`, so sorting
or taking the maximum of a list that contains NaN gives an order-dependent
result.

```haskell
>>> 'a' < 'b'
True
>>> let nan = 0 / 0 :: Double in (nan < 1, nan > 1, compare nan 1)
(False,False,GT)
>>> let nan = 0 / 0 :: Double in (max nan 1, max 1 nan)
(NaN,1.0)
```

The `Ord` instance determines the order of keys in `Data.Map` and
`Data.Set`, so a broken instance gives a corrupt map.

see: Eq, comparing, data-map:

@method compare
compare :: Ord a => a -> a -> Ordering

Compares two values and returns `LT`, `EQ` or `GT`.

`compare x y` is `LT` when *x* is less than *y*. Combined with the
`Ordering` monoid, `compare` builds multi-key comparisons, as shown in the
entry for [[Ordering]].

```haskell
>>> compare 1 2
LT
>>> compare "b" "abc"
GT
>>> compare (2, 'a') (2, 'a')
EQ
```

see: comparing, Ordering

@method <
(<) :: Ord a => a -> a -> Bool
alias: <=, >, >=

Returns `True` if the first argument is less than the second. `<=`, `>` and `>=` work in the same way.

All four operators have precedence 4 and are non-associative, so
`0 < x < 10` does not parse and you write `0 < x && x < 10`.

```haskell
>>> 1 < 2
True
>>> "apple" <= "apricot"
True
>>> [3] > [2, 9, 9]
True
>>> 'z' >= 'a'
True
```

see: compare, clamp

@method max
max :: Ord a => a -> a -> a
alias: min

Returns the larger of two values. `min` returns the smaller.

When the two values are equal according to `Ord`, the default definitions
make `max` return its second argument and `min` its first. This matters only
for types whose equal values can still be told apart.

```haskell
>>> max 3 7
7
>>> min "pear" "apple"
"apple"
>>> max (1, 'a') (1, 'b')
(1,'b')
```

To find the largest element of a collection, use `maximum` from
[[data-foldable:]].

see: clamp, maximum, minimum

@type Ordering
data Ordering = LT | EQ | GT
alias: LT, EQ, GT

Represents the result of a comparison, which is less than, equal or greater than.

`Ordering` has instances of `Eq`, `Ord`, `Show`, `Read`, `Enum`, `Bounded`,
`Semigroup` and `Monoid`. The `Semigroup` instance returns the left operand
unless it is `EQ`, in which case it returns the right one. This makes `<>`
the "then compare by" operator for multi-key sorts, and because functions
returning a monoid are themselves monoids, it also combines comparison
functions directly.

```haskell
>>> LT <> GT
LT
>>> EQ <> GT
GT
>>> compare 1 1 <> compare 'b' 'a'
GT
>>> sortBy (comparing length <> compare) ["bb", "a", "ab", "c"]
["a","c","ab","bb"]
```

see: compare, comparing

## Comparing by key

@fn comparing
comparing :: Ord a => (b -> a) -> b -> b -> Ordering

Compares two values by the result of applying a function to each.

`comparing f x y` is `compare (f x) (f y)`. It is meant as the argument to
`sortBy`, `maximumBy`, `minimumBy` and `insertBy`. The key is computed again
for every comparison, so for an expensive key `sortOn` is faster, because it
computes each key once.

```haskell
>>> sortBy (comparing snd) [(1, 'c'), (2, 'a'), (3, 'b')]
[(2,'a'),(3,'b'),(1,'c')]
>>> sortBy (comparing negate) [1, 3, 2]
[3,2,1]
>>> sortBy (comparing fst <> comparing (Down . snd)) [(1, 'a'), (2, 'b'), (1, 'b')]
[(1,'b'),(1,'a'),(2,'b')]
```

see: data-function:on, data-list:sortOn, data-foldable:maximumBy

@type Down
newtype Down a = Down {getDown :: a}
alias: getDown

Wraps a value so that its `Ord` instance is reversed.

`compare (Down x) (Down y)` is `compare y x`. `Down` is the standard way to
sort in descending order, or by one key ascending and another descending. It
also has `Num`, `Semigroup`, `Monoid`, `Functor`, `Applicative`, `Monad`,
`Foldable` and `Traversable` instances that pass through to the wrapped
value. Since base 4.15 its `Show` instance prints `Down x` instead of record
syntax.

```haskell
>>> Down 1 < Down 2
False
>>> sortOn Down [3, 1, 2]
[3,2,1]
>>> sortOn (\(n, c) -> (Down n, c)) [(1, 'b'), (2, 'a'), (1, 'a')]
[(2,'a'),(1,'a'),(1,'b')]
>>> getDown (minimum [Down 3, Down 5])
5
```

see: comparing, data-list:sortOn

## Bounding

@fn clamp
clamp :: Ord a => (a, a) -> a -> a

Limits a value to the range given by a pair of a lower and an upper bound.

`clamp (lo, hi) x` returns *lo* if *x* is below the range, *hi* if it is
above, and *x* otherwise. It is defined as `min hi (max x lo)`, so the result
is meaningless if *lo* is greater than *hi*. `clamp` was added in base 4.16.

```haskell
>>> clamp (0, 10) 15
10
>>> clamp (0, 10) (-5)
0
>>> clamp (0, 10) 5
5
>>> clamp ('a', 'f') 'z'
'f'
```

see: max, min
