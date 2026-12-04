---
title: IO and Monad Transformers
summary: IO actions as values, mutable references, the ST monad, and monad transformer stacks with transformers and mtl.
group: Concepts
order: 4
imports: import Control.Monad; import Data.IORef
links: data-ioref, control-monad-st, monad-transformers, control-monad-reader, control-monad-state, control-monad-except
---

A value of type `IO a` is a description of an action that can interact with
the outside world and then produce an `a`. Evaluating such a value does not
perform the action. The runtime performs exactly one action, `main`, and every
other action runs because `main` was built from it with `>>=`, `do` and the
other `Monad` operations.

```haskell
greet :: IO ()
greet = putStrLn "hello"

>>> let actions = [greet, greet]
>>> length actions
2
>>> sequence_ actions
hello
hello
```

Building the list `actions` printed nothing. The two greetings appear only
when `sequence_` combines them into one action and GHCi runs it. Because
actions are ordinary values, you can store them in data structures, pass
them to functions, and write your own control structures, such as a retry
loop, as plain functions.

A function whose type does not mention `IO` cannot perform input or output.
The type checker enforces this, so a signature such as
`parse :: Text -> Either Error Config` tells the reader that `parse` reads no
files and depends only on its argument. The usual design is a pure core with
a thin layer of `IO` around it.

## main and running programs

A program's entry point is `main :: IO ()` in the module `Main`. Its result
is discarded, and the program exits with status 0 when `main` returns, or
with status 1 if an exception escapes it. Use `exitWith` from
[[system-exit:]] for other codes.

```haskell no-test
module Main (main) where

import System.Environment (getArgs)

main :: IO ()
main = do
  args <- getArgs
  case args of
    [name] -> putStrLn ("hello, " ++ name)
    _ -> putStrLn "usage: greet NAME"
```

GHCi runs any `IO` action you type at the prompt and prints its result if
the result type has a `Show` instance other than `()`. Inside `do`, `x <- act`
runs *act* and binds its result, while `let x = act` only names the action.

```haskell
>>> x <- pure (2 + 3) :: IO Int
>>> x * 10
50
>>> let twice act = act >> act
>>> twice (putStrLn "hi")
hi
hi
```

There is no function `IO a -> a` in ordinary code. `unsafePerformIO` from
`System.IO.Unsafe` exists for library authors who can prove that an action
behaves like a pure value, and it breaks the guarantees above when used for
anything else.

## Mutable references

Haskell variables are immutable. When a program needs mutable state, it
creates a mutable cell explicitly, and every read and write of the cell is
an `IO` action. `IORef` from `Data.IORef` is the simplest such cell.

```haskell
>>> r <- newIORef (0 :: Int)
>>> modifyIORef' r (+ 5)
>>> writeIORef r 7 >> modifyIORef' r (* 2)
>>> readIORef r
14
>>> atomicModifyIORef' r (\n -> (n + 1, n))
14
>>> readIORef r
15
```

`modifyIORef` without the prime stores the new value as a thunk, which can
build up a chain of unevaluated updates (see [[laziness:]]), so the primed
versions are the usual choice. `atomicModifyIORef'` updates the cell
atomically with respect to other threads and returns an extra result. For
state shared between threads that needs more than one reference updated
together, use `MVar` or STM (see [[concurrency:]]). [[data-ioref:]] documents
the module.

### ST

The `ST` monad from `Control.Monad.ST` gives you mutable references and
arrays inside a computation whose result is pure. `runST` runs the
computation and returns its result, and its type, `(forall s. ST s a) -> a`,
prevents any `STRef` from escaping, so callers cannot observe the mutation.

```haskell
import Control.Monad.ST
import Data.STRef

sumST :: [Int] -> Int
sumST xs = runST $ do
  acc <- newSTRef 0
  forM_ xs $ \x -> modifySTRef' acc (+ x)
  readSTRef acc

fibST :: Int -> Integer
fibST n = runST $ do
  a <- newSTRef 0
  b <- newSTRef 1
  replicateM_ n $ do
    x <- readSTRef a
    y <- readSTRef b
    writeSTRef a y
    writeSTRef b $! x + y
  readSTRef a

>>> sumST [1 .. 100]
5050
>>> fibST 90
2880067194370816120
>>> :t runST
runST :: (forall s. ST s a) -> a
```

