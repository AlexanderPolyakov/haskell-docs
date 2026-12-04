---
title: Concurrency
summary: Threads with forkIO, MVar and Chan, software transactional memory, the threaded runtime, cancellation and timeouts.
group: Practice
order: 3
imports: import Control.Concurrent; import Control.Concurrent.STM; import Control.Exception; import Control.Monad
links: control-concurrent, control-concurrent-mvar, control-concurrent-chan, control-concurrent-stm, control-exception
---

GHC threads are lightweight threads that the runtime system schedules itself,
without an operating system thread for each one. A thread costs about a kilobyte of memory to start,
so a program can run hundreds of thousands of them, and the usual way to
write a server is one thread per connection with ordinary blocking code. The
runtime multiplexes the threads over a small number of OS threads and uses
`epoll` or `kqueue` underneath, so a thread blocked on a socket does not
block an OS thread.

The building blocks are in `base` and in the `stm` package, which ships with
GHC:

| module | provides |
|---|---|
| [[control-concurrent:]] | `forkIO`, `ThreadId`, `killThread`, `threadDelay`, `myThreadId` |
| [[control-concurrent-mvar:]] | `MVar`, a mutable box that is either empty or full |
| [[control-concurrent-chan:]] | `Chan`, an unbounded FIFO channel, and the semaphores `QSem` and `QSemN` |
| [[control-concurrent-stm:]] | `STM`, `TVar`, `TMVar`, `TChan`, `TQueue` and `atomically` |
| [[system-timeout:]] | `timeout` |

## The threaded runtime

A compiled program uses the single-threaded runtime unless it is linked with
`-threaded`. Without it, all Haskell threads still run concurrently, but on
one OS thread, and a blocking foreign call stops every thread. With
`-threaded` the program can also run threads in parallel on several cores,
and the number of cores is set with the RTS option `-N`:

```sh
ghc -O2 -threaded -rtsopts Main.hs
./Main +RTS -N4 -RTS      # four capabilities
./Main +RTS -N -RTS       # one capability per core
```

In a cabal file the usual setting is
`ghc-options: -threaded -rtsopts "-with-rtsopts=-N"`, which bakes `-N` into
the executable. A *capability* is a virtual processor that runs Haskell code,
and [[getNumCapabilities]] and [[setNumCapabilities]] read and change the
number at run time. GHCi itself uses the threaded runtime with one
capability:

```haskell
>>> rtsSupportsBoundThreads
True
>>> getNumCapabilities
1
```

## forkIO and MVar

[[forkIO]] starts a thread and returns its `ThreadId` immediately. The new
thread runs until its action finishes, and the program exits when `main`
returns, whether or not other threads are still running. To wait for a
thread or get a result back, use an `MVar`.

An [[MVar]] is a box that is either empty or holds one value. [[takeMVar]]
empties it and blocks while it is empty, and [[putMVar]] fills it and blocks
while it is full. An empty `MVar` therefore works as a one-shot channel for a
result:

```haskell
>>> result <- newEmptyMVar :: IO (MVar Int)
>>> _ <- forkIO (putMVar result (sum [1 .. 100]))
>>> takeMVar result
5050
```

A full `MVar` works as a lock around shared state. [[modifyMVar_]] takes the
value, applies an update and puts the result back, and it restores the old
value if the update throws:

```haskell
incrementer :: MVar Int -> IO (MVar ())
incrementer counter = do
  finished <- newEmptyMVar
  _ <- forkIO $ do
    replicateM_ 100 (modifyMVar_ counter (pure . (+ 1)))
    putMVar finished ()
  pure finished

>>> counter <- newMVar (0 :: Int)
>>> workers <- replicateM 10 (incrementer counter)
>>> mapM_ takeMVar workers
>>> readMVar counter
1000
```

An `MVar` is fair. Threads blocked on the same `MVar` are woken in FIFO
order, so no thread waits forever while others keep taking the value. If
every thread that could fill an `MVar` has died, the runtime detects it during
garbage collection and throws `BlockedIndefinitelyOnMVar` to the threads
waiting on it, which turns many deadlocks into exceptions.

For a simple counter or a value that is replaced as a whole, an `IORef`
updated with `atomicModifyIORef'` from [[data-ioref:]] is cheaper than an
`MVar`.

## Chan

A [[Chan]] is an unbounded FIFO queue with any number of readers and writers.
[[writeChan]] never blocks, and [[readChan]] blocks until an item is
available. Because it is unbounded, a fast producer can fill memory if the
consumer falls behind. For a bounded queue, use `TBQueue` from `stm`.

```haskell
>>> ch <- newChan :: IO (Chan Int)
>>> _ <- forkIO (mapM_ (writeChan ch) [1 .. 5])
>>> replicateM 5 (readChan ch)
[1,2,3,4,5]
```

## Software transactional memory

When a thread needs to update several pieces of shared state together, locks
held in `MVar`s become hard to get right, because the locks must be taken in
a consistent order and released on every path. *Software transactional
memory* replaces locks with transactions. A transaction is an `STM` action
that reads and writes [[TVar]]s, and [[atomically]] runs it as one atomic
step. If another thread commits a change to a `TVar` the transaction has
read, the runtime discards the transaction and runs it again.

```haskell
transfer :: TVar Int -> TVar Int -> Int -> STM ()
transfer from to n = do
  balance <- readTVar from
  when (balance < n) retry
  modifyTVar' from (subtract n)
  modifyTVar' to (+ n)

>>> a <- newTVarIO (100 :: Int)
>>> b <- newTVarIO (0 :: Int)
>>> atomically (transfer a b 30)
>>> (,) <$> readTVarIO a <*> readTVarIO b
(70,30)
```

