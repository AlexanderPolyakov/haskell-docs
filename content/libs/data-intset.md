---
title: Data.IntSet
summary: Sets of Int values, implemented as Patricia trees with bitmap leaves.
group: Containers
order: 4
module: Data.IntSet
package: containers
imports: import Data.IntSet (IntSet); import qualified Data.IntSet as IS
links: data-set, data-intmap
---

`Data.IntSet` provides sets of `Int` values. The module belongs to the
`containers` package, which ships with GHC.

The interface follows [[data-set:]], and most functions have the same names
and meaning. An `IntSet` is a big-endian Patricia tree like an
[[data-intmap:IntMap]], but each leaf is a 64-bit bitmap that holds up to 64
neighbouring values. Dense sets of small integers are therefore very compact,
and [[member]], [[insert]] and [[delete]] take *O(min(n, W))* time, where *W*
is the number of bits in an `Int`. Unions, intersections and differences take
*O(n + m)* time and are usually faster than on `Set Int`.

The module clashes with the Prelude and is imported qualified, conventionally
as `IS` or `IntSet`:

```haskell no-test
import Data.IntSet (IntSet)
import qualified Data.IntSet as IS
```

```haskell
>>> s = IS.fromList [5, -3, 10, 1]
>>> s
fromList [-3,1,5,10]
>>> IS.member 5 s
True
>>> IS.toList (IS.union s (IS.fromList [2, 3]))
[-3,1,2,3,5,10]
```

The elements are ordered as signed integers, so negative values come first.
Compared with `Data.Set`, [[size]] takes *O(n)* time and the index-based
functions (`elemAt`, `findIndex`, `take`, `drop`) and `lookupMin`/`lookupMax`
are missing. Use [[minView]] and [[maxView]] for a total minimum and maximum.

An `IntSet` is always fully evaluated, because the elements are stored as
unboxed bits, so the module has no strict and lazy variants.

## Types

@type IntSet
data IntSet

Represents a finite set of `Int` values.

The constructors are hidden. Build sets with [[empty]], [[singleton]],
[[fromList]] or [[insert]]. `IntSet` has instances of `Eq`, `Ord`, `Show`,
`Read`, `Semigroup`, `Monoid`, `NFData` and `Data`, and `IsList` for
`OverloadedLists`. It is not a `Foldable`, because its kind is `Type`, so use
the module's own folds or [[toList]]. The `Semigroup` operation is [[union]].

```haskell
>>> IS.fromList [3, 1, 2, 1]
fromList [1,2,3]
>>> IS.fromList [1, 2] <> IS.fromList [2, 3]
fromList [1,2,3]
>>> IS.fromList [1, 2] < IS.fromList [1, 3]
True
```

see: data-set:Set

@type Key
type Key = Int

Names the element type of an `IntSet`, which is always `Int`.

The synonym only appears in signatures.

```haskell
>>> IS.singleton (3 :: IS.Key)
fromList [3]
```

## Construction

@fn empty
empty :: IntSet

Returns the empty set.

```haskell
>>> IS.empty
fromList []
>>> IS.null IS.empty
True
```

see: singleton, data-set:empty

@fn singleton
singleton :: Key -> IntSet

Returns a set with one element.

```haskell
>>> IS.singleton 42
fromList [42]
```

see: empty, insert, data-set:singleton

@fn fromList
fromList :: [Key] -> IntSet

Builds a set from a list, dropping duplicates.

The list does not have to be sorted. This takes *O(n min(n, W))* time.

```haskell
>>> IS.fromList [3, 1, 3, 2]
fromList [1,2,3]
>>> IS.fromList []
fromList []
```

see: fromAscList, toList, data-set:fromList

@fn fromAscList
fromAscList :: [Key] -> IntSet
alias: fromDistinctAscList

Builds a set in linear time from a list in ascending order.

`fromAscList` allows repeated elements and `fromDistinctAscList` requires them
to be distinct. Neither checks its precondition.

```haskell
>>> IS.fromAscList [1, 1, 2, 5]
fromList [1,2,5]
>>> IS.fromDistinctAscList [1, 2, 5]
fromList [1,2,5]
```

see: fromList, data-set:fromAscList

## Insertion and deletion

@fn insert
insert :: Key -> IntSet -> IntSet

Adds an element to the set, and returns the set unchanged if the element is already present.

This takes *O(min(n, W))* time.

```haskell
>>> IS.insert 2 (IS.fromList [1, 3])
fromList [1,2,3]
>>> IS.insert 1 (IS.fromList [1, 3])
fromList [1,3]
```

see: delete, alterF, data-set:insert

@fn delete
delete :: Key -> IntSet -> IntSet

Removes an element from the set, and returns the set unchanged if it is absent.

