# Evaluation: brd_analyst.system v13

| Field | Value |
|---|---|
| Prompt hash | `134649f96e23b31ef3fb1f76819fc501a3968bf2e5c2bdb89753c315b9d487d6` |
| Model | `qwen2.5:1.5b` (digest `65ec06548149…`) |
| Dataset | `baseline` (`db59bc4edfc3…`), 8 cases |
| Expected labels SHA-256 | `8b7c296a89a015174b52bb1136f9790542d5e2330006e7839a47f7a92cfac338` |
| Created | 2026-12-14T06:18:47+00:00 |

Scores are 0 to 1 (1 = best). Pass thresholds are set per agent part (D-12).

| Case | Model | Schema valid | Scores | Time | Validation details |
|---|---|---|---|---|---|
| `ambiguous-sql` | `qwen2.5:1.5b` | yes | checklist_precision 0.00, checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 36.7 s | 
| `complete-well-structured` | `qwen2.5:1.5b` | yes | checklist_precision 0.62, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 88.0 s | 
| `contradictory-requirements` | `qwen2.5:1.5b` | yes | checklist_precision 0.38, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 65.1 s | 
| `explicit-rules-acceptance` | `qwen2.5:1.5b` | yes | checklist_precision 0.75, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 55.0 s | 
| `missing-roles-data-rules` | `qwen2.5:1.5b` | yes | checklist_precision 0.46, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 66.3 s | 
| `mixed-supported-unsupported` | `qwen2.5:1.5b` | yes | checklist_precision 0.62, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 67.3 s | 
| `power-apps-deployment` | `qwen2.5:1.5b` | yes | checklist_precision 0.54, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 58.5 s | 
| `unsupported-backend-database` | `qwen2.5:1.5b` | yes | checklist_precision 0.67, checklist_recall 0.33, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.67 | 36.3 s | 

**Totals:** cases 8, checklist_precision 0.504, checklist_recall 0.7917, citation_validity 1, no_forbidden_terms 1, schema_valid 1, term_recall 0.9583
