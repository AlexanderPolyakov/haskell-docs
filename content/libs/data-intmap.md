---
title: Data.IntMap.Strict
summary: Finite maps from Int keys to values, implemented as big-endian Patricia trees.
group: Containers
order: 3
module: Data.IntMap.Strict
package: containers
imports: import Data.IntMap.Strict (IntMap); import qualified Data.IntMap.Strict as IM; import qualified Data.IntSet as IS
links: data-map, data-intset
---

`Data.IntMap.Strict` provides finite maps whose keys are `Int`. The module
belongs to the `containers` package, which ships with GHC, so you can use it
without adding a dependency beyond `containers` in your cabal file.

The interface is almost the same as [[data-map:]], and most functions have the
same names, argument order and meaning. The implementation is different. An
`IntMap` is a big-endian Patricia tree that branches on the bits of the key,
so it never compares keys with `Ord` and never rebalances. Lookups, inserts
and deletes take *O(min(n, W))* time, where *W* is the number of bits in an
`Int` (64 on current platforms). In practice an `IntMap` is noticeably faster
than a `Map Int`, and unions and intersections are especially fast.

The module clashes with the Prelude and is imported qualified, conventionally
as `IM` or `IntMap`, with the type imported unqualified:

```haskell no-test
import Data.IntMap.Strict (IntMap)
import qualified Data.IntMap.Strict as IM
```

```haskell
>>> m = IM.fromList [(5, "five"), (-1, "minus one"), (3, "three")]
>>> m
fromList [(-1,"minus one"),(3,"three"),(5,"five")]
>>> IM.lookup 3 m
Just "three"
>>> IM.insertWith (++) 3 "new " m
fromList [(-1,"minus one"),(3,"new three"),(5,"five")]
```

## Differences from Data.Map

- The key type is fixed to `Int` (see [[Key]]), so there is no `Ord`
  constraint anywhere in the module.
- [[size]] takes *O(n)* time, because the tree does not store subtree sizes.
  For the same reason the index-based functions of `Data.Map` (`elemAt`,
  `lookupIndex`, `take`, `drop`, `splitAt`) do not exist.
- Keys are ordered as signed integers, so negative keys come first in
  [[toList]] and folds.
- [[compose]] requires the middle type to be `Int`, because both arguments
  are `IntMap`s.
- [[updateLookupWithKey]] returns the original value, where the `Data.Map`
  version returns the updated one.

Where an operation behaves exactly like its `Data.Map` counterpart, the entry
links to it. Each name is still documented here, because `IM.insert` and
`Map.insert` are different functions with different types.

## Strictness

This module is the value-strict interface. Every function that stores a value
evaluates it to weak head normal form first, and functions such as [[map]]
and [[insertWith]] evaluate the results of their function arguments before
storing them. The lazy interface `Data.IntMap.Lazy` (also exported as
`Data.IntMap`) shares the same `IntMap` type, so a map built with one can be
passed to functions from the other. The structure of the tree is always
strict in the keys.

```haskell
>>> IM.size (IM.insert 1 undefined IM.empty)
*** Exception: Prelude.undefined
>>> IM.size (IM.insert 1 (undefined, 0) IM.empty)
1
```

## Types

@type IntMap
data IntMap a

Represents a finite map from `Int` keys to values of type `a`.

The constructors are hidden. Build maps with [[empty]], [[singleton]],
[[fromList]] or [[insert]]. Two maps are equal when they contain the same
keys with equal values, and `Ord` compares the [[toAscList]] lists. `IntMap`
has instances of `Eq`, `Ord`, `Show`, `Read`, `Functor`, `Foldable`,
`Traversable`, `Semigroup`, `Monoid`, `NFData` and `Data`. The `Semigroup`
operation is [[union]], so `<>` keeps the value from the left map when a key
is in both.

The `Functor` and `Traversable` instances are lazy even when you import this
module, because instances are shared with `Data.IntMap.Lazy`. Use [[map]] if
you want the strict behaviour.

```haskell
>>> IM.fromList [(2, 'b'), (1, 'a')]
fromList [(1,'a'),(2,'b')]
>>> IM.fromList [(1, "x")] <> IM.fromList [(1, "y"), (2, "z")]
fromList [(1,"x"),(2,"z")]
>>> sum (IM.fromList [(1, 10), (2, 20)])
30
>>> IM.size (fmap (const undefined) (IM.fromList [(1, 'a')]) :: IntMap Int)
1
```

see: data-map:Map

@type Key
type Key = Int

Names the key type of an `IntMap`, which is always `Int`.

The synonym appears in signatures to show which `Int` arguments are keys. You
never need to write it yourself.

```haskell
>>> (3 :: IM.Key) + 1
4
```

## Construction

@fn empty
empty :: IntMap a

Returns the empty map.

```haskell
>>> IM.empty :: IntMap Char
fromList []
>>> IM.null IM.empty
True
```

see: singleton, data-map:empty

@fn singleton
singleton :: Key -> a -> IntMap a

Returns a map with one key and its value.

The value is evaluated to weak head normal form. This takes *O(1)* time.

```haskell
>>> IM.singleton 7 "seven"
fromList [(7,"seven")]
>>> IM.size (IM.singleton 1 (undefined :: Int))
*** Exception: Prelude.undefined
```

see: empty, insert

@fn fromSet
fromSet :: (Key -> a) -> IntSet -> IntMap a

Builds a map from a set of keys and a function that computes the value for each key.

This takes *O(n)* time. Each value is evaluated as the map is built.

```haskell
>>> IM.fromSet (* 10) (IS.fromList [1, 2, 3])
fromList [(1,10),(2,20),(3,30)]
>>> IM.fromSet show IS.empty
fromList []
```

see: keysSet, data-map:fromSet

## Building from lists

@fn fromList
fromList :: [(Key, a)] -> IntMap a

Builds a map from a list of key/value pairs, keeping the last value for a repeated key.

The list does not have to be sorted. This takes *O(n min(n, W))* time.

```haskell
>>> IM.fromList [(3, 'c'), (1, 'a'), (2, 'b')]
fromList [(1,'a'),(2,'b'),(3,'c')]
>>> IM.fromList [(1, "first"), (1, "second")]
fromList [(1,"second")]
>>> IM.fromList [] :: IntMap ()
fromList []
```

see: fromListWith, fromAscList, data-map:fromList

