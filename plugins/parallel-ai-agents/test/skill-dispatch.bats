#!/usr/bin/env bats
# ensemble-* skill 怎麼把 engine 交給 Workflow tool（#154）。
# Workflow 只收它自己回傳過的 script 路徑，或 session 本來就讀得到的檔；預設權限下 plugin 目錄裡的路徑
# 會被拒。Claude Code 會把 plugin 的 workflows/ 以「<plugin 名稱>:<meta.name>」註冊成具名 workflow，
# 所以 skill 一律以名字呼叫。名字從 plugin.json 與 engine 的 meta 讀出來組，兩邊任一改名這裡就紅。

setup() {
  ROOT="${BATS_TEST_DIRNAME}/.."
  SKILLS="$ROOT/skills"
  ENGINE="$ROOT/workflows/ensemble-workflow.js"
  DISPATCH="$ROOT/references/engine-dispatch.md"
  PLUGIN_NAME="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["name"])' "$ROOT/.claude-plugin/plugin.json")"
  META_NAME="$(sed -n "/^export const meta = {/,/^}/s/^  name: '\([^']*\)',\$/\1/p" "$ENGINE")"
  NAME="$PLUGIN_NAME:$META_NAME"
}

# 會呼叫 engine 的 skill。ensemble-contribute-lenses 只整理 lens 檔、不跑審閱，所以不在裡面（下面有一條測試守著）。
engine_skills() {
  local f
  for f in "$SKILLS"/ensemble-*/SKILL.md; do
    case "$f" in */ensemble-contribute-lenses/SKILL.md) ;; *) printf '%s\n' "$f" ;; esac
  done
}

@test "名字組得出來：plugin 名稱與 meta.name 都不是空的（#154）" {
  [ -n "$PLUGIN_NAME" ]
  [ -n "$META_NAME" ]
}

@test "六個 skill 都以 name 呼叫 engine，沒有一個傳 scriptPath（#154）" {
  local f n=0
  while IFS= read -r f; do
    n=$((n + 1))
    grep -qF "name: \"$NAME\"" "$f" || { echo "沒有以 $NAME 呼叫：$f"; return 1; }
    if grep -n 'scriptPath' "$f"; then echo "還在傳 scriptPath：$f"; return 1; fi
  done < <(engine_skills)
  [ "$n" -eq 6 ]
}

@test "ensemble-contribute-lenses 不呼叫 engine，所以不在上面那六個裡（#39、#154）" {
  run grep -nF -e '`Workflow`' -e 'Workflow(' -e "$NAME" -e 'scriptPath' "$SKILLS/ensemble-contribute-lenses/SKILL.md"
  [ "$status" -eq 1 ]
}

# row <表格第一欄的粗體開頭>：印出 engine-dispatch.md 那一列
row() { grep -F "| **$1" "$DISPATCH"; }

@test "六個 skill 都核對載入的 script、不符就停掉 run，也都指到 engine-dispatch.md（#154）" {
  local f text
  while IFS= read -r f; do
    text="$(tr -d '\n' < "$f")"
    [[ "$text" == *'下一個動作就是核對載入的 script，不要等完成通知'*'cmp "<回傳的 Script file>" "${CLAUDE_PLUGIN_ROOT}/workflows/ensemble-workflow.js"'*'不同或檔案讀不到，'*'就以 `TaskStop` 停掉那個 run、不採用結果'*'旁邊寫明沒有核對'* ]] || { echo "沒有核對 script：$f"; return 1; }
    [[ "$text" == *'(../../references/engine-dispatch.md)'* ]] || { echo "沒有指到處置表：$f"; return 1; }
  done < <(engine_skills)
}

@test "有 legacy 流程的四個 skill：開新的 run 被拒時改走 legacy，不停住；被擋下、參數寫錯、接回被拒不改走（#154）" {
  local s f line rest='*不算不可用、不得改走的*被擋下（使用者、權限規則、hook 或 auto mode 拒絕）、參數寫錯、接回被拒*'
  for s in code-review lecture-review academic-review; do
    f="$SKILLS/ensemble-$s/SKILL.md"
    line="$(grep 'fallback 到 Backend B' "$f")"
    [[ "$line" == *'`Workflow` tool 不存在，或開新的 run 被拒'*'不要停在這裡'* ]] || { echo "改走的條件不完整：$f"; return 1; }
    # shellcheck disable=SC2053
    [[ "$line" == $rest ]] || { echo "沒有排除其他情形：$f"; return 1; }
    grep '下一個動作就是核對' "$f" | grep -q '停下來，不改跑 legacy' || { echo "script 不符時沒有停下來：$f"; return 1; }
    [ "$(grep -c '沒有 `TeamCreate` 時例外' "$f")" -eq 2 ] || { echo "同一個 message 的規定沒有寫例外：$f"; return 1; }
  done
  f="$SKILLS/ensemble-compose/SKILL.md"
  line="$(grep '時走這裡' "$f")"
  [[ "$line" == *'`Workflow` tool 不存在，或開新的 run 被拒'*'不要停下來'* ]] || { echo "改走的條件不完整：$f"; return 1; }
  # shellcheck disable=SC2053
  [[ "$line" == $rest ]] || { echo "沒有排除其他情形：$f"; return 1; }
  grep '下一個動作就是核對' "$f" | grep -q '停下來，不改跑 legacy' || { echo "script 不符時沒有停下來：$f"; return 1; }
  grep -q '沒有 `TeamCreate` 時例外' "$f" || { echo "同一個 message 的規定沒有寫例外：$f"; return 1; }
}

