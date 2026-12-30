#!/usr/bin/env bats
# codex-call 背景模式（--detach / --poll / --abort）的行為測試（#37 換設計）。
#
# 這一層取代被退役的 test/pai-codex-review.bats。round 2 verify 證明 bash helper
# 累積的六個機制各自帶 race；現在 worker 是單一 Swift 程序、生存靠 fcntl record
# lock、身分靠 F_GETLK 的 l_pid、poll 只收 run id 不收路徑。
#
# CODEX_URL 寫死無法注入 mock server，所以用隱藏的 --_selftest-* 旗標：走**同一條**
# detach / lock / status / poll / abort 路徑，只把 streamCodex 換成 sleep + 寫檔。
#
# macOS-only（codex-call 是 #!/usr/bin/swift）——guard 沿用 codex-call-error-extract.bats。
# CI 的 macos-swift-bats job glob 是 test/codex-call-*.bats，本檔會被納入。

bats_require_minimum_version 1.5.0   # `run --separate-stderr`（round 7 起使用）

setup() {
  # #152：bats 在 setup 裡 skip 之後照樣跑 teardown。teardown 只在這個記號設了之後才清東西，
  # 否則 $TMP／$BASE 是外部環境繼承來的值（很多容器 export TMP=/tmp），rm -rf 會刪掉它。
  # 先 unset，外部環境帶進來的同名變數不算數。
  unset SETUP_DONE BASE
  BIN="${BATS_TEST_DIRNAME}/../bin/codex-call"
  [ "$(uname)" = "Darwin" ] && [ -x /usr/bin/swift ] \
    || skip "needs macOS + Xcode CLT swift (codex-call is a #!/usr/bin/swift script)"
  TMP="$(mktemp -d)"
  SETUP_DONE=1                               # 從這裡起 $TMP 是本測試自己建的
  export HOME_ORIG="$HOME"
  # 隔離 base：contract §3 說 base 在 $HOME 之下，測試用假 HOME 免得污染真的
  # 注意：HOME 只隔離 run base，不隔離憑證（AUTH_FILE 走 passwd db，round 4 R4-6）——擋住測試打線上
  # API 的唯一機制是 --_selftest-*；任何沒帶 selftest 旗標的 detach／同步呼叫都會真的發 HTTPS。
  export HOME="$TMP/home"; mkdir -p "$HOME"
  BASE="$HOME/.cache/codex-call/runs"
  # worker 的命令列是 `swift-frontend … -interpret <realpath of codex-call> … -- --_worker <id>`；
  # 只數屬於本 checkout 的 worker（round 5 F-3：裸 `pgrep -f -- "--_worker"` 是機器全域，多 lens 平行時 6/6 假 RED）
  BIN_REAL="$(cd "${BATS_TEST_DIRNAME}/../bin" && pwd -P)/codex-call"
}

own_workers() { pgrep -f -- "-interpret $BIN_REAL .* --_worker"; }

# round 9 Stage B：claim 是 `<id>/claim` 上的 fcntl 寫鎖（與 worker 鎖同一個原語），檔案由 doDetach
# 在 spawn worker 之前建立、caller 永不建立。模擬「另一個 caller 正在 finalize」＝從另一個程序持有那把鎖
# 30 s；python 的 lockf 就是 fcntl F_SETLK。
no_worker_for() {  # $1=id → 只等「這一個 run」的 worker 消失（最多 6 s）。
  # round 9：`own_workers` 是 checkout 級的，一個案例留下的孤兒會污染後面每一個案例的斷言
  # （round 5 F-3 把 scope 從機器全域縮到 checkout，這裡再縮到 run id）。
  for _ in $(seq 1 60); do pgrep -f -- "-interpret $BIN_REAL .* --_worker $1" >/dev/null 2>&1 || return 0; sleep 0.1; done
  return 1
}

no_own_workers() {  # 鎖釋放到程序真的消失有毫秒級時差；滿載時（整套平行、CI runner）可到數秒——最多等 6 s
  for _ in $(seq 1 60); do own_workers >/dev/null 2>&1 || return 0; sleep 0.1; done
  own_workers >/dev/null 2>&1 && return 1; return 0
}

wait_claim_taken() {  # $1=<run dir> → 等到 claim 鎖被「別人」持有（最多 30 s）
  # round 9：claim 不再改名，沒有可觀察的檔案系統事件。用唯讀的 F_GETLK 查詢誰持鎖——
  # 不自己取鎖（取了會跟正在 claim 的 caller 搶，把被測行為改掉）。
  # 這取代固定延遲：滿載時 swift 啟動 2–6 s 不等，賭時間會隨機失敗（round 9 實測）。
  python3 -c 'import fcntl,os,struct,sys,time
FMT="qqihh"
d=sys.argv[1]
for _ in range(600):
    try: fd=os.open(d+"/claim", os.O_RDONLY)
    except OSError: time.sleep(0.05); continue
    try:
        res=fcntl.fcntl(fd, fcntl.F_GETLK, struct.pack(FMT,0,0,0,fcntl.F_WRLCK,0))
        if struct.unpack(FMT,res)[3] != fcntl.F_UNLCK: os.close(fd); sys.exit(0)
    except OSError: pass
    os.close(fd); time.sleep(0.05)
sys.exit(1)' "$1"
}

