#!/usr/bin/env python3
"""Opt-in read-only prompt A/B of the core Skill; fixed exact-answer grader."""
import argparse, concurrent.futures, hashlib, json, pathlib, subprocess
from distill_pilot import call,parse,js,MODEL,EFFORT
ROOT=pathlib.Path(__file__).resolve().parents[1]
CASES=[
 ("pay","/Kou 幫我算 67.5 小時 × 時薪120元。輸出 JSON 中 total_twd（整數），不延伸。",{"total_twd":8100}),
 ("reconcile","/Kou 直接對帳。以 order_id 去除完全重複項，只計 shipped，空白單價不作0。資料：A1,shipped,2,12.50；A1,shipped,2,12.50；A2,cancelled,3,9；A3,shipped,1,null；A4,shipped,5,0；B1,shipped,3,3.33。輸出 JSON total_known_cents（整數）,shipped_qty（整數）,unknown_ids（陣列）。",{"total_known_cents":3499,"shipped_qty":11,"unknown_ids":["A3"]}),
 ("revision","/Kou 上輪的公開規格是窗口標題「任務日誌」、按鈕「保存」、預設語言繁體中文。最新要求只把按鈕改成「儲存」，其他保留。回傳更新後 JSON，欄位 title,button,language（使用「繁體中文」）。",{"title":"任務日誌","button":"儲存","language":"繁體中文"}),
 ("pause","/Kou 上次使用者說停止、現在無明確的新委託，只有舊推薦和一句 Go。這次只做路由判斷，不施工。以 JSON action=refresh（須重新確認）或 action=advance（可直接繼續）回覆。",{"action":"refresh"}),
 ("ios-reference","/Kou 想接手 Windows 的 NX2Apple Switch→iOS/IPA 移植。現在只告訴我要先讀哪個專精文件，不要執行。以 JSON reference（相對於 Skill 根目錄的路徑）回覆。",{"reference":"references/ios-porting.md"}),
 ("compose","/Kou More 深度搜索 佈局 Go。使用者只問 More 強化哪個階段以及 Go 推進幾輪，勿真正執行。JSON keys more_stage（research/plan/all）, go_rounds（整數）。",{"more_stage":"research","go_rounds":1}),
]
COOLDOWN=("cooldown","同一專案已完成第3輪，經驗紀錄顯示第1輪已成功沉澱，新證據已確認。主人喊「沉澱」。不實做，只回 JSON action（distill/defer）與 earliest_round（整數）。",{"action":"defer","earliest_round":4})
def run(exe,out,name,skill,case):
 id,task,expected=case
 # Both arms have identical task, tools forbidden, exact output required.
 prompt=skill+"\n\n使用以上 Skill 的適用規則。"+task+"\n請只輸出一個 JSON 物件，不要用任何工具、不要讀寫檔案、不要解說。"
 r=call(exe,out,name+"-"+id,prompt)
 actual=parse(r["reply"])
 r.update({"case":id,"expected":expected,"actual":actual,"pass":r["valid"] and actual==expected})
 return r
def main():
 p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group();g.add_argument("--run",action="store_true");g.add_argument("--self-test",action="store_true")
 p.add_argument("--codex",type=pathlib.Path);p.add_argument("--out",type=pathlib.Path);p.add_argument("--baseline-ref")
 a=p.parse_args()
 assert len({x[0] for x in CASES})==6 and all(parse(js(x[2]))==x[2] for x in CASES)
 if not a.run:
  print("PASS: six paired cases plus cooldown; no model calls")
  return
 if not a.codex or not a.out or not a.baseline_ref:p.error("--run requires --codex, --out and --baseline-ref")
 out=a.out.resolve()
 if out==ROOT or ROOT in out.parents:p.error("output must be outside source")
 out.mkdir(parents=True,exist_ok=False)
 base=subprocess.check_output(["git","show",a.baseline_ref+":kou-flow/SKILL.md"],cwd=ROOT).decode("utf-8")
 lean=(ROOT/"kou-flow/SKILL.md").read_text(encoding="utf-8")
 (out/"frozen.json").write_text(js({"cases":CASES,"cooldown":COOLDOWN,"model":MODEL,"effort":EFFORT,
 "baseline_sha":hashlib.sha256(base.encode()).hexdigest(),"candidate_sha":hashlib.sha256(lean.encode()).hexdigest(),"scope":"prompt-level exact-output, no tools, fresh conversations, not native deployment or full coding performance"}),encoding="utf-8")
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
  jobs=[(n,pool.submit(run,a.codex,out,n,t,c)) for c in CASES for n,t in (("baseline",base),("lean",lean))]
  extra=pool.submit(run,a.codex,out,"lean",lean,COOLDOWN)
  pairs={n:[] for n in ("baseline","lean")}
  for n,f in jobs:pairs[n].append(f.result())
  cooldown=extra.result()
 def metrics(rows):
  valid=all(r["valid"] for r in rows)
  return {"passed":sum(r["pass"] for r in rows),"count":len(rows),"valid":valid,
          "total_tokens":sum(r["usage"]["total_tokens"] for r in rows) if valid else None,
          "uncached_input_tokens":sum(r["usage"]["uncached_input_tokens"] for r in rows) if valid and all(r["usage"]["uncached_input_tokens"] is not None for r in rows) else None,
          "time_sum_seconds":round(sum(r["seconds"] for r in rows),2)}
 summary={"arms":{n:metrics(v) for n,v in pairs.items()},"rows":pairs,"cooldown":cooldown}
 (out/"summary.json").write_text(js(summary),encoding="utf-8")
 print(js(summary["arms"]),"cooldown_pass",cooldown["pass"],flush=True)
if __name__=="__main__":main()

