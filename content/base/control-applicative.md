---
title: Control.Applicative
summary: The Applicative class for combining independent effects, Alternative for choice and failure, and ZipList.
group: Control
order: 2
module: Control.Applicative
imports: import Control.Applicative
links: data-functor, control-monad, data-foldable, data-traversable
---

An *applicative functor* is a [[data-functor:Functor]] that can also combine
several values in context with a function of several arguments. `Maybe`
fails if any argument is `Nothing`, lists try every combination, and `IO`
runs the actions in order. The effects of the arguments cannot depend on each
other's results, which is the difference from a [[control-monad:Monad]]. In
exchange, every monad is an applicative, and some useful applicatives, such
as [[ZipList]] and validation types, are not monads.

```haskell
>>> (+) <$> Just 1 <*> Just 2
Just 3
>>> (+) <$> Just 1 <*> Nothing
Nothing
>>> (,) <$> [1, 2] <*> "ab"
[(1,'a'),(1,'b'),(2,'a'),(2,'b')]
>>> pure 5 :: [Int]
[5]
```

The idiom `f <$> a <*> b <*> c` applies an ordinary function to the values
inside `a`, `b` and `c`. With the `ApplicativeDo` extension, a `do` block
whose statements are independent is desugared to this form, so it only
needs an `Applicative` instance.

The Prelude exports `Applicative` with all its methods, including
[[liftA2]]. Import this module for [[Alternative]], [[<**>]], [[liftA3]],
[[optional]] and [[ZipList]]. It is usually imported unqualified:

```haskell no-test
import Control.Applicative (Alternative (..), optional)
```

The module also re-exports `Functor`, `<$>` and `<$` and the `Const`
functor, which are documented on [[data-functor:]], and `asum` from
[[data-foldable:]].

## The Applicative class

@class Applicative
class Functor f => Applicative f

Functors whose values can be combined with functions of several arguments, running the effects left to right.

The methods are [[pure]], [[<*>]], [[liftA2]], [[*>]] and [[<*]]. The minimal
complete definition is `pure` together with either `<*>` or `liftA2`.
Instances must satisfy these laws:

- Identity: `pure id <*> v == v`
- Composition: `pure (.) <*> u <*> v <*> w == u <*> (v <*> w)`
- Homomorphism: `pure f <*> pure x == pure (f x)`
- Interchange: `u <*> pure y == pure ($ y) <*> u`

The laws say that `pure` adds no effect and that the effects combine
associatively. If the type is also a `Monad`, `pure` must equal `return` and
`<*>` must equal [[control-monad:ap]].

Instances in `base` include `Maybe`, `Either e`, lists, `IO`, functions
`(->) r` (which pass the same argument to every function), tuples `(a, b)`
with a monoid first component (which is combined with `<>`), [[ZipList]],
`Identity` and `Const m` for a monoid `m`.

```haskell
>>> (+) <$> (* 2) <*> (+ 10) $ 3
19
>>> ("a", (+ 1)) <*> ("b", 2)
("ab",3)
>>> (,) <$> Right 1 <*> (Left "bad" :: Either String Int)
Left "bad"
>>> traverse (\x -> if x > 0 then Just x else Nothing) [1, 2, 3]
Just [1,2,3]
```

[[data-traversable:traverse]] and `sequenceA` need only an `Applicative`,
so they work for every type on this page.

see: control-monad:Monad, data-functor:Functor, data-traversable:traverse

@method pure
pure :: Applicative f => a -> f a

Wraps a value in the applicative with no effect.

`pure` gives `Just` for `Maybe`, a one-element list, an `IO` action that does
nothing and returns the value, and an infinite repetition for [[ZipList]]. In
a `Monad`, `return` is the same function, and new code generally uses `pure`.

```haskell
>>> pure 1 :: Maybe Int
Just 1
>>> pure 'x' :: String
"x"
>>> pure 3 :: Either String Int
Right 3
>>> pure True
True
```

