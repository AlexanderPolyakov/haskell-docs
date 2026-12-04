---
title: System.Directory
summary: Portable operations on files and directories, such as listing, creating, copying, removing and querying paths.
group: System
order: 10
module: System.Directory
package: directory
imports: import System.Directory; import System.FilePath ((</>), takeFileName); import Data.List (sort)
links: system-filepath, system-io, system-io-error
---

`System.Directory` creates, lists, renames, copies and removes files and
directories, reads and changes permissions and timestamps, and finds the
standard per-user directories. It comes from the `directory` package, which
ships with GHC, so you can use it without adding anything beyond `directory`
to the `build-depends` of your cabal file. The module is usually imported
unqualified.

```haskell no-test
import System.Directory
```

Paths are plain `FilePath` values, which is a synonym for `String`. The
module does not build or split paths itself. That job belongs to
[[system-filepath:]], whose `</>` operator appears in the examples on this
page. Relative paths are resolved against the current directory of the
process.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-intro"

>>> createDirectoryIfMissing True (d </> "src")
>>> writeFile (d </> "README") "hello"
>>> sort <$> listDirectory d
["README","src"]
>>> doesFileExist (d </> "README")
True
>>> removeDirectoryRecursive d
```

Every action that touches the file system can fail, and failures are thrown
as `IOError` exceptions. The message names the path and the system call. You
can catch them with `tryIOError` and classify them with predicates such as
`isDoesNotExistError` from [[system-io-error:]]:

```haskell
import System.IO.Error (tryIOError, isDoesNotExistError)

>>> removeFile "/tmp/hsdocs-system-directory-missing"
*** Exception: /tmp/hsdocs-system-directory-missing: removeLink: does not exist (No such file or directory)
>>> r <- tryIOError (removeFile "/tmp/hsdocs-system-directory-missing")
>>> either isDoesNotExistError (const False) r
True
```

The file system is shared with other processes, so a check followed by an
action (`doesFileExist` and then `removeFile`) can race. When it matters,
perform the action and handle the exception.

## Directories

@fn createDirectory
createDirectory :: FilePath -> IO ()

Creates a new directory, failing if it already exists or if its parent does not exist.

The new directory gets the default permissions of the process, as limited by
its umask. To create missing parents or to tolerate an existing directory,
use [[createDirectoryIfMissing]].

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-create"

>>> createDirectory d
>>> doesDirectoryExist d
True
>>> createDirectory d
*** Exception: /tmp/hsdocs-system-directory-create: createDirectory: already exists (File exists)
>>> createDirectory (d </> "a/b")
*** Exception: /tmp/hsdocs-system-directory-create/a/b: createDirectory: does not exist (No such file or directory)
>>> removeDirectory d
```

see: createDirectoryIfMissing, removeDirectory

@fn createDirectoryIfMissing
createDirectoryIfMissing :: Bool -> FilePath -> IO ()

Creates a directory unless it already exists, and with `True` also creates any missing parent directories.

This is the equivalent of `mkdir -p` when the flag is `True`. With `False`
the parent must exist. An existing directory at the path is not an error,
but an existing file is.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-mkdirp"

>>> createDirectoryIfMissing False (d </> "a/b")
*** Exception: /tmp/hsdocs-system-directory-mkdirp/a/b: createDirectory: does not exist (No such file or directory)
>>> createDirectoryIfMissing True (d </> "a/b")
>>> createDirectoryIfMissing True (d </> "a/b")
>>> doesDirectoryExist (d </> "a/b")
True
>>> writeFile (d </> "f") ""
>>> createDirectoryIfMissing True (d </> "f")
*** Exception: /tmp/hsdocs-system-directory-mkdirp/f: createDirectory: already exists (File exists)
>>> removePathForcibly d
```

see: createDirectory

@fn removeDirectory
removeDirectory :: FilePath -> IO ()

Removes an empty directory, failing if it is not empty or does not exist.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-rmdir"

>>> createDirectoryIfMissing True (d </> "sub")
>>> removeDirectory d
*** Exception: /tmp/hsdocs-system-directory-rmdir: removeDirectory: unsatisfied constraints (Directory not empty)
>>> removeDirectory (d </> "sub")
>>> removeDirectory d
>>> doesPathExist d
False
```

see: removeDirectoryRecursive, removePathForcibly

@fn removeDirectoryRecursive
removeDirectoryRecursive :: FilePath -> IO ()

Removes a directory and everything inside it.

Symbolic links inside the tree are removed without being followed, so the
files they point to are left alone. The path itself must be a real
directory. The action fails if it does not exist, if it is a file, or if some
entry cannot be removed because of its permissions.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-rmrf"

>>> createDirectoryIfMissing True (d </> "a/b")
>>> writeFile (d </> "a/b/f") "x"
>>> removeDirectoryRecursive d
>>> doesPathExist d
False
>>> removeDirectoryRecursive d
*** Exception: /tmp/hsdocs-system-directory-rmrf: removeDirectoryRecursive:getSymbolicLinkStatus: does not exist (No such file or directory)
```

see: removePathForcibly, removeDirectory

@fn removePathForcibly
removePathForcibly :: FilePath -> IO ()

Removes a file, a symbolic link or a whole directory tree, and does nothing if the path does not exist.

This is the closest equivalent of `rm -rf`. It does not follow symbolic
links, and it changes permissions where needed so that read-only entries
can be removed. Because a missing path is not an error, it is the usual
choice for cleanup code.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-force"

>>> createDirectoryIfMissing True (d </> "sub")
>>> writeFile (d </> "sub/locked") "x"
>>> setPermissions (d </> "sub/locked") emptyPermissions
>>> removePathForcibly d
>>> doesPathExist d
False
>>> removePathForcibly d
```

