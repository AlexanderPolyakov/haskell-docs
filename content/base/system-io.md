---
title: System.IO
summary: The IO type, handles, standard streams, file reading and writing, buffering and text encodings.
group: System
order: 1
module: System.IO
imports: import System.IO
links: system-io-error, control-exception
---

`System.IO` is the basic input and output library of Haskell. It defines the
[[IO]] type, the [[Handle]] type for open files and streams, the functions
that read and write `String`s on them, and the settings that control
buffering, text encoding and newline translation.

The most common functions, such as [[putStrLn]], [[getLine]], [[readFile]]
and [[writeFile]], are exported by the Prelude. Everything else needs an
import, which is usually unqualified:

```haskell no-test
import System.IO
```

All functions here read and write `String`, which is a list of `Char` and
slow for large amounts of data. For real workloads use `Data.Text.IO`
([[data-text-io:]]) or `Data.ByteString` ([[data-bytestring:]]), which
provide the same operations on packed types and use the same `Handle`s.

```haskell
>>> writeFile "/tmp/hsdocs-system-io-intro" "first\nsecond\n"
>>> appendFile "/tmp/hsdocs-system-io-intro" "third\n"
>>> lines <$> readFile "/tmp/hsdocs-system-io-intro"
["first","second","third"]
>>> withFile "/tmp/hsdocs-system-io-intro" ReadMode hGetLine
"first"
```

## Lazy input

[[readFile]], [[getContents]] and [[hGetContents]] read lazily. They return
at once with a string whose characters are read from the file as the string
is consumed, and the handle is closed when the end is reached. This lets a
program process a large file in constant memory, but the timing of the reads
becomes hard to predict:

- If the handle is closed before the string is consumed, the rest of the
  string cannot be read and using it throws an exception. This often happens
  with [[withFile]], which closes the handle when its body returns.
- A file being read lazily stays open and locked, so writing to it from the
  same program fails until the whole string has been read.
- Read errors surface later, wherever the string happens to be consumed.

