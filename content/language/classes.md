---
title: Classes and Instances
summary: Class and instance declarations, superclasses, default methods, deriving strategies and instance resolution.
group: Types
order: 2
links: data-types, pragmas, types
---

A *type class* declares a set of operations, and an *instance* supplies
those operations for a particular type. Functions that use the operations
on a type variable carry a constraint such as `Show a =>` in their type,
and the compiler picks the instance from the type at each call site. Type
classes fill the role of interfaces in Java or Go and traits in Rust, with
the difference that an instance can be declared separately from both the
class and the type.

```haskell
class Shape a where
  area :: a -> Double
  name :: a -> String
  name _ = "shape"

data Square = Square Double
data Circle = Circle Double

instance Shape Square where
  area (Square s) = s * s
  name _ = "square"

instance Shape Circle where
  area (Circle r) = pi * r * r

describe :: Shape a => a -> String
describe x = name x ++ " of area " ++ show (area x)

>>> describe (Square 2)
"square of area 4.0"
>>> describe (Circle 1)
"shape of area 3.141592653589793"
```

Instances are chosen by type at compile time. A class method is not a
method on an object, and there is no subtyping between types that share a
class. A list holds elements of one type, so `[Square 1, Circle 1]` is a
type error. Class dispatch can also happen on the result type, which is how
`read` and `mempty` work, and that has no counterpart in most
object-oriented languages.

For each class and type there can be at most one instance in the whole
program. That property, called *coherence*, is what lets the compiler pick
instances without the programmer naming them, and it is the reason for the
rules about [[overlapping-instances]] and [[orphan-instance|orphan instances]]
below. When you need a second behaviour for the same type, the convention
is to wrap the type in a [[data-types:newtype]] and give the newtype its own
instance, as `Sum` and `Product` do for numbers.

The [[type-classes:]] guide explains how to design with classes. This page
covers the declarations.

## Declarations

@syntax class
class C a where
    m1 :: t1
    m2 :: t2

Declares a type class `C` over the type variable *a*, with the listed method signatures.

Each method becomes an ordinary top-level function whose type gains the
constraint `C a`. The class variable may stand for a type constructor
rather than a type, as in `Functor f`, in which case the method signatures
apply it to arguments (`f a`). A class can also have no methods at all and
serve as a constraint on its own.

```haskell
class Container f where
  empty :: f a
  insert :: a -> f a -> f a
  toL :: f a -> [a]

newtype Stack a = Stack [a]

instance Container Stack where
  empty = Stack []
  insert x (Stack xs) = Stack (x : xs)
  toL (Stack xs) = xs

>>> :t insert
insert :: Container f => a -> f a -> f a
>>> toL (insert 1 (insert 2 empty) :: Stack Int)
[1,2]
```

A method signature may add constraints on other type variables
(`elem :: Eq a => a -> t a -> Bool` in `Foldable`). Classes over several
type variables need [[ext-types:MultiParamTypeClasses]], which is part of
GHC2021. A class may also declare associated types and data families with
[[ext-types:TypeFamilies]].

see: instance, superclass, default-method

@syntax superclass
class (S1 a, S2 a) => C a where ...

Requires every instance of `C` to also have instances of the listed superclasses.

The context before `=>` is the class's *superclasses*. A constraint `C a`
implies `S1 a`, so a function with the constraint `Ord a` can use `==`
without also asking for `Eq a`. Declaring an instance of `C` for a type that
lacks a superclass instance is a compile error.

```haskell
class Show a => Pretty a where
  pretty :: a -> String
  pretty x = "<" ++ show x ++ ">"

instance Pretty Bool

data Z = Z

>>> pretty True
"<True>"
>>> instance Pretty Z
error: No instance for 'Show Z' arising from the superclasses of an instance declaration
```

The standard numeric and monad classes form hierarchies through
superclasses. `Ord` has superclass `Eq`, `Monad` has `Applicative`, which has
`Functor`, and `Integral` has `Real` and `Enum`. A superclass is not a parent
class in the object-oriented sense. The instances are separate declarations,
and an instance of the subclass cannot override the superclass's methods.

see: class, instance

@syntax default-method
class C a where
    m :: t
    m = e

Gives a class method a definition that instances use when they do not define the method themselves.

