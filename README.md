<p align="center">
  <img src="assets/kouflow-hero.jpg" alt="KouFlow | KOU · GO · RUSH | Think in goals. Ship with evidence." width="100%">
</p>
<h1 align="center">KouFlow · Kou流</h1>
<p align="center"><strong>Think in goals. Work in flows. Ship with evidence.</strong></p>
<p align="center"><a href="https://github.com/hhcomter/KouFlow/releases"><img src="https://img.shields.io/github/v/release/hhcomter/KouFlow?include_prereleases&amp;label=Beta&amp;color=7958a0" alt="Beta release"></a> <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-6c91bf" alt="MIT License"></a> <img src="https://img.shields.io/badge/test%20suites-9%20passing-249c81" alt="9 deterministic suites passing"></p>
<p align="center"><a href="https://github.com/hhcomter/KouFlow/releases">Download Beta</a> · <a href="LICENSE">MIT License</a> · <a href="#中文繁體簡體皆可">中文 ↓</a></p>

## English

**What if working with AI felt less like memorizing commands and more like having a capable teammate who knows what to do next?**

KouFlow is an open-source, Chinese-first, portable Agent Skill for turning ideas into verified results. It brings together goal discovery, research, implementation, debugging, independent review, delivery, and continuous learning. Built for people who want to get things done, not spend their time managing AI.

Start with just three words:

| Command | What happens |
| --- | --- |
| **Kou** | Find your next move, even when you don't know where to start. |
| **Go** | Pick the recommended path and execute one meaningful iteration. |
| **Rush** | Organize only the agents that add value, work in parallel where possible, and bring their evidence back to one decision-maker. |

No massive command manual required. Talk naturally in your active work session. When a decision truly needs you, KouFlow explains the trade-off and asks a short question.

### New in 1.5 • Compose your workflow

**Language support (v1.5.1):** Traditional and Simplified Chinese command aliases work interchangeably, including mixed-script chains. Responses follow the user’s language preference. English aliases are unchanged.

<p align="center"><img src="assets/kouflow-1.5-compose.png" alt="More brightens Research only; All More brightens Research, Plan and Go" width="100%"></p>

Combine existing capabilities in one natural request. For example: `/Kou 深度搜索 Rush 佈局 Go` means research with a bounded parallel review where useful, plan from that evidence, then execute one authorized round. Use a colon to add your goal, or rely on the current task.

| Try it | What gets stronger |
| --- | --- |
| `/Kou More 深度搜索 佈局 Go` | Research only |
| `/Kou 深度搜索 More 佈局 Go` | Planning only |
| `/Kou All More 深度搜索 佈局 Go` | Every stage in this one chain |

More is **prefix-only and temporary**: spend additional effort only where it matters; never compound repeated synonyms, silently buy quota or change permanent settings. Putting `/Kou` after your feedback now works too. No mandatory command memorization.

### Why try KouFlow?

- **One workflow, many tasks:** software, research, creative work, game prototypes and everyday projects.
- **Human-friendly by design:** warm, patient guidance, natural language, and short recommendations rather than endless menus.
- **Cost-aware collaboration:** choose the smallest effective model, context, tool or team; spend more only where it helps. Rush shows real agent roles and progress, not invented activity.
- **Learn from mistakes:** use `/Kou_犯錯` (an alias of Upgrade) to turn recurring mistakes into reproducible regression checks, tests or executable safeguards instead of piling up Markdown.
- **Evidence over promises:** distinguish what passed, what failed, and what could not be tested. Reuse existing work and deliver reversible, verified changes.
- **Portable and extensible:** the same Skill can run in compatible agent environments. Game development, iOS porting, office/product planning, and additional specialist guidance are loaded only when relevant.

### One-line install (Skills CLI)

```sh
npx skills add hhcomter/KouFlow --skill kou-flow
```

