# Evaluation: brd_analyst.verify v1

| Field | Value |
|---|---|
| Prompt hash | `ea4f2f20b31c84b4d097c368c39ec07c1d46ea7282ebcd9a127e183263f3d037` |
| Model | `qwen2.5:1.5b` (digest `65ec06548149…`) |
| Dataset | `verify` (`79a4004b1ccf…`), 8 cases |
| Expected labels SHA-256 | `2d5eea971371fd3de2b6da1def014800131a10edcfa5bf292bfc37f82147c9ac` |
| Created | 2026-12-22T05:15:51+00:00 |

Scores are 0 to 1 (1 = best). Pass thresholds are set per agent part (D-12).

| Case | Model | Schema valid | Scores | Time | Validation details |
|---|---|---|---|---|---|
| `auth-and-hosting` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00, technology_kept 1.00 | 10.2 s | 
| `common-stack` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 8.0 s | 
| `external-systems` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00, technology_kept 0.00 | 10.5 s | 
| `generic-database-wording` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00, technology_kept 1.00 | 8.3 s | 
| `low-code-and-language` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 0.33 | 10.2 s | 
| `own-data-as-integration` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00, technology_kept 1.00 | 8.4 s | 
| `rule-as-tech` | `qwen2.5:1.5b` | yes | non_technology_flagged 0.50, schema_valid 1.00, technology_kept 1.00 | 10.5 s | 
| `unusual-stack` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00, technology_kept 0.50 | 9.7 s | 

**Totals:** cases 8, non_technology_flagged 0.9167, schema_valid 1, technology_kept 0.7292
