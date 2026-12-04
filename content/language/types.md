---
title: Types and Kinds
summary: Type syntax, polymorphism, constraints, forall, kinds, type applications, typed holes, defaulting and type equality.
group: Types
order: 3
links: classes, data-types
---

Every Haskell expression has a type, which the compiler infers when no
signature is given. Types are checked at compile time and erased before the
program runs, so there is no runtime type information and no casting
between types. The `:t` command in GHCi prints the type of an expression,
and `:k` prints the kind of a type.

```haskell
>>> :t not
not :: Bool -> Bool
>>> :t map
map :: (a -> b) -> [a] -> [b]
>>> :k Maybe
Maybe :: * -> *
```

The type language has its own syntax, summarised in this table. Type names
and constructors start with an uppercase letter, and type variables start
with a lowercase letter.

| type | meaning |
|---|---|
| `Int`, `Bool`, `Char` | a type constructor with no arguments |
| `Maybe Int`, `Either String Int` | type constructors applied to arguments, left-associative |
| `a`, `b`, `f a` | type variables, which may stand for any type of the right kind |
| `a -> b` | functions from `a` to `b` (see [[->]]) |
| `[a]` | lists of `a`; `[]` alone is the list type constructor |
| `(a, b)`, `(a, b, c)` | tuples; `(,)` alone is the pair type constructor |
| `()` | the unit type, whose only value is `()` |
| `C a => t` | the type `t`, usable when the constraint `C a` holds (see [[=>]]) |
| `forall a. t` | explicit quantification (see [[forall]]) |
| `t :: k` | a type with a kind annotation, with [[ext-types:KindSignatures]] |

Type signatures on top-level bindings are optional, but writing them is
standard practice, and GHC warns about missing ones with `-Wall`. The syntax
of signatures and annotations is on [[bindings:]] and [[expressions:]].

## Type syntax

@syntax ->
t1 -> t2

Denotes the type of functions from `t1` to `t2`, associating to the right.

`a -> b -> c` means `a -> (b -> c)`. Every function takes one argument, and
a function of "two arguments" returns a function that takes the second one.
Applying it to fewer arguments than it can take is ordinary partial
application. Parentheses on the left change the meaning,
`(a -> b) -> c` being a function that takes a function.

```haskell
>>> :t take
take :: Int -> [a] -> [a]
>>> :t take 2
take 2 :: [a] -> [a]
>>> map (take 2) ["abc", "de"]
["ab","de"]
>>> :t (.)
(.) :: (b -> c) -> (a -> b) -> a -> c
```

`(->)` is a type constructor of kind `* -> * -> *`, so it can be partially
applied in a type. `(->) r` is the type of functions from `r`, which has
`Functor` and `Monad` instances.

see: type-variable, bindings:

@syntax type-variable
a, b, f, m

Stands for any type, making the signature it appears in polymorphic.

A lowercase name in a type is a type variable. A signature with type
variables is implicitly quantified over them, so `id :: a -> a` means that
`id` works for every type `a`. This is *parametric polymorphism*, which is
the same idea as generics in Java, Rust or TypeScript. The function cannot
inspect a value of type `a`, so the type alone often says a lot about what
the function does.

```haskell
pick :: Bool -> a -> a -> a
pick c x y = if c then x else y

>>> pick True 'x' 'y'
'x'
>>> pick False [1] [2, 3]
[2,3]
>>> pick True 'x' "y"
error: Couldn't match expected type 'Char' with actual type 'String'
```

Each use of a variable in one signature must be the same type, and the
caller chooses it. A signature that promises more than the code delivers is
rejected. The definition `bad :: a -> a; bad x = not x` fails because `not`
only works on `Bool`, while the signature claims every `a`.

Type variables can also stand for type constructors. In
`fmap :: Functor f => (a -> b) -> f a -> f b`, the variable `f` is applied
to arguments, so it ranges over `Maybe`, `[]`, `IO` and other types of kind
`* -> *`. Generics in most mainstream languages cannot express this,
which is called *higher-kinded polymorphism*.

see: =>, forall, kind

@syntax =>
(C1 a, C2 b) => t

Restricts the type variables of `t` to types that have instances of the given classes.

