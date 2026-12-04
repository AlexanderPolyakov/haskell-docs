---
title: Syntax Extensions
summary: GHC extensions that add or change surface syntax, from LambdaCase and OverloadedStrings to RebindableSyntax.
group: Extensions
order: 2
links: extensions, ext-types, ext-records-deriving
---

The extensions on this page change what the parser accepts or how a piece of
syntax is desugared. Most of them are small conveniences that you will see in
everyday code. A few, such as [[OverloadedStrings]] and [[Strict]], also
change the types or the evaluation of existing code, and their entries say
how.

Each entry says whether the extension is part of the `GHC2021` language
edition. GHCi in GHC 9.6 starts in `GHC2021`, so the extensions it includes
need no pragma there or in modules compiled with GHC's default language. The
others have to be turned on with a `LANGUAGE` pragma or `:set -X` in GHCi.
See [[extensions:]] for how to enable extensions and for the full list of
what `GHC2021` turns on.

```haskell
{-# LANGUAGE LambdaCase, MultiWayIf #-}

classify :: Int -> String
classify = \case
  0 -> "zero"
  n -> if | n < 0 -> "negative" | n < 10 -> "small" | otherwise -> "large"

>>> map classify [0, -3, 7, 42]
["zero","negative","small","large"]
```

## Expressions and control flow

