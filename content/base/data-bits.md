---
title: Data.Bits
summary: Bitwise operations on integral types, the Bits and FiniteBits classes, and bitwise monoids.
group: Numbers
order: 6
module: Data.Bits
imports: import Data.Bits; import Data.Word; import Data.Int
links: data-word-int, numeric
---

`Data.Bits` provides bitwise AND, OR, XOR, complement, shifts, rotations and
single-bit operations for every integral type in `base`. The operations are
methods of the [[Bits]] class, and the [[FiniteBits]] subclass adds the ones
that need a fixed width, such as counting leading zeros. None of this is in the
Prelude, so the module is imported unqualified:

```haskell no-test
import Data.Bits
```

The operators are spelled with dots so that they do not clash with `&&` and
`||`. Their fixities differ from C. [[.&.]] has the precedence of `*`, [[xor]]
the precedence of `+`, and [[.|.]] binds a level below that, so all three bind
tighter than comparison operators and `x .&. 1 == 0` means what it says.

```haskell
>>> 0x2D .&. 0x0F :: Word8
13
>>> 0x2D .&. 1 == 0
False
>>> 2 + 3 .&. 1 :: Int
3
>>> foldr (.|.) zeroBits [bit 0, bit 3, bit 5] :: Word8
41
```

Bit indices start at 0 for the least significant bit. Fixed-width types
([[data-word-int:]] and `Int`, `Word`) wrap and truncate like machine
integers. `Integer` behaves as an infinite two's complement number, so it has
no size, negative values have infinitely many leading ones, and operations
that need a width ([[bitSize]], [[finiteBitSize]], [[countLeadingZeros]]) are
not available or throw. `Natural` has a `Bits` instance too, but
[[complement]] throws on it.

The right shift of a signed type is arithmetic (it copies the sign bit), and
the right shift of an unsigned type is logical.

```haskell
>>> (-16) `shiftR` 2 :: Int
-4
>>> 0xF0 `shiftR` 2 :: Word8
60
```

## Classes

@class Bits
class Eq a => Bits a

Types whose values can be manipulated as sequences of bits.

The methods are [[.&.]], [[.|.]], [[xor]], [[complement]], [[shift]],
[[shiftL]], [[shiftR]], [[unsafeShiftL]], [[unsafeShiftR]], [[rotate]],
[[rotateL]], [[rotateR]], [[zeroBits]], [[bit]], [[setBit]], [[clearBit]],
[[complementBit]], [[testBit]], [[bitSizeMaybe]], [[bitSize]], [[isSigned]]
and [[popCount]].

The minimal complete definition is `(.&.)`, `(.|.)`, `xor`, `complement`,
either `shift` or both `shiftL` and `shiftR`, either `rotate` or both
`rotateL` and `rotateR`, `bitSize`, `bitSizeMaybe`, `isSigned`, `testBit`,
`bit` and `popCount`. For a type that is also `Num`, [[bitDefault]],
[[testBitDefault]] and [[popCountDefault]] implement the last three.

Instances should satisfy these laws:

- `.&.`, `.|.` and `xor` are associative and commutative.
- `zeroBits` is the identity of `.|.` and `xor`, and `x .&. zeroBits == zeroBits`.
- `testBit zeroBits n == False` for every *n*.
- `clearBit zeroBits n == zeroBits`, and `setBit zeroBits n == bit n`.
- `popCount zeroBits == 0`.

Instances exist for `Int`, `Int8` to `Int64`, `Word`, `Word8` to `Word64`,
`Integer`, `Natural`, `Bool`, and the newtypes [[And]], [[Ior]], [[Xor]] and
[[Iff]].

```haskell
>>> popCount (0xF0F0 :: Word16)
8
>>> True .&. False
False
>>> xor True True
False
```

see: FiniteBits

@method .&.
(.&.) :: Bits a => a -> a -> a

Returns the bitwise AND of two values.

The operator is `infixl 7`, the same as `*`.

```haskell
>>> 12 .&. 10 :: Int
8
>>> 0xFF .&. (-1) :: Int
255
>>> 5 .&. 3 == 1
True
```

see: .|., xor

@method .|.
(.|.) :: Bits a => a -> a -> a

Returns the bitwise inclusive OR of two values.

The operator is `infixl 5`, which is lower than `.&.`, `xor` and the
arithmetic operators but still higher than `==`.

```haskell
>>> 12 .|. 10 :: Int
14
>>> 1 .|. 2 .&. 6 :: Int
3
```

see: .&., setBit

@method xor
xor :: Bits a => a -> a -> a

Returns the bitwise exclusive OR of two values.

`xor` is `infixl 6` when used with backticks. The operator [[.^.]] is the
same function.

```haskell
>>> xor 12 10 :: Int
6
>>> 12 `xor` 10 `xor` 10 :: Int
12
```

