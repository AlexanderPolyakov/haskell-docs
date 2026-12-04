---
title: Functor, Applicative and Monad
summary: The Functor, Applicative and Monad classes, their laws, the standard instances, and do notation.
group: Concepts
order: 3
imports: import Control.Monad; import Data.Foldable (for_, traverse_)
links: data-functor, control-applicative, control-monad, data-traversable, data-foldable
---

`Functor`, `Applicative` and `Monad` are three classes of type constructors,
each adding one capability to the previous one. A `Functor` can apply a
function to the values it contains. An `Applicative` can also combine several
independent computations, and a `Monad` can choose the next computation based
on the result of the previous one. Optional values, errors, lists, state,
parsers and `IO` all have instances, so the same functions and the same `do`
notation work with all of them.

```haskell
>>> fmap (+ 1) (Just 2)
Just 3
>>> (+) <$> Just 1 <*> Just 2
Just 3
>>> Just 4 >>= \x -> if x > 0 then Just (x * 10) else Nothing
Just 40
>>> fmap (+ 1) [1, 2, 3]
[2,3,4]
```

These classes describe types of kind `Type -> Type`, such as `Maybe`, `[]`,
`IO` and `Either String`, rather than types such as `Int`. An instance is
written for the constructor without its last argument, so `Either e` and
`(,) w` have instances but `Either` alone cannot.

## Functor

```haskell no-test
class Functor f where
  fmap :: (a -> b) -> f a -> f b
  (<$) :: a -> f b -> f a
```

`fmap` applies a function to every value inside the structure and keeps the
structure itself unchanged. The operator `<$>` is an infix synonym for `fmap`,
and `<$` replaces every value with a constant. `Data.Functor` also exports
`$>`, `<&>` (flipped `<$>`) and `void`.

```haskell
>>> (* 2) <$> [1, 2, 3]
[2,4,6]
>>> length <$> Right "abc" :: Either Int Int
Right 3
>>> length <$> Left 7 :: Either Int Int
Left 7
>>> 0 <$ Just "x"
Just 0
>>> void (Just 'a')
Just ()
```

`fmap` over `Left` leaves the value alone, because the function applies only
to the last type parameter. The same rule explains the instance for pairs,
which maps the second component:

```haskell
>>> fmap (+ 1) ("label", 2)
("label",3)
>>> fmap (+ 1) (* 2) 5
11
```

For a function `r -> a`, `fmap` is composition, which is why the last line
computes `(5 * 2) + 1`.

The `Functor` laws are:

- Identity: `fmap id == id`
- Composition: `fmap (f . g) == fmap f . fmap g`

GHC can derive `Functor` for any type whose last parameter appears only in
positive positions, and the derived instance satisfies the laws. See
[[data-functor:]] for the module.

## Applicative

```haskell no-test
class Functor f => Applicative f where
  pure :: a -> f a
  (<*>) :: f (a -> b) -> f a -> f b
  liftA2 :: (a -> b -> c) -> f a -> f b -> f c
  (*>) :: f a -> f b -> f b
  (<*) :: f a -> f b -> f a
```

`pure` wraps a value in the minimal context, such as `Just x`, `[x]` or an
`IO` action that does nothing and returns *x*. `<*>` applies a function in a
context to a value in a context. The pattern `f <$> a <*> b <*> c` applies a
function of any number of arguments to values that are each in the context:

```haskell
>>> (+) <$> Just 3 <*> Just 4
Just 7
>>> (+) <$> Just 3 <*> Nothing
Nothing
>>> liftA2 (,) [1, 2] "ab"
[(1,'a'),(1,'b'),(2,'a'),(2,'b')]
>>> Just 1 *> Just 2
Just 2
>>> Just 1 <* Just 2
Just 1
```

`*>` and `<*` run both computations and keep the result of the one the arrow
points to. They are used for effects whose results you do not need, such as
skipping a separator in a parser.

The effects of an `Applicative` combination are fixed before any of it runs,
because no later computation can depend on an earlier result. This is the
difference from `Monad`, and it means that an `Applicative` can run its parts
in parallel, analyse them statically, or collect all of their errors. A type
that collects errors cannot also be a lawful `Monad`. The following
`Validation` type is a sketch of what the `validation` package provides:

```haskell
data Validation e a = Failure e | Success a
  deriving Show

instance Functor (Validation e) where
  fmap _ (Failure e) = Failure e
  fmap f (Success a) = Success (f a)

instance Semigroup e => Applicative (Validation e) where
  pure = Success
  Failure e1 <*> Failure e2 = Failure (e1 <> e2)
  Failure e1 <*> Success _ = Failure e1
  Success _ <*> Failure e2 = Failure e2
  Success f <*> Success a = Success (f a)

positive :: String -> Int -> Validation [String] Int
positive label n
  | n > 0 = Success n
  | otherwise = Failure [label ++ " must be positive"]

>>> (,) <$> positive "width" 3 <*> positive "height" 4
Success (3,4)
>>> (,) <$> positive "width" 0 <*> positive "height" (-1)
Failure ["width must be positive","height must be positive"]
>>> (,) <$> Left "width" <*> Left "height" :: Either String (Int, Int)
Left "width"
```

`Either` stops at the first `Left`, because its `<*>` is consistent with its
`>>=`.

The `Applicative` laws are:

- Identity: `pure id <*> v == v`
- Composition: `pure (.) <*> u <*> v <*> w == u <*> (v <*> w)`
- Homomorphism: `pure f <*> pure x == pure (f x)`
- Interchange: `u <*> pure y == pure ($ y) <*> u`

`Alternative` extends `Applicative` with a choice operator `<|>` and a
failing computation `empty`. For `Maybe`, `<|>` returns the first `Just`, and
for lists it concatenates. See [[control-applicative:]].

## Monad

```haskell no-test
class Applicative m => Monad m where
  (>>=) :: m a -> (a -> m b) -> m b
  (>>) :: m a -> m b -> m b
  return :: a -> m a
```

`m >>= k` runs *m*, passes its result to *k*, and runs the computation that
*k* returns. Because *k* sees the result, the second computation can depend
on the first, which `<*>` cannot express. `>>` sequences two computations and
discards the first result, and `return` is the same as `pure`. New code uses
`pure`, since `return` is kept for compatibility.

```haskell
safeDiv :: Int -> Int -> Maybe Int
safeDiv _ 0 = Nothing
safeDiv a b = Just (a `div` b)

>>> Just 100 >>= safeDiv 1000 >>= safeDiv 50
Just 5
>>> Just 0 >>= safeDiv 1000 >>= safeDiv 50
Nothing
```

The `Monad` laws are:

- Left identity: `pure a >>= k == k a`
- Right identity: `m >>= pure == m`
- Associativity: `m >>= (\x -> k x >>= h) == (m >>= k) >>= h`

The laws are what make refactoring `do` blocks safe. Associativity, for
example, means that you can move a group of statements into a helper
function without changing behaviour. GHC does not check the laws, and an
unlawful instance makes standard functions such as `mapM` misbehave.

Other `Monad` functions build on `>>=`:

| name | type | use |
|---|---|---|
| `=<<` | `Monad m => (a -> m b) -> m a -> m b` | `>>=` with arguments flipped |
| `>=>` | `Monad m => (a -> m b) -> (b -> m c) -> a -> m c` | composes two monadic functions |
| `join` | `Monad m => m (m a) -> m a` | removes one layer, `join mm == mm >>= id` |
| `when`, `unless` | `Applicative f => Bool -> f () -> f ()` | runs an action only if the condition holds or fails |
| `foldM` | `(Foldable t, Monad m) => (b -> a -> m b) -> b -> t a -> m b` | a left fold whose step function has effects |
| `replicateM` | `Applicative m => Int -> m a -> m [a]` | runs an action *n* times and collects the results |
| `forever` | `Applicative f => f a -> f b` | repeats an action until an exception or an exit |

```haskell cont
>>> join [[1, 2], [3]]
[1,2,3]
>>> join (Just (Just 'x'))
Just 'x'
>>> replicateM 2 "ab"
["aa","ab","ba","bb"]
```

The same functions work with `safeDiv` from the earlier example:

```haskell cont
>>> (safeDiv 1000 >=> safeDiv 500) 10
Just 5
>>> foldM safeDiv 1000 [2, 5]
Just 100
>>> foldM safeDiv 1000 [2, 0, 5]
Nothing
```

[[control-monad:]] documents the full module.

## The standard instances

Each instance gives the classes a meaning of its own. The table summarizes
the instances in the Prelude.