hold_claim() {  # $1=<run dir> → 印出持鎖程序 pid
  python3 -c 'import fcntl,os,sys,time
fd=os.open(sys.argv[1]+"/claim",os.O_RDWR|os.O_CREAT,0o600)
fcntl.lockf(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
time.sleep(30)' "$1" >/dev/null 2>&1 &
  echo $!
}

teardown() {
  [ -n "${SETUP_DONE:-}" ] || return 0       # #152：setup 在 mktemp 之前 skip／失敗，沒有東西要清
  # 清掉本測試留下的 worker —— 走契約的 --abort，不用 pkill -f 盲殺
  # （`pkill -f _worker` 會殺到任何 argv 含 _worker 的無關程序）。
  # BASE 沒設（setup 在設它之前失敗）時不迴圈：否則展開成 `/*/`。
  if [ -n "${BASE:-}" ]; then
    for d in "$BASE"/*/; do
      [ -d "$d" ] || continue
      "$BIN" --abort "$(basename "$d")" >/dev/null 2>&1 || true
    done
  fi
  export HOME="$HOME_ORIG"
  chflags -R nouchg "$TMP" 2>/dev/null || true       # round 5 F-11：uchg 案例被中途殺掉時 rm -rf 會失敗
  rm -rf "$TMP"
}

wait_terminal() {  # $1=id → 設 POLL_OUT / POLL_RC
  for _ in $(seq 1 60); do
    # `X=$(cmd)` 會把 cmd 的 exit code 帶出來，bats 的 errexit 在 FAILED(2) 時會炸掉本函式。
    # 用 && / || 把 exit code 收進變數，不讓它逃逸。
    if POLL_OUT=$("$BIN" --poll "$1" 2>/dev/null); then POLL_RC=0; else POLL_RC=$?; fi
    [ "$POLL_OUT" = "RUNNING" ] || return 0
    sleep 0.25
  done
  return 1
}

@test "detach 立即返回並印出 32 字元 run id" {
  # worker sleep 30：若 detach 被阻塞到 worker 結束，elapsed ≥ 30；正常只有 swift cold
  # start（~1.5 s，機器忙時數秒）。門檻 15 與 30 之間留足夠空隙，不跟 CPU 競爭賭 timing。
  S=$(date +%s)
  # --max-time 是 Int 的最大值：以前期限的加法溢位，每一次 --poll 都當掉
  run "$BIN" --detach --model m --effort e --max-time 9223372036854775807 --_selftest-sleep 30 --instructions i "prompt"
  E=$(date +%s)
  [ "$status" -eq 0 ]
  [[ "$output" =~ ^[A-Za-z0-9]{32}$ ]]
  [ $((E - S)) -lt 15 ]
  [ -d "$BASE/$output" ]
  # R3-C1 readiness：detach 返回時 worker 必須已持鎖（lock 檔存在），否則此刻的 poll
  # 會把合法 run 判成 terminal 並清除（實測視窗 0.6–1.0 s）
  [ -f "$BASE/$output/lock" ]
  run "$BIN" --poll "$output"; [ "$status" -eq 0 ]; [ "$output" = "RUNNING" ]
  "$BIN" --abort "$output" >/dev/null 2>&1 || true
}

@test "poll：RUNNING → DONE <path>，輸出在 <base>/<id>.out.md，run 目錄已清" {
  # sleep 5：第一次 poll 自己的 swift 啟動就要 ~1.5 s，worker 太短會在 poll 前結束
  run "$BIN" --detach --model m --effort e --_selftest-sleep 5 --instructions i "prompt"
  id="$output"
  run "$BIN" --poll "$id"; [ "$status" -eq 0 ]; [ "$output" = "RUNNING" ]
  wait_terminal "$id"
  [ "$POLL_RC" -eq 0 ]
  [[ "$POLL_OUT" == DONE\ * ]]
  out="${POLL_OUT#DONE }"
  [ "$out" = "$BASE/$id.out.md" ]
  grep -q SELFTEST "$out"
  [ ! -d "$BASE/$id" ]
}

@test "--output 給定時 worker 直接寫該路徑，DONE 印出同一路徑" {
  run "$BIN" --detach --model m --effort e --output "$TMP/mine.md" --_selftest-sleep 1 --instructions i "prompt"
  id="$output"
  wait_terminal "$id"
  [ "$POLL_OUT" = "DONE $TMP/mine.md" ]
  grep -q SELFTEST "$TMP/mine.md"
  # 相對路徑以 --detach 當時的目錄為準；以前 --poll 用自己的目錄找，會說 FAILED，或把那裡的同名舊檔當成結果
  mkdir "$TMP/a" "$TMP/b"; echo stale >"$TMP/b/rel.md"
  cd "$TMP/a"
  run "$BIN" --detach --model m --effort e --output rel.md --_selftest-sleep 1 "prompt"
  id="$output"
  cd "$TMP/b"
  wait_terminal "$id"
  cd "$BATS_TEST_DIRNAME"       # teardown 會刪掉 $TMP
  [ "$POLL_RC" -eq 0 ]
  [[ "$POLL_OUT" == "DONE /"*"/a/rel.md" ]]
  grep -q SELFTEST "${POLL_OUT#DONE }"
}

@test "abort 殺掉持鎖的 worker，run 目錄已清，程序不存在" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 60 --instructions i "prompt"
  id="$output"
  sleep 1
  pgrep -f -- "--_worker $id" >/dev/null      # worker 存活
  run --separate-stderr "$BIN" --abort "$id"
  [ "$status" -eq 0 ]; [ "$output" = "ABORTED" ]
  sleep 1
  run pgrep -f -- "--_worker $id"; [ "$status" -ne 0 ]   # 已死，無 orphan（`! cmd` 在中段被 errexit 豁免，round 3 regression §5）
  [ ! -d "$BASE/$id" ]
  [ ! -e "$BASE/$id.out.md" ]                 # R3-H8：預設輸出檔一併清除，不留孤兒
}

@test "R3-H8 abort 不動 caller 給的 --output（所有權在 caller）" {
  printf 'CALLER_OWNED\n' > "$TMP/mine.md"
  run "$BIN" --detach --model m --effort e --output "$TMP/mine.md" --_selftest-sleep 60 --instructions i "prompt"
  id="$output"
  run "$BIN" --abort "$id"; [ "$status" -eq 0 ]
  [ -f "$TMP/mine.md" ]; grep -q CALLER_OWNED "$TMP/mine.md"
}

@test "R3-H8 FAILED 也清除預設輸出檔" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --_selftest-fail --instructions i "prompt"
  id="$output"
  wait_terminal "$id"; [ "$POLL_RC" -eq 2 ]
  [ ! -e "$BASE/$id.out.md" ]
}

@test "worker 失敗 → FAILED <reason>、exit 2、run 已清" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --_selftest-fail --instructions i "prompt"
  id="$output"
  wait_terminal "$id"
  [ "$POLL_RC" -eq 2 ]
  [[ "$POLL_OUT" == FAILED* ]]
  [ ! -d "$BASE/$id" ]
}

@test "status 缺失 → FAILED（fail-closed），不得回 DONE" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --instructions i "prompt"
  id="$output"
  wait_terminal "$id" >/dev/null || true
  # 重建一個「worker 已結束、但 status 不存在」的 run：手動製造
  mkdir -p "$BASE/$id"
  printf '{"selftest_sleep":0,"output":"%s","max_time":30,"started_at":%s}\n' "$BASE/$id.out.md" "$(date +%s)" > "$BASE/$id/meta.json"
  printf 'x\n' > "$BASE/$id.out.md"
  : > "$BASE/$id/claim"   # round 9：claim 檔由 doDetach 建立、caller 永不建立——手造的 run 要自己放
  run --separate-stderr "$BIN" --poll "$id"
  [ "$status" -eq 2 ]
  [[ "$output" == FAILED* ]]
}

@test "poll 端兜底：持鎖超過 max-time + grace → TIMEOUT exit 3，持鎖者被殺" {
  run "$BIN" --detach --model m --effort e --max-time 1 --_selftest-grace 1 --_selftest-sleep 60 --instructions i "prompt"
  id="$output"
  sleep 3
  run --separate-stderr "$BIN" --poll "$id"
  [ "$status" -eq 3 ]; [ "$output" = "TIMEOUT" ]
  sleep 1
  run pgrep -f -- "--_worker $id"; [ "$status" -ne 0 ]   # 持鎖者真的被殺（round 3 regression §5）
  [ ! -d "$BASE/$id" ]
}

@test "偽造 id：格式錯 / 不存在 / 路徑 → exit 1，且不對任何程序發訊號" {
  sleep 40 & victim=$!
  run "$BIN" --poll "abc";                                    [ "$status" -eq 1 ]
  run "$BIN" --poll "$(printf 'a%.0s' $(seq 1 32))";          [ "$status" -eq 1 ]   # 合法格式但不存在
  run "$BIN" --poll "../../../../tmp/x";                      [ "$status" -eq 1 ]
  run "$BIN" --abort "/tmp/x";                                [ "$status" -eq 1 ]
  # round 3 regression §4：穿越目標必須真的存在，否則 fileExists 就擋下、validRunId 零覆蓋
  mkdir -p "$TMP/outside"; printf 'precious\n' > "$TMP/outside/precious.txt"
  printf '{"selftest_sleep":0,"output":"/tmp/nope","max_time":30,"started_at":%s}\n' "$(date +%s)" > "$TMP/outside/meta.json"
  run "$BIN" --abort "../../../../outside";                   [ "$status" -eq 1 ]
  [ -f "$TMP/outside/precious.txt" ]                          # 目錄與內容都還在
  kill -0 "$victim"                                           # 無關程序仍活
  kill -9 "$victim" 2>/dev/null || true
}

@test "偽造 run 目錄（無人持鎖）→ 讀不到 status → FAILED，不殺任何程序" {
  sleep 40 & victim=$!
  fid="$(printf 'b%.0s' $(seq 1 32))"
  mkdir -p "$BASE/$fid"
  printf '{"selftest_sleep":0,"output":"/tmp/nope","max_time":30,"started_at":%s}\n' "$(date +%s)" > "$BASE/$fid/meta.json"
  printf '%s\n' "$victim" > "$BASE/$fid/pid"          # 舊設計會讀這個檔 —— 新設計不得
  : > "$BASE/$fid/claim"   # round 9：claim 檔由 doDetach 建立、caller 永不建立——手造的 run 要自己放

  run --separate-stderr "$BIN" --abort "$fid"
  [ "$status" -eq 0 ]; [ "$output" = "ABORTED" ]     # R3：abort 對無人持鎖的 run 是 no-signal 清除
  [ ! -d "$BASE/$fid" ]
  kill -0 "$victim"                                    # victim 必須還活著
  kill -9 "$victim" 2>/dev/null || true
}

@test "兩個 poll 併發於 DONE：恰好一個回 DONE（原子 claim）" {
  # round 3 regression §6：單輪偵測力約 35%，跑三輪把「原子 claim 被拿掉」的漏檢率壓到 ~4%
  for round in 1 2 3; do
    run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --instructions i "prompt"
    id="$output"
    sleep 3   # 讓 worker 結束但不 poll
    "$BIN" --poll "$id" > "$TMP/p1" 2>/dev/null &
    "$BIN" --poll "$id" > "$TMP/p2" 2>/dev/null &
    wait
    n=$(cat "$TMP/p1" "$TMP/p2" | grep -c '^DONE ')
    [ "$n" -eq 1 ]
  done
}

@test "detach 的參數錯誤同步浮現：空 prompt → exit 非零、不建 run" {
  run "$BIN" --detach --model m --effort e --instructions i ""
  [ "$status" -ne 0 ]
  [ -z "$(ls -A "$BASE" 2>/dev/null)" ]
}
@test "R3-H5 同步路徑順序不變：缺 --output 時先報 --output is required（不先讀 prompt）" {
  run "$BIN" --model m --effort e "some prompt"
  [ "$status" -ne 0 ]
  [[ "$output" == *"--output is required"* ]]
  # 缺 --output 且 prompt-file 不存在 → 仍是 --output 先報（原順序）
  run "$BIN" --model m --effort e --prompt-file "$TMP/does-not-exist"
  [[ "$output" == *"--output is required"* ]]
}

@test "R3-M3 模式互斥：--detach 與 --poll 同時給 → exit 1，不靜默擇一" {
  run "$BIN" --detach --model m --effort e --poll "$(printf 'c%.0s' $(seq 1 32))" --instructions i "p"
  [ "$status" -eq 1 ]
  [ -z "$(ls -A "$BASE" 2>/dev/null)" ]
}

@test "R3-M1 worker 啟動失敗 → detach 同步失敗、不印 id、不留 run" {
  # 讓 worker 一定拿不到鎖：預先在 run 目錄放一個被別人持有的 lock？無法預知 id。
  # 改用可控的失敗：把 HOME 指到不可寫的目錄 → hardenBase / ensureDir 同步失敗。
  export HOME="$TMP/ro"; mkdir -p "$HOME"; chmod 500 "$HOME"
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --instructions i "p"
  chmod 700 "$HOME"
  [ "$status" -ne 0 ]
  [[ ! "$output" =~ ^[A-Za-z0-9]{32}$ ]]
}

@test "R3-H6 base 中間層是 symlink → detach 拒絕" {
  mkdir -p "$TMP/elsewhere"; mkdir -p "$HOME/.cache"
  ln -s "$TMP/elsewhere" "$HOME/.cache/codex-call"
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --instructions i "p"
  [ "$status" -ne 0 ]
  [[ "$output" == *"symlink"* ]] || [[ "$output" == *"refusing"* ]]
  [ ! -e "$TMP/elsewhere/runs" ]                      # R4-S4：拒絕前不在不受信目標下建任何東西
  [[ "$output" != *"could not remove"* ]]              # R4-S4：沒建過的 run 目錄不該有誤導的清理 warning
}

@test "R3-Sec-H1 lock 檔被換成指向 victim 持鎖檔的 hard link → abort 拒絕、victim 存活" {
  # victim：一個持有 fcntl 鎖的程序（用 codex-call 自己的 worker 當 victim 最省事）
  run "$BIN" --detach --model m --effort e --_selftest-sleep 60 --instructions i "victim"
  vid="$output"; vpid=$(pgrep -f -- "--_worker $vid" | head -1)
  # 攻擊者的 run：偽造目錄，lock 硬連結到 victim 的 lock
  aid="$(printf 'd%.0s' $(seq 1 32))"; mkdir -p "$BASE/$aid"
  printf '{"selftest_sleep":0,"output":"/tmp/x","max_time":30,"started_at":%s}
' "$(date +%s)" > "$BASE/$aid/meta.json"
  ln "$BASE/$vid/lock" "$BASE/$aid/lock"
  run "$BIN" --abort "$aid"
  [ "$status" -eq 1 ]; [ -d "$BASE/$aid" ]            # R4-S1：完整性失敗 = exit 1、不清 run（fail-closed）
  kill -0 "$vpid"                                     # victim 必須還活著（st_nlink==2 → 拒絕）
  run "$BIN" --poll "$aid"
  [ "$status" -eq 1 ]; [ -d "$BASE/$aid" ]            # poll 同理：不判為終止、不刪、不孤兒化任何 worker
  kill -0 "$vpid"
  rm -f "$BASE/$aid/lock"                             # 拆掉硬連結，victim 的 lock 回到 nlink==1
  "$BIN" --abort "$vid" >/dev/null 2>&1 || true
}

@test "R3-Sec-M2 已完成但未 claim 的 run，第二個 --_worker 不得重跑" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --instructions i "p"
  id="$output"; sleep 3                               # 讓 worker 結束、status 已寫、尚未 poll
  before=$(stat -f %m "$BASE/$id/status")
  run "$BIN" --_worker "$id"; [ "$status" -ne 0 ]     # 拒絕
  after=$(stat -f %m "$BASE/$id/status")
  [ "$before" = "$after" ]                            # status 沒被覆寫
  "$BIN" --poll "$id" >/dev/null 2>&1 || true
}

@test "R3-L3 status token：3-auth-error 不得判 TIMEOUT，只有 TIMEOUT token 才是" {
  for s in "3 auth.json missing tokens.access_token/refresh_token" "TIMEOUT Hard timeout after 600s"; do
    xid="$(printf 'g%.0s' $(seq 1 32))"; mkdir -p "$BASE/$xid"
    printf '{"selftest_sleep":0,"output":"/tmp/nope","max_time":30,"started_at":%s}\n' "$(date +%s)" > "$BASE/$xid/meta.json"
    printf '%s\n' "$s" > "$BASE/$xid/status"
    : > "$BASE/$xid/claim"   # round 9：claim 檔由 doDetach 建立、caller 永不建立——手造的 run 要自己放

    run --separate-stderr "$BIN" --poll "$xid"
    case "$s" in
      TIMEOUT*) [ "$status" -eq 3 ]; [ "$output" = "TIMEOUT" ] ;;
      *)        [ "$status" -eq 2 ]; [[ "$output" == "FAILED 3 auth"* ]] ;;
    esac
  done
}

@test "R3-L4 status 0 但輸出缺失 → FAILED output missing or empty（不是 FAILED 0）" {
  xid="$(printf 'h%.0s' $(seq 1 32))"; mkdir -p "$BASE/$xid"
  printf '{"selftest_sleep":0,"output":"%s","max_time":30,"started_at":%s}\n' "$TMP/absent.md" "$(date +%s)" > "$BASE/$xid/meta.json"
  printf '0\n' > "$BASE/$xid/status"
  : > "$BASE/$xid/claim"   # round 9：claim 檔由 doDetach 建立、caller 永不建立——手造的 run 要自己放
  run --separate-stderr "$BIN" --poll "$xid"
  [ "$status" -eq 2 ]; [ "$output" = "FAILED output missing or empty" ]
}

@test "R3-Reg7 status 非零但 caller 的輸出檔非空 → FAILED，不得 DONE，檔案不動" {
  xid="$(printf 'i%.0s' $(seq 1 32))"; mkdir -p "$BASE/$xid"
  printf 'old but non-empty\n' > "$TMP/prev.md"
  printf '{"selftest_sleep":0,"output":"%s","max_time":30,"started_at":%s}\n' "$TMP/prev.md" "$(date +%s)" > "$BASE/$xid/meta.json"
  printf '9 boom\n' > "$BASE/$xid/status"
  : > "$BASE/$xid/claim"   # round 9：claim 檔由 doDetach 建立、caller 永不建立——手造的 run 要自己放

  run --separate-stderr "$BIN" --poll "$xid"
  [ "$status" -eq 2 ]; [[ "$output" == "FAILED 9 boom"* ]]
  [ -f "$TMP/prev.md" ]
}

@test "R3-Reg8 持鎖中 meta 損毀 → fail-closed：TIMEOUT exit 3、worker 被殺、run 已清" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 60 --instructions i "p"
  id="$output"
  printf 'garbage\n' > "$BASE/$id/meta.json"
  run --separate-stderr "$BIN" --poll "$id"
  [ "$status" -eq 3 ]; [ "$output" = "TIMEOUT" ]
  sleep 1
  run pgrep -f -- "--_worker $id"; [ "$status" -ne 0 ]
  [ ! -d "$BASE/$id" ]
}

@test "R3-L7 --detach 的 --max-time 必須是正整數：0 / abc / -5 → exit 非零、不建 run" {
  run "$BIN" --detach --model m --effort e --max-time 0 --instructions i "p";    [ "$status" -ne 0 ]
  run "$BIN" --detach --model m --effort e --max-time abc --instructions i "p";  [ "$status" -ne 0 ]
  run "$BIN" --detach --model m --effort e --max-time -5 --instructions i "p";   [ "$status" -ne 0 ]
  [ -z "$(ls -A "$BASE" 2>/dev/null)" ]
}

@test "R3-L9 --_selftest-grace 沒有 --_selftest-sleep 時拒絕（不得改寫 production 兜底）" {
  run "$BIN" --detach --model m --effort e --_selftest-grace 1 --instructions i "p"
  [ "$status" -ne 0 ]
  [ -z "$(ls -A "$BASE" 2>/dev/null)" ]
}

@test "R3-M5 abort 清不掉 run 目錄 → FAILED exit 2，不得印 ABORTED" {
  fid="$(printf 'e%.0s' $(seq 1 32))"; mkdir -p "$BASE/$fid"
  printf '{"selftest_sleep":0,"output":"/tmp/nope","max_time":30,"started_at":%s}\n' "$(date +%s)" > "$BASE/$fid/meta.json"
  : > "$BASE/$fid/claim"   # round 9：claim 檔由 doDetach 建立、caller 永不建立——手造的 run 要自己放
  chflags uchg "$BASE/$fid/meta.json"
  run "$BIN" --abort "$fid"
  chflags nouchg "$BASE/$fid/meta.json" 2>/dev/null || chflags nouchg "$BASE/$fid/meta.json" 2>/dev/null || true
  # bats 的 run 把 stderr 併進 $output：stderr 的 warning 行在前、stdout 的 FAILED 在後 → 比子字串
  [ "$status" -eq 2 ]; [[ "$output" == *"FAILED could not remove run dir"* ]]; [[ "$output" != *ABORTED* ]]
  [ -d "$BASE/$fid" ]                            # 已 claim（持鎖）但清不掉 → 原地保留
}

@test "R3-L10/R9 沒人持 claim 的既有 run → 下一個 poll 就是唯一 finalizer（不看年齡、無接手特例）；claim 被另一程序持鎖 → exit 1 concurrent" {
  sid="$(printf 'f%.0s' $(seq 1 32))"; mkdir -p "$BASE/$sid"
  printf 'x\n' > "$TMP/stale.out"
  printf '{"selftest_sleep":0,"output":"%s","max_time":30,"started_at":%s}\n' "$TMP/stale.out" "$(date +%s)" > "$BASE/$sid/meta.json"
  printf '0\n' > "$BASE/$sid/status"
  : > "$BASE/$sid/claim"   # round 9：claim 檔由 doDetach 建立、caller 永不建立——手造的 fixture 要自己放
  run "$BIN" --poll "$sid"                            # 沒人持 claim 鎖 → 這個 caller 就是唯一 finalizer（round 9：接手不再是分支，就是拿鎖）
  [ "$status" -eq 0 ]; [ "$output" = "DONE $TMP/stale.out" ]
  [ ! -d "$BASE/$sid" ]
  mkdir -p "$BASE/$sid"
  printf '{"selftest_sleep":0,"output":"%s","max_time":30,"started_at":%s}\n' "$TMP/stale.out" "$(date +%s)" > "$BASE/$sid/meta.json"
  printf '0\n' > "$BASE/$sid/status"
  : > "$BASE/$sid/claim"   # round 9：claim 檔由 doDetach 建立、caller 永不建立——手造的 fixture 要自己放
  hp=$(hold_claim "$BASE/$sid"); sleep 0.5
  run "$BIN" --poll "$sid"
  [ "$status" -eq 1 ]; [[ "$output" == *concurrent* ]]
  [ -d "$BASE/$sid" ]; [ -f "$BASE/$sid/status" ]
  kill "$hp" 2>/dev/null || true
}

@test "R4-B1 瞬間完成的 worker（--_selftest-sleep 0）：detach 必須成功、poll 回 DONE（DA 鏡射 race，六連跑）" {
  for i in 1 2 3 4 5 6; do
    run "$BIN" --detach --model m --effort e --_selftest-sleep 0 --instructions i "p"
    [ "$status" -eq 0 ]; [[ "$output" =~ ^[A-Za-z0-9]{32}$ ]]
    id="$output"
    wait_terminal "$id"
    [ "$POLL_RC" -eq 0 ]; [[ "$POLL_OUT" == DONE\ * ]]
  done
}

@test "R4-X2 FAILED 時 stderr 附 worker.log 尾段（診斷不隨 run 一起消失）" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --_selftest-fail --instructions i "p"
  id="$output"
  sleep 3
  run "$BIN" --poll "$id"
  [ "$status" -eq 2 ]
  [[ "$output" == *"worker.log tail"* ]]
  [[ "$output" == *"worker finished: 9"* ]]
}

@test "R4-GC detach 回收 >24h 且無人持鎖的 run／.out.md，保留新鮮的與持鎖中的" {
  mkdir -p "$BASE"
  old="$(printf 'j%.0s' $(seq 1 32))"; new="$(printf 'k%.0s' $(seq 1 32))"
  mkdir -p "$BASE/$old" "$BASE/$new"; printf 'x\n' > "$BASE/$old.out.md"; printf 'x\n' > "$BASE/$new.out.md"
  touch -t 202001010000 "$BASE/$old" "$BASE/$old.out.md"
  mkdir -p "$BASE/not-a-run"; touch -t 202001010000 "$BASE/not-a-run"
  run --separate-stderr "$BIN" --detach --model m --effort e --_selftest-sleep 60 --instructions i "live"   # 掃 $old 時 stderr 有一行（#52）
  live="$output"
  touch -t 202001010000 "$BASE/$live"                 # 舊 mtime 但持鎖中 → 必須留下
  lpid=$(pgrep -f -- "--_worker $live" | head -1)
  bad="$(printf 'r%.0s' $(seq 1 32))"; mkdir -p "$BASE/$bad"; ln "$BASE/$live/lock" "$BASE/$bad/lock"   # F-5：舊、無 status、lock 不可信
  printf '{"selftest_sleep":0,"output":"/tmp/x","max_time":30,"started_at":1}\n' > "$BASE/$bad/meta.json"; touch -t 202001010000 "$BASE/$bad"
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --instructions i "p"
  [ "$status" -eq 0 ]
  [ ! -e "$BASE/$old" ]; [ ! -e "$BASE/$old.out.md" ]
  [ -d "$BASE/$new" ]; [ -f "$BASE/$new.out.md" ]; [ -d "$BASE/not-a-run" ]; [ -d "$BASE/$live" ]
  [ -d "$BASE/$bad" ]; kill -0 "$lpid"                # untrusted 舊 run 不被 GC 碰、victim 存活（F-5）
  rm -f "$BASE/$bad/lock"
}

@test "R4-L1 status token 依 (domain, code)：NSURLErrorDomain/-1001 與 codex-call/408 → TIMEOUT；其餘 → code" {
  run "$BIN" --_selftest-classify NSURLErrorDomain -1001; [ "$status" -eq 0 ]; [[ "$output" == TIMEOUT* ]]
  run "$BIN" --_selftest-classify codex-call 408;         [[ "$output" == TIMEOUT* ]]
  run "$BIN" --_selftest-classify codex-call 3;           [[ "$output" == "3 probe"* ]]
  run "$BIN" --_selftest-classify NSURLErrorDomain -1009; [[ "$output" == "-1009 probe"* ]]
}

@test "R4-L2/R9/R10 claim 因非併發原因失敗（claim 檔 000 → EACCES）→ exit 1、訊息不說 concurrent、run 原地保留" {
  xid="$(printf 'l%.0s' $(seq 1 32))"; mkdir -p "$BASE/$xid"
  printf '{"selftest_sleep":0,"output":"/tmp/nope","max_time":30,"started_at":%s}\n' "$(date +%s)" > "$BASE/$xid/meta.json"
  printf '0\n' > "$BASE/$xid/status"
  # round 10：原 fixture 沒放 claim 檔、只對目錄 chflags uchg——那是 round 8 以前「caller 會建立 claim」時代的
  # EACCES 入口；round 9 之後 caller 不建立，open 直接 ENOENT，實際走的是「claim 不在」那條（round 10 R9-REG-A
  # 改了它的訊息）。EACCES 要 claim 真的在而開不起來。
  : > "$BASE/$xid/claim"; chmod 000 "$BASE/$xid/claim"
  run "$BIN" --poll "$xid"
  chmod 600 "$BASE/$xid/claim"
  [ "$status" -eq 1 ]; [[ "$output" == *"cannot claim"* ]]; [[ "$output" != *"concurrent poll"* ]]; [[ "$output" == *"retrying will not help"* ]]
  [ -d "$BASE/$xid" ]
}

@test "R4-L3/R9 殘留 run：有 reported 無 status → 已回報過，清掉、exit 1、stdout 空；無 status 也無 reported → 從未回報，FAILED status missing" {
  sid="$(printf 'm%.0s' $(seq 1 32))"; mkdir -p "$BASE/$sid"
  printf '{"selftest_sleep":0,"output":"/tmp/nope","max_time":30,"started_at":%s}\n' "$(date +%s)" > "$BASE/$sid/meta.json"
  printf 'DONE /tmp/nope\n' > "$BASE/$sid/reported"
  : > "$BASE/$sid/claim"   # round 9：claim 檔由 doDetach 建立、caller 永不建立——手造的 fixture 要自己放
  run --separate-stderr "$BIN" --poll "$sid"
  [ "$status" -eq 1 ]; [ -z "$output" ]; [[ "$stderr" == *reported* ]]; [[ "$stderr" != *"unknown run id"* ]]
  [ ! -d "$BASE/$sid" ]
  mkdir -p "$BASE/$sid"
  printf '{"selftest_sleep":0,"output":"/tmp/nope","max_time":30,"started_at":%s}\n' "$(date +%s)" > "$BASE/$sid/meta.json"
  : > "$BASE/$sid/claim"   # round 9：claim 檔由 doDetach 建立、caller 永不建立——手造的 fixture 要自己放
  run --separate-stderr "$BIN" --poll "$sid"
  [ "$status" -eq 2 ]; [ "$output" = "FAILED status missing" ]
  [ ! -d "$BASE/$sid" ]
}

@test "R4-L6 meta 損毀時非 DONE 終態仍清除預設輸出檔（路徑可推導）" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --instructions i "p"; id="$output"
  sleep 3
  [ -s "$BASE/$id.out.md" ]
  printf '9 boom\n' > "$BASE/$id/status"; printf 'garbage\n' > "$BASE/$id/meta.json"
  run "$BIN" --poll "$id"
  [ "$status" -eq 2 ]
  [ ! -e "$BASE/$id.out.md" ]
}

@test "R4-S1 宣告的邊界：rename() 保留 inode——victim 持鎖檔被搬進 lock 時三檢查全過，abort 會殺掉它（契約 §4 明寫）" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 60 --instructions i "victim"
  vid="$output"; vpid=$(pgrep -f -- "--_worker $vid" | head -1)
  aid="$(printf 'n%.0s' $(seq 1 32))"; mkdir -p "$BASE/$aid"
  printf '{"selftest_sleep":0,"output":"/tmp/x","max_time":30,"started_at":%s}\n' "$(date +%s)" > "$BASE/$aid/meta.json"
  : > "$BASE/$aid/claim"   # round 9：claim 檔由 doDetach 建立、caller 永不建立——手造的 run 要自己放
  mv "$BASE/$vid/lock" "$BASE/$aid/lock"
  run "$BIN" --abort "$aid"
  [ "$status" -eq 0 ]; [[ "$output" == *ABORTED* ]]
  sleep 1; run kill -0 "$vpid"; [ "$status" -ne 0 ]     # victim 被殺：同 uid／HOME 注入之外不承諾的邊界
}

@test "R4-S2 base 上層 0755 且 chmod 失敗（uchg）→ detach exit 1，不印 id" {
  mkdir -p "$BASE"; chmod 755 "$HOME/.cache/codex-call"; chflags uchg "$HOME/.cache/codex-call"
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --instructions i "p"
  chflags nouchg "$HOME/.cache/codex-call"
  [ "$status" -ne 0 ]; [[ "$output" == *"chmod failed"* ]]; [[ ! "$output" =~ ^[A-Za-z0-9]{32}$ ]]
}

@test "Codex-R4-3 worker 拿鎖前卡住超過 20 s → detach exit 1、worker 被終止、無 orphan、run 已清" {
  # 斷言的是「detach 不會等到 worker 的 prelock sleep 結束」：readiness 20 s + kill 收斂 ≤ 6 s + swift 啟動
  # （GitHub macOS runner 冷編譯 8–10 s，round 7 CI 實測本案例 39.8 s）。上界 60 與 prelock 90 之間留 30 s，
  # 兩者都遠離餘裕，不再與 runner 的 wall-clock 賭（round 7 verify #7：第一次真的在 CI 執行就紅）。
  S=$(date +%s)
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --_selftest-prelock-sleep 90 --instructions i "p"
  E=$(date +%s)
  [ "$status" -ne 0 ]; [[ ! "$output" =~ ^[A-Za-z0-9]{32}$ ]]
  [ $((E - S)) -lt 60 ]
  sleep 1
  run own_workers; [ "$status" -ne 0 ]                  # 本 checkout 沒有任何 worker 活著（F-3）
  [ -z "$(ls -A "$BASE" 2>/dev/null)" ]
}

@test "Codex-R4-14 worker.log 尾段真的是尾段：30 行只留最後幾行" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --_selftest-fail --instructions i "p"; id="$output"
  sleep 3
  for i in $(seq -w 1 30); do printf 'line%s\n' "$i" >> "$BASE/$id/worker.log"; done
  run "$BIN" --poll "$id"
  [ "$status" -eq 2 ]
  [[ "$output" == *line30* ]]; [[ "$output" != *line01* ]]
}

@test "R4-S6 worker.log 尾段進 stderr 前過 sanitizer：ESC / OSC 不得出現在 poll 輸出" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --_selftest-fail --instructions i "p"; id="$output"
  sleep 3
  printf 'PRE\033[2J\033]0;title\007 INJECT\n' >> "$BASE/$id/worker.log"
  run "$BIN" --poll "$id"
  [ "$status" -eq 2 ]
  [[ "$output" == *"worker.log tail"* ]]; [[ "$output" == *INJECT* ]]
  [[ "$output" != *$'\033'* ]]
}

@test "R4-R1 --poll --wait N 在 codex-call 內阻塞（不用 shell sleep）：RUNNING 時等滿 N，終態提早返回；--wait 只配 --poll" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 8 --instructions i "p"; id="$output"
  S=$(date +%s); run "$BIN" --poll "$id" --wait 3; E=$(date +%s)
  [ "$status" -eq 0 ]; [ "$output" = "RUNNING" ]; [ $((E - S)) -ge 3 ]
  S=$(date +%s); run "$BIN" --poll "$id" --wait 60; E=$(date +%s)
  [ "$status" -eq 0 ]; [[ "$output" == DONE\ * ]]; [ $((E - S)) -lt 30 ]
  run "$BIN" --detach --model m --effort e --wait 5 --_selftest-sleep 1 --instructions i "p"; [ "$status" -ne 0 ]
  run "$BIN" --detach --model m --effort e --_selftest-sleep 5 --instructions i "p"; id2="$output"   # F-6：用活的 id，斷言訊息
  run "$BIN" --poll "$id2" --wait 500; [ "$status" -ne 0 ]; [[ "$output" == *"1…120"* ]]
  "$BIN" --abort "$id2" >/dev/null 2>&1 || true
}

@test "R4-3b worker 提早退出不再沉默：status 已存在／run 不存在時 stderr（production 即 worker.log）有原因" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --instructions i "p"; id="$output"
  sleep 3
  run /usr/bin/swift "$BIN" --_worker "$id"                       # status 已在 → 拒絕重放
  [ "$status" -eq 1 ]; [[ "$output" == *"refusing to replay"* ]]
  run /usr/bin/swift "$BIN" --_worker "$(printf 'z%.0s' $(seq 1 32))"   # run 目錄不存在
  [ "$status" -eq 1 ]; [[ "$output" == *"run directory missing"* ]]
}

@test "DA3.3 孤兒 claim（run 無人持鎖、有 status 無 reported）在 GC 門檻內會被回收；同一輪 detach 自己的 run 不受影響" {
  # claim 過的目錄以 ctime 計齡，測試偽造不了 → 用 --_selftest-gc-age 把門檻壓到 0。
  # gcStaleRuns 跑在 detach 建立自己的 run 之前，所以本次 run 不會被自己收掉。
  cid="$(printf 't%.0s' $(seq 1 32))"; mkdir -p "$BASE/$cid"
  printf 'x\n' > "$TMP/gc.out"
  printf '{"selftest_sleep":0,"output":"%s","max_time":30,"started_at":%s}\n' "$TMP/gc.out" "$(date +%s)" > "$BASE/$cid/meta.json"
  printf '0\n' > "$BASE/$cid/status"
  run --separate-stderr "$BIN" --detach --model m --effort e --_selftest-sleep 5 --_selftest-gc-age 0 --instructions i "p"
  [ "$status" -eq 0 ]; id="$output"
  [[ "$stderr" == *"never reported"* ]]                 # GC 對「claim 後從未回報」的 run 在 stderr 記一行（契約 §4）
  [ ! -e "$BASE/$cid" ]
  [ -d "$BASE/$id" ]
  "$BIN" --abort "$id" >/dev/null 2>&1 || true
}

@test "DA3.3b --_selftest-gc-age 需要 --_selftest-sleep（不得在正式 detach 上壓低 GC 門檻）" {
  run "$BIN" --detach --model m --effort e --_selftest-gc-age 0 --instructions i "p"
  [ "$status" -ne 0 ]; [[ "$output" == *"requires --_selftest-sleep"* ]]
  [ -z "$(ls -A "$BASE" 2>/dev/null)" ]
}

@test "R5-L1 --wait 0 不再溜過驗證：--detach --wait 0 與 --poll --wait 0 都 exit 1、零副作用" {
  run "$BIN" --detach --model m --effort e --wait 0 --_selftest-sleep 1 --instructions i "p"
  [ "$status" -ne 0 ]; [[ ! "$output" =~ ^[A-Za-z0-9]{32}$ ]]; [ -z "$(ls -A "$BASE" 2>/dev/null)" ]
  run "$BIN" --detach --model m --effort e --_selftest-sleep 5 --instructions i "p"; id="$output"
  run "$BIN" --poll "$id" --wait 0; [ "$status" -ne 0 ]; [ -d "$BASE/$id" ]
}

@test "R5-L2/R9 併發 finalize 是原子 claim：兩個併發 poll 於同一個既有 run 恰好一個 DONE（三輪）" {
  for round in 1 2 3; do
    cid="$(printf 'p%.0s' $(seq 1 32))"; rm -rf "$BASE/$cid"* ; mkdir -p "$BASE/$cid"
    printf 'x\n' > "$TMP/a$round.out"
    printf '{"selftest_sleep":0,"output":"%s","max_time":30,"started_at":%s}\n' "$TMP/a$round.out" "$(date +%s)" > "$BASE/$cid/meta.json"
    printf '0\n' > "$BASE/$cid/status"
    : > "$BASE/$cid/claim"   # round 9：claim 檔由 doDetach 建立、caller 永不建立——手造的 fixture 要自己放
    for k in $(seq 1 300); do : > "$BASE/$cid/pad$k"; done      # 拉長 removeItem，放大舊 race
    "$BIN" --poll "$cid" > "$TMP/q1" 2>/dev/null &
    "$BIN" --poll "$cid" > "$TMP/q2" 2>/dev/null &
    wait
    n=$(cat "$TMP/q1" "$TMP/q2" | grep -c '^DONE '); [ "$n" -eq 1 ]
    [ -z "$(ls -d "$BASE/$cid"* 2>/dev/null)" ]
  done
}

@test "R5-L3 --wait 期間 lock 變成不可信 → 與無 wait 同一個答案：exit 1、run 保留、worker 存活" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 25 --instructions i "victim"; vid="$output"; vpid=$(pgrep -f -- "--_worker $vid" | head -1)
  run "$BIN" --detach --model m --effort e --_selftest-sleep 25 --instructions i "target"; id="$output"
  ( sleep 2; rm -f "$BASE/$id/lock"; ln "$BASE/$vid/lock" "$BASE/$id/lock" ) &
  run "$BIN" --poll "$id" --wait 10
  wait
  [ "$status" -eq 1 ]; [[ "$output" == *"cannot be trusted"* ]]
  [ -d "$BASE/$id" ]; kill -0 "$vpid"
  rm -f "$BASE/$id/lock"; "$BIN" --abort "$id" >/dev/null 2>&1 || true; "$BIN" --abort "$vid" >/dev/null 2>&1 || true
}

@test "R5-L4 lstat 失敗（run 目錄 000）不是「沒有 lock」：poll exit 1、run 原地保留、worker 存活" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 25 --instructions i "p"; id="$output"; wpid=$(pgrep -f -- "--_worker $id" | head -1)
  chmod 000 "$BASE/$id"
  run "$BIN" --poll "$id"
  chmod 700 "$BASE/$id"
  [ "$status" -eq 1 ]; [[ "$output" == *"cannot be trusted or inspected"* ]]
  [ -d "$BASE/$id" ]; kill -0 "$wpid"
}

@test "R5-L5 abort 在 --wait 期間到達 → poll 說「gone — aborted」不說 concurrent；retry 得到 unknown" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 25 --instructions i "p"; id="$output"
  ( sleep 2; "$BIN" --abort "$id" >/dev/null 2>&1 ) &
  run "$BIN" --poll "$id" --wait 12
  wait
  # 三種合法結局：poll 先 claim 到被殺的 worker（FAILED status missing, exit 2）、abort 先清完（gone, exit 1）、
  # abort 已 claim 但還在清（claimed by … abort, exit 1）。不合法的是舊訊息「concurrent poll — retry」（retry 有意義）。
  [[ "$output" != *"— retry"* ]]
  { [ "$status" -eq 1 ] && [[ "$output" == *"do not retry"* ]]; } || { [ "$status" -eq 2 ] && [[ "$output" == *"status missing"* ]]; }
  run "$BIN" --poll "$id"; [ "$status" -eq 1 ]; [[ "$output" == *"unknown run id"* ]]
}

# round 9 Stage B 刪除 `R5-L6`（GC 看 mtime 與 ctime 較新者）：它守的是 `rename(<id>, <id>.done)`
# 只更新 ctime 所造成的時鐘歪斜——claim 路徑看到「剛剛」、GC 看到「25 小時沒動」。取消 rename 之後
# 只有一個名字、一個時鐘（mtime），那個歪斜在結構上不存在，案例無物可守。教訓保留在
# `bin/codex-call` 的 gcStaleRuns doc-comment 與契約 §9（被刪機制的失敗史不得淨損失）。

@test "R5-L9 --wait N 不超過 N：--wait 4 的等待段落落在 [4, 4+餘裕]（上界自校準，不賭啟動時間）" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 20 --instructions i "p"; id="$output"
  # 先量「這台機器此刻」的 swift 啟動成本：對一個不存在的 id 呼叫 poll，它在啟動之後立刻 exit 1。
  # round 9：原本寫死上界 4.6 s，量到的其實是「啟動＋等待」——滿載時 swift 冷啟動可到數秒，
  # 於是這條在單獨跑時綠、跟整套一起跑時紅（實測）。同一類賭法在 R7-M05／R9-B7 也修掉了。
  ghost="$(printf '0%.0s' $(seq 1 32))"
  B0=$(python3 -c 'import time;print(time.time())'); run "$BIN" --poll "$ghost"; B1=$(python3 -c 'import time;print(time.time())')
  S=$(python3 -c 'import time;print(time.time())'); run "$BIN" --poll "$id" --wait 4; E=$(python3 -c 'import time;print(time.time())')
  [ "$output" = "RUNNING" ]
  # 下界 3.9：真的等滿了 N（不得提早返回）。上界＝N ＋ 實測啟動 ＋ 1.5 s 餘裕。
  # 誠實邊界：舊碼最壞只多 1 s，落在啟動時間的變異內，**本案例不宣稱能區分舊碼**；
  # 它守的是「--wait 不會大幅超過 N」這個上界本身（契約把 120 s 列為合法值，而 harness 的
  # tool timeout 也是 120 s——超時就會被殺）。
  python3 -c "import sys; d=$E-$S; boot=$B1-$B0; sys.exit(0 if 3.9 <= d <= 4.0 + boot + 1.5 else 1)"
}

@test "R5-L8 worker.log 不再每次都有 setsid 失敗的 warning" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --_selftest-fail --instructions i "p"; id="$output"
  sleep 3
  run grep -q "setsid failed" "$BASE/$id/worker.log"; [ "$status" -ne 0 ]
  run "$BIN" --poll "$id"; [ "$status" -eq 2 ]
}

@test "R5-S2 meta.output 指向任意目錄 → 非 DONE 終態不得刪它；只 unlink 可推導的 <id>.out.md" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --_selftest-fail --instructions i "p"; id="$output"
  sleep 3
  mkdir -p "$TMP/decoy/sub"; printf 'keep\n' > "$TMP/decoy/a"; printf 'keep\n' > "$TMP/decoy/sub/b"
  printf '{"default_output":true,"output":"%s","max_time":30,"started_at":%s}\n' "$TMP/decoy" "$(date +%s)" > "$BASE/$id/meta.json"
  run "$BIN" --poll "$id"
  [ "$status" -eq 2 ]
  [ -f "$TMP/decoy/a" ]; [ -f "$TMP/decoy/sub/b" ]
}

@test "R5-S3 abort 與 poll 併發於已完成的 run（五輪）：poll 絕不對成功 run 報 FAILED，abort 絕不報 could not remove" {
  for round in 1 2 3 4 5; do
    run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --instructions i "p"; id="$output"
    sleep 3
    "$BIN" --poll "$id" > "$TMP/p" 2>&1 & "$BIN" --abort "$id" > "$TMP/a" 2>&1 &
    wait
    run grep -q "FAILED" "$TMP/p"; [ "$status" -ne 0 ]
    run grep -q "could not remove" "$TMP/a"; [ "$status" -ne 0 ]
    [ -z "$(ls -d "$BASE/$id"* 2>/dev/null | grep -v '\.out\.md$')" ]
  done
}

@test "R5-S5 worker.log 被換成 FIFO → poll 仍立即返回（不阻塞），且不跟隨 symlink 到裝置" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --_selftest-fail --instructions i "p"; id="$output"
  sleep 3
  rm -f "$BASE/$id/worker.log"; mkfifo "$BASE/$id/worker.log"
  # macOS 沒有 `timeout`（GitHub runner 亦然：round 7 CI 得到 127，被讀成「不是 2」）；perl alarm 是內建的
  run perl -e 'alarm 15; exec @ARGV' -- "$BIN" --poll "$id"
  [ "$status" -eq 2 ]                                   # 不是 142（SIGALRM）也不是 127
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --_selftest-fail --instructions i "p"; id="$output"
  sleep 3
  rm -f "$BASE/$id/worker.log"; ln -s /dev/zero "$BASE/$id/worker.log"
  run perl -e 'alarm 15; exec @ARGV' -- "$BIN" --poll "$id"
  [ "$status" -eq 2 ]
}

@test "R5-S6/R7 --_selftest-claim-age 已移除（接手不再有時間門檻）：給了就 exit 1、零副作用" {
  cid="$(printf 's%.0s' $(seq 1 32))"; mkdir -p "$BASE/$cid"
  printf 'x\n' > "$TMP/s6.out"
  printf '{"output":"%s","max_time":30,"started_at":%s}\n' "$TMP/s6.out" "$(date +%s)" > "$BASE/$cid/meta.json"
  printf '0\n' > "$BASE/$cid/status"
  : > "$BASE/$cid/claim"   # round 9：claim 檔由 doDetach 建立、caller 永不建立——手造的 fixture 要自己放
  run --separate-stderr "$BIN" --poll "$cid" --_selftest-claim-age 0
  [ "$status" -eq 1 ]; [ -z "$output" ]; [[ "$stderr" == *removed* ]]
  [ -d "$BASE/$cid" ]; [ -f "$BASE/$cid/status" ]
}

@test "R5-S10 worker.log 尾段剝除 bidi／BOM／Tags；超長行不擠掉真正的最後一行" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --_selftest-fail --instructions i "p"; id="$output"
  sleep 3
  { head -c 3000 /dev/zero | tr '\0' 'x'; printf '\n'; printf 'A\xe2\x80\xaeB\xef\xbb\xbfC\xf3\xa0\x81\x81D TAILMARKER\n'; } >> "$BASE/$id/worker.log"
  run "$BIN" --poll "$id"
  [ "$status" -eq 2 ]
  [[ "$output" == *TAILMARKER* ]]
  [[ "$output" != *$'\xe2\x80\xae'* ]]; [[ "$output" != *$'\xef\xbb\xbf'* ]]; [[ "$output" != *$'\xf3\xa0\x81\x81'* ]]
}

@test "R5-F2a worker 提早退出：invalid run id 留下原因" {
  run /usr/bin/swift "$BIN" --_worker abc
  [ "$status" -eq 1 ]; [[ "$output" == *"invalid run id"* ]]
}

@test "R5-F2b worker 提早退出：lock 檔不可信（symlink 預先埋好）→ detach 失敗且尾段含原因、無 orphan" {
  # round 9：lock 由 doDetach 建立，所以埋伏改成「在 worker 取鎖前把它換成 symlink」（prelock 視窗）
  ( for _ in $(seq 1 60); do for d in "$BASE"/*/; do [ -f "$d/lock" ] && ln -sf /dev/null "$d/lock" 2>/dev/null; done; sleep 0.1; done ) &
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --_selftest-prelock-sleep 2 --instructions i "p"
  wait
  [ "$status" -ne 0 ]; [[ "$output" == *"cannot open or trust the lock file"* ]]
  sleep 1; run own_workers; [ "$status" -ne 0 ]
}

