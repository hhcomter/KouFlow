# iOS 移植專精｜Windows 優先（Kou流 v1.1）

觸發：iOS、iPhone、IPA、Windows 本地輸出、移植、Switch、NX2Apple、Xbox 360、跨平台、手機效能。任何命令遇到相關任務都先讀本頁，不需另記指令。一般遊戲或日常工作不載入本頁。目標是找出當前專案最可靠、合法且最低成本的路徑，並完成可驗證的部分。不要承諾任意 EXE、ROM 或主機遊戲一鍵移植。

## 1. 先辨識，再選工具
先盤點使用者授權的輸入類型、引擎／版本、源碼可用性、目標 iOS/裝置、原生或 Web 容器、依賴、授權及輸出需求。保持正本。以本技能的 scripts/ios_project_probe.py <project> 只讀辨識專案；它是線索，不是相容性保證。不執行不可信任的原始碼、不讀金鑰/證書/遊戲素材內容、不取外部受保護資源。

| 輸入類型 | 第一選擇 | 本地 Windows 的真實邊界 |
|---|---|---|
| HTML5、Svelte、Vite、Three.js、JS/WASM | 先建置靜態離線網頁；需要原生容器時選 WKWebView 或既有合法授權的 Web 容器 | 可在 Windows 產出 dist、測試、準備 iOS 容器；具合法可用原生 SDK/工具鏈或已建置且合法簽名 .app 才能完成相對應 IPA；不能假稱網頁就是原生引擎 |
| Godot 專案 | 同版本 Godot 的官方 iOS 原生 exporter；若只能 Windows，可先測 Web Compatibility 版本、手機 Safari | 官方 iOS 原生出口需要 macOS+Xcode；Web 匯出不能保證原本性能/視覺/功能。容器也另需合法簽名 |
| Unity 原始專案 | iOS Build Support、IL2CPP、Unity Player Settings，按引擎官方流程 | 產生 Xcode 工程與原生建置是兩件事；標準本機完整 iOS build 需要 macOS，雲端另經授權；不假裝 Windows 產出可安裝 IPA |
| Unreal 原始 .uproject | 查實際版本、Blueprint-only vs C++、iOS 支援及簽名；官方限定的 Blueprint-only Windows 路線可驗證 | C++/原生插件通常需 Mac 遠端建置；只有 EXE/Pak 不是原始工程，不能用 exporter 假裝復原 |
| C/C++ / SDL2/SDL3 / Vulkan homebrew 或開源原始碼 | CMake/Ninja + LLVM/Clang ARM64、SDL iOS、Metal 或受支持 Vulkan portability 實作 | 可做 Windows 的代碼/資產/純 C++ 編譯預檢；iOS SDK/框架授權及正式簽名是獨立條件。GPU/平台 API 需實際移植 |
| Switch / Nintendo Switch 源碼可用 | 原始碼優先：SDL/平台層、Vulkan→Metal 相容性及渲染差異；保留存檔/觸控邏輯 | 按授權來源或開源 homebrew 操作，驗 GPU 支援；不把主機二進位當普通原生 Mach-O |
| Switch .NSP/.NSZ/.XCI 等已合法取得並允許處理的輸入 | 查看已授權的 NX2Apple/nxnative(/dm) 既有引擎版本、遊戲 profile、已成功的建置資料；Windows launcher 或同版可用本地流程 | 上游和 Windows port 版本不同；確認實際支援遊戲/更新/工具/SDK/簽名。不能抓 ROM、金鑰或繞過保護；無合法輸入就暫停該部分。原始受保護遊戲資料不放到開源包 |
| Xbox 360 .XEX／授權源碼或可處理的二進位 | ReXGlue SDK/XenonRecomp 類 AOT 靜態重新編譯；分析目標架構、宿主平台服務和渲染、輸入、音訊、檔案系統 | ReXGlue 官方平台支援與自訂 iOS 移植分開，iOS 不是一個保證可用的預設平台。Xbox 360 PowerPC、Xbox One/Series x86_64 和 PC EXE 不可混為一談，適配成本逐遊戲驗證 |
| Windows PE EXE/DLL 或封裝遊戲 | 有授權源碼則真正重編 ARM64、替代 Win32/D3D/檔案/輸入/音訊；否則先看是否有合法開源移植或可用相容層 | 不能將 EXE 更名為 IPA；x86/Win32 ABI 和 DX11/DX12 與 iOS Mach-O/Metal 相異，C++ 源碼不一定可取得；無已證實路徑則 BLOCKED，不做假殼 |

