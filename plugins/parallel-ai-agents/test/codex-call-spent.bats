#!/usr/bin/env bats
# codex-call 對「被放棄的 run」回報已知花費（#52）的 bats 測試：FAILED／TIMEOUT／ABORTED 與 24 h GC 在
# stderr 印一行 `spent wall_clock=… model=… effort=… usage …`，stdout 的 token 不變。
#
# 不打真後端：背景模式用 `--_selftest-sleep`（加 `--_selftest-usage` 時 worker 在 worker.log 留一行固定的
# 用量），串流用 `--_selftest-stream`。每一則都帶 selftest 鉤子（HOME 不隔離憑證，見
# codex-call-json-schema.bats 檔頭）。

bats_require_minimum_version 1.5.0

setup() {
  unset SETUP_DONE BASE                      # #152：外部環境帶進來的同名變數不算數
  BIN="${BATS_TEST_DIRNAME}/../bin/codex-call"
  [ "$(uname)" = "Darwin" ] && [ -x /usr/bin/swift ] \
    || skip "needs macOS + Xcode CLT swift (codex-call is a #!/usr/bin/swift script)"
  T="$BATS_TEST_TMPDIR"
  export HOME_ORIG="$HOME"
  SETUP_DONE=1
  export HOME="$T/home"; mkdir -p "$HOME"
  BASE="$HOME/.cache/codex-call/runs"
}