Verified that the CLI discovers and installs KouFlow v1.4.1 into a fresh Codex project. For other platforms, select your available agent when prompted. The CLI is maintained by [Vercel Skills](https://skills.sh/docs); it may collect anonymous install telemetry unless disabled.
### Try it in 60 seconds

1. Choose the appropriate [release asset](https://github.com/hhcomter/KouFlow/releases): skill-only ZIP for a native Skill host, universal Markdown for chat-only AI, or full ZIP for source and test tools. These are separate downloads.
2. Install or load the `kou-flow` folder in your agent. In universal Markdown, references point to the embedded modules; scripts require a compatible host.
3. Say **Kou** (or `/Kou`), choose your configuration once, and describe your goal in one sentence. Later, simply say **Go** or **Rush**.

Example:

> I want to create a small playable prototype, but I'm not sure what it should be. Kou.
> Go.
> Rush — investigate how the physics and UI could be improved without wasting tokens.

### Installation

| Environment | How to start |
| --- | --- |
| Codex | Put `kou-flow` in the supported project or personal Skills directory (commonly `.agents/skills/` or `.codex/skills/`, depending on the host). Select `$kou-flow` and say `/Kou`. |
| Claude Code | Put the same folder in `.claude/skills/` and activate `/kou-flow`, then say `/Kou`. |
| Other Agent Skills hosts | Import the skill folder or skill-only ZIP using the host's skill manager. |
| Chat-only AI | Provide the universal Markdown file and ask the AI to use it for the task. |

The commands are semantic aliases interpreted by the loaded Skill, not guaranteed native slash commands on every platform. After an update, explicitly re-read the installed version and file path; if the host cannot refresh an existing conversation, hand off the current work into a fresh conversation. A successful ZIP import does not prove live activation.

### Reliability and evaluation
- Before upgrading, validate the published archive checksum, stage it separately, and preserve the previous version and project configuration. Native skill managers may use their own import path; verify the version actually loaded.
- The [verification workflow](.github/workflows/verify.yml) checks deterministic suites and package construction on a Windows/Linux/macOS matrix. A failed check blocks a verified release; workflow status is not a live AI capability test.
- [Reproducible benchmark cases](evals/) compare real outputs on matched models and task budgets. Quality comes first; report unknown token usage as unknown.

### Quality and scope

**Safe by default, evolvable by design.** Daily commands never rewrite the installed skill. Skill changes use an isolated candidate, integrity checks, a versioned release and a rollback copy. Universal builds include all Markdown modules; guard checks are not OS sandboxing.

The baseline v1.4.2 Beta passed **92 deterministic tool and fixture tests**. v1.5.0 passed **245 deterministic tool and fixture checks across nine suites on the development Windows environment**; v1.5.1 passes the same nine suites with additional bilingual regression checks. The v1.4.3 [paired exploratory smoke check](evals/smoke-v1.4.3.md) also passed the initial specialist tasks in both arms; no measured savings are claimed. Run all suites below. These do not prove an LLM's behavior on every platform, actual device compatibility, or a fixed token-saving percentage. KouFlow adapts to the tools and permissions that really exist; it never creates new model access, quota, or signing capabilities.

Run the tests locally with Python 3.9+:

```sh
python scripts/run_selftests.py
```

---

## 中文（繁體／簡體皆可）

**语言支持 / 語言支援（v1.5.1）：** 繁体、简体均可输入，指令可混用，例如 `/Kou 开灯 查证 规划 验收 Go`；不要求转换成繁体，回复语言依用户偏好。

**如果和 AI 一起工作，不再需要背一堆指令，也不用每次從頭解釋，只要說出你想完成的事情呢？**

Kou流 是一套開源、中文友善、可攜式 AI 工作流 Skill。把想法變成可驗證的成果，讓 AI 幫你理解、研究、執行、找錯、驗收、交付，並將經驗沉澱成下一次就能使用的方法。

**不用變成提示詞專家，照樣能讓 AI 開工。** 先記住三個詞：

| 指令 | 它會做什麼 |
| --- | --- |
| **Kou** | 不知道下一步或腦袋一片空白？幫你找到方向。 |
| **Go** | 自動採用最佳可行建議，完成一輪有價值的迭代。 |
| **Rush** | 以最少必要代理多角度分工，呈現真實進度，由主代理統合證據並做決策。 |

同一個工作對話啟用後，可以直接用自然語言交辦，不必一句話帶一個指令。遇到真正需要你決定的事，AI 才會用白話提出簡短的選擇。

### 1.5 新功能｜組合招式與精準加強

不用多背指令，你可以直接組合：

`/kou 深度搜索 rush 佈局 go`

它會先深入研究（需要時 Rush 多視角協作），再依證據佈局，最後 Go 推進一輪。若你寫「你的影片故事不好看/kou」，句尾一樣能辨認。

| 指令 | 臨時加強範圍 |
| --- | --- |
| `/kou more 深度搜索 佈局 go` | 只加強深度搜索 |
| `/kou 深度搜索 more 佈局 go` | 只加強佈局 |
| `/kou all more 深度搜索 佈局 go` | 本次整組全部加強 |
| `/kou 加大 rush more 深度搜索 升級` | 加強研究一次，Rush 協作，正常升級 |

More／更多／加強／加大只作用在後面那一個階段；All More／全部 加強才涵蓋整組。完成恢復原設定，不自動購買額度、不擴張授權。更多用法看 [組合與 More](kou-flow/references/composition.md)。

### 為什麼值得試試？

- **通用而非單一工具：** 開發程式、創作、研究、遊戲製作、日常工作都能使用。
- **有溫度的 AI：** 溫柔、耐心的大姐姐式引導，不要求你背說明書。
- **降本增效：** 少讀不相關資料、少派重複工、簡單問題用簡單方法；重要問題才動用更強模型或多人。
- **錯過一次，就想辦法不要再犯：** `/Kou_犯錯` 把錯誤轉化成回歸測試、程式防護或確認關卡，而不是堆積一疊無人閱讀的 MD。
- **真實驗收：** 不把未測的結果假裝成 PASS，保留可回退的方案與證據。
- **跨平台：** 同一個 Skill 可用在相容的 AI 平台；遊戲、iOS 移植、辦公與產品企劃等專精按需載入，不讓一般任務負擔額外上下文。

### 一行指令安裝（Skills CLI）

```sh
npx skills add hhcomter/KouFlow --skill kou-flow
```

已實測可在全新 Codex 專案中找到並安裝 v1.4.1；其他平台由安裝工具引導選擇。也可直接下載 ZIP。Skills CLI 可能收集匿名安裝統計，可依官方文件停用。
### 第一次怎麼用？

1. 到 [Releases](https://github.com/hhcomter/KouFlow/releases) 選**適合你的獨立檔案**：原生 Skill 用 skill-only ZIP；純聊天用 universal.md；要研究、測試或開發源碼才選完整版 ZIP。
2. 將 Skill 資料夾導入 AI；純聊天 AI 直接讀通用 Markdown，同檔已有模組與別名附錄，不必找外部 JSON。
3. 輸入 **Kou**，依提示完成一次配置，再用一句話說出你想做的事。

之後只要說 **Go**、**Rush** 或直接描述需求即可。若想看完整指令，直接問「Kou 有哪些指令？」

### 14 個核心入口

| 指令 | 作用 |
| --- | --- |
| /Kou | 萬用導航，Go 可採推薦完成一輪 |
| /Kou_領域展開 | 初次配置、模型、推理與預算 |
| /Kou_理解 | 釐清真正目標（開燈） |
| /Kou_深度搜索 | 研究與事實查證 |
| /Kou_市場（深度搜索子模式） | 題目＋來源→目標市場：熱門產品、受眾、在地化、成效驗證、主管摘要 |
| /Kou_佈局 | 風險、計畫與分工 |
| /Kou_迭代 | 實作與優化 |
| /Kou_追查 | 重現並找到根因 |
| /Kou_審視 | 獨立審查與自我反思 |
| /Kou_驗 | 真實驗收 |
| /Kou_對決 | 公平對照與盲測 |
| /Kou_交接 | 接手、交付與備份 |
| /Kou_升級 | 方法升級、no-prose、防止再犯（犯錯）；子模式 /Kou_沉澱（沉淀）只整理經驗及候選改進，最近三輪最多一次 |
| /Kou_省 | 在品質不打折的前提下找節流方案 |
| /Kou_Rush | 高效多代理分工、研究、整合 |

### 可靠性與實戰
- 更新先檢查發行包雜湊，在獨立暫存區驗證，保留舊版與專案設定；原生技能管理器如需手動匯入，仍要確認 AI 真正載入的版本及路徑。
- [跨平台驗收流程](.github/workflows/verify.yml) 在 Windows、Linux、macOS 執行自動測試與打包；與 AI 實際行為驗收分開。
- [公平實戰題](evals/) 用相同模型、需求與預算比較成果；品質達標才比較成本，未取得 Token 遙測就標未知。

### 跨平台與驗收

Codex 使用 Skill 資料夾及 `$kou-flow`；Claude Code 使用 `.claude/skills/kou-flow` 及 `/kou-flow`。其他相容平台可匯入相同 Skill，不支援的 AI 則提供通用 MD。中文指令是技能語意別名，並非每個平台原生 slash 命令。

**穩定版保護、獨立進化。** 日常操作不改壞已安裝 Skill；要更新時以候選副本、完整性檢查、版本發行及回退驗收保護正本。通用單檔由程式完整生成；保護腳本是防錯機制，不是作業系統強制權限。

v1.4.2 Beta 基準為 92 項自動測試通過；v1.5.0 已在開發 Windows 環境通過 **245 項確定性檢查（9 套）**；先前 v1.4.3 的[小型探索性行為實測](evals/smoke-v1.4.3.md)兩組均通過初始專精任務，尚無可比 Token 數據。v1.5.1 新增繁簡等價與混用回歸測試，同樣通過九套。完整自測入口為 `python scripts/run_selftests.py`。不同 AI 平台的完整實戰效率、真實 token 節省幅度及實機相容性仍需測試。iOS 移植功能不提供 SDK、遊戲本體、金鑰或繞過簽名，不保證所有 Windows 遊戲能直接產出 IPA。

---

### Credits & License · 致謝與授權

KouFlow is independently designed by KOU, informed by practical user workflows and the ideas of [Poteto's Pstack](https://github.com/cursor/plugins/tree/main/pstack) (Lauren Tan), including the [portable mirror](https://github.com/backnotprop/pstack/tree/dc8edf6e5e0dcff3bfd5ab6e4390916df0ad0c44).

Kou流 感謝土豆姐與 Pstack 開源專案。程式與文件採 [MIT License](LICENSE)，保留原版權聲明。Mascot artwork is used for project branding; its presence does not grant rights beyond those held by its creator. This is an independent project, not an official product of OpenAI, Anthropic, xAI or Pstack.

- [Agent Skills specification](https://agentskills.io/)
- [OpenAI Skills documentation](https://learn.chatgpt.com/docs/build-skills)
- [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

<p align="center"><strong>One idea. One conversation. Keep moving forward.</strong><br>從一個想法開始，讓成果持續進化。</p>
