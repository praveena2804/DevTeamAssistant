# Evaluation: brd_analyst.system v3

| Field | Value |
|---|---|
| Prompt hash | `28f32c1811baed3e5a9051239a8b37f19194fac7118e20c0125f1d8d27b4b393` |
| Model | `qwen2.5:3b` (digest `357c53fb659c…`) |
| Dataset | `baseline` (`bee1ba5ba2e7…`), 8 cases |
| Created | 2026-12-01T08:04:12+00:00 |

Scores are 0 to 1 (1 = best). Pass thresholds are set per agent part (D-12).

| Case | Schema valid | Scores | Time |
|---|---|---|---|
| `ambiguous-sql` | yes | checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.00 | 44.8 s |
| `complete-well-structured` | yes | checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.00 | 44.9 s |
| `contradictory-requirements` | yes | checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 18.1 s |
| `explicit-rules-acceptance` | yes | checklist_recall 1.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.00 | 50.5 s |
| `missing-roles-data-rules` | no | schema_valid 0.00 | 0.0 s |
| `mixed-supported-unsupported` | no | schema_valid 0.00 | 0.0 s |
| `power-apps-deployment` | no | schema_valid 0.00 | 0.0 s |
| `unsupported-backend-database` | yes | checklist_recall 0.50, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.00 | 41.8 s |

**Totals:** cases 8, checklist_recall 0.7, citation_validity 1, no_forbidden_terms 1, schema_valid 0.625, term_recall 0.2
