# Kou流（KouFlow）

**v1.4 公開 Beta · MIT License**

> 不必背一堆 AI 指令。先記住 Kou、Go、Rush，剩下交給工作流引導。

A Chinese-first, portable AI workflow for research, coding, creative projects, verification and cost-aware collaboration.

繁體中文、可攜式 AI 工作流。以使用者真正想達到的結果為核心，透過按需載入、可重複使用的腳本和真實驗收，提高每次工作產出並減少不必要成本。適用軟體、網站、研究與一般工作；遊戲專精按需載入。

## 從零開始（3 步）

1. 到 [Releases](https://github.com/hhcomter/KouFlow/releases) 下載完整包；若要匯入 Skills，取出 skill-only ZIP。
2. 在你使用的 AI 中載入 kou-flow（或提供通用 Markdown），第一次輸入 /Kou。
3. 選一次適合自己的配置，之後直接用自然語言說需求。

| 記住這三個詞 | 能做什麼 |
|---|---|
| **Kou** | 跟著引導找到下一步 |
| **Go** | 接受最佳建議，向前完成一輪 |
| **Rush** | 用最少必要代理多角度研究、分工與統合 |

如果想看全部功能，問「Kou 有哪些指令？」即可。

## 安裝與啟動

- Codex：將 kou-flow 目錄放進專案 .agents/skills/，或個人 Skills 資料夾（依 Codex 版本，常見 ~/.agents/skills/ 或 ~/.codex/skills/），初次選取 Kou流或 $kou-flow。
- Claude Code：將同一 kou-flow 目錄放進 .claude/skills/，以 /kou-flow 啟動。
- 其他平台：若支援 Agent Skills，匯入相同資料夾或 ZIP；否則直接讀 SKILL.md 和需要的 references。
- 先說「使用 Kou流，/Kou」，首次引導配置，後續按上下文推薦技能。中文命令是語意別名，非保證宿主原生 slash 命令。

## 14 個核心入口

| 命令 | 目的 |
|---|---|
| /Kou | 萬用導航 |
| /Kou_領域展開 | 平台能力、模型、推理與預算配置 |
| /Kou_理解 | 釐清目標 |
| /Kou_深度搜索 | 查證、研究 |
| /Kou_佈局 | 確立風險與計畫 |
| /Kou_迭代 | 實作與改進 |
| /Kou_追查 | 重現、修正根因 |
| /Kou_審視 | 獨立審查 |
| /Kou_驗 | 真實驗收 |
| /Kou_對決 | 公平比較 |
| /Kou_交接 | 交付、接手 |
| /Kou_升級 | 經驗沉澱、規則機械化（no-prose） |
| /Kou_省 | 當下節省成本並完成工作 |
| /Kou_Rush | 省額度多代理並行、可視化與總決策 |

按需使用，不必每件小事跑全套。語意誤用時 AI 應確認實際意圖，必要才詢問。

## 測試

Python 3.9+，標準庫；不需外部模型 API。

- python kou-flow/scripts/kou_selftest.py
- python kou-flow/scripts/selftest.py

首發測試結果：38 項路由／配置測試、13 項驗收 fixture、21 項 IPA 工具 fixture（共 72 項）。精確命令、別名、配置防錯與驗收工具的測試，不代表不同 AI 宿主已經完成端到端實測，亦不保證固定 token 節省率。

## 來源

KouFlow 由 KOU 主導設計，結合實際使用者工作流與 Pstack 的方法。感謝 [Poteto / Lauren Tan](https://github.com/cursor/plugins/tree/main/pstack) 及 [Pstack 便攜鏡像](https://github.com/backnotprop/pstack)。參考版本 [dc8edf6](https://github.com/backnotprop/pstack/tree/dc8edf6e5e0dcff3bfd5ab6e4390916df0ad0c44)。採 MIT，保留原作者版權與授權聲明，見 [LICENSE](LICENSE) 及 kou-flow/LICENSE。本專案非 Pstack 官方分支或 OpenAI、Anthropic、xAI 官方產品，未包含任何私人遊戲工程、個人聊天紀錄或模型金鑰。

官方格式：https://agentskills.io/ ，https://learn.chatgpt.com/docs/build-skills 。

## iOS 移植專精（v1.1）

涉及 iPhone、IPA、Windows 本地跨平台、Switch/NX2Apple 或 Xbox 時自動讀取 ios-porting.md，按引擎/來源選對工具、迭代優化、封裝驗收。既有合法建置的 .app 可以在 Windows 打包為 IPA；Apple SDK 授權與正式簽名/裝置相容性需確認，不能保證任意遊戲無 Mac 原生建置。

- python kou-flow/scripts/ios_project_probe.py PROJECT
- python kou-flow/scripts/ipa_pack.py APP.app OUTPUT.ipa --confirm-authorized
- python kou-flow/scripts/ipa_audit.py OUTPUT.ipa
- python kou-flow/scripts/ios_selftest.py

所有工具均無下載、無簽名繞過、不改來源。合成 fixture 檢查不能代替真實 iPhone。參考 ios-porting.md 的官方來源；不要將個人遊戲、SDK 或秘密資訊放進開源專案。
## v1.2 單鍵循環

第一次 /Kou 配置後，同一個工作對話自然說話即可；不用反覆輸入指令。每次有實質成果後，AI 重用現有證據低成本復盤，提供最多兩個下一步、推薦與取捨；輸入 /Kou_Go（在已啟用且任務明確時也可以 Go、go go、繼續），採推薦完成下一個有界迭代。重大歧義或需權限時，只問一句；用戶說好、A/B 或不用即可。普通聊天、停止、沒必要再做時不啟動下一輪；Go 不是無限施工或外部操作授權。

## v1.3 Rush
輸入 /Kou_Rush 或在啟用的工作上下文說「衝」「沖」「Rush」。可以從零開始；有既有目標則從現況找方向。主代理先評估值不值得分工，通常 2–3 個必要切片；單人更省則不派人。真正代理進度／輕量看板、證據去重、統合與驗收。沒有代理工具時明說依序完成，沒有用量資料不宣稱固定節省率。Go 是推薦下一輪；Rush 是一次高效並行波次。來源與操作實例見 kou-flow/references/rush.md。

## v1.4 溫柔啟動
Kou流預設採自然、有耐心的大姐姐式回話；先接住需求再執行，尊重個人語氣偏好，不犧牲客觀判斷或浪費 token。
