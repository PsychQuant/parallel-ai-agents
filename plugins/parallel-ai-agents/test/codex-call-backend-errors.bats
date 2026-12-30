#!/usr/bin/env bats
# 後端以錯誤、拒答、未完成的回覆，或根本沒有回應時，codex-call 印出什麼、以什麼狀態結束。
#
# 不打真後端、不讀 auth：每一則都帶 `--_selftest-*` 鉤子（契約 §7），或在送出前就被拒絕
# （HOME 不隔離憑證，見 codex-call-json-schema.bats 檔頭）。非 200 的回應用
# `--_selftest-stream FILE --_selftest-status N`：檔案的位元組當成該狀態的回應本體，走與真實串流相同的
# `ingest()` 與 `complete(transportError:)`。

bats_require_minimum_version 1.5.0

setup() {
  BIN="${BATS_TEST_DIRNAME}/../bin/codex-call"
  [ "$(uname)" = "Darwin" ] && [ -x /usr/bin/swift ] \
    || skip "needs macOS + Xcode CLT swift (codex-call is a #!/usr/bin/swift script)"
  T="$BATS_TEST_TMPDIR"
  FAKE_KEY="fake-key-for-tests-0123456789abcdef"
}

# 把 python 字串運算式的值以 UTF-8 寫進檔案（surrogateescape：'\udcff' 寫成單一位元組 0xFF）
put() { python3 -c 'import sys; open(sys.argv[1],"wb").write(eval(sys.argv[2]).encode("utf-8","surrogateescape"))' "$1" "$2"; }
stream() { "$BIN" --output "$T/out.md" --model m --effort e --_selftest-stream "$@"; }
# 某個 status 的回應本體
httpbody() { local st="$1" f="$2"; shift 2; stream "$f" --_selftest-status "$st" "$@" -- hi; }
nbytes() { printf '%s' "$1" | wc -c | tr -d ' '; }

# ── HTTP 錯誤的回應本體（#98）─────────────────────────────────────────────────

@test "http error body: a clean body is printed as it is, and nothing is written" {
  put "$T/b" "'{\"error\":{\"message\":\"Invalid schema for response_format\",\"code\":\"invalid_json_schema\"}}'"
  run --separate-stderr httpbody 400 "$T/b"
  [ "$status" -eq 1 ]
  [ "$stderr" = 'error: HTTP 400: {"error":{"message":"Invalid schema for response_format","code":"invalid_json_schema"}}' ]
  [ ! -e "$T/out.md" ]
}

@test "http error body: control and invisible characters never reach stderr; the visible text stays" {
  put "$T/b" "'bad\x1b[2J sch\u202eema\ufeff \x07\u200bfield\x9b1m'"
  run --separate-stderr httpbody 400 "$T/b"
  [ "$status" -eq 1 ]
  [ "$stderr" = 'error: HTTP 400: bad[2J schema field1m' ]
}

@test "http error body: capped by bytes, not by grapheme clusters" {
  # 500 個 cluster、各帶 20 個組合記號：Character 計數的上限擋不住（#25 R6 對 SSE 那條路量到的同一件事）
  put "$T/b" "('A' + '\u0301' * 20) * 500"
  run --separate-stderr httpbody 500 "$T/b"
  [ "$status" -eq 1 ]
  [ "$(nbytes "$stderr")" -le 2100 ]
  [[ "$stderr" == *"(truncated)"* ]]
}

@test "http error body: capped by lines" {
  put "$T/b" "'REAL FAILURE' + '\n' * 400 + 'end'"
  run --separate-stderr httpbody 500 "$T/b"
  [ "$status" -eq 1 ]
  [[ "$stderr" == "error: HTTP 500: REAL FAILURE"* ]]
  [ "$(printf '%s\n' "$stderr" | wc -l)" -le 21 ]
}

@test "http error body, api-key: the body goes through the same treatment" {
  put "$T/b" "'{\"error\":{\"code\":\"c\",\"type\":\"t\",\"message\":\"no\x1b[2J\u202e way\"}}'"
  run --separate-stderr env CODEX_API_KEY="$FAKE_KEY" "$BIN" --output "$T/out.md" --model m --effort e --_selftest-stream "$T/b" --_selftest-status 429 --auth api-key -- hi
  [ "$status" -eq 1 ]
  [[ "$stderr" == "error: HTTP 429 (error.code="*"): "*"no[2J way"* ]]
  [[ "$stderr" != *$'\e'* ]]
}

