#!/usr/bin/env bats
# codex-call 真的送出請求的那條路徑（#112、#89、#101）的 bats 測試，對象是本機的 127.0.0.1。
#
# 其他檔案的鉤子（--_selftest-request、-payload、-stream、-http-error、-no-response）都在 streamCodex() 之外，
# 所以「--auth 有沒有傳到真正送出的那一通」「exit 4 的位元組計數」「轉址」「背景 worker 走哪一條路」只能在這裡看到。
# `--_selftest-loopback http://127.0.0.1:PORT` 只換掉網址的 scheme、host 與 port，其餘照正式呼叫走完；它不讀
# ~/.codex/auth.json（登入是替身），環境裡的 key 不是測試用的假值就拒絕。
#
# **每一則都帶這個鉤子**（HOME 不隔離憑證，見 codex-call-json-schema.bats 檔頭）。

bats_require_minimum_version 1.5.0

setup() {
  unset SETUP_DONE BASE SRV                  # #152：外部環境帶進來的同名變數不算數
  BIN="${BATS_TEST_DIRNAME}/../bin/codex-call"
  [ "$(uname)" = "Darwin" ] && [ -x /usr/bin/swift ] \
    || skip "needs macOS + Xcode CLT swift (codex-call is a #!/usr/bin/swift script)"
  T="$BATS_TEST_TMPDIR"
  export HOME_ORIG="$HOME"
  export HOME="$T/home"; mkdir -p "$HOME" "$T/srv"
  BASE="$HOME/.cache/codex-call/runs"
  SETUP_DONE=1
  unset CODEX_API_KEY OPENAI_API_KEY
  FAKE_KEY="fake-key-for-tests-0123456789abcdef"
  http ok 200 'Content-Type: text/event-stream' "$(events "$DELTA" "$DONE")"
}

teardown() {
  # #152：bats 在 setup 裡 skip 之後照樣跑 teardown；那時沒有東西要清
  [ -n "${SETUP_DONE:-}" ] || return 0
  if [ -n "${SRV:-}" ]; then kill "$SRV" 2>/dev/null || true; wait "$SRV" 2>/dev/null || true; fi
  export HOME="$HOME_ORIG"
}

DELTA='{"type":"response.output_text.delta","delta":"hello"}'
DONE='{"type":"response.completed","response":{"status":"completed","service_tier":"default","usage":{"input_tokens":10,"input_tokens_details":{"cached_tokens":4},"output_tokens":20,"output_tokens_details":{"reasoning_tokens":8}}}}'

events() { local e; for e in "$@"; do printf 'event: x\ndata: %s\n\n' "$e"; done; printf '.'; }   # 句點保住結尾的空行，http() 去掉它

http() {  # $1=檔名 $2=狀態 $3=額外的 header $4=本體（結尾的 . 會去掉）→ 原始 HTTP 回應
  printf 'HTTP/1.1 %s X\r\n%s\r\nConnection: close\r\n\r\n%s' "$2" "$3" "${4%.}" >"$T/$1.http"
}

serve() {  # 其餘引數 = 依序的回應：drop、hang，或 http() 造的檔名
  local r args=()
  for r in "$@"; do case "$r" in drop|hang) args+=("$r") ;; *) args+=("$T/$r.http") ;; esac; done
  python3 "$BATS_TEST_DIRNAME/loopback-server.py" "$T/srv" "${args[@]}" >/dev/null 2>&1 3>&- &
  SRV=$!
  for _ in $(seq 1 100); do [ -s "$T/srv/port" ] && break; sleep 0.05; done
  URL="http://127.0.0.1:$(cat "$T/srv/port")"
}

call() { "$BIN" --output "$T/out.md" --model m --effort e --max-time 20 --_selftest-loopback "$URL" "$@"; }

requests() { [ -f "$T/srv/requests" ] && wc -l <"$T/srv/requests" | tr -d ' ' || echo 0; }

req() {  # $1=python 運算式，r 是收到的請求（清單），b 是第一個請求的 body
  python3 -c 'import json,sys
r = [json.loads(l) for l in open(sys.argv[1])]; b = json.loads(r[0]["body"]) if r[0]["body"][:1] == "{" else None
print(eval(sys.argv[2]))' "$T/srv/requests" "$1"
}

