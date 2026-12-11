# Evaluation: brd_analyst.system v5

| Field | Value |
|---|---|
| Prompt hash | `4c12382beae850932312730bda39ffbf6ba86e2f3d70ceb450e3eb7bdfbe1dbc` |
| Model | `qwen2.5:3b` (digest `357c53fb659c…`) |
| Dataset | `baseline` (`bee1ba5ba2e7…`), 8 cases |
| Created | 2026-12-01T11:30:15+00:00 |

Scores are 0 to 1 (1 = best). Pass thresholds are set per agent part (D-12).

| Case | Model | Schema valid | Scores | Time | Validation details |
|---|---|---|---|---|---|
| `ambiguous-sql` | `qwen2.5:3b` | yes | checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.00 | 47.5 s | 
| `complete-well-structured` | `qwen2.5:3b` | yes | checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.00 | 52.3 s | 
| `contradictory-requirements` | `—` | no | schema_valid 0.00 | 0.0 s | 
| `explicit-rules-acceptance` | `—` | no | schema_valid 0.00 | 0.0 s | 
| `missing-roles-data-rules` | `—` | no | schema_valid 0.00 | 0.0 s | 
| `mixed-supported-unsupported` | `qwen2.5:3b` | no | schema_valid 0.00 | 57.0 s | <root>: Value error, the completeness checklist must contain each category exactly once
| `power-apps-deployment` | `—` | no | schema_valid 0.00 | 0.0 s | 
| `unsupported-backend-database` | `—` | no | schema_valid 0.00 | 0.0 s | 

**Totals:** cases 8, checklist_recall 1, citation_validity 1, no_forbidden_terms 1, schema_valid 0.25, term_recall 0
