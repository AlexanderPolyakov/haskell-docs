---
title: GHC, GHCi and Cabal
summary: Compiling with ghc, running scripts with runghc, the GHCi commands, Cabal projects and warning flags.
group: Getting started
order: 4
---

GHC is the Haskell compiler, and it comes with GHCi, an interactive
interpreter that shares its front end, and `runghc`, which runs a source
file without producing an executable. Cabal is the build tool and package
manager. It reads a `.cabal` file that describes a package, downloads the
dependencies from Hackage and calls GHC to build it.

Most people install GHC and Cabal with GHCup, which can keep several GHC
versions side by side. These docs describe GHC 9.6.7 with Cabal 3.10.

```sh
ghcup install ghc 9.6.7
ghcup set ghc 9.6.7
ghcup install cabal
ghc --version
```

## Running a file

`runghc` (also installed as `runhaskell`) interprets a file and runs its
`main`. Arguments after the file name are passed to the program. A file
with no `module` header is the `Main` module.

```haskell no-test
-- hello.hs
import System.Environment (getArgs)

main :: IO ()
main = do
  args <- getArgs
  putStrLn ("Hello, " ++ unwords args)
```

```sh
$ runghc hello.hs world
Hello, world
```

`ghc -e` evaluates one expression, which makes it usable in shell scripts.

```sh
$ ghc -e 'sum [1 .. 100]'
5050
```

Only the packages installed with GHC, such as `base`, `containers`,
`text` and `mtl`, are available to `runghc`, `ghc` and `ghci` without a
Cabal project. Other packages have to be declared in a `.cabal` file.

## Compiling with ghc

`ghc Main.hs` compiles `Main.hs` and every module it imports, looking for
the module `Data.Foo` in the file `Data/Foo.hs` relative to the current
directory, and links an executable named after the main file.

```sh
$ ghc -O2 -Wall -o hello hello.hs
[1 of 2] Compiling Main             ( hello.hs, hello.o )
[2 of 2] Linking hello
$ ./hello world
Hello, world
```

The flags below are the ones you are most likely to need.

