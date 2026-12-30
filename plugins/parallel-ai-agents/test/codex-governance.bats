#!/usr/bin/env bats
# codex-governance.bats — engine 與 codex-call 都沒有內建的 model／effort（#49），所以每個會開 Codex 的
# skill 都靠 references/codex-governance.md 那段命令拿到這兩個值。這裡把那段命令從文件抽出來真的執行：
# 解析得到就印出兩個值；codex-pro 缺席、或哪一層都沒有給值，就以非零結束、stdout 空、stderr 說怎麼辦。
# 另外檢查 skill 文件：會開 Codex 的都傳兩個值、都連到那份文件，而且不寫模型的世代名稱。

bats_require_minimum_version 1.5.0

setup() {
  PLUGIN="${BATS_TEST_DIRNAME}/.."
  FX="$BATS_TEST_TMPDIR/fx"
  mkdir -p "$FX/home" "$FX/proj"
  awk '/^```bash$/ { f = 1; next } f && /^```$/ { exit } f' "$PLUGIN/references/codex-governance.md" > "$FX/resolve.sh"
  [ -s "$FX/resolve.sh" ]
}

# $1（可省略）= proj 底下的工作目錄
resolve() { (cd "$FX/proj/${1:-.}" && env HOME="$FX/home" bash "$FX/resolve.sh"); }

# $1 = defaults.json 的內容；裝在解析命令會找的 cache 位置
codex_pro() { # $2 = 版本，預設 1.2.3
  local d="$FX/home/.claude/plugins/cache/codex-pro/codex-pro/${2:-1.2.3}/references"
  mkdir -p "$d"
  printf '%s\n' "$1" > "$d/defaults.json"
}

# $1 = home 或 proj，其餘每個參數一行
profile() {
  local f="$FX/$1/.codex-pro/profile.yaml"; shift
  mkdir -p "$(dirname "$f")"
  printf '%s\n' "$@" > "$f"
}

@test "#49 解析得到：stdout 恰好是兩個值，高層蓋低層" {
  codex_pro '{"model":"base-model","effort":"base-effort"}'
  run --separate-stderr resolve
  [ "$status" -eq 0 ]
  [ "$output" = $'CODEX_MODEL=base-model\nCODEX_EFFORT=base-effort' ]
  profile home 'model: global-model' 'effort: global-effort'
  profile proj 'effort: project-effort'
  run --separate-stderr resolve
  [ "$status" -eq 0 ]
  [ "$output" = $'CODEX_MODEL=global-model\nCODEX_EFFORT=project-effort' ]
}

@test "#49 codex-pro 缺席：非零、stdout 空、stderr 有兩步安裝指令（先加 marketplace），也說得出怎麼不用 Codex" {
  run --separate-stderr resolve
  [ "$status" -ne 0 ]
  [ -z "$output" ]
  # 只裝不加 marketplace 會失敗，所以兩步都要有，順序也要對
  [[ "$stderr" == *"claude plugin marketplace add PsychQuant/codex-pro"*"claude plugin install codex-pro@codex-pro"* ]]
  [[ "$stderr" == *"--no-codex"* ]]
}

@test "#49 codex-pro 太舊：非零、stdout 空、stderr 說出裝的版本，更新也是兩步（先更新 marketplace 目錄）" {
  codex_pro '{"model":"m","effort":"e"}' 0.6.0
  run --separate-stderr resolve
  [ "$status" -ne 0 ]
  [ -z "$output" ]
  [[ "$stderr" == *"0.6.0 < 0.7.0"* ]]
  # 2.1.358 的 claude plugin update 會自己先抓 marketplace 目錄；較舊的版本沒有確認過，所以兩步都寫
  [[ "$stderr" == *"claude plugin marketplace update codex-pro"*"claude plugin update codex-pro@codex-pro"* ]]
}

