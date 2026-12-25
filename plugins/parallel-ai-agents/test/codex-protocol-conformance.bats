#!/usr/bin/env bats
# codex-protocol-conformance.py 的測試（#123）：從官方原始碼與 bin/codex-call 抽出協定清單、做集合比對，
# 以及把差異開成 issue。全部離線：官方原始碼用 fixtures/codex-protocol/ 的虛構檔（目錄形狀就是
# --cache 的形狀），`git` 與 `gh` 用 PATH 上的 stub，下載用 file:// 的 --raw-base。
#
# 沒給 --codex-call 時比的是真的 bin/codex-call，所以它的寫法改到抽取程式認不得時，這裡會紅。

bats_require_minimum_version 1.5.0

setup() {
  cd "$BATS_TEST_DIRNAME" || return 1
  TOOL="$BATS_TEST_DIRNAME/codex-protocol-conformance.py"
  CACHE="$BATS_TEST_TMPDIR/cache"
  cp -R fixtures/codex-protocol "$CACHE"
  CODEX="$CACHE/openai/codex/rust-v1.0.0/codex-rs"
  PLUGIN="$CACHE/openai/codex-plugin-cc/v1.0.0/plugins/codex/scripts/lib"
  STUBS="$BATS_TEST_TMPDIR/stubs"
  mkdir -p "$STUBS"
  # 不該有網路：沒有明確指定來源的下載一律失敗
  RAW="file://$BATS_TEST_TMPDIR/raw"
}

check() {
  run --separate-stderr python3 "$TOOL" check --codex-ref rust-v1.0.0 --plugin-ref v1.0.0 \
    --cache "$CACHE" --raw-base "$RAW" "$@"
}

# 把 $2 這個字面字串換成 $3（$1 是檔案）；沒換到就失敗，免得測試在沒有改動的檔案上通過
edit() {
  python3 - "$@" <<'PY'
import sys
path, old, new = sys.argv[1:]
text = open(path, encoding="utf-8").read()
assert text.count(old) == 1, f"{old!r} is in {path} {text.count(old)} times"
open(path, "w", encoding="utf-8").write(text.replace(old, new))
PY
}

# ── 比對 ──────────────────────────────────────────────────────────────────────

@test "codex-call contains everything the official client uses: exit 0, no difference listed" {
  check
  [ "$status" -eq 0 ]
  [[ "$output" == *"沒有差異"* ]]
  [[ "$output" == *"rust-v1.0.0"* ]]
  [[ "$output" != *"| \`"* ]]
}

@test "a new official request field, event, refresh field and tier are each listed with both locations: exit 3" {
  edit "$CODEX/codex-api/src/common.rs" "    pub model: String," $'    pub model: String,\n    pub brand_new: Option<HashMap<String, String>>,'
  edit "$CODEX/codex-api/src/sse/responses.rs" '        "response.failed" =>' $'        "response.brand_new" => return Ok(Some(ResponseEvent::New)),\n        "response.failed" =>'
  edit "$CODEX/login/src/oauth/client.rs" '            ("client_id", self.endpoint.client_id),' $'            ("client_id", self.endpoint.client_id),\n            ("brand_new", "x"),'
  edit "$CODEX/protocol/src/config_types.rs" 'Self::Flex => "flex",' 'Self::Flex => "flex", Self::New => "brand_new",'
  check
  [ "$status" -eq 3 ]
  [ "$(grep -c '^| `' <<<"$output")" -eq 4 ]
  line="$(grep -n 'pub brand_new' "$CODEX/codex-api/src/common.rs" | cut -d: -f1)"
  site="$(grep -n '^func buildRequestBody' ../bin/codex-call | cut -d: -f1)"
  row="$(grep -F '| `request:brand_new` |' <<<"$output")"
  [[ "$row" == *"https://github.com/openai/codex/blob/rust-v1.0.0/codex-rs/codex-api/src/common.rs#L$line"* ]]
  [[ "$row" == *"bin/codex-call"*"L$site"*"buildRequestBody"* ]]
  grep -qF '| `event:response.brand_new` |' <<<"$output"
  grep -qF '| `refresh:brand_new` |' <<<"$output"
  grep -qF '| `tier:brand_new` |' <<<"$output"
}

