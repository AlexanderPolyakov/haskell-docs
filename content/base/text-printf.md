---
title: Text.Printf
summary: C-style formatted output with printf and hPrintf, and the classes for formatting your own types.
group: Text
order: 3
module: Text.Printf
imports: import Text.Printf; import System.IO
links: text-show
---

`Text.Printf` provides [[printf]], a version of C's `printf` that takes a
format string and any number of arguments. The same function can print to
standard output or return a `String`, depending on the type its result is
used at. The module is not in the Prelude and is usually imported
unqualified:

```haskell no-test
import Text.Printf (printf)
```

```haskell
>>> printf "%d items at %.2f each\n" (3 :: Int) (9.5 :: Double)
3 items at 9.50 each
>>> printf "%5s|%-5s|%05d\n" "ab" "cd" (42 :: Int)
   ab|cd   |00042
>>> printf "%d-%02d-%02d" (2026 :: Int) (1 :: Int) (9 :: Int) :: String
"2026-01-09"
```

The format string is not checked at compile time. A wrong conversion, a
missing argument or an extra argument compiles and throws an exception when
the output is produced, so `printf` is best kept for output whose format is
fixed and tested. Arguments need known types, because a bare literal such as
`3` would be ambiguous between `Int`, `Integer` and `Double`. In GHCi the
defaulting rules hide this, but in compiled code an unannotated literal
argument produces a warning or an error.

## Format specifications

A specification starts with `%`, followed by optional flags, a width, a
precision and a length modifier, and ends with a conversion character. `%%`
prints a single `%`.

| flag | effect |
|---|---|
| `-` | left-justify within the width |
| `0` | pad numbers with zeros instead of spaces |
| `+` | always print a sign for numbers |
| space | print a space in place of a `+` sign |
| `#` | alternate form: `0x`, `0X`, `0` or `0b` prefix for `x`, `X`, `o`, `b` |

The width and the precision are decimal numbers, or `*` to take them from an
`Int` argument. For floating point the precision is the number of digits after
the point, for integers the minimum number of digits, and for strings the
maximum number of characters.

| conversion | arguments | output |
|---|---|---|
| `d`, `i` | integral | signed decimal |
| `u` | integral | unsigned decimal; negative values are taken modulo 2^*n* |
| `x`, `X`, `o`, `b` | integral | hexadecimal, octal, binary |
| `e`, `E` | floating | exponent form, as `showEFloat` |
| `f`, `F` | floating | fixed-point form, as `showFFloat` |
| `g`, `G` | floating | `e` or `f` depending on the exponent |
| `c` | `Char`, or integral as a code point | one character |
| `s` | `String` | the string |
| `v` | any | the default conversion for the type: `d`, `g`, `c` or `s` |

The floating point conversions follow Haskell's `Numeric` functions, which
differ from C. Without a precision, `%f` prints all the significant digits
instead of six, and `%e` writes the exponent as `e3` instead of `e+03`.
Rounding to a precision uses round-half-even.

```haskell
>>> printf "%e %f\n" (1234.5 :: Double) (1/3 :: Double)
1.2345e3 0.3333333333333333
>>> printf "%x %X %o %#b\n" (255 :: Int) (255 :: Int) (8 :: Int) (5 :: Int)
ff FF 10 0b101
>>> printf "%+d|% d|%.3d\n" (5 :: Int) (5 :: Int) (5 :: Int)
+5| 5|005
>>> printf "%*d|%.3s|\n" (6 :: Int) (42 :: Int) "abcdef"
    42|abc|
>>> printf "%.0f %.0f\n" (2.5 :: Double) (3.5 :: Double)
2 4
```

The length modifiers `hh`, `h`, `l`, `ll` and `L` are accepted for
compatibility with C. They only matter for `%u`, `%x`, `%o` and `%b` on
negative numbers, where they set the width of the bit pattern.

```haskell
>>> printf "%x %hhx %hx %lx\n" (-1 :: Int) (-1 :: Int) (-1 :: Int) (-1 :: Int)
ffffffffffffffff ff ffff ffffffff
```

## Printing

@fn printf
printf :: PrintfType r => String -> r

Formats its arguments according to a format string, and either prints the result or returns it as a `String`.

The result type decides what happens. At type `IO ()` the text is written to
standard output, and at type `String` it is returned. Each argument must be an
instance of [[PrintfArg]], which covers `Int`, `Integer`, `Word`, the sized
integer types, `Double`, `Float`, `Char` and `String`. Other types, including
`Text`, have to be converted first, for example with `show` or `T.unpack`.

The format is interpreted when the output is demanded, and errors are thrown
as `ErrorCall` exceptions with a message that starts with `printf:`.

