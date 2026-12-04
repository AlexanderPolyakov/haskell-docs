---
title: Numbers
summary: The Prelude's numeric types, the numeric class hierarchy, and conversions between number types.
group: Numbers
order: 1
module: Prelude
links: prelude-core, data-ratio, numeric-module
---

The Prelude provides five numeric types and a hierarchy of classes that
describe what each type can do. Arithmetic operators are class methods, so
`+` works on any type with a `Num` instance, and `/` only on types with a
`Fractional` instance.

| type | what it is |
|---|---|
| [[Int]] | fixed-width signed integer, 64 bits on 64-bit platforms, wraps on overflow |
| [[Integer]] | arbitrary-precision signed integer |
| [[Word]] | fixed-width unsigned integer, the same width as `Int` |
| [[Double]] | IEEE 754 double-precision floating point |
| [[Float]] | IEEE 754 single-precision floating point |
| [[Rational]] | exact fraction of two `Integer`s, from [[data-ratio:]] |

Fixed-size types such as `Int8` and `Word32` are on [[data-word-int:]],
complex numbers on [[data-complex:]] and fixed-point decimals on
[[data-fixed:]].

## Literals and conversions

A numeric literal has a polymorphic type. An integer literal such as `3` means
`fromInteger 3` and can be used at any `Num` type, and a literal with a
decimal point or exponent such as `2.5` means `fromRational (5 % 2)` and can be
used at any `Fractional` type. When nothing fixes the type, the *defaulting*
rules pick `Integer` for integer literals and `Double` for the rest.

```haskell
>>> :t 3
3 :: Num a => a
>>> :t 2.5
2.5 :: Fractional a => a
>>> 3 / 2
1.5
```

Haskell never converts between numeric types implicitly, so adding an `Int` to
a `Double` is a type error. Conversions are explicit function calls:

| from | to | use |
|---|---|---|
| any integral type | any numeric type | [[fromIntegral]] |
| any real type | any fractional type | [[realToFrac]] |
| any fractional type | any integral type | [[truncate]], [[round]], [[ceiling]], [[floor]] |
| any integral type | `Integer` | [[toInteger]] |
| any real type | `Rational` | [[toRational]] |

```haskell
>>> (3 :: Int) + (2.5 :: Double)
error: Couldn't match expected type 'Int' with actual type 'Double'
>>> fromIntegral (length [1, 2, 3]) / 2
1.5
```

## The class hierarchy

| class | superclasses | adds | main instances |
|---|---|---|---|
| [[Num]] | | `+`, `-`, `*`, `negate`, `abs`, `signum`, `fromInteger` | all numeric types |
| [[Real]] | `Num`, `Ord` | `toRational` | all except `Complex` |
| [[Integral]] | `Real`, `Enum` | `div`, `mod`, `quot`, `rem`, `toInteger` | `Int`, `Integer`, `Word` |
| [[Fractional]] | `Num` | `/`, `recip`, `fromRational` | `Double`, `Float`, `Rational` |
| [[Floating]] | `Fractional` | `pi`, `exp`, `log`, `sqrt`, trigonometry | `Double`, `Float` |
| [[RealFrac]] | `Real`, `Fractional` | `truncate`, `round`, `ceiling`, `floor` | `Double`, `Float`, `Rational` |
| [[RealFloat]] | `RealFrac`, `Floating` | access to the floating-point representation | `Double`, `Float` |

Exponentiation is split across three operators because the classes differ.
[[^]] takes a non-negative integral exponent and works for any `Num`, [[^^]]
allows a negative integral exponent for `Fractional` types, and [[**]] takes a
floating-point exponent.

## Types

@type Int
data Int

Represents a fixed-width signed integer, 64 bits wide on 64-bit platforms.

`Int` is the default choice for counts and indices, and functions such as
`length` and `!!` use it. Arithmetic wraps around on overflow without any
error, as in C. The Haskell report only guarantees a range of at least
-2^29 to 2^29 - 1, so code that depends on the width should use `Int64` from
[[data-word-int:]].

```haskell
>>> maxBound :: Int
9223372036854775807
>>> maxBound + 1 :: Int
-9223372036854775808
>>> 2 ^ 64 :: Int
0
```

Use [[Integer]] when overflow would be a bug.

see: Integer, Word, data-word-int:Int64

@type Integer
data Integer

Represents an arbitrary-precision signed integer.

`Integer` grows as needed and never overflows. Small values are stored
unboxed in a machine word and large ones use GMP, so it is only a little
slower than `Int` for small numbers. It is the default type of integer
literals when no other type is fixed.

