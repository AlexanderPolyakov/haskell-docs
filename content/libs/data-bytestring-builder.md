---
title: Data.ByteString.Builder
summary: Efficient construction of byte strings by concatenating encoders for numbers, characters and binary data.
group: Text & bytes
order: 5
module: Data.ByteString.Builder
package: bytestring
imports: import Data.ByteString.Builder (Builder); import qualified Data.ByteString.Builder as B; import qualified Data.ByteString as BS; import qualified Data.ByteString.Lazy as BL; import Data.Int; import Data.Word
links: data-bytestring
---

A `Builder` describes a sequence of bytes to be written into a buffer. You
assemble builders with `<>` and `mconcat`, and run the result once with
[[toLazyByteString]], [[hPutBuilder]] or [[writeFile]]. Concatenation takes
*O(1)* time, and running the builder fills large buffers in a single pass, so
this is the way to produce output piece by piece, such as serialising a data
structure or rendering a response. Repeated [[BS.append]] on strict byte
strings copies everything each time and is quadratic. The module comes from
the `bytestring` package, which ships with GHC.

The module exports a `writeFile` that clashes with the Prelude, so it is
usually imported qualified, or unqualified with an import list:

```haskell no-test
import Data.ByteString.Builder (Builder)
import qualified Data.ByteString.Builder as B
```

The functions fall into three families:

- *Binary encodings* such as [[word32BE]] and [[doubleLE]] write the machine
  representation of a number with a fixed size and byte order. Use them for
  file formats and network protocols.
- *ASCII encodings* such as [[intDec]], [[wordHex]] and [[doubleDec]] write
  the human-readable decimal or hexadecimal form.
- *Character encodings* such as [[stringUtf8]], [[char7]] and [[char8]]
  write text.

`Builder` has a `Show` instance that runs the builder and shows the bytes as
a string literal, which is what the examples on this page print. The
examples also turn on `OverloadedStrings` for byte string literals.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> B.intDec 42 <> B.char7 ',' <> B.string7 "ok"
"42,ok"
>>> B.toLazyByteString (B.word16BE 258 <> B.word16LE 258)
"\SOH\STX\STX\SOH"
>>> BL.toStrict (B.toLazyByteString (mconcat (map B.intDec [1, 2, 3])))
"123"
```

## The type

@type Builder
newtype Builder

Represents a sequence of bytes as an action that writes them into a buffer.

The constructor is not exported. `Builder` is a `Semigroup` and a `Monoid`
whose `<>` is concatenation in *O(1)* and whose `mempty` writes nothing. It
also has a `Show` instance that runs the builder, which is meant for
debugging and examples. A builder can be run more than once, and each run
writes the same bytes.

```haskell cont
>>> B.string7 "ab" <> mempty <> B.string7 "cd"
"abcd"
>>> mconcat [B.intDec n <> B.char7 ' ' | n <- [1 .. 3]]
"1 2 3 "
```

see: toLazyByteString

## Running builders

@fn toLazyByteString
toLazyByteString :: Builder -> BL.ByteString

Runs a builder and returns the bytes as a lazy byte string.

The result is produced in chunks, starting with a small one and continuing
with chunks of about 32 KiB, and chunks are filled only as the lazy byte
string is consumed. To get a strict byte string, apply `BL.toStrict`, which
copies the chunks into one buffer.

```haskell cont
>>> B.toLazyByteString (B.string7 "id=" <> B.intDec 7)
"id=7"
>>> BL.length (B.toLazyByteString (B.word64BE 0))
8
>>> B.toLazyByteString mempty
""
```

see: hPutBuilder, writeFile

@fn hPutBuilder
hPutBuilder :: Handle -> Builder -> IO ()

Runs a builder and writes the bytes to a handle.

On a binary handle the builder writes directly into the handle's buffer, so
no intermediate byte string is allocated. The bytes are written unchanged
whatever the handle's encoding is.

```haskell cont
import System.IO (stdout)

