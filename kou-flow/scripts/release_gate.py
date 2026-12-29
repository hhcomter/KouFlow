"""Local, optional release checks; only execute reviewed argv with --run-tests."""
import argparse, hashlib, json, re, subprocess, sys, zipfile
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

class Markup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lang, self.ids, self.links = None, [], []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html": self.lang = a.get("lang")
        if "data-testid" in a: self.ids.append(a["data-testid"])
        for key in ("href", "src", "poster"):
            if a.get(key): self.links.append(a[key])

def check(root, cfg, mode, execute):
    rows = []
    def row(state, message):
        rows.append((state, str(message)))
    def path(name):
        p = (root / name).resolve()
        if p != root and root not in p.parents:
            raise ValueError(f"path escapes project: {name}")
        return p
    def assertion(condition, message):
        row("PASS" if condition else "FAIL", message)
    for name in cfg.get("required_files", []):
        try: assertion(path(name).is_file(), f"required {name}")
        except (ValueError, OSError) as e: row("FAIL", e)
    for name, expected in cfg.get("protected_sha256", {}).items():
        try:
            p = path(name)
            assertion(p.is_file() and digest(p) == expected, f"protected SHA {name}")
        except (ValueError, OSError) as e: row("FAIL", e)
    html = cfg.get("html")
    if html:
        try:
            entry = path(html["entry"])
            parser = Markup()
            parser.feed(entry.read_text(encoding="utf-8"))
            if "lang" in html: assertion(parser.lang == html["lang"], "html language")
            counts = Counter(parser.ids)
            assertion(all(n == 1 for n in counts.values()), "unique data-testid")
            for name in html.get("testids", []):
                assertion(counts[name] == 1, f"control {name}")
            seen = set()
            def link(base, raw):
                raw = raw.strip()
                parsed = urlsplit(raw)
                if not raw or raw.startswith("#") or parsed.scheme == "data": return
                if parsed.scheme or parsed.netloc or raw.startswith("/"):
                    assertion(not html.get("offline", True), f"external/absolute link {raw}")
                    return
                if not parsed.path: return
                target = path(str((base.parent / unquote(parsed.path)).relative_to(root)))
                assertion(target.is_file(), f"link {target.relative_to(root)}")
                if target.is_file() and target.suffix.lower() == ".css" and target not in seen:
                    seen.add(target)
                    source = target.read_text(encoding="utf-8")
                    for url in re.findall(r'url\(\s*["\']?([^\)"\']+)["\']?\s*\)', source):
                        link(target, url)
                    for url in re.findall(r'@import\s+["\']([^"\']+)["\']', source):
                        link(target, url)
            for raw in parser.links: link(entry, raw)
        except (ValueError, OSError, KeyError) as e: row("FAIL", f"html: {e}")
    zcfg = cfg.get("zip")
    if zcfg:
        try:
            with zipfile.ZipFile(path(zcfg["file"])) as z:
                assertion(z.testzip() is None, "ZIP CRC")
                counts = Counter(z.namelist())
                assertion(all(n == 1 for n in counts.values()), "ZIP no duplicates")
                for member, source in zcfg.get("members", {}).items():
                    assertion(z.read(member) == path(source).read_bytes(), f"ZIP bytes {member}")
        except (ValueError, OSError, KeyError, zipfile.BadZipFile) as e: row("FAIL", f"ZIP: {e}")
    for group, active in [("behavior",mode in ("fast","full")),("runtime",mode=="full")]:
        commands = cfg.get("tests",{}).get(group,[])
        if not active:
            row("UNTESTED", group)
            continue
        if not commands:
            row("BLOCKED", f"{group}: no required test configured")
            continue
        if not execute:
            row("BLOCKED", f"{group}: --run-tests required")
            continue
        for spec in commands:
            try:
                argv = spec["argv"]
                if not isinstance(argv, list) or not argv or not all(isinstance(a,str) for a in argv):
                    raise ValueError("argv must be nonempty array of strings")
                p = subprocess.run(argv, cwd=path(spec.get("cwd",".")), shell=False,
                                   timeout=spec.get("timeout",120),
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                   errors="replace")
                if p.stdout: print(p.stdout[-12000:].rstrip())
                assertion(p.returncode == 0, f"{group} {spec.get('name',argv[0])} exit={p.returncode}")
            except (OSError, KeyError, ValueError, subprocess.TimeoutExpired) as e:
                row("BLOCKED", f"{group}: {e}")
    for state, message in rows: print(f"{state}: {message}")
    counts = Counter(state for state,_ in rows)
    print("SUMMARY:", " ".join(f"{state}={counts[state]}" for state in ("PASS","FAIL","BLOCKED","UNTESTED")))
    return 1 if counts["FAIL"] else 2 if counts["BLOCKED"] else 0

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", default=".")
    p.add_argument("--config", required=True)
    p.add_argument("--mode", choices=["static","fast","full"], default="static")
    p.add_argument("--run-tests", action="store_true")
    a = p.parse_args()
    try:
        root = Path(a.root).resolve()
        return check(root,json.loads(Path(a.config).read_text(encoding="utf-8")),a.mode,a.run_tests)
    except (OSError, ValueError, TypeError) as e:
        print("FAIL:", e)
        return 1
if __name__ == "__main__":
    sys.exit(main())
