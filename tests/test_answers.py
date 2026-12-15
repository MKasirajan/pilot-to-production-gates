from datetime import date
from pathlib import Path

import pytest
import yaml

from pilot_to_production_gates.answers import AnswersFileError, load_answers, render_template
from pilot_to_production_gates.loader import default_gates
from pilot_to_production_gates.schema import Gate

DAY = date(2026, 1, 5)


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "pilot.yaml"
    path.write_text(text, encoding="utf-8")
    return path


# The blank file


def test_template_lists_every_question_and_evidence_item_in_order() -> None:
    gates = default_gates()
    data = yaml.safe_load(render_template(gates, DAY))

    assert data["pilot"] is None
    assert data["owner"] is None
    assert data["assessed_on"] == DAY
    assert list(data["gates"]) == [gate.id for gate in gates]
    for gate in gates:
        section = data["gates"][gate.id]
        assert section["answers"] == {q.id: None for q in gate.questions}
        assert section["evidence"] == {e.id: None for e in gate.evidence}


def test_template_marks_only_required_evidence() -> None:
    gates = default_gates()
    text = render_template(gates, DAY)
    assert text.count("# [required] ") == sum(len(gate.pass_rule.required) for gate in gates)


def test_template_quotes_ids_that_yaml_would_read_as_something_else() -> None:
    gate = Gate.model_validate(
        {
            "id": "123",
            "name": "Odd ids",
            "summary": "Ids that are also YAML values.",
            "questions": [{"id": "on", "text": "Is it on?"}],
            "evidence": [{"id": "null", "description": "Nothing."}],
            "pass_rule": {"required": ["null"]},
        }
    )
    data = yaml.safe_load(render_template([gate], DAY))
    assert data["gates"] == {"123": {"answers": {"on": None}, "evidence": {"null": None}}}


# Reading it back


def test_lines_left_blank_count_as_not_supplied(tmp_path: Path) -> None:
    text = render_template(default_gates(), DAY)
    text = text.replace("\npilot:\n", "\npilot: Invoice helper\n")
    text = text.replace("      handoff-rules:\n", "      handoff-rules: docs/rules.md\n")
    text = text.replace("      handoff-screen:\n", '      handoff-screen: "  "\n')

    pilot = load_answers(write(tmp_path, text))

    assert pilot.pilot == "Invoice helper"
    assert pilot.owner is None
    assert pilot.assessed_on == DAY
    assert pilot.gates["hand-off"].evidence == {"handoff-rules": "docs/rules.md"}
    assert pilot.gates["hand-off"].answers == {}


def test_empty_sections_are_allowed(tmp_path: Path) -> None:
    text = "pilot: P\nassessed_on: 2026-01-05\ngates:\n  hand-off:\n    evidence:\n  controls:\n"
    pilot = load_answers(write(tmp_path, text))
    assert pilot.gates["hand-off"].evidence == {}
    assert "controls" not in pilot.gates


def test_every_bad_field_is_named(tmp_path: Path) -> None:
    path = write(
        tmp_path,
        "pilot:\nassessed_on: soon\ngates:\n  hand-off:\n    evidence:\n      handoff-rules: 7\n",
    )
    with pytest.raises(AnswersFileError) as caught:
        load_answers(path)
    message = str(caught.value)
    assert message.startswith("pilot.yaml: needs fixing:")
    assert "- pilot: Field required" in message
    assert "- assessed_on: " in message
    assert "- gates.hand-off.evidence.handoff-rules: " in message


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("pilot: [unclosed", "not valid YAML"),
        ("", "expected a mapping"),
        ("- a list", "expected a mapping"),
    ],
)
def test_unusable_files_are_rejected(tmp_path: Path, text: str, expected: str) -> None:
    with pytest.raises(AnswersFileError, match=expected):
        load_answers(write(tmp_path, text))


def test_non_text_file_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "pilot.yaml"
    path.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(AnswersFileError, match="not a UTF-8 text file"):
        load_answers(path)