```haskell
>>> printf "%s has %d items\n" "cart" (3 :: Int)
cart has 3 items
>>> printf "%.1f%%\n" (99.5 :: Double)
99.5%
>>> let s = printf "%d/%d" (1 :: Int) (2 :: Int) :: String
>>> s
"1/2"
>>> length (printf "%d %d" (1 :: Int) :: String)
*** Exception: printf: argument list ended prematurely
>>> length (printf "%d" "x" :: String)
*** Exception: printf: bad formatting char 'd'
```

A type such as `Maybe Int` has no `PrintfArg` instance, so passing it is a
compile-time error.

```haskell
>>> printf "%s\n" (Just (1 :: Int))
error: No instance for (PrintfArg (Maybe Int))
```

see: hPrintf, PrintfArg, text-show:show

@fn hPrintf
hPrintf :: HPrintfType r => Handle -> String -> r

Formats its arguments like [[printf]] and writes the result to a handle.

The result type is always an `IO` action. Use it to print to `stderr` or to
a file.

```haskell
>>> hPrintf stdout "%s=%d\n" "n" (3 :: Int)
n=3
```

see: printf

@class PrintfType
class PrintfType t

The return types of [[printf]]: `String`, `IO ()`, and functions that take one more argument.

The class has a hidden method, so you cannot write new instances. The
instances are `IsChar c => PrintfType [c]`, `a ~ () => PrintfType (IO a)`
and `(PrintfArg a, PrintfType r) => PrintfType (a -> r)`. The last one is
what lets `printf` take any number of arguments, because each extra argument
selects the function instance again.

```haskell
>>> (printf "%d+%d" :: Int -> Int -> String) 1 2
"1+2"
```

see: HPrintfType, printf

@class HPrintfType
class HPrintfType t

The return types of [[hPrintf]]: `IO ()` and functions that take one more argument.

Like [[PrintfType]], the class has a hidden method and its instances are
fixed. There is no instance for `String`, because `hPrintf` always writes
to a handle.

```haskell
>>> hPrintf stdout "%c%c\n" 'o' 'k'
ok
```

see: PrintfType

## Formatting arguments

@class PrintfArg
class PrintfArg a

Types that can be passed as arguments to [[printf]] and [[hPrintf]].

The methods are [[formatArg]], which is required, and [[parseFormat]].
`base` has instances for `Char`, `Double`, `Float`, `Int`, `Int8` to
`Int64`, `Integer`, `Natural`, `Word`, `Word8` to `Word64`, and `[c]` for
any [[IsChar]] `c`, which is `String`.

You can write an instance for your own type by delegating to one of the
`format` functions below. The following instance prints a temperature with
its unit and makes `%v` behave like `%.1f`:

```haskell
newtype Celsius = Celsius Double

instance PrintfArg Celsius where
  formatArg (Celsius c) fmt
    | fmtChar fmt == 'v' =
        formatRealFloat c fmt { fmtChar = 'f', fmtPrecision = Just 1 } . showString " C"
    | otherwise = formatRealFloat c fmt

>>> printf "%v\n" (Celsius 21.456)
21.5 C
>>> printf "%.3f\n" (Celsius 21.456)
21.456
>>> printf "%d\n" (Celsius 1)
*** Exception: printf: bad formatting char 'd'
```

see: formatArg, FieldFormatter

@method formatArg
formatArg :: PrintfArg a => a -> FieldFormatter

Formats a value according to a parsed format specification.

It receives the [[FieldFormat]] for the specification that consumed the
argument and returns a `ShowS` that prepends the formatted text. It should
call [[errorBadFormat]] for conversion characters it does not support.

```haskell
>>> formatArg (42 :: Int) (vFmt 'd' (FieldFormat Nothing Nothing Nothing Nothing False "" 'x')) ""
"2a"
```

see: PrintfArg, vFmt

@method parseFormat
parseFormat :: PrintfArg a => a -> ModifierParser

Parses the length modifiers and the conversion character of a format specification for this argument type.

The argument is only used to select the instance and is not evaluated. The
default implementation accepts no modifiers and takes the next character as
the conversion. The integral instances accept `hh`, `h`, `l`, `ll` and `L`.
Override it only if your type needs its own modifiers.

```haskell
>>> let FormatParse m c r = parseFormat (0 :: Int) "hhd rest" in (m, c, r)
("hh",'d'," rest")
>>> let FormatParse m c r = parseFormat 'x' "c rest" in (m, c, r)
("",'c'," rest")
```

see: FormatParse, ModifierParser

@class IsChar
class IsChar c

Types that can stand for characters in a `String` argument or result of [[printf]].

