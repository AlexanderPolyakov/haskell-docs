---
title: Control.Monad.Reader
summary: The Reader monad and ReaderT transformer for computations that read a shared environment.
group: Monads
order: 2
module: Control.Monad.Reader
package: mtl
imports: import Control.Monad.Reader
links: monad-transformers
---

`Control.Monad.Reader` provides computations that have read-only access to
an environment of type `r`, such as configuration or a set of handles. A
`Reader r a` is a function `r -> a` whose argument is passed implicitly to
every step, so you do not have to thread the configuration through each call
by hand. The environment can be changed for a sub-computation with
[[local]], but a change never leaks out of it.

The module belongs to the `mtl` package (version 2.3.1), which ships with
GHC. It is imported unqualified:

```haskell no-test
import Control.Monad.Reader
```

The types [[ReaderT]] and [[Reader]] come from the `transformers` package,
and the module re-exports them together with the [[MonadReader]] class from
`mtl`. It also re-exports [[monad-transformers:MonadIO]],
[[monad-transformers:liftIO]], [[monad-transformers:MonadTrans]] and
[[monad-transformers:lift]], which are documented on
[[monad-transformers:]]. Since `mtl` 2.3 the module no longer re-exports
`Control.Monad`, so `when`, `forM_` and similar functions need their own
`import Control.Monad`.

A common way to structure an application is `ReaderT Env IO`, where `Env`
holds the configuration and any mutable references, and every function runs
in that monad or in any monad with a `MonadReader Env` constraint:

```haskell
data Config = Config { verbose :: Bool, name :: String }

greet :: ReaderT Config IO ()
greet = do
  n <- asks name
  v <- asks verbose
  liftIO (putStrLn ("hello, " ++ n))
  if v then liftIO (putStrLn "(verbose mode)") else pure ()

>>> runReaderT greet (Config False "world")
hello, world
>>> runReaderT greet (Config True "reader")
hello, reader
(verbose mode)
```

Functions `r -> a` are themselves an instance of `MonadReader r`, with
[[ask]] as `id`, so the class methods can be used on plain functions too.

## The class

@class MonadReader
class Monad m => MonadReader r m | m -> r

Monads that can read an environment of type `r` and run sub-computations with a modified one.

The methods are [[ask]], [[local]] and [[reader]], and the minimal complete
definition is `local` together with either `ask` or `reader`. The functional
dependency `m -> r` means the monad determines the environment type. The
laws say that `ask` always returns the same value within one `local` scope
and that `local` affects only its argument:

- `local f ask` = `fmap f ask`
- `local f (pure x)` = `pure x`
- `local f . local g` = `local (g . f)`

Instances exist for `ReaderT r m`, for functions `(->) r`, and for every
other `mtl` transformer (`StateT`, `WriterT`, `ExceptT`, `MaybeT`) over a
`MonadReader` base, so `ask` works anywhere in a stack without
[[monad-transformers:lift]].

```haskell
>>> runReader ask 5
5
>>> (do { x <- ask; y <- local (* 10) ask; pure (x, y) }) 3
(3,30)
```

see: ReaderT, ask, local

@method ask
ask :: MonadReader r m => m r

Returns the environment.

```haskell
>>> runReader ask "env"
"env"
>>> runReaderT (ask >>= liftIO . print) 'q'
'q'
```

see: asks, reader

@method local
local :: MonadReader r m => (r -> r) -> m a -> m a

Runs a computation with the environment modified by a function.

The modification applies only to the computation passed as the second
argument. Code that runs after `local` returns sees the original
environment. `local` cannot change the type of the environment. For that,
use [[withReaderT]].

```haskell
>>> runReader (local (+ 1) ask) 5
6
>>> runReader (do { a <- local (* 2) ask; b <- ask; pure (a, b) }) 5
(10,5)
```

see: withReader, ask

@method reader
reader :: MonadReader r m => (r -> a) -> m a
alias: asks

Returns the result of applying a function to the environment. `asks` is the same function under another name.

