#!/usr/bin/env python3
"""Explicit, local skill-only ZIP updater. No network, downloads or code execution.

Use an independently obtained trusted release checksum. Run with host writes
stopped, to an existing kou-flow installation, with a fresh external transaction
directory on the same volume. Supply canonical, non-linked paths (on macOS
use the real path rather than aliases such as /var -> /private/var). User paths
are deliberately not resolved through symlinks or junctions. Backups are retained.
Recovery must only be run
after the original updater has stopped; journaled renames are not a filesystem
transaction against arbitrary concurrent modifications or power-loss damage.
"""
import argparse
import hashlib
import io
import json
import os
import re
import stat
import sys
import zipfile
from pathlib import Path

import skill_guard as guard

MAX_ZIP = 64 * 1024 * 1024
MAX_UNPACKED = 128 * 1024 * 1024
MAX_ENTRIES = 4096
STATE = "state.json"


def version_tuple(value):
    if not isinstance(value,str) or not re.fullmatch(r"\d+\.\d+\.\d+",value):
        raise ValueError("Use explicit numeric release version, e.g. 1.4.3")
    return tuple(map(int,value.split(".")))


def version_text(value):
    return ".".join(map(str,value))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def manifest_digest(root):
    return digest((root / guard.MANIFEST).read_bytes())


def validate_tree(root, expected_version=None, expected_digest=None):
    root=guard.reject_link_path(root)
    if not root.is_dir():
        raise ValueError("Missing skill directory: " + str(root))
    expected=guard.read_manifest(root)
    if guard.integrity_errors(root,expected):
        raise ValueError("Skill manifest does not match files")
    if not guard.alias_appendix(root):
        raise ValueError("Skill command registry missing")
    version=guard.skill_version(root)
    manifest_sha=manifest_digest(root)
    if expected_version is not None and version != expected_version:
        raise ValueError("Skill version mismatch")
    if expected_digest is not None and manifest_sha != expected_digest:
        raise ValueError("Skill manifest differs from validated transaction")
    return version,manifest_sha


def verify_zip_bytes(package, sha256):
    if not isinstance(sha256,str) or not re.fullmatch(r"[a-fA-F0-9]{64}",sha256):
        raise ValueError("An explicit trusted ZIP SHA-256 is required")
    package=guard.reject_link_path(package)
    if not package.is_file() or package.stat().st_nlink > 1:
        raise ValueError("Local ZIP is missing or multiply linked")
    with package.open("rb") as f:
        data=f.read(MAX_ZIP+1)
    if len(data)>MAX_ZIP:
        raise ValueError("Skill-only ZIP exceeds size limit")
    if digest(data)!=sha256.lower():
        raise ValueError("ZIP checksum mismatch")
    return data


def safe_part(part):
    reserved={"con","prn","aux","nul",*(f"com{i}" for i in range(1,10)),
              *(f"lpt{i}" for i in range(1,10)),
              "com\u00b9","com\u00b2","com\u00b3","lpt\u00b9","lpt\u00b2","lpt\u00b3"}
    return (bool(part) and part not in (".","..") and part == part.rstrip(" .")
            and not any(ord(c)<32 or c in '\\/:*?"<>|' for c in part)
            and part.split(".",1)[0].casefold() not in reserved)


