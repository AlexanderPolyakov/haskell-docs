---
title: System.Process
summary: Running external programs and shell commands, with their input, output and exit codes.
group: System
order: 12
module: System.Process
package: process
imports: import System.Process; import System.Exit; import System.IO
links: system-io, system-exit
---

`System.Process` starts operating system processes, talks to them through
pipes, and waits for them to exit. It comes from the `process` package, which
ships with GHC, so it is available without installing anything. Most code
imports the module unqualified.

```haskell
>>> readProcess "echo" ["hello", "world"] ""
"hello world\n"
>>> readProcessWithExitCode "sh" ["-c", "echo out; echo err >&2; exit 3"] ""
(ExitFailure 3,"out\n","err\n")
```

The module has functions at three levels.

- [[readProcess]], [[callProcess]] and their relatives run a program to
  completion and return its output or exit code. They cover most uses.
- [[spawnProcess]] and [[spawnCommand]] start a process in the background and
  return a [[ProcessHandle]] for [[waitForProcess]] and [[terminateProcess]].
- [[createProcess]] takes a [[CreateProcess]] record that controls every
  detail of the child, such as its working directory, environment and
  standard streams. Build the record with [[proc]] or [[shell]] and change
  fields with record update syntax.

Most functions exist in a version that takes a program and an argument list
and a version that takes a shell command line. The program form passes each argument to
the program unchanged, with no word splitting or quoting, and searches `PATH`
for the program. The command form runs the string with `/bin/sh -c` on POSIX
systems and `cmd.exe` on Windows, so it understands pipes and redirection but
needs careful quoting of untrusted input. In most cases the program form is the
safer choice.

The exit code is an `ExitCode` from [[system-exit:]]. Functions that return
output strings read the whole output strictly and decode it with the locale's
text encoding. A program that cannot be started causes an `IOError`, and the
functions that expect success throw an `IOError` for a non-zero exit code as
well.

```haskell
>>> readProcess "sh" ["-c", "exit 2"] ""
*** Exception: readCreateProcess: sh "-c" "exit 2" (exit 2): failed
>>> readProcess "no-such-program-hsdocs" [] ""
*** Exception: no-such-program-hsdocs: readCreateProcess: posix_spawnp: does not exist (No such file or directory)
```

## Running a process to completion

@fn readProcess
readProcess :: FilePath -> [String] -> String -> IO String

Runs a program with arguments and standard input, and returns its standard output.

The third argument is written to the child's standard input, which is then
closed. The child's standard error is inherited from the parent. The function
reads all of the output, waits for the process to exit and throws an
`IOError` if the exit code is not `ExitSuccess`. Use
[[readProcessWithExitCode]] if you need the exit code or standard error.

```haskell
>>> readProcess "tr" ["a-z", "A-Z"] "shout\n"
"SHOUT\n"
>>> readProcess "cat" [] "line one\nline two\n"
"line one\nline two\n"
>>> readProcess "sh" ["-c", "exit 2"] ""
*** Exception: readCreateProcess: sh "-c" "exit 2" (exit 2): failed
```

see: readProcessWithExitCode, readCreateProcess, callProcess

@fn readProcessWithExitCode
readProcessWithExitCode :: FilePath -> [String] -> String -> IO (ExitCode, String, String)

Runs a program with standard input and returns its exit code, standard output and standard error.

A non-zero exit code is returned as `ExitFailure` and does not throw. Both
output streams are read concurrently, so a child that writes a lot to
standard error cannot block on a full pipe while the parent reads standard
output. A program that cannot be started still throws an `IOError`.

```haskell
>>> readProcessWithExitCode "sh" ["-c", "echo out; echo err >&2; exit 3"] ""
(ExitFailure 3,"out\n","err\n")
>>> readProcessWithExitCode "tr" ["a-z", "A-Z"] "ok"
(ExitSuccess,"OK","")
```

see: readProcess, readCreateProcessWithExitCode

@fn readCreateProcess
readCreateProcess :: CreateProcess -> String -> IO String

Runs a process described by a [[CreateProcess]] record and returns its standard output.

This is [[readProcess]] for an arbitrary process description, so it can run a
shell command or set the working directory and environment. The `std_in` and
`std_out` fields are replaced by pipes. Like `readProcess`, it throws an
`IOError` if the process exits with a non-zero code.

