---
title: Control.Monad.Writer
summary: The Writer monad and WriterT transformer for computations that accumulate output alongside a result.
group: Monads
order: 3
module: Control.Monad.Writer
package: mtl
imports: import Control.Monad.Writer
links: monad-transformers
---

`Control.Monad.Writer` provides computations that produce a result together
with an accumulated output of type `w`, such as a log or a list of warnings.
Each step can append to the output with [[tell]], and the pieces are combined
with the `Monoid` instance of `w`. The computation cannot read the output
while it runs, except through [[listen]].

The module belongs to the `mtl` package (version 2.3.1), which ships with
GHC. It is imported unqualified:

```haskell no-test
import Control.Monad.Writer
```

The types [[WriterT]] and [[Writer]] come from the `transformers` package,
and the module re-exports them together with the [[MonadWriter]] class from
`mtl`. It also re-exports [[monad-transformers:MonadIO]],
[[monad-transformers:liftIO]], [[monad-transformers:MonadTrans]] and
[[monad-transformers:lift]], which are documented on
[[monad-transformers:]]. Since `mtl` 2.3 the module re-exports neither
`Control.Monad` nor `Data.Monoid`, so monoid wrappers such as `Sum` and
`First` need `import Data.Monoid`.

```haskell
import Data.Monoid (Sum (..))

collatz :: Int -> Writer [Int] Int
collatz 1 = pure 0
collatz n = do
  tell [n]
  steps <- collatz (if even n then n `div` 2 else 3 * n + 1)
  pure (steps + 1)

>>> runWriter (collatz 6)
(8,[6,3,10,5,16,8,4,2])
>>> runWriter (tell (Sum 3) >> tell (Sum 4))
((),Sum {getSum = 7})
```

## Performance

