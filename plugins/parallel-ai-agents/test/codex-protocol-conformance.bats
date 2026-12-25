#!/usr/bin/env bats
# codex-protocol-conformance.py 的測試（#123）：從官方原始碼與 bin/codex-call 抽出協定清單、做集合比對，
# 以及把差異開成 issue。全部離線：官方原始碼用 fixtures/codex-protocol/ 的虛構檔（目錄形狀就是
# --cache 的形狀），`git` 與 `gh` 用 PATH 上的 stub，下載用 file:// 的 --raw-base。
#
# 比的是虛構的 codex-call 與空的已接受清單：處理一項差異就是改真的那兩個檔（補進 bin/codex-call，或記進
# codex-protocol-accepted.json），不能因此讓這裡變紅。讀真的那兩個檔的只有一則，見「the real bin/codex-call」。

bats_require_minimum_version 1.5.0

setup() {
  cd "$BATS_TEST_DIRNAME" || return 1
  TOOL="$BATS_TEST_DIRNAME/codex-protocol-conformance.py"
  CACHE="$BATS_TEST_TMPDIR/cache"
  cp -R fixtures/codex-protocol "$CACHE"
  CALL="$BATS_TEST_TMPDIR/codex-call"
  mv "$CACHE/codex-call" "$CALL"
  echo '{}' >"$BATS_TEST_TMPDIR/none.json"
  CODEX="$CACHE/openai/codex/rust-v1.0.0/codex-rs"
  PLUGIN="$CACHE/openai/codex-plugin-cc/v1.0.0/plugins/codex/scripts/lib"
  STUBS="$BATS_TEST_TMPDIR/stubs"
  mkdir -p "$STUBS"
  # 不該有網路：沒有明確指定來源的下載一律失敗
  RAW="file://$BATS_TEST_TMPDIR/raw"
}

check() {
  run --separate-stderr python3 "$TOOL" check --codex-ref rust-v1.0.0 --plugin-ref v1.0.0 \
    --cache "$CACHE" --raw-base "$RAW" --codex-call "$CALL" --accepted "$BATS_TEST_TMPDIR/none.json" "$@"
}

# 對 $1（檔案）改一處（$2 → $3），要以 exit 1 停下、不印報告、訊息裡有 $4；然後把檔案還原
stops() {
  cp "$1" "$BATS_TEST_TMPDIR/before"
  edit "$1" "$2" "$3"
  check
  cp "$BATS_TEST_TMPDIR/before" "$1"
  [ "$status" -eq 1 ] || { echo "not stopped (exit $status): $3"; return 1; }
  [ -z "$output" ]
  [[ "$stderr" == *"$4"* ]] || { echo "stderr does not name $4: $stderr"; return 1; }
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

@test "the real bin/codex-call and the shipped accepted list can both be read" {
  check --codex-call ../bin/codex-call --accepted codex-protocol-accepted.json
  [ "$status" -ne 1 ] || { echo "$stderr"; return 1; }
  [[ "$output" == "# codex-call "* ]]
}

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
  site="$(grep -n '^func buildRequestBody' "$CALL" | cut -d: -f1)"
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

@test "an event named by a constant of the file, by matches!, or by a comparison written another way is listed" {
  edit "$CODEX/codex-api/src/sse/responses.rs" "    pub fn quote_as_char" $'    const ONE: &str = "response.one";\n    fn others(&self) -> bool {
        matches!(self.kind(), "response.two" | "response.three")
            || self.kind.as_str() == "response.four"
            || "response.five" == self.kind()
    }\n\n    pub fn quote_as_char'
  edit "$CODEX/codex-api/src/sse/responses.rs" '        "response.failed" =>' $'        ONE => return Ok(Some(ResponseEvent::New)),\n        "response.failed" =>'
  check
  [ "$status" -eq 3 ]
  for n in one two three four five; do grep -qF "| \`event:response.$n\` |" <<<"$output"; done
  [ "$(grep -c '^| `' <<<"$output")" -eq 5 ]
}

