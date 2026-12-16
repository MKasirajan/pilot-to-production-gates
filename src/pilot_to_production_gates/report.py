"""Write an assessment as a one-page markdown report for a steering meeting.

The page follows the order the meeting needs: the verdict, every gate at a
glance, what each blocking gate still needs (with blank columns to agree who
brings it and by when), and where the evidence already supplied can be found.

Text from the answers file goes in as written, so links in it keep working.
Only line breaks are removed and, inside tables, column separators escaped.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence

from pilot_to_production_gates.schema import GateAnswers
from pilot_to_production_gates.scoring import Assessment, GateResult


def _one_line(text: str) -> str:
    return " ".join(text.split())


def _row(*cells: str) -> str:
    return "| " + " | ".join(_one_line(cell).replace("|", r"\|") for cell in cells) + " |"


def _join(names: Sequence[str]) -> str:
    """``a``, ``a and b``, or ``a, b and c``."""
    if len(names) < 2:
        return "".join(names)
    return f"{', '.join(names[:-1])} and {names[-1]}"


def _headline(assessment: Assessment) -> str:
    total = len(assessment.results)
    if not assessment.blocking:
        return f"All {total} gates pass." if total else "No gates were assessed."
    names = _join([_one_line(result.gate.name) for result in assessment.blocking])
    return f"{len(assessment.passed)} of {total} gates pass. Blocking production: {names}."


def _overview(results: Sequence[GateResult]) -> Iterator[str]:
    yield "| Gate | Status | Required evidence | Questions answered |"
    yield "|---|---|---:|---:|"
    for result in results:
        required = len(result.gate.pass_rule.required)
        questions = len(result.gate.questions)
        yield _row(
            result.gate.name,
            result.status.value.upper(),
            f"{required - len(result.missing_required)} of {required}",
            f"{questions - len(result.unanswered_questions)} of {questions}",
        )


def _blocking_gate(result: GateResult, supplied: GateAnswers) -> Iterator[str]:
    """What one gate still needs, and what the team said about it."""
    descriptions = {item.id: item.description for item in result.gate.evidence}
    yield ""
    yield f"### {_one_line(result.gate.name)}: {result.status.value.upper()}"
    yield ""
    yield "| Still needed | Who | By when |"
    yield "|---|---|---|"
    for evidence_id in result.missing_required:
        yield _row(descriptions[evidence_id], "", "")

    answered = [q for q in result.gate.questions if q.id in supplied.answers]
    if answered:
        yield ""
        yield "What the team says today:"
        yield ""
        for question in answered:
            yield f"- *{_one_line(question.text)}* {_one_line(supplied.answers[question.id])}"


def _evidence(assessment: Assessment) -> Iterator[str]:
    for result in assessment.results:
        if result.supplied_evidence:
            supplied = assessment.pilot.gates[result.gate.id].evidence
            places = "; ".join(_one_line(supplied[e]) for e in result.supplied_evidence)
            yield f"- **{_one_line(result.gate.name)}:** {places}"


def render_report(assessment: Assessment) -> str:
    """The assessment as markdown, ending with a newline."""
    pilot = assessment.pilot
    lines = [
        f"# Readiness report: {_one_line(pilot.pilot)}",
        "",
        f"**Verdict: {assessment.readiness.value.upper()}.** {_headline(assessment)}",
        "",
        f"Owner: {_one_line(pilot.owner or 'none named')}. "
        f"Assessed on {pilot.assessed_on.isoformat()}.",
    ]
    if assessment.results:
        lines += ["", "## Gates", "", *_overview(assessment.results)]
    if assessment.blocking:
        lines += ["", "## What blocks production"]
        for result in assessment.blocking:
            supplied = pilot.gates.get(result.gate.id, GateAnswers())
            lines.extend(_blocking_gate(result, supplied))
    if evidence := list(_evidence(assessment)):
        lines += ["", "## Evidence on file", "", *evidence]
    return "\n".join(lines) + "\n"