```haskell
>>> readCreateProcess (shell "echo $((6 * 7))") ""
"42\n"
>>> readCreateProcess (proc "pwd" []) { cwd = Just "/tmp" } ""
"/tmp\n"
>>> readCreateProcess (shell "exit 1") ""
*** Exception: readCreateProcess: exit 1 (exit 1): failed
```

see: readProcess, readCreateProcessWithExitCode

@fn readCreateProcessWithExitCode
readCreateProcessWithExitCode :: CreateProcess -> String -> IO (ExitCode, String, String)

Runs a process described by a [[CreateProcess]] record and returns its exit code, output and error output.

This is [[readProcessWithExitCode]] for an arbitrary process description. The
three standard stream fields are replaced by pipes.

```haskell
>>> readCreateProcessWithExitCode (shell "echo hi; exit 4") ""
(ExitFailure 4,"hi\n","")
>>> readCreateProcessWithExitCode (shell "cat >&2") "to stderr"
(ExitSuccess,"","to stderr")
```

see: readProcessWithExitCode, readCreateProcess

@fn callProcess
callProcess :: FilePath -> [String] -> IO ()

Runs a program with arguments, waits for it, and throws an `IOError` if it exits with a non-zero code.

All three standard streams are inherited, so the program reads the parent's
input and writes directly to the parent's output. This is the counterpart of
a shell script that stops on the first failed command.

```haskell
>>> callProcess "true" []
>>> callProcess "false" []
*** Exception: callProcess: false (exit 1): failed
```

see: callCommand, rawSystem, readProcess

@fn callCommand
callCommand :: String -> IO ()

Runs a shell command, waits for it, and throws an `IOError` if it exits with a non-zero code.

This is [[callProcess]] for a command line. The string is passed to the
shell as it is, so quote any file names or user input inside it.

```haskell
>>> callCommand "test 1 -lt 2"
>>> callCommand "exit 3"
*** Exception: callCommand: exit 3 (exit 3): failed
```

see: callProcess, system

@fn system
system :: String -> IO ExitCode

Runs a shell command, waits for it, and returns its exit code.

The standard streams are inherited from the parent. Unlike [[callCommand]],
a non-zero exit code is returned as `ExitFailure` and does not throw. The
function has the same name and meaning as `system` in C.

```haskell
>>> system "exit 5"
ExitFailure 5
>>> system "true"
ExitSuccess
```

see: rawSystem, callCommand

@fn rawSystem
rawSystem :: String -> [String] -> IO ExitCode

Runs a program with arguments, waits for it, and returns its exit code.

This is [[system]] for a program and argument list, so no shell is involved.

```haskell
>>> rawSystem "true" []
ExitSuccess
>>> rawSystem "sh" ["-c", "exit 1"]
ExitFailure 1
```

see: system, callProcess

## Building a process description

@type CreateProcess
data CreateProcess = CreateProcess { cmdspec :: CmdSpec, cwd :: Maybe FilePath, env :: Maybe [(String, String)], std_in, std_out, std_err :: StdStream, close_fds, create_group, delegate_ctlc, detach_console, create_new_console, new_session :: Bool, child_group :: Maybe GroupID, child_user :: Maybe UserID, use_process_jobs :: Bool }
alias: close_fds, create_group, delegate_ctlc, detach_console, create_new_console, new_session, child_group, child_user, use_process_jobs

Describes a process to start, including its command, working directory, environment and standard streams.

Start from [[proc]] or [[shell]], which fill every field with a default, and
change the fields you need with record update syntax. New versions of the
package add fields, so code that builds the record with the `CreateProcess`
constructor directly stops compiling when that happens.

The fields that do not have their own entries are listed below.

| field | default | meaning |
|---|---|---|
| `close_fds` | `False` | On POSIX, closes every file descriptor except the standard three in the child. |
| `create_group` | `False` | Puts the child in a new process group, which [[interruptProcessGroupOf]] can signal. |
| `delegate_ctlc` | `False` | While waiting for the child, the parent ignores `SIGINT` and `SIGQUIT`, and [[waitForProcess]] throws `UserInterrupt` if the child dies from `SIGINT`. Use it for interactive programs such as editors. |
| `detach_console` | `False` | On Windows, starts the child without a console. Ignored on POSIX. |
| `create_new_console` | `False` | On Windows, gives the child a new console. Ignored on POSIX. |
| `new_session` | `False` | On POSIX, calls `setsid` in the child so it has no controlling terminal. |
| `child_group` | `Nothing` | On POSIX, sets the child's group ID. |
| `child_user` | `Nothing` | On POSIX, sets the child's user ID. |
| `use_process_jobs` | `False` | On Windows, runs the child in a job object so that [[waitForProcess]] also waits for its descendants. |

