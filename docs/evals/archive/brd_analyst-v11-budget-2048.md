# Evaluation: brd_analyst.system v11

| Field | Value |
|---|---|
| Prompt hash | `eaebc32023543b68fdabd770b2df9c752c947c2c8c5531ce35e16308d135a960` |
| Model | `qwen2.5:1.5b` (digest `65ec06548149…`) |
| Dataset | `baseline` (`db59bc4edfc3…`), 8 cases |
| Expected labels SHA-256 | `8b7c296a89a015174b52bb1136f9790542d5e2330006e7839a47f7a92cfac338` |
| Created | 2026-12-03T16:51:50+00:00 |

Scores are 0 to 1 (1 = best). Pass thresholds are set per agent part (D-12).

| Case | Model | Schema valid | Scores | Time | Validation details |
|---|---|---|---|---|---|
| `ambiguous-sql` | `qwen2.5:1.5b` | yes | checklist_precision 1.00, checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 32.8 s | 
| `complete-well-structured` | `qwen2.5:1.5b` | no | schema_valid 0.00 | 130.3 s | not valid JSON (line 358)
| `contradictory-requirements` | `qwen2.5:1.5b` | yes | checklist_precision 0.38, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 73.7 s | 
| `explicit-rules-acceptance` | `qwen2.5:1.5b` | yes | checklist_precision 0.46, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 68.7 s | 
| `missing-roles-data-rules` | `qwen2.5:1.5b` | yes | checklist_precision 0.46, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 65.6 s | 
| `mixed-supported-unsupported` | `qwen2.5:1.5b` | yes | checklist_precision 0.62, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 77.0 s | 
| `power-apps-deployment` | `qwen2.5:1.5b` | yes | checklist_precision 0.54, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 77.7 s | 
| `unsupported-backend-database` | `qwen2.5:1.5b` | yes | checklist_precision 1.00, checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 37.8 s | 

**Totals:** cases 8, checklist_precision 0.6374, checklist_recall 0.7143, citation_validity 1, no_forbidden_terms 1, schema_valid 0.875, term_recall 1

## Provider and resource measurements

| Case | Input tokens | Output tokens | Runtime (ms) | Validity |
|---|---:|---:|---:|---|
| `ambiguous-sql` | 981 | 404 | 32,843 | valid |
| `complete-well-structured` | 1,043 | 2,048 | 130,313 | invalid JSON at line 358; reached output cap |
| `contradictory-requirements` | 977 | 1,005 | 73,672 | valid |
| `explicit-rules-acceptance` | 987 | 903 | 68,718 | valid |
| `missing-roles-data-rules` | 985 | 859 | 65,593 | valid |
| `mixed-supported-unsupported` | 1,002 | 1,024 | 77,047 | valid |
| `power-apps-deployment` | 978 | 1,041 | 77,672 | valid |
| `unsupported-backend-database` | 982 | 404 | 37,765 | valid |

The isolated Ollama server reported `inference compute id=cpu library=cpu` with Vulkan and iGPU disabled. The pinned digest matched before and after inference. The external RAM monitor's lowest free-RAM sample was 2,679.5 MB, above the 1,933 MB safeguard. The raw server, evaluator and RAM logs are in `docs/evals/run-artifacts/brd_analyst-v11-cpu-only/`.

**Gate result: FAIL.** Seven cases were valid; `complete-well-structured` still reached exactly 2,048 output tokens and returned malformed JSON. Runtime and other approved quality metrics passed; schema validity was 0.875. G-H remains pending.
