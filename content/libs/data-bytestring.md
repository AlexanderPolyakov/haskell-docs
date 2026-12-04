---
title: Data.ByteString
summary: Strict byte strings stored in packed buffers, with list-like operations on Word8 elements and binary file I/O.
group: Text & bytes
order: 3
module: Data.ByteString
package: bytestring
imports: import Data.ByteString (ByteString); import qualified Data.ByteString as BS; import qualified Data.ByteString.Char8 as BC; import qualified Data.ByteString.Lazy as BL; import Data.Word (Word8)
links: data-bytestring-char8, data-list
---

A `ByteString` is an immutable sequence of bytes stored in a single packed
buffer. It is the type to use for binary data, network protocols, file
contents of unknown encoding and any text that is already encoded, such as
UTF-8 that you only pass through. The module comes from the `bytestring`
package, which ships with GHC.

Most names clash with the Prelude, so the module is imported qualified,
conventionally as `BS` (or `B`), with the type imported unqualified:

```haskell no-test
import Data.ByteString (ByteString)
import qualified Data.ByteString as BS
```

The examples on this page turn on `OverloadedStrings`, which lets a string
literal stand for a `ByteString`. A literal is converted by truncating each
`Char` to its low 8 bits, so only ASCII literals mean what they appear to
mean. `Show` prints a `ByteString` as a string literal, with every byte
treated as a Latin-1 character.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> BS.pack [104, 105, 0, 255]
"hi\NUL\255"
>>> BS.unpack "hi"
[104,105]
>>> BS.length "λ"
1
```

## Data model and complexity

A `ByteString` is a pointer into a pinned buffer together with an offset and
a length. Slicing operations such as [[take]], [[drop]], [[splitAt]],
[[tail]] and [[init]] return a new view of the same buffer, so they take
*O(1)* time and allocate no bytes. Operations that produce new content, such
as [[cons]], [[snoc]], [[append]] and [[map]], copy the bytes and take *O(n)*
time. Building a large value by repeated `cons` or `append` is therefore
quadratic. Use [[data-bytestring-builder:]] or [[concat]] for that.

Because a slice keeps its whole parent buffer alive, a small piece cut out of
a large input holds on to the large input. [[copy]] makes an independent
copy when this matters.

Functions that take elements see them as `Word8` values. The module
[[data-bytestring-char8:]] provides the same operations with `Char` elements
for ASCII and Latin-1 data, on the same `ByteString` type. For Unicode text
use `Text` from [[data-text:]] and convert at the edges with
`Data.Text.Encoding`.

## Strict and lazy byte strings

This module provides *strict* byte strings, which are read and held in
memory in one piece. `Data.ByteString.Lazy` (conventionally `BL`) provides a
lazy `ByteString` made of a list of strict chunks, which can represent
streams and very large data and is the result type of
[[data-bytestring-builder:toLazyByteString]]. The two types have the same
name in different modules, and [[fromStrict]] and [[toStrict]] convert
between them.

The partial functions on this page ([[head]], [[last]], [[tail]], [[init]],
[[index]], [[maximum]], [[minimum]] and the `1`-suffixed folds) throw an
`ErrorCall` on an empty input and carry a `HasCallStack` constraint.

## The type

@type ByteString
data ByteString

Represents a strict, immutable sequence of bytes in a packed buffer.

The constructor is not exported from this module. `ByteString` has instances
of `Eq`, `Ord`, `Show`, `Read`, `Semigroup`, `Monoid`, `IsString` and
`NFData`, among others. `Ord` compares byte by byte, which is the same as
comparing the `Word8` lists, and `<>` is [[append]]. The `IsString` instance
truncates each `Char` to 8 bits, like [[BC.pack]].

```haskell cont
>>> "abc" < ("abd" :: ByteString)
True
>>> "ab" <> "cd" :: ByteString
"abcd"
>>> mempty :: ByteString
""
>>> read "\"x\\255\"" :: ByteString
"x\255"
```

see: StrictByteString, data-bytestring-char8:pack

@type StrictByteString
type StrictByteString = ByteString

Names the strict `ByteString` type in code that also uses the lazy one.

`Data.ByteString.Lazy` exports a matching `LazyByteString` synonym, so the
two can be told apart without qualified type names.

```haskell cont
>>> BS.length ("abc" :: BS.StrictByteString)
3
```

## Construction

@value empty
empty :: ByteString

Returns the empty byte string.

It is equal to `mempty` and to the literal `""`.

```haskell cont
>>> BS.empty
""
>>> BS.null BS.empty
True
```

see: null, singleton

@fn singleton
singleton :: Word8 -> ByteString

Returns a byte string that contains one byte.

```haskell cont
>>> BS.singleton 65
"A"
>>> BS.length (BS.singleton 0)
1
```

see: pack, cons

@fn pack
pack :: [Word8] -> ByteString

Converts a list of bytes to a byte string.

The list is traversed twice, once to find its length and once to copy, so it
must be finite. The result takes *O(n)* time to build.

```haskell cont
>>> BS.pack [72, 101, 108, 108, 111]
"Hello"
>>> BS.pack []
""
```

see: unpack, data-bytestring-char8:pack

@fn unpack
unpack :: ByteString -> [Word8]

Converts a byte string to a list of its bytes.

The list is produced lazily, so taking a prefix of it does not unpack the
whole buffer.

```haskell cont
>>> BS.unpack "Hi!"
[72,105,33]
>>> take 2 (BS.unpack (BS.replicate 1000000 7))
[7,7]
```

see: pack, data-bytestring-char8:unpack

@fn replicate
replicate :: Int -> Word8 -> ByteString

Returns a byte string of the given length with every byte set to the given value.

A negative length gives the empty byte string.

```haskell cont
>>> BS.replicate 3 120
"xxx"
>>> BS.replicate (-1) 120
""
```

@fn unfoldr
unfoldr :: (a -> Maybe (Word8, a)) -> a -> ByteString

Builds a byte string from a seed, adding bytes until the function returns `Nothing`.

The function receives the current seed and returns either the next byte and
a new seed, or `Nothing` to stop. The output must be finite. If you know an
upper bound on the length, [[unfoldrN]] is faster.

```haskell cont
>>> BS.unfoldr (\n -> if n > 3 then Nothing else Just (n, n + 1)) 0
"\NUL\SOH\STX\ETX"
>>> BS.unfoldr (\c -> if c > 100 then Nothing else Just (c, c + 1)) 97
"abcd"
```

see: unfoldrN

@fn unfoldrN
unfoldrN :: Int -> (a -> Maybe (Word8, a)) -> a -> (ByteString, Maybe a)

Builds a byte string of at most *n* bytes from a seed, and returns the seed left over.

The second component is `Just` the next seed if the limit stopped the
unfolding, and `Nothing` if the function returned `Nothing` first. Because
the buffer is allocated once at size *n*, this is faster than [[unfoldr]].

```haskell cont
>>> BS.unfoldrN 3 (\c -> Just (c, c + 1)) 65
("ABC",Just 68)
>>> BS.unfoldrN 5 (\c -> if c > 67 then Nothing else Just (c, c + 1)) 65
("ABC",Nothing)
```

see: unfoldr

## Basic interface

@fn cons
cons :: Word8 -> ByteString -> ByteString

Returns a byte string with the byte added at the front.

Unlike `(:)` on lists, `cons` copies the whole byte string, so it takes
*O(n)* time. To build a byte string one byte at a time, use a
[[data-bytestring-builder:Builder]] or [[unfoldr]].

```haskell cont
>>> BS.cons 97 "bc"
"abc"
>>> BS.cons 0 ""
"\NUL"
```

see: snoc, uncons

@fn snoc
snoc :: ByteString -> Word8 -> ByteString

Returns a byte string with the byte added at the end.

This copies the byte string and takes *O(n)* time.

```haskell cont
>>> BS.snoc "ab" 99
"abc"
```

see: cons, unsnoc

@fn append
append :: ByteString -> ByteString -> ByteString

Concatenates two byte strings.

This is the same as `<>`. It copies both arguments into a new buffer and
takes *O(n + m)* time, except that an empty argument returns the other one
unchanged.

```haskell cont
>>> BS.append "foo" "bar"
"foobar"
>>> "foo" <> "bar" :: ByteString
"foobar"
```

see: concat

@fn uncons
uncons :: ByteString -> Maybe (Word8, ByteString)

Splits off the first byte, or returns `Nothing` for an empty byte string.

This is the total way to take a byte string apart from the front. It takes
*O(1)* time because the rest is a slice of the same buffer.

```haskell cont
>>> BS.uncons "abc"
Just (97,"bc")
>>> BS.uncons ""
Nothing
```

see: unsnoc, head

@fn unsnoc
unsnoc :: ByteString -> Maybe (ByteString, Word8)

Splits off the last byte, or returns `Nothing` for an empty byte string.

It takes *O(1)* time.

```haskell cont
>>> BS.unsnoc "abc"
Just ("ab",99)
>>> BS.unsnoc ""
Nothing
```

see: uncons, last

@fn head
head :: HasCallStack => ByteString -> Word8
alias: last

Returns the first byte. `last` returns the last byte.

Both take *O(1)* time and throw an `ErrorCall` on an empty byte string.
[[uncons]] and [[unsnoc]] are the total versions.

```haskell cont
>>> BS.head "abc"
97
>>> BS.last "abc"
99
>>> BS.head ""
*** Exception: Data.ByteString.head: empty ByteString
```

see: uncons, unsnoc, index

@fn tail
tail :: HasCallStack => ByteString -> ByteString
alias: init

Returns all bytes after the first. `init` returns all bytes but the last.

Both take *O(1)* time and throw an `ErrorCall` on an empty byte string. If
an empty input is possible, use [[drop]] `1` and [[dropEnd]] `1`, which
return `""` instead.

```haskell cont
>>> BS.tail "abc"
"bc"
>>> BS.init "abc"
"ab"
>>> BS.null (BS.tail "")
*** Exception: Data.ByteString.tail: empty ByteString
>>> BS.drop 1 ""
""
```

see: uncons, drop

@fn null
null :: ByteString -> Bool

Returns `True` if the byte string has no bytes.

It takes *O(1)* time.

```haskell cont
>>> BS.null ""
True
>>> BS.null "\NUL"
False
```

@fn length
length :: ByteString -> Int

Returns the number of bytes.

The length is stored, so this takes *O(1)* time. It counts bytes, which
differs from the number of characters in UTF-8 text.

```haskell cont
>>> BS.length "hello"
5
>>> BS.length (BC.pack "\955")
1
```

## Indexing

@fn index
index :: HasCallStack => ByteString -> Int -> Word8

Returns the byte at a zero-based position.

It takes *O(1)* time and throws an `ErrorCall` if the index is negative or
not less than the length. [[indexMaybe]] is the total version.

```haskell cont
>>> BS.index "abc" 1
98
>>> BS.index "abc" 5
*** Exception: Data.ByteString.index: index too large: 5, length = 3
```

see: indexMaybe, head

@fn indexMaybe
indexMaybe :: ByteString -> Int -> Maybe Word8
alias: !?

Returns the byte at a zero-based position, or `Nothing` if the position is out of range.

`(!?)` is an operator form of the same function, with the same argument order.

```haskell cont
>>> BS.indexMaybe "abc" 0
Just 97
>>> "abc" BS.!? 3
Nothing
>>> "abc" BS.!? (-1)
Nothing
```

see: index

@fn elemIndex
elemIndex :: Word8 -> ByteString -> Maybe Int
alias: elemIndexEnd

Returns the position of the first occurrence of a byte. `elemIndexEnd` returns the last.

Both return `Nothing` when the byte does not occur. `elemIndex` uses
`memchr`, so it is fast on long inputs.

```haskell cont
>>> BS.elemIndex 97 "banana"
Just 1
>>> BS.elemIndexEnd 97 "banana"
Just 5
>>> BS.elemIndex 122 "banana"
Nothing
```

see: elemIndices, findIndex

@fn elemIndices
elemIndices :: Word8 -> ByteString -> [Int]

Returns the positions of every occurrence of a byte, in ascending order.

```haskell cont
>>> BS.elemIndices 97 "banana"
[1,3,5]
>>> BS.elemIndices 10 ""
[]
```

see: elemIndex, count

@fn findIndex
findIndex :: (Word8 -> Bool) -> ByteString -> Maybe Int
alias: findIndexEnd

Returns the position of the first byte that satisfies the predicate. `findIndexEnd` returns the last.

```haskell cont
>>> BS.findIndex (> 98) "abcd"
Just 2
>>> BS.findIndexEnd (== 97) "banana"
Just 5
>>> BS.findIndex (> 200) "abcd"
Nothing
```

see: findIndices, find

@fn findIndices
findIndices :: (Word8 -> Bool) -> ByteString -> [Int]

Returns the positions of every byte that satisfies the predicate, in ascending order.

```haskell cont
>>> BS.findIndices (> 98) "abcd"
[2,3]
```

see: findIndex, elemIndices

@fn count
count :: Word8 -> ByteString -> Int

Returns the number of times a byte occurs.

This is faster than `length . elemIndices` and does not allocate a list.

```haskell cont
>>> BS.count 97 "banana"
3
>>> BS.count 10 "one\ntwo\nthree\n"
3
```

see: elemIndices

## Transformations

@fn map
map :: (Word8 -> Word8) -> ByteString -> ByteString

Applies a function to every byte and returns the results as a new byte string.

```haskell cont
>>> BS.map (+ 1) "HAL"
"IBM"
>>> BS.map (\w -> if w >= 97 && w <= 122 then w - 32 else w) "abc-1"
"ABC-1"
```

see: concatMap

@fn reverse
reverse :: ByteString -> ByteString

Returns the bytes in reverse order.

```haskell cont
>>> BS.reverse "stressed"
"desserts"
```

@fn intersperse
intersperse :: Word8 -> ByteString -> ByteString

Puts a byte between every pair of adjacent bytes.

```haskell cont
>>> BS.intersperse 44 "abc"
"a,b,c"
>>> BS.intersperse 44 "a"
"a"
```

see: intercalate

@fn intercalate
intercalate :: ByteString -> [ByteString] -> ByteString

Joins a list of byte strings with a separator between each pair.

The result is allocated once at its final size.

```haskell cont
>>> BS.intercalate ", " ["a", "b", "c"]
"a, b, c"
>>> BS.intercalate ", " []
""
```

see: concat, intersperse

@fn transpose
transpose :: [ByteString] -> [ByteString]

Transposes the rows and columns of a list of byte strings.

Shorter rows are skipped once they run out, as with `Data.List.transpose`.

```haskell cont
>>> BS.transpose ["abc", "de"]
["ad","be","c"]
>>> BS.transpose ["ab", "", "c"]
["ac","b"]
```

@fn sort
sort :: ByteString -> ByteString

Sorts the bytes in ascending order.

Because there are only 256 possible values, the function uses a counting
sort, which takes *O(n)* time.

```haskell cont
>>> BS.sort "hello"
"ehllo"
>>> BS.sort (BS.pack [3, 1, 2])
"\SOH\STX\ETX"
```

## Folds

@fn foldl
foldl :: (a -> Word8 -> a) -> a -> ByteString -> a
alias: foldl'

Combines the bytes from left to right with an accumulator.

`foldl'` evaluates the accumulator at each step and is the one to use for
sums and counts. `foldl` builds a chain of unevaluated applications, as on
lists.

