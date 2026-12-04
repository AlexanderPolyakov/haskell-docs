---
title: Text.Read
summary: The Read class for parsing Haskell syntax, safe parsing with readMaybe, and the ReadPrec parser combinators.
group: Text
order: 2
module: Text.Read
imports: import Text.Read
links: text-show, data-char
---

The [[Read]] class parses values written in Haskell source syntax. It is the
inverse of [[text-show:Show]], so for the types in `base`,
`read (show x) == x`. Derived instances accept the same syntax that derived
`Show` instances produce, with any amount of white space and redundant
parentheses.

```haskell
>>> read "42" :: Int
42
>>> read " [(1, \"one\"), (2, \"two\")] " :: [(Int, String)]
[(1,"one"),(2,"two")]
>>> readMaybe "4.5" :: Maybe Int
Nothing
```

`read`, `reads`, `lex`, `readParen`, the `Read` class and `ReadS` are in the
Prelude. [[readMaybe]] and [[readEither]] are not, and they are the functions
you usually want, so `Text.Read` is imported unqualified for them:

```haskell no-test
import Text.Read (readMaybe)
```

The result type decides what is parsed, so it must be known from the context
or given with an annotation. [[read]] throws on bad input, which makes it
unsuitable for anything a user typed.

`Read` is meant for small, trusted inputs such as configuration values, test
data and command-line arguments. It is slow, it only understands Haskell
syntax (`read "1e3" :: Int` fails, and so does `read "true" :: Bool`), and its
errors carry no position. For real formats, use a parser library or the
`Data.Text.Read` functions on [[data-text-io:]].

## Two parser types

The class has two layers. The Haskell 2010 interface is [[ReadS]], a function
from the input to a list of possible parses with the remaining input, and
[[readsPrec]] works with it. GHC adds [[ReadPrec]], a parser monad with
precedence built in, and [[readPrec]] works with it. Derived instances use
`ReadPrec`, which is more efficient, and new hand-written instances should do
the same. The combinators in the last section of this page, such as [[lexP]],
[[parens]] and [[prec]], build `ReadPrec` parsers. The full parser library
underneath is `Text.ParserCombinators.ReadP`, which [[lift]] connects to.

## Parsing strings

@fn readMaybe
readMaybe :: Read a => String -> Maybe a

Parses a whole string, returning `Nothing` if it is not exactly one valid value.

Leading and trailing white space is allowed. Anything else left over makes
the parse fail, and so does a string with more than one possible parse.

```haskell
>>> readMaybe "42" :: Maybe Int
Just 42
>>> readMaybe " 42 " :: Maybe Int
Just 42
>>> readMaybe "42abc" :: Maybe Int
Nothing
>>> readMaybe "Just (-3)" :: Maybe (Maybe Int)
Just (Just (-3))
>>> readMaybe "hi" :: Maybe String
Nothing
```

The last example fails because a `String` must be written with quotes, as
`show` writes it.

see: readEither, read

@fn readEither
readEither :: Read a => String -> Either String a

Parses a whole string, returning `Left` with an error message if it is not exactly one valid value.

The two possible messages are `"Prelude.read: no parse"` and
`"Prelude.read: ambiguous parse"`. They say nothing about where the input went
wrong.

```haskell
>>> readEither "12" :: Either String Int
Right 12
>>> readEither "twelve" :: Either String Int
Left "Prelude.read: no parse"
```

see: readMaybe

@fn read
read :: Read a => String -> a

Parses a whole string, and throws an exception if it is not exactly one valid value.

`read` is partial. Use it only on strings that are known to be valid, and
use [[readMaybe]] on input from outside the program.

```haskell
>>> read "42" :: Int
42
>>> read "(1, 'a')" :: (Int, Char)
(1,'a')
>>> read "4x" :: Int
*** Exception: Prelude.read: no parse
>>> read "" :: Int
*** Exception: Prelude.read: no parse
```

The numeric instances accept the Haskell literal forms for their type and
nothing else. `Int` accepts hexadecimal and octal with `0x` and `0o`
prefixes, but not a leading `+`, a decimal point or an exponent. `Double`
accepts `NaN` and `Infinity` but not `.5` or `5.`.

```haskell
>>> read "0x1F" :: Int
31
>>> read "+3" :: Int
*** Exception: Prelude.read: no parse
>>> read "3" :: Double
3.0
>>> read ".5" :: Double
*** Exception: Prelude.read: no parse
```

