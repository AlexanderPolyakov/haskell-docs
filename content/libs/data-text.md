---
title: Data.Text
summary: Strict Unicode text in a packed UTF-8 representation, with the operations for building, searching and transforming it.
group: Text & bytes
order: 1
module: Data.Text
package: text
imports: import Data.Text (Text); import qualified Data.Text as T
links: data-text-io, data-list
---

`Data.Text` provides `Text`, an immutable sequence of Unicode characters
stored in a compact array. It comes from the `text` package, which ships with
GHC. GHC 9.6.7 bundles `text-2.0.2`, and the details below are for that version. Most
Haskell libraries that deal with human-readable strings take and return `Text`
instead of `String`, because a `String` is a linked list of `Char` and uses
several machine words per character.

Many names in this module clash with the Prelude and with `Data.List`, so the
module is imported qualified, usually as `T`, with the type imported
unqualified:

```haskell no-test
import Data.Text (Text)
import qualified Data.Text as T
```

Reading and writing files is in [[data-text-io:]], together with the
conversion between `Text` and `ByteString` and number parsing.

## String literals

`Text` has an `IsString` instance, so with the `OverloadedStrings` extension a
string literal can have type `Text` directly. Without it, you convert with
[[pack]]. The examples on this page turn the extension on in each block. When
GHC cannot tell which string type a literal should have, it reports an
ambiguous type, and a type annotation fixes it.

```haskell
{-# LANGUAGE OverloadedStrings #-}

greeting :: Text
greeting = "hello"

>>> T.length greeting
5
>>> T.toUpper (T.pack "plain")
"PLAIN"
```

`Text` values are shown with the same escapes as `String`, so a non-ASCII
character such as `é` prints as `\233` in GHCi output. Writing the text with
[[TIO.putStrLn]] shows the character itself.

## Representation and cost

Since version 2.0 the `text` package stores characters as UTF-8 in an unpinned
byte array, with an offset and a length, so ASCII text takes one byte per
character. A `Text` is strict, which means that building one evaluates all of
its characters and stores them in a single array. For text that is too large
to hold in memory at once, or that is produced incrementally,
`Data.Text.Lazy` provides a lazy variant built from a list of strict chunks.

Because UTF-8 uses a variable number of bytes per character, operations that
count characters must walk the text. [[length]], [[index]], [[take]],
[[drop]] and [[splitAt]] take *O(n)* time, unlike their counterparts on
arrays in most languages. [[take]], [[drop]], [[splitAt]], [[strip]] and the
other functions that return substrings do not copy, and the result shares the
array of its argument. That is cheap, but a short substring keeps the whole
original array alive, and [[copy]] exists to release it.

Functions that add characters, such as [[cons]], [[snoc]] and [[append]],
copy both arguments into a new array and take *O(n)* time. Building a large
text one piece at a time is therefore quadratic. Collect the pieces in a list
and use [[concat]], or use `Data.Text.Lazy.Builder`.

Earlier versions of the library described many functions as subject to
*stream fusion*, which removes intermediate texts from pipelines such as
`T.map f . T.filter p`. In `text-2` most functions work on the array
directly, and whether a pipeline fuses depends on inlining and optimisation
flags, so performance-sensitive code should not depend on it.

`Data.Text` covers the full Unicode range except the surrogate code points
`U+D800` to `U+DFFF`, which cannot be encoded in UTF-8. [[pack]] and the
other functions that accept a `Char` replace a surrogate with `U+FFFD`, the
replacement character.

Functions that need a non-empty argument ([[head]], [[last]], [[tail]],
[[init]], [[maximum]], [[minimum]], [[foldl1]], [[foldr1]]) and the search
functions given an empty needle ([[splitOn]], [[breakOn]], [[replace]],
[[count]]) throw an exception. The `HasCallStack` constraint on most of them
makes the message include the call site.

## The type

@type Text
data Text

Represents a strict, immutable sequence of Unicode characters stored as UTF-8.

The constructor is not exported from this module. You create values with
string literals, [[pack]] or the functions on this page, and take them apart
with [[unpack]], [[uncons]] and the folds.

`Text` has instances of `Eq`, `Ord`, `Show`, `Read`, `Semigroup`, `Monoid`,
`IsString`, `NFData`, `Binary`, `Data`, `PrintfArg` and `Lift`. The `Ord`
instance compares texts by code point, which is the same order as comparing
the corresponding `String` values. It does not follow any locale's
collation rules, so uppercase letters sort before lowercase ones.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> "abc" == T.pack "abc"
True
>>> compare ("Zebra" :: Text) "apple"
LT
>>> "foo" <> "bar" :: Text
"foobar"
>>> mconcat ["a", "b", "c"] :: Text
"abc"
>>> read "\"quoted\"" :: Text
"quoted"
```

see: pack, unpack

## Creation and conversion

@fn pack
pack :: String -> Text

Converts a `String` into a `Text`.

This takes *O(n)* time and forces the whole list, so it does not work on an
infinite `String`. Surrogate code points, which UTF-8 cannot represent, are
replaced with `U+FFFD`.

```haskell
>>> T.pack "hello"
"hello"
>>> T.pack "caf\233"
"caf\233"
>>> T.pack "\xD800"
"\65533"
```

With `OverloadedStrings` a literal is converted by `pack` implicitly, so
explicit calls are mostly needed for `String` values computed at run time,
such as the result of `show`.

see: unpack

@fn unpack
unpack :: Text -> String

Converts a `Text` into a `String`.

This takes *O(n)* time. The result is a list of `Char` and uses much more
memory than the `Text`, so convert at the boundary to code that needs a
`String` and keep `Text` elsewhere.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.unpack "hello"
"hello"
>>> map succ (T.unpack "HAL")
"IBM"
>>> T.unpack ""
""
```

