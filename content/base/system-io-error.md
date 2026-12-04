---
title: System.IO.Error
summary: The IOError type, catching I/O errors, and classifying them by kind.
group: System
order: 2
module: System.IO.Error
imports: import System.IO.Error; import System.IO
links: system-io, control-exception
---

`System.IO.Error` works with [[IOError]], the exception type that I/O
operations in `base` throw when the operating system reports a failure. An
`IOError` records what kind of error it was, where it happened, and the file
or handle involved, and this module has functions to read and set each of
those fields.

```haskell
>>> r <- tryIOError (readFile "/tmp/hsdocs-system-io-error-missing")
>>> r
Left /tmp/hsdocs-system-io-error-missing: openFile: does not exist (No such file or directory)
>>> either isDoesNotExistError (const False) r
True
```

`IOError` is one exception type among many. The functions here, such as
[[catchIOError]] and [[tryIOError]], catch only `IOError` and let everything
else through. To catch other exceptions, use [[control-exception:catch]] and
[[control-exception:try]] from [[control-exception:]].

The kind of an error is an abstract [[IOErrorType]]. You test it with the
predicates in the "Classifying errors" section. Each predicate exists in two
versions, so `isDoesNotExistError` takes an `IOError` and
`isDoesNotExistErrorType` takes an `IOErrorType`. Kinds that have no predicate here, such as "invalid
argument" or "resource exhausted" from a system call, are only visible
through `show`.

Check for an error after the fact rather than testing beforehand. Checking
that a file exists and then opening it leaves a window in which another
process can remove it, so open the file and handle [[isDoesNotExistError]]
instead.

## The error type

@type IOError
type IOError = IOException

Represents an error raised by an I/O operation, with its kind, location, description and optional file and handle.

`IOError` is a synonym for `IOException` from [[control-exception:]], which is
an instance of `Exception`. The `Show` instance prints the file or handle,
the location, the kind and the description, leaving out the parts that are
not set.

```haskell
>>> userError "disk on fire"
user error (disk on fire)
>>> mkIOError doesNotExistErrorType "loadConfig" Nothing (Just "app.toml")
app.toml: loadConfig: does not exist
```

see: ioError, userError, mkIOError

@fn ioError
ioError :: IOError -> IO a

Throws an `IOError` in the `IO` monad.

This is `throwIO` specialised to `IOError`. It is exported by the Prelude.

```haskell
>>> ioError (userError "bad input")
*** Exception: user error (bad input)
>>> ioError (mkIOError eofErrorType "parse" (Just stdin) Nothing)
*** Exception: {handle: <stdin>}: parse: end of file
```

see: userError, control-exception:throwIO

@fn userError
userError :: String -> IOError

Creates an `IOError` of the "user error" kind with the given description.

The result is a value, so throw it with [[ioError]]. The `MonadFail`
instance of `IO` uses it, which is why a failed pattern match in an `IO` `do`
block shows up as a user error.

```haskell
>>> userError "boom"
user error (boom)
>>> isUserError (userError "boom")
True
>>> fail "no parse" :: IO ()
*** Exception: user error (no parse)
```

see: ioError, isUserError

@fn mkIOError
mkIOError :: IOErrorType -> String -> Maybe Handle -> Maybe FilePath -> IOError

Creates an `IOError` from a kind, a location, and an optional handle and file path.

The location is usually the name of the function that failed. The
description is left empty.

```haskell
>>> mkIOError doesNotExistErrorType "lookupUser" Nothing Nothing
lookupUser: does not exist
>>> e = mkIOError permissionErrorType "save" Nothing (Just "/etc/passwd")
>>> isPermissionError e
True
>>> e
/etc/passwd: save: permission denied
```

see: userError, annotateIOError

@type IOErrorType
data IOErrorType

Describes the kind of an `IOError`, such as "does not exist" or "permission denied".

The type is abstract in this module. You get values from the constants in
the "Error kinds" section and test them with the `is...ErrorType`
predicates. The `Show` instance prints a short English description, and
`Eq` compares kinds.

```haskell
>>> ioeGetErrorType (userError "x")
user error
>>> ioeGetErrorType (userError "x") == userErrorType
True
```

see: ioeGetErrorType, mkIOError

