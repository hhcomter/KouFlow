#!/usr/bin/env python3
"""Maintainer-only release builder; run in isolated candidate, not installed skill."""
import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / "kou-flow"
spec = importlib.util.spec_from_file_location("skill_guard", SKILL / "scripts" / "skill_guard.py")
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare-manifest", action="store_true")
    parser.add_argument("--candidate", action="store_true", help="Confirm this is an isolated candidate checkout")
    parser.add_argument("--out")
    a = parser.parse_args()
    if a.prepare_manifest:
        if not a.candidate:
            parser.error("Manifest refresh requires explicit --candidate; never refresh during ordinary use.")
        (SKILL / guard.MANIFEST).write_bytes((json.dumps(guard.snapshot(SKILL), indent=2, sort_keys=True)+"\n").encode("utf-8"))
        print("Candidate manifest prepared; review and commit before building."); return
    if not a.out: parser.error("--out required")
    if subprocess.check_output(["git","status","--porcelain"],cwd=REPO,text=True).strip():
        raise SystemExit("Commit reviewed candidate before building; refusing a dirty tree.")
    out=Path(a.out).resolve()
    if guard.overlaps(out, REPO):
        raise SystemExit("Release outputs must be outside the source repository.")
    if out.exists():
        raise SystemExit("Output directory already exists. Refusing to overwrite.")
    expected=json.loads((SKILL / guard.MANIFEST).read_text(encoding="utf-8"))
    if guard.integrity_errors(SKILL, expected):
        raise SystemExit("Skill integrity failed; do not silently refresh manifest.")
    subprocess.run([sys.executable,str(REPO/"scripts"/"run_selftests.py")],check=True)
    version=re.search(r"v(\d+\.\d+\.\d+)",(SKILL/"SKILL.md").read_text(encoding="utf-8")).group(1)
    out.mkdir(parents=True)
    universal=out/f"KouFlow-v{version}-beta-universal.md"
    universal.write_bytes(guard.make_universal(SKILL).encode("utf-8"))
    if guard.missing_modules(SKILL,universal.read_text(encoding="utf-8")):
        raise SystemExit("Universal missing a reference")
    tracked=subprocess.check_output(["git","ls-files","-z"],cwd=REPO).decode("utf-8").split("\0")
    tracked=[p for p in tracked if p]
    asset_names=[f"KouFlow-v{version}-beta.zip",f"kou-flow-skill-v{version}-beta.zip"]
    for i,name in enumerate(asset_names):
        with zipfile.ZipFile(out/name,"x",compression=zipfile.ZIP_DEFLATED) as archive:
            for rel in tracked:
                if i==0 or rel.startswith("kou-flow/"):
                    archive.write(REPO/rel,rel)
        with tempfile.TemporaryDirectory() as tmp:
            # Only our own trusted temporary root is canonicalized. Do not
            # weaken the guard for arbitrary user-supplied symlink paths.
            tmp = Path(tmp).resolve(strict=True)
            with zipfile.ZipFile(out/name) as archive:
                invalid=archive.testzip()
                if invalid: raise SystemExit("Bad ZIP: "+invalid)
                archive.extractall(tmp)
            if guard.integrity_errors(tmp/"kou-flow",expected):
                raise SystemExit("ZIP content differs from verified Skill")
    checks=[]
    for p in sorted(out.iterdir()):
        checks.append(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.name)
    (out/"SHA256SUMS.txt").write_bytes(("\n".join(checks)+"\n").encode("utf-8"))
    print("Release generated; universal module check and ZIP integrity PASS.")

if __name__=="__main__":
    main()
