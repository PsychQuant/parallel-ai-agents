#!/usr/bin/env bats
# pai-codex-repo 的 bats 測試（#125：讓 Codex 自己讀 repo 的那一席）。
#
# 跑法：bats test/pai-codex-repo.bats
# PATH 上的 codex 是替身：--version、sandbox（啟動前的實測）、exec 三種呼叫。它的行為由替身目錄裡的檔案決定，
# 不用環境變數——SUT 只傳白名單裡的環境變數，這件事本身有一則測試。替身照 `codex sandbox -C` 給的目錄與
# 「擋得住／擋不住／不能用」三種模式回答，不解析 profile；profile 對真的 Codex CLI 有沒有效不在這裡測
# （references/codex-repo-mode.md 的「試過什麼」）。

bats_require_minimum_version 1.5.0   # `run --separate-stderr`

setup() {
  BIN="${BATS_TEST_DIRNAME}/../bin/pai-codex-repo"
  T="$(cd "$BATS_TEST_TMPDIR" && pwd -P)"
  export HOME="$T/home"; mkdir -p "$HOME"
  unset CODEX_HOME
  BASE="$HOME/.cache/pai-codex-repo/runs"
  S="$T/stub"; mkdir -p "$S"
  printf '0.180.0' > "$S/version"; printf 'enforce' > "$S/sandbox"; printf 'ok' > "$S/mode"
  cat > "$S/codex" <<'SH'
#!/usr/bin/env bash
S="$(cd "$(dirname "$0")" && pwd)"
case "$1" in
  --version) echo "codex-cli $(cat "$S/version")"; exit 0 ;;
  sandbox)
    printf '%s\0' "$@" > "$S/sandbox.argv"
    while [ $# -gt 0 ]; do [ "$1" = -C ] && cd "$2"; shift; done
    case "$(cat "$S/sandbox")" in
      enforce) cat plain.txt; echo 'cat: .env: Permission denied' >&2 ;;
      leak) cat plain.txt .env ;;
      write) cat plain.txt; echo x > written ;;
      broken) echo 'sandbox-exec: not permitted' >&2; exit 71 ;;
    esac
    exit 0 ;;
  exec)
    echo x >> "$S/exec.count"
    printf '%s\0' "$@" > "$S/argv"
    env > "$S/env"
    wc -c < /dev/stdin | tr -d ' ' > "$S/stdin.bytes"
    pwd > "$S/pwd"
    last=''; prev=''
    for a in "$@"; do [ "$prev" = -o ] && last="$a"; prev="$a"; done
    if [ -d "$(dirname "$last")/in" ]; then cp -R "$(dirname "$last")/in" "$S/in"; fi
    case "$(cat "$S/mode")" in
      ok) echo 'noise on stdout'; printf 'HIGH src/a.js:1 broken\n' > "$last" ;;
      empty) : ;;
      fail) echo 'HTTP 429 usage_limit_reached' >&2
        for _ in $(seq 40); do echo 'warning: Filesystem deny-read glob `x` uses `**`. Non-macOS sandboxing does not support it natively' >&2; done
        exit 1 ;;
      hang) sleep 300 & echo $! > "$S/child"; echo started > "$S/started"; wait ;;
      wait) while [ ! -e "$S/go" ]; do sleep 0.1; done; printf 'ok\n' > "$last" ;;
    esac
    exit 0 ;;
esac
exit 9
SH
  chmod +x "$S/codex"
  PATH="$S:$PATH"
  R="$T/work/repo"; mkdir -p "$R/src"
  git -C "$R" init -q -b main
  printf 'one\ntwo\n' > "$R/src/a.js"
  git -C "$R" add -A; gcommit "$R"
  printf 'one\n2\n' > "$R/src/a.js"
  git -C "$R" diff > "$T/change.diff"
}

teardown() {
  if [ -s "${S:-/nonexistent}/child" ]; then kill -9 "$(cat "$S/child")" 2>/dev/null || true; fi
}

gcommit() { git -C "$1" -c user.email=t@t -c user.name=t -c commit.gpgsign=false commit -qm x; }

