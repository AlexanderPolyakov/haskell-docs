---
title: Data.Either
summary: The Either type for values of one of two types, usually a result or an error.
group: Data
order: 5
module: Data.Either
imports: import Data.Either
links: data-maybe, data-list
---

`Either a b` holds either a value of type `a`, wrapped in `Left`, or a value
of type `b`, wrapped in `Right`. Its most common use is as the result of a
computation that can fail with an explanation. By convention the error goes
in `Left` and the successful result in `Right`, and the `Functor` and `Monad`
instances follow that convention by mapping and chaining over the `Right`
side only.

```haskell
safeDiv :: Int -> Int -> Either String Int
safeDiv _ 0 = Left "divide by zero"
safeDiv x y = Right (x `div` y)

>>> safeDiv 10 2
Right 5
>>> safeDiv 1 0
Left "divide by zero"
>>> fmap (+ 1) (safeDiv 10 2)
Right 6
>>> safeDiv 100 5 >>= safeDiv 60
Right 3
>>> safeDiv 1 0 >>= safeDiv 60
Left "divide by zero"
```

The type, its constructors and [[either]] are exported by the Prelude. The
other functions in this module are usually imported unqualified:

```haskell no-test
import Data.Either (partitionEithers, fromRight)
```

`Either e` plays the role that `Result<T, E>` plays in Rust, with the type
parameters in the opposite order. Because the error type comes first, a
monadic chain stops at the first `Left`, and functions like `traverse` and
`sequence` return the first error they meet. To collect every error instead,
use [[partitionEithers]].

For exceptions thrown in `IO`, see [[control-exception:]]. For the
`ExceptT` transformer, which adds `Either`-style errors to another monad,
see [[control-monad-except:]].

## The type

@type Either
data Either a b = Left a | Right b
alias: Left, Right

Represents a value of one of two types, `Left a` or `Right b`.

`Either` has instances of `Eq`, `Ord`, `Show`, `Read`, `Semigroup`,
`Functor`, `Applicative`, `Monad`, `Foldable` and `Traversable`. The
instances of the one-parameter classes are for `Either e`, so `fmap`,
`>>=`, `traverse` and the folds see only the `Right` value. `Ord` puts
every `Left` before every `Right`.

The `Semigroup` instance returns the first `Right`, or the last `Left` if
there is no `Right`. There is no `Monoid` instance because no value can act as
the identity.

```haskell
>>> compare (Left 5) (Right 0)
LT
>>> sequence [Right 1, Left "e1", Left "e2"] :: Either String [Int]
Left "e1"
>>> Left "a" <> Right 1 <> Right 2 :: Either String Int
Right 1
>>> Left "a" <> Left "b" :: Either String Int
Left "b"
>>> length (Left 3 :: Either Int Int)
0
```

The last example shows that the `Foldable` instance treats `Left` as an
empty container, so `length`, `sum` and `elem` ignore its contents.

see: either, data-maybe:Maybe

## Eliminating

@fn either
either :: (a -> c) -> (b -> c) -> Either a b -> c

Applies the first function to a `Left` value or the second function to a `Right` value.

`either f g e` is the same as `case e of { Left x -> f x; Right y -> g y }`.
Both functions must return the same type.

```haskell
>>> either length negate (Left "abc" :: Either String Int)
3
>>> either length negate (Right 4 :: Either String Int)
-4
>>> either (const 0) id (Right 7 :: Either String Int)
7
```

see: fromLeft, fromRight, data-maybe:maybe

@fn fromLeft
fromLeft :: a -> Either a b -> a
alias: fromRight

Returns the value inside a `Left`, or the default for a `Right`. `fromRight` does the same for `Right`.

The default is evaluated only when it is returned. Both functions discard the
value on the other side, so use [[either]] or a `case` if you need it.

```haskell
>>> fromLeft 0 (Left 3)
3
>>> fromLeft 0 (Right 'x')
0
>>> fromRight "" (Right "ok" :: Either Int String)
"ok"
>>> fromRight "" (Left 404 :: Either Int String)
""
```

see: either, data-maybe:fromMaybe

## Querying

@fn isLeft
isLeft :: Either a b -> Bool
alias: isRight

Returns `True` if the argument is a `Left`. `isRight` returns `True` if it is a `Right`.

Neither function evaluates the value inside the constructor.

```haskell
>>> isLeft (Left undefined)
True
>>> isLeft (Right 'a')
False
>>> isRight (Right 'a')
True
>>> filter isRight [Left 1, Right 'x', Left 2]
[Right 'x']
```

## Lists

@fn lefts
lefts :: [Either a b] -> [a]
alias: rights

Returns the contents of the `Left` elements of a list, in order. `rights` returns the contents of the `Right` elements.

Both functions are lazy and work on infinite lists as long as more matching
elements follow.

```haskell
>>> lefts [Left 'a', Right 1, Left 'b', Right 2]
"ab"
>>> rights [Left 'a', Right 1, Left 'b', Right 2]
[1,2]
>>> take 2 (lefts (cycle [Left 1, Right 'x']))
[1,1]
```

see: partitionEithers, data-maybe:catMaybes

@fn partitionEithers
partitionEithers :: [Either a b] -> ([a], [b])

Splits a list into the contents of its `Left` elements and the contents of its `Right` elements.

Both result lists keep the original order. The function makes a single lazy
pass, so each component of the pair can be consumed incrementally, even from
an infinite list. Use it to report every error from a batch of validations
instead of only the first one, which is what `sequence` and `traverse` give.

```haskell
>>> partitionEithers [Left 'a', Right 1, Left 'b', Right 2]
("ab",[1,2])
>>> partitionEithers ([] :: [Either Int Bool])
([],[])
>>> fst (partitionEithers (cycle [Left 1, Right 'x'])) !! 3
1
```

see: lefts, rights, data-list:partition
