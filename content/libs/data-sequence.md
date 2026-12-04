---
title: Data.Sequence
summary: Finite sequences with fast access at both ends, fast concatenation and logarithmic indexing.
group: Containers
order: 5
module: Data.Sequence
package: containers
imports: import Data.Sequence (Seq (..), ViewL (..), ViewR (..), (<|), (|>), (><)); import qualified Data.Sequence as Seq
links: data-list, data-foldable
---

`Data.Sequence` provides `Seq a`, a finite sequence of values. The module
belongs to the `containers` package, which ships with GHC.

A `Seq` is a finger tree annotated with sizes. Compared with a list, it
trades a constant factor for much better asymptotics:

| operation | list | `Seq` |
|---|---|---|
| add or remove at the front | *O(1)* | *O(1)* amortized |
| add or remove at the back | *O(n)* | *O(1)* amortized |
| concatenate | *O(n)* | *O(log(min(n, m)))* |
| index, update, split at *i* | *O(i)* | *O(log(min(i, n - i)))* |
| length | *O(n)* | *O(1)* |

Use a `Seq` for queues and deques, for buffers that grow at both ends, and
for sequences you index or update by position. For a sequence you only walk
from front to back, a list is faster.

The module clashes with the Prelude and `Data.List`, so it is imported
qualified, conventionally as `Seq`. The type, the pattern synonyms and the
operators are usually imported unqualified:

```haskell no-test
import Data.Sequence (Seq (..), (<|), (|>), (><))
import qualified Data.Sequence as Seq
```

```haskell
>>> s = Seq.fromList [1, 2, 3]
>>> (0 <| s) |> 4
fromList [0,1,2,3,4]
>>> Seq.index s 1
2
>>> Seq.update 1 20 s
fromList [1,20,3]
```

## Strictness and finiteness

A `Seq` is strict in its structure, so building one evaluates the whole
spine and the length is always known. The elements are lazy. A `Seq` cannot
be infinite, and [[fromList]] on an infinite list never returns, so functions
that would produce infinite lists elsewhere ([[iterateN]], [[replicate]],
[[cycleTaking]]) take a length here.

```haskell
>>> Seq.length (Seq.fromList [undefined, undefined])
2
>>> Seq.lookup 1 (Seq.fromList [undefined, 'b'])
Just 'b'
```

`Seq` is `Foldable` and `Traversable`, so `sum`, `toList`, `foldr`, `mapM`
and the other functions on [[data-foldable:]] work on it. `Data.Foldable.toList`
is how you convert a `Seq` back to a list.

## Types and patterns

@type Seq
newtype Seq a

Represents a finite sequence of values of type `a`.

The constructor is hidden. Build sequences with [[empty]], [[singleton]],
[[fromList]], `<|` and `|>`, and take them apart with the [[Empty]],
`:<|` and `:|>` patterns. `Seq` has instances of `Eq`, `Ord`, `Show`,
`Read`, `Functor`, `Applicative`, `Monad`, `Alternative`, `MonadPlus`,
`MonadZip`, `MonadFix`, `Foldable`, `Traversable`, `Semigroup`, `Monoid`,
`NFData` and `IsList`. `<>` is concatenation, and `Ord` compares
lexicographically, like lists.

```haskell
>>> Seq.fromList "ab" <> Seq.fromList "cd"
fromList "abcd"
>>> sum (Seq.fromList [1, 2, 3])
6
>>> Seq.fromList [1, 2] < Seq.fromList [1, 3]
True
>>> (,) <$> Seq.fromList [1, 2] <*> Seq.fromList "ab"
fromList [(1,'a'),(1,'b'),(2,'a'),(2,'b')]
```

see: data-list:

@ctor Empty
pattern Empty :: Seq a

Matches or constructs the empty sequence.

`Empty`, `:<|` and `:|>` are bidirectional pattern synonyms, so you can
use them both in patterns and as expressions. They are bundled with the type,
so `import Data.Sequence (Seq (..))` brings them into scope, and you do not
need the `PatternSynonyms` extension to use them. A function that matches
`Empty` and `:<|` covers every case, and GHC knows this.

```haskell
total :: Seq Int -> Int
total Empty = 0
total (x :<| rest) = x + total rest

>>> total (Seq.fromList [1, 2, 3])
6
>>> Empty :: Seq Int
fromList []
```

see: :<|, :|>, null