start() {   # 在 repo 裡啟動；參數接在固定的那一組後面
  run --separate-stderr "$BIN" --detach "$@" --model gpt-5.6-sol --effort high --service-tier fast \
    --max-time "${MAX:-60}" --instructions '你是審閱者'
  id="$output"
}

finish() {   # 輪詢到終態
  local n=0
  while [ "$n" -lt 60 ]; do
    run --separate-stderr "$BIN" --poll "$id" --wait 1
    if [ "$output" != RUNNING ]; then return 0; fi
    n=$((n + 1))
  done
  return 1
}

arg() { tr '\0' '\n' < "$S/argv"; }

gone() {   # pid 不在了（被收養而沒有人回收的 zombie 也算）
  local n=0 st
  while [ "$n" -lt 50 ]; do
    st="$(ps -o stat= -p "$1" 2>/dev/null || true)"
    case "$st" in ''|Z*) return 0 ;; esac
    sleep 0.1; n=$((n + 1))
  done
  return 1
}

@test "一次完整的 run：stdout 只有 id、DONE 是自己的輸出檔、內容是 Codex 的最後一則訊息" {
  cd "$R"
  start --diff "$T/change.diff"
  [ "$status" -eq 0 ]
  [[ "$output" =~ ^[0-9a-f]{32}$ ]]
  sha="$(git -C "$R" rev-parse HEAD)"
  [ "$stderr" = "PAI-CODEX-REPO: codex=0.180.0 commit=$sha branch=main changed=1 diff=applied moved=unknown" ]
  finish
  [ "$status" -eq 0 ]
  [ "$output" = "DONE $BASE/$id.out.md" ]
  [ "$stderr" = "PAI-CODEX-REPO: codex=0.180.0 commit=$sha branch=main changed=1 diff=applied moved=no" ]
  [ "$(cat "$BASE/$id.out.md")" = 'HIGH src/a.js:1 broken' ]
  # 再問一次，答案相同（agent 沒讀到第一次的輸出也不會重跑）
  run --separate-stderr "$BIN" --poll "$id" --wait 1
  [ "$output" = "DONE $BASE/$id.out.md" ]
  [ "$(wc -l < "$S/exec.count" | tr -d ' ')" -eq 1 ]
}

@test "exec 的參數：不帶 --sandbox（帶了 profile 就不生效）、用自己的 profile、不讀使用者設定、不詢問" {
  cd "$R"
  start --diff "$T/change.diff"; finish
  run arg
  [[ "$output" != *$'\n--sandbox'* ]]
  [[ "$output" != *$'\n-s\n'* ]]
  [[ "$output" == *$'\n--ignore-user-config\n'* ]]
  [[ "$output" == *$'\n--ephemeral\n'* ]]
  [[ "$output" == *$'\n-C\n'"$R"$'\n'* ]]
  [[ "$output" == *$'\ndefault_permissions="pai-read-repo"\n'* ]]
  [[ "$output" == *$'\napproval_policy="never"\n'* ]]
  [[ "$output" == *$'\nproject_doc_max_bytes=0\n'* ]]
  [[ "$output" == *$'\nweb_search="disabled"\n'* ]]
  [[ "$output" == *$'\nfeatures.apps=false\n'* ]]
  [[ "$output" == *'network={enabled=false}'* ]]
  [[ "$output" != *'"write"'* ]]
  # 0.180.0 遇到不認得的 -c 欄位就整個不執行；它不認得 tools.view_image（0.138.0 認得）
  [[ "$output" != *view_image* ]]
}

@test "有界執行：stdin 是空的（不是等不到 EOF 的 pipe），環境只有白名單裡的變數" {
  cd "$R"
  export GH_TOKEN=leak1 CODEX_API_KEY=leak2 AWS_SECRET_ACCESS_KEY=leak3
  start --diff "$T/change.diff" ; finish
  [ "$(cat "$S/stdin.bytes")" = 0 ]
  run grep -c 'leak[123]' "$S/env"
  [ "$output" = 0 ]
  run grep -c '^HOME=' "$S/env"
  [ "$output" = 1 ]
  # 呼叫端的 stdin 是一條不會關的 pipe 時，detach 照樣馬上回來（沒給 --context-stdin 就不讀它）
  mkfifo "$T/open"; exec 7<>"$T/open"
  run --separate-stderr timeout 20 "$BIN" --detach --diff "$T/change.diff" --model m --effort high \
    --service-tier fast --max-time 60 --instructions x <&7
  exec 7>&-
  [ "$status" -eq 0 ]; id="$output"
  finish
  [ "$(cat "$S/stdin.bytes")" = 0 ]
}

