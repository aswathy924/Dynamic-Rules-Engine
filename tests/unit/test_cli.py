"""
Unit Tests for Command-Line Interface (CLI)
===========================================

Tests for Click CLI commands: evaluate, validate, explain, and helper utilities.
"""

from __future__ import annotations

import json
from pathlib import Path
import tempfile

from click.testing import CliRunner
import pytest

from rules_engine import __version__
from rules_engine.cli import main


@pytest.fixture
def runner():
    """Return a Click CliRunner instance."""
    return CliRunner()


class TestCLIEvaluate:

    def test_evaluate_inline_json_matched(self, runner):
        result = runner.invoke(
            main,
            ["evaluate", 'age >= 18 AND country == "India"', "--data", '{"age": 25, "country": "India"}'],
        )
        assert result.exit_code == 0
        assert "MATCHED" in result.output

    def test_evaluate_json_file(self, runner):
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "data.json"
            file_path.write_text(json.dumps({"age": 25, "country": "India"}), encoding="utf-8")

            result = runner.invoke(
                main,
                ["evaluate", 'age >= 18 AND country == "India"', "--data", str(file_path)],
            )
            assert result.exit_code == 0
            assert "MATCHED" in result.output

    def test_evaluate_syntax_error_exits_nonzero(self, runner):
        result = runner.invoke(
            main,
            ["evaluate", "age >=", "--data", '{"age": 25}'],
        )
        assert result.exit_code != 0
        assert "Syntax error" in result.output or "Syntax error" in str(result.exception)


class TestCLIValidate:

    def test_validate_valid_expression(self, runner):
        result = runner.invoke(
            main,
            ["validate", 'age >= 18 AND country == "India"'],
        )
        assert result.exit_code == 0
        assert "Status: VALID" in result.output
        assert "age, country" in result.output

    def test_validate_invalid_expression(self, runner):
        result = runner.invoke(
            main,
            ["validate", "age >="],
        )
        assert result.exit_code != 0
        assert "Status: INVALID" in result.output


class TestCLIExplain:

    def test_explain_expression(self, runner):
        result = runner.invoke(
            main,
            ["explain", 'age >= 18 AND country == "India"', "--data", '{"age": 20, "country": "USA"}'],
        )
        assert result.exit_code == 0
        assert "AND" in result.output
        assert "Final result => False" in result.output


class TestCLIVersion:

    def test_version_flag(self, runner):
        result = runner.invoke(main, ["--version"])
        assert result.exit_code == 0
        assert __version__ in result.output
