"""Run the examples in README.md and check the output shown there is what they print."""

import re
import shlex
import shutil
from datetime import date
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from pilot_to_production_gates.answers import render_template
from pilot_to_production_gates.cli import app
from pilot_to_production_gates.loader import default_gates
from pilot_to_production_gates.schema import Gate

ROOT = Path(__file__).parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def blocks(language: str) -> list[str]:
    """The contents of every fenced block in the README with this language."""
    return re.findall(rf"^```{language}\n(.*?)^```$", README, flags=re.MULTILINE | re.DOTALL)


@pytest.fixture(autouse=True)
def in_copy_of_examples(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Run where the README's paths work, without writing to the repo."""
    shutil.copytree(ROOT / "examples", tmp_path / "examples")
    monkeypatch.chdir(tmp_path)


def test_console_examples_print_what_is_shown() -> None:
    examples = blocks("console")
    assert len(examples) == 2
    for example in examples:
        command, _, shown = example.partition("\n")
        arguments = shlex.split(command.removeprefix("$ uv run gates "))
        result = CliRunner().invoke(app, arguments)
        assert result.exit_code == 0, command
        assert result.output == shown, command


def test_library_example_prints_what_is_shown(capsys: pytest.CaptureFixture[str]) -> None:
    [code] = blocks("python")
    [shown] = blocks("text")
    exec(compile(code, "README.md", "exec"), {})
    assert capsys.readouterr().out == shown


def test_report_excerpt_is_the_start_of_the_example_report() -> None:
    [excerpt] = blocks("markdown")
    report = Path("examples/tenant-repairs.report.md").read_text(encoding="utf-8")
    assert report.startswith(excerpt)


def test_yaml_examples_are_current() -> None:
    template_excerpt, custom_gate = blocks("yaml")
    assert template_excerpt in render_template(default_gates(), assessed_on=date(2026, 12, 17))
    assert Gate.model_validate(yaml.safe_load(custom_gate)).id == "user-readiness"
