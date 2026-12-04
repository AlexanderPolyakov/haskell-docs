---
title: Data.List.NonEmpty
summary: The NonEmpty list type, which always has at least one element, and list functions adapted to it.
group: Data
order: 2
module: Data.List.NonEmpty
imports: import Data.List.NonEmpty (NonEmpty (..)); import qualified Data.List.NonEmpty as NE
links: data-list, data-foldable
---

`NonEmpty a` is a list that is known to have at least one element. It is
written `x :| xs`, a first element followed by an ordinary list of the rest.
Because the type rules out the empty case, functions such as [[head]],
[[last]] and `maximum` are total on it, and a function that requires
non-empty input can say so in its type.

```haskell
>>> NE.head (1 :| [2, 3])
1
>>> maximum (3 :| [1, 5])
5
>>> NE.nonEmpty ([] :: [Int])
Nothing
```

The type and its constructor are exported from `Data.List.NonEmpty`, and the
functions have the same names as their counterparts in the Prelude and
[[data-list:]], so the module is imported qualified, conventionally as `NE`:

```haskell no-test
import Data.List.NonEmpty (NonEmpty (..))
import qualified Data.List.NonEmpty as NE
```

You get a `NonEmpty` from a list with [[nonEmpty]], which returns `Nothing`
for `[]`, or with the `:|` constructor directly. You go back to a list with
[[toList]].

Functions that keep at least one element return a `NonEmpty`, for example
[[map]], [[reverse]], [[sort]] and [[zip]]. Functions that can remove every
element, such as [[filter]], [[take]] and [[tail]], return a plain list. The
`Foldable` functions ([[data-foldable:]]) work on `NonEmpty` as on any
container, and `foldr1`, `maximum` and `minimum` cannot fail on it. The
`Semigroup` method `sconcat` ([[data-semigroup:sconcat]]) takes a `NonEmpty`
because a semigroup has no identity element to return for an empty input.

## The type

@type NonEmpty
data NonEmpty a = a :| [a]

Represents a list with at least one element.

`NonEmpty` has instances of `Eq`, `Ord`, `Show`, `Read`, `Functor`,
`Applicative`, `Monad`, `Foldable`, `Traversable` and `Semigroup`. It has no
`Monoid` instance, because there is no empty value. `Ord` compares
lexicographically, like lists. The `Semigroup` operation `<>` appends.

```haskell
>>> (1 :| [2]) <> (3 :| [])
1 :| [2,3]
>>> compare (1 :| [2]) (1 :| [])
GT
>>> fmap (* 2) (1 :| [2, 3])
2 :| [4,6]
>>> (1 :| [2]) >>= \x -> x :| [x * 10]
1 :| [10,2,20]
>>> sum (1 :| [2, 3])
6
```

see: nonEmpty, toList

@ctor :|
(:|) :: a -> [a] -> NonEmpty a

Builds a non-empty list from its first element and a list of the remaining elements.

The constructor is right-associative with precedence 5, the same as `:`, so
`1 :| 2 : [3]` parses as `1 :| (2 : [3])`. Matching on `x :| xs` is the
usual way to take a `NonEmpty` apart.

```haskell
>>> 1 :| [2, 3]
1 :| [2,3]
>>> 1 :| 2 : [3]
1 :| [2,3]
>>> 'a' :| []
'a' :| ""
>>> let firstAndCount (x :| xs) = (x, 1 + length xs) in firstAndCount ('a' :| "bc")
('a',3)
```

see: nonEmpty, <|

## Conversion

@fn nonEmpty
nonEmpty :: [a] -> Maybe (NonEmpty a)

Converts a list to a `NonEmpty`, returning `Nothing` if the list is empty.

This is the total way to get a `NonEmpty` from a list. Check once at the
boundary, and the code after it can use the total functions of this module.

```haskell
>>> NE.nonEmpty [1, 2, 3]
Just (1 :| [2,3])
>>> NE.nonEmpty ""
Nothing
>>> NE.head <$> NE.nonEmpty [5, 6]
Just 5
```

