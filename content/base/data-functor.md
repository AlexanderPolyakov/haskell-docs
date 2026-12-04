---
title: Data.Functor
summary: The Functor class for mapping over a structure, its operators, and the Identity, Const and Compose functors.
group: Control
order: 1
module: Data.Functor, Data.Functor.Identity, Data.Functor.Const, Data.Functor.Compose
imports: import Data.Functor; import Data.Functor.Identity; import Data.Functor.Const; import Data.Functor.Compose
links: control-applicative, control-monad
---

A *functor* is a type constructor `f` with a way to apply a function to every
value of type `a` inside an `f a`, keeping the shape of the structure. Lists,
`Maybe`, `Either e`, `IO`, `Map k`, tuples `(,) a` and functions `(->) r` are
all functors. The class is the base of the `Functor`, `Applicative`, `Monad`
hierarchy, which [[control-applicative:]] and [[control-monad:]] continue.

```haskell
>>> fmap (* 2) [1, 2, 3]
[2,4,6]
>>> (* 2) <$> Just 21
Just 42
>>> length <$> Right "abc" :: Either Int Int
Right 3
>>> fmap (+ 1) (10, 20)
(10,21)
```

The Prelude exports `Functor`, `fmap`, `<$` and `<$>`. The operators `<&>`
and `$>` and the function [[void]] have to be imported from this module,
which is usually imported unqualified. `void` is also exported by
`Control.Monad`.

```haskell no-test
import Data.Functor ((<&>), ($>), void)
```

For a type with more than one parameter, `fmap` maps over the last one, which
is why `fmap` on a pair changes the second component and `fmap` on an
`Either` changes only a `Right`. To map over the other parameter, use
[[data-bifunctor:]].

This page also documents three general-purpose functors from their own
modules. [[Identity]] wraps a single value, [[Const]] ignores its second
parameter, and [[Compose]] nests two functors so that they act as one. They
are the building blocks of monad transformers and of van Laarhoven lenses,
and each is in its own module:

```haskell no-test
import Data.Functor.Identity (Identity (..))
import Data.Functor.Const (Const (..))
import Data.Functor.Compose (Compose (..))
```

## The class

@class Functor
class Functor f

Types whose values can be mapped over while keeping their shape.

The methods are [[fmap]] and [[<$]]. The minimal complete definition is
`fmap`, and `<$` defaults to `fmap . const`. Instances must satisfy two laws:

- Identity: `fmap id == id`
- Composition: `fmap (f . g) == fmap f . fmap g`

The laws mean that `fmap` can only change values, never the structure. A
list keeps its length and order, and a `Just` stays a `Just`. GHC can write
lawful instances itself. With the `DeriveFunctor` extension, which `GHC2021`
turns on, `deriving Functor` works for any type whose last parameter appears
only in covariant positions.

```haskell
data Pair a = Pair a a deriving (Show, Functor)

>>> fmap negate (Pair 1 2)
Pair (-1) (-2)
>>> fmap length (Just "four")
Just 4
>>> fmap show (Left 3 :: Either Int Bool)
Left 3
>>> (fmap (+ 1) (* 2)) 5
11
```

The functor of functions, `(->) r`, maps by composition, so `fmap f g` is
`f . g`. `Set` is not a `Functor`, because mapping over a set needs an `Ord`
constraint on the result type, which `fmap` cannot express.

see: fmap, control-applicative:Applicative, control-monad:Monad, data-traversable:Traversable

@method fmap
fmap :: Functor f => (a -> b) -> f a -> f b

Applies a function to every value inside a structure.

`fmap` is lazy in the usual way. It does not evaluate the elements and, for a
lazy structure such as a list, it produces the result on demand, so it works
on infinite lists. The operator form is [[<$>]].

```haskell
>>> fmap (* 10) [1, 2, 3]
[10,20,30]
>>> fmap (* 10) Nothing
Nothing
>>> take 3 (fmap (^ 2) [1 ..])
[1,4,9]
>>> length (fmap undefined [1, 2, 3])
3
```

see: <$>, <&>, data-traversable:traverse

@method <$
(<$) :: Functor f => a -> f b -> f a

Replaces every value inside a structure with the same value.

`x <$ s` is `fmap (const x) s`. The structure of *s* is kept and its values
are discarded, which is useful for giving a parser or an action a fixed
result. Some instances implement it more efficiently than `fmap`.

```haskell
>>> 'x' <$ [1, 2, 3]
"xxx"
>>> 0 <$ Nothing
Nothing
>>> True <$ Just "ignored"
Just True
```

see: $>, void

## Operators and helpers

@fn <$>
(<$>) :: Functor f => (a -> b) -> f a -> f b

Applies a function to every value inside a structure, as an infix operator.

`f <$> x` is `fmap f x`. The operator is named after `$`, which applies a
function to a plain value, and it has the same fixity (`infixl 4`). Together
with `<*>` it is the usual way to apply a function of several arguments to
values in an applicative, as in `f <$> a <*> b`.

```haskell
>>> negate <$> [1, 2, 3]
[-1,-2,-3]
>>> (+) <$> Just 1 <*> Just 2
Just 3
>>> length <$> words <$> Just "two words"
Just 2
```

