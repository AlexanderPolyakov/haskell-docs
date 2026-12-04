---
title: Type Classes
summary: How type classes work, how instances are chosen, defaulting, deriving, and the standard class hierarchy.
group: Concepts
order: 1
links: classes, types, ext-records-deriving
---

A *type class* declares a set of operations that a type can support, and an
*instance* supplies those operations for one particular type. A function that
works for any type with the operations states this as a *constraint* in its
signature. `Eq`, `Show`, `Num`, `Functor` and `Monad` are all classes, and most
of the overloading in Haskell goes through them.

Classes resemble interfaces in Java or traits in Rust, and the comparison with
Rust traits is the closer one. Instances are declared separately from the type,
so you can give an existing type an instance of a new class. Dispatch is
resolved from types at compile time rather than from a value's runtime tag, so
a method can be overloaded on its return type as well as on its arguments.

```haskell
>>> :t (==)
(==) :: Eq a => a -> a -> Bool
>>> 'a' == 'b'
False
>>> [1, 2] == [1, 2]
True
>>> read "42" :: Int
42
>>> read "42" :: Double
42.0
```

The last two lines call the same function with the same argument. The type
annotation picks the `Read` instance, and the instance decides how to parse
the string. A language with method dispatch on the receiver cannot express
this, because there is no receiver.

## Declaring a class

A `class` declaration names the class, a type variable that stands for the
instance type, and the signatures of the methods. Methods may have default
definitions, which an instance can override.

```haskell
class Shape a where
  area :: a -> Double
  name :: a -> String
  name _ = "shape"

data Circle = Circle Double
data Rect = Rect Double Double

instance Shape Circle where
  area (Circle r) = pi * r * r
  name _ = "circle"

instance Shape Rect where
  area (Rect w h) = w * h

>>> area (Rect 2 3)
6.0
>>> name (Circle 1)
"circle"
>>> name (Rect 1 1)
"shape"
```

If an instance leaves out a method that has no default, GHC warns at compile
time and the missing method throws an exception when it is called. Classes in
`base` use a `MINIMAL` pragma to say which methods are enough. For example,
`Eq` needs either `==` or `/=`, because each has a default written in terms of
the other. `:info` in GHCi prints the class, its `MINIMAL` set and the
instances in scope:

```haskell
>>> :info Semigroup
...
```

Class methods are ordinary functions once declared. They are exported and
imported like other names, and they can be passed to higher-order functions.

```haskell
>>> map show [1, 2, 3]
["1","2","3"]
>>> :t show
show :: Show a => a -> String
```

The syntax for classes, superclasses, default methods and `MINIMAL` is
described in detail on [[classes:]].

## Constraints

A signature such as `Ord a => [a] -> [a]` says that the function works for
every type `a` that has an `Ord` instance. The part before `=>` is the
*context*. A function may have several constraints, written as a tuple.

```haskell
describe :: (Show a, Ord a) => a -> a -> String
describe x y
  | x < y = show x ++ " < " ++ show y
  | otherwise = show x ++ " >= " ++ show y

>>> describe 3 5
"3 < 5"
>>> describe "pear" "apple"
"\"pear\" >= \"apple\""
```

GHC infers constraints for definitions without signatures, and it reports an
error when a function uses a method without the constraint that provides it.
This happens even if every type you plan to call it with has the instance,
because the check is done once, on the polymorphic definition.

```haskell
>>> :{
>>> bad :: a -> String
>>> bad x = show x
>>> :}
error: No instance for (Show a) arising from a use of 'show'
```

A missing instance at a call site is also a compile-time error. Functions
have no `Show` instance, so they cannot be printed:

```haskell
>>> show id
error: No instance for (Show (a0 -> a0))
```

### Instances with constraints

An instance for a type with parameters usually needs instances for the
parameters. The instance for lists of `a` can compare lists only if it can
compare elements, and its head says so with a context:

```haskell
data Pair a = Pair a a

instance Show a => Show (Pair a) where
  show (Pair x y) = "<" ++ show x ++ "," ++ show y ++ ">"

>>> Pair 1 2
<1,2>
>>> Pair (Pair 'a' 'b') (Pair 'c' 'd')
<<'a','b'>,<'c','d'>>
```