## Catching

@fn catchIOError
catchIOError :: IO a -> (IOError -> IO a) -> IO a

Runs an action and calls the handler if it throws an `IOError`.

Other exceptions propagate unchanged. This is `catch` from
[[control-exception:]] specialised to `IOError`, which saves a type
annotation.

```haskell
import Control.Exception (evaluate)

>>> catchIOError (readFile "/tmp/hsdocs-system-io-error-missing") (\_ -> pure "default")
"default"
>>> catchIOError (ioError (userError "bad")) (pure . ioeGetErrorString)
"bad"
>>> catchIOError (evaluate (1 `div` 0)) (\_ -> pure 0)
*** Exception: divide by zero
```

see: tryIOError, control-exception:catch

@fn tryIOError
tryIOError :: IO a -> IO (Either IOError a)

Runs an action and returns `Left` the `IOError` it throws, or `Right` its result.

Other exceptions propagate unchanged.

```haskell
>>> tryIOError (pure 5)
Right 5
>>> tryIOError (ioError (userError "nope"))
Left user error (nope)
>>> fmap (either isDoesNotExistError (const False)) (tryIOError (readFile "/tmp/hsdocs-system-io-error-missing"))
True
```

see: catchIOError, control-exception:try

@fn modifyIOError
modifyIOError :: (IOError -> IOError) -> IO a -> IO a

Runs an action and applies a function to any `IOError` it throws before rethrowing it.

Use it to add context, such as a file name, to errors from lower-level code.

```haskell
>>> modifyIOError (`ioeSetFileName` "settings.cfg") (ioError (userError "bad"))
*** Exception: settings.cfg: user error (bad)
>>> modifyIOError (`ioeSetLocation` "loadSettings") (pure 'k')
'k'
```

see: annotateIOError, ioeSetLocation

@fn annotateIOError
annotateIOError :: IOError -> String -> Maybe Handle -> Maybe FilePath -> IOError

Replaces the location of an error and, where given, its handle and file path.

A `Nothing` argument keeps the handle or path the error already has, so you
can add a location without losing the file name.

```haskell
>>> annotateIOError (userError "x") "readConfig" Nothing (Just "f.txt")
f.txt: readConfig: user error (x)
>>> e = mkIOError eofErrorType "parse" Nothing (Just "a.txt")
>>> annotateIOError e "load" Nothing Nothing
a.txt: load: end of file
>>> annotateIOError e "load" Nothing (Just "b.txt")
b.txt: load: end of file
```

see: modifyIOError, mkIOError

## Error fields

@fn ioeGetErrorType
ioeGetErrorType :: IOError -> IOErrorType

Returns the kind of an error.

```haskell
>>> Left e <- tryIOError (readFile "/tmp/hsdocs-system-io-error-missing")
>>> ioeGetErrorType e
does not exist
>>> ioeGetErrorType e == doesNotExistErrorType
True
```

see: ioeSetErrorType, IOErrorType

@fn ioeGetErrorString
ioeGetErrorString :: IOError -> String

Returns the description of a user error, or the description of the kind for any other error.

For errors made with [[userError]], the result is the string given to
`userError`. For every other kind, it is the same text that `show` prints
for the [[IOErrorType]], and the operating system's message is not included.

```haskell
>>> ioeGetErrorString (userError "boom")
"boom"
>>> Left e <- tryIOError (readFile "/tmp/hsdocs-system-io-error-missing")
>>> ioeGetErrorString e
"does not exist"
```

see: ioeSetErrorString

@fn ioeGetLocation
ioeGetLocation :: IOError -> String

Returns the location of an error, usually the name of the function that raised it.

```haskell
>>> Left e <- tryIOError (readFile "/tmp/hsdocs-system-io-error-missing")
>>> ioeGetLocation e
"openFile"
>>> ioeGetLocation (userError "x")
""
```

see: ioeSetLocation

@fn ioeGetFileName
ioeGetFileName :: IOError -> Maybe FilePath

Returns the file path associated with an error, if there is one.

```haskell
>>> Left e <- tryIOError (readFile "/tmp/hsdocs-system-io-error-missing")
>>> ioeGetFileName e
Just "/tmp/hsdocs-system-io-error-missing"
>>> ioeGetFileName (userError "x")
Nothing
```

