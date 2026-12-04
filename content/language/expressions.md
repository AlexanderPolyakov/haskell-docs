---
title: Expressions
summary: Application, operators and sections, lambdas, if, case, let, annotations, lists, tuples and comprehensions.
group: Syntax
order: 3
links: bindings, patterns, lexical, do-notation
---

A Haskell function body is a single expression. Haskell has no statements,
so `if` and `case` produce values the way the conditional operator `?:`
does in C, and every `if` needs an `else`. Sequencing of effects is written
with `do` blocks, which are themselves expressions (see [[do-notation:]]).

Function application is written by juxtaposition, `f x y`, and binds more
tightly than any operator. Operators are ordinary two-argument functions
with a precedence, and any operator can be used as a prefix function by
putting it in parentheses.

```haskell
>>> max 3 4 + 1
5
>>> (+) 1 2
3
>>> if even 4 then "even" else "odd"
"even"
>>> let n = 6 in case n `mod` 3 of { 0 -> "fizz"; _ -> show n }
"fizz"
```

Evaluation is lazy. An expression is evaluated only when its value is
needed, and only as far as needed, so an argument that a function never
looks at is never computed. That is why the order in which sub-expressions
are written says nothing about the order in which they run. See
[[laziness:]] for the details.

```haskell
>>> fst (1, undefined)
1
>>> length [undefined, undefined]
2
```

## Application and operators

@syntax application
f e1 ... en

Applies a function to arguments written after it, separated by spaces.

Application associates to the left, so `f x y` is `(f x) y`. Every function
takes one argument, and a function of two arguments is a function that
returns a function. Applying it to fewer arguments than it takes is called
*partial application* and returns the remaining function.

Because application binds tighter than any operator, `f x + g y` is
`(f x) + (g y)`, and an argument that is itself an application needs
parentheses. The operator `$` is application with the lowest precedence,
which removes the parentheses around a final argument.

```haskell
>>> max 3 7
7
>>> map (max 5) [1, 9, 3]
[5,9,5]
>>> negate (abs (-3))
-3
>>> negate $ abs $ -3
-3
>>> negate abs (-3)
error: `negate` is applied to two arguments
```

see: operator-application, section, bindings:function-definition

@syntax operator-application
e1 op e2
e1 `f` e2
(op) e1 e2

Applies a binary operator written between its operands.

Operators are parsed by precedence and associativity from their fixity
declarations (see [[bindings:fixity-declaration]]). An alphanumeric function
in backticks is used as an operator, and an operator in parentheses is used
as an ordinary prefix function. Both forms have the same meaning as plain
application.

The composition operator `.` and the application operator `$` appear in
most Haskell code. `f . g` is the function `\x -> f (g x)`, and `f $ x` is
`f x` at the lowest precedence.

```haskell
>>> 2 + 3 * 4
14
>>> 7 `div` 2
3
>>> div 7 2
3
>>> (sum . map (* 2)) [1, 2, 3]
12
>>> sum . map (* 2) $ [1, 2, 3]
12
```

see: section, application, lexical:operator

@syntax section
(op e)
(e op)
(`f` e)

Partially applies a binary operator to its left or right operand.

A section is an operator with one operand in parentheses. `(op e)` fills in
the right operand, so it is `\x -> x op e`. `(e op)` fills in the left
operand, so it is `\x -> e op x`. Backticked functions can be sectioned the
same way.

```haskell
>>> map (* 2) [1, 2, 3]
[2,4,6]
>>> map (2 ^) [1, 2, 3]
[2,4,8]
>>> map (`div` 2) [10, 11]
[5,5]
>>> map (10 `div`) [2, 3]
[5,3]
```

The minus sign is the exception. `(- 1)` is the number negative one and not
a section, so use `subtract 1` or `(+ (-1))` for the function that subtracts
one. The `LexicalNegation` extension makes `(- 1)` a section (see
[[ext-syntax:]]).

