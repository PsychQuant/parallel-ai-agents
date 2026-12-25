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
stream() { "$BIN" --output "$T/out.md" --_selftest-stream "$@"; }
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
  run --separate-stderr env CODEX_API_KEY="$FAKE_KEY" "$BIN" --output "$T/out.md" --_selftest-stream "$T/b" --_selftest-status 429 --auth api-key -- hi
  [ "$status" -eq 1 ]
  [[ "$stderr" == "error: HTTP 429 (error.code="*"): "*"no[2J way"* ]]
  [[ "$stderr" != *$'\e'* ]]
}

@test "http error body, api-key: a key split by an invisible character is still removed" {
  # 不可見字元先剝掉、再比對 key；反過來做會把接回來的 key 印出去
  put "$T/b" "'Incorrect API key provided: ${FAKE_KEY:0:10}\u200b${FAKE_KEY:10}'"
  run --separate-stderr env CODEX_API_KEY="$FAKE_KEY" "$BIN" --output "$T/out.md" --_selftest-stream "$T/b" --_selftest-status 401 --auth api-key -- hi
  [ "$status" -eq 1 ]
  [[ "$stderr" != *"$FAKE_KEY"* ]]
  [[ "$stderr" == *"[api key removed]"* ]]
}

@test "http error body, api-key: a key at the cut is removed before the text is cut" {
  put "$T/b" "'x' * 1990 + '$FAKE_KEY'"
  run --separate-stderr env CODEX_API_KEY="$FAKE_KEY" "$BIN" --output "$T/out.md" --_selftest-stream "$T/b" --_selftest-status 401 --auth api-key -- hi
  [ "$status" -eq 1 ]
  [[ "$stderr" == "error: HTTP 401: "*"(truncated)" ]]
  [[ "$stderr" != *"${FAKE_KEY:0:8}"* ]]
}

# ── 鉤子本身 ───────────────────────────────────────────────────────────────────

@test "--_selftest-status: requires --_selftest-stream, refuses anything but 100-599, not in --help" {
  run "$BIN" --output "$T/out.md" --_selftest-status 400 -- hi
  [ "$status" -eq 1 ]
  [[ "$output" == *"--_selftest-status requires --_selftest-stream"* ]]
  put "$T/b" "'x'"
  for bad in 0 99 600 -1 abc ""; do
    run stream "$T/b" --_selftest-status "$bad" -- hi
    [ "$status" -eq 1 ]
    [[ "$output" == *"--_selftest-status"* ]]
  done
  run "$BIN" --help
  [[ "$output" != *"--_selftest"* ]]
}
