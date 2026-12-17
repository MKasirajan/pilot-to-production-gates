# pilot-to-production-gates

**Status: v0.1.0 — first release. See [CHANGELOG.md](CHANGELOG.md).**

Most AI pilots do not fail on the model. They stall at the gates between a demo and a service someone owns.

This repo turns the six gates I use into a small assessment tool:

1. **Owner and outcome** — a named business owner and the number they are accountable for.
2. **Evaluation** — an agreed test set and a pass bar, run before every release.
3. **Cost per resolved case** — the unit cost, measured, and a target (see [`cost-per-resolved-case`](https://github.com/MKasirajan/cost-per-resolved-case)).
4. **Hand-off** — when and how the system passes a case to a person, and what that person sees.
5. **Controls** — data handling, guardrails, audit trail, approvals.
6. **Running it** — monitoring, on-call, incident and rollback path.

## What it does

- Defines the six gates as plain YAML: the questions, the evidence that counts, and what "pass" means.
- Writes a blank answers file for a pilot team to fill in.
- Marks each gate pass, partial or missing from the evidence supplied, and lists the blocking gates first.
- Writes a one-page markdown report for a steering meeting.
- Accepts your own gates in place of the standard six.

## Usage

Install it from a clone with `uv sync`, then run the CLI with `uv run gates`.

The examples below use two pilots from [`examples/`](examples/). Both are fictional.

### 1. Write a blank answers file

```console
$ uv run gates template my-pilot.yaml
Wrote my-pilot.yaml. Fill it in, then run: gates assess my-pilot.yaml
```

Each question gets a short answer. Each evidence item gets a pointer to where it can be found: a link, a document, a meeting record. The hand-off gate starts like this:

```yaml
  # Hand-off: When and how the system passes a case to a person, and what that person
  # sees when it arrives.
  hand-off:
    answers:
      # What makes the system pass a case to a person?
      trigger:
```

### 2. See which gates block production

```console
$ uv run gates assess examples/tenant-repairs.yaml
Tenant repairs assistant: NOT READY
Owner: Daniel Okoro, Director of Property Services. Assessed on 2026-12-01.

Blocking production (2 of 6 gates)
  MISSING  Hand-off
           - needs handoff-rules: Written hand-off rules, including the thresholds that trigger them.
           - needs receiving-team-agreement: The receiving team's agreement to the queue, volume and response time.
           - needs handoff-screen: A screenshot or walkthrough of what the receiver sees for a handed-off case.
  PARTIAL  Controls
           - needs audit-trail: A retrievable record of inputs, outputs and decisions for a sample case.
           - needs approvals-signed: Signed approvals from each function that must agree before launch.

Passed (4 of 6 gates)
  PASS     Owner and outcome
  PASS     Evaluation
  PASS     Cost per resolved case
  PASS     Running it
```

This pilot has an owner, passes its evaluation and meets its cost target. It is stalled because nobody has agreed to take the cases it passes on, and nobody has asked for the approvals.

### 3. Take a page to the steering meeting

```bash
uv run gates report examples/tenant-repairs.yaml -o report.md
```

The report starts like this, with blank columns to fill in at the meeting:

```markdown
# Readiness report: Tenant repairs assistant

**Verdict: NOT READY.** 4 of 6 gates pass. Blocking production: Hand-off and Controls.

Owner: Daniel Okoro, Director of Property Services. Assessed on 2026-12-01.

## Gates

| Gate | Status | Required evidence | Questions answered |
|---|---|---:|---:|
| Hand-off | MISSING | 0 of 3 | 4 of 5 |
| Controls | PARTIAL | 2 of 4 | 4 of 4 |
| Owner and outcome | PASS | 3 of 3 | 3 of 4 |
| Evaluation | PASS | 4 of 4 | 3 of 4 |
| Cost per resolved case | PASS | 3 of 3 | 4 of 4 |
| Running it | PASS | 4 of 4 | 4 of 4 |

## What blocks production

### Hand-off: MISSING

| Still needed | Who | By when |
|---|---|---|
| Written hand-off rules, including the thresholds that trigger them. |  |  |
| The receiving team's agreement to the queue, volume and response time. |  |  |
| A screenshot or walkthrough of what the receiver sees for a handed-off case. |  |  |
```

Both full reports are in [`examples/`](examples/): [ready](examples/parcel-enquiries.report.md) and [stalled](examples/tenant-repairs.report.md).

## How scoring works

Only evidence counts. Answers appear in the report but earn no credit, because a claim is not evidence.

| Gate status | Rule |
|---|---|
| Pass | Every required evidence item is supplied. |
| Partial | Not a pass, but at least `partial_at_least` of the gate's evidence items are supplied. |
| Missing | Anything less, including a gate left blank. |

| Verdict | Rule |
|---|---|
| Ready | Every gate passes. |
| Nearly ready | No gate is missing, but at least one is partial. |
| Not ready | At least one gate is missing. |

Two limits to know about:

- The tool checks that evidence has been pointed to. It does not open the document or judge whether it is any good. That is still the meeting's job.
- `gates assess` exits with 0 whatever the verdict, and with 1 only when a file cannot be read or understood. To stop a release on the verdict, use the library below.

## Use your own gates

Copy the [standard gate files](src/pilot_to_production_gates/gates/) to a folder, then edit them or add to them. Files are read in number order. A new gate looks like this:

```yaml
id: user-readiness
name: User readiness
summary: The people who will work with the system know what it does and when to overrule it.
questions:
  - id: training
    text: Who has been trained, and who has not?
evidence:
  - id: training-record
    description: The list of people trained, with dates.
  - id: user-guide
    description: A one-page guide to what the system does and when to overrule it.
pass_rule:
  required: [training-record]
  partial_at_least: 1
```

Pass the folder to any command with `--gates`:

```bash
cp -r src/pilot_to_production_gates/gates my-gates
# save the file above as my-gates/7-user-readiness.yaml
uv run gates template my-pilot.yaml --gates my-gates
uv run gates assess my-pilot.yaml --gates my-gates
```

## Use it as a library

```python
from pilot_to_production_gates.answers import load_answers
from pilot_to_production_gates.loader import default_gates
from pilot_to_production_gates.scoring import assess

result = assess(load_answers("examples/tenant-repairs.yaml"), default_gates())

print(f"{result.pilot.pilot}: {result.readiness}")
for blocked in result.blocking:
    print(f"{blocked.gate.name} ({blocked.status}): {', '.join(blocked.missing_required)}")
```

Output:

```text
Tenant repairs assistant: not ready
Hand-off (missing): handoff-rules, receiving-team-agreement, handoff-screen
Controls (partial): audit-trail, approvals-signed
```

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