@ctor :<|
pattern (:<|) :: a -> Seq a -> Seq a

Matches a non-empty sequence as its first element and the rest, or builds one by adding an element at the front.

Matching takes *O(1)* amortized time, the same as [[viewl]]. As an
expression `x :<| xs` is the same as `x <| xs`. The operator is `infixr 5`.

```haskell
>>> case Seq.fromList "abc" of { x :<| rest -> (x, rest); Empty -> ('-', Empty) }
('a',fromList "bc")
>>> 'z' :<| Seq.fromList "ab"
fromList "zab"
```

see: :|>, Empty, <|, viewl

@ctor :|>
pattern (:|>) :: Seq a -> a -> Seq a

Matches a non-empty sequence as everything but its last element and the last element, or builds one by adding at the back.

Matching takes *O(1)* amortized time, which a list cannot offer. As an
expression `xs :|> x` is the same as `xs |> x`. The operator is `infixl 5`.

```haskell
lastTwo :: Seq a -> Maybe (a, a)
lastTwo (_ :|> x :|> y) = Just (x, y)
lastTwo _ = Nothing

>>> lastTwo (Seq.fromList [1, 2, 3])
Just (2,3)
>>> lastTwo (Seq.fromList [1])
Nothing
>>> Seq.fromList "ab" :|> 'c'
fromList "abc"
```

see: :<|, Empty, |>, viewr

@type ViewL
data ViewL a = EmptyL | a :< (Seq a)
alias: EmptyL, :<

Represents the view of a sequence from the left, as either empty or its first element and the rest.

This type predates the `:<|` pattern synonym, which is usually more
convenient. `ViewL` is still useful when you want a value you can pass around
or `fmap` over. It is a `Functor`, `Foldable` and `Traversable`.

```haskell
>>> Seq.viewl (Seq.fromList "abc")
'a' :< fromList "bc"
>>> Seq.viewl (Seq.empty :: Seq Int)
EmptyL
>>> fmap succ (Seq.viewl (Seq.fromList "ab"))
'b' :< fromList "c"
```

see: viewl, ViewR, :<|

@type ViewR
data ViewR a = EmptyR | (Seq a) :> a
alias: EmptyR, :>

Represents the view of a sequence from the right, as either empty or everything but the last element and the last element.

This type predates the `:|>` pattern synonym.

```haskell
>>> Seq.viewr (Seq.fromList "abc")
fromList "ab" :> 'c'
>>> Seq.viewr (Seq.empty :: Seq Int)
EmptyR
```

see: viewr, ViewL, :|>

## Construction

@fn empty
empty :: Seq a

Returns the empty sequence.

This is the same value as the [[Empty]] pattern and `mempty`.

```haskell
>>> Seq.empty :: Seq Int
fromList []
>>> Seq.length Seq.empty
0
```

see: Empty, singleton

@fn singleton
singleton :: a -> Seq a

Returns a sequence with one element.

```haskell
>>> Seq.singleton 'x'
fromList "x"
```

see: empty, replicate

@fn <|
(<|) :: a -> Seq a -> Seq a

Adds an element to the front of a sequence.

This takes *O(1)* amortized time and is `infixr 5`, so `x <| y <| s` adds
*y* first.

```haskell
>>> 1 <| Seq.fromList [2, 3]
fromList [1,2,3]
>>> 1 <| 2 <| Seq.empty
fromList [1,2]
```

see: |>, :<|, ><

@fn |>
(|>) :: Seq a -> a -> Seq a

Adds an element to the back of a sequence.

This takes *O(1)* amortized time and is `infixl 5`, so `s |> x |> y` adds *y*
last. Appending in a loop with `|>` is the usual way to build a `Seq`
incrementally, and unlike `xs ++ [x]` on lists it does not get slower as the
sequence grows.

Because `<|` is `infixr` and `|>` is `infixl`, an expression that uses both
needs parentheses.

```haskell
>>> Seq.fromList [1, 2] |> 3
fromList [1,2,3]
>>> foldl (|>) Seq.empty "abc"
fromList "abc"
>>> 0 <| Seq.fromList [1] |> 2
error: cannot mix ‘<|’ [infixr 5] and ‘|>’ [infixl 5]
>>> (0 <| Seq.fromList [1]) |> 2
fromList [0,1,2]
```

see: <|, :|>, ><

@fn ><
(><) :: Seq a -> Seq a -> Seq a

Concatenates two sequences.