>>> B.hPutBuilder stdout (B.intDec 42 <> B.char7 '\n')
42
```

see: toLazyByteString, writeFile

@fn writeFile
writeFile :: FilePath -> Builder -> IO ()

Runs a builder and writes the bytes to a file, replacing its contents.

```haskell cont
>>> B.writeFile "/tmp/hsdocs-data-bytestring-builder-wf" (B.stringUtf8 "λ\n")
>>> BS.readFile "/tmp/hsdocs-data-bytestring-builder-wf"
"\206\187\n"
>>> System.Directory.removeFile "/tmp/hsdocs-data-bytestring-builder-wf"
```

see: hPutBuilder

## Byte strings

@fn byteString
byteString :: BS.ByteString -> Builder

Returns a builder that writes the bytes of a strict byte string.

Short byte strings are copied into the output buffer. Long ones are inserted
as their own chunk without copying when the result is a lazy byte string.

```haskell cont
>>> B.byteString "abc" <> B.char7 '!'
"abc!"
```

see: lazyByteString, shortByteString

@fn lazyByteString
lazyByteString :: BL.ByteString -> Builder

Returns a builder that writes the bytes of a lazy byte string.

Each chunk is copied or inserted as for [[byteString]].

```haskell cont
>>> B.lazyByteString (BL.fromChunks ["ab", "cd"])
"abcd"
```

see: byteString

@fn shortByteString
shortByteString :: ShortByteString -> Builder

Returns a builder that writes the bytes of a `ShortByteString`.

`ShortByteString` from `Data.ByteString.Short` is an unpinned byte array,
suited to many small keys. Its bytes are always copied.

```haskell cont
import qualified Data.ByteString.Short as SBS

