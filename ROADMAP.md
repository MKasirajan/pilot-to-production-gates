# Roadmap

One step per working day. Each step lands as its own pull request, reviewed and merged by me.

## v0.1.0 — 11 to 17 Dec 2026

- [x] **1. Skeleton and schema (Fri 11 Dec)** — `pyproject.toml` (uv, Python 3.11+), `src/` layout, ruff + mypy + pytest, GitHub Actions CI. Pydantic schema for a gate (id, name, questions, evidence items, pass rule) and for a pilot's answers. Schema tests.
- [x] **2. Six gate templates (Sat 12 Dec)** — YAML for the six gates (owner and outcome, evaluation, cost per resolved case, hand-off, controls, running it), each with 3–5 questions and the evidence that counts. Loader + validation tests.
- [x] **3. Scoring engine (Mon 14 Dec)** — pass / partial / missing per gate from the evidence supplied; overall readiness verdict with the blocking gates listed first. Unit tests for each rule.
- [ ] **4. CLI (Tue 15 Dec)** — `gates assess pilot.yaml` and `gates template` (writes a blank answers file). Typer-based, with tests.
- [ ] **5. Report and examples (Wed 16 Dec)** — one-page markdown report for a steering meeting; two fictional pilots in `examples/` (one ready, one stalled at hand-off and controls).
- [ ] **6. Docs and release (Thu 17 Dec)** — README usage with real output, CHANGELOG, tag v0.1.0. Ready to make public after a final review.

## Later (January 2027)

- A seventh gate, if the readers of the six-gates post make the case for one.
- HTML report output.
- Pull the cost gate's number straight from `cost-per-resolved-case`.

## Working rules

- Examples are fictional. No client, employer or production details.
- Every step keeps CI green; tests ship with the code they test.
- Plain-English PR descriptions: what changed, why, how to check it.
