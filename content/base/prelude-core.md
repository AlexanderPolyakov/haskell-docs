---
title: Core Prelude Functions
summary: Forcing evaluation, raising errors, the Bounded and Enum classes, and other Prelude basics.
group: Prelude
order: 1
module: Prelude
links: numeric, data-function, control-exception
---

This page documents the Prelude names that do not belong to a more specific
module. They are the functions that control evaluation order, the functions
that raise errors, the `Bounded` and `Enum` classes, and a few small utilities. The
Prelude is imported implicitly into every module, so all of these are in scope
without an `import`.

The rest of the Prelude is documented with the module that defines it. Numeric
types and classes are on [[numeric:]], list functions on [[data-list:]] and
[[data-foldable:]], `Show` and `Read` on [[text-show:]] and [[text-read:]],
and input and output on [[system-io:]]. The generated [[prelude:]] page lists
every Prelude export with a link to its entry.

## Evaluation and laziness

Haskell evaluates an expression only when its value is needed, and then only
as far as *weak head normal form* (WHNF). An expression is in WHNF when its
outermost part is a constructor or a lambda. `Just undefined`, `(1 + 1, 2)` and
`\x -> undefined` are all in WHNF, but `1 + 1` is not, because it is an
unevaluated application.

```haskell
>>> length [undefined, undefined]
2
>>> fst (1, undefined)
1
```

[[seq]] and [[$!]] force a value to WHNF before continuing. They are used to
stop a long chain of unevaluated thunks from building up in an accumulator. To
force a value completely, including everything inside it, use `deepseq` from
[[control-deepseq:]].

## Evaluation

@fn seq
seq :: a -> b -> b

Evaluates the first argument to weak head normal form, then returns the second.

`seq a b` is `undefined` if *a* is `undefined`, and otherwise it is *b*. It
evaluates only the outermost constructor of *a*, so a `Just` or a tuple
satisfies it without its contents being touched. `seq` is a primitive that
cannot be written in ordinary Haskell, and it works on values of every type,
functions included.

```haskell
>>> seq (Just undefined) 1
1
>>> seq (undefined, undefined) 'x'
'x'
>>> seq undefined 1
*** Exception: Prelude.undefined
```

The language does not promise that *a* is evaluated before *b*, only that the
result is `undefined` when *a* is. In practice GHC evaluates *a* first. If the
order matters, for example when *b* performs side effects through
`unsafePerformIO`, use `pseq` from the `parallel` package or `evaluate` from
[[control-exception:]].

The usual use is a strict accumulator in a recursive loop:

```haskell
sumTo :: Int -> Int
sumTo n = go 0 1
  where
    go acc i
      | i > n = acc
      | otherwise = let acc' = acc + i in acc' `seq` go acc' (i + 1)

>>> sumTo 100
5050
```

The `BangPatterns` extension, on by default in GHC2021, writes the same thing
as `go !acc i = ...`.

see: $!, data-foldable:foldl', control-deepseq:deepseq

@fn $!
($!) :: (a -> b) -> a -> b

Applies a function to an argument after evaluating the argument to weak head normal form.

`f $! x` is ``x `seq` f x``. It has the same precedence as `$` (`infixr 0`),
so it can replace `$` wherever the argument should be evaluated first. It is
common when passing a freshly computed state value to a recursive call or a
constructor.

```haskell
>>> const 1 $ undefined
1
>>> const 1 $! undefined
*** Exception: Prelude.undefined
>>> Just $! 2 + 3
Just 5
```

As with `seq`, only the outermost constructor is forced, so `f $! (x, y)`
evaluates neither *x* nor *y*.

see: seq, data-function:$

## Errors

@fn error
error :: HasCallStack => [Char] -> a

Throws an `ErrorCall` exception with the given message when the result is evaluated.

The result type is fully polymorphic, so `error` can stand in for a value of
any type. Nothing happens until the expression is evaluated, which means an
`error` in a branch that is never taken is harmless. When the exception
reaches the top level, the program prints the message followed by the call
stack, because of the `HasCallStack` constraint, and exits with status 1.

