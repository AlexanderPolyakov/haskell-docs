---
title: Data.Set
summary: Finite sets of ordered elements, stored as balanced binary trees.
group: Containers
order: 2
module: Data.Set
package: containers
imports: import qualified Data.Set as Set
links: data-map
---

`Data.Set` provides finite sets of elements with an `Ord` instance. A `Set a`
is an immutable, size-balanced binary search tree that keeps its elements in
ascending order, so it corresponds to a sorted set or `TreeSet` in other
languages. Updates return a new set that shares most of its structure with the
old one. The module comes from the `containers` package, which ships with GHC.

The module reuses many Prelude names (`map`, `filter`, `null`, `foldr`), so it
is imported qualified, usually together with the type:

```haskell no-test
import Data.Set (Set)
import qualified Data.Set as Set
```

The `Show` instance prints a set as a call to [[fromList]] with the elements in
ascending order. For a set of characters the list is shown as a string.

```haskell
>>> Set.fromList [3, 1, 2, 3]
fromList [1,2,3]
>>> Set.fromList "mississippi"
fromList "imps"
>>> Set.member 2 (Set.fromList [1, 2, 3])
True
```

Sets are strict in their elements, because every element has to be compared on
insertion. The API mirrors [[data-map:]], and a `Set k` behaves like a
`Map k ()`. [[Map.keysSet]], [[Map.fromSet]], [[Map.restrictKeys]] and
[[Map.withoutKeys]] convert between the two.

Complexities below use *n* for the size of the set, and *m* and *n* with
*m ≤ n* for the smaller and larger of two sets. Membership tests and single
insertions and deletions take *O(log n)* time. [[union]], [[intersection]] and
[[difference]] take *O(m log(n/m + 1))*. When the two sets contain equal
elements, these operations keep the element from the left set.

[[findMin]], [[findMax]], [[elemAt]], [[findIndex]], [[deleteAt]],
[[deleteFindMin]] and [[deleteFindMax]] are partial and throw an exception for
an empty set or a missing element. Each has a total counterpart that returns
`Maybe`.

## The type

@type Set
data Set a

Represents a finite set of elements of type `a`, ordered by the element's `Ord` instance.

The constructors are hidden. `Set` has instances of `Eq`, `Ord`, `Show`, `Read`,
`Foldable`, `Semigroup`, `Monoid` and `NFData`. `Semigroup` is [[union]], and
`Ord` compares the ascending lists of elements. `Set` is not a `Functor`,
because mapping needs an `Ord` instance for the result type, so use [[map]].

The `Foldable` instance visits elements in ascending order. Its `elem` only has
`Eq` to work with and takes *O(n)* time, so use [[member]] for lookups.
`minimum` and `maximum` are *O(log n)*.

```haskell
>>> Set.fromList [1, 2] <> Set.fromList [2, 3]
fromList [1,2,3]
>>> sum (Set.fromList [1, 2, 2, 3])
6
>>> maximum (Set.fromList "hello")
'o'
>>> read "fromList [2,1]" :: Set.Set Int
fromList [1,2]
```

see: fromList, data-map:Map, data-intset:IntSet

## Construction

@fn empty
empty :: Set a

Returns the set with no elements.

This takes *O(1)* time. `mempty` is the same set.

```haskell
>>> Set.empty :: Set.Set Int
fromList []
>>> Set.null Set.empty
True
```

see: singleton

@fn singleton
singleton :: a -> Set a

Returns a set with one element.

This takes *O(1)* time.

```haskell
>>> Set.singleton 'x'
fromList "x"
>>> Set.size (Set.singleton ())
1
```

see: insert, empty

@fn fromList
fromList :: Ord a => [a] -> Set a

Builds a set from the elements of a list, discarding duplicates.

This takes *O(n log n)* time in general and *O(n)* if the list is already
sorted. When the list contains equal elements, the set keeps the last one.

```haskell
>>> Set.fromList [3, 1, 2, 1]
fromList [1,2,3]
>>> Set.fromList ([] :: [Int])
fromList []
>>> Set.toList (Set.fromList "banana")
"abn"
```

`Set.toList . Set.fromList` is a common way to sort a list and remove
duplicates. It is *O(n log n)*, unlike `nub` from [[data-list:]], which is
quadratic.