`sumST` and `fibST` are pure functions, and nothing outside them can tell
that they use mutation. `ST` is the usual choice for algorithms that are
clearer or faster with in-place updates, such as union-find or sorting a
mutable array from the `array` or `vector` packages. See
[[control-monad-st:]].

## Monad transformers

Each monad provides one kind of effect. `Reader r` gives read-only access to
an environment, `State s` threads a value that can be read and replaced, and
`Either e` (or `Except e`) allows early exit with an error. A *monad
transformer* adds one of these effects on top of another monad, so a program
that needs configuration, state, errors and `IO` can use a *stack* such as
`ReaderT Config (StateT Int (ExceptT String IO))`.

The transformers ship with GHC in two packages:

- `transformers` defines the types (`ReaderT`, `StateT`, `ExceptT`,
  `WriterT`, `MaybeT` and others), their `run` functions, and `lift`.
- `mtl` re-exports those types and adds a class for each effect
  (`MonadReader`, `MonadState`, `MonadError`, `MonadWriter`), so that
  operations like `ask`, `get` and `throwError` work at any depth of the
  stack without explicit lifting.

The table lists the common transformers and what running them returns.

| transformer | effect | operations | run function |
|---|---|---|---|
| `ReaderT r m a` | read an environment | `ask`, `asks`, `local` | `runReaderT :: ReaderT r m a -> r -> m a` |
| `StateT s m a` | read and replace a state | `get`, `put`, `modify'`, `gets` | `runStateT :: StateT s m a -> s -> m (a, s)` |
| `ExceptT e m a` | fail with an error | `throwError`, `catchError` | `runExceptT :: ExceptT e m a -> m (Either e a)` |
| `WriterT w m a` | append to an output | `tell` | `runWriterT :: WriterT w m a -> m (a, w)` |
| `MaybeT m a` | fail without an error value | `empty`, `<|>` | `runMaybeT :: MaybeT m a -> m (Maybe a)` |

`Reader r`, `State s`, `Except e` and `Writer w` are type synonyms for the
same transformers applied to `Identity`, which is the monad with no effects.

### A stack

The following program sums numbers while checking them against a limit from
a configuration. It reads the configuration with `asks`, keeps the running
total in the state, stops with `throwError`, and prints with `liftIO`.

```haskell
import Control.Monad.Reader
import Control.Monad.State
import Control.Monad.Except

newtype Config = Config { limit :: Int }

type App = ReaderT Config (StateT Int (ExceptT String IO))

addItem :: Int -> App ()
addItem x = do
  lim <- asks limit
  total <- get
  when (total + x > lim) $
    throwError ("over the limit at " ++ show x)
  put (total + x)
  liftIO (putStrLn ("added " ++ show x))

runApp :: Config -> App a -> IO (Either String (a, Int))
runApp cfg app = runExceptT (runStateT (runReaderT app cfg) 0)

>>> runApp (Config 10) (mapM_ addItem [1, 2, 3])
added 1
added 2
added 3
Right ((),6)
>>> runApp (Config 4) (mapM_ addItem [1, 2, 3])
added 1
added 2
Left "over the limit at 3"
```

The run functions are applied from the outside of the stack inward, so the
outermost transformer, `ReaderT`, is run first and the innermost, `ExceptT`,
last. Each one removes a layer and changes the result type. `mtl` 2.3, which
ships with GHC 9.6, no longer re-exports `Control.Monad`, so `when` needs its
own import.

### Order matters

The order of the layers decides how effects interact. With `StateT` over
`Either`, an error discards the state. With `ExceptT` over `State`, the state
reached before the error is kept.

```haskell
import Control.Monad.State
import Control.Monad.Except

bump :: (MonadState Int m, MonadError String m) => m ()
bump = modify (+ 1) >> modify (+ 1) >> throwError "stop"

>>> runStateT bump 0 :: Either String ((), Int)
Left "stop"
>>> runState (runExceptT bump) 0
(Left "stop",2)
```