```haskell
>>> error "boom" :: Int
*** Exception: boom
>>> fst (1, error "never evaluated")
1
>>> if 1 > 2 then error "impossible" else "fine"
"fine"
```

`error` is meant for bugs and broken invariants. For failures the caller is
expected to handle, return a `Maybe` or `Either`, or throw a specific exception
type with `throwIO` from [[control-exception:]]. To catch an `error` call,
catch `ErrorCall` in `IO`.

see: errorWithoutStackTrace, undefined, control-exception:throwIO

@fn errorWithoutStackTrace
errorWithoutStackTrace :: [Char] -> a

Throws an `ErrorCall` exception with the given message and without a call stack.

It behaves like [[error]] but has no `HasCallStack` constraint, so the message
is printed on its own. Use it when the message already says everything the
user needs and a call stack would only add noise, such as a fatal
configuration error in a command-line tool.

```haskell
>>> errorWithoutStackTrace "config file not found" :: ()
*** Exception: config file not found
>>> length [errorWithoutStackTrace "unused", 'a']
2
```

see: error

@value undefined
undefined :: HasCallStack => a

Throws an exception with the message `Prelude.undefined` when evaluated.

`undefined` has every type, which makes it useful as a placeholder for code not
written yet and, in examples, as a value that shows whether something is
evaluated. Like [[error]], it carries a call stack that points to the place it
was used.

```haskell
>>> undefined :: Int
*** Exception: Prelude.undefined
>>> take 2 [1, 2, undefined]
[1,2]
>>> length [undefined, undefined]
2
```

GHC's typed holes are usually a better placeholder during development, because
writing `_` in place of an expression makes the compiler report the type it
expects there.

see: error

## Utilities

@fn asTypeOf
asTypeOf :: a -> a -> a

Returns the first argument, with its type forced to match the type of the second.

`asTypeOf x y` is `x`, and *y* is never evaluated. It was the standard way to
fix the type of an expression before type annotations on arbitrary expressions
and the `TypeApplications` extension became common. Modern code usually writes
an annotation such as `(x :: Double)` or a type application instead.

```haskell
>>> asTypeOf 5 (1 :: Double)
5.0
>>> asTypeOf maxBound 'a'
'\1114111'
>>> asTypeOf 3 (undefined :: Integer)
3
```

see: types:

@fn until
until :: (a -> Bool) -> (a -> a) -> a -> a

Applies a function repeatedly, starting from a value, until a predicate holds.

`until p f x` tests *x* first, so if `p x` is already `True` the result is
*x* and *f* is never applied. The loop does not terminate if the predicate
never becomes `True`. The intermediate values are evaluated as the predicate
inspects them, so `until` does not build up thunks when the predicate forces
its argument.

```haskell
>>> until (> 100) (* 2) 1
128
>>> until (const True) (+ 1) 0
0
>>> until (\(a, b) -> b == 0) (\(a, b) -> (b, a `mod` b)) (48, 18)
(6,0)
```

If you need the intermediate values as well, use `takeWhile` with `iterate`
from [[data-list:]].

see: data-list:iterate

## Bounded

@class Bounded
class Bounded a

Types with a smallest and a largest value.

The class has two methods, [[minBound]] and [[maxBound]], and both must be
defined. `Bounded` has no superclass and no laws, but when a type is also an
instance of `Ord`, every value should lie between `minBound` and `maxBound`.

`Bounded` can be derived for enumerations, where `minBound` is the first
constructor and `maxBound` the last, and for types with a single constructor
whose fields are all `Bounded`. Instances in `base` cover `Int`, `Word`,
`Char`, `Bool`, `Ordering`, `()`, the fixed-size types in
[[data-word-int:]], and tuples of up to 15 bounded components. `Integer`,
`Double` and `Float` have no instance.

