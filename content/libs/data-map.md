---
title: Data.Map.Strict
summary: Finite maps from ordered keys to values, stored as balanced binary trees, with values evaluated on insertion.
group: Containers
order: 1
module: Data.Map.Strict
also_modules: Data.Map
package: containers
imports: import qualified Data.Map.Strict as Map
links: data-set
---

`Data.Map.Strict` provides finite maps from ordered keys to values. A `Map k a`
is an immutable, size-balanced binary search tree, so it plays the role of a
sorted dictionary or `TreeMap` in other languages. Every update returns a new
map that shares most of its structure with the old one. The module comes from
the `containers` package, which ships with GHC.

Many names in the module clash with the Prelude (`map`, `filter`, `lookup`,
`null`, `foldr`), so it is always imported qualified, usually together with the
type:

```haskell no-test
import Data.Map.Strict (Map)
import qualified Data.Map.Strict as Map
```

Keys need an `Ord` instance and the map keeps them in ascending order. The
`Show` instance prints a map as a call to [[fromList]] with the pairs in key
order, and `Read` accepts the same syntax.

```haskell
>>> Map.fromList [(3, "c"), (1, "a"), (2, "b")]
fromList [(1,"a"),(2,"b"),(3,"c")]
>>> Map.lookup 2 (Map.fromList [(1, "a"), (2, "b")])
Just "b"
```

## Strict and lazy maps

`Data.Map.Strict` and `Data.Map` (also available as `Data.Map.Lazy`) export the
same `Map` type and functions with the same names. The difference is in what
they do with values. The functions in `Data.Map.Strict` evaluate every value to
weak head normal form before they store it, including the results of combining
functions such as the one passed to [[insertWith]]. The functions in `Data.Map`
store values as unevaluated thunks. Keys are always evaluated by both.

```haskell
import qualified Data.Map as Lazy

>>> Map.size (Lazy.insert 1 undefined Lazy.empty)
1
>>> Map.size (Map.insert 1 undefined Map.empty)
*** Exception: Prelude.undefined
```

The strict module is the right default. A map that is updated repeatedly, as a
counter or an accumulator, builds a chain of thunks under the lazy API and
leaks space. Use `Data.Map` when the values are expensive and may never be
needed, or when they refer to the map itself. Because the type is shared, the
same map can be passed to functions from both modules. The class instances
(`Functor`, `Traversable`) are also shared and are lazy, so `fmap` does not
force the new values but [[map]] does.

`Data.Map` additionally exports `fold`, `foldWithKey`, `insertWith'`,
`insertWithKey'` and `insertLookupWithKey'`, which were removed long ago. They
are kept only so that using them gives a type error that names the replacement.

## Combining and complexity

Functions that combine two maps are left-biased. [[union]] and the `<>`
operator keep the value from the left map when a key is in both, and
[[intersection]] and [[difference]] return values from the left map.

Complexities below use *n* for the size of the map, and *m* and *n* with
*m ≤ n* for the smaller and larger of two maps. Lookups and single-key updates
take *O(log n)*. Set operations take *O(m log(n/m + 1))*, which is linear for
maps of similar size and logarithmic when one map is small.

A few functions are partial. [[!]], [[elemAt]], [[findIndex]], [[findMin]],
[[findMax]], [[deleteAt]], [[updateAt]], [[deleteFindMin]] and
[[deleteFindMax]] throw an exception for a missing key, an out-of-range index
or an empty map. Each has a total counterpart that returns `Maybe`.

## The type

@type Map
data Map k a

Represents a finite map from keys of type `k` to values of type `a`, ordered by key.

A map holds at most one value per key. The constructors are hidden, so maps are
built with the functions on this page or with the `Monoid` instance. `Map k` has
instances of `Eq`, `Ord`, `Show`, `Read`, `Functor`, `Foldable`, `Traversable`,
`Semigroup`, `Monoid` and `NFData`. `Semigroup` is [[union]], and `Ord` compares
the ascending lists of pairs.

The `Foldable` instance folds over the values in key order and ignores the keys.
This means `length` is [[size]], `sum` adds the values, and `elem` searches the
values in *O(n)* time. To test for a key, use [[member]].

```haskell
>>> Map.fromList [(1, "a")] <> Map.fromList [(1, "b"), (2, "c")]
fromList [(1,"a"),(2,"c")]
>>> sum (Map.fromList [(1, 10), (2, 20)])
30
>>> elem "a" (Map.fromList [(5, "a")])
True
>>> fmap length (Map.fromList [(1, "ab"), (2, "xyz")])
fromList [(1,2),(2,3)]
>>> read "fromList [(1,\"x\")]" :: Map.Map Int String
fromList [(1,"x")]
```

see: fromList, data-set:Set, data-intmap:IntMap

## Construction

@fn empty
empty :: Map k a

Returns the map with no entries.

This takes *O(1)* time. `mempty` is the same map.

```haskell
>>> Map.empty :: Map.Map Int String
fromList []
>>> Map.null Map.empty
True
```

see: singleton, null

@fn singleton
singleton :: k -> a -> Map k a

Returns a map with a single entry.

This takes *O(1)* time. The value is evaluated to weak head normal form.

```haskell
>>> Map.singleton 1 "one"
fromList [(1,"one")]
>>> Map.size (Map.singleton 1 undefined)
*** Exception: Prelude.undefined
```

see: insert, empty

@fn fromSet
fromSet :: (k -> a) -> Set k -> Map k a

Builds a map from a set of keys by computing a value for each key.

This takes *O(n)* time because the keys are already in order. It is the inverse
of [[keysSet]] when the function reproduces the original values.

```haskell
import qualified Data.Set as Set

>>> Map.fromSet length (Set.fromList ["a", "bb", "ccc"])
fromList [("a",1),("bb",2),("ccc",3)]
>>> Map.fromSet show (Set.fromList [2, 1])
fromList [(1,"1"),(2,"2")]
```

see: keysSet, fromArgSet

@fn fromArgSet
fromArgSet :: Set (Arg k a) -> Map k a

Builds a map from a set of `Arg` pairs, using the first field of each `Arg` as the key.

`Arg` comes from [[data-semigroup:]] and compares only its first field, so a
`Set (Arg k a)` holds at most one pair per key. This takes *O(n)* time and is
the inverse of [[argSet]].

```haskell
import Data.Semigroup (Arg (..))
import qualified Data.Set as Set

>>> Map.fromArgSet (Set.fromList [Arg 2 'b', Arg 1 'a'])
fromList [(1,'a'),(2,'b')]
```

see: argSet, fromSet

## From lists

@fn fromList
fromList :: Ord k => [(k, a)] -> Map k a

Builds a map from a list of key-value pairs, keeping the last value for a repeated key.

This takes *O(n log n)* time in general and *O(n)* if the list is already sorted
by key. Every value is evaluated to weak head normal form.

```haskell
>>> Map.fromList [(2, "b"), (1, "a")]
fromList [(1,"a"),(2,"b")]
>>> Map.fromList [(1, "first"), (1, "second")]
fromList [(1,"second")]
>>> Map.fromList ([] :: [(Int, Char)])
fromList []
```

To combine the values of repeated keys instead of replacing them, use
[[fromListWith]].

see: fromListWith, fromAscList, toList

@fn fromListWith
fromListWith :: Ord k => (a -> a -> a) -> [(k, a)] -> Map k a
fromListWithKey :: Ord k => (k -> a -> a -> a) -> [(k, a)] -> Map k a
alias: fromListWithKey

Builds a map from a list of pairs, combining the values of repeated keys with a function.

The pairs are inserted from left to right with [[insertWith]], so the function
receives the new value first and the value already in the map second. With
`(++)` this reverses the order in which the values appear in the list.
`fromListWithKey` also passes the key. This takes *O(n log n)* time.

```haskell
>>> Map.fromListWith (+) [("a", 1), ("b", 1), ("a", 1)]
fromList [("a",2),("b",1)]
>>> Map.fromListWith (++) [(1, "a"), (1, "b"), (2, "c")]
fromList [(1,"ba"),(2,"c")]
>>> Map.fromListWith (flip (++)) [(1, "a"), (1, "b")]
fromList [(1,"ab")]
>>> Map.fromListWithKey (\k new old -> show k ++ new ++ old) [(1, "a"), (1, "b")]
fromList [(1,"1ba")]
```