The methods are `toChar` and `fromChar`, and both are required. The only
instance is `Char`. The class exists so that the `PrintfType [c]` and
`PrintfArg [c]` instances can be written without the `FlexibleInstances`
extension, which Haskell 98 lacked.

```haskell
>>> toChar 'a'
'a'
```

see: toChar

@method toChar
toChar :: IsChar c => c -> Char
alias: fromChar

Converts to `Char`. `fromChar` converts from `Char`.

```haskell
>>> toChar 'x'
'x'
>>> fromChar 'y' :: Char
'y'
```

see: IsChar

@type FieldFormatter
type FieldFormatter = FieldFormat -> ShowS

Represents a function that formats one argument according to a parsed specification.

The `format` functions return values of this type, and [[formatArg]] must
return one.

```haskell
>>> formatString "abc" (FieldFormat (Just 5) Nothing Nothing Nothing False "" 's') ""
"  abc"
```

see: FieldFormat, formatArg

@type FieldFormat
data FieldFormat = FieldFormat {fmtWidth :: Maybe Int, fmtPrecision :: Maybe Int, fmtAdjust :: Maybe FormatAdjustment, fmtSign :: Maybe FormatSign, fmtAlternate :: Bool, fmtModifiers :: String, fmtChar :: Char}
alias: fmtWidth, fmtPrecision, fmtAdjust, fmtSign, fmtAlternate, fmtModifiers, fmtChar

Represents a parsed format specification, which `printf` passes to [[formatArg]].

| field | meaning |
|---|---|
| `fmtWidth` | the minimum field width, if given |
| `fmtPrecision` | the precision, if given |
| `fmtAdjust` | `LeftAdjust` for `-`, `ZeroPad` for `0` |
| `fmtSign` | `SignPlus` for `+`, `SignSpace` for a space |
| `fmtAlternate` | `True` if the `#` flag was given |
| `fmtModifiers` | the length modifiers, such as `"l"` |
| `fmtChar` | the conversion character |

```haskell
fmt :: FieldFormat
fmt = FieldFormat
  { fmtWidth = Just 6, fmtPrecision = Nothing, fmtAdjust = Nothing
  , fmtSign = Nothing, fmtAlternate = False, fmtModifiers = "", fmtChar = 'd' }

>>> formatInt (42 :: Int) fmt ""
"    42"
>>> formatInt (42 :: Int) fmt { fmtAdjust = Just ZeroPad } ""
"000042"
>>> formatInt (42 :: Int) fmt { fmtChar = 'x', fmtAlternate = True } ""
"  0x2a"
```

see: FormatAdjustment, FormatSign

@type FormatAdjustment
data FormatAdjustment = LeftAdjust | ZeroPad
alias: LeftAdjust, ZeroPad

Represents the `-` flag (`LeftAdjust`) or the `0` flag (`ZeroPad`) of a format specification.

```haskell
>>> printf "[%-4d][%04d]\n" (7 :: Int) (7 :: Int)
[7   ][0007]
```

see: FieldFormat

@type FormatSign
data FormatSign = SignPlus | SignSpace
alias: SignPlus, SignSpace

Represents the `+` flag (`SignPlus`) or the space flag (`SignSpace`) of a format specification.

```haskell
>>> printf "[%+d][% d]\n" (7 :: Int) (7 :: Int)
[+7][ 7]
```

see: FieldFormat

@type ModifierParser
type ModifierParser = String -> FormatParse

Represents a function that parses length modifiers and a conversion character from the rest of a format string.

[[parseFormat]] returns one of these.

```haskell
>>> fpChar (parseFormat (0 :: Int) "ld")
'd'
```

see: parseFormat, FormatParse

@type FormatParse
data FormatParse = FormatParse {fpModifiers :: String, fpChar :: Char, fpRest :: String}
alias: fpModifiers, fpChar, fpRest

Represents the result of a [[ModifierParser]]: the modifiers, the conversion character and the unparsed rest of the format string.

```haskell
>>> fpModifiers (parseFormat (0 :: Int) "lld tail")
"ll"
>>> fpRest (parseFormat (0 :: Int) "lld tail")
" tail"
```

see: parseFormat

@fn vFmt
vFmt :: Char -> FieldFormat -> FieldFormat

Replaces the conversion character `v` with the given character, and leaves any other conversion unchanged.

Use it at the start of a [[formatArg]] implementation to pick the default
conversion for your type.

```haskell
fmt :: Char -> FieldFormat
fmt = FieldFormat Nothing Nothing Nothing Nothing False ""

>>> fmtChar (vFmt 'd' (fmt 'v'))
'd'
>>> fmtChar (vFmt 'd' (fmt 'x'))
'x'
```