已知工具：LLVM clang、ld64.lld、llvm-ar、llvm-objdump、Python、Node/Vite、CMake/Ninja；NX2Apple/nxnative、ReXGlue、SDL、Metal、MoltenVK（注意上游維護狀態，按版本檢查）、ASTC/KTX2/Basis 等. 確認版本和合法取得，優先尋找既有安裝而非重裝。不同架構、遊戲版本／資源版本不通用。預檢只確認工具存在；不要自動搜尋 key/SDK 資源、下載第三方 SDK、證書或受限遊戲檔案。

## 2. Web → 原生容器：使用者提供的已成功實務路線
一位使用者的交接報告記載在 Windows 以 Clang 交叉編譯 Objective-C ARM64、Mach-O LLD 連結、生成 Info.plist，內容放入 Payload/App.app 再以 ZIP 封裝，並稱曾上機；此份技能未獨立重現其原生建置或手機實測。理論上 LLVM 可生成 iOS 目標，但 **Apple Developer Program License Agreement §2.4 限制 Apple SDK 在非 Apple 品牌電腦上使用**。實際權利按適用授權/書面許可以及當地法律核驗。不得把技術可行誤稱合法。若無合法可用的 SDK，Windows 先完成 dist、容器適配來源與封裝驗收；可將已有合法建置的 .app 打包成 IPA（本包提供工具），或採引擎正式支援且適用的本地路線；如果仍缺原生建置條件，說明阻塞，不能偷偷切雲端 Mac 或擅用私有 SDK。
- Web build：Vite base 相對/符合 scheme，檢查資源全離線，ES modules、fetch、模型、WASM、字型與音訊。對 iOS WKWebView 檢查 file:// 限制；原生自訂 WKURLSchemeHandler 合法註冊，給正確 MIME、路徑正規化及目錄邊界、不允許逃逸；必要時真實 iOS 上驗證 module/fetch/WebAudio，不保證每個瀏覽器功能（例如 Service Worker、shared memory）在 custom scheme 都可用。
- 容器：保留原本遊戲邏輯，不重寫成靜態畫面。符合 app sandbox、safe-area、方向、觸控、音訊解鎖、前後台狀態。可選觸覺及本地錯誤日誌連接橋；橋接只接受受信任本地 URL 和固定白名單訊息，勿注入遠端不可信內容或暴露任意 native 操作。
- build skeleton：ARM64 裝置目標不同於 simulator；Clang/Mach-O linker 可檢查 target、deployment version，依合法 SDK/headers/frameworks 選擇 UIKit/Foundation/WebKit/實際依賴；不提供任何 SDK 本體或簽名憑證。Info.plist 核對 CFBundleIdentifier/CFBundleExecutable/MinimumOSVersion、方向及實際能力。執行檔 bundle entry 權限與 Mach-O architecture、platform、load commands 逐一審核。
- iOS 簽名：linker 的 ad-hoc signature 或 LC_CODE_SIGNATURE 只代表結構，**不等於 Apple 的有效 development/ad hoc distribution signing**。需要合法裝置／帳號／證書／provisioning 適配，由獲授權的簽名工具/正式流程完成；不繞過安全機制。封裝完成、簽章有結構、簽名驗證、裝置安裝及啟動各自報狀態。

