---
title: Numeric
summary: Showing and reading numbers in other bases and formats, and extra floating-point functions.
group: Numbers
order: 4
module: Numeric
imports: import Numeric; import Data.Char (intToDigit, digitToInt)
links: numeric, text-show, text-read
---

The `Numeric` module converts numbers to and from strings in forms that
`show` and `read` do not cover. It has functions for hexadecimal, octal and
binary integers, for fixed-point and scientific floating-point notation with
a chosen number of decimals, and for parsing those forms back. It also
exports the `Floating` class with four extra methods for accurate logarithms
and exponentials near zero. The module is usually imported unqualified, with
an import list:

```haskell no-test
import Numeric (showHex, showFFloat)
```

The `show` functions return a `ShowS`, which is a function `String -> String`
that prepends its output to the string it is given. Apply it to `""` to get
the string on its own, or compose several with `.` to build a longer string
without repeated `++`. `ShowS` is documented on [[text-show:]].

```haskell
>>> showHex 255 ""
"ff"
>>> showFFloat (Just 2) 3.14159 ""
"3.14"
>>> (showString "0x" . showHex 48879) ""
"0xbeef"
```

The `read` functions are `ReadS` parsers. Each returns a list of pairs of a
parsed value and the remaining input, and the list is empty when the input
does not start with a number. They do not skip leading whitespace and do not
accept a sign, unless wrapped in [[readSigned]].

```haskell
>>> readHex "ff rest" :: [(Int, String)]
[(255," rest")]
>>> readHex "xyz" :: [(Int, String)]
[]
```

## Showing integers

@fn showHex
showHex :: Integral a => a -> ShowS
alias: showOct, showBin

Shows a non-negative integer in hexadecimal. `showOct` uses octal and `showBin` binary.

Hexadecimal digits are lowercase and no prefix such as `0x` is added. A
negative argument throws an exception, so convert signed values to an
unsigned type first if you want their two's complement form. `showBin` was
added in base-4.16.

```haskell
>>> showHex 255 ""
"ff"
>>> showOct 8 ""
"10"
>>> showBin 5 ""
"101"
>>> showHex (fromIntegral (-1 :: Int) :: Word) ""
"ffffffffffffffff"
>>> showHex (-1) ""
"*** Exception: Numeric.showIntAtBase: applied to negative number -1
```

For zero-padded output, `printf "%08x"` from [[text-printf:]] is shorter.

see: showIntAtBase, readHex, text-printf:printf

@fn showInt
showInt :: Integral a => a -> ShowS

Shows a non-negative integer in decimal.

It differs from `shows` in that it throws an exception for a negative
argument. Use [[showSigned]] to handle the sign.

```haskell
>>> showInt 42 ""
"42"
>>> showInt (2 ^ 70) ""
"1180591620717411303424"
>>> showInt (-42) ""
"*** Exception: Numeric.showInt: can't show negative numbers
```

see: showSigned, showHex

@fn showIntAtBase
showIntAtBase :: Integral a => a -> (Int -> Char) -> a -> ShowS

Shows a non-negative integer in any base greater than 1, using a function to turn each digit into a character.

`showIntAtBase base toChar n` calls *toChar* with each digit value from 0 to
`base - 1`. [[data-char:intToDigit]] covers bases up to 16. A negative
number or a base below 2 throws an exception.

```haskell
>>> showIntAtBase 2 intToDigit 10 ""
"1010"
>>> showIntAtBase 36 (\d -> (['0' .. '9'] ++ ['a' .. 'z']) !! d) 1000 ""
"rs"
>>> showIntAtBase 1 intToDigit 10 ""
"*** Exception: Numeric.showIntAtBase: applied to unsupported base 1
```

see: showHex, readInt

@fn showSigned
showSigned :: Real a => (a -> ShowS) -> Int -> a -> ShowS

Shows a possibly negative number with a function that handles only non-negative numbers, adding a minus sign and parentheses as needed.