see: fromList, toList

@fn fromList
fromList :: HasCallStack => [a] -> NonEmpty a

Converts a list to a `NonEmpty`, and throws an exception if the list is empty.

`fromList` is partial. Use [[nonEmpty]] unless the list is known to be
non-empty. Only the first cell is inspected, so the rest of the list is not
evaluated.

```haskell
>>> NE.fromList "abc"
'a' :| "bc"
>>> NE.head (NE.fromList (1 : undefined))
1
>>> NE.fromList ([] :: [Int])
*** Exception: NonEmpty.fromList: empty list
```

see: nonEmpty

@fn toList
toList :: NonEmpty a -> [a]

Converts a `NonEmpty` to an ordinary list.

The result has the same elements in the same order. `Data.Foldable` also
exports a `toList` that works on any `Foldable`, including `NonEmpty`.

```haskell
>>> NE.toList (1 :| [2, 3])
[1,2,3]
>>> NE.toList ('x' :| [])
"x"
```

see: nonEmpty, data-foldable:toList

@fn singleton
singleton :: a -> NonEmpty a

Returns a `NonEmpty` with one element.

```haskell
>>> NE.singleton 'a'
'a' :| ""
>>> NE.length (NE.singleton ())
1
```

see: nonEmpty, <|

## Basic operations

@fn head
head :: NonEmpty a -> a

Returns the first element.

Unlike the list version, this function is total.

```haskell
>>> NE.head (1 :| [2, 3])
1
>>> NE.head ('z' :| [])
'z'
```

see: last, tail, uncons

@fn last
last :: NonEmpty a -> a

Returns the last element.

The function is total but walks the whole list, so it takes *O(n)* time.

```haskell
>>> NE.last (1 :| [2, 3])
3
>>> NE.last ('z' :| [])
'z'
```

see: head, init

@fn tail
tail :: NonEmpty a -> [a]

Returns every element after the first, as a list.

The result is the list stored in the constructor, so `tail` is *O(1)*. It can
be empty.

```haskell
>>> NE.tail (1 :| [2, 3])
[2,3]
>>> NE.tail (1 :| [])
[]
```

see: head, init, uncons

@fn init
init :: NonEmpty a -> [a]

Returns every element except the last, as a list.

```haskell
>>> NE.init (1 :| [2, 3])
[1,2]
>>> NE.init (1 :| [])
[]
```

see: last, tail

@fn uncons
uncons :: NonEmpty a -> (a, Maybe (NonEmpty a))

Splits off the first element and returns the rest as a `NonEmpty`, or `Nothing` if there is no rest.

```haskell
>>> NE.uncons (1 :| [2, 3])
(1,Just (2 :| [3]))
>>> NE.uncons (1 :| [])
(1,Nothing)
```

see: head, tail

@fn length
length :: NonEmpty a -> Int

Returns the number of elements, which is at least 1.

The `Foldable` `length` gives the same result.

```haskell
>>> NE.length (1 :| [2, 3])
3
>>> NE.length ('a' :| [])
1
```

@fn !!
(!!) :: HasCallStack => NonEmpty a -> Int -> a

Returns the element at a zero-based index, and throws an exception if the index is out of range.

Index 0 is always valid. Indexing takes *O(n)* time, as for lists.

```haskell
>>> (1 :| [2, 3]) NE.!! 2
3
>>> (1 :| [2, 3]) NE.!! 5
*** Exception: Prelude.!!: index too large
>>> (1 :| [2, 3]) NE.!! (-1)
*** Exception: NonEmpty.!! negative index
```

see: head, data-list:!!

## Adding elements

@fn <|
(<|) :: a -> NonEmpty a -> NonEmpty a
cons :: a -> NonEmpty a -> NonEmpty a
alias: cons

Adds an element to the front. `cons` is the same function under a name.

