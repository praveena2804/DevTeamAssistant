# Evaluation: brd_analyst.system v9 - CPU-only run

| Field | Value |
|---|---|
| Prompt | `brd_analyst.system` v9 - SHA-256 `c98f1d4409bfbfc3592ffbf412f0d4d72457f743fe8a3c3162582661d4ef8000` |
| Schema | `AnalysisDraft.v2` - SHA-256 `b1c11e0ce798ebfcd6d67d9540e1645e1b3d02ee4d83415e3bcabfc29a738b3d` |
| Model | `qwen2.5:1.5b` - digest `65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b` |
| Dataset | `baseline` - SHA-256 `db59bc4edfc3a18a4cab644e6145b23325e2a8ed2b89c26237d83dcd27dba3f3` - 8 cases |
| Expected labels | SHA-256 `8b7c296a89a015174b52bb1136f9790542d5e2330006e7839a47f7a92cfac338` |
| Evaluation started / completed | 2026-12-03 approx. 16:24-16:33 IST |
| Execution | Local Ollama 0.40.19, `cpu_avx2`, Vulkan disabled, cloud disabled; `/api/ps` showed runner `llamacpp`, context 5120, `size_vram=0`; server startup logged `inference compute id=cpu` |
| Evaluation budget | 2048 output / 3072 input / 5120 context; 150-second per-case cap |
| RAM | 6,539.5 MB free at evaluator start; minimum observed free 4,948.1 MB (265 samples); 1,933 MB safeguard maintained |
| Result | **D-12 gate failed**: 7/8 valid, schema validity 0.875 < 1.00. All eight runtimes were <=150 seconds; other approved quality totals passed. |
| Logs | [`CPU-only run logs`](run-artifacts/brd_analyst-v9-cpu-only/README.md) |
| Scorecard | [`brd_analyst-v9.json`](../../evals/reports/brd_analyst-v9.json) |

Prompt, schema, dataset, expected labels, model digest, scoring definitions and non-runtime thresholds were unchanged for this run. No JSON repair or partial-output acceptance was used. Checklist recall 0.70 remains provisional and is not treated as an approved gate threshold.

| Case | Prompt tokens | Output tokens | Valid | Metrics | Runtime | Validation details |
|---|---:|---:|---|---|---:|---|
| `ambiguous-sql` | 856 | 482 | yes | schema_valid=1.00; citation_validity=1.00; term_recall=1.00; no_forbidden_terms=1.00; checklist_recall=1.00; checklist_precision=0.23 | 39.469 s | - |
| `complete-well-structured` | 918 | 2048 | no | schema_valid=0.00 | 135.172 s | not valid JSON (line 410) |
| `contradictory-requirements` | 848 | 851 | yes | schema_valid=1.00; citation_validity=1.00; term_recall=1.00; no_forbidden_terms=1.00; checklist_recall=1.00; checklist_precision=0.38 | 58.625 s | - |
| `explicit-rules-acceptance` | 856 | 916 | yes | schema_valid=1.00; citation_validity=1.00; term_recall=1.00; no_forbidden_terms=1.00; checklist_recall=1.00; checklist_precision=0.46 | 61.140 s | - |
| `missing-roles-data-rules` | 860 | 930 | yes | schema_valid=1.00; citation_validity=1.00; term_recall=1.00; no_forbidden_terms=1.00; checklist_recall=1.00; checklist_precision=0.46 | 61.890 s | - |
| `mixed-supported-unsupported` | 867 | 980 | yes | schema_valid=1.00; citation_validity=1.00; term_recall=1.00; no_forbidden_terms=1.00; checklist_recall=1.00; checklist_precision=0.62 | 65.141 s | - |
| `power-apps-deployment` | 849 | 903 | yes | schema_valid=1.00; citation_validity=1.00; term_recall=1.00; no_forbidden_terms=1.00; checklist_recall=1.00; checklist_precision=0.54 | 60.093 s | - |
| `unsupported-backend-database` | 851 | 867 | yes | schema_valid=1.00; citation_validity=1.00; term_recall=1.00; no_forbidden_terms=1.00; checklist_recall=1.00; checklist_precision=0.46 | 58.843 s | - |

**Totals:** checklist_precision=0.4505, checklist_recall=1.0000, citation_validity=1.0000, no_forbidden_terms=1.0000, schema_valid=0.8750, term_recall=1.0000, cases=8.0000

The `complete-well-structured` output consumed exactly 2,048 tokens; Ollama logged 121.351 s decode time for those tokens, and the result failed JSON parsing at line 410. This is consistent with output truncation at the configured maximum, but does not authorize changing that approved budget. Its total case runtime was 135.172 s, within the 150-second limit.

The D-12 gate rejects the scorecard for the invalid case and schema validity 0.875. Citation validity, term recall, and no-forbidden-terms are each 1.00. Checklist recall is 1.00 (provisional); checklist precision is reported for diagnostics only. G-H remains pending owner approval; Parts I/J remain unstarted.


## Root-cause review (read-only, 2026-12-03)

The strongest supported cause is saturation of the approved output-token limit. The BRD Analyst profile sets `max_output_tokens=2048`, and the Ollama provider maps that value directly to request option `num_predict`. The same request also includes the registered JSON Schema through Ollama's `format` field; the evaluator validates the returned JSON and does not repair or accept partial output.

For `complete-well-structured`, the captured logs show 918 prompt tokens, exactly 2,048 generated tokens, 121,350.83 ms decode time, and 135.172 seconds total case time. The scorecard reports `not valid JSON (line 410)`. The runner context was 5,120 tokens and the server recorded 2,965 total prompt-plus-generation tokens with `truncated=0`, so there is no evidence of context-window truncation. The retained logs do not include Ollama's completion stop reason or answer body, so they cannot distinguish a length stop from a natural end emitted exactly at token 2,048. The exact token-limit match plus incomplete JSON makes output-budget exhaustion the actionable root cause.

No implementation correction can make this response valid while retaining the same prompt, schema, output budget, input budget, context, model digest, and acceptance criteria. At the measured 16.87 output tokens/second, 256 additional tokens would add about 15.2 seconds (estimated case total about 150.4 seconds); 512 would add about 30.3 seconds (about 165.5 seconds). These are linear estimates, not verified runtimes, and the missing answer body means the number of tokens needed to finish valid JSON is unknown. Increasing output tokens requires a compatible context/budget change and fresh RAM qualification, and may breach the 150-second cap. A concise prompt revision would also change the approved prompt version/hash and requires owner authorization. No further evaluation or configuration change was made.