`showSigned showPos prec x` writes a minus sign for a negative *x* and uses
*showPos* for the absolute value. The *prec* argument is the precedence of
the surrounding context, as in `showsPrec`. When it is greater than 6, a
negative result is wrapped in parentheses.

```haskell
>>> showSigned showInt 0 (-5) ""
"-5"
>>> showSigned showInt 7 (-5) ""
"(-5)"
>>> showSigned showFloat 0 (-2.5) ""
"-2.5"
>>> showSigned (showIntAtBase 2 intToDigit) 0 (-10) ""
"-1010"
```

see: showInt, text-show:showsPrec

## Showing floating-point numbers

The functions that take a `Maybe Int` use it as the number of digits after the
decimal point. `Nothing` means as many digits as needed to represent the
value exactly, as `show` does. Rounding to the requested number of digits
uses the exact decimal expansion and rounds a tie to the even digit.

| function | format | `1234.5` with `Just 2` |
|---|---|---|
| [[showFFloat]] | fixed-point | `1234.50` |
| [[showEFloat]] | scientific | `1.23e3` |
| [[showGFloat]] | fixed-point for 0.1 ≤ *x* < 10^7, otherwise scientific | `1234.50` |

@fn showFFloat
showFFloat :: RealFloat a => Maybe Int -> a -> ShowS

Shows a floating-point number in fixed-point notation, with an optional number of decimal places.

Large numbers are written out in full, with no exponent. Infinity and NaN are
shown as `Infinity`, `-Infinity` and `NaN`.

```haskell
>>> showFFloat (Just 2) 3.14159 ""
"3.14"
>>> showFFloat Nothing 1.0e-2 ""
"0.01"
>>> showFFloat (Just 0) 2.5 ""
"2"
>>> showFFloat (Just 2) 1e21 ""
"1000000000000000000000.00"
>>> showFFloat (Just 2) (0 / 0) ""
"NaN"
```

`showFFloat` handles only the digits. For thousands separators or padding,
build the string yourself or use `printf "%10.2f"` from [[text-printf:]].

see: showFFloatAlt, showEFloat, showGFloat

@fn showEFloat
showEFloat :: RealFloat a => Maybe Int -> a -> ShowS

Shows a floating-point number in scientific notation, with an optional number of decimal places in the significand.

The exponent is written after `e` with no plus sign or padding. With
`Just 0` the decimal point is left out.

```haskell
>>> showEFloat (Just 2) 1234.5 ""
"1.23e3"
>>> showEFloat Nothing 1234.5 ""
"1.2345e3"
>>> showEFloat (Just 0) 1234.5 ""
"1e3"
>>> showEFloat (Just 3) 0.000123 ""
"1.230e-4"
```

see: showFFloat, showGFloat

@fn showGFloat
showGFloat :: RealFloat a => Maybe Int -> a -> ShowS

Shows a floating-point number in fixed-point notation if it is at least 0.1 and less than 10^7, and in scientific notation otherwise.

The range is the same one `show` uses for `Double`, but the number of decimal
places can be chosen.

```haskell
>>> showGFloat (Just 2) 1234.5 ""
"1234.50"
>>> showGFloat (Just 2) 0.05 ""
"5.00e-2"
>>> showGFloat (Just 2) 1e7 ""
"1.00e7"
```

see: showGFloatAlt, showFFloat, showEFloat

@fn showFFloatAlt
showFFloatAlt :: RealFloat a => Maybe Int -> a -> ShowS
alias: showGFloatAlt

Shows a floating-point number like `showFFloat`, but always includes a decimal point. `showGFloatAlt` is the same variant of `showGFloat`.

The two functions differ from the plain versions only when the requested
number of decimal places is `Just 0`, where they write `2.` instead of `2`.
This matches the `#` flag of C's `printf`.

