---
title: Control.Exception
summary: Throwing and catching exceptions, resource cleanup, asynchronous exceptions and masking.
group: Control
order: 4
module: Control.Exception
imports: import Control.Exception
links: system-io-error, control-concurrent
---

`Control.Exception` is the exception system of GHC. Any type can be thrown
as an exception once it has an instance of the [[Exception]] class, and
handlers select the exceptions they catch by type. The module also provides
[[bracket]] and [[finally]] for releasing resources, and the masking
functions that control when asynchronous exceptions can arrive.

```haskell
>>> try (evaluate (1 `div` 0 :: Int)) :: IO (Either ArithException Int)
Left divide by zero
>>> handle (\e -> pure ("caught: " ++ show (e :: ArithException))) (throwIO Overflow)
"caught: arithmetic overflow"
```

The module is usually imported unqualified, often with an import list,
because names such as `handle` and `catch` are short and common. The
[[errors]] guide compares exceptions with `Maybe`, `Either` and
`ExceptT`, and explains when to use each.

## Catching by type

A handler catches exceptions of the type its argument has, and every other
exception passes through it. The type is often fixed with an annotation on
the handler's argument, as in the examples above. [[SomeException]] is the
type that every exception converts to, so a handler for it catches
everything. That includes [[AsyncException]]s such as `ThreadKilled` and the
`ExitCode` exception thrown by `exitWith`, which is rarely what you want.

You can define your own exception type with a `Show` instance and an empty
`Exception` instance:

```haskell
data ConfigError = MissingKey String | BadValue String String
  deriving Show

instance Exception ConfigError

>>> throwIO (MissingKey "port") `catch` \e -> pure (show (e :: ConfigError))
"MissingKey \"port\""
>>> try (throwIO (BadValue "port" "x")) :: IO (Either ConfigError ())
Left (BadValue "port" "x")
```

## Exceptions and laziness

[[throw]] can raise an exception from pure code, and so can `error`,
`undefined`, `head []` and `div` by zero. Such an exception is raised when
the value is evaluated, which may be after a [[catch]] or [[try]] around the
code that produced it has already returned. Use [[evaluate]] to force the
value inside the handler's scope, and remember that it only evaluates to
weak head normal form:

```haskell
>>> r <- try (pure (1 `div` 0)) :: IO (Either ArithException Int)
>>> either (const 0) id r
*** Exception: divide by zero
>>> r' <- try (evaluate (1 `div` 0)) :: IO (Either ArithException Int)
>>> either (const 0) id r'
0
```

In `IO` code, use [[throwIO]] instead of `throw`, because `throwIO` raises
the exception at a well-defined point in the sequence of actions.

## Asynchronous exceptions

Most exceptions are synchronous, which means they are raised by the code
that is running. An asynchronous exception is thrown into a thread from
outside by [[throwTo]] or `killThread`, by [[system-timeout:timeout]], or by
the runtime when the user presses Ctrl-C. It can arrive at almost any point,
so code that acquires a resource has to be written with [[bracket]] or
[[mask]] to make sure it is released. A handler that catches
[[SomeException]] should usually rethrow asynchronous exceptions instead of
treating them as errors.

## The Exception class

@class Exception
class (Typeable e, Show e) => Exception e

Types whose values can be thrown and caught as exceptions.

The methods are [[toException]], [[fromException]] and [[displayException]],
and all three have default definitions, so an empty instance is enough for a
type with `Show` and `Typeable` instances. Every type gets `Typeable`
automatically.

The default methods treat the type as a direct child of [[SomeException]].
You can override [[toException]] and [[fromException]] to build a hierarchy,
in which a handler for a parent type also catches its children. The base
library does this for [[SomeAsyncException]].

Instances in `base` include [[ArithException]], [[ErrorCall]],
[[IOException]], [[ArrayException]], [[AssertionFailed]],
[[AsyncException]], `ExitCode` from [[system-exit:]] and [[SomeException]]
itself.

