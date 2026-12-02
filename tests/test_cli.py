"""
Smoke tests for the ``ocr-helper`` command line.

These tests exercise the CLI *parsing* layer and the wiring between
subcommands and the library, on fake engines (the engines themselves are
covered by the unit and integration suites). The goal is to prevent
regressions in the entry point — subcommand names, flag names, output
contract, error translation — without loading a model.

Usage Example
-------------
>>> #   pytest tests/test_cli.py

Author
------
Warith Harchaoui, Ph.D. — https://linkedin.com/in/warith-harchaoui/
"""

from __future__ import annotations

import json
import sys

import pytest
from click.testing import CliRunner

from ocr_helper.cli import cli, main
from ocr_helper.main import blank_pdf

SUBCOMMANDS = ["read", "plan"]


def test_group_exposes_every_subcommand():
    assert set(SUBCOMMANDS) == set(cli.commands)


@pytest.mark.parametrize("flag", ["-h", "--help"])
def test_help_exits_zero(flag):
    out = CliRunner().invoke(cli, [flag])
    assert out.exit_code == 0 and "Usage:" in out.output


@pytest.mark.parametrize("flag", ["-V", "--version"])
def test_version_exits_zero(flag):
    out = CliRunner().invoke(cli, [flag])
    assert out.exit_code == 0 and "ocr-helper" in out.output


@pytest.mark.parametrize("sub", SUBCOMMANDS)
def test_subcommand_help_exits_zero(sub):
    assert CliRunner().invoke(cli, [sub, "--help"]).exit_code == 0


def test_plan_names_the_chain():
    out = CliRunner().invoke(cli, ["plan", "--local", "off"])
    assert out.exit_code == 0 and "scan chain: kreuzberg-paddle" in out.output


def test_read_prints_pure_markdown_on_stdout(fake_chain, tmp_path):
    src = tmp_path / "scan.pdf"
    src.write_bytes(blank_pdf(1))
    out = CliRunner().invoke(cli, ["read", str(src), "--local", "off"])
    assert out.exit_code == 0, out.output
    assert out.stdout == "# scanned\n"
    assert "read by kreuzberg-paddle" in out.stderr


def test_read_json_carries_the_whole_result(fake_chain, tmp_path):
    src = tmp_path / "scan.pdf"
    src.write_bytes(blank_pdf(1))
    out = CliRunner().invoke(cli, ["read", str(src), "--local", "off", "--json"])
    res = json.loads(out.stdout)
    assert res["method"] == "kreuzberg-paddle" and res["markdown"] == "# scanned\n"


def test_read_writes_the_output_file(fake_chain, tmp_path):
    src, dst = tmp_path / "scan.pdf", tmp_path / "scan.md"
    src.write_bytes(blank_pdf(1))
    out = CliRunner().invoke(cli, ["read", str(src), "--local", "off", "--output", str(dst)])
    assert out.exit_code == 0 and dst.read_text() == "# scanned\n" and out.stdout == ""


def test_missing_input_path_is_a_usage_error(tmp_path):
    out = CliRunner().invoke(cli, ["read", str(tmp_path / "nope.pdf")])
    assert out.exit_code == 2


def test_main_prints_one_clean_error_line_on_a_non_document(tmp_path, monkeypatch, capsys):
    src = tmp_path / "notes.pdf"
    src.write_text("hello")
    monkeypatch.setattr(sys, "argv", ["ocr-helper", "read", str(src)])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 1
    err = capsys.readouterr().err
    assert err.startswith("Error: ") and "not a PDF, PNG or JPEG" in err
    assert "Traceback" not in err