see: removeDirectoryRecursive, removeFile

@fn renameDirectory
renameDirectory :: FilePath -> FilePath -> IO ()

Renames or moves a directory, failing if the source is not a directory.

If the destination is an empty directory it is replaced. A non-empty
destination is an error on POSIX systems. Moving across file systems is
not supported, because the operation is a single `rename` system call.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-mvdir"

>>> createDirectoryIfMissing True (d </> "old")
>>> renameDirectory (d </> "old") (d </> "new")
>>> listDirectory d
["new"]
>>> writeFile (d </> "f") ""
>>> renameDirectory (d </> "f") (d </> "g")
*** Exception: /tmp/hsdocs-system-directory-mvdir/f: renameDirectory:renameDirectory: inappropriate type (not a directory)
>>> removePathForcibly d
```

see: renamePath, renameFile

@fn listDirectory
listDirectory :: FilePath -> IO [FilePath]

Returns the names of the entries in a directory, without `.` and `..`.

The names are bare file names, so join them with the directory using `</>`
before passing them to other actions. The order is whatever the operating
system returns, which is usually neither alphabetical nor stable, so sort
the list if order matters.

```haskell
import Control.Monad (filterM)

d :: FilePath
d = "/tmp/hsdocs-system-directory-ls"

>>> createDirectoryIfMissing True (d </> "sub")
>>> mapM_ (\n -> writeFile (d </> n) "") ["b.txt", "a.txt"]
>>> sort <$> listDirectory d
["a.txt","b.txt","sub"]
>>> filterM (doesFileExist . (d </>)) . sort =<< listDirectory d
["a.txt","b.txt"]
>>> listDirectory (d </> "a.txt")
*** Exception: /tmp/hsdocs-system-directory-ls/a.txt: getDirectoryContents:openDirStream: inappropriate type (Not a directory)
>>> removePathForcibly d
```

The listing is not recursive. To walk a tree, call `listDirectory` again
for each entry that [[doesDirectoryExist]] reports as a directory.

see: getDirectoryContents

@fn getDirectoryContents
getDirectoryContents :: FilePath -> IO [FilePath]

Returns the names of the entries in a directory, including `.` and `..`.

This is the older form of [[listDirectory]]. Almost every caller has to
filter out the two special entries, so `listDirectory` is the better choice
in new code.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-contents"

>>> createDirectoryIfMissing True d
>>> writeFile (d </> "f") ""
>>> sort <$> getDirectoryContents d
[".","..","f"]
>>> removePathForcibly d
```

see: listDirectory

## Current directory

@fn getCurrentDirectory
getCurrentDirectory :: IO FilePath

Returns the absolute path of the current working directory of the process.

```haskell
>>> withCurrentDirectory "/tmp" getCurrentDirectory
"/tmp"
>>> take 1 <$> getCurrentDirectory
"/"
```

see: setCurrentDirectory, withCurrentDirectory

@fn setCurrentDirectory
setCurrentDirectory :: FilePath -> IO ()

Changes the current working directory of the process.

The working directory belongs to the whole process, so the change is seen by
every thread. In a program with several threads, prefer passing absolute
paths around over changing it. For a temporary change, use
[[withCurrentDirectory]], which restores the old directory afterwards.

```haskell
>>> old <- getCurrentDirectory
>>> setCurrentDirectory "/tmp"
>>> getCurrentDirectory
"/tmp"
>>> setCurrentDirectory "/tmp/hsdocs-system-directory-nowhere"
*** Exception: /tmp/hsdocs-system-directory-nowhere: changeWorkingDirectory: does not exist (No such file or directory)
>>> setCurrentDirectory old
```

see: withCurrentDirectory, getCurrentDirectory

@fn withCurrentDirectory
withCurrentDirectory :: FilePath -> IO a -> IO a

Runs an action with the current directory set to the given path, and restores the previous directory afterwards.

The old directory is restored even when the action throws, as with
`bracket`. The change still affects every thread of the process while the
action runs, so this is not a safe way to give one thread its own directory.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-cd"