```haskell
newtype Timeout = Timeout Int deriving Show
instance Exception Timeout

>>> throwIO (Timeout 30) `catch` \(Timeout s) -> pure s
30
>>> displayException (Timeout 30)
"Timeout 30"
```

see: SomeException, throwIO, catch

@method toException
toException :: Exception e => e -> SomeException

Wraps an exception in [[SomeException]].

[[throw]] and [[throwIO]] call it on the value they are given. You rarely
call it yourself, except to build a hierarchy of exception types.

```haskell
>>> toException DivideByZero
divide by zero
>>> :t toException (userError "x")
toException (userError "x") :: SomeException
```

see: fromException

@method fromException
fromException :: Exception e => SomeException -> Maybe e

Returns the exception inside a `SomeException` if it has the requested type, or `Nothing` otherwise.

Handlers use it to decide whether they apply to an exception. You can call
it in a handler for `SomeException` to test for particular types.

```haskell
>>> fromException (toException DivideByZero) :: Maybe ArithException
Just divide by zero
>>> fromException (toException DivideByZero) :: Maybe IOException
Nothing
```

see: toException, catchJust

@method displayException
displayException :: Exception e => e -> String

Returns a description of an exception intended for users.

The default is `show`. Override it when `show` should stay a
Haskell-syntax representation for debugging but users need a readable
message. The runtime uses `displayException` when it reports an uncaught
exception in a compiled program.

```haskell
newtype NotFound = NotFound FilePath deriving Show
instance Exception NotFound where
  displayException (NotFound p) = "file not found: " ++ p

>>> show (NotFound "a.txt")
"NotFound \"a.txt\""
>>> displayException (NotFound "a.txt")
"file not found: a.txt"
```

see: Exception

@type SomeException
data SomeException = forall e. Exception e => SomeException e
alias: SomeException

Represents an exception of any type, and is the root of the exception hierarchy.

A handler for `SomeException` catches every exception, including
asynchronous ones such as `ThreadKilled` and `UserInterrupt` and the exit
request thrown by `exitWith`. Catch everything only at the top of a thread or
a request handler, where the alternative is crashing, and rethrow
asynchronous exceptions there. Pattern matching on the `SomeException`
constructor gives access to the wrapped exception with only its `Exception`
methods available.

```haskell
>>> catch (evaluate (head ([] :: [Int]))) (\e -> pure (length (show (e :: SomeException)) > 0) >> pure 0)
0
>>> catch (throwIO Overflow) (\(SomeException e) -> pure (displayException e))
"arithmetic overflow"
>>> catch (throwIO ThreadKilled) (\e -> pure (show (e :: SomeException)))
"thread killed"
```

see: Exception, fromException

## Throwing

@fn throwIO
throwIO :: Exception e => e -> IO a

Throws an exception when the action runs.

This is the function to use in `IO` code. The exception is raised exactly
when the action is executed, so it is ordered with respect to the other
actions around it. [[system-io-error:ioError]] is the same function
restricted to `IOError`.

```haskell
>>> throwIO (userError "bad") >> putStrLn "not reached"
*** Exception: user error (bad)
>>> let action = throwIO DivideByZero :: IO ()
>>> action `seq` "building the action throws nothing"
"building the action throws nothing"
```

see: throw, system-io-error:ioError

@fn throw
throw :: Exception e => e -> a

Throws an exception from pure code when the result is evaluated.

The result has any type, so `throw` can stand in for a value. Whether and
when the exception is raised depends on evaluation order, so the program
may raise a different exception than expected when two parts both throw.
Prefer [[throwIO]] in `IO` and `Maybe` or `Either` for expected failures in
pure code.

```haskell
>>> throw DivideByZero :: Int
*** Exception: divide by zero
>>> fst (1, throw Overflow)
1
>>> length [throw Overflow, throw Underflow]
2
```

see: throwIO, evaluate

## Catching

@fn catch
catch :: Exception e => IO a -> (e -> IO a) -> IO a

Runs an action and calls the handler if it throws an exception of the handler's type.

