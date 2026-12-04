---
title: Data.Char
summary: The Char type, Unicode character classification, case conversion and character escapes.
group: Data
order: 3
module: Data.Char
imports: import Data.Char
links: data-string, data-list
---

`Char` is a Unicode code point. `Data.Char` provides conversions between
characters and their code points, predicates that classify characters, case
conversion, and the escape syntax that `show` and `read` use for characters.
Only `Char` itself is in the Prelude, so the module is imported unqualified,
usually with an import list:

```haskell no-test
import Data.Char (isDigit, isSpace, toUpper)
```

The classification functions follow the Unicode Character Database (version
15.1 in `base-4.18`), so they give sensible answers for letters and digits
outside ASCII. That is often more than you want when you parse a format that
is defined in terms of ASCII, because [[isAlpha]] accepts `'λ'` and
[[isNumber]] accepts `'٣'`. For those formats use [[isDigit]],
[[isAsciiUpper]], [[isAsciiLower]] and [[isAscii]], which only accept ASCII
characters.

```haskell
>>> isAlpha 'λ'
True
>>> isNumber '٣'
True
>>> isDigit '٣'
False
>>> map toUpper "hello, world"
"HELLO, WORLD"
```

Case conversion works one character at a time, so it cannot handle mappings
that change the length of a string, such as German `ß` to `SS`. For full
Unicode case mapping on strings use `Data.Text.toUpper` from [[data-text:]].

A `String` is a list of `Char` (see [[data-string:]]), so the list functions in
[[data-list:]] combine with the predicates here:

```haskell
>>> filter isPunctuation "a-b, (c)!"
"-,()!"
>>> words (map (\c -> if isPunctuation c then ' ' else c) "one,two;three")
["one","two","three"]
```

## The type

@type Char
data Char

Represents a single Unicode code point, from `'\0'` to `'\1114111'` (U+10FFFF).

A `Char` is a code point, which is closer to Rust's `char` than to C's `char`
or a UTF-16 code unit in Java. A character outside the Basic Multilingual
Plane, such as an emoji, is a single `Char`, while a user-perceived character
built from a base letter and combining marks is several. Surrogate code points
(U+D800 to U+DFFF) are valid `Char` values even though they are not valid
Unicode scalar values.

Character literals use single quotes and the same escapes as string
literals, such as `'\n'` and `'\t'`, a decimal `'\955'`, a hexadecimal
`'\x3bb'`, an octal `'\o1673'` and ASCII control names such as `'\DEL'`. `show` escapes every
character outside printable ASCII, which is why GHCi prints `'λ'` as
`'\955'`.

`Char` has instances of `Eq`, `Ord` (by code point), `Show`, `Read`, `Enum`
and `Bounded`.

```haskell
>>> 'λ'
'\955'
>>> length "\x1F600"
1
>>> ['a' .. 'f']
"abcdef"
>>> (minBound, maxBound) :: (Char, Char)
('\NUL','\1114111')
```

see: ord, chr, data-string:String

## Code points

@fn ord
ord :: Char -> Int

Returns the code point of a character.

```haskell
>>> ord 'a'
97
>>> ord 'λ'
955
>>> ord maxBound
1114111
```

see: chr, fromEnum

@fn chr
chr :: Int -> Char

Returns the character with the given code point.

`chr` is partial. It throws for numbers below 0 or above `0x10FFFF`.

```haskell
>>> chr 65
'A'
>>> chr 955
'\955'
>>> chr 0x110000
*** Exception: Prelude.chr: bad argument: 1114112
```

see: ord, toEnum

## Digits

@fn digitToInt
digitToInt :: Char -> Int

Returns the value of a hexadecimal digit, accepting both upper and lower case letters.

It accepts `'0'` to `'9'`, `'a'` to `'f'` and `'A'` to `'F'`, and throws for
anything else. Check with [[isHexDigit]] first, or use `readHex` from
[[numeric-module:]] for whole numbers.

```haskell
>>> digitToInt '7'
7
>>> digitToInt 'F'
15
>>> foldl (\n c -> n * 16 + digitToInt c) 0 "ff"
255
>>> digitToInt 'g'
*** Exception: Char.digitToInt: not a digit 'g'
```

see: intToDigit, isHexDigit

@fn intToDigit
intToDigit :: Int -> Char

Returns the hexadecimal digit for a number from 0 to 15, using lower case letters.

It throws for numbers outside that range.

