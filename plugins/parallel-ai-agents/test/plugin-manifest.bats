#!/usr/bin/env bats
# plugin.json 與 marketplace.json 的 description（#86）：plugin 列表顯示的是這一欄，它說 plugin 是什麼，
# 不放版本紀錄（版本紀錄在 CHANGELOG.md）。帶版本號的文字會落後於 version 欄位，這裡讓它進不來。

setup() {
  PLUGIN_JSON="${BATS_TEST_DIRNAME}/../.claude-plugin/plugin.json"
  MARKET_JSON="${BATS_TEST_DIRNAME}/../../../.claude-plugin/marketplace.json"
}

plugin_desc() {
  python3 -I -c 'import json, sys; sys.stdout.write(json.load(open(sys.argv[1], encoding="utf-8"))["description"])' "$PLUGIN_JSON"
}
market_desc() {
  python3 -I -c 'import json, sys; sys.stdout.write(next(p for p in json.load(open(sys.argv[1], encoding="utf-8"))["plugins"] if p["name"] == "parallel-ai-agents")["description"])' "$MARKET_JSON"
}

@test "plugin.json 的 description 不含版本號（#86）" {
  run plugin_desc
  [ "$status" -eq 0 ]
  [ -n "$output" ]
  echo "$output"
  run grep -E '(^|[^0-9.])v?[0-9]+\.[0-9]+\.[0-9]+' <<<"$output"
  [ "$status" -eq 1 ]
}

@test "marketplace.json 的 parallel-ai-agents entry 與 plugin.json 的 description 相同（#86）" {
  run plugin_desc
  local p=$output
  run market_desc
  [ "$status" -eq 0 ]
  [ "$output" = "$p" ]
}

@test "description 是一兩句話，不是版本紀錄：最多 400 個字元（#86）" {
  run python3 -I -c 'import json, sys; print(len(json.load(open(sys.argv[1], encoding="utf-8"))["description"]))' "$PLUGIN_JSON"
  [ "$status" -eq 0 ]
  echo "length=$output"
  [ "$output" -le 400 ]
}