`bump` is written against the `mtl` classes and does not name a stack, so
the caller chooses one, and the two calls above give it two different
semantics.

## mtl classes and transformers

There are two common ways to write code that uses a stack. With concrete
types, every function names the stack, like `App` above. With `mtl` classes,
a function states only the effects it needs as constraints, and it works in
any stack that provides them.

```haskell
import Control.Monad.State

tick :: (MonadState Int m, MonadIO m) => m ()
tick = do
  modify' (+ 1)
  n <- get
  liftIO (putStrLn ("tick " ++ show n))

>>> execStateT (tick >> tick) 10
tick 11
tick 12
12
```

Concrete stacks give simpler type errors and do not depend on GHC
specializing class-polymorphic code for speed. `mtl` constraints document
which effects a function uses, and they let tests run the same code in a
different monad. Both styles are common, and a codebase usually picks one.

### lift and liftIO

`lift` from `Control.Monad.Trans.Class` takes an action of the monad one
layer down and runs it in the transformer. `liftIO` from
`Control.Monad.IO.Class` lifts an `IO` action through any number of layers,
as long as `IO` is at the bottom. With `mtl` classes you rarely need `lift`,
because operations like `get` already reach the right layer, but `IO`
actions still need `liftIO`.

```haskell
import Control.Monad.State

countdown :: StateT Int IO ()
countdown = do
  n <- get
  when (n > 0) $ do
    lift (print n)
    put (n - 1)
    countdown

>>> evalStateT countdown 3
3
2
1
>>> :t liftIO
liftIO :: MonadIO m => IO a -> m a
```

See [[monad-transformers:]] for `lift`, `liftIO` and `MaybeT`, and
[[control-monad-state:]], [[control-monad-reader:]],
[[control-monad-except:]] and [[control-monad-writer:]] for each effect.

### Performance and laziness

`Control.Monad.State` exports the lazy `StateT`, whose state is not forced
between steps. Use `modify'` instead of `modify`, or import
`Control.Monad.State.Strict`, when the state is updated in a long loop. The
`WriterT` from `Control.Monad.Writer` leaks space for most uses, because its
log is combined lazily. `Control.Monad.Writer.CPS` and a `StateT` holding the
log avoid this.

## The ReaderT-IO pattern

Many applications avoid deep stacks and use a single layer, `ReaderT Env IO`.
The environment holds the configuration and any mutable state, in `IORef`s
or `TVar`s, and errors are ordinary exceptions. This is often called the
*ReaderT pattern*.

```haskell
import Control.Monad.Reader

data Env = Env
  { envName :: String
  , envCounter :: IORef Int
  }

type App = ReaderT Env IO

incr :: App Int
incr = do
  ref <- asks envCounter
  liftIO (atomicModifyIORef' ref (\n -> (n + 1, n + 1)))

hello :: App ()
hello = do
  name <- asks envName
  n <- incr
  liftIO (putStrLn (name ++ " " ++ show n))

>>> ref <- newIORef (0 :: Int)
>>> runReaderT (hello >> hello) (Env "request" ref)
request 1
request 2
>>> readIORef ref
2
```

The pattern has some practical advantages over a stack with `StateT` and
`ExceptT`:

- State in an `IORef` survives exceptions, while a `StateT` state is lost
  when an exception unwinds past it.
- `ReaderT Env IO` works with functions that take `IO` callbacks, such as
  `bracket`, `catch` and `forkIO`, because the environment can be passed to
  the callback and the reader run again inside it. The `unliftio` package
  packages this as `withRunInIO`.
- Threads can share the environment, and the `IORef`s or `TVar`s in it give
  them shared state with defined semantics.

`ExceptT` over `IO` has a further problem. Code in it can fail in two ways,
through `throwError` and through `IO` exceptions, and handlers for one do
not catch the other. With the ReaderT pattern, all failures are exceptions
and are handled with [[control-exception:]]. Pure code still uses `Either`
and `Maybe` for expected errors. See [[errors:]] for that division.
