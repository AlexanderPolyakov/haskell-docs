---
title: Functions and Bindings
summary: Function equations, type signatures, guards, where and let, operators, fixity and pattern bindings.
group: Syntax
order: 2
links: expressions, patterns, lexical
---

A *binding* gives a name to a value. Functions are values too, so a function
definition is a binding whose right-hand side takes arguments. Bindings are
immutable. Once `x` is bound to `3` it stays `3`, and an `x` defined in an
inner scope is a different variable that shadows the outer one.

Bindings appear at the top level of a module, after `where`, and in `let`.
Within one of these groups the order of the bindings does not matter. Every
binding can refer to itself and to every other binding of the same group, so
all functions are recursive and mutual recursion needs no forward
declarations.

```haskell
isEven, isOdd :: Int -> Bool
isEven 0 = True
isEven n = isOdd (n - 1)
isOdd 0 = False
isOdd n = isEven (n - 1)

>>> isEven 10
True
>>> isOdd 7
True
```

Recursion applies to plain values as well, which is how lazy evaluation
lets you define infinite structures. It also means that `let x = x + 1`
defines `x` in terms of itself and does not refer to an outer `x`. Evaluating
such an `x` never finishes.

```haskell
ones :: [Int]
ones = 1 : ones

>>> take 3 ones
[1,1,1]
```

A binding is not evaluated when it is defined. Its right-hand side is
evaluated the first time the value is needed, and the result is shared by
every later use. Haskell has no assignment statement, so a loop that updates
a variable is written as a recursive function that takes the updated value as
an argument.

## Functions

@syntax function-definition
f p1 ... pn = e

Defines a function by one or more equations whose arguments are patterns.

Each equation has the function name, one pattern per argument, and a
right-hand side. When the function is called, the equations are tried from
top to bottom, and within each equation the patterns are matched from left
to right. The first equation whose patterns all match is used. If none
matches, the call throws a `PatternMatchFail` exception at run time.

All equations of a function must have the same number of arguments and must
be written next to each other. An equation for another name in between ends
the definition, and GHC reports the next equation as a duplicate definition.

```haskell
describe :: Int -> String
describe 0 = "zero"
describe 1 = "one"
describe n = show n ++ " is many"

>>> describe 1
"one"
>>> describe 42
"42 is many"
```

The patterns can be any of those described on [[patterns:]], including
constructors and literals. A function with no matching equation fails only
when it is called with such an argument, and the exception names the
function. The message also gives the source location. In this example a
`LINE` pragma names the source file, as the compiler would for a module.

```haskell
{-# LINE 1 "Half.hs" #-}
half :: Int -> Int
half n | even n = n `div` 2

>>> half 4
2
>>> half 3
*** Exception: Half.hs:2:1-27: Non-exhaustive patterns in function half
```

A function of several arguments is a function that returns a function, so
`f x y = e` means the same as `f = \x -> \y -> e`. A definition may leave
some arguments off and return a function instead, which is called
*point-free* style.

```haskell
double :: Int -> Int
double = (* 2)

>>> map double [1, 2, 3]
[2,4,6]
>>> :{
>>> k 0 y = 1
>>> k x = \y -> 2
>>> :}
error: equations for ‘k’ have different numbers of arguments
```

see: type-signature, guards, expressions:lambda

@syntax type-signature
name :: type
name1, name2 :: type

Declares the type of one or more bindings in the same group.

A signature is optional for most bindings because GHC infers the most
general type. Top-level signatures are conventional all the same, and GHC
warns about missing ones under `-Wall`. A signature can make a type less
general than the inferred one, and it is required for some features, such
as polymorphic recursion and higher-rank types.

A signature must be in the same declaration group as its binding. A
signature without a binding is an error, and so is a signature that is more
general than the definition allows.

```haskell
a, b :: Int
a = 1
b = 2

twice :: (a -> a) -> a -> a
twice f = f . f

>>> a + b
3
>>> twice (+ 1) 5
7
>>> :t twice
twice :: (a -> a) -> a -> a
```

```haskell
>>> :{
>>> bad :: a -> a
>>> bad x = x + 1
>>> :}
error: No instance for ‘Num a’, because the signature promises any `a`
```

Type syntax, constraints and `forall` are described on [[types:]]. An
expression can also be given a type inline with `e :: T` (see
[[expressions:type-annotation]]).

see: function-definition, local-bindings

@syntax guards
f p | cond1 = e1 | cond2 = e2

