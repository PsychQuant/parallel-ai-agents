#!/usr/bin/env bash
# 機械護欄（RC13，round 10）：CHANGELOG 裡任何「N 個 case（`grep -c "^@test" <file>`）」、「N 條（`grep -c …`）」、
# 「N 個（`grep -c …`）」的宣稱（三種形式見下方 CLAIM；另有第四種 LEN_CLAIM，資料結構長度宣稱），N 必須等於那條命令**此刻**的輸出。
#
# 為什麼：這個數字手打錯了五次（round 7：69 vs 76；round 9：76 vs 79）——而 round 8 起那一句
# 自己就宣稱「由 grep -c 產生、不手打」。散文規則寫了四次都沒用，所以跟 lint-bats 一樣改成機器擋：
# 宣稱裡附的命令就是判準，lint 只是真的去跑它。
#
# 用法：test/lint-changelog-counts.sh [file...]   預設 CHANGELOG.md
#       test/lint-changelog-counts.sh --selftest   對故意寫錯數字的 fixture 必須回非零
set -euo pipefail
unset CDPATH   # 使用者匯出的 CDPATH 會讓下一行的相對路徑 cd 到別的目錄
cd "$(dirname "$0")/.."

if [ "${1:-}" = "--selftest" ]; then
  if bash test/lint-changelog-counts.sh test/fixtures/changelog-count-bad.md >/dev/null 2>&1; then
    echo "lint-changelog-counts selftest FAILED: the fixture with a wrong count was accepted" >&2
    exit 1
  fi
  # R18：`../` 的跳過改成**封閉列舉**（只有 ../pai-lenses 與 ../../.github 兩個真實佈局錨點）。
  # 先前的規則是「錨點不存在就跳過」，於是打錯字的 `../pai-lensez` 與繞路的 `../bogus/../real`
  # 各自成為永久豁免——同一個後門的第三、四次。這兩條釘住新規則：未知錨點一律**拒絕**。
  for f in changelog-count-unknown-anchor changelog-count-unknown-anchor-deep; do
    if out=$(bash test/lint-changelog-counts.sh "test/fixtures/${f}.md" 2>&1); then
      echo "lint-changelog-counts selftest FAILED: ${f}.md 的錨點不在封閉列舉裡，必須拒絕而不是跳過" >&2
      exit 1
    fi
    # **紅得對不對也要驗**（R22 Codex #5）：這兩個 fixture 先前用「測試 130 條」當對照組，
    # 而正式測試數已增長，於是它們失敗的原因變成數字不符**而不是**未知錨點被拒——把後門
    # 重新引入，selftest 仍會報 ok。現在斷言訊息裡確實有錨點診斷。
    case "${out}" in
      *"不是已知的佈局錨點"*) : ;;
      *) echo "lint-changelog-counts selftest FAILED: ${f}.md 是因為別的原因紅的，不是未知錨點：" >&2
         printf '%s\n' "${out}" | head -2 >&2
         exit 1 ;;
    esac
  done
  # R15：sibling 目錄在、檔案不在 → 必須拒絕（不然 `../pai-lenses/no-such.py` 就是永久豁免）
  # R16 logic L-3：這條斷言只在 sibling 目錄真的存在（monorepo 佈局）時成立——非 monorepo 下第二條斷言的前提
  # 就是「沒有 sibling」，兩條不能同時要求；缺 sibling 時明說略過。
  # R17 logic L-5：這兩條**與佈局無關**（一個必拒、一個必收），所以放在 sibling 判斷之外。
  if bash test/lint-changelog-counts.sh test/fixtures/changelog-count-parent-file-missing.md >/dev/null 2>&1; then
    echo "lint-changelog-counts selftest FAILED: ../<missing file> 只差一層，錨點是永遠存在的 ..，必須拒絕" >&2
    exit 1
  fi
  if [ -d ../pai-lenses ]; then
    for f in changelog-count-sibling-file-missing changelog-count-sibling-subdir-missing; do
      if bash test/lint-changelog-counts.sh "test/fixtures/$f.md" >/dev/null 2>&1; then
        echo "lint-changelog-counts selftest FAILED: $f.md (present ../sibling, missing file/subdir) must be rejected" >&2
        exit 1
      fi
    done
  else
    # 真正的「佈局缺席 → 跳過」只有在這裡才驗得到：plugin-only 佈局下 `../pai-lenses` 真的不在，
    # 此時指向它的宣稱必須跳過並註明，不得報成「數字錯」（R12 #4 的肯定式假診斷）。
    if ! bash test/lint-changelog-counts.sh test/fixtures/changelog-count-sibling-file-missing.md >/dev/null 2>&1; then
      echo "lint-changelog-counts selftest FAILED: plugin-only 佈局下指向 ../pai-lenses 的宣稱必須跳過" >&2
      exit 1
    fi
    echo "lint-changelog-counts selftest: ../pai-lenses 不在（非 monorepo 佈局），已改驗「跳過」那一側" >&2
  fi
  # 第四種宣稱形式（G-R31-13）：數字錯必拒、數字對必收。**兩側都要驗**——只驗拒絕那一側的話，
  # 一個「永遠拒絕」的實作也會綠（本 PR 第 13 類：fixture 零鑑別力）。
  if bash test/lint-changelog-counts.sh test/fixtures/changelog-lenclaim-bad.md >/dev/null 2>&1; then
    echo "lint-changelog-counts selftest FAILED: changelog-lenclaim-bad.md 的長度宣稱是錯的，必須拒絕" >&2
    exit 1
  fi
  if ! bash test/lint-changelog-counts.sh test/fixtures/changelog-lenclaim-good.md >/dev/null 2>&1; then
    echo "lint-changelog-counts selftest FAILED: changelog-lenclaim-good.md 的長度宣稱是對的，必須收" >&2
    exit 1
  fi
  echo "lint-changelog-counts selftest ok: fixture rejected"
  exit 0
