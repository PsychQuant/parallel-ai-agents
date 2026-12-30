#!/usr/bin/env bash
# 機械護欄（round 11，R11-1）：`references/codex-call-contract.md` 自稱「封閉列舉」的地方，
# 必須與 `bin/codex-call` 實際印出的東西、以及與它自己同一節的另一句話一致。
#
# 為什麼：round 10 的契約在**同一個 commit** 裡，同型的手打枚舉缺陷復發四次——force-reap 的
# stdout 少列一種 token、exit-1 列舉少一個答案、§6 lead-in 寫「五項」句尾寫「六項」、abort 表
# 自稱十一列實有十二列。RC13（CHANGELOG 的 case 數）已證明散文規則對數字無效，round 10 把它機械化
# 了卻只覆蓋 CHANGELOG；本檔把同一個教訓推到它真正的適用範圍——契約。
#
# 六項檢查（封閉列舉，加新檢查要附 fixture）：
#   A  stdout token，依函式分節：doPoll / doAbort / doForceReap 裡每個 print(…) 的字面前綴，與 --poll 終態
#      的 `Terminal(line: "…")`，必須出現在契約對應的 `### \`--poll\`` / `### \`--abort\`` /
#      `### \`--force-reap\`` 小節內（全域出現不算——round 10 的漏項正是「abort 表有、force-reap 節沒有」）。
#      找不到函式、一個 token 都抽不到、印的不是字面字串、或改用別的方式寫 stdout，都算錯：抽不到東西的
#      檢查會永遠綠。
#   B  exit-1 答案，雙向：§2「exit `1` 的答案」那一段裡每個反引號片語（`…` 當萬用）要整個落在**同一則**
#      訊息裡（註解、print、相隔兩個函式的兩段字都不算——以前可以跨整個檔案接起來，擋不住已經不存在的
#      答案）；反過來，doPoll / doAbort / doForceReap / finalize / resolveRun / refuseIfUntrusted 裡每個
#      die(…) 與 log(…); exit(1) 的訊息，要含有 §2 列舉、`--abort` 節或 `--force-reap` 節裡某個至少兩個
#      英文字的反引號片語。
#   C  `--abort` 表的資料列數 = 「上表封閉（N 列）」的中文數字，而且「類推第 M 列」的 M = N + 1。
#   D  §6「寫得到 base 者可以」那一個 bullet：編號恰為 (1)…(n)、不重複，n = lead-in 的「封閉列舉 N 項」=
#      句尾「以上 N 項」。
#   E  R10-B5s 依賴的三個 grep pattern 在 bin/codex-call 各恰好一次（否則 head -1 靜默選錯）。
#   F  §6 第 (5) 項「本工具從 meta 讀的欄位共 N 個——`…`、`…`」：列出的欄位名集合 = 從 bin/codex-call
#      機械抽出的 meta 讀取點的欄位名集合，且 N = 列出的個數（#71；這個數字原本是手動清點）。
#      抽取不是 grep `meta["…"]`：它從 `readMeta(…)` 的回傳值出發，跟著它走過 `let x = readMeta(…)`、
#      `if let m = meta`、`meta.map { $0[…] }`、以及把它當引數傳進去的本檔函式的參數，只收這些名字上的
#      字面字串下標；註解與字串字面裡的字不算，`--detach` 組 meta 的那個字典（寫入）也不算。看不懂的用法
#      （傳給本檔以外的函式、非字面的 key、整個字典被拿去做別的事、把 readMeta 當成值來傳、在別的地方
#      自己開 meta.json）一律報錯而不是略過——抽取靜默少算一個欄位，正是這項檢查要防的事。已知跟不到的
#      兩種：在 readMeta 自己裡面讀欄位、存進 struct 的屬性再讀。
#
# 用法：test/lint-contract-enumerations.sh [contract.md] [codex-call]   預設 references/… 與 bin/…
#       test/lint-contract-enumerations.sh --selftest   把現行的契約與 code 各改壞一處，每一份都必須被抓到
#       test/lint-contract-enumerations.sh --meta-reads [codex-call]   只印檢查 F 抽出的欄位與行號
set -euo pipefail
unset CDPATH   # 使用者匯出的 CDPATH 會讓下一行的相對路徑 cd 到別的目錄
cd "$(dirname "$0")/.."

if [ "${1:-}" = "--selftest" ]; then
  # 每一項檢查都有故意改壞的版本；任何一個被接受就是護欄無牙。改壞的版本從**現行**的契約或 code 當場產生，
  # 一次只改一處，而且要求恰好報一條、就是檔名第一個字母的那項檢查（a-… → [A]）。以前是存在 fixtures/ 裡的
  # 整份副本：契約一改它們就過時，會因為別的理由被拒絕，自己那一項檢查拿掉也照樣綠（#71）；欄位清單每加
  # 一個，也得手動跟著改。要改的那段字不見了就報錯，不會默默少測一項。
  rc=0
  work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT
  python3 - references/codex-call-contract.md bin/codex-call "$work" <<'MUTANTS' || rc=1