```haskell
>>> 2 ^ 64 :: Integer
18446744073709551616
>>> product [1 .. 25]
15511210043330985984000000
>>> fromInteger (2 ^ 64 + 5) :: Int
5
```

Converting an `Integer` to a fixed-width type with [[fromInteger]] or
[[fromIntegral]] keeps only the low bits.

see: Int

@type Word
data Word

Represents a fixed-width unsigned integer, the same width as [[Int]].

Arithmetic on `Word` is modulo 2^n, so subtracting below zero wraps around
to a large positive number.

```haskell
>>> maxBound :: Word
18446744073709551615
>>> (0 :: Word) - 1
18446744073709551615
>>> fromIntegral (-1 :: Int) :: Word
18446744073709551615
```

see: Int, data-word-int:

@type Double
data Double

Represents an IEEE 754 double-precision (64-bit) floating-point number.

`Double` is the default type of fractional literals. It includes the special
values positive and negative infinity, negative zero and NaN, and division by
zero produces one of these instead of throwing. `show` prints a `Double` with
the fewest digits that read back as the same value.

```haskell
>>> 0.1 + 0.2 :: Double
0.30000000000000004
>>> 1 / 0 :: Double
Infinity
>>> 0 / 0 :: Double
NaN
>>> 1e7 :: Double
1.0e7
```

NaN is not equal to itself, which breaks the laws of `Eq` and `Ord`. Sorting
a list that contains NaN, or using NaN as a `Map` key, gives unspecified
results.

```haskell
>>> let nan = 0 / 0 :: Double
>>> nan == nan
False
>>> (max nan 1, max 1 nan)
(NaN,1.0)
```

see: Float, isNaN, numeric-module:showFFloat

@type Float
data Float

Represents an IEEE 754 single-precision (32-bit) floating-point number.

`Float` has about 7 significant decimal digits, against about 16 for
[[Double]]. It saves memory in large unboxed arrays, but `Double` is the usual
choice and is no slower on modern hardware.

```haskell
>>> pi :: Float
3.1415927
>>> 0.1 + 0.2 :: Float
0.3
>>> realToFrac (0.1 :: Float) :: Double
0.10000000149011612
```

see: Double

@type Rational
type Rational = Ratio Integer

Represents an exact fraction, as a numerator and denominator of type `Integer`.

`Rational` values are kept in lowest terms with a positive denominator, and
`show` prints them with the `%` operator from [[data-ratio:]]. Arithmetic is
exact, so `Rational` is a good choice when rounding errors matter more than
speed. [[toRational]] converts any real number to a `Rational`, and
[[fromRational]] converts back.

```haskell
>>> toRational 0.75
3 % 4
>>> (1 / 3 + 1 / 6) :: Rational
1 % 2
>>> toRational (0.1 :: Double)
3602879701896397 % 36028797018963968
```

The last example shows that `0.1` cannot be represented exactly as a `Double`.

see: data-ratio:Ratio, data-ratio:%

## Num

@class Num
class Num a

Types that support addition, subtraction, multiplication and conversion from integer literals.

The minimal definition is [[+]], [[*]], [[abs]], [[signum]],
[[fromInteger]], and one of [[negate]] or [[-]]. The class has no superclass,
so a `Num` type need not have `Eq` or `Show`. The Haskell report gives no
laws, but instances are expected to behave like a commutative ring for `+` and
`*`, and `abs x * signum x == x` should hold.

Instances in `base` cover `Int`, `Integer`, `Word`, `Double`, `Float`, the
types in [[data-word-int:]], `Ratio`, `Complex` and `Fixed`. Wrapper types
such as `Sum`, `Product`, `Identity` and `Const` also have instances.

```haskell
newtype Money = Money Integer
  deriving (Show, Eq, Ord, Num)

>>> Money 3 + 4
Money 7
>>> sum [Money 1, Money 2]
Money 3
```

@method +
(+) :: Num a => a -> a -> a

Returns the sum of two numbers.

`+` is `infixl 6`. On fixed-width types it wraps around on overflow.

```haskell
>>> 2 + 3
5
>>> 0.1 + 0.2
0.30000000000000004
>>> maxBound + 1 :: Int
-9223372036854775808
```

see: -, *

@method -
(-) :: Num a => a -> a -> a

Returns the difference of two numbers, the second subtracted from the first.

`-` is `infixl 6`. A minus sign in front of an expression is negation and
means [[negate]], so `-x` is `negate x`. That makes `(- 1)` a negative number
and not a section that subtracts 1, which is why [[subtract]] exists. Negative
arguments usually need parentheses, as in `f (-1)`.

```haskell
>>> 10 - 3
7
>>> map (subtract 1) [1, 2, 3]
[0,1,2]
>>> (0 :: Word) - 1
18446744073709551615
>>> abs -3
error: No instance for (Num (a -> a)), because this parses as abs - 3
```