The handler's argument type decides what is caught, and exceptions of other
types propagate. The handler runs with asynchronous exceptions masked, so
a long-running handler should not loop. Exceptions in pure values returned
by the action are not caught unless the action forces them, as described in
the intro.

`catch` is often written infix. To catch several types, use [[catches]], or
nest `catch` calls.

```haskell
>>> catch (evaluate (1 `div` 0)) (\e -> do putStrLn ("error: " ++ show (e :: ArithException)); pure 0)
error: divide by zero
0
>>> catch (throwIO Overflow) (\e -> pure (show (e :: IOException)))
*** Exception: arithmetic overflow
>>> catch (evaluate (error "boom")) (\(ErrorCall msg) -> pure msg)
"boom"
```

see: handle, try, catches

@fn handle
handle :: Exception e => (e -> IO a) -> IO a -> IO a

Runs an action and calls the handler if it throws an exception of the handler's type, with the arguments in the order of `flip catch`.

The handler comes first, which reads better when the action is a long `do`
block.

```haskell
>>> :{
>>> handle (\e -> pure (Left (show (e :: ArithException)))) $ do
>>>   let x = 10 :: Int
>>>   Right <$> evaluate (x `div` 0)
>>> :}
Left "divide by zero"
```

see: catch

@fn try
try :: Exception e => IO a -> IO (Either e a)

Runs an action and returns `Left` the exception if it throws one of the requested type, or `Right` its result.

The exception type usually needs an annotation, either on the whole
expression or through a later pattern match. Like [[catch]], `try` sees only
exceptions raised while the action runs, so use [[evaluate]] for pure values.

```haskell
>>> try (evaluate (1 `div` 0 :: Int)) :: IO (Either ArithException Int)
Left divide by zero
>>> try (pure 'x') :: IO (Either SomeException Char)
Right 'x'
>>> try (ioError (userError "io")) :: IO (Either ArithException ())
*** Exception: user error (io)
```

see: tryJust, catch, system-io-error:tryIOError

@fn catchJust
catchJust :: Exception e => (e -> Maybe b) -> IO a -> (b -> IO a) -> IO a

Catches only the exceptions of a type that a predicate selects, and passes the predicate's result to the handler.

Exceptions for which the predicate returns `Nothing` are rethrown unchanged.
It is the usual way to catch one kind of `IOError`.

```haskell
import System.IO.Error (isDoesNotExistError)

>>> catchJust (\e -> if isDoesNotExistError e then Just () else Nothing) (readFile "/tmp/hsdocs-control-exception-missing") (\_ -> pure "")
""
>>> catchJust (\e -> if e == DivideByZero then Just () else Nothing) (throwIO Overflow) (\_ -> pure 0)
*** Exception: arithmetic overflow
```

see: handleJust, tryJust

@fn handleJust
handleJust :: Exception e => (e -> Maybe b) -> (b -> IO a) -> IO a -> IO a

Catches only the exceptions a predicate selects, with the handler before the action.

`handleJust p h a` is `catchJust p a h`.

```haskell
>>> handleJust (\e -> if e == Overflow then Just "overflow" else Nothing) pure (throwIO Overflow)
"overflow"
```

see: catchJust

@fn tryJust
tryJust :: Exception e => (e -> Maybe b) -> IO a -> IO (Either b a)

Runs an action and returns `Left` the predicate's result for the exceptions it selects, or `Right` the action's result.

```haskell
>>> tryJust (\e -> if e == DivideByZero then Just "division" else Nothing) (evaluate (1 `div` (0 :: Int)))
Left "division"
>>> tryJust (\e -> if e == DivideByZero then Just "division" else Nothing) (pure 'x')
Right 'x'
```

see: try, catchJust

@fn catches
catches :: IO a -> [Handler a] -> IO a

Runs an action with a list of handlers for different exception types, and uses the first handler whose type matches.

Unlike nested [[catch]] calls, all handlers are at the same level, so an
exception thrown by one handler is not caught by the others.

