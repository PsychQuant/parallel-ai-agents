#!/usr/bin/env python3
"""codex-call 與官方 Codex 協定的一致性檢查（#123）。維護者工具；每日排程見 .github/workflows/codex-protocol.yml。

從官方原始碼抽出四份清單——請求欄位、SSE 事件、token 更新的欄位、service tier 的線路值——再從
bin/codex-call 抽出同樣四份，做集合比對。官方有、codex-call 沒有的，就是差異；反過來是允許的。
第二個基準 codex-plugin-cc 講的是本機 `codex app-server` 的 JSON-RPC，不是 Responses API，所以先用
下面的 APP_SERVER 對照表翻成同一組名稱再比；對照表裡沒有的名稱一律算差異。

用法：
  codex-protocol-conformance.py latest
      印兩行 `codex=<tag>`、`plugin=<tag>`：兩個官方 repo 最新的正式版 tag。
  codex-protocol-conformance.py check [--codex-ref TAG] [--plugin-ref TAG] [--cache DIR]
      比對並把報告（Markdown）印到 stdout。沒給 tag 就用最新的；官方檔案每個版本只下載一次，放在 DIR。
      exit 0 = 沒有差異；3 = 有差異；1 = 沒有比成（下載失敗、抽取失敗），這時 stdout 是空的。
  codex-protocol-conformance.py open-issue REPORT
      把有差異的報告開成 issue，印 `issue=<號碼>`；已經有開著的報告時不開第二張（差異不同就留言）。

抽取靠官方檔案目前的寫法。寫法或檔案位置變了，這裡以 exit 1 停下並說出找不到什麼，不會印出空清單。
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODEX_CALL = HERE.parent / "bin" / "codex-call"
CODEX_CALL_NAME = "plugins/parallel-ai-agents/bin/codex-call"
ACCEPTED_NAME = "plugins/parallel-ai-agents/test/codex-protocol-accepted.json"

CODEX_REPO, CODEX_TAG = "openai/codex", "rust-v"
PLUGIN_REPO, PLUGIN_TAG = "openai/codex-plugin-cc", "v"
REQUEST_RS = "codex-rs/codex-api/src/common.rs"
EVENTS_RS = "codex-rs/codex-api/src/sse/responses.rs"
REFRESH_RS = "codex-rs/login/src/oauth/client.rs"
TIER_RS = "codex-rs/protocol/src/config_types.rs"
PLUGIN_FILES = ["plugins/codex/scripts/lib/codex.mjs", "plugins/codex/scripts/lib/app-server.mjs"]

TITLE = "codex-call 與官方 Codex 協定有差異"

# 每份清單至少要有的項目。少了任何一個，代表抽取壞了（或官方改了寫法），不是「官方不再送」。
# 兩邊都查：codex-call 改寫到這裡認不得時也要停下，而不是回報一堆假差異。
REQUIRED = {
    "request": {"model", "input", "reasoning.effort", "text.format.schema"},
    "event": {"error", "response.output_text.delta", "response.failed", "response.completed"},
    "refresh": {"grant_type", "client_id", "refresh_token"},
    "tier": {"priority"},
}

# codex-plugin-cc 的 app-server 名稱 → codex-call 那一邊的名稱。
APP_SERVER = {
    "thread/start.model": "request:model",
    "thread/resume.model": "request:model",
    "turn/start.model": "request:model",
    "turn/start.input": "request:input",
    "turn/start.effort": "request:reasoning.effort",
    "turn/start.outputSchema": "request:text.format.schema",
    "turn/started": "event:response.created",
    "item/started": "event:response.output_item.added",
    "item/completed": "event:response.output_item.done",
    "turn/completed": "event:response.completed",
    "error": "event:error",
}
# 只存在於本機 app-server 的東西（連線、執行緒簿記、工作目錄、沙盒與核准、登入狀態查詢），不會送到後端。
# 逐項列出而不寫「thread/start 的全部欄位」：官方在同一個方法上新增的欄位要被看見。
APP_SERVER.update(dict.fromkeys("""
    initialize initialize.clientInfo initialize.capabilities initialized
    thread/start thread/start.cwd thread/start.approvalPolicy thread/start.sandbox thread/start.serviceName
    thread/start.ephemeral
    thread/resume thread/resume.threadId thread/resume.cwd thread/resume.approvalPolicy thread/resume.sandbox
    thread/name/set thread/name/set.threadId thread/name/set.name
    thread/list thread/list.cwd thread/list.limit thread/list.sortKey thread/list.sourceKinds thread/list.searchTerm
    turn/start turn/start.threadId turn/interrupt turn/interrupt.threadId turn/interrupt.turnId
    review/start review/start.threadId review/start.delivery review/start.target
    account/read account/read.refreshToken config/read config/read.includeLayers config/read.cwd
    externalAgentConfig/import externalAgentConfig/import/completed
    thread/started thread/name/updated
