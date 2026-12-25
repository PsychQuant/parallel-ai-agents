#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""codex-call 與官方 Codex 協定的一致性檢查（#123）。維護者工具；每日排程見 .github/workflows/codex-protocol.yml。

從官方原始碼抽出四份清單——請求欄位、串流事件、token 更新（欄位與內容格式）、service tier 的線路值——再從
bin/codex-call 抽出同樣四份，做集合比對。官方有、codex-call 沒有的，就是差異；反過來是允許的。
官方對 OpenAI 預設走 WebSocket，codex-call 走 HTTP SSE；只出現在 WebSocket 那條路的項目另列為 ws-request、ws-event。
第二個基準 codex-plugin-cc 講的是本機 `codex app-server` 的 JSON-RPC，不是 Responses API，所以先用
下面的 APP_SERVER 對照表翻成同一組名稱再比；對照表裡沒有的名稱一律算差異。

用法：
  codex-protocol-conformance.py latest
      印兩行 `codex=<tag>`、`plugin=<tag>`：兩個官方 repo 最新的正式版 tag。
  codex-protocol-conformance.py check [--codex-ref TAG] [--plugin-ref TAG] [--cache DIR]
      比對並把報告（Markdown）印到 stdout。沒給 tag 就用最新的；官方檔案每個版本只下載一次，放在 DIR。
      exit 0 = 沒有差異；3 = 有差異；1 = 沒有比成（下載失敗、抽取失敗），這時 stdout 是空的。
  codex-protocol-conformance.py open-issue REPORT
      把有差異的報告開成 issue 並鎖定，印 `issue=<號碼>`。開著的報告裡已經有的差異不再開；都有了就什麼都不寫。

