# parallel-ai-agents — CLAUDE.md

## Purpose

平行派發任務給多個 AI agent，獨立執行後交叉比對結果。使用 Claude orchestrated teams + Codex 實現跨模型、跨角色的盲驗。

## Skills

| Skill | 用途 |
|-------|------|
| `/parallel-ai-agents:ensemble-code-review` | 審程式碼/技術文件/diff（最完整：`--diff`/`--base`/`--since`/`--commits`/`--pr` 等 diff 模式，建構走 `bin/pai-build-diff`）|
| `/parallel-ai-agents:ensemble-academic-review` | 審學術論文（methodology/writing + 文獻真偽 + 數字重算；支援多輪 mix/hybrid/auto-iterate）|
| `/parallel-ai-agents:ensemble-lecture-review` | 審教學講義（內容正確性/可讀性/逐字稿覆蓋率）|
| `/parallel-ai-agents:ensemble-minutes-review` | 審會議記錄（fidelity/completeness/attribution/cross-document + DA；以逐字稿為唯一權威來源，對照佐證文件） |
| `/parallel-ai-agents:ensemble-compose` | 自由組合：跨 profile 挑 lens + 自訂 reviewer（`--include`/`--lens`/`--lens-file` CSV）|
| `/parallel-ai-agents:ensemble-contribute-lenses` | 把本機 user 層的 lens 備成 `pai-lenses` 的一條驗證過的分支（`bin/pai-contribute-lenses`；不推送、不 fork、只收既有 profile，#39）|
| `/parallel-ai-agents:ensemble-eval` | **dev 工具**：對 `eval/fixtures/` 埋好缺陷的論文跑 K 次真 ensemble，容差斷言偵測率（+`--apply-fix` 驗修稿）。手動跑、不進 CI |

`skills/` 底下每個 skill 在這張表與 repo 根目錄的 `README.md` 都要各有一列，`test/skill-docs.bats` 檢查。

審閱 skill 共用同一個 harness `workflows/ensemble-workflow.js`（`PROFILES` 內建各角色 lens；確定性 surface 的 regression 測試見 `test/`，模型判斷品質見 `eval/`）。

## 審閱架構（雙 backend，findings 形狀一致）

預設 **Backend A — Workflow harness**（`workflows/ensemble-workflow.js`）：distinct-lens reviewers（× `replicas`）+ devil's-advocate（等同儕結束，看每則 finding 的標題來反駁）+ 可選 Codex 跨模型盲驗 → pure-JS mergeDedup + **fail-closed**（core lens／DA 缺席 = HIGH integrity，不可假 PASS）。reviewer 數是資料（lens 陣列 × replicas），可大量 fan-out（硬上限 `MAX_AGENTS`）。

```
ensemble（以 code profile 為例）
├── reviewers（× replicas，平行 barrier）
│   ├── architecture — 設計、API、依賴
│   ├── correctness — 邏輯、bug、edge case
│   └── security — 攻擊者視角
├── devil's-advocate — 看上面每則 finding 的標題、反駁「通過/LOW」（downstream node，非 live SendMessage；收不到 contextBlock，#116）
└── Codex（model 與 effort 由 codex-pro 治理契約解析，沒有內建預設（references/codex-governance.md，#23、#49）；跨模型盲驗；code-review 與 academic-review 預設開、--no-codex 關，compose 與 eval 以 --codex 開，minutes-review 要使用者要求，lecture-review 不派）
```

skill 以名字 `parallel-ai-agents:pai-ensemble` 呼叫這支 harness，不傳 plugin 目錄裡的路徑（預設權限下 Workflow 會拒絕，#154），啟動後核對載入的 script 是不是這一支。呼叫方式、核對與各種失敗的處置：`references/engine-dispatch.md`。

workflow backend 不可用（`Workflow` tool 不存在，或開新的 run 被拒）→ fallback **Backend B — legacy TeamCreate fan-out**（同一 message 啟動 N 個 general-purpose Agent + Codex Bash）。兩 backend 報表一致。例外：`ensemble-eval` 與 `ensemble-minutes-review` 沒有 Backend B。

## 依賴

- Claude Code orchestrated teams（TeamCreate、SendMessage）
- **Codex OAuth token**（`~/.codex/auth.json`）— 由 codex CLI 在首次登入時建立（`codex-call --auth api-key` 不需要它，改用環境變數裡的 API key，#112）。本 plugin 自帶 wrapper `bin/codex-call` 直接讀這個檔案、走 OAuth refresh + HTTP 直連 `chatgpt.com/backend-api`，不再 spawn `codex exec` subprocess（它的 stdin 是沒關的 pipe 時會一直等 EOF）
- **Codex CLI 0.138.0 以上（可選）**：只有 `codexMode: "repo"`（`--codex-repo`，#125）需要。`bin/pai-codex-repo` 是本 plugin 唯一跑 `codex exec` 的地方：stdin 關閉、輸出寫檔、獨立 process group、到時限殺整個 group、不重試；讀取限制用 permission profile，不是 `--sandbox`。契約：`references/codex-repo-mode.md`
- **python3**（語法維持 3.8 相容）：`bin/pai-artifact-fingerprint`、`bin/pai-collect-lens-layers`、`bin/pai-parse-lens-csv`、`bin/pai-codex-bundle-dir`（#45：目錄模式 Codex leg 的組裝器；單一檔案的直通路徑不需要 python3）、`bin/pai-codex-repo`（#125）
- **node**：`bin/pai-iterate-decide`（academic 的 `--auto-iterate`）、`bin/pai-eval-grade`（ensemble-eval）、`bin/pai-bound-external`（Backend B 的 Codex 輸出）。Workflow 的 harness 在 Claude Code 裡執行，不需要另外裝 node
- Swift toolchain（Xcode CLT 內建；用 `#!/usr/bin/swift` shebang **釘 CLT swift**，第一次跑會 compile cache）。⚠️ 不用 `#!/usr/bin/env swift` —— env 會解到 PATH 上第一個 swift（如 swiftly / Homebrew 安裝的版本），破壞「就用內建 CLT swift」的確定性假設。