`CreateProcess` has `Eq` and `Show` instances.

```haskell
>>> close_fds (proc "ls" [])
False
>>> readCreateProcess (proc "sh" ["-c", "echo $GREETING"]) { env = Just [("GREETING", "hi")] } ""
"hi\n"
>>> new_session (shell "ls") { new_session = True }
True
```

see: proc, shell, createProcess

@fn proc
proc :: FilePath -> [String] -> CreateProcess

Returns a process description that runs a program with a list of arguments.

The program is looked up in `PATH` if its name has no slash. Each argument
reaches the program as one element of `argv`, even if it contains spaces or
shell metacharacters. All other fields get their defaults, so the child
inherits the parent's working directory, environment and standard streams.

```haskell
>>> cmdspec (proc "ls" ["-l"])
RawCommand "ls" ["-l"]
>>> readCreateProcess (proc "echo" ["a  b", "$HOME"]) ""
"a  b $HOME\n"
```

see: shell, CmdSpec

@fn shell
shell :: String -> CreateProcess

Returns a process description that runs a command line with the system shell.

On POSIX the command runs as `/bin/sh -c command`, and on Windows it runs
with `cmd.exe`. The shell performs word splitting, variable expansion,
globbing, pipes and redirection. All other fields get their defaults.

```haskell
>>> cmdspec (shell "ls -l")
ShellCommand "ls -l"
>>> readCreateProcess (shell "echo  a   b | tr a-z A-Z") ""
"A B\n"
```

see: proc, showCommandForUser

@type CmdSpec
data CmdSpec = ShellCommand String | RawCommand FilePath [String]
alias: ShellCommand, RawCommand

Says what a process runs, either a shell command line or a program with its arguments.

`ShellCommand` is what [[shell]] produces and `RawCommand` is what [[proc]]
produces. The type has `Eq` and `Show` instances, and an `IsString` instance
that turns a string literal into a `ShellCommand` when `OverloadedStrings` is
on.

```haskell
>>> cmdspec (proc "echo" ["x"]) == RawCommand "echo" ["x"]
True
>>> readCreateProcess (shell "") { cmdspec = RawCommand "echo" ["swapped"] } ""
"swapped\n"
```

see: cmdspec

@fn cmdspec
cmdspec :: CreateProcess -> CmdSpec

Returns the command that a process description runs.

```haskell
>>> cmdspec (shell "date")
ShellCommand "date"
>>> cmdspec (proc "date" ["-u"])
RawCommand "date" ["-u"]
```

see: CmdSpec

@fn cwd
cwd :: CreateProcess -> Maybe FilePath

Returns the working directory for the child, or `Nothing` to inherit the parent's.

A relative program path in [[proc]] is resolved after the change of
directory on POSIX.

```haskell
>>> cwd (proc "ls" [])
Nothing
>>> readCreateProcess (proc "pwd" []) { cwd = Just "/" } ""
"/\n"
```

@fn env
env :: CreateProcess -> Maybe [(String, String)]

Returns the environment for the child, or `Nothing` to inherit the parent's.

A `Just` value replaces the whole environment, so variables such as `HOME`
are gone unless you include them. To add one variable, read the current
environment with `getEnvironment` from [[system-environment:]] and extend it.

```haskell
>>> env (shell "ls")
Nothing
>>> readCreateProcess (shell "echo ${HOME:-unset}") { env = Just [] } ""
"unset\n"
>>> readCreateProcess (shell "echo $A$B") { env = Just [("A", "1"), ("B", "2")] } ""
"12\n"
```

@fn std_in
std_in :: CreateProcess -> StdStream
alias: std_out, std_err

Returns how the child's standard input is set up. `std_out` and `std_err` do the same for its output streams.

All three default to `Inherit`. Set a field to `CreatePipe` to get a
`Handle` for that stream from [[createProcess]].

```haskell
>>> std_out (proc "ls" [])
Inherit
>>> std_err (proc "ls" []) { std_err = NoStream }
NoStream
>>> readCreateProcess (shell "echo err >&2; echo out") { std_err = NoStream } ""
"out\n"
```

see: StdStream