```haskell
>>> :{
>>> describe :: IO String -> IO String
>>> describe act = act `catches`
>>>   [ Handler (\e -> pure ("arith: " ++ show (e :: ArithException)))
>>>   , Handler (\e -> pure ("io: " ++ show (e :: IOException))) ]
>>> :}
>>> describe (throwIO Overflow)
"arith: arithmetic overflow"
>>> describe (ioError (userError "x"))
"io: user error (x)"
>>> describe (pure "ok")
"ok"
```

see: Handler, catch

@type Handler
data Handler a = forall e. Exception e => Handler (e -> IO a)

Wraps a handler for one exception type, for use in a list given to `catches`.

`Handler` is a `Functor`, which maps over the handler's result.

```haskell
>>> catches (throwIO DivideByZero) [fmap length (Handler (\e -> pure (show (e :: ArithException))))]
14
```

see: catches

@fn evaluate
evaluate :: a -> IO a

Evaluates a value to weak head normal form when the action runs, and returns it.

Use it to raise any exception hidden in a pure value inside a [[catch]] or
[[try]], or to make sure work happens at a particular point in the program.
Only the outermost constructor is evaluated, so the elements of a list or
the fields of a record may still hold exceptions. For full evaluation use
`evaluate (force x)` with [[control-deepseq:]].

`evaluate x` differs from `pure $! x` because it evaluates when the action
runs, while `pure $! x` evaluates when the action itself is evaluated.

```haskell
>>> evaluate (2 + 3)
5
>>> evaluate (undefined :: Int) >> putStrLn "not reached"
*** Exception: Prelude.undefined
>>> evaluate [undefined, undefined] >>= print . length
2
```

see: try, throw

@fn mapException
mapException :: (Exception e1, Exception e2) => (e1 -> e2) -> a -> a

Converts an exception of one type raised while evaluating a pure value into another type.

`mapException f v` behaves like *v*, except that an `e1` raised during its
evaluation is replaced by `f e1`. Other exceptions are unchanged.

```haskell
>>> mapException (\(ErrorCall m) -> userError m) (error "inner" :: Int)
*** Exception: user error (inner)
>>> try (evaluate (mapException (\(ErrorCall m) -> AssertionFailed m) (error "bad" :: Int))) :: IO (Either AssertionFailed Int)
Left bad
```

see: throw

## Cleanup

@fn bracket
bracket :: IO a -> (a -> IO b) -> (a -> IO c) -> IO c

Acquires a resource, uses it, and releases it, running the release step even if the use throws.

`bracket acquire release use` runs *acquire* with asynchronous exceptions
masked, so the resource cannot be lost between acquiring it and installing
the handler. Then it runs *use*, and finally *release*, also masked. If
*use* throws, the exception is rethrown after *release* finishes. The
result is the result of *use*.

*release* runs masked but can still be interrupted if it blocks, for example
in `takeMVar`. If *release* throws, its exception replaces the original one.

[[system-io:withFile]] is `bracket (openFile path mode) hClose`, and most
`with...` functions follow the same pattern.

```haskell
>>> bracket (putStrLn "acquire" >> pure 5) (\_ -> putStrLn "release") (\x -> pure (x * 2))
acquire
release
10
>>> bracket (putStrLn "acquire") (\_ -> putStrLn "release") (\_ -> throwIO (userError "failed"))
acquire
release
*** Exception: user error (failed)
```

see: bracket_, bracketOnError, finally

@fn bracket_
bracket_ :: IO a -> IO b -> IO c -> IO c

Runs a setup action, a body and a cleanup action, running the cleanup even if the body throws.

This is [[bracket]] for the case where the body does not need the result of
the setup.

```haskell
>>> bracket_ (putStrLn "lock") (putStrLn "unlock") (putStrLn "critical section")
lock
critical section
unlock
```

see: bracket

@fn bracketOnError
bracketOnError :: IO a -> (a -> IO b) -> (a -> IO c) -> IO c

Acquires a resource and uses it, and releases it only if the use throws.

