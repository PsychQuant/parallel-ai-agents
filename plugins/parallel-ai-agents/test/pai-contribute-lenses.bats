#!/usr/bin/env bats
# pai-contribute-lenses（把本機 user 層的 lens 備成公共 lens pack 的一條驗證過的分支）的 bats 測試。
#
# 上游是一個本機 bare repo（由目前這棵樹做出來），工具照正式路徑 clone 它、寫入、commit、跑 validate.py——
# 沒有 dry-run 捷徑。`[39-NN]` 是 #39 那 29 個 HIGH：issue 用 20 條寫下它們，這裡拆成 29 個可測的敘述
# （編號是本檔的，不是原 verify 報告的）。
#
# 每一次執行都經 contribute()，它順便釘三件事：沒有 `git push`、沒有任何 `gh`、上游與使用者的 CSV 一個位元都沒變。

setup_file() {
  # 呼叫者環境裡的 GIT_DIR 等會讓下面每一個 git 改到別的 repo（#121，做法同 pai-iter-commit.bats）
  local v
  for v in $(git rev-parse --local-env-vars); do unset "$v"; done
  local root="${BATS_TEST_DIRNAME}/../../.." seed="${BATS_FILE_TMPDIR}/seed" p=plugins/parallel-ai-agents
  export GIT_CONFIG_GLOBAL="${BATS_FILE_TMPDIR}/gitconfig" GIT_CONFIG_NOSYSTEM=1
  git config --global user.name tester
  git config --global user.email t@example.com
  git config --global init.defaultBranch main
  mkdir -p "$seed/.claude-plugin" "$seed/$p"
  cp "$root/.claude-plugin/marketplace.json" "$seed/.claude-plugin/"
  cp -R "$root/plugins/pai-lenses" "$seed/plugins/"
  cp -R "$root/$p/.claude-plugin" "$root/$p/bin" "$root/$p/references" "$root/$p/skills" "$root/$p/workflows" "$seed/$p/"
  find "$seed" -name __pycache__ -prune -exec rm -rf {} +
  # pack 換成固定的內容：貢獻一條 lens 就會改版本與條數，下面的期望值不能跟著它變
  rm -rf "$seed/plugins/pai-lenses/lenses"
  mkdir "$seed/plugins/pai-lenses/lenses"
  printf 'key,focus,needsSrt,override\ndocs-vs-code,"文件與程式碼對不對得上：(1) 旗標, (2) 預設值",,\n' > "$seed/plugins/pai-lenses/lenses/code.csv"
  python3 - "$seed/plugins/pai-lenses/.claude-plugin/plugin.json" "$seed/.claude-plugin/marketplace.json" <<'PY'
import json, sys
for path in sys.argv[1:]:
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    for entry in d.get("plugins", [d]):
        if entry["name"] == "pai-lenses":
            entry["version"] = "0.2.0"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
PY
  git -C "$seed" init -q
  git -C "$seed" add -A
  git -C "$seed" commit -qm seed
  git clone -q --bare "$seed" "${BATS_FILE_TMPDIR}/upstream.git"
}

setup() {
  local v
  for v in $(git rev-parse --local-env-vars); do unset "$v"; done
  BIN="${BATS_TEST_DIRNAME}/../bin/pai-contribute-lenses"
  SKILL="${BATS_TEST_DIRNAME}/../skills/ensemble-contribute-lenses/SKILL.md"
  UP="${BATS_TEST_TMPDIR}/upstream.git"
  cp -R "${BATS_FILE_TMPDIR}/upstream.git" "$UP"
  export HOME="${BATS_TEST_TMPDIR}/home" TMPDIR="${BATS_TEST_TMPDIR}/tmp"
  export PAI_CONTRIB_UPSTREAM_URL="$UP"
  unset PAI_USER_LENS_DIR
  MINE="$HOME/.claude/pai-lenses"
  SHIM="${BATS_TEST_TMPDIR}/shim"
  CALLS="${BATS_TEST_TMPDIR}/calls"
  mkdir -p "$MINE" "$TMPDIR" "$SHIM"
  : > "$CALLS"
  printf '#!/bin/sh\necho "git $*" >> "%s"\nexec "%s" "$@"\n' "$CALLS" "$(command -v git)" > "$SHIM/git"
  printf '#!/bin/sh\necho "gh $*" >> "%s"\nexit 97\n' "$CALLS" > "$SHIM/gh"
  chmod +x "$SHIM/git" "$SHIM/gh"
  printf 'key,focus,needsSrt,override\nperf,"熱路徑：(1) 複雜度, (2) 重算",,\n' > "$MINE/code.csv"
  PACK=plugins/pai-lenses/lenses/code.csv
}

upstream_state() { git -C "$UP" for-each-ref; }

