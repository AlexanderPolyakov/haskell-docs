---
title: System.FilePath
summary: Pure functions for splitting, joining and changing file paths as strings.
group: System
order: 11
module: System.FilePath
package: filepath
imports: import System.FilePath
links: system-directory
---

`System.FilePath` manipulates file paths as plain strings. It comes from the
`filepath` package, which ships with GHC. None of its functions touch the
file system, so they are pure, apart from [[getSearchPath]]. To check whether
a path exists, create directories or list them, use [[system-directory:]].

```haskell
>>> "/home/ana" </> "notes" </> "todo" <.> "txt"
"/home/ana/notes/todo.txt"
>>> takeExtension "/var/log/syslog.1.gz"
".gz"
>>> splitFileName "/etc/hosts"
("/etc/","hosts")
```

The module is usually imported unqualified. It re-exports either
`System.FilePath.Posix` or `System.FilePath.Windows` depending on the platform
the program is compiled for. This page documents the POSIX behaviour, where
`/` is the only path separator and there are no drive letters. Both modules
can be imported directly when a program has to handle paths for the other
platform.

`FilePath` is a synonym for `String`, so paths support every list function,
and all the functions here work on `String` values. The `filepath` package
also has a newer `OsPath` type in `System.OsPath`, which stores paths in the
platform's native encoding. The `String`-based API remains the one used by
`base`, `directory` and `process`.

The functions treat a path as a sequence of components separated by `/`.
The last component is the *file name*, which splits into the *base name* and
the *extension*. Everything before the file name is the *directory*.

| function | result for `/dir/archive.tar.gz` |
|---|---|
| [[takeDirectory]] | `/dir` |
| [[takeFileName]] | `archive.tar.gz` |
| [[takeBaseName]] | `archive.tar` |
| [[takeExtension]] | `.gz` |
| [[takeExtensions]] | `.tar.gz` |

Most functions come in families named `split*`, `take*`, `drop*`,
`replace*` and `has*` for each part of the path, and each family follows the
same pattern. The functions are total and do not normalise their input, so
`a//b` and `a/./b` are treated as written. Use [[normalise]] or
[[equalFilePath]] when you need to compare paths.

@type FilePath
type FilePath = String
module: Prelude

Represents a file path, as a synonym for `String`.

The Prelude exports the synonym, and `System.FilePath` re-exports it. Because
it is a plain `String`, the type checker does not distinguish a path from any
other text. On POSIX systems GHC converts a `FilePath` to bytes using the
file system encoding (normally UTF-8) when it calls the operating system.

```haskell
>>> let p = "/tmp/data.csv" :: FilePath
>>> length p
13
>>> takeFileName p
"data.csv"
```

see: </>

## Separators

@value pathSeparator
pathSeparator :: Char

Holds the character that separates path components, which is `'/'` on POSIX.

On Windows it is `'\\'`, although Windows also accepts `'/'`.

```haskell
>>> pathSeparator
'/'
>>> ["usr", "bin"] == splitDirectories ("usr" ++ [pathSeparator] ++ "bin")
True
```

see: pathSeparators, isPathSeparator

@value pathSeparators
pathSeparators :: [Char]

Holds every character that the platform accepts as a path separator, which on POSIX is only `'/'`.

```haskell
>>> pathSeparators
"/"
```

see: pathSeparator, isPathSeparator

@fn isPathSeparator
isPathSeparator :: Char -> Bool

Returns `True` if the character is one of the [[pathSeparators]].

On POSIX a backslash is an ordinary character that can appear inside a file
name.

```haskell
>>> isPathSeparator '/'
True
>>> isPathSeparator '\\'
False
>>> break isPathSeparator "usr/bin"
("usr","/bin")
```

see: pathSeparators

@value extSeparator
extSeparator :: Char

Holds the character that starts a file extension, `'.'`.

```haskell
>>> extSeparator
'.'
```

see: isExtSeparator

@fn isExtSeparator
isExtSeparator :: Char -> Bool

Returns `True` if the character is the extension separator `'.'`.

```haskell
>>> isExtSeparator '.'
True
>>> filter isExtSeparator "a.tar.gz"
".."
```

see: extSeparator

@value searchPathSeparator
searchPathSeparator :: Char

Holds the character that separates entries in the `PATH` environment variable, which is `':'` on POSIX.

On Windows it is `';'`.

```haskell
>>> searchPathSeparator
':'
```

see: splitSearchPath, isSearchPathSeparator

@fn isSearchPathSeparator
isSearchPathSeparator :: Char -> Bool

Returns `True` if the character is the [[searchPathSeparator]].