@test "R5-F2c worker 提早退出：lock 已被持有 → 第二個 --_worker 留下原因" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 10 --instructions i "p"; id="$output"
  run /usr/bin/swift "$BIN" --_worker "$id"
  [ "$status" -eq 1 ]; [[ "$output" == *"lock already held"* ]]
  "$BIN" --abort "$id" >/dev/null 2>&1 || true
}

@test "R5-F2d worker 提早退出：meta.json 損毀 → 尾段含原因（detach 失敗或 poll FAILED 皆可，尾段必須在）" {
  ( for _ in $(seq 1 60); do for d in "$BASE"/*/; do [ -d "$d" ] && [ -f "$d/meta.json" ] && printf 'garbage\n' > "$d/meta.json"; done; sleep 0.1; done ) &
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --_selftest-prelock-sleep 2 --instructions i "p"
  wait
  if [ "$status" -eq 0 ]; then id="$output"; sleep 2; run "$BIN" --poll "$id"; fi
  [[ "$output" == *"meta.json unreadable"* ]]
}

@test "R5-F4 abort 在 worker 拿鎖前到達（watcher）：最終無 orphan、run 已清" {
  # round 9：lock 一開始就存在，改用「還沒有 status」當「worker 尚未收尾」的訊號
  ( for _ in $(seq 1 60); do for d in "$BASE"/*/; do [ -d "$d" ] && [ ! -e "$d/status" ] && "$BIN" --abort "$(basename "$d")" >/dev/null 2>&1; done; sleep 0.1; done ) &
  run "$BIN" --detach --model m --effort e --_selftest-sleep 5 --_selftest-prelock-sleep 2 --instructions i "p"
  wait
  sleep 4
  run own_workers; [ "$status" -ne 0 ]
  [ -z "$(ls -A "$BASE" 2>/dev/null | grep -v '\.out\.md$')" ]
}


