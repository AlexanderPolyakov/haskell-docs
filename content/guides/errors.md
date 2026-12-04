---
title: Errors and Exceptions
summary: Maybe and Either for expected failure, ExceptT, exceptions in IO, cleanup with bracket, and partial functions.
group: Practice
order: 1
imports: import Control.Exception
links: control-exception, data-either, data-maybe
---

Haskell code reports failure in two different ways. A function whose failure
is part of its contract returns a value that says so, usually `Maybe` or
`Either`, and the caller has to handle both outcomes before the program
compiles. Failures that cannot be handled where they happen, such as a missing
file, a dropped connection or a bug, are *exceptions*, which are thrown and
caught in `IO` much as in Java or Python.

The usual rule is to use values for anything the caller is expected to deal
with and exceptions for everything else. Parsing user input, looking up a key
and validating a form return `Maybe` or `Either`. Opening a file, talking to
the network and running out of memory throw exceptions, because almost any
`IO` action can fail in those ways and annotating every one of them in the
type would add noise without helping the caller.

## Expected failure with Maybe and Either

`Maybe a` says that a result may be missing without saying why. `Either e a`
carries a reason. By convention `Left` holds the error and `Right` holds the
success value. Both are monads, so a sequence of steps that can each fail is
written as a `do` block, and the first failure ends the block.

```haskell
data ConfigError = Missing String | BadValue String String
  deriving Show

lookupKey :: [(String, String)] -> String -> Either ConfigError String
lookupKey env k = maybe (Left (Missing k)) Right (lookup k env)

parsePort :: String -> Either ConfigError Int
parsePort s = case reads s of
  [(n, "")] | n > 0, n < 65536 -> Right n
  _ -> Left (BadValue "port" s)

portOf :: [(String, String)] -> Either ConfigError Int
portOf env = do
  raw <- lookupKey env "port"
  parsePort raw

>>> portOf [("port", "8080")]
Right 8080
>>> portOf [("port", "http")]
Left (BadValue "port" "http")
>>> portOf []
Left (Missing "port")
```

Define a sum type for the errors of a module, as `ConfigError` does above,
rather than using `String`. A sum type lets callers match on the cases they
can recover from, and the compiler warns when a new case is added and a match
does not cover it.

The functions you reach for most often with these types are listed below.
Most are in the Prelude or in [[data-maybe:]] and [[data-either:]].

| task | function |
|---|---|
| supply a default | `fromMaybe`, `either`, `maybe` |
| turn `Maybe` into `Either` | `maybe (Left err) Right` |
| change the error | `first` from [[data-bifunctor:]] |
| apply a failing step to every element | `traverse`, `mapM` |
| keep only the successes | `mapMaybe`, `rights` |
| split successes from failures | `partitionEithers` |
| try alternatives in order | `<\|>` from [[control-applicative:]] |

`traverse` stops at the first failure, which is usually what you want when
processing a batch that must succeed as a whole:

```haskell
import Text.Read (readMaybe)

>>> traverse readMaybe ["1", "2", "3"] :: Maybe [Int]
Just [1,2,3]
>>> traverse readMaybe ["1", "two", "3"] :: Maybe [Int]
Nothing
```

## ExceptT: Either inside another monad

When the steps that can fail also need `IO`, a plain `Either` no longer fits,
because each step is an `IO (Either e a)` and the `do` block would have to
unwrap every result by hand. The `ExceptT e m a` transformer from
[[control-monad-except:]] (in the mtl and transformers packages, both shipped
with GHC) adds `Either`-style short-circuiting to any monad `m`. Inside it,
[[throwError]] aborts with a `Left`, `liftEither` lifts a plain `Either`, and
`liftIO` runs an `IO` action. [[runExceptT]] turns the whole computation back
into `m (Either e a)`.

```haskell
import Control.Monad (when)
import Control.Monad.Except
import Control.Monad.IO.Class (liftIO)

data ConfigError = Missing String | BadValue String String
  deriving Show

loadPort :: [(String, String)] -> ExceptT ConfigError IO Int
loadPort env = do
  raw <- liftEither (maybe (Left (Missing "port")) Right (lookup "port" env))
  liftIO (putStrLn ("raw port: " ++ raw))
  let port = read raw
  when (port < 1024) (throwError (BadValue "port" raw))
  pure port

>>> runExceptT (loadPort [("port", "8080")])
raw port: 8080
Right 8080
>>> runExceptT (loadPort [("port", "80")])
raw port: 80
Left (BadValue "port" "80")
>>> runExceptT (loadPort [])
Left (Missing "port")
```