```haskell
>>> isSearchPathSeparator ':'
True
>>> isSearchPathSeparator ';'
False
```

see: searchPathSeparator

## Search path

@fn splitSearchPath
splitSearchPath :: String -> [FilePath]

Splits a string in the format of the `PATH` environment variable into its directories.

On POSIX an empty entry means the current directory and becomes `"."`,
following the shell's rules. An empty string therefore gives `["."]`.

```haskell
>>> splitSearchPath "/usr/bin:/bin"
["/usr/bin","/bin"]
>>> splitSearchPath "/usr/bin::/opt/bin"
["/usr/bin",".","/opt/bin"]
>>> splitSearchPath ""
["."]
```

see: getSearchPath

@fn getSearchPath
getSearchPath :: IO [FilePath]

Reads the `PATH` environment variable and splits it with [[splitSearchPath]].

If `PATH` is not set, the action throws an `IOError`. To find an executable on
the search path, use `findExecutable` from [[system-directory:]].

```haskell
>>> dirs <- getSearchPath
>>> all (not . null) dirs
True
```

see: splitSearchPath

## Extensions

@fn splitExtension
splitExtension :: FilePath -> (String, String)

Splits a path into everything before the last extension and the extension, including its dot.

Only the file name is searched for a dot, so a dot in a directory name does
not count. A file name that starts with a dot, such as `.bashrc`, is treated
as all extension. Concatenating the two parts gives back the original path.

```haskell
>>> splitExtension "/dir/file.tar.gz"
("/dir/file.tar",".gz")
>>> splitExtension "/dir.d/file"
("/dir.d/file","")
>>> splitExtension ".bashrc"
("",".bashrc")
>>> splitExtension "file."
("file",".")
```

see: takeExtension, splitExtensions

@fn takeExtension
takeExtension :: FilePath -> String

Returns the last extension of a path, including the dot, or the empty string if there is none.

```haskell
>>> takeExtension "report.pdf"
".pdf"
>>> takeExtension "a/b.c.d"
".d"
>>> takeExtension "Makefile"
""
```

To compare extensions without the dot, use [[isExtensionOf]].

see: splitExtension, takeExtensions

@fn replaceExtension
replaceExtension :: FilePath -> String -> FilePath
alias: -<.>

Replaces the last extension of a path, and adds one if there is none.

The new extension may be given with or without a leading dot. An empty
extension removes the old one. `-<.>` is the operator form, with the same
fixity as [[<.>]], so it reads like a shell substitution.

```haskell
>>> replaceExtension "a/b.txt" "md"
"a/b.md"
>>> "file.tar.gz" -<.> "zip"
"file.tar.zip"
>>> replaceExtension "a/b.txt" ""
"a/b"
>>> "README" -<.> ".md"
"README.md"
```

see: addExtension, replaceExtensions

@fn dropExtension
dropExtension :: FilePath -> FilePath

Removes the last extension of a path.

```haskell
>>> dropExtension "a/b.tar.gz"
"a/b.tar"
>>> dropExtension "a/b"
"a/b"
```

see: dropExtensions, splitExtension

@fn addExtension
addExtension :: FilePath -> String -> FilePath
alias: <.>

Appends an extension to a path, adding the dot if the extension does not start with one.

The existing extension is kept, so `"a.tar" <.> "gz"` is `"a.tar.gz"`. An
empty extension leaves the path unchanged. `<.>` is the operator form, with
fixity `infixr 7`, so it binds more tightly than [[</>]].

```haskell
>>> "file" <.> "txt"
"file.txt"
>>> addExtension "file" ".txt"
"file.txt"
>>> "dir" </> "file.tar" <.> "gz"
"dir/file.tar.gz"
>>> addExtension "file" ""
"file"
```

see: replaceExtension

@fn hasExtension
hasExtension :: FilePath -> Bool

Returns `True` if the file name part of a path has an extension.

```haskell
>>> hasExtension "a/b.txt"
True
>>> hasExtension "a.d/b"
False
```

see: takeExtension

@fn isExtensionOf
isExtensionOf :: String -> FilePath -> Bool

Returns `True` if the path ends with the given extension, which may be written with or without its dot.

The extension can contain several parts, and it has to match whole parts at
the end of the file name.

```haskell
>>> isExtensionOf "gz" "a.tar.gz"
True
>>> isExtensionOf ".tar.gz" "a.tar.gz"
True
>>> isExtensionOf "tar" "a.tar.gz"
False
>>> isExtensionOf "z" "a.tar.gz"
False
```

see: stripExtension, takeExtension

@fn stripExtension
stripExtension :: String -> FilePath -> Maybe FilePath