>>> createDirectoryIfMissing True d
>>> withCurrentDirectory d (writeFile "note" "hi" >> getCurrentDirectory)
"/tmp/hsdocs-system-directory-cd"
>>> readFile (d </> "note")
"hi"
>>> removePathForcibly d
```

see: setCurrentDirectory

## Standard locations

@fn getHomeDirectory
getHomeDirectory :: IO FilePath

Returns the home directory of the current user.

On POSIX systems this is the value of `HOME`, or the entry in the user
database when `HOME` is unset. On Windows it is the user profile directory.
The directory is meant for files the user sees and edits. Application data
belongs under [[getXdgDirectory]].

```haskell
>>> home <- getHomeDirectory
>>> take 1 home
"/"
>>> doesDirectoryExist home
True
```

see: getXdgDirectory, getUserDocumentsDirectory

@fn getXdgDirectory
getXdgDirectory :: XdgDirectory -> FilePath -> IO FilePath

Returns the path of an application's data, configuration, cache or state directory, following the XDG Base Directory specification.

The second argument is a path relative to the base directory, usually the
application name, and it is joined with `</>`. The action does not create
the directory. On POSIX systems the base comes from an environment variable
when that variable holds an absolute path, and from a default under the home
directory otherwise.

| constructor | variable | default |
|---|---|---|
| `XdgData` | `XDG_DATA_HOME` | `~/.local/share` |
| `XdgConfig` | `XDG_CONFIG_HOME` | `~/.config` |
| `XdgCache` | `XDG_CACHE_HOME` | `~/.cache` |
| `XdgState` | `XDG_STATE_HOME` | `~/.local/state` |

On Windows the data, configuration and state directories map to `%APPDATA%`
and the cache to `%LOCALAPPDATA%`.

```haskell
import System.Environment (setEnv, unsetEnv)

>>> setEnv "XDG_CONFIG_HOME" "/tmp/hsdocs-system-directory-xdg"
>>> getXdgDirectory XdgConfig "myapp"
"/tmp/hsdocs-system-directory-xdg/myapp"
>>> setEnv "XDG_CONFIG_HOME" "relative/path"
>>> takeFileName <$> getXdgDirectory XdgConfig "myapp"
"myapp"
>>> unsetEnv "XDG_CONFIG_HOME"
>>> home <- getHomeDirectory
>>> (== home </> ".cache/myapp") <$> getXdgDirectory XdgCache "myapp"
True
```

see: XdgDirectory, getXdgDirectoryList, getAppUserDataDirectory

@fn getXdgDirectoryList
getXdgDirectoryList :: XdgDirectoryList -> IO [FilePath]

Returns the system-wide search path for data or configuration files, following the XDG Base Directory specification.

`XdgDataDirs` reads `XDG_DATA_DIRS` and defaults to `/usr/local/share/` and
`/usr/share/`. `XdgConfigDirs` reads `XDG_CONFIG_DIRS` and defaults to
`/etc/xdg`. The variables hold colon-separated lists, and the result keeps
their order, which is the order of preference. The per-user directory from
[[getXdgDirectory]] is not included, so search it first.

```haskell
import System.Environment (lookupEnv, setEnv, unsetEnv)

>>> saved <- lookupEnv "XDG_CONFIG_DIRS"
>>> setEnv "XDG_CONFIG_DIRS" "/opt/etc/xdg:/etc/xdg"
>>> getXdgDirectoryList XdgConfigDirs
["/opt/etc/xdg","/etc/xdg"]
>>> unsetEnv "XDG_CONFIG_DIRS"
>>> getXdgDirectoryList XdgConfigDirs
["/etc/xdg"]
>>> maybe (pure ()) (setEnv "XDG_CONFIG_DIRS") saved
```

see: XdgDirectoryList, getXdgDirectory

@fn getAppUserDataDirectory
getAppUserDataDirectory :: FilePath -> IO FilePath

Returns the traditional per-user directory for an application, `~/.name` on POSIX systems.

On Windows the result is `%APPDATA%/name`. The action does not create the
directory. New programs should use [[getXdgDirectory]], which keeps the
home directory free of dot directories.

```haskell
>>> home <- getHomeDirectory
>>> (== home </> ".myapp") <$> getAppUserDataDirectory "myapp"
True
```

see: getXdgDirectory

@fn getUserDocumentsDirectory
getUserDocumentsDirectory :: IO FilePath

Returns the directory where the user keeps documents.

On POSIX systems this is the same as [[getHomeDirectory]]. It does not
consult `XDG_DOCUMENTS_DIR`. On Windows it is the user's Documents folder.

```haskell
>>> (==) <$> getUserDocumentsDirectory <*> getHomeDirectory
True
```

see: getHomeDirectory

@fn getTemporaryDirectory
getTemporaryDirectory :: IO FilePath

Returns the directory for temporary files, from `TMPDIR` on POSIX systems or `/tmp` when it is unset.

On Windows the result comes from `GetTempPath`. The path is not checked, so
it may not exist if `TMPDIR` names a missing directory. To create a fresh
file in it, use `openTempFile` from [[system-io:]].

```haskell
import System.Environment (setEnv, lookupEnv)

>>> saved <- lookupEnv "TMPDIR"
>>> setEnv "TMPDIR" "/var/tmp"
>>> getTemporaryDirectory
"/var/tmp"
>>> maybe (pure ()) (setEnv "TMPDIR") saved
```

see: system-io:openTempFile

## Files

@fn removeFile
removeFile :: FilePath -> IO ()

Removes a file or a symbolic link, failing if the path is a directory or does not exist.

Removing a symbolic link removes the link and leaves its target alone.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-rm"

>>> createDirectoryIfMissing True d
>>> writeFile (d </> "f") ""
>>> removeFile (d </> "f")
>>> doesFileExist (d </> "f")
False
>>> removeFile d
*** Exception: /tmp/hsdocs-system-directory-rm: removeLink: inappropriate type (Is a directory)
>>> removeDirectory d
```

