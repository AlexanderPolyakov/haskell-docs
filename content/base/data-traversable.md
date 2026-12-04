---
title: Data.Traversable
summary: The Traversable class for mapping an effectful function over a container, plus mapAccumL and its relatives.
group: Data
order: 11
module: Data.Traversable
imports: import Data.Traversable; import Text.Read (readMaybe); import qualified Data.Map.Strict as Map
links: data-foldable, control-monad
---

`Traversable` is the class of containers that can be rebuilt with the same
shape after running an action on each element. [[traverse]] is `fmap` for
functions that return an effect, such as `Maybe`, `Either e`, `IO` or a
parser. It runs the effects from left to right and collects the results in a
container of the same shape, inside the effect.

```haskell
>>> traverse readMaybe ["1", "2", "3"] :: Maybe [Int]
Just [1,2,3]
>>> traverse readMaybe ["1", "x", "3"] :: Maybe [Int]
Nothing
>>> traverse (\x -> print x >> pure (x * 2)) [1, 2]
1
2
[2,4]
```

The first two examples validate a whole list and fail if any element fails,
which is the common use in application code. With `IO`, `traverse` is the
loop that produces a list of results. If you do not need the results, use
`traverse_` or `for_` from [[data-foldable:]], which avoid building the
result container.

The Prelude exports the class and its four methods. Import [[for]],
[[mapAccumL]] and the rest of this module explicitly:

```haskell no-test
import Data.Traversable (for, mapAccumL)
```

[[forM]] and [[mapM]] are also exported by `Control.Monad`.

Every `Traversable` is also a `Functor` and a `Foldable`. Lists, `Maybe`,
`Either e`, pairs, `NonEmpty`, `Map k`, `Seq`, `Array i` and `Identity` are
instances, and as with `Foldable` the instances for `Either e` and pairs act
only on the `Right` value and the second component. `Set` is `Foldable` but
not `Traversable`, because the function could map two elements to the same
value and change the size of the set.

## The class

@class Traversable
class (Functor t, Foldable t) => Traversable t

Types of containers that can be traversed from left to right, running an action for each element.

The minimal complete definition is [[traverse]] or [[sequenceA]], and each
has a default in terms of the other. [[mapM]] and [[sequence]] default to
`traverse` and `sequenceA`. Instances are expected to satisfy these laws,
where `t` is an applicative transformation that preserves `pure` and `<*>`:

- Naturality: `t . traverse f` is `traverse (t . f)`.
- Identity: `traverse Identity` is `Identity`.
- Composition: `traverse (Compose . fmap g . f)` is
  `Compose . fmap (traverse g) . traverse f`.

The laws mean that a traversal visits each element exactly once and cannot
change the shape of the container. Instances can be derived with the
`DeriveTraversable` extension, which GHC2021 turns on.

```haskell
data Pair a = Pair a a
  deriving (Show, Functor, Foldable, Traversable)

>>> traverse (\x -> if x > 0 then Just x else Nothing) (Pair 1 2)
Just (Pair 1 2)
>>> sequenceA (Pair [1, 2] [3])
[Pair 1 3,Pair 2 3]
```

see: data-foldable:Foldable, data-functor:Functor

@method traverse
traverse :: (Traversable t, Applicative f) => (a -> f b) -> t a -> f (t b)

Applies an effectful function to each element from left to right and collects the results in a container of the same shape.

The effect decides how results combine. With `Maybe` or `Either e` the
traversal stops at the first failure, and `Either` reports that first
error. With lists, it produces every combination of the elements'
possibilities. On an empty container, `traverse f` is `pure` of the empty
container, whatever *f* is.

```haskell
>>> traverse (\x -> if x > 0 then Right x else Left ("bad " ++ show x)) [1, -2, -3]
Left "bad -2"
>>> traverse (\x -> [x, x * 10]) [1, 2]
[[1,2],[1,20],[10,2],[10,20]]
>>> traverse Just (Map.fromList [(1, 'a'), (2, 'b')])
Just (fromList [(1,'a'),(2,'b')])
>>> traverse (\x -> Just (x + 1)) (10, 20)
Just (10,21)
>>> traverse (const Nothing) ([] :: [Int]) :: Maybe [Int]
Just []
```

To collect every error instead of stopping at the first, use
`partitionEithers` from [[data-either:]] on the results of `map`.

see: for, mapM, sequenceA, data-foldable:traverse_

@method sequenceA
sequenceA :: (Traversable t, Applicative f) => t (f a) -> f (t a)

Runs the actions in a container from left to right and collects their results in a container of the same shape.

`sequenceA` is `traverse id`. It turns a structure inside out, for example
a list of `Maybe` values into a `Maybe` list, or a `Maybe` list into a
list of `Maybe` values.

```haskell
>>> sequenceA [Just 1, Just 2]
Just [1,2]
>>> sequenceA [Just 1, Nothing]
Nothing
>>> sequenceA [[1, 2], [3, 4]]
[[1,3],[1,4],[2,3],[2,4]]
>>> sequenceA (Just [1, 2])
[Just 1,Just 2]
>>> sequenceA (Map.fromList [(1, Just 'a'), (2, Nothing)])
Nothing
```

On lists of lists, `sequenceA` computes the Cartesian product, so an empty
inner list makes the whole result empty.