A common use is grouping. `Map.fromListWith (++) [(k, [v]) | (k, v) <- xs]`
collects the values for each key, in reverse order of appearance.

see: fromList, insertWith, unionsWith

@fn fromAscList
fromAscList :: Eq k => [(k, a)] -> Map k a
fromDescList :: Eq k => [(k, a)] -> Map k a
alias: fromDescList

Builds a map in linear time from a list sorted by key, ascending or descending respectively.

Repeated keys are allowed, and the last value for a key is kept as in [[fromList]]. The
order of the input is not checked. An unsorted list produces a broken map in
which lookups give wrong answers, and [[valid]] returns `False` for it.

```haskell
>>> Map.fromAscList [(1, "a"), (1, "b"), (2, "c")]
fromList [(1,"b"),(2,"c")]
>>> Map.fromDescList [(3, "a"), (1, "b"), (1, "c")]
fromList [(1,"c"),(3,"a")]
>>> Map.valid (Map.fromAscList [(3, "a"), (1, "b")])
False
```

see: fromDistinctAscList, fromList

@fn fromAscListWith
fromAscListWith :: Eq k => (a -> a -> a) -> [(k, a)] -> Map k a
fromAscListWithKey :: Eq k => (k -> a -> a -> a) -> [(k, a)] -> Map k a
fromDescListWith :: Eq k => (a -> a -> a) -> [(k, a)] -> Map k a
fromDescListWithKey :: Eq k => (k -> a -> a -> a) -> [(k, a)] -> Map k a
alias: fromAscListWithKey, fromDescListWith, fromDescListWithKey

Builds a map in linear time from a sorted list, combining the values of repeated keys.

These are the linear-time versions of [[fromListWith]] and `fromListWithKey`
for input sorted in ascending or descending key order. The combining function
receives the later value first. The order of the input is not checked.

```haskell
>>> Map.fromAscListWith (++) [(1, "a"), (1, "b"), (2, "c")]
fromList [(1,"ba"),(2,"c")]
>>> Map.fromAscListWithKey (\k x y -> show k ++ x ++ y) [(1, "a"), (1, "b")]
fromList [(1,"1ba")]
>>> Map.fromDescListWith (++) [(3, "a"), (1, "b"), (1, "c")]
fromList [(1,"cb"),(3,"a")]
>>> Map.fromDescListWithKey (\k x y -> show k ++ x ++ y) [(2, "a"), (2, "b")]
fromList [(2,"2ba")]
```

see: fromAscList, fromListWith

@fn fromDistinctAscList
fromDistinctAscList :: [(k, a)] -> Map k a
fromDistinctDescList :: [(k, a)] -> Map k a
alias: fromDistinctDescList

Builds a map in linear time from a list with strictly ascending or strictly descending keys.

These functions need no `Ord` or `Eq` instance because they never compare keys.
The precondition is not checked, so repeated or unordered keys give a broken
map.

```haskell
>>> Map.fromDistinctAscList [(1, 'a'), (2, 'b')]
fromList [(1,'a'),(2,'b')]
>>> Map.fromDistinctDescList [(2, 'b'), (1, 'a')]
fromList [(1,'a'),(2,'b')]
>>> Map.valid (Map.fromDistinctAscList [(2, 'b'), (1, 'a')])
False
```

see: fromAscList, toAscList

## Insertion

@fn insert
insert :: Ord k => k -> a -> Map k a -> Map k a

Inserts a key and value, replacing the existing entry if the key is already present.

This takes *O(log n)* time. When the key is present, both the key and the value
are replaced, which matters only for keys whose `Eq` instance ignores some of
their contents. The value is evaluated to weak head normal form.

```haskell
>>> Map.insert 3 "c" (Map.fromList [(1, "a"), (2, "b")])
fromList [(1,"a"),(2,"b"),(3,"c")]
>>> Map.insert 1 "z" (Map.fromList [(1, "a"), (2, "b")])
fromList [(1,"z"),(2,"b")]
>>> Map.insert 1 "a" Map.empty
fromList [(1,"a")]
```

see: insertWith, alter, singleton

@fn insertWith
insertWith :: Ord k => (a -> a -> a) -> k -> a -> Map k a -> Map k a
insertWithKey :: Ord k => (k -> a -> a -> a) -> k -> a -> Map k a -> Map k a
alias: insertWithKey

Inserts a value, combining it with the existing value if the key is already present.

`insertWith f k new m` stores `new` if *k* is absent and `f new old` if it is
present, so the new value is the first argument of *f*. `insertWithKey` also
passes the key. This takes *O(log n)* time, and the combined value is evaluated
before it is stored, which makes `insertWith (+) k 1` a safe way to count.

```haskell
>>> Map.insertWith (+) "a" 1 (Map.fromList [("a", 5)])
fromList [("a",6)]
>>> Map.insertWith (+) "b" 1 (Map.fromList [("a", 5)])
fromList [("a",5),("b",1)]
>>> Map.insertWith (++) 1 "new" (Map.fromList [(1, "old")])
fromList [(1,"newold")]
>>> Map.insertWithKey (\k new old -> show k ++ new ++ old) 5 "x" (Map.fromList [(5, "a")])
fromList [(5,"5xa")]
```

see: insert, adjust, alter, fromListWith

@fn insertLookupWithKey
insertLookupWithKey :: Ord k => (k -> a -> a -> a) -> k -> a -> Map k a -> (Maybe a, Map k a)

Inserts like [[insertWithKey]] and also returns the value that was in the map before.

The first component is `Nothing` if the key was absent. The work is done in a
single *O(log n)* pass, instead of a [[lookup]] followed by an insertion.

```haskell
>>> Map.insertLookupWithKey (\_ new old -> new ++ old) 5 "z" (Map.fromList [(5, "a")])
(Just "a",fromList [(5,"za")])
>>> Map.insertLookupWithKey (\_ new old -> new ++ old) 9 "z" (Map.fromList [(5, "a")])
(Nothing,fromList [(5,"a"),(9,"z")])
```

see: insertWith, updateLookupWithKey

## Deletion and update

@fn delete
delete :: Ord k => k -> Map k a -> Map k a

Removes a key and its value, returning the map unchanged if the key is absent.

This takes *O(log n)* time.

```haskell
>>> Map.delete 2 (Map.fromList [(1, "a"), (2, "b")])
fromList [(1,"a")]
>>> Map.delete 9 (Map.fromList [(1, "a")])
fromList [(1,"a")]
```

see: update, alter, withoutKeys

@fn adjust
adjust :: Ord k => (a -> a) -> k -> Map k a -> Map k a
adjustWithKey :: Ord k => (k -> a -> a) -> k -> Map k a -> Map k a
alias: adjustWithKey

Applies a function to the value at a key, if the key is present.

The map is returned unchanged when the key is absent, so `adjust` never adds an
entry. `adjustWithKey` also passes the key. This takes *O(log n)* time, and the
new value is evaluated before it is stored.

```haskell
>>> Map.adjust (* 10) "a" (Map.fromList [("a", 1), ("b", 2)])
fromList [("a",10),("b",2)]
>>> Map.adjust (* 10) "z" (Map.fromList [("a", 1)])
fromList [("a",1)]
>>> Map.adjustWithKey (\k v -> k ++ v) "a" (Map.fromList [("a", "1")])
fromList [("a","a1")]
```

see: update, alter, insertWith

@fn update
update :: Ord k => (a -> Maybe a) -> k -> Map k a -> Map k a
updateWithKey :: Ord k => (k -> a -> Maybe a) -> k -> Map k a -> Map k a
alias: updateWithKey

Applies a function to the value at a key, deleting the entry if the function returns `Nothing`.

If the key is absent, the map is returned unchanged. `updateWithKey` also passes
the key. This takes *O(log n)* time.

```haskell
>>> Map.update (\v -> if v > 1 then Just (v - 1) else Nothing) "a" (Map.fromList [("a", 3)])
fromList [("a",2)]
>>> Map.update (\v -> if v > 1 then Just (v - 1) else Nothing) "a" (Map.fromList [("a", 1)])
fromList []
>>> Map.updateWithKey (\k v -> Just (k ++ v)) "a" (Map.fromList [("a", "1")])
fromList [("a","a1")]
```

see: adjust, alter, updateLookupWithKey

@fn updateLookupWithKey
updateLookupWithKey :: Ord k => (k -> a -> Maybe a) -> k -> Map k a -> (Maybe a, Map k a)