@type StdStream
data StdStream = Inherit | UseHandle Handle | CreatePipe | NoStream
alias: Inherit, UseHandle, CreatePipe, NoStream

Says how one of the child's standard streams is connected.

| constructor | meaning |
|---|---|
| `Inherit` | The child uses the parent's stream. |
| `UseHandle h` | The child uses the existing handle *h*, for example an open file. |
| `CreatePipe` | A new pipe connects the stream to the parent, and [[createProcess]] returns the parent's end. |
| `NoStream` | The stream is closed in the child. |

The type has `Eq` and `Show` instances.

```haskell
>>> h <- openFile "/tmp/hsdocs-system-process-out" WriteMode
>>> (_, _, _, ph) <- createProcess (proc "echo" ["to a file"]) { std_out = UseHandle h }
>>> waitForProcess ph
ExitSuccess
>>> readFile "/tmp/hsdocs-system-process-out"
"to a file\n"
>>> callProcess "rm" ["/tmp/hsdocs-system-process-out"]
```

`createProcess` closes a handle passed with `UseHandle` in the parent, because
the child now owns it.

see: std_in, createProcess

@fn showCommandForUser
showCommandForUser :: FilePath -> [String] -> String

Returns a program and its arguments as a shell command line, quoting arguments where needed.

The result is meant for log messages and error reports, and the error
messages of this module use it. On POSIX the quoting follows `/bin/sh` rules.

```haskell
>>> showCommandForUser "ls" ["-l", "my file"]
"ls -l 'my file'"
>>> putStrLn (showCommandForUser "echo" ["it's"])
echo 'it'\''s'
```

see: shell

## Starting processes

@fn createProcess
createProcess :: CreateProcess -> IO (Maybe Handle, Maybe Handle, Maybe Handle, ProcessHandle)

Starts a process described by a [[CreateProcess]] record and returns its pipe handles and process handle.

The three `Maybe Handle` values are the parent's ends of standard input,
output and error. Each is `Just` exactly when the matching field is
`CreatePipe`. The function returns as soon as the child has started, so the
two processes then run concurrently. You are responsible for closing the
handles and calling [[waitForProcess]], which reaps the child. Prefer
[[withCreateProcess]], which does both even if an exception occurs.

```haskell
>>> (Nothing, Just out, Nothing, ph) <- createProcess (proc "echo" ["piped"]) { std_out = CreatePipe }
>>> hGetContents out
"piped\n"
>>> waitForProcess ph
ExitSuccess
>>> createProcess (proc "no-such-program-hsdocs" [])
*** Exception: no-such-program-hsdocs: createProcess: posix_spawnp: does not exist (No such file or directory)
```

When you write to the child's input and read its output, close the input
handle once you are done writing. Many programs read until end of file before
producing output, and both sides block otherwise.

see: withCreateProcess, proc, shell

@fn createProcess_
createProcess_ :: String -> CreateProcess -> IO (Maybe Handle, Maybe Handle, Maybe Handle, ProcessHandle)

Starts a process like [[createProcess]], but names the given function in error messages and closes no handles.

[[createProcess]] closes handles passed with `UseHandle`, except the parent's
standard streams. `createProcess_` leaves them open, which is useful when the
same handle goes to several children. The first argument replaces
`createProcess` in the text of exceptions.

```haskell
>>> createProcess_ "myRunner" (proc "no-such-program-hsdocs" [])
*** Exception: no-such-program-hsdocs: myRunner: posix_spawnp: does not exist (No such file or directory)
>>> (_, _, _, ph) <- createProcess_ "myRunner" (proc "true" [])
>>> waitForProcess ph
ExitSuccess
```

see: createProcess

@fn withCreateProcess
withCreateProcess :: CreateProcess -> (Maybe Handle -> Maybe Handle -> Maybe Handle -> ProcessHandle -> IO a) -> IO a

Starts a process, runs an action with its handles, and cleans up when the action returns or throws.

The cleanup is [[cleanupProcess]], so if the action finishes while the
process is still running, the process is terminated. Wait for the process
inside the action if you need it to complete.

```haskell
>>> :{
>>> withCreateProcess (proc "echo" ["w"]) { std_out = CreatePipe } $ \_ (Just o) _ ph -> do
>>>   s <- hGetLine o
>>>   code <- waitForProcess ph
>>>   pure (s, code)
>>> :}
("w",ExitSuccess)
>>> withCreateProcess (proc "sleep" ["10"]) (\_ _ _ ph -> getProcessExitCode ph)
Nothing
```