see: removePathForcibly, removeDirectory

@fn renameFile
renameFile :: FilePath -> FilePath -> IO ()

Renames or moves a file, replacing the destination if it is a file.

The source must not be a directory, and neither may the destination. On
POSIX systems the replacement is atomic, so another process sees either the
old or the new file at the destination path. The move only works inside one
file system. To move across file systems, copy with [[copyFile]] and then
remove the original.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-mv"

>>> createDirectoryIfMissing True (d </> "dir")
>>> writeFile (d </> "a") "new"
>>> writeFile (d </> "b") "old"
>>> renameFile (d </> "a") (d </> "b")
>>> readFile (d </> "b")
"new"
>>> renameFile (d </> "b") (d </> "dir")
*** Exception: /tmp/hsdocs-system-directory-mv/dir: renameFile: inappropriate type (is a directory)
>>> removePathForcibly d
```

A common pattern writes a temporary file next to the target and then renames
it over the target, so that readers never see a half-written file.

see: renamePath, renameDirectory, copyFile

@fn renamePath
renamePath :: FilePath -> FilePath -> IO ()

Renames or moves a file or directory without checking which kind it is.

This is a direct wrapper around the `rename` system call, with its rules. A
file can replace a file, and a directory can replace an empty directory.
[[renameFile]] and [[renameDirectory]] add a check on the source type before
calling it.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-rename"

>>> createDirectoryIfMissing True (d </> "dir")
>>> writeFile (d </> "f") ""
>>> renamePath (d </> "f") (d </> "g")
>>> renamePath (d </> "dir") (d </> "dir2")
>>> sort <$> listDirectory d
["dir2","g"]
>>> removePathForcibly d
```

see: renameFile, renameDirectory

@fn copyFile
copyFile :: FilePath -> FilePath -> IO ()

Copies the contents and permissions of a file, replacing the destination atomically if it exists.

The data is written to a temporary file in the destination directory, which
is then renamed over the destination, so a failed copy leaves the old
destination intact. Timestamps are not copied. Use [[copyFileWithMetadata]]
for those. The source must be a file, and directories cannot be copied with
this action.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-cp"

>>> createDirectoryIfMissing True d
>>> writeFile (d </> "a") "data"
>>> p <- getPermissions (d </> "a")
>>> setPermissions (d </> "a") (setOwnerExecutable True p)
>>> copyFile (d </> "a") (d </> "b")
>>> readFile (d </> "b")
"data"
>>> executable <$> getPermissions (d </> "b")
True
>>> removePathForcibly d
```

see: copyFileWithMetadata, copyPermissions

@fn copyFileWithMetadata
copyFileWithMetadata :: FilePath -> FilePath -> IO ()

Copies a file together with its permissions and its access and modification times.

Like [[copyFile]], this replaces an existing destination. Ownership is not
copied, because that usually needs elevated privileges. On Windows the file
attributes are copied as well.

```haskell
import Data.Time (UTCTime (..), fromGregorian)

d :: FilePath
d = "/tmp/hsdocs-system-directory-cpmeta"

>>> createDirectoryIfMissing True d
>>> writeFile (d </> "a") "data"
>>> setModificationTime (d </> "a") (UTCTime (fromGregorian 2020 1 2) 0)
>>> copyFileWithMetadata (d </> "a") (d </> "b")
>>> getModificationTime (d </> "b")
2020-01-02 00:00:00 UTC
>>> removePathForcibly d
```

see: copyFile

@fn getFileSize
getFileSize :: FilePath -> IO Integer

Returns the size of a file in bytes.

The action follows symbolic links. For a directory it returns whatever the
operating system reports, which is not the size of its contents.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-size"

>>> createDirectoryIfMissing True d
>>> writeFile (d </> "f") "hello"
>>> getFileSize (d </> "f")
5
>>> getFileSize (d </> "missing")
*** Exception: /tmp/hsdocs-system-directory-size/missing: getFileSize:getFileStatus: does not exist (No such file or directory)
>>> removePathForcibly d
```

## Existence

@fn doesPathExist
doesPathExist :: FilePath -> IO Bool

Returns `True` if the path exists, whatever kind of file system object it is.

Symbolic links are followed, so a link whose target is missing counts as
missing. Errors such as a permission problem on a parent directory also
make the result `False`.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-exists"

>>> createDirectoryIfMissing True d
>>> writeFile (d </> "f") ""
>>> mapM doesPathExist [d, d </> "f", d </> "g"]
[True,True,False]
>>> removePathForcibly d
```

see: doesFileExist, doesDirectoryExist

@fn doesFileExist
doesFileExist :: FilePath -> IO Bool

Returns `True` if the path exists and is not a directory.

Symbolic links are followed. Anything other than a directory, such as a
device or a named pipe, counts as a file.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-isfile"

>>> createDirectoryIfMissing True d
>>> writeFile (d </> "f") ""
>>> doesFileExist (d </> "f")
True
>>> doesFileExist d
False
>>> doesFileExist (d </> "missing")
False
>>> removePathForcibly d
```

see: doesDirectoryExist, doesPathExist