Updates like [[updateWithKey]] and also returns a value from the key's entry.

The returned value is the new value if the entry was updated and the original
value if the entry was deleted. It is `Nothing` when the key was absent. This
asymmetry differs from [[insertLookupWithKey]], which always returns the old
value. This takes *O(log n)* time.

```haskell
>>> Map.updateLookupWithKey (\_ v -> Just (v ++ "!")) 5 (Map.fromList [(5, "a")])
(Just "a!",fromList [(5,"a!")])
>>> Map.updateLookupWithKey (\_ _ -> Nothing) 5 (Map.fromList [(5, "a")])
(Just "a",fromList [])
>>> Map.updateLookupWithKey (\_ _ -> Nothing) 9 (Map.fromList [(5, "a")])
(Nothing,fromList [(5,"a")])
```

If you need the old value in every case, [[alterF]] with the pair functor gives
it.

see: update, insertLookupWithKey, alterF

@fn alter
alter :: Ord k => (Maybe a -> Maybe a) -> k -> Map k a -> Map k a

Inserts, updates or deletes the entry for a key with a function from the old value to the new one.

The function receives `Nothing` if the key is absent and `Just v` if it is
present. Returning `Nothing` removes the key, and returning `Just x` stores *x*.
Every single-key operation on this page can be written with `alter`, which
makes it the general tool when the logic depends on whether the key exists. It
takes *O(log n)* time.

```haskell
>>> Map.alter (fmap (++ "!")) 5 (Map.fromList [(5, "a")])
fromList [(5,"a!")]
>>> Map.alter (const (Just "new")) 1 (Map.fromList [(5, "a")])
fromList [(1,"new"),(5,"a")]
>>> Map.alter (const Nothing) 5 (Map.fromList [(5, "a"), (7, "c")])
fromList [(7,"c")]
>>> Map.alter (Just . maybe 1 (+ 1)) "x" (Map.fromList [("x", 41)])
fromList [("x",42)]
```

see: alterF, insertWith, update

@fn alterF
alterF :: (Functor f, Ord k) => (Maybe a -> f (Maybe a)) -> k -> Map k a -> f (Map k a)

Applies an effectful function to the entry for a key and rebuilds the map inside the functor.

This is [[alter]] generalised to any `Functor`. With the pair functor it returns
the old value together with the new map. With the list functor it produces one
map per alternative. It can also run an `IO` action to compute the new value.
The function is called once and the map is searched once, in *O(log n)* time.

```haskell
>>> Map.alterF (\old -> (old, Just "new")) 1 (Map.fromList [(1, "old")])
(Just "old",fromList [(1,"new")])
>>> Map.alterF (\v -> [Nothing, fmap (++ "!") v]) 1 (Map.fromList [(1, "a"), (2, "x")])
[fromList [(2,"x")],fromList [(1,"a!"),(2,"x")]]
>>> Map.alterF (\v -> Just (fmap (+ 1) v)) 'k' (Map.fromList [('k', 1)])
Just (fromList [('k',2)])
```

`alterF` is the lens-style accessor for a single key, which is how lens
libraries implement `at` for `Map`.

see: alter, traverseWithKey

## Querying

@fn lookup
lookup :: Ord k => k -> Map k a -> Maybe a

Returns the value at a key, or `Nothing` if the key is absent.

This takes *O(log n)* time. The key comes first, so `Map.lookup k` can be
mapped over a list of maps.

```haskell
>>> Map.lookup 2 (Map.fromList [(1, "a"), (2, "b")])
Just "b"
>>> Map.lookup 3 (Map.fromList [(1, "a"), (2, "b")])
Nothing
```

see: !?, findWithDefault, member

@fn !?
(!?) :: Ord k => Map k a -> k -> Maybe a

Returns the value at a key, or `Nothing` if the key is absent, with the map as the first argument.

`m Map.!? k` is `Map.lookup k m`. The operator is `infixl 9`, like the list
operator `!!`. It takes *O(log n)* time.

```haskell
>>> Map.fromList [(1, "a")] Map.!? 1
Just "a"
>>> Map.fromList [(1, "a")] Map.!? 2
Nothing
```

see: lookup, !

@fn !
(!) :: Ord k => Map k a -> k -> a

Returns the value at a key, and throws an exception if the key is absent.

This function is partial. Use it only when the key is known to be present, and
use [[lookup]], [[!?]] or [[findWithDefault]] otherwise. It takes *O(log n)*
time.

```haskell
>>> Map.fromList [(1, "a"), (2, "b")] Map.! 2
"b"
>>> Map.fromList [(1, 10)] Map.! 5
*** Exception: Map.!: given key is not an element in the map
```

see: !?, lookup

@fn findWithDefault
findWithDefault :: Ord k => a -> k -> Map k a -> a

Returns the value at a key, or the default if the key is absent.

The default comes first. It is not evaluated unless the key is missing. This
takes *O(log n)* time.

```haskell
>>> Map.findWithDefault 0 "b" (Map.fromList [("a", 1), ("b", 2)])
2
>>> Map.findWithDefault 0 "z" (Map.fromList [("a", 1)])
0
>>> Map.findWithDefault undefined "a" (Map.fromList [("a", 1)])
1
```

see: lookup, data-maybe:fromMaybe

@fn member
member :: Ord k => k -> Map k a -> Bool
notMember :: Ord k => k -> Map k a -> Bool
alias: notMember

Returns `True` if the key is in the map. `notMember` returns the negation.

Both take *O(log n)* time and do not evaluate the value. `elem` from the
`Foldable` instance searches the values instead of the keys.

```haskell
>>> Map.member 1 (Map.fromList [(1, "a")])
True
>>> Map.member 2 (Map.fromList [(1, "a")])
False
>>> Map.notMember 2 (Map.fromList [(1, "a")])
True
```

see: lookup, data-set:member

@fn null
null :: Map k a -> Bool

Returns `True` if the map is empty.

This takes *O(1)* time.

```haskell
>>> Map.null Map.empty
True
>>> Map.null (Map.singleton 1 'a')
False
```

see: size, empty

@fn size
size :: Map k a -> Int

Returns the number of entries in the map.

The size is stored in each node, so this takes *O(1)* time.

```haskell
>>> Map.size (Map.fromList [(1, 'a'), (2, 'b'), (1, 'c')])
2
>>> Map.size Map.empty
0
```

see: null

@fn lookupLT
lookupLT :: Ord k => k -> Map k v -> Maybe (k, v)
lookupGT :: Ord k => k -> Map k v -> Maybe (k, v)
lookupLE :: Ord k => k -> Map k v -> Maybe (k, v)
lookupGE :: Ord k => k -> Map k v -> Maybe (k, v)
alias: lookupGT, lookupLE, lookupGE

Returns the entry with the nearest key less than, greater than, at most or at least the given key.

`lookupLT k` finds the largest key below *k*, `lookupGT k` the smallest key
above it, and `lookupLE` and `lookupGE` also accept *k* itself. The result is
`Nothing` when no key qualifies. These are the ordered-map queries for ranges,
floors and ceilings, and each takes *O(log n)* time.

```haskell
m = Map.fromList [(3, "b"), (5, "a"), (7, "c")]

>>> Map.lookupLT 5 m
Just (3,"b")
>>> Map.lookupGT 5 m
Just (7,"c")
>>> Map.lookupLE 5 m
Just (5,"a")
>>> Map.lookupGE 6 m
Just (7,"c")
>>> Map.lookupLT 3 m
Nothing
```

see: lookupMin, split, data-set:lookupLT

## Combining

@fn union
union :: Ord k => Map k a -> Map k a -> Map k a

Returns a map with the keys of both maps, taking the value from the left map when a key is in both.

This is the same as `<>` on maps. It takes *O(m log(n/m + 1))* time with
*m ≤ n*. To combine the values of shared keys, use [[unionWith]].

```haskell
>>> Map.union (Map.fromList [(1, "L")]) (Map.fromList [(1, "R"), (2, "r")])
fromList [(1,"L"),(2,"r")]
>>> Map.union Map.empty (Map.fromList [(1, "a")])
fromList [(1,"a")]
```

see: unionWith, unions, intersection

@fn unionWith
unionWith :: Ord k => (a -> a -> a) -> Map k a -> Map k a -> Map k a
unionWithKey :: Ord k => (k -> a -> a -> a) -> Map k a -> Map k a -> Map k a
alias: unionWithKey

Returns the union of two maps, combining the values of shared keys with a function.

