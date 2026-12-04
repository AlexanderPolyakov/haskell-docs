---
title: Data.ByteString.Char8
summary: Strict byte strings viewed as sequences of 8-bit characters, with line, word and integer parsing helpers.
group: Text & bytes
order: 4
module: Data.ByteString.Char8
package: bytestring
imports: import Data.ByteString (ByteString); import qualified Data.ByteString as BS; import qualified Data.ByteString.Char8 as BC
links: data-bytestring, data-list
---

`Data.ByteString.Char8` works on the same strict `ByteString` type as
[[data-bytestring:]], but its functions take and return `Char` instead of
`Word8`. Each byte is read as the character with the same code, which is
Latin-1 (ISO 8859-1). The module is useful for ASCII protocols, headers,
CSV files and log lines, where writing `'\n'` is clearer than writing `10`.
It comes from the `bytestring` package, which ships with GHC.

The module is imported qualified, conventionally as `BC` or `C`, usually
next to [[data-bytestring:]]:

```haskell no-test
import Data.ByteString (ByteString)
import qualified Data.ByteString as BS
import qualified Data.ByteString.Char8 as BC
```

The examples on this page turn on `OverloadedStrings`.

## Truncation to 8 bits

A `ByteString` holds bytes, so a `Char` above `'\255'` cannot be stored.
Every function on this page that puts a `Char` into a byte string, including
[[pack]], [[cons]], [[singleton]], [[map]] and string literals with
`OverloadedStrings`, keeps only the low 8 bits of the code point and
discards the rest without any error. Functions that compare against a `Char`,
such as [[elem]] and [[split]], truncate it the same way, so they can match
an unrelated byte. Reading goes the other way, and each byte becomes the
`Char` with that code, so a UTF-8 encoded character comes back as several
Latin-1 characters.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> BC.pack "λ"
"\187"
>>> BC.unpack (BC.pack "héllo")
"h\233llo"
>>> BC.elem 'λ' "\187"
True
>>> BC.unpack "\xce\xbb"
"\206\187"
```

For text that is not ASCII, decode and encode UTF-8 with `Data.Text.Encoding`
and work with `Text` from [[data-text:]].

## Re-exported names

Functions that do not mention an element type are the same functions as in
[[data-bytestring:]] and are documented there. This module re-exports
[[BS.empty]], [[BS.append]], [[BS.concat]], [[BS.intercalate]],
[[BS.null]], [[BS.length]], [[BS.tail]], [[BS.init]], [[BS.reverse]],
[[BS.transpose]], [[BS.sort]], [[BS.take]], [[BS.takeEnd]], [[BS.drop]],
[[BS.dropEnd]], [[BS.splitAt]], [[BS.breakSubstring]], [[BS.group]],
[[BS.inits]], [[BS.tails]], [[BS.initsNE]], [[BS.tailsNE]],
[[BS.stripPrefix]], [[BS.stripSuffix]], [[BS.isPrefixOf]],
[[BS.isSuffixOf]], [[BS.isInfixOf]], [[BS.copy]], [[BS.packCString]],
[[BS.packCStringLen]], [[BS.useAsCString]], [[BS.useAsCStringLen]],
[[BS.fromStrict]], [[BS.toStrict]], and the I/O functions [[BS.getLine]],
[[BS.getContents]], [[BS.putStr]], [[BS.interact]], [[BS.readFile]],
[[BS.writeFile]], [[BS.appendFile]], [[BS.hGetLine]], [[BS.hGetContents]],
[[BS.hGet]], [[BS.hGetSome]], [[BS.hGetNonBlocking]], [[BS.hPut]],
[[BS.hPutStr]] and [[BS.hPutNonBlocking]], together with the type
[[BS.ByteString]].

Complexity, slicing and strictness are as described on
[[data-bytestring:]]. Every function below is the `Word8` function of the
same name with a conversion between `Char` and `Word8` at each element, and
the partial ones throw the same exceptions.

## Construction

@fn pack
pack :: String -> ByteString

Converts a `String` to a byte string, truncating each character to 8 bits.

Characters up to `'\255'` are stored exactly. Any other character loses its
high bits without an error, which garbles non-Latin-1 text. To store Unicode
text, encode it as UTF-8 with `Data.Text.Encoding.encodeUtf8` instead.

```haskell cont
>>> BC.pack "hello"
"hello"
>>> BC.pack "caf\233"
"caf\233"
>>> BC.pack "\8364"
"\172"
```

see: unpack, BS.pack

@fn unpack
unpack :: ByteString -> [Char]

Converts a byte string to a `String`, reading each byte as a Latin-1 character.

The list is produced lazily. UTF-8 input is not decoded, so each byte of a
multi-byte character becomes a separate `Char`.

```haskell cont
>>> BC.unpack "hello"
"hello"
>>> BC.unpack "\xe2\x82\xac"
"\226\130\172"
```

see: pack, BS.unpack

@fn singleton
singleton :: Char -> ByteString

Returns a byte string that contains one character, truncated to 8 bits.

```haskell cont
>>> BC.singleton 'a'
"a"
>>> BC.singleton '\256'
"\NUL"
```

see: pack, cons

@fn replicate
replicate :: Int -> Char -> ByteString

Returns a byte string of the given length that repeats one character.

A negative length gives the empty byte string.

```haskell cont
>>> BC.replicate 3 'x'
"xxx"
>>> BC.replicate 0 'x'
""
```

@fn unfoldr
unfoldr :: (a -> Maybe (Char, a)) -> a -> ByteString

Builds a byte string from a seed, adding characters until the function returns `Nothing`.

```haskell cont
>>> BC.unfoldr (\c -> if c > 'e' then Nothing else Just (c, succ c)) 'a'
"abcde"
```

see: unfoldrN, BS.unfoldr

@fn unfoldrN
unfoldrN :: Int -> (a -> Maybe (Char, a)) -> a -> (ByteString, Maybe a)

Builds a byte string of at most *n* characters from a seed, and returns the seed left over.

The second component is `Just` the next seed if the limit stopped the
unfolding, and `Nothing` if the function returned `Nothing` first.

```haskell cont
>>> BC.unfoldrN 3 (\c -> Just (c, succ c)) 'a'
("abc",Just 'd')
>>> BC.unfoldrN 9 (\c -> if c > 'b' then Nothing else Just (c, succ c)) 'a'
("ab",Nothing)
```

see: unfoldr, BS.unfoldrN

## Basic interface

@fn cons
cons :: Char -> ByteString -> ByteString

Returns a byte string with the character added at the front.

This copies the byte string and takes *O(n)* time. The character is
truncated to 8 bits.

```haskell cont
>>> BC.cons 'a' "bc"
"abc"
>>> BC.cons 'λ' "x"
"\187x"
```

see: snoc, BS.cons

@fn snoc
snoc :: ByteString -> Char -> ByteString

Returns a byte string with the character added at the end.

This copies the byte string and takes *O(n)* time.

```haskell cont
>>> BC.snoc "ab" 'c'
"abc"
```

see: cons, BS.snoc

@fn uncons
uncons :: ByteString -> Maybe (Char, ByteString)

Splits off the first character, or returns `Nothing` for an empty byte string.

```haskell cont
>>> BC.uncons "abc"
Just ('a',"bc")
>>> BC.uncons ""
Nothing
```

see: unsnoc, head

@fn unsnoc
unsnoc :: ByteString -> Maybe (ByteString, Char)

Splits off the last character, or returns `Nothing` for an empty byte string.

```haskell cont
>>> BC.unsnoc "abc"
Just ("ab",'c')
>>> BC.unsnoc ""
Nothing
```

see: uncons, last

@fn head
head :: ByteString -> Char
alias: last

Returns the first character. `last` returns the last character.

Both take *O(1)* time and throw an `ErrorCall` on an empty byte string. The
type has no `HasCallStack` constraint, so the reported call site is inside
the library. [[uncons]] and [[unsnoc]] are the total versions.

```haskell cont
>>> BC.head "abc"
'a'
>>> BC.last "abc"
'c'
>>> BC.head ""
*** Exception: Data.ByteString.head: empty ByteString
```

see: uncons, BS.head

## Indexing

@fn index
index :: ByteString -> Int -> Char

Returns the character at a zero-based position.

It takes *O(1)* time and throws an `ErrorCall` if the position is out of
range. [[indexMaybe]] is the total version.

```haskell cont
>>> BC.index "abc" 1
'b'
>>> BC.index "abc" 9
*** Exception: Data.ByteString.index: index too large: 9, length = 3
```

see: indexMaybe, BS.index

@fn indexMaybe
indexMaybe :: ByteString -> Int -> Maybe Char
alias: !?

Returns the character at a zero-based position, or `Nothing` if the position is out of range.

`(!?)` is an operator form of the same function.

```haskell cont
>>> BC.indexMaybe "abc" 1
Just 'b'
>>> "abc" BC.!? 5
Nothing
```

see: index

@fn elemIndex
elemIndex :: Char -> ByteString -> Maybe Int
alias: elemIndexEnd

Returns the position of the first occurrence of a character. `elemIndexEnd` returns the last.

```haskell cont
>>> BC.elemIndex 'n' "banana"
Just 2
>>> BC.elemIndexEnd 'n' "banana"
Just 4
>>> BC.elemIndex 'z' "banana"
Nothing
```

see: elemIndices, BS.elemIndex

@fn elemIndices
elemIndices :: Char -> ByteString -> [Int]

Returns the positions of every occurrence of a character, in ascending order.

```haskell cont
>>> BC.elemIndices 'n' "banana"
[2,4]
```

see: elemIndex, count

@fn findIndex
findIndex :: (Char -> Bool) -> ByteString -> Maybe Int
alias: findIndexEnd

Returns the position of the first character that satisfies the predicate. `findIndexEnd` returns the last.

```haskell cont
>>> BC.findIndex (== 'b') "abc"
Just 1
>>> BC.findIndexEnd (== 'a') "banana"
Just 5
```

see: findIndices, find

@fn findIndices
findIndices :: (Char -> Bool) -> ByteString -> [Int]

Returns the positions of every character that satisfies the predicate, in ascending order.

```haskell cont
>>> BC.findIndices (`elem` ("aeiou" :: String)) "banana"
[1,3,5]
```

see: findIndex

@fn count
count :: Char -> ByteString -> Int

Returns the number of times a character occurs.

Counting `'\n'` is a fast way to count lines.

```haskell cont
>>> BC.count '\n' "one\ntwo\n"
2
>>> BC.count 'a' "banana"
3
```

see: elemIndices, BS.count

## Transformations

@fn map
map :: (Char -> Char) -> ByteString -> ByteString

Applies a function to every character and returns the results as a new byte string.

Results above `'\255'` are truncated to 8 bits. `Data.Char.toUpper` is safe
for ASCII letters, but on Latin-1 letters such as `'ÿ'` it returns a
character outside the byte range.

```haskell cont
import Data.Char (toUpper)