Use it when the resource is handed on to the caller on success, such as a
handle returned from a function that opens and initialises a file.

```haskell
>>> bracketOnError (putStrLn "acquire" >> pure 1) (\_ -> putStrLn "release") (\x -> pure (x + 1))
acquire
2
>>> bracketOnError (putStrLn "acquire") (\_ -> putStrLn "release") (\_ -> throwIO DivideByZero)
acquire
release
*** Exception: divide by zero
```

see: bracket, onException

@fn finally
finally :: IO a -> IO b -> IO a

Runs an action and then a finalizer, running the finalizer whether or not the action throws.

The finalizer runs with asynchronous exceptions masked. `a `finally` b` is
`bracket_ (pure ()) b a`.

```haskell
>>> (putStrLn "work" >> throwIO Overflow) `finally` putStrLn "cleanup"
work
cleanup
*** Exception: arithmetic overflow
>>> pure 'x' `finally` putStrLn "cleanup"
cleanup
'x'
```

see: onException, bracket

@fn onException
onException :: IO a -> IO b -> IO a

Runs an action, and runs a second action only if the first throws, then rethrows.

```haskell
>>> putStrLn "ok" `onException` putStrLn "rollback"
ok
>>> throwIO Overflow `onException` putStrLn "rollback"
rollback
*** Exception: arithmetic overflow
```

see: finally, bracketOnError

## Masking asynchronous exceptions

@fn mask
mask :: ((forall a. IO a -> IO a) -> IO b) -> IO b
alias: mask_

Runs an action with asynchronous exceptions deferred, and passes it a function that restores the previous state for a sub-action.

While masked, a thread receives asynchronous exceptions only at
interruptible operations, which are those that may block, such as
`takeMVar`, `putMVar` on a full `MVar`, and most I/O. The *restore*
function lets the part of the work that may run for a long time be
interrupted, while the code around it, which updates state, cannot be. This
is how [[bracket]] is implemented. `mask_` masks an action without a
*restore* function.

Restoring returns to the state in effect when `mask` was called, so `mask`
inside an already masked region does not unmask anything.

```haskell
>>> getMaskingState
Unmasked
>>> mask_ getMaskingState
MaskedInterruptible
>>> mask $ \restore -> restore getMaskingState
Unmasked
```

The following example shows the usual pattern for code that must not lose
an update:

```haskell no-test
modifyCounter :: MVar Int -> (Int -> IO Int) -> IO ()
modifyCounter var f = mask $ \restore -> do
  n <- takeMVar var
  n' <- restore (f n) `onException` putMVar var n
  putMVar var n'
```

see: uninterruptibleMask, getMaskingState, bracket

@fn uninterruptibleMask
uninterruptibleMask :: ((forall a. IO a -> IO a) -> IO b) -> IO b
alias: uninterruptibleMask_

Runs an action with asynchronous exceptions deferred even during blocking operations.

Unlike [[mask]], an uninterruptible mask is not lifted at interruptible
operations, so the thread cannot be interrupted at all. If the action blocks
forever, the thread cannot be killed, and [[system-timeout:timeout]] and
Ctrl-C have no effect on it. Use it only for short cleanup code that must
complete.

```haskell
>>> uninterruptibleMask_ getMaskingState
MaskedUninterruptible
>>> uninterruptibleMask $ \restore -> restore getMaskingState
Unmasked
```

see: mask

@fn getMaskingState
getMaskingState :: IO MaskingState

Returns the masking state of the current thread.

```haskell
>>> getMaskingState
Unmasked
>>> mask_ (mask_ getMaskingState)
MaskedInterruptible
```

see: MaskingState, mask

@type MaskingState
data MaskingState = Unmasked | MaskedInterruptible | MaskedUninterruptible
alias: Unmasked, MaskedInterruptible, MaskedUninterruptible

Describes whether asynchronous exceptions can be delivered to a thread.

- `Unmasked` delivers them at any point.
- `MaskedInterruptible`, set by [[mask]], delivers them only at blocking
  operations.