@fn doesDirectoryExist
doesDirectoryExist :: FilePath -> IO Bool

Returns `True` if the path exists and is a directory.

A symbolic link to a directory counts as a directory.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-isdir"

>>> createDirectoryIfMissing True d
>>> writeFile (d </> "f") ""
>>> doesDirectoryExist d
True
>>> doesDirectoryExist (d </> "f")
False
>>> removePathForcibly d
```

see: doesFileExist, doesPathExist

## Resolving paths

@fn canonicalizePath
canonicalizePath :: FilePath -> IO FilePath

Returns an absolute path with symbolic links resolved and `.` and `..` segments removed.

Relative paths are taken from the current directory. Only the part of the
path that exists is resolved, and the missing tail is kept as written, so
the action does not fail for a path that does not exist yet. A trailing
separator is dropped.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-canon"

>>> createDirectoryIfMissing True (d </> "a")
>>> writeFile (d </> "f") ""
>>> createFileLink "f" (d </> "link")
>>> canonicalizePath (d </> "a/../link")
"/tmp/hsdocs-system-directory-canon/f"
>>> withCurrentDirectory d (canonicalizePath "a/./")
"/tmp/hsdocs-system-directory-canon/a"
>>> canonicalizePath (d </> "missing/../x")
"/tmp/hsdocs-system-directory-canon/missing/../x"
>>> removePathForcibly d
```

Two paths that canonicalize to the same string name the same object, but
the converse does not hold because of hard links and bind mounts.

see: makeAbsolute

@fn makeAbsolute
makeAbsolute :: FilePath -> IO FilePath

Prepends the current directory to a relative path and normalises the result with `normalise`.

Absolute paths only go through `normalise`. The file system is not
consulted, so symbolic links are not resolved and `..` segments stay in the
path, because removing them could change which file the path names. Use
[[canonicalizePath]] when you need those resolved.

```haskell
>>> withCurrentDirectory "/tmp" (makeAbsolute "a/./b")
"/tmp/a/b"
>>> withCurrentDirectory "/tmp" (makeAbsolute "a/../b")
"/tmp/a/../b"
>>> makeAbsolute "/x//y/"
"/x/y/"
```

see: canonicalizePath, makeRelativeToCurrentDirectory

@fn makeRelativeToCurrentDirectory
makeRelativeToCurrentDirectory :: FilePath -> IO FilePath

Makes a path relative to the current directory if it lies below it, and returns it unchanged otherwise.

This is `makeRelative` from [[system-filepath:]] applied to the current
directory. The result never contains `..`, so a path outside the current
directory comes back absolute.

```haskell
>>> withCurrentDirectory "/tmp" (makeRelativeToCurrentDirectory "/tmp/a/b")
"a/b"
>>> withCurrentDirectory "/tmp" (makeRelativeToCurrentDirectory "/etc/hosts")
"/etc/hosts"
```

see: makeAbsolute

## Searching

@fn findExecutable
findExecutable :: String -> IO (Maybe FilePath)

Searches the directories in `PATH` for an executable with the given name and returns the first match.

On Windows [[exeExtension]] is appended to the name and the search follows
the Windows rules. A name that contains a path separator is not looked up in
`PATH` and is checked as written.

```haskell
>>> fmap takeFileName <$> findExecutable "sh"
Just "sh"
>>> findExecutable "hsdocs-no-such-program"
Nothing
```

see: findExecutables, findExecutablesInDirectories

@fn findExecutables
findExecutables :: String -> IO [FilePath]

Returns every executable with the given name in the directories of `PATH`, in `PATH` order.

```haskell
>>> all ((== "sh") . takeFileName) <$> findExecutables "sh"
True
>>> findExecutables "hsdocs-no-such-program"
[]
```

see: findExecutable

@fn findExecutablesInDirectories
findExecutablesInDirectories :: [FilePath] -> String -> IO [FilePath]

Returns every executable with the given name in the given directories, in order.

A file counts as executable when its owner-executable permission is set.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-exe"

>>> createDirectoryIfMissing True d
>>> mapM_ (\n -> writeFile (d </> n) "") ["tool", "data"]
>>> p <- getPermissions (d </> "tool")
>>> setPermissions (d </> "tool") (setOwnerExecutable True p)
>>> findExecutablesInDirectories [d] "tool"
["/tmp/hsdocs-system-directory-exe/tool"]
>>> findExecutablesInDirectories [d] "data"
[]
>>> removePathForcibly d
```

see: findExecutables

@fn findFile
findFile :: [FilePath] -> String -> IO (Maybe FilePath)

Searches a list of directories for a file with the given name and returns the first match.

Directories are tried in order, and only regular files match. If the name
is an absolute path, the directories are ignored.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-find"

>>> createDirectoryIfMissing True (d </> "a")
>>> createDirectoryIfMissing True (d </> "b")
>>> writeFile (d </> "b/conf") ""
>>> findFile [d </> "a", d </> "b"] "conf"
Just "/tmp/hsdocs-system-directory-find/b/conf"
>>> findFile [d </> "a"] "conf"
Nothing
>>> removePathForcibly d
```

see: findFiles, findFileWith

@fn findFiles
findFiles :: [FilePath] -> String -> IO [FilePath]

