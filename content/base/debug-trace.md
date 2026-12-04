---
title: Debug.Trace
summary: Printing debug messages from pure code, and writing events to the eventlog.
group: System
order: 6
module: Debug.Trace
imports: import Debug.Trace
links: system-io
---

`Debug.Trace` prints messages to standard error from anywhere, including
pure code. It exists for debugging only. The functions break referential
transparency, because evaluating a value now has a visible side effect, and
the message appears when the value is evaluated, which under lazy evaluation
may be later than you expect, more than once, or never.

```haskell
>>> let x = trace "evaluating x" (2 + 3) :: Int
>>> x * 10
evaluating x
50
>>> x * 10
50
```

The second use of `x` prints nothing, because `x` was already evaluated and
the result is shared. If a value is never needed, its message never appears.
Inside a list or another lazy structure, messages are printed between the
parts of the output as each part is evaluated:

```haskell
>>> map (\n -> trace ("visit " ++ show n) n) [1, 2]
[visit 1
1,visit 2
2]
```

The optimiser can also move, merge or remove trace calls in compiled code, so
the output of a traced program compiled with `-O` can differ from GHCi. Leave
`Debug.Trace` out of committed code. For logging that is part of a program's
behaviour, write to a `Handle` with `hPutStrLn` from [[system-io:]].

Standard error is unbuffered, and the examples on this page show the trace
messages and GHCi's result in the order they appear on the terminal.

The second group of functions writes to the GHC eventlog instead of standard
error. They are for profiling with tools such as ThreadScope and `eventlog2html`,
and they do nothing unless the program is run with `+RTS -l`.

## Tracing values

@fn trace
trace :: String -> a -> a

Prints a message to standard error when the result is evaluated, then returns the second argument.

`trace msg x` prints *msg* the first time the expression is evaluated to weak
head normal form, and then returns *x*. The message string is fully
evaluated before printing, so a trace inside it prints first.

```haskell
>>> trace "hello" (1 + 1)
hello
2
>>> fst (1, trace "never printed" 'x')
1
```

A common pattern is an extra guard that always fails, so you can trace the
arguments of each call without changing the function:

```haskell
fact :: Int -> Int
fact n | trace ("fact " ++ show n) False = undefined
fact 0 = 1
fact n = n * fact (n - 1)

>>> fact 2
fact 2
fact 1
fact 0
2
```

see: traceShow, traceM, traceWith

@fn traceShow
traceShow :: Show a => a -> b -> b

Prints the `show` of the first argument when the result is evaluated, then returns the second argument.

`traceShow x y` is `trace (show x) y`.

```haskell
>>> traceShow (1, "two") 'a'
(1,"two")
'a'
```

see: trace, traceShowId

@fn traceId
traceId :: String -> String

Prints a string and returns it.

```haskell
>>> length (traceId "abc")
abc
3
```

see: traceShowId

@fn traceShowId
traceShowId :: Show a => a -> a

Prints the `show` of a value and returns the value.

This is the quickest way to look at an intermediate result in a pipeline,
because you can insert it anywhere a function is applied.

```haskell
>>> sum (traceShowId (filter even [1 .. 10]))
[2,4,6,8,10]
30
```

see: traceShow, traceShowWith

@fn traceWith
traceWith :: (a -> String) -> a -> a

Prints the result of applying a function to a value, then returns the value.

`traceWith f x` is `trace (f x) x`. It lets you print a summary or a field of
the value instead of the whole thing. `traceWith`, [[traceShowWith]] and
[[traceEventWith]] were added in base 4.18 (GHC 9.6).

```haskell
>>> traceWith (\xs -> "length " ++ show (length xs)) [1, 2, 3]
length 3
[1,2,3]
```

see: traceShowWith, trace

@fn traceShowWith
traceShowWith :: Show b => (a -> b) -> a -> a

Prints the `show` of a function applied to a value, then returns the value.

`traceShowWith f` is `traceWith (show . f)`.

```haskell
>>> traceShowWith length [5, 6, 7]
3
[5,6,7]
```

see: traceWith, traceShowId

@fn traceStack
traceStack :: String -> a -> a

Prints a message, followed by the cost-centre call stack when profiling is enabled, then returns the second argument.

Without profiling there is no cost-centre stack, so `traceStack` behaves like
[[trace]]. Build with `-prof -fprof-auto` to get a useful stack. The
`HasCallStack` mechanism in `GHC.Stack` is the alternative that works without
profiling.

```haskell
>>> traceStack "here" 'q'
here
'q'
```

see: trace

## Tracing in monads

@fn traceM
traceM :: Applicative f => String -> f ()

Prints a message when the action is sequenced in any applicative or monad.

In a `do` block, `traceM` prints when execution reaches that statement, which
makes it easier to reason about than [[trace]]. It still depends on the
monad being strict enough to run the statement. In a lazy monad, such as the
lazy `State` monad, the message can come late or never.

```haskell
>>> traceM "in IO" >> pure 3
in IO
3
>>> do { x <- Just 2; traceM ("x = " ++ show x); pure (x * 2) }
x = 2
Just 4
```

see: traceShowM, traceIO

@fn traceShowM
traceShowM :: (Show a, Applicative f) => a -> f ()

Prints the `show` of a value when the action is sequenced in any applicative or monad.

```haskell
>>> traceShowM [1, 2] >> pure 'z'
[1,2]
'z'
```

see: traceM

@fn traceIO
traceIO :: String -> IO ()

Prints a message to standard error in the `IO` monad.

The output goes to the same place as [[trace]] output, and the message is
printed when the action runs. In `IO` code it behaves like
`hPutStrLn stderr`, except that it uses the runtime's debug message channel.

```haskell
>>> traceIO "starting" >> pure ()
starting
```

see: traceM

@fn putTraceMsg
putTraceMsg :: String -> IO ()
deprecated: Use traceIO.

Prints a message to standard error in the `IO` monad, the same as `traceIO`.

```haskell
>>> :set -Wno-deprecations
>>> putTraceMsg "old"
old
```

see: traceIO

## Eventlog

@fn traceEvent
traceEvent :: String -> a -> a
alias: traceEventIO

Writes a message to the eventlog when the result is evaluated, then returns the second argument. `traceEventIO` does it in `IO`.

Events appear in profiling tools as user events with a timestamp. Without
`+RTS -l` nothing is written, so in GHCi the functions only return their
argument.

```haskell
>>> traceEvent "phase 1" 'e'
'e'
>>> traceEventIO "phase 2"
```

see: traceEventWith, traceMarker

@fn traceEventWith
traceEventWith :: (a -> String) -> a -> a

Writes the result of a function applied to a value to the eventlog, then returns the value.

```haskell
>>> traceEventWith show (42 :: Int)
42
```

see: traceEvent, traceWith

@fn traceMarker
traceMarker :: String -> a -> a
alias: traceMarkerIO

Writes a marker to the eventlog when the result is evaluated, then returns the second argument. `traceMarkerIO` does it in `IO`.

Markers are shown in ThreadScope as vertical lines across the timeline, which
makes them useful for labelling phases of a program. Like events, they are
written only when the program runs with `+RTS -l`.

```haskell
>>> traceMarker "start" 'm'
'm'
>>> traceMarkerIO "end"
```

see: traceEvent

@fn flushEventLog
flushEventLog :: IO ()

Writes buffered eventlog data out to the eventlog sink immediately.

The runtime buffers events and writes them periodically. Call this before a
crash-prone section, or when another process is reading the eventlog live.
Without an eventlog it does nothing.

```haskell
>>> flushEventLog
```

see: traceEventIO