@fn fromListWith
fromListWith :: (a -> a -> a) -> [(Key, a)] -> IntMap a
alias: fromListWithKey

Builds a map from a list of pairs, combining the values of repeated keys with a function.

The function receives the new value first and the accumulated value second,
so `fromListWith (++)` builds lists in reverse order of appearance.
`fromListWithKey` also passes the key. This takes *O(n min(n, W))* time.

```haskell
>>> IM.fromListWith (+) [(1, 1), (2, 1), (1, 1)]
fromList [(1,2),(2,1)]
>>> IM.fromListWith (++) [(1, "a"), (1, "b"), (2, "c")]
fromList [(1,"ba"),(2,"c")]
>>> IM.fromListWithKey (\k new old -> show k ++ new ++ old) [(1, "a"), (1, "b")]
fromList [(1,"1ba")]
```

see: fromList, insertWith, data-map:fromListWith

@fn fromAscList
fromAscList :: [(Key, a)] -> IntMap a
alias: fromAscListWith, fromAscListWithKey

Builds a map in linear time from a list sorted by key, keeping the last value for a repeated key.

`fromAscListWith` and `fromAscListWithKey` combine repeated keys the way
[[fromListWith]] does. The precondition that the keys are in ascending order
is not checked, so pass a list that you know is sorted.

```haskell
>>> IM.fromAscList [(1, 'a'), (1, 'b'), (2, 'c')]
fromList [(1,'b'),(2,'c')]
>>> IM.fromAscListWith (++) [(1, "a"), (1, "b"), (2, "c")]
fromList [(1,"ba"),(2,"c")]
>>> IM.fromAscListWithKey (\k x y -> show k ++ x ++ y) [(4, "a"), (4, "b")]
fromList [(4,"4ba")]
```

see: fromDistinctAscList, fromList, data-map:fromAscList

@fn fromDistinctAscList
fromDistinctAscList :: [(Key, a)] -> IntMap a

Builds a map in linear time from a list sorted by key with no repeated keys.

The precondition is not checked.

```haskell
>>> IM.fromDistinctAscList [(1, 'a'), (2, 'b'), (5, 'e')]
fromList [(1,'a'),(2,'b'),(5,'e')]
```

see: fromAscList, data-map:fromDistinctAscList

## Insertion

@fn insert
insert :: Key -> a -> IntMap a -> IntMap a

Inserts a key and value, replacing the value if the key is already present.

The value is evaluated to weak head normal form before it is stored. This
takes *O(min(n, W))* time.

```haskell
>>> IM.insert 2 'x' (IM.fromList [(1, 'a'), (2, 'b')])
fromList [(1,'a'),(2,'x')]
>>> IM.insert 9 'z' IM.empty
fromList [(9,'z')]
```

see: insertWith, alter, data-map:insert

@fn insertWith
insertWith :: (a -> a -> a) -> Key -> a -> IntMap a -> IntMap a
alias: insertWithKey

Inserts a value, combining it with the existing value by a function if the key is present.

The function is called as `f new old`. `insertWithKey` also passes the key
as the first argument. The combined value is evaluated before it is stored,
so `insertWith (+)` used as a counter does not build up thunks. This takes
*O(min(n, W))* time.

```haskell
>>> IM.insertWith (+) 1 5 (IM.fromList [(1, 10)])
fromList [(1,15)]
>>> IM.insertWith (+) 2 5 (IM.fromList [(1, 10)])
fromList [(1,10),(2,5)]
>>> IM.insertWith (++) 1 "new" (IM.fromList [(1, "old")])
fromList [(1,"newold")]
>>> IM.insertWithKey (\k new old -> k + new + old) 1 5 (IM.fromList [(1, 10)])
fromList [(1,16)]
```

see: insert, alter, data-map:insertWith

@fn insertLookupWithKey
insertLookupWithKey :: (Key -> a -> a -> a) -> Key -> a -> IntMap a -> (Maybe a, IntMap a)

Inserts like [[insertWithKey]] and also returns the value the key had before.

This does the lookup and the update in one pass, in *O(min(n, W))* time.

```haskell
>>> IM.insertLookupWithKey (\_ new old -> new + old) 1 5 (IM.fromList [(1, 10)])
(Just 10,fromList [(1,15)])
>>> IM.insertLookupWithKey (\_ new old -> new + old) 2 5 (IM.fromList [(1, 10)])
(Nothing,fromList [(1,10),(2,5)])
```

see: insertWith, updateLookupWithKey, data-map:insertLookupWithKey

## Deletion and update

@fn delete
delete :: Key -> IntMap a -> IntMap a

Removes a key and its value, and returns the map unchanged if the key is absent.

This takes *O(min(n, W))* time.

```haskell
>>> IM.delete 1 (IM.fromList [(1, 'a'), (2, 'b')])
fromList [(2,'b')]
>>> IM.delete 3 (IM.fromList [(1, 'a')])
fromList [(1,'a')]
```

see: update, alter, data-map:delete

@fn adjust
adjust :: (a -> a) -> Key -> IntMap a -> IntMap a
alias: adjustWithKey

Applies a function to the value at a key, and returns the map unchanged if the key is absent.

`adjustWithKey` also passes the key to the function. The new value is
evaluated before it is stored. This takes *O(min(n, W))* time.

```haskell
>>> IM.adjust (* 2) 1 (IM.fromList [(1, 10), (2, 20)])
fromList [(1,20),(2,20)]
>>> IM.adjust (* 2) 3 (IM.fromList [(1, 10)])
fromList [(1,10)]
>>> IM.adjustWithKey (\k v -> k + v) 2 (IM.fromList [(2, 20)])
fromList [(2,22)]
```

see: update, alter, data-map:adjust

@fn update
update :: (a -> Maybe a) -> Key -> IntMap a -> IntMap a
alias: updateWithKey

Applies a function to the value at a key, deleting the key if the function returns `Nothing`.

`updateWithKey` also passes the key. If the key is absent, the map is
returned unchanged. This takes *O(min(n, W))* time.

```haskell
>>> IM.update (\v -> if v > 1 then Just (v - 1) else Nothing) 1 (IM.fromList [(1, 3)])
fromList [(1,2)]
>>> IM.update (\v -> if v > 1 then Just (v - 1) else Nothing) 1 (IM.fromList [(1, 1)])
fromList []
>>> IM.updateWithKey (\k v -> Just (k * v)) 4 (IM.fromList [(4, 4)])
fromList [(4,16)]
```