```haskell
data Colour = Red | Green | Blue
  deriving (Show, Eq, Ord, Enum, Bounded)

>>> (minBound, maxBound) :: (Colour, Colour)
(Red,Blue)
>>> [minBound .. maxBound] :: [Colour]
[Red,Green,Blue]
>>> maxBound :: (Bool, Char)
(True,'\1114111')
```

The idiom `[minBound .. maxBound]` lists every value of a type that is both
`Bounded` and `Enum`.

@method minBound
minBound :: Bounded a => a
alias: maxBound

Returns the smallest value of the type. `maxBound` returns the largest.

Both are constants, so the type usually has to be given with an annotation or
fixed by the context.

```haskell
>>> minBound :: Int
-9223372036854775808
>>> maxBound :: Int
9223372036854775807
>>> maxBound :: Word
18446744073709551615
>>> (minBound, maxBound) :: (Char, Char)
('\NUL','\1114111')
```

`Int` is 64 bits wide on 64-bit platforms, but the Haskell report only
guarantees 30 bits. Code that needs a particular width should use the types
in [[data-word-int:]].

see: Bounded

## Enum

@class Enum
class Enum a

Types whose values can be numbered with `Int` and listed in sequence.

The minimal definition is [[toEnum]] and [[fromEnum]]. The other methods have
defaults written in terms of those two. `Enum` is the class behind the
arithmetic sequence syntax, which desugars as follows:

| syntax | method |
|---|---|
| `[a ..]` | `enumFrom a` |
| `[a, b ..]` | `enumFromThen a b` |
| `[a .. c]` | `enumFromTo a c` |
| `[a, b .. c]` | `enumFromThenTo a b c` |

`Enum` can be derived for types whose constructors all have no fields. The
derived instance numbers the constructors from 0 in declaration order. Instances
in `base` include `Int`, `Integer`, `Word`, `Char`, `Bool`, `Ordering`, `()`,
`Double`, `Float` and `Ratio`.

```haskell
data Day = Mon | Tue | Wed | Thu | Fri | Sat | Sun
  deriving (Show, Eq, Ord, Enum, Bounded)

>>> [Tue .. Fri]
[Tue,Wed,Thu,Fri]
>>> [Mon, Wed ..]
[Mon,Wed,Fri,Sun]
>>> fromEnum Sun
6
>>> succ Sat
Sun
```

The instances for `Double` and `Float` are surprising. `succ` and `pred` add
and subtract 1, and a sequence with an upper bound continues until it passes
the bound plus half the step, to absorb rounding errors. That rule can produce
a final element larger than the bound:

```haskell
>>> [1.0 .. 2.5]
[1.0,2.0,3.0]
>>> [0.1, 0.2 .. 0.3]
[0.1,0.2,0.30000000000000004]
```

For floating-point ranges it is more predictable to generate integers and
divide them, as in `map (/ 10) [1 .. 3]`.

@method succ
succ :: Enum a => a -> a
alias: pred

Returns the next value in the enumeration. `pred` returns the previous one.

For bounded types, `succ maxBound` and `pred minBound` throw an exception
instead of wrapping around. The default definitions are
`toEnum . (+ 1) . fromEnum` and `toEnum . subtract 1 . fromEnum`.

