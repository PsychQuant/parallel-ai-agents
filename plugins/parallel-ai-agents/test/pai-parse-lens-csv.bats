#!/usr/bin/env bats
# pai-parse-lens-csv（ensemble-compose 的 --lens-file 解析器）的 bats 測試。
# 對抗案例：含逗號/引號/換行的 focus、needsSrt 變體、空欄跳過、BOM、CRLF、缺檔、缺欄。

setup() {
  BIN="${BATS_TEST_DIRNAME}/../bin/pai-parse-lens-csv"
  CSV="${BATS_TEST_TMPDIR}/lens.csv"
}

# 小工具：把 stdout 丟給 python 算 JSON array 長度
jlen() { python3 -c 'import json,sys; print(len(json.load(sys.stdin)))'; }

@test "基本：key,focus → JSON 含兩者" {
  printf 'key,focus\nperf,檢查複雜度\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 0 ]
  [[ "$output" == *'"key": "perf"'* ]]
  [[ "$output" == *'"focus": "檢查複雜度"'* ]]
}

@test "focus 含逗號（quoted）→ 不被切爛" {
  printf 'key,focus\nperf,"檢查 hot path, N+1 query, 重算"\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 0 ]
  [[ "$output" == *'檢查 hot path, N+1 query, 重算'* ]]
  [ "$(printf '%s' "$output" | jlen)" -eq 1 ]
}

@test "focus 含跳脫引號（\"\"）→ 解碼後為單一引號" {
  # CSV 的 "" → 一個 "；JSON 再把 " 跳脫成 \"。驗證 JSON 解碼後的真值（非原始 bytes）。
  printf 'key,focus\na,"他說 ""你好"" 然後走了"\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 0 ]
  python3 -c 'import json,sys; v=json.loads(sys.argv[1])[0]["focus"]; assert v=="他說 \"你好\" 然後走了", v' "$output"
}

@test "focus 含換行（quoted）→ 保留為單一欄" {
  printf 'key,focus\na,"第一行\n第二行"\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 0 ]
  [ "$(printf '%s' "$output" | jlen)" -eq 1 ]
}

@test "needsSrt true/yes/1 → true；false/空 → 省略" {
  printf 'key,focus,needsSrt\na,fa,true\nb,fb,yes\nc,fc,1\nd,fd,false\ne,fe,\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 0 ]
  python3 -c '
import json,sys
d={x["key"]:x.get("needsSrt") for x in json.loads(sys.argv[1])}
assert d=={"a":True,"b":True,"c":True,"d":None,"e":None}, d
' "$output"
}

@test "override true/yes/1 → true；false/空/缺欄 → 省略（#29）" {
  printf 'key,focus,override\na,fa,true\nb,fb,YES\nc,fc,1\nd,fd,false\ne,fe,\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 0 ]
  python3 -c '
import json,sys
d={x["key"]:x.get("override") for x in json.loads(sys.argv[1])}
assert d=={"a":True,"b":True,"c":True,"d":None,"e":None}, d
' "$output"
}

@test "override 與 needsSrt 互不干擾（#29）" {
  printf 'key,focus,needsSrt,override\na,fa,true,false\nb,fb,false,true\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 0 ]
  python3 -c '
import json,sys
d={x["key"]:(x.get("needsSrt"),x.get("override")) for x in json.loads(sys.argv[1])}
assert d=={"a":(True,None),"b":(None,True)}, d
' "$output"
}

@test "無 override 欄的舊 CSV → 每列都不帶 override（向後相容，#29）" {
  printf 'key,focus\nperf,檢查複雜度\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 0 ]
  [[ "$output" != *'"override"'* ]]
}

@test "空 key 或空 focus 的列被跳過" {
  printf 'key,focus\n,有focus沒key\n有key沒focus,\nok,好\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 0 ]
  [ "$(printf '%s' "$output" | jlen)" -eq 1 ]
  [[ "$output" == *'"key": "ok"'* ]]
}

@test "header-only → 空 array" {
  printf 'key,focus,needsSrt\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 0 ]
  [ "$output" = "[]" ]
}

@test "REGRESSION: BOM CSV 不被整批丟棄（utf-8-sig）" {
  printf '\xef\xbb\xbfkey,focus\nperf,檢查\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 0 ]
  [ "$(printf '%s' "$output" | jlen)" -eq 1 ]
  [[ "$output" == *'"key": "perf"'* ]]
}

@test "中間的 BOM（把帶 BOM 的檔接在後面）→ 欄位頭尾的 U+FEFF 與空白（含全形）一起去掉，只剩 BOM 的 key 算空（同 harness 的 trim()，#41）" {
  printf 'key,focus\n\xef\xbb\xbfperf,檢查\n \xef\xbb\xbf ,沒有名字\n\xe3\x80\x80\xef\xbb\xbf a\xef\xbb\xbfb\xe3\x80\x80,\xef\xbb\xbf x\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 0 ]
  [ "$output" = "$(printf '[{"key": "perf", "focus": "檢查"}, {"key": "a\xef\xbb\xbfb", "focus": "x"}]')" ]
}