```haskell
>>> map (subtract 1) [1, 2, 3]
[0,1,2]
>>> map (- 1) [1, 2, 3]
error: `(- 1)` is a number, so there is no function to map
```

With `TupleSections`, which is part of GHC2021, tuples can be sectioned
too, as in `(1,)` (see [[tuple]]).

see: operator-application, negation, lambda

@syntax negation
- e

Negates a number, as the only prefix operator in Haskell.

`- e` means `negate e`. The prefix minus has the precedence of binary minus,
6, so it binds less tightly than `*`, `^` or `` `mod` ``. A negative literal
in argument position must be parenthesised, because `f -1` parses as
`f - 1`.

```haskell
>>> - 2 ^ 2
-4
>>> (-2) ^ 2
4
>>> - 3 `mod` 5
-3
>>> (-3) `mod` 5
2
>>> abs -3
error: parsed as `abs - 3`
>>> abs (-3)
3
```

`NegativeLiterals` and `LexicalNegation` change these rules so that `-1`
with no space is a literal or a tight prefix negation (see
[[ext-syntax:]]).

see: section, lexical:integer-literal

## Functions and control flow

@syntax lambda
\p1 ... pn -> e

Writes an anonymous function with one or more argument patterns.

The body of a lambda extends as far to the right as possible, so a lambda
used as a function needs parentheses around it, and a lambda as the last
argument usually needs none. The arguments are patterns, and a lambda with
a refutable pattern throws at run time if the argument does not match.

```haskell
>>> (\x -> x + 1) 2
3
>>> (\x y -> x * y) 3 4
12
>>> (\(a, b) -> a + b) (1, 2)
3
>>> (\x -> x + 1) 2 * 10
30
>>> (\x -> x + 1 * 10) 2
12
```

A lambda has only one clause. To match several patterns, use a `case` in
the body, or `\case` from the `LambdaCase` extension (see [[ext-syntax:]]).

see: bindings:function-definition, case

@syntax if
if e1 then e2 else e3

Evaluates to *e2* if the condition is `True` and to *e3* otherwise.

The condition must have type `Bool`, because numbers, lists and `Maybe`
values are never converted to booleans, and the two branches must have the
same type. The `else` branch is required.
Inside a `do` block, `then` and `else` may be indented to the same column
as the `if`.

```haskell
>>> if 1 > 2 then "yes" else "no"
"no"
>>> if 1 then "yes" else "no"
error: No instance for ‘Num Bool’
>>> if True then 'a' else "b"
error: Couldn't match type ‘[Char]’ with ‘Char’
>>> if True then 1
error: parse error, because `else` is required
```

For an `if` without an `else` in a `do` block, use `when` or `unless` from
[[control-monad:]]. For a chain of conditions, guards or `MultiWayIf` read
better than nested `if` expressions (see [[bindings:guards]]).

see: case, bindings:guards

@syntax case
case e of { p1 -> e1; ... }

Matches a value against patterns in order and evaluates the branch of the first match.

The alternatives are tried from top to bottom. Each alternative can have
guards, and if all guards of a matching alternative fail, matching continues
with the next alternative. An alternative can also have its own `where`. If
no alternative matches, the expression throws a pattern-match failure.

```haskell
describe :: Maybe Int -> String
describe m = case m of
  Just n
    | n > 9 -> "big"
    | n < 0 -> "negative"
  Just _ -> "small"
  Nothing -> "none"

>>> map describe [Just 10, Just (-1), Just 5, Nothing]
["big","negative","small","none"]
```

`case` is where evaluation happens. The scrutinee *e* is evaluated only as
far as the patterns require, so a variable or wildcard pattern does not
evaluate it at all.

```haskell
>>> case undefined of _ -> 1
1
>>> case undefined of (_, _) -> 1
*** Exception: Prelude.undefined
```

The exception for an unmatched value gives the location of the `case`
expression. The `LINE` pragma in this example names the source file, as
the compiler would for a module.