The function receives the left value first. `unionWithKey` also passes the key.
This takes *O(m log(n/m + 1))* time with *m ≤ n*.

```haskell
>>> Map.unionWith (+) (Map.fromList [("a", 1), ("b", 2)]) (Map.fromList [("b", 10)])
fromList [("a",1),("b",12)]
>>> Map.unionWithKey (\k l r -> show k ++ l ++ r) (Map.fromList [(1, "a")]) (Map.fromList [(1, "b")])
fromList [(1,"1ab")]
```

see: union, unionsWith, mergeWithKey

@fn unions
unions :: (Foldable f, Ord k) => f (Map k a) -> Map k a

Returns the left-biased union of a collection of maps.

`unions` is `foldl union empty`, so when a key is in several maps the value
from the earliest map is kept.

```haskell
>>> Map.unions [Map.fromList [(1, "first")], Map.fromList [(1, "second"), (2, "x")]]
fromList [(1,"first"),(2,"x")]
>>> Map.unions ([] :: [Map.Map Int Int])
fromList []
```

see: union, unionsWith

@fn unionsWith
unionsWith :: (Foldable f, Ord k) => (a -> a -> a) -> f (Map k a) -> Map k a

Returns the union of a collection of maps, combining the values of shared keys with a function.

The maps are folded from the left with [[unionWith]], so the accumulated value
is the first argument of the function.

```haskell
>>> Map.unionsWith (+) [Map.fromList [(1, 1)], Map.fromList [(1, 10), (2, 20)], Map.fromList [(1, 100)]]
fromList [(1,111),(2,20)]
```

see: unionWith, fromListWith

@fn difference
difference :: Ord k => Map k a -> Map k b -> Map k a

Returns the entries of the first map whose keys are not in the second map.

The values of the second map are ignored, so it can have any value type. This
takes *O(m log(n/m + 1))* time with *m ≤ n*. To remove a set of keys, use
[[withoutKeys]].

```haskell
>>> Map.difference (Map.fromList [(1, "a"), (2, "b")]) (Map.fromList [(2, ())])
fromList [(1,"a")]
>>> Map.difference (Map.fromList [(1, "a")]) (Map.fromList [(9, True)])
fromList [(1,"a")]
```

see: \\, differenceWith, withoutKeys

@fn \\
(\\) :: Ord k => Map k a -> Map k b -> Map k a

Returns the entries of the first map whose keys are not in the second map, as an operator.

`m1 Map.\\ m2` is `Map.difference m1 m2`. The operator is `infixl 9`.

```haskell
>>> Map.fromList [(1, "a"), (2, "b")] Map.\\ Map.fromList [(1, ())]
fromList [(2,"b")]
```

see: difference

@fn differenceWith
differenceWith :: Ord k => (a -> b -> Maybe a) -> Map k a -> Map k b -> Map k a
differenceWithKey :: Ord k => (k -> a -> b -> Maybe a) -> Map k a -> Map k b -> Map k a
alias: differenceWithKey

Returns the first map with each shared key updated or removed by a function of both values.

For a key in both maps, the function decides whether to keep the entry
(`Just`) or drop it (`Nothing`). Keys only in the first map are kept and keys
only in the second map are ignored. `differenceWithKey` also passes the key.
This takes *O(n + m)* time.

```haskell
>>> Map.differenceWith (\a drop -> if drop then Nothing else Just a) (Map.fromList [(1, "a"), (2, "b"), (3, "c")]) (Map.fromList [(1, True), (2, False)])
fromList [(2,"b"),(3,"c")]
>>> Map.differenceWithKey (\k a b -> Just (show k ++ a ++ b)) (Map.fromList [(1, "a")]) (Map.fromList [(1, "b")])
fromList [(1,"1ab")]
```

see: difference, mergeWithKey

@fn intersection
intersection :: Ord k => Map k a -> Map k b -> Map k a

Returns the entries of the first map whose keys are also in the second map.

The values come from the first map. This takes *O(m log(n/m + 1))* time with
*m ≤ n*. To keep a set of keys, use [[restrictKeys]].

```haskell
>>> Map.intersection (Map.fromList [(1, "a"), (2, "b")]) (Map.fromList [(2, "B"), (3, "C")])
fromList [(2,"b")]
```

see: intersectionWith, restrictKeys, disjoint

@fn intersectionWith
intersectionWith :: Ord k => (a -> b -> c) -> Map k a -> Map k b -> Map k c
intersectionWithKey :: Ord k => (k -> a -> b -> c) -> Map k a -> Map k b -> Map k c
alias: intersectionWithKey

Returns the keys present in both maps, with values computed from both sides.

This is a join on the key. `intersectionWithKey` also passes the key. It takes
*O(m log(n/m + 1))* time with *m ≤ n*.

```haskell
>>> Map.intersectionWith (,) (Map.fromList [(1, "a"), (2, "b")]) (Map.fromList [(2, True), (9, False)])
fromList [(2,("b",True))]
>>> Map.intersectionWithKey (\k a b -> k + a * b) (Map.fromList [(1, 2)]) (Map.fromList [(1, 3)])
fromList [(1,7)]
```

see: intersection, mergeWithKey

@fn disjoint
disjoint :: Ord k => Map k a -> Map k b -> Bool

Returns `True` if the two maps have no keys in common.

`disjoint a b` is `null (intersection a b)` without building the intersection.
It takes *O(m log(n/m + 1))* time with *m ≤ n*.

```haskell
>>> Map.disjoint (Map.fromList [(1, 'a')]) (Map.fromList [(2, 'b')])
True
>>> Map.disjoint (Map.fromList [(1, 'a')]) (Map.fromList [(1, 'z')])
False
```

see: intersection

@fn compose
compose :: Ord b => Map b c -> Map a b -> Map a c

Composes two maps as functions, so that `compose bc ab` maps each key of `ab` through both.

A key of `ab` whose value is not a key of `bc` is dropped. The argument order
follows function composition, which means `compose bc ab` corresponds to
`bc . ab`. It takes *O(m log n)* time, where *m* is the size of `ab` and *n* the
size of `bc`.

```haskell
>>> Map.compose (Map.fromList [(1, "one"), (2, "two")]) (Map.fromList [('a', 1), ('b', 3)])
fromList [('a',"one")]
```

see: mapMaybe, lookup

@fn mergeWithKey
mergeWithKey :: Ord k => (k -> a -> b -> Maybe c) -> (Map k a -> Map k c) -> (Map k b -> Map k c) -> Map k a -> Map k b -> Map k c

Merges two maps, with one function for shared keys and one for each side's remaining entries.

`mergeWithKey both onlyL onlyR` calls *both* for each key in both maps and keeps
the result if it is `Just`. The submaps of keys found only in the left or only
in the right map are passed to *onlyL* and *onlyR*, which must return maps whose
keys are a subset of their input. Passing `id` keeps such entries and
`const Map.empty` drops them. The merge takes *O(n + m)* time.

```haskell
>>> Map.mergeWithKey (\_ a b -> Just (a ++ b)) id (const Map.empty) (Map.fromList [(1, "a"), (2, "b")]) (Map.fromList [(2, "B"), (3, "C")])
fromList [(1,"a"),(2,"bB")]
>>> Map.mergeWithKey (\_ _ _ -> Nothing) id id (Map.fromList [(1, "a"), (2, "b")]) (Map.fromList [(2, "B"), (3, "C")])
fromList [(1,"a"),(3,"C")]
```

The `Data.Map.Merge.Strict` module offers a more general and usually faster
merge API.

see: unionWith, intersectionWith, differenceWith

## Traversal

@fn map
map :: (a -> b) -> Map k a -> Map k b
mapWithKey :: (k -> a -> b) -> Map k a -> Map k b
alias: mapWithKey

Applies a function to every value in the map. `mapWithKey` also passes the key.

The keys and the shape of the tree are unchanged, so this takes *O(n)* time.
The new values are evaluated to weak head normal form, which is the difference
from `fmap`.

```haskell
>>> Map.map length (Map.fromList [(1, "ab"), (2, "c")])
fromList [(1,2),(2,1)]
>>> Map.mapWithKey (\k v -> show k ++ v) (Map.fromList [(1, "a"), (2, "b")])
fromList [(1,"1a"),(2,"2b")]
>>> Map.size (fmap (const undefined) (Map.fromList [(1, 'a')]))
1
>>> Map.size (Map.map (const undefined) (Map.fromList [(1, 'a')]))
*** Exception: Prelude.undefined
```