The second example returns at once, and the `sleep` process is killed on the way out.

see: createProcess, cleanupProcess

@fn cleanupProcess
cleanupProcess :: (Maybe Handle, Maybe Handle, Maybe Handle, ProcessHandle) -> IO ()

Terminates a process started by [[createProcess]] and closes its pipe handles.

The argument has the shape of the result of `createProcess`, so the two fit
together with `bracket`. The process is sent [[terminateProcess]] and reaped
in a background thread so that no zombie remains. If it has already exited,
only the handles are closed.

```haskell
>>> r@(_, Just o, _, _) <- createProcess (proc "sleep" ["10"]) { std_out = CreatePipe }
>>> cleanupProcess r
>>> hIsClosed o
True
```

see: withCreateProcess, terminateProcess

@fn spawnProcess
spawnProcess :: FilePath -> [String] -> IO ProcessHandle

Starts a program with arguments in the background and returns its handle.

The standard streams are inherited. The call does not wait, so use
[[waitForProcess]] to get the exit code and release the process entry.

```haskell
>>> ph <- spawnProcess "sh" ["-c", "exit 7"]
>>> waitForProcess ph
ExitFailure 7
```

see: spawnCommand, createProcess

@fn spawnCommand
spawnCommand :: String -> IO ProcessHandle

Starts a shell command in the background and returns its handle.

This is [[spawnProcess]] for a command line.

```haskell
>>> ph <- spawnCommand "sleep 10"
>>> getProcessExitCode ph
Nothing
>>> terminateProcess ph
>>> waitForProcess ph
ExitFailure (-15)
```

see: spawnProcess

## Process handles

@type ProcessHandle
data ProcessHandle

Refers to a running or finished child process.

The type is abstract. A handle stays valid after the process exits, and
[[waitForProcess]] and [[getProcessExitCode]] keep returning the same exit
code once it is known.

```haskell
>>> ph <- spawnProcess "true" []
>>> waitForProcess ph
ExitSuccess
>>> waitForProcess ph
ExitSuccess
```

see: waitForProcess, getPid

@fn waitForProcess
waitForProcess :: ProcessHandle -> IO ExitCode

Blocks until a process exits and returns its exit code.

On POSIX a process killed by signal *n* reports `ExitFailure (-n)`. Waiting
does not block other Haskell threads when the program uses the threaded
runtime. Every process you start should be waited for once, or it remains a
zombie until the parent exits.

```haskell
>>> ph <- spawnCommand "exit 3"
>>> waitForProcess ph
ExitFailure 3
>>> ph2 <- spawnProcess "sleep" ["10"]
>>> terminateProcess ph2 >> waitForProcess ph2
ExitFailure (-15)
```

see: getProcessExitCode, terminateProcess

@fn getProcessExitCode
getProcessExitCode :: ProcessHandle -> IO (Maybe ExitCode)

Returns the exit code of a process if it has exited, and `Nothing` if it is still running.

The function does not block, so you can use it to poll.

```haskell
>>> ph <- spawnProcess "sleep" ["10"]
>>> getProcessExitCode ph
Nothing
>>> terminateProcess ph >> waitForProcess ph
ExitFailure (-15)
>>> getProcessExitCode ph
Just (ExitFailure (-15))
```

see: waitForProcess

@fn terminateProcess
terminateProcess :: ProcessHandle -> IO ()

Asks a process to stop by sending it `SIGTERM` on POSIX, or by calling `TerminateProcess` on Windows.

On POSIX the process may catch or ignore the signal. The call returns at once
and does not reap the process, so follow it with [[waitForProcess]]. It does
nothing if the process has already exited.

```haskell
>>> ph <- spawnCommand "sleep 10"
>>> terminateProcess ph
>>> waitForProcess ph
ExitFailure (-15)
```

see: interruptProcessGroupOf, cleanupProcess

@fn interruptProcessGroupOf
interruptProcessGroupOf :: ProcessHandle -> IO ()

Sends `SIGINT` to the process group of a process, as pressing Ctrl-C in a terminal would.

The process should have been started with `create_group = True`, or the
signal also reaches the parent's own group. On Windows it sends a Ctrl-Break
event.

```haskell
>>> (_, _, _, ph) <- createProcess (proc "sleep" ["10"]) { create_group = True }
>>> interruptProcessGroupOf ph
>>> waitForProcess ph
ExitFailure (-2)
```

