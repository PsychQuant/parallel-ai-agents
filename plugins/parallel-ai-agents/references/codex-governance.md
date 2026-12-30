# Codex Governance Resolution（#23，v2.20.0+）

pai 自家 skills 的 codex leg（cross-model lens）**深度整合 codex-pro 的治理契約** — model / effort 不在 pai 樹內 pin，由 codex-pro 的 EXTERNAL-CONSUMER CONTRACT（`references/profile-contract.md` + `references/defaults.json`，0.7.0+）解析。本檔是 pai 端解析流程的 canonical — **skills 引用本檔，不內嵌分歧複本**。同形先例：issue-driven-dev#264。

## 何時解析

**僅當該次呼叫 `codexEnabled: true`**：`ensemble-code-review` 與 `ensemble-academic-review` 預設就開，`--no-codex` 關掉；其他 skill 預設不開，`--codex` 才開。codexEnabled=false 的路徑不查 codex-pro、無此依賴。

## 解析流程

```bash
MIN_CODEX_PRO="0.7.0"   # defaults.json + profile-contract 起點（codex-pro#7）
CP_DIR=$(ls -d ~/.claude/plugins/cache/codex-pro/codex-pro/*/ 2>/dev/null | grep -E '/[0-9]+\.[0-9]+\.[0-9]+/$' | sort -V | tail -1)
CP_VER=$(basename "$CP_DIR" 2>/dev/null)
CP_DEFAULTS="${CP_DIR}references/defaults.json"

# Gate（fail-fast — codexEnabled 表示使用者要跨模型驗證，靜默跑錯 model 比失敗糟）：
if [ ! -f "$CP_DEFAULTS" ] || [ "$(printf '%s\n%s\n' "$MIN_CODEX_PRO" "$CP_VER" | sort -V | head -1)" != "$MIN_CODEX_PRO" ]; then
  echo "✗ codex governance unavailable（codex-pro 缺席 / $CP_VER < $MIN_CODEX_PRO / defaults.json 缺檔）" >&2
  echo "  安裝要兩步（先加 marketplace，再裝）：" >&2
  echo "    claude plugin marketplace add PsychQuant/codex-pro" >&2
  echo "    claude plugin install codex-pro@codex-pro" >&2
  echo "  已經裝了但太舊：claude plugin update codex-pro@codex-pro" >&2
  echo "  或不用 Codex：code-review、academic-review 加 --no-codex，其他 skill 拿掉 --codex（codexEnabled=false，不需要 codex-pro）" >&2
  exit 1
fi

# 解析（defaults.json 起底 → ~/.codex-pro/profile.yaml → ./.codex-pro/profile.yaml，per-field 高層蓋低層；與 codex-pro 契約 2.0.0 的差別見下方）：
# 路徑用 argv 傳給 python，不內插進程式碼字串（#48 verify finding #11）
# `-I`：工作目錄是被審的 repo，少了它，那裡的 json.py 會被當成標準庫載入執行。
CODEX_MODEL=$(python3 -I - "$CP_DEFAULTS" <<'PY'
import json, sys; print(json.load(open(sys.argv[1])).get('model') or '')
PY
)
CODEX_EFFORT=$(python3 -I - "$CP_DEFAULTS" <<'PY'
import json, sys; print(json.load(open(sys.argv[1])).get('effort') or '')
PY
)
# profile.yaml overlay（扁平 YAML regex parse，不依賴 PyYAML；同 key 取第一個命中）：
# ⚠ project 層只看目前目錄，不往上找到 repo root——從子目錄跑會靜默掉回上一層。
MODEL_FROM="$CP_DEFAULTS"; EFFORT_FROM="$CP_DEFAULTS"   # 值來自哪個檔，出錯時要說得出來
for PF in "$HOME/.codex-pro/profile.yaml" "./.codex-pro/profile.yaml"; do
  [ -f "$PF" ] || continue
  M=$(grep -E '^model:' "$PF" | head -1 | sed 's/^model:[[:space:]]*//'); [ -n "$M" ] && { CODEX_MODEL="$M"; MODEL_FROM="$PF"; }
  E=$(grep -E '^effort:' "$PF" | head -1 | sed 's/^effort:[[:space:]]*//'); [ -n "$E" ] && { CODEX_EFFORT="$E"; EFFORT_FROM="$PF"; }
done
# 形狀驗證（#48 verify finding #1）：這兩個值會進 shell 命令列（engine 組 codex-call 命令）與 HTTP body，
# 而 profile.yaml 是 repo 內、fork PR 可改的檔案。只准 [A-Za-z0-9._-]，否則 fail-fast——靜默送出比失敗糟（#205 判準）。
# 兩種原因分開說，補救方法不同；不印那個值（被審的 repo 給的）。
check_value() { # $1 = key、$2 = 值、$3 = 值來自哪個檔
  case "$2" in
    '')
      echo "✗ codex governance: $1 解析不到，拒絕送出（在 ~/.codex-pro/profile.yaml 寫一行 $1: <值>，或改跑 codexEnabled=false）" >&2
      return 1 ;;
    *[!A-Za-z0-9._-]*)
      N=$(grep -nE "^$1:" "$3" | head -1 | cut -d: -f1)
      echo "✗ codex governance: $1 的值含非法字元，拒絕送出。值來自 $3${N:+ 第 $N 行}：只能有英文字母、數字與 . _ -，不要加引號、行尾註解或空白，換行用 LF。" >&2
      echo "  profile.yaml 就改那一行（寫在較低的層沒有用）；defaults.json 則在 ~/.codex-pro/profile.yaml 寫一行 $1: <值> 蓋過它。或改跑 codexEnabled=false" >&2
      return 1 ;;
  esac
}
check_value model "$CODEX_MODEL" "$MODEL_FROM" && check_value effort "$CODEX_EFFORT" "$EFFORT_FROM" || exit 1
printf 'CODEX_MODEL=%s\nCODEX_EFFORT=%s\n' "$CODEX_MODEL" "$CODEX_EFFORT"
```

