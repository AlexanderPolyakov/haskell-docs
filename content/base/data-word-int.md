---
title: Data.Word and Data.Int
summary: Fixed-width signed and unsigned integer types, from 8 to 64 bits, and byte-order helpers.
group: Numbers
order: 7
module: Data.Word, Data.Int
imports: import Data.Word; import Data.Int; import Data.Bits; import Numeric (showHex)
links: numeric, data-bits
---

`Data.Word` exports the unsigned integer types `Word8`, `Word16`, `Word32`
and `Word64`, and `Data.Int` exports the signed types `Int8`, `Int16`,
`Int32` and `Int64`. They correspond to `uint8_t` through `int64_t` in C and
to `u8` through `i64` in Rust. Both modules are usually imported unqualified:

```haskell no-test
import Data.Word (Word8, Word32)
import Data.Int (Int64)
```

The modules also re-export `Word` and `Int`, the machine-sized types from the
Prelude, which are 64 bits wide on every platform GHC 9.6 supports. Those two
are documented on [[numeric:]].

Every type in this module has instances of `Eq`, `Ord`, `Show`, `Read`, `Num`,
`Real`, `Enum`, `Integral`, `Bounded`, `Ix`, [[data-bits:Bits]] and
[[data-bits:FiniteBits]]. The rules for all of them are the same:

- Arithmetic wraps around modulo 2^*n* without any error, as in C unsigned
  arithmetic and Rust's release builds.
- `fromIntegral` converts between them by truncating or sign-extending the
  bit pattern. Use [[data-bits:toIntegralSized]] for a checked conversion.
- Division by zero throws `divide by zero`, and `div minBound (-1)` on a
  signed type throws `arithmetic overflow`.
- The `Enum` methods `succ`, `pred` and `toEnum` are checked and throw at the
  bounds, unlike arithmetic.
- `read` accepts out-of-range numbers and wraps them, and an out-of-range
  literal compiles with a `-Woverflowed-literals` warning and wraps too.

```haskell
>>> 255 + 1 :: Word8
0
>>> 0 - 1 :: Word
18446744073709551615
>>> fromIntegral (300 :: Int) :: Word8
44
>>> fromIntegral (-1 :: Int8) :: Word8
255
>>> succ (maxBound :: Word8)
*** Exception: Enum.succ{Word8}: tried to take `succ' of maxBound
>>> read "300" :: Word8
44
```

For ordinary counting and indexing, use `Int`. The sized types are for binary
formats, foreign function interfaces, hashing and packed storage. A single
boxed `Word8` on the heap occupies as much memory as an `Int`, so the
space saving appears only in unboxed arrays, `ByteString` and similar
containers.

## Unsigned types

@type Word8
data Word8
data Word16
data Word32
data Word64
module: Data.Word
alias: Word16, Word32, Word64

Unsigned integers of 8, 16, 32 and 64 bits.

The range of `WordN` is 0 to 2^*N* - 1. `Word8` is the element type of
`ByteString` (see [[data-bytestring:]]). `Word64` and `Word` have the same
range on 64-bit platforms but are distinct types, so converting between them
needs `fromIntegral`.

```haskell
>>> (maxBound :: Word8, maxBound :: Word16, maxBound :: Word32)
(255,65535,4294967295)
>>> maxBound :: Word64
18446744073709551615
>>> 200 * 2 :: Word8
144
>>> [250 ..] :: [Word8]
[250,251,252,253,254,255]
```

see: Int8, numeric:Word

## Signed types

@type Int8
data Int8
data Int16
data Int32
data Int64
module: Data.Int
alias: Int16, Int32, Int64

Signed two's complement integers of 8, 16, 32 and 64 bits.

The range of `IntN` is -2^(*N*-1) to 2^(*N*-1) - 1. Overflow wraps, so
`negate minBound` and `abs minBound` return `minBound`. Division of
`minBound` by -1 throws instead, because the result does not fit.

```haskell
>>> (minBound :: Int8, maxBound :: Int8)
(-128,127)
>>> 127 + 1 :: Int8
-128
>>> abs (minBound :: Int8)
-128
>>> quot (minBound :: Int8) (-1)
*** Exception: arithmetic overflow
>>> fromIntegral (maxBound :: Word32) :: Int32
-1
```

see: Word8, numeric:Int

## Byte order

@fn byteSwap16
byteSwap16 :: Word16 -> Word16
byteSwap32 :: Word32 -> Word32
byteSwap64 :: Word64 -> Word64
module: Data.Word
alias: byteSwap32, byteSwap64

Reverses the order of the bytes in a word.

Use these to convert between little-endian and big-endian representations.
GHC compiles them to a single `bswap` instruction where the CPU has one.

```haskell
>>> showHex (byteSwap16 0x1234) ""
"3412"
>>> showHex (byteSwap32 0x11223344) ""
"44332211"
>>> showHex (byteSwap64 0x0102030405060708) ""
"807060504030201"
```

see: bitReverse8

@fn bitReverse8
bitReverse8 :: Word8 -> Word8
bitReverse16 :: Word16 -> Word16
bitReverse32 :: Word32 -> Word32
bitReverse64 :: Word64 -> Word64
module: Data.Word
alias: bitReverse16, bitReverse32, bitReverse64

Reverses the order of the bits in a word, so the lowest bit becomes the highest.

```haskell
>>> bitReverse8 1
128
>>> showHex (bitReverse16 1) ""
"8000"
>>> showHex (bitReverse32 0xF) ""
"f0000000"
>>> bitReverse64 1 == bit 63
True
```

see: byteSwap16, data-bits:rotate
