#!/usr/bin/env python3
"""驗證這個 lens pack 可被 parallel-ai-agents 正確消費。

每一項檢查都對應一個**安靜**的失敗模式 —— 東西看起來好好的、CI 全綠，
但使用者端少了一條 lens 或整個 pack 不生效，而且沒有任何錯誤訊息。

用 stdlib `csv` —— 與 consumer 的 `pai-parse-lens-csv` 同一個模組、同一套 quoting 規則。

用法：validate.py [--base <ref>] [--event {pull_request,push,workflow_dispatch}]

參數由 argparse 解析（#33 verify R9）—— 未知旗標、未知位置參數、缺值、`--event` 不在
列舉內，全部 exit 2。手寫解析的每一個洞後果都是**安靜地換掉判準**，而不是報錯。

退出碼：0 全部通過；1 有錯；2 用法錯。
"""
import argparse
import csv
import json
import os
import pathlib
import re
import subprocess
import sys

# #33 verify R9：先前是 `^(\d+)\.(\d+)\.(\d+)(?:[-+].*)?$` 搭 `match()` —— `$` 接受尾端
# 換行、`01.2.3` 前導零、`1.2.3-`／`1.2.3+` 空後綴全部放行，而這道閘門的**整個理由**
# 就是「cache 目錄名必須是 semver」。改用 semver 官方文法 + `fullmatch()`。
# #56 verify R1：數字一律寫 `[0-9]`，不寫 `\d` —— Python 的 `\d` 對 str 是 Unicode 數字，`9９.0.0`
# （全形 ９）會 fullmatch，`int()` 又照收成 99。semver 只允許 ASCII 數字。
# **本 regex（pattern 與 flags）與 `plugins/parallel-ai-agents/bin/pai-collect-lens-layers` 的 `SEMVER`
# 必須逐字相同**，`version_tuple` 與它的 `version_key` 的函式本體也是 —— 由
# `test/pai-collect-lens-layers.bats` 的逐對同序測試機械比對：regex 或函式本體只改一邊 → 紅。
# 對帳另外只守 collector 的一個呼叫點（`find_pack_dir` 傳給 `version_key` 的是原始目錄名）；
# 兩邊其餘的呼叫端邏輯不在對帳範圍內。
SEMVER = re.compile(
    r"(?P<major>0|[1-9][0-9]*)\.(?P<minor>0|[1-9][0-9]*)\.(?P<patch>0|[1-9][0-9]*)"
    r"(?:-(?P<pre>(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)"
    r"(?:\.(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*))*))?"
    r"(?:\+(?P<build>[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?")
TRUTHY = ("1", "true", "yes")
FALSY = ("", "0", "false", "no")
# `bin/pai-parse-lens-csv` 從 key／focus 頭尾去掉的字元（同名常數）：str.strip() 會去掉的，加上 U+FEFF
_BLANK = "".join(c for c in map(chr, range(0x3001)) if c.isspace()) + "\ufeff"
# 畫面上看不見、但 `isprintable()` 說可以印的字元：變體選擇符、Hangul／點字的空白字元等。`bin/pai-collect-lens-layers` 與
# `bin/pai-contribute-lenses` 各有同一行；test_validate.py 比對三份相同，也比對 engine 遮掉的字元這裡都擋得到。
HIDDEN = re.compile("[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180d\u180f\u2800\u3164\ufe00-\ufe0f\uffa0\U000e0100-\U000e01ef]")
KNOWN_COLS = ("key", "focus", "needsSrt", "override")
# 封閉列舉，不是判準：只略過這些已知的 OS 產物（#33 verify R9）。
OS_ARTIFACTS = (".DS_Store", ".gitkeep", ".gitignore", "Thumbs.db")

# ── 讀檔／執行站點的封閉列舉（#33 verify R14 logic L-2 / security S1）────────────────────────────
# R13 的放行條件寫「『validator 只讀本 repo 內的檔』改成封閉列舉」——只做了前半（補被點名的站點）。
# 站點數 5→6→7→8→9→11 每一次都是 reviewer 數出來的，而每次修法都只補被點名的那一處。
# 現在：本檔**每一個讀內容或起子行程**的呼叫都帶 `# READ-SITE k/N` 標記，這張表一列對一個標記，
# test_validate.py 用 **AST** 機械比對（缺標記、總數不一、與表列數不合 → 紅）。新增讀檔站點時必須同時加一列。
# #33 verify R15（logic L-1 / requirements F1 / security S-1 / regression F4）：R14 的偵測器是六種字面拼法的
# regex，四個 lens 各自注入 `open(`／`glob`／`Popen`／`os.listdir`／`check_output`／`shutil.copy` 全部穿過，
# 而反向檢查的 `glob(` 本來就是表外站點。偵測的判準改成下面三個封閉集合（不得類推）：
#   READ_CALLS       ：呼叫名在此集合 → 是站點（不管 base 是什麼）
#   READ_MODULES     ：base 是這些模組 → 是站點（除了 READ_MODULE_PURE 裡的純函式）
#   純 metadata 述詞（is_file / is_dir / exists / stat / resolve / relative_to / os.environ）**不在列舉內**：
#   它們不回傳內容也不起子行程，containment 本身就是由 resolve() 組成的。這是刻意的收窄，不是遺漏。
#
# **這層守什麼／守不住什麼（明寫，不得依性質相似類推）**：
#   守：symlink（檔案層與目錄層——`resolve()` 連父層一起解析）、絕對路徑、`..` 繞出去。
#   守不住：hardlink（git 產生不了，不在 fork PR 的攻擊面）、bind mount、以及**被求值的程式碼自己去讀什麼**
#   （harness 是 repo 內合法 JS 但 `import` repo 外的檔——路徑守衛擋不住求值；所以 READ-SITE 17（與 #42 的 22）的 stderr
#   一律不進 annotation；它們的 **stdout** 依構造是 PR 可控文字、仍是內容管道，只是有上限——站點 17 的 profile 名
#   經 wc() 截到 200 字；站點 22 的差異摘要（profile 名、欄位名、**lens key**，全部來自 PR 可控的 PROFILES）
#   經 wc(delta, 400) 截到 400 字。有上限，不是沒有管道，R15 security S-2）。containment 是佈局健檢，不是安全邊界；真正的邊界是
#   `on: pull_request` + `contents: read` + 零 secrets（見 test.yml 的 job 級說明）。
# 「git object」欄：對 `git show`/`ls-tree`/`diff` 讀到的是 **repo 自己的物件庫**，路徑由 validator 組、
# 不經檔案系統 symlink，依構造在 repo 內。
READ_CALLS = frozenset({"open", "read_text", "read_bytes", "iterdir", "glob", "rglob", "listdir", "scandir", "walk",
                        "load", "run", "Popen", "check_output", "check_call", "call", "popen", "system",
                        "FileType", "getoutput", "getstatusoutput", "fdopen"})   # R17 security S-3 / logic L-9：argparse.FileType 也讀檔
READ_MODULES = frozenset({"subprocess", "shutil", "os"})
READ_MODULE_PURE = frozenset({"environ", "get", "sep", "fspath", "getenv",                     # os.environ.get / os.sep
                              "normpath", "isabs", "join", "basename", "dirname", "splitext",    # os.path.* 純字串運算
                              "exists", "stat", "lstat", "getsize", "realpath", "isfile", "isdir", "abspath",
                              "expanduser"})   # metadata 述詞（R16 DA：散文與偵測器要對同一組述詞給同一個答案）
# R16 DA：validate.py 的 import 全集凍結（test_validate.py 比對）——動態派發（getattr/exec/__import__/importlib）
# 一律禁用，所以「能讀檔的東西」只能經這 8 個模組的靜態呼叫名進來，偵測器守得住。
ALLOWED_IMPORTS = frozenset({"argparse", "csv", "json", "os", "pathlib", "re", "subprocess", "sys"})
READ_SITES = (
    ( 1, "load_obj：通用 JSON 讀取器",                      "由呼叫端保證：站點 2/3/5 都先 _inside 再呼叫"),
    ( 2, "collector_wiring：skills/…/SKILL.md",             "_inside（R14 新增，第 11 處）"),
    ( 3, "_find_pack_at：git diff --name-status",          "git object"),
    ( 4, "_in_tree（_find_pack_at 用）：git cat-file -e",   "git object"),
    ( 5, "_find_pack_at：git ls-tree",                     "git object"),
    ( 6, "_find_pack_at：git show（候選 plugin.json）",     "git object"),
    ( 7, "check_bumped：pack 自身 plugin.json（pack_name）", "_inside（R13 第九處；R14 requirements F3 補測試，不再列 EXPECTED_SURVIVE）"),
    ( 8, "resolve_cmp_base：git rev-parse --verify base（#42 前住在 check_bumped）", "git object"),
    ( 9, "resolve_cmp_base：git merge-base（#42 前住在 check_bumped）",                    "git object；stderr 經 wc()（無共同祖先時 git 不印 stderr——此站點的 wc 無法被測試觸發，故不列靶；可觸發的同類是 base 字串本身，有靶）"),
    (10, "check_bumped：git status --porcelain",            "git object"),
    (11, "check_bumped：git diff --name-only",              "git object"),
    (12, "check_bumped：git show HEAD:plugin.json",         "git object"),
    (13, "check_bumped：git show base:plugin.json",         "git object"),
    (14, "check_bumped：git show base:<改名前路徑>",         "git object"),
    (15, "check_lens_dir_shape：lenses/ iterdir",           "_inside（目錄層；R14 起邊界退回 pack 自身，不再依賴 repo_root）+ 逐條目拒 symlink"),
    (16, "builtin_lens_keys：references/builtin-lenses.csv", "_inside（R10 第三處）"),
    (17, "check_csvs：執行 bin/pai-list-profiles（求值 harness）", "_inside（lister 與 harness）+ PAI_HARNESS 顯式傳入 + stderr 不進 annotation"),
    (18, "check_csvs：lenses/<profile>.csv",                "站點 15 已拒 symlink；_inside 目錄層"),
    (19, "check_marketplace_sync：反向 glob plugins/*/.claude-plugin/plugin.json", "逐一 _inside（R11 第六處）；R15 前是表外站點"),
    # ── #42：層 ① 的 bump 閘門 ──
    (20, "check_builtin_bumped：git status --porcelain（harness、主 plugin.json）", "git object"),
    (21, "_profiles_at：git show <ref>:ensemble-workflow.js",   "git object（兩側都不讀工作目錄的 harness）"),
    (22, "_profiles_at：執行 bin/pai-list-profiles --json（stdin 餵 harness，求值 PROFILES）",
         "lister 先 _inside；harness 是 git object 經 stdin（PAI_HARNESS=- 顯式傳入）；stderr 不進 annotation；"
         "stdout（PR 可控）strip 後逐字比對（判定）；json.loads 只做非空檢查與差異摘要 → 經 wc() 進 annotation"),
    (23, "check_builtin_bumped：git show HEAD:主 plugin.json", "git object"),
    (24, "check_builtin_bumped：git show base:主 plugin.json", "git object"),
)
# **外部字串進 annotation**（R15 S-2 → R16 → R17 logic L-3／L-4）：R16 寫「任何不是 validator 自己組的字串一律
# wc()/prop()」——在本檔即為假（entry name、CSV 欄名等數十處沒包）。現在改成 **taint 網 + 封閉列舉**：
#   (1) test_validate.py 的 taint 測試從這些**來源**出發染色——子行程的 .stdout/.stderr、load_obj()/json.loads() 的回傳、
#       csv.DictReader 的列與 fieldnames、iterdir()/glob() 的路徑——逐函式並跨函式傳播；任何進 errs.append/emit/print
#       的染色子運算式都必須是 wc()/prop()/ann_path()。這是機械保證，不是散文。
#   (2) 其餘字串（gate 名、常數、validator 自己組的路徑）不經 wc()；emit() 對**每一行**仍做兩套語法中和與 4000 上限——
#       那是偽造 annotation 的安全邊界，wc() 的 200 字只是洩漏頻寬上限。
# 不再宣稱「一律」；宣稱的範圍就是 (1) 的**封閉**來源列舉，測試會對每一類 RED 驗證。
# **不得依性質相似類推第 N+1 類來源**：要納入新來源就去改 test_validate.py 的 SEED_CALLS／SEED_ATTRS
# 並補一條 RED 驗證，不要在這段散文上加「等等」「之類」——那會讓列舉悄悄變回開放判準。
# 本檔的 READ_SITES（上一段）就是同一條教訓的前例：R13 的放行條件寫「改成封閉列舉」，
# 只補了被點名的站點、沒寫明封閉性，於是 R14 又長出第十處。
# 另有三個**不經本檔讀取**但 validator 依賴的輸入：root `.claude-plugin/marketplace.json`（站點 1 的呼叫端，
# check_marketplace_sync 先 _inside——R14 第十處）、entry 指向的 plugin 目錄與其 plugin.json（站點 1 的呼叫端，
# 兩層都判）、反向 glob 找到的 plugin.json（站點 1 的呼叫端，_inside）。


# harness 用這幾個名字標它自己的席次與 finding 來源，lens 用了，報表上分不出是誰說的。
RESERVED_LENS_KEYS = ("checkpoint", "codex", "devils-advocate", "harness", "scratch")

# marketplace entry 的遠端 source 種類（封閉列舉，R20 DA-4）。列舉內 → 具名跳過版本閘門；
# 列舉外 → 具名報錯。**不得依性質相似類推第 N+1 種**：要支援新的遠端來源就加在這裡並補一條測試。
# R22 Codex #4（DA 更正：Codex 只講對一半）：官方 marketplace source 表是下面六種。R21 寫的
# `("github","url","npm","git")` **漏掉三種合法型別**（`git-subdir`／`archive`／`command`）
# **而且含有一個官方表裡沒有的 `git`**。漏掉會讓合法 entry 掉進「不在認得的來源列舉內」的
# error 分支；多出來的那個則是憑空放行一種不存在的型別。封閉列舉，不得依性質相似類推。
REMOTE_SOURCES = ("github", "url", "git-subdir", "npm", "archive", "command")


def _truthy(value):
    """與生產端 `bin/pai-parse-lens-csv` 的 `_flag` 認得同一組值（test_validate.py 逐值對帳，認不得的值兩邊都拒收）。

    守門者與被守的契約用兩套判準，就是「兩份不會一起改的規格」—— 分岔會安靜地發生在邊界上。"""
    return str(value or "").strip().lower() in TRUTHY


def version_tuple(v):
    """semver → 可比較的 tuple。build 後綴忽略；prerelease 依 semver §11 排在同 core 正式版之前。

    #33 verify R4：先前 check_version 用 `^\\d+\\.\\d+\\.\\d+` 前綴比對放行 `0.3.0-rc1`，
    而 check_bumped 用 `int(x) for x in v.split('.')[:3]` 對同一字串炸掉（'0-rc1' 不是 int）
    → 兩個檢查對同一版本字串的認定不一致。統一走這裡。"""
    m = SEMVER.fullmatch(str(v or ""))
    if not m:
        return None
    core = (int(m["major"]), int(m["minor"]), int(m["patch"]))
    # #33 verify R7：先前只回 core，於是 `0.3.0-rc1 → 0.3.0`（rc 轉正式，最典型的發布
    # 動作）與 `rc1 → rc2` 都被 `tn <= tp` 判為「版本沒有增加」。semver §11：有 prerelease
    # 的版本**低於**同 core 的正式版。
    # 照 semver §11 逐 identifier 比較：數字段按整數、非數字段按 ASCII、
    # 數字段低於非數字段、identifier 較少者較低（其餘皆相等時）。
    #
    # #33 verify R10 更正：R9 在這裡寫「`1.0.0-rc10 → 1.0.0-rc9` 的閘門逃逸現在修掉了」——
    # **那句是假的**。`rc9` / `rc10` 是**單一個 alphanumeric identifier**（不是 `rc.9`），
    # 逐 identifier 比較之後仍然落在同一個 ASCII 字串比較上，與 R7 的整段字串比較在這個
    # 案例上逐字等價。實測 `rc10 → rc9` 照樣通過閘門，`rc9 → rc10` 這個正常的遞增發布
    # 照樣被擋。
    #
    # **就 semver 2.0.0 而言那是對的**（`rc9 > rc10`，因為 '1' < '9'），所以程式碼合規、
    # 不改。要正確排序請用 `rc.9` / `rc.10`（點分隔，數字段按整數比較）——
    # 下面 `check_version` 會對 `rcN` 這種把數字黏在字母後面的形式印 warning，
    # 把這個陷阱顯性化，而不是讓人在發布當天才撞到。
    if m["pre"] is None:
        return core + (1,)                       # 正式版高於任何同 core 的 prerelease
    ids = []
    for part in m["pre"].split("."):
        ids.append((0, int(part), "") if part.isdigit() else (1, 0, part))
    return core + (0, tuple(ids))




