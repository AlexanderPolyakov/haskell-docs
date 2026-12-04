---
title: do Notation
summary: The do block, binds, let statements, desugaring to >>=, MonadFail, and mdo and rec.
group: Syntax
order: 5
links: expressions, patterns, bindings, control-monad
---

A `do` block sequences computations in a monad. It is the syntax Haskell
uses for I/O, but it works the same way for every instance of `Monad`,
including `Maybe`, `Either e`, lists and the state and reader monads of
`mtl` (see [[control-monad-state:]]). What sequencing means depends on the monad.
In `IO` it means running effects in order, in `Maybe` it means stopping at
the first `Nothing`, and in lists it means trying every combination.

```haskell
import Text.Read (readMaybe)

addStrings :: String -> String -> Maybe Int
addStrings a b = do
  x <- readMaybe a
  y <- readMaybe b
  pure (x + y)

>>> do { putStrLn "hello"; putStrLn "world" }
hello
world
>>> addStrings "2" "40"
Just 42
>>> addStrings "2" "x"
Nothing
>>> do { x <- [1, 2]; y <- "ab"; pure (x, y) }
[(1,'a'),(1,'b'),(2,'a'),(2,'b')]
```

A `do` block is an expression. Its type is the type of its last statement,
and every statement in it belongs to the same monad. It follows the layout
rule, so the statements of a block start in the same column (see
[[lexical:layout]]).

## Desugaring

GHC translates a `do` block into calls of `>>=` and `>>` before type
checking, one statement at a time.

| statements | translation |
|---|---|
| `do e` | `e` |
| `do { e; stmts }` | `e >> do { stmts }` |
| `do { p <- e; stmts }` | `e >>= \p -> do { stmts }` |
| `do { let decls; stmts }` | `let decls in do { stmts }` |

The bind rule is slightly more involved when *p* can fail to match, as
described in [[pattern-match-failure]]. The translation shows why each
variable bound by `<-` is in scope only in the statements after it, and why
the block needs the `Monad` class and no other.

```haskell
>>> do { x <- Just 3; y <- Just 4; pure (x * y) }
Just 12
>>> Just 3 >>= \x -> Just 4 >>= \y -> pure (x * y)
Just 12
```

With the `ApplicativeDo` extension, GHC translates blocks whose statements
do not depend on each other using `<*>`, so they need only `Applicative`
(see [[ext-syntax:]]). `QualifiedDo` lets a block use the `>>=` of a chosen
module instead of the `Monad` class.

## Statements

@syntax do
do { stmt; ... }

Sequences monadic statements, the last of which must be an expression.

Each statement is a bind `p <- e`, a `let`, or an expression. The last
statement gives the value of the whole block and must be an expression. A
`do` around a single expression has no effect, so `do e` is `e`.

`return` and `pure` do not leave the block. They wrap a value in the monad,
and a `return` in the middle of a block is a statement whose result is
discarded, so the block carries on with the next statement.

```haskell
early :: Maybe Int
early = do
  return 1
  pure 2

>>> early
Just 2
>>> :t do { putStrLn "a"; pure 1 }
do { putStrLn "a"; pure 1 } :: Num b => IO b
>>> do { return 1; Nothing } :: Maybe Int
Nothing
>>> f = do { x <- Just 1 }
error: The last statement in a 'do' block must be an expression
```

To leave a block early, use a monad whose `>>=` stops, such as `Maybe`,
`Either` or `ExceptT`, or branch with `if` and `case`. A `do` block
passed as a function argument needs `$` or parentheses, as in
`forM_ xs $ \x -> do ...`, unless the `BlockArguments` extension is on (see
[[ext-syntax:]]).

see: bind, expression-statement, let-statement

@syntax bind
p <- e

Runs a monadic action and matches its result against a pattern for the rest of the block.

If *e* has type `m a`, then *p* is matched against a value of type `a`. The
variables of *p* are in scope in all later statements of the block. The
arrow is part of the `do` syntax and has no meaning outside a `do` block, a
list comprehension or a guard.

A bind does not assign to a variable. Binding the same name again in a later
statement shadows the earlier one. To give a name to a pure value, use
[[let-statement]] instead, because `x <- 5` tries to run `5` as an action.

```haskell
>>> do { (a, b) <- Just (1, 2); pure (a + b) }
Just 3
>>> do { x <- Just 1; x <- Just (x + 10); pure x }
Just 11
>>> do { x <- 5; pure x } :: Maybe Int
error: No instance for ‘Num (Maybe Int)’
```

The GHCi prompt behaves like the inside of an `IO` block, so `x <- action`
at the prompt runs the action and binds *x*.

see: do, pattern-match-failure, let-statement

@syntax let-statement
let decls

Binds pure values for the remaining statements of a `do` block.

A `let` statement has no `in`. Its bindings are in scope in all later
statements. It takes the same declarations as any `let`, including function
definitions, and several bindings in one `let` statement must be aligned
with each other, which means indented further than the statements of the
block.