```haskell cont
>>> BS.foldl' (\acc w -> acc * 256 + fromIntegral w) 0 (BS.pack [1, 0]) :: Int
256
>>> BS.foldl (flip (:)) [] "abc"
[99,98,97]
```

see: foldr, foldl1

@fn foldr
foldr :: (Word8 -> a -> a) -> a -> ByteString -> a
alias: foldr'

Combines the bytes from right to left with an accumulator.

`foldr` is lazy in the accumulator, so a function that does not always use
its second argument can stop early, and building a list with it produces the
list on demand. `foldr'` is strict in the accumulator and walks the buffer
from the end.

```haskell cont
>>> BS.foldr (:) [] "ab"
[97,98]
>>> take 3 (BS.foldr (:) [] (BS.replicate 1000000 1))
[1,1,1]
>>> BS.foldr' (\w acc -> fromIntegral w + acc) 0 "ab" :: Int
195
```

see: foldl, foldr1

@fn foldl1
foldl1 :: HasCallStack => (Word8 -> Word8 -> Word8) -> ByteString -> Word8
alias: foldl1'

Folds from the left, using the first byte as the starting accumulator.

`foldl1'` is the strict version. Both throw an `ErrorCall` on an empty byte
string.

```haskell cont
>>> BS.foldl1 max "hello"
111
>>> BS.foldl1' (-) (BS.pack [10, 3, 2])
5
>>> BS.foldl1 max ""
*** Exception: Data.ByteString.foldl1: empty ByteString
```