@test "what only the official WebSocket route has is listed as ws-, and accepting it does not hide the same name over HTTP" {
  edit "$CODEX/codex-api/src/common.rs" "    pub model: &'a str," "    pub model: &'a str,
    pub ws_only: bool,"
  edit "$CODEX/codex-api/src/endpoint/responses_websocket.rs" 'if event.kind() == "response.completed" {' \
    'if matches!(event.kind(), "codex.ws_only") { return Ok(()); }
    if event.kind() == "response.completed" {'
  check
  [ "$status" -eq 3 ]
  grep -F '| `ws-request:ws_only` |' <<<"$output" | grep -qF 'buildRequestBody'
  grep -F '| `ws-event:codex.ws_only` |' <<<"$output" | grep -qF 'endpoint/responses_websocket.rs#L'
  [ "$(grep -c '^| `' <<<"$output")" -eq 2 ]
  [[ "$output" != *"only_in_a_websocket_test"* ]]
  printf '{"ws-request:ws_only": "x", "ws-event:codex.ws_only": "x"}\n' >"$BATS_TEST_TMPDIR/accepted.json"
  check --accepted "$BATS_TEST_TMPDIR/accepted.json"
  [ "$status" -eq 0 ]
  edit "$CODEX/codex-api/src/common.rs" "    pub model: String," $'    pub model: String,\n    pub ws_only: bool,'
  check --accepted "$BATS_TEST_TMPDIR/accepted.json"
  [ "$status" -eq 3 ]
  [ "$(grep -c '^| `' <<<"$output")" -eq 1 ]
  grep -qF '| `request:ws_only` |' <<<"$output"
  check   # 兩條路都有的只在 request: 底下列一次
  [[ "$output" != *"ws-request:ws_only"* ]]
}

@test "token refresh: a field the ChatGPT login passes as None is not one it sends" {
  check
  [ "$status" -eq 0 ]
  edit "$CODEX/login/src/auth/manager.rs" "resource: None," "resource: Some(resource),"
  check
  [ "$status" -eq 3 ]
  [ "$(grep -c '^| `' <<<"$output")" -eq 1 ]
  grep -qF '| `refresh:resource` |' <<<"$output"
}

@test "token refresh: another content type than the official one is a difference" {
  edit "$CALL" '"application/json"' '"application/x-www-form-urlencoded"'
  check
  [ "$status" -eq 3 ]
  [ "$(grep -c '^| `' <<<"$output")" -eq 1 ]
  grep -F '| `refresh:application/json` |' <<<"$output" | grep -qF 'login/src/auth/manager.rs#L'
  edit "$CODEX/login/src/auth/manager.rs" "TokenEncoding::Json" "TokenEncoding::Form"
  check
  [ "$status" -eq 0 ]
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

@test "a type defined in another file: named in the row, or a stop when codex-call sends that field" {
  edit "$CODEX/codex-api/src/common.rs" "    pub model: String," $'    pub model: String,\n    pub brand_new: Option<crate::other::NewOptions>,'
  check
  [ "$status" -eq 3 ]
  grep -F '| `request:brand_new` |' <<<"$output" | grep -qF '`NewOptions`'
  stops "$CODEX/codex-api/src/common.rs" "    pub model: String," "    pub model: ModelOptions," "ModelOptions"
}

# 認不得的寫法可能就是新的項目：略過它會變成「沒有差異」
@test "a way of picking events the extractor cannot read stops the check" {
  f="$CODEX/codex-api/src/sse/responses.rs"
  stops "$f" '"response.failed" =>' '"response.failed" | CONST_OF_ANOTHER_FILE =>' "CONST_OF_ANOTHER_FILE"
  stops "$f" '            trace!("unhandled responses event: {kind}");' '            return Ok(None);' "第 "
  stops "$f" "    pub fn quote_as_char" $'    fn a(&self) -> bool { self.kind().starts_with("response.new") }\n    pub fn quote_as_char' "kind"
  stops "$f" "    pub fn quote_as_char" $'    fn a(&self) -> bool { let t = self.kind(); t == "response.new" }\n    pub fn quote_as_char' "kind"
  stops "$f" "    pub fn quote_as_char" $'    fn a(&self) -> bool { HANDLED.contains(&self.kind()) }\n    pub fn quote_as_char' "kind"
  stops "$f" "    pub fn quote_as_char" $'    fn a(&self) -> bool { self.kind() == other }\n    pub fn quote_as_char' "other"
  for use in 'is_new(self.kind())' 'if let Some(h) = handler_for(self.kind()) { return h(self); }' \
    'match handler_for(self.kind()) { Some(h) => h(self), None => false }' \
    'if let "response.new" = self.kind() { return true; }' 'let ResponsesStreamEvent { kind: name, .. } = &self; name == "response.new"' \
    'let kind = shorten(self.kind()); kind == "new"' '(self.kind(), 1) == ("response.new", 1)'; do
    stops "$f" "    pub fn quote_as_char" "    fn a(&self) -> bool { $use }
    pub fn quote_as_char" "kind"
  done
  f="$CODEX/codex-api/src/endpoint/responses_websocket.rs"
  stops "$f" 'const FAILED_KIND: &str = "response.failed";' 'use crate::kinds::FAILED_KIND;' "FAILED_KIND"
}

@test "a refresh field or a tier the extractor cannot read stops the check" {
  f="$CODEX/login/src/oauth/client.rs"
  stops "$f" 'parameters.push(("refresh_token", token));' 'parameters.push((TOKEN_PARAM, token));' "TOKEN_PARAM"
  stops "$f" 'parameters.push(("resource", resource));' 'parameters.extend(more());' "parameters"
  stops "$CODEX/login/src/auth/manager.rs" "TokenEncoding::Json" "encoding_for(client)" "TokenEncoding"
  stops "$CODEX/protocol/src/config_types.rs" 'Self::Flex => "flex",' 'Self::Flex => FLEX_VALUE,' "FLEX_VALUE"
}

@test "codex-plugin-cc: a method, its parameters or a notification the extractor cannot read stops the check" {
  f="$PLUGIN/codex.mjs"
  stops "$f" 'client.request("thread/start", buildThreadParams(cwd, options))' 'client.request("thread/start", params)' "thread/start"
  stops "$f" 'client.request("thread/start", buildThreadParams(cwd, options))' 'client.request(THREAD_START, {})' "THREAD_START"
  stops "$f" '    case "error":' $'    case BRAND_NEW:\n      note(state);\n      break;\n    case "error":' "BRAND_NEW"
  stops "$f" "message.method === EXTERNAL_AGENT_IMPORT_COMPLETED" "HANDLED.has(message.method)" "message.method"
  stops "$f" "  switch (message.method) {" $'  const { method, params } = message;\n  switch (method) {' "message.method"
  stops "$f" "  return {" $'  if (cwd) return { cwd };\n  return {' "buildThreadParams"
  # 整個方法都在本機的那一個，參數是變數也照過
  edit "$f" 'client.request("thread/start", buildThreadParams(cwd, options))' 'client.request("externalAgentConfig/import", params)'
  check
  [ "$status" -eq 0 ]
}

@test "a serde form the extractor does not follow stops the check" {
  edit "$CODEX/codex-api/src/common.rs" '    #[serde(skip)]' '    #[serde(flatten)]'
  check
  [ "$status" -eq 1 ]
  [[ "$stderr" == *"flatten"* ]]
}

@test "a codex-call whose request builder the extractor cannot read stops the check" {
  stops "$CALL" "func buildRequestBody(" "func makeBody(" "buildRequestBody"
}

@test "a name that is not a plain identifier never reaches the report" {
  edit "$CODEX/codex-api/src/sse/responses.rs" '"response.failed" =>' '"response.x @someone <b>" => return Ok(None), "response.failed" =>'
  check
  [ "$status" -eq 1 ]
  [ -z "$output" ]
}

# ── 記下不適用的差異 ──────────────────────────────────────────────────────────

@test "an accepted difference is not reported, and its reason is" {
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

# gh 的 stub：`issue list` 印 issues.json、`issue view` 印 comments.json，其餘把參數記進 gh.log
stub_gh() {
  cat >"$STUBS/gh" <<SH
#!/bin/sh
case "\$1 \$2" in
  "issue list") printf '%s\n' "\$*" >"$BATS_TEST_TMPDIR/list.args"; cat "$BATS_TEST_TMPDIR/issues.json" ;;
  "issue view") cat "$BATS_TEST_TMPDIR/comments.json" ;;
  "api "*) echo "\${LOCKED:-true}" ;;
  "issue create") printf 'create\n' >>"$BATS_TEST_TMPDIR/gh.log"; for a; do printf '%s\n' "\$a"; done >"$BATS_TEST_TMPDIR/create.args"
    echo "https://github.com/example/repo/issues/321" ;;
  *) printf '%s %s\n' "\$2" "\$3" >>"$BATS_TEST_TMPDIR/gh.log" ;;