This takes *O(log(min(n, m)))* time, which is much faster than `++` on lists
for long left arguments. It is the same as `<>`, and is `infixr 5`.

```haskell
>>> Seq.fromList [1, 2] >< Seq.fromList [3, 4]
fromList [1,2,3,4]
>>> Seq.empty >< Seq.fromList "a"
fromList "a"
```

see: <|, |>

@fn fromList
fromList :: [a] -> Seq a

Builds a sequence from a finite list, in the same order.

This takes *O(n)* time. The list must be finite, because a `Seq` is strict in
its length. To convert back, use `toList` from `Data.Foldable`.

```haskell
>>> Seq.fromList "hello"
fromList "hello"
>>> import Data.Foldable (toList)
>>> toList (Seq.fromList [1, 2, 3])
[1,2,3]
```

see: fromFunction, unfoldr

@fn fromFunction
fromFunction :: Int -> (Int -> a) -> Seq a

Builds a sequence of the given length whose element at index *i* is the function applied to *i*.

The elements are computed lazily. This takes *O(n)* time and throws an
exception for a negative length.

```haskell
>>> Seq.fromFunction 4 (* 10)
fromList [0,10,20,30]
>>> Seq.length (Seq.fromFunction 3 (const undefined))
3
>>> Seq.length (Seq.fromFunction (-1) id)
*** Exception: Data.Sequence.fromFunction called with negative len
```

see: iterateN, fromArray

@fn fromArray
fromArray :: Ix i => Array i a -> Seq a

Builds a sequence from the elements of an array, in index order.

This takes *O(n)* time. The indices of the array are discarded, so the
sequence always starts at index 0.

```haskell
import Data.Array (listArray)

>>> Seq.fromArray (listArray (1, 3) "xyz")
fromList "xyz"
```

see: fromFunction, data-array:

@fn replicate
replicate :: Int -> a -> Seq a

Returns a sequence of the given length with every element equal to the value.

This takes *O(log n)* time, because the copies share structure. A negative
length throws an exception, unlike `Data.List.replicate`, which returns the
empty list.

```haskell
>>> Seq.replicate 3 'x'
fromList "xxx"
>>> Seq.replicate 0 'x'
fromList ""
>>> Seq.length (Seq.replicate (-1) 'x')
*** Exception: replicate takes a nonnegative integer argument
```

see: replicateA, cycleTaking

@fn replicateA
replicateA :: Applicative f => Int -> f a -> f (Seq a)
alias: replicateM

Runs an applicative action the given number of times and collects the results in a sequence.

`replicateM` is the same function under an older name. A negative count
throws an exception.

```haskell
>>> Seq.replicateA 2 (Just 'x')
Just (fromList "xx")
>>> Seq.replicateA 2 "ab"
[fromList "aa",fromList "ab",fromList "ba",fromList "bb"]
>>> Seq.replicateM 3 (Right 1 :: Either String Int)
Right (fromList [1,1,1])
```

see: replicate

@fn cycleTaking
cycleTaking :: Int -> Seq a -> Seq a

Repeats a sequence end to end and keeps the first *k* elements.

This is the `Seq` version of `take k (cycle xs)`. It throws an exception if
*k* is positive and the sequence is empty.

```haskell
>>> Seq.cycleTaking 7 (Seq.fromList "abc")
fromList "abcabca"
>>> Seq.cycleTaking 0 (Seq.empty :: Seq Int)
fromList []
>>> Seq.length (Seq.cycleTaking 3 (Seq.empty :: Seq Int))
*** Exception: cycleTaking cannot take a positive number of elements from an empty cycle.
```

see: replicate

@fn iterateN
iterateN :: Int -> (a -> a) -> a -> Seq a

Returns a sequence of the given length made by applying a function repeatedly to a starting value.

The first element is the starting value. This is the `Seq` version of
`take n (iterate f x)`.

```haskell
>>> Seq.iterateN 5 (* 2) 1
fromList [1,2,4,8,16]
>>> Seq.iterateN 0 (* 2) 1
fromList []
```

see: unfoldr, fromFunction

@fn unfoldr
unfoldr :: (b -> Maybe (a, b)) -> b -> Seq a
alias: unfoldl

Builds a sequence from a seed, adding elements at the back until the function returns `Nothing`.

`unfoldl` adds each element at the front instead, and its function returns
the new seed first. The unfolding must terminate.