- `MaskedUninterruptible`, set by [[uninterruptibleMask]], never delivers
  them.

```haskell
>>> [Unmasked, MaskedInterruptible, MaskedUninterruptible]
[Unmasked,MaskedInterruptible,MaskedUninterruptible]
>>> (== MaskedUninterruptible) <$> uninterruptibleMask_ getMaskingState
True
```

see: getMaskingState

@fn interruptible
interruptible :: IO a -> IO a

Runs an action with interruptible masking lifted, so asynchronous exceptions can arrive during it.

In a `MaskedInterruptible` state the action runs unmasked. In the
`MaskedUninterruptible` state `interruptible` has no effect. Use it for a
long computation inside a masked region that should still respond to
cancellation.

```haskell
>>> mask_ (interruptible getMaskingState)
Unmasked
>>> uninterruptibleMask_ (interruptible getMaskingState)
MaskedUninterruptible
```

see: allowInterrupt, mask

@fn allowInterrupt
allowInterrupt :: IO ()

Lets a pending asynchronous exception be delivered at this point in a masked region.

It is `interruptible (pure ())`. Call it regularly in a long loop that runs
under [[mask]] so the thread can still be cancelled between iterations. It
does not change the masking state.

```haskell
>>> mask_ (allowInterrupt >> getMaskingState)
MaskedInterruptible
```

see: interruptible

@type SomeAsyncException
data SomeAsyncException = forall e. Exception e => SomeAsyncException e
alias: SomeAsyncException

Represents any asynchronous exception, and is the parent type of all of them in the hierarchy.

A handler for `SomeAsyncException` catches [[AsyncException]] values and any
exception type defined with [[asyncExceptionToException]]. Code that catches
`SomeException` can use it to rethrow asynchronous exceptions:

```haskell
safely :: IO a -> IO (Either SomeException a)
safely act = (Right <$> act) `catch` \e ->
  case fromException e of
    Just (SomeAsyncException _) -> throwIO e
    Nothing -> pure (Left e)

>>> safely (throwIO Overflow)
Left arithmetic overflow
>>> safely (throwIO ThreadKilled)
*** Exception: thread killed
```

see: AsyncException, asyncExceptionToException

@fn asyncExceptionToException
asyncExceptionToException :: Exception e => e -> SomeException
alias: asyncExceptionFromException

Wraps an exception as a child of `SomeAsyncException`. `asyncExceptionFromException` unwraps it.

Use the pair as the [[toException]] and [[fromException]] methods of your
own exception type to make it asynchronous, so handlers for
[[SomeAsyncException]] catch it.

```haskell
data Cancelled = Cancelled deriving Show
instance Exception Cancelled where
  toException = asyncExceptionToException
  fromException = asyncExceptionFromException

>>> catch (throwIO Cancelled) (\(SomeAsyncException e) -> pure (displayException e))
"Cancelled"
>>> asyncExceptionFromException (toException ThreadKilled) :: Maybe AsyncException
Just thread killed
```

see: SomeAsyncException

@type AsyncException
data AsyncException = StackOverflow | HeapOverflow | ThreadKilled | UserInterrupt
alias: StackOverflow, HeapOverflow, ThreadKilled, UserInterrupt

Represents the asynchronous exceptions raised by the runtime system.

- `StackOverflow` is raised when a thread exceeds its stack limit.
- `HeapOverflow` is raised when the program exceeds its heap limit set with
  `+RTS -M`.
- `ThreadKilled` is thrown by `killThread`. A thread that dies from it does
  not print an error.
- `UserInterrupt` is thrown to the main thread when the user presses Ctrl-C.

```haskell
>>> [StackOverflow, HeapOverflow, ThreadKilled]
[stack overflow,heap overflow,thread killed]
>>> try (throwIO ThreadKilled) :: IO (Either AsyncException ())
Left thread killed
```

see: SomeAsyncException, throwTo

## Assertions

@fn assert
assert :: Bool -> a -> a

Returns the second argument if the condition is `True`, and throws an `AssertionFailed` exception with the call site if it is `False`.

