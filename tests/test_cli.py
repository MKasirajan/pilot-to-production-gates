from datetime import date
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from pilot_to_production_gates import __version__
from pilot_to_production_gates.cli import app
from pilot_to_production_gates.loader import default_gates

runner = CliRunner()


@pytest.fixture(autouse=True)
def in_tmp_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)


def write_answers(*, skip: tuple[str, ...] = (), owner: str | None = "Head of Support") -> Path:
    """Answers that supply all required evidence except the ids in ``skip``."""
    data = {
        "pilot": "Returns assistant",
        "owner": owner,
        "assessed_on": date(2026, 1, 5),
        "gates": {
            gate.id: {
                "evidence": {e: f"docs/{e}.md" for e in gate.pass_rule.required if e not in skip}
            }
            for gate in default_gates()
        },
    }
    path = Path("pilot.yaml")
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    return path


def write_custom_gate() -> Path:
    directory = Path("my-gates")
    directory.mkdir()
    (directory / "1-legal.yaml").write_text(
        """\
id: legal
name: Legal
summary: Someone has read the contract.
questions: [{id: reader, text: "Who read it?"}]
evidence: [{id: legal-note, description: The signed note.}]
pass_rule: {required: [legal-note]}
""",
        encoding="utf-8",
    )
    return directory


# gates assess


def test_assess_ready_pilot() -> None:
    result = runner.invoke(app, ["assess", str(write_answers())])
    assert result.exit_code == 0
    assert result.stdout.startswith(
        "Returns assistant: READY\nOwner: Head of Support. Assessed on 2026-01-05.\n"
    )
    assert "Passed (6 of 6 gates)" in result.stdout
    assert "Blocking" not in result.stdout


def test_assess_lists_blocking_gates_first_with_what_they_need() -> None:
    path = write_answers(
        skip=("baseline", "handoff-rules", "receiving-team-agreement", "handoff-screen"),
        owner=None,
    )
    result = runner.invoke(app, ["assess", str(path)])

    # The verdict is the answer, not a failure of the command.
    assert result.exit_code == 0
    lines = result.stdout.splitlines()
    assert lines[0] == "Returns assistant: NOT READY"
    assert lines[1].startswith("Owner: none named.")
    assert lines[3:5] == ["Blocking production (2 of 6 gates)", "  MISSING  Hand-off"]
    assert sum("- needs " in line for line in lines) == 4
    assert lines.index("  PARTIAL  Owner and outcome") > lines.index("  MISSING  Hand-off")
    assert lines.index("Passed (4 of 6 gates)") > lines.index("  PARTIAL  Owner and outcome")


def test_assess_rejects_a_mistyped_evidence_id() -> None:
    path = write_answers()
    path.write_text(
        path.read_text(encoding="utf-8").replace("handoff-rules:", "handof-rules:"),
        encoding="utf-8",
    )
    result = runner.invoke(app, ["assess", str(path)])
    assert result.exit_code == 1
    assert "unknown evidence 'handof-rules'" in result.stderr
    assert result.stdout == ""


def test_assess_reports_a_missing_file() -> None:
    result = runner.invoke(app, ["assess", "nowhere.yaml"])
    assert result.exit_code == 1
    assert result.stderr.startswith("gates: error: ")
    assert "nowhere.yaml" in result.stderr


def test_assess_with_custom_gates() -> None:
    directory = write_custom_gate()
    answers = Path("pilot.yaml")
    answers.write_text(
        "pilot: P\nassessed_on: 2026-01-05\ngates: {legal: {evidence: {legal-note: note.pdf}}}\n",
        encoding="utf-8",
    )
    result = runner.invoke(app, ["assess", str(answers), "--gates", str(directory)])
    assert result.exit_code == 0
    assert "P: READY" in result.stdout
    assert "Passed (1 of 1 gates)" in result.stdout


# gates report


def test_report_prints_markdown() -> None:
    result = runner.invoke(app, ["report", str(write_answers())])
    assert result.exit_code == 0
    assert result.stdout.startswith("# Readiness report: Returns assistant\n")
    assert not result.stdout.endswith("\n\n")


def test_report_to_a_file_matches_what_it_prints() -> None:
    answers = str(write_answers(skip=("baseline",)))
    printed = runner.invoke(app, ["report", answers])
    output = Path("report.md")
    output.write_text("last month's report", encoding="utf-8")

    written = runner.invoke(app, ["report", answers, "-o", str(output)])
    assert written.exit_code == 0
    assert written.stdout == "Wrote report.md.\n"
    assert output.read_text(encoding="utf-8") == printed.stdout


def test_report_never_overwrites_the_answers() -> None:
    path = write_answers()
    before = path.read_text(encoding="utf-8")
    result = runner.invoke(app, ["report", str(path), "-o", f"./{path}"])
    assert result.exit_code == 1
    assert "is the answers file" in result.stderr
    assert path.read_text(encoding="utf-8") == before


def test_report_with_custom_gates() -> None:
    directory = write_custom_gate()
    answers = Path("pilot.yaml")
    answers.write_text("pilot: P\nassessed_on: 2026-01-05\n", encoding="utf-8")
    result = runner.invoke(app, ["report", str(answers), "--gates", str(directory)])
    assert result.exit_code == 0
    assert "### Legal: MISSING" in result.stdout


def test_report_reports_a_missing_file() -> None:
    result = runner.invoke(app, ["report", "nowhere.yaml", "-o", "report.md"])
    assert result.exit_code == 1
    assert "nowhere.yaml" in result.stderr
    assert not Path("report.md").exists()


# gates template


def test_template_then_assess() -> None:
    written = runner.invoke(app, ["template"])
    assert written.exit_code == 0
    assert "Wrote pilot.yaml" in written.stdout

    # Untouched, it has no pilot name, and the error says so.
    path = Path("pilot.yaml")
    unnamed = runner.invoke(app, ["assess", str(path)])
    assert unnamed.exit_code == 1
    assert "- pilot: Field required" in unnamed.stderr

    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("\npilot:\n", "\npilot: New idea\n"), encoding="utf-8")
    named = runner.invoke(app, ["assess", str(path)])
    assert named.exit_code == 0
    assert "New idea: NOT READY" in named.stdout
    assert "Blocking production (6 of 6 gates)" in named.stdout


def test_template_does_not_overwrite_unless_forced() -> None:
    path = Path("mine.yaml")
    path.write_text("my answers", encoding="utf-8")

    refused = runner.invoke(app, ["template", str(path)])
    assert refused.exit_code == 1
    assert "already exists" in refused.stderr
    assert path.read_text(encoding="utf-8") == "my answers"

    forced = runner.invoke(app, ["template", str(path), "--force"])
    assert forced.exit_code == 0
    assert "gates:" in path.read_text(encoding="utf-8")


def test_template_with_custom_gates() -> None:
    result = runner.invoke(app, ["template", "--gates", str(write_custom_gate())])
    assert result.exit_code == 0
    data = yaml.safe_load(Path("pilot.yaml").read_text(encoding="utf-8"))
    assert list(data["gates"]) == ["legal"]


def test_template_reports_a_bad_gates_directory() -> None:
    result = runner.invoke(app, ["template", "--gates", "nowhere"])
    assert result.exit_code == 1
    assert "not a directory: nowhere" in result.stderr
    assert not Path("pilot.yaml").exists()


# gates


def test_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert result.stdout == f"gates {__version__}\n"
