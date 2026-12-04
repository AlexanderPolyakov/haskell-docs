---
title: Data.Complex
summary: Complex numbers in rectangular and polar form.
group: Numbers
order: 3
module: Data.Complex
imports: import Data.Complex
links: numeric
---

`Data.Complex` provides the type `Complex a` of complex numbers with real and
imaginary parts of type *a*, along with functions for converting between
rectangular and polar form. The module is usually imported unqualified:

```haskell no-test
import Data.Complex
```

A complex number is written with the constructor [[:+]], real part first.
`Complex` has `Num`, `Fractional` and `Floating` instances that require
`RealFloat a`, so in practice the component type is `Double` or `Float`.
Integer literals are converted with a zero imaginary part, and `sqrt`, `exp`,
`log` and the trigonometric functions all work on the whole complex plane.

```haskell
>>> (3 :+ 4) * (1 :+ 2) :: Complex Double
(-5.0) :+ 10.0
>>> sqrt (-1) :: Complex Double
0.0 :+ 1.0
>>> exp (0 :+ pi) :: Complex Double
(-1.0) :+ 1.2246467991473532e-16
```

`Complex` has an `Eq` instance but no `Ord` instance, because complex numbers
have no natural ordering. It is also a `Functor`, `Foldable` and
`Traversable` over its two components, which lets you map a function over
both parts at once.

## The type

@type Complex
data Complex a = !a :+ !a

Represents a complex number in rectangular form, with a real part and an imaginary part.

Both fields are strict. `abs` returns the magnitude with a zero imaginary
part, and `signum` returns the number scaled to magnitude 1.

```haskell
>>> abs (3 :+ 4) :: Complex Double
5.0 :+ 0.0
>>> signum (3 :+ 4) :: Complex Double
0.6 :+ 0.8
>>> fmap (* 2) (1 :+ 2)
2 :+ 4
>>> compare (1 :+ 0) (2 :+ 0 :: Complex Double)
error: No instance for (Ord (Complex Double))
```

see: :+, magnitude

@ctor :+
(:+) :: a -> a -> Complex a

Builds a complex number from its real part and its imaginary part.

`:+` is `infix 6`, which is the precedence of `+` but with no associativity,
so it cannot be mixed with `+` or `-` without parentheses. A negative
component is shown in parentheses.

```haskell
>>> 2 :+ 3 :: Complex Double
2.0 :+ 3.0
>>> 1 :+ (-1) :: Complex Double
1.0 :+ (-1.0)
>>> (1 :+ 2) + 3 :: Complex Double
4.0 :+ 2.0
>>> 1 :+ 2 + 3
error: Precedence parsing error, cannot mix ':+' and '+'
```

see: realPart, mkPolar

## Rectangular form

@fn realPart
realPart :: Complex a -> a
alias: imagPart

Returns the real part of a complex number. `imagPart` returns the imaginary part.

```haskell
>>> realPart (3 :+ 4)
3
>>> imagPart (3 :+ 4)
4
>>> imagPart (sqrt (-4) :: Complex Double)
2.0
```

see: :+

@fn conjugate
conjugate :: Num a => Complex a -> Complex a

Returns the complex conjugate, which has the same real part and the negated imaginary part.

A number times its conjugate is the square of its magnitude, with a zero
imaginary part.

```haskell
>>> conjugate (3 :+ 4)
3 :+ (-4)
>>> let z = 3 :+ 4 :: Complex Double
>>> z * conjugate z
25.0 :+ 0.0
```

see: magnitude

## Polar form

@fn mkPolar
mkPolar :: Floating a => a -> a -> Complex a

Builds a complex number from a magnitude and a phase angle in radians.

`mkPolar r theta` is `(r * cos theta) :+ (r * sin theta)`. The result carries
the rounding errors of `sin` and `cos`, so a component that should be zero is
often a very small number.

```haskell
>>> mkPolar 2 0 :: Complex Double
2.0 :+ 0.0
>>> mkPolar 1 pi :: Complex Double
(-1.0) :+ 1.2246467991473532e-16
>>> polar (mkPolar 5 0.5 :: Complex Double)
(5.0,0.5)
```

see: cis, polar

@fn cis
cis :: Floating a => a -> Complex a

Returns the complex number of magnitude 1 at the given angle in radians.

`cis theta` is `cos theta :+ sin theta`, which equals `exp (0 :+ theta)`.

```haskell
>>> cis 0 :: Complex Double
1.0 :+ 0.0
>>> cis (pi / 2) :: Complex Double
6.123233995736766e-17 :+ 1.0
```

see: mkPolar

@fn polar
polar :: RealFloat a => Complex a -> (a, a)

Returns the magnitude and the phase of a complex number as a pair.

`polar z` is `(magnitude z, phase z)`, and [[mkPolar]] is its inverse up to
rounding.

```haskell
>>> polar (3 :+ 4 :: Complex Double)
(5.0,0.9272952180016122)
>>> polar ((-2) :+ 0 :: Complex Double)
(2.0,3.141592653589793)
```

see: magnitude, phase, mkPolar

@fn magnitude
magnitude :: RealFloat a => Complex a -> a

Returns the magnitude, or absolute value, of a complex number.

The computation scales the components first, so it does not overflow for
large components whose squares would be infinite.

```haskell
>>> magnitude (3 :+ 4 :: Complex Double)
5.0
>>> magnitude (0 :+ 0 :: Complex Double)
0.0
>>> magnitude (1e300 :+ 1e300 :: Complex Double)
1.4142135623730952e300
```

see: phase, polar

@fn phase
phase :: RealFloat a => Complex a -> a

Returns the phase, or argument, of a complex number in radians, between -pi and pi.

`phase (x :+ y)` is `atan2 y x`, except that the phase of zero is 0. On the
negative real axis the sign of a zero imaginary part decides between pi and
-pi.

```haskell
>>> phase (0 :+ 1 :: Complex Double)
1.5707963267948966
>>> phase ((-1) :+ 0 :: Complex Double)
3.141592653589793
>>> phase ((-1) :+ (-0.0) :: Complex Double)
-3.141592653589793
>>> phase (0 :+ 0 :: Complex Double)
0.0
```

see: magnitude, numeric:atan2