RAW_OUT = None   # install_output_boundary() 之前的原始 stdout —— emit() 唯一的落點


class LineSanitiser:
    """包住一條 stream：任何一行若 `TrimStart()` 後以 `::` 開頭，就把那個 `::` 換成 `∷`。

    #33 verify R11（四個 lens + DA 各自重現）：R10 把消毒放在 `emit()`，並宣稱它是
    「所有 workflow-command 輸出的唯一出口」—— **那句是假的**。GitHub runner 解析的是
    這個 process 寫進 step log 的**每一行**（`ActionCommand.TryParseV2`：`TrimStart()`
    之後 `StartsWith("::")`），不管它是哪個函式印的；而 `validate.py` 有十二處裸 `print()`，
    其中五處插入 fork PR 可控的值（pack `version`、entry `name`、git 還原的舊路徑、
    `pack_name`、CSV 檔名）。實測 `version` 含換行 → validator 第 2 行就是
    `::stop-commands::`；兩份 manifest 的 `name` 同時含換行 → **rc=0 全綠**且 log 帶它。

    這是這個 PR 第三次把「邊界」劃得比實際邊界小（per-call-site `wc()` → annotation 出口
    `emit()` → 現在）。DA 另外查到 **stderr 走同一個 `ActionCommandManager` 實例**，所以
    第四次必須一次到位：兩條 stream 都包，且以 runner 的判準（`lstrip()` 後的行首）為準。
    `emit()` 走 `RAW_OUT` 繞過這層 —— 它是**唯一**能印出真 annotation 的路徑，且自己保證
    一行永遠是一行。跨多次 `write()` 的部分行也要對：`print()` 是先寫內容再寫 `\\n`。

    #33 verify R12（三個 lens + DA 各自重現）：R11 版用 `str.splitlines()` 切段（Python 認 8 種
    行界：含 `\\v` `\\f` `\\x85` U+2028 U+2029），卻用 `endswith(("\\n","\\r"))` 判行首 —— 兩套「行」
    的定義一交叉，`_at_line_start` 在實體行中途歸零，下一段的 `::` 不經消毒；而 .NET `TrimStart()`
    會把那五個字元當空白吃掉，runner 眼裡就是行首 command。實測 `name` 含 `\\n\\v::stop-commands::`
    → **rc=0 全綠**且 log 帶它，與 R11 的攻擊只差一個字元。同一個邊界第四次劃錯。現在「行」只有
    一種定義：**runner 的**（`\\r` / `\\n` 之後才是新行），判行首用 Python `lstrip()`（其空白集合
    是 .NET `IsWhiteSpace` 的超集，過度消毒是安全方向）。

    **這層守的邊界（明寫，免得第五次）**：經 `sys.stdout` / `sys.stderr` 的 `.write()` 文字寫入。
    它守不住 `sys.stdout.buffer.write()`、`os.write(1, …)`、以及**不帶 `capture_output=True`
    的子行程**（繼承 fd 1/2）。本檔零 `.buffer`／`os.write` 呼叫，12 處 `subprocess.run` 全部
    `capture_output=True` —— 那是紀律，不是機械保證；新增子行程呼叫時必須沿用。"""

    _LINE_END = re.compile(r"(?<=[\r\n])")

    def __init__(self, stream):
        self._stream = stream
        self._pending = ""          # 未完成的一行（還沒看到 \r / \n）

    @staticmethod
    def _neutralise(line):
        # V2：`TrimStart()` 後行首的 `::`（判行首用 Python lstrip —— .NET IsWhiteSpace 的超集，過度消毒是安全方向）。
        if line.lstrip().startswith("::"):
            line = line.replace("::", "∷", 1)
        # V1：`##[cmd …]…` 由 IndexOf 定位，不 trim、不錨定行首 —— 只能全行取代（#33 verify R12 DA-1，
        # primary source：actions/runner ActionCommandManager.TryProcessCommand 依序試 TryParseV2 與 TryParse）。
        # 替身用 U+27E6（⟦）而非全形 ［（U+FF3B）：後者有 <wide> 相容分解，NFKC 會正規化回 `[`（R13 security S3）；
        # ⟦ 與 ∷（U+2237）都沒有分解。
        return line.replace("##[", "##⟦")

    def write(self, text):
        # #33 verify R12 DA-3：只記「上一段有沒有以行界結尾」看不到被切在兩次 write() 中間的 `::`
        # （`write("x\n:")` + `write(":stop-commands::…")`）。改成緩衝未完成的一行，到行界才判、才寫——
        # 「一行永遠是一行」因此是實作保證，不是呼叫慣例。
        data = self._pending + str(text)
        segs = [x for x in self._LINE_END.split(data) if x]
        if segs and not segs[-1].endswith(("\n", "\r")):
            self._pending = segs.pop()
        else:
            self._pending = ""
        for seg in segs:
            self._stream.write(self._neutralise(seg))
        return len(text)

    def writelines(self, lines):
        # R13 DA-3：不定義的話 __getattr__ 會把 writelines 透傳到底層 stream，整個繞過消毒。
        for line in lines:
            self.write(line)

    def flush(self):
        if self._pending:               # 程序結束（或顯式 flush）時把殘餘那一行也經同一道判定寫出
            self._stream.write(self._neutralise(self._pending))
            self._pending = ""
        self._stream.flush()

    def __getattr__(self, name):          # encoding / isatty / fileno … 透傳
        return getattr(self._stream, name)


def install_output_boundary():
    """把 sys.stdout 與 sys.stderr 都換成 LineSanitiser，並記住原始 stdout 給 emit()。
    要在 main() 動任何事**之前**呼叫 —— argparse 的 usage 訊息也經過這裡。"""
    global RAW_OUT
    if RAW_OUT is None:
        RAW_OUT = sys.stdout
    if not isinstance(sys.stdout, LineSanitiser):
        sys.stdout = LineSanitiser(sys.stdout)
    if not isinstance(sys.stderr, LineSanitiser):
        sys.stderr = LineSanitiser(sys.stderr)


def emit(line):
    """**所有 annotation（`::error` / `::warning` / `::notice`）的唯一出口。**

    #33 verify R10（作者自查）：R10 的第一版修法是在**個別呼叫點**包 `wc()` —— 我包了六處，
    而實際上有約四十處插入了攻擊者可控的值。**那個修法本身就是這個 PR 一路在抓的
    「同類只修一處」，只是規模更大。**

    #33 verify R11：R10 接著把消毒放在這裡，並宣稱這是「所有 workflow-command 輸出的
    唯一出口」—— 那句也是假的（見 `LineSanitiser`）。現在的分工：**輸出邊界**由
    `LineSanitiser` 守（任何路徑、任何 stream，行首的 `::` 一律中和）；本函式是唯一
    **繞過**那層去寫原始 stdout 的地方，所以它自己必須保證一行永遠是一行（CR/LF 換成
    `⏎`）並限長。行內的 `::` 保持原樣 —— 它是 annotation 格式的一部分（`::error file=x::msg`），
    而 runner 只在 `TrimStart()` 後的行首認 command。"""
    t = collapse_lines(str(line)).lstrip()        # R13 DA-12：與 runner 的 TrimStart() 同一定義
    t = t.replace("##[", "##⟦")
    # #33 verify R12 DA-1（推論，已補成測試）：截斷若把第二個 `::` 推過 4000，TryParseV2 找不到
    # 命令尾就 return false，該行落到 V1 parser。所以只截**訊息**，`::cmd props::` 這個頭永遠完整。
    head_end = t.find("::", 2) if t.startswith("::") else -1
    head, msg = (t[:head_end + 2], t[head_end + 2:]) if head_end > 0 else ("", t)
    if len(msg) > 4000:
        msg = msg[:4000] + "…（截斷）"
    (RAW_OUT or sys.stdout).write(head + msg + "\n")


# Python `str.splitlines()` 認得的全部行界。runner 只認 `\r` / `\n`，但 emit() / wc() 的承諾是
# 「一行永遠是一行」—— 在任何切行慣例下都成立才叫承諾（#33 verify R12，縱深防禦）。
_LINE_BREAKS = ("\r\n", "\n", "\r", "\v", "\f", "\x1c", "\x1d", "\x1e", "\x85", " ", " ")


def collapse_lines(t):
    for br in _LINE_BREAKS:
        t = t.replace(br, "⏎")
    return t


def prop(value):
    """annotation **property 位置**（`file=` / `title=` …）的值：依 runner `_escapePropertyMappings`
    轉義 `%` `\\r` `\\n` `:` `,`。#33 verify R12（logic L2）：R11 的 `ann_path()` 只落在 lens CSV
    兩個站點，manifest 側 24 個 `file=` 仍是裸路徑 —— 目錄名 `plugins/evil,line=1,title=CI PASSED/`
    一樣能偽造 property。現在**所有** `file=` 都經這裡。"""
    return (str(value).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
                      .replace(":", "%3A").replace(",", "%2C"))


def ann_path(p, root):
    """annotation `file=` 位置的路徑：**相對 repo 根**（runner 只會自動轉換 workspace 底下的
    絕對路徑；相對 pack 根的 `lenses/x.csv` 在 repo 根不存在，annotation 貼不上 PR diff ——
    #33 verify R11 #7，併回造成的回歸），並依 runner `_escapePropertyMappings` 轉義
    property 值不可含的五個字元（`%` `\\r` `\\n` `:` `,` —— #11 #6：檔名裡一個逗號就能
    偽造 `line=` / `title=`）。"""
    ws = repo_root(root) or root
    try:
        rel = pathlib.Path(p).relative_to(ws).as_posix()
    except ValueError:
        rel = pathlib.Path(p).as_posix()
    return prop(rel)


def wc(value, limit=200):
    """把攻擊者可控的字串消毒成可安全插進 GitHub workflow-command 行的形式。

    #33 verify R10 M8：多處把**未消毒**的 PR 內容原樣插進 `::error::` / `::warning::`，
    而 CSV 的引號欄位與 JSON 字串都可以含真正的換行。實測在 `needsSrt` 欄塞
    `x\n::stop-commands::zzz\n::error file=innocent.py,line=1::forged`，輸出就多出一行
    `::stop-commands::` —— runner 會**停止解析後續所有 workflow command**，包含 `main()`
    最後印出的每一條 `::error::`。job 仍然紅，但 PR 上不會有任何 annotation 指出問題在哪，
    等於把本 PR 一路在建的 fail-loud 降級成 fail-silent；還能偽造指向無辜檔案的 annotation。

    做四件事：所有行界換成 `⏎`（保留可讀性、不製造新行）、`::` 換成 `∷`（U+2237，
    形似但不是 workflow-command 分隔符）、`##[` 換成 `##⟦`（V1 語法的前綴）、超長截斷。
    """
    t = collapse_lines(str(value))
    t = t.replace("::", "∷").replace("##[", "##⟦")   # 兩套語法都不能從值裡長出來（R12 DA-1）
    return t if len(t) <= limit else t[:limit] + "…（截斷）"


def _not_json(name):
    raise ValueError(f"{name} 不是合法的 JSON 值（Python 收、Claude Code 不收）")


def load_obj(path_or_text, label, errs, *, is_text=False):
    """讀 JSON 並確認是 dict。回傳 dict 或 None（已把原因寫進 errs）。

    #33 verify R9：先前各處只捕捉 `json.JSONDecodeError`，於是**合法 JSON 但型別不是
    dict**（`[]`、`"x"`、`3`）會在 `.get()` 上拋 `AttributeError` —— 不在任何 except 裡，
    整支 crash，`main()` 印 errs 的迴圈永遠到不了。後果與 R6 M5 逐字相同（GitHub 只拿到
    裸 traceback、零 annotation），而 R6 的測試餵的是語法壞掉的 JSON，走的是另一條 except，
    所以抓不到。這是同一個缺陷的第二個站點。"""
    try:
        raw = path_or_text if is_text else pathlib.Path(path_or_text).read_text(encoding="utf-8")   # READ-SITE 1/24
        obj = json.loads(raw, parse_constant=_not_json)
    except (OSError, UnicodeDecodeError, ValueError) as e:      # json.JSONDecodeError 也是 ValueError
        errs.append(f"::error file={prop(label)}::讀取失敗：{e}")
        return None
    if not isinstance(obj, dict):
        errs.append(f"::error file={prop(label)}::內容是合法 JSON 但不是物件"
                    f"（是 {wc(type(obj).__name__)}）—— manifest 必須是 JSON object")
        return None
    return obj


def repo_root(root):
    """併回主 repo 後，root 的祖父目錄就是 monorepo root。獨立使用時回 None。

    #33 verify R14（logic L-1）：這個 None 先前讓**五道閘門**各自安靜蒸發——marketplace 同步（root
    CLAUDE.md 標 CRITICAL）、bump、lenses/ 目錄層 containment、撞名、profile 名——每道只留一句 `note:`，
    rc=0；而 fork 只要把 `.claude-plugin/marketplace.json` 改名就做得到。同檔的 no-base 路徑（R4/R5）
    早有「本機 note ／ CI errs」分流，這裡沒有。現在分流集中在 `report_no_repo()`（main() 呼叫一次），
    各閘門對 None 一律**靜默 return**，不再各印各的。"""
    cand = root.parent.parent
    return cand if (cand / ".claude-plugin" / "marketplace.json").is_file() else None


NO_REPO_GATES = ("check_marketplace_sync", "check_bumped", "check_builtin_bumped（層 ① PROFILES → 主 plugin 版本，#42）",
                 "lenses/ 目錄層 containment 的 repo 邊界",
                 "撞名（builtin-lenses.csv）", "profile 名（pai-list-profiles）")


def report_no_repo(errs):
    """`repo_root()` 為 None 的唯一回報點。CI 裡（`manifests-and-lens-pack` job 跑在 monorepo checkout）
    這依構造不可能合法發生 → error；本機獨立使用 pack 才是合法情境 → 一句 note。"""
    # R15 DA-3：NO_REPO_GATES 是手寫封閉列舉——數量由清單算、名字逐一印，測試逐一比對，刪一條就紅。
    what = (f"找不到 <repo>/.claude-plugin/marketplace.json（不在 monorepo 內）—— {len(NO_REPO_GATES)} 道閘門都沒有跑："
            + "、".join(NO_REPO_GATES) + "。這不是「通過」")
    if os.environ.get("GITHUB_ACTIONS") == "true":
        errs.append("::error::" + what + "；CI 的 checkout 必定是 monorepo，這個檔案被改名或刪了")
    else:
        print("note: " + what + "（本機獨立使用 pack 時可忽略）")


def collector_wiring(repo, profile):
    """回傳 (該 profile 的專屬 skill 目錄名 or None, 那支 skill 看起來有沒有接 collector)。

    **這是啟發式，不是事實判定。** 前一版（#33 verify R4）用 regex 掃全部 SKILL.md
    推導「哪些 profile 已接線」，並在 docstring 宣稱「訊息依構造為真」——
    R5 用六個 case 實測，**兩個方向都被推翻**：

      - regex 只認裸字與雙引號，`pai-collect-lens-layers 'minutes'`（單引號）→ 判成沒接
      - 散文（「之後應該要跑 …，目前尚未接線」）、註解掉的程式碼、甚至
        「**不要**呼叫 pai-collect-lens-layers minutes」這句警語 → 全部判成已接

    也就是說：在 SKILL.md 的**散文**上用 regex 推導事實，做不到「依構造為真」。
    現在改成 (1) 只看該 profile 自己的 skill、(2) 只認命令形狀的行（行首是 `python3`、後面有
    `bin/pai-collect-lens-layers`）—— 派發模板的佔位符也寫著這個名字，只找名字的話，呼叫刪掉了仍算已接、
    (3) 不再解析參數（`"$PROFILE"` 這種變數寫法本來就抓不到），並且**訊息降級為附帶但書的提示** ——
    它指出一個值得人工確認的可能缺口，不宣稱事實。這類缺口的前例是 #40（minutes，已修）；
    主 plugin 那一側另有 `plugins/parallel-ai-agents/test/skill-lens-wiring.bats`：對每一支 `ensemble-*-review`
    的 SKILL.md 做結構檢查（派發段的 fenced shell block 呼叫 collector、派發模板帶 `customLenses` 且 `profile`
    是自己的、派發之後的 Phase 段指示印 provenance 行），每條判準都有 mutation case。它不涵蓋
    `ensemble-compose`，也只證明指令寫在對的位置、不證明模型照做。"""
    if repo is None:
        return None, None
    d = repo / "plugins" / "parallel-ai-agents" / "skills" / f"ensemble-{profile}-review"
    if not (d / "SKILL.md").is_file():
        return None, None
    # #33 verify R14（logic L-2 第 11 處）：這裡讀的是 repo 內另一個 plugin 的檔，先前沒有 containment。
    if not _inside((d / "SKILL.md").resolve(), repo.resolve()):
        return d.name, "outside"
    lines = (d / "SKILL.md").read_text(encoding="utf-8", errors="replace").splitlines()   # READ-SITE 2/24
    wired = any(ln.lstrip().startswith("python3 ") and "bin/pai-collect-lens-layers" in ln for ln in lines)
    return d.name, wired