# ---------- round 7（DA §4 驗收條件：雙終態零、孤兒零、重報零、M05 被抓、GC hook 只掃 selftest、abort 契約） ----------

@test "R7-A 兩個 poll 同時打逾時的持鎖 run（十輪）：恰好一個終態，另一個 exit 1 且 stdout 空" {
  for round in $(seq 1 10); do
    run "$BIN" --detach --model m --effort e --max-time 1 --_selftest-grace 1 --_selftest-sleep 60 --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
    sleep 3
    ( rc=0; "$BIN" --poll "$id" > "$TMP/a1" 2>"$TMP/e1" || rc=$?; echo "$rc" > "$TMP/r1" ) &
    ( rc=0; "$BIN" --poll "$id" > "$TMP/a2" 2>"$TMP/e2" || rc=$?; echo "$rc" > "$TMP/r2" ) &
    wait
    n=$(cat "$TMP/a1" "$TMP/a2" | grep -cE '^(DONE|FAILED|TIMEOUT|ABORTED)'); [ "$n" -eq 1 ]
    if [ -s "$TMP/a1" ]; then loser=2; else loser=1; fi
    [ ! -s "$TMP/a$loser" ]; [ "$(cat "$TMP/r$loser")" -eq 1 ]
    [ -z "$(ls -d "$BASE/$id"* 2>/dev/null | grep -v '\.out\.md$')" ]
    no_own_workers
  done
}

