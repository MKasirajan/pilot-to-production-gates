# Example pilots

Two pilots assessed against the six standard gates. Both are fictional: the organisations, people, numbers and file names are invented, so the files they point to do not exist.

| Pilot | Verdict | Answers | Report |
|---|---|---|---|
| Parcel enquiry assistant | Ready | [parcel-enquiries.yaml](parcel-enquiries.yaml) | [report](parcel-enquiries.report.md) |
| Tenant repairs assistant | Not ready | [tenant-repairs.yaml](tenant-repairs.yaml) | [report](tenant-repairs.report.md) |

The second pilot has an owner, passes its evaluation and is cheaper than the way the work is done today. It is stalled because nobody has agreed to take the cases it passes on, and nobody has asked for the approvals.

To write the reports again from the repo root:

```bash
uv run gates report examples/parcel-enquiries.yaml -o examples/parcel-enquiries.report.md
uv run gates report examples/tenant-repairs.yaml -o examples/tenant-repairs.report.md
```