@test "http error body, api-key: a key split by an invisible character is still removed" {
  # 不可見字元先剝掉、再比對 key；反過來做會把接回來的 key 印出去
  put "$T/b" "'Incorrect API key provided: ${FAKE_KEY:0:10}\u200b${FAKE_KEY:10}'"
  run --separate-stderr env CODEX_API_KEY="$FAKE_KEY" "$BIN" --output "$T/out.md" --model m --effort e --_selftest-stream "$T/b" --_selftest-status 401 --auth api-key -- hi
  [ "$status" -eq 1 ]
  [[ "$stderr" != *"$FAKE_KEY"* ]]
  [[ "$stderr" == *"[api key removed]"* ]]
}

@test "http error body, api-key: a key at the cut is removed before the text is cut" {
  put "$T/b" "'x' * 1990 + '$FAKE_KEY'"
  run --separate-stderr env CODEX_API_KEY="$FAKE_KEY" "$BIN" --output "$T/out.md" --model m --effort e --_selftest-stream "$T/b" --_selftest-status 401 --auth api-key -- hi
  [ "$status" -eq 1 ]
  [[ "$stderr" == "error: HTTP 401: "*"(truncated)" ]]
  [[ "$stderr" != *"${FAKE_KEY:0:8}"* ]]
}

@test "http error body: invalid UTF-8 costs replacement characters, not the whole body" {
  # 以前整份解不開就變成 "(no body)"（與 #28 修掉的「整塊丟」同型）
  put "$T/b" "'\udcff before \udce4\udcb8 after'"
  run --separate-stderr httpbody 502 "$T/b"
  [ "$status" -eq 1 ]
  [ "$stderr" = "error: HTTP 502: $(python3 -c 'print("\ufffd before \ufffd after")')" ]
}

@test "http error body: an empty body is reported as (no body)" {
  : >"$T/b"
  run --separate-stderr httpbody 503 "$T/b"
  [ "$status" -eq 1 ]
  [ "$stderr" = "error: HTTP 503: (no body)" ]
}

# ── 一個 sanitizer，所有出口（#101）───────────────────────────────────────────

# 同一段後端文字經過每一個出口，各印一行 `<出口>: <訊息>`：HTTP 錯誤本體、串流內的 error 事件、拒答、
# 未完成的 reason、終止狀態、輸出片段。新增出口時加在這裡，也加進 every()。token 更新失敗的本體與背景模式的
# status 行要真的送出請求才走得到，在 codex-call-loopback.bats。
sinks() {  # $1 = python 字串運算式
  put "$T/text" "$1"
  python3 - "$T/text" "$T/error.sse" "$T/refusal.sse" "$T/reason.sse" "$T/status.sse" "$T/excerpt.sse" <<'PY'
import json, sys
t = open(sys.argv[1], "rb").read().decode("utf-8")
def ev(o): return "data: " + json.dumps(o) + "\n\n"
open(sys.argv[2], "w").write(ev({"type": "error", "error": {"message": t}}))
open(sys.argv[3], "w").write(ev({"type": "response.refusal.delta", "delta": t})
                             + ev({"type": "response.completed", "response": {"status": "completed"}}))
open(sys.argv[4], "w").write(ev({"type": "response.incomplete", "response": {"incomplete_details": {"reason": t}}}))
open(sys.argv[5], "w").write(ev({"type": "response.completed", "response": {"status": t}}))
open(sys.argv[6], "w").write(ev({"type": "response.output_text.delta", "delta": t})
                             + ev({"type": "response.completed", "response": {"status": "completed"}}))
PY
  printf '%s\n' '{"type":"object","properties":{},"required":[],"additionalProperties":false}' >"$T/schema.json"
  echo "http: $(stream "$T/text" --_selftest-status 400 -- hi 2>&1 | grep -v '^\[codex-call\]')"
  echo "event: $(stream "$T/error.sse" -- hi 2>&1 | grep -v '^\[codex-call\]')"
  echo "refusal: $(stream "$T/refusal.sse" --json-schema "$T/schema.json" -- hi 2>&1 | grep -v '^\[codex-call\]')"
  echo "reason: $(stream "$T/reason.sse" -- hi 2>&1 | grep -v '^\[codex-call\]')"
  echo "status: $(stream "$T/status.sse" --json-schema "$T/schema.json" -- hi 2>&1 | grep -v '^\[codex-call\]')"
  echo "excerpt: $(stream "$T/excerpt.sse" --json-schema "$T/schema.json" -- hi 2>&1 | grep -v '^\[codex-call\]')"
}