## 3. NX2Apple / Xbox AOT / 原生遊戲壓力測試經驗
- 原本的已成功遊戲工作區不可覆蓋。建立新副本，輸入/版本指紋只讀、工具版本固定、小 patch 可回退，先用已證實的 pipeline 及相同引擎/同類症狀 profile；不將遊戲特定地址與修補套到別款遊戲。Windows 工具若有路徑編碼問題先用簡短 ASCII 工作目錄。先檢查 build id、shader pipeline 和引擎後端；避免重複建置、不要因錯誤日誌「0 compiled」誤判；核對 object mtime/執行檔 hash、hot reload 設定和所需資源。
- NX2Apple：區分 native source/homebrew 和 retail runtime，分離 host/rendering/shader/launcher/game profile/input/storage。若工作流要求私有遊戲資料，僅由有權利的使用者提供，保留必要來源、更新一致性與裝置資料位置。開源發布不得附受保護輸入、keys、提取內容或商業 SDK。按取得的合法版本官方文件操作，不向未知 mirror 抓取秘密材料。
- Xbox 360：ReXGlue 的 AOT/PowerPC 到 C++ 是工具鏈基礎，不是自動產生 iOS port。優先確認已知可移植的平台服務（thread/file/timer/kernel,input/audio）、GPU shader/render backend、ABI 與記憶體模型。Vulkan/D3D/Metal 轉換依合法源碼及兼容層版本；無法驗證 API 或引擎時留在 PC 基準，勿聲稱 iOS 可跑。對 Xbox One/Series/PC EXE 另開評估，不把 360 靜態重編工具不加區分地套用。
- 通用效能：同裝置、同場景、同設定留基準，記 CPU/GPU ms/p50/p95、render size、記憶體、thermal、frame pacing/掉幀、crash log。GPU device lost 崩潰位置不代表真正發生處；追前一幀/兩幀錯誤及關聯 log。測效能先找到 CPU/GPU/記憶體/溫控/IO 瓶頸，避免盲降畫質；UI native resolution、scene scale 分離、陰影/粒子/後處理逐項可關、進階使用硬體支援的 ASTC/ETC2/KTX2 或合適解碼/轉碼，BC/DDS 及音訊容器需按裝置和實際 loader 能力查詢，不能單憑副檔名斷言支援；避免一次巨大 RGBA 解碼造成記憶體暴增。
- Web Three.js：先對同場景記 draw calls/triangles/GPU time/thermal，合理限制 DPR（3→2 像素成本理論 2.25 倍，非保證 FPS）、shadow/postprocessing/particles、批次與 instancing，初次觸控解鎖 WebAudio，確認 AAC/MP3/WAV 或其他格式真實播放；UI safe area、觸控/雙指、背景復歸、存檔均要上機。
- 物理/動畫：固定步進、保持原遊戲手感、預設與各單項開關；不把關閉必要功能當最佳化。控制器和觸控妥善處理事件/手指 id/相機四方向/前後台焦點，不用預設猜測掩飾缺失。
- 每個版本獨立 SHA256、建置日志、配置、備份、驗收結果、known issues、下次交接。長 build 在授權範圍內等待完成、避免短 timeout 殺工作；暫停/時間上限優先，不以輪詢消耗大量模型。實測用腳本反覆測，只有需要判斷再喚醒 AI。

## 4. 內建工具和驗收
- python scripts/ios_project_probe.py <專案資料夾>：只讀分類，不編譯、無網路、不取 SDK/keys，報可能路線和限制。
- python scripts/ipa_pack.py <已合法建置並有權分發的 App.app> <new.ipa> --confirm-authorized：在 Windows 重新 ZIP 封裝原 app bundle，保持文件位元組，不編譯、不簽名、不修改 bundle；拒絕原檔覆蓋。不得把任意 EXE 當 app 執行檔。
- python scripts/ipa_audit.py <ipa> [--web]：確認 ZIP/CRC/安全路徑/唯一 Payload app、Info.plist、Mach-O magic + CPU arm64 + iOS device platform + load command、簽名結構與 ZIP executable 權限。--web 另檢查 web/index.html 和 UIKit/WebKit dylib 連結。DDS/OGG/BC 名稱是相容風險提醒，不能無條件斷言不支援；需實際 loader 測試。此工具不驗 Apple CMS/entitlements/provisioning 的完整有效性，不保證可安裝，不裝置測試。
- 驗收輸出：SOURCE_READY/BUILD_READY/PACKAGED/STATIC_PASS/SIGNATURE_VERIFIED/INSTALLED/DEVICE_PLAYABLE 是不同階段。未測明確標 UNTESTED/BLOCKED；設備上至少啟動、觸控、聲音、存檔、25+ 分鐘同場景效能/穩定性（依需求調整），註明實際結果。只有真正成功裝置可玩才稱「可玩 IPA」。公開發佈另需確認資源、授權、簽名及渠道。

## 主要官方/上游資料（2026-12-30 查核）
Apple Developer Program License Agreement：https://developer.apple.com/support/terms/apple-developer-program-license-agreement/
Apple 開發裝置部署：https://developer.apple.com/documentation/xcode/distributing-apps-to-your-development-devices
WKURLSchemeHandler：https://developer.apple.com/documentation/webkit/wkurlschemehandler
LLVM Mach-O LLD：https://lld.llvm.org/MachO/index.html
Godot iOS：https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_ios.html
Unity iOS：https://docs.unity3d.com/cn/current/Manual/iphone-BuildProcess.html
Unreal iOS：https://dev.epicgames.com/documentation/unreal-engine/ios-ipados-and-tvos-in-unreal-engine
NX2Apple Windows fork example：https://github.com/xingqiux/NX2Apple （實際既有 fork/commit 需查）
ReXGlue：https://docs.rexglue.com/ 、https://github.com/rexglue/rexglue-sdk
MoltenVK：https://github.com/KhronosGroup/MoltenVK
Three.js：https://threejs.org/docs/pages/WebGLRenderer
