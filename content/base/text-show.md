---
title: Text.Show
summary: The Show class for converting values to Haskell source syntax, and ShowS helpers for writing instances.
group: Text
order: 1
module: Text.Show
imports: import Text.Show
links: text-read, data-char
---

The [[Show]] class converts a value to a `String`, and GHCi uses it to print
every result. A derived `Show` instance produces Haskell source syntax, so the
output of `show` can usually be pasted back into code or parsed with
[[text-read:read]]. It is a debugging and serialisation format, comparable to
Rust's `Debug` or Python's `repr`, and it is not meant for user-facing text.

Everything in this module except [[showListWith]] is exported by the Prelude,
so you only import `Text.Show` for that function.

```haskell
>>> show (Just (-3))
"Just (-3)"
>>> show "quote\"and\nnewline"
"\"quote\\\"and\\nnewline\""
>>> show [Left 1, Right 'x']
"[Left 1,Right 'x']"
```

## ShowS

`show` returns a `String`, and building a large string with `++` is slow when
the left operands are long, because each `++` copies its left argument.
[[ShowS]] avoids this by representing a partial result as a function that
prepends text to whatever comes after it. Functions of type `ShowS` are
combined with `.`, and the result is applied to `""` at the end, so every
piece is copied once. This is the technique known elsewhere as a difference
list.

```haskell
>>> (showString "x = " . shows 42 . showChar ';') ""
"x = 42;"
```

Hand-written instances usually define [[showsPrec]] with these helpers. The
[[showsPrec]] entry has a complete example.

## The class

@class Show
class Show a

Types whose values can be converted to a string, usually in the syntax of a Haskell expression.

The methods are [[showsPrec]], [[show]] and [[showList]], and the minimal
complete definition is either `showsPrec` or `show`.

A derived instance follows these rules:

- Constructors are shown by name with their arguments separated by spaces,
  and arguments are parenthesised when they are not atomic.
- Negative numbers are parenthesised when they appear as arguments.
- Records are shown with field names and braces, as `R {x = 1, y = 2}`.
- Infix constructors such as `:+:` are shown infix, with parentheses that
  respect their declared fixity.
- `Char` and `String` values are shown as quoted literals with escapes, and
  every character outside printable ASCII is escaped as a decimal code.

The expectation, which `base` follows for all its types, is that
`read (show x) == x` whenever the type also has a [[text-read:Read]]
instance. Types such as `Map` and `Set` show as `fromList [...]`, which is
an expression that rebuilds the value.

`base` has instances for all its standard types, for lists, and for tuples
of up to 15 elements. Functions have no `Show` instance, so a type with a
function field cannot derive `Show`.

```haskell
data Shape = Circle Double | Rect { w :: Double, h :: Double }
  deriving Show

data Pair = Int :*: Int deriving Show

>>> Circle 1.5
Circle 1.5
>>> Rect 2 3
Rect {w = 2.0, h = 3.0}
>>> Just (Circle (-1))
Just (Circle (-1.0))
>>> Just (1 :*: 2)
Just (1 :*: 2)
>>> show 'λ'
"'\\955'"
>>> show id
error: No instance for (Show (a -> a))
```

To print text for people, build the string yourself or use
[[text-printf:printf]], and use `putStrLn` instead of `print` so that strings
are not quoted and escaped.

see: text-read:Read, showsPrec

@method showsPrec
showsPrec :: Show a => Int -> a -> ShowS

Converts a value to a `ShowS`, adding parentheses if the surrounding context has a precedence above the given one.

The first argument is the operator precedence of the context, from 0 (top
level) to 11 (an argument of a constructor application). An instance wraps
its output in parentheses when that precedence is higher than the precedence
of its own outermost form. Constructor application has precedence 10, so a
derived instance parenthesises a constructor with arguments when the context
is 11, and shows its own arguments at precedence 11. An infix operator
declared `infixl 6` uses 6, and shows its operands at 6 and 7.

```haskell
>>> showsPrec 11 (Just 3) ""
"(Just 3)"
>>> showsPrec 10 (Just 3) ""
"Just 3"
>>> showsPrec 11 (-5 :: Int) ""
"(-5)"
```

The following instance shows an expression tree with as few parentheses as
`+` and `*` need. Because `showsPrec` is defined, `show` and `showList`
work through their default definitions.

