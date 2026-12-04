---
title: Control.Monad.State
summary: The State monad and StateT transformer for computations that thread a value through each step.
group: Monads
order: 1
module: Control.Monad.State
package: mtl
imports: import Control.Monad.State
links: monad-transformers
---

`Control.Monad.State` provides computations that carry a state value from
one step to the next. A `State s a` computation takes an initial state of
type `s` and returns a result of type `a` together with the final state, so
it is a function `s -> (a, s)` with the plumbing hidden by the `Monad`
instance. Nothing is mutated. Each step receives the state produced by the
previous one.

The module belongs to the `mtl` package (version 2.3.1), which ships with
GHC. It is imported unqualified:

```haskell no-test
import Control.Monad.State
```

The types [[StateT]] and [[State]] come from the `transformers` package, and
the module re-exports them together with the [[MonadState]] class from `mtl`.
It also re-exports [[monad-transformers:MonadIO]], [[monad-transformers:liftIO]],
[[monad-transformers:MonadTrans]] and [[monad-transformers:lift]], which are
documented on [[monad-transformers:]]. Since `mtl` 2.3 the module no longer
re-exports `Control.Monad`, so functions such as `when`, `forM_` and
`replicateM_` need their own `import Control.Monad`.

```haskell
import Control.Monad (forM_, when)

labels :: [String] -> State Int [String]
labels names = do
  forM_ names $ \_ -> modify (+ 1)
  n <- get
  when (n > 2) (put 0)
  pure [show i ++ ". " ++ s | (i, s) <- zip [1 :: Int ..] names]

>>> runState (labels ["a", "b"]) 0
(["1. a","2. b"],2)
>>> runState (labels ["a", "b", "c"]) 0
(["1. a","2. b","3. c"],0)
```

## Lazy and strict variants

