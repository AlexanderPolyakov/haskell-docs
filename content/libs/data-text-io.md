---
title: Data.Text.IO and Encoding
summary: Reading and writing Text through handles, converting between Text and bytes, and parsing numbers from Text.
group: Text & bytes
order: 2
module: Data.Text.IO, Data.Text.Encoding, Data.Text.Read
package: text
imports: import Data.Text (Text); import qualified Data.Text as T; import qualified Data.Text.IO as TIO; import qualified Data.Text.Encoding as TE; import qualified Data.Text.Read as TR; import qualified Data.ByteString as BS; import System.IO; import System.Directory (removeFile)
links: data-text, system-io, data-bytestring
---

The `text` package, which ships with GHC, provides three modules that
connect the [[data-text:]] type to the outside world.

- `Data.Text.IO` reads and writes `Text` through file handles, decoding and
  encoding with the handle's text encoding.
- `Data.Text.Encoding` converts between `Text` and `ByteString` in UTF-8,
  UTF-16, UTF-32, Latin-1 and ASCII, without any handle involved.
- `Data.Text.Read` parses integers and floating-point numbers from the start
  of a `Text`.

All three are imported qualified. The usual aliases are `TIO`, `TE` and
`TR`, and the examples below assume them along with `T` for `Data.Text`:

```haskell no-test
import Data.Text (Text)
import qualified Data.Text as T
import qualified Data.Text.IO as TIO
import qualified Data.Text.Encoding as TE
import qualified Data.Text.Read as TR
```

## Which encoding