Returns every match for a file name in a list of directories, in the order of the directories.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-findall"

>>> createDirectoryIfMissing True (d </> "a")
>>> createDirectoryIfMissing True (d </> "b")
>>> mapM_ (\x -> writeFile (d </> x </> "conf") "") ["a", "b"]
>>> findFiles [d </> "b", d </> "a"] "conf"
["/tmp/hsdocs-system-directory-findall/b/conf","/tmp/hsdocs-system-directory-findall/a/conf"]
>>> removePathForcibly d
```

see: findFile, findFilesWith

@fn findFileWith
findFileWith :: (FilePath -> IO Bool) -> [FilePath] -> String -> IO (Maybe FilePath)

Searches a list of directories for a file with the given name that also satisfies a test, and returns the first match.

The test receives the full path of each candidate file.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-findwith"

isExec :: FilePath -> IO Bool
isExec p = executable <$> getPermissions p

>>> createDirectoryIfMissing True d
>>> writeFile (d </> "run") ""
>>> findFileWith isExec [d] "run"
Nothing
>>> p <- getPermissions (d </> "run")
>>> setPermissions (d </> "run") (setOwnerExecutable True p)
>>> findFileWith isExec [d] "run"
Just "/tmp/hsdocs-system-directory-findwith/run"
>>> removePathForcibly d
```

see: findFile, findFilesWith

@fn findFilesWith
findFilesWith :: (FilePath -> IO Bool) -> [FilePath] -> String -> IO [FilePath]

Returns every file with the given name in a list of directories that also satisfies a test.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-findswith"

>>> createDirectoryIfMissing True d
>>> writeFile (d </> "f") "abc"
>>> findFilesWith (fmap (> 0) . getFileSize) [d] "f"
["/tmp/hsdocs-system-directory-findswith/f"]
>>> findFilesWith (fmap (> 10) . getFileSize) [d] "f"
[]
>>> removePathForcibly d
```

see: findFileWith, findFiles

@value exeExtension
exeExtension :: String

Holds the file name extension of executables on the host platform, without the dot.

It is `"exe"` on Windows and the empty string elsewhere.

```haskell
>>> exeExtension
""
```

## Symbolic links

@fn createFileLink
createFileLink :: FilePath -> FilePath -> IO ()

Creates a symbolic link to a file, with the target first and the link path second.

The target is stored exactly as given and a relative target is resolved
relative to the directory of the link, as with `ln -s`. The target does not
have to exist. On Windows creating links may need special privileges, and
links to files and to directories are different kinds of object, which is
why [[createDirectoryLink]] is a separate action.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-ln"

>>> createDirectoryIfMissing True d
>>> writeFile (d </> "target") "contents"
>>> createFileLink "target" (d </> "link")
>>> readFile (d </> "link")
"contents"
>>> pathIsSymbolicLink (d </> "link")
True
>>> removePathForcibly d
```

see: createDirectoryLink, getSymbolicLinkTarget

@fn createDirectoryLink
createDirectoryLink :: FilePath -> FilePath -> IO ()

Creates a symbolic link to a directory, with the target first and the link path second.

On POSIX systems this is the same as [[createFileLink]]. On Windows it
creates a directory symbolic link, which must later be removed with
[[removeDirectoryLink]].

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-lndir"

>>> createDirectoryIfMissing True (d </> "real/sub")
>>> createDirectoryLink "real" (d </> "alias")
>>> listDirectory (d </> "alias")
["sub"]
>>> removeDirectoryLink (d </> "alias")
>>> doesDirectoryExist (d </> "real/sub")
True
>>> removePathForcibly d
```

see: removeDirectoryLink, createFileLink

@fn removeDirectoryLink
removeDirectoryLink :: FilePath -> IO ()

Removes a symbolic link to a directory without touching the directory it points to.

On POSIX systems this is the same as [[removeFile]]. On Windows it is
needed because a directory link is removed like a directory.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-rmlink"

>>> createDirectoryIfMissing True (d </> "real")
>>> createDirectoryLink "real" (d </> "alias")
>>> removeDirectoryLink (d </> "alias")
>>> listDirectory d
["real"]
>>> removePathForcibly d
```

see: createDirectoryLink

@fn pathIsSymbolicLink
pathIsSymbolicLink :: FilePath -> IO Bool

Returns `True` if the path is a symbolic link, without following it.

Unlike the `does...Exist` predicates, this action throws when the path does
not exist.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-islink"

>>> createDirectoryIfMissing True d
>>> createFileLink "nowhere" (d </> "dangling")
>>> pathIsSymbolicLink (d </> "dangling")
True
>>> doesPathExist (d </> "dangling")
False
>>> pathIsSymbolicLink d
False
>>> pathIsSymbolicLink (d </> "missing")
*** Exception: /tmp/hsdocs-system-directory-islink/missing: pathIsSymbolicLink:getSymbolicLinkStatus: does not exist (No such file or directory)
>>> removePathForcibly d
```

see: getSymbolicLinkTarget

@fn isSymbolicLink
isSymbolicLink :: FilePath -> IO Bool
deprecated: Use pathIsSymbolicLink instead.

Returns `True` if the path is a symbolic link. This is the old name of [[pathIsSymbolicLink]].

Using it produces a deprecation warning.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-isln"

>>> :set -Wno-deprecations
>>> createDirectoryIfMissing True d
>>> createFileLink "x" (d </> "l")
>>> isSymbolicLink (d </> "l")
True
>>> removePathForcibly d
```

