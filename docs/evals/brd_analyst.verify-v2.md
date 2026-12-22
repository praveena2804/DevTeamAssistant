# Evaluation: brd_analyst.verify v2

| Field | Value |
|---|---|
| Prompt hash | `6f41785baf14ef0d0f011fb1b957f27175a67a10caa79fba1b4c4b630d9cb019` |
| Model | `qwen2.5:1.5b` (digest `65ec06548149…`) |
| Dataset | `verify` (`bf90288145bb…`), 40 cases |
| Expected labels SHA-256 | `1b59a9107d0ebea1117796e3d536572568d126aad7ce6c5717784ab1f53fe602` |
| Created | 2026-12-22T05:39:01+00:00 |

Scores are 0 to 1 (1 = best). Pass thresholds are set per agent part (D-12).

| Case | Model | Schema valid | Scores | Time | Validation details |
|---|---|---|---|---|---|
| `auth-and-hosting-1` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.2 s | 
| `auth-and-hosting-2` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.1 s | 
| `auth-and-hosting-3` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00 | 4.8 s | 
| `common-stack-1` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.3 s | 
| `common-stack-2` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.2 s | 
| `common-stack-3` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.3 s | 
| `external-systems-1` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.5 s | 
| `external-systems-2` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.4 s | 
| `external-systems-3` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00 | 4.9 s | 
| `generic-database-wording-1` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.2 s | 
| `generic-database-wording-2` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00 | 4.9 s | 
| `held-atlas-hr-system` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.5 s | 
| `held-bronze-loyalty-tier` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00 | 4.6 s | 
| `held-data-retention-policy` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00 | 4.8 s | 
| `held-firebase` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.5 s | 
| `held-go` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.4 s | 
| `held-grace-period` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00 | 4.7 s | 
| `held-kubernetes` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.3 s | 
| `held-mongodb` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.4 s | 
| `held-okta` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.3 s | 
| `held-oracle-database` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.3 s | 
| `held-orion-9-refund-clause` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00 | 4.7 s | 
| `held-permit-application-form` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00 | 5.1 s | 
| `held-salesforce` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.6 s | 
| `held-sendgrid` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.4 s | 
| `held-shift-roster` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00 | 4.6 s | 
| `held-vue-3` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.4 s | 
| `held-warehouse-supervisor` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00 | 4.8 s | 
| `held-weekend-surcharge` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00 | 4.9 s | 
| `low-code-and-language-1` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.4 s | 
| `low-code-and-language-2` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.5 s | 
| `low-code-and-language-3` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.3 s | 
| `own-data-as-integration-1` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00 | 4.8 s | 
| `own-data-as-integration-2` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.3 s | 
| `rule-as-tech-1` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00 | 5.0 s | 
| `rule-as-tech-2` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00 | 5.0 s | 
| `rule-as-tech-3` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.4 s | 
| `unusual-stack-1` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.4 s | 
| `unusual-stack-2` | `qwen2.5:1.5b` | yes | schema_valid 1.00, technology_kept 1.00 | 5.4 s | 
| `unusual-stack-3` | `qwen2.5:1.5b` | yes | non_technology_flagged 1.00, schema_valid 1.00 | 5.0 s | 

**Totals:** cases 40, non_technology_flagged 1, schema_valid 1, technology_kept 1
