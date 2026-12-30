# KouFlow paired benchmark / 可重跑的盲測

**This is benchmark infrastructure, not measured results.** Offline summaries and self-tests never launch model calls. The live distill pilot only launches model calls when the maintainer explicitly passes `--run`; use it only when separately choosing to test efficiency.

## 怎麼驗（共八題）

1. 先固定 [cases.json](cases.json)：日常兩題、軟體兩題、創意、遊戲、辦公對帳及虛擬資產 Bot 各一題。每題同一份初始需求、附件及追加指令，控制組不用 KouFlow，實驗組用欲測的 KouFlow 版。先把 [rubrics.json](rubrics.json) 鎖定，不把評分答案給開發代理。兩組同時開新會話、獨立工作區，不共享結果，也不得多加人工提示。僅在交出初稿後提供固定追加需求；未交出亦在預先約定的時間提供，兩組相同。
2. 固定真正實際使用的模型、推理、Fast、宿主、工具/子代理權限與每題時間上限。以相同冷啟動方式開始；首次安裝若需測量應另設題，不混入日常使用成本。初稿至追加需求的等待若無法同步，要事前採相同安排；外部中斷明示，必要時重跑同一對，不只替表現差的組別重跑。
3. 兩組成果皆交付後封存，隱藏組別並由獨立人員按 rubric 實際驗收，記錄證據位置。必過條件全過才填 required_pass=true，未實測不得填 true；如可見輸出洩漏組別則 blind=false。兩者都完成、分數各至少 80 且差分不超過題目預定 5 分，才比較效率。不因省成本降低驗收。
4. 每個任務完成後記錄總經過時間（包括技能載入、研究、協調、全部主/子代理、測試、最後整合、返工），人工介入次數（固定追加句不算），返工輪數。評審本身成本另列，不算工作組成本。不能用文字長度、檔案大小、工具次數、速度感受估算 token。
5. 記錄實際宿主提供的 input/output token；每次主代理、子代理、外部 AI 工具、失敗重試、返工只計一次。若宿主給可靠的全任務 aggregate，僅記一筆，不與明細相加；Codex `turn.completed.usage` 在獨立 resume 進程可能是 thread 累計值，使用 `scripts/codex_usage.py` 依同一 thread 最後可靠總值合計，遇重置或缺失標未知（[官方說明](https://github.com/openai/codex/issues/33189)）。有任一缺失就 usage_complete=false，總額為 null。Cached input 與 reasoning output 是父項子集（供應商不同口徑先正規化），不另加一次。保留來源與時間，若無真實遙測，留 null。外部非 AI 工具成本及評審成本另記原始證據，不硬換算。
6. 依下方欄位填一個 JSON，每題一對且 trial 從 1 起。先跑八對探索；如需確認趨勢，再用各題 3 個獨立、匹配試驗，對比成對節省比例的中位數，同時公佈品質、失敗及未知數。不能挑最好一輪、把未知填 0 或擅自推廣到其他模型/宿主。

## 記錄與彙整

從 [record.template.json](record.template.json) 複製一份新紀錄，將 cases.json 對應的 case_id 與 trial 填入。固定 settings：model（實際名稱）、reasoning、fast（布林或明確不支援時 unsupported）、platform、toolset（可使用的工具/代理列表；沒有則空列表）、initial_hash／followup_hash（共同需求/附件與追加指令的 SHA-256）、time_limit_seconds。可以另加已固定的環境/資源欄位，兩邊需一致。不能驗證的設定填 null 或 unknown，不會視為匹配。兩邊 actual settings 有差異時留下實際值，不改成看似一致。 加入可選資源設定時，其巢狀欄位也必須已知；兩邊相同的 null、unknown 或 inherit 不代表已匹配。未報錯但不相容的紀錄會保留為排除配對。

quality.status=completed 表示真實交付已驗；其餘 failed/blocked/timeout 皆不參與效率比較。quality.blind、required_pass、score（0–100）和 evidence（可選）由評審填寫。評審不知道 A/B 身份、成本或模型提速結果。

時間限制以凍結的 cases.json 為準，不准在兩組紀錄中一起改大；不符標為 case_budget_mismatch。若事先自訂測題或時間預算，另存一份 cases.json、rubrics.json 並在執行前固定（兩者 case ID 必須一致），使用 --cases 與 --rubrics 明確選用；不可在取得成果後更改。不能驗證兩組真的遵循紀錄時，仍不得主張節省。

在 repo 根目錄執行：

```sh
python scripts/benchmark_summary.py path/to/runs.json
python scripts/benchmark_selftest.py
# Optional custom cases and rubric, frozen before the runs:
# python scripts/benchmark_summary.py path/to/runs.json --cases custom-cases.json --rubrics custom-rubrics.json
```

輸出標準 JSON（非 ASCII 字元可能以逸出形式呈現、JSON 解析後文字不變），逐對保留狀態及基線／實驗成本；摘要僅列符合條件的成對中位數，並公布配對數。正值代表 KouFlow 觀察到較少的 token/時間，負值代表較多。不可將少數可比較資料當全部樣本。沒有有效數據時是 null，不是 0% 節省。腳本不評估實際產物、也不查供應商帳單；來源和盲評需人或真工具確認。

## English quick start

Give both arms the same brief, fixture inputs, fixed follow-up, real model/reasoning/Fast, available tools and time budget. Isolate chats and outputs. Hide arm identity from the judge and use the frozen rubric. Record elapsed wall time including rework and coordination. Record actual non-overlapping native token usage for all workers, or mark it unknown. Run the offline summarizer; only quality-matched completed pairs enter efficiency aggregates, and incomplete runs remain visible. These six cases are an exploratory test set, not proof of universal savings.

## 沉澱跨會話探索試驗

`python scripts/distill_pilot.py --self-test` 只驗固定合成資料與盲評，不呼叫 AI。實際試驗需明確 `--run --codex <CLI> --out <獨立輸出目錄> --baseline-ref <之前候選提交>`，使用固定模型、新單次對話及唯讀環境；兩組從同一已驗證初始經驗開始，原文/沉澱筆記為唯一處理差異。先固定協議與答案，不向參試模型提供本輪答案；每題最多一次修正，保留首答/最終分、修正次數、實際遙測，將產生筆記成本計入。只衡量合成資料判斷與跨會話經驗轉移；非完整代理工具、實機或程式開發驗收。單一樣本不發布節省百分比結論。

精簡核心的 A/B 探索另見 [lean-pilot-v1.5.2.md](lean-pilot-v1.5.2.md)；`scripts/lean_pilot.py --self-test` 不消耗模型，`--run` 明確提供 CLI、獨立輸出及 baseline ref 才做實際比較。