`ExceptT` only handles the errors you throw with `throwError`. An exception
thrown by an `IO` action inside it, such as a failed `readFile`, passes
through `ExceptT` untouched and has to be caught with the functions in the
next section. Since mtl 2.3, `Control.Monad.Except` no longer re-exports
`liftIO` or `Control.Monad`, so import them separately as above.

Many applications use `ExceptT` only at the edges, or not at all, and keep
their `IO` code in plain `IO` with exceptions. An application that already
has a transformer stack, as described in [[effects:]], usually adds the
error type to that stack.

## Exceptions

An exception is a value of any type with an instance of the [[Exception]]
class. `base` defines several, among them `IOException` for I/O failures,
`ArithException` for things like division by zero, `ErrorCall` for calls to
`error`, and `SomeException`, which wraps any exception. Defining your own
takes a data type with a `Show` instance and an empty `Exception` instance:

```haskell
data BadInput = BadInput String
  deriving Show

instance Exception BadInput

>>> throwIO (BadInput "age")
*** Exception: BadInput "age"
```

Exceptions are organised in a hierarchy through `toException` and
`fromException`. A handler for a type catches exceptions of that type, and a
handler for `SomeException` catches everything.

### Throwing: throwIO and throw

[[throwIO]] throws an exception as an `IO` action. The exception is raised
when the action runs, at a predictable point in the sequence of effects, so
`throwIO` is the one to use in `IO` code.

[[throw]] throws from pure code. Because evaluation is lazy, the exception is
raised when the value is *evaluated*, which may be later than you expect or
never. In the example below, `try (pure x)` succeeds because `pure` does not
evaluate `x`, and the exception only appears when [[evaluate]] forces it:

```haskell
>>> let x = throw (userError "lazy") :: Int
>>> r <- try (pure x) :: IO (Either IOException Int)
>>> either (const "caught") (const "no exception yet") r
"no exception yet"
>>> try (evaluate x) :: IO (Either IOException Int)
Left user error (lazy)
```

The same applies to [[error]] and to every partial function such as `head`.
If you catch exceptions from pure code, force the value inside the `try`
with `evaluate`, or with `evaluate . force` from [[control-deepseq:]] when
the exception may be buried inside a data structure.

### Catching: catch, handle and try

[[catch]] runs an action and calls a handler if it throws an exception of the
handler's type. [[handle]] is `catch` with the arguments swapped, which reads
better when the handler is short and the action is long. [[try]] returns the
outcome as an `Either`, which turns an exception back into a value.

The handler's argument type decides which exceptions are caught, so it usually
needs an annotation. GHC2021 enables `ScopedTypeVariables`, so you can write it
on the lambda's pattern:

```haskell
data BadInput = BadInput String
  deriving Show

instance Exception BadInput

>>> catch (evaluate (1 `div` 0)) (\(e :: ArithException) -> pure 0)
0
>>> handle (\(BadInput s) -> putStrLn ("bad input: " ++ s)) (throwIO (BadInput "age"))
bad input: age
>>> try (evaluate (1 `div` 0 :: Int)) :: IO (Either ArithException Int)
Left divide by zero
>>> try (evaluate (1 `div` 0 :: Int)) :: IO (Either IOException Int)
*** Exception: divide by zero
```

The last example shows that an exception of a different type passes through
the handler. To handle several types in one place, use [[catches]] with a
list of `Handler`s, or catch `SomeException` and inspect it with
`fromException`.

