# Part H prompt v10 change record

Date: 2026-12-03. Owner-approved, versioned concise-output revision for the Part H CPU-only evaluation.

## Scope

Prompt v10 is a formatting-only revision of the source-grounded v9 prompt. It adds a rule to omit optional/default JSON properties (including `schema_version`) unless they carry directly supported information, use the shortest faithful descriptions, and avoid repeating a source quote in a description. It explicitly forbids saving tokens by merging distinct facts, omitting supported records, or removing required checklist keys.

The prompt retains v9's extraction categories, one-record-per-distinct-supported-fact rule, exact per-record quote and evidence requirements, 20-word description cap, 15-word quote cap, index conventions, 13 checklist categories, evidence-specific checklist rules, untrusted-document handling, few-shot examples, and prohibition on invented IDs/decisions/implementation claims.

## Evaluation contract retained

- Schema: `AnalysisDraft.v2` (unchanged).
- Dataset and expected labels: `baseline` (unchanged).
- Scoring definitions and all D-12 quality criteria: unchanged.
- Model: exact pinned `qwen2.5:1.5b` digest `65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b`.
- Budget: 2,048 output tokens, 3,072 input tokens, 5,120 context (unchanged).
- Per-BRD runtime maximum: 150 seconds; minimum free-RAM safeguard: 1,933 MB (unchanged).
- Runtime: local CPU-only; no GPU, cloud, paid service, JSON repair, or partial-result acceptance.

Prompt body SHA-256: `bfd9b167526fa7c6ad1d3f66a930c5a7a31143b023670a6bc99318f07624f312`.

The rationale is the v9 response that reached the full 2,048-token output ceiling and failed JSON parsing. This revision targets redundant optional/default fields and repeated prose while preserving all required content and acceptance criteria. It is not presumed to pass; only the full eight-case scorecard and D-12 gate determine that.
