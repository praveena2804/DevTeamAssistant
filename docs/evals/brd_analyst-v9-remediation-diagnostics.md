# BRD Analyst v9 bounded remediation diagnostics

Date: 2026-12-02. G-H remains pending. This record covers only the two previously malformed cases; no eight-case baseline was run.

## Fixed evaluation inputs

- Prompt: `brd_analyst.system` v9; runtime prompt hash `c98f1d4409bfbfc3592ffbf412f0d4d72457f743fe8a3c3162582661d4ef8000`.
- Schema: `AnalysisDraft` v2; SHA-256 `b1c11e0ce798ebfcd6d67d9540e1645e1b3d02ee4d83415e3bcabfc29a738b3d`.
- Model: `qwen2.5:1.5b`; digest `65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b`.
- Budget: BRD Analyst max output 2048, max input 3072, context 5120. No prompt, schema, dataset, expected-label, score definition, or threshold changes were made.
- Case input and expected-label file hashes were verified against byte-identical copies of the original v9 files. Dataset/expectation hashes below are those produced by the evaluation loader for each isolated case.

| Case | Dataset file SHA-256 | Expected-label file SHA-256 | Evaluation dataset hash | Evaluation expectation hash |
|---|---|---|---|---|
| `complete-well-structured` | `916df6df952f4d4479afab979deba86819a6acc55ddd78f605256a3e7acdc9f2` | `8b87aeaefaf835202f59299d48bd0dff5ed89824c33ecdb84f60df5a96e7e23c` | `422597bad32bb1000f2a645c8396926c6697c1af5c6ba36868404f82293201b7` | `cce0380b060a9a4fe48f2fd08bb838afbb242a4e4ed68393f8d0ead9cdfb350a` |
| `mixed-supported-unsupported` | `99b6cd8e16fb52baabda7a926f83f50e717cb1cf7d5b977fa5e954b713bb2f3` | `e4c98c9167a3eaa67dd1c69fa5d53de40fe1508123ed06f21bbfe02d36c133e` | `c52d408cebfd928bf9d283b4efbdcf15a43662f422488bfa1d45a670c1b57843` | `92143760d9782c7f84c2e9126d8c90a3985f5509d6c90818518a3362bbe61b37` |

## Targeted reruns

| Case | Result | Output tokens | Runtime | Metrics | RAM and route |
|---|---|---:|---:|---|---|
| `complete-well-structured` | Timed out; no response to validate. Recorded `model.timeout`, `outcome=error`; validity not established. | 0 recorded by the model-call record; partial generation tokens were not persisted | 120.375 s | No scorecard returned | Call-start free RAM 4001 MB. At the run, Ollama showed the model loaded at 5120 context and 100% CPU. The bounded monitor summary was not recoverable, so this case has no trustworthy peak measurement. Route rule `agent`, recovery `none`. |
| `mixed-supported-unsupported` | Valid JSON | 1058 | 64.203 s | schema validity 1.00; citation validity 1.00; term recall 1.00; no forbidden terms 1.00; checklist recall 1.00; checklist precision 0.6154 | Free RAM 4112 MB at start, 2691 MB minimum (1421 MB observed available-memory drop); model-call free RAM 4202 MB. CPU-only Ollama route, rule `agent`, recovery `none`. Process RSS probe did not capture the model runner, so the available-memory delta is the measured resource figure. |

Both outputs retain the exact model digest and prompt hash above. The mixed case's 64.203 s runtime exceeds the approved 35 s cap. The completed case's timeout also fails runtime and provides no valid score. The five-minute per-case diagnostic bound was not exceeded; no third case or full baseline was run.

## Resource qualification and local runtime options

The measured 1421 MB available-memory drop at context 5120 replaces the prior 1208 MB estimate in `config/models.yaml`. With the unchanged 512 MB margin, the required free RAM is now 1933 MB. The mixed-case measured minimum was 2691 MB, above that guard. The complete-case run has no recoverable peak summary, so resource evidence for that invocation is limited to its recorded 4001 MB call-start free RAM and the observed CPU route. The configuration remains subject to the approved safeguard; no margin was reduced.

Ollama 0.40.19 is the only installed local runtime found with this exact model digest. It ran on the 10-core/12-thread Intel CPU host (16 GB RAM); no GPU was detected. The mixed case measured 64.203 s and the other case hit the configured 120 s model timeout. `llama.cpp` supports CPU and accelerated backends as a free/open-source option, but it is not installed here and no same-digest model artifact was verified for it; it therefore is not an available exact-digest alternative in this environment. No paid service or external API was used.

## Gate status

The offline tests passed before the targeted runs: 35 tests across the budget, evaluation, and BRD Analyst suites; 21 Ollama provider tests. The targeted results do not meet the 35 s runtime requirement, and one case timed out without a valid answer. G-H is not passed. Parts I/J remain unstarted. A full eight-case baseline requires separate owner approval.
