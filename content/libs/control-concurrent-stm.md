---
title: Control.Concurrent.STM
summary: Software transactional memory, with TVar, TMVar, TChan, TQueue, TBQueue and TArray built on it.
group: Concurrency
order: 1
module: Control.Concurrent.STM
package: stm
imports: import Control.Concurrent.STM; import Control.Concurrent; import Control.Exception
links: control-concurrent, control-concurrent-mvar, control-exception
---

Software transactional memory (STM) lets a thread read and write a group of
shared variables as one atomic step. You write the transaction as an ordinary
`STM` action and run it with [[atomically]]. The runtime runs it without
locks, checks at commit time that no other thread changed the variables it
read, and re-runs it from the start if one did. Transactions therefore never
deadlock on lock ordering, and they compose, because two `STM` actions
sequenced with `do` are still one transaction.

```haskell
transfer :: TVar Int -> TVar Int -> Int -> STM ()
transfer from to n = do
  balance <- readTVar from
  check (balance >= n)
  modifyTVar' from (subtract n)
  modifyTVar' to (+ n)

>>> a <- newTVarIO (100 :: Int)
>>> b <- newTVarIO (0 :: Int)
>>> atomically (transfer a b 30)
>>> atomically ((,) <$> readTVar a <*> readTVar b)
(70,30)
```

The module comes from the `stm` package, which ships with GHC. It re-exports
`Control.Monad.STM` and the modules for each transactional data structure, and
it is normally imported unqualified as `import Control.Concurrent.STM`.

## How transactions behave

- An `STM` action can only read and write transactional variables, and it
  cannot perform I/O. The type system enforces this, which is what makes it
  safe for the runtime to re-run a transaction.
- [[retry]] abandons the transaction and blocks the thread until one of the
  variables it has read changes. Blocking on a condition is written as
  `check condition`, with no condition variables or explicit wake-ups.
- [[orElse]] tries one transaction and falls back to another if the first
  calls `retry`. The `Alternative` instance makes `empty` the same as `retry`
  and `<|>` the same as `orElse`.
- An exception that escapes a transaction discards all of its writes, and
  `atomically` re-throws it.
- Long transactions that touch many variables can be re-run many times under
  contention. Keep transactions short and do expensive pure work outside them.
- `atomically` cannot be used inside another transaction, including through
  `unsafePerformIO`, and doing so throws an exception at run time.

`STM` has instances of `Functor`, `Applicative`, `Monad`, `Alternative`,
`MonadPlus`, `MonadFix`, and `Semigroup` and `Monoid` for results that have
them. The examples on this page synchronise threads through transactional
variables or `MVar`s so that the output is the same on every run.

## The STM monad

@type STM
newtype STM a

Represents a transaction that, when run with `atomically`, reads and writes transactional variables and returns an `a`.

`STM` is a monad, so transactions are built with `do` notation and the usual
combinators. Running one in `IO` is only possible through [[atomically]].

```haskell
>>> v <- newTVarIO (1 :: Int)
>>> let double = readTVar v >>= writeTVar v . (* 2)
>>> atomically (double >> double >> readTVar v)
4
>>> :t atomically (pure 'x')
atomically (pure 'x') :: IO Char
```

see: atomically, TVar

@fn atomically
atomically :: STM a -> IO a

Runs a transaction atomically and returns its result.

Other threads see either all of the transaction's writes or none of them, and
the transaction sees a consistent snapshot of every variable it reads. If
another thread commits a conflicting change first, the transaction is
re-executed, so any pure computation inside it may run more than once. Calls to
`atomically` cannot be nested.

```haskell
>>> counter <- newTVarIO (0 :: Int)
>>> done <- newEmptyMVar :: IO (MVar ())
>>> let bump = mapM_ (const (atomically (modifyTVar' counter (+ 1)))) [1 .. 1000 :: Int] >> putMVar done ()
>>> mapM_ (const (forkIO bump)) [1 .. 4 :: Int]
>>> mapM_ (const (takeMVar done)) [1 .. 4 :: Int]
>>> readTVarIO counter
4000
```

see: STM, retry, readTVarIO

@fn retry
retry :: STM a

Abandons the current transaction and blocks the thread until a variable it read has changed, then runs it again.

`retry` is how a transaction waits. It throws away every write made so far,
and the runtime wakes the thread only when another transaction commits a
write to one of the variables read before the `retry`. A transaction that
retries without having read any variable that another thread can change
receives `BlockedIndefinitelyOnSTM`.

