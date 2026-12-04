---
title: Records and Deriving Extensions
summary: GHC extensions for record syntax, field names and access, and for deriving instances automatically.
group: Extensions
order: 4
links: extensions, ext-syntax, ext-types, data-types, classes
---

Haskell 2010 records have two well-known limitations. Each field name defines
a top-level selector function, so two record types in one module cannot share
a field name, and taking a record apart needs a pattern that names every
field. The record extensions on this page address both. Their current
combination for new code is [[OverloadedRecordDot]] with
[[DuplicateRecordFields]], and often [[NoFieldSelectors]].

The deriving extensions let `deriving` clauses produce instances of more
classes than the six that Haskell 2010 supports (`Eq`, `Ord`, `Enum`,
`Bounded`, `Show` and `Read`), and control how an instance is derived.

```haskell
{-# LANGUAGE DerivingStrategies, DerivingVia, OverloadedRecordDot #-}
import Data.Monoid (Sum(..))

newtype Score = Score Int
  deriving stock (Show)
  deriving newtype (Eq, Ord)
  deriving (Semigroup, Monoid) via (Sum Int)

data Player = Player { name :: String, score :: Score }

>>> let p = Player { name = "ada", score = Score 3 <> Score 4 }
>>> (p.name, p.score)
("ada",Score 7)
>>> mconcat [Score 1, Score 2] > Score 2
True
```

Each entry says whether the extension is part of the `GHC2021` language
edition, which GHCi in GHC 9.6 starts in. See [[extensions:]] for how to
enable extensions, [[data-types:]] for standard record syntax and
[[classes:]] for `deriving` clauses and deriving strategies.

## Record syntax