Chooses the right-hand side of an equation by testing boolean conditions in order.

Each guard is an expression of type `Bool` after `|`. The guards of an
equation are tested from top to bottom, and the right-hand side of the first
one that is `True` is the result. `otherwise` is defined in the Prelude as
`True` and is used as the final catch-all guard.

If every guard of an equation is `False`, matching continues with the next
equation of the function. If no equation is left, the call throws a
pattern-match failure.

```haskell
fizz :: Int -> String
fizz n
  | n `mod` 15 == 0 = "FizzBuzz"
  | n `mod` 3 == 0 = "Fizz"
fizz n
  | n `mod` 5 == 0 = "Buzz"
  | otherwise = show n

>>> map fizz [3, 5, 15, 7]
["Fizz","Buzz","FizzBuzz","7"]
```

A guard can also be a pattern guard `p <- e` or a `let`, and several
conditions separated by commas must all succeed (see
[[patterns:pattern-guard]]). Guards are also allowed in `case` alternatives
(see [[expressions:case]]). For guards in an expression position, use
`MultiWayIf` (see [[ext-syntax:]]).

see: where, patterns:pattern-guard, expressions:if

@syntax where
f p1 ... pn = e where decls

Attaches local bindings to an equation, visible in its guards and right-hand sides.

The bindings after `where` can use the arguments of the equation, and they
are in scope in all of its guards. This is the main difference from `let`,
whose scope is a single expression. A `where` belongs to one equation, so
separate equations of a function each need their own `where`.

```haskell
bmi :: Double -> Double -> String
bmi weight height
  | v < 18.5 = "underweight"
  | v < 25 = "normal"
  | otherwise = "overweight"
  where
    v = weight / height ^ 2

>>> bmi 70 1.8
"normal"
```

Variables bound inside the right-hand side, such as those bound by a `case`
alternative, are not in scope in the `where`. A `where` can be attached to
an individual `case` alternative instead.

```haskell
next :: Maybe Int -> Int
next m = case m of
  Just y -> z
    where z = y + 1
  Nothing -> 0

>>> next (Just 1)
2
>>> broken m = case m of { Just y -> z; Nothing -> 0 } where z = y + 1
error: Variable not in scope: y
```

The bindings in a `where` follow the rules of [[local-bindings]]. They are
evaluated only when used, so a `where` can define values that only some
guards need without paying for the others.

see: local-bindings, expressions:let, expressions:where-vs-let

@syntax operator-definition
x <+> y = e
(<+>) x y = e
x `name` y = e

Defines an operator, or defines a named function infix.

An operator can be defined infix, with the operator between its two
argument patterns, or prefix in parentheses. Its type signature uses the
parenthesised form. Without a fixity declaration, an operator is
`infixl 9`.

```haskell
(|>) :: a -> (a -> b) -> b
x |> f = f x
infixl 1 |>

>>> 3 |> (+ 1) |> (* 2)
8
>>> (|>) 3 show
"3"
```

Any two-argument function can be defined with backticks, and constructor
operators, which start with `:`, are declared in `data` declarations (see
[[data-types:]]).

```haskell
minus :: Int -> Int -> Int
x `minus` y = x - y

data Pair = Int :* Int deriving Show

>>> 10 `minus` 3
7
>>> 1 :* 2
1 :* 2
```

see: fixity-declaration, lexical:operator

@syntax fixity-declaration
infixl n op
infixr n op
infix n op

Sets the precedence (0 to 9) and associativity of an operator or backticked name.

`infixl` makes the operator left-associative, `infixr` right-associative, and
`infix` non-associative, which means two uses at the same precedence need
parentheses. Higher numbers bind tighter. Function application binds tighter
than any operator. An operator without a declaration is `infixl 9`.

A fixity declaration can list several operators (`infixl 6 <+>, <->`) and
can appear anywhere its operator is declared, including in `let`, `where`
and class declarations. Backticked names take fixity declarations too.

```haskell
infixl 6 <+>
(<+>) :: Int -> Int -> Int
a <+> b = a * 10 + b

infixr 6 <->
(<->) :: Int -> Int -> Int
a <-> b = a - b

>>> 1 <+> 2 <+> 3
123
>>> 10 <-> 3 <-> 2
9
>>> 1 == 1 == True
error: Precedence parsing error, because `==` is `infix 4`
>>> (1 == 1) == True
True
```