see: pack

@fn singleton
singleton :: Char -> Text

Returns a text that contains one character.

This takes *O(1)* time.

```haskell
>>> T.singleton 'x'
"x"
>>> T.length (T.singleton '\x1F600')
1
```

@value empty
empty :: Text

The empty text.

With `OverloadedStrings`, `""` means the same thing, and `mempty` is
another spelling.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.empty
""
>>> T.null T.empty
True
>>> T.empty == ""
True
```

see: null

@fn unpackCString#
unpackCString# :: Addr# -> Text
alias: unpackCStringAscii#

Builds a `Text` from a null-terminated UTF-8 string literal at a raw address.

GHC uses these functions when it desugars string literals of type `Text`,
and rewrite rules turn `pack "literal"` into a call to them. They need
`MagicHash` and a primitive string literal such as `"abc"#`, and you
rarely call them yourself. `unpackCStringAscii#` assumes the bytes are
ASCII, which lets it skip validation.

```haskell
{-# LANGUAGE MagicHash #-}

>>> T.unpackCString# "caf\195\169"#
"caf\233"
>>> T.unpackCStringAscii# "plain"#
"plain"
```

## Basic interface

@fn cons
cons :: Char -> Text -> Text

Adds a character to the front of a text.

This copies the text and takes *O(n)* time, so a loop that conses one
character at a time is quadratic. Build a `String` or a list of chunks
instead and convert once.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.cons '>' "quote"
">quote"
>>> T.cons 'a' T.empty
"a"
```

see: snoc, append

@fn snoc
snoc :: Text -> Char -> Text

Adds a character to the end of a text.

As with [[cons]], this copies the text and takes *O(n)* time.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.snoc "path" '/'
"path/"
>>> T.snoc "" 'x'
"x"
```

see: cons, append

@fn append
append :: Text -> Text -> Text

Concatenates two texts.

This is the same as `<>`. It copies both arguments into a new array and takes
*O(n)* time in the combined length. To join many texts, [[concat]] is
faster than repeated `append` because it allocates once.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.append "foo" "bar"
"foobar"
>>> "x" <> T.empty <> "y"
"xy"
```

see: concat, intercalate

@fn uncons
uncons :: Text -> Maybe (Char, Text)

Splits a text into its first character and the rest, or returns `Nothing` if it is empty.

This takes *O(1)* time and does not copy, because the rest shares the
original array. It is the safe way to take a text apart from the front.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.uncons "abc"
Just ('a',"bc")
>>> T.uncons ""
Nothing
```

see: unsnoc, head, tail

@fn unsnoc
unsnoc :: Text -> Maybe (Text, Char)

Splits a text into everything but the last character and the last character, or returns `Nothing` if it is empty.

This takes *O(1)* time and does not copy.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.unsnoc "abc"
Just ("ab",'c')
>>> T.unsnoc ""
Nothing
```

see: uncons, last, init

@fn head
head :: HasCallStack => Text -> Char

Returns the first character of a text, and throws an exception if it is empty.

This is a partial function that takes *O(1)* time. [[uncons]] is the total
alternative.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.head "abc"
'a'
>>> T.head ""
*** Exception: Data.Text.Internal.Fusion.Common.head: Empty stream
```

see: uncons, last

@fn last
last :: HasCallStack => Text -> Char

Returns the last character of a text, and throws an exception if it is empty.

This is a partial function that takes *O(1)* time. [[unsnoc]] is the total
alternative.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.last "abc"
'c'
>>> T.last ""
*** Exception: Data.Text.last: empty input
```

see: unsnoc, head

@fn tail
tail :: HasCallStack => Text -> Text

Returns everything after the first character, and throws an exception if the text is empty.

This takes *O(1)* time and shares the array of its argument. It is partial,
so use [[uncons]] or `T.drop 1` when the text may be empty.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.tail "abc"
"bc"
>>> T.drop 1 ""
""
>>> T.null (T.tail "")
*** Exception: Data.Text.tail: empty input
```

see: uncons, init, drop

@fn init
init :: HasCallStack => Text -> Text

Returns everything before the last character, and throws an exception if the text is empty.

This takes *O(1)* time and shares the array of its argument. It is partial,
so use [[unsnoc]] or `T.dropEnd 1` when the text may be empty.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.init "abc"
"ab"
>>> T.dropEnd 1 ""
""
>>> T.null (T.init "")
*** Exception: Data.Text.init: empty input
```

see: unsnoc, tail, dropEnd

@fn null
null :: Text -> Bool

Returns `True` if the text is empty.

This takes *O(1)* time, so it is the right way to test for emptiness
instead of comparing [[length]] with zero.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.null ""
True
>>> T.null " "
False
```

see: length, empty

@fn length
length :: Text -> Int

Returns the number of characters in a text.

The result counts Unicode code points. That is different from the number of
bytes, and it is not always the number of characters a reader sees, because
a letter followed by a combining accent is two code points. The text has to
be scanned, so this takes *O(n)* time.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.length "hello"
5
>>> T.length "caf\233"
4
>>> T.length "cafe\769"
5
>>> T.length ""
0
```

To compare a length against a limit, [[compareLength]] stops early. To get
the size in bytes, use [[measureOff]] or encode the text.

see: compareLength, null, measureOff

@fn compareLength
compareLength :: Text -> Int -> Ordering

Compares the number of characters in a text with a number.

`T.compareLength t n` is `compare (T.length t) n`, but it stops scanning
as soon as the answer is known, so it takes *O(min(n, c))* time, where *c*
is the number. Use it to check a length limit on text that may be very long.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.compareLength "abc" 2
GT
>>> T.compareLength "abc" 3
EQ
>>> T.compareLength (T.replicate 1000000 "x") 10
GT
```

