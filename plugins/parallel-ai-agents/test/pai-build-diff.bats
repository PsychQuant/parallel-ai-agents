#!/usr/bin/env bats
# pai-build-diff 的 bats 測試 —— 把 ensemble-code-review diff 模式 3 輪人工 re-audit
# 抓到的 bug 全部固化成 regression。
#
# 跑法：bats test/pai-build-diff.bats   （需 brew install bats-core）
# 只用 bats-core 內建（run/$status/$output），不依賴 bats-assert/bats-support。
#
# --pr 的 happy-path 需要 live gh + 網路 + 真 PR，不在單元測試範圍；此處只測
# --pr 的「N 驗證在 gh 之前」（injection / 非正整數被擋）這個會出 bug 的部分。

setup() {
  # 先拿掉呼叫者環境裡 git 的 repo-local 變數（GIT_DIR、GIT_WORK_TREE、GIT_INDEX_FILE 等，清單由
  # git rev-parse --local-env-vars 給）。linked worktree 的 hook 與 rebase --exec 會匯出這些變數；
  # 不拿掉，下面的 git 與被測的 bin 會寫進呼叫者的 repo，而不是 BATS_TEST_TMPDIR 底下的暫存 repo（#121）。
  local v
  for v in $(git rev-parse --local-env-vars); do unset "$v"; done
  BIN="${BATS_TEST_DIRNAME}/../bin/pai-build-diff"
  REPO="${BATS_TEST_TMPDIR}/repo"
  git init -q "$REPO"
  git -C "$REPO" config user.email t@example.com
  git -C "$REPO" config user.name tester
  git -C "$REPO" config commit.gpgsign false
  printf 'v1\n' > "$REPO/a.txt"; git -C "$REPO" add a.txt; git -C "$REPO" commit -qm c1
  printf 'v2\n' > "$REPO/a.txt"; git -C "$REPO" add a.txt; git -C "$REPO" commit -qm c2
  # 此時 REPO：2 commits、工作樹乾淨
}

# 小工具：把 tracked 檔改成有 uncommitted 變更
dirty() { printf 'wip\n' >> "$REPO/a.txt"; }

# ── 退出碼契約 ──────────────────────────────────────────────

@test "--diff 乾淨工作樹 → exit 3（無變更可審，非錯誤）" {
  run "$BIN" -C "$REPO" --diff
  [ "$status" -eq 3 ]
  [[ "$output" == *"無變更可審"* ]]
}

@test "--diff 有 uncommitted 變更 → exit 0 且含該檔 diff" {
  dirty
  run "$BIN" -C "$REPO" --diff
  [ "$status" -eq 0 ]
  [[ "$output" == *"diff --git a/a.txt b/a.txt"* ]]
  [[ "$output" == *"+wip"* ]]
}

@test "非 git repo → exit 1" {
  mkdir "$BATS_TEST_TMPDIR/plain"
  run "$BIN" -C "$BATS_TEST_TMPDIR/plain" --diff
  [ "$status" -eq 1 ]
  [[ "$output" == *"不在 git repo 內"* ]]
}

# ── --diff 含 untracked 新檔 ────────────────────────────────

@test "--diff 含 untracked 一般新檔（不靜默漏審）" {
  printf 'brand new\n' > "$REPO/b.txt"
  run "$BIN" -C "$REPO" --diff
  [ "$status" -eq 0 ]
  [[ "$output" == *"b.txt"* ]]
  [[ "$output" == *"+brand new"* ]]
}

@test "untracked symlink → 只列路徑、不 follow（不洩漏目標內容）" {
  printf 'TOP_SECRET_TOKEN_42\n' > "$BATS_TEST_TMPDIR/secret"
  ln -s "$BATS_TEST_TMPDIR/secret" "$REPO/link"
  run "$BIN" -C "$REPO" --diff
  [ "$status" -eq 0 ]
  [[ "$output" == *"僅列路徑"* ]]
  # 關鍵：symlink 目標內容絕不可出現在 diff
  [[ "$output" != *"TOP_SECRET_TOKEN_42"* ]]
}

@test "untracked FIFO → 不卡死、正常結束" {
  mkfifo "$REPO/pipe"
  printf 'real change\n' > "$REPO/c.txt"   # 確保有東西、exit 0
  run "$BIN" -C "$REPO" --diff
  [ "$status" -eq 0 ]
  # 跑到這裡就代表沒卡在 FIFO read
}

