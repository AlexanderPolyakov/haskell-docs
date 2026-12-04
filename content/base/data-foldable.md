---
title: Data.Foldable
summary: The Foldable class of containers that can be reduced to a summary value, and the folds built on it.
group: Data
order: 10
module: Data.Foldable
imports: import Data.Foldable; import qualified Data.Map.Strict as Map; import qualified Data.Set as Set
links: data-list, data-traversable
---

`Foldable` is the class of containers whose elements can be visited in
order and combined into a single result. Lists are the main instance, but
`Maybe`, `Either e`, pairs, `NonEmpty`, `Map k`, `Set`, `Seq`, `Array i` and
most other containers are instances too. Functions such as `sum`, `length`,
`elem`, `mapM_` and `concatMap` are defined here once, for every `Foldable`,
instead of separately for each container type.

```haskell
>>> sum [1, 2, 3]
6
>>> sum (Just 5)
5
>>> length (Map.fromList [(1, "one"), (2, "two")])
2
>>> elem 3 (Set.fromList [1, 2, 3])
True
```

The Prelude exports the class with most of its methods, and also `and`, `or`,
`any`, `all`, `concat`, `concatMap`, `notElem`, `mapM_` and `sequence_`.
`Data.List` re-exports the same names, specialised in its documentation to
lists. The rest of this module, including [[foldl']], [[toList]], [[for_]]
and [[traverse_]], is imported unqualified:

```haskell no-test
import Data.Foldable (foldl', for_, toList, traverse_)
```

Signatures on this page show the real `Foldable t` types. When you read
them, substitute `[]` for `t` to get the list version, so the type of `foldr` on
lists is `(a -> b -> b) -> b -> [a] -> b`.

## Instances

Each instance decides which values count as the elements of the container
and in what order they are visited. Some of the answers are not what other
languages lead you to expect.

| type | elements visited |
|---|---|
| `[a]` | every element, from the head |
| `Maybe a` | the value in `Just`, or nothing for `Nothing` |
| `Either e a` | the value in `Right`, or nothing for `Left` |
| `(e, a)` | the second component only |
| `Map k a` | the values, in ascending order of their keys |
| `Set a` | the elements, in ascending order |
| `Array i a` | the elements, in index order |

The instance for pairs is the one that surprises people. A pair is a
container holding one element of type `a` and a label of type `e`, so its
length is always 1 and its sum is its second component:

```haskell
>>> length (1, 2)
1
>>> sum (10, 5)
5
>>> maximum (3, 1)
1
>>> toList (Map.fromList [(2, 'b'), (1, 'a')])
"ab"
>>> length (Left 3 :: Either Int Int)
0
```

Nothing in the type system stops you from passing a pair or a `Maybe` where
you meant a list, so `length (x, y)` compiles and returns 1. If you want to
fold over the keys of a map, use `Map.keys` or `Map.foldrWithKey`.

## The class

@class Foldable
class Foldable t

Types of containers whose elements can be combined in order with a monoid or a right fold.

The minimal complete definition is [[foldMap]] or [[foldr]]. Every other
method has a default, and the defaults for `length`, `elem`, `sum` and the
rest are written in terms of those two. Container types override many of them
for speed. For example, `length` on a `Map` or `Set` is *O(1)* because the
size is stored, and `elem` on a `Set` is still *O(n)* because `elem` only
has an `Eq` constraint and cannot use the ordering. Use `Set.member` for a
*O(log n)* lookup.

The only laws for `Foldable` require its methods to agree with each other,
so that `length` equals the number of elements `foldr`
visits, and `toList` lists them in the same order. If the type is also a
`Functor`, `foldMap f` must equal `fold . fmap f`.

Instances can be derived with the `DeriveFoldable` extension, which GHC2021
turns on. The derived instance visits the fields of type `a` from left to
right.

```haskell
data Pair a = Pair a a
  deriving (Show, Foldable)

>>> sum (Pair 3 4)
7
>>> toList (Pair 'x' 'y')
"xy"
```

see: data-traversable:Traversable, data-functor:Functor

## Monoidal folds

@method foldMap
foldMap :: (Foldable t, Monoid m) => (a -> m) -> t a -> m
alias: foldMap'

Maps every element to a monoid and combines the results with `<>`.

`foldMap f` is the same as `mconcat . map f` on a list, and returns
`mempty` for an empty container. The monoid determines what is computed, so
the `Sum`, `Product`, `Any`, `All`, `First` and `Last` wrappers from
[[data-monoid:]] turn `foldMap` into a sum, product, or search.

`foldMap` associates to the right and is lazy, which suits monoids like lists
that can produce output before they see all of the input. `foldMap'` is a
strict left-associative variant that forces the accumulated value at each
step, which suits numeric monoids such as `Sum` and avoids building a chain
of thunks.

```haskell
import Data.Monoid (Sum (..), Any (..))

>>> foldMap show [1, 2, 3]
"123"
>>> getSum (foldMap Sum [1 .. 100])
5050
>>> getAny (foldMap (Any . even) [1, 3, 5])
False
>>> foldMap (\x -> [x, x]) (Just 1)
[1,1]
>>> getSum (foldMap' Sum [1 .. 100000])
5000050000
```

see: fold, data-monoid:Sum

@method fold
fold :: (Foldable t, Monoid m) => t m -> m

Combines the elements of a container whose elements are already a monoid.

`fold` is `foldMap id`. On a list of lists it is `concat`, and on a list of
strings it joins them without a separator.

```haskell
>>> fold ["ab", "cd", "ef"]
"abcdef"
>>> fold (Just [1, 2])
[1,2]
>>> fold ([] :: [String])
""
>>> fold (Map.fromList [(2, "b"), (1, "a")])
"ab"
```

see: foldMap, data-list:intercalate, data-monoid:mconcat

## Right and left folds

@method foldr
foldr :: Foldable t => (a -> b -> b) -> b -> t a -> b

Combines the elements from the right, with the function taking an element and the accumulated result.

`foldr f z [x1, x2, x3]` is `f x1 (f x2 (f x3 z))`. The fold starts at the
right, but evaluation starts at the left, because `f x1` is applied first and
the rest of the fold is passed to it as an unevaluated thunk. If *f* does not
always look at its second argument, the fold stops early, and `foldr` works
on infinite lists.

That makes `foldr` the right choice for producing lazy structures, such as
lists, and for searches that may stop early. For a strict result such as a
number on a long list, [[foldl']] runs in constant space, while `foldr` with
a strict operator like `+` uses stack space proportional to the length of the
list.

```haskell
>>> foldr (:) [] (Set.fromList "hello")
"ehlo"
>>> foldr (\x acc -> x : take 2 acc) [] [1 ..]
[1,2,3]
>>> foldr (\x acc -> x > 10 || acc) False [1 ..]
True
>>> foldr (-) 0 [10, 3, 2]
9
```

The last example computes `10 - (3 - (2 - 0))`.

see: foldl', foldr', foldMap, data-list:scanr

@method foldr'
foldr' :: Foldable t => (a -> b -> b) -> b -> t a -> b

Combines the elements from the right like `foldr`, forcing the accumulator at each step.

On a list, `foldr'` has to reach the end before it can apply the function,
so it gives no improvement there. It is useful for containers that can be
traversed from the right efficiently, such as `Seq` and `Set`.

```haskell
>>> foldr' (+) 0 [1, 2, 3]
6
>>> foldr' (:) [] (Just 'a')
"a"
```

see: foldr, foldl'

@method foldl
foldl :: Foldable t => (b -> a -> b) -> b -> t a -> b

Combines the elements from the left, with the function taking the accumulated result and an element.

`foldl f z [x1, x2, x3]` is `f (f (f z x1) x2) x3`. `foldl` does not evaluate
the accumulator as it goes, so on a long list it builds a chain of thunks
that is evaluated only at the end, which can use a lot of memory or overflow
the stack. It must also reach the end of the list before it returns, so it
never terminates on an infinite list.

For almost every left fold, [[foldl']] is the better choice. `foldl` is
useful only when the function is lazy in the accumulator, which is rare.

```haskell
>>> foldl (-) 10 [3, 2]
5
>>> foldl (flip (:)) [] [1, 2, 3]
[3,2,1]
```

The first example computes `(10 - 3) - 2`.

see: foldl', foldr, data-list:scanl

@method foldl'
foldl' :: Foldable t => (b -> a -> b) -> b -> t a -> b

Combines the elements from the left, forcing the accumulator to weak head normal form at each step.

This is the strict left fold, and the usual choice for computing a number, a
`Map` or another strict summary of a list. It runs in constant stack space.
The accumulator is forced only to its outermost constructor, so a tuple
accumulator `(a, b)` is still lazy in its components. Use a strict data type
or bang patterns for those.

The Prelude in GHC 9.6 does not export `foldl'`, so it has to be imported
from `Data.Foldable` or `Data.List`.

```haskell
>>> foldl' (+) 0 [1 .. 1000000]
500000500000
>>> foldl' (\m w -> Map.insertWith (+) w 1 m) Map.empty (words "a b a")
fromList [("a",2),("b",1)]
>>> foldl' (\acc c -> acc * 10 + fromEnum c - 48) 0 "1234"
1234
```

see: foldl, foldr, foldMap

@method foldr1
foldr1 :: Foldable t => (a -> a -> a) -> t a -> a
alias: foldl1

Combines the elements with a right fold that uses the last element as the starting value. `foldl1` is the left fold.

Both functions are partial and throw an exception on an empty container.
For a non-empty list type that makes this impossible, use `NonEmpty` and
the functions of [[data-list-nonempty:]] or `sconcat`.

```haskell
>>> foldr1 (-) [10, 3, 2]
9
>>> foldl1 (-) [10, 3, 2]
5
>>> foldl1 max [3, 7, 2]
7
>>> foldr1 (+) ([] :: [Int])
*** Exception: Prelude.foldr1: empty list
```

see: foldr, foldl, maximum

## Querying

@method toList
toList :: Foldable t => t a -> [a]

Returns the elements of a container as a list, in the order the fold visits them.

On `Map` this returns the values in key order, without the keys. Use
`Map.toList` to get the key-value pairs. The list is produced lazily.

```haskell
>>> toList (Just 'a')
"a"
>>> toList (Set.fromList [3, 1, 2])
[1,2,3]
>>> toList (Map.fromList [(2, 'b'), (1, 'a')])
"ab"
>>> toList (1, 2)
[2]
```

see: Map.toList, Set.toList

@method null
null :: Foldable t => t a -> Bool

Returns `True` if the container has no elements.

`null` is *O(1)* on lists and the standard containers, and it is the right
way to test for emptiness. `length xs == 0` walks the whole list.

```haskell
>>> null []
True
>>> null [1 ..]
False
>>> null Nothing
True
>>> null (Left 1)
True
```

see: length

@method length
length :: Foldable t => t a -> Int

Returns the number of elements in a container.

On lists, `length` is *O(n)*, forces the whole spine and never terminates on
an infinite list. It does not evaluate the elements. `Map`, `Set` and `Seq`
store their size, so it is *O(1)* for them.

The `Foldable` instances of `Maybe`, `Either` and pairs make `length` return
0 or 1 for those types, which is rarely what a caller meant. In particular,
`length (1, 2)` is 1, because a pair has one element, its second component.

```haskell
>>> length [1, 2, 3]
3
>>> length [undefined, undefined]
2
>>> length (Just 'a')
1
>>> length (1, 2)
1
```

see: null, data-list:genericLength

@method elem
elem :: (Foldable t, Eq a) => a -> t a -> Bool

Returns `True` if the container has an element equal to the given value.

The value comes first, so `elem x xs` reads as "x is an element of xs", and
`x `elem` xs` in backticks reads the same way. The search stops at the
first match, so `elem` returns `True` on an infinite list that contains the
value, but it never returns `False` on one. It takes *O(n)* time on every
container, including `Set`.

```haskell
>>> elem 3 [1, 2, 3]
True
>>> 'z' `elem` "hello"
False
>>> elem 3 [1 ..]
True
```

see: notElem, find, data-list:lookup

@fn notElem
notElem :: (Foldable t, Eq a) => a -> t a -> Bool

Returns `True` if no element of the container equals the given value.

`notElem x` is `not . elem x`.

```haskell
>>> 3 `notElem` [1, 2]
True
>>> notElem 'l' "hello"
False
```

see: elem

@fn find
find :: Foldable t => (a -> Bool) -> t a -> Maybe a

Returns the first element that satisfies the predicate, or `Nothing` if there is none.

The search stops at the first match, so it works on infinite lists that
contain a match.

```haskell
>>> find even [1, 3, 4, 5]
Just 4
>>> find (> 10) [1, 2]
Nothing
>>> find (> 100) [1 ..]
Just 101
```

see: elem, data-list:filter, data-list:lookup

## Numbers and bounds

@method sum
sum :: (Foldable t, Num a) => t a -> a
alias: product

Returns the sum of the elements. `product` returns their product.

Both functions are strict and accumulate from the left, so they run in
constant space on a long list. An empty container gives 0 for `sum` and 1
for `product`.

```haskell
>>> sum [1 .. 100]
5050
>>> product [1 .. 5]
120
>>> sum []
0
>>> product (Just 7)
7
>>> sum (Map.fromList [('a', 3), ('b', 4)])
7
```

see: foldl', foldMap

@method maximum
maximum :: (Foldable t, Ord a) => t a -> a
alias: minimum

Returns the largest element of a non-empty container. `minimum` returns the smallest.

Both functions are partial and throw an exception on an empty container.
The message names `Prelude.maximum` for lists and `maximum` with "empty
structure" for other containers. To get a `Maybe` instead, check with
[[null]] first, or fold into the `Max` and `Min` semigroups from
[[data-semigroup:]].

```haskell
>>> maximum [3, 1, 4, 1, 5]
5
>>> minimum "hello"
'e'
>>> maximum (Just 3)
3
>>> maximum ([] :: [Int])
*** Exception: Prelude.maximum: empty list
>>> maximum (Nothing :: Maybe Int)
*** Exception: maximum: empty structure
```

see: maximumBy, data-ord:max

@fn maximumBy
maximumBy :: Foldable t => (a -> a -> Ordering) -> t a -> a
alias: minimumBy

Returns the largest element according to a comparison function. `minimumBy` returns the smallest.

Both functions are partial on empty containers. If several elements are
largest, `maximumBy` returns the last of them, and if several are smallest,
`minimumBy` returns the first. The usual comparison function is
`comparing key` from [[data-ord:]].

```haskell
import Data.Ord (comparing)

>>> maximumBy (comparing length) ["a", "abc", "ab"]
"abc"
>>> maximumBy (comparing snd) [(1, 'a'), (2, 'b'), (3, 'b')]
(3,'b')
>>> minimumBy (comparing snd) [(1, 'a'), (2, 'a'), (3, 'b')]
(1,'a')
>>> maximumBy compare ([] :: [Int])
*** Exception: maximumBy: empty structure
```

see: maximum, data-ord:comparing

## Booleans

@fn and
and :: Foldable t => t Bool -> Bool
alias: or

Returns `True` if every element is `True`. `or` returns `True` if any element is `True`.

`and` stops at the first `False` and `or` at the first `True`. An empty
container gives `True` for `and` and `False` for `or`.

```haskell
>>> and [True, True]
True
>>> and [True, False, undefined]
False
>>> or []
False
>>> or (map (> 100) [1 ..])
True
```

see: all, any

@fn all
all :: Foldable t => (a -> Bool) -> t a -> Bool
alias: any

Returns `True` if the predicate holds for every element. `any` returns `True` if it holds for at least one.

Both stop as soon as the answer is known. `all` on an empty container is
`True` and `any` is `False`.

```haskell
>>> all even [2, 4, 6]
True
>>> any even [1, 3, 5]
False
>>> all even []
True
>>> any (> 10) [1 ..]
True
```

see: and, or, find

## Lists of results

@fn concat
concat :: Foldable t => t [a] -> [a]

Joins a container of lists into one list.

`concat` is lazy and works on infinite lists of lists.

```haskell
>>> concat [[1, 2], [], [3]]
[1,2,3]
>>> concat ["ab", "cd"]
"abcd"
>>> concat (Just [1, 2])
[1,2]
>>> take 5 (concat (repeat "ab"))
"ababa"
```

see: concatMap, fold, data-list:++

@fn concatMap
concatMap :: Foldable t => (a -> [b]) -> t a -> [b]

Applies a function that returns a list to each element and concatenates the results.

On lists, `concatMap` is the same as `>>=` with its arguments flipped.

```haskell
>>> concatMap show [1, 2, 3]
"123"
>>> concatMap (\x -> [x, x * 10]) [1, 2]
[1,10,2,20]
>>> concatMap (replicate 2) "ab"
"aabb"
```

see: concat, foldMap, data-maybe:mapMaybe

## Effects

@fn traverse_
traverse_ :: (Foldable t, Applicative f) => (a -> f b) -> t a -> f ()
alias: for_

Runs an action for each element, from left to right, and discards the results. `for_` takes its arguments in the opposite order.

`for_` reads like a `for` loop in other languages, with the container first
and the loop body last. Both work with any `Applicative`, so in `Maybe` or
`Either` the iteration stops at the first failure. To keep the results, use
`traverse` or `for` from [[data-traversable:]].

```haskell
>>> traverse_ print [1, 2]
1
2
>>> for_ (Map.fromList [(1, "a"), (2, "b")]) putStrLn
a
b
>>> traverse_ (\x -> if x > 0 then Right () else Left x) [1, -2, 3, -4]
Left (-2)
```

see: mapM_, data-traversable:traverse

@fn mapM_
mapM_ :: (Foldable t, Monad m) => (a -> m b) -> t a -> m ()
alias: forM_

Runs a monadic action for each element, from left to right, and discards the results. `forM_` takes its arguments in the opposite order.

These are the `Monad` versions of [[traverse_]] and [[for_]], and they
behave the same. They exist because they predate `Applicative`. `mapM_` is
exported by the Prelude, and `forM_` is also exported by `Control.Monad`.

```haskell
>>> mapM_ print (Just 3)
3
>>> forM_ [1, 2] $ \i -> putStrLn (replicate i '*')
*
**
>>> mapM_ print []
```

see: traverse_, data-traversable:mapM, data-traversable:forM

@fn sequenceA_
sequenceA_ :: (Foldable t, Applicative f) => t (f a) -> f ()
alias: sequence_

Runs each action in the container, from left to right, and discards the results. `sequence_` requires a `Monad`.

```haskell
>>> sequenceA_ [print 1, print 2]
1
2
>>> sequence_ [Just 1, Nothing]
Nothing
>>> sequence_ [Just 1, Just 2]
Just ()
```

see: traverse_, data-traversable:sequenceA

@fn foldlM
foldlM :: (Foldable t, Monad m) => (b -> a -> m b) -> b -> t a -> m b
alias: foldrM

Folds from the left with a function that returns a monadic result. `foldrM` folds from the right.

Each step runs in the monad, so in `Maybe` or `Either` the fold stops at
the first failure, and in `IO` the step can perform effects. `foldM` in
[[control-monad:]] is the same as `foldlM`.

```haskell
>>> foldlM (\acc x -> if x > 0 then Just (acc + x) else Nothing) 0 [1, 2, 3]
Just 6
>>> foldlM (\acc x -> if x > 0 then Just (acc + x) else Nothing) 0 [1, -2, 3]
Nothing
>>> foldlM (\acc x -> [acc + x, acc * x]) 1 [2, 3]
[6,9,5,6]
>>> foldrM (\x acc -> [x + acc, x * acc]) 1 [2, 3]
[6,8,5,6]
```

see: foldl', control-monad:foldM

@fn asum
asum :: (Foldable t, Alternative f) => t (f a) -> f a

Combines the elements with `<|>`, which for `Maybe` returns the first `Just`.

`asum` is `foldr (<|>) empty`. For `Maybe` it picks the first success out of
several alternatives, for lists it concatenates them, and for parsers it
tries each parser in turn.

```haskell
>>> asum [Nothing, Just 1, Just 2]
Just 1
>>> asum [Nothing, Nothing :: Maybe Int]
Nothing
>>> asum [[1], [2, 3]]
[1,2,3]
```

see: msum, control-applicative:<|>

@fn msum
msum :: (Foldable t, MonadPlus m) => t (m a) -> m a

Combines the elements with `mplus`, which is the same as [[asum]] for every standard type.

`msum` predates `Applicative` and requires `MonadPlus`. New code usually
uses [[asum]].

```haskell
>>> msum [Nothing, Just 1, Just 2]
Just 1
>>> msum [[1], [2, 3]]
[1,2,3]
```

see: asum, control-monad:mplus
