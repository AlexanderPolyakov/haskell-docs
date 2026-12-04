---
title: Data.Time
summary: Calendar dates, clock time, time zones, and formatting and parsing of times.
group: System
order: 13
module: Data.Time
package: time
imports: import Data.Time
links: data-fixed
---

`Data.Time` provides dates, times of day, instants on the UTC clock, time
zones and durations, along with `strftime`-style formatting and parsing. It
comes from the `time` package (version 1.12.2 with GHC 9.6.7), which ships with
GHC. The module re-exports `Data.Time.Calendar`, `Data.Time.Clock`,
`Data.Time.LocalTime` and `Data.Time.Format`, and is normally imported
unqualified:

```haskell no-test
import Data.Time
```

The library keeps separate types for separate ideas, and most conversions
between them need an explicit time zone.

| type | represents |
|---|---|
| [[Day]] | a date in the proleptic Gregorian calendar, with no time or zone |
| [[TimeOfDay]] | a wall-clock time such as 09:30, with no date |
| [[LocalTime]] | a date and a time of day, with no zone |
| [[TimeZone]] | a fixed offset from UTC, such as `+0200` |
| [[ZonedTime]] | a local time together with the zone it was read in |
| [[UTCTime]] | an instant, as a date and seconds since midnight UTC |
| [[NominalDiffTime]] | a length of time between two `UTCTime` values, in seconds |
| [[DiffTime]] | a length of time that counts leap seconds, used inside a day |
| [[CalendarDiffDays]] | a duration in months and days, for calendar arithmetic |

```haskell
>>> let t = UTCTime (fromGregorian 2024 7 14) (12 * 3600 + 30 * 60)
>>> t
2024-07-14 12:30:00 UTC
>>> addUTCTime 3600 t
2024-07-14 13:30:00 UTC
>>> utcToZonedTime (hoursToTimeZone 2) t
2024-07-14 14:30:00 +0200
>>> formatTime defaultTimeLocale "%a %d %b %Y, %H:%M" t
"Sun 14 Jul 2024, 12:30"
```

Durations are numbers. `NominalDiffTime` and `DiffTime` have `Num`,
`Fractional` and `RealFrac` instances, so a literal such as `3600` or `1.5`
is a number of seconds. Both hold picoseconds internally, as a
[[data-fixed:Pico]].

A [[TimeZone]] is only an offset and a name. The package has no time zone
database, so it cannot tell you the offset of `Europe/Paris` on a given date.
[[getTimeZone]] asks the operating system for the offset of the local zone at
a particular instant, which is enough for local time on the current machine.
For other zones you need a package such as `tz` or `timezone-series`.

ISO 8601 formatting and parsing (`iso8601Show`, `iso8601ParseM`) live in
`Data.Time.Format.ISO8601`, which `Data.Time` does not re-export. The POSIX
clock (`getPOSIXTime`, `posixSecondsToUTCTime`) is in
`Data.Time.Clock.POSIX`.

## Calendar dates

@type Day
newtype Day = ModifiedJulianDay {toModifiedJulianDay :: Integer}
alias: ModifiedJulianDay, toModifiedJulianDay

Represents a date as a count of days since 1858-11-17, the Modified Julian Day epoch.

The count is an `Integer`, so every date in the proleptic Gregorian calendar
can be represented, including dates before year 1. `Show` and `Read` use the
`yyyy-mm-dd` form. `Day` is an instance of `Enum`, so ranges of days work,
and of `Ord`, so dates compare chronologically.

```haskell
>>> ModifiedJulianDay 0
1858-11-17
>>> toModifiedJulianDay (fromGregorian 2024 1 1)
60310
>>> [fromGregorian 2024 2 27 .. fromGregorian 2024 3 1]
[2024-02-27,2024-02-28,2024-02-29,2024-03-01]
>>> succ (fromGregorian 2024 12 31)
2025-01-01
>>> read "2024-07-14" :: Day
2024-07-14
```

see: fromGregorian, toGregorian, addDays

@type Year
type Year = Integer
alias: MonthOfYear, DayOfMonth

Names the `Integer` and `Int` types used for the parts of a Gregorian date.

`type MonthOfYear = Int` counts months from 1 to 12, and
`type DayOfMonth = Int` counts days from 1. These are type synonyms, so they
document intent without adding any checking. Year 0 is 1 BC, following the
astronomical convention.

```haskell
>>> toGregorian (fromGregorian 2024 7 14)
(2024,7,14)
>>> toGregorian (fromGregorian 0 1 1)
(0,1,1)
```

see: CommonEra, January

@ctor YearMonthDay
pattern YearMonthDay :: Year -> MonthOfYear -> DayOfMonth -> Day

Constructs or matches a `Day` by its year, month and day.

As an expression it behaves like [[fromGregorian]] and clips invalid parts.
As a pattern it takes a `Day` apart like [[toGregorian]]. The pattern always
matches.

```haskell
>>> YearMonthDay 2024 July 14
2024-07-14
>>> let YearMonthDay y m d = fromGregorian 2024 7 14 in (y, m, d)
(2024,7,14)
>>> YearMonthDay 2023 2 30
2023-02-28
```

see: fromGregorian, toGregorian

@ctor CommonEra
pattern CommonEra :: Integer -> Year
alias: BeforeCommonEra

Converts between astronomical year numbers and the AD/BC (CE/BCE) numbering, which has no year 0.

`CommonEra n` is year *n* for *n* ≥ 1. `BeforeCommonEra n` is year `1 - n`, so
`BeforeCommonEra 1` is year 0. Together the two patterns are complete, so a
function that matches both covers every year.

```haskell
>>> CommonEra 2024
2024
>>> BeforeCommonEra 1
0
>>> :{
>>> era :: Year -> String
>>> era (CommonEra n) = show n ++ " CE"
>>> era (BeforeCommonEra n) = show n ++ " BCE"
>>> :}
>>> map era [2024, 0, -43]
["2024 CE","1 BCE","44 BCE"]
```

@ctor January
pattern January :: MonthOfYear
alias: February, March, April, May, June, July, August, September, October, November, December

Names the month numbers 1 to 12.

Each pattern is an `Int` constant, so it can be used where a
[[MonthOfYear]] is expected and in `case` alternatives.

```haskell
>>> December
12
>>> fromGregorian 2024 March 1
2024-03-01
>>> gregorianMonthLength 2023 February
28
```

@fn fromGregorian
fromGregorian :: Year -> MonthOfYear -> DayOfMonth -> Day

Returns the `Day` for a year, month and day, clipping out-of-range values to the nearest valid date.

The month is clipped to 1–12 and then the day to the length of that month,
so invalid input never fails. If you need to reject invalid dates, use
[[fromGregorianValid]].

```haskell
>>> fromGregorian 2024 2 29
2024-02-29
>>> fromGregorian 2023 2 29
2023-02-28
>>> fromGregorian 2024 13 40
2024-12-31
>>> fromGregorian 2024 0 0
2024-01-01
```