```haskell
data Expr = Lit Int | Add Expr Expr | Mul Expr Expr

instance Show Expr where
  showsPrec _ (Lit n) = shows n
  showsPrec d (Add a b) =
    showParen (d > 6) $ showsPrec 6 a . showString " + " . showsPrec 7 b
  showsPrec d (Mul a b) =
    showParen (d > 7) $ showsPrec 7 a . showString " * " . showsPrec 8 b

>>> Add (Lit 1) (Mul (Lit 2) (Lit 3))
1 + 2 * 3
>>> Mul (Add (Lit 1) (Lit 2)) (Lit 3)
(1 + 2) * 3
>>> Just (Add (Lit 1) (Lit 2))
Just (1 + 2)
```

The last example shows a limitation of this instance. It does not
parenthesise at precedence 11, so a `Maybe Expr` prints as text that does
not parse back as Haskell. That is acceptable for a pretty printer, but an
instance meant to round-trip through `read` should use the precedences of
real constructors.

see: showParen, shows, show

@method show
show :: Show a => a -> String

Converts a value to a `String`.

The default definition is `show x = showsPrec 0 x ""`, so values are shown
without outer parentheses. If you write an instance by hand and only need
simple output, defining `show` alone is enough.

```haskell
>>> show 42
"42"
>>> show (Just (-1))
"Just (-1)"
>>> show 1.0e-2
"1.0e-2"
>>> show "hi"
"\"hi\""
```

`show` on a `String` adds quotes and escapes. Use the string directly when
you want its contents.

see: showsPrec, print

@method showList
showList :: Show a => [a] -> ShowS

Converts a list of values to a `ShowS`, which lets a type choose how lists of it are shown.

The default shows `[x,y,z]` using [[showsPrec]] for the elements. The `Char`
instance overrides it, which is how `[Char]` shows as a quoted string
instead of a list of characters. You rarely need to define it.

```haskell
>>> showList [1, 2, 3 :: Int] ""
"[1,2,3]"
>>> showList "abc" ""
"\"abc\""
```

see: showListWith

## Helpers

@type ShowS
type ShowS = String -> String

Represents a string under construction as a function that prepends it to its argument.

Compose `ShowS` values with `.` and apply the result to `""`, or to a suffix,
to get a `String`. Composition is *O(1)*, and the final string is built in
time linear in its length.

```haskell
>>> let s = showString "ab" . showChar 'c' :: ShowS
>>> s ""
"abc"
>>> s "-tail"
"abc-tail"
```

see: shows, showString

@fn shows
shows :: Show a => a -> ShowS

Converts a value to a `ShowS` at precedence 0.

`shows` is `showsPrec 0`.

```haskell
>>> shows 12 " apples"
"12 apples"
>>> (shows 1 . showChar '/' . shows 2) ""
"1/2"
```

see: showsPrec

@fn showString
showString :: String -> ShowS

Prepends a string literally, without quotes or escapes.

`showString` is `(++)`.

```haskell
>>> showString "ab" "cd"
"abcd"
>>> (showString "Point " . shows 1) ""
"Point 1"
```

see: showChar, shows

@fn showChar
showChar :: Char -> ShowS

Prepends a single character literally, without quotes or escapes.

`showChar` is `(:)`.

```haskell
>>> showChar 'x' "yz"
"xyz"
>>> showChar '\n' ""
"\n"
```

see: showString, data-char:showLitChar

@fn showParen
showParen :: Bool -> ShowS -> ShowS

Wraps a `ShowS` in parentheses if the condition is `True`.

The condition is normally a precedence test such as `d > 10`, as in the
[[showsPrec]] example.

```haskell
>>> showParen True (showString "a b") ""
"(a b)"
>>> showParen False (showString "a b") ""
"a b"
```

see: showsPrec

@fn showListWith
showListWith :: (a -> ShowS) -> [a] -> ShowS

Shows a list in the standard `[x,y,z]` syntax, using the given function for the elements.

This is useful in a `Show` instance for a container whose elements are shown
in a custom way, or for showing a list without going through the element
type's `Show` instance. It is the only function in this module that the
Prelude does not export.

```haskell
>>> showListWith shows [1, 2, 3] ""
"[1,2,3]"
>>> showListWith (\x -> shows x . showChar '!') [1, 2] ""
"[1!,2!]"
>>> showListWith shows ([] :: [Int]) ""
"[]"
```

see: showList