```haskell
>>> 0 NE.<| (1 :| [2])
0 :| [1,2]
>>> NE.cons 'a' ('b' :| "c")
'a' :| "bc"
```

see: prependList, append

@fn append
append :: NonEmpty a -> NonEmpty a -> NonEmpty a

Appends two non-empty lists.

This is the same as `<>` for `NonEmpty`. It takes time proportional to the
length of the first argument.

```haskell
>>> NE.append (1 :| [2]) (3 :| [4])
1 :| [2,3,4]
>>> (1 :| [2]) <> (3 :| [4])
1 :| [2,3,4]
```

see: appendList, prependList

@fn appendList
appendList :: NonEmpty a -> [a] -> NonEmpty a

Appends a list to the end of a non-empty list.

```haskell
>>> NE.appendList (1 :| [2]) [3, 4]
1 :| [2,3,4]
>>> NE.appendList (1 :| []) []
1 :| []
```

see: append, prependList

@fn prependList
prependList :: [a] -> NonEmpty a -> NonEmpty a

Puts a list in front of a non-empty list.

```haskell
>>> NE.prependList [1, 2] (3 :| [4])
1 :| [2,3,4]
>>> NE.prependList [] (3 :| [])
3 :| []
```

see: appendList, <|

@fn insert
insert :: (Foldable f, Ord a) => a -> f a -> NonEmpty a

Inserts an element into a sorted container, returning a sorted non-empty list.

The second argument can be any `Foldable`, and the result always contains at
least the inserted element. The element goes before the first element that is
greater than it.

```haskell
>>> NE.insert 3 [1, 2, 4]
1 :| [2,3,4]
>>> NE.insert 3 []
3 :| []
>>> NE.insert 'b' ('a' :| "cd")
'a' :| "bcd"
```

see: sort, data-list:insert

## Transformations

@fn map
map :: (a -> b) -> NonEmpty a -> NonEmpty b

Applies a function to every element.

This is `fmap` for `NonEmpty`.

```haskell
>>> NE.map (* 2) (1 :| [2, 3])
2 :| [4,6]
>>> NE.map show (1 :| [])
"1" :| []
```

see: zipWith

@fn reverse
reverse :: NonEmpty a -> NonEmpty a

Returns the elements in reverse order.

```haskell
>>> NE.reverse (1 :| [2, 3])
3 :| [2,1]
>>> NE.reverse ('a' :| [])
'a' :| ""
```

@fn intersperse
intersperse :: a -> NonEmpty a -> NonEmpty a

Puts a separator element between the elements.

```haskell
>>> NE.intersperse 0 (1 :| [2, 3])
1 :| [0,2,0,3]
>>> NE.intersperse 0 (1 :| [])
1 :| []
```

see: data-list:intersperse

@fn transpose
transpose :: NonEmpty (NonEmpty a) -> NonEmpty (NonEmpty a)

Swaps the rows and columns of a non-empty list of non-empty lists.

As with [[data-list:transpose]], rows of different lengths are allowed and
missing elements are skipped.

```haskell
>>> NE.transpose ((1 :| [2, 3]) :| [4 :| [5, 6]])
(1 :| [4]) :| [2 :| [5],3 :| [6]]
>>> NE.transpose ((1 :| [2, 3]) :| [4 :| []])
(1 :| [4]) :| [2 :| [],3 :| []]
```

see: data-list:transpose

@fn sort
sort :: Ord a => NonEmpty a -> NonEmpty a

Sorts the elements in ascending order.

The sort is stable and takes *O(n log n)* time.

```haskell
>>> NE.sort (3 :| [1, 2])
1 :| [2,3]
>>> NE.sort ('b' :| "a")
'a' :| "b"
```

see: sortBy, sortWith, data-list:sort

@fn sortBy
sortBy :: (a -> a -> Ordering) -> NonEmpty a -> NonEmpty a

Sorts the elements with a comparison function.

The sort is stable.

