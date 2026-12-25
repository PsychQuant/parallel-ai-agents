#!/usr/bin/env bats
# codex-call `--json-schema` 的請求端強化（#94）：schema 檔的大小上限、報錯順序、以及 `--detach` 的 worker
# 從 meta.json 重建的請求仍帶著 schema 原文。其餘見 codex-call-json-schema.bats；拒答偵測見
# codex-call-backend-errors.bats。
#
# 不打真後端：每一則都帶 `--_selftest-*` 鉤子，或在送出前就被拒絕（HOME 不隔離憑證，見 codex-call-json-schema.bats 檔頭）。

bats_require_minimum_version 1.5.0

setup() {
  unset SETUP_DONE                           # #152：外部環境帶進來的同名變數不算數
  BIN="${BATS_TEST_DIRNAME}/../bin/codex-call"
  [ "$(uname)" = "Darwin" ] && [ -x /usr/bin/swift ] \
    || skip "needs macOS + Xcode CLT swift (codex-call is a #!/usr/bin/swift script)"
  T="$BATS_TEST_TMPDIR"
  export HOME_ORIG="$HOME"
  SETUP_DONE=1
  export HOME="$T/home"; mkdir -p "$HOME"     # 隔離 run base（不隔離憑證）
  BASE="$HOME/.cache/codex-call/runs"
  # property 順序刻意不是字母序
  printf '%s\n' '{"type":"object","properties":{"zeta":{"type":"string"},"alpha":{"type":"integer"}},"required":["zeta","alpha"],"additionalProperties":false}' >"$T/ordered.json"
  printf '{"type": \n' >"$T/broken.json"
}

teardown() {
  # #152：bats 在 setup 裡 skip 之後照樣跑 teardown；那時 HOME_ORIG 沒設（或是外部環境的值），不還原
  [ -n "${SETUP_DONE:-}" ] || return 0
  export HOME="$HOME_ORIG"
}

payload() { "$BIN" --output "$T/out.md" --model m --effort e --_selftest-payload "$@"; }

# 產生一份恰好 $2 bytes 的合法 schema（長度補在 description）
sized_schema() {
  python3 - "$1" "$2" <<'PY'
import sys
head, tail = b'{"type":"object","description":"', b'","properties":{},"required":[],"additionalProperties":false}'
open(sys.argv[1], "wb").write(head + b"x" * (int(sys.argv[2]) - len(head) - len(tail)) + tail)
PY
}

@test "--json-schema: a file of exactly 1 MiB is accepted, one byte more is refused before anything is sent" {
  sized_schema "$T/max.json" 1048576
  run --separate-stderr payload --json-schema "$T/max.json" "hello"
  [ "$status" -eq 0 ]
  sized_schema "$T/big.json" 1048577
  run --separate-stderr payload --json-schema "$T/big.json" "hello"
  [ "$status" -eq 4 ]
  [ -z "$output" ]
  [[ "$stderr" == *"--json-schema $T/big.json: larger than the 1 MiB limit (1048576 bytes)"* ]]
  # symlink 的大小是它自己的，不是目標的
  ln -s "$T/big.json" "$T/link.json"
  run --separate-stderr payload --json-schema "$T/link.json" "hello"
  [ "$status" -eq 4 ]
  [[ "$stderr" == *"larger than the 1 MiB limit"* ]]
}

@test "--json-schema: a UTF-16 or UTF-32 file is refused, not sent as text full of NULs" {
  local enc
  for enc in utf-16 utf-16-le utf-16-be utf-32-le; do
    python3 -c 'import sys; open(sys.argv[1], "wb").write("{\"type\":\"object\"}".encode(sys.argv[2]))' "$T/wide.json" "$enc"
    run --separate-stderr payload --json-schema "$T/wide.json" "hello"
    [ "$status" -eq 4 ]
    [ -z "$output" ]
    [[ "$stderr" == *"--json-schema $T/wide.json: "* ]]
  done
}

@test "--json-schema: --output and the prompt are reported missing before the schema is looked at" {
  run --separate-stderr "$BIN" --json-schema "$T/broken.json" "hello"
  [ "$status" -eq 4 ]
  [ "$stderr" = "error: --output is required" ]
  run --separate-stderr payload --json-schema "$T/broken.json" "  "
  [ "$status" -eq 4 ]
  [ "$stderr" = "error: empty prompt" ]
}

@test "worker: the request rebuilt from the meta.json --detach wrote carries the schema text unchanged" {
  # 真的 --detach 寫出 meta.json 與 prompt.txt（worker 走 selftest），再把它們放進一個新的 run、拿掉 selftest
  # 欄位，讓 worker 走送出請求的那條路；`--_selftest-payload` 在組好請求、讀憑證之前把它印出來。
  # 用 --auth api-key，而 worker 的環境沒有 key：鉤子若失效，結果是「沒有 API key」，不會發 HTTPS。
  run --separate-stderr env CODEX_API_KEY=fake-key-for-tests "$BIN" --detach --model m --effort e --_selftest-sleep 5 --auth api-key \
    --json-schema "$T/ordered.json" --instructions "be terse" "score this"
  [ "$status" -eq 0 ]
  id="$output"
  new="WorkerPayloadTest000000000000000"
  mkdir -m 700 "$BASE/$new"
  cp "$BASE/$id/prompt.txt" "$BASE/$new/"; : >"$BASE/$new/lock"; : >"$BASE/$new/claim"
  python3 - "$BASE/$id/meta.json" "$BASE/$new/meta.json" <<'PY'
import json, sys
m = {k: v for k, v in json.load(open(sys.argv[1])).items() if not k.startswith("selftest_")}
json.dump(m, open(sys.argv[2], "w"))
PY
  run --separate-stderr env -u CODEX_API_KEY -u OPENAI_API_KEY "$BIN" --_worker "$new" --_selftest-payload
  [ "$status" -eq 0 ]
  [ "$(cat "$BASE/$new/status")" = "0" ]
  raw="$(tr -d '\n' <"$T/ordered.json")"
  [[ "$output" == *"\"schema\":$raw"* ]]
  run python3 -c '
import json, sys
d = json.load(sys.stdin)
assert d["text"]["format"]["type"]=="json_schema" and d["text"]["format"]["strict"] is True, d["text"]
assert d["instructions"]=="be terse", d["instructions"]
assert d["input"][0]["content"][0]["text"]=="score this", d["input"]
print("ok")' <<<"$output"
  [ "$status" -eq 0 ]
  run "$BIN" --poll "$id" --wait 20
}