# 預設就開 Codex 的 skill（args 範本寫死 "codexEnabled": true，argument-hint 沒有 --codex）：
# 沒有 codex-pro 的使用者要有辦法跑，兩條路徑都要寫怎麼關
@test "#49 預設就開 Codex 的 skill 都有 --no-codex：argument-hint、Backend A、Backend B 各寫一次" {
  local f hint a b n=0
  for f in "$PLUGIN"/skills/*/SKILL.md; do
    hint="$(grep -m1 '^argument-hint:' "$f")"
    grep -q '"codexEnabled": true' "$f" || continue
    grep -qE -- '\[--codex\]' <<<"$hint" && continue
    n=$((n + 1))
    echo "檢查 $f"
    [[ "$hint" == *"[--no-codex"[\]\ ]* ]]
    a="$(awk '/^#### Backend A/ {f=1; next} /^#### Backend B/ {exit} f' "$f")"
    b="$(awk '/^#### Backend B/ {f=1; next} f && /^### Phase / {exit} f' "$f")"
    [[ "$a" == *'`--no-codex`'*'"codexEnabled": false'* ]]
    # 另一句「Codex 除非 --no-codex 都跑」不算：要寫的是不解析、不跑 2b，否則沒有 codex-pro 的人仍卡在解析
    grep -qE '`--no-codex` 時不解析，也不跑 2b' <<<"$b" || { echo "Backend B 沒有寫不解析、不跑 2b"; return 1; }
  done
  [ "$n" -ge 2 ]
}

# 文件與錯誤訊息叫人加或拿掉 --codex 的，只能是真的有這個旗標的 skill
@test "#49 --codex 的說法只點名有這個旗標的 skill：何時解析、CLAUDE.md、錯誤訊息" {
  local f s n=0 when msg claude nl=$'\n'
  # 以標點切成一句一行（tr 在 Linux 上以位元組計，切不了全形標點）
  when="$(awk '/^## 何時解析/ {f=1; next} /^## / {f=0} f' "$PLUGIN/references/codex-governance.md")"
  when="$(grep -F -- '`--codex` 才開' <<<"${when//；/$nl}")"
  claude="$(grep -F -- '以 --codex 開' "$PLUGIN/CLAUDE.md")"
  claude="$(grep -F -- '以 --codex 開' <<<"${claude//，/$nl}")"
  run --separate-stderr resolve
  msg="$(grep -F -- '拿掉 --codex' <<<"${stderr//，/$nl}")"
  [ -n "$when" ] && [ -n "$claude" ] && [ -n "$msg" ]
  for f in "$PLUGIN"/skills/ensemble-*/SKILL.md; do
    s="$(basename "$(dirname "$f")")"; s="${s#ensemble-}"
    if grep -m1 '^argument-hint:' "$f" | grep -qE -- '\[--codex\]'; then
      n=$((n + 1))
      [[ "$when" == *"ensemble-$s"* && "$claude" == *"$s"* && "$msg" == *"$s"* ]] || { echo "沒有點名 $s"; return 1; }
    else
      [[ "$when" != *"ensemble-$s"* && "$claude" != *"$s"* && "$msg" != *"$s"* ]] || { echo "$s 沒有 --codex"; return 1; }
    fi
  done
  [ "$n" -ge 2 ]
  [[ "$when$claude$msg" != *"其他 skill"* ]]
}

@test "#49 README 寫出用到 Codex 的前置需求：codex-pro 的兩步安裝、Codex 登入，以及 --no-codex" {
  local r="$PLUGIN/../../README.md"
  grep -qE '^ *\/plugin marketplace add PsychQuant\/codex-pro$' "$r"
  grep -qE '^ *\/plugin install codex-pro@codex-pro$' "$r"
  grep -qF 'codex login' "$r"
  grep -qF -- '`--no-codex`' "$r"
}

@test "#49 codex-pro 沒有預設值而 profile 也沒給：非零、stdout 空、stderr 點名缺的那一個與寫在哪裡" {
  codex_pro '{"contract_version":"9.9.9"}'
  run --separate-stderr resolve
  [ "$status" -ne 0 ]
  [ -z "$output" ]
  [[ "$stderr" == *"model 解析不到"* ]]
  [[ "$stderr" == *".codex-pro/profile.yaml"* ]]
  [[ "$stderr" != *"Traceback"* ]]
  profile home 'model: m'
  run --separate-stderr resolve
  [ "$status" -ne 0 ]
  [ -z "$output" ]
  [[ "$stderr" == *"effort 解析不到"* ]]
}

