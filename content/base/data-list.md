---
title: Data.List
summary: Functions on lazy singly linked lists, from slicing and searching to sorting, zipping and set operations.
group: Data
order: 1
module: Data.List
imports: import Data.List
links: data-foldable, data-list-nonempty
---

The list type `[a]` is a lazy, immutable, singly linked list. A list is either
empty (`[]`) or a head element consed onto a tail (`x : xs`), and `[1, 2, 3]`
is notation for `1 : 2 : 3 : []`. Because the cells are built on demand, a list
can be infinite, and most functions here produce their output incrementally,
so they work on infinite lists as long as you only consume a finite prefix.

```haskell
>>> take 5 (filter even [1 ..])
[2,4,6,8,10]
>>> 1 : 2 : [3]
[1,2,3]
>>> "abc" == ['a', 'b', 'c']
True
```

Access to the head is *O(1)*, and anything that reaches the *n*th element,
including [[last]], [[!!]] and `length`, is *O(n)*. Appending with [[++]]
copies the left list. For indexed access or appending at both ends, use
`Data.Sequence` ([[data-sequence:]]), and for packed text use `Data.Text`
([[data-text:]]). `String` is a type synonym for `[Char]`, so every function
on this page works on strings.

Many of these functions are in the Prelude (`map`, `filter`, `zip`, `take`,
`lines` and others). The rest have to be imported. Importing the whole module
unqualified is common and causes no clashes in GHC 9.6, but an explicit import
list or a qualified import keeps the origin of each name visible:

```haskell no-test
import Data.List (sortOn, nub, isPrefixOf)
import qualified Data.List as L
```