```haskell
>>> Seq.unfoldr (\n -> if n > 3 then Nothing else Just (n, n + 1)) 1
fromList [1,2,3]
>>> Seq.unfoldl (\n -> if n > 3 then Nothing else Just (n + 1, n)) 1
fromList [3,2,1]
```

see: iterateN, data-list:unfoldr

## Query

@fn null
null :: Seq a -> Bool

Returns `True` if the sequence is empty.

This takes *O(1)* time.

```haskell
>>> Seq.null Seq.empty
True
>>> Seq.null (Seq.singleton 1)
False
```

see: length, Empty

@fn length
length :: Seq a -> Int

Returns the number of elements.

This takes *O(1)* time, because every node stores the size of its subtree.

```haskell
>>> Seq.length (Seq.fromList "abc")
3
>>> Seq.length (Seq.replicate 1000000 ())
1000000
```

see: null

## Indexing

All functions in this group take *O(log(min(i, n - i)))* time, so access
near either end is fast. Indices start at 0.

@fn lookup
lookup :: Int -> Seq a -> Maybe a

Returns the element at an index, or `Nothing` if the index is out of range.

```haskell
>>> Seq.lookup 1 (Seq.fromList "abc")
Just 'b'
>>> Seq.lookup 3 (Seq.fromList "abc")
Nothing
>>> Seq.lookup (-1) (Seq.fromList "abc")
Nothing
```

see: !?, index

@fn !?
(!?) :: Seq a -> Int -> Maybe a

Returns the element at an index, or `Nothing` if the index is out of range, taking the sequence first.

This is [[lookup]] with the arguments flipped.

```haskell
>>> Seq.fromList "abc" Seq.!? 0
Just 'a'
>>> Seq.fromList "abc" Seq.!? 5
Nothing
```

see: lookup, index

@fn index
index :: Seq a -> Int -> a

Returns the element at an index, and throws an exception if the index is out of range.

This function is partial. Use [[lookup]] when the index may be invalid.

```haskell
>>> Seq.index (Seq.fromList "abc") 2
'c'
>>> Seq.index (Seq.fromList "abc") 3
*** Exception: index out of bounds in call to: Data.Sequence.index 3
```

see: lookup, !?

@fn update
update :: Int -> a -> Seq a -> Seq a

Replaces the element at an index, and returns the sequence unchanged if the index is out of range.

```haskell
>>> Seq.update 1 'x' (Seq.fromList "abc")
fromList "axc"
>>> Seq.update 9 'x' (Seq.fromList "abc")
fromList "abc"
```

see: adjust, insertAt

@fn adjust
adjust :: (a -> a) -> Int -> Seq a -> Seq a
alias: adjust'

Applies a function to the element at an index, and returns the sequence unchanged if the index is out of range.

`adjust` stores the application as an unevaluated thunk, so repeated
adjustments of the same element build a chain of thunks. `adjust'` evaluates
the new element to weak head normal form before storing it, and is the
better choice for counters and accumulators.

```haskell
>>> Seq.adjust (* 10) 1 (Seq.fromList [1, 2, 3])
fromList [1,20,3]
>>> Seq.adjust (* 10) 5 (Seq.fromList [1, 2, 3])
fromList [1,2,3]
>>> Seq.length (Seq.adjust (const undefined) 0 (Seq.fromList [1, 2]))
2
>>> Seq.length (Seq.adjust' (const undefined) 0 (Seq.fromList [1, 2]))
*** Exception: Prelude.undefined
```

see: update, mapWithIndex

@fn insertAt
insertAt :: Int -> a -> Seq a -> Seq a

Inserts an element before the given index, shifting later elements up.

An index of `length s` appends. An index below zero inserts at the front and
an index beyond the end inserts at the back.

```haskell
>>> Seq.insertAt 1 'x' (Seq.fromList "abc")
fromList "axbc"
>>> Seq.insertAt 3 'x' (Seq.fromList "abc")
fromList "abcx"
>>> Seq.insertAt (-5) 'x' (Seq.fromList "abc")
fromList "xabc"
```

see: deleteAt, update

@fn deleteAt
deleteAt :: Int -> Seq a -> Seq a

Removes the element at an index, and returns the sequence unchanged if the index is out of range.

```haskell
>>> Seq.deleteAt 1 (Seq.fromList "abc")
fromList "ac"
>>> Seq.deleteAt 7 (Seq.fromList "abc")
fromList "abc"
```