see: fromGregorianValid, toGregorian

@fn fromGregorianValid
fromGregorianValid :: Year -> MonthOfYear -> DayOfMonth -> Maybe Day

Returns the `Day` for a year, month and day, or `Nothing` if the date does not exist.

```haskell
>>> fromGregorianValid 2024 2 29
Just 2024-02-29
>>> fromGregorianValid 2023 2 29
Nothing
>>> fromGregorianValid 2024 13 1
Nothing
```

see: fromGregorian

@fn toGregorian
toGregorian :: Day -> (Year, MonthOfYear, DayOfMonth)

Returns the year, month and day of a `Day`.

```haskell
>>> toGregorian (fromGregorian 2024 3 1)
(2024,3,1)
>>> toGregorian (addDays (-1) (fromGregorian 2024 3 1))
(2024,2,29)
>>> toGregorian (ModifiedJulianDay 0)
(1858,11,17)
```

see: fromGregorian, YearMonthDay

@fn showGregorian
showGregorian :: Day -> String

Returns the date in `yyyy-mm-dd` form.

This is the same text that `show` produces for a `Day`. Years are padded to
four digits, and negative years get a leading minus sign.

```haskell
>>> showGregorian (fromGregorian 2024 1 5)
"2024-01-05"
>>> showGregorian (fromGregorian 12345 1 1)
"12345-01-01"
>>> showGregorian (fromGregorian (-44) 3 15)
"-0044-03-15"
```

see: formatTime

@fn gregorianMonthLength
gregorianMonthLength :: Year -> MonthOfYear -> DayOfMonth

Returns the number of days in a month of a given year.

```haskell
>>> gregorianMonthLength 2024 2
29
>>> gregorianMonthLength 2023 February
28
>>> gregorianMonthLength 2024 12
31
```

@fn isLeapYear
isLeapYear :: Year -> Bool

Returns `True` if the year has 366 days in the Gregorian calendar.

A year is a leap year if it is divisible by 4, except for years divisible by
100 that are not divisible by 400.

```haskell
>>> isLeapYear 2024
True
>>> isLeapYear 1900
False
>>> isLeapYear 2000
True
```

## Date arithmetic

@fn addDays
addDays :: Integer -> Day -> Day

Returns the date a number of days after the given date, or before it if the number is negative.

```haskell
>>> addDays 30 (fromGregorian 2024 2 1)
2024-03-02
>>> addDays (-1) (fromGregorian 2024 1 1)
2023-12-31
```

see: diffDays, addGregorianMonthsClip

@fn diffDays
diffDays :: Day -> Day -> Integer

Returns the number of days from the second date to the first.

The result is positive when the first date is later.

```haskell
>>> diffDays (fromGregorian 2024 12 25) (fromGregorian 2024 1 1)
359
>>> diffDays (fromGregorian 2024 1 1) (fromGregorian 2024 12 25)
-359
```

see: addDays, diffGregorianDurationClip

@fn addGregorianMonthsClip
addGregorianMonthsClip :: Integer -> Day -> Day
addGregorianMonthsRollOver :: Integer -> Day -> Day
alias: addGregorianMonthsRollOver

Adds a number of months to a date, clipping a day that falls past the end of the month to the last day.

Adding a month to January 31 has no obvious answer. `addGregorianMonthsClip`
moves the day back to the end of the target month, so the result is
February 29 in 2024. `addGregorianMonthsRollOver` carries the extra days into
the next month instead, which gives March 2. A negative count subtracts
months.

```haskell
>>> addGregorianMonthsClip 1 (fromGregorian 2024 1 31)
2024-02-29
>>> addGregorianMonthsRollOver 1 (fromGregorian 2024 1 31)
2024-03-02
>>> addGregorianMonthsClip (-1) (fromGregorian 2024 3 31)
2024-02-29
>>> addGregorianMonthsClip 1 (fromGregorian 2024 1 15)
2024-02-15
```

see: addGregorianYearsClip, addGregorianDurationClip

@fn addGregorianYearsClip
addGregorianYearsClip :: Integer -> Day -> Day
addGregorianYearsRollOver :: Integer -> Day -> Day
alias: addGregorianYearsRollOver

Adds a number of years to a date, clipping February 29 to February 28 in a common year.

The only date affected by the choice is February 29. `addGregorianYearsRollOver`
turns it into March 1 when the target year is not a leap year.

```haskell
>>> addGregorianYearsClip 1 (fromGregorian 2024 2 29)
2025-02-28
>>> addGregorianYearsRollOver 1 (fromGregorian 2024 2 29)
2025-03-01
>>> addGregorianYearsClip 4 (fromGregorian 2024 2 29)
2028-02-29
```

see: addGregorianMonthsClip

@type CalendarDiffDays
data CalendarDiffDays = CalendarDiffDays {cdMonths :: Integer, cdDays :: Integer}
alias: cdMonths, cdDays

Represents a calendar duration as a number of months and a number of days.

Months and days are kept apart because a month has no fixed length. The
`Semigroup` instance adds the two fields separately, and `mempty` is the zero
duration. `Show` uses the ISO 8601 duration form `PnMnD`. Values with the
same total length but different fields are not equal.

```haskell
>>> CalendarDiffDays 1 10
P1M10D
>>> calendarMonth <> calendarDay
P1M1D
>>> mempty :: CalendarDiffDays
P0M0D
>>> cdMonths (calendarYear <> calendarMonth)
13
>>> calendarYear == CalendarDiffDays 0 365
False
```

see: addGregorianDurationClip, calendarDay

@value calendarDay
calendarDay :: CalendarDiffDays
calendarWeek :: CalendarDiffDays
calendarMonth :: CalendarDiffDays
calendarYear :: CalendarDiffDays
alias: calendarWeek, calendarMonth, calendarYear

Holds the durations of one day, one week (seven days), one month and one year (twelve months).

```haskell
>>> calendarDay
P0M1D
>>> calendarWeek
P0M7D
>>> calendarMonth
P1M0D
>>> calendarYear
P12M0D
```

see: scaleCalendarDiffDays

@fn scaleCalendarDiffDays
scaleCalendarDiffDays :: Integer -> CalendarDiffDays -> CalendarDiffDays

Multiplies both fields of a calendar duration by an integer.

```haskell
>>> scaleCalendarDiffDays 3 calendarWeek
P0M21D
>>> scaleCalendarDiffDays (-1) (CalendarDiffDays 1 2)
P-1M-2D
```

@fn addGregorianDurationClip
addGregorianDurationClip :: CalendarDiffDays -> Day -> Day
addGregorianDurationRollOver :: CalendarDiffDays -> Day -> Day
alias: addGregorianDurationRollOver

Adds a calendar duration to a date, first the months and then the days.

The months are added with [[addGregorianMonthsClip]] or
[[addGregorianMonthsRollOver]], and then the days with [[addDays]].