抽取靠官方檔案目前的寫法。寫法或檔案位置變了，這裡以 exit 1 停下並說出看不懂什麼，不會略過它，也不會印出空清單：
一個認不得的寫法可能就是新的欄位或事件，略過它會變成「沒有差異」。
"""
import argparse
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
WEBSOCKET_RS = "codex-rs/codex-api/src/endpoint/responses_websocket.rs"
REFRESH_RS = "codex-rs/login/src/oauth/client.rs"
CHATGPT_RS = "codex-rs/login/src/auth/manager.rs"
TIER_RS = "codex-rs/protocol/src/config_types.rs"
PLUGIN_FILES = ["plugins/codex/scripts/lib/codex.mjs", "plugins/codex/scripts/lib/app-server.mjs"]

TITLE = "codex-call 與官方 Codex 協定有差異"

# 每份清單至少要有的項目。少了任何一個，代表抽取壞了（或官方改了寫法），不是「官方不再送」。
# 兩邊都查：codex-call 改寫到這裡認不得時也要停下，而不是回報一堆假差異。
REQUIRED = {
    "request": {"model", "input", "reasoning.effort", "text.format.schema"},
    "event": {"error", "response.output_text.delta", "response.failed", "response.completed"},
    "ws-request": {"model", "input"},
    "ws-event": {"error"},
    "refresh": {"grant_type", "client_id", "refresh_token"},
    "tier": {"priority"},
}

# 請求欄位的型別裡，內部不展開的：容器與任意 JSON、只有值的型別，以及 `input` 的項目。其他型別要嘛定義在同一個檔裡，
# 要嘛就是看不到它的內部欄位，見 compare()。
OPAQUE_TYPES = set("""Option Vec String HashMap Arc Value RawValue
    ReasoningEffortConfig ReasoningSummaryConfig PromptCacheTtl RequestCountry ResponseItem""".split())

# codex-plugin-cc 裡參數是變數、所以看不到欄位的方法。只列整個方法都在本機、不送後端的；其他方法這樣寫就停下。
APP_SERVER_OPAQUE = {"externalAgentConfig/import"}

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
LITERAL = r"""(?:"_*"|'_*')"""      # 遮罩上的字串字面值；JavaScript 兩種引號都有
CONST = r"[A-Z][A-Z0-9_]*"


def blank(m):
    t = m.group(0)
    if t[0] == "/":
        return re.sub(r"[^\n]", " ", t)
    return t[0] + re.sub(r"[^\n]", "_", t[1:-1]) + t[-1]


class Source:
    """一個檔的原文，加上一份同長度的副本 `mask`：註解換成空白、字串內容換成底線。
    括號與關鍵字在副本上找（註解與字串裡的不算數），字面值再回原文同一個位置取。"""

    def __init__(self, path, text, name, url=""):
        self.text, self.name, self.path, self.url = text, name, path, url
        self.unseen = {}   # 請求欄位 → 它的型別，內部欄位在別的檔裡、沒有展開
        self.mask = TOKENS[Path(path).suffix].sub(blank, text)

    def fail(self, what):
        raise Broken(f"{self.name}：{what}")

    def find(self, pattern, what, start=0, end=None):
        m = re.compile(pattern).search(self.mask, start, len(self.mask) if end is None else end)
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

    def split(self, a, b, angle=False, sep=","):
        """[a, b) 依最外層的逗號（或 sep）切開。angle：`<…>` 也算括號（Rust 的型別）。"""
        depth, start = 0, a
        opens, closes = "([{" + "<" * angle, ")]}" + ">" * angle
        for i in range(a, b):
            depth += (self.mask[i] in opens) - (self.mask[i] in closes)
            if self.mask[i] == sep and depth == 0:
                yield start, i
                start = i + 1
        if self.mask[start:b].strip():
            yield start, b

    def value(self, m, group=0):
        """遮罩上比對到的字串字面值，回原文取內容。"""
        return self.text[m.start(group) + 1:m.end(group) - 1]

    def named(self, a, b, what):
        """[a, b) 是一個字串字面值，或同一個檔裡的字串常數：回傳（它的值, 行號）。其他寫法停下。"""
        m = re.compile(r"\s*(%s|%s)\s*" % (LITERAL, CONST)).fullmatch(self.mask, a, b)
        const = m and m.group(1)[0] not in "\"'" and re.search(
            r"\bconst %s\s*(?::[^=;]*)?=\s*(%s)" % (m.group(1), LITERAL), self.mask)
        if not m or const is None:
            self.fail(f"第 {self.line(a + len(self.mask[a:b]) - len(self.mask[a:b].lstrip()))} 行：{what} "
                      f"`{' '.join(self.text[a:b].split())}` 不是字串，也不是這個檔裡的字串常數")
        return self.value(const or m, 1), self.line(m.start(1))

    def line(self, pos):
        return self.text.count("\n", 0, pos) + 1

    def link(self, line):
        return f"[{self.path}#L{line}]({self.url}#L{line})"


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
        for word in re.findall(r"\b[A-Z]\w*", src.mask[m.end():end]):
            if re.search(rust_struct(word), src.mask):
                out.update(rust_fields(src, word, field + "."))
            elif word not in OPAQUE_TYPES and not re.search(r"\b(?:enum|struct|type)\s+%s\b" % word, src.mask):
                src.unseen[field] = word
    return out


ONLY_LOGS = re.compile(r"\s*(?:(?:trace|debug)!\s*\((?:[^()]|\([^()]*\))*\)\s*;?\s*)*")


def rust_arms(src, a, b):
    """match 本體 [a, b) 的每一支：（樣式的範圍, 內容的範圍）。"""
    i = a
    while True:
        i = re.compile(r"[\s,]*").match(src.mask, i, b).end()
        arrow = src.mask.find("=>", i, b)
        if arrow < 0:
            return
        body = re.compile(r"\s*").match(src.mask, arrow + 2).end()
        span = src.inside(body, "{") if src.mask[body] == "{" else next(src.split(body, b))
        yield (i, arrow), span
        i = span[1] + (src.mask[body] == "{")


def rust_pattern(src, a, b):
    """match 的一支或 matches! 的樣式裡的事件名稱。`_`、`None` 與單純的變數接住其餘的全部，不是一個名稱；帶條件的看不懂。"""
    guard = re.compile(r"\bif\b").search(src.mask, a, b)
    for start, end in src.split(a, guard.start() if guard else b, sep="|"):
        some = re.compile(r"\s*Some\s*(?=\()").match(src.mask, start, end)
        if some:
            start, end = src.inside(some.end(), "(")
        word = src.mask[start:end].strip()
        if not word:
            continue
        if word == "None" or re.fullmatch(r"[a-z_]\w*", word):
            if guard:
                src.fail(f"第 {src.line(guard.start())} 行：用條件挑事件，看不出是哪些事件")
            continue
        yield src.named(start, end, "事件名稱")


KIND = r"\bkind\b(?:\(\))?(?:\s*\.\s*as_str\(\))?"
SUBJECT = r"[&*]*(?:\w+(?:\(\))?\s*\.\s*)*" + KIND      # `kind`、`event.kind()`、`self.kind.as_str()`……
KIND_PARAM = r"\s*kind\s*:\s*&\s*(?:'\w+\s+)?str\s*"

# `kind` 出現在這些地方不是在挑事件：欄位的宣告、取值的方法、換到同一個名字的變數（之後照樣看得到）、交給遙測
NOT_PICKING = re.compile("|".join((
    r"\bkind\s*:\s*String\b",
    r"\bfn kind\(&self\)\s*->\s*&str\s*\{\s*&self\.kind\s*\}",
    r"\blet kind\s*=\s*(?:%s|[\w.()\s]*\.map\(\w+::kind\))\s*;" % SUBJECT,
    r"\.\s*on_ws_text_event\s*\([^(){};]*\)",
)))


def rust_events(src):
    """這個檔有處理的事件：拿 `kind` 來 match、matches! 或比較的每一處。只寫一行 log 的 match 分支不算處理。
    `kind` 的每一次出現都要是認得的用法；有一處不是就停下，因為那裡可能用別的寫法挑事件。"""
    tests = re.search(r"#\[cfg\(test\)\]\s*mod\s+\w+\s*\{", src.mask)
    stop = tests.start() if tests else len(src.mask)

    def each(pattern):
        return re.compile(pattern).finditer(src.mask, 0, stop)

    found, known = [], [m.span() for m in NOT_PICKING.finditer(src.mask, 0, stop)]
    known += [src.inside(m.end(), "(") for m in each(r"\b(?:trace|debug|info|warn|error)!\s*(?=\()")]
    for m in each(r"\bmatch\s+%s\s*(?=\{)" % SUBJECT):
        known.append(m.span())
        for pattern, body in rust_arms(src, *src.inside(m.end(), "{")):
            if ONLY_LOGS.fullmatch(src.mask, *body):
                known.append((pattern[0], body[1]))
            else:
                found += rust_pattern(src, *pattern)
    for m in each(r"\bmatches!\s*\(\s*%s\s*(?=,)" % SUBJECT):
        known.append(m.span())
        _, *patterns = src.split(*src.inside(m.start(), "("))
        for pattern in patterns:
            found += rust_pattern(src, *pattern)
    for m in each(KIND + r"\s*[!=]=\s*[&*]*(?:Some\s*\(\s*)?([\w:.]+|%s)" % LITERAL):
        known.append(m.span())
        found.append(src.named(*m.span(1), "事件名稱"))
    for m in each(r"(%s|\b[\w:]+)\s*[!=]=\s*%s" % (LITERAL, SUBJECT)):
        known.append(m.span())
        found.append(src.named(*m.span(1), "事件名稱"))
    # 交給這個檔裡的函式，而且接它的參數也叫 kind：那個函式裡的用法照樣看得到
    for fn in each(r"\bfn\s+(\w+)\s*(?:<[^()]*>)?\s*(?=\()"):
        params = [src.mask[slice(*p)] for p in src.split(*src.inside(fn.end(), "("), angle=True)]
        at = [i for i, p in enumerate(params) if re.fullmatch(KIND_PARAM, p)]
        if at:
            known.append(src.inside(fn.end(), "("))
            for call in each(r"(?<!fn )\b%s\s*(?=\()" % fn.group(1)):
                args = list(src.split(*src.inside(call.end(), "(")))
                known += [args[i] for i in at if i < len(args) and re.fullmatch(r"\s*%s\s*" % SUBJECT, src.mask[slice(*args[i])])]
    for m in each(r"\bkind\b"):
        if not any(a <= m.start() < b for a, b in known):
            src.fail(f"第 {src.line(m.start())} 行：看不懂這裡怎麼用事件的 `kind`")
    out = {}
    for name, line in found:
        out.setdefault(name, line)
    return out


def rust_refresh(src, omitted):
    """token 更新送出的欄位。omitted：呼叫端傳 None 的欄位，它們的 `if let Some(…)` 不會成立。"""
    fn = src.find(r"\bfn refresh\b", "fn refresh")
    a, b = src.inside(fn.end(), "{")
    var = src.find(r"\blet mut (\w+) = vec!\s*(?=\[)", "fn refresh 的 let mut … = vec![…]", a, b)
    pairs = list(src.split(*src.inside(var.end(), "[")))
    for m in re.compile(r"\b%s\b" % var.group(1)).finditer(src.mask, var.end(), b):
        push = re.compile(r"\.push\s*(?=\()").match(src.mask, m.end(), b)
        if push:
            pairs.append(src.inside(push.end(), "("))
        elif src.mask[m.start() - 1] != "&":
            src.fail(f"第 {src.line(m.start())} 行：看不懂這裡怎麼用 {var.group(1)}")
    blocks = [src.inside(m.end(), "{") for field in omitted
              for m in re.compile(r"\bif let Some\(\w+\) = grant\.%s\s*(?=\{)" % field).finditer(src.mask, a, b)]
    out = {}
    for start, end in pairs:
        if any(x <= start < y for x, y in blocks):
            continue
        if src.mask[start:end].strip()[:1] != "(":
            src.fail(f"第 {src.line(start)} 行：看不懂 fn refresh 的這個欄位")
        name, line = src.named(*next(src.split(*src.inside(start, "("))), "欄位名稱")
        out[name] = line
    return out


def rust_chatgpt_refresh(src):
    """ChatGPT 登入怎麼呼叫上面那個函式：（內容格式與行號, 傳 None 的欄位）。同一個函式也給別種登入用，那些不比。"""
    a, b = src.inside(src.find(r"\bfn request_chatgpt_token_refresh\b", "fn request_chatgpt_token_refresh").end(), "{")
    encoding = src.find(r"\bencoding:\s*TokenEncoding::(Json|Form)\b", "encoding: TokenEncoding::Json 或 Form", a, b)
    grant = src.find(r"\bRefreshTokenGrant\s*(?=\{)", "RefreshTokenGrant { … }", a, b)
    omitted = re.findall(r"\b(\w+):\s*None\b", src.mask[slice(*src.inside(grant.end(), "{"))])
    content_type = {"Json": "application/json", "Form": "application/x-www-form-urlencoded"}[encoding.group(1)]
    return {content_type: src.line(encoding.start())}, omitted


def rust_tiers(src):
    fn = src.find(r"\bfn request_value\b", "fn request_value")
    a, b = src.inside(fn.end(), "{")
    body = src.inside(src.find(r"\bmatch self\s*(?=\{)", "fn request_value 的 match self", a, b).end(), "{")
    return dict(src.named(*value, "service tier 的線路值") for _, value in rust_arms(src, *body))


# ── codex-plugin-cc（JavaScript）──────────────────────────────────────────────

def cases(src, a, b):
    """switch 本體裡有做事的 case 的（字面值, 行號）。連續的 case 共用後面那一段；只有 break 的不算。JS 與 Swift 共用。"""
    marks = [m for m in re.compile(r"\bcase\b([^:]*):|\bdefault\s*:").finditer(src.mask, a, b)
             if sum((c in "([{") - (c in ")]}") for c in src.mask[a:m.start()]) == 0]
    labels = []
    for m, after in zip(marks, [n.start() for n in marks[1:]] + [b]):
        labels += src.split(*m.span(1)) if m.group(1) else ()
        body = src.mask[m.end():after].strip()
        if body:
            if body.rstrip(";") != "break":
                yield from [src.named(*label, "case") for label in labels]
            labels = []


def js_keys(src, a, b):
    for start, end in src.split(a, b):
        m = re.compile(r"\s*(\w+)\s*(?::|$)").match(src.mask[:end], start)
        yield (m.group(1), src.line(m.start(1))) if m else src.fail(f"第 {src.line(start)} 行：看不懂這個請求欄位")


def js_params(src, start):
    """請求參數的物件範圍：直接寫出來的，或 request("m", buildParams(…)) 那個函式回傳的。看不到物件時是 None。"""
    if src.mask[start] == "{":
        return src.inside(start, "{")
    builder = re.compile(r"(\w+)\(").match(src.mask, start)
    if not builder:
        return None
    fn = src.find(r"\bfunction %s\b" % builder.group(1), f"function {builder.group(1)}")
    a, b = src.inside(src.inside(fn.end(), "(")[1], "{")
    returned = src.find(r"\breturn\s*(?=\{)", f"{builder.group(1)} 回傳的物件", a, b)
    if len(re.findall(r"\breturn\b", src.mask[a:b])) > 1:
        src.fail(f"{builder.group(1)} 有不只一個 return，看不出送出哪些欄位")
    return src.inside(returned.end(), "{")


def js_app_server(src):
    """送出的方法與欄位（`方法`、`方法.欄位`），以及處理的通知。"""
    out = {}
    for m in re.compile(r"\.(?:request|notify)(?=\()").finditer(src.mask):
        args = list(src.split(*src.inside(m.end(), "(")))
        method, line = src.named(*args[0], "app-server 的方法") if args else src.fail(f"第 {src.line(m.start())} 行：沒有方法")
        out.setdefault(method, line)
        if len(args) < 2:
            continue
        span = js_params(src, re.compile(r"\s*").match(src.mask, args[1][0]).end())
        if span is None and method not in APP_SERVER_OPAQUE:
            src.fail(f"第 {line} 行：{method} 的參數不是物件，也不是回傳物件的函式，看不到它的欄位")
        for key, line in js_keys(src, *span) if span else ():
            out.setdefault(f"{method}.{key}", line)
    for m in re.compile(r"\bmessage\.method\b").finditer(src.mask):
        before = src.mask[max(0, m.start() - 80):m.start()].rstrip()
        compared = re.compile(r"\s*[!=]==?\s*(%s|[\w.]+)" % LITERAL).match(src.mask, m.end())
        if re.search(r"\bswitch\s*\($", before):
            handled = cases(src, *src.inside(m.end(), "{"))
        elif compared:
            handled = [src.named(*compared.span(1), "app-server 的通知")] if compared.group(1) != "undefined" else []
        elif before[-1:] in ("=", "[") or re.search(r"\w\($", before) or src.mask[m.end()] in ".]":
            src.fail(f"第 {src.line(m.start())} 行：看不懂這裡怎麼用 message.method")
        else:
            continue
        for name, line in handled:
            out.setdefault(name, line)
    renamed = re.search(r"\bmethod\b[^{}]*\}\s*=\s*message\b", src.mask)
    if renamed:
        src.fail(f"第 {src.line(renamed.start())} 行：把 message.method 換成別的變數，看不到拿它比什麼")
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

    wire, (a, _) = func("wireServiceTier")
    tier = src.find(r"\bswitch tier\.lowercased\(\)", "wireServiceTier 的 switch tier.lowercased()", a)
    returns = re.compile(r'\breturn ("_+")').finditer(src.mask, *src.inside(tier.end(), "{"))
    tiers = {src.value(m, 1): src.line(m.start(1)) for m in returns}

    process, (a, _) = func("processEvent")
    switch = src.find(r"\bswitch type\b", "processEvent 的 switch type", a)
    events = dict(cases(src, *src.inside(switch.end(), "{")))

    refresh, _ = func("refreshIfNeeded")
    post = src.find(r"\b(\w+)\(url: TOKEN_URL, fields: ", "refreshIfNeeded 的 …(url: TOKEN_URL, fields: […])", refresh.end())
    fields = swift_dict(src, *src.inside(post.end(), "["))
    _, sender = func(post.group(1))
    for m in re.compile(r'\bsetValue\(("_*"), forHTTPHeaderField: ("_*")\)').finditer(src.mask, *sender):
        if src.value(m, 2) == "Content-Type":
            fields[src.value(m, 1)] = src.line(m.start(1))
            break
    else:
        src.fail(f"{post.group(1)} 沒有設 Content-Type")
    return {
        "request": (request, "buildRequestBody", src.line(build.start())),
        "event": (events, "processEvent", src.line(process.start())),
        "refresh": (fields, "refreshIfNeeded", src.line(refresh.start())),
        "tier": (tiers, "wireServiceTier", src.line(wire.start())),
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
    return Source(path, local.read_text(encoding="utf-8"), f"{repo}@{ref} {path}",
                  f"https://github.com/{repo}/blob/{ref}/{path}")


def compare(args):
    """[(差異, 官方位置, codex-call 位置)]、只在 codex-call 有的名稱"""
    call = Source("codex-call", Path(args.codex_call).read_text(encoding="utf-8"), CODEX_CALL_NAME)
    ours = codex_call_usage(call)
    for kind, (found, _, _) in ours.items():
        checked(kind, found, CODEX_CALL_NAME)

    def site(kind):
        _, func, line = ours[kind]
        return f"`{CODEX_CALL_NAME}` L{line} `{func}`"

    def codex(path):
        return load(CODEX_REPO, args.codex_ref, path, args)

    chatgpt = codex(CHATGPT_RS)
    content_type, omitted = rust_chatgpt_refresh(chatgpt)
    official = {}
    for kind, path, extract in (("request", REQUEST_RS, lambda s: rust_fields(s, "ResponsesApiRequest")),
                                ("ws-request", REQUEST_RS, lambda s: rust_fields(s, "ResponseCreateWsRequest")),
                                ("event", EVENTS_RS, rust_events),
                                ("ws-event", WEBSOCKET_RS, rust_events),
                                ("refresh", REFRESH_RS, lambda s: rust_refresh(s, omitted)),
                                ("tier", TIER_RS, rust_tiers)):
        src = codex(path)
        official[kind] = {name: src.link(line) for name, line in checked(kind, extract(src), src.name).items()}
        for name, hidden in src.unseen.items():
            # codex-call 送這個欄位時，看不到的內部欄位可能就是它缺的，所以停下；不送時整個欄位已經是差異，註明就好
            if name in ours["request"][0]:
                src.fail(f"{name} 的型別 {hidden} 不在這個檔裡，看不到它的內部欄位（只有值的話，加進 OPAQUE_TYPES）")
            official[kind][name] += f"（型別 `{hidden}` 在別的檔裡，內部欄位沒有展開）"
    official["refresh"].update({name: chatgpt.link(line) for name, line in content_type.items()})

    rows, extra = {}, []
    for kind, names in official.items():
        base = kind.removeprefix("ws-")
        new = set(names) - set(ours[base][0])
        if base == kind:
            extra += [f"{kind}:{name}" for name in sorted(set(ours[base][0]) - set(names))]
        else:   # 兩條路都有的算在 HTTP 那一份，ws- 底下只留 WebSocket 專用的
            new -= set(official[base])
        rows.update({f"{kind}:{name}": (names[name], site(base)) for name in new})

    used = {}
    for path in PLUGIN_FILES:
        src = load(PLUGIN_REPO, args.plugin_ref, path, args)
        for name, line in js_app_server(src).items():
            used.setdefault(name, src.link(line))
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
    table = "\n".join(f"| `{key}` | {official} | {mine} |" for key, (official, mine) in left.items())
    print(f"""# {TITLE}（{versions}）