`Data.List` also re-exports the `Foldable` class and its functions, which work
on any container, lists included. They are documented on
[[data-foldable:]]. That covers [[data-foldable:foldr]], [[data-foldable:foldl]],
[[data-foldable:foldl']], [[data-foldable:foldr1]], [[data-foldable:foldl1]],
[[data-foldable:null]], [[data-foldable:length]], [[data-foldable:elem]],
[[data-foldable:notElem]], [[data-foldable:sum]], [[data-foldable:product]],
[[data-foldable:maximum]], [[data-foldable:minimum]],
[[data-foldable:maximumBy]], [[data-foldable:minimumBy]],
[[data-foldable:concat]], [[data-foldable:concatMap]], [[data-foldable:and]],
[[data-foldable:or]], [[data-foldable:any]], [[data-foldable:all]] and
[[data-foldable:find]]. The re-exported [[data-traversable:mapAccumL]] and
[[data-traversable:mapAccumR]] are documented on [[data-traversable:]].

Functions whose name ends in `By` take an explicit equality or comparison
function in place of the `Eq` or `Ord` instance. The `generic` functions take
or return any `Integral` or `Num` type in place of `Int`.

Partial functions such as [[head]] and [[!!]] throw an exception on input
they cannot handle. Pattern matching, [[uncons]] or `Data.List.NonEmpty`
([[data-list-nonempty:]]) avoid the failure case.

## Basic operations

@fn ++
(++) :: [a] -> [a] -> [a]

Appends two lists.

`xs ++ ys` takes *O(length xs)* time, because it copies the cells of *xs* and
shares *ys*. It is lazy in both arguments, so the second list is not touched
until the first one has been consumed. The operator is right-associative,
which makes a chain `a ++ b ++ c` linear. A left-nested chain such as a loop
that appends one element at a time with `acc ++ [x]` is quadratic. Build the
list in reverse with `:` and call [[reverse]] once, or use a difference list
or `Data.Sequence`.

```haskell
>>> [1, 2] ++ [3, 4]
[1,2,3,4]
>>> "foo" ++ "" ++ "bar"
"foobar"
>>> take 3 ([1, 2] ++ [3 ..])
[1,2,3]
>>> take 2 ([1, 2] ++ undefined)
[1,2]
```

see: data-foldable:concat, intercalate

@fn head
head :: HasCallStack => [a] -> a

Returns the first element of a list, and throws an exception for the empty list.

`head` is partial. Pattern matching, [[uncons]] or
[[data-maybe:listToMaybe]] handle the empty case without an exception, and a
`NonEmpty` list has a total `head`.

```haskell
>>> head [1, 2, 3]
1
>>> head [1 ..]
1
>>> head ([] :: [Int])
*** Exception: Prelude.head: empty list
```

see: last, uncons, tail

@fn last
last :: HasCallStack => [a] -> a

Returns the last element of a list, and throws an exception for the empty list.

`last` walks the whole list, so it is *O(n)* and does not terminate on an
infinite list.

```haskell
>>> last [1, 2, 3]
3
>>> last "x"
'x'
>>> last ([] :: [Int])
*** Exception: Prelude.last: empty list
```

see: head, init

@fn tail
tail :: HasCallStack => [a] -> [a]

Returns every element after the first, and throws an exception for the empty list.

The result shares its cells with the argument, so `tail` is *O(1)*. Use
[[drop]]` 1` for a version that returns `[]` on empty input.

```haskell
>>> tail [1, 2, 3]
[2,3]
>>> tail [1]
[]
>>> tail ([] :: [Int])
*** Exception: Prelude.tail: empty list
>>> drop 1 ([] :: [Int])
[]
```

see: head, init, uncons

@fn init
init :: HasCallStack => [a] -> [a]

Returns every element except the last, and throws an exception for the empty list.

`init` is lazy and produces its output as it walks the list, so it works on
infinite lists.

```haskell
>>> init [1, 2, 3]
[1,2]
>>> take 3 (init [1 ..])
[1,2,3]
>>> init ([] :: [Int])
*** Exception: Prelude.init: empty list
```

see: last, tail

@fn uncons
uncons :: [a] -> Maybe (a, [a])

Splits a list into its head and tail, or returns `Nothing` for the empty list.

This is the total combination of [[head]] and [[tail]].

```haskell
>>> uncons [1, 2, 3]
Just (1,[2,3])
>>> uncons ""
Nothing
```

see: head, tail, data-maybe:listToMaybe

@fn singleton
singleton :: a -> [a]

Returns a list with one element.

`singleton x` is the same as `[x]`. It is useful as a function value, as in
`map singleton`.

```haskell
>>> singleton 'a'
"a"
>>> map singleton [1, 2, 3]
[[1],[2],[3]]
```

@fn !!
(!!) :: HasCallStack => [a] -> Int -> a

Returns the element at a zero-based index, and throws an exception if the index is out of range.

Indexing walks the list from the start, so `xs !! n` is *O(n)*. A negative
index or one past the end throws. If you index into a list repeatedly, use an
array (`Data.Array`), `Data.Sequence`, or `Data.Map` keyed by the position.
`base` 4.18 has no total `!?`, but `listToMaybe (drop n xs)` gives the same
result for non-negative *n*.

```haskell
>>> "hello" !! 1
'e'
>>> [10, 20, 30] !! 3
*** Exception: Prelude.!!: index too large
>>> [10, 20, 30] !! (-1)
*** Exception: Prelude.!!: negative index
```

see: genericIndex, elemIndex

## Transformations

@fn map
map :: (a -> b) -> [a] -> [b]

Applies a function to every element of a list.

`map` is lazy, so it works on infinite lists and does not call the function
on an element until that element of the result is demanded. It is
`fmap` specialised to lists.

```haskell
>>> map (* 2) [1, 2, 3]
[2,4,6]
>>> map fst [(1, 'a'), (2, 'b')]
[1,2]
>>> take 3 (map (^ 2) [1 ..])
[1,4,9]
>>> length (map undefined [1, 2, 3])
3
```

see: filter, data-foldable:concatMap, zipWith

@fn reverse
reverse :: [a] -> [a]

Returns the elements of a list in reverse order.

`reverse` takes *O(n)* time and must reach the end of the list before it can
return the first element, so it does not terminate on an infinite list.

```haskell
>>> reverse [1, 2, 3]
[3,2,1]
>>> reverse "stressed"
"desserts"
>>> reverse ([] :: [Int])
[]
```

@fn intersperse
intersperse :: a -> [a] -> [a]

Puts a separator element between the elements of a list.

```haskell
>>> intersperse ',' "abc"
"a,b,c"
>>> intersperse 0 [1]
[1]
>>> intersperse 0 []
[]
```

see: intercalate

@fn intercalate
intercalate :: [a] -> [[a]] -> [a]

Joins a list of lists, putting a separator list between each pair.

`intercalate sep xss` is `concat (intersperse sep xss)`. It is the usual way
to join strings, like `join` in Python or `Enum.join` in Elixir.

```haskell
>>> intercalate ", " ["a", "b", "c"]
"a, b, c"
>>> intercalate [0] [[1, 2], [3]]
[1,2,0,3]
>>> intercalate ", " []
""
```

see: intersperse, unwords, unlines

@fn transpose
transpose :: [[a]] -> [[a]]

Swaps the rows and columns of a list of lists.

Rows of different lengths are allowed. Missing elements are skipped, so the
later columns of the result are shorter.

```haskell
>>> transpose [[1, 2, 3], [4, 5, 6]]
[[1,4],[2,5],[3,6]]
>>> transpose ["abc", "d", "ef"]
["ade","bf","c"]
>>> transpose ([] :: [[Int]])
[]
```

see: zip

@fn subsequences
subsequences :: [a] -> [[a]]

Returns every subsequence of a list, which is every subset with the elements kept in their original order.

A list of length *n* has 2^*n* subsequences. The result is produced lazily,
in an order that lets it work on an infinite list with `take`.

```haskell
>>> subsequences [1, 2, 3]
[[],[1],[2],[1,2],[3],[1,3],[2,3],[1,2,3]]
>>> length (subsequences [1 .. 10])
1024
>>> take 4 (subsequences [1 ..])
[[],[1],[2],[1,2]]
```

see: permutations, isSubsequenceOf

@fn permutations
permutations :: [a] -> [[a]]

Returns every permutation of a list.

The first permutation is the original list. The order of the rest is not
lexicographic, so sort the result if you need that order. Elements are
treated as distinct by position, so a list with duplicates produces duplicate
permutations.

```haskell
>>> permutations [1, 2, 3]
[[1,2,3],[2,1,3],[3,2,1],[2,3,1],[3,1,2],[1,3,2]]
>>> sort (permutations "abc")
["abc","acb","bac","bca","cab","cba"]
>>> permutations "aa"
["aa","aa"]
```

see: subsequences

## Strict folds

The other folds over lists are `Foldable` methods. See
[[data-foldable:foldr]], [[data-foldable:foldl']] and
[[data-foldable:foldl1]].

@fn foldl1'
foldl1' :: HasCallStack => (a -> a -> a) -> [a] -> a

Folds a non-empty list from the left with a strict accumulator, using the first element as the starting value.

`foldl1'` is the strict counterpart of [[data-foldable:foldl1]], in the same
way that [[data-foldable:foldl']] is for `foldl`. It evaluates the accumulator
to weak head normal form at each step, so it runs in constant stack space. It
throws on the empty list.

```haskell
>>> foldl1' max [3, 1, 4, 1, 5]
5
>>> foldl1' (-) [10, 2, 3]
5
>>> foldl1' (+) ([] :: [Int])
*** Exception: Prelude.foldl1': empty list
```

see: data-foldable:foldl', data-foldable:foldl1

## Scans

@fn scanl
scanl :: (b -> a -> b) -> b -> [a] -> [b]
alias: scanl'

Returns the list of successive accumulator values of a left fold, starting with the initial value.

`scanl f z [x1, x2, ...]` is `[z, f z x1, f (f z x1) x2, ...]`, so the last
element equals `foldl f z xs` and the result is one element longer than the
input. `scanl` is lazy and works on infinite lists. `scanl'` evaluates each
accumulator to weak head normal form before producing the next one, which
avoids a buildup of thunks when you consume a long running total.

```haskell
>>> scanl (+) 0 [1, 2, 3]
[0,1,3,6]
>>> scanl (+) 0 []
[0]
>>> take 5 (scanl (+) 0 [1 ..])
[0,1,3,6,10]
>>> scanl' (flip (:)) [] "abc"
["","a","ba","cba"]
```

see: scanl1, scanr, data-foldable:foldl

@fn scanl1
scanl1 :: (a -> a -> a) -> [a] -> [a]

Returns the running values of a left fold that starts with the first element.

`scanl1` is [[scanl]] with no initial value, and it returns `[]` for the empty
list.

```haskell
>>> scanl1 (+) [1, 2, 3]
[1,3,6]
>>> scanl1 max [3, 1, 4, 1, 5]
[3,3,4,4,5]
>>> scanl1 (+) []
[]
```

see: scanl, scanr1

@fn scanr
scanr :: (a -> b -> b) -> b -> [a] -> [b]

Returns the list of successive results of a right fold, ending with the initial value.

The first element of the result equals `foldr f z xs`, and the last element
is *z*.

```haskell
>>> scanr (+) 0 [1, 2, 3]
[6,5,3,0]
>>> scanr (:) [] "abc"
["abc","bc","c",""]
>>> scanr (+) 0 []
[0]
```

see: scanl, scanr1, data-foldable:foldr

@fn scanr1
scanr1 :: (a -> a -> a) -> [a] -> [a]

Returns the running results of a right fold that starts with the last element.

`scanr1` is [[scanr]] with no initial value, and it returns `[]` for the empty
list.

```haskell
>>> scanr1 (+) [1, 2, 3]
[6,5,3]
>>> scanr1 max [3, 1, 4, 1, 5]
[5,5,5,5,5]
>>> scanr1 (+) []
[]
```

see: scanr, scanl1

## Infinite and generated lists

@fn iterate
iterate :: (a -> a) -> a -> [a]
alias: iterate'

Returns the infinite list of repeated applications of a function to a starting value.

`iterate f x` is `[x, f x, f (f x), ...]`. Each element is built from an
unevaluated previous element, so reading only the 1,000,000th element of
`iterate` builds a long chain of thunks. `iterate'` evaluates each element to
weak head normal form before producing the next one.

```haskell
>>> take 5 (iterate (* 2) 1)
[1,2,4,8,16]
>>> take 3 (iterate ('a' :) "")
["","a","aa"]
>>> iterate' (+ 1) 0 !! 1000000
1000000
```

see: repeat, unfoldr, until

@fn repeat
repeat :: a -> [a]

Returns an infinite list in which every element is the given value.

The list is a single cell that points back to itself, so it uses constant
memory.

```haskell
>>> take 3 (repeat 'x')
"xxx"
>>> zip [1, 2, 3] (repeat True)
[(1,True),(2,True),(3,True)]
```

see: replicate, cycle

@fn replicate
replicate :: Int -> a -> [a]

Returns a list of length *n* in which every element is the given value.

A count of zero or less gives the empty list.

```haskell
>>> replicate 3 'x'
"xxx"
>>> replicate 2 [1, 2]
[[1,2],[1,2]]
>>> replicate (-1) 'x'
""
```

see: repeat, genericReplicate

@fn cycle
cycle :: HasCallStack => [a] -> [a]

Repeats a list forever, and throws an exception if the list is empty.

The result is circular and shares the cells of the original list, so it uses
constant memory beyond the original. An infinite argument is returned
unchanged.

```haskell
>>> take 7 (cycle [1, 2, 3])
[1,2,3,1,2,3,1]
>>> zip "abcde" (cycle [False, True])
[('a',False),('b',True),('c',False),('d',True),('e',False)]
>>> cycle ([] :: [Int])
*** Exception: Prelude.cycle: empty list
```

see: repeat

@fn unfoldr
unfoldr :: (b -> Maybe (a, b)) -> b -> [a]

Builds a list from a seed by repeatedly applying a function until it returns `Nothing`.

The function receives the current seed and returns either `Nothing` to end
the list or `Just (x, seed')` to emit *x* and continue from `seed'`. It is the
dual of `foldr` and corresponds to `Stream.unfold` in Elixir.

```haskell
>>> unfoldr (\n -> if n == 0 then Nothing else Just (n `mod` 10, n `div` 10)) 1234
[4,3,2,1]
>>> unfoldr (\(a, b) -> Just (a, (b, a + b))) (0, 1) !! 10
55
>>> unfoldr (const Nothing) 0 :: [Int]
[]
```

see: iterate, data-list-nonempty:unfoldr

## Sublists

@fn take
take :: Int -> [a] -> [a]

Returns the first *n* elements of a list, or the whole list if it is shorter.

`take` never fails. A count of zero or less gives `[]`. It is the standard way
to get a finite prefix of an infinite list.

```haskell
>>> take 2 [1, 2, 3]
[1,2]
>>> take 5 [1, 2, 3]
[1,2,3]
>>> take (-1) [1, 2, 3]
[]
>>> take 3 [10 ..]
[10,11,12]
```

see: drop, splitAt, takeWhile, genericTake

@fn drop
drop :: Int -> [a] -> [a]

Returns the list without its first *n* elements, or `[]` if it is shorter.

A count of zero or less returns the list unchanged. The result shares its
cells with the argument.

```haskell
>>> drop 2 [1, 2, 3]
[3]
>>> drop 5 [1, 2, 3]
[]
>>> drop (-1) [1, 2, 3]
[1,2,3]
```

see: take, splitAt, dropWhile, genericDrop

@fn splitAt
splitAt :: Int -> [a] -> ([a], [a])

Splits a list into the first *n* elements and the rest.

`splitAt n xs` is `(take n xs, drop n xs)` and has the same behaviour for
counts that are negative or larger than the list.

```haskell
>>> splitAt 2 [1, 2, 3, 4]
([1,2],[3,4])
>>> splitAt 5 [1, 2, 3]
([1,2,3],[])
>>> splitAt (-1) [1, 2, 3]
([],[1,2,3])
```

see: span, genericSplitAt

@fn takeWhile
takeWhile :: (a -> Bool) -> [a] -> [a]

Returns the longest prefix of a list whose elements all satisfy a predicate.

`takeWhile` stops at the first element that fails the test, so it works on
infinite lists. To keep every matching element, use [[filter]].

```haskell
>>> takeWhile (< 3) [1, 2, 3, 1]
[1,2]
>>> takeWhile (< 10) (map (^ 2) [1 ..])
[1,4,9]
>>> takeWhile even [1, 2]
[]
```

see: dropWhile, span, filter

@fn dropWhile
dropWhile :: (a -> Bool) -> [a] -> [a]

Removes the longest prefix of a list whose elements all satisfy a predicate.

```haskell
>>> dropWhile (< 3) [1, 2, 3, 1]
[3,1]
>>> dropWhile (== ' ') "   text"
"text"
>>> dropWhile even [2, 4]
[]
```

see: takeWhile, dropWhileEnd, break

@fn dropWhileEnd
dropWhileEnd :: (a -> Bool) -> [a] -> [a]

Removes the longest suffix of a list whose elements all satisfy a predicate.

`dropWhileEnd` is lazy in the part of the list it keeps, so it works on an
infinite list when an element in the tail fails the test. Combined with
[[dropWhile]] it trims both ends of a string.

```haskell
import Data.Char (isSpace)

>>> dropWhileEnd isSpace "hello  \n"
"hello"
>>> dropWhileEnd isSpace (dropWhile isSpace "  both  ")
"both"
>>> take 3 (dropWhileEnd (> 10) [1 ..])
[1,2,3]
```

see: dropWhile

@fn span
span :: (a -> Bool) -> [a] -> ([a], [a])

Splits a list into the longest prefix that satisfies a predicate and the rest.

`span p xs` is `(takeWhile p xs, dropWhile p xs)`, computed in one pass.

```haskell
>>> span even [2, 4, 5, 6]
([2,4],[5,6])
>>> span (/= ' ') "hello world"
("hello"," world")
>>> span even [1, 2]
([],[1,2])
```

see: break, partition, splitAt

@fn break
break :: (a -> Bool) -> [a] -> ([a], [a])

Splits a list at the first element that satisfies a predicate.

`break p` is `span (not . p)`. The element that satisfies the predicate starts
the second list.

```haskell
>>> break (> 3) [1 .. 6]
([1,2,3],[4,5,6])
>>> break (== ':') "key:value"
("key",":value")
>>> break (== ':') "none"
("none","")
```

see: span, stripPrefix

@fn stripPrefix
stripPrefix :: Eq a => [a] -> [a] -> Maybe [a]

Removes a prefix from a list, returning `Nothing` if the list does not start with it.

The first argument is the prefix.

```haskell
>>> stripPrefix "foo" "foobar"
Just "bar"
>>> stripPrefix "foo" "foo"
Just ""
>>> stripPrefix "x" "foobar"
Nothing
```

see: isPrefixOf, break

@fn group
group :: Eq a => [a] -> [[a]]

Splits a list into runs of adjacent equal elements.

Only neighbouring elements are grouped, so equal elements that are far apart
end up in different groups. Sort the list first to group all equal elements.
Every group is non-empty, and concatenating the groups gives back the input.
For a result type that says the groups are non-empty, use
[[data-list-nonempty:group]].

```haskell
>>> group "aabccca"
["aa","b","ccc","a"]
>>> map (\g -> (head g, length g)) (group (sort "mississippi"))
[('i',4),('m',1),('p',2),('s',4)]
>>> group ([] :: [Int])
[]
```

see: groupBy, sort

@fn inits
inits :: [a] -> [[a]]

Returns every prefix of a list, shortest first.

The result starts with `[]` and ends with the whole list. It is lazy, so it
works on infinite lists. Producing all the prefixes in full takes
*O(n^2)* time.

```haskell
>>> inits [1, 2, 3]
[[],[1],[1,2],[1,2,3]]
>>> inits ""
[""]
>>> take 3 (inits [1 ..])
[[],[1],[1,2]]
```

see: tails, isPrefixOf

@fn tails
tails :: [a] -> [[a]]

Returns every suffix of a list, longest first.

The result starts with the whole list and ends with `[]`. Each suffix shares
its cells with the argument, so `tails` takes *O(n)* time and space.

```haskell
>>> tails [1, 2, 3]
[[1,2,3],[2,3],[3],[]]
>>> tails ""
[""]
>>> [take 2 t | t <- tails "abcd", length t >= 2]
["ab","bc","cd"]
```

see: inits, isSuffixOf

## Predicates

@fn isPrefixOf
isPrefixOf :: Eq a => [a] -> [a] -> Bool

Returns `True` if the first list is a prefix of the second.

It is often written infix, as ``"ab" `isPrefixOf` s``. The second list may be
infinite.

```haskell
>>> "ab" `isPrefixOf` "abc"
True
>>> "" `isPrefixOf` "abc"
True
>>> [1, 2] `isPrefixOf` [1 ..]
True
>>> "abc" `isPrefixOf` "ab"
False
```

see: isSuffixOf, isInfixOf, stripPrefix

@fn isSuffixOf
isSuffixOf :: Eq a => [a] -> [a] -> Bool

Returns `True` if the first list is a suffix of the second.

Both lists must be finite.

```haskell
>>> "lo" `isSuffixOf` "hello"
True
>>> "" `isSuffixOf` "hello"
True
>>> "he" `isSuffixOf` "hello"
False
```

see: isPrefixOf, isInfixOf

@fn isInfixOf
isInfixOf :: Eq a => [a] -> [a] -> Bool

Returns `True` if the first list occurs as a contiguous sublist of the second.

The search tests every position of the second list with [[isPrefixOf]], so it
takes *O(n·m)* time in the worst case. For long texts, `Data.Text` has faster
substring search.

```haskell
>>> "ell" `isInfixOf` "hello"
True
>>> "elo" `isInfixOf` "hello"
False
>>> [] `isInfixOf` [1, 2]
True
```

see: isPrefixOf, isSubsequenceOf

@fn isSubsequenceOf
isSubsequenceOf :: Eq a => [a] -> [a] -> Bool

Returns `True` if the elements of the first list appear in the second list in the same order, not necessarily next to each other.

```haskell
>>> "ace" `isSubsequenceOf` "abcde"
True
>>> "eca" `isSubsequenceOf` "abcde"
False
>>> [1, 3] `isSubsequenceOf` [1 ..]
True
```

see: isInfixOf, subsequences

## Searching

@fn lookup
lookup :: Eq a => a -> [(a, b)] -> Maybe b

Returns the value paired with the first occurrence of a key in an association list.

Lookup is a linear scan, so it suits short lists. For anything larger, use
`Data.Map` ([[data-map:]]).

```haskell
>>> lookup 2 [(1, "one"), (2, "two")]
Just "two"
>>> lookup 3 [(1, "one"), (2, "two")]
Nothing
>>> lookup 'a' [('a', 1), ('a', 2)]
Just 1
```

see: data-foldable:find, elemIndex

@fn filter
filter :: (a -> Bool) -> [a] -> [a]

Returns the elements of a list that satisfy a predicate, in order.

`filter` is lazy and works on infinite lists. To get both the matching and
the non-matching elements, use [[partition]].

```haskell
>>> filter even [1 .. 10]
[2,4,6,8,10]
>>> filter (/= ' ') "a b c"
"abc"
>>> take 3 (filter odd [1 ..])
[1,3,5]
```

see: partition, takeWhile, data-maybe:mapMaybe

@fn partition
partition :: (a -> Bool) -> [a] -> ([a], [a])

Splits a list into the elements that satisfy a predicate and those that do not.

Both lists keep the original order. `partition p xs` equals
`(filter p xs, filter (not . p) xs)` but traverses the list once.

```haskell
>>> partition even [1 .. 10]
([2,4,6,8,10],[1,3,5,7,9])
>>> partition (> 'm') "haskell"
("s","hakell")
```

see: filter, span

@fn elemIndex
elemIndex :: Eq a => a -> [a] -> Maybe Int
alias: elemIndices

Returns the index of the first element equal to the given value. `elemIndices` returns the indices of all of them.

Indices are zero-based. `elemIndices` is lazy, so it works on infinite lists.

```haskell
>>> elemIndex 'a' "banana"
Just 1
>>> elemIndex 'z' "banana"
Nothing
>>> elemIndices 'a' "banana"
[1,3,5]
```

see: findIndex, data-foldable:elem

@fn findIndex
findIndex :: (a -> Bool) -> [a] -> Maybe Int
alias: findIndices

Returns the index of the first element that satisfies a predicate. `findIndices` returns the indices of all of them.

```haskell
>>> findIndex (> 3) [1, 5, 2, 7]
Just 1
>>> findIndex (> 9) [1, 5, 2, 7]
Nothing
>>> findIndices even [1, 2, 3, 4]
[1,3]
```

see: elemIndex, data-foldable:find

## Zipping and unzipping

@fn zip
zip :: [a] -> [b] -> [(a, b)]

Pairs up the elements of two lists.

The result is as long as the shorter list, so zipping with an infinite list
is the usual way to number elements.

```haskell
>>> zip [1, 2, 3] "ab"
[(1,'a'),(2,'b')]
>>> zip [0 ..] "abc"
[(0,'a'),(1,'b'),(2,'c')]
>>> zip [] "abc"
[]
```

see: zipWith, unzip, zip3

@fn zip3
zip3 :: [a] -> [b] -> [c] -> [(a, b, c)]
zip4 :: [a] -> [b] -> [c] -> [d] -> [(a, b, c, d)]
alias: zip4, zip5, zip6, zip7

Combines three lists into a list of triples. `zip4` to `zip7` do the same for four to seven lists.

Like [[zip]], the result is as long as the shortest list.

```haskell
>>> zip3 [1, 2] "ab" [True, False]
[(1,'a',True),(2,'b',False)]
>>> zip4 [1] "a" [True] [()]
[(1,'a',True,())]
```

see: zip, zipWith3, unzip3

@fn zipWith
zipWith :: (a -> b -> c) -> [a] -> [b] -> [c]

Combines two lists element by element with a function.

`zipWith f xs ys` is `map (uncurry f) (zip xs ys)`, and stops at the end of
the shorter list.

```haskell
>>> zipWith (+) [1, 2, 3] [10, 20, 30]
[11,22,33]
>>> zipWith replicate [1, 2, 3] "abc"
["a","bb","ccc"]
>>> zipWith (-) (tail [1, 4, 9, 16]) [1, 4, 9, 16]
[3,5,7]
```

see: zip, zipWith3, map

@fn zipWith3
zipWith3 :: (a -> b -> c -> d) -> [a] -> [b] -> [c] -> [d]
zipWith4 :: (a -> b -> c -> d -> e) -> [a] -> [b] -> [c] -> [d] -> [e]
alias: zipWith4, zipWith5, zipWith6, zipWith7

Combines three lists element by element with a function. `zipWith4` to `zipWith7` take four to seven lists.

The result is as long as the shortest list.

```haskell
>>> zipWith3 (\a b c -> a + b + c) [1, 2] [10, 20] [100, 200, 300]
[111,222]
>>> zipWith4 (\a b c d -> [a, b, c, d]) "ab" "cd" "ef" "gh"
["aceg","bdfh"]
```

see: zipWith, zip3

@fn unzip
unzip :: [(a, b)] -> ([a], [b])

Splits a list of pairs into a list of first components and a list of second components.

`unzip` is lazy, so each result list can be consumed independently.

```haskell
>>> unzip [(1, 'a'), (2, 'b')]
([1,2],"ab")
>>> unzip ([] :: [(Int, Char)])
([],"")
>>> take 3 (fst (unzip (zip [1 ..] (repeat 'x'))))
[1,2,3]
```

see: zip, unzip3

@fn unzip3
unzip3 :: [(a, b, c)] -> ([a], [b], [c])
unzip4 :: [(a, b, c, d)] -> ([a], [b], [c], [d])
alias: unzip4, unzip5, unzip6, unzip7

Splits a list of triples into three lists. `unzip4` to `unzip7` do the same for tuples of four to seven elements.

```haskell
>>> unzip3 [(1, 'a', True), (2, 'b', False)]
([1,2],"ab",[True,False])
>>> unzip4 [(1, 'a', True, "x")]
([1],"a",[True],["x"])
```

see: unzip, zip3

## Strings

@fn lines
lines :: String -> [String]

Splits a string into lines at newline characters.

The newline characters are removed. A trailing newline does not produce an
empty final line, but an empty line in the middle does. Only `'\n'` is a line
break, so on Windows-style text each line keeps its `'\r'`.

```haskell
>>> lines "one\ntwo\n"
["one","two"]
>>> lines "a\n\nb"
["a","","b"]
>>> lines ""
[]
>>> lines "a\r\nb"
["a\r","b"]
```

see: unlines, words

@fn unlines
unlines :: [String] -> String

Joins lines into a string, appending a newline after each one.

Every line gets a newline, including the last one, so `unlines` is not
`intercalate "\n"`. It is the inverse of [[lines]] for text that ends with a
newline.

```haskell
>>> unlines ["one", "two"]
"one\ntwo\n"
>>> unlines []
""
>>> intercalate "\n" ["one", "two"]
"one\ntwo"
```

see: lines, unwords

@fn words
words :: String -> [String]

Splits a string into words separated by white space.

Any run of characters for which `isSpace` is true separates words, and
leading and trailing white space is ignored, so the result never contains
empty strings. To split on another character, use [[break]] or [[span]] in a
loop, or the `split` package.

```haskell
>>> words "  hello   world\n"
["hello","world"]
>>> words "a\tb\nc"
["a","b","c"]
>>> words "   "
[]
```

see: unwords, lines

@fn unwords
unwords :: [String] -> String

Joins words into a string with a single space between them.

```haskell
>>> unwords ["hello", "world"]
"hello world"
>>> unwords (words "  extra   spaces  ")
"extra spaces"
>>> unwords []
""
```

see: words, intercalate

## Set operations

These functions treat lists as sets or multisets with only an `Eq`
constraint, so they compare elements pairwise and most take *O(n·m)* or
*O(n^2)* time. For large inputs, sort first or use `Data.Set`
([[data-set:]]).

@fn nub
nub :: Eq a => [a] -> [a]

Removes duplicate elements, keeping the first occurrence of each.

`nub` takes *O(n^2)* time, because each element is compared with every
element kept so far. It is lazy and works on infinite lists. For an `Ord`
type, `map head (group (sort xs))` or `Data.Set.toList (Data.Set.fromList xs)`
take *O(n log n)* but do not preserve the original order, and
`nubOrd` from `Data.Containers.ListUtils` in `containers` keeps the order.

```haskell
>>> nub [3, 1, 3, 2, 1]
[3,1,2]
>>> nub "mississippi"
"misp"
>>> take 3 (nub (cycle [1, 2, 3]))
[1,2,3]
```

see: nubBy, group

@fn delete
delete :: Eq a => a -> [a] -> [a]

Removes the first occurrence of a value from a list.

The list is returned unchanged if the value does not occur.

```haskell
>>> delete 2 [1, 2, 3, 2]
[1,3,2]
>>> delete 'z' "abc"
"abc"
```

see: \\, filter, deleteBy

@fn \\
(\\) :: Eq a => [a] -> [a] -> [a]

Removes from the first list the first occurrence of each element of the second list.

`xs \\ ys` deletes elements one at a time, as `foldl (flip delete) xs ys`
does, so it is a multiset difference. Duplicates in *xs* survive unless *ys*
contains as many copies.

```haskell
>>> [1, 2, 3, 4] \\ [2, 4]
[1,3]
>>> [1, 2, 3, 2] \\ [2]
[1,3,2]
>>> "hello" \\ "lol"
"he"
```

see: delete, union, intersect, deleteFirstsBy

@fn union
union :: Eq a => [a] -> [a] -> [a]

Returns the first list followed by the elements of the second list that do not occur in it.

Duplicates in the first list are kept, and duplicates are removed from the
part taken from the second list. If the first list has no duplicates, the
result has none.

```haskell
>>> union [1, 2, 3] [3, 4, 5]
[1,2,3,4,5]
>>> union [1, 1, 2] [2, 3, 3]
[1,1,2,3]
```

see: intersect, \\, unionBy

@fn intersect
intersect :: Eq a => [a] -> [a] -> [a]

Returns the elements of the first list that also occur in the second list.

The order and duplicates of the first list are kept.

```haskell
>>> intersect [1, 2, 3, 4] [2, 4, 6]
[2,4]
>>> intersect [1, 1, 2, 3] [1, 3]
[1,1,3]
>>> intersect [1, 2] []
[]
```

see: union, \\, intersectBy

## Ordered lists

@fn sort
sort :: Ord a => [a] -> [a]

Sorts a list in ascending order.

The sort is a stable merge sort and takes *O(n log n)* time. It is lazy
enough that `head (sort xs)` takes *O(n)* time. To sort in descending order,
use `sortOn Down` or `sortBy (comparing Down)` with `Down` from `Data.Ord`.

```haskell
import Data.Ord (Down (..))

>>> sort [3, 1, 2]
[1,2,3]
>>> sort "banana"
"aaabnn"
>>> sortOn Down [3, 1, 2]
[3,2,1]
>>> sort [(2, 'b'), (1, 'z'), (2, 'a')]
[(1,'z'),(2,'a'),(2,'b')]
```

see: sortOn, sortBy, insert

@fn sortOn
sortOn :: Ord b => (a -> b) -> [a] -> [a]

Sorts a list by comparing the results of a key function applied to each element.

`sortOn f` computes `f x` once per element and caches it, so it is the better
choice when the key is expensive. `sortBy (comparing f)` gives the same order
but recomputes the key at every comparison. The sort is stable.

```haskell
>>> sortOn negate [3, 1, 2]
[3,2,1]
>>> sortOn snd [(1, 'b'), (2, 'a'), (3, 'b')]
[(2,'a'),(1,'b'),(3,'b')]
>>> sortOn length ["ccc", "a", "bb"]
["a","bb","ccc"]
```

see: sort, sortBy

@fn insert
insert :: Ord a => a -> [a] -> [a]

Inserts an element into a sorted list before the first element that is greater than it.

If the list is sorted, the result is sorted. Insertion takes *O(n)* time.

```haskell
>>> insert 3 [1, 2, 4, 5]
[1,2,3,4,5]
>>> insert 0 []
[0]
>>> insert 3 [5, 1, 2]
[3,5,1,2]
```

see: sort, insertBy

## Functions with a custom comparison

Each of these generalises the function with the same name without `By`. An
equality function should be an equivalence relation and a comparison should
be a total order. `Data.Function.on` ([[data-function:on]]) and
`Data.Ord.comparing` ([[data-ord:comparing]]) build them from a key
function.

@fn sortBy
sortBy :: (a -> a -> Ordering) -> [a] -> [a]

Sorts a list with a comparison function.

The sort is stable, so elements that compare equal keep their original order,
and it takes *O(n log n)* time. Comparisons can be combined with the
`Semigroup` instance of `Ordering`, which sorts by the first key and breaks
ties with the second.

```haskell
import Data.Ord (comparing)

>>> sortBy (comparing snd) [(1, 'b'), (2, 'a'), (3, 'b'), (4, 'a')]
[(2,'a'),(4,'a'),(1,'b'),(3,'b')]
>>> sortBy (flip compare) [3, 1, 2]
[3,2,1]
>>> sortBy (comparing length <> compare) ["bb", "a", "ab", "c"]
["a","c","ab","bb"]
```

see: sort, sortOn, insertBy

@fn insertBy
insertBy :: (a -> a -> Ordering) -> a -> [a] -> [a]

Inserts an element into a list sorted by a comparison function, before the first element greater than it.

```haskell
import Data.Ord (comparing)

>>> insertBy (comparing snd) (9, 'b') [(1, 'a'), (2, 'c')]
[(1,'a'),(9,'b'),(2,'c')]
>>> insertBy (flip compare) 3 [5, 4, 2, 1]
[5,4,3,2,1]
```

see: insert, sortBy

@fn groupBy
groupBy :: (a -> a -> Bool) -> [a] -> [[a]]

Splits a list into runs of adjacent elements that are related by a predicate.

Each element is compared with the first element of the current group rather
than with its neighbour. With an equivalence relation the difference does not
matter, but a predicate such as `(<=)` gives results that can be surprising.

```haskell
import Data.Function (on)

>>> groupBy ((==) `on` fst) [(1, 'a'), (1, 'b'), (2, 'c')]
[[(1,'a'),(1,'b')],[(2,'c')]]
>>> groupBy (\a b -> even a == even b) [2, 4, 1, 3, 6]
[[2,4],[1,3],[6]]
>>> groupBy (<=) [1, 2, 2, 3, 1, 2, 0, 4, 5, 2]
[[1,2,2,3,1,2],[0,4,5,2]]
```

see: group, data-list-nonempty:groupWith

@fn nubBy
nubBy :: (a -> a -> Bool) -> [a] -> [a]

Removes elements that are equal, under a given predicate, to an earlier element.

```haskell
import Data.Function (on)

>>> nubBy (\a b -> a `mod` 3 == b `mod` 3) [1 .. 10]
[1,2,3]
>>> nubBy ((==) `on` fst) [(1, 'a'), (2, 'b'), (1, 'c')]
[(1,'a'),(2,'b')]
```

see: nub

@fn deleteBy
deleteBy :: (a -> a -> Bool) -> a -> [a] -> [a]

Removes the first element that is equal, under a given predicate, to a value.

The predicate is called as `eq x y`, where *x* is the value and *y* is an
element of the list.

```haskell
>>> deleteBy (\a b -> a == b * 10) 20 [1, 2, 3]
[1,3]
>>> deleteBy (<) 2 [1, 2, 3]
[1,2]
```

see: delete, deleteFirstsBy

@fn deleteFirstsBy
deleteFirstsBy :: (a -> a -> Bool) -> [a] -> [a] -> [a]

Removes from the first list the first match of each element of the second list, using a given equality.

`deleteFirstsBy (==)` is [[\\]].

```haskell
import Data.Char (toLower)
import Data.Function (on)

>>> deleteFirstsBy (==) [1, 2, 3, 2] [2]
[1,3,2]
>>> deleteFirstsBy ((==) `on` toLower) "Hello" "hl"
"elo"
```

see: \\, deleteBy

@fn unionBy
unionBy :: (a -> a -> Bool) -> [a] -> [a] -> [a]

Returns the union of two lists using a given equality.

The result is the first list followed by the elements of the second list that
match no element of the first, with duplicates among those removed.

```haskell
import Data.Char (toLower)
import Data.Function (on)

>>> unionBy ((==) `on` toLower) "abc" "BCD"
"abcD"
>>> unionBy (\a b -> a `mod` 3 == b `mod` 3) [1, 2] [3, 4, 5, 6]
[1,2,3]
```

see: union

@fn intersectBy
intersectBy :: (a -> a -> Bool) -> [a] -> [a] -> [a]

Returns the elements of the first list that match some element of the second, using a given equality.

The predicate is called with an element of the first list as its first
argument.

```haskell
import Data.Char (toLower)
import Data.Function (on)

>>> intersectBy ((==) `on` toLower) "Hello" "LO"
"llo"
>>> intersectBy (\a b -> a == b * 10) [10, 20, 30] [1, 3]
[10,30]
```

see: intersect

## Generic numeric versions

The Prelude functions [[take]], [[drop]], [[splitAt]], [[!!]], [[replicate]]
and `length` use `Int`. The functions below accept or return any integral or
numeric type, which saves a `fromIntegral` when the count is an `Integer` or
the length is needed as a `Double`. They are slower than the `Int` versions.

@fn genericLength
genericLength :: Num i => [a] -> i

Returns the length of a list as any numeric type.

The common use is computing an average without a conversion.

```haskell
average :: [Double] -> Double
average xs = sum xs / genericLength xs

>>> genericLength [1, 2, 3] :: Integer
3
>>> average [1, 2, 3, 4]
2.5
```

see: data-foldable:length

@fn genericTake
genericTake :: Integral i => i -> [a] -> [a]

Returns the first *n* elements of a list, with the count given as any integral type.

```haskell
>>> genericTake (2 :: Integer) [1, 2, 3]
[1,2]
>>> genericTake (-1 :: Integer) [1, 2, 3]
[]
```

see: take

@fn genericDrop
genericDrop :: Integral i => i -> [a] -> [a]

Removes the first *n* elements of a list, with the count given as any integral type.

```haskell
>>> genericDrop (2 :: Integer) "abc"
"c"
>>> genericDrop (5 :: Integer) "abc"
""
```

see: drop

@fn genericSplitAt
genericSplitAt :: Integral i => i -> [a] -> ([a], [a])

Splits a list after the first *n* elements, with the count given as any integral type.

```haskell
>>> genericSplitAt (1 :: Integer) "abc"
("a","bc")
>>> genericSplitAt (9 :: Integer) "abc"
("abc","")
```

see: splitAt

@fn genericIndex
genericIndex :: Integral i => [a] -> i -> a

Returns the element at a zero-based index given as any integral type, and throws an exception if the index is out of range.

```haskell
>>> genericIndex "abc" (1 :: Integer)
'b'
>>> genericIndex "abc" (5 :: Integer)
*** Exception: List.genericIndex: index too large.
>>> genericIndex "abc" (-1 :: Integer)
*** Exception: List.genericIndex: negative argument.
```

see: !!

@fn genericReplicate
genericReplicate :: Integral i => i -> a -> [a]

Returns a list of *n* copies of a value, with the count given as any integral type.

```haskell
>>> genericReplicate (3 :: Integer) 'x'
"xxx"
>>> genericReplicate (0 :: Integer) 'x'
""
```

see: replicate