see: readMaybe, text-show:show

@fn reads
reads :: Read a => ReadS a

Parses a value from the front of a string, returning every possible parse with the remaining input.

`reads` is `readsPrec 0`. Unlike [[read]], it does not require the whole
input to be consumed, so it can parse a value and leave the rest for the next
step. An empty list means no parse.

```haskell
>>> reads "12 rest" :: [(Int, String)]
[(12," rest")]
>>> reads "nope" :: [(Int, String)]
[]
>>> reads "(1,'a')x" :: [((Int, Char), String)]
[((1,'a'),"x")]
```

see: readsPrec, ReadS

## The class

@class Read
class Read a

Types whose values can be parsed from Haskell source syntax.

The methods are [[readsPrec]], [[readList]], [[readPrec]] and
[[readListPrec]]. The minimal complete definition is `readsPrec` or
`readPrec`. An instance that defines `readPrec` should also define
`readListPrec = readListPrecDefault`, which makes lists of the type parse
with the efficient `ReadPrec` code.

A derived instance accepts the output of a derived `Show` instance:

- Constructors with arguments in prefix or infix form, with precedence
  handled as in Haskell source.
- Records only in record syntax, with every field present and in declaration
  order.
- Any amount of white space between tokens, and any number of redundant
  parentheses.

```haskell
data R = R { a :: Int, b :: Bool } deriving (Show, Read)

>>> read " R { a = 1 , b = True } " :: R
R {a = 1, b = True}
>>> readMaybe "R 1 True" :: Maybe R
Nothing
>>> readMaybe "R {b = True, a = 1}" :: Maybe R
Nothing
```

The following hand-written instance accepts lower-case colour names. It uses
[[lexP]] to read one Haskell token and [[parens]] to accept optional
parentheses, as derived instances do.

```haskell
data Color = Red | Green deriving Show

instance Read Color where
  readPrec = parens $ do
    Ident s <- lexP
    case s of
      "red"   -> pure Red
      "green" -> pure Green
      _       -> pfail
  readListPrec = readListPrecDefault

>>> read "red" :: Color
Red
>>> read "[red, (green)]" :: [Color]
[Red,Green]
>>> readMaybe "blue" :: Maybe Color
Nothing
```

`base` has instances for the standard types, lists, tuples of up to 15
elements, and the types of most other modules. Functions have no instance.

see: text-show:Show, readMaybe

@method readsPrec
readsPrec :: Read a => Int -> ReadS a

Parses a value from the front of a string in a context with the given operator precedence.

The precedence plays the same role as in [[text-show:showsPrec]], with
values from 0 to 11. A constructor application needs parentheses in a context
of precedence 11, so it fails to parse there without them. The default
definition is `readsPrec = readPrec_to_S readPrec`.

```haskell
>>> readsPrec 10 "Just 3" :: [(Maybe Int, String)]
[(Just 3,"")]
>>> readsPrec 11 "Just 3" :: [(Maybe Int, String)]
[]
>>> readsPrec 11 "(Just 3)" :: [(Maybe Int, String)]
[(Just 3,"")]
```

see: readPrec, reads

@method readList
readList :: Read a => ReadS [a]

Parses a list of values, which lets a type change how lists of it are written.

The default parses `[x,y,z]` with [[readsPrec]] for the elements. The `Char`
instance overrides it so that a `String` is read from a quoted literal. You
rarely define it, and an instance that defines [[readPrec]] should define
[[readListPrec]] instead.

```haskell
>>> readList "[1, 2] x" :: [([Int], String)]
[([1,2]," x")]
>>> readList "\"ab\"" :: [(String, String)]
[("ab","")]
```

see: readListPrec

@method readPrec
readPrec :: Read a => ReadPrec a

Parses a value with the GHC `ReadPrec` parser, which tracks the precedence of the context.

This is the method to define in new instances. The default definition
converts [[readsPrec]] with [[readS_to_Prec]].

```haskell
>>> readPrec_to_S (readPrec :: ReadPrec Int) 0 "12 rest"
[(12," rest")]
>>> readPrec_to_S (readPrec :: ReadPrec (Maybe Int)) 11 "Just 1"
[]
```

see: readsPrec, lexP, parens

@method readListPrec
readListPrec :: Read a => ReadPrec [a]