GHC removes assertions when optimisation is enabled (`-O`), unless you also
pass `-fno-ignore-asserts`, so the condition is not checked in a typical
release build. Use it for internal invariants and not for validating input.

```haskell
>>> assert (1 + 1 == 2) "fine"
"fine"
>>> assert False 'x'
*** Exception: Assertion failed
```

see: AssertionFailed

@type AssertionFailed
newtype AssertionFailed = AssertionFailed String
alias: AssertionFailed

Represents the exception thrown by a failed `assert`.

```haskell
>>> throwIO (AssertionFailed "invariant broken")
*** Exception: invariant broken
```

see: assert

## Exception types

@type ArithException
data ArithException = Overflow | Underflow | LossOfPrecision | DivideByZero | Denormal | RatioZeroDenominator
alias: Overflow, Underflow, LossOfPrecision, DivideByZero, Denormal, RatioZeroDenominator

Represents an arithmetic error, such as integer division by zero.

In practice GHC raises `DivideByZero` from `div`, `mod`, `quot` and `rem`,
`Overflow` from `minBound `div` (-1)` and similar cases, `Underflow` from a
negative `Natural`, and `RatioZeroDenominator` from a `Ratio` with a zero
denominator. Floating-point operations do not throw and return infinities
or NaN.

```haskell
>>> try (evaluate (5 `div` (0 :: Int))) :: IO (Either ArithException Int)
Left divide by zero
>>> try (evaluate (minBound `div` (-1 :: Int))) :: IO (Either ArithException Int)
Left arithmetic overflow
>>> 1 / 0 :: Double
Infinity
```

see: try

@type ErrorCall
data ErrorCall = ErrorCallWithLocation String String
alias: ErrorCallWithLocation

Represents the exception thrown by `error` and `errorWithoutStackTrace`.

The pattern synonym `ErrorCall :: String -> ErrorCall` matches the message
and ignores the location. `ErrorCallWithLocation` holds the message and the
call stack as text. Functions such as `head` and `fromJust` also throw
`ErrorCall`.

```haskell
>>> catch (evaluate (error "boom")) (\(ErrorCall msg) -> pure msg)
"boom"
>>> throwIO (ErrorCall "plain")
*** Exception: plain
>>> try (evaluate (head ([] :: [Int]))) >>= either (\(ErrorCall m) -> pure m) (pure . show)
"Prelude.head: empty list"
```

see: prelude-core:error

@type IOException
data IOException

Represents an error raised by an I/O operation.

`IOException` is the type behind `IOError`, and the functions that build and
inspect it are in [[system-io-error:]].

```haskell
>>> try (readFile "/tmp/hsdocs-control-exception-missing") :: IO (Either IOException String)
Left /tmp/hsdocs-control-exception-missing: openFile: does not exist (No such file or directory)
```

see: system-io-error:IOError

@type ArrayException
data ArrayException = IndexOutOfBounds String | UndefinedElement String
alias: IndexOutOfBounds, UndefinedElement

Represents an error from an array operation, such as an index out of range.

The array libraries mostly call `error` instead, so this type is seldom seen.

```haskell
>>> throwIO (IndexOutOfBounds "index 10")
*** Exception: array index out of range: index 10
>>> throwIO (UndefinedElement "x")
*** Exception: undefined array element: x
```

see: data-array:

@type PatternMatchFail
newtype PatternMatchFail = PatternMatchFail String
alias: PatternMatchFail

Represents the exception thrown when no equation or `case` alternative matches a value.

The message contains the source location and the function name.

```haskell
>>> :{
>>> f :: Int -> String
>>> f 0 = "zero"
>>> :}
>>> r <- try (evaluate (f 1)) :: IO (Either PatternMatchFail String)
>>> either (const "no match") id r
"no match"
```

see: ErrorCall

@type RecSelError
newtype RecSelError = RecSelError String
alias: RecSelError, RecConError, RecUpdError

Represent the errors raised when a record field is missing from a constructor or was not initialised.

