# Codex Governance Resolution（#23，v2.20.0+）

pai 自家 skills 的 codex leg（cross-model lens）**深度整合 codex-pro 的治理契約** — model / effort 不在 pai 樹內 pin，由 codex-pro 的 EXTERNAL-CONSUMER CONTRACT（`references/profile-contract.md` + `references/defaults.json`，0.7.0+）解析。本檔是 pai 端解析流程的 canonical — **skills 引用本檔，不內嵌分歧複本**。同形先例：issue-driven-dev#264。

## 何時解析

**僅當該次呼叫 `codexEnabled: true`**（或 skill 的 `--codex` flag 生效）。codexEnabled=false 的路徑不查 codex-pro、無此依賴。

## 解析流程

```bash
MIN_CODEX_PRO="0.7.0"   # defaults.json + profile-contract 起點（codex-pro#7）
CP_DIR=$(ls -d ~/.claude/plugins/cache/codex-pro/codex-pro/*/ 2>/dev/null | grep -E '/[0-9]+\.[0-9]+\.[0-9]+/$' | sort -V | tail -1)
CP_VER=$(basename "$CP_DIR" 2>/dev/null)
CP_DEFAULTS="${CP_DIR}references/defaults.json"

# Gate（fail-fast — codexEnabled 表示使用者要跨模型驗證，靜默跑錯 model 比失敗糟）：
if [ ! -f "$CP_DEFAULTS" ] || [ "$(printf '%s\n%s\n' "$MIN_CODEX_PRO" "$CP_VER" | sort -V | head -1)" != "$MIN_CODEX_PRO" ]; then
  echo "✗ codex governance unavailable（codex-pro 缺席 / $CP_VER < $MIN_CODEX_PRO / defaults.json 缺檔）" >&2
  echo "  Install (one step): claude plugin install codex-pro@codex-pro" >&2
  echo "  （或改跑 codexEnabled=false — Claude-only ensemble 不需此依賴）" >&2
  exit 1
fi

# 解析（per codex-pro profile-contract.md §2：defaults.json 起底 → ~/.codex-pro/profile.yaml → ./.codex-pro/profile.yaml，per-field 高層蓋低層）：
# 路徑用 argv 傳給 python，不內插進程式碼字串（#48 verify finding #11）
CODEX_MODEL=$(python3 - "$CP_DEFAULTS" <<'PY'
import json, sys; print(json.load(open(sys.argv[1])).get('model') or '')
PY
)
CODEX_EFFORT=$(python3 - "$CP_DEFAULTS" <<'PY'
import json, sys; print(json.load(open(sys.argv[1])).get('effort') or '')
PY
)
# profile.yaml overlay（扁平 YAML regex parse，不依賴 PyYAML；同 key 取第一個命中）：
# ⚠ project 層是 **cwd 相對**（契約 §2 原文），不是 repo root——從子目錄跑會靜默掉回上一層。錨定語意由 codex-pro#19 追蹤。
for PF in "$HOME/.codex-pro/profile.yaml" "./.codex-pro/profile.yaml"; do
  [ -f "$PF" ] || continue
  M=$(grep -E '^model:' "$PF" | head -1 | sed 's/^model:[[:space:]]*//'); [ -n "$M" ] && CODEX_MODEL="$M"
  E=$(grep -E '^effort:' "$PF" | head -1 | sed 's/^effort:[[:space:]]*//'); [ -n "$E" ] && CODEX_EFFORT="$E"
done
# 形狀驗證（#48 verify finding #1）：這兩個值會進 shell 命令列（engine 組 codex-call 命令）與 HTTP body，
# 而 profile.yaml 是 repo 內、fork PR 可改的檔案。只准 [A-Za-z0-9._-]，否則 fail-fast——靜默送出比失敗糟（#205 判準）。
case "$CODEX_MODEL"  in ''|*[!A-Za-z0-9._-]*) echo "✗ codex governance: model 解析不到或含非法字元，拒絕送出（在 ~/.codex-pro/profile.yaml 寫一行 model: <名稱>，或改跑 codexEnabled=false）" >&2; exit 1 ;; esac
case "$CODEX_EFFORT" in ''|*[!A-Za-z0-9._-]*) echo "✗ codex governance: effort 解析不到或含非法字元，拒絕送出（在 ~/.codex-pro/profile.yaml 寫一行 effort: <等級>，或改跑 codexEnabled=false）" >&2; exit 1 ;; esac
printf 'CODEX_MODEL=%s\nCODEX_EFFORT=%s\n' "$CODEX_MODEL" "$CODEX_EFFORT"
```

