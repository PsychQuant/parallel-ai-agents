#!/usr/bin/env bats
# codex-call 回報「這次回應實際用哪個 service tier 服務」（#111）的 bats 測試。
#
# 不打真後端：回覆端用 `--_selftest-stream` 重播假的 SSE 事件檔；背景模式用 `--_selftest-sleep`，
# 加上 `--_selftest-usage` 時 worker 的回覆視為帶有固定用量與 `service_tier=priority`（契約 §7）。
# 每一則都帶 selftest 鉤子（HOME 不隔離憑證，見 codex-call-json-schema.bats 檔頭）。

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

stream() { "$BIN" --output "$T/out.md" --model m --effort e --_selftest-stream "$@"; }

# 用法：sse <out> <事件 JSON>...
sse() {
  local f="$1" e; shift
  : >"$f"
  for e in "$@"; do printf 'event: x\ndata: %s\n\n' "$e" >>"$f"; done
}

DELTA='{"type":"response.output_text.delta","delta":"hello"}'
completed() { printf '{"type":"response.completed","response":{"status":"completed"%s}}' "${1:+,\"service_tier\":$1}"; }

tier_lines() { grep -c 'service_tier' <<<"$1" || true; }

meta_field() {  # $1=run dir $2=欄位 → 值的 JSON；沒有該欄位時印 (absent)
  python3 -c 'import json,sys
m = json.load(open(sys.argv[1] + "/meta.json"))
print(json.dumps(m[sys.argv[2]]) if sys.argv[2] in m else "(absent)")' "$1" "$2"
}

wait_status() {  # $1=run dir → 等 worker 寫出 status（最多 20 s）
  for _ in $(seq 1 200); do [ -s "$1/status" ] && return 0; sleep 0.1; done
  return 1
}

poll_done() {  # $1=id → 設 POLL_ERR；stdout 必須恰好是一行 DONE
  local out rc
  for _ in $(seq 1 80); do
    if out=$("$BIN" --poll "$1" 2>"$T/poll.err"); then rc=0; else rc=$?; fi
    [ "$out" = "RUNNING" ] || break
    sleep 0.25
  done
  POLL_ERR=$(cat "$T/poll.err")
  [ "$rc" -eq 0 ] && [ "$out" = "DONE $BASE/$1.out.md" ]
}

# ── 同步 ───────────────────────────────────────────────────────────────────────

@test "tier: the completion event's service_tier is reported as served" {
  sse "$T/a.sse" "$DELTA" "$(completed '"ultrafast"')"
  run --separate-stderr stream "$T/a.sse" --service-tier ultrafast -- hi
  [ "$status" -eq 0 ]; [ -z "$output" ]
  grep -qxF '[codex-call] service_tier requested=ultrafast served=ultrafast' <<<"$stderr"
  [[ "$stderr" != *"warning:"* ]]
}

@test "tier: a completion event without the field is served=unknown, and that is not a warning" {
  sse "$T/a.sse" "$DELTA" "$(completed)"
  run --separate-stderr stream "$T/a.sse" --service-tier ultrafast -- hi
  [ "$status" -eq 0 ]
  grep -qxF '[codex-call] service_tier requested=ultrafast served=unknown' <<<"$stderr"
  [[ "$stderr" != *"warning:"* ]]
}

@test "tier: served differently from requested → the line starts with warning:, exit code and output unchanged" {
  sse "$T/a.sse" "$DELTA" "$(completed '"priority"')"
  run --separate-stderr stream "$T/a.sse" --service-tier ultrafast -- hi
  [ "$status" -eq 0 ]
  grep -qxF '[codex-call] warning: service_tier requested=ultrafast served=priority' <<<"$stderr"
  [ "$(tier_lines "$stderr")" -eq 1 ]
  [ "$(cat "$T/out.md")" = "hello" ]
}

@test "tier: fast is priority on the wire, so fast served as priority is not a difference" {
  sse "$T/a.sse" "$DELTA" "$(completed '"priority"')"
  run --separate-stderr stream "$T/a.sse" --service-tier fast -- hi
  [ "$status" -eq 0 ]
  grep -qxF '[codex-call] service_tier requested=fast served=priority' <<<"$stderr"
  [[ "$stderr" != *"warning:"* ]]
}

@test "tier: fast served as default is a difference" {
  sse "$T/a.sse" "$DELTA" "$(completed '"default"')"
  run --separate-stderr stream "$T/a.sse" --service-tier fast -- hi
  [ "$status" -eq 0 ]
  grep -qxF '[codex-call] warning: service_tier requested=fast served=default' <<<"$stderr"
}

@test "tier: without --service-tier (or with an empty one) nothing is printed, even when the event names a tier" {
  sse "$T/a.sse" "$DELTA" "$(completed '"default"')"
  run --separate-stderr stream "$T/a.sse" -- hi
  [ "$status" -eq 0 ]; [ "$(tier_lines "$stderr")" -eq 0 ]
  run --separate-stderr stream "$T/a.sse" --service-tier "" -- hi
  [ "$status" -eq 0 ]; [ "$(tier_lines "$stderr")" -eq 0 ]
}

@test "tier: only the terminal event counts — response.created echoes the request" {
  sse "$T/a.sse" '{"type":"response.created","response":{"service_tier":"ultrafast"}}' "$DELTA" "$(completed)"
  run --separate-stderr stream "$T/a.sse" --service-tier ultrafast -- hi
  [ "$status" -eq 0 ]
  [[ "$stderr" == *"requested=ultrafast served=unknown"* ]]
}