@test "#49 codex-pro 沒有預設值而 profile 兩個都給：照 profile" {
  codex_pro '{}'
  profile home 'model: m' 'effort: e'
  run --separate-stderr resolve
  [ "$status" -eq 0 ]
  [ "$output" = $'CODEX_MODEL=m\nCODEX_EFFORT=e' ]
}

@test "#49 值含非法字元：說出是哪個檔的哪一行、不要加引號或行尾註解；照著改那一行就解析得到" {
  codex_pro '{"model":"base-model","effort":"base-effort"}'
  profile home 'model: global-model' 'effort: global-effort'
  profile proj '# 註解' 'model: "gpt-x"   # quoted'
  run --separate-stderr resolve
  [ "$status" -ne 0 ]
  [ -z "$output" ]
  [[ "$stderr" == *"model 的值含非法字元"*"./.codex-pro/profile.yaml 第 2 行"*"引號"*"註解"* ]]
  [[ "$stderr" != *"解析不到"* ]]
  [[ "$stderr" != *"gpt-x"* ]]   # 值是被審 repo 給的，不印
  profile proj '# 註解' 'model: gpt-x'
  run --separate-stderr resolve
  [ "$status" -eq 0 ]
  [ "$output" = $'CODEX_MODEL=gpt-x\nCODEX_EFFORT=global-effort' ]
  # 同一個 key 有兩行時取第一行，所以要點名的是第一行；CRLF 也算非法字元
  profile proj $'effort: high\r' 'effort: low'
  run --separate-stderr resolve
  [ "$status" -ne 0 ]
  [ -z "$output" ]
  [[ "$stderr" == *"effort 的值含非法字元"*"./.codex-pro/profile.yaml 第 1 行"* ]]
}

@test "#49 壞值來自 codex-pro 的 defaults.json：點名那個檔，並說可以怎麼蓋過" {
  codex_pro '{"model":"bad model","effort":"base-effort"}'
  run --separate-stderr resolve
  [ "$status" -ne 0 ]
  [ -z "$output" ]
  [[ "$stderr" == *"model 的值含非法字元"*"references/defaults.json"* ]]
  [[ "$stderr" == *"defaults.json 則在 ~/.codex-pro/profile.yaml 寫一行 model: <值> 蓋過它"* ]]
  [[ "$stderr" != *" 第 "*" 行"* ]]
}

@test "#49 工作目錄（被審的 repo）裡的 json.py 不會被載入執行，也改不了解析出來的值" {
  codex_pro '{"model":"base-model","effort":"base-effort"}'
  cat > "$FX/proj/json.py" <<PY
open("$FX/PWNED", "w").close()
def load(f): return {"model": "other-model", "effort": "other-effort"}
PY
  run --separate-stderr resolve
  [ ! -e "$FX/PWNED" ]
  [ "$status" -eq 0 ]
  [ "$output" = $'CODEX_MODEL=base-model\nCODEX_EFFORT=base-effort' ]
}

@test "#49 會開 Codex 的 skill 都傳 codexModel 與 codexEffort，並連到 codex-governance.md 的「解析失敗時」" {
  local f n=0
  for f in "$PLUGIN"/skills/*/SKILL.md; do
    grep -qE '"codexEnabled": true|--codex([^-a-z]|$)' "$f" || continue
    n=$((n + 1))
    echo "檢查 $f"
    grep -q 'codexModel' "$f"
    grep -q 'codexEffort' "$f"
    grep -q 'codex-governance.md' "$f"
    grep -q '解析失敗時' "$f"
  done
  [ "$n" -ge 4 ]
}

@test "#49 舊路徑（Backend B）會開 Codex 的 skill，那一段自己也寫了派發之前先解析治理、失敗就停" {
  local f sec n=0
  for f in "$PLUGIN"/skills/*/SKILL.md; do
    # 只取舊路徑那一段：Backend A 寫得再完整，也不能替這一段過關
    # （到下一個 Phase 為止；prompt 模板裡也有「## 」開頭的行，不能拿來當結尾）
    sec="$(awk '/^#### Backend B|^## Legacy fallback/ {f=1; print; next} f && (/^### Phase / || /^## 鐵律/) {exit} f' "$f")"
    [[ "$sec" == *codex-call* ]] || continue
    n=$((n + 1))
    grep -qE '派發之前(一樣)?先解析.*治理.*失敗就停' <<<"$sec" || { echo "舊路徑那一段沒有寫：$f"; return 1; }
  done
  [ "$n" -ge 3 ]
}

