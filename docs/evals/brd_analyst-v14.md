# Evaluation: brd_analyst.system v14

| Field | Value |
|---|---|
| Prompt hash | `57af4db1a5d6de608701716782cc3c2acfc8dcbd79812d429bd400fd1766db0a` |
| Model | `qwen2.5:1.5b` (digest `65ec06548149…`) |
| Dataset | `baseline` (`db59bc4edfc3…`), 8 cases |
| Expected labels SHA-256 | `8b7c296a89a015174b52bb1136f9790542d5e2330006e7839a47f7a92cfac338` |
| Created | 2026-12-14T11:54:16+00:00 |

Scores are 0 to 1 (1 = best). Pass thresholds are set per agent part (D-12).

| Case | Model | Schema valid | Scores | Time | Validation details |
|---|---|---|---|---|---|
| `ambiguous-sql` | `qwen2.5:1.5b` | yes | checklist_precision 0.00, checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 40.8 s | 
| `complete-well-structured` | `—` | no | schema_valid 0.00 | 150.5 s | 
| `contradictory-requirements` | `qwen2.5:1.5b` | yes | checklist_precision 0.50, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 81.4 s | 
| `explicit-rules-acceptance` | `qwen2.5:1.5b` | yes | checklist_precision 0.46, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 73.3 s | 
| `missing-roles-data-rules` | `qwen2.5:1.5b` | yes | checklist_precision 0.46, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 76.0 s | 
| `mixed-supported-unsupported` | `qwen2.5:1.5b` | yes | checklist_precision 0.62, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 92.0 s | 
| `power-apps-deployment` | `qwen2.5:1.5b` | yes | checklist_precision 1.00, checklist_recall 0.29, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 64.5 s | 
| `unsupported-backend-database` | `qwen2.5:1.5b` | yes | checklist_precision 0.46, checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 63.0 s | 

**Totals:** cases 8, checklist_precision 0.5, checklist_recall 0.7551, citation_validity 1, no_forbidden_terms 1, schema_valid 0.875, term_recall 1