see: foldl, foldr1

@fn foldr1
foldr1 :: HasCallStack => (Word8 -> Word8 -> Word8) -> ByteString -> Word8
alias: foldr1'

Folds from the right, using the last byte as the starting accumulator.

`foldr1'` is the strict version. Both throw an `ErrorCall` on an empty byte
string.

```haskell cont
>>> BS.foldr1 (-) (BS.pack [10, 3, 2])
9
>>> BS.foldr1' min "hello"
101
```

see: foldr, foldl1

@fn concat
concat :: [ByteString] -> ByteString

Concatenates a list of byte strings.

The total length is computed first and the result is allocated once, so
`concat` takes *O(n)* time in the total size. This is the usual way to join
many pieces.

```haskell cont
>>> BS.concat ["ab", "", "cd"]
"abcd"
>>> BS.concat []
""
```

see: append, intercalate

@fn concatMap
concatMap :: (Word8 -> ByteString) -> ByteString -> ByteString

Maps each byte to a byte string and concatenates the results.

```haskell cont
>>> BS.concatMap (\w -> BS.pack [w, w]) "abc"
"aabbcc"
```

see: map, concat

@fn any
any :: (Word8 -> Bool) -> ByteString -> Bool
alias: all

Returns `True` if some byte satisfies the predicate. `all` returns `True` if every byte does.