The primed functions [[readFile']], [[getContents']] and [[hGetContents']]
read everything before they return, and they are the safer choice unless
you need streaming.

## Errors

I/O operations report failures by throwing an `IOError`, which
[[system-io-error:]] describes in detail. Closing a handle is the
programmer's job. [[withFile]] and [[control-exception:bracket]] close it
even when an exception is thrown, and a handle that becomes unreachable is
closed eventually by the garbage collector, but not at a predictable time.

## Types

@type IO
newtype IO a

Represents an action that may perform input and output, and produces a value of type `a` when run.

An `IO a` value describes the action. It runs only when it becomes part of
`main`, or when you type it at the GHCi prompt. Evaluating it does not run
it. `IO` is a `Monad`, so actions are combined with `do` notation, `>>=` and
the functions in [[control-monad:]]. It is also a `MonadFail`, where failure
throws a [[system-io-error:userError]], and a `Semigroup` and `Monoid` that
run both actions and combine their results.

```haskell
>>> let greet = putStrLn "hello"
>>> length [greet, greet]
2
>>> greet >> greet
hello
hello
>>> (pure "ab" <> pure "cd") :: IO String
"abcd"
```

see: fixIO, control-monad:

@type Handle
data Handle

Represents an open file, pipe, socket or terminal that can be read or written.

A handle records whether it is readable, writable or both, whether it is
open or closed, its buffering mode, its text encoding and newline mode.
Handles are compared with `==` by identity. The `Show` instance prints the
file path or the stream name.

GHC locks files per process, so a file can have several handles open for
reading or a single handle open for writing, but not both at once. Breaking
that rule throws an error that satisfies
[[system-io-error:isAlreadyInUseError]].

```haskell
>>> stdout
{handle: <stdout>}
>>> h <- openFile "/tmp/hsdocs-system-io-intro" ReadMode
>>> h
{handle: /tmp/hsdocs-system-io-intro}
>>> hClose h
```

see: openFile, withFile, stdin

@type IOMode
data IOMode = ReadMode | WriteMode | AppendMode | ReadWriteMode
alias: ReadMode, WriteMode, AppendMode, ReadWriteMode

Selects how [[openFile]] and [[withFile]] open a file.

| mode | reading | writing | file must exist | existing contents |
|---|---|---|---|---|
| `ReadMode` | yes | no | yes | kept |
| `WriteMode` | no | yes | no | truncated |
| `AppendMode` | no | at the end | no | kept |
| `ReadWriteMode` | yes | yes | no | kept, position at start |

```haskell
>>> withFile "/tmp/hsdocs-system-io-mode" WriteMode (\h -> hPutStr h "one")
>>> withFile "/tmp/hsdocs-system-io-mode" AppendMode (\h -> hPutStr h " two")
>>> readFile "/tmp/hsdocs-system-io-mode"
"one two"
>>> [ReadMode ..]
[ReadMode,WriteMode,AppendMode,ReadWriteMode]
```

see: openFile

@value stdin
stdin :: Handle
alias: stdout, stderr

The handles for the standard input, standard output and standard error streams of the process.

They are open when the program starts. In a compiled program `stdout` uses
line buffering when it is a terminal and block buffering otherwise, and
`stderr` is unbuffered. GHCi turns off buffering for all three. Their
encoding is [[localeEncoding]].

```haskell
>>> hPutStrLn stdout "to stdout"
to stdout
>>> hPutStrLn stderr "to stderr"
to stderr
>>> hPutStr stdin "x"
*** Exception: <stdin>: hPutStr: illegal operation (handle is not open for writing)
```

see: hSetBuffering, hFlush

## Standard output

@fn putStr
putStr :: String -> IO ()
alias: putStrLn

Writes a string to standard output. `putStrLn` adds a newline.

Output goes through the buffer of [[stdout]]. When it is line-buffered or
block-buffered, text written with `putStr` and no newline may not appear
until you call [[hFlush]], which matters for prompts.

```haskell
>>> putStr "no newline" >> putStrLn "!"
no newline!
>>> putStrLn "line one\nline two"
line one
line two
>>> mapM_ putStrLn ["a", "b"]
a
b
```

see: hPutStr, print, hFlush

@fn putChar
putChar :: Char -> IO ()

Writes a character to standard output.

```haskell
>>> putChar 'x' >> putChar '\n'
x
```

see: putStr, hPutChar

@fn print
print :: Show a => a -> IO ()

Writes the `show` of a value to standard output, followed by a newline.

`print x` is `putStrLn (show x)`. Because it uses `show`, strings are printed
with quotes and escapes.

```haskell
>>> print 42
42
>>> print "text"
"text"
>>> print (Just [1, 2])
Just [1,2]
```

see: putStrLn, hPrint

## Standard input

@fn getLine
getLine :: IO String

Reads a line from standard input, without the newline.

At the end of input it throws an error that satisfies
[[system-io-error:isEOFError]], so check [[isEOF]] first when the input may end.
A carriage return before the newline is kept unless the newline mode of
`stdin` translates it.

```haskell no-test
main :: IO ()
main = do
  putStr "Name: "
  hFlush stdout
  name <- getLine
  putStrLn ("Hello, " ++ name)
```

```haskell
>>> :t getLine
getLine :: IO String
```

The examples for standard input are not run, because the test runner feeds
GHCi through its standard input.

see: hGetLine, isEOF, readLn

@fn getChar
getChar :: IO Char

Reads one character from standard input.

When `stdin` is a terminal, input usually arrives a line at a time, because
the terminal itself buffers it. Set [[hSetBuffering]] `stdin NoBuffering` to
receive characters as they are typed. It throws an EOF error at the end of
input.

```haskell no-test
main :: IO ()
main = do
  hSetBuffering stdin NoBuffering
  c <- getChar
  putStrLn ("\nYou pressed " ++ show c)
```

```haskell
>>> :t getChar
getChar :: IO Char
```

see: hGetChar

@fn getContents
getContents :: IO String
alias: getContents'

Returns all of standard input as a string. `getContents` reads it lazily and `getContents'` reads it all at once.

The lazy version lets a filter program process its input as it arrives, and
it puts `stdin` in a semi-closed state, so further reads from `stdin` fail.
See the section on lazy input above.

```haskell no-test
main :: IO ()
main = do
  input <- getContents
  mapM_ (putStrLn . reverse) (lines input)
```

```haskell
>>> :t getContents'
getContents' :: IO String
```

see: interact, hGetContents

@fn interact
interact :: (String -> String) -> IO ()

Passes all of standard input through a function and writes the result to standard output.

Input is read lazily, so output can appear while input is still being read,
which makes simple line-by-line filters interactive.

```haskell no-test
main :: IO ()
main = interact (unlines . map (show . length) . lines)
```

```haskell
>>> :t interact
interact :: (String -> String) -> IO ()
```

see: getContents

@fn readLn
readLn :: Read a => IO a

Reads a line from standard input and parses it with `read`.

It throws a user error if the line does not parse. The type of the result is
usually fixed by how it is used or by an annotation.

```haskell no-test
main :: IO ()
main = do
  n <- readLn :: IO Int
  print (n * 2)
```

```haskell
>>> :t readLn @Int
readLn @Int :: IO Int
```

see: readIO, getLine, text-read:readMaybe

@fn readIO
readIO :: Read a => String -> IO a

Parses a string with `read` and throws a user error in `IO` if it does not parse.

Unlike `read`, which calls `error` from pure code, `readIO` throws an
`IOError` when the action runs, which is easier to catch. For parsing without
exceptions, use `readMaybe` from [[text-read:]].

```haskell
>>> readIO "42" :: IO Int
42
>>> readIO "forty" :: IO Int
*** Exception: user error (Prelude.readIO: no parse)
>>> readIO "4 2" :: IO Int
*** Exception: user error (Prelude.readIO: no parse)
```

see: readLn, text-read:readMaybe

@fn isEOF
isEOF :: IO Bool

Returns `True` if there is no more input on standard input.

`isEOF` is `hIsEOF stdin`. When standard input is a terminal, it blocks until
the user types something or ends the input.

```haskell no-test
loop :: IO ()
loop = do
  eof <- isEOF
  if eof then pure () else getLine >>= putStrLn >> loop
```

```haskell
>>> :t isEOF
isEOF :: IO Bool
```

see: hIsEOF, getLine

## Whole files

@fn readFile
readFile :: FilePath -> IO String
alias: readFile'

Returns the contents of a file as a string. `readFile` reads lazily and `readFile'` reads the whole file at once.

The file is decoded with [[localeEncoding]]. `readFile` keeps the file open
until the string has been consumed to the end, so writing to the same file
in the meantime fails because the file is locked. In the example below, the
write succeeds only after `length` has read the whole string. `readFile'` reads and
closes the file before it returns, and avoids that problem.

```haskell
>>> writeFile "/tmp/hsdocs-system-io-rf" "abc"
>>> readFile "/tmp/hsdocs-system-io-rf"
"abc"
>>> s <- readFile "/tmp/hsdocs-system-io-rf"
>>> writeFile "/tmp/hsdocs-system-io-rf" (s ++ "d")
*** Exception: /tmp/hsdocs-system-io-rf: withFile: resource busy (file is locked)
>>> length s
3
>>> s' <- readFile' "/tmp/hsdocs-system-io-rf"
>>> writeFile "/tmp/hsdocs-system-io-rf" (s' ++ "d")
>>> readFile "/tmp/hsdocs-system-io-rf"
"abcd"
```

see: writeFile, hGetContents, withFile

@fn writeFile
writeFile :: FilePath -> String -> IO ()

Writes a string to a file, replacing its contents and creating it if it does not exist.

The string is encoded with [[localeEncoding]]. The file is opened in
`WriteMode`, so it is truncated before writing begins.

```haskell
>>> writeFile "/tmp/hsdocs-system-io-wf" "one\ntwo\n"
>>> readFile "/tmp/hsdocs-system-io-wf"
"one\ntwo\n"
>>> writeFile "/tmp/hsdocs-system-io-wf" ""
>>> readFile "/tmp/hsdocs-system-io-wf"
""
```

see: appendFile, readFile

@fn appendFile
appendFile :: FilePath -> String -> IO ()

Writes a string to the end of a file, creating the file if it does not exist.

```haskell
>>> writeFile "/tmp/hsdocs-system-io-af" "log:"
>>> appendFile "/tmp/hsdocs-system-io-af" " start"
>>> appendFile "/tmp/hsdocs-system-io-af" " stop"
>>> readFile "/tmp/hsdocs-system-io-af"
"log: start stop"
```

see: writeFile

## Opening and closing

@fn withFile
withFile :: FilePath -> IOMode -> (Handle -> IO r) -> IO r
alias: withBinaryFile

Opens a file, passes the handle to a function, and closes the handle when the function returns or throws.

This is the usual way to work with a handle, because the handle cannot leak.
`withBinaryFile` opens the file in binary mode, like [[openBinaryFile]].

Results computed lazily from the handle, such as the string from
[[hGetContents]], must be consumed before the function returns, because the
handle is closed afterwards. Since GHC 9.6, errors raised inside the
function name `withFile` as their location.

```haskell
>>> withFile "/tmp/hsdocs-system-io-wf" WriteMode (\h -> hPutStrLn h "hi")
>>> withFile "/tmp/hsdocs-system-io-wf" ReadMode hGetLine
"hi"
>>> withFile "/tmp/hsdocs-system-io-wf" ReadMode hGetContents >>= putStr
*** Exception: /tmp/hsdocs-system-io-wf: hGetContents: illegal operation (delayed read on closed handle)
>>> withFile "/tmp/hsdocs-system-io-wf" ReadMode hGetContents' >>= putStr
hi
```

see: openFile, control-exception:bracket

@fn openFile
openFile :: FilePath -> IOMode -> IO Handle
alias: openBinaryFile

Opens a file and returns a handle to it. `openBinaryFile` opens it in binary mode.

The handle uses [[localeEncoding]] and native newline translation, and
block buffering. A binary handle has no encoding and no newline
translation, so each `Char` written is one byte (characters above `'\255'`
are truncated) and each byte read is one `Char`.

You have to close the handle with [[hClose]]. Prefer [[withFile]], which
closes it even when an exception is thrown. Opening a missing file for
reading throws a "does not exist" error.

```haskell
>>> h <- openFile "/tmp/hsdocs-system-io-intro" ReadMode
>>> hGetLine h
"first"
>>> hClose h
>>> openFile "/tmp/hsdocs-system-io-missing/x" ReadMode
*** Exception: /tmp/hsdocs-system-io-missing/x: openFile: does not exist (No such file or directory)
>>> writeFile "/tmp/hsdocs-system-io-utf" "λ"
>>> withBinaryFile "/tmp/hsdocs-system-io-utf" ReadMode hGetContents'
"\206\187"
```

see: withFile, hClose, IOMode

@fn hClose
hClose :: Handle -> IO ()

Flushes and closes a handle.

Any buffered output is written first. Closing a handle that is already
closed does nothing. Operations on a closed handle throw an "illegal
operation" error. A lazily read string from [[hGetContents]] cannot be read
further after the handle is closed.

```haskell
>>> h <- openFile "/tmp/hsdocs-system-io-intro" ReadMode
>>> hClose h
>>> hClose h
>>> hGetLine h
*** Exception: /tmp/hsdocs-system-io-intro: hGetLine: illegal operation (handle is closed)
```

see: withFile, hIsClosed

## Reading from handles

@fn hGetLine
hGetLine :: Handle -> IO String

Reads a line from a handle, without the newline.

It throws an EOF error if the handle is at the end of input. A final line
without a trailing newline is still returned.

```haskell
>>> writeFile "/tmp/hsdocs-system-io-gl" "a\nb"
>>> h <- openFile "/tmp/hsdocs-system-io-gl" ReadMode
>>> hGetLine h
"a"
>>> hGetLine h
"b"
>>> hGetLine h
*** Exception: /tmp/hsdocs-system-io-gl: hGetLine: end of file
>>> hClose h
```

see: getLine, hIsEOF

@fn hGetChar
hGetChar :: Handle -> IO Char

Reads one character from a handle.

It throws an EOF error at the end of input.

```haskell
>>> h <- openFile "/tmp/hsdocs-system-io-gl" ReadMode
>>> hGetChar h
'a'
>>> hGetChar h
'\n'
>>> hClose h
```

see: hLookAhead, getChar

@fn hLookAhead
hLookAhead :: Handle -> IO Char

Returns the next character from a handle without consuming it.

It blocks until a character is available and throws an EOF error at the end
of input.

```haskell
>>> h <- openFile "/tmp/hsdocs-system-io-gl" ReadMode
>>> hLookAhead h
'a'
>>> hGetChar h
'a'
>>> hClose h
```

see: hGetChar

@fn hGetContents
hGetContents :: Handle -> IO String
alias: hGetContents'

Returns the rest of a handle's input as a string. `hGetContents` reads lazily and `hGetContents'` reads it all at once.

The lazy version puts the handle in a semi-closed state, in which other
operations on it fail, and closes it when the string has been fully read.
Closing the handle earlier cuts the string short, and reading the rest then
throws. `hGetContents'` reads everything and closes the handle before it
returns.

```haskell
>>> h <- openFile "/tmp/hsdocs-system-io-gl" ReadMode
>>> hGetContents h
"a\nb"
>>> hIsClosed h
True
>>> h2 <- openFile "/tmp/hsdocs-system-io-gl" ReadMode
>>> s <- hGetContents h2
>>> hClose h2
>>> length s
*** Exception: /tmp/hsdocs-system-io-gl: hGetContents: illegal operation (delayed read on closed handle)
```

see: readFile, getContents

@fn hIsEOF
hIsEOF :: Handle -> IO Bool

Returns `True` if there is no more input on a handle.

On a terminal or pipe it blocks until input is available or the stream ends.

```haskell
>>> h <- openFile "/tmp/hsdocs-system-io-gl" ReadMode
>>> hIsEOF h
False
>>> hGetLine h >> hGetLine h
"b"
>>> hIsEOF h
True
>>> hClose h
```

see: isEOF, hReady

@fn hReady
hReady :: Handle -> IO Bool

Returns `True` if input is available on a handle without blocking.

It throws an EOF error if the handle is at the end of input. `hReady h` is
`hWaitForInput h 0`.

```haskell
>>> h <- openFile "/tmp/hsdocs-system-io-gl" ReadMode
>>> hReady h
True
>>> hGetContents' h
"a\nb"
```

see: hWaitForInput

@fn hWaitForInput
hWaitForInput :: Handle -> Int -> IO Bool

Waits up to the given number of milliseconds for input on a handle and returns `True` if input arrived.

A negative timeout waits indefinitely. It throws an EOF error if the handle
is at the end of input.

```haskell
>>> h <- openFile "/tmp/hsdocs-system-io-gl" ReadMode
>>> hWaitForInput h 100
True
>>> _ <- hGetContents' h
>>> h2 <- openFile "/tmp/hsdocs-system-io-gl" ReadMode
>>> hGetLine h2 >> hGetLine h2
"b"
>>> hWaitForInput h2 0
*** Exception: /tmp/hsdocs-system-io-gl: hWaitForInput: end of file
>>> hClose h2
```

see: hReady, system-timeout:timeout

## Writing to handles

@fn hPutStr
hPutStr :: Handle -> String -> IO ()
alias: hPutStrLn

Writes a string to a handle. `hPutStrLn` adds a newline.

The text is encoded with the handle's encoding and newline mode, and it goes
through the handle's buffer.

```haskell
>>> hPutStrLn stderr "warning: low disk space"
warning: low disk space
>>> withFile "/tmp/hsdocs-system-io-ps" WriteMode (\h -> hPutStr h "a" >> hPutStrLn h "b")
>>> readFile "/tmp/hsdocs-system-io-ps"
"ab\n"
```

see: putStr, hFlush

@fn hPutChar
hPutChar :: Handle -> Char -> IO ()

Writes a character to a handle.

```haskell
>>> hPutChar stdout 'c' >> hPutChar stdout '\n'
c
```

see: hPutStr

@fn hPrint
hPrint :: Show a => Handle -> a -> IO ()

Writes the `show` of a value to a handle, followed by a newline.

```haskell
>>> hPrint stdout (Just 3)
Just 3
>>> withFile "/tmp/hsdocs-system-io-ps" WriteMode (\h -> hPrint h [1, 2])
>>> readFile "/tmp/hsdocs-system-io-ps"
"[1,2]\n"
```

see: print

## Buffering

@type BufferMode
data BufferMode = NoBuffering | LineBuffering | BlockBuffering (Maybe Int)
alias: NoBuffering, LineBuffering, BlockBuffering

Selects how a handle buffers its input and output.

- `NoBuffering` reads and writes each character as it is requested.
- `LineBuffering` writes output when a newline is written or the buffer is
  full. On input from a terminal it lets the terminal deliver whole lines.
- `BlockBuffering size` writes output when the buffer is full. `Nothing`
  uses an implementation-defined size.

Output in any mode is also written by [[hFlush]] and [[hClose]].

```haskell
>>> withFile "/tmp/hsdocs-system-io-intro" ReadMode hGetBuffering
BlockBuffering Nothing
>>> LineBuffering == LineBuffering
True
```

see: hSetBuffering

@fn hSetBuffering
hSetBuffering :: Handle -> BufferMode -> IO ()

Sets the buffering mode of a handle.

A common use is turning off buffering of `stdout` in a program with
prompts, or setting `stdout` to `LineBuffering` when it is redirected and
output should appear line by line. Changing the mode flushes any pending
output.

```haskell
>>> withFile "/tmp/hsdocs-system-io-intro" ReadMode (\h -> hSetBuffering h LineBuffering >> hGetBuffering h)
LineBuffering
```

see: hGetBuffering, hFlush

@fn hGetBuffering
hGetBuffering :: Handle -> IO BufferMode

Returns the buffering mode of a handle.

```haskell
>>> hGetBuffering stdout
NoBuffering
```

GHCi sets `stdout` to `NoBuffering`. A compiled program starts with
`LineBuffering` on a terminal and `BlockBuffering` otherwise.

see: hSetBuffering

@fn hFlush
hFlush :: Handle -> IO ()

Writes any buffered output on a handle to the underlying file or device.

Call it after writing a prompt without a newline, so the prompt is visible
before the program waits for input.

```haskell
>>> putStr "> " >> hFlush stdout >> putStrLn "ok"
> ok
```

see: hSetBuffering, hClose

## Position and size

@fn hFileSize
hFileSize :: Handle -> IO Integer

Returns the size of a file in bytes.

It throws for handles that are not files, such as pipes and terminals.

```haskell
>>> writeFile "/tmp/hsdocs-system-io-sz" "λ€"
>>> withFile "/tmp/hsdocs-system-io-sz" ReadMode hFileSize
5
```

see: hSetFileSize

@fn hSetFileSize
hSetFileSize :: Handle -> Integer -> IO ()

Truncates or extends a file to the given size in bytes.

The handle must be open for writing. Extending a file fills it with zero
bytes.

```haskell
>>> writeFile "/tmp/hsdocs-system-io-sz" "hello"
>>> withFile "/tmp/hsdocs-system-io-sz" ReadWriteMode (\h -> hSetFileSize h 2)
>>> readFile "/tmp/hsdocs-system-io-sz"
"he"
```

see: hFileSize

@fn hTell
hTell :: Handle -> IO Integer

Returns the current position of a seekable handle as a byte offset from the start of the file.

```haskell
>>> withFile "/tmp/hsdocs-system-io-gl" ReadMode (\h -> hGetLine h >> hTell h)
2
```

see: hSeek, hGetPosn

@fn hSeek
hSeek :: Handle -> SeekMode -> Integer -> IO ()

Moves the position of a seekable handle by a byte offset.

The offset is in bytes, so on a text handle with a multi-byte encoding a
seek can land in the middle of a character. Seeking discards buffered input
and flushes buffered output. It throws on handles that are not seekable,
such as pipes, and on handles in `AppendMode`.

```haskell
>>> writeFile "/tmp/hsdocs-system-io-sk" "0123456789"
>>> withFile "/tmp/hsdocs-system-io-sk" ReadMode (\h -> hSeek h AbsoluteSeek 4 >> hGetChar h)
'4'
>>> withFile "/tmp/hsdocs-system-io-sk" ReadMode (\h -> hSeek h SeekFromEnd (-2) >> hGetContents' h)
"89"
```

see: SeekMode, hTell, hIsSeekable

@type SeekMode
data SeekMode = AbsoluteSeek | RelativeSeek | SeekFromEnd
alias: AbsoluteSeek, RelativeSeek, SeekFromEnd

Selects what the offset given to [[hSeek]] is relative to.

`AbsoluteSeek` counts from the start of the file, `RelativeSeek` from the
current position and `SeekFromEnd` from the end of the file.

```haskell
>>> withFile "/tmp/hsdocs-system-io-sk" ReadMode (\h -> hSeek h AbsoluteSeek 1 >> hSeek h RelativeSeek 3 >> hTell h)
4
```

see: hSeek

@type HandlePosn
data HandlePosn

Records a position in a handle, which can be restored later with `hSetPosn`.

```haskell
>>> h <- openFile "/tmp/hsdocs-system-io-sk" ReadMode
>>> hGetChar h >> hGetPosn h
{handle: /tmp/hsdocs-system-io-sk} at position 1
>>> hClose h
```

see: hGetPosn, hSetPosn

@fn hGetPosn
hGetPosn :: Handle -> IO HandlePosn
alias: hSetPosn

Returns the current position of a handle. `hSetPosn` moves the handle back to a saved position.

A `HandlePosn` remembers its handle, so `hSetPosn` takes only the position.
Both require a seekable handle.

```haskell
>>> h <- openFile "/tmp/hsdocs-system-io-sk" ReadMode
>>> p <- hGetPosn h
>>> hGetLine h
"0123456789"
>>> hSetPosn p
>>> hGetChar h
'0'
>>> hClose h
```

see: hTell, hSeek

## Handle properties

@fn hIsOpen
hIsOpen :: Handle -> IO Bool
alias: hIsClosed

Returns `True` if the handle is open. `hIsClosed` returns `True` if it is closed.

A handle in the semi-closed state left by [[hGetContents]] is neither open nor
closed until the lazy string has been read to the end.

```haskell
>>> h <- openFile "/tmp/hsdocs-system-io-sk" ReadMode
>>> hIsOpen h
True
>>> hClose h
>>> (,) <$> hIsOpen h <*> hIsClosed h
(False,True)
```

see: hClose

@fn hIsReadable
hIsReadable :: Handle -> IO Bool
alias: hIsWritable

Returns `True` if the handle can be read from. `hIsWritable` returns `True` if it can be written to.

Both throw if the handle is closed.

```haskell
>>> hIsReadable stdin
True
>>> hIsWritable stdin
False
>>> withFile "/tmp/hsdocs-system-io-sk" AppendMode hIsWritable
True
```

see: IOMode

@fn hIsSeekable
hIsSeekable :: Handle -> IO Bool

Returns `True` if [[hSeek]] and [[hTell]] can be used on the handle.

Regular files open in a mode other than `AppendMode` are seekable. Pipes,
sockets and terminals are not.

```haskell
>>> withFile "/tmp/hsdocs-system-io-sk" ReadMode hIsSeekable
True
>>> withFile "/tmp/hsdocs-system-io-sk" AppendMode hIsSeekable
False
```

see: hSeek

@fn hIsTerminalDevice
hIsTerminalDevice :: Handle -> IO Bool

Returns `True` if the handle is connected to a terminal.

Use it to decide whether to print colours or progress bars, which should not
go into a file or pipe.

```haskell
>>> withFile "/tmp/hsdocs-system-io-sk" ReadMode hIsTerminalDevice
False
```

see: hSetEcho

@fn hSetEcho
hSetEcho :: Handle -> Bool -> IO ()
alias: hGetEcho

Turns terminal echo on or off for a handle. `hGetEcho` returns the current setting.

Turning echo off on `stdin` hides what the user types, which is how a
program reads a password. On a handle that is not a terminal, `hSetEcho`
does nothing and `hGetEcho` returns `False`.

```haskell no-test
getPassword :: IO String
getPassword = do
  old <- hGetEcho stdin
  hSetEcho stdin False
  pw <- getLine
  hSetEcho stdin old
  pure pw
```

```haskell
>>> withFile "/tmp/hsdocs-system-io-sk" ReadMode hGetEcho
False
```

see: hIsTerminalDevice

@fn hShow
hShow :: Handle -> IO String

Returns a description of a handle's internal state, for debugging.

The format is not specified and may change between versions of `base`.

```haskell
>>> d <- withFile "/tmp/hsdocs-system-io-sk" ReadMode hShow
>>> takeWhile (/= ',') d
"{loc=/tmp/hsdocs-system-io-sk"
```

see: Handle

## Text encodings

@type TextEncoding
data TextEncoding

Describes how characters are converted to and from bytes on a handle.

Each text handle has an encoding, set with [[hSetEncoding]]. Decoding
invalid input throws an error unless the encoding was created with an error
handling suffix through [[mkTextEncoding]]. The `Show` instance prints the
encoding's name.

```haskell
>>> utf8
UTF-8
>>> withFile "/tmp/hsdocs-system-io-sk" ReadMode hGetEncoding
Just UTF-8
```

see: hSetEncoding, mkTextEncoding

@fn hSetEncoding
hSetEncoding :: Handle -> TextEncoding -> IO ()
alias: hGetEncoding

Sets the text encoding of a handle. `hGetEncoding` returns it, or `Nothing` for a binary handle.

New handles use [[localeEncoding]], which depends on the environment of the
process. A program that must read UTF-8 regardless of the locale should set
it explicitly, including on `stdin` and `stdout`.

```haskell
>>> writeFile "/tmp/hsdocs-system-io-enc" "λ€"
>>> withFile "/tmp/hsdocs-system-io-enc" ReadMode (\h -> hSetEncoding h latin1 >> hGetContents' h)
"\206\187\226\130\172"
>>> withFile "/tmp/hsdocs-system-io-enc" ReadMode (\h -> hSetEncoding h utf8 >> hGetContents' h)
"\955\8364"
>>> withBinaryFile "/tmp/hsdocs-system-io-enc" ReadMode hGetEncoding
Nothing
```

see: TextEncoding, hSetBinaryMode

@fn hSetBinaryMode
hSetBinaryMode :: Handle -> Bool -> IO ()

Switches a handle between binary mode and text mode.

`True` removes the encoding and newline translation, which makes the handle
behave as if it had been opened with [[openBinaryFile]]. `False` restores
[[localeEncoding]] and the native newline mode.

```haskell
>>> withFile "/tmp/hsdocs-system-io-enc" ReadMode (\h -> hSetBinaryMode h True >> hGetEncoding h)
Nothing
```

see: hSetEncoding, openBinaryFile

@value utf8
utf8 :: TextEncoding
alias: utf8_bom, utf16, utf16le, utf16be, utf32, utf32le, utf32be, latin1, char8

The built-in text encodings for Unicode and single-byte text.

| encoding | `show` | notes |
|---|---|---|
| `utf8` | UTF-8 | |
| `utf8_bom` | UTF-8BOM | skips a byte order mark on input and writes one on output |
| `utf16`, `utf32` | UTF-16, UTF-32 | detects the byte order from a mark on input, writes big-endian with a mark |
| `utf16le`, `utf16be` | UTF16-LE, UTF-16BE | fixed byte order, no mark |
| `utf32le`, `utf32be` | UTF-32LE, UTF-32BE | fixed byte order, no mark |
| `latin1` | ISO-8859-1 | code points above 255 cause an error on output |
| `char8` | ISO-8859-1 | like `latin1`, but truncates code points above 255 to 8 bits |

They all throw an error on input that is invalid for the encoding. Use
[[mkTextEncoding]] to get one that replaces or skips invalid input.

```haskell
>>> [utf8, utf8_bom, utf16be, utf16le, latin1]
[UTF-8,UTF-8BOM,UTF-16BE,UTF16-LE,ISO-8859-1]
>>> char8
ISO-8859-1
```

see: mkTextEncoding, hSetEncoding

@value localeEncoding
localeEncoding :: TextEncoding

The encoding taken from the process locale, used by default for new handles and for the standard streams.

On Unix it comes from the `LANG` and `LC_*` environment variables, and on
Windows from the console code page. When the locale is `C` or unset, the
result is often ASCII, and writing non-ASCII text then fails, which is a
common surprise in containers and CI systems.

```haskell
>>> localeEncoding
UTF-8
```

The output above depends on the locale of the machine that runs it.

see: hSetEncoding

@fn mkTextEncoding
mkTextEncoding :: String -> IO TextEncoding

Looks up a text encoding by name, optionally with an error handling suffix.

Names such as `"UTF-8"`, `"UTF-16LE"` and `"ISO-8859-1"` are always
available, and others come from the system's `iconv` library. The suffixes
change what happens on invalid input or unencodable output:

- `//IGNORE` drops the offending bytes or characters.
- `//TRANSLIT` replaces them with similar characters where possible.
- `//ROUNDTRIP` decodes invalid bytes to private code points so that writing
  the string back produces the original bytes.

An unknown name throws a "does not exist" error.

```haskell
>>> mkTextEncoding "UTF-8//IGNORE"
UTF-8
>>> mkTextEncoding "bogus"
*** Exception: mkTextEncoding: does not exist (unknown encoding:bogus)
>>> withBinaryFile "/tmp/hsdocs-system-io-bad" WriteMode (\h -> hPutStr h "a\255b")
>>> e <- mkTextEncoding "UTF-8//IGNORE"
>>> withFile "/tmp/hsdocs-system-io-bad" ReadMode (\h -> hSetEncoding h e >> hGetContents' h)
"ab"
```

see: TextEncoding

## Newlines

@type Newline
data Newline = LF | CRLF
alias: LF, CRLF

Represents a line ending convention, either `"\n"` or `"\r\n"`.

```haskell
>>> [LF, CRLF]
[LF,CRLF]
>>> nativeNewline
LF
```

see: NewlineMode, nativeNewline

@type NewlineMode
data NewlineMode = NewlineMode {inputNL :: Newline, outputNL :: Newline}
alias: inputNL, outputNL

Describes how a text handle translates line endings on input and output.

With `inputNL = CRLF`, the sequence `"\r\n"` in the input is read as `'\n'`,
and a lone `'\r'` is kept. With `outputNL = CRLF`, each `'\n'` written becomes
`"\r\n"`. `LF` means no translation in that direction.

```haskell
>>> NewlineMode { inputNL = CRLF, outputNL = LF }
NewlineMode {inputNL = CRLF, outputNL = LF}
>>> outputNL nativeNewlineMode
LF
```

see: hSetNewlineMode, universalNewlineMode

@fn hSetNewlineMode
hSetNewlineMode :: Handle -> NewlineMode -> IO ()

Sets the newline translation of a handle.

Binary handles never translate newlines, and this setting has no effect on
them.

```haskell
>>> withFile "/tmp/hsdocs-system-io-nl" WriteMode (\h -> hSetNewlineMode h (NewlineMode LF CRLF) >> hPutStr h "a\nb\n")
>>> withBinaryFile "/tmp/hsdocs-system-io-nl" ReadMode hGetContents'
"a\r\nb\r\n"
>>> withFile "/tmp/hsdocs-system-io-nl" ReadMode (\h -> hSetNewlineMode h universalNewlineMode >> hGetContents' h)
"a\nb\n"
```

see: NewlineMode

@value nativeNewline
nativeNewline :: Newline

The line ending of the platform, `CRLF` on Windows and `LF` everywhere else.

```haskell
>>> nativeNewline
LF
```

see: nativeNewlineMode

@value universalNewlineMode
universalNewlineMode :: NewlineMode
alias: nativeNewlineMode, noNewlineTranslation

The predefined newline modes. `universalNewlineMode` reads both conventions, `nativeNewlineMode` uses the platform's, and `noNewlineTranslation` does nothing.

- `universalNewlineMode` has `inputNL = CRLF` and `outputNL = nativeNewline`,
  so it reads files written on any platform.
- `nativeNewlineMode` uses `nativeNewline` in both directions. It is the
  default for text handles, so on Windows text handles translate `"\r\n"`.
- `noNewlineTranslation` uses `LF` in both directions.

```haskell
>>> universalNewlineMode
NewlineMode {inputNL = CRLF, outputNL = LF}
>>> noNewlineTranslation
NewlineMode {inputNL = LF, outputNL = LF}
>>> nativeNewlineMode
NewlineMode {inputNL = LF, outputNL = LF}
```

see: hSetNewlineMode

## Temporary files

@fn openTempFile
openTempFile :: FilePath -> String -> IO (FilePath, Handle)
alias: openBinaryTempFile

Creates and opens a new file with a unique name in a directory, and returns its path and a handle open for reading and writing.

The second argument is a template such as `"report.txt"`. A random string is
inserted before the extension, so the result looks like
`/tmp/report12345-0.txt`. The template must not contain a path separator.
The file is created with permissions 0600 on Unix, so only the owner can
read it.

> **Warning:** In base 4.18 the handle returned by `openBinaryTempFile` still
> has the locale encoding, despite the name. Call `hSetBinaryMode h True` on
> it before writing binary data.

The file is not removed automatically. Close the handle and delete the file
when you are done, for example with `removeFile` from [[system-directory:]].

```haskell
import Data.List (isPrefixOf, isSuffixOf)
import System.Directory (removeFile)

>>> (path, h) <- openTempFile "/tmp" "hsdocs-system-io-tmp.txt"
>>> ("/tmp/hsdocs-system-io-tmp" `isPrefixOf` path, ".txt" `isSuffixOf` path)
(True,True)
>>> hPutStr h "scratch" >> hClose h
>>> readFile path
"scratch"
>>> removeFile path
>>> openTempFile "/tmp" "a/b"
*** Exception: user error (openTempFile': Template string must not contain path separator characters: a/b)
```

see: openTempFileWithDefaultPermissions

@fn openTempFileWithDefaultPermissions
openTempFileWithDefaultPermissions :: FilePath -> String -> IO (FilePath, Handle)
alias: openBinaryTempFileWithDefaultPermissions

Creates a temporary file like `openTempFile`, but with the default permissions for new files.

On Unix the file gets mode 0666 minus the process umask, so other users may
be able to read it. Use it for files that are later renamed into place and
should look like ordinary files. The binary variant has the same encoding
problem as `openBinaryTempFile`, which the example shows.

```haskell
import System.Directory (removeFile)

>>> (path, h) <- openBinaryTempFileWithDefaultPermissions "/tmp" "hsdocs-system-io-tmp.bin"
>>> hGetEncoding h
Just UTF-8
>>> hSetBinaryMode h True
>>> hGetEncoding h
Nothing
>>> hClose h >> removeFile path
```

see: openTempFile

## Binary buffers

These functions move raw bytes between a handle and memory pointed to by a
`Ptr`, bypassing the text encoding. They are the building blocks of the
`bytestring` I/O functions and are rarely needed directly. The examples use
`allocaBytes`, `peekArray` and `withArray` from `Foreign`.

@fn hGetBuf
hGetBuf :: Handle -> Ptr a -> Int -> IO Int

Reads up to the given number of bytes into a buffer and returns the number read.

It blocks until the requested number of bytes has been read or the end of
input is reached, so a result smaller than requested means end of file. It
returns 0 at end of file.

```haskell
import Foreign

>>> writeFile "/tmp/hsdocs-system-io-buf" "λ€"
>>> withBinaryFile "/tmp/hsdocs-system-io-buf" ReadMode (\h -> allocaBytes 10 (\p -> do { n <- hGetBuf h p 10; bs <- peekArray n (p :: Ptr Word8); pure (n, bs) }))
(5,[206,187,226,130,172])
```

see: hGetBufSome, hPutBuf

@fn hGetBufSome
hGetBufSome :: Handle -> Ptr a -> Int -> IO Int

Reads at least one byte into a buffer, up to the given number, blocking only until some input is available.

It returns 0 only at end of file. Use it to read from pipes and sockets,
where waiting for a full buffer could block forever.

```haskell
import Foreign

>>> withBinaryFile "/tmp/hsdocs-system-io-buf" ReadMode (\h -> allocaBytes 10 (\p -> hGetBufSome h p 10))
5
```

see: hGetBuf, hGetBufNonBlocking

@fn hGetBufNonBlocking
hGetBufNonBlocking :: Handle -> Ptr a -> Int -> IO Int

Reads the bytes that are available into a buffer without blocking, and returns how many were read.

It may return 0 when no input is available yet, so 0 does not mean end of
file. On Windows it behaves like [[hGetBuf]] and blocks.

```haskell
import Foreign

>>> withBinaryFile "/tmp/hsdocs-system-io-buf" ReadMode (\h -> allocaBytes 10 (\p -> hGetBufNonBlocking h p 10))
5
```

see: hGetBufSome

@fn hPutBuf
hPutBuf :: Handle -> Ptr a -> Int -> IO ()

Writes the given number of bytes from a buffer to a handle.

```haskell
import Foreign

>>> withBinaryFile "/tmp/hsdocs-system-io-buf" WriteMode (\h -> withArray [104, 105 :: Word8] (\p -> hPutBuf h p 2))
>>> readFile "/tmp/hsdocs-system-io-buf"
"hi"
```

see: hPutBufNonBlocking, hGetBuf

@fn hPutBufNonBlocking
hPutBufNonBlocking :: Handle -> Ptr a -> Int -> IO Int

Writes as many bytes from a buffer as possible without blocking and returns how many were written.

```haskell
import Foreign

>>> withBinaryFile "/tmp/hsdocs-system-io-buf" AppendMode (\h -> withArray [33 :: Word8] (\p -> hPutBufNonBlocking h p 1))
1
>>> readFile "/tmp/hsdocs-system-io-buf"
"hi!"
```

see: hPutBuf

## Recursive IO

@fn fixIO
fixIO :: (a -> IO a) -> IO a

Runs an action that receives its own eventual result as an argument.

This is the `MonadFix` instance of `IO` and supports `mdo` and `rec` in `IO`.
The function must not force its argument before the action finishes, or
`fixIO` throws an exception.

```haskell
>>> xs <- fixIO (\ys -> pure (1 : map (* 2) ys))
>>> take 4 xs
[1,2,4,8]
>>> fixIO (\x -> pure (x + 1 :: Int))
*** Exception: <<loop>>
```

see: control-monad-st:fixST

## Cleanup

The examples on this page create files under `/tmp/hsdocs-system-io-*`.
The following block removes them.

```haskell
import System.Directory (removeFile)

>>> mapM_ (removeFile . ("/tmp/hsdocs-system-io-" ++)) ["intro", "mode", "rf", "wf", "af", "utf", "gl", "ps", "sz", "sk", "enc", "bad", "nl", "buf"]
```
