"""Schema for gate definitions and for a pilot's answers to them.

A :class:`Gate` is one checkpoint between a demo and a running service. It asks
a few questions, lists the evidence that counts, and carries a :class:`PassRule`
saying which evidence must exist for the gate to pass.

A :class:`PilotAnswers` is what a pilot team fills in: for each gate, short
answers to its questions and, for each piece of evidence they have, a pointer
to where it lives (a document, a dashboard, a meeting record).

The models only check that each object is well formed on its own.
:func:`check_answers` checks a pilot's answers against a set of gates.
Scoring (pass / partial / missing) is a separate step.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Slug = Annotated[
    str,
    StringConstraints(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$", min_length=1, max_length=64),
]
"""Lower-case words joined by hyphens, e.g. ``owner-and-outcome``."""

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
"""Non-blank text, with surrounding whitespace removed."""


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


def _duplicates(ids: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    repeated: list[str] = []
    for item in ids:
        if item in seen and item not in repeated:
            repeated.append(item)
        seen.add(item)
    return repeated


class Question(_Frozen):
    """A question the pilot team must be able to answer for a gate."""

    id: Slug
    text: Text


class EvidenceItem(_Frozen):
    """Something that shows a gate is met, rather than just claimed."""

    id: Slug
    description: Text


class PassRule(_Frozen):
    """What a gate needs to pass, and what earns partial credit.

    - Pass: every evidence item listed in ``required`` is supplied.
    - Partial: not a pass, but at least ``partial_at_least`` of the gate's
      evidence items (required or not) are supplied.
    - Missing: anything less.
    """

    required: tuple[Slug, ...] = Field(min_length=1)
    partial_at_least: int = Field(default=1, ge=1)

    @model_validator(mode="after")
    def _check_unique(self) -> PassRule:
        if repeated := _duplicates(self.required):
            raise ValueError(f"pass rule lists evidence more than once: {', '.join(repeated)}")
        return self


class Gate(_Frozen):
    """One gate between a pilot and production."""

    id: Slug
    name: Text
    summary: Text
    questions: tuple[Question, ...] = Field(min_length=1)
    evidence: tuple[EvidenceItem, ...] = Field(min_length=1)
    pass_rule: PassRule

    @model_validator(mode="after")
    def _check_references(self) -> Gate:
        if repeated := _duplicates(q.id for q in self.questions):
            raise ValueError(f"gate {self.id!r} repeats question ids: {', '.join(repeated)}")
        evidence_ids = [e.id for e in self.evidence]
        if repeated := _duplicates(evidence_ids):
            raise ValueError(f"gate {self.id!r} repeats evidence ids: {', '.join(repeated)}")
        unknown = [e for e in self.pass_rule.required if e not in evidence_ids]
        if unknown:
            raise ValueError(
                f"gate {self.id!r} pass rule requires unknown evidence: {', '.join(unknown)}"
            )
        if self.pass_rule.partial_at_least > len(self.evidence):
            raise ValueError(
                f"gate {self.id!r} asks for {self.pass_rule.partial_at_least} evidence items "
                f"for partial credit but only lists {len(self.evidence)}"
            )
        return self

    @property
    def question_ids(self) -> frozenset[str]:
        return frozenset(q.id for q in self.questions)

    @property
    def evidence_ids(self) -> frozenset[str]:
        return frozenset(e.id for e in self.evidence)


class GateAnswers(_Frozen):
    """A pilot team's answers for one gate.

    ``answers`` maps question id to a short answer. ``evidence`` maps evidence
    id to where that evidence can be found. Leaving something out is allowed:
    it is how a team says "we don't have this yet".
    """

    answers: dict[Slug, Text] = Field(default_factory=dict)
    evidence: dict[Slug, Text] = Field(default_factory=dict)


class PilotAnswers(_Frozen):
    """Everything a pilot team supplies for an assessment."""

    pilot: Text
    owner: Text | None = Field(default=None, description="Named business owner, if there is one.")
    assessed_on: date
    gates: dict[Slug, GateAnswers] = Field(default_factory=dict)


def check_answers(pilot: PilotAnswers, gates: Sequence[Gate]) -> None:
    """Raise ``ValueError`` if ``pilot`` refers to anything ``gates`` does not define.

    Catches typos before scoring: an answer filed under an unknown gate,
    question or evidence id would otherwise be silently ignored. All problems
    are reported together.
    """
    by_id = {gate.id: gate for gate in gates}
    if len(by_id) != len(gates):
        repeated = _duplicates(gate.id for gate in gates)
        raise ValueError(f"gate ids are not unique: {', '.join(repeated)}")

    problems: list[str] = []
    for gate_id, supplied in pilot.gates.items():
        gate = by_id.get(gate_id)
        if gate is None:
            problems.append(f"unknown gate {gate_id!r}")
            continue
        problems.extend(
            f"gate {gate_id!r}: unknown question {q!r}"
            for q in sorted(supplied.answers.keys() - gate.question_ids)
        )
        problems.extend(
            f"gate {gate_id!r}: unknown evidence {e!r}"
            for e in sorted(supplied.evidence.keys() - gate.evidence_ids)
        )
    if problems:
        raise ValueError("answers do not match the gates:\n- " + "\n- ".join(problems))
