#!/usr/bin/env bats
# The whole request path of codex-call against a server on this machine: what the journal records, and that a journal
# that cannot be written never costs the caller the result (PsychQuant/codex-pro#72). No sign-in, no model, no network
# beyond 127.0.0.1: the two addresses and the home directory are replaced in a copy of the script.

setup_file() {
  [ "$(uname)" = Darwin ] && [ -x /usr/bin/swiftc ] || return 0
  export W="$BATS_FILE_TMPDIR"
  cat >"$W/server.py" <<'PY'
import http.server, json, socketserver, sys, time
def ev(d): return ("data: " + json.dumps(d) + "\n\n").encode()
CREATED = ev({"type": "response.created", "response": {"id": "resp_a"}})
TEXT = ev({"type": "response.output_text.delta", "delta": "hello"})
def completed(usage='{"input_tokens":5,"output_tokens":4,"total_tokens":9}', rid="resp_a"):
    return b'data: {"type":"response.completed","response":{"id":"' + rid.encode() + b'","usage":' + usage.encode() + b'}}\n\n'
LIMITS = b"".join(ev({"type": "codex.rate_limits", **name, "rate_limits": {"primary": {"used_percent": used, "window_minutes": 300, "reset_at": 170}}})
                  for name, used in (({"metered_limit_name": None, "limit_name": "codex_other"}, 88), ({"limit_name": "Codex Spark"}, 77), ({}, True), ({}, 13)))
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def do_POST(self):
        mode = json.loads(self.rfile.read(int(self.headers["content-length"])))["input"][0]["content"][0]["text"]
        self.send_response(429 if mode == "429" else 200)
        for k, v in (("Content-Type", "text/event-stream"), ("x-request-id", "req-1"), ("Connection", "close"),
                     ("x-codex-primary-used-percent", "12"), ("x-codex-primary-window-minutes", "300"), ("x-codex-primary-reset-at", "170")):
            self.send_header(k, v)
        self.end_headers()
        body = {"429": b'{"error":"x"}', "ok": CREATED + TEXT + completed(), "limits": CREATED + LIMITS + TEXT + completed(),
                "renamed": CREATED + TEXT + completed('{"input_tokens":5,"new_count":7}'),
                "infinite": CREATED + TEXT + completed('{"input_tokens":-1e400,"total_tokens":9}'),
                "odd": CREATED + TEXT + completed('{"input_tokens":true,"output_tokens":1.5,"total_tokens":-3,"a b":1,"c d":2}'),
                "many": CREATED + TEXT + completed(json.dumps({f"new_{n:02}": n for n in range(25, 0, -1)})),
                "list": CREATED + TEXT + completed("[1]"), "ids": CREATED + TEXT + completed(rid="resp_b"),
                "hang": CREATED + TEXT, "slow": CREATED + TEXT}[mode]
        try:
            self.wfile.write(body); self.wfile.flush()
            if mode == "hang": time.sleep(30)
            if mode == "slow": time.sleep(4); self.wfile.write(completed())
        except OSError: pass
        self.close_connection = True
class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
server = S(("127.0.0.1", 0), H)
print(server.server_address[1], flush=True)
server.serve_forever()
PY
  python3 "$W/server.py" >"$W/port" 3>&- & echo $! >"$W/server.pid"
  for _ in $(seq 50); do [ -s "$W/port" ] && break; sleep 0.1; done
  python3 - "$BATS_TEST_DIRNAME/../bin/codex-call" "$W" "$(cat "$W/port")" <<'PY'
import base64, json, sys, time
from pathlib import Path
source, work, port = Path(sys.argv[1]).read_text(), Path(sys.argv[2]), sys.argv[3]
def swap(text, old, new):
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new)
text = source.split("\n", 1)[1]
text = swap(text, "let HOME_DIR = FileManager.default.homeDirectoryForCurrentUser", 'let HOME_DIR = URL(fileURLWithPath: String(cString: getenv("TEST_HOME")))')
text = swap(text, 'ProcessInfo.processInfo.environment["HOME"] ?? NSHomeDirectory()', 'String(cString: getenv("TEST_HOME"))')
text = swap(text, '"https://chatgpt.com/backend-api/codex/responses"', f'"http://127.0.0.1:{port}/r"')
text = swap(text, '"https://auth.openai.com/oauth/token"', f'"http://127.0.0.1:{port}/t"')
text = swap(text, "guard fsync(fd) == 0", 'if let s = getenv("TEST_SLOW") { sleep(UInt32(String(cString: s)) ?? 0) }; guard fsync(fd) == 0')
# the worker of --detach: the copy is compiled, so it starts itself and not swift with a script
text = swap(text, 'URL(fileURLWithPath: "/usr/bin/swift")', "URL(fileURLWithPath: scriptRealPath())")
text = swap(text, '[scriptRealPath(), "--_worker", id]', '["--_worker", id]')
assert "https://" not in text
(work / "main.swift").write_text(text)
payload = base64.urlsafe_b64encode(json.dumps({"exp": int(time.time()) + 10**7}).encode()).decode().rstrip("=")
(work / "auth.json").write_text(json.dumps({"tokens": {"access_token": f"x.{payload}.x", "refresh_token": "r", "account_id": "PRIVATE_ACCOUNT"}}))
PY
  /usr/bin/swiftc -swift-version 5 -o "$W/codex-call" "$W/main.swift"
}

