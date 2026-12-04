---
title: Transformers Basics
summary: The MonadTrans and MonadIO classes for lifting actions, and the MaybeT transformer.
group: Monads
order: 5
module: Control.Monad.Trans.Class, Control.Monad.IO.Class, Control.Monad.Trans.Maybe
package: transformers
imports: import Control.Monad.Trans.Class; import Control.Monad.IO.Class; import Control.Monad.Trans.Maybe
links: control-monad-state, control-monad-except
---

A *monad transformer* is a type constructor `t` that takes a monad `m` and
returns a new monad `t m` with one extra effect added on top. `StateT s IO`
is `IO` plus a mutable state of type `s`, and `MaybeT IO` is `IO` plus early
exit without a result. The transformer types live in the `transformers`
package, which ships with GHC. The `mtl` package, which also ships with GHC,
builds the classes `MonadState`, `MonadReader`, `MonadWriter` and
`MonadError` on top of them.

The page documents three small modules from `transformers`:

| module | contents |
|---|---|
| `Control.Monad.Trans.Class` | [[MonadTrans]] and [[lift]], for running an action of the inner monad |
| `Control.Monad.IO.Class` | [[MonadIO]] and [[liftIO]], for running an `IO` action at any depth (defined in `base` and re-exported by `transformers`) |
| `Control.Monad.Trans.Maybe` | the [[MaybeT]] transformer |

All three are usually imported unqualified. The `mtl` modules
`Control.Monad.State`, `Control.Monad.Reader` and `Control.Monad.Writer`
re-export `MonadTrans`, `lift`, `MonadIO` and `liftIO`, so code that already
imports one of those does not need these imports.

A stack of transformers is run from the outside in. Each layer has a `run`
function that removes it and returns an action in the monad below, until only
the base monad (usually `IO` or `Identity`) is left:

```haskell
import Control.Monad.State

counter :: MaybeT (StateT Int IO) String
counter = do
  n <- lift get
  lift (put (n + 1))
  liftIO (putStrLn ("count was " ++ show n))
  if n > 0 then pure "positive" else hoistMaybe Nothing

>>> runStateT (runMaybeT counter) 5
count was 5
(Just "positive",6)
>>> runStateT (runMaybeT counter) 0
count was 0
(Nothing,1)
```

With the `mtl` classes, `lift get` can be written as plain `get`, because
`MaybeT` has a `MonadState` instance that does the lifting. The
[[effects]] guide discusses how to choose between concrete stacks and
class constraints.

## Lifting

@class MonadTrans
class (forall m. Monad m => Monad (t m)) => MonadTrans t
module: Control.Monad.Trans.Class

Types `t` such that `t m` is a monad whenever `m` is, with a way to run an action of `m` inside it.

The only method is [[lift]], and it is the minimal complete definition. The
superclass is a quantified constraint, which says that `t m` must be a
`Monad` for every monad `m`. Instances are expected to satisfy two laws:

- `lift . return` = `return`
- `lift (m >>= f)` = `lift m >>= (lift . f)`

In other words, `lift` does not add any effect of its own. Instances exist
for every transformer in `transformers`, including `StateT s`, `ReaderT r`,
`WriterT w`, `ExceptT e`, `MaybeT`, `ContT r` and `IdentityT`.

see: lift, MonadIO

@method lift
lift :: (MonadTrans t, Monad m) => m a -> t m a
module: Control.Monad.Trans.Class

Runs an action of the inner monad `m` as an action of the transformed monad `t m`.

`lift` moves an action up exactly one layer. In a stack of several
transformers you need one `lift` per layer, which is why `IO` actions are
usually run with [[liftIO]] instead.

```haskell
import Control.Monad.State

>>> runStateT (lift (putStrLn "hi") >> modify (+ 1)) 0
hi
((),1)
>>> runMaybeT (lift (pure 'x')) :: IO (Maybe Char)
Just 'x'
```

see: liftIO

@class MonadIO
class Monad m => MonadIO m
module: Control.Monad.IO.Class

Monads in which `IO` actions can be run, at any depth of a transformer stack.

The only method is [[liftIO]], and it is the minimal complete definition.
The laws are the same as for [[lift]]:

- `liftIO . return` = `return`
- `liftIO (m >>= f)` = `liftIO m >>= (liftIO . f)`

`IO` itself is an instance, with `liftIO = id`. Every transformer in
`transformers` has an instance `MonadIO m => MonadIO (t m)`, so any stack
with `IO` at the bottom is a `MonadIO`. Functions that only need to perform
`IO` are often written with a `MonadIO m =>` constraint, so that callers can
use them from any such stack without lifting.