This module re-exports `Control.Monad.Writer.Lazy`, and
`Control.Monad.Writer.Strict` has the same interface with a stricter `>>=`.
In both variants the output is built with `<>` as the computation runs, and
the accumulated value is not forced, so a long-running writer holds a chain
of unevaluated appends. With a list as the output type, many small appends
can also take quadratic time in total, depending on how the binds nest. For long
computations, use a `DList` or `Data.Sequence` as the output, or use a
[[control-monad-state:StateT]] with a strict update such as
[[control-monad-state:modify']]. The `transformers` package also has
`Control.Monad.Trans.Writer.CPS`, which keeps the output in an accumulator
and avoids the space leak.

The lazy variant can return part of its output before the computation
finishes, so it works on infinite computations:

```haskell
>>> take 3 (execWriter (mapM_ (\x -> tell [x]) [1 ..]))
[1,2,3]
```

## The class

@class MonadWriter
class (Monoid w, Monad m) => MonadWriter w m | m -> w

Monads that accumulate an output of type `w` and can inspect and modify the output of a sub-computation.

The methods are [[writer]], [[tell]], [[listen]] and [[pass]], and the
minimal complete definition is `listen`, `pass` and either `writer` or
`tell`. The functional dependency `m -> w` means the monad determines the
output type. The laws relate the methods to the monoid:

- `tell mempty` = `return ()`
- `tell w1 >> tell w2` = `tell (w1 <> w2)`
- `listen (tell w)` = `tell w >> return ((), w)`

Instances exist for `WriterT w m`, for pairs `(w, a)` with a monoid `w`,
and for every other `mtl` transformer (`StateT`, `ReaderT`, `ExceptT`,
`MaybeT`) over a `MonadWriter` base.

```haskell
logStep :: MonadWriter [String] m => String -> m ()
logStep s = tell [s]

>>> runWriter (logStep "a" >> logStep "b")
((),["a","b"])
>>> logStep "in a pair" :: ([String], ())
(["in a pair"],())
```

see: WriterT, tell

@method tell
tell :: MonadWriter w m => w -> m ()

Appends a value to the output.

```haskell
>>> runWriter (tell "ab" >> tell "cd" >> pure 1)
(1,"abcd")
>>> execWriter (tell [1] >> tell [2, 3])
[1,2,3]
```

see: writer

@method writer
writer :: MonadWriter w m => (a, w) -> m a

Appends the second component of a pair to the output and returns the first.

Since [[Writer]] is a type synonym with no data constructor, `writer` takes
the place of one when you have a result and its output as a pair.

```haskell
>>> runWriter (writer (5, "five"))
(5,"five")
>>> runWriter (writer ('a', "x") >> writer ('b', "y"))
('b',"xy")
```

see: tell

@method listen
listen :: MonadWriter w m => m a -> m (a, w)
alias: listens

Runs a computation and returns its output alongside its result. `listens` applies a function to that output first.

The output of the computation is still appended to the overall output, so
`listen` only observes it.

```haskell
>>> runWriter (listen (tell "x" >> pure 1))
((1,"x"),"x")
>>> runWriter (listens length (tell "abc" >> pure 'z'))
(('z',3),"abc")
>>> runWriter (tell "a" >> listen (tell "b"))
(((),"b"),"ab")
```

see: pass, censor

@method pass
pass :: MonadWriter w m => m (a, w -> w) -> m a

Runs a computation that returns a result and a function, and applies the function to the computation's output.

`pass` is the general form of [[censor]], for when the function depends on
the result of the computation.

```haskell
>>> runWriter (pass (tell "abc" >> pure (1, reverse)))
(1,"cba")
>>> runWriter (tell "x" >> pass (tell "abc" >> pure ((), take 1)))
((),"xa")
```

see: censor, listen

@fn censor
censor :: MonadWriter w m => (w -> w) -> m a -> m a

Runs a computation and applies a function to its output.

Only the output of the given computation is modified. Output written before
or after it is left alone.

```haskell
>>> runWriter (censor (map succ) (tell "abc"))
((),"bcd")
>>> runWriter (tell "a" >> censor (const "") (tell "secret") >> tell "b")
((),"ab")
```

see: pass

## The Writer monad

@type Writer
type Writer w = WriterT w Identity

Represents a pure computation that accumulates an output of type `w`.

`Writer w` is [[WriterT]] over `Identity`. There is no `Writer` data
constructor, so values are built with [[writer]] or the class methods and
run with [[runWriter]] or [[execWriter]].

```haskell
>>> runWriter (mapM (\x -> writer (x * 2, [x])) [1, 2, 3])
([2,4,6],[1,2,3])
```

see: WriterT, runWriter

@fn runWriter
runWriter :: Writer w a -> (a, w)
alias: execWriter

Runs a writer computation and returns its result and output. `execWriter` returns only the output.

```haskell
>>> runWriter (tell "log" >> pure 42)
(42,"log")
>>> execWriter (tell "log" >> pure 42)
"log"
```

see: runWriterT

@fn mapWriter
mapWriter :: ((a, w) -> (b, w')) -> Writer w a -> Writer w' b

Applies a function to the result and output of a writer computation.

The function can change the output type, which [[censor]] cannot.

```haskell
>>> runWriter (mapWriter (\(a, w) -> (a + 1, length w)) (tell "abc" >> pure 1))
(2,3)
```

see: mapWriterT, censor

## The WriterT transformer

@type WriterT
newtype WriterT w m a = WriterT { runWriterT :: m (a, w) }
alias: runWriterT

Adds an accumulated output of type `w` to the monad `m`.

A `WriterT w m a` wraps an action in `m` that returns a result and an
output. The `WriterT` constructor builds one from such an action, and the
field `runWriterT` runs it. The effects of `m` happen in order and their
outputs are combined with `<>`.

`WriterT w m` is a `Monad` when `w` is a `Monoid` and `m` is a `Monad`, and
a [[MonadIO]] when `m` is one. Because the output is returned at the end
together with the result, it is lost if the inner monad aborts, for example
when an `IO` exception escapes a `WriterT w IO` computation.

```haskell
>>> runWriterT (tell "io" >> lift (putStrLn "hi"))
hi
((),"io")
>>> runWriterT (WriterT (Just ('a', "w")))
Just ('a',"w")
```

see: Writer, MonadWriter

@fn execWriterT
execWriterT :: Monad m => WriterT w m a -> m w

Runs a `WriterT` computation and returns only its output.

```haskell
>>> execWriterT (tell [1] >> liftIO (print 2) >> tell [3])
2
[1,3]
```

see: runWriterT, execWriter

@fn mapWriterT
mapWriterT :: (m (a, w) -> n (b, w')) -> WriterT w m a -> WriterT w' n b

Applies a function to the inner action of a writer computation, which can change the inner monad, the result and the output.

```haskell
import Data.Functor.Identity

>>> runWriterT (mapWriterT (fmap (\(a, w) -> (a, reverse w))) (tell "abc")) :: Maybe ((), String)
Just ((),"cba")
>>> runWriterT (mapWriterT (Just . runIdentity) (tell "x"))
Just ((),"x")
```

see: mapWriter