teardown_file() { [ ! -s "${W:-/nonexistent}/server.pid" ] || kill "$(cat "$W/server.pid")" 2>/dev/null || true; }

setup() {
  [ "$(uname)" = Darwin ] && [ -x /usr/bin/swiftc ] || skip "needs macOS and Swift"
  export TEST_HOME="$BATS_TEST_TMPDIR/home"
  mkdir -p "$TEST_HOME/.codex"; cp "$W/auth.json" "$TEST_HOME/.codex/auth.json"; chmod 600 "$TEST_HOME/.codex/auth.json"
  J="$TEST_HOME/.codex-call-usage"; OUT="$BATS_TEST_TMPDIR/out.md"
}

call() { "$W/codex-call" --model m-1 --effort low --output "$OUT" "$@"; }

# records <python expression over `r`, a list of records>: fails when it is false
records() {
  python3 - "$J" "$1" <<'PY'
import json, sys
from pathlib import Path
files = sorted(Path(sys.argv[1]).rglob("*.json"))
text = b"".join(f.read_bytes() for f in files)
assert b"PRIVATE" not in text and b"hello" not in text and b"refresh" not in text
assert all(f.stat().st_mode & 0o777 == 0o600 for f in files), "file modes"
r = [json.loads(f.read_bytes()) for f in files]
def one(kind): (row,) = [x for x in r if x["kind"] == kind]; return row
assert eval(sys.argv[2]), json.dumps(r, indent=1)
PY
}

# detached <arguments>: starts a background run and sets $id
detached() {
  run "$W/codex-call" --detach --model m-1 --effort low "$@"
  [ "$status" -eq 0 ]
  id="$(printf '%s\n' "$output" | grep -oE '[A-Za-z0-9]{32}' | head -1)"; [ -n "$id" ]
}

@test "usage: a completed request leaves start, header, terminal and end under one attempt" {
  call --usage-task t1 --usage-round 2 ok
  [ "$(cat "$OUT")" = hello ]
  records 'sorted(x["kind"] for x in r) == ["end", "header", "start", "terminal"] and len({x["attempt_id"] for x in r}) == 1'
  records 'one("terminal")["usage"] == {"input_tokens": 5, "output_tokens": 4, "total_tokens": 9} and one("end")["status"] == "completed" and one("end")["http_status"] == 200'
  records '(one("start")["task"], one("start")["round"], one("start")["requested_model"], one("start")["requested_tier"]) == ("t1", "2", "m-1", "none")'
  records 'one("header")["rate_limits"] == {"limit_id": "codex", "primary": {"used_percent": 12, "window_minutes": 300, "resets_at": 170}} and one("header")["request_id"] == "req-1"'
  [ "$(stat -f %Lp "$J")" = 700 ]
}

