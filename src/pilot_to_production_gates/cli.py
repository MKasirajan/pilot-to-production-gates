"""Command line: ``gates template``, then ``gates assess`` or ``gates report``.

Exit codes: 0 when the command ran, whatever the verdict; 1 when a file could
not be read, written or understood; 2 when the command itself was mistyped.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import Annotated, NoReturn

import typer

from pilot_to_production_gates import __version__
from pilot_to_production_gates.answers import load_answers, render_template
from pilot_to_production_gates.loader import default_gates, load_gates
from pilot_to_production_gates.report import render_report
from pilot_to_production_gates.schema import Gate
from pilot_to_production_gates.scoring import Assessment, GateResult
from pilot_to_production_gates.scoring import assess as assess_pilot

app = typer.Typer(
    name="gates",
    help="Check whether an AI pilot is ready for production, and which gates block it.",
    no_args_is_help=True,
    add_completion=False,
    pretty_exceptions_enable=False,
)

AnswersArgument = Annotated[Path, typer.Argument(help="The pilot's filled-in answers file (YAML).")]

GatesOption = Annotated[
    Path | None,
    typer.Option(
        "--gates",
        metavar="DIR",
        help="Directory of gate YAML files to use instead of the six standard gates.",
    ),
]


def _print_version(requested: bool) -> None:
    if requested:
        typer.echo(f"gates {__version__}")
        raise typer.Exit


@app.callback()
def _options(
    version: Annotated[
        bool,
        typer.Option(
            "--version", callback=_print_version, is_eager=True, help="Show the version and exit."
        ),
    ] = False,
) -> None:
    """Check whether an AI pilot is ready for production, and which gates block it."""


def _fail(error: Exception | str) -> NoReturn:
    typer.echo(f"gates: error: {error}", err=True)
    raise typer.Exit(code=1)


def _pick_gates(directory: Path | None) -> tuple[Gate, ...]:
    return default_gates() if directory is None else load_gates(directory)


def _assess_file(answers: Path, gates: Path | None) -> Assessment:
    return assess_pilot(load_answers(answers), _pick_gates(gates))


def _result_lines(result: GateResult) -> Iterator[str]:
    yield f"  {result.status.value.upper():<8} {result.gate.name}"
    descriptions = {item.id: item.description for item in result.gate.evidence}
    for evidence_id in result.missing_required:
        yield f"           - needs {evidence_id}: {descriptions[evidence_id]}"


def summary(assessment: Assessment) -> str:
    """The verdict and each gate's status as plain text, blocking gates first."""
    pilot = assessment.pilot
    lines = [
        f"{pilot.pilot}: {assessment.readiness.value.upper()}",
        f"Owner: {pilot.owner or 'none named'}. Assessed on {pilot.assessed_on.isoformat()}.",
    ]
    for heading, results in (
        ("Blocking production", assessment.blocking),
        ("Passed", assessment.passed),
    ):
        if results:
            lines += ["", f"{heading} ({len(results)} of {len(assessment.results)} gates)"]
            for result in results:
                lines.extend(_result_lines(result))
    return "\n".join(lines)


@app.command()
def assess(
    answers: AnswersArgument,
    gates: GatesOption = None,
) -> None:
    """Score a pilot's answers and show which gates block production."""
    try:
        result = _assess_file(answers, gates)
    except (OSError, ValueError) as error:
        _fail(error)
    typer.echo(summary(result))


@app.command()
def report(
    answers: AnswersArgument,
    gates: GatesOption = None,
    output: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="Write the report to this file instead of printing."),
    ] = None,
) -> None:
    """Write a one-page markdown report for a steering meeting."""
    try:
        text = render_report(_assess_file(answers, gates))
        if output is not None:
            # An old report may be replaced, but never the answers it was made from.
            if output.exists() and output.samefile(answers):
                _fail(f"{output} is the answers file; choose another name for the report")
            output.write_text(text, encoding="utf-8")
    except (OSError, ValueError) as error:
        _fail(error)
    typer.echo(text if output is None else f"Wrote {output}.", nl=output is not None)


@app.command()
def template(
    output: Annotated[Path, typer.Argument(help="Where to write the file.")] = Path("pilot.yaml"),
    gates: GatesOption = None,
    force: Annotated[
        bool, typer.Option("--force", help="Overwrite the file if it already exists.")
    ] = False,
) -> None:
    """Write a blank answers file for a pilot team to fill in."""
    try:
        text = render_template(_pick_gates(gates), assessed_on=date.today())
        # "x" refuses to open an existing file, so filled-in answers are never lost.
        with output.open("w" if force else "x", encoding="utf-8") as file:
            file.write(text)
    except FileExistsError:
        _fail(f"{output} already exists; use --force to overwrite it")
    except (OSError, ValueError) as error:
        _fail(error)
    typer.echo(f"Wrote {output}. Fill it in, then run: gates assess {output}")


if __name__ == "__main__":
    app()