The `LexicalNegation` extension changes these rules so that `-x` without a
space is always negation and `(- 1)` is a section.

see: subtract, negate

@method *
(*) :: Num a => a -> a -> a

Returns the product of two numbers.

`*` is `infixl 7`, so it binds more tightly than `+` and `-`.

```haskell
>>> 6 * 7
42
>>> 2 + 3 * 4
14
>>> 2 ^ 62 * 4 :: Int
0
```

see: +, ^

@method negate
negate :: Num a => a -> a

Returns the number with its sign reversed.

Prefix minus is syntax for `negate`. For `Int`, `negate minBound` is
`minBound` because the positive value does not fit. For floating-point types,
`negate 0` is negative zero.

```haskell
>>> negate 5
-5
>>> negate (-2.5)
2.5
>>> negate (minBound :: Int)
-9223372036854775808
>>> negate 0 :: Double
-0.0
```

see: -, abs

@method abs
abs :: Num a => a -> a

Returns the absolute value of a number.

For `Int`, `abs minBound` is still `minBound`, which is negative. For `Word`
and the other unsigned types `abs` is the identity. For [[data-complex:]]
numbers it returns the magnitude as a complex number with zero imaginary part.

```haskell
>>> abs (-3)
3
>>> abs (-0.0) :: Double
0.0
>>> abs (minBound :: Int)
-9223372036854775808
```

see: signum, negate

@method signum
signum :: Num a => a -> a

Returns -1, 0 or 1 according to the sign of the number, in the same type.

For floating-point numbers the result is `-1.0`, `0.0` or `1.0`, negative zero
gives `-0.0`, and NaN gives NaN.

```haskell
>>> signum (-2.5)
-1.0
>>> signum 0
0
>>> signum 42
1
>>> signum (0 / 0 :: Double)
NaN
```

see: abs

@method fromInteger
fromInteger :: Num a => Integer -> a

Converts an `Integer` to any numeric type.

Every integer literal in source code is a call to `fromInteger`, which is
why literals are polymorphic. For fixed-width types the conversion keeps the
low bits, so an out-of-range value wraps around silently. GHC warns about
out-of-range literals at compile time, but not about computed values.

```haskell
>>> fromInteger 7 :: Double
7.0
>>> fromInteger (2 ^ 64 + 5) :: Int
5
>>> fromInteger 300 :: Word
300
```

Code usually calls [[fromIntegral]] instead, which accepts any integral type.

see: fromIntegral, toInteger

## Real

@class Real
class (Num a, Ord a) => Real a

Numeric types whose values can be converted exactly to a `Rational`.

The only method is [[toRational]]. Every standard numeric type except
`Complex` is an instance. The class is mostly used as a constraint for
[[realToFrac]] and for functions in [[data-fixed:]] such as `mod'`.

```haskell
average :: Real a => [a] -> Double
average xs = realToFrac (sum xs) / fromIntegral (length xs)

>>> average [1, 2, 3, 4 :: Int]
2.5
>>> average [0.5, 1.5 :: Float]
1.0
```

@method toRational
toRational :: Real a => a -> Rational

Converts a number to an exact `Rational`.

For floating-point values the result is the exact binary value, which is
often not the decimal number you wrote. Infinity and NaN have no rational
value and convert to very large numbers, so check them with [[isInfinite]]
and [[isNaN]] first.

```haskell
>>> toRational (3 :: Int)
3 % 1
>>> toRational 0.75
3 % 4
>>> toRational (0.1 :: Double)
3602879701896397 % 36028797018963968
```

see: fromRational, realToFrac, data-ratio:approxRational

## Integral

@class Integral
class (Real a, Enum a) => Integral a

Integer types, which support integer division and conversion to `Integer`.

The minimal definition is [[quotRem]] and [[toInteger]]. Instances in `base`
are `Int`, `Integer`, `Word`, `Natural` and the types in [[data-word-int:]].

There are two families of division. [[div]] and [[mod]] round the quotient
toward negative infinity, so `mod` has the sign of the divisor. [[quot]] and
[[rem]] round toward zero, so `rem` has the sign of the dividend. The results
differ only when exactly one operand is negative. `div` and `mod` match the
mathematical convention and Python's `//` and `%`, and `quot` and `rem` match
C and Java and are slightly faster.

```haskell
>>> (-7) `div` 2
-4
>>> (-7) `mod` 2
1
>>> (-7) `quot` 2
-3
>>> (-7) `rem` 2
-1
```

All four throw `DivideByZero` when the divisor is zero, and for signed
fixed-width types `minBound` divided by `-1` throws `Overflow`.