@test "usage: 429 and a hard timeout are recorded, without a usage" {
  run call 429; [ "$status" -ne 0 ]
  records 'one("end")["status"] == "rate_limited" and not [x for x in r if x["kind"] == "terminal"]'
  J2="$J.first"; mv "$J" "$J2"
  run call --max-time 1 hang; [ "$status" -ne 0 ]
  records 'one("end")["status"] == "timeout" and one("end")["response_id"] == "resp_a" and not [x for x in r if x["kind"] == "terminal"]'
}

@test "usage: a journal that cannot be written costs neither the result nor the exit status, whatever stderr is" {
  mkdir "$J"; chmod 755 "$J"
  run call ok; [ "$status" -eq 0 ]; [ "$(cat "$OUT")" = hello ]; [[ "$output" == *"usage ledger: cannot"* ]]
  rm "$OUT"; call ok 2> >(exec true) || true; [ "$(cat "$OUT")" = hello ]
  rm "$OUT"; call renamed 2> >(exec true) || true; [ "$(cat "$OUT")" = hello ]
  rm "$OUT"; call ok 2>&- || true; [ "$(cat "$OUT")" = hello ]
}

@test "usage: when nobody reads stderr any more, a completed request still has all its records" {
  for n in 1 2 3; do
    call ok 2> >(exec true) || true
    records 'sorted(x["kind"] for x in r) == ["end", "header", "start", "terminal"]'
    [ -z "$(find "$J" -name '.*.tmp')" ]
    mv "$J" "$J.$n"
  done
}

@test "usage: a folder that is a link is refused" {
  mkdir -m 700 "$BATS_TEST_TMPDIR/elsewhere"; ln -s "$BATS_TEST_TMPDIR/elsewhere" "$J"
  run call ok; [ "$status" -eq 0 ]; [[ "$output" == *"usage ledger: cannot"* ]]
  [ -z "$(ls -A "$BATS_TEST_TMPDIR/elsewhere")" ]
}

@test "usage: a request that is stopped from outside has its start record" {
  "$W/codex-call" --model m-1 --effort low --output "$OUT" hang >/dev/null 2>&1 3>&- & pid=$!
  sleep 1.5; kill -9 "$pid"; wait "$pid" || true
  records 'one("start")["requested_model"] == "m-1" and not [x for x in r if x["kind"] == "end"]'
}

@test "usage: a value that cannot be stored is named" {
  "$W/codex-call" --model 'my model' --effort low --output "$OUT" ok
  records 'one("start")["rejected"] == ["requested_model"] and "requested_model" not in one("start")'
}

@test "usage: a slow disk does not turn a reply into a timeout" {
  TEST_SLOW=2 run call --max-time 5 ok
  [ "$status" -eq 0 ]; [ "$(cat "$OUT")" = hello ]
}

@test "usage: counts that are new, not finite or not an object are marked, and do not stop the call" {
  call renamed; records 'one("terminal")["usage"] == {"input_tokens": 5, "unrecognized": {"new_count": 7}}'
  mv "$J" "$J.1"; call infinite; [ "$(cat "$OUT")" = hello ]
  records 'one("terminal")["usage"] == {"total_tokens": 9, "unrecognized": {"input_tokens": None}}'
  mv "$J" "$J.3"; call odd
  records 'one("terminal")["usage"] == {"unrecognized": {"input_tokens": None, "output_tokens": None, "total_tokens": None, "(unnamed)": None}}'
  mv "$J" "$J.4"; call many
  records 'one("terminal")["usage"]["unrecognized"] == {f"new_{n:02}": n for n in range(1, 21)}'
  mv "$J" "$J.2"; call list; records 'one("terminal")["usage"] == {"unrecognized": {"usage": None}}'
}

@test "usage: two response ids leave the usage unknown and say so" {
  call ids; records 'one("end")["status"] == "conflicting_ids" and not [x for x in r if x["kind"] == "terminal"]'
}

