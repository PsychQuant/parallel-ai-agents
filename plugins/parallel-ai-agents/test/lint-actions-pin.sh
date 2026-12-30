#!/usr/bin/env bash
# 機械護欄（#75）：`.github/workflows/` 底下**每一份** workflow 的**每一個** `uses:`，都必須符合下面這張封閉的表；
# 每一個 `actions/checkout` 另外必須在自己的 `with:` 裡寫 `persist-credentials: false`。
#
# 為什麼：#58 把三個 `actions/checkout` 釘到 commit SHA、關掉 persist-credentials，之後守著這件事的只有 workflow 裡
# 一段寫著「三個 job 都…」的註解。第四個 job 寫 `actions/checkout@v4`、不設 `persist-credentials: false`，CI 照樣全綠
# （`lint-ci-log-filter.sh` 只看 `run:` step），那句註解則安靜地變成假的。與 lint-bats／lint-changelog-counts 同形：
# 散文規則改成機器擋，`--selftest` 先證明每一條規則都真的會紅。
#
# 規則（封閉列舉；`--list-rules` 印的就是這一份，selftest 要求每一條都至少有一個 fixture 因它而紅）：
#   pin      遠端引用（`owner/repo[/path]@ref`，含 job 層的 reusable workflow）的 ref 必須是 40 字元小寫 hex 的 commit SHA。
#            tag 與 branch 可以被重新指向，會安靜換掉被執行的程式碼。
#   comment  釘了 SHA 的那一行，行尾必須緊跟 `# vX.Y.Z` 註解（三段數字）。人靠它知道釘的是哪一版，
#            Dependabot 的 github-actions 生態也認這個慣例、換版時會連同註解一起改。
#   persist  `actions/checkout`（owner/repo 不分大小寫）所在的 step 必須有 `with:` mapping，
#            裡面的 `persist-credentials` 必須是字面的 `false`（可帶引號；`${{ … }}` 運算式不算，lint 不求值）。
#   local    `./…` 的本地引用只接受 `./.github/workflows/<檔>.yml|.yaml`（本地 reusable workflow：那個檔就在本 lint
#            的掃描範圍內）。其他本地路徑（composite／JS action 的目錄）一律拒絕——**刻意的決定**：那個目錄裡的
#            `action.yml` 可以再寫 `uses:`，而本 lint 只掃 workflow、看不到它，放行就等於開一個不受檢查的入口。
#            本 repo 今天沒有本地 action；真的要加時，該做的是讓本 lint 也掃它，不是在這裡加例外。
#   docker   `docker://…` 必須以 digest 釘住（`@sha256:` 加 64 字元小寫 hex）。image tag 與 action tag 一樣可以被重新指向。
#            **刻意的決定**：不要求版本註解（image tag 沒有統一的版號形狀）。
#   shape    `uses` 的值不是「寫在同一行的純量字串」（空值、mapping、sequence、block scalar、跨行），
#            或同一個 mapping 裡 `uses`／`with`／`persist-credentials` 重複出現（哪一個生效要看解析器，不猜）。
#   PARSE    檔案不是 UTF-8、PyYAML 解析失敗、或用了 merge key（`<<:`）——一律紅，不猜。
#
# 怎麼讀 YAML：用 PyYAML 的 `yaml.compose()` 取節點樹（每個節點帶行列位置），**不自己寫 YAML 讀取器**。
# 同目錄的 `lint-ci-log-filter.sh` 是手寫的白名單讀取器，經過很多輪 verify、兩百多個 fixture 才守住 key 的各種寫法
# （引號 key、跳脫、flow mapping、block scalar 裡的假 key）；這裡把那一整類問題交給解析器，`"uses":`、
# `{uses: …}`、`? uses` 都是同一個節點。任何深度的 mapping 只要有 key 叫 `uses` 就檢查（不只 step 與 job 兩處）——
# 寧可對一個碰巧叫 `uses` 的無關 key 報紅，也不要漏看。
#
# 已知邊界（明寫）：
#   · PyYAML 不是 GitHub 的解析器（`oracle.py` 的 docstring 記了兩個實測差異）。PyYAML 拒絕的檔案這裡是紅的；
#     兩邊都接受而結構不同的檔案是本 lint 的盲區。
#   · 不驗「SHA 真的是註解寫的那一版」——那要連網。lint 只保證形狀；內容由 review 與 Dependabot 的 PR 負責。
#   · `persist` 只認 `actions/checkout` 這個名字；fork 或鏡像出來的 checkout 不在這條規則裡（仍受 `pin` 約束）。
#   · 只掃 `.github/workflows/`。`local` 規則就是為了讓這個邊界不變成漏洞。
#
# 依賴：PyYAML（`python3 -m pip install pyyaml`）。缺就 rc=2 fail-loud，不靜默跳過（與 oracle.py 同一個約定）。
# 用法：test/lint-actions-pin.sh [workflow.yml…]   預設 ../../.github/workflows/*.yml *.yaml；預設模式另外要求至少看到一個 `uses:`
#       test/lint-actions-pin.sh --selftest
#       test/lint-actions-pin.sh --list-rules
# 退出碼：0 全部符合；1 有違規（每個違規一行 `<檔>:<行>: RULE[<id>]: …` 或 `<檔>:<行>: PARSE: …`）；2 環境或用法問題。
set -euo pipefail
unset CDPATH   # 使用者匯出的 CDPATH 會讓下一行的相對路徑 cd 到別的目錄
cd "$(dirname "$0")/.."