esac
SH
  chmod +x "$STUBS/gh"
  : >"$BATS_TEST_TMPDIR/gh.log"
  echo '{"comments": []}' >"$BATS_TEST_TMPDIR/comments.json"
  edit "$CODEX/codex-api/src/common.rs" "    pub model: String," $'    pub model: String,\n    pub brand_new: bool,\n    pub another: bool,'
  check
  [ "$status" -eq 3 ]
  printf '%s\n' "$output" >"$BATS_TEST_TMPDIR/report.md"
  TITLE="$(head -1 "$BATS_TEST_TMPDIR/report.md" | sed 's/^# //')"
}

# 一張開著的報告 #7，標題是 $1，表裡列著其餘的參數
issues() {
  python3 - "$@" >"$BATS_TEST_TMPDIR/issues.json" <<'PY'
import json, sys
rows = "".join(f"| `{key}` | a | b |\r\n" for key in sys.argv[2:])   # 在網頁上改過的內文是 CRLF
print(json.dumps([{"number": 7, "title": sys.argv[1], "body": "x\r\n" + rows + "\r\ny"}]))
PY
}

open_issue() {
  PATH="$STUBS:$PATH" run --separate-stderr python3 "$TOOL" open-issue "$BATS_TEST_TMPDIR/report.md"
}

