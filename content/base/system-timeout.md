---
title: System.Timeout
summary: Running an IO action with a time limit.
group: System
order: 5
module: System.Timeout
imports: import System.Timeout; import Control.Concurrent (threadDelay)
links: control-exception, control-concurrent
---

`System.Timeout` provides [[timeout]], which runs an `IO` action and gives up
if it has not finished within a given number of microseconds. The limit is
enforced by throwing an asynchronous exception into the thread running the
action, so it works with any action that can be interrupted, including
blocking reads and `threadDelay`.

```haskell
>>> timeout 1000000 (pure "done")
Just "done"
>>> timeout 1000 (threadDelay 1000000 >> pure "done")
Nothing
```

@fn timeout
timeout :: Int -> IO a -> IO (Maybe a)

Runs an action and returns `Just` its result, or `Nothing` if it takes longer than the given number of microseconds.

The first argument is in microseconds, so one second is `1000000`. A negative
limit means no limit, and the action runs to completion. A limit of zero
returns `Nothing` at once without running the action. Exceptions thrown by
the action itself pass through unchanged.

When time runs out, `timeout` throws a [[Timeout]] exception into the
current thread and catches it again on the way out. The action is
interrupted at its next allocation or blocking call. A tight loop that does
not allocate never sees the exception, and code inside
`uninterruptibleMask` cannot be interrupted at all, so the call can last
longer than the limit. Cleanup handlers installed with `bracket` or
`finally` inside the action do run when it is interrupted.

```haskell
>>> timeout 100000 (pure (sum [1 .. 100]))
Just 5050
>>> timeout 1000 (threadDelay 1000000)
Nothing
>>> timeout (-1) (pure 'a')
Just 'a'
>>> timeout 0 (pure 'a')
Nothing
>>> timeout 100000 (ioError (userError "failed"))
*** Exception: user error (failed)
```

The result is lazy. `timeout` only limits the time it takes to run the
action, so a pure computation returned unevaluated escapes the limit. Force
it inside the action with `evaluate`:

```haskell
import Control.Exception (evaluate)

>>> timeout 1000 (evaluate (length [1 ..]))
Nothing
```

see: control-concurrent:threadDelay, control-exception:evaluate

@type Timeout
newtype Timeout

Represents the exception that `timeout` throws internally to interrupt an action.

Each call to [[timeout]] creates a fresh `Timeout` value, so nested calls
can tell their exceptions apart. You never see this exception unless code
inside the action catches every exception, which also stops `timeout` from
working. The `Show` instance prints `<<timeout>>`.

```haskell
import Control.Exception

>>> timeout 1000 (threadDelay 1000000 `catch` \e -> putStrLn ("caught " ++ show (e :: SomeException)))
caught <<timeout>>
Just ()
```

see: timeout