see: ioeSetFileName

@fn ioeGetHandle
ioeGetHandle :: IOError -> Maybe Handle

Returns the handle associated with an error, if there is one.

Errors from `openFile` have a file name but no handle, because the handle
was never created. Errors from operations on an open handle carry it.

```haskell
>>> ioeGetHandle (mkIOError eofErrorType "read" (Just stdin) Nothing)
Just {handle: <stdin>}
>>> ioeGetHandle (userError "x")
Nothing
```

see: ioeSetHandle

@fn ioeSetErrorType
ioeSetErrorType :: IOError -> IOErrorType -> IOError

Returns a copy of the error with a different kind.

```haskell
>>> ioeSetErrorType (userError "x") eofErrorType
end of file (x)
>>> isEOFError (ioeSetErrorType (userError "x") eofErrorType)
True
```

see: ioeGetErrorType

@fn ioeSetErrorString
ioeSetErrorString :: IOError -> String -> IOError

Returns a copy of the error with a different description.

```haskell
>>> ioeSetErrorString (userError "a") "b"
user error (b)
```

see: ioeGetErrorString

@fn ioeSetLocation
ioeSetLocation :: IOError -> String -> IOError

Returns a copy of the error with a different location.

```haskell
>>> ioeSetLocation (userError "x") "parseHeader"
parseHeader: user error (x)
```

see: ioeGetLocation, annotateIOError

@fn ioeSetFileName
ioeSetFileName :: IOError -> FilePath -> IOError

Returns a copy of the error with a different file path.

```haskell
>>> ioeSetFileName (userError "x") "data.csv"
data.csv: user error (x)
>>> ioeGetFileName (ioeSetFileName (userError "x") "data.csv")
Just "data.csv"
```

see: ioeGetFileName

@fn ioeSetHandle
ioeSetHandle :: IOError -> Handle -> IOError

Returns a copy of the error with a different handle.

```haskell
>>> ioeSetHandle (userError "x") stdout
{handle: <stdout>}: user error (x)
```

see: ioeGetHandle

## Classifying errors

Each predicate below returns `True` if the error is of the given kind. The
`...ErrorType` variant tests an [[IOErrorType]] instead of an `IOError`.

@fn isDoesNotExistError
isDoesNotExistError :: IOError -> Bool
alias: isDoesNotExistErrorType

Returns `True` if the error was caused by a file or other resource that does not exist.

This is the error you get from opening a missing file, or from [[system-environment:getEnv]]
for a variable that is not set.

```haskell
>>> Left e <- tryIOError (readFile "/tmp/hsdocs-system-io-error-missing")
>>> isDoesNotExistError e
True
>>> isDoesNotExistErrorType (ioeGetErrorType e)
True
>>> isDoesNotExistError (userError "x")
False
```

see: doesNotExistErrorType

@fn isAlreadyExistsError
isAlreadyExistsError :: IOError -> Bool
alias: isAlreadyExistsErrorType

Returns `True` if the operation failed because a resource it tried to create already exists.

```haskell
>>> isAlreadyExistsError (mkIOError alreadyExistsErrorType "create" Nothing Nothing)
True
>>> isAlreadyExistsErrorType doesNotExistErrorType
False
```

see: alreadyExistsErrorType

@fn isAlreadyInUseError
isAlreadyInUseError :: IOError -> Bool
alias: isAlreadyInUseErrorType

Returns `True` if the operation failed because the resource is busy, such as a file already locked by another handle.

GHC locks files so that one file can be open for writing by a single handle,
or for reading by any number of handles. Opening a file against that rule
throws this error.

```haskell
import System.Directory (removeFile)

>>> writeFile "/tmp/hsdocs-system-io-error-lock" ""
>>> h <- openFile "/tmp/hsdocs-system-io-error-lock" WriteMode
>>> Left e <- tryIOError (openFile "/tmp/hsdocs-system-io-error-lock" ReadMode)
>>> isAlreadyInUseError e
True
>>> hClose h
>>> removeFile "/tmp/hsdocs-system-io-error-lock"
```

see: alreadyInUseErrorType

@fn isFullError
isFullError :: IOError -> Bool
alias: isFullErrorType