see: length

@fn measureOff
measureOff :: Int -> Text -> Int

Returns the number of bytes taken by the first *n* characters, or minus the character count if the text is shorter.

`T.measureOff n t` walks *n* characters into the UTF-8 data of *t* and
returns the byte offset it reached. If *t* has fewer than *n* characters,
the result is the negated length of *t*. It is a low-level helper for code
that works with byte offsets, such as parsers that index into the
underlying array. It was added in `text-2.0`.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.measureOff 2 "abc"
2
>>> T.measureOff 2 "\233t\233"
3
>>> T.measureOff 10 "caf\233"
-4
```

see: length

@fn isAscii
isAscii :: Text -> Bool

Returns `True` if every character in the text is ASCII.

This takes *O(n)* time but checks several bytes at a time, so it is faster
than `T.all Data.Char.isAscii`. The empty text is ASCII. The function was
added in `text-2.0.2`.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.isAscii "hello"
True
>>> T.isAscii "caf\233"
False
>>> T.isAscii ""
True
```

## Transformations

@fn map
map :: (Char -> Char) -> Text -> Text

Applies a function to every character of a text.

This takes *O(n)* time. Because the function must return a single `Char`,
`map` cannot express mappings that change the number of characters, such as
uppercasing `ß`. Use [[toUpper]] and its relatives for case conversion and
[[concatMap]] when one character becomes several.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.map (\c -> if c == '-' then '_' else c) "kebab-case-name"
"kebab_case_name"
>>> T.map succ "HAL"
"IBM"
```

see: concatMap, toUpper

@fn intercalate
intercalate :: Text -> [Text] -> Text

Joins a list of texts with a separator between each pair.

This takes *O(n)* time in the length of the result. It is the inverse of
[[splitOn]] with the same separator.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.intercalate ", " ["one", "two", "three"]
"one, two, three"
>>> T.intercalate ", " []
""
>>> T.intercalate "," (T.splitOn "," "a,b,c")
"a,b,c"
```

see: intersperse, splitOn, unwords

@fn intersperse
intersperse :: Char -> Text -> Text

Puts a character between each pair of characters in a text.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.intersperse '.' "abc"
"a.b.c"
>>> T.intersperse '.' "a"
"a"
```

see: intercalate

@fn transpose
transpose :: [Text] -> [Text]

Transposes the rows and columns of a list of texts, skipping missing characters.

The `n`th result contains the `n`th character of every input that has one,
so shorter inputs do not pad the result. This matches `Data.List.transpose`
on strings and is slow, because each output text is built from a list.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.transpose ["abc", "def"]
["ad","be","cf"]
>>> T.transpose ["abc", "de"]
["ad","be","c"]
```

@fn reverse
reverse :: Text -> Text

Reverses the order of the characters in a text.

This takes *O(n)* time. It reverses code points, so a letter followed by a
combining mark ends up with the mark in front of it.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.reverse "stressed"
"desserts"
>>> T.reverse ""
""
```

@fn replace
replace :: HasCallStack => Text -> Text -> Text -> Text

Replaces every non-overlapping occurrence of a substring with another text.

`T.replace needle replacement haystack` scans *haystack* from left to right.
It takes *O(m + n)* time in the lengths of the needle and the haystack, and
in rare bad cases tends towards *O(m * n)*. The needle must not be empty,
and an empty needle throws an exception.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.replace "cat" "dog" "cat and catalogue"
"dog and dogalogue"
>>> T.replace "aa" "b" "aaa"
"ba"
>>> T.replace "x" "" "x-y-x"
"-y-"
>>> T.length (T.replace "" "!" "abc")
*** Exception: Data.Text.replace: empty input
```

see: splitOn, breakOn, count

@fn toCaseFold
toCaseFold :: Text -> Text

Converts a text to its case-folded form, for comparing texts without regard to case.

Case folding is the Unicode mapping intended for caseless comparison. For
most text it gives the same result as [[toLower]], but it also handles
characters whose lowercase forms differ, such as `ß`, which folds to `ss`.
The result can be longer than the input. It is meant for comparison and is
not suitable for display.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.toCaseFold "Stra\223e" == T.toCaseFold "STRASSE"
True
>>> T.toLower "Stra\223e" == T.toLower "STRASSE"
False
```

The folding is the locale-independent full case folding from the Unicode
standard, so it does not handle the Turkish dotted and dotless i specially.

see: toLower

@fn toLower
toLower :: Text -> Text

Converts every letter in a text to lowercase, using the full Unicode mappings.

The full mappings can change the length of the text, which `T.map
Data.Char.toLower` cannot do. For example, `İ` (capital I with a dot above)
becomes `i` followed by a combining dot. The conversion does not depend on
the locale.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.toLower "Hello, World"
"hello, world"
>>> T.toLower "\304"
"i\775"
```

see: toUpper, toCaseFold

@fn toUpper
toUpper :: Text -> Text

Converts every letter in a text to uppercase, using the full Unicode mappings.

