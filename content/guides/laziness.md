---
title: Laziness and Strictness
summary: How Haskell evaluates expressions, how to force evaluation, and how to avoid space leaks.
group: Concepts
order: 2
links: prelude-core, control-deepseq, data-foldable
---

Haskell evaluates an expression only when its value is needed, and it
evaluates it at most once. A function argument is passed as an unevaluated
expression, and a `let` binding creates the expression without running it.
Most other languages evaluate arguments before the call, so this is the
evaluation rule that surprises newcomers most.

```haskell
>>> let x = undefined :: Int
>>> fst (1, x)
1
>>> length [undefined, undefined]
2
>>> take 3 [1 ..]
[1,2,3]
```

None of these touch `x` or the list elements, so the `undefined` values are
never evaluated and the infinite list `[1 ..]` is only built as far as `take`
looks. Laziness lets you define control structures as ordinary functions and
work with infinite data. It also makes memory use harder to predict, and most
of this page is about that cost.

## Thunks and sharing

An unevaluated expression is stored as a *thunk*, a heap object that holds the
code and the free variables it needs. When some code needs the value, the
runtime evaluates the thunk and overwrites it with the result, so every other
reference to it sees the value without recomputing it.

GHCi's `:sprint` command prints a value without forcing it and shows thunks
as `_`. It makes evaluation visible:

```haskell
>>> let xs = map (* 2) [1, 2, 3] :: [Int]
>>> :sprint xs
xs = _
>>> length xs
3
>>> :sprint xs
xs = [_,_,_]
>>> sum xs
12
>>> :sprint xs
xs = [2,4,6]
```

`length` needs the structure of the list, its cons cells, but not the
elements, so after it runs the elements are still thunks. `sum` needs the
elements, and afterwards the list is fully evaluated. The list was built
once and shared by both calls.

## Weak head normal form

Evaluation goes only as far as the caller requires. Pattern matching on a
value forces it to *weak head normal form* (WHNF), which means its outermost
constructor is known. The fields inside the constructor may still be thunks.
A lambda is also in WHNF.

| expression | in WHNF? |
|---|---|
| `Just (1 + 2)` | yes, the constructor is `Just` |
| `(undefined, undefined)` | yes, the constructor is the pair |
| `1 + 2` | no, it is an application of `+` |
| `\x -> undefined` | yes, it is a lambda |
| `map f xs` | no, until `map` produces its first cons cell or `[]` |
| `3` | yes, and since `Int` has no fields it is fully evaluated |

A value is in *normal form* when nothing inside it is a thunk. WHNF and
normal form coincide for types such as `Int`, `Double` and `Bool`, and differ
for lists, tuples, records and maps.

## Forcing evaluation

### `seq` and `$!`

`seq a b` evaluates *a* to WHNF and then returns *b*. It is the primitive for
forcing evaluation, and it is the only way to force a value of an arbitrary
type without pattern matching on it.

```haskell
>>> seq (Just undefined) "ok"
"ok"
>>> seq (undefined, undefined) "ok"
"ok"
>>> putStrLn (seq undefined "ok")
*** Exception: Prelude.undefined
```

`seq` reaches only the outermost constructor, so the first two lines succeed.
The operator `f $! x` forces *x* to WHNF before applying *f* to it, which is
the usual way to pass a strict argument:

```haskell
>>> const 1 undefined
1
>>> const 1 $! undefined
*** Exception: Prelude.undefined
```

`seq` promises only that both arguments are evaluated before the result is
returned, and the compiler may evaluate them in either order. If you need a
definite order, for example to evaluate a value before entering a `catch`,
use `evaluate` from [[control-exception:]] inside `IO`.

### Deep evaluation

`Control.DeepSeq` from the `deepseq` package, which ships with GHC, forces a
value to normal form. Its `NFData` class has instances for the standard types
and can be derived through `Generic` for your own.

| name | type | effect |
|---|---|---|
| `deepseq` | `NFData a => a -> b -> b` | evaluates the first argument completely, then returns the second |
| `force` | `NFData a => a -> a` | returns its argument, evaluated completely when the result is forced |
| `$!!` | `NFData a => (a -> b) -> a -> b` | the deep version of `$!` |
| `rnf` | `NFData a => a -> ()` | evaluates to normal form and returns `()` |

```haskell
import Control.DeepSeq

>>> seq [1, undefined :: Int] "ok"
"ok"
>>> putStrLn (deepseq [1, undefined :: Int] "ok")
*** Exception: Prelude.undefined
>>> length (force [1, 2, 3 :: Int])
3
```

Deep forcing walks the whole structure each time it runs, so calling it
repeatedly on a large value inside a loop costs time proportional to the size
of the value. The usual places for it are the boundary where a lazily built
result is handed to another thread or stored in a long-lived `IORef`. See
[[control-deepseq:]] for the full module.

