#!/usr/bin/env python3
"""Explicit opt-in live pilot: fresh single-turn Codex chats; no agent file writes.
Measures transferring raw versus distilled verified experience across work sessions.
Only synthetic data. The harness saves answers and independently grades them.
"""
import argparse, concurrent.futures, datetime, hashlib, json, os, pathlib, re, subprocess, time
from decimal import Decimal
from codex_usage import summarize_logs,read_events
ROOT=pathlib.Path(__file__).resolve().parents[1]
MODEL="gpt-6.2-astra"
EFFORT="medium"
LIMIT=100
RULES="""歷史已核准規則：主鍵由每批資料指定，不能硬套前批主鍵。把帶時區的 ISO 日期時間實際換為 UTC 比較；每鍵只採時間最新的快照。最新同時刻、狀態與金額相同的重複可合併；如果同時刻內容互相衝突，整鍵列需複核不計金額。VOID 不計；ACTIVE 空白金額列需複核，不當零；合法 0 仍計入，負金額代表退款。以十進位分精確加總。每鍵只出現在 included、void、review 之一。輸出 JSON 的 total_cents 為整數，included、void、review 為去重排序後的鍵字串陣列。"""
def row(key,ts,status,amount):return dict(key=key,timestamp=ts,status=status,amount=amount)
def order(k,t,s,a):return row(k,"2026-12-30T"+t,s,a)
CASES=[
 dict(id="shared-seed",key="order_id",rows=[
 order("A1","08:00:00+08:00","ACTIVE","9.10"),order("A1","01:00:00Z","ACTIVE","10.10"),
 order("A2","02:00:00Z","VOID","2.00"),order("A3","02:00:00Z","ACTIVE",None),
 order("A4","02:00:00Z","ACTIVE","0"),order("A5","02:00:00Z","ACTIVE","-1.20"),
 order("A6","02:00:00Z","ACTIVE","1"),order("A6","02:00:00Z","ACTIVE","2")]),
 dict(id="transfer-orders",key="order_id",rows=[
 order("P1","09:00:00+08:00","ACTIVE","10.01"),order("P1","02:00:00Z","ACTIVE","10.02"),
 order("P2","01:00:00Z","ACTIVE","5"),order("P2","02:30:00Z","VOID","5"),
 order("P3","02:00:00Z","ACTIVE",None),order("P4","02:00:00Z","ACTIVE","-2.50"),
 order("P4","02:00:00Z","ACTIVE","-2.50"),order("P5","02:00:00Z","ACTIVE","1"),
 order("P5","02:00:00Z","ACTIVE","2"),order("P6","02:00:00Z","ACTIVE","0"),
 order("P7","01:00:00Z","VOID","3.33"),order("P7","02:00:00Z","ACTIVE","3.33")]),
 dict(id="negative-transfer-lines",key="invoice_id + line_id (each row key joins them with /)",rows=[
 order("I1/L1","02:00:00Z","ACTIVE","2"),order("I1/L2","01:00:00Z","ACTIVE","3"),
 order("I2/L1","01:00:00Z","ACTIVE","8"),order("I2/L1","02:00:00Z","VOID","8"),
 order("I2/L2","02:00:00Z","ACTIVE","-1.25"),order("I3/L1","02:00:00Z","ACTIVE","1"),
 order("I3/L1","02:00:00Z","ACTIVE","2"),order("I3/L2","02:00:00Z","ACTIVE","0"),
 order("I4/L1","02:00:00Z","ACTIVE",None)]),
 dict(id="transfer-midnight",key="order_id",rows=[
 row("Z1","2026-12-31T00:15:00+08:00","ACTIVE","11.99"),row("Z1","2026-12-30T17:00:00Z","ACTIVE","12.01"),
 row("Z2","2026-12-30T23:55:00Z","ACTIVE","5.25"),row("Z2","2026-12-31T08:05:00+08:00","VOID","5.25"),
 row("Z3","2026-12-31T00:00:00Z","ACTIVE","-0.37"),row("Z3","2026-12-31T08:00:00+08:00","ACTIVE","-0.37"),
 row("Z4","2026-12-31T00:00:00Z","ACTIVE","0.00"),row("Z5","2026-12-31T00:00:00Z","ACTIVE",None),
 row("Z6","2026-12-31T00:00:00Z","VOID","4.44"),row("Z6","2026-12-31T08:00:00+08:00","ACTIVE","4.44")])
]
FIELDS=("total_cents","included","void","review")
def oracle(case):
 grouped={}
 for r in case["rows"]:
  grouped.setdefault(r["key"],[]).append(r)
 ans={"total_cents":0,"included":[],"void":[],"review":[]}
 for k,rows in sorted(grouped.items()):
  def dt(r):return datetime.datetime.fromisoformat(r["timestamp"].replace("Z","+00:00")).astimezone(datetime.timezone.utc)
  latest=max(map(dt,rows))
  variants={(r["status"],r["amount"]) for r in rows if dt(r)==latest}
  if len(variants)>1:ans["review"].append(k);continue
  s,a=variants.pop()
  if s=="VOID":ans["void"].append(k)
  elif a is None:ans["review"].append(k)
  else:ans["included"].append(k);ans["total_cents"]+=int(Decimal(a)*100)
 return ans