| flag | effect |
|---|---|
| `-o file` | names the executable |
| `-O0`, `-O1` (`-O`), `-O2` | sets the optimisation level, which is `-O0` by default |
| `-Wall` | turns on the warnings described in [[tooling#warnings]] |
| `-Werror` | turns every warning into an error |
| `-isrc` | adds `src` to the directories searched for imported modules |
| `-outputdir dir` | puts the `.o` and `.hi` files in *dir* |
| `-threaded` | links the multi-threaded runtime, which is needed to use several cores |
| `-rtsopts` | allows run-time system options on the command line, such as `+RTS -s -RTS` |
| `-prof` | builds with profiling, which needs profiling versions of all libraries |
| `-XExtension` | enables a language extension for all files, like a `LANGUAGE` pragma |
| `-fforce-recomp` | recompiles every module even if it has not changed |
| `-fno-code` | type checks without generating code, which is the fastest way to check a file |
| `-ddump-simpl` | prints GHC's Core intermediate language after optimisation |

GHC compiles each module to an object file `.o` and an interface file
`.hi`, and it recompiles a module only when it or one of its dependencies
changed. Without a Cabal project these files are written next to the
sources, so `-outputdir` is useful for keeping the source tree clean.

A program compiled with `-rtsopts` accepts run-time system options between
`+RTS` and `-RTS`. `+RTS -s` prints allocation, garbage collection and
timing statistics when the program ends, and `+RTS -N` (with `-threaded`)
runs Haskell threads on all cores.

```sh
$ ghc -O2 -threaded -rtsopts Main.hs
$ ./Main +RTS -N -s -RTS
```

## GHCi

`ghci` starts an interactive session. It evaluates expressions, prints
their values with `show`, and runs `IO` actions. The default language in
GHCi is `GHC2021`, the same as in `ghc`.

```sh
$ ghci
GHCi, version 9.6.7: https://www.haskell.org/ghc/  :? for help
ghci> 1 + 2
3
ghci> :q
Leaving GHCi.
```

`ghci File.hs` loads a file and its imports, and the names it defines are
in scope at the prompt, including those the module does not export.
`ghci` without arguments in a directory that contains a `.ghci` file
first runs the commands in that file.

### Commands

GHCi commands start with a colon and may be abbreviated to any unique
prefix, so `:t` is `:type` and `:r` is `:reload`.

| command | effect |
|---|---|
| `:type expr`, `:t` | shows the type of an expression |
| `:type +d expr` | shows the type with defaulting applied, so `Foldable t` becomes a list |
| `:info name`, `:i` | shows the definition of a type, class or function and the instances in scope |
| `:kind type`, `:k` | shows the kind of a type |
| `:load File.hs`, `:l` | loads a file and the modules it imports, and clears previous bindings |
| `:reload`, `:r` | reloads the loaded files after you edit them |
| `:browse Module` | lists the names a module exports, with their types |
| `:module + Module`, `:m` | adds a module to the scope, like `import` |
| `:set -XExtension` | enables a language extension |
| `:set -Wall` | turns on warnings for code you type and load |
| `:set +t` | prints the type after every evaluated expression |
| `:set +s` | prints time and allocation after every evaluated expression |
| `:sprint name` | shows how much of a value has been evaluated, without evaluating more |
| `:main arg ...` | runs `main` with the given command-line arguments |
| `:{` and `:}` | start and end a multi-line input |
| `:doc name` | shows the Haddock documentation, if the library was built with it |
| `:!command` | runs a shell command |
| `:show imports` | lists the imports in effect |
| `:quit`, `:q` | exits |

`:type` and `:info` are the commands you will use most. `:type` works on
any expression, and `:info` on a class lists its methods and every
instance in scope.

```haskell
>>> :t map
map :: (a -> b) -> [a] -> [b]
>>> :t map show
map show :: Show a => [a] -> [String]
>>> :t +d foldr
foldr :: (a -> b -> b) -> b -> [a] -> b
>>> :k Maybe
Maybe :: * -> *
>>> :k Either String
Either String :: * -> *
>>> :i Ordering
type Ordering :: *
data Ordering = LT | EQ | GT
  	-- Defined in ‘GHC.Types’
instance Monoid Ordering -- Defined in ‘GHC.Base’
instance Semigroup Ordering -- Defined in ‘GHC.Base’
instance Bounded Ordering -- Defined in ‘GHC.Enum’
instance Read Ordering -- Defined in ‘GHC.Read’
instance Enum Ordering -- Defined in ‘GHC.Enum’
instance Show Ordering -- Defined in ‘GHC.Show’
instance Eq Ordering -- Defined in ‘GHC.Classes’
instance Ord Ordering -- Defined in ‘GHC.Classes’
```

GHCi prints the kind `Type` as `*`. Both names mean the kind of ordinary
types.

The last value evaluated at the prompt is bound to `it`.

```text
ghci> 6 * 7
42
ghci> it + 1
43
```

### Bindings and IO at the prompt

At the prompt you bind a value with `let` or with a plain equation, and
you run an `IO` action and bind its result with `<-`, as in a `do` block.
A later binding of the same name shadows the earlier one. To enter a
definition that spans several lines, put it between `:{` and `:}`.

```haskell
>>> x = 10
>>> let y = x * 2
>>> line <- pure "from IO"
>>> (y, line)
(20,"from IO")
>>> :{
>>> fact :: Integer -> Integer
>>> fact 0 = 1
>>> fact n = n * fact (n - 1)
>>> :}
>>> fact 20
2432902008176640000
```

### Inspecting evaluation

`:sprint` prints a value as far as it has been evaluated, with `_` for
parts that are still unevaluated thunks. The value must have a
monomorphic type, because a polymorphic binding is recomputed at each use
and is never evaluated in place.

```haskell
>>> let xs = map (* 2) [1 .. 5] :: [Int]
>>> :sprint xs
xs = _
>>> head xs
2
>>> :sprint xs
xs = 2 : _
>>> length xs
5
>>> :sprint xs
xs = [2,_,_,_,_]
```

`length` evaluates the list's spine but none of its elements. See
[[laziness:]].

## Cabal

A Cabal *package* is a directory with a `.cabal` file that declares one
library, any number of executables and test suites, their source
directories and their dependencies. Dependencies are downloaded from
Hackage, the central package repository, and built into a store that is
shared between projects.

`cabal init` creates a package in the current directory. Without options
it asks questions, and with `--non-interactive` it uses defaults.

```sh
$ mkdir hello && cd hello
$ cabal init --non-interactive --exe
$ cabal run
Hello, Haskell!
```

The commands below cover most daily work. They operate on the package in
the current directory.

| command | effect |
|---|---|
| `cabal update` | downloads the current package index from Hackage, needed once before the first build and again to see new versions |
| `cabal build` | builds all components, downloading and building dependencies first |
| `cabal run [exe] -- args` | builds and runs an executable, passing the arguments after `--` |
| `cabal repl [component]` | starts GHCi with the component's modules and dependencies in scope |
| `cabal test` | builds and runs the test suites |
| `cabal bench` | builds and runs the benchmarks |
| `cabal install` | builds the executables and copies them to `~/.local/bin` (or `~/.cabal/bin`) |
| `cabal clean` | deletes the build directory `dist-newstyle` |
| `cabal freeze` | writes the exact dependency versions to `cabal.project.freeze` |
| `cabal list pkg` | searches the package index |
| `cabal check` | reports problems that would stop the package being uploaded to Hackage |

`cabal repl` is the usual way to use GHCi on a project, because plain
`ghci` does not know the package's dependencies, source directories or
extensions. For a one-off experiment with a package from Hackage, `cabal
repl --build-depends` starts GHCi with that package available, without a
project.

```sh
$ cabal repl --build-depends split
ghci> import Data.List.Split
ghci> splitOn "," "a,b,c"
["a","b","c"]
```

### The .cabal file

The following file describes a package with one executable. Fields are
`name: value` pairs, and indentation groups them into *stanzas*.

```text
cabal-version:      3.0
name:               hello
version:            0.1.0.0
synopsis:           Prints a greeting.
license:            BSD-3-Clause
build-type:         Simple

common warnings
    ghc-options:      -Wall -Wcompat

executable hello
    import:           warnings
    main-is:          Main.hs
    hs-source-dirs:   app
    build-depends:    base ^>=4.18, containers ^>=0.6, text ^>=2.0
    default-language: GHC2021
```

The fields and stanzas mean the following.

| field | meaning |
|---|---|
| `cabal-version` | the version of the file format, which must be the first line |
| `name`, `version` | the package name and version |
| `common warnings` | a named group of fields that other stanzas include with `import:` |
| `executable hello` | an executable called `hello` |
| `main-is` | the file that contains the `Main` module |
| `hs-source-dirs` | the directories that hold the source files |
| `build-depends` | the packages this component uses, with version bounds |
| `default-language` | `GHC2021` or `Haskell2010`, the language for all modules of the component |
| `ghc-options` | flags passed to GHC for every module |
| `other-modules` | modules of the component besides the main one, which must all be listed |
| `default-extensions` | extensions enabled for every module, like a `LANGUAGE` pragma in each file |

`^>=4.18` means "at least 4.18 and below 4.19", which accepts every minor
release of `base` 4.18. Each package you import from must be in
`build-depends`, including boot packages such as `containers` and `text`.
GHC reports a hidden package if it is missing.

A package with a library, an executable that uses it, and a test suite
looks like this.

```text
cabal-version:      3.0
name:               shapes
version:            0.1.0.0
build-type:         Simple

common shared
    default-language: GHC2021
    ghc-options:      -Wall
    build-depends:    base ^>=4.18

library
    import:           shared
    hs-source-dirs:   src
    exposed-modules:  Shapes
    other-modules:    Shapes.Internal
    build-depends:    containers ^>=0.6

executable shapes
    import:           shared
    hs-source-dirs:   app
    main-is:          Main.hs
    build-depends:    shapes

test-suite shapes-test
    import:           shared
    type:             exitcode-stdio-1.0
    hs-source-dirs:   test
    main-is:          Spec.hs
    build-depends:    shapes
```

`exposed-modules` lists the modules that users of the library can import,
and `other-modules` lists the internal ones. A test suite of type
`exitcode-stdio-1.0` is a program that fails the test run by exiting with
a non-zero status.

### Projects

A `cabal.project` file in a directory groups several packages into one
project and sets options for all of them. Without one, Cabal treats the
package in the current directory as the whole project.

```text
packages: core/ app/

package *
    ghc-options: -Wall
```

## Warnings

GHC prints few warnings by default. `-Wall` turns on most of the useful
ones, and nearly every project builds with it. Common warnings in
`-Wall` include the following.

| flag | warns about |
|---|---|
| `-Wincomplete-patterns` | a `case` or a function whose patterns do not cover every constructor |
| `-Wincomplete-uni-patterns` | a lambda or pattern binding such as `let Just x = m` that can fail |
| `-Wmissing-signatures` | a top-level definition without a type signature |
| `-Wunused-imports` | an import from which nothing is used |
| `-Wunused-local-binds`, `-Wunused-matches` | local bindings and pattern variables that are never used |
| `-Wname-shadowing` | a local name that hides another name in scope |
| `-Wtype-defaults` | a numeric type chosen by defaulting, such as `Integer` for a literal |
| `-Woverlapping-patterns` | an equation or `case` branch that can never match |
| `-Wunused-do-bind` | a `do` statement whose non-`()` result is discarded |
| `-Wtabs` | tab characters in source |

For example, this module compiles but has two problems that `-Wall`
reports.

```haskell no-test
module Main where

import Data.List

first :: Maybe Int -> Int
first (Just x) = x

main :: IO ()
main = print (first (Just 1))
```

```text
$ ghc -Wall Main.hs
Main.hs:3:1: warning: [-Wunused-imports]
    The import of ‘Data.List’ is redundant
...
Main.hs:6:1: warning: [GHC-62161] [-Wincomplete-patterns]
    Pattern match(es) are non-exhaustive
    In an equation for ‘first’:
        Patterns of type ‘Maybe Int’ not matched: Nothing
```

A few more flags are often added to `-Wall`.

| flag | effect |
|---|---|
| `-Wcompat` | warns about code that will break in future GHC versions |
| `-Werror` | turns warnings into errors, which is common in CI and rarely used locally |
| `-Wredundant-constraints` | warns about constraints in a signature that the body does not need |
| `-Wmissing-export-lists` | warns about modules without an export list |
| `-Wunused-packages` | warns about packages in `build-depends` that no module imports |
| `-Wno-name-shadowing` | turns off one warning, and every `-Wfoo` has a `-Wno-foo` form |
| `-Werror=incomplete-patterns` | turns one warning into an error |

Warning flags can also be set for one module with a pragma at the top of
the file.

```haskell no-test
{-# OPTIONS_GHC -Wno-incomplete-uni-patterns #-}
```

See [[pragmas:]] and [[extensions:]].