@ext LambdaCase
{-# LANGUAGE LambdaCase #-}

Adds `\case`, an anonymous function that immediately pattern matches on its argument.

`\case { alts }` is shorthand for `\x -> case x of { alts }`, which saves you
from naming an argument only to match on it. It is most often used as the
argument of `>>=`, `traverse` or `fmap`. Since GHC 9.4 the same extension also
provides `\cases`, which matches several arguments at once and allows guards
in each alternative, like the equations of a named function.

`LambdaCase` is not part of `GHC2021` and implies no other extension.

```haskell
{-# LANGUAGE LambdaCase #-}

clamp :: Int -> Int -> Int -> Int
clamp = \cases
  lo hi x | x < lo -> lo
          | x > hi -> hi
  _  _  x -> x

>>> map (\case { Just x -> x; Nothing -> 0 }) [Just 3, Nothing]
[3,0]
>>> map (clamp 0 10) [-5, 5, 15]
[0,5,10]
```

Without the extension `\case` is a parse error:

```haskell
>>> (\case { 0 -> True; _ -> False }) 0
error: Illegal \case
```

see: MultiWayIf

@ext MultiWayIf
{-# LANGUAGE MultiWayIf #-}

Adds `if | cond -> e | cond -> e ...`, an `if` expression with any number of guarded branches.

The guards are tried from top to bottom and the first one that is `True`
selects its branch. Each guard may also be a pattern guard (`Just x <- e`) or
contain `let`. If no guard matches, evaluation throws a "Non-exhaustive guards
in multi-way if" exception, so most multi-way `if` expressions end with an
`otherwise` branch. The layout rule applies to the branches, so they can be
written one per line.

`MultiWayIf` is not part of `GHC2021`.

```haskell
{-# LANGUAGE MultiWayIf #-}

fizz :: Int -> String
fizz n = if | n `mod` 15 == 0 -> "FizzBuzz"
            | n `mod` 3 == 0  -> "Fizz"
            | n `mod` 5 == 0  -> "Buzz"
            | otherwise       -> show n

>>> map fizz [3, 5, 7, 15]
["Fizz","Buzz","7","FizzBuzz"]
>>> if | Just x <- lookup 'b' (zip "abc" [1 ..]) -> x * 10 | otherwise -> 0
20
```

see: LambdaCase

@ext TupleSections
{-# LANGUAGE TupleSections #-}

Allows tuple expressions with missing components, which become functions of the missing values.

`(, x)` is `\a -> (a, x)` and `(1, , 3)` is `\b -> (1, b, 3)`. Any number of
components can be left out, and they are filled in from left to right.
Tuple sections are most often used to pair every element of a list with a
fixed value.

`TupleSections` is part of `GHC2021`, so the following example needs no pragma
in GHCi.

```haskell
>>> map (, True) "ab"
[('a',True),('b',True)]
>>> (1, , 3) 2
(1,2,3)
>>> (, , 'z') 1 'y'
(1,'y','z')
```

@ext BlockArguments
{-# LANGUAGE BlockArguments #-}

Allows `do` blocks, lambdas, `case`, `if` and `let` to be passed as function arguments without `$`.

In standard Haskell these constructs cannot appear as an argument, so code
writes `when cond $ do ...` and `forM_ xs $ \x -> ...`. `BlockArguments`
removes the need for the `$`. The block extends as far to the right (and
down, under the layout rule) as it can, exactly as it does after `$`.

`BlockArguments` is not part of `GHC2021`.

```haskell
{-# LANGUAGE BlockArguments #-}
import Control.Monad (forM_, when)

>>> when True do putStrLn "ran"
ran
>>> forM_ [1, 2] \i -> print (i * 10)
10
20
>>> foldr (+) 0 do [1, 2, 3]
6
```

@ext EmptyCase
{-# LANGUAGE EmptyCase #-}

Allows `case` expressions with no alternatives, for scrutinees of a type that has no values.

`case x of {}` type checks at any result type. It is used to write functions
out of empty types such as `Void`, where there is no constructor to match.
Evaluating an empty `case` forces the scrutinee, so if it is `undefined` the
result is that exception (and with the pattern match warnings on, GHC checks
that the type really has no constructors).

`EmptyCase` is part of `GHC2021`.

```haskell
import Data.Void (Void)

data Empty

fromEmpty :: Empty -> a
fromEmpty e = case e of {}

fromVoid :: Void -> Int
fromVoid v = case v of {}

>>> :t fromEmpty
fromEmpty :: Empty -> a
>>> either fromVoid length (Right "abc" :: Either Void String)
3
```

see: data-proxy-void:absurd, EmptyDataDeriving

@ext PostfixOperators
{-# LANGUAGE PostfixOperators #-}

Treats a left section `(e !)` as `((!) e)`, so a one-argument function can be used as a postfix operator.

In Haskell 2010 the left section `(e !)` means `\y -> e ! y`, which requires
`!` to take two arguments. With `PostfixOperators` the section is the plain
application `(!) e`, which lets you define an operator of one argument and
write it after its operand. The difference is only visible for operators whose
type is not a two-argument function.

`PostfixOperators` is part of `GHC2021`.

```haskell
(!) :: Integer -> Integer
(!) n = product [1 .. n]

>>> (5 !)
120
>>> (20 !)
2432902008176640000
```

## Literals

@ext OverloadedStrings
{-# LANGUAGE OverloadedStrings #-}

Gives string literals the type `IsString a => a`, so they can stand for `Text`, `ByteString` and other string types.

A literal `"abc"` becomes `fromString "abc"`, with `fromString` from
[[data-string:]]. `String` itself has an `IsString` instance, so code that
uses `String` keeps working. The extension also applies to string literals in
patterns, which then compare with `==`.

`OverloadedStrings` is not part of `GHC2021`, but almost every module that
uses `Text` or `ByteString` turns it on.

```haskell
{-# LANGUAGE OverloadedStrings #-}
import qualified Data.Text as T

>>> T.toUpper "hello"
"HELLO"
>>> :t "abc"
"abc" :: Data.String.IsString a => a
>>> T.length ("abc" <> T.pack "de")
5
```

The literal's type is now ambiguous wherever the context does not fix it, so
in a compiled module `length "abc"` and `print "abc"` fail with an ambiguous
type variable error. GHCi hides the problem because its
`ExtendedDefaultRules` default the type to `String`. Add an annotation
(`("abc" :: String)`) where that happens.

see: data-string:IsString, data-text:

@ext OverloadedLists
{-# LANGUAGE OverloadedLists #-}

Gives list literals the type `IsList l => l`, so they can build maps, sets, vectors and other containers.

A literal `[a, b, c]` becomes `fromListN 3 [a, b, c]` and arithmetic
sequences such as `[1 .. n]` go through `fromList` as well. List patterns use
`toList`. The `IsList` class and its `Item` type family live in `GHC.IsList`
(re-exported by `GHC.Exts`). `Map`, `Set`, `NonEmpty`, `Seq`, `Text` and
lists themselves have instances.

`OverloadedLists` is not part of `GHC2021`. Like `OverloadedStrings` it makes
literals ambiguous when nothing fixes the type, which shows up in compiled
code more often than in GHCi.

```haskell
{-# LANGUAGE OverloadedLists #-}
import qualified Data.Map.Strict as Map
import qualified Data.Set as Set

>>> [(1, "one"), (2, "two")] :: Map.Map Int String
fromList [(1,"one"),(2,"two")]
>>> Set.member 3 [1, 2, 3, 3]
True
>>> :t [1, 2]
[1, 2] :: (GHC.IsList.IsList l, Num (GHC.IsList.Item l)) => l
```

@ext NumericUnderscores
{-# LANGUAGE NumericUnderscores #-}

Allows underscores between the digits of numeric literals, for readability.

Underscores may appear between digits and after a base prefix such as `0x`,
in integer and floating-point literals alike. They do not change the value.

`NumericUnderscores` is part of `GHC2021`.

```haskell
>>> 1_000_000
1000000
>>> 0x_ff_ff
65535
>>> 6.022_140e23
6.02214e23
```

@ext BinaryLiterals
{-# LANGUAGE BinaryLiterals #-}

Adds binary integer literals written with a `0b` or `0B` prefix.

Binary literals are overloaded like other integer literals, so they can have
any `Num` type. Combine them with `NumericUnderscores` to group bits.

`BinaryLiterals` is part of `GHC2021`.

```haskell
import Data.Word (Word8)

>>> 0b1010
10
>>> 0b1111_0000 :: Word8
240
```

see: data-bits:

@ext NegativeLiterals
{-# LANGUAGE NegativeLiterals #-}

Reads a minus sign directly before a numeric literal as part of the literal.

In standard Haskell `-1` is `negate (fromInteger 1)`. With
`NegativeLiterals` it is `fromInteger (-1)`, and since it is a single token it
can be passed as an argument without parentheses. Since GHC 9.0 the minus
sign only counts as part of the literal when it is not directly preceded by
an identifier or closing bracket, so `x-1` is still a subtraction.

`NegativeLiterals` is not part of `GHC2021`. [[LexicalNegation]] is the more
general replacement.

```haskell
{-# LANGUAGE NegativeLiterals #-}

>>> abs -4
4
>>> let x = 5 in x-1
4
```

Without the extension `abs -4` parses as `abs - 4`, a subtraction of a number
from a function:

```haskell
>>> abs -4
error: No instance for (Show (Integer -> Integer))
```

@ext LexicalNegation
{-# LANGUAGE LexicalNegation #-}

Makes a prefix `-` with no space after it mean negation, and a `-` followed by a space a subtraction.

The extension changes how `-` is lexed. `-x` directly before an operand is
negation and binds tighter than function application, so `f -x` is
`f (negate x)`. A `-` surrounded by spaces is the ordinary operator, which
means `(- 1)` is a right section that subtracts 1, something standard Haskell
cannot write without `subtract`.

`LexicalNegation` was added in GHC 9.0 and is not part of `GHC2021`.

```haskell
{-# LANGUAGE LexicalNegation #-}

>>> map (- 1) [5, 6]
[4,5]
>>> let y = 3 in negate -y
3
>>> abs -4
4
```

see: NegativeLiterals, numeric:subtract

## Patterns

@ext ViewPatterns
{-# LANGUAGE ViewPatterns #-}

Adds view patterns `(f -> p)`, which apply a function to the value and match the result against a pattern.

The expression to the left of the arrow may use variables bound by patterns
to its left in the same equation. View patterns can appear anywhere a pattern
can, including nested inside constructors and in lambdas. If the result does
not match *p*, the next equation is tried as usual.

`ViewPatterns` is not part of `GHC2021`.

```haskell
{-# LANGUAGE ViewPatterns #-}
import Data.Char (toLower)
import qualified Data.Map.Strict as Map

isYes :: String -> Bool
isYes (map toLower -> "yes") = True
isYes _ = False

price :: Map.Map String Int -> String -> Int
price m (flip Map.lookup m -> Just p) = p
price _ _ = 0

>>> map isYes ["YES", "Yes", "no"]
[True,True,False]
>>> price (Map.fromList [("tea", 3)]) "tea"
3
>>> price Map.empty "tea"
0
```

see: PatternSynonyms

@ext PatternSynonyms
{-# LANGUAGE PatternSynonyms #-}

Adds `pattern` declarations, which name a pattern so it can be used like a constructor.

A pattern synonym can be one of three kinds:

- *Bidirectional*, `pattern P x = Con x 0`, which can be used both to match
  and to build values.
- *Unidirectional*, `pattern P x <- Con x _`, which can only be used to match.
- *Explicitly bidirectional*, a unidirectional synonym followed by a `where`
  clause that defines how to build a value.

Pattern synonyms can have type signatures (`pattern P :: a -> T a`) and can
be exported from a module with the `pattern` keyword in the export list.
GHC cannot tell whether a set of pattern synonyms covers every case, so it
reports incomplete matches unless you list them in a `COMPLETE` pragma.

`PatternSynonyms` is not part of `GHC2021`.

```haskell
{-# LANGUAGE PatternSynonyms, ViewPatterns #-}
import qualified Data.Sequence as Seq
import Data.Sequence (Seq, viewl, ViewL(..))

pattern Origin :: (Int, Int)
pattern Origin = (0, 0)

pattern Front :: a -> Seq a -> Seq a
pattern Front x rest <- (viewl -> x :< rest)

firstOr :: a -> Seq a -> a
firstOr _ (Front x _) = x
firstOr d _ = d

>>> Origin
(0,0)
>>> [p == Origin | p <- [(0, 0), (1, 0)]]
[True,False]
>>> firstOr 0 (Seq.fromList [7, 8])
7
>>> firstOr 0 Seq.empty
0
```

see: ViewPatterns, pragmas:COMPLETE

@ext BangPatterns
{-# LANGUAGE BangPatterns #-}

Adds bang patterns `!p`, which force the matched value to weak head normal form before the match succeeds.

A bang on a function argument makes the function strict in that argument. A
bang on a `let` or `where` binding makes the binding strict, so it is
evaluated when the enclosing expression is, instead of when it is first used.
The usual application is an accumulator in a loop, which would otherwise build
a chain of thunks. A bang only evaluates to the outermost constructor, so
`!(a, b)` does not evaluate `a` or `b`.

`BangPatterns` is part of `GHC2021`.

```haskell
mean :: [Double] -> Double
mean = go 0 0
  where
    go !s !n []       = s / fromIntegral (n :: Int)
    go !s !n (x : xs) = go (s + x) (n + 1) xs

>>> mean [1, 2, 3, 4]
2.5
>>> let f !_ = 1 in f undefined :: Int
*** Exception: Prelude.undefined
>>> let g _ = 1 in g undefined :: Int
1
```

see: patterns:, laziness:, StrictData, Strict

@ext StrictData
{-# LANGUAGE StrictData #-}

Makes every constructor field in the module strict, as if each had a `!` annotation.

A field can be made lazy again with a `~` annotation. The extension applies to
the data declarations of the module where it is turned on, and constructing a
value forces each strict field to weak head normal form. It has no effect on
function arguments or bindings.

`StrictData` is not part of `GHC2021`. [[Strict]] implies it.

```haskell
{-# LANGUAGE StrictData #-}

data Pair = Pair Int Int
data Lazy = Lazy ~Int Int

>>> case Pair 1 undefined of Pair x _ -> x
*** Exception: Prelude.undefined
>>> case Lazy undefined 2 of Lazy _ y -> y
2
```

Without the extension, fields are lazy:

```haskell
data Pair = Pair Int Int

>>> case Pair 1 undefined of Pair x _ -> x
1
```

see: data-types:, laziness:

@ext Strict
{-# LANGUAGE Strict #-}

Makes function arguments, bindings and constructor fields in the module strict by default.

`Strict` adds an implicit bang to every variable and wildcard pattern in
function definitions, lambdas, `case` alternatives and `let` and `where`
bindings, and it implies [[StrictData]]. A pattern can be made lazy again
with `~`. Nested patterns are not affected, and neither is code in other
modules, so a lazy function imported from `base` stays lazy.

`Strict` is not part of `GHC2021`. It changes the meaning of code that relies
on laziness (an infinite list bound in a `let`, a default argument that is
never used), so turn it on only in modules written with it in mind.

```haskell
{-# LANGUAGE Strict #-}

constZero :: Int -> Int
constZero _ = 0

lazyZero :: Int -> Int
lazyZero ~_ = 0

>>> constZero undefined
*** Exception: Prelude.undefined
>>> lazyZero undefined
0
```

see: BangPatterns, StrictData

## do notation and comprehensions

@ext ApplicativeDo
{-# LANGUAGE ApplicativeDo #-}

Desugars `do` blocks with `<*>` and `fmap` where the statements do not depend on each other.

With the extension, GHC analyses each `do` block and uses `Applicative`
operations for independent statements, falling back to `>>=` only where a
later statement uses an earlier result. A `do` block whose statements are all
independent then needs only an `Applicative` instance, which lets you use
`do` with types such as `ZipList`, parsers built from applicatives, and
validation types. The last statement must be `pure e` or `return e` (possibly
with `$`), or the block still requires `Monad`.

For types that are monads, the result is the same as the monadic desugaring
if the instance satisfies `(<*>) = ap`, but independent effects may now run
in parallel or be batched by libraries that exploit it.

`ApplicativeDo` is not part of `GHC2021`.

```haskell
{-# LANGUAGE ApplicativeDo #-}
import Control.Applicative (ZipList(..))

>>> do { x <- ZipList [1, 2, 3]; y <- ZipList [10, 20, 30]; pure (x + y) }
ZipList {getZipList = [11,22,33]}
```

Without the extension the same block needs a `Monad` instance, which
`ZipList` does not have:

```haskell
import Control.Applicative (ZipList(..))

>>> do { x <- ZipList [1, 2, 3]; y <- ZipList [10, 20, 30]; pure (x + y) }
error: Could not deduce (Monad ZipList)
```

see: do-notation:, control-applicative:

@ext RecursiveDo
{-# LANGUAGE RecursiveDo #-}

Adds `mdo` and `rec` blocks, in which statements can refer to variables bound later in the block.

The recursion is resolved with `mfix` from the `MonadFix` class, so it works
for monads that have an instance, which include `IO`, `ST`, `Maybe`, lists,
`Either e` and the state and reader monads. In an `mdo` block GHC finds the minimal groups of
mutually dependent statements itself. A `rec` block inside an ordinary `do`
marks a recursive group explicitly. The values bound inside the group must not
be forced while the group runs, or the computation diverges or throws
`FixIOException`.

`RecursiveDo` is not part of `GHC2021`.

```haskell
{-# LANGUAGE RecursiveDo #-}

>>> mdo { xs <- Just (1 : xs); pure (take 3 xs) }
Just [1,1,1]
>>> do { rec { ys <- Just (2 : zs); zs <- Just (3 : ys) }; pure (take 4 ys) }
Just [2,3,2,3]
```

see: do-notation:, control-monad:mfix

@ext ParallelListComp
{-# LANGUAGE ParallelListComp #-}

Allows several `|`-separated generator branches in a list comprehension, which are zipped together.

`[e | x <- xs | y <- ys]` is the same as `[e | (x, y) <- zip xs ys]`. Each
branch may contain several generators and guards of its own. The result is as
long as the shortest branch.

`ParallelListComp` is not part of `GHC2021`.

```haskell
{-# LANGUAGE ParallelListComp #-}

>>> [(x, y) | x <- [1, 2, 3] | y <- "ab"]
[(1,'a'),(2,'b')]
>>> [x * y | x <- [1 ..], odd x | y <- [10, 20, 30]]
[10,60,150]
```

see: data-list:zip, MonadComprehensions

@ext MonadComprehensions
{-# LANGUAGE MonadComprehensions #-}

Generalises list comprehension syntax to any monad, with guards requiring `Alternative`.

`[e | x <- m1, y <- m2]` desugars to `do { x <- m1; y <- m2; pure e }`, and
a boolean guard becomes `guard`, which needs an `Alternative` instance (via
`MonadPlus`). With the extension, the type of a list comprehension is no
longer fixed to a list, which can make type errors harder to read.

`MonadComprehensions` is not part of `GHC2021`.

```haskell
{-# LANGUAGE MonadComprehensions #-}

>>> [x + y | x <- Just 1, y <- Just 2]
Just 3
>>> [x | x <- Just 5, x > 10]
Nothing
>>> [x | x <- Right 4 :: Either String Int]
Right 4
```

see: do-notation:

@ext Arrows
{-# LANGUAGE Arrows #-}

Adds `proc` notation, a `do`-like syntax for building values of an `Arrow` type.

`proc x -> do { y <- f -< x; ...; returnA -< e }` builds an arrow from
other arrows. `f -< x` feeds the input *x* to the arrow *f*, and the result
is bound like in a `do` block. The notation is used with arrow-based
libraries for stream processing and FRP and is rare in other code. For plain
functions, which are also arrows, ordinary code is shorter.

`Arrows` is not part of `GHC2021`.

```haskell
{-# LANGUAGE Arrows #-}
import Control.Arrow (returnA)

addA :: (Int -> Int) -> (Int -> Int) -> Int -> Int
addA f g = proc x -> do
  y <- f -< x
  z <- g -< x
  returnA -< y + z

>>> addA (+ 1) (* 2) 5
16
```

## Metaprogramming

@ext TemplateHaskell
{-# LANGUAGE TemplateHaskell #-}

Enables Template Haskell, which runs Haskell code at compile time to generate expressions, types and declarations.

A splice `$(e)` or `$e` runs *e*, a computation in the `Q` monad from the
`template-haskell` package, and inserts the syntax tree it returns. Quotes
such as `[| expr |]`, `[d| decls |]` and `[t| type |]` build syntax trees from
ordinary code, and `'name` and `''Type` refer to names. A splice can only use
functions defined in other modules (in GHCi, earlier inputs), which is called
the stage restriction. Libraries use Template Haskell to generate lenses,
JSON instances and embedded files.

`TemplateHaskell` is not part of `GHC2021`. It implies `TemplateHaskellQuotes`,
which allows quotes but no splices. Template Haskell slows compilation and
complicates cross-compilation.

```haskell
{-# LANGUAGE TemplateHaskell #-}
import Language.Haskell.TH

>>> $(litE (integerL 42))
42
>>> $([| map (* 2) [1, 2, 3] |])
[2,4,6]
```

see: QuasiQuotes

@ext QuasiQuotes
{-# LANGUAGE QuasiQuotes #-}

Adds quasi-quotations `[name| text |]`, which pass the raw text to a quoter that turns it into code at compile time.

*name* is a value of type `QuasiQuoter` (from `Language.Haskell.TH.Quote`)
that has a parser for each context the quote may appear in, namely
expressions, patterns, types and declarations. The text between the bars is passed unchanged,
including newlines and backslashes, which makes quasi-quotes popular for
multi-line strings, embedded SQL and string interpolation. The stage
restriction of [[TemplateHaskell]] applies, so the quoter must be defined in
another module.

`QuasiQuotes` is not part of `GHC2021`.

```haskell
{-# LANGUAGE QuasiQuotes #-}
import Language.Haskell.TH (stringE)
import Language.Haskell.TH.Quote (QuasiQuoter(..))

>>> let str = QuasiQuoter { quoteExp = stringE, quotePat = undefined, quoteType = undefined, quoteDec = undefined }
>>> [str|C:\path\with "quotes"|]
"C:\\path\\with \"quotes\""
```

## Imports and the Prelude

@ext ImportQualifiedPost
{-# LANGUAGE ImportQualifiedPost #-}

Allows `qualified` after the module name in an import, as in `import Data.Map qualified as Map`.

With the keyword after the module name, import lists sort and align by module
name. Both positions are accepted while the extension is on.

`ImportQualifiedPost` was added in GHC 8.10 and is part of `GHC2021`.

```haskell
import Data.Map.Strict qualified as Map

>>> Map.toList (Map.fromList [(2, 'b'), (1, 'a')])
[(1,'a'),(2,'b')]
```

see: modules:

@ext PackageImports
{-# LANGUAGE PackageImports #-}

Allows an import to name the package that provides the module, as in `import "containers" Data.Map`.

The package name resolves the ambiguity when two packages in scope expose a
module with the same name. The special name `"this"` refers to the package
being compiled.

`PackageImports` is not part of `GHC2021`.

```haskell
{-# LANGUAGE PackageImports #-}
import "containers" Data.Map (Map, fromList)

>>> fromList [(1, "a")] :: Map Int String
fromList [(1,"a")]
```

see: modules:

@ext NoImplicitPrelude
{-# LANGUAGE NoImplicitPrelude #-}

Turns off the implicit `import Prelude` that every module otherwise has.

The module then sees only what it imports explicitly. Projects use it to
import an alternative prelude (a custom `Prelude` module or a package such as
`relude` or `rio`) or to control exactly which Prelude names are in scope. An
explicit `import Prelude (...)` in the module also suppresses the implicit
import even without the extension.

`ImplicitPrelude` is on in both `Haskell2010` and `GHC2021`, and
[[RebindableSyntax]] turns it off. In GHCi the Prelude is part of the prompt's
import context, so the extension has no visible effect at the prompt, and the
example is a whole module.

```haskell no-test
{-# LANGUAGE NoImplicitPrelude #-}
module Main (main) where

import Data.List (map)
import System.IO (IO, print)

main :: IO ()
main = print (map (\c -> [c]) "ab")
```

see: modules:, RebindableSyntax

@ext RebindableSyntax
{-# LANGUAGE RebindableSyntax #-}

Makes syntax such as `if`, `do`, literals and arithmetic sequences use whatever functions of the standard names are in scope.

With the extension, `if c then a else b` calls the `ifThenElse` in scope,
`do` blocks call the `>>=`, `>>` and `fail` in scope, an integer literal calls
the `fromInteger` in scope, `-x` calls `negate`, and so on. It is used for
embedded languages and indexed monads. `RebindableSyntax` implies
[[NoImplicitPrelude]], so a module that uses it usually imports the Prelude
explicitly, hiding the names it redefines.

`RebindableSyntax` is not part of `GHC2021`.

```haskell
{-# LANGUAGE RebindableSyntax #-}

ifThenElse :: Maybe a -> b -> b -> b
ifThenElse (Just _) t _ = t
ifThenElse Nothing  _ e = e

>>> if Just 'x' then "present" else "absent"
"present"
>>> if Nothing then "present" else "absent"
"absent"
```

see: NoImplicitPrelude
