#!/usr/bin/env python3
"""Read-only protection for ordinary use; not an OS security boundary."""
import argparse
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "references/skill-manifest.json"


def lexical(path):
    return Path(os.path.abspath(Path(path).expanduser()))


def linked(path):
    info = Path(path).lstat()
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    )


def reject_link_path(path):
    """Reject symlink/junction components before canonicalizing a mutation path."""
    path = lexical(path)
    for p in (path, *path.parents):
        if os.path.lexists(p) and linked(p):
            raise ValueError("Linked/reparse path not supported: " + str(p))
    return path


def overlaps(target, protected):
    target, protected = lexical(target), lexical(protected)
    # Compare both lexical and resolved paths: a protected path must not
    # escape detection merely because a descendant points elsewhere.
    for t in (target, target.resolve()):
        for p in (protected, protected.resolve()):
            if t == p or p in t.parents or t in p.parents:
                return True
    # A file with aliases may be writable through an unprotected-looking name.
    # Conservatively block all multiply linked files, without scanning the disk.
    return target.is_file() and target.stat().st_nlink > 1


def protected_roots(root, others=()):
    root = lexical(root)
    roots = [root, *(lexical(p) for p in others)]
    # Worktrees may have a .git file, repositories a .git directory.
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
    root = reject_link_path(root)
    if not root.is_dir():
        raise ValueError("Skill root is not a directory")
    actual = {}
    names = set()
    for folder, dirs, files in os.walk(root, followlinks=False):
        folder = Path(folder)
        for name in sorted(dirs + files):
            p = folder / name
            rel = p.relative_to(root).as_posix()
            folded = rel.casefold()
            if folded in names:
                raise ValueError("Case-colliding skill paths: " + rel)
            names.add(folded)
            if linked(p):
                raise ValueError("Linked/reparse skill member: " + rel)
            info = p.lstat()
            if stat.S_ISREG(info.st_mode) and info.st_nlink > 1:
                raise ValueError("Multiply linked skill member: " + rel)
            if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
                raise ValueError("Unexpected skill member type: " + rel)
            if stat.S_ISDIR(info.st_mode):
                continue
            if rel == MANIFEST or p.suffix == ".pyc" or p.name in {".DS_Store", "Thumbs.db"}:
                continue
            actual[rel] = file_hash(p)
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
    return dict(sorted(actual.items()))


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key: " + key)
        result[key] = value
    return result


