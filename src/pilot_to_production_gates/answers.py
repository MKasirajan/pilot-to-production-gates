"""Read a pilot's answers file, and write a blank one to fill in.

The blank file lists every question and evidence item with its wording as a
comment and nothing after the colon. Anything still blank when the file is
read back counts as not supplied, so a team fills in what it has and leaves
the rest alone.
"""

from __future__ import annotations

import textwrap
from collections.abc import Iterator, Sequence
from datetime import date
from pathlib import Path

import yaml
from pydantic import ValidationError

from pilot_to_production_gates.schema import Gate, PilotAnswers

_COMMENT_WIDTH = 88

_HEADER = """\
# Answers for a pilot-to-production assessment.
#
# answers:  a short answer to each question.
# evidence: where each item can be found (a link, a document, a meeting record).
#
# Leave a line blank if you do not have it yet. Only evidence counts towards a
# pass; answers are recorded but earn no credit on their own. Put quotes around
# any text that contains a colon followed by a space, or a #.
"""


class AnswersFileError(ValueError):
    """An answers file could not be read."""


def _is_blank(value: object) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _drop_blanks(value: object) -> object:
    """Remove blank entries from a mapping, at every level."""
    if not isinstance(value, dict):
        return value
    return {key: _drop_blanks(item) for key, item in value.items() if not _is_blank(item)}


def _describe(error: ValidationError) -> str:
    return "\n".join(
        f"- {'.'.join(str(part) for part in problem['loc'])}: {problem['msg']}"
        for problem in error.errors()
    )


def load_answers(path: str | Path) -> PilotAnswers:
    """Load and validate a pilot's answers file, ignoring lines left blank.

    Raises :class:`AnswersFileError` if the file is not valid YAML or does not
    fit the schema, naming each field that needs fixing.
    """
    source = Path(path)
    try:
        data = yaml.safe_load(source.read_text(encoding="utf-8"))
    except UnicodeDecodeError as exc:
        raise AnswersFileError(f"{source.name}: not a UTF-8 text file") from exc
    except yaml.YAMLError as exc:
        raise AnswersFileError(f"{source.name}: not valid YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise AnswersFileError(f"{source.name}: expected a mapping with pilot, owner and gates")
    try:
        return PilotAnswers.model_validate(_drop_blanks(data))
    except ValidationError as exc:
        raise AnswersFileError(f"{source.name}: needs fixing:\n{_describe(exc)}") from exc


def _comment(text: str, indent: int) -> Iterator[str]:
    prefix = " " * indent + "# "
    yield from textwrap.wrap(
        text, width=_COMMENT_WIDTH, initial_indent=prefix, subsequent_indent=prefix
    )


def _blank_entry(key: str, indent: int) -> str:
    # Let YAML quote the key: an id such as "on" would otherwise read back as true.
    return " " * indent + yaml.safe_dump({key: None}).removesuffix(" null\n")


def _gate_lines(gate: Gate) -> Iterator[str]:
    yield ""
    yield from _comment(f"{gate.name}: {gate.summary}", indent=2)
    yield _blank_entry(gate.id, indent=2)
    yield "    answers:"
    for question in gate.questions:
        yield from _comment(question.text, indent=6)
        yield _blank_entry(question.id, indent=6)
    yield "    evidence:"
    for item in gate.evidence:
        required = "[required] " if item.id in gate.pass_rule.required else ""
        yield from _comment(required + item.description, indent=6)
        yield _blank_entry(item.id, indent=6)


def render_template(gates: Sequence[Gate], assessed_on: date) -> str:
    """A blank answers file for ``gates``, as commented YAML."""
    lines = [
        "# Name of the pilot (needed).",
        "pilot:",
        "# The named business owner, if there is one.",
        "owner:",
        f"assessed_on: {assessed_on.isoformat()}",
        "",
        "gates:",
    ]
    for gate in gates:
        lines.extend(_gate_lines(gate))
    return _HEADER + "\n" + "\n".join(lines) + "\n"
