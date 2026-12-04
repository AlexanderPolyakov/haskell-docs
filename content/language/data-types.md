---
title: Data Declarations
summary: The data, newtype and type declarations, records, strictness annotations and deriving clauses.
group: Types
order: 1
links: classes, types
---

A `data` declaration introduces a new type together with the constructors
that build its values. Haskell's user-defined types are *algebraic data
types*. A type has one or more constructors (a sum, like a Rust `enum` or a
tagged union), and each constructor carries zero or more fields (a product,
like a struct or tuple). Pattern matching takes the values apart again.

```haskell
data Shape
  = Circle Double
  | Rect Double Double
  deriving Show

area :: Shape -> Double
area (Circle r) = pi * r * r
area (Rect w h) = w * h

>>> map area [Circle 1, Rect 2 3]
[3.141592653589793,6.0]
```

Haskell has three declarations that name types:

| declaration | creates | runtime cost |
|---|---|---|
| `data` | a new type with any number of constructors and fields | one heap object per constructor application |
| `newtype` | a new type with exactly one constructor and one field | none, it has the same representation as the field |
| `type` | another name for an existing type | none, the two names are interchangeable |

Type and constructor names start with an uppercase letter, and it is common
for a single-constructor type to use the same name for both, as in
`data Person = Person String Int`. The two live in different namespaces,
so there is no clash.

Values of a `data` type are immutable. Fields are lazy unless they carry a
[[strictness-annotation|strictness annotation]], so a constructor can hold
an unevaluated expression. Classes such as `Show` and `Eq` are not
implemented automatically, and you ask the compiler to generate them with a
[[deriving]] clause.

## Algebraic data types

@syntax data
data T a1 ... an = C1 t11 ... t1k | C2 t21 ... t2m | ...

Declares a new type `T` with type parameters *a1*…*an* and the listed constructors.

Each constructor is an ordinary function from its field types to `T`, so it
can be partially applied, passed to `map` and so on. In a pattern, the
constructor name matches values built with it. Constructors without fields
are constants, which is how enumerations are written.

```haskell
data Tree a = Leaf | Node (Tree a) a (Tree a)
  deriving Show

data Color = Red | Green | Blue
  deriving (Show, Eq)

>>> :t Node
Node :: Tree a -> a -> Tree a -> Tree a
>>> Node Leaf 1 Leaf
Node Leaf 1 Leaf
>>> map (Node Leaf 'x') [Leaf]
[Node Leaf 'x' Leaf]
>>> [Red, Blue]
[Red,Blue]
```

The type variables on the left are the only ones the fields may mention.
Using any other variable is a scope error, unless the constructor quantifies
it as described under [[existential]].

```haskell
>>> data Box = Box a
error: Not in scope: type variable 'a'
```

A constructor whose name starts with a colon is an infix operator, and it is
written between its two fields. `:|` from `Data.List.NonEmpty` and `:+` from
`Data.Complex` are declared this way. A fixity declaration such as
`infixr 5 :+:` sets its precedence, as for any operator.

```haskell
data Expr = Lit Int | Expr :+: Expr
  deriving Show
infixl 6 :+:

eval :: Expr -> Int
eval (Lit n) = n
eval (a :+: b) = eval a + eval b

>>> eval (Lit 1 :+: Lit 2 :+: Lit 3)
6
>>> Lit 1 :+: Lit 2
Lit 1 :+: Lit 2
>>> :t (:+:)
(:+:) :: Expr -> Expr -> Expr
```

The type itself has a *kind* that counts its parameters. `Tree` has kind
`* -> *` and needs one argument before it describes any values. See
[[types:kind]].

see: newtype, record, deriving, patterns:

@syntax strictness-annotation
data T = C !t1 t2

Makes a field strict, so the field is evaluated to weak head normal form when the constructor is applied.

A lazy field may hold an unevaluated thunk. A field marked with `!` is
forced before the constructor value exists, so building the value with
`undefined` in that field fails, while `undefined` in a lazy field goes
unnoticed until someone looks at it.

```haskell
data P = P !Int Int

>>> P 1 undefined `seq` ()
()
>>> P undefined 1 `seq` ()
*** Exception: Prelude.undefined
```

Strictness only goes to weak head normal form. A strict field of type
`[Int]` forces the first cons cell, and the elements and the rest of the
list stay lazy.

```haskell
data L = L ![Int]

>>> L (1 : undefined) `seq` ()
()
```

