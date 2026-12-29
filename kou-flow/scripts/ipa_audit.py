#!/usr/bin/env python3
"""Static structural IPA audit. Does not validate cryptographic signing or installability."""
import argparse,hashlib,json,plistlib,stat,struct,zipfile
from pathlib import Path,PurePosixPath
def macho_header(z, info):
    with z.open(info) as f:
        head=f.read(32)
        if len(head)<32 or head[:4]!=b'\xcf\xfa\xed\xfe':
            raise ValueError("not thin little-endian MH_MAGIC_64; other format requires separate supported inspector")
        magic,cpu,sub,ft,ncmds,cmdsize,flags,reserved=struct.unpack('<8I',head)
        if cpu!=0x0100000c or ft!=2:raise ValueError("not arm64 MH_EXECUTE")
        if ncmds>100000 or cmdsize>16*1024*1024 or 32+cmdsize>info.file_size:
            raise ValueError("invalid load command bounds")
        raw=f.read(cmdsize)
    offset=0; platforms=[]; signatures=[]; dylibs=[]
    for _ in range(ncmds):
        if offset+8>len(raw):raise ValueError("short load command")
        command,size=struct.unpack_from('<II',raw,offset)
        if size<8 or size%4 or offset+size>len(raw):raise ValueError("invalid load command length")
        if command==0x32:
            if size<24:raise ValueError("short LC_BUILD_VERSION")
            platforms.append(struct.unpack_from('<I',raw,offset+8)[0])
        elif command==0x25:
            if size<16:raise ValueError("short LC_VERSION_MIN_IPHONEOS")
            platforms.append(2)
        elif command==0x1d:
            if size<16:raise ValueError("short LC_CODE_SIGNATURE")
            off,n=struct.unpack_from('<II',raw,offset+8)
            if n<8 or off<32+cmdsize or off+n>info.file_size:raise ValueError("signature range invalid")
            signatures.append((off,n))
        elif command in (0xc,0x18,0x80000018,0x8000001f,0x20,0x80000023):
            if size<24:raise ValueError("short dylib command")
            no=struct.unpack_from('<I',raw,offset+8)[0]
            if no<24 or no>=size:raise ValueError("dylib name offset invalid")
            dylibs.append(raw[offset+no:offset+size].split(b'\x00')[0].decode('utf8','replace'))
        offset+=size
    if offset!=len(raw):raise ValueError("load command size mismatch")
    if not platforms or any(x!=2 for x in platforms):raise ValueError("not verified iOS device platform (simulator/macOS rejected)")
    for off,n in signatures:
        with z.open(info) as f:
            f.seek(off); blob=f.read(12)
        if len(blob)!=12:raise ValueError("short signature superblob")
        magic,length,count=struct.unpack('>III',blob)
        if magic!=0xfade0cc0 or length<20 or length>n or count<1 or count>(length-12)//8:
            raise ValueError("invalid embedded signature superblob")
        with z.open(info) as f:
            f.seek(off+12); indexes=f.read(8*count)
        has_directory=False
        for idx in range(count):
            slot,rel=struct.unpack_from('>II',indexes,idx*8)
            if rel<12+8*count or rel+8>length:raise ValueError("signature child offset invalid")
            with z.open(info) as f:
                f.seek(off+rel);child=f.read(8)
            child_magic,child_len=struct.unpack('>II',child)
            if child_len<8 or rel+child_len>length:raise ValueError("signature child length invalid")
            if slot==0 and child_magic==0xfade0c02:has_directory=True
        if not has_directory:raise ValueError("signature has no primary code directory")
    return dict(cpu='arm64',platform='iOS device',code_signature_structure=bool(signatures),dylibs=dylibs)
def audit(file,web=False,allow_unsigned=False):
    out={'path':str(file),'static':'FAIL','checks':[],'warnings':[],'signature_verified':False,'installed':False,'device_playable':False}
    def check(ok,label):
        out['checks'].append(dict(check=label,ok=bool(ok)))
        if not ok: raise ValueError(label)
    try:
        p=Path(file)
        h=hashlib.sha256()
        with p.open('rb') as f:
            for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
        out['sha256']=h.hexdigest()
        with zipfile.ZipFile(p) as z:
            infos=z.infolist()
            names=[i.filename for i in infos]
            check(len(names)==len(set(names)),'no duplicate archive paths')
            check(all(n and '\\' not in n and not n.startswith('/') and ':' not in n and '..' not in n.split('/') and not stat.S_ISLNK(i.external_attr>>16) and not any(c in ('','.','..') for c in n.rstrip('/').split('/')) for i,n in zip(infos,names)),'safe relative archive entries')
            check(z.testzip() is None,'ZIP CRC')
            pl=[n for n in names if len(PurePosixPath(n).parts)==3 and n.startswith('Payload/') and PurePosixPath(n).parts[1].endswith('.app') and n.endswith('/Info.plist')]
            check(len(pl)==1,'one Payload app Info.plist')
            with z.open(pl[0]) as f:
                pi=plistlib.loads(f.read(1024*1024+1))
            exe=pi.get('CFBundleExecutable');bid=pi.get('CFBundleIdentifier');minimum=pi.get('MinimumOSVersion')
            check(isinstance(exe,str) and bool(exe) and '/' not in exe and '\\' not in exe and exe not in ('.','..') and isinstance(bid,str) and bool(bid) and isinstance(minimum,str) and bool(minimum),'required iOS bundle keys')
            app=pl[0].rsplit('/',1)[0]
            en=app+'/'+exe
            check(en in names,'main executable exists')
            info=z.getinfo(en)
            check(info.create_system==3 and bool((info.external_attr>>16)&0o111),'Unix executable permissions')
            m=macho_header(z,info);out.update(m)
            check(m['code_signature_structure'] or allow_unsigned,'LC_CODE_SIGNATURE structure or explicitly unsigned')
            if not m['code_signature_structure']:out['warnings'].append('UNSIGNED: not ready to install')
            if web:
                check(app+'/web/index.html' in names,'web/index.html exists')
                for lib in ('UIKit.framework','WebKit.framework'):
                    check(any(lib in d for d in m['dylibs']),'links '+lib)
            assets=[n for n in names if n.lower().endswith(('.dds','.ogg','.bc1','.bc3','.bc7'))]
            if assets:out['warnings'].append('Check actual GPU/loader support for these asset types: '+str(len(assets)))
            out['bundle_id']=bid;out['minimum_os']=minimum;out['static']='PASS'
    except (OSError,ValueError,TypeError,KeyError,struct.error,zipfile.BadZipFile,plistlib.InvalidFileException,RuntimeError) as e:
        out['failure']=str(e)
    return out
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('ipa');a.add_argument('--web',action='store_true');a.add_argument('--allow-unsigned',action='store_true')
    v=a.parse_args();r=audit(v.ipa,v.web,v.allow_unsigned);print(json.dumps(r,ensure_ascii=False,indent=2));raise SystemExit(0 if r['static']=='PASS' else 1)