@method div
div :: Integral a => a -> a -> a
alias: mod

Divides two integers and rounds the quotient toward negative infinity. `mod` returns the matching remainder.

Both are `infixl 7` and are usually written in backticks. For a non-zero
divisor *y*, ``(x `div` y) * y + (x `mod` y) == x``, and ``x `mod` y`` is zero or
has the same sign as *y*. That makes `mod` the right choice for wrapping an
index into a range, because the result is never negative for a positive
divisor.

```haskell
>>> 7 `div` 2
3
>>> (-7) `div` 2
-4
>>> (-7) `mod` 3
2
>>> 7 `mod` (-2)
-1
>>> 7 `div` 0
*** Exception: divide by zero
```

see: quot, divMod, data-fixed:mod'

@method quot
quot :: Integral a => a -> a -> a
alias: rem

Divides two integers and truncates the quotient toward zero. `rem` returns the matching remainder.

Both are `infixl 7`. For a non-zero divisor *y*,
``(x `quot` y) * y + (x `rem` y) == x``, and ``x `rem` y`` is zero or has the
same sign as *x*. These are the semantics of `/` and `%` on integers in C,
Java and Rust. They are a little faster than [[div]] and [[mod]] because they
map directly to the machine instruction.

```haskell
>>> 7 `quot` 2
3
>>> (-7) `quot` 2
-3
>>> (-7) `rem` 3
-1
>>> minBound `quot` (-1 :: Int)
*** Exception: arithmetic overflow
```

see: div, quotRem

@method divMod
divMod :: Integral a => a -> a -> (a, a)
alias: quotRem

Returns the results of `div` and `mod` as a pair. `quotRem` returns the results of `quot` and `rem`.

Computing both at once costs about the same as computing one, so use these
when you need the quotient and the remainder.

```haskell
>>> divMod (-7) 2
(-4,1)
>>> quotRem (-7) 2
(-3,-1)
>>> 125 `divMod` 60
(2,5)
```

see: div, quot

@method toInteger
toInteger :: Integral a => a -> Integer

Converts any integral value to an `Integer`.

The conversion is exact and cannot overflow.

```haskell
>>> toInteger (maxBound :: Int)
9223372036854775807
>>> toInteger (maxBound :: Int) + 1
9223372036854775808
>>> toInteger (maxBound :: Word)
18446744073709551615
```

see: fromInteger, fromIntegral

## Fractional

@class Fractional
class Num a => Fractional a

Numeric types that support division and conversion from fractional literals.

The minimal definition is [[fromRational]] and one of [[/]] or [[recip]].
Instances in `base` are `Double`, `Float`, `Ratio`, `Complex` and `Fixed`.
Integer types are not instances, so `/` on an `Int` is a type error. Use
[[div]] or convert with [[fromIntegral]] first.

```haskell
>>> 7 / 2
3.5
>>> (7 :: Int) / 2
error: No instance for (Fractional Int)
>>> fromIntegral (7 :: Int) / 2
3.5
```

@method /
(/) :: Fractional a => a -> a -> a

Returns the quotient of two fractional numbers.

`/` is `infixl 7`. On `Double` and `Float`, division by zero gives infinity or
NaN. On `Rational`, it throws an exception.

```haskell
>>> 1 / 4
0.25
>>> 1 / 0 :: Double
Infinity
>>> 1 / 3 :: Rational
1 % 3
>>> 1 / 0 :: Rational
*** Exception: Ratio has zero denominator
```

see: recip, div

@method recip
recip :: Fractional a => a -> a

Returns the reciprocal of a number, `1 / x`.

```haskell
>>> recip 4
0.25
>>> recip 3 :: Rational
1 % 3
>>> recip 0 :: Double
Infinity
```

see: /

@method fromRational
fromRational :: Fractional a => Rational -> a

Converts a `Rational` to any fractional type.

Every fractional literal such as `2.5` is a call to `fromRational`. For
floating-point types the result is rounded to the nearest representable
value.

```haskell
>>> fromRational (3 / 4) :: Double
0.75
>>> fromRational (1 / 3) :: Double
0.3333333333333333
>>> fromRational (1 / 3) :: Float
0.33333334
```

see: toRational, realToFrac

## Floating

@class Floating
class Fractional a => Floating a

Types that support the exponential, logarithmic and trigonometric functions.

The minimal definition is [[pi]], [[exp]], [[log]], [[sin]], [[cos]],
[[asin]], [[acos]], [[atan]], [[sinh]], [[cosh]], [[asinh]], [[acosh]] and
[[atanh]]. The other methods have default definitions, such as
`x ** y = exp (log x * y)` and `tan x = sin x / cos x`. Instances in `base`
are `Double`, `Float` and `Complex`.