Strict fields are the usual way to prevent space leaks in accumulators and
long-lived records, and many style guides make every field of a record
strict unless it needs to be lazy. A strict field of a small type can also be
stored unboxed with the [[pragmas:UNPACK]] pragma. The `StrictData`
extension makes all fields in a module strict by default (see
[[ext-syntax:StrictData]]).

see: data, pragmas:UNPACK, laziness:

@syntax newtype
newtype T a1 ... an = C t

Declares a new type with exactly one constructor of exactly one field, represented at runtime by the field itself.

A `newtype` is distinct from the type it wraps, so the type checker keeps
`newtype UserId = UserId Int` and `Int` apart, but the constructor disappears
after compilation and wrapping or unwrapping costs nothing. Use it to give a
type a different set of instances (`Sum` and `Product` in `Data.Monoid` are
newtypes over a number) or to stop values with the same representation from
being mixed up.

```haskell
newtype UserId = UserId Int
  deriving (Show, Eq, Ord)

newtype Wrap a = Wrap { unwrap :: a }
  deriving Show

>>> UserId 7
UserId 7
>>> unwrap (Wrap 'x')
'x'
>>> UserId 1 == 1
error: No instance for (Num UserId)
```

A newtype must have one field, and the declaration is rejected otherwise.

```haskell
>>> newtype Pair = Pair Int Int
error: A newtype constructor must have exactly one field
```

Because the constructor does not exist at runtime, matching on it never
forces anything. A pattern on a `data` constructor evaluates the scrutinee,
while a pattern on a newtype constructor is a type coercion that always
succeeds.

```haskell
newtype N = N Int
data D = D Int

>>> case undefined of N _ -> "matched"
"matched"
>>> case undefined of D _ -> "matched"
"*** Exception: Prelude.undefined
```

A newtype can reuse the instances of the wrapped type with
[[classes:deriving-newtype|newtype deriving]], and `coerce` from
`Data.Coerce` converts between a newtype and its field (also inside other
types, such as `[UserId]` to `[Int]`) at zero cost.

see: data, type, classes:deriving-newtype, data-proxy-void:coerce

@syntax type
type T a1 ... an = t

Declares a type synonym, a second name for an existing type that is interchangeable with it everywhere.

A synonym does not create a new type. `String` is declared as
`type String = [Char]`, and any function on lists accepts a `String`. Use
synonyms to shorten long types or to document intent, and use a
[[newtype]] when you want the compiler to keep the two types apart.

```haskell
type Point = (Double, Double)
type Pair a = (a, a)

norm :: Point -> Double
norm (x, y) = sqrt (x * x + y * y)

swapPair :: Pair a -> Pair a
swapPair (a, b) = (b, a)

>>> norm (3, 4)
5.0
>>> swapPair (1, 2)
(2,1)
>>> :t swapPair
swapPair :: Pair a -> Pair a
```

A synonym with parameters must always be applied to all of them. It cannot
be passed to another type constructor partially applied, so `Maybe Pair` is
an error even though `Pair` on its own would have kind `* -> *`. Declaring
the synonym with fewer parameters (`type Pair = Either Int`) avoids this
when the right-hand side allows it.

```haskell
type Pair a = (a, a)

>>> Nothing :: Maybe Pair
error: Expecting one more argument to 'Pair'
```

Synonyms cannot be recursive, and a synonym cannot be given class instances
of its own because an instance for the synonym would be an instance for the
type it stands for.

see: newtype, data

## Records

@syntax record
data T = C { f1 :: t1, f2, f3 :: t2, ... }

Declares a constructor with named fields, and a selector function for each field.

A record constructor is still an ordinary constructor, and it can be applied
positionally or matched positionally as well as by field name. Fields with
the same type can share one signature, as in `w, h :: Double`.

```haskell
data Person = Person { name :: String, age :: Int }
  deriving (Show, Eq)

>>> Person "Ann" 30
Person {name = "Ann", age = 30}
>>> :t age
age :: Person -> Int
>>> age (Person "Ann" 30)
30
```

A type may have several record constructors, and a field may appear in more
than one of them if it has the same type in each. Two different types in the
same module cannot use the same field name, because both would define the
same selector function. The [[ext-records-deriving:DuplicateRecordFields]]
extension lifts that restriction, and
[[ext-records-deriving:OverloadedRecordDot]] adds `person.name` syntax.

see: record-construction, field-selector, record-pattern, record-update

@syntax record-construction
C { f1 = e1, f2 = e2, ... }

Builds a value of a record constructor by naming each field, in any order.

```haskell
data Person = Person { name :: String, age :: Int }
  deriving Show

>>> Person { age = 30, name = "Ann" }
Person {name = "Ann", age = 30}
```