see: pathIsSymbolicLink

@fn getSymbolicLinkTarget
getSymbolicLinkTarget :: FilePath -> IO FilePath

Returns the target stored in a symbolic link, without resolving it further.

The result is the text that the link holds, so a relative target stays
relative to the link's directory. The action fails if the path is not a
symbolic link. To follow a chain of links to the end, use
[[canonicalizePath]].

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-readlink"

>>> createDirectoryIfMissing True d
>>> writeFile (d </> "f") ""
>>> createFileLink "f" (d </> "link")
>>> getSymbolicLinkTarget (d </> "link")
"f"
>>> getSymbolicLinkTarget (d </> "f")
*** Exception: /tmp/hsdocs-system-directory-readlink/f: getSymbolicLinkTarget:readSymbolicLink: invalid argument (Invalid argument)
>>> removePathForcibly d
```

see: pathIsSymbolicLink, canonicalizePath

## Permissions

@type Permissions
data Permissions
alias: readable, writable, executable, searchable

Holds the permissions the current user has on a file or directory, as four flags.

The record fields `readable`, `writable`, `executable` and `searchable` are
exported and can be read directly or changed with record update syntax. The
constructor is not exported, so new values start from [[getPermissions]] or
[[emptyPermissions]]. `searchable` applies to directories and means that
the directory can be entered, and `executable` applies to files.
The flags describe the owner bits on POSIX systems. Group and other bits,
ownership and access control lists are outside this type, so use the `unix`
package for full control. The type has instances of `Eq`, `Ord`, `Show` and
`Read`.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-perms"

>>> createDirectoryIfMissing True d
>>> writeFile (d </> "f") ""
>>> getPermissions (d </> "f")
Permissions {readable = True, writable = True, executable = False, searchable = False}
>>> searchable <$> getPermissions d
True
>>> p <- getPermissions (d </> "f")
>>> setPermissions (d </> "f") p { writable = False }
>>> writable <$> getPermissions (d </> "f")
False
>>> removePathForcibly d
```

see: getPermissions, setPermissions

@value emptyPermissions
emptyPermissions :: Permissions

Holds a `Permissions` value with all four flags set to `False`.

It is the starting point for building permissions from scratch with the
`setOwner...` functions.

```haskell
>>> emptyPermissions
Permissions {readable = False, writable = False, executable = False, searchable = False}
>>> setOwnerReadable True (setOwnerWritable True emptyPermissions)
Permissions {readable = True, writable = True, executable = False, searchable = False}
```

see: setOwnerReadable

@fn getPermissions
getPermissions :: FilePath -> IO Permissions

Returns the current user's permissions on a file or directory.

The result reflects what the process can do, which for the owner of the
file is the owner bits. Symbolic links are followed.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-getperm"

>>> createDirectoryIfMissing True d
>>> readable <$> getPermissions d
True
>>> getPermissions (d </> "missing")
*** Exception: /tmp/hsdocs-system-directory-getperm/missing: getPermissions:getFileStatus: does not exist (No such file or directory)
>>> removePathForcibly d
```

see: setPermissions, Permissions

@fn setPermissions
setPermissions :: FilePath -> Permissions -> IO ()

Sets the owner permission bits of a file or directory from a `Permissions` value.

On POSIX systems only the owner read, write and execute bits change, and
`executable` and `searchable` both map to the execute bit. The group and
other bits are left as they are. On Windows only the read-only attribute
can be set.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-setperm"

>>> createDirectoryIfMissing True d
>>> writeFile (d </> "script") ""
>>> p <- getPermissions (d </> "script")
>>> setPermissions (d </> "script") (setOwnerExecutable True p)
>>> executable <$> getPermissions (d </> "script")
True
>>> removePathForcibly d
```

see: getPermissions, copyPermissions

@fn copyPermissions
copyPermissions :: FilePath -> FilePath -> IO ()

Copies the permissions of the first file to the second.

On POSIX systems the whole mode is copied, including the group and other
bits, which [[setPermissions]] cannot set.

```haskell
d :: FilePath
d = "/tmp/hsdocs-system-directory-cpperm"

>>> createDirectoryIfMissing True d
>>> mapM_ (\n -> writeFile (d </> n) "") ["a", "b"]
>>> setPermissions (d </> "a") (setOwnerWritable False emptyPermissions)
>>> copyPermissions (d </> "a") (d </> "b")
>>> getPermissions (d </> "b")
Permissions {readable = False, writable = False, executable = False, searchable = False}
>>> removePathForcibly d
```

see: setPermissions, copyFile

@fn setOwnerReadable
setOwnerReadable :: Bool -> Permissions -> Permissions
setOwnerWritable :: Bool -> Permissions -> Permissions
setOwnerExecutable :: Bool -> Permissions -> Permissions
setOwnerSearchable :: Bool -> Permissions -> Permissions
alias: setOwnerWritable, setOwnerExecutable, setOwnerSearchable

Returns a copy of a `Permissions` value with one flag set to the given value.