>>> BC.map toUpper "hello"
"HELLO"
>>> BC.map succ "HAL"
"IBM"
```

see: BS.map

@fn intersperse
intersperse :: Char -> ByteString -> ByteString

Puts a character between every pair of adjacent characters.

```haskell cont
>>> BC.intersperse ' ' "abc"
"a b c"
```

see: BS.intersperse

## Folds

@fn foldl
foldl :: (a -> Char -> a) -> a -> ByteString -> a
alias: foldl'

Combines the characters from left to right with an accumulator.

`foldl'` evaluates the accumulator at each step and is the one to use for
numeric results.

```haskell cont
>>> BC.foldl' (\n c -> n * 10 + fromEnum c - fromEnum '0') 0 "123"
123
>>> BC.foldl (flip (:)) "" "abc"
"cba"
```

see: foldr, BS.foldl

@fn foldr
foldr :: (Char -> a -> a) -> a -> ByteString -> a
alias: foldr'

Combines the characters from right to left with an accumulator.

`foldr` is lazy in the accumulator and `foldr'` is strict.

```haskell cont
>>> BC.foldr (:) "" "abc"
"abc"
>>> BC.foldr' (\_ n -> n + 1) 0 "abc"
3
```

see: foldl, BS.foldr

@fn foldl1
foldl1 :: (Char -> Char -> Char) -> ByteString -> Char
alias: foldl1'

