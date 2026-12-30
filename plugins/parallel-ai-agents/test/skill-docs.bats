#!/usr/bin/env bats
# skills/ 底下的每個 skill，在 repo 根目錄的 README.md 與本 plugin 的 CLAUDE.md 都要各有一列（#85）。
# README 的列是 | `/<skill>` | …，CLAUDE.md 的列是 | `/parallel-ai-agents:<skill>` | …。
# 新增 skill 卻忘了寫進文件時這裡會紅。檢查本身先在拋棄式的副本上證明會紅（加一個沒寫進文件的 skill、
# 各拿掉一列），再對真的 repo 跑，比照 lint-*.sh 的 --selftest。

setup() {
  PLUGIN="${BATS_TEST_DIRNAME}/.."
  SKILLS="$PLUGIN/skills"
  README="$PLUGIN/../../README.md"
  CLAUDE="$PLUGIN/CLAUDE.md"
}

# $1 skills 目錄、$2 README、$3 CLAUDE.md。缺的每一筆印一行，有缺就回 1；一個 skill 都找不到也回 1。
check_skill_docs() {
  local skills=$1 readme=$2 claude=$3 d name n=0 missing=0
  for d in "$skills"/*/; do
    [ -d "$d" ] || continue
    name=$(basename "$d")
    n=$((n + 1))
    grep -qE "^\| \`/${name}\` \|" "$readme" || { echo "README.md 沒有 ${name} 那一列"; missing=1; }
    grep -qE "^\| \`/parallel-ai-agents:${name}\` \|" "$claude" || { echo "CLAUDE.md 沒有 ${name} 那一列"; missing=1; }
  done
  [ "$n" -gt 0 ] || { echo "在 ${skills} 底下找不到任何 skill"; return 1; }
  return "$missing"
}

# 把真的 skills 目錄名、README、CLAUDE.md 複製到暫存目錄，給 selftest 改
copy_docs() {
  FX="${BATS_TEST_TMPDIR}/fx"
  mkdir -p "$FX/skills"
  local d
  for d in "$SKILLS"/*/; do mkdir "$FX/skills/$(basename "$d")"; done
  cp "$README" "$FX/README.md"
  cp "$CLAUDE" "$FX/CLAUDE.md"
}

@test "selftest：多一個沒寫進文件的 skill → 兩個檔都報缺（#85）" {
  copy_docs
  mkdir "$FX/skills/ensemble-zzz-review"
  run check_skill_docs "$FX/skills" "$FX/README.md" "$FX/CLAUDE.md"
  [ "$status" -eq 1 ]
  [[ "$output" == *"README.md 沒有 ensemble-zzz-review 那一列"* ]]
  [[ "$output" == *"CLAUDE.md 沒有 ensemble-zzz-review 那一列"* ]]
}

@test "selftest：README 少一列 → 只報 README（#85）" {
  copy_docs
  grep -v '^| `/ensemble-minutes-review` |' "$README" > "$FX/README.md"
  run check_skill_docs "$FX/skills" "$FX/README.md" "$FX/CLAUDE.md"
  [ "$status" -eq 1 ]
  [ "$output" = "README.md 沒有 ensemble-minutes-review 那一列" ]
}

@test "selftest：CLAUDE.md 少一列 → 只報 CLAUDE.md；名字是另一個 skill 的前綴也不算（#85）" {
  copy_docs
  grep -v '^| `/parallel-ai-agents:ensemble-eval` |' "$CLAUDE" > "$FX/CLAUDE.md"
  mkdir "$FX/skills/ensemble-code"
  run check_skill_docs "$FX/skills" "$FX/README.md" "$FX/CLAUDE.md"
  [ "$status" -eq 1 ]
  [[ "$output" == *"CLAUDE.md 沒有 ensemble-eval 那一列"* ]]
  [[ "$output" == *"README.md 沒有 ensemble-code 那一列"* ]]
  [[ "$output" != *"README.md 沒有 ensemble-eval"* ]]
}

@test "selftest：skills 目錄是空的 → 失敗，不是空洞的通過（#85）" {
  copy_docs
  rm -rf "$FX/skills"/*
  run check_skill_docs "$FX/skills" "$FX/README.md" "$FX/CLAUDE.md"
  [ "$status" -eq 1 ]
}

@test "README.md 與 CLAUDE.md 都列出 skills/ 底下的每一個 skill（#85）" {
  run check_skill_docs "$SKILLS" "$README" "$CLAUDE"
  echo "$output"
  [ "$status" -eq 0 ]
}

@test "test/README.md 的表：每一支 .bats 與 .test.mjs 恰好一列（#85）" {
  local f name n=0 bad=0
  for f in "${BATS_TEST_DIRNAME}"/*.bats "${BATS_TEST_DIRNAME}"/*.test.mjs; do
    name=${f##*/}; n=$((n + 1))
    [ "$(grep -cF "| \`$name\` |" "${BATS_TEST_DIRNAME}/README.md")" -eq 1 ] || { echo "$name 不是恰好一列"; bad=1; }
  done
  [ "$n" -gt 10 ]
  [ "$bad" -eq 0 ]
}

@test "ensemble-compose 的內建 lens 表與 references/builtin-lenses.csv 逐條相同（#85）" {
  python3 -I -c 'import csv, sys
for r in csv.DictReader(open(sys.argv[1], encoding="utf-8")):
    if r["key"]: print(r["profile"] + "." + r["key"])' "$PLUGIN/references/builtin-lenses.csv" | sort > "$BATS_TEST_TMPDIR/catalog"
  sed -n 's/^| `\([a-z]*\.[a-z0-9-]*\)` |.*/\1/p' "$SKILLS/ensemble-compose/SKILL.md" | grep -v '^profile\.lens$' | sort > "$BATS_TEST_TMPDIR/table"
  [ "$(wc -l < "$BATS_TEST_TMPDIR/catalog")" -gt 10 ]
  diff "$BATS_TEST_TMPDIR/catalog" "$BATS_TEST_TMPDIR/table"
}