```haskell
>>> intToDigit 9
'9'
>>> intToDigit 11
'b'
>>> intToDigit 16
*** Exception: Char.intToDigit: not a digit 16
```

see: digitToInt

## Classification

Every predicate here returns `False` for unassigned code points. The ASCII
predicates and [[isDigit]], [[isOctDigit]] and [[isHexDigit]] look only at
the code point. The rest look up the character's [[GeneralCategory]].

@fn isAlpha
isAlpha :: Char -> Bool
alias: isLetter

Returns `True` for letters of any script, upper case, lower case, title case, modifier or other.

`isLetter` is the same function. A letter is a character whose general
category is one of `UppercaseLetter`, `LowercaseLetter`, `TitlecaseLetter`,
`ModifierLetter` or `OtherLetter`. Digits and the underscore are not letters.

```haskell
>>> isAlpha 'é'
True
>>> isLetter 'λ'
True
>>> isAlpha '1'
False
>>> isAlpha '_'
False
```

see: isAlphaNum, isAsciiUpper

@fn isAlphaNum
isAlphaNum :: Char -> Bool

Returns `True` for letters and for numeric characters of any kind.

This is `isAlpha c || isNumber c`, so it accepts digits from other scripts and
characters such as `'½'`.

```haskell
>>> isAlphaNum 'a'
True
>>> isAlphaNum '٣'
True
>>> isAlphaNum '½'
True
>>> isAlphaNum '-'
False
```

see: isAlpha, isNumber

@fn isDigit
isDigit :: Char -> Bool
alias: isOctDigit, isHexDigit

Returns `True` for the ASCII digits `'0'` to `'9'`. `isOctDigit` accepts `'0'` to `'7'`, and `isHexDigit` also accepts `a`–`f` and `A`–`F`.

These three only accept ASCII. Use [[isNumber]] to accept digits from any
script.

```haskell
>>> isDigit '7'
True
>>> isDigit '٣'
False
>>> isOctDigit '8'
False
>>> isHexDigit 'B'
True
```

see: isNumber, digitToInt

@fn isNumber
isNumber :: Char -> Bool

Returns `True` for numeric characters of any script, including fractions and Roman numerals.

A numeric character has the general category `DecimalNumber`,
`LetterNumber` or `OtherNumber`. Only a few of them are decimal digits, so
`isNumber` is rarely the right test in a parser.

```haskell
>>> isNumber '7'
True
>>> isNumber '٣'
True
>>> isNumber '½'
True
```

see: isDigit

@fn isSpace
isSpace :: Char -> Bool

Returns `True` for white space characters, including tab, newline and the Unicode space separators.

It accepts `' '`, `'\t'`, `'\n'`, `'\r'`, `'\f'`, `'\v'`, the no-break space
U+00A0 and the other characters in the `Space` category. It rejects the
zero-width space U+200B, U+0085 and the line and paragraph separators
U+2028 and U+2029. [[data-list:words]] and [[data-list:lines]] split on these
characters.

```haskell
>>> isSpace '\t'
True
>>> isSpace '\160'
True
>>> isSpace '\x2003'
True
>>> isSpace '\8203'
False
```

see: isSeparator

@fn isSeparator
isSeparator :: Char -> Bool

Returns `True` for characters in the Unicode categories `Space`, `LineSeparator` and `ParagraphSeparator`.

Tab and newline are control characters, so they are not separators.

```haskell
>>> isSeparator ' '
True
>>> isSeparator '\160'
True
>>> isSeparator '\t'
False
```

see: isSpace

@fn isUpper
isUpper :: Char -> Bool
alias: isLower

Returns `True` for upper case or title case letters. `isLower` returns `True` for lower case letters.

These two look at the general category, so `isUpper` accepts the title case
letter `'ǅ'`. They reject letters that Unicode treats as cased only through
the derived `Uppercase` and `Lowercase` properties, such as Roman numerals
and the ordinal indicator `'ª'`. Use [[isUpperCase]] and [[isLowerCase]] for
those properties.

```haskell
>>> isUpper 'A'
True
>>> isUpper 'ǅ'
True
>>> isLower 'ß'
True
>>> isLower 'ª'
False
```

see: isUpperCase, isAsciiUpper, toUpper

@fn isUpperCase
isUpperCase :: Char -> Bool
alias: isLowerCase

Returns `True` for characters with the Unicode `Uppercase` property. `isLowerCase` checks the `Lowercase` property.

