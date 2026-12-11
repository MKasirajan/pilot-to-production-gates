from datetime import date
from typing import Any

import pytest
from pydantic import ValidationError

from pilot_to_production_gates.schema import (
    Gate,
    GateAnswers,
    PassRule,
    PilotAnswers,
    check_answers,
)


def gate_data(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": "hand-off",
        "name": "Hand-off",
        "summary": "When and how a case passes to a person.",
        "questions": [
            {"id": "trigger", "text": "What makes the system pass a case to a person?"},
            {"id": "context", "text": "What does that person see when the case arrives?"},
        ],
        "evidence": [
            {"id": "handoff-rules", "description": "Written hand-off rules."},
            {"id": "queue-screen", "description": "Screenshot of the reviewer's queue."},
            {"id": "handoff-volume", "description": "Weekly count of hand-offs."},
        ],
        "pass_rule": {"required": ["handoff-rules", "queue-screen"], "partial_at_least": 1},
    }
    data.update(overrides)
    return data


def make_gate(**overrides: Any) -> Gate:
    return Gate.model_validate(gate_data(**overrides))


def make_pilot(gates: dict[str, Any]) -> PilotAnswers:
    return PilotAnswers.model_validate(
        {"pilot": "Invoice query assistant", "assessed_on": "2026-12-11", "gates": gates}
    )


# Gates


def test_valid_gate_parses() -> None:
    gate = make_gate()
    assert gate.id == "hand-off"
    assert gate.question_ids == {"trigger", "context"}
    assert gate.evidence_ids == {"handoff-rules", "queue-screen", "handoff-volume"}
    assert gate.pass_rule.required == ("handoff-rules", "queue-screen")


def test_gate_is_immutable() -> None:
    gate = make_gate()
    with pytest.raises(ValidationError):
        gate.name = "Something else"  # type: ignore[misc]


def test_text_is_stripped() -> None:
    gate = make_gate(name="  Hand-off  ")
    assert gate.name == "Hand-off"


@pytest.mark.parametrize("bad_id", ["Hand-off", "hand off", "hand_off", "-hand", "hand-", ""])
def test_gate_id_must_be_a_slug(bad_id: str) -> None:
    with pytest.raises(ValidationError):
        make_gate(id=bad_id)


@pytest.mark.parametrize("field", ["name", "summary"])
def test_blank_text_is_rejected(field: str) -> None:
    with pytest.raises(ValidationError):
        make_gate(**{field: "   "})


def test_unknown_fields_are_rejected() -> None:
    with pytest.raises(ValidationError, match="owner"):
        make_gate(owner="someone")


@pytest.mark.parametrize("field", ["questions", "evidence"])
def test_gate_needs_at_least_one(field: str) -> None:
    with pytest.raises(ValidationError):
        make_gate(**{field: []})


def test_repeated_question_ids_are_rejected() -> None:
    questions = [{"id": "trigger", "text": "One?"}, {"id": "trigger", "text": "Two?"}]
    with pytest.raises(ValidationError, match="repeats question ids: trigger"):
        make_gate(questions=questions)


def test_repeated_evidence_ids_are_rejected() -> None:
    evidence = [{"id": "rules", "description": "A"}, {"id": "rules", "description": "B"}]
    with pytest.raises(ValidationError, match="repeats evidence ids: rules"):
        make_gate(evidence=evidence, pass_rule={"required": ["rules"]})


def test_pass_rule_must_name_known_evidence() -> None:
    with pytest.raises(ValidationError, match="unknown evidence: sign-off"):
        make_gate(pass_rule={"required": ["handoff-rules", "sign-off"]})


def test_partial_threshold_cannot_exceed_evidence_listed() -> None:
    with pytest.raises(ValidationError, match="only lists 3"):
        make_gate(pass_rule={"required": ["handoff-rules"], "partial_at_least": 4})


# Pass rules


def test_pass_rule_defaults_partial_to_one_item() -> None:
    assert PassRule(required=("rules",)).partial_at_least == 1


def test_pass_rule_needs_required_evidence() -> None:
    with pytest.raises(ValidationError):
        PassRule(required=())


def test_pass_rule_rejects_repeats() -> None:
    with pytest.raises(ValidationError, match="more than once: rules"):
        PassRule(required=("rules", "rules"))


def test_pass_rule_partial_must_be_positive() -> None:
    with pytest.raises(ValidationError):
        PassRule(required=("rules",), partial_at_least=0)


# Pilot answers


def test_pilot_answers_parse() -> None:
    pilot = make_pilot(
        {
            "hand-off": {
                "answers": {"trigger": "Confidence below 0.7 or a refund over the limit."},
                "evidence": {"handoff-rules": "Ops wiki, page 'Hand-off rules v2'"},
            }
        }
    )
    assert pilot.assessed_on == date(2026, 12, 11)
    assert pilot.owner is None
    supplied = pilot.gates["hand-off"]
    assert set(supplied.evidence) == {"handoff-rules"}


def test_empty_gate_answers_are_allowed() -> None:
    assert GateAnswers() == GateAnswers(answers={}, evidence={})


def test_blank_evidence_reference_is_rejected() -> None:
    with pytest.raises(ValidationError):
        GateAnswers(evidence={"handoff-rules": " "})


def test_pilot_needs_a_name_and_date() -> None:
    with pytest.raises(ValidationError):
        PilotAnswers.model_validate({"pilot": "", "assessed_on": "2026-12-11"})
    with pytest.raises(ValidationError):
        PilotAnswers.model_validate({"pilot": "Invoice query assistant"})


# Checking answers against gates


def test_matching_answers_pass_the_check() -> None:
    pilot = make_pilot(
        {"hand-off": {"answers": {"context": "Full thread"}, "evidence": {"queue-screen": "x.png"}}}
    )
    check_answers(pilot, [make_gate()])


def test_check_reports_every_problem_at_once() -> None:
    pilot = make_pilot(
        {
            "hand-off": {
                "answers": {"trigger": "ok", "who": "?"},
                "evidence": {"queue-screen": "x.png", "sign-off": "y.pdf"},
            },
            "handoff": {},
        }
    )
    with pytest.raises(ValueError) as caught:
        check_answers(pilot, [make_gate()])
    message = str(caught.value)
    assert "gate 'hand-off': unknown question 'who'" in message
    assert "gate 'hand-off': unknown evidence 'sign-off'" in message
    assert "unknown gate 'handoff'" in message


def test_check_rejects_duplicate_gate_ids() -> None:
    with pytest.raises(ValueError, match="not unique: hand-off"):
        check_answers(make_pilot({}), [make_gate(), make_gate()])