see: toList, fromAscList, unions

@fn fromAscList
fromAscList :: Eq a => [a] -> Set a
fromDescList :: Eq a => [a] -> Set a
alias: fromDescList

Builds a set in linear time from a list sorted in ascending or descending order respectively.

Duplicates are allowed and removed. The order of the input is not checked, and
an unsorted list produces a broken set for which [[valid]] returns `False`.

```haskell
>>> Set.fromAscList [1, 1, 2, 3]
fromList [1,2,3]
>>> Set.fromDescList [3, 3, 2, 1]
fromList [1,2,3]
>>> Set.valid (Set.fromAscList [3, 1, 2])
False
```

see: fromDistinctAscList, fromList

@fn fromDistinctAscList
fromDistinctAscList :: [a] -> Set a
fromDistinctDescList :: [a] -> Set a
alias: fromDistinctDescList

Builds a set in linear time from a list in strictly ascending or strictly descending order.

These functions need no `Ord` or `Eq` instance because they never compare
elements. The precondition is not checked.

```haskell
>>> Set.fromDistinctAscList [1, 2, 3]
fromList [1,2,3]
>>> Set.fromDistinctDescList [3, 2, 1]
fromList [1,2,3]
>>> Set.valid (Set.fromDistinctAscList [3, 2, 1])
False
```

see: fromAscList, toAscList

@fn powerSet
powerSet :: Set a -> Set (Set a)

Returns the set of all subsets of a set.

The result has *2^n* elements, so this is only practical for small sets. The
subsets are ordered by the `Ord` instance of `Set`, which compares their
ascending element lists.

```haskell
>>> Set.powerSet (Set.fromList [1, 2, 3])
fromList [fromList [],fromList [1],fromList [1,2],fromList [1,2,3],fromList [1,3],fromList [2],fromList [2,3],fromList [3]]
>>> Set.size (Set.powerSet (Set.fromList [1 .. 10]))
1024
```

see: cartesianProduct

@fn cartesianProduct
cartesianProduct :: Set a -> Set b -> Set (a, b)

Returns the set of all pairs with the first component from the first set and the second from the second.

The result has *n m* elements and is built in time proportional to its size.

```haskell
>>> Set.cartesianProduct (Set.fromList "ab") (Set.fromList [1, 2])
fromList [('a',1),('a',2),('b',1),('b',2)]
>>> Set.cartesianProduct (Set.fromList "ab") (Set.empty :: Set.Set Int)
fromList []
```

see: disjointUnion, powerSet

@fn disjointUnion
disjointUnion :: Set a -> Set b -> Set (Either a b)

Returns the union of two sets of different types, tagging the elements with `Left` and `Right`.

All `Left` elements sort before all `Right` elements, so this takes *O(n + m)*
time and needs no comparisons.

```haskell
>>> Set.disjointUnion (Set.fromList "ab") (Set.fromList [1, 2])
fromList [Left 'a',Left 'b',Right 1,Right 2]
```

see: union, cartesianProduct

## Insertion and deletion

@fn insert
insert :: Ord a => a -> Set a -> Set a

Adds an element to a set, replacing an equal element if one is present.

This takes *O(log n)* time. The replacement only matters for types whose `Eq`
instance ignores part of the value, such as `Arg` from [[data-semigroup:]].

```haskell
import Data.Semigroup (Arg (..))

>>> Set.insert 2 (Set.fromList [1, 3])
fromList [1,2,3]
>>> Set.insert 1 (Set.fromList [1, 3])
fromList [1,3]
>>> Set.insert (Arg 1 "new") (Set.fromList [Arg 1 "old"])
fromList [Arg 1 "new"]
```

see: delete, alterF

@fn delete
delete :: Ord a => a -> Set a -> Set a

Removes an element from a set, returning the set unchanged if the element is absent.

This takes *O(log n)* time.

```haskell
>>> Set.delete 2 (Set.fromList [1, 2, 3])
fromList [1,3]
>>> Set.delete 9 (Set.fromList [1, 2, 3])
fromList [1,2,3]
```

see: insert, difference

@fn alterF
alterF :: (Ord a, Functor f) => (Bool -> f Bool) -> a -> Set a -> f (Set a)