This takes *O(min(n, W))* time.

```haskell
>>> IS.delete 1 (IS.fromList [1, 3])
fromList [3]
>>> IS.delete 2 (IS.fromList [1, 3])
fromList [1,3]
```

see: insert, data-set:delete

@fn alterF
alterF :: Functor f => (Bool -> f Bool) -> Key -> IntSet -> f IntSet

Decides whether an element is in the set with a function that runs in a functor.

The function receives `True` if the element is present and returns whether it
should be present afterwards, inside the functor.

```haskell
>>> IS.alterF (\b -> [b, not b]) 5 (IS.fromList [1, 5])
[fromList [1,5],fromList [1]]
>>> IS.alterF (\b -> (b, True)) 2 (IS.fromList [1])
(False,fromList [1,2])
```

see: insert, delete, data-set:alterF

## Query

@fn member
member :: Key -> IntSet -> Bool
alias: notMember

Returns `True` if the element is in the set. `notMember` returns the negation.

This takes *O(min(n, W))* time.

```haskell
>>> IS.member 3 (IS.fromList [1, 3])
True
>>> IS.member 2 (IS.fromList [1, 3])
False
>>> IS.notMember 2 (IS.fromList [1, 3])
True
```

see: lookupGE, data-set:member

@fn null
null :: IntSet -> Bool

Returns `True` if the set is empty.

This takes *O(1)* time.

```haskell
>>> IS.null IS.empty
True
>>> IS.null (IS.singleton 0)
False
```

see: size, data-set:null

@fn size
size :: IntSet -> Int

Returns the number of elements in the set.

Unlike `Data.Set.size`, this takes *O(n)* time, so avoid calling it in a loop.

```haskell
>>> IS.size (IS.fromList [1, 2, 2, 3])
3
>>> IS.size IS.empty
0
```

see: null, data-set:size

@fn lookupLT
lookupLT :: Key -> IntSet -> Maybe Key
alias: lookupGT, lookupLE, lookupGE

Returns the greatest element less than the given value, or `Nothing` if there is none.

`lookupGT` returns the smallest element greater than the argument, and
`lookupLE` and `lookupGE` also accept the argument itself. All four take
*O(min(n, W))* time.

```haskell
>>> s = IS.fromList [3, 5]
>>> IS.lookupLT 5 s
Just 3
>>> IS.lookupGT 5 s
Nothing
>>> IS.lookupLE 5 s
Just 5
>>> IS.lookupGE 4 s
Just 5
```

see: member, split, data-set:lookupLT

@fn isSubsetOf
isSubsetOf :: IntSet -> IntSet -> Bool

Returns `True` if every element of the first set is in the second.

```haskell
>>> IS.isSubsetOf (IS.fromList [1, 2]) (IS.fromList [1, 2, 3])
True
>>> IS.isSubsetOf (IS.fromList [1, 4]) (IS.fromList [1, 2, 3])
False
>>> IS.isSubsetOf IS.empty IS.empty
True
```

see: isProperSubsetOf, data-set:isSubsetOf

@fn isProperSubsetOf
isProperSubsetOf :: IntSet -> IntSet -> Bool

Returns `True` if the first set is a subset of the second and the two are not equal.

```haskell
>>> IS.isProperSubsetOf (IS.fromList [1]) (IS.fromList [1, 2])
True
>>> IS.isProperSubsetOf (IS.fromList [1, 2]) (IS.fromList [1, 2])
False
```

see: isSubsetOf, data-set:isProperSubsetOf

@fn disjoint
disjoint :: IntSet -> IntSet -> Bool

Returns `True` if the two sets have no elements in common.

```haskell
>>> IS.disjoint (IS.fromList [1, 2]) (IS.fromList [3, 4])
True
>>> IS.disjoint (IS.fromList [1, 2]) (IS.fromList [2, 3])
False
```

see: intersection, data-set:disjoint

## Combining

@fn union
union :: IntSet -> IntSet -> IntSet

Returns the elements that are in either set.

This takes *O(n + m)* time and is the `<>` of the `Semigroup` instance.

```haskell
>>> IS.union (IS.fromList [1, 2]) (IS.fromList [2, 3])
fromList [1,2,3]
```

see: unions, data-set:union

@fn unions
unions :: Foldable f => f IntSet -> IntSet

Returns the union of a collection of sets.

```haskell
>>> IS.unions [IS.fromList [1], IS.fromList [2, 3], IS.fromList [3]]
fromList [1,2,3]
>>> IS.unions []
fromList []
```

see: union, data-set:unions

@fn difference
difference :: IntSet -> IntSet -> IntSet

Returns the elements of the first set that are not in the second.

This takes *O(n + m)* time.