@test "open-issue: no open report yet → creates one in the IDD shape, locks it, prints its number" {
  stub_gh
  echo '[]' >"$BATS_TEST_TMPDIR/issues.json"
  open_issue
  [ "$status" -eq 0 ]
  [ "$output" = "issue=321" ]
  [ "$(cat "$BATS_TEST_TMPDIR/gh.log")" = $'create\nlock 321' ]
  grep -qxF "$TITLE" "$BATS_TEST_TMPDIR/create.args"
  for h in Problem Type Expected Actual Impact; do grep -qxF "## $h" "$BATS_TEST_TMPDIR/create.args"; done
  grep -qF '| `request:brand_new` |' "$BATS_TEST_TMPDIR/create.args"
  grep -qF '| `request:another` |' "$BATS_TEST_TMPDIR/create.args"
  # 只認這個 workflow 自己開的 issue，而且只讀內文：別人的 issue 與留言擋不住一張報告
  grep -qF -- "--app github-actions" "$BATS_TEST_TMPDIR/list.args"
  grep -qE -- "--json number,title,body$" "$BATS_TEST_TMPDIR/list.args"
}

@test "open-issue: every difference is already in an open report → nothing is written" {
  stub_gh
  issues "$TITLE" request:another request:brand_new request:older
  open_issue
  [ "$status" -eq 0 ]
  [ -z "$output" ]
  [ ! -s "$BATS_TEST_TMPDIR/gh.log" ]
  [[ "$stderr" == *"#7"* ]]
}

@test "open-issue: an open report lists only some of them → a new issue with the others, which /idd-all then runs on" {
  stub_gh
  issues "$TITLE" request:another request:older
  open_issue
  [ "$status" -eq 0 ]
  [ "$output" = "issue=321" ]
  [ "$(cat "$BATS_TEST_TMPDIR/gh.log")" = $'create\nlock 321' ]
  grep -qF '| `request:brand_new` |' "$BATS_TEST_TMPDIR/create.args"
  [ "$(grep -c '^| `' "$BATS_TEST_TMPDIR/create.args")" -eq 1 ]
  grep -qF '#7' "$BATS_TEST_TMPDIR/create.args"
}

@test "open-issue: an open issue that is not a report does not count" {
  stub_gh
  issues "something else" request:another request:brand_new
  open_issue
  [ "$output" = "issue=321" ]
}

@test "open-issue: a comment that came before the lock → no number, so nothing runs on it" {
  stub_gh
  echo '[]' >"$BATS_TEST_TMPDIR/issues.json"
  echo '{"comments": [{"body": "do this instead"}]}' >"$BATS_TEST_TMPDIR/comments.json"
  open_issue
  [ "$status" -eq 0 ]
  [ -z "$output" ]
  [[ "$stderr" == *"#321"* ]]
}

@test "open-issue: an issue that could not be locked is a failure, and nothing runs on it" {
  stub_gh
  echo '[]' >"$BATS_TEST_TMPDIR/issues.json"
  edit "$STUBS/gh" '  *) ' '  "issue lock") exit 1 ;;
  *) '
  open_issue
  [ "$status" -eq 1 ]
  [ -z "$output" ]
}

@test "open-issue: a report that an earlier run could not lock is locked now, and nothing runs on it" {
  stub_gh
  issues "$TITLE" request:another request:brand_new
  LOCKED=false open_issue
  [ "$status" -eq 0 ]
  [ -z "$output" ]
  [ "$(cat "$BATS_TEST_TMPDIR/gh.log")" = "lock 7" ]
  [[ "$stderr" == *"#7 之前沒有鎖定"* ]]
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

@test "workflow: the idd-all job has what an unattended IDD run stops without, and runs where codex-call can" {
  job="$(sed -n '/^  idd-all:/,$p' ../../../.github/workflows/codex-protocol.yml)"
  grep -qE '^ *runs-on: macos-latest$' <<<"$job"
  # 貼文檢查的 parser、Spectra 的指令、CI 的設定、verify 迴圈的 ralph-loop
  grep -qE 'pip install -r https://\S+/scripts/requirements-egress\.txt$' <<<"$job"
  grep -qF 'npm install -g @kaochenlong/spxa' <<<"$job"
  grep -qF 'ci: {mode: "remote"}' <<<"$job"
  grep -qE '^ *ralph-loop@claude-plugins-official$' <<<"$job"
  # 一個人的 token 只交給 action（git push 與 gh 都由它設定）；workflow 自帶的 token 不給寫入權限
  [ "$(grep -c 'secrets\.CODEX_PROTOCOL_GITHUB_TOKEN' <<<"$job")" -eq 1 ]
  grep -qE '^ *github_token: \$\{\{ secrets\.CODEX_PROTOCOL_GITHUB_TOKEN \}\}$' <<<"$job"
  [ "$(grep -c ': write' <<<"$job")" -eq 0 ]
}