The class also has the methods `log1p`, `expm1`, `log1pexp` and `log1mexp`,
which the Prelude does not export. They are documented on
[[numeric-module:]].

All the functions follow IEEE 754 on `Double` and `Float`, so a result
outside the domain is NaN and a result that overflows is infinity.

```haskell
>>> sqrt 2
1.4142135623730951
>>> log 0
-Infinity
>>> sqrt (-1)
NaN
```

@value pi
pi :: Floating a => a

Returns the ratio of a circle's circumference to its diameter, at the precision of the type.

```haskell
>>> pi :: Double
3.141592653589793
>>> pi :: Float
3.1415927
>>> 2 * pi * 1.5
9.42477796076938
```

@method exp
exp :: Floating a => a -> a

Returns *e* raised to the power of the argument.

```haskell
>>> exp 1
2.718281828459045
>>> exp 0
1.0
>>> exp 710 :: Double
Infinity
```

For `exp x - 1` with small *x*, `expm1` from [[numeric-module:]] is more
accurate.

see: log, numeric-module:expm1

@method log
log :: Floating a => a -> a

Returns the natural logarithm of a number.

`log 0` is negative infinity and the logarithm of a negative number is NaN.

```haskell
>>> log 10
2.302585092994046
>>> log 1
0.0
>>> log 0
-Infinity
>>> log (-1)
NaN
```

For `log (1 + x)` with small *x*, `log1p` from [[numeric-module:]] is more
accurate.

see: exp, logBase, numeric-module:log1p

@method sqrt
sqrt :: Floating a => a -> a

Returns the square root of a number.

The square root of a negative `Double` is NaN. For the square root of an
integer, convert it first and round the result, keeping in mind that a
`Double` represents integers exactly only up to 2^53.

```haskell
>>> sqrt 16
4.0
>>> sqrt 2
1.4142135623730951
>>> sqrt (-1)
NaN
>>> floor (sqrt (fromIntegral (50 :: Int)))
7
```

see: **

@method **
(**) :: Floating a => a -> a -> a

Raises a floating-point number to a floating-point power.

`**` is `infixr 8`, like [[^]] and [[^^]]. A negative base with a
non-integer exponent gives NaN, even when a real root exists.

```haskell
>>> 2 ** 10
1024.0
>>> 2 ** 0.5
1.4142135623730951
>>> (-8) ** (1 / 3)
NaN
>>> 2 ** 3 ** 2
512.0
```

For an integer exponent, [[^]] and [[^^]] are exact on exact types and faster.

see: ^, ^^, exp

@method logBase
logBase :: Floating a => a -> a -> a

Returns the logarithm of the second argument in the base given by the first.

`logBase b x` is `log x / log b`, so the result carries the rounding errors of
two logarithms and a division. Exact powers do not always give exact results.

```haskell
>>> logBase 2 1024
10.0
>>> logBase 10 1000
2.9999999999999996
>>> logBase 2 0.5
-1.0
```

For the number of digits of an integer, a loop with [[div]] is more reliable
than `floor (logBase 10 x)`.

see: log

@method sin
sin :: Floating a => a -> a
alias: cos, tan

Returns the sine of an angle in radians. `cos` returns the cosine and `tan` the tangent.

The results are as precise as the floating-point type allows, which means
values that are zero mathematically, such as `sin pi`, come out as very small
numbers.

```haskell
>>> sin 0
0.0
>>> cos pi
-1.0
>>> tan (pi / 4)
0.9999999999999999
>>> sin pi
1.2246467991473532e-16
```

see: asin, atan2

@method asin
asin :: Floating a => a -> a
alias: acos, atan

Returns the arcsine of a number in radians. `acos` returns the arccosine and `atan` the arctangent.

`asin` returns a value between -pi/2 and pi/2, `acos` between 0 and pi, and
`atan` between -pi/2 and pi/2. An argument outside [-1, 1] gives NaN for `asin`
and `acos`.

```haskell
>>> asin 1
1.5707963267948966
>>> acos 1
0.0
>>> atan 1
0.7853981633974483
>>> asin 2
NaN
```

To recover the angle of a point *(x, y)* in all four quadrants, use [[atan2]].

see: sin, atan2

@method sinh
sinh :: Floating a => a -> a
alias: cosh, tanh

Returns the hyperbolic sine of a number. `cosh` returns the hyperbolic cosine and `tanh` the hyperbolic tangent.

```haskell
>>> sinh 1
1.1752011936438014
>>> cosh 0
1.0
>>> tanh 1
0.7615941559557649
```

see: asinh