```haskell
>>> NE.sortBy (flip compare) (3 :| [1, 2])
3 :| [2,1]
>>> NE.sortBy (\a b -> compare (snd a) (snd b)) ((1, 'b') :| [(2, 'a')])
(2,'a') :| [(1,'b')]
```

see: sort, sortWith

@fn sortWith
sortWith :: Ord o => (a -> o) -> NonEmpty a -> NonEmpty a

Sorts the elements by comparing the results of a key function.

`sortWith f` is `sortBy (comparing f)`, so the key is recomputed at each
comparison. For an expensive key, sort the list with
[[data-list:sortOn]] after [[toList]].

```haskell
>>> NE.sortWith negate (3 :| [1, 2])
3 :| [2,1]
>>> NE.sortWith snd ((1, 'b') :| [(2, 'a')])
(2,'a') :| [(1,'b')]
```

see: sortBy, data-list:sortOn

@fn nub
nub :: Eq a => NonEmpty a -> NonEmpty a

Removes duplicate elements, keeping the first occurrence of each.

Like [[data-list:nub]], it takes *O(n^2)* time.

```haskell
>>> NE.nub (1 :| [2, 1, 3, 2])
1 :| [2,3]
>>> NE.nub ('a' :| "aaa")
'a' :| ""
```

see: nubBy, data-list:nub

@fn nubBy
nubBy :: (a -> a -> Bool) -> NonEmpty a -> NonEmpty a

Removes elements that are equal, under a given predicate, to an earlier element.

```haskell
>>> NE.nubBy (\a b -> a `mod` 3 == b `mod` 3) (1 :| [2 .. 10])
1 :| [2,3]
```

see: nub

## Scans

@fn scanl
scanl :: Foldable f => (b -> a -> b) -> b -> f a -> NonEmpty b

Returns the successive accumulator values of a left fold, starting with the initial value.

The input can be any `Foldable`. The result always contains the initial
value, so it is non-empty even for empty input.

```haskell
>>> NE.scanl (+) 0 [1, 2, 3]
0 :| [1,3,6]
>>> NE.scanl (+) 0 []
0 :| []
```

see: scanr, scanl1, data-list:scanl

@fn scanr
scanr :: Foldable f => (a -> b -> b) -> b -> f a -> NonEmpty b

Returns the successive results of a right fold, ending with the initial value.

```haskell
>>> NE.scanr (+) 0 [1, 2, 3]
6 :| [5,3,0]
>>> NE.scanr (+) 0 []
0 :| []
```

see: scanl, scanr1, data-list:scanr

@fn scanl1
scanl1 :: (a -> a -> a) -> NonEmpty a -> NonEmpty a

Returns the running values of a left fold that starts with the first element.

```haskell
>>> NE.scanl1 (+) (1 :| [2, 3])
1 :| [3,6]
>>> NE.scanl1 max (3 :| [1, 4])
3 :| [3,4]
```

see: scanl, scanr1

@fn scanr1
scanr1 :: (a -> a -> a) -> NonEmpty a -> NonEmpty a

Returns the running results of a right fold that starts with the last element.

```haskell
>>> NE.scanr1 (+) (1 :| [2, 3])
6 :| [5,3]
>>> NE.scanr1 max (3 :| [1, 4])
4 :| [4,4]
```

see: scanr, scanl1

## Infinite and generated lists

@fn iterate
iterate :: (a -> a) -> a -> NonEmpty a

Returns the infinite non-empty list of repeated applications of a function to a starting value.

```haskell
>>> NE.take 4 (NE.iterate (* 2) 1)
[1,2,4,8]
>>> NE.head (NE.iterate undefined 'a')
'a'
```

see: repeat, data-list:iterate

@fn repeat
repeat :: a -> NonEmpty a

Returns an infinite non-empty list in which every element is the given value.

```haskell
>>> NE.take 3 (NE.repeat 'x')
"xxx"
```

see: cycle, iterate

@fn cycle
cycle :: NonEmpty a -> NonEmpty a

Repeats a non-empty list forever.