>>> B.shortByteString (SBS.pack [104, 105])
"hi"
```

see: byteString

## Binary encodings

The binary encoders write the in-memory representation of a number. The
`BE` and `LE` suffixes choose big-endian (network order) or little-endian
byte order, and the size in the name is the number of bits. Signed values
use two's complement and floating-point values use IEEE 754.

@fn int8
int8 :: Int8 -> Builder
alias: word8

Writes one byte. `int8` uses two's complement for negative values.

```haskell cont
>>> B.word8 65
"A"
>>> B.int8 (-1)
"\255"
```

see: word16BE

@fn word16BE
word16BE :: Word16 -> Builder
alias: word16LE

Writes a 16-bit unsigned integer as 2 bytes, big-endian. `word16LE` writes it little-endian.

```haskell cont
>>> B.word16BE 258
"\SOH\STX"
>>> B.word16LE 258
"\STX\SOH"
```

see: int16BE, word32BE

@fn word32BE
word32BE :: Word32 -> Builder
alias: word32LE

Writes a 32-bit unsigned integer as 4 bytes, big-endian. `word32LE` writes it little-endian.

```haskell cont
>>> B.word32BE 0x01020304
"\SOH\STX\ETX\EOT"
>>> B.word32LE 0x01020304
"\EOT\ETX\STX\SOH"
```

see: int32BE, word64BE

@fn word64BE
word64BE :: Word64 -> Builder
alias: word64LE

Writes a 64-bit unsigned integer as 8 bytes, big-endian. `word64LE` writes it little-endian.

```haskell cont
>>> B.word64BE 1
"\NUL\NUL\NUL\NUL\NUL\NUL\NUL\SOH"
>>> B.word64LE 1
"\SOH\NUL\NUL\NUL\NUL\NUL\NUL\NUL"
```

see: int64BE

@fn int16BE
int16BE :: Int16 -> Builder
alias: int16LE

Writes a 16-bit signed integer as 2 bytes in two's complement, big-endian. `int16LE` writes it little-endian.

```haskell cont
>>> B.int16BE 258
"\SOH\STX"
>>> B.int16LE (-2)
"\254\255"
```

see: word16BE

@fn int32BE
int32BE :: Int32 -> Builder
alias: int32LE

Writes a 32-bit signed integer as 4 bytes in two's complement, big-endian. `int32LE` writes it little-endian.

```haskell cont
>>> B.int32BE 1
"\NUL\NUL\NUL\SOH"
>>> B.int32LE (-1)
"\255\255\255\255"
```

see: word32BE

@fn int64BE
int64BE :: Int64 -> Builder
alias: int64LE

Writes a 64-bit signed integer as 8 bytes in two's complement, big-endian. `int64LE` writes it little-endian.

```haskell cont
>>> B.int64BE (-2)
"\255\255\255\255\255\255\255\254"
>>> B.int64LE 1
"\SOH\NUL\NUL\NUL\NUL\NUL\NUL\NUL"
```

see: word64BE

@fn floatBE
floatBE :: Float -> Builder
alias: floatLE

Writes a `Float` as its 4-byte IEEE 754 single-precision representation, big-endian. `floatLE` writes it little-endian.

```haskell cont
>>> B.floatBE 1
"?\128\NUL\NUL"
>>> B.floatLE 1
"\NUL\NUL\128?"
```

see: doubleBE, floatHexFixed

@fn doubleBE
doubleBE :: Double -> Builder
alias: doubleLE

Writes a `Double` as its 8-byte IEEE 754 double-precision representation, big-endian. `doubleLE` writes it little-endian.

```haskell cont
>>> B.doubleBE 1
"?\240\NUL\NUL\NUL\NUL\NUL\NUL"
>>> B.doubleLE 1
"\NUL\NUL\NUL\NUL\NUL\NUL\240?"
```

see: floatBE, doubleHexFixed

## Characters and strings

@fn charUtf8
charUtf8 :: Char -> Builder

Writes a character encoded as UTF-8, which takes 1 to 4 bytes.

```haskell cont
>>> B.charUtf8 'a'
"a"
>>> B.charUtf8 '€'
"\226\130\172"
```

see: stringUtf8, char8

@fn stringUtf8
stringUtf8 :: String -> Builder

Writes a string encoded as UTF-8.

This is the encoder to use for text output. Surrogate code points are
encoded like any other code point, which produces bytes that are not valid
UTF-8, so text from untrusted sources may need checking first.

```haskell cont
>>> B.stringUtf8 "héllo"
"h\195\169llo"
>>> BL.length (B.toLazyByteString (B.stringUtf8 "λx"))
3
```

see: charUtf8, string7

@fn char7
char7 :: Char -> Builder

Writes a character as one byte, keeping only its low 7 bits.

This is exact for ASCII. Any other character is silently changed, so use
[[charUtf8]] unless the input is known to be ASCII.

```haskell cont
>>> B.char7 'a'
"a"
>>> B.char7 '\200'
"H"
```

see: string7, char8

@fn string7
string7 :: String -> Builder

Writes a string with one byte per character, keeping only the low 7 bits of each.

```haskell cont
>>> B.string7 "GET / HTTP/1.1"
"GET / HTTP/1.1"
>>> B.string7 "\128\255"
"\NUL\DEL"
```

see: char7, stringUtf8

@fn char8
char8 :: Char -> Builder

Writes a character as one byte, keeping only its low 8 bits.

This is exact for Latin-1 characters, and matches how
[[data-bytestring-char8:pack]] truncates.

```haskell cont
>>> B.char8 'é'
"\233"
>>> B.char8 '€'
"\172"
```

see: string8, char7

@fn string8
string8 :: String -> Builder

Writes a string with one byte per character, keeping only the low 8 bits of each.

```haskell cont
>>> B.string8 "héllo"
"h\233llo"
```

see: char8, stringUtf8

## Decimal numbers

The decimal encoders write the same digits as `show`, using ASCII. Negative
numbers get a leading `-`.

@fn intDec
intDec :: Int -> Builder

Writes an `Int` in decimal.

```haskell cont
>>> B.intDec 42
"42"
>>> B.intDec (-42)
"-42"
>>> B.intDec minBound
"-9223372036854775808"
```

see: integerDec, wordDec

@fn int8Dec
int8Dec :: Int8 -> Builder
alias: int16Dec, int32Dec, int64Dec

Writes a fixed-size signed integer in decimal.

The four functions differ only in the argument type.

```haskell cont
>>> B.int8Dec (-128)
"-128"
>>> B.int16Dec 300
"300"
>>> B.int32Dec (-5)
"-5"
>>> B.int64Dec maxBound
"9223372036854775807"
```

see: intDec

@fn integerDec
integerDec :: Integer -> Builder

Writes an `Integer` of any size in decimal.

```haskell cont
>>> B.integerDec (2 ^ 70)
"1180591620717411303424"
>>> B.integerDec (-1)
"-1"
```

see: intDec

@fn wordDec
wordDec :: Word -> Builder

Writes a `Word` in decimal.

```haskell cont
>>> B.wordDec 0
"0"
>>> B.wordDec maxBound
"18446744073709551615"
```

see: word8Dec

@fn word8Dec
word8Dec :: Word8 -> Builder
alias: word16Dec, word32Dec, word64Dec

Writes a fixed-size unsigned integer in decimal.

The four functions differ only in the argument type.

```haskell cont
>>> B.word8Dec 255
"255"
>>> B.word16Dec 65535
"65535"
>>> B.word32Dec 7
"7"
>>> B.word64Dec maxBound
"18446744073709551615"
```

see: wordDec

## Hexadecimal numbers

@fn wordHex
wordHex :: Word -> Builder

Writes a `Word` in lowercase hexadecimal, with no leading zeros and no prefix.

```haskell cont
>>> B.wordHex 4096
"1000"
>>> B.wordHex 0
"0"
```

see: word8Hex, word8HexFixed

@fn word8Hex
word8Hex :: Word8 -> Builder
alias: word16Hex, word32Hex, word64Hex

Writes a fixed-size unsigned integer in lowercase hexadecimal, with no leading zeros.

The four functions differ only in the argument type. For signed values,
convert to the unsigned type first or use the `HexFixed` encoders.

```haskell cont
>>> B.word8Hex 10
"a"
>>> B.word16Hex 255
"ff"
>>> B.word32Hex 0xdeadbeef
"deadbeef"
>>> B.word64Hex 0
"0"
```

see: word8HexFixed, wordHex

@fn word8HexFixed
word8HexFixed :: Word8 -> Builder
alias: word16HexFixed, word32HexFixed, word64HexFixed

Writes a fixed-size unsigned integer in lowercase hexadecimal, padded with zeros to two digits per byte.

```haskell cont
>>> B.word8HexFixed 10
"0a"
>>> B.word16HexFixed 255
"00ff"
>>> B.word32HexFixed 255
"000000ff"
>>> B.word64HexFixed 255
"00000000000000ff"
```

see: int8HexFixed, byteStringHex

@fn int8HexFixed
int8HexFixed :: Int8 -> Builder
alias: int16HexFixed, int32HexFixed, int64HexFixed

Writes a fixed-size signed integer as the zero-padded hexadecimal of its two's complement bits.

A negative number is written as its bit pattern, so `-1` becomes all `f`
digits. No sign is written.

```haskell cont
>>> B.int8HexFixed (-1)
"ff"
>>> B.int16HexFixed (-1)
"ffff"
>>> B.int32HexFixed (-2)
"fffffffe"
>>> B.int64HexFixed 1
"0000000000000001"
```

see: word8HexFixed

@fn floatHexFixed
floatHexFixed :: Float -> Builder
alias: doubleHexFixed

Writes the IEEE 754 bit pattern of a `Float` as 8 hexadecimal digits. `doubleHexFixed` writes a `Double` as 16 digits.

The digits are in big-endian order. This is useful for debugging
floating-point values, and is not a readable rendering of the number.

```haskell cont
>>> B.floatHexFixed 1.0
"3f800000"
>>> B.floatHexFixed (-0.5)
"bf000000"
>>> B.doubleHexFixed 0.5
"3fe0000000000000"
```

see: floatBE, floatDec

@fn byteStringHex
byteStringHex :: BS.ByteString -> Builder

Writes each byte of a strict byte string as two lowercase hexadecimal digits.

This is the usual way to print a hash or checksum.

```haskell cont
>>> B.byteStringHex "\x01\xab"
"01ab"
>>> B.byteStringHex ""
""
```

see: lazyByteStringHex, word8HexFixed

@fn lazyByteStringHex
lazyByteStringHex :: BL.ByteString -> Builder

Writes each byte of a lazy byte string as two lowercase hexadecimal digits.

```haskell cont
>>> B.lazyByteStringHex (BL.fromChunks ["\x01", "\xab"])
"01ab"
```

see: byteStringHex

## Floating point

@fn floatDec
floatDec :: Float -> Builder
alias: doubleDec

Writes a `Float` in the same decimal format as `show`. `doubleDec` does the same for a `Double`.

The output is the shortest representation that reads back to the same
value. Like `show`, it switches to exponent notation for values below `0.1`
or at least `10^7`, and writes `Infinity`, `-Infinity` and `NaN` for the
special values.

```haskell cont
>>> B.floatDec 3.14
"3.14"
>>> B.doubleDec 0.1
"0.1"
>>> B.doubleDec 1.0e7
"1.0e7"
>>> B.doubleDec (1 / 0)
"Infinity"
```

see: formatDouble

@fn formatDouble
formatDouble :: FloatFormat -> Double -> Builder
alias: formatFloat

Writes a `Double` in decimal using the given format. `formatFloat` does the same for a `Float`.

The format is one of [[scientific]], [[standard]], [[standardDefaultPrecision]]
or [[generic]]. Special values are written as `Infinity`, `-Infinity` and
`NaN` in every format.

```haskell cont
>>> B.formatDouble (B.standard 2) 3.14159
"3.14"
>>> B.formatDouble B.scientific 1234.5
"1.2345e3"
>>> B.formatFloat B.generic 3.5
"3.5"
>>> B.formatDouble (B.standard 2) (1 / 0)
"Infinity"
```

see: doubleDec, FloatFormat

@type FloatFormat
data FloatFormat

Describes how [[formatDouble]] and [[formatFloat]] lay out a number.

The constructors are not exported, so values are made with [[scientific]],
[[standard]], [[standardDefaultPrecision]] and [[generic]].

```haskell cont
>>> map (\f -> B.formatDouble f 1234.5) [B.scientific, B.standard 1, B.generic]
["1.2345e3","1234.5","1234.5"]
```

see: formatDouble

@value scientific
scientific :: FloatFormat

Formats numbers in exponent notation with the shortest digits that round-trip.

```haskell cont
>>> B.formatDouble B.scientific 1234.5
"1.2345e3"
>>> B.formatDouble B.scientific 0.001
"1.0e-3"
```

see: standard, generic

@fn standard
standard :: Int -> FloatFormat

Formats numbers in fixed-point notation with the given number of digits after the decimal point.

The value is rounded to that many digits. With zero digits no decimal point
is written. The fixed-point form is used however large or small the number
is.

```haskell cont
>>> B.formatDouble (B.standard 3) (2 / 3)
"0.667"
>>> B.formatDouble (B.standard 0) 2.5
"2"
>>> B.formatDouble (B.standard 2) 1.0e-3
"0.00"
```

see: standardDefaultPrecision, scientific

@value standardDefaultPrecision
standardDefaultPrecision :: FloatFormat

Formats numbers in fixed-point notation with the shortest digits that round-trip.

The fixed-point form is used for every magnitude, so very large numbers are
written with all their zeros.

```haskell cont
>>> B.formatDouble B.standardDefaultPrecision 1.0e-3
"0.001"
>>> B.formatDouble B.standardDefaultPrecision 1.0e22
"10000000000000000000000.0"
```

see: standard, generic

@value generic
generic :: FloatFormat

Formats numbers like `show`, choosing fixed-point or exponent notation by magnitude.

Values from `0.1` up to but not including `10^7` are written in fixed-point
notation and others in exponent notation, with the shortest digits that
round-trip. [[floatDec]] and [[doubleDec]] use this format.

```haskell cont
>>> B.formatDouble B.generic 0.1
"0.1"
>>> B.formatDouble B.generic 123456789
"1.23456789e8"
>>> B.formatDouble B.generic 1.0e-2
"1.0e-2"
```

see: doubleDec, scientific