see: insertAt

@fn take
take :: Int -> Seq a -> Seq a

Returns the first *n* elements, or the whole sequence if it is shorter.

A non-positive count returns the empty sequence.

```haskell
>>> Seq.take 2 (Seq.fromList "abcde")
fromList "ab"
>>> Seq.take 10 (Seq.fromList "ab")
fromList "ab"
>>> Seq.take (-1) (Seq.fromList "ab")
fromList ""
```

see: drop, splitAt, takeWhileL

@fn drop
drop :: Int -> Seq a -> Seq a

Removes the first *n* elements and returns the rest.

```haskell
>>> Seq.drop 2 (Seq.fromList "abcde")
fromList "cde"
>>> Seq.drop 10 (Seq.fromList "ab")
fromList ""
```

see: take, splitAt, dropWhileL

@fn splitAt
splitAt :: Int -> Seq a -> (Seq a, Seq a)

Splits a sequence into the first *n* elements and the rest.

`splitAt n s` is `(take n s, drop n s)` computed in one pass.

```haskell
>>> Seq.splitAt 2 (Seq.fromList "abcde")
(fromList "ab",fromList "cde")
>>> Seq.splitAt 0 (Seq.fromList "ab")
(fromList "",fromList "ab")
```

see: take, drop, chunksOf

## Deconstruction

@fn viewl
viewl :: Seq a -> ViewL a

Returns the first element and the rest of the sequence as a [[ViewL]].

This takes *O(1)* time. In new code the `:<|` pattern is usually simpler.

```haskell
>>> Seq.viewl (Seq.fromList [1, 2, 3])
1 :< fromList [2,3]
>>> Seq.viewl (Seq.empty :: Seq Int)
EmptyL
```

see: viewr, :<|

@fn viewr
viewr :: Seq a -> ViewR a

Returns the last element and the rest of the sequence as a [[ViewR]].

This takes *O(1)* time. In new code the `:|>` pattern is usually simpler.

```haskell
>>> Seq.viewr (Seq.fromList [1, 2, 3])
fromList [1,2] :> 3
>>> Seq.viewr (Seq.empty :: Seq Int)
EmptyR
```

see: viewl, :|>

@fn chunksOf
chunksOf :: Int -> Seq a -> Seq (Seq a)

Splits a sequence into pieces of the given size, the last of which may be shorter.

A size of zero or less throws an exception unless the sequence is empty.

```haskell
>>> Seq.chunksOf 2 (Seq.fromList "abcde")
fromList [fromList "ab",fromList "cd",fromList "e"]
>>> Seq.chunksOf 3 (Seq.empty :: Seq Int)
fromList []
>>> Seq.length (Seq.chunksOf 0 (Seq.fromList "ab"))
*** Exception: chunksOf: A non-empty sequence can only be broken up into positively-sized chunks.
```

see: splitAt

@fn tails
tails :: Seq a -> Seq (Seq a)
alias: inits

Returns all suffixes of a sequence, longest first. `inits` returns all prefixes, shortest first.

Both results include the empty sequence and the original sequence. The
suffixes share structure with the original, so the result takes *O(n)* space
overall.

```haskell
>>> Seq.tails (Seq.fromList [1, 2])
fromList [fromList [1,2],fromList [2],fromList []]
>>> Seq.inits (Seq.fromList [1, 2])
fromList [fromList [],fromList [1],fromList [1,2]]
```

see: data-list:tails

@fn takeWhileL
takeWhileL :: (a -> Bool) -> Seq a -> Seq a
alias: takeWhileR

Returns the longest prefix of elements that satisfy the predicate. `takeWhileR` returns the longest suffix.

`takeWhileR p s` keeps the elements in their original order, so it is
`reverse (takeWhileL p (reverse s))`. Both take time proportional to the
length of the result.

```haskell
>>> Seq.takeWhileL (< 3) (Seq.fromList [1, 2, 3, 1])
fromList [1,2]
>>> Seq.takeWhileR (< 3) (Seq.fromList [1, 2, 3, 1])
fromList [1]
>>> Seq.takeWhileL even (Seq.fromList [1, 2])
fromList []
```

see: dropWhileL, spanl, take

@fn dropWhileL
dropWhileL :: (a -> Bool) -> Seq a -> Seq a
alias: dropWhileR

Removes the longest prefix of elements that satisfy the predicate. `dropWhileR` removes the longest suffix.