Folds from the left, using the first character as the starting accumulator.

`foldl1'` is the strict version. Both throw an `ErrorCall` on an empty byte
string.

```haskell cont
>>> BC.foldl1 max "hello"
'o'
>>> BC.foldl1' max "hello"
'o'
>>> BC.foldl1 max ""
*** Exception: Data.ByteString.foldl1: empty ByteString
```

see: foldl, BS.foldl1

@fn foldr1
foldr1 :: (Char -> Char -> Char) -> ByteString -> Char
alias: foldr1'

Folds from the right, using the last character as the starting accumulator.

`foldr1'` is the strict version. Both throw an `ErrorCall` on an empty byte
string.

```haskell cont
>>> BC.foldr1 min "hello"
'e'
>>> BC.foldr1' min "hello"
'e'
```

see: foldr, BS.foldr1

@fn concatMap
concatMap :: (Char -> ByteString) -> ByteString -> ByteString

Maps each character to a byte string and concatenates the results.

```haskell cont
>>> BC.concatMap (\c -> if c == '\n' then "\r\n" else BC.singleton c) "a\nb\n"
"a\r\nb\r\n"
```

see: map

@fn any
any :: (Char -> Bool) -> ByteString -> Bool
alias: all

Returns `True` if some character satisfies the predicate. `all` returns `True` if every character does.

