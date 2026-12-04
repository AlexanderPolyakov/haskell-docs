---
title: Control.Monad
summary: The Monad class and its relatives MonadFail, MonadPlus, MonadFix and MonadZip, and functions for looping, folding and conditionals over monadic actions.
group: Control
order: 3
module: Control.Monad, Control.Monad.Fail, Control.Monad.Fix, Control.Monad.Zip
imports: import Control.Monad; import Control.Monad.Fix; import Control.Monad.Zip; import Data.IORef
links: control-applicative, data-functor, data-foldable, data-traversable
---

A *monad* is an [[control-applicative:Applicative]] in which a computation
can depend on the result of the previous one. The bind operator [[>>=]]
passes the result of an action to a function that chooses the next action.
`Maybe` stops at the first `Nothing`, `Either e` at the first `Left`, lists
try every choice, and `IO` performs side effects in order. `do` notation is
syntax for chains of `>>=`, described on [[do-notation:]].

```haskell
>>> Just 4 >>= \x -> if x > 0 then Just (x * 10) else Nothing
Just 40
>>> [1, 2, 3] >>= \x -> [x, x * 10]
[1,10,2,20,3,30]
>>> :{
>>> do
>>>   x <- Just 3
>>>   y <- lookup x [(3, "three")]
>>>   pure (length y)
>>> :}
Just 5
```

The Prelude exports `Monad`, `MonadFail`, `=<<`, `mapM`, `mapM_`,
`sequence` and `sequence_`. The rest of `Control.Monad` is imported
unqualified, usually in full:

```haskell no-test
import Control.Monad
import Control.Monad.Fix (MonadFix (..))
```

`Control.Monad` also re-exports several functions that are defined for any
`Foldable` or `Traversable` and are documented on the pages of those classes:

| function | documented on |
|---|---|
| [[data-traversable:mapM]], [[data-traversable:forM|forM]], [[data-traversable:sequence]] | [[data-traversable:]] |
| [[data-foldable:mapM_]], [[data-foldable:forM_|forM_]], [[data-foldable:sequence_|sequence_]], [[data-foldable:msum]] | [[data-foldable:]] |
| [[data-functor:fmap]], [[data-functor:void]] | [[data-functor:]] |
| [[data-function:fix]] (from `Control.Monad.Fix`) | [[data-function:]] |

Most functions on this page need only an `Applicative`, and their names end
in `M` for historical reasons. The variants ending in `M_`, such as
[[foldM_]] and [[replicateM_]], discard the results and return `()`, which
avoids building a list that is never used.

## The Monad class

@class Monad
class Applicative m => Monad m

Applicatives in which the next computation can depend on the result of the previous one.

The methods are [[>>=]], [[>>]] and [[return]], and the minimal complete
definition is `>>=`. `>>` defaults to `*>` and `return` to `pure`.
Instances must satisfy three laws, written here with [[>=>]]:

- Left identity: `return a >>= k == k a`
- Right identity: `m >>= return == m`
- Associativity: `m >>= (\x -> k x >>= h) == (m >>= k) >>= h`

With `>=>`, these say that `return` is an identity and `>=>` is
associative. The laws make it safe to refactor `do` blocks, for example to
move a few statements into a helper function. The `Applicative` methods
must agree with the monad, so `pure == return` and `<*> == ap`.

Instances in `base` include `Maybe`, `Either e`, lists, `IO`, `ST s`,
functions `(->) r` (the reader monad), tuples `(a, b)` with a monoid first
component (a writer monad), `NonEmpty`, `Identity` and `Proxy`. State,
reader and writer monads with their own types live in the `mtl` and
`transformers` libraries; see [[control-monad-state:]].

```haskell
safeDiv :: Int -> Int -> Either String Int
safeDiv _ 0 = Left "divide by zero"
safeDiv a b = Right (a `div` b)

>>> safeDiv 100 5 >>= safeDiv 60
Right 3
>>> safeDiv 100 0 >>= safeDiv 60
Left "divide by zero"
>>> (do { a <- (* 2); b <- (+ 10); pure (a + b) }) 3
19
```

A `Monad` can express more than an `Applicative` because the shape of the
rest of the computation can depend on a value, but that also means a monadic
computation cannot be analysed before it runs. Use the weakest class that
your code needs.

see: control-applicative:Applicative, do-notation:, MonadFail, MonadPlus

@method >>=
(>>=) :: Monad m => m a -> (a -> m b) -> m b