Removes the given extension from the end of a path, or returns `Nothing` if the path does not end with it.

As with [[isExtensionOf]], the dot is optional and the extension may have
several parts. An empty extension always matches.

```haskell
>>> stripExtension "gz" "a.tar.gz"
Just "a.tar"
>>> stripExtension ".tar.gz" "a.tar.gz"
Just "a"
>>> stripExtension "zip" "a.tar.gz"
Nothing
```

see: isExtensionOf, dropExtension

@fn splitExtensions
splitExtensions :: FilePath -> (FilePath, String)

Splits a path into everything before the first dot of the file name and all the extensions.

```haskell
>>> splitExtensions "a/b.tar.gz"
("a/b",".tar.gz")
>>> splitExtensions "a.d/b"
("a.d/b","")
```

see: splitExtension, takeExtensions

@fn takeExtensions
takeExtensions :: FilePath -> String

Returns all the extensions of a path, from the first dot in the file name.

```haskell
>>> takeExtensions "a/b.tar.gz"
".tar.gz"
>>> takeExtensions "a/b"
""
```

see: takeExtension, splitExtensions

@fn dropExtensions
dropExtensions :: FilePath -> FilePath

Removes all the extensions of a path.

```haskell
>>> dropExtensions "a/b.tar.gz"
"a/b"
>>> dropExtensions "v1.2/notes"
"v1.2/notes"
```

see: dropExtension, splitExtensions

@fn replaceExtensions
replaceExtensions :: FilePath -> String -> FilePath

Replaces all the extensions of a path with a new one.

```haskell
>>> replaceExtensions "a/b.tar.gz" "zip"
"a/b.zip"
>>> replaceExtensions "a/b.tar.gz" ""
"a/b"
```

see: replaceExtension

## File names and directories

@fn splitFileName
splitFileName :: FilePath -> (String, String)

Splits a path into the directory and the file name.

The directory keeps its trailing separator, so concatenating the two parts
gives back the original path. A path with no directory gets `"./"`, and a path
that ends with a separator has an empty file name.

```haskell
>>> splitFileName "/dir/file.txt"
("/dir/","file.txt")
>>> splitFileName "file.txt"
("./","file.txt")
>>> splitFileName "/dir/"
("/dir/","")
```

see: takeFileName, takeDirectory

@fn takeFileName
takeFileName :: FilePath -> FilePath

Returns the last component of a path, which is empty if the path ends with a separator.

```haskell
>>> takeFileName "/dir/file.txt"
"file.txt"
>>> takeFileName "file.txt"
"file.txt"
>>> takeFileName "/dir/"
""
```

If you want the last directory name of a path like `/dir/`, apply
[[dropTrailingPathSeparator]] first.

see: splitFileName, takeBaseName

@fn replaceFileName
replaceFileName :: FilePath -> String -> FilePath

Replaces the file name of a path, keeping the directory.

```haskell
>>> replaceFileName "/dir/a.txt" "b.md"
"/dir/b.md"
>>> replaceFileName "a.txt" "b.md"
"b.md"
```

see: takeFileName, replaceBaseName

@fn dropFileName
dropFileName :: FilePath -> FilePath

Removes the file name of a path and returns the directory with its trailing separator.

Unlike [[takeDirectory]], the result keeps the trailing `/` and is `"./"`
for a bare file name.

```haskell
>>> dropFileName "/dir/a.txt"
"/dir/"
>>> dropFileName "a.txt"
"./"
```

see: takeDirectory, splitFileName

@fn takeBaseName
takeBaseName :: FilePath -> String

Returns the file name of a path without its last extension.

Only the last extension is removed. Use `dropExtensions . takeFileName` to
remove all of them.

```haskell
>>> takeBaseName "/dir/report.pdf"
"report"
>>> takeBaseName "/dir/a.tar.gz"
"a.tar"
>>> takeBaseName "/dir/"
""
```

see: takeFileName, replaceBaseName

@fn replaceBaseName
replaceBaseName :: FilePath -> String -> FilePath

Replaces the base name of a path, keeping the directory and the last extension.

```haskell
>>> replaceBaseName "/dir/old.txt" "new"
"/dir/new.txt"
>>> replaceBaseName "/dir/a.tar.gz" "b"
"/dir/b.gz"
```

see: takeBaseName, replaceFileName

@fn takeDirectory
takeDirectory :: FilePath -> FilePath

Returns the directory part of a path, without a trailing separator.

A path with no directory gives `"."`. A path that ends with a separator
gives the path itself without the separator, so `takeDirectory` on a
directory path does not return its parent. The root stays `"/"`.

