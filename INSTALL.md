# Installing LestGauge

LestGauge is a single-file Python command-line tool. It has no runtime dependencies
and no services: everything below happens in the project directory.

## Prerequisites

| Requirement | Notes |
|---|---|
| Python 3.9 or newer | `python3 --version`. Python 3.11 is what this build is tested on. |
| `pip` for that interpreter | `python3 -m pip --version`. Ships with CPython. |
| A POSIX shell | `bash install.sh` on Linux/macOS; on Windows use the `python3 ...` commands directly. |

Nothing else is required - no compiler, no database, no network at runtime. Do **not**
run anything with `sudo`; every step below is user-level.

## 1. Install dependencies and the console script

```bash
bash install.sh
```

That script runs, in order:

1. `python3 -m pip install --upgrade pip setuptools wheel` - stale tooling silently
   breaks editable installs.
2. `python3 -m pip install -r requirements.txt` - the pinned test runner
   (`pytest==8.3.3`); the tool itself is standard library only.
3. `python3 -m pip install -e .` - puts the `lestgauge` console script on `PATH`.
4. An import self-check plus `lestgauge --version`.

It is idempotent and it exits - it never starts a long-running process.

No install at all is also fine: `python3 lestgauge.py --help` works straight from a
checkout because the tool is one standard-library file.

## 2. Verify the install

```bash
lestgauge --version                 # lestgauge 1.0.0
lestgauge --help                    # usage + every subcommand + examples
lestgauge hairspring --diameter 28 --coils 12   # length 527.79 mm
```

## 3. Run the demo (optional)

```bash
bash demo.sh
```

Exercises every screen end-to-end, including the rejected inputs, using a throwaway
log directory under `$TMPDIR`.

## 4. Run the tests

```bash
python3 -m pytest
```

Expected: `60 passed`. The suite shells out to the real CLI, so it needs no fixtures,
no network and no services.

## Configuration

None required. Two optional environment variables:

| Variable | Default | Meaning |
|---|---|---|
| `LESTGAUGE_LOG` | `curve_log.json` beside `lestgauge.py` | Location of the terminal-curve log |

## Troubleshooting

| Symptom | Fix |
|---|---|
| `lestgauge: command not found` | `python3 -m pip install -e .` in the project directory, or use `python3 lestgauge.py ...`. |
| `error: curve log at ... is not valid JSON` | The log was edited by hand. Move it aside (`mv curve_log.json curve_log.json.bak`) and the next `curve add` starts a fresh one. |
| Output has odd characters in a log file | It should not - every byte of stdout is plain ASCII, so check the terminal/editor encoding rather than the tool. |
| `lestgauge hairspring` waits for input | That is the prompt path - type a diameter, then a coil count. Give `--diameter/--coils` instead for scripting; a closed stdin fails immediately with a hint rather than hanging. |