These are pure functions that work on the value only. Pass the result to
[[setPermissions]] to change a file. They are the same as record updates
such as `p { readable = b }`, in a form that composes with `.`.

```haskell
>>> setOwnerExecutable True emptyPermissions
Permissions {readable = False, writable = False, executable = True, searchable = False}
>>> (setOwnerSearchable True . setOwnerReadable True) emptyPermissions
Permissions {readable = True, writable = False, executable = False, searchable = True}
>>> writable (setOwnerWritable False (setOwnerWritable True emptyPermissions))
False
```

see: setPermissions, emptyPermissions

## Timestamps

@fn getModificationTime
getModificationTime :: FilePath -> IO UTCTime

Returns the time a file or directory was last modified.

The result is a `UTCTime` from [[data-time:]]. Its precision depends on the
file system and is often finer than a second. Symbolic links are followed.

```haskell
import Data.Time (UTCTime (..), fromGregorian)

d :: FilePath
d = "/tmp/hsdocs-system-directory-mtime"

>>> createDirectoryIfMissing True d
>>> writeFile (d </> "f") ""
>>> setModificationTime (d </> "f") (UTCTime (fromGregorian 2021 6 1) 3600)
>>> getModificationTime (d </> "f")
2021-06-01 01:00:00 UTC
>>> removePathForcibly d
```

To check whether a file changed since it was last read, compare the time
with an earlier result. Comparing it with the current clock is unreliable
on network file systems.

see: setModificationTime, getAccessTime

@fn getAccessTime
getAccessTime :: FilePath -> IO UTCTime

Returns the time a file or directory was last accessed.

Many systems mount file systems with `relatime` or `noatime`, which update
the access time rarely or never, so the value is only a rough hint.

```haskell
import Data.Time (UTCTime (..), fromGregorian)

d :: FilePath
d = "/tmp/hsdocs-system-directory-atime"

>>> createDirectoryIfMissing True d
>>> writeFile (d </> "f") ""
>>> setAccessTime (d </> "f") (UTCTime (fromGregorian 2020 1 2) 0)
>>> getAccessTime (d </> "f")
2020-01-02 00:00:00 UTC
>>> removePathForcibly d
```

see: setAccessTime, getModificationTime

@fn setModificationTime
setModificationTime :: FilePath -> UTCTime -> IO ()

Sets the modification time of a file or directory, leaving the access time unchanged.

The time is truncated to the precision the file system supports.

```haskell
import Data.Time (UTCTime (..), fromGregorian)

d :: FilePath
d = "/tmp/hsdocs-system-directory-setmtime"

>>> createDirectoryIfMissing True d
>>> writeFile (d </> "f") ""
>>> setModificationTime (d </> "f") (UTCTime (fromGregorian 1999 12 31) 0)
>>> getModificationTime (d </> "f")
1999-12-31 00:00:00 UTC
>>> removePathForcibly d
```

see: getModificationTime, setAccessTime

@fn setAccessTime
setAccessTime :: FilePath -> UTCTime -> IO ()

Sets the access time of a file or directory, leaving the modification time unchanged.

```haskell
import Data.Time (UTCTime (..), fromGregorian)

d :: FilePath
d = "/tmp/hsdocs-system-directory-setatime"

>>> createDirectoryIfMissing True d
>>> writeFile (d </> "f") ""
>>> setModificationTime (d </> "f") (UTCTime (fromGregorian 2000 1 1) 0)
>>> setAccessTime (d </> "f") (UTCTime (fromGregorian 2010 1 1) 0)
>>> getAccessTime (d </> "f")
2010-01-01 00:00:00 UTC
>>> getModificationTime (d </> "f")
2000-01-01 00:00:00 UTC
>>> removePathForcibly d
```

see: getAccessTime, setModificationTime

## XDG types

@type XdgDirectory
data XdgDirectory = XdgData | XdgConfig | XdgCache | XdgState
alias: XdgData, XdgConfig, XdgCache, XdgState

Names one of the per-user base directories of the XDG Base Directory specification.

`XdgData` holds data files the application installs or creates,
`XdgConfig` holds configuration, `XdgCache` holds files that can be
deleted and recreated, and `XdgState` holds state that should survive a
restart but is not worth backing up, such as history files. `XdgState` was
added in directory 1.3.7.0. The type has instances of `Eq`, `Ord`, `Enum`,
`Bounded`, `Show` and `Read`.

```haskell
>>> [minBound .. maxBound] :: [XdgDirectory]
[XdgData,XdgConfig,XdgCache,XdgState]
>>> home <- getHomeDirectory
>>> (== home </> ".local/state/app") <$> getXdgDirectory XdgState "app"
True
```

see: getXdgDirectory

@type XdgDirectoryList
data XdgDirectoryList = XdgDataDirs | XdgConfigDirs
alias: XdgDataDirs, XdgConfigDirs

Names one of the system-wide search paths of the XDG Base Directory specification.

The type has instances of `Eq`, `Ord`, `Enum`, `Bounded`, `Show` and `Read`.

```haskell
>>> [minBound .. maxBound] :: [XdgDirectoryList]
[XdgDataDirs,XdgConfigDirs]
```

see: getXdgDirectoryList
