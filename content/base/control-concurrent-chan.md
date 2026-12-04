---
title: Control.Concurrent.Chan
summary: Unbounded FIFO channels between threads, and the QSem and QSemN semaphores.
group: Concurrency
order: 3
module: Control.Concurrent.Chan, Control.Concurrent.QSem, Control.Concurrent.QSemN
imports: import Control.Concurrent; import Control.Exception
links: control-concurrent-mvar, control-concurrent
---

A `Chan a` is an unbounded first-in, first-out queue that any number of
threads can write to and read from. Writing never blocks, and reading blocks
until an item is available. This page also documents the two semaphore types
in `Control.Concurrent.QSem` and `Control.Concurrent.QSemN`.

```haskell
>>> ch <- newChan :: IO (Chan String)
>>> _ <- forkIO (mapM_ (writeChan ch) ["one", "two", "three"])
>>> mapM (const (readChan ch)) [1 .. 3 :: Int]
["one","two","three"]
```

All three modules are re-exported by `Control.Concurrent`, so the usual import
is `import Control.Concurrent`. They are built from [[MVar]]s.

Because a `Chan` has no bound, a producer that is faster than its consumers
fills memory without ever being slowed down. If you need back-pressure, a
non-blocking read, or to read from one of several channels, use `TBQueue`,
`TQueue` or `TChan` from [[control-concurrent-stm:]]. Those support all three,
while `Chan` supports none of them.

## Channels

@type Chan
data Chan a

Represents an unbounded FIFO channel carrying values of type `a`.

`Chan` has an `Eq` instance that compares identity. Items are stored
unevaluated.

```haskell
>>> a <- newChan :: IO (Chan Int)
>>> b <- newChan :: IO (Chan Int)
>>> (a == a, a == b)
(True,False)
```

see: newChan, Control.Concurrent.STM.TQueue

@fn newChan
newChan :: IO (Chan a)

Creates an empty channel.

```haskell
>>> ch <- newChan :: IO (Chan Char)
>>> writeChan ch 'x'
>>> readChan ch
'x'
```

see: writeChan, readChan

@fn writeChan
writeChan :: Chan a -> a -> IO ()

Appends a value to the end of a channel.

The write does not block, because the channel has no capacity limit. Each
item is delivered to one reader of the channel, and to every channel created
from it with [[dupChan]].

```haskell
>>> ch <- newChan :: IO (Chan Int)
>>> mapM_ (writeChan ch) [1, 2, 3]
>>> readChan ch
1
>>> readChan ch
2
```

see: writeList2Chan, readChan

@fn readChan
readChan :: Chan a -> IO a

Removes and returns the value at the front of a channel, blocking while it is empty.

Readers that block on the same channel are served in the order they arrived.

```haskell
>>> ch <- newChan :: IO (Chan String)
>>> _ <- forkIO (writeChan ch "late")
>>> readChan ch
"late"
>>> newChan >>= \c -> readChan (c :: Chan ())
*** Exception: thread blocked indefinitely in an MVar operation
```

see: writeChan, getChanContents

@fn writeList2Chan
writeList2Chan :: Chan a -> [a] -> IO ()

Writes every element of a list to a channel, in order.

The elements are written one at a time, so writes from other threads can be
interleaved with them. Passing an infinite list makes the call run forever.

```haskell
>>> ch <- newChan :: IO (Chan Int)
>>> writeList2Chan ch [10, 20, 30]
>>> mapM (const (readChan ch)) "abc"
[10,20,30]
```

see: writeChan

@fn getChanContents
getChanContents :: Chan a -> IO [a]

Returns a lazy list of every item that will ever be read from the channel.

The list is produced with lazy I/O. Each element is read from the channel only
when the list is forced that far, and forcing past the current end blocks
until another item is written. The list never ends, so take a finite prefix
of it. The items it reads are removed from the channel, so other readers do
not see them.

```haskell
>>> ch <- newChan :: IO (Chan Int)
>>> writeList2Chan ch [1 .. 5]
>>> xs <- getChanContents ch
>>> take 3 xs
[1,2,3]
```

see: readChan

@fn dupChan
dupChan :: Chan a -> IO (Chan a)

Creates a new channel that receives every item written to the original after the call.

The duplicate starts empty. Items written to either channel from then on
appear in both, and each channel is read independently. This turns a `Chan`
into a broadcast channel with one copy per subscriber.

```haskell
>>> ch <- newChan :: IO (Chan Int)
>>> writeList2Chan ch [1, 2, 3]
>>> sub <- dupChan ch
>>> writeChan ch 4
>>> readChan sub
4
>>> readChan ch
1
```