@ext NamedFieldPuns
{-# LANGUAGE NamedFieldPuns #-}

Allows a field name alone in a record pattern or construction, binding or using a variable of the same name.

In a pattern, `C { field }` means `C { field = field }`, so the field's value
is bound to a variable named after the field, shadowing the selector. In an
expression, `C { field }` builds a record from a variable called `field` in
scope. Puns can be mixed with ordinary `field = pat` entries.

`NamedFieldPuns` is part of `GHC2021`, so the following example needs no
pragma in GHCi.

```haskell
data Point = Point { x :: Int, y :: Int } deriving Show

norm1 :: Point -> Int
norm1 Point { x, y } = abs x + abs y

mirror :: Point -> Point
mirror Point { x, y = y0 } = let y = negate y0 in Point { x, y }

>>> norm1 (Point 3 (-4))
7
>>> mirror (Point 1 2)
Point {x = 1, y = -2}
```

see: RecordWildCards, data-types:

@ext RecordWildCards
{-# LANGUAGE RecordWildCards #-}

Allows `..` in a record pattern or construction, to bind or use every field not mentioned explicitly.

In a pattern, `C {..}` binds each field of `C` to a variable of the same
name. In an expression, `C {..}` fills each field from a variable of the same
name in scope, and fields with no such variable are left out (with a
warning). Fields written before the `..` are handled as usual.

Wildcards are convenient for records with many fields, but the variables
they bind are invisible at the use site, so a reader cannot see where a name
comes from, and adding a field can shadow a variable silently. Many style
guides prefer [[NamedFieldPuns]].

`RecordWildCards` is not part of `GHC2021`. It implies
[[DisambiguateRecordFields]].

```haskell
{-# LANGUAGE RecordWildCards #-}

data Config = Config { host :: String, port :: Int, tls :: Bool } deriving Show

url :: Config -> String
url Config {..} = (if tls then "https://" else "http://") ++ host ++ ":" ++ show port

mkConfig :: String -> Config
mkConfig host = let port = 443; tls = True in Config {..}

>>> url (Config "example.com" 8080 False)
"http://example.com:8080"
>>> mkConfig "example.org"
Config {host = "example.org", port = 443, tls = True}
>>> case mkConfig "a" of Config { port = 443, .. } -> host
"a"
```

see: NamedFieldPuns

@ext OverloadedRecordDot
{-# LANGUAGE OverloadedRecordDot #-}

Adds field access with a dot, `r.field`, and field selector sections `(.field)`.

`r.field` is resolved through the `HasField` class from `GHC.Records`, which
GHC solves automatically for every record field in scope. It works with
duplicate field names and with [[NoFieldSelectors]], because it does not use
the selector function. Access chains as in `r.a.b`, and `(.a.b)` is a
function. The dot must touch both sides, so `f . g` with spaces is still
composition and `M.name` is still a qualified name.

The extension only covers reading fields. Updating still uses record update
syntax `r { field = v }` (an `OverloadedRecordUpdate` extension exists but is
experimental in GHC 9.6).

`OverloadedRecordDot` is not part of `GHC2021`.

```haskell
{-# LANGUAGE OverloadedRecordDot #-}

data Address = Address { city :: String } deriving Show
data Person = Person { name :: String, address :: Address } deriving Show

>>> let ada = Person { name = "Ada", address = Address "London" }
>>> ada.name
"Ada"
>>> ada.address.city
"London"
>>> map (.address.city) [ada, ada { address = Address "Paris" }]
["London","Paris"]
```

see: DuplicateRecordFields, NoFieldSelectors

@ext DuplicateRecordFields
{-# LANGUAGE DuplicateRecordFields #-}

Allows several record types in one module to have fields with the same name.

Construction and pattern matching are unambiguous because the constructor
says which type is meant. A bare use of the selector function, as in
`name p`, is ambiguous when two types share the field, and GHC 9.6 rejects
it with an "Ambiguous occurrence" error, so access goes through
[[OverloadedRecordDot]] or a pattern. A record update of a shared field,
`p { name = v }`, is also ambiguous. GHC 9.6 accepts it if a type
annotation says which record is meant, with a deprecation warning
(`-Wambiguous-fields`), and future versions will require
`OverloadedRecordUpdate` or a pattern match instead.

`DuplicateRecordFields` is not part of `GHC2021`. It implies
[[DisambiguateRecordFields]].

```haskell
{-# LANGUAGE DuplicateRecordFields, OverloadedRecordDot, NamedFieldPuns #-}

data Person = Person { name :: String, age :: Int } deriving Show
data Pet = Pet { name :: String, species :: String } deriving Show

greet :: Pet -> String
greet Pet { name } = "good " ++ name

>>> let p = Person { name = "Ada", age = 36 }
>>> (p.name, (Pet "Rex" "dog").name)
("Ada","Rex")
>>> greet (Pet { name = "Rex", species = "dog" })
"good Rex"
>>> p { age = 37 }
Person {name = "Ada", age = 37}
```

see: OverloadedRecordDot, NoFieldSelectors

@ext NoFieldSelectors
{-# LANGUAGE NoFieldSelectors #-}

Stops record fields from defining top-level selector functions.

The field names remain usable in construction, patterns, record update and
[[OverloadedRecordDot]] access, but they are no longer functions in the value
namespace. That frees the names for other definitions, so a module can export
a field `name` and also define an unrelated function `name`. To use the field
in a pattern or update while such a function exists, the module also needs
[[DisambiguateRecordFields]].

`FieldSelectors` is on in both `Haskell2010` and `GHC2021`, so this extension
is opt-in. `NoFieldSelectors` was added in GHC 9.2.

```haskell
{-# LANGUAGE NoFieldSelectors, OverloadedRecordDot #-}

data User = User { uid :: Int, email :: String } deriving Show

bump :: User -> User
bump u = u { uid = u.uid + 1 }

>>> (User 1 "a@b.c").email
"a@b.c"
>>> bump (User 1 "a@b.c")
User {uid = 2, email = "a@b.c"}
>>> :t uid
error: Variable not in scope: uid
```

see: OverloadedRecordDot, DuplicateRecordFields

@ext DisambiguateRecordFields
{-# LANGUAGE DisambiguateRecordFields #-}

Resolves field names in record construction and patterns by the constructor, when several fields of that name are in scope.

When `C { f = e }` or the pattern `C { f = p }` mentions a field name that is
ambiguous, for example because two imported modules export a field `f`, the
extension picks the field that belongs to `C`. It also lets an unqualified
field name refer to a field that is only in scope qualified. Selector
functions used as ordinary functions are not disambiguated.

`DisambiguateRecordFields` is not part of `GHC2021`. [[RecordWildCards]] and
[[DuplicateRecordFields]] imply it.

In GHCi each input is a separate module, so the following example uses two
inputs to give two record types a field with the same name:

```haskell
{-# LANGUAGE DisambiguateRecordFields #-}

>>> data A = A { fx :: Int } deriving Show
>>> data B = B { fx :: Bool } deriving Show
>>> A { fx = 1 }
A {fx = 1}
>>> case A 2 of A { fx = n } -> n + 1
3
```

Without the extension, `fx` refers to the field of `B`, the definition that
is in scope unqualified:

```haskell
>>> data A = A { fx :: Int } deriving Show
>>> data B = B { fx :: Bool } deriving Show
>>> A { fx = 1 }
error: Constructor 'A' does not have field 'fx'
```

see: DuplicateRecordFields

## Deriving

@ext DeriveFunctor
{-# LANGUAGE DeriveFunctor #-}

Allows `deriving Functor` for data types whose last type parameter appears in covariant positions.

The derived `fmap` applies the function to every value of the last type
parameter in the structure, including values inside lists, tuples and other
functors, and inside functions as their result. Types where the parameter
appears as a function argument (a contravariant position) cannot derive
`Functor`.

`DeriveFunctor` is part of `GHC2021`.

```haskell
data Tree a = Leaf | Node (Tree a) a (Tree a) deriving (Show, Functor)

data Tagged a = Tagged String [a] (Int -> a) deriving Functor

>>> fmap (* 10) (Node Leaf 1 (Node Leaf 2 Leaf))
Node Leaf 10 (Node Leaf 20 Leaf)
>>> case fmap show (Tagged "t" [1, 2] (+ 1)) of Tagged _ xs f -> (xs, f 41)
(["1","2"],"42")
```

see: data-functor:Functor, DeriveFoldable, DeriveTraversable

@ext DeriveFoldable
{-# LANGUAGE DeriveFoldable #-}

Allows `deriving Foldable`, which folds over the values of the last type parameter in declaration order.

The derived instance defines `foldr` and `foldMap`, and the other `Foldable`
methods (`sum`, `length`, `elem`, `toList` and so on) follow. Values are
visited in the order their fields appear in the constructor, left to right.

`DeriveFoldable` is part of `GHC2021`.

```haskell
data Tree a = Leaf | Node (Tree a) a (Tree a) deriving (Show, Foldable)

>>> let t = Node (Node Leaf 1 Leaf) 2 (Node Leaf 3 Leaf)
>>> sum t
6
>>> foldr (:) [] t
[1,2,3]
>>> length Leaf
0
```

see: data-foldable:Foldable, DeriveTraversable

@ext DeriveTraversable
{-# LANGUAGE DeriveTraversable #-}

Allows `deriving Traversable`, which traverses the values of the last type parameter in declaration order.

A `Traversable` instance requires `Functor` and `Foldable` instances, which
are usually derived in the same clause. The derived `traverse` runs the
effects in the same order as the derived `foldr` visits values.

`DeriveTraversable` is part of `GHC2021`. It implies [[DeriveFunctor]] and
[[DeriveFoldable]].

```haskell
data Pair a = Pair a a deriving (Show, Functor, Foldable, Traversable)

>>> traverse (\x -> if x > 0 then Just x else Nothing) (Pair 1 2)
Just (Pair 1 2)
>>> traverse (\x -> if x > 0 then Just x else Nothing) (Pair 1 0)
Nothing
>>> sequenceA (Pair [1, 2] [3])
[Pair 1 3,Pair 2 3]
```

see: data-traversable:Traversable

@ext DeriveGeneric
{-# LANGUAGE DeriveGeneric #-}

Allows `deriving Generic`, which gives a type a generic representation from `GHC.Generics`.

`Generic` converts a value to and from a representation built from a few
type constructors for sums, products, constructor and field metadata. Library
code written against that representation works for every type with a
`Generic` instance. Serialisation libraries such as `aeson` and `binary`, and
`NFData` in `deepseq`, provide default methods based on it, so a type can get
an instance from an empty instance declaration or [[DeriveAnyClass]].
`Generic1` can be derived too, for type constructors.

`DeriveGeneric` is part of `GHC2021`.

```haskell
import GHC.Generics

data Color = Red | Green deriving (Show, Generic)

data Point = Point { px :: Int, py :: Int } deriving (Show, Generic)

>>> datatypeName (from (Point 1 2))
"Point"
>>> to (from Green) :: Color
Green
>>> conName (unM1 (from (Point 1 2)))
"Point"
```

see: DeriveAnyClass, ext-types:DefaultSignatures, control-deepseq:

@ext DeriveAnyClass
{-# LANGUAGE DeriveAnyClass #-}

Allows any class in a `deriving` clause, producing an empty instance that uses the class's default methods.

The class's default method implementations, typically `Generic`-based
[[ext-types:DefaultSignatures|default signatures]], supply the instance. GHC
infers the instance context from the default signatures' constraints.

When both `DeriveAnyClass` and [[GeneralizedNewtypeDeriving]] are on, a
newtype that derives a class could get its instance either way. GHC then
uses `DeriveAnyClass` and warns. For a class such as `Num`, whose methods
have no defaults, the result is an instance with every method missing, which
compiles with warnings and fails at runtime. Code that has both extensions on
should say which strategy it means with [[DerivingStrategies]].

`DeriveAnyClass` is not part of `GHC2021`.

```haskell
{-# LANGUAGE DeriveAnyClass, DefaultSignatures #-}

class Describe a where
  describe :: a -> String
  default describe :: Show a => a -> String
  describe x = "<" ++ show x ++ ">"

data Color = Red | Green deriving (Show, Describe)

>>> describe Green
"<Green>"
```

see: DerivingStrategies, DeriveGeneric, ext-types:DefaultSignatures

@ext DeriveDataTypeable
{-# LANGUAGE DeriveDataTypeable #-}

Allows `deriving Data`, which supports generic traversal and reflection on constructors through `Data.Data`.

The `Data` class gives runtime access to a value's constructor, its fields and
the data type's description, and it underlies "scrap your boilerplate"
libraries such as `syb`. The extension's name dates from when `Typeable` also
had to be derived. Every type now has a `Typeable` instance automatically,
and deriving `Typeable` is accepted but has no effect.

`DeriveDataTypeable` is part of `GHC2021`.

```haskell
import Data.Data

data Shape = Circle Double | Rect Double Double deriving (Show, Data)

>>> toConstr (Rect 1 2)
Rect
>>> map showConstr (dataTypeConstrs (dataTypeOf (Circle 1)))
["Circle","Rect"]
>>> typeOf (Circle 1)
Shape
```

see: DeriveGeneric

@ext DeriveLift
{-# LANGUAGE DeriveLift #-}

Allows `deriving Lift`, which lets Template Haskell turn a value into code that reconstructs it.

`Lift` from `Language.Haskell.TH.Syntax` has the method `lift`, which builds
an expression for a value computed at compile time, so a splice can embed
it in the program. The derived instance needs `Lift` instances for all field
types.

`DeriveLift` is part of `GHC2021`.

```haskell
{-# LANGUAGE TemplateHaskell #-}
import Language.Haskell.TH.Syntax (Lift, lift)

data Version = Version Int Int deriving (Show, Lift)

>>> $(lift (Version 1 (2 + 3)))
Version 1 5
```

see: ext-syntax:TemplateHaskell

@ext GeneralizedNewtypeDeriving
{-# LANGUAGE GeneralizedNewtypeDeriving #-}
alias: GeneralisedNewtypeDeriving

Allows a newtype to derive any class instance of its underlying type, reusing that instance unchanged.

For `newtype Age = Age Int deriving (Num)`, GHC takes `Int`'s `Num` instance
and coerces it to `Age`, which has the same runtime representation. This
works for any class, including multi-parameter classes such as `MonadState s`
where the newtype is the last parameter, and is the usual way to derive
`Functor`, `Applicative`, `Monad` and the `mtl` classes for a newtype around a
monad transformer stack. For the classes stock deriving supports, such as
`Show`, stock deriving is still used by default.

`GeneralizedNewtypeDeriving` (also spelled `GeneralisedNewtypeDeriving`) is
part of `GHC2021`.

```haskell
newtype Age = Age Int deriving (Show, Eq, Ord, Num)

newtype App a = App (Maybe a) deriving (Show, Functor, Applicative, Monad)

>>> Age 30 + 1
Age 31
>>> App (Just 1) >>= \x -> App (Just (x + 1))
App (Just 2)
```

see: DerivingStrategies, DerivingVia, data-proxy-void:coerce

@ext DerivingStrategies
{-# LANGUAGE DerivingStrategies #-}

Allows a strategy keyword in a `deriving` clause, `stock`, `newtype` or `anyclass`, to say how an instance is derived.

A data type can have several `deriving` clauses, each with its own strategy.

| strategy | instance comes from | needs |
|---|---|---|
| `stock` | GHC's built-in deriving for the class | the class is one GHC can derive (`Eq`, `Show`, `Functor`, `Generic`, ...) |
| `newtype` | the underlying type's instance | [[GeneralizedNewtypeDeriving]] |
| `anyclass` | the class's default methods | [[DeriveAnyClass]] |
| `via T` | the instance for a representationally equal type `T` | [[DerivingVia]] |

Without a strategy GHC picks one by fixed rules, which matters for newtypes.
`deriving Show` on a newtype uses stock deriving and shows the constructor,
while `deriving newtype Show` reuses the underlying `Show` instance. Strategies
also work in standalone deriving declarations.

`DerivingStrategies` is not part of `GHC2021`.

```haskell
{-# LANGUAGE DerivingStrategies #-}

newtype Meters = Meters Double
  deriving stock Show
  deriving newtype (Eq, Ord, Num)

newtype Plain = Plain Int
  deriving newtype Show

>>> Meters 1.5 + Meters 2
Meters 3.5
>>> Plain 7
7
```

see: DerivingVia, classes:

@ext DerivingVia
{-# LANGUAGE DerivingVia #-}

Adds the `deriving C via T` strategy, which copies the instance for another type `T` with the same representation.

`T` must be coercible to the type being declared, which is usually the case
when one is a newtype of the other. `base` provides many newtypes whose only
purpose is to carry a particular instance (`Sum`, `Product`, `Min`, `Max`,
`First`, `Down`, `Ap`, `Alt`), and `deriving via` lets a type pick one of them
without writing the instance. `DerivingVia` generalises newtype deriving,
because the source of the instance can be any coercible type.

`DerivingVia` is not part of `GHC2021`. It implies [[DerivingStrategies]].

```haskell
{-# LANGUAGE DerivingVia #-}
import Data.Monoid (Sum(..), Product(..))
import Data.Ord (Down(..))

newtype Total = Total Int
  deriving stock Show
  deriving (Semigroup, Monoid) via (Sum Int)

newtype Factor = Factor Int
  deriving stock Show
  deriving (Semigroup, Monoid) via (Product Int)

newtype Rank = Rank Int
  deriving stock (Show, Eq)
  deriving Ord via (Down Int)

>>> mconcat [Total 2, Total 3, Total 4]
Total 9
>>> mconcat [Factor 2, Factor 3, Factor 4]
Factor 24
>>> maximum [Rank 3, Rank 1, Rank 2]
Rank 1
```

see: DerivingStrategies, data-monoid:, data-semigroup:

@ext StandaloneDeriving
{-# LANGUAGE StandaloneDeriving #-}

Allows `deriving instance` declarations separate from the data type, with an explicit context.

A standalone deriving declaration has the form
`deriving instance Ctx => C (T a)`. It is needed to derive an instance for a
type defined in another module, and for types where GHC cannot infer the
instance context, such as GADTs and types with existential constructors. It
accepts a strategy keyword when [[DerivingStrategies]] is on.

`StandaloneDeriving` is part of `GHC2021`.

```haskell
{-# LANGUAGE GADTs #-}

data Expr a where
  Lit  :: Int -> Expr Int
  Not  :: Expr Bool -> Expr Bool
  IsZ  :: Expr Int -> Expr Bool

deriving instance Show (Expr a)

data Opaque = Opaque Int
deriving instance Eq Opaque

>>> Not (IsZ (Lit 0))
Not (IsZ (Lit 0))
>>> Opaque 1 == Opaque 1
True
```

see: classes:, ext-types:GADTs

@ext EmptyDataDeriving
{-# LANGUAGE EmptyDataDeriving #-}

Allows a `deriving` clause on a data type with no constructors, for `Eq`, `Ord`, `Show` and `Read`.

A value of an empty type can only be bottom. The derived `==` returns `True`
and `compare` returns `EQ` without looking at their arguments, and the derived
`show` forces its argument, so it throws whatever the argument throws. Empty
data types are used as phantom type tags and as the type of things that
cannot exist. Haskell 2010 allows declaring them but has no rule for deriving
their instances.

`EmptyDataDeriving` is part of `GHC2021`.

```haskell
data Never deriving (Eq, Ord, Show)

>>> (undefined :: Never) == undefined
True
>>> compare (undefined :: Never) undefined
EQ
>>> length (show (undefined :: Never))
*** Exception: Prelude.undefined
```

With the extension off the clause is rejected:

```haskell
>>> :set -XNoEmptyDataDeriving
>>> data Never2 deriving Show
error: 'Never2' must have at least one data constructor
>>> :set -XEmptyDataDeriving
```

see: ext-syntax:EmptyCase, data-proxy-void:Void