@test "輸入以檔案交給 Codex：context 與 diff 不進 argv，結束後連同 log 一起刪掉" {
  cd "$R"
  printf 'secret background\n' > "$T/bg.md"
  run --separate-stderr bash -c 'printf "%s\n" "CTX-MARK" | "$0" --detach --context-stdin --context-file "$1" --diff "$2" --model m --effort high --service-tier ultrafast --max-time 60 --instructions x' "$BIN" "$T/bg.md" "$T/change.diff"
  [ "$status" -eq 0 ]; id="$output"
  finish
  [ "$(cat "$S/in/context.md")" = CTX-MARK ]
  cmp "$S/in/change.diff" "$T/change.diff"
  cmp "$S/in/context-file.md" "$T/bg.md"
  run arg
  [[ "$output" != *CTX-MARK* ]]
  [[ "$output" == *"$BASE/$id/in/context.md"* ]]
  [[ "$output" == *$'\nservice_tier="ultrafast"\n'* ]]
  run ls "$BASE/$id"
  [ "$output" = "$(printf 'lock\nstatus.json\nsupervisor.log')" ]
}

@test "讀的樹：沒給 --root 時是目前目錄所在的整個工作樹；給了就用那一個" {
  cd "$R/src"
  start --diff "$T/change.diff"; finish
  [ "$(cat "$S/pwd")" = "$R" ]
  cd "$T"
  start --root "$R/src" --path "$R/src/a.js"; finish
  [ "$(cat "$S/pwd")" = "$R/src" ]
  run arg
  [[ "$output" == *'What to review: `a.js`'* ]]
}

@test "本機停在別的版本：diff=not-applied，也告訴 Codex；不改動 repo" {
  cd "$R"
  git checkout -q -- src/a.js
  before="$(git status --porcelain; git rev-parse HEAD; ls -lR .)"
  start --diff "$T/change.diff"
  [[ "$stderr" == *' branch=main changed=0 diff=not-applied '* ]]
  finish
  run arg
  [[ "$output" == *'The checkout does not hold the changed version'* ]]
  [ "$(git status --porcelain; git rev-parse HEAD; ls -lR .)" = "$before" ]
}

@test "讀到一半換了 commit：moved=yes" {
  cd "$R"
  printf 'wait' > "$S/mode"
  start --diff "$T/change.diff"
  git add -A; gcommit "$R"
  touch "$S/go"
  finish
  [[ "$output" == DONE* ]]
  [[ "$stderr" == *' moved=yes' ]]
}

@test "不在 git 裡：commit=none，照樣跑" {
  mkdir -p "$T/plain"; echo hi > "$T/plain/x.md"
  start --root "$T/plain" --path "$T/plain"
  [ "$status" -eq 0 ]
  [[ "$stderr" == *' commit=none branch=none changed=unknown diff=none '* ]]
  finish
  [[ "$output" == DONE* ]]
}

@test "沒有 codex、版本太舊、版本讀不出來：exit 1、stdout 空、說明原因，什麼都沒啟動" {
  cd "$R"
  printf '0.137.9' > "$S/version"
  start --diff "$T/change.diff"
  [ "$status" -eq 1 ]; [ -z "$output" ]
  [[ "$stderr" == *'too old: 0.137.9'*'0.138.0 or later'* ]]
  printf 'dev' > "$S/version"
  start --diff "$T/change.diff"
  [ "$status" -eq 1 ]; [[ "$stderr" == *'no version number'* ]]
  mkdir "$T/bin"
  for c in python3 git sh; do ln -s "$(command -v $c)" "$T/bin/$c"; done
  run --separate-stderr env PATH="$T/bin" "$BIN" --detach --diff "$T/change.diff" --model m --effort high \
    --service-tier fast --max-time 60 --instructions x
  [ "$status" -eq 1 ]; [ -z "$output" ]
  [[ "$stderr" == *'not on PATH'*'0.138.0 or later'* ]]
  [ ! -e "$S/exec.count" ]
}

