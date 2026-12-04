---
title: Lexical Structure
summary: Comments, identifiers, operators, literals, reserved words and the layout rule.
group: Syntax
order: 1
links: expressions, bindings, patterns
---

Haskell source is Unicode text. The lexer splits it into identifiers,
operator symbols, literals, special characters such as parentheses and
commas, and whitespace. Two rules make the lexical level of Haskell
different from most C-family languages.

The first is that case carries meaning. A name that starts with a lowercase
letter or an underscore is a variable, and a name that starts with an
uppercase letter is a data constructor, type, type class or module. You
cannot name a function `Parse` or a type `point`. Operators follow the same
split, with symbols that start with `:` reserved for constructors.

The second is the *layout rule*. Blocks of declarations, `case`
alternatives and `do` statements are delimited by indentation, and the
compiler turns the indentation into braces and semicolons before parsing.
Every layout block can also be written with explicit braces, which is
occasionally useful on a single line or in generated code.

```haskell
area :: Double -> Double
area r = pi * square r
  where
    square x = x * x   -- local helper, indented under `where`

>>> area 1
3.141592653589793
>>> let { a = 1; b = 2 } in a + b
3
```

Literals are overloaded. The literal `42` has type `Num a => a` and becomes
an `Int`, `Integer`, `Double` or any other numeric type, depending on where it
is used. String literals have type `String`, which is a list of `Char`,
unless the `OverloadedStrings` extension is on (see [[ext-syntax:]]).

## Comments

@syntax line-comment
-- text

Starts a comment that ends at the end of the line.

The comment begins with two or more dashes followed by a character that is
not an operator symbol. A sequence such as `-->` or `|--` is an ordinary
operator, but a token made only of dashes, such as `---`, always starts a
comment. Inside a string literal, `--` has no special meaning.

```haskell
>>> 1 + 1 -- the rest of this line is ignored
2
>>> "-- inside a string"
"-- inside a string"
>>> let (|--) a b = a + b in 2 |-- 3
5
>>> let a --- b = a in 1
error: parse error, because `---` starts a comment
```

Comments of the form `-- |` and `-- ^` are Haddock documentation comments,
attached to the next and to the previous declaration respectively. The space
after `--` matters there, because `--|` lexes as an operator.

see: block-comment

@syntax block-comment
{- text -}

Encloses a comment that can span several lines and can be nested.

Block comments nest, so you can comment out a region that already contains
block comments. A block comment can appear anywhere whitespace can, including
inside an expression.

```haskell
x :: Int
x = 1 {- a block comment
         over two lines -} + 2

>>> x
3
>>> {- outer {- inner -} still a comment -} 42
42
```

The forms `{-# ... #-}` are pragmas, which the compiler reads (see
[[pragmas:]]), and `{-| ... -}` is a Haddock documentation comment.

see: line-comment

## Identifiers and operators

@syntax identifier
name  name'  _name  Name  Module.Name

Names a variable, type variable, constructor, type, class or module.

An identifier is a letter or underscore followed by letters, digits,
underscores and single quotes. Letters include non-ASCII Unicode letters.
The first character decides the namespace:

| first character | names |
|---|---|
| lowercase letter or `_` | variables, functions, type variables, record fields |
| uppercase letter | data constructors, types, type classes, modules |

A trailing quote is conventional for a modified version of a value
(`x'`, `foldl'`). A leading underscore marks a variable as intentionally
unused, which silences GHC's unused-binding warnings. The single character
`_` is a wildcard and not an identifier (see [[patterns:wildcard]]).

```haskell
>>> let x' = 1; x'' = 2 in x' + x''
3
>>> let café = 1; π = 3 in café + π
4
>>> let Point = 1 in Point
error: an uppercase name in a binding position is a constructor pattern
```

The words `as`, `qualified`, `hiding` and `family` have special meaning
only in certain positions and can be used as ordinary variable names.

see: operator, reserved-words

@syntax operator
a <+> b  (<+>)  a `f` b  a :| b

Names a function or constructor written with symbol characters and used infix.

An operator is a sequence of the symbol characters
`` ! # $ % & * + . / < = > ? @ \ ^ | - ~ : `` and Unicode symbol or
punctuation characters. Operators that start with `:` are constructor
operators, such as `:` for lists and `:|` for non-empty lists. Every other
operator is a variable.

Wrapping an operator in parentheses turns it into an ordinary prefix name,
which is how you pass it as an argument or give it a type signature. Wrapping
an alphanumeric identifier in backticks turns it into an infix operator.

```haskell
>>> (+) 2 3
5
>>> 7 `div` 2
3
>>> foldr (:) [] "abc"
"abc"
>>> :t (:)
(:) :: a -> [a] -> [a]
```

Some symbol sequences are reserved and cannot be defined as operators (see
[[reserved-words]]). Operators are defined like functions (see
[[bindings:operator-definition]]) and their precedence comes from a fixity
declaration (see [[bindings:fixity-declaration]]).