```haskell
>>> Seq.dropWhileL (< 3) (Seq.fromList [1, 2, 3, 1])
fromList [3,1]
>>> Seq.dropWhileR (< 3) (Seq.fromList [1, 2, 3, 1])
fromList [1,2,3]
```

see: takeWhileL, spanl, drop

@fn spanl
spanl :: (a -> Bool) -> Seq a -> (Seq a, Seq a)
alias: spanr

Splits a sequence into the longest prefix that satisfies the predicate and the rest. `spanr` splits off the longest suffix instead.

`spanr` returns the suffix first and the remaining prefix second.

```haskell
>>> Seq.spanl even (Seq.fromList [2, 4, 5, 6])
(fromList [2,4],fromList [5,6])
>>> Seq.spanr even (Seq.fromList [2, 4, 5, 6])
(fromList [6],fromList [2,4,5])
```

see: breakl, takeWhileL, partition

@fn breakl
breakl :: (a -> Bool) -> Seq a -> (Seq a, Seq a)
alias: breakr

Splits a sequence at the first element that satisfies the predicate. `breakr` splits at the last such element, from the right.

`breakl p` is `spanl (not . p)`, and `breakr p` is `spanr (not . p)`, which
returns the suffix after the last match first.

```haskell
>>> Seq.breakl (== 'c') (Seq.fromList "abcde")
(fromList "ab",fromList "cde")
>>> Seq.breakr (== 'c') (Seq.fromList "abcde")
(fromList "de",fromList "abc")
>>> Seq.breakl (== 'z') (Seq.fromList "ab")
(fromList "ab",fromList "")
```

see: spanl

@fn partition
partition :: (a -> Bool) -> Seq a -> (Seq a, Seq a)

Splits a sequence into the elements that satisfy the predicate and those that do not, keeping their order.

This takes *O(n)* time.

```haskell
>>> Seq.partition even (Seq.fromList [1 .. 6])
(fromList [2,4,6],fromList [1,3,5])
```

see: filter, spanl

@fn filter
filter :: (a -> Bool) -> Seq a -> Seq a

Keeps the elements that satisfy the predicate, in order.

This takes *O(n)* time.

```haskell
>>> Seq.filter odd (Seq.fromList [1 .. 6])
fromList [1,3,5]
```

see: partition, data-list:filter

## Searching

The `L` functions search from the front and the `R` functions search from
the back. Indices are always counted from the front.

@fn elemIndexL
elemIndexL :: Eq a => a -> Seq a -> Maybe Int
alias: elemIndexR

Returns the index of the first element equal to the value, or `Nothing`. `elemIndexR` returns the index of the last one.

```haskell
>>> Seq.elemIndexL 'a' (Seq.fromList "banana")
Just 1
>>> Seq.elemIndexR 'a' (Seq.fromList "banana")
Just 5
>>> Seq.elemIndexL 'z' (Seq.fromList "banana")
Nothing
```

see: elemIndicesL, findIndexL

@fn elemIndicesL
elemIndicesL :: Eq a => a -> Seq a -> [Int]
alias: elemIndicesR

Returns the indices of all elements equal to the value, in ascending order. `elemIndicesR` returns them in descending order.

The result is a list, produced lazily.

```haskell
>>> Seq.elemIndicesL 'a' (Seq.fromList "banana")
[1,3,5]
>>> Seq.elemIndicesR 'a' (Seq.fromList "banana")
[5,3,1]
```

see: elemIndexL, findIndicesL

@fn findIndexL
findIndexL :: (a -> Bool) -> Seq a -> Maybe Int
alias: findIndexR

Returns the index of the first element that satisfies the predicate, or `Nothing`. `findIndexR` returns the index of the last one.

```haskell
>>> Seq.findIndexL (> 2) (Seq.fromList [1, 3, 5])
Just 1
>>> Seq.findIndexR (> 2) (Seq.fromList [1, 3, 5])
Just 2
>>> Seq.findIndexL (> 9) (Seq.fromList [1, 3, 5])
Nothing
```

see: findIndicesL, elemIndexL

@fn findIndicesL
findIndicesL :: (a -> Bool) -> Seq a -> [Int]
alias: findIndicesR

Returns the indices of all elements that satisfy the predicate, in ascending order. `findIndicesR` returns them in descending order.

