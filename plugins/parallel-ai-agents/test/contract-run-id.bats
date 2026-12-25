#!/usr/bin/env bats
# 契約 §6 跨 uid 那一列說的「誰讀得到 run id」，必須和 bin/codex-call 的做法一致（#77）。
# worker 的 argv 帶著 id，別的 uid 用 ps 就讀得到；契約原本只寫「id 不可猜」。
# 讀得到就植得進：--force-reap 比對的是 ps 印出的文字，一個檔名含 ` --_worker <id>` 的檔，會讓受害者拿它當參數的
# 程序被當成 worker。§2、§6 與程式註解都不能再說「植不進」「做不了什麼」。
# 只比對兩個檔的文字、不執行 codex-call，所以不是 macOS-only（檔名因此不用 codex-call- 開頭：
# 那個 glob 屬於 macos-swift-bats job）。檢查本身先在改壞的副本上證明會紅，比照 lint-*.sh 的 --selftest。

setup() {
  CONTRACT="${BATS_TEST_DIRNAME}/../references/codex-call-contract.md"
  CODE="${BATS_TEST_DIRNAME}/../bin/codex-call"
}

# $1 契約、$2 codex-call。不一致的每一點印一行，有就回 1。
check_run_id_disclosure() {
  local row reap want bad=0
  row=$(grep -E '^- 跨 uid：' "$1")
  [ "$(grep -c . <<<"$row")" -eq 1 ] || { echo "§6 要恰好有一列以「- 跨 uid：」開頭"; return 1; }
  if ! grep -qE '^ *p\.arguments = \[[^]]*"--_worker", id\]' "$2"; then
    echo "worker 的 argv 不再帶 id，§6 的跨 uid 列要跟著改"; return 1
  fi
  # 讀得到的來源（worker 與三個收 id 的命令）、怎麼讀、以及和 HOME 注入情境的組合，缺一不可
  for want in '--_worker <id>' '--poll' '--abort' '--force-reap' 'argv' 'ps -axo user,args' '不是秘密' '與 HOME 注入的組合'; do
    [[ "$row" == *"$want"* ]] || { echo "§6 的跨 uid 列沒有寫到：$want"; bad=1; }
  done
  # 讀到 id 的人能做的那一件事（檔名植入）：§6 與 §2 都要寫，而且哪裡都不能留著相反的保證
  [[ "$row" == *'檔名含 ` --_worker <id>`'* ]] || { echo "§6 的跨 uid 列沒有寫到：以檔名植入 id"; bad=1; }
  reap=$(grep -E '^- \*\*一定能終止 worker\*\*' "$1")
  [[ "$reap" == *'檔名植入'*'§6'* ]] || { echo "§2 的 --force-reap 沒有寫到檔名植入、或沒有指向 §6"; bad=1; }
  if grep -nE '拿到 id 仍做不了什麼|\*\*跨 uid\*\* 植不進' "$1" || grep -n "cannot be planted" "$2"; then
    echo "上面這幾行仍說讀到 id 的人植不進、做不了什麼"; bad=1
  fi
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

@test "selftest：契約沒寫「讀到 id 就能以檔名植入」、或還說植不進 → 紅（#77）" {
  sed 's/檔名/名稱/g' "$CONTRACT" > "$BATS_TEST_TMPDIR/silent.md"
  run check_run_id_disclosure "$BATS_TEST_TMPDIR/silent.md" "$CODE"
  [ "$status" -eq 1 ]
  [[ "$output" == *"§6 的跨 uid 列沒有寫到：以檔名植入 id"* ]]
  [[ "$output" == *"§2 的 --force-reap 沒有寫到檔名植入"* ]]

  { cat "$CODE"; echo "/// it cannot be planted on a victim's argv"; } > "$BATS_TEST_TMPDIR/codex-call"
  run check_run_id_disclosure "$CONTRACT" "$BATS_TEST_TMPDIR/codex-call"
  [ "$status" -eq 1 ]
  [[ "$output" == *"仍說讀到 id 的人植不進"* ]]
}

@test "契約 §6 寫明 run id 在執行期間經 argv 讀得到，以及它和 HOME 注入情境的組合（#77）" {
  run check_run_id_disclosure "$CONTRACT" "$CODE"
  echo "$output"
  [ "$status" -eq 0 ]
}
