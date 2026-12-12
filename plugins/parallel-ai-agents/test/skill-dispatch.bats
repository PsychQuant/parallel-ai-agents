#!/usr/bin/env bats
# ensemble-* skill 怎麼把 engine 交給 Workflow tool（#104）。
# Claude Code 會把 plugin 的 workflows/ 以 plugin 名稱註冊成具名 workflow，所以以名字
# （parallel-ai-agents:pai-ensemble）或以 scriptPath 都解析得到。這裡鎖住的是一致：每個 skill
# 用同一種派發方式（scriptPath 傳 workflows/ensemble-workflow.js），以及 engine 檔頭不再寫
# 「plugin 不能註冊具名 workflow」。若日後全部改用名字，連同這個檔一起改。

setup() {
  SKILLS="${BATS_TEST_DIRNAME}/../skills"
  ENGINE="${BATS_TEST_DIRNAME}/../workflows/ensemble-workflow.js"
}

@test "每個提到 Workflow 的 skill 都以 scriptPath 傳 workflows/ensemble-workflow.js（#104）" {
  local f n=0
  for f in "$SKILLS"/*/SKILL.md; do
    grep -q 'Workflow' "$f" || continue
    n=$((n + 1))
    grep -q 'scriptPath' "$f" || { echo "沒有 scriptPath：$f"; return 1; }
    grep -q 'workflows/ensemble-workflow.js' "$f" || { echo "沒有 engine 路徑：$f"; return 1; }
  done
  [ "$n" -ge 6 ]
}

@test "engine 檔頭不再說 plugin 不能註冊具名 workflow，並寫出名字（#104）" {
  run grep -n 'cannot register a NAMED workflow' "$ENGINE"
  [ "$status" -eq 1 ]
  grep -q 'parallel-ai-agents:pai-ensemble' "$ENGINE"
}