GHC builds the instance for `Pair (Pair Char)` from the `Pair a` instance and
the `Char` instance. This is how instances for `Maybe [Int]`, `(Int, String)`
or `Map String [Double]` come about without anyone writing them by hand.

### Superclasses

A class can require another class. `class Eq a => Ord a` means that every
`Ord` instance must also have an `Eq` instance, and so a function with an
`Ord a` constraint may use `==` without asking for `Eq a` separately.

```haskell
allEqualOrSorted :: Ord a => [a] -> Bool
allEqualOrSorted xs = and (zipWith (\x y -> x == y || x < y) xs (drop 1 xs))

>>> allEqualOrSorted [1, 1, 2, 5]
True
>>> allEqualOrSorted "ba"
False
```

## Dictionaries

GHC compiles a class to a record of functions, which the implementation
calls a *dictionary*. Each instance becomes a value of that record type, and
each constraint in a signature becomes an extra argument through which the
caller passes the dictionary. The code below writes out by hand roughly what
the compiler generates for a small `Show`-like class.

```haskell
data ShowDict a = ShowDict { showIt :: a -> String }

showDictBool :: ShowDict Bool
showDictBool = ShowDict (\b -> if b then "yes" else "no")

showDictList :: ShowDict a -> ShowDict [a]
showDictList d = ShowDict (\xs -> unwords (map (showIt d) xs))

describeAll :: ShowDict a -> [a] -> String
describeAll d xs = showIt (showDictList d) xs

>>> describeAll showDictBool [True, False]
"yes no"
```

The model explains several properties of classes:

- `showDictList` is a function from dictionaries to dictionaries, which is
  what an instance with a context such as `Show a => Show [a]` compiles to.
- The dictionary is chosen from the types at the call site, and the values
  themselves carry no class information. This is why a method like `read` or
  `mempty` can be overloaded on its result.
- A polymorphic function with a constraint costs an extra argument and an
  indirect call. GHC specializes and inlines most of these away when the type
  is known, and `{-# SPECIALIZE #-}` and `{-# INLINABLE #-}` (see
  [[pragmas:]]) help when it does not.
- Because a dictionary is found by type alone, two instances of one class for
  one type would make the choice ambiguous. This leads to the coherence rules
  below.

## Return-type polymorphism and ambiguity

A method whose class variable appears only in the result type is chosen by
the type the context expects. `mempty`, `minBound`, `read`, `fromInteger` and
`pure` all work this way.

```haskell
>>> mempty :: String
""
>>> minBound :: Int
-9223372036854775808
>>> (maxBound :: Char) > 'z'
True
>>> pure 1 :: [Int]
[1]
>>> pure 1 :: Maybe Int
Just 1
```

If nothing determines the type, the constraint is *ambiguous*. The classic
case is `show . read`, where the intermediate type is never mentioned. In a
compiled module GHC rejects this definition with an "Ambiguous type variable"
error. GHCi accepts it, because its extended defaulting rules (described in
the next section) pick the unit type `()`, and the result surprises anyone
who expected a number:

```haskell
roundTrip :: String -> String
roundTrip s = show (read s)

>>> roundTrip "()"
"()"
>>> putStrLn (roundTrip "5")
*** Exception: Prelude.read: no parse
```

A type annotation on the inner expression, or `TypeApplications` syntax,
fixes it. `GHC2021` enables `TypeApplications`, so `read @Int` works in GHC
9.6 without a pragma.

```haskell
roundTrip :: String -> String
roundTrip s = show (read @Int s)

>>> roundTrip "007"
"7"
>>> read @Double "2.5"
2.5
```

## Defaulting

Numeric literals are overloaded. `3` means `fromInteger 3`, and its type is
`Num a => a`, so the same literal can be an `Int`, a `Double` or any other
`Num` type.

```haskell
>>> :t 3
3 :: Num a => a
>>> :t 3.5
3.5 :: Fractional a => a
>>> 3 / 2
1.5
>>> length [1, 2, 3] * 2
6
```