These were added in `base-4.18` and follow the Unicode definition of case.
They differ from [[isUpper]] and [[isLower]] for title case letters, which
have neither property, and for characters such as `'Ⅷ'` and `'ª'`, which are
cased without being letters of the matching category.

```haskell
>>> isUpperCase 'ǅ'
False
>>> isUpperCase 'Ⅷ'
True
>>> isUpper 'Ⅷ'
False
>>> isLowerCase 'ª'
True
```

see: isUpper

@fn isAsciiUpper
isAsciiUpper :: Char -> Bool
alias: isAsciiLower

Returns `True` for `'A'` to `'Z'`. `isAsciiLower` returns `True` for `'a'` to `'z'`.

```haskell
>>> isAsciiUpper 'Q'
True
>>> isAsciiUpper 'É'
False
>>> isAsciiLower 'z'
True
```

see: isUpper, isAscii

@fn isAscii
isAscii :: Char -> Bool
alias: isLatin1

Returns `True` for the first 128 code points. `isLatin1` returns `True` for the first 256.

```haskell
>>> isAscii '\127'
True
>>> isAscii '\128'
False
>>> isLatin1 'ÿ'
True
```

see: isAsciiUpper

@fn isControl
isControl :: Char -> Bool

Returns `True` for control characters, the code points 0–31 and 127–159.

```haskell
>>> isControl '\n'
True
>>> isControl '\DEL'
True
>>> isControl 'a'
False
```

see: isPrint

@fn isPrint
isPrint :: Char -> Bool

Returns `True` for printable characters, which includes letters, marks, numbers, punctuation, symbols and the space.

Control characters, format characters, surrogates, private-use and
unassigned code points are not printable, and neither are the line and
paragraph separators.

```haskell
>>> isPrint 'λ'
True
>>> isPrint ' '
True
>>> isPrint '\n'
False
```

see: isControl

@fn isPunctuation
isPunctuation :: Char -> Bool

Returns `True` for punctuation characters, including dashes, brackets, quotes and the underscore.

The underscore is `ConnectorPunctuation`. Characters such as `+`, `<`, `$`
and `^` are symbols in Unicode, so they fail this test and pass
[[isSymbol]].

```haskell
>>> isPunctuation '!'
True
>>> isPunctuation '_'
True
>>> isPunctuation '+'
False
```

see: isSymbol

@fn isSymbol
isSymbol :: Char -> Bool

Returns `True` for mathematical, currency, modifier and other symbols.

```haskell
>>> isSymbol '+'
True
>>> isSymbol '€'
True
>>> isSymbol '^'
True
>>> isSymbol '!'
False
```

see: isPunctuation

@fn isMark
isMark :: Char -> Bool

Returns `True` for combining marks, such as accents that attach to the preceding character.

```haskell
>>> isMark '\769'
True
>>> isMark 'e'
False
>>> length "e\769"
2
```

see: generalCategory

@type GeneralCategory
data GeneralCategory = UppercaseLetter | LowercaseLetter | ... | NotAssigned
alias: UppercaseLetter, LowercaseLetter, TitlecaseLetter, ModifierLetter, OtherLetter, NonSpacingMark, SpacingCombiningMark, EnclosingMark, DecimalNumber, LetterNumber, OtherNumber, ConnectorPunctuation, DashPunctuation, OpenPunctuation, ClosePunctuation, InitialQuote, FinalQuote, OtherPunctuation, MathSymbol, CurrencySymbol, ModifierSymbol, OtherSymbol, Space, LineSeparator, ParagraphSeparator, Control, Format, Surrogate, PrivateUse, NotAssigned

Represents the Unicode general category of a character, with one constructor for each of the 30 categories.

| class | constructors, with the Unicode abbreviation |
|---|---|
| Letter | `UppercaseLetter` (Lu), `LowercaseLetter` (Ll), `TitlecaseLetter` (Lt), `ModifierLetter` (Lm), `OtherLetter` (Lo) |
| Mark | `NonSpacingMark` (Mn), `SpacingCombiningMark` (Mc), `EnclosingMark` (Me) |
| Number | `DecimalNumber` (Nd), `LetterNumber` (Nl), `OtherNumber` (No) |
| Punctuation | `ConnectorPunctuation` (Pc), `DashPunctuation` (Pd), `OpenPunctuation` (Ps), `ClosePunctuation` (Pe), `InitialQuote` (Pi), `FinalQuote` (Pf), `OtherPunctuation` (Po) |
| Symbol | `MathSymbol` (Sm), `CurrencySymbol` (Sc), `ModifierSymbol` (Sk), `OtherSymbol` (So) |
| Separator | `Space` (Zs), `LineSeparator` (Zl), `ParagraphSeparator` (Zp) |
| Other | `Control` (Cc), `Format` (Cf), `Surrogate` (Cs), `PrivateUse` (Co), `NotAssigned` (Cn) |