Parses a list of values with the `ReadPrec` parser.

The default converts [[readList]], which is slow. Instances that define
[[readPrec]] should set `readListPrec = readListPrecDefault`.

```haskell
>>> readPrec_to_S (readListPrec :: ReadPrec [Int]) 0 "[1,2]"
[([1,2],"")]
```

see: readListPrecDefault

@fn readListPrecDefault
readListPrecDefault :: Read a => ReadPrec [a]

Implements [[readListPrec]] in terms of [[readPrec]], parsing the standard `[x,y,z]` list syntax.

Use it as the definition of `readListPrec` in every instance that defines
`readPrec`.

```haskell
>>> readPrec_to_S (readListPrecDefault :: ReadPrec [Bool]) 0 "[True,False]"
[([True,False],"")]
```

see: readListDefault

@fn readListDefault
readListDefault :: Read a => ReadS [a]

Implements [[readList]] in terms of [[readListPrec]].

An instance that defines `readListPrec` can set `readList = readListDefault`
so that both list methods use the same parser.

```haskell
>>> readListDefault "[1,2]" :: [([Int], String)]
[([1,2],"")]
```

see: readListPrecDefault

## ReadS

@type ReadS
type ReadS a = String -> [(a, String)]

Represents a parser as a function from the input to a list of results, each paired with the input that remains.

An empty list means failure, and more than one element means the input is
ambiguous. This is the Haskell 2010 parser type. It backtracks freely and is
simple to write by hand, but it is slow on large inputs.

```haskell
>>> (reads :: ReadS Int) "5 6"
[(5," 6")]
```

see: ReadPrec, reads

@fn lex
lex :: ReadS String

Reads one Haskell token from the front of a string, after skipping white space.

The token can be an identifier, a number, a character or string literal with
its quotes, an operator or a punctuation character. Comments are not
skipped. At the end of the input `lex` returns the empty string, and on
input it cannot tokenise it returns `[]`.

```haskell
>>> lex "  foo bar"
[("foo"," bar")]
>>> lex "<= x"
[("<="," x")]
>>> lex "\"str\" rest"
[("\"str\""," rest")]
>>> lex "123.5e3x"
[("123.5e3","x")]
>>> lex ""
[("","")]
```

see: lexP

@fn readParen
readParen :: Bool -> ReadS a -> ReadS a

Wraps a `ReadS` parser so that it accepts parentheses, and requires them if the flag is `True`.

With `False`, the parser accepts the input with or without any number of
surrounding parentheses. With `True`, it requires at least one pair. A
hand-written `readsPrec` passes `d > 10` or a similar precedence test.

```haskell
>>> readParen True reads "(5)" :: [(Int, String)]
[(5,"")]
>>> readParen True reads "5" :: [(Int, String)]
[]
>>> readParen False reads "5" :: [(Int, String)]
[(5,"")]
```

see: parens, text-show:showParen

## ReadPrec

The parser functions below come from `Text.ParserCombinators.ReadPrec` and
`GHC.Read`, and `Text.Read` re-exports them. A `ReadPrec` parser runs with a
current precedence, starting from [[minPrec]], and can return several results
like `ReadS`. `ReadPrec` is a `Functor`, `Applicative`, `Monad`,
`MonadFail` and `Alternative`, so you can write parsers with
`do` notation, and a failed pattern match in `do` fails the parse.

@type ReadPrec
newtype ReadPrec a

A parser that knows the operator precedence of the context it runs in.

The constructor is not exported. Build parsers with the combinators below and
with `do` notation, and run them with [[readPrec_to_S]].

```haskell
>>> readPrec_to_S (do { x <- get; y <- get; pure [y, x] }) 0 "abc"
[("ba","c")]
```

see: readPrec, Prec

@type Prec
type Prec = Int

Represents an operator precedence, from 0 to 11.

Precedences 0 to 9 are those of infix operators, 10 is constructor and
function application, and 11 is the argument of an application.

```haskell
>>> minPrec
0
```

see: minPrec, prec

@value minPrec
minPrec :: Prec

The lowest precedence, 0, which is the precedence of a complete top-level expression.

```haskell
>>> readPrec_to_S (readPrec :: ReadPrec Int) minPrec "7"
[(7,"")]
```

see: Prec

@fn prec
prec :: Prec -> ReadPrec a -> ReadPrec a