def extract_skill(data, staged):
    """Reject ambiguous paths and nonregular entries before writing any files."""
    try:
        archive=zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise ValueError("Invalid or truncated ZIP") from exc
    with archive:
        infos=archive.infolist()
        if not infos or len(infos)>MAX_ENTRIES or sum(i.file_size for i in infos)>MAX_UNPACKED:
            raise ValueError("ZIP member count or unpacked size outside limits")
        paths={}
        entries=set()
        extraction=[]
        for info in infos:
            name=info.orig_filename
            is_dir=info.is_dir()
            parts=name.rstrip("/").split("/")
            if (name != info.filename or not parts or parts[0]!="kou-flow"
                    or name.endswith("//") or not all(safe_part(v) for v in parts)
                    or (len(parts)==1 and not is_dir)):
                raise ValueError("Unsafe ZIP member: " + repr(name))
            kind=stat.S_IFMT(info.external_attr>>16)
            if (info.flag_bits & 1 or info.external_attr & 0x400 or
                    kind not in (0, stat.S_IFDIR if is_dir else stat.S_IFREG)):
                raise ValueError("Encrypted, linked or nonregular ZIP member: " + name)
            full="/".join(parts)
            fold=full.casefold()
            if fold in entries:
                raise ValueError("Duplicate ZIP member: " + name)
            entries.add(fold)
            for n in range(1,len(parts)+1):
                prefix="/".join(parts[:n])
                key=prefix.casefold()
                record=(prefix, n<len(parts) or is_dir)
                if key in paths and paths[key]!=record:
                    raise ValueError("Case collision or file/directory conflict: " + name)
                paths[key]=record
            extraction.append((info,parts[1:],is_dir))
        staged.mkdir()
        try:
            for info,parts,is_dir in extraction:
                out=staged.joinpath(*parts)
                if is_dir:
                    out.mkdir(parents=True,exist_ok=True)
                else:
                    out.parent.mkdir(parents=True,exist_ok=True)
                    with archive.open(info) as inp, out.open("xb") as dst:
                        data=inp.read(info.file_size+1)
                        if len(data)!=info.file_size:
                            raise ValueError("ZIP size mismatch: "+info.filename)
                        dst.write(data)
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError) as exc:
            raise ValueError("Unreadable ZIP member") from exc


def locations(target, transaction):
    target=guard.reject_link_path(target)
    transaction=guard.reject_link_path(transaction)
    if target.name!="kou-flow" or not target.parent.is_dir() or target.parent.joinpath(".git").exists():
        raise ValueError("Target must be an installed kou-flow folder, not a source checkout")
    if not transaction.parent.is_dir() or guard.overlaps(transaction,target.parent):
        raise ValueError("Use an external transaction directory outside the skill-discovery parent")
    if target.parent.stat().st_dev!=transaction.parent.stat().st_dev:
        raise ValueError("Transaction directory must be on the same filesystem as target")
    return target,transaction


def move_tree(src,dst):
    src, dst = guard.reject_link_path(src), guard.reject_link_path(dst)
    if not src.is_dir() or os.path.lexists(dst) or guard.overlaps(src,dst):
        raise ValueError("Unsafe or occupied directory rename")
    # Explicit target locations; never delete or overwrite existing directories.
    src.rename(dst)


def write_state(transaction,state):
    path=transaction / STATE
    temp=transaction / ".state.tmp"
    guard.reject_link_path(path)
    guard.reject_link_path(temp)
    if os.path.lexists(temp):
        # A prior interrupted journal write may leave this. Preserve it; use
        # a separate exclusive temporary name rather than overwriting.
        n=1
        while os.path.lexists(transaction / (".state.tmp."+str(n))):
            n+=1
        temp=transaction / (".state.tmp."+str(n))
    with temp.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(state,f,sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    temp.replace(path)


def read_state(transaction,target):
    path=guard.reject_link_path(transaction / STATE)
    if not path.is_file() or path.stat().st_nlink>1:
        raise ValueError("Missing or linked recovery journal")
    state=json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=guard.unique_object)
    if not isinstance(state,dict) or state.get("schema")!=1 \
            or state.get("target")!=str(target) \
            or state.get("phase") not in ("prepared","committed","rolled_back"):
        raise ValueError("Transaction journal does not match target")
    for key in ("old","new"):
        version_tuple(state.get(key+"_version"))
        if not isinstance(state.get(key+"_manifest"),str) or not re.fullmatch(r"[a-f0-9]{64}",state[key+"_manifest"]):
            raise ValueError("Invalid journal manifest digest")
    return state


def lock_path(target):
    return target.parent / ".kou-flow-update.lock"


def claim_lock(target,transaction):
    path=guard.reject_link_path(lock_path(target))
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(str(transaction))
        f.flush()
        os.fsync(f.fileno())


def check_lock(target,transaction):
    path=guard.reject_link_path(lock_path(target))
    if not path.is_file() or path.stat().st_nlink!=1 or path.read_text(encoding="utf-8") != str(transaction):
        raise ValueError("Updater lock is missing or belongs to another transaction")
    return path


def release_lock(target,transaction):
    check_lock(target,transaction).unlink()


