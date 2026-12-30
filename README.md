# parallel-ai-agents

Claude Code marketplace，散發 **平行多 AI agent 審閱** plugin。

主要的 plugin 是 `parallel-ai-agents`（另有選裝的 `pai-lenses`，見下）。把任務平行派發給多個 AI agent（Claude teammates + Codex），各自**獨立執行**後交叉比對，找出共識與盲點。

## 安裝

```bash
/plugin marketplace add PsychQuant/parallel-ai-agents
/plugin install parallel-ai-agents@parallel-ai-agents
```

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

安裝後即可使用六個 skill：

| Skill | 用途 |
|-------|------|
| `/ensemble-code-review` | 程式碼／技術文件審閱：4 個 Claude teammates（architecture、correctness、security、devils-advocate）+ Codex 獨立審一遍，最後合成比較表 |
| `/ensemble-academic-review` | 學術論文審閱：methodology、writing、reference verification（che-zotero-mcp 抓幻覺文獻）、number-verification（R/Python 重跑 ground-truth 抓幻覺數字）、devils-advocate。支援 independent／hybrid／mix N 三種模式 |
| `/ensemble-lecture-review` | 教學講義審閱：4 個 Claude teammates 各自獨立審閱講義品質（可帶對應逐字稿 `--srt`） |
| `/ensemble-minutes-review` | 會議記錄審閱：fidelity、completeness、attribution、cross-document + devils-advocate，以會議錄音逐字稿為唯一權威來源，逐條查記錄的陳述，並比對來函、開會通知、前次記錄等佐證文件 |
| `/ensemble-compose` | 自由組合：跨 profile 挑既有 lens、或自訂 reviewer 角色（`--include` / `--lens` / `--lens-file`），再大量 fan-out |
| `/ensemble-eval` | **dev 工具**：對埋好缺陷的 fixture 論文跑 K 次真 ensemble，量偵測率（可選 `--apply-fix` 驗證修稿）；手動跑、不進 CI |

### 選裝：`pai-lenses`

額外的審閱角度，以 CSV 提供。裝了之後，code、academic、lecture 三個審閱 skill 與 `/ensemble-compose --base <profile>` 會自動疊上：

```bash
/plugin install pai-lenses@parallel-ai-agents
```

自己的審閱角度放 `~/.claude/pai-lenses/<profile>.csv`，格式見 [`references/lens-layers.md`](plugins/parallel-ai-agents/references/lens-layers.md)。

## 為什麼

單一 AI 審閱有盲點且會自我說服。讓**兩個模型家族**（Claude + Codex）互相看不到對方結果地獨立審一遍，再交叉比對，共識的部分可信度高、分歧的部分正是該人工複查的地方。Codex 預設走 `bin/codex-call`（Swift script，直接 HTTP）而非 `codex exec` subprocess，解決 hang 問題並避開 Python 版本飄移。要 Codex 自己讀整個 repo 時，`ensemble-code-review` 與 `ensemble-compose` 帶 `--codex-repo`，這時才在唯讀 sandbox 裡跑一次有時限的 `codex exec`。

## Repo 結構

```
.
├── .claude-plugin/
│   └── marketplace.json        # marketplace manifest
├── plugins/
│   └── parallel-ai-agents/     # 這個 repo 裡唯一的 plugin（pai-lenses 在自己的 repo）
│       ├── .claude-plugin/
│       │   └── plugin.json
│       ├── bin/
│       │   └── codex-call      # Swift script：直接 HTTP 呼叫 Codex
│       ├── skills/             # 六個 ensemble-* skill（見上表）
│       ├── CHANGELOG.md
│       └── CLAUDE.md           # plugin internal guide
├── README.md                   # 本檔案：marketplace 說明
├── LICENSE                     # MIT
└── .gitignore
```

## 從 monorepo 抽出

此 repo 由 `psychquant-claude-plugins/plugins/parallel-ai-agents/` 透過 `git filter-repo --path` 抽出，保留完整 commit 歷史。抽出後主 marketplace 移除該 entry、改為獨立 self-marketplace 散發 —— 與 `che-axiom-systems`、`che-transport-mcp` 的作法一致。
