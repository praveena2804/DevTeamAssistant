"""Diagnostic: replay one eval case with the exact gateway request body, stream the raw output.

usage: uv run python diag_case.py <case_id> <prompt_version> <out_dir> [num_predict]
"""

from __future__ import annotations

import json
import sys
import time
import urllib.request
from pathlib import Path

from devteam_core.config import load_settings
from devteam_core.contracts import CONTRACT_MODELS
from devteam_core.contracts.llm import ChatMessage, ChatRole, ModelParams, ModelRequest, Trust
from devteam_core.contracts.statuses import AgentRole
from devteam_core.ids import new_id
from devteam_core.paths import find_repo_root
from devteam_harness.guardrails.input import InputGuard
from devteam_harness.llm_gateway.providers.ollama import build_chat_body
from devteam_harness.prompts.files import build_file_registries
from devteam_orchestration.runtime import build_runtime  # noqa: F401  (import check only)

case_id, version, out_dir = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3])
num_predict = int(sys.argv[4]) if len(sys.argv) > 4 else 2304
extra = json.loads(sys.argv[5]) if len(sys.argv) > 5 else {}
tag = sys.argv[6] if len(sys.argv) > 6 else "base"
root = find_repo_root()
prompts, _ = build_file_registries(root / "config")
template = prompts.get("brd_analyst.system", version)
case = json.loads((root / "evals/datasets/brd_analyst/baseline" / f"{case_id}.json").read_text("utf-8"))
settings = load_settings()
from devteam_harness.guardrails import load_guardrails  # noqa: E402

guard = InputGuard(load_guardrails(root / "config").input)
data, _ = guard.wrap_untrusted(case["data"], case["data_label"])
request = ModelRequest(
    request_id=new_id("mrq"),
    role=AgentRole.BRD_ANALYST,
    operation_id=case["operation_id"],
    slot=case["slot"],
    messages=(ChatMessage(role=ChatRole.SYSTEM, content=template.text, trust=Trust.TRUSTED), data),
    output_schema="AnalysisDraft",
    params=ModelParams(max_output_tokens=2304, context_window=5632, num_threads=10, temperature=0.0, seed=7),
    prompt_id="brd_analyst.system",
    prompt_version=version,
    prompt_hash=template.sha256,
)
schema = CONTRACT_MODELS["AnalysisDraft"].model_json_schema(mode="validation")
body = build_chat_body(request, "qwen2.5:1.5b", keep_alive="1m", schema=schema)
body["stream"] = True
body["options"]["num_predict"] = num_predict  # diagnostic only
body["options"].update(extra)
out_dir.mkdir(parents=True, exist_ok=True)
(out_dir / f"{case_id}.v{version}.{tag}.request.json").write_text(json.dumps(body, indent=1), "utf-8")
req = urllib.request.Request(
    "http://127.0.0.1:11435/api/chat",
    data=json.dumps(body).encode(),
    headers={"Content-Type": "application/json"},
)
start = time.monotonic()
text, final = [], {}
with urllib.request.urlopen(req, timeout=600) as resp:
    for line in resp:
        chunk = json.loads(line)
        text.append(chunk.get("message", {}).get("content", ""))
        if chunk.get("done"):
            final = chunk
elapsed = time.monotonic() - start
raw = "".join(text)
(out_dir / f"{case_id}.v{version}.{tag}.raw.txt").write_text(raw, "utf-8")
summary = {
    k: final.get(k)
    for k in ("eval_count", "prompt_eval_count", "done_reason", "eval_duration", "total_duration")
}
summary["options"] = extra
summary["elapsed_s"] = round(elapsed, 1)
summary["lines"] = raw.count("\n") + 1
summary["chars"] = len(raw)
try:
    parsed = CONTRACT_MODELS["AnalysisDraft"].model_validate_json(raw)
    summary["valid"] = True
    from devteam_harness.evaluation import Expected, score

    exp = Expected.model_validate_json(
        (root / "evals/expected/brd_analyst/baseline" / f"{case_id}.json").read_text("utf-8")
    )
    summary["scores"] = score(json.loads(raw), raw, exp)
    summary["checklist_found"] = [k for k, v in parsed.model_dump()["checklist"].items() if v["found"]]
except Exception as exc:
    summary["valid"] = False
    summary["error"] = str(exc)[:300]
print(json.dumps(summary, indent=1))