On an empty byte string `any` returns `False` and `all` returns `True`.

```haskell cont
import Data.Char (isDigit)

>>> BC.all isDigit "2024"
True
>>> BC.any (== ' ') "no-spaces"
False
```

see: elem

@fn maximum
maximum :: ByteString -> Char
alias: minimum

Returns the largest character. `minimum` returns the smallest.

Both throw an `ErrorCall` on an empty byte string.

```haskell cont
>>> BC.maximum "hello"
'o'
>>> BC.minimum "hello"
'e'
>>> BC.maximum ""
*** Exception: Data.ByteString.maximum: empty ByteString
```

## Scans and accumulating maps

@fn scanl
scanl :: (Char -> Char -> Char) -> Char -> ByteString -> ByteString
alias: scanr

Returns the successive accumulator values of a left fold. `scanr` does the same for a right fold.

The result is one character longer than the input.

```haskell cont
>>> BC.scanl max 'a' "xbz"
"axxz"
>>> BC.scanr max 'a' "xbz"
"zzza"
```

see: scanl1, BS.scanl

@fn scanl1
scanl1 :: (Char -> Char -> Char) -> ByteString -> ByteString
alias: scanr1

Returns the successive accumulator values of [[foldl1]]. `scanr1` does the same for [[foldr1]].

The result has the same length as the input.

```haskell cont
>>> BC.scanl1 max "axbz"
"axxz"
>>> BC.scanr1 max "axbz"
"zzzz"
```

see: scanl

@fn mapAccumL
mapAccumL :: (acc -> Char -> (acc, Char)) -> acc -> ByteString -> (acc, ByteString)
alias: mapAccumR

Maps over the characters from left to right while threading an accumulator. `mapAccumR` goes from right to left.

```haskell cont
>>> BC.mapAccumL (\n c -> (n + 1, if even n then c else '_')) 0 "abcd"
(4,"a_c_")
>>> BC.mapAccumR (\n c -> (n + 1, if even n then c else '_')) 0 "abcd"
(4,"_b_d")
```

see: map, BS.mapAccumL

## Substrings

@fn takeWhile
takeWhile :: (Char -> Bool) -> ByteString -> ByteString
alias: takeWhileEnd

Returns the longest prefix whose characters satisfy the predicate. `takeWhileEnd` returns the longest such suffix.

```haskell cont
>>> BC.takeWhile (/= ':') "key: value"
"key"
>>> BC.takeWhileEnd (/= '.') "file.tar.gz"
"gz"
```

see: dropWhile, span

@fn dropWhile
dropWhile :: (Char -> Bool) -> ByteString -> ByteString
alias: dropWhileEnd

Removes the longest prefix whose characters satisfy the predicate. `dropWhileEnd` removes the longest such suffix.

```haskell cont
>>> BC.dropWhile (== ' ') "  x"
"x"
>>> BC.dropWhileEnd (== '\n') "x\n\n"
"x"
```

see: takeWhile, strip

@fn dropSpace
dropSpace :: ByteString -> ByteString

Removes leading whitespace.

Whitespace means space, `'\t'`, `'\n'`, `'\v'`, `'\f'`, `'\r'` and the
Latin-1 non-breaking space `'\160'`, the characters for which `isSpace`
returns `True` in the 8-bit range.

```haskell cont
>>> BC.dropSpace "\t x y "
"x y "
```

see: strip, dropWhile

@fn strip
strip :: ByteString -> ByteString

Removes leading and trailing whitespace.

