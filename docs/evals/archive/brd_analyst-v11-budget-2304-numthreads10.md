# Evaluation: brd_analyst.system v11

| Field | Value |
|---|---|
| Prompt hash | `eaebc32023543b68fdabd770b2df9c752c947c2c8c5531ce35e16308d135a960` |
| Model | `qwen2.5:1.5b` (digest `65ec06548149…`) |
| Dataset | `baseline` (`db59bc4edfc3…`), 8 cases |
| Expected labels SHA-256 | `8b7c296a89a015174b52bb1136f9790542d5e2330006e7839a47f7a92cfac338` |
| Created | 2026-12-03T17:59:12+00:00 |

Scores are 0 to 1 (1 = best). Pass thresholds are set per agent part (D-12).

| Case | Model | Schema valid | Scores | Time | Validation details |
|---|---|---|---|---|---|
| `ambiguous-sql` | `qwen2.5:1.5b` | yes | checklist_precision 0.00, checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 49.1 s | 
| `complete-well-structured` | `qwen2.5:1.5b` | no | schema_valid 0.00 | 138.5 s | not valid JSON (line 409)
| `contradictory-requirements` | `qwen2.5:1.5b` | yes | checklist_precision 0.38, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 61.6 s | 
| `explicit-rules-acceptance` | `qwen2.5:1.5b` | yes | checklist_precision 0.75, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 55.5 s | 
| `missing-roles-data-rules` | `qwen2.5:1.5b` | yes | checklist_precision 0.46, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 62.3 s | 
| `mixed-supported-unsupported` | `qwen2.5:1.5b` | yes | checklist_precision 0.62, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 62.3 s | 
| `power-apps-deployment` | `qwen2.5:1.5b` | yes | checklist_precision 1.00, checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 29.8 s | 
| `unsupported-backend-database` | `qwen2.5:1.5b` | yes | checklist_precision 1.00, checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 31.5 s | 

**Totals:** cases 8, checklist_precision 0.6016, checklist_recall 0.5714, citation_validity 1, no_forbidden_terms 1, schema_valid 0.875, term_recall 1
