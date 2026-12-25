#!/usr/bin/env bats
# codex-call --force-reap 的送訊號順序（#53）：SIGTERM／SIGKILL 只送給「剛剛那一次 ps」列出的 pid。
#
# 修之前，等待迴圈寫 `left = workerPids(forRun: id) ?? left`：ps 失敗一次就沿用最多 2 s 前的清單，
# 然後對它送 SIGKILL——那時 pid 可能已經退出、被別的程序拿去用。
#
# /bin/ps 沒辦法從 bats 弄壞，所以每一則都走 `--_selftest-reap`：同一個 reapWorkers()，ps 的答案照劇本給，
# 不查、不等、也不對任何程序送訊號。真的終止 worker 的路徑在 codex-call-detach.bats（R10-FR1、R11-HOOK）。
#
# 劇本：`;` 分隔、一格是一次 ps 的答案，最後一格重複。`41,42`＝還有這兩個 worker，空＝沒有了，`x`＝ps 失敗。
# 第一格是送任何訊號之前的那一次。輸出每一步一行：`ps …`、`TERM <pid>`、`KILL <pid>`，最後一行是結論。

setup() {
  BIN="${BATS_TEST_DIRNAME}/../bin/codex-call"
  [ "$(uname)" = "Darwin" ] && [ -x /usr/bin/swift ] \
    || skip "needs macOS + Xcode CLT swift (codex-call is a #!/usr/bin/swift script)"
}

reap() { run env HOME="$BATS_TEST_TMPDIR" "$BIN" --_selftest-reap "$1"; echo "$output"; }

# 不變式：每個訊號的前一次 ps 答案必須列出那個 pid
every_signal_was_just_verified() {
  awk '/^ps /{last=" " substr($0, 4) " "; next}
       /^(TERM|KILL) /{if (index(last, " " $2 " ") == 0) {print "sent without a fresh ps answer: " $0; bad = 1}}
       END{exit bad}' <<<"$output"
}

count() { grep -c -- "$1" <<<"$output" || true; }
last_line() { tail -n 1 <<<"$output"; }

@test "#53 worker 在 SIGTERM 之後退出 → 結論 gone，沒有 SIGKILL" {
  reap '41;41;'
  [ "$status" -eq 0 ]
  every_signal_was_just_verified
  [ "$(count '^TERM 41$')" -eq 1 ]
  [ "$(count '^KILL')" -eq 0 ]
  [ "$(last_line)" = "gone" ]
}

@test "#53 worker 不理 SIGTERM → 問過 8 次 ps（2 s）才 SIGKILL，仍在就說 survived" {
  reap '41'
  [ "$status" -eq 0 ]
  every_signal_was_just_verified
  [ "$(sed -n '/^TERM 41$/,/^KILL 41$/p' <<<"$output" | grep -c '^ps 41$')" -eq 8 ]
  [ "$(count '^KILL 41$')" -eq 1 ]
  [[ "$(last_line)" == *"[41] survived SIGKILL"* ]]
}

@test "#53 2 s 到的那一次 ps 失敗 → 不沿用舊清單；下一次 ps 仍列出它才 SIGKILL" {
  reap '41;41;41;41;41;41;41;41;x;41;'
  [ "$status" -eq 0 ]
  every_signal_was_just_verified
  [ "$(count '^ps failed$')" -eq 1 ]
  [ "$(count '^KILL 41$')" -eq 1 ]                        # 瞬時失敗不會讓逃生口失效
  [ "$(last_line)" = "gone" ]
}

@test "#53 等待期間 ps 一直失敗、恢復時 worker 已經不在 → 不送 SIGKILL（pid 可能已經是別人的）" {
  reap '41;x;x;x;x;x;x;x;x;'
  [ "$status" -eq 0 ]
  every_signal_was_just_verified
  [ "$(count '^KILL')" -eq 0 ]
  [ "$(last_line)" = "gone" ]
}

@test "#53 SIGTERM 之後 ps 再也沒有回答 → 有界、不送 SIGKILL、結論是「不知道停了沒有」而不是 gone 或 survived" {
  reap '41;x'
  [ "$status" -eq 0 ]
  every_signal_was_just_verified
  [ "$(count '^KILL')" -eq 0 ]
  [ "$(count '^ps failed$')" -eq 16 ]                     # 2 s 的等待，再加至多 2 s 等 ps 恢復
  [[ "$(last_line)" == *"is not known"* ]]
  [[ "$(last_line)" != *"survived"* ]]
}

@test "#53 SIGKILL 之後 ps 再也沒有回答 → 同樣是不知道，不說 survived（那要有 ps 的答案才能說）" {
  reap '41;41;41;41;41;41;41;41;41;x'
  [ "$status" -eq 0 ]
  every_signal_was_just_verified
  [ "$(count '^KILL 41$')" -eq 1 ]
  [[ "$(last_line)" == *"is not known"* ]]
}

@test "#53 SIGKILL 的對象取自最新的清單：已經退出的 pid 不再收到訊號" {
  reap '41,42;42'
  [ "$status" -eq 0 ]
  every_signal_was_just_verified
  [ "$(count '^TERM')" -eq 2 ]
  [ "$(count '^KILL')" -eq 1 ]
  [ "$(count '^KILL 42$')" -eq 1 ]
}

@test "--_selftest-reap 的劇本寫錯 → exit 1，不當成空清單" {
  reap 'abc'
  [ "$status" -eq 1 ]
  [[ "$output" == *"is not a pid"* ]]
  reap ';41'                                              # 第一格必須有 pid：沒有 worker 就沒有訊號可測
  [ "$status" -eq 1 ]
}