@test "CRLF 行尾 → 正常解析（csv 模組處理）" {
  printf 'key,focus\r\nperf,檢查\r\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 0 ]
  [ "$(printf '%s' "$output" | jlen)" -eq 1 ]
  [[ "$output" != *$'\r'* ]]
}

@test "缺 focus 欄 → 全列被跳過（[]）" {
  printf 'key,note\nperf,something\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 0 ]
  [ "$output" = "[]" ]
}

@test "多餘欄被忽略" {
  printf 'key,focus,extra,needsSrt\nperf,檢查,垃圾,false\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 0 ]
  [[ "$output" != *'垃圾'* ]]
  [[ "$output" == *'"key": "perf"'* ]]
}

@test "重複 key 保留（去重交給 harness）" {
  printf 'key,focus\nperf,第一\nperf,第二\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 0 ]
  [ "$(printf '%s' "$output" | jlen)" -eq 2 ]
}

@test "檔案不存在 → exit 1" {
  run "$BIN" "${BATS_TEST_TMPDIR}/nope.csv"
  [ "$status" -eq 1 ]
  [[ "$output" == *"不存在"* ]]
}

@test "無參數 → exit 2（用法）" {
  run "$BIN"
  [ "$status" -eq 2 ]
  [[ "$output" == *"用法"* ]]
}

@test "欄位數多於 header（focus 的逗號沒引號）→ exit 1 並點名第幾列，不輸出被截斷的 lens（#41）" {
  # 第 3 列照收的話：focus 只剩「檢查授權」，錯位的 true 落在 override，把內建的 security 換掉。
  printf 'key,focus,needsSrt,override\nok,f1\nsecurity,檢查授權, 工作階段, true, x\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 1 ]
  [[ "$output" == *'第 3 列'* ]]
  [[ "$output" != *'"key"'* ]]
}

@test "尾端多出來的逗號（多出的欄都是空的）→ 照收" {
  printf 'key,focus\nperf,"a, b",,\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 0 ]
  [ "$(printf '%s' "$output" | jlen)" -eq 1 ]
}

@test "少一個右引號 → exit 1，不把後面的 lens 吞進這一欄（#41）" {
  printf 'key,focus\nalpha,"look for A, and B\nbeta,"look for C"\ngamma,"look for D"\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 1 ]
  [[ "$output" != *'"key"'* ]]
}

@test "認不得的 needsSrt／override 值 → exit 1 並點名第幾列、哪一欄；多半是 focus 的逗號沒包好，欄位數沒超過 header（#41）" {
  # 只多一個逗號：focus 剩「看熱路徑」，後半句落在 needsSrt。左引號前多一個空白：CSV 不把它當引號，同樣從逗號切開。
  for row in 'perf,看熱路徑, 特別是迴圈' 'perf, "看熱路徑, 特別是迴圈"' 'perf,"看熱路徑",,maybe'; do
    printf 'key,focus,needsSrt,override\nok,f1,yes,no\n%s\n' "$row" > "$CSV"
    run "$BIN" "$CSV"
    [ "$status" -eq 1 ]
    [[ "$output" == *'第 3 列'* && "$output" == *'不是可辨識的真假值'* && "$output" != *'"key"'* ]]
  done
  [[ "$output" == *"override 是 'maybe'"* ]]
}

@test "認不得的值很長或很多列時，訊息只取開頭與前五處（訊息會整段進報表）（#41）" {
  python3 - "$CSV" <<'PY'
import sys
with open(sys.argv[1], "w", encoding="utf-8") as f:
    f.write("key,focus,needsSrt,override\n")
    for i in range(9):
        f.write(f"k{i},看熱路徑,{'後' * 3000}尾,\n")
PY
  run "$BIN" "$CSV"
  [ "$status" -eq 1 ]
  [ "$(printf '%s' "$output" | python3 -c 'import sys; print(len(sys.stdin.buffer.read().decode("utf-8")))')" -lt 700 ]
  [[ "$output" == *'第 2 列的 needsSrt'*'第 6 列的 needsSrt'*'等 9 處'*'focus 要整段用雙引號包住'* ]]
  [[ "$output" != *'第 7 列'* && "$output" != *尾* ]]
}

@test "含 NUL → exit 1（各版 Python 的 csv 模組不一致，這裡一律拒收）" {
  printf 'key,focus\nperf,"查\0效能"\n' > "$CSV"
  run "$BIN" "$CSV"
  [ "$status" -eq 1 ]
  [[ "$output" == *NUL* ]]
}

@test "輸出固定是 UTF-8，不跟著語系變" {
  printf 'key,focus\nperf,檢查效能\n' > "$CSV"
  PYTHONIOENCODING=latin-1 run "$BIN" "$CSV"
  [ "$status" -eq 0 ]
  [[ "$output" == *檢查效能* ]]
}
