#!/usr/bin/env python3
"""Tests with synthetic structural fixtures ONLY. No copyrighted binaries, Apple SDK or device."""
import struct,plistlib,unittest,tempfile,zipfile
from pathlib import Path
from ios_project_probe import detect
from ipa_audit import audit
from ipa_pack import package
def fixture_macho(cpu=0x0100000c,platform=2,signed=True,web=True,badblob=False):
    def dylib(name):
        b=name.encode()+b'\0'; size=(24+len(b)+7)//8*8
        return struct.pack('<6I',0xc,size,24,0,0,0)+b+b'\0'*(size-24-len(b))
    cmds=[struct.pack('<6I',0x32,24,platform,0x100000,0x100000,0)]
    if web:
        cmds += [dylib('/System/Library/Frameworks/UIKit.framework/UIKit'),dylib('/System/Library/Frameworks/WebKit.framework/WebKit')]
    blob=(struct.pack('>III',0 if badblob else 0xfade0cc0,28,1)+struct.pack('>II',0,20)+struct.pack('>II',0xfade0c02,8)) if signed else b''
    if signed:
        off=32+sum(map(len,cmds))+16
        cmds.append(struct.pack('<4I',0x1d,16,off,len(blob)))
    return struct.pack('<8I',0xfeedfacf,cpu,0,2,len(cmds),sum(map(len,cmds)),0,0)+b''.join(cmds)+blob
def make_app(root,**kwargs):
    app=root/'Example.app';app.mkdir()
    (app/'Info.plist').write_bytes(plistlib.dumps({'CFBundleIdentifier':'org.example.synthetic','CFBundleExecutable':'Example','MinimumOSVersion':'16.0'}))
    (app/'Example').write_bytes(fixture_macho(**kwargs))
    (app/'web').mkdir();(app/'web'/'index.html').write_text('<!doctype html><title>synthetic</title>')
    return app
def fake_zip(app,output,perms=True,extra=None):
    with zipfile.ZipFile(output,'w') as z:
        for p in app.rglob('*'):
            if p.is_file():
                rel=p.relative_to(app).as_posix();i=zipfile.ZipInfo('Payload/Example.app/'+rel);i.create_system=3
                i.external_attr=((0o100755 if rel=='Example' and perms else 0o100644)<<16)
                z.writestr(i,p.read_bytes())
        if extra:z.writestr(extra,b'x')
class Probe(unittest.TestCase):
    def setUp(self):self.t=tempfile.TemporaryDirectory();self.r=Path(self.t.name)
    def tearDown(self): self.t.cleanup()
    def one(self,n,kind):
        (self.r/n).write_bytes(b'')
        self.assertIn(kind,[x['kind'] for x in detect(self.r)['candidates']])
    def test_web(self):self.one('index.html','web')
    def test_godot(self):self.one('project.godot','godot')
    def test_unity(self):
        (self.r/'Assets').mkdir();(self.r/'ProjectSettings').mkdir()
        self.assertEqual(detect(self.r)['candidates'][0]['kind'],'unity')
    def test_unreal(self):self.one('Example.uproject','unreal')
    def test_switch(self):self.one('synthetic.nsp','switch_binary')
    def test_xbox(self):self.one('synthetic.xex','xbox360')
    def test_windows(self):self.one('synthetic.exe','windows_binary')
    def test_native(self):self.one('CMakeLists.txt','native_source')
    def test_unknown(self):self.assertEqual(detect(self.r)['candidates'][0]['kind'],'unknown')
    def test_rexglue(self):
        (self.r/'tools'/'rexglue-sdk').mkdir(parents=True)
        self.assertEqual(detect(self.r)['candidates'][0]['kind'],'xbox360_toolchain')
    def test_nx2(self):
        (self.r/'data'/'NS Port Builder').mkdir(parents=True)
        self.assertEqual(detect(self.r)['candidates'][0]['kind'],'switch_toolchain')
class IPA(unittest.TestCase):
    def setUp(self):self.t=tempfile.TemporaryDirectory();self.r=Path(self.t.name)
    def tearDown(self):self.t.cleanup()
    def fx(self,**kw):
        app=make_app(self.r,**kw);p=self.r/'fixture.ipa';fake_zip(app,p);return p
    def test_structure(self):
        r=audit(self.fx(),True);self.assertEqual(r['static'],'PASS');self.assertFalse(r['signature_verified']);self.assertFalse(r['device_playable'])
    def test_wrong_cpu(self):self.assertEqual(audit(self.fx(cpu=0x01000007))['static'],'FAIL')
    def test_simulator(self):self.assertEqual(audit(self.fx(platform=7))['static'],'FAIL')
    def test_unsigned(self):
        p=self.fx(signed=False);self.assertEqual(audit(p)['static'],'FAIL');self.assertEqual(audit(p,allow_unsigned=True)['static'],'PASS');self.assertFalse(audit(p,allow_unsigned=True)['signature_verified'])
    def test_bad_signature_blob(self):self.assertEqual(audit(self.fx(badblob=True))['static'],'FAIL')
    def test_mime_route(self):self.assertEqual(audit(self.fx(web=False),True)['static'],'FAIL')
    def test_permissions(self):
        app=make_app(self.r);p=self.r/'bad.ipa';fake_zip(app,p,False);self.assertEqual(audit(p)['static'],'FAIL')
    def test_traversal(self):
        app=make_app(self.r);p=self.r/'bad.ipa';fake_zip(app,p,extra='../untrusted');self.assertEqual(audit(p)['static'],'FAIL')
    def test_pack(self):
        app=make_app(self.r);p=self.r/'pack.ipa';r=package(app,p,True);self.assertEqual(r['static'],'PASS');self.assertTrue(p.is_file())
        with zipfile.ZipFile(p) as z:self.assertEqual(z.read('Payload/Example.app/Example'),(app/'Example').read_bytes())
        with self.assertRaises(ValueError):package(app,p,True)
    def test_unauthorized(self):
        app=make_app(self.r);p=self.r/'never.ipa'
        with self.assertRaises(ValueError):package(app,p,False)
        self.assertFalse(p.exists())
if __name__=='__main__':unittest.main(verbosity=2)