Passes the result of an action to a function that returns the next action, and runs it.

The operator is called *bind* and is `infixl 1`. In `do` notation, the
statement `x <- m` followed by the rest of the block is `m >>= \x -> rest`.
Other languages call this operation `flatMap`, `and_then` or `then`.

```haskell
>>> Just 3 >>= \x -> Just (x + 1)
Just 4
>>> Nothing >>= \x -> Just (x + 1)
Nothing
>>> [1, 2] >>= \x -> replicate x 'a'
"aaa"
>>> Right 2 >>= \x -> if x > 1 then Left "too big" else Right x
Left "too big"
```

see: =<<, >=>, join

@method >>
(>>) :: Monad m => m a -> m b -> m b

Runs two actions in order and returns the result of the second.

`m >> k` is `m >>= \_ -> k`. In a `do` block, a statement without `<-` is
joined to the next with `>>`. It equals [[control-applicative:*>]] for every
lawful instance.

```haskell
>>> Just 1 >> Just 2
Just 2
>>> Nothing >> Just 2
Nothing
>>> putStr "a" >> putStrLn "b"
ab
```

see: control-applicative:*>, >>=

@method return
return :: Monad m => a -> m a

Wraps a value in the monad with no effect. It is the same as `pure`.

Despite the name, `return` does not end a function or a `do` block. It is an
ordinary function that builds an action, and statements after it still run.
New code usually writes [[control-applicative:pure]].

```haskell
>>> return 3 :: Maybe Int
Just 3
>>> return 'x' :: String
"x"
>>> do { return 1; Just 2 }
Just 2
```

see: control-applicative:pure

@fn =<<
(=<<) :: Monad m => (a -> m b) -> m a -> m b

Passes the result of an action to a function, like `>>=` with the arguments flipped.

`f =<< m` is `m >>= f`. It is `infixr 1` and reads like function
application, which is convenient in point-free code and in chains such as
`f =<< g =<< m`.

```haskell
>>> (\x -> Just (x * 2)) =<< Just 5
Just 10
>>> words =<< ["a b", "c"]
["a","b","c"]
>>> print =<< pure 42
42
```

see: >>=, <=<

@fn >=>
(>=>) :: Monad m => (a -> m b) -> (b -> m c) -> a -> m c

Composes two monadic functions left to right.

`(f >=> g) x` is `f x >>= g`. It is called *Kleisli composition* and plays
the role of `.` for functions that return actions. It is `infixr 1`.

```haskell
import Text.Read (readMaybe)

positive :: Int -> Maybe Int
positive x = if x > 0 then Just x else Nothing

>>> (readMaybe >=> positive) "42"
Just 42
>>> (readMaybe >=> positive) "-3"
Nothing
>>> (readMaybe >=> positive) "x"
Nothing
```

see: <=<, >>=

@fn <=<
(<=<) :: Monad m => (b -> m c) -> (a -> m b) -> a -> m c

Composes two monadic functions right to left, like `.` for functions that return actions.

`(g <=< f) x` is `f x >>= g`, so the right function runs first.

```haskell
>>> ((Just . (+ 1)) <=< (Just . (* 2))) 3
Just 7
>>> ((\x -> [x, x]) <=< (\x -> [x + 1])) 1
[2,2]
```

see: >=>, =<<

## MonadFail

@class MonadFail
class Monad m => MonadFail m
module: Control.Monad.Fail

Monads that can fail with a message, used for pattern-match failure in `do` notation.

The single method is [[fail]]. When a pattern on the left of `<-` in a `do`
block does not match, the compiler inserts a call to `fail`, so a `do` block
with a refutable pattern such as `Just x <- m` requires a `MonadFail`
instance. Patterns that cannot fail, such as variables, tuples and lazy
patterns, do not add the constraint.

`Maybe` fails with `Nothing`, lists with `[]`, and `IO` throws an
`IOException` built with `userError`. `Either e` has no instance, so a
refutable pattern in an `Either` `do` block is a type error. The law is
`fail s >>= f == fail s`.

```haskell
>>> do { Just y <- [Just 1, Nothing, Just 3]; pure y }
[1,3]
>>> do { (x : _) <- Just []; pure (x :: Int) }
Nothing
```

The class lives in `Control.Monad.Fail`, and the Prelude and `Control.Monad`
re-export it.

see: fail, do-notation:

@method fail
fail :: MonadFail m => String -> m a
module: Control.Monad.Fail