Returns `True` if the operation failed because a device is full or a resource is exhausted.

```haskell
>>> isFullError (mkIOError fullErrorType "write" Nothing Nothing)
True
>>> fullErrorType
resource exhausted
```

see: fullErrorType

@fn isEOFError
isEOFError :: IOError -> Bool
alias: isEOFErrorType

Returns `True` if the operation failed because it reached the end of the input.

Reading a line or a character from a handle at end of file throws this
error. Test with `hIsEOF` before reading, or catch the error. Since GHC 9.6,
`withFile` rewrites the location of errors raised inside it to `withFile`,
as the last example shows.

```haskell
>>> writeFile "/tmp/hsdocs-system-io-error-empty" ""
>>> Left e <- tryIOError (withFile "/tmp/hsdocs-system-io-error-empty" ReadMode hGetLine)
>>> isEOFError e
True
>>> e
/tmp/hsdocs-system-io-error-empty: withFile: end of file
```

see: eofErrorType, system-io:hIsEOF

@fn isIllegalOperation
isIllegalOperation :: IOError -> Bool
alias: isIllegalOperationErrorType

Returns `True` if the operation is not possible, such as reading from a closed handle.

```haskell
import System.Directory (removeFile)

>>> h <- openFile "/tmp/hsdocs-system-io-error-empty" ReadMode
>>> hClose h
>>> Left e <- tryIOError (hGetLine h)
>>> isIllegalOperation e
True
>>> e
/tmp/hsdocs-system-io-error-empty: hGetLine: illegal operation (handle is closed)
>>> removeFile "/tmp/hsdocs-system-io-error-empty"
```

see: illegalOperationErrorType

@fn isPermissionError
isPermissionError :: IOError -> Bool
alias: isPermissionErrorType

Returns `True` if the operation failed because the user lacks the required permissions.

```haskell
>>> isPermissionError (mkIOError permissionErrorType "open" Nothing (Just "/root/x"))
True
>>> isPermissionErrorType userErrorType
False
```

see: permissionErrorType

@fn isResourceVanishedError
isResourceVanishedError :: IOError -> Bool
alias: isResourceVanishedErrorType

Returns `True` if the operation failed because a resource went away, such as writing to a closed pipe.

The `EPIPE` and `ECONNRESET` errors from the operating system map to this
kind.

```haskell
>>> isResourceVanishedError (mkIOError resourceVanishedErrorType "send" Nothing Nothing)
True
```

see: resourceVanishedErrorType

@fn isUserError
isUserError :: IOError -> Bool
alias: isUserErrorType

Returns `True` if the error was created with `userError` or has the user error kind.

```haskell
>>> isUserError (userError "x")
True
>>> isUserErrorType (ioeGetErrorType (userError "x"))
True
```

see: userError, userErrorType

## Error kinds

The constants below are the [[IOErrorType]] values you can pass to
[[mkIOError]] and [[ioeSetErrorType]]. Each matches the predicate of the
same name in the previous section.

@value alreadyExistsErrorType
alreadyExistsErrorType :: IOErrorType
alias: doesNotExistErrorType, alreadyInUseErrorType, fullErrorType, eofErrorType, illegalOperationErrorType, permissionErrorType, userErrorType, resourceVanishedErrorType

Names one of the error kinds that the `is...ErrorType` predicates test for.

| constant | `show` | meaning |
|---|---|---|
| `alreadyExistsErrorType` | already exists | the resource to create exists |
| `doesNotExistErrorType` | does not exist | the file or resource is missing |
| `alreadyInUseErrorType` | resource busy | the resource is locked or in use |
| `fullErrorType` | resource exhausted | a device is full or a limit is reached |
| `eofErrorType` | end of file | no more input |
| `illegalOperationErrorType` | illegal operation | the operation is not possible in this state |
| `permissionErrorType` | permission denied | the user lacks permission |
| `userErrorType` | user error | raised by program code with `userError` |
| `resourceVanishedErrorType` | resource vanished | a pipe or connection closed |

```haskell
>>> [alreadyExistsErrorType, doesNotExistErrorType, eofErrorType]
[already exists,does not exist,end of file]
>>> isEOFErrorType eofErrorType
True
```

see: mkIOError, IOErrorType