see: fmap, <&>, control-applicative:<*>

@fn <&>
(<&>) :: Functor f => f a -> (a -> b) -> f b

Applies a function to every value inside a structure, with the arguments flipped.

`x <&> f` is `fmap f x`. It reads left to right, which suits pipelines where
the structure comes first, such as the result of a longer expression. Its
fixity is `infixl 1`, so it binds more loosely than most operators.

```haskell
>>> Just 4 <&> (+ 1)
Just 5
>>> [1, 2, 3] <&> \x -> x * x
[1,4,9]
>>> lookup 1 [(1, "one")] <&> length
Just 3
```

see: <$>, data-function:&

@fn $>
($>) :: Functor f => f a -> b -> f b

Replaces every value inside a structure with the given value, with the arguments flipped.

`s $> x` is `x <$ s`. Use it when the structure is the more prominent
argument, for example at the end of a chain of actions.

```haskell
>>> Just 1 $> "done"
Just "done"
>>> [1, 2] $> 'z'
"zz"
>>> Nothing $> 'z'
Nothing
```

see: <$, void

@fn void
void :: Functor f => f a -> f ()

Replaces every value inside a structure with `()`.

The usual use is to discard the result of a monadic action whose value you
do not need, so that the expression has type `m ()`. With the `-Wall`
warnings, GHC warns when a `do` statement discards a non-`()` result, and
`void` silences the warning explicitly.

```haskell
>>> void (Just 3)
Just ()
>>> void [1, 2, 3]
[(),(),()]
>>> void (Left "err" :: Either String Int)
Left "err"
>>> void (pure 42 :: IO Int)
```

see: <$, control-monad:when

## Identity

@type Identity
newtype Identity a = Identity {runIdentity :: a}
module: Data.Functor.Identity
alias: runIdentity

Wraps a single value, giving the trivial functor and monad.

`Identity` adds no effect at all, and `runIdentity` takes the value out. It
exists so that code written for any `Functor` or `Monad` can be run without
an effect. The `mtl` and `transformers` packages define `State s` as
`StateT s Identity`, and a lens `over` function is a `traverse`-like function
run in `Identity`.

`Identity` has the instances of the type it wraps where that makes sense,
including `Eq`, `Ord`, `Num`, `Semigroup` and `Monoid`, as well as
`Functor`, `Applicative`, `Monad`, `MonadFix`, `Foldable` and `Traversable`.

```haskell
>>> runIdentity (fmap (+ 1) (Identity 41))
42
>>> Identity 2 + Identity 3
Identity 5
>>> runIdentity (traverse (Identity . (* 2)) [1, 2, 3])
[2,4,6]
>>> :{
>>> runIdentity $ do
>>>   x <- pure 3
>>>   y <- pure 4
>>>   pure (x * y)
>>> :}
12
```

see: Const, control-monad:Monad

## Const

@type Const
newtype Const a b = Const {getConst :: a}
module: Data.Functor.Const
alias: getConst

Holds a value of type `a` and ignores the type parameter `b`, which is phantom.

Because there is no `b` inside, `fmap` on a `Const` does nothing at all. The
`Applicative` instance requires `Monoid a` and combines the stored values
with `<>`, which turns any `traverse` into a fold. Lens libraries use this to
implement `view` and `toListOf` in terms of a traversal.

`Const a` has the `Functor`, `Foldable`, `Traversable` and (with `Monoid a`)
`Applicative` instances, plus `Eq`, `Ord`, `Show`, `Num`, `Semigroup`,
`Monoid` and others lifted from `a`.

```haskell
>>> getConst (fmap (+ 1) (Const "kept"))
"kept"
>>> getConst (traverse (\x -> Const [x * 10]) [1, 2, 3])
[10,20,30]
>>> getConst (Const [1] <*> Const [2])
[1,2]
>>> Const 'x' :: Const Char Int
Const 'x'
```

`Data.Functor.Const` is the module that defines `Const`. `Control.Applicative`
re-exports it.

see: Identity, data-function:const, data-monoid:Monoid

## Compose

@type Compose
newtype Compose f g a = Compose {getCompose :: f (g a)}
module: Data.Functor.Compose
alias: getCompose

Nests two functors so that `f (g a)` can be used as one functor of `a`.

`fmap` on a `Compose` maps through both layers, and the `Applicative`
instance combines the effects of the outer functor and then the inner one.
The composition of two `Functor`s, `Foldable`s, `Traversable`s or
`Applicative`s is again one, which is not true of monads in general, so
there is no `Monad` instance. With `Alternative f`, `Compose f g` is also an
`Alternative` that uses the outer type's choice.

```haskell
>>> fmap (+ 1) (Compose [Just 1, Nothing, Just 3])
Compose [Just 2,Nothing,Just 4]
>>> getCompose ((,) <$> Compose [Just 1, Just 2] <*> Compose [Just 'a'])
[Just (1,'a'),Just (2,'a')]
>>> sum (Compose [[1, 2], [3]])
6
>>> length (Compose (Just "abc"))
3
```

The `Show` instance prints the constructor and the wrapped value, and the
`Foldable` instance counts the inner values, so `length` on a composed list
of lists gives the total number of elements.

see: Identity, data-traversable:traverse
