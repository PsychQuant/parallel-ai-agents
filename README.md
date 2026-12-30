# parallel-ai-agents

Claude Code marketplace，散發 **平行多 AI agent 審閱** plugin。

散發**兩個** plugin。把任務平行派發給多個 AI agent（Claude teammates + Codex），各自**獨立執行**後交叉比對，找出共識與盲點。

| Plugin | 是什麼 |
|---|---|
| **`parallel-ai-agents`** | 主 plugin —— ensemble 審閱的 skill、harness、`bin/` 工具 |
| **`pai-lenses`** | 官方 **lens pack**（三層疊加的層 ②）：以 CSV 提供可疊加的 reviewer lens。無 runtime 程式碼 —— `scripts/` 只有 CI 閘門（`validate.py`）與它的測試 |

## 安裝

```bash
/plugin marketplace add PsychQuant/parallel-ai-agents
/plugin install parallel-ai-agents@parallel-ai-agents
/plugin install pai-lenses@parallel-ai-agents        # 官方 lens pack（建議一併安裝）
```

> **已經裝過舊版（`0.1.0`，來自獨立的 `PsychQuant/pai-lenses` repo）的人**：那個 repo 已封存，
> pack 現在由本 marketplace 提供。跑
> `/plugin marketplace update parallel-ai-agents` 再 `/plugin update pai-lenses` 即可切過來
> （marketplace 名稱與 plugin 名稱都沒變，只有 source 從 github 改成本 repo 的相對路徑）。
> 這條路徑在 Claude Code 2.1.358 上實測過（舊來源以本機的 git repo 代替）：0.1.0 會換成新版。
> 若 `/plugin` 仍顯示 0.1.0，先移除再重裝。

> **`pai-lenses` 是選配但建議裝。** 沒裝時 ensemble 只會用 harness 內建的 lens ——
> 不會報錯、不會警告（缺席是靜默的，這是刻意設計），所以**「沒裝」與「裝了但沒生效」
> 從輸出上看不出差別**。報表的 provenance 行會列出實際載入了哪幾層，可據此確認。
>
> ⚠️ **層 ②③ 只在 Backend A（`Workflow` harness）生效。** 沒有 `Workflow` tool 的舊版 Claude Code、
> 以及開新的 run 被拒時，會改走 Backend B（legacy TeamCreate fan-out），那條路的 reviewer 是
> 固定的一組 prompt —— **裝了 `pai-lenses` 也不會生效，且沒有警告**，只有 provenance 行會寫「層 ②③ 未載入」。
> `/ensemble-compose` 例外：它在那條路上照樣派組裝後的 lens。

### 用到 Codex 時的前置需求

`/ensemble-code-review` 與 `/ensemble-academic-review` 預設多派一個 Codex 席次做跨模型盲驗，`/ensemble-compose` 與 `/ensemble-eval` 加 `--codex` 才派。派 Codex 需要：

- **codex-pro plugin**（0.7.0 以上）。Codex 用哪個模型、哪個 effort 由它的設定決定，本 plugin 沒有內建預設，找不到就停下來，不會自己少跑：

  ```bash
  /plugin marketplace add PsychQuant/codex-pro
  /plugin install codex-pro@codex-pro
  ```