Decides with an effectful function whether an element should be in the set, and rebuilds the set inside the functor.

The function receives `True` if the element is present and returns whether it
should be present afterwards. The set is searched once. With the pair functor
you get the old membership together with the new set.

```haskell
>>> Set.alterF (\present -> (present, True)) 4 (Set.fromList [1, 3])
(False,fromList [1,3,4])
>>> Set.alterF (\b -> [b, not b]) 3 (Set.fromList [1, 3])
[fromList [1,3],fromList [1]]
```

see: insert, delete, data-map:alterF

## Querying

@fn member
member :: Ord a => a -> Set a -> Bool
notMember :: Ord a => a -> Set a -> Bool
alias: notMember

Returns `True` if the element is in the set. `notMember` returns the negation.

Both take *O(log n)* time.

```haskell
>>> Set.member 3 (Set.fromList [1 .. 10])
True
>>> Set.member 0 (Set.fromList [1 .. 10])
False
>>> Set.notMember 0 (Set.fromList [1 .. 10])
True
```

see: lookupGE, data-map:member

@fn null
null :: Set a -> Bool

Returns `True` if the set is empty.

This takes *O(1)* time.

```haskell
>>> Set.null Set.empty
True
>>> Set.null (Set.singleton 1)
False
```

see: size

@fn size
size :: Set a -> Int

Returns the number of elements in the set.

The size is stored in each node, so this takes *O(1)* time.

```haskell
>>> Set.size (Set.fromList "hello")
4
>>> Set.size Set.empty
0
```

see: null

@fn lookupLT
lookupLT :: Ord a => a -> Set a -> Maybe a
lookupGT :: Ord a => a -> Set a -> Maybe a
lookupLE :: Ord a => a -> Set a -> Maybe a
lookupGE :: Ord a => a -> Set a -> Maybe a
alias: lookupGT, lookupLE, lookupGE

Returns the nearest element less than, greater than, at most or at least the given value.

`lookupLT x` finds the largest element below *x*, `lookupGT x` the smallest
element above it, and `lookupLE` and `lookupGE` also accept *x* itself. The
result is `Nothing` when no element qualifies. Each takes *O(log n)* time.

```haskell
s = Set.fromList [1, 3, 5, 7]

>>> Set.lookupLT 5 s
Just 3
>>> Set.lookupGT 5 s
Just 7
>>> Set.lookupLE 5 s
Just 5
>>> Set.lookupGE 4 s
Just 5
>>> Set.lookupLT 1 s
Nothing
```

see: lookupMin, split

@fn isSubsetOf
isSubsetOf :: Ord a => Set a -> Set a -> Bool

Returns `True` if every element of the first set is in the second.

This takes *O(m log(n/m + 1))* time with *m ≤ n*.

```haskell
>>> Set.isSubsetOf (Set.fromList [1, 2]) (Set.fromList [1, 2, 3])
True
>>> Set.isSubsetOf (Set.fromList [1, 4]) (Set.fromList [1, 2, 3])
False
>>> Set.isSubsetOf Set.empty (Set.fromList [1])
True
```

see: isProperSubsetOf, disjoint

@fn isProperSubsetOf
isProperSubsetOf :: Ord a => Set a -> Set a -> Bool

Returns `True` if the first set is a subset of the second and the two are not equal.

```haskell
>>> Set.isProperSubsetOf (Set.fromList [1]) (Set.fromList [1, 2])
True
>>> Set.isProperSubsetOf (Set.fromList [1, 2]) (Set.fromList [1, 2])
False
```

see: isSubsetOf

@fn disjoint
disjoint :: Ord a => Set a -> Set a -> Bool

Returns `True` if the two sets have no elements in common.

This is `null (intersection a b)` without building the intersection, in
*O(m log(n/m + 1))* time.

```haskell
>>> Set.disjoint (Set.fromList [1, 3]) (Set.fromList [2, 4])
True
>>> Set.disjoint (Set.fromList [1, 3]) (Set.fromList [3])
False
```

see: intersection, isSubsetOf

## Combining

@fn union
union :: Ord a => Set a -> Set a -> Set a

Returns the elements that are in either set.

When both sets contain equal elements, the element from the left set is kept.
This is the same as `<>` on sets and takes *O(m log(n/m + 1))* time with
*m ≤ n*.

