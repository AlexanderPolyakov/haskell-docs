---
title: String, Text and ByteString
summary: The three string types, when to use each, how to convert between them, and OverloadedStrings.
group: Practice
order: 2
imports: import qualified Data.Text as T; import qualified Data.Text.IO as TIO; import qualified Data.Text.Encoding as TE; import qualified Data.ByteString as BS; import qualified Data.ByteString.Char8 as BC
links: data-text, data-text-io, data-bytestring, data-string
---

Haskell programs use three types for text-like data, and most real programs
use all three:

| type | package | contents | use for |
|---|---|---|---|
| `String` | base | a lazy list of `Char` (Unicode code points) | short strings, `show` output, error messages, the Prelude API |
| `Text` | text | a packed array of Unicode text (UTF-8 inside since text 2.0) | any text a program stores, processes or prints in volume |
| `ByteString` | bytestring | a packed array of bytes (`Word8`) | binary data, network and file I/O, data whose encoding is not known yet |

`text` and `bytestring` ship with GHC, so you can depend on them without
adding anything outside the boot libraries.

## String

`type String = [Char]` is a type synonym for a linked list of characters.
Every list function works on it, which makes it convenient for small jobs,
and the Prelude, `show`, `read` and `error` all use it. Each character costs
a list cell and a boxed `Char`, roughly 40 bytes on a 64-bit machine, and
operations such as `length` and indexing walk the list. A megabyte of text
held as a `String` takes tens of megabytes of heap, so `String` is a poor
choice for file contents, request bodies or anything else large.

```haskell
>>> length "naïve"
5
>>> words "  split  on spaces "
["split","on","spaces"]
>>> reverse "abc" ++ "!"
"cba!"
```

## Text

`Data.Text.Text` from [[data-text:]] holds Unicode text in a compact array.
It is strict and immutable, and its API mirrors the list functions with names
like `T.length`, `T.splitOn`, `T.strip` and `T.replace`. The modules are
designed to be imported qualified, usually as `T` for `Data.Text` and `TIO`
for `Data.Text.IO`. Convert to and from `String` with [[T.pack]] and
[[T.unpack]], both *O(n)*.

```haskell
>>> T.pack "hello"
"hello"
>>> T.splitOn (T.pack ",") (T.pack "a,b,,c")
["a","b","","c"]
>>> T.toUpper (T.pack "straße")
"STRASSE"
>>> T.unpack (T.strip (T.pack "  padded  "))
"padded"
```

The `T.toUpper` example shows one reason to prefer `Text` for text processing.
Its case conversions use the full Unicode mappings, which can change the
length of a string, whereas `map toUpper` on a `String` converts one `Char`
at a time and leaves `ß` unchanged.

`Data.Text.Lazy` provides a lazy variant built from a list of strict chunks.
It suits very large inputs that are streamed and when you build text
incrementally, but most code uses strict `Text` and converts with
`Data.Text.Lazy.toStrict` and `fromStrict` at the boundary.

## ByteString

`Data.ByteString.ByteString` from [[data-bytestring:]] is a strict array of
bytes. Use it for binary formats, sockets, hashing, and for reading files
whose encoding you decode yourself. It is usually imported as `BS`, and the
lazy variant `Data.ByteString.Lazy` as `BL`.

[[data-bytestring-char8:]] (`BC`) offers the same type with a `Char`
interface, for protocols and formats that are ASCII. Each `Char` is truncated
to its low 8 bits, so non-ASCII characters are silently corrupted:

```haskell
>>> BC.pack "GET / HTTP/1.1"
"GET / HTTP/1.1"
>>> BS.unpack (BC.pack "λ")
[187]
```

`λ` is code point 955, and `955 mod 256` is 187. To store text as bytes,
encode it explicitly as described below.

## Converting with encodings

A `ByteString` is not text until you choose an encoding, so conversions
between `Text` and `ByteString` go through the functions in
`Data.Text.Encoding` (usually imported as `TE`). The table lists the common
conversions.

| from | to | function |
|---|---|---|
| `String` | `Text` | `T.pack` |
| `Text` | `String` | `T.unpack` |
| `Text` | `ByteString` (UTF-8) | `TE.encodeUtf8` |
| `ByteString` (UTF-8) | `Text`, failing on bad input | `TE.decodeUtf8'` |
| `ByteString` (UTF-8) | `Text`, replacing bad bytes with U+FFFD | `TE.decodeUtf8Lenient` |
| `ByteString` (Latin-1) | `Text` | `TE.decodeLatin1` |
| `String` | `ByteString` (UTF-8) | `TE.encodeUtf8 . T.pack` |
| strict | lazy, and back | `fromStrict`, `toStrict` in `Data.Text.Lazy` and `Data.ByteString.Lazy` |

