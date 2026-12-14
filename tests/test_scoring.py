from datetime import date

import pytest

from pilot_to_production_gates.loader import default_gates
from pilot_to_production_gates.schema import Gate, GateAnswers, PilotAnswers
from pilot_to_production_gates.scoring import (
    GateStatus,
    Readiness,
    assess,
    readiness,
    score_gate,
)


def make_gate(gate_id: str = "hand-off", partial_at_least: int = 2) -> Gate:
    return Gate.model_validate(
        {
            "id": gate_id,
            "name": gate_id.replace("-", " ").capitalize(),
            "summary": "A test gate.",
            "questions": [
                {"id": "trigger", "text": "What makes the system pass a case on?"},
                {"id": "receiver", "text": "Who receives it?"},
            ],
            "evidence": [
                {"id": "rules", "description": "Written rules."},
                {"id": "agreement", "description": "Receiving team's agreement."},
                {"id": "volume", "description": "Measured volume."},
                {"id": "feedback", "description": "Feedback record."},
            ],
            "pass_rule": {"required": ["rules", "agreement"], "partial_at_least": partial_at_least},
        }
    )


def answers(*evidence: str, questions: tuple[str, ...] = ()) -> GateAnswers:
    return GateAnswers(
        evidence={e: f"docs/{e}.md" for e in evidence},
        answers={q: "An answer." for q in questions},
    )


def make_pilot(gates: dict[str, GateAnswers]) -> PilotAnswers:
    return PilotAnswers(pilot="Parcel tracking helper", assessed_on=date(2026, 12, 14), gates=gates)


# One gate


def test_all_required_evidence_passes() -> None:
    result = score_gate(make_gate(), answers("rules", "agreement"))
    assert result.status is GateStatus.PASS
    assert result.missing_required == ()
    assert not result.blocking


def test_optional_evidence_is_not_needed_to_pass() -> None:
    result = score_gate(make_gate(), answers("agreement", "rules"))
    assert result.status is GateStatus.PASS
    assert result.supplied_evidence == ("rules", "agreement")


def test_enough_evidence_without_all_required_is_partial() -> None:
    result = score_gate(make_gate(partial_at_least=2), answers("rules", "volume"))
    assert result.status is GateStatus.PARTIAL
    assert result.missing_required == ("agreement",)
    assert result.blocking


def test_optional_evidence_counts_towards_partial() -> None:
    result = score_gate(make_gate(partial_at_least=2), answers("volume", "feedback"))
    assert result.status is GateStatus.PARTIAL
    assert result.missing_required == ("rules", "agreement")


def test_too_little_evidence_is_missing() -> None:
    result = score_gate(make_gate(partial_at_least=2), answers("volume"))
    assert result.status is GateStatus.MISSING
    assert result.supplied_evidence == ("volume",)


def test_partial_threshold_of_one() -> None:
    result = score_gate(make_gate(partial_at_least=1), answers("volume"))
    assert result.status is GateStatus.PARTIAL


def test_gate_not_filled_in_is_missing() -> None:
    result = score_gate(make_gate(), None)
    assert result.status is GateStatus.MISSING
    assert result.supplied_evidence == ()
    assert result.missing_required == ("rules", "agreement")
    assert result.unanswered_questions == ("trigger", "receiver")


def test_answers_alone_do_not_earn_credit() -> None:
    result = score_gate(make_gate(), answers(questions=("trigger", "receiver")))
    assert result.status is GateStatus.MISSING
    assert result.unanswered_questions == ()


def test_unanswered_questions_are_listed_but_do_not_block_a_pass() -> None:
    result = score_gate(make_gate(), answers("rules", "agreement", questions=("receiver",)))
    assert result.status is GateStatus.PASS
    assert result.unanswered_questions == ("trigger",)


# Verdict


@pytest.mark.parametrize(
    ("statuses", "expected"),
    [
        ([GateStatus.PASS, GateStatus.PASS], Readiness.READY),
        ([GateStatus.PASS, GateStatus.PARTIAL], Readiness.NEARLY_READY),
        ([GateStatus.PARTIAL, GateStatus.PARTIAL], Readiness.NEARLY_READY),
        ([GateStatus.PASS, GateStatus.MISSING], Readiness.NOT_READY),
        ([GateStatus.PARTIAL, GateStatus.MISSING, GateStatus.PASS], Readiness.NOT_READY),
        ([], Readiness.NOT_READY),
    ],
)
def test_readiness(statuses: list[GateStatus], expected: Readiness) -> None:
    assert readiness(statuses) is expected


# Whole assessment


def test_blocking_gates_come_first_most_serious_first() -> None:
    gates = [make_gate(g) for g in ("first", "second", "third", "fourth", "fifth")]
    pilot = make_pilot(
        {
            "first": answers("rules", "agreement"),  # pass
            "second": answers("rules", "volume"),  # partial
            "third": answers("volume"),  # missing
            "fourth": answers("rules", "agreement", "volume"),  # pass
            # fifth not filled in: missing
        }
    )
    assessment = assess(pilot, gates)

    assert [r.gate.id for r in assessment.results] == [
        "third",
        "fifth",
        "second",
        "first",
        "fourth",
    ]
    assert [r.gate.id for r in assessment.blocking] == ["third", "fifth", "second"]
    assert [r.gate.id for r in assessment.passed] == ["first", "fourth"]
    assert assessment.readiness is Readiness.NOT_READY


def test_all_gates_passing_is_ready() -> None:
    gates = [make_gate("one"), make_gate("two")]
    pilot = make_pilot({g.id: answers("rules", "agreement") for g in gates})
    assessment = assess(pilot, gates)
    assert assessment.readiness is Readiness.READY
    assert assessment.blocking == ()


def test_assess_rejects_unknown_evidence() -> None:
    pilot = make_pilot({"hand-off": answers("rules", "agreemnt")})
    with pytest.raises(ValueError, match="unknown evidence 'agreemnt'"):
        assess(pilot, [make_gate()])


def test_assess_rejects_unknown_gate() -> None:
    pilot = make_pilot({"handoff": answers("rules")})
    with pytest.raises(ValueError, match="unknown gate 'handoff'"):
        assess(pilot, [make_gate()])


def test_standard_gates_with_only_required_evidence_are_ready() -> None:
    gates = default_gates()
    pilot = make_pilot({g.id: answers(*g.pass_rule.required) for g in gates})
    assessment = assess(pilot, gates)
    assert assessment.readiness is Readiness.READY
    assert len(assessment.passed) == len(gates)


def test_empty_answers_against_standard_gates_are_not_ready() -> None:
    gates = default_gates()
    assessment = assess(make_pilot({}), gates)
    assert assessment.readiness is Readiness.NOT_READY
    assert [r.gate.id for r in assessment.blocking] == [g.id for g in gates]


def test_status_values_read_well_in_a_report() -> None:
    values = {s.name: str(s) for s in GateStatus}
    assert values == {"PASS": "pass", "PARTIAL": "partial", "MISSING": "missing"}
    assert str(Readiness.NEARLY_READY) == "nearly ready"
