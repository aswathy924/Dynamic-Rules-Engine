"""
Command-Line Interface (CLI)
============================

Developer CLI tool for evaluating, validating, and explaining rules-engine expressions directly from the terminal.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import click

from rules_engine import __version__, evaluate, explain, validate
from rules_engine.exceptions import RulesEngineError


def _load_json_data(data_arg: str | None) -> dict[str, Any]:
    """Parse inline JSON string or read JSON file path into a dictionary.

    Args:
        data_arg: Raw JSON string or file path string.

    Returns:
        Parsed dictionary.
    """
    if not data_arg:
        return {}

    # 1. Try parsing as inline JSON string
    try:
        data = json.loads(data_arg)
        if isinstance(data, dict):
            return data
    except Exception:
        pass

    # 2. Try reading as file path
    path = Path(data_arg)
    if path.is_file():
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception as err:
            raise click.BadParameter(f"Could not read JSON file '{data_arg}': {err}")

    raise click.BadParameter(
        f"Invalid --data input. Must be a valid JSON string or file path to a JSON object: '{data_arg}'"
    )


@click.group(invoke_without_command=False)
@click.version_option(version=__version__, prog_name="rules-engine")
def main() -> None:
    """Dynamic Rules Engine Developer CLI.

    Evaluate expressions, validate syntax, and generate step-by-step evaluation traces.
    """


@main.command("evaluate")
@click.argument("expression", type=str)
@click.option(
    "--data",
    "-d",
    default=None,
    help="JSON data string or file path to JSON context object (e.g. '{\"age\": 25}')",
)
def evaluate_cmd(expression: str, data: str | None) -> None:
    """Evaluate an EXPRESSION against JSON data context."""
    context = _load_json_data(data)
    try:
        result = evaluate(expression, context)
        status_str = click.style("MATCHED (True)", fg="green", bold=True) if result else click.style("FAILED (False)", fg="red", bold=True)
        click.echo(f"Expression: {expression}")
        click.echo(f"Context:    {context}")
        click.echo(f"Result:     {status_str}")
    except RulesEngineError as err:
        click.echo(click.style(f"Error: {err}", fg="red"), err=True)
        raise click.Abort()


@main.command("validate")
@click.argument("expression", type=str)
def validate_cmd(expression: str) -> None:
    """Statically validate syntax and extract variables from an EXPRESSION."""
    res = validate(expression)
    if res.is_valid:
        click.echo(click.style("Status: VALID", fg="green", bold=True))
        click.echo(f"Variables: {', '.join(sorted(res.variables)) if res.variables else 'None'}")
    else:
        click.echo(click.style("Status: INVALID", fg="red", bold=True))
        for err in res.errors:
            click.echo(click.style(f" - {err}", fg="red"))
        raise click.Abort()


@main.command("explain")
@click.argument("expression", type=str)
@click.option(
    "--data",
    "-d",
    default=None,
    help="JSON data string or file path to JSON context object",
)
def explain_cmd(expression: str, data: str | None) -> None:
    """Generate a step-by-step visual trace tree for an EXPRESSION."""
    context = _load_json_data(data)
    try:
        tree = explain(expression, context)
        click.echo(f"Expression: {expression}")
        click.echo(f"Context:    {context}\n")
        click.echo(tree.format_ascii(use_unicode=False))
    except RulesEngineError as err:
        click.echo(click.style(f"Error: {err}", fg="red"), err=True)
        raise click.Abort()


if __name__ == "__main__":
    main()