see: mapKeys, traverseWithKey, mapMaybe

@fn traverseWithKey
traverseWithKey :: Applicative t => (k -> a -> t b) -> Map k a -> t (Map k b)

Runs an applicative action for each entry in key order and collects the results into a map with the same keys.

This is `traverse` with access to the key. With `Maybe` or `Either` the whole
traversal fails at the first failure.

```haskell
>>> Map.traverseWithKey (\k v -> if v > 0 then Just (k * v) else Nothing) (Map.fromList [(1, 2), (3, 4)])
Just (fromList [(1,2),(3,12)])
>>> Map.traverseWithKey (\_ v -> if v > 0 then Right v else Left v) (Map.fromList [(1, 2), (3, -4)])
Left (-4)
>>> Map.traverseWithKey (\k v -> print k >> pure (v + 1)) (Map.fromList [(2, 0), (1, 0)])
1
2
fromList [(1,1),(2,1)]
```

see: traverseMaybeWithKey, mapWithKey

@fn traverseMaybeWithKey
traverseMaybeWithKey :: Applicative f => (k -> a -> f (Maybe b)) -> Map k a -> f (Map k b)

Runs an applicative action for each entry and keeps the entries for which it returns `Just`.

This combines [[traverseWithKey]] with [[mapMaybeWithKey]]. The actions run in
key order.

```haskell
>>> Map.traverseMaybeWithKey (\_ v -> Just (if even v then Just v else Nothing)) (Map.fromList [(1, 2), (3, 5)])
Just (fromList [(1,2)])
>>> Map.traverseMaybeWithKey (\k v -> print k >> pure (if k > 1 then Just v else Nothing)) (Map.fromList [(1, 'a'), (2, 'b')])
1
2
fromList [(2,'b')]
```

see: traverseWithKey, mapMaybe

@fn mapAccum
mapAccum :: (a -> b -> (a, c)) -> a -> Map k b -> (a, Map k c)
mapAccumWithKey :: (a -> k -> b -> (a, c)) -> a -> Map k b -> (a, Map k c)
alias: mapAccumWithKey

Maps over the values in ascending key order while threading an accumulator through the calls.

The function receives the accumulator and a value and returns the new
accumulator and the new value. The result is the final accumulator and the new
map. `mapAccumWithKey` also passes the key.

```haskell
>>> Map.mapAccum (\total v -> (total + v, total)) 0 (Map.fromList [("a", 1), ("b", 2), ("c", 3)])
(6,fromList [("a",0),("b",1),("c",3)])
>>> Map.mapAccumWithKey (\acc k v -> (acc ++ v, k)) "" (Map.fromList [(5, "a"), (3, "b")])
("ba",fromList [(3,3),(5,5)])
```

see: mapAccumRWithKey, data-traversable:mapAccumL

@fn mapAccumRWithKey
mapAccumRWithKey :: (a -> k -> b -> (a, c)) -> a -> Map k b -> (a, Map k c)

Maps over the entries in descending key order while threading an accumulator through the calls.

This is [[mapAccumWithKey]] running from the largest key to the smallest.

```haskell
>>> Map.mapAccumRWithKey (\acc k v -> (acc ++ v, k)) "" (Map.fromList [(5, "a"), (3, "b"), (7, "c")])
("cab",fromList [(3,3),(5,5),(7,7)])
```

see: mapAccum

@fn mapKeys
mapKeys :: Ord k2 => (k1 -> k2) -> Map k1 a -> Map k2 a

Applies a function to every key, keeping the value of the greatest original key when new keys collide.

This rebuilds the map and takes *O(n log n)* time. If the function is strictly
increasing, [[mapKeysMonotonic]] does the same in *O(n)*.

```haskell
>>> Map.mapKeys (* 2) (Map.fromList [(1, "a"), (2, "b")])
fromList [(2,"a"),(4,"b")]
>>> Map.mapKeys (`div` 10) (Map.fromList [(1, "a"), (2, "b"), (3, "c")])
fromList [(0,"c")]
```

see: mapKeysWith, mapKeysMonotonic

@fn mapKeysWith
mapKeysWith :: Ord k2 => (a -> a -> a) -> (k1 -> k2) -> Map k1 a -> Map k2 a

Applies a function to every key and combines the values of colliding keys with another function.

The colliding values are combined as by [[fromListWith]] on the list in
ascending order of the original keys, so the value of the greater key is the
first argument. This takes *O(n log n)* time.

```haskell
>>> Map.mapKeysWith (++) (`div` 10) (Map.fromList [(1, "a"), (2, "b"), (3, "c")])
fromList [(0,"cba")]
>>> Map.mapKeysWith (+) length (Map.fromList [("ab", 1), ("cd", 2), ("e", 5)])
fromList [(1,5),(2,3)]
```

see: mapKeys, fromListWith

@fn mapKeysMonotonic
mapKeysMonotonic :: (k1 -> k2) -> Map k1 a -> Map k2 a

Applies a strictly increasing function to every key in *O(n)* time, without rebuilding the tree.

The function must preserve the order of keys, so `x < y` implies `f x < f y`.
This is not checked, and a function that breaks it produces a broken map. No
`Ord` instance is needed.

```haskell
>>> Map.mapKeysMonotonic (* 2) (Map.fromList [(5, "a"), (3, "b")])
fromList [(6,"b"),(10,"a")]
>>> Map.valid (Map.mapKeysMonotonic negate (Map.fromList [(5, "a"), (3, "b")]))
False
```

see: mapKeys

## Folds

@fn foldr
foldr :: (a -> b -> b) -> b -> Map k a -> b
foldr' :: (a -> b -> b) -> b -> Map k a -> b
alias: foldr'

Folds the values from the right, in descending key order of application, ignoring the keys.

`foldr f z` combines the values as `f v1 (f v2 (... (f vn z)))`, where `v1`
belongs to the smallest key. `foldr` is lazy in the accumulator, and `foldr'`
evaluates it at each step. Both take *O(n)* time and are the same as the
`Foldable` methods.

```haskell
>>> Map.foldr (:) [] (Map.fromList [(5, "a"), (3, "b"), (7, "c")])
["b","a","c"]
>>> Map.foldr' (\v n -> length v + n) 0 (Map.fromList [(1, "ab"), (2, "c")])
3
```

see: foldrWithKey, foldl, elems

@fn foldl
foldl :: (a -> b -> a) -> a -> Map k b -> a
foldl' :: (a -> b -> a) -> a -> Map k b -> a
alias: foldl'

Folds the values from the left, starting with the smallest key, ignoring the keys.

`foldl'` evaluates the accumulator at each step and is the usual choice for
sums and counts. `foldl` builds the result lazily. Both take *O(n)* time.

```haskell
>>> Map.foldl (flip (:)) [] (Map.fromList [(5, "a"), (3, "b"), (7, "c")])
["c","a","b"]
>>> Map.foldl' (+) 0 (Map.fromList [(1, 10), (2, 20)])
30
```

see: foldlWithKey, foldr

@fn foldrWithKey
foldrWithKey :: (k -> a -> b -> b) -> b -> Map k a -> b
foldrWithKey' :: (k -> a -> b -> b) -> b -> Map k a -> b
alias: foldrWithKey'

Folds the entries from the right, passing each key and value to the function.

The function receives the key, the value and the accumulator. `foldrWithKey'`
evaluates the accumulator at each step. With `(:)`-style functions,
`foldrWithKey` produces output in ascending key order and lazily, so it can be
consumed incrementally.

```haskell
>>> Map.foldrWithKey (\k v acc -> show k ++ v ++ acc) "" (Map.fromList [(5, "a"), (3, "b")])
"3b5a"
>>> Map.foldrWithKey' (\k v n -> k * v + n) 0 (Map.fromList [(1, 10), (2, 20)])
50
```

see: foldlWithKey, foldMapWithKey, toAscList

@fn foldlWithKey
foldlWithKey :: (a -> k -> b -> a) -> a -> Map k b -> a
foldlWithKey' :: (a -> k -> b -> a) -> a -> Map k b -> a
alias: foldlWithKey'

Folds the entries from the left, starting with the smallest key, passing each key and value to the function.

The function receives the accumulator, the key and the value. `foldlWithKey'`
evaluates the accumulator at each step and is the strict fold to use for
aggregates over keys and values.

