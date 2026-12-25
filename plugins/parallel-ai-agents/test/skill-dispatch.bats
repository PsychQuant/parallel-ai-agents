#!/usr/bin/env bats
# ensemble-* skill 怎麼把 engine 交給 Workflow tool（#154）。
# Workflow 只收它自己回傳過的 script 路徑，或 session 的工作目錄與 /add-dir 目錄裡的檔；plugin 目錄裡的
# 路徑會被拒。Claude Code 會把 plugin 的 workflows/ 以「<plugin 名稱>:<meta.name>」註冊成具名 workflow，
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

@test "名字組得出來：plugin 名稱與 meta.name 都不是空的（#154）" {
  [ -n "$PLUGIN_NAME" ]
  [ -n "$META_NAME" ]
}

@test "六個 skill 都以 name 呼叫 engine，沒有一個傳 scriptPath（#154）" {
  local f n=0
  for f in "$SKILLS"/ensemble-*/SKILL.md; do
    n=$((n + 1))
    grep -qF "name: \"$NAME\"" "$f" || { echo "沒有以 $NAME 呼叫：$f"; return 1; }
    if grep -n 'scriptPath' "$f"; then echo "還在傳 scriptPath：$f"; return 1; fi
  done
  [ "$n" -eq 6 ]
}

# row <表格第一欄的粗體開頭>：印出 engine-dispatch.md 那一列
row() { grep -F "| **$1" "$DISPATCH"; }

@test "六個 skill 都核對載入的 script、不符就停掉 run，也都指到 engine-dispatch.md（#154）" {
  local f text
  for f in "$SKILLS"/ensemble-*/SKILL.md; do
    text="$(tr -d '\n' < "$f")"
    [[ "$text" == *'cmp "<回傳的 Script file>" "${CLAUDE_PLUGIN_ROOT}/workflows/ensemble-workflow.js"'*'`TaskStop` 停掉那個 run'*'不採用結果'* ]] || { echo "沒有核對 script：$f"; return 1; }
    [[ "$text" == *'(../../references/engine-dispatch.md)'* ]] || { echo "沒有指到處置表：$f"; return 1; }
  done
}

@test "有 legacy 流程的四個 skill：開新的 run 被拒時改走 legacy，不停住；被擋下、參數寫錯、接回被拒不改走（#154）" {
  local s f line rest='*不算不可用、不得改走的*被擋下（使用者、權限規則、hook 或 auto mode 拒絕）、參數寫錯、接回被拒*'
  for s in code-review lecture-review academic-review; do
    f="$SKILLS/ensemble-$s/SKILL.md"
    line="$(grep 'fallback 到 Backend B' "$f")"
    [[ "$line" == *'`Workflow` tool 不存在，或開新的 run 被拒'*'不要停在這裡'* ]] || { echo "改走的條件不完整：$f"; return 1; }
    # shellcheck disable=SC2053
    [[ "$line" == $rest ]] || { echo "沒有排除其他情形：$f"; return 1; }
  done
  f="$SKILLS/ensemble-compose/SKILL.md"
  line="$(grep '時走這裡' "$f")"
  [[ "$line" == *'`Workflow` tool 不存在，或開新的 run 被拒'*'不要停下來'* ]] || { echo "改走的條件不完整：$f"; return 1; }
  # shellcheck disable=SC2053
  [[ "$line" == $rest ]] || { echo "沒有排除其他情形：$f"; return 1; }
}

@test "ensemble-eval 沒有 legacy 流程：不可用、被擋下、script 不符都停下來、不評分（#154）" {
  local text
  text="$(tr -d '\n' < "$SKILLS/ensemble-eval/SKILL.md")"
  [[ "$text" == *'都不評分'*'或開新的 run 被拒'*'被擋下'*'核對 script 不符'*'第一次遇到就停，跳過 Phase 2 與 3'*'K 次裡跑完幾次'*'留著 results 目錄'* ]]
}

@test "engine-dispatch.md 的處置表：每一列的情形與做法都在，被擋下排第一（#154）" {
  grep -qF "Workflow({name: \"$NAME\", args})" "$DISPATCH"
  [[ "$(grep -A2 '^| 情形' "$DISPATCH" | tail -1)" == '| **被擋下**'*'PreToolUse hook'*'auto mode'*'停下來告訴使用者，不改跑 legacy 流程'* ]]
  [[ "$(row '沒有 `Workflow` tool')" == *'| workflow backend 不可用 |' ]]
  [[ "$(row '接回')" == *'還在跑時，不得改跑 legacy 流程'* ]]
  [[ "$(row '參數寫錯，沒有啟動')" == *'改好再呼叫，不改跑 legacy 流程'* ]]
  [[ "$(row '參數寫錯，但拿到了 Run ID')" == *'開新的 run；不用同一組參數接回，不改跑 legacy 流程'* ]]
  [[ "$(row '開新的 run 被拒')" == *"$NAME\" not found"*'| workflow backend 不可用 |' ]]
  [[ "$(row '有 Run ID，席次跑到一半')" == *'不是 backend 不可用'* ]]
}

@test "engine-dispatch.md：backend 不可用時四個 skill 改走 legacy、eval 不評分、minutes 停下來（#154）" {
  local text
  text="$(sed -n '/^## workflow backend 不可用時/,$p' "$DISPATCH" | tr -d '\n')"
  [[ "$text" == *'code、lecture、academic'*'compose'*'改走 legacy 流程，不要停在這裡'*'拿掉 `team_name`'*'外部 lens'*'**eval**'*'第一次被拒就停'*'**minutes**'*'停下來告訴使用者'*'`Available:` 清單'* ]]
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
