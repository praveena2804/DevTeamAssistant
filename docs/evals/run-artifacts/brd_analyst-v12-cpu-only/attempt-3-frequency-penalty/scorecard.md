# Evaluation: brd_analyst.system v12

| Field | Value |
|---|---|
| Prompt hash | `4f9c338ef65109eec21230e11291b0ed2b7d2585071dd8f2c947f97b790afde4` |
| Model | `qwen2.5:1.5b` (digest `65ec06548149…`) |
| Dataset | `baseline` (`db59bc4edfc3…`), 8 cases |
| Expected labels SHA-256 | `8b7c296a89a015174b52bb1136f9790542d5e2330006e7839a47f7a92cfac338` |
| Created | 2026-12-11T08:24:49+00:00 |

Scores are 0 to 1 (1 = best). Pass thresholds are set per agent part (D-12).

| Case | Model | Schema valid | Scores | Time | Validation details |
|---|---|---|---|---|---|
| `ambiguous-sql` | `qwen2.5:1.5b` | yes | checklist_precision 1.00, checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 43.7 s | 
| `complete-well-structured` | `qwen2.5:1.5b` | yes | checklist_precision 0.62, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 115.1 s | 
| `contradictory-requirements` | `qwen2.5:1.5b` | yes | checklist_precision 0.38, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 90.0 s | 
| `explicit-rules-acceptance` | `qwen2.5:1.5b` | yes | checklist_precision 0.75, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 79.1 s | 
| `missing-roles-data-rules` | `—` | no | schema_valid 0.00 | 0.0 s | 
| `mixed-supported-unsupported` | `—` | no | schema_valid 0.00 | 0.0 s | 
| `power-apps-deployment` | `—` | no | schema_valid 0.00 | 0.0 s | 
| `unsupported-backend-database` | `—` | no | schema_valid 0.00 | 5.0 s | 

**Totals:** cases 8, checklist_precision 0.6875, checklist_recall 0.75, citation_validity 1, no_forbidden_terms 1, schema_valid 0.5, term_recall 1