```haskell
>>> Map.foldlWithKey (\acc k v -> acc ++ show k ++ v) "" (Map.fromList [(5, "a"), (3, "b")])
"3b5a"
>>> Map.foldlWithKey' (\n k v -> n + k * v) 0 (Map.fromList [(1, 10), (2, 20)])
50
```

see: foldrWithKey, foldl

@fn foldMapWithKey
foldMapWithKey :: Monoid m => (k -> a -> m) -> Map k a -> m

Maps each entry to a monoid and combines the results in ascending key order.

This is `foldMap` with access to the key and takes *O(n)* time.

```haskell
>>> Map.foldMapWithKey (\k v -> [(k, v)]) (Map.fromList [(5, "a"), (3, "b")])
[(3,"b"),(5,"a")]
>>> Map.foldMapWithKey (\k v -> show k ++ "=" ++ v ++ ";") (Map.fromList [(1, "x"), (2, "y")])
"1=x;2=y;"
```

see: foldrWithKey

## Conversion

@fn elems
elems :: Map k a -> [a]

Returns the values in ascending order of their keys.

The list is produced lazily in *O(n)* time.

```haskell
>>> Map.elems (Map.fromList [(5, "a"), (3, "b")])
["b","a"]
>>> Map.elems (Map.empty :: Map.Map Int Char)
""
```

see: keys, toList

@fn keys
keys :: Map k a -> [k]

Returns the keys in ascending order.

The list is produced lazily in *O(n)* time. Use [[keysSet]] if you need a set.

```haskell
>>> Map.keys (Map.fromList [(5, "a"), (3, "b")])
[3,5]
```

see: elems, keysSet

@fn assocs
assocs :: Map k a -> [(k, a)]

Returns the key-value pairs in ascending key order.

This is a synonym for [[toAscList]] and [[toList]].

```haskell
>>> Map.assocs (Map.fromList [(5, "a"), (3, "b")])
[(3,"b"),(5,"a")]
```

see: toList

@fn keysSet
keysSet :: Map k a -> Set k

Returns the set of keys.

This takes *O(n)* time and does not compare keys, because the tree is already
ordered.

```haskell
>>> Map.keysSet (Map.fromList [(1, 'a'), (2, 'b')])
fromList [1,2]
```

see: fromSet, restrictKeys, withoutKeys

@fn argSet
argSet :: Map k a -> Set (Arg k a)

Returns the entries as a set of `Arg` pairs, which compare by key.

This takes *O(n)* time and is the inverse of [[fromArgSet]].

```haskell
>>> Map.argSet (Map.fromList [(1, 'a'), (2, 'b')])
fromList [Arg 1 'a',Arg 2 'b']
```

see: fromArgSet, keysSet

@fn toList
toList :: Map k a -> [(k, a)]

Returns the key-value pairs in ascending key order.

This is the same as [[toAscList]]. It is unrelated to `Foldable`'s `toList`,
which returns only the values.

```haskell
>>> Map.toList (Map.fromList [(2, 'b'), (1, 'a')])
[(1,'a'),(2,'b')]
>>> Data.Foldable.toList (Map.fromList [(2, 'b'), (1, 'a')])
"ab"
```

see: toAscList, fromList, elems

@fn toAscList
toAscList :: Map k a -> [(k, a)]
toDescList :: Map k a -> [(k, a)]
alias: toDescList

Returns the key-value pairs in ascending or descending key order respectively.

Both produce the list lazily in *O(n)* time, so `take 3 (Map.toDescList m)`
only walks the part of the tree it needs.

```haskell
>>> Map.toAscList (Map.fromList [(5, "a"), (3, "b"), (7, "c")])
[(3,"b"),(5,"a"),(7,"c")]
>>> Map.toDescList (Map.fromList [(5, "a"), (3, "b"), (7, "c")])
[(7,"c"),(5,"a"),(3,"b")]
```

see: toList, fromAscList

## Filtering

@fn filter
filter :: (a -> Bool) -> Map k a -> Map k a
filterWithKey :: (k -> a -> Bool) -> Map k a -> Map k a
alias: filterWithKey

Keeps the entries whose value satisfies a predicate. `filterWithKey` also passes the key.

This takes *O(n)* time. For predicates on keys alone, [[restrictKeys]],
[[withoutKeys]] and the antitone functions below are faster.

```haskell
>>> Map.filter (> 1) (Map.fromList [("a", 1), ("b", 2), ("c", 3)])
fromList [("b",2),("c",3)]
>>> Map.filterWithKey (\k v -> k > 3 && v /= "c") (Map.fromList [(3, "b"), (5, "a"), (7, "c")])
fromList [(5,"a")]
```

see: partition, mapMaybe, restrictKeys

@fn restrictKeys
restrictKeys :: Ord k => Map k a -> Set k -> Map k a

Keeps only the entries whose keys are in the set.

This is [[intersection]] with a set and takes *O(m log(n/m + 1))* time with
*m ≤ n*.

```haskell
import qualified Data.Set as Set

>>> Map.restrictKeys (Map.fromList [(1, 'a'), (2, 'b'), (3, 'c')]) (Set.fromList [1, 3, 9])
fromList [(1,'a'),(3,'c')]
```

see: withoutKeys, intersection

@fn withoutKeys
withoutKeys :: Ord k => Map k a -> Set k -> Map k a

Removes the entries whose keys are in the set.

This is [[difference]] with a set and takes *O(m log(n/m + 1))* time with
*m ≤ n*.

```haskell
import qualified Data.Set as Set

>>> Map.withoutKeys (Map.fromList [(1, 'a'), (2, 'b'), (3, 'c')]) (Set.fromList [1, 3, 9])
fromList [(2,'b')]
```

see: restrictKeys, difference, delete

@fn partition
partition :: (a -> Bool) -> Map k a -> (Map k a, Map k a)
partitionWithKey :: (k -> a -> Bool) -> Map k a -> (Map k a, Map k a)
alias: partitionWithKey

Splits a map into the entries that satisfy a predicate and the entries that do not.

The first map holds the entries for which the predicate is `True`.
`partitionWithKey` also passes the key. This takes *O(n)* time.

```haskell
>>> Map.partition even (Map.fromList [(1, 1), (2, 2), (3, 3)])
(fromList [(2,2)],fromList [(1,1),(3,3)])
>>> Map.partitionWithKey (\k _ -> k > 3) (Map.fromList [(5, "a"), (3, "b"), (7, "c")])
(fromList [(5,"a"),(7,"c")],fromList [(3,"b")])
```

see: filter, mapEither, spanAntitone

@fn takeWhileAntitone
takeWhileAntitone :: (k -> Bool) -> Map k a -> Map k a
dropWhileAntitone :: (k -> Bool) -> Map k a -> Map k a
alias: dropWhileAntitone

Keeps or drops the longest prefix of keys, in ascending order, that satisfies an antitone predicate.

An antitone predicate is `True` for some prefix of the keys and `False` for
the rest, such as `(< 6)`. Because the boundary can be found by searching the
tree, both functions take *O(log n)* time. The precondition is not checked, and
for other predicates the result is unspecified.

```haskell
>>> Map.takeWhileAntitone (< 6) (Map.fromList [(3, "b"), (5, "a"), (7, "c")])
fromList [(3,"b"),(5,"a")]
>>> Map.dropWhileAntitone (< 6) (Map.fromList [(3, "b"), (5, "a"), (7, "c")])
fromList [(7,"c")]
```

see: spanAntitone, split, lookupLT

@fn spanAntitone
spanAntitone :: (k -> Bool) -> Map k a -> (Map k a, Map k a)

Splits a map where an antitone predicate on the keys changes from `True` to `False`.

`spanAntitone p m` is `(takeWhileAntitone p m, dropWhileAntitone p m)` computed
in one *O(log n)* pass.

```haskell
>>> Map.spanAntitone (< 4) (Map.fromList [(3, "b"), (5, "a"), (7, "c")])
(fromList [(3,"b")],fromList [(5,"a"),(7,"c")])
```

see: takeWhileAntitone, split

@fn mapMaybe
mapMaybe :: (a -> Maybe b) -> Map k a -> Map k b
mapMaybeWithKey :: (k -> a -> Maybe b) -> Map k a -> Map k b
alias: mapMaybeWithKey

Applies a function to every value and keeps the results that are `Just`.

This combines [[map]] and [[filter]]. `mapMaybeWithKey` also passes the key.
It takes *O(n)* time.

