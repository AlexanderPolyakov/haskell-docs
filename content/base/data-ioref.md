---
title: Data.IORef
summary: Mutable references in the IO monad, with plain and atomic updates.
group: Data
order: 17
module: Data.IORef
imports: import Data.IORef
links: control-monad-st, control-concurrent-mvar
---

An `IORef a` is a mutable cell that holds one value of type `a`. You create,
read and write it only inside `IO`, so mutation stays visible in the types.
It is the closest thing in `base` to a mutable variable in other languages.

```haskell
>>> r <- newIORef (0 :: Int)
>>> modifyIORef' r (+ 1)
>>> modifyIORef' r (+ 1)
>>> readIORef r
2
```

The module is usually imported unqualified. An `IORef` stores whatever value
you give it without evaluating it, so a loop that calls [[modifyIORef]] many
times builds a chain of unevaluated `(+ 1)` applications that is only forced
when the value is read. The primed functions [[modifyIORef']] and
[[atomicModifyIORef']] evaluate the new value to weak head normal form before
storing it, and they are the right default for counters and accumulators.

Reads and writes of a single `IORef` are atomic, but a read followed by a
write is not. When several threads update the same reference, use
[[atomicModifyIORef']]. When an update involves more than one reference, or a
thread has to wait for a value, use an `MVar` from
[[control-concurrent-mvar:]] or `TVar` from [[control-concurrent-stm:]].

For mutable state that does not escape a pure computation, the `ST` monad
and `STRef` in [[control-monad-st:]] offer the same operations without `IO`.

## The type

@type IORef
newtype IORef a

Represents a mutable reference in the `IO` monad that holds a value of type `a`.

Two `IORef`s are equal under `==` when they are the same reference, which is
pointer identity. The contents are never compared. `IORef` has no `Show`
instance.

```haskell
>>> a <- newIORef 'x'
>>> b <- newIORef 'x'
>>> a == a
True
>>> a == b
False
```

see: newIORef, control-monad-st:STRef

## Creating and accessing

@fn newIORef
newIORef :: a -> IO (IORef a)

Creates a new reference holding the given value.

The initial value is stored unevaluated.

```haskell
>>> r <- newIORef "hello"
>>> readIORef r
"hello"
>>> u <- newIORef (undefined :: Int)
>>> writeIORef u 5 >> readIORef u
5
```

see: readIORef, writeIORef

@fn readIORef
readIORef :: IORef a -> IO a

Returns the current contents of a reference.

The value comes back as it was stored, so a thunk written with
[[writeIORef]] or [[modifyIORef]] is evaluated only when you use the result.

```haskell
>>> r <- newIORef [1, 2, 3]
>>> readIORef r
[1,2,3]
>>> length <$> readIORef r
3
```

see: writeIORef

@fn writeIORef
writeIORef :: IORef a -> a -> IO ()

Replaces the contents of a reference with a new value.

The value is not evaluated before it is stored.

```haskell
>>> r <- newIORef 'a'
>>> writeIORef r 'b'
>>> readIORef r
'b'
```

see: atomicWriteIORef, modifyIORef

## Modifying

@fn modifyIORef
modifyIORef :: IORef a -> (a -> a) -> IO ()
alias: modifyIORef'

Applies a function to the contents of a reference. `modifyIORef'` evaluates the result first.

`modifyIORef r f` reads the value, applies *f* and writes the result back.
The lazy version stores `f x` as a thunk, so repeated calls in a loop build
up a long chain of pending applications that can exhaust memory or overflow
the stack when it is finally evaluated. `modifyIORef'` forces the new value
to weak head normal form before writing it, which avoids this for numbers
and other flat values.

Neither version is atomic. Another thread can write the reference between
the read and the write, so use [[atomicModifyIORef']] for shared state.

```haskell
>>> r <- newIORef (0 :: Int)
>>> mapM_ (\_ -> modifyIORef' r (+ 1)) [1 .. 100000]
>>> readIORef r
100000
>>> s <- newIORef "abc"
>>> modifyIORef s reverse
>>> readIORef s
"cba"
```

The following example shows the difference in strictness. The lazy version
stores the error as a thunk, and the strict one throws at once:

```haskell
>>> r <- newIORef (1 :: Int)
>>> modifyIORef r (\_ -> error "boom")
>>> modifyIORef' r (\_ -> error "boom")
*** Exception: boom
```

see: atomicModifyIORef', writeIORef

@fn atomicModifyIORef'
atomicModifyIORef' :: IORef a -> (a -> (a, b)) -> IO b
alias: atomicModifyIORef

Atomically replaces the contents of a reference and returns an extra result computed alongside it.

The function receives the old value and returns a pair of the new value and
a result for the caller. No other thread can change the reference between
the read and the write, so this is the standard way to implement counters,
ID supplies and similar shared state with a single `IORef`.

`atomicModifyIORef'` evaluates both the new value and the result to weak head
normal form. The older `atomicModifyIORef` evaluates neither, which leaks
thunks in the same way as [[modifyIORef]], so prefer the primed version.

```haskell
>>> counter <- newIORef (0 :: Int)
>>> atomicModifyIORef' counter (\n -> (n + 1, n))
0
>>> atomicModifyIORef' counter (\n -> (n + 1, n))
1
>>> readIORef counter
2
>>> atomicModifyIORef' counter (\n -> (n * 10, ()))
>>> readIORef counter
20
```

see: modifyIORef, atomicWriteIORef

@fn atomicWriteIORef
atomicWriteIORef :: IORef a -> a -> IO ()

Replaces the contents of a reference with a memory barrier, so earlier writes are visible to other threads first.

On architectures with weak memory ordering, a plain [[writeIORef]] can
become visible to another thread before writes that preceded it.
`atomicWriteIORef` prevents that reordering. Like `writeIORef`, it does not
evaluate the value.

```haskell
>>> r <- newIORef "old"
>>> atomicWriteIORef r "new"
>>> readIORef r
"new"
```

see: writeIORef, atomicModifyIORef'

## Weak pointers

@fn mkWeakIORef
mkWeakIORef :: IORef a -> IO () -> IO (Weak (IORef a))

Creates a weak pointer to a reference and attaches a finalizer that runs after the reference is garbage collected.

The weak pointer does not keep the reference alive. Use `deRefWeak` from
`System.Mem.Weak` to get the reference back while it still exists. The
finalizer runs at some point after collection, possibly never if the program
exits first, so it is not suitable for releasing resources that must be
released promptly.

```haskell
import System.Mem.Weak (deRefWeak)

>>> r <- newIORef 'x'
>>> w <- mkWeakIORef r (pure ())
>>> Just r' <- deRefWeak w
>>> readIORef r'
'x'
```

see: newIORef