@method asinh
asinh :: Floating a => a -> a
alias: acosh, atanh

Returns the inverse hyperbolic sine of a number. `acosh` and `atanh` return the other inverse hyperbolic functions.

`acosh` is NaN for arguments below 1, and `atanh` is infinite at 1 and -1 and
NaN outside that range.

```haskell
>>> asinh 1
0.881373587019543
>>> acosh 1
0.0
>>> atanh 0.5
0.5493061443340549
>>> atanh 1
Infinity
```

see: sinh

## RealFrac

@class RealFrac
class (Real a, Fractional a) => RealFrac a

Fractional types that can be rounded to an integer.

The minimal definition is [[properFraction]], and the rounding functions
have defaults written with it. Instances in `base` are `Double`, `Float`,
`Ratio` and `Fixed`. Every method is polymorphic in the integral result type,
so the caller picks it, and it defaults to `Integer`.

| function | rounds | 2.5 | -2.5 |
|---|---|---|---|
| [[truncate]] | toward zero | 2 | -2 |
| [[round]] | to nearest, ties to even | 2 | -2 |
| [[ceiling]] | toward positive infinity | 3 | -2 |
| [[floor]] | toward negative infinity | 2 | -3 |

Converting infinity or NaN to an integer type gives a meaningless result
without any error, so check with [[isNaN]] and [[isInfinite]] first.

```haskell
>>> truncate (1 / 0 :: Double) :: Int
0
>>> round (0 / 0 :: Double) :: Int
0
```

@method properFraction
properFraction :: (RealFrac a, Integral b) => a -> (b, a)

Splits a number into its integer part and its fractional part.

The integer part is truncated toward zero, and the fractional part has the
same sign as the argument, so the two parts add up to the original number.

```haskell
>>> properFraction 3.75
(3,0.75)
>>> properFraction (-3.75)
(-3,-0.75)
>>> properFraction (7 / 2 :: Rational)
(3,1 % 2)
```

see: truncate, data-fixed:divMod'

@method truncate
truncate :: (RealFrac a, Integral b) => a -> b

Converts a number to an integer by dropping the fractional part, rounding toward zero.

This is what a cast from floating point to integer does in C and Java. When
the target type is fixed-width and the value is out of range, the result
wraps around.

```haskell
>>> truncate 3.75
3
>>> truncate (-3.75)
-3
>>> truncate 1e20 :: Int
7766279631452241920
```

see: round, floor, properFraction

@method round
round :: (RealFrac a, Integral b) => a -> b

Converts a number to the nearest integer, rounding a value exactly halfway between two integers to the even one.

This tie rule, known as banker's rounding, is the IEEE 754 default and avoids
a bias in sums of rounded numbers. It differs from the "round half away from
zero" behaviour of `Math.round` in JavaScript and `round` in C.

```haskell
>>> round 2.5
2
>>> round 3.5
4
>>> round (-2.5)
-2
>>> round 2.6
3
```

To round halves up, use `floor (x + 0.5)`.

see: truncate, floor, ceiling

@method ceiling
ceiling :: (RealFrac a, Integral b) => a -> b
alias: floor

Returns the smallest integer not less than the argument. `floor` returns the largest integer not greater than the argument.

`ceiling` rounds toward positive infinity and `floor` toward negative
infinity, so they differ from [[truncate]] on negative numbers.

```haskell
>>> ceiling 2.1
3
>>> ceiling (-0.5)
0
>>> floor 2.999
2
>>> floor (-2.1)
-3
```

see: truncate, round

## RealFloat

@class RealFloat
class (RealFrac a, Floating a) => RealFloat a

Floating-point types, with access to their binary representation and tests for special values.

The instances are `Double` and `Float`. The methods describe the format
([[floatRadix]], [[floatDigits]], [[floatRange]]), take a value apart and
rebuild it ([[decodeFloat]], [[encodeFloat]], [[exponent]], [[significand]],
[[scaleFloat]]), test for special values ([[isNaN]], [[isInfinite]],
[[isDenormalized]], [[isNegativeZero]], [[isIEEE]]), and compute [[atan2]].
The minimal definition includes all of these except `exponent`,
`significand`, `scaleFloat` and `atan2`.

```haskell
>>> floatDigits (1 :: Double)
53
>>> isNaN (0 / 0 :: Double)
True
>>> decodeFloat (1.5 :: Double)
(6755399441055744,-52)
```

@method floatRadix
floatRadix :: RealFloat a => a -> Integer
alias: floatDigits, floatRange

Returns the base of the floating-point representation. `floatDigits` returns the number of digits in the significand, and `floatRange` the exponent range.