```haskell
>>> addGregorianDurationClip (CalendarDiffDays 1 1) (fromGregorian 2024 1 31)
2024-03-01
>>> addGregorianDurationRollOver (CalendarDiffDays 1 1) (fromGregorian 2024 1 31)
2024-03-03
>>> addGregorianDurationClip calendarYear (fromGregorian 2024 7 14)
2025-07-14
```

see: diffGregorianDurationClip

@fn diffGregorianDurationClip
diffGregorianDurationClip :: Day -> Day -> CalendarDiffDays
diffGregorianDurationRollOver :: Day -> Day -> CalendarDiffDays
alias: diffGregorianDurationRollOver

Returns the calendar duration from the second date to the first, in whole months plus days.

The result is the duration that the matching add function needs to get from
the second date back to the first, so
`addGregorianDurationClip (diffGregorianDurationClip a b) b == a`. The two
variants can disagree when the start date is near the end of a month.

```haskell
>>> diffGregorianDurationClip (fromGregorian 2024 3 31) (fromGregorian 2024 1 31)
P2M0D
>>> diffGregorianDurationClip (fromGregorian 2024 3 1) (fromGregorian 2024 1 31)
P1M1D
>>> diffGregorianDurationRollOver (fromGregorian 2024 3 1) (fromGregorian 2024 1 31)
P1M-1D
```

see: addGregorianDurationClip, diffDays

## Days of the week

@type DayOfWeek
data DayOfWeek = Monday | Tuesday | Wednesday | Thursday | Friday | Saturday | Sunday
alias: Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday

Represents a day of the week.

The `Enum` instance follows ISO 8601, so `fromEnum` maps Monday to 1 and
Sunday to 7, and `toEnum` accepts any `Int`, taking it modulo 7. The
enumeration is cyclic, which means `[Monday ..]` is an infinite list and
`[Friday .. Monday]` wraps around the weekend. `Ord` puts Monday first.

```haskell
>>> fromEnum Sunday
7
>>> toEnum 0 :: DayOfWeek
Sunday
>>> succ Sunday
Monday
>>> [Friday .. Monday]
[Friday,Saturday,Sunday,Monday]
>>> take 9 [Monday ..]
[Monday,Tuesday,Wednesday,Thursday,Friday,Saturday,Sunday,Monday,Tuesday]
```

see: dayOfWeek

@fn dayOfWeek
dayOfWeek :: Day -> DayOfWeek

Returns the day of the week of a date.

```haskell
>>> dayOfWeek (fromGregorian 2024 7 14)
Sunday
>>> dayOfWeek (fromGregorian 2000 1 1)
Saturday
```

@fn dayOfWeekDiff
dayOfWeekDiff :: DayOfWeek -> DayOfWeek -> Int

Returns the number of days from the second weekday forward to the first, between 0 and 6.

```haskell
>>> dayOfWeekDiff Monday Sunday
1
>>> dayOfWeekDiff Sunday Monday
6
>>> dayOfWeekDiff Friday Friday
0
```

@fn firstDayOfWeekOnAfter
firstDayOfWeekOnAfter :: DayOfWeek -> Day -> Day

Returns the first date on or after the given date that falls on the given weekday.

```haskell
>>> firstDayOfWeekOnAfter Monday (fromGregorian 2024 7 14)
2024-07-15
>>> firstDayOfWeekOnAfter Sunday (fromGregorian 2024 7 14)
2024-07-14
```

see: weekFirstDay

@fn weekAllDays
weekAllDays :: DayOfWeek -> Day -> [Day]

Returns the seven days of the week that contains the date, where weeks start on the given weekday.

```haskell
>>> weekAllDays Monday (fromGregorian 2024 7 14)
[2024-07-08,2024-07-09,2024-07-10,2024-07-11,2024-07-12,2024-07-13,2024-07-14]
>>> head (weekAllDays Sunday (fromGregorian 2024 7 17))
2024-07-14
```

see: weekFirstDay

@fn weekFirstDay
weekFirstDay :: DayOfWeek -> Day -> Day
weekLastDay :: DayOfWeek -> Day -> Day
alias: weekLastDay

Returns the first or last day of the week that contains the date, where weeks start on the given weekday.

```haskell
>>> weekFirstDay Monday (fromGregorian 2024 7 14)
2024-07-08
>>> weekLastDay Monday (fromGregorian 2024 7 14)
2024-07-14
>>> weekFirstDay Sunday (fromGregorian 2024 7 14)
2024-07-14
```

see: weekAllDays

## Periods

@class DayPeriod
class Ord p => DayPeriod p

Types whose values stand for a run of consecutive days, such as a single day or a year.

The methods are [[periodFirstDay]], [[periodLastDay]] and [[dayPeriod]], and
all three are required. In `Data.Time` the instances are `Day` (a period of
one day) and `Year`. The `time` package has further instances for months,
quarters and ISO weeks in `Data.Time.Calendar.Month` and related modules.

The functions [[periodAllDays]], [[periodLength]], [[periodFromDay]],
[[periodToDay]] and [[periodToDayValid]] work for every instance. Because
`Year` is a synonym for `Integer`, a literal year needs a type annotation.

```haskell
>>> periodLength (2024 :: Year)
366
>>> periodLength (fromGregorian 2024 7 14)
1
```

@method periodFirstDay
periodFirstDay :: DayPeriod p => p -> Day
alias: periodLastDay

Returns the first or the last day of a period.

```haskell
>>> periodFirstDay (2024 :: Year)
2024-01-01
>>> periodLastDay (2024 :: Year)
2024-12-31
```

@method dayPeriod
dayPeriod :: DayPeriod p => Day -> p

Returns the period that contains a date.

```haskell
>>> dayPeriod (fromGregorian 2024 7 14) :: Year
2024
```

@fn periodAllDays
periodAllDays :: DayPeriod p => p -> [Day]

Returns every day of a period, in order.

```haskell
>>> take 3 (periodAllDays (2024 :: Year))
[2024-01-01,2024-01-02,2024-01-03]
>>> length (periodAllDays (2023 :: Year))
365
```

@fn periodLength
periodLength :: DayPeriod p => p -> Int

Returns the number of days in a period.

```haskell
>>> periodLength (2023 :: Year)
365
>>> periodLength (2024 :: Year)
366
```

@fn periodFromDay
periodFromDay :: DayPeriod p => Day -> (p, Int)

Returns the period that contains a date and the position of the date in it, counting from 1.

```haskell
>>> periodFromDay (fromGregorian 2024 3 1) :: (Year, Int)
(2024,61)
>>> periodFromDay (fromGregorian 2024 1 1) :: (Year, Int)
(2024,1)
```

see: periodToDay

@fn periodToDay
periodToDay :: DayPeriod p => p -> Int -> Day

Returns the day at a 1-based position in a period.

The position is not checked, so a position outside the period gives a day
before or after it. Use [[periodToDayValid]] to reject such positions.

```haskell
>>> periodToDay (2024 :: Year) 60
2024-02-29
>>> periodToDay (2023 :: Year) 0
2022-12-31
>>> periodToDay (2023 :: Year) 400
2024-02-04
```

