"""LestGauge test suite - every subcommand, happy path plus failure path.

Runs the real CLI as a subprocess (that is the product surface) and imports
the module for the pure helpers. No network, no fixtures beyond tmp_path.
"""

from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "lestgauge.py"
ISO_UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

sys.path.insert(0, str(ROOT))
import lestgauge  # noqa: E402  (import after the path fix so `pytest` works uninstalled)


def run(args, stdin=None, log_path=None):
    """Invoke the CLI exactly the way a watchmaker would."""
    env = {"PATH": "/usr/bin:/bin:/usr/local/bin"}
    if log_path is not None:
        env["LESTGAUGE_LOG"] = str(log_path)
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        input=stdin,
        capture_output=True,
        text=True,
        env=env,
        timeout=30,
    )


@pytest.fixture()
def log_file(tmp_path: Path) -> Path:
    return tmp_path / "curve_log.json"


# --------------------------------------------------------------------------
# T1 - dispatch, help, failure contract
# --------------------------------------------------------------------------
def test_help_lists_every_subcommand():
    result = run(["--help"])
    assert result.returncode == 0
    for command in ("hairspring", "beatrate", "curve"):
        assert command in result.stdout
    assert "usage:" in result.stdout


def test_version_is_available():
    result = run(["--version"])
    assert result.returncode == 0
    assert lestgauge.__version__ in result.stdout


def test_unknown_subcommand_prints_one_line_and_fails():
    result = run(["bogus"])
    assert result.returncode != 0
    assert len(result.stderr.strip().splitlines()) == 1
    assert "error" in result.stderr
    assert result.stdout == ""


def test_bare_invocation_prints_help_and_succeeds():
    result = run([])
    assert result.returncode == 0
    assert "usage:" in result.stdout
    for command in ("hairspring", "beatrate", "curve"):
        assert command in result.stdout


def test_curve_without_a_subcommand_prints_its_help():
    result = run(["curve"])
    assert result.returncode == 0
    assert "usage:" in result.stdout
    assert "add" in result.stdout and "list" in result.stdout


def test_subcommand_help_shows_usage():
    for args in (["hairspring", "--help"], ["beatrate", "--help"], ["curve", "--help"]):
        result = run(args)
        assert result.returncode == 0, args
        assert "usage:" in result.stdout, args


def test_output_has_no_ansi_escapes_when_not_a_tty():
    result = run(["beatrate"])
    assert "\x1b[" not in result.stdout


def test_output_is_plain_ascii_even_on_a_real_tty(tmp_path):
    """The plan requires ASCII-safe output; a TTY must not change that."""
    pty = pytest.importorskip("pty")
    master, slave = pty.openpty()
    try:
        process = subprocess.Popen(
            [sys.executable, str(SCRIPT), "hairspring", "--diameter", "28", "--coils", "12"],
            stdin=subprocess.DEVNULL,
            stdout=slave,
            stderr=slave,
            env={"PATH": "/usr/bin:/bin:/usr/local/bin"},
        )
        os.close(slave)
        chunks = []
        while True:
            try:
                chunk = os.read(master, 4096)
            except OSError:
                break
            if not chunk:
                break
            chunks.append(chunk)
        assert process.wait(timeout=30) == 0
    finally:
        os.close(master)

    data = b"".join(chunks)
    assert b"527.79" in data
    assert b"\x1b" not in data
    assert all(byte < 128 for byte in data)


# --------------------------------------------------------------------------
# F1 - hairspring length
# --------------------------------------------------------------------------
def test_hairspring_flags_echo_formula_and_length():
    result = run(["hairspring", "--diameter", "28", "--coils", "12"])
    assert result.returncode == 0
    assert "527.79" in result.stdout
    assert "L = pi * 12 * (28 / 2)" in result.stdout


def test_hairspring_prompts_when_flags_are_omitted():
    result = run(["hairspring"], stdin="28\n12\n")
    assert result.returncode == 0
    assert "Diameter (mm):" in result.stdout
    assert "Coils:" in result.stdout
    assert "527.79" in result.stdout
    assert "L = pi * 12 * (28 / 2)" in result.stdout


def test_hairspring_prompts_only_for_the_missing_value():
    result = run(["hairspring", "--coils", "12"], stdin="28\n")
    assert result.returncode == 0
    assert "Diameter (mm):" in result.stdout
    assert "Coils:" not in result.stdout
    assert "527.79" in result.stdout


@pytest.mark.parametrize(
    "args",
    [
        ["--diameter", "abc", "--coils", "12"],
        ["--diameter", "0", "--coils", "12"],
        ["--diameter", "-4", "--coils", "12"],
        ["--diameter", "28", "--coils", "abc"],
        ["--diameter", "28", "--coils", "0"],
        ["--diameter", "28", "--coils", "nan"],
        ["--diameter", "", "--coils", "12"],
    ],
)
def test_hairspring_rejects_bad_flags(args):
    result = run(["hairspring", *args])
    assert result.returncode != 0
    assert len(result.stderr.strip().splitlines()) == 1
    assert "mm" not in result.stdout
    assert "length" not in result.stdout