```haskell
import Control.Monad.State

logLine :: MonadIO m => String -> m ()
logLine s = liftIO (putStrLn ("log: " ++ s))

>>> logLine "plain IO"
log: plain IO
>>> evalStateT (logLine "inside StateT") ()
log: inside StateT
```

see: liftIO, MonadTrans

@method liftIO
liftIO :: MonadIO m => IO a -> m a
module: Control.Monad.IO.Class

Runs an `IO` action in any monad that has `IO` at the bottom of its stack.

Unlike [[lift]], which moves an action up one layer, `liftIO` reaches
through every layer at once, so you write the same call however deep the
stack is.

```haskell
import Control.Monad.State

>>> runMaybeT (liftIO (putStrLn "one layer"))
one layer
Just ()
>>> runStateT (runMaybeT (liftIO (putStrLn "two layers"))) 'c'
two layers
(Just (),'c')
```

`liftIO` cannot lift actions that take other actions as arguments, such as
`catch` or `bracket`, because the handler would have to run in `IO`. For
those, use a function such as [[liftCatch]], or a library like `unliftio` or
`exceptions`.

see: lift

## MaybeT

@type MaybeT
newtype MaybeT m a = MaybeT { runMaybeT :: m (Maybe a) }
alias: runMaybeT
module: Control.Monad.Trans.Maybe

Adds to a monad `m` the possibility of stopping early without a result.

`MaybeT m a` wraps an action of type `m (Maybe a)`. The `MaybeT` constructor
builds one from such an action, and the field `runMaybeT` runs it and returns
the `Maybe`. In the `Monad` instance, the first step that produces `Nothing`
stops the computation, and the effects of `m` performed so far remain, so in
`MaybeT IO` any output already printed stays printed.

`MaybeT m` is an `Alternative` and `MonadPlus`, so `empty` and `mzero` stop
the computation and `<|>` tries a second computation when the first returns
`Nothing`. It is also a `MonadFail`, which means a failed pattern match in a
`do` block produces `Nothing`. With `mtl` loaded it has `MonadState`,
`MonadReader`, `MonadWriter` and `MonadError` instances that lift through it.

```haskell
import Control.Applicative

>>> runMaybeT (MaybeT (pure (Just 1)) >> liftIO (putStrLn "after"))
after
Just ()
>>> runMaybeT (hoistMaybe Nothing >> liftIO (putStrLn "skipped"))
Nothing
>>> runMaybeT (empty <|> pure 1) :: IO (Maybe Int)
Just 1
>>> runMaybeT (do { Just x <- pure (Nothing :: Maybe Int); pure x }) :: IO (Maybe Int)
Nothing
```

The following example reads lines until one parses, giving up after three
attempts. It uses `MaybeT` to stop the loop as soon as an attempt succeeds:

```haskell
import Data.Foldable (asum)
import Text.Read (readMaybe)

firstNumber :: [String] -> MaybeT IO Int
firstNumber inputs = asum (map attempt inputs)
  where
    attempt s = do
      liftIO (putStrLn ("trying " ++ s))
      hoistMaybe (readMaybe s)

>>> runMaybeT (firstNumber ["x", "42", "7"])
trying x
trying 42
Just 42
```

If you need to know why a computation stopped, use `ExceptT` from
[[control-monad-except:]] instead.

see: hoistMaybe, control-monad-except:ExceptT

@fn hoistMaybe
hoistMaybe :: Applicative m => Maybe b -> MaybeT m b
module: Control.Monad.Trans.Maybe

Turns a pure `Maybe` value into a `MaybeT` computation that stops on `Nothing`.

`hoistMaybe` is `MaybeT . pure`, and was added in transformers 0.6. It is the usual way to use a function that
returns `Maybe`, such as `lookup` or `readMaybe`, in the middle of a `MaybeT`
block.

```haskell
>>> runMaybeT (hoistMaybe (Just 3)) :: IO (Maybe Int)
Just 3
>>> runMaybeT (hoistMaybe (lookup 'b' (zip "abc" [1 ..])) >>= \n -> pure (n * 10)) :: IO (Maybe Int)
Just 20
>>> runMaybeT (hoistMaybe (lookup 'z' (zip "abc" [1 ..]))) :: IO (Maybe Int)
Nothing
```

see: MaybeT

@fn mapMaybeT
mapMaybeT :: (m (Maybe a) -> n (Maybe b)) -> MaybeT m a -> MaybeT n b
module: Control.Monad.Trans.Maybe

Applies a function to the action inside a `MaybeT`, which may change both the inner monad and the result.

`mapMaybeT f` is `MaybeT . f . runMaybeT`. It is mostly used to change the
base monad of a computation, for example to run a pure computation in `IO`.

