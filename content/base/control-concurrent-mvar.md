---
title: Control.Concurrent.MVar
summary: MVar, a mutable box that is either empty or full, used as a lock, a one-slot channel or a shared variable.
group: Concurrency
order: 2
module: Control.Concurrent.MVar
imports: import Control.Concurrent; import Control.Exception
links: control-concurrent, control-exception
---

An `MVar a` is a mutable location that is either empty or holds one value of
type `a`. [[takeMVar]] empties a full `MVar` and blocks while it is empty, and
[[putMVar]] fills an empty `MVar` and blocks while it is full. Those two
operations are enough to build locks, one-shot results, shared state and
simple channels between threads.

```haskell
>>> box <- newEmptyMVar :: IO (MVar String)
>>> _ <- forkIO (putMVar box "from the child thread")
>>> takeMVar box
"from the child thread"
```

`Control.Concurrent` re-exports this whole module, so `import Control.Concurrent`
is usually all you need. The module is normally imported unqualified.

## How MVars behave

- Threads blocked on the same `MVar` are served in first-in, first-out order,
  and each [[putMVar]] wakes exactly one blocked [[takeMVar]]. No thread
  starves as long as the `MVar` keeps being filled.
- An `MVar` is lazy in its contents. `putMVar m (x + 1)` stores an unevaluated
  thunk, and repeated updates with [[modifyMVar_]] can build a long chain of
  them. Force the value with `evaluate` or `$!` before storing it if that
  matters.
- If a thread blocks on an `MVar` that no other thread can reach, the runtime
  throws `BlockedIndefinitelyOnMVar` to it. The detection depends on garbage
  collection, so it is a debugging aid rather than something to rely on. In
  GHCi a variable bound at the prompt stays reachable, so a blocked `takeMVar`
  on it hangs instead.
- The compound operations ([[withMVar]], [[modifyMVar]] and the others) are
  safe against exceptions but are atomic only if every thread that uses the
  `MVar` follows the take-then-put protocol. A thread that calls `putMVar` on
  an `MVar` that another thread has taken from breaks that guarantee.

For shared state that several variables must change together, STM from
[[control-concurrent-stm:]] composes better than a group of `MVar`s and cannot
deadlock on lock ordering.

## The type

@type MVar
data MVar a

Represents a synchronising variable that is either empty or holds one value of type `a`.

`MVar` has an `Eq` instance that compares identity, so two `MVar`s are equal
only if they are the same variable. There is no `Show` instance.

```haskell
>>> a <- newMVar 'x'
>>> b <- newMVar 'x'
>>> (a == a, a == b)
(True,False)
```

see: newMVar, newEmptyMVar, Data.IORef.IORef

## Creating

@fn newMVar
newMVar :: a -> IO (MVar a)

Creates an `MVar` that holds the given value.

A full `MVar ()` works as a mutex. Taking the unit value acquires the lock and
putting it back releases it, which is what [[withMVar]] does.

```haskell
>>> m <- newMVar (10 :: Int)
>>> readMVar m
10
>>> isEmptyMVar m
False
```

see: newEmptyMVar

@fn newEmptyMVar
newEmptyMVar :: IO (MVar a)

Creates an empty `MVar`.

An empty `MVar` is the usual way to wait for a result from another thread. The
waiting thread calls [[takeMVar]], and the worker calls [[putMVar]] when it is
done. In GHCi, bind it with a type annotation, because otherwise the element
type is defaulted to `Any` and later uses fail to type-check.

```haskell
>>> result <- newEmptyMVar :: IO (MVar Int)
>>> isEmptyMVar result
True
>>> _ <- forkIO (putMVar result (sum [1 .. 100]))
>>> takeMVar result
5050
```

see: newMVar, takeMVar

## Taking and putting

@fn takeMVar
takeMVar :: MVar a -> IO a

Returns the contents of an `MVar` and leaves it empty, blocking until it is full.

If several threads are blocked in `takeMVar` on the same variable, they are
woken one at a time in the order they blocked. The operation is interruptible,
so an asynchronous exception can reach a thread while it waits even inside
`mask`.

```haskell
>>> m <- newMVar "token"
>>> takeMVar m
"token"
>>> isEmptyMVar m
True
>>> newEmptyMVar >>= \e -> takeMVar (e :: MVar ())
*** Exception: thread blocked indefinitely in an MVar operation
```

see: putMVar, tryTakeMVar, readMVar

@fn putMVar
putMVar :: MVar a -> a -> IO ()