def check_version(root, errs):
    manifest = root / ".claude-plugin" / "plugin.json"
    # #33 verify R13（logic N1）：containment 的第八處 —— pack 自己的 .claude-plugin 是 symlink 時，
    # 這裡會把 repo 外檔案的 version 印出來，而 check_marketplace_sync 對同一個 entry 說「拒絕讀取」。
    ws = (repo_root(root) or root).resolve()
    if not _inside(manifest.resolve(), ws):
        errs.append(f"::error file={prop(manifest)}::plugin.json 解析後落在 repo 外（可能是 symlink）—— "
                    "拒絕讀取。validator 只能讀本 repo 內的 manifest")
        return
    d = load_obj(manifest, manifest, errs)
    if d is None:
        return
    version = d.get("version", "")
    print(f"version = {wc(version) or '<missing>'}")          # load_obj() 的回傳＝檔頭封閉列舉裡的來源，故經 wc()
    m = SEMVER.fullmatch(str(version or ""))
    if m and m["pre"]:
        # `rc9` / `beta2` 這種把數字黏在字母後面的 identifier，semver 規定按 ASCII 比較 ——
        # 於是 `rc9 > rc10`，遞增發布會被 bump 閘門擋下（#33 verify R10）。
        risky = [x for x in m["pre"].split(".")
                 if not x.isdigit() and any(c.isdigit() for c in x)]
        if risky:
            emit(f"::warning file={prop(manifest)}::prerelease identifier {wc(risky)} 把數字黏在字母後面 —— "
                  "semver §11 對這種 identifier 按 ASCII 比較，於是 `rc9` 排在 `rc10` **之後**，"
                  "遞增發布會被 bump 閘門擋下。請改用點分隔（`rc.9` / `rc.10`），數字段才會按整數比較")
    if version_tuple(version) is None:
        errs.append(
            f"::error file={prop(manifest)}::需要 semver version（現在是 '{wc(version)}'）—— 缺了或格式不對時 "
            "cache 目錄名會退回 commit SHA 或 unknown，consumer 的 semver glob 定位不到這個 pack"
        )
    elif m["build"]:
        # Claude Code 建 cache 目錄時把 `+` 換成 `-`（2.1.358 實測）：`1.0.0+build.5` 裝成 `1.0.0-build.5`，
        # collector 看目錄名，會把這個正式版當成 prerelease、輸給 `1.0.0` 與 `1.0.0-rc.1`。
        errs.append(f"::error file={prop(manifest)}::pack 的 version '{wc(version)}' 帶 build metadata（`+` 之後那段）—— "
                    "Claude Code 會把目錄名裡的 `+` 換成 `-`，使用者端就把它當成 prerelease。拿掉 `+` 之後那段")


def _inside(path, repo_abs):
    """path 是否在 repo_abs 之內（含 repo_abs 本身）。兩者都必須已 resolve()。"""
    try:
        return path.is_relative_to(repo_abs)                  # Python 3.9+
    except AttributeError:                                    # 3.8 fallback（含自身，與上面同義）
        return path == repo_abs or str(path).startswith(str(repo_abs) + os.sep)


def check_marketplace_sync(root, errs):
    """**每一個**在本 repo 內的 plugin，其 plugin.json version 必須與 marketplace entry 一致，
    而且**每一個 plugin 目錄都必須有 entry**。

    #33 verify R6：先前只從 marketplace entry 這一側走，於是「entry 根本不存在」完全不被
    涵蓋 —— 實測把 `pai-lenses` 整條 entry 刪掉，validator 印
    `marketplace 版本一致：parallel-ai-agents 2.23.0 ✓` 並 exit 0，而使用者
    `/plugin install pai-lenses@parallel-ai-agents` 直接裝不到。`seen == 0` 那道保險也不會
    觸發（主 plugin 讓 seen 是 1）。新增第三個 plugin 時最可能的失誤正是「建了目錄、忘了加
    entry」，走的是同一段 code。所以現在**雙向**：entry → 檔案（版本一致）、檔案 → entry（存在）。"""
    repo = repo_root(root)
    if repo is None:
        return                                   # 回報集中在 report_no_repo()（R14 L-1）
    mp = repo / ".claude-plugin" / "marketplace.json"
    # #33 verify R14（logic L-2）：containment 的第十處——這是 validator 最核心的輸入，先前直接讀。
    # 完整 git round-trip（commit symlink → clone → run）證明 repo 外內容會被讀、驅動整道版本閘門、原樣進 annotation。
    if not _inside(mp.resolve(), repo.resolve()):
        errs.append("::error::.claude-plugin/marketplace.json 解析後落在 repo 外（可能是 symlink）—— "
                    "拒絕讀取。marketplace 同步閘門與反向檢查都沒有跑")
        return
    mp_obj = load_obj(mp, mp, errs)
    if mp_obj is None:
        return
    # 頂層缺 name／owner 時 `claude plugin marketplace add` 直接失敗，兩個 plugin 都裝不到。
    if not isinstance(mp_obj.get("name"), str) or not mp_obj["name"]:
        errs.append(f"::error file={prop(mp)}::頂層沒有 name（非空字串）—— Claude Code 拒絕加入這個 marketplace")
    elif re.search(r"\s", mp_obj["name"]):
        errs.append(f"::error file={prop(mp)}::頂層的 name {wc(repr(mp_obj['name']))} 含空白 —— Claude Code 拒絕加入這個 marketplace")
    owner = mp_obj.get("owner")
    if not isinstance(owner, dict):
        errs.append(f"::error file={prop(mp)}::頂層沒有 owner（物件）—— Claude Code 拒絕加入這個 marketplace")
    elif not isinstance(owner.get("name"), str) or not owner["name"]:
        errs.append(f"::error file={prop(mp)}::頂層的 owner 沒有 name（非空字串）—— Claude Code 拒絕加入這個 marketplace")
    plugins = mp_obj.get("plugins", [])
    if not isinstance(plugins, list):
        errs.append(f"::error file={prop(mp)}::`plugins` 必須是陣列（現在是 {type(plugins).__name__}）"
                    " —— 迭代 dict 會拿到 key、迭代字串會拿到字元，兩者都會讓下游誤判")
        return
    repo_abs = repo.resolve()
    seen = 0
    claimed = set()
    entry_names = set()
    claimed_paths = set()
    named_entries = {}   # 有 entry 指名的 plugin 目錄（含被判非法者）
    for entry in plugins:
        if not isinstance(entry, dict):
            errs.append(f"::error file={prop(mp)}::`plugins` 的元素必須是物件"
                        f"（有一個是 {type(entry).__name__}：{wc(repr(entry))}）")
            continue
        src = entry.get("source")
        # #33 verify R4：先前用字串前綴 './' 當「在本 repo 內」的判準，少寫 './' 的
        # 相對路徑（"plugins/foo"）會被靜默跳過 —— 那正是最該檢查的 entry。
        # #33 verify R6：先前是「三個遠端前綴的白名單，其餘一律當本 repo 相對路徑」——
        # 一個**開放的否定判準**去界定一組封閉的遠端形式（正是 rules 那條
        # 「能列舉的就列舉，不要寫總括判準」的鏡像失敗）。落在洞裡的常見形式：
        # `ssh://git@host/owner/repo`、`github:owner/repo`、`file:///abs`、純 `owner/repo`
        # —— 全部會走到 `pj.is_file()` 為 False → hard error「該處沒有 plugin.json」。
        # 也就是 marketplace 一旦收錄任何第三方遠端 plugin（那正是 marketplace 的用途），
        # CI 直接紅，訊息還把原因說成檔案不存在。
        # 現在的規則取自 Claude Code 自己的 schema（`claude plugin validate`，2.1.358 實測）：字串 source
        # **只收 './' 開頭**，其他寫法（`plugins/foo`、`github:o/r`、URL、空字串）安裝時一律失敗；遠端來源
        # 是物件形式。所以不是 './' 開頭就是 error；看得出是本 repo 目錄的仍照樣往下比對版本。
        # #33 verify R10 M4：把「有一個叫這個名字的 entry」記下來，供反向檢查用。
        # 先前只要 entry 的 source 形式不合（判不出來的字串、dict 缺 path），反向檢查就報
        # 「marketplace.json 裡沒有指向它的 entry」—— **那句話會把維護者導向「再加一條
        # entry」這個錯誤修法**，而真正的問題是既有那條的 source 寫錯了。
        # 注意不能用「登記它宣稱的路徑」來解：那會讓一個指錯地方的 entry 遮蔽掉「真的缺
        # entry」的情況。正確的做法是讓反向檢查按**名字**交叉比對後說出真正的原因。
        # #33 verify R11 #2：身分登記（名字→source、撞名）也必須在**所有** `continue` 之前 ——
        # R10 把 `named_entries` 放對了位置，`entry_names` 卻留在六個 continue 之後，於是
        # 第二條同名 entry 只要 source 是遠端（`github:…`）或判不出來，撞名**完全不報、rc=0**。
        # 情境正是本 PR 的主題：「舊的遠端 pai-lenses entry 沒刪乾淨／日後有人又加回去」。
        # 名字的唯一性與 source 的形式無關，本來就不該被 source 的合法性擋住。
        if isinstance(entry.get("name"), str) and entry["name"]:
            named_entries[entry["name"]] = src
            if entry["name"] in entry_names:
                errs.append(f"::error file={prop(mp)}::entry name '{wc(entry['name'])}' 重複 —— "
                            "後出現的會蓋掉先出現的，你以為裝到的可能是另一個")
            entry_names.add(entry["name"])
        # 只有 marketplace entry 這一側會被拒；plugin.json 自己的 author／keywords 型別不對仍裝得起來（2.1.358 實測）。
        if "author" in entry and not isinstance(entry["author"], dict):
            errs.append(f"::error file={prop(mp)}::{wc(entry.get('name'))} 的 author 不是物件 —— Claude Code 拒絕安裝，要寫成 {{\"name\": …}}")
        words = entry.get("keywords", [])
        if not isinstance(words, list) or not all(isinstance(w, str) for w in words):
            errs.append(f"::error file={prop(mp)}::{wc(entry.get('name'))} 的 keywords 不是字串陣列 —— Claude Code 拒絕安裝")
        rel = None
        if isinstance(src, str):
            if src.startswith("./"):
                rel = src[2:]                      # `./` 本身（plugin 就在 repo 根）是合法的，rel 為空字串
            else:
                errs.append(f"::error file={prop(mp)}::{wc(entry.get('name'))} 的 source 是 {wc(repr(src))} —— "
                            "字串 source 必須以 './' 開頭，Claude Code 不收其他寫法，使用者會裝不到。"
                            "遠端來源要寫成物件，例如 {\"source\": \"github\", \"repo\": \"owner/repo\"}")
                if src.startswith("/") or (src and ":" not in src and "\x00" not in src
                                           and (repo / src.split("/", 1)[0]).is_dir()):
                    rel = src                      # 看得出指的是哪裡 → 照樣做下面的 containment 與版本比對
                else:
                    continue
        elif isinstance(src, dict):
            # **三態**（R20 DA-4）：R19 只分「本地 dict」與「其他」，於是合法的遠端物件形式
            # `{"source":"github",…}`（`pai-lenses` 在 main 上就是這個形狀）被當成「既不是字串也不是
            # 物件」硬報錯——對一個 dict 說它不是物件。但只把條件放寬成「非 str 非 dict 才報」，會用
            # 一個假陽性換到**兩個靜默跳過**（不認得的 dict source、`source` 缺席／null）。所以三態：
            #   (1) 沒有 `source`、或寫成 local／path → Claude Code 沒有這種來源，error，但照樣比對版本；
            #   (2) **列舉內**的遠端 → 具名跳過（不是靜默）；
            #   (3) 其他 → 具名報錯。REMOTE_SOURCES 是封閉列舉，不得依性質相似類推。
            kind = src.get("source")
            if not (kind is None or kind in ("local", "path")):
                if isinstance(kind, str) and kind in REMOTE_SOURCES:
                    emit(f"::warning file={prop(mp)}::{wc(entry.get('name'))} 的 source 是遠端來源 "
                         f"{wc(repr(kind))} —— **未納入版本閘門**（本 repo 內的 plugin 請用 './' 相對路徑）")
                else:
                    errs.append(f"::error file={prop(mp)}::{wc(entry.get('name'))} 的 source.source 是 "
                                f"{wc(repr(kind))}，不在認得的來源列舉內 —— 版本閘門不知道該不該比對它")
                continue
            errs.append(f"::error file={prop(mp)}::{wc(entry.get('name'))} 的 source 是 {wc(repr(src))} —— "
                        "Claude Code 沒有這種來源，使用者會裝不到。本 repo 內的 plugin 用 './' 開頭的字串")
            rel = src.get("path")
            # R18 security S-4：`path` 是 fork 可控的 JSON 值，型別沒有被檢查。給它一個 int／list／
            # dict／bool／含 NUL 的字串，下面的 `repo_abs / rel` 就拋 TypeError，被 gate() 當成
            # 「validator 內部錯誤」吞掉——**這道被標 CRITICAL 的版本同步閘門整個不跑**，同一個 PR 裡
            # 真正的版本不同步因此不被回報。rc 仍是 1（fail-loud），但看到「內部錯誤」就代表少一道守衛。
            if rel is not None and not isinstance(rel, str):
                errs.append(f"::error file={prop(mp)}::{wc(entry.get('name'))} 的 source.path 不是字串"
                            f"（type={type(rel).__name__}）—— 版本閘門無法用它組路徑")
                continue
        elif src is None:
            # R20 DA-4：`source` 缺席／null 先前也是靜默跳過。第三態，具名。
            errs.append(f"::error file={prop(mp)}::{wc(entry.get('name'))} 沒有 source —— "
                        "版本閘門無從知道要比對哪一份 plugin.json")
            continue
        else:
            # 既不是字串也不是物件（list／int／bool…）。
            errs.append(f"::error file={prop(mp)}::{wc(entry.get('name'))} 的 source 既不是字串也不是物件"
                        f"（type={type(src).__name__}）—— 版本閘門不認得這種寫法")
            continue
        if rel is None:
            continue                           # 物件形式缺 path（上面已報 error）
        if "\x00" in rel:
            errs.append(f"::error file={prop(mp)}::{wc(entry.get('name'))} 的 source 含 NUL —— "
                        "作業系統不接受這種路徑，版本閘門無法比對")
            continue
        # #33 verify R5：先前直接 `repo / rel` 組路徑，完全沒有 containment 檢查。
        # 三條逃逸路徑實測都成立：(1) 絕對路徑 —— pathlib 的 `/` 遇絕對右運算元會**整段
        # 取代**左邊（`Path('/repo') / '/tmp/x'` == `/tmp/x`）；(2) `..` 不做正規化；
        # (3) symlink。後果有兩層：這道被標 CRITICAL 的版本同步閘門，可以被一個指到
        # repo 外（例如 maintainer 本機另一個 checkout）的 source 滿足 —— 同一份 commit
        # 在本機綠、在 CI 紅；而且這支在 `on: pull_request` 下會跑，fork PR 完全控制
        # marketplace.json，等於拿未受信任字串去讀任意 <X>/.claude-plugin/plugin.json。
        # 判定必須是 error 而非 continue —— 靜默跳過正是本 PR 一路在修的病。
        # #33 verify R7：登記必須在**所有** continue 之前。R6 把它放在 `..`／絕對路徑那道
        # 檢查**之後**，還在註解裡宣稱「順序是刻意的，避免反向檢查再罵一次」—— 那句是假的：
        # 實測 `source: "../evil"` 會同時得到「只能用相對路徑」與「沒有指向它的 entry」兩則
        # error，後者是假訊息（有 entry，只是非法）。R6 只測了 symlink 那條（它在登記之後）。
        claimed.add(pathlib.Path(os.path.normpath(repo_abs / rel)))
        if os.path.isabs(rel) or ".." in pathlib.PurePosixPath(rel).parts:
            errs.append(f"::error file={prop(mp)}::{wc(entry.get('name'))} 的 source 是 {wc(repr(src))} —— "
                        "本 repo 內的 plugin 只能用不含 '..' 的相對路徑。"
                        "絕對路徑與 '..' 會讓這道版本閘門去比對 repo 外的檔案")
            continue
        # #33 verify R6：R5 只對 **plugin 目錄** 做 containment，然後才把
        # `.claude-plugin/plugin.json` 接上去讀 —— **檢查的路徑不是實際讀的路徑**。
        # 實測：`plugins/evil/.claude-plugin -> /repo/外` 這個形狀完全不被擋，
        # 版本閘門拿了 repo 外的 plugin.json 當來源並印「marketplace 版本一致：evil 9.9.9 ✓」。
        # 修法：對**最終要讀的那個檔**做判定；目錄那層也保留，兩層才涵蓋
        # 「目錄本身是 symlink」與「目錄合法但底下某層是 symlink」兩種形狀。
        # 登記用 normpath 而非 resolve：反向檢查那側枚舉的是 repo 內的實際目錄，
        # 兩側必須用同一種正規化才比得起來。
        try:
            resolved = (repo / rel).resolve()
            pj = (resolved / ".claude-plugin" / "plugin.json").resolve()
            # 先 `stat()` 再 `is_file()`：Python 3.14 起 `is_file()` 把過長、沒有權限等錯誤一律回 False，訊息會變成「該處沒有 plugin.json」；`stat()` 照樣拋出。
            try:
                pj.stat()
                pj_there = pj.is_file()
            except (FileNotFoundError, NotADirectoryError):
                pj_there = False
        except (OSError, RuntimeError) as e:       # 路徑過長、symlink 迴圈（3.12 以前是 RuntimeError）等；接在這裡，後面的 entry 與反向檢查才會照跑
            errs.append(f"::error file={prop(mp)}::{wc(entry.get('name'))} 的 source 無法解析（{wc((e.strerror if isinstance(e, OSError) else None) or e)}）："
                        f"{wc(repr(src))} —— 版本閘門無法比對")
            continue
        outside = [p for p in (resolved, pj) if not _inside(p, repo_abs)]
        if outside:
            errs.append(f"::error file={prop(mp)}::{wc(entry.get('name'))} 的 source {wc(repr(src))} "
                        f"解析後落在 repo 外（{wc(outside[0])}）—— 可能是 symlink。"
                        "版本閘門只能比對本 repo 內的 plugin")
            continue
        if not pj_there:
            errs.append(f"::error file={prop(mp)}::{wc(entry.get('name'))} 的 source 指向 {wc(src)}，"
                        "但該處沒有 .claude-plugin/plugin.json")
            continue
        pj_obj = load_obj(pj, pj, errs)
        if pj_obj is None:
            continue
        pj_ver = pj_obj.get("version")
        # #33 verify R9：先前 `entry.get("name")` 只出現在錯誤訊息字串裡，**從未參與判定** ——
        # 於是「entry 名字錯了」這個最貼近使用者症狀的形狀完全不在守備範圍：把 name 刪掉或
        # 打成 `pai-lense`，版本與路徑都對，validator 印 ✓、反向檢查也因目錄已被 claim 而通過，
        # 而使用者 `/plugin install pai-lenses@…` 裝不到。root CLAUDE.md 把版本同步標為
        # CRITICAL 並宣稱「機械閘門守這條」—— 那句話漏掉了身分這一半。
        ent_name, pj_name = entry.get("name"), pj_obj.get("name")
        if not ent_name:
            errs.append(f"::error file={prop(mp)}::有一個指向 {wc(rel)} 的 entry 沒有 name —— "
                        "使用者 `/plugin install <name>@<marketplace>` 沒有名字可用")
        elif not isinstance(pj_name, str) or not pj_name:
            errs.append(f"::error file={prop(pj)}::plugin.json 沒有 name（非空字串）—— Claude Code 拒絕安裝這個 plugin")
        elif ent_name != pj_name:
            errs.append(f"::error file={prop(mp)}::entry name '{wc(ent_name)}' 與 {wc(rel)} 的 "
                        f"plugin.json name '{wc(pj_name)}' 不一致 —— 兩者必須相同，"
                        "否則使用者用哪一個名字都可能裝不到")
        if resolved in claimed_paths:
            errs.append(f"::error file={prop(mp)}::有兩個 entry 指向同一個目錄 {wc(rel)} —— "
                        "無法判斷哪一個才是那個 plugin 的 entry")
        claimed_paths.add(resolved)

        seen += 1
        mp_ver = entry.get("version")
        # #33 verify R7：先前只有 pack 自己的 check_version 驗 semver 格式，主 plugin 的
        # 非 semver 版本一路綠燈 —— 與 root CLAUDE.md「這條對每一個 plugin 各自成立」不符。
        # cache 目錄名不是 semver 時 consumer 的 glob 定位不到，那是逐 plugin 成立的失敗。
        for label, val in (("plugin.json", pj_ver), ("marketplace.json", mp_ver)):
            if val is not None and version_tuple(val) is None:
                errs.append(f"::error file={prop(mp)}::{wc(entry.get('name'))} 的 {wc(label)} version "
                            f"'{wc(val)}' 不是 semver —— cache 目錄名會退回 commit SHA 或 unknown，"
                            "consumer 的 semver glob 定位不到這個 plugin")
        # #33 verify R4：先前 `mp_ver != pj_ver` 把「兩邊都沒有 version」判為一致並印 ✓ ——
        # 而那正是 pack README 說會讓 pack 靜默消失（cache 目錄名不是 semver）的條件。
        if pj_ver is None or mp_ver is None:
            errs.append(
                f"::error file={prop(mp)}::{wc(entry.get('name'))} 缺 version"
                f"（plugin.json={wc(repr(pj_ver))}、marketplace.json={wc(repr(mp_ver))}）。"
                "兩邊都沒有不是「一致」—— cache 目錄名會退回 commit SHA，consumer 定位不到"
            )
        elif mp_ver != pj_ver:
            errs.append(
                f"::error file={prop(mp)}::{wc(entry.get('name'))} version 不同步 —— "
                f"plugin.json={wc(pj_ver)} 但 marketplace.json={wc(mp_ver)}。"
                "兩者不一致時使用者 /plugin update 收不到新版，且不會有任何錯誤訊息"
            )
        else:
            print(f"marketplace 版本一致：{wc(entry.get('name'))} {wc(pj_ver)} ✓")
        # #33 verify R6：這道閘門先前只比對 version，對 description 完全無視 ——
        # 而本 PR 自己就製造了那個漂移（plugin.json 換成 v2.23.0 的說明、marketplace
        # 仍停在 v2.21.0），使用者看到的版本是 2.23.0、描述卻是兩版前的文字。
        # 剛立起來的閘門對它自己造成的漂移是盲的。warning 而非 error：description 不同步
        # 不會讓人裝不到東西（version 會），但兩份敘述指向不同版本區間仍是缺陷。
        pj_desc = pj_obj.get("description")      # R11 #13：同一份已解析的物件，不再重讀重解
        mp_desc = entry.get("description")
        if pj_desc is not None and mp_desc is not None and pj_desc != mp_desc:
            emit(f"::warning file={prop(mp)}::{wc(entry.get('name'))} 的 description 兩處不同步 —— "
                  "使用者在 /plugin 看到的是 marketplace 那份，可能在敘述舊版本的內容")
        # #33 verify R11 #3：上面那道閘門只比兩份**彼此**是否相同 —— rebase 把 version 改成
        # 2.24.0 而兩份 description 都還寫「v2.23.0: …」時，它印綠。description 若以
        # `v<semver>:` 標示「這一版帶來什麼」，最新（第一個）那個版號必須等於 version 欄。
        for label, desc in (("plugin.json", pj_desc), ("marketplace.json", mp_desc)):
            # R13 logic N2：`\bv` 在 CJK 相黏時（「補齊v0.0.1:」）不成立 —— \b 兩側都是 \w。
            # 改成「前一個字元不是 ASCII 英數」，讓中文緊鄰的版號也算「第一個」。
            m_desc = re.search(r"(?<![A-Za-z0-9])v(\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?):", str(desc or ""))
            if m_desc and pj_ver and m_desc.group(1) != pj_ver:
                emit(f"::warning file={prop(mp)}::{wc(entry.get('name'))} 的 {wc(label)} description 最新一段標示 "
                      f"v{wc(m_desc.group(1))}，但 version 是 {wc(pj_ver)} —— 使用者會把這一版的內容"
                      "歸給另一個版號。發版時 description 的版號前綴要跟著改")
    if seen == 0:
        errs.append(f"::error file={prop(mp)}::沒有任何本 repo 內的 plugin 被檢查 —— 這個檢查形同虛設")

    # 反向：檔案系統 → marketplace entry。缺 entry 的 plugin 使用者根本裝不到，
    # 而正向迴圈**結構上**看不到它（它不在 plugins 陣列裡）。#33 verify R6。
    for found in sorted(repo_abs.glob("plugins/*/.claude-plugin/plugin.json")):   # READ-SITE 19/24
        pdir = found.parent.parent
        # #33 verify R11 #12：`glob` 會跟隨 symlink —— 五處 `_inside` 硬化漏了這第六處，
        # `plugins/evil -> repo 外` 的 plugin.json 會被讀。與正向路徑同一判準：先判、再讀。
        if not _inside(found.resolve(), repo_abs):
            errs.append(f"::error file={prop(mp)}::{wc(pdir.relative_to(repo_abs))} 解析後落在 repo 外"
                        "（可能是 symlink）—— 拒絕讀取。validator 只能讀本 repo 內的 plugin")
            continue
        if pathlib.Path(os.path.normpath(pdir)) not in claimed:
            # 先看有沒有「名字對得上但 source 指錯地方」的 entry —— 訊息要指向真正的修法。
            # #33 verify R12（security #2）：這裡先前是唯一沒走 load_obj 的 JSON 讀取點 ——
            # `{"name":[]}` 在下面的 `in` 上拋 TypeError、非 UTF-8 拋 UnicodeDecodeError，
            # 兩者都是裸 traceback、零 annotation、已累積的 errs 全部消失。load_obj 的 docstring
            # 逐字寫著這個後果，R9/R10 修了三個站點、漏了這第四個。
            found_obj = load_obj(found, found, errs)
            dir_name = found_obj.get("name") if found_obj else None
            if not isinstance(dir_name, str):
                dir_name = None
            # #33 verify R11 #8：存在性用 key 判，不用值判 —— `named_entries[name]` 存的是
            # source 的**值**，entry 忘了寫 source（或寫 null）時值就是 None，先前的
            # `culprit is not None` 把它與「沒有這條 entry」混為一談，最常見的寫錯仍被導向
            # 「再加一條 entry」。
            if dir_name in named_entries:
                culprit = named_entries[dir_name]
                shown = "（entry 沒有 source 欄位）" if culprit is None else f"（{wc(repr(culprit))}）"
                errs.append(
                    f"::error file={prop(mp)}::有一個名為 {wc(dir_name)} 的 entry，但它的 source "
                    f"{wc(shown)}沒有指向 {wc(pdir.relative_to(repo_abs))} —— "
                    "**要修的是那條 entry 的 source，不是再加一條 entry**")
            else:
                errs.append(
                    f"::error file={prop(mp)}::{wc(pdir.relative_to(repo_abs))} 有 plugin.json，"
                    f"但 marketplace.json 裡沒有指向它的 entry —— 使用者 "
                    f"`/plugin install {wc(pdir.name)}@<marketplace>` 會直接裝不到，且沒有任何錯誤訊息")



