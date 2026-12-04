---
title: Data.Tuple
summary: Functions on pairs, currying and uncurrying, and the one-element tuple Solo.
group: Data
order: 6
module: Data.Tuple
imports: import Data.Tuple
links: data-foldable, data-list
---

A tuple groups a fixed number of values, possibly of different types, into
one value. Tuple types and values are written with parentheses and commas,
and the constructor of a pair is `(,)`, so `(,) 1 'a'` is the same as
`(1, 'a')`. The empty tuple `()`, called *unit*, has exactly one value and
is used where other languages use `void`.

```haskell
>>> (1, 'a', True)
(1,'a',True)
>>> :t (,) 'x'
(,) 'x' :: b -> (Char, b)
>>> (1, "b") < (1, "c")
True
```

Tuples are compared lexicographically, from the first component to the last.
GHC defines tuples of up to 64 components, but the standard instances stop
earlier. `Eq`, `Ord`, `Show` and `Read` exist for tuples of up to 15
components, and `Functor`, `Semigroup` and `Monoid` for smaller sizes. For
anything larger than three or four components a record type is usually
clearer.

```haskell
>>> show (1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16)
error: No instance for Show of a 16-tuple
```

Everything here except [[swap]] and [[Solo]] is exported by the Prelude.
[[fst]] and [[snd]] work only on pairs, and for larger tuples you take the
components apart with pattern matching.

The `Functor`, `Foldable` and `Traversable` instances of a pair act on the
second component only, because the instance is for `(,) a`. This gives
results that surprise readers coming from other languages:

```haskell
>>> fmap (+ 1) (1, 2)
(1,3)
>>> length (1, 2)
1
>>> sum (10, 5)
5
```

The [[data-foldable:]] page explains this in more detail.

## Pairs

@fn fst
fst :: (a, b) -> a
alias: snd

Returns the first component of a pair. `snd` returns the second component.

The other component is not evaluated.

```haskell
>>> fst (1, 'a')
1
>>> snd (1, 'a')
'a'
>>> fst (1, undefined)
1
>>> fst (1, 2, 3)
error: Couldn't match expected type (a, b0) with (a0, b1, c0)
```

The last example fails because `fst` is defined only for pairs.

see: swap

@fn swap
swap :: (a, b) -> (b, a)

Exchanges the two components of a pair.

```haskell
>>> swap (1, 'a')
('a',1)
>>> map swap (zip "abc" [1 ..])
[(1,'a'),(2,'b'),(3,'c')]
```

see: fst, snd

## Currying

@fn curry
curry :: ((a, b) -> c) -> a -> b -> c

Converts a function on pairs into a function of two arguments.

Haskell functions normally take their arguments one at a time, so `curry`
adapts a function written for a pair to that style.

```haskell
>>> curry fst 1 2
1
>>> curry (\(x, y) -> x * 10 + y) 4 2
42
```

see: uncurry

@fn uncurry
uncurry :: (a -> b -> c) -> (a, b) -> c

Converts a function of two arguments into a function on pairs.

`uncurry` is most often used to apply an ordinary two-argument function to
each pair in a list, for example the output of `zip`.

```haskell
>>> uncurry (+) (3, 4)
7
>>> map (uncurry max) [(1, 5), (7, 2)]
[5,7]
>>> map (uncurry replicate) [(2, 'a'), (3, 'b')]
["aa","bbb"]
```

see: curry, data-list:zipWith

## Solo

@type Solo
data Solo a = MkSolo a
alias: MkSolo

Wraps a single value in a one-element tuple.

Haskell has no syntax for a tuple with one component, because `(x)` is
`x` in parentheses. `Solo` fills that gap for generic code, such as code
generated for tuples of every size. It is a lifted box, so unlike a newtype
a `Solo` value can be evaluated without evaluating its contents. It has the
usual tuple instances, and because its only component is also the last one,
`Functor`, `Applicative`, `Monad`, `Foldable` and `Traversable` act on it.

The constructor was called `Solo` until base 4.18, when it was renamed to
`MkSolo`. `Data.Tuple` still exports a pattern synonym `Solo` so that old
code compiles, but every use of it produces a deprecation warning.

```haskell
>>> MkSolo 1
MkSolo 1
>>> fmap (+ 1) (MkSolo 1)
MkSolo 2
>>> case MkSolo undefined of MkSolo _ -> "matched"
"matched"
```