contribute() {
  local refs mine
  refs=$(upstream_state)
  mine=$(cat "$MINE"/*.csv | cksum)
  run env PATH="$SHIM:$PATH" python3 "$BIN" "$@"
  [ "$(upstream_state)" = "$refs" ]
  [ "$(cat "$MINE"/*.csv | cksum)" = "$mine" ]
  run_calls=$(cat "$CALLS")
  [[ "$run_calls" != *"git push"* && "$run_calls" != *" push "* && "$run_calls" != *"gh "* ]]
}

clone() { printf '%s\n' "$TMPDIR"/pai-contribute-*/repo; }
no_clone() { nothing_left && [[ "$(cat "$CALLS")" != *clone* ]]; }
nothing_left() { [ -z "$(ls -A "$TMPDIR")" ]; }
pack_json() { python3 "$(clone)/plugins/parallel-ai-agents/bin/pai-parse-lens-csv" "$(clone)/${1:-$PACK}"; }
# pack_get <key> <欄>：該 lens 的值（沒有該欄印空字串；沒有該 lens 報錯）
pack_get() { pack_json "${3:-$PACK}" | python3 -c 'import json,sys; l,=[x for x in json.load(sys.stdin) if x["key"]==sys.argv[1]]; print(l.get(sys.argv[2],""))' "$1" "$2"; }
versions() {
  python3 - "$(clone)" <<'PY'
import json, sys
r = sys.argv[1]
print(json.load(open(r + "/plugins/pai-lenses/.claude-plugin/plugin.json"))["version"],
      *[p["version"] for p in json.load(open(r + "/.claude-plugin/marketplace.json"))["plugins"] if p["name"] == "pai-lenses"])
PY
}
# upstream_edit <shell 片段>：在上游的 main 上再加一個 commit（片段的 cwd 是工作樹根）
upstream_edit() {
  local w="${BATS_TEST_TMPDIR}/edit"
  rm -rf "$w"
  git clone -q "$UP" "$w"
  ( cd "$w" && eval "$1" )
  git -C "$w" add -A
  git -C "$w" commit -qm edit
  git -C "$w" push -q origin HEAD
}

# ── 寫入與閘門的順序 ──

@test "[39-01][39-02] 上游檢查沒過 → exit 1、不留 clone、不印推送指令，使用者所在的工作樹沒動" {
  upstream_edit 'mkdir plugins/pai-lenses/lenses/sub && echo x > plugins/pai-lenses/lenses/sub/x.csv'
  git clone -q "$UP" "$HOME/work"
  before=$(git -C "$HOME/work" status --porcelain; cksum "$HOME/work/$PACK")
  cd "$HOME/work"
  contribute code perf
  [ "$status" -eq 1 ]
  [[ "$output" == *"validate.py"* && "$output" == *"不能有子目錄"* ]]
  [[ "$output" != *"push -u"* ]]
  nothing_left
  [ "$(git status --porcelain; cksum "$HOME/work/$PACK")" = "$before" ]
}

@test "[39-03][39-04] 不 fork：有東西可送與沒東西可送都不呼叫 gh（contribute() 逐次檢查）" {
  contribute code perf
  [ "$status" -eq 0 ]
  git -C "$UP" show "main:$PACK" > "$MINE/code.csv"
  contribute code docs-vs-code
  [ "$status" -eq 4 ]
  [[ "$output" == *"已經有"* && "$output" != *"push -u"* ]]
}

@test "[39-05][39-06][39-07] 重跑：每次都從全新 clone 開始，只多一條、只 bump 一次、同內容同分支名" {
  contribute code perf
  [ "$status" -eq 0 ]
  first=$(git -C "$(clone)" branch --show-current)
  rm -rf "$TMPDIR"/pai-contribute-*
  contribute code perf
  [ "$status" -eq 0 ]
  [ "$(git -C "$(clone)" branch --show-current)" = "$first" ]
  [ "$(pack_json | grep -o '"key": "perf"' | wc -l | tr -d ' ')" = 1 ]
  [ "$(versions)" = "0.3.0 0.3.0" ]
  [ "$(git -C "$(clone)" rev-list --count origin/main..HEAD)" = 1 ]
}

@test "[39-07] 同樣的內容已經推過、還沒合併 → exit 1 指名那條分支，不再備一條" {
  contribute code perf
  git -C "$(clone)" push -q origin HEAD
  branch=$(git -C "$(clone)" branch --show-current)
  rm -rf "$TMPDIR"/pai-contribute-*
  contribute code perf
  [ "$status" -eq 1 ]
  [[ "$output" == *"$branch"* ]]
  nothing_left
}

# ── 「已回流」的判定 ──

@test "[39-08] 中途失敗後重跑不會被判成已回流" {
  upstream_edit 'mkdir plugins/pai-lenses/lenses/sub && echo x > plugins/pai-lenses/lenses/sub/x.csv'
  contribute code perf
  [ "$status" -eq 1 ]
  upstream_edit 'rm -r plugins/pai-lenses/lenses/sub'
  contribute code perf
  [ "$status" -eq 0 ]
  [ "$(pack_get perf key)" = perf ]
}

@test "[39-09] 任何結局都不叫使用者刪本機的 lens" {
  contribute code perf
  [[ "$output" == *"合併"* && "$output" == *"不要刪"* ]]
  git -C "$UP" show "main:$PACK" > "$MINE/code.csv"
  contribute code docs-vs-code
  [[ "$output" != *"可刪"* && "$output" != *"可以刪"* ]]
  run grep -E '可刪|可以刪' "$SKILL"
  [ "$status" -eq 1 ]
}

@test "[39-10] 「上游已經有」只看上游：本機 checkout 有而上游沒有 → 照送；上游有而本機過期 → 不送" {
  git clone -q "$UP" "$HOME/work"
  printf 'perf,"熱路徑：(1) 複雜度, (2) 重算",,\n' >> "$HOME/work/$PACK"
  cd "$HOME/work"
  contribute code perf
  [ "$status" -eq 0 ]
  git checkout -q -- .
  upstream_edit "printf 'perf,\"熱路徑：(1) 複雜度, (2) 重算\",,\\n' >> $PACK"
  contribute code perf
  [ "$status" -eq 4 ]
}

# ── 資料寫入 ──

@test "[39-11][39-12] 上游 CSV 少尾端換行 → 新的一條自成一列，前一列與它的 override 欄都沒變" {
  upstream_edit "printf 'last,\"最後一列\",,true' >> $PACK"
  contribute code perf
  [ "$status" -eq 0 ]
  [ "$(pack_get perf focus)" = "熱路徑：(1) 複雜度, (2) 重算" ]
  [ "$(pack_get perf override)" = "" ]
  [ "$(pack_get last override)" = True ]
  [ "$(pack_json | grep -o '"key"' | wc -l | tr -d ' ')" = 3 ]
}

@test "[39-13] 寫進去的東西讀不回來 → 就算 validate.py 說通過也 exit 1" {
  upstream_edit '
    printf "import sys\nsys.exit(0)\n" > plugins/pai-lenses/scripts/validate.py
    cd plugins/parallel-ai-agents/bin && mv pai-parse-lens-csv real && printf "%s\n" \
      "import json, os, subprocess, sys" \
      "r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), \"real\"), sys.argv[1]], capture_output=True, text=True)" \
      "print(json.dumps(json.loads(r.stdout)[:1]))" > pai-parse-lens-csv'
  contribute code perf
  [ "$status" -eq 1 ]
  [[ "$output" == *"讀回"* && "$output" != *"push -u"* ]]
  nothing_left
}

@test "[39-14] 含逗號、雙引號、換行的 focus 逐字讀回；其他列的原文一個字都沒動" {
  printf 'key,focus,needsSrt,override\r\nq,"第一行, 有 ""引號""\r\n第二行",yes,\r\n' > "$MINE/code.csv"
  contribute code q
  [ "$status" -eq 0 ]
  [ "$(pack_get q focus)" = $'第一行, 有 "引號"\n第二行' ]
  [ "$(pack_get q needsSrt)" = True ]
  run git -C "$(clone)" diff --numstat origin/main HEAD -- "$PACK"
  [ "$(printf '%s' "$output" | cut -f1,2)" = $'2\t0' ]
}

# ── override ──

@test "[39-15][39-16] 本機標了 override 但上游沒有同 key → 以新增送出，override 欄留空，並說出來" {
  printf 'key,focus,needsSrt,override\nperf,查效能,,true\n' > "$MINE/code.csv"
  contribute code perf
  [ "$status" -eq 0 ]
  [[ "$output" == *"新增 perf"* && "$output" == *"override 欄留空"* ]]
  run grep override "$TMPDIR"/pai-contribute-*/pr-body.md
  [ "$status" -eq 1 ]
  tail -1 "$(clone)/$PACK" | grep -qx 'perf,查效能,,'
}

@test "[39-15] 本機沒標 override 但撞到 built-in → exit 3，列出會被取代的原文，什麼都不留" {
  printf 'key,focus\nsecurity,我的版本\nperf,查效能\n' > "$MINE/code.csv"
  contribute code perf security
  [ "$status" -eq 3 ]
  [[ "$output" == *"--override-reason 'security="* && "$output" == *"攻擊者"* ]]
  [[ "$output" != *"--override-reason 'perf="* ]]
  nothing_left
}

@test "[39-17] 取代 built-in：override=true，理由進 PR 描述；新增的那條不帶取代字樣" {
  printf 'key,focus\nsecurity,我的版本\nperf,查效能\n' > "$MINE/code.csv"
  contribute code perf security --override-reason 'security=原本那條沒有看 CI'
  [ "$status" -eq 0 ]
  [ "$(pack_get security override)" = True ]
  [ "$(pack_get perf override)" = "" ]
  body=$(cat "$TMPDIR"/pai-contribute-*/pr-body.md)
  [[ "$body" == *"取代 security"*"原本那條沒有看 CI"* ]]
  [ "$(grep -c '取代' "$TMPDIR"/pai-contribute-*/pr-body.md)" = 1 ]
}

@test "[39-18] 理由空白、全形空白、沒有等號、重複、給了沒選的 key → exit 2，還沒 clone" {
  printf 'key,focus\nsecurity,我的版本\n' > "$MINE/code.csv"
  for r in 'security=' 'security=  ' 'security=　' 'security' 'other=理由'; do
    contribute code security --override-reason "$r"
    [ "$status" -eq 2 ]
  done
  contribute code security --override-reason security=a --override-reason security=b
  [ "$status" -eq 2 ]
  no_clone
}

@test "[39-19] 一次只收一個 profile：同 key 在別的 profile 要另外給理由" {
  upstream_edit '
    printf "key,focus,needsSrt,override\nshared,上游的,,\n" > plugins/pai-lenses/lenses/academic.csv
    printf "shared,上游的,,\n" >> plugins/pai-lenses/lenses/code.csv'
  printf 'key,focus\nshared,我的\n' | tee "$MINE/code.csv" > "$MINE/academic.csv"
  contribute code shared --override-reason shared=理由
  [ "$status" -eq 0 ]
  run git -C "$(clone)" diff --name-only origin/main HEAD
  [[ "$output" != *academic* ]]
  rm -rf "$TMPDIR"/pai-contribute-*
  contribute academic shared
  [ "$status" -eq 3 ]
}

@test "取代 pack 裡既有的一條：原地換掉、不加第二列、override 欄維持空白；沒給理由 → exit 3" {
  upstream_edit "printf 'mid,上游的,,\\n\"tail\",尾,,\\n' >> $PACK"
  printf 'key,focus,needsSrt,override\nmid,我的,,true\n' > "$MINE/code.csv"
  contribute code mid
  [ "$status" -eq 3 ]
  contribute code mid --override-reason mid=更完整
  [ "$status" -eq 0 ]
  tail -2 "$(clone)/$PACK" | head -1 | grep -qx 'mid,我的,,'
  [ "$(tail -1 "$(clone)/$PACK")" = '"tail",尾,,' ]      # 不必要的引號也照留：別的列是原文，不是重寫
}

@test "給了理由但其實是新增 → 說理由沒用到，PR 描述不寫取代" {
  contribute code perf --override-reason perf=理由
  [ "$status" -eq 0 ]
  [[ "$output" == *"理由沒有用到"* ]]
  run grep -E '取代|理由' "$TMPDIR"/pai-contribute-*/pr-body.md
  [ "$status" -eq 1 ]
}

# ── repo 解析與隔離 ──

@test "[39-20][39-23] 不呼叫 gh repo fork，只印出說明：沒有寫入權限的人先 fork" {
  contribute code perf
  [ "$status" -eq 0 ]
  [[ "$output" == *"gh repo fork --remote"* ]]
}

@test "[39-21] 不重用既有 clone：舊版的 cache clone 與使用者自己的 clone 都沒被碰" {
  mkdir -p "$HOME/.cache/pai-contrib"
  git clone -q "$UP" "$HOME/.cache/pai-contrib/parallel-ai-agents"
  before=$(cd "$HOME" && find .cache -type f -exec cksum {} + | sort)
  upstream_edit "printf 'newer,上游比較新,,\\n' >> $PACK"
  contribute code perf
  [ "$status" -eq 0 ]
  [ "$(pack_get newer key)" = newer ]
  [ "$(cd "$HOME" && find .cache -type f -exec cksum {} + | sort)" = "$before" ]
}

@test "[39-22] 使用者的工作樹有 staged／未提交的改動、而且 GIT_* 指向它 → 不夾帶、不被動到" {
  git clone -q "$UP" "$HOME/work"
  cd "$HOME/work"
  echo secret > staged.txt && git add staged.txt && echo dirty >> README-local.md
  before=$(git status --porcelain; git rev-parse HEAD; git for-each-ref)
  export GIT_DIR="$HOME/work/.git" GIT_WORK_TREE="$HOME/work" GIT_INDEX_FILE="$HOME/work/.git/index"
  contribute code perf
  unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
  [ "$status" -eq 0 ]
  [ "$(git status --porcelain; git rev-parse HEAD; git for-each-ref)" = "$before" ]
  run git -C "$(clone)" diff --name-only origin/main HEAD
  [ "$output" = $'.claude-plugin/marketplace.json\nplugins/pai-lenses/.claude-plugin/plugin.json\nplugins/pai-lenses/lenses/code.csv' ]
}

@test "使用者全域的 git hook 不會在 clone 裡執行" {
  mkdir "$HOME/hooks"
  printf '#!/bin/sh\necho hooked > injected.txt; git add injected.txt\n' > "$HOME/hooks/pre-commit"
  chmod +x "$HOME/hooks/pre-commit"
  cp "$GIT_CONFIG_GLOBAL" "$HOME/gitconfig"
  export GIT_CONFIG_GLOBAL="$HOME/gitconfig"
  git config --global core.hooksPath "$HOME/hooks"
  contribute code perf
  [ "$status" -eq 0 ]
  [ -z "$(git -C "$(clone)" ls-files injected.txt)" ]
}

# ── 其他 ──

@test "[39-24] docstring 與 SKILL.md 提到的旗標，argparse 都真的有" {
  run python3 "$BIN" --help
  [ "$status" -eq 0 ]
  help="$output"
  for f in $(sed -n '/^用法/,/^退出碼/p' "$BIN" | grep -oE -- '--[a-z][a-z-]+' | sort -u) \
           $(grep 'pai-contribute-lenses"' "$SKILL" | grep -oE -- '--[a-z][a-z-]+' | sort -u); do
    [[ "$help" == *"$f"* ]]
  done
  [[ "$help" == *"--override-reason"* ]]
}

@test "[39-25] 新 profile → exit 1，說明那是層 ①、本工具不做；不留東西" {
  printf 'key,focus\nx,y\n' > "$MINE/legal.csv"
  contribute legal x
  [ "$status" -eq 1 ]
  [[ "$output" == *"層 ①"* && "$output" == *"lens-layers.md"* ]]
  nothing_left
}

@test "[39-25] 查不到 profile 清單（node 壞掉）是錯誤，不會被當成新 profile" {
  printf '#!/bin/sh\nexit 1\n' > "$SHIM/node"
  chmod +x "$SHIM/node"
  contribute code perf
  [ "$status" -eq 1 ]
  [[ "$output" == *"查不到"* && "$output" != *"層 ①"* ]]
  nothing_left
}

@test "[39-26] key 形狀不合（空白、~、..、斜線、中文、開頭的 -）→ exit 2，一個 git 指令都沒跑" {
  for k in 'a b' 'a~1' '..' 'a/b' '效能' '' 'a.lock' '-x'; do
    contribute code "$k"
    [ "$status" -eq 2 ]
  done
  contribute ../code perf
  [ "$status" -eq 2 ]
  [ ! -s "$CALLS" ]
}

@test "[39-27] 兩處版本一起 bump；marketplace 沒有 entry、或上游兩處本來就不同步 → exit 1、不留單邊" {
  contribute code perf
  [ "$(versions)" = "0.3.0 0.3.0" ]
  rm -rf "$TMPDIR"/pai-contribute-*
  upstream_edit 'sed -i.bak "s/\"version\": \"0.2.0\"/\"version\": \"0.2.1\"/" .claude-plugin/marketplace.json && rm .claude-plugin/marketplace.json.bak'
  contribute code perf
  [ "$status" -eq 1 ]
  [[ "$output" == *"0.2.0"* && "$output" == *"0.2.1"* ]]
  upstream_edit 'python3 -c "import json; p=\".claude-plugin/marketplace.json\"; m=json.load(open(p)); m[\"plugins\"].pop(); json.dump(m, open(p, \"w\"))"'
  contribute code perf
  [ "$status" -eq 1 ]
  [[ "$output" == *"marketplace.json"* ]]
  nothing_left
}

@test "[39-28] 在 git worktree 裡執行（.git 是檔案）照常完成；PR 描述寫在 clone 外面、不含本機路徑" {
  git clone -q "$UP" "$HOME/work"
  git -C "$HOME/work" worktree add -q "$HOME/wt"
  cd "$HOME/wt"
  contribute code perf
  [ "$status" -eq 0 ]
  [ -f "$TMPDIR"/pai-contribute-*/pr-body.md ]
  [ -z "$(git -C "$(clone)" status --porcelain --ignored)" ]
  run grep -F "$HOME" "$TMPDIR"/pai-contribute-*/pr-body.md
  [ "$status" -eq 1 ]
  run git -C "$(clone)" log -1 --format=%B
  [[ "$output" != *"$HOME"* ]]
}

@test "[39-29] 主路徑走到底：照印出的兩行指令推送 → 上游那條分支自己通過 validate.py，gh 拿到對的參數" {
  contribute code perf
  [ "$status" -eq 0 ]
  push=$(printf '%s\n' "$output" | grep -E '^ +git -C .* push -u origin ')
  pr=$(printf '%s\n' "$output" | grep -E '^ +cd .* && gh pr create ')
  branch=$(git -C "$(clone)" branch --show-current)
  eval "$push"
  git clone -q -b "$branch" "$UP" "$HOME/review"
  run python3 "$HOME/review/plugins/pai-lenses/scripts/validate.py" --base origin/main
  [ "$status" -eq 0 ]
  [[ "$output" == *"0.2.0 → 0.3.0"* ]]
  ( PATH="$SHIM:$PATH"; eval "$pr" ) || true
  grep -q -- "gh pr create --repo PsychQuant/parallel-ai-agents --base main --title .*perf.* --body-file $TMPDIR/.*/pr-body.md" "$CALLS"
}

# ── 本機 CSV 的形狀（宣告成功卻送出殘缺的 lens，比報錯更糟）──

@test "本機那一列的 focus 沒有用雙引號包、或裡面的雙引號沒有加倍 → exit 1，還沒 clone" {
  printf 'key,focus,needsSrt,override\nperf,複雜度, 重算, 快取, N+1\n' > "$MINE/code.csv"
  contribute code perf
  [ "$status" -eq 1 ]
  [[ "$output" == *"雙引號"* ]]
  printf 'key,focus\nperf,"檢查 "N+1" 問題"\n' > "$MINE/code.csv"
  contribute code perf
  [ "$status" -eq 1 ]
  [[ "$output" == *"雙引號"* ]]
  no_clone
}

@test "本機 header 拼錯、key 重複、key 不存在、focus 空白、檔案不存在 → exit 1，還沒 clone" {
  printf 'key,focus,needsSRT\nperf,x,true\n' > "$MINE/code.csv"
  contribute code perf
  [ "$status" -eq 1 ]
  [[ "$output" == *"needsSRT"* ]]
  printf 'key,focus\nperf,x\nperf,y\nempty,\n' > "$MINE/code.csv"
  contribute code perf
  [ "$status" -eq 1 ]
  [[ "$output" == *"2 列"* ]]
  contribute code nope
  [ "$status" -eq 1 ]
  [[ "$output" == *"perf"* ]]
  contribute code empty
  [ "$status" -eq 1 ]
  contribute lecture perf
  [ "$status" -eq 1 ]
  no_clone
}

@test "本機檔有 BOM、別的列壞掉 → 只看選的那一列" {
  printf '\xef\xbb\xbfkey,focus\nperf,查效能\nbroken,a,b,c\n' > "$MINE/code.csv"
  contribute code perf
  [ "$status" -eq 0 ]
  [ "$(pack_get perf focus)" = 查效能 ]
}

# ── 上游 CSV 的其他形狀 ──

@test "上游該 profile 還沒有 CSV → 建一個帶完整 header 的檔" {
  printf 'key,focus,needsSrt\nsrt,對逐字稿,1\n' > "$MINE/lecture.csv"
  contribute lecture srt
  [ "$status" -eq 0 ]
  [ "$(cat "$(clone)/plugins/pai-lenses/lenses/lecture.csv")" = $'key,focus,needsSrt,override\nsrt,對逐字稿,true,' ]
}

@test "上游 CSV 只有 key,focus 兩欄、BOM、CRLF → 需要時補欄，換行與 BOM 照原檔" {
  upstream_edit "printf '\\xef\\xbb\\xbfkey,focus\\r\\nold,舊的\\r\\n' > $PACK"
  printf 'key,focus\nsecurity,我的\n' > "$MINE/code.csv"
  contribute code security --override-reason security=理由
  [ "$status" -eq 0 ]
  printf '\xef\xbb\xbfkey,focus,override\r\nold,舊的\r\nsecurity,我的,true\r\n' | cmp - "$(clone)/$PACK"
}

@test "多條一起送：上游已經有的那條略過，其餘照送" {
  upstream_edit "printf 'perf,\"熱路徑：(1) 複雜度, (2) 重算\",,\\n' >> $PACK"
  printf 'cache,查快取\n' >> "$MINE/code.csv"
  contribute code perf cache
  [ "$status" -eq 0 ]
  [[ "$output" == *"略過 perf"* && "$output" == *"新增 cache"* ]]
  run grep perf "$TMPDIR"/pai-contribute-*/pr-body.md
  [ "$status" -eq 1 ]
  run git -C "$(clone)" diff --numstat origin/main HEAD -- "$PACK"
  [ "$(printf '%s' "$output" | cut -f1,2)" = $'1\t0' ]
}

@test "與 built-in 逐字相同 → 不是取代，exit 4" {
  python3 - "${BATS_TEST_DIRNAME}/../references/builtin-lenses.csv" "$MINE/code.csv" <<'PY'
import csv, sys
row, = [r for r in csv.DictReader(open(sys.argv[1], encoding="utf-8", newline="")) if (r["profile"], r["key"]) == ("code", "security")]
csv.writer(open(sys.argv[2], "w", encoding="utf-8", newline="")).writerows([["key", "focus"], ["security", row["focus"]]])
PY
  contribute code security
  [ "$status" -eq 4 ]
  nothing_left
}

@test "上游拿不到、或上游沒有 pai-lenses → exit 1，不留東西" {
  PAI_CONTRIB_UPSTREAM_URL="${BATS_TEST_TMPDIR}/nope.git" contribute code perf
  [ "$status" -eq 1 ]
  nothing_left
  upstream_edit 'git rm -rq plugins/pai-lenses'
  contribute code perf
  [ "$status" -eq 1 ]
  [[ "$output" == *"plugins/pai-lenses"* ]]
  nothing_left
}

@test "用法錯：少 profile、少 key、不認得的旗標 → exit 2" {
  contribute
  [ "$status" -eq 2 ]
  contribute code
  [ "$status" -eq 2 ]
  contribute code perf --push
  [ "$status" -eq 2 ]
}

# ── #39 verify 第 1 輪 ──

@test "r1 H1 備好的分支上，這份測試自己照樣綠：不看 pack 現在的版本與條數" {
  contribute code perf
  [ "$status" -eq 0 ]
  mkdir "$(clone)/plugins/parallel-ai-agents/test"
  cp "$BATS_TEST_FILENAME" "$(clone)/plugins/parallel-ai-agents/test/"
  run env -u GIT_CONFIG_GLOBAL -u PAI_CONTRIB_UPSTREAM_URL bats -f '^\[39-(03|05|09|11|27|29)\]' \
    "$(clone)/plugins/parallel-ai-agents/test/${BATS_TEST_FILENAME##*/}"
  [ "$status" -eq 0 ]
  [ "$(printf '%s\n' "$output" | grep -cE '^ok |✓')" = 6 ]
}

@test "r1 H1 備好的分支上，同一個 PR 的另一個 job（test_validate.py）也照樣綠：它自己寫版本號，不能跟真的版本撞" {
  contribute code perf
  [ "$status" -eq 0 ]
  mkdir "$(clone)/plugins/parallel-ai-agents/test"
  cp "${BATS_TEST_DIRNAME}/oracle_history.py" "$(clone)/plugins/parallel-ai-agents/test/"   # test_validate.py 要它的 git_env
  cd "$(clone)/plugins/pai-lenses/scripts"
  run python3 test_validate.py ValidateTest.test_changed_lens_without_bump_is_error_and_with_bump_passes \
    ValidateTest.test_one_sided_bump_is_error_and_two_sided_passes ValidateTest.test_event_semantics_differ_between_push_and_default
  [ "$status" -eq 0 ]
}

@test "r1 M1 focus 沒包雙引號、只有一兩個逗號（欄位數沒超過 header）→ exit 1，還沒 clone" {
  for row in 'perf,複雜度, 重算' 'perf,複雜度, 重算, 快取' 'perf, "複雜度, 重算"' 'perf,查效能,是,'; do
    printf 'key,focus,needsSrt,override\n%s\n' "$row" > "$MINE/code.csv"
    contribute code perf
    [ "$status" -eq 1 ]
    [[ "$output" == *"雙引號"* && "$output" == *"needsSrt"* ]]
  done
  no_clone
}

@test "r1 M1 needsSrt／override 的合法寫法（不分大小寫、含空白）照收" {
  for v in '' 0 False no 1 ' TRUE ' yes; do
    printf 'key,focus,needsSrt,override\nperf,查效能,%s,%s\n' "$v" "$v" > "$MINE/code.csv"
    contribute code perf
    [ "$status" -eq 0 ]
    rm -rf "$TMPDIR"/pai-contribute-*
  done
}

@test "r1 M2 已經推過、但上游在那之後前進了 → 說要先刪掉那條分支；照做之後備得出來" {
  contribute code perf
  branch=$(git -C "$(clone)" branch --show-current)
  git -C "$(clone)" push -q origin HEAD
  rm -rf "$TMPDIR"/pai-contribute-*
  contribute code perf
  [ "$status" -eq 1 ]
  [[ "$output" == *"不必再備"* && "$output" != *"DELETE"* ]]
  upstream_edit 'echo x > other.txt'
  contribute code perf
  [ "$status" -eq 1 ]
  [[ "$output" != *"不必再備"* && "$output" == *"PR 會跟著關閉"* ]]
  del=$(printf '%s\n' "$output" | grep -E '^ +gh api ')
  cd "$HOME"                                             # 使用者不一定在 git repo 裡
  ( PATH="$SHIM:$PATH"; eval "$del" ) || true
  ref=$(sed -n 's|^gh api -X DELETE repos/PsychQuant/parallel-ai-agents/git/||p' "$CALLS")
  [ "$ref" = "refs/heads/$branch" ]
  : > "$CALLS"
  git -C "$UP" update-ref -d "$ref"
  contribute code perf
  [ "$status" -eq 0 ]
}

@test "r1 M2 輸出與 SKILL.md 都說：前一條合併後才備下一條（兩條會寫同一個版本號）" {
  contribute code perf
  [[ "$output" == *"這條合併之後，再備下一條"* ]]
  grep -q '前一條合併之後，再備下一條' "$SKILL"
}

@test "r1 M3 輸出寫出 commit 的作者；與 committer 不同時兩個都寫" {
  contribute code perf
  [ "$status" -eq 0 ]
  [[ "$output" == *"會公開"*"tester <t@example.com>"* ]]
  rm -rf "$TMPDIR"/pai-contribute-*
  GIT_COMMITTER_NAME=other GIT_COMMITTER_EMAIL=o@example.com contribute code perf
  [[ "$output" == *"tester <t@example.com>"*"other <o@example.com>"* ]]
}

@test "r1 M3 沒設定 email → exit 1；不拿帳號與主機名湊一個出來公開" {
  export GIT_CONFIG_GLOBAL="$HOME/gitconfig"
  printf '[user]\n\tname = tester\n' > "$GIT_CONFIG_GLOBAL"
  contribute code perf
  [ "$status" -eq 1 ]
  [[ "$output" == *"user.useConfigOnly"* || "$output" == *"auto-detection is disabled"* ]]
  nothing_left
}

@test "r1 判定 本機 needsSrt=1、上游同 key 同 focus 但沒標 → 不是「上游已經有」" {
  upstream_edit "printf 'mid,同一段,,\\n' >> $PACK"
  printf 'key,focus,needsSrt,override\nmid,同一段,1,\n' > "$MINE/code.csv"
  contribute code mid
  [ "$status" -eq 3 ]
}

@test "r1 判定 pack 已經取代了 built-in → 拿來比的是 pack 那一條，不是 built-in" {
  upstream_edit "printf 'security,pack 的版本,,true\\n' >> $PACK"
  printf 'key,focus,needsSrt,override\nsecurity,我的版本,,\n' > "$MINE/code.csv"
  contribute code security
  [ "$status" -eq 3 ]
  [[ "$output" == *"pack 的版本"* ]]
}

@test "r1 判定 上游的 validate.py 拿得到 --base（沒有它就不查有沒有 bump）" {
  upstream_edit 'printf "import sys\nsys.exit(0 if \"--base\" in sys.argv else \"no base\")\n" > plugins/pai-lenses/scripts/validate.py'
  contribute code perf
  [ "$status" -eq 0 ]
}

@test "r1 L8 只用環境變數給的 git 設定（作者、鏡像網址）照樣有效；PAI_HARNESS 不會讓它去問別份 harness" {
  export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_COUNT=3 PAI_HARNESS="$HOME/none.js"
  export GIT_CONFIG_KEY_0=user.name GIT_CONFIG_VALUE_0=envname GIT_CONFIG_KEY_1=user.email GIT_CONFIG_VALUE_1=env@example.com
  export GIT_CONFIG_KEY_2="url.$UP.insteadOf" GIT_CONFIG_VALUE_2=https://mirror.invalid/x.git
  export PAI_CONTRIB_UPSTREAM_URL=https://mirror.invalid/x.git
  contribute code perf
  [ "$status" -eq 0 ]
  [[ "$output" == *"envname <env@example.com>"* ]]
}

@test "r1 L1 使用者的 clone.defaultRemoteName 不影響：印出的 push 能用，已推過也查得到" {
  cp "$GIT_CONFIG_GLOBAL" "$HOME/gitconfig"
  export GIT_CONFIG_GLOBAL="$HOME/gitconfig"
  git config --global clone.defaultRemoteName upstream
  contribute code perf
  [ "$status" -eq 0 ]
  eval "$(printf '%s\n' "$output" | grep -E '^ +git -C .* push -u origin ')"
  rm -rf "$TMPDIR"/pai-contribute-*
  contribute code perf
  [ "$status" -eq 1 ]
  [[ "$output" == *"已經推過"* ]]
}

@test "r1 L1 使用者全域忽略 *.csv → 新的 profile CSV 照樣進得了 commit" {
  cp "$GIT_CONFIG_GLOBAL" "$HOME/gitconfig"
  export GIT_CONFIG_GLOBAL="$HOME/gitconfig"
  echo '*.csv' > "$HOME/ignore"
  git config --global core.excludesFile "$HOME/ignore"
  printf 'key,focus\nsrt,對逐字稿\n' > "$MINE/lecture.csv"
  contribute lecture srt
  [ "$status" -eq 0 ]
  git -C "$(clone)" show --stat --format= HEAD | grep -q lecture.csv
}

@test "r1 L1 使用者設了 core.autocrlf=true → 照常完成，寫進去的仍是 LF" {
  cp "$GIT_CONFIG_GLOBAL" "$HOME/gitconfig"
  export GIT_CONFIG_GLOBAL="$HOME/gitconfig"
  git config --global core.autocrlf true
  contribute code perf
  [ "$status" -eq 0 ]
  run grep -c $'\r' "$(clone)/$PACK"
  [ "$output" = 0 ]
}

@test "r1 L2 同樣幾條、key 的順序不同 → 同一個分支名" {
  printf 'cache,查快取\n' >> "$MINE/code.csv"
  contribute code perf cache
  first=$(git -C "$(clone)" branch --show-current)
  rm -rf "$TMPDIR"/pai-contribute-*
  contribute code cache perf
  [ "$status" -eq 0 ]
  [ "$(git -C "$(clone)" branch --show-current)" = "$first" ]
}

@test "r1 L3 一次送很多條 → 標題不超過 GitHub 的 256 字，寫明共幾條；全部的 key 在 PR 描述裡" {
  keys=$(for i in $(seq 10 21); do echo "a-rather-long-lens-key-for-the-title-$i"; done)
  { echo key,focus; for k in $keys; do echo "$k,查"; done; } > "$MINE/code.csv"
  contribute code $keys
  [ "$status" -eq 0 ]
  title=$(git -C "$(clone)" log -1 --format=%s)
  [ "$(printf %s "$title" | python3 -c 'import sys; print(len(sys.stdin.buffer.read().decode()) <= 256)')" = True ]
  [[ "$title" == *"title-10"*"等 12 條"*"0.2.0 → 0.3.0"* && "$output" == *"--title '$title'"* ]]
  [ "$(grep -c '^- 新增 ' "$TMPDIR"/pai-contribute-*/pr-body.md)" = 12 ]
}

@test "r1 L4 與 built-in 只差 needsSrt → exit 3 說出差在哪；取代後輸出與 PR 描述也說" {
  python3 - "${BATS_TEST_DIRNAME}/../references/builtin-lenses.csv" "$MINE/lecture.csv" > "$HOME/key" <<'PY'
import csv, sys
row = [r for r in csv.DictReader(open(sys.argv[1], encoding="utf-8", newline="")) if r["profile"] == "lecture" and r["needsSrt"] == "true"][0]
csv.writer(open(sys.argv[2], "w", encoding="utf-8", newline="")).writerows([["key", "focus"], [row["key"], row["focus"]]])
print(row["key"])
PY
  key=$(cat "$HOME/key")
  contribute lecture "$key"
  [ "$status" -eq 3 ]
  [[ "$output" == *"needsSrt"*"true"*"空白"* ]]
  contribute lecture "$key" --override-reason "$key=不需要逐字稿"
  [ "$status" -eq 0 ]
  [[ "$output" == *"needsSrt"*"true"*"空白"* ]]
  grep -q '取代.*needsSrt.*true.*空白' "$TMPDIR"/pai-contribute-*/pr-body.md
}

@test "r1 L5 exit 3 印出的 --override-reason 原樣貼進 shell 能跑；範例都用單引號包" {
  printf 'key,focus\nsecurity,我的版本\n' > "$MINE/code.csv"
  contribute code security
  [ "$status" -eq 3 ]
  hint=$(printf '%s\n' "$output" | grep -oE -- "--override-reason '[^']*'")
  eval "contribute code security $hint"
  [ "$status" -eq 0 ]
  run grep -nE -- '--override-reason (KEY|\{)' "$SKILL" "$BIN"
  [ "$status" -eq 1 ]
}

@test "r1 L6 focus 裡有看不見的字元（NUL、ESC、雙向控制、零寬、tag）→ exit 1 並指出是哪個；換行與 tab 不算" {
  for c in '\0' '\033' '\342\200\256' '\342\200\213' '\363\240\201\201'; do
    printf 'key,focus\nperf,"查'"$c"'效能"\n' > "$MINE/code.csv"
    contribute code perf
    [ "$status" -eq 1 ]
  done
  [[ "$output" == *"U+E0041"* ]]
  no_clone
  printf 'key,focus\nperf,"查\t效能\n第二行 👩‍💻"\n' > "$MINE/code.csv"
  contribute code perf
  [ "$status" -eq 0 ]
}

@test "focus 裡連著好幾個變體選擇符（能藏一整句話）、Hangul 空白 → exit 1；emoji 與異體字用的單一個照收" {
  for c in '😀\357\270\200\357\270\201\363\240\204\200' '\343\205\244\343\205\244' '\342\200\215\342\200\215'; do
    printf 'key,focus\nperf,"查'"$c"'效能"\n' > "$MINE/code.csv"
    contribute code perf
    [ "$status" -eq 1 ]
    [[ "$output" == *"看不見的字元"* ]]
  done
  no_clone
  # ❤️‍🔥 是 U+FE0F 接 ZWJ；葛󠄀 是漢字接一個 U+E0100
  printf 'key,focus\nperf,"查 \342\235\244\357\270\217\342\200\215\360\237\224\245 葛\363\240\204\200 效能"\n' > "$MINE/code.csv"
  contribute code perf
  [ "$status" -eq 0 ]
}

@test "r1 L7 沒選到的列引號寫錯 → 說出讀到第幾行，讓人知道不是選的那一列" {
  printf 'key,focus\nperf,查效能\nother,"a "b" c"\n' > "$MINE/code.csv"
  contribute code perf
  [ "$status" -eq 1 ]
  [[ "$output" == *"第 3 行"* ]]
  no_clone
}

@test "r1 I1 執行中收到 SIGTERM／SIGHUP → 臨時目錄也清掉" {
  mv "$SHIM/git" "$SHIM/git-real"
  printf '#!/bin/sh\ncase "$*" in *clone*) : > "%s/cloning"; exec sleep 30 ;; esac\nexec "%s/git-real" "$@"\n' "$HOME" "$SHIM" > "$SHIM/git"
  chmod +x "$SHIM/git"
  for sig in TERM:143 HUP:129; do
    rm -f "$HOME/cloning"
    PATH="$SHIM:$PATH" python3 "$BIN" code perf 3>&- & pid=$!
    for _ in $(seq 100); do [ -e "$HOME/cloning" ] && break; sleep 0.1; done
    kill -"${sig%:*}" "$pid"
    code=0; wait "$pid" || code=$?
    [ "$code" = "${sig#*:}" ]
    nothing_left
  done
}

@test "profile 名與 collector 用同一個字元集：底線、斜線、大寫 → exit 2，一個 git 指令都沒跑" {
  local want got p
  want=$(sed -n 's/^PROFILE_NAME = re.compile(r"\(.*\)")$/\1/p' "${BATS_TEST_DIRNAME}/../bin/pai-collect-lens-layers")
  got=$(sed -n 's/^PROFILE = re.compile(r"\([^"]*\)").*$/\1/p' "$BIN")
  [ -n "$want" ] && [ "$got" = "$want" ]
  for p in a_b ../x Code; do
    contribute "$p" perf
    [ "$status" -eq 2 ]
    [ ! -s "$CALLS" ]
  done
}