see: adjust, alter, data-map:update

@fn updateLookupWithKey
updateLookupWithKey :: (Key -> a -> Maybe a) -> Key -> IntMap a -> (Maybe a, IntMap a)

Updates like [[updateWithKey]] and also returns the value the key had before the update.

This differs from the `Data.Map` function of the same name, which returns
the new value when the key is updated and the old value only when it is
deleted. The `IntMap` version always returns the original value.

```haskell
>>> IM.updateLookupWithKey (\_ v -> Just (v + 1)) 1 (IM.fromList [(1, 10)])
(Just 10,fromList [(1,11)])
>>> IM.updateLookupWithKey (\_ _ -> Nothing) 1 (IM.fromList [(1, 10)])
(Just 10,fromList [])
>>> IM.updateLookupWithKey (\_ v -> Just v) 2 (IM.fromList [(1, 10)])
(Nothing,fromList [(1,10)])
```

see: update, insertLookupWithKey, data-map:updateLookupWithKey

@fn alter
alter :: (Maybe a -> Maybe a) -> Key -> IntMap a -> IntMap a

Inserts, updates or deletes the value at a key with a function from the old `Maybe` value to the new one.

The function receives `Nothing` when the key is absent and returns `Nothing`
to remove the key. Every insert, delete and update on a single key can be
written with `alter`. This takes *O(min(n, W))* time.

```haskell
>>> IM.alter (fmap (+ 1)) 1 (IM.fromList [(1, 10)])
fromList [(1,11)]
>>> IM.alter (const (Just 0)) 2 (IM.fromList [(1, 10)])
fromList [(1,10),(2,0)]
>>> IM.alter (const Nothing) 1 (IM.fromList [(1, 10)])
fromList []
>>> IM.alter (Just . maybe 1 (+ 1)) 7 IM.empty
fromList [(7,1)]
```

see: alterF, insertWith, update, data-map:alter

@fn alterF
alterF :: Functor f => (Maybe a -> f (Maybe a)) -> Key -> IntMap a -> f (IntMap a)

Alters the value at a key with a function that runs in a functor, such as `IO` or `Maybe`.

This generalises [[alter]] the same way `traverse` generalises `fmap`. With
the list functor you get one map for each result of the function.

```haskell
>>> IM.alterF (\v -> [Nothing, fmap succ v]) 1 (IM.fromList [(1, 'a')])
[fromList [],fromList [(1,'b')]]
>>> IM.alterF (\v -> if v == Just 0 then Nothing else Just (fmap (+ 1) v)) 1 (IM.fromList [(1, 0)])
Nothing
>>> IM.alterF (\v -> (v, Just 'z')) 1 (IM.fromList [(1, 'a')])
(Just 'a',fromList [(1,'z')])
```

see: alter, data-map:alterF

## Query

@fn lookup
lookup :: Key -> IntMap a -> Maybe a

Returns the value at a key, or `Nothing` if the key is absent.

This takes *O(min(n, W))* time.

```haskell
>>> IM.lookup 2 (IM.fromList [(1, 'a'), (2, 'b')])
Just 'b'
>>> IM.lookup 3 (IM.fromList [(1, 'a')])
Nothing
```

see: !?, findWithDefault, member, data-map:lookup

@fn !?
(!?) :: IntMap a -> Key -> Maybe a

Returns the value at a key, or `Nothing` if the key is absent, taking the map first.

This is [[lookup]] with the arguments flipped, which reads well as an infix
operator.

```haskell
>>> IM.fromList [(1, 'a')] IM.!? 1
Just 'a'
>>> IM.fromList [(1, 'a')] IM.!? 2
Nothing
```

see: lookup, !, data-map:!?

@fn !
(!) :: IntMap a -> Key -> a

Returns the value at a key, and throws an exception if the key is absent.

This function is partial. Use [[lookup]] or [[findWithDefault]] unless you
know the key is present.

```haskell
>>> IM.fromList [(1, 'a')] IM.! 1
'a'
>>> IM.fromList [(1, 'a')] IM.! 2
*** Exception: IntMap.!: key 2 is not an element of the map
```

see: !?, lookup, data-map:!

@fn findWithDefault
findWithDefault :: a -> Key -> IntMap a -> a

Returns the value at a key, or the default if the key is absent.

The default is the first argument.

```haskell
>>> IM.findWithDefault 0 1 (IM.fromList [(1, 10)])
10
>>> IM.findWithDefault 0 2 (IM.fromList [(1, 10)])
0
```

see: lookup, data-map:findWithDefault

@fn member
member :: Key -> IntMap a -> Bool
alias: notMember

Returns `True` if the key is in the map. `notMember` returns the negation.

This takes *O(min(n, W))* time and does not evaluate the value.

```haskell
>>> IM.member 1 (IM.fromList [(1, 'a')])
True
>>> IM.member 2 (IM.fromList [(1, 'a')])
False
>>> IM.notMember 2 (IM.fromList [(1, 'a')])
True
```

see: lookup, data-map:member

@fn null
null :: IntMap a -> Bool

Returns `True` if the map has no keys.

This takes *O(1)* time.

```haskell
>>> IM.null IM.empty
True
>>> IM.null (IM.singleton 1 'a')
False
```

see: size, data-map:null

@fn size
size :: IntMap a -> Int

Returns the number of keys in the map.

Unlike `Data.Map.size`, which is *O(1)*, this walks the whole tree and takes
*O(n)* time. If you need the size repeatedly, store it next to the map, and
use [[null]] to test for emptiness.

```haskell
>>> IM.size (IM.fromList [(1, 'a'), (2, 'b'), (1, 'c')])
2
>>> IM.size IM.empty
0
```

see: null, data-map:size

@fn lookupLT
lookupLT :: Key -> IntMap a -> Maybe (Key, a)
alias: lookupGT, lookupLE, lookupGE

Returns the entry with the greatest key less than the given key, or `Nothing` if there is none.

`lookupGT` finds the smallest key greater than the argument. `lookupLE` and
`lookupGE` also accept an exact match. All four take *O(min(n, W))* time.

```haskell
>>> m = IM.fromList [(3, 'a'), (5, 'b')]
>>> IM.lookupLT 5 m
Just (3,'a')
>>> IM.lookupGT 5 m
Nothing
>>> IM.lookupLE 5 m
Just (5,'b')
>>> IM.lookupGE 4 m
Just (5,'b')
>>> IM.lookupLT 3 m
Nothing
```