Fields left out of the braces are filled with an error thunk. GHC warns
about this with `-Wmissing-fields`, which is on by default, and the program
throws "Missing field in record construction" only if the field is read.
A strict field (`!t`) cannot be left out, and the omission is a compile
error.

Record syntax binds tighter than function application, so
`Just Person { name = "x", age = 1 }` parses as
`Just (Person { name = "x", age = 1 })`.

see: record, record-update, ext-records-deriving:RecordWildCards

@syntax field-selector
f :: T -> t

Returns the value of a named field, using the function generated for each record field.

Every field name becomes a top-level function of the same name. On a type
with several constructors, a selector for a field that only some
constructors have is partial and throws for the others.

```haskell
data Shape
  = Circle { radius :: Double }
  | Rect { width, height :: Double }
  deriving Show

>>> radius (Circle 2)
2.0
>>> map width [Rect 1 2, Rect 3 4]
[1.0,3.0]
>>> radius (Rect 1 2)
*** Exception: No match in record selector radius
```

Because selectors are top-level functions, a field name cannot also be used
as the name of a local variable without shadowing it, and GHC's
`-Wname-shadowing` warning will point this out. The
[[ext-records-deriving:NoFieldSelectors]] extension stops the functions from
being generated while keeping the field names for construction, patterns and
updates.

see: record, record-pattern

@syntax record-pattern
C { f1 = p1, ... }

Matches a record constructor and binds or tests only the named fields.

Fields that are not mentioned are ignored, and `C {}` matches any value
built with `C`, whether or not `C` has fields. That last form is the usual
way to test for a constructor without counting its fields.

```haskell
data Person = Person { name :: String, age :: Int }

greet :: Person -> String
greet Person { name = n } = "Hello, " ++ n

adult :: Person -> Bool
adult Person { age = a } = a >= 18

isJustish :: Maybe a -> Bool
isJustish Just {} = True
isJustish _ = False

>>> greet (Person "Ann" 30)
"Hello, Ann"
>>> adult Person { name = "Bo", age = 9 }
False
>>> isJustish (Just 'x')
True
```

[[ext-records-deriving:NamedFieldPuns]] shortens `Person { name = name }` to
`Person { name }`, and [[ext-records-deriving:RecordWildCards]] binds every
field with `Person {..}`.

see: record, patterns:

@syntax record-update
e { f1 = e1, f2 = e2, ... }

Returns a copy of a record value with the named fields replaced.

The original value is not changed. Fields that are not named are shared
with the original. The expression before the braces can be any expression
of the record type, and the update binds tighter than function application.

```haskell
data Person = Person { name :: String, age :: Int }
  deriving Show

>>> let p = Person { name = "Ann", age = 30 }
>>> p { age = 31 }
Person {name = "Ann", age = 31}
>>> p { name = "Bo", age = 1 }
Person {name = "Bo", age = 1}
>>> p
Person {name = "Ann", age = 30}
>>> map (\q -> q { age = 0 }) [p]
[Person {name = "Ann", age = 0}]
```

On a type with several constructors, an update fails at runtime if the value
was built with a constructor that lacks one of the fields. GHC 9.6 warns
about such updates only with `-Wincomplete-record-updates`, which is not part
of `-Wall`.

Updating a field inside a nested record means writing one update per level,
as in `p { address = (address p) { city = "Oslo" } }`. Code that does this a
lot usually uses a lens library.

see: record, record-construction

## Deriving

@syntax deriving
data T = ... deriving (C1, C2, ...)

Asks the compiler to generate instances of the listed classes for a `data` or `newtype` declaration.

The clause goes after the constructors. A single class needs no
parentheses, and a declaration may have several clauses, which matters when
they use different [[classes:deriving-strategies|deriving strategies]].
The classes that can be derived without any extension are listed below.

| class | derived behaviour |
|---|---|
| `Eq` | structural equality, constructor and then fields left to right |
| `Ord` | constructors ordered by their position in the declaration, then fields compared lexicographically |
| `Show` | Haskell source syntax, with parentheses and record braces where needed |
| `Read` | parses the format `Show` produces |
| `Enum` | only for types whose constructors have no fields; numbers them from 0 |
| `Bounded` | first and last constructor, or `minBound`/`maxBound` of every field for a single constructor |
| `Ix` | array indexing, for enumerations and single-constructor products |

The GHC2021 language, which GHC 9.6 uses by default, also allows `Functor`,
`Foldable`, `Traversable`, `Generic`, `Data` and `Lift`, and derives any
class for a newtype through [[classes:deriving-newtype]].