```haskell
>>> TE.encodeUtf8 (T.pack "café")
"caf\195\169"
>>> BS.length (TE.encodeUtf8 (T.pack "café"))
5
>>> TE.decodeUtf8' (BS.pack [104, 105])
Right "hi"
>>> TE.decodeUtf8' (BS.pack [0xff, 104])
Left Cannot decode byte '\xff': Data.Text.Encoding: Invalid UTF-8 stream
>>> TE.decodeUtf8Lenient (BS.pack [0xff, 104])
"\65533h"
```

`TE.decodeUtf8` without the prime throws an exception on invalid input. Use it
only on bytes you know to be valid UTF-8, and use `decodeUtf8'` for anything
that comes from outside the program.

For I/O, `Data.Text.IO` reads and writes `Text` using the locale encoding of
the handle, and `Data.ByteString` reads and writes raw bytes. If the program
must read UTF-8 regardless of the system locale, read a `ByteString` and
decode it yourself, or call `hSetEncoding h utf8` from [[system-io:]] first.

## OverloadedStrings

A string literal normally has type `String`. With the `OverloadedStrings`
extension, a literal has type `IsString a => a` instead, so the same literal
can be a `String`, a `Text` or a `ByteString` depending on where it is used.
The class is [[IsString]] from [[data-string:]], and `fromString` is
called on the literal.

```haskell
{-# LANGUAGE OverloadedStrings #-}

greeting :: T.Text
greeting = "hello"

>>> T.length greeting
5
>>> T.toUpper "abc"
"ABC"
>>> "raw bytes" :: BS.ByteString
"raw bytes"
```

The extension can make types ambiguous when a literal is passed to a function
that accepts several string types, as with `print "x"` or `T.length (show
x)`. Add an annotation in those cases. The `IsString` instance for
`ByteString` truncates characters exactly like `BC.pack`, so a non-ASCII
literal typed as a `ByteString` is corrupted without warning.

Most projects that use `Text` enable `OverloadedStrings` in every module,
through `default-extensions` in the cabal file or a pragma at the top of each
file.

## Performance

- `String` is fine for short strings, keys in small maps and messages. For
  file contents, logs, templates and protocol payloads, use `Text` or
  `ByteString`.
- `BS.length` is *O(1)*, and `BS.take`, `BS.drop` and `BS.splitAt` are
  *O(1)* because the result shares the original buffer. The `Text` versions
  also share the buffer, but `T.length`, `T.take` and `T.drop` take *O(n)*
  time because UTF-8 characters have variable width and the position has to
  be found by scanning.
- Repeated `<>` on strict `Text` or `ByteString` copies the accumulated
  string each time, which is quadratic in a loop. Build output with
  `Data.Text.Lazy.Builder` or [[data-bytestring-builder:]] and convert once
  at the end, or collect the pieces in a list and call `T.concat`.
- A slice of a large `ByteString` or `Text` keeps the whole buffer alive. If
  you keep a small piece of a large input, call `BS.copy` or `T.copy` on it.
- `T.pack` and `T.unpack` are *O(n)* and allocate, so converting back and
  forth inside a loop costs more than staying in one type.

## show versus printing text

[[show]] produces Haskell source syntax, which means a string is shown with
quotes, and non-ASCII characters appear as numeric escapes. Use it for
debugging output. To display text to a user, print it directly with
`putStrLn` or `TIO.putStrLn`.

```haskell
>>> show "café"
"\"caf\\233\""
>>> print "café"
"caf\233"
>>> putStrLn "café"
café
>>> TIO.putStrLn (T.pack "café")
café
```

GHCi prints every result with `show`, which is why `Text` values in the
examples on this site appear quoted and escaped. There is no `Display` class
in `base`. For user-facing output of your own types, write a function such as
`render :: Order -> Text` and keep `Show` for debugging, where the derived
instance is the usual choice.

To convert a number to `Text`, use `T.pack (show n)`. The `T.show` function
was added in text 2.1.2, which does not ship with GHC 9.6.
