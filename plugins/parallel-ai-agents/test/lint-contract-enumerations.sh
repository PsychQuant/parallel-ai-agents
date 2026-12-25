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
#   A  stdout token，依函式分節：doPoll / doAbort / doForceReap 裡每個 print("…") 的字面前綴，
#      必須出現在契約對應的 `### \`--poll\`` / `### \`--abort\`` / `### \`--force-reap\`` 小節內
#      （全域出現不算——round 10 的漏項正是「abort 表有、force-reap 節沒有」）。
#   B  exit-1 答案，雙向：§2「exit `1` 的答案」那一段裡每個反引號片語（`…` 當萬用）要對得到
#      code 裡某個 die/log 字串；反過來，doPoll / doAbort / doForceReap / resolveRun /
#      refuseIfUntrusted 裡每個 die("…") 的訊息，要有一段 ≥ 6 個連續英文字逐字出現在 §2。
#   C  `--abort` 表的資料列數 = 「上表封閉（N 列）」的中文數字。
#   D  §6「寫得到 base 者可以」那一個 bullet：(n) 項數 = lead-in 的「封閉列舉 N 項」= 句尾「以上 N 項」。
#   E  R10-B5s 依賴的三個 grep pattern 在 bin/codex-call 各恰好一次（否則 head -1 靜默選錯）。
#   F  §6 第 (5) 項「本工具從 meta 讀的欄位共 N 個——`…`、`…`」：列出的欄位名集合 = 從 bin/codex-call
#      機械抽出的 meta 讀取點的欄位名集合，且 N = 列出的個數（#71；這個數字原本是手動清點）。
#      抽取不是 grep `meta["…"]`：它從 `readMeta(…)` 的回傳值出發，跟著它走過 `let x = readMeta(…)`、
#      `if let m = meta`、`meta.map { $0[…] }`、以及把它當引數傳進去的本檔函式的參數，只收這些名字上的
#      字面字串下標；註解與字串字面裡的字不算，`--detach` 組 meta 的那個字典（寫入）也不算。看不懂的用法
#      （傳給本檔以外的函式、非字面的 key、整個字典被拿去做別的事）一律報錯而不是略過——抽取靜默少算
#      一個欄位，正是這項檢查要防的事。
#
# 用法：test/lint-contract-enumerations.sh [contract.md] [codex-call]   預設 references/… 與 bin/…
#       test/lint-contract-enumerations.sh --selftest   對 test/fixtures/contract-enum-bad/ 必須回非零
#       test/lint-contract-enumerations.sh --meta-reads [codex-call]   只印檢查 F 抽出的欄位與行號
set -euo pipefail
cd "$(dirname "$0")/.."