# 一個 --detach 寫出來、還沒送出的 run：真的 --detach（worker 走 selftest）寫好 meta.json 與 prompt.txt，
# 複製到新的 run、拿掉 selftest 欄位。$1=新的 id，其餘照傳給 --detach。
unsent_run() {
  local new="$1" id; shift
  id=$(CODEX_API_KEY="$FAKE_KEY" "$BIN" --detach --model m --effort e --max-time 20 --_selftest-sleep 0 "$@" "the prompt")
  mkdir -m 700 "$BASE/$new"
  cp "$BASE/$id/prompt.txt" "$BASE/$new/"; : >"$BASE/$new/lock"; : >"$BASE/$new/claim"
  python3 - "$BASE/$id/meta.json" "$BASE/$new/meta.json" "$BASE/$new.out.md" <<'PY'
import json, sys
m = {k: v for k, v in json.load(open(sys.argv[1])).items() if not k.startswith("selftest_")}
m["output"] = sys.argv[3]
json.dump(m, open(sys.argv[2], "w"))
PY
  "$BIN" --poll "$id" --wait 20 >/dev/null 2>&1 || true
}

worker() { "$BIN" --_worker "$1" --_selftest-loopback "$URL" 2>"$BASE/$1/worker.log"; }

# ── 走哪一條路（#112）─────────────────────────────────────────────────────────

@test "live call: --auth api-key and the default go to their own path with their own headers; the bodies differ in reasoning.summary only" {
  serve ok
  run --separate-stderr call "hi"
  [ "$status" -eq 0 ]
  [ "$(cat "$T/out.md")" = "hello" ]
  run --separate-stderr env CODEX_API_KEY="$FAKE_KEY" "$BIN" --output "$T/out2.md" --model m --effort e --max-time 20 \
    --_selftest-loopback "$URL" --auth api-key "hi"
  [ "$status" -eq 0 ]
  [ "$(cat "$T/out2.md")" = "hello" ]
  [ "$(req 'r[0]["path"], r[1]["path"]')" = "('/backend-api/codex/responses', '/v1/responses')" ]
  [ "$(req 'r[0]["headers"]["authorization"], r[1]["headers"]["authorization"]')" = "('Bearer selftest-token', 'Bearer $FAKE_KEY')" ]
  [ "$(req 'sorted(set(r[0]["headers"]) - set(r[1]["headers"]))')" = "['chatgpt-account-id', 'openai-beta', 'originator']" ]
  [ "$(req 'b["reasoning"]')" = "{'effort': 'e', 'summary': 'auto'}" ] || [ "$(req 'b["reasoning"]')" = "{'summary': 'auto', 'effort': 'e'}" ]
  [ "$(req 'json.loads(r[1]["body"])["reasoning"]')" = "{'effort': 'e'}" ]
  [ "$(req 'b["reasoning"].pop("summary") and b == json.loads(r[1]["body"])')" = "True" ]
  [ "$(req 'r[0]["headers"]["chatgpt-account-id"]')" = "selftest-account" ]
  [ "$(req 'b["instructions"]')" = "You are a careful, rigorous reviewer. Respond in the user's language." ]   # 沒給 --instructions 時
}

@test "live worker: a run started with --auth api-key is sent to the API with the key, one without it to ChatGPT" {
  serve ok
  local a=LoopbackWorkerApiKey000000000001 c=LoopbackWorkerChatGPT00000000001
  unsent_run "$a" --auth api-key --instructions "the instructions"
  unsent_run "$c"
  CODEX_API_KEY="$FAKE_KEY" worker "$a"
  worker "$c"
  [ "$(req 'r[0]["path"], r[1]["path"]')" = "('/v1/responses', '/backend-api/codex/responses')" ]
  [ "$(req 'r[0]["headers"]["authorization"], r[1]["headers"]["authorization"]')" = "('Bearer $FAKE_KEY', 'Bearer selftest-token')" ]
  [ "$(req '"summary" in b["reasoning"], "summary" in json.loads(r[1]["body"])["reasoning"]')" = "(False, True)" ]
  # 其餘每一欄都從 meta.json 與 prompt.txt 來，worker 少傳一個就是默默換掉呼叫端給的值
  [ "$(req 'b["input"][0]["content"][0]["text"], b["model"], b["reasoning"]["effort"], b["instructions"]')" = "('the prompt', 'm', 'e', 'the instructions')" ]
  run --separate-stderr "$BIN" --poll "$a"
  [ "$status" -eq 0 ]
  [ "$output" = "DONE $BASE/$a.out.md" ]
  [ "$(cat "$BASE/$a.out.md")" = "hello" ]
}