| type | `fmap` | `<*>` and `>>=` | `pure x` |
|---|---|---|---|
| `Maybe` | maps a `Just` | stop at the first `Nothing` | `Just x` |
| `Either e` | maps a `Right` | stop at the first `Left` | `Right x` |
| `[]` | maps every element | try every combination, in order | `[x]` |
| `IO` | maps the result of an action | run actions in sequence | an action that returns *x* |
| `(->) r` | composes | pass the same argument *r* to every part | `const x` |
| `(,) w` | maps the second component | combine the first components with `<>` | `(mempty, x)` |

### Maybe and Either

`Maybe` models computations that may produce no result, and `Either e`
computations that may fail with an error of type *e*. In both, the first
failure stops the rest of the chain.

```haskell
import Text.Read (readMaybe)

parseAge :: String -> Either String Int
parseAge s = case readMaybe s of
  Nothing -> Left ("not a number: " ++ s)
  Just n
    | n < 0 -> Left "negative age"
    | otherwise -> Right n

>>> parseAge "42"
Right 42
>>> mapM parseAge ["42", "x", "-1"]
Left "not a number: x"
>>> traverse parseAge ["1", "2"]
Right [1,2]
```

### Lists

The list monad models nondeterminism. `xs >>= f` applies *f* to every
element and concatenates the results, which is `concatMap` with its
arguments flipped. A `do` block over lists reads like a nested loop, and
the result is the same as that of a list comprehension.

```haskell
>>> [1, 2, 3] >>= \x -> [x, x * 10]
[1,10,2,20,3,30]
>>> :{
>>> do
>>>   x <- [1 .. 4]
>>>   y <- [x .. 4]
>>>   guard (x + y == 5)
>>>   pure (x, y)
>>> :}
[(1,4),(2,3)]
>>> [(x, y) | x <- [1 .. 4], y <- [x .. 4], x + y == 5]
[(1,4),(2,3)]
```

`guard` from `Control.Monad` stops the current branch when its condition is
`False`. It works for any `Alternative`, so it also turns a `Just` into
`Nothing` in the `Maybe` monad.

### IO

An `IO a` value is a description of an action that, when run, may perform
input and output and returns an *a*. `fmap` transforms the result and `>>=`
runs actions in order, feeding each result to the next. [[effects:]]
describes `IO` in detail.

```haskell
>>> fmap (* 2) (pure 21 :: IO Int)
42
>>> pure "hello" >>= putStrLn
hello
>>> words <$> pure "two words" :: IO [String]
["two","words"]
```

### Functions

For functions from a fixed argument type *r*, `fmap` is composition and
`<*>` and `>>=` pass the same argument to every part. This is the *reader*
monad, used to thread a configuration value through code without passing it
by hand. Most code uses the `Reader` type from `mtl` (see
[[control-monad-reader:]]), which wraps the same idea in a newtype.

```haskell
>>> ((+) <$> (* 2) <*> (+ 10)) 3
19
>>> (do { a <- (* 2); b <- (+ 10); pure (a, b) }) 3
(6,13)
>>> liftA2 (&&) even (> 10) 12
True
```

### Tuples

For pairs `(w, a)` where *w* is a `Monoid`, the first component works as a
log. `>>=` combines the logs with `<>`, and `pure` uses `mempty`. This is the
*writer* monad. [[control-monad-writer:]] describes the newtype version.

```haskell
>>> ("one ", 1) >>= \x -> ("two", x + 1)
("one two",2)
>>> traverse (\x -> ([x], x * x)) [1, 2, 3]
([1,2,3],[1,4,9])
>>> pure 5 :: (String, Int)
("",5)
```

## do notation

A `do` block is syntax for a chain of `>>=` and `>>`. GHC translates it with
these rules:

| `do` form | translation |
|---|---|
| `do { e }` | `e` |
| `do { e; stmts }` | `e >> do { stmts }` |
| `do { x <- e; stmts }` | `e >>= \x -> do { stmts }` |
| `do { let decls; stmts }` | `let decls in do { stmts }` |

The two functions below are the same program.

```haskell
lookupBoth :: [(String, Int)] -> Maybe Int
lookupBoth env = do
  a <- lookup "a" env
  b <- lookup "b" env
  let total = a + b
  pure (total * 2)

lookupBoth' :: [(String, Int)] -> Maybe Int
lookupBoth' env =
  lookup "a" env >>= \a ->
    lookup "b" env >>= \b ->
      let total = a + b
      in pure (total * 2)

>>> lookupBoth [("a", 1), ("b", 2)]
Just 6
>>> lookupBoth' [("a", 1), ("b", 2)]
Just 6
>>> lookupBoth [("a", 1)]
Nothing
```

