---
title: Control.Concurrent
summary: Lightweight threads, thread control, capabilities, and bound threads for foreign calls.
group: Concurrency
order: 1
module: Control.Concurrent
imports: import Control.Concurrent; import Control.Exception
links: control-concurrent-mvar, control-concurrent-chan, control-exception
---

`Control.Concurrent` creates and controls threads. GHC threads are green
threads scheduled by the runtime system, so a program can run hundreds of
thousands of them. A thread costs about a kilobyte of stack to start with, and
blocking I/O in one thread does not block the others.

```haskell
>>> done <- newEmptyMVar :: IO (MVar String)
>>> _ <- forkIO (putMVar done "hello from another thread")
>>> takeMVar done
"hello from another thread"
```

The module also re-exports [[control-concurrent-mvar:]],
[[control-concurrent-chan:]] and the semaphores `QSem` and `QSemN`, so
`import Control.Concurrent` brings in everything needed for basic thread
communication. For composable shared state, use STM from
[[control-concurrent-stm:]].

## Threads and the runtime

- A compiled program runs on one OS thread unless it is linked with
  `-threaded` and started with `+RTS -N` (or `-N4` for four capabilities).
  A *capability* is a virtual CPU that runs Haskell threads, and the number of
  capabilities is the amount of parallelism. GHCi uses the threaded runtime,
  and it runs each statement typed at the prompt in a new thread, so
  [[myThreadId]] returns a different value on each line.
- When `main` returns, the program exits and every other thread is killed
  without running its cleanup handlers. To wait for a thread, have it signal
  completion through an `MVar`, as in the examples on this page.
- An exception that escapes a forked thread is printed to `stderr` and ends
  that thread only. `BlockedIndefinitelyOnMVar`, `BlockedIndefinitelyOnSTM`
  and `ThreadKilled` are not printed.
- The order in which threads run is not specified. The examples on this page
  synchronise with `MVar`s so that their output is the same on every run.

Higher-level libraries such as `async` (not shipped with GHC) wrap these
primitives with structured waiting and cancellation.

## Thread identity

@type ThreadId
data ThreadId

Identifies a thread, and is used to send it asynchronous exceptions.

`ThreadId` has `Eq`, `Ord` and `Show` instances. `show` gives a string such as
`"ThreadId 42"`, and the number has no meaning beyond identity. Holding a
`ThreadId` keeps the thread's data from being garbage collected even after the
thread has finished, so long-lived tables of thread ids should use
[[mkWeakThreadId]].

```haskell
>>> me <- myThreadId
>>> me == me
True
>>> take 9 (show me)
"ThreadId "
```

see: myThreadId, forkIO

@fn myThreadId
myThreadId :: IO ThreadId

Returns the `ThreadId` of the calling thread.

```haskell
>>> parent <- myThreadId
>>> box <- newEmptyMVar :: IO (MVar ThreadId)
>>> child <- forkIO (myThreadId >>= putMVar box)
>>> childSaw <- takeMVar box
>>> (childSaw == child, childSaw == parent)
(True,False)
```

see: ThreadId

@fn mkWeakThreadId
mkWeakThreadId :: ThreadId -> IO (Weak ThreadId)

Creates a weak pointer to a `ThreadId`, which does not keep the thread's data alive.

`deRefWeak` from `System.Mem.Weak` returns `Just` the `ThreadId` while the
thread is still reachable. Unlike a plain `ThreadId`, the weak pointer lets
the runtime collect a finished thread and lets it detect deadlock in a thread
that is only referred to weakly.

```haskell
import System.Mem.Weak (deRefWeak)

>>> me <- myThreadId
>>> w <- mkWeakThreadId me
>>> fmap (== me) <$> deRefWeak w
Just True
```

see: ThreadId

## Creating threads

@fn forkIO
forkIO :: IO () -> IO ThreadId

Starts a new lightweight thread that runs the given action, and returns its `ThreadId`.

The new thread inherits the masking state of its parent. If the action throws,
the exception is printed to `stderr` (except for `ThreadKilled` and the
`BlockedIndefinitely` exceptions) and the thread ends, and the parent is not
told. Use [[forkFinally]] or an `MVar` to get results and errors back.

The thread may run on any capability and may be moved between them. A blocking
foreign call made from it blocks only that thread when the program uses the
threaded runtime.