def read_manifest(root):
    root = reject_link_path(root)
    mf = root / MANIFEST
    reject_link_path(mf)
    if not mf.is_file() or mf.stat().st_nlink > 1:
        raise ValueError("Missing or linked manifest")
    expected = json.loads(mf.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    if not isinstance(expected, dict) or "SKILL.md" not in expected:
        raise ValueError("Manifest object must include SKILL.md")
    seen = set()
    for name, value in expected.items():
        path = PurePosixPath(name)
        if (not name or path.is_absolute() or "\\" in name or ":" in name
                or path.as_posix() != name or any(part == ".." for part in path.parts)
                or name == MANIFEST or not isinstance(value, str)
                or not re.fullmatch(r"[a-f0-9]{64}", value) or name.casefold() in seen):
            raise ValueError("Invalid manifest entry: " + name)
        seen.add(name.casefold())
    return expected


def integrity_errors(root, expected):
    if not isinstance(expected, dict):
        raise ValueError("Manifest must be an object")
    actual = snapshot(root)
    return sorted(k for k in set(actual) | set(expected) if actual.get(k) != expected.get(k))


def skill_version(root):
    header = (Path(root) / "SKILL.md").read_text(encoding="utf-8")
    version = re.search(r"^# [^\n]*?\bv(\d+)\.(\d+)\.(\d+)\b", header, re.M)
    if not version:
        raise ValueError("Cannot identify current Skill version")
    return tuple(int(v) for v in version.groups())


def module_paths(root):
    return [Path(root) / "SKILL.md", *sorted((Path(root) / "references").glob("*.md"))]


def alias_appendix(root):
    path = Path(root) / "references" / "commands.json"
    if not path.is_file():
        return ""
    registry = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    routes = registry["routes"]
    # Generated from the canonical registry, not a separate handwritten list.
    rows = ["## Command alias appendix (generated from references/commands.json)",
            "These are semantic aliases, not native platform commands. "
            "Use the accompanying Markdown modules; scripts require a compatible host."]
    for row in routes:
        aliases = ", ".join("/Kou_" + a for a in row["aliases"])
        examples = ", ".join(row.get("natural_examples", []))
        rows.append("- " + row["command"] + ": " + (aliases or "(none)") +
                    ("; natural examples: " + examples if examples else ""))
    for row in registry.get("modifiers", []):
        rows.append("- Modifier / 修飾詞 " + row["command"] + ": " + ", ".join(row["aliases"]) + "; " + row.get("summary",""))
    return "\n".join(rows)


def missing_modules(root, text):
    root = Path(root)
    missing = [p.relative_to(root).as_posix() for p in module_paths(root)
               if p.read_text(encoding="utf-8").strip() not in text]
    aliases = alias_appendix(root)
    if aliases and aliases not in text:
        missing.append("references/commands.json")
    return missing


def make_universal(root):
    root = Path(root)
    version = ".".join(map(str,skill_version(root)))
    blocks = [f"# KouFlow v{version} Beta \u2014 universal / \u901a\u7528\u55ae\u6a94",
              "\u6b64\u6a94\u7531\u539f\u7248 Skill \u8207\u6240\u6709 Markdown \u53c3\u8003\u81ea\u52d5\u7522\u751f\u3002\u53ea\u8b80\u4f7f\u7528\uff1b\u5982\u679c\u652f\u63f4\u539f\u751f Skill\uff0c\u512a\u5148\u5b89\u88dd ZIP\u3002\u6c92\u6709\u8173\u672c\u6216\u5b50\u4ee3\u7406\u80fd\u529b\u6642\u5982\u5be6\u964d\u7d1a\uff0c\u4e0d\u5ba3\u7a31\u6e2c\u8a66\u5df2\u57f7\u884c\u3002"]
    blocks.append("純聊天版的相對連結指向同檔模組或命令別名附錄，沒有獨立 JSON 或腳本檔案；按目前任務使用相關段落，不在每輪重新載入整包。")
    for p in module_paths(root):
        blocks.extend(["## \u6a21\u7d44\uff1a" + p.name, p.read_text(encoding="utf-8").strip()])
    aliases = alias_appendix(root)
    if aliases:
        blocks.append(aliases)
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
    try:
        root = reject_link_path(args.root)
        if args.cmd == "check-target":
            roots = protected_roots(root, args.protect)
            blocked = [target for target in args.targets if any(overlaps(target,r) for r in roots)]
            print(json.dumps({"ok": not blocked, "blocked": blocked}, ensure_ascii=True))
            return 1 if blocked else 0
        if args.cmd == "verify":
            errors = integrity_errors(root, read_manifest(root))
            print(json.dumps({"ok": not errors, "changed": errors}, ensure_ascii=True))
            return 1 if errors else 0
        path = reject_link_path(args.file)
        if args.cmd == "generate-universal":
            if any(overlaps(path,r) for r in protected_roots(root)):
                raise ValueError("Refusing to write inside protected skill/repository.")
            with path.open("x", encoding="utf-8", newline="\n") as out:
                out.write(make_universal(root))
        errors = missing_modules(root, path.read_text(encoding="utf-8"))
        print(json.dumps({"ok": not errors, "missing": errors}, ensure_ascii=True))
        return 1 if errors else 0
    except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
        print(json.dumps({"ok": False, "reason": str(exc)}, ensure_ascii=True))
        return 1


if __name__ == "__main__":
    sys.exit(main())