def _in_tree(repo, ref, path):
    """`path` 在 `ref` 的樹裡嗎。"""
    # READ-SITE 4/24
    return subprocess.run(["git", "cat-file", "-e", f"{ref}:{path}"],
                          cwd=repo, capture_output=True).returncode == 0


def _find_pack_at(repo, ref, pj_rel, name):
    """找出 `pj_rel` 這個檔在 `ref` 時的舊路徑（用來偵測 pack 改名）。找不到回 None。

    #33 verify R9：R7 的版本只靠 `plugin.json` 的 `name` 欄比對，而 validate.py 從頭到尾
    **沒有任何地方驗證 `name`**。於是「目錄改名 + 同時改 plugin 名」（很常見的一個 PR）
    或 `name` 缺席，改名偵測整條失效 —— 實測 rc=0，印出「本次在新增整個 pack…**這是唯一
    合法的略過情境**」，而那句話在這條路徑上是假的，會讓 reviewer 停止追問。

    改成**先問 git**：`git diff --name-status -M` 的 rename detection 是按內容相似度，
    不依賴檔案裡的任何欄位。git 認不出來時（改動太大）才退回 name 比對當第二來源。"""
    # 偵測 pack **目錄**的改名，不是單一檔案的：plugin.json 內容常常跟著改
    # （改目錄通常也改 plugin 名），git 就把它判成 A+D 而非 R —— 但同一次改名裡
    # 其他檔案（README/LICENSE/scripts）仍是 R100。取多數決還原舊的 pack 根目錄。
    pack_rel = pj_rel[: -len("/.claude-plugin/plugin.json")]
    # pack 在 ref 就在現在的路徑 → 不是改名。先問這一句：git 把「從別處搬進 pack 的一個檔」也報成 rename，
    # 下面的投票就會把那個來源目錄當成 pack 的舊位置 —— 從別的 pack 搬進來的 lens 於是不要求 bump。
    if _in_tree(repo, ref, pj_rel):
        return None
    # READ-SITE 3/24
    dt = subprocess.run(["git", "diff", "--name-status", "-M", ref, "HEAD"],
                        cwd=repo, capture_output=True, text=True, errors="replace")
    if dt.returncode == 0:
        votes = {}
        for line in dt.stdout.splitlines():
            parts = line.split("\t")
            if len(parts) != 3 or not parts[0].startswith("R"):
                continue
            old_path, new_path = parts[1], parts[2]
            prefix = pack_rel + "/"
            if not new_path.startswith(prefix):
                continue
            suffix = new_path[len(prefix):]
            if old_path.endswith("/" + suffix):
                old_pack = old_path[: -(len(suffix) + 1)]
                # #33 verify R12（logic L3 / DA-6）：下面這個守衛與 `candidate != pj_rel` 在**目前的
                # 入口條件**（`old_path.endswith("/" + suffix)`）下依構造不可達 —— old_pack == pack_rel
                # 蘊含 old_path == new_path，而 git 不會對同一條路徑輸出 R。
                # 「沒改名時回 None」由函式開頭的 `_in_tree(repo, ref, pj_rel)` 負責。
                # 保留為防禦（入口一放寬就會變回 load-bearing，R11 #5 才剛動過隔壁），
                # 對應的兩個 mutation 靶列在 EXPECTED_SURVIVE、不算「可能缺測試」。
                if old_pack != pack_rel:
                    votes[old_pack] = votes.get(old_pack, 0) + 1
        if votes:
            old_pack = max(votes, key=votes.get)
            candidate = f"{old_pack}/.claude-plugin/plugin.json"
            # 舊位置在 HEAD 還有一份 plugin.json → 那個 plugin 沒有搬走，只是有檔案搬過來
            #（新增 pack 的同一個 PR 從主 plugin 搬一個檔進來時，會拿主 plugin 的版本來比）。
            if _in_tree(repo, ref, candidate) and not _in_tree(repo, "HEAD", candidate):
                return candidate
    if not name:
        return None
    # READ-SITE 5/24
    ls = subprocess.run(["git", "ls-tree", "-r", "--name-only", ref],
                        cwd=repo, capture_output=True, text=True, errors="replace")
    if ls.returncode != 0:
        return None
    for path in ls.stdout.splitlines():
        if not path.endswith(".claude-plugin/plugin.json"):
            continue
        # READ-SITE 6/24
        blob = subprocess.run(["git", "show", f"{ref}:{path}"],
                              cwd=repo, capture_output=True, text=True, errors="replace")
        if blob.returncode != 0:
            continue
        try:
            obj = json.loads(blob.stdout)
        except json.JSONDecodeError:
            continue
        # 現路徑不會出現在這裡（函式開頭已回 None），所以找到的一定是**舊**路徑。
        if isinstance(obj, dict) and obj.get("name") == name:
            return path
    return None