> **連動點**：`test/codex-profile.bats` 的 `resolve_field` / `resolve_layers` 逐字鏡像上面這段。codex-pro#18（引號 / 註解 / 重複 key 語意）與 codex-pro#19（project 層 cwd 錨定）改契約時，本段與該 bats 必須一起改。

成功時 stdout 恰好兩行：`CODEX_MODEL=<值>`、`CODEX_EFFORT=<值>`。每次 Bash 呼叫都是新的 shell，變數不會留到下一次，所以把印出的**字面值**寫進 Workflow args `codexModel` / `codexEffort`（#22 契約），或寫進直呼 `bin/codex-call` 的 `--model` / `--effort`。

## 報告裡的 Codex 執行行（#43）

model 與 effort 照 codex-pro 的設定，呼叫卻是本 plugin 自己的 `bin/codex-call` 發出去的。有派 codex 席次的報告，在 lens 來源那一行（[`lens-layers.md`](lens-layers.md) §4）之後印一行，讓使用者不必讀原始碼就看得出來：

```
Codex：model <stats.codexModel> · effort <stats.codexEffort> · service tier <stats.codexServiceTier>，由本 plugin 的 <stats.codexVia> 呼叫（model 與 effort 照 codex-pro 的設定）；<只看得到送去的內容｜自己讀 repo>
```

- 四個值都照抄 Workflow 回傳的 `stats`，不要自己填模型名。它們是交給 `stats.codexVia` 那支程式的值，不是後端回報的。
- 最後一段看 `stats.codexMode`（#125）：`prompt` 寫「只看得到送去的內容」，`repo` 寫「自己讀 repo」（讀了哪個 commit 在 INFO `codex: read the repository itself`）。
- 四個值是 `null`（沒開 codex，或沒有派任何席次就結束）時不印這一行。
- codex 席次沒有完成（findings 有 `cross-model pass incomplete`、`cross-model pass skipped` 或 `cross-model agent did not complete`）時照印，行尾加「；這一席沒有完成」。
- Backend B 沒有 `stats`：填實際傳給 codex-call 的 `--model`、`--effort`、`--service-tier`，最後一段寫「只看得到送去的內容」。

## 解析失敗時

上面那段非零結束（codex-pro 缺席或太舊、哪一層都沒有給 model 或 effort、值含非法字元）→ **整個審閱停在這裡**：

- 把它的 stderr 原樣告訴使用者，不派發任何 agent（Backend B 的 Claude teammates 也不派）。
- 不自己挑一個模型，也不自己改成 `codexEnabled: false`。使用者要的是含 Codex 的審閱；少了這一席要由使用者決定，不能默默少跑。
- 使用者決定不要 Codex 時，才以 `codexEnabled: false` 重新開始，報告寫明這次沒有跨模型盲驗。

## 沒有內建預設（#49）

engine 與 `bin/codex-call` 都沒有內建的 model / effort。以前兩邊各帶一份 codex-pro 預設值的快照給不傳參的呼叫端用，換代之後會過時，然後默默跑在沒人選的模型上。現在少傳任一個（含空字串）都會停下：

- engine：Codex 那一席開著（`codexEnabled: true`，或沒寫而 profile 是預設就開的 `code`、`academic`）而缺 `codexModel` 或 `codexEffort` → 派發前 throw。
- `bin/codex-call`：新的呼叫（同步或 `--detach`）缺 `--model` 或 `--effort` → exit 1，不建立 run、不送出任何請求。