```haskell
{-# LINE 1 "Zero.hs" #-}
zeroOnly :: Int -> Int
zeroOnly x = case x of 0 -> 1

>>> zeroOnly 0
1
>>> zeroOnly 2
*** Exception: Zero.hs:2:14-29: Non-exhaustive patterns in case
```

The alternatives use the layout rule, so each pattern starts in the same
column (see [[lexical:layout]]). Patterns are described on [[patterns:]].

see: if, lambda, patterns:

@syntax let
let decls in e

Binds local names that are visible in the declarations and in the expression after `in`.

The declarations are a local group as described in
[[bindings:local-bindings]], so they can be recursive and can include
function definitions and type signatures. The whole `let` is an expression
whose value is *e*. It extends as far to the right as possible, like a
lambda.

```haskell
>>> let x = 2; y = x * 3 in x + y
8
>>> let square n = n * n in map square [1, 2, 3]
[1,4,9]
>>> let y = 1 in let y = 2 in y
2
```

Inside a `do` block, `let` without `in` binds names for the rest of the block
(see [[do-notation:let-statement]]). GHCi accepts the same form at the
prompt.

see: where-vs-let, bindings:where, bindings:local-bindings

@syntax where-vs-let
f x = e where decls
let decls in e

Compares the two ways of writing local bindings.

`let` and `where` bind the same kinds of declarations, but they attach to
different things.

| | `let ... in e` | `where` |
|---|---|---|
| is part of | an expression, usable anywhere | an equation or `case` alternative |
| scope | the declarations and *e* | the declarations, all guards and right-hand sides of the equation |
| reads | definitions first | result first, helpers after |

Because a `where` scopes over every guard of an equation, values that
several guards test go in a `where`. A `let` can appear in the middle of an
expression, including inside a lambda, where no `where` is possible.

```haskell
grade :: Int -> Char
grade score
  | pct >= 90 = 'A'
  | pct >= 75 = 'B'
  | otherwise = 'C'
  where
    pct = score * 100 `div` 120

>>> map grade [110, 95, 40]
"ABC"
>>> map (\x -> let y = x * x in y + y) [1, 2, 3]
[2,8,18]
```

see: let, bindings:where

@syntax type-annotation
e :: type

Gives an expression a type, which must be an instance of the type GHC infers for it.

An annotation fixes the type of overloaded expressions such as numeric
literals and `read`. The `::` extends as far left as possible, so
`1 + 2 :: Int` annotates the whole sum. To annotate part of an expression,
use parentheses.

```haskell
>>> read "5" :: Int
5
>>> 1 + 2 :: Double
3.0
>>> (1 :: Int) + 2.5
error: No instance for ‘Fractional Int’
>>> 'a' :: String
error: Couldn't match type ‘[Char]’ with ‘Char’
```

GHCi uses extended defaulting rules and resolves some ambiguous types to
`()`, so `read "5"` with no annotation throws `Prelude.read: no parse` at
the prompt. A compiled module rejects the same expression as ambiguous. The
`TypeApplications` extension, part of GHC2021, offers another way to pick a
type, as in `read @Int "5"` (see [[types:]]).

see: bindings:type-signature, types:

## Lists and tuples

@syntax tuple
(e1, ..., en)
()

Groups a fixed number of values of possibly different types.

A tuple's type lists the types of its components, as in `(Int, String)`.
Tuples have no one-element form, and `()` is the unit type, whose only value
is also written `()`. The tuple constructors `(,)`, `(,,)` and so on can be
used as functions, and with `TupleSections` a tuple can be partially applied.

```haskell
>>> (1, "one", True)
(1,"one",True)
>>> (,) 1 'a'
(1,'a')
>>> map (,True) "ab"
[('a',True),('b',True)]
>>> fst (1, 2, 3)
error: `fst` works only on pairs
```

`fst`, `snd`, `swap` and `curry` work only on pairs, so components of larger
tuples are taken apart with patterns. Standard instances such as `Eq`,
`Ord` and `Show` exist for tuples of up to 15 components, so a 16-tuple
cannot be shown. A record type is usually clearer than a tuple with more
than three components (see [[data-types:]]).