import re, sys
C, S = (open(p, encoding="utf-8").read() for p in sys.argv[1:3])
out, bad = sys.argv[3], 0
CN = "零一二三四五六七八九"
def num(n): return CN[n] if n < 10 else (CN[n // 10] if n >= 20 else "") + "十" + (CN[n % 10] if n % 10 else "")
def cn(t):
    a, _, b = t.partition("十")
    return CN.index(t) if "十" not in t else (CN.index(a) if a else 1) * 10 + (CN.index(b) if b else 0)
def mutant(name, text, *edits):
    """Each edit is (regex, replacement) and must match exactly once."""
    global bad
    for rx, rep in edits:
        text, n = re.subn(rx, rep, text, flags=re.M)
        if n != 1:
            print(f"lint-contract-enumerations selftest FAILED: mutant {name}: `{rx}` matches {n} times, expected 1 — update the mutant", file=sys.stderr)
            bad = 1; return
    open(f"{out}/{name}", "w", encoding="utf-8").write(text)
def code(line): return lambda m: m.group(0) + "\n" + line
FIELDS = r"(本工具從 meta 讀的欄位共)([一二三四五六七八九十]+)(個——)"
def bump(d): return (FIELDS, lambda m: m.group(1) + num(cn(m.group(2)) + d) + m.group(3))
REAP = r"^func doForceReap\(.*$"
# A — a stdout token the section does not list, and every way of not seeing one
mutant("a-force-reap-token.swift", S, (r'print\("REAPED \\\(out\)"\)', r'print("RECLAIMED \\(out)")'))
mutant("a-abort-token.swift", S, (r'^( +)print\("FAILED could not remove run dir \\\(dir\)"\); exit\(2\)', r'\1print("FAILED leftover \\(dir)"); exit(2)'))
mutant("a-poll-terminal-token.swift", S, (r'Terminal\(line: "FAILED output missing or empty"', r'Terminal(line: "FAILED nothing written"'))
mutant("a-print-over-two-lines.swift", S, (REAP, code('    print(\n        "RECLAIMED")')))
mutant("a-print-variable.swift", S, (REAP, code('    print(id)')))
mutant("a-stdout-handle.swift", S, (REAP, code('    FileHandle.standardOutput.write(Data())')))
mutant("a-function-renamed.swift", S, (r"^func doForceReap\(", "private func doForceReap("))
# B — both directions
mutant("b-answer-not-listed.md", C, (r"`gone — removed, or being torn down by the caller that reported it`；", ""))
mutant("b-listed-but-never-said.md", C, (r"(封閉列舉：)(`invalid run id`)", r"\1`unknown run id … cannot finalize run … give the prompt once`；\2"))
mutant("b-new-die.swift", S, (REAP, code('    if id.isEmpty { die(\n        "a brand new answer") }')))
mutant("b-new-log-exit.swift", S, (REAP, code('    if id.isEmpty { log("a brand new answer"); exit(1) }')))
mutant("b-new-die-in-finalize.swift", S, (r"^func finalize\(.*$", code('    if id.isEmpty { die("a brand new answer") }')))
mutant("b-die-variable.swift", S, (REAP, code('    if id.isEmpty { die(id) }')))
# C — the table and the two numbers that follow it
mutant("c-row-added.md", C, (r"^\| id 格式錯／從未存在／已完全清除 \|", "|新的結果 | 空 | 1 | x |\n\\g<0>"))
mutant("c-next-row-number.md", C, (r"(上表封閉（.*?類推第)([一二三四五六七八九十]+)(列)", lambda m: m.group(1) + num(cn(m.group(2)) - 1) + m.group(3)))
# D — numbering, lead-in, closing
mutant("d-item-twice.md", C, (r"；\(6\) \*\*", "；(6) 另一種傷害；(6) **"))
mutant("d-lead-in.md", C, (r"(寫得到 base 者可以，封閉列舉)六項", r"\1五項"))
mutant("d-closing.md", C, (r"以上六項為封閉列舉", "以上五項為封閉列舉"))
# E — a grep pattern R10-B5s relies on, twice in the code
mutant("e-dup-spawn.swift", S, (r"^( +)try p\.run\(\).*$", r"\g<0>\n\1// try p.run()"))
# F — list and count vs the code
mutant("f-field-missing.md", C, bump(-1), (r"(讀的欄位共[^`]*(?:`\w+`、)*)`grace`、", r"\1"))
mutant("f-field-extra.md", C, bump(+1), (r"(讀的欄位共[^`]*(?:`\w+`、)*)`grace`、", r"\1`grace`、`selftest_grace`、"))
mutant("f-count.md", C, bump(+1))
mutant("f-new-read.swift", S, (REAP, code('    if readMeta(id)?["brand_new"] != nil { return doForceReap(id: id) }')))
mutant("f-unfollowed.swift", S, (REAP, code('    if let m = readMeta(id) { for (k, v) in m { log("\\(k)=\\(v)") } }')))
mutant("f-typed-closure.swift", S, (REAP, code('    _ = readMeta(id).map { (d: [String: Any]) -> Bool in d["brand_new"] != nil }')))
mutant("f-readmeta-as-value.swift", S, (REAP, code('    _ = [id].compactMap(readMeta).map { $0["brand_new"] }')))
mutant("f-own-reader.swift", S, (REAP, code('    _ = FileManager.default.contents(atPath: id + "/meta.json")')))
sys.exit(bad)
MUTANTS
  for f in "$work"/*; do
    tag="$(basename "$f" | cut -c1 | tr '[:lower:]' '[:upper:]')"
    case "$f" in *.md) set -- "$f" bin/codex-call ;; *) set -- references/codex-call-contract.md "$f" ;; esac
    if out="$(bash test/lint-contract-enumerations.sh "$1" "$2" 2>&1)"; then
      echo "lint-contract-enumerations selftest FAILED: $(basename "$f") was accepted" >&2; rc=1
    elif [ "$(grep -c '^  \[' <<<"$out")" -ne 1 ] || ! grep -q "^  \[$tag\]" <<<"$out"; then
      echo "lint-contract-enumerations selftest FAILED: $(basename "$f") must be rejected by check $tag alone; got:" >&2
      printf '%s\n' "$out" >&2; rc=1
    fi
  done
  # 檢查 F 的抽取本身（#71）：一個小的 Swift 檔把每一種讀取寫法、與每一種「長得像但不是 meta 讀取」的
  # 寫法各放一次，抽出的欄位必須恰好是下面這一串；另外幾個檔各放一個抽取跟不下去的用法，必須被拒絕
  # 而不是略過。
  want="alias_copy alias_unwrap call_direct call_nilcheck closure_named closure_shorthand interpolated optional_chain param_labelled param_positional top_level"
  got="$(bash test/lint-contract-enumerations.sh --meta-reads test/fixtures/contract-enum-meta-forms.swift 2>&1 | cut -f1 | tr '\n' ' ' | sed 's/ $//')" || true   # keep going: the message below shows what came out
  if [ "$got" != "$want" ]; then
    echo "lint-contract-enumerations selftest FAILED: check F extracted «$got» from contract-enum-meta-forms.swift, expected «$want»" >&2; rc=1
  fi
  for f in test/fixtures/contract-enum-meta-unfollowed-*.swift; do
    if [ ! -e "$f" ] || bash test/lint-contract-enumerations.sh --meta-reads "$f" >/dev/null 2>&1; then
      echo "lint-contract-enumerations selftest FAILED: check F accepted a meta use it cannot enumerate ($f)" >&2; rc=1
    fi
  done
  # 對照組：現行契約 + 現行 code 必須通過（否則 selftest 本身是空的）。
  if ! bash test/lint-contract-enumerations.sh >/dev/null 2>&1; then
    echo "lint-contract-enumerations selftest FAILED: the real contract does not pass" >&2; rc=1
  fi
  [ "$rc" -eq 0 ] && echo "lint-contract-enumerations selftest ok: every broken version rejected by its own check alone, check F extraction as expected, real contract accepted"
  exit "$rc"
fi

MODE=lint
if [ "${1:-}" = "--meta-reads" ]; then MODE=meta-reads; shift; set -- references/codex-call-contract.md "${1:-bin/codex-call}"; fi

CONTRACT="${1:-references/codex-call-contract.md}"
CODE="${2:-bin/codex-call}"

python3 - "$CONTRACT" "$CODE" "$MODE" <<'PY'
import re, sys
contract_path, code_path, mode = sys.argv[1], sys.argv[2], sys.argv[3]
S = open(code_path, encoding="utf-8").read()
errors = []
def err(tag, msg): errors.append(f"[{tag}] {msg}")

# ---------- check F's extractor: which meta.json fields does the Swift script read? ----------
def swift_views(src, lits=None):
    """Two same-length views of the Swift source (offsets and line numbers preserved):
    code — comments blanked, so a `meta["x"]` written in a comment is not a read;
    skel — comments AND string-literal text blanked, interpolation code kept: brackets, commas and
           names inside a string can no longer confuse the structure matching below, while a read
           inside "\\(meta["x"] ?? "")" is still seen.
    When `lits` is a list, every string literal is appended to it as (start, end, text, nested): text
    has each interpolation collapsed to `…`; nested literals are the ones inside an interpolation."""
    n = len(src); code = list(src); skel = list(src)
    def blank(buf, a, b):
        for k in range(a, min(b, n)):
            if buf[k] != '\n': buf[k] = ' '
    def scan_string(i, nested=False):        # src[i] opens a string; returns the index past its close
        q = '"""' if src.startswith('"""', i) else '"'
        j = seg = i + len(q)
        text = []
        while j < n and not src.startswith(q, j) and (len(q) == 3 or src[j] != '\n'):
            if src.startswith('\\(', j):
                blank(skel, seg, j + 2)
                text += [src[seg:j], '…']
                j = scan_code(j + 2, True)
                blank(skel, j - 1, j)        # the interpolation's own closing paren
                seg = j
            elif src[j] == '\\': j += 2
            else: j += 1
        blank(skel, seg, j)
        if lits is not None:
            text.append(src[seg:j])
            lits.append((i, min(n, j + len(q)), ''.join(text).replace('\\"', '"'), nested))
        return min(n, j + len(q))
    def scan_code(i, in_interpolation):      # returns past the `)` closing an interpolation, else EOF
        depth = 0
        while i < n:
            c = src[i]
            if c == '"': i = scan_string(i, in_interpolation)
            elif src.startswith('//', i):
                j = src.find('\n', i); j = n if j < 0 else j
                blank(code, i, j); blank(skel, i, j); i = j
            elif src.startswith('/*', i):
                d, j = 1, i + 2
                while j < n and d:
                    if src.startswith('/*', j): d += 1; j += 2
                    elif src.startswith('*/', j): d -= 1; j += 2
                    else: j += 1
                blank(code, i, j); blank(skel, i, j); i = j
            elif in_interpolation and c == '(': depth += 1; i += 1
            elif in_interpolation and c == ')':
                if depth == 0: return i + 1
                depth -= 1; i += 1
            else: i += 1
        return n
    scan_code(0, False)
    return ''.join(code), ''.join(skel)

def close_of(text, i, pair='()'):
    """Index just past the bracket that matches the opener at text[i]."""
    d = 0
    for k in range(i, len(text)):
        if text[k] == pair[0]: d += 1
        elif text[k] == pair[1]:
            d -= 1
            if d == 0: return k + 1
    return len(text)

def split_top(text, a, b):
    """(start, end) of each top-level comma-separated piece of text[a:b]."""
    out, d, s = [], 0, a
    for k in range(a, b):
        ch = text[k]
        if ch in '([{': d += 1
        elif ch in ')]}': d -= 1
        elif ch == ',' and d == 0: out.append((s, k)); s = k + 1
    out.append((s, b))
    return out

META_DICT_TYPE = re.compile(r'\[\s*String\s*:\s*Any\s*\]\s*[?!]?\Z')
PLAIN_KEY = re.compile(r'[A-Za-z_][A-Za-z0-9_]*\Z')

def meta_reads(src):
    """→ ({field: [line, …]}, [problem, …]).

    Starts from every `readMeta(…)` call and follows the dictionary it returns — never from a
    variable NAME, because `m`, `$0` and even `meta` mean other things elsewhere in the file
    (`--detach` builds the dictionary it WRITES in a `var meta`). A name is a meta dictionary when
    it is bound to a `readMeta(…)` result, bound to another such name (`if let m = meta`), is the
    parameter of a `.map { … }` on one, or is the parameter that receives one in a function defined
    in this file (a bound name counts from its binding to the end of that function). Every use of such a name must be one the extractor understands; anything else is
    a problem, not a skip — an extractor that silently loses a read is the failure this check is for."""
    code, skel = swift_views(src)
    problems = []
    def line(i): return skel.count('\n', 0, i) + 1
    def src_line(i):
        a = src.rfind('\n', 0, i) + 1; b = src.find('\n', i)
        return src[a:(len(src) if b < 0 else b)].strip()[:110]

    # column-0 functions: name → [(start, end, [(external label | None, name, type)])]
    funcs = {}
    for m in re.finditer(r'^func\s+(\w+)\s*(?:<[^>\n]*>)?\s*\(', skel, re.M):
        pend = close_of(skel, m.end() - 1)
        params = []
        for a, b in split_top(skel, m.end(), pend - 1):
            pm = re.match(r'\s*(?:(\w+)\s+)?(\w+)\s*:\s*(.*?)\s*(?:=.*)?\Z', skel[a:b], re.S)
            if pm:
                ext = pm.group(1) or pm.group(2)
                typ = re.sub(r'^(?:(?:inout|@\w+)\s+)+', '', pm.group(3))
                params.append((None if ext == '_' else ext, pm.group(2), typ))
        eol = skel.find('\n', pend); eol = len(skel) if eol < 0 else eol
        if skel[pend:eol].rstrip().endswith('}'): end = eol                      # one-line function
        else:
            e = re.compile(r'^\}', re.M).search(skel, pend)
            end = e.end() if e else len(skel)
        funcs.setdefault(m.group(1), []).append((m.start(), end, params))
    spans = sorted((s, e, name) for name, defs in funcs.items() for s, e, _ in defs)
    for (s1, e1, n1), (s2, _, n2) in zip(spans, spans[1:]):
        if e1 > s2: problems.append(f"cannot delimit `func {n1}` (L{line(s1)}): no column-0 `}}` before `func {n2}`")
    if len(funcs.get('readMeta', [])) != 1:
        problems.append(f"expected exactly one top-level `func readMeta(`, found {len(funcs.get('readMeta', []))}")
    top = list(skel)                                       # everything outside the functions is one more scope
    for s, e, _ in spans:
        for k in range(s, e):
            if top[k] != '\n': top[k] = ' '
    # Reads that never pass through a followed `readMeta(…)` call: the function used as a value
    # (`ids.map(readMeta)`), or meta.json opened somewhere else. Only readMeta, a line that writes the file,
    # and recordServedTier (reads the whole object back to add one field, #111) may name it.
    for m in re.finditer(r'(?<!func )\breadMeta\b(?!\s*\()|\.\s*readMeta\b', skel):
        problems.append(f"L{line(m.start())}: `readMeta` is used as a value or through a member, so what is read from its result cannot be followed — `{src_line(m.start())}`")
    for m in re.finditer(r'/meta\.json"', code):
        owner = next((name for s, e, name in spans if s <= m.start() < e), '<top level>')
        if owner not in ('readMeta', 'recordServedTier') and '.write(' not in src_line(m.start()):
            problems.append(f"L{line(m.start())}: `{owner}` opens meta.json itself instead of calling readMeta — fields read there would not be counted — `{src_line(m.start())}`")
    scopes = [(name, skel, s, e, params) for name, defs in funcs.items() for s, e, params in defs]
    scopes.append(('<top level>', ''.join(top), 0, len(skel), []))

    def analyse(view, lo, hi, seeds):
        reads, passes, probs = [], [], []
        def bad(i, what): probs.append(f"L{line(i)}: {what} — `{src_line(i)}`")
        work, seen = [(nm, lo, hi) for nm in seeds], set()
        def use(a, b, is_name):
            """Classify the use of a meta dictionary expression occupying view[a:b]."""
            pre = view[max(lo, a - 240):a]
            def post(rx): return re.compile(rx).match(view, b)
            if is_name and re.search(r'[(,]\s*(?:\w+\s+)?\Z', pre) and post(r'\s*:'): return      # declaration or argument label
            if is_name and re.search(r'\b(?:let|var)\s+\Z', pre): return                           # the binding itself
            sub = post(r'\s*[?!]?\s*\[')
            if sub:
                q1 = re.compile(r'\s*"').match(view, sub.end())
                q2 = view.find('"', q1.end()) if q1 else -1
                close = re.compile(r'\s*\]').match(view, q2 + 1) if q2 >= 0 else None
                key = code[q1.end():q2] if close else ''
                if not PLAIN_KEY.match(key): return bad(a, "meta is subscripted with something other than a plain string literal, so the field cannot be enumerated")
                if re.compile(r'\s*=(?!=)').match(view, close.end()): return bad(a, f"assigns to `{key}` through a dictionary read from meta.json — not a read; teach check F what it means")
                reads.append((key, line(a))); return
            clo = post(r'\s*\??\s*\.\s*(?:map|flatMap)\s*\(?\s*\{')
            if clo:
                named = re.compile(r'\s*(\w+)\s+in\b').match(view, clo.end())
                cend = close_of(view, clo.end() - 1, '{}')
                if not named and re.compile(r'[^{}]*?\bin\b').match(view, clo.end(), cend) \
                   and not re.compile(r'[^{}]*?\bfor\b[^{}]*?\bin\b').match(view, clo.end(), cend):
                    return bad(a, "the closure names its parameter in a form check F cannot follow (only `name in` and `$0` are)")
                work.append((named.group(1), named.end(), cend) if named else ('$0', clo.end(), cend)); return
            bound = re.search(r'\b(?:let|var)\s+(\w+)\s*=\s*\Z', pre)
            if bound and post(r'[ \t]*(?:,|\{|\)|;|\n|else\b|\?\?|\Z)'):
                work.append((bound.group(1), a, hi)); return                                         # valid from the binding on
            if post(r'\s*[!=]=\s*nil\b'): return
            if re.search(r'[(,]\s*(?:\w+\s*:\s*)?\Z', pre) and post(r'\s*[,)]'):                   # passed as an argument
                d, k = 0, a - 1
                while k >= lo:
                    if view[k] == ')': d += 1
                    elif view[k] == '(':
                        if d == 0: break
                        d -= 1
                    k -= 1
                shown = re.search(r'([\w.]*)\s*\Z', view[max(lo, k - 120):max(lo, k)]).group(1)
                callee = re.search(r'(?<![\w.])(\w+)\s*\Z', view[max(lo, k - 120):max(lo, k)])
                defs = funcs.get(callee.group(1), []) if callee else []
                if len(defs) != 1:
                    return bad(a, f"the meta dictionary is passed to `{shown}(…)`, which is not a (single) column-0 function of this file, so what is read from it there cannot be followed")
                piece = next(view[s:e] for s, e in split_top(view, k + 1, close_of(view, k) - 1) if s <= a < e)
                lab = re.match(r'\s*(\w+)\s*:', piece)
                lab = lab.group(1) if lab else None
                cand = [p for p in defs[0][2] if p[0] == lab and META_DICT_TYPE.match(p[2])]
                if len(cand) != 1:
                    return bad(a, f"cannot tell which `[String: Any]` parameter of `{callee.group(1)}` receives the meta dictionary")
                passes.append((callee.group(1), cand[0][1])); return
            bad(a, "unrecognised use of a dictionary read from meta.json (check F only follows `x[\"key\"]`, optional binding, `.map { }`, `== nil` and passing it to a function of this file)")
        for m in re.compile(r'(?<![\w.])readMeta\s*\(').finditer(view, lo, hi):
            if re.search(r'\bfunc\s+\Z', view[max(lo, m.start() - 40):m.start()]): continue        # the definition
            use(m.start(), close_of(view, m.end() - 1), False)
        while work:
            item = work.pop()
            if item in seen: continue
            seen.add(item)
            nm, a0, b0 = item
            for m in re.compile(r'(?<![\w.$])' + re.escape(nm) + r'(?!\w)').finditer(view, a0, b0):
                use(m.start(), m.end(), True)
        return reads, passes, probs

    meta_params = set()                                    # (function, parameter) that receive a meta dictionary
    while True:
        reads, probs, found = [], [], set()
        for name, view, lo, hi, params in scopes:
            r, p, pr = analyse(view, lo, hi, [prm[1] for prm in params if (name, prm[1]) in meta_params])
            reads += r; probs += pr; found |= set(p)
        if found <= meta_params: break
        meta_params |= found
    fields = {}
    for key, ln in sorted(set(reads), key=lambda t: (t[1], t[0])): fields.setdefault(key, []).append(ln)
    return fields, problems + sorted(set(probs), key=lambda s: (int(re.match(r'L(\d+)', s).group(1)), s))

if mode == "meta-reads":
    fields, problems = meta_reads(S)
    for p in problems: print(f"{code_path}: {p}", file=sys.stderr)
    for k in sorted(fields): print(k + "\t" + ",".join(f"L{n}" for n in fields[k]))
    sys.exit(1 if problems or not fields else 0)

C = open(contract_path, encoding="utf-8").read()

# ---------- helpers ----------
def section(heading_re):
    """Text of the contract from a heading matching heading_re up to the next heading of the same or higher level."""
    m = re.search(heading_re, C, re.M)
    if not m: return None
    level = len(re.match(r'#+', C[m.start():]).group(0))
    rest = C[m.end():]
    n = re.search(r'^#{1,%d} ' % level, rest, re.M)
    return rest[:n.start()] if n else rest

LITS = []
CODE, SKEL = swift_views(S, LITS)

reported = set()
def func_span(name, tag):
    """(start, end) of a column-0 `func <name>(` … column-0 `}` (or the one-line function), else None."""
    m = re.search(r'^func %s\s*\(' % re.escape(name), SKEL, re.M)
    if not m:
        if name not in reported: err(tag, f"{code_path} has no column-0 `func {name}(` — what it prints cannot be checked")
        reported.add(name); return None
    eol = SKEL.find('\n', m.end()); eol = len(SKEL) if eol < 0 else eol
    if SKEL[m.start():eol].rstrip().endswith('}'): return m.start(), eol
    e = re.compile(r'^\}', re.M).search(SKEL, m.end())
    return m.start(), (e.end() if e else len(SKEL))

def calls(name_re, lo, hi):
    """[(call start, args start, args end)] of every call matching name_re in SKEL[lo:hi]; comments and
    string contents cannot match, and the argument list may run over several lines."""
    out = []
    for m in re.compile(name_re + r'\s*\(').finditer(SKEL, lo, hi):
        out.append((m.start(), m.end(), close_of(SKEL, m.end() - 1) - 1))
    return out

def literals(lo, hi):
    """Texts of the string literals in [lo, hi), interpolations collapsed to `…`, nested ones left out."""
    return [t for a, b, t, nested in LITS if lo <= a < hi and not nested]

def at(i): return f"L{SKEL.count(chr(10), 0, i) + 1}"

# ---------- A: stdout tokens per function → per section ----------
sec_map = {
    "doPoll":      r'^### `--poll <id>`',
    "doAbort":     r'^### `--abort <id>`',
    "doForceReap": r'^### `--force-reap <id>`',
}
for fn, hre in sec_map.items():
    sec = section(hre)
    if sec is None: err("A", f"contract has no section matching {hre}"); continue
    span = func_span(fn, "A")
    if span is None: continue
    spans = [span]
    if fn == "doPoll":                                    # --poll's terminal states are built here and printed by finalize
        t = func_span("terminalFromStatus", "A")
        if t: spans.append(t)
    toks = set()
    for lo, hi in spans:
        for c, a, b in calls(r'(?<![\w.])(?:print|Terminal)', lo, hi):
            if SKEL.startswith('Terminal', c) and not re.match(r'\s*line\s*:', SKEL[a:b]): continue
            if SKEL.startswith('Terminal', c): a, b = next(p for p in split_top(SKEL, a, b))
            texts = literals(a, b)
            if not texts: err("A", f"{fn} ({at(c)}) prints something other than a string literal, so its stdout token cannot be checked")
            toks |= {t.split('…')[0].strip() for t in texts} - {''}
        for m in re.compile(r'\b(?:FileHandle\s*\.\s*standardOutput|fputs|puts|putchar|fwrite|debugPrint)\b').finditer(SKEL, lo, hi):
            err("A", f"{fn} ({at(m.start())}) writes output with `{m.group(0)}` — only print(\"…\") is checked")
    if not toks: err("A", f"extracted zero stdout tokens from {fn} — the extractor is broken, not the contract")
    for tok in sorted(toks):
        if f"`{tok}" not in sec:   # `TOKEN` or `TOKEN <path>` / `TOKEN …`
            err("A", f"{fn} prints stdout token `{tok}` but the contract section for it does not list it")

# ---------- B: exit-1 answers, both directions ----------
s2 = section(r'^## 2\. ')
if s2 is None:
    err("B", "contract has no `## 2.` section")
else:
    m = re.search(r'exit `1` 的答案不在上表.*?封閉列舉[：:](.*?)本列舉封閉', s2, re.S)
    if not m:
        err("B", "cannot locate the §2 exit-1 closed list (`exit \\`1\\` 的答案不在上表 … 封閉列舉：… 本列舉封閉`)")
    else:
        # One message = one string literal, or the literals of one die/log/.failed call joined. Text that is
        # printed (stdout tokens) and text in comments is not an exit-1 answer.
        printed = [(a, b) for _, a, b in calls(r'(?<![\w.])(?:print|Terminal)', 0, len(SKEL))]
        messages = [t for a, _, t, nested in LITS if not nested and not any(lo <= a < hi for lo, hi in printed)]
        messages += ['…'.join(literals(a, b)) for _, a, b in calls(r'(?:(?<![\w.])(?:die|log)|\.failed)', 0, len(SKEL))]
        for phrase in re.findall(r'`([^`]+)`', m.group(1)):
            if phrase.startswith('--') or len(re.findall(r'[A-Za-z]+', phrase)) < 2: continue   # flag names and single words, not answers
            parts = [re.escape(p.strip()) for p in phrase.split('…') if p.strip()]
            if not parts: continue
            pat = re.compile(r'.*?'.join(parts), re.S)
            if not any(pat.search(t) for t in messages):
                err("B", f"§2 exit-1 list names `{phrase}` but no single message in {code_path} contains it")
    # code → contract: every die in the background-mode entry points must match at least one
    # backticked answer the contract enumerates (the §2 exit-1 list, the `--abort` table, or the
    # `--force-reap` section). `…` inside a contract phrase is a wildcard. Symmetric with the
    # direction above: the contract names every answer, and every answer is named.
    pool = m.group(1) if m else ""
    for hre in (r'^### `--abort <id>`', r'^### `--force-reap <id>`'):
        pool += "\n" + (section(hre) or "")
    phrases = []
    for ph in re.findall(r'`([^`]+)`', pool):
        if ph.startswith('--') or ph.startswith('<') or len(re.findall(r'[A-Za-z]+', ph)) < 2: continue
        ph = re.sub(r'<[^>]+>', '…', ph)                  # `<path>` / `<dir>` placeholders are wildcards too
        parts = [re.escape(p.strip()) for p in ph.split('…') if p.strip()]
        if parts: phrases.append((ph, re.compile(r'.*?'.join(parts), re.S)))
    for fn in ("doPoll", "doAbort", "doForceReap", "finalize", "resolveRun", "refuseIfUntrusted"):
        span = func_span(fn, "B")
        if span is None: continue
        exits = calls(r'(?<![\w.])die', *span)
        exits += [c for c in calls(r'(?<![\w.])log', *span) if re.compile(r'\)\s*;?\s*exit\s*\(\s*1\s*\)').match(SKEL, c[2])]
        for c, a, b in exits:
            msg = '…'.join(literals(a, b))
            if not msg:
                err("B", f"{fn} ({at(c)}) exits 1 with a message that is not a string literal, so it cannot be checked"); continue
            if not any(rx.search(msg) for _, rx in phrases):
                err("B", f"{fn} can exit 1 with «{msg[:90]}» — no backticked answer in §2 / `--abort` / `--force-reap` matches it (undocumented)")

# ---------- C: abort table rows vs 「上表封閉（N 列）」 ----------
CN = {'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10}
def cn2int(s):
    if s.isdigit(): return int(s)
    if s == '十': return 10
    if s.startswith('十'): return 10 + CN[s[1]]
    if s.endswith('十'): return CN[s[0]] * 10
    if '十' in s:
        a, b = s.split('十'); return CN[a]*10 + CN[b]
    return CN[s]
ab = section(r'^### `--abort <id>`')
if ab is None: err("C", "no `--abort` section")
else:
    rows = [l for l in ab.splitlines() if l.lstrip().startswith('|')]
    rows = [l for l in rows if not re.match(r'\s*\|\s*情況', l) and not re.match(r'\s*\|[\s:|-]+\Z', l)]   # header, separator
    m = re.search(r'上表封閉（([一二三四五六七八九十\d]+)列）', ab)
    if not m: err("C", "`--abort` table has no 「上表封閉（N 列）」 sentence")
    elif cn2int(m.group(1)) != len(rows):
        err("C", f"`--abort` table has {len(rows)} data rows but the text says 「{m.group(1)}列」")
    nxt = re.search(r'類推第([一二三四五六七八九十\d]+)列', ab)
    if m and nxt and cn2int(nxt.group(1)) != cn2int(m.group(1)) + 1:
        err("C", f"`--abort` table is closed at 「{m.group(1)}列」 but the next sentence forbids row 「第{nxt.group(1)}列」")

# ---------- D: §6 harm enumeration cardinality ----------
s6 = section(r'^## 6\. ')
if s6 is None: err("D", "no `## 6.` section")
else:
    bl = next((l for l in s6.splitlines() if '寫得到 base 者可以' in l), None)
    if bl is None: err("D", "§6 has no 「寫得到 base 者可以」 bullet")
    else:
        # an item starts right after a separator; 「第 (5) 項」 and the like are references, not items
        items = [int(x) for x in re.findall(r'[；;。：*]\s*[（(](\d+)[)）]', bl)]
        lead = re.search(r'封閉列舉([一二三四五六七八九十\d]+)項', bl)
        tail = re.search(r'以上([一二三四五六七八九十\d]+)項為封閉列舉', bl)
        n = len(items)
        if items != list(range(1, n+1)): err("D", f"§6 items are not 1..n: {items}"); lead = tail = None
        elif not lead: err("D", "§6 bullet has no lead-in 「封閉列舉 N 項」")
        elif cn2int(lead.group(1)) != n: err("D", f"§6 lead-in says {lead.group(1)} items, bullet lists {n}")
        if items != list(range(1, n+1)): pass
        elif not tail: err("D", "§6 bullet has no closing 「以上 N 項為封閉列舉」")
        elif cn2int(tail.group(1)) != n: err("D", f"§6 closing says {tail.group(1)} items, bullet lists {n}")

# ---------- E: R10-B5s grep patterns unique in code ----------
for pat, label in ((r'O_RDWR \| O_CREAT \| O_EXCL \| O_NOFOLLOW', 'create'),
                   (r'try p\.run\(\)', 'spawn'),
                   (r'^    print\(id\); exit\(0\)', 'printid')):
    n = len(re.findall(pat, S, re.M))
    if n != 1: err("E", f"R10-B5s pattern for {label} matches {n} lines in {code_path} (must be exactly 1, or head -1 silently picks the wrong one)")

# ---------- F: §6 item (5) meta field list + count vs the meta reads in the code ----------
if s6 is not None:
    sent = re.findall(r'本工具從 meta 讀的欄位共\s*([一二三四五六七八九十\d]+)\s*個(?:——|：|:)\s*((?:`[^`\n]+`[、，,]?\s*)+)', s6)
    if len(sent) != 1:
        err("F", f"§6 must contain the sentence 「本工具從 meta 讀的欄位共 N 個——`…`、`…`」 exactly once, found {len(sent)}")
    else:
        listed = re.findall(r'`([^`\n]+)`', sent[0][1])
        fields, problems = meta_reads(S)
        for p in problems: err("F", f"{code_path} {p}")
        if not fields: err("F", f"extracted zero meta reads from {code_path} — the extractor is broken, not the contract")
        dup = sorted({x for x in listed if listed.count(x) > 1})
        if dup: err("F", "§6 (5) lists a meta field more than once: " + ", ".join(f"`{x}`" for x in dup))
        if cn2int(sent[0][0]) != len(listed):
            err("F", f"§6 (5) says 「共{sent[0][0]}個」 but lists {len(listed)} meta fields")
        for k in sorted(set(fields) - set(listed)):
            err("F", f"{code_path} reads meta field `{k}` ({', '.join('L%d' % n for n in fields[k])}) but the §6 (5) sentence does not list it")
        for k in sorted(set(listed) - set(fields)):
            err("F", f"§6 (5) lists meta field `{k}` but nothing in {code_path} reads it from meta")

if errors:
    print(f"{contract_path}: {len(errors)} enumeration drift(s) vs {code_path}", file=sys.stderr)
    for e in errors: print("  " + e, file=sys.stderr)
    sys.exit(1)
print(f"lint-contract-enumerations ok: {contract_path} agrees with {code_path} (A stdout tokens, B exit-1 answers, C abort rows, D §6 cardinality, E B5s uniqueness, F meta fields)")
PY
