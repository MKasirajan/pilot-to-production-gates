"""Score a pilot's answers against a set of gates.

Each gate gets one of three statuses, decided only by the evidence supplied
(answers to questions are recorded for the report but do not change a status,
because a claim is not evidence):

- **pass**: every evidence item the gate's pass rule requires is supplied.
- **partial**: not a pass, but at least ``partial_at_least`` of the gate's
  evidence items are supplied.
- **missing**: anything less, including a gate the pilot did not fill in.

The overall verdict follows from the gate statuses:

- **ready**: every gate passes.
- **nearly ready**: no gate is missing, but at least one is only partial.
- **not ready**: at least one gate is missing.

Any gate that does not pass blocks production. :attr:`Assessment.results`
lists those blocking gates first (missing, then partial) and the passing
gates after them, keeping the gates' own order within each group.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from pilot_to_production_gates.schema import Gate, GateAnswers, PilotAnswers, check_answers


class GateStatus(StrEnum):
    """How far a pilot is through one gate."""

    PASS = "pass"
    PARTIAL = "partial"
    MISSING = "missing"


class Readiness(StrEnum):
    """The overall verdict for a pilot."""

    READY = "ready"
    NEARLY_READY = "nearly ready"
    NOT_READY = "not ready"


_BLOCKING_ORDER = {GateStatus.MISSING: 0, GateStatus.PARTIAL: 1, GateStatus.PASS: 2}


@dataclass(frozen=True, slots=True)
class GateResult:
    """The outcome for one gate, with what is still needed to pass it."""

    gate: Gate
    status: GateStatus
    supplied_evidence: tuple[str, ...]
    missing_required: tuple[str, ...]
    unanswered_questions: tuple[str, ...]

    @property
    def blocking(self) -> bool:
        """True if this gate stops the pilot going to production."""
        return self.status is not GateStatus.PASS


@dataclass(frozen=True, slots=True)
class Assessment:
    """Every gate's result and the verdict for one pilot."""

    pilot: PilotAnswers
    readiness: Readiness
    results: tuple[GateResult, ...]

    @property
    def blocking(self) -> tuple[GateResult, ...]:
        """The gates that do not pass, most serious first."""
        return tuple(result for result in self.results if result.blocking)

    @property
    def passed(self) -> tuple[GateResult, ...]:
        """The gates that pass, in the gates' own order."""
        return tuple(result for result in self.results if not result.blocking)


def score_gate(gate: Gate, answers: GateAnswers | None) -> GateResult:
    """Score one gate from the answers supplied for it (``None`` if none were)."""
    supplied = answers.evidence if answers is not None else {}
    answered = answers.answers if answers is not None else {}

    supplied_evidence = tuple(e.id for e in gate.evidence if e.id in supplied)
    missing_required = tuple(e for e in gate.pass_rule.required if e not in supplied)
    unanswered = tuple(q.id for q in gate.questions if q.id not in answered)

    if not missing_required:
        status = GateStatus.PASS
    elif len(supplied_evidence) >= gate.pass_rule.partial_at_least:
        status = GateStatus.PARTIAL
    else:
        status = GateStatus.MISSING

    return GateResult(
        gate=gate,
        status=status,
        supplied_evidence=supplied_evidence,
        missing_required=missing_required,
        unanswered_questions=unanswered,
    )


def readiness(statuses: Sequence[GateStatus]) -> Readiness:
    """The overall verdict for a set of gate statuses.

    An empty set is not ready: with no gates there is nothing to show.
    """
    if not statuses or GateStatus.MISSING in statuses:
        return Readiness.NOT_READY
    if GateStatus.PARTIAL in statuses:
        return Readiness.NEARLY_READY
    return Readiness.READY


def assess(pilot: PilotAnswers, gates: Sequence[Gate]) -> Assessment:
    """Score ``pilot`` against ``gates`` and give the overall verdict.

    Raises ``ValueError`` if the answers refer to a gate, question or evidence
    item that ``gates`` does not define (see :func:`check_answers`), so a typo
    cannot quietly turn into missing evidence.
    """
    check_answers(pilot, gates)
    in_gate_order = [score_gate(gate, pilot.gates.get(gate.id)) for gate in gates]
    # sorted() is stable, so gates keep their own order within each status.
    results = tuple(sorted(in_gate_order, key=lambda result: _BLOCKING_ORDER[result.status]))
    return Assessment(
        pilot=pilot,
        readiness=readiness([result.status for result in results]),
        results=results,
    )