The default is written inside the class, after the method's signature, and
it may call other methods of the class. Many standard classes define each
method in terms of the others. `Eq` defines `/=` from `==` and `==` from
`/=`, so an instance has to supply at least one of them.

```haskell
class Size a where
  size :: a -> Int
  isEmpty :: a -> Bool
  isEmpty x = size x == 0

instance Size [b] where
  size = length

>>> isEmpty ""
True
>>> isEmpty [()]
False
```

An instance that omits a method with no default compiles with a
`-Wmissing-methods` warning, and calling that method throws
"No instance nor default method" at runtime. A
[[pragmas:MINIMAL]] pragma in the class states which sets of methods are
enough, so GHC can warn about an incomplete instance even when every method
has a default.

```haskell
class Shape a where
  area :: a -> Double

>>> :set -Werror=missing-methods
>>> instance Shape Int
error: No explicit implementation for 'area'
>>> :set -Wwarn=missing-methods
```

A default method has the same type as the method. When the default needs an
extra constraint (for example, a `Generic` instance), use
[[ext-types:DefaultSignatures]].

see: class, pragmas:MINIMAL, ext-types:DefaultSignatures

@syntax instance
instance (ctx) => C (T a1 ... an) where
    m1 = e1

Declares that the type `T a1 ... an` belongs to class `C`, and defines the class's methods for it.

The method definitions are ordinary equations and may use pattern matching
and guards. Their types come from the class, so they need no signatures
(signatures are allowed with [[ext-types:InstanceSigs]], which GHC2021
enables). The optional context states what the instance needs from the type
arguments. The instances below show and compare a `Pair` when its elements
can be shown and compared.

```haskell
data Pair a = Pair a a

instance Show a => Show (Pair a) where
  show (Pair x y) = "<" ++ show x ++ "," ++ show y ++ ">"

instance Eq a => Eq (Pair a) where
  Pair a b == Pair c d = a == c && b == d

>>> Pair 1 2
<1,2>
>>> Pair 'a' 'b' == Pair 'a' 'b'
True
>>> Pair id id == Pair id id
error: No instance for (Eq (a0 -> a0))
```

Haskell 2010 requires the instance head to be a type constructor applied to
distinct type variables. GHC2021 enables
[[ext-types:FlexibleInstances]] and `TypeSynonymInstances`, so heads like
`Pretty String` or `C (Maybe Int)` are accepted. A class can have only one
instance per type, and an instance for `Maybe a` and one for `Maybe Int`
overlap. See [[overlapping-instances]].

Instances have no names, and you cannot import or hide them individually.
Every instance in a module that is imported, directly or indirectly, is in
scope (see [[instance-visibility]]).

see: class, deriving-strategies, overlapping-instances, data-types:deriving

## Instance resolution

