---
title: System.Environment
summary: Command-line arguments, the program name and environment variables.
group: System
order: 3
module: System.Environment
imports: import System.Environment
links: system-exit, system-io
---

`System.Environment` reads the command-line arguments and the program name,
and reads and changes the process environment. All of it lives in `IO`.

```haskell no-test
import System.Environment
import System.Exit

main :: IO ()
main = do
  args <- getArgs
  case args of
    [path] -> processFile path
    _ -> do
      name <- getProgName
      die ("usage: " ++ name ++ " FILE")
```

[[getArgs]] returns the arguments only. It does not include the program name,
unlike `argv` in C, and it excludes the runtime system options between
`+RTS` and `-RTS`. For anything beyond a few positional arguments, the
`optparse-applicative` package is the usual choice, and `base` has a simple
parser in `System.Console.GetOpt`.

Environment variables are read with [[lookupEnv]], which returns `Nothing`
for a missing variable, or with [[getEnv]], which throws. Arguments and
values are decoded from the bytes the operating system provides using the
file system encoding, which is normally UTF-8.

In GHCi the argument list is empty and the program name is `<interactive>`,
so the examples on this page use [[withArgs]] and [[withProgName]] to set them.

## Arguments and program name

@fn getArgs
getArgs :: IO [String]

Returns the command-line arguments, without the program name.

```haskell
>>> withArgs ["-v", "input.txt"] getArgs
["-v","input.txt"]
>>> getArgs
[]
```

see: withArgs, getProgName

@fn getProgName
getProgName :: IO String

Returns the name the program was invoked with, without its directory.

This is the last path component of `argv[0]`, so a program run as
`./bin/tool` gets `"tool"`. Use it in usage and error messages.

```haskell
>>> getProgName
"<interactive>"
>>> withProgName "tool" getProgName
"tool"
```

see: getExecutablePath

@fn withArgs
withArgs :: [String] -> IO a -> IO a

Runs an action with the argument list replaced, then restores the original list.

Inside the action, [[getArgs]] returns the given list. The original
arguments come back even if the action throws. This is mainly useful for
testing a `main` function from GHCi or a test suite.

```haskell
>>> withArgs ["a", "b"] (length <$> getArgs)
2
>>> withArgs ["x"] (pure ()) >> getArgs
[]
```

see: getArgs, withProgName

@fn withProgName
withProgName :: String -> IO a -> IO a

Runs an action with the program name replaced, then restores the original name.

```haskell
>>> withProgName "mytool" getProgName
"mytool"
>>> getProgName
"<interactive>"
```

see: getProgName, withArgs

@fn getExecutablePath
getExecutablePath :: IO FilePath

Returns the absolute path of the running executable.

The result is the actual executable file, found through the operating
system, so it differs from `argv[0]` when the program was started through a
symbolic link or a relative path. In GHCi it is the path of the GHC binary.

```haskell
>>> p <- getExecutablePath
>>> take 1 p
"/"
```

see: executablePath, getProgName

@value executablePath
executablePath :: Maybe (IO (Maybe FilePath))

Holds an action that returns the path of the running executable, or `Nothing` on platforms where that is not supported.

The outer `Maybe` is `Nothing` when the platform has no reliable way to find
the executable. Otherwise the action returns `Just` the absolute path, or
`Nothing` if the executable has been deleted since the program started.
Unlike [[getExecutablePath]], it does not guess on unsupported platforms.
It was added in base 4.17 (GHC 9.4).

```haskell
import Data.Maybe (isJust)

>>> isJust executablePath
True
>>> Just get <- pure executablePath
>>> fmap isJust get
True
```

see: getExecutablePath

## Environment variables

@fn lookupEnv
lookupEnv :: String -> IO (Maybe String)

Returns the value of an environment variable, or `Nothing` if it is not set.

```haskell
>>> setEnv "HSDOCS_COLOR" "never"
>>> lookupEnv "HSDOCS_COLOR"
Just "never"
>>> lookupEnv "HSDOCS_UNSET_VARIABLE"
Nothing
```

see: getEnv, setEnv

@fn getEnv
getEnv :: String -> IO String

Returns the value of an environment variable, and throws an `IOError` if it is not set.

The exception satisfies `isDoesNotExistError` from [[system-io-error:]]. In
most code [[lookupEnv]] is easier to use, because a missing variable is
usually an expected case.

```haskell
>>> setEnv "HSDOCS_LEVEL" "3"
>>> getEnv "HSDOCS_LEVEL"
"3"
>>> getEnv "HSDOCS_UNSET_VARIABLE"
*** Exception: HSDOCS_UNSET_VARIABLE: getEnv: does not exist (no environment variable)
```

see: lookupEnv

@fn getEnvironment
getEnvironment :: IO [(String, String)]

Returns every environment variable as a list of name and value pairs.

The list is in the order the operating system provides, so use `lookup` or
convert it to a map to find a name.

```haskell
>>> setEnv "HSDOCS_ENV_A" "1"
>>> lookup "HSDOCS_ENV_A" <$> getEnvironment
Just "1"
```

see: lookupEnv

@fn setEnv
setEnv :: String -> String -> IO ()

Sets an environment variable for the current process and the processes it starts later.

`setEnv name value` replaces any existing value. Setting a variable to the
empty string removes it, which matches the behaviour on Windows. To store an
empty value on POSIX, use `setEnv` from the `unix` package. An empty name or
a name containing `=` throws an `IOError`.

The environment is shared by all threads in the process, and changing it
while another thread reads it, for example through a C library, is unsafe on
most platforms.

```haskell
>>> setEnv "HSDOCS_MODE" "fast"
>>> lookupEnv "HSDOCS_MODE"
Just "fast"
>>> setEnv "HSDOCS_MODE" ""
>>> lookupEnv "HSDOCS_MODE"
Nothing
```

see: unsetEnv, lookupEnv

@fn unsetEnv
unsetEnv :: String -> IO ()

Removes an environment variable from the current process.

Removing a variable that is not set does nothing.

```haskell
>>> setEnv "HSDOCS_TMP" "1"
>>> unsetEnv "HSDOCS_TMP"
>>> lookupEnv "HSDOCS_TMP"
Nothing
>>> unsetEnv "HSDOCS_TMP"
```

see: setEnv