Fails the computation with an error message.

What happens to the message depends on the instance. `Maybe` and lists drop
it, and `IO` throws it as a `userError`. For error handling with messages
you control, `Either` and [[control-exception:throwIO]] are usually better
choices.

```haskell
>>> fail "boom" :: Maybe Int
Nothing
>>> fail "boom" :: [Int]
[]
>>> fail "boom" :: IO ()
*** Exception: user error (boom)
```

see: MonadFail, control-exception:throwIO

## MonadPlus

@class MonadPlus
class (Alternative m, Monad m) => MonadPlus m

Monads that are also `Alternative`, with [[mzero]] for failure and [[mplus]] for choice.

Both methods default to the `Alternative` ones, `empty` and `<|>`, so an
instance is usually written as an empty `instance MonadPlus T`. Beyond the
monoid laws of `Alternative`, instances should satisfy
`mzero >>= f == mzero` and `m >> mzero == mzero`. Instances in `base` are
`Maybe`, lists and `IO`.

The class exists for historical reasons, and [[control-applicative:Alternative]]
covers most uses. [[mfilter]] and `msum` are the functions that still need
it.

```haskell
>>> mzero :: Maybe Int
Nothing
>>> [1, 2] `mplus` [3]
[1,2,3]
>>> msum [Nothing, Just 1, Just 2]
Just 1
```

see: control-applicative:Alternative, mfilter, guard

@method mzero
mzero :: MonadPlus m => m a

Returns the failing computation. It is the same as `empty`.

```haskell
>>> mzero :: [Int]
[]
>>> Just 1 >> (mzero :: Maybe Int)
Nothing
```

see: control-applicative:empty, guard

@method mplus
mplus :: MonadPlus m => m a -> m a -> m a

Combines two computations, trying the left and then the right. It is the same as `<|>`.

```haskell
>>> Nothing `mplus` Just 1
Just 1
>>> [1] `mplus` [2]
[1,2]
```

see: control-applicative:<|>

## MonadFix

@class MonadFix
class Monad m => MonadFix m
module: Control.Monad.Fix

Monads that support recursive bindings, where an action can use its own result.

The single method is [[mfix]]. It is what `mdo` and `rec` blocks from the
`RecursiveDo` extension desugar to. Instances in `base` include `Maybe`,
`Either e`, lists, `IO`, `ST s`, functions and `Identity`. The laws are
technical, and the main requirement is that `mfix` ties the knot without
running the action more than once.

```haskell
{-# LANGUAGE RecursiveDo #-}

data Node = Node Int (IORef Node)

>>> :{
>>> rec r <- newIORef (Node 1 r)
>>> :}
>>> Node v next <- readIORef r
>>> v
1
```

The example builds an `IORef` that points to a node containing the same
`IORef`, which needs the reference before it exists.

see: mfix, data-function:fix, do-notation:

@method mfix
mfix :: MonadFix m => (a -> m a) -> m a
module: Control.Monad.Fix

Computes the fixed point of a monadic function, passing the action's own result back as its argument.

`mfix f` runs `f x` where *x* is the eventual result of the same action. The
function must not force *x* before the action finishes, or the computation
diverges or throws. For `Maybe`, if the result is `Nothing` then forcing *x*
throws an exception.

```haskell
>>> fmap (take 5) (mfix (\xs -> Just (1 : xs)))
Just [1,1,1,1,1]
>>> fmap (take 4) (mfix (\xs -> pure (0 : map (+ 1) xs)) :: IO [Int])
[0,1,2,3]
>>> take 3 <$> mfix (\xs -> Right ('a' : xs) :: Either String String)
Right "aaa"
```

see: MonadFix, data-function:fix

## MonadZip

@class MonadZip
class Monad m => MonadZip m
module: Control.Monad.Zip

Monads that can be zipped, used by parallel monad comprehensions.

The methods are [[mzip]], [[mzipWith]] and [[munzip]], and the minimal
complete definition is `mzip` or `mzipWith`. The `MonadComprehensions` and
`ParallelListComp` extensions desugar the `|` branches of a parallel
comprehension to `mzip`. Instances in `base` are lists, `Maybe`, `NonEmpty`,
`Identity` and a few wrapper types. Instances must satisfy
`liftM (f *** g) (mzip ma mb) == mzip (liftM f ma) (liftM g mb)`, and
`munzip` must undo `mzip` when the two arguments have the same shape.