def resolve_cmp_base(root, errs, base, event=None):
    """把 `--base`／`--event` 收斂成**兩道 bump 閘門共用的單一比較基準** cmp_base；拿不到回 None。

    兩道閘門：層 ② 的 `check_bumped`（`lenses/*.csv` → pack 版本）與層 ① 的
    `check_builtin_bumped`（`PROFILES` → 主 plugin 版本，#42）。#42 之前這段住在 `check_bumped`
    開頭；抽出來是因為第二道閘門若自己再解析一次，同一次執行會有**兩份 base 規格**（正是下面 R5
    修的形狀），而且 CI 拿不到 base 時會印兩次「沒有跑」。回 None 的每一條路徑都已在這裡回報
    （error／notice／note），呼叫端對 None 一律靜默 return。

    #33 verify R5：先前變更清單用三點 `base...HEAD`（= merge-base(base,HEAD) → HEAD），
    版本卻用 `git show base:`（= base **本身**）—— **兩個不同的比較基準**。在分岔歷史下
    這不只是不一致，而是漏檢：對 main force-push 時 `event.before`（B）與新 tip（C）的
    merge-base 是更早的 A，`git diff B...C` 完全看不見「B→C 之間 lens 被回退或刪掉」，
    validator 會印「無需 bump ✓」。

    改法：**先把 base 收斂成單一個 cmp_base，變更清單與舊版本都從它取**。
    語意由 event 決定 —— PR 要問「這個 PR 引入了什麼」（merge-base），
    push 要問「這次 push 讓 main 的樹變成什麼」（exact tree，兩點）。"""
    repo = repo_root(root)
    if repo is None:
        return                                   # 回報集中在 report_no_repo()（R14 L-1）
    if not base:
        # #33 verify R4：CI 的 push-to-main 事件沒有 pull_request.base.sha，先前會走到這裡
        # 靜默略過 —— 「CI 宣稱的核心發布閘門在 push-to-main 上結構性不存在」。
        # #33 verify R5：但 R4 的修法讓 `workflow_dispatch` **永遠紅** —— 那個事件既沒有
        # pull_request.base.sha 也沒有 event.before。一個結構上不可能綠的檢查，下一個人
        # 會直接把 fail-loud 拿掉，連 PR/push 的守備一起失去。改成看事件與執行環境分流：
        # 手動觸發／本機執行留可見紀錄（那不是發布事件），CI 的 PR/push 拿不到才是設定壞了。
        if event == "workflow_dispatch":
            emit("::notice::手動觸發（workflow_dispatch）沒有 base ref —— bump 檢查本次未執行。"
                  "它守的是 PR 與 push 的發布路徑，手動重跑不是發布事件")
            return
        if os.environ.get("GITHUB_ACTIONS") != "true":
            print("note: 本機執行且未給 --base —— bump 檢查未跑（CI 會跑）。"
                  "要在本機驗這一條：--base <上游分支>（預設走 merge-base 語意）")
            return
        # #33 verify R7：先前一律說「workflow 沒把 base 傳進來」。但 push 事件的
        # `event.before` 在**建立分支**與 **main 被重建**時是全零 SHA，workflow 依約定
        # 傳空字串 —— 那不是設定壞了，是這個事件本來就沒有前一個狀態可比。
        # 把責任推給 workflow 會讓人去改一個沒有壞的地方。
        if event == "push":
            errs.append(
                "::error::push 事件拿不到 base（`event.before` 為全零）——**bump 檢查沒有跑**"
                "（不是「無需 bump」）。全零通常代表這是新建立的分支，或 main 剛被重建；"
                "兩種情況都沒有前一個狀態可比。若這次 push 動了 lens，請人工確認版本已 bump")
        else:
            errs.append(
                "::error::CI 裡沒有 base ref，無法判斷「改了 lens 卻沒 bump」——"
                f"事件是 {event or '<unknown>'}，workflow 沒把 base 傳進來"
                "（pull_request 用 base.sha、push 用 event.before）")
        return
    # #33 verify R4：先前只堵 returncode != 0。git 對「pathspec 指向 base 不存在的路徑」
    # 是成功 + 空輸出 —— 與「真的沒改」不可區分。先確認 base 這個 ref 本身存在。
    # READ-SITE 8/24
    if subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}"],
                      cwd=repo, capture_output=True).returncode != 0:
        # #33 verify R6：先前訊息一律叫人「確認 checkout 帶 fetch-depth: 0」。但對
        # push 事件最常見的成因是 **force-push**：舊 tip（event.before）已不被任何 ref
        # 指到，`actions/checkout` 只 fetch ref 可達的物件，fetch-depth: 0 也拿不到它。
        # 照那句建議做完全無效。誠實的處置是說清楚「這個情境無法判定」而不是給錯的補救。
        if event == "push":
            errs.append(
                f"::error::base '{wc(base)}' 不在本地歷史內 —— bump 檢查**沒有跑**（不是「無需 bump」）。"
                "push 事件最常見的成因是 force-push：舊 tip 已不被任何 ref 指到，"
                "`actions/checkout` 只 fetch ref 可達的物件，`fetch-depth: 0` 也拿不到它。"
                "**force-push 到 main 不在這道閘門的守備範圍**；請人工確認這次 push 有沒有動 lens")
        else:
            errs.append(f"::error::base ref '{wc(base)}' 不在本地歷史內 —— bump 檢查沒有跑。"
                        "CI 請確認 checkout 帶 fetch-depth: 0")
        return
    # #33 verify R6：先前 `--event` 缺省 → exact-tree。但本檔自己印的提示叫人在本機跑
    # `--base main`，而 main 常常已經前進 —— 實測一個**完全沒碰 lenses/** 的分支照著做，
    # 會拿到「lenses/ 改了（…code.csv）但版本沒有增加」的假失敗，還指名一個它沒動過的檔案。
    # 缺省的問題是「我的分支引入了什麼」，那是 merge-base 語意；exact-tree 只在 push 事件
    # （「這次 push 讓 main 變成什麼」）才是對的，而 CI 一律會傳 --event。
    cmp_base = base
    if event != "push":
        # READ-SITE 9/24
        mb = subprocess.run(["git", "merge-base", base, "HEAD"],
                            cwd=repo, capture_output=True, text=True, errors="replace")
        if mb.returncode != 0 or not mb.stdout.strip():
            errs.append(f"::error::算不出 merge-base({base}, HEAD)：{wc(mb.stderr.strip())}。"
                        "這不是「無需 bump」—— 是這道閘門沒有跑")
            return
        cmp_base = mb.stdout.strip()
        print(f"bump 檢查基準：merge-base({wc(base[:12])}, HEAD) = {wc(cmp_base[:12])}"
              f"（{event or '預設'}：問「這個分支引入了什麼」）")
    else:
        print(f"bump 檢查基準：{base[:12]} 本身（push：exact-tree）")
    return cmp_base


def check_bumped(root, errs, cmp_base):
    """改了 `lenses/*.csv` 就**必須** bump pack 的版本（相對 cmp_base 增加），不只是「兩處一致」。

    cmp_base 由 `resolve_cmp_base()` 在 main() 算一次、與層 ① 的 `check_builtin_bumped()` 共用（#42）——
    兩道 bump 閘門對同一次執行只能有一個比較基準；拿不到基準時的回報也只在那裡印一次。"""
    repo = repo_root(root)
    if repo is None or cmp_base is None:
        return                                   # 回報集中在 report_no_repo() / resolve_cmp_base()
    # #33 verify R6：先前寫死 "plugins/pai-lenses/…"。`root` 與 `repo` 都已知，
    # 導得出來卻選擇寫死 —— 實測 `git mv plugins/pai-lenses plugins/lens-pack` 之後，
    # 下一個 commit 起每一次 lens 變更都印「無需 bump ✓」而完全不受守護。
    # 位置耦合造成的假綠燈，正是本 PR 反覆在修的那一類。
    pack_rel = root.resolve().relative_to(repo.resolve()).as_posix()
    # #33 verify R13（security S1）：R12 說「反向 glob 是唯一沒走 load_obj 的 JSON 讀取點」——假的，
    # 這裡的 except 少列 UnicodeDecodeError，非 UTF-8 的 plugin.json 讓整支 crash、零 annotation。
    # 同一類的另一個站點是所有 `subprocess.run(text=True)`（git 輸出的解碼）—— 一律 errors="replace"。
    # **這句不再只是散文**（R20 → R21）：`test_validate.py` 的
    # `test_every_decoding_call_site_survives_undecodable_bytes` 對全檔做 AST 不變式——任何會解碼
    # 外部位元組的呼叫，要嘛帶 `errors=`，要嘛包在接得住 `UnicodeDecodeError` 的 try 裡。11 個站點
    # 逐一拆掉各自驗過會紅；零豁免清單，新站點自動涵蓋。
    pack_name = None
    _pj_path = root / ".claude-plugin" / "plugin.json"
    if _inside(_pj_path.resolve(), repo.resolve()):          # R13 logic N1：第九處 containment
        try:
            _pk = json.loads(_pj_path.read_text(encoding="utf-8"))          # READ-SITE 7/24
            pack_name = _pk.get("name") if isinstance(_pk, dict) else None
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            pack_name = None
    rel = f"{pack_rel}/lenses"
    pj_rel = f"{pack_rel}/.claude-plugin/plugin.json"
    # #33 verify R6：R5 把「變更清單」與「舊版本」統一到 cmp_base，但**漏了第三個讀取點**
    # —— `now` 當時是從工作目錄的 plugin.json 讀的。同一次執行裡 changed 看 committed
    # history、now 看 working tree，還是兩個基準。CI 裡兩者相同所以看不出來；但本檔自己
    # 印的提示叫人在本機用 `--base <ref>` 驗，照做（改了 lens 還沒 commit）實測會得到：
    #   lenses/ 相對 base 無變更 —— 無需 bump ✓      ← 肯定式綠燈，且是假的
    #   lenses/code.csv: 2 條 lens ✓                ← 同一次執行看到了那條新 lens
    # 現在三個讀取點全部取自 committed history，並且**先**把未 commit 的差異講出來 ——
    # 那句提示必須在「無變更」那條路徑上也印得到，否則假綠燈依舊。
    # READ-SITE 10/24
    dirty = subprocess.run(["git", "status", "--porcelain", "--", rel, pj_rel],
                           cwd=repo, capture_output=True, text=True, errors="replace")
    if dirty.returncode == 0 and dirty.stdout.strip():
        # porcelain v1 = 2 個狀態字元 + 1 個空白 + 路徑。**不可**先 strip() 整個 stdout：
        # 那會吃掉第一行的前導空白（` M path` → `M path`），ln[3:] 就多切一個字元。
        paths = [ln[3:] for ln in dirty.stdout.splitlines() if len(ln) > 3]
        emit("::warning::工作目錄有未 commit 的變更，bump 檢查**只涵蓋已 commit 的內容**："
              + wc(", ".join(paths)))
    # #33 verify R10 M3：改名偵測先前只讓「舊版本」那一側 rename-aware，**變更清單這一側
    # 用的仍是新路徑** —— pack 目錄一改名，舊路徑下的每個 lens 在新路徑上都算「新增」，
    # `changed` 必然非空，於是一次**純目錄搬移**（lens 內容零變動）被要求 bump 版本。
    # 同一次執行裡「版本那一側知道這是改名，變更清單那一側不知道」—— 與 R5/R6 反覆在修的
    # 「同一次執行用兩個基準」同形，只是這次的兩側是 rename-aware vs rename-blind。
    moved_pj = _find_pack_at(repo, cmp_base, pj_rel, pack_name)
    pathspec = [rel]
    if moved_pj:
        old_lens = moved_pj[: -len("/.claude-plugin/plugin.json")] + "/lenses"
        pathspec = [old_lens, rel]
    # READ-SITE 11/24
    changed = subprocess.run(
        ["git", "diff", "--name-status", "-M", cmp_base, "HEAD", "--", *pathspec],
        cwd=repo, capture_output=True, text=True, errors="replace")
    if changed.returncode != 0:
        errs.append(f"::error::bump 檢查無法執行：{wc(changed.stderr.strip())}。"
                    "這不是「無需 bump」—— 是這道閘門沒有跑")
        return
    # 純改名（R100，內容零變動）不算 lens 有變更；R<100 表示搬移時內容也改了，要算。
    # R11：但**檔名就是 profile** —— `lenses/code.csv → lenses/academic.csv` 也是 R100，
    # 卻把整批 lens 從一個 profile 搬到另一個，使用者 /plugin update 收不到。只有檔名
    # （profile）不變的 R100（也就是 pack 目錄搬家）才是純改名。
    real = []
    for line in changed.stdout.splitlines():
        parts = line.split("\t")
        if not parts or not parts[0]:
            continue
        if parts[0] == "R100" and len(parts) == 3 and parts[1].rsplit("/", 1)[-1] == parts[2].rsplit("/", 1)[-1]:
            continue
        real.append(parts[-1])
    if not real:
        msg = "lenses/ 相對 base 無變更（已 commit 的部分）—— 無需 bump ✓"
        if moved_pj:
            msg += "（偵測到純目錄改名，內容零變動）"
        print(msg)
        return
    pj = root / ".claude-plugin" / "plugin.json"
    # READ-SITE 12/24
    cur = subprocess.run(["git", "show", f"HEAD:{pj_rel}"],
                         cwd=repo, capture_output=True, text=True, errors="replace")
    if cur.returncode != 0:
        errs.append(f"::error file={prop(pj)}::HEAD 上沒有 {pj_rel} —— 無法與 base 比較版本。"
                    "這不是「無需 bump」")
        return
    # #33 verify R6：這兩處 json.loads 先前沒有 try。plugin.json 壞掉時整支 crash，
    # main() 的 `for e in errs: print(e)` 永遠到不了 —— check_version 與
    # check_marketplace_sync 已寫進 errs 的 ::error 一條都印不出來（GitHub 只拿到裸
    # traceback、零 annotation），而且後面兩項檢查整段被跳過。同一支檔案的其他函式
    # 都小心地把 JSONDecodeError 收成 errs，唯獨這裡沒有。
    # #33 verify R10：R9 把三個站點改走 load_obj，**漏了 check_bumped 裡的這兩個** ——
    # 非 dict 的 plugin.json 仍在 `.get()` 上拋 AttributeError、整支 crash，
    # 已累積的 ::error 一條都印不出來。同一個 commit 裡還在隔壁替 pack_name 加了
    # isinstance 守衛，可見想到過這件事，只補了一處。`load_obj` 的 `is_text` 參數
    # 正是為此而加，而它在 R9 出貨時**零呼叫端使用**。
    now_obj = load_obj(cur.stdout, pj, errs, is_text=True)
    if now_obj is None:
        return
    now = now_obj.get("version", "")
    # READ-SITE 13/24
    old = subprocess.run(
        ["git", "show", f"{cmp_base}:{pj_rel}"],
        cwd=repo, capture_output=True, text=True, errors="replace")
    if old.returncode != 0:
        # #33 verify R7：先前一律說「本次在新增整個 pack…這是唯一合法的略過情境」——
        # **pack 改名的那個 commit 也走這條**，而那不是新增。先在 base 的樹裡找同名 pack；
        # 找得到就是改名，用它的舊路徑比對，閘門照跑。找不到才是真的新增。
        moved = moved_pj
        if moved:
            # R17 regression F7：這個 `wc()` **目前沒有端到端測試網**（全輪 mutation 中它存活）。
            # 它不像 READ_SITES 第 9 條的 merge-base sha 那樣「結構上不可觸發」—— pack 目錄名是
            # PR 可控的，理論上測得出來，只是要在 fixture 裡真的改名一個 pack 才觸發得到這條路徑。
            # 明寫成已知缺口而不是假裝有網：R16 的 commit message 把六個站點一併說成「各釘測試與
            # 靶」，那句對這裡與 `:836` 不成立（那正是本 PR 反覆失守的形狀的最小殘留版本）。
            print(f"note: pack 在 base 時位於 {wc(moved[: -len('/.claude-plugin/plugin.json')])}"
                  f"（本次改名為 {pack_rel}）—— 用舊路徑比對版本")
            # READ-SITE 14/24
            old = subprocess.run(["git", "show", f"{cmp_base}:{moved}"],
                                 cwd=repo, capture_output=True, text=True, errors="replace")
            if old.returncode != 0:
                errs.append(f"::error::讀不到 base 上的 {wc(moved)} —— bump 檢查沒有跑")
                return
        else:
            print(f"note: base（{wc(cmp_base[:12])}）的樹裡找不到名為 '{wc(pack_name)}' 的 pack —— "
                  "本次在新增整個 pack，無前一版可比。這是唯一合法的略過情境")
            return
    # label 用 repo 相對路徑（R12 logic L2：先前的 `<sha>:<path>` 含裸 `:`，不是 runner 認得的
    # 任一種路徑慣例，annotation 貼不上）。base 那一側的身分寫進訊息由 errs 的上下文承擔。
    prev_obj = load_obj(old.stdout, pj_rel, errs, is_text=True)
    if prev_obj is None:
        return
    prev = prev_obj.get("version", "")
    tn, tp = version_tuple(now), version_tuple(prev)
    if tn is None or tp is None:
        errs.append(f"::error file={prop(pj)}::版本字串不是 semver（base={wc(repr(prev))}、現在={wc(repr(now))}），無法比較")
    elif tn <= tp:
        errs.append(
            f"::error file={prop(pj)}::lenses/ 改了（{wc(', '.join(real))}）"
            f"但版本沒有增加（base={wc(prev)} → 現在={wc(now)}）。"
            "版本沒變時使用者 /plugin update 收不到這些 lens，而且不會有任何錯誤訊息"
        )
    else:
        print(f"lenses/ 有變更且已 bump：{wc(prev)} → {wc(now)} ✓")


