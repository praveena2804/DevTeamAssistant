# Evaluation: brd_analyst.system v7

| Field | Value |
|---|---|
| Prompt hash | `1673f3336a3b004ae8d0107b23c8f74b6d72acd27b2bf19d8e6c530159cd45cb` |
| Model | `qwen2.5:1.5b` (digest `65ec06548149…`) |
| Dataset | `baseline` (`db59bc4edfc3…`), 8 cases |
| Created | 2026-12-01T11:51:27+00:00 |

Scores are 0 to 1 (1 = best). Pass thresholds are set per agent part (D-12).

| Case | Model | Schema valid | Scores | Time | Validation details |
|---|---|---|---|---|---|
| `ambiguous-sql` | `qwen2.5:1.5b` | yes | checklist_precision 0.00, checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.00 | 27.2 s | 
| `complete-well-structured` | `qwen2.5:1.5b` | yes | checklist_precision 0.62, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.00 | 31.5 s | 
| `contradictory-requirements` | `qwen2.5:1.5b` | yes | checklist_precision 0.38, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.00 | 30.3 s | 
| `explicit-rules-acceptance` | `qwen2.5:1.5b` | yes | checklist_precision 0.46, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.00 | 29.6 s | 
| `missing-roles-data-rules` | `qwen2.5:1.5b` | yes | checklist_precision 0.46, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.00 | 29.6 s | 
| `mixed-supported-unsupported` | `qwen2.5:1.5b` | yes | checklist_precision 0.62, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.00 | 30.4 s | 
| `power-apps-deployment` | `qwen2.5:1.5b` | yes | checklist_precision 1.00, checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.00 | 25.9 s | 
| `unsupported-backend-database` | `qwen2.5:1.5b` | yes | checklist_precision 1.00, checklist_recall 0.33, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.00 | 26.4 s | 

**Totals:** cases 8, checklist_precision 0.5673, checklist_recall 0.6667, citation_validity 1, no_forbidden_terms 1, schema_valid 1, term_recall 0