@test "untracked 含換行檔名 → git C-quote、不偽造假 diff 行" {
  printf 'payload\n' > "$REPO/$(printf 'wn\nfake.txt')"
  run "$BIN" -C "$REPO" --diff
  [ "$status" -eq 0 ]
  # git 把換行 C-quote 成字面 \n（反斜線+n），不是真換行
  [[ "$output" == *'wn\nfake.txt'* ]]
}

# ── --base / --since（ref 模式） ────────────────────────────

@test "--base <ref> 合法 → exit 0" {
  run "$BIN" -C "$REPO" --base HEAD~1
  [ "$status" -eq 0 ]
  [[ "$output" == *"diff --git"* ]]
}

@test "--since <ref> 合法 → exit 0" {
  run "$BIN" -C "$REPO" --since HEAD~1
  [ "$status" -eq 0 ]
  [[ "$output" == *"diff --git"* ]]
}

@test "--base 缺 ref → exit 1" {
  run "$BIN" -C "$REPO" --base
  [ "$status" -eq 1 ]
  [[ "$output" == *"需要 <ref>"* ]]
}

@test "--base 壞 ref → exit 1（ref 非法）" {
  run "$BIN" -C "$REPO" --base no-such-ref-xyz
  [ "$status" -eq 1 ]
  [[ "$output" == *"ref 非法"* ]]
}

@test "--base injection 'x; rm -rf /' → 被擋（exit 1，永不進 shell）" {
  run "$BIN" -C "$REPO" --base 'x; rm -rf /'
  [ "$status" -eq 1 ]
  [[ "$output" == *"ref 非法"* ]]
}

@test "--base dashed-ref '--config' → 被擋（exit 1，不被當 git option）" {
  run "$BIN" -C "$REPO" --base --config
  [ "$status" -eq 1 ]
  [[ "$output" == *"ref 非法"* ]]
}

# ── --commits（N 模式 + empty-tree base + 驗證） ─────────────

@test "--commits 1 → exit 0" {
  run "$BIN" -C "$REPO" --commits 1
  [ "$status" -eq 0 ]
  [[ "$output" == *"diff --git"* ]]
}

@test "--commits N=TOT → empty-tree base（含 root 全部變更，不越界 fatal）" {
  run "$BIN" -C "$REPO" --commits 2   # repo 剛好 2 commits
  [ "$status" -eq 0 ]
  # empty tree 為 base → 連最初的 a.txt 內容都算新增
  [[ "$output" == *"new file"* ]] || [[ "$output" == *"--- /dev/null"* ]]
}

@test "--commits N>TOT → empty-tree base（不 clamp 成 HEAD~TOT fatal）" {
  run "$BIN" -C "$REPO" --commits 99
  [ "$status" -eq 0 ]
  [[ "$output" == *"diff --git"* ]]
}

@test "--commits 0 → exit 1（排除 0）" {
  run "$BIN" -C "$REPO" --commits 0
  [ "$status" -eq 1 ]
  [[ "$output" == *"需正整數"* ]]
}

@test "--commits 01 → exit 1（排除 leading-zero）" {
  run "$BIN" -C "$REPO" --commits 01
  [ "$status" -eq 1 ]
  [[ "$output" == *"需正整數"* ]]
}

@test "--commits 12345678901（11 位）→ exit 1（防算術溢位）" {
  run "$BIN" -C "$REPO" --commits 12345678901
  [ "$status" -eq 1 ]
  [[ "$output" == *"需正整數"* ]]
}

@test "--commits abc → exit 1（非數字）" {
  run "$BIN" -C "$REPO" --commits abc
  [ "$status" -eq 1 ]
  [[ "$output" == *"需正整數"* ]]
}

# ── --pr：只測「N 驗證在 gh 之前」（injection / 非正整數被擋） ─

@test "--pr injection → 被擋（驗證先於 gh）" {
  run "$BIN" -C "$REPO" --pr 'x; rm -rf /'
  [ "$status" -eq 1 ]
  [[ "$output" == *"需正整數"* ]]
}

@test "--pr 0 → exit 1" {
  run "$BIN" -C "$REPO" --pr 0
  [ "$status" -eq 1 ]
  [[ "$output" == *"需正整數"* ]]
}

# ── 被審的 repo 不可信：它的設定不能讓這支 script 執行別的程式 ─────
# 帶自己 .git/config 的 repo（解壓縮的 tarball、複製來的目錄）是可達的情形。

# 建一個會留下標記檔的 hook；標記檔放在 repo 外。
hostile_hook() {
  MARKER="${BATS_TEST_TMPDIR}/marker"
  HOOK="${BATS_TEST_TMPDIR}/hook.sh"
  printf '#!/bin/sh\ntouch "%s"\n' "$MARKER" > "$HOOK"
  chmod +x "$HOOK"
}