see: lookupMin, split, data-map:lookupLT

## Combining

@fn union
union :: IntMap a -> IntMap a -> IntMap a

Returns the union of two maps, taking the value from the left map for keys present in both.

This takes *O(n + m)* time and is the `<>` of the `Semigroup` instance.

```haskell
>>> IM.union (IM.fromList [(1, "left")]) (IM.fromList [(1, "right"), (2, "two")])
fromList [(1,"left"),(2,"two")]
>>> IM.union IM.empty (IM.fromList [(1, 'a')])
fromList [(1,'a')]
```

see: unionWith, unions, data-map:union

@fn unionWith
unionWith :: (a -> a -> a) -> IntMap a -> IntMap a -> IntMap a
alias: unionWithKey

Returns the union of two maps, combining values for keys in both with a function.

The function receives the value from the left map first. `unionWithKey`
also passes the key. This takes *O(n + m)* time.

```haskell
>>> IM.unionWith (+) (IM.fromList [(1, 1), (2, 2)]) (IM.fromList [(2, 20), (3, 30)])
fromList [(1,1),(2,22),(3,30)]
>>> IM.unionWithKey (\k a b -> k + a + b) (IM.fromList [(5, 1)]) (IM.fromList [(5, 2)])
fromList [(5,8)]
```

see: union, unionsWith, data-map:unionWith

@fn unions
unions :: Foldable f => f (IntMap a) -> IntMap a
alias: unionsWith

Returns the union of a collection of maps, preferring values from earlier maps.

`unionsWith f` combines values with *f*, folding from the left, so the
accumulated value is the first argument. Its type is
`Foldable f => (a -> a -> a) -> f (IntMap a) -> IntMap a`.

```haskell
>>> IM.unions [IM.fromList [(1, 'a')], IM.fromList [(1, 'b'), (2, 'c')]]
fromList [(1,'a'),(2,'c')]
>>> IM.unionsWith (+) [IM.fromList [(1, 1)], IM.fromList [(1, 10)], IM.fromList [(1, 100)]]
fromList [(1,111)]
>>> IM.unions [] :: IntMap Int
fromList []
```

see: union, unionWith, data-map:unions

@fn difference
difference :: IntMap a -> IntMap b -> IntMap a

Returns the entries of the first map whose keys do not appear in the second.

The values of the second map are ignored. This takes *O(n + m)* time.

```haskell
>>> IM.difference (IM.fromList [(1, 'a'), (2, 'b')]) (IM.fromList [(2, ())])
fromList [(1,'a')]
>>> IM.difference (IM.fromList [(1, 'a')]) (IM.empty :: IntMap ())
fromList [(1,'a')]
```

see: \\, withoutKeys, differenceWith, data-map:difference

@fn \\
(\\) :: IntMap a -> IntMap b -> IntMap a

Returns the entries of the first map whose keys do not appear in the second, as an infix operator.

This is [[difference]].

```haskell
>>> IM.fromList [(1, 'a'), (2, 'b')] IM.\\ IM.fromList [(1, 'x')]
fromList [(2,'b')]
```

see: difference, data-map:\\

@fn differenceWith
differenceWith :: (a -> b -> Maybe a) -> IntMap a -> IntMap b -> IntMap a
alias: differenceWithKey

Returns the difference of two maps, letting a function decide what happens to keys in both.

For a key present in both maps the function receives both values. If it
returns `Just y`, the key stays with value *y*, and if it returns `Nothing`,
the key is removed. Keys only in the first map are kept unchanged.
`differenceWithKey` also passes the key.

```haskell
>>> IM.differenceWith (\a b -> if a > b then Just (a - b) else Nothing) (IM.fromList [(1, 10), (2, 1), (3, 7)]) (IM.fromList [(1, 3), (2, 5)])
fromList [(1,7),(3,7)]
>>> IM.differenceWithKey (\k a _ -> if even k then Just a else Nothing) (IM.fromList [(1, 'a'), (2, 'b')]) (IM.fromList [(1, ()), (2, ())])
fromList [(2,'b')]
```

see: difference, mergeWithKey, data-map:differenceWith

@fn intersection
intersection :: IntMap a -> IntMap b -> IntMap a

Returns the entries of the first map whose keys also appear in the second.

The values come from the first map. This takes *O(n + m)* time.

```haskell
>>> IM.intersection (IM.fromList [(1, 'a'), (2, 'b')]) (IM.fromList [(2, "x"), (3, "y")])
fromList [(2,'b')]
```

see: intersectionWith, restrictKeys, data-map:intersection

@fn intersectionWith
intersectionWith :: (a -> b -> c) -> IntMap a -> IntMap b -> IntMap c
alias: intersectionWithKey

Returns the keys present in both maps, combining their values with a function.

`intersectionWithKey` also passes the key. This takes *O(n + m)* time.

```haskell
>>> IM.intersectionWith (,) (IM.fromList [(1, 'a'), (2, 'b')]) (IM.fromList [(2, True)])
fromList [(2,('b',True))]
>>> IM.intersectionWithKey (\k a b -> k * (a + b)) (IM.fromList [(3, 1)]) (IM.fromList [(3, 2)])
fromList [(3,9)]
```

see: intersection, data-map:intersectionWith

@fn disjoint
disjoint :: IntMap a -> IntMap b -> Bool

Returns `True` if the two maps have no keys in common.

This is faster than testing [[intersection]] with [[null]], because it stops
at the first shared key.

```haskell
>>> IM.disjoint (IM.fromList [(1, 'a')]) (IM.fromList [(2, 'b')])
True
>>> IM.disjoint (IM.fromList [(1, 'a')]) (IM.fromList [(1, 'b')])
False
```

see: intersection, data-map:disjoint

@fn compose
compose :: IntMap c -> IntMap Int -> IntMap c

Composes two maps, looking up each value of the second map as a key in the first.

`compose bc ab` maps each key *k* of `ab` to `bc ! (ab ! k)`, and drops keys
whose value is not a key of `bc`. Because both maps are `IntMap`s, the middle
type must be `Int`. This takes *O(n min(m, W))* time, where *n* is the size of
the second map.