see: .^., complement

@method complement
complement :: Bits a => a -> a

Flips every bit of a value.

For signed types `complement x` equals `-x - 1`. For `Natural` there is no
sensible answer, so it throws.

```haskell
>>> complement 0 :: Word8
255
>>> complement 5 :: Int
-6
>>> complement 5 :: Integer
-6
```

see: complementBit, xor

@method shift
shift :: Bits a => a -> Int -> a

Shifts a value left by the given number of bits, or right if the number is negative.

Bits shifted past the width of a fixed-size type are lost, and the vacated
positions are filled with zeros, or with copies of the sign bit for a right
shift of a signed type. On `Integer` a left shift never loses bits.

```haskell
>>> shift 1 4 :: Int
16
>>> shift 16 (-2) :: Int
4
>>> shift 1 100 :: Integer
1267650600228229401496703205376
>>> shift 1 64 :: Int
0
```

If the direction is known, [[shiftL]] and [[shiftR]] are clearer and can be
a little faster.

see: shiftL, rotate

@method shiftL
shiftL :: Bits a => a -> Int -> a
alias: shiftR

Shifts a value left by a non-negative number of bits. `shiftR` shifts it right.

Shifting by the full width of the type or more gives 0, or -1 for `shiftR`
on a negative signed value. A negative shift amount throws an arithmetic
overflow exception. `shiftR` on a signed type is an arithmetic shift, so on
negative values it rounds toward negative infinity like `div` by a power of
two. Both are `infixl 8`.

```haskell
>>> 1 `shiftL` 10 :: Int
1024
>>> 1 `shiftL` 63 :: Int
-9223372036854775808
>>> (-5) `shiftR` 1 :: Int
-3
>>> (-1) `shiftR` 70 :: Int
-1
>>> 1 `shiftL` (-1) :: Int
*** Exception: arithmetic overflow
```

see: .<<., unsafeShiftL, shift

@method unsafeShiftL
unsafeShiftL :: Bits a => a -> Int -> a
alias: unsafeShiftR

Shifts left without checking the shift amount. `unsafeShiftR` shifts right.

The amount must be non-negative and smaller than the width of the type.
Outside that range the result is undefined and depends on the hardware, which
is the price of skipping the check. Use these in inner loops where the amount
is known to be in range, and [[shiftL]] and [[shiftR]] elsewhere.

```haskell
>>> unsafeShiftL 1 3 :: Int
8
>>> unsafeShiftR 0x80 7 :: Word8
1
```

see: !<<., shiftL

@method rotate
rotate :: Bits a => a -> Int -> a

Rotates a value left by the given number of bits, or right if the number is negative.

The bits that leave one end come back in at the other end. The amount is
taken modulo the width of the type. On `Integer`, which has no width,
`rotate` is the same as [[shift]].

```haskell
>>> rotate (0x81 :: Word8) 1
3
>>> rotate (0x0F :: Word8) (-2)
195
>>> rotate (0x0F :: Word8) 12
240
>>> rotate (1 :: Integer) 3
8
```

see: rotateL, shift

@method rotateL
rotateL :: Bits a => a -> Int -> a
alias: rotateR

Rotates a value left by a non-negative number of bits. `rotateR` rotates it right.

```haskell
>>> rotateL (0x81 :: Word8) 1
3
>>> rotateR (0x81 :: Word8) 1
192
```

see: rotate

@method zeroBits
zeroBits :: Bits a => a

Returns the value with every bit clear.

This is 0 for numeric types and `False` for `Bool`. It works for types that
are not `Num`, which is why it exists alongside the literal `0`.

```haskell
>>> zeroBits :: Int
0
>>> zeroBits :: Bool
False
>>> setBit zeroBits 4 :: Word8
16
```

see: oneBits, bit

@method bit
bit :: Bits a => Int -> a

Returns a value with only the bit at the given index set.

```haskell
>>> bit 5 :: Int
32
>>> bit 0 :: Word8
1
>>> bit 8 :: Word8
0
```

see: setBit, testBit

@method setBit
setBit :: Bits a => a -> Int -> a
alias: clearBit

Returns the value with the bit at the given index set. `clearBit` returns it with that bit cleared.

```haskell
>>> setBit (0 :: Int) 3
8
>>> clearBit (15 :: Int) 0
14
>>> setBit (8 :: Int) 3
8
```

see: complementBit, testBit

@method complementBit
complementBit :: Bits a => a -> Int -> a

Returns the value with the bit at the given index flipped.

```haskell
>>> complementBit (5 :: Int) 1
7
>>> complementBit (7 :: Int) 1
5
```

see: setBit, clearBit

@method testBit
testBit :: Bits a => a -> Int -> Bool

Returns `True` if the bit at the given index is set.