if [ "${1:-}" = "--selftest" ]; then
  # 每一項檢查至少有一個故意做壞的 fixture；任何一個被接受就是護欄無牙。檔名第一個字母就是它要觸發的
  # 檢查（a-… → [A]），而且那個標籤必須真的出現在輸出裡：只看「有沒有被拒絕」的話，一個因為別項檢查而
  # 被拒絕的 fixture，會讓它自己那一項檢查即使被拿掉也照樣綠。#71 加入 F 之後這不再是假設——舊的
  # a–d fixture 是加入那一句之前的契約副本，本來就會被 F 拒絕。
  # f-* 另外要求恰好一條錯誤、而且就是它自己做壞的那一條：三份都是契約副本，契約的欄位增加而它們沒跟著改時，
  # 每一份都會因為同一個無關的理由（少列新欄位）被 F 拒絕，「個數不符」「多列欄位」兩個子檢查就算拿掉也照樣綠。
  rc=0
  expect_rejected_by_own_check() {   # <fixture> <contract> <code>
    local tag out
    tag="$(basename "$1" | cut -c1 | tr '[:lower:]' '[:upper:]')"
    if out="$(bash test/lint-contract-enumerations.sh "$2" "$3" 2>&1)"; then
      echo "lint-contract-enumerations selftest FAILED: $1 was accepted" >&2; rc=1
    else
      case "$out" in
        *"[$tag] "*) ;;
        *) echo "lint-contract-enumerations selftest FAILED: $1 was rejected, but not by check $tag" >&2; rc=1 ;;
      esac
      if [ "$tag" = F ] && [ "$(grep -c '^  \[' <<<"$out")" -ne 1 ]; then
        echo "lint-contract-enumerations selftest FAILED: $1 must be wrong in exactly one way (bring the fixture up to the current field list); got:" >&2
        echo "$out" >&2; rc=1
      fi
    fi
  }
  for f in test/fixtures/contract-enum-bad/*.md; do            # broken CONTRACT, real code
    expect_rejected_by_own_check "$f" "$f" bin/codex-call
  done
  for f in test/fixtures/contract-enum-bad/*.swift; do         # real contract, broken CODE (check E)
    expect_rejected_by_own_check "$f" references/codex-call-contract.md "$f"
  done
  # 檢查 F 的抽取本身（#71）：一個小的 Swift 檔把每一種讀取寫法、與每一種「長得像但不是 meta 讀取」的
  # 寫法各放一次，抽出的欄位必須恰好是下面這一串；另外幾個檔各放一個抽取跟不下去的用法，必須被拒絕
  # 而不是略過。
  want="alias_copy alias_unwrap call_direct call_nilcheck closure_named closure_shorthand interpolated optional_chain param_labelled param_positional top_level"
  got="$(bash test/lint-contract-enumerations.sh --meta-reads test/fixtures/contract-enum-meta-forms.swift 2>&1 | cut -f1 | tr '\n' ' ' | sed 's/ $//')"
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
  [ "$rc" -eq 0 ] && echo "lint-contract-enumerations selftest ok: every bad fixture rejected by its own check, check F extraction as expected, real contract accepted"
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
def swift_views(src):
    """Two same-length views of the Swift source (offsets and line numbers preserved):
    code — comments blanked, so a `meta["x"]` written in a comment is not a read;
    skel — comments AND string-literal text blanked, interpolation code kept: brackets, commas and
           names inside a string can no longer confuse the structure matching below, while a read
           inside "\\(meta["x"] ?? "")" is still seen."""
    n = len(src); code = list(src); skel = list(src)
    def blank(buf, a, b):
        for k in range(a, min(b, n)):
            if buf[k] != '\n': buf[k] = ' '
    def scan_string(i):                      # src[i] opens a string; returns the index past its close
        q = '"""' if src.startswith('"""', i) else '"'
        j = seg = i + len(q)
        while j < n and not src.startswith(q, j) and (len(q) == 3 or src[j] != '\n'):
            if src.startswith('\\(', j):
                blank(skel, seg, j + 2)
                j = scan_code(j + 2, True)
                blank(skel, j - 1, j)        # the interpolation's own closing paren
                seg = j
            elif src[j] == '\\': j += 2
            else: j += 1
        blank(skel, seg, j)
        return min(n, j + len(q))
    def scan_code(i, in_interpolation):      # returns past the `)` closing an interpolation, else EOF
        depth = 0
        while i < n:
            c = src[i]
            if c == '"': i = scan_string(i)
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

def func_body(name):
    """Body of `func <name>(` in the Swift script, up to the next top-level `func `/`// MARK`/`struct`/`enum` line."""
    m = re.search(r'^func %s\(' % re.escape(name), S, re.M)
    if not m: return ""
    rest = S[m.end():]
    n = re.search(r'^(func |// MARK|struct |enum |let |var )', rest, re.M)
    return rest[:n.start()] if n else rest

def print_tokens(body):
    """Literal stdout prefixes: every string literal inside a print(...) call — including the
    branches of `print(cond ? "A" : "B")` (round 11's force-reap token is exactly that shape; a
    regex anchored on `print("` silently extracted nothing and passed) — trimmed to the text
    before the first \\( interpolation."""
    out = set()
    for m in re.finditer(r'^[^\n]*\bprint\((.*)\)[^\n]*$', body, re.M):
        for lit in re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1)):
            pre = re.split(r'\\\(', lit)[0].strip()
            if pre: out.add(pre)
    return out

def die_messages(body):
    """die("…") literals with interpolations collapsed to …"""
    out = []
    for m in re.finditer(r'die\("((?:[^"\\]|\\.)*)"', body):
        lit = re.sub(r'\\\([^)]*\)', '…', m.group(1))
        out.append(lit)
    return out

# ---------- A: stdout tokens per function → per section ----------
sec_map = {
    "doPoll":      r'^### `--poll <id>`',
    "doAbort":     r'^### `--abort <id>`',
    "doForceReap": r'^### `--force-reap <id>`',
}
for fn, hre in sec_map.items():
    sec = section(hre)
    if sec is None: err("A", f"contract has no section matching {hre}"); continue
    for tok in sorted(print_tokens(func_body(fn))):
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
        code_text = S
        for phrase in re.findall(r'`([^`]+)`', m.group(1)):
            if phrase.startswith('--'): continue          # flag names, not answers
            parts = [re.escape(p.strip()) for p in phrase.split('…') if p.strip()]
            if not parts: continue
            pat = r'.*?'.join(parts)
            if not re.search(pat, code_text, re.S):
                err("B", f"§2 exit-1 list names `{phrase}` but no die/log string in {code_path} matches it")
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
    for fn in ("doPoll", "doAbort", "doForceReap", "resolveRun", "refuseIfUntrusted"):
        for msg in die_messages(func_body(fn)):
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
    rows = [l for l in ab.splitlines() if l.startswith('| ') and not l.startswith('| 情況')]
    m = re.search(r'上表封閉（([一二三四五六七八九十\d]+)列）', ab)
    if not m: err("C", "`--abort` table has no 「上表封閉（N 列）」 sentence")
    elif cn2int(m.group(1)) != len(rows):
        err("C", f"`--abort` table has {len(rows)} data rows but the text says 「{m.group(1)}列」")

# ---------- D: §6 harm enumeration cardinality ----------
s6 = section(r'^## 6\. ')
if s6 is None: err("D", "no `## 6.` section")
else:
    bl = next((l for l in s6.splitlines() if '寫得到 base 者可以' in l), None)
    if bl is None: err("D", "§6 has no 「寫得到 base 者可以」 bullet")
    else:
        items = sorted({int(x) for x in re.findall(r'\((\d)\) ', bl)})
        lead = re.search(r'封閉列舉([一二三四五六七八九十\d]+)項', bl)
        tail = re.search(r'以上([一二三四五六七八九十\d]+)項為封閉列舉', bl)
        n = len(items)
        if items != list(range(1, n+1)): err("D", f"§6 items are not 1..n: {items}")
        if not lead: err("D", "§6 bullet has no lead-in 「封閉列舉 N 項」")
        elif cn2int(lead.group(1)) != n: err("D", f"§6 lead-in says {lead.group(1)} items, bullet lists {n}")
        if not tail: err("D", "§6 bullet has no closing 「以上 N 項為封閉列舉」")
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