```haskell
>>> IM.compose (IM.fromList [(1, 'a'), (2, 'b')]) (IM.fromList [(10, 1), (20, 3)])
fromList [(10,'a')]
```

see: data-map:compose

@fn mergeWithKey
mergeWithKey :: (Key -> a -> b -> Maybe c) -> (IntMap a -> IntMap c) -> (IntMap b -> IntMap c) -> IntMap a -> IntMap b -> IntMap c

Merges two maps with separate functions for keys in both, keys only in the left and keys only in the right.

The first function is called for each key in both maps and returns
`Nothing` to drop the key. The second and third functions transform the
submaps of keys found in only one map, and must return maps whose keys are a
subset of their argument's keys. Use `id` to keep these entries and
`const empty` to drop them. Every union, intersection and difference can be
written with `mergeWithKey`.

```haskell
>>> l = IM.fromList [(1, "a"), (2, "b")]
>>> r = IM.fromList [(2, "x"), (3, "y")]
>>> IM.mergeWithKey (\_ a b -> Just (a ++ b)) id id l r
fromList [(1,"a"),(2,"bx"),(3,"y")]
>>> IM.mergeWithKey (\_ a b -> Just (a ++ b)) id (const IM.empty) l r
fromList [(1,"a"),(2,"bx")]
>>> IM.mergeWithKey (\_ _ _ -> Nothing) id id l r
fromList [(1,"a"),(3,"y")]
```

see: unionWithKey, differenceWithKey, intersectionWithKey

## Traversal

@fn map
map :: (a -> b) -> IntMap a -> IntMap b
alias: mapWithKey

Applies a function to every value in the map.

`mapWithKey` also passes the key. Each new value is evaluated to weak head
normal form, which is what distinguishes this from `fmap`. This takes *O(n)*
time.

```haskell
>>> IM.map (* 2) (IM.fromList [(1, 10), (2, 20)])
fromList [(1,20),(2,40)]
>>> IM.mapWithKey (\k v -> show k ++ v) (IM.fromList [(1, "a"), (2, "b")])
fromList [(1,"1a"),(2,"2b")]
>>> IM.size (IM.map (const (undefined :: Int)) (IM.fromList [(1, 'a')]))
*** Exception: Prelude.undefined
```

see: mapMaybe, traverseWithKey, data-map:map

@fn traverseWithKey
traverseWithKey :: Applicative t => (Key -> a -> t b) -> IntMap a -> t (IntMap b)

Runs an action for each entry in ascending key order and collects the results into a map with the same keys.

```haskell
>>> IM.traverseWithKey (\k v -> if v > 0 then Just (k * v) else Nothing) (IM.fromList [(1, 2), (3, 4)])
Just (fromList [(1,2),(3,12)])
>>> IM.traverseWithKey (\k v -> if v > 0 then Just (k * v) else Nothing) (IM.fromList [(1, 0)])
Nothing
>>> IM.traverseWithKey (\k v -> print k >> pure v) (IM.fromList [(2, 'b'), (1, 'a')])
1
2
fromList [(1,'a'),(2,'b')]
```

see: traverseMaybeWithKey, mapWithKey, data-map:traverseWithKey

@fn traverseMaybeWithKey
traverseMaybeWithKey :: Applicative f => (Key -> a -> f (Maybe b)) -> IntMap a -> f (IntMap b)

Runs an action for each entry and keeps the keys whose result is `Just`.

This combines [[traverseWithKey]] with [[mapMaybeWithKey]].

```haskell
>>> IM.traverseMaybeWithKey (\k v -> [if even k then Just v else Nothing]) (IM.fromList [(1, 'a'), (2, 'b')])
[fromList [(2,'b')]]
>>> IM.traverseMaybeWithKey (\_ v -> if v < 0 then Left v else Right (Just v)) (IM.fromList [(1, 5), (2, -1)])
Left (-1)
```

see: traverseWithKey, mapMaybe, data-map:traverseMaybeWithKey

@fn mapAccum
mapAccum :: (a -> b -> (a, c)) -> a -> IntMap b -> (a, IntMap c)
alias: mapAccumWithKey, mapAccumRWithKey

Maps over the values in ascending key order while threading an accumulator, and returns the final accumulator and the new map.

`mapAccumWithKey` also passes the key. `mapAccumRWithKey` visits the keys in
descending order instead.

```haskell
>>> IM.mapAccum (\acc v -> (acc + v, acc)) 0 (IM.fromList [(1, 10), (2, 20), (3, 30)])
(60,fromList [(1,0),(2,10),(3,30)])
>>> IM.mapAccumWithKey (\acc k v -> (acc ++ v, k)) "" (IM.fromList [(1, "a"), (2, "b")])
("ab",fromList [(1,1),(2,2)])
>>> IM.mapAccumRWithKey (\acc k v -> (acc ++ v, k)) "" (IM.fromList [(1, "a"), (2, "b")])
("ba",fromList [(1,1),(2,2)])
```

see: map, data-map:mapAccum

@fn mapKeys
mapKeys :: (Key -> Key) -> IntMap a -> IntMap a

Applies a function to every key, keeping the value of the greatest original key when two keys collide.

This takes *O(n min(n, W))* time.

```haskell
>>> IM.mapKeys (* 10) (IM.fromList [(1, 'a'), (2, 'b')])
fromList [(10,'a'),(20,'b')]
>>> IM.mapKeys (const 0) (IM.fromList [(1, 'a'), (2, 'b')])
fromList [(0,'b')]
```

see: mapKeysWith, mapKeysMonotonic, data-map:mapKeys

@fn mapKeysWith
mapKeysWith :: (a -> a -> a) -> (Key -> Key) -> IntMap a -> IntMap a

Applies a function to every key and combines the values of colliding keys with another function.

The combining function is used as in [[fromListWith]].

```haskell
>>> IM.mapKeysWith (++) (`div` 10) (IM.fromList [(11, "a"), (12, "b"), (25, "c")])
fromList [(1,"ba"),(2,"c")]
```

see: mapKeys, data-map:mapKeysWith

@fn mapKeysMonotonic
mapKeysMonotonic :: (Key -> Key) -> IntMap a -> IntMap a

Applies a strictly increasing function to every key.

The function must map distinct keys to distinct keys in the same order. The
precondition is not checked. This takes *O(n min(n, W))* time and is somewhat
faster than [[mapKeys]].