GHCi runs an expression of type `IO a` and prints the result, so the last
example shows the value returned by the action.

see: control-monad:return

@method <*>
(<*>) :: Applicative f => f (a -> b) -> f a -> f b

Applies a function in context to a value in context, combining their effects.

The operator is read as "apply" and is `infixl 4`, so `f <$> a <*> b` groups
as `(f <$> a) <*> b`. The effect of the left argument comes first. For lists,
every function is applied to every value, with the functions varying slowest.

```haskell
>>> Just (+ 3) <*> Just 4
Just 7
>>> Nothing <*> Just 4
Nothing
>>> [(+ 10), (+ 20)] <*> [1, 2]
[11,12,21,22]
>>> max <$> Just 3 <*> Just 8
Just 8
```

see: <**>, liftA2, data-functor:<$>, control-monad:ap

@method liftA2
liftA2 :: Applicative f => (a -> b -> c) -> f a -> f b -> f c

Applies a function of two arguments to two values in context.

`liftA2 f a b` is `f <$> a <*> b`. Some instances define `liftA2` directly
because it can be faster than `<*>`. Since `base-4.18` the Prelude exports
it.

```haskell
>>> liftA2 (+) (Just 1) (Just 2)
Just 3
>>> liftA2 (,) "ab" "xy"
[('a','x'),('a','y'),('b','x'),('b','y')]
>>> liftA2 (+) (Just 1) Nothing
Nothing
```

see: liftA3, liftA, <*>, control-monad:liftM2

@method *>
(*>) :: Applicative f => f a -> f b -> f b

Runs both effects in order and returns the result of the second.

This is `>>` for applicatives, and in a monad the two are equal. The first
argument's effect still happens, so if it is `Nothing` or an exception, so is
the result.

```haskell
>>> Just 1 *> Just 2
Just 2
>>> Nothing *> Just 2
Nothing
>>> [1, 2] *> "ab"
"abab"
>>> putStr "a" *> putStrLn "b"
ab
```

see: <*, control-monad:>>

@method <*
(<*) :: Applicative f => f a -> f b -> f a

Runs both effects in order and returns the result of the first.

The effects still run left to right. Only the returned value comes from the
left. Parsers use it to skip a trailing token, as in
`number <* char ';'`.

```haskell
>>> Just 1 <* Just 2
Just 1
>>> Just 1 <* (Nothing :: Maybe ())
Nothing
>>> (putStr "a" >> pure 1) <* putStrLn "b"
ab
1
```

see: *>

## Applicative functions

@fn <**>
(<**>) :: Applicative f => f a -> f (a -> b) -> f b

Applies functions in context to a value in context, running the value's effect first.

`<**>` is not `flip (<*>)`. Both apply the functions on the right to the
values on the left, but `<**>` keeps the left-to-right order of effects, so
for lists the values vary slowest.

```haskell
>>> Just 3 <**> Just (+ 1)
Just 4
>>> [1, 2] <**> [(+ 10), (+ 20)]
[11,21,12,22]
>>> flip (<*>) [1, 2] [(+ 10), (+ 20)]
[11,12,21,22]
```

see: <*>

@fn liftA
liftA :: Applicative f => (a -> b) -> f a -> f b

Applies a function to a value in context, using only the `Applicative` methods.

`liftA f a` is `pure f <*> a`, which equals `fmap f a` for any lawful
instance. Use `fmap` or `<$>` in ordinary code. `liftA` is useful for
defining `fmap` in a `Functor` instance from an `Applicative` instance.

```haskell
>>> liftA (+ 1) [1, 2]
[2,3]
>>> liftA show (Just 3)
Just "3"
```

see: data-functor:fmap, control-monad:liftM

@fn liftA3
liftA3 :: Applicative f => (a -> b -> c -> d) -> f a -> f b -> f c -> f d

Applies a function of three arguments to three values in context.