```haskell
>>> Set.union (Set.fromList [1, 2]) (Set.fromList [2, 3])
fromList [1,2,3]
>>> Set.union Set.empty (Set.fromList "ab")
fromList "ab"
```

see: unions, intersection, difference

@fn unions
unions :: (Foldable f, Ord a) => f (Set a) -> Set a

Returns the union of a collection of sets.

This is a left fold with [[union]] starting from the empty set.

```haskell
>>> Set.unions [Set.fromList [1, 2], Set.fromList [2, 3], Set.fromList [5]]
fromList [1,2,3,5]
>>> Set.unions (map Set.singleton "hello")
fromList "ehlo"
```

see: union

@fn difference
difference :: Ord a => Set a -> Set a -> Set a

Returns the elements of the first set that are not in the second.

This takes *O(m log(n/m + 1))* time with *m ≤ n*.

```haskell
>>> Set.difference (Set.fromList [1, 2, 3]) (Set.fromList [2, 9])
fromList [1,3]
>>> Set.difference (Set.fromList [1]) (Set.fromList [1])
fromList []
```

see: \\, intersection

@fn \\
(\\) :: Ord a => Set a -> Set a -> Set a

Returns the elements of the first set that are not in the second, as an operator.

`s1 Set.\\ s2` is `Set.difference s1 s2`. The operator is `infixl 9`.

```haskell
>>> Set.fromList [1, 3, 5, 7] Set.\\ Set.fromList [1, 7]
fromList [3,5]
```

see: difference

@fn intersection
intersection :: Ord a => Set a -> Set a -> Set a

Returns the elements that are in both sets.

When the elements are equal but distinguishable, the one from the left set is
kept. This takes *O(m log(n/m + 1))* time with *m ≤ n*.

```haskell
>>> Set.intersection (Set.fromList [1, 2, 3]) (Set.fromList [2, 3, 4])
fromList [2,3]
>>> Set.intersection (Set.fromList "abc") Set.empty
fromList ""
```

see: union, disjoint

## Mapping and filtering

@fn map
map :: Ord b => (a -> b) -> Set a -> Set b

Applies a function to every element and builds a set of the results.

Results that compare equal are merged, so the result can be smaller than the
input. This takes *O(n log n)* time. If the function is strictly increasing,
[[mapMonotonic]] is linear.

```haskell
>>> Set.map (* 2) (Set.fromList [1, 2, 3])
fromList [2,4,6]
>>> Set.map (`div` 2) (Set.fromList [1, 3, 5, 7])
fromList [0,1,2,3]
>>> Set.map abs (Set.fromList [-1, 1])
fromList [1]
```

see: mapMonotonic, filter

@fn mapMonotonic
mapMonotonic :: (a -> b) -> Set a -> Set b

Applies a strictly increasing function to every element in *O(n)* time, without rebuilding the tree.

The function must satisfy `x < y` implies `f x < f y`. This is not checked, and
a function that breaks it produces a broken set.

```haskell
>>> Set.mapMonotonic (* 2) (Set.fromList [1, 3, 5])
fromList [2,6,10]
>>> Set.valid (Set.mapMonotonic negate (Set.fromList [1, 2]))
False
```

see: map

@fn filter
filter :: (a -> Bool) -> Set a -> Set a

Keeps the elements that satisfy a predicate.

This takes *O(n)* time. For a predicate that splits the ordered elements in
two, [[takeWhileAntitone]] is faster.

```haskell
>>> Set.filter odd (Set.fromList [1 .. 6])
fromList [1,3,5]
>>> Set.filter (> 10) (Set.fromList [1 .. 6])
fromList []
```

see: partition, takeWhileAntitone

@fn partition
partition :: (a -> Bool) -> Set a -> (Set a, Set a)

Splits a set into the elements that satisfy a predicate and the elements that do not.

The first set holds the elements for which the predicate is `True`. This takes
*O(n)* time.

```haskell
>>> Set.partition even (Set.fromList [1 .. 6])
(fromList [2,4,6],fromList [1,3,5])
```

see: filter, split

@fn split
split :: Ord a => a -> Set a -> (Set a, Set a)

Splits a set into the elements less than and greater than the given value.

The value itself is in neither result. This takes *O(log n)* time.