@pytest.mark.parametrize("typed", ["abc\n12\n", "0\n12\n", "28\nabc\n", "28\n0\n"])
def test_hairspring_rejects_bad_prompted_input(typed):
    result = run(["hairspring"], stdin=typed)
    assert result.returncode != 0
    assert len(result.stderr.strip().splitlines()) == 1
    assert "length" not in result.stdout


def test_hairspring_closed_stdin_fails_instead_of_hanging():
    result = run(["hairspring"], stdin="")
    assert result.returncode != 0
    assert len(result.stderr.strip().splitlines()) == 1
    assert "--diameter" in result.stderr


def test_hairspring_length_maths_is_exact():
    assert lestgauge.hairspring_length_mm(28, 12) == pytest.approx(527.7875658030853)
    assert round(lestgauge.hairspring_length_mm(28, 12), 2) == 527.79
    assert lestgauge.hairspring_length_mm(20, 10) == pytest.approx(math.pi * 10 * 10)


def test_number_formatting_drops_trailing_zero():
    assert lestgauge.format_number(28.0) == "28"
    assert lestgauge.format_number(28.5) == "28.5"


def test_hairspring_output_is_deterministic():
    first = run(["hairspring", "--diameter", "28", "--coils", "12"])
    second = run(["hairspring", "--diameter", "28", "--coils", "12"])
    assert first.stdout == second.stdout


# --------------------------------------------------------------------------
# F2 - beat rate table
# --------------------------------------------------------------------------
@pytest.mark.parametrize(
    "vph, beats",
    [("18000", "2.50"), ("19800", "2.75"), ("21600", "3.00"), ("28800", "4.00"), ("36000", "5.00")],
)
def test_beatrate_table_rows(vph, beats):
    result = run(["beatrate"])
    assert result.returncode == 0
    assert beats in result.stdout
    row = next(line for line in result.stdout.splitlines() if line.startswith(vph))
    assert beats in row
    assert len(row.strip()) > len(vph) + len(beats)


def test_beatrate_table_has_exactly_five_rate_rows():
    result = run(["beatrate"])
    rows = [line for line in result.stdout.splitlines() if line[:5].strip().isdigit()]
    assert [line.split()[0] for line in rows] == ["18000", "19800", "21600", "28800", "36000"]


def test_beatrate_single_rate_shows_only_that_row():
    result = run(["beatrate", "21600"])
    assert result.returncode == 0
    assert "21600" in result.stdout
    for other in ("18000", "19800", "28800", "36000"):
        assert other not in result.stdout


@pytest.mark.parametrize("argument", ["12345", "abc", "0", "-21600", "21600.5"])
def test_beatrate_rejects_unsupported_rates(argument):
    result = run(["beatrate", argument])
    assert result.returncode != 0
    assert len(result.stderr.strip().splitlines()) == 1
    for rate in ("18000", "19800", "21600", "28800", "36000"):
        assert rate in result.stderr
    assert result.stdout == ""


# --------------------------------------------------------------------------
# F3 - terminal curve log
# --------------------------------------------------------------------------
def test_curve_list_without_a_log_invites_the_first_entry(log_file):
    result = run(["curve", "list"], log_path=log_file)
    assert result.returncode == 0
    assert 'no entries yet - add one with: lestgauge curve add 1.5 "remark"' in result.stdout
    assert not log_file.exists()


def test_curve_add_writes_one_entry(log_file):
    result = run(["curve", "add", "1.5", "raised terminal curve"], log_path=log_file)
    assert result.returncode == 0
    assert "added" in result.stdout
    assert "1.5" in result.stdout
    assert "raised terminal curve" in result.stdout

    payload = json.loads(log_file.read_text(encoding="utf-8"))
    assert isinstance(payload, list) and len(payload) == 1
    entry = payload[0]
    assert ISO_UTC.match(entry["timestamp"]), entry["timestamp"]
    assert entry["degrees"] == 1.5
    assert entry["remark"] == "raised terminal curve"


def test_curve_add_accepts_a_blank_remark(log_file):
    result = run(["curve", "add", "1.5", ""], log_path=log_file)
    assert result.returncode == 0
    payload = json.loads(log_file.read_text(encoding="utf-8"))
    assert payload[0]["remark"] == ""


def test_curve_add_without_a_remark_stores_empty_string(log_file):
    result = run(["curve", "add", "2"], log_path=log_file)
    assert result.returncode == 0
    assert json.loads(log_file.read_text(encoding="utf-8"))[0]["remark"] == ""


def test_curve_add_joins_unquoted_remark_words(log_file):
    assert run(["curve", "add", "0.5", "lowered", "the", "curve"], log_path=log_file).returncode == 0
    assert json.loads(log_file.read_text(encoding="utf-8"))[0]["remark"] == "lowered the curve"


@pytest.mark.parametrize("degrees", ["abc", "", "  ", "nan"])
def test_curve_add_rejects_non_numeric_degrees_without_writing(degrees, log_file):
    result = run(["curve", "add", degrees, "raised terminal curve"], log_path=log_file)
    assert result.returncode != 0
    assert len(result.stderr.strip().splitlines()) == 1
    assert not log_file.exists()