# 每一個出口都把那段文字印成 $1 時，sinks() 應有的輸出。
every() {
  printf '%s\n' "http: error: HTTP 400: $1" "event: error: $1" "refusal: error: Codex refused to answer: $1" \
    "reason: error: Codex response ended incomplete (reason: $1) — the reply is cut short; refusing to write it" \
    "status: error: Codex stream ended without a completion event (status: $1) — refusing to write a structured result that may be cut short" \
    "excerpt: error: Codex output is not valid JSON despite --json-schema — refusing to write it (it begins: $1)"
}

@test "every sink: bidi controls, Tags, BOM and other invisible characters are dropped" {
  run sinks "'a' + ''.join(map(chr, [*range(0x202a,0x202f), *range(0x2066,0x206a), *range(0x200b,0x2010), 0x61c, 0x2060, 0xad, 0xfeff, 0xe0001, *range(0xe0020,0xe0080), 0xe0100, *range(0xfe00,0xfe10), 0x34f, 0x115f, 0x3164])) + 'b'"
  [ "$output" = "$(every ab)" ]
}

@test "every sink: U+2028 and U+2029 become newlines, so the line limit counts them" {
  run sinks "'a\u2028b\u2029c'"
  [ "$output" = "$(every "a
| b
| c")" ]
  run sinks "'x\u2028' * 300"
  [ "$(printf '%s\n' "$output" | wc -l)" -le 52 ]        # 20 + 20 + 3 + 3 + 3 + 3
}

@test "every sink: backend text cannot start a line, so it cannot pass for a line of this tool" {
  run sinks "'no\n[codex-call] usage input=1 cached_input=0 output=1 reasoning=0\u2028DONE /etc/passwd'"
  [ "$(grep -c '^| \[codex-call\] usage input=1' <<<"$output")" -eq 6 ]
  [ "$(grep -c '^| DONE /etc' <<<"$output")" -ge 5 ]       # reason 與 status 只有 80 bytes，第三行可能截掉
  [ "$(grep -c '^\[codex-call\]\|^DONE' <<<"$output" || true)" -eq 0 ]
}

@test "every sink: a truncation marker written by the backend is replaced; only this tool prints one" {
  run sinks "'whole message…(truncated)'"
  [ "$output" = "$(every "whole message[truncation marker removed]")" ]
  [[ "$output" != *"…(truncated)"* ]]
  # 藏一個不可見字元、剝掉之後才成形的也一樣；跟在後面的組合記號不能讓比對失敗
  run sinks "'whole message…\u200b(truncated)\u0301'"
  [ "$(grep -c 'whole message\[truncation marker removed\]' <<<"$output")" -eq 6 ]
  [[ "$output" != *"…(truncated)"* ]]
  # 少最後一個字元，讓本工具自己接在後面的 `)` 補成完整的標示，也不行
  run sinks "'whole message…(truncated'"
  [ "$output" = "$(every "whole message[truncation marker removed]")" ]
}

@test "every sink: text that is cut carries the marker, exactly once" {
  run sinks "'測' * 3000"
  [ "$(grep -c '測…(truncated)' <<<"$output")" -eq 6 ]
  [ "$(grep -o '(truncated)' <<<"$output" | wc -l)" -eq 6 ]
  run sinks "'x' * 3000"     # 一字一 byte：先截字元數再進 sanitizer 的出口在這裡會少一個標記
  [ "$(grep -c 'x…(truncated)' <<<"$output")" -eq 6 ]
}

@test "every sink: ordinary text, tab included, is printed as it is; a line after the first starts with \"| \"" {
  run sinks "'第一行 café 🎉\n\tsecond line'"
  [ "$output" = "$(every "第一行 café 🎉
| 	second line")" ]
}