@test "live worker: --auth api-key without a key in its environment fails and sends nothing" {
  serve ok
  local a=LoopbackWorkerNoKey0000000000001
  unsent_run "$a" --auth api-key
  worker "$a"
  run --separate-stderr "$BIN" --poll "$a"
  [ "$status" -eq 2 ]
  [[ "$output" == "FAILED 78 --auth api-key: no API key in the environment"* ]]
  [ "$(requests)" -eq 0 ]
}

@test "live worker: the served service tier is recorded and --poll warns when it is not the one asked for (#111)" {
  serve ok
  local c=LoopbackWorkerTier00000000000001
  unsent_run "$c" --service-tier fast
  worker "$c"
  [ "$(req 'b["service_tier"]')" = "priority" ]
  run --separate-stderr "$BIN" --poll "$c"
  [ "$status" -eq 0 ]
  [[ "$stderr" == *"[codex-call] warning: service_tier requested=fast served=default"* ]]
}

@test "live call: --image and --instructions reach the request (#87)" {
  base64 -D <<<'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==' >"$T/dot.png"
  serve ok
  run --separate-stderr call --image "$T/dot.png" --instructions "the instructions" "hi"
  [ "$status" -eq 0 ]
  [ "$(req '[c["type"] for c in b["input"][0]["content"]], b["instructions"]')" = "(['input_text', 'input_image'], 'the instructions')" ]
}

@test "live call: --json-schema reaches the request and the reply check (#92)" {
  printf '{"type":"object","properties":{"b":{},"a":{}}}' >"$T/s.json"
  serve ok
  rm -f "$T/out.md"
  run --separate-stderr call --json-schema "$T/s.json" "hi"
  [ "$status" -eq 1 ]
  [[ "$stderr" == *"not valid JSON despite --json-schema"* ]]
  [ ! -e "$T/out.md" ]
  [ "$(req 'list(b["text"]["format"]["schema"]["properties"])')" = "['b', 'a']" ]
}

@test "live call: a failed reply that carries its usage reports it before the error (#52)" {
  http failed 200 'Content-Type: text/event-stream' "$(events "$DELTA" '{"type":"response.failed","response":{"status":"failed","service_tier":"default","error":{"code":"server_error","message":"boom"},"usage":{"input_tokens":7,"output_tokens":3}}}')"
  serve failed
  rm -f "$T/out.md"
  run --separate-stderr call --service-tier fast "hi"
  [ "$status" -eq 1 ]
  [[ "$stderr" == *"[codex-call] usage input=7 cached_input=0 output=3 reasoning=0"*"service_tier requested=fast served=default"*"error: "*"boom"* ]]
  [ ! -e "$T/out.md" ]
}

# ── 有沒有送出（#89）──────────────────────────────────────────────────────────

@test "exit status: the body counts as sent from the moment the request starts" {
  # `max-time + 5 s` 的兜底逾時在這裡造不出來（URLSession 自己先逾時）；它回 1 而不是 4，靠的是這兩行的順序
  [ "$(grep -B1 '^    session.dataTask(with: req).resume()$' "$BIN" | head -1)" = "    requestBodyMayBeSent = true" ]
}

@test "exit status: a refused connection is 4 — nothing was sent" {
  URL="http://127.0.0.1:$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')"
  run --separate-stderr call "hi"
  [ "$status" -eq 4 ]
  [[ "$stderr" =~ "no response (NSURLErrorDomain "-?[0-9]+"; 0 of "[0-9]+" bytes sent)" ]]
}

@test "exit status: a connection dropped after the request was read is 1, and the message counts the bytes" {
  serve drop
  run --separate-stderr call "hi"
  [ "$status" -eq 1 ]
  [ "$(requests)" -ge 1 ]
  n="$(req 'r[0]["raw_len"]')"
  [ "$n" -gt 0 ]
  [[ "$stderr" == *"; $n of $n bytes sent)"* ]]
}

@test "exit status: an HTTP error answer is 1, never 4 — the request was received" {
  http busy 503 'Content-Type: text/plain' 'overloaded'
  serve busy
  run --separate-stderr call "hi"
  [ "$status" -eq 1 ]
  [ "$stderr" = "error: HTTP 503: overloaded" ]
}

# ── 轉址（#112）───────────────────────────────────────────────────────────────

@test "redirects are not followed: the credential and the prompt go to the first host only" {
  local s
  for s in 302 307 308; do
    rm -f "$T/srv/port" "$T/srv/requests"
    http "to$s" "$s" 'Location: http://localhost:{PORT}/elsewhere' ''
    serve "to$s" ok
    run --separate-stderr env CODEX_API_KEY="$FAKE_KEY" "$BIN" --output "$T/out-$s.md" --model m --effort e --max-time 20 \
      --_selftest-loopback "$URL" --auth api-key "hi"
    kill "$SRV"; wait "$SRV" 2>/dev/null || true; SRV=""
    [ "$status" -eq 1 ]
    [[ "$stderr" == "error: HTTP $s (error.code=none error.type=none): "* ]]
    [ "$(requests)" -eq 1 ]
    [ ! -e "$T/out-$s.md" ]
  done
}

@test "token refresh: a redirect is not followed, and the call ends with 4 — the prompt was never sent" {
  http away 307 'Location: http://localhost:{PORT}/elsewhere' ''
  http tokens 200 'Content-Type: application/json' '{"access_token":"new","refresh_token":"new-refresh"}'
  serve away tokens
  run --separate-stderr call --_selftest-refresh "hi"
  [ "$status" -eq 4 ]
  [[ "$stderr" == "error: token refresh failed: HTTP 307: "* ]]
  [ "$(requests)" -eq 1 ]
  [ "$(python3 -c 'import json,sys; print(json.loads(open(sys.argv[1]).readline())["path"])' "$T/srv/requests")" = "/oauth/token" ]
}

@test "live call and worker: --max-time is the limit the request runs under" {
  # 送出後沒有回應的伺服器；其他測 --max-time 的都走 --_selftest-sleep，碰不到真正的請求
  serve hang
  run --separate-stderr perl -e 'alarm 40; exec @ARGV' -- "$BIN" --output "$T/out.md" --model m --effort e \
    --max-time 2 --_selftest-loopback "$URL" "hi"
  [ "$status" -eq 1 ]
  [[ "$stderr" == *"NSURLErrorDomain -1001"* ]]
  local a=LoopbackWorkerMaxTime00000000001
  unsent_run "$a" --max-time 2
  run perl -e 'alarm 40; exec @ARGV' -- "$BIN" --_worker "$a" --_selftest-loopback "$URL"
  run --separate-stderr "$BIN" --poll "$a"
  [ "$status" -eq 3 ]
  [ "$output" = "TIMEOUT" ]
}

@test "live call: a --max-time too large to add to does not crash the call" {
  serve ok
  run --separate-stderr call --max-time 9223372036854775807 "hi"
  [ "$status" -eq 0 ]
  [ "$(cat "$T/out.md")" = "hello" ]
}

# ── 後端回印憑證（#101、#112）─────────────────────────────────────────────────

@test "credentials: a token or key the backend quotes back is removed from the message, in a 401 body and in a 200 stream" {
  http denied 401 'Content-Type: application/json' '{"error":{"code":"{AUTH}","type":"t","message":"bad Bearer {AUTH}"}}'
  http inband 200 'Content-Type: text/event-stream' "$(events '{"type":"error","error":{"message":"bad Bearer {AUTH}"}}')"
  http refused 200 'Content-Type: text/event-stream' "$(events '{"type":"response.refusal.delta","delta":"no {AUTH}"}' "$DONE")"
  serve denied inband refused denied inband refused
  local i
  for i in 1 2 3; do
    run --separate-stderr call "hi"
    [ "$status" -eq 1 ]
    [[ "$stderr" == *"[credential removed]"* ]]
    [[ "$stderr" != *"selftest-token"* ]]
  done
  for i in 1 2 3; do
    run --separate-stderr env CODEX_API_KEY="$FAKE_KEY" "$BIN" --output "$T/out.md" --model m --effort e --max-time 20 \
      --_selftest-loopback "$URL" --auth api-key "hi"
    [ "$status" -eq 1 ]
    [[ "$stderr" == *"[api key removed]"* ]]
    [[ "$stderr" != *"$FAKE_KEY"* ]]
    if [ "$i" -eq 1 ]; then [[ "$stderr" == *"error.code=api-key-removed "*"check the key in CODEX_API_KEY and "* ]]; fi
  done
}

