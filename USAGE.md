# Using LestGauge

Three screens, one per bench job. Every screen carries its own heading, so a captured
transcript is readable on its own.

- [Scroll to hairspring](#1-hairspring-length)
- [Scroll to beat rates](#2-balance-wheel-beat-rates)
- [Scroll to curve log](#3-terminal-curve-adjustment-log)

---

## 1. Hairspring length

`lestgauge hairspring [--diameter MM] [--coils N]`

Computes the developed helix length

```
L = pi * coils * (diameter / 2)
```

rounded to two decimals and printed in millimetres next to the formula with the
values substituted in.

### Populated - flag invocation

```
$ lestgauge hairspring --diameter 28 --coils 12
lestgauge - hairspring length
--------------------------------------------------------------------------
  formula   L = pi * 12 * (28 / 2)
  inputs    diameter 28 mm, coils 12
--------------------------------------------------------------------------
* length    527.79 mm
--------------------------------------------------------------------------
  developed helix length at mean radius diameter / 2
```

### Populated - prompted invocation

With no flags, the two measurements are prompted for, one at a time, and validated
exactly like the flags:

```
$ lestgauge hairspring
Diameter (mm): 28
Coils: 12
lestgauge - hairspring length
...
* length    527.79 mm
```

A prompt appears only for the value you did not pass:

```
$ lestgauge hairspring --coils 12
Diameter (mm): 28
...
```

### Error state

One line on stderr, exit code 1, and no length is printed:

```
$ lestgauge hairspring --diameter 0 --coils 12
lestgauge: error: diameter must be greater than zero, got 0 - expected a positive diameter in millimetres, e.g. --diameter 28
$ echo $?
1
```

Rejected: non-numeric (`abc`), blank, non-finite (`nan`, `inf`), zero and negative
values - for both diameter and coils, whichever path they arrive by.

If stdin is closed instead of a terminal, the prompt fails immediately rather than
hanging a script:

```
$ lestgauge hairspring < /dev/null
Diameter (mm):
lestgauge: error: no diameter entered and stdin is closed - pass it as a flag instead (...)
```

---

## 2. Balance wheel beat rates

`lestgauge beatrate [VPH]`

### Populated - the full reference table

```
$ lestgauge beatrate
lestgauge - balance wheel beat rates
--------------------------------------------------------------------------
  VPH  BEATS/S  MOVEMENT EXAMPLE
-----  -------  ------------------------------------------------
18000     2.50  vintage pocket watch, e.g. Unitas 6497
19800     2.75  slow-beat wristwatch, e.g. Vostok 2414A
21600     3.00  modern standard, e.g. ETA 2824-2 / Sellita SW200
28800     4.00  high beat, e.g. ETA 2892-A2 / Rolex 3135
36000     5.00  very high beat, e.g. Zenith El Primero 400
--------------------------------------------------------------------------
  beats per second = vph / 7200   (5 standard balance-wheel rates)
```

The table is a fixed constant set - it always has five rows, so there is no empty
state.

### Single rate

```
$ lestgauge beatrate 21600
...
21600     3.00  modern standard, e.g. ETA 2824-2 / Sellita SW200
...
```

### Error state

Any other rate - numeric or not - is rejected with one line naming all five supported
rates, exit code 1, and no table rows:

```
$ lestgauge beatrate 12345
lestgauge: error: 12345 vph is not a standard rate - supported rates: 18000, 19800, 21600, 28800, 36000
$ lestgauge beatrate abc
lestgauge: error: beat rate must be a whole number of vibrations per hour, got 'abc' - supported rates: 18000, 19800, 21600, 28800, 36000
```

---

## 3. Terminal curve adjustment log

`lestgauge curve add DEGREES [REMARK...]` and `lestgauge curve list`

The log is a JSON array at `curve_log.json` beside the script (override with
`LESTGAUGE_LOG`). Degrees are stored exactly as entered, including negatives; the
remark is free text and may be empty.

### Empty state

A missing or empty log is not an error - it invites the first entry and exits 0:

```
$ lestgauge curve list
lestgauge - terminal curve adjustment log
--------------------------------------------------------------------------
no entries yet - add one with: lestgauge curve add 1.5 "remark"
--------------------------------------------------------------------------
  log file  /path/to/curve_log.json
```

### Adding an entry

```
$ lestgauge curve add 1.5 "raised terminal curve"
lestgauge - terminal curve adjustment
--------------------------------------------------------------------------
* added     2026-11-26T23:59:30Z    1.50  raised terminal curve
  log file  /path/to/curve_log.json
```

The remark can also be left unquoted - the words are joined with single spaces:

```
$ lestgauge curve add -0.25 flattened the overcoil      # stored as "flattened the overcoil"
$ lestgauge curve add 2.5 ""                            # stored as an empty remark
```

Every add is written through a temp file and `os.replace`, so an interrupted write
cannot corrupt the log.

### Populated list

```
$ lestgauge curve list
lestgauge - terminal curve adjustment log
--------------------------------------------------------------------------
TIMESTAMP             DEGREES  REMARK
--------------------  -------  --------------------------
2026-11-26T23:59:41Z     2.50  rechecked at 240 deg amplitude
2026-11-26T23:59:30Z     1.50  raised terminal curve
--------------------------------------------------------------------------
* 2 entries (newest first)
  log file  /path/to/curve_log.json
```

Newest first; entries written inside the same second keep the most recently appended
one on top.

### Error state

```
$ lestgauge curve add abc "raised terminal curve"
lestgauge: error: degrees must be a number, got 'abc' - expected a numeric adjustment in degrees, e.g. 1.5
$ lestgauge curve add "" "raised terminal curve"
lestgauge: error: degrees is blank - expected a numeric adjustment in degrees, e.g. 1.5
```

Both exit 1 and write nothing. A hand-edited, non-JSON log is reported in one line
and left untouched.

---

## Scripting

Results go to stdout and diagnostics to stderr, with `0` / `1` / `2` exit codes, so
the output pipes cleanly:

```bash
lestgauge beatrate > beat_table.txt
LESTGAUGE_LOG=/tmp/bench.json lestgauge curve add 1.5 "test piece"
LESTGAUGE_LOG=/tmp/bench.json lestgauge curve list
```

Output is plain ASCII in every case - terminal, redirect or pipe - so it is always
safe to capture.