When a numeric type variable is ambiguous and all its constraints are
standard classes, GHC picks a type from a *default list* rather than
rejecting the program. The list is `(Integer, Double)`, which means a
constraint is resolved to `Integer` if that satisfies it and to `Double`
otherwise. This is why `2 ^ 70` prints the exact value and does not
overflow:

```haskell
>>> 2 ^ 70
1180591620717411303424
>>> 2 ^ 70 :: Int
0
>>> sqrt 2
1.4142135623730951
```

GHCi has extended defaulting rules, which also default to `()` and apply to
non-numeric classes such as `Show` and `Eq`. Expressions that work in GHCi
can therefore fail to compile in a module:

```haskell
>>> show []
"[]"
>>> mempty == []
True
```

In a compiled module, `show []` is an ambiguity error. Compile with `-Wall`
to get `-Wtype-defaults` warnings, which show where defaulting happened. A
module can change its own default list with a `default` declaration, such as
`default (Int)`. The rules are given in full on [[types:]].

## Deriving

GHC can write instances for some classes from the shape of a data type. Add
a `deriving` clause after the declaration:

```haskell
data Suit = Clubs | Diamonds | Hearts | Spades
  deriving (Show, Read, Eq, Ord, Enum, Bounded)

data Card = Card { rank :: Int, suit :: Suit }
  deriving (Show, Eq, Ord)

>>> [minBound .. maxBound] :: [Suit]
[Clubs,Diamonds,Hearts,Spades]
>>> succ Hearts
Spades
>>> Card 10 Hearts < Card 10 Spades
True
>>> read "Diamonds" :: Suit
Diamonds
>>> Card { rank = 3, suit = Clubs }
Card {rank = 3, suit = Clubs}
```

The derived instances follow fixed rules:

| class | derived behaviour |
|---|---|
| `Eq` | Values are equal when they use the same constructor and all fields are equal. |
| `Ord` | Constructors compare in declaration order, then fields from left to right. |
| `Show` | Prints Haskell syntax for the value, with record syntax if the type uses records. |
| `Read` | Parses the syntax that the derived `Show` produces. |
| `Enum` | Numbers the constructors from 0. It is only for types whose constructors have no fields. |
| `Bounded` | Uses the first and last constructors, or applies `minBound` and `maxBound` to every field of a single-constructor type. |
| `Functor`, `Foldable`, `Traversable` | Maps or folds over the fields of the last type parameter. |
| `Generic` | Produces a generic representation that libraries use to write instances for you. |

The derived `Ord` uses declaration order, so reordering the constructors of a
type changes how its values sort. All of these work with the `GHC2021`
defaults. Deriving strategies (`stock`, `newtype`, `anyclass` and `via`) and
the extensions behind them are covered on [[ext-records-deriving:]].

```haskell
data Tree a = Leaf | Node (Tree a) a (Tree a)
  deriving (Show, Functor, Foldable)

>>> fmap (* 10) (Node Leaf 1 (Node Leaf 2 Leaf))
Node Leaf 10 (Node Leaf 20 Leaf)
>>> sum (Node Leaf 1 (Node Leaf 2 Leaf))
3
```

A `newtype` can reuse the instances of the type it wraps with
`GeneralizedNewtypeDeriving`, which `GHC2021` turns on:

```haskell
newtype Meters = Meters Double
  deriving (Show, Eq, Ord, Num)

>>> Meters 3 + Meters 4.5
Meters 7.5
```

## Coherence and orphan instances

For any class and type there may be at most one instance in a whole
program. This property is called *coherence*, and it lets a library assume
that, for example, the `Ord` instance used to build a `Map` is the same one
used to look keys up in it. GHC reports an error when two instances in
scope match the same constraint, and it also rejects duplicate instances in
one module.

As a result, an instance cannot be scoped or chosen locally. Every import
brings all the instances of the imported module into scope, and an `import`
list cannot exclude them. If you need a second ordering for a type, wrap the
type in a `newtype` and give the wrapper its own instance. `base` does this
with `Down` for reversed ordering, and with `Sum` and `Product` for the two
monoids on numbers:

```haskell
import Data.Ord (Down (..), comparing)
import Data.List (sortBy, sortOn)
import Data.Monoid (Sum (..), Product (..))

>>> sortOn Down [3, 1, 2]
[3,2,1]
>>> getSum (foldMap Sum [1, 2, 3, 4])
10
>>> getProduct (foldMap Product [1, 2, 3, 4])
24
```