```haskell
>>> IS.difference (IS.fromList [1, 2, 3]) (IS.fromList [2])
fromList [1,3]
```

see: \\, data-set:difference

@fn \\
(\\) :: IntSet -> IntSet -> IntSet

Returns the elements of the first set that are not in the second, as an infix operator.

This is [[difference]].

```haskell
>>> IS.fromList [1, 2, 3] IS.\\ IS.fromList [1, 3]
fromList [2]
```

see: difference, data-set:\\

@fn intersection
intersection :: IntSet -> IntSet -> IntSet

Returns the elements that are in both sets.

This takes *O(n + m)* time.

```haskell
>>> IS.intersection (IS.fromList [1, 2, 3]) (IS.fromList [2, 3, 4])
fromList [2,3]
```

see: disjoint, data-set:intersection

## Filtering

@fn filter
filter :: (Key -> Bool) -> IntSet -> IntSet

Keeps the elements that satisfy the predicate.

This takes *O(n)* time.

```haskell
>>> IS.filter even (IS.fromList [1 .. 6])
fromList [2,4,6]
```

see: partition, data-set:filter

@fn partition
partition :: (Key -> Bool) -> IntSet -> (IntSet, IntSet)

Splits the set into the elements that satisfy the predicate and those that do not.

```haskell
>>> IS.partition even (IS.fromList [1 .. 6])
(fromList [2,4,6],fromList [1,3,5])
```

see: filter, split, data-set:partition

@fn takeWhileAntitone
takeWhileAntitone :: (Key -> Bool) -> IntSet -> IntSet
alias: dropWhileAntitone, spanAntitone

Keeps the elements from the smallest up to the first one where an antitone predicate becomes `False`.

An antitone predicate is `True` for a prefix of the elements and `False` for
the rest, such as `(< 10)`. The split point is found in *O(min(n, W))* time
without testing every element. `dropWhileAntitone` returns the other part and
`spanAntitone` returns both parts. The predicate shape is not checked.

```haskell
>>> s = IS.fromList [-3, 1, 5, 10]
>>> IS.takeWhileAntitone (< 5) s
fromList [-3,1]
>>> IS.dropWhileAntitone (< 5) s
fromList [5,10]
>>> IS.spanAntitone (< 0) s
(fromList [-3],fromList [1,5,10])
```

see: split, filter, data-set:takeWhileAntitone

@fn split
split :: Key -> IntSet -> (IntSet, IntSet)

Splits the set into the elements less than and the elements greater than the given value.

The value itself is not in either part. This takes *O(min(n, W))* time.

```haskell
>>> IS.split 3 (IS.fromList [1 .. 5])
(fromList [1,2],fromList [4,5])
>>> IS.split 0 (IS.fromList [1, 2])
(fromList [],fromList [1,2])
```

see: splitMember, spanAntitone, data-set:split

@fn splitMember
splitMember :: Key -> IntSet -> (IntSet, Bool, IntSet)

Splits the set like [[split]] and also reports whether the value was in it.

```haskell
>>> IS.splitMember 3 (IS.fromList [1 .. 5])
(fromList [1,2],True,fromList [4,5])
>>> IS.splitMember 9 (IS.fromList [1, 2])
(fromList [1,2],False,fromList [])
```

see: split, data-set:splitMember

@fn splitRoot
splitRoot :: IntSet -> [IntSet]

Splits the set into a few non-overlapping pieces that follow the internal tree structure.

The pieces are in ascending order and their union is the original set. How
many pieces there are depends on the implementation, so use this only to
divide work. This takes *O(1)* time.

```haskell
>>> s = IS.fromList [-3, 1, 5, 10]
>>> IS.unions (IS.splitRoot s) == s
True
>>> IS.splitRoot IS.empty
[]
```

see: split, data-set:splitRoot

## Mapping

@fn map
map :: (Key -> Key) -> IntSet -> IntSet

Applies a function to every element and builds a new set from the results.

The result may be smaller than the original if the function maps two
elements to the same value. This takes *O(n min(n, W))* time.

```haskell
>>> IS.map (* 2) (IS.fromList [1, 2, 3])
fromList [2,4,6]
>>> IS.map (`div` 2) (IS.fromList [1, 2, 3])
fromList [0,1]
```

see: mapMonotonic, data-set:map

@fn mapMonotonic
mapMonotonic :: (Key -> Key) -> IntSet -> IntSet

Applies a strictly increasing function to every element.

The precondition is not checked, and a function that is not strictly
increasing produces an invalid set.

```haskell
>>> IS.mapMonotonic (+ 10) (IS.fromList [1, 2, 3])
fromList [11,12,13]
```

see: map, data-set:mapMonotonic

## Folds

The folds visit the elements in ascending order. The primed versions
evaluate the accumulator at each step.