An index at or above the width of a fixed-size type returns `False`. A
negative `Integer` has infinitely many set bits, so any large index returns
`True` for it.

```haskell
>>> testBit (5 :: Int) 2
True
>>> testBit (5 :: Int) 1
False
>>> testBit (5 :: Int) 100
False
>>> testBit (-1 :: Integer) 1000
True
```

see: bit, popCount

@method bitSizeMaybe
bitSizeMaybe :: Bits a => a -> Maybe Int

Returns the number of bits in the type, or `Nothing` for types without a fixed size.

The argument is not evaluated, so `undefined` with a type annotation is a
common way to ask about a type. For types with a [[FiniteBits]] instance,
[[finiteBitSize]] returns the size without the `Maybe`.

```haskell
>>> bitSizeMaybe (0 :: Int)
Just 64
>>> bitSizeMaybe (undefined :: Word16)
Just 16
>>> bitSizeMaybe (0 :: Integer)
Nothing
```

see: finiteBitSize

@method bitSize
bitSize :: Bits a => a -> Int
deprecated: Use bitSizeMaybe or finiteBitSize instead.

Returns the number of bits in the type, and throws for types without a fixed size.

`bitSize` is partial because it throws on `Integer` and `Natural`, and GHC
prints a deprecation warning when it is used. [[finiteBitSize]] gives the
same answer for fixed-size types and rejects the others at compile time.

see: bitSizeMaybe, finiteBitSize

@method isSigned
isSigned :: Bits a => a -> Bool

Returns `True` if the type can represent negative numbers.

The argument is not evaluated.

```haskell
>>> isSigned (0 :: Int)
True
>>> isSigned (0 :: Word)
False
>>> isSigned (0 :: Integer)
True
```

@method popCount
popCount :: Bits a => a -> Int

Returns the number of set bits.

On a negative `Integer`, whose set bits are infinite, `popCount` returns
the negated count of the absolute value, so `popCount (-x) == -(popCount x)`.

```haskell
>>> popCount (255 :: Int)
8
>>> popCount (-1 :: Int)
64
>>> popCount (-8 :: Integer)
-1
```

see: testBit, countLeadingZeros

@class FiniteBits
class Bits b => FiniteBits b

Types whose values have a fixed number of bits.

The methods are [[finiteBitSize]], [[countLeadingZeros]] and
[[countTrailingZeros]], and only `finiteBitSize` is required. Every
fixed-width integer type, `Bool`, and the newtypes [[And]], [[Ior]], [[Xor]]
and [[Iff]] over such types are instances. `Integer` and `Natural` are not.
The class law is that `bitSizeMaybe` returns `Just (finiteBitSize x)`.

```haskell
>>> finiteBitSize (0 :: Int16)
16
>>> finiteBitSize (0 :: Integer)
error: No instance for (FiniteBits Integer)
```

see: Bits

@method finiteBitSize
finiteBitSize :: FiniteBits b => b -> Int

Returns the number of bits in the type.

The argument is not evaluated.

```haskell
>>> finiteBitSize (0 :: Int)
64
>>> finiteBitSize (undefined :: Word8)
8
```

see: bitSizeMaybe

@method countLeadingZeros
countLeadingZeros :: FiniteBits b => b -> Int
alias: countTrailingZeros

Counts the zero bits above the highest set bit. `countTrailingZeros` counts the zero bits below the lowest set bit.

Both return the full width for 0. GHC compiles them to a single machine
instruction where the CPU has one. For a nonzero `x`,
`finiteBitSize x - 1 - countLeadingZeros x` is the index of the highest set
bit, which is the integer base-2 logarithm for positive values.

```haskell
>>> countLeadingZeros (1 :: Word8)
7
>>> countTrailingZeros (8 :: Int32)
3
>>> countTrailingZeros (0 :: Int32)
32
>>> countLeadingZeros (-1 :: Int)
0
```

see: popCount, finiteBitSize

## Operators and helpers

The operators [[.^.]], [[.<<.]], [[.>>.]], [[!<<.]] and [[!>>.]] were added
in `base-4.17` (GHC 9.4) as shorter names for existing methods, and
[[oneBits]] in `base-4.16`.

@fn .^.
(.^.) :: Bits a => a -> a -> a

Returns the bitwise exclusive OR of two values, the same as [[xor]].

The operator is `infixl 6`.

```haskell
>>> 6 .^. 3 :: Int
5
>>> 0xFF .^. 0x0F :: Word8
240
```

see: xor

@fn .<<.
(.<<.) :: Bits a => a -> Int -> a
alias: .>>.

Shifts left by a non-negative number of bits, the same as [[shiftL]]. `.>>.` is [[shiftR]].

Both operators are `infixl 8`, so they bind tighter than the other bitwise
operators.

