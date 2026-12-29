"""Positive and negative fixture tests for release_gate.py (not a game test suite)."""
import hashlib,json,subprocess,sys,tempfile,zipfile
from pathlib import Path

gate=Path(__file__).with_name("release_gate.py").resolve()
with tempfile.TemporaryDirectory() as tmp:
    r=Path(tmp)
    html='<html lang="zh-Hant"><head><link rel="stylesheet" href="style.css"></head><body><button data-testid="push">Push</button></body></html>'
    sim='def push(x,weight):\n    return x+1 if weight < 3 else x\n'
    test='from sim import push\nassert push(0,1)==1\nassert push(0,3)==0\n'
    (r/"index.html").write_text(html)
    (r/"style.css").write_text("body {color: white;}")
    (r/"sim.py").write_text(sim)
    (r/"test.py").write_text(test)
    (r/"protected.txt").write_text("keep")
    (r/"artifact.txt").write_text("game")
    def pack(value):
        with zipfile.ZipFile(r/"game.zip","w") as z:z.writestr("artifact.txt",value)
    pack("game")
    cfg={"required_files":["sim.py"],"protected_sha256":{"protected.txt":hashlib.sha256(b"keep").hexdigest()},
         "html":{"entry":"index.html","lang":"zh-Hant","testids":["push"],"offline":True},
         "zip":{"file":"game.zip","members":{"artifact.txt":"artifact.txt"}},
         "tests":{"behavior":[{"argv":[sys.executable,"test.py"]}],"runtime":[{"argv":[sys.executable,"test.py"]}]}}
    count=0
    def run(name,expected,mode="full",execute=True):
        global count
        (r/"gate.json").write_text(json.dumps(cfg))
        args=[sys.executable,str(gate),"--root",str(r),"--config",str(r/"gate.json"),"--mode",mode]
        if execute:args.append("--run-tests")
        p=subprocess.run(args,capture_output=True,text=True)
        assert p.returncode==expected,(name,p.returncode,p.stdout,p.stderr)
        count+=1
        print("PASS fixture:",name)
    run("baseline green",0)
    (r/"sim.py").write_text("def push(x,weight): return x+1\n")
    run("broken push red",1)
    (r/"sim.py").write_text(sim)
    run("restored push green",0)
    run("no execution authorization",2,execute=False)
    runtime=cfg["tests"].pop("runtime")
    run("runtime missing",2)
    cfg["tests"]["runtime"]=runtime
    run("fast explicitly scoped",0,"fast")
    (r/"index.html").write_text(html.replace('data-testid="push"','data-testid="wrong"'))
    run("required control missing",1)
    (r/"index.html").write_text(html.replace("style.css","https://example.org/style.css"))
    run("external URL",1)
    (r/"index.html").write_text(html)
    (r/"style.css").unlink()
    run("CSS dependency missing",1)
    (r/"style.css").write_text("body {}")
    (r/"protected.txt").write_text("changed")
    run("protected SHA changed",1)
    (r/"protected.txt").write_text("keep")
    pack("fake")
    run("ZIP payload diverges",1)
    pack("game")
    cfg["required_files"].append("../outside")
    run("path escape rejected",1)
    cfg["required_files"].pop()
    run("final static green",0,"static")
    print(f"{count}/13 fixtures PASS")