```haskell
>>> IM.mapKeysMonotonic (* 2) (IM.fromList [(1, 'a'), (2, 'b')])
fromList [(2,'a'),(4,'b')]
```

see: mapKeys, data-map:mapKeysMonotonic

## Folds

The module exports its own folds over the values, in ascending key order, in
addition to the `Foldable` instance. The primed versions are strict in the
accumulator.

@fn foldr
foldr :: (a -> b -> b) -> b -> IntMap a -> b
alias: foldr'

Folds the values from the right, in ascending key order.

`foldr'` evaluates the accumulator at each step.

```haskell
>>> IM.foldr (:) [] (IM.fromList [(2, 'b'), (1, 'a')])
"ab"
>>> IM.foldr' (+) 0 (IM.fromList [(1, 10), (2, 20)])
30
```

see: foldrWithKey, foldl, data-map:foldr

@fn foldl
foldl :: (a -> b -> a) -> a -> IntMap b -> a
alias: foldl'

Folds the values from the left, in ascending key order.

`foldl'` evaluates the accumulator at each step and is the usual choice for
sums and counts.

```haskell
>>> IM.foldl (flip (:)) [] (IM.fromList [(1, 'a'), (2, 'b')])
"ba"
>>> IM.foldl' (+) 0 (IM.fromList [(1, 10), (2, 20)])
30
```

see: foldlWithKey, foldr, data-map:foldl

@fn foldrWithKey
foldrWithKey :: (Key -> a -> b -> b) -> b -> IntMap a -> b
alias: foldrWithKey'

Folds the keys and values from the right, in ascending key order.

`foldrWithKey'` evaluates the accumulator at each step.

```haskell
>>> IM.foldrWithKey (\k v acc -> (k, v) : acc) [] (IM.fromList [(2, 'b'), (1, 'a')])
[(1,'a'),(2,'b')]
>>> IM.foldrWithKey' (\k v acc -> k * v + acc) 0 (IM.fromList [(1, 10), (2, 20)])
50
```

see: foldr, foldlWithKey, data-map:foldrWithKey

@fn foldlWithKey
foldlWithKey :: (a -> Key -> b -> a) -> a -> IntMap b -> a
alias: foldlWithKey'

Folds the keys and values from the left, in ascending key order.

`foldlWithKey'` evaluates the accumulator at each step.

```haskell
>>> IM.foldlWithKey (\acc k v -> (k, v) : acc) [] (IM.fromList [(1, 'a'), (2, 'b')])
[(2,'b'),(1,'a')]
>>> IM.foldlWithKey' (\acc k v -> acc + k * v) 0 (IM.fromList [(1, 10), (2, 20)])
50
```

see: foldl, foldrWithKey, data-map:foldlWithKey

@fn foldMapWithKey
foldMapWithKey :: Monoid m => (Key -> a -> m) -> IntMap a -> m

Maps each key and value to a monoid and combines the results in ascending key order.

```haskell
>>> IM.foldMapWithKey (\k v -> show k ++ v) (IM.fromList [(2, "b"), (1, "a")])
"1a2b"
>>> IM.foldMapWithKey (\_ _ -> [()]) (IM.empty :: IntMap Int)
[]
```

see: foldrWithKey, data-map:foldMapWithKey

## Conversion

@fn elems
elems :: IntMap a -> [a]

Returns the values in ascending order of their keys.

The list is produced lazily.

```haskell
>>> IM.elems (IM.fromList [(2, 'b'), (1, 'a'), (-5, 'z')])
"zab"
```

see: keys, toList, data-map:elems

@fn keys
keys :: IntMap a -> [Key]

Returns the keys in ascending order.

```haskell
>>> IM.keys (IM.fromList [(2, 'b'), (-1, 'a')])
[-1,2]
```

see: keysSet, elems, data-map:keys

@fn keysSet
keysSet :: IntMap a -> IntSet

Returns the set of keys as an `IntSet`.

This takes *O(n)* time and shares no structure with the map.

```haskell
>>> IM.keysSet (IM.fromList [(2, 'b'), (1, 'a')])
fromList [1,2]
```

see: keys, fromSet, data-map:keysSet

@fn assocs
assocs :: IntMap a -> [(Key, a)]
alias: toList, toAscList

Returns the key/value pairs in ascending key order.

The three names are the same function. The list is produced lazily, so
`take` on it does not walk the whole map.

```haskell
>>> IM.toList (IM.fromList [(3, 'c'), (-1, 'a')])
[(-1,'a'),(3,'c')]
>>> IM.assocs (IM.fromList [(1, 'x')])
[(1,'x')]
>>> IM.toAscList (IM.fromList [(2, 'b'), (1, 'a')])
[(1,'a'),(2,'b')]
```

see: toDescList, fromList, data-map:toList

@fn toDescList
toDescList :: IntMap a -> [(Key, a)]

Returns the key/value pairs in descending key order.

```haskell
>>> IM.toDescList (IM.fromList [(5, 'a'), (-3, 'b'), (10, 'c')])
[(10,'c'),(5,'a'),(-3,'b')]
```

see: toAscList, data-map:toDescList

## Filtering

@fn filter
filter :: (a -> Bool) -> IntMap a -> IntMap a
alias: filterWithKey

Keeps the entries whose value satisfies the predicate.

`filterWithKey` passes the key as well. This takes *O(n)* time.

```haskell
>>> IM.filter even (IM.fromList [(1, 1), (2, 2), (3, 4)])
fromList [(2,2),(3,4)]
>>> IM.filterWithKey (\k _ -> k > 1) (IM.fromList [(1, 'a'), (2, 'b')])
fromList [(2,'b')]
```

see: partition, mapMaybe, restrictKeys, data-map:filter

@fn restrictKeys
restrictKeys :: IntMap a -> IntSet -> IntMap a

Keeps the entries whose keys are in the set.

This is [[intersection]] with an `IntSet` and takes *O(n + m)* time.

```haskell
>>> IM.restrictKeys (IM.fromList [(1, 'a'), (2, 'b'), (3, 'c')]) (IS.fromList [1, 3, 5])
fromList [(1,'a'),(3,'c')]
```

see: withoutKeys, intersection, data-map:restrictKeys

@fn withoutKeys
withoutKeys :: IntMap a -> IntSet -> IntMap a

Removes the entries whose keys are in the set.

This is [[difference]] with an `IntSet` and takes *O(n + m)* time.