if ! python3 -c 'import yaml' 2>/dev/null; then
  echo "lint-actions-pin: 需要 PyYAML（python3 -m pip install pyyaml）—— 沒有它這條 lint 沒有跑，不是通過" >&2
  exit 2
fi

if [ "${1:-}" = "--selftest" ]; then
  # 每個 fixture 自己宣告結果，selftest 逐一比對**紅的理由**，不只比對有沒有紅：
  #   `# EXPECT: pass uses=N checkout=M` 必須 rc=0，而且 lint 自己數到的 `uses:` 恰好 N 個、其中 checkout 恰好 M 個
  #                                      （看到 0 個而通過不算通過）
  #   `# EXPECT: red <tag> [<tag>…]`     必須 rc=1，而且違規行的 tag 多重集合恰好等於宣告（多一條、少一條、換一條都算失敗）
  shopt -s nullglob
  fail=0; n_pass=0; n_red=0; seen_tags=""
  for f in test/fixtures/actions-pin-*.yml; do
    want=$(sed -n 's/^# EXPECT: //p' "$f" | head -1)
    if [ -z "${want}" ]; then
      echo "lint-actions-pin selftest FAILED: ${f} 沒有 EXPECT 宣告（pass uses=N checkout=M／red <tag>…）" >&2
      fail=1; continue
    fi
    rc=0; out=$(bash test/lint-actions-pin.sh "$f" 2>&1) || rc=$?
    case "${want}" in
      "pass uses="*)
        n="${want#pass uses=}"; n="${n% checkout=*}"; m="${want#* checkout=}"
        if [ "${rc}" -ne 0 ]; then
          echo "lint-actions-pin selftest FAILED: ${f} 宣告 pass，實測 rc=${rc}" >&2
          printf '%s\n' "${out}" | head -3 >&2; fail=1; continue
        fi
        case "${out}" in
          *"lint-actions-pin ok: ${n} 個 uses（其中 ${m} 個 actions/checkout）"*) n_pass=$((n_pass+1)) ;;
          *) echo "lint-actions-pin selftest FAILED: ${f} 宣告 uses=${n} checkout=${m}，lint 說的是：${out}" >&2; fail=1 ;;
        esac ;;
      "red "*)
        if [ "${rc}" -ne 1 ]; then
          echo "lint-actions-pin selftest FAILED: ${f} 宣告 red，實測 rc=${rc}（壞 fixture 被接受，或 lint 自己壞了）" >&2
          printf '%s\n' "${out}" | head -3 >&2; fail=1; continue
        fi
        got=$(printf '%s\n' "${out}" | sed -nE 's/^[^:]*:[0-9]+: (RULE\[[a-z]+\]|PARSE|VACUOUS): .*$/\1/p' | sort | tr '\n' ' ')
        exp=$(printf '%s\n' "${want#red }" | tr ' ' '\n' | sort | tr '\n' ' ')
        if [ "${got}" != "${exp}" ]; then
          echo "lint-actions-pin selftest FAILED: ${f} 宣告因 [ ${exp}] 而紅，實測是 [ ${got}]——紅的理由不對" >&2
          printf '%s\n' "${out}" | head -3 >&2; fail=1; continue
        fi
        n_red=$((n_red+1)); seen_tags="${seen_tags} ${got}" ;;
      *)
        echo "lint-actions-pin selftest FAILED: ${f} 的 EXPECT 不是 pass uses=N checkout=M／red <tag>…：${want}" >&2; fail=1 ;;
    esac
  done
  # 每一條規則都要有人看過它變紅：規則清單由 lint 自己印（`--list-rules`），不在這裡另抄一份。
  # 逐行讀、不做 word splitting：`RULE[pin]` 本身是一個 glob 樣式，寫成 `for tag in $(…)` 時在上面的 nullglob 之下
  # 會被展開成「沒有東西」，於是只剩 `PARSE` 一條被檢查、其餘六條靜默略過（這支 lint 的第一版就是這樣寫的）。
  n_rules=0
  while IFS= read -r tag; do
    n_rules=$((n_rules+1))
    case " ${seen_tags} " in
      *" ${tag} "*) : ;;
      *) echo "lint-actions-pin selftest FAILED: 沒有任何 fixture 因 ${tag} 而紅——這條規則沒有人看過它變紅" >&2; fail=1 ;;
    esac
  done < <(bash test/lint-actions-pin.sh --list-rules)
  if [ "${n_rules}" -ne 7 ]; then
    echo "lint-actions-pin selftest FAILED: --list-rules 印出 ${n_rules} 條，預期恰好 7（六條 RULE 加 PARSE）——上面的涵蓋檢查少看了幾條" >&2; fail=1
  fi
  # 預設模式的 vacuity 守衛（`--require-uses`）三面都驗：
  #   沒有 uses 的檔 → 紅，理由是 VACUOUS；有 uses 的好檔 → 照常通過（守衛不是「永遠紅」）；
  #   解析失敗的檔 → 只報 PARSE，不再疊一條 VACUOUS（「看不懂」與「沒看到」是兩件事，後者在這裡是假診斷）。
  rc=0; out=$(bash test/lint-actions-pin.sh --require-uses test/fixtures/actions-pin-good-no-uses.yml 2>&1) || rc=$?
  case "${rc}:${out}" in
    1:*": VACUOUS: "*) : ;;
    *) echo "lint-actions-pin selftest FAILED: --require-uses 對沒有 uses 的檔應以 VACUOUS 紅，實測 rc=${rc}：${out}" >&2; fail=1 ;;
  esac
  if ! bash test/lint-actions-pin.sh --require-uses test/fixtures/actions-pin-good-checkout-three-jobs.yml >/dev/null 2>&1; then
    echo "lint-actions-pin selftest FAILED: --require-uses 對有 uses 的好檔應通過" >&2; fail=1
  fi
  rc=0; out=$(bash test/lint-actions-pin.sh --require-uses test/fixtures/actions-pin-bad-yaml-syntax.yml 2>&1) || rc=$?
  case "${rc}:${out}" in
    1:*VACUOUS*) echo "lint-actions-pin selftest FAILED: 解析失敗的檔不該再報 VACUOUS：${out}" >&2; fail=1 ;;
    1:*": PARSE: "*) : ;;
    *) echo "lint-actions-pin selftest FAILED: --require-uses 對解析失敗的檔應以 PARSE 紅，實測 rc=${rc}：${out}" >&2; fail=1 ;;
  esac
  # 預設清單：在暫存的小 repo 裡用預設模式跑。清單少列一種檔名、或忘了帶 `--require-uses` 時，上面的檢查全都還是綠的。
  mini=$(mktemp -d); mkdir -p "${mini}/.github/workflows" "${mini}/plugins/x/test"
  cp test/lint-actions-pin.sh "${mini}/plugins/x/test/"
  for f in a.yml b.yaml .c.yml .yml; do
    printf 'on: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n' > "${mini}/.github/workflows/${f}"
  done
  rc=0; out=$(bash "${mini}/plugins/x/test/lint-actions-pin.sh" 2>&1) || rc=$?
  for f in a.yml b.yaml .c.yml .yml; do
    case "${rc}:${out}" in
      1:*"/workflows/${f}:6: RULE[pin]"*) : ;;
      *) echo "lint-actions-pin selftest FAILED: 預設模式沒有掃到 .github/workflows/${f}（rc=${rc}）" >&2; fail=1 ;;
    esac
    printf 'on: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo hi\n' > "${mini}/.github/workflows/${f}"
  done
  rc=0; out=$(bash "${mini}/plugins/x/test/lint-actions-pin.sh" 2>&1) || rc=$?
  case "${rc}:${out}" in
    1:*": VACUOUS: "*) : ;;
    *) echo "lint-actions-pin selftest FAILED: 預設模式一個 uses 都沒看到時應以 VACUOUS 紅，實測 rc=${rc}：${out}" >&2; fail=1 ;;
  esac
  rm -rf "${mini}"
  # 指定的檔不存在 → rc=2，不得落回預設清單（「我驗過那個檔了」其實驗的是別的檔）。
  rc=0; bash test/lint-actions-pin.sh test/fixtures/actions-pin-no-such-file.yml >/dev/null 2>&1 || rc=$?
  if [ "${rc}" -ne 2 ]; then
    echo "lint-actions-pin selftest FAILED: 指定不存在的檔應 rc=2，實測 rc=${rc}" >&2; fail=1
  fi
  # 數量寫成**等於**（lint-ci-log-filter 的 R24 教訓：寫 `>=` 時刪掉一個 fixture 仍然綠）。加減 fixture 請同步改這兩個數字。
  if [ "${n_pass}" -ne 11 ]; then
    echo "lint-actions-pin selftest FAILED: 正向 fixture 通過 ${n_pass} 個，預期恰好 11" >&2; fail=1
  fi
  if [ "${n_red}" -ne 44 ]; then
    echo "lint-actions-pin selftest FAILED: 負向 fixture 紅得對的有 ${n_red} 個，預期恰好 44" >&2; fail=1
  fi
  if [ "${fail}" -ne 0 ]; then exit 1; fi
  echo "lint-actions-pin selftest ok: ${n_pass} 個正向通過（uses 數相符）、${n_red} 個負向各自因宣告的規則而紅、每條規則都有 fixture"
  exit 0