see: traverse, sequence, data-foldable:sequenceA_

@method mapM
mapM :: (Traversable t, Monad m) => (a -> m b) -> t a -> m (t b)

Applies a monadic function to each element from left to right and collects the results.

`mapM` is [[traverse]] with a `Monad` constraint instead of `Applicative`,
and every standard instance defines them to be the same. It is older than
`traverse` and still common in code that works in `IO`.

```haskell
>>> mapM (\x -> if x > 0 then Just x else Nothing) [1, 2]
Just [1,2]
>>> mapM (\x -> print x >> pure (x * 2)) [1, 2]
1
2
[2,4]
```

see: traverse, forM, data-foldable:mapM_

@method sequence
sequence :: (Traversable t, Monad m) => t (m a) -> m (t a)

Runs the monadic actions in a container from left to right and collects their results.

`sequence` is [[sequenceA]] with a `Monad` constraint.

```haskell
>>> sequence [Right 1, Left "a", Left "b"] :: Either String [Int]
Left "a"
>>> sequence [Just 1, Just 2]
Just [1,2]
>>> sequence [pure "a", pure "b"] :: IO [String]
["a","b"]
```

see: sequenceA, data-foldable:sequence_

## Flipped forms

@fn for
for :: (Traversable t, Applicative f) => t a -> (a -> f b) -> f (t b)
alias: forM

Runs an action for each element and collects the results, with the container as the first argument. `forM` requires a `Monad`.

`for` is `flip traverse`. Putting the container first lets the loop body
be a lambda or a `do` block written last, which reads like a `for` loop.

```haskell
>>> for [1, 2, 3] (\x -> print x >> pure (x * 2))
1
2
3
[2,4,6]
>>> forM (Just 3) (\x -> [x, x + 1])
[Just 3,Just 4]
>>> :{
>>> for [1, 2] $ \i -> do
>>>   putStrLn ("item " ++ show i)
>>>   pure (i * i)
>>> :}
item 1
item 2
[1,4]
```

see: traverse, data-foldable:for_

## Accumulating maps

@fn mapAccumL
mapAccumL :: Traversable t => (s -> a -> (s, b)) -> s -> t a -> (s, t b)
alias: mapAccumR

Maps a function over the elements from left to right while threading an accumulator. `mapAccumR` goes from right to left.

The function receives the current state and an element, and returns the new
state and the element's result. The overall result is the final state paired
with the container of results. `mapAccumL` combines a `map` with a
`foldl`, and is the pure equivalent of a loop that updates a counter.

```haskell
>>> mapAccumL (\acc x -> (acc + x, acc)) 0 [1, 2, 3]
(6,[0,1,3])
>>> mapAccumR (\acc x -> (acc + x, acc)) 0 [1, 2, 3]
(6,[5,3,0])
>>> mapAccumL (\n c -> (n + 1, (n, c))) 0 "abc"
(3,[(0,'a'),(1,'b'),(2,'c')])
```

The first example computes the running sum before each element, and the
second computes the sum of the elements after each one.

see: mapAccumM, data-list:scanl, data-list:zip

@fn mapAccumM
mapAccumM :: (Monad m, Traversable t) => (s -> a -> m (s, b)) -> s -> t a -> m (s, t b)
alias: forAccumM

Maps a monadic function over the elements from left to right while threading an accumulator. `forAccumM` takes the container before the function.

These are the monadic versions of [[mapAccumL]]. Both were added in base
4.18, which ships with GHC 9.6. The type of `forAccumM` is
`(Monad m, Traversable t) => s -> t a -> (s -> a -> m (s, b)) -> m (s, t b)`.

```haskell
>>> mapAccumM (\acc x -> do { print x; pure (acc + x, acc) }) 0 [1, 2, 3]
1
2
3
(6,[0,1,3])
>>> forAccumM 0 [1, 2, 3] (\acc x -> if x > 0 then Just (acc + x, acc) else Nothing)
Just (6,[0,1,3])
>>> forAccumM 0 [1, -2] (\acc x -> if x > 0 then Just (acc + x, acc) else Nothing)
Nothing
```

see: mapAccumL, data-foldable:foldlM

## Default definitions

@fn fmapDefault
fmapDefault :: Traversable t => (a -> b) -> t a -> t b
alias: foldMapDefault

Implements `fmap` in terms of `traverse`. `foldMapDefault` implements `foldMap` the same way.

If you write a `Traversable` instance by hand, you can define the
`Functor` and `Foldable` instances with these functions instead of writing
them again. The `traverse` definition must not use `fmap` or `foldMap`,
which would make the definitions loop. With `DeriveFunctor`,
`DeriveFoldable` and `DeriveTraversable` available, they are rarely needed.

```haskell
data Two a = Two a a deriving Show

instance Functor Two where fmap = fmapDefault
instance Foldable Two where foldMap = foldMapDefault
instance Traversable Two where
  traverse f (Two x y) = Two <$> f x <*> f y

>>> fmap (+ 1) (Two 1 2)
Two 2 3
>>> sum (Two 1 2)
3
>>> fmapDefault (+ 1) [1, 2]
[2,3]
>>> foldMapDefault show [1, 2]
"12"
```

see: Traversable