```haskell
>>> Seq.findIndicesL even (Seq.fromList [2, 3, 4])
[0,2]
>>> Seq.findIndicesR even (Seq.fromList [2, 3, 4])
[2,0]
```

see: findIndexL, elemIndicesL

## Transformations

@fn reverse
reverse :: Seq a -> Seq a

Reverses a sequence.

This takes *O(n)* time.

```haskell
>>> Seq.reverse (Seq.fromList [1, 2, 3])
fromList [3,2,1]
```

see: data-list:reverse

@fn intersperse
intersperse :: a -> Seq a -> Seq a

Puts a separator between every two adjacent elements.

```haskell
>>> Seq.intersperse ',' (Seq.fromList "abc")
fromList "a,b,c"
>>> Seq.intersperse ',' (Seq.fromList "a")
fromList "a"
```

see: data-list:intersperse

@fn mapWithIndex
mapWithIndex :: (Int -> a -> b) -> Seq a -> Seq b

Applies a function to every element and its index.

The results are computed lazily, so `mapWithIndex` followed by [[index]]
only evaluates the element you ask for.

```haskell
>>> Seq.mapWithIndex (\i x -> replicate i x) (Seq.fromList "abc")
fromList ["","b","cc"]
```

see: traverseWithIndex, foldrWithIndex

@fn traverseWithIndex
traverseWithIndex :: Applicative f => (Int -> a -> f b) -> Seq a -> f (Seq b)

Runs an action for each element and its index, from front to back, and collects the results.

```haskell
>>> Seq.traverseWithIndex (\i x -> if x > 0 then Just (i * x) else Nothing) (Seq.fromList [5, 6])
Just (fromList [0,6])
>>> Seq.traverseWithIndex (\i x -> print i >> pure x) (Seq.fromList "ab")
0
1
fromList "ab"
```

see: mapWithIndex

@fn foldlWithIndex
foldlWithIndex :: (b -> Int -> a -> b) -> b -> Seq a -> b
alias: foldrWithIndex

Folds a sequence from the left, passing each element's index to the function. `foldrWithIndex` folds from the right.

The two functions take their arguments in different orders. `foldrWithIndex`
has the type `(Int -> a -> b -> b) -> b -> Seq a -> b`.

```haskell
>>> Seq.foldlWithIndex (\acc i x -> acc + i * x) 0 (Seq.fromList [10, 20, 30])
80
>>> Seq.foldrWithIndex (\i x acc -> (i, x) : acc) [] (Seq.fromList "ab")
[(0,'a'),(1,'b')]
```

see: foldMapWithIndex, mapWithIndex

@fn foldMapWithIndex
foldMapWithIndex :: Monoid m => (Int -> a -> m) -> Seq a -> m

Maps each element and its index to a monoid and combines the results from front to back.

```haskell
>>> Seq.foldMapWithIndex (\i x -> [(i, x)]) (Seq.fromList "ab")
[(0,'a'),(1,'b')]
```

see: foldlWithIndex

## Scans

@fn scanl
scanl :: (a -> b -> a) -> a -> Seq b -> Seq a
alias: scanl1

Returns the sequence of successive accumulator values from a left fold, starting with the initial value.

The result is one element longer than the input. `scanl1` uses the first
element as the initial value and throws an exception for an empty sequence.

```haskell
>>> Seq.scanl (+) 0 (Seq.fromList [1, 2, 3])
fromList [0,1,3,6]
>>> Seq.scanl1 (+) (Seq.fromList [1, 2, 3])
fromList [1,3,6]
>>> Seq.length (Seq.scanl1 (+) (Seq.empty :: Seq Int))
*** Exception: scanl1 takes a nonempty sequence as an argument
```

see: scanr, data-list:scanl

@fn scanr
scanr :: (a -> b -> b) -> b -> Seq a -> Seq b
alias: scanr1

Returns the sequence of successive accumulator values from a right fold, ending with the initial value.

`scanr1` uses the last element as the initial value and throws an exception
for an empty sequence.

```haskell
>>> Seq.scanr (+) 0 (Seq.fromList [1, 2, 3])
fromList [6,5,3,0]
>>> Seq.scanr1 (+) (Seq.fromList [1, 2, 3])
fromList [6,5,3]
```

see: scanl, data-list:scanr

## Sorting

@fn sort
sort :: Ord a => Seq a -> Seq a
alias: sortBy

Sorts a sequence in ascending order. `sortBy` sorts with a comparison function.

