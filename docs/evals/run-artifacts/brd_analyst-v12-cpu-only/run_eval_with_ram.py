"""Run the local baseline evaluation while sampling available system RAM."""

from __future__ import annotations

import csv
import os
import subprocess
import sys
import time
from pathlib import Path

import psutil

HERE = Path(__file__).resolve().parent
stdout_path = HERE / "evaluation.stdout.txt"
stderr_path = HERE / "evaluation.stderr.txt"
ram_path = HERE / "ram-samples.csv"
command = [sys.executable, "scripts/run_evals.py", "--agent", "brd_analyst", "--dataset", "baseline"]

with stdout_path.open("w", encoding="utf-8") as stdout, stderr_path.open("w", encoding="utf-8") as stderr:
    process = subprocess.Popen(
        command, cwd=HERE.parents[3], stdout=stdout, stderr=stderr, env=os.environ.copy()
    )
    with ram_path.open("w", newline="", encoding="utf-8") as samples:
        writer = csv.writer(samples)
        writer.writerow(["unix_time", "available_ram_mb"])
        while process.poll() is None:
            writer.writerow([f"{time.time():.3f}", f"{psutil.virtual_memory().available / 1048576:.1f}"])
            samples.flush()
            time.sleep(1)
        writer.writerow([f"{time.time():.3f}", f"{psutil.virtual_memory().available / 1048576:.1f}"])

(HERE / "evaluation.exit-code.txt").write_text(f"{process.returncode}\n", encoding="utf-8")
sys.exit(process.returncode)