see: list, data-tuple:

@syntax list
[e1, ..., en]
e : es
[]

Writes a list of values of one type, either as a literal or with the cons operator.

`[1, 2, 3]` is shorthand for `1 : 2 : 3 : []`. The constructor `:` adds an
element to the front and is right-associative, and `[]` is the empty list.
All elements must have the same type, and a trailing comma is a syntax
error. Strings are lists of `Char`, so `['h', 'i']` is `"hi"`.

```haskell
>>> 1 : 2 : 3 : []
[1,2,3]
>>> ['h', 'i']
"hi"
>>> [1, 'a']
error: No instance for ‘Num Char’
>>> [1, 2, ]
error: parse error on input ‘]’
```

Lists are singly linked and lazy, so indexing with `!!` and `length` take
*O(n)* time, and a list can be infinite. For the list functions see
[[data-list:]].

see: arithmetic-sequence, list-comprehension, tuple

@syntax arithmetic-sequence
[a ..]
[a, b ..]
[a .. c]
[a, b .. c]

Writes a list of values counting from *a*, optionally with a step and an upper limit.

The step is `b - a` when a second element is given and 1 otherwise. Without
a limit the list is infinite. The notation calls the `Enum` methods
`enumFrom`, `enumFromThen`, `enumFromTo` and `enumFromThenTo`, so it works
for `Char`, `Bool`, and enumerations that derive `Enum` as well as numbers.
A sequence whose limit is below the start is empty unless the step is
negative.

```haskell
>>> [1 .. 5]
[1,2,3,4,5]
>>> [1, 3 .. 10]
[1,3,5,7,9]
>>> [10, 8 .. 1]
[10,8,6,4,2]
>>> [5 .. 1]
[]
>>> ['a' .. 'e']
"abcde"
>>> take 3 [10 ..]
[10,11,12]
```

For `Double` and `Float`, the sequence continues while the value is at most
the limit plus half a step, and the elements are computed by repeated
addition, so rounding errors show up and the last element can exceed the
limit.

```haskell
>>> [1.0 .. 2.5]
[1.0,2.0,3.0]
>>> [0, 0.1 .. 0.3]
[0.0,0.1,0.2,0.30000000000000004]
```

A constructor directly before `..` is read as a qualified operator, so
`[LT..]` is a syntax error and needs a space.

```haskell
>>> [LT ..]
[LT,EQ,GT]
>>> [LT..]
error: parse error, because `LT..` is a qualified name
```

see: list, list-comprehension, prelude-core:Enum

@syntax list-comprehension
[e | q1, ..., qn]

Builds a list from generators, filters and local bindings, in the style of set-builder notation.

Each qualifier is one of the following.

- A generator `p <- xs` draws elements from the list *xs* and matches them
  against the pattern *p*. Elements that do not match are skipped.
- A guard, a `Bool` expression, keeps only the combinations for which it is
  `True`.
- `let decls` binds names for the qualifiers to its right and for *e*.

Later generators vary fastest, like nested loops, and each qualifier can use
the variables bound to its left.

```haskell
>>> [(x, y) | x <- [1, 2], y <- "ab"]
[(1,'a'),(1,'b'),(2,'a'),(2,'b')]
>>> [x | x <- [1 .. 10], even x, x > 4]
[6,8,10]
>>> [y | x <- [1 .. 5], let y = x * x, odd y]
[1,9,25]
>>> [x | Just x <- [Just 1, Nothing, Just 3]]
[1,3]
>>> [(x, y) | x <- [1 .. 4], even x, y <- [x .. 4]]
[(2,2),(2,3),(2,4),(4,4)]
```

A comprehension is sugar for the list monad, the same as a `do` block in
which a guard is `guard` from [[control-monad:]]. `ParallelListComp` adds
zip-like parallel branches and `MonadComprehensions` generalises the
notation to any monad (see [[ext-syntax:]]).

see: arithmetic-sequence, do-notation:do
