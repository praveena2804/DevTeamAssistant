# BRD Analyst local runtime remediation proposal

> **Superseded runtime decision:** AP-029 (2026-12-03) replaces the 35-second CPU-only case ceiling with 150 seconds. The 1,933 MB free-RAM safeguard and all quality thresholds remain unchanged. The proposal below is historical investigation evidence.

Date: 2026-12-03. Status: proposal only; implementation and further inference are not authorized until the owner approves this proposal.

## Recommendation

Keep Ollama 0.40.19 and the installed `qwen2.5:1.5b` model, and enable its already detected Intel Iris Xe Vulkan device for the isolated Ollama server process with `OLLAMA_IGPU_ENABLE=1`. Keep Vulkan enabled. This retains the Ollama model tag and exact manifest digest `65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b`; it requires no model conversion, inference-service dependency, repository code, prompt/schema/data change, or evaluation-threshold change.

The platform's prior GPU qualification used a separate loopback Ollama server with cloud access disabled. Ollama's startup log identified the Intel Iris Xe Vulkan device, and its runner log confirmed `offloaded 29/29 layers to GPU` with a 934.69 MiB model buffer. The cold request was stopped when available system RAM fell from 3,498 MB to 1,799 MB, below the unchanged 1,933 MB safeguard. The isolated server was stopped; no output was returned and no warm measurement was made.

## Why not switch runtime

Ollama already uses an upstream `llama-server` runner for GGUF models. A standalone `llama.cpp` CPU switch would use the same backend family and has no measured reason to outperform this installation. A direct llama.cpp Vulkan server could use a GGUF artifact, but it is not installed or qualified here, and the platform's provider/model identity uses Ollama's manifest digest. A direct-server path would need a new provider and an auditable mapping from the GGUF blob to the existing manifest digest; that adds changes without evidence it improves performance over Ollama's working Vulkan offload. Upstream Ollama source documents the GGUF llama-server runner and its manifest/runner metadata: [Ollama GGUF runner](https://github.com/ollama/ollama/blob/main/llm/server.go), [Ollama manifest handling](https://github.com/ollama/ollama/blob/main/manifest/manifest.go).

Ollama's runner source confirms integrated GPUs are excluded unless explicitly admitted; official GPU documentation covers Windows Vulkan support: [integrated GPU selection](https://github.com/ollama/ollama/blob/main/discover/runner.go), [GPU support](https://github.com/ollama/ollama/blob/main/docs/gpu.mdx). This is the smallest candidate because the model, route API, and provider stay unchanged.

## Performance and resource bounds

- The earlier three-run benchmark for the exact model digest measured median decoding at 23.34 tokens/second on CPU (context 4096). The 1,058-token targeted answer would need at least 30.23 output tokens/second to fit in 35 seconds, even before prompt processing. This makes CPU-only execution a poor fit; this estimate is not a GPU performance result.
- The prior authorized Vulkan attempt reached GPU loading but returned no generation metrics: no prompt-token count, output-token count, cold completion time, warm completion time, or throughput was recorded.
- The observed available-memory drop during Vulkan model load was 1,699 MB. To keep at least 1,933 MB free throughout a comparable load, preflight should be at least 3,632 MB (1,933 + 1,699); this is an empirical planning floor, not a change to the safeguard. Use a small additional operational buffer above it. A later read-only inventory showed 7,955 MB available, but that is a point-in-time observation, not qualification evidence.
- The device is an integrated GPU sharing system RAM. The earlier run's GPU memory estimate (1,213 MiB for model/context/compute) and host RSS peak (1,843.5 MB) must be remeasured in any authorized rerun.

## Exact proposed scope

| Area | Proposed change |
|---|---|
| Runtime process only | Set `OLLAMA_IGPU_ENABLE=1` and keep `OLLAMA_VULKAN=1` on a separate loopback Ollama server. Keep cloud disabled for that process. Do not persist the environment variable at user/system scope. |
| Repository files | None. Do not change `config/models.yaml`, budgets, provider code, prompt, schema, dataset, expected labels, score definitions, thresholds, or approved model digest. |
| Dependencies | None. Do not install runtimes, drivers, packages, or use external services. |
| Offline unit tests | None required for a process-only environment setting; no source code changes are proposed. Confirm isolated server exits and original Ollama remains unaffected. |

## Validation sequence after approval

1. Recheck exact model digest and available memory; require at least 3,632 MB free before load and preserve the existing 1,933 MB minimum throughout. Stop immediately on a breach.
2. Start the isolated server with only the approved process environment. Confirm logs identify `Intel(R) Iris(R) Xe Graphics`, Vulkan, and model-layer offload; verify the loaded tag still has the exact digest. Stop if the route is CPU-only, unstable, or the digest differs.
3. Run one fixed non-scored performance qualification using the already approved workload protocol. Record cold and warm wall time, load/prompt/decode durations, prompt/output tokens, decode and end-to-end throughput, available-RAM minimum, process RSS, GPU allocation, route, and digest. Do not print or retain generated content.
4. If qualification completes safely, perform only the previously authorized two targeted scored cases with unchanged v9 inputs and expectations. Record validity and every approved metric. Do not run the full eight-case baseline until the owner separately approves it.
5. Update the runtime report and trackers with actual outcomes. G-H passes only if all approved acceptance criteria pass and the owner explicitly approves the gate. Parts I/J remain blocked until then.

## Risks and decision

The Intel iGPU may be unstable or slower for this model, and it consumes shared host RAM. The prior attempt demonstrates GPU offload but failed the RAM safeguard before a response; therefore performance and stability remain unknown. The proposed higher preflight is only a qualification condition and does not alter the approved guard or the 35-second cap.

**Owner decision required:** approve or reject this process-only Ollama iGPU remediation and its validation sequence. No implementation or further inference has been performed for this proposal.