@test "R7-D/R9 claim 被別人持著且 worker 還活著：未逾時 RUNNING、逾時 exit 1 concurrent、不刪目錄、不孤兒化；持鎖者離開後單一 TIMEOUT" {
  run "$BIN" --detach --model m --effort e --max-time 8 --_selftest-grace 1 --_selftest-sleep 60 --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
  sleep 0.5
  hp=$(hold_claim "$BASE/$id"); sleep 0.5               # = 另一個 caller 已 claim、尚未 finalize；worker 仍在跑
  wpid=$(own_workers | head -1); [ -n "$wpid" ]
  run --separate-stderr "$BIN" --poll "$id"
  [ "$status" -eq 0 ]; [ "$output" = "RUNNING" ]
  [ -d "$BASE/$id" ]; kill -0 "$wpid"
  sleep 10                                             # 超過 max-time 8 + grace 1（swift 每個程序啟動 1.5–2.5 s，餘裕要夠）
  run --separate-stderr "$BIN" --poll "$id"             # claim 被別人持著 → 終態歸那個 caller
  [ "$status" -eq 1 ]; [ -z "$output" ]; [[ "$stderr" == *"concurrent"* ]]
  [ -d "$BASE/$id" ]; kill -0 "$wpid"                   # 不刪、不孤兒化
  kill "$hp" 2>/dev/null || true; sleep 0.5             # 持鎖者離開 → 下一個 poll 才是唯一 finalizer
  run --separate-stderr "$BIN" --poll "$id"
  [ "$status" -eq 3 ]; [ "$output" = "TIMEOUT" ]
  [ ! -e "$BASE/$id" ]
  no_worker_for "$id"
}

@test "R7-R 已回報 DONE 但清理失敗 → 立刻再 poll 不得產生第二個終態（reported 痕跡，不等 60 s）" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
  wait_terminal "$id" >/dev/null 2>&1 || true
  # 重建「worker 已結束、status 在、還沒人 claim」的 run，並讓 removeItem 失敗（prompt.txt 上鎖；status 的 rename 不受影響）
  mkdir -p "$BASE/$id"; printf 'p\n' > "$BASE/$id/prompt.txt"; chflags uchg "$BASE/$id/prompt.txt"
  printf 'SELFTEST\n' > "$BASE/$id.out.md"; printf '0\n' > "$BASE/$id/status"
  printf '{"selftest_sleep":0,"default_output":true,"output":"%s","max_time":30,"started_at":%s}\n' "$BASE/$id.out.md" "$(date +%s)" > "$BASE/$id/meta.json"
  : > "$BASE/$id/claim"   # round 9：claim 檔由 doDetach 建立、caller 永不建立——手造的 run 要自己放

  run --separate-stderr "$BIN" --poll "$id"
  [ "$status" -eq 0 ]; [ "$output" = "DONE $BASE/$id.out.md" ]
  rm -f "$BASE/$id.out.md"                             # caller 依 engine step 3 刪掉輸出
  run --separate-stderr "$BIN" --poll "$id"            # 立刻
  [ "$status" -eq 1 ]; [ -z "$output" ]; [[ "$stderr" == *reported* ]]
  [ -f "$BASE/$id/reported" ]; [ ! -f "$BASE/$id/status" ]
  chflags nouchg "$BASE/$id/prompt.txt" 2>/dev/null || true
}

@test "R7-M05 kill 期間 lock 變成不可信 → 不得視為已釋放：FAILED worker did not terminate、run 保留（lockReleasedForSure 三態）" {
  printf 'v\n' > "$TMP/victim"
  run "$BIN" --detach --model m --effort e --max-time 1 --_selftest-grace 1 --_selftest-sleep 60 --_selftest-ignore-term --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
  sleep 3
  # 錨定在「claim 鎖已被 poll 持有」這個事實上，而不是賭 swift 啟動要多久（滿載時會隨機失敗）
  ( wait_claim_taken "$BASE/$id" && ln -f "$TMP/victim" "$BASE/$id/lock" ) &
  run --separate-stderr "$BIN" --poll "$id"
  wait
  [ "$status" -eq 2 ]; [ "$output" = "FAILED worker did not terminate" ]
  [ -d "$BASE/$id" ]
  pkill -9 -f -- "-interpret $BIN_REAL .* --_worker $id" 2>/dev/null || true   # 忽略 SIGTERM 的 selftest worker
  sleep 0.3
}

@test "R7-RC1c 逾時瞬間 worker 已寫好 status：poll 不得刪輸出報 TIMEOUT，必須 DONE（claim 後重讀 status）" {
  run "$BIN" --detach --model m --effort e --max-time 1 --_selftest-grace 1 --_selftest-sleep 60 --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
  sleep 3
  printf 'SELFTEST\n' > "$BASE/$id.out.md"; printf '0\n' > "$BASE/$id/status"   # = worker 在 finish() 裡、status 已落地尚未 exit
  run --separate-stderr "$BIN" --poll "$id"
  [ "$status" -eq 0 ]; [ "$output" = "DONE $BASE/$id.out.md" ]
  [ -s "$BASE/$id.out.md" ]; [ ! -e "$BASE/$id" ]
  no_own_workers
}

