from datetime import date

from pilot_to_production_gates.loader import default_gates
from pilot_to_production_gates.report import render_report
from pilot_to_production_gates.schema import (
    EvidenceItem,
    Gate,
    GateAnswers,
    PassRule,
    PilotAnswers,
    Question,
)
from pilot_to_production_gates.scoring import assess


def make_gate(gate_id: str, name: str) -> Gate:
    return Gate(
        id=gate_id,
        name=name,
        summary="A gate.",
        questions=(Question(id="who", text="Who?"), Question(id="when", text="When?")),
        evidence=(
            EvidenceItem(id="plan", description="The plan."),
            EvidenceItem(id="proof", description="The proof | signed."),
            EvidenceItem(id="extra", description="Something extra."),
        ),
        pass_rule=PassRule(required=("plan", "proof")),
    )


GATES = (make_gate("one", "One"), make_gate("two", "Two"), make_gate("three", "Three"))
COMPLETE = GateAnswers(evidence={"plan": "plan.md", "proof": "proof.md"})


def report(gates: dict[str, GateAnswers], *, owner: str | None = "Sam", pilot: str = "P") -> str:
    answers = PilotAnswers(pilot=pilot, owner=owner, assessed_on=date(2026, 1, 5), gates=gates)
    return render_report(assess(answers, GATES))


def test_ready_pilot_has_no_blocking_section() -> None:
    text = report({"one": COMPLETE, "two": COMPLETE, "three": COMPLETE})
    assert text.startswith(
        "# Readiness report: P\n\n**Verdict: READY.** All 3 gates pass.\n\n"
        "Owner: Sam. Assessed on 2026-01-05.\n"
    )
    assert "| One | PASS | 2 of 2 | 0 of 2 |" in text
    assert "What blocks production" not in text
    assert "Still needed" not in text
    assert "- **One:** plan.md; proof.md\n" in text
    assert text.endswith("\n") and not text.endswith("\n\n")


def test_blocking_gates_come_first_with_what_they_need() -> None:
    partial = GateAnswers(answers={"when": "In May."}, evidence={"plan": "plan.md"})
    text = report({"one": COMPLETE, "two": partial})

    assert (
        "**Verdict: NOT READY.** 1 of 3 gates pass. Blocking production: Three and Two.\n" in text
    )
    table = [line for line in text.splitlines() if line.startswith(("| One", "| Two", "| Three"))]
    assert table == [
        "| Three | MISSING | 0 of 2 | 0 of 2 |",
        "| Two | PARTIAL | 1 of 2 | 1 of 2 |",
        "| One | PASS | 2 of 2 | 0 of 2 |",
    ]
    three, two = text.split("### Three: MISSING")[1].split("### Two: PARTIAL")
    assert "| The plan. |  |  |" in three
    assert "What the team says today" not in three
    # Only what is still needed to pass: not the plan they have, nor the optional extra.
    needed = two.split("## Evidence on file")[0]
    assert "The plan." not in needed
    assert "Something extra." not in needed
    assert "- *When?* In May.\n" in needed


def test_untouched_pilot_has_no_evidence_section_or_owner() -> None:
    text = report({}, owner=None)
    assert "0 of 3 gates pass. Blocking production: One, Two and Three.\n" in text
    assert "Owner: none named." in text
    assert "Evidence on file" not in text


def test_text_from_the_answers_cannot_break_the_layout() -> None:
    gate = GateAnswers(
        answers={"who": "Sam,\n# and Ana"},
        evidence={"plan": "[the plan](https://example.com/plan)\n\n"},
    )
    text = report({"one": gate}, pilot="Two\nlines")
    assert text.startswith("# Readiness report: Two lines\n")
    assert "- *Who?* Sam, # and Ana\n" in text
    assert "| The proof \\| signed. |  |  |" in text
    assert "- **One:** [the plan](https://example.com/plan)\n" in text


def test_no_gates() -> None:
    answers = PilotAnswers(pilot="P", assessed_on=date(2026, 1, 5))
    text = render_report(assess(answers, ()))
    assert "**Verdict: NOT READY.** No gates were assessed." in text
    assert "## Gates" not in text


def test_standard_gates_all_appear() -> None:
    answers = PilotAnswers(pilot="P", assessed_on=date(2026, 1, 5))
    text = render_report(assess(answers, default_gates()))
    for gate in default_gates():
        assert f"### {gate.name}: MISSING" in text
