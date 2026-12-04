---
title: Data.Maybe
summary: The Maybe type for optional values, and functions for taking values out of it.
group: Data
order: 4
module: Data.Maybe
imports: import Data.Maybe
links: data-list
---

`Maybe a` represents a value that may be absent. It is Haskell's replacement
for `null`: a function that can fail to produce a result returns `Maybe`, and
the type checker makes the caller deal with the `Nothing` case.

```haskell
>>> lookup 2 [(1, "one"), (2, "two")]
Just "two"
>>> lookup 3 [(1, "one"), (2, "two")]
Nothing
```

The `Maybe` type, its constructors and the [[maybe]] function are exported by
the Prelude. The rest of this module has to be imported, usually unqualified:

```haskell no-test
import Data.Maybe (fromMaybe, mapMaybe)
```

In most code you take a `Maybe` apart with pattern matching or with
[[maybe]] and [[fromMaybe]]. `Maybe` is also a `Functor`, `Applicative` and
`Monad`, so you can chain computations that may fail without checking for
`Nothing` at each step. The first `Nothing` stops the chain:

```haskell
import Text.Read (readMaybe)

addStrings :: String -> String -> Maybe Int
addStrings a b = do
  x <- readMaybe a
  y <- readMaybe b
  pure (x + y)

>>> addStrings "2" "40"
Just 42
>>> addStrings "2" "forty"
Nothing
>>> fmap (* 2) (Just 21)
Just 42
```

The `Semigroup` instance combines the contents of two `Just` values, and
`Nothing` acts as the identity. If you want the first `Just` instead, use
`<|>` from [[control-applicative:]] or the `First` wrapper from
[[data-monoid:]].

## The type

@type Maybe
data Maybe a = Nothing | Just a
alias: Nothing, Just

Represents an optional value, which is either `Just` a value of type `a` or `Nothing`.

`Nothing` compares less than any `Just` value, so `Ord` puts missing values
first. `Maybe` has instances of `Eq`, `Ord`, `Show`, `Read`, `Functor`,
`Applicative`, `Monad`, `MonadFail`, `Foldable`, `Traversable`, `Semigroup`
and `Monoid`, the last two requiring `Semigroup a`.

```haskell
>>> Just 3 :: Maybe Int
Just 3
>>> compare Nothing (Just 0)
LT
>>> Just [1] <> Nothing <> Just [2, 3]
Just [1,2,3]
>>> sum (Just 5)
5
>>> traverse (\x -> if x > 0 then Just x else Nothing) [1, 2, 3]
Just [1,2,3]
```

Because `Maybe` is `Foldable`, functions like `length` and `null` accept it
and treat it as a container of zero or one element.

see: maybe, fromMaybe

## Eliminating

@fn maybe
maybe :: b -> (a -> b) -> Maybe a -> b

Applies a function to the value in a `Just`, or returns the default for `Nothing`.

`maybe d f m` is the same as `case m of { Nothing -> d; Just x -> f x }`. The
default is not evaluated unless *m* is `Nothing`, so it can be an expensive
computation or even an error call.

```haskell
>>> maybe 0 (+ 1) (Just 5)
6
>>> maybe 0 (+ 1) Nothing
0
>>> maybe (error "unused") show (Just True)
"True"
```

see: fromMaybe, either

@fn fromMaybe
fromMaybe :: a -> Maybe a -> a

Returns the value inside a `Just`, or the default for `Nothing`.

This is [[maybe]] with `id` as the function. As with `maybe`, the default
is only evaluated when it is needed.

```haskell
>>> fromMaybe 0 (Just 3)
3
>>> fromMaybe 0 Nothing
0
>>> fromMaybe "guest" (lookup "name" [("id", "7")])
"guest"
```

see: maybe, fromJust

@fn fromJust
fromJust :: HasCallStack => Maybe a -> a

Returns the value inside a `Just`, and throws an exception for `Nothing`.

This function is partial. Use it only when an invariant guarantees a `Just`
that the type system cannot see, and prefer pattern matching or
[[fromMaybe]] elsewhere. The exception message includes the call site,
because of the `HasCallStack` constraint.

```haskell
>>> fromJust (Just 'x')
'x'
>>> fromJust Nothing
*** Exception: Maybe.fromJust: Nothing
```

see: fromMaybe

## Querying

@fn isJust
isJust :: Maybe a -> Bool
alias: isNothing

Returns `True` if the argument is a `Just`. `isNothing` returns `True` if it is `Nothing`.

Neither function evaluates the value inside the `Just`.

```haskell
>>> isJust (Just undefined)
True
>>> isJust Nothing
False
>>> isNothing (lookup 'z' (zip "abc" [1 ..]))
True
```

A test with `isJust` followed by [[fromJust]] is usually better written as a
`case` expression or with [[maybe]].

## Lists

@fn catMaybes
catMaybes :: [Maybe a] -> [a]

Returns the values inside the `Just` elements of a list, in order, dropping every `Nothing`.

The function is lazy and works on infinite lists, as long as there are more
`Just` elements to find.

```haskell
>>> catMaybes [Just 1, Nothing, Just 3]
[1,3]
>>> catMaybes [Nothing, Nothing :: Maybe Int]
[]
>>> take 3 (catMaybes (cycle [Nothing, Just 'a']))
"aaa"
```

see: mapMaybe

@fn mapMaybe
mapMaybe :: (a -> Maybe b) -> [a] -> [b]

Applies a function to every element of a list and keeps the results that are `Just`.

`mapMaybe f` is `catMaybes . map f`, done in a single pass. It combines a
`map` and a `filter` when the test and the transformation come from the same
computation, such as parsing.

```haskell
import Text.Read (readMaybe)

>>> mapMaybe readMaybe ["1", "two", "3"] :: [Int]
[1,3]
>>> mapMaybe (\x -> if even x then Just (x * x) else Nothing) [1 .. 6]
[4,16,36]
```

see: catMaybes, data-list:filter

@fn listToMaybe
listToMaybe :: [a] -> Maybe a

Returns the first element of a list wrapped in `Just`, or `Nothing` for an empty list.

This is a total replacement for `head`. Only the first cons cell is
examined, so the function works on infinite lists.

```haskell
>>> listToMaybe [7, 8, 9]
Just 7
>>> listToMaybe ([] :: [Int])
Nothing
>>> listToMaybe [1 ..]
Just 1
```

see: maybeToList

@fn maybeToList
maybeToList :: Maybe a -> [a]

Returns a one-element list for `Just x` and the empty list for `Nothing`.

```haskell
>>> maybeToList (Just 'a')
"a"
>>> maybeToList (Nothing :: Maybe Char)
""
>>> concatMap maybeToList [Just 1, Nothing, Just 2]
[1,2]
```

`maybeToList` and [[listToMaybe]] are inverses only for lists of length zero
or one. For longer lists, `listToMaybe` keeps only the first element.

see: listToMaybe, catMaybes