The argument is only used for its type and is not evaluated. For both
`Double` and `Float` the radix is 2. `floatRange` gives the lowest and highest
exponents of normalized values in the convention of [[decodeFloat]] with a
significand between 0.5 and 1.

```haskell
>>> floatRadix (1 :: Double)
2
>>> floatDigits (undefined :: Double)
53
>>> floatDigits (1 :: Float)
24
>>> floatRange (1 :: Double)
(-1021,1024)
```

see: decodeFloat

@method decodeFloat
decodeFloat :: RealFloat a => a -> (Integer, Int)

Splits a floating-point number into an integer significand *m* and an exponent *e* such that the value is *m* × 2^*e*.

For a non-zero finite value, the significand has exactly [[floatDigits]]
binary digits. `decodeFloat 0` is `(0, 0)`. The result for infinity and NaN is
not meaningful.

```haskell
>>> decodeFloat (1.5 :: Double)
(6755399441055744,-52)
>>> decodeFloat (0 :: Double)
(0,0)
>>> uncurry encodeFloat (decodeFloat (0.1 :: Double)) :: Double
0.1
```

see: encodeFloat, exponent

@method encodeFloat
encodeFloat :: RealFloat a => Integer -> Int -> a

Builds the floating-point number *m* × 2^*e* from a significand *m* and an exponent *e*.

The result is rounded if *m* has more digits than the type can hold, and it
is infinity or zero if the value is out of range.

```haskell
>>> encodeFloat 3 4 :: Double
48.0
>>> encodeFloat 1 (-1074) :: Double
5.0e-324
>>> encodeFloat 1 1024 :: Double
Infinity
```

see: decodeFloat, scaleFloat

@method exponent
exponent :: RealFloat a => a -> Int
alias: significand

Returns the exponent of a number in base 2. `significand` returns the mantissa, scaled to an absolute value between 0.5 and 1.

For a non-zero value *x*, `significand x * 2 ^^ exponent x == x`. Both
functions return 0 for zero.

```haskell
>>> exponent (8 :: Double)
4
>>> significand (8 :: Double)
0.5
>>> significand (-12 :: Double)
-0.75
>>> exponent (0 :: Double)
0
```

see: decodeFloat, scaleFloat

@method scaleFloat
scaleFloat :: RealFloat a => Int -> a -> a

Multiplies a floating-point number by 2 raised to an integer power.

The operation adjusts the exponent and does not round, unless the result
overflows to infinity or underflows into the denormalized range.

```haskell
>>> scaleFloat 3 (1.5 :: Double)
12.0
>>> scaleFloat (-1) (3 :: Double)
1.5
>>> scaleFloat 1024 (1 :: Double)
Infinity
```

see: encodeFloat, exponent

@method isNaN
isNaN :: RealFloat a => a -> Bool
alias: isInfinite

Returns `True` if the argument is NaN. `isInfinite` returns `True` if it is positive or negative infinity.

Because NaN is not equal to itself, `x == 0 / 0` is always `False`, and
`isNaN` is the only reliable test.

```haskell
>>> isNaN (0 / 0 :: Double)
True
>>> isNaN (sqrt (-1) :: Double)
True
>>> isInfinite (1e308 * 10 :: Double)
True
>>> isInfinite (1e308 :: Double)
False
```

see: isNegativeZero, isDenormalized

@method isDenormalized
isDenormalized :: RealFloat a => a -> Bool

Returns `True` if the argument is a denormalized (subnormal) number.

Denormalized numbers are the values too close to zero to have a full-precision
significand. Arithmetic on them can be much slower on some processors.

```haskell
>>> isDenormalized (1e-310 :: Double)
True
>>> isDenormalized (1 :: Double)
False
>>> isDenormalized (5e-324 :: Double)
True
```

see: isNaN

@method isNegativeZero
isNegativeZero :: RealFloat a => a -> Bool

Returns `True` if the argument is negative zero.

Negative zero compares equal to zero with `==`, so this is the only way to
tell them apart. It appears as the result of operations such as `negate 0` or
a negative number that underflows.

```haskell
>>> isNegativeZero (-0.0 :: Double)
True
>>> (-0.0) == (0.0 :: Double)
True
>>> isNegativeZero (0 :: Double)
False
```

see: isNaN

@method isIEEE
isIEEE :: RealFloat a => a -> Bool

Returns `True` if the type follows the IEEE 754 standard.

The argument is only used for its type. The result is `True` for `Double`
and `Float` on every platform GHC supports.

```haskell
>>> isIEEE (1 :: Double)
True
>>> isIEEE (undefined :: Float)
True
```

see: floatRadix

@method atan2
atan2 :: RealFloat a => a -> a -> a

