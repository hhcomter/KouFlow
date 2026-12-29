# 通用驗收工具（選用）

將 scripts/release_gate.py 複製到自己的驗收工具資料夾，參考 gate.template.json 在工作副本建立自己的 JSON 設定。這個工具只使用 Python 3.9+ 標準庫，不自行安裝或連線。它不是任何引擎的替代器。

```sh
python scripts/release_gate.py --root . --config gate.json --mode static
python scripts/release_gate.py --root . --config gate.json --mode fast --run-tests
python scripts/release_gate.py --root . --config gate.json --mode full --run-tests
```

- static：必要檔案、保護檔 SHA-256、可選 HTML/CSS 離線引用、語系、唯一控制 testid、可選 ZIP 內檔案一致性。
- fast：再跑 behavior 測試。full：再跑 runtime 測試。設定必須根據實際專案挑選且具鑑別力，例如 Godot 真實 headless 測試與實機畫面檢查，HTML 遊戲真實瀏覽器操作。沒有 runtime 命令就不能把全套視為通過；只需要 static 時不得誤報全套過關。
- 測試命令是明確 argv 陣列（不使用 shell），執行前人工或代理依授權檢查；只有指定 --run-tests 才會執行。根路徑限制只是檔案檢查限制，不是子程序安全沙箱。外部命令可能有副作用，不可執行不可信任的命令。
- 回傳 0：選定範圍通過（不表示其他未測項通過）；1：至少一個失敗；2：至少一個必要項目 BLOCKED 且沒有 FAIL。
- html 檢查只能找到靜態 HTML/CSS 文字中的網址，不證明 JavaScript 動態網路流量禁止；仍需真正瀏覽器/引擎。
- 如果沒有支持環境，不縮小驗收標準。記錄未測，交給有權限的環境完成。
- 先跑 `python scripts/selftest.py` 看工具能否辨別故障。它測的是這個工具本身，不是你自己的遊戲。