```haskell
>>> takeDirectory "/dir/a.txt"
"/dir"
>>> takeDirectory "a.txt"
"."
>>> takeDirectory "/dir/sub/"
"/dir/sub"
>>> takeDirectory "/"
"/"
```

see: dropFileName, takeFileName

@fn replaceDirectory
replaceDirectory :: FilePath -> String -> FilePath

Replaces the directory part of a path, keeping the file name.

```haskell
>>> replaceDirectory "/old/a.txt" "/new"
"/new/a.txt"
>>> replaceDirectory "a.txt" "out"
"out/a.txt"
```

see: takeDirectory, replaceFileName

## Joining and splitting

@fn </>
(</>) :: FilePath -> FilePath -> FilePath
alias: combine

Joins two paths with a separator, unless the second path is absolute, in which case it returns the second path.

The separator is added only when the first path does not already end with
one. If either path is empty, the result is the other path. `combine` is the
same function under a name, and `</>` has fixity `infixr 5`.

The rule for absolute paths matches Python's `os.path.join` and Rust's
`Path::join`, and it means that joining a base directory with a path from
untrusted input can escape the base directory. Check the second path with
[[isRelative]] first in that case.

```haskell
>>> "/usr" </> "lib"
"/usr/lib"
>>> "/usr/" </> "lib"
"/usr/lib"
>>> "/usr" </> "/etc"
"/etc"
>>> combine "" "a"
"a"
```

see: joinPath, splitPath

@fn joinPath
joinPath :: [FilePath] -> FilePath

Joins a list of path components with [[</>]].

The same rule for absolute components applies, so a later absolute
component discards everything before it.

```haskell
>>> joinPath ["/usr", "local", "bin"]
"/usr/local/bin"
>>> joinPath ["a/", "b"]
"a/b"
>>> joinPath []
""
```

see: </>, splitPath, splitDirectories

@fn splitPath
splitPath :: FilePath -> [FilePath]

Splits a path into its components, each keeping its trailing separators.

Concatenating the result gives back the original path, which makes this the
inverse of `concat`. Use [[splitDirectories]] if you want the components
without separators.

```haskell
>>> splitPath "/usr/local/bin"
["/","usr/","local/","bin"]
>>> splitPath "a//b/"
["a//","b/"]
>>> splitPath ""
[]
```

see: splitDirectories, joinPath

@fn splitDirectories
splitDirectories :: FilePath -> [FilePath]

Splits a path into its components without separators, keeping a leading `"/"` for an absolute path.

Repeated and trailing separators produce no empty components. [[joinPath]]
on the result gives an equivalent path.

```haskell
>>> splitDirectories "/usr/local/bin"
["/","usr","local","bin"]
>>> splitDirectories "a//b/"
["a","b"]
>>> joinPath (splitDirectories "/usr//local/")
"/usr/local"
```

see: splitPath, joinPath

## Trailing separators

@fn hasTrailingPathSeparator
hasTrailingPathSeparator :: FilePath -> Bool

Returns `True` if a path ends with a separator.

```haskell
>>> hasTrailingPathSeparator "dir/"
True
>>> hasTrailingPathSeparator "dir"
False
```

see: addTrailingPathSeparator, dropTrailingPathSeparator

@fn addTrailingPathSeparator
addTrailingPathSeparator :: FilePath -> FilePath

Adds a separator to the end of a path unless it already ends with one.

```haskell
>>> addTrailingPathSeparator "dir"
"dir/"
>>> addTrailingPathSeparator "dir/"
"dir/"
```

see: dropTrailingPathSeparator

@fn dropTrailingPathSeparator
dropTrailingPathSeparator :: FilePath -> FilePath

Removes all separators from the end of a path, except that the root `"/"` stays as it is.

```haskell
>>> dropTrailingPathSeparator "dir//"
"dir"
>>> dropTrailingPathSeparator "/"
"/"
>>> takeFileName (dropTrailingPathSeparator "/home/ana/")
"ana"
```

see: addTrailingPathSeparator

## Drives

On POSIX the *drive* of an absolute path is its leading run of slashes, and a
relative path has an empty drive. The functions exist so that code written for
Windows drive letters and UNC shares also compiles on POSIX.

@fn splitDrive
splitDrive :: FilePath -> (FilePath, FilePath)

Splits a path into its drive and the rest, which on POSIX means the leading slashes and the remainder.

```haskell
>>> splitDrive "/usr/bin"
("/","usr/bin")
>>> splitDrive "//host/share"
("//","host/share")
>>> splitDrive "usr/bin"
("","usr/bin")
```

see: takeDrive, joinDrive

@fn joinDrive
joinDrive :: FilePath -> FilePath -> FilePath

