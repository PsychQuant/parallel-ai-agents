#!/usr/bin/env bats
# 契約 §6 跨 uid 那一列說的「誰讀得到 run id」，必須和 bin/codex-call 的做法一致（#77）。
# worker 的 argv 帶著 id，別的 uid 用 ps 就讀得到；契約原本只寫「id 不可猜」。
# 只比對兩個檔的文字、不執行 codex-call，所以不是 macOS-only（檔名因此不用 codex-call- 開頭：
# 那個 glob 屬於 macos-swift-bats job）。檢查本身先在改壞的副本上證明會紅，比照 lint-*.sh 的 --selftest。

setup() {
  CONTRACT="${BATS_TEST_DIRNAME}/../references/codex-call-contract.md"
  CODE="${BATS_TEST_DIRNAME}/../bin/codex-call"
}

# $1 契約、$2 codex-call。不一致的每一點印一行，有就回 1。
check_run_id_disclosure() {
  local row want bad=0
  row=$(grep -E '^- 跨 uid：' "$1")
  [ "$(grep -c . <<<"$row")" -eq 1 ] || { echo "§6 要恰好有一列以「- 跨 uid：」開頭"; return 1; }
  if ! grep -qE '^ *p\.arguments = \[[^]]*"--_worker", id\]' "$2"; then
    echo "worker 的 argv 不再帶 id，§6 的跨 uid 列要跟著改"; return 1
  fi
  # 讀得到的來源（worker 與三個收 id 的命令）、怎麼讀、以及和 HOME 注入情境的組合，缺一不可
  for want in '--_worker <id>' '--poll' '--abort' '--force-reap' 'argv' 'ps -axo user,args' '不是秘密' '與 HOME 注入的組合'; do
    [[ "$row" == *"$want"* ]] || { echo "§6 的跨 uid 列沒有寫到：$want"; bad=1; }
  done
  return "$bad"
}

@test "selftest：契約只寫「id 不可猜」→ 紅（#77 之前的寫法）" {
  sed 's/^- 跨 uid：.*/- 跨 uid：`\/tmp` 不再涉入（base 在 HOME）；id 不可猜（CSPRNG 32 字元）；poll 不收路徑。/' \
    "$CONTRACT" > "$BATS_TEST_TMPDIR/old.md"
  run check_run_id_disclosure "$BATS_TEST_TMPDIR/old.md" "$CODE"
  [ "$status" -eq 1 ]
  [[ "$output" == *"--_worker <id>"* ]]
}

@test "selftest：worker 的 argv 不再帶 id、契約卻還說讀得到 → 紅（#77）" {
  sed 's/"--_worker", id\]/"--_worker"]/' "$CODE" > "$BATS_TEST_TMPDIR/codex-call"
  run check_run_id_disclosure "$CONTRACT" "$BATS_TEST_TMPDIR/codex-call"
  [ "$status" -eq 1 ]
  [[ "$output" == *"argv 不再帶 id"* ]]
}

@test "契約 §6 寫明 run id 在執行期間經 argv 讀得到，以及它和 HOME 注入情境的組合（#77）" {
  run check_run_id_disclosure "$CONTRACT" "$CODE"
  echo "$output"
  [ "$status" -eq 0 ]
}