Whitespace is defined as for [[dropSpace]]. The result is a slice of the
input.

```haskell cont
>>> BC.strip "\t x y \r\n"
"x y"
>>> BC.strip "   "
""
```

see: dropSpace, dropWhileEnd

@fn span
span :: (Char -> Bool) -> ByteString -> (ByteString, ByteString)

Splits a byte string at the first character that does not satisfy the predicate.

```haskell cont
>>> BC.span (/= '=') "key=value"
("key","=value")
```

see: break, spanEnd

@fn spanEnd
spanEnd :: (Char -> Bool) -> ByteString -> (ByteString, ByteString)

Splits a byte string before the longest suffix whose characters satisfy the predicate.

```haskell cont
>>> BC.spanEnd (== ' ') "x  "
("x","  ")
```

see: span, BS.spanEnd

@fn break
break :: (Char -> Bool) -> ByteString -> (ByteString, ByteString)

Splits a byte string at the first character that satisfies the predicate.

`break p` is `span (not . p)`. A predicate of the form `(== c)` runs with
`memchr`.

```haskell cont
>>> BC.break (== '=') "key=value"
("key","=value")
>>> BC.break (== '=') "novalue"
("novalue","")
```

see: span, breakEnd

@fn breakEnd
breakEnd :: (Char -> Bool) -> ByteString -> (ByteString, ByteString)

Splits a byte string after the last character that satisfies the predicate.

```haskell cont
>>> BC.breakEnd (== '.') "file.tar.gz"
("file.tar.","gz")
```

see: break, spanEnd

@fn groupBy
groupBy :: (Char -> Char -> Bool) -> ByteString -> [ByteString]

Splits a byte string into runs where each character is related to the first character of its run.

```haskell cont
>>> BC.groupBy (\a b -> (a == ' ') == (b == ' ')) "ab  cd"
["ab","  ","cd"]
```

see: BS.group, BS.groupBy

@fn split
split :: Char -> ByteString -> [ByteString]

Splits a byte string on every occurrence of a separator character.

The separators are removed. Adjacent separators produce empty pieces, and
an empty input gives an empty list. This is the usual way to split simple
CSV or colon-separated fields.

```haskell cont
>>> BC.split ',' "a,b,,c"
["a","b","","c"]
>>> BC.split ':' "/usr/bin:/bin"
["/usr/bin","/bin"]
>>> BC.split ',' ""
[]
```

see: splitWith, lines, BS.split

@fn splitWith
splitWith :: (Char -> Bool) -> ByteString -> [ByteString]

Splits a byte string on every character that satisfies the predicate.

Unlike [[words]], it keeps the empty pieces between adjacent separators.

```haskell cont
>>> BC.splitWith (`elem` (",;" :: String)) "a,b;c"
["a","b","c"]
>>> BC.splitWith (== ' ') "a  b"
["a","","b"]
```

see: split, words

## Lines and words

@fn lines
lines :: ByteString -> [ByteString]

Splits a byte string into lines at each `'\n'`.

The newlines are removed, and a final newline does not produce an empty last
line, as with the Prelude's `lines`. A `'\r'` before the newline is kept, so
for CRLF input you may need to strip it.

```haskell cont
>>> BC.lines "one\ntwo\n"
["one","two"]
>>> BC.lines "a\n\nb"
["a","","b"]
>>> BC.lines "a\r\nb"
["a\r","b"]
>>> BC.lines ""
[]
```

see: unlines, split

@fn unlines
unlines :: [ByteString] -> ByteString

Joins lines, adding a `'\n'` after each one.

```haskell cont
>>> BC.unlines ["one", "two"]
"one\ntwo\n"
>>> BC.unlines []
""
```

see: lines, unwords

@fn words
words :: ByteString -> [ByteString]

Splits a byte string into words separated by runs of whitespace.

Leading and trailing whitespace is ignored and no empty words are produced.
Whitespace is defined as for [[dropSpace]].

```haskell cont
>>> BC.words "  one two\tthree\n"
["one","two","three"]
>>> BC.words ""
[]
```

see: unwords, splitWith

@fn unwords
unwords :: [ByteString] -> ByteString

Joins words with a single space between each pair.

```haskell cont
>>> BC.unwords ["one", "two"]
"one two"
```

see: words, unlines

## Parsing numbers

