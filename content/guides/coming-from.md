---
title: Coming from Other Languages
summary: Equivalence tables from Python, JavaScript, Rust, Scala, OCaml, F#, Java and C#, and the behaviours that surprise newcomers.
group: Getting started
order: 3
---

This page maps constructs from other languages to their Haskell
equivalents. The tables give the closest match, which is not always an
exact one, and the last part of the page lists the behaviours that most
often surprise programmers who are new to Haskell. [[tour:]] introduces
each construct with examples.

## Everywhere

A few differences hold whichever language you come from.

- Values are immutable, and a name is bound once. Updating a record or a
  map returns a new value, and the old one is unchanged. Mutable cells
  such as `IORef` exist but have to be created and used explicitly.
- Evaluation is lazy, so an expression is evaluated when its value is
  needed rather than when it is bound. See [[laziness:]].
- Side effects are visible in types. A function that performs I/O returns
  an `IO` action, and a function with any other type cannot perform I/O.
  See [[effects:]].
- Haskell has no statements. `if`, `case` and `do` blocks are expressions
  with a value, and a function body is a single expression.
- Haskell has no classes in the object-oriented sense. Data types hold
  data, and type classes provide overloading, much like interfaces or
  traits that are implemented separately from the type. See
  [[type-classes:]].

## Python and JavaScript

| Python / JavaScript | Haskell |
|---|---|
| `x = 5` / `const x = 5` | `let x = 5` (in GHCi or `do`), `x = 5` at the top level |
| `def f(x, y): ...` / `function f(x, y) {...}` | `f x y = ...` |
| `f(a, b)` | `f a b` |
| `lambda x: x + 1` / `x => x + 1` | `\x -> x + 1` |
| `None` / `null`, `undefined` | `Nothing` of type `Maybe a` |
| `raise` / `throw` for expected failures | return `Left err` of type `Either e a` |
| `try`/`except` / `try`/`catch` | [[catch]], [[try]] and [[handle]] in `IO` |
| `[1, 2, 3]` (list or array) | `[1, 2, 3]` (a linked list of one element type) |
| `xs[i]` | `xs !! i` (*O(i)*), or a `Seq` or `Array` for indexing |
| `len(xs)` / `xs.length` | `length xs` |
| `xs.append(x)` / `xs.push(x)` | `xs ++ [x]` (*O(n)*), or `x : xs` to prepend in *O(1)* |
| `[f(x) for x in xs if p(x)]` | `[f x \| x <- xs, p x]` or `map f (filter p xs)` |
| `xs.map(f).filter(p)` | `filter p (map f xs)` |
| `functools.reduce` / `xs.reduce(f, z)` | `foldl'` or `foldr` |
| `range(0, 10)` | `[0 .. 9]` |
| `enumerate(xs)` | `zip [0 ..] xs` |
| `dict` / `Map`, object as map | `Map k v` from [[data-map:]] |
| `set` / `Set` | `Set a` from [[data-set:]] |
| tuple `(1, "a")` / two-element array | tuple `(1, "a")` |
| `str(x)` / `String(x)` | `show x` |
| `int(s)` / `parseInt(s)` | `readMaybe s` from [[text-read:]] |
| f-string / template literal | `"n = " ++ show n`, or [[printf]] |
| `s.split()` | `words s` |
| `"\n".join(xs)` | `unlines xs` or `intercalate "\n" xs` |
| `print(x)` / `console.log(x)` | `print x`, or `putStrLn s` for a string |
| `for x in xs: ...` with side effects | `mapM_ action xs` or `forM_ xs action` |
| `while` loop | a recursive function, or `until`, `iterate`, a fold |
| `async`/`await` | threads with [[forkIO]] and `MVar`, see [[concurrency:]] |
| `from m import f` / `import { f } from "m"` | `import M (f)` |
| `sys.argv` / `process.argv` | [[getArgs]] |
| `sorted(xs, key=f)` | `sortOn f xs` |

Python and JavaScript check types at run time, so a function accepts any
value and fails when it is used wrongly. Haskell checks every type at
compile time, so a program that compiles has no type errors, but you
cannot write a list of mixed types or a function whose result type depends
on a run-time value without declaring a sum type for it.

