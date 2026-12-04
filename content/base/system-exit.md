---
title: System.Exit
summary: Exit codes and functions that end the program.
group: System
order: 4
module: System.Exit
imports: import System.Exit; import Control.Exception
links: control-exception, system-io
---

`System.Exit` ends a program with an exit status. The exit functions do not
stop the process directly. They throw an [[ExitCode]] exception, which
unwinds the stack like any other exception, so [[control-exception:bracket]]
and [[control-exception:finally]] handlers still run. When the exception
reaches the top of the main thread, the runtime exits with the matching
status.

```haskell no-test
import System.Exit

main :: IO ()
main = do
  ok <- runChecks
  if ok then exitSuccess else exitWith (ExitFailure 2)
```

Because exiting is an exception, a catch-all handler such as
`catch action (\(e :: SomeException) -> ...)` also catches a call to
[[exitWith]], which can keep a program running when you meant it to stop.
Catch a specific exception type instead, or rethrow `ExitCode`.

The exception has to reach the main thread to end the program. Thrown in a
thread created with `forkIO`, it ends only that thread. In GHCi, an uncaught
`ExitCode` is printed like any other exception and the session continues,
which is what the examples on this page show.

```haskell
>>> exitWith (ExitFailure 3)
*** Exception: ExitFailure 3
>>> try exitFailure :: IO (Either ExitCode ())
Left (ExitFailure 1)
```

@type ExitCode
data ExitCode = ExitSuccess | ExitFailure Int
alias: ExitSuccess, ExitFailure

Represents the status a program exits with, either success or failure with a nonzero code.

`ExitSuccess` corresponds to status 0. `ExitFailure n` corresponds to status
*n*, and *n* must not be zero. On POSIX systems only the low 8 bits of the
code reach the parent process. `ExitCode` has instances of `Eq`, `Ord`,
`Show`, `Read` and `Exception`.

The same type is returned by functions in `System.Process`
([[system-process:]]) to report how a child process ended.

```haskell
>>> ExitFailure 2 == ExitFailure 2
True
>>> [ExitSuccess, ExitFailure 1]
[ExitSuccess,ExitFailure 1]
>>> handle (\e -> pure (e == ExitSuccess)) exitSuccess
True
```

see: exitWith

@fn exitWith
exitWith :: ExitCode -> IO a

Throws an `ExitCode` exception, which ends the program with that status when it reaches the top of the main thread.

The result type is polymorphic because the action never returns, so
`exitWith` fits anywhere an `IO` action is expected. `exitWith (ExitFailure 0)`
throws an `IOError` with the message "invalid argument" instead of exiting,
because 0 means success.

```haskell
>>> exitWith (ExitFailure 3)
*** Exception: ExitFailure 3
>>> exitWith ExitSuccess
*** Exception: ExitSuccess
>>> exitWith (ExitFailure 0)
*** Exception: exitWith: invalid argument (ExitFailure 0)
```

see: exitSuccess, exitFailure, die

@fn exitSuccess
exitSuccess :: IO a
alias: exitFailure

Ends the program with status 0. `exitFailure` ends it with status 1.

These are `exitWith ExitSuccess` and `exitWith (ExitFailure 1)`.

```haskell
>>> exitSuccess
*** Exception: ExitSuccess
>>> exitFailure
*** Exception: ExitFailure 1
```

see: exitWith

@fn die
die :: String -> IO a

Prints a message to standard error and ends the program with status 1.

`die msg` is `hPutStrLn stderr msg >> exitFailure`. It is the usual way to
stop a command-line program with an error message.

```haskell
>>> die "config file not found"
config file not found
*** Exception: ExitFailure 1
```

see: exitFailure, system-io:hPutStrLn