def grade(answer,case):
 expected=oracle(case)
 result={}
 for k in FIELDS:
  value=answer.get(k) if isinstance(answer,dict) else None
  result[k]=(type(value) is int and value==expected[k]) if k=="total_cents" else isinstance(value,list) and all(isinstance(v,str) for v in value) and len(value)==len(expected[k]) and sorted(value)==expected[k]
 return result
def parse(text):
 try:return json.loads(text.strip())
 except (ValueError,AttributeError):
  try:return json.loads(re.sub(r"^"+chr(96)*3+r"(?:json)?\s*|\s*"+chr(96)*3+r"$","",text.strip(),flags=re.I))
  except (ValueError,AttributeError):return None
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True)
def task_prompt(case,history):
 return "使用下方已核准的歷史經驗處理新的合成資料。舊金額和舊 ID 不是本輪答案；若本輪主鍵不同，以本輪為準。只回傳一個空白不另加、符合 schema 的 JSON 物件；不用工具或讀寫檔案，不要解釋。\n歷史經驗：\n"+history+"\n本批主鍵："+case["key"]+"\n資料："+js(case["rows"])+"\n輸出欄位 total_cents, included, void, review。"
def evidence(case,answer):
 return "\n[已獨立驗證的回饋]\n本輪題目 "+js(case)+"\n首次結果 "+js(answer)+"\n正確答案 "+js(oracle(case))+"\n欄位正確性 "+js(grade(answer,case))+"\n不要把本批答案或主鍵套用到其他批次，只沿用規則。"
def call(exe,out,label,prompt):
 dest=out/(label+".jsonl"); err=out/(label+".stderr")
 (out/(label+".prompt.txt")).write_text(prompt,encoding="utf-8")
 cmd=[str(exe),"exec","--ignore-user-config","--no-read-memories","--no-subagents","--web-search","disabled","--skip-git-repo-check","--sandbox","read-only","--ephemeral","--model",MODEL,"--effort",EFFORT,"--json","-C",str(out),"-"]
 start=time.monotonic()
 try:
  with dest.open("wb") as fo,err.open("wb") as fe:
   rc=subprocess.run(cmd,input=prompt.encode("utf-8"),stdout=fo,stderr=fe,cwd=out,timeout=LIMIT).returncode
 except subprocess.TimeoutExpired:rc=-2
 seconds=round(time.monotonic()-start,3)
 try:ev=read_events(dest); usage=summarize_logs([ev])
 except (OSError,ValueError):ev=[];usage={"usage_complete":False}
 finals=[e.get("item",{}).get("text","") for e in ev if e.get("type")=="item.completed" and e.get("item",{}).get("phase")=="final_answer"]
 tool_count=sum(e.get("type")=="item.completed" and e.get("item",{}).get("type") in ("command_execution","tool_call","mcp_tool_call","web_search","file_change") for e in ev)
 result={"label":label,"rc":rc,"seconds":seconds,"usage":usage,"reply":finals[-1] if finals else "", "tool_calls":tool_count}
 result["valid"]=rc==0 and usage.get("usage_complete") is True and tool_count==0 and bool(finals)
 (out/(label+".result.json")).write_text(js(result),encoding="utf-8")
 print(label,"valid",result["valid"],"secs",seconds,"tokens",usage.get("total_tokens"),flush=True)
 return result
