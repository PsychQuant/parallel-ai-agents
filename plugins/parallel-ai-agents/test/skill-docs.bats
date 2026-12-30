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

@test "CHANGELOG：同一條底下沒有兩個開頭 40 字相同的子項（合併時新舊兩版都留下來就會這樣）" {
  run python3 -I -c 'import re, sys
stack, seen, bad = [], {}, 0
for n, line in enumerate(open(sys.argv[1], encoding="utf-8"), 1):
    if line.startswith("#"): stack = [(-1, n)]
    m = re.match(r"( *)- (.{40})", line)
    if not m: continue
    depth = len(m[1])
    while stack and stack[-1][0] >= depth: stack.pop()
    key = (stack[-1][1] if stack else 0, m[2])
    if key in seen: print("第", seen[key], "行與第", n, "行：", m[2]); bad = 1
    seen[key] = n
    stack.append((depth, n))
sys.exit(bad or len(seen) < 100)' "$PLUGIN/CHANGELOG.md"
  echo "$output"
  [ "$status" -eq 0 ]
}

@test "ensemble-compose 的內建 lens 表與 references/builtin-lenses.csv 逐條相同（#85）" {
  python3 -I -c 'import csv, sys
for r in csv.DictReader(open(sys.argv[1], encoding="utf-8")):
    if r["key"]: print(r["profile"] + "." + r["key"])' "$PLUGIN/references/builtin-lenses.csv" | sort > "$BATS_TEST_TMPDIR/catalog"
  sed -n 's/^| `\([a-z]*\.[a-z0-9-]*\)` |.*/\1/p' "$SKILLS/ensemble-compose/SKILL.md" | grep -v '^profile\.lens$' | sort > "$BATS_TEST_TMPDIR/table"
  [ "$(wc -l < "$BATS_TEST_TMPDIR/catalog")" -gt 10 ]
  diff "$BATS_TEST_TMPDIR/catalog" "$BATS_TEST_TMPDIR/table"
}

@test "ensemble-academic-review：全文由 file 給，不放進 contextBlock；.docx 與 .pdf 先轉成文字檔，minutes 也一樣（#117）" {
  # 超過 8,000 字元的 contextBlock 整塊不送 Codex，連 focus 都收不到；全文放進去幾乎一定超過
  local f="$SKILLS/ensemble-academic-review/SKILL.md" args phase1
  args="$(grep -m1 '"contextBlock":' "$f")"
  [ -n "$args" ]
  [[ "$args" != *"<全文"* && "$args" == *"不放全文"* ]]
  grep -q '"contextFile":' "$f"
  phase1="$(awk '/^### Phase 1/ {f=1; next} f && /^### / {exit} f' "$f")"
  [[ "$phase1" == *"不放全文"* ]]
  # 這兩種格式沒有席次讀得到的文字，全文拿掉之後要另有來源
  [[ "$phase1" == *".docx"*".pdf"*"文字檔"*"\`file\`"* ]]
  [[ "$phase1" == *"要改稿時改原檔"* ]]
  # ensemble-minutes-review 也收 .docx：開 Codex 時給原檔，codex-call 讀不了
  grep -qE '^- `MINUTES_FILE`.*`\.docx` 先取出文字.*args 的 `file` 都用這個檔.*要改的仍是原檔' "$SKILLS/ensemble-minutes-review/SKILL.md"
}

@test "ensemble-compose：表裡需要逐字稿的內建 lens 有地方給逐字稿，沒給就先問，不空跑（#20）" {
  local f="$SKILLS/ensemble-compose/SKILL.md" n
  n="$(grep -cE '^\| `[a-z]+\.[a-z-]+` \|.*`srtFile`' "$f")"
  [ "$n" -ge 1 ]
  grep -m1 '^argument-hint:' "$f" | grep -qF '[--srt '
  grep -qE '^--srt .*' "$f"
  grep -q '"srtFile":' "$f"
  grep -q '沒給 `--srt`' "$f"
}

@test "ensemble-compose：給了 --srt 就要有 lens 用到它；legacy 流程也把逐字稿交給需要的 lens（#20）" {
  local f="$SKILLS/ensemble-compose/SKILL.md" p0 legacy
  p0="$(awk '/^### Phase 0/ {f=1; next} f && /^### Phase 1/ {exit} f' "$f")"
  [[ "$p0" == *"給了 \`--srt\` 卻沒有 lens 會用到"*"先問使用者"*"needsSrt: true"* ]]
  # 少了這一段，legacy 流程的 lens 只有「對照逐字稿」的 focus，沒有路徑，報告看起來卻像對過
  legacy="$(awk '/^## Legacy fallback/ {f=1; next} f && /^## / {exit} f' "$f")"
  [[ "$legacy" == *"\`--srt\`"*"needsSrt"*"逐字稿路徑："*"分段讀取"*"沒給"* ]]
}

@test "ensemble-minutes-review：加 Codex 那一席時，寫出它不能替哪些 lens 背書（要逐字稿的全部），以及 .docx 先轉成文字檔（#73）" {
  local f="$SKILLS/ensemble-minutes-review/SKILL.md" p k n=0
  p="$(grep -F '**要加 Codex 那一席**' "$f")"
  p="${p#*Codex 拿不到逐字稿}"
  for k in $(sed -n 's/^| `\([a-z-]*\)` | ✓ |.*/\1/p' "$f"); do
    n=$((n + 1))
    [[ "${p%%背書*}" == *"\`$k\`"* ]] || { echo "沒寫到 $k"; return 1; }
  done
  [ "$n" -ge 3 ]
  grep -F '**要加 Codex 那一席**' "$f" | grep -qE '`\.docx` 要照 Phase 0 給轉出的文字檔'
  grep -E '^- `MINUTES_FILE`' "$f" | grep -qE '原檔.*指紋命令的 `DOCS`'
}

@test "lens-layers.md 寫到 engine 會給的每一種 lens 處置，撞名與打錯 override 都要印出來（#29）" {
  local f="$BATS_TEST_DIRNAME/../references/lens-layers.md" a n=0 sec
  for a in $(grep -oE "action: '[a-z]+'" "$BATS_TEST_DIRNAME/../workflows/ensemble-workflow.js" | sort -u | cut -d"'" -f2); do
    n=$((n + 1))
    grep -qF "\`$a\`" "$f" || { echo "沒寫到：$a"; return 1; }
  done
  [ "$n" -ge 3 ]
  sec="$(awk '/^### 4\. / {f=1; next} f && /^#+ / {exit} f' "$f")"
  [[ "$sec" == *"沒派出的 lens 要列出來"*'`action === "ignored"`'* ]]
  [[ "$sec" == *"標了 \`override\`"*"處置卻是 \`added\`"* ]]
  # --include 拉進來的與 --lens 給的都沒有 CSV 列可以標 override，要給做得到的做法
  [[ "$sec" == *"\`origin\` 是 \`include\`"*"拿掉先到的"* ]]
  [[ "$sec" == *"以 \`--lens\` 給的"*"改放進 --lens-file 的 CSV"* ]]
}

@test "舊路徑（legacy）也把 context 檔交給每個席次：engine-dispatch.md 寫出怎麼給、Codex 收不到（#117）" {
  # contextFile 是 engine 的參數，Backend B 的模板只有 {context}：沒寫的話，移到檔案裡的背景誰都沒看到
  local sec
  sec="$(awk '/^## workflow backend 不可用時/ {f=1; next} f && /^## / {exit} f' "$PLUGIN/references/engine-dispatch.md")"
  [[ "$sec" == *"context 檔"*"\`{context}\`"*"絕對路徑"*"Read"*"Codex 收不到"* ]]
}

@test "code-review 的報告範本：--no-codex 時不寫「獨立盲驗」（#49）" {
  local f="$SKILLS/ensemble-code-review/SKILL.md" who
  who="$(awk '/^### 審閱者/ {f=1; next} f && /^### / {exit} f' "$f")"
  [[ "$(grep -F '**Codex**' <<<"$who")" == *"\`--no-codex\`"*"沒有派（--no-codex）"* ]]
  [[ "$(grep -F '**Codex 看到的範圍**' <<<"$who")" == *"\`--no-codex\`"*"省略這一行"* ]]
}

@test "叫人把長的 context 寫成檔案的 skill，都寫明放在被審的目錄之外、報告完成後才刪（#117）" {
  local f p n=0
  for f in "$SKILLS"/*/SKILL.md; do
    grep -q 'contextFile' "$f" || continue
    n=$((n + 1))
    p="$(grep -F '**context 檔放在哪裡、何時刪**' "$f")" || { echo "沒寫：$f"; return 1; }
    [[ "$p" == *'`mktemp -d`'*'不要放在被審的目錄'*'接回'*'才刪'* ]] || { echo "$f：$p"; return 1; }
    grep -q '"contextFile":' "$f" || { echo "args 範本沒有 contextFile：$f"; return 1; }
  done
  [ "$n" -ge 2 ]
}

@test "ensemble-minutes-review：--replicas 與 --model 在 Phase 0 解析，也真的交給 engine（#20）" {
  # 這兩個旗標寫在 argument-hint 裡，args 卻曾經寫死 1 與 sonnet：給了不生效，也沒有提示
  local f="$SKILLS/ensemble-minutes-review/SKILL.md" p0 args
  p0="$(awk '/^### Phase 0/ {f=1; next} f && /^### / {exit} f' "$f")"
  args="$(awk '/^Workflow\(\{/ {f=1} f; f && /^\}\}\)/ {exit}' "$f")"
  [[ "$p0" == *'- `--replicas`：'* && "$p0" == *'- `--model`：'* ]]
  grep -qE '^  replicas: <[^>]*--replicas' <<<"$args"
  grep -qE '^  agentModel: "<[^>]*model' <<<"$args"
}

@test "Codex 失敗回報的開頭：engine 會寫的每一種，code-review 與 compose 的報告說明都認得（#27 #125）" {
  # 少認一種，那一則的多行引用區塊會整段塞進表格的一格
  local lead head n=0 s
  while IFS= read -r lead; do
    n=$((n + 1))
    head="${lead%%(*}"; if [ "$head" = "$lead" ]; then head="$lead:"; else head="$head("; fi
    for s in ensemble-code-review ensemble-compose; do
      grep -F 'codex leg 失敗 finding 的 render' "$SKILLS/$s/SKILL.md" | grep -qF "\`$head\`" || { echo "$s 沒寫到：$head"; return 1; }
    done
  done < <(grep -oE "\blead(:| =) '[^']+'" "$PLUGIN/workflows/ensemble-workflow.js" | cut -d"'" -f2 | sort -u)
  [ "$n" -ge 3 ]
}

@test "Backend B 的例外與重點：--codex-repo 不改走 legacy、--focus 接進 --instructions、academic 的 lens 用 academic 的時限（#125）" {
  local code="$SKILLS/ensemble-code-review/SKILL.md"
  grep -F '**workflow backend 不可用**' "$code" | grep -qE '帶 `--codex-repo` 時例外.*停下來告訴使用者，#125）'
  grep -F '不要另外組 prompt' "$code" | grep -qE '`--focus` 時，接在 `--instructions`'
  grep -F -- '`--base academic` 時改用 `ensemble-academic-review` Backend B 的 2b' "$SKILLS/ensemble-compose/SKILL.md" | grep -qF -- '`--max-time 900`、最多輪詢 34 次'
}
