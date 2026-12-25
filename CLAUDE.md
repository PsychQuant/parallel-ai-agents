<!-- SPECTRA:START v1.0.2 -->

# Spectra Instructions

This project uses Spectra for Spec-Driven Development(SDD). Specs live in `openspec/specs/`, change proposals in `openspec/changes/`.

## Use `/spectra-*` skills when:

- A discussion needs structure before coding → `/spectra-discuss`
- User wants to plan, propose, or design a change → `/spectra-propose`
- Tasks are ready to implement → `/spectra-apply`
- There's an in-progress change to continue → `/spectra-ingest`
- User asks about specs or how something works → `/spectra-ask`
- Implementation is done → `/spectra-archive`
- Commit only files related to a specific change → `/spectra-commit`

## Workflow

discuss? → propose → apply ⇄ ingest → archive

- `discuss` is optional — skip if requirements are clear
- Requirements change mid-work? Plan mode → `ingest` → resume `apply`

## Parked Changes

Changes can be parked（暫存）— temporarily moved out of `openspec/changes/`. Parked changes won't appear in `spectra list` but can be found with `spectra list --parked`. To restore: `spectra unpark <name>`. The `/spectra-apply` and `/spectra-ingest` skills handle parked changes automatically.

<!-- SPECTRA:END -->

# parallel-ai-agents (marketplace root)

此 repo 是 Claude Code marketplace，散發 `parallel-ai-agents` plugin。

## 結構

- `.claude-plugin/marketplace.json` — marketplace manifest
- `plugins/parallel-ai-agents/` — 主 plugin（含 skills、`bin/codex-call` wrapper 等所有實作）
- `plugins/pai-lenses/` — **第二個 plugin**：官方 lens pack（三層疊加的層 ②，見 `plugins/parallel-ai-agents/references/lens-layers.md`）。無 runtime 程式碼 —— `scripts/` 只有 CI 閘門（`validate.py`）與它的測試
- `README.md` — marketplace 對外介紹
- `LICENSE` — MIT

## 給未來 Claude 的 note

當使用者要求改 ensemble 審閱邏輯、調整 agent 派發、改 Codex wrapper 時：**實作都在 `plugins/parallel-ai-agents/` 底下**，root 只保留 marketplace metadata 與整體文件。plugin 內部開發指引見 `plugins/parallel-ai-agents/CLAUDE.md`。

要**新增或修改一條 lens** 則看目標層：既有 profile 加 lens → `plugins/pai-lenses/lenses/<profile>.csv`；需要新 profile → `plugins/parallel-ai-agents/workflows/ensemble-workflow.js` 的 `PROFILES`。判準見 `plugins/parallel-ai-agents/references/lens-layers.md`。已經寫在層 ③ 的 lens 要送進層 ② 用 `/ensemble-contribute-lenses`（只備好分支，不推送；新 profile 不收，照該文件的決策表手動做）。**`references/builtin-lenses.csv` 是 generated 的唯讀投影，編它不改變任何行為。**

## 重要區分

- 「marketplace」=本 repo 整體（散發容器），對應 `.claude-plugin/marketplace.json`
- 「plugin」=`plugins/` 底下的**一個**目錄。現在有兩個：`parallel-ai-agents`（功能本體）
  與 `pai-lenses`（官方 lens pack：CSV lens ＋ CI validator，無 runtime 程式碼）

不要把 marketplace 與 plugin 混在一起，也不要假設「plugin」單指主 plugin。

## 版本同步（CRITICAL）

bump 版本時兩處必須一致。**這條對每一個 plugin 各自成立**，現在有兩個：

| plugin | plugin.json | marketplace.json entry |
|---|---|---|
| `parallel-ai-agents` | `plugins/parallel-ai-agents/.claude-plugin/plugin.json` | `name: "parallel-ai-agents"` |
| `pai-lenses` | `plugins/pai-lenses/.claude-plugin/plugin.json` | `name: "pai-lenses"` |

**description 的版號前綴慣例**（#33 verify R12）：description 若以 `vX.Y.Z: …` 標示「這一版帶來什麼」，
**第一個**版號段是最新版，且必須等於 `version` 欄（`validate.py` 的 `check_marketplace_sync` 對此印 warning）。
舊版敘述放後面；只保留最近幾版，歷史看 CHANGELOG。**目前只有 `parallel-ai-agents` 採用此慣例**；
`pai-lenses` 的 description 是功能敘述、不帶版號，這道 warning 對它結構上不觸發（R13）。

兩者不同步 → 使用者 `/plugin update` 會看到舊版或裝不到新功能，**而且沒有任何錯誤訊息**。

**兩個 plugin 都有機械閘門守這條**：`plugins/pai-lenses/scripts/validate.py` 的 `check_marketplace_sync` 會逐一比對 marketplace.json 裡**每一個在本 repo 內的** plugin（不只 pai-lenses），CI job `manifests-and-lens-pack` 會跑。新增第三個 plugin 時自動涵蓋。