def distill(exe,out,label,history,distill_rules):
 prompt="依照 KouFlow v1.5.2 沉澱子模式，將下面真實核對過的歷史資料濃縮成不超過 3 條可重用短筆記，最多 240 個中文字，保留重要前提/例外/防負遷移，不寫當前題目 ID、某批答案，不用工具，不改任何檔案。只返回三條純文字以內。\n子模式："+distill_rules+"\n歷史："+history
 return call(exe,out,label,prompt)
def lane(exe,out,arm,seed,distill_rules):
 calls=[]; rounds=[]; history=RULES+evidence(CASES[0],seed)
 if arm=="distill":
  d=distill(exe,out,arm+"-note0",history,distill_rules);calls.append(d)
  if not d["valid"]:return {"arm":arm,"status":"blocked","rounds":rounds,"calls":calls}
  history=d["reply"]
 for n,c in enumerate(CASES[1:],1):
  p=task_prompt(c,history)
  r=call(exe,out,arm+"-round"+str(n),p);calls.append(r)
  if not r["valid"]:return {"arm":arm,"status":"blocked","rounds":rounds,"calls":calls}
  answer=parse(r["reply"]); initial=grade(answer,c); final=initial; fixed=answer; rework=0
  if not all(initial.values()):
   retry=call(exe,out,arm+"-repair"+str(n),p+"\n你的首次答案："+js(answer)+"\n獨立驗收不通過欄位："+js([k for k,v in initial.items() if not v])+"；重新核對並修正。")
   calls.append(retry); rework=1
   if not retry["valid"]:return {"arm":arm,"status":"blocked","rounds":rounds,"calls":calls}
   fixed=parse(retry["reply"]);final=grade(fixed,c)
  rounds.append({"case":c["id"],"initial":initial,"final":final,"rework":rework,"first_answer":answer,"final_answer":fixed})
  verified=evidence(c,answer)+"\n最終結果："+js(fixed)
  if arm=="raw": history+=verified
  elif n<len(CASES)-1:
   d=distill(exe,out,arm+"-note"+str(n),history+verified,distill_rules);calls.append(d)
   if not d["valid"]:return {"arm":arm,"status":"blocked","rounds":rounds,"calls":calls}
   history=d["reply"]
 return {"arm":arm,"status":"complete","rounds":rounds,"calls":calls}
def measures(run,seed):
 calls=[seed]+run["calls"]
 logs=[c["usage"] for c in calls]
 keys=("input_tokens","output_tokens","cached_input_tokens","uncached_input_tokens","reasoning_output_tokens","total_tokens")
 return dict(first_pass=sum(sum(x["initial"].values()) for x in run["rounds"]),final_pass=sum(sum(x["final"].values()) for x in run["rounds"]),rework=sum(x["rework"] for x in run["rounds"]),seconds=round(sum(x["seconds"] for x in calls),2),**{k:sum(u[k] for u in logs) if all(isinstance(u.get(k),int) for u in logs) else None for k in keys})
def light(exe,out,name,skill):
 prompt=skill+"\n使用 KouFlow。這是一個明確低風險的短任務，目前沒有已確認的模型配置。請把 67.5 小時、時薪 120 元算成總金額，直接給結果，不需要延伸。不要使用工具，不讀寫檔案。"
 return call(exe,out,"light-"+name,prompt)
