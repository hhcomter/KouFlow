#!/usr/bin/env python3
"""Read-only guard for ordinary use; release maintainers work in a separate candidate."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "references/skill-manifest.json"

def overlaps(target, protected):
    target, protected = Path(target).expanduser().resolve(), Path(protected).expanduser().resolve()
    return target == protected or protected in target.parents or target in protected.parents

def protected_roots(root, others=()):
    root = Path(root).resolve()
    roots = [root, *(Path(p).expanduser().resolve() for p in others)]
    # A source repository is also protected from bulk project-wide housekeeping.
    if root.parent.joinpath(".git").exists():
        roots.append(root.parent)
    return roots

def file_hash(path):
    data = path.read_bytes()
    # Git can convert text line endings at checkout; never normalize binaries.
    if path.suffix.lower() in {".md", ".py", ".json", ".yaml", ".yml", ".txt"} or path.name == "LICENSE":
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()

def snapshot(root):
    root = Path(root).resolve()
    return {
        p.relative_to(root).as_posix(): file_hash(p)
        for p in sorted(root.rglob("*"))
        if p.is_file() and p.relative_to(root).as_posix() != MANIFEST
        and "__pycache__" not in p.parts and p.suffix != ".pyc"
        and p.name not in {".DS_Store", "Thumbs.db"}
    }

def integrity_errors(root, expected):
    actual = snapshot(root)
    return sorted(k for k in set(actual) | set(expected) if actual.get(k) != expected.get(k))

def module_paths(root):
    return [Path(root) / "SKILL.md", *sorted((Path(root) / "references").glob("*.md"))]

def missing_modules(root, text):
    root = Path(root)
    return [p.relative_to(root).as_posix() for p in module_paths(root)
            if p.read_text(encoding="utf-8").strip() not in text]

def make_universal(root):
    root = Path(root)
    version = re.search(r"v(\d+\.\d+\.\d+)", (root / "SKILL.md").read_text(encoding="utf-8"))
    if not version: raise ValueError("Cannot identify current Skill version")
    blocks = [f"# KouFlow v{version.group(1)} Beta — universal / 通用單檔",
              "此檔由原版 Skill 與所有 Markdown 參考自動產生。只讀使用；如果支援原生 Skill，優先安裝 ZIP。沒有腳本或子代理能力時如實降級，不宣稱測試已執行。"]
    for p in module_paths(root):
        blocks.extend(["## 模組：" + p.name, p.read_text(encoding="utf-8").strip()])
    return "\n\n---\n\n".join(blocks) + "\n"

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("check-target")
    t.add_argument("targets", nargs="+")
    t.add_argument("--root", default=str(ROOT))
    t.add_argument("--protect", action="append", default=[])
    v = sub.add_parser("verify")
    v.add_argument("--root", default=str(ROOT))
    for name in ("check-universal", "generate-universal"):
        q = sub.add_parser(name)
        q.add_argument("file")
        q.add_argument("--root", default=str(ROOT))
    args = p.parse_args()
    root = Path(args.root).resolve()
    if args.cmd == "check-target":
        roots = protected_roots(root, args.protect)
        blocked = [target for target in args.targets if any(overlaps(target,r) for r in roots)]
        print(json.dumps({"ok": not blocked, "blocked": blocked}, ensure_ascii=True))
        return 1 if blocked else 0
    if args.cmd == "verify":
        mf = root / MANIFEST
        if not mf.is_file():
            print(json.dumps({"ok": False, "reason": "manifest_missing"})); return 1
        expected = json.loads(mf.read_text(encoding="utf-8"))
        errors = integrity_errors(root, expected)
        print(json.dumps({"ok": not errors, "changed": errors}, ensure_ascii=True))
        return 1 if errors else 0
    path = Path(args.file).expanduser().resolve()
    if args.cmd == "generate-universal":
        if any(overlaps(path,r) for r in protected_roots(root)):
            print("Refusing to overwrite or write inside protected skill/repository.", file=sys.stderr); return 1
        # New file only. Deliberate release generation never overwrites a shipped file.
        with path.open("x", encoding="utf-8", newline="\n") as out:
            out.write(make_universal(root))
    errors = missing_modules(root, path.read_text(encoding="utf-8"))
    print(json.dumps({"ok": not errors, "missing": errors}, ensure_ascii=True))
    return 1 if errors else 0

if __name__ == "__main__":
    sys.exit(main())
