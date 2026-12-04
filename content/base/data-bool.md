---
title: Data.Bool
summary: The Bool type, the boolean operators, otherwise, and the bool function.
group: Data
order: 7
module: Data.Bool
imports: import Data.Bool
links: data-foldable
---

`Bool` is an ordinary algebraic data type with the two constructors `False`
and `True`. Conditions in `if` expressions and guards must have type `Bool`,
because Haskell has no implicit conversion from numbers, lists or `Maybe` to
a truth value.

```haskell
>>> if null [] then "empty" else "non-empty"
"empty"
>>> if 1 then "yes" else "no"
error: No instance for (Num Bool)
```

Everything in this module except [[bool]] is exported by the Prelude.

The operators `&&` and `||` are ordinary functions, and they
short-circuit because Haskell evaluates arguments lazily, without any special
rule in the language. You can write your own functions that short-circuit in
the same way. To combine many booleans, use `and`, `or`, `all` and `any` from
[[data-foldable:]].

## The type

@type Bool
data Bool = False | True
alias: False, True

Represents a truth value, `False` or `True`.

`Bool` has instances of `Eq`, `Ord`, `Show`, `Read`, `Enum` and `Bounded`.
`False` is less than `True`, which is the order in which the constructors
are declared. `Bool` has no `Semigroup` or `Monoid` instance, because there
are two reasonable choices. The `All` and `Any` wrappers from
[[data-monoid:]] provide them.

```haskell
>>> True > False
True
>>> [minBound .. maxBound :: Bool]
[False,True]
>>> fromEnum True
1
```

## Operators

@fn &&
(&&) :: Bool -> Bool -> Bool

Returns `True` if both arguments are `True`.

The second argument is evaluated only if the first is `True`. The operator is
right-associative with precedence 3, so it binds more tightly than `||`.

```haskell
>>> True && False
False
>>> False && undefined
False
>>> length "abc" > 2 && head "abc" == 'a'
True
```

see: ||, and, all

@fn ||
(||) :: Bool -> Bool -> Bool

Returns `True` if either argument is `True`.

The second argument is evaluated only if the first is `False`. The operator
is right-associative with precedence 2.

```haskell
>>> False || True
True
>>> True || undefined
True
>>> True || False && False
True
```

The last example parses as `True || (False && False)`.

see: &&, or, any

@fn not
not :: Bool -> Bool

Returns the logical negation of its argument.

```haskell
>>> not True
False
>>> filter (not . null) ["a", "", "b"]
["a","b"]
```

see: notElem

## Conditionals

@value otherwise
otherwise :: Bool

Equals `True`, and is used as the condition of the last guard so that it always matches.

`otherwise` is an ordinary definition, `otherwise = True`, and the compiler
treats it like any other `True` guard. Its name only makes the last guard
read better.

```haskell
classify :: Int -> String
classify n
  | n < 0 = "negative"
  | n == 0 = "zero"
  | otherwise = "positive"

>>> map classify [-5, 0, 5]
["negative","zero","positive"]
>>> otherwise
True
```

@fn bool
bool :: a -> a -> Bool -> a

Returns the first argument if the condition is `False` and the second if it is `True`.

`bool f t p` is `if p then t else f`. The order of the arguments matches
[[maybe]] and [[either]], which take the "empty" case first, and it is the
reverse of the order in an `if` expression. `bool` is useful as a function
argument, where `if` would need a lambda. Only the selected argument is
evaluated.

```haskell
>>> bool "no" "yes" True
"yes"
>>> bool "no" "yes" False
"no"
>>> map (bool 0 1 . even) [1, 2, 3, 4]
[0,1,0,1]
>>> bool undefined 'x' True
'x'
```

see: data-maybe:maybe, data-either:either