```haskell
data Json = JNull | JNum Double | JStr String | JArr [Json]
  deriving Show

>>> [JNum 1, JStr "a", JNull]
[JNum 1.0,JStr "a",JNull]
>>> [1, "a"]
error: No instance for (Num String)
```

## Rust

Rust took many ideas from Haskell, so most of its type system has a direct
counterpart.

| Rust | Haskell |
|---|---|
| `enum Shape { Circle(f64), Rect(f64, f64) }` | `data Shape = Circle Double \| Rect Double Double` |
| `struct P { x: i32, y: i32 }` | `data P = P { x :: Int, y :: Int }` |
| `struct Meters(f64)` | `newtype Meters = Meters Double` |
| `type Name = String` | `type Name = String` |
| `trait` | `class` |
| `impl Trait for T` | `instance Class T where ...` |
| `#[derive(Debug, Clone, PartialEq)]` | `deriving (Show, Eq)` (values are immutable, so no `Clone`) |
| `fn f<T: Ord>(x: T)` | `f :: Ord a => a -> ...` |
| `Option<T>` | `Maybe a` |
| `Result<T, E>` | `Either e a` (the error is on the left) |
| `?` operator | `do` notation in `Maybe` or `Either`, or `ExceptT` |
| `match` | `case ... of` |
| `if let Some(x) = m` | `case m of Just x -> ...`, or [[maybe]] and [[fromMaybe]] |
| `.map()` on `Option`, iterators | `fmap` or `<$>` |
| `.and_then()` | `>>=` |
| `.unwrap()` | [[fromJust]] (partial), or pattern matching |
| `Vec<T>` | a list, `Seq a`, or `Array` |
| `HashMap<K, V>`, `BTreeMap<K, V>` | `Map k v` (a balanced tree) |
| `iter().fold(z, f)` | `foldl' f z` |
| `Iterator` | a lazy list |
| `impl Display` | `instance Show` (for debugging output) |
| `panic!` | [[error]] |
| `let mut x` | `IORef`, `STRef`, or a new binding |
| `Box<dyn Trait>` | a record of functions, or an existential type |
| `std::thread::spawn` | [[forkIO]] |
| `Mutex<T>` | `MVar a` or `TVar a` |
| crate / `Cargo.toml` | package / `.cabal` file, see [[tooling:]] |
| `mod` | `module`, one per file |

The main differences from Rust are memory management and evaluation. GHC
uses a garbage collector, so Haskell has no ownership, borrowing or
lifetimes, and any value can be shared freely. Evaluation is lazy, so a
Haskell list plays the role of a Rust iterator, and functions such as
`map` and `filter` do no work until the result is consumed. Type classes
can also abstract over type constructors such as `Maybe` and `[]`, which
Rust traits cannot do without associated types, so `Functor` and `Monad`
are ordinary classes in `base`.

## Scala, OCaml and F#

