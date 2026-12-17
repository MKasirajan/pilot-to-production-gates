from importlib.metadata import version
from pathlib import Path

import pilot_to_production_gates


def test_package_exposes_version() -> None:
    assert pilot_to_production_gates.__version__ == version("pilot-to-production-gates")


def test_changelog_covers_this_version() -> None:
    changelog = (Path(__file__).parent.parent / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"## [{pilot_to_production_gates.__version__}]" in changelog