```haskell
>>> Map.mapMaybe (\v -> if v > 1 then Just (v * 10) else Nothing) (Map.fromList [("a", 1), ("b", 2)])
fromList [("b",20)]
>>> Map.mapMaybeWithKey (\k v -> if odd k then Just (show k ++ v) else Nothing) (Map.fromList [(1, "a"), (2, "b")])
fromList [(1,"1a")]
```

see: filter, mapEither, data-maybe:mapMaybe

@fn mapEither
mapEither :: (a -> Either b c) -> Map k a -> (Map k b, Map k c)
mapEitherWithKey :: (k -> a -> Either b c) -> Map k a -> (Map k b, Map k c)
alias: mapEitherWithKey

Applies a function to every value and splits the results into a map of `Left` values and a map of `Right` values.

`mapEitherWithKey` also passes the key. This takes *O(n)* time.

```haskell
>>> Map.mapEither (\v -> if v > 2 then Left v else Right (show v)) (Map.fromList [(1, 1), (2, 3)])
(fromList [(2,3)],fromList [(1,"1")])
>>> Map.mapEitherWithKey (\k v -> if even k then Left v else Right v) (Map.fromList [(1, 'a'), (2, 'b')])
(fromList [(2,'b')],fromList [(1,'a')])
```

see: partition, mapMaybe

@fn split
split :: Ord k => k -> Map k a -> (Map k a, Map k a)

Splits a map into the entries with keys less than and greater than the given key.

The entry for the key itself, if present, is in neither result. Use
[[splitLookup]] to get it. This takes *O(log n)* time.

```haskell
>>> Map.split 5 (Map.fromList [(3, "b"), (5, "a"), (7, "c")])
(fromList [(3,"b")],fromList [(7,"c")])
>>> Map.split 4 (Map.fromList [(3, "b"), (5, "a"), (7, "c")])
(fromList [(3,"b")],fromList [(5,"a"),(7,"c")])
```

see: splitLookup, spanAntitone, splitAt

@fn splitLookup
splitLookup :: Ord k => k -> Map k a -> (Map k a, Maybe a, Map k a)

Splits a map at a key like [[split]] and also returns the value at that key.

This takes *O(log n)* time.

```haskell
>>> Map.splitLookup 5 (Map.fromList [(3, "b"), (5, "a"), (7, "c")])
(fromList [(3,"b")],Just "a",fromList [(7,"c")])
>>> Map.splitLookup 4 (Map.fromList [(3, "b"), (5, "a")])
(fromList [(3,"b")],Nothing,fromList [(5,"a")])
```

see: split

@fn splitRoot
splitRoot :: Map k b -> [Map k b]

Splits a map into a few pieces along the tree structure, in ascending key order.

The pieces are the left subtree, the root entry and the right subtree, with
empty pieces omitted. The exact split depends on the shape of the tree, so do
not rely on it. It is meant for dividing work in parallel or divide-and-conquer
code and takes *O(1)* time.

```haskell
m = Map.fromList (zip [1 .. 100] ['a' ..])

>>> Map.unions (Map.splitRoot m) == m
True
>>> length (Map.splitRoot m) <= 3
True
>>> Map.splitRoot (Map.empty :: Map.Map Int Int)
[]
```

see: split

## Submaps

@fn isSubmapOf
isSubmapOf :: (Ord k, Eq a) => Map k a -> Map k a -> Bool
isSubmapOfBy :: Ord k => (a -> b -> Bool) -> Map k a -> Map k b -> Bool
alias: isSubmapOfBy

Returns `True` if every key of the first map is in the second with an equal value.

`isSubmapOfBy f` uses *f* instead of `==` to compare a value of the first map
with the value of the second. Both take *O(m log(n/m + 1))* time with *m ≤ n*.

```haskell
>>> Map.isSubmapOf (Map.fromList [(1, 'a')]) (Map.fromList [(1, 'a'), (2, 'b')])
True
>>> Map.isSubmapOf (Map.fromList [(1, 'z')]) (Map.fromList [(1, 'a'), (2, 'b')])
False
>>> Map.isSubmapOfBy (<=) (Map.fromList [(1, 1)]) (Map.fromList [(1, 2), (2, 3)])
True
```

see: isProperSubmapOf, data-set:isSubsetOf

@fn isProperSubmapOf
isProperSubmapOf :: (Ord k, Eq a) => Map k a -> Map k a -> Bool
isProperSubmapOfBy :: Ord k => (a -> b -> Bool) -> Map k a -> Map k b -> Bool
alias: isProperSubmapOfBy

Returns `True` if the first map is a submap of the second and the two are not equal.

The maps are unequal when the second has more keys. `isProperSubmapOfBy`
compares values with the given function.

```haskell
>>> Map.isProperSubmapOf (Map.fromList [(1, 'a')]) (Map.fromList [(1, 'a'), (2, 'b')])
True
>>> Map.isProperSubmapOf (Map.fromList [(1, 'a')]) (Map.fromList [(1, 'a')])
False
>>> Map.isProperSubmapOfBy (<) (Map.fromList [(1, 1)]) (Map.fromList [(1, 2), (2, 0)])
True
```

see: isSubmapOf

## Indexed

Every entry has an index, its position in ascending key order, starting at 0.
These functions use the sizes stored in the tree to work with indices in
*O(log n)* time.

@fn lookupIndex
lookupIndex :: Ord k => k -> Map k a -> Maybe Int

Returns the index of a key in ascending key order, or `Nothing` if the key is absent.

This takes *O(log n)* time.

```haskell
>>> Map.lookupIndex 7 (Map.fromList [(3, "b"), (5, "a"), (7, "c")])
Just 2
>>> Map.lookupIndex 4 (Map.fromList [(3, "b"), (5, "a")])
Nothing
```

see: findIndex, elemAt

@fn findIndex
findIndex :: Ord k => k -> Map k a -> Int

Returns the index of a key in ascending key order, and throws an exception if the key is absent.

This function is partial. [[lookupIndex]] is the total version.

```haskell
>>> Map.findIndex 5 (Map.fromList [(3, "b"), (5, "a")])
1
>>> Map.findIndex 4 (Map.fromList [(3, "b"), (5, "a")])
*** Exception: Map.findIndex: element is not in the map
```

see: lookupIndex

@fn elemAt
elemAt :: Int -> Map k a -> (k, a)

Returns the entry at an index in ascending key order, and throws an exception if the index is out of range.

This function is partial. Check the index against [[size]] first, or use
`Map.lookupMin (Map.drop i m)` for a total version.

```haskell
>>> Map.elemAt 0 (Map.fromList [(3, "b"), (5, "a")])
(3,"b")
>>> Map.elemAt 9 (Map.fromList [(3, "b"), (5, "a")])
*** Exception: Map.elemAt: index out of range
```

see: lookupIndex, take

@fn take
take :: Int -> Map k a -> Map k a

Returns the entries with the given number of smallest keys.

A count larger than the size returns the whole map, and a negative count
returns the empty map. This takes *O(log n)* time.

```haskell
>>> Map.take 2 (Map.fromList [(3, "b"), (5, "a"), (7, "c")])
fromList [(3,"b"),(5,"a")]
>>> Map.take 10 (Map.fromList [(3, "b")])
fromList [(3,"b")]
```

see: drop, splitAt

@fn drop
drop :: Int -> Map k a -> Map k a

Removes the entries with the given number of smallest keys.

A count larger than the size returns the empty map. This takes *O(log n)*
time.

```haskell
>>> Map.drop 2 (Map.fromList [(3, "b"), (5, "a"), (7, "c")])
fromList [(7,"c")]
>>> Map.drop 0 (Map.fromList [(3, "b")])
fromList [(3,"b")]
```

see: take, splitAt

@fn splitAt
splitAt :: Int -> Map k a -> (Map k a, Map k a)

Splits a map at an index, returning `(take i m, drop i m)`.

This takes *O(log n)* time.

```haskell
>>> Map.splitAt 1 (Map.fromList [(3, "b"), (5, "a"), (7, "c")])
(fromList [(3,"b")],fromList [(5,"a"),(7,"c")])
```

see: take, drop, split

@fn updateAt
updateAt :: (k -> a -> Maybe a) -> Int -> Map k a -> Map k a

Updates or deletes the entry at an index, and throws an exception if the index is out of range.

