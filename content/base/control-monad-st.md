---
title: Control.Monad.ST and Data.STRef
summary: The ST monad for local mutable state behind a pure interface, and its references.
group: Data
order: 18
module: Control.Monad.ST, Data.STRef
imports: import Control.Monad.ST; import Data.STRef
links: data-ioref
---

The `ST` monad runs code that mutates memory, and [[runST]] turns such a
computation back into a pure value. It lets you write an algorithm with
in-place updates, such as a counting loop or a union-find, and give it an
ordinary function type.

```haskell
sumST :: [Int] -> Int
sumST xs = runST $ do
  acc <- newSTRef 0
  mapM_ (\x -> modifySTRef' acc (+ x)) xs
  readSTRef acc

>>> sumST [1 .. 100]
5050
```

The type `ST s a` has an extra parameter *s*, called the state thread. It
never stands for a real type. `runST` requires its argument to work for every
possible *s*, and every `STRef s a` created inside the computation carries
the same *s*, so a reference cannot leave the `runST` call that created it.
The type checker rejects any attempt to return one, which is what makes the
mutation invisible from outside.

```haskell
>>> runST (newSTRef 'x')
error: the STRef would escape its scope
```

`ST` cannot do any input or output. Mutable arrays that work in `ST` are in
`Data.Array.ST` from the `array` package ([[data-array:]]). For mutable
state in `IO`, see [[data-ioref:]].

Both modules are normally imported unqualified. `Control.Monad.ST` is the
strict `ST` monad, which runs each action when it is sequenced. A lazy
variant lives in `Control.Monad.ST.Lazy` and is rarely needed.

## The ST monad

@type ST
newtype ST s a

Represents a computation in state thread *s* that may mutate references and arrays and returns an `a`.

`ST s` is a `Functor`, `Applicative` and `Monad`, so you sequence it with
`do` notation as you would `IO`. `ST s a` is also a `Semigroup` and `Monoid`
when `a` is, combining results. Values of type `ST s a` can only be run with
[[runST]], or with [[stToIO]] when *s* is [[RealWorld]].

```haskell
>>> runST (pure 42)
42
>>> runST (do { r <- newSTRef "a"; modifySTRef r (++ "b"); readSTRef r })
"ab"
```

see: runST, STRef

@fn runST
runST :: (forall s. ST s a) -> a

Runs a state-thread computation and returns its result as a pure value.

The rank-2 type means the argument must be polymorphic in *s*, which keeps
references created inside from escaping. Because of that type, `runST` is
often applied with `$`, as in `runST $ do ...`. GHC has a special rule that
makes `runST $ e` type-check even though `$` is an ordinary function.

```haskell
fib :: Int -> Integer
fib n = runST $ do
  a <- newSTRef 0
  b <- newSTRef 1
  let step = do
        x <- readSTRef a
        y <- readSTRef b
        writeSTRef a y
        writeSTRef b $! x + y
  mapM_ (const step) [1 .. n]
  readSTRef a

>>> fib 10
55
>>> fib 90
2880067194370816120
```

see: ST, stToIO

@fn fixST
fixST :: (a -> ST s a) -> ST s a

Runs a computation that receives its own eventual result as an argument.

This is the `MonadFix` instance of `ST`, and it backs `mdo` and `rec` blocks
in `ST`. The function must not force its argument before returning. If it does, the
computation has no result to give it, and the program loops or fails with a
`<<loop>>` exception, depending on how it is compiled.

```haskell
>>> take 5 (runST (fixST (\xs -> pure (1 : map (* 2) xs))))
[1,2,4,8,16]
```

see: system-io:fixIO

@fn stToIO
stToIO :: ST RealWorld a -> IO a

Runs an `ST` computation in the `IO` monad.

The state thread must be [[RealWorld]], the same thread that `IO` uses, so
references created this way can be shared between `ST` code and `IO` code.

```haskell
>>> r <- stToIO (newSTRef (10 :: Int))
>>> stToIO (modifySTRef r (* 2))
>>> stToIO (readSTRef r)
20
```

see: runST, RealWorld

@type RealWorld
data RealWorld

Identifies the state thread used by `IO`.

`RealWorld` has no values. It appears as the *s* parameter when `ST` code
runs inside `IO` through [[stToIO]], and in the representation of `IO`
itself.

```haskell
>>> :t stToIO (newSTRef True)
stToIO (newSTRef True) :: IO (STRef RealWorld Bool)
```

see: stToIO

## References

@type STRef
data STRef s a
module: Data.STRef

Represents a mutable reference in state thread *s* that holds a value of type `a`.

An `STRef` is the `ST` counterpart of `IORef` and behaves the same way. It
stores values unevaluated, and two references are `==` only when they are
the same reference.

```haskell
>>> runST (do { a <- newSTRef 1; b <- newSTRef 1; pure (a == a, a == b) })
(True,False)
```

see: data-ioref:IORef

@fn newSTRef
newSTRef :: a -> ST s (STRef s a)
module: Data.STRef

Creates a new reference holding the given value.

```haskell
>>> runST (newSTRef 'q' >>= readSTRef)
'q'
```

see: readSTRef

@fn readSTRef
readSTRef :: STRef s a -> ST s a
module: Data.STRef

Returns the current contents of a reference.

```haskell
>>> runST (do { r <- newSTRef [3, 1, 2]; xs <- readSTRef r; pure (maximum xs) })
3
```

see: writeSTRef

@fn writeSTRef
writeSTRef :: STRef s a -> a -> ST s ()
module: Data.STRef

Replaces the contents of a reference with a new value.

The value is stored without being evaluated.

```haskell
>>> runST (do { r <- newSTRef 0; writeSTRef r 7; readSTRef r })
7
```

see: modifySTRef

@fn modifySTRef
modifySTRef :: STRef s a -> (a -> a) -> ST s ()
alias: modifySTRef'
module: Data.STRef

Applies a function to the contents of a reference. `modifySTRef'` evaluates the result first.

The lazy `modifySTRef` stores the application as a thunk, so many updates in
a loop build up a chain of pending work. `modifySTRef'` forces the new value
to weak head normal form before storing it, which is what you want for
counters and accumulators.

```haskell
>>> runST (do { r <- newSTRef 0; mapM_ (\x -> modifySTRef' r (+ x)) [1 .. 1000]; readSTRef r })
500500
>>> runST (do { r <- newSTRef 1; modifySTRef r (\_ -> undefined); modifySTRef r (const 2); readSTRef r })
2
>>> runST (do { r <- newSTRef 1; modifySTRef' r (\_ -> undefined); readSTRef r })
*** Exception: Prelude.undefined
```

see: data-ioref:modifyIORef