`liftA3 f a b c` is `f <$> a <*> b <*> c`. For more arguments, use the
operators.

```haskell
>>> liftA3 (,,) (Just 1) (Just 'a') (Just True)
Just (1,'a',True)
>>> liftA3 (\a b c -> a + b + c) [1] [10, 20] [100]
[111,121]
>>> liftA3 (,,) (Just 1) Nothing (Just 3)
Nothing
```

see: liftA2, control-monad:liftM3

## Alternative

@class Alternative
class Applicative f => Alternative f

Applicatives with a choice operation and a value that represents failure.

The methods are [[empty]], [[<|>]], [[some]] and [[many]], and the minimal
complete definition is `empty` and `<|>`. `empty` and `<|>` must form a
monoid:

- `empty <|> x == x` and `x <|> empty == x`
- `(x <|> y) <|> z == x <|> (y <|> z)`

There is no general agreement on further laws, and instances differ. For
`Maybe`, `<|>` returns the first `Just`. For lists it concatenates, which
models non-determinism. For `IO`, `empty` throws an `IOException` and `<|>`
runs the right action if the left one throws an `IOException`. Parser
libraries use `<|>` for alternatives and `empty` for failure. `Either e` has
no instance, because there is no `e` to put in `empty`.

```haskell
>>> Nothing <|> Just 1 <|> Just 2
Just 1
>>> [1, 2] <|> [3]
[1,2,3]
>>> ioError (userError "failed") <|> pure 3
3
>>> asum [Nothing, Just 'a', Just 'b']
Just 'a'
```

`asum` from [[data-foldable:]] folds a list of alternatives with `<|>`.
[[control-monad:guard]] fails with `empty` when its condition is `False`.

see: control-monad:MonadPlus, data-foldable:asum, control-monad:guard

@method empty
empty :: Alternative f => f a

Returns the failing alternative, which is the identity of `<|>`.

```haskell
>>> empty :: Maybe Int
Nothing
>>> empty :: [Int]
[]
>>> Just 2 <|> empty
Just 2
```

see: <|>, control-monad:mzero

@method <|>
(<|>) :: Alternative f => f a -> f a -> f a

Combines two alternatives, typically by trying the left one and falling back to the right.

The operator is `infixl 3`, so it binds more loosely than `<$>` and `<*>` and
alternatives of applicative expressions need no parentheses. For `Maybe`, the
right argument is not evaluated when the left is a `Just`.

```haskell
>>> Just 1 <|> undefined
Just 1
>>> Nothing <|> Just 2
Just 2
>>> lookup 3 [(1, "a")] <|> lookup 1 [(1, "a")]
Just "a"
>>> getZipList (ZipList [1, 2] <|> ZipList [10, 20, 30])
[1,2,30]
```

The result of `<|>` for `Maybe` matches `First` from [[data-monoid:]], but
the `Semigroup` instance of `Maybe` (`<>`) combines the contents of two
`Just` values instead.

see: empty, data-monoid:Alt, control-monad:mplus

@method some
some :: Alternative f => f a -> f [a]
alias: many

Runs an action one or more times, collecting the results until it fails. `many` runs it zero or more times.

`some v` is `(:) <$> v <*> many v` and `many v` is `some v <|> pure []`.
These are meant for types where an action can succeed some number of times
and then fail, such as parsers that consume input. For `Maybe` and lists,
`some` and `many` on a successful value never terminate, because nothing
changes between repetitions. They only finish on failure.