## bin/codex-call

Swift script wrapper，取代原本的 `codex exec --full-auto`。設計目的：

| 問題 | `codex exec` | `codex-call` (Swift) |
|------|-------------|---------------------|
| Subprocess hang | stdin 是沒關的 pipe 時會卡住（等 EOF） | ✗ 純 URLSession，無 subprocess |
| Hard timeout | 不可靠 | ✓ URLSession + DispatchSemaphore wait timeout |
| OAuth refresh | CLI 自動 | 自帶 refresh + flock 防 race |
| 計費 | ChatGPT 訂閱 | ChatGPT 訂閱（同一條 OAuth）；**`--auth api-key`**（#112）改送 `api.openai.com/v1/responses`，key 只從 `CODEX_API_KEY`／`OPENAI_API_KEY` 讀，費用記在那把 key 的 API 帳上；環境裡有 key 不算選了這條路，兩條路之間沒有自動退路 |
| service_tier=fast | CLI 接受（內部翻譯成 priority）| **接受 `fast`/`priority`/`flex`**，內部翻譯與 codex CLI 一致；回應實際使用的 tier 印在 stderr，與要求的不同時以 `warning:` 開頭（#111）|
| Cold start | ~50ms (subprocess) | ~1.5s（swift compile + cache）|
| 依賴 | `codex` CLI 安裝 | macOS 內建 swift（Xcode CLT）|
| 背景執行 | 無 | **`--detach` / `--poll <id> [--wait N]` / `--abort <id>`**（#37）：worker 是單一程序，生存靠 `fcntl` record lock、身分靠 `F_GETLK` 持鎖者 pid、只收 CSPRNG run id 不收路徑。終態「恰好回報一次」= 三個機制：`<id>/claim` 的 fcntl 鎖（**由 detach 與 run 一起建立**，caller 永不建立）、印出前 `reported` 落地、沒有 claim 不刪不印（契約 §2；發訊號不在其內——止血由 worker 鎖單獨回答）。**`--force-reap <id>`**（round 10）是人下達的逃生命令：lock 被 `rm`／置換／換成 FIFO 之後 poll／abort 都不保證（契約 §9 S9-1／S9-2），它不信任 lock、以 argv 找 worker、繞過 claim 直接清——engine 的 prompt 不得自動用它。契約：`references/codex-call-contract.md` |

範例（`--model` 與 `--effort` 必填，沒有內建預設，#49；兩個值依 `references/codex-governance.md` 解析）：

```bash
codex-call \
  --output result.md \
  --model "$CODEX_MODEL" \
  --effort "$CODEX_EFFORT" \
  --max-time 600 \
  --instructions "你是嚴謹 reviewer。" \
  --prompt-file prompt.txt
```

或 stdin：

```bash
echo "..." | codex-call --output out.md --model "$CODEX_MODEL" --effort "$CODEX_EFFORT"
```

Wrapper 在 plugin 安裝時自動加入 PATH（透過 `bin/`），所以直接呼叫名字即可，不需要絕對路徑。

### 為什麼 Swift script 不是 Python

Python 在 macOS 上版本飄移：`/usr/bin/python3` 是 stub（要 Xcode CLT 才有真 binary）；版本可能是 3.9 / 3.10 / 3.11 / 3.13，新語法（如 `dict | None`）需 3.10+ 不一定可用。Swift script 用 Xcode CLT 內建的 swift 5+，shebang 直接跑，無版本兼容問題。

例外：ensemble engine 的存檔命令與 `bin/pai-artifact-fingerprint`（#103）用 python3。workflow script 不能讀寫檔案，只能交給 agent 跑 shell 命令；這些命令以 `python3 -I` 執行，語法限 3.8。沒有 python3 時存檔停用、審閱照常；指紋工具回報輸入路徑不存在（exit 3）時呼叫端停下來請使用者更正，其他指紋工具失敗時，呼叫端改用 `checkpoint: false`（`references/checkpoint-protocol.md`）。

不走 Swift binary（che-mcps notarize 模式）的理由：這 wrapper 不需 TCC 權限（只發 HTTPS），開新 repo + notarize 流程過度工程化。Swift script 的 1-2s cold start 對 ensemble 場景（5-15s LLM response 為主）是可接受的雜訊。

## Development

- 測試：`claude --plugin-dir ./plugins/parallel-ai-agents`
- 更新：`/plugin-tools:plugin-update parallel-ai-agents`
