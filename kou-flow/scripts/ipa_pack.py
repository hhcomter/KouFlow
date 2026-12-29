#!/usr/bin/env python3
"""Package an already-built, lawfully supplied iOS .app; no compiler, SDK, signing or install."""
import argparse,json,os,plistlib,shutil,stat,tempfile,zipfile
from pathlib import Path
from ipa_audit import audit
def package(app,output,authorized=False):
    if not authorized:raise ValueError("explicit authorization required; app bundle and contents must be lawfully supplied")
    src=Path(app).resolve()
    dst=Path(output).resolve()
    if not src.is_dir() or not src.name.endswith('.app') or dst.suffix.lower()!='.ipa' or dst.exists() or src in dst.parents:
        raise ValueError("existing .app directory and NEW output .ipa outside it required")
    plist=plistlib.loads((src/'Info.plist').read_bytes())
    exe=plist.get('CFBundleExecutable')
    if not isinstance(exe,str) or '/' in exe or '\\' in exe or not (src/exe).is_file():raise ValueError("invalid main executable")
    paths=[]
    for p in src.rglob('*'):
        if p.is_symlink() or (hasattr(p,'is_junction') and p.is_junction()):raise ValueError("symlink/junction refused")
        if p.is_file():
            if src not in p.resolve().parents:raise ValueError("file escape")
            rel=p.relative_to(src).as_posix()
            paths.append((p,rel))
    fd,tempname=tempfile.mkstemp(suffix='.ipa',dir=dst.parent);os.close(fd);tmp=Path(tempname)


    return _pack_files(src,dst,paths,tmp,exe)
def _pack_files(src,dst,paths,tmp,exe):
    try:
        with zipfile.ZipFile(tmp,'w') as z:
            for p,rel in sorted(paths,key=lambda x:x[1]):
                with p.open('rb') as f:
                    magic=f.read(4);f.seek(0)
                    executable=rel==exe or magic in (b'\xcf\xfa\xed\xfe',b'\xfe\xed\xfa\xcf',b'\xca\xfe\xba\xbe') or bool(p.stat().st_mode & stat.S_IXUSR)
                    i=zipfile.ZipInfo('Payload/'+src.name+'/'+rel)
                    i.create_system=3;i.external_attr=((0o100755 if executable else 0o100644)<<16)
                    i.compress_type=zipfile.ZIP_STORED if p.suffix.lower() in {'.png','.jpg','.jpeg','.webp','.mp4','.m4a','.ogg','.zip'} else zipfile.ZIP_DEFLATED
                    with z.open(i,'w',force_zip64=True) as out:shutil.copyfileobj(f,out)
        result=audit(tmp)
        if result['static']!='PASS':raise ValueError("static check failed: "+str(result.get('failure')))
        with tmp.open('rb') as body,dst.open('xb') as out:shutil.copyfileobj(body,out)
        result['path']=str(dst)
        return result
    finally:tmp.unlink(missing_ok=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('app');a.add_argument('output');a.add_argument('--confirm-authorized',action='store_true')
    v=a.parse_args()
    try:print(json.dumps(package(v.app,v.output,v.confirm_authorized),ensure_ascii=False,indent=2))
    except (OSError,ValueError,KeyError) as e:raise SystemExit(str(e))