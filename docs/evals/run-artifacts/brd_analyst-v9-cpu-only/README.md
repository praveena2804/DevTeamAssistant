# Part H v9 CPU-only run logs

These logs correspond to the complete eight-case run recorded in `../../brd_analyst-v9.md` and `../../../../evals/reports/brd_analyst-v9.json`.

- Ollama server: version 0.40.19, isolated loopback port 11435, `OLLAMA_LLM_LIBRARY=cpu_avx2`, `OLLAMA_VULKAN=0`, `OLLAMA_IGPU_ENABLE=0`, `OLLAMA_NO_CLOUD=1`.
- Model: `qwen2.5:1.5b`, digest `65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b`.
- Route evidence: server log `inference compute id=cpu`; API route trace reports runner `llamacpp`, context 5120 and `size_vram=0`.
- RAM trace sampled system free physical RAM every approximately two seconds. Minimum observed free RAM was 4,948.1 MB; the 1,933 MB floor was not breached.
- `eval.stdout.txt` and `eval.stderr.txt` contain evaluator logs. `ollama.stdout.txt` and `ollama.stderr.txt` contain server/runner logs. `route-trace.jsonl` contains `/api/ps` snapshots; `resource-trace.csv` contains RAM samples.
- Logs contain runtime metadata and token counts, not saved prompts or generated answer bodies.

The isolated server was stopped after post-run digest verification. These files are the complete logs from the single authorized baseline.