Stores a value in an empty `MVar`, blocking until it is empty.

The value is stored without being evaluated. Threads blocked in `putMVar` are
served in first-in, first-out order, as with [[takeMVar]]. The following
example uses an `MVar` as a one-slot channel, so the producer waits for the
consumer after each item.

```haskell
>>> slot <- newEmptyMVar :: IO (MVar Int)
>>> _ <- forkIO (mapM_ (putMVar slot) [1, 2, 3])
>>> mapM (const (takeMVar slot)) [1 .. 3 :: Int]
[1,2,3]
```

see: takeMVar, tryPutMVar

@fn readMVar
readMVar :: MVar a -> IO a

Returns the contents of an `MVar` without emptying it, blocking until it is full.

Since base 4.7 `readMVar` is a single atomic operation. It does not take and
put back, so no other thread can slip a `putMVar` in between, and a thread
blocked in `readMVar` is woken by the next `putMVar` ahead of any thread
blocked in [[takeMVar]].

```haskell
>>> m <- newMVar [1, 2, 3]
>>> readMVar m
[1,2,3]
>>> isEmptyMVar m
False
>>> later <- newEmptyMVar :: IO (MVar String)
>>> _ <- forkIO (putMVar later "ready")
>>> readMVar later
"ready"
```

see: tryReadMVar, takeMVar

@fn swapMVar
swapMVar :: MVar a -> a -> IO a

Replaces the contents of a full `MVar` and returns the old value.

`swapMVar` is a [[takeMVar]] followed by a [[putMVar]], run with
asynchronous exceptions masked. It blocks while the variable is empty.

```haskell
>>> m <- newMVar "old"
>>> swapMVar m "new"
"old"
>>> readMVar m
"new"
```

see: modifyMVar

## Non-blocking variants

@fn tryTakeMVar
tryTakeMVar :: MVar a -> IO (Maybe a)

Takes the contents of an `MVar` if it is full, and returns `Nothing` without blocking if it is empty.

```haskell
>>> m <- newMVar 'q'
>>> tryTakeMVar m
Just 'q'
>>> tryTakeMVar m
Nothing
```

see: takeMVar

@fn tryPutMVar
tryPutMVar :: MVar a -> a -> IO Bool

Puts a value into an `MVar` if it is empty, and returns `False` without blocking if it is full.

Several threads can race to fill the same `MVar` this way. The first one
stores its value, and every later one gets `False` and leaves the stored value
alone.

```haskell
>>> m <- newEmptyMVar :: IO (MVar Int)
>>> tryPutMVar m 1
True
>>> tryPutMVar m 2
False
>>> readMVar m
1
```

see: putMVar

@fn tryReadMVar
tryReadMVar :: MVar a -> IO (Maybe a)

Returns the contents of an `MVar` without emptying it, or `Nothing` if it is empty.

```haskell
>>> m <- newMVar True
>>> tryReadMVar m
Just True
>>> e <- newEmptyMVar :: IO (MVar Bool)
>>> tryReadMVar e
Nothing
```

see: readMVar

@fn isEmptyMVar
isEmptyMVar :: MVar a -> IO Bool

Returns `True` if the `MVar` is empty at the moment of the call.

Another thread can fill or empty the variable right after this returns, so the
answer is only a snapshot. Deciding whether to call [[takeMVar]] based on it
is a race, and [[tryTakeMVar]] does the check and the take in one step.

```haskell
>>> m <- newEmptyMVar :: IO (MVar ())
>>> isEmptyMVar m
True
>>> putMVar m ()
>>> isEmptyMVar m
False
```

see: tryTakeMVar, tryReadMVar

## Exception-safe access

@fn withMVar
withMVar :: MVar a -> (a -> IO b) -> IO b

Takes the value, runs an action on it and puts the same value back, even if the action throws.

This is the scoped-lock pattern. The variable is empty while the action runs,
so other threads that use `withMVar` on it wait their turn. If the action
throws, the original value is restored and the exception is re-thrown.

```haskell
>>> lock <- newMVar ()
>>> withMVar lock (\() -> pure "inside the lock")
"inside the lock"
>>> m <- newMVar (5 :: Int)
>>> withMVar m (\n -> throwIO (userError "failed")) :: IO ()
*** Exception: user error (failed)
>>> readMVar m
5
```

The following example serialises output from two threads through a lock, and
waits for both before reading the log, so the result is always the same.

