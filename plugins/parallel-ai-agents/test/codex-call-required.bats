#!/usr/bin/env bats
# codex-call 的 --model 與 --effort 必填（#49）。以前沒給就用寫死的預設，過時之後會默默跑在沒人選的模型上。
#
# **每一則都帶 `--_selftest-payload` 或 `--_selftest-sleep`**：HOME 不隔離憑證（見 codex-call-args.bats 檔頭），
# 檢查若錯放行，沒有鉤子的呼叫會真的發 HTTPS。HOME 指向空目錄，隔離 run base。

bats_require_minimum_version 1.5.0   # `run --separate-stderr`

setup() {
  BIN="${BATS_TEST_DIRNAME}/../bin/codex-call"
  [ "$(uname)" = "Darwin" ] && [ -x /usr/bin/swift ] \
    || skip "needs macOS + Xcode CLT swift (codex-call is a #!/usr/bin/swift script)"
  T="$BATS_TEST_TMPDIR"
  mkdir -p "$T/emptyhome"
}

raw() { env HOME="$T/emptyhome" "$BIN" "$@"; }

@test "#49 neither --model nor --effort: exit 1 names both and says how to resolve them" {
  run raw --output "$T/out.md" --_selftest-payload "p"
  [ "$status" -eq 1 ]
  [[ "$output" == *"--model and --effort required"* ]]
  [[ "$output" == *"references/codex-governance.md"* ]]
  [[ "$output" != *"input_text"* ]]
}

@test "#49 one missing: only that one is named" {
  run raw --output "$T/out.md" --_selftest-payload --model m "p"
  [ "$status" -eq 1 ]
  [[ "$output" == *"error: --effort required"* ]]
  run raw --output "$T/out.md" --_selftest-payload --effort e "p"
  [ "$status" -eq 1 ]
  [[ "$output" == *"error: --model required"* ]]
}

@test "#49 an empty or blank value counts as missing (what an unset shell variable becomes)" {
  run raw --output "$T/out.md" --_selftest-payload --model "" --effort e "p"
  [ "$status" -eq 1 ]
  [[ "$output" == *"error: --model required"* ]]
  run raw --output "$T/out.md" --_selftest-payload --model m --effort "  " "p"
  [ "$status" -eq 1 ]
  [[ "$output" == *"error: --effort required"* ]]
}

@test "#49 --detach without them is refused before a run is created" {
  run raw --detach --_selftest-sleep 1 --output "$T/out.md" "p"
  [ "$status" -eq 1 ]
  [[ "$output" == *"--model and --effort required"* ]]
  [ ! -e "$T/emptyhome/.cache/codex-call" ]
}

@test "#49 both values go into the request as given" {
  run raw --output "$T/out.md" --_selftest-payload --model m-1 --effort e-1 "p"
  [ "$status" -eq 0 ]
  run python3 -c 'import json,sys; d=json.load(sys.stdin); print(d["model"], d["reasoning"]["effort"])' <<<"$output"
  [ "$output" = "m-1 e-1" ]
}

@test "#49 --help shows both as required and names no model" {
  run raw --help
  [ "$status" -eq 0 ]
  [[ "$output" == *"--output FILE --model M --effort E"* ]]
  [[ "$output" != *"gpt-"* ]]
}

@test "#49 worker: a meta.json without a model fails the run instead of sending another value" {
  # prelock-sleep 讓 worker 在讀 meta 之前停 4 秒；detach 在這段時間內還沒返回，所以放到背景再改檔（同 codex-call-auth.bats）
  raw --detach --model m --effort e --_selftest-sleep 0 --_selftest-prelock-sleep 4 --output "$T/w.out" "p" >"$T/id.txt" 2>"$T/detach.err" &
  dpid=$!
  python3 -c 'import glob,json,os,sys,time
for _ in range(100):
    try:
        p=glob.glob(sys.argv[1]+"/*/meta.json")[0]; d=json.load(open(p)); break
    except (IndexError, ValueError):
        time.sleep(0.05)
else:
    sys.exit("meta.json never became readable")
del d["model"]
with open(p+".new","w") as f: json.dump(d,f)
os.replace(p+".new",p)' "$T/emptyhome/.cache/codex-call/runs"
  wait "$dpid"
  id=$(cat "$T/id.txt")
  [[ "$id" =~ ^[A-Za-z0-9]{32}$ ]]
  for _ in $(seq 1 80); do
    run --separate-stderr raw --poll "$id"
    [ "$output" = "RUNNING" ] || break
    sleep 0.25
  done
  [ "$status" -eq 2 ]
  # `run` merges stderr into $output, and a failed poll prints the worker.log tail there first
  [[ "$output" == *"FAILED 1 meta.json has no model or no effort"* ]]
}