Returns the angle in radians between the positive x-axis and the point given as *y*, then *x*.

`atan2 y x` takes the signs of both arguments into account and returns a
value between -pi and pi, where `atan (y / x)` only covers half the circle.
The sign of zero matters, so `atan2 0 (-1)` is pi and `atan2 (-0.0) (-1)` is
-pi.

```haskell
>>> atan2 1 1
0.7853981633974483
>>> atan2 1 (-1)
2.356194490192345
>>> atan (1 / (-1))
-0.7853981633974483
>>> atan2 (-0.0) (-1)
-3.141592653589793
```

see: atan, data-complex:phase

## Conversion and arithmetic functions

@fn fromIntegral
fromIntegral :: (Integral a, Num b) => a -> b

Converts an integral value to any numeric type.

`fromIntegral` is `fromInteger . toInteger`, and GHC rewrites it to a direct
conversion for the common pairs of types. It is the usual way to use an
`Int` from `length` in floating-point arithmetic. When the target is a
narrower fixed-width type, the value wraps around silently.

```haskell
>>> fromIntegral (length "abc") / 2
1.5
>>> fromIntegral (-1 :: Int) :: Word
18446744073709551615
>>> fromIntegral (2 ^ 53 + 1 :: Integer) :: Double
9.007199254740992e15
```

The last example shows a loss of precision, because a `Double` cannot
represent every integer above 2^53.

see: realToFrac, fromInteger, toInteger

@fn realToFrac
realToFrac :: (Real a, Fractional b) => a -> b

Converts a real number to any fractional type, through `Rational`.

The general definition is `fromRational . toRational`, and GHC rewrites
conversions between `Double` and `Float` to a direct machine conversion when
optimizing. Without optimization, as in GHCi, special values do not survive
the trip through `Rational`, so NaN and infinity can come out as other
values.

```haskell
>>> realToFrac (1.5 :: Float) :: Double
1.5
>>> realToFrac (3 :: Int) :: Double
3.0
>>> realToFrac (0 / 0 :: Double) :: Double
-Infinity
```

For conversions between `Double` and `Float` that must keep special values,
use `float2Double` and `double2Float` from `GHC.Float`.

see: fromIntegral, toRational

@fn gcd
gcd :: Integral a => a -> a -> a
alias: lcm

Returns the greatest common divisor of two integers. `lcm` returns the least common multiple.

Both results are non-negative. `gcd 0 0` is 0, and `lcm` is 0 if either
argument is 0. For fixed-width types, `gcd minBound 0` cannot be made
positive and returns `minBound`.

```haskell
>>> gcd 12 18
6
>>> gcd (-4) 6
2
>>> gcd 0 0
0
>>> lcm 4 6
12
>>> lcm 0 5
0
```

@fn ^
(^) :: (Num a, Integral b) => a -> b -> a

Raises a number to a non-negative integral power.

`^` is `infixr 8` and uses repeated squaring, so it takes *O(log n)*
multiplications. It works for any `Num` type, including `Integer`, where the
result is exact. A negative exponent throws an exception. Use [[^^]] for
negative exponents on fractional types.

```haskell
>>> 2 ^ 10
1024
>>> 2 ^ 100
1267650600228229401496703205376
>>> 1.5 ^ 2
2.25
>>> 2 ^ (-1)
*** Exception: Negative exponent
```

The type of the exponent is independent of the base, so with no other
constraint it defaults to `Integer`, and `-Wall` warns about the defaulting.

see: ^^, **

@fn ^^
(^^) :: (Fractional a, Integral b) => a -> b -> a

Raises a fractional number to an integral power, which may be negative.

`^^` is `infixr 8`. `x ^^ (-n)` is `recip (x ^ n)`.

```haskell
>>> 2 ^^ (-3)
0.125
>>> 10 ^^ (-2) :: Double
1.0e-2
>>> (2 / 3 :: Rational) ^^ (-2)
9 % 4
```

see: ^, **

@fn even
even :: Integral a => a -> Bool
alias: odd

Returns `True` if the integer is even. `odd` returns `True` if it is odd.

Both work for negative numbers.

```haskell
>>> even 0
True
>>> even (-2)
True
>>> odd 7
True
>>> filter odd [1 .. 10]
[1,3,5,7,9]
```

@fn subtract
subtract :: Num a => a -> a -> a

Subtracts the first argument from the second.

`subtract x y` is `y - x`. It exists because `(- x)` is negation and not a
section, so `subtract 1` is the way to write "minus one" as a function.

```haskell
>>> subtract 3 10
7
>>> map (subtract 1) [1, 2, 3]
[0,1,2]
>>> map (+ (-1)) [1, 2, 3]
[0,1,2]
```

see: -
