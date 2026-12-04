---
title: Haskell in One Page
summary: A condensed tour of the language, from expressions and types to classes, monads, IO and laziness.
group: Getting started
order: 2
---

This page is a condensed tour of Haskell for programmers who know other
languages. Each section shows the common forms of one feature and links to
the reference page that describes it in full. You can type every `>>>`
line into GHCi, which [[tooling:]] explains how to start.

## Hello, world

A program is a module named `Main` that defines `main`, an action of type
`IO ()`.

```haskell no-test
module Main where

main :: IO ()
main = putStrLn "Hello, world"
```

Save it as `hello.hs` and run it with `runghc hello.hs`, or compile it with
`ghc hello.hs` and run the `./hello` executable. If a file has no `module`
header, GHC treats it as `module Main where`. See [[modules:]] and
[[tooling:]].

## Comments

Two dashes start a comment that continues to the end of the line, and
`{-` and `-}` enclose a block comment, which may be nested. A comment that
starts with `-- |` or `-- ^` is documentation that Haddock attaches to the
next or previous declaration.

```haskell no-test
-- A line comment.
{- A block comment {- nested -} still inside. -}

-- | Haddock documentation for 'area'.
area :: Double -> Double
area r = pi * r * r
```

See [[lexical:]].

## Values and types

Every expression has a type that the compiler checks before the program
runs. The compiler infers most types, and `:t` in GHCi shows them. You can
also write a type annotation with `::`.

```haskell
>>> :t 'x'
'x' :: Char
>>> :t "hello"
"hello" :: String
>>> :t True
True :: Bool
>>> 42 :: Double
42.0
>>> 2 ^ 64
18446744073709551616
>>> maxBound :: Int
9223372036854775807
```

`Int` is a machine integer of 64 bits on current platforms and wraps on
overflow. `Integer` has unbounded precision, and an integer literal whose
type is not otherwise fixed defaults to `Integer`, which is why `2 ^ 64`
above did not overflow. `Double` is a 64-bit IEEE float. A `String` is a
list of `Char`, so most programs that process a lot of text use `Text` from
[[data-text:]] instead. See [[numeric:]], [[data-char:]] and [[strings:]].

Haskell has no implicit numeric conversions. You convert between numeric
types with [[fromIntegral]], [[realToFrac]], [[round]] and similar
functions.

```haskell
>>> let n = 3 :: Int
>>> fromIntegral n / 2 :: Double
1.5
>>> round 2.5
2
>>> 7 `div` 2
3
>>> 7 / 2
3.5
```

`round` rounds halves to the even neighbour, and `/` is defined only for
fractional types, so integer division uses [[div]] or [[quot]].

## Functions

A function is defined by one or more equations. Application is written by
juxtaposition, without parentheses or commas, and binds tighter than any
operator.

```haskell
add :: Int -> Int -> Int
add x y = x + y

>>> add 2 3
5
>>> add 2 3 * 10
50
```

The type `Int -> Int -> Int` means `Int -> (Int -> Int)`. Every function
takes one argument, and a function of two arguments is a function that
returns another function. Applying it to fewer arguments than it expects
gives a new function, which is called *partial application*.

```haskell
add :: Int -> Int -> Int
add x y = x + y

>>> let inc = add 1
>>> inc 41
42
>>> map (add 10) [1, 2, 3]
[11,12,13]
```

Operators are functions whose names are made of symbols. Backticks turn a
named function into an infix operator and parentheses turn an operator into
a prefix function. A *section* is an operator with one argument supplied.
A lambda is written with a backslash.

```haskell
>>> 10 `div` 3
3
>>> (+) 1 2
3
>>> map (* 2) [1, 2, 3]
[2,4,6]
>>> map (2 ^) [1, 2, 3]
[2,4,8]
>>> map (\x -> x * x + 1) [1, 2, 3]
[2,5,10]
```

The operators `$` and `.` appear in almost every Haskell file. `f $ x` is
`f x` with the lowest precedence, so it saves parentheses around a long
argument. `f . g` is function composition.

```haskell
>>> length $ filter even [1 .. 10]
5
>>> (length . filter even) [1 .. 10]
5
```

See [[bindings:]], [[expressions:]] and [[data-function:]].

## Local definitions

`let ... in` is an expression that introduces local bindings. `where`
attaches bindings to a whole equation, including its guards. Bindings in
both forms may refer to each other and may define functions.