@fn readInt
readInt :: ByteString -> Maybe (Int, ByteString)

Parses a decimal `Int` at the start of a byte string and returns it with the rest of the input.

An optional `+` or `-` sign may come first, followed by one or more ASCII
digits. Leading whitespace is not skipped, and the result is `Nothing` if no
digit is found. Parsing stops at the first non-digit, which is returned in the
rest. This is much faster than `read` on unpacked input.

In this version a number too large for `Int` wraps around silently instead
of failing. If the input may contain such numbers, use [[readInteger]] and
check the range.

```haskell cont
>>> BC.readInt "123abc"
Just (123,"abc")
>>> BC.readInt "-12"
Just (-12,"")
>>> BC.readInt " 12"
Nothing
>>> BC.readInt "99999999999999999999"
Just (7766279631452241919,"")
```

see: readInteger

@fn readInteger
readInteger :: ByteString -> Maybe (Integer, ByteString)

Parses a decimal `Integer` at the start of a byte string and returns it with the rest of the input.

The format is the same as for [[readInt]], and the result has no size limit.

```haskell cont
>>> BC.readInteger "-123456789012345678901234567890rest"
Just (-123456789012345678901234567890,"rest")
>>> BC.readInteger "abc"
Nothing
```

see: readInt

## Searching

@fn elem
elem :: Char -> ByteString -> Bool
alias: notElem

Returns `True` if the character occurs in the byte string. `notElem` returns `True` if it does not.

The character is truncated to 8 bits before the search, so a character
above `'\255'` can match an unrelated byte.

```haskell cont
>>> BC.elem 'b' "abc"
True
>>> BC.notElem 'z' "abc"
True
>>> BC.elem '\443' "\187"
True
```

see: elemIndex, count

@fn find
find :: (Char -> Bool) -> ByteString -> Maybe Char

Returns the first character that satisfies the predicate, or `Nothing`.

```haskell cont
>>> BC.find (> 'm') "hello"
Just 'o'
>>> BC.find (> 'z') "hello"
Nothing
```

see: findIndex, filter

@fn filter
filter :: (Char -> Bool) -> ByteString -> ByteString

Returns the characters that satisfy the predicate, in order.

```haskell cont
>>> BC.filter (/= ' ') "a b c"
"abc"
```

see: partition, BS.filter

@fn partition
partition :: (Char -> Bool) -> ByteString -> (ByteString, ByteString)

Splits the characters into those that satisfy the predicate and those that do not.

```haskell cont
>>> BC.partition (`elem` ("aeiou" :: String)) "education"
("euaio","dctn")
```

see: filter

## Zipping

@fn zip
zip :: ByteString -> ByteString -> [(Char, Char)]

Pairs the characters of two byte strings into a list.

The result is as long as the shorter input.

```haskell cont
>>> BC.zip "ab" "xyz"
[('a','x'),('b','y')]
```

see: zipWith, unzip

@fn zipWith
zipWith :: (Char -> Char -> a) -> ByteString -> ByteString -> [a]

Combines the characters of two byte strings pairwise into a list.

```haskell cont
>>> BC.zipWith (==) "abc" "abd"
[True,True,False]
```

see: packZipWith, zip

@fn packZipWith
packZipWith :: (Char -> Char -> Char) -> ByteString -> ByteString -> ByteString

Combines the characters of two byte strings pairwise into a new byte string.

```haskell cont
>>> BC.packZipWith max "abc" "bab"
"bbc"
```

see: zipWith

@fn unzip
unzip :: [(Char, Char)] -> (ByteString, ByteString)

Splits a list of character pairs into two byte strings.

```haskell cont
>>> BC.unzip [('a', 'x'), ('b', 'y')]
("ab","xy")
```

see: zip

## Output

@fn putStrLn
putStrLn :: ByteString -> IO ()

Writes the bytes to standard output, followed by a newline.

The bytes are written unchanged, and the newline is a single `'\n'` byte on
every platform.

```haskell cont
>>> BC.putStrLn "hello"
hello
```

see: hPutStrLn, BS.putStr

@fn hPutStrLn
hPutStrLn :: Handle -> ByteString -> IO ()

Writes the bytes to a handle, followed by a newline.

```haskell cont
import System.IO (stdout)

>>> BC.hPutStrLn stdout "hello"
hello
```

see: putStrLn, BS.hPut