- **Codex 登入**：裝 [Codex CLI](https://github.com/openai/codex) 並跑過一次 `codex login`，留下 `~/.codex/auth.json`。
- **macOS 與 Xcode Command Line Tools**：`bin/codex-call` 是 Swift script。

不想裝就在前兩個 skill 加 `--no-codex`，只用 Claude 審，報告會寫明沒有跨模型盲驗。其餘 skill 不加 `--codex` 就不需要這些。

### Skill 一覽

安裝後可用的七個 skill：

| Skill | 用途 |
|-------|------|
| `/ensemble-code-review` | 程式碼／技術文件審閱：architecture、correctness、security + devils-advocate + Codex 獨立審一遍，最後合成比較表 |
| `/ensemble-academic-review` | 學術論文審閱：methodology、writing、reference verification（che-zotero-mcp 抓幻覺文獻）、number-verification（R/Python 重跑 ground-truth 抓幻覺數字）、devils-advocate。支援 independent／hybrid／mix N 三種模式 |
| `/ensemble-lecture-review` | 教學講義審閱：內容正確性、可讀性、逐字稿覆蓋率（可帶對應逐字稿 `--srt`） |
| `/ensemble-minutes-review` | 會議記錄審閱：fidelity、completeness、attribution、cross-document + devils-advocate，以會議錄音逐字稿為唯一權威來源，逐條查記錄的陳述，並比對來函、開會通知、前次記錄等佐證文件 |
| `/ensemble-compose` | 自由組合：跨 profile 挑既有 lens、或自訂 reviewer 角色（`--include` / `--lens` / `--lens-file`），再大量 fan-out |
| `/ensemble-contribute-lenses` | 把本機寫的 lens 備成 `pai-lenses` 的一條驗證過的分支（不推送；推送與開 PR 的指令由你自己跑）|
| `/ensemble-eval` | **dev 工具**：對埋好缺陷的 fixture 論文跑 K 次真 ensemble，量偵測率（可選 `--apply-fix` 驗證修稿）；手動跑、不進 CI |

## 三層 lens 疊加

reviewer 的 lens 由三層疊出來，順序即優先序：

| 層 | 來源 | 誰能改 |
|---|---|---|
| ① built-in | 主 plugin 的 `PROFILES`（harness 內） | 改 code + 發版 |
| ② lens pack | `pai-lenses` 的 `lenses/<profile>.csv` | 改 CSV + bump 版本 |
| ③ user | `~/.claude/pai-lenses/<profile>.csv` | 直接編，立即生效、不必發布 |

層 ②③ 由各 skill 呼叫 `bin/pai-collect-lens-layers` 蒐集後送進 harness，因此只在**有接 collector** 的 skill 生效：四支 `ensemble-*-review`（code / academic / lecture / minutes），以及帶 `--base <profile>` 的 `/ensemble-compose`（`general` / `custom` 沒有專屬 skill，只走這條）；且僅限 `Workflow` backend。四支 review skill 的 SKILL.md 接線（派發段有 collector 呼叫、派發模板帶 `customLenses` 且 `profile` 是自己的、報表段指示印 provenance 行）由 [`test/skill-lens-wiring.bats`](plugins/parallel-ai-agents/test/skill-lens-wiring.bats) 做結構檢查；`/ensemble-compose` 的接線與「只在 `Workflow` backend 生效」這兩點**沒有**機器閘門。

撞名時預設 first-wins，CSV 標了 `override` 才取代；層 ③ 的 lens 與前兩層撞名或內容相同時，報表會提示它可以刪，還是沒生效。寫在層 ③ 的 lens 想送回層 ②，用 `/ensemble-contribute-lenses` 備好分支，再自己推送、開 PR。完整契約見
[`references/lens-layers.md`](plugins/parallel-ai-agents/references/lens-layers.md)。

## 為什麼

單一 AI 審閱有盲點且會自我說服。讓**兩個模型家族**（Claude + Codex）互相看不到對方結果地獨立審一遍，再交叉比對，共識的部分可信度高、分歧的部分正是該人工複查的地方。Codex 預設走 `bin/codex-call`（Swift script，直接 HTTP）而非 `codex exec` subprocess，解決 hang 問題並避開 Python 版本飄移。要 Codex 自己讀整個 repo 時，`ensemble-code-review` 與 `ensemble-compose` 帶 `--codex-repo`，這時才在唯讀 sandbox 裡跑一次有時限的 `codex exec`。

## Repo 結構

```
.
├── .claude-plugin/
│   └── marketplace.json        # marketplace manifest
├── plugins/
│   ├── parallel-ai-agents/     # 主 plugin
│   │   ├── .claude-plugin/
│   │   │   └── plugin.json
│   │   ├── bin/
│   │   │   ├── codex-call      # Swift script：直接 HTTP 呼叫 Codex
│   │   │   ├── pai-list-profiles        # 查 PROFILES 真源
│   │   │   └── pai-contribute-lenses    # 把本機 lens 備成貢獻分支
│   │   ├── skills/             # 七個 skill
│   │   ├── workflows/          # ensemble harness
│   │   ├── references/         # lens-layers 契約、built-in lens catalog
│   │   ├── CHANGELOG.md
│   │   └── CLAUDE.md           # plugin internal guide
│   └── pai-lenses/             # 官方 lens pack（層 ②）
│       ├── .claude-plugin/
│       │   └── plugin.json
│       ├── lenses/             # <profile>.csv
│       └── scripts/validate.py # CI 閘門
├── README.md                   # 本檔案：marketplace 說明
├── LICENSE                     # MIT
└── .gitignore
```

## 從 monorepo 抽出

此 repo 由 `psychquant-claude-plugins/plugins/parallel-ai-agents/` 透過 `git filter-repo --path` 抽出，保留完整 commit 歷史。抽出後主 marketplace 移除該 entry、改為獨立 self-marketplace 散發 —— 與 `che-axiom-systems`、`che-transport-mcp` 的作法一致。
