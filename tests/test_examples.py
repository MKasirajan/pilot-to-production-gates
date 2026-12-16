"""The example pilots tell the story they are meant to, and their reports are current."""

from pathlib import Path

import pytest

from pilot_to_production_gates.answers import load_answers
from pilot_to_production_gates.loader import default_gates
from pilot_to_production_gates.report import render_report
from pilot_to_production_gates.scoring import Assessment, GateStatus, Readiness, assess

EXAMPLES = Path(__file__).parent.parent / "examples"


def assess_example(name: str) -> Assessment:
    return assess(load_answers(EXAMPLES / f"{name}.yaml"), default_gates())


def test_parcel_enquiries_is_ready() -> None:
    result = assess_example("parcel-enquiries")
    assert result.readiness is Readiness.READY
    assert not any(gate.unanswered_questions for gate in result.results)


def test_tenant_repairs_is_stalled_at_hand_off_and_controls() -> None:
    result = assess_example("tenant-repairs")
    assert result.readiness is Readiness.NOT_READY
    assert [(gate.gate.id, gate.status) for gate in result.blocking] == [
        ("hand-off", GateStatus.MISSING),
        ("controls", GateStatus.PARTIAL),
    ]


@pytest.mark.parametrize("name", ["parcel-enquiries", "tenant-repairs"])
def test_committed_report_is_current(name: str) -> None:
    committed = (EXAMPLES / f"{name}.report.md").read_text(encoding="utf-8")
    assert committed == render_report(assess_example(name)), (
        f"run: uv run gates report examples/{name}.yaml -o examples/{name}.report.md"
    )