# 層 ① 的位置（#42）。與 check_csvs 的 lister／harness、builtin_lens_keys 的 catalog 同一種寫死：
# 主 plugin 目錄一搬，這些站點全部 fail-loud（找不到 lister／HEAD 上沒有 harness），不會安靜變綠。
MAIN_PLUGIN_REL = "plugins/parallel-ai-agents"
HARNESS_REL = f"{MAIN_PLUGIN_REL}/workflows/ensemble-workflow.js"
MAIN_PJ_REL = f"{MAIN_PLUGIN_REL}/.claude-plugin/plugin.json"
LISTER_REL = f"{MAIN_PLUGIN_REL}/bin/pai-list-profiles"


def _profiles_at(repo, lister, ref, label, errs):
    """回傳 `ref` 那一版 harness 的 PROFILES：`(標準形 JSON 文字, 其 json.loads 結果)`；拿不到回 None（已寫進 errs）。

    harness 取自 git 物件（`git show <ref>:<harness>`），不取工作目錄——與 check_bumped 的 R6 同一條規則：
    同一次執行的兩側都必須是 committed history。兩側都交給**同一支** lister（工作目錄的
    `bin/pai-list-profiles --json`，經 stdin 餵 harness 原始碼）求值與標準化，所以抽取法與序列化規則
    在兩側逐字相同；比對的是**求值後的值**，不是原始碼文字。

    **判定用文字，不用 json.loads 的 Python 值**（#42 verify R2）：Python 的 `False == 0`、`True == 1`、
    `1 == 1.0`，所以 `codexDefault: false` → `0` 在 dict 比較下「相同」，而 JS 端（harness 的消費者）看到的是
    不同型別。標準形 JSON 文字已經是 lister 定義的「值」（key 排序、型別保留），逐字比對才是那個定義；
    json.loads 只用於「非空物件」檢查與人讀的差異摘要。

    **已知限制：base 那一側也用 HEAD 的 lister 求值**（#42 verify R3）。lister 與 harness 之間有契約
    （Orchestration 分隔線、`meta` export 的形狀、純定義區不得引用 runtime globals）；一個 PR 若同時改了
    契約兩端（例如把分隔線改名、lister 跟著改），base 的 harness 用新 lister 抽不出 PROFILES → 這道閘門
    對該 PR **永遠紅**，bump 也救不了。這類契約變更必須拆成兩步：先讓 lister 同時接受新舊形狀（或先改
    harness 而 lister 兩者皆容），合併後再移除舊形狀。用 base 自己的 lister 求值 base 側可以避開，但那樣
    兩側的標準化規則就不再保證相同（lister 的序列化一改，每個 PR 都變成「PROFILES 改了」）——選擇前者。

    `label` 是 validator 自己組的字串（"HEAD" / "base"），進 annotation 不必 wc()；
    lister 的 stderr 一律不進 annotation（理由同 READ-SITE 17：它求值的是 PR 可控的 JS）。"""
    # READ-SITE 21/24
    blob = subprocess.run(["git", "show", f"{ref}:{HARNESS_REL}"],
                          cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if blob.returncode != 0:
        errs.append(f"::error::{label} 上讀不到 {HARNESS_REL} —— 層 ① 的 bump 閘門沒有跑（不是「無需 bump」）。"
                    "harness 若被搬走，validate.py 寫死的路徑也要一起改")
        return None
    # READ-SITE 22/24
    r = subprocess.run(["bash", str(lister), "--json"], input=blob.stdout,
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, "PAI_HARNESS": "-"})
    # 只有 base 側會撞上「lister↔harness 契約在本 PR 被改」（見 docstring 的已知限制）；HEAD 側求值失敗就是 HEAD 壞了。
    split_hint = ("若本 PR 改了 lister 與 harness 之間的契約（Orchestration 分隔線、meta export 形狀…），"
                  "base 那一版是用 HEAD 的 lister 求值的，會一直紅、bump 也救不了——"
                  "這類契約變更必須拆成兩個 PR／兩步：先讓 lister 新舊形狀皆容、合併後再改 harness。"
                  if label == "base" else "")
    if r.returncode != 0:
        errs.append(f"::error::無法求值 {label} 那一版的 PROFILES（pai-list-profiles --json rc={r.returncode}；"
                    "它求值的是 PR 可控的 JS，其 stderr 不進 annotation —— 本機執行 "
                    "`git show <ref>:" + HARNESS_REL + " | PAI_HARNESS=- bin/pai-list-profiles --json` 看原因）。"
                    "層 ① 的 bump 閘門沒有跑。" + split_hint)
        return None
    text = r.stdout.strip()
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        obj = None
    if not isinstance(obj, dict) or not obj:
        errs.append(f"::error::pai-list-profiles --json 對 {label} 沒有輸出非空的 JSON 物件 —— "
                    "PROFILES 抽取壞了，層 ① 的 bump 閘門沒有跑。" + split_hint)
        return None
    return text, obj


def _same(a, b):
    """差異摘要用的相等：以 JSON 序列化比較，所以 `false` 與 `0`、`true` 與 `1` **不**相等（#42 verify R2——
    Python 的 `==` 把它們當同一個值，摘要會漏掉判定看得到的差異）。"""
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def _profiles_delta(old, new):
    """人讀的差異摘要（供訊息用）。**判定不看它**——判定是兩側標準形文字是否逐字相同；這裡只負責把「哪裡變了」
    說出來。值全部來自 lister 的 stdout（PR 可控），呼叫端必須經 wc()。"""
    out = []
    for p in sorted(set(old) | set(new), key=str):
        if p not in old:
            out.append(f"+profile {p}")
            continue
        if p not in new:
            out.append(f"-profile {p}")
            continue
        a, b = old[p], new[p]
        if _same(a, b):
            continue
        if not (isinstance(a, dict) and isinstance(b, dict)):
            out.append(f"{p}")
            continue
        for f in sorted(set(a) | set(b), key=str):
            la, lb = a.get(f), b.get(f)
            if _same(la, lb):
                continue
            if f == "lenses" and isinstance(la, list) and isinstance(lb, list):
                before = len(out)
                ka = {str(x.get("key")): x for x in la if isinstance(x, dict)}
                kb = {str(x.get("key")): x for x in lb if isinstance(x, dict)}
                for k in sorted(set(ka) | set(kb)):
                    if k not in ka:
                        out.append(f"{p}: +lens {k}")
                    elif k not in kb:
                        out.append(f"{p}: -lens {k}")
                    elif not _same(ka[k], kb[k]):
                        out.append(f"{p}: ~lens {k}")
                if len(out) == before:
                    out.append(f"{p}.lenses（順序或重複 key）")
            else:
                out.append(f"{p}.{f}")
    return out or ["標準形 JSON 文字不同（摘要定位不到欄位）"]


def check_builtin_bumped(root, errs, cmp_base):
    """層 ① 的 bump 閘門（#42）：`PROFILES` 相對 cmp_base 有變 → 主 plugin 的版本**必須**增加。

    #42 之前「改 lens 必 bump」只守層 ②（`check_bumped` 看 `<pack>/lenses/*.csv`）。改層 ①——
    `workflows/ensemble-workflow.js` 的 `PROFILES`——而不 bump 主 plugin，CI 全綠、使用者 `/plugin update`
    收不到，沒有任何錯誤訊息。門檻最高的那一層反而沒有閘門。

    **怎麼判「PROFILES 變了」：比較兩側求值後的值，不比文字。**
      - 不用「ensemble-workflow.js 有沒有變」：那個檔絕大多數改動與 lens 無關（orchestration、Codex 治理、
        dedup…）。路徑判準會製造大量假陽性，而假陽性的下場通常是有人把閘門拿掉。
      - 不用 `references/builtin-lenses.csv` 的 diff（#42 提的方向 1）：它是**由 lens 產生**的投影——
        `daFocus`／`title`／`codexDefault`／`codexInstructions`／`codexMaxTime` 與 `lenses: []` 的 profile
        （`custom`）在裡面一列都沒有（與 READ_SITES 16／`pai-list-profiles` 檔頭同一個理由），改了看不見；
        它的新鮮度還要靠另一道 drift 檢查。
      - 用 `bin/pai-list-profiles --json`：與 profile 名稱閘門同一個抽取法（Orchestration 分隔線之前的純定義區、
        真的 JS engine 求值），輸出**標準形 JSON**——物件 key 排序、陣列保序、只收 JSON 原生型別
        （函式／Map／class instance 等**直接 fail-loud**，不讓 `JSON.stringify` 靜默丟掉）。
        兩側用同一支 lister，所以抽取與序列化規則逐字相同；判定是兩側標準形 JSON **文字**逐字相同與否
        （不是 json.loads 後的 Python 值——那會讓 `false`／`0` 相等，#42 verify R2）。
        代價：base 側也用 HEAD 的 lister 求值，lister↔harness 的契約變更必須拆兩步（見 `_profiles_at`，R3）。

    **什麼算「lens 改了」（決定，不是遺漏）**：`PROFILES` 標準形的**任何**差異——
      新增／刪除 profile 或 lens；lens 的 `key`／`focus`／`needsSrt` 或任何欄位；lens 在陣列中的**順序**
      （派發與報表順序跟著變）；profile 級的 `title`／`daFocus`／`codexDefault`／`codexInstructions`／
      `codexMaxTime`（CSV 描述不了、只能在層 ① 改的那些，也是 DA 與 Codex 讀的 prompt）。
      **`focus` 的純錯字修正也算**：focus 是 reviewer 逐字讀的 prompt，lens 是量測儀器——閘門分不出「錯字」與
      「語意」，也不該假裝分得出；而一個 patch bump 的成本幾乎是零。沒有豁免旗標。
      明確不算：原始碼排版（字串拆行、`+` 串接、註解、空白、物件 key 的書寫順序）、以及值相同的重構
      （把 focus 抽成常數）——求值後相同就是相同。`needsSrt: false` 顯式寫出 vs 省略**算**差異（標準形不同）；
      那是保守方向的假陽性，罕見且 bump 即解。
      **不在範圍**：`PROFILES` 以外的 harness 改動（orchestration 等）——那是一般的發版紀律，不是 lens 閘門；
      把它們也算進來就退化成上面第一個被否決的路徑判準。

    版本比對：主 plugin 的 `plugin.json`，HEAD 與 cmp_base 兩側都從 git 物件讀（與 check_bumped 同理）。
    marketplace entry 那一側不在這裡比：`check_marketplace_sync` 已保證 HEAD 上兩處相等，所以 plugin.json
    有增加 ⇔ entry 有增加。"""
    repo = repo_root(root)
    if repo is None or cmp_base is None:
        return                                   # 回報集中在 report_no_repo() / resolve_cmp_base()
    # 未 commit 的變更先講出來（R6 H2 的同一個理由：「無變更 ✓」那條路徑上也要看得到）。
    # lister 的方向相反（#42 verify R7）：harness／plugin.json 取自 git 物件、未 commit 的改動**不被**看見；
    # lister 取自工作目錄、未 commit 的改動**會被**用上。兩種都要講，但講法不同。
    # READ-SITE 20/24
    wip = subprocess.run(["git", "status", "--porcelain", "--", HARNESS_REL, MAIN_PJ_REL, LISTER_REL],
                         cwd=repo, capture_output=True, text=True, errors="replace")
    if wip.returncode == 0 and wip.stdout.strip():
        paths = [ln[3:] for ln in wip.stdout.splitlines() if len(ln) > 3]
        committed_only = [x for x in paths if x != LISTER_REL]
        if committed_only:
            emit("::warning::工作目錄有未 commit 的變更，層 ① 的 bump 檢查**只涵蓋已 commit 的內容**："
                 + wc(", ".join(committed_only)))
        if len(committed_only) != len(paths):
            emit(f"::warning::{LISTER_REL} 有未 commit 的修改 —— 層 ① 的 bump 檢查兩側都用**工作目錄**那份"
                 "（不是 HEAD 的）求值，這次的判定反映的是未 commit 的 lister")
    # **沒有「harness 檔沒變就跳過」的捷徑**（刻意）：第一版有一個 `git diff --quiet cmp_base HEAD -- <harness>`
    # 的捷徑，理由是「同一支 lister 對同一份 blob 必同輸出」。那只對一般檔成立——harness 若在 git 裡是
    # symlink（mode 120000），blob 是連結文字，指向的 repo 內檔案改了 PROFILES 而 blob 兩側相同，捷徑就印
    # 「無需 bump ✓」。拿掉捷徑後兩側一律求值：**對非惡意的 symlink**，連結文字（一個路徑）當 JS 求值會失敗
    # → fail-loud。這不是「必失敗」（#42 verify R5）：連結文字是任意位元組（可含換行），刻意寫成合法 JS——
    # 例如兩側都是同一段 `const PROFILES = {…}` 而真正的檔改了——就能讓兩側相同。威脅模型：能構造 git 裡的
    # 連結文字的只有 PR 作者本人，而同一個 CI job 本來就跑**該 PR 自己的** validate.py（作者可以直接刪掉這道
    # 閘門）。所以這道閘門防的是意外，不是對手；對手的邊界見檔頭（`on: pull_request` + 零 secrets）與人工 review。
    # 代價是每次多兩次 node 求值（百毫秒級），換掉一段要靠推理才守得住的程式碼。
    lister = repo / LISTER_REL
    if not lister.is_file() or not _inside(lister.resolve(), repo.resolve()):
        errs.append(f"::error::{MAIN_PLUGIN_REL}/bin/pai-list-profiles 不存在或解析後落在 repo 外 —— "
                    "拒絕執行。層 ① 的 bump 閘門沒有跑（無法判斷 PROFILES 有沒有變）")
        return
    head_side = _profiles_at(repo, lister, "HEAD", "HEAD", errs)
    base_side = _profiles_at(repo, lister, cmp_base, "base", errs)
    if head_side is None or base_side is None:
        return
    (new_text, new), (old_text, old) = head_side, base_side
    if new_text == old_text:                     # 判定：標準形文字逐字相同（#42 verify R2：不比 Python 值）
        print("層 ① PROFILES：求值後的 PROFILES 與 base 相同（已 commit 的部分）—— 主 plugin 無需 bump ✓")
        return
    delta = "、".join(_profiles_delta(old, new))
    # READ-SITE 23/24
    cur = subprocess.run(["git", "show", f"HEAD:{MAIN_PJ_REL}"],
                         cwd=repo, capture_output=True, text=True, errors="replace")
    # READ-SITE 24/24
    prv = subprocess.run(["git", "show", f"{cmp_base}:{MAIN_PJ_REL}"],
                         cwd=repo, capture_output=True, text=True, errors="replace")
    if cur.returncode != 0 or prv.returncode != 0:
        errs.append(f"::error file={prop(MAIN_PJ_REL)}::PROFILES 改了（{wc(delta, 400)}），但 "
                    f"{'HEAD' if cur.returncode != 0 else 'base'} 上沒有 {MAIN_PJ_REL} —— 無法比較版本。"
                    "這不是「無需 bump」")
        return
    now_obj = load_obj(cur.stdout, MAIN_PJ_REL, errs, is_text=True)
    prev_obj = load_obj(prv.stdout, MAIN_PJ_REL, errs, is_text=True)
    if now_obj is None or prev_obj is None:
        return
    now, prev = now_obj.get("version", ""), prev_obj.get("version", "")
    tn, tp = version_tuple(now), version_tuple(prev)
    if tn is None or tp is None:
        errs.append(f"::error file={prop(MAIN_PJ_REL)}::主 plugin 版本字串不是 semver"
                    f"（base={wc(repr(prev))}、現在={wc(repr(now))}），層 ① 的 bump 無法比較")
    elif tn <= tp:                               # 層 ①：PROFILES 變了而主 plugin 版本沒有增加
        errs.append(
            f"::error file={prop(MAIN_PJ_REL)}::層 ① 的 PROFILES 改了（{wc(delta, 400)}）"
            f"但 parallel-ai-agents 的版本沒有增加（base={wc(prev)} → 現在={wc(now)}）。"
            "版本沒變時使用者 /plugin update 收不到這些 lens，而且不會有任何錯誤訊息。"
            "bump plugin.json 與 marketplace.json 的 entry（兩處必須一致）")
    else:
        print(f"層 ① PROFILES 有變更（{wc(delta, 400)}）且主 plugin 已 bump：{wc(prev)} → {wc(now)} ✓")