@fn foldr
foldr :: (Key -> b -> b) -> b -> IntSet -> b
alias: foldr'

Folds the elements from the right, in ascending order.

```haskell
>>> IS.foldr (:) [] (IS.fromList [3, 1, 2])
[1,2,3]
>>> IS.foldr' (+) 0 (IS.fromList [1, 2, 3])
6
```

see: foldl, toList, data-set:foldr

@fn foldl
foldl :: (a -> Key -> a) -> a -> IntSet -> a
alias: foldl'

Folds the elements from the left, in ascending order.

`foldl'` is the usual choice for sums and counts.

```haskell
>>> IS.foldl (flip (:)) [] (IS.fromList [3, 1, 2])
[3,2,1]
>>> IS.foldl' (+) 0 (IS.fromList [1 .. 100])
5050
```

see: foldr, data-set:foldl

@fn fold
fold :: (Key -> b -> b) -> b -> IntSet -> b
deprecated: Use foldr.

Folds the elements from the right, in ascending order, under an older name.

This is the same function as [[foldr]] and is kept for compatibility.

```haskell
>>> IS.fold (:) [] (IS.fromList [2, 1])
[1,2]
```

see: foldr

## Minimum and maximum

@fn findMin
findMin :: IntSet -> Key
alias: findMax

Returns the smallest element, and throws an exception for an empty set. `findMax` returns the largest.

These functions are partial. Use [[minView]] and [[maxView]] when the set
may be empty.

```haskell
>>> IS.findMin (IS.fromList [5, -3, 10])
-3
>>> IS.findMax (IS.fromList [5, -3, 10])
10
>>> IS.findMin IS.empty
*** Exception: findMin: empty set has no minimal element
```

see: minView, lookupGE, data-set:findMin

@fn deleteMin
deleteMin :: IntSet -> IntSet
alias: deleteMax

Removes the smallest element. `deleteMax` removes the largest.

An empty set is returned unchanged.

```haskell
>>> IS.deleteMin (IS.fromList [1, 2, 3])
fromList [2,3]
>>> IS.deleteMax (IS.fromList [1, 2, 3])
fromList [1,2]
>>> IS.deleteMin IS.empty
fromList []
```

see: minView, data-set:deleteMin

@fn deleteFindMin
deleteFindMin :: IntSet -> (Key, IntSet)
alias: deleteFindMax

Removes the smallest element and returns it with the rest of the set. `deleteFindMax` does the same for the largest.

These functions throw an exception for an empty set.

```haskell
>>> IS.deleteFindMin (IS.fromList [1, 2, 3])
(1,fromList [2,3])
>>> IS.deleteFindMax (IS.fromList [1, 2, 3])
(3,fromList [1,2])
>>> IS.deleteFindMax IS.empty
*** Exception: deleteFindMax: empty set has no maximal element
```

see: minView, maxView, data-set:deleteFindMin

@fn minView
minView :: IntSet -> Maybe (Key, IntSet)
alias: maxView

Returns the smallest element and the rest of the set, or `Nothing` for an empty set. `maxView` does the same for the largest.

```haskell
>>> IS.minView (IS.fromList [1, 2, 3])
Just (1,fromList [2,3])
>>> IS.maxView (IS.fromList [1, 2, 3])
Just (3,fromList [1,2])
>>> IS.minView IS.empty
Nothing
```

see: deleteFindMin, findMin, data-set:minView

## Conversion

@fn toList
toList :: IntSet -> [Key]
alias: toAscList, elems

Returns the elements in ascending order.

The three names are the same function, and the list is produced lazily.

```haskell
>>> IS.toList (IS.fromList [3, -1, 2])
[-1,2,3]
>>> IS.elems (IS.fromList [2, 1])
[1,2]
>>> IS.toAscList IS.empty
[]
```

see: toDescList, fromList, data-set:toList

@fn toDescList
toDescList :: IntSet -> [Key]

Returns the elements in descending order.

```haskell
>>> IS.toDescList (IS.fromList [3, -1, 2])
[3,2,-1]
```

see: toList, data-set:toDescList

## Debugging

@fn showTree
showTree :: IntSet -> String
alias: showTreeWith

Draws the internal tree structure of the set as text.

`showTreeWith hang wide` takes two flags. *hang* puts the root at the top
with children indented below it, and *wide* adds blank lines between levels.
`showTree` is `showTreeWith True False`. Leaves are shown as a prefix plus a
bitmap, so the drawing does not list the elements directly. The output is
for debugging and may change between versions of `containers`.

```haskell
>>> putStr (IS.showTree (IS.fromList [-3, 1, 5, 10]))
*
+-- 0 + [1,5,10]
+-- -64 + [61]
```