```haskell
>>> showFFloatAlt (Just 0) 2.5 ""
"2."
>>> showFFloat (Just 0) 2.5 ""
"2"
>>> showGFloatAlt (Just 0) 5 ""
"5."
>>> showFFloatAlt (Just 1) 2.5 ""
"2.5"
```

see: showFFloat, showGFloat

@fn showHFloat
showHFloat :: RealFloat a => a -> ShowS

Shows a floating-point number in hexadecimal notation, as in C99 and Java.

The output is exact, so it is useful for checking the exact bits of a value.
The format is `0x`, a hexadecimal significand, `p` and a decimal exponent of
2.

```haskell
>>> showHFloat (1 :: Double) ""
"0x1p0"
>>> showHFloat (0.1 :: Double) ""
"0x1.999999999999ap-4"
>>> showHFloat (-0.5 :: Double) ""
"-0x1p-1"
```

see: showFloat, numeric:decodeFloat

@fn showFloat
showFloat :: RealFloat a => a -> ShowS

Shows a floating-point number in the same format as `show`, but without parentheses around a negative number.

The result uses the shortest digits that read back as the same value, with
scientific notation outside the range 0.1 to 10^7.

```haskell
>>> showFloat 1.5 ""
"1.5"
>>> showFloat 1e-4 ""
"1.0e-4"
>>> showFloat (-2) ""
"-2.0"
```

see: showGFloat, floatToDigits

@fn floatToDigits
floatToDigits :: RealFloat a => Integer -> a -> ([Int], Int)

Returns the shortest list of digits in a base that represents a non-negative floating-point number exactly, together with an exponent.

`floatToDigits base x` returns `([d1, d2, ..., dn], e)` such that *x* is
`0.d1d2...dn × base^e` and the digits read back as the same value. This is
the algorithm `show` uses. The argument must not be negative.

```haskell
>>> floatToDigits 10 (3.14 :: Double)
([3,1,4],1)
>>> floatToDigits 10 (0.01 :: Double)
([1],-1)
>>> floatToDigits 2 (0.75 :: Double)
([1,1],0)
>>> floatToDigits 10 (0 :: Double)
([0],0)
```

see: showFloat

## Reading numbers

@fn readHex
readHex :: (Eq a, Num a) => ReadS a
alias: readOct, readDec, readBin

Parses an unsigned integer in hexadecimal. `readOct` parses octal, `readDec` decimal and `readBin` binary.

The parser reads as many digits as it can and returns the rest of the input.
Hexadecimal digits may be upper or lower case. A `0x` prefix, a sign or
leading whitespace makes the parse fail. `readBin` was added in base-4.16.

```haskell
>>> readHex "FFzz" :: [(Int, String)]
[(255,"zz")]
>>> readOct "777" :: [(Int, String)]
[(511,"")]
>>> readDec "123abc" :: [(Int, String)]
[(123,"abc")]
>>> readBin "1011" :: [(Int, String)]
[(11,"")]
>>> readDec "-5" :: [(Int, String)]
[]
```

see: readSigned, showHex

@fn readInt
readInt :: Num a => a -> (Char -> Bool) -> (Char -> Int) -> ReadS a

Parses an unsigned integer in any base, given the base, a test for digit characters and a function from a digit to its value.

`readInt base isDigit valueOf` reads the longest run of characters that pass
*isDigit*. It fails if there is none.

```haskell
>>> readInt 2 (`elem` "01") digitToInt "1101" :: [(Int, String)]
[(13,"")]
>>> readInt 3 (`elem` "012") digitToInt "21x" :: [(Integer, String)]
[(7,"x")]
>>> readInt 2 (`elem` "01") digitToInt "x" :: [(Int, String)]
[]
```

see: readHex, showIntAtBase

@fn readFloat
readFloat :: RealFrac a => ReadS a

Parses an unsigned decimal number with an optional fractional part and exponent.

The result type can be any `RealFrac` type, including `Rational`, which reads
the decimal exactly. The number must start with a digit, and a sign is not
accepted.