```haskell
>>> logLock <- newMVar ()
>>> logged <- newMVar [] :: IO (MVar [String])
>>> done <- newEmptyMVar :: IO (MVar ())
>>> let worker name = withMVar logLock (\_ -> modifyMVar_ logged (pure . (name :))) >> putMVar done ()
>>> mapM_ (forkIO . worker) ["a", "b"]
>>> takeMVar done >> takeMVar done
>>> length <$> readMVar logged
2
```

see: withMVarMasked, modifyMVar_

@fn withMVarMasked
withMVarMasked :: MVar a -> (a -> IO b) -> IO b

Behaves like `withMVar` but runs the action with asynchronous exceptions masked.

Inside the action, interruptible operations (blocking `MVar` calls, for
example) can still receive asynchronous exceptions. Use this variant when the
action must not be interrupted between steps.

```haskell
>>> m <- newMVar 'k'
>>> withMVarMasked m (\c -> (,) c <$> getMaskingState)
('k',MaskedInterruptible)
```

see: withMVar

@fn modifyMVar_
modifyMVar_ :: MVar a -> (a -> IO a) -> IO ()

Replaces the contents of an `MVar` with the result of an action, restoring the old value if the action throws.

The variable stays empty while the action runs, so concurrent `modifyMVar_`
calls on it are serialised. The new value is stored unevaluated. For a counter
updated many times, return an evaluated value, for example with
`pure $! n + 1`, so that thunks do not pile up.

```haskell
>>> counter <- newMVar (0 :: Int)
>>> modifyMVar_ counter (\n -> pure $! n + 1)
>>> readMVar counter
1
>>> modifyMVar_ counter (\_ -> throwIO (userError "no"))
*** Exception: user error (no)
>>> readMVar counter
1
```

see: modifyMVar, modifyMVarMasked_

@fn modifyMVar
modifyMVar :: MVar a -> (a -> IO (a, b)) -> IO b

Replaces the contents of an `MVar` with the first component of an action's result and returns the second.

It has the same exception safety as [[modifyMVar_]]. Use it when the update
needs to report something, such as the old value or an allocated id.

```haskell
>>> next <- newMVar (100 :: Int)
>>> let fresh = modifyMVar next (\n -> pure (n + 1, n))
>>> fresh
100
>>> fresh
101
>>> readMVar next
102
```

see: modifyMVar_, swapMVar

@fn modifyMVarMasked_
modifyMVarMasked_ :: MVar a -> (a -> IO a) -> IO ()

Behaves like `modifyMVar_` but runs the action with asynchronous exceptions masked.

```haskell
>>> m <- newMVar "a"
>>> modifyMVarMasked_ m (pure . (++ "b"))
>>> readMVar m
"ab"
```

see: modifyMVar_, withMVarMasked

@fn modifyMVarMasked
modifyMVarMasked :: MVar a -> (a -> IO (a, b)) -> IO b

Behaves like `modifyMVar` but runs the action with asynchronous exceptions masked.

```haskell
>>> m <- newMVar (1 :: Int)
>>> modifyMVarMasked m (\n -> do { s <- getMaskingState; pure (n * 2, s) })
MaskedInterruptible
>>> readMVar m
2
```

see: modifyMVar

## Weak references and finalizers

@fn mkWeakMVar
mkWeakMVar :: MVar a -> IO () -> IO (Weak (MVar a))

Creates a weak pointer to an `MVar`, with a finalizer that runs after the `MVar` is garbage collected.

A weak pointer does not keep the `MVar` alive. `deRefWeak` from `System.Mem.Weak`
returns `Just` the `MVar` while it is still reachable and `Nothing` once it has
been collected. When the finalizer runs depends on the garbage collector, and
GHC does not promise to run it at all before the program exits.

```haskell
import System.Mem.Weak (deRefWeak)

>>> m <- newMVar 'w'
>>> w <- mkWeakMVar m (pure ())
>>> Just m' <- deRefWeak w
>>> m' == m
True
```

see: addMVarFinalizer

@fn addMVarFinalizer
addMVarFinalizer :: MVar a -> IO () -> IO ()
deprecated: use mkWeakMVar instead

Attaches a finalizer that runs after the `MVar` is garbage collected.

This is [[mkWeakMVar]] with the weak pointer thrown away. The timing caveats
are the same, so it should not be used to release resources that must be
released promptly. Use `bracket` from [[control-exception:]] for that. GHC
marks the function as deprecated, and using it produces a warning.

see: mkWeakMVar