The part before `=>` is the *context*. A single constraint needs no
parentheses, and several constraints are written as a tuple. Inside the
function, the context is what allows calling the class methods on values of
type `a`. GHC infers contexts too, as the second example shows.

```haskell
showAll :: (Show a, Show b) => a -> b -> String
showAll a b = show a ++ " " ++ show b

>>> showAll 1 True
"1 True"
>>> :t \x y -> x == y || x < y
\x y -> x == y || x < y :: Ord a => a -> a -> Bool
>>> showAll id 1
error: No instance for (Show (a0 -> a0))
```

A constraint is checked at every call site, where the type is known, and
the compiler passes the matching instance's methods to the function as a
hidden argument. Constraints are types of kind `Constraint`, and with
[[ext-types:ConstraintKinds]] (in GHC2021) they can be named with a `type`
synonym. Numeric literals are overloaded through a constraint, so `3` has
type `Num a => a` until something fixes `a`.

see: classes:class, classes:superclass, defaulting

@syntax forall
forall a b. t

Quantifies the type variables of `t` explicitly, and brings them into scope in the definition's body.

Haskell adds an implicit `forall` to every signature, so `id :: a -> a` and
`id :: forall a. a -> a` are the same type. Writing the `forall` matters in
three situations. With [[ext-types:ScopedTypeVariables]], which GHC2021
enables, the variables of an explicit `forall` scope over the definition, so
local signatures can refer to them. It fixes the order of type arguments
for [[type-application|type applications]]. And with
[[ext-types:RankNTypes]], a `forall` inside an argument type makes a
function that takes a polymorphic function as an argument.

```haskell
pairUp :: forall a b. [a] -> [b] -> [(a, b)]
pairUp xs ys = go xs
  where
    go :: [a] -> [(a, b)]
    go as = zip as ys

>>> pairUp "ab" [True, False]
[('a',True),('b',False)]
```

Without the `forall`, the `a` and `b` in the local signature are new
variables, and the definition does not type-check because `ys` has the outer
`b`, which is a different type.

```haskell
>>> :{
>>> pairUp :: [a] -> [b] -> [(a, b)]
>>> pairUp xs ys = go xs
>>>   where
>>>     go :: [a] -> [(a, b)]
>>>     go as = zip as ys
>>> :}
error: Couldn't match type 'b1' with 'b'
```

GHCi hides the `forall` in printed types. `:set -fprint-explicit-foralls`
shows it.

see: type-variable, type-application, ext-types:RankNTypes, ext-types:ScopedTypeVariables

## Kinds

@syntax kind
Type, Constraint, k1 -> k2

Classifies types, in the same way that types classify values.

Types that have values, such as `Int` and `Maybe Bool`, have kind `Type`.
GHCi prints this kind as `*`, which is an older name for the same thing. A
type constructor that takes arguments has an arrow kind, so `Maybe` has kind
`Type -> Type` and `Either` has kind `Type -> Type -> Type`. Classes have
result kind `Constraint`. `Type` and `Constraint` are exported by
`Data.Kind`.

```haskell
>>> :k Int
Int :: *
>>> :k Either
Either :: * -> * -> *
>>> :k Either String
Either String :: * -> *
>>> :k Functor
Functor :: (* -> *) -> Constraint
>>> :k Maybe Maybe
error: Expecting one more argument to 'Maybe'
```

Kinds are inferred, and they explain errors such as "Expecting one more
argument". A `Functor` instance has to be for a type of kind
`Type -> Type`, which is why the instance is for `Maybe` and `Either e` and
cannot be for `Int` or `Either`. Kind signatures can be written with
[[ext-types:KindSignatures]] or [[ext-types:StandaloneKindSignatures]], and
[[ext-types:DataKinds]] and [[ext-types:PolyKinds]] extend the kind
language.

see: type-variable, data-proxy-void:Type

## Working with the type checker

@syntax type-application
f @T

Instantiates the first remaining type variable of a polymorphic function with the type `T`.

[[ext-types:TypeApplications]] is part of GHC2021. Type arguments are given
in the order the type variables appear in the function's signature, or in
its explicit `forall`. `@_` skips one. Use them to resolve ambiguity
without an annotation, or to look at a specialised type in GHCi.

