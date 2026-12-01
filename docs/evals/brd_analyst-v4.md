# Evaluation: brd_analyst.system v4

| Field | Value |
|---|---|
| Prompt hash | `c3bb11ce719c42088f327bb1f0b18e10c058a1bcb9336ac109ebd7de9f27c83b` |
| Model | `qwen2.5:1.5b` (digest `65ec06548149…`) |
| Dataset | `baseline` (`bee1ba5ba2e7…`), 8 cases |
| Created | 2026-12-01T08:44:13+00:00 |

Scores are 0 to 1 (1 = best). Pass thresholds are set per agent part (D-12).

| Case | Schema valid | Scores | Time |
|---|---|---|---|
| `ambiguous-sql` | yes | checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 14.8 s |
| `complete-well-structured` | yes | checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.75 | 16.8 s |
| `contradictory-requirements` | yes | checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 13.2 s |
| `explicit-rules-acceptance` | yes | checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 13.0 s |
| `missing-roles-data-rules` | yes | checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 29.9 s |
| `mixed-supported-unsupported` | yes | checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 22.0 s |
| `power-apps-deployment` | yes | checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 32.9 s |
| `unsupported-backend-database` | yes | checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 13.4 s |

**Totals:** cases 8, checklist_recall 0, citation_validity 1, no_forbidden_terms 1, schema_valid 1, term_recall 0.9688