Runs a parser at the given precedence, failing if the current precedence is higher.

`prec n p` checks that the context allows an expression of precedence *n*
and then runs *p* with *n* as the current precedence. A parser for a
constructor application uses `prec 10`, and one for an `infixl 6` operator
uses `prec 6`.

```haskell
>>> readPrec_to_S (prec 10 get) 10 "x"
[('x',"")]
>>> readPrec_to_S (prec 10 get) 11 "x"
[]
```

see: step, reset

@fn step
step :: ReadPrec a -> ReadPrec a

Runs a parser at one more than the current precedence.

Use it for the operands of a constructor or operator, so that nested
applications need parentheses.

```haskell
>>> readPrec_to_S (step (prec 10 get)) 9 "x"
[('x',"")]
>>> readPrec_to_S (step (prec 10 get)) 10 "x"
[]
```

see: prec, reset

@fn reset
reset :: ReadPrec a -> ReadPrec a

Runs a parser at precedence 0.

Use it inside brackets and braces, where any expression is allowed again,
such as the elements of a list or the fields of a record.

```haskell
>>> readPrec_to_S (reset (prec 0 get)) 11 "x"
[('x',"")]
```

see: prec, step

@fn parens
parens :: ReadPrec a -> ReadPrec a

Accepts a value with or without any number of surrounding parentheses.

Inside each pair of parentheses the precedence is reset to 0, which is what
lets `(Just 3)` parse in a context that needs an atom. Derived instances wrap
every constructor parser in `parens`.

```haskell
>>> readPrec_to_S (parens (do { Ident s <- lexP; pure s })) 0 "((foo))"
[("foo","")]
>>> readPrec_to_S (parens (prec 10 (readPrec :: ReadPrec (Maybe Int)))) 11 "(Just 1)"
[(Just 1,"")]
```

The `Read` instances in `base` already accept parentheses, so wrapping
`readPrec` for one of their types in another `parens` gives several parses of
the same input. Use `parens` once, at the level of your own constructors.

see: readParen, prec

@fn lexP
lexP :: ReadPrec Lexeme

Reads one Haskell token, skipping white space before it.

The result is a [[Lexeme]]. Matching on its constructor in `do` notation is
the usual way to expect a particular kind of token, because a failed match
fails the parse.

```haskell
>>> readPrec_to_S lexP 0 "foo + 1"
[(Ident "foo"," + 1")]
>>> readPrec_to_S lexP 0 "'a' x"
[(Char 'a'," x")]
>>> readPrec_to_S lexP 0 "->"
[(Punc "->","")]
>>> readPrec_to_S (do { Ident s <- lexP; pure s }) 0 "123"
[]
```

see: Lexeme, lex

@type Lexeme
data Lexeme = Char Char | String String | Punc String | Ident String | Symbol String | Number Number | EOF
alias: Char, String, Punc, Ident, Symbol, Number, EOF

Represents a Haskell token, as returned by [[lexP]].

