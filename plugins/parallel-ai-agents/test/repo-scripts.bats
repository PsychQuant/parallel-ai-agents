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

@test "run.sh 在 cd 之前就拿掉 CDPATH（#37）" {
  awk '/^[[:space:]]*#/ {next} /^unset CDPATH$/ {ok=1; exit} /cd / {exit} END {exit !ok}' "$ROOT/test/run.sh"
}

@test "regen-builtin-lenses.sh：路徑含單引號、有 CDPATH 時照樣重生，內容與 repo 裡的相同（#29）" {
  cd "$COPY"
  printf 'stale\n' > references/builtin-lenses.csv
  CDPATH="$DECOY" run bash references/regen-builtin-lenses.sh
  [ "$status" -eq 0 ] || { echo "$output"; false; }
  cmp references/builtin-lenses.csv "$ROOT/references/builtin-lenses.csv"
  [ ! -e "$DECOY/references/builtin-lenses.csv" ]
}