@test "a field added to a nested struct is listed by its dotted name" {
  edit "$CODEX/codex-api/src/common.rs" "    pub schema: Value," $'    pub schema: Value,\n    #[serde(rename = "wire_name")]\n    pub rust_name: bool,'
  check
  [ "$status" -eq 3 ]
  grep -qF '| `request:text.format.wire_name` |' <<<"$output"
  [ "$(grep -c '^| `' <<<"$output")" -eq 1 ]
}

@test "an event the official client only logs is not a difference; once it is handled it is" {
  check
  [ "$status" -eq 0 ]
  edit "$CODEX/codex-api/src/sse/responses.rs" \
    'trace!("unhandled responses event: {}", event.kind);' \
    'trace!("handled: {}", event.kind); return Ok(Some(ResponseEvent::Progress));'
  check
  [ "$status" -eq 3 ]
  grep -qF '| `event:response.in_progress` |' <<<"$output"
  grep -qF '| `event:response.content_part.added` |' <<<"$output"
}

@test "an event compared outside the match counts; one that is only in the test module does not" {
  edit "$CODEX/codex-api/src/sse/responses.rs" "    pub fn quote_as_char" \
    $'    fn metadata(&self) -> bool {\n        self.kind() != "response.metadata"\n    }\n\n    pub fn quote_as_char'
  check
  [ "$status" -eq 3 ]
  grep -qF '| `event:response.metadata` |' <<<"$output"
  [[ "$output" != *"only_in_a_test"* ]]
  [[ "$output" != *"only_in_a_comment"* ]]
}

@test "what only codex-call has is allowed and named" {
  check
  [ "$status" -eq 0 ]
  [[ "$output" == *'`request:instructions`'* ]]
  [[ "$output" == *'`event:response.refusal.delta`'* ]]
}

@test "codex-plugin-cc: a request field or notification without a known counterpart is a difference" {
  edit "$PLUGIN/codex.mjs" '    case "error":' $'    case "turn/brandNew":\n      break;\n    case "error":'
  check
  [ "$status" -eq 0 ]   # 只有 break 的 case 不算處理
  edit "$PLUGIN/codex.mjs" $'    case "turn/brandNew":\n      break;' $'    case "turn/brandNew":\n      note(state);\n      break;'
  edit "$PLUGIN/codex.mjs" "    threadId: thread.id," $'    threadId: thread.id,\n    brandNew: true,'
  check
  [ "$status" -eq 3 ]
  grep -F '| `app-server:turn/start.brandNew` |' <<<"$output" | grep -qF "https://github.com/openai/codex-plugin-cc/blob/v1.0.0/"
  grep -qF '| `app-server:turn/brandNew` |' <<<"$output"
}

@test "codex-plugin-cc: a notification whose Responses event codex-call does not handle is that event's difference" {
  edit "$PLUGIN/codex.mjs" '    case "error":' $'    case "item/completed":\n      recordItem(state, message.params.item);\n      break;\n    case "error":'
  check
  [ "$status" -eq 3 ]
  grep -qF '| `event:response.output_item.done` |' <<<"$output"
  [ "$(grep -c '^| `' <<<"$output")" -eq 1 ]
}

# ── 抽取失敗要看得見 ──────────────────────────────────────────────────────────

@test "a renamed official struct stops the check with exit 1, not with an empty list" {
  edit "$CODEX/codex-api/src/common.rs" "pub struct ResponsesApiRequest {" "pub struct ResponsesRequest {"
  check
  [ "$status" -eq 1 ]
  [ -z "$output" ]
  [[ "$stderr" == *"ResponsesApiRequest"* ]]
  [[ "$stderr" == *"common.rs"* ]]
}

@test "a list that lost a known entry stops the check: a nested struct that moved to another file" {
  edit "$CODEX/codex-api/src/common.rs" "pub struct Reasoning {" "pub struct MovedAway {"
  check
  [ "$status" -eq 1 ]
  [[ "$stderr" == *"reasoning.effort"* ]]
}

@test "a serde form the extractor does not follow stops the check" {
  edit "$CODEX/codex-api/src/common.rs" '    #[serde(skip)]' '    #[serde(flatten)]'
  check
  [ "$status" -eq 1 ]
  [[ "$stderr" == *"flatten"* ]]
}

@test "a codex-call whose request builder the extractor cannot read stops the check" {
  sed 's/func buildRequestBody(/func makeBody(/' ../bin/codex-call >"$BATS_TEST_TMPDIR/codex-call"
  check --codex-call "$BATS_TEST_TMPDIR/codex-call"
  [ "$status" -eq 1 ]
  [[ "$stderr" == *"buildRequestBody"* ]]
}

