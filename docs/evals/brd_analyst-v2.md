# Evaluation: brd_analyst.system v2

| Field | Value |
|---|---|
| Prompt hash | `11db10e7fca6a3a02f85b3908a926fbe17069396b35a153d93d582e384e8e28b` |
| Model | `qwen2.5:3b` (digest `357c53fb659c…`) |
| Dataset | `baseline` (`bee1ba5ba2e7…`), 8 cases |
| Created | 2026-12-01T07:58:46+00:00 |

Scores are 0 to 1 (1 = best). Pass thresholds are set per agent part (D-12).

| Case | Schema valid | Scores | Time |
|---|---|---|---|
| `ambiguous-sql` | yes | checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 29.8 s |
| `complete-well-structured` | yes | checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.75 | 41.9 s |
| `contradictory-requirements` | yes | checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 15.4 s |
| `explicit-rules-acceptance` | yes | checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 30.6 s |
| `missing-roles-data-rules` | yes | checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 22.8 s |
| `mixed-supported-unsupported` | yes | checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 1.00 | 35.1 s |
| `power-apps-deployment` | yes | checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.67 | 45.9 s |
| `unsupported-backend-database` | yes | checklist_recall 0.00, citation_validity 1.00, no_forbidden_terms 1.00, schema_valid 1.00, term_recall 0.67 | 31.2 s |

**Totals:** cases 8, checklist_recall 0, citation_validity 1, no_forbidden_terms 1, schema_valid 1, term_recall 0.8854