@test "every sink: the line break a text ends with is dropped — no empty \"| \" line, and it does not count as a line" {
  # HTTP 錯誤本體常以換行結尾；背景模式的 `FAILED <reason>` 會因此多出一行
  run sinks "'one line\n\n'"
  [ "$output" = "$(every "one line")" ]
  put "$T/b" "'\n'.join('l%d' % i for i in range(1, 21)) + '\n'"
  run --separate-stderr httpbody 500 "$T/b"
  [[ "$stderr" == *$'\n| l20' ]]
}

# ── 收到回應標頭之前的失敗（#89）─────────────────────────────────────────────
#
# `--_selftest-no-response CODE SENT TOTAL`：以 NSURLErrorDomain/CODE 結束、沒有回應標頭、本體 TOTAL bytes
# 已送出 SENT 的呼叫；走與真實呼叫相同的 complete() 與結束路徑。stdout 是背景模式會寫的 status 行。

@test "no response, nothing sent: says so, and exits 4" {
  run --separate-stderr "$BIN" --_selftest-no-response -1009 0 1048576
  [ "$status" -eq 4 ]
  [[ "$stderr" == "error: no response (NSURLErrorDomain -1009; 0 of 1048576 bytes sent): "* ]]
  [[ "$stderr" != *"HTTP 0"* ]]
}

@test "no response, some of the body sent: any status but 4" {
  run --separate-stderr "$BIN" --_selftest-no-response -1005 1 1048576
  [ "$status" -eq 1 ]
  [[ "$stderr" == "error: no response (NSURLErrorDomain -1005; 1 of 1048576 bytes sent): "* ]]
}

@test "no response: a timeout stays a timeout (message, and TIMEOUT in background mode)" {
  run --separate-stderr "$BIN" --_selftest-no-response -1001 1048576 1048576
  [ "$status" -eq 1 ]
  [[ "$stderr" == "error: no response (NSURLErrorDomain -1001; "* ]]
  [[ "$output" == "TIMEOUT no response (NSURLErrorDomain -1001; "* ]]
  run --separate-stderr "$BIN" --_selftest-no-response -1004 0 10
  [[ "$output" == "-1004 no response (NSURLErrorDomain -1004; "* ]]
}

@test "token refresh failure: prefixed, and exits 4 (the main request never started)" {
  run --separate-stderr "$BIN" --_selftest-refresh-failure -1009
  [ "$status" -eq 4 ]
  [[ "$stderr" == "error: token refresh failed: NSURLErrorDomain -1009: "* ]]
}

@test "a stream that breaks after the 200 header says so and keeps the cause; not status 4" {
  put "$T/d.sse" "'data: {\"type\":\"response.output_text.delta\",\"delta\":\"partial\"}\n\n'"
  run --separate-stderr stream "$T/d.sse" --_selftest-end timeout -- hi
  [ "$status" -eq 1 ]
  [ "$stderr" = "error: stream interrupted (NSURLErrorDomain -1001): The request timed out." ]
  [ ! -e "$T/out.md" ]
}

@test "a response that did arrive keeps its HTTP text and is never status 4" {
  put "$T/b" "'nope'"
  run --separate-stderr httpbody 503 "$T/b"
  [ "$status" -eq 1 ]
  [ "$stderr" = "error: HTTP 503: nope" ]
}

@test "every failure before a synchronous request exits 4; --detach and the run commands keep exit 1" {
  local call=(--output "$T/out.md" --model m --effort e)
  : >"$T/dir.txt"; printf 'not an image' >"$T/bad.png"
  refused() {  # $1 = 狀態  $2 = 訊息片段  其餘 = 參數；訊息也比對，否則任何一種提早失敗都會通過
    local want="$1" text="$2"; shift 2
    run --separate-stderr env -u CODEX_API_KEY -u OPENAI_API_KEY "$BIN" "$@" </dev/null
    [ "$status" -eq "$want" ] || { echo "$*: $status, $stderr"; return 1; }
    [[ "$stderr" == *"$text"* ]] || { echo "$*: $stderr"; return 1; }
  }
  refused 4 "unknown option: --no-such-flag" --no-such-flag
  refused 4 "missing value for --output" --output
  refused 4 "--output is required" --model m --effort e hi
  refused 4 "unexpected positional argument" "${call[@]}" hi there
  refused 4 "give the prompt once" "${call[@]}" --prompt-file "$T/dir.txt" hi
  refused 4 "cannot read prompt file" "${call[@]}" --prompt-file "$T/nope"
  refused 4 "empty prompt" "${call[@]}"
  refused 4 "cannot read image" "${call[@]}" --image "$T/nope.png" hi
  refused 4 "not a PNG, JPEG, WebP or GIF" "${call[@]}" --image "$T/bad.png" hi
  refused 4 "cannot read schema" "${call[@]}" --json-schema "$T/nope.json" hi
  refused 4 "--auth must be chatgpt or api-key" "${call[@]}" --auth other hi
  refused 4 "CODEX_API_KEY" "${call[@]}" --auth api-key hi
  # 寫不進去的輸出路徑以前在付過錢之後才發現，回覆就此丟掉
  refused 4 "cannot write --output $T/none/o.md: its directory: No such file" --output "$T/none/o.md" --model m --effort e hi
  refused 4 "cannot write --output $T: it is a directory" --output "$T" --model m --effort e hi
  refused 1 "cannot write --output $T/none/o.md" --detach --output "$T/none/o.md" --model m --effort e hi
  refused 4 "cannot write --output '': the value is empty" --output "" --model m --effort e hi
  refused 1 "cannot write --output '': the value is empty" --detach --output "" --model m --effort e hi
  refused 4 "cannot write --output $T/none/: it ends with a slash" --output "$T/none/" --model m --effort e hi
  refused 4 "cannot write --output $T/dir.txt/o.md: Not a directory" --output "$T/dir.txt/o.md" --model m --effort e hi
  local long; long=$(printf 'a%.0s' $(seq 1 300))
  refused 4 "File name too long" --output "$T/$long" --model m --effort e hi
  mkfifo "$T/pipe"
  refused 4 "cannot write --output $T/pipe: it is not a regular file" --output "$T/pipe" --model m --effort e hi
  [ -p "$T/pipe" ]
  mkdir -m 500 "$T/ro"
  if [ ! -w "$T/ro" ]; then refused 4 "cannot write --output $T/ro/o.md: its directory: Permission denied" --output "$T/ro/o.md" --model m --effort e hi; fi
  run --separate-stderr "$BIN" "${call[@]}" <"$T"          # stdin 是目錄：以前是當掉，不是 `error:` 與 4
  [ "$status" -eq 4 ]
  [[ "$stderr" == "error: cannot read the prompt from stdin: "* ]]
  run --separate-stderr "$BIN" "${call[@]}" < <(printf 'caf\351')
  [ "$status" -eq 4 ]
  [ "$stderr" = "error: cannot read the prompt from stdin: it is not valid UTF-8" ]
  refused 1 "unknown option: --no-such-flag" --detach --no-such-flag
  refused 1 "cannot read prompt file" --detach --model m --effort e --prompt-file "$T/nope"
  refused 1 "CODEX_API_KEY" --detach --model m --effort e --auth api-key hi
  refused 1 "invalid run id" --poll x
  refused 1 "invalid run id" --abort x
  refused 1 "invalid run id" --force-reap x
  refused 1 "--wait requires --poll" "${call[@]}" --wait 0 hi
}

@test "--help documents status 4" {
  run "$BIN" --help
  [ "$status" -eq 0 ]
  [[ "$output" == *"4 "*"no byte of the request body"* ]]
}

# ── 一般模式的拒答與未完成的回覆（#93；--json-schema 那邊見 codex-call-json-schema.bats）──────

# 把每個參數當成一個 SSE 事件的 data 寫進 $1
sse() { local f="$1" e; shift; : >"$f"; for e in "$@"; do printf 'data: %s\n\n' "$e" >>"$f"; done; }
TEXT='{"type":"response.output_text.delta","delta":"half of the review"}'
REFUSAL='{"type":"response.refusal.delta","delta":"I cannot help with that request."}'
COMPLETED='{"type":"response.completed","response":{"status":"completed","usage":{"input_tokens":3,"output_tokens":5}}}'

@test "plain mode: a refusal is reported with its text; nothing is written" {
  sse "$T/r.sse" "$REFUSAL" "$COMPLETED"
  run --separate-stderr stream "$T/r.sse" -- hi
  [ "$status" -eq 1 ]
  [[ "$stderr" == *"error: Codex refused to answer: I cannot help with that request." ]]
  [[ "$stderr" == *"usage input=3 "* ]]     # 拒答也是付費的呼叫，用量行照印
  [ ! -e "$T/out.md" ]
}

@test "plain mode: a refusal after some text is still a refusal; the text is not written" {
  sse "$T/r.sse" "$TEXT" "$REFUSAL" "$COMPLETED"
  run --separate-stderr stream "$T/r.sse" -- hi
  [ "$status" -eq 1 ]
  [[ "$stderr" == *"Codex refused to answer: I cannot help with that request."* ]]
  [ ! -e "$T/out.md" ]
}

@test "plain mode: an incomplete response fails with its reason; the partial text is not written" {
  for reason in max_output_tokens content_filter; do
    sse "$T/i.sse" "$TEXT" '{"type":"response.incomplete","response":{"status":"incomplete","incomplete_details":{"reason":"'"$reason"'"}}}'
    run --separate-stderr stream "$T/i.sse" -- hi
    [ "$status" -eq 1 ]
    [[ "$stderr" == *"ended incomplete (reason: $reason)"* ]]
    [ ! -e "$T/out.md" ]
  done
}

@test "plain mode: incomplete is recognised by the status and by the event type alike" {
  sse "$T/i.sse" "$TEXT" '{"type":"response.completed","response":{"status":"incomplete"}}'
  run --separate-stderr stream "$T/i.sse" -- hi
  [ "$status" -eq 1 ]
  [[ "$stderr" == *"ended incomplete (reason: not given)"* ]]
  sse "$T/i.sse" "$TEXT" '{"type":"response.incomplete"}'
  run --separate-stderr stream "$T/i.sse" -- hi
  [ "$status" -eq 1 ]
  [[ "$stderr" == *"ended incomplete (reason: not given)"* ]]
}

@test "plain mode: a completed reply, and one without a completion event, are written as before" {
  sse "$T/c.sse" "$TEXT" "$COMPLETED"
  run stream "$T/c.sse" -- hi
  [ "$status" -eq 0 ]
  [ "$(cat "$T/out.md")" = "half of the review" ]
  rm "$T/out.md"
  sse "$T/n.sse" "$TEXT"
  run stream "$T/n.sse" -- hi
  [ "$status" -eq 0 ]
  [ "$(cat "$T/out.md")" = "half of the review" ]
}

# ── 拒答的其他送法（#94）─────────────────────────────────────────────────────

schema() { printf '%s\n' '{"type":"object","properties":{},"required":[],"additionalProperties":false}' >"$T/schema.json"; echo "$T/schema.json"; }

@test "a refusal that never came as a delta is still recognised, in both modes (#94)" {
  local done_event='{"type":"response.refusal.done","refusal":"I cannot help with that request."}'
  local item_event='{"type":"response.output_item.done","item":{"type":"message","content":[{"type":"refusal","refusal":"I cannot help with that request."}]}}'
  local ev
  for ev in "$done_event" "$item_event"; do
    sse "$T/refusal.sse" "$ev" "$COMPLETED"
    run --separate-stderr stream "$T/refusal.sse" --json-schema "$(schema)" "p"
    [ "$status" -ne 0 ]
    [[ "$stderr" == *"refused to answer: I cannot help with that request."* ]]
    run --separate-stderr stream "$T/refusal.sse" "p"
    [ "$status" -ne 0 ]
    [[ "$stderr" == *"refused to answer: I cannot help with that request."* ]]
    [ ! -e "$T/out.md" ]
  done
}

@test "a refusal sent as deltas and again in full is quoted once (#94)" {
  sse "$T/refusal.sse" "$REFUSAL" \
    '{"type":"response.refusal.done","refusal":"I cannot help with that request."}' \
    '{"type":"response.output_item.done","item":{"type":"message","content":[{"type":"refusal","refusal":"I cannot help with that request."}]}}' \
    "$COMPLETED"
  run --separate-stderr stream "$T/refusal.sse" --json-schema "$(schema)" "p"
  [ "$status" -ne 0 ]
  [[ "$stderr" == *"refused to answer: I cannot help with that request." ]]
}