```haskell
>>> Set.split 5 (Set.fromList [1, 3, 5, 7])
(fromList [1,3],fromList [7])
>>> Set.split 4 (Set.fromList [1, 3, 5, 7])
(fromList [1,3],fromList [5,7])
```

see: splitMember, spanAntitone

@fn splitMember
splitMember :: Ord a => a -> Set a -> (Set a, Bool, Set a)

Splits a set like [[split]] and also reports whether the value was in the set.

This takes *O(log n)* time.

```haskell
>>> Set.splitMember 5 (Set.fromList [1, 3, 5, 7])
(fromList [1,3],True,fromList [7])
>>> Set.splitMember 4 (Set.fromList [1, 3, 5, 7])
(fromList [1,3],False,fromList [5,7])
```

see: split

@fn splitRoot
splitRoot :: Set a -> [Set a]

Splits a set into a few pieces along the tree structure, in ascending order.

The pieces are the left subtree, the root element and the right subtree, with
empty pieces omitted. The exact split depends on the shape of the tree. It is
meant for dividing work in parallel code and takes *O(1)* time.

```haskell
s = Set.fromList [1 .. 100]

>>> Set.unions (Set.splitRoot s) == s
True
>>> length (Set.splitRoot s) <= 3
True
>>> Set.splitRoot (Set.empty :: Set.Set Int)
[]
```

see: split

@fn takeWhileAntitone
takeWhileAntitone :: (a -> Bool) -> Set a -> Set a
dropWhileAntitone :: (a -> Bool) -> Set a -> Set a
alias: dropWhileAntitone

Keeps or drops the longest prefix of elements, in ascending order, that satisfies an antitone predicate.

An antitone predicate is `True` for some prefix of the ordered elements and
`False` for the rest, such as `(< 4)`. Both functions find the boundary by
searching the tree in *O(log n)* time. The precondition is not checked.

```haskell
>>> Set.takeWhileAntitone (< 4) (Set.fromList [1, 3, 5, 7])
fromList [1,3]
>>> Set.dropWhileAntitone (< 4) (Set.fromList [1, 3, 5, 7])
fromList [5,7]
```

see: spanAntitone, split

@fn spanAntitone
spanAntitone :: (a -> Bool) -> Set a -> (Set a, Set a)

Splits a set where an antitone predicate changes from `True` to `False`.

This computes `(takeWhileAntitone p s, dropWhileAntitone p s)` in one
*O(log n)* pass.

```haskell
>>> Set.spanAntitone (< 4) (Set.fromList [1, 3, 5, 7])
(fromList [1,3],fromList [5,7])
```

see: takeWhileAntitone, split

## Folds

@fn foldr
foldr :: (a -> b -> b) -> b -> Set a -> b
foldr' :: (a -> b -> b) -> b -> Set a -> b
alias: foldr'

Folds the elements from the right, so that the smallest element is the outermost application.

`foldr` is lazy in the accumulator and `foldr'` evaluates it at each step. Both
take *O(n)* time and agree with the `Foldable` methods.

```haskell
>>> Set.foldr (:) [] (Set.fromList "cab")
"abc"
>>> Set.foldr' (+) 0 (Set.fromList [1, 2, 3])
6
```

see: foldl, toAscList

@fn foldl
foldl :: (a -> b -> a) -> a -> Set b -> a
foldl' :: (a -> b -> a) -> a -> Set b -> a
alias: foldl'

Folds the elements from the left, starting with the smallest.

`foldl'` evaluates the accumulator at each step and is the usual choice for
sums and counts. Both take *O(n)* time.

```haskell
>>> Set.foldl (flip (:)) [] (Set.fromList "cab")
"cba"
>>> Set.foldl' (+) 0 (Set.fromList [1, 2, 3])
6
```

see: foldr

@fn fold
fold :: (a -> b -> b) -> b -> Set a -> b

Folds the elements from the right. This is an old name for [[foldr]].

`fold` is kept for compatibility with old code and the containers
documentation marks it as deprecated, so new code uses `foldr`.

```haskell
>>> Set.fold (+) 0 (Set.fromList [1, 2, 3])
6
```

see: foldr

## Conversion

@fn elems
elems :: Set a -> [a]

Returns the elements in ascending order.