- `RecSelError` comes from a selector applied to a constructor without that field.
- `RecUpdError` comes from a record update for a field the constructor lacks.
- `RecConError` comes from evaluating a field that was left out when the
  record was built.

```haskell
data Shape = Circle { radius :: Double } | Square { side :: Double }

>>> r <- try (evaluate (radius (Square 2))) :: IO (Either RecSelError Double)
>>> either (const "selector error") show r
"selector error"
>>> throwIO (RecUpdError "update")
*** Exception: update
```

see: PatternMatchFail

@type NoMethodError
newtype NoMethodError = NoMethodError String
alias: NoMethodError

Represents the exception thrown when a class method with no definition and no default is called.

GHC warns about missing methods at compile time, and calling one at run time
raises this exception.

```haskell
>>> :set -Wno-missing-methods
>>> :{
>>> class Greet a where
>>>   greet :: a -> String
>>> instance Greet Bool
>>> :}
>>> r <- try (evaluate (length (greet True))) :: IO (Either NoMethodError Int)
>>> either (const "no method") show r
"no method"
```

see: classes:

@type TypeError
newtype TypeError = TypeError String
alias: TypeError

Represents a type error deferred to run time with `-fdefer-type-errors`.

```haskell
>>> throwIO (TypeError "deferred")
*** Exception: deferred
```

see: types:

@type NonTermination
data NonTermination = NonTermination
alias: NonTermination

Represents a computation that the runtime detected would never finish, printed as `<<loop>>`.

The runtime raises it when a thread tries to evaluate a thunk it is already
evaluating. Detection is not guaranteed, and GHCi often loops instead.

```haskell
>>> throwIO NonTermination
*** Exception: <<loop>>
```

see: Deadlock

@type NestedAtomically
data NestedAtomically = NestedAtomically
alias: NestedAtomically

Represents the exception thrown when `atomically` is called inside another STM transaction, usually through `unsafePerformIO`.

```haskell
>>> throwIO NestedAtomically
*** Exception: Control.Concurrent.STM.atomically was nested
```

see: control-concurrent-stm:

@type BlockedIndefinitelyOnMVar
data BlockedIndefinitelyOnMVar = BlockedIndefinitelyOnMVar
alias: BlockedIndefinitelyOnMVar, BlockedIndefinitelyOnSTM, Deadlock

Represent the exceptions the runtime throws into threads that are blocked forever.

- `BlockedIndefinitelyOnMVar` goes to a thread waiting on an `MVar` that no
  other thread can reach.
- `BlockedIndefinitelyOnSTM` goes to a thread in `retry` whose `TVar`s no
  other thread can reach.
- `Deadlock` goes to the main thread when every thread is blocked on
  something else.

Detection depends on the garbage collector, so these exceptions arrive at
the next major collection and only when the runtime can prove the thread is
unreachable.

```haskell
>>> throwIO BlockedIndefinitelyOnMVar
*** Exception: thread blocked indefinitely in an MVar operation
>>> throwIO Deadlock
*** Exception: <<deadlock>>
>>> throwIO BlockedIndefinitelyOnSTM
*** Exception: thread blocked indefinitely in an STM transaction
```

see: control-concurrent-mvar:

@type AllocationLimitExceeded
data AllocationLimitExceeded = AllocationLimitExceeded
alias: AllocationLimitExceeded

Represents the asynchronous exception thrown into a thread that has used up its allocation limit.

The limit is set with `setAllocationCounter` and `enableAllocationLimit`
from `System.Mem`.

```haskell
>>> throwIO AllocationLimitExceeded
*** Exception: allocation limit exceeded
```

see: SomeAsyncException

@type CompactionFailed
newtype CompactionFailed = CompactionFailed String
alias: CompactionFailed

Represents a failure to copy a value into a compact region, for example because it contains a function or a mutable object.

Compact regions are provided by the `ghc-compact` package.

```haskell
>>> throwIO (CompactionFailed "contains a function")
*** Exception: compaction failed: contains a function
```