An *orphan instance* is an instance defined in a module that declares
neither the class nor the type. Orphans are legal, but GHC warns about them
under `-Wall` (`-Worphans`), because two libraries can each define the same
orphan and then cannot be used together. The usual rule is to put an
instance either next to the class or next to the type. When neither module
is yours, a `newtype` wrapper avoids the orphan.

```haskell no-test
module App.Json where

import Data.Time (Day)
import SomeJsonLibrary (ToJSON (..))

-- Orphan: this module defines neither ToJSON nor Day.
instance ToJSON Day where
  toJSON = ...
```

## The standard class hierarchy

The table lists the classes from the Prelude and `base` that most code uses,
with their superclasses and the main methods. A class's superclasses must
have instances before the class itself can.

| class | superclasses | main methods | page |
|---|---|---|---|
| `Eq` | | `==`, `/=` | [[data-ord:]] |
| `Ord` | `Eq` | `compare`, `<`, `<=`, `max`, `min` | [[data-ord:]] |
| `Show` | | `show`, `showsPrec` | [[text-show:]] |
| `Read` | | `readsPrec`, `readPrec` | [[text-read:]] |
| `Enum` | | `succ`, `pred`, `toEnum`, `fromEnum`, `enumFromTo` | [[prelude-core:]] |
| `Bounded` | | `minBound`, `maxBound` | [[prelude-core:]] |
| `Num` | | `+`, `-`, `*`, `negate`, `abs`, `signum`, `fromInteger` | [[numeric:]] |
| `Real` | `Num`, `Ord` | `toRational` | [[numeric:]] |
| `Integral` | `Real`, `Enum` | `div`, `mod`, `quot`, `rem`, `toInteger` | [[numeric:]] |
| `Fractional` | `Num` | `/`, `recip`, `fromRational` | [[numeric:]] |
| `Floating` | `Fractional` | `pi`, `exp`, `log`, `sqrt`, `sin`, `**` | [[numeric:]] |
| `RealFrac` | `Real`, `Fractional` | `truncate`, `round`, `floor`, `ceiling` | [[numeric:]] |
| `RealFloat` | `RealFrac`, `Floating` | `isNaN`, `isInfinite`, `floatDigits` | [[numeric:]] |
| `Semigroup` | | `<>`, `sconcat`, `stimes` | [[data-semigroup:]] |
| `Monoid` | `Semigroup` | `mempty`, `mconcat` | [[data-monoid:]] |
| `Functor` | | `fmap`, `<$` | [[data-functor:]] |
| `Applicative` | `Functor` | `pure`, `<*>`, `liftA2`, `*>`, `<*` | [[control-applicative:]] |
| `Alternative` | `Applicative` | `empty`, `<|>`, `some`, `many` | [[control-applicative:]] |
| `Monad` | `Applicative` | `>>=`, `>>`, `return` | [[control-monad:]] |
| `MonadFail` | `Monad` | `fail` | [[control-monad:]] |
| `MonadPlus` | `Alternative`, `Monad` | `mzero`, `mplus` | [[control-monad:]] |
| `Foldable` | | `foldr`, `foldMap`, `foldl'`, `length`, `null`, `elem`, `sum` | [[data-foldable:]] |
| `Traversable` | `Functor`, `Foldable` | `traverse`, `sequenceA`, `mapM`, `sequence` | [[data-traversable:]] |

The numeric classes form a lattice. `Int` and `Integer` are instances of
`Integral`, while `Double` and `Float` are instances of `RealFloat`, which is
why `fromIntegral` and `realToFrac` exist to convert between the two
branches.

```haskell
>>> :t fromIntegral
fromIntegral :: (Integral a, Num b) => a -> b
>>> fromIntegral (length "abc") / 2
1.5
>>> length "abc" / 2
error: No instance for (Fractional Int)
```

`Functor`, `Applicative`, `Monad`, `Foldable` and `Traversable` are classes
of type constructors such as `Maybe` and `[]` rather than of types such as
`Int`. They are described on [[monads:]].