```haskell
>>> IM.withoutKeys (IM.fromList [(1, 'a'), (2, 'b'), (3, 'c')]) (IS.fromList [1, 3, 5])
fromList [(2,'b')]
```

see: restrictKeys, difference, data-map:withoutKeys

@fn partition
partition :: (a -> Bool) -> IntMap a -> (IntMap a, IntMap a)
alias: partitionWithKey

Splits a map into the entries whose values satisfy the predicate and the entries that do not.

`partitionWithKey` passes the key as well.

```haskell
>>> IM.partition even (IM.fromList [(1, 1), (2, 2), (3, 4)])
(fromList [(2,2),(3,4)],fromList [(1,1)])
>>> IM.partitionWithKey (\k _ -> k < 2) (IM.fromList [(1, 'a'), (2, 'b')])
(fromList [(1,'a')],fromList [(2,'b')])
```

see: filter, mapEither, split, data-map:partition

@fn mapMaybe
mapMaybe :: (a -> Maybe b) -> IntMap a -> IntMap b
alias: mapMaybeWithKey

Applies a function to every value and keeps the entries where it returns `Just`.

`mapMaybeWithKey` passes the key as well.

```haskell
>>> IM.mapMaybe (\v -> if v > 1 then Just (v * 10) else Nothing) (IM.fromList [(1, 1), (2, 2)])
fromList [(2,20)]
>>> IM.mapMaybeWithKey (\k v -> if odd k then Just v else Nothing) (IM.fromList [(1, 'a'), (2, 'b')])
fromList [(1,'a')]
```

see: filter, mapEither, data-map:mapMaybe

@fn mapEither
mapEither :: (a -> Either b c) -> IntMap a -> (IntMap b, IntMap c)
alias: mapEitherWithKey

Applies a function to every value and splits the results into a map of `Left` values and a map of `Right` values.

`mapEitherWithKey` passes the key as well.

```haskell
>>> IM.mapEither (\v -> if v < 0 then Left v else Right (show v)) (IM.fromList [(1, -1), (2, 2)])
(fromList [(1,-1)],fromList [(2,"2")])
>>> IM.mapEitherWithKey (\k v -> if even k then Left v else Right v) (IM.fromList [(1, 'a'), (2, 'b')])
(fromList [(2,'b')],fromList [(1,'a')])
```

see: partition, mapMaybe, data-map:mapEither

@fn takeWhileAntitone
takeWhileAntitone :: (Key -> Bool) -> IntMap a -> IntMap a
alias: dropWhileAntitone, spanAntitone

Keeps the entries from the smallest key up to the first key where an antitone predicate becomes `False`.

An antitone predicate is `True` for a prefix of the keys and `False` for the
rest, such as `(< 10)`. Because of that shape the split point can be found
in *O(min(n, W))* time. `dropWhileAntitone` returns the other part and
`spanAntitone` returns both. The predicate shape is not checked, and with
another predicate the result is unspecified.

```haskell
>>> m = IM.fromList [(-3, 'a'), (5, 'b'), (10, 'c')]
>>> IM.takeWhileAntitone (< 6) m
fromList [(-3,'a'),(5,'b')]
>>> IM.dropWhileAntitone (< 6) m
fromList [(10,'c')]
>>> IM.spanAntitone (< 0) m
(fromList [(-3,'a')],fromList [(5,'b'),(10,'c')])
```

see: split, filterWithKey, data-map:takeWhileAntitone

@fn split
split :: Key -> IntMap a -> (IntMap a, IntMap a)

Splits a map into the keys less than and the keys greater than the given key.

An entry at the key itself is dropped. This takes *O(min(n, W))* time.

```haskell
>>> IM.split 2 (IM.fromList [(1, 'a'), (2, 'b'), (3, 'c')])
(fromList [(1,'a')],fromList [(3,'c')])
>>> IM.split 0 (IM.fromList [(1, 'a')])
(fromList [],fromList [(1,'a')])
```

see: splitLookup, spanAntitone, data-map:split

@fn splitLookup
splitLookup :: Key -> IntMap a -> (IntMap a, Maybe a, IntMap a)

Splits a map like [[split]] and also returns the value at the given key.

```haskell
>>> IM.splitLookup 2 (IM.fromList [(1, 'a'), (2, 'b'), (3, 'c')])
(fromList [(1,'a')],Just 'b',fromList [(3,'c')])
>>> IM.splitLookup 5 (IM.fromList [(1, 'a')])
(fromList [(1,'a')],Nothing,fromList [])
```

see: split, data-map:splitLookup

@fn splitRoot
splitRoot :: IntMap a -> [IntMap a]

Splits a map into a few non-overlapping pieces that follow the internal tree structure.

The pieces are in ascending key order, and their union is the original map.
The number and sizes of the pieces depend on the implementation, so use this
only to divide work, for example among parallel workers. This takes *O(1)*
time.

```haskell
>>> m = IM.fromList [(5, 'a'), (-3, 'b'), (10, 'c')]
>>> IM.unions (IM.splitRoot m) == m
True
>>> IM.splitRoot (IM.empty :: IntMap Char)
[]
```

see: split, data-map:splitRoot

## Submaps

@fn isSubmapOf
isSubmapOf :: Eq a => IntMap a -> IntMap a -> Bool
alias: isSubmapOfBy

Returns `True` if every key of the first map is in the second with an equal value.

`isSubmapOfBy f` compares the values with *f* instead of `==`. The function
receives the value from the first map first.

```haskell
>>> IM.isSubmapOf (IM.fromList [(1, 'a')]) (IM.fromList [(1, 'a'), (2, 'b')])
True
>>> IM.isSubmapOf (IM.fromList [(1, 'x')]) (IM.fromList [(1, 'a'), (2, 'b')])
False
>>> IM.isSubmapOfBy (<=) (IM.fromList [(1, 1)]) (IM.fromList [(1, 5), (2, 0)])
True
```

see: isProperSubmapOf, data-map:isSubmapOf

@fn isProperSubmapOf
isProperSubmapOf :: Eq a => IntMap a -> IntMap a -> Bool
alias: isProperSubmapOfBy

Returns `True` if the first map is a submap of the second and the two maps are not equal.

`isProperSubmapOfBy f` compares the values with *f*.

