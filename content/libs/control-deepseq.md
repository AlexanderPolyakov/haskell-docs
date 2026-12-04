---
title: Control.DeepSeq
summary: Full evaluation of data structures with NFData, deepseq and force.
group: Other
order: 2
module: Control.DeepSeq
package: deepseq
imports: import Control.DeepSeq; import Control.Exception (evaluate, try, ErrorCall (..))
links: prelude-core
---

`Control.DeepSeq` evaluates values all the way down. It comes from the
`deepseq` package, which ships with GHC.

The Prelude's `seq` evaluates its first argument only to *weak head normal
form* (WHNF), which means up to the outermost constructor. A list in WHNF is
known to be empty or a cons cell, but its elements and its tail can still be
unevaluated thunks. The functions here evaluate to *normal form* (NF), where
nothing unevaluated is left inside the value:

```haskell
>>> [1, undefined] `seq` "done"
"done"
>>> [1, undefined :: Int] `deepseq` "done"
"*** Exception: Prelude.undefined
```

You need this in a few situations:

- Making sure that an exception hidden inside a lazy result is thrown inside a
  `catch` or `try`, and not later when the value is printed.
- Releasing a resource such as a file handle only after all the data read
  from it has been processed.
- Forcing work to happen on a particular thread, or before a timer stops.
- Preventing a space leak from a long-lived structure full of thunks.

The module is imported unqualified. Full evaluation needs an [[NFData]]
instance for the type. The package provides instances for the types in
`base`, and `containers`, `text`, `bytestring` and other boot libraries
provide instances for their own types. For your own types, derive `Generic`
and `NFData`:

```haskell
{-# LANGUAGE DeriveGeneric, DeriveAnyClass #-}
import GHC.Generics (Generic)

data Point = Point Int [Int]
  deriving (Show, Generic, NFData)

>>> rnf (Point 1 [2, 3])
()
>>> rnf (Point 1 [2, undefined])
*** Exception: Prelude.undefined
```

Deep evaluation walks the whole structure each time, so calling `force` on a
large value inside a loop costs *O(n)* on every iteration. In most code
strict data fields (`!Int`) and strict functions such as `foldl'` are the
cheaper fix for space leaks, and `deepseq` is the tool for the boundary cases
above.

## Evaluation

@fn deepseq
deepseq :: NFData a => a -> b -> b

Evaluates the first argument to normal form and then returns the second.

`deepseq a b` is the deep version of `seq a b`. Like `seq`, it gives no
guarantee about evaluation order relative to *b*, so use [[force]] with
`evaluate` when order matters in `IO`.

```haskell
>>> (1, "ok") `deepseq` "done"
"done"
>>> (1, ['o', undefined]) `deepseq` "done"
"*** Exception: Prelude.undefined
>>> Just (undefined :: Int) `seq` "done"
"done"
```

see: force, $!!, rnf

@fn force
force :: NFData a => a -> a

Returns its argument, which is evaluated to normal form when the result is evaluated to WHNF.

`force x` is `deepseq x x`. Calling `force` does nothing by itself, because
the call is lazy like any other. It takes effect when something evaluates the
result, typically `evaluate` in `IO`, a bang pattern or `seq`.

The common idiom `evaluate (force x)` evaluates *x* completely at a known
point in an `IO` action. Inside `try`, this catches exceptions that are
hidden deep inside the value:

```haskell
>>> length (force [1, 2, 3 :: Int])
3
>>> r <- try (evaluate (force [1, error "boom" :: Int])) :: IO (Either ErrorCall [Int])
>>> either (\(ErrorCall m) -> m) show r
"boom"
>>> r2 <- try (evaluate [1, error "boom" :: Int]) :: IO (Either ErrorCall [Int])
>>> either (\(ErrorCall m) -> m) (show . length) r2
"2"
```

The second `try` returns `Right` because `evaluate` without `force` only
reaches the first cons cell, and the error escapes later when the list is
used.

see: deepseq, <$!!>

@fn $!!
($!!) :: NFData a => (a -> b) -> a -> b

Applies a function to an argument after evaluating the argument to normal form.

This is the deep version of `$!`. It has the same fixity as `$`, `infixr 0`.

```haskell
>>> const "ok" $!! [1, 2 :: Int]
"ok"
>>> const "ok" $!! [1, undefined :: Int]
"*** Exception: Prelude.undefined
>>> const "ok" $! [1, undefined :: Int]
"ok"
```

see: deepseq, <$!!>

@fn <$!!>
(<$!!>) :: (Monad m, NFData b) => (a -> b) -> m a -> m b

Maps a function over a monadic result and evaluates the new result to normal form before returning it.

It is the deep version of `<$!>` from `Control.Monad`. The function's result
is forced when the monadic action runs, not the input value, so parts of the
input that the function ignores are not evaluated.

```haskell
>>> length <$!!> pure [1, 2, 3 :: Int]
3
>>> length <$!!> (pure [1, undefined] :: IO [Int])
2
>>> map (* 2) <$!!> (pure [1, undefined] :: IO [Int])
*** Exception: Prelude.undefined
```

see: force, $!!

## The NFData class

@class NFData
class NFData a

Types whose values can be evaluated to normal form.