""".split()))


class Broken(Exception):
    """沒有比成。訊息說出是哪個檔、找不到什麼。"""


# ── 讀原始碼 ──────────────────────────────────────────────────────────────────

COMMENT = r'//[^\n]*|/\*.*?\*/'
STRING = r'"(?:\\.|[^"\\])*"'
TOKENS = {
    ".rs": re.compile(COMMENT + r'|\bb?r(?P<h>#*)".*?"(?P=h)|' + STRING + r"|'(?:\\[^\n']+|\\'|[^\\'\n])'", re.S),
    ".mjs": re.compile(COMMENT + "|" + STRING + r"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`", re.S),
    "": re.compile(COMMENT + "|" + STRING, re.S),   # codex-call（Swift）
}
LITERAL = re.compile(r'"_*"')


def blank(m):
    t = m.group(0)
    if t[0] == "/":
        return re.sub(r"[^\n]", " ", t)
    return t[0] + re.sub(r"[^\n]", "_", t[1:-1]) + t[-1]


class Source:
    """一個檔的原文，加上一份同長度的副本 `mask`：註解換成空白、字串內容換成底線。
    括號與關鍵字在副本上找（註解與字串裡的不算數），字面值再回原文同一個位置取。"""

    def __init__(self, path, text, name):
        self.text, self.name = text, name
        self.mask = TOKENS[Path(path).suffix].sub(blank, text)

    def fail(self, what):
        raise Broken(f"{self.name}：{what}")

    def find(self, pattern, what, start=0):
        m = re.compile(pattern).search(self.mask, start)
        return m if m else self.fail(f"找不到 {what}")

    def inside(self, start, opener):
        """start 起第一個 opener 與它的對應括號之間的範圍。"""
        depth, first = 0, self.mask.find(opener, start)
        if first >= 0:
            for i in range(first, len(self.mask)):
                depth += (self.mask[i] in "([{") - (self.mask[i] in ")]}")
                if depth == 0:
                    return first + 1, i
        return self.fail(f"第 {self.line(start)} 行之後的 {opener} 沒有對應的括號")

    def split(self, a, b, angle=False):
        """[a, b) 依最外層的逗號切開。angle：`<…>` 也算括號（Rust 的型別）。"""
        depth, start = 0, a
        opens, closes = "([{" + "<" * angle, ")]}" + ">" * angle
        for i in range(a, b):
            depth += (self.mask[i] in opens) - (self.mask[i] in closes)
            if self.mask[i] == "," and depth == 0:
                yield start, i
                start = i + 1
        if self.mask[start:b].strip():
            yield start, b

    def value(self, m, group=0):
        """遮罩上比對到的字串字面值，回原文取內容。"""
        return self.text[m.start(group) + 1:m.end(group) - 1]

    def literals(self, a, b):
        return [(self.value(m), self.line(m.start())) for m in LITERAL.finditer(self.mask, a, b)]

    def line(self, pos):
        return self.text.count("\n", 0, pos) + 1


# 以下每個抽取函式都回傳 {名稱: 行號}

# ── 官方 Codex（Rust）─────────────────────────────────────────────────────────

def rust_struct(name):
    return r"((?:#\[[^\]]*\]\s*)*)(?:pub(?:\([^)]*\))?\s+)?\bstruct\s+%s\b[^{};(]*\{" % name


def rust_fields(src, name, prefix=""):
    """struct 序列化後的欄位名；欄位的型別是同一個檔裡的 struct 時，往下展開成 `a.b`。"""
    head = src.find(rust_struct(name), f"struct {name}")
    if "rename_all" in src.text[head.start():head.end()]:
        src.fail(f"struct {name} 用了 rename_all，本工具沒有處理")
    a, b = src.inside(head.end() - 1, "{")
    out = {}
    for start, end in src.split(a, b, angle=True):
        serde = ""
        while re.compile(r"\s*#").match(src.mask, start, end):
            _, close = src.inside(start, "[")
            serde += src.text[start:close]
            start = close + 1
        m = re.compile(r"\s*(?:pub(?:\([^)]*\))?\s+)?(?:r#)?(\w+)\s*:").match(src.mask, start, end)
        if not m:
            src.fail(f"第 {src.line(start)} 行：看不懂 struct {name} 的這個欄位")
        if re.search(r"\bflatten\b|\brename\s*\(", serde):
            src.fail(f"struct {name} 的 {m.group(1)} 用了 flatten 或 rename(…)，本工具沒有處理")
        if re.search(r"\bskip(?:_serializing)?\b", serde):
            continue
        renamed = re.search(r'\brename\s*=\s*"([^"]+)"', serde)
        field = prefix + (renamed.group(1) if renamed else m.group(1))
        out[field] = src.line(m.start(1))
        for word in re.findall(r"\w+", src.mask[m.end():end]):
            if re.search(rust_struct(word), src.mask):
                out.update(rust_fields(src, word, field + "."))
    return out


ONLY_LOGS = re.compile(r"\s*(?:(?:trace|debug)!\s*\((?:[^()]|\([^()]*\))*\)\s*;?\s*)*")


def rust_events(src):
    """process_responses_event 真的有處理的事件（只寫一行 log 的不算），加上別處拿來和 kind 比對的事件。"""
    fn = src.find(r"\bfn process_responses_event\b", "fn process_responses_event")
    match = src.find(r"\bmatch event\.kind\.as_str\(\)", "match event.kind.as_str()", fn.end())
    i, end = src.inside(match.end(), "{")
    out = {}
    while True:
        arrow = src.mask.find("=>", i, end)
        if arrow < 0:
            break
        body = re.compile(r"\s*").match(src.mask, arrow + 2).end()
        if src.mask[body] == "{":
            a, b = src.inside(body, "{")
        else:
            a, b = next(src.split(body, end))
        if not ONLY_LOGS.fullmatch(src.mask, a, b):
            out.update(src.literals(i, arrow))
        i = b + 1
    tests = re.search(r"#\[cfg\(test\)\]\s*mod\s+\w+\s*\{", src.mask)
    for m in re.compile(r'\bkind(?:\(\))?\s*[!=]=\s*("_*")').finditer(src.mask, 0, tests.start() if tests else len(src.mask)):
        out.setdefault(src.value(m, 1), src.line(m.start(1)))
    return out


def rust_refresh(src):
    a, b = src.inside(src.find(r"\bfn refresh\b", "fn refresh").end(), "{")
    return {src.value(m, 1): src.line(m.start(1)) for m in re.compile(r'\(\s*("_*")\s*,').finditer(src.mask, a, b)}


def rust_tiers(src):
    a, b = src.inside(src.find(r"\bfn request_value\b", "fn request_value").end(), "{")
    return {src.value(m, 1): src.line(m.start(1)) for m in re.compile(r'=>\s*("_*")').finditer(src.mask, a, b)}


# ── codex-plugin-cc（JavaScript）──────────────────────────────────────────────

def cases(src, a, b):
    """switch 本體裡每個 case 的（字面值們, 有沒有做事）。連續的 case 共用後面那一段。JS 與 Swift 共用。"""
    marks = [m for m in re.compile(r"\bcase\b[^:]*:|\bdefault\s*:").finditer(src.mask, a, b)
             if sum((c in "([{") - (c in ")]}") for c in src.mask[a:m.start()]) == 0]
    names = []
    for m, after in zip(marks, [n.start() for n in marks[1:]] + [b]):
        names += src.literals(m.start(), m.end())
        body = src.mask[m.end():after].strip()
        if body:
            yield names, body.rstrip(";") != "break"
            names = []


def js_keys(src, a, b):
    for start, end in src.split(a, b):
        m = re.compile(r"\s*(\w+)\s*(?::|$)").match(src.mask[:end], start)
        yield (m.group(1), src.line(m.start(1))) if m else src.fail(f"第 {src.line(start)} 行：看不懂這個請求欄位")


def js_app_server(src):
    """送出的方法與欄位（`方法`、`方法.欄位`），以及處理的通知。"""
    out = {}
    for m in re.compile(r'\.(?:request|notify)\(\s*("_*")\s*,?\s*').finditer(src.mask):
        method = src.value(m, 1)
        out.setdefault(method, src.line(m.start(1)))
        span = None
        builder = re.compile(r"(\w+)\(").match(src.mask, m.end())
        if src.mask[m.end()] == "{":
            span = src.inside(m.end(), "{")
        elif builder:   # request("m", buildParams(…))：欄位在那個函式回傳的物件裡
            fn = src.find(r"\bfunction %s\b" % builder.group(1), f"function {builder.group(1)}")
            body, _ = src.inside(src.inside(fn.end(), "(")[1], "{")
            span = src.inside(src.find(r"\breturn\s*\{", f"{builder.group(1)} 回傳的物件", body).start(), "{")
        for key, line in js_keys(src, *span) if span else ():
            out.setdefault(f"{method}.{key}", line)
    for m in re.compile(r"\bswitch \(message\.method\)").finditer(src.mask):
        for names, handled in cases(src, *src.inside(m.end(), "{")):
            for name, line in names if handled else ():
                out.setdefault(name, line)
    for m in re.compile(r'\bmessage\.method\s*===\s*(?:("_*")|(\w+))').finditer(src.mask):
        if m.group(1):
            out.setdefault(src.value(m, 1), src.line(m.start()))
        else:
            const = src.find(r'\bconst %s\s*=\s*("_*")' % m.group(2), f"const {m.group(2)}")
            out.setdefault(src.value(const, 1), src.line(m.start()))
    return out


# ── codex-call（Swift）────────────────────────────────────────────────────────

def swift_dict(src, a, b, prefix=""):
    """字典字面值的 key；值也是字典就往下展開成 `a.b`，陣列不展開。"""
    out = {}
    for start, end in src.split(a, b):
        m = re.compile(r'\s*("_*")\s*:\s*').match(src.mask, start, end)
        if not m:
            src.fail(f"第 {src.line(start)} 行：看不懂這個字典項目")
        out[prefix + src.value(m, 1)] = src.line(m.start(1))
        out.update(swift_value(src, m.end(), prefix + src.value(m, 1)))
    return out


def swift_value(src, pos, name):
    if src.mask[pos] == "[":
        a, b = src.inside(pos, "[")
        if re.compile(r'\s*"_*"\s*:').match(src.mask, a, b):
            return swift_dict(src, a, b, name + ".")
    return {}


def codex_call_usage(src):
    """{清單名: ({名稱: 行號}, 所在的函式, 函式的行號)}"""
    def func(name):
        m = src.find(r"\bfunc %s\(" % name, f"func {name}")
        return m, src.inside(src.inside(m.end() - 1, "(")[1], "{")

    build, (a, b) = func("buildRequestBody")
    literal = src.find(r"\bvar body\b[^=]*=\s*", "buildRequestBody 的 var body = […]", a)
    request = swift_dict(src, *src.inside(literal.end(), "["))
    for m in re.compile(r'\bbody\[("_*")\]\s*=\s*').finditer(src.mask, a, b):
        request[src.value(m, 1)] = src.line(m.start(1))
        request.update(swift_value(src, m.end(), src.value(m, 1)))

    tier = src.find(r"\bswitch serviceTier\.lowercased\(\)", "switch serviceTier.lowercased()", a)
    returns = re.compile(r'\breturn ("_+")').finditer(src.mask, *src.inside(tier.end(), "{"))
    tiers = {src.value(m, 1): src.line(m.start(1)) for m in returns}

    process, (a, _) = func("processEvent")
    switch = src.find(r"\bswitch type\b", "processEvent 的 switch type", a)
    events = {n: line for names, handled in cases(src, *src.inside(switch.end(), "{")) if handled for n, line in names}

    refresh, _ = func("refreshIfNeeded")
    post = src.find(r"\burl: TOKEN_URL, fields: ", "httpFormPost(url: TOKEN_URL, fields: […])", refresh.end())
    return {
        "request": (request, "buildRequestBody", src.line(build.start())),
        "event": (events, "processEvent", src.line(process.start())),
        "refresh": (swift_dict(src, *src.inside(post.end(), "[")), "refreshIfNeeded", src.line(refresh.start())),
        "tier": (tiers, "buildRequestBody", src.line(tier.start())),
    }


# ── 比對與報告 ────────────────────────────────────────────────────────────────

def checked(kind, found, name):
    """清單進報告之前的檢查：該有的都在，而且每個名稱都是單純的識別字（報告會變成公開的 issue）。"""
    lost = REQUIRED[kind] - set(found)
    if lost:
        raise Broken(f"{name}：{kind} 清單少了 {', '.join(sorted(lost))}——抽取程式認不得現在的寫法")
    for item in found:
        if not re.fullmatch(r"[A-Za-z0-9_./-]{1,120}", item):
            raise Broken(f"{name}：{kind} 清單裡有不是識別字的名稱 {item!r}")
    return found


def load(repo, ref, path, args):
    """官方檔案的一個版本只下載一次：先看 cache，沒有才讀網路。"""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", ref):
        raise Broken(f"不是 tag 的名稱：{ref!r}")
    local = Path(args.cache) / repo / ref / path
    if not local.is_file():
        url = f"{args.raw_base}/{repo}/{ref}/{path}"
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                data = response.read()
        except OSError as e:
            raise Broken(f"讀不到 {url}（{e}）——檔案搬家的話，改本工具開頭的路徑")
        local.parent.mkdir(parents=True, exist_ok=True)
        partial = local.with_name(local.name + ".partial")
        partial.write_bytes(data)
        os.replace(partial, local)
    return Source(path, local.read_text(encoding="utf-8"), f"{repo}@{ref} {path}")


def compare(args):
    """[(差異, 官方位置, codex-call 位置)]、只在 codex-call 有的名稱"""
    call = Source("codex-call", Path(args.codex_call).read_text(encoding="utf-8"), CODEX_CALL_NAME)
    ours = codex_call_usage(call)
    for kind, (found, _, _) in ours.items():
        checked(kind, found, CODEX_CALL_NAME)

    def link(repo, ref, path, line):
        return f"[{path}#L{line}](https://github.com/{repo}/blob/{ref}/{path}#L{line})"

    def site(kind):
        _, func, line = ours[kind]
        return f"`{CODEX_CALL_NAME}` L{line} `{func}`"

    rows, extra = {}, []
    for kind, path, extract in (("request", REQUEST_RS, lambda s: rust_fields(s, "ResponsesApiRequest")),
                                ("event", EVENTS_RS, rust_events),
                                ("refresh", REFRESH_RS, rust_refresh),
                                ("tier", TIER_RS, rust_tiers)):
        src = load(CODEX_REPO, args.codex_ref, path, args)
        official, have = checked(kind, extract(src), src.name), ours[kind][0]
        for name in sorted(set(official) - set(have)):
            rows[f"{kind}:{name}"] = (link(CODEX_REPO, args.codex_ref, path, official[name]), site(kind))
        extra += [f"{kind}:{name}" for name in sorted(set(have) - set(official))]

    used = {}
    for path in PLUGIN_FILES:
        for name, line in js_app_server(load(PLUGIN_REPO, args.plugin_ref, path, args)).items():
            used.setdefault(name, link(PLUGIN_REPO, args.plugin_ref, path, line))
    lost = {"turn/start.input", "turn/completed"} - set(used)
    if lost:
        raise Broken(f"{PLUGIN_REPO}@{args.plugin_ref}：抽出的清單少了 {', '.join(sorted(lost))}")
    for name in sorted(used):
        target = APP_SERVER.get(name, f"app-server:{name}")
        if target is None:
            continue
        kind, _, wire = target.partition(":")
        if not re.fullmatch(r"[A-Za-z0-9_./-]{1,120}", name):
            raise Broken(f"{PLUGIN_REPO}：不是識別字的名稱 {name!r}")
        if kind == "app-server":
            rows[target] = (used[name], "對照表 `APP_SERVER` 裡沒有這個名稱")
        elif wire not in ours[kind][0]:
            rows.setdefault(target, (used[name], site(kind)))
    return rows, extra


def load_accepted(path):
    accepted = json.loads(Path(path).read_text(encoding="utf-8"))
    for key, reason in accepted.items():
        if not isinstance(reason, str) or not reason.strip():
            raise Broken(f"{path}：{key} 沒有寫理由")
    return accepted


def check(args):
    args.codex_ref = args.codex_ref or latest(CODEX_REPO, CODEX_TAG)
    args.plugin_ref = args.plugin_ref or latest(PLUGIN_REPO, PLUGIN_TAG)
    rows, extra = compare(args)
    accepted = load_accepted(args.accepted)
    for key in sorted(set(accepted) - set(rows)):
        print(f"{key} 已經不是差異，可以從 {ACCEPTED_NAME} 移除", file=sys.stderr)
    left = {key: rows[key] for key in sorted(rows) if key not in accepted}
    versions = f"codex {args.codex_ref}、codex-plugin-cc {args.plugin_ref}"
    names = "、".join(f"`{x}`" for x in extra) or "無"
    known = [f"- `{key}`：{accepted[key]}" for key in sorted(set(accepted) & set(rows))]
    notes = (f"只在 codex-call 有的（允許）：{names}\n\n"
             "已記下不適用的差異：" + ("\n\n" + "\n".join(known) if known else "無"))
    if not left:
        print(f"# codex-call 與官方 Codex 協定沒有差異（{versions}）\n\n{notes}")
        return 0
    digest = hashlib.sha256("\n".join(left).encode()).hexdigest()[:16]
    table = "\n".join(f"| `{key}` | {official} | {mine} |" for key, (official, mine) in left.items())
    print(f"""# {TITLE}（{versions}）