This module re-exports `Control.Monad.State.Lazy`. Its `>>=` does not force
the pair of result and state, so a computation can produce part of its
result before the rest has run, and a step whose result is unused is never
evaluated at all. `Control.Monad.State.Strict` has the same interface with a
`>>=` that evaluates each step to the pair. Neither variant evaluates the
state value itself, so long chains of `modify` build thunks in both; use
[[modify']] to avoid that.

```haskell
import qualified Control.Monad.State.Strict as S

>>> take 5 (evalState (mapM (\x -> state (\s -> (s, s + x))) [1 ..]) 0)
[0,1,3,6,10]
>>> execState (put 1 >> undefined >> put 2) 0
2
>>> S.execState (S.put 1 >> undefined >> S.put 2) 0
*** Exception: Prelude.undefined
```

The strict variant is the better default for loops that run many steps.
The lazy one is needed only when the result is consumed incrementally, as in
the infinite `mapM` above.

## The class

@class MonadState
class Monad m => MonadState s m | m -> s

Monads that carry a state of type `s` that can be read and replaced.

The methods are [[get]], [[put]] and [[state]], and the minimal complete
definition is either `state` or both `get` and `put`. The functional
dependency `m -> s` means the monad determines the state type, so `get`
needs no annotation once the monad is known. The laws are the expected ones:

- `put s >> get` = `put s >> return s`
- `get >>= put` = `return ()`
- `put s1 >> put s2` = `put s2`

The base instance is `Monad m => MonadState s (StateT s m)`. Every other
transformer in `mtl`'s scope (`ReaderT`, `WriterT`, `ExceptT`, `MaybeT`)
passes `MonadState` through, so `get` works in a stack such as
`ExceptT e (StateT s IO)` without [[monad-transformers:lift]]. Writing
functions against `MonadState s m =>` instead of a concrete `State s` lets
them run in any such stack.

```haskell
tick :: MonadState Int m => m Int
tick = do
  n <- get
  put (n + 1)
  pure n

>>> runState (tick >> tick >> tick) 0
(2,3)
>>> runStateT tick 10
(10,11)
```

see: StateT, get, put

@method get
get :: MonadState s m => m s

Returns the current state.

```haskell
>>> runState get 'x'
('x','x')
>>> evalState (fmap (* 2) get) 21
42
```

see: gets, put

@method put
put :: MonadState s m => s -> m ()

Replaces the state with the given value.

Like all state updates, `put` does not evaluate the new state, so the value
is stored as a thunk until something forces it.

```haskell
>>> runState (put 5) 0
((),5)
>>> execState (put 1 >> put 2) 0
2
```

see: modify, get

@method state
state :: MonadState s m => (s -> (a, s)) -> m a

Runs a function from the current state to a result and a new state.

`state` embeds a plain state-transition function into the monad, and since
[[State]] is a type synonym with no constructor of its own, it also takes
the place of a `State` constructor. Any function of the shape `s -> (a, s)`,
such as `splitAt n` or a random number generator's step function, can be
passed to it directly.

```haskell
>>> runState (state (\s -> (s, s + 1))) 10
(10,11)
>>> evalState (mapM (\n -> state (splitAt n)) [2, 3]) "abcdefg"
["ab","cde"]
```

see: get, put

## Querying and updating

@fn gets
gets :: MonadState s m => (s -> a) -> m a

Returns the result of applying a function to the current state.

`gets f` is `fmap f get`. It is commonly used with a record field to read
one part of a larger state.

```haskell
>>> evalState (gets length) "hello"
5
>>> evalState (gets fst) (1, 'a')
1
```

see: get

@fn modify
modify :: MonadState s m => (s -> s) -> m ()
alias: modify'

Applies a function to the state. `modify'` also evaluates the new state to weak head normal form.

`modify` leaves the new state unevaluated, so updating a counter many times
builds a chain of thunks that is evaluated only when the state is used. On
large loops this wastes memory and can overflow the stack. `modify'` forces
each new state, which keeps a counter or an accumulator at constant size.
Use `modify'` unless you need the laziness.

```haskell
import Control.Monad (forM_)

>>> execState (modify (+ 1)) 41
42
>>> execState (forM_ [1 .. 100000] (\x -> modify' (+ x))) 0
5000050000
>>> execState (modify (const undefined) >> put 'a') 'z'
'a'
```

`modify'` evaluates only to weak head normal form, so a tuple or record
state still keeps its fields lazy.

see: put, gets

## The State monad

@type State
type State s = StateT s Identity

Represents a pure computation with a state of type `s`.

`State s` is [[StateT]] over `Identity`, so every `StateT` function works on
it. There is no `State` data constructor. Build values with [[state]] or with
the [[MonadState]] methods, and run them with [[runState]], [[evalState]] or
[[execState]].

```haskell
counter :: State Int Int
counter = state (\n -> (n, n + 1))

>>> runState (counter >> counter) 0
(1,2)
```

see: StateT, runState

@fn runState
runState :: State s a -> s -> (a, s)
alias: evalState, execState

Runs a state computation from an initial state. `runState` returns the result and the final state, `evalState` only the result and `execState` only the state.

```haskell
>>> runState (modify (+ 1) >> gets show) 41
("42",42)
>>> evalState (modify (+ 1) >> gets show) 41
"42"
>>> execState (modify (+ 1) >> gets show) 41
42
```

see: runStateT

@fn mapState
mapState :: ((a, s) -> (b, s)) -> State s a -> State s b

Applies a function to the result and final state of a computation.

```haskell
>>> runState (mapState (\(a, s) -> (show a, s + 1)) get) 5
("5",6)
```

see: mapStateT, withState

@fn withState
withState :: (s -> s) -> State s a -> State s a

Applies a function to the state before running a computation.

`withState f m` is `modify f >> m`.

```haskell
>>> runState (withState (* 2) get) 5
(10,10)
```

see: withStateT, modify

## The StateT transformer

@type StateT
newtype StateT s m a = StateT { runStateT :: s -> m (a, s) }
alias: runStateT

Adds a state of type `s` to the monad `m`.

A `StateT s m a` is a function from an initial state to an action in `m`
that returns the result and the final state. The `StateT` constructor wraps
such a function, and the field `runStateT` unwraps it, so `runStateT m s`
runs `m` from the state `s`. Each step runs the effects of `m` in order and
passes the state along. If `m` can fail or branch, the state is lost or
duplicated with it, because it lives inside each `m` result.

`StateT s m` is a `Monad` when `m` is, and is a [[MonadIO]] when `m` is. It
is an `Alternative` and `MonadPlus` when `m` is a `MonadPlus`.

```haskell
>>> runStateT (lift (putStrLn "hi") >> modify (+ 1)) 0
hi
((),1)
>>> runStateT (StateT (\s -> [(s, s + 1), (s * 10, s)]) >>= \x -> modify (+ x)) 1
[((),3),((),11)]
>>> runStateT (gets (* 2)) 21 :: Maybe (Int, Int)
Just (42,21)
```

see: State, MonadState

@fn evalStateT
evalStateT :: Monad m => StateT s m a -> s -> m a
alias: execStateT

Runs a `StateT` computation and returns only its result. `execStateT` returns only the final state.

These are [[runStateT]] followed by `fmap fst` or `fmap snd`.

```haskell
>>> evalStateT (gets (* 2)) 21 :: Maybe Int
Just 42
>>> execStateT (put 3) 0 :: Maybe Int
Just 3
>>> execStateT (liftIO (putStrLn "running") >> modify (++ "!")) "done"
running
"done!"
```

see: runStateT, runState

@fn mapStateT
mapStateT :: (m (a, s) -> n (b, s)) -> StateT s m a -> StateT s n b

Applies a function to the inner action of a computation, which can change the inner monad, the result or the state.

The function receives the action that the computation produces for each
initial state. A common use is to move a `State` computation into another
base monad.

```haskell
import Data.Functor.Identity

>>> runStateT (mapStateT (Just . runIdentity) (modify (+ 1))) 1
Just ((),2)
>>> runStateT (mapStateT (fmap (\(a, s) -> (a * 2, s))) get) 4 :: Maybe (Int, Int)
Just (8,4)
```

see: mapState

@fn withStateT
withStateT :: (s -> s) -> StateT s m a -> StateT s m a

Applies a function to the state before running a computation.

```haskell
>>> runStateT (withStateT (+ 1) get) 1 :: Maybe (Int, Int)
Just (2,2)
```

see: withState