@test "R7-GC --_selftest-gc-age 只掃 selftest run：同 base 的正式 run（meta 無 selftest_sleep）與其已交付輸出不受影響" {
  pid="$(printf 'q%.0s' $(seq 1 32))"; mkdir -p "$BASE/$pid"
  printf '{"output":"%s","max_time":30,"started_at":%s}\n' "$BASE/$pid.out.md" "$(date +%s)" > "$BASE/$pid/meta.json"
  printf '0\n' > "$BASE/$pid/status"; printf 'x\n' > "$BASE/$pid.out.md"
  touch -t 202001010000 "$BASE/$pid" "$BASE/$pid.out.md"
  run "$BIN" --detach --model m --effort e --_selftest-sleep 3 --_selftest-gc-age 0 --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
  [ -d "$BASE/$pid" ]; [ -f "$BASE/$pid.out.md" ]
  "$BIN" --abort "$id" >/dev/null 2>&1 || true
}

@test "R7-S5 abort 輸給正在 finalize 的 caller：stdout 空、exit 0（後置條件成立），ABORTED 只在本次真的終止時印；真的終止仍印 ABORTED" {
  cid="$(printf 'r%.0s' $(seq 1 32))"; mkdir -p "$BASE/$cid"
  printf '{"selftest_sleep":0,"output":"/tmp/nope","max_time":30,"started_at":%s}\n' "$(date +%s)" > "$BASE/$cid/meta.json"
  printf '0\n' > "$BASE/$cid/status"
  : > "$BASE/$cid/claim"   # round 9：claim 檔由 doDetach 建立、caller 永不建立——手造的 fixture 要自己放
  hp=$(hold_claim "$BASE/$cid"); sleep 0.5
  run --separate-stderr "$BIN" --abort "$cid"
  [ "$status" -eq 0 ]; [ -z "$output" ]; [[ "$stderr" == *"nothing to abort"* ]]
  [ -d "$BASE/$cid" ]; [ -f "$BASE/$cid/status" ]
  kill "$hp" 2>/dev/null || true
  run "$BIN" --detach --model m --effort e --_selftest-sleep 30 --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
  run --separate-stderr "$BIN" --abort "$id"
  [ "$status" -eq 0 ]; [ "$output" = "ABORTED" ]
  [ -z "$(ls -d "$BASE/$id"* 2>/dev/null)" ]
}

@test "R7-X 狀態叉積補格：poll×abort 於逾時持鎖 run（五輪）、abort×abort 於活 run（三輪並行、一次依序）、三路併發 finalize 於無 status 的 run（十輪）——每格恰好一個終態 token" {
  for round in 1 2 3 4 5; do
    run "$BIN" --detach --model m --effort e --max-time 1 --_selftest-grace 1 --_selftest-sleep 60 --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
    sleep 3
    ( rc=0; "$BIN" --poll "$id" > "$TMP/x1" 2>/dev/null || rc=$?; echo "$rc" > "$TMP/xr1" ) &
    ( rc=0; "$BIN" --abort "$id" > "$TMP/x2" 2>/dev/null || rc=$?; echo "$rc" > "$TMP/xr2" ) &
    wait
    n=$(cat "$TMP/x1" "$TMP/x2" | grep -cE '^(DONE|FAILED|TIMEOUT|ABORTED)'); [ "$n" -eq 1 ]
    [ -z "$(ls -d "$BASE/$id"* 2>/dev/null | grep -v '\.out\.md$')" ]
    no_own_workers
  done
  # #162：第二個 Swift 程序可能在 run 清掉後才啟動。另跑一次依序呼叫，固定覆蓋晚到的情形。
  for round in 1 2 3 late; do
    run "$BIN" --detach --model m --effort e --_selftest-sleep 60 --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
    y="$TMP/abort-$round"
    ( rc=0; "$BIN" --abort "$id" > "$y.1.out" 2>"$y.1.err" || rc=$?; echo "$rc" > "$y.1.rc" ) &
    if [ "$round" = late ]; then wait "$!"; fi
    ( rc=0; "$BIN" --abort "$id" > "$y.2.out" 2>"$y.2.err" || rc=$?; echo "$rc" > "$y.2.rc" ) &
    wait
    cat "$y.1.err" "$y.2.err"   # 失敗時讓 bats 印出診斷
    if [ -s "$y.1.out" ]; then winner=1; other=2; else winner=2; other=1; fi
    [ "$(cat "$y.$winner.rc")" = 0 ]
    printf 'ABORTED\n' | cmp - "$y.$winner.out"
    [ ! -s "$y.$other.out" ]
    case "$(cat "$y.$other.rc")" in
      0) [ "$round" != late ] ;;  # 已進入同一個 run，但另一個 caller 先拿到 claim
      1) grep -Fxq "error: unknown run id: $id" "$y.$other.err" ;;
      *) return 1 ;;
    esac
    [ -z "$(ls -d "$BASE/$id"* 2>/dev/null)" ]
    no_own_workers
  done
  for round in $(seq 1 10); do   # round 7 B-CRIT 的形狀：三路併發 finalize 無 status 的 run（1514d40 上 7/150 雙終態——removeRun 打掉標記名、第三者 O_CREAT 出新 inode；round 9 Stage B 讓 caller 不再能建立 claim 檔）
    cid="$(printf 'z%.0s' $(seq 1 32))"; rm -rf "$BASE/$cid"*; mkdir -p "$BASE/$cid"
    printf '{"selftest_sleep":0,"output":"/tmp/nope","max_time":30,"started_at":%s}\n' "$(date +%s)" > "$BASE/$cid/meta.json"
    : > "$BASE/$cid/claim"   # round 9：claim 檔由 doDetach 建立、caller 永不建立——手造的 fixture 要自己放
    for k in $(seq 1 200); do : > "$BASE/$cid/pad$k"; done
    "$BIN" --poll "$cid" > "$TMP/z1" 2>/dev/null &
    "$BIN" --poll "$cid" > "$TMP/z2" 2>/dev/null &
    "$BIN" --poll "$cid" > "$TMP/z3" 2>/dev/null &
    wait
    n=$(cat "$TMP/z1" "$TMP/z2" "$TMP/z3" | grep -c '^FAILED status missing$'); [ "$n" -eq 1 ]
    [ -z "$(ls -d "$BASE/$cid"* 2>/dev/null)" ]
  done
}

# ---------- round 8／9（claim 檔的完整性與 GC 的三答案；fixture 已遷移到 round 9 的 <id>/claim） ----------

@test "R8-RC3b claim 完整性失敗（claim 是目錄）→ poll／abort 都 exit 1、stdout 空、run 保留（不得摺成「別人拿走了」而 exit 0）" {
  cid="$(printf 'u%.0s' $(seq 1 32))"; mkdir -p "$BASE/$cid/claim"
  printf '{"selftest_sleep":0,"output":"/tmp/nope","max_time":30,"started_at":%s}\n' "$(date +%s)" > "$BASE/$cid/meta.json"
  printf '0\n' > "$BASE/$cid/status"
  run --separate-stderr "$BIN" --abort "$cid"
  [ "$status" -eq 1 ]; [ -z "$output" ]; [[ "$stderr" == *"could not be claimed"* ]]
  run --separate-stderr "$BIN" --poll "$cid"
  [ "$status" -eq 1 ]; [ -z "$output" ]; [[ "$stderr" == *"cannot claim"* ]]
  [ -d "$BASE/$cid" ]; [ -f "$BASE/$cid/status" ]
}

@test "R8-GC2 GC 不碰 claim 鎖被持有的 run（有人正在 finalize）；鎖釋放後同一個 run 被回收" {
  cid="$(printf 'w%.0s' $(seq 1 32))"; mkdir -p "$BASE/$cid"
  printf '{"selftest_sleep":0,"output":"/tmp/nope","max_time":30,"started_at":%s}\n' "$(date +%s)" > "$BASE/$cid/meta.json"
  printf '0\n' > "$BASE/$cid/status"
  hp=$(hold_claim "$BASE/$cid"); sleep 0.5
  run --separate-stderr "$BIN" --detach --model m --effort e --_selftest-sleep 2 --_selftest-gc-age 0 --instructions i "p"; [ "$status" -eq 0 ]; id1="$output"
  [ -d "$BASE/$cid" ]                                    # 持鎖中 → 不掃
  kill "$hp" 2>/dev/null || true; sleep 0.5
  "$BIN" --abort "$id1" >/dev/null 2>&1 || true
  run --separate-stderr "$BIN" --detach --model m --effort e --_selftest-sleep 2 --_selftest-gc-age 0 --instructions i "p"; [ "$status" -eq 0 ]; id2="$output"
  [ ! -e "$BASE/$cid" ]                                  # 鎖釋放 → 掃掉
  "$BIN" --abort "$id2" >/dev/null 2>&1 || true
}

@test "R8-FIFO/R9 claim 是 FIFO → detach 與 poll 都不掛住（O_NONBLOCK）；GC 不掃它（不可判定 ⇒ 不刪，A2）、留下一行紀錄" {
  cid="$(printf 'v%.0s' $(seq 1 32))"; mkdir -p "$BASE/$cid"
  printf '{"selftest_sleep":0,"output":"/tmp/nope","max_time":30,"started_at":%s}\n' "$(date +%s)" > "$BASE/$cid/meta.json"
  printf '0\n' > "$BASE/$cid/status"; mkfifo "$BASE/$cid/claim"
  run --separate-stderr perl -e 'alarm 40; exec @ARGV' -- "$BIN" --poll "$cid"
  [ "$status" -eq 1 ]; [ -z "$output" ]; [[ "$stderr" == *"cannot claim"* ]]     # 掛住會是 142
  run --separate-stderr perl -e 'alarm 60; exec @ARGV' -- "$BIN" --detach --model m --effort e --_selftest-sleep 2 --_selftest-gc-age 0 --instructions i "p"
  [ "$status" -eq 0 ]; id="$output"                          # 掛住會是 142；round 7 L-R7-1 實測 detach 永久掛住
  # round 9 A2：FIFO 標記＝「不可判定」，不是「沒鎖」。round 8 在這裡刪掉它（本案例原本斷言 `! -e`），
  # 方向與本專案 R4-S1 紀律相反——靜默刪掉一個可能還活著的 claim 會弄丟已付費的結果。改為留著並說出來。
  [ -d "$BASE/$cid" ]
  [[ "$stderr" == *"cannot be trusted or inspected"* ]]
  [[ "$stderr" == *"refusing to sweep"* ]]
  "$BIN" --abort "$id" >/dev/null 2>&1 || true
  rm -f "$BASE/$cid/claim"                            # 契約 §9：這種 run 需人工清理
}


# ---------- round 9 Stage A（設計無關；round 8 DA §1.7 條件 1——必須在舊設計上就綠） ----------

@test "R9-A1 abort 對「claim 不可得 ＋ worker 持鎖」：不得 exit 0、不得印 ABORTED，且 worker 必須真的被終止（止血與回報分離）" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 90 --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
  sleep 0.5
  rm -f "$BASE/$id/claim"                # 同 uid 刪掉 claim 檔（契約 §9 明列；round 8 的黑洞格在新設計上只剩這一條入口）
  wpid=$(own_workers | head -1); [ -n "$wpid" ]; kill -0 "$wpid"
  run --separate-stderr "$BIN" --abort "$id"
  [ "$status" -ne 0 ]                     # 後置條件沒有全部成立（run 清不掉）→ 不得用 exit 0 宣稱成立
  [ -z "$output" ]                        # 沒有終態 token
  [[ "$stderr" == *"terminated"* ]]       # 但必須說出「worker 已終止」這個成立的部分
  no_worker_for "$id"                     # 驗收條件 #2：這條命令確實終止了它
  [ -d "$BASE/$id" ]                      # 清不掉就誠實留著，不假報已清
}

