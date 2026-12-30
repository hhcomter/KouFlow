#!/usr/bin/env python3
"""Single offline entry point for all deterministic KouFlow test suites."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITES = (
    "kou-flow/scripts/kou_selftest.py",
    "kou-flow/scripts/selftest.py",
    "kou-flow/scripts/ios_selftest.py",
    "kou-flow/scripts/guard_selftest.py",
    "kou-flow/scripts/update_selftest.py",
    "kou-flow/scripts/session_selftest.py",
    "kou-flow/scripts/crypto_selftest.py",
    "kou-flow/scripts/chain_selftest.py",
    "scripts/benchmark_selftest.py",
    "scripts/distill_pilot.py",
    "scripts/lean_pilot.py"
)

def main():
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    for rel in SUITES:
        path = ROOT / rel
        if not path.is_file():
            print("BLOCKED: required suite missing: " + rel, file=sys.stderr)
            return 2
        print("\n=== " + rel + " ===", flush=True)
        result = subprocess.run([sys.executable, str(path)], cwd=ROOT, env=env)
        if result.returncode:
            print("FAIL: " + rel, file=sys.stderr)
            return 1
    print(f"PASS: {len(SUITES)} deterministic suites; live AI behavior and device tests are separate.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