As with [[toLower]], the result can be longer than the input. `ß` becomes
`SS` and the ligature `ﬁ` becomes `FI`.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.toUpper "hello"
"HELLO"
>>> T.toUpper "stra\223e"
"STRASSE"
>>> T.length (T.toUpper "\xFB01")
2
```

see: toLower, toTitle

@fn toTitle
toTitle :: Text -> Text

Converts the first letter of each word to title case and the remaining letters to lowercase.

Word boundaries follow a simple rule based on letters and apostrophes, so
names such as "O'Neill" and "McDonald" do not come out as a person would
write them.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.toTitle "hello wORLD"
"Hello World"
>>> T.toTitle "it's o'neill"
"It's O'neill"
```

see: toUpper

@fn justifyLeft
justifyLeft :: Int -> Char -> Text -> Text
alias: justifyRight

Pads a text on the right to a given length with a fill character. `justifyRight` pads on the left.

If the text is already at least as long as the requested width, it is
returned unchanged and is not truncated.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.justifyLeft 6 '.' "name"
"name.."
>>> T.justifyRight 6 '0' "42"
"000042"
>>> T.justifyLeft 2 '.' "long"
"long"
```

see: center

@fn center
center :: Int -> Char -> Text -> Text

Pads a text on both sides to a given length with a fill character.

When the padding cannot be split evenly, the extra character goes on the
left. A text that is already at least as long as the width is returned
unchanged.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.center 7 '*' "abc"
"**abc**"
>>> T.center 8 '*' "abc"
"***abc**"
>>> T.center 2 '*' "abc"
"abc"
```

see: justifyLeft

## Folds

@fn foldl
foldl :: (a -> Char -> a) -> a -> Text -> a
alias: foldl'

Reduces a text from the left with a binary function and a starting value. `foldl'` forces the accumulator at each step.

`foldl` builds a chain of unevaluated applications before it computes
anything, so on long texts it wastes memory. In nearly all code `foldl'`
is the one to use.

```haskell
{-# LANGUAGE OverloadedStrings #-}
import Data.Char (digitToInt)

>>> T.foldl' (\n c -> n * 10 + digitToInt c) 0 "1234"
1234
>>> T.foldl (flip (:)) [] "abc"
"cba"
>>> T.foldl' (\n _ -> n + 1) 0 ""
0
```

see: foldr, foldl1

@fn foldl1
foldl1 :: HasCallStack => (Char -> Char -> Char) -> Text -> Char
alias: foldl1'

Reduces a non-empty text from the left, using the first character as the starting value. `foldl1'` is strict.

Both functions are partial and throw an exception on an empty text.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.foldl1 max "hello"
'o'
>>> T.foldl1' min "hello"
'e'
>>> T.foldl1 max ""
*** Exception: Data.Text.Internal.Fusion.Common.foldl1: Internal error
```

see: foldl, maximum

@fn foldr
foldr :: (Char -> a -> a) -> a -> Text -> a
alias: foldr'

Reduces a text from the right with a binary function and a starting value. `foldr'` is strict in the accumulator.

`foldr` is lazy in its second argument, so with a function that does not
always use the rest of the fold, it can stop early. `foldr'` evaluates the
whole fold and is suited to strict accumulators such as numbers.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.foldr (:) [] "abc"
"abc"
>>> T.foldr (\c rest -> c == 'x' || rest) False "abxcd"
True
>>> T.foldr' (\c n -> n + fromEnum c) 0 "ab"
195
```

see: foldl, foldr1

@fn foldr1
foldr1 :: HasCallStack => (Char -> Char -> Char) -> Text -> Char

Reduces a non-empty text from the right, using the last character as the starting value.

This function is partial and throws an exception on an empty text.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.foldr1 max "hello"
'o'
>>> T.foldr1 max ""
*** Exception: Data.Text.Internal.Fusion.Common.foldr1: Internal error
```

see: foldr, foldl1

@fn concat
concat :: [Text] -> Text

Concatenates a list of texts.

This computes the total length first and copies every piece once into a
single new array, so it takes *O(n)* time in the length of the result. That
makes it the efficient way to assemble a text from many parts.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.concat ["con", "cat", "enate"]
"concatenate"
>>> T.concat []
""
```

see: append, intercalate

@fn concatMap
concatMap :: (Char -> Text) -> Text -> Text

Applies a function that returns a text to each character and concatenates the results.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.concatMap (\c -> T.pack [c, c]) "abc"
"aabbcc"
>>> T.concatMap (\c -> if c == '&' then "&amp;" else T.singleton c) "a&b"
"a&amp;b"
```

see: map, concat

@fn any
any :: (Char -> Bool) -> Text -> Bool
alias: all

Returns `True` if any character satisfies the predicate. `all` returns `True` if every character does.

Both stop at the first character that decides the answer. On an empty text
`any` returns `False` and `all` returns `True`.

```haskell
{-# LANGUAGE OverloadedStrings #-}
import Data.Char (isDigit, isSpace)

>>> T.any isDigit "abc1"
True
>>> T.all isDigit "123"
True
>>> T.all isSpace ""
True
```

see: elem, find

@fn maximum
maximum :: HasCallStack => Text -> Char
alias: minimum

Returns the largest character in a non-empty text. `minimum` returns the smallest.

Characters are compared by code point. Both functions are partial and throw
an exception on an empty text.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.maximum "hello"
'o'
>>> T.minimum "hello"
'e'
>>> T.maximum ""
*** Exception: Data.Text.Internal.Fusion.Common.maximum: Internal error
```

## Scans and accumulating maps

@fn scanl
scanl :: (Char -> Char -> Char) -> Char -> Text -> Text

Returns the starting character followed by each intermediate result of a left fold.

The result is one character longer than the input, and its last character is
the result of the fold. Because the result is a `Text`, the accumulator has
to be a `Char`. For other accumulator types, scan over `T.unpack`.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.scanl max 'a' "cab"
"accc"
>>> T.scanl max 'a' ""
"a"
```

