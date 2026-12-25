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
  grep -F "gc: run $old finished but was never reported" <<<"$stderr" \
    | grep -qF 'spent wall_clock=9s model=model-x effort=low usage input=11 cached_input=5 output=13 reasoning=7'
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