@test "a name that is not a plain identifier never reaches the report" {
  edit "$CODEX/codex-api/src/sse/responses.rs" '"response.failed" =>' '"response.x @someone <b>" => return Ok(None), "response.failed" =>'
  check
  [ "$status" -eq 1 ]
  [ -z "$output" ]
}

# ── 記下不適用的差異 ──────────────────────────────────────────────────────────

@test "an accepted difference is not reported; the shipped list is empty" {
  python3 -c 'import json,sys; sys.exit(json.load(open("codex-protocol-accepted.json")) != {})'
  edit "$CODEX/codex-api/src/common.rs" "    pub model: String," $'    pub model: String,\n    pub tools: Option<Tools>,'
  printf '{"request:tools": "codex-call 不送工具"}\n' >"$BATS_TEST_TMPDIR/accepted.json"
  check --accepted "$BATS_TEST_TMPDIR/accepted.json"
  [ "$status" -eq 0 ]
  [[ "$output" == *'`request:tools`'*"codex-call 不送工具"* ]]
}

@test "an accepted entry that is no longer a difference is named for removal; one without a reason is refused" {
  printf '{"request:gone": "以前不適用"}\n' >"$BATS_TEST_TMPDIR/accepted.json"
  check --accepted "$BATS_TEST_TMPDIR/accepted.json"
  [ "$status" -eq 0 ]
  [[ "$stderr" == *"request:gone"* ]]
  printf '{"request:tools": " "}\n' >"$BATS_TEST_TMPDIR/accepted.json"
  check --accepted "$BATS_TEST_TMPDIR/accepted.json"
  [ "$status" -eq 1 ]
  [[ "$stderr" == *"request:tools"* ]]
}

# ── 版本與快取 ────────────────────────────────────────────────────────────────

@test "latest: the highest stable release tag of each repository, compared as numbers" {
  cat >"$STUBS/git" <<'SH'
#!/bin/sh
case "$*" in
  *openai/codex-plugin-cc*) printf '%s\n' 'a refs/tags/v1.0.6' 'a refs/tags/v1.0.10' ;;
  *openai/codex*) printf '%s\n' 'a refs/tags/rust-v0.99.0' 'a refs/tags/rust-v0.180.0' 'a refs/tags/rust-v0.181.0-alpha.3' 'a refs/tags/rust-vv9.0.0' 'a refs/tags/v9.9.9' ;;
esac
SH
  chmod +x "$STUBS/git"
  PATH="$STUBS:$PATH" run python3 "$TOOL" latest
  [ "$status" -eq 0 ]
  [ "${lines[0]}" = "codex=rust-v0.180.0" ]
  [ "${lines[1]}" = "plugin=v1.0.10" ]
}

@test "latest: no matching tag is a failure" {
  printf '#!/bin/sh\necho "a refs/tags/nothing"\n' >"$STUBS/git"
  chmod +x "$STUBS/git"
  PATH="$STUBS:$PATH" run python3 "$TOOL" latest
  [ "$status" -eq 1 ]
}

@test "the official files are read once per version: a second check needs no source" {
  mv "$CACHE" "$BATS_TEST_TMPDIR/raw"
  check
  [ "$status" -eq 0 ]
  rm -rf "$BATS_TEST_TMPDIR/raw"
  check
  [ "$status" -eq 0 ]
}

@test "an official file that cannot be read stops the check and names it" {
  rm "$CODEX/codex-api/src/sse/responses.rs"
  check
  [ "$status" -eq 1 ]
  [ -z "$output" ]
  [[ "$stderr" == *"codex-api/src/sse/responses.rs"* ]]
}

@test "a ref that is not a plain tag name is refused" {
  run python3 "$TOOL" check --codex-ref "../../x" --plugin-ref v1.0.0 --cache "$CACHE" --raw-base "$RAW"
  [ "$status" -eq 1 ]
}

# ── 開 issue ──────────────────────────────────────────────────────────────────

# gh 的 stub：`issue list` 印 $BATS_TEST_TMPDIR/issues.json，其餘把參數記進 gh.log
stub_gh() {
  cat >"$STUBS/gh" <<SH
#!/bin/sh
case "\$1 \$2" in
  "issue list") cat "$BATS_TEST_TMPDIR/issues.json" ;;
  "issue create") printf 'create\n' >>"$BATS_TEST_TMPDIR/gh.log"; for a; do printf '%s\n' "\$a"; done >"$BATS_TEST_TMPDIR/create.args"
    echo "https://github.com/example/repo/issues/321" ;;
  "issue comment") printf 'comment %s\n' "\$3" >>"$BATS_TEST_TMPDIR/gh.log" ;;