see: identifier, expressions:section

@syntax qualified-name
Module.name  Module.Type  Module.+

Refers to a name exported by a module imported under that qualifier.

A qualified name is a module name or alias, a dot, and the name, with no
spaces. It is a single token, so a dot between two capitalised words or
between a capitalised word and a lowercase name is read as qualification. A
dot with spaces around it, or between two lowercase names, is the
composition operator `.`. Qualified operators are written the same way and
are still used infix.

```haskell
>>> Prelude.map succ [1, 2]
[2,3]
>>> 3 Prelude.+ 4
7
>>> let f = (+ 1); g = (* 2) in (f.g) 5
11
>>> Just.negate 3
error: Not in scope, because `Just.negate` is read as a qualified name
```

Writing `Just . negate` with spaces composes the two functions as intended.
With the `OverloadedRecordDot` extension, `r.field` becomes field access
instead of composition (see [[ext-records-deriving:]]).

see: modules:

@syntax reserved-words
case class data default deriving do else foreign if import in infix infixl infixr instance let module newtype of then type where _

Lists the keywords and reserved symbols that cannot be used as names.

The keywords in the signature above cannot be used as identifiers. The
following symbol sequences are reserved and cannot be defined as operators:

| symbol | use |
|---|---|
| `..` | arithmetic sequences, import and export lists |
| `:` | list constructor (predefined, cannot be redefined) |
| `::` | type signatures and annotations |
| `=` | definitions |
| `\` | lambda |
| `|` | guards, comprehensions, alternatives in `data` |
| `<-` | generators and binds |
| `->` | function types, `case` alternatives, lambdas |
| `@` | as-patterns and type applications |
| `~` | lazy patterns and type equality |
| `=>` | contexts |

GHC treats a few more words as keywords in some positions or under some
extensions. `forall` is a keyword in types, and `mdo`, `rec`, `proc` and
`pattern` become keywords when `RecursiveDo`, `Arrows` or `PatternSynonyms`
is on. Using `forall` as a variable name produces a warning, and it will
become an error in a later GHC.

```haskell
>>> let as = 1; qualified = 2; hiding = 3 in as + qualified + hiding
6
>>> let data = 1 in data
error: parse error on input ‘data’
>>> let x .. y = x in 1
error: parse error, because `..` is reserved
```

see: identifier, operator

## Literals

@syntax integer-literal
42  0x2A  0o52  0b101010  1_000_000

Writes an integer in decimal, hexadecimal, octal or binary.

The prefixes `0x`, `0o` and `0b` (or `0X`, `0O`, `0B`) select the base.
Underscores between digits are ignored and may be used for grouping. Binary
literals and underscores are part of GHC2021 and need the `BinaryLiterals`
and `NumericUnderscores` extensions under Haskell2010.

An integer literal stands for `fromInteger n`, so it has type `Num a => a`
and takes whatever numeric type the context requires, including `Double`.
If the value does not fit the type, it wraps around and GHC prints an
`-Woverflowed-literals` warning.

```haskell
>>> 0x2A + 0o52 + 0b101010
126
>>> 1_000_000
1000000
>>> :t 42
42 :: Num a => a
>>> 1 :: Double
1.0
```

A minus sign is never part of a literal. `-1` is the negation of `1`, so
`f -1` parses as `f - 1`. Write `f (-1)` (see [[expressions:negation]]).

see: float-literal

@syntax float-literal
3.14  1e-3  6.02e23  0x1.8p1

Writes a fractional number with a decimal point, an exponent, or both.

A floating literal needs digits on both sides of the decimal point, so `.5`
and `5.` are syntax errors. An exponent alone, as in `1e3`, also makes a
floating literal. Hexadecimal floating literals with a binary exponent
(`0x1.8p1` is 1.5 × 2¹) are part of GHC2021.

A floating literal stands for `fromRational r`, so its type is
`Fractional a => a`. It can be used at `Double`, `Float`, `Rational` or any
other `Fractional` type, but never at `Int`.

```haskell
>>> 1e-2
1.0e-2
>>> 0x1.8p1
3.0
>>> :t 1.5
1.5 :: Fractional a => a
>>> 1.5 :: Int
error: No instance for ‘Fractional Int’
>>> .5
error: parse error on input ‘.’
```

see: integer-literal

@syntax char-literal
'a'  '\n'  '\x41'

Writes a single `Char`, which is a Unicode code point.

A character literal holds exactly one character or one escape sequence (see
[[escape]]). An empty literal `''` and a literal with two characters are
syntax errors. The `Show` instance writes non-ASCII characters as decimal
escapes, so GHCi displays `'é'` as `'\233'`.

```haskell
>>> 'a'
'a'
>>> ['\65', '\x41', '\o101']
"AAA"
>>> '\x1F600'
'\128512'
>>> 'ab'
error: a character literal holds one character
```

see: string-literal, escape

@syntax string-literal
"text"

Writes a `String`, which is a list of `Char`.

A string literal has type `String`, a synonym for `[Char]`, so every list
function works on it. With the `OverloadedStrings` extension the literal
becomes `fromString "text"` and can also be a `Text` or `ByteString` (see
[[data-string:]]).

A *gap* lets a string continue on the next line. A backslash ends the line
and another backslash on the next line resumes the string, and all
whitespace between the two backslashes is dropped.

```haskell
>>> :t "abc"
"abc" :: String
>>> "abc" == ['a', 'b', 'c']
True
>>> :{
>>> "one long \
>>>     \string"
>>> :}
"one long string"
>>> putStrLn "caf\233"
café
```

`show` escapes non-ASCII characters, so GHCi prints `"café"` as
`"caf\233"`. Use `putStrLn` to see the text itself.

see: char-literal, escape

@syntax escape
\n  \t  \\  \"  \'  \65  \x41  \o101  \^A  \NUL  \&

Writes a special character inside a character or string literal.

| escape | character |
|---|---|
| `\a` `\b` `\f` `\n` `\r` `\t` `\v` | bell, backspace, form feed, newline, carriage return, tab, vertical tab |
| `\\` `\"` `\'` | backslash, double quote, single quote |
| `\65`, `\x41`, `\o101` | code point in decimal, hexadecimal or octal |
| `\^A` to `\^Z`, `\^@`, `\^[` and so on | control characters |
| `\NUL`, `\SOH`, … `\DEL`, `\SP` | ASCII control character names |
| `\&` | empty, only allowed in strings |

