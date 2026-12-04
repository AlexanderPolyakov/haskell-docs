---
title: Control.Monad.Except
summary: The MonadError class and ExceptT transformer for computations that can fail with a typed error.
group: Monads
order: 4
module: Control.Monad.Except
package: mtl
imports: import Control.Monad.Except
links: monad-transformers, control-monad-state
---

`Control.Monad.Except` provides computations that can stop with an error
value of a type you choose, and handlers that catch such errors. It is the
monadic form of `Either e`. A computation either produces a result or
throws an `e`, and the first throw skips the rest of the computation until a
[[catchError]] handles it. The errors are ordinary values and do not
interact with the runtime exceptions of [[control-exception:]].

The module belongs to the `mtl` package (version 2.3.1), which ships with
GHC. It is imported unqualified:

```haskell no-test
import Control.Monad.Except
```

The types [[ExceptT]] and [[Except]] come from the `transformers` package,
and the module re-exports them together with the [[MonadError]] class from
`mtl`. Unlike the State, Reader and Writer modules, it does not re-export
[[monad-transformers:MonadIO]], [[monad-transformers:liftIO]] or
[[monad-transformers:lift]], so a computation in `ExceptT e IO` needs
`import Control.Monad.IO.Class` or another `mtl` module for `liftIO`. Since
`mtl` 2.3 the module also no longer re-exports `Control.Monad`.

```haskell
import Control.Monad.IO.Class
import Text.Read (readMaybe)

parseAge :: String -> ExceptT String IO Int
parseAge s = do
  n <- maybe (throwError ("not a number: " ++ s)) pure (readMaybe s)
  if n < 0 then throwError "negative age" else pure ()
  liftIO (putStrLn ("parsed " ++ show n))
  pure n

>>> runExceptT (parseAge "42")
parsed 42
Right 42
>>> runExceptT (parseAge "x")
Left "not a number: x"
>>> runExceptT (parseAge "-1" `catchError` \_ -> pure 0)
Right 0
```

## Errors and state

When `ExceptT` is combined with [[control-monad-state:StateT]], the order of
the layers decides what happens to the state when an error is caught. With
`StateT s (Except e)`, the state lives inside the `Either`, so a throw
discards the state changes made since the `catchError` began. With
`ExceptT e (State s)`, the state is outside the `Either` and those changes
survive:

```haskell
import Control.Monad.State

>>> runExcept (runStateT ((put 1 >> throwError "e") `catchError` \_ -> get) 0) :: Either String (Int, Int)
Right (0,0)
>>> runState (runExceptT ((put 1 >> throwError "e") `catchError` \_ -> get)) 0 :: (Either String Int, Int)
(Right 1,1)
```

## The class

@class MonadError
class Monad m => MonadError e m | m -> e

Monads that can throw errors of type `e` and catch them.

The methods are [[throwError]] and [[catchError]], and both are required.
The functional dependency `m -> e` means the monad determines the error
type. The laws are the expected ones:

- `throwError e >>= f` = `throwError e`
- `catchError (throwError e) h` = `h e`
- `catchError (pure x) h` = `pure x`

Instances:

| monad | error type |
|---|---|
| `ExceptT e m` | `e` |
| `Either e` | `e` |
| `Maybe` | `()` |
| `IO` | `IOException` |
| `StateT s m`, `ReaderT r m`, `WriterT w m`, `MaybeT m` | the error type of `m` |

The `IO` instance catches only `IOException`, so other exceptions such as
`ArithException` or `ErrorCall` pass through `catchError`. For those, use
`catch` from [[control-exception:]].

```haskell
>>> throwError "e" :: Either String Int
Left "e"
>>> throwError () :: Maybe Int
Nothing
>>> catchError Nothing (\() -> Just 1)
Just 1
```

see: ExceptT, throwError, catchError

@method throwError
throwError :: MonadError e m => e -> m a

Stops the computation with an error.

The rest of the computation is skipped up to the nearest enclosing
[[catchError]], or to the `run` function of the error layer if there is no
handler.