see: periodFromDay, periodToDayValid

@fn periodToDayValid
periodToDayValid :: DayPeriod p => p -> Int -> Maybe Day

Returns the day at a 1-based position in a period, or `Nothing` if the position is outside the period.

```haskell
>>> periodToDayValid (2024 :: Year) 366
Just 2024-12-31
>>> periodToDayValid (2023 :: Year) 366
Nothing
```

see: periodToDay

## UTC time and durations

@type UTCTime
data UTCTime = UTCTime {utctDay :: Day, utctDayTime :: DiffTime}
alias: utctDay, utctDayTime

Represents an instant as a date and the time elapsed since midnight UTC on that date.

`utctDayTime` should lie between 0 and 86401 seconds. Values from 86400
upward stand for a leap second, which is shown as second 60. The constructor
does not check the range, so build values with times inside the day, or
start from midnight and use [[addUTCTime]]. `UTCTime` has `Eq`, `Ord`, `Show` and
`Read` instances. `Read` accepts the time with or without the `UTC` suffix.

```haskell
>>> UTCTime (fromGregorian 2024 7 14) 45000
2024-07-14 12:30:00 UTC
>>> utctDay (UTCTime (fromGregorian 2024 7 14) 45000)
2024-07-14
>>> UTCTime (fromGregorian 2016 12 31) 86400.5
2016-12-31 23:59:60.5 UTC
>>> read "2024-07-14 12:30:00" :: UTCTime
2024-07-14 12:30:00 UTC
```

see: getCurrentTime, addUTCTime, utcToZonedTime

@type NominalDiffTime
newtype NominalDiffTime

Represents the length of time between two `UTCTime` values, in seconds, with every day counted as 86400 seconds.

The precision is one picosecond. Leap seconds are ignored, which is why the
difference is called nominal, and which matches how POSIX time works. Numeric
literals are seconds. `Show` appends an `s`. To get a plain number, use
`realToFrac` or [[nominalDiffTimeToSeconds]].

```haskell
>>> 90 :: NominalDiffTime
90s
>>> 0.1 + 0.2 :: NominalDiffTime
0.3s
>>> realToFrac (90.5 :: NominalDiffTime) :: Double
90.5
>>> truncate (90.7 :: NominalDiffTime) :: Int
90
```

Because the representation is fixed-point, `0.1 + 0.2` is exactly `0.3`,
which is not the case for `Double`.

see: diffUTCTime, addUTCTime, DiffTime

@type DiffTime
newtype DiffTime

Represents a length of time in seconds, with picosecond precision, counting leap seconds as real seconds.

`DiffTime` is used for the time within a day in [[UTCTime]]. For differences
between instants use [[NominalDiffTime]]. The two types have the same
numeric instances, and `realToFrac` converts between them.

```haskell
>>> 1.5 :: DiffTime
1.5s
>>> secondsToDiffTime 86401
86401s
>>> realToFrac (1.5 :: DiffTime) :: NominalDiffTime
1.5s
```

see: secondsToDiffTime, picosecondsToDiffTime

@value nominalDay
nominalDay :: NominalDiffTime

Holds one day, 86400 seconds, as a `NominalDiffTime`.

```haskell
>>> nominalDay
86400s
>>> addUTCTime nominalDay (UTCTime (fromGregorian 2024 7 14) 0)
2024-07-15 00:00:00 UTC
```

@fn addUTCTime
addUTCTime :: NominalDiffTime -> UTCTime -> UTCTime

Adds a duration to an instant.

A negative duration moves backward. The result has its time part within the
day, and a starting point inside a leap second counts as the end of that day.

```haskell
>>> let t = UTCTime (fromGregorian 2024 7 14) 45000
>>> addUTCTime 3600 t
2024-07-14 13:30:00 UTC
>>> addUTCTime (-50000) t
2024-07-13 22:36:40 UTC
>>> addUTCTime 3600 (UTCTime (fromGregorian 2016 12 31) 86400.5)
2017-01-01 01:00:00 UTC
```

see: diffUTCTime

@fn diffUTCTime
diffUTCTime :: UTCTime -> UTCTime -> NominalDiffTime

Returns the time from the second instant to the first.

The result is positive when the first instant is later.

```haskell
>>> let t = UTCTime (fromGregorian 2024 7 14) 45000
>>> diffUTCTime (addUTCTime 90 t) t
90s
>>> diffUTCTime t (UTCTime (fromGregorian 2024 7 15) 0)
-41400s
```

see: addUTCTime

@fn secondsToNominalDiffTime
secondsToNominalDiffTime :: Pico -> NominalDiffTime

Converts a number of seconds to a `NominalDiffTime`.

```haskell
>>> secondsToNominalDiffTime 1.5
1.5s
```

see: nominalDiffTimeToSeconds

@fn nominalDiffTimeToSeconds
nominalDiffTimeToSeconds :: NominalDiffTime -> Pico

Returns the number of seconds in a `NominalDiffTime` as a fixed-point number.

```haskell
>>> nominalDiffTimeToSeconds 2.25
2.250000000000
```

see: secondsToNominalDiffTime

@fn secondsToDiffTime
secondsToDiffTime :: Integer -> DiffTime

Converts a whole number of seconds to a `DiffTime`.

```haskell
>>> secondsToDiffTime 3600
3600s
```

see: picosecondsToDiffTime

@fn picosecondsToDiffTime
picosecondsToDiffTime :: Integer -> DiffTime

Converts a number of picoseconds to a `DiffTime`.

```haskell
>>> picosecondsToDiffTime 1500000000000
1.5s
>>> picosecondsToDiffTime 1
0.000000000001s
```

see: diffTimeToPicoseconds

@fn diffTimeToPicoseconds
diffTimeToPicoseconds :: DiffTime -> Integer

Returns the number of picoseconds in a `DiffTime`.

```haskell
>>> diffTimeToPicoseconds 1.5
1500000000000
```

see: picosecondsToDiffTime

@fn getCurrentTime
getCurrentTime :: IO UTCTime

Returns the current time from the system clock.

The system clock can be adjusted while the program runs, so two readings are
not guaranteed to increase. For measuring elapsed time, `getMonotonicTime`
from `GHC.Clock` is a better choice.

```haskell
>>> t <- getCurrentTime
>>> utctDay t > fromGregorian 2024 1 1
True
```

see: getZonedTime, getTime_resolution

@value getTime_resolution
getTime_resolution :: DiffTime

Holds the resolution of the clock that [[getCurrentTime]] reads.

The value depends on the platform. On Linux it is one nanosecond.

```haskell
>>> getTime_resolution > 0
True
```

@type UniversalTime
newtype UniversalTime = ModJulianDate {getModJulianDate :: Rational}
alias: ModJulianDate, getModJulianDate

Represents UT1 time, which follows the rotation of the Earth, as a fractional Modified Julian Date.