> **連動點**：`test/codex-governance.bats` 與 `test/codex-profile.bats` 都從本檔抽出上面這段實際執行，沒有另抄一份。改了這一段，再看兩支 bats 的期望值。

> **與 codex-pro 契約 2.0.0 的差別（還沒跟上）**：codex-pro 0.11.0 起，契約的 project 層改成從目前目錄往上到 repo root 之間最近的 `.codex-pro/profile.yaml`（codex-pro#19），`profile.yaml` 改成嚴格解析，重複或不認得的 key 都是錯誤（codex-pro#18）。上面這段仍只看目前目錄，重複的 key 取第一個，不檢查其他行。所以從子目錄跑，或 `profile.yaml` 有契約不收的寫法時，這裡解析出來的值可能與 codex-pro 自己的 skill 不同。照兩邊都收的寫法（只寫認得的 key、每個一行、不加引號與行尾註解）並從 repo root 跑，結果相同。契約另外提供 `references/resolve_profile.py` 可以直接執行，改用它之後這段差別就會消失。

成功時 stdout 恰好兩行：`CODEX_MODEL=<值>`、`CODEX_EFFORT=<值>`。每次 Bash 呼叫都是新的 shell，變數不會留到下一次，所以把印出的**字面值**寫進 Workflow args `codexModel` / `codexEffort`（#22 契約），或寫進直呼 `bin/codex-call` 的 `--model` / `--effort`。

## 報告裡的 Codex 執行行（#43）

model 與 effort 照 codex-pro 的設定，呼叫卻是本 plugin 自己的 `bin/codex-call` 發出去的。有派 codex 席次的報告，在 lens 來源那一行（[`lens-layers.md`](lens-layers.md) §4）之後印一行，讓使用者不必讀原始碼就看得出來：

```
Codex：model <stats.codexModel> · effort <stats.codexEffort> · service tier <stats.codexServiceTier>，由本 plugin 的 <stats.codexVia> 呼叫（model 與 effort 照 codex-pro 的設定）；<只看得到送去的內容｜自己讀 repo>
```

- 四個值都照抄 Workflow 回傳的 `stats`，不要自己填模型名。它們是交給 `stats.codexVia` 那支程式的值，不是後端回報的。
- 最後一段看 `stats.codexMode`（#125）：`prompt` 寫「只看得到送去的內容」，`repo` 寫「自己讀 repo」（讀了哪個 commit 在 INFO `codex: read the repository itself`）。
- 四個值是 `null`（沒開 codex，或沒有派任何席次就結束）時不印這一行。使用者以 `--no-codex` 關掉時，改印一行 `Codex：沒有派（--no-codex），這次沒有跨模型盲驗`。
- codex 席次沒有完成（findings 有 `cross-model pass incomplete`、`cross-model pass skipped` 或 `cross-model agent did not complete`）時照印，行尾加「；這一席沒有完成」。
- Backend B 沒有 `stats`：填實際傳給 codex-call 的 `--model`、`--effort`、`--service-tier`，最後一段寫「只看得到送去的內容」。

## 解析失敗時

上面那段非零結束（codex-pro 缺席或太舊、哪一層都沒有給 model 或 effort、值含非法字元）→ **整個審閱停在這裡**：

- 把它的 stderr 原樣告訴使用者，不派發任何 agent（Backend B 的 Claude teammates 也不派）。
- 不自己挑一個模型，也不自己改成 `codexEnabled: false`。使用者要的是含 Codex 的審閱；少了這一席要由使用者決定，不能默默少跑。
- 使用者決定不要 Codex 時（`ensemble-code-review`、`ensemble-academic-review` 加 `--no-codex`，其他 skill 不開 Codex），才以 `codexEnabled: false` 重新開始，報告寫明這次沒有跨模型盲驗。

## 沒有內建預設（#49）

engine 與 `bin/codex-call` 都沒有內建的 model / effort。以前兩邊各帶一份 codex-pro 預設值的快照給不傳參的呼叫端用，換代之後會過時，然後默默跑在沒人選的模型上。現在少傳任一個（含空字串）都會停下：

- engine：Codex 那一席開著（`codexEnabled: true`，或沒寫而 profile 是預設就開的 `code`、`academic`）而缺 `codexModel` 或 `codexEffort` → 派發前 throw。
- `bin/codex-call`：新的呼叫（同步或 `--detach`）缺 `--model` 或 `--effort` → exit 1，不建立 run、不送出任何請求。