```haskell
{-# LANGUAGE MonadComprehensions, ParallelListComp #-}

>>> [(x, y) | x <- Just 1 | y <- Just 'a']
Just (1,'a')
>>> [x + y | x <- [1, 2, 3] | y <- [10, 20]]
[11,22]
```

see: mzip

@method mzip
mzip :: MonadZip m => m a -> m b -> m (a, b)
module: Control.Monad.Zip

Pairs up the values of two computations.

For lists this is `zip`, which stops at the shorter list. For `Maybe` the
result is `Nothing` unless both arguments are `Just`.

```haskell
>>> mzip [1, 2, 3] "ab"
[(1,'a'),(2,'b')]
>>> mzip (Just 1) (Just 'x')
Just (1,'x')
>>> mzip (Just 1) (Nothing :: Maybe Char)
Nothing
```

see: mzipWith, munzip, data-list:zip

@method mzipWith
mzipWith :: MonadZip m => (a -> b -> c) -> m a -> m b -> m c
module: Control.Monad.Zip

Combines the values of two computations pairwise with a function.

For lists this is `zipWith`.

```haskell
>>> mzipWith (+) [1, 2, 3] [10, 20, 30]
[11,22,33]
>>> mzipWith (+) (Just 1) (Just 2)
Just 3
```

see: mzip, data-list:zipWith

@method munzip
munzip :: MonadZip m => m (a, b) -> (m a, m b)
module: Control.Monad.Zip

Splits a computation of pairs into two computations.

For lists this is `unzip`.

```haskell
>>> munzip [(1, 'a'), (2, 'b')]
([1,2],"ab")
>>> munzip (Just (1, 'a'))
(Just 1,Just 'a')
```

see: mzip, data-list:unzip

## Flattening and lifting

@fn join
join :: Monad m => m (m a) -> m a

Removes one level of monadic structure, running the outer action and then the action it returns.

`join m` is `m >>= id`, and `m >>= f` is `join (fmap f m)`, so a monad can be
defined with `join` and `fmap` instead of `>>=`. For lists `join` is
`concat`. For functions, `join f x` is `f x x`.

```haskell
>>> join [[1, 2], [3]]
[1,2,3]
>>> join (Just (Just 3))
Just 3
>>> join (Just (Nothing :: Maybe Int))
Nothing
>>> join (,) 4
(4,4)
>>> join (pure (putStrLn "inner"))
inner
```

see: >>=, data-foldable:concat

@fn ap
ap :: Monad m => m (a -> b) -> m a -> m b

Applies a function in a monad to a value in the monad, using `>>=`.

`ap` is `<*>` written with the `Monad` methods. Its use is to define `<*>`
in an `Applicative` instance for a type whose `Monad` instance is written
first, as in `(<*>) = ap`.

```haskell
>>> Just (+ 1) `ap` Just 2
Just 3
>>> [(+ 1), (* 10)] `ap` [1, 2]
[2,3,10,20]
```

see: control-applicative:<*>, liftM

@fn liftM
liftM :: Monad m => (a1 -> r) -> m a1 -> m r

Applies a function to the result of an action. It is `fmap` written with the `Monad` methods.

Use `fmap` or `<$>` in ordinary code. `liftM` is useful for defining `fmap`
from an existing `Monad` instance, as in `fmap = liftM`.

```haskell
>>> liftM (+ 1) (Just 2)
Just 3
>>> liftM length ["ab", "c"]
[2,1]
```

see: data-functor:fmap, liftM2

@fn liftM2
liftM2 :: Monad m => (a1 -> a2 -> r) -> m a1 -> m a2 -> m r
liftM3 :: Monad m => (a1 -> a2 -> a3 -> r) -> m a1 -> m a2 -> m a3 -> m r
liftM4 :: Monad m => (a1 -> a2 -> a3 -> a4 -> r) -> m a1 -> m a2 -> m a3 -> m a4 -> m r
liftM5 :: Monad m => (a1 -> a2 -> a3 -> a4 -> a5 -> r) -> m a1 -> m a2 -> m a3 -> m a4 -> m a5 -> m r
alias: liftM3, liftM4, liftM5

Applies a function of two to five arguments to the results of that many actions, run left to right.

These are the `Monad` versions of [[control-applicative:liftA2]] and
[[control-applicative:liftA3]], and they predate `Applicative`. New code
usually writes `liftA2` or `f <$> a <*> b <*> c`.