@test "usage: a limit without a usable name is not taken for the main one" {
  call limits
  records 'sorted((x["rate_limits"].get("limit_id") or "-", x["rate_limits"]["primary"].get("used_percent")) for x in r if x["kind"] == "stream" and x["rate_limits"]["primary"].get("used_percent")) == [("-", 77), ("codex", 13), ("codex_other", 88)]'
  records 'all("reset_at" not in x["rate_limits"]["primary"] and x["rate_limits"]["primary"]["resets_at"] == 170 and x["rate_limits"]["primary"].get("used_percent") is not True for x in r if x["kind"] == "stream")'
}

@test "usage: --detach keeps the attempt and its records after the run is gone, and --poll says when a record was lost" {
  detached --usage-seat s1 ok
  run "$W/codex-call" --poll "$id" --wait 20; [ "$status" -eq 0 ]; [[ "$output" == *DONE* ]]
  records 'one("end")["status"] == "completed" and one("start")["seat"] == "s1"'
  run grep -rq "$id" "$J"; [ "$status" -ne 0 ]
  chmod 755 "$J"
  detached ok
  "$W/codex-call" --poll "$id" --wait 20 >"$BATS_TEST_TMPDIR/o" 2>"$BATS_TEST_TMPDIR/e"
  grep -q '^DONE' "$BATS_TEST_TMPDIR/o"; grep -q 'usage ledger: cannot' "$BATS_TEST_TMPDIR/e"
}

@test "usage: an aborted run ends as aborted" {
  detached slow; sleep 1
  run "$W/codex-call" --abort "$id"
  records 'one("end")["status"] == "aborted"'
}

@test "usage: a run past its deadline ends as timeout, and a force-reaped one as aborted" {
  detached --max-time 30 hang; sleep 1
  python3 - "$TEST_HOME/.cache/codex-call/runs/$id/meta.json" <<'PY'
import json, sys
meta = json.load(open(sys.argv[1])); meta.update(max_time=0, grace=0); json.dump(meta, open(sys.argv[1], "w"))
PY
  run "$W/codex-call" --poll "$id"; [[ "$output" == *TIMEOUT* ]]
  records 'one("end")["status"] == "timeout"'
  mv "$J" "$J.1"; detached --max-time 30 hang; sleep 1
  run "$W/codex-call" --force-reap "$id"
  records 'one("end")["status"] == "aborted"'
}

@test "usage: aborting a run that is already done does not change how its request ended" {
  detached ok; sleep 2
  run "$W/codex-call" --abort "$id"
  records 'one("end")["status"] == "completed"'
}

@test "usage: a worker that was killed ends as worker_lost when the run is polled" {
  detached slow; sleep 1
  pkill -9 -f -- "--_worker $id"; sleep 0.5
  run "$W/codex-call" --poll "$id"; [ "$status" -ne 0 ]
  records 'one("end")["status"] == "worker_lost"'
}

@test "usage: identifiers that look like a secret, a path or a run id are refused before anything is sent" {
  for bad in sk-abc ghp_0123456789 rt_abc xoxb-1 eyJabc a/b.md ABCDEFGHIJKLMNOPQRSTUVWXYZ012345 '#72' 'two words'; do
    run call --usage-task "$bad" ok
    [ "$status" -eq 1 ] || { echo "accepted: $bad"; false; }
    [[ "$output" == *"--usage-task"* ]]; [[ "$output" != *"$bad"* ]]
  done
  [ ! -e "$J" ]
}

@test "usage: the runtime in a record is the version of the plugin" {
  call ok
  version="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$BATS_TEST_DIRNAME/../.claude-plugin/plugin.json")"
  records "one('start')['runtime'] == '$version'"
}

@test "usage: a leftover of an interrupted write is removed after a day, and not before" {
  call ok; d="$(dirname "$(find "$J" -name '*.start.json')")"
  touch -t 202001010000 "$d/.old.tmp"; touch "$d/.new.tmp"
  call ok; [ ! -e "$d/.old.tmp" ]; [ -e "$d/.new.tmp" ]
}