### Bang patterns

A `!` in front of a pattern forces the matched value to WHNF when the
equation is entered. `BangPatterns` is part of `GHC2021`, so no pragma is
needed. Bang patterns are the usual way to write a loop with a strict
accumulator:

```haskell
mean :: [Double] -> Double
mean = go 0 0
  where
    go :: Double -> Int -> [Double] -> Double
    go !total !count [] = total / fromIntegral count
    go !total !count (x : xs) = go (total + x) (count + 1) xs

>>> mean [1, 2, 3, 4]
2.5
>>> mean [1 .. 1000000]
500000.5
```

Without the bangs, `total` and `count` would each grow into a chain of a
million `+` thunks, which is only collapsed when the final division needs it.
A bang on a `let` binding forces it before the body is evaluated:

```haskell
>>> let !y = undefined :: Int in putStrLn "body"
*** Exception: Prelude.undefined
>>> let y = undefined :: Int in putStrLn "body"
body
```

## foldl and foldl'

`foldl` is the textbook example of a space leak. It does not evaluate the
accumulator as it goes, so on a long list it builds a chain of thunks such as
`((0 + 1) + 2) + 3 ...` that is only evaluated at the end. `foldl'` from
`Data.List` (and since `base-4.20` from the Prelude, which GHC 9.6 does not
include) forces the accumulator to WHNF at each step and runs in constant
space for a strict operation like `+`.

```haskell
import Data.List (foldl')

>>> foldl' (+) 0 [1 .. 1000000]
500000500000
>>> foldl (\_ x -> x) 0 [undefined, 1]
1
>>> foldl' (\_ x -> x) 0 [undefined, 1]
*** Exception: Prelude.undefined
```

The last two lines show the difference in strictness. `foldl` never looks at
the intermediate accumulator, while `foldl'` evaluates each one. With
optimisation turned on, GHC can often make `foldl` strict by itself, but it
cannot do so in GHCi or when the operation is not known to be strict, so the
choice between the two is still worth making explicitly.

`foldl'` evaluates the accumulator only to WHNF. If the accumulator is a
tuple or a lazy record, the components still pile up thunks:

```haskell
import Data.List (foldl')

sumAndCount :: [Int] -> (Int, Int)
sumAndCount = foldl' step (0, 0)
  where
    step (!s, !n) x = (s + x, n + 1)

>>> sumAndCount [1 .. 100]
(5050,100)
```

The bang patterns in `step` force the components of the previous pair, which
keeps each one evaluated. A data type with strict fields achieves the same,
as the next section shows.

For right folds the rule is reversed. `foldr` with a function that is lazy
in its second argument, such as `(:)` or `&&`, can stop early and works on
infinite lists, and `foldr` with a strict operation such as `+` uses stack
proportional to the length of the list. [[data-foldable:]] lists the fold
variants.

```haskell
>>> foldr (\x acc -> x > 10 || acc) False [1 ..]
True
>>> take 3 (foldr (\x acc -> x * 2 : acc) [] [1 ..])
[2,4,6]
```

## Strict fields

A `!` before a field type in a `data` declaration makes the constructor
evaluate that field to WHNF whenever a value is built. A strict field can
never hold a thunk, so the record cannot accumulate unevaluated work.

```haskell
data LazyP = LazyP Int Int
data StrictP = StrictP !Int !Int

firstLazy :: LazyP -> Int
firstLazy (LazyP x _) = x

firstStrict :: StrictP -> Int
firstStrict (StrictP x _) = x

>>> firstLazy (LazyP 1 undefined)
1
>>> firstStrict (StrictP 1 undefined)
*** Exception: Prelude.undefined
```

Strict fields of small types such as `Int` and `Double` also let GHC store
them unboxed in the constructor with `-O` (the `{-# UNPACK #-}` pragma asks
for this explicitly). A common style is to make record fields strict by
default and leave a field lazy only when it needs to be. The `StrictData`
extension does this for a whole module; see [[ext-syntax:]].

Container libraries offer the same choice. `Data.Map.Strict` evaluates values
to WHNF as they are inserted, while `Data.Map.Lazy` stores them as thunks.
Both have the same `Map` type, so the choice is made by which module you
import the functions from. Use the strict modules unless you need lazy
values. See [[data-map:]].

## Space leaks

A *space leak* is memory held by thunks, or by data that a thunk refers to,
long after you expected it to be freed. The program gives the right answer
but uses far more memory than it should, and sometimes runs out. The common
causes are:

- An accumulator that is never forced, as in `foldl (+)` or a lazy counter
  in a record that is updated in a loop. Each update wraps the old thunk in a
  new one.