The constructors are declared in the order of the table, and the type has
`Eq`, `Ord`, `Enum`, `Bounded`, `Show` and `Read` instances, so you can
enumerate the categories or test for a range of them.

```haskell
>>> map generalCategory "aA1 ,+"
[LowercaseLetter,UppercaseLetter,DecimalNumber,Space,OtherPunctuation,MathSymbol]
>>> length [minBound .. maxBound :: GeneralCategory]
30
>>> generalCategory '€' `elem` [MathSymbol .. OtherSymbol]
True
```

see: generalCategory

@fn generalCategory
generalCategory :: Char -> GeneralCategory

Returns the Unicode general category of a character.

Code points that the Unicode version in `base` does not assign return
`NotAssigned`.

```haskell
>>> generalCategory 'a'
LowercaseLetter
>>> generalCategory '_'
ConnectorPunctuation
>>> generalCategory '\xD800'
Surrogate
>>> generalCategory '\x10FFFF'
NotAssigned
```

see: GeneralCategory

## Case conversion

@fn toUpper
toUpper :: Char -> Char
alias: toLower

Converts a letter to upper case. `toLower` converts it to lower case. Other characters are returned unchanged.

These use the simple one-to-one case mappings from Unicode. A character whose
upper case form is more than one character, such as `'ß'`, is returned
unchanged, and `toLower` on `'Σ'` always gives `'σ'`, never the final form
`'ς'`.

```haskell
>>> toUpper 'a'
'A'
>>> toUpper 'é'
'\201'
>>> toUpper 'ß'
'\223'
>>> map toLower "HeLLo"
"hello"
```

see: toTitle, isUpper

@fn toTitle
toTitle :: Char -> Char

Converts a letter to title case, which differs from upper case only for a few digraph letters.

For most characters `toTitle` is the same as [[toUpper]]. The difference
shows on digraphs such as `'ǆ'`, whose upper case form is `'Ǆ'` and whose
title case form is `'ǅ'`.

```haskell
>>> toTitle 'a'
'A'
>>> toTitle 'ǆ'
'\453'
>>> toUpper 'ǆ'
'\452'
```

see: toUpper

## Escapes

These functions convert between characters and the escape sequences of
Haskell character and string literals. They are the building blocks of the
`Show` and `Read` instances for `Char` and `String`.

@fn showLitChar
showLitChar :: Char -> ShowS

Prepends a character to a string, escaped as it would be inside a Haskell string literal.

Printable ASCII characters other than the backslash are copied as they are.
Everything else becomes an escape sequence. Unlike `show`, it adds no
quotes and does not escape `'` or `"`. The function looks at the string it
prepends to, and if a numeric escape would run into a following digit, or
`\SO` into an `H`, it inserts the empty escape `\&` to keep them apart.

```haskell
>>> showLitChar '\n' ""
"\\n"
>>> showLitChar 'λ' ""
"\\955"
>>> showLitChar 'a' "bc"
"abc"
>>> showLitChar '\1234' "5"
"\\1234\\&5"
```

see: readLitChar, text-show:showString

@fn readLitChar
readLitChar :: ReadS Char

Parses one character, possibly an escape sequence, from the front of a string.

The result is a `ReadS` list, which is empty if the string is empty or starts
with an invalid escape, and otherwise has one element with the character and
the rest of the input.

```haskell
>>> readLitChar "\\nabc"
[('\n',"abc")]
>>> readLitChar "\\955x"
[('\955',"x")]
>>> readLitChar "abc"
[('a',"bc")]
>>> readLitChar ""
[]
```

see: lexLitChar, showLitChar

@fn lexLitChar
lexLitChar :: ReadS String

Splits one character or escape sequence off the front of a string, without decoding it.

This is the lexer behind [[readLitChar]]. It returns the source text of the
character, which is useful when you need to copy escapes through unchanged.

```haskell
>>> lexLitChar "\\nabc"
[("\\n","abc")]
>>> lexLitChar "\\x41rest"
[("\\x41","rest")]
>>> lexLitChar ""
[]
```

see: readLitChar