def recover_update(target,transaction):
    """Restore old tree from an unfinished journal; never undo a committed update."""
    target,transaction=locations(target,transaction)
    state=read_state(transaction,target)
    previous=transaction/"previous"
    staged=transaction/"staged"
    failed=transaction/"failed"
    opt=(version_tuple(state["old_version"]),state["old_manifest"])
    npt=(version_tuple(state["new_version"]),state["new_manifest"])
    if state["phase"]=="committed":
        validate_tree(target,*npt)
        validate_tree(previous,*opt)
        if os.path.lexists(lock_path(target)):
            release_lock(target,transaction)
        return {"ok":True,"phase":"committed","version":state["new_version"],"backup":str(previous)}
    if state["phase"]=="rolled_back":
        validate_tree(target,*opt)
        if os.path.lexists(lock_path(target)):
            release_lock(target,transaction)
        return {"ok":True,"phase":"rolled_back","version":state["old_version"]}
    if os.path.lexists(lock_path(target)):
        check_lock(target,transaction)
    elif os.path.lexists(previous):
        raise ValueError("Unfinished switch missing its updater lock")
    if os.path.lexists(previous):
        validate_tree(previous,*opt)
        if os.path.lexists(target):
            if os.path.lexists(staged) or os.path.lexists(failed):
                raise ValueError("Unexpected recovery layout; refusing ambiguous overwrite")
            # New tree moved already. Preserve even a failed new tree.
            move_tree(target,failed)
        move_tree(previous,target)
    else:
        # Interruption before either rename, or during rollback after restore.
        validate_tree(target,*opt)
    validate_tree(target,*opt)
    state["phase"]="rolled_back"
    write_state(transaction,state)
    if os.path.lexists(lock_path(target)):
        release_lock(target,transaction)
    return {"ok":True,"phase":"rolled_back","version":state["old_version"]}


def install_update(target,package,sha256,version,transaction):
    target,transaction=locations(target,transaction)
    package=guard.reject_link_path(package)
    if guard.overlaps(package,target) or guard.overlaps(package,transaction):
        raise ValueError("ZIP must be separate from installed skill and transaction")
    requested=version_tuple(version)
    old_version,old_manifest=validate_tree(target)
    if requested<=old_version:
        raise ValueError("Only a strictly newer version is accepted")
    data=verify_zip_bytes(package,sha256)
    transaction.mkdir(exist_ok=False)
    staged=transaction/"staged"
    extract_skill(data,staged)
    new_version,new_manifest=validate_tree(staged,requested)
    previous=transaction/"previous"
    state={"schema":1,"target":str(target),"phase":"prepared",
           "old_version":version_text(old_version),"old_manifest":old_manifest,
           "new_version":version_text(new_version),"new_manifest":new_manifest,
           "zip_sha256":sha256.lower()}
    # Exclusive cooperative lock prevents two ordinary updaters switching the
    # same installation. The journal precedes any mutation of the old tree.
    write_state(transaction,state)
    claim_lock(target,transaction)
    try:
        validate_tree(target,old_version,old_manifest)
    except Exception:
        release_lock(target,transaction)
        raise
    try:
        move_tree(target,previous)
        move_tree(staged,target)
        validate_tree(target,new_version,new_manifest)
        state["phase"]="committed"
        write_state(transaction,state)
    except Exception:
        # Read the last durable state; preserve all trees if rollback fails.
        recover_update(target,transaction)
        raise
    release_lock(target,transaction)
    return {"ok":True,"phase":"committed","version":version_text(new_version),"backup":str(previous)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    for name in ("install","recover"):
        p=sub.add_parser(name)
        p.add_argument("--target",required=True)
        p.add_argument("--transaction",required=True)
        if name=="install":
            p.add_argument("--zip",required=True)
            p.add_argument("--sha256",required=True)
            p.add_argument("--version",required=True)
    args=parser.parse_args()
    try:
        if args.command=="install":
            result=install_update(args.target,args.zip,args.sha256,args.version,args.transaction)
        else:
            result=recover_update(args.target,args.transaction)
        print(json.dumps(result,ensure_ascii=True))
        return 0
    except (OSError,ValueError,RuntimeError,TypeError,KeyError) as exc:
        print(json.dumps({"ok":False,"reason":str(exc)},ensure_ascii=True))
        return 1


if __name__=="__main__":
    sys.exit(main())