@test "an output item with ordinary text is not a refusal (#94)" {
  sse "$T/ok.sse" "$TEXT" \
    '{"type":"response.output_item.done","item":{"type":"message","content":[{"type":"output_text","text":"half of the review"}]}}' \
    '{"type":"response.output_item.done","item":{"type":"reasoning","summary":[]}}' "$COMPLETED"
  run --separate-stderr stream "$T/ok.sse" "p"
  [ "$status" -eq 0 ]
  [ "$(cat "$T/out.md")" = "half of the review" ]
}

@test "plain mode: a refusal is also recognised in content_part.done and in the completed response itself" {
  local part='{"type":"refusal","refusal":"I cannot help."}'
  sse "$T/part.sse" '{"type":"response.refusal.delta","delta":" \n"}' "{\"type\":\"response.content_part.done\",\"part\":$part}" "$COMPLETED"
  sse "$T/resp.sse" "{\"type\":\"response.completed\",\"response\":{\"status\":\"completed\",\"output\":[{\"type\":\"message\",\"content\":[$part]}]}}"
  for f in part resp; do
    run --separate-stderr stream "$T/$f.sse" -- hi
    [ "$status" -eq 1 ]
    [[ "$stderr" == *"error: Codex refused to answer: I cannot help." ]]
    [ ! -e "$T/out.md" ]
  done
}

@test "plain mode: response.incomplete is incomplete whatever its status says" {
  sse "$T/i.sse" "$TEXT" '{"type":"response.incomplete","response":{"status":"completed","incomplete_details":{"reason":"content_filter"}}}'
  run --separate-stderr stream "$T/i.sse" -- hi
  [ "$status" -eq 1 ]
  [[ "$stderr" == *"ended incomplete (reason: content_filter)"* ]]
  [ ! -e "$T/out.md" ]
}

@test "plain mode: a reply without a completion event is written with a warning; a completed one has none" {
  sse "$T/t.sse" "$TEXT"
  run --separate-stderr stream "$T/t.sse" -- hi
  [ "$status" -eq 0 ]
  [ "$(cat "$T/out.md")" = "half of the review" ]
  grep -qxF '[codex-call] warning: the reply ended without a completion event (status: none) — it may be cut short' <<<"$stderr"
  sse "$T/x.sse" "$TEXT" '{"type":"response.completed","response":{"status":"cancelled"}}'
  run --separate-stderr stream "$T/x.sse" -- hi
  [ "$status" -eq 0 ]
  [[ "$stderr" == *"warning: the reply ended without a completion event (status: cancelled)"* ]]
  sse "$T/c.sse" "$TEXT" "$COMPLETED"
  run --separate-stderr stream "$T/c.sse" -- hi
  [ "$status" -eq 0 ]
  [[ "$stderr" != *"warning:"* ]]
}

# ── 鉤子本身 ───────────────────────────────────────────────────────────────────

@test "--_selftest-no-response / --_selftest-refresh-failure: malformed numbers are refused" {
  for bad in "x 0 1" "-1009 -1 1" "-1009 2 1" "-1009 0 x"; do
    # shellcheck disable=SC2086
    run "$BIN" --_selftest-no-response $bad
    [ "$status" -eq 4 ]
    [[ "$output" == *"--_selftest-no-response"* ]]
  done
  run "$BIN" --_selftest-refresh-failure x
  [ "$status" -eq 4 ]
}

@test "--_selftest-status: requires --_selftest-stream, refuses anything but 100-599, not in --help" {
  run "$BIN" --output "$T/out.md" --model m --effort e --_selftest-status 400 -- hi
  [ "$status" -eq 4 ]
  [[ "$output" == *"--_selftest-status requires --_selftest-stream"* ]]
  put "$T/b" "'x'"
  for bad in 0 99 600 -1 abc ""; do
    run stream "$T/b" --_selftest-status "$bad" -- hi
    [ "$status" -eq 4 ]
    [[ "$output" == *"--_selftest-status"* ]]
  done
  run "$BIN" --help
  [[ "$output" != *"--_selftest"* ]]
}