```haskell
import Control.Monad.Trans.Class (lift)

>>> runExcept (throwError "bad" >> pure 1) :: Either String Int
Left "bad"
>>> runExceptT (throwError "early" >> lift (putStrLn "skipped")) :: IO (Either String ())
Left "early"
```

see: catchError, liftEither

@method catchError
catchError :: MonadError e m => m a -> (e -> m a) -> m a
alias: handleError

Runs a computation and, if it throws, runs the handler with the error. `handleError` takes the handler first.

The handler can return a result, which replaces the failed computation, or
throw again, possibly with a different error. A computation that does not
throw is returned unchanged. `handleError` is `flip catchError`, which
reads better when the handler is short and the computation is a long `do`
block.

```haskell
>>> runExcept (throwError "bad" `catchError` (\e -> pure (length e))) :: Either String Int
Right 3
>>> runExcept (pure 1 `catchError` (\_ -> pure 0)) :: Either String Int
Right 1
>>> runExcept (handleError (\e -> pure (length e)) (throwError "bad")) :: Either String Int
Right 3
```

see: tryError, throwError

## Working with errors

@fn liftEither
liftEither :: MonadError e m => Either e a -> m a

Returns the value from a `Right` and throws the error from a `Left`.

`liftEither` is the usual way to use a function that returns `Either` in a
[[MonadError]] computation.

```haskell
>>> runExcept (liftEither (Right 2) >>= \x -> pure (x + 1)) :: Either String Int
Right 3
>>> runExcept (liftEither (Left "x")) :: Either String Int
Left "x"
```

see: tryError, throwError

@fn tryError
tryError :: MonadError e m => m a -> m (Either e a)

Runs a computation and returns its error as a `Left` value instead of throwing it.

`tryError` is the inverse of [[liftEither]], so `tryError m >>= liftEither`
is `m`.

```haskell
>>> runExcept (tryError (throwError "x")) :: Either String (Either String Int)
Right (Left "x")
>>> runExcept (tryError (pure 1)) :: Either String (Either String Int)
Right (Right 1)
```

see: catchError, liftEither

@fn withError
withError :: MonadError e m => (e -> e) -> m a -> m a

Runs a computation and applies a function to any error it throws.

The function cannot change the error type, because the computation and the
result run in the same monad. To change the type, use [[modifyError]] or
[[withExceptT]].

```haskell
>>> runExcept (withError (++ "!") (throwError "x")) :: Either String Int
Left "x!"
>>> runExcept (withError (++ "!") (pure 1)) :: Either String Int
Right 1
```

see: modifyError, withExceptT

@fn modifyError
modifyError :: MonadError e' m => (e -> e') -> ExceptT e m a -> m a

Runs an `ExceptT e m` computation and rethrows its error in `m`, converted with the given function.

`modifyError` removes an `ExceptT` layer whose error type differs from that
of the surrounding monad. A typical use is to call a function that throws a
specific error type from code that uses a more general one.

```haskell
inner :: ExceptT Int (Except String) Int
inner = throwError 3

>>> runExcept (modifyError show inner)
Left "3"
>>> runExcept (modifyError show (pure 7 :: ExceptT Int (Except String) Int))
Right 7
```

see: withError, withExceptT

@fn mapError
mapError :: (MonadError e m, MonadError e' n) => (m (Either e a) -> n (Either e' b)) -> m a -> n b

Runs a computation in one error monad and converts the outcome to another error monad.

The function receives the computation with its error caught as a `Left`
(as by [[tryError]]) and must produce an action in the target monad, whose
`Left` is then thrown there. This lets one function change the monad, the
error type and the result type together.

```haskell
import Data.Bifunctor (first)

toLength :: Either String (Either String a) -> Either Int (Either Int a)
toLength = either (Left . length) (Right . first length)

>>> mapError toLength (Left "abc" :: Either String Int)
Left 3
>>> mapError toLength (Right 5 :: Either String Int)
Right 5
```

see: modifyError, mapExceptT