```haskell
cylinder :: Double -> Double -> Double
cylinder r h =
  let side = 2 * pi * r * h
      top = pi * r ^ 2
  in side + 2 * top

bmi :: Double -> Double -> String
bmi weight height
  | v < 18.5 = "under"
  | v < 25 = "normal"
  | otherwise = "over"
  where
    v = weight / height ^ 2

>>> cylinder 1 1
12.566370614359172
>>> bmi 70 1.8
"normal"
```

Indentation is significant. The bindings of a `let`, `where`, `case` or
`do` block must start in the same column, and a line indented further
continues the previous one. See [[bindings:]] and [[lexical:]].

## Conditionals and pattern matching

`if` is an expression and always has an `else` branch. Guards (`|`) choose
between equations by Boolean conditions, and `case` chooses by the shape of
a value.

```haskell
classify :: Int -> String
classify n
  | n < 0 = "negative"
  | n == 0 = "zero"
  | otherwise = "positive"

describe :: [a] -> String
describe xs = case xs of
  [] -> "empty"
  [_] -> "one element"
  _ -> "several elements"

>>> classify (-5)
"negative"
>>> describe "ab"
"several elements"
>>> if 1 > 2 then "yes" else "no"
"no"
```

Patterns can appear in function equations, in `case`, in `let` and in
lambdas. A pattern can match a literal, a constructor with patterns for its
fields, a tuple, a list, a variable or the wildcard `_`. The equations are
tried from top to bottom.

```haskell
fib :: Int -> Integer
fib 0 = 0
fib 1 = 1
fib n = fib (n - 1) + fib (n - 2)

firstTwo :: [a] -> Maybe (a, a)
firstTwo (x : y : _) = Just (x, y)
firstTwo _ = Nothing

>>> fib 20
6765
>>> firstTwo [1, 2, 3]
Just (1,2)
>>> firstTwo [1]
Nothing
```

If no equation matches, the program throws an exception at run time. With
`-Wall`, GHC warns about non-exhaustive patterns at compile time. See
[[patterns:]] and [[expressions:]].

## Lists and tuples

A list holds any number of elements of one type. It is a singly linked list
built from `[]` and the cons operator `:`, so prepending is *O(1)* and
indexing is *O(n)*. A tuple holds a fixed number of values that can have
different types.

```haskell
>>> 1 : [2, 3]
[1,2,3]
>>> [1, 2] ++ [3]
[1,2,3]
>>> [1 .. 5]
[1,2,3,4,5]
>>> [1, 3 .. 9]
[1,3,5,7,9]
>>> take 3 [10 ..]
[10,11,12]
>>> [(x, y) | x <- [1 .. 3], y <- "ab", odd x]
[(1,'a'),(1,'b'),(3,'a'),(3,'b')]
>>> fst (1, "one")
1
>>> zip [1, 2, 3] "abc"
[(1,'a'),(2,'b'),(3,'c')]
```

`[10 ..]` is an infinite list, which is safe as long as only a finite part
of it is evaluated. See [[data-list:]], [[data-tuple:]] and
[[expressions:]].

## Recursion and higher-order functions

Haskell has no loop statements. Iteration is written with recursion or,
more often, with library functions that take other functions as arguments.

```haskell
>>> map show [1, 2, 3]
["1","2","3"]
>>> filter (> 2) [1, 2, 3, 4]
[3,4]
>>> foldr (\x acc -> x + acc) 0 [1, 2, 3]
6
>>> sum [1 .. 100]
5050
>>> takeWhile (< 10) (iterate (* 2) 1)
[1,2,4,8]
>>> words "the quick brown fox"
["the","quick","brown","fox"]
```

`sum`, `length`, `elem`, `foldr` and many others work on any `Foldable`
container, so they accept a `Maybe`, a `Map` or a `Set` as well as a list.
See [[data-list:]] and [[data-foldable:]].

## Data types

`data` declares a new type with one or more constructors. Each constructor
may carry fields, and pattern matching takes them apart. A `deriving`
clause asks the compiler to write instances of standard classes.

```haskell
data Shape
  = Circle Double
  | Rect Double Double
  deriving (Show, Eq)

area :: Shape -> Double
area (Circle r) = pi * r * r
area (Rect w h) = w * h

>>> map area [Circle 1, Rect 2 3]
[3.141592653589793,6.0]
>>> Rect 2 3 == Rect 2 3
True
```

