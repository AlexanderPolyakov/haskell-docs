---
title: Patterns
summary: Variable, wildcard, literal, constructor, tuple and list patterns, as, lazy and bang patterns, pattern guards and exhaustiveness.
group: Syntax
order: 4
links: bindings, expressions, do-notation
---

A *pattern* describes the shape of a value and names its parts. Matching a
value against a pattern either fails or succeeds and binds the variables in
the pattern. Patterns appear in many places:

| where | example |
|---|---|
| function arguments | `len (_ : xs) = 1 + len xs` |
| `case` alternatives | `case m of Just x -> x` |
| lambda arguments | `\(a, b) -> a + b` |
| `let` and `where` bindings | `let (q, r) = divMod n 10` |
| `do` binds | `(x : _) <- getArgs` |
| list comprehension generators | `[x \| Just x <- ms]` |

Patterns cannot contain arbitrary expressions. A variable in a pattern always
binds a new name, so matching against the value of an existing variable is
written with a guard. Each variable can occur only once in a pattern, so
`f x x` is an error, unlike in Prolog or Erlang.

```haskell
>>> let (q, r) = 47 `divMod` 10 in (q, r)
(4,7)
>>> let target = 3 in case 5 of { target -> "matched" }
"matched"
>>> :{
>>> same x x = True
>>> :}
error: Conflicting definitions for ‘x’
```

The second example shows the first of these rules. The pattern `target`
binds a new variable that shadows the outer `target`, so it matches 5.

## Matching order and evaluation

Equations and alternatives are tried from top to bottom, and the patterns
within one equation from left to right. Matching evaluates the value only as
far as the pattern needs, to the depth of the constructors it mentions.
Variables and wildcards do not evaluate anything. A function can therefore
be lazy in one argument and strict in another, and the order of the
equations can change which arguments get evaluated.

```haskell
andL :: Bool -> Bool -> Bool
andL False _ = False
andL True b = b

>>> andL False undefined
False
>>> andL undefined False
*** Exception: Prelude.undefined
```

A pattern on a `newtype` constructor does not evaluate anything either,
because the constructor does not exist at run time (see [[data-types:]]).

## Refutable and irrefutable patterns

A pattern that can fail to match is *refutable*. A pattern that cannot fail
is *irrefutable*. Variables, wildcards and lazy patterns `~p` are
irrefutable, and so is a `newtype` constructor applied to an irrefutable
pattern. Literal patterns and most constructor patterns are refutable.

A constructor pattern for a type with only one constructor, such as a tuple
pattern with variables inside, sits in between. It cannot fail to match a
defined value, but it evaluates the value, so it throws if the value is
undefined. GHC treats such patterns as unfailing in `do` blocks.

Refutable patterns behave differently depending on where they appear. In a
function equation or `case` alternative, failure moves on to the next one.
In a `let`, `where` or lambda, there is nothing to move on to, so failure
throws an exception when the value is used. In a `do` bind, failure calls
`fail` (see [[do-notation:pattern-match-failure]]), and in a list
comprehension it skips the element.

## Exhaustiveness

A set of equations or alternatives that does not cover every value is
*non-exhaustive*, and a call with an uncovered value throws
`PatternMatchFail` at run time. GHC checks coverage at compile time. The
`-Wincomplete-patterns` and `-Wincomplete-uni-patterns` warnings are part of
`-Wall` and off in plain GHCi. Redundant equations that can never match are
reported by `-Woverlapping-patterns`, which is on by default.

```haskell
>>> :set -Wincomplete-patterns
>>> :{
>>> fromJ :: Maybe a -> a
>>> fromJ (Just x) = x
>>> :}
...
    Pattern match(es) are non-exhaustive
    In an equation for ‘fromJ’:
        Patterns of type ‘Maybe a’ not matched: Nothing
>>> :set -Wno-incomplete-patterns
>>> :{
>>> over :: Int -> Int
>>> over _ = 0
>>> over 1 = 1
>>> :}
...
    Pattern match is redundant
    In an equation for ‘over’: over 1 = ...
```

Most projects compile with `-Wall` and treat these warnings as errors. A
`COMPLETE` pragma tells the checker which pattern synonyms cover a type (see
[[pragmas:]]).

## Simple patterns

@syntax variable-pattern
x

Matches any value and binds it to the name.

A variable pattern never fails and does not evaluate the value. It always
introduces a new variable, which shadows any variable with the same name in
an enclosing scope. A pattern may bind each variable only once.

```haskell
>>> (\x -> x * 2) 21
42
>>> let f x = 0 in f undefined
0
```

see: wildcard, as-pattern

@syntax wildcard
_

Matches any value without binding it.

A wildcard never fails and does not evaluate the value. Several wildcards may
appear in one pattern. A variable whose name starts with an underscore,
such as `_rest`, also matches anything and suppresses unused-variable
warnings, but it is a real binding and can be used.