The list version [[data-list:cycle]] throws on the empty list. This one is
total because its argument cannot be empty.

```haskell
>>> NE.take 5 (NE.cycle (1 :| [2]))
[1,2,1,2,1]
>>> NE.take 3 (NE.cycle ('a' :| []))
"aaa"
```

see: repeat

@fn unfoldr
unfoldr :: (a -> (b, Maybe a)) -> a -> NonEmpty b
unfold :: (a -> (b, Maybe a)) -> a -> NonEmpty b
alias: unfold

Builds a non-empty list from a seed, emitting one element per step until the function returns `Nothing` as the next seed.

The function always produces an element, so the result has at least one.
The list version [[data-list:unfoldr]] can stop before the first element.
`unfold` is an older name for the same function and is deprecated.

```haskell
>>> NE.unfoldr (\n -> (n, if n < 3 then Just (n + 1) else Nothing)) 0
0 :| [1,2,3]
>>> NE.unfoldr (\n -> (n, Nothing)) 'a'
'a' :| ""
```

see: iterate, data-list:unfoldr

@fn some1
some1 :: Alternative f => f a -> f (NonEmpty a)

Runs an action one or more times and collects the results in a `NonEmpty`.

`some1` is `some` from [[control-applicative:]] with a result type that
records that there is at least one result. It is used with parsers. With a
type like `Maybe`, where a successful action always succeeds again, it does not
terminate.

```haskell
import Text.ParserCombinators.ReadP (char, eof, readP_to_S)

>>> readP_to_S (NE.some1 (char 'a') <* eof) "aaa"
[('a' :| "aa","")]
>>> readP_to_S (NE.some1 (char 'a')) "b"
[]
>>> NE.some1 (Nothing :: Maybe Int)
Nothing
```

see: control-applicative:some

## Sublists

These functions can return no elements, so they return a plain list.

@fn take
take :: Int -> NonEmpty a -> [a]

Returns the first *n* elements as a list, or all of them if there are fewer.

```haskell
>>> NE.take 2 (1 :| [2, 3])
[1,2]
>>> NE.take 0 (1 :| [2, 3])
[]
```

see: drop, splitAt

@fn drop
drop :: Int -> NonEmpty a -> [a]

Returns the elements after the first *n*, as a list.

```haskell
>>> NE.drop 1 (1 :| [2, 3])
[2,3]
>>> NE.drop 5 (1 :| [2, 3])
[]
```

see: take, splitAt

@fn splitAt
splitAt :: Int -> NonEmpty a -> ([a], [a])

Splits into the first *n* elements and the rest, both as lists.

```haskell
>>> NE.splitAt 1 (1 :| [2, 3])
([1],[2,3])
>>> NE.splitAt 0 (1 :| [2, 3])
([],[1,2,3])
```

see: span, take

@fn takeWhile
takeWhile :: (a -> Bool) -> NonEmpty a -> [a]

Returns the longest prefix whose elements satisfy a predicate.

```haskell
>>> NE.takeWhile (< 3) (1 :| [2, 3, 1])
[1,2]
>>> NE.takeWhile even (1 :| [2])
[]
```

see: dropWhile, span

@fn dropWhile
dropWhile :: (a -> Bool) -> NonEmpty a -> [a]

Removes the longest prefix whose elements satisfy a predicate.

```haskell
>>> NE.dropWhile (< 3) (1 :| [2, 3, 1])
[3,1]
>>> NE.dropWhile odd (1 :| [3])
[]
```

see: takeWhile, break

@fn span
span :: (a -> Bool) -> NonEmpty a -> ([a], [a])

Splits into the longest prefix that satisfies a predicate and the rest.

```haskell
>>> NE.span even (2 :| [4, 5, 6])
([2,4],[5,6])
>>> NE.span even (1 :| [2])
([],[1,2])
```

see: break, partition

@fn break
break :: (a -> Bool) -> NonEmpty a -> ([a], [a])