@syntax overlapping-instances
instance {-# OVERLAPPING #-} C (T Int) where ...

Allows two instances whose heads both match a type, with the more specific instance taking precedence.

Instance heads are matched against the type without looking at the
instance contexts. If two heads match a type, GHC reports an error at the
use site, even if one of the contexts could not be satisfied. The
`OVERLAPPING`, `OVERLAPPABLE` and `OVERLAPS` pragmas on the instances (see
[[pragmas:OVERLAPPING]]) permit the overlap, and GHC then picks the instance
whose head is strictly more specific.

```haskell
class Describe a where
  describe :: a -> String

instance {-# OVERLAPPABLE #-} Show a => Describe [a] where
  describe xs = "a list of " ++ show (length xs)

instance {-# OVERLAPPING #-} Describe [Char] where
  describe s = "the string " ++ s

>>> describe [True, False]
"a list of 2"
>>> describe "hi"
"the string hi"
```

Without the pragmas, the same two instances are accepted but every use at a
type that both match is rejected.

```haskell
class Describe a where
  describe :: a -> String

instance Show a => Describe [a] where
  describe xs = "a list of " ++ show (length xs)

instance Describe [Char] where
  describe s = "the string " ++ s

>>> describe "hi"
error: Overlapping instances for Describe String
>>> describe [True]
"a list of 1"
```

Overlap makes polymorphic code harder to write. In a function on `[a]`,
GHC cannot know which of the two instances will apply, so it rejects a call
to `describe` unless the function's own signature carries the constraint
`Describe [a]`, which passes the choice on to the caller.

```haskell
class Describe a where
  describe :: a -> String

instance {-# OVERLAPPABLE #-} Show a => Describe [a] where
  describe xs = "a list of " ++ show (length xs)

instance {-# OVERLAPPING #-} Describe [Char] where
  describe s = "the string " ++ s

viaCaller :: Describe [a] => [a] -> String
viaCaller = describe

>>> viaCaller "hi"
"the string hi"
>>> generic :: Show a => [a] -> String; generic = describe
error: Overlapping instances for Describe [a]
```

A newtype or a separate class is usually a better solution than overlap.
The older `OverlappingInstances` and `IncoherentInstances` extensions are
deprecated in favour of the per-instance pragmas.

see: instance, pragmas:OVERLAPPING

@syntax orphan-instance
instance C T where ...   -- in a module that defines neither C nor T

Declares an instance in a module that defines neither the class nor the type, which GHC calls an orphan.

GHC loads the interface of every module that contains an orphan instance
whenever the instance might be needed, which costs compile time. Orphans
also break the single-instance rule easily, because two libraries can each
define the same orphan, and a program that imports both fails to compile
with a duplicate instance error. `-Wall` turns on `-Worphans`, which warns
about every orphan.

```haskell no-test
module Text.Json.Instances where

import Data.Time (Day)        -- type from the time package
import Text.Json (ToJson (..)) -- class from another package

-- An orphan: this module defines neither ToJson nor Day.
instance ToJson Day where
  toJson = toJson . show
```

The usual fixes are to define the instance in the module of the class or of
the type, or to wrap the type in a newtype that your module owns. Orphans
are accepted practice in applications and in dedicated instance packages
(for example, a `*-instances` package that connects two libraries). GHCi
sessions declare instances freely, and those are not reported as orphans.

see: instance, instance-visibility

## Deriving strategies

@syntax deriving-strategies
deriving stock (C1, ...)
deriving newtype (C2, ...)
deriving anyclass (C3, ...)
deriving (C4, ...) via V

Selects how GHC generates a derived instance, by writing the strategy keyword after `deriving`.

GHC knows four ways to derive an instance, listed in the table below. The
`stock`, `newtype` and `anyclass` keywords need the
[[ext-records-deriving:DerivingStrategies]] extension, which GHC2021 does
not include, and `via` needs [[ext-records-deriving:DerivingVia]].

| strategy | generated instance | extension |
|---|---|---|
| `stock` | the compiler's built-in code for `Eq`, `Ord`, `Show`, `Read`, `Enum`, `Bounded`, `Ix`, `Functor`, `Foldable`, `Traversable`, `Generic`, `Data`, `Lift` | the class's `Derive*` extension where needed |
| `newtype` | the instance of the wrapped type, reused through `coerce` | `GeneralizedNewtypeDeriving` (in GHC2021) |
| `anyclass` | an empty instance that uses the class's default methods | `DeriveAnyClass` |
| `via` | the instance of another type with the same representation | `DerivingVia` |

A declaration may carry several `deriving` clauses with different
strategies. When a clause has no keyword, GHC picks one. It uses `stock` for
the classes it can derive that way, `newtype` for other classes on a
newtype (if `GeneralizedNewtypeDeriving` is on), and `anyclass` if
`DeriveAnyClass` is on. When both `DeriveAnyClass` and newtype deriving
apply, GHC warns and defaults to `anyclass`, which is a reason to write the
strategy explicitly.

```haskell
{-# LANGUAGE DerivingStrategies, DerivingVia #-}
import Data.Monoid (Sum (..))

newtype Score = Score Int
  deriving stock Show
  deriving newtype (Eq, Ord, Num)
  deriving (Semigroup, Monoid) via Sum Int

>>> Score 3 + Score 4
Score 7
>>> Score 3 <> Score 4 <> mempty
Score 7
>>> Score 1 < Score 2
True
```

see: deriving-stock, deriving-newtype, deriving-anyclass, deriving-via, standalone-deriving

@syntax deriving-stock
deriving stock (C1, C2, ...)

Derives instances with the code generators built into GHC for the standard classes.

This is the strategy behind a plain [[data-types:deriving]] clause on a
`data` type. On a newtype it matters, because the stock and newtype
strategies produce different `Show` and `Read` instances. Stock `Show`
prints the constructor, while newtype `Show` prints the wrapped value as if
the wrapper were not there.

```haskell
{-# LANGUAGE DerivingStrategies #-}

newtype Age = Age Int
  deriving stock Show

newtype Count = Count Int
  deriving newtype Show

>>> Age 3
Age 3
>>> Count 3
3
```

see: deriving-strategies, data-types:deriving

@syntax deriving-newtype
deriving newtype (C1, C2, ...)

Derives an instance for a newtype by reusing the instance of the type it wraps.

Because a newtype has the same representation as its field, GHC can reuse
the field type's dictionary unchanged. This works for any class, including
`Num`, `Monad` and user-defined classes, which stock deriving cannot
handle. The extension `GeneralizedNewtypeDeriving` (also spelled
`GeneralisedNewtypeDeriving`) is part of GHC2021, so the strategy is used
without a keyword for classes that have no stock deriving.

```haskell
newtype Meters = Meters Double
  deriving (Show, Eq, Ord, Num, Fractional)

>>> Meters 1.5 + Meters 2
Meters 3.5
>>> Meters 10 / 4
Meters 2.5
```

The derived instance is the field type's instance, with all of its
behaviour. If `Meters` should not support multiplication, which `Num`
includes, write the instance by hand. A frequent use is deriving the
`Functor`, `Applicative` and `Monad` instances of a newtype around a monad
transformer stack.

see: deriving-strategies, deriving-via, data-types:newtype, ext-records-deriving:GeneralizedNewtypeDeriving

@syntax deriving-anyclass
deriving anyclass (C1, C2, ...)

Derives an empty instance declaration, so every method uses the class's default.

This is the same as writing `instance C T` with no body. It is useful for
classes whose defaults are written generically, usually with
[[ext-types:DefaultSignatures]] and `GHC.Generics`, such as `ToJSON` and
`FromJSON` in the aeson library or `NFData` in [[control-deepseq:]].

```haskell
{-# LANGUAGE DerivingStrategies, DeriveAnyClass #-}

class Describe a where
  describe :: a -> String
  describe _ = "a value"

data Box = Box
  deriving anyclass Describe

>>> describe Box
"a value"
```

If the class has a method without a default, the derived instance compiles
with a missing-method warning, which is the same as for a hand-written empty
instance.

see: deriving-strategies, ext-records-deriving:DeriveAnyClass

@syntax deriving-via
deriving (C1, C2, ...) via V

Derives instances for a type by reusing the instances of another type `V` that has the same runtime representation.

`V` is usually a newtype around the type's field, chosen for the instances
it carries. GHC checks that the two types can be converted with `coerce`
and then reuses `V`'s instance. This generalises newtype deriving, which is
the case where `V` is the field type itself. The
[[ext-records-deriving:DerivingVia]] extension is required, and it implies
`DerivingStrategies`.

```haskell
{-# LANGUAGE DerivingVia #-}
import Data.Monoid (Sum (..), Any (..))

newtype Total = Total Int
  deriving Show
  deriving (Semigroup, Monoid) via Sum Int

newtype Seen = Seen Bool
  deriving Show
  deriving (Semigroup, Monoid) via Any

>>> mconcat [Total 1, Total 2, Total 3]
Total 6
>>> mconcat [Seen False, Seen True]
Seen True
>>> mempty :: Seen
Seen False
```

Libraries use this to package an instance once as a newtype with a generic
implementation, so users can derive it for their own types by naming that
newtype in a `via` clause.

see: deriving-strategies, deriving-newtype, ext-records-deriving:DerivingVia

@syntax standalone-deriving
deriving instance (ctx) => C (T a1 ... an)

Derives an instance in a declaration of its own, separate from the type's declaration.

Use it to derive an instance for a type declared in another module, or when
the derived instance needs a context that GHC cannot infer, such as for a
GADT or a type with an unusual parameter. The context and head are written
out in full, as in a hand-written instance. A strategy keyword may follow
`deriving` (`deriving stock instance ...`). The `StandaloneDeriving`
extension is part of GHC2021.

```haskell
data Point = Point Int Int

deriving instance Show Point
deriving instance Eq Point

>>> Point 1 2
Point 1 2
>>> Point 1 2 == Point 1 2
True
```

The type's constructors must be in scope at the declaration. Deriving an
instance for a type from another package that does not export one makes
it an [[orphan-instance]].

see: deriving-strategies, data-types:deriving, ext-records-deriving:StandaloneDeriving
