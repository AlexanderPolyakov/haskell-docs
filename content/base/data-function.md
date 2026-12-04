---
title: Data.Function
summary: Basic combinators for functions, including composition, application, flip, on and fix.
group: Data
order: 8
module: Data.Function
imports: import Data.Function; import Data.List (sortBy, groupBy)
links: data-list
---

`Data.Function` collects the small general-purpose functions that operate on
other functions. Most of them, [[id]], [[const]], [[.]], [[flip]] and [[$]],
are exported by the Prelude and appear in almost every Haskell program. The
module adds [[&]], [[on]], [[fix]] and [[applyWhen]], which are imported
explicitly:

```haskell no-test
import Data.Function ((&), on)
```

Function composition and application are written with operators instead of
method calls. `f . g` is the function that applies `g` and then `f`, and
`f $ x` applies `f` to `x` with the lowest precedence, which saves a pair of
parentheses around a long argument. The same pipeline can be written right to
left with `.` and `$`, or left to right with [[&]]:

```haskell
import Data.List (sort)

>>> map (* 2) . sort $ [3, 1, 2]
[2,4,6]
>>> [3, 1, 2] & sort & map (* 2)
[2,4,6]
```

## Basic combinators

@fn id
id :: a -> a

Returns its argument unchanged.

`id` is the identity for [[.]], and it is the natural argument to pass where
a function is required but no change is wanted.

```haskell
>>> id 3
3
>>> map id "abc"
"abc"
>>> foldr (.) id [(+ 1), (* 2)] 5
11
```

@fn const
const :: a -> b -> a

Returns the first argument and ignores the second.

`const x` is a function that always returns *x*. The second argument is
never evaluated.

```haskell
>>> const 1 2
1
>>> map (const 0) "abc"
[0,0,0]
>>> const 'x' undefined
'x'
```

@fn flip
flip :: (a -> b -> c) -> b -> a -> c

Returns the given function with its first two arguments swapped.

`flip` is often used to partially apply a function to its second argument
when an operator section is not available.

```haskell
>>> flip (-) 1 10
9
>>> flip replicate 'x' 3
"xxx"
>>> foldl (flip (:)) [] [1, 2, 3]
[3,2,1]
```

## Composition and application

@fn .
(.) :: (b -> c) -> (a -> b) -> a -> c

Composes two functions, so that `(f . g) x` is `f (g x)`.

The operator is right-associative with precedence 9, so `f . g . h` applies
`h` first. Function application binds more tightly than any operator, so
`f . g x` means `f . (g x)`, which is usually a type error when you meant
`f (g x)`.

```haskell
>>> (negate . abs) (-3)
-3
>>> map (show . (* 2)) [1, 2, 3]
["2","4","6"]
>>> (length . filter even) [1 .. 10]
5
```

Defining a function as a chain of compositions without naming its argument,
as in `countEven = length . filter even`, is called point-free style.

see: &, $

@fn $
($) :: (a -> b) -> a -> b

Applies a function to an argument.

`f $ x` is `f x`. The operator is right-associative with precedence 0, the
lowest there is, so everything to its right is grouped into one argument.
`f $ g $ h x` is `f (g (h x))`. A section of `$` applies a function to a
fixed argument, as in `map ($ 3)`.

```haskell
>>> negate $ 2 + 3
-5
>>> map ($ 3) [(+ 1), (* 2)]
[4,6]
>>> length $ filter odd $ [1 .. 9]
5
```

GHC gives `$` a special typing rule so that `runST $ do ...` type checks,
which an ordinary operator of the same type would not.

see: ., &, prelude-core:$!

@fn &
(&) :: a -> (a -> b) -> b

Applies a function to an argument, with the argument written first.

`x & f` is `f x`. The operator is left-associative with precedence 1, so
`x & f & g` is `g (f x)`. It reads like the `|>` pipe operator of Elixir, F#
or OCaml.

```haskell
import Data.List (sort)

>>> [3, 1, 2] & sort & map (* 2)
[2,4,6]
>>> 5 & negate
-5
```

see: $

## Other combinators

@fn on
on :: (b -> b -> c) -> (a -> b) -> a -> a -> c

Applies a binary function to the results of applying another function to each argument.

`on f g x y` is `f (g x) (g y)`. It is mostly used to build comparisons
and equality tests on a key for `sortBy` and `groupBy`. `on` is declared
`infixl 0`, so it is normally written in backticks between its arguments.

```haskell
>>> sortBy (compare `on` snd) [(1, 'b'), (2, 'a')]
[(2,'a'),(1,'b')]
>>> groupBy ((==) `on` fst) [(1, 'a'), (1, 'b'), (2, 'c')]
[[(1,'a'),(1,'b')],[(2,'c')]]
>>> ((+) `on` length) [1, 2] [3]
3
```

For sorting, `comparing f` from [[data-ord:]] is the same as
`on compare f`, and `sortOn` in [[data-list:]] computes each key only once.

see: data-ord:comparing, data-list:sortOn

@fn fix
fix :: (a -> a) -> a

Returns the least fixed point of a function, the value `x` with `f x == x`.

`fix f` is defined as `let x = f x in x`. Because evaluation is lazy, this
works whenever *f* does not need the value of its argument to produce the
outer part of its result. With a function argument, `fix` turns a
non-recursive definition into a recursive one. If *f* is strict in its
argument, `fix f` diverges, so never use `fix` with a function such as
`(+ 1)`.

```haskell
>>> take 5 (fix (1 :))
[1,1,1,1,1]
>>> fix (const 3)
3
>>> fix (\rec n -> if n <= 1 then 1 else n * rec (n - 1)) 5
120
```

see: control-monad:mfix

@fn applyWhen
applyWhen :: Bool -> (a -> a) -> a -> a

Applies the function to the value if the condition is `True`, and returns the value unchanged otherwise.

`applyWhen` was added in base 4.18, which ships with GHC 9.6, so code that
must build with older compilers uses `if` or [[bool]] instead.

```haskell
>>> applyWhen True (+ 1) 5
6
>>> applyWhen False (+ 1) 5
5
>>> applyWhen (length "hi" > 5) (take 5) "hi"
"hi"
```

see: data-bool:bool
