#!/usr/bin/env bats
# Use the actual collector and journal. Replace the CLI entry point so that
# neither credentials nor an HTTP task are needed, even if the test fails.

@test "codex-call: receipts survive SSE packet boundaries without changing the output error" {
  [ "$(uname)" = Darwin ] && [ -x /usr/bin/swift ] || skip "needs macOS and Swift"
  local bin="$BATS_TEST_DIRNAME/../bin/codex-call" script="$BATS_TEST_TMPDIR/main.swift"
  python3 - "$bin" "$script" <<'PY'
from pathlib import Path
import sys
source = Path(sys.argv[1]).read_text()
home = "let HOME_DIR = FileManager.default.homeDirectoryForCurrentUser"
assert source.count("// MARK: - Main") == source.count(home) == 1
prefix = source.split("// MARK: - Main")[0]
assert home in prefix
Path(sys.argv[2]).write_text(prefix.replace(home, "let HOME_DIR = URL(fileURLWithPath: CommandLine.arguments[1])"))
PY
  cat >>"$script" <<'SWIFT'
func replay(_ name: String, _ chunks: [String], _ expected: String? = nil, timeout: Bool = false) {
    let collector = StreamCollector()
    collector.statusCode = 200
    let usage = UsageAttempt(id: name, accountId: "PRIVATE_ACCOUNT", model: "test",
                             effort: "low", tier: "fast", wire: nil, tags: [:])
    collector.usage = usage
    for chunk in chunks { collector.ingest(Data(chunk.utf8)) }
    let error = timeout ? NSError(domain: NSURLErrorDomain, code: NSURLErrorTimedOut) : nil
    collector.complete(transportError: error)
    usage.finish(error)
    usage.finish(hardTimeout: true)
    if !timeout { precondition((collector.streamError as NSError?)?.localizedDescription == expected) }
    precondition(collector.accumulated.isEmpty)
}
let blank = "\n\n"
let created = #"data: {"type":"response.created","response":{"id":"resp_a"}}"# + blank
let success = #"data: {"type":"response.completed","response":{"usage":{"total_tokens":100}}}"# + blank
let outer = #"data: {"type":"error","message":"outer"}"# + blank
let delta = #"data: {"type":"response.output_text.delta","delta":"PRIVATE_TEXT"}"# + blank
let failed = #"data: {"type":"response.failed","response":{"id":"resp_b","error":{"message":"inner"},"usage":{"total_tokens":7}}}"#
replay("first", [created + success + success])
replay("second", [created, success])
replay("timeout", [created], timeout: true)
replay("same", [outer + delta + failed + blank], "outer")
replay("split", [outer, failed + blank], "inner")
replay("trailing", [outer + failed], "outer")
replay("truncated", [outer + failed], timeout: true)
replay("conflict", [created + failed + blank], "inner")
UsageJournal.flush()
SWIFT
  /usr/bin/swift "$script" "$BATS_TEST_TMPDIR"
  python3 - "$BATS_TEST_TMPDIR/.codex-call-usage" <<'PY'
from pathlib import Path
import json, sys
root = Path(sys.argv[1])
def event(name, kind):
    (file,) = root.glob(f"*/{name}.{kind}.json"); return json.loads(file.read_bytes())
for name in ("first", "second"):
    row = event(name, "terminal")
    assert row["response_id"] == "resp_a" and row["usage"]["total_tokens"] == 100
    assert event(name, "end")["status"] == "completed"
for name in ("same", "split", "trailing"):
    row = event(name, "terminal")
    assert row["response_id"] == "resp_b" and row["usage"]["total_tokens"] == 7
    assert event(name, "end")["status"] == "failed"
for name in ("timeout", "truncated", "conflict"):
    assert not list(root.glob(f"*/{name}.terminal.json"))
assert event("timeout", "end")["response_id"] == "resp_a"
assert event("truncated", "end")["status"] == event("timeout", "end")["status"] == "timeout"
assert "response_id" not in event("conflict", "end") and event("conflict", "end")["status"] == "conflicting_ids"
assert all(b"PRIVATE" not in f.read_bytes() for f in root.rglob("*.json")) and len(list(root.rglob("*.json"))) >= 20
PY
}