@test "R9-A1b 正常 abort 不受影響：活 run 仍 ABORTED exit 0、run 已清；已結束的 run 併發 poll 仍拿 DONE" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 60 --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
  run --separate-stderr "$BIN" --abort "$id"
  [ "$status" -eq 0 ]; [ "$output" = "ABORTED" ]
  [ -z "$(ls -d "$BASE/$id"* 2>/dev/null)" ]
  no_worker_for "$id"
  run "$BIN" --detach --model m --effort e --_selftest-sleep 1 --instructions i "p"; [ "$status" -eq 0 ]; id2="$output"
  sleep 3                                  # worker 已結束、無人持鎖 → abort 不該殺到任何東西
  "$BIN" --poll "$id2" > "$TMP/p2" 2>/dev/null &
  "$BIN" --abort "$id2" > "$TMP/a2" 2>/dev/null &
  wait
  run grep -q "FAILED" "$TMP/p2"; [ "$status" -ne 0 ]
  n=$(cat "$TMP/p2" "$TMP/a2" | grep -cE '^(DONE|ABORTED)'); [ "$n" -eq 1 ]
}

@test "R9-A2 GC 對「不可判定的 claim」不得刪除：hard link（nlink 2）／目錄／chmod 000 三變體，正在被 finalize 的 run 必須存活" {
  printf 'v\n' > "$TMP/linkbait"
  for variant in hardlink dir chmod000; do
    cid="$(printf 'y%.0s' $(seq 1 32))"; rm -rf "$BASE/$cid"*; mkdir -p "$BASE/$cid"
    printf '{"selftest_sleep":0,"output":"/tmp/nope","max_time":30,"started_at":%s}\n' "$(date +%s)" > "$BASE/$cid/meta.json"
    printf '0\n' > "$BASE/$cid/status"
    case "$variant" in
      hardlink) : > "$BASE/$cid/claim"; hp=$(hold_claim "$BASE/$cid"); sleep 0.5
                ln "$BASE/$cid/claim" "$TMP/lnk.$cid" ;;    # nlink=2：完整性失敗，但鎖還被持有
      dir)      mkdir -p "$BASE/$cid/claim"; hp="" ;;
      chmod000) : > "$BASE/$cid/claim"; chmod 000 "$BASE/$cid/claim"; hp="" ;;
    esac
    run --separate-stderr "$BIN" --detach --model m --effort e --_selftest-sleep 2 --_selftest-gc-age 0 --instructions i "p"
    [ "$status" -eq 0 ]; gid="$output"
    [ -d "$BASE/$cid" ]                       # 不可判定 ⇒ 不刪（與 lockState 的 .untrusted 同一紀律，R4-S1）
    [[ "$stderr" == *"cannot be trusted or inspected"* ]]   # 與 lockState 的 .untrusted 同一句措辭
    [[ "$stderr" == *"refusing to sweep"* ]]                # 且必須留下一行紀錄
    run grep -q "claimer died first" <<< "$stderr"; [ "$status" -ne 0 ]   # 不得宣稱 claimer 已死
    [ -z "$hp" ] || kill -0 "$hp"                  # hard link 變體：持鎖者全程存活
    [ -z "$hp" ] || kill "$hp" 2>/dev/null || true
    "$BIN" --abort "$gid" >/dev/null 2>&1 || true
    chmod 600 "$BASE/$cid/claim" 2>/dev/null || true
    rm -f "$TMP/lnk.$cid"
  done
}


# ---------- round 9 Stage B（換設計的驗收條件；round 8 DA §6.2 #3／#5／#6／#7） ----------

@test "R9-B3 claim 開不起來時（EACCES／目錄／FIFO／symlink）--poll 一律不得說「gone」——已付費的結果不可達是 round 8 的黑洞（DA #3）" {
  for variant in eacces dir fifo symlink; do
    cid="$(printf 'a%.0s' $(seq 1 32))"; rm -rf "$BASE/$cid"*; mkdir -p "$BASE/$cid"
    printf 'PAID\n' > "$BASE/$cid.out.md"
    printf '{"selftest_sleep":0,"default_output":true,"output":"%s","max_time":30,"started_at":%s}\n' "$BASE/$cid.out.md" "$(date +%s)" > "$BASE/$cid/meta.json"
    printf '0\n' > "$BASE/$cid/status"
    case "$variant" in
      eacces)  : > "$BASE/$cid/claim"; chmod 000 "$BASE/$cid/claim" ;;
      dir)     mkdir -p "$BASE/$cid/claim" ;;
      fifo)    mkfifo "$BASE/$cid/claim" ;;
      symlink) ln -s /dev/null "$BASE/$cid/claim" ;;
    esac
    run --separate-stderr perl -e 'alarm 40; exec @ARGV' -- "$BIN" --poll "$cid"
    [ "$status" -eq 1 ]                                  # 不是 142（掛住）
    [[ "$stderr" != *"is gone"* ]]                       # ← 這一條就是 R8-A：run 在磁碟上卻被說成 gone
    [[ "$stderr" == *"cannot claim"* ]]
    [ -d "$BASE/$cid" ]; [ -s "$BASE/$cid.out.md" ]      # 已付費的結果原地保留，人工可取
    chmod 700 "$BASE/$cid/claim" 2>/dev/null || true
    rm -rf "$BASE/$cid" "$BASE/$cid.out.md"
  done
  # 對照：整個 run 目錄真的不見了才是 gone
  gid="$(printf 'c%.0s' $(seq 1 32))"
  run --separate-stderr "$BIN" --poll "$gid"
  [ "$status" -eq 1 ]; [[ "$stderr" == *"unknown run id"* ]]
}

@test "R9-B5 lock 與 claim 都在 spawn worker 之前、印 id 之前就存在（DA #5）" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 2 --_selftest-prelock-sleep 6 --instructions i "p"
  [ "$status" -eq 0 ]; id="$output"
  # worker 還卡在拿鎖之前，兩個檔案就必須已經在：它們是 doDetach 建的，不是 worker 建的
  [ -f "$BASE/$id/lock" ]; [ -f "$BASE/$id/claim" ]
  [ "$(stat -f '%Lp' "$BASE/$id/claim")" = "600" ]
  run "$BIN" --abort "$id"; [ "$status" -eq 0 ]
  no_worker_for "$id"
}

@test "R9-B6 claim 的 inode 全程不變：任何 caller 路徑都不建立、不置換它（DA #6）" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 8 --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
  ino0=$(stat -f '%i' "$BASE/$id/claim")
  run "$BIN" --poll "$id"; [ "$output" = "RUNNING" ]
  [ "$(stat -f '%i' "$BASE/$id/claim")" = "$ino0" ]
  run "$BIN" --poll "$id" --wait 2; [ "$output" = "RUNNING" ]
  [ "$(stat -f '%i' "$BASE/$id/claim")" = "$ino0" ]
  hp=$(hold_claim "$BASE/$id"); sleep 0.5                # 另一個 caller 持鎖：也不得換 inode
  [ "$(stat -f '%i' "$BASE/$id/claim")" = "$ino0" ]
  kill "$hp" 2>/dev/null || true; sleep 0.3
  run --separate-stderr "$BIN" --abort "$id"; [ "$status" -eq 0 ]; [ "$output" = "ABORTED" ]
  no_worker_for "$id"
  # 靜態：任何用到 CLAIM_FILE 的 open 都不得帶 O_CREAT（caller 永不建立），
  # 而 doDetach 的建立點恰好一處（O_RDWR|O_CREAT|O_EXCL|O_NOFOLLOW 那一行，同時建 lock 與 claim）。
  [ "$(grep -n 'CLAIM_FILE' "$BIN_REAL" | grep -c 'O_CREAT')" -eq 0 ]
  [ "$(grep -c 'O_RDWR | O_CREAT | O_EXCL | O_NOFOLLOW' "$BIN_REAL")" -eq 1 ]
}

@test "R9-B7 取消 rename 之後，worker 在 claim 之後才寫的 status 仍算數：不得誤報 TIMEOUT（DA #7／§1.6）" {
  # round 8 之前：poll 逾時時 rename(<id> → <id>.done)，worker 手上的路徑字串失效，之後寫的 status
  # 落不進 run 目錄 → 被報成 TIMEOUT。取消 rename 之後目錄名終生不變，這條已揭露的缺陷結構上消失。
  run "$BIN" --detach --model m --effort e --max-time 1 --_selftest-grace 1 --_selftest-sleep 60 --_selftest-ignore-term --instructions i "p"
  [ "$status" -eq 0 ]; id="$output"
  sleep 3                                                # 已逾時：下一個 poll 會 claim → kill
  # 「worker 在 claim 之後才把 status 寫完」——錨定在 claim 鎖已被持有，不賭啟動時間。
  # worker 忽略 SIGTERM，poll 因此有 2 s 的等待窗（--_selftest-ignore-term）。
  ( wait_claim_taken "$BASE/$id" && { printf 'SELFTEST\n' > "$BASE/$id.out.md"; printf '0\n' > "$BASE/$id/status"; } ) &
  run --separate-stderr "$BIN" --poll "$id"
  wait
  [ "$status" -eq 0 ]; [ "$output" = "DONE $BASE/$id.out.md" ]   # 以 worker 的 status 為準，不是 TIMEOUT
  [ ! -e "$BASE/$id" ]
  pkill -9 -f -- "-interpret $BIN_REAL .* --_worker $id" 2>/dev/null || true   # 忽略 SIGTERM 的 selftest worker
  no_worker_for "$id"
}


@test "既有同步路徑不受影響（--selftest-error-extract 仍可用）" {
  run "$BIN" --selftest-error-extract '{"type":"error","error":{"message":"still works"}}'
  [ "$status" -eq 0 ]
  [[ "$output" == *"still works"* ]]
}


# ---------- round 10（round 9 verify 的封閉列舉六項；收斂判準成立：接受並揭露，不換設計） ----------

@test "R10-S9-3 GC 對「有 status、無 reported、無人持 claim」的 run 不得說 claimer died first——Stage B 之後那是正常的「跑完沒被 poll」" {
  cid="$(printf 'g%.0s' $(seq 1 32))"; mkdir -p "$BASE/$cid"
  printf '{"selftest_sleep":0,"output":"/tmp/nope","max_time":30,"started_at":%s}\n' "$(date +%s)" > "$BASE/$cid/meta.json"
  printf '0\n' > "$BASE/$cid/status"
  : > "$BASE/$cid/claim"                                  # 沒有人持鎖：跑完了、沒人來 poll
  run --separate-stderr "$BIN" --detach --model m --effort e --_selftest-sleep 2 --_selftest-gc-age 0 --instructions i "p"
  [ "$status" -eq 0 ]; id="$output"
  [[ "$stderr" == *"never reported"* ]]                   # 仍記一行（契約 §4）
  [[ "$stderr" != *"claimer died first"* ]]               # 但不得捏造一個死掉的 claimer——這個條件已分不出兩者
  [ ! -e "$BASE/$cid" ]
  "$BIN" --abort "$id" >/dev/null 2>&1 || true
}

@test "R10-REG-A claim 檔不在、run 目錄持續存在 → exit 1、run 保留，訊息不得含三句假話，並指向 §9 與 --force-reap" {
  sid="$(printf 'h%.0s' $(seq 1 32))"; mkdir -p "$BASE/$sid"
  printf '{"selftest_sleep":0,"output":"/tmp/nope","max_time":30,"started_at":%s}\n' "$(date +%s)" > "$BASE/$sid/meta.json"
  printf '0\n' > "$BASE/$sid/status"                       # 沒有 claim 檔（同 uid rm，契約 §9）
  run --separate-stderr "$BIN" --poll "$sid"
  [ "$status" -eq 1 ]; [ -z "$output" ]
  [[ "$stderr" != *"removed by something other than this tool"* ]]   # 最常見的觸發是本工具自己的併發拆除
  [[ "$stderr" != *"no other poll is involved"* ]]                   # 有——正在拆除的贏家
  [[ "$stderr" != *"retrying will not help"* ]]                      # 會——拆除完成後得到誠實的 gone／unknown
  [[ "$stderr" == *"still on disk"* ]]
  [[ "$stderr" == *"force-reap"* ]]                                  # 唯一誠實的出路要說出來
  [ -d "$BASE/$sid" ]
}