This is a synonym for [[toAscList]].

```haskell
>>> Set.elems (Set.fromList [3, 1, 2])
[1,2,3]
```

see: toList

@fn toList
toList :: Set a -> [a]

Returns the elements in ascending order.

This is the same as [[toAscList]]. The list is produced lazily in *O(n)* time.

```haskell
>>> Set.toList (Set.fromList [3, 1, 2])
[1,2,3]
>>> Set.toList (Set.empty :: Set.Set Int)
[]
```

see: fromList, toDescList

@fn toAscList
toAscList :: Set a -> [a]
toDescList :: Set a -> [a]
alias: toDescList

Returns the elements in ascending or descending order respectively.

Both produce the list lazily in *O(n)* time.

```haskell
>>> Set.toAscList (Set.fromList [5, 3, 7, 1])
[1,3,5,7]
>>> Set.toDescList (Set.fromList [5, 3, 7, 1])
[7,5,3,1]
```

see: toList, fromAscList

## Indexed

Every element has an index, its position in ascending order, starting at 0.
These functions use the sizes stored in the tree to work with indices in
*O(log n)* time.

@fn lookupIndex
lookupIndex :: Ord a => a -> Set a -> Maybe Int

Returns the index of an element in ascending order, or `Nothing` if it is absent.

This takes *O(log n)* time.

```haskell
>>> Set.lookupIndex 5 (Set.fromList [1, 3, 5])
Just 2
>>> Set.lookupIndex 4 (Set.fromList [1, 3, 5])
Nothing
```

see: findIndex, elemAt

@fn findIndex
findIndex :: Ord a => a -> Set a -> Int

Returns the index of an element in ascending order, and throws an exception if it is absent.

This function is partial. [[lookupIndex]] is the total version.

```haskell
>>> Set.findIndex 3 (Set.fromList [1, 3, 5])
1
>>> Set.findIndex 4 (Set.fromList [1, 3, 5])
*** Exception: Set.findIndex: element is not in the set
```

see: lookupIndex

@fn elemAt
elemAt :: Int -> Set a -> a

Returns the element at an index in ascending order, and throws an exception if the index is out of range.

This function is partial. Check the index against [[size]] first.

```haskell
>>> Set.elemAt 0 (Set.fromList [5, 3, 7])
3
>>> Set.elemAt 9 (Set.fromList [5, 3, 7])
*** Exception: Set.elemAt: index out of range
```

see: lookupIndex, take

@fn take
take :: Int -> Set a -> Set a

Returns the given number of smallest elements.

A count larger than the size returns the whole set. This takes *O(log n)* time.

```haskell
>>> Set.take 2 (Set.fromList [5, 3, 7, 1])
fromList [1,3]
>>> Set.take 10 (Set.fromList [1])
fromList [1]
```

see: drop, splitAt

@fn drop
drop :: Int -> Set a -> Set a

Removes the given number of smallest elements.

A count larger than the size returns the empty set. This takes *O(log n)* time.

```haskell
>>> Set.drop 2 (Set.fromList [5, 3, 7, 1])
fromList [5,7]
>>> Set.drop 10 (Set.fromList [1])
fromList []
```

see: take, splitAt

@fn splitAt
splitAt :: Int -> Set a -> (Set a, Set a)

Splits a set at an index, returning `(take i s, drop i s)`.

This takes *O(log n)* time.

```haskell
>>> Set.splitAt 1 (Set.fromList [5, 3, 7, 1])
(fromList [1],fromList [3,5,7])
```

see: take, drop, split

@fn deleteAt
deleteAt :: Int -> Set a -> Set a

Deletes the element at an index, and throws an exception if the index is out of range.

This function is partial. It takes *O(log n)* time.

```haskell
>>> Set.deleteAt 0 (Set.fromList [5, 3, 7])
fromList [5,7]
>>> Set.size (Set.deleteAt 9 (Set.fromList [5, 3, 7]))
*** Exception: Set.deleteAt: index out of range
```

see: delete, elemAt

## Minimum and maximum

@fn lookupMin
lookupMin :: Set a -> Maybe a
lookupMax :: Set a -> Maybe a
alias: lookupMax

Returns the smallest or largest element respectively, or `Nothing` for an empty set.

Both take *O(log n)* time.