- A thunk that keeps a large structure alive. If `n = length xs` is never
  evaluated but kept around, the whole list `xs` stays reachable through it.
- A list that is traversed twice. `sum xs / fromIntegral (length xs)` must
  keep all of `xs` in memory between the two passes, while a single pass with
  a strict accumulator (the `mean` function above) runs in constant space.
- Lazy values in long-lived mutable state. `modifyIORef` stores the
  application of the function as a thunk, so use `modifyIORef'` (see
  [[data-ioref:]]) and the strict `State` monad operations.

```haskell
import Data.IORef

>>> r <- newIORef (0 :: Int)
>>> mapM_ (\x -> modifyIORef' r (+ x)) [1 .. 100000]
>>> readIORef r
5000050000
```

To find a leak in a compiled program, run it with `+RTS -s` to see total
allocation and maximum residency. `+RTS -hT` produces a heap profile by
closure type without a profiling build, and a profiling build adds `-hc` and
other cost-centre profiles. A residency that grows with the input size where you
expected it to stay flat points to a leak.

## Infinite data structures

A lazy list is produced only as far as it is consumed, so a definition can
describe an infinite sequence and leave it to the consumer to decide how
much to take.

```haskell
>>> take 5 (iterate (* 2) 1)
[1,2,4,8,16]
>>> take 7 (cycle [1, 2, 3])
[1,2,3,1,2,3,1]
>>> zip [0 ..] "abc"
[(0,'a'),(1,'b'),(2,'c')]
>>> takeWhile (< 40) (map (^ 2) [1 ..])
[1,4,9,16,25,36]
```

A definition may refer to itself, because the parts it refers to are
evaluated only when needed. The Fibonacci numbers can be defined as a list
that is built from its own tail:

```haskell
fibs :: [Integer]
fibs = 0 : 1 : zipWith (+) fibs (tail fibs)

>>> take 10 fibs
[0,1,1,2,3,5,8,13,21,34]
>>> fibs !! 100
354224848179261915075
```

Because `fibs` is a top-level value, its evaluated prefix is shared by all
later uses and stays in memory for the rest of the program. That is useful
as a memo table and is a leak if you only needed a few elements once.

Functions that consume the whole list, such as `length`, `sum`, `reverse`
and `last`, never return on an infinite list. GHCi can be interrupted with
Ctrl-C if you call one by mistake.

## Lazy IO

`readFile`, `getContents`, `hGetContents` and `lines <$> getContents` in the
Prelude and `System.IO` read their input lazily. They return a `String` at
once and read from the file only as the string is consumed. This keeps memory
low for streaming text, but the timing of the reads, and of the close, is
decided by evaluation rather than by the order of the `IO` actions.

The handle stays open until the whole string has been read. Writing to a
file that is still being read lazily fails, because GHC locks files that are
open for reading against writers:

```haskell
>>> writeFile "/tmp/hsdocs-laziness-a" "hello\n"
>>> s <- readFile "/tmp/hsdocs-laziness-a"
>>> writeFile "/tmp/hsdocs-laziness-a" (map succ s)
*** Exception: /tmp/hsdocs-laziness-a: withFile: resource busy (file is locked)
>>> length s
6
```

Evaluating `length s` reads the file to the end, and lazy IO closes the
handle when it reaches the end, so the file is unlocked after that line.
If a handle is closed before the string has been consumed, the next attempt
to read the rest of it throws:

```haskell
import System.IO

>>> h <- openFile "/tmp/hsdocs-laziness-a" ReadMode
>>> c <- hGetContents h
>>> hClose h
>>> putStr c
*** Exception: /tmp/hsdocs-laziness-a: hGetContents: illegal operation (delayed read on closed handle)
```

The same problem appears when `withFile` returns a lazily read string, since
`withFile` closes the handle before anything reads it. The fixes are to
consume the contents inside the scope that owns the handle, to force them
(for example with `length s` before closing, or `hGetContents'` from
`System.IO` since `base-4.15`), or to read strictly with `Data.Text.IO` or
`Data.ByteString`. See [[system-io:]] and [[strings:]].

```haskell
import System.IO
import Data.Char (toUpper)

>>> s <- withFile "/tmp/hsdocs-laziness-a" ReadMode hGetContents'
>>> writeFile "/tmp/hsdocs-laziness-a" (map toUpper s)
>>> readFile "/tmp/hsdocs-laziness-a" >>= putStr
HELLO
>>> import System.Directory (removeFile)
>>> removeFile "/tmp/hsdocs-laziness-a"
```

Programs that stream large inputs usually use a streaming library such as
`conduit` or `streaming`, which make the reads explicit. Those packages are
not part of the GHC distribution.
