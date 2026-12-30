#!/usr/bin/env bats
# pai-iter-commit（academic --auto-iterate 的 per-round checkpoint commit）的 bats 測試。
# 對抗案例：標準訊息、空 commit 防護、round 驗證、非 repo。

setup() {
  # 先拿掉呼叫者環境裡 git 的 repo-local 變數（GIT_DIR、GIT_WORK_TREE、GIT_INDEX_FILE 等，清單由
  # git rev-parse --local-env-vars 給）。linked worktree 的 hook 與 rebase --exec 會匯出這些變數；
  # 不拿掉，下面的 git 與被測的 bin 會寫進呼叫者的 repo，而不是 BATS_TEST_TMPDIR 底下的暫存 repo（#121）。
  local v
  for v in $(git rev-parse --local-env-vars); do unset "$v"; done
  BIN="${BATS_TEST_DIRNAME}/../bin/pai-iter-commit"
  REPO="${BATS_TEST_TMPDIR}/repo"
  git init -q "$REPO"
  git -C "$REPO" config user.email t@example.com
  git -C "$REPO" config user.name tester
  git -C "$REPO" config commit.gpgsign false
  printf 'base\n' > "$REPO/f.txt"; git -C "$REPO" add f.txt; git -C "$REPO" commit -qm base
}

commits() { git -C "$REPO" rev-list --count HEAD; }

@test "有變更 → commit，訊息為 iter-N: ..." {
  printf 'fix\n' >> "$REPO/f.txt"
  run "$BIN" -C "$REPO" 1
  [ "$status" -eq 0 ]
  [ "$(commits)" -eq 2 ]
  [ "$(git -C "$REPO" log -1 --pretty=%s)" = "iter-1: apply HIGH fixes from ensemble round 1" ]
}

@test "untracked 新檔 → 被 add -A 納入 commit" {
  printf 'new\n' > "$REPO/g.txt"
  run "$BIN" -C "$REPO" 2
  [ "$status" -eq 0 ]
  [ "$(commits)" -eq 2 ]
  git -C "$REPO" ls-files --error-unmatch g.txt
}

@test "空輪（無變更）→ 跳過、不留空 commit、exit 0" {
  run "$BIN" -C "$REPO" 3
  [ "$status" -eq 0 ]
  [[ "$output" == *"無變更，跳過"* ]]
  [ "$(commits)" -eq 1 ]
}

@test "round 0 → exit 2" {
  printf 'x\n' >> "$REPO/f.txt"
  run "$BIN" -C "$REPO" 0
  [ "$status" -eq 2 ]
  [[ "$output" == *"需正整數"* ]]
}

@test "round 非數字 → exit 2" {
  run "$BIN" -C "$REPO" abc
  [ "$status" -eq 2 ]
}

@test "round 11 位數 → exit 2（位數上限）" {
  run "$BIN" -C "$REPO" 12345678901
  [ "$status" -eq 2 ]
}

@test "缺 round → exit 2" {
  run "$BIN" -C "$REPO"
  [ "$status" -eq 2 ]
}

@test "非 git repo → exit 1" {
  mkdir "$BATS_TEST_TMPDIR/plain"
  run "$BIN" -C "$BATS_TEST_TMPDIR/plain" 1
  [ "$status" -eq 1 ]
  [[ "$output" == *"不在 git repo"* ]]
}

@test "-C 缺目錄參數 → exit 2" {
  run "$BIN" -C
  [ "$status" -eq 2 ]
}

# ── 呼叫者的 git 環境不外洩（#121）────────────────────────────
# linked worktree 的 hook 與 rebase --exec 會匯出 GIT_DIR 等變數。在那種環境裡重跑 setup 與被測命令，
# 斷言環境指到的那個 repo 一個位元組都沒變（setup 沒拿掉這些變數時，base commit、iter commit 與
# user.* 設定都會寫進那個 repo）。

make_caller_repo() {
  CALLER="${BATS_TEST_TMPDIR}/caller"
  git init -q "$CALLER"
  printf 'caller\n' > "$CALLER/c.txt"
  git -C "$CALLER" add c.txt
  git -C "$CALLER" -c user.name=c -c user.email=c@example.com -c commit.gpgsign=false commit -qm caller
  cp -R "$CALLER" "${BATS_TEST_TMPDIR}/caller.before"
  rm -rf "$REPO"
}

@test "呼叫者環境只有 GIT_DIR 指向另一個 repo → 那個 repo 不變，commit 落在暫存 repo（#121）" {
  make_caller_repo
  export GIT_DIR="$CALLER/.git"
  setup
  printf 'fix\n' >> "$REPO/f.txt"
  run "$BIN" -C "$REPO" 1
  [ "$status" -eq 0 ]
  [ "$(commits)" -eq 2 ]
  diff -r "${BATS_TEST_TMPDIR}/caller.before" "$CALLER"
}

@test "呼叫者環境的 GIT_DIR、GIT_WORK_TREE、GIT_INDEX_FILE 指向另一個 repo → 那個 repo 不變（#121）" {
  make_caller_repo
  export GIT_DIR="$CALLER/.git" GIT_WORK_TREE="$CALLER" GIT_INDEX_FILE="$CALLER/.git/index"
  setup
  printf 'fix\n' >> "$REPO/f.txt"
  run "$BIN" -C "$REPO" 1
  [ "$status" -eq 0 ]
  [ "$(commits)" -eq 2 ]
  run "$BIN" -C "$REPO" 2
  [ "$status" -eq 0 ]
  [[ "$output" == *"無變更，跳過"* ]]
  diff -r "${BATS_TEST_TMPDIR}/caller.before" "$CALLER"
}

@test "每一支會跑 git 的 bats 檔，setup() 都先拿掉 GIT_*（#121）" {
  local f bad="" n=0
  for f in "${BATS_TEST_DIRNAME}"/*.bats; do
    # 只看 `git init` 不夠：`git -C <目錄> init`、`git -C <目錄> rev-parse` 一樣會照 GIT_DIR 去看別的 repo
    grep -vE '^[[:space:]]*#' "$f" | grep -qE '(^|[^[:alnum:]_./-])git +(-[Cc] +("[^"]*"|[^ ]+) +)*[a-z]' || continue
    n=$((n + 1))
    # setup() 裡、第一個 git 命令之前；註解裡提到它不算
    awk '/^[[:space:]]*#/ {next} /^setup\(\) *\{/ {s=1} s && /for v in \$\(git rev-parse --local-env-vars\)/ {ok=1; exit}
         s && /(^|[^[:alnum:]_-])git / {exit} s && /^\}/ {exit} END {exit !ok}' "$f" || bad="$bad ${f##*/}"
  done
  for f in "${BATS_TEST_DIRNAME}"/*.test.mjs; do
    grep -q "'init'" "$f" || continue
    # 在第一次呼叫 git init 之前
    awk '/^[[:space:]]*\/\// {next} /--local-env-vars/ && /delete process\.env/ {ok=1; exit} /\047init\047/ {exit} END {exit !ok}' "$f" || bad="$bad ${f##*/}"
  done
  # run.sh 是整套測試的入口，同一個理由要在 cd 之後、跑任何檢查之前拿掉
  awk '/^[[:space:]]*#/ {next} /for v in \$\(git rev-parse --local-env-vars\)/ {ok=1; exit} /^(bash|bats|shellcheck|node|python3) / {exit} END {exit !ok}' \
    "${BATS_TEST_DIRNAME}/run.sh" || bad="$bad run.sh"
  [ -z "$bad" ] || { echo "缺少 git rev-parse --local-env-vars 的 unset：$bad"; false; }
  [ "$n" -ge 4 ] || { echo "只找到 $n 支會跑 git 的 bats 檔，條件寫壞了"; false; }
}