```haskell
>>> gate <- newTVarIO False
>>> out <- newEmptyMVar :: IO (MVar String)
>>> _ <- forkIO (atomically (readTVar gate >>= \open -> if open then pure () else retry) >> putMVar out "gate opened")
>>> atomically (writeTVar gate True)
>>> takeMVar out
"gate opened"
>>> atomically retry :: IO ()
*** Exception: thread blocked indefinitely in an STM transaction
```

see: check, orElse

@fn orElse
orElse :: STM a -> STM a -> STM a

Runs the first transaction, and if it calls `retry`, discards its effects and runs the second instead.

If the second action also retries, the whole `orElse` retries and waits for a
change to any variable either branch read. An exception in the first branch is
not caught. `orElse` is associative, and `retry` is its identity, which makes
it easy to wait on whichever of several sources is ready first.

```haskell
>>> v <- newTVarIO (0 :: Int)
>>> atomically ((writeTVar v 5 >> retry) `orElse` readTVar v)
0
>>> q1 <- newTQueueIO :: IO (TQueue String)
>>> q2 <- newTQueueIO :: IO (TQueue String)
>>> atomically (writeTQueue q2 "from q2")
>>> atomically (readTQueue q1 `orElse` readTQueue q2)
"from q2"
```

see: retry, check

@fn check
check :: Bool -> STM ()

Retries the transaction unless the condition is `True`.

`check b` is `if b then pure () else retry`. It turns a condition on
transactional variables into a wait for that condition.

```haskell
>>> level <- newTVarIO (3 :: Int)
>>> atomically ((check . (> 0) =<< readTVar level) >> pure "positive")
"positive"
>>> atomically (((check . (> 5) =<< readTVar level) >> pure "big") `orElse` pure "small")
"small"
```

see: retry

@fn throwSTM
throwSTM :: Exception e => e -> STM a

Throws an exception from inside a transaction, discarding the transaction's writes.

The exception propagates out of [[atomically]] unless [[catchSTM]] handles it.
Because the writes are discarded, the variables keep the values they had
before the transaction started.

```haskell
>>> v <- newTVarIO (0 :: Int)
>>> atomically (writeTVar v 1 >> throwSTM (userError "boom")) :: IO ()
*** Exception: user error (boom)
>>> readTVarIO v
0
```

see: catchSTM, Control.Exception.throwIO

@fn catchSTM
catchSTM :: Exception e => STM a -> (e -> STM a) -> STM a

Runs a transaction and, if it throws an exception of type `e`, discards its writes and runs the handler.

Only the writes made by the protected action are undone. Writes made earlier in
the same transaction are kept. A `retry` inside the action is not an exception
and is not caught.

```haskell
>>> v <- newTVarIO (0 :: Int)
>>> let risky = writeTVar v 9 >> throwSTM (userError "x")
>>> atomically (catchSTM risky (\e -> (,) (show (e :: IOException)) <$> readTVar v))
("user error (x)",0)
>>> atomically (writeTVar v 1 >> catchSTM risky (\e -> const () (e :: IOException) <$ pure ()) >> readTVar v)
1
```

see: throwSTM, Control.Exception.catch

## TVar

A `TVar` is a single transactional variable, the basic building block that
every other type on this page is made from.

@type TVar
data TVar a

Represents a shared mutable variable that can be read and written inside transactions.

