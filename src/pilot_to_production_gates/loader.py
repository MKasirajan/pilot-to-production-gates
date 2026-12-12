"""Load gate definitions from YAML.

Each gate lives in its own YAML file. A directory of gate files is read in
file-name order, so a leading number (``1-owner-and-outcome.yaml``) sets the
order gates appear in reports. The six standard gates ship with the package
and are returned by :func:`default_gates`.

Every problem is reported with the file it came from, because the person
fixing a gate file needs to know which one to open.
"""

from __future__ import annotations

import re
from importlib.resources import files
from importlib.resources.abc import Traversable
from pathlib import Path

import yaml
from pydantic import ValidationError

from pilot_to_production_gates.schema import Gate

GATE_SUFFIXES = (".yaml", ".yml")


class GateFileError(ValueError):
    """A gate file, or a set of gate files, could not be loaded."""


def _order_key(name: str) -> tuple[int, str]:
    """Sort ``2-x.yaml`` before ``10-y.yaml``; files without a number go last."""
    match = re.match(r"(\d+)", name)
    return (int(match.group(1)) if match else 2**31, name)


def _parse(source: Traversable) -> Gate:
    try:
        data = yaml.safe_load(source.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise GateFileError(f"{source.name}: not valid YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise GateFileError(f"{source.name}: expected a mapping of gate fields at the top level")
    try:
        return Gate.model_validate(data)
    except ValidationError as exc:
        raise GateFileError(f"{source.name}: {exc}") from exc


def load_gate(path: str | Path) -> Gate:
    """Load and validate a single gate file."""
    return _parse(Path(path))


def _load_all(directory: Traversable) -> tuple[Gate, ...]:
    sources = sorted(
        (
            entry
            for entry in directory.iterdir()
            if entry.is_file() and entry.name.endswith(GATE_SUFFIXES)
        ),
        key=lambda entry: _order_key(entry.name),
    )
    if not sources:
        raise GateFileError(f"no gate files ({', '.join(GATE_SUFFIXES)}) in {directory.name!r}")

    gates: list[Gate] = []
    first_seen: dict[str, str] = {}
    for source in sources:
        gate = _parse(source)
        if gate.id in first_seen:
            raise GateFileError(
                f"{source.name}: gate id {gate.id!r} is already defined in {first_seen[gate.id]}"
            )
        first_seen[gate.id] = source.name
        gates.append(gate)
    return tuple(gates)


def load_gates(directory: str | Path) -> tuple[Gate, ...]:
    """Load every gate file in ``directory``, in file-name order.

    Raises :class:`GateFileError` if the directory has no gate files, if any
    file is invalid, or if two files define the same gate id.
    """
    path = Path(directory)
    if not path.is_dir():
        raise NotADirectoryError(f"not a directory: {path}")
    return _load_all(path)


def default_gates() -> tuple[Gate, ...]:
    """The six standard gates that ship with the package."""
    return _load_all(files("pilot_to_production_gates") / "gates")
