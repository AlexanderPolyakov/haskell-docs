---
title: Data.String
summary: The String type, the IsString class behind OverloadedStrings, and the line and word splitters.
group: Data
order: 3.5
module: Data.String
imports: import Data.String
links: data-char, data-list
---

`Data.String` defines `String`, the list-of-characters type that the Prelude
uses for text, and [[IsString]], the class that lets a string literal stand
for a value of another type when the `OverloadedStrings` extension is on.

The module also re-exports [[data-list:lines]], [[data-list:words]],
[[data-list:unlines]] and [[data-list:unwords]] from the Prelude. They are
documented on [[data-list:]].

```haskell
>>> words "  split these\twords\n"
["split","these","words"]
>>> unlines ["a", "b"]
"a\nb\n"
```

`String` is convenient and is what `show`, `read`, `error` and most of `base`
use, but each character costs a list cell of three machine words, plus a
boxed `Char` for characters outside Latin-1, which makes it slow and large. For text of any size use `Text`
from [[data-text:]], and for binary data use `ByteString` from
[[data-bytestring:]]. The [[strings:]] guide compares the three.

## OverloadedStrings

By default a string literal has type `String`. With the `OverloadedStrings`
extension a literal `"abc"` means `fromString "abc"`, so it can have any type
with an [[IsString]] instance, in the same way that the literal `1` can have
any `Num` type. This is how `Text` and `ByteString` values are written as
literals:

```haskell
{-# LANGUAGE OverloadedStrings #-}

newtype Name = Name String deriving Show

instance IsString Name where
  fromString = Name

>>> :t "hello"
"hello" :: IsString a => a
>>> "alice" :: Name
Name "alice"
```

The extension can make literals ambiguous. Code such as `print (length "abc")`
compiles without it and fails with an ambiguous type error with it, because
`length` accepts any `Foldable`. A type annotation fixes it. GHCi is more
lenient than the compiler here, because its extended defaulting rules pick
a type for you.

```haskell
{-# LANGUAGE OverloadedStrings #-}
{-# LANGUAGE NoExtendedDefaultRules #-}

>>> length "abc"
error: ambiguous type variable t0 arising from a use of length
>>> length ("abc" :: String)
3
```

## The type

@type String
type String = [Char]

Represents text as a lazy list of Unicode characters.

`String` is a type synonym, so every list function works on strings and a
`String` and a `[Char]` are interchangeable. Because it is a list, indexing and
`length` take *O(n)* time, and appending to the end copies the left operand.
String literals are written in double quotes with the same escapes as
[[data-char:Char]] literals.

```haskell
>>> "abc" == ['a', 'b', 'c']
True
>>> head "hello"
'h'
>>> "λx" ++ "!"
"\955x!"
>>> length "naïve"
5
```

see: data-char:Char, data-list:lines

## The class

@class IsString
class IsString a

Types that can be built from a string literal when `OverloadedStrings` is enabled.

The only method is [[fromString]], and it is required. `base` has instances
for `String` (written as `a ~ Char => IsString [a]` so that the type of an
overloaded literal used as a list is inferred as `String`), `Identity` and
`Const`. The `text` and `bytestring` packages provide instances for `Text`
and `ByteString`.

The class has no laws, but an instance should not throw and should keep the
characters. The `ByteString` instance truncates each character to its low
eight bits, so non-Latin-1 literals are silently corrupted.

```haskell
>>> fromString "abc" :: String
"abc"
```

see: fromString

@method fromString
fromString :: IsString a => String -> a

Converts a `String` to a value of the instance type.

With `OverloadedStrings`, GHC inserts a call to `fromString` around every
string literal, so you rarely write it yourself. It is useful in code that
builds a value of a polymorphic string type from a runtime `String`.

```haskell
import Data.Functor.Identity

>>> fromString "x" :: Identity String
Identity "x"
>>> fromString (show 42) :: String
"42"
```

see: IsString