A refutable pattern on the left of `<-` calls `fail` from `MonadFail` when
the match fails. `Maybe` and lists have `MonadFail` instances, so the failure
becomes `Nothing` or skips the element. In `IO` it throws an `IOError` of
the "user error" kind, whose message gives the source location. `Either` has
no instance, so the program does not compile.

```haskell
import System.IO.Error (tryIOError, isUserError)

>>> do { (x : _) <- Just []; pure (x :: Int) }
Nothing
>>> do { Just x <- [Just 1, Nothing, Just 3]; pure x }
[1,3]
>>> r <- tryIOError (do { [x] <- pure [1, 2]; print x })
>>> either isUserError (const False) r
True
```

`do` notation does not mean `IO`. It works in any monad, and with the
`ApplicativeDo` extension GHC uses `<*>` instead of `>>=` for statements that
do not depend on each other, so blocks can be written in an `Applicative`
that is not a `Monad`. The full syntax, `mdo` and `rec` are on
[[do-notation:]].

## traverse, sequence and mapM_

A common task is to run an effectful function over every element of a
container. `traverse` from the `Traversable` class does this and keeps the
shape of the container in the result. `mapM` is the same function with a
`Monad` constraint, kept for historical reasons. `sequenceA` and `sequence`
take a container of computations and run them all.

```haskell
>>> traverse (\x -> if x > 0 then Just x else Nothing) [1, 2, 3]
Just [1,2,3]
>>> traverse (\x -> if x > 0 then Just x else Nothing) [1, -2, 3]
Nothing
>>> sequenceA [Just 1, Just 2]
Just [1,2]
>>> sequence [[1, 2], [3, 4]]
[[1,3],[1,4],[2,3],[2,4]]
>>> traverse (\x -> [x, -x]) (Just 5)
[Just 5,Just (-5)]
```

When only the effects matter, the variants with an underscore discard the
results and need only `Foldable`. They avoid building a list of `()` values.

| keep results | discard results | argument order |
|---|---|---|
| `traverse` | `traverse_` | function first |
| `for` | `for_` | container first |
| `mapM` | `mapM_` | function first |
| `forM` | `forM_` | container first |
| `sequenceA` | `sequenceA_` | container of actions |
| `sequence` | `sequence_` | container of actions |

`traverse_`, `for_` and `sequenceA_` come from `Data.Foldable`, `for` from
`Data.Traversable`, and `forM` and `forM_` from `Control.Monad`. The rest are
in the Prelude. The container-first forms read like a `for` loop:

```haskell
>>> mapM_ print [1, 2]
1
2
>>> :{
>>> for_ [1, 2, 3] $ \i ->
>>>   when (odd i) $
>>>     putStrLn ("odd: " ++ show i)
>>> :}
odd: 1
odd: 3
>>> zipWithM_ (\i s -> putStrLn (show i ++ ". " ++ s)) [1 ..] ["a", "b"]
1. a
2. b
```

See [[data-traversable:]] and [[data-foldable:]] for the full lists.

## Choosing Applicative or Monad

Write a function against the weakest class it needs. If the computations do
not depend on each other's results, `Applicative` is enough, and the
function then also works with types that are not monads, such as
`Validation` above, `Const`, and many parsers and build systems that inspect
the structure of a computation before running it. A signature with `Monad`
can be called with fewer types, and it tells the reader that later steps may
depend on earlier results.

In practice, the rules are:

- Use `fmap` or `<$>` when you only transform a result.
- Use `<$>` and `<*>`, or `liftA2`, when you combine a fixed number of
  independent results, such as the fields of a record.
- Use `>>=` or `do` when a later step depends on an earlier result, or when
  the next computation is chosen at runtime.
- Use `traverse` or `for_` for one computation per element of a container.

```haskell
data User = User { name :: String, age :: Int }
  deriving Show

mkUser :: Maybe String -> Maybe Int -> Maybe User
mkUser n a = User <$> n <*> a

>>> mkUser (Just "ada") (Just 36)
Just (User {name = "ada", age = 36})
>>> mkUser (Just "ada") Nothing
Nothing
```