Both stop at the first byte that decides the result. On an empty byte
string `any` returns `False` and `all` returns `True`.

```haskell cont
>>> BS.any (== 0) "a\NULb"
True
>>> BS.all (< 128) "plain ASCII"
True
>>> BS.all (< 128) ""
True
```

see: elem

@fn maximum
maximum :: HasCallStack => ByteString -> Word8
alias: minimum

Returns the largest byte. `minimum` returns the smallest.

Both throw an `ErrorCall` on an empty byte string.

```haskell cont
>>> BS.maximum "hello"
111
>>> BS.minimum "hello"
101
>>> BS.maximum ""
*** Exception: Data.ByteString.maximum: empty ByteString
```

## Scans and accumulating maps

@fn scanl
scanl :: (Word8 -> Word8 -> Word8) -> Word8 -> ByteString -> ByteString
alias: scanr

Returns the successive accumulator values of a left fold. `scanr` does the same for a right fold.

The result is one byte longer than the input, because it includes the
starting value. Arithmetic wraps around at 256, as it does for every
`Word8`.

```haskell cont
>>> BS.unpack (BS.scanl (+) 0 (BS.pack [1, 2, 3]))
[0,1,3,6]
>>> BS.unpack (BS.scanr (+) 0 (BS.pack [1, 2, 3]))
[6,5,3,0]
>>> BS.unpack (BS.scanl (+) 250 (BS.pack [10]))
[250,4]
```

see: scanl1, foldl

@fn scanl1
scanl1 :: (Word8 -> Word8 -> Word8) -> ByteString -> ByteString
alias: scanr1

Returns the successive accumulator values of [[foldl1]]. `scanr1` does the same for [[foldr1]].

The result has the same length as the input. On an empty input both return
an empty byte string.

```haskell cont
>>> BS.unpack (BS.scanl1 (+) (BS.pack [1, 2, 3]))
[1,3,6]
>>> BS.unpack (BS.scanr1 (+) (BS.pack [1, 2, 3]))
[6,5,3]
>>> BS.scanl1 (+) ""
""
```

see: scanl

@fn mapAccumL
mapAccumL :: (acc -> Word8 -> (acc, Word8)) -> acc -> ByteString -> (acc, ByteString)
alias: mapAccumR

Maps over the bytes from left to right while threading an accumulator. `mapAccumR` goes from right to left.

The function receives the accumulator and a byte, and returns the new
accumulator and the replacement byte. The result is the final accumulator
and the new byte string.

```haskell cont
>>> BS.mapAccumL (\n w -> (n + 1, w + n)) 0 "aaa"
(3,"abc")
>>> BS.mapAccumR (\n w -> (n + 1, w + n)) 0 "aaa"
(3,"cba")
```

see: map, scanl

## Substrings

@fn take
take :: Int -> ByteString -> ByteString
alias: takeEnd

Returns the first *n* bytes. `takeEnd` returns the last *n* bytes.

The result is a slice of the input, so it takes *O(1)* time. If *n* is
larger than the length, the whole byte string is returned, and a negative
*n* gives the empty byte string.

```haskell cont
>>> BS.take 3 "haskell"
"has"
>>> BS.takeEnd 4 "haskell"
"kell"
>>> BS.take 10 "abc"
"abc"
>>> BS.take (-1) "abc"
""
```

see: drop, splitAt

@fn drop
drop :: Int -> ByteString -> ByteString
alias: dropEnd

Returns the byte string without its first *n* bytes. `dropEnd` removes the last *n* bytes.

The result is a slice of the input, so it takes *O(1)* time. Out-of-range
counts are clamped, as for [[take]].

```haskell cont
>>> BS.drop 3 "haskell"
"kell"
>>> BS.dropEnd 4 "haskell"
"has"
>>> BS.drop 10 "abc"
""
```

see: take, splitAt

@fn splitAt
splitAt :: Int -> ByteString -> (ByteString, ByteString)

Splits a byte string at a position, returning the parts before and after it.

`splitAt n bs` is `(take n bs, drop n bs)` and takes *O(1)* time.

```haskell cont
>>> BS.splitAt 3 "foobar"
("foo","bar")
>>> BS.splitAt 10 "abc"
("abc","")
>>> BS.splitAt (-2) "abc"
("","abc")
```