def test_curve_add_rejects_bad_degrees_without_touching_an_existing_log(log_file):
    assert run(["curve", "add", "1.5", "first"], log_path=log_file).returncode == 0
    before = log_file.read_text(encoding="utf-8")
    result = run(["curve", "add", "abc", "second"], log_path=log_file)
    assert result.returncode != 0
    assert log_file.read_text(encoding="utf-8") == before


def test_curve_list_is_newest_first(log_file):
    assert run(["curve", "add", "1.5", "first"], log_path=log_file).returncode == 0
    assert run(["curve", "add", "2.5", "second"], log_path=log_file).returncode == 0

    result = run(["curve", "list"], log_path=log_file)
    assert result.returncode == 0
    assert result.stdout.index("second") < result.stdout.index("first")
    assert "2.50" in result.stdout and "1.50" in result.stdout
    payload = json.loads(log_file.read_text(encoding="utf-8"))
    for entry in payload:
        assert ISO_UTC.match(entry["timestamp"])
        assert entry["timestamp"] in result.stdout
    assert "2 entries (newest first)" in result.stdout


def test_curve_list_renders_the_stored_remark_and_degree(log_file):
    assert run(["curve", "add", "-0.75", "flattened the overcoil"], log_path=log_file).returncode == 0
    result = run(["curve", "list"], log_path=log_file)
    assert result.returncode == 0
    assert "-0.75" in result.stdout
    assert "flattened the overcoil" in result.stdout


def test_curve_add_creates_missing_parent_directories(tmp_path):
    nested = tmp_path / "bench" / "2024" / "curve_log.json"
    assert run(["curve", "add", "1", "note"], log_path=nested).returncode == 0
    assert nested.exists()


def test_curve_add_leaves_no_temporary_files_behind(log_file):
    assert run(["curve", "add", "1.5", "first"], log_path=log_file).returncode == 0
    leftovers = [path.name for path in log_file.parent.iterdir() if path.name.endswith(".tmp")]
    assert leftovers == []


def test_corrupt_log_fails_with_one_line(log_file):
    log_file.write_text("{not json", encoding="utf-8")
    result = run(["curve", "list"], log_path=log_file)
    assert result.returncode != 0
    assert len(result.stderr.strip().splitlines()) == 1
    assert not log_file.read_text(encoding="utf-8").startswith("[")


def test_wrongly_shaped_log_fails_with_one_line(log_file):
    log_file.write_text('["raised terminal curve"]', encoding="utf-8")
    result = run(["curve", "list"], log_path=log_file)
    assert result.returncode != 0
    assert len(result.stderr.strip().splitlines()) == 1
    assert "malformed" in result.stderr


def test_empty_log_file_reads_as_an_empty_log(log_file):
    log_file.write_text("\n", encoding="utf-8")
    result = run(["curve", "list"], log_path=log_file)
    assert result.returncode == 0
    assert "no entries yet" in result.stdout


def test_newest_first_sorts_explicit_timestamps():
    entries = [
        lestgauge.CurveEntry("2024-05-01T09:00:00Z", 1.0, "old"),
        lestgauge.CurveEntry("2024-05-03T09:00:00Z", 3.0, "new"),
        lestgauge.CurveEntry("2024-05-02T09:00:00Z", 2.0, "middle"),
    ]
    assert [entry.remark for entry in lestgauge.newest_first(entries)] == ["new", "middle", "old"]


def test_newest_first_keeps_the_last_appended_first_on_a_tie():
    entries = [
        lestgauge.CurveEntry("2024-05-01T09:00:00Z", 1.0, "first"),
        lestgauge.CurveEntry("2024-05-01T09:00:00Z", 2.0, "second"),
    ]
    assert [entry.remark for entry in lestgauge.newest_first(entries)] == ["second", "first"]


def test_default_log_path_sits_next_to_the_script(monkeypatch):
    monkeypatch.delenv("LESTGAUGE_LOG", raising=False)
    assert lestgauge.curve_log_path().name == "curve_log.json"
    assert lestgauge.curve_log_path().parent == SCRIPT.resolve().parent
    monkeypatch.setenv("LESTGAUGE_LOG", "/tmp/elsewhere/bench.json")
    assert lestgauge.curve_log_path() == Path("/tmp/elsewhere/bench.json")


# --------------------------------------------------------------------------
# Whole-tool sanity
# --------------------------------------------------------------------------
def test_every_screen_reports_its_own_heading(tmp_path):
    headings = {
        ("hairspring", "--diameter", "28", "--coils", "12"): "hairspring length",
        ("beatrate",): "balance wheel beat rates",
    }
    for args, needle in headings.items():
        assert needle in run(list(args)).stdout, args
    empty_log = tmp_path / "curve_log.json"
    assert "terminal curve adjustment log" in run(["curve", "list"], log_path=empty_log).stdout


def test_success_output_is_plain_text():
    for args in (["hairspring", "--diameter", "28", "--coils", "12"], ["beatrate"], ["--help"]):
        output = run(args).stdout
        assert "\x1b" not in output
        output.encode("ascii")  # raises if anything non-ASCII leaks into piped output