```haskell
newtype Parser a = Parser { runParser :: String -> Maybe (a, String) }

instance Functor Parser where
  fmap f (Parser p) = Parser $ \s -> fmap (\(a, r) -> (f a, r)) (p s)

instance Applicative Parser where
  pure a = Parser $ \s -> Just (a, s)
  Parser pf <*> Parser pa = Parser $ \s -> case pf s of
    Nothing -> Nothing
    Just (f, r) -> fmap (\(a, r') -> (f a, r')) (pa r)

instance Alternative Parser where
  empty = Parser (const Nothing)
  Parser p <|> Parser q = Parser $ \s -> maybe (q s) Just (p s)

digit :: Parser Char
digit = Parser $ \s -> case s of
  c : cs | c `elem` "0123456789" -> Just (c, cs)
  _ -> Nothing

>>> runParser (some digit) "123abc"
Just ("123","abc")
>>> runParser (some digit) "abc"
Nothing
>>> runParser (many digit) "abc"
Just ("","abc")
>>> many Nothing :: Maybe [Int]
Just []
```

see: optional, control-monad:replicateM

@fn optional
optional :: Alternative f => f a -> f (Maybe a)

Runs an action and returns its result in `Just`, or returns `Nothing` if it fails.

`optional v` is `Just <$> v <|> pure Nothing`, so it never fails itself. In
a parser it makes a part of the grammar optional. In `IO` it catches
`IOException`s from the action.

```haskell
>>> optional (Just 3)
Just (Just 3)
>>> optional (Nothing :: Maybe Int)
Just Nothing
>>> optional [1, 2]
[Just 1,Just 2,Nothing]
>>> optional (ioError (userError "no"))
Nothing
```

see: some, <|>

## ZipList

@type ZipList
newtype ZipList a = ZipList {getZipList :: [a]}
alias: getZipList

Wraps a list with an `Applicative` instance that combines elements position by position.

`<*>` applies the *n*-th function to the *n*-th value, and the result is as
long as the shorter list, like `zipWith`. To satisfy the laws, `pure x` is an
infinite list of `x`, so never print it without taking a prefix. `ZipList`
has no `Monad` instance. `<|>` keeps the left list and appends the elements
of the right list beyond the left list's length.

```haskell
>>> ZipList [(+ 1), (* 2)] <*> ZipList [10, 20, 30]
ZipList {getZipList = [11,40]}
>>> getZipList ((,,) <$> ZipList "abc" <*> ZipList [1 ..] <*> ZipList [True, False])
[('a',1,True),('b',2,False)]
>>> take 3 (getZipList (pure 'x'))
"xxx"
>>> getZipList (traverse ZipList [[1, 2], [3, 4]])
[[1,3],[2,4]]
```

The last example shows that `sequenceA` and `traverse` in `ZipList`
transpose a list of lists.

see: data-list:zipWith, data-list:transpose

## Wrappers

@type WrappedMonad
newtype WrappedMonad m a = WrapMonad {unwrapMonad :: m a}
alias: WrapMonad, unwrapMonad

Wraps a monad and gives it `Functor`, `Applicative` and `Alternative` instances defined with the `Monad` methods.

The wrapper dates from before `Applicative` was a superclass of `Monad`. Every
monad now has an `Applicative` instance of its own, so it is rarely needed.
`WrappedMonad` has no `Show` instance.

```haskell
>>> unwrapMonad (liftA2 (+) (WrapMonad [1, 2]) (WrapMonad [10]))
[11,12]
>>> unwrapMonad (WrapMonad (Just 1) <* WrapMonad (Just 2))
Just 1
```

see: WrappedArrow

@type WrappedArrow
newtype WrappedArrow a b c = WrapArrow {unwrapArrow :: a b c}
alias: WrapArrow, unwrapArrow

Wraps an arrow and gives it `Functor` and `Applicative` instances, plus `Alternative` for arrows with `ArrowPlus`.

`WrappedArrow a b` is an applicative in the arrow's output type. For plain
functions this behaves like the `(->) r` applicative, which passes the same
input to every function.

```haskell
>>> unwrapArrow (liftA2 (+) (WrapArrow (+ 1)) (WrapArrow (* 2))) 5
16
>>> unwrapArrow (fmap show (WrapArrow (* 3))) 4
"12"
```

see: WrappedMonad