@test "tier: a value that is not one short plain token is unknown, and none of it is printed" {
  local bad
  for bad in 7 null '""' '"a b"' '"x\nwarning: forged"' "\"$(printf 'z%.0s' $(seq 1 65))\""; do
    sse "$T/a.sse" "$DELTA" "$(completed "$bad")"
    run --separate-stderr stream "$T/a.sse" --service-tier ultrafast -- hi
    [ "$status" -eq 0 ]
    grep -qxF '[codex-call] service_tier requested=ultrafast served=unknown' <<<"$stderr"
    [[ "$stderr" != *"warning:"* ]]
  done
}

@test "tier: response.incomplete and response.failed name their tier too" {
  sse "$T/i.sse" "$DELTA" '{"type":"response.incomplete","response":{"status":"incomplete","service_tier":"default"}}'
  run --separate-stderr stream "$T/i.sse" --service-tier ultrafast -- hi
  [ "$status" -eq 1 ]
  grep -qxF '[codex-call] warning: service_tier requested=ultrafast served=default' <<<"$stderr"
  sse "$T/f.sse" '{"type":"response.failed","response":{"service_tier":"default","error":{"message":"boom"},"usage":{"input_tokens":1,"output_tokens":2}}}'
  run --separate-stderr stream "$T/f.sse" --service-tier ultrafast -- hi
  [ "$status" -eq 1 ]
  grep -qxF '[codex-call] warning: service_tier requested=ultrafast served=default' <<<"$stderr"
}

@test "tier: names compare without regard to case; flex is flex; auto accepts any answer; a literal unknown is no answer" {
  local want served prefix
  while read -r want served prefix; do
    sse "$T/a.sse" "$DELTA" "$(completed "\"$served\"")"
    run --separate-stderr stream "$T/a.sse" --service-tier "$want" -- hi
    [ "$status" -eq 0 ]
    grep -qxF "[codex-call] ${prefix:+$prefix }service_tier requested=$want served=$served" <<<"$stderr" || { echo "$stderr"; return 1; }
  done <<'CASES'
Fast priority
flex flex
flex priority warning:
Default default
auto default
auto priority
ultrafast unknown
CASES
}

@test "tier: the requested value is printed as one plain token, whatever the caller passed" {
  sse "$T/a.sse" "$DELTA" "$(completed '"default"')"
  run --separate-stderr stream "$T/a.sse" --service-tier $'x\n[codex-call] usage input=1' -- hi
  [ "$(grep -c '^\[codex-call\] usage' <<<"$stderr")" -eq 1 ]
  [ "$(tier_lines "$stderr")" -eq 1 ]
}

# ── 背景模式 ───────────────────────────────────────────────────────────────────

@test "tier: --detach records the served tier in meta.json beside the requested one, and --poll repeats the line" {
  run --separate-stderr "$BIN" --detach --model m --effort e --service-tier fast --_selftest-sleep 0 --_selftest-usage "hi"
  [ "$status" -eq 0 ]; id="$output"
  wait_status "$BASE/$id"
  [ "$(meta_field "$BASE/$id" service_tier)" = '"fast"' ]
  [ "$(meta_field "$BASE/$id" service_tier_served)" = '"priority"' ]
  [ "$(meta_field "$BASE/$id" default_output)" = 'true' ]      # 其餘欄位原樣寫回
  poll_done "$id"
  grep -qxF '[codex-call] service_tier requested=fast served=priority' <<<"$POLL_ERR"
  grep -qF '[codex-call] usage input=11 ' <<<"$POLL_ERR"
}

@test "tier: --poll repeats the warning when the served tier differs; still DONE, exit 0" {
  run --separate-stderr "$BIN" --detach --model m --effort e --service-tier ultrafast --_selftest-sleep 6 --_selftest-usage "hi"
  [ "$status" -eq 0 ]; id="$output"
  [ "$(meta_field "$BASE/$id" service_tier_served)" = '(absent)' ]
  # --wait：poll 開始時 worker 還沒記下實際的 tier，回報時要讀到新的 meta.json
  run --separate-stderr "$BIN" --poll "$id" --wait 20
  [ "$status" -eq 0 ]; [ "$output" = "DONE $BASE/$id.out.md" ]
  grep -qxF '[codex-call] warning: service_tier requested=ultrafast served=priority' <<<"$stderr"
}

@test "tier: a finished run whose worker recorded no served tier is served=unknown" {
  run --separate-stderr "$BIN" --detach --model m --effort e --service-tier ultrafast --_selftest-sleep 0 "hi"
  [ "$status" -eq 0 ]; id="$output"
  poll_done "$id"
  grep -qxF '[codex-call] service_tier requested=ultrafast served=unknown' <<<"$POLL_ERR"
}

@test "tier: --detach without --service-tier records nothing and --poll prints no tier line" {
  run --separate-stderr "$BIN" --detach --model m --effort e --_selftest-sleep 0 --_selftest-usage "hi"
  [ "$status" -eq 0 ]; id="$output"
  wait_status "$BASE/$id"
  [ "$(meta_field "$BASE/$id" service_tier_served)" = '(absent)' ]
  poll_done "$id"
  [ "$(tier_lines "$POLL_ERR")" -eq 0 ]
}