fi

flags=(); args=()
for a in "$@"; do
  case "$a" in
    --list-rules|--require-uses) flags+=("$a") ;;
    --*) echo "lint-actions-pin: 不認得的選項 ${a}" >&2; exit 2 ;;
    *) args+=("$a") ;;
  esac
done
set -- "${args[@]+"${args[@]}"}"
if [ $# -gt 0 ]; then
  files=("$@")
  # 明確給定的檔案不得靜默換掉或略過。
  missing=(); for f in "${files[@]}"; do [ -f "$f" ] || missing+=("$f"); done
  if [ ${#missing[@]} -gt 0 ]; then
    echo "lint-actions-pin: 指定的檔案不存在：${missing[*]}（cwd=${PWD}）—— 不會改去檢查別的檔" >&2
    exit 2
  fi
else
  # GitHub 兩種副檔名都執行，點開頭的檔名也執行（有人用它把 reusable workflow 從畫面上藏起來），所以要 dotglob。
  # 預設模式看的是真的 workflow，所以加上 vacuity 守衛。
  shopt -s nullglob dotglob
  files=(../../.github/workflows/*.yml ../../.github/workflows/*.yaml)
  shopt -u nullglob dotglob
  flags+=(--require-uses)
  case " ${flags[*]} " in
    *" --list-rules "*) : ;;
    *)
      if [ ${#files[@]} -eq 0 ]; then
        echo "lint-actions-pin: 找不到 ../../.github/workflows/*.yml（非 monorepo 佈局？）—— 這條 lint 本次無法跑" >&2
        exit 2
      fi ;;
  esac
fi

python3 - "${flags[@]+"${flags[@]}"}" "${files[@]+"${files[@]}"}" <<'PY'
import re
import sys

import yaml

# 規則 id 的封閉清單（`--list-rules`）。加一條規則 = 加一個 id + 至少一個因它而紅的 fixture，selftest 會檢查後者。
RULES = ("pin", "comment", "persist", "local", "docker", "shape")

SHA_RE = re.compile(r"[0-9a-f]{40}")
# owner/repo[/path][@ref]。owner、repo 的字元集照 GitHub 的命名規則；ref 先整段取下來，另外判是不是 SHA，
# 這樣「沒釘」與「看不懂」是兩種訊息。
REMOTE_RE = re.compile(r"([A-Za-z0-9][A-Za-z0-9-]*)/([A-Za-z0-9._-]+)((?:/[^@\s]+)?)(?:@(\S+))?")
LOCAL_WORKFLOW_RE = re.compile(r"\./\.github/workflows/[^/@\s]+\.ya?ml")
DOCKER_DIGEST_RE = re.compile(r"docker://[^@\s]+@sha256:[0-9a-f]{64}")
# 行尾註解：值之後只能是空白 + `# vX.Y.Z`，版號後面要嘛結束、要嘛空白之後才是別的說明。
VERSION_COMMENT_RE = re.compile(r"\s+#\s*v[0-9]+\.[0-9]+\.[0-9]+(\s.*)?")
MERGE_TAG = "tag:yaml.org,2002:merge"

args = sys.argv[1:]
if "--list-rules" in args:
    print("\n".join(f"RULE[{r}]" for r in RULES) + "\nPARSE")
    sys.exit(0)
require_uses = "--require-uses" in args
files = [a for a in args if not a.startswith("--")]

errors = []
n_uses = n_checkout = 0


def scalar(node, value):
    """node 是純量，而且**解碼後**的值等於 value（`"uses"`、`'uses'`、`"\\x75ses"` 都等於 `uses`）。"""
    return isinstance(node, yaml.ScalarNode) and node.value == value


def values_of(mapping, key):
    return [v for k, v in mapping.value if scalar(k, key)]


def check_uses(path, lines, node):
    """一個 `uses:` 的值。回傳它是不是 `actions/checkout`（呼叫端據此決定要不要查 `with:`）。"""
    line = node.start_mark.line + 1

    def err(rule, msg):
        errors.append(f"{path}:{line}: RULE[{rule}]: {msg}")

    if not isinstance(node, yaml.ScalarNode):
        err("shape", "`uses` 的值不是純量字串（是 mapping 或 sequence）")
        return False
    if node.start_mark.line != node.end_mark.line:      # block scalar 與跨行的引號純量都落在這裡
        err("shape", "`uses` 的值要寫在同一行（不接受 block scalar 或跨行純量）——行尾的版本註解才對得上")
        return False
    ref = node.value
    if ref == "":
        err("shape", "`uses` 的值是空的")
        return False
    if ref.startswith("./"):
        if not LOCAL_WORKFLOW_RE.fullmatch(ref):
            err("local", f"本地引用 `{ref}` 不是 `./.github/workflows/<檔>.yml`（本地 reusable workflow，這條 lint 會掃到的檔）——"
                         "本地 action 的 action.yml 可以再寫 `uses:`，而這條 lint 只掃 workflow、看不到。要用本地 action，先讓這條 lint 也掃它")
        return False
    if ref.startswith("docker://"):
        if not DOCKER_DIGEST_RE.fullmatch(ref):
            err("docker", f"`{ref}` 沒有以 digest 釘住——寫成 `docker://<image>@sha256:<64 字元 hex>`（image tag 可以被重新指向）")
        return False
    m = REMOTE_RE.fullmatch(ref)
    if not m:
        err("pin", f"`{ref}` 不是認得的引用形式（`owner/repo[/path]@<40 字元 commit SHA>`、"
                   "`./.github/workflows/<檔>.yml`、`docker://<image>@sha256:<digest>`）")
        return False
    owner, repo, _subpath, gitref = m.groups()
    is_checkout = (owner.lower(), repo.lower()) == ("actions", "checkout")
    if gitref is None:
        err("pin", f"`{ref}` 沒有 `@ref`——必須釘到 40 字元的 commit SHA")
    elif not SHA_RE.fullmatch(gitref):
        err("pin", f"`{ref}` 的 ref `{gitref}` 不是 40 字元小寫 hex 的 commit SHA——tag 與 branch 可以被重新指向，"
                   "會安靜換掉被執行的程式碼。寫成 `@<commit SHA> # vX.Y.Z`")
    else:
        # 註解不在節點樹裡：從值的結尾位置往後讀同一行的原文。flow 寫法（`{uses: …, with: …}`）值後面接的是 `,`，
        # 不會符合——那種寫法沒有地方放「緊跟在後」的註解，所以一樣是紅的。
        rest = lines[node.end_mark.line][node.end_mark.column:] if node.end_mark.line < len(lines) else ""
        if not VERSION_COMMENT_RE.fullmatch(rest):
            err("comment", f"`{ref}` 釘了 SHA，但同一行後面沒有緊跟 `# vX.Y.Z` 註解（實際是 `{rest.strip()}`）——"
                           "人與 Dependabot 都靠它知道釘的是哪一版")
    return is_checkout


def check_persist(path, mapping, uses_node):
    line = uses_node.start_mark.line + 1

    def err(rule, msg):
        errors.append(f"{path}:{line}: RULE[{rule}]: {msg}")

    withs = values_of(mapping, "with")
    if not withs:
        err("persist", "`actions/checkout` 沒有 `with:`——必須寫 `persist-credentials: false`"
                       "（預設 true 會把 GITHUB_TOKEN 留在 .git/config，之後每個 step 都讀得到）")
        return
    if len(withs) > 1:
        err("shape", "同一個 step 有兩個 `with:`——哪一個生效要看解析器，不猜")
        return
    w = withs[0]
    if not isinstance(w, yaml.MappingNode):
        err("persist", "`actions/checkout` 的 `with:` 不是 mapping——必須寫 `persist-credentials: false`")
        return
    pcs = values_of(w, "persist-credentials")
    if not pcs:
        err("persist", "`actions/checkout` 的 `with:` 裡沒有 `persist-credentials: false`")
        return
    if len(pcs) > 1:
        err("shape", "`with:` 裡 `persist-credentials` 出現兩次——哪一個生效要看解析器，不猜")
        return
    pc = pcs[0]
    if not scalar(pc, "false"):
        shown = f"`{pc.value}`" if isinstance(pc, yaml.ScalarNode) else "一個 mapping 或 sequence"
        err("persist", f"`persist-credentials` 必須是字面的 `false`，實際是 {shown}（運算式不算：lint 不求值）")


def walk(path, lines, node, seen):
    """走過整棵節點樹。alias 指回同一個節點物件，用 id 去重（也擋住自我參照的 anchor）。"""
    global n_uses, n_checkout
    if id(node) in seen:
        return
    seen.add(id(node))
    if isinstance(node, yaml.MappingNode):
        for k, _v in node.value:
            if k.tag == MERGE_TAG:
                errors.append(f"{path}:{k.start_mark.line + 1}: PARSE: merge key（`<<:`）——合併後的 step 長什麼樣要看解析器"
                              "（GitHub 不支援 merge key），這條 lint 不猜；請把 key 直接寫出來")
        uses = values_of(node, "uses")
        if len(uses) > 1:
            errors.append(f"{path}:{uses[1].start_mark.line + 1}: RULE[shape]: 同一個 mapping 有兩個 `uses:`——"
                          "哪一個生效要看解析器，不猜")
        checkout = None
        for u in uses:
            n_uses += 1
            if check_uses(path, lines, u):
                checkout = u
        if checkout is not None:
            n_checkout += 1
            check_persist(path, node, checkout)
        for k, v in node.value:
            walk(path, lines, k, seen)
            walk(path, lines, v, seen)
    elif isinstance(node, yaml.SequenceNode):
        for item in node.value:
            walk(path, lines, item, seen)


for path in files:
    try:
        with open(path, encoding="utf-8", newline="") as fh:
            text = fh.read()
    except UnicodeDecodeError as e:
        errors.append(f"{path}:1: PARSE: 不是 UTF-8（{e.reason}）")
        continue
    # PyYAML 的行號以 \n、\r\n、\r、U+0085、U+2028、U+2029 斷行；用同一套規則切原文，行號才對得上。
    lines = re.split(r"\r\n|[\n\r\x85  ]", text)
    try:
        docs = list(yaml.compose_all(text, Loader=yaml.SafeLoader))
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        where = mark.line + 1 if mark is not None else 1
        problem = getattr(e, "problem", None) or type(e).__name__
        errors.append(f"{path}:{where}: PARSE: PyYAML 解析失敗（{problem}）——看不懂的檔案不算通過")
        continue
    for doc in docs:
        if doc is not None:
            walk(path, lines, doc, set())

if require_uses and not errors and n_uses == 0:
    errors.append(f"{files[0] if files else '(no files)'}:1: VACUOUS: {len(files)} 份 workflow 裡一個 `uses:` 都沒看到——"
                  "真的 workflow 至少要 checkout；看到 0 個比較可能是這條 lint 壞了，不當成通過")

if errors:
    print("\n".join(errors), file=sys.stderr)
    print(f"lint-actions-pin: {len(errors)} 個違規（{len(files)} 份 workflow）", file=sys.stderr)
    sys.exit(1)
# 看到 0 個時不說「全部符合」——沒有東西可檢查不是一句肯定句。
verdict = ("全部釘在 commit SHA／digest 並帶版本註解，checkout 全部 persist-credentials: false" if n_uses
           else "沒有東西可檢查")
print(f"lint-actions-pin ok: {n_uses} 個 uses（其中 {n_checkout} 個 actions/checkout）於 {len(files)} 份 workflow，{verdict}")
PY