| constructor | token |
|---|---|
| `Char c` | a character literal, already unescaped |
| `String s` | a string literal, already unescaped |
| `Punc s` | punctuation and reserved operators: `,` `;` `(` `)` `[` `]` `{` `}` `` ` `` `=` `->` `<-` `::` `..` and similar |
| `Ident s` | an identifier, including constructor names |
| `Symbol s` | any other operator, such as `+` or `<=` |
| `Number n` | a numeric literal |
| `EOF` | the end of the input |

The `Number` value is abstract. The functions that convert it, such as
`numberToInteger` and `numberToRational`, are in `Text.Read.Lex`. A
qualified name such as `Map.empty` is read as the identifier `Map`, a
`Symbol` `.` and the identifier `empty`, because the lexer does not
recognise qualified names.

```haskell
>>> readPrec_to_S lexP 0 "\"s\\n\""
[(String "s\n","")]
>>> readPrec_to_S lexP 0 "+++"
[(Symbol "+++","")]
>>> readPrec_to_S lexP 0 ""
[(EOF,"")]
>>> Ident "x" == Ident "x"
True
```

see: lexP

@fn get
get :: ReadPrec Char

Consumes and returns the next character of the input, failing at the end.

```haskell
>>> readPrec_to_S get 0 "abc"
[('a',"bc")]
>>> readPrec_to_S get 0 ""
[]
```

see: look, lexP

@fn look
look :: ReadPrec String

Returns the remaining input without consuming it.

```haskell
>>> readPrec_to_S look 0 "abc"
[("abc","abc")]
>>> readPrec_to_S (look >>= \s -> if take 1 s == "x" then get else pfail) 0 "xy"
[('x',"y")]
```

see: get

@fn +++
(+++) :: ReadPrec a -> ReadPrec a -> ReadPrec a

Runs both parsers on the same input and returns the results of both.

The choice is symmetric and keeps every successful parse. The operator is
`infixl 9`. `ReadPrec` also has an `Alternative` instance whose `<|>` is the
same as `+++`.

```haskell
>>> readPrec_to_S (get +++ fmap succ get) 0 "a"
[('a',""),('b',"")]
>>> readPrec_to_S (pfail +++ get) 0 "a"
[('a',"")]
```

see: <++, choice

@fn <++
(<++) :: ReadPrec a -> ReadPrec a -> ReadPrec a

Runs the left parser, and runs the right one only if the left one produces no result.

This is a left-biased choice, useful for preferring a longer or more specific
form. The operator is `infixl 9`.

```haskell
>>> readPrec_to_S (get <++ fmap succ get) 0 "a"
[('a',"")]
>>> readPrec_to_S (pfail <++ fmap succ get) 0 "a"
[('b',"")]
```

see: +++

@fn pfail
pfail :: ReadPrec a

A parser that always fails, consuming no input.

```haskell
>>> readPrec_to_S pfail 0 "abc" :: [((), String)]
[]
```

see: choice

@fn choice
choice :: [ReadPrec a] -> ReadPrec a

Combines a list of parsers with [[+++]], keeping the results of every one that succeeds.

`choice []` is [[pfail]].

```haskell
>>> readPrec_to_S (choice [get, pure 'z']) 0 "a"
[('z',"a"),('a',"")]
>>> readPrec_to_S (choice []) 0 "a" :: [((), String)]
[]
```

see: +++

@fn lift
lift :: ReadP a -> ReadPrec a

Turns a `ReadP` parser into a `ReadPrec` parser that ignores the precedence.

`ReadP` from `Text.ParserCombinators.ReadP` has the full set of combinators,
such as `munch`, `sepBy` and `string`, so `lift` is the way to use them inside
[[readPrec]].

```haskell
import qualified Text.ParserCombinators.ReadP as P

>>> readPrec_to_S (lift (P.munch1 (`elem` "01"))) 0 "0110x"
[("0110","x")]
```

see: readP_to_Prec, readPrec_to_P

@fn readPrec_to_S
readPrec_to_S :: ReadPrec a -> Int -> ReadS a

Runs a `ReadPrec` parser at the given precedence, as a `ReadS` function.

This is the usual way to run a `ReadPrec` parser directly, and the examples
on this page use it.

```haskell
>>> readPrec_to_S (readPrec :: ReadPrec Int) 0 "5 rest"
[(5," rest")]
```

see: readS_to_Prec

@fn readS_to_Prec
readS_to_Prec :: (Int -> ReadS a) -> ReadPrec a

Turns a precedence-indexed `ReadS` parser, such as a `readsPrec` definition, into a `ReadPrec` parser.

```haskell
>>> readPrec_to_S (readS_to_Prec (\_ -> reads) :: ReadPrec Int) 0 "5 rest"
[(5," rest")]
```

see: readPrec_to_S

@fn readPrec_to_P
readPrec_to_P :: ReadPrec a -> Int -> ReadP a

Runs a `ReadPrec` parser at the given precedence, as a `ReadP` parser.

Use it to call a `Read` instance from inside a `ReadP` parser.

```haskell
import qualified Text.ParserCombinators.ReadP as P

>>> P.readP_to_S (readPrec_to_P (readPrec :: ReadPrec Int) 0) "12 x"
[(12," x")]
```

see: readP_to_Prec, lift

@fn readP_to_Prec
readP_to_Prec :: (Int -> ReadP a) -> ReadPrec a

Turns a precedence-indexed `ReadP` parser into a `ReadPrec` parser.

Unlike [[lift]], the `ReadP` parser receives the current precedence.

```haskell
import qualified Text.ParserCombinators.ReadP as P

>>> readPrec_to_S (readP_to_Prec (\_ -> P.string "hi")) 0 "hi!"
[("hi","!")]
```

see: readPrec_to_P, lift
