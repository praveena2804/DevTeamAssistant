"""Run the eight-case BRD Analyst baseline against the isolated CPU-only Ollama (127.0.0.1:11435).

Preflight: exact model digest, empty /api/ps, free RAM. During: 1 s RAM sampling; the evaluation is
terminated if free RAM falls below the 1,933 MB safeguard. Postflight: digest re-check.
"""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import psutil

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
BASE = "http://127.0.0.1:11435"
TAG = "qwen2.5:1.5b"
DIGEST = "65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b"
RAM_GUARD_MB = 1933.0


def _get(path: str) -> dict:
    with urllib.request.urlopen(BASE + path, timeout=10) as resp:  # loopback only
        return json.load(resp)


def _digest() -> str | None:
    return next((m["digest"] for m in _get("/api/tags")["models"] if m["name"] == TAG), None)


def _free_mb() -> float:
    return psutil.virtual_memory().available / 1048576


pre = _digest()
lines = [
    f"preflight_free_ram_mb={_free_mb():.1f}",
    f"model_tag={TAG}",
    f"model_digest={pre}",
    f"digest_matches={pre == DIGEST}",
    f"loaded_models_before={_get('/api/ps')['models']}",
    f"ollama_version={_get('/api/version')['version']}",
    "route=isolated Ollama 127.0.0.1:11435 OLLAMA_LLM_LIBRARY=cpu_avx2, OLLAMA_VULKAN=false, OLLAMA_IGPU_ENABLE=0",
    f"ram_guard_mb={RAM_GUARD_MB:.0f}",
]
(HERE / "preflight.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
if pre != DIGEST:
    sys.exit("model digest mismatch before inference; not running")

env = os.environ.copy()
env["DEVTEAM_OLLAMA__BASE_URL"] = BASE
command = [sys.executable, "scripts/run_evals.py", "--agent", "brd_analyst", "--dataset", "baseline"]
guard_tripped = False
min_free = _free_mb()
with (
    (HERE / "evaluation.stdout.txt").open("w", encoding="utf-8") as out,
    (HERE / "evaluation.stderr.txt").open("w", encoding="utf-8") as err,
    (HERE / "ram-samples.csv").open("w", newline="", encoding="utf-8") as samples,
):
    proc = subprocess.Popen(command, cwd=REPO, stdout=out, stderr=err, env=env)
    writer = csv.writer(samples)
    writer.writerow(["unix_time", "available_ram_mb"])
    while proc.poll() is None:
        free = _free_mb()
        min_free = min(min_free, free)
        writer.writerow([f"{time.time():.3f}", f"{free:.1f}"])
        samples.flush()
        if free < RAM_GUARD_MB:
            guard_tripped = True
            proc.kill()
            break
        time.sleep(1)
    proc.wait()
    free = _free_mb()
    min_free = min(min_free, free)
    writer.writerow([f"{time.time():.3f}", f"{free:.1f}"])

post = _digest()
(HERE / "evaluation.exit-code.txt").write_text(f"{proc.returncode}\n", encoding="utf-8")
(HERE / "postflight.txt").write_text(
    "\n".join(
        [
            f"post_inference_digest={post}",
            f"digest_matches={post == DIGEST}",
            f"min_sampled_free_ram_mb={min_free:.1f}",
            f"ram_guard_mb={RAM_GUARD_MB:.0f}",
            f"ram_guard_tripped={guard_tripped}",
            f"evaluation_exit_code={proc.returncode}",
        ]
    )
    + "\n",
    encoding="utf-8",
)
sys.exit(proc.returncode)