## The Except monad

@type Except
type Except e = ExceptT e Identity

Represents a pure computation that can fail with an error of type `e`.

`Except e` is [[ExceptT]] over `Identity`, and it is equivalent to
`Either e`. It is mostly useful as the bottom of a transformer stack. As a
standalone monad, `Either e` serves the same purpose with less wrapping.

```haskell
>>> runExcept (pure 1 :: Except String Int)
Right 1
```

see: ExceptT, runExcept

@fn runExcept
runExcept :: Except e a -> Either e a

Runs a pure error computation and returns its outcome as an `Either`.

```haskell
>>> runExcept (throwError "bad" :: Except String Int)
Left "bad"
>>> runExcept (traverse (\x -> if x > 0 then pure x else throwError x) [1, 2, 3]) :: Either Int [Int]
Right [1,2,3]
```

see: runExceptT

@fn mapExcept
mapExcept :: (Either e a -> Either e' b) -> Except e a -> Except e' b

Applies a function to the outcome of a pure error computation.

```haskell
>>> runExcept (mapExcept (either (Left . length) (Right . show)) (pure 1 :: Except String Int))
Right "1"
```

see: mapExceptT

@fn withExcept
withExcept :: (e -> e') -> Except e a -> Except e' a

Applies a function to the error of a pure error computation, which can change the error type.

```haskell
>>> runExcept (withExcept length (throwError "abc" :: Except String Int))
Left 3
```

see: withExceptT, withError

## The ExceptT transformer

@type ExceptT
newtype ExceptT e m a = ExceptT (m (Either e a))

Adds errors of type `e` to the monad `m`.

An `ExceptT e m a` wraps an action in `m` that returns `Either e a`. The
`ExceptT` constructor builds one from such an action, and [[runExceptT]]
unwraps it. Unlike the other transformers in `mtl`, the constructor has no
record field, so `runExceptT` is an ordinary function.

A throw skips the remaining steps of the computation, but the effects of `m`
that already ran stay done. `ExceptT e m` is a [[MonadIO]] when `m` is, and
it is an `Alternative` and `MonadPlus` when `e` is a `Monoid`.

```haskell
import Control.Monad.Trans.Class (lift)

>>> runExceptT (ExceptT (Just (Left 'e'))) :: Maybe (Either Char Int)
Just (Left 'e')
>>> runExceptT (lift (putStrLn "ran") >> throwError "stop" >> lift (putStrLn "skipped")) :: IO (Either String ())
ran
Left "stop"
```

`ExceptT` errors are not runtime exceptions. An `error` call or an `IO`
exception inside `ExceptT e IO` propagates as usual and is not turned into
a `Left`.

see: Except, MonadError

@fn runExceptT
runExceptT :: ExceptT e m a -> m (Either e a)

Runs an `ExceptT` computation and returns its outcome as an `Either` in the inner monad.

```haskell
>>> runExceptT (pure 1) :: Maybe (Either String Int)
Just (Right 1)
>>> runExceptT (throwError "no") :: Maybe (Either String Int)
Just (Left "no")
```

see: runExcept

@fn mapExceptT
mapExceptT :: (m (Either e a) -> n (Either e' b)) -> ExceptT e m a -> ExceptT e' n b

Applies a function to the inner action of an `ExceptT` computation, which can change the inner monad, the error and the result.

```haskell
>>> runExceptT (mapExceptT (fmap (fmap show)) (pure 1)) :: Maybe (Either () String)
Just (Right "1")
```

see: mapExcept, mapError

@fn withExceptT
withExceptT :: Functor m => (e -> e') -> ExceptT e m a -> ExceptT e' m a

Applies a function to the error of an `ExceptT` computation, which can change the error type.

```haskell
>>> runExceptT (withExceptT length (throwError "abc")) :: Maybe (Either Int ())
Just (Left 3)
>>> runExceptT (withExceptT length (pure 'x' :: ExceptT String Maybe Char))
Just (Right 'x')
```

see: withExcept, modifyError