| Scala / OCaml / F# | Haskell |
|---|---|
| `val x = 1` / `let x = 1` | `x = 1`, or `let x = 1` in a `do` block |
| `def f(x: Int): Int` / `let f (x : int) : int` | `f :: Int -> Int` on its own line, then `f x = ...` |
| `x :: xs` (OCaml, F#) | `x : xs` (one colon for cons, two for types) |
| `List(1, 2)` / `[1; 2]` | `[1, 2]` |
| `xs.map(f)` / `List.map f xs` | `map f xs` |
| `match x with` | `case x of` |
| `sealed trait` + `case class` / variant type | `data` with several constructors |
| `case class P(x: Int)` / record type | `data P = P { x :: Int }` |
| `Option` / `option` | `Maybe` |
| `Either` / `result` / `Result` | `Either e a` |
| `for` comprehension / computation expression / `let*` | `do` notation |
| implicits, `given` / modules and functors | type classes |
| OCaml module signature | a module's export list, or a type class |
| `'a list` | `[a]` |
| `fun x -> x + 1` | `\x -> x + 1` |
| `|>` | `&` from [[data-function:]], or `.` and `$` in the other direction |
| `ref`, `:=`, `!` | `IORef` with [[newIORef]], [[writeIORef]] and [[readIORef]] |
| `exception E` / `raise` | `Either`, or `throwIO` with an `Exception` instance |
| `lazy` | every expression is lazy by default |
| `sbt` / `dune` / `dotnet` | `cabal`, see [[tooling:]] |

These languages are strict and allow side effects anywhere, so the largest
change is that effects live in `IO` and that evaluation is lazy. Haskell
uses type classes where OCaml uses parameterised modules and Scala uses
implicits. An instance is found from the types at compile time, and a type
has at most one instance of each class in a program, so to give a type a
second ordering you define a `newtype` around it with its own instance.

Haskell uses `::` for type signatures and `:` for cons, the opposite of
the ML languages. Signatures are written on a separate line before the
definition.

## Java and C#

| Java / C# | Haskell |
|---|---|
| `class` with fields | `data` with a record constructor |
| `interface` | `class` (a type class) |
| `implements` | `instance` |
| subclass hierarchy | a `data` type with one constructor per case |
| generics `List<T>` | type parameters `[a]` |
| bounded generics `<T extends Comparable<T>>` | constraints `Ord a =>` |
| `null` | `Maybe a` |
| checked exception | `Either e a` in the return type |
| `static` method | a top-level function |
| `final` field | every field |
| `void` | `()`, the unit type, as in `IO ()` |
| `toString()` | `show` |
| `equals` / `hashCode` | `Eq` instance, usually derived |
| `compareTo` / `IComparable` | `Ord` instance, usually derived |
| `ArrayList` | a list, or `Seq` |
| `HashMap` / `Dictionary` | `Map k v` |
| `Optional.map` / `?.` | `fmap` or `<$>` |
| streams / LINQ | list functions and list comprehensions |
| `switch` | `case ... of` |
| `for (int i = 0; i < n; i++)` | `forM_ [0 .. n - 1] $ \i -> ...` |
| `synchronized`, `lock` | `MVar` or STM |
| `Thread` / `Task` | [[forkIO]] |
| Maven, Gradle / NuGet | Cabal and Hackage, see [[tooling:]] |

Object-oriented code bundles data with the methods that act on it, and
dispatches on the run-time class of an object. In Haskell, functions are
defined separately from the data, and a type class method is chosen at
compile time from the types. A closed set of cases, which Java would model
with a class hierarchy, is a `data` type with one constructor per case,
and the compiler warns when a `case` misses one of them. An open set of
implementations is a type class, or a record whose fields are functions.

```haskell
data Shape = Circle Double | Square Double

area :: Shape -> Double
area (Circle r) = pi * r * r
area (Square s) = s * s

data Logger = Logger { logInfo :: String -> IO (), logError :: String -> IO () }

consoleLogger :: Logger
consoleLogger = Logger { logInfo = putStrLn . ("info: " ++), logError = putStrLn . ("error: " ++) }

>>> map area [Circle 1, Square 2]
[3.141592653589793,4.0]
>>> logInfo consoleLogger "started"
info: started
```

## Surprises

The behaviours below are the ones that most often catch programmers coming
from other languages.

### Negative numbers need parentheses

The minus sign is both an infix operator and a prefix negation, so a
negative argument has to be in parentheses. `f -1` parses as `f - 1`. For
the same reason `(- 1)` is the number minus one and not a section, so
[[subtract]] is used for the function that subtracts one.

```haskell
>>> abs (-3)
3
>>> map (subtract 1) [1, 2, 3]
[0,1,2]
>>> abs -3
error: No instance for (Show (Integer -> Integer)), because this is abs - 3
```

### Inequality is /=

The "not equal" operator is `/=`, and `!=` is not defined. Boolean
negation is the function [[not]].

```haskell
>>> 1 /= 2
True
>>> not True
False
```

### Integer division rounds toward negative infinity

[[div]] and [[mod]] round toward negative infinity, as in Python, and
[[quot]] and [[rem]] round toward zero, as in C, Java and Rust. The results
differ when exactly one operand is negative. `/` is defined only for
fractional types such as `Double`, so it cannot be used on two `Int`
values.

```haskell
>>> (-7) `div` 2
-4
>>> (-7) `quot` 2
-3
>>> (-7) `mod` 2
1
>>> (-7) `rem` 2
-1
>>> (7 :: Int) / 2
error: No instance for (Fractional Int)
```

### round uses banker's rounding

[[round]] rounds a value exactly halfway between two integers to the even
one. Use [[floor]], [[ceiling]] or [[truncate]] when you need a different
rule.

```haskell
>>> map round [0.5, 1.5, 2.5, 3.5]
[0,2,2,4]
```

### Numbers do not convert implicitly

Adding an `Int` to a `Double` is a type error. You convert with
[[fromIntegral]] from any integral type and with [[realToFrac]],
[[round]] or [[truncate]] between fractional and integral types. Literals
are overloaded, so `1` can be an `Int`, an `Integer` or a `Double`
depending on where it is used.

```haskell
>>> let n = length [1, 2, 3]
>>> n / 2
error: No instance for (Fractional Int)
>>> fromIntegral n / 2
1.5
```

### Strings are lists of characters

`String` is a synonym for `[Char]`, so all list functions work on strings,
but each character costs a list cell. Text-heavy programs use `Text` from
[[data-text:]]. [[show]] on a string adds quotes and escapes, which matters
when you build output, so use `putStrLn` rather than `print` for strings.

```haskell
>>> reverse "abc"
"cba"
>>> show "hi"
"\"hi\""
>>> putStrLn "hi"
hi
>>> print "hi"
"hi"
```

See [[strings:]].

### return does not return

[[return]] is a function that wraps a value in a monad, so `return x` in
the middle of a `do` block does not leave the block. The block continues
with the next line. Most code uses [[pure]], which does the same thing.

```haskell
f :: IO Int
f = do
  return 1
  return 2

>>> f
2
```

### Functions on containers accept tuples and Maybe

`length`, `sum`, `elem` and the other `Foldable` functions work on any
`Foldable`, and a pair is a `Foldable` that contains only its second
component. `fmap` on a pair likewise changes only the second component.

```haskell
>>> length (1, 2)
1
>>> sum (Just 3)
3
>>> fmap (+ 1) (1, 2)
(1,3)
```

### Some Prelude functions are partial

[[head]], [[tail]], [[last]], [[init]], [[!!]], [[read]], [[maximum]],
[[minimum]] and [[fromJust]] throw an exception on some inputs. Pattern
matching, [[readMaybe]] and the functions on `NonEmpty` from
[[data-list-nonempty:]] are total alternatives.

```haskell
import Text.Read (readMaybe)

>>> head ([] :: [Int])
*** Exception: Prelude.head: empty list
>>> read "x" :: Int
*** Exception: Prelude.read: no parse
>>> readMaybe "x" :: Maybe Int
Nothing
```

### Laziness can leak memory

An unevaluated expression is stored as a thunk until it is needed. A
lazy accumulator, such as the one in `foldl`, builds a chain of thunks
as long as the input and only evaluates it at the end. [[foldl']] from
`Data.List` evaluates the accumulator at each step, and strict fields
(`!`) and [[seq]] give the same control elsewhere. See [[laziness:]].

```haskell
import Data.List (foldl')

>>> foldl' (+) 0 [1 .. 1000000]
500000500000
```

### Indentation is part of the syntax

The layout rule groups the lines of a `let`, `where`, `case`, `do` or
`of` block by their column. A line that starts to the right of the block's
first line continues the previous line, and a line that starts further
left ends the block. Tabs are allowed but GHC warns about them with
`-Wall`, so most code is indented with spaces. See [[lexical:]].

### Type errors point at unexpected places

Type inference works across a whole definition, so the error may be
reported far from the actual mistake. Writing type signatures for all
top-level definitions keeps errors local, and `-Wall` warns about any that
are missing.

### Instances are global

An instance declared in any imported module applies everywhere, and a type
can have only one instance of each class. A type that needs two orderings
or two `Monoid`s uses `newtype` wrappers, such as `Sum` and `Product` from
[[data-monoid:]] or `Down` from [[data-ord:]].

```haskell
import Data.List (sortOn)
import Data.Ord (Down (..))
import Data.Monoid

>>> sortOn Down [3, 1, 2]
[3,2,1]
>>> getSum (foldMap Sum [1, 2, 3])
6
>>> getProduct (foldMap Product [1, 2, 3, 4])
24
```
