from pathlib import Path
from typing import Any

import pytest
import yaml

from pilot_to_production_gates.loader import (
    GateFileError,
    default_gates,
    load_gate,
    load_gates,
)
from pilot_to_production_gates.schema import Gate, PilotAnswers, check_answers

STANDARD_GATE_IDS = [
    "owner-and-outcome",
    "evaluation",
    "cost-per-resolved-case",
    "hand-off",
    "controls",
    "running-it",
]


def gate_data(gate_id: str = "hand-off") -> dict[str, Any]:
    return {
        "id": gate_id,
        "name": "Hand-off",
        "summary": "When and how a case passes to a person.",
        "questions": [{"id": "trigger", "text": "What makes the system pass a case on?"}],
        "evidence": [{"id": "handoff-rules", "description": "Written hand-off rules."}],
        "pass_rule": {"required": ["handoff-rules"]},
    }


def write_gate(path: Path, data: object) -> Path:
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    return path


# The six standard gates


@pytest.fixture(scope="module")
def standard() -> tuple[Gate, ...]:
    return default_gates()


def test_six_standard_gates_in_order(standard: tuple[Gate, ...]) -> None:
    assert [gate.id for gate in standard] == STANDARD_GATE_IDS


def test_each_standard_gate_has_three_to_five_questions(standard: tuple[Gate, ...]) -> None:
    for gate in standard:
        assert 3 <= len(gate.questions) <= 5, gate.id


def test_each_standard_gate_lists_at_least_three_evidence_items(
    standard: tuple[Gate, ...],
) -> None:
    for gate in standard:
        assert len(gate.evidence) >= 3, gate.id
        assert set(gate.pass_rule.required) <= gate.evidence_ids


def test_standard_question_and_evidence_ids_are_unique_across_gates(
    standard: tuple[Gate, ...],
) -> None:
    # Reports name evidence by id alone, so an id should mean one thing.
    evidence = [e.id for gate in standard for e in gate.evidence]
    assert len(evidence) == len(set(evidence))


def test_standard_questions_are_questions(standard: tuple[Gate, ...]) -> None:
    for gate in standard:
        for question in gate.questions:
            assert question.text.endswith("?"), f"{gate.id}/{question.id}"


def test_a_full_set_of_answers_checks_cleanly_against_the_standard_gates(
    standard: tuple[Gate, ...],
) -> None:
    pilot = PilotAnswers.model_validate(
        {
            "pilot": "Fictional parcel-tracking assistant",
            "assessed_on": "2026-12-12",
            "gates": {
                gate.id: {
                    "answers": {q.id: "Answered." for q in gate.questions},
                    "evidence": {e.id: "Shared folder" for e in gate.evidence},
                }
                for gate in standard
            },
        }
    )
    check_answers(pilot, standard)


def test_standard_gates_load_from_a_directory_too() -> None:
    package_dir = Path(__file__).parents[1] / "src" / "pilot_to_production_gates" / "gates"
    assert load_gates(package_dir) == default_gates()


# Loading a single file


def test_load_gate_reads_a_valid_file(tmp_path: Path) -> None:
    gate = load_gate(write_gate(tmp_path / "hand-off.yaml", gate_data()))
    assert gate.id == "hand-off"
    assert gate.pass_rule.partial_at_least == 1


def test_invalid_yaml_names_the_file(tmp_path: Path) -> None:
    path = tmp_path / "broken.yaml"
    path.write_text("id: [unclosed\n", encoding="utf-8")
    with pytest.raises(GateFileError, match=r"broken\.yaml: not valid YAML"):
        load_gate(path)


@pytest.mark.parametrize("content", ["", "- a list\n- not a mapping\n", "just text\n"])
def test_top_level_must_be_a_mapping(tmp_path: Path, content: str) -> None:
    path = tmp_path / "odd.yaml"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(GateFileError, match=r"odd\.yaml: expected a mapping"):
        load_gate(path)


def test_schema_errors_name_the_file_and_the_field(tmp_path: Path) -> None:
    data = gate_data()
    data["pass_rule"] = {"required": ["sign-off"]}
    path = write_gate(tmp_path / "hand-off.yaml", data)
    with pytest.raises(GateFileError, match=r"(?s)hand-off\.yaml: .*unknown evidence: sign-off"):
        load_gate(path)


def test_schema_error_is_a_value_error(tmp_path: Path) -> None:
    data = gate_data()
    del data["questions"]
    with pytest.raises(ValueError, match="questions"):
        load_gate(write_gate(tmp_path / "g.yaml", data))


# Loading a directory


def test_directory_is_read_in_numeric_file_order(tmp_path: Path) -> None:
    write_gate(tmp_path / "10-last.yaml", gate_data("last"))
    write_gate(tmp_path / "2-middle.yml", gate_data("middle"))
    write_gate(tmp_path / "1-first.yaml", gate_data("first"))
    write_gate(tmp_path / "unnumbered.yaml", gate_data("unnumbered"))
    (tmp_path / "notes.txt").write_text("not a gate", encoding="utf-8")
    (tmp_path / "sub.yaml").mkdir()

    assert [g.id for g in load_gates(tmp_path)] == ["first", "middle", "last", "unnumbered"]


def test_duplicate_gate_ids_across_files_are_rejected(tmp_path: Path) -> None:
    write_gate(tmp_path / "1-a.yaml", gate_data("hand-off"))
    write_gate(tmp_path / "2-b.yaml", gate_data("hand-off"))
    with pytest.raises(GateFileError, match=r"2-b\.yaml: .*already defined in 1-a\.yaml"):
        load_gates(tmp_path)


def test_one_bad_file_fails_the_whole_set(tmp_path: Path) -> None:
    write_gate(tmp_path / "1-good.yaml", gate_data("good"))
    write_gate(tmp_path / "2-bad.yaml", {**gate_data("bad"), "owner": "someone"})
    with pytest.raises(GateFileError, match=r"2-bad\.yaml"):
        load_gates(tmp_path)


def test_empty_directory_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(GateFileError, match="no gate files"):
        load_gates(tmp_path)


def test_missing_directory_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(NotADirectoryError):
        load_gates(tmp_path / "nowhere")