see: take, drop, span

@fn takeWhile
takeWhile :: (Word8 -> Bool) -> ByteString -> ByteString
alias: takeWhileEnd

Returns the longest prefix whose bytes satisfy the predicate. `takeWhileEnd` returns the longest such suffix.

```haskell cont
>>> BS.takeWhile (/= 32) "hello world"
"hello"
>>> BS.takeWhileEnd (/= 47) "path/to/file"
"file"
```

see: dropWhile, span

@fn dropWhile
dropWhile :: (Word8 -> Bool) -> ByteString -> ByteString
alias: dropWhileEnd

Removes the longest prefix whose bytes satisfy the predicate. `dropWhileEnd` removes the longest such suffix.

```haskell cont
>>> BS.dropWhile (== 32) "   indented"
"indented"
>>> BS.dropWhileEnd (== 10) "line\n\n"
"line"
```

see: takeWhile, data-bytestring-char8:strip

@fn span
span :: (Word8 -> Bool) -> ByteString -> (ByteString, ByteString)

Splits a byte string at the first byte that does not satisfy the predicate.

`span p bs` is `(takeWhile p bs, dropWhile p bs)`. Both parts are slices of
the input.

```haskell cont
>>> BS.span (/= 47) "a/b/c"
("a","/b/c")
>>> BS.span (> 0) "abc"
("abc","")
```

see: break, spanEnd

@fn spanEnd
spanEnd :: (Word8 -> Bool) -> ByteString -> (ByteString, ByteString)

Splits a byte string before the longest suffix whose bytes satisfy the predicate.

The second component is the suffix, so `spanEnd p bs` is
`(dropWhileEnd p bs, takeWhileEnd p bs)`.

```haskell cont
>>> BS.spanEnd (== 32) "ab  "
("ab","  ")
```

see: span, breakEnd

@fn break
break :: (Word8 -> Bool) -> ByteString -> (ByteString, ByteString)

Splits a byte string at the first byte that satisfies the predicate.

`break p` is `span (not . p)`. A predicate of the form `(== w)` is
recognised and runs with `memchr`.

```haskell cont
>>> BS.break (== 47) "a/b/c"
("a","/b/c")
>>> BS.break (== 0) "abc"
("abc","")
```

see: span, breakEnd, breakSubstring

@fn breakEnd
breakEnd :: (Word8 -> Bool) -> ByteString -> (ByteString, ByteString)

Splits a byte string after the last byte that satisfies the predicate.

`breakEnd p` is `spanEnd (not . p)`. It is useful for splitting off a file
extension or the last path component.

```haskell cont
>>> BS.breakEnd (== 47) "a/b/c"
("a/b/","c")
>>> BS.breakEnd (== 47) "abc"
("","abc")
```

see: break, spanEnd

@fn breakSubstring
breakSubstring :: ByteString -> ByteString -> (ByteString, ByteString)

Splits a byte string at the first occurrence of a pattern.

The first argument is the pattern. The second component of the result starts
with the pattern, or is empty if the pattern does not occur. A one-byte
pattern is searched with `memchr` and longer ones with a rolling hash, so the
search is close to linear in the input. To split on every occurrence, call
the function repeatedly on the remainder.

```haskell cont
>>> BS.breakSubstring "lo" "hello world"
("hel","lo world")
>>> BS.breakSubstring "xyz" "hello"
("hello","")
```

see: isInfixOf, break

@fn group
group :: ByteString -> [ByteString]

Splits a byte string into runs of equal adjacent bytes.

Concatenating the result gives back the input. Each piece is a slice of the
input.

```haskell cont
>>> BS.group "aabccc"
["aa","b","ccc"]
>>> BS.group ""
[]
```

see: groupBy

@fn groupBy
groupBy :: (Word8 -> Word8 -> Bool) -> ByteString -> [ByteString]

Splits a byte string into runs where each byte is related to the first byte of its run.

The predicate compares the first byte of the current run with each later
byte, as `Data.List.groupBy` does. It does not compare neighbours.

```haskell cont
>>> BS.groupBy (\a b -> b == a + 1) "abcxyz"
["ab","c","xy","z"]
>>> BS.groupBy (\a b -> (a < 58) == (b < 58)) "12ab34"
["12","ab","34"]
```

see: group, splitWith

@fn split
split :: Word8 -> ByteString -> [ByteString]

Splits a byte string on every occurrence of a separator byte.

The separators are removed. Adjacent separators produce empty pieces, and a
trailing separator produces a final empty piece. An empty input gives an
empty list. The pieces are slices of the input.

```haskell cont
>>> BS.split 44 "a,b,,c"
["a","b","","c"]
>>> BS.split 10 "a\nb\n"
["a","b",""]
>>> BS.split 10 ""
[]
```

see: splitWith, data-bytestring-char8:lines

@fn splitWith
splitWith :: (Word8 -> Bool) -> ByteString -> [ByteString]

Splits a byte string on every byte that satisfies the predicate.

The behaviour at the edges matches [[split]].

```haskell cont
>>> BS.splitWith (\w -> w == 44 || w == 59) "a,b;c"
["a","b","c"]
>>> BS.splitWith (== 44) ""
[]
```

see: split

@fn inits
inits :: ByteString -> [ByteString]
alias: tails

Returns all prefixes, shortest first. `tails` returns all suffixes, longest first.

Each result is a slice of the input, and both lists include the empty byte
string and the whole input.

```haskell cont
>>> BS.inits "abc"
["","a","ab","abc"]
>>> BS.tails "abc"
["abc","bc","c",""]
```

see: initsNE

@fn initsNE
initsNE :: ByteString -> NonEmpty ByteString
alias: tailsNE