fi

files=("$@")
if [ "${#files[@]}" -eq 0 ]; then files=(CHANGELOG.md); fi

python3 - "${files[@]}" <<'PY'
import os, re, subprocess, sys
# 「N 個 case」之後、括號之前允許 markdown 裝飾（**），括號可全形或半形；命令逐字取自宣稱本身。
# 三種 `grep -c` 宣稱形式（封閉列舉，不得類推第四種 `grep -c` 形式；第四種 LEN_CLAIM 是另一類、見下方；#33 verify R13 R13-1 加第二種、R14 L-10/E-5 加第三種——
# 靶數在測試數的同一句話裡照樣手打）：
#   N 個 case（`grep -c "^@test" <file>`）
#   N 條（`grep -c "<pattern>" <file>`）        ← pattern 逐字取自宣稱，lint 只是真的去跑它
#   N 個（`grep -c "<pattern>" <file>`）        ← 靶數：MUTATIONS 的每個 tuple 以 `    ("` 或 `    ('` 起頭（R37 起兩種都有，只數前者會少算）
CLAIM = re.compile(r'(\d+)\s*(?:個\s*case|條|個)[^（(]*[（(]`grep -c "((?:[^"\\]|\\.)+)" ([^`]+)`[）)]')

# **第四種宣稱形式**（#33 verify R30 MB-14 / G-R31-13）：「只解這 N 種」「列舉有 N 條」這一類
# **「數字 = 某個資料結構的長度」**的宣稱。前三種都要求宣稱自己寫出 `grep -c`，所以這一類在結構上
# 碰不到這支 lint —— R30 抓到兩個實例（CHANGELOG 說逃脫「六種」而 `len(DECODE)` 是 7；說 D8「34 檔」
# 而 repo 自己的 `shapes.py` 算出 26），兩個都是 `--selftest` 與正式執行皆 rc=0 的情況下活著的。
# 形式：`N 種（`python3 -c "<expr>"`）` —— expr 由 lint 逐字執行，輸出必須等於 N。
# 與前三種同一個紀律：**命令逐字取自宣稱本身**，lint 只是真的去跑它。
# **量詞是封閉列舉，而第一版的列舉少了實際用到的那一個**（#33 verify R32：regression MEDIUM-2／
# requirements F5／DA-10）。R31 在 CHANGELOG 寫的那一句用的量詞是「格」（「判定表現在有 6 格」），
# 而它不在 `(種|條|個)` 裡——於是這條**為了守那一句而寫的規則**，對那一句零命中：把 6 改成 99 仍 rc=0，
# 改成「種」才紅。新閘門空轉一整輪。放寬量詞，並在下面加 vacuity 守衛（`CLAIM` 那條早就有一個）。
LEN_CLAIM = re.compile(r'(\d+)\s*(?:種|條|個|格|項|處|件|支|張|個數)[^（(]*[（(]`python3 -c "((?:[^"\\]|\\.)+)"`[）)]')
len_seen = 0
rc, seen = 0, 0
for f in sys.argv[1:]:
    for n, line in enumerate(open(f, encoding='utf-8'), 1):
        for m in LEN_CLAIM.finditer(line):
            seen += 1; len_seen += 1
            claimed, expr = int(m.group(1)), m.group(2)
            out = subprocess.run([sys.executable, '-c', expr], capture_output=True, text=True,
                                 cwd=os.path.dirname(os.path.abspath(f)) or '.')
            actual = out.stdout.strip()
            if not actual.isdigit() or int(actual) != claimed:
                print(f"{f}:{n}: claims {claimed}; `python3 -c \"{expr}\"` says "
                      f"{actual or (out.stderr.strip().splitlines() or ['(no output)'])[-1]}", file=sys.stderr)
                rc = 1
        for m in CLAIM.finditer(line):
            seen += 1
            claimed, pattern, path = int(m.group(1)), m.group(2), m.group(3)
            # 封閉規則：只有 `../<sibling>/…` 的路徑、且 **sibling 目錄本身不存在**（非 monorepo 佈局）時才跳過——
            # R14 版只看「檔案不存在」，一條指向 `../pai-lenses/沒有的檔` 的宣稱在 monorepo 裡也會被跳過、永遠不被驗
            # （R14 S5 / R15 security LOW：`99999` rc=0 的自我豁免後門）。sibling 目錄在、檔案不在 → 照常算失敗。
            if path.startswith('../') and not os.path.exists(path):
                # R17 logic L-5：R16 的 dirname 判準讓「多寫一層不存在的子目錄」重新拿到永久豁免。封閉規則：只看**第一個
                # 非 `..` 的路徑段**所指的目錄（`../pai-lenses`、`../../.github`）——那是佈局的錨點；錨點不在 → 佈局缺席 →
                # 跳過（訊息只說錨點不在，不斷言佈局）；錨點在而檔案不在 → 照常算失敗。
                # R18：錨點判準被第三、四種構造穿過——打錯字的 `../pai-lensez` 與
                # `../bogus/../real/file` 都讓「錨點不存在 → 跳過」變成永久豁免。前兩輪的修法都是
                # 「再收窄一點」，而這是第四次。改成**封閉列舉**：只有這個 repo 真實存在的兩個
                # 佈局錨點可以觸發跳過，其餘一律照常驗證（打錯字會紅，這正是要的）。
                norm = os.path.normpath(path)            # `../bogus/../real` → `../real`
                parts = norm.split('/')
                k = next((i for i, seg in enumerate(parts) if seg != '..'), None)
                # 錨點必須是一個**目錄段**：`../pai-lenses/scripts/x.py` → `../pai-lenses`。若第一個非 `..` 段
                # 就是路徑最後一段（`../nothing.md`），那條路徑的容身處只有 `..`，在任何佈局都存在 → **不得跳過**，
                # 否則「往上一層指一個不存在的檔」又是一個永久豁免（這正是本規則要關的形狀，第一版自己漏了）。
                anchor = '/'.join(parts[:k + 1]) if (k is not None and k + 1 < len(parts)) else None
                KNOWN_ANCHORS = ('../pai-lenses', '../../.github')   # 封閉列舉，不得依性質相似類推
                if anchor is not None and anchor not in KNOWN_ANCHORS:
                    print(f"{f}:{n}: `{anchor}` 不是已知的佈局錨點（只有 {', '.join(KNOWN_ANCHORS)}）"
                          " —— 拼錯的路徑不會被當成「佈局缺席」而跳過", file=sys.stderr)
                    rc = 1
                    continue
                if anchor is not None and not os.path.isdir(anchor):
                    print(f"{f}:{n}: note: {anchor} 不在這個 checkout —— 這條宣稱本次無法驗證，跳過", file=sys.stderr)
                    continue
            out = subprocess.run(['grep', '-c', pattern, path], capture_output=True, text=True)
            actual = out.stdout.strip()
            if not actual.isdigit() or int(actual) != claimed:
                print(f"{f}:{n}: claims {claimed} for {path}; `grep -c \"{pattern}\" {path}` says {actual or '(unreadable)'}", file=sys.stderr)
                rc = 1
if seen == 0:
    print(f"no case-count claims found in {' '.join(sys.argv[1:])} — the lint would be vacuous", file=sys.stderr)
    sys.exit(1)
# **每一種宣稱形式各自要有 vacuity 守衛**（#33 verify R32 DA-10）。前一版只有總數的守衛，
# 於是 R31 新增的第四種形式在真實 CHANGELOG 上零命中、而總數靠前三種撐著非零 ⇒ rc=0。
# 「這條規則有沒有真的守到東西」與「這支 lint 有沒有守到東西」是兩個問題。
if len_seen == 0:
    print(f"no `N 量詞（python3 -c \"...\"）` claims matched in {' '.join(sys.argv[1:])} — "
          f"that rule is vacuous (it was added to guard a line it did not match)", file=sys.stderr)
    sys.exit(1)
sys.exit(rc)
PY