Record syntax names the fields, which also defines a selector function for
each field. A record update creates a copy with some fields changed,
because values in Haskell are immutable.

```haskell
data User = User { name :: String, age :: Int }
  deriving Show

>>> let u = User { name = "Ada", age = 36 }
>>> age u
36
>>> u { age = 37 }
User {name = "Ada", age = 37}
```

`newtype` declares a type with exactly one constructor and one field. It
has no cost at run time and is used to give an existing type a different
set of instances or a more precise meaning. `type` declares a synonym,
which is another name for the same type.

```haskell no-test
newtype UserId = UserId Int
type Name = String
```

See [[data-types:]].

## Maybe and Either

Haskell has no null. A value that may be absent has type `Maybe a`, and a
computation that can fail with an error value returns `Either e a`, with
the error in `Left` and the result in `Right`.

```haskell
safeDiv :: Int -> Int -> Either String Int
safeDiv _ 0 = Left "division by zero"
safeDiv x y = Right (x `div` y)

>>> lookup "b" [("a", 1), ("b", 2)]
Just 2
>>> safeDiv 10 2
Right 5
>>> safeDiv 1 0
Left "division by zero"
>>> maybe "none" show (Just 3)
"3"
```

See [[data-maybe:]], [[data-either:]] and [[errors:]].

## Polymorphism and type classes

A type variable such as `a` in `length :: [a] -> Int` makes a function
work for every type. A *constraint* before `=>` restricts the variable to
types that are instances of a class. A type class declares a set of
functions, and an instance implements them for one type.

```haskell
class Describe a where
  describe :: a -> String
  describe _ = "something"

data Colour = Red | Green
  deriving (Show, Eq, Ord, Enum, Bounded)

instance Describe Colour where
  describe c = "the colour " ++ show c

instance Describe Bool

>>> describe Green
"the colour Green"
>>> describe True
"something"
>>> [minBound .. maxBound :: Colour]
[Red,Green]
>>> :t elem
elem :: (Foldable t, Eq a) => a -> t a -> Bool
```

The standard classes include `Eq` and `Ord` for comparison, `Show` and
`Read` for conversion to and from strings, `Num` and its subclasses for
arithmetic, `Semigroup` and `Monoid` for combining values with `<>`, and
`Functor`, `Foldable` and `Traversable` for containers. Instances are
resolved at compile time from the types. See [[type-classes:]],
[[classes:]] and [[types:]].

## Functor, Applicative and Monad

`fmap` (or the operator `<$>`) applies a function inside a structure.
`Applicative` combines several independent values in the same structure,
and `Monad` chains computations where each step depends on the result of
the previous one. `Maybe`, `Either e`, lists and `IO` are all monads.

```haskell
>>> fmap (+ 1) (Just 2)
Just 3
>>> (+ 1) <$> [1, 2, 3]
[2,3,4]
>>> (+) <$> Just 1 <*> Just 2
Just 3
>>> Just 4 >>= \x -> if x > 0 then Just (x * 2) else Nothing
Just 8
>>> traverse (\x -> if x > 0 then Right x else Left x) [1, -2, 3]
Left (-2)
```

`do` notation is syntax for a chain of `>>=`. Each `x <- action` line runs
an action and binds its result, and the block's last expression gives the
result of the whole block. In the `Maybe` monad the first `Nothing` ends
the block.

```haskell
import Text.Read (readMaybe)

addInputs :: String -> String -> Maybe Int
addInputs a b = do
  x <- readMaybe a
  y <- readMaybe b
  pure (x + y)

>>> addInputs "1" "2"
Just 3
>>> addInputs "1" "two"
Nothing
```

See [[monads:]], [[do-notation:]], [[control-monad:]] and
[[data-functor:]].

## IO

Functions in Haskell have no side effects. A value of type `IO a` is a
description of an action that produces an `a` when the runtime performs it,
and the only actions that run are the ones reachable from `main` (or typed
at the GHCi prompt). Inside a `do` block in `IO` you can read input, write
output and call other actions.

```haskell
greet :: String -> IO ()
greet who = do
  let msg = "Hello, " ++ who
  putStrLn msg
  mapM_ print [1, 2]

>>> greet "GHCi"
Hello, GHCi
1
2
```