```haskell
>>> IM.isProperSubmapOf (IM.fromList [(1, 'a')]) (IM.fromList [(1, 'a'), (2, 'b')])
True
>>> IM.isProperSubmapOf (IM.fromList [(1, 'a')]) (IM.fromList [(1, 'a')])
False
>>> IM.isProperSubmapOfBy (<) (IM.fromList [(1, 1)]) (IM.fromList [(1, 2), (2, 0)])
True
```

see: isSubmapOf, data-map:isProperSubmapOf

## Minimum and maximum

@fn lookupMin
lookupMin :: IntMap a -> Maybe (Key, a)
alias: lookupMax

Returns the entry with the smallest key, or `Nothing` for an empty map. `lookupMax` returns the largest.

These are the total versions of [[findMin]] and [[findMax]].

```haskell
>>> IM.lookupMin (IM.fromList [(5, 'a'), (-3, 'b')])
Just (-3,'b')
>>> IM.lookupMax (IM.fromList [(5, 'a'), (-3, 'b')])
Just (5,'a')
>>> IM.lookupMin (IM.empty :: IntMap Char)
Nothing
```

see: findMin, minViewWithKey, data-map:lookupMin

@fn findMin
findMin :: IntMap a -> (Key, a)
alias: findMax

Returns the entry with the smallest key, and throws an exception for an empty map. `findMax` returns the largest.

These functions are partial. Use [[lookupMin]] and [[lookupMax]] unless the
map is known to be non-empty.

```haskell
>>> IM.findMin (IM.fromList [(5, 'a'), (-3, 'b')])
(-3,'b')
>>> IM.findMax (IM.fromList [(5, 'a'), (-3, 'b')])
(5,'a')
>>> IM.findMin (IM.empty :: IntMap Char)
*** Exception: findMin: empty map has no minimal element
```

see: lookupMin, data-map:findMin

@fn deleteMin
deleteMin :: IntMap a -> IntMap a
alias: deleteMax

Removes the entry with the smallest key. `deleteMax` removes the largest.

An empty map is returned unchanged.

```haskell
>>> IM.deleteMin (IM.fromList [(1, 'a'), (2, 'b')])
fromList [(2,'b')]
>>> IM.deleteMax (IM.fromList [(1, 'a'), (2, 'b')])
fromList [(1,'a')]
>>> IM.deleteMin (IM.empty :: IntMap Char)
fromList []
```

see: minView, deleteFindMin, data-map:deleteMin

@fn deleteFindMin
deleteFindMin :: IntMap a -> ((Key, a), IntMap a)
alias: deleteFindMax

Removes the entry with the smallest key and returns it with the remaining map. `deleteFindMax` does the same for the largest.

These functions are partial and throw an exception for an empty map. Use
[[minViewWithKey]] and [[maxViewWithKey]] instead when the map may be empty.

```haskell
>>> IM.deleteFindMin (IM.fromList [(1, 'a'), (2, 'b')])
((1,'a'),fromList [(2,'b')])
>>> IM.deleteFindMax (IM.fromList [(1, 'a'), (2, 'b')])
((2,'b'),fromList [(1,'a')])
>>> IM.deleteFindMin (IM.empty :: IntMap Char)
*** Exception: deleteFindMin: empty map has no minimal element
```

see: minViewWithKey, data-map:deleteFindMin

@fn updateMin
updateMin :: (a -> Maybe a) -> IntMap a -> IntMap a
alias: updateMax, updateMinWithKey, updateMaxWithKey

Updates the value at the smallest key, deleting the entry if the function returns `Nothing`.

`updateMax` works on the largest key, and the `WithKey` versions also pass
the key. An empty map is returned unchanged.

```haskell
>>> IM.updateMin (Just . succ) (IM.fromList [(1, 'a'), (2, 'b')])
fromList [(1,'b'),(2,'b')]
>>> IM.updateMax (const Nothing) (IM.fromList [(1, 'a'), (2, 'b')])
fromList [(1,'a')]
>>> IM.updateMinWithKey (\k v -> Just (k + v)) (IM.fromList [(1, 10), (2, 20)])
fromList [(1,11),(2,20)]
>>> IM.updateMaxWithKey (\k v -> Just (k + v)) (IM.fromList [(1, 10), (2, 20)])
fromList [(1,10),(2,22)]
```

see: update, minView, data-map:updateMin

@fn minView
minView :: IntMap a -> Maybe (a, IntMap a)
alias: maxView

Returns the value at the smallest key and the rest of the map, or `Nothing` for an empty map. `maxView` does the same for the largest key.

These functions let you consume a map in key order with pattern matching.

```haskell
>>> IM.minView (IM.fromList [(1, 'a'), (2, 'b')])
Just ('a',fromList [(2,'b')])
>>> IM.maxView (IM.fromList [(1, 'a'), (2, 'b')])
Just ('b',fromList [(1,'a')])
>>> IM.minView (IM.empty :: IntMap Char)
Nothing
```

see: minViewWithKey, data-map:minView

@fn minViewWithKey
minViewWithKey :: IntMap a -> Maybe ((Key, a), IntMap a)
alias: maxViewWithKey

Returns the entry with the smallest key and the rest of the map, or `Nothing` for an empty map. `maxViewWithKey` does the same for the largest key.

```haskell
>>> IM.minViewWithKey (IM.fromList [(1, 'a'), (2, 'b')])
Just ((1,'a'),fromList [(2,'b')])
>>> IM.maxViewWithKey (IM.fromList [(1, 'a'), (2, 'b')])
Just ((2,'b'),fromList [(1,'a')])
>>> IM.maxViewWithKey (IM.empty :: IntMap Char)
Nothing
```

see: minView, deleteFindMin, data-map:minViewWithKey

## Debugging

@fn showTree
showTree :: Whoops "Data.IntMap.showTree has moved to Data.IntMap.Internal.Debug.showTree" => IntMap a -> String
alias: showTreeWith
deprecated: Moved to Data.IntMap.Internal.Debug.

Causes a compile error that points to the module these functions moved to.

`showTree` and `showTreeWith` drew the internal tree as text. They are still
exported so that old code gets a helpful message, but the `Whoops` constraint
can never be satisfied, so any use fails to type-check. Import
`Data.IntMap.Internal.Debug` if you need the drawing.

```haskell
>>> IM.showTree (IM.fromList [(1, 'a')])
error: Data.IntMap.showTree has moved to Data.IntMap.Internal.Debug.showTree
```