```haskell
import Data.Functor.Identity

pureLookup :: MaybeT Identity Int
pureLookup = hoistMaybe (lookup "b" [("a", 1), ("b", 2)])

>>> runMaybeT (mapMaybeT (pure . runIdentity) pureLookup)
Just 2
>>> runMaybeT (mapMaybeT (fmap (fmap (+ 1))) (pure 1)) :: IO (Maybe Int)
Just 2
```

see: MaybeT

@fn maybeToExceptT
maybeToExceptT :: Functor m => e -> MaybeT m a -> ExceptT e m a
module: Control.Monad.Trans.Maybe
alias: exceptToMaybeT

Converts a `MaybeT` computation to an `ExceptT` computation that fails with the given error. `exceptToMaybeT` discards the error instead.

`maybeToExceptT e` replaces `Nothing` with `Left e`, and `exceptToMaybeT`
replaces any `Left` with `Nothing`. The effects of the inner monad are kept
in both directions.

```haskell
import Control.Monad.Except

>>> runExcept (maybeToExceptT "none" (hoistMaybe Nothing)) :: Either String Int
Left "none"
>>> runExcept (maybeToExceptT "none" (pure 5)) :: Either String Int
Right 5
>>> runMaybeT (exceptToMaybeT (throwError "lost")) :: IO (Maybe Int)
Nothing
```

see: control-monad-except:ExceptT

## Lifting control operations

The four functions in this group lift an operation that takes actions as
arguments (a `catch`, a `listen` or a `callCC` of the inner monad) through
`MaybeT`. Their types use synonyms from `Control.Monad.Signatures`:

```haskell no-test
type CallCC m a b  = ((a -> m b) -> m a) -> m a
type Catch e m a   = m a -> (e -> m a) -> m a
type Listen w m a  = m a -> m (a, w)
type Pass w m a    = m (a, w -> w) -> m a
```

When `mtl` is in use, its class instances for `MaybeT` are already defined
with these functions, so you need them only for operations that `mtl` does
not cover, such as `catch` from `Control.Exception`.

@fn liftCatch
liftCatch :: Catch e m (Maybe a) -> Catch e (MaybeT m) a
module: Control.Monad.Trans.Maybe

Lifts an exception handler of the inner monad to `MaybeT`.

The handler sees only exceptions thrown by `m`. A `Nothing` produced by the
protected computation is a normal result and does not reach the handler.

```haskell
import Control.Exception

safeDiv :: Int -> Int -> MaybeT IO Int
safeDiv a b = liftCatch catch
  (liftIO (evaluate (a `div` b)))
  (\e -> liftIO (print (e :: ArithException)) >> hoistMaybe Nothing)

>>> runMaybeT (safeDiv 7 2)
Just 3
>>> runMaybeT (safeDiv 1 0)
divide by zero
Nothing
```

see: liftIO

@fn liftListen
liftListen :: Monad m => Listen w m (Maybe a) -> Listen w (MaybeT m) a
module: Control.Monad.Trans.Maybe

Lifts a `listen` operation of the inner monad to `MaybeT`.

The result pairs the value with the output written by the computation. If
the computation returns `Nothing`, the output is still written to the inner
monad.

```haskell
import qualified Control.Monad.Trans.Writer as W

>>> W.runWriter (runMaybeT (liftListen W.listen (lift (W.tell "ab") >> pure 'x')))
(Just ('x',"ab"),"ab")
```

see: liftPass

@fn liftPass
liftPass :: Monad m => Pass w m (Maybe a) -> Pass w (MaybeT m) a
module: Control.Monad.Trans.Maybe

Lifts a `pass` operation of the inner monad to `MaybeT`.

The function returned by the computation is applied to its output. If the
computation returns `Nothing`, there is no function, and the output is left
unchanged.

```haskell
import qualified Control.Monad.Trans.Writer as W

>>> W.runWriter (runMaybeT (liftPass W.pass (lift (W.tell "ab") >> pure ('x', reverse))))
(Just 'x',"ba")
>>> W.runWriter (runMaybeT (liftPass W.pass (lift (W.tell "ab") >> hoistMaybe Nothing)))
(Nothing,"ab")
```

see: liftListen

@fn liftCallCC
liftCallCC :: CallCC m (Maybe a) (Maybe b) -> CallCC (MaybeT m) a b
module: Control.Monad.Trans.Maybe

Lifts a `callCC` operation of the inner monad to `MaybeT`.

Calling the captured continuation with a value `x` returns from the `callCC`
block with `Just x`, skipping the rest of the block.

```haskell
import qualified Control.Monad.Trans.Cont as C

>>> C.evalCont (runMaybeT (liftCallCC C.callCC (\k -> k 1 >> pure 2)))
Just 1
```

see: liftCatch