```haskell
>>> read @Int "42"
42
>>> maxBound @Int
9223372036854775807
>>> :t fmap @Maybe
fmap @Maybe :: (a -> b) -> Maybe a -> Maybe b
>>> :t const @_ @Bool
const @_ @Bool :: w -> Bool -> w
```

The `@` must be preceded by whitespace and must not be followed by any, which
distinguishes it from an as-pattern such as `xs@(x:_)`. Type applications
work on functions with a written signature. Functions with an inferred type
have no fixed variable order, and their type variables cannot be given
explicitly.

see: forall, ext-types:TypeApplications

@syntax typed-hole
_ or _name in an expression

Makes the compiler report the type the expression at that position must have, and the bindings in scope.

An underscore, or a name starting with an underscore that is not bound, is a
*typed hole*. The program does not compile, and the error message gives the
expected type, the local variables with their types, and existing functions
that would fit. Holes are a way to ask the type checker what is missing
while you write a definition.

```haskell
>>> :t show . (_ :: Int -> Bool)
error: Found hole: _ :: Int -> Bool
>>> f :: Int -> String; f n = _ n
error: Found hole: _ :: Int -> String
```

With `-fdefer-typed-holes`, holes become warnings and throw an exception
only when evaluated, so the rest of the program can be run.
[[ext-types:PartialTypeSignatures]] allows `_` in signatures with a similar
purpose.

see: ext-types:PartialTypeSignatures

@syntax defaulting
default (Integer, Double)

Chooses a concrete type for an ambiguous type variable whose constraints include a numeric class.

When a type variable appears only in constraints and the program does not
fix it, as in `print (2 ^ 64)`, the type is ambiguous. Haskell resolves the
ambiguity if at least one constraint is numeric and all the classes are
standard ones. It tries the types in the module's `default` declaration in
order and takes the first that satisfies every constraint. The default
declaration is `default (Integer, Double)`, so whole numbers become
`Integer` and fractional numbers become `Double`. With `-Wall`, GHC warns
each time it defaults (`-Wtype-defaults`).

```haskell
>>> 2 ^ 64
18446744073709551616
>>> 1 / 3
0.3333333333333333
>>> :t 2 ^ 64
2 ^ 64 :: Num a => a
```

GHCi relaxes these rules with `ExtendedDefaultRules`. It also defaults
variables with no numeric constraint and tries `()` and lists before
`Integer` and `Double`, which is why `reverse []` prints `[]` in GHCi and
fails to compile in a module. A surprising result is that `read` with no
type defaults to `()`.

```haskell
>>> reverse []
[]
>>> read "5"
*** Exception: Prelude.read: no parse
>>> read "()"
()
```

A module may give its own `default` declaration. It applies only to that
module.

```haskell
default (Int)

>>> 2 ^ 64
0
```

GHCi also turns off the monomorphism restriction, so `let x = 3` gives `x`
the polymorphic type `Num a => a` there. In a compiled module, a binding
without arguments or a signature is monomorphic, and its type is defaulted
or fixed by its uses.

see: =>

@syntax ~
t1 ~ t2

Constrains two types to be equal, as a constraint in a context.

The constraint `a ~ Int` holds when `a` is `Int`, and inside the definition
the compiler treats the two as the same type. It is most often seen in
error messages and with [[ext-types:GADTs]] and [[ext-types:TypeFamilies]],
where it relates a type family application to another type. In 9.6, `~`
is an ordinary type operator exported by the Prelude and needs
[[ext-types:TypeOperators]], which GHC2021 turns on.

```haskell
plus :: (a ~ Int) => a -> a -> Int
plus = (+)

>>> plus 1 2
3
>>> :k (~)
(~) :: k -> k -> Constraint
>>> plus 'x' 'y'
error: Couldn't match type 'Char' with 'Int'
```

A constraint `a ~ T` on an instance head is also an idiom for guiding type
inference. `instance (a ~ Char) => IsString (Builder a)` matches any
`Builder a` and then forces `a` to be `Char`, where
`instance IsString (Builder Char)` would leave `a` ambiguous at some call
sites.

see: ext-types:GADTs, ext-types:TypeFamilies