```haskell
>>> results <- newEmptyMVar :: IO (MVar Int)
>>> mapM_ (\n -> forkIO (putMVar results (n * n))) [1 .. 4]
>>> sum <$> mapM (const (takeMVar results)) [1 .. 4 :: Int]
30
```

In the example the four results arrive in an unspecified order, so the code
only looks at their sum.

see: forkFinally, forkIOWithUnmask, forkOn, forkOS

@fn forkFinally
forkFinally :: IO a -> (Either SomeException a -> IO ()) -> IO ThreadId

Starts a thread that runs an action and then passes its result or exception to a final handler.

The handler runs in the new thread after the action finishes, whether it
returned or threw. Asynchronous exceptions are masked between the fork and
the start of the action, so the handler is guaranteed to run even if the
thread is killed straight away. This is the usual way to report a thread's
outcome back to its parent.

```haskell
>>> outcome <- newEmptyMVar :: IO (MVar String)
>>> _ <- forkFinally (evaluate (10 `div` (2 :: Int))) (putMVar outcome . either show show)
>>> takeMVar outcome
"5"
>>> _ <- forkFinally (evaluate (1 `div` (0 :: Int))) (putMVar outcome . either show show)
>>> takeMVar outcome
"divide by zero"
```

see: forkIO, Control.Exception.try

@fn forkIOWithUnmask
forkIOWithUnmask :: ((forall a. IO a -> IO a) -> IO ()) -> IO ThreadId

Starts a thread like `forkIO` and gives it a function that unmasks asynchronous exceptions.

Call it inside `mask_` so that the new thread starts masked. The thread can
then set up its exception handlers safely and use the supplied function to
unmask only the part of its work that may be interrupted. The function
restores the unmasked state regardless of how deeply the parent was masked.

```haskell
>>> states <- newEmptyMVar :: IO (MVar (MaskingState, MaskingState))
>>> _ <- mask_ (forkIOWithUnmask (\unmask -> do { a <- getMaskingState; b <- unmask getMaskingState; putMVar states (a, b) }))
>>> takeMVar states
(MaskedInterruptible,Unmasked)
```

see: forkIO, Control.Exception.mask

@fn forkOn
forkOn :: Int -> IO () -> IO ThreadId

Starts a thread pinned to the given capability.

The capability number is taken modulo [[getNumCapabilities]], so any `Int`
is accepted. The thread is never moved to another capability by the
scheduler, which can help when threads share caches or when you measure
parallel performance.

```haskell
>>> where_ <- newEmptyMVar :: IO (MVar (Int, Bool))
>>> _ <- forkOn 0 (myThreadId >>= threadCapability >>= putMVar where_)
>>> takeMVar where_
(0,True)
```

see: forkIO, threadCapability

@fn forkOnWithUnmask
forkOnWithUnmask :: Int -> ((forall a. IO a -> IO a) -> IO ()) -> IO ThreadId

Starts a thread pinned to a capability and gives it a function that unmasks asynchronous exceptions.

This combines [[forkOn]] and [[forkIOWithUnmask]].

```haskell
>>> st <- newEmptyMVar :: IO (MVar MaskingState)
>>> _ <- mask_ (forkOnWithUnmask 0 (\unmask -> unmask getMaskingState >>= putMVar st))
>>> takeMVar st
Unmasked
```

see: forkOn, forkIOWithUnmask

## Stopping and interrupting threads

@fn killThread
killThread :: ThreadId -> IO ()

Throws `ThreadKilled` to a thread and waits until the exception has been delivered.

`killThread t` is `throwTo t ThreadKilled`. It returns once the exception has
been raised in the target, not when the target has finished, because the
target may run cleanup handlers first. Killing a thread that has already
finished does nothing.

```haskell
>>> outcome <- newEmptyMVar :: IO (MVar String)
>>> t <- forkFinally (threadDelay 10000000) (putMVar outcome . either show (const "finished"))
>>> killThread t
>>> takeMVar outcome
"thread killed"
>>> killThread t
```

see: throwTo, forkFinally

@fn throwTo
throwTo :: Exception e => ThreadId -> e -> IO ()

Raises an exception in another thread, and waits until it has been delivered.

The exception arrives asynchronously, at any point in the target's code where
exceptions are not masked. If the target has masked exceptions, `throwTo`
blocks until the target unmasks or reaches an interruptible operation such as
a blocking `takeMVar`. Throwing to your own thread raises the exception
synchronously. [[killThread]] is `throwTo` with the `ThreadKilled` exception.

```haskell
>>> outcome <- newEmptyMVar :: IO (MVar String)
>>> t <- forkFinally (threadDelay 10000000) (putMVar outcome . either show (const "finished"))
>>> throwTo t (userError "stop")
>>> takeMVar outcome
"user error (stop)"
>>> myThreadId >>= \me -> try (throwTo me (ErrorCall "to myself")) :: IO (Either ErrorCall ())
Left to myself
```

see: killThread, Control.Exception.mask

## Scheduling

@fn yield
yield :: IO ()

Gives other threads on the same capability a chance to run.

The runtime preempts threads on its own at allocation points, so `yield` is
rarely needed for correctness. A loop that never allocates cannot be
preempted, and `yield` (or any allocation) fixes that.

```haskell
>>> yield
>>> mapM_ (const yield) [1 .. 3 :: Int]
```

see: threadDelay

@fn threadDelay
threadDelay :: Int -> IO ()

Suspends the calling thread for at least the given number of microseconds.

The argument is in microseconds, so one second is `1000000`. The thread may
sleep longer than requested, and other threads keep running meanwhile. A zero
or negative delay returns at once. For a timeout around another action use
`timeout` from [[system-timeout:]].

```haskell
import GHC.Clock (getMonotonicTime)

>>> threadDelay 1000
>>> t0 <- getMonotonicTime
>>> threadDelay 50000
>>> t1 <- getMonotonicTime
>>> t1 - t0 >= 0.05
True
```

see: yield, Control.Concurrent.STM.registerDelay

## Capabilities

@fn getNumCapabilities
getNumCapabilities :: IO Int

Returns the number of capabilities, which is the number of Haskell threads that can run in parallel.

The initial value comes from the `+RTS -N` option, and it is 1 for a program
started without it. The result is always at least 1.

```haskell
>>> n <- getNumCapabilities
>>> n >= 1
True
```

see: setNumCapabilities

@fn setNumCapabilities
setNumCapabilities :: Int -> IO ()

Changes the number of capabilities at run time.

The number can be raised or lowered while the program runs. In the
non-threaded runtime any value other than 1 is ignored with a warning.

```haskell
>>> old <- getNumCapabilities
>>> setNumCapabilities 2
>>> getNumCapabilities
2
>>> setNumCapabilities old
```

see: getNumCapabilities

@fn threadCapability
threadCapability :: ThreadId -> IO (Int, Bool)

Returns the capability a thread is running on, and whether it is pinned there.

The flag is `True` for threads started with [[forkOn]]. For other threads the
capability can change at any time.

```haskell
>>> me <- myThreadId
>>> (cap, pinned) <- threadCapability me
>>> cap >= 0
True
```

see: forkOn

## Waiting on file descriptors

@fn threadWaitRead
threadWaitRead :: Fd -> IO ()

Blocks the calling thread until data can be read from the file descriptor.

This is for code that works with raw file descriptors, such as a library
binding a C API. `Handle` I/O in `System.IO` already waits this way
internally. If the descriptor is closed while a thread waits on it, the
waiting thread gets an `IOError`. To close a descriptor that other threads may
be waiting on, use `closeFdWith` from `GHC.Conc`. On Windows, these functions
work only with the threaded runtime.

```haskell
import System.Posix.IO (createPipe, fdWrite, closeFd)

>>> (r, w) <- createPipe
>>> _ <- fdWrite w "x"
>>> threadWaitRead r
>>> mapM_ closeFd [r, w]
```

see: threadWaitWrite, threadWaitReadSTM

@fn threadWaitWrite
threadWaitWrite :: Fd -> IO ()

Blocks the calling thread until the file descriptor can be written to.

The same notes as for [[threadWaitRead]] apply.

```haskell
import System.Posix.IO (createPipe, closeFd)

>>> (r, w) <- createPipe
>>> threadWaitWrite w
>>> mapM_ closeFd [r, w]
```

see: threadWaitRead

@fn threadWaitReadSTM
threadWaitReadSTM :: Fd -> IO (STM (), IO ())

Returns an STM action that waits until the file descriptor is readable, and an action that cancels the wait.

The STM action retries until the descriptor is readable, so it can be combined
with other conditions using `orElse` from [[control-concurrent-stm:]]. Call
the cancel action when you no longer need the wait.

```haskell
import System.Posix.IO (createPipe, fdWrite, closeFd)
import Control.Concurrent.STM (atomically)

>>> (r, w) <- createPipe
>>> (ready, cancel) <- threadWaitReadSTM r
>>> _ <- fdWrite w "x"
>>> atomically ready
>>> cancel
>>> mapM_ closeFd [r, w]
```

see: threadWaitRead, threadWaitWriteSTM

@fn threadWaitWriteSTM
threadWaitWriteSTM :: Fd -> IO (STM (), IO ())

Returns an STM action that waits until the file descriptor is writable, and an action that cancels the wait.

```haskell
import System.Posix.IO (createPipe, closeFd)
import Control.Concurrent.STM (atomically)

>>> (r, w) <- createPipe
>>> (ready, cancel) <- threadWaitWriteSTM w
>>> atomically ready
>>> cancel
>>> mapM_ closeFd [r, w]
```

see: threadWaitWrite, threadWaitReadSTM

## Bound threads

Ordinary Haskell threads can move between OS threads. Some C libraries (OpenGL,
many GUI toolkits, anything that uses thread-local storage) need all of their
calls to come from the same OS thread. A *bound thread* is a Haskell thread
tied to one OS thread for its whole life, and foreign calls it makes always run
on that OS thread. In a program compiled with `-threaded`, `main` runs in a
bound thread.

@value rtsSupportsBoundThreads
rtsSupportsBoundThreads :: Bool

Is `True` if the program runs on the threaded runtime, which supports bound threads.

It is `False` for programs linked without `-threaded`. In that case
[[forkOS]] and [[runInBoundThread]] fail.

```haskell
>>> rtsSupportsBoundThreads
True
```

see: forkOS

@fn forkOS
forkOS :: IO () -> IO ThreadId

Starts a bound thread, which runs on its own dedicated OS thread.

Use `forkOS` only when the code calls a foreign library that relies on
thread-local state. Bound threads are much more expensive to create and to
switch to than threads from [[forkIO]], and they give no speed advantage. On
the non-threaded runtime `forkOS` throws an exception.

```haskell
>>> bound <- newEmptyMVar :: IO (MVar Bool)
>>> _ <- forkOS (isCurrentThreadBound >>= putMVar bound)
>>> takeMVar bound
True
```

see: forkIO, runInBoundThread

@fn forkOSWithUnmask
forkOSWithUnmask :: ((forall a. IO a -> IO a) -> IO ()) -> IO ThreadId

Starts a bound thread and gives it a function that unmasks asynchronous exceptions.

This combines [[forkOS]] and [[forkIOWithUnmask]].

```haskell
>>> r <- newEmptyMVar :: IO (MVar (Bool, MaskingState))
>>> _ <- mask_ (forkOSWithUnmask (\unmask -> unmask ((,) <$> isCurrentThreadBound <*> getMaskingState) >>= putMVar r))
>>> takeMVar r
(True,Unmasked)
```

see: forkOS

@fn isCurrentThreadBound
isCurrentThreadBound :: IO Bool

Returns `True` if the calling thread is a bound thread.

Threads at the GHCi prompt are unbound, while `main` in a compiled threaded
program is bound.

```haskell
>>> isCurrentThreadBound
False
>>> runInBoundThread isCurrentThreadBound
True
```

see: forkOS, runInBoundThread

@fn runInBoundThread
runInBoundThread :: IO a -> IO a

Runs an action in a bound thread and waits for its result.

If the calling thread is already bound, the action runs directly. Otherwise a
temporary bound thread is created, and exceptions from the action are
re-thrown in the caller. On the non-threaded runtime it throws an exception.

```haskell
>>> runInBoundThread isCurrentThreadBound
True
>>> runInBoundThread (throwIO (userError "inside")) :: IO ()
*** Exception: user error (inside)
```

see: runInUnboundThread, forkOS

@fn runInUnboundThread
runInUnboundThread :: IO a -> IO a

Runs an action in an unbound thread and waits for its result.

If the calling thread is bound, the action runs in a temporary unbound
thread, which is cheaper for code that creates and switches between many
threads. If the caller is already unbound, the action runs directly.

```haskell
>>> runInBoundThread (runInUnboundThread isCurrentThreadBound)
False
>>> runInUnboundThread (pure 'u')
'u'
```

see: runInBoundThread
