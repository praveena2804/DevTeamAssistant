# Evaluation: brd_analyst.system v6

| Field | Value |
|---|---|
| Prompt hash | `718f1049770daf7d818730b5dabc118528c697fed93b339d7cab154d25793333` |
| Model | `qwen2.5:1.5b` (digest `65ec06548149…`) |
| Dataset | `baseline` (`bee1ba5ba2e7…`), 8 cases |
| Created | 2026-12-01T11:39:04+00:00 |

Scores are 0 to 1 (1 = best). Pass thresholds are set per agent part (D-12).

| Case | Model | Schema valid | Scores | Time | Validation details |
|---|---|---|---|---|---|
| `ambiguous-sql` | `qwen2.5:1.5b` | yes | checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.00 | 27.8 s | 
| `complete-well-structured` | `qwen2.5:1.5b` | yes | checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.00 | 29.2 s | 
| `contradictory-requirements` | `qwen2.5:1.5b` | yes | checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.00 | 27.0 s | 
| `explicit-rules-acceptance` | `qwen2.5:1.5b` | yes | checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.00 | 27.7 s | 
| `missing-roles-data-rules` | `—` | no | schema_valid 0.00 | 0.0 s | 
| `mixed-supported-unsupported` | `—` | no | schema_valid 0.00 | 0.0 s | 
| `power-apps-deployment` | `qwen2.5:1.5b` | yes | checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.00 | 28.7 s | 
| `unsupported-backend-database` | `—` | no | schema_valid 0.00 | 0.0 s | 

**Totals:** cases 8, checklist_recall 0.8, citation_validity 1, no_forbidden_terms 1, schema_valid 0.625, term_recall 0