see: newChan, Control.Concurrent.STM.newBroadcastTChan

## Quantity semaphores

@type QSem
newtype QSem
module: Control.Concurrent.QSem

Represents a counting semaphore whose quantity changes by one at a time.

A `QSem` is typically used to limit how many threads run a section of code at
once. Waiters are woken in first-in, first-out order. The semaphore does not
record which thread holds a unit, so a thread that waits and then dies without
signalling loses that unit for good. Pair [[waitQSem]] and [[signalQSem]] with
`bracket_` so that an exception cannot leak a unit.

```haskell
>>> sem <- newQSem 2
>>> counter <- newMVar (0 :: Int)
>>> done <- newEmptyMVar :: IO (MVar ())
>>> let job = bracket_ (waitQSem sem) (signalQSem sem) (modifyMVar_ counter (pure . (+ 1))) >> putMVar done ()
>>> mapM_ (const (forkIO job)) [1 .. 5 :: Int]
>>> mapM_ (const (takeMVar done)) [1 .. 5 :: Int]
>>> readMVar counter
5
```

see: newQSem, QSemN

@fn newQSem
newQSem :: Int -> IO QSem
module: Control.Concurrent.QSem

Creates a semaphore with the given number of available units.

The initial quantity must not be negative. A negative argument throws an
`IOError`.

```haskell
>>> sem <- newQSem 1
>>> waitQSem sem
>>> signalQSem sem
>>> newQSem (-1) >> pure ()
*** Exception: user error (newQSem: Initial quantity must be non-negative)
```

see: waitQSem, signalQSem

@fn waitQSem
waitQSem :: QSem -> IO ()
module: Control.Concurrent.QSem

Takes one unit from the semaphore, blocking until one is available.

The wait is interruptible and safe against asynchronous exceptions, so a
thread killed while waiting does not take a unit.

```haskell
>>> sem <- newQSem 1
>>> waitQSem sem
>>> released <- newEmptyMVar :: IO (MVar String)
>>> _ <- forkIO (waitQSem sem >> putMVar released "second holder got the unit")
>>> signalQSem sem
>>> takeMVar released
"second holder got the unit"
```

see: signalQSem

@fn signalQSem
signalQSem :: QSem -> IO ()
module: Control.Concurrent.QSem

Returns one unit to the semaphore, waking the longest-waiting thread if there is one.

Signalling more often than waiting raises the quantity above its initial
value. Nothing checks the balance.

```haskell
>>> sem <- newQSem 0
>>> signalQSem sem
>>> waitQSem sem
>>> putStrLn "acquired"
acquired
```

see: waitQSem

@type QSemN
data QSemN
module: Control.Concurrent.QSemN

Represents a counting semaphore whose quantity can change by any amount at a time.

[[waitQSemN]] takes several units at once and blocks until all of them are
available. This suits resources with a size, such as a budget of bytes or of
connections, where different jobs need different amounts. The same caveat
about exceptions as for [[QSem]] applies, so use `bracket_`.

```haskell
>>> budget <- newQSemN 10
>>> waitQSemN budget 7
>>> waitQSemN budget 3
>>> signalQSemN budget 10
```

see: newQSemN, QSem

@fn newQSemN
newQSemN :: Int -> IO QSemN
module: Control.Concurrent.QSemN

Creates a general semaphore with the given initial quantity.

A negative initial quantity throws an `IOError`.

```haskell
>>> s <- newQSemN 4
>>> waitQSemN s 4
>>> newQSemN (-1) >> pure ()
*** Exception: user error (newQSemN: Initial quantity must be non-negative)
```

see: waitQSemN, signalQSemN

@fn waitQSemN
waitQSemN :: QSemN -> Int -> IO ()
module: Control.Concurrent.QSemN

Takes the given number of units from the semaphore, blocking until that many are available.

Units are not taken piecemeal, so a large request does not hold part of the
quantity while it waits.

```haskell
>>> s <- newQSemN 2
>>> got <- newEmptyMVar :: IO (MVar String)
>>> _ <- forkIO (waitQSemN s 3 >> putMVar got "took 3")
>>> signalQSemN s 1
>>> takeMVar got
"took 3"
```

see: signalQSemN

@fn signalQSemN
signalQSemN :: QSemN -> Int -> IO ()
module: Control.Concurrent.QSemN

Adds the given number of units to the semaphore and wakes any waiters whose requests can now be met.

```haskell
>>> s <- newQSemN 0
>>> signalQSemN s 5
>>> waitQSemN s 5
>>> putStrLn "all five units taken"
all five units taken
```

see: waitQSemN