[[retry]] abandons the transaction and blocks the thread until one of the
`TVar`s it read changes, so `transfer` above waits until the balance is
sufficient instead of failing. [[orElse]] runs a second transaction if the
first one retries, which lets you wait on several conditions at once.

Because a transaction can run more than once, the `STM` type does not allow
`IO` inside it. Effects such as logging and network calls go before or after
`atomically`. The `stm` package also provides `TMVar` (an `MVar` built from
`TVar`s), `TChan`, `TQueue` and the bounded `TBQueue`, all of which compose
with each other inside one transaction.

## Cancellation and killThread

A thread is stopped from outside by throwing it an asynchronous exception.
[[killThread]] throws `ThreadKilled` and waits until the exception has been
delivered, and [[throwTo]] throws any exception. The target thread unwinds
like it would for any other exception, so `bracket` and `finally` in that
thread run their cleanup actions:

```haskell
>>> cleaned <- newEmptyMVar :: IO (MVar String)
>>> tid <- forkIO (threadDelay 10000000 `finally` putMVar cleaned "cleanup ran")
>>> killThread tid
>>> takeMVar cleaned
"cleanup ran"
```

[[forkFinally]] forks a thread and runs a handler with the thread's outcome,
an `Either SomeException a`, whether it finished, threw, or was killed. The
handler runs with asynchronous exceptions masked from the start, so no
exception can arrive between the fork and the installation of the handler.

An exception that escapes a forked thread is printed to `stderr` and ends
only that thread, and the rest of the program keeps running. That is different from Java and Rust,
where you join a thread to observe its failure, because in Haskell nothing
reports the failure to the parent unless you arrange it. The pattern in the
next section does that.

Code that catches `SomeException` also catches `ThreadKilled`, so a catch-all
handler inside a loop can make a thread impossible to stop. See
[[errors#asynchronous-exceptions]] for how to rethrow asynchronous exceptions
from such a handler, and [[mask]] in [[control-exception:]] for protecting
critical sections.

## Running an action and waiting for its result

The `async` package provides `async`, `wait`, `cancel`, `race` and
`concurrently`, and most production code uses it. It is not shipped with
GHC. The core of it takes a few lines with `base` and `stm`:

```haskell
data Async a = Async ThreadId (TMVar (Either SomeException a))

async :: IO a -> IO (Async a)
async action = do
  var <- newEmptyTMVarIO
  tid <- forkFinally action (atomically . putTMVar var)
  pure (Async tid var)

waitCatch :: Async a -> STM (Either SomeException a)
waitCatch (Async _ var) = readTMVar var

wait :: Async a -> IO a
wait a = atomically (waitCatch a) >>= either throwIO pure

cancel :: Async a -> IO ()
cancel (Async tid _) = killThread tid

concurrently :: IO a -> IO b -> IO (a, b)
concurrently left right =
  bracket (async left) cancel $ \a ->
    bracket (async right) cancel $ \b ->
      (,) <$> wait a <*> wait b

>>> concurrently (pure (sum [1 .. 10])) (pure "done")
(55,"done")
>>> a <- async (evaluate (1 `div` (0 :: Int)))
>>> try (wait a) :: IO (Either ArithException Int)
Left divide by zero
```

`wait` rethrows the thread's exception in the waiting thread, which is how
failures reach the parent. `concurrently` cancels both threads if either
fails or if the parent is itself cancelled, because `bracket` runs `cancel`
on every exit path. Waiting for whichever of two threads finishes first is a
transaction that uses `orElse`:

```haskell cont
waitEither :: Async a -> Async b -> IO (Either a b)
waitEither a b = do
  r <- atomically (fmap Left (waitCatch a) `orElse` fmap Right (waitCatch b))
  case r of
    Left (Left e) -> throwIO e
    Left (Right x) -> pure (Left x)
    Right (Left e) -> throwIO e
    Right (Right y) -> pure (Right y)

>>> slow <- async (threadDelay 1000000 >> pure "slow")
>>> fast <- async (pure (42 :: Int))
>>> waitEither slow fast
Right 42
>>> cancel slow
```

The real `async` package adds more care around masking, exception wrapping
and `link`, which propagates a child's failure to its parent automatically.
Use it when the project can take a dependency outside the boot libraries.

## Timeouts

[[timeout]] from [[system-timeout:]] runs an action with a limit in
microseconds. It returns `Just` the result if the action finishes in time.
Otherwise it throws an asynchronous exception into the action, which runs the
action's cleanup handlers, and returns `Nothing`:

```haskell
import System.Timeout (timeout)

>>> timeout 100000 (threadDelay 2000000 >> pure "late")
Nothing
>>> timeout 1000000 (pure "on time")
Just "on time"
```

Because it works through an asynchronous exception, `timeout` can interrupt
any blocking `IO` operation, but it cannot interrupt a pure computation that
never allocates memory, since the runtime only delivers exceptions at
allocation points. A tight loop compiled with `-O` over unboxed values can
fail to stop. The GHC flag `-fno-omit-yields` fixes that at a small cost.

Inside `STM`, use [[registerDelay]], which returns a `TVar Bool` that becomes
`True` after the given time. It requires the threaded runtime.

## Parallelism

`forkIO` is meant for concurrency, which means having several tasks in
progress at once. To speed up a pure computation on several cores, most code
uses the `parallel` package from Hackage (`par`, `pseq` and evaluation
strategies), which is not shipped with GHC. With only the boot libraries,
start worker threads with `forkIO`, give each a slice of the work, and force each result to normal form with
`evaluate . force` from [[control-deepseq:]] inside the worker. Without the
`force`, the worker returns an unevaluated thunk and the parent ends up doing
the work.