This sort is stable, so equal elements keep their original order, and takes
*O(n log n)* time. If you do not need stability, [[unstableSort]] is faster.

```haskell
>>> Seq.sort (Seq.fromList [3, 1, 2])
fromList [1,2,3]
>>> import Data.Ord (comparing)
>>> Seq.sortBy (comparing fst) (Seq.fromList [(2, 'a'), (1, 'b'), (2, 'c')])
fromList [(1,'b'),(2,'a'),(2,'c')]
```

see: sortOn, unstableSort

@fn sortOn
sortOn :: Ord b => (a -> b) -> Seq a -> Seq a

Sorts a sequence by comparing the results of a key function, calling the function once per element.

This sort is stable. Use it when the key is expensive to compute.

```haskell
>>> Seq.sortOn negate (Seq.fromList [3, 1, 2])
fromList [3,2,1]
>>> Seq.sortOn length (Seq.fromList ["ccc", "a", "bb", "d"])
fromList ["a","d","bb","ccc"]
```

see: sort, unstableSortOn

@fn unstableSort
unstableSort :: Ord a => Seq a -> Seq a
alias: unstableSortBy

Sorts a sequence in ascending order without preserving the order of equal elements. `unstableSortBy` takes a comparison function.

This uses a pairing heap and is usually faster than [[sort]].

```haskell
>>> Seq.unstableSort (Seq.fromList [3, 1, 2, 1])
fromList [1,1,2,3]
>>> Seq.unstableSortBy (flip compare) (Seq.fromList [3, 1, 2])
fromList [3,2,1]
```

see: sort, unstableSortOn

@fn unstableSortOn
unstableSortOn :: Ord b => (a -> b) -> Seq a -> Seq a

Sorts a sequence by a key function without preserving the order of equal elements.

The key function is called once per element.

```haskell
>>> Seq.unstableSortOn negate (Seq.fromList [3, 1, 2])
fromList [3,2,1]
```

see: sortOn, unstableSort

## Zipping

The zip functions stop at the end of the shortest sequence and take time
proportional to its length.

@fn zip
zip :: Seq a -> Seq b -> Seq (a, b)
alias: zip3, zip4

Pairs up the elements of two sequences by position. `zip3` and `zip4` combine three and four sequences into tuples.

```haskell
>>> Seq.zip (Seq.fromList [1, 2, 3]) (Seq.fromList "ab")
fromList [(1,'a'),(2,'b')]
>>> Seq.zip3 (Seq.fromList [1, 2]) (Seq.fromList "ab") (Seq.fromList [True, False])
fromList [(1,'a',True),(2,'b',False)]
>>> Seq.zip4 (Seq.fromList [1]) (Seq.fromList "a") (Seq.fromList [True]) (Seq.fromList "x")
fromList [(1,'a',True,'x')]
```

see: zipWith, unzip

@fn zipWith
zipWith :: (a -> b -> c) -> Seq a -> Seq b -> Seq c
alias: zipWith3, zipWith4

Combines two sequences element by element with a function. `zipWith3` and `zipWith4` combine three and four sequences.

```haskell
>>> Seq.zipWith (+) (Seq.fromList [1, 2, 3]) (Seq.fromList [10, 20])
fromList [11,22]
>>> Seq.zipWith3 (\a b c -> a + b + c) (Seq.fromList [1]) (Seq.fromList [2]) (Seq.fromList [3])
fromList [6]
>>> Seq.zipWith4 (\a b c d -> [a, b, c, d]) (Seq.fromList "a") (Seq.fromList "b") (Seq.fromList "c") (Seq.fromList "d")
fromList ["abcd"]
```

see: zip

@fn unzip
unzip :: Seq (a, b) -> (Seq a, Seq b)

Splits a sequence of pairs into a sequence of first components and a sequence of second components.

```haskell
>>> Seq.unzip (Seq.fromList [(1, 'a'), (2, 'b')])
(fromList [1,2],fromList "ab")
```

see: unzipWith, zip

@fn unzipWith
unzipWith :: (a -> (b, c)) -> Seq a -> (Seq b, Seq c)

Applies a function that returns a pair to every element and splits the results into two sequences.

`unzipWith f` is `unzip . fmap f` done in one pass.

```haskell
>>> Seq.unzipWith (\x -> (x, x * x)) (Seq.fromList [1, 2, 3])
(fromList [1,2,3],fromList [1,4,9])
```

see: unzip