UT1 is used in astronomy. Most programs want [[UTCTime]] instead. The
`Show` instance prints the time as a local time at longitude 0.

```haskell
>>> ModJulianDate 60505.5
2024-07-14 12:00:00
>>> getModJulianDate (ModJulianDate 60505.5)
121011 % 2
```

see: localTimeToUT1, ut1ToLocalTime

@type CalendarDiffTime
data CalendarDiffTime = CalendarDiffTime {ctMonths :: Integer, ctTime :: NominalDiffTime}
alias: ctMonths, ctTime

Represents a duration as a number of months plus a length of time.

This is the clock-time counterpart of [[CalendarDiffDays]]. The `Semigroup`
instance adds the fields separately. `Show` uses the ISO 8601 form
`PnMTnS`.

```haskell
>>> CalendarDiffTime 1 3600
P1MT3600S
>>> CalendarDiffTime 1 3600 <> CalendarDiffTime 0 60
P1MT3660S
>>> ctTime (CalendarDiffTime 1 3600)
3600s
```

see: calendarTimeDays, calendarTimeTime

@fn calendarTimeDays
calendarTimeDays :: CalendarDiffDays -> CalendarDiffTime

Converts a duration in months and days to a `CalendarDiffTime`, turning each day into 86400 seconds.

```haskell
>>> calendarTimeDays calendarMonth
P1MT0S
>>> calendarTimeDays (CalendarDiffDays 1 2)
P1MT172800S
```

@fn calendarTimeTime
calendarTimeTime :: NominalDiffTime -> CalendarDiffTime

Converts a length of time to a `CalendarDiffTime` with zero months.

```haskell
>>> calendarTimeTime 90
P0MT90S
```

@fn scaleCalendarDiffTime
scaleCalendarDiffTime :: Integer -> CalendarDiffTime -> CalendarDiffTime

Multiplies both fields of a `CalendarDiffTime` by an integer.

```haskell
>>> scaleCalendarDiffTime 2 (CalendarDiffTime 1 3600)
P2MT7200S
```

## Time of day

@type TimeOfDay
data TimeOfDay = TimeOfDay {todHour :: Int, todMin :: Int, todSec :: Pico}
alias: todHour, todMin, todSec

Represents a wall-clock time as hours, minutes and seconds, with no date or zone.

Hours run from 0 to 23 and minutes from 0 to 59. Seconds run from 0 up to,
but excluding, 61, so a leap second can be written as second 60. The
constructor does not check any of these ranges. Use [[makeTimeOfDayValid]]
to build a checked value.

```haskell
>>> TimeOfDay 9 30 15.5
09:30:15.5
>>> todSec (TimeOfDay 9 30 15.5)
15.500000000000
>>> TimeOfDay 25 70 99
25:70:99
```

see: makeTimeOfDayValid, LocalTime

@value midnight
midnight :: TimeOfDay
midday :: TimeOfDay
alias: midday

Holds the times 00:00:00 and 12:00:00.

```haskell
>>> midnight
00:00:00
>>> midday
12:00:00
```

@fn makeTimeOfDayValid
makeTimeOfDayValid :: Int -> Int -> Pico -> Maybe TimeOfDay

Returns a `TimeOfDay` for an hour, minute and second, or `Nothing` if any of them is out of range.

A second of 60 or more (below 61) is accepted for leap seconds.

```haskell
>>> makeTimeOfDayValid 9 30 0
Just 09:30:00
>>> makeTimeOfDayValid 25 0 0
Nothing
>>> makeTimeOfDayValid 23 59 60.5
Just 23:59:60.5
```

@fn timeToTimeOfDay
timeToTimeOfDay :: DiffTime -> TimeOfDay
pastMidnight :: DiffTime -> TimeOfDay
alias: pastMidnight

Converts the time elapsed since midnight to a `TimeOfDay`.

`pastMidnight` is another name for the same function. Values of 86400
seconds and more are treated as a leap second.

```haskell
>>> timeToTimeOfDay 45000
12:30:00
>>> pastMidnight 3661
01:01:01
>>> timeToTimeOfDay 86400.5
23:59:60.5
```

see: timeOfDayToTime

@fn timeOfDayToTime
timeOfDayToTime :: TimeOfDay -> DiffTime
sinceMidnight :: TimeOfDay -> DiffTime
alias: sinceMidnight

Returns the time elapsed since midnight as a `DiffTime`.

`sinceMidnight` is another name for the same function.

```haskell
>>> timeOfDayToTime (TimeOfDay 12 30 0)
45000s
>>> sinceMidnight (TimeOfDay 1 1 1)
3661s
```

see: timeToTimeOfDay

@fn timeToDaysAndTimeOfDay
timeToDaysAndTimeOfDay :: NominalDiffTime -> (Integer, TimeOfDay)

Splits a length of time into whole days and the time of day that remains.

The day count is rounded toward negative infinity, so the time of day is
never negative.

```haskell
>>> timeToDaysAndTimeOfDay 100000
(1,03:46:40)
>>> timeToDaysAndTimeOfDay (-3600)
(-1,23:00:00)
```

see: daysAndTimeOfDayToTime

@fn daysAndTimeOfDayToTime
daysAndTimeOfDayToTime :: Integer -> TimeOfDay -> NominalDiffTime

Returns the length of time made up of a number of days and a time of day.

```haskell
>>> daysAndTimeOfDayToTime 1 (TimeOfDay 3 46 40)
100000s
```

see: timeToDaysAndTimeOfDay

@fn dayFractionToTimeOfDay
dayFractionToTimeOfDay :: Rational -> TimeOfDay

Converts a fraction of a day, between 0 and 1, to a `TimeOfDay`.

```haskell
>>> dayFractionToTimeOfDay 0.75
18:00:00
>>> dayFractionToTimeOfDay (1 / 3)
08:00:00
```

see: timeOfDayToDayFraction

@fn timeOfDayToDayFraction
timeOfDayToDayFraction :: TimeOfDay -> Rational

Returns the fraction of a day that has passed at a `TimeOfDay`.

```haskell
>>> timeOfDayToDayFraction (TimeOfDay 6 0 0)
1 % 4
>>> timeOfDayToDayFraction midday
1 % 2
```

see: dayFractionToTimeOfDay

@fn utcToLocalTimeOfDay
utcToLocalTimeOfDay :: TimeZone -> TimeOfDay -> (Integer, TimeOfDay)

Converts a UTC time of day to the local time of day in a zone, with the change of date (-1, 0 or 1).

```haskell
>>> utcToLocalTimeOfDay (hoursToTimeZone 5) (TimeOfDay 22 0 0)
(1,03:00:00)
>>> utcToLocalTimeOfDay (hoursToTimeZone 5) (TimeOfDay 12 0 0)
(0,17:00:00)
```

see: localToUTCTimeOfDay

@fn localToUTCTimeOfDay
localToUTCTimeOfDay :: TimeZone -> TimeOfDay -> (Integer, TimeOfDay)

Converts a local time of day in a zone to the UTC time of day, with the change of date (-1, 0 or 1).