@test "ensemble-eval 沒有 legacy 流程：不可用、被擋下、script 不符都停下來、不評分（#154）" {
  local text
  text="$(tr -d '\n' < "$SKILLS/ensemble-eval/SKILL.md")"
  [[ "$text" == *'都不評分'*'或開新的 run 被拒'*'被擋下'*'核對 script 不符'*'第一次遇到就停，跳過 Phase 2 與 3'*'K 次裡跑完幾次'*'留著 results 目錄'* ]]
}

@test "engine-dispatch.md 的處置表：每一列的情形與做法都在，被擋下排第一（#154）" {
  grep -qF "Workflow({name: \"$NAME\", args})" "$DISPATCH"
  [[ "$(grep -A2 '^| 情形' "$DISPATCH" | tail -1)" == '| **被擋下**'*'PreToolUse hook'*'auto mode'*'| 停下來 |' ]]
  [[ "$(sed -n '/^## 呼叫不成時/,/^|/p' "$DISPATCH" | tr -d '\n')" == *'用第一個符合的'*'停下來，但不刪檔'* ]]
  [[ "$(row '沒有 `Workflow` tool')" == *'deny 規則'*'| workflow backend 不可用；報告裡寫出'* ]]
  [[ "$(row '接回')" == *'還在跑時，不得改跑 legacy 流程'* ]]
  [[ "$(row '參數寫錯，沒有啟動')" == *'改好再呼叫，不改跑 legacy 流程'* ]]
  [[ "$(row '參數寫錯，但拿到了 Run ID')" == *'開新的 run；不用同一組參數接回，不改跑 legacy 流程'* ]]
  [[ "$(row '開新的 run 被拒')" == *"$NAME\" not found"*'| workflow backend 不可用 |' ]]
  [[ "$(row '有 Run ID，席次跑到一半')" == *'不是 backend 不可用'* ]]
}

# engine 開頭的參數檢查：每一個 `throw new Error` 的訊息（含寫在 `if (…)` 同一行的），取到第一個 `${` 或 ` — ` 為止；
# 參數名本身是變數的，印成 `invalid <參數名>`
throw_prefixes() {
  python3 -I - "$ENGINE" <<'PY'
import re, sys
src = open(sys.argv[1], encoding="utf-8").read()
for m in re.finditer(r"^(?! *(?://|\*)).*?\bthrow new Error\(\s*(.)", src, re.M):
    lit = re.match(r"`([^`$]+)", src[m.start(1):])
    if not lit: sys.exit("看不懂的 throw：" + src[m.start():m.start() + 80])
    p = lit.group(1).split(" — ")[0].strip()
    print("invalid <參數名>" if p == "invalid" else p)
PY
}

@test "engine 因為參數寫錯而丟出的每一種錯誤，處置表那一列都列出來（#154）" {
  local line p n=0
  line="$(row '參數寫錯，但拿到了 Run ID')"
  throw_prefixes > "$BATS_TEST_TMPDIR/prefixes"
  while IFS= read -r p; do
    n=$((n + 1))
    [[ "$line" == *"\`$p"[\`\ ]* ]] || { echo "處置表沒有列：$p"; return 1; }
  done < "$BATS_TEST_TMPDIR/prefixes"
  echo "throw 的個數：$n"
  [ "$n" -ge 13 ]
}

@test "engine-dispatch.md：拿到 Run ID 就核對；停下來時只有開新的 run 才刪暫存檔（#154）" {
  local text
  text="$(sed -n '/^## 啟動後先核對/,/^## 停下來時/p' "$DISPATCH" | tr -d '\n')"
  [[ "$text" == *'拿到 Run ID 後，下一個動作就是核對，不要等完成通知'*'cmp "<回傳的 Script file>"'*'**相同**：照常進行'*'**不同，或檔案讀不到**：以 `TaskStop` 停掉那個 run，不採用它的結果，然後停下來'*'plugin 剛升級過'*'**沒有回傳 `Script file`**'*'verdict 旁邊'* ]]
  text="$(sed -n '/^## 停下來時/,/^## 呼叫不成時/p' "$DISPATCH" | tr -d '\n')"
  [[ "$text" == *'不改跑 legacy 流程，也不重試'*'開新的 run 時刪掉；接回時保留'*'多輪審閱'*'整個停止'* ]]
}

@test "engine-dispatch.md：backend 不可用時四個 skill 改走 legacy、eval 不評分、minutes 停下來（#154）" {
  local text
  text="$(sed -n '/^## workflow backend 不可用時/,$p' "$DISPATCH" | tr -d '\n')"
  [[ "$text" == *'code、lecture、academic'*'compose'*'改走 legacy 流程，不要停在這裡'*'拿掉 `team_name`'*'優先於 skill 裡'*'不派外部 lens'*'compose 例外'*'**eval**'*'第一次被拒就停，不跑評分'*'**minutes**'*'停下來'*'`Available:` 清單'*'略去'*'寫成 `~`'* ]]
}

@test "engine 對參數寫錯的說明不再叫呼叫端改走 legacy（#154）" {
  run grep -nE "fall back to the legacy backend" "$ENGINE"
  [ "$status" -eq 1 ]
}

@test "接回的寫法也以 name 呼叫（checkpoint-protocol.md，#154）" {
  grep -qF "Workflow({name: \"$NAME\", resumeFromRunId, args})" "$ROOT/references/checkpoint-protocol.md"
  run grep -nF 'Workflow({scriptPath' "$ROOT/references/checkpoint-protocol.md"
  [ "$status" -eq 1 ]
}

@test "engine 檔頭寫出名字，不再說 plugin 不能註冊具名 workflow（#154）" {
  grep -qF "name: \"$NAME\"" "$ENGINE"
  run grep -n 'cannot register a NAMED workflow' "$ENGINE"
  [ "$status" -eq 1 ]
}
