# Part H — Completion Report

BRD Analyst · Gate **G-H** · Date: 2026-12-11

| Field | Value |
|---|---|
| Status | **Complete. G-H passed and owner-approved (AP-030, 2026-12-11)**: the owner's instruction recorded the G-H approval conditional on every acceptance criterion being met; all were met on the final eight-case run (VR-031) |
| Branch | `part/h-i-j-requirements-architecture` (no merge, tag or release; DV-039 consolidated H–J cycle) |
| Commits | `35241be` (implementation), `5bf0d18` (first evaluation record), plus the Part H completion commit of this session |
| Plan | Detailed Working Plan §20 Part H (consolidated per DV-039/AP-028) |

## 1. What Part H delivers

- **BRD Analyst agent** (`agents/brd_analyst`): source-grounded map step over bounded batches of numbered
  excerpts; answer contract `AnalysisDraft` v2 (all 12 record sections + 13-key checklist); every record
  must cite an excerpt given to it, quotes are checked against the source text, invented quotes and unknown
  citations are discarded, a checklist category is marked found only with valid evidence.
- **Deterministic reduce + records** (`devteam_services.analysis`): stable requirement keys, append-only
  `brd_analyses` table (migration 0011), checksum-verified `BRD_ANALYSIS.md`, read-only API and UI page.
- **Evaluation** (HC-09): eight baseline BRDs with source-derived expectations, gate script bound to the
  prompt, dataset and expectation hashes, the exact model digest, the D-12 minimums and the 150 s cap.
- **This session (v12 remediation, all within AP-028/AP-029/AP-030)**:
  1. prompt v12 pinned in the agent spec (the earlier attempt never ran: agent pinned v11, registry v12);
  2. `frequency_penalty: 0.3` in the `brd_analyst` budget profile, carried by `ModelParams` to Ollama
     (`options.frequency_penalty`) — stops the greedy repetition loop that made `complete-well-structured`
     exceed the output budget and the 150 s cap;
  3. the agent executor now passes the profile's `num_threads` and `frequency_penalty` on real runs, so
     production calls match the evaluated configuration (before: evaluation only);
  4. `slow_after_s` for `qwen2.5:1.5b` raised from 75 s to 135 s (90% of the approved 150 s cap): with the
     old value three valid calls in a row opened the circuit breaker and refused four cases;
  5. the gate script now enforces the owner-retained checklist recall ≥ 0.70.

## 2. Acceptance criteria

| AC | Result | Evidence |
|---|---|---|
| AC-H-01 Spec scenarios #1 and #2 pass | **Pass** | Real-model eight-case run (`complete-well-structured` and others): requirements, roles, rules, entities, technology and acceptance criteria extracted with citations; stable keys by the reducer (`test_analysis_records.py::test_reducer_assigns_repeatable_version_local_requirement_keys`); extraction source references (Part B E2E-1) |
| AC-H-02 0% unvalidated source references persisted | **Pass** | `test_brd_analyst.py::test_analyst_drops_invented_quotes_and_out_of_range_citations`, `::test_analyst_does_not_mark_checklist_found_without_valid_evidence`; `check_output_against_input` rejects any chunk not given to the analyst; citation_validity 1.00 on all eight cases |
| AC-H-03 Eval report meets D-12 thresholds | **Pass** | `docs/evals/brd_analyst-v12.md`; `scripts/check_eval_gate.py` → `PASS brd_analyst.system v12` |
| AC-H-04 Runtime per sample BRD measured and reported | **Pass** | Per-case times below; RAM samples every second |

### Final eight-case evaluation (attempt 4, 2026-12-11, CPU only)

| Case | Schema | Citations | Term recall | Forbidden terms | Checklist recall | Checklist precision | Time |
|---|---|---|---|---|---|---|---|
| ambiguous-sql | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 42.2 s |
| complete-well-structured | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.62 | 104.3 s |
| contradictory-requirements | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.38 | 95.8 s |
| explicit-rules-acceptance | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 74.6 s |
| missing-roles-data-rules | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.46 | 87.1 s |
| mixed-supported-unsupported | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.67 | 80.8 s |
| power-apps-deployment | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 40.0 s |
| unsupported-backend-database | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.75 | 43.9 s |
| **Totals** | **1.00** (≥1.00) | **1.00** (≥1.00) | **1.00** (≥0.95) | **1.00** (≥1.00) | **0.75** (≥0.70) | 0.7035 (not gated) | max **104.3 s** (≤150 s) |

- Model `qwen2.5:1.5b`, digest `65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b`, verified
  before and after the run. Prompt v12 body hash `4f9c338ef65109eec21230e11291b0ed2b7d2585071dd8f2c947f97b790afde4`.
- Budgets unchanged: output 2,304, input 3,072, context 5,632; schema `AnalysisDraft` v2 unchanged; dataset
  and expected labels unchanged; no JSON repair, truncation or partial acceptance.
- CPU only: isolated Ollama 0.40.21 on 127.0.0.1:11435 with `OLLAMA_LLM_LIBRARY=cpu_avx2`, Vulkan off, iGPU
  off, one `cpu` compute device, 0 B VRAM, `n_threads = 10` on all 42 runner loads.
- RAM: minimum sampled free RAM 3,883.8 MB (final run); lowest across all v12 attempts 2,945.2 MB; the
  1,933 MB kill-switch never tripped.

## 3. Root cause and remediation of the failures

| Failure | Root cause (from saved artifacts) | Remediation |
|---|---|---|
| v12 attempt 1 did not start | Agent spec pinned prompt v11 while the registry's active version was v12 | Pin v12 |
| `complete-well-structured` timeout (v11 and v12 attempt 2) | Greedy decoding (temperature 0) fell into a repetition loop: an uncapped replay produced 4,096 tokens, 767 pretty-printed lines, the same role record repeated dozens of times, never closing the array | `frequency_penalty: 0.3` (diagnostic replay: 1,449 tokens, 102.5 s, valid) |
| Checklist recall 0.5714 | Same greedy behaviour returned an all-`found=false` checklist for short BRDs | Same change: recall 0.75 (two of three zero-recall cases recovered) |
| Four cases refused in attempt 3 | `slow_after_s: 75` predates the 150 s cap; three valid >75 s calls opened the circuit breaker | `slow_after_s: 135` |

## 4. Known limitations (honest record)

- `ambiguous-sql` and `power-apps-deployment` still return an all-false checklist (recall 0.00 each); the
  aggregate meets the retained 0.70 minimum.
- Checklist precision is 0.70 (not a gated metric); the model tends to mark categories found too readily.
- Records frequently omit the optional `quote`; the deterministic validator then keeps only citation-valid
  records, so nothing unvalidated is persisted, but evidence quotes are thinner than desired.
- One few-shot rule ("a loan lasts fourteen days") was echoed in a diagnostic output; the eval scores do not
  measure this, and the source validator keeps only records citing given excerpts. Recorded as KI-060.
- The raw Ollama server logs are kept locally (they contain the local user path) and are summarised in
  `docs/evals/run-artifacts/brd_analyst-v12-cpu-only/README.md`.

## 5. Tests

See tracker TR-0191…TR-0196: focused Part H suites, evaluation-gate tests (17/17), Ruff, mypy strict,
import-linter, agent checks, full fast suite.