Numeric escapes take as many digits as they can, so `"\1234"` is the single
character U+04D2. The empty escape `\&` ends a numeric escape before a digit,
and separates `\SO` from a following `H`, which would otherwise read as
`\SOH`.

```haskell
>>> length "\1234"
1
>>> "\1234\&5" == ['\1234', '5']
True
>>> length "\SO\&H"
2
>>> '\t' == '\x09'
True
```

see: char-literal, string-literal

## Layout

@syntax layout
where / let / do / of followed by indented items

Delimits blocks by indentation after `where`, `let`, `do` and `of`.

When one of the keywords `where`, `let`, `do` or `of` is not followed by
`{`, the column of the next token opens an implicit block. From then on:

1. A line that starts at the block's column begins a new item, as if a `;`
   were inserted before it.
2. A line indented further continues the current item.
3. A line indented less closes the block, as if a `}` were inserted. It can
   close several nested blocks at once.

A block is also closed when the next token could not otherwise be parsed.
This is what lets `let x = 1 in x` work on one line, because the `in` closes
the `let` block. A closing parenthesis or a comma closes an inner block the same way.

The top level of a module is a layout block as well, opened by the `where`
after the module header, so all top-level declarations start in the same
column, normally the first.

```haskell
classify :: Int -> String
classify n = case n of
  0 -> "zero"
  _ -> label
  where
    label = "other"

>>> classify 0
"zero"
>>> classify 7
"other"
```

The items of a block must line up exactly. Indenting an item further makes
it a continuation of the previous item, and indenting it less closes the
block early. Both are usually parse errors, as in this `let`, where `b` is
indented two columns less than `a`:

```haskell no-test
let a = 1
  b = 2
in a + b
-- error: [GHC-58481] parse error on input ‘b’
```

Sometimes the misplaced line still parses and changes the meaning. In `g`
below, `+ 10` is indented less than the alternatives, so it closes the `case`
block and is added to the whole `case` expression. In `h` it is indented
further and continues the last alternative.

```haskell
g :: Int -> Int
g x = case x of
    0 -> 1
    _ -> 2
  + 10

h :: Int -> Int
h x = case x of
    0 -> 1
    _ -> 2
      + 10

>>> (g 0, g 5)
(11,12)
>>> (h 0, h 5)
(1,12)
```

Layout also extends to the extensions that add block keywords, `\case`,
`mdo`, `rec` and `if |`. The indentation of an item's first line is what
counts, so a long expression can wrap onto lines indented by any amount
deeper than the block column.

GHC expands tabs to the next multiple of 8 columns and warns about them by
default (`-Wtabs`), so Haskell code is indented with spaces.

see: explicit-braces, bindings:where, expressions:let, do-notation:do

@syntax explicit-braces
{ item1; ... }

Writes a layout block with braces and semicolons in place of indentation.

If the token after `where`, `let`, `do` or `of` is `{`, the layout rule is
off for that block and items are separated by `;`. Indentation inside
explicit braces is free. Explicit braces are mostly used on one line in
GHCi, and in generated code.

```haskell
>>> let { a = 1; b = 2 } in a + b
3
>>> let n = 3 in case n of { 0 -> "zero"; _ -> "other" }
"other"
>>> do { putStrLn "a"; putStrLn "b" }
a
b
```

Inside an implicit layout block, a semicolon separates items written on the
same line, so `let x = 1; y = 2 in x + y` is valid without braces.

see: layout
