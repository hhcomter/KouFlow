#!/usr/bin/env python3
"""Read-only route suggestions from project markers. No binaries, secrets or ROMs read."""
import argparse,json,os,shutil
from pathlib import Path
def detect(path):
    p=Path(path)
    if not p.exists(): raise ValueError("project does not exist")
    if p.is_file():
        names={p.name.lower()}
        files=[p]
        root=p.parent
    else:
        root=p
        files=[x for x in root.iterdir() if x.is_file()]
        names={x.name.lower() for x in files}
    dirs={x.name.lower() for x in root.iterdir() if x.is_dir()} if p.is_dir() else set()
    ext={x.suffix.lower() for x in files}
    signals=[]
    def add(kind,reason,route,boundary):
        signals.append(dict(kind=kind,reason=reason,route=route,windows_boundary=boundary))
    if 'project.godot' in names:
        add('godot','project.godot','Godot matching version; native export or Compatibility web trial','Official native iOS export requires macOS+Xcode; web trial not equivalent.')
    if 'projectsettings' in dirs and 'assets' in dirs:
        add('unity','Assets and ProjectSettings','Unity iOS Build Support / IL2CPP','Complete official native build requires macOS; cloud only if requested.')
    if '.uproject' in ext:
        add('unreal','uproject','Inspect Blueprint-only vs C++ and engine version','Official Windows Blueprint-only route limited; C++ usually remote Mac.')
    if 'package.json' in names or 'index.html' in names or 'vite.config.ts' in names or 'vite.config.js' in names:
        dep={}
        package=root/'package.json'
        if package.is_file() and package.stat().st_size<=512000:
            try:
                j=json.loads(package.read_text(encoding='utf-8-sig'))
                if isinstance(j,dict):
                    for k in ('dependencies','devDependencies'):
                        if isinstance(j.get(k),dict): dep.update(j[k])
            except (ValueError,OSError,UnicodeError): pass
        framework=', '.join(x for x in ('svelte','vite','three','phaser','pixi.js','@babylonjs/core') if x in dep) or 'static/JS'
        add('web',framework,'Build offline dist; WKWebView container/source if authorized','Windows web build; native SDK/license and signing separate.')
    if ext & {'.nsp','.nsz','.xci','.nup'}:
        add('switch_binary','Switch container filename','NX2Apple/nxnative profile and version support','Only authorized inputs; no decryption acquisition, SDK licensing/signing separate.')
    if p.is_dir() and ((root/'tools'/'rexglue-sdk').is_dir() or (root/'tools'/'rexglue-src').is_dir()):
        add('xbox360_toolchain','ReXGlue markers in tools/','Check project input and custom iOS runtime; ReXGlue AOT','Toolkit presence alone does not identify the exact game or prove an IPA build.')
    if p.is_dir() and ((root/'work'/'needy-ios'/'source').is_dir() or (root/'data'/'NS Port Builder').is_dir()):
        add('switch_toolchain','NX2Apple/nxnative pipeline marker','Reuse proven version/profile/engine in new copy','Toolkit is not evidence of support for every title.')
    if '.xex' in ext:
        add('xbox360','XEX filename','ReXGlue/XenonRecomp AOT feasibility; custom iOS host','No stock iOS guarantee; lawful inputs and platform adaptation required.')
    if ext & {'.exe','.dll','.pak'} and not any(x['kind']=='unreal' for x in signals):
        add('windows_binary','EXE/DLL/PAK filename','Find authorized source or existing supported port; establish ABI/API','No general EXE to IPA conversion.')
    if 'cmakelists.txt' in names or ext & {'.c','.cc','.cpp','.h','.m','.mm'}:
        add('native_source','CMake/native source markers','CMake/Ninja, LLVM, SDL/platform layer, Metal or compatible graphics','Source/architecture check, lawful iOS SDK and signing required.')
    if '.ipa' in ext:
        add('ipa','IPA filename','ipa_audit.py; package/sign/install status separate','Existing archive structure verification only.')
    if '.app' in ext or (p.is_dir() and p.name.lower().endswith('.app')):
        add('app_bundle','app bundle marker','ipa_pack.py only if authorized valid app bundle','The packer does not build or sign.')
    if not signals:
        add('unknown','no known root marker','Inspect authorized source/build metadata; ask for engine if needed','Do not guess compatibility.')
    tools={n:bool(shutil.which(n)) for n in ('clang','ld64.lld','llvm-ar','llvm-objdump','python','node','cmake','ninja','godot')}
    if os.name=='nt':
        llvm=Path(os.environ.get('ProgramFiles','C:/Program Files'))/'LLVM'/'bin'
        for n in ('clang','ld64.lld','llvm-ar','llvm-objdump'):
            tools[n]=tools[n] or (llvm/(n+'.exe')).is_file()
    return {'candidates':signals,'tool_presence_only':tools,'license_and_signing':'NOT_VERIFIED','build':'UNTESTED','device':'UNTESTED'}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('project');args=a.parse_args()
    try:print(json.dumps(detect(args.project),ensure_ascii=False,indent=2))
    except (OSError,ValueError) as e:raise SystemExit(str(e))