@test "R10-REG-A2 claim 先於目錄被拆除的視窗（正常併發拆除，round 9 實測 8.7%）→ 答案是 gone／unknown，絕不是 cannot claim" {
  sid="$(printf 'j%.0s' $(seq 1 32))"; mkdir -p "$BASE/$sid"
  printf '{"selftest_sleep":0,"output":"/tmp/nope","max_time":30,"started_at":%s}\n' "$(date +%s)" > "$BASE/$sid/meta.json"
  printf '0\n' > "$BASE/$sid/status"; : > "$BASE/$sid/claim"
  # 自校準（同 R5-L9）：先量此刻的 swift 啟動成本，把「目錄消失」排在 poll 抵達 claimRun 之後、有界重查（2 s）之內
  ghost="$(printf '0%.0s' $(seq 1 32))"
  B0=$(python3 -c 'import time;print(time.time())'); run "$BIN" --poll "$ghost"; B1=$(python3 -c 'import time;print(time.time())')
  rm "$BASE/$sid/claim"                                   # removeRun 的遞迴 unlink 先刪 claim、最後才 rmdir——這是那個視窗
  ( python3 -c "import time; time.sleep($B1-$B0+0.8)"; python3 -c 'import time;print(time.time())' > "$TMP/deleted-at"; rm -rf "$BASE/$sid" ) &
  S=$(python3 -c 'import time;print(time.time())')
  run --separate-stderr "$BIN" --poll "$sid"
  wait
  [ "$status" -eq 1 ]; [ -z "$output" ]
  [[ "$stderr" != *"cannot claim"* ]]
  # round 11 R11-6：`unknown run id` 在修前也會出現（目錄在 poll 抵達 resolveRun 之前就消失），所以
  # 只在「poll 啟動慢過我們的排程」時才接受它；目錄是在 poll 已經過了啟動之後才消失的話，答案**必須**是 gone。
  DEL=$(cat "$TMP/deleted-at"); LATE=$(python3 -c "import sys; print(1 if ($DEL - $S) >= ($B1-$B0)*0.9 else 0)")
  if [ "$LATE" = 1 ]; then [[ "$stderr" == *"gone"* ]]; else [[ "$stderr" == *"gone"* || "$stderr" == *"unknown run id"* ]]; fi
}

@test "R10-L9-1 abort 的 FAILED worker did not terminate 受 claim 保護：claim 被別人持有時 stdout 空、exit 1（不是 0——worker 還活著，後置條件沒成立）" {
  printf 'v\n' > "$TMP/victim"
  run "$BIN" --detach --model m --effort e --_selftest-sleep 60 --_selftest-ignore-term --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
  sleep 0.5
  hp=$(hold_claim "$BASE/$id"); sleep 0.5
  # 錨定在「worker 已收到 SIGTERM」（selftest worker 忽略它但會 touch term-seen），再讓 lock 在 grace 視窗內變不可判定
  ( for _ in $(seq 1 200); do [ -e "$BASE/$id/term-seen" ] && break; sleep 0.05; done; ln -f "$TMP/victim" "$BASE/$id/lock" ) &
  run --separate-stderr "$BIN" --abort "$id"
  wait
  [ "$status" -eq 1 ]; [ -z "$output" ]
  [[ "$stderr" == *"could not confirm the worker stopped"* ]]   # round 11：不可判定 ≠ 還活著，訊息只說測得到的事
  [ -d "$BASE/$id" ]
  kill -0 "$(pgrep -f -- "-interpret $BIN_REAL .* --_worker $id" | head -1)"   # round 11 R11-4 之後這個前提才真的成立：worker 活過了 SIGTERM
  kill "$hp" 2>/dev/null || true
  pkill -9 -f -- "-interpret $BIN_REAL .* --_worker $id" 2>/dev/null || true
  sleep 0.3
}

@test "R10-L9-1b abort 在 kill 未收斂且 claim 可得時：仍印 FAILED worker did not terminate、exit 2、run 保留（token 現在在 claim 之後印）" {
  printf 'v\n' > "$TMP/victim"
  run "$BIN" --detach --model m --effort e --_selftest-sleep 60 --_selftest-ignore-term --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
  sleep 0.5
  ( for _ in $(seq 1 200); do [ -e "$BASE/$id/term-seen" ] && break; sleep 0.05; done; ln -f "$TMP/victim" "$BASE/$id/lock" ) &
  run --separate-stderr "$BIN" --abort "$id"
  wait
  [ "$status" -eq 2 ]; [ "$output" = "FAILED worker did not terminate" ]
  [ -d "$BASE/$id" ]
  pkill -9 -f -- "-interpret $BIN_REAL .* --_worker $id" 2>/dev/null || true
  sleep 0.3
}

@test "R10-FR1 --force-reap 是 S9-2 的逃生口：lock 被換成 FIFO 讓 abort 拒絕、worker 續跑 → force-reap 終止 worker、清 run、exit 0" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 90 --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
  sleep 0.5
  wpid=$(pgrep -f -- "-interpret $BIN_REAL .* --_worker $id" | head -1); [ -n "$wpid" ]
  rm "$BASE/$id/lock"; mkfifo "$BASE/$id/lock"            # S9-2 重現：lock 不可信
  run --separate-stderr "$BIN" --abort "$id"
  [ "$status" -eq 1 ]; [ -z "$output" ]; kill -0 "$wpid"   # abort 被 refuseIfUntrusted 擋在殺 worker 之前，worker 活著
  run --separate-stderr "$BIN" --force-reap "$id"
  [ "$status" -eq 0 ]; [[ "$output" == REAPED* ]]
  no_worker_for "$id"
  [ ! -e "$BASE/$id" ]
}

@test "R10-FR2 --force-reap 對已完成的 run 取回 <base>/<id>.out.md：印 REAPED <path>，檔案保留（歸 caller）、run 目錄清掉" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 0 --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
  for _ in $(seq 1 100); do [ -e "$BASE/$id/status" ] && break; sleep 0.1; done
  [ -e "$BASE/$id/status" ]
  run --separate-stderr "$BIN" --force-reap "$id"
  [ "$status" -eq 0 ]; [ "$output" = "REAPED $BASE/$id.out.md" ]
  [ -s "$BASE/$id.out.md" ]
  [ ! -e "$BASE/$id" ]
}

@test "R10-FR3 --force-reap 的 id 驗證與模式互斥：格式錯／不存在 → exit 1、不發訊號；與 --poll 併給 → exit 1" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 20 --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
  sleep 0.5
  wpid=$(pgrep -f -- "-interpret $BIN_REAL .* --_worker $id" | head -1); [ -n "$wpid" ]
  ghost="$(printf '0%.0s' $(seq 1 32))"
  run --separate-stderr "$BIN" --force-reap "not-an-id"; [ "$status" -eq 1 ]; [ -z "$output" ]
  run --separate-stderr "$BIN" --force-reap "$ghost";     [ "$status" -eq 1 ]; [ -z "$output" ]; [[ "$stderr" == *"unknown run id"* ]]
  run --separate-stderr "$BIN" --force-reap "$id" --poll "$id"; [ "$status" -eq 1 ]; [ -z "$output" ]
  kill -0 "$wpid"                                          # 三次都沒有對任何程序發訊號
  "$BIN" --abort "$id" >/dev/null 2>&1 || true
}

@test "R10-FR4 --force-reap 繞過 claim 協定：claim 被另一 caller 持有仍終止 worker 並清 run——這就是它的語意，契約 §2 明寫" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 60 --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
  sleep 0.5
  hp=$(hold_claim "$BASE/$id"); sleep 0.5
  run --separate-stderr "$BIN" --force-reap "$id"
  [ "$status" -eq 0 ]; [[ "$output" == REAPED* ]]
  no_worker_for "$id"
  [ ! -e "$BASE/$id" ]
  kill "$hp" 2>/dev/null || true
}

@test "R10-B5s R9-B5 的靜態半：lock／claim 的建立行在 spawn（try p.run()）之前、id 的印出在最後——mutant「建立搬到 spawn 之後」在這裡會紅（round 9 實測動態半 5/5 抓不到）" {
  create=$(grep -n 'O_RDWR | O_CREAT | O_EXCL | O_NOFOLLOW' "$BIN_REAL" | head -1 | cut -d: -f1)
  spawn=$(grep -n 'try p.run()' "$BIN_REAL" | head -1 | cut -d: -f1)
  printid=$(grep -n '^    print(id); exit(0)' "$BIN_REAL" | head -1 | cut -d: -f1)
  [ -n "$create" ]; [ -n "$spawn" ]; [ -n "$printid" ]
  [ "$create" -lt "$spawn" ]
  [ "$spawn" -lt "$printid" ]
}

@test "R10-C 契約描述現行設計：無 claimTerminal；§3–§5 不以現在式提及 .done／.claimed；§3 的 run 目錄列舉含 claim 與 reported" {
  C="${BATS_TEST_DIRNAME}/../references/codex-call-contract.md"
  [ "$(grep -c 'claimTerminal' "$C")" -eq 0 ]
  sec=$(awk '/^## 3\. /{f=1} /^## 6\. /{f=0} f' "$C")
  bad=$(printf '%s\n' "$sec" | grep -E '\.done|\.claimed' | grep -vE '移除|取消|round 9|前三種|已關閉|不再' || true)
  [ -z "$bad" ]
  printf '%s\n' "$sec" | grep -E '^- base：' | grep -q '`claim`'
  printf '%s\n' "$sec" | grep -E '^- base：' | grep -q '`reported`'
}

@test "R11-HOOK --_selftest-ignore-term 的前提本身要被斷言：worker 收到 SIGTERM 後 3 s 仍活、無 status（round 10 把 SIG_IGN 換成 handler 時靜默壞掉，4/91 個 case 綠的理由變了）" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 30 --_selftest-ignore-term --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
  sleep 0.5
  wpid=$(pgrep -f -- "-interpret $BIN_REAL .* --_worker $id" | head -1); [ -n "$wpid" ]
  kill -TERM "$wpid"
  sleep 3
  [ -e "$BASE/$id/term-seen" ]                           # 訊號真的送達了（round 10 的錨點仍在）
  kill -0 "$wpid"                                        # ……而 worker 活過它
  [ ! -e "$BASE/$id/status" ]                            # 沒有提早 finish
  run "$BIN" --force-reap "$id"; [ "$status" -eq 0 ]
  no_worker_for "$id"
}

@test "R11-ABORT-MSG abort 第一輪沒收斂是因為 lock 變不可判定時，stderr 不得宣稱 worker 還在燒錢——只能說無法確認（L-R10-2：訊息斷言了測不到的事）" {
  printf 'v\n' > "$TMP/victim"
  run "$BIN" --detach --model m --effort e --_selftest-sleep 60 --_selftest-ignore-term --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
  sleep 0.5
  hp=$(hold_claim "$BASE/$id"); sleep 0.5
  ( for _ in $(seq 1 200); do [ -e "$BASE/$id/term-seen" ] && break; sleep 0.05; done; ln -f "$TMP/victim" "$BASE/$id/lock" ) &
  run --separate-stderr "$BIN" --abort "$id"
  wait
  [ "$status" -eq 1 ]; [ -z "$output" ]
  [[ "$stderr" != *"still spending"* ]]
  [[ "$stderr" == *"could not confirm"* ]]
  kill "$hp" 2>/dev/null || true
  pkill -9 -f -- "-interpret $BIN_REAL .* --_worker $id" 2>/dev/null || true
  sleep 0.3
}

@test "R11-FR5 --force-reap 清不掉 run 目錄時：exit 2、stdout 是列舉內的 FAILED token，且帶上仍在磁碟上的 <id>.out.md 路徑（「一定能取回輸出」在清理失敗時仍成立）" {
  run "$BIN" --detach --model m --effort e --_selftest-sleep 0 --instructions i "p"; [ "$status" -eq 0 ]; id="$output"
  for _ in $(seq 1 100); do [ -e "$BASE/$id/status" ] && break; sleep 0.1; done
  [ -s "$BASE/$id.out.md" ]
  chmod 0500 "$BASE"                                     # removeItem(<id>) → EACCES
  run --separate-stderr "$BIN" --force-reap "$id"
  chmod 0700 "$BASE"
  [ "$status" -eq 2 ]
  [[ "$output" == "FAILED could not remove run dir"* ]]
  [[ "$output" == *"$BASE/$id.out.md"* ]]
  [ -s "$BASE/$id.out.md" ]; [ -d "$BASE/$id" ]
}

@test "R11-LINT 契約枚舉 lint 存在、自測拒絕每個壞 fixture、對現行契約＋code 通過（round 10 同型缺陷在契約裡復發四次後改機器擋）" {
  L="${BATS_TEST_DIRNAME}/lint-contract-enumerations.sh"
  [ -f "$L" ]
  run bash "$L" --selftest; [ "$status" -eq 0 ]
  run bash "$L"; [ "$status" -eq 0 ]
}

@test "R10-RC13 CHANGELOG 宣稱的 case 數由 lint 對照實際值：lint 存在、自測會拒絕錯的數字、對現行 CHANGELOG 通過（第五度復發後改機器擋）" {
  L="${BATS_TEST_DIRNAME}/lint-changelog-counts.sh"
  [ -f "$L" ]
  run bash "$L" --selftest; [ "$status" -eq 0 ]
  run bash "$L"; [ "$status" -eq 0 ]
}