```haskell
lineLength :: IO Int
lineLength = do
  line <- pure "abc"
  let n = length line
      double x = x * 2
  pure (double n)

>>> lineLength
6
>>> do { let { x = 2 }; pure (x * 3) } :: Maybe Int
Just 6
```

A common mistake is to write `x = e` in a `do` block without `let`, which is
a parse error. Another is to use `let x = action` where `x <- action` was
meant. The `let` binds the action itself without running it.

see: bind, bindings:local-bindings, expressions:let

@syntax expression-statement
e

Runs a monadic action and discards its result.

An expression statement other than the last one is translated with `>>`, so
its result is thrown away. With `-Wall`, GHC warns when the discarded result
is not `()` (`-Wunused-do-bind`). Write `_ <- e` or `void e` from
[[control-monad:]] when the value is meant to be discarded.

```haskell
>>> :set -Wunused-do-bind
>>> warn = do { pure (5 :: Int); pure () } :: IO ()
...
    A do-notation statement discarded a result of type ‘Int’
    Suggested fix:
      Suppress this warning by saying ‘_ <- pure (5 :: Int)’
>>> :set -Wno-unused-do-bind
>>> do { print 1; print 2 }
1
2
```

`if` and `case` expressions are statements too. Inside a `do` block,
`then` and `else` can start in the same column as the `if`, and an `if`
whose branches are actions is the usual way to run an action conditionally.
For a branch with nothing to do, `when` and `unless` from [[control-monad:]]
avoid writing `else pure ()`.

```haskell
check :: Int -> IO ()
check n = do
  if n > 0
  then putStrLn "positive"
  else putStrLn "not positive"
  putStrLn "done"

>>> check 3
positive
done
```

see: do, bind

## Failure

@syntax pattern-match-failure
p <- e

Calls `fail` from `MonadFail` when the pattern of a bind does not match.

When the pattern of a bind is refutable, GHC translates the bind so that a
failed match calls `fail` with an error message, instead of throwing a
pattern-match exception. `fail` is the only method of the `MonadFail` class
(see [[control-monad:]]), so a `do` block with a refutable bind requires a
`MonadFail` instance. The effect depends on the monad.

| monad | result of a failed match |
|---|---|
| `Maybe` | `Nothing` |
| `[]` | the empty list, so that element is skipped |
| `IO` | throws an `IOError` naming the source location |
| `Either e` | compile error, because there is no `MonadFail` instance |

```haskell
>>> do { [a] <- Just [1, 2]; pure a }
Nothing
>>> do { Just v <- [Just 1, Nothing, Just 3]; pure v }
[1,3]
>>> do { Just v <- Right (Just 1); pure v } :: Either String Int
error: No instance for ‘MonadFail (Either String)’
```

In `IO` the error message gives the location of the pattern. The `LINE`
pragma in this example names the source file, as the compiler would for a
module.

```haskell
{-# LINE 1 "Single.hs" #-}
single :: IO ()
single = do
  [a] <- pure [1, 2 :: Int]
  print a

>>> single
*** Exception: user error (Pattern match failure in 'do' block at Single.hs:3:3-5)
```

Irrefutable patterns, lazy patterns `~p`, and constructor patterns of types
with only one constructor, such as tuples, never call `fail`, so they work
in any monad.

```haskell
>>> do { (a, b) <- Right (1, 2); pure (a + b) } :: Either String Int
Right 3
```

see: bind, patterns:lazy-pattern, control-monad:MonadFail

## Recursive do

@syntax mdo
mdo { stmt; ... }

Writes a `do` block in which every statement can refer to variables bound later.

`mdo` needs the `RecursiveDo` extension and a `MonadFix` instance for the
monad (see [[control-monad:]]). GHC analyses the dependencies and groups
mutually dependent statements into `rec` blocks, which are translated with
`mfix`. The result is a value defined in terms of itself, which only works
when the monad and the code are lazy enough to build it without evaluating
it first.

```haskell
{-# LANGUAGE RecursiveDo #-}

>>> mdo { xs <- Just (1 : xs); pure (take 3 xs) }
Just [1,1,1]
```

The usual applications are circuits and interpreters in which an action
needs a reference to a structure that it creates itself, such as an
`IORef` that holds a node pointing back to itself.

see: rec, do

@syntax rec
rec { stmt; ... }

Groups statements inside a `do` block that refer to each other's results.

`rec` needs the `RecursiveDo` extension. The variables bound in a `rec`
group are in scope in the whole group and in the statements after it. Only
the group is made recursive, which gives more control over the
translation than `mdo`, where GHC chooses the groups.

```haskell
{-# LANGUAGE RecursiveDo #-}

cycle12 :: Maybe [Int]
cycle12 = do
  rec xs <- Just (1 : ys)
      ys <- Just (2 : xs)
  pure (take 5 xs)

>>> cycle12
Just [1,2,1,2,1]
```

Without the extension, `rec` is an ordinary identifier, and a `rec` block is
a parse error.

see: mdo