see: terminateProcess, CreateProcess

@type Pid
type Pid = CPid

Represents an operating system process ID.

On POSIX it is `CPid` from `System.Posix.Types`, a newtype over a C integer
with `Num`, `Integral` and `Show` instances.

```haskell
>>> fromIntegral (3 :: Pid) :: Int
3
```

see: getPid, getCurrentPid

@fn getPid
getPid :: ProcessHandle -> IO (Maybe Pid)

Returns the operating system ID of a process, or `Nothing` once it has been reaped.

```haskell
>>> ph <- spawnProcess "sleep" ["10"]
>>> fmap (fmap (> 0)) (getPid ph)
Just True
>>> terminateProcess ph >> waitForProcess ph
ExitFailure (-15)
>>> getPid ph
Nothing
```

see: getCurrentPid

@fn getCurrentPid
getCurrentPid :: IO Pid

Returns the operating system ID of the current process.

```haskell
>>> pid <- getCurrentPid
>>> pid > 0
True
```

see: getPid

## Pipes

@fn createPipe
createPipe :: IO (Handle, Handle)

Creates an operating system pipe and returns handles to its read end and write end.

The handles are in text mode with the default encoding. You can pass either
end to a child with `UseHandle`, which lets you connect two processes
directly or share one pipe between several children.

```haskell
>>> (r, w) <- createPipe
>>> hPutStrLn w "via pipe" >> hClose w
>>> hGetLine r
"via pipe"
```

see: createPipeFd, StdStream

@fn createPipeFd
createPipeFd :: IO (FD, FD)

Creates an operating system pipe and returns its read and write file descriptors.

This is [[createPipe]] without the `Handle` wrapping, for code that works with
raw descriptors. Close the descriptors yourself when you are done.

```haskell
>>> (r, w) <- createPipeFd
>>> r >= 0 && w >= 0
True
```

see: createPipe

## Older interface

The functions in this group predate [[CreateProcess]]. They remain exported
and work, but new code usually reads better with [[createProcess]],
[[spawnProcess]] or [[readProcess]].

@fn runCommand
runCommand :: String -> IO ProcessHandle

Starts a shell command in the background with inherited streams and returns its handle.

It behaves like [[spawnCommand]].

```haskell
>>> ph <- runCommand "exit 9"
>>> waitForProcess ph
ExitFailure 9
```

see: spawnCommand

@fn runProcess
runProcess :: FilePath -> [String] -> Maybe FilePath -> Maybe [(String, String)] -> Maybe Handle -> Maybe Handle -> Maybe Handle -> IO ProcessHandle

Starts a program with a working directory, environment and standard stream handles, and returns its handle.

The arguments after the program and its arguments correspond to the `cwd`,
`env`, `std_in`, `std_out` and `std_err` fields of [[CreateProcess]], where
`Nothing` for a handle means `Inherit`. Handles passed in are closed in the
parent.

```haskell
>>> ph <- runProcess "sh" ["-c", "exit $X"] Nothing (Just [("X", "6")]) Nothing Nothing Nothing
>>> waitForProcess ph
ExitFailure 6
```

see: createProcess

@fn runInteractiveCommand
runInteractiveCommand :: String -> IO (Handle, Handle, Handle, ProcessHandle)

Starts a shell command with pipes for all three standard streams, and returns them with its handle.

It behaves like [[createProcess]] on a [[shell]] description with every
stream set to `CreatePipe`.

```haskell
>>> (i, o, _, ph) <- runInteractiveCommand "tr a-z A-Z"
>>> hPutStr i "abc" >> hClose i
>>> hGetContents o
"ABC"
>>> waitForProcess ph
ExitSuccess
```

see: runInteractiveProcess, createProcess

@fn runInteractiveProcess
runInteractiveProcess :: FilePath -> [String] -> Maybe FilePath -> Maybe [(String, String)] -> IO (Handle, Handle, Handle, ProcessHandle)

Starts a program with a working directory and environment, with pipes for all three standard streams.

The third and fourth arguments correspond to the `cwd` and `env` fields of
[[CreateProcess]].

```haskell
>>> (i, o, _, ph) <- runInteractiveProcess "pwd" [] (Just "/") Nothing
>>> hClose i
>>> hGetLine o
"/"
>>> waitForProcess ph
ExitSuccess
```

see: runInteractiveCommand, createProcess
