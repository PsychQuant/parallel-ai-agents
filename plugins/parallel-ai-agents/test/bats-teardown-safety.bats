#!/usr/bin/env bats
# macOS-only 的 codex-call-*.bats 在 setup() 自我 skip 時，teardown() 不能動到外部環境（#152）。
#
# bats 在 setup() 裡 skip 之後照樣跑 teardown()。codex-call-detach.bats 的 teardown 原本無條件
# `rm -rf "$TMP"`，而 skip 發生在 `TMP="$(mktemp -d)"` 之前，於是刪掉的是外部環境繼承來的 $TMP
# （很多容器 export TMP=/tmp）。這裡在那幾支會 skip 的地方，以 TMP 指向 canary 目錄跑它們，
# 斷言 canary 還在，而且 detach 的 teardown 根本沒有往下做（它會呼叫的 chflags 換成留下標記的 stub）。
#
# canary 放在本測試的 $BATS_TEST_TMPDIR 底下，修正前跑這份檔也只會刪到自己的暫存目錄。

bats_require_minimum_version 1.5.0

setup() {
  # macOS + swift 上那幾支的 setup 不會 skip，這裡要測的路徑走不到；它們本身由 macos-swift-bats job 跑。
  if [ "$(uname)" = "Darwin" ] && [ -x /usr/bin/swift ]; then
    skip "codex-call-*.bats do not skip in setup on macOS + swift; nothing to check here"
  fi
  BATS_BIN="${BATS_ROOT:+$BATS_ROOT/bin/bats}"
  [ -x "$BATS_BIN" ] || BATS_BIN="$(command -v bats)"
  CANARY="$BATS_TEST_TMPDIR/canary"
}

make_canary() {
  rm -rf "$CANARY"
  mkdir -p "$CANARY/sub"
  printf 'keep\n' >"$CANARY/sub/keep.txt"
}

# 跑一支 bats 檔，斷言每一則都 skip、canary 還在。
# 外部環境除了 TMP=$CANARY，也帶進 teardown 會看的同名變數（SETUP_DONE、BASE、HOME_ORIG），
# 所以 setup 開頭的 unset 拿掉了也會被抓到。BASE 也指 canary：最壞情況只動到本測試自己的暫存目錄。
run_skipping_file() {  # $1 = test/ 底下的檔案路徑；其餘參數照傳給 env
  local f="$1"; shift
  make_canary
  run env TMP="$CANARY" SETUP_DONE=1 BASE="$CANARY" HOME_ORIG=/nonexistent "$@" "$BATS_BIN" "$f"
  echo "$f: status=$status" >&2
  [ "$status" -eq 0 ]
  # 每一則都真的走了 setup 裡的 skip，否則這個測試什麼都沒驗到
  [ "$(grep -c '^@test' "$f")" -eq "$(grep -c '^ok .* # skip' <<<"$output")" ]
  [ -f "$CANARY/sub/keep.txt" ]
}

@test "codex-call-*.bats 在 setup 自我 skip 時，teardown 不刪外部 \$TMP 指到的目錄（#152）" {
  local n=0 f
  for f in "$BATS_TEST_DIRNAME"/codex-call-*.bats; do
    run_skipping_file "$f"
    n=$((n + 1))
  done
  [ "$n" -ge 6 ]
}

@test "codex-call-detach.bats 在 setup 自我 skip 時，teardown 不往下做（不 --abort、不 chflags、不 rm）（#152）" {
  local probe="$BATS_TEST_TMPDIR/probe-bin"
  mkdir -p "$probe"
  printf '#!/bin/sh\necho "$*" >>"%s"\n' "$BATS_TEST_TMPDIR/chflags-called" >"$probe/chflags"
  chmod +x "$probe/chflags"
  run_skipping_file "$BATS_TEST_DIRNAME/codex-call-detach.bats" PATH="$probe:$PATH"
  [ ! -e "$BATS_TEST_TMPDIR/chflags-called" ]
}
