# Evaluation: brd_analyst.system v9

| Field | Value |
|---|---|
| Prompt hash | `c98f1d4409bfbfc3592ffbf412f0d4d72457f743fe8a3c3162582661d4ef8000` |
| Model | `qwen2.5:1.5b` (digest `65ec06548149…`) |
| Dataset | `baseline` (`db59bc4edfc3…`), 8 cases |
| Expected labels SHA-256 | `8b7c296a89a015174b52bb1136f9790542d5e2330006e7839a47f7a92cfac338` |
| Created | 2026-12-02T08:12:47+00:00 |

Scores are 0 to 1 (1 = best). Pass thresholds are set per agent part (D-12).

| Case | Model | Schema valid | Scores | Time | Validation details |
|---|---|---|---|---|---|
| `ambiguous-sql` | `qwen2.5:1.5b` | yes | checklist_precision 0.23, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 38.2 s | 
| `complete-well-structured` | `qwen2.5:1.5b` | no | schema_valid 0.00 | 70.5 s | not valid JSON (line 198)
| `contradictory-requirements` | `qwen2.5:1.5b` | yes | checklist_precision 0.38, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 65.3 s | 
| `explicit-rules-acceptance` | `qwen2.5:1.5b` | yes | checklist_precision 0.46, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 62.2 s | 
| `missing-roles-data-rules` | `qwen2.5:1.5b` | yes | checklist_precision 0.46, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 57.2 s | 
| `mixed-supported-unsupported` | `qwen2.5:1.5b` | no | schema_valid 0.00 | 2073.5 s | not valid JSON (line 193)
| `power-apps-deployment` | `qwen2.5:1.5b` | yes | checklist_precision 0.54, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 73.3 s | 
| `unsupported-backend-database` | `qwen2.5:1.5b` | yes | checklist_precision 0.46, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 59.2 s | 

**Totals:** cases 8, checklist_precision 0.4231, checklist_recall 1, citation_validity 1, no_forbidden_terms 1, schema_valid 0.75, term_recall 1
