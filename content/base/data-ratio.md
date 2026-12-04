---
title: Data.Ratio
summary: Exact rational numbers as fractions of two integers.
group: Numbers
order: 2
module: Data.Ratio
imports: import Data.Ratio
links: numeric
---

`Data.Ratio` provides `Ratio a`, a fraction whose numerator and denominator
have the integral type *a*. The Prelude exports the type synonym
`Rational = Ratio Integer`, documented on [[numeric:Rational]], but the
functions for building and taking apart fractions have to be imported:

```haskell no-test
import Data.Ratio ((%), numerator, denominator)
```

A `Ratio` is always kept in lowest terms with a positive denominator, so two
equal fractions have the same representation and `==` compares them
structurally. Arithmetic is exact, which makes `Rational` the type to use
when floating-point rounding is not acceptable, as in money calculations or
exact geometry. The cost is speed, and numerators and denominators can grow
large over a long computation.

```haskell
>>> 1 % 3 + 1 % 6
1 % 2
>>> 0.1 + 0.2 == (0.3 :: Rational)
True
>>> fromRational (7 % 2) :: Double
3.5
```

Fractional literals can be used directly at type `Rational`, so `0.1 ::
Rational` is exactly one tenth. To convert other numbers, use
[[numeric:toRational]] and [[numeric:fromRational]] from the Prelude.

Use `Ratio Integer` in nearly all cases. With a fixed-width type such as
`Ratio Int`, the intermediate products in addition and comparison can
overflow without any warning.

## The type

@type Ratio
data Ratio a

Represents a fraction with a numerator and denominator of type `a`, kept in lowest terms.

The constructor is not exported, which ensures the normalization invariant.
Values are built with [[%]] or from literals, and both fields are strict.
`Ratio a` has `Num`, `Fractional`, `Real`, `RealFrac` and `Enum` instances
when `a` is `Integral`, and `Eq`, `Ord`, `Show` and `Read` instances. `show`
writes a value with `%`, and `read` accepts that form.

```haskell
>>> 3 % 4 :: Ratio Int
3 % 4
>>> (2 % 3) ^ 10
1024 % 59049
>>> read "3 % 4" :: Rational
3 % 4
>>> round (5 % 2 :: Rational)
2
```

The `Enum` instance steps by 1 and follows the same rule as `Double` for the
end of a range, so `[1 % 2 .. 3]` ends at `7 % 2`.

```haskell
>>> [1 % 2 .. 3]
[1 % 2,3 % 2,5 % 2,7 % 2]
```

see: numeric:Rational

## Construction and access

@fn %
(%) :: Integral a => a -> a -> Ratio a

Builds a fraction from a numerator and a denominator, and reduces it to lowest terms.

`%` is `infixl 7`, like `*` and `/`. The sign is moved to the numerator. A
zero denominator throws an `ArithException`.

```haskell
>>> 6 % 8
3 % 4
>>> 3 % (-4)
(-3) % 4
>>> 0 % 5
0 % 1
>>> 1 % 0
*** Exception: Ratio has zero denominator
```

see: numerator, denominator

@fn numerator
numerator :: Ratio a -> a
alias: denominator

Returns the numerator of a fraction in lowest terms. `denominator` returns the denominator, which is always positive.

```haskell
>>> numerator (6 % 8)
3
>>> denominator (6 % (-8))
4
>>> numerator (-0.25 :: Rational)
-1
>>> denominator (0 :: Rational)
1
```

see: %

## Approximation

@fn approxRational
approxRational :: RealFrac a => a -> a -> Rational

Returns the simplest rational number within a given distance of a number.

`approxRational x eps` finds the simplest fraction that lies within *eps*
of *x*. A fraction is simpler than another when both its numerator and its
denominator are smaller in absolute value. It is useful for turning a floating-point
value back into the short fraction it came from.

```haskell
>>> approxRational 0.1 0.0001
1 % 10
>>> approxRational 3.14159 0.01
22 % 7
>>> approxRational pi 0.001
201 % 64
>>> toRational (0.1 :: Double)
3602879701896397 % 36028797018963968
```

The last example shows why the function exists. [[numeric:toRational]]
gives the exact binary value of a `Double`, which is rarely the fraction you
want.

see: numeric:toRational