```haskell
>>> Set.lookupMin (Set.fromList [5, 3, 7])
Just 3
>>> Set.lookupMax (Set.fromList [5, 3, 7])
Just 7
>>> Set.lookupMin (Set.empty :: Set.Set Int)
Nothing
```

see: findMin, minView

@fn findMin
findMin :: Set a -> a
findMax :: Set a -> a
alias: findMax

Returns the smallest or largest element respectively, and throws an exception for an empty set.

Both functions are partial. [[lookupMin]] and `lookupMax` are the total
versions.

```haskell
>>> Set.findMin (Set.fromList [5, 3, 7])
3
>>> Set.findMax (Set.fromList [5, 3, 7])
7
>>> Set.findMin (Set.empty :: Set.Set Int)
*** Exception: Set.findMin: empty set has no minimal element
```

see: lookupMin

@fn deleteMin
deleteMin :: Set a -> Set a
deleteMax :: Set a -> Set a
alias: deleteMax

Removes the smallest or largest element respectively.

An empty set is returned unchanged. Both take *O(log n)* time.

```haskell
>>> Set.deleteMin (Set.fromList [5, 3, 7])
fromList [5,7]
>>> Set.deleteMax (Set.fromList [5, 3, 7])
fromList [3,5]
>>> Set.deleteMin (Set.empty :: Set.Set Int)
fromList []
```

see: minView, deleteFindMin

@fn deleteFindMin
deleteFindMin :: Set a -> (a, Set a)
deleteFindMax :: Set a -> (a, Set a)
alias: deleteFindMax

Removes the smallest or largest element and returns it with the remaining set.

Both functions are partial and throw an exception for an empty set.
[[minView]] and `maxView` are the total versions.

```haskell
>>> Set.deleteFindMin (Set.fromList [5, 3, 7])
(3,fromList [5,7])
>>> Set.deleteFindMax (Set.fromList [5, 3, 7])
(7,fromList [3,5])
>>> fst (Set.deleteFindMin (Set.empty :: Set.Set Int))
*** Exception: Set.deleteFindMin: can not return the minimal element of an empty set
```

see: minView

@fn minView
minView :: Set a -> Maybe (a, Set a)
maxView :: Set a -> Maybe (a, Set a)
alias: maxView

Returns the smallest or largest element together with the rest of the set, or `Nothing` if the set is empty.

These functions let you use a set as a priority queue without duplicates. Both
take *O(log n)* time.

```haskell
>>> Set.minView (Set.fromList [5, 3, 7])
Just (3,fromList [5,7])
>>> Set.maxView (Set.fromList [5, 3, 7])
Just (7,fromList [3,5])
>>> Set.maxView (Set.empty :: Set.Set Int)
Nothing
```

see: deleteFindMin, lookupMin

## Debugging

@fn valid
valid :: Ord a => Set a -> Bool

Returns `True` if the internal invariants of the set hold.

The check covers ordering, balance and the stored sizes, and takes *O(n)*
time. Sets can only become invalid through functions with unchecked
preconditions, such as [[fromDistinctAscList]] or [[mapMonotonic]].

```haskell
>>> Set.valid (Set.fromList [3, 1, 2])
True
>>> Set.valid (Set.fromDistinctAscList [3, 2, 1])
False
```

see: fromAscList

@fn showTree
showTree :: Show a => Set a -> String

Renders the internal tree as text, with the root first and each subtree indented below it.

Empty subtrees are drawn as `|`. The output depends on how the tree is
balanced, so it is useful only for debugging the library.

```haskell
>>> putStr (Set.showTree (Set.fromList [1, 3, 5, 7]))
3
+--1
+--5
   +--|
   +--7
```

see: showTreeWith

@fn showTreeWith
showTreeWith :: Show a => Bool -> Bool -> Set a -> String

Renders the internal tree as text, with flags for a "hanging" layout and for blank lines between nodes.

`showTreeWith True False` is [[showTree]]. With the first flag `False`, the tree
is drawn rotated, with the largest elements at the top. The second flag adds
blank lines between nodes.

```haskell
>>> putStr (Set.showTreeWith False True (Set.fromList [1, 3, 5, 7]))
   +--7
   |
+--5
|  |
|  +--|
|
3
|
+--1
```

see: showTree