Splits at the first element that satisfies a predicate.

`break p` is `span (not . p)`.

```haskell
>>> NE.break (> 1) (1 :| [2, 3])
([1],[2,3])
>>> NE.break (> 9) (1 :| [2, 3])
([1,2,3],[])
```

see: span

@fn filter
filter :: (a -> Bool) -> NonEmpty a -> [a]

Returns the elements that satisfy a predicate, as a list.

```haskell
>>> NE.filter even (1 :| [2, 3, 4])
[2,4]
>>> NE.filter even (1 :| [3])
[]
```

see: partition, data-list:filter

@fn partition
partition :: (a -> Bool) -> NonEmpty a -> ([a], [a])

Splits the elements into those that satisfy a predicate and those that do not.

Both lists keep the original order.

```haskell
>>> NE.partition even (1 :| [2, 3, 4])
([2,4],[1,3])
```

see: filter, span

@fn isPrefixOf
isPrefixOf :: Eq a => [a] -> NonEmpty a -> Bool

Returns `True` if a list is a prefix of the non-empty list.

The first argument is an ordinary list, so the empty list is a prefix of
everything.

```haskell
>>> NE.isPrefixOf [1, 2] (1 :| [2, 3])
True
>>> NE.isPrefixOf [] (1 :| [2, 3])
True
>>> NE.isPrefixOf [2] (1 :| [2, 3])
False
```

see: data-list:isPrefixOf

## Prefixes and suffixes

@fn inits
inits :: Foldable f => f a -> NonEmpty [a]

Returns every prefix of a container as a list, shortest first.

The result always contains the empty prefix, so it is non-empty even for
empty input.

```haskell
>>> NE.inits [1, 2, 3]
[] :| [[1],[1,2],[1,2,3]]
>>> NE.inits ""
"" :| []
```

see: inits1, tails

@fn inits1
inits1 :: NonEmpty a -> NonEmpty (NonEmpty a)

Returns every non-empty prefix, shortest first.

The empty prefix is left out, so each prefix is itself a `NonEmpty`.

```haskell
>>> NE.inits1 (1 :| [2, 3])
(1 :| []) :| [1 :| [2],1 :| [2,3]]
```

see: inits, tails1

@fn tails
tails :: Foldable f => f a -> NonEmpty [a]

Returns every suffix of a container as a list, longest first.

The result always ends with the empty suffix.

```haskell
>>> NE.tails [1, 2, 3]
[1,2,3] :| [[2,3],[3],[]]
>>> NE.tails ""
"" :| []
```

see: tails1, inits

@fn tails1
tails1 :: NonEmpty a -> NonEmpty (NonEmpty a)

Returns every non-empty suffix, longest first.

```haskell
>>> NE.tails1 (1 :| [2, 3])
(1 :| [2,3]) :| [2 :| [3],3 :| []]
```

see: tails, inits1

## Grouping

The grouping functions return each group as a `NonEmpty`, which the result
type of [[data-list:group]] cannot express. The functions without a `1`
suffix take any `Foldable` and return a list of groups, which is empty for
empty input. The functions with a `1` suffix take a `NonEmpty` and return a
`NonEmpty` of groups.

@fn group
group :: (Foldable f, Eq a) => f a -> [NonEmpty a]

Splits a container into runs of adjacent equal elements.

Only neighbouring elements are grouped, as with [[data-list:group]].

```haskell
>>> NE.group "aabc"
['a' :| "a",'b' :| "",'c' :| ""]
>>> map (\g -> (NE.head g, length g)) (NE.group "aaabba")
[('a',3),('b',2),('a',1)]
>>> NE.group ""
[]
```

see: group1, groupBy, groupWith

@fn group1
group1 :: Eq a => NonEmpty a -> NonEmpty (NonEmpty a)

Splits a non-empty list into runs of adjacent equal elements.

```haskell
>>> NE.group1 ('a' :| "abc")
('a' :| "a") :| ['b' :| "",'c' :| ""]
```