@test "啟動前的實測：讀得到憑證檔、寫得進去、或 sandbox 不能用 → 不啟動" {
  cd "$R"
  for m in leak write broken; do
    printf '%s' "$m" > "$S/sandbox"
    start --diff "$T/change.diff"
    [ "$status" -eq 1 ]; [ -z "$output" ]
    [[ "$stderr" == *'started'* ]]
  done
  [[ "$stderr" == *'sandbox-exec: not permitted'* ]]
  [ ! -e "$S/exec.count" ]
  [ -z "$(ls "$BASE")" ]
}

@test "逾時：TIMEOUT（exit 3），連 codex 開的子程序一起殺掉，不重試" {
  cd "$R"
  printf 'hang' > "$S/mode"
  MAX=2 start --diff "$T/change.diff"
  finish
  [ "$status" -eq 3 ]; [ "$output" = TIMEOUT ]
  gone "$(cat "$S/child")"
  [ "$(wc -l < "$S/exec.count" | tr -d ' ')" -eq 1 ]
}

@test "codex exec 失敗或沒有最後一則訊息：FAILED（exit 2），原因在 stderr，不重試" {
  cd "$R"
  printf 'fail' > "$S/mode"
  start --diff "$T/change.diff"; finish
  [ "$status" -eq 2 ]; [ "$output" = 'FAILED codex exec ended with status 1' ]
  [[ "$stderr" == *'HTTP 429 usage_limit_reached'* ]]
  [[ "$stderr" != *'deny-read glob'* ]]
  [ ! -e "$BASE/$id.out.md" ]
  printf 'empty' > "$S/mode"
  start --diff "$T/change.diff"; finish
  [ "$status" -eq 2 ]; [ "$output" = 'FAILED codex exec ended without a final message' ]
  [ "$(wc -l < "$S/exec.count" | tr -d ' ')" -eq 2 ]
}

@test "--abort：印 ABORTED、殺掉整個 group；已經結束的 run 是 stdout 空、exit 0" {
  cd "$R"
  printf 'hang' > "$S/mode"
  start --diff "$T/change.diff"
  while [ ! -e "$S/started" ]; do sleep 0.1; done
  run "$BIN" --abort "$id"
  [ "$status" -eq 0 ]; [ "$output" = ABORTED ]
  gone "$(cat "$S/child")"
  run "$BIN" --abort "$id"
  [ "$status" -eq 0 ]; [ -z "$output" ]
}

@test "supervisor 不見了：下一次輪詢是 FAILED，不會一直 RUNNING" {
  cd "$R"
  printf 'hang' > "$S/mode"
  start --diff "$T/change.diff"
  while [ ! -e "$S/started" ]; do sleep 0.1; done
  pkill -9 -f "_supervise $BASE/$id"
  sleep 0.3
  run --separate-stderr "$BIN" --poll "$id" --wait 1
  [ "$status" -eq 2 ]
  [ "$output" = 'FAILED the supervising process is gone and left no result' ]
}

@test "拒絕的 root：家目錄與上層、憑證目錄、.git、含萬用字元的路徑、Codex 登入所在" {
  mkdir -p "$T/x/.ssh/keys" "$T/x/[slug]" "$T/x/holds/.codexhome"
  for d in / "$HOME" "$T" "$T/x/.ssh/keys" "$R/.git" "$T/x/[slug]"; do
    start --root "$d" --context-file "$T/change.diff"
    [ "$status" -eq 1 ]; [ -z "$output" ]
  done
  CODEX_HOME="$T/x/holds/.codexhome" start --root "$T/x/holds" --context-file "$T/change.diff"
  [ "$status" -eq 1 ]; [[ "$stderr" == *'CODEX_HOME'* ]]
  cd "$HOME"; start --context-file "$T/change.diff"
  [ "$status" -eq 1 ]; [[ "$stderr" == *'codexRepoPath'* ]]
}

