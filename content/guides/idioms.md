---
title: Idioms and Conventions
summary: Naming, imports, newtypes and smart constructors, total functions, folds, records and warnings as Haskell code uses them.
group: Practice
order: 4
imports: import Data.Foldable (foldl', for_, traverse_); import qualified Data.Map.Strict as Map
links: data-foldable, control-monad, data-maybe, data-either
---

Haskell programmers follow a set of conventions that the compiler does not
enforce but that most libraries and code bases share. Knowing them makes
library APIs easier to read, because a name often tells you how a function
behaves before you look at its type.

## Naming

Values and functions use `lowerCamelCase`, and types, constructors, classes
and modules use `UpperCamelCase`. The compiler requires the case of the first
letter, so `user` can only be a variable and `User` can only be a type or
constructor. Short names such as `x`, `xs`, `f`, `k`, `v` and `acc` are normal
for local variables in small functions, where the type says more than a long
name would. A list of `x` is conventionally `xs`, and a list of lists `xss`.

Several suffixes and prefixes carry meaning:

| form | meaning | examples |
|---|---|---|
| trailing `'` (prime) | a strict variant, or a modified version of a variable | `foldl'`, `modifyIORef'`, `x'` for an updated `x` |
| `M` suffix | the monadic version of a function | `mapM`, `filterM`, `foldM`, `zipWithM`, `replicateM` |
| `_` suffix | discards the result and returns `()` | `mapM_`, `forM_`, `traverse_`, `sequence_` |
| `_` prefix on a variable | intentionally unused, which silences the warning | `\_ -> 0`, `_ctx` |
| `_` alone in an expression | a typed hole, which makes the compiler report the type it expects there | `map _ [1, 2]` |
| `un` or `run` prefix | the field that unwraps a newtype | `getSum`, `runExceptT`, `unUserId` |
| `go` | the local worker of a recursive function | `where go acc (y:ys) = ...` |
| `mk` prefix | a smart constructor | `mkEmail` |
| `with` prefix | acquires a resource for the duration of a callback | `withFile`, `withMVar` |
| `is` / `has` prefix | a predicate | `isJust`, `isPrefixOf` |

```haskell
>>> :t foldl'
foldl' :: Foldable t => (b -> a -> b) -> b -> t a -> b
>>> mapM_ print [1, 2]
1
2
>>> for_ (Map.fromList [(1, "a"), (2, "b")]) putStrLn
a
b
```

## Imports

Small modules from `base` are imported unqualified, often with an explicit
import list. Container and text modules define names that clash with the
Prelude (`filter`, `lookup`, `map`, `length`), so they are imported qualified
under a conventional alias. Because almost every project uses the same
aliases, code is easier to read when you use them too:

| module | alias |
|---|---|
| `Data.Map.Strict` | `Map` or `M` |
| `Data.Set` | `Set` or `S` |
| `Data.IntMap.Strict` | `IntMap` or `IM` |
| `Data.Sequence` | `Seq` |
| `Data.Text` | `T` |
| `Data.Text.IO` | `TIO` or `T` |
| `Data.Text.Encoding` | `TE` |
| `Data.ByteString` | `BS` or `B` |
| `Data.ByteString.Char8` | `BC` or `B8` |
| `Data.ByteString.Lazy` | `BL` or `LBS` |
| `Data.List.NonEmpty` | `NE` |

A type is often imported unqualified on a separate line, so that signatures
can say `Map String Int` and functions are still qualified:

```haskell no-test
import Data.Map.Strict (Map)
import qualified Data.Map.Strict as Map
import Data.Text (Text)
import qualified Data.Text as T
```

With `ImportQualifiedPost`, which GHC2021 enables, you can also write
`import Data.Map.Strict qualified as Map`. See [[modules:]] for every import
form.

## Newtypes for safety

A `newtype` wraps an existing type in a new one with no run-time cost. Use it
to keep values with the same representation apart, so that a user id cannot
be passed where an order id is expected, or so that a sanitised string has a
different type from raw input:

```haskell
newtype UserId = UserId Int deriving (Eq, Ord, Show)
newtype OrderId = OrderId Int deriving (Eq, Ord, Show)

cancel :: OrderId -> String
cancel (OrderId n) = "cancelled order " ++ show n

>>> cancel (OrderId 7)
"cancelled order 7"
>>> cancel (UserId 7)
error: Couldn't match expected type 'OrderId' with actual type 'UserId'
```

`GeneralizedNewtypeDeriving` (enabled by GHC2021) lets a newtype reuse the
instances of the wrapped type, for example `deriving newtype (Num)`, and
`coerce` from [[data-proxy-void:]] converts between a newtype and its
representation without traversing a container.

## Smart constructors

A *smart constructor* is a function that validates its input before building
a value. The module exports the type and the function but not the
constructor, so every value of the type outside the module has passed the
check:

```haskell no-test
module Email (Email, mkEmail, emailText) where

newtype Email = Email Text

mkEmail :: Text -> Maybe Email
mkEmail t
  | "@" `T.isInfixOf` t = Just (Email (T.toLower t))
  | otherwise = Nothing

emailText :: Email -> Text
emailText (Email t) = t
```

Code that receives an `Email` does not have to validate it again. This
approach is often summarised as "parse, don't validate": the check happens
once, where the data enters the program, and its result is recorded in the
type. The same idea leads to types such as `NonEmpty a` instead of a list
that is checked for emptiness in several places.

## Total functions

A total function returns a result for every input. Prefer total functions,
and keep partial ones such as `head`, `fromJust`, `read` and `Map.!` out of
code that handles data from outside. Each partial function has a total
counterpart, listed in [[errors#error-undefined-and-partial-functions]].

When a function cannot produce a result for some inputs, put that in its type
by returning `Maybe` or `Either`, or narrow its input type so that the bad
inputs cannot be constructed:

```haskell
import Data.List.NonEmpty (NonEmpty (..))
import qualified Data.List.NonEmpty as NE

>>> NE.head (3 :| [4, 5])
3
>>> NE.nonEmpty ([] :: [Int])
Nothing
```

## Chains of Maybe and Either

Nested `case` expressions on `Maybe` or `Either` values are usually rewritten
with the `Monad` instance, so that each step is one line in a `do` block and
the first failure ends the computation. Functions that only transform the
value inside use `fmap` or `<$>`, and independent steps can be combined with
`<*>`:

```haskell
import Text.Read (readMaybe)

data Point = Point Int Int deriving Show

parsePoint :: String -> String -> Maybe Point
parsePoint sx sy = Point <$> readMaybe sx <*> readMaybe sy

>>> parsePoint "3" "4"
Just (Point 3 4)
>>> parsePoint "3" "four"
Nothing
>>> fmap (+ 1) (Map.lookup "a" (Map.fromList [("a", 1)]))
Just 2
```

[[maybe]], [[either]] and [[fromMaybe]] cover the common case of handling
the failure at the end of the chain.

## Folds and traversals

Explicit recursion over a list is uncommon in application code. Most loops
are one of a small number of library functions, and using them says which
kind of loop it is:

| loop | function |
|---|---|
| transform each element | `map`, `fmap` |
| keep some elements | `filter`, `mapMaybe` |
| combine into one value | `foldr` (lazy, for building structures), `foldl'` (strict accumulator) |
| sum, product, count, any, all | `sum`, `product`, `length`, `any`, `all` |
| run an action per element, results unused | `mapM_`, `for_`, `traverse_` |
| run an action per element, collect results | `mapM`, `for`, `traverse` |
| loop with a state | `foldM`, or `foldl'` over the data |

```haskell
>>> foldl' (\acc x -> acc + x * x) 0 [1 .. 4]
30
>>> sum (map (* 2) (filter even [1 .. 10]))
60
>>> traverse_ print (Just "inside")
"inside"
```

`foldl` without the prime builds a chain of unevaluated additions before
computing any of them, so on a long list it uses a lot of memory. Use
`foldl'` when you fold into a number or another strict value, as described in
[[laziness:]]. `for_` and `forM_` are `traverse_` and `mapM_` with the
arguments flipped, which reads better when the loop body is a long lambda or
a `do` block. They work on any `Foldable`, including `Maybe`, `Map` and
`Set`.

When you do write recursion, the usual shape is a local `go` function with an
accumulator, defined in a `where` clause.

## Point-free style

Point-free style defines a function by composing other functions, without
naming its argument. It reads well for short pipelines:

```haskell
import Data.Char (isSpace)
import Data.List (dropWhileEnd)

trim :: String -> String
trim = dropWhileEnd isSpace . dropWhile isSpace

>>> trim "  hi  "
"hi"
```

It stops helping once a function needs `flip`, `(.) . (.)`, or sections of
composition to remove an argument. A definition such as
`f = (. g) . h . flip k` is harder to read than the same function with named
arguments, so name them. A common rule is to stay point-free only while the
definition is a single chain of `.`.

## where versus let

Both introduce local bindings. `where` attaches to a whole equation, which
includes all its guards, and lets the main expression come first and the
helpers after it, which is the more common style for function definitions.
`let ... in` is an expression, so it can appear anywhere, and inside a `do`
block `let` binds a pure value between actions:

```haskell
classify :: Int -> String
classify n
  | n < low = "low"
  | n > high = "high"
  | otherwise = "ok"
  where
    low = 10
    high = 20

>>> map classify [5, 15, 25]
["low","ok","high"]
>>> let area r = pi * r * r in area 1
3.141592653589793
```

See [[expressions:]] and [[bindings:]] for the exact rules.

## Records

Records give names to the fields of a constructor. Each field also defines a
selector function at the top level of the module, so two record types in the
same module cannot share a field name unless you enable
`DuplicateRecordFields`. Many code bases prefix fields with the type name to
avoid clashes:

```haskell
data User = User { userName :: String, userAge :: Int }
  deriving Show

>>> let u = User { userName = "ada", userAge = 36 }
>>> userName u
"ada"
>>> u { userAge = 37 }
User {userName = "ada", userAge = 37}
```

`OverloadedRecordDot` allows `u.userAge`, and `RecordWildCards` and
`NamedFieldPuns` shorten construction and pattern matching. They are
described on [[ext-records-deriving:]]. Avoid record fields on types with
several constructors, because the selector is partial for the constructors
that lack the field.

## String types

`String` is a linked list of characters, which is convenient for short
strings and slow and memory-hungry for large ones. Store and process text in
`Text` and binary data in `ByteString`. [[strings:]] explains the trade-offs
and the conversions.

## Warnings

Compile with `-Wall`. Most of what it reports is a real problem in Haskell
code, such as an incomplete pattern match, an unused binding (often a typo),
a shadowed name or a missing type signature on a top-level definition. Many
projects add a few warnings that `-Wall` leaves out:

```cabal
ghc-options:
  -Wall
  -Wcompat
  -Wpartial-fields
  -Wmissing-export-lists
  -Wredundant-constraints
  -Wmissing-deriving-strategies
```

Write type signatures for every top-level definition. They serve as
documentation, give better error messages, and stop the compiler from
inferring a more general or more specific type than you intended. In
continuous integration, `-Werror` turns the warnings into errors so that
they are fixed before code is merged.