Because pure code cannot call an `IO` action, the type of a function tells
you whether it can do I/O. A program keeps most of its logic pure and
performs I/O in a thin layer around it. See [[effects:]],
[[system-io:]] and [[system-environment:]].

## Laziness

Haskell evaluates an expression only when its value is needed. An
unevaluated expression is stored as a *thunk*. This makes infinite lists
and user-defined control structures possible, and it means an argument that
is never used is never evaluated.

```haskell
>>> let xs = map (* 2) [1 ..]
>>> take 3 xs
[2,4,6]
>>> fst (1, undefined)
1
>>> length [undefined, undefined]
2
```

Laziness has a cost in memory when thunks pile up, for example in a left
fold over a long list. `foldl'` from `Data.List`, strict data fields and
`seq` force evaluation earlier. See [[laziness:]] and [[prelude-core:]].

## Modules and imports

Each file is one module, and a module's export list says which of its names
other modules can see. An import brings names into scope, either directly
or under a qualifier. Libraries with many names that clash with the Prelude,
such as `Data.Map`, are imported qualified.

```haskell
import qualified Data.Map.Strict as Map
import Data.List (sortOn)

>>> Map.toList (Map.fromList [(2, "b"), (1, "a")])
[(1,"a"),(2,"b")]
>>> sortOn negate [3, 1, 2]
[3,2,1]
```

The Prelude is imported implicitly into every module. See [[modules:]].

## Containers and text

The `containers` package provides persistent maps, sets and sequences, and
the `text` package provides a packed Unicode string type. Both ship with
GHC. An update returns a new container and leaves the old one unchanged,
and the two share most of their structure.

```haskell
import qualified Data.Map.Strict as Map
import qualified Data.Set as Set
import qualified Data.Text as T

>>> let m = Map.insertWith (+) "a" 1 (Map.fromList [("a", 10)])
>>> Map.lookup "a" m
Just 11
>>> Set.toList (Set.fromList "mississippi")
"imps"
>>> T.toUpper (T.pack "hello")
"HELLO"
```

See [[data-map:]], [[data-set:]], [[data-sequence:]], [[data-text:]] and
[[strings:]].

## Mutable state

Variables in Haskell cannot be reassigned. When you need mutable state,
you allocate a mutable cell explicitly. An `IORef` is a cell that is read
and written in `IO`, the `ST` monad gives local mutation inside a pure
function, and STM's `TVar` is a cell for concurrent code.

```haskell
import Data.IORef

>>> r <- newIORef (0 :: Int)
>>> modifyIORef' r (+ 5)
>>> readIORef r
5
```

See [[data-ioref:]], [[control-monad-st:]], [[control-concurrent-stm:]]
and [[concurrency:]].

## Errors and exceptions

Expected failures are usually values of type `Maybe` or `Either`. The
runtime also has exceptions, which any code can throw (for example
`error`, or `head` on an empty list) but which can be caught only in `IO`.

```haskell
import Control.Exception

>>> try (evaluate (1 `div` 0 :: Int)) :: IO (Either ArithException Int)
Left divide by zero
>>> head ([] :: [Int])
*** Exception: Prelude.head: empty list
```

See [[errors:]] and [[control-exception:]].

## Concurrency

`forkIO` starts a lightweight thread managed by the GHC runtime, and
threads communicate through `MVar`, channels or STM. A program can run
many thousands of threads.

```haskell
import Control.Concurrent

>>> done <- newEmptyMVar :: IO (MVar Int)
>>> _ <- forkIO (putMVar done (sum [1 .. 100]))
>>> takeMVar done
5050
```

See [[concurrency:]], [[control-concurrent:]] and
[[control-concurrent-mvar:]].

## Language extensions

GHC implements many extensions to the Haskell 2010 standard. A pragma at
the top of a file enables one for that file.

```haskell
{-# LANGUAGE LambdaCase #-}

sign :: Int -> String
sign = \case
  0 -> "zero"
  n | n < 0 -> "negative"
  _ -> "positive"

>>> map sign [-1, 0, 1]
["negative","zero","positive"]
```

The default language `GHC2021` already enables several dozen extensions,
including `ScopedTypeVariables`, `TypeApplications` and the deriving
extensions. See [[extensions:]], [[ext-syntax:]], [[ext-types:]] and
[[ext-records-deriving:]].