```haskell
>>> let second (_, y, _) = y in second (1, 2, 3)
2
>>> case undefined of _ -> "not evaluated"
"not evaluated"
```

In expressions, `_` is a typed hole, which makes GHC report the type
expected at that position (see [[types:]]).

see: variable-pattern

@syntax literal-pattern
0  'a'  "abc"  1.5  (-1)

Matches a value equal to a numeric, character or string literal.

A numeric literal pattern *k* matches a value *v* when `v == fromInteger k`,
so it works at any type with `Eq` and `Num` instances, including `Double`.
A negative literal pattern must be parenthesised as an argument. A character
literal matches that exact character, and a string literal is a list pattern
of characters.

```haskell
describe :: Int -> String
describe 0 = "zero"
describe (-1) = "minus one"
describe _ = "other"

>>> map describe [0, -1, 5]
["zero","minus one","other"]
>>> let isHi "hi" = True; isHi _ = False in (isHi "hi", isHi "hey")
(True,False)
```

Haskell 98's `n + k` patterns, such as `f (n + 1) = n`, were removed from
the language and are a syntax error in GHC.

see: constructor-pattern, list-pattern

## Data patterns

@syntax constructor-pattern
C p1 ... pn
p1 :op p2
C { field = p }
C {}

Matches a value built with a given constructor and matches its fields against sub-patterns.

The constructor must be applied to exactly as many patterns as it has
fields. A constructor with arguments must be in parentheses when it is an
argument of a function or of another constructor, so `f (Just x)` is
correct and `f Just x` is an error. Constructor operators such as `:` and
`:|` are used infix.

A record constructor can also be matched by field name. Fields that are not
mentioned are not matched, and `C {}` matches the constructor regardless of
how many fields it has.

```haskell
data Shape = Circle { radius :: Double } | Rect { w, h :: Double }

isCircle :: Shape -> Bool
isCircle Circle {} = True
isCircle _ = False

width :: Shape -> Double
width (Circle r) = 2 * r
width Rect { w = x } = x

>>> isCircle (Rect 1 2)
False
>>> map width [Circle 1, Rect 3 4]
[2.0,3.0]
```

The extensions `NamedFieldPuns` and `RecordWildCards` shorten record
patterns to `C {field}` and `C {..}` (see [[ext-records-deriving:]]).

see: nested-pattern, tuple-pattern, list-pattern

@syntax tuple-pattern
(p1, ..., pn)

Matches a tuple and matches each component against a sub-pattern.

A tuple type has a single constructor, so a tuple pattern can only fail if a
sub-pattern fails or the value is undefined. Matching evaluates the tuple
itself but not its components.

```haskell
>>> let swap' (a, b) = (b, a) in swap' (1, 'x')
('x',1)
>>> let first (a, _) = a in first (1, undefined)
1
>>> case undefined of (_, _) -> 1
*** Exception: Prelude.undefined
```

A lazy tuple pattern `~(a, b)` does not evaluate the tuple until one of the
components is used (see [[lazy-pattern]]).

see: constructor-pattern, lazy-pattern

@syntax list-pattern
[]
x : xs
[p1, ..., pn]

Matches an empty list, a list with a head and a tail, or a list of exactly n elements.

`x : xs` matches a non-empty list and binds its first element and the rest.
Because `:` is right-associative, `x : y : rest` matches a list of at least
two elements. A bracket pattern `[p1, ..., pn]` matches only lists of
exactly that length.

```haskell
firstTwo :: [a] -> Maybe (a, a)
firstTwo (x : y : _) = Just (x, y)
firstTwo _ = Nothing

>>> firstTwo "abc"
Just ('a','b')
>>> firstTwo "a"
Nothing
>>> let sum3 [a, b, c] = a + b + c; sum3 _ = 0 in (sum3 [1, 2, 3], sum3 [1, 2])
(6,0)
```

A cons pattern in a function argument needs parentheses, as in
`f (x : xs)`, because `f x : xs` is read as an application of `f` to `x`.

```haskell
>>> :{
>>> g x : xs = 1
>>> :}
error: Parse error in pattern: g
```

see: constructor-pattern, as-pattern

@syntax nested-pattern
C1 (C2 p) (p1, [p2])

Matches several levels of a structure at once by putting patterns inside patterns.

Any sub-pattern can itself be a constructor, tuple, list, literal or
modified pattern. The whole pattern matches only if every nested pattern
matches, and the parts are matched from left to right and from the outside
in.

