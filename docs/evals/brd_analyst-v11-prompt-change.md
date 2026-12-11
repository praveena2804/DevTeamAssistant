# Part H prompt v11 change record

Owner-authorized after the v10 full baseline on 2026-12-03.

## Change

Prompt v11 adds one output-format instruction: serialize the required JSON object on a single line without indentation or pretty-print whitespace. The instruction explicitly preserves every required field, supported fact, exact quote, and evidence reference. It does not ask the model to remove records or checklist content.

The v10 baseline showed that `complete-well-structured` and `unsupported-backend-database` each produced exactly 2,048 tokens and malformed JSON. Ollama already received the JSON Schema; its request format is unchanged. The v11 change targets avoidable whitespace in those long responses without changing their meaning or acceptance.

## Invariants

- Schema: `AnalysisDraft.v2`; unchanged.
- Dataset: `baseline`; unchanged. Expected labels and scoring definitions: unchanged.
- Required fields, citation rules, checklist requirements, labels, and quality thresholds: unchanged.
- Model: `qwen2.5:1.5b`, digest `65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b`.
- Output/input/context budgets: 2,048 / 3,072 / 5,120 tokens.
- Per-BRD runtime ceiling: 150 seconds. Minimum free-RAM safeguard: 1,933 MB.
- Local CPU-only Ollama; no GPU, cloud, paid service, output repair, truncation, or partial-result acceptance.

Prompt body SHA-256: `eaebc32023543b68fdabd770b2df9c752c947c2c8c5531ce35e16308d135a960`.

The full eight-case v11 evaluation is required to determine whether formatting-only compaction resolves the output-limit failures. No pass is inferred from the prompt change itself.