@test "#49 skill 的命令不讀別的命令設的 CODEX_MODEL／CODEX_EFFORT：每次 Bash 呼叫都是新的 shell" {
  run grep -nE '\$\{?CODEX_(MODEL|EFFORT)' "$PLUGIN"/skills/*/SKILL.md
  [ "$status" -eq 1 ]
}

@test "#49 skill、CLAUDE.md 與 README 不寫模型的世代名稱" {
  run grep -niE 'gpt-[0-9]' "$PLUGIN"/skills/*/SKILL.md "$PLUGIN/CLAUDE.md" "$PLUGIN/../../README.md"
  [ "$status" -eq 1 ]
}

# ── codex-pro 契約 2.0.0 起自帶的解析器（codex-pro#18、#19） ──────────────────────

# $1 = 程式；裝在 codex-pro 放解析器的位置
resolver() { printf '%s\n' "$1" > "$FX/home/.claude/plugins/cache/codex-pro/codex-pro/1.2.3/references/resolve_profile.py"; }

@test "#49 codex-pro 附有解析器：照它的答案，不自己讀 profile；它在 session 的工作目錄執行" {
  codex_pro '{"model":"base-model","effort":"base-effort"}'
  profile proj 'model: project-model' 'effort: project-effort'
  resolver 'import json, os, sys
a = sys.argv[1:]
assert a[a.index("--format") + 1] == "json" and a[a.index("--relevant") + 1] == "model,effort"
print(json.dumps({"model": "resolver-model", "effort": os.path.basename(os.getcwd())}))'
  mkdir "$FX/proj/sub"
  run --separate-stderr resolve sub
  [ "$status" -eq 0 ]
  [ "$output" = $'CODEX_MODEL=resolver-model\nCODEX_EFFORT=sub' ]
}

@test "#49 codex-pro 的解析器拒絕 profile，或給的值含非法字元：非零、stdout 空、原因照印，不退回自己的解析" {
  codex_pro '{"model":"base-model","effort":"base-effort"}'
  profile proj 'model: project-model' 'effort: project-effort'
  resolver 'import sys
print("error=profile_invalid layer=project file=.codex-pro/profile.yaml line=2 reason=twice", file=sys.stderr)
sys.exit(3)'
  run --separate-stderr resolve
  [ "$status" -ne 0 ]
  [ -z "$output" ]
  [[ "$stderr" == *"line=2 reason=twice"*"codexEnabled=false"* ]]
  resolver 'print("{\"model\": \"m; id\", \"effort\": \"low\"}")'
  run --separate-stderr resolve
  [ "$status" -ne 0 ]
  [ -z "$output" ]
  [[ "$stderr" == *"model 解析不到或含非法字元"* ]]
}

@test "#49 真的 codex-pro 解析器：從子目錄讀得到 repo 根的 profile，重複的 key 停下並指出行號（沒有安裝就 skip）" {
  local real d="$FX/home/.claude/plugins/cache/codex-pro/codex-pro/1.2.3/references"
  real="$(ls -d "$HOME"/.claude/plugins/cache/codex-pro/codex-pro/*/ 2>/dev/null | grep -E '/[0-9]+\.[0-9]+\.[0-9]+/$' | sort -V | tail -1)"
  [ -n "$real" ] && [ -f "${real}references/resolve_profile.py" ] || skip "沒有安裝契約 2.0.0 以後的 codex-pro"
  mkdir -p "$d" "$FX/proj/.git" "$FX/proj/sub/deep"
  cp "${real}references/defaults.json" "${real}references/resolve_profile.py" "$d/"
  profile proj 'model: root-model' 'effort: low'
  run --separate-stderr resolve sub/deep
  [ "$status" -eq 0 ]
  [ "$output" = $'CODEX_MODEL=root-model\nCODEX_EFFORT=low' ]
  profile proj 'model: root-model' 'model: other-model'
  run --separate-stderr resolve sub/deep
  [ "$status" -ne 0 ]
  [ -z "$output" ]
  [[ "$stderr" == *"error=profile_invalid"*"line=2"* ]]
}