```haskell
>>> liftM2 (+) [1, 2] [10]
[11,12]
>>> liftM3 (,,) (Just 1) (Just 'a') (Just True)
Just (1,'a',True)
>>> liftM4 (\a b c d -> a + b + c + d) (Just 1) (Just 2) (Just 3) Nothing
Nothing
>>> liftM5 (\a b c d e -> [a, b, c, d, e]) "a" "b" "c" "d" "e"
["abcde"]
```

see: control-applicative:liftA2, control-applicative:liftA3

@fn <$!>
(<$!>) :: Monad m => (a -> b) -> m a -> m b

Applies a function to the result of an action and evaluates the result to weak head normal form.

`f <$!> m` is `m >>= \x -> pure $! f x`. Use it instead of `<$>` when a lazy
result would build up thunks, for example when an `IO` loop keeps updating
an accumulator. It is `infixl 4`.

```haskell
>>> (+ 1) <$!> Just 3
Just 4
>>> length <$!> pure "abc"
3
>>> const 1 <$!> Just (undefined :: Int)
Just 1
>>> (\_ -> undefined :: Int) <$!> Just 1
*** Exception: Prelude.undefined
```

see: data-functor:<$>, prelude-core:$!

## Conditionals

@fn when
when :: Applicative f => Bool -> f () -> f ()

Runs an action if the condition is `True`, and does nothing otherwise.

`when c a` is `if c then a else pure ()`. The action must have type `f ()`,
so wrap other actions in [[data-functor:void]].

```haskell
>>> when True (putStrLn "yes")
yes
>>> when False (putStrLn "yes")
>>> when (3 > 2) Nothing
Nothing
```

see: unless, guard

@fn unless
unless :: Applicative f => Bool -> f () -> f ()

Runs an action if the condition is `False`, and does nothing otherwise.

```haskell
>>> unless False (putStrLn "ran")
ran
>>> unless True (putStrLn "ran")
>>> unless True Nothing
Just ()
```

see: when

@fn guard
guard :: Alternative f => Bool -> f ()

Returns `pure ()` if the condition is `True`, and fails with `empty` if it is `False`.

In a `do` block for `Maybe`, lists or a parser, `guard` stops the current
branch when a condition does not hold. In a list comprehension the same
filtering is written as a bare boolean expression.

```haskell
>>> do { x <- [1 .. 10]; guard (x > 7); pure x }
[8,9,10]
>>> guard True :: Maybe ()
Just ()
>>> guard False :: Maybe ()
Nothing
>>> do { a <- [1 .. 4]; b <- [a .. 4]; guard (a + b == 5); pure (a, b) }
[(1,4),(2,3)]
```

see: when, mfilter, control-applicative:empty

@fn mfilter
mfilter :: MonadPlus m => (a -> Bool) -> m a -> m a

Keeps the values of a computation that satisfy a predicate and replaces the others with `mzero`.

For lists `mfilter` is `filter`. For `Maybe` it turns a `Just` into
`Nothing` when the predicate fails.

```haskell
>>> mfilter even (Just 4)
Just 4
>>> mfilter even (Just 3)
Nothing
>>> mfilter even [1 .. 6]
[2,4,6]
```

see: guard, filterM, data-list:filter

## Loops

@fn forever
forever :: Applicative f => f a -> f b

Repeats an action forever.

The result type is polymorphic because the action never returns normally.
The loop ends only through the applicative's own failure, such as an
exception in `IO`, `Nothing` in `Maybe`, or `Left` in `Either`. Server loops
written with `forever` usually exit through an exception or by killing the
thread.

```haskell
>>> forever Nothing :: Maybe ()
Nothing
>>> forever (Left "stop") :: Either String ()
Left "stop"
>>> r <- newIORef (0 :: Int)
>>> forever (do { n <- readIORef r; when (n >= 3) (ioError (userError "done")); writeIORef r (n + 1) })
*** Exception: user error (done)
>>> readIORef r
3
```

A `forever` loop in a monad that never fails, such as `State`, does not
terminate.

see: replicateM_, control-exception:catch

@fn replicateM
replicateM :: Applicative m => Int -> m a -> m [a]

Runs an action a given number of times and collects the results in a list.

For lists this produces every combination of *n* elements, which is useful
for generating test inputs. A count of zero or less returns `pure []`.