see: formatArg

## Formatters

These functions implement the standard instances, and are the building blocks
for your own [[formatArg]] definitions. Each one handles `%v` itself and
throws [[errorBadFormat]] for conversions that do not apply to its type.

```haskell
fmt :: Char -> FieldFormat
fmt = FieldFormat (Just 6) Nothing Nothing Nothing False ""
```

@fn formatChar
formatChar :: Char -> FieldFormatter

Formats a character, accepting the `c` and `v` conversions and the integral conversions on its code point.

```haskell cont
>>> formatChar 'a' (fmt 'c') ""
"     a"
>>> formatChar 'a' (fmt 'd') ""
"    97"
```

see: formatString

@fn formatString
formatString :: IsChar c => [c] -> FieldFormatter

Formats a string, accepting the `s` and `v` conversions, and truncating it to the precision if one is given.

```haskell cont
>>> formatString "abc" (fmt 's') ""
"   abc"
>>> formatString "abcdef" ((fmt 's') { fmtPrecision = Just 2 }) ""
"    ab"
>>> formatString "abc" (fmt 'd') ""
"*** Exception: printf: bad formatting char 'd'
```

see: formatChar

@fn formatInt
formatInt :: (Integral a, Bounded a) => a -> FieldFormatter

Formats a bounded integral value, accepting the integral conversions and `c`.

The bounds are used for `%u` and the unsigned hexadecimal, octal and binary
conversions of negative numbers, which print the two's complement bit
pattern of the type's width.

```haskell cont
>>> formatInt (-1 :: Int) (fmt 'd') ""
"    -1"
>>> formatInt (-1 :: Int) (fmt 'u') ""
"18446744073709551615"
>>> formatInt (65 :: Int) (fmt 'c') ""
"     A"
```

see: formatInteger

@fn formatInteger
formatInteger :: Integer -> FieldFormatter

Formats an `Integer`, accepting the integral conversions and `c`.

`Integer` has no bounds, so the unsigned conversions throw [[errorBadArgument]]
for negative values unless a length modifier gives them a width.

```haskell cont
>>> formatInteger (2 ^ 70) (fmt 'd') ""
"1180591620717411303424"
>>> formatInteger 255 ((fmt 'x') { fmtAlternate = True }) ""
"  0xff"
>>> formatInteger (-1) (fmt 'x') ""
"*** Exception: printf: bad argument
```

see: formatInt

@fn formatRealFloat
formatRealFloat :: RealFloat a => a -> FieldFormatter

Formats a floating point value, accepting the `e`, `E`, `f`, `F`, `g`, `G` and `v` conversions.

`%v` is formatted as `%g`.

```haskell cont
>>> formatRealFloat (2.5 :: Double) ((fmt 'f') { fmtPrecision = Just 2 }) ""
"  2.50"
>>> formatRealFloat (2.5 :: Double) (fmt 'e') ""
" 2.5e0"
>>> formatRealFloat (2.5 :: Double) (fmt 'v') ""
"   2.5"
```

see: formatInt

## Errors

These functions throw the exceptions that `printf` uses for bad formats and
arguments. They are exported so that custom [[PrintfArg]] instances report
errors in the same way. All of them throw `ErrorCall` with a message that
starts with `printf:`.

@fn errorBadFormat
errorBadFormat :: Char -> a

Throws the error for a conversion character that the argument type does not support.

```haskell
>>> errorBadFormat 'q' :: ()
*** Exception: printf: bad formatting char 'q'
```

see: formatArg

@fn errorShortFormat
errorShortFormat :: a

Throws the error for a format string that ends in the middle of a specification, or has fewer specifications than arguments.

```haskell
>>> errorShortFormat :: ()
*** Exception: printf: formatting string ended prematurely
>>> length (printf "%d" (1 :: Int) (2 :: Int) :: String)
*** Exception: printf: formatting string ended prematurely
```

see: errorMissingArgument

@fn errorMissingArgument
errorMissingArgument :: a

Throws the error for a format string that has more specifications than arguments.

```haskell
>>> errorMissingArgument :: ()
*** Exception: printf: argument list ended prematurely
```

see: errorShortFormat

@fn errorBadArgument
errorBadArgument :: a

Throws the error for an argument that cannot be formatted, such as a negative `Integer` for `%x`.

```haskell
>>> errorBadArgument :: ()
*** Exception: printf: bad argument
```

see: formatInteger

@fn perror
perror :: String -> a

Throws a `printf` error with a custom message.

```haskell
>>> perror "width too large" :: ()
*** Exception: printf: width too large
```

see: errorBadFormat