## Problem

`bin/codex-call` 直接講後端的協定。官方 client 會送的欄位、會處理的事件，它都要能送、能處理（#123）。每日檢查用程式抽出兩邊的清單、做集合比對，下表各項官方有、codex-call 沒有。`ws-` 開頭的只出現在官方的 WebSocket 那條路，codex-call 走 HTTP SSE。

| 差異 | 官方位置 | codex-call 位置 |
|---|---|---|
{table}

## Type

feature

## Expected

每一項二選一：

- 適用時，在 `bin/codex-call` 補上（送出這個欄位、或處理這個事件），附測試與 CHANGELOG。官方位置註明型別在別的檔裡的，補上之後這個檢查會停下，要一併處理：型別只有值就加進 `test/codex-protocol-conformance.py` 的 `OPAQUE_TYPES`；
- 不適用時，在 `{ACCEPTED_NAME}` 加一筆 `"<差異>": "<理由>"`。官方 `codex-plugin-cc` 的新名稱（`app-server:` 開頭）若有對應，改 `test/codex-protocol-conformance.py` 的 `APP_SERVER`。

完成的判準：在 `plugins/parallel-ai-agents` 執行 `python3 test/codex-protocol-conformance.py check --codex-ref {args.codex_ref} --plugin-ref {args.plugin_ref}`，輸出的表裡沒有上面各項（沒有別的差異時結束碼是 0）。`codex-call` 只能在 macOS 上執行，它的測試在別的系統上會全部略過，不算測過。