def check_lens_dir_shape(root, errs):
    """`lenses/` 下只能有單層、小寫 `.csv`，檔名即 profile。

    #33 verify R4：先前用 `glob("*.csv")`，`lenses/academic.CSV` 與 `lenses/sub/x.csv`
    完全不會被任何檢查看到 —— 貢獻者正確 bump、CI 全綠，而那些 lens 根本不會被載入。"""
    d = root / "lenses"
    # #33 verify R10：R9 的 symlink 守衛只作用在 lenses/ 的**直接條目**上，`lenses/` 目錄
    # **自己**是 symlink 時整個逃逸 —— 實測把它指向 repo 外的目錄，validator 會把該目錄的
    # 檔名逐一印進 CI annotation，並讀取其中的檔案、把第一行內容印出來。
    # 「同類洞只修一半」在同一輪裡又發生一次；`_inside` 已是現成的共用函式。
    # #33 verify R14（logic L-1）：先前 `repo_root()` 為 None 時整段跳過——R9 標 HIGH 的 symlink 外洩
    # 就回來了。邊界退回 pack 自身（與 check_version 的 `repo_root(root) or root` 同形）。
    repo_abs = (repo_root(root) or root).resolve()
    if not _inside(d.resolve(), repo_abs):
        errs.append(f"::error::{d.relative_to(root)} 解析後落在 repo 外"
                    "（可能是 symlink）—— 拒絕讀取。validator 只能讀本 repo 內的 lens")
        return []
    if not d.is_dir():
        errs.append(f"::error::找不到 {d} —— 空的 pack 不貢獻任何東西")
        return []
    if d.is_symlink():
        errs.append(f"::error file={ann_path(d, root)}::lenses/ 自己不能是 symlink —— git 只記它指到哪裡，"
                    "之後改了裡面的 lens，bump 閘門看不到，已安裝的使用者收不到新版")
        return []
    good = []
    for p in sorted(d.iterdir()):                                        # READ-SITE 15/24
        rel = ann_path(p, root)
        # #33 verify R6：先前用 `p.suffix != ".csv"` 判定，而 pathlib 對 dotfile 回傳空
        # suffix（`Path(".DS_Store").suffix == ""`）→ 一個 .DS_Store 就讓整支 exit 1，
        # 訊息還說它是「大小寫不同的 csv」。本 pack 自己的 .gitignore 就只有 .DS_Store
        # 一行（併回本 repo 後那份已刪，由 repo 根的 .gitignore 承接）—— 作者清楚知道 macOS
        # 會生成它；CI 是乾淨 checkout 永遠碰不到，
        # 只有「貢獻者本機跑同一支」這條本 PR 主打的路徑會被卡死。
        # #33 verify R9：但 R6 的修法是「所有 dotfile 一律忽略」—— 一個總括判準吃掉了
        # 一個封閉列舉（正是 rules/common-spec-prose-enumeration.md 點名的形狀）。
        # `.lecture.csv` 這種明顯是 lens 的檔案會靜默消失：consumer 不載入隱藏檔，
        # 而 validator 因為 good 非空仍然 exit 0。改成白名單 OS artifact。
        if p.name in OS_ARTIFACTS:
            continue
        if p.name.startswith(".") and p.suffix == ".csv":
            errs.append(f"::error file={rel}::隱藏的 .csv —— consumer 只讀 "
                        "lenses/<profile>.csv，點開頭的檔案不會被載入。"
                        "要嘛改名（去掉前面的點），要嘛刪掉")
            continue
        if p.name.startswith("."):
            emit(f"::warning file={rel}::lenses/ 下有不認識的隱藏檔 —— 已略過。"
                  "若它其實是 lens，改名（去掉前面的點）才會被載入")
            continue
        # #33 verify R9：`check_marketplace_sync` 花了兩輪把 containment 修到「實際要讀的
        # 那個檔」，但**同一支檔案讀 lens CSV 的路徑完全沒有對應防護** —— 檔案型 symlink 的
        # `is_dir()` 為 False、suffix 為 `.csv`，直接進 good，隨後 `path.open()` 跟隨到
        # repo 外。此 job 掛在 `on: pull_request`，fork 完全控制 repo 內容；而
        # 「header 必須含 key 與 focus（現在是 {fieldnames}）」這類訊息還會把目標檔第一行
        # 原文印進 CI annotation。同類洞只修一半，正是本 PR 反覆出現的形狀。
        if p.is_symlink():
            errs.append(f"::error file={rel}::lenses/ 下不能有 symlink —— "
                        "它會讓 validator 讀到 repo 外的檔案，並可能把該檔內容印進 CI log")
            continue
        if p.is_dir():
            errs.append(f"::error file={rel}::lenses/ 下不能有子目錄 —— consumer 只讀 "
                        "lenses/<profile>.csv 單層，放在這裡的 lens 不會被載入")
        elif p.suffix != ".csv":
            errs.append(f"::error file={rel}::副檔名必須是小寫 .csv（現在是 '{wc(p.suffix)}'）—— "
                        "consumer 用 <profile>.csv 精確比對，大小寫不同的檔案不會被載入")
        else:
            good.append(p)
    if not good:
        errs.append("::error::lenses/ 下沒有任何合法的 <profile>.csv")
    return good


def builtin_lens_keys(repo, errs):
    """{profile: {lens key, …}}，取自 `references/builtin-lenses.csv`。讀不到就**報錯**。

    #33 verify R7：先前讀不到回 `None`，呼叫端 `if builtin_keys is not None:` 於是整段
    撞名判定跳過、**一個字都不印**，還印「N 條 lens ✓」exit 0 —— 一道剛立起來的閘門，
    守不守得住取決於另一個檔案讀不讀得到，而失敗方向是肯定式綠燈。R6 在**同一個 commit**
    裡才剛把 `pai-list-profiles` 的「工具不見了」從靜默升級為 hard error，理由逐字適用於
    這裡，卻沒有一併改。第二條路徑更隱蔽：檔案讀得到但 header 缺 `profile` 欄時回的是
    `{}` 而非 `None`，連上面那個保險都不觸發，每一列都被判為「沒撞名」。

    **為什麼這裡可以用那份投影，而 profile 存在性不行**（#33 verify R6，兩者不矛盾）：
    該檔由 `regen-builtin-lenses.sh` **逐 lens** 產生 —— 一條 lens 一列。所以
    `lenses: []` 的 profile（`custom`）在裡面一列都沒有，拿它問「這個 profile 存在嗎」
    必定答錯（那要問 `bin/pai-list-profiles`）；但問「這個 profile 有哪些 lens key」時，
    沒有列 == 沒有 lens == 沒有東西可撞名，答案是對的。CI 有 drift 檢查守它的新鮮度。"""
    if repo is None:
        return None
    cat = repo / "plugins" / "parallel-ai-agents" / "references" / "builtin-lenses.csv"
    # #33 verify R10：同一個洞的第三個站點 —— catalog 的讀取先前也沒有 containment，
    # 把它指到任意檔案同樣會被讀，且 header 缺欄時錯誤訊息會把該檔第一行解析結果印出來。
    if not _inside(cat.resolve(), repo.resolve()):
        errs.append("::error::builtin-lenses.csv 解析後落在 repo 外（可能是 symlink）—— "
                    "拒絕讀取。撞名閘門沒有跑")
        return None
    if not cat.is_file():
        errs.append(f"::error::找不到 {cat.relative_to(repo)} —— **撞名閘門沒有跑**"
                    "（這不是「沒有撞名」）。與 built-in 同 key 且未標 override 的 lens 會被 "
                    "harness 判為 ignored、一個 agent 都不會派")
        return None
    out = {}
    try:
        with cat.open(newline="", encoding="utf-8-sig") as fh:             # READ-SITE 16/24
            reader = csv.DictReader(fh)
            fields = list(reader.fieldnames or [])
            if "profile" not in fields or "key" not in fields:
                errs.append(f"::error file={prop(cat.relative_to(repo))}::header 缺 profile 或 key 欄"
                            f"（現在是 {wc(fields)}）—— 撞名閘門沒有跑。這個檔由 "
                            "references/regen-builtin-lenses.sh 產生，格式變了要同步改這裡")
                return None
            for r in reader:
                prof = (r.get("profile") or "").strip()
                key = (r.get("key") or "").strip()
                # 檔頭的 GENERATED 註解列會被 DictReader 當成資料列（CSV 無註解語法）。
                if not prof or prof.startswith("#") or not key:
                    continue
                out.setdefault(prof, {})[key] = _truthy(r.get("needsSrt"))
    except (OSError, UnicodeDecodeError, csv.Error) as e:
        errs.append(f"::error file={prop(cat.relative_to(repo))}::讀取失敗：{e} —— 撞名閘門沒有跑")
        return None
    if not out:
        errs.append(f"::error file={prop(cat.relative_to(repo))}::解析出 0 條 built-in lens —— "
                    "撞名閘門形同虛設（catalog 空了或格式變了）")
        return None
    return out