Returns all prefixes as a non-empty list. `tailsNE` returns all suffixes as a non-empty list.

These are [[inits]] and [[tails]] with a result type that records that the
list is never empty.

```haskell cont
>>> BS.initsNE "ab"
"" :| ["a","ab"]
>>> BS.tailsNE "ab"
"ab" :| ["b",""]
```

see: inits

@fn stripPrefix
stripPrefix :: ByteString -> ByteString -> Maybe ByteString
alias: stripSuffix

Removes a prefix and returns the rest, or `Nothing` if the prefix is absent. `stripSuffix` removes a suffix.

```haskell cont
>>> BS.stripPrefix "foo" "foobar"
Just "bar"
>>> BS.stripSuffix ".hs" "Main.hs"
Just "Main"
>>> BS.stripPrefix "x" "Main.hs"
Nothing
```

see: isPrefixOf

## Predicates

@fn isPrefixOf
isPrefixOf :: ByteString -> ByteString -> Bool
alias: isSuffixOf

Returns `True` if the first byte string is a prefix of the second. `isSuffixOf` tests for a suffix.

The comparison uses `memcmp`. The empty byte string is a prefix and a suffix
of everything.

```haskell cont
>>> BS.isPrefixOf "GET " "GET /index.html"
True
>>> BS.isSuffixOf ".html" "GET /index.html"
True
>>> BS.isPrefixOf "" "abc"
True
```

see: stripPrefix, isInfixOf

@fn isInfixOf
isInfixOf :: ByteString -> ByteString -> Bool

Returns `True` if the first byte string occurs anywhere in the second.

It is implemented with [[breakSubstring]].

```haskell cont
>>> BS.isInfixOf "ell" "hello"
True
>>> BS.isInfixOf "" "abc"
True
>>> BS.isInfixOf "xyz" "abc"
False
```

see: breakSubstring

@fn isValidUtf8
isValidUtf8 :: ByteString -> Bool

Returns `True` if the bytes are well-formed UTF-8.

The check rejects overlong encodings, surrogates and code points above
U+10FFFF, and uses SIMD instructions where available. It is the quick way to
validate input before decoding it as `Text`.

```haskell cont
>>> BS.isValidUtf8 "\xce\xbb"
True
>>> BS.isValidUtf8 "\xff"
False
>>> BS.isValidUtf8 ""
True
```

## Searching

@fn elem
elem :: Word8 -> ByteString -> Bool
alias: notElem

Returns `True` if the byte occurs in the byte string. `notElem` returns `True` if it does not.

```haskell cont
>>> BS.elem 10 "line\n"
True
>>> BS.notElem 10 "line\n"
False
```

see: elemIndex, count

@fn find
find :: (Word8 -> Bool) -> ByteString -> Maybe Word8

Returns the first byte that satisfies the predicate, or `Nothing`.

```haskell cont
>>> BS.find (> 100) "abcxyz"
Just 120
>>> BS.find (> 200) "abc"
Nothing
```

see: findIndex, filter

@fn filter
filter :: (Word8 -> Bool) -> ByteString -> ByteString

Returns the bytes that satisfy the predicate, in order.

```haskell cont
>>> BS.filter (/= 32) "a b c"
"abc"
>>> BS.filter (< 128) "caf\233"
"caf"
```

see: partition, find

@fn partition
partition :: (Word8 -> Bool) -> ByteString -> (ByteString, ByteString)

Splits the bytes into those that satisfy the predicate and those that do not.

The relative order within each part is preserved. `partition p bs` is
`(filter p bs, filter (not . p) bs)`.

```haskell cont
>>> BS.partition (< 100) "abcdef"
("abc","def")
>>> BS.partition even (BS.pack [1, 2, 3, 4])
("\STX\EOT","\SOH\ETX")
```

see: filter, span

## Zipping

@fn zip
zip :: ByteString -> ByteString -> [(Word8, Word8)]

Pairs the bytes of two byte strings into a list.

The result is as long as the shorter input.

```haskell cont
>>> BS.zip "ab" "xyz"
[(97,120),(98,121)]
```

see: zipWith, unzip

@fn zipWith
zipWith :: (Word8 -> Word8 -> a) -> ByteString -> ByteString -> [a]

Combines the bytes of two byte strings pairwise into a list.

The result is as long as the shorter input. If the function returns bytes
and you want a `ByteString`, [[packZipWith]] avoids the intermediate list.

```haskell cont
>>> BS.zipWith (\a b -> fromIntegral a + fromIntegral b) "\1\2" "\10\20\30" :: [Int]
[11,22]
>>> BS.zipWith (==) "abc" "abd"
[True,True,False]
```

see: packZipWith, zip

@fn packZipWith
packZipWith :: (Word8 -> Word8 -> Word8) -> ByteString -> ByteString -> ByteString

Combines the bytes of two byte strings pairwise into a new byte string.

The result is as long as the shorter input. XOR-ing two buffers is a common
use.

```haskell cont
import Data.Bits (xor)

>>> BS.unpack (BS.packZipWith xor (BS.pack [1, 2, 3]) (BS.pack [3, 3, 3]))
[2,1,0]
>>> BS.packZipWith (+) "\1\2" "\10\20\30"
"\v\SYN"
```

see: zipWith

@fn unzip
unzip :: [(Word8, Word8)] -> (ByteString, ByteString)

Splits a list of byte pairs into two byte strings.

```haskell cont
>>> BS.unzip [(97, 120), (98, 121)]
("ab","xy")
```

see: zip

## Copying and C strings

@fn copy
copy :: ByteString -> ByteString

Returns a copy of the byte string in a buffer of its own.

The result is equal to the input. Use it when you keep a small slice of a
large byte string, such as one field of a big file, so that the large buffer
can be garbage-collected.