```haskell
>>> succ 'a'
'b'
>>> pred 10
9
>>> succ 1.5
2.5
>>> succ (maxBound :: Int)
*** Exception: Prelude.Enum.succ{Int}: tried to take `succ' of maxBound
>>> pred False
*** Exception: Prelude.Enum.Bool.pred: bad argument
```

see: toEnum, fromEnum

@method toEnum
toEnum :: Enum a => Int -> a

Converts an `Int` to the value with that position in the enumeration.

For derived instances, the first constructor is 0. `toEnum` throws an
exception when the number is out of range, so it is partial for every type
with fewer values than `Int`.

```haskell
>>> toEnum 65 :: Char
'A'
>>> toEnum 1 :: Bool
True
>>> toEnum 5 :: Bool
*** Exception: Prelude.Enum.Bool.toEnum: bad argument
```

If the input comes from outside the program, check it against
`fromEnum minBound` and `fromEnum maxBound` first.

see: fromEnum, data-char:chr

@method fromEnum
fromEnum :: Enum a => a -> Int

Converts a value to its position in the enumeration, as an `Int`.

For `Char` this is the Unicode code point. For `Double` and `Float` the value
is truncated toward zero, and for `Integer` a value outside the `Int` range
wraps around, so `fromEnum` is only a faithful numbering for types whose
values fit in an `Int`.

```haskell
>>> fromEnum 'A'
65
>>> fromEnum True
1
>>> fromEnum 3.9
3
>>> fromEnum LT
0
```

see: toEnum, data-char:ord

@method enumFrom
enumFrom :: Enum a => a -> [a]

Returns the list of values from the argument to the end of the enumeration, written `[a ..]`.

For bounded types the list stops at `maxBound`. For `Integer`, `Double` and
`Float` it is infinite, so take a prefix before printing it.

```haskell
>>> enumFrom False
[False,True]
>>> take 3 (enumFrom 'x')
"xyz"
>>> take 4 [10 ..]
[10,11,12,13]
```

see: enumFromTo

@method enumFromThen
enumFromThen :: Enum a => a -> a -> [a]

Returns the list that starts at the first argument and steps by the difference to the second, written `[a, b ..]`.

The step can be negative or zero. A zero step repeats the first value forever.
For bounded types the list stops at the last value before passing the bound.

```haskell
>>> take 5 (enumFromThen 1 3)
[1,3,5,7,9]
>>> take 4 [10, 7 ..]
[10,7,4,1]
>>> [LT, EQ ..]
[LT,EQ,GT]
>>> take 3 [1, 1 ..]
[1,1,1]
```

see: enumFromThenTo

@method enumFromTo
enumFromTo :: Enum a => a -> a -> [a]

Returns the values from the first argument up to and including the second, written `[a .. c]`.

The list is empty when the start is greater than the end, so `[5 .. 1]` is `[]`
and a descending range needs an explicit step. For `Double` and `Float` the
end is extended by half a step, as described under [[Enum]].

```haskell
>>> enumFromTo 1 5
[1,2,3,4,5]
>>> ['a' .. 'e']
"abcde"
>>> [5 .. 1]
[]
>>> [1.0 .. 2.5]
[1.0,2.0,3.0]
```

see: enumFromThenTo

@method enumFromThenTo
enumFromThenTo :: Enum a => a -> a -> a -> [a]

Returns the values from the first argument, stepping by the difference to the second, up to the third, written `[a, b .. c]`.

The last element is the last value of the sequence that does not pass the
bound, so the bound itself need not appear. A negative step counts down.

```haskell
>>> enumFromThenTo 10 8 1
[10,8,6,4,2]
>>> [1, 4 .. 12]
[1,4,7,10]
>>> [0, 0.25 .. 1]
[0.0,0.25,0.5,0.75,1.0]
```

see: enumFromTo

## Type equality

@class ~
type (~) :: k -> k -> Constraint

Constrains two types to be equal.

A constraint `a ~ b` holds when the type checker can prove that *a* and *b*
are the same type, and inside its scope GHC may use one in place of the
other. It is mostly seen in type signatures that use GADTs or type families,
and in instance heads, where `instance (a ~ Int) => C [a]` matches any list
and then requires the element type to be `Int`. That form often gives better
type inference than `instance C [Int]`.

```haskell
addOne :: (a ~ Int) => a -> a
addOne x = x + 1

>>> addOne 41
42
>>> :kind (~)
(~) :: k -> k -> Constraint
```

Before GHC 9.4, `~` was built-in syntax enabled by `GADTs` or `TypeFamilies`.
Since base-4.17 it is an ordinary type operator exported by the Prelude and by
`Data.Type.Equality`.

see: types:
