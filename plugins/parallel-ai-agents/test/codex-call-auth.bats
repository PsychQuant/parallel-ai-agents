#!/usr/bin/env bats
# codex-call 的 `--auth chatgpt|api-key`（#112）與結束時的用量行的 bats 測試。
#
# 不打真後端。請求這一端用 `--_selftest-request`（印出將要送出的 URL、method 與 header 名稱，
# Authorization 的值只印長度）與 `--_selftest-payload`（body）；回覆這一端用 `--_selftest-stream`；
# 非 200 的訊息用 `--_selftest-http-error STATUS BODY`；背景模式用 `--_selftest-sleep`。
#
# **每一則都必須帶 selftest 鉤子，或在送出前就被拒絕**（HOME 不隔離憑證，見 codex-call-json-schema.bats 檔頭）。
# 兩個 key 變數在 setup 一律清掉，需要時逐則用 `env` 給假值；假值是本檔自己編的字串，不是真的 key。

bats_require_minimum_version 1.5.0

setup() {
  unset SETUP_DONE BASE                      # #152：外部環境帶進來的同名變數不算數
  BIN="${BATS_TEST_DIRNAME}/../bin/codex-call"
  [ "$(uname)" = "Darwin" ] && [ -x /usr/bin/swift ] \
    || skip "needs macOS + Xcode CLT swift (codex-call is a #!/usr/bin/swift script)"
  T="$BATS_TEST_TMPDIR"
  export HOME_ORIG="$HOME"
  export HOME="$T/home"; mkdir -p "$HOME"     # 只隔離 run base；憑證不隨 $HOME（見檔頭）
  BASE="$HOME/.cache/codex-call/runs"
  SETUP_DONE=1
  unset CODEX_API_KEY OPENAI_API_KEY
  FAKE_KEY="fake-key-for-tests-0123456789abcdef"
  OTHER_KEY="other-fake-key-zyxwvutsrqponmlk"
}

teardown() {
  # #152：bats 在 setup 裡 skip 之後照樣跑 teardown；那時 BASE 與 HOME_ORIG 沒設（或是外部環境的值）
  [ -n "${SETUP_DONE:-}" ] || return 0
  if [ -d "$BASE" ]; then
    for d in "$BASE"/*/; do
      [ -d "$d" ] || continue
      "$BIN" --abort "$(basename "$d")" >/dev/null 2>&1 || true
    done
  fi
  export HOME="$HOME_ORIG"
}

pyjson() { local code="$1"; shift; python3 -c "import json,sys; d=json.load(sys.stdin); $code" "$@"; }
request() { "$BIN" --output "$T/out.md" --model m --effort e --_selftest-request "$@"; }
payload() { "$BIN" --output "$T/out.md" --model m --effort e --_selftest-payload "$@"; }
stream()  { "$BIN" --output "$T/out.md" --model m --effort e --_selftest-stream "$@"; }
httperr() { "$BIN" --_selftest-http-error "$@"; }

sse() {
  local f="$1"; shift
  : >"$f"
  local e
  for e in "$@"; do printf 'event: x\ndata: %s\n\n' "$e" >>"$f"; done
}

DELTA='{"type":"response.output_text.delta","delta":"hello"}'
DONE_USAGE='{"type":"response.completed","response":{"status":"completed","usage":{"input_tokens":10,"input_tokens_details":{"cached_tokens":4},"output_tokens":20,"output_tokens_details":{"reasoning_tokens":8},"total_tokens":30}}}'
DONE_BARE='{"type":"response.completed","response":{"status":"completed"}}'
DONE_PARTIAL='{"type":"response.completed","response":{"status":"completed","usage":{"input_tokens":3,"output_tokens":5}}}'
DONE_CACHE_WRITE='{"type":"response.completed","response":{"status":"completed","usage":{"input_tokens":10,"input_tokens_details":{"cached_tokens":4,"cache_write_tokens":6},"output_tokens":20,"output_tokens_details":{"reasoning_tokens":8}}}}'
DONE_CACHE_WRITE_0='{"type":"response.completed","response":{"status":"completed","usage":{"input_tokens":10,"input_tokens_details":{"cached_tokens":4,"cache_write_tokens":0},"output_tokens":20,"output_tokens_details":{"reasoning_tokens":8}}}}'

wait_terminal() {  # $1=id → 設 POLL_OUT / POLL_ERR / POLL_RC
  for _ in $(seq 1 80); do
    if POLL_OUT=$("$BIN" --poll "$1" 2>"$T/poll.err"); then POLL_RC=0; else POLL_RC=$?; fi
    POLL_ERR=$(cat "$T/poll.err")
    [ "$POLL_OUT" = "RUNNING" ] || return 0
    sleep 0.25
  done
  return 1
}

# ── 預設：不帶 --auth 時請求不變 ───────────────────────────────────────────────

@test "no --auth: the request goes to chatgpt.com with the six headers it always had" {
  run --separate-stderr request "hi"
  [ "$status" -eq 0 ]
  run pyjson 'print(d["url"], d["method"], d["auth"], d["key_source"])' <<<"$output"
  [ "$output" = "https://chatgpt.com/backend-api/codex/responses POST chatgpt none" ]
}

@test "no --auth: header names are exactly the pre-#112 set" {
  run --separate-stderr request "hi"
  [ "$status" -eq 0 ]
  run pyjson 'print(",".join(sorted(k.lower() for k in d["headers"])))' <<<"$output"
  [ "$output" = "accept,authorization,chatgpt-account-id,content-type,openai-beta,originator" ]
}

@test "no --auth: fixed header values are unchanged" {
  run --separate-stderr request "hi"
  [ "$status" -eq 0 ]
  run pyjson 'h={k.lower():v for k,v in d["headers"].items()}; print(h["openai-beta"], h["originator"], h["content-type"], h["accept"])' <<<"$output"
  [ "$output" = "responses=experimental codex_cli_rs application/json text/event-stream" ]
}

@test "--auth chatgpt is the same request as no flag" {
  run --separate-stderr request "hi"
  base="$output"
  run --separate-stderr request --auth chatgpt "hi"
  [ "$status" -eq 0 ]
  [ "$output" = "$base" ]
}

@test "a key in the environment does not select the API route" {
  run --separate-stderr env OPENAI_API_KEY="$FAKE_KEY" CODEX_API_KEY="$OTHER_KEY" "$BIN" --output "$T/out.md" --model m --effort e --_selftest-request "hi"
  [ "$status" -eq 0 ]
  [[ "$output" != *"$FAKE_KEY"* ]]
  [[ "$output" != *"$OTHER_KEY"* ]]
  run pyjson 'print(d["url"], d["auth"], d["key_source"])' <<<"$output"
  [ "$output" = "https://chatgpt.com/backend-api/codex/responses chatgpt none" ]
}

@test "the request bodies of the two routes differ in one field: api-key leaves out reasoning.summary" {
  # 摘要本工具收到也不用；API 可能對沒有驗證過的組織拒絕這個欄位（#112）。
  run --separate-stderr payload --service-tier fast "hi"
  [ "$status" -eq 0 ]
  base="$output"
  run --separate-stderr env CODEX_API_KEY="$FAKE_KEY" "$BIN" --output "$T/out.md" --model m --effort e --_selftest-payload \
      --auth api-key --service-tier fast "hi"
  [ "$status" -eq 0 ]
  api="$output"
  run pyjson 'other = json.loads(sys.argv[1]); print(d["reasoning"].pop("summary"), "summary" in other["reasoning"], d == other)' "$api" <<<"$base"
  [ "$output" = "auto False True" ]
  output="$api"
  run pyjson 'print(d["store"], d["service_tier"])' <<<"$output"
  [ "$output" = "False priority" ]
}

# ── --auth api-key：端點、header、key 的來源 ───────────────────────────────────

@test "--auth api-key: the request goes to api.openai.com/v1/responses" {
  run --separate-stderr env CODEX_API_KEY="$FAKE_KEY" "$BIN" --output "$T/out.md" --model m --effort e --_selftest-request --auth api-key "hi"
  [ "$status" -eq 0 ]
  run pyjson 'print(d["url"], d["method"], d["auth"])' <<<"$output"
  [ "$output" = "https://api.openai.com/v1/responses POST api-key" ]
}

@test "--auth api-key: only Authorization, Content-Type and Accept are sent" {
  run --separate-stderr env CODEX_API_KEY="$FAKE_KEY" "$BIN" --output "$T/out.md" --model m --effort e --_selftest-request --auth api-key "hi"
  [ "$status" -eq 0 ]
  run pyjson 'print(",".join(sorted(k.lower() for k in d["headers"])))' <<<"$output"
  [ "$output" = "accept,authorization,content-type" ]
}

@test "--auth api-key: credentials come from the environment and auth.json is never read; the chatgpt route reads it" {
  # 鉤子跑的是真實呼叫用來選憑證的那個函式，只把「讀 auth.json」換成記錄被叫到（真的 auth.json 也不會被讀）。
  # 暫存 HOME 底下有沒有 .codex 證明不了這件事：AUTH_FILE 不隨 $HOME。
  run --separate-stderr request "hi"
  [ "$status" -eq 0 ]
  run pyjson 'print(d["reads_auth_json"])' <<<"$output"
  [ "$output" = "True" ]
  run --separate-stderr env CODEX_API_KEY="$FAKE_KEY" "$BIN" --output "$T/out.md" --model m --effort e --_selftest-request --auth api-key "hi"
  [ "$status" -eq 0 ]
  run pyjson 'print(d["reads_auth_json"])' <<<"$output"
  [ "$output" = "False" ]
  # 真實呼叫沒有第二個拿憑證的地方，否則上面證明的就不是它
  run awk '/^func streamCodex\(/,/^}/' "$BIN"
  [[ "$output" == *"try credentials(auth: authMode, signIn: SELFTEST_LOOPBACK == nil ? chatGPTSignIn : selftestSignIn)"* ]]
  [[ "$output" != *"loadAuthRaw"* ]]
  [[ "$output" != *"refreshIfNeeded"* ]]
}

@test "--auth api-key: the Authorization value carries the key's length, never the key" {
  run --separate-stderr env CODEX_API_KEY="$FAKE_KEY" "$BIN" --output "$T/out.md" --model m --effort e --_selftest-request --auth api-key "hi"
  [ "$status" -eq 0 ]
  [[ "$output" != *"$FAKE_KEY"* ]]
  [[ "$stderr" != *"$FAKE_KEY"* ]]
  run pyjson 'h={k.lower():v for k,v in d["headers"].items()}; print(h["authorization"])' <<<"$output"
  [ "$output" = "Bearer [${#FAKE_KEY} characters]" ]
}

@test "--auth api-key: CODEX_API_KEY wins over OPENAI_API_KEY" {
  run --separate-stderr env CODEX_API_KEY="$FAKE_KEY" OPENAI_API_KEY="${OTHER_KEY}-longer" "$BIN" --output "$T/out.md" --model m --effort e --_selftest-request --auth api-key "hi"
  [ "$status" -eq 0 ]
  run pyjson 'h={k.lower():v for k,v in d["headers"].items()}; print(d["key_source"], h["authorization"])' <<<"$output"
  [ "$output" = "CODEX_API_KEY Bearer [${#FAKE_KEY} characters]" ]
}

@test "--auth api-key: OPENAI_API_KEY is used when CODEX_API_KEY is absent" {
  run --separate-stderr env OPENAI_API_KEY="$OTHER_KEY" "$BIN" --output "$T/out.md" --model m --effort e --_selftest-request --auth api-key "hi"
  [ "$status" -eq 0 ]
  run pyjson 'print(d["key_source"])' <<<"$output"
  [ "$output" = "OPENAI_API_KEY" ]
}

@test "--auth api-key: an empty CODEX_API_KEY falls through to OPENAI_API_KEY" {
  run --separate-stderr env CODEX_API_KEY="" OPENAI_API_KEY="$OTHER_KEY" "$BIN" --output "$T/out.md" --model m --effort e --_selftest-request --auth api-key "hi"
  [ "$status" -eq 0 ]
  run pyjson 'print(d["key_source"])' <<<"$output"
  [ "$output" = "OPENAI_API_KEY" ]
}

# ── 沒有 key：送出前就失敗 ─────────────────────────────────────────────────────

@test "--auth api-key with no key: fails before anything is sent, naming both variables" {
  # 帶鉤子：HOME 不隔離憑證，所以萬一檢查退化成走 ChatGPT 那條路，也不能讀到真的 auth.json、送出真的請求。
  run --separate-stderr request --model m --effort e --auth api-key "hi"
  [ "$status" -ne 0 ]
  [ -z "$output" ]
  [[ "$stderr" == *"CODEX_API_KEY"* ]]
  [[ "$stderr" == *"OPENAI_API_KEY"* ]]
  [[ "$stderr" == *"nothing was sent"* ]]
  [ ! -e "$T/out.md" ]
}

@test "--auth api-key with only empty values: counts as no key" {
  run --separate-stderr env CODEX_API_KEY="" OPENAI_API_KEY="   " "$BIN" --output "$T/out.md" --model m --effort e --_selftest-request --auth api-key "hi"
  [ "$status" -ne 0 ]
  [ -z "$output" ]
  [[ "$stderr" == *"CODEX_API_KEY"* ]]
}

@test "--auth api-key with no key and --detach: no run is created" {
  run --separate-stderr "$BIN" --detach --model m --effort e --_selftest-sleep 1 --auth api-key "hi"
  [ "$status" -ne 0 ]
  [ -z "$output" ]
  [[ "$stderr" == *"OPENAI_API_KEY"* ]]
  [ ! -d "$BASE" ] || [ -z "$(ls -A "$BASE")" ]
}

@test "--auth api-key: a key with whitespace inside is refused without being printed" {
  run --separate-stderr env CODEX_API_KEY="bad key value-98765" "$BIN" --output "$T/out.md" --model m --effort e --_selftest-request --auth api-key "hi"
  [ "$status" -ne 0 ]
  [ -z "$output" ]
  [[ "$stderr" == *"CODEX_API_KEY"* ]]
  [[ "$stderr" != *"value-98765"* ]]
  # 頭尾的空白與換行不算：從檔案讀出來的 key 常帶一個換行
  run env CODEX_API_KEY=" $FAKE_KEY"$'\n' "$BIN" --output "$T/out.md" --model m --effort e --_selftest-request --auth api-key "hi"
  [ "$status" -eq 0 ]
  [[ "$output" == *"Bearer [${#FAKE_KEY} characters]"* ]]
}

# ── 旗標本身 ───────────────────────────────────────────────────────────────────

@test "--auth with an unknown value is refused and the value is not echoed" {
  run --separate-stderr "$BIN" --output "$T/out.md" --model m --effort e --_selftest-request --auth "$FAKE_KEY" "hi"
  [ "$status" -ne 0 ]
  [ -z "$output" ]
  [[ "$stderr" == *"--auth must be chatgpt or api-key"* ]]
  [[ "$stderr" != *"$FAKE_KEY"* ]]
}

@test "--auth=<value>, or any unknown --flag=<value>, is refused without printing the value" {
  run --separate-stderr request "--auth=$FAKE_KEY" "hi"
  [ "$status" -ne 0 ]
  [ -z "$output" ]
  [[ "$stderr" == *"--auth takes its value as a separate argument"* ]]
  [[ "$stderr" != *"$FAKE_KEY"* ]]
  run --separate-stderr request "--api-key=$FAKE_KEY" "hi"
  [ "$status" -ne 0 ]
  [ -z "$output" ]
  [[ "$stderr" == *"unknown option: --api-key ("* ]]
  [[ "$stderr" != *"$FAKE_KEY"* ]]
}

@test "an extra positional argument next to --auth is refused without being printed" {
  # 把 api-key 當成後面要接 key 的旗標；三種順序都不能把 key 印出來
  export CODEX_API_KEY="$OTHER_KEY"
  run --separate-stderr request "hi" --auth api-key "$FAKE_KEY"
  [ "$status" -ne 0 ]
  [ -z "$output" ]
  [[ "$stderr" == *"unexpected positional argument"* ]]
  [[ "$stderr" != *"$FAKE_KEY"* ]]
  run --separate-stderr request "hi" "$FAKE_KEY" --auth api-key
  [ "$status" -ne 0 ]
  [[ "$stderr" == *"unexpected positional argument"* ]]
  [[ "$stderr" != *"$FAKE_KEY"* ]]
  run --separate-stderr request --auth api-key -- "hi" "$FAKE_KEY"
  [ "$status" -ne 0 ]
  [[ "$stderr" == *"unexpected positional argument"* ]]
  [[ "$stderr" != *"$FAKE_KEY"* ]]
}

@test "--auth given twice is refused" {
  run --separate-stderr "$BIN" --output "$T/out.md" --model m --effort e --_selftest-request --auth chatgpt --auth chatgpt "hi"
  [ "$status" -ne 0 ]
  [[ "$stderr" == *"--auth given more than once"* ]]
}

@test "--auth with --poll is refused" {
  run --separate-stderr "$BIN" --poll AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA --auth api-key
  [ "$status" -ne 0 ]
  [[ "$stderr" == *"--auth is only supported for a new request"* ]]
}

@test "--help documents --auth and both variables" {
  run "$BIN" --help
  [ "$status" -eq 0 ]
  [[ "$output" == *"--auth chatgpt|api-key"* ]]
  [[ "$output" == *"CODEX_API_KEY"* ]]
  [[ "$output" == *"OPENAI_API_KEY"* ]]
}

# ── key 不落地 ─────────────────────────────────────────────────────────────────

@test "foreground with a key: the value is in no output, no stderr and no file" {
  sse "$T/ok.sse" "$DELTA" "$DONE_USAGE"
  run --separate-stderr env CODEX_API_KEY="$FAKE_KEY" "$BIN" --output "$T/out.md" --model m --effort e --_selftest-stream "$T/ok.sse" --auth api-key "hi"
  [ "$status" -eq 0 ]
  [[ "$output" != *"$FAKE_KEY"* ]]
  [[ "$stderr" != *"$FAKE_KEY"* ]]
  [ "$(cat "$T/out.md")" = "hello" ]
  run grep -rF -- "$FAKE_KEY" "$T"
  [ "$status" -eq 1 ]
}

@test "--detach with a key: the value is in no run file and not on the worker's argv; meta.json records only the route" {
  run --separate-stderr env CODEX_API_KEY="$FAKE_KEY" "$BIN" --detach --model m --effort e --_selftest-sleep 20 --auth api-key "hi"
  [ "$status" -eq 0 ]
  id="$output"
  [[ "$id" =~ ^[A-Za-z0-9]{32}$ ]]
  [[ "$stderr" != *"$FAKE_KEY"* ]]
  run grep -rF -- "$FAKE_KEY" "$HOME"
  [ "$status" -eq 1 ]
  run bash -c 'ps -axww -o args= | grep -F -- "$1" | grep -v "grep -F"' _ "$FAKE_KEY"
  [ -z "$output" ]
  run python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["auth"])' "$BASE/$id/meta.json"
  [ "$output" = "api-key" ]
  run "$BIN" --abort "$id"
  [ "$status" -eq 0 ]
}

@test "--detach without --auth records the chatgpt route" {
  run --separate-stderr "$BIN" --detach --model m --effort e --_selftest-sleep 20 "hi"
  [ "$status" -eq 0 ]
  id="$output"
  run python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["auth"])' "$BASE/$id/meta.json"
  [ "$output" = "chatgpt" ]
  run "$BIN" --abort "$id"
  [ "$status" -eq 0 ]
}

@test "worker: an unknown auth value in meta.json fails the run instead of sending on another route" {
  # prelock-sleep 讓 worker 在讀 meta 之前停 4 秒；detach 在這段時間內還沒返回，所以放到背景再改檔。
  "$BIN" --detach --model m --effort e --_selftest-sleep 0 --_selftest-prelock-sleep 4 --output "$T/w.out" "hi" >"$T/id.txt" 2>"$T/detach.err" &
  dpid=$!
  meta=""
  for _ in $(seq 1 100); do
    meta=$(ls "$BASE"/*/meta.json 2>/dev/null | head -1 || true)
    [ -n "$meta" ] && break
    sleep 0.05
  done
  [ -n "$meta" ]
  # meta.json 不是原子寫入：讀到一半就重讀，最多 2 秒
  python3 -c 'import json,os,sys,time
p=sys.argv[1]
for _ in range(40):
    try:
        d=json.load(open(p)); break
    except ValueError:
        time.sleep(0.05)
else:
    sys.exit("meta.json never became readable")
d["auth"]="something-else"
with open(p+".new","w") as f: json.dump(d,f)
os.replace(p+".new",p)' "$meta"
  wait "$dpid"
  id=$(cat "$T/id.txt")
  [[ "$id" =~ ^[A-Za-z0-9]{32}$ ]]
  wait_terminal "$id"
  [ "$POLL_RC" -eq 2 ]
  [[ "$POLL_OUT" == "FAILED 1 meta.json auth is not chatgpt or api-key" ]]
  [ ! -s "$T/w.out" ]
}

# ── 用量行 ─────────────────────────────────────────────────────────────────────

@test "usage: a terminal event with usage prints the four numbers" {
  sse "$T/u.sse" "$DELTA" "$DONE_USAGE"
  run --separate-stderr stream "$T/u.sse" "hi"
  [ "$status" -eq 0 ]
  [[ "$stderr" == *"[codex-call] usage input=10 cached_input=4 output=20 reasoning=8"* ]]
  [[ "$stderr" != *"usage unknown"* ]]
}

@test "usage: a terminal event without usage prints 'usage unknown'" {
  sse "$T/n.sse" "$DELTA" "$DONE_BARE"
  run --separate-stderr stream "$T/n.sse" "hi"
  [ "$status" -eq 0 ]
  [[ "$stderr" == *"[codex-call] usage unknown"* ]]
  [[ "$stderr" != *"usage input="* ]]
}

@test "usage: missing detail objects count as zero, not as unknown" {
  sse "$T/p.sse" "$DELTA" "$DONE_PARTIAL"
  run --separate-stderr stream "$T/p.sse" "hi"
  [ "$status" -eq 0 ]
  [[ "$stderr" == *"usage input=3 cached_input=0 output=5 reasoning=0"* ]]
}

@test "usage: cache_write is printed when the response has it, zero included, and left out when it does not" {
  local line='[codex-call] usage input=10 cached_input=4 output=20 reasoning=8'
  sse "$T/w.sse" "$DELTA" "$DONE_CACHE_WRITE"
  run --separate-stderr stream "$T/w.sse" "hi"
  [ "$status" -eq 0 ]
  grep -qxF -- "$line cache_write=6" <<<"$stderr"
  sse "$T/z.sse" "$DELTA" "$DONE_CACHE_WRITE_0"
  run --separate-stderr stream "$T/z.sse" "hi"
  [ "$status" -eq 0 ]
  grep -qxF -- "$line cache_write=0" <<<"$stderr"
  sse "$T/u.sse" "$DELTA" "$DONE_USAGE"
  run --separate-stderr stream "$T/u.sse" "hi"
  [ "$status" -eq 0 ]
  grep -qxF -- "$line" <<<"$stderr"
}

@test "usage: printed on both routes" {
  sse "$T/u.sse" "$DELTA" "$DONE_USAGE"
  run --separate-stderr env OPENAI_API_KEY="$FAKE_KEY" "$BIN" --output "$T/out.md" --model m --effort e --_selftest-stream "$T/u.sse" --auth api-key "hi"
  [ "$status" -eq 0 ]
  [[ "$stderr" == *"usage input=10 cached_input=4 output=20 reasoning=8"* ]]
}

@test "usage: no stream completion event at all is 'usage unknown'" {
  sse "$T/d.sse" "$DELTA"
  run --separate-stderr stream "$T/d.sse" "hi"
  [[ "$stderr" == *"usage unknown"* ]]
}

@test "usage: --poll repeats the worker's usage line on stderr when it reports DONE; stdout stays one token" {
  run --separate-stderr "$BIN" --detach --model m --effort e --_selftest-sleep 0 --_selftest-usage "hi"
  [ "$status" -eq 0 ]
  id="$output"
  wait_terminal "$id"
  [ "$POLL_RC" -eq 0 ]
  [ "$POLL_OUT" = "DONE $BASE/$id.out.md" ]
  [[ "$POLL_ERR" == *"[codex-call] usage input=11 cached_input=5 output=13 reasoning=7"* ]]
}

@test "usage: a run whose worker logged no usage line adds nothing to --poll's stderr" {
  run --separate-stderr "$BIN" --detach --model m --effort e --_selftest-sleep 0 "hi"
  [ "$status" -eq 0 ]
  id="$output"
  wait_terminal "$id"
  [ "$POLL_RC" -eq 0 ]
  [ "$POLL_OUT" = "DONE $BASE/$id.out.md" ]
  [[ "$POLL_ERR" != *"usage"* ]]
}

# 已經跑完、還沒回報的一個 run：worker 在 worker.log 寫了用量行、已釋放鎖。印 id。
finished_run() {
  local id
  id=$("$BIN" --detach --model m --effort e --_selftest-sleep 0 --_selftest-usage "hi") || return 1
  for _ in $(seq 1 80); do [ -e "$BASE/$id/status" ] && break; sleep 0.25; done
  [ -e "$BASE/$id/status" ] && echo "$id"
}

@test "usage: --poll repeats a line that carries cache_write, and no line with anything after it" {
  id=$(finished_run)
  sed -i.bak 's/reasoning=7$/reasoning=7 cache_write=9/' "$BASE/$id/worker.log"
  wait_terminal "$id"
  [ "$POLL_OUT" = "DONE $BASE/$id.out.md" ]
  grep -qxF '[codex-call] usage input=11 cached_input=5 output=13 reasoning=7 cache_write=9' <<<"$POLL_ERR"

  id=$(finished_run)
  sed -i.bak 's/reasoning=7$/reasoning=7 cache_write=9 and more/' "$BASE/$id/worker.log"
  wait_terminal "$id"
  [ "$POLL_OUT" = "DONE $BASE/$id.out.md" ]
  [[ "$POLL_ERR" != *"usage input"* ]]
}

@test "usage: --abort of a finished run repeats its usage once, in the spent line; stdout stays one token" {
  id=$(finished_run)
  run --separate-stderr "$BIN" --abort "$id"
  [ "$status" -eq 0 ]
  [ "$output" = "ABORTED" ]
  [[ "$stderr" == *" usage input=11 cached_input=5 output=13 reasoning=7" ]]
  [ "$(grep -c "usage " <<<"$stderr")" -eq 1 ]
}

@test "usage: --force-reap of a finished run repeats its usage line on stderr; stdout stays one token" {
  id=$(finished_run)
  run --separate-stderr "$BIN" --force-reap "$id"
  [ "$status" -eq 0 ]
  [ "$output" = "REAPED $BASE/$id.out.md" ]
  [[ "$stderr" == *"[codex-call] usage input=11 cached_input=5 output=13 reasoning=7"* ]]
}

@test "usage: --abort of a run that was stopped mid-call has no usage to repeat" {
  id=$("$BIN" --detach --model m --effort e --_selftest-sleep 30 --_selftest-usage "hi")
  run --separate-stderr "$BIN" --abort "$id"
  [ "$status" -eq 0 ]
  [ "$output" = "ABORTED" ]
  [[ "$stderr" == *" usage unknown" ]]
}

@test "--_selftest-usage requires --_selftest-sleep" {
  run "$BIN" --output "$T/out.md" --model m --effort e --_selftest-usage "hi"
  [ "$status" -ne 0 ]
  [[ "$output" == *"--_selftest-usage requires --_selftest-sleep"* ]]
}

# ── 非 200 的訊息 ──────────────────────────────────────────────────────────────

@test "http error, chatgpt route: the message is what it was before #112" {
  run httperr 429 '{"error":{"code":"rate_limit_exceeded","type":"requests","message":"limit"}}'
  [ "$status" -eq 0 ]
  [ "$output" = 'HTTP 429: {"error":{"code":"rate_limit_exceeded","type":"requests","message":"limit"}}' ]
}

# 印出 `<重置時間的 Unix 秒>|<時間以外的整句>`；訊息裡的時間是本機時區，所以換回 Unix 秒再比。
quota_note() {
  python3 -c 'import datetime, re, sys
m = re.match(r"(.*); resets (\S+)( \(in \d+ h \d+ min\))?\. (.*)", sys.argv[1], re.S)
t = datetime.datetime.fromisoformat(m[2].replace("Z", "+00:00"))
print("%d|%s|%s|%s" % (t.timestamp(), m[1], (m[3] or "").strip(), m[4]))' "$1"
}
QUOTA_TAIL='--auth api-key uses an OpenAI API key instead (billed separately; codex-call never switches by itself). Backend: '

# #123：兩種要分得出來的失敗——429（用量用完）與 401（登入失效）——在兩條路上都要模擬到
@test "http error, chatgpt route 401: the status and the backend's own wording reach the caller" {
  run httperr 401 '{"error":{"code":"token_expired","type":"invalid_request_error","message":"sign in again"}}'
  [ "$status" -eq 0 ]
  [ "$output" = 'HTTP 401: {"error":{"code":"token_expired","type":"invalid_request_error","message":"sign in again"}}' ]
}

@test "http error, chatgpt route: a used-up quota says when it resets and names --auth api-key (#112)" {
  local at=4102444800 body                       # 2100-01-01T00:00:00Z
  body='{"error":{"type":"usage_limit_reached","message":"The usage limit has been reached","plan_type":"pro","resets_at":4102444800,"resets_in_seconds":97200}}'
  run httperr 429 "$body"
  [ "$status" -eq 0 ]
  run quota_note "$output"
  [[ "$output" == "$at|HTTP 429: usage_limit_reached — ChatGPT quota used up|(in "*" min)|$QUOTA_TAIL$body" ]]
  # 舊的後端在同一欄送 RFC 3339 字串，更早只有 resets_in_seconds
  run httperr 429 '{"error":{"code":"usage_limit_reached","resets_at":"2100-01-01T00:00:00Z"}}'
  run quota_note "$output"
  [[ "$output" == "$at|"* ]]
  run httperr 429 '{"error":{"type":"usage_limit_reached","resets_in_seconds":97230}}'
  [[ "$output" == *"(in 27 h 0 min). "* ]]
}

@test "http error, chatgpt route: a used-up quota without a usable reset time says so; api-key gets no such note" {
  local e
  for e in '"x":1' '"resets_at":-5' '"resets_at":1e300' '"resets_at":"soon"' '"resets_in_seconds":-1' '"resets_at":null,"resets_in_seconds":1e300'; do
    run httperr 429 '{"error":{"type":"usage_limit_reached",'"$e"'}}'
    [ "$status" -eq 0 ]
    [[ "$output" == "HTTP 429: usage_limit_reached — ChatGPT quota used up; the reply gave no reset time. $QUOTA_TAIL"* ]]
  done
  run env CODEX_API_KEY="$FAKE_KEY" "$BIN" --_selftest-http-error 429 '{"error":{"type":"usage_limit_reached","resets_at":4102444800}}' --auth api-key
  [[ "$output" == "HTTP 429 (error.code=none error.type=usage_limit_reached): {"* ]]
}

@test "stream error event, chatgpt route: a used-up quota gets the same note, and a background run keeps all of it" {
  sse "$T/q.sse" '{"type":"response.failed","response":{"error":{"code":"usage_limit_reached","message":"The usage limit has been reached","resets_at":4102444800}}}'
  run --separate-stderr stream "$T/q.sse" "hi"
  [ "$status" -eq 1 ]
  run quota_note "$stderr"
  [[ "$output" == "4102444800|error: usage_limit_reached — ChatGPT quota used up|"*"|${QUOTA_TAIL}The usage limit has been reached" ]]
  # status 行最多 300 bytes；提示本身要完整放得進去
  [ "$(printf '%s' "429 ${stderr#error: }" | wc -c)" -le 300 ]
}

@test "http error, api-key 401: says the key was rejected and does not mention codex login" {
  run env CODEX_API_KEY="$FAKE_KEY" "$BIN" --_selftest-http-error 401 '{"error":{"code":"invalid_api_key","type":"invalid_request_error","message":"Incorrect API key provided"}}' --auth api-key
  [ "$status" -eq 0 ]
  [[ "$output" == "HTTP 401: the API key was rejected (error.code=invalid_api_key error.type=invalid_request_error)"* ]]
  [[ "$output" != *"codex login"* ]]
}

@test "http error, api-key 429 rate limit: error.code and error.type are named up front" {
  run env CODEX_API_KEY="$FAKE_KEY" "$BIN" --_selftest-http-error 429 '{"error":{"code":"rate_limit_exceeded","type":"requests","message":"slow down"}}' --auth api-key
  [ "$status" -eq 0 ]
  [[ "$output" == "HTTP 429 (error.code=rate_limit_exceeded error.type=requests): "* ]]
  [[ "$output" == *"slow down"* ]]
}

@test "http error, api-key 429 billing: distinguishable from a rate limit" {
  run env CODEX_API_KEY="$FAKE_KEY" "$BIN" --_selftest-http-error 429 '{"error":{"code":"credit_balance_exhausted","type":"insufficient_quota","message":"no credit"}}' --auth api-key
  [ "$status" -eq 0 ]
  [[ "$output" == "HTTP 429 (error.code=credit_balance_exhausted error.type=insufficient_quota): "* ]]
}

@test "http error, api-key 400 tier: the body's own wording is kept" {
  run env CODEX_API_KEY="$FAKE_KEY" "$BIN" --_selftest-http-error 400 '{"error":{"code":null,"type":"invalid_request_error","message":"Invalid service_tier argument"}}' --auth api-key
  [ "$status" -eq 0 ]
  [[ "$output" == "HTTP 400 (error.code=none error.type=invalid_request_error): "* ]]
  [[ "$output" == *"Invalid service_tier argument"* ]]
}

@test "http error, api-key: a body that is not JSON still gives a message" {
  run env CODEX_API_KEY="$FAKE_KEY" "$BIN" --_selftest-http-error 502 'Bad Gateway' --auth api-key
  [ "$status" -eq 0 ]
  [ "$output" = "HTTP 502 (error.code=none error.type=none): Bad Gateway" ]
}

@test "http error, api-key: a key echoed by the API is removed from the message" {
  run env CODEX_API_KEY="$FAKE_KEY" "$BIN" --_selftest-http-error 401 "{\"error\":{\"code\":\"invalid_api_key\",\"type\":\"invalid_request_error\",\"message\":\"Incorrect API key provided: $FAKE_KEY\"}}" --auth api-key
  [ "$status" -eq 0 ]
  [[ "$output" != *"$FAKE_KEY"* ]]
  [[ "$output" == *"[api key removed]"* ]]
  # key 後面黏一個組合記號：照字（grapheme cluster）比對的搜尋會漏掉它
  run env CODEX_API_KEY="$FAKE_KEY" "$BIN" --_selftest-http-error 401 "bad key $FAKE_KEY"$'\xcc\x81'" end" --auth api-key
  [ "$status" -eq 0 ]
  [[ "$output" != *"$FAKE_KEY"* ]]
  [[ "$output" == *"bad key [api key removed]"* ]]
}

@test "http error, api-key: error.code cannot carry control characters or spaces into the summary" {
  run env CODEX_API_KEY="$FAKE_KEY" "$BIN" --_selftest-http-error 429 '{"error":{"code":"a b\u001b[2Jc","type":"t"}}' --auth api-key
  [ "$status" -eq 0 ]
  [[ "$output" == "HTTP 429 (error.code=ab2Jc error.type=t): "* ]]
}

@test "http error, api-key: a key in error.code or error.type is removed from the summary too" {
  run env CODEX_API_KEY="$FAKE_KEY" "$BIN" --_selftest-http-error 400 "{\"error\":{\"code\":\"$FAKE_KEY\",\"type\":\"bad-$FAKE_KEY\",\"message\":\"m\"}}" --auth api-key
  [ "$status" -eq 0 ]
  [[ "$output" == "HTTP 400 (error.code=api-key-removed error.type=bad-api-key-removed): "* ]]
  [[ "$output" != *"$FAKE_KEY"* ]]
  # 比 80 字長的 key：先截斷再比對的話，前 80 字會照印
  local long="$FAKE_KEY$FAKE_KEY$FAKE_KEY$FAKE_KEY"
  run env CODEX_API_KEY="$long" "$BIN" --_selftest-http-error 400 "{\"error\":{\"code\":\"$long\"}}" --auth api-key
  [ "$status" -eq 0 ]
  [[ "$output" == "HTTP 400 (error.code=api-key-removed error.type=none): "* ]]
  [[ "$output" != *"$FAKE_KEY"* ]]
}

# ── 200 串流裡的錯誤事件 ───────────────────────────────────────────────────────

@test "stream error, api-key: a key echoed inside an error event is removed from the message" {
  sse "$T/e.sse" "{\"type\":\"error\",\"error\":{\"code\":\"x\",\"message\":\"bad key $FAKE_KEY\"}}"
  sse "$T/f.sse" "{\"type\":\"response.failed\",\"response\":{\"error\":{\"message\":\"bad key $FAKE_KEY\"}}}"
  export CODEX_API_KEY="$FAKE_KEY"
  for f in e f; do
    run --separate-stderr stream "$T/$f.sse" --auth api-key "hi"
    [ "$status" -ne 0 ]
    [[ "$stderr" == *"bad key [api key removed]"* ]]
    [[ "$stderr" != *"$FAKE_KEY"* ]]
  done
}

@test "stream error, api-key: error.code and error.type are named as in a non-200 answer; without them nothing is added" {
  # 速率限制與計費停用也可能在 200 之後才到；只有訊息時呼叫端分不出「等一下再試」與「停手」
  export CODEX_API_KEY="$FAKE_KEY"
  local event want
  while IFS='|' read -r event want; do
    sse "$T/e.sse" "$event"
    run --separate-stderr stream "$T/e.sse" --auth api-key "hi"
    [ "$status" -eq 1 ]
    [ "$stderr" = "error: $want" ] || { echo "$stderr"; return 1; }
  done <<'CASES'
{"type":"response.failed","response":{"error":{"code":"rate_limit_exceeded","message":"No."}}}|(error.code=rate_limit_exceeded error.type=none): No.
{"type":"error","code":null,"error":{"code":"rate_limit_exceeded","message":"No."}}|(error.code=rate_limit_exceeded error.type=none): No.
{"type":"error","code":"insufficient_quota","message":"No."}|(error.code=insufficient_quota error.type=none): No.
{"type":"error","error":{"type":"billing","message":null}}|(error.code=none error.type=billing): Codex error
{"type":"error","error":{"message":"No."}}|No.
CASES
}

@test "stream error, chatgpt route: the message is unchanged" {
  sse "$T/e.sse" '{"type":"error","error":{"code":"server_is_overloaded","message":"overloaded, try later"}}'
  run --separate-stderr stream "$T/e.sse" "hi"
  [ "$status" -ne 0 ]
  [ "$stderr" = "error: overloaded, try later" ]
}