```haskell cont
>>> let field = BS.copy (BS.take 3 (BS.replicate 1000000 65))
>>> field
"AAA"
>>> BS.copy "abc" == "abc"
True
```

see: take

@fn packCString
packCString :: CString -> IO ByteString

Copies a NUL-terminated C string into a new byte string.

The terminating NUL is not included, and the copy stops at the first NUL.
The C memory can be freed after the call returns.

```haskell cont
>>> BS.useAsCString "hello" BS.packCString
"hello"
>>> BS.useAsCString "a\NULb" BS.packCString
"a"
```

see: packCStringLen, useAsCString

@fn packCStringLen
packCStringLen :: CStringLen -> IO ByteString

Copies a C buffer of the given length into a new byte string.

Embedded NUL bytes are kept, because the length is given explicitly.

```haskell cont
>>> BS.useAsCStringLen "a\NULb" BS.packCStringLen
"a\NULb"
```

see: packCString, useAsCStringLen

@fn useAsCString
useAsCString :: ByteString -> (CString -> IO a) -> IO a

Runs an action with a NUL-terminated copy of the byte string.

The copy is freed when the action returns, so the pointer must not escape
it. A `ByteString` is not NUL-terminated in memory, which is why the copy is
needed. If the byte string contains a NUL byte, C code will see only the part
before it.

```haskell cont
import Foreign.C.String (peekCAString)

>>> BS.useAsCString "abc" peekCAString
"abc"
```

see: useAsCStringLen, packCString

@fn useAsCStringLen
useAsCStringLen :: ByteString -> (CStringLen -> IO a) -> IO a

Runs an action with a pointer to the bytes and their length.

The pointer is valid only during the action and points to a copy, so the C
side may not modify the original. Use this for C functions that take a
buffer and a length.

```haskell cont
>>> BS.useAsCStringLen "hello" (\(_, n) -> pure n)
5
```

see: useAsCString, packCStringLen

## File paths

@fn fromFilePath
fromFilePath :: FilePath -> IO ByteString

Encodes a file path with the file system encoding, giving the bytes the operating system uses.

On POSIX systems a file name is a sequence of bytes, and GHC maps those
bytes to a `String` with the locale's file system encoding (usually UTF-8
with escapes for invalid bytes). This function reverses that mapping, so it
round-trips names that are not valid in the locale.

```haskell cont
>>> BS.fromFilePath "dir/file.txt"
"dir/file.txt"
```

see: toFilePath

@fn toFilePath
toFilePath :: ByteString -> IO FilePath

Decodes bytes as a file path with the file system encoding.

This is the inverse of [[fromFilePath]].

```haskell cont
>>> BS.toFilePath "dir/file.txt"
"dir/file.txt"
>>> BS.fromFilePath "a/b" >>= BS.toFilePath
"a/b"
```

see: fromFilePath

## Strict and lazy

@fn fromStrict
fromStrict :: ByteString -> BL.ByteString

Converts a strict byte string to a lazy one.

The result is a single chunk that shares the buffer, so this takes *O(1)*
time. The function is defined in `Data.ByteString.Lazy` and re-exported here.

```haskell cont
>>> BS.fromStrict "abc"
"abc"
>>> BL.length (BS.fromStrict "abc")
3
```

see: toStrict

@fn toStrict
toStrict :: BL.ByteString -> ByteString

Converts a lazy byte string to a strict one.

This forces the whole lazy byte string and copies its chunks into one
buffer, so it takes *O(n)* time and memory for the full contents. A lazy
byte string with a single chunk is returned without copying.

```haskell cont
>>> BS.toStrict (BL.fromChunks ["ab", "cd"])
"abcd"
```

see: fromStrict

## I/O

These functions read and write raw bytes. They do not decode or encode text
and do not translate line endings, whatever the handle's encoding and
newline mode are set to. The reading functions in this module are strict, so
for very large or unbounded input use `Data.ByteString.Lazy` or read in
chunks with [[hGetSome]].

@fn getLine
getLine :: IO ByteString

Reads a line from standard input, without the trailing newline.

The line ends at a `'\n'` byte. A `'\r'` before it is kept. At end of input
the function throws an `IOError` for which `isEOFError` is `True`.

```haskell no-test
main :: IO ()
main = do
  name <- BS.getLine
  BS.putStr ("Hello, " <> name <> "\n")
```

see: hGetLine, getContents

@fn getContents
getContents :: IO ByteString

Reads all of standard input into one byte string.

The read is strict, so the call returns only at end of input. For a stream,
use the lazy `getContents` from `Data.ByteString.Lazy`.

```haskell no-test
main :: IO ()
main = do
  input <- BS.getContents
  print (BS.count 10 input)
```

see: hGetContents, interact

@fn putStr
putStr :: ByteString -> IO ()

Writes the bytes to standard output.

No newline is added. [[BC.putStrLn]] adds one.

```haskell cont
>>> BS.putStr "hello\n"
hello
```

see: hPut, data-bytestring-char8:putStrLn

@fn interact
interact :: (ByteString -> ByteString) -> IO ()

Reads all of standard input, applies the function, and writes the result to standard output.

The input is read strictly, so no output appears before end of input.

```haskell no-test
main :: IO ()
main = BS.interact (BS.filter (/= 13))
```

see: getContents

@fn readFile
readFile :: FilePath -> IO ByteString

Reads a whole file into memory.

The file is opened in binary mode, read completely and closed before the
function returns, so there are no lazy I/O surprises. Errors such as a
missing file are thrown as `IOError`.