GHCi shows an operator's fixity with `:info`. The Prelude operators have
these fixities:

| fixity | operators |
|---|---|
| `infixr 9` | `.` |
| `infixl 9` | `!!` |
| `infixr 8` | `^`, `^^`, `**` |
| `infixl 7` | `*`, `/`, `` `div` ``, `` `mod` ``, `` `quot` ``, `` `rem` `` |
| `infixl 6` | `+`, `-` |
| `infixr 6` | `<>` |
| `infixr 5` | `:`, `++` |
| `infix 4` | `==`, `/=`, `<`, `<=`, `>`, `>=`, `` `elem` ``, `` `notElem` `` |
| `infixl 4` | `<$>`, `<$`, `<*>`, `*>`, `<*` |
| `infixr 3` | `&&` |
| `infixr 2` | `||` |
| `infixl 1` | `>>=`, `>>` |
| `infixr 1` | `=<<` |
| `infixr 0` | `$`, `$!`, `` `seq` `` |

see: operator-definition, expressions:operator-application

## Values and local bindings

@syntax pattern-binding
p = e

Binds the variables of a pattern by matching it against the value of an expression.

A binding whose left-hand side is a pattern, such as a tuple or a
constructor, binds every variable in the pattern. The match is lazy. It
happens only when one of the variables is first used, and only the parts the
pattern needs are evaluated at that point. A component that is never used
is never evaluated.

If the pattern does not match, using any of its variables throws a
pattern-match failure. A bang makes the binding strict, so `let !(a, b) = e`
matches as soon as the body of the `let` is evaluated.

```haskell
(lo, hi) = (1 :: Int, undefined :: Int)

>>> lo
1
>>> hi
*** Exception: Prelude.undefined
>>> let (u, w) = undefined :: (Int, Int) in 5
5
>>> let !(u, w) = undefined :: (Int, Int) in 5
*** Exception: Prelude.undefined
```

A variable binding `x = e` is the simplest pattern binding. It is subject to
the [[monomorphism-restriction]].

see: patterns:lazy-pattern, patterns:bang-pattern, local-bindings

@syntax local-bindings
let decls
where decls

Groups declarations that are visible only inside one expression or equation.

A local declaration group can contain everything a top-level group can,
apart from type, class and instance declarations. That means function
definitions with several equations, pattern bindings, type signatures and
fixity declarations. As at the top level, the bindings of a group are
mutually recursive and their order does not matter.

Local bindings can use variables of the enclosing scope, which is how
helper functions avoid passing the same arguments around. A local name that
matches an outer one shadows it, and GHC warns about this under `-Wall`
(`-Wname-shadowing`).

```haskell
collatz :: Int -> Int
collatz n0 = go n0 0
  where
    go :: Int -> Int -> Int
    go 1 steps = steps
    go n steps
      | even n = go (n `div` 2) (steps + 1)
      | otherwise = go (3 * n + 1) (steps + 1)

>>> collatz 6
8
```

A local binding without a signature is generalised, so one local function
can be used at several types.

```haskell
pair :: (Int, Char)
pair = (ident 1, ident 'c')
  where ident x = x

>>> pair
(1,'c')
```

GHC does not generalise local bindings that mention variables of the
enclosing scope when `MonoLocalBinds` is on. `GADTs` and `TypeFamilies`
turn it on. Add a signature if you need such a binding to stay polymorphic.

see: where, expressions:let, do-notation:let-statement

@syntax monomorphism-restriction
x = e

Keeps a binding without arguments and without a signature from getting an overloaded type.

A binding with no function arguments, such as `plus = (+)`, is not
generalised over constrained type variables unless it has a type signature.
The constrained variables are fixed by the uses of the binding in the
module, and if there are none they are resolved by defaulting, which picks
`Integer` for `Num` and `Double` for `Fractional`. The restriction exists
because an overloaded value such as `n = expensive 10` would otherwise be
recomputed at every use instead of shared.

The restriction is on in compiled modules and off by default in GHCi, so
the same definition can get different types in a file and at the prompt.

```haskell
{-# LANGUAGE MonomorphismRestriction #-}
plus = (+)
plus' x y = x + y

>>> :t plus
plus :: Integer -> Integer -> Integer
>>> :t plus'
plus' :: Num a => a -> a -> a
```

Giving the binding a type signature or an argument lifts the restriction.
The extension `NoMonomorphismRestriction` turns it off for a module.

see: pattern-binding, type-signature, types:
