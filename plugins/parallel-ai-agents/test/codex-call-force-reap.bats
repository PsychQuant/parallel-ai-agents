#!/usr/bin/env bats
# codex-call --force-reap 的送訊號順序（#53）：SIGTERM／SIGKILL 只送給「剛剛那一次 ps」列出的 pid。
#
# 修之前，等待迴圈寫 `left = workerPids(forRun: id) ?? left`：ps 失敗一次就沿用最多 2 s 前的清單，
# 然後對它送 SIGKILL——那時 pid 可能已經退出、被別的程序拿去用。
#
# /bin/ps 沒辦法從 bats 弄壞，所以送訊號的每一則都走 `--_selftest-reap`：同一個 reapWorkers()，ps 的答案照劇本給，
# 不查、不等、也不對任何程序送訊號。真的終止 worker 的路徑在 codex-call-detach.bats（R10-FR1、R11-HOOK）。
#
# 劇本：`;` 分隔、一格是一次 ps 的答案，最後一格重複。`41,42`＝還有這兩個 worker，空＝沒有了，`x`＝ps 失敗。
# 第一格是送任何訊號之前的那一次。輸出每一步一行：`ps …`、`wait`（正式路徑在這裡等 250 ms，鉤子不等）、
# `TERM <pid>`、`KILL <pid>`，最後一行是結論。

setup() {
  CONTRACT="${BATS_TEST_DIRNAME}/../references/codex-call-contract.md"
  CODE="${BATS_TEST_DIRNAME}/../bin/codex-call"
  BIN="$CODE"
  [ "$(uname)" = "Darwin" ] && [ -x /usr/bin/swift ] \
    || skip "needs macOS + Xcode CLT swift (codex-call is a #!/usr/bin/swift script)"
}

reap() { run env HOME="$BATS_TEST_TMPDIR" "$BIN" --_selftest-reap "$1"; echo "$output"; }

# 不變式：每個訊號的前一次 ps 答案必須列出那個 pid，而且那次 ps 之後沒有再等待過
every_signal_was_just_verified() {
  awk '/^ps /{last=" " substr($0, 4) " "; next}
       /^wait$/{last=" "; next}
       /^(TERM|KILL) /{if (index(last, " " $2 " ") == 0) {print "sent without a fresh ps answer: " $0; bad = 1}}
       END{exit bad}' <<<"$output"
}

count() { grep -c -- "$1" <<<"$output" || true; }
count_until_kill() { sed '/^KILL/,$d' <<<"$output" | grep -c -- "$1" || true; }
last_line() { tail -n 1 <<<"$output"; }

@test "#53 worker 在 SIGTERM 之後退出 → 結論 gone，沒有 SIGKILL" {
  reap '41;41;'
  [ "$status" -eq 0 ]
  every_signal_was_just_verified
  [ "$(count '^TERM 41$')" -eq 1 ]
  [ "$(count '^KILL')" -eq 0 ]
  [ "$(count '^wait$')" -eq 2 ]                           # 一退出就結束，不等滿 2 s
  [ "$(last_line)" = "gone" ]
  # 鉤子換掉了等待本身，所以每一輪真的等 250 ms 只能從原始碼看
  [ "$(grep -c 'wait: { usleep(250_000) }' "$CODE")" -eq 1 ]
}

@test "#53 worker 不理 SIGTERM → 等 8 輪、問過 8 次 ps（2 s）才 SIGKILL；再等 8 輪仍在就說 survived" {
  reap '41'
  [ "$status" -eq 0 ]
  every_signal_was_just_verified
  [ "$(count_until_kill '^wait$')" -eq 8 ]                # worker 收尾的 2 s：少了它，SIGTERM 之後立刻 SIGKILL
  [ "$(count_until_kill '^ps 41$')" -eq 9 ]               # 送訊號之前一次，加上這 8 輪
  [ "$(count '^KILL 41$')" -eq 1 ]
  [ "$(count '^wait$')" -eq 16 ]                          # SIGKILL 之後同樣等過 8 輪，才說得出 survived
  [ "$(count '^ps 41$')" -eq 17 ]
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
  [ "$(count '^wait$')" -eq 16 ]
  [[ "$(last_line)" == *"is not known"* ]]
  [[ "$(last_line)" != *"survived"* ]]
}

@test "#53 SIGKILL 之後 ps 再也沒有回答 → 同樣是不知道，不說 survived（那要有 ps 的答案才能說）" {
  reap '41;41;41;41;41;41;41;41;41;x'
  [ "$status" -eq 0 ]
  every_signal_was_just_verified
  [ "$(count '^KILL 41$')" -eq 1 ]
  [ "$(count '^ps failed$')" -eq 16 ]                     # 和 SIGTERM 之後同一個上限
  [ "$(count '^wait$')" -eq 24 ]                          # SIGKILL 之前 8，之後 16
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

@test "#53 正式路徑接上的是 ps 自己的答案、真的等待，結論不好就 exit 2 並保留 run" {
  # /bin/ps 換不掉，上面各案走的是劇本；這一案只看 doForceReap 怎麼接，舊的缺陷就是在這裡補了一個 `?? 舊清單`
  local body; body="$(awk '/^func doForceReap\(/,/^}/' "$BIN")"
  [ "$(grep -c 'workerPids(forRun: id)' <<<"$body")" -eq 2 ]
  [[ "$body" == *"guard let found = workerPids(forRun: id) else { die("* ]]
  [[ "$body" == *"reapWorkers(found, ps: { workerPids(forRun: id) },"* ]]
  [[ "$body" == *"wait: { usleep(250_000) })"* ]]
  [[ "$(tr -s '[:space:]' ' ' <<<"$body")" == *'if let why = reapProblem(left) { log('*'print("FAILED worker did not terminate"); exit(2) }'* ]]
}

@test "--_selftest-reap 的劇本寫錯 → exit 1，不當成空清單" {
  reap 'abc'
  [ "$status" -eq 1 ]
  [[ "$output" == *"is not a pid"* ]]
  reap ';41'                                              # 第一格必須有 pid：沒有 worker 就沒有訊號可測
  [ "$status" -eq 1 ]
  reap '41;;abc'                                          # 走不到的格子也檢查：打錯的尾段不能當成有效的劇本
  [ "$status" -eq 1 ]
  [[ "$output" == *"'abc' is not a pid"* ]]
}

# 契約 §9 說明「怎麼會走到這個 token」的那一條，要提到每一個會印它的命令；#53 讓 --force-reap 多了一條路而 §9 沒跟上
@test "#53 契約 §9 的 FAILED worker did not terminate 提到每一個會印它的命令" {
  row=$(grep -F -- '- **`FAILED worker did not terminate` 之後 run 保留' "$CONTRACT")
  [ "$(grep -c . <<<"$row")" -eq 1 ]
  [ "$(grep -c 'print("FAILED worker did not terminate")' "$CODE")" -eq 3 ]   # doPoll、doAbort、doForceReap
  for cmd in --poll --abort --force-reap; do
    [[ "$row" == *"\`$cmd\`"* ]] || { echo "§9 沒有提到 $cmd"; false; }
  done
}