```haskell
>>> replicateM 2 "ab"
["aa","ab","ba","bb"]
>>> replicateM 3 (Just 'x')
Just "xxx"
>>> replicateM 0 "ab"
[""]
>>> r <- newIORef (0 :: Int)
>>> replicateM 3 (modifyIORef r (+ 1) >> readIORef r)
[1,2,3]
```

see: replicateM_, control-applicative:some, data-list:replicate

@fn replicateM_
replicateM_ :: Applicative m => Int -> m a -> m ()

Runs an action a given number of times and discards the results.

```haskell
>>> replicateM_ 2 (putStrLn "hi")
hi
hi
>>> replicateM_ 0 (putStrLn "hi")
>>> replicateM_ 3 (Just 'x')
Just ()
```

see: replicateM, forever

## Folds and traversals

@fn foldM
foldM :: (Foldable t, Monad m) => (b -> a -> m b) -> b -> t a -> m b

Folds a structure from the left with a function that returns an action, running the actions in order.

`foldM f z [x1, x2]` is `f z x1 >>= \z' -> f z' x2`. The first failure stops
the fold, so it is the natural way to write a validation that threads an
accumulator. `foldM` is the same function as `foldlM` from
[[data-foldable:]].

```haskell
step :: Int -> Int -> Maybe Int
step acc x = if x > 0 then Just (acc + x) else Nothing

>>> foldM step 0 [1, 2, 3]
Just 6
>>> foldM step 0 [1, -2, 3]
Nothing
>>> foldM (\acc x -> [acc + x, acc * x]) 1 [2, 3]
[6,9,5,6]
```

see: foldM_, data-foldable:foldlM

@fn foldM_
foldM_ :: (Foldable t, Monad m) => (b -> a -> m b) -> b -> t a -> m ()

Folds a structure from the left with a monadic function, runs the actions for their effects, and discards the result.

```haskell
>>> foldM_ (\acc x -> print (acc + x) >> pure (acc + x)) 0 [1, 2, 3]
1
3
6
```

see: foldM

@fn filterM
filterM :: Applicative m => (a -> m Bool) -> [a] -> m [a]

Keeps the elements of a list for which a monadic predicate returns `True`, running the predicates in order.

With the list monad, a predicate that returns both `True` and `False`
produces every subsequence, which is the usual definition of the power set.

```haskell
>>> filterM (\x -> Just (x > 1)) [1, 2, 3]
Just [2,3]
>>> filterM (\x -> if x < 0 then Nothing else Just (even x)) [1, 2, -3]
Nothing
>>> filterM (const [True, False]) [1, 2, 3]
[[1,2,3],[1,2],[1,3],[1],[2,3],[2],[3],[]]
```

see: mfilter, data-list:filter

@fn zipWithM
zipWithM :: Applicative m => (a -> b -> m c) -> [a] -> [b] -> m [c]

Combines two lists pairwise with a function that returns an action, and collects the results.

The result has the length of the shorter list, as with `zipWith`.

```haskell
safeDiv :: Int -> Int -> Maybe Int
safeDiv a b = if b == 0 then Nothing else Just (a `div` b)

>>> zipWithM safeDiv [10, 20] [2, 5]
Just [5,4]
>>> zipWithM safeDiv [10, 20] [2, 0]
Nothing
>>> zipWithM safeDiv [10, 20, 30] [2]
Just [5]
```

see: zipWithM_, data-list:zipWith

@fn zipWithM_
zipWithM_ :: Applicative m => (a -> b -> m c) -> [a] -> [b] -> m ()

Combines two lists pairwise with a function that returns an action, runs the actions and discards the results.

A common use is numbering lines of output with `zipWithM_ f [1 ..] xs`.

```haskell
>>> zipWithM_ (\i s -> putStrLn (show i ++ ". " ++ s)) [1 ..] ["one", "two"]
1. one
2. two
```

see: zipWithM, data-foldable:forM_

@fn mapAndUnzipM
mapAndUnzipM :: Applicative m => (a -> m (b, c)) -> [a] -> m ([b], [c])

Maps a function that returns an action of pairs over a list, and unzips the results.

`mapAndUnzipM f xs` is `unzip <$> traverse f xs`.

```haskell
>>> mapAndUnzipM (\x -> Just (x, x * 2)) [1, 2, 3]
Just ([1,2,3],[2,4,6])
>>> mapAndUnzipM (\x -> if x > 0 then Just (x, show x) else Nothing) [1, 0]
Nothing
```

see: data-traversable:mapM, data-list:unzip