```haskell
data Color = Red | Green | Blue
  deriving (Show, Read, Eq, Ord, Enum, Bounded)

data Tree a = Leaf | Node (Tree a) a (Tree a)
  deriving (Show, Functor, Foldable)

>>> [minBound .. maxBound :: Color]
[Red,Green,Blue]
>>> (read "Blue" :: Color) > Green
True
>>> succ Red
Green
>>> fmap (* 10) (Node Leaf 1 (Node Leaf 2 Leaf))
Node Leaf 10 (Node Leaf 20 Leaf)
>>> sum (Node Leaf 1 (Node Leaf 2 Leaf))
3
```

A derived instance places the same class constraint on each type parameter,
so the derived `Show (Tree a)` requires `Show a`. If a field's type has no
instance of the class, deriving fails with a compile error.

```haskell
>>> data F = F (Int -> Int) deriving Show
error: No instance for (Show (Int -> Int))
```

Instances can also be derived separately from the declaration with
[[classes:standalone-deriving]], and the full set of options is on
[[classes:]] and [[ext-records-deriving:]].

see: classes:deriving-strategies, classes:standalone-deriving, classes:instance

## Other forms

@syntax empty-data
data T

Declares a type with no constructors, which therefore has no values other than bottom.

Empty types mark impossible cases and serve as type-level tags in phantom
types. `Data.Void` provides the standard empty type, `Void`, and the
function `absurd :: Void -> a`. An empty type can derive `Show`, `Eq` and
`Ord` (see [[ext-records-deriving:EmptyDataDeriving]]), and a `case` on it
needs no alternatives with [[ext-syntax:EmptyCase]].

```haskell
data Never
  deriving Show

data Meters
data Feet

newtype Length u = Length Double
  deriving Show

addLen :: Length u -> Length u -> Length u
addLen (Length a) (Length b) = Length (a + b)

>>> addLen (Length 1 :: Length Meters) (Length 2)
Length 3.0
>>> addLen (Length 1 :: Length Meters) (Length 2 :: Length Feet)
error: Couldn't match type 'Feet' with 'Meters'
```

see: data, data-proxy-void:Void

@syntax existential
data T = forall a. C a => K a

Declares a constructor whose field type is hidden, keeping only the class constraints the constructor captured.

The type variable after `forall` is not a parameter of `T`, so values with
different field types share one type. Code that matches on `K x` can use `x`
only through the constraint `C a`. This is how heterogeneous collections are
written, and it plays the role of an interface object in other languages.
The `ExistentialQuantification` extension is part of GHC2021.

```haskell
data Showable = forall a. Show a => MkShowable a

instance Show Showable where
  show (MkShowable a) = show a

>>> [MkShowable 1, MkShowable "two", MkShowable True]
[1,"two",True]
```

Derived instances are not available for existential constructors, and a
field selector cannot return the hidden type. In most programs a record of
functions or a plain sum type is simpler than an existential, so reach for
one only when the set of types is open. The details are on
[[ext-types:ExistentialQuantification]].

see: gadt, ext-types:ExistentialQuantification

@syntax gadt
data T a where
    C1 :: t1 -> T a
    C2 :: t2 -> T Int

Declares a type by giving the full signature of each constructor, which lets a constructor fix the type's parameters.

The `GADTSyntax` extension is part of GHC2021, so any `data` declaration can
be written in this form. When every constructor returns `T a`, the meaning
is the same as the ordinary syntax. A constructor that returns a more
specific type such as `T Int` makes the type a *generalised algebraic data
type*, and matching on that constructor tells the type checker what `a` is
in that branch. Pattern matching on such a type needs the
[[ext-types:GADTs]] extension, which GHC2021 does not include.

```haskell
{-# LANGUAGE GADTs #-}

data Expr a where
  IntE  :: Int -> Expr Int
  BoolE :: Bool -> Expr Bool
  Add   :: Expr Int -> Expr Int -> Expr Int
  If    :: Expr Bool -> Expr a -> Expr a -> Expr a

eval :: Expr a -> a
eval (IntE n) = n
eval (BoolE b) = b
eval (Add a b) = eval a + eval b
eval (If c t e) = if eval c then eval t else eval e

>>> eval (If (BoolE True) (Add (IntE 1) (IntE 2)) (IntE 0))
3
>>> :t Add
Add :: Expr Int -> Expr Int -> Expr Int
>>> Add (IntE 1) (BoolE False)
error: Couldn't match type 'Bool' with 'Int'
```

see: existential, ext-types:GADTs