esac
SH
  chmod +x "$STUBS/gh"
  : >"$BATS_TEST_TMPDIR/gh.log"
  edit "$CODEX/codex-api/src/common.rs" "    pub model: String," $'    pub model: String,\n    pub brand_new: bool,'
  check
  [ "$status" -eq 3 ]
  printf '%s\n' "$output" >"$BATS_TEST_TMPDIR/report.md"
  TITLE="$(head -1 "$BATS_TEST_TMPDIR/report.md" | sed 's/^# //')"
  MARKER="$(grep -o '<!-- codex-protocol-diff:[0-9a-f]* -->' "$BATS_TEST_TMPDIR/report.md")"
  [ -n "$MARKER" ]
}

# $1 = issue 內文裡的標記；$2 = 留言作者；$3 = 留言內文
issues() {
  python3 - "$TITLE" "$@" >"$BATS_TEST_TMPDIR/issues.json" <<'PY'
import json, sys
title, body, author, comment = (sys.argv[1:] + ["", "", ""])[:4]
print(json.dumps([{"number": 7, "title": title, "body": body,
                   "comments": [{"author": {"login": author}, "body": comment}] if author else []}]))
PY
}

open_issue() {
  PATH="$STUBS:$PATH" run --separate-stderr python3 "$TOOL" open-issue "$BATS_TEST_TMPDIR/report.md"
}

@test "open-issue: no open report yet → creates one in the IDD shape and prints its number" {
  stub_gh
  echo '[]' >"$BATS_TEST_TMPDIR/issues.json"
  open_issue
  [ "$status" -eq 0 ]
  [ "$output" = "issue=321" ]
  grep -qxF "$TITLE" "$BATS_TEST_TMPDIR/create.args"
  for h in Problem Type Expected Actual Impact; do grep -qxF "## $h" "$BATS_TEST_TMPDIR/create.args"; done
  grep -qF '| `request:brand_new` |' "$BATS_TEST_TMPDIR/create.args"
}

@test "open-issue: the same differences are already in an open report → nothing is written" {
  stub_gh
  issues "x $MARKER"
  open_issue
  [ "$status" -eq 0 ]
  [ -z "$output" ]
  [ ! -s "$BATS_TEST_TMPDIR/gh.log" ]
  issues "older" "github-actions" "$MARKER"
  open_issue
  [ -z "$output" ]
  [ ! -s "$BATS_TEST_TMPDIR/gh.log" ]
}

@test "open-issue: an open report with other differences gets a comment, not a second issue" {
  stub_gh
  issues "<!-- codex-protocol-diff:0000 -->"
  open_issue
  [ "$status" -eq 0 ]
  [ -z "$output" ]
  [ "$(cat "$BATS_TEST_TMPDIR/gh.log")" = "comment 7" ]
}

@test "open-issue: somebody else's comment cannot silence a report" {
  stub_gh
  issues "older" "mallory" "$MARKER"
  open_issue
  [ "$status" -eq 0 ]
  [ "$(cat "$BATS_TEST_TMPDIR/gh.log")" = "comment 7" ]
}

@test "open-issue: gh that prints no issue URL is a failure" {
  stub_gh
  echo '[]' >"$BATS_TEST_TMPDIR/issues.json"
  sed -i.bak 's#https://github.com/example/repo/issues/321#oops#' "$STUBS/gh"
  open_issue
  [ "$status" -eq 1 ]
  [ -z "$output" ]
}

# ── workflow ──────────────────────────────────────────────────────────────────

@test "workflow: the one idd-all it starts names the new issue and carries --review, and is off unless the repository turns it on" {
  wf=../../../.github/workflows/codex-protocol.yml
  # 連引號一起比：沒有引號，YAML 會把 ` #` 之後（issue 號碼與 --review）當成註解丟掉
  [ "$(grep -c '^ *prompt:' "$wf")" -eq 1 ]
  grep -qE '^ *prompt: "/issue-driven-dev:idd-all #\$\{\{ needs\.conformance\.outputs\.issue \}\} --pr --review"$' "$wf"
  grep -qE "^ *if: needs\.conformance\.outputs\.issue != '' && vars\.CODEX_PROTOCOL_IDD_ALL == 'true'$" "$wf"
}