```haskell
>>> localToUTCTimeOfDay (hoursToTimeZone 5) (TimeOfDay 2 0 0)
(-1,21:00:00)
```

see: utcToLocalTimeOfDay

## Time zones

@type TimeZone
data TimeZone = TimeZone {timeZoneMinutes :: Int, timeZoneSummerOnly :: Bool, timeZoneName :: String}
alias: timeZoneMinutes, timeZoneSummerOnly, timeZoneName

Represents a fixed offset from UTC in minutes, with a flag for daylight saving time and a name.

The offset is positive east of Greenwich. A `TimeZone` describes one offset
only, so a region that switches to summer time uses two values, such as
`CET` and `CEST`. `Show` prints the name, or the offset if the name is
empty. `Eq` compares all three fields.

```haskell
>>> TimeZone 60 False "CET"
CET
>>> minutesToTimeZone (-330)
-0530
>>> timeZoneSummerOnly (TimeZone 120 True "CEST")
True
>>> read "+0530" :: TimeZone
+0530
```

see: utc, hoursToTimeZone, getTimeZone

@value utc
utc :: TimeZone

Holds the UTC time zone, with offset zero and the name `"UTC"`.

```haskell
>>> utc
UTC
>>> timeZoneMinutes utc
0
>>> hoursToTimeZone 0 == utc
False
```

The last example is `False` because `hoursToTimeZone 0` has an empty name.

@fn hoursToTimeZone
hoursToTimeZone :: Int -> TimeZone

Returns an unnamed time zone with an offset of a whole number of hours.

```haskell
>>> hoursToTimeZone 2
+0200
>>> hoursToTimeZone (-5)
-0500
```

see: minutesToTimeZone

@fn minutesToTimeZone
minutesToTimeZone :: Int -> TimeZone

Returns an unnamed time zone with an offset in minutes.

```haskell
>>> minutesToTimeZone 330
+0530
>>> minutesToTimeZone 0
+0000
```

see: hoursToTimeZone

@fn timeZoneOffsetString
timeZoneOffsetString :: TimeZone -> String

Returns the offset of a zone in `±HHMM` form.

```haskell
>>> timeZoneOffsetString (minutesToTimeZone 330)
"+0530"
>>> timeZoneOffsetString utc
"+0000"
```

see: timeZoneOffsetString'

@fn timeZoneOffsetString'
timeZoneOffsetString' :: Maybe Char -> TimeZone -> String

Returns the offset of a zone in `±HHMM` form, padding the hours with the given character, or not at all for `Nothing`.

```haskell
>>> timeZoneOffsetString' (Just '0') (minutesToTimeZone (-90))
"-0130"
>>> timeZoneOffsetString' Nothing (minutesToTimeZone (-90))
"-130"
>>> timeZoneOffsetString' (Just ' ') (minutesToTimeZone 330)
"+ 530"
```

see: timeZoneOffsetString

@fn getCurrentTimeZone
getCurrentTimeZone :: IO TimeZone

Returns the local time zone in effect now, as configured on the system.

The result comes from the C library, so it honours the `TZ` environment
variable. It is the offset in effect at the moment of the call. Use
[[getTimeZone]] for another instant, because the offset changes with
daylight saving time.

```haskell
>>> tz <- getCurrentTimeZone
>>> abs (timeZoneMinutes tz) <= 14 * 60
True
```

see: getTimeZone, getZonedTime

@fn getTimeZone
getTimeZone :: UTCTime -> IO TimeZone

Returns the local time zone that was or will be in effect at the given instant.

```haskell
>>> tz <- getTimeZone (UTCTime (fromGregorian 2024 1 15) 0)
>>> abs (timeZoneMinutes tz) <= 14 * 60
True
```

see: getCurrentTimeZone

## Local and zoned time

@type LocalTime
data LocalTime = LocalTime {localDay :: Day, localTimeOfDay :: TimeOfDay}
alias: localDay, localTimeOfDay

Represents a date and time of day as read from a wall clock, without a time zone.

A `LocalTime` does not identify an instant until you supply a [[TimeZone]].
It has `Eq`, `Ord`, `Show` and `Read` instances.

```haskell
>>> LocalTime (fromGregorian 2024 7 14) (TimeOfDay 9 30 0)
2024-07-14 09:30:00
>>> localDay (read "2024-07-14 09:30:00")
2024-07-14
```

see: utcToLocalTime, localTimeToUTC, ZonedTime

@fn utcToLocalTime
utcToLocalTime :: TimeZone -> UTCTime -> LocalTime

Converts an instant to the local time in a zone.

```haskell
>>> utcToLocalTime (hoursToTimeZone (-7)) (UTCTime (fromGregorian 2024 7 14) 45000)
2024-07-14 05:30:00
>>> utcToLocalTime (hoursToTimeZone 14) (UTCTime (fromGregorian 2024 7 14) 45000)
2024-07-15 02:30:00
```

see: localTimeToUTC, utcToZonedTime

@fn localTimeToUTC
localTimeToUTC :: TimeZone -> LocalTime -> UTCTime

Converts a local time in a zone to an instant.

```haskell
>>> localTimeToUTC (hoursToTimeZone 2) (LocalTime (fromGregorian 2024 7 14) (TimeOfDay 9 30 0))
2024-07-14 07:30:00 UTC
>>> localTimeToUTC (TimeZone 120 True "CEST") (LocalTime (fromGregorian 2024 7 14) midnight)
2024-07-13 22:00:00 UTC
```

see: utcToLocalTime

@fn addLocalTime
addLocalTime :: NominalDiffTime -> LocalTime -> LocalTime

Adds a duration to a local time, ignoring any time zone changes.

```haskell
>>> addLocalTime 86400 (LocalTime (fromGregorian 2024 7 14) (TimeOfDay 9 30 0))
2024-07-15 09:30:00
>>> addLocalTime (-60) (LocalTime (fromGregorian 2024 1 1) midnight)
2023-12-31 23:59:00
```

see: diffLocalTime, addUTCTime

@fn diffLocalTime
diffLocalTime :: LocalTime -> LocalTime -> NominalDiffTime

Returns the time from the second local time to the first, ignoring any time zone changes.

```haskell
>>> diffLocalTime (LocalTime (fromGregorian 2024 7 14) (TimeOfDay 9 30 0)) (LocalTime (fromGregorian 2024 7 13) midnight)
120600s
```

see: addLocalTime, diffUTCTime

@fn localTimeToUT1
localTimeToUT1 :: Rational -> LocalTime -> UniversalTime

Converts a local mean solar time at a longitude, in degrees east, to UT1.

```haskell
>>> getModJulianDate (localTimeToUT1 0 (LocalTime (fromGregorian 2024 7 14) midday))
121011 % 2
```

see: ut1ToLocalTime

@fn ut1ToLocalTime
ut1ToLocalTime :: Rational -> UniversalTime -> LocalTime

Converts UT1 to the local mean solar time at a longitude, in degrees east.

