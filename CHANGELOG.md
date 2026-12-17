# Changelog

All notable changes to this project are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[semantic versioning](https://semver.org/).

## [0.1.0] — 2026-12-17

First release.

### Added

- Schema (Pydantic) for a gate and for a pilot's answers, with checks that catch unknown gate, question and evidence ids.
- Six standard gates in YAML: owner and outcome, evaluation, cost per resolved case, hand-off, controls, running it.
- Scoring engine: pass, partial or missing per gate from the evidence supplied, and an overall verdict with the blocking gates first.
- `gates template` writes a blank answers file, and `gates assess` shows the verdict in the terminal.
- `gates report` writes a one-page markdown report for a steering meeting.
- `--gates` on every command, to use your own gate files.
- Two fictional example pilots in `examples/`, one ready and one stalled at hand-off and controls.
- CI on Python 3.11, 3.12 and 3.13: ruff lint and format, strict mypy, pytest.

[0.1.0]: https://github.com/MKasirajan/pilot-to-production-gates/releases/tag/v0.1.0