see: group

@fn groupBy
groupBy :: Foldable f => (a -> a -> Bool) -> f a -> [NonEmpty a]
groupBy1 :: (a -> a -> Bool) -> NonEmpty a -> NonEmpty (NonEmpty a)
alias: groupBy1

Splits a container into runs of adjacent elements related by a predicate. `groupBy1` takes and returns a `NonEmpty`.

As in [[data-list:groupBy]], each element is compared with the first element
of the current group.

```haskell
>>> NE.groupBy (\a b -> even a == even b) [2, 4, 1, 3]
[2 :| [4],1 :| [3]]
>>> NE.groupBy1 (\a b -> even a == even b) (2 :| [4, 1, 3])
(2 :| [4]) :| [1 :| [3]]
```

see: groupWith, group

@fn groupWith
groupWith :: (Foldable f, Eq b) => (a -> b) -> f a -> [NonEmpty a]
groupWith1 :: Eq b => (a -> b) -> NonEmpty a -> NonEmpty (NonEmpty a)
alias: groupWith1

Splits a container into runs of adjacent elements that have the same key. `groupWith1` takes and returns a `NonEmpty`.

`groupWith f` is `groupBy (\a b -> f a == f b)`.

```haskell
>>> NE.groupWith length ["a", "b", "cc", "d"]
["a" :| ["b"],"cc" :| [],"d" :| []]
>>> NE.groupWith1 length ("a" :| ["b", "cc"])
("a" :| ["b"]) :| ["cc" :| []]
```

see: groupAllWith, groupBy

@fn groupAllWith
groupAllWith :: Ord b => (a -> b) -> [a] -> [NonEmpty a]
groupAllWith1 :: Ord b => (a -> b) -> NonEmpty a -> NonEmpty (NonEmpty a)
alias: groupAllWith1

Groups all elements that have the same key, wherever they are, with the groups ordered by key. `groupAllWith1` takes and returns a `NonEmpty`.

The list is sorted by the key first, so equal keys end up together. Within a
group, elements keep their original order. This is the usual "group by" of
SQL or `Enum.group_by` in Elixir, returned as a list in place of a map.

```haskell
>>> NE.groupAllWith (`mod` 3) [1 .. 7]
[3 :| [6],1 :| [4,7],2 :| [5]]
>>> NE.groupAllWith1 (`mod` 2) (1 :| [2, 3, 4])
(2 :| [4]) :| [1 :| [3]]
```

see: groupWith, sortWith

## Zipping

@fn zip
zip :: NonEmpty a -> NonEmpty b -> NonEmpty (a, b)

Pairs up the elements of two non-empty lists, stopping at the end of the shorter one.

```haskell
>>> NE.zip (1 :| [2, 3]) ('a' :| "b")
(1,'a') :| [(2,'b')]
```

see: zipWith, unzip

@fn zipWith
zipWith :: (a -> b -> c) -> NonEmpty a -> NonEmpty b -> NonEmpty c

Combines two non-empty lists element by element with a function, stopping at the end of the shorter one.

```haskell
>>> NE.zipWith (+) (1 :| [2]) (10 :| [20, 30])
11 :| [22]
```

see: zip

@fn unzip
unzip :: Functor f => f (a, b) -> (f a, f b)

Splits a container of pairs into a container of first components and a container of second components.

The type works for any `Functor`, so it also applies to lists and other
containers. It maps over the input twice.

```haskell
>>> NE.unzip ((1, 'a') :| [(2, 'b')])
(1 :| [2],'a' :| "b")
>>> NE.unzip [(1, 'a'), (2, 'b')]
([1,2],"ab")
```

see: zip

## Booleans

@fn xor
xor :: NonEmpty Bool -> Bool

Returns `True` if an odd number of the elements are `True`.

```haskell
>>> NE.xor (True :| [False])
True
>>> NE.xor (True :| [True, True])
True
>>> NE.xor (True :| [True])
False
```