`TVar` has an `Eq` instance that compares identity. The contents are stored
lazily, so prefer [[modifyTVar']] or write evaluated values when a variable is
updated many times.

```haskell
>>> a <- newTVarIO 'a'
>>> b <- newTVarIO 'a'
>>> (a == a, a == b)
(True,False)
```

see: newTVar, readTVar, writeTVar

@fn newTVar
newTVar :: a -> STM (TVar a)
alias: newTVarIO

Creates a `TVar` holding the given value. `newTVarIO` does the same in `IO`.

`newTVarIO :: a -> IO (TVar a)` is faster than `atomically . newTVar` and,
unlike that, can be used with `unsafePerformIO` to create a top-level global
variable.

```haskell
>>> v <- atomically (newTVar "inside a transaction")
>>> readTVarIO v
"inside a transaction"
>>> w <- newTVarIO (42 :: Int)
>>> readTVarIO w
42
```

see: readTVar, writeTVar

@fn readTVar
readTVar :: TVar a -> STM a

Returns the current value of a `TVar` within a transaction.

Reading a variable adds it to the transaction's read set, so a later
[[retry]] waits for it to change and a concurrent write to it causes the
transaction to be re-run.

```haskell
>>> v <- newTVarIO [1, 2, 3]
>>> atomically (sum <$> readTVar v)
6
```

see: readTVarIO, writeTVar

@fn readTVarIO
readTVarIO :: TVar a -> IO a

Returns the current value of a `TVar` without starting a transaction.

It gives the same result as `atomically (readTVar v)` but is much cheaper. Use
it when you need one variable. For a consistent view of two or more variables,
read them in one transaction.

```haskell
>>> v <- newTVarIO 'r'
>>> readTVarIO v
'r'
```

see: readTVar

@fn writeTVar
writeTVar :: TVar a -> a -> STM ()

Sets the value of a `TVar` within a transaction.

The new value becomes visible to other threads only when the transaction
commits, and it is stored without being evaluated.

```haskell
>>> v <- newTVarIO (0 :: Int)
>>> atomically (writeTVar v 10)
>>> readTVarIO v
10
```

see: modifyTVar, swapTVar

@fn modifyTVar
modifyTVar :: TVar a -> (a -> a) -> STM ()
alias: modifyTVar'

Applies a function to the value of a `TVar`. `modifyTVar'` evaluates the new value to weak head normal form before storing it.

`modifyTVar` stores the application `f x` as a thunk. On a counter that is
bumped often, this builds a chain of unevaluated additions, so `modifyTVar'`
is the better choice in most cases.

```haskell
>>> v <- newTVarIO (1 :: Int)
>>> atomically (modifyTVar v (+ 1))
>>> atomically (modifyTVar' v (* 10))
>>> readTVarIO v
20
```

see: stateTVar, writeTVar

@fn stateTVar
stateTVar :: TVar s -> (s -> (a, s)) -> STM a

Applies a state-transition function to a `TVar`, stores the new state and returns the result.

This is the `TVar` counterpart of `state` from [[control-monad-state:]] and
of `atomicModifyIORef` for `IORef`s.

```haskell
>>> next <- newTVarIO (100 :: Int)
>>> atomically (stateTVar next (\n -> (n, n + 1)))
100
>>> readTVarIO next
101
```

see: modifyTVar, swapTVar

@fn swapTVar
swapTVar :: TVar a -> a -> STM a

Stores a new value in a `TVar` and returns the old one.

```haskell
>>> v <- newTVarIO "old"
>>> atomically (swapTVar v "new")
"old"
>>> readTVarIO v
"new"
```

see: writeTVar, stateTVar

@fn registerDelay
registerDelay :: Int -> IO (TVar Bool)

Returns a `TVar` that becomes `True` after the given number of microseconds.

This makes a timeout something a transaction can wait on, usually combined
with [[orElse]]. It requires the threaded runtime (`-threaded`), and it throws
an exception on the non-threaded one.

```haskell
>>> timer <- registerDelay 10000
>>> q <- newTQueueIO :: IO (TQueue String)
>>> atomically (readTQueue q `orElse` (readTVar timer >>= check >> pure "timed out"))
"timed out"
```

see: Control.Concurrent.threadDelay, System.Timeout.timeout

@fn mkWeakTVar
mkWeakTVar :: TVar a -> IO () -> IO (Weak (TVar a))

Creates a weak pointer to a `TVar`, with a finalizer that runs after the `TVar` is garbage collected.

When the finalizer runs depends on the garbage collector, and it may not run
at all before the program exits.

```haskell
import System.Mem.Weak (deRefWeak)

>>> v <- newTVarIO ()
>>> w <- mkWeakTVar v (pure ())
>>> fmap (== v) <$> deRefWeak w
Just True
```

see: mkWeakTMVar

## TMVar

A `TMVar` is the transactional version of an [[Control.Concurrent.MVar.MVar|MVar]].
It is either empty or full, and its operations retry where the `MVar`
operations would block. Because it lives in `STM`, taking from two `TMVar`s at
once, or from whichever one is full first, is a single atomic step.

@type TMVar
newtype TMVar a

Represents a transactional variable that is either empty or holds one value.

A `TMVar` is a `TVar (Maybe a)` with operations that retry on the wrong state.
It has an `Eq` instance that compares identity.

```haskell
>>> m <- newEmptyTMVarIO :: IO (TMVar Int)
>>> atomically (putTMVar m 1 >> takeTMVar m)
1
```

see: newTMVar, Control.Concurrent.MVar.MVar

@fn newTMVar
newTMVar :: a -> STM (TMVar a)
alias: newTMVarIO

Creates a full `TMVar` holding the given value. `newTMVarIO` does the same in `IO`.

```haskell
>>> m <- newTMVarIO "full"
>>> atomically (isEmptyTMVar m)
False
>>> m2 <- atomically (newTMVar 'c')
>>> atomically (readTMVar m2)
'c'
```

see: newEmptyTMVar

@fn newEmptyTMVar
newEmptyTMVar :: STM (TMVar a)
alias: newEmptyTMVarIO

Creates an empty `TMVar`. `newEmptyTMVarIO` does the same in `IO`.

```haskell
>>> m <- newEmptyTMVarIO :: IO (TMVar ())
>>> atomically (isEmptyTMVar m)
True
>>> atomically (newEmptyTMVar >>= isEmptyTMVar)
True
```

see: newTMVar

@fn takeTMVar
takeTMVar :: TMVar a -> STM a

Returns the contents of a `TMVar` and leaves it empty, retrying while it is empty.

The following example takes from two `TMVar`s in one transaction, which waits
until both are full and never takes from only one of them.

```haskell
>>> a <- newEmptyTMVarIO :: IO (TMVar Int)
>>> b <- newEmptyTMVarIO :: IO (TMVar Int)
>>> out <- newEmptyMVar :: IO (MVar Int)
>>> _ <- forkIO (atomically ((+) <$> takeTMVar a <*> takeTMVar b) >>= putMVar out)
>>> atomically (putTMVar a 1)
>>> atomically (putTMVar b 2)
>>> takeMVar out
3
```

see: putTMVar, tryTakeTMVar

@fn putTMVar
putTMVar :: TMVar a -> a -> STM ()

Fills an empty `TMVar`, retrying while it is full.

```haskell
>>> m <- newEmptyTMVarIO :: IO (TMVar String)
>>> atomically (putTMVar m "x")
>>> atomically ((putTMVar m "y" >> pure "stored") `orElse` pure "was full")
"was full"
```

see: takeTMVar, tryPutTMVar, writeTMVar

@fn readTMVar
readTMVar :: TMVar a -> STM a

Returns the contents of a `TMVar` without emptying it, retrying while it is empty.

```haskell
>>> m <- newTMVarIO (7 :: Int)
>>> atomically (readTMVar m)
7
>>> atomically (isEmptyTMVar m)
False
```

see: tryReadTMVar, takeTMVar

@fn writeTMVar
writeTMVar :: TMVar a -> a -> STM ()
since: stm-2.5.1

Stores a value in a `TMVar` whether it is empty or full, replacing any previous value.

```haskell
>>> m <- newTMVarIO 'a'
>>> atomically (writeTMVar m 'b')
>>> atomically (takeTMVar m)
'b'
>>> atomically (writeTMVar m 'c' >> readTMVar m)
'c'
```

see: putTMVar, swapTMVar

@fn swapTMVar
swapTMVar :: TMVar a -> a -> STM a

Replaces the contents of a full `TMVar` and returns the old value, retrying while it is empty.

```haskell
>>> m <- newTMVarIO (1 :: Int)
>>> atomically (swapTMVar m 5)
1
>>> atomically (readTMVar m)
5
```

see: writeTMVar

@fn tryTakeTMVar
tryTakeTMVar :: TMVar a -> STM (Maybe a)

Takes the contents of a `TMVar` if it is full, and returns `Nothing` if it is empty.

```haskell
>>> m <- newTMVarIO 'q'
>>> atomically (tryTakeTMVar m)
Just 'q'
>>> atomically (tryTakeTMVar m)
Nothing
```

see: takeTMVar

@fn tryPutTMVar
tryPutTMVar :: TMVar a -> a -> STM Bool

Fills a `TMVar` if it is empty, and returns `False` without changing it if it is full.

```haskell
>>> m <- newEmptyTMVarIO :: IO (TMVar Int)
>>> atomically (tryPutTMVar m 1)
True
>>> atomically (tryPutTMVar m 2)
False
>>> atomically (readTMVar m)
1
```

see: putTMVar

@fn tryReadTMVar
tryReadTMVar :: TMVar a -> STM (Maybe a)

Returns the contents of a `TMVar` without emptying it, or `Nothing` if it is empty.

```haskell
>>> m <- newTMVarIO True
>>> atomically (tryReadTMVar m)
Just True
>>> atomically (newEmptyTMVar >>= tryReadTMVar :: STM (Maybe Int))
Nothing
```

see: readTMVar

@fn isEmptyTMVar
isEmptyTMVar :: TMVar a -> STM Bool

Returns `True` if the `TMVar` is empty.

Unlike `isEmptyMVar`, the answer stays valid for the rest of the transaction,
so it is safe to act on it.

```haskell
>>> m <- newEmptyTMVarIO :: IO (TMVar ())
>>> atomically (isEmptyTMVar m)
True
>>> atomically (putTMVar m () >> isEmptyTMVar m)
False
```

see: tryReadTMVar

@fn mkWeakTMVar
mkWeakTMVar :: TMVar a -> IO () -> IO (Weak (TMVar a))

Creates a weak pointer to a `TMVar`, with a finalizer that runs after the `TMVar` is garbage collected.

```haskell
import System.Mem.Weak (deRefWeak)

>>> m <- newEmptyTMVarIO :: IO (TMVar ())
>>> w <- mkWeakTMVar m (pure ())
>>> fmap (== m) <$> deRefWeak w
Just True
```

see: mkWeakTVar

## TChan

A `TChan` is an unbounded FIFO channel, the transactional version of a
[[Control.Concurrent.Chan.Chan|Chan]]. It supports several readers that each
see every item, through [[dupTChan]] and broadcast channels. When you need
only one reader end, [[TQueue]] is faster.

@type TChan
data TChan a

Represents an unbounded FIFO channel whose operations run inside transactions.

`TChan` has an `Eq` instance that compares identity. Items are stored
unevaluated.

```haskell
>>> c <- newTChanIO :: IO (TChan Int)
>>> atomically (writeTChan c 1 >> writeTChan c 2)
>>> atomically ((,) <$> readTChan c <*> readTChan c)
(1,2)
```

see: newTChan, TQueue

@fn newTChan
newTChan :: STM (TChan a)
alias: newTChanIO

Creates an empty channel. `newTChanIO` does the same in `IO`.

```haskell
>>> c <- newTChanIO :: IO (TChan String)
>>> atomically (isEmptyTChan c)
True
>>> atomically (newTChan >>= \c' -> writeTChan c' 'x' >> readTChan c')
'x'
```

see: newBroadcastTChan

@fn newBroadcastTChan
newBroadcastTChan :: STM (TChan a)
alias: newBroadcastTChanIO

Creates a write-only channel whose items reach only the readers created from it with `dupTChan`.

Items written while no reader exists are dropped and can be garbage collected,
which a channel from [[newTChan]] that nobody reads cannot do. Reading from
the broadcast channel itself is an error.

```haskell
>>> bc <- newBroadcastTChanIO :: IO (TChan Int)
>>> atomically (writeTChan bc 1)
>>> r <- atomically (dupTChan bc)
>>> atomically (writeTChan bc 2)
>>> atomically (tryReadTChan r)
Just 2
>>> atomically (readTChan bc)
*** Exception: reading from a TChan created by newBroadcastTChanIO; use dupTChan first
```

see: dupTChan

@fn dupTChan
dupTChan :: TChan a -> STM (TChan a)

Creates a new read end that receives every item written to the channel after the call.

The duplicate starts empty. Both read ends then see every item written to
either of them, and each consumes items independently.

```haskell
>>> c <- newTChanIO :: IO (TChan Int)
>>> atomically (writeTChan c 1)
>>> d <- atomically (dupTChan c)
>>> atomically (writeTChan c 2)
>>> atomically (readTChan d)
2
>>> atomically (readTChan c)
1
```

see: cloneTChan, newBroadcastTChan

@fn cloneTChan
cloneTChan :: TChan a -> STM (TChan a)

Creates a new read end that starts with the same unread items as the original and receives every later write.

```haskell
>>> c <- newTChanIO :: IO (TChan Int)
>>> atomically (mapM_ (writeTChan c) [1, 2, 3])
>>> d <- atomically (cloneTChan c)
>>> atomically (readTChan c)
1
>>> atomically ((,,) <$> readTChan d <*> readTChan d <*> readTChan d)
(1,2,3)
```

see: dupTChan

@fn writeTChan
writeTChan :: TChan a -> a -> STM ()

Appends a value to the end of a channel.

The write never retries, because the channel has no capacity limit.

```haskell
>>> c <- newTChanIO :: IO (TChan Char)
>>> atomically (mapM_ (writeTChan c) "ab")
>>> atomically (readTChan c)
'a'
```

see: readTChan, unGetTChan

@fn readTChan
readTChan :: TChan a -> STM a

Removes and returns the value at the front of a channel, retrying while it is empty.

```haskell
>>> c <- newTChanIO :: IO (TChan String)
>>> _ <- forkIO (atomically (writeTChan c "sent"))
>>> atomically (readTChan c)
"sent"
```

see: tryReadTChan, peekTChan

@fn tryReadTChan
tryReadTChan :: TChan a -> STM (Maybe a)

Removes and returns the value at the front of a channel, or returns `Nothing` if it is empty.

```haskell
>>> c <- newTChanIO :: IO (TChan Int)
>>> atomically (tryReadTChan c)
Nothing
>>> atomically (writeTChan c 5 >> tryReadTChan c)
Just 5
```

see: readTChan

@fn peekTChan
peekTChan :: TChan a -> STM a

Returns the value at the front of a channel without removing it, retrying while it is empty.

```haskell
>>> c <- newTChanIO :: IO (TChan Int)
>>> atomically (writeTChan c 9)
>>> atomically (peekTChan c)
9
>>> atomically (readTChan c)
9
```

see: tryPeekTChan, readTChan

@fn tryPeekTChan
tryPeekTChan :: TChan a -> STM (Maybe a)

Returns the value at the front of a channel without removing it, or `Nothing` if it is empty.

```haskell
>>> c <- newTChanIO :: IO (TChan Char)
>>> atomically (tryPeekTChan c)
Nothing
>>> atomically (writeTChan c 'p' >> tryPeekTChan c)
Just 'p'
```

see: peekTChan

@fn unGetTChan
unGetTChan :: TChan a -> a -> STM ()

Puts a value back at the front of a channel, so that it is the next one read.

```haskell
>>> c <- newTChanIO :: IO (TChan Int)
>>> atomically (writeTChan c 1)
>>> atomically (unGetTChan c 0)
>>> atomically ((,) <$> readTChan c <*> readTChan c)
(0,1)
```

see: writeTChan

@fn isEmptyTChan
isEmptyTChan :: TChan a -> STM Bool

Returns `True` if the channel has no items to read.

```haskell
>>> c <- newTChanIO :: IO (TChan ())
>>> atomically (isEmptyTChan c)
True
>>> atomically (writeTChan c () >> isEmptyTChan c)
False
```

see: tryReadTChan

## TQueue

A `TQueue` is an unbounded FIFO queue with a single read end. It is
implemented as a pair of lists, so reads and writes take amortised *O(1)*
time, and it is faster than a [[TChan]] when you do not need [[dupTChan]].

@type TQueue
data TQueue a

Represents an unbounded FIFO queue whose operations run inside transactions.

`TQueue` has an `Eq` instance that compares identity.

```haskell
>>> q <- newTQueueIO :: IO (TQueue Int)
>>> atomically (mapM_ (writeTQueue q) [1, 2, 3])
>>> atomically (flushTQueue q)
[1,2,3]
```

see: newTQueue, TBQueue, TChan

@fn newTQueue
newTQueue :: STM (TQueue a)
alias: newTQueueIO

Creates an empty queue. `newTQueueIO` does the same in `IO`.

```haskell
>>> q <- newTQueueIO :: IO (TQueue String)
>>> atomically (isEmptyTQueue q)
True
>>> atomically (newTQueue >>= \q' -> writeTQueue q' 'z' >> readTQueue q')
'z'
```

see: newTBQueue

@fn writeTQueue
writeTQueue :: TQueue a -> a -> STM ()

Appends a value to the end of a queue.

The write never retries, because the queue has no capacity limit.

```haskell
>>> q <- newTQueueIO :: IO (TQueue Char)
>>> atomically (writeTQueue q 'a' >> writeTQueue q 'b')
>>> atomically (flushTQueue q)
"ab"
```

see: readTQueue, unGetTQueue

@fn readTQueue
readTQueue :: TQueue a -> STM a

Removes and returns the value at the front of a queue, retrying while it is empty.

The following example runs a worker that reads jobs until it sees `0`, and
reports the total through an `MVar`.

```haskell
>>> jobs <- newTQueueIO :: IO (TQueue Int)
>>> total <- newEmptyMVar :: IO (MVar Int)
>>> let loop acc = atomically (readTQueue jobs) >>= \n -> if n == 0 then putMVar total acc else loop (acc + n)
>>> _ <- forkIO (loop 0)
>>> atomically (mapM_ (writeTQueue jobs) [5, 10, 20, 0])
>>> takeMVar total
35
```

see: tryReadTQueue, flushTQueue

@fn tryReadTQueue
tryReadTQueue :: TQueue a -> STM (Maybe a)

Removes and returns the value at the front of a queue, or returns `Nothing` if it is empty.

```haskell
>>> q <- newTQueueIO :: IO (TQueue Int)
>>> atomically (tryReadTQueue q)
Nothing
>>> atomically (writeTQueue q 3 >> tryReadTQueue q)
Just 3
```

see: readTQueue

@fn flushTQueue
flushTQueue :: TQueue a -> STM [a]

Removes every item from a queue and returns them in FIFO order.

It never retries, and it returns `[]` for an empty queue. Draining a queue in
one transaction lets a consumer process items in batches.

```haskell
>>> q <- newTQueueIO :: IO (TQueue Int)
>>> atomically (flushTQueue q)
[]
>>> atomically (mapM_ (writeTQueue q) [4, 5])
>>> atomically (flushTQueue q)
[4,5]
>>> atomically (isEmptyTQueue q)
True
```

see: readTQueue, flushTBQueue

@fn peekTQueue
peekTQueue :: TQueue a -> STM a

Returns the value at the front of a queue without removing it, retrying while it is empty.

```haskell
>>> q <- newTQueueIO :: IO (TQueue String)
>>> atomically (writeTQueue q "head")
>>> atomically (peekTQueue q)
"head"
>>> atomically (flushTQueue q)
["head"]
```

see: tryPeekTQueue

@fn tryPeekTQueue
tryPeekTQueue :: TQueue a -> STM (Maybe a)

Returns the value at the front of a queue without removing it, or `Nothing` if it is empty.

```haskell
>>> q <- newTQueueIO :: IO (TQueue Int)
>>> atomically (tryPeekTQueue q)
Nothing
>>> atomically (writeTQueue q 1 >> tryPeekTQueue q)
Just 1
```

see: peekTQueue

@fn unGetTQueue
unGetTQueue :: TQueue a -> a -> STM ()

Puts a value back at the front of a queue, so that it is the next one read.

```haskell
>>> q <- newTQueueIO :: IO (TQueue Char)
>>> atomically (mapM_ (writeTQueue q) "abc")
>>> atomically (unGetTQueue q 'z')
>>> atomically (flushTQueue q)
"zabc"
```

see: writeTQueue

@fn isEmptyTQueue
isEmptyTQueue :: TQueue a -> STM Bool

Returns `True` if the queue has no items.

```haskell
>>> q <- newTQueueIO :: IO (TQueue ())
>>> atomically (isEmptyTQueue q)
True
>>> atomically (writeTQueue q () >> isEmptyTQueue q)
False
```

see: tryReadTQueue

## TBQueue

A `TBQueue` is a FIFO queue with a fixed capacity. Writes retry while it is
full, which slows a producer down to the speed of its consumers. This is the
usual choice for a work queue between threads.

@type TBQueue
data TBQueue a

Represents a bounded FIFO queue whose operations run inside transactions.

`TBQueue` has an `Eq` instance that compares identity. Its length is tracked,
so [[lengthTBQueue]] takes *O(1)* time.

```haskell
>>> q <- newTBQueueIO 2 :: IO (TBQueue Int)
>>> atomically (writeTBQueue q 1 >> writeTBQueue q 2)
>>> atomically (isFullTBQueue q)
True
```

see: newTBQueue, TQueue

@fn newTBQueue
newTBQueue :: Natural -> STM (TBQueue a)
alias: newTBQueueIO

Creates an empty queue that holds at most the given number of items. `newTBQueueIO` does the same in `IO`.

The capacity is a `Natural`, so a negative literal is a compile-time error.
A queue with capacity 0 is always full, so every write to it retries.

```haskell
>>> q <- newTBQueueIO 3 :: IO (TBQueue String)
>>> atomically (lengthTBQueue q)
0
>>> z <- newTBQueueIO 0 :: IO (TBQueue Int)
>>> atomically (isFullTBQueue z)
True
```

see: newTQueue

@fn writeTBQueue
writeTBQueue :: TBQueue a -> a -> STM ()

Appends a value to the end of a queue, retrying while the queue is full.

```haskell
>>> q <- newTBQueueIO 1 :: IO (TBQueue Int)
>>> atomically (writeTBQueue q 1)
>>> atomically ((writeTBQueue q 2 >> pure "written") `orElse` pure "full")
"full"
>>> out <- newEmptyMVar :: IO (MVar String)
>>> _ <- forkIO (atomically (writeTBQueue q 2) >> putMVar out "second write done")
>>> atomically (readTBQueue q)
1
>>> takeMVar out
"second write done"
```

see: readTBQueue, isFullTBQueue

@fn readTBQueue
readTBQueue :: TBQueue a -> STM a

Removes and returns the value at the front of a queue, retrying while it is empty.

Reading frees a slot, which wakes a writer that was retrying on a full queue.

```haskell
>>> q <- newTBQueueIO 4 :: IO (TBQueue Char)
>>> atomically (mapM_ (writeTBQueue q) "xy")
>>> atomically (readTBQueue q)
'x'
```

see: tryReadTBQueue, flushTBQueue

@fn tryReadTBQueue
tryReadTBQueue :: TBQueue a -> STM (Maybe a)

Removes and returns the value at the front of a queue, or returns `Nothing` if it is empty.

```haskell
>>> q <- newTBQueueIO 2 :: IO (TBQueue Int)
>>> atomically (tryReadTBQueue q)
Nothing
>>> atomically (writeTBQueue q 8 >> tryReadTBQueue q)
Just 8
```

see: readTBQueue

@fn flushTBQueue
flushTBQueue :: TBQueue a -> STM [a]

Removes every item from a queue and returns them in FIFO order.

It never retries, and it returns `[]` for an empty queue.

```haskell
>>> q <- newTBQueueIO 5 :: IO (TBQueue Int)
>>> atomically (mapM_ (writeTBQueue q) [1, 2, 3])
>>> atomically (flushTBQueue q)
[1,2,3]
>>> atomically (lengthTBQueue q)
0
```

see: flushTQueue

@fn peekTBQueue
peekTBQueue :: TBQueue a -> STM a

Returns the value at the front of a queue without removing it, retrying while it is empty.

```haskell
>>> q <- newTBQueueIO 2 :: IO (TBQueue String)
>>> atomically (writeTBQueue q "first")
>>> atomically (peekTBQueue q)
"first"
>>> atomically (lengthTBQueue q)
1
```

see: tryPeekTBQueue

@fn tryPeekTBQueue
tryPeekTBQueue :: TBQueue a -> STM (Maybe a)

Returns the value at the front of a queue without removing it, or `Nothing` if it is empty.

```haskell
>>> q <- newTBQueueIO 2 :: IO (TBQueue Int)
>>> atomically (tryPeekTBQueue q)
Nothing
>>> atomically (writeTBQueue q 4 >> tryPeekTBQueue q)
Just 4
```

see: peekTBQueue

@fn unGetTBQueue
unGetTBQueue :: TBQueue a -> a -> STM ()

Puts a value back at the front of a queue, so that it is the next one read, retrying while the queue is full.

The put-back item takes a slot like any other. In stm 2.5.1 the operation
retries on a full queue. Putting an item back in the same transaction that
read it always succeeds, because the read freed a slot, but other code cannot
use it to push past the capacity.

```haskell
>>> q <- newTBQueueIO 3 :: IO (TBQueue Int)
>>> atomically (writeTBQueue q 1)
>>> atomically (unGetTBQueue q 0)
>>> atomically (flushTBQueue q)
[0,1]
```

see: writeTBQueue

@fn lengthTBQueue
lengthTBQueue :: TBQueue a -> STM Natural

Returns the number of items in the queue.

The length is stored, so this takes *O(1)* time.

```haskell
>>> q <- newTBQueueIO 10 :: IO (TBQueue Char)
>>> atomically (mapM_ (writeTBQueue q) "abc")
>>> atomically (lengthTBQueue q)
3
```

see: isFullTBQueue, isEmptyTBQueue

@fn isEmptyTBQueue
isEmptyTBQueue :: TBQueue a -> STM Bool

Returns `True` if the queue has no items.

```haskell
>>> q <- newTBQueueIO 1 :: IO (TBQueue ())
>>> atomically (isEmptyTBQueue q)
True
>>> atomically (writeTBQueue q () >> isEmptyTBQueue q)
False
```

see: isFullTBQueue

@fn isFullTBQueue
isFullTBQueue :: TBQueue a -> STM Bool

Returns `True` if the queue holds as many items as its capacity.

```haskell
>>> q <- newTBQueueIO 1 :: IO (TBQueue ())
>>> atomically (isFullTBQueue q)
False
>>> atomically (writeTBQueue q () >> isFullTBQueue q)
True
```

see: isEmptyTBQueue, lengthTBQueue

## TArray

@type TArray
newtype TArray i e

Represents a mutable array whose elements are separate `TVar`s, indexed by an `Ix` type.

`TArray` has no functions of its own in this module. It is used through the
`MArray` interface from `Data.Array.MArray` in the [[data-array:|array]]
package, with `STM` as the monad, so `newArray`, `readArray`, `writeArray` and
`getElems` all work inside a transaction. Because every element is its own
`TVar`, transactions that touch different elements do not conflict with each
other.

```haskell
import Data.Array.MArray (newArray, readArray, writeArray, getElems)

>>> arr <- atomically (newArray (0, 3) 'a') :: IO (TArray Int Char)
>>> atomically (writeArray arr 2 'z')
>>> atomically (readArray arr 2)
'z'
>>> atomically (getElems arr)
"aaza"
```

see: TVar, data-array:
