#!/usr/bin/env python3
"""LestGauge - bench calculator for watchmakers.

Three jobs, one file, no third-party dependencies:

  hairspring   developed length of a balance hairspring from diameter + coils
  beatrate     reference table for the five standard balance-wheel beat rates
  curve        append-and-read log of terminal-curve adjustments

Run ``lestgauge --help`` or ``python3 lestgauge.py --help``.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, NamedTuple, NoReturn, Sequence

__version__ = "1.0.0"

PROG = "lestgauge"
LOG_FILENAME = "curve_log.json"
LOG_ENV_VAR = "LESTGAUGE_LOG"

# --------------------------------------------------------------------------
# Presentation (single source of truth for the terminal surface).
#
# Surface: terminal, system monospace, compact, aligned columns, one rule
# system. Every byte written to stdout is plain ASCII-safe text - no ANSI
# colour, no box-drawing characters - so a terminal, a redirect and a pipe
# receive byte-identical output. The project accent (oklch(0.58 0.12 166),
# #02906a) is therefore carried as a single text mark rather than as colour:
# "*" in the leading gutter flags the one primary status line of a screen (the
# computed length, the add confirmation, the entry count). Nothing is signalled
# by colour alone, and the accent is never used for a secondary signal.
# --------------------------------------------------------------------------
ACCENT_MARK = "*"
GUTTER = "  "
LABEL_WIDTH = 10
RULE_WIDTH = 74


def rule(width: int = RULE_WIDTH) -> str:
    """A single ASCII separator line."""
    return "-" * width


def row(label: str, value: str, primary: bool = False) -> str:
    """Aligned ``mark label   value`` line; the accent mark flags the primary."""
    mark = ACCENT_MARK if primary else " "
    return f"{mark} {label:<{LABEL_WIDTH}}{value}"


def note(text: str) -> str:
    """A muted, unlabelled line in the same gutter as every other row."""
    return f"{GUTTER}{text}"


# --------------------------------------------------------------------------
# Shared output + failure helpers
# --------------------------------------------------------------------------
def fail(message: str, exit_code: int = 1) -> NoReturn:
    """Print exactly one line to stderr and exit non-zero."""
    print(f"{PROG}: error: {message}", file=sys.stderr, flush=True)
    raise SystemExit(exit_code)


def emit(lines: Iterable[str]) -> None:
    """Write a complete block in one go so output is never half-printed."""
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()


def title(screen: str) -> list[str]:
    """Header block shared by every screen: product name + screen name."""
    return [f"{PROG} - {screen}", rule()]


# --------------------------------------------------------------------------
# Number parsing (one validator for flags, prompts and arguments)
# --------------------------------------------------------------------------
def parse_number(raw: str, field: str, hint: str) -> float:
    """Parse a finite float or fail with a one-line message."""
    text = (raw or "").strip()
    if not text:
        fail(f"{field} is blank - {hint}")
    try:
        value = float(text)
    except ValueError:
        fail(f"{field} must be a number, got {text!r} - {hint}")
    if not math.isfinite(value):
        fail(f"{field} must be a finite number, got {text!r} - {hint}")
    return value


def parse_positive(raw: str, field: str, hint: str) -> float:
    """Parse a finite float greater than zero."""
    value = parse_number(raw, field, hint)
    if value <= 0:
        fail(f"{field} must be greater than zero, got {format_number(value)} - {hint}")
    return value


def format_number(value: float) -> str:
    """Render a measurement the way a watchmaker writes it: 28, not 28.0."""
    if value == int(value) and abs(value) < 1e12:
        return str(int(value))
    return f"{value:g}"


# --------------------------------------------------------------------------
# F1 - hairspring length
# --------------------------------------------------------------------------
DIAMETER_HINT = "expected a positive diameter in millimetres, e.g. --diameter 28"
COILS_HINT = "expected a positive coil count, e.g. --coils 12"


def hairspring_length_mm(diameter_mm: float, coils: float) -> float:
    """Developed helix length L = pi * coils * (diameter / 2), in millimetres."""
    return math.pi * coils * (diameter_mm / 2.0)


def _read_prompt(label: str, field: str, hint: str) -> float:
    """Prompt once on stdout; a closed stdin fails instead of hanging."""
    sys.stdout.write(f"{label} ")
    sys.stdout.flush()
    raw = sys.stdin.readline()
    if raw == "":
        sys.stdout.write("\n")
        sys.stdout.flush()
        fail(f"no {field} entered and stdin is closed - pass it as a flag instead ({hint})")
    if not _stdin_is_interactive():
        # a terminal echoes what was typed; a pipe does not, so echo it ourselves
        sys.stdout.write(raw.strip() + "\n")
        sys.stdout.flush()
    return parse_positive(raw, field, hint)


def _stdin_is_interactive() -> bool:
    isatty = getattr(sys.stdin, "isatty", None)
    if not callable(isatty):
        return False
    try:
        return bool(isatty())
    except (ValueError, OSError):
        return False


def collect_hairspring_inputs(args: argparse.Namespace) -> tuple[float, float]:
    """Flags when given, otherwise an identical interactive prompt per value."""
    if args.diameter is None:
        diameter = _read_prompt("Diameter (mm):", "diameter", DIAMETER_HINT)
    else:
        diameter = parse_positive(args.diameter, "diameter", DIAMETER_HINT)

    if args.coils is None:
        coils = _read_prompt("Coils:", "coils", COILS_HINT)
    else:
        coils = parse_positive(args.coils, "coils", COILS_HINT)

    return diameter, coils


def render_hairspring(diameter: float, coils: float) -> list[str]:
    """Build the populated screen: echoed formula plus the length."""
    length = hairspring_length_mm(diameter, coils)
    formula = f"L = pi * {format_number(coils)} * ({format_number(diameter)} / 2)"
    inputs = f"diameter {format_number(diameter)} mm, coils {format_number(coils)}"
    return title("hairspring length") + [
        row("formula", formula),
        row("inputs", inputs),
        rule(),
        row("length", f"{length:.2f} mm", primary=True),
        rule(),
        note("developed helix length at mean radius diameter / 2"),
    ]


def command_hairspring(args: argparse.Namespace) -> int:
    diameter, coils = collect_hairspring_inputs(args)
    emit(render_hairspring(diameter, coils))
    return 0


# --------------------------------------------------------------------------
# F2 - balance wheel beat rates
# --------------------------------------------------------------------------
class BeatRate(NamedTuple):
    vph: int
    beats_per_second: float
    movement_example: str


BEAT_RATES: tuple[BeatRate, ...] = (
    BeatRate(18000, 18000 / 7200, "vintage pocket watch, e.g. Unitas 6497"),
    BeatRate(19800, 19800 / 7200, "slow-beat wristwatch, e.g. Vostok 2414A"),
    BeatRate(21600, 21600 / 7200, "modern standard, e.g. ETA 2824-2 / Sellita SW200"),
    BeatRate(28800, 28800 / 7200, "high beat, e.g. ETA 2892-A2 / Rolex 3135"),
    BeatRate(36000, 36000 / 7200, "very high beat, e.g. Zenith El Primero 400"),
)
SUPPORTED_RATES = ", ".join(str(row.vph) for row in BEAT_RATES)


def render_table(
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    right_aligned: Sequence[int] = (),
) -> list[str]:
    """Aligned columns with a dashed separator under the header."""
    widths = [len(header) for header in headers]
    for row in rows:
        widths = [max(width, len(cell)) for width, cell in zip(widths, row)]
    widths = [max(width, 5) for width in widths]

    def format_row(cells: Sequence[str]) -> str:
        padded = []
        for index, cell in enumerate(cells):
            if index in right_aligned:
                padded.append(cell.rjust(widths[index]))
            else:
                padded.append(cell.ljust(widths[index]))
        return "  ".join(padded).rstrip()

    lines = [format_row(headers)]
    lines.append("  ".join("-" * width for width in widths))
    lines.extend(format_row(row) for row in rows)
    return lines


def render_beatrate(rates: Sequence[BeatRate]) -> list[str]:
    """Render the five-row reference table, or the single requested row."""
    table_rows = [
        (str(rate.vph), f"{rate.beats_per_second:.2f}", rate.movement_example)
        for rate in rates
    ]
    lines = title("balance wheel beat rates")
    lines.extend(
        render_table(("VPH", "BEATS/S", "MOVEMENT EXAMPLE"), table_rows, right_aligned=(0, 1))
    )
    lines.append(rule())
    footer = "beats per second = vph / 7200"
    if len(rates) > 1:
        footer += "   (5 standard balance-wheel rates)"
    lines.append(note(footer))
    return lines


def select_beat_rate(raw: str) -> BeatRate:
    """Resolve a vph argument to a row, or fail listing the supported rates."""
    text = (raw or "").strip()
    try:
        vph = int(text)
    except ValueError:
        fail(f"beat rate must be a whole number of vibrations per hour, got {text!r} - supported rates: {SUPPORTED_RATES}")
    for row in BEAT_RATES:
        if row.vph == vph:
            return row
    fail(f"{vph} vph is not a standard rate - supported rates: {SUPPORTED_RATES}")


def command_beatrate(args: argparse.Namespace) -> int:
    if args.vph is None:
        emit(render_beatrate(BEAT_RATES))
    else:
        emit(render_beatrate((select_beat_rate(args.vph),)))
    return 0


# --------------------------------------------------------------------------
# F3 - terminal curve adjustment log
# --------------------------------------------------------------------------
class CurveEntry(NamedTuple):
    timestamp: str
    degrees: float
    remark: str


class LogError(Exception):
    """Raised when the curve log on disk cannot be read as a curve log."""


def curve_log_path() -> Path:
    """Fixed ./curve_log.json beside the script; LESTGAUGE_LOG overrides it."""
    override = (os.environ.get(LOG_ENV_VAR) or "").strip()
    if override:
        return Path(override).expanduser()
    return Path(__file__).resolve().parent / LOG_FILENAME


def _entry_from_record(record: object) -> CurveEntry:
    if not isinstance(record, dict):
        raise LogError("an entry is not a JSON object")
    try:
        timestamp = record["timestamp"]
        degrees = float(record["degrees"])
        remark = record["remark"]
    except (KeyError, TypeError, ValueError) as exc:
        raise LogError("an entry is missing timestamp, degrees or remark") from exc
    if not isinstance(timestamp, str) or not isinstance(remark, str):
        raise LogError("an entry has a non-text timestamp or remark")
    if not math.isfinite(degrees):
        raise LogError("an entry has a non-finite degree value")
    return CurveEntry(timestamp, degrees, remark)


def load_entries(path: Path) -> list[CurveEntry]:
    """Read the log; a missing file is an empty log, a corrupt one is an error."""
    if not path.exists():
        return []
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        fail(f"cannot read curve log at {path}: {exc.strerror or 'read failed'}")
    if not raw.strip():
        return []
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        fail(f"curve log at {path} is not valid JSON - move it aside to start a fresh log")
    if not isinstance(payload, list):
        fail(f"curve log at {path} must hold a JSON array of entries - move it aside to start a fresh log")
    try:
        return [_entry_from_record(record) for record in payload]
    except LogError as exc:
        fail(f"curve log at {path} is malformed ({exc}) - move it aside to start a fresh log")


def newest_first(entries: Sequence[CurveEntry]) -> list[CurveEntry]:
    """Newest first; equal timestamps keep the most recently appended first."""
    indexed = list(enumerate(entries))
    indexed.sort(key=lambda pair: (pair[1].timestamp, pair[0]), reverse=True)
    return [entry for _, entry in indexed]


def save_entries(path: Path, entries: Sequence[CurveEntry]) -> None:
    """Write through a temp file plus os.replace so a crash cannot corrupt it."""
    payload = [
        {"timestamp": entry.timestamp, "degrees": entry.degrees, "remark": entry.remark}
        for entry in entries
    ]
    directory = path.parent
    try:
        directory.mkdir(parents=True, exist_ok=True)
        handle, temp_name = tempfile.mkstemp(dir=str(directory), prefix=path.name + ".", suffix=".tmp")
    except OSError as exc:
        fail(f"cannot write curve log at {path}: {exc.strerror or 'write failed'}")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(payload, stream, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def utc_timestamp() -> str:
    """ISO-8601 UTC at second precision, e.g. 2024-05-01T12:00:00Z."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def render_curve_entry(entry: CurveEntry) -> str:
    remark = entry.remark if entry.remark else "(no remark)"
    return f"{entry.timestamp}  {entry.degrees:6.2f}  {remark}"


def render_curve_list(entries: Sequence[CurveEntry], path: Path) -> list[str]:
    """Newest-first listing, or the invitation that starts the first entry."""
    lines = title("terminal curve adjustment log")
    if not entries:
        lines.append('no entries yet - add one with: lestgauge curve add 1.5 "remark"')
        lines.append(rule())
        lines.append(row("log file", str(path)))
        return lines
    table_rows = [
        (entry.timestamp, f"{entry.degrees:.2f}", entry.remark or "(no remark)")
        for entry in entries
    ]
    lines.extend(
        render_table(("TIMESTAMP", "DEGREES", "REMARK"), table_rows, right_aligned=(1,))
    )
    lines.append(rule())
    count = f"{len(entries)} entr{'y' if len(entries) == 1 else 'ies'} (newest first)"
    lines.append(f"{ACCENT_MARK} {count}")
    lines.append(row("log file", str(path)))
    return lines


def command_curve_add(args: argparse.Namespace) -> int:
    degrees = parse_number(args.degrees, "degrees", "expected a numeric adjustment in degrees, e.g. 1.5")
    remark = " ".join(args.remark or []).strip()
    path = curve_log_path()
    entries = load_entries(path)
    entry = CurveEntry(utc_timestamp(), degrees, remark)
    save_entries(path, entries + [entry])
    lines = title("terminal curve adjustment") + [
        row("added", render_curve_entry(entry), primary=True),
        row("log file", str(path)),
    ]
    emit(lines)
    return 0


def command_curve_list(args: argparse.Namespace) -> int:
    path = curve_log_path()
    entries = newest_first(load_entries(path))
    emit(render_curve_list(entries, path))
    return 0


# --------------------------------------------------------------------------
# Argument parsing
# --------------------------------------------------------------------------
def help_handler(parser: argparse.ArgumentParser):
    """Handler that prints a parser's help and succeeds - the help-first floor."""

    def show_help(_args: argparse.Namespace) -> int:
        parser.print_help()
        return 0

    return show_help


class OneLineArgumentParser(argparse.ArgumentParser):
    """argparse that reports usage failures as a single stderr line."""

    def error(self, message: str) -> NoReturn:  # type: ignore[override]
        fail(f"{message} - run '{PROG} --help' for usage", exit_code=2)


def build_parser() -> argparse.ArgumentParser:
    parser = OneLineArgumentParser(
        prog=PROG,
        description="LestGauge - bench calculator for hairspring length, balance-wheel beat rates and terminal-curve adjustments.",
        epilog=(
            "examples:\n"
            "  lestgauge hairspring --diameter 28 --coils 12\n"
            "  lestgauge hairspring            (prompts for diameter then coils)\n"
            "  lestgauge beatrate\n"
            "  lestgauge beatrate 21600\n"
            "  lestgauge curve add 1.5 \"raised terminal curve\"\n"
            "  lestgauge curve list\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"{PROG} {__version__}")
    subparsers = parser.add_subparsers(dest="command", metavar="command")

    hairspring = subparsers.add_parser(
        "hairspring",
        help="compute hairspring length from diameter and coils",
        description="Compute the developed hairspring length L = pi * coils * (diameter / 2) in millimetres. Omitted flags are prompted for.",
    )
    hairspring.add_argument("--diameter", metavar="MM", help="hairspring diameter in millimetres, greater than zero")
    hairspring.add_argument("--coils", metavar="N", help="number of coils, greater than zero")
    hairspring.set_defaults(handler=command_hairspring)

    beatrate = subparsers.add_parser(
        "beatrate",
        help="print the standard balance-wheel beat-rate table",
        description="Print the reference table mapping vibrations per hour to beats per second for the five standard rates.",
    )
    beatrate.add_argument("vph", nargs="?", metavar="VPH", help=f"show one rate only ({SUPPORTED_RATES})")
    beatrate.set_defaults(handler=command_beatrate)

    curve = subparsers.add_parser(
        "curve",
        help="append to or read the terminal-curve adjustment log",
        description="Append-and-read log of terminal-curve adjustments kept in curve_log.json beside this script.",
    )
    curve_subparsers = curve.add_subparsers(dest="curve_command", metavar="command")
    # `lestgauge curve` on its own is help-first, not an error.
    curve.set_defaults(handler=help_handler(curve))

    curve_add = curve_subparsers.add_parser(
        "add",
        help="append a timestamped adjustment entry",
        description="Append one entry with an ISO-8601 UTC timestamp. The remark may be empty.",
    )
    curve_add.add_argument("degrees", metavar="DEGREES", help="adjustment in degrees, numeric (blank and non-numeric are rejected)")
    curve_add.add_argument("remark", nargs="*", metavar="REMARK", help="free-text note; quote it or rely on the join")
    curve_add.set_defaults(handler=command_curve_add)

    curve_list = curve_subparsers.add_parser(
        "list",
        help="print the log newest first",
        description="Print every entry newest first, or an invitation when the log is missing or empty.",
    )
    curve_list.set_defaults(handler=command_curve_list)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    handler = getattr(args, "handler", None)
    if handler is None:  # bare invocation: show every command and succeed
        parser.print_help()
        return 0
    try:
        return handler(args)
    except BrokenPipeError:  # reader went away (e.g. `| head`); exit quietly
        try:
            devnull = os.open(os.devnull, os.O_WRONLY)
            os.dup2(devnull, sys.stdout.fileno())
        except OSError:
            pass
        return 0
    except KeyboardInterrupt:
        print(f"{PROG}: interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