```haskell
>>> 1 .<<. 3 :: Int
8
>>> (-8) .>>. 1 :: Int
-4
>>> 0x2D .>>. 4 .&. 0x0F :: Word8
2
```

see: shiftL, !<<.

@fn !<<.
(!<<.) :: Bits a => a -> Int -> a
alias: !>>.

Shifts left without checking the shift amount, the same as [[unsafeShiftL]]. `!>>.` is [[unsafeShiftR]].

The amount must be non-negative and smaller than the width of the type.

```haskell
>>> 1 !<<. 3 :: Int
8
>>> (-8) !>>. 1 :: Int
-4
```

see: unsafeShiftL, .<<.

@fn oneBits
oneBits :: FiniteBits a => a

Returns the value with every bit set.

This is `complement zeroBits`, which is the maximum value for an unsigned type
and -1 for a signed one.

```haskell
>>> oneBits :: Word8
255
>>> oneBits :: Int
-1
```

see: zeroBits

@fn toIntegralSized
toIntegralSized :: (Integral a, Integral b, Bits a, Bits b) => a -> Maybe b

Converts between integral types, returning `Nothing` if the value does not fit in the target type.

This is a checked version of `fromIntegral`, which silently wraps. It uses
[[bitSizeMaybe]] and [[isSigned]] to avoid the conversion through `Integer`
where it can.

```haskell
>>> toIntegralSized (200 :: Int) :: Maybe Word8
Just 200
>>> toIntegralSized (300 :: Int) :: Maybe Word8
Nothing
>>> toIntegralSized (-1 :: Int) :: Maybe Word
Nothing
>>> fromIntegral (300 :: Int) :: Word8
44
```

see: numeric:fromIntegral

@fn bitDefault
bitDefault :: (Bits a, Num a) => Int -> a

Implements [[bit]] for a type that is also `Num`, as `shiftL 1 i`.

These defaults exist for writing `Bits` instances.

```haskell
>>> bitDefault 3 :: Integer
8
```

see: bit, testBitDefault, popCountDefault

@fn testBitDefault
testBitDefault :: (Bits a, Num a) => a -> Int -> Bool

Implements [[testBit]] for a type that is also `Num`, as `(x .&. bit i) /= 0`.

```haskell
>>> testBitDefault (4 :: Integer) 2
True
>>> testBitDefault (4 :: Integer) 1
False
```

see: testBit, bitDefault

@fn popCountDefault
popCountDefault :: (Bits a, Num a) => a -> Int

Implements [[popCount]] for a type that is also `Num` by clearing the lowest set bit until none is left.

The loop runs once per set bit, so it does not terminate on a negative value
of an unbounded type. Fixed-width types in `base` use a CPU instruction
instead.

```haskell
>>> popCountDefault (7 :: Integer)
3
>>> popCountDefault (0x80 :: Word8)
1
```

see: popCount

## Monoids

These newtypes give a bitwise operation a `Semigroup` and `Monoid` instance,
so that `foldMap` and `mconcat` can combine a collection of bit sets. They
appeared in `base-4.16`. Each one also has `Bits` and `FiniteBits` instances
that forward to the wrapped type.

@type And
newtype And a = And {getAnd :: a}
alias: getAnd

Wraps a value so that `<>` is bitwise AND.

`mempty` is [[oneBits]], so the `Monoid` instance needs `FiniteBits a`.

```haskell
>>> getAnd (foldMap And [0xF0, 0x3C :: Word8])
48
>>> mempty :: And Word8
And {getAnd = 255}
```

see: Ior, .&.

@type Ior
newtype Ior a = Ior {getIor :: a}
alias: getIor

Wraps a value so that `<>` is bitwise inclusive OR.

`mempty` is [[zeroBits]].

```haskell
>>> getIor (foldMap Ior [1, 2, 4 :: Int])
7
>>> Ior (5 :: Int) <> Ior 2
Ior {getIor = 7}
```

see: And, .|.

@type Xor
newtype Xor a = Xor {getXor :: a}
alias: getXor

Wraps a value so that `<>` is bitwise exclusive OR.

`mempty` is [[zeroBits]].

```haskell
>>> getXor (mconcat (map Xor [1, 2, 3, 4 :: Word8]))
4
```

see: Iff, xor

@type Iff
newtype Iff a = Iff {getIff :: a}
alias: getIff

Wraps a value so that `<>` is bitwise equivalence, the complement of exclusive OR.

A bit of the result is set when the two input bits are equal. `mempty` is
[[oneBits]], so the `Monoid` and `Semigroup` instances need `FiniteBits a`.

```haskell
>>> getIff (Iff (5 :: Word8) <> Iff 3)
249
>>> mempty :: Iff Word8
Iff {getIff = 255}
```

see: Xor