`reader f` is `fmap f ask`. Since [[Reader]] is a type synonym with no data
constructor, `reader` also serves as its constructor. By convention,
`asks` is used with a record field to read one part of the environment, as
in `asks verbose`.

```haskell
>>> runReader (reader (* 2)) 4
8
>>> runReader (asks length) "abc"
3
>>> runReader (asks fst) (1, 'a')
1
```

see: ask

## The Reader monad

@type Reader
type Reader r = ReaderT r Identity

Represents a pure computation that reads an environment of type `r`.

`Reader r` is [[ReaderT]] over `Identity`. It is equivalent to the function
type `r -> a`, which has the same instances. There is no `Reader` data
constructor, so values are built with [[reader]] or the class methods and run
with [[runReader]].

```haskell
depth :: Reader Int String
depth = do
  d <- ask
  if d >= 2 then pure "deep" else local (+ 1) depth

>>> runReader depth 0
"deep"
```

see: ReaderT, runReader

@fn runReader
runReader :: Reader r a -> r -> a

Runs a reader computation with the given environment and returns its result.

```haskell
>>> runReader (asks (* 2)) 21
42
>>> runReader (mapM (\x -> asks (+ x)) [1, 2, 3]) 10
[11,12,13]
```

see: runReaderT

@fn mapReader
mapReader :: (a -> b) -> Reader r a -> Reader r b

Applies a function to the result of a reader computation.

`mapReader f` is `fmap f` for `Reader`.

```haskell
>>> runReader (mapReader show ask) 5
"5"
```

see: mapReaderT

@fn withReader
withReader :: (r' -> r) -> Reader r a -> Reader r' a

Runs a reader computation in an environment derived from a different one.

Unlike [[local]], `withReader` can change the type of the environment. The
function converts the outer environment into the one the computation
expects, which lets a function that needs part of the configuration run
inside a computation that has all of it.

```haskell
>>> runReader (withReader length ask) "abcd"
4
```

see: withReaderT, local

## The ReaderT transformer

@type ReaderT
newtype ReaderT r m a = ReaderT { runReaderT :: r -> m a }
alias: runReaderT

Adds a read-only environment of type `r` to the monad `m`.

A `ReaderT r m a` is a function from the environment to an action in `m`.
The `ReaderT` constructor wraps such a function and the field `runReaderT`
unwraps it, so `runReaderT m r` runs `m` with the environment `r`. Because
the environment never changes during a step, `ReaderT` adds no cost to
sequencing beyond passing one argument. It also has no state that an
exception could discard, so an exception thrown in `ReaderT r IO` behaves as
it would in plain `IO`. This is one reason `ReaderT Env IO` is a popular
application monad.

`ReaderT r m` has the same `Functor`, `Applicative`, `Alternative`, `Monad`,
`MonadPlus`, `MonadFail` and [[MonadIO]] instances as `m`.

```haskell
>>> runReaderT (asks (+ 1)) 41 :: Maybe Int
Just 42
>>> runReaderT (ReaderT (\r -> [r, r * 2])) 5
[5,10]
>>> runReaderT (ask >>= \r -> lift (putStrLn r)) "from env"
from env
```

see: Reader, MonadReader

@fn mapReaderT
mapReaderT :: (m a -> n b) -> ReaderT r m a -> ReaderT r n b

Applies a function to the inner action of a reader computation, which can change the inner monad and the result.

```haskell
>>> runReaderT (mapReaderT (fmap show) ask) 3 :: Maybe String
Just "3"
>>> runReaderT (mapReaderT (\m -> [m, Nothing]) (asks (+ 1))) 1
[Just 2,Nothing]
```

see: mapReader

@fn withReaderT
withReaderT :: (r' -> r) -> ReaderT r m a -> ReaderT r' m a

Runs a `ReaderT` computation in an environment derived from a different one.

This is [[withReader]] for any inner monad. It can change the type of the
environment, which [[local]] cannot.

```haskell
>>> runReaderT (withReaderT length (asks (+ 1))) "ab" :: Maybe Int
Just 3
```

see: withReader, local