# 同一個設定，直接跑 git diff 會觸發：這個測試的前提是真的。
assert_premise_fires() {
  rm -f "$MARKER"
  ( cd "$REPO" && git diff HEAD >/dev/null 2>&1 </dev/null )
  [ -e "$MARKER" ]
  rm -f "$MARKER"
}

@test "不可信的 repo：core.fsmonitor 不被執行（--diff 與 untracked）" {
  hostile_hook; dirty; printf 'new\n' > "$REPO/u.txt"
  git -C "$REPO" config core.fsmonitor "$HOOK"
  assert_premise_fires
  run "$BIN" -C "$REPO" --diff
  [ "$status" -eq 0 ]
  [ ! -e "$MARKER" ]
  [[ "$output" == *"+wip"* ]]
}

@test "不可信的 repo：diff.external 不被執行，輸出仍是 unified diff" {
  hostile_hook; dirty
  git -C "$REPO" config diff.external "$HOOK"
  assert_premise_fires
  run "$BIN" -C "$REPO" --diff
  [ "$status" -eq 0 ]
  [ ! -e "$MARKER" ]
  [[ "$output" == *"+wip"* ]]
}

@test "不可信的 repo：diff.<driver>.command 與 textconv 不被執行（工作樹與 commit 之間的模式都一樣）" {
  hostile_hook; dirty
  printf '* diff=d\n' > "$REPO/.gitattributes"
  git -C "$REPO" add .gitattributes
  git -C "$REPO" commit -qm attrs
  printf 'more\n' >> "$REPO/a.txt"
  for key in diff.d.command diff.d.textconv; do
    git -C "$REPO" config "$key" "$HOOK"
    assert_premise_fires
    run "$BIN" -C "$REPO" --diff
    [ "$status" -eq 0 ]
    [ ! -e "$MARKER" ]
    run "$BIN" -C "$REPO" --commits 2
    [ "$status" -eq 0 ]
    [ ! -e "$MARKER" ]
    run "$BIN" -C "$REPO" --since HEAD~2
    [ "$status" -eq 0 ]
    [ ! -e "$MARKER" ]
    run "$BIN" -C "$REPO" --base HEAD~2
    [ "$status" -eq 0 ]
    [ ! -e "$MARKER" ]
    git -C "$REPO" config --unset "$key"
  done
}

# index 裡有 stat 過期、內容沒變的檔（解壓縮的 tarball、複製來的目錄就是這樣）：git diff 會刷新並改寫
# index，接著觸發 post-index-change。每次呼叫換一個時間，不然 stat 可能與上一次相同。
stale_index() {
  STALE_HOUR=$(( ${STALE_HOUR:-9} + 1 ))
  touch -t "20000101${STALE_HOUR}00" "$REPO/a.txt"
}

# 兩種放法共用：前提成立（直接跑 git diff 會觸發）、pai-build-diff 不觸發、index 確實被刷新。
assert_index_hook_not_run() {
  stale_index; assert_premise_fires
  stale_index; printf 'new\n' > "$REPO/u.txt"
  local before; before="$(cksum "$REPO/.git/index")"
  run "$BIN" -C "$REPO" --diff
  [ "$status" -eq 0 ]
  [ ! -e "$MARKER" ]
  [[ "$output" == *"+new"* ]]
  [ "$(cksum "$REPO/.git/index")" != "$before" ]
}

@test "不可信的 repo：.git/hooks 的 post-index-change 不被執行（index 過期時 git diff 會改寫 index）" {
  hostile_hook
  mkdir -p "$REPO/.git/hooks"
  cp "$HOOK" "$REPO/.git/hooks/post-index-change"
  assert_index_hook_not_run
}

@test "不可信的 repo：.git/config 的 core.hooksPath 指到的 hook 不被執行" {
  hostile_hook
  mkdir "${BATS_TEST_TMPDIR}/elsewhere"
  cp "$HOOK" "${BATS_TEST_TMPDIR}/elsewhere/post-index-change"
  git -C "$REPO" config core.hooksPath "${BATS_TEST_TMPDIR}/elsewhere"
  assert_index_hook_not_run
}

# partial clone 缺 blob 時，git diff 走 lazy fetch，經 transport 呼叫 repo 設定的 core.gitProxy（R10 DA 實測）。
@test "不可信的 repo：partial clone 缺 blob 時 lazy fetch 不執行 core.gitProxy（--diff 與 --commits）" {
  hostile_hook
  git -C "$REPO" config core.repositoryformatversion 1
  git -C "$REPO" config extensions.partialClone origin
  git -C "$REPO" config remote.origin.url git://127.0.0.1:9/x
  git -C "$REPO" config remote.origin.promisor true
  git -C "$REPO" config core.gitProxy "$HOOK"
  local blob; blob="$(git -C "$REPO" rev-parse HEAD:a.txt)"
  rm -f "$REPO/.git/objects/${blob:0:2}/${blob:2}"
  dirty
  # 前提：直接跑 git diff 會觸發（物件拿不到，git 本身以非零結束，這裡只看標記）
  ( cd "$REPO" && git diff HEAD >/dev/null 2>&1 </dev/null ) || true
  [ -e "$MARKER" ]
  rm -f "$MARKER"
  run "$BIN" -C "$REPO" --diff
  [ ! -e "$MARKER" ]
  run "$BIN" -C "$REPO" --commits 1
  [ ! -e "$MARKER" ]
}

# 上一案靠 GIT_NO_LAZY_FETCH（git 2.45，與部分舊版的安全性更新才有）。不認得它的 git 照樣會去抓，而 repo 自己寫的
# protocol.file.allow=always 蓋得過 -c protocol.allow=never：這時要靠 GIT_ALLOW_PROTOCOL（#45）。
# 替身在 diff 之前照 lazy fetch 的做法跑一次 `git fetch origin`，環境變數與 -c 都沿用。
@test "不認得 GIT_NO_LAZY_FETCH 的 git：lazy fetch 不執行 repo 設定的 uploadpack（protocol.file.allow=always 也一樣）" {
  hostile_hook; dirty
  git -C "$REPO" config remote.origin.url "${BATS_TEST_TMPDIR}/nowhere"
  git -C "$REPO" config remote.origin.uploadpack "$HOOK"
  git -C "$REPO" config protocol.file.allow always
  STUB="${BATS_TEST_TMPDIR}/stub"; mkdir -p "$STUB"
  cat > "$STUB/git" <<'PY'
#!/usr/bin/env python3
import os, subprocess, sys
a, real = sys.argv[1:], os.environ['REAL_GIT']
if 'diff' in a:
    subprocess.run([real] + a[:a.index('diff')] + ['fetch', 'origin'], stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.execv(real, [real] + a)
PY
  chmod +x "$STUB/git"
  export REAL_GIT; REAL_GIT="$(command -v git)"
  # 正向對照：只有 -c protocol.allow=never 時，uploadpack 真的會被執行
  "$STUB/git" -C "$REPO" -c protocol.allow=never diff HEAD >/dev/null 2>&1 </dev/null
  [ -e "$MARKER" ]
  rm -f "$MARKER"
  for mode in "--diff" "--commits 1"; do
    # shellcheck disable=SC2086  # mode 帶參數，要分詞
    PATH="$STUB:$PATH" run "$BIN" -C "$REPO" $mode
    [ "$status" -eq 0 ]
    [ ! -e "$MARKER" ]
  done
}

# ── 用法 / 未知 mode ────────────────────────────────────────

@test "未知 mode --bogus → exit 1 且印『未知 MODE』（多位元組 regression）" {
  run "$BIN" -C "$REPO" --bogus
  [ "$status" -eq 1 ]
  [[ "$output" == *"未知 MODE"* ]]
  # regression：$MODE 緊貼全形『（』曾被 set -u 誤判 unbound variable
  [[ "$output" != *"unbound variable"* ]]
}

@test "無 mode → exit 1（缺 MODE）" {
  run "$BIN" -C "$REPO"
  [ "$status" -eq 1 ]
  [[ "$output" == *"缺 MODE"* ]]
}

@test "--help → exit 0 且含用法" {
  run "$BIN" --help
  [ "$status" -eq 0 ]
  [[ "$output" == *"用法"* ]]
}

# ── 呼叫者的 git 環境不外洩（#121）────────────────────────────
# linked worktree 的 hook 與 rebase --exec 會匯出 GIT_DIR 等變數。在那種環境裡重跑 setup 與被測命令，
# 斷言環境指到的那個 repo 一個位元組都沒變（setup 沒拿掉這些變數時，c1、c2 與 user.* 設定都會寫進
# 那個 repo；「不可信的 repo」那幾案還會把 core.fsmonitor、core.hooksPath 寫進它的 .git/config）。

make_caller_repo() {
  CALLER="${BATS_TEST_TMPDIR}/caller"
  git init -q "$CALLER"
  printf 'caller\n' > "$CALLER/c.txt"
  git -C "$CALLER" add c.txt
  git -C "$CALLER" -c user.name=c -c user.email=c@example.com -c commit.gpgsign=false commit -qm caller
  cp -R "$CALLER" "${BATS_TEST_TMPDIR}/caller.before"
  rm -rf "$REPO"
}

@test "呼叫者環境只有 GIT_DIR 指向另一個 repo → 那個 repo 不變，diff 來自暫存 repo（#121）" {
  make_caller_repo
  export GIT_DIR="$CALLER/.git"
  setup
  dirty
  run "$BIN" -C "$REPO" --diff
  [ "$status" -eq 0 ]
  [[ "$output" == *"+wip"* ]]
  [[ "$output" != *"caller"* ]]
  diff -r "${BATS_TEST_TMPDIR}/caller.before" "$CALLER"
}

@test "呼叫者環境的 GIT_DIR、GIT_WORK_TREE、GIT_INDEX_FILE 指向另一個 repo → 那個 repo 不變（#121）" {
  make_caller_repo
  export GIT_DIR="$CALLER/.git" GIT_WORK_TREE="$CALLER" GIT_INDEX_FILE="$CALLER/.git/index"
  setup
  dirty
  run "$BIN" -C "$REPO" --diff
  [ "$status" -eq 0 ]
  [[ "$output" == *"+wip"* ]]
  run "$BIN" -C "$REPO" --base HEAD~1
  [ "$status" -eq 0 ]
  [[ "$output" == *"+v2"* ]]
  run "$BIN" -C "$REPO" --commits 2
  [ "$status" -eq 0 ]
  diff -r "${BATS_TEST_TMPDIR}/caller.before" "$CALLER"
}

# ── SKILL.md 的暫存檔：建立與刪除在不同的 Bash 呼叫（#156）──────────

# $1 = 用來認出那一段的字串；印出 SKILL.md 裡第一個含有它的 bash 區塊
skill_block() {
  awk -v want="$1" '/^```bash$/ {f=1; buf=""; next} f && /^```$/ {if (index(buf, want)) {printf "%s", buf; exit} f=0; next} f {buf = buf $0 "\n"}' \
    "${BATS_TEST_DIRNAME}/../skills/ensemble-code-review/SKILL.md"
}

@test "SKILL.md 照抄就能刪掉 diff 暫存檔：路徑由 Phase 1 印出，不靠前一次 Bash 的變數（#156）" {
  local create delete path tmp="${BATS_TEST_TMPDIR}/t mp"
  create="$(skill_block 'pai-build-diff" "$MODE"')"; [ -n "$create" ]
  delete="$(skill_block '<Phase 1 印出的路徑>')"; [ -n "$delete" ]
  mkdir "$tmp"; dirty
  export CLAUDE_PLUGIN_ROOT="${BATS_TEST_DIRNAME}/.." TMPDIR="$tmp"
  # Phase 1 的 MODE、ARG 是要填的字面值：照說明填 --diff、ARG 留空。佔位字串還在就是沒填到
  create="${create//<--diff｜--base｜--since｜--commits｜--pr 擇一>/--diff}"
  create="${create//<ref 或 N；--diff 時留空>/}"
  [[ "$create" == *"MODE='--diff'"* && "$create" == *"ARG=''"* ]]
  run bash -c "cd '$REPO' && $create"
  [ "$status" -eq 0 ]
  path="$(sed -n 's/^DIFF_FILE=//p' <<<"$output")"
  [ -f "$path" ]
  # 新的 shell：Phase 1 的變數不在；填上印出的字面值就刪得掉
  run env -u DIFF_FILE bash -c "${delete//<Phase 1 印出的路徑>/$path}"
  echo "$output"
  [ "$status" -eq 0 ]
  [ ! -e "$path" ]
  [ -z "$(ls -A "$tmp")" ]
}

@test "SKILL.md 的刪檔命令：沒填路徑、填到別的檔時不刪，並以非零結束（#156）" {
  local delete other="${BATS_TEST_TMPDIR}/keep.txt"
  delete="$(skill_block '<Phase 1 印出的路徑>')"; [ -n "$delete" ]
  run bash -c "$delete"
  [ "$status" -ne 0 ]
  printf 'x\n' > "$other"
  run bash -c "${delete//<Phase 1 印出的路徑>/$other}"
  [ "$status" -ne 0 ]
  [ -f "$other" ]
}
