---
title: Data.Array
summary: Immutable boxed arrays indexed by any Ix type, with bulk construction and update.
group: Other
order: 1
module: Data.Array
package: array
imports: import Data.Array
links: data-list
---

`Data.Array` provides immutable arrays with constant-time indexing. It comes
from the `array` package, which ships with GHC. The index type can be anything
with an [[Ix]] instance, so `Int`, `Char`, `Bool` and tuples of them all work,
and a two-dimensional array is an array indexed by pairs.

```haskell
>>> let grid = listArray ((0, 0), (1, 2)) "abcdef" :: Array (Int, Int) Char
>>> grid ! (1, 0)
'd'
>>> bounds grid
((0,0),(1,2))
```

The module is usually imported unqualified. An array carries its bounds, a
pair of the lowest and highest index, and both bounds are inclusive. Unlike
arrays in C or Python, the lower bound can be anything, so `listArray (1, 10)`
gives a one-based array.

The elements are boxed and lazy. An array can therefore be defined in terms
of itself, which is the standard way to write dynamic programming in Haskell:

```haskell
fibs :: Array Int Integer
fibs = listArray (0, 90) [f i | i <- [0 .. 90]]
  where
    f 0 = 0
    f 1 = 1
    f i = fibs ! (i - 1) + fibs ! (i - 2)

>>> fibs ! 90
2880067194370816120
```

