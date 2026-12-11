# BRD Analyst v12: CPU-only eight-case evaluation (2026-12-11)

Isolated Ollama 0.40.21 server on `127.0.0.1:11435` (server PID in `ollama-server.pid.txt`):
`OLLAMA_LLM_LIBRARY=cpu_avx2`, `OLLAMA_VULKAN=false`, `OLLAMA_IGPU_ENABLE=0`, `OLLAMA_NO_CLOUD=true`,
`OLLAMA_NUM_PARALLEL=1`, `OLLAMA_MAX_LOADED_MODELS=1`. The server log shows one compute device
(`id=cpu library=cpu`), `total_vram="0 B"`, no GPU/Vulkan offload lines, and every one of the 42 runner
loads in this session used `n_threads = 10` (`n_threads_batch = 10`).

Model `qwen2.5:1.5b`, digest `65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b`, checked
before and after every attempt (`preflight.txt`, `postflight.txt`). Prompt `brd_analyst.system` v12, body
SHA-256 `4f9c338ef65109eec21230e11291b0ed2b7d2585071dd8f2c947f97b790afde4` (matches `config/prompts.yaml`).
Budget profile `brd_analyst`: output 2,304, input 3,072, context 5,632 (unchanged). RAM sampled every
second by `run_eval_with_ram.py`, which kills the evaluation if free RAM falls below 1,933 MB.

| Attempt | Change | Outcome | Min free RAM |
|---|---|---|---|
| `attempt-1-pin-mismatch` | none (previous session) | Did not start: agent pinned prompt v11 while v12 was active (`RuntimeConfigError`). Fixed by pinning v12 in `agents/brd_analyst/.../spec.py`. | n/a |
| `attempt-2` | v12 pin | schema 0.875 (complete-well-structured timed out at 151.2 s), checklist recall 0.5714 | 2,945.2 MB |
| `diagnostics/` | single-case replays | Uncapped replay of complete-well-structured: 4,096 tokens, `done_reason=length`, 767 pretty-printed lines, the same `Member` role record repeated dozens of times (greedy repetition loop). `frequency_penalty=0.3`: 1,449 tokens, 102.5 s, valid. | n/a |
| `attempt-3-frequency-penalty` | `frequency_penalty: 0.3` | Cases 1-4 valid (≤115.1 s); cases 5-8 refused before any model call (`model.exhausted`): three consecutive successful calls over `slow_after_s: 75` opened the circuit breaker. | 3,979.8 MB |
| `attempt-4-final` | `slow_after_s: 135` (90% of the 150 s cap) | **All approved D-12 minimums met** (see `attempt-4-final/scorecard.md`) | 3,883.8 MB |

Final (attempt 4) per-case runtimes: 42.2, 104.3, 95.8, 74.6, 87.1, 80.8, 40.0, 43.9 s (max 104.3 s ≤ 150 s).
Totals: schema_valid 1.00, citation_validity 1.00, no_forbidden_terms 1.00, term_recall 1.00,
checklist_recall 0.75 (≥ 0.70 retained by the owner), checklist_precision 0.7035.
`scripts/check_eval_gate.py`: `PASS brd_analyst.system v12`.

`ollama-server.stderr.txt` / `ollama-server.stdout.txt` cover the whole server session (all attempts and
diagnostics); `attempt-*/server-log-start-line.txt` gives each attempt's starting line in the stdout log.