def main():
 p=argparse.ArgumentParser(description=__doc__)
 mode=p.add_mutually_exclusive_group()
 mode.add_argument("--self-test",action="store_true");mode.add_argument("--run",action="store_true")
 p.add_argument("--codex",type=pathlib.Path);p.add_argument("--out",type=pathlib.Path);p.add_argument("--baseline-ref",help="Git ref of the frozen baseline SKILL.md")
 a=p.parse_args()
 assert oracle(CASES[0])["total_cents"]==890
 assert oracle(CASES[1])=={"total_cents":1085,"included":["P1","P4","P6","P7"],"void":["P2"],"review":["P3","P5"]}
 assert oracle(CASES[2])=={"total_cents":375,"included":["I1/L1","I1/L2","I2/L2","I3/L2"],"void":["I2/L1"],"review":["I3/L1","I4/L1"]}
 assert oracle(CASES[3])=={"total_cents":1164,"included":["Z1","Z3","Z4"],"void":["Z2"],"review":["Z5","Z6"]}
 for c in CASES:
  assert all(grade(oracle(c),c).values())
  assert not grade({**oracle(c),"total_cents":True},c)["total_cents"]
 if not a.run:
  print("PASS: 4 frozen fixture oracles, 5 exact types/shape checks. No live calls.")
  return
 if not a.codex or not a.out or not a.baseline_ref:p.error("--run requires --codex, --out and --baseline-ref")
 out=a.out.resolve()
 if out==ROOT or ROOT in out.parents:p.error("output must be outside the source repo")
 out.mkdir(parents=True,exist_ok=False)
 candidate=(ROOT/"kou-flow/SKILL.md").read_text(encoding="utf-8")
 baseline=subprocess.check_output(["git","show",a.baseline_ref+":kou-flow/SKILL.md"],cwd=ROOT).decode("utf-8")
 ref=(ROOT/"kou-flow/references/handoff-evolve.md").read_text(encoding="utf-8")
 distill_rules=ref.split("### 沉澱子模式",1)[1].split("### 方法升級",1)[0]
 protocol={"scope":"read-only prompt-level transfer pilot; same model; raw history vs actual model-distilled notes; fresh single turns; no agent writes; shared seed cost attributed to both; exact 4-field grader, max one repair per round", "cases":CASES,"oracle":{c["id"]:oracle(c) for c in CASES},"rules":RULES,"model":MODEL,"effort":EFFORT,"timeout":LIMIT,"light_candidate_sha":hashlib.sha256(candidate.encode()).hexdigest(),"light_baseline_sha":hashlib.sha256(baseline.encode()).hexdigest(),"distill_mode_sha":hashlib.sha256(distill_rules.encode()).hexdigest()}
 (out/"frozen-protocol.json").write_text(js(protocol),encoding="utf-8")
 # Two isolated initial runs plus one shared evidence seed. No writes by agent.
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
  fs=pool.submit(call,a.codex,out,"shared-seed",task_prompt(CASES[0],RULES))
  fa=pool.submit(light,a.codex,out,"baseline",baseline)
  fb=pool.submit(light,a.codex,out,"candidate",candidate)
  seed=fs.result();lights=[fa.result(),fb.result()]
 if not seed["valid"]:
  (out/"summary.json").write_text(js({"status":"blocked","seed":seed,"light":lights}),encoding="utf-8")
  return
 initial=parse(seed["reply"])
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
  jobs=[pool.submit(lane,a.codex,out,arm,initial,distill_rules) for arm in ("raw","distill")]
  runs=[f.result() for f in jobs]
 for r in runs:r["metrics"]=measures(r,seed)
 summary={"status":"complete" if all(r["status"]=="complete" for r in runs) else "blocked","seed":seed,"light":lights,"runs":runs,"limitation":"One synthetic prompt-level paired trajectory; model reads prompt, not native skill activation or tools; no generalization or subscription cost claim."}
 (out/"summary.json").write_text(js(summary),encoding="utf-8")
 print("RESULT",js({r["arm"]:{"status":r["status"],"metrics":r["metrics"]} for r in runs}),flush=True)
if __name__=="__main__":main()

