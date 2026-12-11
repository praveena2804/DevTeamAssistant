# Evaluation: brd_analyst.system v8

| Field | Value |
|---|---|
| Prompt hash | `01c1010a50193bb2ab7cfeecc314fb93f8075385bc1ac38e78b44a5779e543ec` |
| Model | `qwen2.5:1.5b` (digest `65ec06548149…`) |
| Dataset | `baseline` (`db59bc4edfc3…`), 8 cases |
| Created | 2026-12-01T12:06:40+00:00 |

Scores are 0 to 1 (1 = best). Pass thresholds are set per agent part (D-12).

| Case | Model | Schema valid | Scores | Time | Validation details |
|---|---|---|---|---|---|
| `ambiguous-sql` | `qwen2.5:1.5b` | yes | checklist_precision 0.23, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 39.1 s | 
| `complete-well-structured` | `qwen2.5:1.5b` | no | schema_valid 0.00 | 71.5 s | not valid JSON (line 199)
| `contradictory-requirements` | `qwen2.5:1.5b` | yes | checklist_precision 0.38, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 60.3 s | 
| `explicit-rules-acceptance` | `qwen2.5:1.5b` | yes | checklist_precision 0.46, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 64.0 s | 
| `missing-roles-data-rules` | `qwen2.5:1.5b` | yes | checklist_precision 0.46, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 102.3 s | 
| `mixed-supported-unsupported` | `qwen2.5:1.5b` | no | schema_valid 0.00 | 138.6 s | not valid JSON (line 193)
| `power-apps-deployment` | `qwen2.5:1.5b` | yes | checklist_precision 0.54, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 125.6 s | 
| `unsupported-backend-database` | `—` | no | schema_valid 0.00 | 0.0 s | 

**Totals:** cases 8, checklist_precision 0.4154, checklist_recall 1, citation_validity 1, no_forbidden_terms 1, schema_valid 0.625, term_recall 1