Every update function copies the whole array, so [[//]] costs *O(n)* no matter
how few elements change. For many small updates, collect them into one call,
use `Data.Map` or `Data.Sequence`, or use the mutable arrays in
`Data.Array.ST` and `Data.Array.IO` from the same package. For unboxed,
strict elements, `Data.Array.Unboxed` provides `UArray` with the same
interface.

Indexing outside the bounds throws an exception. Construction functions
throw the same exception for an association whose index is out of range.

## The array type

@type Array
data Array i e

Represents an immutable array with indices of type `i` and elements of type `e`.

The constructor is not exported. Arrays are built with [[array]],
[[listArray]] and [[accumArray]]. `Array i` is a `Functor`, `Foldable` and
`Traversable`, and the folds visit the elements in index order. `Eq` and
`Ord` compare the bounds first and then the elements. `Show` prints an array as
a call to [[array]] with its association list.

```haskell
>>> listArray (0, 2) "abc"
array (0,2) [(0,'a'),(1,'b'),(2,'c')]
>>> fmap succ (listArray (0, 2) "abc")
array (0,2) [(0,'b'),(1,'c'),(2,'d')]
>>> sum (listArray (1, 3) [1, 2, 3 :: Int])
6
>>> listArray (0, 1) "ab" < listArray (0, 1) "ac"
True
```

see: array, listArray

## Construction

@fn array
array :: Ix i => (i, i) -> [(i, e)] -> Array i e

Builds an array with the given bounds from a list of index and value pairs.

The list does not need to be in index order. An index missing from the list
leaves an undefined element, which throws when you read it. An index outside
the bounds throws when the array is evaluated. When an index appears more than
once, GHC keeps the last value, but the Haskell Report leaves this undefined,
so portable code should not rely on it.

The construction is *O(n)* in the number of indices. The values stay lazy, so
they can refer to the array itself.

```haskell
>>> array (1, 3) [(3, 'c'), (1, 'a'), (2, 'b')]
array (1,3) [(1,'a'),(2,'b'),(3,'c')]
>>> array (1, 3) [(1, 'a'), (3, 'c')] ! 2
*** Exception: (Array.!): undefined array element
>>> array (1, 2) [(1, 'a'), (3, 'c')] ! 1
*** Exception: Ix{Integer}.index: Index (3) out of range ((1,2))
```

see: listArray, accumArray

@fn listArray
listArray :: Ix i => (i, i) -> [e] -> Array i e

Builds an array with the given bounds from a list of elements in index order.

Extra list elements are ignored, so the list can be infinite. If the list is
shorter than the range, the remaining elements are undefined and throw when
they are read. If the upper bound is less than the lower bound, the array is
empty.

```haskell
>>> listArray (1, 3) [10, 20, 30] :: Array Int Int
array (1,3) [(1,10),(2,20),(3,30)]
>>> listArray (0, 4) [0, 2 ..] :: Array Int Int
array (0,4) [(0,0),(1,2),(2,4),(3,6),(4,8)]
>>> listArray (1, 5) [1, 2] ! 4 :: Int
*** Exception: (Array.!): undefined array element
>>> listArray (1, 0) [] :: Array Int Int
array (1,0) []
```

see: array, elems

@fn accumArray
accumArray :: Ix i => (e -> a -> e) -> e -> (i, i) -> [(i, a)] -> Array i e

Builds an array by combining the values for each index with a function, starting from an initial value.

`accumArray f z bounds assocs` starts with *z* at every index and, for each
pair `(i, x)` in the list, from left to right, replaces the element at *i*
with `f old x`. It builds histograms and adjacency lists in one pass. An index
outside the bounds throws.

In GHC the accumulation is strict in the result of *f*, so it does not build
chains of thunks.

```haskell
>>> accumArray (+) 0 (0, 3) [(0, 1), (2, 5), (0, 10)] :: Array Int Int
array (0,3) [(0,11),(1,0),(2,5),(3,0)]
>>> accumArray (flip (:)) [] ('a', 'c') [('a', 1), ('c', 2), ('a', 3)] :: Array Char [Int]
array ('a','c') [('a',[3,1]),('b',[]),('c',[2])]
>>> accumArray (+) 0 (0, 3) [(9, 1)] ! 0 :: Int
*** Exception: Ix{Integer}.index: Index (9) out of range ((0,3))
```

see: accum, array

## Access

@fn !
(!) :: Ix i => Array i e -> i -> e

Returns the element at an index, and throws if the index is outside the bounds.

Indexing takes constant time. The bounds check cannot be turned off through
this module.

```haskell
>>> listArray (0, 4) "hello" ! 1
'e'
>>> listArray ((0, 0), (1, 1)) [1 ..] ! (1, 0) :: Int
3
>>> listArray (0, 4) "hello" ! 7
*** Exception: Ix{Integer}.index: Index (7) out of range ((0,4))
```

If you need a lookup that does not throw, test the index with [[inRange]]
and the array's [[bounds]] first.

see: bounds, inRange

@fn bounds
bounds :: Array i e -> (i, i)

Returns the lowest and highest index of an array, both inclusive.

```haskell
>>> bounds (listArray (1, 3) "abc")
(1,3)
>>> bounds (listArray ((0, 0), (2, 3)) [1 ..] :: Array (Int, Int) Int)
((0,0),(2,3))
>>> bounds (listArray (1, 0) [] :: Array Int Int)
(1,0)
```

see: indices, rangeSize

@fn indices
indices :: Ix i => Array i e -> [i]

Returns the indices of an array in ascending order.

This is `range (bounds a)`.

```haskell
>>> indices (listArray (0, 4) "hello")
[0,1,2,3,4]
>>> indices (listArray ((0, 0), (1, 1)) "abcd")
[(0,0),(0,1),(1,0),(1,1)]
```

see: range, assocs

@fn elems
elems :: Array i e -> [e]

Returns the elements of an array in index order.

This is the same as `toList` from the `Foldable` instance.

```haskell
>>> elems (listArray (0, 4) "hello")
"hello"
>>> elems (accumArray (+) 0 (1, 3) [(2, 7)] :: Array Int Int)
[0,7,0]
```

see: assocs, listArray

@fn assocs
assocs :: Ix i => Array i e -> [(i, e)]

Returns the index and value pairs of an array in index order.

`array (bounds a) (assocs a)` rebuilds the array.

```haskell
>>> assocs (listArray ('a', 'c') [1, 2, 3 :: Int])
[('a',1),('b',2),('c',3)]
>>> [i | (i, x) <- assocs (listArray (0, 4) "hello"), x == 'l']
[2,3]
```

see: elems, indices

## Updates

@fn //
(//) :: Ix i => Array i e -> [(i, e)] -> Array i e

Returns a copy of an array with the elements at the given indices replaced.

The original array is unchanged. Each call copies the whole array, which
costs *O(n + m)* for an array of *n* elements and *m* updates, so you should
batch updates into one list instead of calling `(//)` in a loop. An index
outside the bounds throws.

```haskell
>>> listArray (0, 4) "hello" // [(0, 'j')]
array (0,4) [(0,'j'),(1,'e'),(2,'l'),(3,'l'),(4,'o')]
>>> elems (listArray (0, 4) "hello" // [(1, 'a'), (4, 'y')])
"hally"
>>> listArray (0, 4) "hello" // [(9, 'j')] ! 0
*** Exception: Ix{Integer}.index: Index (9) out of range ((0,4))
```

see: accum, array

@fn accum
accum :: Ix i => (e -> a -> e) -> Array i e -> [(i, a)] -> Array i e

Returns a copy of an array with values combined into the elements at the given indices.

`accum f a assocs` is like [[accumArray]] starting from an existing array
instead of a constant. Each pair `(i, x)` replaces the element at *i* with
`f old x`, so an index that appears several times is combined several times.
Like [[//]], it copies the array.

```haskell
>>> accum (+) (listArray (0, 2) [0, 0, 0]) [(1, 5), (1, 6)] :: Array Int Int
array (0,2) [(0,0),(1,11),(2,0)]
>>> elems (accum (++) (listArray (0, 1) ["a", "b"]) [(0, "x"), (1, "y")])
["ax","by"]
```

see: accumArray, //

@fn ixmap
ixmap :: (Ix i, Ix j) => (i, i) -> (i -> j) -> Array j e -> Array i e

Builds an array with new bounds whose element at each index *i* is the old element at `f i`.

The function maps new indices to old ones. This makes it possible to reverse,
transpose or slice an array without touching the elements. An `f i` outside
the old array's bounds throws when that element is read.

```haskell
>>> elems (ixmap (0, 4) (\i -> 4 - i) (listArray (0, 4) "hello"))
"olleh"
>>> elems (ixmap (1, 3) (+ 1) (listArray (0, 4) "hello"))
"llo"
>>> let m = listArray ((0, 0), (1, 2)) [1 ..] :: Array (Int, Int) Int
>>> elems (ixmap ((0, 0), (2, 1)) (\(i, j) -> (j, i)) m)
[1,4,2,5,3,6]
```

For transformations of the elements themselves, use `fmap`.

see: array

## Index types

@class Ix
class Ord a => Ix a
module: GHC.Ix

Types whose values can be used as array indices, mapping a range of values onto consecutive integers.

The methods exported here are [[range]], [[index]], [[inRange]] and
[[rangeSize]]. A range is a pair `(low, high)` with both ends inclusive. For
tuples, the range is the Cartesian product, ordered with the last component
varying fastest, which is row-major order for a two-dimensional array.

The class has instances for `Int`, `Integer`, `Char`, `Bool`, `Ordering`,
`Word`, the sized `Int` and `Word` types, `()` and tuples of up to fifteen
`Ix` types. An instance for an enumeration type can be derived with
`deriving (Eq, Ord, Ix)` after importing `Data.Ix`.

The laws are:

- `inRange (l, u) i == elem i (range (l, u))`
- `range (l, u) !! index (l, u) i == i` when `inRange (l, u) i`
- `map (index (l, u)) (range (l, u)) == [0 .. rangeSize (l, u) - 1]`
- `rangeSize (l, u) == length (range (l, u))`

```haskell
>>> range ('a', 'e')
"abcde"
>>> index ((0, 0), (2, 2)) (1, 1)
4
```

see: range, index

@method range
range :: Ix a => (a, a) -> [a]
module: GHC.Ix

Returns the list of values in a range, in ascending order.

The range is empty when the upper bound is less than the lower bound.

```haskell
>>> range (3, 6) :: [Int]
[3,4,5,6]
>>> range ((0, 0), (1, 2)) :: [(Int, Int)]
[(0,0),(0,1),(0,2),(1,0),(1,1),(1,2)]
>>> range (5, 1) :: [Int]
[]
```

see: index, rangeSize

@method index
index :: Ix a => (a, a) -> a -> Int
module: GHC.Ix

Returns the zero-based position of a value in a range, and throws if the value is outside it.

```haskell
>>> index (10, 20) 15
5
>>> index (('a', 0), ('c', 9)) ('b', 3)
13
>>> index (10, 20) 25
*** Exception: Ix{Integer}.index: Index (25) out of range ((10,20))
```

see: inRange, range

@method inRange
inRange :: Ix a => (a, a) -> a -> Bool
module: GHC.Ix

Returns `True` if a value lies inside a range.

```haskell
>>> inRange (1, 5) 3
True
>>> inRange (1, 5) 6
False
>>> inRange ((0, 0), (2, 2)) (1, 3)
False
```

Together with [[bounds]] this gives a safe lookup:

```haskell
safeIndex :: Ix i => Array i e -> i -> Maybe e
safeIndex a i
  | inRange (bounds a) i = Just (a ! i)
  | otherwise = Nothing

>>> safeIndex (listArray (0, 2) "abc") 1
Just 'b'
>>> safeIndex (listArray (0, 2) "abc") 3
Nothing
```

see: index, bounds

@method rangeSize
rangeSize :: Ix a => (a, a) -> Int
module: GHC.Ix

Returns the number of values in a range, which is zero when the upper bound is below the lower bound.

```haskell
>>> rangeSize (1, 10)
10
>>> rangeSize ((0, 0), (2, 3))
12
>>> rangeSize (5, 1)
0
```

see: range, bounds