```haskell
>>> ut1ToLocalTime 0 (ModJulianDate 60505.5)
2024-07-14 12:00:00
>>> ut1ToLocalTime 180 (ModJulianDate 60505.5)
2024-07-15 00:00:00
```

see: localTimeToUT1

@type ZonedTime
data ZonedTime = ZonedTime {zonedTimeToLocalTime :: LocalTime, zonedTimeZone :: TimeZone}
alias: zonedTimeToLocalTime, zonedTimeZone

Represents a local time together with the time zone it belongs to.

A `ZonedTime` identifies an instant and also remembers how to display it.
It has no `Eq` or `Ord` instance, because two values with different zones can
denote the same instant. To compare them, convert both with
[[zonedTimeToUTC]].

```haskell
>>> let z = utcToZonedTime (hoursToTimeZone 2) (UTCTime (fromGregorian 2024 7 14) 45000)
>>> z
2024-07-14 14:30:00 +0200
>>> zonedTimeToLocalTime z
2024-07-14 14:30:00
>>> zonedTimeZone z
+0200
>>> z == z
error: No instance for (Eq ZonedTime)
```

see: getZonedTime, utcToZonedTime

@fn utcToZonedTime
utcToZonedTime :: TimeZone -> UTCTime -> ZonedTime

Converts an instant to a `ZonedTime` in the given zone.

```haskell
>>> utcToZonedTime (TimeZone 120 True "CEST") (UTCTime (fromGregorian 2024 7 14) 45000)
2024-07-14 14:30:00 CEST
>>> utcToZonedTime utc (UTCTime (fromGregorian 2024 7 14) 45000)
2024-07-14 12:30:00 UTC
```

see: zonedTimeToUTC, utcToLocalZonedTime

@fn zonedTimeToUTC
zonedTimeToUTC :: ZonedTime -> UTCTime

Converts a `ZonedTime` to the instant it denotes.

```haskell
>>> zonedTimeToUTC (read "2024-07-14 14:30:00 +0200")
2024-07-14 12:30:00 UTC
```

see: utcToZonedTime

@fn getZonedTime
getZonedTime :: IO ZonedTime

Returns the current time in the local time zone.

```haskell
>>> t <- getCurrentTime
>>> z <- getZonedTime
>>> zonedTimeToUTC z >= t
True
```

see: getCurrentTime, utcToLocalZonedTime

@fn utcToLocalZonedTime
utcToLocalZonedTime :: UTCTime -> IO ZonedTime

Converts an instant to a `ZonedTime` in the local time zone in effect at that instant.

```haskell
>>> let t = UTCTime (fromGregorian 2024 7 14) 45000
>>> z <- utcToLocalZonedTime t
>>> zonedTimeToUTC z == t
True
```

see: getTimeZone, utcToZonedTime

## Formatting

@class FormatTime
class FormatTime t

Types that [[formatTime]] can render.

The instances are `Day`, `TimeOfDay`, `LocalTime`, `TimeZone`, `ZonedTime`,
`UTCTime`, `UniversalTime`, `DayOfWeek`, `NominalDiffTime`, `DiffTime`,
`CalendarDiffDays` and `CalendarDiffTime`. The class method is not exported
from `Data.Time`, so you cannot write new instances from this module.

```haskell
>>> formatTime defaultTimeLocale "%A" Monday
"Monday"
>>> formatTime defaultTimeLocale "%H:%M" (TimeOfDay 9 5 0)
"09:05"
```

@fn formatTime
formatTime :: FormatTime t => TimeLocale -> String -> t -> String

Renders a time value as text following a `strftime`-style format string.

Characters other than `%` sequences are copied as they are. A specifier that
the value has no data for produces nothing, so `%H` applied to a `Day` gives
an empty string. The common specifiers are:

| specifier | meaning | example |
|---|---|---|
| `%Y`, `%y`, `%C` | year, year within the century, century | `2024`, `24`, `20` |
| `%m`, `%B`, `%b` | month as number, full name, short name | `07`, `July`, `Jul` |
| `%d`, `%e`, `%j` | day of month, space-padded day, day of year | `14`, `14`, `196` |
| `%A`, `%a`, `%u`, `%w` | weekday name, short name, number (1–7 from Monday, 0–6 from Sunday) | `Sunday`, `Sun`, `7`, `0` |
| `%H`, `%I`, `%M`, `%S` | hour (24 and 12), minute, second | `12`, `12`, `30`, `00` |
| `%q`, `%Q` | picoseconds (12 digits), decimal fraction of the second | `000000000000`, `.5` |
| `%p` | AM or PM from the locale | `PM` |
| `%z`, `%Ez`, `%Z` | offset, offset with a colon, zone name | `+0200`, `+02:00`, `CEST` |
| `%s` | seconds since 1970-01-01 00:00 UTC | `1720960200` |
| `%F`, `%T`, `%R`, `%D` | `%Y-%m-%d`, `%H:%M:%S`, `%H:%M`, `%m/%d/%y` | |
| `%c`, `%x`, `%X`, `%r` | the locale's date-time, date, time and 12-hour time formats | |
| `%V`, `%G`, `%U`, `%W` | ISO week number, ISO week year, week of year from Sunday or Monday | |
| `%%`, `%n`, `%t` | literal `%`, newline, tab | |

After the `%`, the modifier `-` removes padding, `_` pads with spaces, `0`
pads with zeros, `^` converts to upper case and `#` to lower case, and a
number sets the width. For durations, the lower-case specifiers such as `%h`
and `%m` give the total in that unit and the upper-case ones such as `%H`
give the remainder within the next unit.

```haskell
>>> let t = UTCTime (fromGregorian 2024 7 14) 45000.5
>>> formatTime defaultTimeLocale "%Y-%m-%dT%H:%M:%S%QZ" t
"2024-07-14T12:30:00.5Z"
>>> formatTime defaultTimeLocale "%A %B %-d, %I:%M %p" t
"Sunday July 14, 12:30 PM"
>>> formatTime defaultTimeLocale "%_d|%0e|%-m|%^a" (fromGregorian 2024 7 4)
" 4|04|7|THU"
>>> formatTime defaultTimeLocale "%H:%M" (fromGregorian 2024 1 1)
":"
>>> formatTime defaultTimeLocale "%hh, or %Hh %Mm %Ss" (100000 :: NominalDiffTime)
"27h, or 3h 46m 40s"
```

see: parseTimeM, defaultTimeLocale

@type TimeLocale
data TimeLocale = TimeLocale {wDays :: [(String, String)], months :: [(String, String)], amPm :: (String, String), dateTimeFmt :: String, dateFmt :: String, timeFmt :: String, time12Fmt :: String, knownTimeZones :: [TimeZone]}
alias: wDays, months, amPm, dateTimeFmt, dateFmt, timeFmt, time12Fmt, knownTimeZones

Holds the names and default formats that formatting and parsing use for a language.

The fields are:

- `wDays`: full and short weekday names, starting with Sunday.
- `months`: full and short month names, starting with January.
- `amPm`: the strings for `%p`.
- `dateTimeFmt`, `dateFmt`, `timeFmt`, `time12Fmt`: the formats behind `%c`, `%x`, `%X` and `%r`.
- `knownTimeZones`: the zones that `%Z` recognises by name when parsing.

To format in another language, build a `TimeLocale` with record update
syntax from [[defaultTimeLocale]].

```haskell
>>> amPm defaultTimeLocale
("AM","PM")
>>> take 2 (months defaultTimeLocale)
[("January","Jan"),("February","Feb")]
>>> let fr = defaultTimeLocale { wDays = [("dimanche", "dim"), ("lundi", "lun"), ("mardi", "mar"), ("mercredi", "mer"), ("jeudi", "jeu"), ("vendredi", "ven"), ("samedi", "sam")] }
>>> formatTime fr "%A" (fromGregorian 2024 7 14)
"dimanche"
```

see: defaultTimeLocale

@value defaultTimeLocale
defaultTimeLocale :: TimeLocale

Holds the US English locale, with the formats of the POSIX `C` locale.

The package does not read the system locale, so this is the locale that
almost every program uses.

```haskell
>>> dateTimeFmt defaultTimeLocale
"%a %b %e %H:%M:%S %Z %Y"
>>> dateFmt defaultTimeLocale
"%m/%d/%y"
>>> knownTimeZones defaultTimeLocale
[UT,GMT,EST,EDT,CST,CDT,MST,MDT,PST,PDT]
```

see: TimeLocale

@fn iso8601DateFormat
iso8601DateFormat :: Maybe String -> String
deprecated: Use the functions in Data.Time.Format.ISO8601 instead.

Returns a format string for an ISO 8601 date, followed by `T` and the given time format if there is one.

```haskell
>>> :set -Wno-deprecations
>>> iso8601DateFormat Nothing
"%Y-%m-%d"
>>> iso8601DateFormat (Just "%H:%M:%S")
"%Y-%m-%dT%H:%M:%S"
```

@value rfc822DateFormat
rfc822DateFormat :: String

Holds the format string for dates in RFC 822 email headers.

```haskell
>>> rfc822DateFormat
"%a, %_d %b %Y %H:%M:%S %Z"
>>> formatTime defaultTimeLocale rfc822DateFormat (utcToZonedTime utc (UTCTime (fromGregorian 2024 7 14) 45000))
"Sun, 14 Jul 2024 12:30:00 UTC"
```

## Parsing

@class ParseTime
class ParseTime t

Types that [[parseTimeM]] and the other parsing functions can produce.

The instances are `Day`, `TimeOfDay`, `LocalTime`, `TimeZone`, `ZonedTime`,
`UTCTime`, `UniversalTime`, `NominalDiffTime`, `DiffTime`, `CalendarDiffDays`
and `CalendarDiffTime`. `DayOfWeek` can be formatted but not parsed. The class
methods are not exported from `Data.Time`.

```haskell
>>> parseTimeM True defaultTimeLocale "%H:%M" "09:30" :: Maybe TimeOfDay
Just 09:30:00
```

@fn parseTimeM
parseTimeM :: (MonadFail m, ParseTime t) => Bool -> TimeLocale -> String -> String -> m t

Parses a string against a format and fails in the monad if it does not match or is not a valid time.

The arguments are a whitespace flag, the locale, the format and the input.
Leading whitespace is always skipped, and when the flag is `True` trailing
whitespace is accepted as well. The format uses the
specifiers of [[formatTime]]. Numbers may be given without their padding,
and month and weekday names match without regard to case. Fields missing
from the format take default values, such as January 1 1970 for the date
and midnight for the time. A date that does not exist, such as February 30,
is a parse failure.

The result type picks the monad. `Maybe` gives `Nothing` on failure and `IO`
throws a user error. `Either String` has no `MonadFail` instance, so it
cannot be used here.

```haskell
>>> parseTimeM True defaultTimeLocale "%Y-%m-%d" "2024-07-14" :: Maybe Day
Just 2024-07-14
>>> parseTimeM True defaultTimeLocale "%Y-%m-%d" "2024-02-30" :: Maybe Day
Nothing
>>> parseTimeM False defaultTimeLocale "%Y-%m-%d" "2024-07-14 " :: Maybe Day
Nothing
>>> parseTimeM True defaultTimeLocale "%Y-%m-%dT%H:%M:%S%Q%Ez" "2024-07-14T12:30:00.5+02:00" :: Maybe UTCTime
Just 2024-07-14 10:30:00.5 UTC
>>> parseTimeM True defaultTimeLocale "%d %b %Y" "14 jul 2024" :: Maybe Day
Just 2024-07-14
>>> parseTimeM True defaultTimeLocale "%d/%m/%Y" "14-07-2024" :: IO Day
*** Exception: user error (parseTimeM: no parse of "14-07-2024")
```

see: parseTimeOrError, formatTime

@fn parseTimeOrError
parseTimeOrError :: ParseTime t => Bool -> TimeLocale -> String -> String -> t

Parses a string like [[parseTimeM]] and calls `error` if it does not match.

This function is partial, so it suits only input that is known to be valid,
such as a constant in the program.

```haskell
>>> parseTimeOrError True defaultTimeLocale "%F" "2024-07-14" :: Day
2024-07-14
>>> parseTimeOrError True defaultTimeLocale "%F" "2024-07" :: Day
*** Exception: parseTimeOrError: no parse of "2024-07"
```

see: parseTimeM

@fn parseTimeMultipleM
parseTimeMultipleM :: (MonadFail m, ParseTime t) => Bool -> TimeLocale -> [(String, String)] -> m t

Parses several strings, each against its own format, and combines the fields into one value.

This is useful when the date and the time arrive in separate fields.

```haskell
>>> parseTimeMultipleM True defaultTimeLocale [("%F", "2024-07-14"), ("%H:%M", "09:30")] :: Maybe LocalTime
Just 2024-07-14 09:30:00
```

see: parseTimeM

@fn readSTime
readSTime :: ParseTime t => Bool -> TimeLocale -> String -> ReadS t

Returns a `ReadS` parser for a format, which parses a prefix of the input and returns the rest.

```haskell
>>> readSTime True defaultTimeLocale "%F" "2024-07-14 rest" :: [(Day, String)]
[(2024-07-14," rest")]
```

see: readPTime, parseTimeM

@fn readPTime
readPTime :: ParseTime t => Bool -> TimeLocale -> String -> ReadP t

Returns a `ReadP` parser for a format, for use inside a larger `ReadP` parser.

`ReadP` comes from `Text.ParserCombinators.ReadP` in `base`.

```haskell
import Text.ParserCombinators.ReadP (readP_to_S, eof)

>>> readP_to_S (readPTime True defaultTimeLocale "%F" <* eof) "2024-07-14" :: [(Day, String)]
[(2024-07-14,"")]
```

see: readSTime