def check_csvs(root, errs, files):
    repo = repo_root(root)
    builtin_keys = builtin_lens_keys(repo, errs)
    known_profiles = None
    if repo is not None:
        lister = repo / "plugins" / "parallel-ai-agents" / "bin" / "pai-list-profiles"
        harness = repo / "plugins" / "parallel-ai-agents" / "workflows" / "ensemble-workflow.js"
        # #33 verify R6：先前「工具不存在」是唯一的靜默路徑 —— known_profiles 留 None，
        # 下面的 profile 名稱閘門整條蒸發且一個字都不印。同一支檔案對「拿不到 base ref」
        # 與「工具跑失敗」都是 hard error，唯獨「工具不見了」靜默，語意不一致。
        # 而 bin/pai-list-profiles 正是本 PR 新加的檔案，被改名／搬走完全可能。
        if not lister.is_file():
            errs.append(f"::error::找不到 {lister.relative_to(repo)} —— profile 名稱閘門沒有跑"
                        "（這不是「檔名都合法」）。它是 PROFILES 的唯一真源查詢入口")
        elif not _inside(lister.resolve(), repo.resolve()):
            # #33 verify R12（security LOW）：containment 的第七處 —— 這一處不只讀，還**執行**。
            errs.append(f"::error::{lister.relative_to(repo)} 解析後落在 repo 外（可能是 symlink）"
                        "—— 拒絕執行。profile 名稱閘門沒有跑")
        elif not _inside(harness.resolve(), repo.resolve()):
            # #33 verify R13（requirements R13-4）：R12 補了執行點（lister），沒補它**求值的輸入**（READ_SITES 17）。
            # harness 是 symlink 到 repo 外時，node 的 SyntaxError code frame 會把該檔內容經 stderr →
            # errs → annotation 印出來（與 R9 的 lenses symlink 洩漏同一類）。
            errs.append(f"::error::{harness.relative_to(repo)} 解析後落在 repo 外（可能是 symlink）"
                        "—— 拒絕求值。profile 名稱閘門沒有跑")
        else:
            # #33 verify R14（regression E-2 / logic L-7）：lister 讀 `PAI_HARNESS`，先前繼承整個環境——
            # 「檢查的路徑」與「求值的路徑」是兩份規格（逐字是 R6 在 check_marketplace_sync 修過的缺陷）。
            # 顯式傳入被 containment 過的那一個。
            # READ-SITE 17/24
            r = subprocess.run(["bash", str(lister)], capture_output=True, text=True, errors="replace",
                               env={**os.environ, "PAI_HARNESS": str(harness)})
            if r.returncode != 0:
                # #33 verify R14（security S1 / logic L-6）：R13 讓 stderr 走 wc()（截斷 + 中和）。但洩漏的機制
                # 從來不是路徑：node 求值的是 fork 可控的 JS，合法的 in-repo harness 只要 `import` repo 外的檔，
                # code frame 就把該檔內容經 stderr 帶進來——路徑守衛擋不住求值。類級修法：stderr **一律不進
                # annotation**（stdout 的 profile 名仍會進 annotation——那是要比對的東西，經 wc() 截斷；R15 S-2）；
                # 診斷請本機執行 bin/pai-list-profiles。
                errs.append(f"::error::無法取得 PROFILES 清單（pai-list-profiles rc={r.returncode}；它求值的是 "
                            "PR 可控的 JS，其 stderr 不進 annotation —— 本機執行 bin/pai-list-profiles 看原因）。"
                            "profile 名稱閘門沒有跑")
            elif not r.stdout.split():
                # rc=0 但空輸出 → known_profiles 會是空 set，於是**每一個** CSV 都被報
                # 「不是既有 profile（真源 PROFILES 有：）」，清單還是空的 —— 讀者無從判斷
                # 是自己寫錯還是抽取壞了。空輸出必然是抽取壞了，直接說。
                errs.append("::error::pai-list-profiles 成功結束但沒有輸出任何 profile —— "
                            "PROFILES 抽取壞了（harness 的區塊分隔線可能變了），閘門沒有跑")
            else:
                known_profiles = {p.strip() for p in r.stdout.split() if p.strip()}

    for path in files:
        rel = ann_path(path, root)
        # #33 verify R4：header 要看 reader.fieldnames，不能從 rows[0].keys() 反推 ——
        # 反推看不出重複欄位（DictReader 會覆蓋），也看不出多餘欄位（跑進 restkey）。
        try:
            with path.open(newline="", encoding="utf-8-sig") as fh:        # READ-SITE 18/24
                # strict：少一個右引號時，非 strict 的 csv 把後面幾列整段當成這一欄的內容、不報錯，
                # 後面的 lens 就不見了，而合成後的那一列形狀仍然合法。
                if "\0" in fh.read():       # csv 模組 3.11 起照收，之前拒收；解析器一律拒收
                    errs.append(f"::error file={rel}::含 NUL 字元，不是文字檔或已經損壞 —— 解析器會拒收整份檔案")
                    continue
                fh.seek(0)
                reader = csv.DictReader(fh, restkey="__extra__", restval=None, strict=True)
                fieldnames = list(reader.fieldnames or [])
                rows = list(reader)
        except (OSError, UnicodeDecodeError, csv.Error) as e:
            errs.append(f"::error file={rel}::讀取/解析失敗：{e}")
            continue

        if "profile" in fieldnames and "key" in fieldnames and "focus" in fieldnames:
            errs.append(
                f"::error file={rel}::header 含 `profile` 欄 —— 這是 builtin-lenses.csv 的格式，"
                "不是 pack 的格式（key,focus,needsSrt,override）。整份複製 catalog 會讓 key 欄"
                "拿到 profile 名、focus 欄拿到 key，而每一列看起來都還是合法的 lens")
            continue
        if "key" not in fieldnames or "focus" not in fieldnames:
            errs.append(f"::error file={rel}::header 必須含 key 與 focus（現在是 {wc(fieldnames)}）")
            continue
        dupes = sorted({c for c in fieldnames if fieldnames.count(c) > 1})
        if dupes:
            errs.append(f"::error file={rel}::header 有重複欄位 {wc(dupes)} —— "
                        "後出現的會靜默覆蓋先出現的，你以為填了的值會消失")
            continue
        unknown = [c for c in fieldnames if c not in KNOWN_COLS]
        if unknown:
            errs.append(f"::error file={rel}::header 有不認識的欄位 {wc(unknown)}"
                        f"（合法：{list(KNOWN_COLS)}）。拼錯的欄位會被靜默忽略 —— "
                        "例如 'overide' 會讓該列的 override 完全失效而不報錯")
            continue

        extra = [i for i, r in enumerate(rows, start=2) if r.get("__extra__")]
        if extra:
            errs.append(f"::error file={rel}::第 {wc(extra)} 列的欄位數多於 header —— "
                        "多出來的值會被丟棄。最常見原因是 focus 裡的逗號沒有用雙引號包起來，"
                        "那會讓 focus 被截斷、後面的欄位整個錯位")
            continue
        odd = []
        for i, r in enumerate(rows, start=2):
            for col in ("needsSrt", "override"):
                raw = (r.get(col) or "").strip().lower()
                if raw not in TRUTHY + FALSY:
                    odd.append(f"第 {i} 列的 {col} 是 '{r[col]}'")
        if odd:
            errs.append(f"::error file={rel}::{wc('、'.join(odd))} 不是可辨識的真假值（1／true／yes 或 0／false／no、空白）—— "
                        "解析器會拒收整份檔案。最常見原因是 focus 裡有逗號：focus 要整段用雙引號包住，"
                        "逗號與雙引號之間不留空白，否則後半句會掉進這一欄")
            continue
        for r in rows:      # 先照解析器去頭尾再檢查：key 前面的 BOM 會讓撞名看不出來，那條 lens 卻一個 agent 都不會派
            r["key"], r["focus"] = ((r.get(c) or "").strip(_BLANK) for c in ("key", "focus"))
        # #33 verify R5：先前這裡對「任一欄是 None」（列比 header 短）一律 error —— 那是
        # **假陽性，而且擋掉的正是本 PR 想鋪的貢獻路徑**。`perf,"a, b, c"` 這種省略尾端
        # 可選欄的寫法：pack README 明文允許（「空白**或省略** = false」）、生產端
        # `pai-parse-lens-csv`（`DictReader(restval=None)` → `_truthy(None)` = False）
        # 解析得好好的、rc=0。守門者比被守的契約嚴，擋掉的是合法貢獻。
        # 真正危險的是「key / focus 被截斷」—— 那由下面的 bad 檢查涵蓋（None → 空字串 → 命中）。
        bad = [i for i, r in enumerate(rows, start=2)
               if not ((r.get("key") or "").strip() and (r.get("focus") or "").strip())]
        if bad:
            errs.append(f"::error file={rel}::第 {wc(bad)} 列缺 key 或 focus —— 這些列會被解析器整列丟棄")
            continue
        if not rows:
            errs.append(f"::error file={rel}::解析出 0 條 lens —— 存在卻不貢獻任何東西的檔案比沒有更糟")
            continue
        for r in rows:
            if (r["key"] or "").lstrip().startswith("#"):
                errs.append(f"::error file={rel}::key 以 '#' 開頭 —— CSV 沒有註解語法，"
                            "這一列會變成一條真的 lens 送進 reviewer prompt")
            if not r["key"].isprintable() or HIDDEN.search(r["key"]):
                errs.append(f"::error file={rel}::key {wc(ascii(r['key']))} 含換行、控制字元或看不見的字元（零寬、雙向控制、變體選擇符…）"
                            "—— 報表上會看起來像另一條 lens")

        profile = path.stem

        # #33 verify R6：先前完全沒有撞名檢查。harness 的合成邏輯對**未標 override** 的
        # 撞名是 `action: 'ignored'` —— 那條 lens 不會被派任何 agent。實測一個含
        # 「與 built-in 同 key」+「檔內重複 key」的 CSV：validator 印「3 條 lens ✓」exit 0，
        # 而三條裡只有一條會真的跑。貢獻者正確 bump、CI 全綠、PR merge、使用者收到新版 ——
        # 那條 lens 從來沒出現在任何審閱裡。這是本 PR 想鋪的貢獻路徑上最可能發生的安靜失敗
        # （新手最容易挑一個現成的 lens 名字），而判定所需的資料就在同一棵樹裡。
        seen_keys = {}
        dup = []
        for i, r in enumerate(rows, start=2):
            k = (r.get("key") or "").strip()
            if k in seen_keys:
                dup.append(f"第 {i} 列的 '{k}'（與第 {seen_keys[k]} 列重複）")
            else:
                seen_keys[k] = i
        if dup:
            errs.append(f"::error file={rel}::同一檔內 key 重複：{wc('、'.join(dup))} —— "
                        "後面那條會被 harness 判為 ignored、一個 agent 都不會派，"
                        "但這個檔案看起來仍有那麼多條 lens")
            continue
        reserved = sorted(k for k in seen_keys if k in RESERVED_LENS_KEYS)
        if reserved:
            errs.append(f"::error file={rel}::{wc(reserved)} 是 harness 自己的席次名（{wc(', '.join(RESERVED_LENS_KEYS))}），"
                        "不能當 lens 的 key —— 報表上會分不出 finding 是這條 lens 還是那個席次說的")
            continue
        if builtin_keys is not None:
            clash = sorted(
                k for k, i in seen_keys.items()
                if k in builtin_keys.get(profile, {})
                and not _truthy(rows[i - 2].get("override"))
            )
            # #33 verify R7：標了 override 的撞名先前**完全不出聲**（連 warning 都沒有）——
            # 一個純資料 PR 就能讓 built-in 的 `security` lens 從所有人的審閱裡消失，
            # 而 CI 只印「N 條 lens ✓」。閘門保證那個決定是顯式的，但顯式 ≠ 被看見；
            # reviewer 需要在 CI log 裡看到「這個 PR 刪掉了哪一條」。
            overriding = sorted(
                k for k, i in seen_keys.items()
                if k in builtin_keys.get(profile, {})
                and _truthy(rows[i - 2].get("override"))
            )
            no_srt = [k for k in overriding if builtin_keys[profile][k] and not _truthy(rows[seen_keys[k] - 2].get("needsSrt"))]
            if no_srt:
                emit(f"::warning file={rel}::{wc(no_srt)} 取代的 built-in lens 標了 needsSrt，這裡沒標 —— "
                     "它的 reviewer 不會收到「對照逐字稿」的指示。要對照逐字稿就標 needsSrt=true")
            if overriding:
                emit(f"::warning file={rel}::這個 PR 會**取代** built-in lens {wc(overriding)}"
                      f"（profile '{wc(profile)}'）—— 原本那條會從所有使用者的審閱裡消失。"
                      "請以「刪除既有 lens 的 PR」的標準審查：PR 描述必須說明原本那條為何不夠用")
            if clash:
                errs.append(
                    f"::error file={rel}::{wc(clash)} 與 built-in 的同名 lens 撞名，且未標 override "
                    f"—— harness 會判為 ignored，這些 lens 一個 agent 都不會派。"
                    "要嘛改名，要嘛標 override=true 並在 PR 說明為何原本那條不夠用"
                    "（override 會讓一條調校過的 built-in lens 消失，等於替所有人做這個決定）")
                continue

        if known_profiles is not None and profile not in known_profiles:
            errs.append(
                f"::error file={rel}::'{wc(profile)}' 不是既有 profile"
                f"（真源 PROFILES 有：{wc(', '.join(sorted(known_profiles)))}）。"
                "pack 只能為既有 profile 加 lens —— CSV 描述不了 profile 級的 "
                "title/daFocus/codexDefault，新 profile 必須改 PROFILES（層 ①）")
            continue

        if known_profiles is None:
            # R15 DA-4：profile 名沒驗（不在 monorepo 內／lister 拿不到）就不能打勾——那是肯定式假訊息的形狀。
            print(f"{rel}: {len(rows)} 條 lens（CSV 形狀 ✓；profile '{wc(profile)}' 名未驗——profile 名稱閘門沒有跑）")
        else:
            print(f"{rel}: {len(rows)} 條 lens ✓（profile '{wc(profile)}'）")

        # 這段是**啟發式提示**，不是事實判定 —— 見 collector_wiring() 的註解。
        # R14 L-1：repo 拿不到時整段不跑——先前印「沒有 ensemble-<profile>-review 這支 skill」，那是假的
        # （skill 明明在，只是找不到 repo）；缺 repo 的回報集中在 report_no_repo()。
        if repo is None:
            own, wired = "(no repo)", "skip"
        else:
            own, wired = collector_wiring(repo, profile)
        if wired == "skip":
            pass
        elif wired == "outside":
            emit(f"::warning file={rel}::`/{wc(own)}` 的 SKILL.md 解析後落在 repo 外（可能是 symlink）"
                 "—— 拒絕讀取，接線狀態未知")
        elif own is None:
            emit(f"::warning file={rel}::profile '{wc(profile)}' 沒有 ensemble-{wc(profile)}-review "
                  f"這支專屬 skill —— 這裡的 lens 只會在 /ensemble-compose --base {wc(profile)} "
                  f"時被載入")
        elif wired is False:
            emit(f"::warning file={rel}::在 `/{wc(own)}` 的 SKILL.md 裡找不到 "
                  f"pai-collect-lens-layers 的呼叫 —— 若確實沒接，這裡的 lens 不會出現在"
                  f"它的審閱裡，只會在 /ensemble-compose --base {wc(profile)} 時被載入"
                  f"（那是該 skill 的接線缺口 —— 前例見 #40；主 plugin 的 test/skill-lens-wiring.bats 對 ensemble-*-review 的 SKILL.md 做結構檢查 —— 不是本 pack 的問題）。"
                  f"**本檢查是掃 SKILL.md 文字的啟發式，可能誤判，請人工確認**")


# 封閉列舉，且是**兩份規格的一份**：另一份是 `.github/workflows/test.yml` 的 `on:` 觸發清單。
# 在 `on:` 加新 trigger（merge_group、schedule…）而沒改這裡 → argparse rc=2、整個 job 以
# usage error 紅掉（fail-loud，但訊息看不出根因）。改其中一邊時請一併改另一邊（#33 verify R11）。
EVENTS = ("pull_request", "push", "workflow_dispatch")


def main():
    install_output_boundary()
    # #33 verify R9：手寫的 argv 解析有一串洞，而每一個洞的後果都是**安靜地換掉判準**：
    #   - 位置參數完全不檢查 —— 漏打 `--event`（`--base <sha> push`）時 `push` 被丟棄、
    #     event 變 None → 走 merge-base 而非 exact-tree。實測在 force-push 情境下印出
    #     `無需 bump ✓` exit 0，而正確呼叫報「版本沒有增加」exit 1。**R5 修掉的漏檢
    #     經由 argv 層原樣復活。**
    #   - 旗標值不檢查是不是另一個旗標 —— `--event --base <sha>` 讓 event 變成字串
    #     `"--base"`，仍然「合法」。
    #   - `--event` 的值不受任何約束 —— `--event pusch` 靜默走非 push 語意。
    #   - 重複旗標只取第一次，其餘靜默忽略。
    # R8 只讓未知**旗標**（`-` 開頭）fail-loud，那是同一個缺陷的一半：workflow 實際傳的
    # 是旗標**值**，而值那一側仍然靜默。改用 argparse 並對 --event 設 choices，
    # 未知旗標／未知位置參數／缺值／非法 event 全部由它回 2。
    ap = argparse.ArgumentParser(
        prog="validate.py", add_help=True,
        description="驗證這個 lens pack 可被 parallel-ai-agents 正確消費。")
    ap.add_argument("--base", metavar="<ref>",
                    help="判斷「改了 lens 卻沒 bump」的比較基準（CI 傳 PR base 或 push 的 before SHA）")
    ap.add_argument("--event", metavar="<github-event-name>", choices=EVENTS,
                    help=f"觸發事件名（{' / '.join(EVENTS)}）。決定 base 的比較語意，"
                         "以及拿不到 base 時該報錯還是留紀錄")
    try:
        args = ap.parse_args()
    except SystemExit as e:
        # argparse 對用法錯誤回 2、對 --help 回 0；兩者都照它的意思走。
        return e.code if isinstance(e.code, int) else 2
    base, event = args.base or None, args.event
    root = pathlib.Path(__file__).resolve().parent.parent
    errs = []
    # #33 verify R13 DA-1：所有 annotation 留到最後才印，任何一道閘門拋例外就讓已累積的 errs 全部消失、
    # 後面的閘門整段不跑——R6／R9／R10／R12 #3／R13 S1 是同一個結構的第五次發作，每次的修法都是
    # 「再加一個 except」。現在每道閘門各自隔離：例外變成一條具名的 ::error，其餘閘門照跑。
    def gate(name, fn, *args, crashed=None):
        try:
            return fn(*args)
        except Exception as e:                      # noqa: BLE001 —— 這裡就是要接住一切
            errs.append(f"::error::validator 內部錯誤（閘門 {name} 未跑完）：{wc(repr(e))}。"
                        "這不是「該閘門通過」—— 是它沒跑完；其餘閘門各自回報")
            return crashed
    if repo_root(root) is None:
        report_no_repo(errs)                        # R14 L-1：NO_REPO_GATES 的缺席一次說清楚，CI 裡是 error
    gate("check_version", check_version, root, errs)
    gate("check_marketplace_sync", check_marketplace_sync, root, errs)
    # #42：兩道 bump 閘門共用一個 cmp_base。resolve_cmp_base 回 None ＝「已回報、閘門不跑」（無 base 的
    # 本機／dispatch 分流、ref 不存在…）；它自己**拋例外**時要與那個 None 分開（R14 L-3a：閘門之間的相依
    # 也要具名），否則兩道 bump 閘門安靜地什麼都不說。
    crashed = object()
    cmp_base = gate("resolve_cmp_base", resolve_cmp_base, root, errs, base, event, crashed=crashed)
    if cmp_base is crashed:
        errs.append("::error::check_bumped 與 check_builtin_bumped 沒有跑（前一步 resolve_cmp_base 未跑完，"
                    "拿不到比較基準）—— 層 ① 與層 ② 的「改 lens 必 bump」都沒有檢查")
    else:
        gate("check_bumped", check_bumped, root, errs, cmp_base)
        gate("check_builtin_bumped", check_builtin_bumped, root, errs, cmp_base)
    files = gate("check_lens_dir_shape", check_lens_dir_shape, root, errs)
    if files:
        gate("check_csvs", check_csvs, root, errs, files)
    elif files is None:
        # #33 verify R14（logic L-3a）：隔離做到了每道閘門，閘門之間的相依沒做——前一道拋例外時這一道整支
        # 不跑，卻沒有任何一句話說它沒跑。本檔對每一道跑不成的閘門都有一句具名的「沒有跑」，這裡也要。
        errs.append("::error::check_csvs 沒有跑（前一道閘門 check_lens_dir_shape 未跑完，拿不到 lens 檔案清單）"
                    "—— 撞名、profile 名、CSV 形狀三項都沒有檢查")
    else:
        # #33 verify R15（logic L-4）：R14 只修了 None，`[]`（lenses/ 沒有任何合法 CSV）同樣讓四道檢查整段不跑且零訊息。
        errs.append("::error::check_csvs 沒有跑（lenses/ 沒有任何合法的 CSV 檔）—— 撞名、profile 名、CSV 形狀、"
                    "catalog 與 pai-list-profiles 的存在性都沒有檢查；上面的檔名錯誤修好後它們才會跑")
    # #33 verify R14（logic L-3b）：drain 迴圈先前不在任何 gate 內——emit() 一拋（surrogate + strict locale），
    # 已累積的 annotation 全部消失 + 裸 traceback，正是 gate() 存在的理由本身。印不出來的那條退化成 ASCII 留痕。
    for e in errs:
        try:
            emit(e)
        except Exception as ex:                     # noqa: BLE001
            (RAW_OUT or sys.stdout).write("::error::（下面這條 annotation 印不出來，退化為 ASCII）"
                                          f"{ascii(e)[:4000]} —— {ascii(ex)[:200]}\n")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