```haskell cont
>>> BS.writeFile "/tmp/hsdocs-data-bytestring-io" "line 1\nline 2\n"
>>> BS.readFile "/tmp/hsdocs-data-bytestring-io"
"line 1\nline 2\n"
>>> BS.readFile "/tmp/hsdocs-data-bytestring-missing"
*** Exception: /tmp/hsdocs-data-bytestring-missing: withBinaryFile: does not exist (No such file or directory)
```

see: writeFile, hGetContents

@fn writeFile
writeFile :: FilePath -> ByteString -> IO ()

Writes the bytes to a file, replacing its contents.

The file is created if it does not exist.

```haskell cont
>>> BS.writeFile "/tmp/hsdocs-data-bytestring-io" "\0\1\2"
>>> BS.length <$> BS.readFile "/tmp/hsdocs-data-bytestring-io"
3
```

see: appendFile, readFile

@fn appendFile
appendFile :: FilePath -> ByteString -> IO ()

Appends the bytes to the end of a file.

The file is created if it does not exist.

```haskell cont
>>> BS.writeFile "/tmp/hsdocs-data-bytestring-io" "one\n"
>>> BS.appendFile "/tmp/hsdocs-data-bytestring-io" "two\n"
>>> BS.readFile "/tmp/hsdocs-data-bytestring-io"
"one\ntwo\n"
```

see: writeFile

@fn hGetLine
hGetLine :: Handle -> IO ByteString

Reads a line from a handle, without the trailing `'\n'`.

Only `'\n'` ends a line, and a `'\r'` before it is kept, even if the handle's
newline mode is CRLF. At end of file it throws an `IOError` for which
`isEOFError` is `True`.

```haskell cont
import System.IO

>>> BS.writeFile "/tmp/hsdocs-data-bytestring-io" "one\r\ntwo\n"
>>> h <- openBinaryFile "/tmp/hsdocs-data-bytestring-io" ReadMode
>>> BS.hGetLine h
"one\r"
>>> BS.hGetLine h
"two"
>>> BS.hGetLine h
*** Exception: /tmp/hsdocs-data-bytestring-io: Data.ByteString.hGetLine: end of file
>>> hClose h
```

see: getLine, data-bytestring-char8:lines

@fn hGetContents
hGetContents :: Handle -> IO ByteString

Reads everything remaining on a handle and then closes the handle.

The read is strict. Any later read from the handle throws an exception
because the handle is closed.

```haskell cont
>>> BS.writeFile "/tmp/hsdocs-data-bytestring-io" "abc"
>>> h <- openBinaryFile "/tmp/hsdocs-data-bytestring-io" ReadMode
>>> BS.hGetContents h
"abc"
>>> hIsClosed h
True
```

see: readFile, hGet

@fn hGet
hGet :: Handle -> Int -> IO ByteString

Reads exactly *n* bytes from a handle, or fewer if end of file comes first.

The call blocks until *n* bytes are available or the handle reaches end of
file. At end of file it returns an empty byte string. A negative *n* throws
an `IOError`.

```haskell cont
>>> BS.writeFile "/tmp/hsdocs-data-bytestring-io" "abcdef"
>>> h <- openBinaryFile "/tmp/hsdocs-data-bytestring-io" ReadMode
>>> BS.hGet h 4
"abcd"
>>> BS.hGet h 4
"ef"
>>> BS.hGet h 4
""
>>> hClose h
```

see: hGetSome, hGetNonBlocking

@fn hGetSome
hGetSome :: Handle -> Int -> IO ByteString

Reads up to *n* bytes, returning as soon as any data is available.

It blocks only when no data is available at all, and returns an empty byte
string at end of file. This is the function to use for sockets and pipes,
where waiting for a full buffer would stall.

```haskell cont
>>> BS.writeFile "/tmp/hsdocs-data-bytestring-io" "abc"
>>> h <- openBinaryFile "/tmp/hsdocs-data-bytestring-io" ReadMode
>>> BS.hGetSome h 100
"abc"
>>> BS.hGetSome h 100
""
>>> hClose h
```

see: hGet, hGetNonBlocking

@fn hGetNonBlocking
hGetNonBlocking :: Handle -> Int -> IO ByteString

Reads up to *n* bytes that are available now, without blocking.

If no data is available, the result is empty. On Windows the function
behaves like [[hGet]] and may block.

```haskell cont
>>> BS.writeFile "/tmp/hsdocs-data-bytestring-io" "abc"
>>> h <- openBinaryFile "/tmp/hsdocs-data-bytestring-io" ReadMode
>>> BS.hGetNonBlocking h 2
"ab"
>>> hClose h
```

see: hGetSome

@fn hPut
hPut :: Handle -> ByteString -> IO ()
alias: hPutStr

Writes the bytes to a handle. `hPutStr` is another name for the same function.

The bytes are written unchanged, whatever the handle's encoding is.

```haskell cont
>>> h <- openBinaryFile "/tmp/hsdocs-data-bytestring-io" WriteMode
>>> BS.hPut h "abc"
>>> BS.hPutStr h "def"
>>> hClose h
>>> BS.readFile "/tmp/hsdocs-data-bytestring-io"
"abcdef"
```

see: putStr, hPutNonBlocking

@fn hPutNonBlocking
hPutNonBlocking :: Handle -> ByteString -> IO ByteString

Writes as many bytes as possible without blocking and returns the bytes that were not written.

An empty result means that everything was written. On Windows the function
behaves like [[hPut]] and always returns an empty byte string.

```haskell cont
>>> h <- openBinaryFile "/tmp/hsdocs-data-bytestring-io" WriteMode
>>> BS.hPutNonBlocking h "abc"
""
>>> hClose h
>>> System.Directory.removeFile "/tmp/hsdocs-data-bytestring-io"
```

see: hPut