## Problem

`bin/codex-call` 直接講後端的協定。官方 client 會送的欄位、會處理的事件，它都要能送、能處理（#123）。每日檢查用程式抽出兩邊的清單、做集合比對，下面 {len(left)} 項官方有、codex-call 沒有。

| 差異 | 官方位置 | codex-call 位置 |
|---|---|---|
{table}

## Type

feature

## Expected

每一項二選一：

- 在 `bin/codex-call` 補上（送出這個欄位、或處理這個事件），附測試與 CHANGELOG；
- 不適用時，在 `{ACCEPTED_NAME}` 加一筆 `"<差異>": "<理由>"`。官方 `codex-plugin-cc` 的新名稱（`app-server:` 開頭）若有對應，改 `test/codex-protocol-conformance.py` 的 `APP_SERVER`。

完成的判準：在 `plugins/parallel-ai-agents` 執行 `python3 test/codex-protocol-conformance.py check --codex-ref {args.codex_ref} --plugin-ref {args.plugin_ref}`，結束碼是 0。

## Actual

上表各項 codex-call 都沒有。

{notes}

## Impact

官方一旦依賴其中任何一項，codex-call 的呼叫會以看不出原因的方式失敗，也會經 vendored 的副本傳到 codex-pro。

<!-- codex-protocol-diff:{digest} -->""")
    return 3


def latest(repo, prefix):
    """最新的正式版 tag。預覽版（-alpha、-beta）不算。"""
    listed = subprocess.run(["git", "ls-remote", "--tags", "--refs", f"https://github.com/{repo}"],
                            stdout=subprocess.PIPE, text=True, timeout=120, check=True,
                            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}).stdout
    found = re.findall(r"refs/tags/%s(\d+)\.(\d+)\.(\d+)$" % re.escape(prefix), listed, re.M)
    if not found:
        raise Broken(f"{repo} 沒有 {prefix}X.Y.Z 形式的 tag")
    return prefix + ".".join(max(found, key=lambda v: tuple(map(int, v))))


# ── 開 issue ──────────────────────────────────────────────────────────────────

def gh(*args):
    return subprocess.run(["gh", "issue", *args], stdout=subprocess.PIPE, text=True, timeout=120, check=True).stdout


def open_issue(path):
    title, _, body = Path(path).read_text(encoding="utf-8").partition("\n")
    marker = re.search(r"<!-- codex-protocol-diff:[0-9a-f]+ -->", body)
    if not title.startswith(f"# {TITLE}") or not marker:
        raise Broken(f"{path} 不是有差異的報告")
    # 只認這個 workflow 自己（github-actions）開的 issue 與留言：任何人都能在公開 repo 貼上同樣的標記。
    issues = json.loads(gh("list", "--state", "open", "--app", "github-actions", "--limit", "200",
                           "--json", "number,title,body,comments"))
    mine = [i for i in issues if i["title"].startswith(TITLE)]
    for issue in mine:
        said = [issue["body"]] + [c["body"] for c in issue["comments"]
                                  if c["author"]["login"] in ("github-actions", "github-actions[bot]")]
        if any(marker.group(0) in text for text in said):
            print(f"同樣的差異已經在 #{issue['number']}", file=sys.stderr)
            return
    if mine:
        gh("comment", str(mine[0]["number"]), "--body", f"差異變了：{title[2:]}\n{body}")
        print(f"差異和 #{mine[0]['number']} 上的不同，已留言", file=sys.stderr)
        return
    url = gh("create", "--title", title[2:], "--body", body).strip()
    number = re.fullmatch(r"https://\S+/issues/(\d+)", url)
    if not number:
        raise Broken(f"gh 沒有回傳 issue 的網址：{url!r}")
    print(f"issue={number.group(1)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("latest")
    p = commands.add_parser("check")
    p.add_argument("--codex-ref")
    p.add_argument("--plugin-ref")
    p.add_argument("--cache", default=str(Path.home() / ".cache" / "codex-protocol"))
    p.add_argument("--raw-base", default="https://raw.githubusercontent.com")
    p.add_argument("--codex-call", default=str(CODEX_CALL))
    p.add_argument("--accepted", default=str(HERE / "codex-protocol-accepted.json"))
    commands.add_parser("open-issue").add_argument("report")
    args = parser.parse_args()
    try:
        if args.command == "latest":
            print(f"codex={latest(CODEX_REPO, CODEX_TAG)}\nplugin={latest(PLUGIN_REPO, PLUGIN_TAG)}")
        elif args.command == "open-issue":
            open_issue(args.report)
        else:
            return check(args)
    except (Broken, OSError, subprocess.SubprocessError, ValueError) as e:
        print(f"codex-protocol-conformance: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
