---
title: Data.Bifunctor
summary: The Bifunctor class for mapping over both type parameters of pairs, Either and similar types.
group: Data
order: 22
module: Data.Bifunctor
imports: import Data.Bifunctor
links: data-functor, data-either, data-tuple
---

A *bifunctor* is a type constructor with two parameters, both of which can be
mapped over. `fmap` from [[data-functor:]] only reaches the last parameter of
a type, so on a pair it changes the second component and on an `Either` it
changes only a `Right`. `Bifunctor` adds [[first]] for the other parameter
and [[bimap]] for both at once.

```haskell
>>> first length ("abc", True)
(3,True)
>>> second not ("abc", True)
("abc",False)
>>> bimap length not ("abc", True)
(3,False)
>>> first show (Left 1 :: Either Int Bool)
Left "1"
```

The module is not exported by the Prelude. It is usually imported
unqualified, but its `first` and `second` clash with the functions of the
same names in `Control.Arrow`, which work on pairs only. Import one of the
two modules qualified, or import only what you need:

```haskell no-test
import Data.Bifunctor (bimap, first, second)
```

`base` provides instances for `Either`, for tuples of two to seven
components (the last two components are mapped), for `Const` from
[[data-functor:]], and for `Arg` from [[data-semigroup:]].

## The class

@class Bifunctor
class (forall a. Functor (p a)) => Bifunctor p

Types with two parameters that can both be mapped over.

The methods are [[bimap]], [[first]] and [[second]]. The minimal complete
definition is either `bimap`, or both `first` and `second`. Since `base-4.18`,
`Functor (p a)` for every `a` is a superclass, so every bifunctor is also a
functor in its second parameter and `second` agrees with `fmap`. Instances
must satisfy these laws:

- Identity: `bimap id id == id`, `first id == id` and `second id == id`
- Consistency: `bimap f g == first f . second g`
- Composition: `bimap (f . g) (h . i) == bimap f h . bimap g i`

```haskell
data These a b = This a | That b | These a b deriving Show

instance Functor (These a) where
  fmap = second

instance Bifunctor These where
  bimap f _ (This a) = This (f a)
  bimap _ g (That b) = That (g b)
  bimap f g (These a b) = These (f a) (g b)

>>> bimap (+ 1) length (These 1 "ab")
These 2 2
>>> first (+ 1) (That 'x' :: These Int Char)
That 'x'
```

see: data-functor:Functor

@method bimap
bimap :: Bifunctor p => (a -> b) -> (c -> d) -> p a c -> p b d

Applies the first function to the first parameter's values and the second function to the second's.

For `Either`, only one of the functions is ever applied, which makes `bimap`
a two-branch version of `fmap` that leaves the shape alone. Compare
[[data-either:either]], which collapses both cases to one result type.

```haskell
>>> bimap show negate (1, 2)
("1",-2)
>>> bimap length negate (Left "abc" :: Either String Int)
Left 3
>>> bimap length negate (Right 5 :: Either String Int)
Right (-5)
>>> bimap succ succ ('a', 'b', 'c')
('a','c','d')
```

see: first, second, data-either:either

@method first
first :: Bifunctor p => (a -> b) -> p a c -> p b c

Applies a function to the values of the first type parameter.

`first f` is `bimap f id`. On an `Either` it maps the `Left` value, which is
the usual way to change an error type, for example to wrap it or to convert
an exception to a message.

```haskell
>>> first (* 2) (5, "five")
(10,"five")
>>> first length (Left "error" :: Either String Int)
Left 5
>>> first length (Right 7 :: Either String Int)
Right 7
```

`Control.Arrow` also exports a `first`, with a different type, which on plain
functions maps the first component of a pair. The two are not interchangeable
on other types.

see: second, bimap

@method second
second :: Bifunctor p => (b -> c) -> p a b -> p a c

Applies a function to the values of the second type parameter.

`second f` is `bimap id f`, and for every lawful instance it is the same as
`fmap f`. It is useful mostly for symmetry with [[first]].

```haskell
>>> second show (1, 2)
(1,"2")
>>> second (+ 1) (Right 1 :: Either String Int)
Right 2
>>> second (+ 1) (Left "no" :: Either String Int)
Left "no"
```

see: first, data-functor:fmap