The function receives the key and the value and returns `Nothing` to delete
the entry. This function is partial in the index.

```haskell
>>> Map.updateAt (\_ v -> Just (v ++ "!")) 0 (Map.fromList [(3, "b"), (5, "a")])
fromList [(3,"b!"),(5,"a")]
>>> Map.updateAt (\_ _ -> Nothing) 1 (Map.fromList [(3, "b"), (5, "a")])
fromList [(3,"b")]
>>> Map.size (Map.updateAt (\_ _ -> Nothing) 9 (Map.fromList [(3, "b")]))
*** Exception: Map.updateAt: index out of range
```

see: deleteAt, elemAt

@fn deleteAt
deleteAt :: Int -> Map k a -> Map k a

Deletes the entry at an index, and throws an exception if the index is out of range.

This function is partial. It takes *O(log n)* time.

```haskell
>>> Map.deleteAt 0 (Map.fromList [(3, "b"), (5, "a")])
fromList [(5,"a")]
>>> Map.size (Map.deleteAt 9 (Map.fromList [(3, "b")]))
*** Exception: Map.deleteAt: index out of range
```

see: updateAt, delete

## Minimum and maximum

@fn lookupMin
lookupMin :: Map k a -> Maybe (k, a)
lookupMax :: Map k a -> Maybe (k, a)
alias: lookupMax

Returns the entry with the smallest or largest key respectively, or `Nothing` for an empty map.

Both take *O(log n)* time.

```haskell
>>> Map.lookupMin (Map.fromList [(5, "a"), (3, "b")])
Just (3,"b")
>>> Map.lookupMax (Map.fromList [(5, "a"), (3, "b")])
Just (5,"a")
>>> Map.lookupMin (Map.empty :: Map.Map Int Int)
Nothing
```

see: findMin, minViewWithKey

@fn findMin
findMin :: Map k a -> (k, a)
findMax :: Map k a -> (k, a)
alias: findMax

Returns the entry with the smallest or largest key respectively, and throws an exception for an empty map.

Both functions are partial. [[lookupMin]] and `lookupMax` are the total
versions.

```haskell
>>> Map.findMin (Map.fromList [(5, "a"), (3, "b")])
(3,"b")
>>> Map.findMax (Map.fromList [(5, "a"), (3, "b")])
(5,"a")
>>> Map.findMin (Map.empty :: Map.Map Int Int)
*** Exception: Map.findMin: empty map has no minimal element
```

see: lookupMin

@fn deleteMin
deleteMin :: Map k a -> Map k a
deleteMax :: Map k a -> Map k a
alias: deleteMax

Removes the entry with the smallest or largest key respectively.

An empty map is returned unchanged. Both take *O(log n)* time.

```haskell
>>> Map.deleteMin (Map.fromList [(5, "a"), (3, "b"), (7, "c")])
fromList [(5,"a"),(7,"c")]
>>> Map.deleteMax (Map.fromList [(5, "a"), (3, "b"), (7, "c")])
fromList [(3,"b"),(5,"a")]
>>> Map.deleteMin (Map.empty :: Map.Map Int Int)
fromList []
```

see: minViewWithKey, deleteFindMin

@fn deleteFindMin
deleteFindMin :: Map k a -> ((k, a), Map k a)
deleteFindMax :: Map k a -> ((k, a), Map k a)
alias: deleteFindMax

Removes the entry with the smallest or largest key and returns it with the remaining map.

Both functions are partial and throw an exception for an empty map. The total
versions are [[minViewWithKey]] and `maxViewWithKey`.

```haskell
>>> Map.deleteFindMin (Map.fromList [(5, "a"), (3, "b")])
((3,"b"),fromList [(5,"a")])
>>> Map.deleteFindMax (Map.fromList [(5, "a"), (3, "b")])
((5,"a"),fromList [(3,"b")])
>>> fst (Map.deleteFindMin (Map.empty :: Map.Map Int Int))
*** Exception: Map.deleteFindMin: can not return the minimal element of an empty map
```

see: minViewWithKey

@fn updateMin
updateMin :: (a -> Maybe a) -> Map k a -> Map k a
updateMax :: (a -> Maybe a) -> Map k a -> Map k a
alias: updateMax

Updates or deletes the value at the smallest or largest key respectively.

The function returns `Nothing` to delete the entry. An empty map is returned
unchanged. Both take *O(log n)* time.

```haskell
>>> Map.updateMin (Just . (++ "!")) (Map.fromList [(5, "a"), (3, "b")])
fromList [(3,"b!"),(5,"a")]
>>> Map.updateMax (const Nothing) (Map.fromList [(5, "a"), (3, "b")])
fromList [(3,"b")]
```

see: updateMinWithKey

@fn updateMinWithKey
updateMinWithKey :: (k -> a -> Maybe a) -> Map k a -> Map k a
updateMaxWithKey :: (k -> a -> Maybe a) -> Map k a -> Map k a
alias: updateMaxWithKey

Updates or deletes the entry at the smallest or largest key, passing the key to the function.

These are [[updateMin]] and `updateMax` with access to the key.

```haskell
>>> Map.updateMinWithKey (\k v -> if k > 3 then Just v else Nothing) (Map.fromList [(5, "a"), (3, "b")])
fromList [(5,"a")]
>>> Map.updateMaxWithKey (\k v -> Just (show k ++ v)) (Map.fromList [(5, "a"), (3, "b")])
fromList [(3,"b"),(5,"5a")]
```

see: updateMin

@fn minView
minView :: Map k a -> Maybe (a, Map k a)
maxView :: Map k a -> Maybe (a, Map k a)
alias: maxView

Returns the value at the smallest or largest key together with the rest of the map, or `Nothing` if the map is empty.

These functions let you use a map as a priority queue by repeatedly taking the
smallest entry. Both take *O(log n)* time. Use [[minViewWithKey]] if you also
need the key.

```haskell
>>> Map.minView (Map.fromList [(5, "a"), (3, "b")])
Just ("b",fromList [(5,"a")])
>>> Map.maxView (Map.fromList [(5, "a"), (3, "b")])
Just ("a",fromList [(3,"b")])
>>> Map.minView (Map.empty :: Map.Map Int Int)
Nothing
```

see: minViewWithKey, lookupMin

@fn minViewWithKey
minViewWithKey :: Map k a -> Maybe ((k, a), Map k a)
maxViewWithKey :: Map k a -> Maybe ((k, a), Map k a)
alias: maxViewWithKey

Returns the entry with the smallest or largest key together with the rest of the map, or `Nothing` if the map is empty.

These are the total versions of [[deleteFindMin]] and `deleteFindMax`.

```haskell
>>> Map.minViewWithKey (Map.fromList [(5, "a"), (3, "b"), (7, "c")])
Just ((3,"b"),fromList [(5,"a"),(7,"c")])
>>> Map.maxViewWithKey (Map.fromList [(5, "a"), (3, "b")])
Just ((5,"a"),fromList [(3,"b")])
>>> Map.maxViewWithKey (Map.empty :: Map.Map Int Int)
Nothing
```

see: minView, deleteFindMin

## Debugging

@fn valid
valid :: Ord k => Map k a -> Bool

Returns `True` if the internal invariants of the map hold.

The check covers key order, balance and the stored sizes, and takes *O(n)*
time. A map built only with the functions on this page is always valid. A map
can become invalid through functions with unchecked preconditions, such as
[[fromDistinctAscList]] or [[mapKeysMonotonic]], so `valid` is useful in tests
of code that uses them.

```haskell
>>> Map.valid (Map.fromList [(2, 'b'), (1, 'a')])
True
>>> Map.valid (Map.fromAscList [(3, 'a'), (1, 'b')])
False
```

The module still exports [[showTree]] and `showTreeWith`, which no longer work.

see: fromAscList

@fn showTree
showTree :: Whoops "showTree has moved to Data.Map.Internal.Debug.showTree." => Map k a -> String
alias: showTreeWith
deprecated: Moved to Data.Map.Internal.Debug.

Causes a compile error that points to the module these functions moved to.

`showTree` and `showTreeWith` drew the internal tree as text. They are still
exported so that old code gets a helpful message, but the `Whoops` constraint
can never be satisfied, so any use fails to type-check. Import
`Data.Map.Internal.Debug` if you need the drawing.

```haskell
>>> Map.showTree (Map.fromList [(1, 'a')])
error: showTree has moved to Data.Map.Internal.Debug.showTree.
```

see: valid