```haskell
pairs :: [(String, Maybe Int)] -> [String]
pairs ((name, Just n) : rest) = (name ++ "=" ++ show n) : pairs rest
pairs ((name, Nothing) : rest) = name : pairs rest
pairs [] = []

>>> pairs [("a", Just 1), ("b", Nothing)]
["a=1","b"]
>>> let deep (Just (Left (x : _))) = x; deep _ = 0 in deep (Just (Left [7, 8]))
7
```

see: constructor-pattern, as-pattern

## Pattern modifiers

@syntax as-pattern
x@p

Matches a pattern and also binds the whole matched value to a name.

`x@p` matches when *p* matches and binds *x* to the entire value, so you can
take a value apart and still refer to it without rebuilding it. Since GHC
9.0 the `@` must not have whitespace around it, because `x @T` is a type
application.

```haskell
dedup :: Eq a => [a] -> [a]
dedup (x : rest@(y : _))
  | x == y = dedup rest
  | otherwise = x : dedup rest
dedup xs = xs

>>> dedup [1, 1, 2, 3, 3, 3, 1]
[1,2,3,1]
>>> let f all@(x : _) = (x, all) in f "abc"
('a',"abc")
>>> let f xs @ (x : _) = x in f "abc"
error: as-pattern must not be surrounded by whitespace
```

see: nested-pattern, list-pattern

@syntax lazy-pattern
~p

Matches without evaluating the value, and defers the real match until a variable of *p* is used.

A lazy pattern always succeeds. The value is matched against *p* the first
time one of its variables is needed, and if it does not match at that
point, the program throws a pattern-match failure. A lazy pattern whose
variables are never used never evaluates the value.

```haskell
lazyFst :: (Int, Int) -> Int
lazyFst ~(a, b) = 0

strictFst :: (Int, Int) -> Int
strictFst (a, b) = 0

>>> lazyFst undefined
0
>>> strictFst undefined
*** Exception: Prelude.undefined
```

When the deferred match fails, the exception names the pattern and its
location. The `LINE` pragma in this example names the source file, as the
compiler would for a module.

```haskell
{-# LINE 1 "OrZero.hs" #-}
orZero :: Maybe Int -> Int
orZero ~(Just v) = v + 1

>>> orZero (Just 1)
2
>>> orZero Nothing
*** Exception: OrZero.hs:2:1-24: Non-exhaustive patterns in Just v
```

Pattern bindings in `let` and `where` are already lazy, so `~` is used
mostly in function arguments and lambdas, for example to consume the result
of a recursive call before it has been computed. A `~` must be preceded by
whitespace or an opening bracket and followed directly by the pattern.

see: bang-pattern, bindings:pattern-binding

@syntax bang-pattern
!p

Evaluates the matched value to weak head normal form before matching *p*.

A bang pattern makes a function strict in that argument. The value is
evaluated to its outermost constructor, so `!m` on a `Maybe` evaluates
`Just` but not the contents. Bang patterns are part of GHC2021 through the
`BangPatterns` extension.

The usual use is an accumulator in a loop, which would otherwise build a
chain of unevaluated thunks. In a `let` or `where`, a bang on a binding makes
the binding strict.

```haskell
sumStrict :: [Int] -> Int
sumStrict = go 0
  where
    go !acc [] = acc
    go !acc (x : xs) = go (acc + x) xs

>>> sumStrict [1 .. 1000000]
500000500000
>>> let f !x = 0 in f undefined
*** Exception: Prelude.undefined
>>> let f !m = 0 in f (Just undefined)
0
```

The `!` must be preceded by whitespace and followed directly by the
pattern. `f ! x = 0` defines an infix operator `!` instead.
`Strict` and `StrictData` make bindings and fields strict by default (see
[[ext-syntax:]]).

see: lazy-pattern, prelude-core:seq

## Guards

@syntax pattern-guard
| p <- e, cond, let decls

Matches the result of an expression against a pattern inside a guard.

A guard is a comma-separated list of qualifiers, and all must succeed. Each
qualifier is one of the following.

- A boolean expression, which must be `True`.
- A pattern guard `p <- e`, which evaluates *e* and matches it against *p*,
  binding the variables of *p* for the rest of the guard and the right-hand
  side.
- A `let` binding.

If any qualifier fails, the next guard is tried. Pattern guards are part of
Haskell 2010 and work in function equations, `case` alternatives and
`MultiWayIf`.

```haskell
lookupBoth :: [(Int, String)] -> Int -> Int -> Maybe String
lookupBoth env a b
  | Just x <- lookup a env, Just y <- lookup b env = Just (x ++ y)
  | otherwise = Nothing

>>> lookupBoth [(1, "a"), (2, "b")] 1 2
Just "ab"
>>> lookupBoth [(1, "a")] 1 2
Nothing
```

The `ViewPatterns` extension puts a function call inside the pattern itself,
as in `f (lookup k -> Just v)` (see [[ext-syntax:]]).

see: bindings:guards, expressions:case
