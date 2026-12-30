#!/usr/bin/env bats
# 維護者在 repo 裡跑的 script（lint、run.sh、regen-builtin-lenses.sh）不受呼叫者環境影響：
# 使用者 shell 匯出的 CDPATH、含單引號的 repo 路徑。全部在拋棄式副本上跑。

setup() {
  ROOT="${BATS_TEST_DIRNAME}/.."
  # 目錄名含單引號：路徑若被直接拼進程式碼字面，這裡就會壞
  COPY="${BATS_TEST_TMPDIR}/it's a copy"
  mkdir -p "$COPY/bin" "$COPY/workflows"
  cp -R "$ROOT/references" "$ROOT/test" "$ROOT/CHANGELOG.md" "$COPY/"
  cp "$ROOT/bin/codex-call" "$COPY/bin/"
  cp "$ROOT/workflows/ensemble-workflow.js" "$COPY/workflows/"
  DECOY="${BATS_TEST_TMPDIR}/decoy"
  mkdir -p "$DECOY/test" "$DECOY/references"
}

@test "有 CDPATH 時，三支 lint 仍檢查自己所在的 plugin，不是 CDPATH 底下的同名目錄（#37）" {
  local s
  cd "$COPY"
  for s in lint-bats lint-changelog-counts lint-contract-enumerations; do
    run bash "test/$s.sh"
    [ "$status" -eq 0 ] || { echo "對照組就失敗了：$s"; echo "$output"; false; }
    local expected=$output
    CDPATH="$DECOY" run bash "test/$s.sh"
    [ "$status" -eq 0 ] || { echo "$s 跑到別的目錄去了：$output"; false; }
    [ "$output" = "$expected" ] || { echo "$s 的輸出不同：$output"; false; }
  done
}

@test "test/ 裡每一支會 cd 到自己那份 plugin 的 script，都在 cd 之前拿掉 CDPATH（#37）" {
  local f seen=0
  for f in "$ROOT"/test/*.sh; do
    grep -q '^cd "\$(dirname' "$f" || continue
    seen=$((seen + 1))
    awk '/^[[:space:]]*#/ {next} /^unset CDPATH( |$)/ {ok=1; exit} /cd / {exit} END {exit !ok}' "$f" || { echo "沒有先拿掉 CDPATH：$f"; false; }
  done
  [ "$seen" -ge 7 ]
}

@test "lint-ci-log-filter 的預設清單涵蓋 .yml、.yaml 與點開頭的檔名（GitHub 都會執行）（#75）" {
  local w="${BATS_TEST_TMPDIR}/mini" f
  mkdir -p "$w/.github/workflows" "$w/plugins/x/test"
  cp "$ROOT/test/lint-ci-log-filter.sh" "$w/plugins/x/test/"
  for f in a.yml b.yaml .c.yml .yml; do
    printf 'on: pull_request\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "${{ github.event.pull_request.title }}"\n' > "$w/.github/workflows/$f"
  done
  run bash "$w/plugins/x/test/lint-ci-log-filter.sh" --strict
  [ "$status" -eq 1 ]
  for f in a.yml b.yaml .c.yml .yml; do
    [[ "$output" == *"/workflows/$f"* ]] || { echo "沒有掃到 $f：$output"; false; }
  done
  rm -r "$w/.github"
  run bash "$w/plugins/x/test/lint-ci-log-filter.sh" --strict
  [ "$status" -eq 2 ]
  [[ "$output" == *"這條 lint 本次無法跑"* ]]
}

@test "regen-builtin-lenses.sh：路徑含單引號、有 CDPATH 時照樣重生，內容與 repo 裡的相同（#29）" {
  cd "$COPY"
  printf 'stale\n' > references/builtin-lenses.csv
  CDPATH="$DECOY" run bash references/regen-builtin-lenses.sh
  [ "$status" -eq 0 ] || { echo "$output"; false; }
  cmp references/builtin-lenses.csv "$ROOT/references/builtin-lenses.csv"
  [ ! -e "$DECOY/references/builtin-lenses.csv" ]
}

# 在只有兩支假測試（第一支失敗、第二支通過）的目錄裡執行一段 shell；兩支都要跑到，整體仍要失敗
runs_all_then_fails() {
  local d="${BATS_TEST_TMPDIR}/loop"
  mkdir -p "$d/test"
  printf 'console.log("RAN a"); process.exit(1)\n' > "$d/test/a.test.mjs"
  printf 'console.log("RAN b")\n' > "$d/test/b.test.mjs"
  cd "$d"
  run bash -e -c "$1"
  echo "$output"
  [ "$status" -ne 0 ]
  [[ "$output" == *"RAN a"*"RAN b"* ]]
}

@test "node 測試：一支失敗後其餘照跑，最後仍以失敗結束；run.sh 與 CI 相同（#33）" {
  local wf="$ROOT/../../.github/workflows/test.yml" cmd
  cmd="$(sed -n '/^for t in test\/\*\.test\.mjs/,/^\[ /p' "$ROOT/test/run.sh")"
  [ -n "$cmd" ]
  runs_all_then_fails "$cmd"
  [ -f "$wf" ] || skip "不是 monorepo 佈局，沒有 workflow"
  cmd="$(sed -n 's/^ *run: \(rc=0; for t in test\/\*\.test\.mjs.*\)$/\1/p' "$wf")"
  [ -n "$cmd" ] || { echo "workflow 的 node 測試那一步不是這個寫法"; false; }
  runs_all_then_fails "$cmd"
}
