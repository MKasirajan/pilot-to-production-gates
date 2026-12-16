# pilot-to-production-gates

**Status: work in progress — first release (v0.1.0) planned for 17 Dec 2026.**

Most AI pilots do not fail on the model. They stall at the gates between a demo and a service someone owns.

This repo turns the six gates I use into a small assessment tool:

1. **Owner and outcome** — a named business owner and the number they are accountable for.
2. **Evaluation** — an agreed test set and a pass bar, run before every release.
3. **Cost per resolved case** — the unit cost, measured, and a target (see [`cost-per-resolved-case`](https://github.com/MKasirajan/cost-per-resolved-case)).
4. **Hand-off** — when and how the system passes a case to a person, and what that person sees.
5. **Controls** — data handling, guardrails, audit trail, approvals.
6. **Running it** — monitoring, on-call, incident and rollback path.

## What it will do (v0.1.0)

- Gate definitions as plain YAML: questions, evidence expected, and what "pass" looks like. The six standard gates are in [`src/pilot_to_production_gates/gates/`](src/pilot_to_production_gates/gates/); copy and edit them to make your own set.
- A scoring engine that marks each gate pass / partial / missing based on the evidence supplied.
- A CLI: `gates template` writes a blank answers file, `gates assess my-pilot.yaml` shows the verdict in the terminal, and `gates report my-pilot.yaml -o report.md` writes a one-page markdown report for a steering meeting.
- Two fictional example pilots in [`examples/`](examples/), one ready and one stalled, to show the difference.

## Plan

The day-by-day build plan is in [ROADMAP.md](ROADMAP.md).

## Development

Needs [uv](https://docs.astral.sh/uv/) and Python 3.11 or later.

```bash
uv sync                  # create the environment
uv run ruff check .      # lint
uv run ruff format .     # format
uv run mypy              # type-check (strict)
uv run pytest            # tests
```

CI runs the same checks on Python 3.11, 3.12 and 3.13 for every pull request.

## License

MIT — see [LICENSE](LICENSE).
