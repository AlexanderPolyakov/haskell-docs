---
title: Data.Fixed
summary: Fixed-point decimal numbers with a resolution set by the type, and mod for real numbers.
group: Numbers
order: 5
module: Data.Fixed
imports: import Data.Fixed
links: numeric
---

`Data.Fixed` provides `Fixed a`, a number with a fixed number of decimal
places, and the generalized division functions [[div']], [[mod']] and
[[divMod']] that work on any `Real` type. The module is usually imported
unqualified:

```haskell no-test
import Data.Fixed (Centi, mod')
```

A `Fixed` value is stored as an `Integer` count of the smallest unit, so
`Centi` stores hundredths. Addition and subtraction are exact, and the
precision is unlimited in the integer part. The type parameter only selects
the resolution and has no values. The library defines resolutions from `E0`
to `E12` and type synonyms such as `Centi = Fixed E2`.

```haskell
>>> 0.1 + 0.2 :: Centi
0.30
>>> 3.14159 :: Centi
3.14
>>> (2 :: Centi) / 3
0.66
```

Multiplication, division and conversion from literals or other types cut the
result to the resolution by rounding toward negative infinity, so `-2 / 3` is
`-0.67`. This makes `Fixed` suitable for displaying and summing amounts with a
known number of decimals, such as seconds with `Pico` in the `time` library.
For money calculations that need a particular rounding rule, store an
`Integer` count of the smallest unit and round explicitly.

`Fixed` has instances of `Num`, `Fractional`, `Real`, `RealFrac`, `Enum`,
`Eq`, `Ord`, `Show` and `Read`. It has no `Floating` instance, so `sqrt` is not
available, and division by zero throws an exception.

## Fixed-point numbers

@type Fixed
newtype Fixed a

Represents a fixed-point number whose resolution is given by the type `a`.

`show` prints exactly as many decimals as the resolution has, and `read`
accepts a decimal number and drops any digits beyond the resolution. The
`Enum` instance steps by the smallest unit, so `succ` adds one hundredth to
a `Centi` and a range lists every unit in between.

```haskell
>>> 1.25 * 1.25 :: Centi
1.56
>>> (-1.25) * 1.25 :: Centi
-1.57
>>> read "1.239" :: Centi
1.23
>>> succ (1 :: Centi)
1.01
>>> 1 / 0 :: Centi
*** Exception: divide by zero
```

see: MkFixed, HasResolution, Uni

@ctor MkFixed
MkFixed :: Integer -> Fixed a

Builds a fixed-point number from an integer count of its smallest unit, or takes one apart in a pattern.

The constructor is exported, so you can convert to and from the underlying
integer without any rounding. This is the usual way to store a `Fixed` value
in a database or a binary format.

```haskell
>>> MkFixed 12345 :: Centi
123.45
>>> let MkFixed n = (3.14 :: Centi) in n
314
```

see: Fixed

@type Uni
type Uni = Fixed E0
alias: Deci, Centi, Milli, Micro, Nano, Pico

Type synonyms for `Fixed` with resolutions from 1 to 10^-12.

| synonym | type | decimals |
|---|---|---|
| `Uni` | `Fixed E0` | 0 |
| `Deci` | `Fixed E1` | 1 |
| `Centi` | `Fixed E2` | 2 |
| `Milli` | `Fixed E3` | 3 |
| `Micro` | `Fixed E6` | 6 |
| `Nano` | `Fixed E9` | 9 |
| `Pico` | `Fixed E12` | 12 |

`Uni` has no decimals and behaves like an `Integer`, but its `show` output
ends in `.0`.

```haskell
>>> 1 / 3 :: Milli
0.333
>>> 1 :: Pico
1.000000000000
>>> 1.5 :: Uni
1.0
```

see: E0

@type E0
data E0
alias: E1, E2, E3, E6, E9, E12

Empty types that select a resolution of 10^-n for `Fixed`, where n is the number in the name.

They have no values and exist only to be used as the type argument of
[[Fixed]]. Each has a [[HasResolution]] instance that returns 10^n.

```haskell
>>> 2.5 :: Fixed E1
2.5
>>> resolution (undefined :: Fixed E6)
1000000
```

see: HasResolution, Uni

@class HasResolution
class HasResolution a

Types that give the resolution of a `Fixed` number, as the number of units in 1.

The only method is [[resolution]]. To define a resolution that the library
does not provide, declare an empty type and an instance. With the `DataKinds`
extension, type-level naturals are also instances, so `Fixed 1000` is the
same as `Fixed E3`.

```haskell
{-# LANGUAGE DataKinds #-}

data E4

instance HasResolution E4 where
  resolution _ = 10000

>>> 3.14159 :: Fixed E4
3.1415
>>> 0.5 :: Fixed 1000
0.500
```

see: Fixed, E0

@method resolution
resolution :: HasResolution a => p a -> Integer

Returns the number of units in 1 for the resolution type `a`.

The argument is only used for its type, and is usually a `Proxy` or a
`Fixed` value. It is not evaluated.

```haskell
>>> resolution (undefined :: Fixed E2)
100
>>> resolution (3.5 :: Milli)
1000
```

see: HasResolution

@fn showFixed
showFixed :: HasResolution a => Bool -> Fixed a -> String

Shows a fixed-point number, and drops trailing zeros in the fractional part if the flag is `True`.

With `False`, the output is the same as `show`. With `True`, the decimal
point is removed as well when the fractional part is zero.

```haskell
>>> showFixed False (1.50 :: Centi)
"1.50"
>>> showFixed True (1.50 :: Centi)
"1.5"
>>> showFixed True (2 :: Centi)
"2"
```

see: Fixed

## Generalized division

@fn mod'
mod' :: Real a => a -> a -> a

Returns the remainder of a division for any real type, with the sign of the divisor.

`mod'` extends [[numeric:mod]] to `Double`, `Rational` and `Fixed`.
``x `mod'` y`` is `x - y * fromIntegral (floor (x / y))`, so the result lies
between 0 and *y*. A zero divisor throws an exception, even for `Double`.

```haskell
>>> mod' 7.5 2
1.5
>>> mod' (-7.5) 2
0.5
>>> mod' 5.5 (-2)
-0.5
>>> mod' 370 360
10
>>> mod' 1 (0 :: Double)
*** Exception: Ratio has zero denominator
```

Wrapping an angle into the range 0 to 360 is a typical use.

see: div', divMod', numeric:mod

@fn div'
div' :: (Real a, Integral b) => a -> a -> b

Divides two real numbers and rounds the quotient toward negative infinity, returning an integer.

`div' x y` is `floor (toRational x / toRational y)`. It is the quotient that
matches [[mod']].

```haskell
>>> div' 7.5 2
3
>>> div' (-7.5) 2
-4
>>> div' 1 (0 :: Double)
*** Exception: Ratio has zero denominator
```

see: mod', divMod'

@fn divMod'
divMod' :: (Real a, Integral b) => a -> a -> (b, a)

Returns the results of `div'` and `mod'` as a pair.

The parts satisfy `fromIntegral q * y + r == x` up to rounding in
floating-point types.

```haskell
>>> divMod' 7.5 2
(3,1.5)
>>> divMod' (-7.5) (2 :: Double)
(-4,0.5)
>>> divMod' (7.5 :: Centi) 2
(3,1.50)
```

A typical use is splitting a duration in seconds into minutes and seconds.

see: div', mod', numeric:divMod