Catching `SomeException` is rarely right outside a top-level handler or a
worker loop that logs and continues. It also catches asynchronous exceptions
such as `ThreadKilled` and the timeout from `System.Timeout`, and swallowing
those breaks cancellation (see [Asynchronous exceptions](#asynchronous-exceptions)).

### Cleanup: bracket and finally

[[bracket]] acquires a resource, uses it, and releases it whether the use
returns normally or throws. It is the Haskell equivalent of `try`/`finally`
or `with` blocks, and the release step runs with asynchronous exceptions
masked, so a `killThread` cannot interrupt it halfway.

```haskell
>>> bracket (putStrLn "acquire" >> pure 5) (\_ -> putStrLn "release") (\x -> print x >> throwIO (userError "failed"))
acquire
5
release
*** Exception: user error (failed)
```

[[finally]] runs a cleanup action after an action, whatever its outcome, and
[[onException]] runs it only when the action throws. Library functions such
as `withFile` from [[system-io:]] are built on `bracket`, so you rarely need
to call it for files and handles.

```haskell
>>> (putStrLn "work" >> pure 1) `finally` putStrLn "cleanup"
work
cleanup
1
```

## Asynchronous exceptions

An *asynchronous* exception is thrown to a thread by another thread with
[[throwTo]] or [[killThread]], or by the runtime itself, for example when
[[timeout]] expires or a blocked thread can never wake up. It can arrive
between any two steps of the target thread, which is how Haskell implements
cancellation. There is no separate "cancelled" flag to check.

```haskell
import Control.Concurrent
import System.Timeout (timeout)

>>> timeout 100000 (threadDelay 2000000)
Nothing
>>> timeout 1000000 (pure 42)
Just 42
```

Code that must stay consistent in the face of cancellation uses `bracket`,
`finally` or [[mask]], which defers asynchronous exceptions while a critical
section runs. A handler that catches `SomeException` and carries on also
catches cancellation, so the thread keeps running when its owner wanted it
to stop. If you need a catch-all, rethrow asynchronous exceptions:

```haskell no-test
safeCatchAll :: IO a -> (SomeException -> IO a) -> IO a
safeCatchAll act h = act `catch` \e ->
  case fromException e of
    Just (async :: SomeAsyncException) -> throwIO async
    Nothing -> h e
```

`ThreadKilled` and the timeout exception are both wrapped in
`SomeAsyncException`. More on threads is in [[concurrency:]].

## error, undefined and partial functions

[[error]] throws an `ErrorCall` exception with a message. It is meant for
states that the program's own logic rules out, much like `panic!` in Rust or
an assertion failure, and the message should say which invariant was
violated. [[undefined]] is `error "Prelude.undefined"`, useful as a
placeholder while developing.

```haskell
>>> error "unreachable: empty queue" :: Int
*** Exception: unreachable: empty queue
>>> undefined :: Int
*** Exception: Prelude.undefined
```

A *partial* function is one that fails for some of its inputs instead of
returning a result. The Prelude has several, and they report the failure with
`error`:

| partial | fails on | total alternative |
|---|---|---|
| `head`, `tail`, `last`, `init` | empty list | pattern matching, `uncons`, `Data.List.NonEmpty` |
| `xs !! n` | index out of range | `Data.List.(!?)` (base 4.19, not in GHC 9.6), `drop n xs` and match |
| `fromJust` | `Nothing` | `maybe`, `fromMaybe`, pattern matching |
| `read` | unparsable input | `readMaybe` from [[text-read:]] |
| `div`, `mod`, `quot`, `rem` | zero divisor | check the divisor first |
| `maximum`, `minimum`, `foldr1` | empty container | `NonEmpty`, or a fold with a starting value |
| `Map.!` | missing key | `Map.lookup` |
| `toEnum`, `succ`, `pred` | out of range | check against `minBound`/`maxBound` |

```haskell
>>> head ([] :: [Int])
*** Exception: Prelude.head: empty list
>>> read "12x" :: Int
*** Exception: Prelude.read: no parse
```

An error from a partial function indicates a bug rather than a condition to
recover from, so code that calls one should be able to prove the input is valid. When it
cannot, use the total alternative and handle the failure case in the type.

## Call stacks with HasCallStack

A function whose type has a `HasCallStack` constraint receives the location
it was called from, and `error` includes the chain of such locations in its
message. `error`, `undefined`, `head` and `fromJust` already have the
constraint. If you add it to your own partial function, the message also
points at the caller of your function, which is the location you usually want:

```haskell
import GHC.Stack (HasCallStack)

positive :: HasCallStack => Int -> Int
positive x
  | x > 0 = x
  | otherwise = error ("positive: got " ++ show x)

>>> positive 3
3
>>> positive (-1)
*** Exception: positive: got -1
```

In a compiled program, the message for `positive (-1)` is followed by lines
such as `error, called at Main.hs:7:17` and `positive, called at Main.hs:12:3`.
The stack only contains functions that carry the constraint, so it stops at
the first function in the chain that lacks it. For a stack trace through all
code, build with profiling and run with `+RTS -xc`.

## Choosing a mechanism

| situation | use |
|---|---|
| a value may be absent and the reason is obvious | `Maybe` |
| the caller needs to know why it failed | `Either` with an error sum type |
| failing steps interleaved with `IO` | `ExceptT`, or `IO` with `throwIO` and a custom exception |
| I/O or system failure | the exception the library throws, caught near a point that can recover |
| a resource must be released | `bracket`, `finally` or a `with...` function |
| an impossible state in your own logic | `error`, with `HasCallStack` on the function |
| an exception from pure code inside `IO` | `try (evaluate x)` |

The reference for the exception functions is on [[control-exception:]],
and I/O exceptions are described on [[system-io-error:]].