@test "拒絕的輸入：root 外的路徑、憑證檔名、空的 diff、什麼都沒給、同時給兩種" {
  cd "$R"
  echo k > "$R/.env.local"; : > "$T/empty.diff"; echo o > "$T/work/outside.md"
  start --path "$T/work/outside.md"; [ "$status" -eq 1 ]; [[ "$stderr" == *'outside the directory'* ]]
  start --path "$R/.env.local"; [ "$status" -eq 1 ]; [[ "$stderr" == *'credential-like'* ]]
  start --diff "$T/empty.diff"; [ "$status" -eq 1 ]
  start; [ "$status" -eq 1 ]; [[ "$stderr" == *'nothing to review'* ]]
  start --diff "$T/change.diff" --path "$R/src"; [ "$status" -eq 1 ]
  [ ! -e "$S/exec.count" ]
}

@test "禁讀規則：pai-codex-bundle-dir 名單上的每一項都有，.git 與憑證目錄用確切路徑，不分大小寫" {
  mkdir -p "$R/pkg/.AWS" "$R/sub/.git" "$R/app/[id]/.ssh" "$R/.config/gh"
  cd "$R"
  start --diff "$T/change.diff"; finish
  run python3 - "$S/argv" "${BATS_TEST_DIRNAME}/../bin/pai-codex-bundle-dir" <<'PY'
import fnmatch, importlib.machinery, importlib.util, re, sys
sys.dont_write_bytecode = True
l = importlib.machinery.SourceFileLoader('b', sys.argv[2])
b = importlib.util.module_from_spec(importlib.util.spec_from_loader('b', l)); l.exec_module(b)
argv = open(sys.argv[1], 'rb').read().decode().split('\0')
rule = [a for a in argv if a.startswith('permissions.pai-read-repo=')][0]
inside = rule.split('":workspace_roots"={', 1)[1]
deny = re.findall(r'"([^"]+)"="deny"', inside)
globs = [d[3:] for d in deny if d.startswith('**/')]
hit = lambda n: any(fnmatch.fnmatchcase(n, g) for g in globs)
names = [n.decode() for n in b.SECRET_NAMES] + [p.decode() + 'x' for p in b.SECRET_PREFIXES] + ['x' + s.decode() for s in b.SECRET_SUFFIXES]
missed = [n for n in names if not (hit(n) and hit(n.upper()))]
assert not missed, missed
assert not hit('a.js') and not hit('README.md')
exact = {d for d in deny if not d.startswith('**/')}
assert exact == {'.git', 'pkg/.AWS', 'sub/.git', 'app/?id?/.ssh/**', '.config/gh'}, exact
assert '".":' not in rule and '"."="read"' in inside
print('ok')
PY
  [ "$output" = ok ]
}

@test "run id 不合法或不存在：exit 1、stdout 空；參數錯也是" {
  for i in ../../etc "$(printf 'a%.0s' {1..32})"; do
    run --separate-stderr "$BIN" --poll "$i" --wait 1
    [ "$status" -eq 1 ]; [ -z "$output" ]; [[ "$stderr" == *'run id'* ]]
  done
  run --separate-stderr "$BIN" --poll x --abort y; [ "$status" -eq 1 ]; [ -z "$output" ]
  run --separate-stderr "$BIN" --wait 1; [ "$status" -eq 1 ]
}

@test "run 目錄只有自己讀得到；超過一天的舊 run 在下一次啟動時清掉" {
  mkdir -p "$BASE/$(printf 'b%.0s' {1..32})"; echo old > "$BASE/$(printf 'b%.0s' {1..32}).out.md"
  touch -t 202001010000 "$BASE"/*
  cd "$R"
  start --diff "$T/change.diff"; finish
  run ls "$BASE"
  [ "$output" = "$(printf '%s\n%s.out.md' "$id" "$id")" ]
  [ -z "$(find "$BASE/$id" "$BASE/$id.out.md" -perm -g+r -o -perm -o+r)" ]
}