teardown() {
  # #152：bats 在 setup 裡 skip 之後照樣跑 teardown；那時沒有東西要清
  [ -n "${SETUP_DONE:-}" ] || return 0
  if [ -d "${BASE:-}" ]; then
    for d in "$BASE"/*/; do
      [ -d "$d" ] || continue
      "$BIN" --abort "$(basename "$d")" >/dev/null 2>&1 || true
    done
  fi
  export HOME="$HOME_ORIG"
}

detach() {  # 其餘引數照傳 → 設 id
  run --separate-stderr "$BIN" --detach --model model-x --effort low "$@" "p"
  [ "$status" -eq 0 ]; id="$output"
}

wait_status() {  # $1=run dir → 等 worker 寫出 status 並放掉鎖（最多 20 s）
  for _ in $(seq 1 200); do [ -s "$1/status" ] && { sleep 0.3; return 0; }; sleep 0.1; done
  return 1
}

set_meta() {  # $1=run dir $2=欄位 $3=值（JSON）
  python3 -c 'import json,os,sys
p = sys.argv[1] + "/meta.json"
m = json.load(open(p)); m[sys.argv[2]] = json.loads(sys.argv[3])
with open(p + ".new", "w") as f: json.dump(m, f)
os.replace(p + ".new", p)' "$1" "$2" "$3"
}

finished_after() {  # $1=run dir $2=秒 → status 的 mtime 設成 started_at 之後幾秒
  python3 -c 'import json,os,sys
d = sys.argv[1]; t = json.load(open(d + "/meta.json"))["started_at"] + int(sys.argv[2])
os.utime(d + "/status", (t, t))' "$1" "$2"
}

spent_of() { grep '^\[codex-call\] spent ' <<<"$1" || true; }

@test "spent: a FAILED run reports wall clock, model and effort on stderr; stdout stays one token" {
  detach --_selftest-sleep 0 --_selftest-fail
  wait_status "$BASE/$id"; finished_after "$BASE/$id" 42      # 到 worker 寫 status 為止，不是到 poll 為止
  run --separate-stderr "$BIN" --poll "$id"
  [ "$status" -eq 2 ]; [ "$output" = "FAILED 9 selftest failure" ]
  [ "$(spent_of "$stderr")" = '[codex-call] spent wall_clock=42s model=model-x effort=low usage unknown' ]
  [ "$(tail -n 1 <<<"$stderr")" = "$(spent_of "$stderr")" ]   # 最後一行：worker.log 尾段之後
}

@test "spent: a FAILED run whose reply carried usage reports the tokens" {
  detach --_selftest-sleep 0 --_selftest-usage --_selftest-fail
  wait_status "$BASE/$id"; finished_after "$BASE/$id" 7
  run --separate-stderr "$BIN" --poll "$id"
  [ "$status" -eq 2 ]
  [ "$(spent_of "$stderr")" = '[codex-call] spent wall_clock=7s model=model-x effort=low usage input=11 cached_input=5 output=13 reasoning=7' ]
}

@test "spent: a usage line that only appears in the failure text is not taken for the worker's own" {
  detach --_selftest-sleep 0 --_selftest-fail
  wait_status "$BASE/$id"; finished_after "$BASE/$id" 7
  printf '[codex-call] usage input=1 cached_input=1 output=1 reasoning=1\n' >>"$BASE/$id/worker.log"   # 在 worker finished 之後
  run --separate-stderr "$BIN" --poll "$id"
  [ "$status" -eq 2 ]
  [ "$(spent_of "$stderr")" = '[codex-call] spent wall_clock=7s model=model-x effort=low usage unknown' ]
}

@test "spent: --abort of a live run reports the time until it was stopped" {
  detach --_selftest-sleep 60
  set_meta "$BASE/$id" started_at "$(($(date +%s) - 100))"
  run --separate-stderr "$BIN" --abort "$id"
  [ "$status" -eq 0 ]; [ "$output" = "ABORTED" ]
  [[ "$(spent_of "$stderr")" =~ ^"[codex-call] spent wall_clock="([0-9]+)"s model=model-x effort=low usage unknown"$ ]]
  [ "${BASH_REMATCH[1]}" -ge 100 ]; [ "${BASH_REMATCH[1]}" -lt 160 ]
}

@test "spent: --abort of a finished run gives up its result and reports what it had cost" {
  detach --_selftest-sleep 0 --_selftest-usage
  wait_status "$BASE/$id"; finished_after "$BASE/$id" 5
  run --separate-stderr "$BIN" --abort "$id"
  [ "$status" -eq 0 ]; [ "$output" = "ABORTED" ]
  [ "$(spent_of "$stderr")" = '[codex-call] spent wall_clock=5s model=model-x effort=low usage input=11 cached_input=5 output=13 reasoning=7' ]
}

@test "spent: the poll-side TIMEOUT reports the time until the worker was killed" {
  detach --max-time 1 --_selftest-grace 0 --_selftest-sleep 60
  sleep 3
  run --separate-stderr "$BIN" --poll "$id"
  [ "$status" -eq 3 ]; [ "$output" = "TIMEOUT" ]
  [[ "$(spent_of "$stderr")" =~ ^"[codex-call] spent wall_clock="([0-9]+)"s model=model-x effort=low usage unknown"$ ]]
  [ "${BASH_REMATCH[1]}" -ge 2 ]
}

@test "spent: a run that ended without a status has an unknown wall clock" {
  detach --_selftest-sleep 0
  wait_status "$BASE/$id"; rm "$BASE/$id/status"
  run --separate-stderr "$BIN" --poll "$id"
  [ "$status" -eq 2 ]; [ "$output" = "FAILED status missing" ]
  [ "$(spent_of "$stderr")" = '[codex-call] spent wall_clock=unknown model=model-x effort=low usage unknown' ]
}

@test "spent: --abort of a run whose worker had already died cannot know when it stopped" {
  detach --_selftest-sleep 0
  wait_status "$BASE/$id"; rm "$BASE/$id/status"
  run --separate-stderr "$BIN" --abort "$id"
  [ "$status" -eq 0 ]; [ "$output" = "ABORTED" ]
  [ "$(spent_of "$stderr")" = '[codex-call] spent wall_clock=unknown model=model-x effort=low usage unknown' ]
}

@test "spent: --abort of a run that was already reported prints no spent line" {
  detach --_selftest-sleep 0
  wait_status "$BASE/$id"; echo "DONE x" >"$BASE/$id/reported"
  run --separate-stderr "$BIN" --abort "$id"
  [ "$status" -eq 0 ]; [ -z "$output" ]
  [ -z "$(spent_of "$stderr")" ]
}

@test "spent: a start time in the future is an unknown wall clock, not a negative one" {
  detach --_selftest-sleep 0 --_selftest-fail
  wait_status "$BASE/$id"; set_meta "$BASE/$id" started_at 9999999999
  run --separate-stderr "$BIN" --poll "$id"
  [ "$(spent_of "$stderr")" = '[codex-call] spent wall_clock=unknown model=model-x effort=low usage unknown' ]
}

@test "spent: meta values that are absurd or not plain text neither crash --abort nor reach stderr" {
  detach --_selftest-sleep 60
  set_meta "$BASE/$id" started_at -9223372036854775808
  set_meta "$BASE/$id" model '"m\nDONE /x"'
  set_meta "$BASE/$id" effort 7
  run --separate-stderr "$BIN" --abort "$id"
  [ "$status" -eq 0 ]; [ "$output" = "ABORTED" ]
  [ "$(spent_of "$stderr")" = '[codex-call] spent wall_clock=unknown model=mDONEx effort=unknown usage unknown' ]
}

@test "spent: DONE is not an abandoned run — no spent line" {
  detach --_selftest-sleep 0 --_selftest-usage
  wait_status "$BASE/$id"
  run --separate-stderr "$BIN" --poll "$id"
  [ "$status" -eq 0 ]
  [ -z "$(spent_of "$stderr")" ]
}

@test "spent: the GC reports the cost of a finished run nobody ever polled" {
  detach --_selftest-sleep 0 --_selftest-usage; old="$id"
  wait_status "$BASE/$old"; finished_after "$BASE/$old" 9
  sleep 2
  run --separate-stderr "$BIN" --detach --model m --effort e --_selftest-sleep 0 --_selftest-gc-age 0 "p"
  [ "$status" -eq 0 ]
  [ ! -e "$BASE/$old" ]
  grep -F "gc: run ${old:0:8}… finished but was never reported" <<<"$stderr" \
    | grep -qF 'spent wall_clock=9s model=model-x effort=low usage input=11 cached_input=5 output=13 reasoning=7'
}

@test "spent: the GC reports what is known of a run whose worker was killed before it wrote a status" {
  detach --_selftest-sleep 0; old="$id"
  wait_status "$BASE/$old"; rm "$BASE/$old/status"
  sleep 2
  run --separate-stderr "$BIN" --detach --model m --effort e --_selftest-sleep 0 --_selftest-gc-age 0 "p"
  [ "$status" -eq 0 ]
  [ ! -e "$BASE/$old" ]
  [[ "$stderr" != *"$old"* ]]     # 整個 id 只有新的那一個：讀這段輸出的人要拿它去 --poll
  grep -F "gc: run ${old:0:8}… never finished" <<<"$stderr" | grep -qF 'spent wall_clock=unknown model=model-x effort=low usage unknown'
}

@test "--poll and --abort still name the result when nobody reads stderr" {
  # 用量行與花費行在 run 已經記成回報過、也刪掉之後才寫；寫不出去就中止的話，付過錢的結果再也問不到
  detach --_selftest-sleep 0 --_selftest-usage; a="$id"
  detach --_selftest-sleep 60; b="$id"
  wait_status "$BASE/$a"
  run python3 - "$BIN" "$a" "$b" <<'PY'
import os, subprocess, sys
for op, run in (("--poll", sys.argv[2]), ("--abort", sys.argv[3])):
    r, w = os.pipe(); os.close(r)                    # 寫到 w 會得到 EPIPE／SIGPIPE
    p = subprocess.run([sys.argv[1], op, run], stdout=subprocess.PIPE, stderr=w)
    os.close(w)
    print(p.returncode, p.stdout.decode().strip())
PY
  [ "$status" -eq 0 ]
  [ "$output" = "0 DONE $BASE/$a.out.md
0 ABORTED" ]
}

# run 目錄裡的檔被換成 FIFO：開檔讀取會等一個永遠不來的寫入者（macOS 沒有 `timeout`，用 perl 的 alarm）
within() { local s="$1"; shift; run --separate-stderr perl -e 'alarm shift; exec @ARGV' "$s" "$@"; }

@test "a FIFO as meta.json of a stale run does not hang the GC of a later --detach" {
  detach --_selftest-sleep 0; old="$id"
  wait_status "$BASE/$old"
  rm "$BASE/$old/meta.json"; mkfifo "$BASE/$old/meta.json"; touch -t 202001010000 "$BASE/$old"
  within 30 "$BIN" --detach --model m --effort e --_selftest-sleep 0 "p"
  [ "$status" -eq 0 ]
  [ ! -e "$BASE/$old" ]
  grep -F "gc: run ${old:0:8}… finished but was never reported" <<<"$stderr" | grep -qF 'model=unknown effort=unknown usage unknown'
}

@test "a FIFO as meta.json or status does not hang --poll or --abort" {
  detach --_selftest-sleep 0; a="$id"
  detach --_selftest-sleep 0; b="$id"
  wait_status "$BASE/$a"; wait_status "$BASE/$b"
  rm "$BASE/$a/status"; mkfifo "$BASE/$a/status"
  rm "$BASE/$b/meta.json"; mkfifo "$BASE/$b/meta.json"
  within 30 "$BIN" --poll "$a"
  [ "$status" -eq 2 ]; [ "$output" = "FAILED status missing" ]
  within 30 "$BIN" --abort "$b"
  [ "$status" -eq 0 ]; [ "$output" = "ABORTED" ]
  # meta 讀不到等同損毀：worker 還活著時，--poll 終止它，不是停住也不是一直回 RUNNING；契約 §6 要寫得一樣
  detach --_selftest-sleep 60; a="$id"
  rm "$BASE/$a/meta.json"; mkfifo "$BASE/$a/meta.json"
  within 30 "$BIN" --poll "$a"
  [ "$status" -eq 3 ]; [ "$output" = "TIMEOUT" ]
  local contract="${BATS_TEST_DIRNAME}/../references/codex-call-contract.md"
  grep -qF '`meta.json` 讀不到等同損毀，worker 還活著時下一次 `--poll` 終止它、印 `TIMEOUT`' "$contract"
  grep -qF '`status` 讀不到等同缺失，worker 結束後的 `--poll` 印 `FAILED status missing`' "$contract"
  run grep -cE 'mkfifo <run>/(meta\.json|status)' "$contract"
  [ "$output" = 0 ]
}

@test "--abort of a run whose claim file cannot be trusted does not promise that the GC will remove it" {
  detach --_selftest-sleep 60
  rm "$BASE/$id/claim"; mkdir "$BASE/$id/claim"
  run --separate-stderr "$BIN" --abort "$id"
  [ "$status" -eq 1 ]; [ -z "$output" ]
  [[ "$stderr" == *"the worker was terminated"*"Remove it with \`--force-reap $id\` or by hand"* ]]
  run --separate-stderr "$BIN" --force-reap "$id"
  [ "$status" -eq 0 ]; [ "$output" = "REAPED" ]
}

@test "--help says what --abort exits with once the run is gone, and that --detach waits for the worker" {
  run "$BIN" --help
  [ "$status" -eq 0 ]
  [[ "$output" == *"once the worker is running (about 1 s, 20 s at most)"* ]]
  [[ "$output" == *"exit 1 (unknown run id) once the run is gone"* ]]
  detach --_selftest-sleep 0
  within 30 "$BIN" --poll "$id" --wait 20
  [ "$status" -eq 0 ]
  run --separate-stderr "$BIN" --abort "$id"
  [ "$status" -eq 1 ]; [ -z "$output" ]; [[ "$stderr" == *"unknown run id"* ]]
}

@test "--abort says what the 24 h GC does with a run whose claim file is gone, and with one whose claim cannot be trusted" {
  detach --_selftest-sleep 60
  rm "$BASE/$id/claim"
  run --separate-stderr "$BIN" --abort "$id"
  [ "$status" -eq 1 ]; [ -z "$output" ]
  [[ "$stderr" == *"the 24 h GC also reclaims it"* ]]
  [[ "$stderr" != *"the 24 h GC leaves"* ]]
  detach --_selftest-sleep 60
  rm "$BASE/$id/claim"; mkdir "$BASE/$id/claim"
  run --separate-stderr "$BIN" --abort "$id"
  [ "$status" -eq 1 ]; [ -z "$output" ]
  [[ "$stderr" == *"the 24 h GC leaves a run whose claim file it cannot trust"* ]]
  [[ "$stderr" != *"also reclaims it"* ]]
}

# ── 串流失敗時已知的用量 ───────────────────────────────────────────────────────

sse() { local f="$1" e; shift; : >"$f"; for e in "$@"; do printf 'event: x\ndata: %s\n\n' "$e" >>"$f"; done; }
DELTA='{"type":"response.output_text.delta","delta":"hello"}'
USAGE='"usage":{"input_tokens":10,"input_tokens_details":{"cached_tokens":4},"output_tokens":20,"output_tokens_details":{"reasoning_tokens":8}}'
stream() { "$BIN" --output "$T/out.md" --model m --effort e --_selftest-stream "$@"; }

@test "usage: a stream that times out after its completion event still reports that event's usage" {
  sse "$T/a.sse" "$DELTA" "{\"type\":\"response.completed\",\"response\":{\"status\":\"completed\",$USAGE}}"
  run --separate-stderr stream "$T/a.sse" --_selftest-end timeout -- hi
  [ "$status" -eq 1 ]; [ ! -e "$T/out.md" ]
  [[ "$stderr" == *"[codex-call] usage input=10 cached_input=4 output=20 reasoning=8"*"timed out"* ]]
}

@test "usage: response.failed with usage reports it; without usage nothing is printed, as before" {
  sse "$T/a.sse" "{\"type\":\"response.failed\",\"response\":{\"error\":{\"message\":\"boom\"},$USAGE}}"
  run --separate-stderr stream "$T/a.sse" -- hi
  [ "$status" -eq 1 ]
  [[ "$stderr" == *"usage input=10 cached_input=4 output=20 reasoning=8"*"boom"* ]]
  sse "$T/b.sse" '{"type":"response.failed","response":{"error":{"message":"boom"},"usage":null}}'
  run --separate-stderr stream "$T/b.sse" -- hi
  [ "$status" -eq 1 ]
  [[ "$stderr" == *"boom"* ]]; [[ "$stderr" != *"usage"* ]]
}

@test "usage: a later error event without usage does not lose the usage that had arrived" {
  sse "$T/a.sse" "$DELTA" "{\"type\":\"response.completed\",\"response\":{\"status\":\"completed\",$USAGE}}"
  sse "$T/late.sse" '{"type":"error","message":"late"}'; cat "$T/late.sse" >>"$T/a.sse"
  local cut; cut=$(($(wc -c <"$T/a.sse") - $(wc -c <"$T/late.sse")))
  run --separate-stderr stream "$T/a.sse" --_selftest-cuts "$cut" -- hi       # 同一段裡的多個終端事件誰勝出另見 #100
  [[ "$stderr" == *"usage input=10 cached_input=4 output=20 reasoning=8"* ]]
}

@test "usage: a reply that is refused below still reports what it cost, before the error" {
  sse "$T/empty.sse" "{\"type\":\"response.completed\",\"response\":{\"status\":\"completed\",$USAGE}}"
  run --separate-stderr stream "$T/empty.sse" -- hi
  [ "$status" -eq 1 ]
  [[ "$stderr" == "[codex-call] usage input=10 cached_input=4 output=20 reasoning=8"$'\n'"error: "* ]]
}

@test "usage: a count that cannot be a token count makes the line unknown" {
  local bad
  for bad in -1 -0.5 1000000000000 1e30 18446744073709551621; do
    sse "$T/a.sse" "$DELTA" "{\"type\":\"response.completed\",\"response\":{\"status\":\"completed\",\"usage\":{\"input_tokens\":$bad,\"output_tokens\":2}}}"
    run --separate-stderr stream "$T/a.sse" -- hi
    [ "$status" -eq 0 ]
    grep -qxF '[codex-call] usage unknown' <<<"$stderr"
  done
}