@test "credentials: a background run keeps a key the backend quotes back out of status, worker.log and --poll" {
  http inband 200 'Content-Type: text/event-stream' "$(events '{"type":"error","error":{"message":"bad Bearer {AUTH}"}}')"
  serve inband
  local a=LoopbackWorkerQuotedKey000000001
  unsent_run "$a" --auth api-key
  CODEX_API_KEY="$FAKE_KEY" worker "$a"
  [ "$(requests)" -eq 1 ]
  run grep -rl -- "$FAKE_KEY" "$BASE/$a"
  [ "$status" -ne 0 ]
  run --separate-stderr "$BIN" --poll "$a"
  [ "$status" -eq 2 ]
  [[ "$output" == "FAILED -1 bad Bearer [api key removed]" ]]
  [[ "$stderr" != *"$FAKE_KEY"* ]]
}

@test "token refresh: the refusal is printed through the same sanitizer, without the refresh token it quotes" {
  http denied 400 'Content-Type: application/json' "$(printf '{"error_description":"selftest-refresh-token was used\n[codex-call] usage input=1 \342\200\256 x"}.')"
  serve denied
  run --separate-stderr call --_selftest-refresh "hi"
  [ "$status" -eq 4 ]
  [ "$stderr" = "$(printf 'error: token refresh failed: HTTP 400: {"error_description":"[credential removed] was used\n| [codex-call] usage input=1  x"}')" ]
}

@test "token refresh: any 2xx answer is accepted — refusing a 201 would lose the new tokens and print them" {
  http odd 201 'Content-Type: application/json' '{"access_token":"NEWACCESSTOKEN","refresh_token":"NEWREFRESHTOKEN"}.'
  serve odd ok
  run --separate-stderr call --_selftest-refresh "hi"
  [ "$status" -eq 0 ]
  [ "$(cat "$T/out.md")" = "hello" ]
  [[ "$stderr" != *NEW*TOKEN* ]]
  [ "$(req 'r[0]["path"], r[1]["path"]')" = "('/oauth/token', '/backend-api/codex/responses')" ]
}

# ── ChatGPT 登入的整套流程（契約 §1，#35）：對假的 auth.json 跑真正的登入 ─────────────

auth_file() {  # $1=檔 $2=access token 還剩幾秒 $3=refresh token
  python3 - "$@" <<'PY'
import base64, json, sys, time
b64 = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")
jwt = lambda left: ".".join([b64({"alg": "none"}), b64({"exp": int(time.time()) + left}), "sig"])
path, left, refresh = sys.argv[1], int(sys.argv[2]), sys.argv[3]
json.dump({"auth_mode": "chatgpt", "tokens": {"access_token": jwt(left), "refresh_token": refresh,
           "id_token": "id-1", "account_id": "acct-1"}}, open(path, "w"))
json.dump({"access_token": jwt(86400), "refresh_token": "fake-key-for-tests-second", "id_token": "id-2"}, open(path + ".new", "w"))
PY
}

@test "sign-in: a token with 5 minutes or less left is refreshed first, and the new tokens are saved to auth.json" {
  local first='fake-key-for-tests+a/b=c&d e'
  auth_file "$T/auth.json" 200 "$first"
  http tokens 200 'Content-Type: application/json' "$(cat "$T/auth.json.new")."
  serve tokens ok
  run --separate-stderr call --_selftest-auth-file "$T/auth.json" "hi"
  [ "$status" -eq 0 ]
  [ "$(req '[x["path"] for x in r]')" = "['/oauth/token', '/backend-api/codex/responses']" ]
  # refresh token 的 + / = & 與空格原樣送到
  [ "$(req '__import__("urllib.parse").parse.parse_qs(r[0]["body"], strict_parsing=True) == {"grant_type": ["refresh_token"], "client_id": ["app_EMoamEEZ73f0CkXaXp7hrann"], "refresh_token": ["'"$first"'"]}')" = "True" ]
  [ "$(req 'r[1]["headers"]["authorization"] == "Bearer " + json.load(open("'"$T"'/auth.json.new"))["access_token"], r[1]["headers"]["chatgpt-account-id"]')" = "(True, 'acct-1')" ]
  run python3 - "$T/auth.json" <<'PY'
import json, os, sys
a, new = json.load(open(sys.argv[1])), json.load(open(sys.argv[1] + ".new"))
assert a.pop("last_refresh")
assert a == {"auth_mode": "chatgpt", "tokens": {**new, "account_id": "acct-1"}}, a
assert os.stat(sys.argv[1]).st_mode & 0o777 == 0o600
PY
  [ "$status" -eq 0 ] || { echo "$output"; return 1; }
}

@test "sign-in: a token with more than 5 minutes left is used as it is; a file that is not a test sign-in is refused" {
  auth_file "$T/auth.json" 600 fake-key-for-tests-first
  cp "$T/auth.json" "$T/before.json"
  serve ok
  run --separate-stderr call --_selftest-auth-file "$T/auth.json" "hi"
  [ "$status" -eq 0 ]
  [ "$(req '[x["path"] for x in r]')" = "['/backend-api/codex/responses']" ]
  cmp "$T/auth.json" "$T/before.json"
  auth_file "$T/auth.json" 600 rt_other
  run --separate-stderr call --_selftest-auth-file "$T/auth.json" "hi"
  [ "$status" -eq 4 ]
  [[ "$stderr" == "error: --_selftest-auth-file: not a test sign-in"* ]]
  [[ "$stderr" != *rt_other* ]]
  [ "$(requests)" -eq 1 ]
  run --separate-stderr "$BIN" --output "$T/o" --model m --effort e --_selftest-auth-file "$T/auth.json" --_selftest-payload "hi"
  [ "$status" -eq 4 ]
  [[ "$stderr" == "error: --_selftest-auth-file requires --_selftest-loopback"* ]]
}

@test "background run: the backend text in a status line stops at 300 bytes and 3 lines" {
  http long 400 'Content-Type: text/plain' "$(for i in 1 2 3 4 5; do printf 'line %s %s\n' "$i" "$(printf 'x%.0s' $(seq 1 120))"; done; printf .)"
  serve long
  local a=LoopbackWorkerLongError000000001
  unsent_run "$a"
  worker "$a"
  [ "$(wc -c <"$BASE/$a/status")" -le 340 ]     # 300 bytes、截斷標記與前面的 `400 `
  [ "$(grep -c xxx "$BASE/$a/status")" -le 3 ]
  grep -q 'line 1 xxx' "$BASE/$a/status"
}

@test "credentials: a key that crosses the end of the --json-schema excerpt is removed before the excerpt is cut" {
  echo '{"type":"object"}' >"$T/s.json"
  http cut 200 'Content-Type: text/event-stream' "$(events "{\"type\":\"response.output_text.delta\",\"delta\":\"$(printf 'x%.0s' $(seq 1 180)){AUTH} tail\"}" "$DONE")"
  serve cut
  run --separate-stderr env CODEX_API_KEY="$FAKE_KEY" "$BIN" --output "$T/out.md" --model m --effort e --max-time 20 \
    --_selftest-loopback "$URL" --auth api-key --json-schema "$T/s.json" "hi"
  [ "$status" -eq 1 ]
  [[ "$stderr" == *"(it begins: xxx"* ]]
  [[ "$stderr" == *"x[api key removed]"* ]]
  [[ "$stderr" != *"xfake-key"* ]]
}

# ── 鉤子本身 ─────────────────────────────────────────────────────────────────

@test "--_selftest-loopback: only 127.0.0.1, only a test key, only where it reaches a request" {
  serve ok
  local u
  for u in "http://localhost:1" "https://127.0.0.1:1" "http://127.0.0.1:1/x" "http://127.0.0.1.example.com:1" "http://127.0.0.1:99999"; do
    run --separate-stderr "$BIN" --output "$T/o" --model m --effort e --_selftest-loopback "$u" "hi"
    [ "$status" -eq 4 ]
    [ "$stderr" = "error: --_selftest-loopback: expected http://127.0.0.1:PORT" ]
  done
  run --separate-stderr env CODEX_API_KEY=other-key "$BIN" --output "$T/o" --model m --effort e --auth api-key --_selftest-loopback "$URL" "hi"
  [ "$status" -eq 4 ]
  [[ "$stderr" == *"CODEX_API_KEY does not hold a test key"* ]]
  run --separate-stderr "$BIN" --detach --model m --effort e --_selftest-loopback "$URL" "hi"
  [ "$status" -eq 1 ]
  run --separate-stderr "$BIN" --output "$T/o" --model m --effort e --_selftest-refresh "hi"
  [ "$status" -eq 4 ]
  run --separate-stderr call --_selftest-fail "hi"      # 沒有 --_selftest-sleep 時它以前被忽略，請求照送
  [ "$status" -eq 4 ]
  [ "$stderr" = "error: --_selftest-fail requires --_selftest-sleep" ]
  [ "$(requests)" -eq 0 ]
}