```haskell
>>> readFloat "3.25e2xyz" :: [(Double, String)]
[(325.0,"xyz")]
>>> readFloat "0.1" :: [(Rational, String)]
[(1 % 10,"")]
>>> readFloat ".5" :: [(Double, String)]
[]
>>> readFloat "-1.5" :: [(Double, String)]
[]
```

see: readSigned, fromRat

@fn readSigned
readSigned :: Real a => ReadS a -> ReadS a

Extends a parser for unsigned numbers to accept a leading minus sign, surrounding parentheses and leading whitespace.

The input is split into tokens with the Haskell lexer, so `readSigned`
accepts the forms that `show` produces for negative numbers, such as `(-5)`.

```haskell
>>> readSigned readDec "-5 rest" :: [(Int, String)]
[(-5," rest")]
>>> readSigned readDec "(-5)" :: [(Int, String)]
[(-5,"")]
>>> readSigned readFloat "  -1.5" :: [(Double, String)]
[(-1.5,"")]
```

see: readDec, readFloat, showSigned

@fn lexDigits
lexDigits :: ReadS String

Parses a non-empty run of decimal digits and returns it as a string.

```haskell
>>> lexDigits "123abc"
[("123","abc")]
>>> lexDigits "abc"
[]
>>> lexDigits "  12"
[]
```

see: readDec

@fn fromRat
fromRat :: RealFloat a => Rational -> a

Converts a `Rational` to the nearest floating-point value.

The result is the same as [[numeric:fromRational]] gives for `Double` and
`Float`, which use a faster algorithm. `fromRat` works for any `RealFloat`
type.

```haskell
>>> fromRat (1 / 3) :: Double
0.3333333333333333
>>> fromRat (1 / 3) :: Float
0.33333334
>>> fromRat (7 / 2) :: Double
3.5
```

see: numeric:fromRational

## Accurate logarithms and exponentials

These four functions are methods of [[numeric:Floating]] that the Prelude
does not export. Their defaults are the naive formulas, and the `Double` and
`Float` instances call the C library versions, which keep full precision for
arguments where the naive formula loses it.

@method log1p
log1p :: Floating a => a -> a

Returns `log (1 + x)`, accurately for *x* close to zero.

When *x* is tiny, `1 + x` rounds to 1 and `log` then returns 0, but
`log1p` keeps the precision.

```haskell
>>> log1p 1e-20 :: Double
1.0e-20
>>> log (1 + 1e-20) :: Double
0.0
>>> log1p 1 :: Double
0.6931471805599453
```

see: expm1, numeric:log

@method expm1
expm1 :: Floating a => a -> a

Returns `exp x - 1`, accurately for *x* close to zero.

It is the inverse of [[log1p]], and is useful in compound interest and
similar formulas where *x* is a small rate.

```haskell
>>> expm1 1e-20 :: Double
1.0e-20
>>> exp 1e-20 - 1 :: Double
0.0
>>> expm1 0 :: Double
0.0
```

see: log1p, numeric:exp

@method log1pexp
log1pexp :: Floating a => a -> a

Returns `log (1 + exp x)` without overflowing for large *x*.

This is the softplus function used in machine learning. For large *x*,
`exp x` overflows to infinity, but the result is close to *x*.

```haskell
>>> log1pexp 1000 :: Double
1000.0
>>> log (1 + exp 1000) :: Double
Infinity
>>> log1pexp 0 :: Double
0.6931471805599453
```

see: log1mexp, log1p

@method log1mexp
log1mexp :: Floating a => a -> a

Returns `log (1 - exp x)` accurately, for *x* less than or equal to zero.

The argument must not be positive, because `1 - exp x` is then negative and
the result is NaN.

```haskell
>>> log1mexp (-1e-20) :: Double
-46.051701859880914
>>> log (1 - exp (-1e-20)) :: Double
-Infinity
>>> log1mexp 1 :: Double
NaN
```

see: log1pexp, expm1