## Actual

上表各項 codex-call 都沒有。

{notes}

## Impact

官方一旦依賴其中任何一項，codex-call 的呼叫會以看不出原因的方式失敗，也會經 vendored 的副本傳到 codex-pro。""")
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
    return subprocess.run(["gh", *args], stdout=subprocess.PIPE, text=True, timeout=120, check=True).stdout


ROW = re.compile(r"^\| `([^`]+)` \|.*\n?", re.M)   # 報告的表裡的一列


def open_issue(path):
    title, _, body = Path(path).read_text(encoding="utf-8").partition("\n")
    if not title.startswith(f"# {TITLE}") or not ROW.search(body):
        raise Broken(f"{path} 不是有差異的報告")
    # 只認這個 workflow 自己（github-actions）開的 issue 的內文，不看留言：任何人都能在公開 repo 貼上同樣的表。
    issues = json.loads(gh("issue", "list", "--state", "open", "--app", "github-actions", "--limit", "200",
                           "--json", "number,title,body"))
    reports = [i for i in issues if i["title"].startswith(TITLE)]
    for i in reports:   # 上一次開完卻沒鎖成的，這次補鎖。那一張不自動跑：沒鎖的期間誰都能留言
        if json.loads(gh("api", f"repos/{{owner}}/{{repo}}/issues/{i['number']}", "--jq", ".locked")) is False:
            gh("issue", "lock", str(i["number"]))
            print(f"#{i['number']} 之前沒有鎖定，已補鎖。要跑 /idd-all 的話，先看過留言再手動執行", file=sys.stderr)
    listed = {key: i["number"] for i in reports for key in ROW.findall(i["body"])}
    seen = sorted({listed[key] for key in ROW.findall(body) if key in listed})
    where = "、".join(f"#{n}" for n in seen)
    body = ROW.sub(lambda m: "" if m.group(1) in listed else m.group(0), body)
    if not ROW.search(body):
        print(f"差異都已經在 {where}", file=sys.stderr)
        return
    if seen:
        body = body.replace("\n## Type\n", f"\n這次比對的其他差異已經列在 {where}，不在這一張。\n\n## Type\n", 1)
    url = gh("issue", "create", "--title", title[2:], "--body", body).strip()
    number = re.fullmatch(r"https://\S+/issues/(\d+)", url)
    if not number:
        raise Broken(f"gh 沒有回傳 issue 的網址：{url!r}")
    # 接下來可能有一個帶寫入權限的 session 讀這張 issue 的全部留言。鎖定之後只有能寫這個 repo 的人可以留言；
    # 鎖定之前就有的留言是別人的文字，那就不印號碼，不自動跑。
    number = number.group(1)
    gh("issue", "lock", number)
    if json.loads(gh("issue", "view", number, "--json", "comments"))["comments"]:
        print(f"#{number} 在鎖定之前就有留言，不自動跑 /idd-all：先看過留言再手動執行", file=sys.stderr)
        return
    print(f"issue={number}")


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