Joins a drive and the rest of a path, the inverse of [[splitDrive]].

```haskell
>>> joinDrive "/" "usr/bin"
"/usr/bin"
>>> uncurry joinDrive (splitDrive "/etc/hosts")
"/etc/hosts"
```

see: splitDrive

@fn takeDrive
takeDrive :: FilePath -> FilePath

Returns the drive of a path, which on POSIX is its leading slashes.

```haskell
>>> takeDrive "/usr"
"/"
>>> takeDrive "usr"
""
```

see: splitDrive, dropDrive

@fn dropDrive
dropDrive :: FilePath -> FilePath

Removes the drive from a path, which on POSIX turns an absolute path into a relative one.

```haskell
>>> dropDrive "/usr/bin"
"usr/bin"
>>> dropDrive "usr/bin"
"usr/bin"
```

see: takeDrive

@fn hasDrive
hasDrive :: FilePath -> Bool

Returns `True` if a path has a drive, which on POSIX means it starts with a slash.

```haskell
>>> hasDrive "/usr"
True
>>> hasDrive "usr"
False
```

see: isDrive, isAbsolute

@fn isDrive
isDrive :: FilePath -> Bool

Returns `True` if a path consists of a drive and nothing else, which on POSIX means it is made of slashes only.

```haskell
>>> isDrive "/"
True
>>> isDrive "//"
True
>>> isDrive "/usr"
False
```

see: hasDrive

## Normalisation and comparison

@fn normalise
normalise :: FilePath -> FilePath

Cleans up a path by collapsing repeated separators and removing `.` components.

The function does not resolve `..`, because on a file system with symbolic
links `a/b/..` is not always `a`. A trailing separator is kept. A path made
only of `.` components normalises to `"."`. To resolve `..` and symbolic
links against the real file system, use `canonicalizePath` from
[[system-directory:]].

```haskell
>>> normalise "/a//b/./c/"
"/a/b/c/"
>>> normalise "/a/b/../c"
"/a/b/../c"
>>> normalise "./a"
"a"
>>> normalise "."
"."
```

see: equalFilePath, makeRelative

@fn equalFilePath
equalFilePath :: FilePath -> FilePath -> Bool

Returns `True` if two paths are equal after normalisation and after removing trailing separators.

The comparison is textual and case-sensitive on POSIX. It does not consult the
file system, so paths that differ by `..` or by a symbolic link compare as
different.

```haskell
>>> equalFilePath "a/b" "a//b/"
True
>>> equalFilePath "./a" "a"
True
>>> equalFilePath "a/b" "a/c/../b"
False
>>> equalFilePath "a/b" "A/B"
False
```

see: normalise

@fn makeRelative
makeRelative :: FilePath -> FilePath -> FilePath

Expresses the second path relative to the first, if the second is inside the first, and otherwise returns it unchanged.

`makeRelative root path` never produces `..` components. If *path* is not
under *root*, the result is *path* as given. If the two paths are equal, the
result is `"."`. The comparison is textual, as in [[equalFilePath]].

```haskell
>>> makeRelative "/home/ana" "/home/ana/docs/a.txt"
"docs/a.txt"
>>> makeRelative "/home/ana" "/etc/passwd"
"/etc/passwd"
>>> makeRelative "/home/ana" "/home/ana/"
"."
```

`makeRelativeToCurrentDirectory` in [[system-directory:]] combines this
with the current directory.

see: normalise, </>

## Path properties

@fn isRelative
isRelative :: FilePath -> Bool
alias: isAbsolute

Returns `True` if a path is relative. `isAbsolute` returns `True` if it is absolute.

On POSIX a path is absolute when it starts with `/`. The empty string counts
as relative. The functions look only at the text, so a path starting with `~`
is relative, because the shell, not the operating system, expands `~`.

```haskell
>>> isRelative "a/b"
True
>>> isAbsolute "/a/b"
True
>>> isRelative "~/notes"
True
>>> isRelative ""
True
```

see: hasDrive, </>

@fn isValid
isValid :: FilePath -> Bool

Returns `True` if a path is syntactically valid, which on POSIX means it is not empty and contains no NUL character.

```haskell
>>> isValid "a/b"
True
>>> isValid ""
False
>>> isValid "a\0b"
False
```

see: makeValid

@fn makeValid
makeValid :: FilePath -> FilePath

Turns any string into a valid path by replacing NUL characters with `_` and the empty string with `"_"`.

A path that is already valid is returned unchanged.

```haskell
>>> makeValid "a/b"
"a/b"
>>> makeValid "a\0b"
"a_b"
>>> makeValid ""
"_"
```

see: isValid