`Data.Text.IO` decodes with the encoding set on the handle, which by default
comes from the process locale. That is UTF-8 on most Linux and macOS
systems, but a container with `LANG=C`, or a Windows console, can use a
different encoding, and then a file with non-ASCII characters fails to
decode. When the encoding of a file is fixed by a format or a protocol, read
the bytes with `Data.ByteString.readFile` and decode them with
[[decodeUtf8']], or call `hSetEncoding` on the handle before reading. Network
data and data in binary formats arrive as `ByteString` and always need
`Data.Text.Encoding`.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TE.encodeUtf8 "caf\233"
"caf\195\169"
>>> TE.decodeUtf8' "caf\195\169"
Right "caf\233"
>>> TE.decodeUtf8' "caf\233"
Left Cannot decode byte '\xe9': Data.Text.Encoding: Invalid UTF-8 stream
```

With `OverloadedStrings`, a string literal can also be a `ByteString`. Each
character of such a literal becomes one byte, so write non-ASCII bytes as
escapes like `"\195\169"`, as above.

## Text I/O

@fn readFile
readFile :: FilePath -> IO Text

Reads a whole file into a `Text`, decoding it with the locale encoding.

The file is read strictly. The whole contents are in memory and the file
is closed when the action returns. A byte sequence that is invalid in the
encoding throws an `IOException`. The handle's newline mode applies, so on
Windows `"\r\n"` is read as `"\n"` by default.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TIO.writeFile "/tmp/hsdocs-data-text-io-read.txt" "first\nsecond\n"
>>> TIO.readFile "/tmp/hsdocs-data-text-io-read.txt"
"first\nsecond\n"
>>> fmap T.lines (TIO.readFile "/tmp/hsdocs-data-text-io-read.txt")
["first","second"]
>>> removeFile "/tmp/hsdocs-data-text-io-read.txt"
```

For files too large to hold in memory, `Data.Text.Lazy.IO.readFile` reads
lazily in chunks. For a known encoding, read bytes with `BS.readFile` and
decode them with [[decodeUtf8']].

see: writeFile, hGetContents, decodeUtf8'

@fn writeFile
writeFile :: FilePath -> Text -> IO ()

Writes a `Text` to a file, replacing its contents and encoding with the locale encoding.

The file is created if it does not exist. A character that the encoding
cannot represent throws an `IOException`.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TIO.writeFile "/tmp/hsdocs-data-text-io-write.txt" "one\n"
>>> TIO.writeFile "/tmp/hsdocs-data-text-io-write.txt" "two\n"
>>> TIO.readFile "/tmp/hsdocs-data-text-io-write.txt"
"two\n"
>>> removeFile "/tmp/hsdocs-data-text-io-write.txt"
```

To write UTF-8 regardless of the locale, use `BS.writeFile path
(TE.encodeUtf8 t)`.

see: appendFile, readFile, encodeUtf8

@fn appendFile
appendFile :: FilePath -> Text -> IO ()

Appends a `Text` to the end of a file, creating the file if it does not exist.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TIO.writeFile "/tmp/hsdocs-data-text-io-append.txt" "one\n"
>>> TIO.appendFile "/tmp/hsdocs-data-text-io-append.txt" "two\n"
>>> TIO.readFile "/tmp/hsdocs-data-text-io-append.txt"
"one\ntwo\n"
>>> removeFile "/tmp/hsdocs-data-text-io-append.txt"
```

see: writeFile

@fn hGetContents
hGetContents :: Handle -> IO Text

Reads everything remaining on a handle into a `Text` and closes the handle.

Reading is strict, so the action does not return until it reaches the end
of the input. This differs from `System.IO.hGetContents`, which returns a
lazy `String` and reads on demand. The handle's encoding and newline mode
apply.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> BS.writeFile "/tmp/hsdocs-data-text-io-latin1.txt" "caf\233\n"
>>> h <- openFile "/tmp/hsdocs-data-text-io-latin1.txt" ReadMode
>>> hSetEncoding h latin1
>>> TIO.hGetContents h
"caf\233\n"
>>> hIsClosed h
True
```

With the wrong encoding on the handle, decoding fails with an
`IOException`:

```haskell
>>> h <- openFile "/tmp/hsdocs-data-text-io-latin1.txt" ReadMode
>>> hSetEncoding h utf8
>>> TIO.hGetContents h
*** Exception: /tmp/hsdocs-data-text-io-latin1.txt: hGetContents: invalid argument (cannot decode byte sequence starting from 233)
>>> removeFile "/tmp/hsdocs-data-text-io-latin1.txt"
```

see: hGetChunk, readFile, getContents

@fn hGetChunk
hGetChunk :: Handle -> IO Text

Reads the next chunk of text from a handle, returning the empty text at end of input.

The size of a chunk depends on how much data the handle's buffer holds, so
do not rely on it. A loop that calls `hGetChunk` until it returns an empty
text processes a large input in bounded memory.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TIO.writeFile "/tmp/hsdocs-data-text-io-chunk.txt" "small file\n"
>>> h <- openFile "/tmp/hsdocs-data-text-io-chunk.txt" ReadMode
>>> TIO.hGetChunk h
"small file\n"
>>> TIO.hGetChunk h
""
>>> hClose h
>>> removeFile "/tmp/hsdocs-data-text-io-chunk.txt"
```

see: hGetContents, hGetLine

@fn hGetLine
hGetLine :: Handle -> IO Text

Reads one line from a handle, without the newline.

At end of input it throws an `IOException` that satisfies
`System.IO.Error.isEOFError`, so check `hIsEOF` first or catch the
exception.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TIO.writeFile "/tmp/hsdocs-data-text-io-line.txt" "first\nsecond\n"
>>> h <- openFile "/tmp/hsdocs-data-text-io-line.txt" ReadMode
>>> TIO.hGetLine h
"first"
>>> TIO.hGetLine h
"second"
>>> TIO.hGetLine h
*** Exception: /tmp/hsdocs-data-text-io-line.txt: hGetLine: end of file
>>> hClose h
>>> removeFile "/tmp/hsdocs-data-text-io-line.txt"
```

see: getLine, hGetChunk

@fn hPutStr
hPutStr :: Handle -> Text -> IO ()

Writes a `Text` to a handle, encoding it with the handle's encoding.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TIO.hPutStr stdout "no newline"
no newline
>>> TIO.hPutStr stdout "a\nb\n"
a
b
```

see: hPutStrLn, putStr

@fn hPutStrLn
hPutStrLn :: Handle -> Text -> IO ()

Writes a `Text` followed by a newline to a handle.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TIO.hPutStrLn stdout "to stdout"
to stdout
```

A common use is writing error messages with `TIO.hPutStrLn stderr`.

see: hPutStr, putStrLn

@fn putStr
putStr :: Text -> IO ()

Writes a `Text` to standard output.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TIO.putStr "one\ntwo\n"
one
two
```

see: putStrLn, hPutStr

@fn putStrLn
putStrLn :: Text -> IO ()

Writes a `Text` followed by a newline to standard output.

Unlike `print`, it writes the characters themselves, without quotes or
escapes.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TIO.putStrLn "hello"
hello
>>> print ("hello" :: Text)
"hello"
```

see: putStr, hPutStrLn

@fn getLine
getLine :: IO Text

Reads one line from standard input, without the newline.

At end of input it throws an `IOException`, as [[hGetLine]] does.

```haskell no-test
main :: IO ()
main = do
  TIO.putStr "Name: "
  hFlush stdout
  name <- TIO.getLine
  TIO.putStrLn ("Hello, " <> T.strip name)
```

see: hGetLine, getContents

@fn getContents
getContents :: IO Text

Reads all of standard input into a `Text`.

The read is strict, so nothing is returned until standard input reaches
end of file. For a program that should respond line by line, use
[[getLine]] in a loop or `Data.Text.Lazy.IO.getContents`.

```haskell no-test
main :: IO ()
main = do
  input <- TIO.getContents
  print (length (T.lines input))
```

see: hGetContents, interact

@fn interact
interact :: (Text -> Text) -> IO ()

Reads all of standard input, applies a function to it, and writes the result to standard output.

Because the input is read strictly, no output appears until the input has
ended. That suits filters in a pipeline and does not suit interactive
programs.

```haskell no-test
main :: IO ()
main = TIO.interact T.toUpper
```

see: getContents

## Decoding bytes

@fn decodeUtf8'
decodeUtf8' :: ByteString -> Either UnicodeException Text
module: Data.Text.Encoding

Decodes UTF-8 bytes into a `Text`, or returns `Left` if the input is not valid UTF-8.

This is the safe way to decode data from outside the program. The error
value is a `UnicodeException` from `Data.Text.Encoding.Error`, and its
`Show` instance describes the first invalid byte. Overlong encodings and
encoded surrogates count as invalid.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TE.decodeUtf8' "caf\195\169"
Right "caf\233"
>>> TE.decodeUtf8' "\255"
Left Cannot decode byte '\xff': Data.Text.Encoding: Invalid UTF-8 stream
>>> either (const "invalid") id (TE.decodeUtf8' "\192\128")
"invalid"
```

see: decodeUtf8, decodeUtf8Lenient, encodeUtf8

@fn decodeUtf8
decodeUtf8 :: ByteString -> Text
module: Data.Text.Encoding

Decodes UTF-8 bytes into a `Text`, and throws a `UnicodeException` if the input is not valid UTF-8.

The exception is thrown from pure code when the result is evaluated, which
can be far from the call, and it can only be caught in `IO` with
`Control.Exception.evaluate` and `catch`. Use it only on bytes that are
known to be valid, such as the output of [[encodeUtf8]]. For anything read
from a file, a socket or a user, use [[decodeUtf8']] to get an `Either`, or
[[decodeUtf8Lenient]] to replace invalid bytes.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TE.decodeUtf8 "h\195\169"
"h\233"
>>> T.length (TE.decodeUtf8 "a\255")
*** Exception: Cannot decode byte '\xff': Data.Text.Encoding: Invalid UTF-8 stream
```

see: decodeUtf8', decodeUtf8Lenient, decodeUtf8With

@fn decodeUtf8Lenient
decodeUtf8Lenient :: ByteString -> Text
module: Data.Text.Encoding

Decodes UTF-8 bytes into a `Text`, replacing each invalid byte with `U+FFFD`.

This function never fails. It is the same as `decodeUtf8With lenientDecode`.
Use it when you want to display or log data whatever its quality, and use
[[decodeUtf8']] when invalid input should be reported.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TE.decodeUtf8Lenient "ok"
"ok"
>>> TE.decodeUtf8Lenient "a\255\254z"
"a\65533\65533z"
```

see: decodeUtf8', decodeUtf8With

@fn decodeUtf8With
decodeUtf8With :: OnDecodeError -> ByteString -> Text
module: Data.Text.Encoding

Decodes UTF-8 bytes into a `Text`, calling an error handler for each invalid byte.

`OnDecodeError` is a function type from `Data.Text.Encoding.Error`. It
receives a description and the offending byte, and returns `Nothing` to
drop the byte or `Just c` to insert *c* in its place. It may also throw.
`Data.Text.Encoding.Error` provides `strictDecode`, which throws,
`lenientDecode`, which inserts `U+FFFD`, and `ignore`, which drops the byte.

```haskell
{-# LANGUAGE OverloadedStrings #-}
import Data.Text.Encoding.Error (ignore, lenientDecode)

>>> TE.decodeUtf8With lenientDecode "a\255z"
"a\65533z"
>>> TE.decodeUtf8With ignore "a\255z"
"az"
>>> TE.decodeUtf8With (\_ _ -> Just '?') "a\255z"
"a?z"
```

see: decodeUtf8Lenient, decodeUtf8'

@fn decodeLatin1
decodeLatin1 :: ByteString -> Text
module: Data.Text.Encoding

Decodes ISO-8859-1 (Latin-1) bytes into a `Text`.

Every byte maps to the code point with the same value, so this function
never fails and gives a result for any input. It does not handle
Windows-1252, which differs from Latin-1 in bytes 128 to 159.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TE.decodeLatin1 "caf\233"
"caf\233"
>>> TE.decodeLatin1 "\255"
"\255"
```

see: decodeASCII, decodeUtf8'

@fn decodeASCII
decodeASCII :: ByteString -> Text
module: Data.Text.Encoding

Decodes ASCII bytes into a `Text`, and throws an error if a byte is outside the ASCII range.

In `text-2.0.2` this function is partial. It calls `error` on the first
byte of 128 or above, and the message gives its value and position. Use
[[decodeASCII']] to get a `Maybe`, or [[decodeLatin1]] if every byte should
be accepted.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TE.decodeASCII "plain"
"plain"
>>> T.length (TE.decodeASCII "a\255")
*** Exception: decodeASCII: detected non-ASCII codepoint 255 at position 1
```

see: decodeASCII', decodeASCIIPrefix, decodeLatin1

@fn decodeASCII'
decodeASCII' :: ByteString -> Maybe Text
module: Data.Text.Encoding

Decodes ASCII bytes into a `Text`, or returns `Nothing` if any byte is outside the ASCII range.

The check is done several bytes at a time, so it is fast. The function was
added in `text-2.0.2`.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TE.decodeASCII' "plain"
Just "plain"
>>> TE.decodeASCII' "a\255"
Nothing
```

see: decodeASCII, decodeASCIIPrefix

@fn decodeASCIIPrefix
decodeASCIIPrefix :: ByteString -> (Text, ByteString)
module: Data.Text.Encoding

Decodes the longest ASCII prefix of a `ByteString` and returns it with the remaining bytes.

The remainder starts at the first byte of 128 or above, or is empty if all
bytes are ASCII. Parsers can use it as a fast path before falling back to a
full UTF-8 decoder. The function was added in `text-2.0.2`.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TE.decodeASCIIPrefix "abc\255z"
("abc","\255z")
>>> TE.decodeASCIIPrefix "abc"
("abc","")
```

see: decodeASCII'

@fn decodeUtf16LE
decodeUtf16LE :: ByteString -> Text
alias: decodeUtf16BE
module: Data.Text.Encoding

Decodes little-endian UTF-16 bytes into a `Text`. `decodeUtf16BE` decodes big-endian UTF-16.

Both functions throw a `UnicodeException` on invalid input, such as an
unpaired surrogate or an odd number of bytes. Use [[decodeUtf16LEWith]] to
handle errors. A byte order mark at the start is not removed.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TE.decodeUtf16LE "h\0\233\0"
"h\233"
>>> TE.decodeUtf16BE "\0h\0\233"
"h\233"
>>> T.length (TE.decodeUtf16LE "h\0\0\216")
*** Exception: Cannot decode input: Data.Text.Internal.Encoding.Fusion.streamUtf16LE: Invalid UTF-16LE stream
```

see: decodeUtf16LEWith, encodeUtf16LE

@fn decodeUtf16LEWith
decodeUtf16LEWith :: OnDecodeError -> ByteString -> Text
alias: decodeUtf16BEWith
module: Data.Text.Encoding

Decodes little-endian UTF-16 bytes, calling an error handler on invalid input. `decodeUtf16BEWith` decodes big-endian UTF-16.

The handler works as for [[decodeUtf8With]].

```haskell
{-# LANGUAGE OverloadedStrings #-}
import Data.Text.Encoding.Error (lenientDecode)

>>> TE.decodeUtf16LEWith lenientDecode "h\0\0\216"
"h\65533\65533"
>>> TE.decodeUtf16BEWith lenientDecode "\0h"
"h"
```

see: decodeUtf16LE

@fn decodeUtf32LE
decodeUtf32LE :: ByteString -> Text
alias: decodeUtf32BE
module: Data.Text.Encoding

Decodes little-endian UTF-32 bytes into a `Text`. `decodeUtf32BE` decodes big-endian UTF-32.

Both functions throw a `UnicodeException` on invalid input, such as a value
above `0x10FFFF` or a length that is not a multiple of four.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TE.decodeUtf32LE "a\0\0\0"
"a"
>>> TE.decodeUtf32BE "\0\0\0a"
"a"
>>> T.length (TE.decodeUtf32LE "a\0\0")
*** Exception: Cannot decode input: Data.Text.Internal.Encoding.Fusion.streamUtf32LE: Invalid UTF-32LE stream
```

see: decodeUtf32LEWith, encodeUtf32LE

@fn decodeUtf32LEWith
decodeUtf32LEWith :: OnDecodeError -> ByteString -> Text
alias: decodeUtf32BEWith
module: Data.Text.Encoding

Decodes little-endian UTF-32 bytes, calling an error handler on invalid input. `decodeUtf32BEWith` decodes big-endian UTF-32.

The handler works as for [[decodeUtf8With]], and it is called once for
each byte of an invalid code unit.

```haskell
{-# LANGUAGE OverloadedStrings #-}
import Data.Text.Encoding.Error (lenientDecode)

>>> TE.decodeUtf32BEWith lenientDecode "\0\0\0a\255\255\255\255"
"a\65533\65533\65533\65533"
>>> TE.decodeUtf32LEWith lenientDecode "a\0\0\0"
"a"
```

see: decodeUtf32LE

## Encoding text

@fn encodeUtf8
encodeUtf8 :: Text -> ByteString
module: Data.Text.Encoding

Encodes a `Text` as UTF-8 bytes.

Because `Text` is stored as UTF-8, this is a single copy of the underlying
array and takes *O(n)* time. It never fails.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TE.encodeUtf8 "caf\233"
"caf\195\169"
>>> BS.length (TE.encodeUtf8 "caf\233")
5
>>> TE.decodeUtf8 (TE.encodeUtf8 "round trip")
"round trip"
```

see: decodeUtf8', encodeUtf8Builder

@fn encodeUtf16LE
encodeUtf16LE :: Text -> ByteString
alias: encodeUtf16BE
module: Data.Text.Encoding

Encodes a `Text` as little-endian UTF-16. `encodeUtf16BE` encodes big-endian UTF-16.

No byte order mark is written.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TE.encodeUtf16LE "h\233"
"h\NUL\233\NUL"
>>> TE.encodeUtf16BE "h\233"
"\NULh\NUL\233"
```

see: decodeUtf16LE

@fn encodeUtf32LE
encodeUtf32LE :: Text -> ByteString
alias: encodeUtf32BE
module: Data.Text.Encoding

Encodes a `Text` as little-endian UTF-32. `encodeUtf32BE` encodes big-endian UTF-32.

Every character takes four bytes, and no byte order mark is written.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TE.encodeUtf32LE "a"
"a\NUL\NUL\NUL"
>>> TE.encodeUtf32BE "a"
"\NUL\NUL\NULa"
```

see: decodeUtf32LE

@fn encodeUtf8Builder
encodeUtf8Builder :: Text -> Builder
module: Data.Text.Encoding

Encodes a `Text` as UTF-8 into a `ByteString` `Builder`.

Use it when the text is one part of a larger binary output built with
[[data-bytestring-builder:]], to avoid creating an intermediate
`ByteString`.

```haskell
{-# LANGUAGE OverloadedStrings #-}
import qualified Data.ByteString.Builder as B

>>> B.toLazyByteString (TE.encodeUtf8Builder "h\233" <> B.char7 '!')
"h\195\169!"
```

see: encodeUtf8, encodeUtf8BuilderEscaped

@fn encodeUtf8BuilderEscaped
encodeUtf8BuilderEscaped :: BoundedPrim Word8 -> Text -> Builder
module: Data.Text.Encoding

Encodes a `Text` as UTF-8 into a `Builder`, passing each ASCII byte through a primitive that can escape it.

The `BoundedPrim Word8` from `Data.ByteString.Builder.Prim` is applied to
every byte below 128. Bytes of multi-byte characters are copied unchanged.
This is how JSON and HTML encoders escape quotes and angle brackets without
an intermediate copy.

```haskell
{-# LANGUAGE OverloadedStrings #-}
import qualified Data.ByteString.Builder as B
import qualified Data.ByteString.Builder.Prim as P
import Data.Word (Word8)

escapeQuote :: P.BoundedPrim Word8
escapeQuote = P.condB (== 34)
  (P.liftFixedToBounded ((\_ -> (92, 34)) P.>$< P.word8 P.>*< P.word8))
  (P.liftFixedToBounded P.word8)

>>> B.toLazyByteString (TE.encodeUtf8BuilderEscaped escapeQuote "say \"h\233\"")
"say \\\"h\195\169\\\""
```

see: encodeUtf8Builder

## Incremental decoding

@type Decoding
data Decoding = Some Text ByteString (ByteString -> Decoding)
alias: Some
module: Data.Text.Encoding

Represents the result of decoding one chunk of a UTF-8 stream, with a function to decode the next chunk.

`Some text rest next` holds the text decoded so far, the bytes at the end
of the chunk that form an incomplete character, and a continuation that
takes the next chunk. The continuation remembers the incomplete bytes, so
you pass it only the new data.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> let TE.Some t1 rest1 next = TE.streamDecodeUtf8 "h\195"
>>> (t1, rest1)
("h","\195")
>>> let TE.Some t2 rest2 _ = next "\169llo"
>>> (t2, rest2)
("\233llo","")
```

see: streamDecodeUtf8

@fn streamDecodeUtf8
streamDecodeUtf8 :: ByteString -> Decoding
module: Data.Text.Encoding

Decodes the first chunk of a UTF-8 stream, keeping an incomplete character at the end for the next chunk.

Data from sockets and files arrives in chunks whose boundaries can fall in
the middle of a multi-byte character. Decoding each chunk with
[[decodeUtf8']] would then fail, and `streamDecodeUtf8` carries the partial
character over instead. It throws a `UnicodeException` on bytes that are
invalid regardless of what follows, like [[decodeUtf8]].

```haskell
{-# LANGUAGE OverloadedStrings #-}

decodeChunks :: [BS.ByteString] -> [Text]
decodeChunks = go TE.streamDecodeUtf8
  where
    go _ [] = []
    go step (c : cs) = let TE.Some t _ next = step c in t : go next cs

>>> decodeChunks ["caf", "\195", "\169 au lait"]
["caf","","\233 au lait"]
>>> TE.decodeUtf8' "\195"
Left Cannot decode byte '\xc3': Data.Text.Encoding: Invalid UTF-8 stream
```

see: Decoding, streamDecodeUtf8With, decodeUtf8Chunk

@fn streamDecodeUtf8With
streamDecodeUtf8With :: OnDecodeError -> ByteString -> Decoding
module: Data.Text.Encoding

Decodes the first chunk of a UTF-8 stream like `streamDecodeUtf8`, calling an error handler for invalid bytes.

The handler works as for [[decodeUtf8With]].

```haskell
{-# LANGUAGE OverloadedStrings #-}
import Data.Text.Encoding.Error (lenientDecode)

>>> case TE.streamDecodeUtf8With lenientDecode "a\255" of TE.Some t _ _ -> t
"a\65533"
```

see: streamDecodeUtf8

@type Utf8State
data Utf8State
module: Data.Text.Encoding

Represents the state of a UTF-8 decoder between chunks, including any bytes of an incomplete character.

Values come from [[startUtf8State]], [[decodeUtf8Chunk]] and
[[validateUtf8Chunk]], and the constructor is abstract. `Utf8State` has
`Eq` and `Show` instances. This type and the functions that use it were
added in `text-2.0.2` as a lower-level alternative to [[Decoding]] that
does not throw.

```haskell
>>> TE.startUtf8State == TE.startUtf8State
True
```

see: decodeUtf8More, validateUtf8More

@value startUtf8State
startUtf8State :: Utf8State
module: Data.Text.Encoding

The decoder state at the start of a stream, with no pending bytes.

`decodeUtf8More startUtf8State` behaves like [[decodeUtf8Chunk]].

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> let (sb, rest, st) = TE.decodeUtf8More TE.startUtf8State "abc"
>>> (TE.strictBuilderToText sb, rest, st == Just TE.startUtf8State)
("abc","",True)
```

see: decodeUtf8More

@type StrictBuilder
data StrictBuilder
module: Data.Text.Encoding

Represents a strict `Text` under construction, which can be appended to cheaply and turned into a `Text` once.

`StrictBuilder` is a `Semigroup` and a `Monoid`. The incremental decoding
functions return it so that the text from several chunks can be joined
before a single copy. It has no `Show` instance, so convert it with
[[strictBuilderToText]] to look at it.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TE.strictBuilderToText (TE.textToStrictBuilder "ab" <> TE.textToStrictBuilder "cd")
"abcd"
>>> TE.strictBuilderToText mempty
""
```

see: strictBuilderToText, textToStrictBuilder

@fn strictBuilderToText
strictBuilderToText :: StrictBuilder -> Text
module: Data.Text.Encoding

Runs a `StrictBuilder` and returns the `Text` it describes.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TE.strictBuilderToText (TE.textToStrictBuilder "x" <> TE.textToStrictBuilder "y")
"xy"
```

see: textToStrictBuilder

@fn textToStrictBuilder
textToStrictBuilder :: Text -> StrictBuilder
module: Data.Text.Encoding

Wraps a `Text` as a `StrictBuilder`.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TE.strictBuilderToText (TE.textToStrictBuilder "same")
"same"
```

see: strictBuilderToText

@fn decodeUtf8Chunk
decodeUtf8Chunk :: ByteString -> (StrictBuilder, ByteString, Maybe Utf8State)
module: Data.Text.Encoding

Decodes as much of a UTF-8 chunk as possible, returning the decoded text, the undecoded bytes and the decoder state.

The result is `(decoded, rest, state)`. When the chunk is valid UTF-8,
*state* is `Just` a state to pass to [[decodeUtf8More]] with the next
chunk, and *rest* holds the bytes of a character that is not yet complete
(they are also recorded in the state). When the chunk contains an invalid
byte, *state* is `Nothing` and *rest* starts at the invalid byte, so you
can report its position or substitute a replacement and continue. The
function never throws.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> let (sb, rest, st) = TE.decodeUtf8Chunk "a\255z"
>>> (TE.strictBuilderToText sb, rest, st)
("a","\255z",Nothing)
>>> let (sb1, rest1, Just st1) = TE.decodeUtf8Chunk "h\195"
>>> (TE.strictBuilderToText sb1, rest1)
("h","\195")
```

see: decodeUtf8More, validateUtf8Chunk, streamDecodeUtf8

@fn decodeUtf8More
decodeUtf8More :: Utf8State -> ByteString -> (StrictBuilder, ByteString, Maybe Utf8State)
module: Data.Text.Encoding

Decodes the next UTF-8 chunk of a stream, continuing from a decoder state.

The result has the same meaning as for [[decodeUtf8Chunk]]. Bytes of an
incomplete character from the previous chunk come from the state, so you
pass only the new chunk.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> let (sb1, _, Just st1) = TE.decodeUtf8Chunk "h\195"
>>> let (sb2, rest2, st2) = TE.decodeUtf8More st1 "\169llo"
>>> (TE.strictBuilderToText (sb1 <> sb2), rest2, st2 == Just TE.startUtf8State)
("h\233llo","",True)
>>> let (_, rest3, st3) = TE.decodeUtf8More st1 "x"
>>> (rest3, st3)
("x",Nothing)
```

see: decodeUtf8Chunk, startUtf8State

@fn validateUtf8Chunk
validateUtf8Chunk :: ByteString -> (Int, Maybe Utf8State)
module: Data.Text.Encoding

Checks a chunk for valid UTF-8 without decoding it, returning the length of the valid prefix and the decoder state.

The `Int` is the number of bytes that form complete, valid characters. The
state is `Just` if the chunk is valid so far, possibly ending in an
incomplete character, and `Nothing` if it contains an invalid byte.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> fst (TE.validateUtf8Chunk "abc")
3
>>> let (n, st) = TE.validateUtf8Chunk "ab\195"
>>> (n, fmap (const "pending") st)
(2,Just "pending")
>>> TE.validateUtf8Chunk "ab\255"
(2,Nothing)
```

see: validateUtf8More, decodeUtf8Chunk

@fn validateUtf8More
validateUtf8More :: Utf8State -> ByteString -> (Int, Maybe Utf8State)
module: Data.Text.Encoding

Checks the next chunk of a UTF-8 stream for validity, continuing from a decoder state.

The `Int` is the length of the valid prefix of the new chunk, counting the
bytes that complete a character from the previous chunk. It is negative
when the bytes carried over from the previous chunk cannot be completed,
because the error lies before the start of this chunk.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> let (_, Just st) = TE.validateUtf8Chunk "\195"
>>> let (n, st2) = TE.validateUtf8More st "\169z"
>>> (n, st2 == Just TE.startUtf8State)
(2,True)
>>> TE.validateUtf8More st "z"
(-1,Nothing)
```

see: validateUtf8Chunk

## Reading numbers

@type Reader
type Reader a = Text -> Either String (a, Text)
module: Data.Text.Read

Represents a parser that reads a value from the start of a text and returns it with the rest of the text.

A `Reader` returns `Left` with a message when the text does not start with
a value of the expected form. On success it returns the value and the text
that follows it, so you can check that nothing is left over or continue
parsing. None of the readers skip leading white space.

```haskell
{-# LANGUAGE OverloadedStrings #-}

parseInt :: Text -> Maybe Int
parseInt t = case TR.signed TR.decimal t of
  Right (n, rest) | T.null rest -> Just n
  _ -> Nothing

>>> parseInt "-42"
Just (-42)
>>> parseInt "42px"
Nothing
>>> parseInt " 42"
Nothing
```

see: decimal, signed

@fn decimal
decimal :: Integral a => Reader a
module: Data.Text.Read

Reads a non-negative decimal integer from the start of a text.

The reader accepts ASCII digits only and no sign. Wrap it in [[signed]] to
accept `+` and `-`. The value is computed in the requested type without
overflow checks, so a number too large for a fixed-size type such as `Int`
or `Word8` wraps around. Read into `Integer` when the input is untrusted
and check the range afterwards.

```haskell
{-# LANGUAGE OverloadedStrings #-}
import Data.Word (Word8)

>>> TR.decimal "123abc" :: Either String (Int, Text)
Right (123,"abc")
>>> TR.decimal "abc" :: Either String (Int, Text)
Left "input does not start with a digit"
>>> TR.decimal "-5" :: Either String (Int, Text)
Left "input does not start with a digit"
>>> TR.decimal "300" :: Either String (Word8, Text)
Right (44,"")
```

see: signed, hexadecimal

@fn hexadecimal
hexadecimal :: Integral a => Reader a
module: Data.Text.Read

Reads a non-negative hexadecimal integer from the start of a text, with an optional `0x` prefix.

Upper- and lowercase digits are both accepted. As with [[decimal]], there
is no sign and no overflow check.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TR.hexadecimal "ff" :: Either String (Int, Text)
Right (255,"")
>>> TR.hexadecimal "0xFFz" :: Either String (Int, Text)
Right (255,"z")
>>> TR.hexadecimal "g" :: Either String (Int, Text)
Left "input does not start with a hexadecimal digit"
```

see: decimal, signed

@fn signed
signed :: Num a => Reader a -> Reader a
module: Data.Text.Read

Extends a reader to accept an optional leading `+` or `-` sign.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TR.signed TR.decimal "-5 apples" :: Either String (Int, Text)
Right (-5," apples")
>>> TR.signed TR.decimal "+5" :: Either String (Int, Text)
Right (5,"")
>>> TR.signed TR.hexadecimal "-ff" :: Either String (Int, Text)
Right (-255,"")
```

see: decimal, hexadecimal

@fn rational
rational :: Fractional a => Reader a
module: Data.Text.Read

Reads a decimal number with an optional sign, fraction and exponent, into any `Fractional` type.

The number must start with a digit after the optional sign, so `".5"` is
rejected. A `.` that is not followed by a digit is left in the rest of the
text, and so is an `e` without an exponent. Reading into `Rational` gives
the exact value of the decimal.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TR.rational "0.1" :: Either String (Rational, Text)
Right (1 % 10,"")
>>> TR.rational "-2.5e3 m" :: Either String (Double, Text)
Right (-2500.0," m")
>>> TR.rational ".5" :: Either String (Double, Text)
Left "input does not start with a digit"
```

see: double

@fn double
double :: Reader Double
module: Data.Text.Read

Reads a decimal number with an optional sign, fraction and exponent, as a `Double`.

The accepted syntax is the same as for [[rational]], and the function is
faster than `rational` at type `Double`. Very large exponents give
`Infinity`. The words `NaN` and `Infinity` are not accepted.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> TR.double "3.14e2 rest"
Right (314.0," rest")
>>> TR.double "1."
Right (1.0,".")
>>> TR.double "1e400"
Right (Infinity,"")
>>> TR.double "nan"
Left "input does not start with a digit"
```

see: rational
