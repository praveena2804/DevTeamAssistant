# Evaluation: head.system v3

| Field | Value |
|---|---|
| Prompt hash | `e6158288deb6f09cc0049c03d8eb7026af72f526ed7d9ef77d418c4e3b33155d` |
| Model | `qwen2.5:3b` (digest `357c53fb659c…`) |
| Dataset | `plan` (`a7021391ebd7…`), 8 cases |
| Expected labels SHA-256 | `bae9bd804e5b849aa0c6b11b20ba81904c0a1dea5d263a99dd1d28c5d62aacab` |
| Created | 2026-12-14T05:33:24+00:00 |

Scores are 0 to 1 (1 = best). Pass thresholds are set per agent part (D-12).

| Case | Model | Schema valid | Scores | Time | Validation details |
|---|---|---|---|---|---|
| `four-digit-keys` | `qwen2.5:1.5b` | yes | agent_coverage 1.00, key_coverage 1.00, plan_accepted 1.00, schema_valid 1.00 | 29.8 s | 
| `gaps-after-exclusions` | `qwen2.5:3b` | yes | agent_coverage 1.00, key_coverage 1.00, plan_accepted 1.00, schema_valid 1.00 | 42.5 s | 
| `library-functional` | `qwen2.5:3b` | yes | agent_coverage 1.00, key_coverage 1.00, plan_accepted 1.00, schema_valid 1.00 | 38.2 s | 
| `library-with-rules` | `qwen2.5:3b` | yes | agent_coverage 1.00, key_coverage 1.00, plan_accepted 1.00, schema_valid 1.00 | 38.5 s | 
| `one-requirement` | `qwen2.5:3b` | yes | agent_coverage 1.00, key_coverage 1.00, plan_accepted 1.00, schema_valid 1.00 | 32.4 s | 
| `twelve-keys` | `qwen2.5:3b` | yes | agent_coverage 1.00, key_coverage 1.00, plan_accepted 1.00, schema_valid 1.00 | 37.5 s | 
| `twenty-keys` | `qwen2.5:3b` | yes | agent_coverage 1.00, key_coverage 1.00, plan_accepted 1.00, schema_valid 1.00 | 46.5 s | 
| `with-non-functional` | `qwen2.5:3b` | yes | agent_coverage 0.20, key_coverage 1.00, plan_accepted 0.00, schema_valid 1.00 | 28.9 s | 

**Totals:** agent_coverage 0.9, cases 8, key_coverage 1, plan_accepted 0.875, schema_valid 1