The only method is [[rnf]]. The class has a default implementation of `rnf`
for types with a `Generic` instance, so with the `DeriveAnyClass` extension
you can write `deriving (Generic, NFData)`, or use an empty
`instance NFData T`. A hand-written instance applies `rnf` to every field
and combines the results with `seq`:

```haskell
data Pair = Pair Int String

instance NFData Pair where
  rnf (Pair a b) = rnf a `seq` rnf b

>>> rnf (Pair 1 "ab")
()
>>> rnf (Pair 1 ['a', undefined])
*** Exception: Prelude.undefined
```

The law is that `rnf x` evaluates *x* completely and returns `()`.

There are instances for numeric types, `Char`, `Bool`, `()`, lists, `Maybe`,
`Either`, tuples up to nine elements, `NonEmpty`, `Ratio`, `Complex`,
`IORef` and the other reference types, and most other types in `base`. The
instance for functions `a -> b` evaluates only to WHNF, because a function
has no deeper structure that can be evaluated. The instances for `IORef`,
`MVar` and `TVar` evaluate the reference and not its contents.

see: rnf, NFData1

@method rnf
rnf :: NFData a => a -> ()

Evaluates a value to normal form and returns `()`.

Evaluating `rnf x` to `()` is what forces *x*. [[deepseq]] and [[force]]
are defined in terms of it.

```haskell
>>> rnf [1, 2, 3 :: Int]
()
>>> rnf (Just (undefined :: Int))
*** Exception: Prelude.undefined
>>> rnf (\x -> x + 1 :: Int)
()
```

see: rwhnf, deepseq

@fn rwhnf
rwhnf :: a -> ()

Evaluates a value to weak head normal form and returns `()`.

`rwhnf x` is `seq x ()`. It is the right `rnf` for types whose values are
already fully evaluated once they reach WHNF, such as a type with only strict
fields of primitive types, and it can be passed to [[liftRnf]] when only
the outer layer of the elements should be forced.

```haskell
>>> rwhnf (Just (undefined :: Int))
()
>>> rwhnf (undefined :: Maybe Int)
*** Exception: Prelude.undefined
```

```haskell
data Color = Red | Green | Blue

instance NFData Color where
  rnf = rwhnf

>>> rnf [Red, Blue]
()
```

see: rnf

## Type constructors

@class NFData1
class NFData1 f

Type constructors of kind `Type -> Type` that can be evaluated to normal form, given a way to evaluate their contents.

The method is [[liftRnf]], which has a `Generic1`-based default. The class
is the deepseq counterpart of `Eq1` and `Show1` from `Data.Functor.Classes`,
and it lets you write `NFData` instances for types that are parameterised by
a container, such as `Compose f g a`, without an `NFData (f a)` constraint.
Instances exist for lists, `Maybe`, `Either a`, `NonEmpty`, tuples,
`Identity`, `Const a`, `Proxy` and `Compose`.

```haskell
>>> liftRnf rnf (Just [1, 2 :: Int])
()
```

see: liftRnf, rnf1

@method liftRnf
liftRnf :: NFData1 f => (a -> ()) -> f a -> ()

Evaluates the structure of a container to normal form, using the given function on each element.

Passing [[rwhnf]] forces the container's spine and each element to WHNF.
Passing [[rnf]] forces everything.

```haskell
>>> liftRnf rwhnf [Just undefined, Nothing :: Maybe Int]
()
>>> liftRnf rnf [Just undefined, Nothing :: Maybe Int]
*** Exception: Prelude.undefined
>>> liftRnf rwhnf [1, undefined :: Int]
*** Exception: Prelude.undefined
```

see: rnf1, liftRnf2

@fn rnf1
rnf1 :: (NFData1 f, NFData a) => f a -> ()

Evaluates a value of type `f a` to normal form through its `NFData1` instance.

`rnf1` is `liftRnf rnf`.

```haskell
>>> rnf1 [Just (1 :: Int)]
()
>>> rnf1 (Just [undefined :: Int])
*** Exception: Prelude.undefined
```

see: liftRnf, rnf

@class NFData2
class NFData2 p

Type constructors of two arguments that can be evaluated to normal form, given a way to evaluate each argument.

The method is [[liftRnf2]], which must be defined. Instances exist for
`Either`, pairs, `Const` and the `(,,)` and larger tuple constructors in
their last two arguments.

```haskell
>>> liftRnf2 rnf rnf (Left 3 :: Either Int Char)
()
```

see: liftRnf2, rnf2

@method liftRnf2
liftRnf2 :: NFData2 p => (a -> ()) -> (b -> ()) -> p a b -> ()

Evaluates a two-parameter structure, using the first function on values of the first type and the second on values of the second.

```haskell
>>> liftRnf2 rwhnf rwhnf (Just undefined :: Maybe Int, 'c')
()
>>> liftRnf2 rnf rwhnf (Just undefined :: Maybe Int, 'c')
*** Exception: Prelude.undefined
```

see: rnf2, liftRnf

@fn rnf2
rnf2 :: (NFData2 p, NFData a, NFData b) => p a b -> ()

Evaluates a value of type `p a b` to normal form through its `NFData2` instance.

`rnf2` is `liftRnf2 rnf rnf`.

```haskell
>>> rnf2 (Right "ok" :: Either Int String)
()
>>> rnf2 (1 :: Int, undefined :: Char)
*** Exception: Prelude.undefined
```

see: liftRnf2, rnf1