see: scanl1, scanr

@fn scanl1
scanl1 :: (Char -> Char -> Char) -> Text -> Text

Returns each intermediate result of a left fold that starts with the first character.

The result has the same length as the input, and an empty text gives an
empty result.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.scanl1 max "cab"
"ccc"
>>> T.scanl1 max ""
""
```

see: scanl

@fn scanr
scanr :: (Char -> Char -> Char) -> Char -> Text -> Text

Returns each intermediate result of a right fold, ending with the starting character.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.scanr max 'a' "cab"
"cbba"
>>> T.scanr max 'a' ""
"a"
```

see: scanr1, scanl

@fn scanr1
scanr1 :: (Char -> Char -> Char) -> Text -> Text

Returns each intermediate result of a right fold that starts with the last character.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.scanr1 max "cab"
"cbb"
>>> T.scanr1 max ""
""
```

see: scanr

@fn mapAccumL
mapAccumL :: (a -> Char -> (a, Char)) -> a -> Text -> (a, Text)
alias: mapAccumR

Maps over a text from left to right while threading an accumulator. `mapAccumR` goes from right to left.

The function receives the accumulator and a character and returns the new
accumulator and the replacement character. The result pairs the final
accumulator with the new text.

```haskell
{-# LANGUAGE OverloadedStrings #-}
import Data.Char (toUpper)

>>> T.mapAccumL (\up c -> (c == ' ', if up then toUpper c else c)) True "one two"
(False,"One Two")
>>> T.mapAccumR (\n c -> (n + 1, c)) 0 "abc"
(3,"abc")
```

see: map, scanl

## Generation

@fn replicate
replicate :: Int -> Text -> Text

Returns a text made of *n* copies of another text.

This takes *O(m * n)* time and allocates the result once. A zero or negative
count gives the empty text. To repeat a single character, pass
`T.singleton c`.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.replicate 3 "ab"
"ababab"
>>> T.replicate 4 (T.singleton '-')
"----"
>>> T.replicate (-1) "ab"
""
```

see: justifyLeft

@fn unfoldr
unfoldr :: (a -> Maybe (Char, a)) -> a -> Text

Builds a text from a seed by applying a function until it returns `Nothing`.

Each `Just (c, seed')` adds *c* to the text and continues with *seed'*. The
text is strict, so the function must eventually return `Nothing`.

```haskell
>>> T.unfoldr (\n -> if n > 5 then Nothing else Just (head (show n), n + 1)) 1
"12345"
>>> T.unfoldr (const Nothing) ()
""
```

see: unfoldrN

@fn unfoldrN
unfoldrN :: Int -> (a -> Maybe (Char, a)) -> a -> Text

Builds a text from a seed like `unfoldr`, but stops after at most *n* characters.

The limit makes it safe to use with a generator that never returns
`Nothing`.

```haskell
>>> T.unfoldrN 3 (\c -> Just (c, succ c)) 'a'
"abc"
>>> T.unfoldrN 10 (\n -> if n > 2 then Nothing else Just ('x', n + 1)) 0
"xxx"
```

see: unfoldr

## Substrings

@fn take
take :: Int -> Text -> Text

Returns the first *n* characters of a text, or the whole text if it is shorter.

This takes *O(n)* time because it has to walk *n* characters of UTF-8, but
it does not copy. A negative count gives the empty text.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.take 3 "haskell"
"has"
>>> T.take 10 "short"
"short"
>>> T.take (-1) "abc"
""
```

see: takeEnd, drop, splitAt

@fn takeEnd
takeEnd :: Int -> Text -> Text

Returns the last *n* characters of a text, or the whole text if it is shorter.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.takeEnd 3 "filename.txt"
"txt"
>>> T.takeEnd 10 "short"
"short"
```

see: take, dropEnd

@fn drop
drop :: Int -> Text -> Text

Returns the text without its first *n* characters.

This takes *O(n)* time and does not copy. Dropping more characters than
the text has gives the empty text, and a negative count returns the text
unchanged.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.drop 4 "haskell"
"ell"
>>> T.drop 10 "short"
""
>>> T.drop (-2) "abc"
"abc"
```

see: take, dropEnd, splitAt

@fn dropEnd
dropEnd :: Int -> Text -> Text

Returns the text without its last *n* characters.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.dropEnd 4 "notes.txt"
"notes"
>>> T.dropEnd 10 "short"
""
```

see: drop, takeEnd

@fn takeWhile
takeWhile :: (Char -> Bool) -> Text -> Text

Returns the longest prefix whose characters all satisfy the predicate.

```haskell
{-# LANGUAGE OverloadedStrings #-}
import Data.Char (isDigit)

>>> T.takeWhile isDigit "123abc"
"123"
>>> T.takeWhile isDigit "abc"
""
```

see: takeWhileEnd, dropWhile, span

@fn takeWhileEnd
takeWhileEnd :: (Char -> Bool) -> Text -> Text

Returns the longest suffix whose characters all satisfy the predicate.

```haskell
{-# LANGUAGE OverloadedStrings #-}
import Data.Char (isDigit)

>>> T.takeWhileEnd isDigit "version42"
"42"
>>> T.takeWhileEnd (/= '/') "/usr/local/bin"
"bin"
```

see: takeWhile, dropWhileEnd

@fn dropWhile
dropWhile :: (Char -> Bool) -> Text -> Text

Removes the longest prefix whose characters all satisfy the predicate.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.dropWhile (== '0') "000123"
"123"
>>> T.dropWhile (== '0') "000"
""
```

see: dropWhileEnd, dropAround, stripStart

@fn dropWhileEnd
dropWhileEnd :: (Char -> Bool) -> Text -> Text

Removes the longest suffix whose characters all satisfy the predicate.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.dropWhileEnd (== '\n') "line\n\n"
"line"
>>> T.dropWhileEnd (== '.') "wait..."
"wait"
```

see: dropWhile, stripEnd

@fn dropAround
dropAround :: (Char -> Bool) -> Text -> Text

Removes the characters that satisfy the predicate from both ends of a text.

This is `T.dropWhile p . T.dropWhileEnd p`.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.dropAround (== '"') "\"quoted\""
"quoted"
>>> T.dropAround (`elem` ("-=" :: String)) "=-=title=-="
"title"
```

see: strip

@fn strip
strip :: Text -> Text
alias: stripStart, stripEnd

Removes white space from both ends of a text. `stripStart` removes it only from the start and `stripEnd` only from the end.

White space is any character for which `Data.Char.isSpace` returns `True`,
which includes newlines and tabs. The result shares the array of the input.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.strip "  padded \n"
"padded"
>>> T.stripStart "  padded "
"padded "
>>> T.stripEnd "  padded "
"  padded"
>>> T.strip "   "
""
```

see: dropAround, stripPrefix

@fn splitAt
splitAt :: Int -> Text -> (Text, Text)

Splits a text into the first *n* characters and the rest.

`T.splitAt n t` is `(T.take n t, T.drop n t)`, computed in one pass. Neither
half is copied.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.splitAt 3 "foobar"
("foo","bar")
>>> T.splitAt 10 "abc"
("abc","")
>>> T.splitAt (-1) "abc"
("","abc")
```

see: take, drop, breakOn

@fn breakOn
breakOn :: HasCallStack => Text -> Text -> (Text, Text)

Splits a text at the first occurrence of a substring, which stays at the start of the second part.

`T.breakOn needle haystack` returns the text before the first match and the
rest of the text starting with the match. If there is no match, the second
part is empty. The needle must not be empty.

Searching takes *O(m + n)* time in the lengths of the needle and the
haystack, and in rare bad cases tends towards *O(m * n)*.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.breakOn "::" "a::b::c"
("a","::b::c")
>>> T.breakOn "/" "no-slash"
("no-slash","")
>>> T.breakOn "" "abc"
*** Exception: Data.Text.breakOn: empty input
```

To drop the separator from the second part, use `T.drop (T.length
needle)` or [[stripPrefix]] on it.

see: breakOnEnd, breakOnAll, splitOn, break

@fn breakOnEnd
breakOnEnd :: HasCallStack => Text -> Text -> (Text, Text)

Splits a text at the last occurrence of a substring, which stays at the end of the first part.

If there is no match, the first part is empty and the second is the whole
text. The needle must not be empty.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.breakOnEnd "::" "a::b::c"
("a::b::","c")
>>> T.breakOnEnd "/" "file.txt"
("","file.txt")
```

see: breakOn

@fn break
break :: (Char -> Bool) -> Text -> (Text, Text)

Splits a text before the first character that satisfies the predicate.

`T.break p t` is `(T.takeWhile (not . p) t, T.dropWhile (not . p) t)`.
To split on a substring instead of a predicate, use [[breakOn]].

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.break (== '=') "key=value"
("key","=value")
>>> T.break (== '=') "novalue"
("novalue","")
```

see: span, breakOn

@fn span
span :: (Char -> Bool) -> Text -> (Text, Text)

Splits a text after the longest prefix whose characters satisfy the predicate.

`T.span p t` is `(T.takeWhile p t, T.dropWhile p t)`, computed in one pass.

```haskell
{-# LANGUAGE OverloadedStrings #-}
import Data.Char (isDigit)

>>> T.span isDigit "42px"
("42","px")
>>> T.span isDigit "px"
("","px")
```

see: break, spanM

@fn spanM
spanM :: Monad m => (Char -> m Bool) -> Text -> m (Text, Text)
alias: spanEndM

Splits a text like `span`, with a predicate that runs in a monad. `spanEndM` works from the end of the text.

The predicate runs on one character at a time, from the start (or from the
end for `spanEndM`), until it returns `False`. `spanEndM` returns the
matching suffix as the second component. Both functions were added in
`text-2.0.1`.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.spanM (\c -> do { print c; pure (c /= 'b') }) "abc"
'a'
'b'
("a","bc")
>>> T.spanEndM (\c -> pure (c == 'z')) "abzz"
("ab","zz")
```

see: span

@fn group
group :: Text -> [Text]

Splits a text into runs of equal adjacent characters.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.group "aabccc"
["aa","b","ccc"]
>>> T.group ""
[]
```

see: groupBy

@fn groupBy
groupBy :: (Char -> Char -> Bool) -> Text -> [Text]

Splits a text into runs in which each character is related to the first character of the run.

The predicate compares the first character of the current run with each
following character, as `Data.List.groupBy` does.

```haskell
{-# LANGUAGE OverloadedStrings #-}
import Data.Char (isDigit)
import Data.Function (on)

>>> T.groupBy ((==) `on` isDigit) "abc123de4"
["abc","123","de","4"]
```

see: group, split

@fn inits
inits :: Text -> [Text]

Returns all prefixes of a text, shortest first.

The list starts with the empty text and ends with the text itself. Each
prefix shares the original array.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.inits "abc"
["","a","ab","abc"]
>>> T.inits ""
[""]
```

see: tails

@fn tails
tails :: Text -> [Text]

Returns all suffixes of a text, longest first.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.tails "abc"
["abc","bc","c",""]
>>> T.tails ""
[""]
```

see: inits

## Splitting

@fn splitOn
splitOn :: HasCallStack => Text -> Text -> [Text]

Splits a text on every occurrence of a separator, removing the separators.

`T.splitOn sep t` always returns at least one element. Adjacent separators
produce empty texts, and so does a separator at either end. The separator
must not be empty, and an empty separator throws an exception. Searching
has the same cost as [[breakOn]].

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.splitOn "," "a,b,,c"
["a","b","","c"]
>>> T.splitOn ", " "one, two"
["one","two"]
>>> T.splitOn "," ""
[""]
>>> T.splitOn "" "abc"
*** Exception: Data.Text.splitOn: empty input
```

`T.intercalate sep . T.splitOn sep` is the identity.

see: split, intercalate, breakOnAll

@fn split
split :: (Char -> Bool) -> Text -> [Text]

Splits a text on every character that satisfies the predicate, removing those characters.

As with [[splitOn]], the result always has at least one element and
adjacent separators produce empty texts.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.split (`elem` (",;" :: String)) "a,b;c"
["a","b","c"]
>>> T.split (== ',') "a,,b"
["a","","b"]
>>> T.split (== ',') ""
[""]
```

see: splitOn, words

@fn chunksOf
chunksOf :: Int -> Text -> [Text]

Splits a text into pieces of *n* characters, with a shorter last piece if needed.

A count of zero or less gives the empty list.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.chunksOf 3 "abcdefgh"
["abc","def","gh"]
>>> T.chunksOf 3 ""
[]
>>> T.chunksOf 0 "abc"
[]
```

see: splitAt

@fn lines
lines :: Text -> [Text]

Splits a text into lines at newline characters, removing the newlines.

Only `'\n'` ends a line, so text with Windows line endings keeps a `'\r'` at
the end of each line. A trailing newline does not produce an empty last
line.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.lines "one\ntwo\n\nfour\n"
["one","two","","four"]
>>> T.lines "dos\r\nline"
["dos\r","line"]
>>> T.lines ""
[]
```

see: unlines, splitOn

@fn words
words :: Text -> [Text]

Splits a text into words separated by white space, discarding the white space.

Runs of white space count as one separator, and white space at either end
is ignored, so the result never contains empty texts.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.words "  the quick\tbrown\nfox "
["the","quick","brown","fox"]
>>> T.words "   "
[]
```

see: unwords, split

@fn unlines
unlines :: [Text] -> Text

Joins lines, adding a newline after each one.

Every line, including the last, is followed by `'\n'`, so `T.unlines .
T.lines` adds a newline to text that did not end with one.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.unlines ["one", "two"]
"one\ntwo\n"
>>> T.unlines []
""
```

see: lines, intercalate

@fn unwords
unwords :: [Text] -> Text

Joins words with a single space between each pair.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.unwords ["the", "quick", "fox"]
"the quick fox"
>>> T.unwords (T.words "  spaced   out ")
"spaced out"
```

see: words, intercalate

## Predicates

@fn isPrefixOf
isPrefixOf :: Text -> Text -> Bool

Returns `True` if the first text is a prefix of the second.

This takes *O(n)* time in the length of the prefix. The empty text is a
prefix of every text.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> "http" `T.isPrefixOf` "https://example.org"
True
>>> T.isPrefixOf "abc" "ab"
False
>>> T.isPrefixOf "" "anything"
True
```

To test and remove the prefix in one step, use [[stripPrefix]].

see: isSuffixOf, isInfixOf, stripPrefix

@fn isSuffixOf
isSuffixOf :: Text -> Text -> Bool

Returns `True` if the first text is a suffix of the second.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> ".hs" `T.isSuffixOf` "Main.hs"
True
>>> T.isSuffixOf ".hs" "Main.lhs.bak"
False
```

see: isPrefixOf, stripSuffix

@fn isInfixOf
isInfixOf :: Text -> Text -> Bool

Returns `True` if the first text occurs anywhere in the second.

This takes *O(m + n)* time in typical cases, using the same search as
[[breakOn]]. The empty text occurs in every text.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> "ell" `T.isInfixOf` "hello"
True
>>> T.isInfixOf "xyz" "hello"
False
>>> T.isInfixOf "" "hello"
True
```

see: isPrefixOf, breakOn, count

## View functions

@fn stripPrefix
stripPrefix :: Text -> Text -> Maybe Text

Removes a prefix from a text, or returns `Nothing` if the text does not start with it.

This combines [[isPrefixOf]] and [[drop]], and it is convenient in view
patterns and `case` expressions.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.stripPrefix "Bearer " "Bearer abc123"
Just "abc123"
>>> T.stripPrefix "Bearer " "Basic xyz"
Nothing
>>> T.stripPrefix "" "same"
Just "same"
```

see: stripSuffix, isPrefixOf, strip

@fn stripSuffix
stripSuffix :: Text -> Text -> Maybe Text

Removes a suffix from a text, or returns `Nothing` if the text does not end with it.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.stripSuffix ".hs" "Main.hs"
Just "Main"
>>> T.stripSuffix ".hs" "Main.rs"
Nothing
```

see: stripPrefix, isSuffixOf

@fn commonPrefixes
commonPrefixes :: Text -> Text -> Maybe (Text, Text, Text)

Returns the longest common prefix of two texts and what remains of each, or `Nothing` if they share no prefix.

The result is `Just (prefix, restOfFirst, restOfSecond)`. It is `Nothing`
when the texts start with different characters or either text is empty.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.commonPrefixes "foobar" "fooquux"
Just ("foo","bar","quux")
>>> T.commonPrefixes "abc" "abc"
Just ("abc","","")
>>> T.commonPrefixes "x" "y"
Nothing
```

see: stripPrefix

## Searching

@fn filter
filter :: (Char -> Bool) -> Text -> Text

Returns the characters of a text that satisfy the predicate, in order.

```haskell
{-# LANGUAGE OverloadedStrings #-}
import Data.Char (isAlpha)

>>> T.filter isAlpha "a1-b2-c3"
"abc"
>>> T.filter (/= ' ') "no spaces here"
"nospaceshere"
```

see: partition, find

@fn breakOnAll
breakOnAll :: HasCallStack => Text -> Text -> [(Text, Text)]

Returns every way of splitting a text at an occurrence of a substring.

Each pair is the result that [[breakOn]] would give at one occurrence. The
first part of each pair is everything before the match and the second part
starts with the match. Matches do not overlap, and the needle must not be
empty.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.breakOnAll "::" "a::b::c"
[("a","::b::c"),("a::b","::c")]
>>> T.breakOnAll "/" "none"
[]
```

see: breakOn, splitOn, count

@fn find
find :: (Char -> Bool) -> Text -> Maybe Char

Returns the first character that satisfies the predicate, or `Nothing`.

```haskell
{-# LANGUAGE OverloadedStrings #-}
import Data.Char (isUpper)

>>> T.find isUpper "camelCase"
Just 'C'
>>> T.find isUpper "lower"
Nothing
```

see: findIndex, filter, any

@fn elem
elem :: Char -> Text -> Bool

Returns `True` if the character occurs in the text.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.elem '@' "user@example.org"
True
>>> T.elem '@' ""
False
```

To search for a substring, use [[isInfixOf]].

see: any, find, isInfixOf

@fn partition
partition :: (Char -> Bool) -> Text -> (Text, Text)

Splits a text into the characters that satisfy the predicate and those that do not.

Both results keep the original order. `T.partition p t` is
`(T.filter p t, T.filter (not . p) t)`.

```haskell
{-# LANGUAGE OverloadedStrings #-}
import Data.Char (isDigit)

>>> T.partition isDigit "a1b2c3"
("123","abc")
```

see: filter, span

## Indexing

@fn index
index :: HasCallStack => Text -> Int -> Char

Returns the character at a zero-based position, and throws an exception if the position is out of range.

This takes *O(n)* time, because the UTF-8 data must be walked from the
start to find the position. A loop that calls `index` for every position is
therefore quadratic, and a fold or [[unpack]] is the better tool for
visiting every character.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.index "hello" 1
'e'
>>> T.index "hello" 5
*** Exception: Data.Text.Internal.Fusion.Common.index: Index too large
>>> T.index "hello" (-1)
*** Exception: Data.Text.Internal.Fusion.Common.index: Negative index
```

see: findIndex, splitAt

@fn findIndex
findIndex :: (Char -> Bool) -> Text -> Maybe Int

Returns the position of the first character that satisfies the predicate, or `Nothing`.

The position counts characters from zero.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.findIndex (== '=') "key=value"
Just 3
>>> T.findIndex (== '=') "key"
Nothing
```

see: find, index, breakOn

@fn count
count :: HasCallStack => Text -> Text -> Int

Returns the number of non-overlapping occurrences of a substring in a text.

`T.count needle haystack` takes the needle first. Matches are counted from
left to right without overlap, and the needle must not be empty.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.count "an" "banana"
2
>>> T.count "aa" "aaaa"
2
>>> T.count "" "abc"
*** Exception: Data.Text.count: empty input
```

To count a single character, `T.count (T.singleton c)` and
`T.length (T.filter (== c) t)` both work.

see: breakOnAll, isInfixOf

## Zipping

@fn zip
zip :: Text -> Text -> [(Char, Char)]

Pairs up the characters of two texts, stopping at the end of the shorter one.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.zip "abc" "xy"
[('a','x'),('b','y')]
>>> T.zip "" "xy"
[]
```

see: zipWith

@fn zipWith
zipWith :: (Char -> Char -> Char) -> Text -> Text -> Text

Combines the characters of two texts with a function, stopping at the end of the shorter one.

The function must return a `Char`, because the result is a `Text`. For
other result types, zip the texts with [[zip]] and map over the list.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.zipWith max "abc" "cba"
"cbc"
>>> T.zipWith const "abcdef" "xyz"
"abc"
```

see: zip

## Low-level operations

@fn copy
copy :: Text -> Text

Returns a copy of a text in a new array of exactly the right size.

Substrings returned by functions like [[take]], [[splitOn]] and [[strip]]
share the array of the text they came from, which keeps the whole original
array in memory for as long as the substring is alive. If you keep a small
piece of a large text, such as one field of a file that was read in full,
`copy` lets the large array be collected. The result is equal to the
argument.

```haskell
{-# LANGUAGE OverloadedStrings #-}

>>> T.copy "abc"
"abc"
>>> T.copy (T.take 2 "large input") == "la"
True
```
