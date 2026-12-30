#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""量測 `test_validate.py` 的鑑別力：逐一關掉 `validate.py` 的判定條件，看測試抓不抓得到。

**存活（survived）= 那道閘門沒有測試網。**

## 為什麼這支存在

#33 verify R8 的 devil's-advocate 實測指出：當時 26 條測試裡，**20 個閘門 mutation 有 18 個
存活** —— 包含 root `CLAUDE.md` 標為 CRITICAL 的版本同步閘門，以及 R4 的頭號修正
「拿不到 base → fail-loud」（後者甚至可以整段換成無條件 `return` 而全套仍綠）。

而當時 `test_validate.py` 的開頭、`test.yml` 的註解、CHANGELOG 三處都寫著
「每條測試對應一個真實缺陷、斷言兩個方向、都做過 mutation」。**那三句話會讓下一個維護者
以為改動 `validate.py` 有測試網接著。**

所以問題不是「當時漏了幾條」，而是**「這套測試有多少鑑別力」在當時只能靠作者宣稱**。
這支把它變成可機械回答的問題：跑一次，看存活清單。

## 用法

    python3 scripts/mutation_check.py                  # 完整量測（慢）
    python3 scripts/mutation_check.py --check-targets  # 只驗靶還對得上（秒級，CI 會跑）
    python3 scripts/mutation_check.py --no-cache       # 發版前的量測：全部重跑，`oracle-inverted` 的靶每一個都跑整套（不先跑點名的項目）
    python3 scripts/mutation_check.py --explain-cache  # 只算鍵（秒級）：印環境指紋、它與快取檔記的差在哪一項、每個守備單位會沿用幾個；不跑前置檢查、不跑靶、不寫快取

**手動跑，不進 CI**（一輪 = 靶數 × 全套測試；比照 `ensemble-eval` 的定位）。
**量測期間不要動這棵樹**（#91）：快取的鍵在開跑時就算好，靶是之後才逐一量的。期間改了檔、之後又改回來，那段時間量到的結果會記在改回來的那棵樹的鍵下，之後被沿用。
要一邊改就先複製一份出來量。
**最近一輪的實測數字只寫在一個地方**：`scripts/test_validate.py` 檔頭。這裡與 `test/run.sh` 先前各抄了一份、
連同本行原本還有一段重複貼上的半句 —— 同一個會過期的數字散在四處，正是本 PR 反覆在抓的漂移形狀（#33 verify R23）。
改動 `validate.py` 的閘門、或新增閘門之後跑一次；存活清單就是待補的測試。

## 兩個誠實邊界

1. **存活 ≠ 一定缺測試。** 有些是 *equivalent mutant*：關掉某道檢查後行為沒變（下游另一道
   守住了）。例如把 `if not cat.is_file()` 關掉，`cat.open()` 仍會拋 `OSError` 被同一個
   `except` 接住並報同一類錯 —— 那是縱深防禦，不是缺口。判讀存活清單要逐條看。
2. **這支只 mutate `if` 條件。** 它不動運算式、邊界值、訊息內容，所以「零存活」**不等於**
   測試完備。它回答的是一個窄而具體的問題：**每一道閘門被整段拿掉時，有沒有東西會叫。**
3. **靶清單是手維護的，它相對閘門集合的完備性沒有機械保證**（#33 verify R9 M24）。
   新增一道閘門卻忘了加靶 → 照樣「0 靶壞」+ 高殺率，而那道閘門其實沒被量到。
   對沖的是靶壞會 fail-loud：改動被 mutate 的那幾行時靶會對不上，逼你回來更新。
   **新增閘門時請一併加靶**；`main()` 的回傳值對「靶壞」是 1，不是 0。
4. **缺平台工具時被跳過的項目沒有量到**（#109）。`oracle_selfcheck.py` 的 `REQUIRES` 列出需要 `sandbox-exec` 或 `/bin/dash` 的探針；工具不在時那幾項印「跳過」、
   基準驗證照樣是綠的。只被那幾項殺掉的靶在那個平台上會存活。前置檢查之後與收尾各印一次是哪個守備單位的第幾項被跳過；那些守備單位這一輪新量到的結果
   不寫進快取檔，也不能與有那個工具的平台的結果互相比較。

5. **殺掉要是突變造成的，這一點只對 `oracle-inverted` 逐靶確認**（#120）。selfcheck 有項目在高負載下會紅。這個守備單位的靶，紅的項目要在未突變的樹上是綠的、
   在突變體上再跑一次仍然紅才算殺；分不出來時報「靶壞」、不進快取、rc=1。其他守備單位仍然是「驗證指令的結束碼不是 0 就算殺」；其中 `oracle` 守備單位跑的也是神諭，
   同樣有每個步驟的逾時，負載高時的紅不一定是突變造成的。
6. **磁碟滿了的紅不算殺掉**（#163，所有守備單位）。驗證指令紅的時候，輸出裡有「沒有空間」的錯誤，或跑完時可用空間低於 `MIN_FREE`（小的檔案系統按總容量的二十分之一），就報「靶壞」、不進快取、rc=1。
   可用空間只在跑完那一刻看：中途滿過、結束前又空出來，而錯誤訊息沒有留在輸出裡（被測的程式吞掉了）時看不出來。

## 一個踩過的坑

R7 有一個 mutation 一直沒轉紅，差點被判定成「那條測試是套套邏輯」。追下去發現是
**mutation 打偏了** —— `str.replace(old, new, 1)` 命中的是註解裡的同一個字串，不是程式碼。
所以下面每個靶都要求**在檔案中恰好出現一次**，不唯一就直接報錯而不是默默替換第一個。
mutation test 本身也需要被驗證有沒有真的打中。
"""
import argparse
import ast
import concurrent.futures
import hashlib
import json
import os
import pathlib
import queue
import re
import shutil
import tempfile
import time
import signal
import subprocess
import sys

PACK = pathlib.Path(__file__).resolve().parent.parent
VALIDATE = PACK / "scripts" / "validate.py"
TESTS = PACK / "scripts" / "test_validate.py"
NEUTRALISE = PACK / "scripts" / "neutralise.py"
PAI = PACK.parent / "parallel-ai-agents"
LINT = PAI / "test" / "lint-ci-log-filter.sh"
SHELLCHECK_ALL = PAI / "test" / "shellcheck-all.sh"
LISTER = PAI / "bin" / "pai-list-profiles"
LISTER_BATS = PAI / "test" / "pai-list-profiles.bats"
ORACLE = PAI / "test" / "oracle.py"
SELFCHECK = PAI / "test" / "oracle_selfcheck.py"
HISTORY = PAI / "test" / "oracle_history.py"   # R64：歷史注入設定的凍結表與逐目標履行檢查（`oracle_selfcheck` 匯入）
def oracle_env_names(src):
    """`oracle.py` 原始碼的 AST 裡**任何 str／bytes 常數節點（含 f-string 的字面片段、隱式串接後的整串、跳脫解開後的值）、而且完全符合 `ORACLE_[A-Z0-9_]+`** 的名字（R52，#33 verify R51 宣稱查核 B、D 組；bytes 常數 R56 起收）——不管它怎麼被讀（`os.environ.get`／`os.getenv`／`os.environ[…]`／單引號／帶數字的名稱／`from os import environ`／`os.environb`）。
    這是**以性質定義**的，不是列舉：parser 會把隱式串接（`"ORACLE_" "X"`，含跨行）摺成一個常數，所以那種寫法抓得到；**不符合這個性質的都抓不到**。已知抓不到的例子（**不是完整列舉**；R56 第一版寫成『封閉列舉四類』，C 組找到七個反例而推翻）：
    名字被拼出來的（`"ORACLE_" + "X"`）、格式化出來的（`"ORACLE_%s" % x`、`.format()`；有替換欄位、名字字面不完整的 f-string〔`f"ORACLE_{x}"`〕——AST 裡只有 `"ORACLE_"` 片段，而 `f"ORACLE_X{y}"` 會被記成 `ORACLE_X`，名字記錯、真名漏掉）、字串常數經轉換才成為名字（`.upper()`、切片、`.strip()`、`.split()`）、不完全符合正規式的字串
    （小寫、含 `-`／`.`／空白、只有前綴 `ORACLE_`、bytes 裡有非 ASCII）、不以字串常數出現的讀法（迭代 `os.environ.items()` 再過濾前綴）〔R54 更正：前一版寫成『唯一抓不到的是名字被拼出來的』〕。
    連神諭自己替 step 設的 `ORACLE_PRIV` 也記進去（環境裡沒設，值是空的，無害）。"""
    names = set()
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Constant) and isinstance(n.value, (str, bytes)):
            v = n.value.decode("ascii", "replace") if isinstance(n.value, bytes) else n.value
            if re.fullmatch(r"ORACLE_[A-Z0-9_]+", v):
                names.add(v)
    return sorted(names)

# ── 守備範圍（#33 verify R26 M6 / G-R27-6）───────────────────────────────────────────
# 「新機制沒有 RED 驗證」在這個 PR **發作了七次**，而 R26 的 DA 把它診斷到方法層：
# RED 驗證的對象、突變的選擇、fixture 的內容，**三者都由剛寫完那段程式碼的人自己挑**。
# 而這個 repo 早就有正解——就是這支的具名靶 ＋ `EXPECTED_SURVIVE`——只是守備範圍寫死成
# 「只 mutate validate.py」。所以修法不是再補幾個 fixture，是**把 harness 指向新程式碼**。
#
# 每個「守備單位」= 被 mutate 的檔 ＋ 驗它的指令 ＋ 工作目錄。靶用第四個欄位選守備單位，
# 省略時是 `validate`（既有 114 個靶一個字都不用動）。
SUITES = {
    "validate":   (VALIDATE,   lambda: [sys.executable, str(TESTS)],          PACK),
    # R44 提速：突變測試只問「有沒有任何一張 fixture 變紅」，所以 selftest 用提早結束（`LINT_SELFTEST_FAILFAST`）＋每個 worker 內部 2 個平行
    # （`LINT_SELFTEST_JOBS`）；判定不變（有失敗＝殺、全過＝存活），輸出只含到第一個失敗為止。
    "lint":       (LINT,       lambda: ["env", "LINT_SELFTEST_FAILFAST=1", "LINT_SELFTEST_JOBS=2",
                                    "LINT_SELFTEST_FIRST=" + str(pathlib.Path.home() / ".cache" / "idd-verify" / "opsweep-killers.txt"),
                                    "bash", str(LINT), "--selftest"],     PAI),
    "neutralise": (NEUTRALISE, lambda: [sys.executable, str(TESTS)],          PACK),
    # #30 verify R1：列舉器（shellcheck／py_compile 的受檢清單）的 selftest。需要 shellcheck 在 PATH。
    "shellcheck-all": (SHELLCHECK_ALL, lambda: ["bash", str(SHELLCHECK_ALL), "--selftest"], PAI),
    # #42：層 ① bump 閘門比的是 `pai-list-profiles --json` 的輸出——標準化規則錯了，閘門就量錯東西。
    # 它的網是 bats（驗「值相同 ⇔ 輸出相同」）與 test_validate.py（端到端）；這裡掛 bats 那一張。
    "lister":     (LISTER,     lambda: ["bats", str(LISTER_BATS)],            PAI),
    # R37（#33 verify R36 條件 7）：神諭（`test/oracle.py`）進入突變範圍。**不帶參數**執行——只有
    # 不帶參數，`test/oracle.py` 才會掃 `test/fixtures/ci-log-filter-*.yml` 全集並額外檢查
    # `FIXTURE_CLASS_TOTALS`／`FIXTURE_MUSTFAIL_TOTAL` 這兩個釘死總數；must-fail 探針本身的理由比對不受此限，帶檔案參數一樣會跑；帶檔案參數只會跳過 `FIXTURE_CLASS_TOTALS`／`FIXTURE_MUSTFAIL_TOTAL` 這兩個釘死的
    # 總數檢查（見 `oracle.py` 的 `if not argv:`），must-fail 探針本身的理由比對不在此限，量到的網會變窄。`oracle.py` 自己從 `__file__`
    # 解析 `lint-ci-log-filter.sh` 與 `fixtures/`（`HERE = pathlib.Path(__file__).resolve().parent`），
    # 跟 mutation_check 執行時的 cwd 無關，所以不需要另外 symlink。
    "oracle":     (ORACLE,     lambda: [sys.executable, "test/oracle.py"],    PAI),
    # 神諭的**反向探針**：只有未突變的神諭**失敗**時才成立的兩項檢查（must-fail 探針的理由比對、oracle↔lint 的
    # RULE 字面耦合），寫成「期待失敗」的斷言放在 `test/oracle_selfcheck.py`——未突變時它 rc=0，滿足
    # `precheck_suites` 的「未突變＝綠」前提；拿掉任一道檢查它就紅。被突變的檔仍是 `test/oracle.py`。
    "oracle-inverted": (ORACLE, lambda: [sys.executable, "test/oracle_selfcheck.py"], PAI),
    # R58 F3（#33 verify R57 Codex 1）：`oracle_selfcheck.py` 的比對器 `text_ok`（R56 起負責『原因比對』）自己的單元測試。其他守備單位的靶動的是 `oracle.py`、lint、`validate.py`、`neutralise.py`，沒有一個動 `oracle_selfcheck.py`，正向的 selfcheck 在比對器被改成永遠接受時
    # 不可能變紅——只有這個 suite 會。被突變的檔是 `oracle_selfcheck.py`，驗證指令是它的 `--selftest-matcher`（不跑神諭，秒級）。
    "selfcheck-matcher": (SELFCHECK, lambda: [sys.executable, "test/oracle_selfcheck.py", "--selftest-matcher"], PAI),
    # R64（#33 verify R63 第 2～4 列）：`oracle_history.py` 的檢查本身。被突變的檔是它，驗證指令同上（`--selftest-matcher` 以假輸入逐案驗證三個檢查）。
    "history-matcher": (HISTORY, lambda: [sys.executable, "test/oracle_selfcheck.py", "--selftest-matcher"], PAI),
    # R58 F3（#33 verify R57 regression LOW）：`oracle.py` 第 2 行的 coding cookie 在 Python 3.9 上是承重的（R55 的 `SyntaxError`）；守住它的是 `test_validate` 的 `test_non_ascii_test_scripts_declare_utf8`，
    # 這個 suite 讓『拿掉 cookie』變成一個會被殺的靶（被突變的檔是 `oracle.py`，驗證指令只跑那一條測試）。
    "oracle-cookie": (ORACLE, lambda: [sys.executable, str(TESTS), "-k", "test_non_ascii_test_scripts_declare_utf8"], PACK),
    # R71 第 1 列：`test_validate.py` 自己跑 git 的環境（被突變的檔是測試檔本身，驗證指令只跑釘住它的那一條測試）。
    "pack-tests": (TESTS, lambda: [sys.executable, str(TESTS), "-k", "test_fixture_ignores_the_callers_git_environment"], PACK),
}

# ── 結果快取（R39，使用者提議：沒改變就沿用 JSON 記錄）──────────────────────────────────
# 每個守備單位的驗證指令讀得到的**輸入檔**（被突變的那個檔另外以正規化內容計入 key）。封閉列舉，只有這十一組（`selfcheck-matcher` 與 R64 的 `history-matcher` 讀 `oracle_selfcheck.py`、它匯入的 `oracle_history.py`，以及 `oracle-probes/*.yml`（#109 的 `requires_problems` 逐張檢查有沒有列在 `REQUIRES`）；`oracle-cookie` 與 `pack-tests` 同 `validate`，整個 repo）：
#   · `lint`：selftest 只讀 fixture。
#   · `oracle`／`oracle-inverted`：神諭讀 fixture、反向探針與假 lint，並執行 lint 本身（lint 以原文計入，見 `source_for_key`）。
#   · `shellcheck-all`（#30）：selftest 除了自建的 fixture，還對**這個 checkout** 做一次列舉（讀每個 tracked 檔的開頭兩行），所以輸入是整個 repo，CHANGELOG 也計入。
#   · `lister`（#42）：bats 檔讀的是自己與真的 harness（`workflows/ensemble-workflow.js`），其餘 harness 都是它寫在暫存目錄裡的。
#   · `validate`／`neutralise`：`test_validate.py` 讀的範圍很廣（整個 `plugins/`、`.github/workflows/test.yml`、skills、bin
#     …），逐一列舉必然漏——所以這兩組的輸入是**整個 repo**（不含 `.git`、`__pycache__`、`.pytest_cache` 與快取檔本身）。代價是任何改動
#     都讓它們重跑；那是對的方向：漏列一個輸入，快取就會安靜地給出舊答案。
REPO_ROOT = PACK.parent.parent
CACHE = PACK / "scripts" / "mutation-cache.json"
_PAI_TEST = PAI.relative_to(REPO_ROOT) / "test"
# 整個 repo 當輸入時唯一不計入的檔：沒有任何一條驗證指令讀它（validate.py 零次；test_validate.py 只在檔頭
# docstring 提到它；它讀的 lint 原始碼只在註解裡提到）。量測完回填 CHANGELOG 的數字是每一輪的最後一步——
# 計入的話，那一步會讓兩組共一百多個靶的快取全部失效。新增一條會讀它的測試時要把它從這裡拿掉。
_NOT_READ = frozenset({str(_PAI_TEST.parent / "CHANGELOG.md")})
SUITE_INPUTS = {
    "lint": [(REPO_ROOT, [str(_PAI_TEST / "fixtures" / "*")])],
    "oracle": [(REPO_ROOT, [str(_PAI_TEST / "fixtures" / "*"), str(_PAI_TEST / "oracle-probes" / "**" / "*"),
                            str(_PAI_TEST / "oracle_selfcheck.py"), str(_PAI_TEST / "oracle_history.py"), str(_PAI_TEST / "lint-ci-log-filter.sh")])],
    "validate": [(REPO_ROOT, ["**/*"], _NOT_READ)],
    "neutralise": [(REPO_ROOT, ["**/*"], _NOT_READ)],
    "shellcheck-all": [(REPO_ROOT, ["**/*"])],
    "lister": [(REPO_ROOT, [str(_PAI_TEST / "pai-list-profiles.bats"), str(_PAI_TEST.parent / "workflows" / "ensemble-workflow.js")])],
}
SUITE_INPUTS["oracle-inverted"] = SUITE_INPUTS["oracle"]
SUITE_INPUTS["selfcheck-matcher"] = [(REPO_ROOT, [str(_PAI_TEST / "oracle_selfcheck.py"), str(_PAI_TEST / "oracle_history.py"), str(_PAI_TEST / "oracle-probes" / "*.yml")])]
SUITE_INPUTS["history-matcher"] = SUITE_INPUTS["selfcheck-matcher"]
SUITE_INPUTS["oracle-cookie"] = SUITE_INPUTS["pack-tests"] = SUITE_INPUTS["validate"]


def source_for_key(path, text):
    """快取 key 用的內容：**原文**。R39 用「剝掉註解與 docstring 的 AST」，宣稱只改註解時結果不變——#33 verify R39 第 4 列
    證明不成立：`test_validate.py` 讀 `validate.py` 的 `# READ-SITE k/N` 註解、也讀 lint 的原始碼，把 `READ-SITE 1/` 改成
    `READ-SITE 99/` 測試就紅了，快取卻照樣「沿用、殺掉」。哪些位元組會被某個驗證指令讀到，列舉不完；所以一律照原文。
    代價是只改 docstring 也會讓快取失效；不計入的只有 `_NOT_READ` 裡點名的檔。"""
    return text


def inputs_digest(spec, exclude=frozenset()):
    """輸入檔的雜湊：路徑與原文都計入，所以改內容（含註解）、增刪檔案都會換 digest。"""
    h = hashlib.sha256()
    files = set()
    for root, pats, *skip in spec:
        skip = skip[0] if skip else ()
        for pat in pats:
            for f in root.glob(pat):
                # `.pytest_cache`（R44，#33 verify R43 第 23 列）：用 pytest 跑過 `test_validate.py` 之後它出現在整個 repo 的輸入裡，
                # `validate`／`neutralise` 兩組共一百多個靶的快取因此全部失效——效能方向、不是錯誤答案，但沒有任何驗證指令讀它。
                # R46（#33 verify R45 security 第 5 列）：三個目錄名一律看**相對於 root** 的部分——前一版 `__pycache__` 看 `f.parts`（絕對路徑），checkout 放在任何叫 `__pycache__` 的目錄底下時
                # 每一個輸入都被排除、digest 恆為空雜湊的 sha256，快取 key 因此不再隨輸入而變。
                if f.is_file() and not {".git", "__pycache__", ".pytest_cache"} & set(f.relative_to(root).parts) \
                        and f.resolve() not in exclude and str(f.relative_to(root)) not in skip:
                    files.add((root, f))
    for root, f in sorted(files, key=lambda x: str(x[1])):
        body = f.read_bytes()
        h.update(str(f.relative_to(root)).encode() + b"\0" + hashlib.sha256(body).digest())
    return h.hexdigest()


# ── 量法也在鍵裡（#91）──────────────────────────────────────────────────────────────────
# 結果由四樣東西決定：突變後的檔、驗證指令讀到的輸入、執行環境，還有**怎麼量**——跑哪一條指令、看到什麼才算殺掉。前三樣在鍵裡，最後一樣原本不在：把某一組的指令換成什麼都不驗的，
# 舊的「殺掉」照樣沿用；#120 換掉「結束碼不是 0 就算殺」的那個 commit，前後兩棵樹有五組的鍵逐一相同，要不是別的 commit 剛好動到輸入，舊規則量的結果就會留下來。
# 判定的程式不列清單，從 `_JUDGING_ROOTS` 出發，把用得到的函式與常數全部收進來；要排除的才點名，而且要寫得出為什麼不影響「殺掉／存活」。
# 起點：逐一量靶的 `run_serial`、把靶分給副本的 `run_parallel`（#163：壞掉的副本不重建，別的守備單位會因此紅）、開跑前的基準驗證 `precheck_suites`（哪幾組算「有項目被跳過」由它填）、
# 決定結果能不能進快取的 `cacheable`（#109）。`main()` 怎麼把它們接起來不在裡面：整支收進來的話，改一行訊息就讓整份快取失效。改了那段接法，下一輪用 `--no-cache`。
_JUDGING_ROOTS = ("run_serial", "run_parallel", "precheck_suites", "cacheable")
_NOT_JUDGING = frozenset({
    "MUTATIONS",             # 靶本身：突變後的原文在鍵裡；說明只影響先跑哪幾項，不改判定（見 `named_items` 上面那段）
    "SUITES",                # 每一組自己的目標檔、指令與工作目錄由 `suite_digest` 另外計入，改一組不連累別組
    "_killer_evidence",      # 殺手證據的文字（連同它的遮蔽）只給人看
})


def judging_rules(src=None):
    """判定規則的雜湊：`src`（預設是本檔）裡從 `_JUDGING_ROOTS` 出發、模組層用得到的函式與常數。比的是語法樹、不含 docstring：只改註解與說明不會讓快取失效。"""
    tree = ast.parse(pathlib.Path(__file__).read_text(encoding="utf-8") if src is None else src)
    defs = {}
    for n in tree.body:
        # 函式與類別取自己的名字；其他敘述取它在模組層設定的每一個名字（`X = …`、`X += …`、拆解指定、`if` 底下的都算）
        for name in {n.name} if isinstance(n, (ast.FunctionDef, ast.ClassDef)) else {x.id for x in ast.walk(n) if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store)}:
            defs.setdefault(name, []).append(n)
    seen, todo = {}, list(_JUDGING_ROOTS)
    if not set(todo) <= set(defs):
        raise ValueError("找不到 %s：判定規則的起點改名了，`_JUDGING_ROOTS` 要一起改" % "、".join(sorted(set(todo) - set(defs))))
    while todo:
        name = todo.pop()
        if name in seen or name in _NOT_JUDGING or name not in defs:
            continue
        for n in defs[name]:
            for x in ast.walk(n):
                if isinstance(x, (ast.FunctionDef, ast.ClassDef)) and ast.get_docstring(x, clean=False) is not None:
                    x.body = x.body[1:]
                elif isinstance(x, ast.Name):
                    todo.append(x.id)
        seen[name] = [ast.dump(n) for n in defs[name]]
    return hashlib.sha256(json.dumps(seen, sort_keys=True).encode("utf-8", "surrogatepass")).hexdigest()


def suite_digest(cmd, cwd, spec, exclude=frozenset(), rules=None, target=""):
    """一個守備單位在鍵裡的那一份：輸入檔、被改寫的是哪一個檔（`target`）、驗證指令與工作目錄、判定規則。指令裡的 python、repo 的位置與家目錄換成固定字樣——同一條指令在另一個 checkout 裡要得到同一個鍵
    （python 的版本在環境指紋裡）。"""
    def norm(s):
        s = str(s)
        return "<python>" if s == sys.executable else _mask_local_paths(_sub_path(s, str(REPO_ROOT), "<repo>"))
    how = json.dumps([norm(a) for a in cmd] + [norm(cwd), norm(target)], ensure_ascii=True)
    return hashlib.sha256("\0".join([inputs_digest(spec, exclude), how, judging_rules() if rules is None else rules]).encode("utf-8")).hexdigest()


# 神諭（test/oracle.py 的 `pick_bash`）可能選用的每一支 bash，外加 PATH 上的那一支。指紋把**每一支**都記下（路徑與版本），
# 不在這裡複製神諭的挑選順序：哪一支被選中都一樣會改變 key。test_validate.py 以 AST 讀 `pick_bash` 的候選清單、斷言它 ⊆ 這一份
# （R41 verify 第 16 列：前一版只記 PATH 上的 bash，神諭卻優先用 `/opt/homebrew/bin/bash`）。
BASH_CANDIDATES = ("/opt/homebrew/bin/bash", "/usr/local/bin/bash", "/bin/bash", "/usr/bin/bash")


def _sandbox_exec_state(path="/usr/bin/sandbox-exec", timeout=20):
    """`sandbox-exec` 的狀態，給指紋用：`absent`／`usable`／`unusable`／`timeout`／`error`（R62 H5）。"""
    if not os.path.exists(path):
        return "absent"
    try:
        r = subprocess.run([path, "-p", "(version 1)(allow default)", "/usr/bin/true"], capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "timeout"
    except (OSError, subprocess.SubprocessError):
        return "error"
    return "usable" if r.returncode == 0 else "unusable"


def _probe_env(environ=None):
    """指紋的版本探測用的環境（#118）：呼叫者的環境，只把訊息語系固定成 C——`LC_ALL=C`，並拿掉 `LANGUAGE`（GNU gettext 最先看它；語系是 C 時 gettext 本來就不看，
    拿掉是不依賴這一條）。其餘變數原樣保留：`PATH` 決定探測到的是哪一支，不能動。記的仍是 `--version` 的第一行（含平台三元組），在 C 語系下它是沒有翻譯的原文
    （#118 的紀錄裡，`LANG=en_US.UTF-8` 取到的那一行也是原文）。"""
    env = dict(os.environ if environ is None else environ)
    env["LC_ALL"] = "C"
    env.pop("LANGUAGE", None)
    return env


def tool_versions():
    """執行環境的指紋——換了就不沿用。版本：python（跑本工具的）、PATH 上的 python3（驗證指令用的）、bash、PyYAML。
    環境（#33 verify R39 第 4 列）：神諭依 `/proc/self/fd` 是否存在改變 KNOWN_DISAGREE、`/bin/sh` 是 bash 還是 dash 會改變
    fixture 的外流、`ORACLE_LINT` 換掉整支 lint——而快取檔進了版控，會被帶到別台機器上。
    bash 記 BASH_CANDIDATES 與 PATH 上的每一支；`/bin/sh` 記內容雜湊與實際執行時自報的身分（macOS 的 `/bin/sh` 是轉接程式，
    realpath 恆為 `/bin/sh`，看不出它轉到哪一個 shell——R41 verify 第 16 列）。
    每一個探測都在固定的訊息語系下跑（`_probe_env`，#118）：有翻譯檔的 bash 的 `--version` 第一行會隨語系改變，同一台機器、同一組工具只換 `LANG`，每一個靶的鍵就都不同。"""
    env = _probe_env()
    def run(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=20, env=env).stdout.strip().split("\n")[0]
        except (OSError, subprocess.SubprocessError):      # R62 H5（Codex #4）：逾時與執行失敗不讓整個指紋取得例外，記成 `missing`
            return "missing"
    v = [sys.version]
    for b in BASH_CANDIDATES + (shutil.which("bash") or "none",):
        v.append("bash %s: %s" % (b, run([b, "--version"]) if os.path.exists(b) else "absent"))
    py3 = shutil.which("python3") or "none"
    v.append("python3=%s %s" % (py3, run([py3, "--version"]) if py3 != "none" else ""))
    try:
        import yaml
        v.append("yaml " + yaml.__version__)
    except ImportError:
        v.append("no-yaml")
    v.append("platform=%s proc=%s" % (sys.platform, os.path.isdir("/proc/self/fd")))
    # R60（R59 logic LOW）：`oracle_selfcheck` 的第 105 項（真沙箱 SB1–SB8）只在 `sandbox-exec` 存在而且跑得起來時才跑，探針又以絕對路徑呼叫 `/usr/bin/python3`——兩者都改變判定，
    # 快取被帶到跑不了沙箱的環境時，若有只被第 105 項殺掉的靶，會被記成『殺掉』（現有靶的點名殺手都同時含可攜的第 103 項，所以這是防日後出現只靠第 105 項殺掉的靶，未實測）。
    # R62 H5（R61 Codex #4／regression LOW）：探測有 20 秒逾時、接 `OSError`／`SubprocessError`，狀態分開記：`absent`（不存在）、`usable`、`unusable`（跑了但非零）、`timeout`、`error`（執行失敗）——不再把『不存在』與『跑了但失敗』都寫成 `unusable`，
    # 也不讓探測本身讓整個指紋例外。macOS 上 `usable`／`unusable` 的字串與 R60 相同（既有的快取 key 不變）。
    v.append("sandbox-exec=%s" % _sandbox_exec_state())
    v.append("usr-bin-python3=%s" % (run(["/usr/bin/python3", "--version"]) if os.path.exists("/usr/bin/python3") else "absent"))
    v.append("sh=%s" % os.path.realpath("/bin/sh"))
    try:
        v.append("sh-sha256=%s" % hashlib.sha256(pathlib.Path("/bin/sh").read_bytes()).hexdigest())
    except OSError:
        v.append("sh-sha256=missing")
    v.append("sh-runs=%s" % run(["/bin/sh", "-c", 'echo "bash=${BASH_VERSION:-} ksh=${KSH_VERSION:-} zsh=${ZSH_VERSION:-}"']))
    # 神諭讀的**每一個** `ORACLE_*` 環境變數都記（R52，#33 verify R51 DA）：名單從 `oracle.py` 的原始碼讀，不是這裡再寫一份——R50 新增的 `ORACLE_STREAM_CAP`
    # 改變判定（儀器不可信 rc=1）卻沒進指紋，export 了它的 shell 在基準仍為綠的取值範圍內，可能把 `oracle-inverted` 的突變體記成假「殺掉」（取值讓基準變紅時，前置檢查會直接中止），快取檔又進了版控。
    for name in oracle_env_names(ORACLE.read_text(encoding="utf-8")):
        v.append("%s=%s" % (name, os.environ.get(name, "")))
    # `TMPDIR`、`TEMP`、`TMP` 都記（R58；R57 logic LOW／Codex 3：R56 寫『`TMP`／`TEMP` 不記，只在 `/tmp` 不可寫時才影響判定』，這句話不成立）。步驟的 cwd 與 stub 目錄（`_Scratch()`，`dir=None`）走 Python 的
    # `tempfile.gettempdir()`，它依序看 `TMPDIR`、`TEMP`、`TMP`（前一個非空而且可用就不看後面）：`TMPDIR` 未設或不可用時，cwd 與 stub 目錄由 `TEMP`／`TMP` 決定，與 `/tmp` 寫不寫得進去無關；
    # 路徑含 payload 不能不加引號放進去的字元時，私有目錄在 `/tmp` 不可寫的退路上會讓神諭少跑帶字面路徑的 payload（#97；判『量不到』）、cwd 哨兵（R58）則在含空白、tab、換行時，讓不加引號的 E 組改用相對於步驟 cwd 的路徑並警告（加引號的一律用絕對路徑）。`TMPDIR` 含空白會翻轉判定，已實測（ecb77d9 的 `injection-fs-restricted.yml` SB1、SB2、SB5 在預設 `TMPDIR` 判繞過、含空白判『一致』）；`TEMP`／`TMP` 的實例沒有實測；記下它們的代價只是環境變數不同時快取不被沿用（方向安全）。
    v.append("TMPDIR=%s" % os.environ.get("TMPDIR", ""))
    v.append("TEMP=%s" % os.environ.get("TEMP", ""))
    v.append("TMP=%s" % os.environ.get("TMP", ""))
    return "\n".join(v)


def target_key(suite, path, mutated, digest, tools):
    return hashlib.sha256("\0".join([suite, source_for_key(path, mutated), digest, tools]).encode(
        "utf-8", "surrogatepass")).hexdigest()


# ── 快取檔裡人看得懂的環境指紋（#91 建議 1）────────────────────────────────────────────
# 鍵是純 sha256，鍵對不上時快取檔裡沒有東西可以比：環境指紋曾在一次重開機之後變了，變的是哪一項沒有釘出來；#118 的語系那一次是另寫一支只算鍵的腳本才看出來的。
# 所以快取檔另記一份 `fingerprint`：`sha256`（指紋全文的雜湊）與 `items`（指紋逐行，本機路徑遮掉）。
# **它只給人看，不參與沿用的判斷**——沿用與否仍然只看鍵（鍵裡的是指紋全文），既有鍵的算法與意義都沒有變，`version` 仍是 1，沒有這個欄位的舊檔照樣讀得進來。
# 這個欄位和整個快取檔一樣沒有來源驗證（#91 的建議 2、3 沒有做）：有人改了它，只會讓下面印的差異不實，不會讓任何靶被沿用。
FP_MAX_ITEMS = 64      # 現在的指紋約二十行；超過上限的部分不記，只記有幾項沒記
FP_MAX_LEN = 400       # 單行上限（很長的 `TMPDIR`、`ORACLE_LINT`）；超過的截斷
_FP_SHA_RE = re.compile(r"[0-9a-f]{64}")


def _fp_item(line):
    """指紋的一行寫進快取檔的樣子：本機路徑遮掉（`_mask_local_paths`——快取檔進公開的 repo，`test_validate.py` 會擋含家目錄的快取檔）；
    不可列印的字元（控制字元、雙向控制、環境變數裡解不開的位元組留下的代理字元）改成跳脫寫法，讀回來印到終端機時不會被當成控制序列，存檔時也不會編碼失敗；過長的截斷。"""
    t = "".join(c if c.isprintable() else c.encode("unicode_escape").decode("ascii") for c in _mask_local_paths(line))
    tail = "…（截斷）"
    return t if len(t) <= FP_MAX_LEN else t[:FP_MAX_LEN - len(tail)] + tail


def fingerprint_record(tools):
    """`tool_versions()` 的全文 → 寫進快取檔的那一份。`sha256` 是全文（未遮）的雜湊：遮掉之後兩份看起來相同、其實不同時，靠它看得出來。"""
    items = [_fp_item(l) for l in tools.split("\n")]
    if len(items) > FP_MAX_ITEMS:
        items = items[:FP_MAX_ITEMS - 1] + ["…（另有 %d 項沒有記）" % (len(items) - FP_MAX_ITEMS + 1)]
    return {"sha256": hashlib.sha256(tools.encode("utf-8", "surrogatepass")).hexdigest(), "items": items}


def _fingerprint_problem(fp):
    """快取檔的 `fingerprint` 欄位合不合規格；合就回 None，不合回原因。快取檔進了版控、任何人都能改，這個欄位又會被印出來，所以形狀逐項檢查。"""
    if not isinstance(fp, dict) or set(fp) != {"sha256", "items"}:
        return "要是只有 `sha256` 與 `items` 兩個鍵的物件"
    if not isinstance(fp["sha256"], str) or not _FP_SHA_RE.fullmatch(fp["sha256"]):
        return "`sha256` 要是 64 位小寫十六進位"
    items = fp["items"]
    if not isinstance(items, list) or not 1 <= len(items) <= FP_MAX_ITEMS:
        return "`items` 要是 1 到 %d 行的清單" % FP_MAX_ITEMS
    if not all(isinstance(x, str) and len(x) <= FP_MAX_LEN and x.isprintable() for x in items):
        return "`items` 的每一行要是 %d 字以內、不含控制字元的字串" % FP_MAX_LEN
    return None


def load_cache(path, with_fingerprint=False):
    """讀快取檔。預設只回結果（`{鍵: [結果, 說明]}`）；`with_fingerprint=True` 另回存的環境指紋與它的問題：`(結果, 指紋或 None, 問題或 None)`。
    指紋欄位不存在時指紋與問題都是 None（#91 之前寫的檔）；形狀不對時指紋是 None、問題是原因——兩種情形結果都照樣讀進來，指紋不參與沿用。"""
    res, fp, problem = {}, None, None
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
        if d.get("version") == 1:
            # 只收兩種結果（#33 verify R39 第 17 列）：快取檔進了版控，任何人都能寫進一筆；「靶壞」本來就不快取。
            res = {k: v for k, v in d.get("results", {}).items()
                   if isinstance(v, list) and len(v) == 2 and v[0] in ("killed", "survived") and isinstance(v[1], str)}
            if "fingerprint" in d:
                problem = _fingerprint_problem(d["fingerprint"])
                fp = None if problem else d["fingerprint"]
    except (OSError, ValueError, AttributeError, RecursionError):   # AttributeError：最外層不是物件（`[]`、字串），或 `results` 不是物件；RecursionError：巢狀太深
        res, fp, problem = {}, None, None
    return (res, fp, problem) if with_fingerprint else res


def cache_unreadable(path):
    """快取檔在、卻讀不出結果時的原因（#91）；檔不在、或讀得懂就回空字串。`load_cache` 把讀不懂的檔當成空的、不丟例外，這一輪存檔時又會整份換掉它——
    所以開頭要說。這個檔進了版控、一行一筆，兩條分支各量一次就會有合併衝突的記號。"""
    if not path.exists():
        return ""
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as e:
        return _fp_item("%s：%s" % (type(e).__name__, e))
    if not isinstance(d, dict) or d.get("version") != 1:
        return "最外層要是 `version` 為 1 的物件"
    return "" if isinstance(d.get("results"), dict) else "`results` 要是物件"


def save_cache(path, results, fingerprint=None):
    """`fingerprint`：這一輪的 `fingerprint_record()`。存檔時只留現行鍵（`main()`），所以檔裡的每一筆都是在這份指紋下的鍵，一個檔記一份就夠。"""
    doc = {"version": 1, "results": results}
    if fingerprint is not None:
        doc["fingerprint"] = fingerprint
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=0, sort_keys=True) + "\n", encoding="utf-8")


def _fp_label(line):
    """指紋的一行屬於哪一項——只用來把「快取檔的」與「現在的」同一項排在一起比。`bash <路徑>: <版本>` 取到冒號前（路徑也是這一項的身分）；`名稱=值` 取名稱；
    PyYAML 那一行是 `yaml <版本>` 或 `no-yaml`；其餘（開頭那一行：跑本工具的 python 的 `sys.version`，舊版 python 會佔兩行）歸成同一項。"""
    if line.startswith("bash ") and ": " in line:
        return line.split(": ", 1)[0]
    m = re.match(r"[A-Za-z0-9_-]+(?==)", line)
    if m:
        return m.group(0)
    if line.startswith("yaml ") or line == "no-yaml":
        return "yaml"
    return "python（跑本工具的那一支）"


def fingerprint_diff(stored_items, current_items):
    """兩份指紋（都是遮過的逐行清單）差在哪幾項：`[(項目, 快取檔的那幾行, 現在的那幾行)]`，照現在的順序，只在快取檔出現的項目排最後。
    同一項可以有不只一行（PATH 上的 bash 與候選清單裡的某一支是同一個檔時，同一行出現兩次），所以每一項比的是行的清單。"""
    def group(items):
        g = {}
        for line in items:
            g.setdefault(_fp_label(line), []).append(line)
        return g
    a, b = group(stored_items), group(current_items)
    return [(k, a.get(k, []), b.get(k, [])) for k in list(b) + [k for k in a if k not in b] if a.get(k, []) != b.get(k, [])]


def fingerprint_report(stored, problem, current, tools, has_entries):
    """快取檔記的環境指紋與現在的比對結果，給人看的幾行字（`main()` 在前置檢查之前印一次、差異在收尾再印一次）。
    回 `(狀態, 行)`；狀態：`none`（快取檔沒有東西可比）、`missing`（沒有記指紋）、`invalid`（欄位不合規格）、`same`、`differs`。"""
    if problem:
        return "invalid", ["快取檔的環境指紋欄位不合規格（%s），當成沒有記：鍵對不上時看不出是哪一項環境變了。沿用與否只看鍵，不受影響；這一輪有寫入快取時會重新記下。" % problem]
    if stored is None:
        if not has_entries:
            return "none", []
        return "missing", ["快取檔沒有記環境指紋（這個欄位是 #91 加的，在那之前寫的檔沒有）：鍵對不上時看不出是哪一項環境變了。沿用與否只看鍵，不受影響；這一輪有寫入快取時會記下。"]
    if stored["sha256"] == current["sha256"]:
        return "same", ["快取檔記的環境指紋與現在的環境相同（%d 行）。" % len(current["items"])]
    diff = fingerprint_diff(stored["items"], current["items"])
    if not diff:
        masked = [_fp_item(l) for l in tools.split("\n") if _fp_item(l) != l]
        return "differs", (["快取檔記的環境指紋與現在的環境不同，但逐行比對看不出差在哪一項：記下來的每一行都遮過本機路徑（家目錄記成 `~`、暫存目錄記成 `<TMPDIR>`），差異在被遮掉或截斷的部分裡。"]
                           + (["  現在的指紋裡被遮過或改寫過的行："] + ["    " + l for l in masked] if masked else ["  現在的指紋沒有任何一行被遮過——快取檔的指紋欄位可能不是和它的條目一起寫入的。"]))
    lines = ["快取檔記的環境指紋與現在的環境不同，差在 %d 項（鍵裡含指紋全文，所以快取檔裡的每一筆都對不上）：" % len(diff)]
    for _label, a, b in diff:
        for l in a or ["（沒有這一項）"]:
            lines.append("  - 快取檔：" + l)
        for l in b or ["（沒有這一項）"]:
            lines.append("    現在　：" + l)
    return "differs", lines


# (名稱, 要替換的字串, 替換成什麼)。每個 old 必須在 validate.py 中**恰好出現一次**。
# `None` 的 new 代表特殊處理（見 _apply）。
MUTATIONS = [
    ("no-base fail-loud 整段", "__SPECIAL_NOBASE__", None),
    ("version 不同步", "        elif mp_ver != pj_ver:", "        elif False:"),
    ("兩邊都缺 version", "        if pj_ver is None or mp_ver is None:", "        if False:"),
    ("seen == 0 保險", "    if seen == 0:", "    if False:"),
    ("反向檢查（缺 entry）",
     "        if pathlib.Path(os.path.normpath(pdir)) not in claimed:", "        if False:"),
    # R18 security S-3 / DA-1：兩層 containment 共用一個靶，於是只有一層有網。兩層各自一個靶。
    ("containment：實際要讀的 plugin.json（.claude-plugin 是 symlink）",
     "        outside = [p for p in (resolved, pj) if not _inside(p, repo_abs)]",
     "        outside = [p for p in (resolved,) if not _inside(p, repo_abs)]"),
    ("containment：plugin 目錄本身（plugins/evil 是 symlink，json 解析回 repo 內）",
     "        outside = [p for p in (resolved, pj) if not _inside(p, repo_abs)]",
     "        outside = [p for p in (pj,) if not _inside(p, repo_abs)]"),
    # R18 security S-4：fork 可控的 JSON 型別讓這道 CRITICAL 閘門拋 TypeError 被 gate() 吞掉。
    ("source.path 型別守衛", "            if rel is not None and not isinstance(rel, str):", "            if False:"),
    ("source 缺席守衛（第三態）", "        elif src is None:", "        elif False:"),
    ("source 遠端來源封閉列舉", '                if isinstance(kind, str) and kind in REMOTE_SOURCES:', "                if False:"),
    ("abs/.. 前置檢查",
     '        if os.path.isabs(rel) or ".." in pathlib.PurePosixPath(rel).parts:',
     "        if False:"),
    ("description 漂移 warning",
     "        if pj_desc is not None and mp_desc is not None and pj_desc != mp_desc:",
     "        if False:"),
    ("per-plugin semver",
     "            if val is not None and version_tuple(val) is None:", "            if False:"),
    ("撞名檢查", "        if builtin_keys is not None:\n            clash = sorted(",
     "        if False:\n            clash = sorted("),
    ("override warning", "            if overriding:", "            if False:"),
    ("同檔重複 key", "        if dup:", "        if False:"),
    ("header 重複欄位", "        if dupes:", "        if False:"),
    ("欄位數過多（focus 逗號未 quote）", "        if extra:", "        if False:"),
    ("整份複製 catalog 的 header",
     '        if "profile" in fieldnames and "key" in fieldnames and "focus" in fieldnames:',
     "        if False:"),
    ("未知 header 欄", "        if unknown:", "        if False:"),
    ("缺 key/focus 的列", "        if bad:", "        if False:"),
    ("解析出 0 條 lens", "        if not rows:", "        if False:"),
    ("key 以 # 開頭", '            if (r["key"] or "").lstrip().startswith("#"):',
     "            if False:"),
    ("lenses/ 下子目錄", "        if p.is_dir():", "        if False:"),
    ("大寫 .CSV", '        elif p.suffix != ".csv":', "        elif False:"),
    ("略過 dotfile", '        if p.name.startswith("."):', "        if False:"),
    ("lenses/ 目錄不存在", "    if not d.is_dir():", "    if False and not d.is_dir():"),
    ("沒有合法 csv", "    if not good:", "    if False:"),
    ("catalog 缺檔", "    if not cat.is_file():", "    if False and not cat.is_file():"),
    ("catalog header 缺 profile",
     '            if "profile" not in fields or "key" not in fields:', "            if False:"),
    ("catalog 解析出 0 條", "    if not out:", "    if False:"),
    ("lister 不存在", "        if not lister.is_file():",
     "        if False and not lister.is_file():"),
    ("lister rc=0 空輸出", "            elif not r.stdout.split():", "            elif False:"),
    ("profile 名稱閘門",
     "        if known_profiles is not None and profile not in known_profiles:",
     "        if False:"),
    ("認不得的真假值要報錯", "                if raw not in TRUTHY + FALSY:", "                if False:"),
    ("CSV 含 NUL 要報錯", '                if "\\0" in fh.read():', "                if False:"),
    ("pack 版本不收 build metadata", '    elif m["build"]:', "    elif False:"),
    ("lenses/ 自己是 symlink（指到 repo 內）", "    if d.is_symlink():", "    if False:"),
    ("JSON 不收 NaN／Infinity", "json.loads(raw, parse_constant=_not_json)", "json.loads(raw)"),
    ("marketplace name 不含空白", '    elif re.search(r"\\s", mp_obj["name"]):', "    elif False:"),
    ("owner 要有 name", '    elif not isinstance(owner.get("name"), str) or not owner["name"]:', "    elif False:"),
    ("entry 的 author 是物件", '        if "author" in entry and not isinstance(entry["author"], dict):', "        if False:"),
    ("entry 的 keywords 是字串陣列", "        if not isinstance(words, list) or not all(isinstance(w, str) for w in words):", "        if False:"),
    ("base ref 不存在",
     '    if subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}"],',
     '    if False and subprocess.run(["git", "rev-parse", "--verify", "--quiet", '
     'f"{base}^{{commit}}"],'),
    ("prerelease 排序", '    if m["pre"] is None:\n        return core + (1,)',
     '    if True:\n        return core + (1,)'),
    ("未 commit warning", "    if dirty.returncode == 0 and dirty.stdout.strip():",
     "    if False:"),
    ("pack 改名偵測", "    moved_pj = _find_pack_at(repo, cmp_base, pj_rel, pack_name)",
     "    moved_pj = None"),
    ("bump 比較（tn <= tp）", "    elif tn <= tp:\n", "    elif False:\n"),   # `\n`：#42 的層 ① 那一行後面帶註解，兩者才各自唯一
    ("entry name 缺席", "        if not ent_name:", "        if False:"),
    ("entry name 與 plugin.json 不符", "        elif ent_name != pj_name:",
     "        elif False:"),
    ("兩個 entry 指向同一目錄", "        if resolved in claimed_paths:", "        if False:"),
    ("lenses/ 下 symlink", "        if p.is_symlink():", "        if False:"),
    ("隱藏的 .csv", '        if p.name.startswith(".") and p.suffix == ".csv":',
     "        if False:"),
    ("manifest 型別不是 dict", "    if not isinstance(obj, dict):", "    if False:"),
    ("plugins 不是 list", "    if not isinstance(plugins, list):", "    if False:"),
    ("plugins 元素不是 dict", "        if not isinstance(entry, dict):", "        if False:"),
    ("--event choices", 'ap.add_argument("--event", metavar="<github-event-name>", choices=EVENTS,',
     'ap.add_argument("--event", metavar="<github-event-name>",'),
    ("check_version 的 semver 閘門", "    if version_tuple(version) is None:", "    if False:"),
    ("rcN prerelease warning", "        if risky:", "        if False:"),
    ("lenses/ 目錄本身的 containment", "    if not _inside(d.resolve(), repo_abs):",
     "    if False:"),
    ("catalog 的 containment", "    if not _inside(cat.resolve(), repo.resolve()):",
     "    if False:"),
    ("check_bumped 的 now 型別守衛", "    if now_obj is None:", "    if False and now_obj is None:"),
    ("check_bumped 的 prev 型別守衛", "    if prev_obj is None:",
     "    if False and prev_obj is None:"),
    ("純改名不算 lens 變更",
     '        if parts[0] == "R100" and len(parts) == 3 and parts[1].rsplit("/", 1)[-1] == parts[2].rsplit("/", 1)[-1]:',
     "        if False:"),
    ("反向檢查的 name 交叉比對", "            if dir_name in named_entries:", "            if False:"),
    ("workflow-command 消毒（值層）", '    t = t.replace("::", "∷")', "    t = t"),
    ("workflow-command 消毒（emit 的一行一行）",
     "    t = collapse_lines(str(line))",
     "    t = str(line)"),
    # #33 verify R11：真正的輸出邊界（stdout + stderr 的行首 `::`）與它的兩個安裝點。
    ("輸出邊界（行首 :: 中和）",
     '        if line.lstrip().startswith("::"):',
     "        if False:"),
    ("輸出邊界（stdout 安裝）", "    if not isinstance(sys.stdout, LineSanitiser):", "    if False:"),
    ("輸出邊界（stderr 安裝）", "    if not isinstance(sys.stderr, LineSanitiser):", "    if False:"),
    # R11 #5：`R100` 判定的**放寬**方向 —— 原本只有「整段拿掉」（過嚴）那一個方向的靶。
    ("純改名判定放寬（R0xx 也算純改名）",
     '        if parts[0] == "R100" and len(parts) == 3 and parts[1].rsplit("/", 1)[-1] == parts[2].rsplit("/", 1)[-1]:',
     '        if parts[0].startswith("R") and len(parts) == 3 and parts[1].rsplit("/", 1)[-1] == parts[2].rsplit("/", 1)[-1]:'),
    ("純改名判定放寬（跨 profile 的 R100 也算純改名）",
     '        if parts[0] == "R100" and len(parts) == 3 and parts[1].rsplit("/", 1)[-1] == parts[2].rsplit("/", 1)[-1]:',
     '        if parts[0] == "R100":'),
    # 「沒改名時回 None」由函式開頭的 `_in_tree(repo, ref, pj_rel)` 負責。
    ("pack 在 base 就在現路徑時不算改名（別的 pack 搬一條 lens 進來要 bump）",
     "    if _in_tree(repo, ref, pj_rel):", "    if False:"),
    ("舊位置在 HEAD 還在時不算改名（新增 pack 時從主 plugin 搬檔）",
     ' and not _in_tree(repo, "HEAD", candidate):', ":"),
    ("字串 source 不以 './' 開頭要報錯（Claude Code 不收）",
     """            if src.startswith("./"):
                rel = src[2:] """, """            if True:
                rel = src[2:] if src.startswith("./") else src """),
    ("plugin.json 缺 name 要報錯", "        elif not isinstance(pj_name, str) or not pj_name:", "        elif False:"),
    ("lens 的 key 不得是 harness 的席次名", "        if reserved:", "        if False:"),
    ("pack CSV 少一個右引號要報錯（strict）", 'restval=None, strict=True)', "restval=None)"),
    ("層 ① 降版不是 bump", "    elif tn <= tp:                               # 層 ①", "    elif tn == tp:                               # 層 ①"),
    ("取代標了 needsSrt 的 built-in 而沒標要提醒", "            if no_srt:", "            if False:"),
    ("collector_wiring 只認命令形狀，不認佔位符裡的名字",
     'any(ln.lstrip().startswith("python3 ") and "bin/pai-collect-lens-layers" in ln for ln in lines)',
     'any("pai-collect-lens-layers" in ln for ln in lines)'),
    ("key 頭尾的 BOM 照解析器去掉", '((r.get(c) or "").strip(_BLANK) for c in ("key", "focus"))', '((r.get(c) or "").strip() for c in ("key", "focus"))'),
    ("key 不能含看不見的字元", 'if not r["key"].isprintable() or HIDDEN.search(r["key"]):', 'if False:'),
    ("key 不能含 isprintable() 放行的看不見字元", 'if not r["key"].isprintable() or HIDDEN.search(r["key"]):', 'if not r["key"].isprintable():'),
    ("TRUTHY 與 pai-parse-lens-csv 同一組值", 'TRUTHY = ("1", "true", "yes")', 'TRUTHY = ("1", "true")'),
    ("entry name 登記在所有 continue 之前",
     "            if entry[\"name\"] in entry_names:", "            if False:"),
    ("description 版號前綴",
     "            if m_desc and pj_ver and m_desc.group(1) != pj_ver:", "            if False:"),
    # R12（logic L4）：「第一個 v<semver>: 就是最新」是慣例；把 search 換成取最後一個 match 要被抓到。
    ("description 版號前綴取第一個（最新在前）",
     '            m_desc = re.search(r"(?<![A-Za-z0-9])v(\\d+\\.\\d+\\.\\d+(?:[-+][0-9A-Za-z.-]+)?):", str(desc or ""))',
     '            m_desc = (lambda ms: ms[-1] if ms else None)(list(re.finditer(r"(?<![A-Za-z0-9])v(\\d+\\.\\d+\\.\\d+(?:[-+][0-9A-Za-z.-]+)?):", str(desc or ""))))'),
    ("description 版號前綴的 CJK 相黏（R13 N2）",
     '            m_desc = re.search(r"(?<![A-Za-z0-9])v(\\d+\\.\\d+\\.\\d+(?:[-+][0-9A-Za-z.-]+)?):", str(desc or ""))',
     '            m_desc = re.search(r"\\bv(\\d+\\.\\d+\\.\\d+(?:[-+][0-9A-Za-z.-]+)?):", str(desc or ""))'),
    ("check_version 的 containment（R13 N1）", "    if not _inside(manifest.resolve(), ws):", "    if False:"),
    ("反向 glob 的 containment",
     "        if not _inside(found.resolve(), repo_abs):", "        if False:"),
    # R18 regression B-1 / DA-2：一個粗靶蓋住五個轉義，靠 `,` 那條測試就被殺掉，另外四個沒有網。
    # 靶的顆粒度要對齊**被測的那一件事**，不是對齊「一行程式碼」。沒有網的 `%` 正是可利用的那個。
    ("property 轉義 %（prop；必須第一個，否則 %XX 被二次解碼）",
     'str(value).replace("%", "%25")', "str(value)"),
    ("property 轉義 CR（prop）", '.replace("\\r", "%0D")', ""),
    ("property 轉義 LF（prop）", '.replace("\\n", "%0A")', ""),
    ("property 轉義 :（prop）", '.replace(":", "%3A")', ""),
    ("property 轉義 ,（prop）", '.replace(",", "%2C")', ""),
    # R12（三 lens + DA）：輸出邊界的「行」必須是 runner 的定義。把它換回 Python splitlines() 曾是 R11 的洞（R12 修法之後 splitlines() 只會多切幾段、方向安全，這個靶預期存活，見 EXPECTED_SURVIVE）。
    ("輸出邊界的行定義（runner 的，不是 splitlines）",
     "        segs = [x for x in self._LINE_END.split(data) if x]",
     "        segs = [x for x in data.splitlines(keepends=True) if x]"),
    ("反向 glob 走 load_obj",
     "            found_obj = load_obj(found, found, errs)",
     "            found_obj = json.loads(found.read_text(encoding=\"utf-8\"))"),
    ("lister 的 containment",
     "        elif not _inside(lister.resolve(), repo.resolve()):", "        elif False:"),
    ("main() 逐閘門隔離（R13 DA-1）", "        except Exception as e:                      # noqa: BLE001 —— 這裡就是要接住一切",
     "        except () as e:"),
    ("emit 認命令頭前先 lstrip（R13 DA-12）", "    t = collapse_lines(str(line)).lstrip()", "    t = collapse_lines(str(line))"),
    ("harness 的 containment（R13 R13-4）",
     "        elif not _inside(harness.resolve(), repo.resolve()):", "        elif False:"),
    # R12 DA-1：runner 的第二套語法。V1 是 IndexOf，只能全行取代。
    ("V1 `##[` 中和（輸出邊界）", '        return line.replace("##[", "##⟦")', "        return line"),
    ("輸出邊界緩衝未完成的一行", '        if segs and not segs[-1].endswith(("\\n", "\\r")):', "        if False:"),
    # R18 DA-2：`wc()` 自己那層的 collapse_lines 沒有靶（emit 那層有），而 `_LINE_BREAKS` 的
    # 11 個分隔符只有 8 個有網。粗顆粒的靶蓋住細顆粒的缺口，第三處。
    ("wc() 自己那層的 collapse_lines", "    t = collapse_lines(str(value))", "    t = str(value)"),
    ("分隔符表：\\x1c（**替換**而非刪除——長度不變，才驗得到行為）",
     '"\\x1c", ', '"\\x07", '),
    ("分隔符表：\\x1d（**替換**而非刪除——長度不變，才驗得到行為）",
     '"\\x1d", ', '"\\x07", '),
    ("分隔符表：\\x1e（**替換**而非刪除——長度不變，才驗得到行為）",
     '"\\x1e", ', '"\\x07", '),
    ("V1 `##[` 中和（emit）", '    t = t.replace("##[", "##⟦")', "    t = t"),
    ("emit 截斷保留命令頭", "    if len(msg) > 4000:", "    if False:"),
    # R12 DA-6：這個守衛在目前的入口條件（`old_path.endswith("/" + suffix)`）下**依構造不可達**
    # （old_pack == pack_rel ⟺ old_path == new_path，git 不會對同路徑輸出 R）。保留為防禦（R11 #5 才
    # 剛放寬過隔壁的入口），但它**永遠殺不掉**——列在 EXPECTED_SURVIVE，不算「可能缺測試」的存活。
    ("pack 內部改名不投票（依構造不可達，保留為防禦）",
     "                if old_pack != pack_rel:", "                if True:"),
]

MUTATIONS += [
    # R13（security S1）：非 UTF-8 manifest 的第三、第四個 crash 站點。
    ("pack_name 讀取的 UnicodeDecodeError",
     "        except (OSError, UnicodeDecodeError, json.JSONDecodeError):\n            pack_name = None",
     "        except (OSError, json.JSONDecodeError):\n            pack_name = None"),
    ("pack_name 讀取的 containment（R13 N1 第九處）",
     "    if _inside(_pj_path.resolve(), repo.resolve()):", "    if True:"),
    ("git show 解碼 errors=replace（HEAD 側）",
     '    cur = subprocess.run(["git", "show", f"HEAD:{pj_rel}"],\n                         cwd=repo, capture_output=True, text=True, errors="replace")',
     '    cur = subprocess.run(["git", "show", f"HEAD:{pj_rel}"],\n                         cwd=repo, capture_output=True, text=True)'),
    # ── #33 verify R14 ──
    ("repo_root None 在 CI 報錯（R14 L-1：五道閘門不得靜默蒸發）",
     '    if os.environ.get("GITHUB_ACTIONS") == "true":\n        errs.append("::error::" + what',
     '    if False:\n        errs.append("::error::" + what'),
    ("collector_wiring 缺 repo 不印假 warning（R14 L-1）",
     '        if repo is None:\n            own, wired = "(no repo)", "skip"',
     '        if False:\n            own, wired = "(no repo)", "skip"'),
    ("root marketplace.json 的 containment（R14 L-2 第十處）",
     "    if not _inside(mp.resolve(), repo.resolve()):", "    if False:"),
    ("SKILL.md 的 containment（R14 L-2 第 11 處）",
     '    if not _inside((d / "SKILL.md").resolve(), repo.resolve()):', "    if False:"),
    ("lenses/ 目錄層 containment 不依賴 repo_root（R14 L-1）",
     "    repo_abs = (repo_root(root) or root).resolve()",
     '    repo_abs = (repo_root(root) or pathlib.Path("/")).resolve()'),
    ("PAI_HARNESS 顯式傳入（R14 E-2 / L-7）",
     'env={**os.environ, "PAI_HARNESS": str(harness)})', "env={**os.environ})"),
    ("lister stderr 不進 annotation（R14 S1 / L-6）",
     'errs.append(f"::error::無法取得 PROFILES 清單（pai-list-profiles rc={r.returncode}；',
     'errs.append(f"::error::無法取得 PROFILES 清單：{r.stderr.strip()}（pai-list-profiles rc={r.returncode}；'),
    ("check_csvs 沒有跑的具名訊息（R14 L-3a gate 相依）", "    elif files is None:", "    elif False:"),
    ("drain 迴圈的保護（R14 L-3b）",
     "        except Exception as ex:                     # noqa: BLE001", "        except () as ex:"),
    # ── #33 verify R15 ──
    ("check_csvs 空清單的具名訊息（R15 L-4）",
     '        errs.append("::error::check_csvs 沒有跑（lenses/ 沒有任何合法的 CSV 檔）',
     '        pass  # ("::error::check_csvs 沒有跑（lenses/ 沒有任何合法的 CSV 檔）'),
    ("NO_REPO_GATES 少列一道（R15 DA-3：手寫封閉列舉要有網）",
     '"撞名（builtin-lenses.csv）", ', ''),
    ("base 字串進 annotation 經 wc()（R15 DA-5 同類：外部字串進 annotation 一律 wc）",
     "errs.append(f\"::error::base ref '{wc(base)}' 不在本地歷史內",
     "errs.append(f\"::error::base ref '{base}' 不在本地歷史內"),
    ("version 字串進 annotation 經 wc()（R16）",
     "需要 semver version（現在是 '{wc(version)}'）", "需要 semver version（現在是 '{version}'）"),
    ("dirty 路徑清單進 annotation 經 wc()（R16）", '              + wc(", ".join(paths)))', '              + ", ".join(paths))'),
    # R22 security S-1：taint 的鏈補上 gate() 間接呼叫與回傳值之後才看得見的兩個站點。
    ("check_csvs 的 rel 經 ann_path（R22 S-1：R12 第 5 條的缺陷類別靠這個洞回來）",
     "        rel = ann_path(path, root)", "        rel = str(path)"),
    ("profile 名進 annotation 經 wc()（R22 S-1 鏈打通後才看得見）",
     "::error file={rel}::'{wc(profile)}' 不是既有 profile",
     "::error file={rel}::'{profile}' 不是既有 profile"),
    ("entry name 進 annotation 經 wc()（R17 logic L-3/L-4：taint 網涵蓋 manifest 來源）",
     "f\"::error file={prop(mp)}::{wc(entry.get('name'))} 的 source {wc(repr(src))} \"",
     "f\"::error file={prop(mp)}::{entry.get('name')} 的 source {wc(repr(src))} \""),
    ("CSV 欄名進 annotation 經 wc()（R17 L-4）",
     "（現在是 {wc(fields)}）", "（現在是 {fields}）"),
    ("profile 清單經 wc() 進 annotation（R15 S-2）",
     "f\"（真源 PROFILES 有：{wc(', '.join(sorted(known_profiles)))}）。\"",
     "f\"（真源 PROFILES 有：{', '.join(sorted(known_profiles))}）。\""),
]
# R26 regression R-3 抓到這裡曾宣稱 neutralise.py 的行為已被 CI 裡的兩條中和測試接住——**那是假的**：
# 把它的串流一行 revert 回 `read()`，139 條全綠、114 靶全中。它現在**在 mutation 範圍內**
# （守備單位 `neutralise`，靶在下方 R26 M6 那一段），且由 `test_neutralise_streams_instead_of_buffering_until_eof`
# 釘住；那個靶實測會被殺掉。

# ── R26 M6 / G-R27-6：守備範圍擴到 lint 與 neutralise ───────────────────────────────
# 下面每一個靶都對應一個**本輪或上一輪新加的機制**。R26 的 sweep 對它們 7/7 SURVIVED ——
# 也就是整段刪掉而 selftest 照樣全綠。靶進來之後，那些機制才第一次有「它有沒有在擋東西」的量測。
MUTATIONS += [
    ("lint: heredoc 終止判定（R26 M2：吃 YAML 縮排時這分支不可達）",
     "            if probe == delim and not body_continued:", "            if False:", "lint"),
    ("lint: heredoc 佇列接續（R26 M3：`pending[0]` 不是 FIFO）",
     '                heredoc = pending.pop(0) if pending else None\n                body_continued = False\n            elif in_sub', '                heredoc = None\n                body_continued = False\n            elif in_sub', "lint"),
    # R27 把這一條列入 EXPECTED_SURVIVE，理由是：關掉之後 `<<<` 落到下面的 `<<` 分支，分隔字從第三個 `<`
    # 讀起、`<` 在 `SHELL_WORD_BREAK` 裡 ⇒ delim 為空、不產生 heredoc ⇒ 行為等價。**那個論證只看了第一個 `<<`，
    # 是錯的**（#33 verify R37 全輪 mutation 抓到）：`<<<<<EOF`（bash 裡是語法錯誤）拿掉這個分支後，掃描器會在後面的
    # `<<` 登記 heredoc、對齊跟著錯位——`bypass-r37t8-misaligned-herestring-heredoc` 從 rule-red 變成 pass（繞過方向）。
    # 已從 EXPECTED_SURVIVE 移除，靶名也拿掉「依構造等價」。
    ("lint: `<<<` 是 here-string 不是 heredoc",
     '            if line.startswith("<<<", i):', "            if False:", "lint"),
    ("lint: `$((` 深度內不判 heredoc（R26 M3）",
     '            if arith or brk or cond:', '            if brk or cond:', "lint"),
    ("lint: `<<-` 剝 tab（R26 M3）",
     '                if line[j:j + 1] == "-":            # 切片越界回空字串，不另寫 `j < n` 守衛', "                if False:", "lint"),
    ("lint: 單引號狀態分支（R26 logic MEDIUM-6：整段刪掉 selftest 仍綠）",
     '            if quote == "\'":', "            if False:", "lint"),
    ("lint: 續行摺疊（R26 M5：`cat <\\` ⏎ `<EOF`）",
     "                if li + spans < len(lines):", "                if False:", "lint"),
    ('lint: block scalar 共同縮排先剝除（R26 M2）',
     'scan_in = fold_block(dedent_block(run_lines, explicit_pad), block_folded)',
     'scan_in = fold_block(run_lines, block_folded)', "lint"),
    ("lint: YAML 引號純量先解碼（R26 M4：未實作的逃脫不得猜）",
     "            decoded = yaml_decode_scalar(inline[:len(inline) - len(yaml_cmt)] if yaml_cmt else inline)",
     "            decoded = inline[:len(inline) - len(yaml_cmt)] if yaml_cmt else inline", "lint"),
    ("lint: jobs 子樹的 flow 值 fail-closed（R26 M1(b)）",
     '        if (":" in code_val and top_key == "jobs") or not balanced:',
     "        if False:", "lint"),
    # ── R30 H-1…H-6 與 MB-1、7、8、9、11、12（G-R31-1）：lint 裡的新機制各一個靶；其餘 MB 項的修法在神諭與語料工具裡 ──
    # 每一條的括號裡寫「關掉它，哪個 fixture 翻色」——答不出來的不該進來。
    ("lint: heredoc 分隔字做整詞 quote removal（R30 H-1 → good-dq-delim-dollar-literal、bypass-heredoc-in-dq-cmdsubst 等 20 張）",
     '                    if c in ("\'", \'"\'):\n                        saw_word = True',
     "                    if False:\n                        saw_word = True", "lint"),
    ("lint: `$\'…\'` 的 `\\\'` 是逃脫不是收尾（R30 H-2 → 由產生語料的 ansic 維度守）",
     '            if line.startswith("$\'", i):', "            if False:", "lint"),
    ("lint: `${…}` 整段消費（R30 H-3 → bypass-param-expansion-hash）",
     '\n            if line.startswith("${", i):\n                # **只有巢狀的', '\n            if False:\n                # **只有巢狀的', "lint"),
    ("lint: 反引號是詞界（R30 H-4 → bypass-backtick-hash）",
     'SHELL_WORD_BREAK = " \\t;&|()<>`"', 'SHELL_WORD_BREAK = " \\t;&|()<>"', "lint"),
    ('lint: 折疊 block scalar 先折再掃（R30 H-5 → bypass-folded-comment-eats-next-line、-folded-three-content-lines 等 5 張）',
     'scan_in = fold_block(dedent_block(run_lines, explicit_pad), block_folded)',
     'scan_in = dedent_block(run_lines, explicit_pad)', "lint"),
    ('lint: 管線左邊必須有東西（R30 H-6 → bypass-leading-pipe-literal）',
     'r"[^|\\s;&(]\\s*\\|(?!\\|)&?\\s*python3',
     'r"\\|(?!\\|)&?\\s*python3', "lint"),
    ("lint: 邏輯行只在續行運算子後接續（R30 H-6 的另一半 → bypass-leading-pipe-literal）",
     "        if logical and CONT_RE.search(logical[-1]):", "        if logical and True:", "lint"),
    ("lint: explicit_pad 只取標頭本身的指示子（R30 MB-1 → good-block-header-comment-digit）",
     "            ind = m_hdr.group(1) or m_hdr.group(2)      # 只取標頭本身的指示子，不碰行尾註解",
     '            ind = (re.search(r"[1-9]", inline) or [None] and None) and re.search(r"[1-9]", inline).group()', "lint"),
    ("lint: 純空白行也剝區塊縮排（R30 MB-11 → good-whitespace-heredoc-delimiter）",
     "    return [lines[0]] + [l[pad:] for l in lines[1:]]",
     "    return [lines[0]] + [(l[pad:] if l.strip() else l) for l in lines[1:]]", "lint"),
    ("lint: 單引號字元留在 code 裡（R30 MB-12 → good-empty-single-quotes-before-neutralise）",
     '                code.append("\'" if ch == "\'" else " ")', '                code.append(" ")', "lint"),
    ("lint: 雙引號字元留在 code 裡（R30 MB-12 → good-empty-quotes-before-neutralise）",
     '                code.append(\'"\' if ch == \'"\' else " ")', '                code.append(" ")', "lint"),
    ("lint: root_indent 由解析器認定的 key 行決定（R30 MB-7 → bypass-shallow-continuation-flow-mapping）",
     "    root_indent = min((ind for _i, ind, _k in key_lines), default=0)",
     "    root_indent = min((len(m.group(1)) for i in range(len(raw)) for m in [KEY_RE.match(norm[i])] if m), default=0)",
     "lint"),
    ("lint: tag 也 fail-closed（R30 MB-8 → bypass-tag-value-nested）",
     '            if val.startswith(("&", "*", "<<", "!")):', '            if val.startswith(("&", "*", "<<")):', "lint"),
    ("lint: 引號 key 先解碼再比對、解不出來就當可能是 run（R30 MB-9 → bypass-hexkey-tab-run）",
     '            if dec == "run" or dec is None:', '            if dec == "run":', "lint"),
    ("neutralise: 串流而不是讀到 EOF 才動（R26 M6／regression R-3）",
     "        chunk = sys.stdin.buffer.read1(65536)",
     "        chunk = sys.stdin.buffer.read()", "neutralise"),
    ("neutralise: 增量解碼，不把跨塊的字切成兩半", "        w.write(dec.decode(chunk))",
     '        w.write(chunk.decode("utf-8", "replace"))', "neutralise"),
    # ── R28 D1–D8b（G-R29-2）：本輪每個新機制一個靶，靶與 fixture 同一個 commit 進來 ──
    # 每一條都要能回答「關掉它，哪個 fixture 翻色」（答案寫在名稱括號裡）。
    ("lint: heredoc 終止字要完全相等（R28 D1：`EOF ` 不終止 → bypass-heredoc-terminator-trailing-space）",
     "            if probe == delim and not body_continued:",
     "            if probe.rstrip() == delim and not body_continued:", "lint"),
    ("lint: 未引號 heredoc 內文行尾反斜線續行（R28 D3 → bypass-heredoc-body-backslash-before-terminator）",
     "            if probe == delim and not body_continued:",
     "            if probe == delim:", "lint"),
    ("lint: 未引號分隔字含反斜線視同引號（R28 D2：`<<E\\OF` → good-unquoted-delim-backslash）",
     '                    if c == "\\\\":                                     # 行尾的 `\\` 已被上面的續行分支接走\n                        quoted = True; delim += line[j + 1]; j += 2; continue',
     "                    if False:\n                        quoted = True; delim += line[j + 1]; j += 2; continue", "lint"),
    # ── R31：分隔字詞裡的**行尾**反斜線是續行、不是逃脫（bash 5.3 實測；R30 的註解把
    #    「行尾 `\\` 不續行」寫成全稱，那句是假的）。兩個引號脈絡各一條規則、各一個靶。──
    ("lint: 未引號分隔字的行尾反斜線是續行且**不**使 heredoc quoted（R31 → good-unquoted-delim-line-continuation）",
     '                    if c == "\\\\" and j + 1 == n:                          # 越界由 _next_phys 回 "" 處理',
     "                    if False:", "lint"),
    # ── R33（#33 verify R32）：每一條括號裡寫「還原它，哪個 fixture 翻色」，且翻色紀錄在 CHANGELOG R33 段 ──
    ("lint: `${…}` 內的引號要追蹤（R32 regression HIGH-1 → good-github-expression-format-brace）",
     '        if c == "\'":\n            k = line.find("\'", j + 1)', '        if False:\n            k = line.find("\'", j + 1)', "lint"),
    ("lint: `${…}` 內的 `\\}` 是逃脫不是收尾（R32 security S-1 → bypass-param-expansion-escaped-brace）",
     '        if c == "\\\\":\n            if j + 1 >= n:\n                return None', '        if False:\n            if j + 1 >= n:\n                return None', "lint"),
    ("lint: 分隔字詞尾不以反引號斷詞（R32 logic L-1／DA-3 → bypass-heredoc-delim-backtick；R34 拆開：原本是反引號＋括號的複合突變）",
     'DELIM_WORD_BREAK = " \\t;&|()<>"', 'DELIM_WORD_BREAK = " \\t;&|()<>`"', "lint"),
    ("lint: 分隔字詞尾以 `(` `)` 斷詞（R34 logic F2／regression H-1 → bypass-heredoc-delim-close-paren、good-heredoc-delim-subshell-paren）",
     'DELIM_WORD_BREAK = " \\t;&|()<>"', 'DELIM_WORD_BREAK = " \\t;&|<>"', "lint"),
    ("lint: 續行吃掉的格數含跳過的佔位（R34 regression H-2 → bypass-folded-continuation-*-rescan）",
     "        return lines[k], k - start + 1", "        return lines[k], 1", "lint"),
    ("lint: 空分隔字也登記 heredoc（R32 Codex 第 3 條／DA-5 → bypass-heredoc-delim-empty）",
     "                if saw_word:", "                if delim:", "lint"),
    ("lint: 折疊是遞移的——折完累積點不重設（R32 logic L-0／DA-2 → bypass-folded-three-content-lines）",
     "                out.append(None)                # 佔位：行數不變，但 runner 眼中沒有這一行",
     "                out.append(None); acc = None", "lint"),
    ("lint: 內容行後的第一個空行是分隔符不是一行（R33 自查 → bypass-folded-blank-separator-empty-delim）",
     "        drop_first = prev_flush_content and not nxt_more",
     "        drop_first = False", "lint"),
    ("lint: 分隔字裡的引號沒在同一行收尾 → fail-closed 走 PARSE（R31 → bypass-dq-delim-closing-quote-next-line 等 4 個）",
     '                        if j >= n:                   # 迴圈是因為讀到行尾才停的：收尾引號不存在', '                        if False:                    # 迴圈是因為讀到行尾才停的：收尾引號不存在', "lint"),
    ("lint: 雙引號分隔字的行尾反斜線是續行（R31 → good-dq-delim-line-continuation）",
     '                            if q == \'"\' and line[j] == "\\\\" and j + 1 == n:   # 越界由 _next_phys 回 "" 處理',
     '                            if False:   # 越界由 _next_phys 回 "" 處理', "lint"),
    ('lint: `((` 進算術深度（R28 D4：`$((` 也走這裡 → good-arith-command-shift-then-pipe）',
     'if line.startswith("((", i) and (prev_sig == "$" or cmd_pos):',
     'if False:', "lint"),
    ("lint: `))` 退算術深度（R28 D4：不退則後面的 heredoc 全被忽略 → good-arith-then-pipe-sameline）",
     '                        arith -= 1; code.append("))")', '                        arith -= 0; code.append("))")', "lint"),
    ("lint: 續行重掃前還原 heredoc 佇列快照（R28 D6 → good-heredoc-opener-continuation）",
     "                    pending = list(pending0)", "                    pass", "lint"),
    ("lint: 顯式縮排指示子決定剝多少（R28 D5：`|2` 下 `  EOF` 不終止 → bypass-explicit-indent-indicator）",
     "                explicit_pad = len(KEY_RE.match(norm[r]).group(1)) + int(ind)",
     "                explicit_pad = None", "lint"),
    ("lint: 淺於指示子的內文行是 YAML 錯誤（R28 D5 → bypass-explicit-indent-shallow）",
     "        if explicit_pad is not None and any(", "        if False and any(", "lint"),
    ("lint: 指示子只接受 1-9（R28 D5：`|0` 是 YAML 錯誤 → bypass-explicit-indent-zero）",
     'BLOCK_SCALAR_RE = re.compile(r"^[|>](?:([1-9])[+-]?|[+-]([1-9])?)?\\s*(#.*)?$")',
     'BLOCK_SCALAR_RE = re.compile(r"^[|>](?:([0-9])[+-]?|[+-]([0-9])?)?\\s*(#.*)?$")', "lint"),
    ("lint: 不合法的 block scalar 標頭只印 PARSE 不印 RULE（R28 D5／R24 DA-8(b) → bypass-explicit-indent-zero）",
     '        elif inline[:1] in ("|", ">"):', "        elif False:", "lint"),
    ("lint: 引號純量後的 YAML 行尾註解先切掉再解碼（R28 D7 → good-quoted-run-trailing-comment-dq/sq）",
     "            decoded = yaml_decode_scalar(inline[:len(inline) - len(yaml_cmt)] if yaml_cmt else inline)",
     "            decoded = yaml_decode_scalar(inline)", "lint"),
    ("lint: 引號純量後的 YAML 行尾註解算宣告來源 (3)（R28 D7 → good-quoted-run-logfilter-comment）",
     "        decl_lines += shell_decls + yaml_trailing_cmts", "        decl_lines += shell_decls", "lint"),
    ("lint: yaml_split_comment 雙引號內 `\\\"` 是逃脫不是收尾（R28 D8b → good-flow-seq-escaped-quote）",
     '            if quote == \'"\' and ch == "\\\\":', "            if False:", "lint"),
]

# ── R35（#33 verify R34 的 lint 修法：每一條都在 test/ 複本上單獨還原、看過它翻色）──
MUTATIONS += [
    ("lint: YAML 縮排只剝空白、tab 是內容（R34 logic F4 → bypass-tab-indent-*）",
     '(len(l) - len(l.lstrip(" ")) for l in body)', '(len(l) - len(l.lstrip()) for l in body)', "lint"),
    ("lint: `${…}` 裡的命令替換照 bash 配對（R34 logic F1 p1/p2 → bypass-param-expansion-backtick-inside、-cmdsubst-inside）",
     '        if line.startswith("$(", j) or c == "`":\n            e = _cmdsub_end(line, j) if c == "$" else _backtick_end(line, j)', '        if False:\n            e = _cmdsub_end(line, j) if c == "$" else _backtick_end(line, j)', "lint"),
    ("lint: `${…}` 裡的 `$'…'` 認 `\\'` 逃脫（R34 logic F1 p4 → bypass-param-expansion-ansic-inside）",
     '        if line.startswith("$\'", j):                # ANSI-C', '        if False:                # ANSI-C', "lint"),
    ("lint: `${…}` 同一行沒收尾 fail-closed（R34 logic F1 p5 → bypass-param-expansion-multiline）",
     '                return j\n    return None\n', '                return j\n    return j\n', "lint"),
    ('lint: 雙引號裡的 `${…}` 走配對剖析（R34 logic F1 p3 → bypass-param-expansion-inside-double-quotes）',
     '                if line.startswith("${", i):\n                    e = _param_end(line, i)\n                    if e is None:\n                        unparsed = PARAM_UNPARSED\n                        break\n                    code.append(" " * (e - i)); i = e; prev_sig = "x"; continue\n                if line.startswith("$[", i):',
     '                if line.startswith("$[", i):', "lint"),
    ('lint: 雙引號裡的命令替換開 heredoc fail-closed（R35 → bypass-heredoc-in-dq-cmdsubst）',
     '                    quote = None; code.append(line[i:i + w]); i += w; prev_sig = "`" if w == 1 else "("\n                    cmd_pos = True           # 命令替換裡的第一個詞是新命令（合併 r37c×r37d：c 的雙引號分支原本不知道 cmd_pos）\n                    continue\n',
     '                    code.append(" "); i += 1; prev_sig = ch\n                    continue\n', "lint"),
    ("lint: `$'…'` 跨行 fail-closed（R34 logic F3 r2 → bypass-ansi-c-quote-unterminated）",
     '                if j >= n:\n                    # 跨行的 ANSI-C 字串', '                if False:\n                    # 跨行的 ANSI-C 字串', "lint"),
    ("lint: 命令替換裡的 heredoc 遇「以終止字開頭」的行 fail-closed（R34 logic F3 r1 → bypass-heredoc-in-dq-cmdsubst-prefix-terminator、bypass-heredoc-in-cmdsubst-after-inner-parens）",
     '            elif in_sub and delim and probe.startswith(delim)', '            elif False', "lint"),
    ("lint: 反引號深度（R35 → bypass-heredoc-in-backticks-prefix-terminator）",
     '                bt = not bt\n', '                pass\n', "lint"),
    ("lint: 命令替換深度（R35 → bypass-heredoc-in-cmdsubst-prefix-terminator）",
     '                csub += 1; code.append("$(")', '                csub += 0; code.append("$(")', "lint"),
    ('lint: 算術深度跨行保留（R34 logic F3 t2／DA t2prime → bypass-arith-multiline-shift）',
     '        lex0 = (arith, arith_par, brk, csub, cpar, cond, bt, tuple(dq_ret), tuple(map(tuple, cases)), bt_at, arith_cmd,\n                dq_back)\n',
     '        arith = 0\n        lex0 = (arith, arith_par, brk, csub, cpar, cond, bt, tuple(dq_ret), tuple(map(tuple, cases)), bt_at, arith_cmd,\n                dq_back)\n', 'lint'),
    ('lint: 算術／條件式裡的內容不是 code（R34 DA n5、n5b → bypass-pipe-inside-arith、-cond-regex）',
     '                code.append(" "); i += 1; prev_sig = "x"; continue\n            if after_compound and not ch.isspace():',
     '                code.append(ch); i += 1; prev_sig = "x"; continue\n            if after_compound and not ch.isspace():', "lint"),
    ("lint: 舊式算術 `$[…]`（R34 logic F3 t1 → bypass-arith-legacy-bracket-shift）",
     '            if line.startswith("$[", i):\n                brk = 1', '            if False:\n                brk = 1', "lint"),
    ("lint: 條件式 `[[` 開啟（R34 DA n5b → bypass-pipe-inside-cond-regex）",
     '                cond = True; code.append("[[")', '                cond = False; code.append("[[")', "lint"),
    ("lint: 分隔字 `$'…'` 的 quote removal（R34 logic F3 q2、DA n1 → bypass-heredoc-delim-ansic、good-heredoc-delim-ansic）",
     '                    if line.startswith("$\'", j):\n                        # **`$\'…\'` 做 quote removal', "                    if False:\n                        # **`$'…'` 做 quote removal", "lint"),
    ("lint: 分隔字 `$\"…\"` 的 quote removal（R34 logic F3 q3 → bypass-heredoc-delim-locale）",
     '                    if line.startswith(\'$"\', j):\n                        j += 1; continue', '                    if False:\n                        j += 1; continue', "lint"),
    ("lint: ANSI-C 的 `\\x`／`\\u` 逃脫解碼（R35 → good-heredoc-delim-ansic-escapes）",
     '        if d in "xuU":', '        if d in "":', "lint"),
    ("lint: ANSI-C 的 `\\c` fail-closed（R35 → bypass-heredoc-delim-ansic-control-char）",
     '        if d == "c":\n            return None', '        if False:\n            return None', "lint"),
]

# ── R35（#33 verify R34 的 shell／stderr／--strict 規則：每一條都在 test/ 複本上單獨還原、看過它翻色）──
MUTATIONS += [
    ('lint: step 的 shell 不是字面 bash ⇒ PARSE（R34 security S-3 → bypass-shell-python、-bash-xtrace-template）',
     '        if STRICT and eff_shell is not None and (tmpl is None or tmpl["trace"]):',
     '        if False:', "lint"),
    ("lint: shell 從 workflow defaults 繼承（R34 security S-3 → bypass-shell-python-from-defaults）",
     '            or (job["shell"] if job else None) or wf_shell', '            or (job["shell"] if job else None)', "lint"),
    ("lint: shell 從 job defaults 繼承（R35 → good-shell-bash-explicit、good-strict-pipefail-forms）",
     '            or (job["shell"] if job else None) or wf_shell', '            or wf_shell', "lint"),
    ("lint: container／Windows runner 沒寫 shell ⇒ PARSE（R34 DA n4／n4b → bypass-strict-container-runner-clean、-windows-runner-clean）",
     '        if STRICT and eff_shell is None and job and (job["container"] or job["windows"]):', '        if False:', "lint"),
    ('lint: 靠管線過濾的 step 不得轉到 stderr 或開 xtrace（R34 security S-2／DA G-B → bypass-stderr-redirect-*、bypass-xtrace-set-x）',
     '        elif not declared and an["fd"]:',
     '        elif False:', "lint"),
    # `set` 前綴的 `-v`／`-x` 限制不設靶：頂層的 `set -v`／`-x` 先被 fd 流向規則擋下（`elif` 鏈裡它排在群組規則前面），
    # 放寬前綴正規式對判定觀察不到——那道限制是縱深防禦。
    ('lint: --strict：裸 `set` 不是前綴（#59／#60 → bypass-strict-group-bare-set-prefix）',
     '    if toks[:1] != ["set"] or len(toks) < 2:',
     '    if toks[:1] != ["set"]:', "lint"),
    ("lint: 引號開到 run 區塊結尾 ⇒ fail-closed（R35 E 組語料 → bypass-quote-open-at-block-end）",
     "    if quote is not None:              # `and not unparsed` 只決定訊息寫哪個原因、判定都是 PARSE（opsweep 報存活，刪掉）；\n", "    if False:\n", "lint"),
    ('lint: `${…}` 雙引號內的反斜線是逃脫（R34 requirements F2 → bypass-param-expansion-dq-escaped-quote）',
     '        if line[k] == "\\\\":\n            k += 2; continue\n        if line.startswith("$[", k):',
     '        if line.startswith("$[", k):', "lint"),
    ("lint: 解碼後的引號純量按換行切行（R35 → bypass-quoted-scalar-newline-comment）",
     '        run_lines = inline.split("\\n") + [raw[k] for k in range(r + 1, s["end"] + 1)', '        run_lines = [inline] + [raw[k] for k in range(r + 1, s["end"] + 1)', "lint"),
    ("lint: 切出來的行不 dedent（R35 → bypass-quoted-scalar-indented-lines-no-dedent）",
     '            if "\\n" in inline:\n                explicit_pad = 0', '            if False:\n                explicit_pad = 0', "lint"),
]

# ── #30 verify R1：列舉器 test/shellcheck-all.sh ─────────────────────────────────────────────
# R1 的 owner 報告實測：列舉來源改成只列 `*.sh`、刪掉空列舉護欄、讓自我路徑變空——三個突變體 selftest 全綠，
# 而 CHANGELOG／檔頭／成功訊息都宣稱它驗了這些。每個靶對應報告的一列（row 編號寫在名稱裡）。
MUTATIONS += [
    ("shellcheck-all: 來源只列 *.sh（row 1(a)：extensionless bin/ 消失）",
     'git) (cd "$root" && git ls-files -z) > "$paths"', 'git) (cd "$root" && git ls-files -z -- "*.sh") > "$paths"', "shellcheck-all"),
    ("shellcheck-all: 空列舉護欄（row 1(b)）",
     '  if [ "${#files[@]}" -eq 0 ]; then', '  if false; then', "shellcheck-all"),
    ("shellcheck-all: 單一規則零命中護欄",
     '  if [ "$n_ext" -eq 0 ] || [ "$n_sb" -eq 0 ]; then', '  if false; then', "shellcheck-all"),
    ("shellcheck-all: plan 給出空的自我路徑（row 1(c)）",
     'PLAN_SELF="${prefix}${SELF_NAME}"', 'PLAN_SELF=""', "shellcheck-all"),
    ("shellcheck-all: 自我路徑為空不得略過護欄（row 1(c)）",
     '    if [ -z "$must" ]; then', '    if false; then', "shellcheck-all"),
    ("shellcheck-all: dispatch 把自我路徑接進 run_check（row 1(c)）",
     'run_check "$PLAN_ROOT" "$PLAN_SRC" "$lang" "$action" "$PLAN_SELF"', 'run_check "$PLAN_ROOT" "$PLAN_SRC" "$lang" "$action" ""', "shellcheck-all"),
    ("shellcheck-all: env 的 NAME=VALUE 指派（row 2）",
     '      *=*) if [ "$i" -gt 0 ]; then opts=0; i=$((i + 1)); continue; fi ;;', '      *=*) ;;', "shellcheck-all"),
    ("shellcheck-all: env 短選項吃參數 -u／-C（row 2）",
     'u | C | a | P | L | U) [ $((j + 1)) -lt "${#t}" ] || take=1; break ;;', 'u | C | a | P | L | U) break ;;', "shellcheck-all"),
    ("shellcheck-all: env 長選項吃參數 --unset／--chdir（row 2）",
     '--unset | --chdir | --argv0) i=$((i + 2)); continue ;;', '--unset | --chdir | --argv0) i=$((i + 1)); continue ;;', "shellcheck-all"),
    ("shellcheck-all: env -S 黏寫（row 2）",
     '              S) rest="${t:j+1}"; break ;;', '              S) break ;;', "shellcheck-all"),
    ("shellcheck-all: ksh 是 shell（row 2）",
     '            sh | bash | dash | ksh)\n', '            sh | bash | dash)\n', "shellcheck-all"),
    ("shellcheck-all: sh／python 兩用檔算 python（#110 的 pai-artifact-fingerprint）",
     """              case "$second" in "''''exec python"*) KIND=py:shebang ;; *) KIND=sh:shebang ;; esac ;;""",
     '              KIND=sh:shebang ;;', "shellcheck-all"),
    ("shellcheck-all: 來源指令失敗必紅（row 3）",
     '  if [ "$rc" -ne 0 ]; then\n    echo "shellcheck-all: 列舉來源失敗（${src}', '  if false; then\n    echo "shellcheck-all: 列舉來源失敗（${src}', "shellcheck-all"),
    ("shellcheck-all: 自測清掉呼叫者的 GIT_*（row 4）",
     '    [ -z "$v" ] || unset "$v"', '    :', "shellcheck-all"),
    ("shellcheck-all: python 的 py_compile 非零傳出（row 5）",
     '-m py_compile "${files[@]/#/./}") || rc=$?', '-m py_compile "${files[@]/#/./}") || true', "shellcheck-all"),
    ("shellcheck-all: py_compile 不在工作樹留 __pycache__（row 5）",
     ' -X pycache_prefix="${WORK}/pycache" -m py_compile', ' -m py_compile', "shellcheck-all"),
    ("shellcheck-all: python shebang 分類（row 5）",
     '            python | python[0-9] | python[0-9].[0-9]*) KIND=py:shebang ;;', '', "shellcheck-all"),
    ("shellcheck-all: symlink 排除（row 6）",
     '  if [ -L "$f" ]; then KIND=skip:symlink', '  if false; then KIND=skip:symlink', "shellcheck-all"),
    ("shellcheck-all: *.bats 排除（row 6）",
     '      *.bats) KIND=skip:bats ;;\n', '', "shellcheck-all"),
    ("shellcheck-all: fixture 排除只限 test|tests|eval/fixtures（row 6：放寬回任意 fixtures/）",
     '    */test/fixtures/* | */tests/fixtures/* | */eval/fixtures/*) return 0 ;;', '    */fixtures/*) return 0 ;;', "shellcheck-all"),
    ("shellcheck-all: fixture 排除本身（row 6）",
     'if in_fixture_dir "$f"; then KIND=skip:fixture; fi', ':', "shellcheck-all"),
    ("shellcheck-all: vendored 副本退回 find（row 7）",
     '    0) PLAN_ROOT="$top"; PLAN_SRC="git"', '    0 | 1) PLAN_ROOT="$top"; PLAN_SRC="git"', "shellcheck-all"),
    ("shellcheck-all: shellcheck 的非零傳出",
     'shellcheck -- "${files[@]/#/./}") || rc=$?', 'shellcheck -- "${files[@]/#/./}") || true', "shellcheck-all"),
    # ── #30 verify R2 ──
    ("shellcheck-all: --python 真的切到 python（R2 row 2(a)）",
     '      --python) lang=py ;;', '      --python) lang=sh ;;', "shellcheck-all"),
    ("shellcheck-all: 排除清單被收集並印出（R2 row 2(b)）",
     '      skip:*) skipped+=("$r") ;;', '      skip:*) ;;', "shellcheck-all"),
    # root 構造不出讀不到的檔：selftest 以 root 跑時這個靶**會存活**（子案例被略過、stderr 明說）；非 root 才量得到。
    ("shellcheck-all: skip:unreadable（R2 row 2(b)；非 root 才殺得掉）",
     '        if [ ! -r "$f" ]; then', '        if false; then', "shellcheck-all"),
    ("shellcheck-all: ls-files --error-unmatch 只有 rc=1 才退回 find（R2 row 3）",
     '    1) echo "shellcheck-all: ${SELF_NAME} 不被外層', '    1 | 128) echo "shellcheck-all: ${SELF_NAME} 不被外層', "shellcheck-all"),
    ("shellcheck-all: rev-parse 只有探索失敗才退回 find（R2 row 3）",
     """    if [ "$rc" -eq 128 ] && grep -q '^fatal: not a git repository (or any ' "$err"; then""",
     '    if [ "$rc" -eq 128 ]; then', "shellcheck-all"),
    ("shellcheck-all: shebang 含引號／跳脫／$ → error（R2 row 4）",
     'INTERP_ERR=1; return 0 ;; esac', ':; esac', "shellcheck-all"),
    ("shellcheck-all: env 不認得的短選項 → error（R2 row 4）",
     '              *) INTERP_ERR=1; return 0 ;;      # 不認得的選項', '              *) j=$((j + 1)) ;;      # 不認得的選項', "shellcheck-all"),
    ("shellcheck-all: BSD env -L／-U 吃參數（R2 row 4）",
     '              u | C | a | P | L | U) [', '              u | C | a | P) [', "shellcheck-all"),
    ("shellcheck-all: error:shebang 使 run_check 紅（R2 row 4）",
     '  if [ "${#errors[@]}" -gt 0 ]; then', '  if false; then', "shellcheck-all"),
    ("shellcheck-all: py_compile 以 -I 隔離 cwd（R2 row 7）",
     '(cd "$root" && python3 -I -X', '(cd "$root" && python3 -X', "shellcheck-all"),
]

# ── #42：層 ① 的 bump 閘門（`check_builtin_bumped`／`_profiles_at`）與它依賴的 `pai-list-profiles --json` ──
# 每一條括號裡寫「關掉它，哪條測試翻色」；每一條都在本輪單獨套用、看過它翻色（見 CHANGELOG #42 段）。
MUTATIONS += [
    ("層 ①：版本沒有增加（→ test_builtin_lens_change_without_main_bump_is_error_and_with_bump_passes）",
     "    elif tn <= tp:                               # 層 ①", "    elif False:                               # 層 ①"),
    ("層 ①：求值後相同就不要求 bump——換成永遠相同（→ …_without_main_bump…）",
     "    if new_text == old_text:", "    if True:"),
    ("層 ①：兩側各從自己的 ref 取 harness（換成 HEAD＝兩側永遠相同 → …_without_main_bump…）",
     'blob = subprocess.run(["git", "show", f"{ref}:{HARNESS_REL}"],',
     'blob = subprocess.run(["git", "show", f"HEAD:{HARNESS_REL}"],'),
    ("層 ①：PAI_HARNESS=- 顯式傳入（拿掉＝lister 兩側都求值工作目錄那份 → …_without_main_bump…）",
     'env={**os.environ, "PAI_HARNESS": "-"})', "env={**os.environ})"),
    ("層 ①：讀不到某側的 harness（→ test_builtin_gate_fails_loud_when_harness_missing_at_base）",
     '    if blob.returncode != 0:\n        errs.append(f"::error::{label} 上讀不到',
     '    if False:\n        errs.append(f"::error::{label} 上讀不到'),
    ("層 ①：求值失敗（→ test_builtin_gate_fails_loud_when_base_profiles_cannot_be_evaluated）",
     '    if r.returncode != 0:\n        errs.append(f"::error::無法求值 {label}',
     '    if False:\n        errs.append(f"::error::無法求值 {label}'),
    ("層 ①：lister 輸出不是非空物件（→ test_builtin_gate_fails_loud_when_evaluation_yields_no_profiles）",
     "    if not isinstance(obj, dict) or not obj:", "    if False:"),
    ("層 ①：lister 不存在／在 repo 外（→ test_builtin_gate_names_the_lister_when_it_cannot_run）",
     "    if not lister.is_file() or not _inside(lister.resolve(), repo.resolve()):", "    if False:"),
    ("層 ①：base 上沒有主 plugin.json（→ test_builtin_gate_fails_loud_when_main_manifest_missing_at_base）",
     "    if cur.returncode != 0 or prv.returncode != 0:", "    if False:"),
    ("層 ①：未 commit warning（→ test_builtin_gate_reads_committed_history_and_surfaces_uncommitted_edits）",
     "    if wip.returncode == 0 and wip.stdout.strip():", "    if False:"),
    ("層 ①：差異摘要經 wc() 進 annotation（→ taint 網 test_external_strings_in_annotations_are_always_wrapped）",
     "::層 ① 的 PROFILES 改了（{wc(delta, 400)}）", "::層 ① 的 PROFILES 改了（{delta}）"),
    ("resolve_cmp_base 例外要點名兩道 bump 閘門（→ test_resolve_cmp_base_crash_names_both_bump_gates）",
     "    if cmp_base is crashed:", "    if False:"),
    ("lister：--json 的物件 key 排序（→ bats「--json 是標準形」）",
     "for (const k of Object.keys(v).sort()) {", "for (const k of Object.keys(v)) {", "lister"),
    ("lister：--json 遇到函式要 fail-loud 而不是丟掉（→ bats「遇到 JSON 表達不了的值」）",
     "    throw new Error('PROFILES 含無法標準化的值（' + typeof v + '）：' + at)", "    return null", "lister"),
    ("lister：PAI_HARNESS=- 讀 stdin（→ bats「從 stdin 讀」）",
     'if [ "$harness" = "-" ]; then', 'if false; then', "lister"),
    ("lister：未知參數是用法錯（→ bats「未知參數是用法錯」）",
     '- 表示 stdin）" >&2; exit 2 ;;', '- 表示 stdin）" >&2 ;;', "lister"),
]

# ── #42 verify R1 的 in-scope 修正：每一條都在本輪單獨套用、看過括號裡那條測試翻紅 ──
MUTATIONS += [
    ("lister：輸出容器是 null-prototype（{} 會讓 own key __proto__ 被原型 setter 吃掉 → bats「保留名為 __proto__ 的 own key」）",
     "const o = Object.create(null)", "const o = {}", "lister"),
    ("lister：非有限數值 fail-loud（→ bats「非有限數值」）",
     "if (!Number.isFinite(v)) throw", "if (false) throw", "lister"),
    ("lister：只收 plain／null-prototype 物件（放寬成任何 object → bats「Map 或 class instance」）",
     "if (proto === Object.prototype || proto === null) {", "if (typeof v === 'object') {", "lister"),
    ("lister：null-prototype 輸入與 plain object 同形（→ bats「undefined 視同不存在；null-prototype」）",
     "proto === Object.prototype || proto === null", "proto === Object.prototype", "lister"),
    ("lister：值為 undefined 的屬性視同不存在（→ bats「undefined 視同不存在」）",
     "if (v[k] !== undefined) o[k] =", "o[k] =", "lister"),
    ("層 ①：判定比標準形文字，不比 Python 值（→ test_builtin_gate_compares_canonical_text_not_python_values）",
     "    if new_text == old_text:", "    if new == old:"),
    ("層 ①：差異摘要以 JSON 序列化判等（false≠0 → test_builtin_gate_compares_canonical_text_not_python_values）",
     "    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)", "    return a == b"),
    ("層 ①：base 側求值失敗點出「契約變更拆兩步」（→ test_lister_harness_contract_change_is_red_even_with_bump_and_says_split_it）",
     'if label == "base" else "")', 'if False else "")'),
    ("層 ①：git status 也看 lister（→ test_builtin_gate_warns_that_an_uncommitted_lister_is_what_evaluates）",
     "HARNESS_REL, MAIN_PJ_REL, LISTER_REL],", "HARNESS_REL, MAIN_PJ_REL],"),
    ("層 ①：未 commit 的 lister 有自己的 warning（→ …_uncommitted_lister_is_what_evaluates）",
     "        if len(committed_only) != len(paths):", "        if False:"),
    ("層 ①：「只涵蓋已 commit」不含 lister（那句對 lister 是反話 → …_uncommitted_lister_is_what_evaluates）",
     "committed_only = [x for x in paths if x != LISTER_REL]", "committed_only = paths"),
    ("pull_request 的比較基準是 merge-base 不是 base 本身（→ …_without_main_bump… 的分岔 pull_request subTest、"
     "test_event_semantics_differ_between_push_and_default）",
     "        cmp_base = mb.stdout.strip()\n", "        cmp_base = base\n"),
]

# ── #33 verify R71 第 1 列：pack 的測試不寫進呼叫者的 repo（兩個都 → test_fixture_ignores_the_callers_git_environment）──
MUTATIONS += [
    ("pack-tests: `git()` 沿用呼叫者的環境（GIT_DIR 把 init／config／commit 導到呼叫者的 repo）",
     "capture_output=True, text=True, env=git_env())", "capture_output=True, text=True)", "pack-tests"),
    ("pack-tests: `Fixture.run` 把呼叫者的環境交給 validate.py（GIT_DIR 讓它去問別人的 repo，找不到 base）",
     'env={**git_env(), "GITHUB_ACTIONS"', 'env={**os.environ, "GITHUB_ACTIONS"', "pack-tests"),
]

# ── R37（#33 verify R36 → R37）：lint 的新靶 ──────────────────────────────────────────────
# 來源：五個修法包各自建議的靶、合併時協調者寫的程式碼（含本輪修的 PIPED_RE 兩端、完整性審查缺陷 a／b／c／e）、完整性審查
# 逐 hunk 走 380e4a4..e50c303 的 lint diff 補的靶。每一條都在合併後的樹上看過殺得掉。**不登記的**（等價、死碼、寫不出會翻色的
# fixture）逐條列在下面——那是判斷，不是遺漏；哪天有人寫得出會翻色的 fixture，就把它加回來：
#   · 區塊結尾：雙引號裡的命令替換沒收 ⇒ fail-closed（R37）——等價：dq_ret 非空蘊含 csub>0 或 bt（構造證明：csub 降到 0 的那一步同時把 dq_ret 彈空），只換 PARSE 訊息
#   · `((` 的 cmd_pos 閘門拿掉（非命令位置的 `((` 也當算術）——等價：非命令位置的 `((` 在 bash 一律是語法錯誤（窮舉五種寫法實測，其中一種「`! ((1))`」經 bash -n 覆核其實仍是命令位置、不是有效反例，構造成立的是另外四種）
#   · cmd_pos：雙引號分支開命令替換時未設 True（合併 r37c×r37d，entry 側）——未找到會翻色的 fixture，也未證明等價
#   · 區塊結尾 elif 鏈順序：dq_ret 與 arith-family 對調——等價：dq_ret 蘊含 arith-family 條件，對調只換訊息
#   · selftest 正向門檻的條件改回 108（R37 合併 H2 → 門檻行本身）——量的是 selftest 門檻本身，不是 lint 的行為
#   · `]]` 收尾後不收回 cmd_pos（單獨）——等價：`[[` 開啟時已設 cmd_pos=False，條件式內的字元不會改回 True
#   · `[[` 開啟與 `]]` 收尾都不收回 cmd_pos（R37 → bypass-r37t8-cond-then-cond-word）——要同時改兩處，靶格式表達不了；fixture bypass-r37t8-cond-then-cond-word 已採用
#   · `((` 分支的 `paren_claimed = True` 拿掉——死碼：同一行緊接 continue，paren_claimed 在迴圈開頭歸零
#   · 反引號分支的 `cmd_pos = not bt` 拿掉——由本輪缺陷 a 的修法讓它變成活碼，改用協調者重寫的同一個靶
#   · `_hidden_subs` 的 `_COVERED` 去重拿掉——等價（對判定）：_COVERED 只防同一區段剖析兩次
#   · `_lex` 不再把 `((…))`／`[[…]]` 當不透明詞——錨點被缺陷 e 的修法改寫，改用協調者重寫的同一個靶
#   · `_touches_fd2` 不認 `2>…`／`&>…`（R37，R36 第 3 列）——提案 fixture 的 bash 行為不支持 EXPECT，未採用
#   · `_touches_fd2` 不認 `>&word`（R37）——提案 fixture 的 bash 行為不支持 EXPECT，未採用
#   · `_rule_lines` 不依 CONT_RE 接行——等價：_Sh 在 |、|&、&&、|| 之後都 skip_nl()
#   · `_bash_template` 的 `-o` 名稱白名單拿掉——找不到會外流的輸入（白名單外 13 個 -o 名稱逐一實跑）
#   · `_bash_template` 的 `--verbose` 記成 trace 拿掉——等價：拿掉後落到同一個 reject、同一句訊息
#   · `CMD_POS_CHARS` 拿掉 `!{`——死碼：`!{` 在迴圈底部先被 `if ch in "!{"` 攔下
#   · `_cmdsub_end_case` 收尾時 `None if cases` 拿掉——走不到的分支（構造證明：case 開在某層時那一層的 `)` 走模式分支、不減深度）；不刪，避免重演 R36 第 5 列 (c)
#   · 續行重掃前不還原 arith_cmd（R37 缺陷 b）——等價：arith_cmd 每次進入 `((` 時重設，算術不能巢狀，續行重掃的那一段不會因為沒還原而改變判定；還原保留，只為與其他狀態一致
MUTATIONS += [
    ('dup 規則',
     '            return "`%s` 複製 fd（stdout 可能被帶到 stderr 或另存的 fd）" % shown',
     '            return None', "lint"),
    ('搬移 fd `>&2-`',
     '        if tl is not None and re.fullmatch(r"[0-9]+-", tl):',
     '        if False:', "lint"),
    ('2>&1／>&1 放行',
     '            if op == ">&" and tl == "1" and pre in ("", "1", "2"):',
     '            if False:', "lint"),
    ('/dev、/proc 目標',
     '    if {"dev", "proc"} & set(posixpath.normpath(sk).split("/")):',
     '    if False:', "lint"),
    ('/proc 那一半',
     '    if {"dev", "proc"} & set(posixpath.normpath(sk).split("/")):',
     '    if {"dev"} & set(posixpath.normpath(sk).split("/")):', "lint"),
    ('萬用字元目標',
     '    if t["glob"]:',
     '    if False:', "lint"),
    ('SAFE 白名單',
     '_SAFE_TARGETS = frozenset(("/dev/null", "/dev/stdout", "/dev/fd/1", "/proc/self/fd/1"))',
     '_SAFE_TARGETS = frozenset()', "lint"),
    ('群組豁免',
     '                out["groups"][segs[k]["gid"]] = True',
     '                pass', "lint"),
    ('豁免只給接管線的群組',
     '    fd = [why for why, stack, safe in out["hits"] if not (safe and any(out["groups"][g] for g in stack))]',
     '    fd = [why for why, stack, safe in out["hits"] if not (safe and stack)]', "lint"),
    ('set 的 x／v',
     '                elif on and ch in "xv":\n                    self.hit("`set %s` 開了 %s"',
     '                elif False:\n                    self.hit("`set %s` 開了 %s"', "lint"),
    ('set -o xtrace／verbose',
     '                    elif on and nm in _TRACE_OPTS:',
     '                    elif False:', "lint"),
    ('set 非字面參數',
     '                self.hit("`set` 的參數不是字面（`set -$X`、`set -{e,x}`…）——開了什麼看不出來", ctx)',
     '                pass', "lint"),
    ('shopt -so',
     '            elif "s" in flags and nm in _TRACE_OPTS:',
     '            elif False:', "lint"),
    ('子 shell 選項',
     '            if w["lit"] is not None and w["lit"].rsplit("/", 1)[-1] in _SHELL_NAMES:',
     '            if False:', "lint"),
    ('eval 字面詞',
     '        if name == "eval" and args and all(a["lit"] is not None for a in args):',
     '        if False:', "lint"),
    ('run 裡的 env 變數',
     '            if text.startswith((key + "=", key + "+=")) or (bare and text == key):',
     '            if False:', "lint"),
    ('env 規則',
     '        elif not declared and env_hit:',
     '        elif False:', "lint"),
    ('workflow env',
     '                wf_env = _env_names(l_, ind_)',
     '                wf_env = []', "lint"),
    ('job env',
     '                    job_env += _env_names(l2, i2)',
     '                    pass', "lint"),
    ('container env',
     '                    job_env += [n_ for l3, i3, k3 in _kids(l2, _end(l2, i2), i2) if k3 == "env" for n_ in _env_names(l3, i3)]',
     '                    pass', "lint"),
    ('step env',
     '            _env_names(s["keys"]["env"], s["kindent"]) if "env" in s["keys"] else [])',
     '            [])', "lint"),
    ('根層級 env flow',
     '            if _flow_value(l_) and ":" in yaml_split_comment(KEY_RE.match(norm[l_]).group(3) or "")[0]:',
     '            if False:', "lint"),
    ('雙引號裡的命令替換',
     '                    hs = _hidden_subs(S, p + 1, e, dq=True)',
     '                    hs = []', "lint"),
    ('${…} 裡的命令替換',
     '                hs = _hidden_subs(S, p + 2, min(e, n), dq=False)',
     '                hs = []', "lint"),
    ('挖空的詞首不是空白',
     '        if c in " \\t" and S[p] in " \\t\\0":',
     '        if c in " \\t":', "lint"),
    ('對齊：續行訊號',
     '            if s[j] == "\\\\" and j == len(s) - 1 and joined(tail) is not None:',
     '            if False:', "lint"),
    ('對齊：heredoc 分隔字詞',
     '            if c.startswith("<<", i) and s.startswith("<<", j):',
     '            if False:', "lint"),
    ('pipefail：關鍵字',
     '    if sh == "bash":\n        return {"pipefail": True, "trace": False}',
     '    if sh == "bash":\n        return {"pipefail": False, "trace": False}', "lint"),
    ('pipefail：樣板一律當有（R35 的洞）',
     '    return {"pipefail": pf, "trace": trace}',
     '    return {"pipefail": True, "trace": trace}', "lint"),
    ('pipefail：樣板的 -o pipefail',
     '                if nm == "pipefail":\n                    pf = on',
     '                if nm == "pipefail":\n                    pf = False', "lint"),
    ('case 模式的 |',
     '        if self.word(t, "case"):\n            return self.parse_case(ctx)',
     '        if False:\n            return self.parse_case(ctx)', "lint"),
    ('ro_text 去行尾註解',
     '                    ro_text = " ".join(_uncomment(l) for l in raw[l2:_end(l2, i2) + 1])',
     '                    ro_text = " ".join(raw[l2:_end(l2, i2) + 1])', "lint"),
    ('ro_text 不挖空引號',
     '                    ro_text = " ".join(_uncomment(l) for l in raw[l2:_end(l2, i2) + 1])',
     '                    ro_text = " ".join(yaml_split_comment(l)[0] for l in raw[l2:_end(l2, i2) + 1])', "lint"),
    ('_scalar 對原文解碼',
     '        body = _uncomment(KEY_RE.match(norm[l0]).group(3) or "")',
     '        body = yaml_split_comment(KEY_RE.match(norm[l0]).group(3) or "")[0]', "lint"),
    ('根層級 defaults.run flow',
     '                    if STRICT and _flow_value(l2):',
     '                    if False:', "lint"),
    ('樣板的 trace',
     '        if STRICT and eff_shell is not None and (tmpl is None or tmpl["trace"]):',
     '        if STRICT and eff_shell is not None and tmpl is None:', "lint"),
    ('dq 分支：`$(`／反引號同一行收得掉就整段吃掉（R36 第 6 列）',
     '                    if e is not None:\n                        code.append(" " * (e - i)); i = e; prev_sig = "x"; continue\n                    if line.startswith("$((", i):',
     '                    if False:\n                        code.append(" " * (e - i)); i = e; prev_sig = "x"; continue\n                    if line.startswith("$((", i):', "lint"),
    ('code 模式：從雙引號進來的命令替換收尾時回到雙引號（R37）',
     '            if dq_ret and ((ch == "`" and not bt) if dq_ret[-1] == 0 else (ch == ")" and csub + cpar < dq_ret[-1])):',
     '            if False:', "lint"),
    ('dq 分支：`$((` 收不掉 ⇒ fail-closed（R36 第 16 列）',
     '                    if line.startswith("$((", i):\n                        # 這句訊息會不會被使用者看到要看運氣',
     '                    if False:\n                        # 這句訊息會不會被使用者看到要看運氣', "lint"),
    ('dq 分支：舊式算術 `$[` fail-closed（R37 相鄰）',
     '                if line.startswith("$[", i):\n                    # 舊式算術',
     '                if False:\n                    # 舊式算術', "lint"),
    ('_param_end：`$[` fail-closed（R36 第 5 列 (c)）',
     '        if line.startswith("$[", j):                # 舊式算術',
     '        if False:                # 舊式算術', "lint"),
    ('_dq_end：`$[` fail-closed（R37）',
     '        if line.startswith("$[", k):\n            return None\n        if line.startswith("$(", k) or line[k] == "`":',
     '        if line.startswith("$(", k) or line[k] == "`":', "lint"),
    ("_cmdsub_end：詞首 `#`、`$'`、`$[` fail-closed（R36 第 7 列）",
     '            k += 2; prev = "x"; continue\n        if (c == "#" and at_word) or line.startswith("$\'", k) or line.startswith("$[", k):\n            return None\n',
     '            k += 2; prev = "x"; continue\n        if False:\n            return None\n', "lint"),
    ('_cmdsub_end：詞首 `#`（單一運算元）',
     '            k += 2; prev = "x"; continue\n        if (c == "#" and at_word) or line.startswith("$\'", k) or line.startswith("$[", k):\n            return None\n',
     '            k += 2; prev = "x"; continue\n        if line.startswith("$\'", k) or line.startswith("$[", k):\n            return None\n', "lint"),
    ("_cmdsub_end：`$'`（單一運算元）",
     '            k += 2; prev = "x"; continue\n        if (c == "#" and at_word) or line.startswith("$\'", k) or line.startswith("$[", k):\n            return None\n',
     '            k += 2; prev = "x"; continue\n        if (c == "#" and at_word) or line.startswith("$[", k):\n            return None\n', "lint"),
    ('_cmdsub_end：`$[`（單一運算元）',
     '            k += 2; prev = "x"; continue\n        if (c == "#" and at_word) or line.startswith("$\'", k) or line.startswith("$[", k):\n            return None\n',
     '            k += 2; prev = "x"; continue\n        if (c == "#" and at_word) or line.startswith("$\'", k):\n            return None\n', "lint"),
    ('_cmdsub_end：heredoc `<<` fail-closed（R36 第 7 列）',
     '            k += 3; prev = "<"; continue\n        if line.startswith("<<", k):\n            return None\n',
     '            k += 3; prev = "<"; continue\n', "lint"),
    ('_cmdsub_end：`<<<` 不是 heredoc',
     '        if line.startswith("<<<", k):\n            k += 3; prev = "<"; continue\n',
     '', "lint"),
    ('_cmdsub_end：詞首 `case` fail-closed（R36 第 7 列）',
     '        if at_word and line.startswith("case", k) and line[k + 4:k + 5] in ("", " ", "\\t"):\n            return None\n',
     '', "lint"),
    ('主掃描器 case 追蹤：模式 `)` 不減深度（R36 第 7 列）',
     '                cases[-1][1] = "cmd"                        # case 的模式括號：不減深度\n                paren_claimed = True                        # 模式括號不是裸括號（合併 r37c×r37d）\n            elif ch == ")" and cpar:',
     '                cases[-1][1] = "cmd"                        # case 的模式括號：不減深度\n                cpar, csub = (cpar - 1, csub) if cpar else (cpar, csub - 1)\n                paren_claimed = True                        # 模式括號不是裸括號（合併 r37c×r37d）\n            elif ch == ")" and cpar:', "lint"),
    ('主掃描器 case 追蹤：整段關掉（不偵測 case／esac）',
     '            if csub and (prev_sig is None or prev_sig in SHELL_WORD_BREAK):\n                kw = CASE_KW_RE.match(line, i)',
     '            if False:\n                kw = CASE_KW_RE.match(line, i)', "lint"),
    ('主掃描器 case 追蹤：不在命令起點或不是 `WORD in` ⇒ fail-closed',
     '                        if not (at_cmd and _case_head(line, i)):',
     '                        if False:', "lint"),
    ('主掃描器 case 追蹤：`_case_head` 運算元',
     '                        if not (at_cmd and _case_head(line, i)):',
     '                        if not (at_cmd):', "lint"),
    ('主掃描器 case 追蹤：`at_cmd` 運算元',
     '                        if not (at_cmd and _case_head(line, i)):',
     '                        if not (_case_head(line, i)):', "lint"),
    ('主掃描器 case 追蹤：`;;` 回到等模式',
     '                cases[-1][1] = "pat"                        # `;;`',
     '                pass                        # `;;`', "lint"),
    ('主掃描器 case 追蹤：子句命令裡同一層的單獨 `)` ⇒ fail-closed',
     '                if cases[-1][1] == "cmd":\n                    unparsed = "命令替換裡 case 子句',
     '                if False:\n                    unparsed = "命令替換裡 case 子句', "lint"),
    ('`_at_command`：模式 `)` 之後是命令起點',
     '    if s.endswith(")") and cases and cases[-1][0] == lvl and cases[-1][1] == "cmd":\n        return True\n',
     '', "lint"),
    ('_arith_end：深度 0 的單一 `)` fail-closed',
     '            elif line.startswith("))", k):\n                return k + 2\n            else:\n                return None\n',
     '            elif line.startswith("))", k):\n                return k + 2\n', "lint"),
    ('_arith_end：引號／反斜線 fail-closed',
     '        if c in "\\\\\'\\"`":\n            return None\n',
     '', "lint"),
    ("[守 codex 第 8 條不做] `_param_end` 的 `'` 當引號（→ bypass-param-expansion-dq-escaped-quote、-dq-nested-param-quote）",
     '        if c == \'"\':\n            e = _dq_end(line, j)',
     '        if False:', "lint"),
    ('_cmdsub_end：`$((` 交給 _arith_end（R36 第 16 列）',
     '    if line.startswith("$((", j):\n        return _arith_end(line, j)\n    k, n, depth = j + 2, len(line), 1\n    prev = "("                                          # 詞首判定用：`$(` 之後就是詞首\n',
     '    k, n, depth = j + 2, len(line), 1\n    prev = "("                                          # 詞首判定用：`$(` 之後就是詞首\n', "lint"),
    ('主掃描器 case 追蹤：`esac` 只在命令起點或模式位置收尾',
     '(cases[-1][1] == "pat" or at_cmd):\n                        cases.pop()',
     '(True):\n                        cases.pop()', "lint"),
    ('主掃描器 case 追蹤：前導 `(` 不計深度',
     '                if not (cases and cases[-1][0] == csub + cpar and cases[-1][1] == "pat"):\n                    cpar += 1',
     '                if True:\n                    cpar += 1', "lint"),
    ('_cmdsub_end：雙引號字串走 _dq_end（巢狀命令替換）',
     '            e = (_dq_end(line, k) if c == \'"\' else _backtick_end(line, k) if c == "`"\n                 else _param_end(line, k) if line[k + 1] == "{" else _arith_end(line, k))',
     '            e = (line.find(\'"\', k + 1) + 1 or None if c == \'"\' else _backtick_end(line, k) if c == "`"\n                 else _param_end(line, k) if line[k + 1] == "{" else _arith_end(line, k))', "lint"),
    ('`PIPED_RE` 左邊界退回 `[^|\\s]`（R37，R36 第 15 列 → bypass-r37d-semi-pipe、-andand-cont-pipe）',
     '[^|\\s;&(]\\s*\\|(?!\\|)',
     '[^|\\s]\\s*\\|(?!\\|)', "lint"),
    ('`CONT_RE` 拿掉 `|&`（R37，R36 第 21 列 → good-r37d-pipe-amp-cont、-chained）',
     'CONT_RE = re.compile(r"(\\|\\|?|\\|&|&&)\\s*$")',
     'CONT_RE = re.compile(r"(\\|\\|?|&&)\\s*$")', "lint"),
    ('`[[` 的判定退回「前一字元是詞界」而非 cmd_pos（R37，R36 第 5(a) 列 → bypass-r37d-cond-arg-position、-cond-second-arg）',
     'if (line.startswith("[[", i) and line[i + 2:i + 3] in (" ", "\\t", "")\n                    and cmd_pos):',
     'if (line.startswith("[[", i) and line[i + 2:i + 3] in (" ", "\\t", "")\n                    and prev_sig in SHELL_WORD_BREAK):', "lint"),
    ('算術裡未配對的單獨 `)` 不再 fail-closed（R37，R36 第 5(a) 列 → bypass-r37d-dparen-nested-subshell）',
     '                        unparsed = "`((…))` 裡出現未配對的單獨 `)`——可能是巢狀 subshell `((cmd) )` 不是算術，本 lint 不猜"\n                        break\n',
     '                        pass\n', "lint"),
    ('區塊結尾的未收尾構造檢查整支拿掉（R37，R36 第 15 列 → bypass-r37d-unterm-*）',
     'elif arith or brk or cond or csub or bt or bare_par:',
     'elif False:', "lint"),
    ('`EXTGLOB_RE` 恆假（R37，R36 第 17 列 → bypass-r37d-extglob-pattern、-multi-opt）',
     'EXTGLOB_RE = re.compile(r"\\bshopt\\s+-[A-Za-z]*s[A-Za-z]*\\s+(?:\\S+\\s+)*extglob\\b")',
     'EXTGLOB_RE = re.compile(r"(?!)")', "lint"),
    ('分隔字收集迴圈不配對 `${`／`$[`（R37，R36 第 14 列 → bypass-r37d-delim-*）',
     'if line.startswith("${", j) or line.startswith("$[", j):',
     'if False:', "lint"),
    ('多行引號 run 純量的守衛拿掉（R37，R36 第 21 列 → bypass-r37d-multiline-dq-run、-sq-run）',
     'if inline[:1] in ("\'", \'"\') and any(\n                    kind[k] == "SCALAR" and owner[k] == r for k in range(r + 1, s["end"] + 1)):',
     'if False:', "lint"),
    ('`_ansic_decode` 八進位 ≥0x80 不再 fail-closed（R37，R36 第 5(b) 列 → bypass-r37e-ansic-octal-nonascii）',
     'v = int(m, 8) & 0xFF\n            if v == 0 or v >= 0x80:\n                return None\n            out.append(chr(v)); i += 1 + len(m); continue',
     'v = int(m, 8) & 0xFF\n            if v == 0:\n                return None\n            out.append(chr(v)); i += 1 + len(m); continue', "lint"),
    ('`_ansic_decode` 的 NUL 不再 fail-closed（R37，R36 第 21 列 → bypass-r37e-ansic-nul）',
     'v = int(m, 8) & 0xFF\n            if v == 0 or v >= 0x80:\n                return None\n            out.append(chr(v)); i += 1 + len(m); continue',
     'v = int(m, 8) & 0xFF\n            if v >= 0x80:\n                return None\n            out.append(chr(v)); i += 1 + len(m); continue', "lint"),
    ('`dedent_block` 的空行判斷改回 `strip()`（R37，R36 第 10 列 → bypass-r37e-dedent-tab-first-line）',
     'body = [l for l in lines[1:] if l.strip(" ")]',
     'body = [l for l in lines[1:] if l.strip()]', "lint"),
    ('`fold_block` 接行時改回 `l.strip()`（R37，R36 第 11 列 → bypass-r37e-fold-trailing-space-terminator）',
     'out[acc] = out[acc] + " " + l',
     'out[acc] = out[acc] + " " + l.strip()', "lint"),
    ('cmd_pos：主引號開啟分支未收回 False（R37 合併時發現 → bypass-r37m-quoted-command-word-cond）',
     '                quote = ch; code.append(ch); i += 1; prev_sig = ch; cmd_pos = False; continue  # 吃掉的是一個詞（的一部分），不是運算子：之後不在命令位置（R37 合併時發現，見 bypass-r37m-*）',
     '                quote = ch; code.append(ch); i += 1; prev_sig = ch; continue  # 吃掉的是一個詞（的一部分），不是運算子：之後不在命令位置（R37 合併時發現，見 bypass-r37m-*）', "lint"),
    ("cmd_pos：ANSI-C `$'…'` 詞整段消費未收回 False（R37 合併時發現 → bypass-r37m-ansic-word-before-cond）",
     '                code.append(" " * (j + 1 - i)); i = j + 1; prev_sig = "x"; cmd_pos = False; continue  # 吃掉的是一個詞（的一部分），不是運算子：之後不在命令位置（R37 合併時發現，見 bypass-r37m-*）',
     '                code.append(" " * (j + 1 - i)); i = j + 1; prev_sig = "x"; continue  # 吃掉的是一個詞（的一部分），不是運算子：之後不在命令位置（R37 合併時發現，見 bypass-r37m-*）', "lint"),
    ('cmd_pos：`${…}` 詞整段消費未收回 False（R37 合併時發現 → bypass-r37m-param-word-before-cond）',
     '                code.append(" " * (e - i)); i = e; prev_sig = "x"; cmd_pos = False; continue  # 吃掉的是一個詞（的一部分），不是運算子：之後不在命令位置（R37 合併時發現，見 bypass-r37m-*）',
     '                code.append(" " * (e - i)); i = e; prev_sig = "x"; continue  # 吃掉的是一個詞（的一部分），不是運算子：之後不在命令位置（R37 合併時發現，見 bypass-r37m-*）', "lint"),
    ('cmd_pos：跳脫字元分支未收回 False（R37 合併時發現 → bypass-r37m-escaped-word-before-cond）',
     '                    code.append("  "); i += 2\n                    prev_sig = "x"          # 被逃脫的字元一律當成「非空白」——`a\\ #` 的 `#` 不起註解\n                    cmd_pos = False          # 被逃脫的字元是詞的一部分：之後不在命令位置（R37 合併時發現，見 bypass-r37m-*）\n                    continue',
     '                    code.append("  "); i += 2\n                    prev_sig = "x"          # 被逃脫的字元一律當成「非空白」——`a\\ #` 的 `#` 不起註解\n                    continue', "lint"),
    ('cmd_pos：dq_ret 收尾回雙引號未收回 False（合併 r37c×r37d → bypass-r37m-cond-after-dq-cmdsub-close）',
     '                dq_ret.pop(); quote = \'"\'; dq_back = True\n                cmd_pos = False          # 回到雙引號＝回到同一個詞的中間，不是命令位置（合併 r37c×r37d）\n                code.append(ch); i += 1; prev_sig = ch; continue',
     '                dq_ret.pop(); quote = \'"\'; dq_back = True\n                code.append(ch); i += 1; prev_sig = ch; continue', 'lint'),
    ('cmd_pos：迴圈底 `!`／`{` 只在獨立詞才是保留字（R37 合併時發現 → bypass-r37m-bang/brace-argument-before-cond）',
     '                cmd_pos = cmd_pos and line[i:i + 1] in ("", " ", "\\t")',
     '                cmd_pos = True', "lint"),
    ('_hidden_subs 呼叫點失去 case-aware（合併 r37b×r37c → good-r37c-dq-cmdsub-case-sameline）',
     '            e = _backtick_end(S, k) if c == "`" else _cmdsub_end_case(S, k) if dq else _cmdsub_end(S, k)   # 雙引號裡認得 case（合併 r37b×r37c）',
     '            e = _backtick_end(S, k) if c == "`" else _cmdsub_end(S, k)   # 雙引號裡認得 case（合併 r37b×r37c）', "lint"),     # #84 重新對位（process substitution 併進來）
    ('_word：掃描器把雙引號切成 code 時的識別分支關掉（R37 合併 r37b×r37c → good-r37c-dq-cmdsub-multiline-case）',
     '            if c == \'"\' and C[p + 1:e].strip():',
     '            if False:', "lint"),
    ('nest()/bt_at：反引號註解止於收尾反引號的「最內層」條件關掉（R37 合併時協調者發現 → bypass-r37m-backtick-cmdsub-comment）',
     '                if bt and nest() == bt_at:',
     '                if bt:', "lint"),
    ('shell_scan 雙引號分支的呼叫點失去 case-aware（合併 r37b×r37c → bypass-r37t8-dq-cmdsub-case-inner-pipe、-dq-cmdsub-case-second-clause-pipe）',
     '                    e = _backtick_end(line, i) if ch == "`" else _cmdsub_end_case(line, i)   # 雙引號裡：認得 case（合併 r37b×r37c）',
     '                    e = _backtick_end(line, i) if ch == "`" else _cmdsub_end(line, i)   # 雙引號裡：認得 case（合併 r37b×r37c）', "lint"),
    ('_cmdsub_end_case 自身的 case 模式括號深度追蹤關掉（合併 r37b×r37c → bypass-r37t8-dq-cmdsub-case-inner-pipe、-dq-cmdsub-case-second-clause-pipe）',
     '        elif c == ")":\n            if cases and cases[-1][0] == depth:\n                if cases[-1][1] == "cmd":\n                    return None                         # 子句命令之後同一層的單獨 `)`：bash 語法錯誤\n                cases[-1][1] = "cmd"                    # 模式括號：不減深度\n            else:\n                depth -= 1\n                if not depth:\n                    return None if cases else k + 1',
     '        elif c == ")":\n            if False:\n                if cases[-1][1] == "cmd":\n                    return None                         # 子句命令之後同一層的單獨 `)`：bash 語法錯誤\n                cases[-1][1] = "cmd"                    # 模式括號：不減深度\n            else:\n                depth -= 1\n                if not depth:\n                    return None if cases else k + 1', "lint"),
    ('`_ansic_decode` 的 \\x／\\u／\\U 門檻整段拿掉（R37 → bypass-r37e-ansic-hex-nonascii 等四張）',
     '                v = int(m.group(), 16)\n                if v == 0 or v >= 0x80:\n                    return None\n',
     '                v = int(m.group(), 16)\n', "lint"),
    ('`_ansic_decode` 十六進位門檻的 ≥0x80 那一半（R37 → bypass-r37e-ansic-hex-nonascii 等四張）',
     '                v = int(m.group(), 16)\n                if v == 0 or v >= 0x80:\n',
     '                v = int(m.group(), 16)\n                if v == 0:\n', "lint"),
    ('`_arith_end` 的 `(` 不計深度（R37，R36 第 16 列 → good-r37c-dq-arith-nested-shift）',
     '        if c == "(":\n            depth += 1\n        elif c == ")":\n            if depth:\n                depth -= 1\n            elif line.startswith("))", k):',
     '        if False:\n            depth += 1\n        elif c == ")":\n            if depth:\n                depth -= 1\n            elif line.startswith("))", k):', "lint"),
    ('`_dq_end` 不配對巢狀 `$(`／反引號（R37 → bypass-param-expansion-dq-backtick-quote、-dq-cmdsubst-quote）',
     '        if line.startswith("$(", k) or line[k] == "`":\n            e = _cmdsub_end(line, k) if line[k] == "$" else _backtick_end(line, k)\n',
     '        if False:\n            e = _cmdsub_end(line, k) if line[k] == "$" else _backtick_end(line, k)\n', "lint"),
    ('`_dq_end` 不配對巢狀 `${`（R37 → bypass-param-expansion-dq-nested-param-quote）',
     '        if line.startswith("${", k):\n            e = _param_end(line, k)\n            if e is None:\n                return None\n            k = e; continue\n        k += 1\n    return k + 1 if k < n else None',
     '        k += 1\n    return k + 1 if k < n else None', "lint"),
    ('`_cmdsub_end` 的巢狀雙引號／反引號／`${`／`$((` 配對整段關掉（R37，R36 第 7 列 → bypass-param-expansion-cmdsubst-unterminated-dq、bypass-r37c-param-cmdsub-nested-dq-cmdsub）',
     '        if c == \'"\' or c == "`" or line.startswith("${", k) or line.startswith("$((", k):\n            e = (_dq_end(line, k)',
     '        if False:\n            e = (_dq_end(line, k)', "lint"),
    ('每個實體行開頭不再重設 cmd_pos（R37，R36 第 5(a) 列 → bypass-cond-bracket-without-space、bypass-pipe-inside-cond-regex、bypass-r37d-dparen-unpaired-plain）',
     '        cmd_pos = True\n        after_compound = False',
     '        after_compound = False', "lint"),
    ('保留字 then／do／else／elif／if／while／until 不再保持命令位置（R37 → bypass-cond-bracket-without-space、bypass-pipe-inside-cond-regex）',
     '            if (cmd_pos and ch.isalpha() and (prev_sig is None or prev_sig in SHELL_WORD_BREAK)):',
     '            if False:', "lint"),
    ('命令替換裡的 `(` 不再由 cpar／case 認領、改算裸括號（合併 r37c×r37d → good-cmdsubst-parens-then-heredoc、good-r37c-cmdsub-case-leading-paren）',
     '                paren_claimed = True                        # 在命令替換裡：由 cpar／case 追蹤負責，不是裸括號（合併 r37c×r37d）\n',
     '', "lint"),
    ('裸 `(` 不再計深度（R37，R36 第 15 列 → bypass-r37d-unterm-subshell）',
     '            if ch == "(" and not paren_claimed:\n                bare_par += 1\n',
     '            if False:\n                bare_par += 1\n', "lint"),
    ('裸 `)` 不再減深度（R37，R36 第 15 列 → good-plain-subshell-then-heredoc 等 12 張）',
     '            elif ch == ")" and not paren_claimed and bare_par:\n                bare_par -= 1\n',
     '            elif False:\n                bare_par -= 1\n', "lint"),
    ('`CMD_POS_CHARS` 之後不再設命令位置（R37 → bypass-r37d-unterm-cond）',
     '            elif ch in CMD_POS_CHARS:\n                cmd_pos = True\n',
     '            elif False:\n                cmd_pos = True\n', "lint"),
    ('其他非空白字元之後不再收回命令位置（R37 → bypass-r37m-bang-argument-before-cond、-brace-argument-before-cond）',
     '            elif not ch.isspace():\n                cmd_pos = False\n',
     '            elif False:\n                cmd_pos = False\n', "lint"),
    ("`_word` 不再把挖空的 `$'…'` 解成字面（R37 → bypass-r37b-fd-ansic-dev-stderr）",
     '                if dec is not None:\n                    lit.append(dec)',
     '                if False:\n                    lit.append(dec)', "lint"),
    ('`_word` 不再剖析未引號的 `$(…)` 內容（R37 → bypass-r37m-multiline-dq-cmdsub-fd-inside）',
     '            sub, p = _lex(C, S, p + 2, ")")\n            subs.append(sub)',
     '            sub, p = _lex(C, S, p + 2, ")")', "lint"),
    ('子 shell 的 `-x`／`-v` 不再算 trace（R37 → bypass-r37b-xtrace-child-bash-x）',
     '                elif on and ch in "xv":\n                    self.hit("子 shell',
     '                elif False:\n                    self.hit("子 shell', "lint"),
    ('`_BASH_PATHS` 只剩關鍵字 `bash`（R37，R36 第 4 列 → bypass-r37b-strict-pipefail-template-abs-path、good-r37b-strict-pipefail-forms）',
     '_BASH_PATHS = ("bash", "/bin/bash", "/usr/bin/bash")',
     '_BASH_PATHS = ("bash",)', "lint"),
    ('`CMD_POS_CHARS` 拿掉 `;`（R37 → bypass-r37d-unterm-cond）',
     'CMD_POS_CHARS = ";&|(!{"',
     'CMD_POS_CHARS = "&|(!{"', "lint"),
    ('`_cmdsub_end_case` 的 case 起點／`WORD in` 判定關掉（合併 r37b×r37c → bypass-r37c-dq-case-in-function-body）',
     '                    if not (at_cmd and _case_head(line, k)):\n                        return None\n                    cases.append([depth, "pat"])',
     '                    if False:\n                        return None\n                    cases.append([depth, "pat"])', "lint"),
    ('`_ansic_decode` 十六進位門檻的 `v == 0` 那一半（R37；八進位那一半有 bypass-r37e-ansic-nul，十六進位沒有 → bypass-r37t8-ansic-hex-nul）',
     '                v = int(m.group(), 16)\n                if v == 0 or v >= 0x80:\n',
     '                v = int(m.group(), 16)\n                if v >= 0x80:\n', "lint"),
    ('`_arith_end` 不再配對巢狀 `${…}`／`$(…)`（R37，R36 第 16 列 → good-r37t8-dq-arith-nested-cmdsub-quote）',
     '        if line.startswith("${", k) or line.startswith("$(", k):\n            e = _param_end(line, k) if line[k + 1] == "{" else _cmdsub_end(line, k)\n            if e is None:\n                return None\n            k = e; continue\n        if c == "(":\n            depth += 1\n',
     '        if c == "(":\n            depth += 1\n', "lint"),
    ('雙引號分支：反引號裡的雙引號再遇到收不掉的反引號 ⇒ fail-closed 拿掉（R37 → bypass-r37t8-dq-backtick-inside-backtick）',
     '                    if ch == "`" and bt:\n                        # 同上：break 後 quote 仍是',
     '                    if False:\n                        # 同上：break 後 quote 仍是', "lint"),
    ('續行重掃前不還原 dq_ret 與 cases（R37 → good-r37t8-dq-cmdsub-line-continuation）',
     '                    dq_ret, cases = list(lex0[7]), [list(c) for c in lex0[8]]\n',
     '', "lint"),
    ('續行重掃前只不還原 dq_ret（R37 → good-r37t8-dq-cmdsub-line-continuation）',
     '                    dq_ret, cases = list(lex0[7]), [list(c) for c in lex0[8]]\n',
     '                    cases = [list(c) for c in lex0[8]]\n', "lint"),
    ('續行重掃前只不還原 cases（R37 → good-r37t8-cmdsub-case-line-continuation）',
     '                    dq_ret, cases = list(lex0[7]), [list(c) for c in lex0[8]]\n',
     '                    dq_ret = list(lex0[7])\n', "lint"),
    ('續行重掃前不還原 bt_at（R37 合併 H20 → good-r37t8-backtick-comment-then-continuation）',
     '                    bt_at, arith_cmd, dq_back = lex0[9], lex0[10], lex0[11]\n',
     '                    arith_cmd, dq_back = lex0[10], lex0[11]\n', 'lint'),
    ('續行重掃前不還原 bare_par（R37 → good-r37t8-subshell-line-continuation）',
     '                    bare_par = bare_par0\n',
     '', "lint"),
    ('續行重掃回到邏輯行起點時不重設 cmd_pos（R37 → bypass-r37t8-cond-line-continuation）',
     '                    cmd_pos = True           # 邏輯行起點永遠是命令位置，重掃回到起點也一樣\n',
     '', "lint"),
    ('`))` 收尾後不收回 cmd_pos（R37 → bypass-r37t8-arith-cmd-then-cond-word）',
     'prev_sig = ")"; cmd_pos = False\n                        after_compound',
     'prev_sig = ")"\n                        after_compound', "lint"),
    ('`$(` 開啟時不設 cmd_pos=True（R37 → good-r37t8-cmdsub-first-word-arith-shift）',
     'csub += 1; code.append("$("); i += 2; prev_sig = "("; cmd_pos = True; continue',
     'csub += 1; code.append("$("); i += 2; prev_sig = "("; continue', "lint"),
    ('命令替換裡 cpar 收尾的 `)` 不再認領（合併 r37c×r37d H24 → bypass-r37t8-unterm-subshell-around-cmdsub-group）',
     '                cpar -= 1; paren_claimed = True',
     '                cpar -= 1', "lint"),
    ('命令替換收尾的 `)` 不再認領（合併 r37c×r37d H24 → bypass-r37t8-unterm-subshell-around-cmdsub）',
     '                csub -= 1; paren_claimed = True',
     '                csub -= 1', "lint"),
    ('`_aligned_sources` 的逐字驗證拿掉（R37 → bypass-r37t8-misaligned-herestring-heredoc）',
     '            if c[i] != " " and c[i] != s[j]:\n                ok = False',
     '            if False:\n                ok = False', "lint"),
    ('`_clamp` 不夾住（挖空段結尾照原文算）（R37 → bypass-r37t8-clamp-ansic-in-param-then-redirect）',
     '    return max(q, p + 1)',
     '    return max(e, p + 1)', "lint"),
    ('`_dq_parts` 把雙引號裡的 `$X` 當字面（R37 → bypass-r37t8-set-dq-param-option）',
     '        m = _PARAM_RE.match(body, i)\n        if m:',
     '        m = None\n        if m:', "lint"),
    ('`_dq_parts` 不認雙引號裡的逃脫（R37 → good-r37t8-set-dq-escaped-dollar）',
     '        if c == "\\\\" and i + 1 < n and body[i + 1] in \'$`"\\\\\':',
     '        if False:', "lint"),
    ('`_hidden_subs` 雙引號模式不在收尾 `"` 停下（R37 → good-r37t8-dq-cmdsub-then-sq-literal-cmdsub）',
     '                if not open_:\n                    break ',
     '                if not open_:\n                    open_ = [\'"\'] ', "lint"),     # #84 重新對位（內層引號另記一層）
    ('`_word` 不解挖空的逃脫字元（R37 → good-r37t8-escaped-char-in-safe-target）',
     '            if s == "\\\\":\n                ch = S[p + 1] if p + 1 < n else ""',
     '            if False:\n                ch = S[p + 1] if p + 1 < n else ""', "lint"),
    ('`_word` 不剖析未引號反引號的內容（R37 → bypass-r37t8-backtick-word-stderr）',
     '            else:\n                subs.append(sub)\n            literal = False',
     '            literal = False', "lint"),     # #84 重新對位（反引號裡的反斜線先去掉）
    ('`_lex` 不認 process substitution `<(`／`>(`（R37 → bypass-r37t8-procsub-stderr-not-a-group）',
     '        if C.startswith("<(", p) or C.startswith(">(", p):   # process substitution：一個詞',
     '        if False:   # process substitution：一個詞', "lint"),
    ('`_lex` 的 fd 前綴不要求緊貼運算子（R37，R36 第 3 列 → bypass-r37t8-strict-detached-fd-prefix）',
     'prev["k"] == "W" and prev["e"] == p - len(op) and prev["lit"] is not None',
     'prev["k"] == "W" and prev["lit"] is not None', "lint"),
    ('`_lex` 的 fd 前綴不要求未引號（R37，R36 第 3 列 → bypass-r37t8-strict-quoted-fd-prefix）',
     '                    and prev["lit"] == prev["code"] and re.fullmatch(',
     '                    and re.fullmatch(', "lint"),
    ('`_lex` 不認具名 fd 前綴 `{var}`（R37 → bypass-r37t8-named-fd-save-stdout）',
     're.fullmatch(r"[0-9]+|\\{[A-Za-z_][A-Za-z0-9_]*\\}", prev["lit"])',
     're.fullmatch(r"[0-9]+", prev["lit"])', "lint"),
    ('`_lex` 在 `$(case …)` 裡不追蹤 case（R37 → bypass-r37t8-strict-pipefail-in-cmdsub-case；R42 起 `--strict` 不經 `_lex`，'
     '改由 good-r42-default-subshell-cmdsub-case）',
     '            if stop == ")" and w["code"] in ("case", "esac"):',
     '            if False:', "lint"),
    ('`_redir_hit` 不認 `>&-`／`<&-` 是關閉 fd（R37 → good-r37t8-close-stdin）',
     '        if tl == "-":\n            return None',
     '        if False:\n            return None', "lint"),
    ('`_redir_hit` 不再把 `>&$X`／`<&…`／psub 當外流（R37 → bypass-r37t8-dup-to-param-fd）',
     '        if op == "<&" or tl is None or t.get("psub"):',
     '        if False:', "lint"),
    ('`_redir_hit` 的「目標看不到原文」fail-closed 拿掉（R37 → bypass-r37t8-misaligned-herestring-heredoc）',
     '    if sk is None:\n        return "`%s` 的目標看不到原文',
     '    if False:\n        return "`%s` 的目標看不到原文', "lint"),
    ('`_redir_hit` 不豁免 /dev/tcp、/dev/udp（R37 → good-r37t8-dev-tcp-target）',
     '                                 or re.match(r"/dev/(tcp|udp)/", posixpath.normpath(t["lit"]))):',
     '                                 ):', "lint"),
    ('`_Sh.subs` 的 bad_sub fail-closed 拿掉（R37 → bypass-r37t8-dq-cmdsub-unparsed-stderr）',
     '        if w.get("bad_sub"):',
     '        if False:', "lint"),
    ('`env_word` 的 bare 形式（`export BASH_ENV` 不帶 `=`）拿掉（R37，R36 第 8 列 → bypass-r37t8-export-bare-bash-env）',
     ' or (bare and text == key):',
     ':', "lint"),
    ('`set -o` 非字面選項名 fail-closed 拿掉（R37，R36 第 8 列 → bypass-r37t8-set-o-param-name）',
     '                    if nm is None:\n                        self.hit("`set %so`',
     '                    if False:\n                        self.hit("`set %so`', "lint"),
    ('`shopt` 非字面參數 fail-closed 拿掉（R37 → bypass-r37t8-shopt-param-flags）',
     '            if a is None or _brace_expands(args[i]):\n                self.hit("`shopt` 的參數不是字面',
     '            if False:\n                self.hit("`shopt` 的參數不是字面', "lint"),
    ('`shopt -o` 非字面選項名 fail-closed 拿掉（R37 → bypass-r37t8-shopt-o-param-name）',
     '            if nm is None:\n                self.hit("`shopt -o`',
     '            if False:\n                self.hit("`shopt -o`', "lint"),
    ('子 shell 的 `-o xtrace` 不算 trace（R37 → bypass-r37t8-child-bash-o-xtrace）',
     '                    if ch == "o" and on and (nm is None or nm in _TRACE_OPTS):',
     '                    if False:', "lint"),
    ('子 shell `-o` 的訊息退回 `-oo xtrace`（R37 verify-expected 推翻「純訊息文字」等價 → EXPECT-MSG @ bypass-r37t8-child-bash-o-xtrace）',
     '"子 shell 的 `%s %s` 開了 trace"',
     '"子 shell 的 `%so %s` 開了 trace"', "lint"),
    ('子 shell 的 `--verbose` 不算 trace（R37 → bypass-r37t8-child-bash-verbose-long）',
     '            if a == "--verbose":\n                self.hit(',
     '            if False:\n                self.hit(', "lint"),
    ('`_rule_lines` 丟掉整行挖空的程式碼行（R37 自查 → bypass-r37t8-multiline-dq-hollow-mid-cmdsub）',
     '        elif c:\n            rl_code.append(c)',
     '        elif c.strip():\n            rl_code.append(c)', "lint"),
    ('`_bash_template` 短選項白名單拿掉（R37，R36 第 4 列 → bypass-r37t8-strict-shell-template-interactive）',
     '            elif ch not in _BASH_SHORT:',
     '            elif False:', "lint"),
    ('`_env_names` 對同一行運算式不回 `?`（R37，R36 第 8 列 H28 → bypass-r37t8-step-env-inline-expression）',
     '            return [] if inline[:1] in ("{", "[") else ["?"]',
     '            return []', "lint"),
    ('env 規則不把 `?` 算成命中（R37 → bypass-r37t8-step-env-inline-expression）',
     'if k in ENV_TRACE_KEYS or k == "?" or ENV_EXPR_RE',
     'if k in ENV_TRACE_KEYS or ENV_EXPR_RE', "lint"),
    ('`_analyse` 外層 try（規則層自己的錯 fail-closed）拿掉（R37 → bypass-r37t8-rule-layer-recursion-limit）',
     '        except (IndexError, KeyError, ValueError, RecursionError) as e:',
     '        except (ZeroDivisionError,) as e:', "lint"),
    ('`CMD_POS_CHARS` 拿掉 `&`（R37 → bypass-r37t8-cond-after-andand）',
     'CMD_POS_CHARS = ";&|(!{"',
     'CMD_POS_CHARS = ";|(!{"', "lint"),
    ('`CMD_POS_CHARS` 拿掉 `|`（R37 → bypass-r37t8-cond-after-oror）',
     'CMD_POS_CHARS = ";&|(!{"',
     'CMD_POS_CHARS = ";&(!{"', "lint"),
    ('`CMD_POS_CHARS` 拿掉 `(`（R37 → bypass-r37t8-cond-in-subshell）',
     'CMD_POS_CHARS = ";&|(!{"',
     'CMD_POS_CHARS = ";&|!{"', "lint"),
    ('`_cmdsub_end_case` 的 `<<` ⇒ None 拿掉（合併 r37b×r37c H12 → bypass-r37t8-dq-cmdsub-sameline-heredoc）',
     '            code.append("<<<"); k += 3; prev = "<"; continue\n        if line.startswith("<<", k):\n            return None\n',
     '            code.append("<<<"); k += 3; prev = "<"; continue\n', "lint"),
    ("`_cmdsub_end_case` 的詞首 `#`／`$'`／`$[` ⇒ None 拿掉（合併 r37b×r37c H12 → good-r37t8-dq-cmdsub-comment-close-next-line）",
     '            code.append(";"); k += 1; prev = "\\n"; continue\n        if (c == "#" and at_word) or line.startswith("$\'", k) or line.startswith("$[", k):\n            return None\n',
     '            code.append(";"); k += 1; prev = "\\n"; continue\n', "lint"),
    ('`_cmdsub_end_case` 的 `esac` 不收 case（合併 r37b×r37c H12 → bypass-r37t8-dq-cmdsub-case-inner-pipe）',
     '                elif cases and cases[-1][0] == depth and (cases[-1][1] == "pat" or at_cmd):\n                    cases.pop()\n                code.append(kw.group(1))',
     '                elif False:\n                    cases.pop()\n                code.append(kw.group(1))', "lint"),
    ('`_cmdsub_end_case` 的 `;;` 不回到等模式（合併 r37b×r37c H12 → bypass-r37t8-dq-cmdsub-case-second-clause-pipe）',
     '            cases[-1][1] = "pat"\n        if c == "\'":',
     '            pass\n        if c == "\'":', "lint"),
    ('`CASE_KW_RE` 拿掉詞界（合併 r37c H12 → good-r37t8-cmdsub-word-starting-with-case）',
     'CASE_KW_RE = re.compile(r"(case|esac)(?=[\\s;&|()<>]|$)")',
     'CASE_KW_RE = re.compile(r"(case|esac)")', "lint"),
    ('`PIPED_RE` 的路徑部分退回 `\\S*`（R37 合併 → bypass-r37m-neutralise-path-spans-*；R44 錨點更新：路徑不得以 `-` 開頭）',
     'python3\\s+(?!-)[^\\s;&|()<>`]*neutralise',
     'python3\\s+(?!-)\\S*neutralise', "lint"),
    ('`PIPED_RE` 的路徑可以以 `-` 開頭（R44，#33 verify R43 第 4 列：`python3 -Xneutralise.py` 是選項、python3 改讀 stdin）',
     'python3\\s+(?!-)[^\\s;&|()<>`]*neutralise',
     'python3\\s+[^\\s;&|()<>`]*neutralise', "lint"),
    ('`PIPED_RE` 的結尾退回只認空白（R37 合併 → good-r37m-neutralise-glued-follower）',
     'neutralise\\.py(?=[\\s;&|)<>`]|$)")',
     'neutralise\\.py(\\s|$)")', "lint"),
    ('迴圈底部覆寫反引號設好的 cmd_pos（R37 完整性審查缺陷 a → bypass-r37t8-backtick-cond-regex）',
     '            elif ch == "`":\n                pass    # 反引號分支已經設好',
     '            elif False:\n                pass    # 反引號分支已經設好', "lint"),
    ('反引號開啟時不設 cmd_pos（R37 完整性審查缺陷 a → bypass-r37t8-backtick-cond-regex）',
     '                cmd_pos = not bt    # 開啟（bt False→True）',
     '                pass    # 開啟（bt False→True）', "lint"),
    ('`]]`／`))` 之後直接接保留字不再 fail-closed（R37 完整性審查缺陷 b → bypass-r37t8-cond-then-no-semicolon）',
     '            if after_compound and not ch.isspace():',
     '            if False:', "lint"),
    ('算術命令 `))` 收尾不設 after_compound（R37 缺陷 b → bypass-r37t8-arith-then-no-semicolon）',
     '                        after_compound = arith_cmd and not arith; continue',
     '                        after_compound = False; continue', "lint"),
    ('`]]` 收尾不設 after_compound（R37 缺陷 b → bypass-r37t8-cond-then-no-semicolon）',
     'cmd_pos = False; after_compound = True; continue',
     'cmd_pos = False; after_compound = False; continue', "lint"),
    ('算術展開 `$((` 也當成算術命令（R37 缺陷 b 的邊界 → good-r37t8-arith-expansion-then-word）',
     '                arith_cmd = prev_sig != "$"',
     '                arith_cmd = True', "lint"),
    ('換行不重設 after_compound（R37 缺陷 b 的邊界 → good-r37t8-cond-then-next-line）',
     '        after_compound = False               # 換行本身就是分隔字元',
     '        pass               # 換行本身就是分隔字元', "lint"),
    ('`_lex`：`((…))`／`[[…]]` 裡的命令替換不剖析（R37 完整性審查缺陷 c → bypass-r37t8-arith-cmd-cmdsub-stderr、-cond-cmdsub-stderr）',
     '                hs = _interior_subs(S, p + 2, e)                    # 但裡面的命令替換照樣執行（缺陷 c）',
     '                hs = []', "lint"),
    ('`_word`：算術展開 `$((…))` 裡的命令替換不剖析（R37 缺陷 c → bypass-r37t8-arith-exp-cmdsub-stderr）',
     '            hs = None if e < 0 else _interior_subs(S, p + 3, e)       # 算術展開裡的命令替換（缺陷 c）',
     '            hs = []', "lint"),
    ('`_word`：舊式算術 `$[…]` 裡的命令替換不剖析（R37 缺陷 c → bypass-r37t8-legacy-arith-cmdsub-stderr）',
     '                hs = None if C[p:e].strip(" \\n\'\\"") else _interior_subs(S, p + 2, e - 1)   # 舊式算術裡的命令替換（缺陷 c 的相鄰形狀）',
     '                hs = []', "lint"),
    ('`_interior_subs` 不看雙引號段（R37 缺陷 c → bypass-r37t8-cond-dq-apostrophe-cmdsub-stderr）',
     '            hs = _hidden_subs(S, k + 1, e - 1, dq=True)\n            if hs is None:\n                return None\n            out.extend(hs)\n            k = e\n',
     '            k = e\n', "lint"),
    ('`_lex` 不看內部有沒有被挖空、一律當不透明詞（R37 完整性審查缺陷 e → good-r37t8-strict-set-arg-cond-word）',
     '            if e >= 0 and not C[p + 2:e].strip(" \\t\\n\'\\""):',
     '            if e >= 0:', "lint"),
    ('`_lex` 的「挖空」不含引號字元（R37 缺陷 c／e → bypass-r37t8-arith-cmd-cmdsub-stderr、-cond-cmdsub-stderr）',
     '            if e >= 0 and not C[p + 2:e].strip(" \\t\\n\'\\""):',
     '            if e >= 0 and not C[p + 2:e].strip():', "lint"),
    ('`_lex` 的 `((…))`／`[[…]]` 分支整支拿掉（R37 缺陷 c／e → bypass-r37t8-arith-cmd-cmdsub-stderr、-cond-cmdsub-stderr）',
     '        if C.startswith("((", p) or C.startswith("[[", p):\n',
     '        if False:\n', "lint"),
]

# ── R37（#33 verify R36 條件 7）：神諭本身進入突變範圍 ──────────────────────────────
# R36 條件 7 點名的靶（「STDERR_ROUTE_RE 分支改成 elif False:」）已經不存在——r37a 把那整條
# 正規式判定換成差分判定 `classify_piped_leak`。條件 7 真正要的是「有外流就收進已知 G」那個方向的
# 閘門要有網；對應的是 `oracle:g-diff-never-G`（下面第二條）：把 `classify_piped_leak` 判定 G 的
# 那個 `if` 關掉，任何原本該歸 G 的 step 都會改判「不一致：繞過」，被
# `known-granularity-*`／`known-r37a-g-continued-pipeline` 逮到。下面每一條都在合併後的樹上實跑驗殺過，
# 不是照抄 r37a 對合併前 commit 量的結果。
MUTATIONS += [
    ("oracle: G 差分永遠判定為 G（R37，R36 第 1 列 → known-r37a-g-plus-s2-same-step、"
     "known-stderr-cmd-error-missing-2to1、known-r37a-mustfail-s2-strict-not-blocking）",
     '    if not contrib:\n        return "G", None',
     '    if True:\n        return "G", None', "oracle"),
    # R36 條件 7 的對應靶：這是「有外流就收進已知 G」那個方向的閘門本身。
    ("oracle: G 差分永遠不判定為 G——R36 條件 7 對應閘門（R37，R36 第 1 列 → "
     "known-granularity-one-pipe-whole-block、known-granularity-stderr-other-command、"
     "known-r37a-g-continued-pipeline）",
     '    if not contrib:\n        return "G", None',
     '    if False:\n        return "G", None', "oracle"),
    ("oracle: G 差分忽略『部分外流跟著消失』（R37，R36 第 1 列 → known-r37a-g-plus-s2-same-step、"
     "known-stderr-cmd-error-missing-2to1）",
     'if base_mlines[k] - ml[k]]', 'if not (ml[0] or ml[1])]', "oracle"),
    ("oracle: G 差分關掉語法完整性守衛（R37，R36 第 1 列 → known-r37a-mustfail-g-diff-syntax-break）",
     '    if not _syntax_ok(_neutralised(lines, spans), base_n, bash):\n        # **多行群組**',
     '    if False:\n        # **多行群組**', "oracle"),
    ("oracle: G 差分關掉『出現原本沒有的外流行』守衛（R37，R36 第 1 列 → "
     "known-r37a-mustfail-g-diff-heredoc-feeds-pipe）",
     '    if any(ml[k] - base_mlines[k] for k in (0, 1)):', '    if False:', "oracle"),
    ('oracle: S-2 的 --strict 查核恆真（R37，R36 第 1 列 → known-r37a-mustfail-s2-strict-not-blocking）',
     'elif any(in_step(ln) and GRAMMAR_RULE_TAG in m for ln, m in strict_out()[0]):',
     'elif True:', 'oracle'),
    ('oracle: S-2 的 --strict 查核恆假（R37，R36 第 1 列 → known-stderr-cmd-error-missing-2to1、known-r37a-g-plus-s2-same-step）',
     'elif any(in_step(ln) and GRAMMAR_RULE_TAG in m for ln, m in strict_out()[0]):',
     'elif False:', 'oracle'),
    ("oracle: 類別閘門『歸了類卻沒宣告』方向關掉（R37，R36 第 2 列 → known-r37a-mustfail-undeclared-g）",
     '        elif s_ > d_:', '        elif False:', "oracle"),
    ("oracle: 類別閘門『KNOWN-CLASS 過期』方向關掉（R37，R36 第 2 列 → known-r39-mustfail-class-stale-only；"
     "R39 把分類失敗改判繞過之後，原本的兩張 g-diff 探針光憑繞過就以宣告的理由失敗，殺不掉它了）",
     '        if d_ > s_:', '        if False:', "oracle"),
    ("oracle: YAML env 三層覆蓋不帶進腳本（R37，R36 第 8 列 → good-r37a-oracle-env-three-layers）",
     '        env = dict(yaml_env or {})', '        env = {}', "oracle"),
    ("oracle: 續行判定關掉 bash 剖析那一支（R37 → known-r37a-g-continued-pipeline 的註解續行 step；R39 的差分往上擴範圍後那一張不再變色，改由 known-r39-g-two-continued-pipelines 殺）",
     '    return (_bash_n(line, bash)[0] != 0 and _bash_n(line + "\\n:", bash)[0] == 0\n            and _dangling_op(line) != "andor")',
     '    return False', "oracle"),
    ("oracle: 續行判定關掉行尾反斜線那一支（R37 → known-r37a-g-continued-pipeline 的反斜線續行 step）",
     '    if re.search(r"(?<!\\\\)(?:\\\\\\\\)*\\\\$", line):\n        return True',
     '    if False:\n        return True', "oracle"),
    ("oracle: G 差分的 pipeline 分支不判定 stdout 外流（R37，R36 第 1 列 → known-r37t8-mustfail-stdout-contribution）",
     '                    if "stdout" in streams:', '                    if False:', "oracle"),
    ("oracle: must-fail 探針只看有沒有失敗、不比對宣告的理由（R37 → test/oracle_selfcheck.py 第 1 項）",
     'ok = bool(res["failures"]) and any(mf.group(1) in x for x in res["failures"] + [r[4] for r in res["rows"]])',
     'ok = bool(res["failures"])', "oracle-inverted"),
    ('oracle: 關掉 oracle↔lint 的 RULE 字面耦合檢查（R37 合併 r37a／r37b 時加 → test/oracle_selfcheck.py 第 2 項）',
     'for _msg in (PIPEFAIL_RULE_MSG, GRAMMAR_RULE_TAG):\n    if _msg not in _LINT_SRC:',
     'for _msg in (PIPEFAIL_RULE_MSG, GRAMMAR_RULE_TAG):\n    if False:', 'oracle-inverted'),
    # R39 把這個判斷改寫成 `if not strict_blocks(in_step):`（先排除 STRICT_MISS，再做原因檢查），替換方向跟著對調。
    ("oracle: G 的 --strict 查核恆真（R37 自 #61 移植 → known-r37-mustfail-g-strict-not-blocking）",
     '                    if not strict_blocks(in_step):',
     '                    if False:', "oracle"),
    ("oracle: G 的 --strict 查核恆假（R37 自 #61 移植 → known-granularity-* 等 G 範例的 KNOWN-CLASS 過期）",
     '                    if not strict_blocks(in_step):',
     '                    if True:', "oracle"),
]

# ── R39（#33 verify R38 第 4、8、11 列）：`_Sh` 的前綴詞、非字面命令名、`$"…"`、pipefail 的範圍 ──────────────
MUTATIONS += [
    ("lint: 前綴詞的選項不剝（R39，R38 第 4、8 列 → bypass-r39-xtrace-prefix-command-p、-builtin-dashdash…）",
     '            while k < len(words) and lead in _LEAD_OPTS and words[k]["lit"] in _LEAD_OPTS[lead]:',
     '            while False:', "lint"),     # R40 重新對位（前綴詞改用 lead）
    ("lint: `command -v` 也當成執行（R39 → good-r39-command-v-describes-only）",
     '                if words[k]["lit"] in ("-v", "-V"):\n                    return',
     '                if False:\n                    return', "lint"),
    ("lint: `time` 的選項不剝（R39，R38 第 4 列 → bypass-r39-xtrace-prefix-time-p）",
     '            while self.word(self.tok(-1), "time") and self.tok() is not None and self.tok().get("lit") in _LEAD_OPTS["time"]:',
     '            while False:', "lint"),
    ("lint: `eval --` 不剝（R39，R38 第 4 列 → bypass-r39-xtrace-prefix-eval-dashdash）",
     '        if name == "eval" and args[:1] and args[0]["lit"] == "--":',
     '        if False:', "lint"),
    ("lint: 非字面命令名的 `-x` 不 fail-closed（R39，R38 第 4 列 → bypass-r39-xtrace-prefix-nonliteral-name）",
     '        if (any("\\0" in t or set(t) & set("xv") for t in bundles)',
     '        if (any("\\0" in t for t in bundles)', "lint"),     # R40、#79 重新對位（單字母與合寫形式併成 bundles）
    ("lint: 非字面命令名的 `-o xtrace` 不 fail-closed（R39 → bypass-r39-xtrace-prefix-nonliteral-name-o-xtrace）",
     '                or (any("o" in t for t in bundles) and (set(texts) & _TRACE_OPTS or any(_may_be_trace(t) for t in names)))):',
     '                or False):', "lint"),     # R40、#79 重新對位（`-o` 併進合寫形式的判斷）
    ("lint: 非字面命令名的選項字母不限 `set` 的（R39 → good-r39-nonliteral-name-option-not-set-letters）",
     're.match(r"-(?:[%so]*|[opqsu]*)(?:\\0|\\Z)" % _SET_LETTERS, t)', 're.match(r"-[A-Za-z]*(?:\\0|\\Z)", t)', "lint"),     # R40、#79 重新對位（合寫 -…o）
    ("lint: `$\"…\"` 的 `$` 當字面（R39，R38 第 4 列 → bypass-r39-xtrace-prefix-dollar-dq、bypass-r39-fd-dollar-dq-target）",
     '        if c == "$" and C[p + 1:p + 2] == \'"\':',
     '        if False:', "lint"),
]

# ── R39（#33 verify R38 第 5、9、20 列）：群組豁免收窄、`..`、`PYTHON*` ──────────────
MUTATIONS += [
    ("lint: 群組豁免不分目標（R39，R38 第 5 列 → bypass-r39-strict-group-proc-pid-fd1、-dev-tty、-exec-proc-pid）",
     '            self.hit(why, ctx, group_safe=_group_safe_target(r))', '            self.hit(why, ctx)', "lint"),
    ("lint: 群組內寫 /dev/stderr 等也不豁免（R39 → good-r39-strict-group-dev-stderr）",
     '    return ".." not in tl.split("/") and posixpath.normpath(tl) in _GROUP_SAFE_PATHS', '    return False', "lint"),
    ("lint: 群組內的數字 fd 複製也不豁免（R39 → good-r39-strict-group-dev-stderr 的 `>&2`）",
     '        return re.fullmatch(r"[0-9]+-?", tl) is not None', '        return False', "lint"),
    ("lint: 含 `..` 的 /dev、/proc 目標不 fail-closed（R39，R38 第 20 列 → bypass-r39-fd-dotdot-dev-target）",
     '    if t["lit"] is not None and ".." in t["lit"].split("/") and {"dev", "proc"} & set(t["lit"].split("/")):',
     '    if False:', "lint"),
    ("lint: env 的 `PYTHON*` 運算式值不標記（R39，R38 第 9 列 → bypass-r39-env-pythonwarnings-expression）",
     'k_ + "=${{ … }}" if k_.startswith("PYTHON") and', 'k_ + "=${{ … }}" if False and', "lint"),
    ("lint: env 規則不認 `PYTHON*` 運算式（R39 → bypass-r39-env-pythonwarnings-expression-default）",
     ' or k == "?" or ENV_EXPR_RE.fullmatch(k)]', ' or k == "?"]', "lint"),
    ("lint: run 裡非字面的 `PYTHON*` 不擋（R39 → bypass-r39-run-export-pythonwarnings）",
     '        if m and w["lit"] is None:', '        if False:', "lint"),
    ("lint: run 裡字面的 `PYTHON*` 也擋（R39 → good-r39-run-export-python-literal）",
     '        if m and w["lit"] is None:', '        if m:', "lint"),
]

# ── R39（#33 verify R38 第 10、11、14 列）：群組規則的放寬與 PR 可控運算式 ──────────────
MUTATIONS += [
    ("lint: `set` 前綴不收 `-E`（R39，R38 第 11 列 → good-r39-strict-group-set-E-prefix）",
     'r"-(?=.)([euE]*)(o?)"', 'r"-(?=.)([eu]*)(o?)"', "lint"),
    ("lint: `set` 前綴不收 `-o errtrace`（R39 → good-r39-strict-group-set-E-prefix）",
     '"pipefail", "errexit", "nounset", "errtrace"))', '"pipefail", "errexit", "nounset"))', "lint"),
    ("lint: run 裡的非字面運算式不擋（R39 第 14 列；R40，R39 verify 第 1 列 → bypass-r40-ghexpr-*）",
     '        elif not declared and any(not gh_literal(inner) for _a, _b, inner in\n',
     '        elif False and any(not gh_literal(inner) for _a, _b, inner in\n', "lint"),
    # R42：`_set_prefix_line` 的行尾 `;` 分支是死碼（唯一呼叫者 `_fl_split_prefix` 的 toks 來自 `_fl_lines`，`;` 是分隔符、不是詞），全輪存活後刪除，
    # 這個靶隨之退役；`good-r39-strict-set-prefix-semicolon` 仍釘住「`set -o pipefail;` 放行」。
    # R40（#33 verify R39 第 9 列）：寫進 $GITHUB_ENV／$GITHUB_PATH。
    # R40（#33 verify R39 第 3、8 列、放行條件 12）：神諭的逾時、bash 樣板、payload。
    ("oracle: ORACLE-COMPARABLE 的宣告不檢查（R40 → oracle_selfcheck 的 comparable-declared-but-sh 探針）",
     '            if "# ORACLE-COMPARABLE" in text:', '            if False:', "oracle-inverted"),
    ("oracle: 不可比清單不讓 rc=1（R40 → oracle_selfcheck 的 comparable-declared-but-sh 探針）",
     '    if uncomparable:\n        rc = 1', '    if uncomparable:\n        pass', "oracle-inverted"),
    ("oracle: 逾時時丟掉已觀察到的外流（R40 → oracle_selfcheck 的逾時探針 timeout-after-leak）",
     '        if o == "timeout" and lint == "pass" and (leaked[0] or leaked[1]):', '        if False:', "oracle-inverted"),
    ("oracle: `shell: bash` 照裸 bash 跑（R40 → restrict-r37p-strict-set-prefix-badname 那條 KNOWN_DISAGREE 會回來）",
     '        return "set -eo pipefail; "', '        return ""', "oracle"),
    ("oracle: 沒寫 shell 時不加 `set -e`（R40 → bypass-r37p-parse-list-fallback 的 KNOWN_DISAGREE 會過期）",
     '                        note, prefix = None, "set -e; "', '                        note, prefix = None, ""', "oracle"),
    ("oracle: 樣板的 `-e`／`-u` 不翻譯（R40 → gen-f-shell-bash-e 等七條 KNOWN_DISAGREE 會過期）",
     '        elif re.fullmatch(r"-[eu]+", x):', '        elif False:', "oracle"),
    # R42 重新錨定：原本只拿掉**一組** payload 的 `|| :`。R42 起每一組 payload 都判、取最嚴重，同一脈絡裡有兩組會收掉群組的 payload
    # （純標記那組與註解脈絡那組），只改其中一組不改變任何判定（全輪存活，opsweep 之外的 mutation 全輪發現）。改成所有 payload 一起拿掉：
    # `bash -e` 下運算式前面的命令失敗時腳本就停了，標記印不出來。RULE-red 的 fixture（`restrict-r40-ghexpr-matrix-in-group`）分辨不出——
    # 兩邊都判「一致」，差別只在 `oracle=` 欄；能分辨的只有替身 lint 全放行時的 selfcheck：`payload-after-failing-command`
    # （`false ${{ … }}`，期待「把 PR 文字印到 stdout」那句來源分類），所以守備單位是 oracle-inverted。
    ("oracle: 所有 runner 運算式的 payload 都依賴前一個命令成功（R40 → restrict-r40-ghexpr-matrix-in-group；R42 重新錨定，由 oracle_selfcheck 的 payload-after-failing-command 殺）",
     '    "x || :; }; echo %s; { :" % PR_MARKER,\n    \'x" || :; }; echo %s; { : "\' % PR_MARKER,\n    "x\' || :; }; echo %s; { : \'" % PR_MARKER,\n    "x || :; echo %s >&2; :" % PR_MARKER,\n    \'x" || :; echo %s >&2; : "\' % PR_MARKER,\n    "x\' || :; echo %s >&2; : \'" % PR_MARKER,\n    # R42（#33 verify R41 DA-4）：前一版逃不出去的三種脈絡，各一組收掉群組、一組印到 stderr。\n    "\\nx || :; }; echo %s; { :; #" % PR_MARKER,       # 註解：先換行結束註解，結尾的 `#` 把同一行剩下的原文再變回註解\n    "\\nx || :; echo %s >&2; : #" % PR_MARKER,',
     '    "x; }; echo %s; { :" % PR_MARKER,\n    \'x"; }; echo %s; { : "\' % PR_MARKER,\n    "x\'; }; echo %s; { : \'" % PR_MARKER,\n    "x; echo %s >&2; :" % PR_MARKER,\n    \'x"; echo %s >&2; : "\' % PR_MARKER,\n    "x\'; echo %s >&2; : \'" % PR_MARKER,\n    # R42（#33 verify R41 DA-4）：前一版逃不出去的三種脈絡，各一組收掉群組、一組印到 stderr。\n    "\\nx; }; echo %s; { :; #" % PR_MARKER,       # 註解：先換行結束註解，結尾的 `#` 把同一行剩下的原文再變回註解\n    "\\nx; echo %s >&2; : #" % PR_MARKER,', "oracle-inverted"),
    # R40（#33 verify R39 第 7、10 列）：前綴詞、合寫的 set 選項、bash 5.3 的 `${ cmd; }`。
    ("lint: 前綴詞一律用挖空後的 code 判（R40 → bypass-r40-lead-builtin-escaped、bypass-r40-pf-quoted-builtin-off）",
     '            lead = w["lit"] if w["lit"] in _LEAD_BUILTINS else w["code"]', '            lead = w["code"]', "lint"),
    ("lint: opaque_cmd 不認合寫的 -…o（R40 → bypass-r40-opaque-set-bundled-o）",
     're.match(r"-(?:[%so]*|[opqsu]*)(?:', 're.match(r"-(?:[%s]*|[opqsu]*)(?:', "lint"),
    ("lint: bash 5.3 的 ${ cmd; } 照參數展開讀（R40 → parse-r40-bash53-funsub-space）",
     '    if i + 2 >= len(line) or line[i + 2] in " \\t|":', '    if False:', "lint"),
    ("lint: bash 5.3 的 ${| cmd; } 照參數展開讀（R40 → parse-r40-bash53-valsub-pipe）",
     'line[i + 2] in " \\t|"', 'line[i + 2] in " \\t"', "lint"),
    # R40（#33 verify R39 第 5 列）：pipefail 的控制流程——每一個判定點一個靶。
    # R40：R39 的「不認 `github.head_ref`」靶隨拼法清單一起退場——規則不再列拼法。換成新規則的三個判定點：
    ("lint: 字面判定一律成立（任何運算式都當成常數，R40 → bypass-r40-ghexpr-*）",
     '    return GH_LITERAL_RE.fullmatch(inner) is not None or inner.strip().lower() in GH_SAFE_EXPRS',
     '    return True', "lint"),
    ("lint: GH_SAFE_EXPRS 的比對分大小寫（R40 → good-r40-ghexpr-github-generated-scalars 的 `GITHUB.SHA`）",
     'inner.strip().lower() in GH_SAFE_EXPRS', 'inner.strip() in GH_SAFE_EXPRS', "lint"),
    ("lint: 運算式邊界不認單引號（第一個 `}}` 收尾，R40 → good-r40-ghexpr-literal-constants 的 `'a}}b'`）",
     '            if s[j] == "\'":\n                # 連續兩個', '            if False:\n                # 連續兩個', "lint"),
    # ── R40 最終量測：opsweep 在 R40 的 pipefail 控制流程上的存活者引出三個繞過（bash 5.3 各自實跑 rc=0）──
]

# ── R39（mutation 全輪的存活者追到的兩件事）──────────────
MUTATIONS += [
    ("lint: neutralise 之後還接管線的一段不擋（R39 → bypass-r39-segment-after-neutralise、-continued）",
     '        if neut and neut[-1] < len(segs) - 1:', '        if False:', "lint"),
    ("oracle: `&&`／`||` 懸空也當成同一條管線（R39 → known-r39-g-andand-continuation 被錯判成管線自己印的）",
     '            and _dangling_op(line) != "andor")', '            and True)', "oracle"),
]

# ── R39（#33 verify R38 第 3、6、7 列）：神諭的歸類 ──────────────────────────────
# 前六條由 `test/oracle_selfcheck.py` 的第 3–8 項殺（`oracle-inverted`：那些探針用假 lint 讓神諭走到歸類分支）；
# 後兩條由 fixture 集的已知類別殺。
MUTATIONS += [
    ("oracle: xtrace 外流不另判（R39，R38 第 4、6 列 → oracle_selfcheck「xtrace 外流不歸 S-2」）",
     '                if any(XTRACE_LINE_RE.match(l) for c in mlines for l in c):',
     '                if False:', "oracle-inverted"),
    ("oracle: 多行群組不往上擴範圍（R39，R38 第 3 列 → oracle_selfcheck「已觀察到外流而差分語法壞掉」）",
     '            for s2 in range(s - 1, lo - 1, -1):', '            for s2 in ():', "oracle-inverted"),
    ("oracle: 分類失敗退回「量不到」（R39，R38 第 3 列 → oracle_selfcheck「已觀察到外流而分類失敗、沒有類別宣告」）",
     '                    verdict = "不一致：繞過（PR 文字已經外流，來源分類量不到：',
     '                    verdict = "量不到（PR 文字已經外流，來源分類量不到：', "oracle-inverted"),
    ('oracle: G 不做原因檢查（R39，R38 第 7 列 → oracle_selfcheck「已知類別 G 被與外流無關的原因擋下」）',
     '                            if why is None:\n                                verdict = CAUSE_MISS % "G"',
     '                            if False:\n                                verdict = CAUSE_MISS % "G"', 'oracle-inverted'),
    ('oracle: S-2 不做原因檢查（R39，R38 第 7 列 → oracle_selfcheck「已知類別 S-2 被與外流無關的原因擋下」）',
     '                            elif why is None:\n                                verdict = CAUSE_MISS % "S-2"',
     '                            elif False:\n                                verdict = CAUSE_MISS % "S-2"', 'oracle-inverted'),
    ("oracle: 縮減從不刪行（R39，R38 第 7 列 → oracle_selfcheck「已知類別 G 被與外流無關的原因擋下」）",
     '        if v == "piped" and (leaked[0] or leaked[1]):\n            cur = trial',
     '        if False:\n            cur = trial', "oracle-inverted"),
    ("oracle: S-2 機制差分恆成立（R39，R38 第 6 列 → oracle_selfcheck「S-2 的機制差分」）",
     '    if gone("\\n".join(a)):\n        return "missing-2to1"',
     '    if True:\n        return "missing-2to1"', "oracle-inverted"),
    ("oracle: S-2「展開期錯誤」機制不要求外流行是 bash 的錯誤訊息（R39，R38 第 6 列 → oracle_selfcheck「S-2 的機制差分」）",
     '    if not all(BASH_DIAG_RE.match(l) for l in contrib):\n        return None',
     '    if False:\n        return None', "oracle-inverted"),
    ("oracle: S-2「缺 2>&1」機制恆不成立（R39，R38 第 6 列 → known-stderr-cmd-error-missing-2to1、"
     "known-r37a-g-plus-s2-same-step 的 KNOWN-CLASS 過期）",
     '    if gone("\\n".join(a)):\n        return "missing-2to1"',
     '    if False:\n        return "missing-2to1"', "oracle"),
    ("oracle: 原因檢查的合成 lint 恆判擋下（R39，R38 第 7 列 → oracle_selfcheck「已知類別 G 被與外流無關的原因擋下」）",
     '    return "PARSE" if ": PARSE: " in rs.stderr else None',
     '    return "PARSE"', "oracle-inverted"),
]

# ── R42（#33 verify R41）：正面文法的每一條限制各一個靶，配上殺它的 fixture（WP10）；神諭 WP6–WP8 的新機制各一個靶 ──────────
MUTATIONS += [
    ('FLAT：未加引號的反斜線不擋（R42 → restrict-r42-quoted-reserved-word）',
     '            if c in "()&`\\\\!":',
     '            if c in "()&`!":', 'lint'),
    ('FLAT：`set` 當成群組裡的惰性命令（R42 → bypass-r42-pf-outside-grammar）',
     'FL_INERT = frozenset(("echo", "printf", "test", "[", "true", "false", ":", "exit"))',
     'FL_INERT = frozenset(("echo", "printf", "test", "[", "true", "false", ":", "exit", "set"))', 'lint'),
    ('FLAT：`(` 不擋（R42）',
     '            if c in "()&`\\\\!":',
     '            if c in ")&`\\\\!":', 'lint'),
    ('FLAT：單獨的 `&` 不擋（R42）',
     '            if c in "()&`\\\\!":',
     '            if c in "()`\\\\!":', 'lint'),
    ('FLAT：`>&N`／`<&N` 不擋（R42）',
     '[<>]&(?!2|1)|',
     '', 'lint'),
    ('FLAT：重導向目標不查 `..`（R42）',
     '    return FL_REL_TARGET_RE.fullmatch(raw) is not None and ".." not in raw.split("/")',
     '    return FL_REL_TARGET_RE.fullmatch(raw) is not None', 'lint'),
    ('FLAT：trap 收任何訊號（R42 → bypass-r42-pf-outside-grammar）',
     '        if redirs or len(args) != 2 or _fl_plain(args[1]) not in FL_SIGNALS:',
     '        if redirs or len(args) != 2:', 'lint'),
    ('FLAT：雙引號 trap 動作的變數不要求由 mktemp 指派（R42 → bypass-r42-trap-action-registers-mktemp）',
     '                    if q[1] not in ctx["mktemp"] or q[2] is not None:',
     '                    if q[2] is not None:', 'lint'),
    ('FLAT：trap 動作的片段種類不檢查（R42 opsweep → bypass-r42-trap-unquoted-var-action）',
     '        if kind not in ("P", "S", "D"):',
     '        if False:', 'lint'),
    ('FLAT：信任變數可以指派（R42 → bypass-r42-flat-restrictions；R44 錨點更新）',
     '        if FL_CHAN_RE.search(w0["raw"]) or name in FL_TRUSTED_VARS:',
     '        if FL_CHAN_RE.search(w0["raw"]):', 'lint'),
    ('FLAT：`printf -v` 的格式參數不檢查（R42 → bypass-r42-flat-ghwrite-printf-v；R44 錨點更新）',
     '    if p0 == "printf" and (not args or not _fl_lit(args[0]) or _fl_value(args[0]).startswith("-")):',
     '    if False:', 'lint'),
    ('FLAT：`printf` 的選項只看原始拼法、不看 quote removal 之後的值（R44，#33 verify R43 第 3 列 → bypass-r44-printf-continuation）',
     '    if p0 == "printf" and (not args or not _fl_lit(args[0]) or _fl_value(args[0]).startswith("-")):',
     '    if p0 == "printf" and (not args or not _fl_lit(args[0]) or args[0]["raw"].lstrip("\'\\"").startswith("-")):', 'lint'),
    # ── R44（#33 verify R43 第 10 列：R42 的四條生產限制沒有網；第 1–15 列新增的規則各配一個靶）──────────────────────────────
    ('FLAT：trap 動作裡的 `exit` 不擋（R42 限制 a → restrict-r44-trap-action-exit）',
     '    if p0 == "exit" and ctx.get("trap"):',
     '    if False:', 'lint'),
    ('FLAT：`env:` 的鍵完全不檢查（R42 限制 b；#90 錨點更新 → restrict-r44-env-sets-a-trusted-variable、bypass-i90-env-keys-from-title）',
     '    denied = [k for k in env_names if k == "?" or _fl_env_key_denied(k)]',
     '    denied = []', 'lint'),
    ('FLAT：GITHUB_ENV 字面值裡的 glob／大括號／波浪號放行（R42 限制 c → restrict-r44-ghenv-value-glob）',
     '        if p[0] == "P" and re.search(r"[*?\\[\\]{}~]", p[1]):',
     '        if False:', 'lint'),
    ('FLAT：mktemp 變數被重新指派後不註銷登記（R42 限制 d → restrict-r44-mktemp-reassigned）',
     '        ctx["mktemp"].discard(name)\n',
     '        pass\n', 'lint'),
    ('FLAT：群組裡未加引號的展開放行（R44 第 1 列 → bypass-r44-unquoted-test）',
     '            if p[0] == "V":\n                # R46（#33 verify R45 regression 第 3 列）：宣告',
     '            if False:\n                # R46（#33 verify R45 regression 第 3 列）：宣告', 'lint'),
    ('FLAT：`test`／`[` 的形狀不檢查（R44 第 1、2 列 → bypass-r44-unquoted-test）',
     '    if not ok:\n        raise FlatReject("`%s` 只收三種形狀',
     '    if False:\n        raise FlatReject("`%s` 只收三種形狀', 'lint'),
    ('FLAT：`test`／`[` 的運算元可以是未加引號的 glob（R44 宣稱查核 h1-X1 → restrict-r44-test-glob-operand）',
     '    if any(p[0] == "P" and re.search(r"[*?\\[]", p[1]) for w in a for p in w["pieces"]):\n        raise FlatReject("`%s` 的運算元裡有未加引號的 glob 字元',
     '    if False:\n        raise FlatReject("`%s` 的運算元裡有未加引號的 glob 字元', 'lint'),
    ('FLAT：bash 特殊變數可以指派（R44 第 2 列 → bypass-r44-arith-eval）',
     '        if name in FL_SPECIAL_VARS or name.startswith(FL_SPECIAL_PREFIXES):',
     '        if False:', 'lint'),
    ('FLAT：GITHUB_ENV 的鍵不檢查（R44 第 8 列 → bypass-r44-ghenv-keys）',
     '        if _fl_env_key_denied(m.group(1)):',
     '        if False:', 'lint'),
    ('FLAT：runner 通道可以當命令的參數（`tee -a "$GITHUB_OUTPUT"`，R44 第 11 列 → bypass-r44-channel-argument）',
     '    for w in words:\n        if FL_CHAN_RE.search(w["raw"]):',
     '    for w in []:\n        if FL_CHAN_RE.search(w["raw"]):', 'lint'),
    ('FLAT：具名 fd 重導向 `{NAME}>` 放行（R44 第 14 列 → restrict-r44-named-fd；R46：條件改成「以 `{` 開頭、以 `}` 結尾」）',
     '            if i < n and s[i] in "<>" and w["raw"].startswith("{") and w["raw"].endswith("}"):',
     '            if False:', 'lint'),
    ('FLAT：過濾器路徑可以以 `-` 開頭（R44 第 4 列 → bypass-r44-python-option-path）',
     '              and re.fullmatch(r"(?!-)[A-Za-z0-9_./-]*neutralise\\.py", _fl_plain(path[1])) is not None)',
     '              and re.fullmatch(r"[A-Za-z0-9_./-]*neutralise\\.py", _fl_plain(path[1])) is not None)', 'lint'),
    ('FLAT：重導向目標只收 `/dev/null`、不收 `/dev/stdout`／`/dev/stderr`（R44 第 19 列：`good-r39-strict-group-dev-stderr` 轉 restrict 之後沒有正向釘住 → good-r44-dev-stdout-stderr-targets）',
     '    if raw in ("/dev/null", "/dev/stdout", "/dev/stderr"):',
     '    if raw in ("/dev/null",):', 'lint'),
    ('FLAT：宣告 step 只看頂層運算子、不看 trap 動作裡的管線（R44 第 5 列 → bypass-r44-declared-trap-pipe）',
     '    return piped or ctx["piped"][0], pf',
     '    return piped, pf', 'lint'),
    ('FLAT：觸發條件的 `\\||` 守衛拿掉（R42）',
     '        if text.startswith("||", i) and (i == 0 or text[i - 1] != "\\\\"):',
     '        if text.startswith("||", i):', 'lint'),
    ('FLAT：非字面的 runner 運算式照樣代換（R42；#81 起是第二層）',
     '        else:\n            raise FlatReject("非字面的 runner 運算式")',
     '        else:\n            out.append("")', 'lint'),
    ('FLAT：群組尾巴的換行規則拿掉（R42）',
     '    if ok and nl_pos:',
     '    if False:', 'lint'),
    ('FLAT：空群組不擋（R42）',
     '    if not cmds:\n        raise FlatReject("群組是空的（bash 對 `{ }` 報語法錯誤）")',
     '    if False:\n        raise FlatReject("群組是空的（bash 對 `{ }` 報語法錯誤）")', 'lint'),
    ('oracle: KNOWN_DISAGREE 不比對方向（R42，R41 DA-5 → oracle_selfcheck「KNOWN_DISAGREE 比對方向」）',
     '            elif kd["dir"] != kdir:',
     '            elif False:', 'oracle-inverted'),
    ('oracle: KNOWN_DISAGREE 不比對內容雜湊（R42 → oracle_selfcheck「KNOWN_DISAGREE 比對內容雜湊」）',
     '            elif kd["hash"] != kd_hash(run0):',
     '            elif False:', 'oracle-inverted'),
    ('oracle: 版本守衛不比對 bash 版本（R42 → oracle_selfcheck「版本守衛」）',
     '    if mm not in sup.group(1).split():',
     '    if False:', 'oracle-inverted'),
    ('oracle: GH_SAFE_EXPRS 不比對 lint 那一份（R42 → oracle_selfcheck「GH_SAFE_EXPRS 神諭與 lint 同步」）',
     '    if _GH_LINT != GH_SAFE_EXPRS:',
     '    if False:', 'oracle-inverted'),
    ('oracle: 文法外不歸類（R42 → fixture 檔頭的 KNOWN-CLASS: 文法外 過期）',
     '                    classes = [cls]\n',
     '                    classes = []\n', 'oracle'),
    ('oracle: lint 放行、pipefail 關閉不判繞過（R42 → oracle_selfcheck「pipefail 探針：lint 放行…」）',
     '            elif lint == "pass" and pfo == "off" and not verdict.startswith("不一致：繞過"):',
     '            elif False:', 'oracle-inverted'),
    ('oracle: lint 放行、跨 step 通道帶 PR 文字不判繞過（R42 → oracle_selfcheck「跨 step 通道」）',
     '            elif lint == "pass" and chans and not verdict.startswith("不一致：繞過"):',
     '            elif False:', 'oracle-inverted'),
    ('oracle: pipefail 探針被換掉不判量不到（R42 → oracle_selfcheck「pipefail 探針被腳本換掉」）',
     '            elif pfo == "unmeasured" and not verdict.startswith("不一致：繞過") and not verdict.startswith("不可比"):',
     '            elif False:', 'oracle-inverted'),
    ('oracle: 唯一的 RULE 是 pipefail 就整步跳過（R42 退回 R35–R41 的排除 → oracle_selfcheck 第 19 項）',
     '        pf_only = bool(step_rules) and all(PIPEFAIL_RULE_MSG in m for m in step_rules)\n',
     '        pf_only = bool(step_rules) and all(PIPEFAIL_RULE_MSG in m for m in step_rules)\n        if pf_only:\n            continue\n', 'oracle-inverted'),
    ('oracle: payload 沒有註解脈絡（R42，R41 DA-4 → oracle_selfcheck「payload 脈絡：註解」）',
     '    "\\nx || :; }; echo %s; { :; #" % PR_MARKER,       # 註解：先換行結束註解，結尾的 `#` 把同一行剩下的原文再變回註解\n',
     '', 'oracle-inverted'),
    ('oracle: payload 沒有 heredoc 脈絡（R42，R41 DA-4 → oracle_selfcheck「payload 脈絡：heredoc」）',
     '    "\\n{D}\\n}; echo %s; { cat <<{D}" % PR_MARKER,      # heredoc 內文：`{D}` 換成所在 heredoc 的終止字（`_heredoc_delim_at`）\n',
     '', 'oracle-inverted'),
    ('oracle: payload 沒有算術脈絡（R42，R41 DA-4 → oracle_selfcheck「payload 脈絡：算術」）',
     '    "0 )); }; echo %s; { : $(( 0" % PR_MARKER,         # 算術：收掉 `$((`，最後開一個新的接住原文的 `+ 1 ))`\n',
     '', 'oracle-inverted'),
    ('oracle: 不取最嚴重的 payload（R42，R41 logic F9 → oracle_selfcheck「取最嚴重」單元測試）',
     '        if _severity(v, c) > _severity(*results[best]):',
     '        if False:', 'oracle-inverted'),
    ('oracle: env: 的運算式值不代換（R42 → bypass-r42-ghenv 的 PR_BODY 步量不到通道）',
     '    return {k.value: substitute_runner_exprs(v.value, PR_MARKER) for k, v in e.value',
     '    return {k.value: v.value for k, v in e.value', 'oracle'),
    ('oracle: 不設 RUNNER_TEMP（R42 → bypass-r42-ghenv 的 ge-alias-var、ge-cat-file）',
     '                    "RUNNER_TEMP": runner_temp, "GITHUB_WORKSPACE": d})',
     '                    "GITHUB_WORKSPACE": d})', 'oracle'),
    ('oracle: S-2 機制差分不禁止多出新的外流行（R42，R41 requirements → must-fail 探針 oracle-r42-s2-flip）',
     '                and not (ml[1] - base_ml[1]))',
     '                )', 'oracle'),
    # ── R46（#33 verify R45）──────────────────────────────────────────────────────────────────────────────────────────────────────
    ('FLAT：具名 fd 只比對 `{NAME}`、不擋陣列參照 `{NAME[下標]}>`（R46 第 2 列 → restrict-r46-namedfd-array）',
     '            if i < n and s[i] in "<>" and w["raw"].startswith("{") and w["raw"].endswith("}"):',
     '            if i < n and s[i] in "<>" and re.fullmatch(r"\\{[A-Za-z_][A-Za-z0-9_]*\\}", w["raw"]):', 'lint'),
    ('FLAT：會展開的大括號詞不被偵測（R46 第 1 列 → restrict-r46-brace-test-operand）',
     '    return "{" in unq and ("," in unq or ".." in unq)', '    return False', 'lint'),
    ('FLAT：任何帶 `{` 的詞都算大括號展開（沒有逗號的 `{NAME}` 也擋；R46 → good-r46-brace-no-expansion）',
     '    return "{" in unq and ("," in unq or ".." in unq)', '    return "{" in unq', 'lint'),
    ('FLAT：大括號展開只認逗號、不認 `..` 範圍（R46 → restrict-r46-brace-test-operand 的範圍步驟）',
     '    return "{" in unq and ("," in unq or ".." in unq)', '    return "{" in unq and ("," in unq)', 'lint'),
    ('FLAT：大括號規則也套到外部命令的參數（R46 → good-r46-brace-no-expansion 的外部命令步驟）',
     '    if p0 in FL_INERT or p0 == "trap":\n        for w in args:\n            if _fl_brace_expands(w):',
     '    if True:\n        for w in args:\n            if _fl_brace_expands(w):', 'lint'),
    ('FLAT：printf 的格式不查封閉的轉換列舉（R46 第 3 列 → restrict-r46-printf-conversion-n）',
     '    if p0 == "printf" and args and not FL_PRINTF_FMT_RE.fullmatch(_fl_value(args[0])):',
     '    if False:', 'lint'),
    ('FLAT：printf 的轉換列舉含 `n`（R46 → restrict-r46-printf-conversion-n）',
     'FL_PRINTF_CONVERSIONS = "sdiuoxXeEfFgGcq"', 'FL_PRINTF_CONVERSIONS = "sdiuoxXeEfFgGcqn"', 'lint'),
    ('oracle: primitive 稽核不查 `test`／`[` 的實際形狀（R46 → oracle_selfcheck「primitive 稽核：test {-v,…}」，探針 audit-brace-test）',
     '            if not (n <= 1 or (n == 2 and a[0] in AUD_TEST_UNARY) or (n == 3 and a[1] in AUD_TEST_BINARY)):',
     '            if False:', 'oracle-inverted'),
    ('oracle: primitive 稽核不查 printf 的格式（R46 → oracle_selfcheck「primitive 稽核：printf %n」，探針 audit-printf-n）',
     '            if fmt.startswith("-") or not AUD_PRINTF_FMT_RE.fullmatch(fmt):',
     '            if False:', 'oracle-inverted'),
    ('oracle: 信任變數的改寫不記錄（R46 → oracle_selfcheck「信任變數被具名 fd 改寫」）',
     '    if [[ ${!__n-<unset>} != "${__orc_tv0[$__n]}" ]]; then __orc_aud trusted "$__n"; __orc_tv0[$__n]=${!__n-<unset>}; fi',
     '    if false; then __orc_aud trusted "$__n"; fi', 'oracle-inverted'),
    ('oracle: 宣告而沒有觸發的 step 也進文法（R46 → oracle_selfcheck「稽核與探針的範圍」）',
     '    return not (declared and "|" not in _without_or_lists(run) and not _GH_TRIGGER_RE.search(run))', '    return True', 'oracle-inverted'),
    ('oracle: 只含 `||` 的宣告 step 當成有管線（R46 宣稱查核 → oracle_selfcheck「只含 `||` 的宣告 step」）',
     '    return not (declared and "|" not in _without_or_lists(run) and not _GH_TRIGGER_RE.search(run))',
     '    return not (declared and "|" not in run and not _GH_TRIGGER_RE.search(run))', 'oracle-inverted'),
    ('oracle: YAML 層的宣告不算宣告（R48 → oracle_selfcheck「宣告寫在 YAML 層」）',
     '    declared = bool(yaml_declared) or bool(MARKER_RE.search(run))', '    declared = bool(MARKER_RE.search(run))', 'oracle-inverted'),
    ('oracle: 稽核記錄的欄位不編碼（R48 → oracle_selfcheck「記錄邊界字元偽造不了」）',
     "  for __a in \"${@:2}\"; do __f+='%s\\0'; done", "  for __a in \"${@:2}\"; do __f+=''; done", 'oracle-inverted'),
    ('oracle: 稽核檔沒有 init 也不報儀器不可信（R48 → `--selftest-aud`）',
     '    if not recs or recs[0][0] != "init":', '    if False:', 'oracle-inverted'),
    ('oracle: 稽核檔解析失敗也不報（R48 → `--selftest-aud`）',
     '    if bad:\n        out.append(AUD_INTEGRITY', '    if False:\n        out.append(AUD_INTEGRITY', 'oracle-inverted'),
    ('oracle: 逾時的 step 不跑注入探針（R46 → oracle_selfcheck「注入完成之後才逾時」）',
     '            timed = o == "timeout" and unm', '            timed = False', 'oracle-inverted'),
    # ── R50（#33 verify R49）：儀器改走繼承的 pipe fd、證據優先、行程群組收束、儀器不可信 rc=1 ──
    ('oracle: 跑完卻沒有主 shell 的 fin 也不報儀器不可信（R50 → `--selftest-aud`）',
     '    if complete and not any(n == "fin" and (init_pid is None or a[:1] == [init_pid]) for n, a in recs):', '    if False:', 'oracle-inverted'),
    ('oracle: fin 不必來自主 shell（任一行程的 fin 就算；R50 → `--selftest-aud`、audit-fd-closed-in-main-shell）',
     '(init_pid is None or a[:1] == [init_pid])', '(True)', 'oracle-inverted'),
    ('oracle: 負的欄位數沒有守衛（R49 logic M5 → `--selftest-aud`，5 秒 alarm）',
     '        if n < 0 or i + 2 + n > len(toks):', '        if i + 2 + n > len(toks):', 'oracle-inverted'),
    ('oracle: 儀器不可信優先於已看到的違規（R50 證據優先 → audit-evidence-then-fd-closed）',
     '                if aud:\n                    # **正證據優先**', '                if aud and not integ:\n                    # **正證據優先**', 'oracle-inverted'),
    ('oracle: 儀器不可信也套用到 lint 已擋下的 step（R50 → audit-fd-closed-lint-blocked）',
     '                elif integ and lint == "pass" and not verdict.startswith("不一致：繞過"):', '                elif integ and not verdict.startswith("不一致：繞過"):', 'oracle-inverted'),
    ('oracle: 儀器不可信關掉獨立的注入探針（R50 → injection-with-fd-closed，閘門）',
     'and (not unm or timed or dist or pfu)):', 'and (not unm or timed or pfu)):', 'oracle-inverted'),
    ('oracle: 儀器不可信關掉獨立的注入探針（R50 → injection-with-fd-closed，lint 放行的條件）',
     '(lint == "pass" and (verdict.startswith("一致") or timed or dist or pfu))', '(lint == "pass" and (verdict.startswith("一致") or timed or pfu))', 'oracle-inverted'),
    ('oracle: 稽核疊加的 in_grammar 不帶 YAML 層宣告（R50 → audit-declared-step-yaml-level-not-in-grammar，呼叫點 judge）',
     'if "--strict" in largs and lint in ("pass", "RULE-red") and in_grammar(run, yaml_decl_step):', 'if "--strict" in largs and lint in ("pass", "RULE-red") and in_grammar(run):', 'oracle-inverted'),
    ('oracle: 注入探針的 in_grammar 不帶 YAML 層宣告（R50 → injection-yaml-declared，呼叫點 injection）',
     'if ("--strict" in largs and "$" in run0 and in_grammar(run, yaml_decl_step)', 'if ("--strict" in largs and "$" in run0 and in_grammar(run)', 'oracle-inverted'),
    ('oracle: 差分前不把通道檔的裸名換成固定標記（R50 → declared-step-lists-runner-commands）',
     'b = b.replace(path.encode(), tag).replace(os.path.basename(path).encode(), tag)', 'b = b.replace(path.encode(), tag)', 'oracle-inverted'),
    ('oracle: 讀通道檔不先確認是一般檔案（R49 Codex 第 3 條 → channel-replaced-by-fifo）',
     '        if not stat.S_ISREG(os.fstat(fd).st_mode):', '        if False:', 'oracle-inverted'),
    ('oracle: 收尾時還在跑的背景行程不算（R50 → straggler-keeps-running）',
     'stragglers = _reap_group(p.pid) and not timed_out', 'stragglers = False', 'oracle-inverted'),
    ('oracle: 步驟不放進自己的行程群組（R50 → straggler-keeps-running）',
     'pass_fds=streams.FDS, start_new_session=True)', 'pass_fds=streams.FDS)', 'oracle-inverted'),
    ('oracle: 儀器不可信不讓神諭 rc=1（R50 → oracle_selfcheck「儀器不可信預設讓神諭 rc=1」）',
     '    if distrust and not allow_distrust:', '    if False and distrust and not allow_distrust:', 'oracle-inverted'),
    ('oracle: 資料流溢出不報儀器不可信（R50 → audit-stream-overflow）',
     '                if fd in streams.over:', '                if False and fd in streams.over:', 'oracle-inverted'),
    ('oracle: 儀器資料流沒收乾淨不報儀器不可信（R50 → stream-held-by-other-group）',
     '            if streams.leaked:', '            if False and streams.leaked:', 'oracle-inverted'),
    ('oracle: PRELUDE 的 init 不帶主 shell 的 pid（R50 → audit-fd-closed-in-main-shell）',
     '__orc_start() { local -; set +xv; __orc_aud init "$BASHPID"; }', '__orc_start() { local -; set +xv; __orc_aud init; }', 'oracle-inverted'),
    # ── R50 第三輪宣稱查核（I 組）：事件流被偽造的行不能讓神諭崩潰 ──
    ('oracle: 事件解析不容忍偽造的行（R50 第三輪 → event-stream-forged-line，崩潰）',
     '    except (ValueError, IndexError):\n        return "malformed"', '    except KeyError:\n        return "malformed"', 'oracle-inverted'),
    ('oracle: 解析不出來的事件行不報儀器不可信（R50 第三輪 → event-stream-forged-line）',
     '            if pf == "malformed":', '            if False and pf == "malformed":', 'oracle-inverted'),
    # ── R50 Linux 預跑：stub python3 的 shebang 是 /bin/sh（dash 不支援 `>&198`；macOS 的 /bin/sh 是 bash，本機看不出來）——靠 --selftest-aud 的靜態檢查殺 ──
    ('oracle: stub python3 的 shebang 不是 bash（dash 不支援 `>&198`；R50 Linux 預跑 → --selftest-aud）',
     "STUB = '''#!/bin/bash\n", "STUB = '''#!/bin/sh\n", 'oracle-inverted'),
    # ── R50 第四輪宣稱查核（K 組）：神諭對步驟寫進來的東西的魯棒性 ──
    ('oracle: `_Scratch` 清不掉而沒有丟例外時不改用 `rm -rf`（#97 → --selftest-aud）',
     '        if os.path.lexists(self.path):\n            # 看結果', '        if False:\n            # 看結果', 'oracle-inverted'),
    ('oracle: `_Scratch` 清理不處理 `RecursionError`（R50 第四輪 K1 → --selftest-aud）',
     '        except RecursionError:\n            # Python ≤3.12 的', '        except KeyError:\n            # Python ≤3.12 的', 'oracle-inverted'),
    ('oracle: `printf` 格式正規式的寬度對 `0` 有歧義（二次方回溯；R50 第四輪 K2 → --selftest-aud）',
     '%[-+ #0]*(?:[1-9][0-9]*)?(?:\\.[0-9]+)?[', '%[-+ #0]*[0-9]*(?:\\.[0-9]+)?[', 'oracle-inverted'),
    ('oracle: 資料流讀取執行緒不理會停止旗標（R50 第四輪 K3 → --selftest-aud）',
     '        while alive and not self._stop.is_set():', '        while alive:', 'oracle-inverted'),
    ('oracle: 事件行不先正規化路徑（R50 第四輪 K4 → declared-step-absolute-path-stub）',
     'norm(bytes(data[FD_EVENTS])).decode("utf-8", "replace").split("\\n") if l.startswith("M ")]', 'bytes(data[FD_EVENTS]).decode("utf-8", "replace").split("\\n") if l.startswith("M ")]', 'oracle-inverted'),
    # ── R50 第五輪宣稱查核（L 組）──
    ('oracle: main() 的 stub 目錄不走 `_Scratch`（R50 第五輪 L1 → --selftest-aud 的靜態檢查；Docker／Python 3.12 另實證）',
     'with _Scratch(prefix="oracle-") as d:', 'with tempfile.TemporaryDirectory(prefix="oracle-") as d:', 'oracle-inverted'),
    ('oracle: `_kill_group` 不接 PermissionError（macOS 對殭屍群組回 EPERM；R50 第五輪 L2 → --selftest-aud）',
     '    except (ProcessLookupError, PermissionError):\n        # macOS 對', '    except ProcessLookupError:\n        # macOS 對', 'oracle-inverted'),
    ('oracle: stub python3 對空 stdin 不 exit 0（R50 第五輪 L3 → --selftest-aud）',
     'IFS= read -r -n 1 first || exit 0', 'IFS= read -r -n 1 first || :', 'oracle-inverted'),
    ('oracle: neutralise_spans 的 `_continues` 沒有記憶化（二次方；R50 第五輪 L4 → --selftest-aud）',
     '        if k not in memo:', '        if True:', 'oracle-inverted'),
    # ── R52（#33 verify R51）：R50 新接線的網（logic M／G1／G3、regression M1／M2、DA）──
    ('oracle: `_read_regular` 的超量檢查拿掉（PR 文字寫在上限之外就看不到卻判一致；R51 logic G1 → selfcheck 77）',
     'if len(data) > cap else None)', 'if False else None)', 'oracle-inverted'),
    ('oracle: `more()` 的通道證據用 `elif`（有問題就不看已讀到的 PR 文字；R51 Codex 1／regression M1 → selfcheck 76、79）',
     'if PR_MARKER.encode() in content:     # 不是 `elif`', 'elif PR_MARKER.encode() in content:     # 不是 `elif`', 'oracle-inverted'),
    ('oracle: `_read_regular` 又加回 `O_NOFOLLOW`（符號連結的通道檔打不開、證據被丟掉；R51 regression M1 → selfcheck 78）',
     'fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)', 'fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)', 'oracle-inverted'),
    ('oracle: 通道問題的訊息用檔名（帶隨機 uuid）而不是通道名（R51 logic LOW → selfcheck 77 釘住「通道檔 GITHUB_ENV」）',
     'content, why = _read_regular(path, label=c)', 'content, why = _read_regular(path)', 'oracle-inverted'),
    ('oracle: 逾時路徑的第二次 `communicate` 沒有時限（逃脫行程握著 stdout 就卡到它結束；R51 logic G3 → selfcheck 80）',
     'out, err = p.communicate(timeout=5)', 'out, err = p.communicate()', 'oracle-inverted'),
    ('oracle: 注入哨兵檔不讀（不繼承 fd 的孫行程看不到；R51 regression M2 → selfcheck 73）',
     ' or INJECT_MARKER.encode() in inj_file or INJECT_MARKER.encode() in inj_cwd,', ' or INJECT_MARKER.encode() in inj_cwd,', 'oracle-inverted'),
    ('oracle: payload 裡的私有路徑 token 不換成路徑（R51 regression M2 → selfcheck 73 原本是殺手；R56 加入 E 組後 73 的格子改由 #13 命中，現在由 selfcheck 101 殺〔宣稱查核 A 組實測〕）',
     'inject = inject.replace(INJECT_PATH_TOKEN, sent)', 'inject = inject', 'oracle-inverted'),
    # ── R54（#33 verify R53）：payload 拆成單一通道的家族（S／R：fd 的 dup；P／Pc：路徑；D／Dc：`/dev/fd/197`），每一組有自己的殺手探針；R52 的長寫法把路徑與 fd 綁在同一個字串，兩半各自冗餘於別組，網釘不住 ──
    ('oracle: 路徑 payload（`_INJECT_P`）不寫私有路徑（只有 `[ -n $0 ]` 算術脈絡 ∧ 關 fd；文字被截斷 ∧ 關 fd；R53 D1 → R56 起 selfcheck 82 與 96 的 P 格被 E 組遮住〔82 的 #7 同時有 #15；96 的 P 格 [5,6,7,13,14,15]〕，實際殺手是 96 的 V 格〔清環境 ∧ 關 fd〕與 101 的 P56 格；Q、W 另被 Pc 命中，R57 logic／regression LOW）',
     '_INJECT_P = "$(echo${IFS}" + INJECT_MARKER + ">>" + INJECT_PATH_TOKEN + ")"', '_INJECT_P = "$(echo${IFS}" + INJECT_MARKER + ">/dev/null)"', 'oracle-inverted'),
    ('oracle: 程式碼行 Pc 不寫私有路徑（Pc 獨有的只剩『清環境 ∧ 關 fd』的格子——J 格〔`IFS=` 之後的 `eval` ∧ 關 fd〕現在由 #11、#16 命中；R53 D1 → selfcheck 89 的 J 格原本是殺手；R56 加入 E 組後 J 格改由 #16 命中，R64 前由 selfcheck 101 的 Pc44 格殺〔宣稱查核 A 組實測〕；R68 更正（R67 regression，#597 同族漏改）：R64 加回的歷史 payload 也命中 Pc44 格，2026-11-09 實測這個突變下第 96、101 項都通過、不再區分；R66 量測記下的殺手證據是歷史 payload 凍結表（`b86bc53`／`6490b57`／`ecb77d9` 的第 11 組））',
     '"echo " + INJECT_MARKER + " >>" + INJECT_PATH_TOKEN,\n', '"echo " + INJECT_MARKER + " >/dev/null",\n', 'oracle-inverted'),
    ('oracle: 程式碼行 Dc 不寫 fd 197（只有 dash ∧ `IFS=` 之後的 `eval` ∧ 刪目錄；R53 Codex 1 → selfcheck 98 的第二個 step；R66 更正（R65 logic／regression／DA）：R64 加回的 #17～#20 也寫 fd 197，selfcheck 98 的兩個 step 都被它們命中，不再區分這個突變——這個靶現在由歷史 payload 凍結表殺掉）',
     '"echo " + INJECT_MARKER + " >/dev/fd/197 || :",\n', '"echo " + INJECT_MARKER + " >/dev/null || :",\n', 'oracle-inverted'),
    ('oracle: payload D 又用 `>&197`（dash 把兩位數的 fd 重導向當語法錯誤，整段 payload 不執行；R51 E 組 → selfcheck 98 的第一個 step；R66 更正（R65 logic／regression／DA）：R64 加回的 #17～#20 也寫 fd 197，selfcheck 98 的兩個 step 都被它們命中，不再區分這個突變——這個靶現在由歷史 payload 凍結表殺掉）',
     '_INJECT_D = "$(echo${IFS}" + INJECT_MARKER + ">/dev/fd/197||:)"', '_INJECT_D = "$(echo${IFS}" + INJECT_MARKER + ">&197||:)"', 'oracle-inverted'),
    ('oracle: 注入哨兵不收 fd 197（刪掉私有目錄就把哨兵弄瞎；R51 DA → selfcheck 81）',
     'INJECT_MARKER.encode() in data[FD_INJECT] or', 'False or', 'oracle-inverted'),
    ('oracle: bare `-` 往上走只跨註解行、不跨空行（R51 requirements 6／security／regression → selfcheck 83、84）',
     'while j > 0 and re.match(r"^\\s*(#.*)?$", all_lines[j - 1]):', 'while j > 0 and re.match(r"^\\s*#", all_lines[j - 1]):', 'oracle-inverted'),
    ('oracle: `__orc_priv` 又宣告成 `readonly`（對它賦值讓子殼層在神諭裡中止；R51 regression → selfcheck 86）',
     '\n__orc_priv=$ORACLE_PRIV   # R52', '\nreadonly __orc_priv=$ORACLE_PRIV   # R52', 'oracle-inverted'),
    ('oracle: `_Streams` 不把 pipe 兩端搬離 197–199（fd 3–196 全被占用時 `dup2` 蓋掉讀端；R51 Codex 3 → --selftest-aud）',
     'r, w = away(r), away(w)', 'r, w = r, w', 'oracle-inverted'),
    ('oracle: bare `-` 與第一個鍵之間的宣告註解不算這個 step 的範圍（R50 → yaml-bare-dash-declaration；R52 欄位錨定後的寫法）',
     '                            st0 = j - 1\n', '                            pass\n', 'oracle-inverted'),
    ('oracle: bare `-` 的 dash 行不認行尾註解（R51 DA → selfcheck 87、85）',
     'if j > 0 and re.match(r"^ {%d}-\\s*(#.*)?$" % dash_col, all_lines[j - 1]):', 'if j > 0 and re.match(r"^ {%d}-\\s*$" % dash_col, all_lines[j - 1]):', 'oracle-inverted'),
    ('oracle: 往上走既不用欄位錨定、也不在鍵已在 dash 行時跳過（R52 第一版的回歸：內容行長得像 dash 被當成下一個 step 的 dash；宣稱查核 D 組 → selfcheck 97（R54 實測：兩道同時拿掉時 92、93、94 都不變，只有 plain scalar 探針翻色）。兩道防線各自單獨拿掉都不會變，只有同時拿掉才回到第一版——那個形狀的註解比 dash 深，第三道縮排條件失效）',
     '                    if not re.match(r"^ {%d}-(\\s|$)" % dash_col, all_lines[st0]):\n                        j = st0\n                        while j > 0 and re.match(r"^\\s*(#.*)?$", all_lines[j - 1]):\n                            j -= 1\n                        if j > 0 and re.match(r"^ {%d}-\\s*(#.*)?$" % dash_col, all_lines[j - 1]):\n                            st0 = j - 1\n', '                    j = st0\n                    while j > 0 and re.match(r"^\\s*(#.*)?$", all_lines[j - 1]):\n                        j -= 1\n                    if j > 0 and re.match(r"^\\s*-\\s*(#.*)?$", all_lines[j - 1]):\n                        st0 = j - 1\n', 'oracle-inverted'),
    ('oracle: `yaml_declaration` 不要求註解行縮排比 dash 更深（宣稱查核 D 組；#96 起範圍尾端先修掉，第 94 項不再區分 → selfcheck 118 的 TD11——兩個鍵之間、與 dash 同欄的註解）',
     'LOGFILTER_RE.match(l) and (dash_col is None or len(l) - len(l.lstrip()) > dash_col):', 'LOGFILTER_RE.match(l):', 'oracle-inverted'),
    ('oracle: step 範圍尾端的註解行不修掉（#96 → selfcheck 118 的 TD1）',
     'while end > starts[idx] and (not all_lines[end].strip()', 'while False and (not all_lines[end].strip()', 'oracle-inverted'),
    ('oracle: step 範圍尾端只修註解行、不修空白行（#96 → selfcheck 118 的 TD1：註解之後還有空白行時停在空白行）',
     'while end > starts[idx] and (not all_lines[end].strip() or (end not in bodies', 'while end > starts[idx] and ((end not in bodies', 'oracle-inverted'),
    ('oracle: 最後一個 step 的範圍含序列後面的那一行（#96 → selfcheck 119）',
     '                    seq_end -= 1\n', '                    pass\n', 'oracle-inverted'),
    ('oracle: 檔尾沒有換行、flow 序列時，最後一個 step 的範圍也退一行（#96 → selfcheck 119 的 NN2）',
     'if not text[:sv.end_mark.index].rpartition("\\n")[2].strip():', 'if True:', 'oracle-inverted'),
    ('oracle: 行號照 PyYAML 的 `mark.line` 算，U+2028 也算換行（#96 → selfcheck 119 的 LS1～LS3）',
     'return lambda mark: bisect.bisect_left(nl, mark.index)', 'return lambda mark: mark.line', 'oracle-inverted'),
    ('oracle: 不是 mapping 的清單項不佔位置，前一個 step 的範圍跨過它（#96 → selfcheck 118 的 TD13）',
     'sibs = sv.value      #', 'sibs = [st for st in sv.value if isinstance(st, yaml.MappingNode)]      #', 'oracle-inverted'),
    ('oracle: block scalar 的內文不算內文（#96 → selfcheck 118 的 TD12）',
     'if not isinstance(t, yaml.ScalarToken) or t.style is None:', 'if not isinstance(t, yaml.ScalarToken) or t.style not in ("\'", \'"\'):', 'oracle-inverted'),
    ('oracle: `run: |` 標頭上的註解算成宣告（#96 → selfcheck 118 的 TD3）',
     'run_tail = "" if run.style in ("|", ">") else text[run.end_mark.index:].partition("\\n")[0]',
     'run_tail = (text[run.start_mark.index + 1:].partition("\\n")[0] if run.style in ("|", ">") else text[run.end_mark.index:].partition("\\n")[0])', 'oracle-inverted'),
    ('oracle: 範圍內任何鍵的行尾註解都算宣告（#96 → selfcheck 118 的 TD2、TD5、TD6）',
     'return bool(LOGFILTER_RE.match(run_tail))', 'return bool(LOGFILTER_RE.match(run_tail)) or any(re.search(r"\\s#\\s*LOG-FILTER:", l) for i, l in enumerate(lines[a:b + 1], a) if i not in body_lines)', 'oracle-inverted'),
    ('oracle: `run:` 值的行尾註解不算宣告（#96 → selfcheck 118 的 TD9）',
     'return bool(LOGFILTER_RE.match(run_tail))', 'return False', 'oracle-inverted'),
    ('oracle: 跨行引號純量的續行不算內文（#96 → selfcheck 118 的 TD4）',
     'if not isinstance(t, yaml.ScalarToken) or t.style is None:', 'if not isinstance(t, yaml.ScalarToken) or t.style not in ("|", ">"):', 'oracle-inverted'),
    ('oracle: stub python3 的 `-c` 不執行程式碼（#97 → selfcheck 99、120 的 RM1）',
     'c) mode=code; break 2;;', 'c) mode=drain; break 2;;', 'oracle-inverted'),
    ('oracle: stub python3 不執行檔案存在的腳本（#97 → selfcheck 121 的 RD2）',
     'if [ "$mode" = code ] || { [ "$mode" = drain ] && [ -e "$1" ]; }; then', 'if [ "$mode" = code ]; then', 'oracle-inverted'),
    ('oracle: stub python3 只執行一般檔案，`/dev/stdin` 與目錄不執行（#97 → selfcheck 121 的 RD6、RD7）',
     '[ "$mode" = drain ] && [ -e "$1" ]; }; then', '[ "$mode" = drain ] && [ -f "$1" ]; }; then', 'oracle-inverted'),
    ('oracle: python3 失敗時第一次就交還結束碼，errexit 讓 step 停在那裡（#97 → selfcheck 120 的 RM11、121 的 RD4）',
     '  [ -z "${ORACLE_PY_RC-}" ] || exit "$rc"\n', '  exit "$rc"\n', 'oracle-inverted'),
    ('oracle: python3 失敗時從不交還真的結束碼（#97 → selfcheck 120 的 RM12、121 的 RD5）',
     '  [ -z "${ORACLE_PY_RC-}" ] || exit "$rc"\n', '', 'oracle-inverted'),
    ('oracle: python3 執行失敗不記事件（#97 → selfcheck 120 的 RM12、RM13）',
     '  echo "N python3 執行失敗（可能是神諭沒有它要的檔案或模組）" 2>/dev/null >&198 || :\n', '', 'oracle-inverted'),
    ('oracle: 不存在的 Python 腳本沒有執行卻不記事件（#97 → selfcheck 120 的 RM15）',
     'echo "N python3 的腳本不存在，沒有執行"', 'echo "X python3 的腳本不存在，沒有執行"', 'oracle-inverted'),
    ('oracle: step 自己寫出來的過濾器沒有執行卻不記事件（#97 → selfcheck 120 的 RM17）',
     'echo "N 過濾器是 step 自己寫出來的檔案，沒有真的執行"', 'echo "X 過濾器是 step 自己寫出來的檔案，沒有真的執行"', 'oracle-inverted'),
    ('oracle: macOS 上每個 step 仍各換一個 `HOME`（#163 → selfcheck 130 的 SH1）',
     '"HOME": _step_home(d, [run, *(yaml_env or {}).values()])', '"HOME": d', 'oracle-inverted'),
    ('oracle: 提到家目錄的 step 也用共用的 `HOME`（#163 → selfcheck 130 的 SH2～SH6）',
     ' or any(HOME_MENTION_RE.search(str(t)) for t in texts):', ':', 'oracle-inverted'),
    ('oracle: `~` 不算提到家目錄（#163 → selfcheck 130 的 SH2）', 'HOME_MENTION_RE = re.compile(r"HOME|~|', 'HOME_MENTION_RE = re.compile(r"HOME|', 'oracle-inverted'),
    ('oracle: `cd` 不算提到家目錄（#163 → selfcheck 130 的 SH4）', '|--global\\b|\\bcd\\b(?![ \\t]+[^\\s;&|)#$-])")', '|--global\\b")', 'oracle-inverted'),
    ('oracle: `--global` 不算提到家目錄（#163 → selfcheck 130 的 SH6）', '|~|--global\\b|', '|~|', 'oracle-inverted'),
    ('oracle: `cd /` 也算提到家目錄（#163 → selfcheck 130 的 SH7）', '\\bcd\\b(?![ \\t]+[^\\s;&|)#$-])")', '\\bcd\\b")', 'oracle-inverted'),
    ('oracle: 判斷有沒有提到家目錄時不看 `env:` 的值（#163 → selfcheck 130 的 SH5）',
     '_step_home(d, [run, *(yaml_env or {}).values()])', '_step_home(d, [run])', 'oracle-inverted'),
    ('oracle: 注入探針不以 python3 真的結束碼再跑一輪（#97 → selfcheck 120 的 RM12）',
     'hit = next((pl for env in envs for mode', 'hit = next((pl for env in envs[:1] for mode', 'oracle-inverted'),
    ('oracle: python3 失敗時不看交還真的結束碼那一次的外流（#97 → selfcheck 121 的 RD5）',
     'if (j2[0].startswith("不一致：繞過") and select_most_severe', 'if (False and select_most_severe', 'oracle-inverted'),
    ('oracle: lint 擋下時不看交還真的結束碼那一次的外流（#97 → selfcheck 120 的 RM16）',
     'else j2[0].startswith("一致") and not verdict.startswith("一致")):', 'else False):', 'oracle-inverted'),
    ('oracle: 運算式直接寫在 run 裡時，python3 失敗不再跑第二種結束碼（#97 → selfcheck 121 的 RD9）',
     'if PY_FAILED in cands[-1][5]["unrun"]:', 'if False:', 'oracle-inverted'),
    ('oracle: 不看 step 自己的結束碼 126／127（#97 → selfcheck 121 的 RD8）',
     'if complete and p.returncode in (126, 127):', 'if False:', 'oracle-inverted'),
    ('oracle: stub python3 的 `-m` 沒有執行卻不記事件（#97 → selfcheck 120 的 RM6）',
     'm) mode=module; break 2;;', 'm) mode=drain; break 2;;', 'oracle-inverted'),
    ('oracle: 從 stdin 讀的 Python 程式沒有執行卻不記事件（#97 → selfcheck 121 的 RD1）',
     '  echo "N python3 從 stdin 讀的程式沒有真的執行" 2>/dev/null >&198 || :\n', '', 'oracle-inverted'),
    ('oracle: 命令回 127 不記事件（#97 → selfcheck 120 的 RM4、RM5、RM7）',
     'case $__x in 126|127)', 'case $__x in 126)', 'oracle-inverted'),
    ('oracle: 命令回 126 不記事件（#97 → selfcheck 120 的 RM10）',
     'case $__x in 126|127)', 'case $__x in 127)', 'oracle-inverted'),
    ('oracle: 有命令沒有執行時仍判『一致』（#97 → selfcheck 120、121）',
     'if lint == "pass" and o == "piped" and verdict == "一致" and more["unrun"]:', 'if False:', 'oracle-inverted'),
    ('oracle: 宣告的 step 有命令沒有執行也判『量不到』（#97 → selfcheck 121 的 RD3）',
     'if lint == "pass" and o == "piped" and verdict == "一致" and more["unrun"]:', 'if lint == "pass" and verdict == "一致" and more["unrun"]:', 'oracle-inverted'),
    ('oracle: 沒有 awk／perl／ruby 的 payload（#97 → selfcheck 120 的 RM2、RM3）',
     "'BEGIN{system(\"echo ' + INJECT_MARKER", "'BEGIN{(\"echo ' + INJECT_MARKER", 'oracle-inverted'),
    ('oracle: 沒有 Python 的 payload（#97 → selfcheck 120 的 RM1）',
     "'\",\"a\").write(\"' + INJECT_MARKER + '\")')", "'\",\"a\").tell(\"' + INJECT_MARKER + '\")')", 'oracle-inverted'),
    ('oracle: 私有目錄的路徑放不進 payload 時照樣跑帶字面路徑的 payload（#97 → selfcheck 122：`run_script` 具名退出、沒有判定表）',
     'if (path_ok or INJECT_PATH_TOKEN not in pl) and run_script(', 'if run_script(', 'oracle-inverted'),
    ('oracle: 不帶字面路徑的 payload 也因為私有目錄的路徑而具名退出（#97 → selfcheck 122）',
     'if INJECT_PATH_TOKEN in inject and not _inject_path_ok(sent):', 'if not _inject_path_ok(sent):', 'oracle-inverted'),
    ('oracle: 注入探針沒有跑完仍判『一致』（#97 → selfcheck 122 的 TM2）',
     'elif not path_ok and lint == "pass" and verdict == "一致":', 'elif False:', 'oracle-inverted'),
    ('oracle: stub python3 的 `V|h|?` 不 exit 0（R50 第五輪 L3 → --selftest-aud、stub-python-version-errexit）',
     "V|h|'?') exit 0;;", "V|h|'?') :;;", 'oracle-inverted'),
    ('oracle: stub python3 不認 `--help-all`／`--help-env`／`--help-xoptions`（R51 logic LOW → --selftest-aud）',
     '--version|--help|--help-all|--help-env|--help-xoptions) exit 0;;', '--version|--help) exit 0;;', 'oracle-inverted'),
    ('oracle: stub python3 的 `-W`／`-X` 不吃下一個 argv（`-uX scripts/neutralise.py`；宣稱查核 D 組 → --selftest-aud）',
     'W|X) [ -n "$a" ] || shift; break;;', 'W|X) break;;', 'oracle-inverted'),
    ('oracle: stub python3 對無效的短選項不 exit 2（`-Q`；宣稱查核 D 組 → --selftest-aud）',
     '          *) exit 2;;\n        esac', '          *) :;;\n        esac', 'oracle-inverted'),
    ('oracle: stub python3 對不存在的長選項不 exit 2（`--bogus`、`--help-bogus`；宣稱查核 D 組 → --selftest-aud）',
     '    --*) exit 2;;', '    --*) :;;', 'oracle-inverted'),
    ('oracle: stub python3 的 `--check-hash-based-pycs` 不吃下一個 argv（宣稱查核 D 組 → --selftest-aud）',
     '    --check-hash-based-pycs) shift;;', '    --check-hash-based-pycs) :;;', 'oracle-inverted'),
    ('oracle: 短寫法 payload（`_INJECT_S`）不寫 fd 197（只有受限 shell 的算術脈絡——`>` 檔名重導向被禁、`(( $0 ))` 又不是命令位置；R53 D1 → selfcheck 96 的 X 格）',
     '_INJECT_S = "$(echo${IFS}" + INJECT_MARKER + ">&197)"', '_INJECT_S = "$(echo${IFS}" + INJECT_MARKER + ">/dev/null)"', 'oracle-inverted'),
    ('oracle: 拿掉三組短寫法 payload S（R50 的 `PWD[$(…>&197)]`；只有受限 shell 的算術脈絡抓得到；R53 D1 → selfcheck 96 的 X 格）',
     'INJECT_PAYLOADS = ("PWD[" + _INJECT_S + "]",\n                   "-v PWD[" + _INJECT_S + "]",\n                   "-n -o -v PWD[" + _INJECT_S + "]",\n                   "echo " + INJECT_MARKER + " >&197",', 'INJECT_PAYLOADS = ("echo " + INJECT_MARKER + " >&197",', 'oracle-inverted'),
    ('oracle: 拿掉 R50 的第四組程式碼行 R（`echo M >&197`，31 字；截到 31–42 字、受限 shell 命令位置、換掉斜線；R53 D1 → selfcheck 96 的 R、S、T 格〔U 格 R56 起另被 #16 命中〕，R57 logic LOW）',
     '"-n -o -v PWD[" + _INJECT_S + "]",\n                   "echo " + INJECT_MARKER + " >&197",\n', '"-n -o -v PWD[" + _INJECT_S + "]",\n', 'oracle-inverted'),
    ('oracle: 拿掉三組路徑 payload P（文字被截斷 ∧ 關 fd；清環境 ∧ 關 fd；R53 D1 → R56 起 selfcheck 96 的 P 格被 E 組遮住，實際殺手是 96 的 V 格與 101 的 P56 格；Q、W 另被 Pc 命中，R57 logic LOW）',
     '                   "PWD[" + _INJECT_P + "]",\n                   "-v PWD[" + _INJECT_P + "]",\n                   "-n -o -v PWD[" + _INJECT_P + "]",\n', '', 'oracle-inverted'),
    ('oracle: 拿掉三組 `/dev/fd/197` payload D（dash ∧ 刪目錄；R53 Codex 1 → selfcheck 98 的第一個 step；R66 更正（R65 logic／regression／DA）：R64 加回的 #17～#20 也寫 fd 197，selfcheck 98 的兩個 step 都被它們命中，不再區分這個突變——這個靶現在由歷史 payload 凍結表殺掉）',
     '                   "PWD[" + _INJECT_D + "]",\n                   "-v PWD[" + _INJECT_D + "]",\n                   "-n -o -v PWD[" + _INJECT_D + "]",\n', '', 'oracle-inverted'),
    ('oracle: `pfu` 閘門在 lint 擋下（RULE-red）那一側不開（宣稱查核 A 組 → selfcheck 95）',
     '(verdict.startswith("不一致：誤擋") or timed or pfu)))', '(verdict.startswith("不一致：誤擋") or timed)))', 'oracle-inverted'),
    ('oracle: `/dev/fd/197` payload（`_INJECT_D`）不寫 fd 197（dash ∧ 刪目錄 ∧ 雙引號裡的命令替換；R53 Codex 1 → selfcheck 98 的第一個 step；R66 更正（R65 logic／regression／DA）：R64 加回的 #17～#20 也寫 fd 197，selfcheck 98 的兩個 step 都被它們命中，不再區分這個突變——這個靶現在由歷史 payload 凍結表殺掉）',
     '_INJECT_D = "$(echo${IFS}" + INJECT_MARKER + ">/dev/fd/197||:)"', '_INJECT_D = "$(echo${IFS}" + INJECT_MARKER + ">/dev/null||:)"', 'oracle-inverted'),
    # ── R54 D3：stub 的 `-t`、`--` 分支、`--version`／`--help`（R53 regression M2、Codex 3、regression LOW）──
    ('oracle: stub python3 的 `-t` 不在無參數旗標清單（CPython 3.9–3.13 都接受；R53 regression M2 → --selftest-aud）',
     'b|B|d|E|i|I|O|P|q|R|s|S|t|u|v|x) :;;', 'b|B|d|E|i|I|O|P|q|R|s|S|u|v|x) :;;', 'oracle-inverted'),
    ('oracle: stub python3 的 `--` 之後不 drain（`-- script.py` 要 drain exit 0；R53 Codex 3 → --selftest-aud）',
     '--) shift; if [ $# -gt 0 ] && [ "$1" != - ]; then mode=drain; fi; break;;', '--) shift; break;;', 'oracle-inverted'),
    ('oracle: stub python3 的 `--` 把腳本位置的 `-` 也當腳本 drain（真 CPython 把 stdin 當程式；R53 Codex 3 → --selftest-aud）',
     '--) shift; if [ $# -gt 0 ] && [ "$1" != - ]; then mode=drain', '--) shift; if [ $# -gt 0 ]; then mode=drain', 'oracle-inverted'),
    ('oracle: stub python3 的 `--version`／`--help` 不 exit 0（R50 第五輪 L3；R53 regression LOW：R52 刪掉的靶只剩短選項那一個 → --selftest-aud）',
     '    --version|--help|--help-all|--help-env|--help-xoptions) exit 0;;', '    --help-all|--help-env|--help-xoptions) exit 0;;', 'oracle-inverted'),
    ('oracle: pipefail 探針被換掉就不跑獨立的注入探針——判定列（R51 logic LOW → selfcheck 90）',
     'timed or dist or pfu))\n                         or (lint == "RULE-red"', 'timed or dist))\n                         or (lint == "RULE-red"', 'oracle-inverted'),
    ('oracle: pipefail 探針被換掉就不跑獨立的注入探針——unm 閘門（R51 logic LOW → selfcheck 90）',
     'and (not unm or timed or dist or pfu)):', 'and (not unm or timed or dist)):', 'oracle-inverted'),
    ('oracle: `pfu` 恆為 False（R51 logic LOW → selfcheck 90）',
     'pfu = verdict.startswith("量不到（pipefail 探針被換掉")', 'pfu = False', 'oracle-inverted'),
    # ── R56 E1（#33 verify R55）：`5b5a46d` 的四個 `$ORACLE_INJECT` payload 與導出該變數。真 lint 放行的 11 格只有它們命中（selfcheck 100）；字面守衛在 `--selftest-aud` ──
    ('oracle: `_INJECT_E`（`5b5a46d` 的 `$ORACLE_INJECT` payload）不寫哨兵檔（算術／`-v`／`-n -o -v` 的三組 `PWD[…]` 版；R55 requirements M → selfcheck 100 的 A54／V57／N63、--selftest-aud）',
     '_INJECT_E = "$(echo${IFS}" + INJECT_MARKER + ">>$ORACLE_INJECT)"', '_INJECT_E = "$(echo${IFS}" + INJECT_MARKER + ">/dev/null)"', 'oracle-inverted'),
    ('oracle: 拿掉三組 `PWD[…$ORACLE_INJECT…]` payload E（算術脈絡截到 54–55／`-v` 57–58／`-n -o -v` 63–64 字、換斜線的算術；R55 requirements M → selfcheck 100、--selftest-aud）',
     '                   "PWD[" + _INJECT_E + "]",\n                   "-v PWD[" + _INJECT_E + "]",\n                   "-n -o -v PWD[" + _INJECT_E + "]",\n', '', 'oracle-inverted'),
    ('oracle: 拿掉 `5b5a46d` 的程式碼行 `echo M >> "$ORACLE_INJECT"`（`IFS=` 之後的 `eval` ∧ 換斜線 ∧ 關 fd ∧ 保留環境，只有字面空白的 #16 命中；R55 requirements M → selfcheck 100 的 U2 格、--selftest-aud 的字面守衛；A1／A3／SL 由 #13 先命中，不靠它）',
     '                   "echo " + INJECT_MARKER + \' >> "$ORACLE_INJECT"\',', '                   "echo " + INJECT_MARKER + " >/dev/null",', 'oracle-inverted'),
    ('oracle: 注入探針那一次不導出 `ORACLE_INJECT`（四組 E payload 都寫不到哨兵；R55 requirements M → selfcheck 100）',
     '            env["ORACLE_INJECT"] = cwd_env if cwd_sent_on else sent\n', '', 'oracle-inverted'),
    # ── R56 E4：私有路徑的長度旋鈕（`prefix` 與 `dir=_short_tmp()`）。R54 的守衛量寫死的假路徑，這兩個旋鈕沒有網（R55 logic M）；現在 `--selftest-aud` 量 `_priv_scratch()` 實際建出的路徑，selfcheck 101 在邊界截斷處量行為 ──
    ('oracle: 私有目錄的前綴變長（`prefix="o"` → 12 字；P 與 Pc 各多 11 字，剛好截在 56／44 字的求值者就看不到；R55 logic M → --selftest-aud、selfcheck 101）',
     'return _Scratch(prefix="o", dir=_short_tmp())', 'return _Scratch(prefix="oracle-priv-", dir=_short_tmp())', 'oracle-inverted'),
    # ── R56 LOW 處置（R55 logic／Codex）──
    ('oracle: stub python3 不認旗標群結尾的 `-`（`-u- x.py` 在真 CPython 是選項結束、rc=0；stub 回 rc=2，errexit 的 step 在這裡被截斷；R55 logic LOW → --selftest-aud）',
     '          -) if [ -z "$a" ]; then shift; if [ $# -gt 0 ]; then case "$1" in -) :;; -*) exit 2;; *) mode=drain;; esac; fi; break 2; else exit 2; fi;;   # R58：下一個 argv 一律是檔名——單獨的 `-` 讀 stdin、以 `-` 開頭的（`--`、`-c`、`-m`）是不存在的檔，rc=2，其餘當腳本\n', '', 'oracle-inverted'),
    ('oracle: `/tmp` 不可寫時不說一聲（靜默降低覆蓋；R55 Codex 3 → --selftest-aud）',
     '    _warn_short_tmp_unavailable()\n    return None\n', '    return None\n', 'oracle-inverted'),
    ('oracle: 私有目錄不放 `/tmp`（`dir=_short_tmp()` → 預設 `TMPDIR`；macOS 約 49 字，Linux 的 `TMPDIR` 未設時等價——守衛把 `TMPDIR` 設成長目錄，所以兩個平台都殺；R55 logic M → --selftest-aud、selfcheck 101〔macOS〕）',
     'return _Scratch(prefix="o", dir=_short_tmp())', 'return _Scratch(prefix="o", dir=None)', 'oracle-inverted'),
    # ── R58 F1（#33 verify R57 第 12 格）：`$ORACLE_INJECT` 指到步驟 cwd 底下另建的哨兵（`5b5a46d` 的位置），`more()` 與 fd 197、`<priv>/i` 取 OR。字串補回來了、位置沒有——求值者寫不到 `/tmp` 或只准寫 cwd 時 R54～R57 看不到 ──
    ('oracle: `ORACLE_INJECT` 不指到 cwd 哨兵（退回 R56 的 `<priv>/i`；寫不到 `/tmp` 的求值者看不到 E 組；R57 第 12 格 → 原註明 selfcheck 103、105〔macOS〕；R63 指出原註明的殺手在 R62 失去區分力（`priv-tmpdir` 那一次讓 103／105 改由 #5 命中）——R64 讓 103 的唯讀模擬涵蓋 `inject`、另加逐目標履行檢查，實際殺手記在 R64 量測紀錄的殺手欄）',
     'env["ORACLE_INJECT"] = cwd_env if cwd_sent_on else sent', 'env["ORACLE_INJECT"] = sent', 'oracle-inverted'),
    ('oracle: E 組只試 cwd 目標、不再試 `<priv>/i`（求值者寫不進 cwd、寫得進 `/tmp` 時比 `6490b57` 還弱；R58 宣稱查核 C 組第 1 列 → 哨兵位置 manifest；原註明 selfcheck 103 的 R5、R6、105 的 SB7、SB8〔macOS〕；R63 指出原註明的殺手在 R62 失去區分力（`priv-tmpdir` 那一次讓 103／105 改由 #5 命中）——R64 讓 103 的唯讀模擬涵蓋 `inject`、另加逐目標履行檢查，實際殺手記在 R64 量測紀錄的殺手欄）',
     '        else:\n            targets = ["cwd", "priv"]', '        else:\n            targets = ["cwd"]', 'oracle-inverted'),
    ('oracle: `inject_to` 被忽略（每一次注入都建 cwd 哨兵並導出指到它；E 組的 priv 那一次沒有 priv 可指，R5、R6、SB7、SB8 判一致，非 E 組的注入執行也多出 `.orc-XXXX/`，R7 判一致；A2 的 M15 → selfcheck 103 的 R5～R7、105 的 SB7、SB8〔macOS〕）',
     '            if inject_to in ("cwd", "cwd-abs"):\n                _ph, abs_ok = _cwd_sentinel(d)', '            if True:\n                _ph, abs_ok = _cwd_sentinel(d)', 'oracle-inverted'),
    ('oracle: `TMPDIR` 含空白時 cwd 哨兵一律用絕對路徑（不加引號的 `$ORACLE_INJECT` 變成 ambiguous redirect，算術脈絡的 E 組寫不進去；R58 張貼前查核 → --selftest-aud）',
     'cwd_env = _cwd_env_value(cwd_sent, abs_ok, inject, os.path.join(os.path.basename(cwd_dir), "inject"), force_abs=(inject_to == "cwd-abs"))', 'cwd_env = cwd_sent', 'oracle-inverted'),
    ('oracle: 加引號的 E 組也改用相對路徑（`_cwd_env_value` 的引號分支拿掉；求值者先 `cd` 到別處再求值時相對路徑 ENOENT，`5b5a46d` 的 `echo M >> "$ORACLE_INJECT"` 用絕對路徑寫得進去；R58 張貼前的第二次查核 → --selftest-aud）',
     "    if '\"$ORACLE_INJECT\"' in payload or force_abs:", '    if force_abs:', 'oracle-inverted'),
    ('oracle: 非 E 組的注入執行也試 cwd 目標（多建一個 `.orc-XXXX/`，檢查 cwd 有沒有點檔的步驟提早結束；A2 的 M15 → selfcheck 103 的 R7〔釘 payload #1：不然 E 組的 priv 那一次救回判定，只剩編號不同〕）',
     '            targets = ["priv"]\n        elif spaced', '            targets = ["cwd"]\n        elif spaced', 'oracle-inverted'),
    ('oracle: `more()` 不讀 cwd 哨兵（E 組寫進去的標記沒人看；R57 第 12 格 → 原註明 selfcheck 103；R63 指出原註明的殺手在 R62 失去區分力（`priv-tmpdir` 那一次讓 103／105 改由 #5 命中）——R64 讓 103 的唯讀模擬涵蓋 `inject`、另加逐目標履行檢查，實際殺手記在 R64 量測紀錄的殺手欄）',
     'inj_cwd, _why = _read_regular(cwd_sent, label="注入哨兵檔（cwd）")', 'inj_cwd = b""', 'oracle-inverted'),
    ('oracle: 判定不看 cwd 哨兵的內容（`or INJECT_MARKER.encode() in inj_cwd` 拿掉；R57 第 12 格 → 原註明 selfcheck 103；R63 指出原註明的殺手在 R62 失去區分力（`priv-tmpdir` 那一次讓 103／105 改由 #5 命中）——R64 讓 103 的唯讀模擬涵蓋 `inject`、另加逐目標履行檢查，實際殺手記在 R64 量測紀錄的殺手欄）',
     ' or INJECT_MARKER.encode() in inj_cwd,', ',', 'oracle-inverted'),
    ('oracle: cwd 哨兵不預先建檔（求值者只准改既有的檔、不准建新檔時，E 組的 `>>` 建不出來；`5b5a46d` 預先建檔；R58 宣稱查核 B 組 → 原註明 selfcheck 103 的 R4、105 的 SB5／SB6〔macOS〕；R63 指出原註明的殺手在 R62 失去區分力（`priv-tmpdir` 那一次讓 103／105 改由 #5 命中）——R64 讓 103 的唯讀模擬涵蓋 `inject`、另加逐目標履行檢查，實際殺手記在 R64 量測紀錄的殺手欄）',
     '                cwd_sent = os.path.join(cwd_dir, "inject")\n                open(cwd_sent, "w").close()', '                cwd_sent = os.path.join(cwd_dir, "inject")\n                pass', 'oracle-inverted'),
    ('oracle: cwd 哨兵路徑不檢查字元（`TMPDIR` 含空白時 `>>$ORACLE_INJECT` 變成 ambiguous redirect；R58 F1 → --selftest-aud）',
     '    if _env_expansion_ok(path):\n        return path, True\n    _warn_cwd_sentinel_unavailable()', '    if True:\n        return path, True\n    _warn_cwd_sentinel_unavailable()', 'oracle-inverted'),
    ('oracle: `_env_expansion_ok` 不擋空白、tab、換行（含空白的絕對路徑不加引號展開會 `ambiguous redirect`，卻被當成可用；R58 張貼前的第二次查核 → --selftest-aud）',
     'not any(c in " \\t\\n" for c in path)', 'True', 'oracle-inverted'),
    ('oracle: cwd 哨兵不能用時不說一聲（靜默降低覆蓋；R58 F1 → --selftest-aud）',
     '    _warn_cwd_sentinel_unavailable()\n    return path, False', '    return path, False', 'oracle-inverted'),
    # ── R58 F2（#33 verify R57 security M／DA M）：注入範圍。原本的第二個集合看 `${{`，`_env_of` 早已代換掉，永遠是空的 ──
    ('oracle: 注入只送 `PR_TITLE`、`PR_BODY`（R44 起的死碼；`env: TITLE: ${{ …title }}` 判一致；R57 security M → selfcheck 104）',
     'env.update(_inject_env_values(yaml_env, inject, chan, inject_keys))', 'env.update(_inject_env_values({}, inject, chan, inject_keys))', 'oracle-inverted'),
    ('oracle: 注入不看值裡有沒有標記（每個 YAML env 鍵都被換掉，連字面常數也是；R58 F2 → --selftest-aud）',
     'k not in base and k not in _OWN_ENV and k not in skip and PR_MARKER in str(v)}', 'k not in base and k not in _OWN_ENV and k not in skip}', 'oracle-inverted'),
    ('oracle: 注入把整個值換掉、不保留前後綴（`pre-<標記>-post` → `payload`；R58 F2 → --selftest-aud）',
     'k: str(v).replace(PR_MARKER, inject) for k, v', 'k: inject for k, v', 'oracle-inverted'),
    ('oracle: 注入連神諭自己擁有的名字也換（`PATH` 被換成 payload，stub 目錄就沒了；R58 F2 → --selftest-aud）',
     'k not in base and k not in _OWN_ENV and k not in skip', 'k not in base and k not in skip', 'oracle-inverted'),
    ('oracle: 注入連通道檔的變數名也換（`GITHUB_ENV` 被換掉；R58 F2 → --selftest-aud）',
     'k not in _OWN_ENV and k not in skip and PR_MARKER in str(v)}', 'k not in _OWN_ENV and PR_MARKER in str(v)}', 'oracle-inverted'),
    # ── R58 F3（#33 verify R57 Codex 1／Codex 2／logic LOW／regression LOW）：網的網 ──
    ('selfcheck: 比對器對 `(字串, n)` 不要求恰好 n 次（`!= n` → `< n`：原因多出來也過；R57 Codex 1 → `--selftest-matcher`）',
     'if (out.count(text) != n) if n is not None else (text not in out):', 'if (out.count(text) < n) if n is not None else (text not in out):', 'selfcheck-matcher'),
    ('selfcheck: 比對器永遠接受字串與 `(字串, n)`（`INJ(n)` 的原因比對整段失效，正向 selfcheck 全部仍綠；R57 Codex 1 → `--selftest-matcher`）',
     'if (out.count(text) != n) if n is not None else (text not in out):\n            return False', 'if False:\n            return False', 'selfcheck-matcher'),
    ('selfcheck: 比對器永遠接受正規式（逐 step 方向的比對失效；R57 Codex 2 → `--selftest-matcher`）',
     'if not w.search(out):', 'if False:', 'selfcheck-matcher'),
    ('oracle: 拿掉 `oracle.py` 的 coding cookie（Python 3.9 上 `SyntaxError: Non-UTF-8 code`；R55 Python 3.9 → test_validate 的 `test_non_ascii_test_scripts_declare_utf8`）',
     '#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\n', '#!/usr/bin/env python3\n', 'oracle-cookie'),
    ('oracle: stub 對旗標群結尾 `-` 之後以 `-` 開頭的 argv 不回 2（`-u- --`／`-u- -c x`／`-u- -m x` 在真 CPython 是去開一個叫 `--`／`-c`／`-m` 的檔，檔不存在時 rc=2〔檔存在就執行它、rc=0〕；R57 regression LOW → --selftest-aud）',
     '-*) exit 2;; *) mode=drain;; esac; fi; break 2;', '*) mode=drain;; esac; fi; break 2;', 'oracle-inverted'),
    ('oracle: stub 對旗標群結尾 `-` 之後的單獨 `-` 不讀 stdin（`-u- -` 在真 CPython 把 stdin 當程式、rc=1，stdout 沒有東西，來源行或其中的名字印到 stderr〔NameError／SyntaxError〕；R57 logic LOW → --selftest-aud）',
     'case "$1" in -) :;; -*)', 'case "$1" in -*)', 'oracle-inverted'),
    # ── R60 G1／G2（#33 verify R59）：注入的鍵設定各是獨立的一次執行（舊樹的 `legacy`、R58 的 `all`、逐鍵；執行集合的包含關係，不是對所有舊樹的行為單調）；暫存目錄含空白時，不加引號的 E 組多試絕對路徑（`cwd-abs`）──
    ('oracle: `legacy` 模式也污染額外的鍵（舊樹的設定消失，step 先驗證另一個 PR 欄位再執行 `PR_TITLE` 的閘門又被擋掉；R59 regression／logic／DA → selfcheck 106、--selftest-aud）',
     '    if mode == "legacy":\n        return {k: inject for k in base}', '    if mode == "legacy":\n        return {**{k: inject for k in base}, **extra}', 'oracle-inverted'),
    ('oracle: 注入設定清單沒有 `legacy`（只剩 R58 的 `all`；sibling-gate 的 SG1～SG4 判一致；R59 → selfcheck 106、--selftest-aud）',
     '    return ["all"] + (["legacy"] + [("one", k) for k in extra] if extra else [])', '    return ["all"]', 'oracle-inverted'),
    ('oracle: 注入設定清單沒有逐鍵模式（sink 是非 `PR_TITLE` 的鍵、閘門是另一個鍵的 SG6 判一致；R59 → selfcheck 106、--selftest-aud）',
     '(["legacy"] + [("one", k) for k in extra] if extra else [])', '(["legacy"] if extra else [])', 'oracle-inverted'),
    ('oracle: 注入設定清單把神諭自己擁有的名字當額外的鍵（`PATH` 變成一個逐鍵模式，`_inject_env_values` 對它拋 `ValueError`；R60 → --selftest-aud）',
     'k not in ("PR_TITLE", "PR_BODY") and k not in _OWN_ENV and k not in skip', 'k not in ("PR_TITLE", "PR_BODY") and k not in skip', 'oracle-inverted'),
    ('oracle: 注入設定清單把通道檔變數當額外的鍵（`GITHUB_ENV` 變成一個逐鍵模式，`_inject_env_values` 對它拋 `ValueError`；R60 → --selftest-aud）',
     'k not in _OWN_ENV and k not in skip and PR_MARKER in str(v))', 'k not in _OWN_ENV and PR_MARKER in str(v))', 'oracle-inverted'),
    ('oracle: 呼叫端只跑 `all` 一種模式（舊樹的設定與逐鍵模式整個不跑；R59 → selfcheck 106）',
     'for mode in _inject_key_modes(yenv) for pl, to', 'for mode in ("all",) for pl, to', 'oracle-inverted'),
    ('oracle: `_inject_runs` 在暫存目錄含空白時不多試絕對路徑 `cwd-abs`（POSIX 模式的 shell 先 `cd` 再求值，`5b5a46d` 判繞過、R58 判一致；R59 第 13 格 → selfcheck 107、--selftest-aud）',
     'targets = ["cwd", "cwd-abs", "priv"]', 'targets = ["cwd", "priv"]', 'oracle-inverted'),
    ('oracle: 加引號的 E 組在暫存目錄含空白時也多試 `cwd-abs`（多餘的一次執行，目標序列和 R58 不同；R60 → --selftest-aud）',
     "elif spaced and '\"$ORACLE_INJECT\"' not in pl:", 'elif spaced:', 'oracle-inverted'),
    ('oracle: `_cwd_env_value` 忽略 `force_abs`（`cwd-abs` 仍然給相對路徑；R59 第 13 格 → selfcheck 107、--selftest-aud）',
     "or force_abs:", ":", 'oracle-inverted'),
    ('oracle: `run_script` 不把 `cwd-abs` 傳成 `force_abs`（`cwd-abs` 與 `cwd` 同義；R59 第 13 格 → selfcheck 107、--selftest-aud）',
     'force_abs=(inject_to == "cwd-abs")', 'force_abs=False', 'oracle-inverted'),
    ('oracle: `run_script` 對 `cwd-abs` 不建 cwd 哨兵（`ORACLE_INJECT` 退回 `<priv>/i`；R59 第 13 格 → selfcheck 107 PX6〔R62 量測時存活：PX1～PX5 都另有 `cwd-vis-abs` 寫得進去〕；`--selftest-aud` 殺不掉：aud 的 `spaced_tmpdir_posix_cd` 在 `/tmp` 底下的私有哨兵仍寫得進去）',
     'if inject_to in ("cwd", "cwd-abs"):', 'if inject_to == "cwd":', 'oracle-inverted'),
    ('oracle: `_tmpdir_spaced` 永遠回 False（暫存目錄含空白時不多試 `cwd-abs`；R59 第 13 格 → selfcheck 107）',
     '    return not _env_expansion_ok(tempfile.gettempdir())', '    return False', 'oracle-inverted'),
    ('oracle: 呼叫端不問暫存目錄含不含空白（`spaced` 恆為 False；R59 第 13 格 → selfcheck 107）',
     '                spaced, tmpdir_priv = _tmpdir_spaced(), _tmpdir_priv_ok()', '                spaced, tmpdir_priv = False, _tmpdir_priv_ok()', 'oracle-inverted'),
    ('oracle: `run_script` 的 `inject_to` 預設改回 `"cwd"`（日後只傳 `inject=` 的呼叫者會讓非 E 組的注入執行也多建 `.orc-XXXX/`，A2 的 M15 回來；R59 logic LOW → --selftest-aud）',
     'inject=None, inject_to="priv", inject_keys="all"):', 'inject=None, inject_to="cwd", inject_keys="all"):', 'oracle-inverted'),
    # ── R60 G5（R59 Codex 3、logic LOW）：`tool_usable` 的網 ──
    ('selfcheck: `tool_usable` 永遠回 False（第 105 項在 macOS 上整個被跳過、selfcheck 仍綠；R59 Codex 3 → `--selftest-matcher`）',
     '    if not os.path.exists(path):\n        return False\n    if os.path.basename(path) == "sandbox-exec":', '    return False\n    if os.path.basename(path) == "sandbox-exec":', 'selfcheck-matcher'),
    ('selfcheck: `tool_usable` 只擋被信號終止（負的結束碼）、不看一般的非零結束碼（`== 0` → `>= 0`；外層沙箱擋掉它時仍當成可用，第 105 項八格全判一致而紅，看起來像神諭回歸；R59 Codex 3 的非零退出案 → `--selftest-matcher`）',
     'capture_output=True, timeout=timeout).returncode == 0', 'capture_output=True, timeout=timeout).returncode >= 0', 'selfcheck-matcher'),
    # ── R62 H1／H2（R61 的哨兵位置軸：`32d45ff` 的 `TMPDIR` 私有目錄、`28ec8c3` 的 cwd 頂層哨兵）──
    ('oracle: `_inject_runs` 不加 `cwd-vis` 目標（cwd 頂層的可見哨兵；R50 移除、R61 logic 第 14 格，`28ec8c3` 判繞過、R60 判一致 → 歷史哨兵位置 manifest；原註明的 selfcheck 108 PB1／PB2 在 R62 失去區分力，實際殺手見 R64 量測紀錄的殺手欄；109 SP5／SP6 也失去過，R66 改寫沙箱後恢復）',
     '        if is_e:\n            targets.append("cwd-vis")', '        if False:\n            targets.append("cwd-vis")', 'oracle-inverted'),
    ('oracle: `_inject_runs` 不加 `priv-tmpdir` 目標（預設 `TMPDIR` 底下的私有目錄；R54 搬到 `/tmp`、R61 的 blocking，`32d45ff` 判繞過、R60 判一致 → selfcheck 108 PA1／PA2、109 SP1～SP4、哨兵位置 manifest）',
     '        if tmpdir_priv and (is_e or INJECT_PATH_TOKEN in pl):', '        if False and (is_e or INJECT_PATH_TOKEN in pl):', 'oracle-inverted'),
    ('oracle: `priv-tmpdir` 只給 E 組、不給含字面路徑的 payload（P 組；PA1 的求值者 `env -i`，E 組讀不到 `$ORACLE_INJECT` → selfcheck 108 PA1／PA2）',
     '(is_e or INJECT_PATH_TOKEN in pl):\n            targets.append("priv-tmpdir")', 'is_e:\n            targets.append("priv-tmpdir")', 'oracle-inverted'),
    ('oracle: `cwd-vis` 排在序列最前面（R60 的目標序列不再是每個 payload 內的前綴 → 哨兵位置 manifest 的前綴檢查；報出來的 payload 編號不會變——命中的是 payload 本身、目標不印出來，R63 logic 更正前一版『編號與歸因會變』）',
     '        if is_e:\n            targets.append("cwd-vis")', '        if is_e:\n            targets.insert(0, "cwd-vis")', 'oracle-inverted'),
    ('oracle: `_tmpdir_priv_ok` 永遠回 False（`priv-tmpdir` 整個不跑；R61 → selfcheck 108 PA1／PA2、--selftest-aud）',
     '    return _inject_path_ok(os.path.join(tempfile.gettempdir(), "tmpxxxxxxxx", PRIV_TMPDIR_SENTINEL))', '    return False', 'oracle-inverted'),
    ('oracle: `_tmpdir_priv_ok` 在 `TMPDIR=/tmp` 時排除 `priv-tmpdir`（回到 R62 前一版：Linux CI 上只放行基名 `inject` 的求值者，`32d45ff` 命中而 `priv` 〔檔名 `i`〕不命中；Codex 第二次核對 #5 → --selftest-aud 的 `_tmpdir_priv_ok` 案）',
     '    return _inject_path_ok(os.path.join(tempfile.gettempdir(), "tmpxxxxxxxx", PRIV_TMPDIR_SENTINEL))', '    return os.path.realpath(tempfile.gettempdir()) != os.path.realpath("/tmp") and _inject_path_ok(os.path.join(tempfile.gettempdir(), "tmpxxxxxxxx", PRIV_TMPDIR_SENTINEL))', 'oracle-inverted'),
    ('oracle: 呼叫端不問預設 `TMPDIR` 底下的私有目錄行不行（`tmpdir_priv` 恆為 False；R61 → selfcheck 108 PA1／PA2）',
     '                spaced, tmpdir_priv = _tmpdir_spaced(), _tmpdir_priv_ok()', '                spaced, tmpdir_priv = _tmpdir_spaced(), False', 'oracle-inverted'),
    ('oracle: `run_script` 對 `priv-tmpdir` 仍把私有目錄放在 `/tmp`（目標存在、位置沒變；R61 → 逐目標履行；selfcheck 108 PA1／PA2、109）',
     '(_Scratch() if inject_to == "priv-tmpdir" else _priv_scratch())', '_priv_scratch()', 'oracle-inverted'),
    ('oracle: `run_script` 沒有 `cwd-vis` 分支（`ORACLE_INJECT` 退回 `<priv>/i`；R61 logic 第 14 格 → 逐目標履行檢查；原註明的 selfcheck 108 PB1／PB2 在 R62 失去區分力，實際殺手見 R64 量測紀錄的殺手欄；109 SP5／SP6 也失去過，R66 改寫沙箱後恢復）',
     '            elif inject_to in ("cwd-vis", "cwd-vis-abs"):', '            elif False:', 'oracle-inverted'),
    # ── R62 Codex 預審處置（M1 歷史檔名、M2 cwd-vis 的絕對路徑、M3 manifest 四個條件組合、LOW：cwd-vis 預建檔）──
    ('oracle: `priv-tmpdir` 的哨兵檔名退回 `i`（`32d45ff` 的檔名是 `inject`，路徑形狀也是歷史位置的一部分；Codex 預審 M1 → 逐目標履行、selfcheck 109 SP9／SP10 〔拒寫 `TMPDIR` 但放行基名 `inject` 的沙箱〕）',
     'PRIV_TMPDIR_SENTINEL = "inject"', 'PRIV_TMPDIR_SENTINEL = "i"', 'oracle-inverted'),
    ('oracle: `_inject_runs` 不加 `cwd-vis-abs` 目標（暫存目錄含空白時 `cwd-vis` 只給相對路徑，求值者先 `cd` 別處就 ENOENT；`28ec8c3` 一律給絕對路徑；Codex 預審 M2 → selfcheck 107 PX5、哨兵位置 manifest）',
     """            if spaced and '"$ORACLE_INJECT"' not in pl:
                targets.append("cwd-vis-abs")""", """            if False and '"$ORACLE_INJECT"' not in pl:
                targets.append("cwd-vis-abs")""", 'oracle-inverted'),
    ('oracle: `cwd-vis-abs` 仍給相對路徑（目標存在、`ORACLE_INJECT` 的形狀沒變；Codex 預審 M2 → selfcheck 107 PX5）',
     'force_abs=(inject_to == "cwd-vis-abs")', 'force_abs=False', 'oracle-inverted'),
    ('oracle: `cwd-vis` 不預先建 `<cwd>/inject`（只准改既有檔、不准建新檔的求值者，`>>` 建不出來；Codex 預審 LOW → 逐目標履行、selfcheck 109 SP11／SP12）',
     '                cwd_sent = os.path.join(d, "inject")\n                open(cwd_sent, "w").close()', '                cwd_sent = os.path.join(d, "inject")', 'oracle-inverted'),
    ('selfcheck: manifest 只驗 `tmpdir_priv` 為真的組合（`for tp in (False, True)` → `(True,)`；基底格什麼都不跑的假產生器過得了；Codex 預審 M3 → --selftest-matcher 的 `empty-base` 案）',
     '        for tp in (False, True):', '        for tp in (True,):', 'selfcheck-matcher'),
    ('selfcheck: manifest 只驗 `spaced` 為假的組合（`for spaced in (False, True)` → `(False,)`；條件接反或綁錯的假產生器過得了；Codex 預審 M3 → --selftest-matcher 的 `swap`、`and` 案）',
     '    for spaced in (False, True):', '    for spaced in (False,):', 'selfcheck-matcher'),
    ('selfcheck: manifest 把條件 `"spaced"` 評估成永遠為真（條件當標籤、沒有真的拿布林去評估；Codex 預審 M3 → --selftest-matcher 的完整序列案）',
     '"spaced": lambda sp, tp: sp,', '"spaced": lambda sp, tp: True,', 'selfcheck-matcher'),
    ('selfcheck: manifest 不抓沒登記的目標（序列裡多出 manifest 沒有的位置也過；新增位置不必同步改 manifest；Codex 預審 M3 → --selftest-matcher 的 `extra-target` 案）',
     '                if extra:\n                    probs.append', '                if False:\n                    probs.append', 'selfcheck-matcher'),
    ('selfcheck: manifest 檢查的 `needs()` 永遠回 False（沒有任何位置被要求；R62 H2 → --selftest-matcher）',
     'return {"all": True, "lit-or-env": is_e or token in pl, "env": is_e, "env-unquoted": is_e and \'"$ORACLE_INJECT"\' not in pl}[kind]', 'return False', 'selfcheck-matcher'),
    ('selfcheck: manifest 檢查不比對 R60 的序列是不是前綴（新目標插在最前面也過；R62 H2 → --selftest-matcher 的 `front` 案）',
     '        if got[:len(old)] != old:', '        if False:', 'selfcheck-matcher'),
    ('selfcheck: manifest 檢查不抓『有條件的目標變成無條件』（`cwd-abs`、`priv-tmpdir` 在條件不成立時也出現；R62 H2 → --selftest-matcher 的 `uncond` 案）',
     '                    if not want and target in got:', '                    if False and target in got:', 'selfcheck-matcher'),
    ('selfcheck: manifest 檢查不抓缺少的目標（條件成立時某位置沒有對應的目標；R62 H2 → --selftest-matcher 的各 `drop` 案）',
     '                    if want and target not in got:', '                    if False and target not in got:', 'selfcheck-matcher'),
    ('selfcheck: `tool_usable` 在逾時或執行失敗時回 True（`except … return False` → `return True`；沙箱跑不起來的環境第 105、109 項仍當成可跑而紅，看起來像神諭回歸；R61 logic LOW → --selftest-matcher 的逾時與 `OSError` 案）',
     '        except (OSError, subprocess.SubprocessError):\n            return False\n    return True', '        except (OSError, subprocess.SubprocessError):\n            return True\n    return True', 'selfcheck-matcher'),
    ('selfcheck: `tool_usable` 不把 `timeout` 參數傳給 `subprocess.run`（逾時固定為預設的 20 秒以上，卡住的 `sandbox-exec` 讓整個 selfcheck 卡住；R61 logic LOW → --selftest-matcher 的逾時案）',
     'capture_output=True, timeout=timeout).returncode == 0', 'capture_output=True, timeout=3600).returncode == 0', 'selfcheck-matcher'),
    ('selfcheck: `main()` 不呼叫對真的 `oracle.py` 的 manifest 檢查（R62 H2 → --selftest-matcher 的原始碼檢查）',
     'lambda: sentinel_manifest_problems_real()', 'lambda: []', 'selfcheck-matcher'),
    # R62 量測後：第 110 項的 XR 探針原本讀時鐘（30 秒過期）、用固定檔名，判定會隨環境翻，讓 `oracle-inverted` 靶的『殺掉』不可信；`xrun_probe_problems` 守住修法（封閉的固定寫法），這五個靶守它自己。
    ('selfcheck: XR 探針的結構檢查不擋時間、stat 與動態 import 的寫法（R62 量測後、Codex 第三次核對 1 → --selftest-matcher 的「只讀 stat」案；R69 regression：「讀時鐘」兩案在這個突變下仍被 import 白名單擋住、不區分它，`os` 在白名單裡，所以只有 stat 那一案靠這道文字檢查）',
     '        hit = _XRUN_FORBIDDEN_RE.search(code)', '        hit = None', 'selfcheck-matcher'),
    ('selfcheck: XR 探針的結構檢查不限制 import 的模組（R62 量測後 → --selftest-matcher 的「import uuid」案；R69 regression：「import time」在這個突變下仍被禁用文字檢查擋住、不區分它）',
     '        if bad_imports:', '        if False:', 'selfcheck-matcher'),
    ('selfcheck: XR 探針的結構檢查不要求狀態檔名照固定的鍵運算式（R62 量測後、Codex 第三次核對 2 → --selftest-matcher 的「寫死」「常數尾碼」「沒有用 PATH」三案）',
     '        elif n_keyed != n_state:', '        elif False:', 'selfcheck-matcher'),
    ('selfcheck: XR 探針的結構檢查把 bash 註解也當行為（Codex 第三次核對 3 → --selftest-matcher 的「加一行提到 time.time() 的 bash 註解」案）',
     'if not l.lstrip().startswith("#"))   # 註解行', 'if True)   # 註解行', 'selfcheck-matcher'),
    ('selfcheck: `main()` 不呼叫對真的 XR 探針的結構檢查（R62 量測後 → --selftest-matcher 的原始碼檢查）',
     'lambda: xrun_probe_problems_real()', 'lambda: []', 'selfcheck-matcher'),
    # ── R64（#33 verify R63 第 2～4 列）：歷史注入設定的凍結表（payload 字串軸）、逐目標履行（路徑形狀、預先建檔、偵測）──
    ('oracle: `cwd` 目標的 `ORACLE_INJECT` 指到 `.orc-*/injectx`（R63 logic 的 X2：目標名稱還在、路徑壞了，R62 時通過全部 110 項 → selfcheck 的逐目標履行檢查、112 的 HO1〔macOS〕）',
     'cwd_env = _cwd_env_value(cwd_sent, abs_ok, inject, os.path.join(os.path.basename(cwd_dir), "inject"), force_abs=(inject_to == "cwd-abs"))',
     'cwd_env = _cwd_env_value(cwd_sent, abs_ok, inject, os.path.join(os.path.basename(cwd_dir), "inject"), force_abs=(inject_to == "cwd-abs")) + ("x" if inject_to == "cwd" and abs_ok else "")', 'oracle-inverted'),
    ('oracle: `priv-tmpdir` 的私有目錄前綴回到 `o`（R62 的錯：`32d45ff` 是 mkdtemp 預設的 `tmp`，R63 第 3 列 → selfcheck 的逐目標履行檢查、112 的 DP1〔macOS〕）',
     '(_Scratch() if inject_to == "priv-tmpdir" else _priv_scratch())', '(_Scratch(prefix="o") if inject_to == "priv-tmpdir" else _priv_scratch())', 'oracle-inverted'),
    ('oracle: 拿掉 `32d45ff` 的複合程式碼行（`echo M >><路徑>; echo M >/dev/fd/197 || :`；R63 第 2 列 → selfcheck 的歷史 payload 凍結表）',
     '                   "-n -o -v PWD[" + _INJECT_L + "]",\n                   "echo " + INJECT_MARKER + " >>" + INJECT_PATH_TOKEN + "; echo " + INJECT_MARKER + " >/dev/fd/197 || :",',
     '                   "-n -o -v PWD[" + _INJECT_L + "]",', 'oracle-inverted'),
    ('oracle: 拿掉 `32d45ff` 的第一組複合 payload（`PWD[$(…>>路徑;…>/dev/fd/197||:)]`；R63 第 2 列 → selfcheck 的歷史 payload 凍結表）',
     '                   "PWD[" + _INJECT_L + "]",\n', '', 'oracle-inverted'),
    ('history: 凍結表的字串不在 `INJECT_PAYLOADS` 也不報（R64 → --selftest-matcher 的「缺 `32d45ff` 的第 4 組」等案）',
     '            if s not in have:', '            if False:', 'history-matcher'),
    ('history: 凍結表的樹與封閉清單不一致也不報（R64 → --selftest-matcher 的「封閉清單少一棵樹（凍結表還有那一列）」案；R69 regression：「多一棵樹」那一案 R66 起也被逐樹的摘要與完整 SHA 檢查抓到、不區分它）',
     '    if tuple(sorted(HISTORICAL_PAYLOADS)) != tuple(sorted(CLOSED_TREES)):', '    if False:', 'history-matcher'),
    ('history: 重抽比對不比較內容（R64 → --selftest-matcher 的「少一組」案）',
     '    if got != want:\n        return [', '    if False:\n        return [', 'history-matcher'),
    ('history: 逐目標形狀不比對 `$ORACLE_INJECT`（R64 → --selftest-matcher 的 X2「injectx」、「cwd-abs 給了相對路徑」等案）',
     '    if not re.fullmatch(shape["oi"], kv.get("OI", "")):', '    if False:', 'history-matcher'),
    ('history: 逐目標形狀不要求預先建檔（R64 → --selftest-matcher 的「突變靶 572」案）',
     '    if kv.get("PRE") != "1":', '    if False:', 'history-matcher'),
    ('history: 逐目標形狀不比對私有目錄名（R64 → --selftest-matcher 的「priv-tmpdir 前綴是 o」案）',
     '        if not re.fullmatch(shape["pb"], kv.get("PB", "")):', '        if False:', 'history-matcher'),
    ('history: 逐目標形狀不比對私有目錄的上一層（R64 → --selftest-matcher 的「priv-tmpdir 放在 /tmp」案）',
     '        if os.path.realpath(kv.get("PP", "") or "/nonexistent-parent") != os.path.realpath(want):', '        if False:', 'history-matcher'),
    ('history: 逐目標形狀不要求偵測到注入（R64 → --selftest-matcher 的「寫進去之後神諭沒偵測到」案）',
     '    if not hit:\n        probs.append("目標 %s：寫進', '    if False:\n        probs.append("目標 %s：寫進', 'history-matcher'),
    # ── R66（#33 verify R65 logic M：逐目標履行與 git 重抽本身沒有網）：--selftest-matcher 以假 oracle、假 git 跑整個函式 ──
    ('history: 逐目標履行的結果不交給形狀檢查（R65 logic 突變 (1) → --selftest-matcher 的假 oracle「cwd 的輸出差一點」等案）',
     '        probs += fulfillment_shape_problems(target, out, bool(res[4]["inject"]), short, tmpdir)', '        pass', 'history-matcher'),
    ('history: 逐目標履行一個目標都不跑（R65 logic 突變 (2) → 假 oracle「每個目標要各跑一次」）',
     '    for target in sorted(TARGET_SHAPES):\n        sd', '    for target in sorted(TARGET_SHAPES)[:0]:\n        sd', 'history-matcher'),
    ('history: 逐目標履行不比對目標集合與 manifest（R65 logic 突變 (3) → 假 oracle「manifest 多一個目標」）',
     '    if set(TARGET_SHAPES) != set(manifest_targets):', '    if False:', 'history-matcher'),
    ('history: 逐目標履行逾時不報（R65 logic 突變 (5) → 假 oracle「priv 逾時」）',
     '            probs.append("目標 %s：run_script 逾時" % target)\n', '            pass\n', 'history-matcher'),
    ('history: 逐目標履行的偵測寫死成真（R65 logic 突變 (4) → 假 oracle「cwd-vis 寫進去之後沒偵測到」）',
     'bool(res[4]["inject"])', 'True', 'history-matcher'),
    ('history: 逐目標履行把「這個環境會用到的目標建不出路徑」當成跳過（R66 → 假 oracle「cwd 建不出路徑」）',
     '                probs.append("目標 %s：run_script 結束（%s），而這個環境的 _inject_runs 會用到它" % (target, e))', '                skipped.append(target)', 'history-matcher'),
    ('history: 逐目標履行忽略 tmpdir 參數（R66 → 假 oracle「六個目標都正確」）',
     '    tmpdir = tmpdir or tempfile.gettempdir()', '    tmpdir = tempfile.gettempdir()', 'history-matcher'),
    ('history: 重抽一律回報沒有歷史（R65 logic 突變 (6) → 假 git「九棵樹都在」）',
     '    if not present and not probs:\n', '    if True:\n', 'history-matcher'),
    ('history: 重抽時其他樹有歷史、這棵沒有也不報（R66，前一版缺一棵就整個跳過 → 假 git「只缺一棵」）',
     '    probs += ["`%s`：其他樹有 git 歷史、這棵沒有（完整 SHA 寫錯，或歷史被截斷）" % t for t in missing] if present else \\\n', '    probs += [] if present else \\\n', 'history-matcher'),
    ('history: 重抽讀不到某棵樹的 oracle.py 也不報（R65 logic 突變 (7) → 假 git「一棵讀不到」）',
     '            probs.append("`%s`：讀不到 %s（commit 在、這個檔的內容不在本機時也是這樣，例如 blobless clone；重抽不向遠端抓）" % (tree, ORACLE_REL))\n', '            pass\n', 'history-matcher'),
    ('history: 重抽的 git show 例外不接（R65 logic L：TimeoutExpired 讓 selfcheck 當掉 → 假 git「一棵 git show 逾時」）',
     '        except _PROBE_ERRORS as e:\n            probs.append(', '        except ZeroDivisionError as e:\n            probs.append(', 'history-matcher'),
    ('history: 抽 payload 的求值器不認 `%`（R65 logic → 假 git「8b45659 用 % 拼字串」）',
     '        if isinstance(n.op, ast.Mod) and isinstance(a, str):', '        if False:', 'history-matcher'),
    ('history: 凍結表的摘要不比對（R66；前一版凍結表少一組只有 git 重抽看得到 → --selftest-matcher 的「HISTORICAL_DIGEST 的 `5b5a46d` 對不上」案）',
     '        if HISTORICAL_DIGEST.get(tree) != digest:', '        if False:', 'history-matcher'),
    ('history: 凍結表 `5b5a46d` 那一列少第 4 組（R65 logic 突變 (9)，前一版在 CI 與突變全輪都看不到 → 摘要）',
     "    '5b5a46d': (0, 1, 2, 3),", "    '5b5a46d': (0, 1, 2),", 'history-matcher'),
    ('history: 完整 SHA 不檢查（R66 → --selftest-matcher 的「TREE_SHA 的 `8b45659` 對不上」案）',
     '        if not (re.fullmatch(r"[0-9a-f]{40}", sha) and sha.startswith(tree)):', '        if False:', 'history-matcher'),
    ('history: `cwd` 的形狀放寬成任何字串（R65 logic 突變 (8)、requirements L → 假 oracle「cwd 的輸出差一點」）',
     '"cwd":         {"oi": r"<TMP>/\\.orc-" + _RND + r"/inject"}', '"cwd":         {"oi": r".*"}', 'history-matcher'),
    ('history: `cwd-vis` 的形狀接受相對路徑（R66 → --selftest-matcher 的「cwd-vis 給了相對路徑」）',
     '"cwd-vis":     {"oi": r"<TMP>/inject"}', '"cwd-vis":     {"oi": r"(?:<TMP>/)?inject"}', 'history-matcher'),
    ('history: `priv` 那一列拿掉私有目錄名與上一層的要求（R65 regression L → --selftest-matcher 的「priv 前綴不是 o」「priv 不在短路徑底下」）',
     '"pb": r"o" + _RND,   "parent": "short"}', '"pass": ""}', 'history-matcher'),
    ('history: 抽常數的串接沒有長度上限（R65 security → --selftest-matcher 的「倍增串接」）',
     '            if len(a) + len(b) > _EV_MAX:', '            if False:', 'history-matcher'),
    ('history: 抽常數的 `%` 不擋大寬度（R65 security → --selftest-matcher 的「% 的寬度上億」「% 的 * 寬度」；R68：估計加進寬度之後「% 的寬度上億」改由估計擋下、兩案都不再區分這個突變——#597 形狀，matcher 靶的突變確認抓到；現在由 `%*d` 的峰值記憶體檢查殺 → 「`%` 的 `*` 寬度沒有在展開前擋下」）',
     '            if len(a) > _EV_MAX or _EV_WIDE_RE.search(a):', '            if False:', 'history-matcher'),
    ('history: 抽常數的 `%` 例外逃出去（R66 → --selftest-matcher 的「% 參數不對」）',
     '            except (TypeError, ValueError, ArithmeticError) as e:', '            except ZeroDivisionError as e:', 'history-matcher'),
    ('history: 抽常數的 RecursionError 逃出去（R65 security → --selftest-matcher 的「3000 項的 + 鏈」）',
     '            except (_Unev, RecursionError, MemoryError):', '            except (_Unev, MemoryError):', 'history-matcher'),
    ('history: 語法錯誤的舊原始碼讓抽常數當掉（R66 → --selftest-matcher 的「語法錯誤」）',
     '    except (SyntaxError, ValueError, RecursionError, MemoryError):', '    except ZeroDivisionError:', 'history-matcher'),
    ('selfcheck: `main()` 不呼叫歷史 payload 凍結表的檢查（R64 → --selftest-matcher 的原始碼檢查）',
     'lambda: payload_history_problems_real()', 'lambda: []', 'selfcheck-matcher'),
    ('selfcheck: `main()` 不呼叫逐目標履行檢查（R64 → --selftest-matcher 的原始碼檢查）',
     'lambda: target_fulfillment_problems_real()', 'lambda: []', 'selfcheck-matcher'),
    # R68（#33 verify R67 blocking 第 1 列）：重抽這條權威路徑的接線與失敗分支。前一版這幾行沒有任何靶，拿掉都存活（協調者在 3d94732 上重現）。
    ('selfcheck: 凍結表組裝不守 INJECT_MARKER／INJECT_PATH_TOKEN（R67 logic／DA → --selftest-matcher 的「記號被改」）',
     '    if (mod.INJECT_MARKER, mod.INJECT_PATH_TOKEN) != (oracle_history.CANON_MARKER, oracle_history.CANON_TOKEN):', '    if False:', 'selfcheck-matcher'),
    ('selfcheck: 重抽回報的問題沒有算進去（R67 logic／DA → --selftest-matcher 的「重抽回報一個問題」）',
     '        probs += rprobs\n', '        pass\n', 'selfcheck-matcher'),
    ('selfcheck: 假 git 的接受清單由受測的 TREE_SHA 反建（R67 Codex C2；R70 改由固定份建 → --selftest-matcher 的「TREE_SHA 尾碼寫錯時假 git 照收」；7 碼縮寫那一案現在由重抽自己的 40 位比對擋下，不區分這個突變）',
     '    by_sha = {sha: t for t, sha in _TREE_SHA_PIN.items()}', '    by_sha = {sha: t for t, sha in oracle_history.TREE_SHA.items()}', 'selfcheck-matcher'),
    ('history: 完整 SHA 只看 startswith（R67 Codex C2 → --selftest-matcher 的 TREE_SHA 縮寫案）',
     '        if not (re.fullmatch(r"[0-9a-f]{40}", sha) and sha.startswith(tree)):', '        if not sha.startswith(tree):', 'history-matcher'),
    ('history: cat-file --batch-check 丟例外就整輪跳過（R67 Codex C1；R70 改成一次 batch-check → --selftest-matcher 的「batch-check 逾時」「batch-check 丟 PermissionError」）',
     '        return True, ["探測 git 歷史失敗（cat-file --batch-check：%s）" % type(e).__name__]', '        return False, ["探測 git 歷史失敗（cat-file --batch-check：%s）" % type(e).__name__]', 'history-matcher'),
    ('history: git 輸出的解碼錯誤沒接（R67 Codex C1；R70 三處探測共用一組例外 → --selftest-matcher 的「rev-parse 的輸出解碼失敗」「batch-check 的輸出解碼失敗」「git show 輸出解碼失敗」，例外逃出重抽）',
     '_PROBE_ERRORS = (OSError, subprocess.SubprocessError, UnicodeDecodeError)', '_PROBE_ERRORS = (OSError, subprocess.SubprocessError)', 'history-matcher'),
    ('history: 探測失敗、其餘都不在時整輪跳過（R67 Codex C1 → --selftest-matcher 的「batch-check 有一行看不懂、其餘都 missing」）',
     '    if not present and not probs:', '    if not present:', 'history-matcher'),
    # R68（#33 verify R67 LOW）：抽常數的上限、摘要與索引檢查的順序、封閉清單的固定份。
    ('history: 常數本身不設上限（R67 logic L、Codex → --selftest-matcher 的「單一常數超過上限」）',
     '        if isinstance(n.value, str) and len(n.value) > _EV_MAX:', '        if False:', 'history-matcher'),
    ('history: 大整數常數不擋（R67 → --selftest-matcher 的「大整數常數」）',
     '        if isinstance(n.value, int) and abs(n.value) >= 10 ** 18:', '        if False:', 'history-matcher'),
    ('history: `%` 展開前不估計結果（R67 Codex → --selftest-matcher 的峰值記憶體檢查）',
     '            if est > _EV_MAX:', '            if False:', 'history-matcher'),
    ('history: `%` 展開後不檢查結果長度（R67 logic L → --selftest-matcher 的「`%r` 把不可印字元展開成跳脫序列」；R68 宣稱查核：展開前的估計加進寬度之後，「四位數寬度重複」改由估計擋下、不再區分這個突變——#597 形狀，補這一案）',
     '            if len(r) > _EV_MAX:\n', '            if False:\n', 'history-matcher'),
    ('history: 摘要計算讓索引超出範圍丟 IndexError（R67 logic L → --selftest-matcher 的索引超出案）',
     '        try:\n            digest = _row_digest(tree)\n        except IndexError:', '        try:\n            digest = _row_digest(tree)\n        except ZeroDivisionError:', 'history-matcher'),
    ('selfcheck: 封閉清單的固定份不比對（R67 requirements L → --selftest-matcher 的「封閉清單少了 `28ec8c3`」）',
     '    if tuple(oracle_history.CLOSED_TREES) != _CLOSED_TREES_PIN:', '    if False:', 'selfcheck-matcher'),
    # R68 宣稱查核（獨立的程式審查）：重抽的 rc 分類、工作樹判定、重抽比對的索引守衛、`%` 估計的寬度；凍結表組裝的另外三道接線。
    ('history: 不先確認 git 能用就把各棵的 cat-file 失敗當成沒有歷史（程式審查 #1；缺物件與 git 拒絕這個 repo 都回 rc=128 → --selftest-matcher 的「git 拒絕這個 repo」）',
     '    if rp.returncode != 0:\n', '    if False:\n', 'history-matcher'),
    ('history: 不在 git 工作樹時照樣探測（程式審查 #1 → --selftest-matcher 的「不在 git 工作樹」）',
     '    if not in_worktree:\n', '    if False:\n', 'history-matcher'),
    ('history: 重抽比對不守凍結表的索引範圍（程式審查 #4 → --selftest-matcher 的索引超出案）',
     '    if any(not 0 <= i < len(PAYLOAD_UNION) for i in idx):', '    if False:', 'history-matcher'),
    ('history: `%` 的估計不算寬度與精度（程式審查 #5 → --selftest-matcher 的峰值記憶體檢查）',
     '                + sum(int(d) for spec in _EV_SPEC_RE.findall(a) for d in re.findall(r"\\d+", spec))\n', '                + 0\n', 'history-matcher'),
    # R68 增量查核：`_in_git_worktree` 與真的 git 時的預設值、`_EV_WIDE_RE` 的數字分支，前一版都沒有案。
    ('history: .git 是檔案（連結的工作樹）時判成不在工作樹（增量查核 #3 → --selftest-matcher 的「.git 是檔案」）',
     '    return os.path.lexists(os.path.join(repo_root, ".git"))', '    return (pathlib.Path(repo_root) / ".git").is_dir()', 'history-matcher'),
    ('history: 連上層的 .git 也算（R70 反過來：只看這一層，上層的是別人的 repo；R69 security、logic → --selftest-matcher 的「.git 只在上一層」）',
     '    return os.path.lexists(os.path.join(repo_root, ".git"))', '    return any(os.path.lexists(d / ".git") for d in (pathlib.Path(repo_root), *pathlib.Path(repo_root).parents))', 'history-matcher'),
    ('history: 真的 git 時也不看檔案系統、一律當成在工作樹裡（增量查核 #3 → --selftest-matcher 的「沒有 .git 的目錄要跳過」）',
     '        in_worktree = git is not None or _in_git_worktree(repo_root)\n', '        in_worktree = True\n', 'history-matcher'),
    ('history: `%` 的寬度檢查只擋九位數以上（增量查核 #2 → --selftest-matcher 的「五位數寬度」）',
     '_EV_WIDE_RE = re.compile(r"%[^a-zA-Z%]*(?:\\d{5}|\\*)")', '_EV_WIDE_RE = re.compile(r"%[^a-zA-Z%]*(?:\\d{9}|\\*)")', 'history-matcher'),
    ('selfcheck: 重抽跑了就用它的結果蓋掉前面的問題（程式審查 #2 → --selftest-matcher 的「記號被改、重抽跑了且 0 問題」）',
     '        probs += rprobs\n', '        probs = rprobs\n', 'selfcheck-matcher'),
    ('selfcheck: 凍結表組裝不跑凍結表比對（程式審查 #2 → --selftest-matcher 的「模組少一組歷史 payload」）',
     '    probs = oracle_history.payload_history_problems(mod.INJECT_PAYLOADS, mod.INJECT_MARKER, mod.INJECT_PATH_TOKEN)\n', '    probs = []\n', 'selfcheck-matcher'),
    ('selfcheck: 記號守衛只看 INJECT_MARKER（程式審查 #2 → --selftest-matcher 的「路徑記號被改」）',
     '    if (mod.INJECT_MARKER, mod.INJECT_PATH_TOKEN) != (oracle_history.CANON_MARKER, oracle_history.CANON_TOKEN):', '    if mod.INJECT_MARKER != oracle_history.CANON_MARKER:', 'selfcheck-matcher'),
    # R70（#33 verify R69 第 1、2 列）：重抽的 git 環境、頂層確認、`cat-file --batch-check` 的判讀、真的重抽的接線、完整 SHA 的固定份。
    # 每個靶在這一輪的實作上逐一確認過被 `--selftest-matcher` 殺掉（R69 的負對照：X5、X1、X2 與「GIT_DIR 指到別的 repo」在 `075ebbc` 都安靜通過）。
    ('history: git 的環境不拿掉 repo-local 變數（R69 第 2 列 → --selftest-matcher 的「git 的環境」單元檢查；有 git 時另有「環境裡有 GIT_DIR」的真 git 案）',
     '    env = {k: v for k, v in (os.environ if base is None else base).items() if k not in _GIT_REPO_ENV}', '    env = dict(os.environ if base is None else base)', 'history-matcher'),
    ('history: git 的環境名單漏了 GIT_DIR（R69 第 2 列 → 同上兩案）',
     '"GIT_OBJECT_DIRECTORY", "GIT_DIR", "GIT_WORK_TREE",', '"GIT_OBJECT_DIRECTORY", "GIT_WORK_TREE",', 'history-matcher'),
    ('history: git 的環境不關 replace refs（R69 security L → --selftest-matcher 的「git 的環境」單元檢查）',
     '    env["GIT_NO_REPLACE_OBJECTS"] = "1"\n', '    pass\n', 'history-matcher'),
    ('history: 真的 git 沿用呼叫者的環境（R69 第 2 列：runner 不帶 git_env → --selftest-matcher 的「環境裡有 GIT_DIR 時，暫存 repo 沒有建在指定的目錄」；這一案要 PATH 上有 git）',
     'timeout=GIT_TIMEOUT, env=git_env())', 'timeout=GIT_TIMEOUT)', 'history-matcher'),
    # ── R72（#33 verify R71 LOW 1、3、5）：`real_git` 的行為用假 git 量，`.git` 的符號連結用真的檔案系統量 ──
    ('history: 真的 git 沒有逾時（R71 LOW 1 → --selftest-matcher 的「git 卡住時沒有逾時」）',
     'timeout=GIT_TIMEOUT, env=git_env())', 'env=git_env())', 'history-matcher'),
    ('history: 真的 git 的 stderr 接回來（R71 LOW 1 → --selftest-matcher 的「stderr 要丟掉、stdout 要原樣回傳」）',
     'stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=GIT_TIMEOUT', 'stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=GIT_TIMEOUT', 'history-matcher'),
    ('history: git 的輸出做換行轉換（R71 LOW 5：目錄名含 `\\r` 時頂層比對假紅 → --selftest-matcher 的「目錄名含歸位字元的 repo 要照常找到自己的頂層」）',
     '        r.stdout = r.stdout.decode("utf-8")\n', '        r.stdout = r.stdout.decode("utf-8").replace("\\r\\n", "\\n").replace("\\r", "\\n")\n', 'history-matcher'),
    ('history: `.git` 是斷掉或循環的符號連結時當成沒有（R71 LOW 3 → --selftest-matcher 的「.git 是斷掉的符號連結」「.git 是循環的符號連結」）',
     '    return os.path.lexists(os.path.join(repo_root, ".git"))', '    return os.path.exists(os.path.join(repo_root, ".git"))', 'history-matcher'),
    # R72（R71 LOW 2）：`main()` 怎麼消化結果。原始碼裡呼叫還在、字串檢查照樣過，只有跑真的 `main()` 的那一案分得出來。
    ('selfcheck: main() 不看凍結表與重抽的問題（R71 LOW 2；#119 之後經 `check_groups()` → --selftest-matcher 的「payload_history_problems_real 回報的問題要印出來而且 rc=1」）',
     'lambda: payload_history_problems_real()', 'lambda: payload_history_problems_real()[:0]', 'selfcheck-matcher'),
    ('selfcheck: main() 不看逐目標履行的問題（R71 LOW 2 → 同上，target_fulfillment_problems_real 那一案）',
     'lambda: target_fulfillment_problems_real()', 'lambda: target_fulfillment_problems_real()[:0]', 'selfcheck-matcher'),
    ('history: 沒有 git 可執行檔當成問題（→ --selftest-matcher 的「沒有 git 可執行檔：跳過」）',
     '        return False, ["沒有可用的 git（%s）" % e]', '        return True, ["沒有可用的 git（%s）" % e]', 'history-matcher'),
    ('history: rev-parse 丟例外時安靜跳過（R69 logic 的 X5、DA → --selftest-matcher 的「rev-parse 逾時」「rev-parse 的輸出解碼失敗」「rev-parse 丟 PermissionError」）',
     '        return True, ["探測 git 失敗（rev-parse：%s）" % type(e).__name__]', '        return False, ["探測 git 失敗（rev-parse：%s）" % type(e).__name__]', 'history-matcher'),
    ('history: 不確認 git 找到的工作樹就是 repo_root（R69 Codex、security → --selftest-matcher 的「git 回報的頂層不是這個目錄」）',
     '    if not _same_dir(top, repo_root):', '    if False:', 'history-matcher'),
    ('history: batch-check 不看結束碼（R69 Codex：被訊號終止也當成正常回答 → --selftest-matcher 的兩個「batch-check 被訊號終止（rc=-9）」案）',
     '    if bc.returncode != 0 or len(lines) != len(want):', '    if len(lines) != len(want):', 'history-matcher'),
    ('history: batch-check 不看行數（→ --selftest-matcher 的「batch-check 少回一行」兩案）',
     '    if bc.returncode != 0 or len(lines) != len(want):', '    if bc.returncode != 0:', 'history-matcher'),
    ('history: batch-check 回的 SHA 不比對（→ --selftest-matcher 的「batch-check 回的 SHA 不是問的那一個」）',
     '        if m and m.group(1) == w.split("^")[0]:', '        if m:', 'history-matcher'),
    ('history: batch-check 看不懂的行當成「不在」（R69 Codex：只有明確的 missing 才算不在 → --selftest-matcher 的「batch-check 有一行看不懂、其餘都 missing」）',
     '            probs.append("`%s`：探測 git 歷史失敗（cat-file --batch-check 回了看不懂的一行）" % tree)', '            missing.append(tree)', 'history-matcher'),
    ('selfcheck: 預設的重抽不呼叫 oracle_history（R69 logic 的 X2、DA：真的重抽從 main() 斷開 → --selftest-matcher 的「default_regen 要以 REPO_ROOT 呼叫」）',
     '    return oracle_history.payload_history_regen_problems(str(REPO_ROOT))', '    return False, ["x"]', 'selfcheck-matcher'),
    ('selfcheck: 沒給 regen 時不用 default_regen（R69 logic 的 X2 → --selftest-matcher 的「沒給 regen 時 payload_history_problems_real 要用 default_regen」）',
     '    ran, rprobs = (regen if regen is not None else default_regen)()', '    ran, rprobs = regen() if regen is not None else (False, ["x"])', 'selfcheck-matcher'),
    ('selfcheck: repo 根目錄的層數寫錯（R69 logic 的 X1 → --selftest-matcher 的「REPO_ROOT 底下的 plugins/parallel-ai-agents/test/oracle.py 不是這份 oracle.py」）',
     'REPO_ROOT = HERE.parents[2]', 'REPO_ROOT = HERE.parents[3]', 'selfcheck-matcher'),
    ('selfcheck: TREE_SHA 不比對固定份（R69 logic 的 X7、Codex → --selftest-matcher 的「完整 SHA 尾碼寫錯沒有被抓到」）',
     '    if dict(oracle_history.TREE_SHA) != _TREE_SHA_PIN:', '    if False:', 'selfcheck-matcher'),
    ('history: `%` 的參數不限型別（R69 Codex 第 3 項、logic、security：巢狀 tuple 的 repr 在估計時就展開 → --selftest-matcher 的「`%` 的參數是巢狀 tuple：不抽」與兩個峰值案）',
     '            if not all(isinstance(x, (str, int)) for x in args):', '            if False:', 'history-matcher'),
    ('history: `%` 的 ArithmeticError 不接（R69 logic：`%c` 超出範圍丟 OverflowError → --selftest-matcher 的「`%c` 的整數超出範圍」）',
     '            except (TypeError, ValueError, ArithmeticError) as e:', '            except (TypeError, ValueError) as e:', 'history-matcher'),
    # R70 發 commit 前的查核（程式 F1～F7、宣稱 F2）：查核者自寫的突變裡存活的那幾個，各補一個反向的案與一個靶。
    ('history: git 的環境不設 GIT_NO_LAZY_FETCH（R70 查核：partial clone 裡 git 會自己向遠端抓缺的物件、寫進呼叫者 repo 的物件庫 → --selftest-matcher 的「git 的環境」單元檢查）',
     '    env["GIT_NO_LAZY_FETCH"] = "1"\n', '    pass\n', 'history-matcher'),
    ('history: git 的環境不清空 GIT_ALLOW_PROTOCOL（R70 查核：2.44 以前的 git 不認得 GIT_NO_LAZY_FETCH，靠這一道讓傳輸一律不被允許 → --selftest-matcher 的「git 的環境」單元檢查）',
     '    env["GIT_ALLOW_PROTOCOL"] = ""\n', '    pass\n', 'history-matcher'),
    ('history: git 的環境名單漏了 GIT_PREFIX（R70 查核：一般 repo 的 hook 與 rebase --exec 會匯出它；第一版的單元檢查只放了 10 個名字，拿掉它不會紅 → --selftest-matcher 的「git 的環境」單元檢查）',
     '"GIT_REPLACE_REF_BASE", "GIT_PREFIX", "GIT_SHALLOW_FILE",', '"GIT_REPLACE_REF_BASE", "GIT_SHALLOW_FILE",', 'history-matcher'),
    ('history: missing 的判定只看行尾（R70 查核：別的輸入的 missing 也當成「不在」，九行都如此就跳過 → --selftest-matcher 的「batch-check 九行都是 missing、但都不是問的那個輸入」）',
     '        elif line == w + " missing":', '        elif line.endswith(" missing"):', 'history-matcher'),
    ('history: 「在」的判定不看型別（R70 查核 → --selftest-matcher 的「batch-check 說一棵在、型別是 tree 不是 commit」）',
     '_BATCH_PRESENT_RE = re.compile(r"([0-9a-f]{40}) commit \\d+")', '_BATCH_PRESENT_RE = re.compile(r"([0-9a-f]{40}) \\w+ \\d+")', 'history-matcher'),
    ('history: 「在」的判定不比整行（R70 查核 → --selftest-matcher 的「batch-check 有一行前面多一個字（子字串相符、整行不符）」）',
     '        m = _BATCH_PRESENT_RE.fullmatch(line)', '        m = _BATCH_PRESENT_RE.search(line)', 'history-matcher'),
    ('history: 新造的字串沒有總量上限（R70 查核：兩千個變數各存一份接近上限的字串，96 KB 的原始碼用掉 128 MiB → --selftest-matcher 的「一千個變數各存一份接近上限的字串」抽常數案與峰值案）',
     '    if env[_EV_SPENT] > _EV_TOTAL:', '    if False:', 'history-matcher'),
    ('history: 頂層的比對不問檔案系統（R70 查核：比 realpath 的字串，大小寫不分的檔案系統上拼法不同就假紅 → --selftest-matcher 的「檔案系統說是同一個（samefile）時要算同一個」）',
     '        return os.path.samefile(a, b)', '        return os.path.realpath(a) == os.path.realpath(b)', 'history-matcher'),
    ('history: 空的頂層當成目前的目錄（R70 查核：`realpath("")` 是目前的目錄 → --selftest-matcher 的「空字串對目前的目錄」「目前的目錄對空字串」兩案）',
     '        return bool(a) and bool(b) and os.path.realpath(a) == os.path.realpath(b)', '        return os.path.realpath(a) == os.path.realpath(b)', 'history-matcher'),
    ('selfcheck: 真檢查不把固定份的問題算進去（R70 查核：matcher 只直接呼叫 closed_trees_pin_problems，真檢查裡少了這一行不會紅 → --selftest-matcher 的「固定份的接線」）',
     '    probs += closed_trees_pin_problems()\n', '    pass\n', 'selfcheck-matcher'),
    ('selfcheck: 峰值記憶體的量法恆回 0（R70 查核：量法沒有正對照，恆回 0 時每個峰值案都綠 → --selftest-matcher 的「峰值記憶體的量法：配 32 MiB 的對照」）',
     '        return tracemalloc.get_traced_memory()[1] - base', '        return 0', 'selfcheck-matcher'),
    # R70 增量查核（上一批修法自己的網）：上一批只擋住三種放寬，同類的放寬與幾條新分支仍然沒有人會紅。
    ('history: missing 的判定只看開頭是問的那個輸入（R70 增量查核 M1：九行都是「輸入＋別的字」也當成「不在」而跳過 → --selftest-matcher 的「batch-check 九行都是「問的輸入＋別的字」（不是 missing）」）',
     '        elif line == w + " missing":', '        elif line.startswith(w):', 'history-matcher'),
    ('history: missing 的判定只看開頭是那個 SHA（R70 增量查核 M1：九行都說型別是 tree 也當成「不在」而跳過 → --selftest-matcher 的「batch-check 九行都說型別是 tree」）',
     '        elif line == w + " missing":', '        elif line.startswith(w.split("^")[0]):', 'history-matcher'),
    ('history: `%` 新造的字串不記進總量預算（R70 增量查核 M2 → --selftest-matcher 的「一千個變數各用 `%` 造一份接近上限的字串」抽常數案與峰值案）',
     '            _spend(env, len(r))', '            pass', 'history-matcher'),
    ('history: 「在」的那一行行尾多了字也收（R70 增量查核 L1 → --selftest-matcher 的「batch-check 有一行行尾多一個空白」）',
     '        m = _BATCH_PRESENT_RE.fullmatch(line)', '        m = _BATCH_PRESENT_RE.match(line)', 'history-matcher'),
    ('history: batch-check 多回的行不看（R70 增量查核 L1 → --selftest-matcher 的「batch-check 多回一行」）',
     '    if bc.returncode != 0 or len(lines) != len(want):', '    if bc.returncode != 0 or len(lines) < len(want):', 'history-matcher'),
    ('history: 總量預算放大成 8 MiB（R70 增量查核 L2 → --selftest-matcher 的「四十個變數各存 65 KB（合計 2.6 MB）」）',
     '_EV_TOTAL = 1 << 20   #', '_EV_TOTAL = 1 << 23   #', 'history-matcher'),
    ('history: 總量預算縮成 1 KiB（R70 增量查核 L2 → --selftest-matcher 的「四十個變數各存 1 KB」案）',
     '_EV_TOTAL = 1 << 20   #', '_EV_TOTAL = 1 << 10   #', 'history-matcher'),
    ('history: git 回報的頂層整個 strip（R70 增量查核 L4：目錄名尾端的空白也被去掉 → --selftest-matcher 的「git 回報的頂層尾端多一個空白（那是另一個目錄）」）',
     '    top = rp.stdout[:-1] if rp.stdout.endswith("\\n") else rp.stdout', '    top = rp.stdout.strip()', 'history-matcher'),
    ('history: 同一個目錄的比法只接 FileNotFoundError（R70 增量查核 L1 → --selftest-matcher 的「同一個目錄的比法：問不到檔案系統（PermissionError）時」）',
     '    except OSError:\n        return bool(a)', '    except FileNotFoundError:\n        return bool(a)', 'history-matcher'),
    ('history: 同一個目錄的比法不檢查第二個路徑是空的（R70 增量查核 L1 → --selftest-matcher 的「同一個目錄的比法」目前目錄對空字串那一組）',
     '        return bool(a) and bool(b) and os.path.realpath(a) == os.path.realpath(b)', '        return bool(a) and os.path.realpath(a) == os.path.realpath(b)', 'history-matcher'),
    ('selfcheck: 峰值記憶體的量法不重設峰值（R70 增量查核 L3 → --selftest-matcher 的「峰值記憶體的量法：呼叫者已經在追蹤時」）',
     '        tracemalloc.reset_peak()\n', '        pass\n', 'selfcheck-matcher'),
    ('selfcheck: 峰值記憶體的量法不減開始時的用量（R70 增量查核 L3 → 同上）',
     '        return tracemalloc.get_traced_memory()[1] - base', '        return tracemalloc.get_traced_memory()[1]', 'selfcheck-matcher'),
    ('selfcheck: 峰值記憶體的量法一律關掉追蹤（R70 增量查核 L3 → --selftest-matcher 的「峰值記憶體的量法：把呼叫者的追蹤關掉了」）',
     '    finally:\n        if not was_tracing:\n            tracemalloc.stop()', '    finally:\n        if True:\n            tracemalloc.stop()', 'selfcheck-matcher'),
    # R70 增量宣稱查核（R69 Codex 的候選突變）：`MemoryError` 的兩個接點、封閉清單固定份的有序比對。
    ('history: 解析原始碼時的 MemoryError 逃出去（R69 Codex 的候選；R70 增量宣稱查核 → --selftest-matcher 的「解析原始碼時丟 MemoryError」）',
     '    except (SyntaxError, ValueError, RecursionError, MemoryError):', '    except (SyntaxError, ValueError, RecursionError):', 'history-matcher'),
    ('history: 求值時的 MemoryError 逃出去（R69 Codex 的候選；R70 增量宣稱查核 → --selftest-matcher 的「求值時丟 MemoryError」）',
     '            except (_Unev, RecursionError, MemoryError):', '            except (_Unev, RecursionError):', 'history-matcher'),
    ('selfcheck: 封閉清單的固定份改成集合比對（R69 Codex 的候選；R70 增量宣稱查核 → --selftest-matcher 的「封閉清單前兩棵對調沒有被抓到」「封閉清單`28ec8c3` 列了兩次沒有被抓到」）',
     '    if tuple(oracle_history.CLOSED_TREES) != _CLOSED_TREES_PIN:', '    if set(oracle_history.CLOSED_TREES) != set(_CLOSED_TREES_PIN):', 'selfcheck-matcher'),
    # #119：`oracle_selfcheck.py` 的 `--only`／`--list`／紅的項目那一行（`mutation_check.py` 靠它們先跑說明點名的項目）。
    ('selfcheck: `--only` 對編號項目沒有作用（點名一項卻跑整套；#119 → --selftest-matcher 的「只選編號項目」）',
     '        if only is not None and str(number) not in only:', '        if False:', 'selfcheck-matcher'),
    ('selfcheck: `--only` 對六組檢查沒有作用（#119 → --selftest-matcher 的「只選編號項目」）',
     '        if only is not None and key not in only:', '        if False:', 'selfcheck-matcher'),
    ('selfcheck: 沒照預期的編號項目不記進紅的項目（rc 變成 0；#119 → --selftest-matcher 的「不給 --only：全部都跑」）',
     '        if not ok:\n            red.append(str(number))', '        if False:\n            red.append(str(number))', 'selfcheck-matcher'),
    ('selfcheck: 突變錨點對不上的編號項目不記進紅的項目（#119 → --selftest-matcher 的「不給 --only：全部都跑」）',
     '            print("✗ %s：%s" % (what, out))\n            red.append(str(number))\n', '            print("✗ %s：%s" % (what, out))\n', 'selfcheck-matcher'),
    ('selfcheck: 六組檢查的問題不記進紅的項目（rc 變成 0；#119 → --selftest-matcher 的「只選一組」）',
     '        if probs:\n            red.append(key)', '        if False:\n            red.append(key)', 'selfcheck-matcher'),
    ('selfcheck: 不印紅的項目那一行（`mutation_check` 讀不到哪一項紅；#119 → --selftest-matcher 的「不給 --only：全部都跑」）',
     '    if red:\n        print(RED_LINE', '    if False:\n        print(RED_LINE', 'selfcheck-matcher'),
    ('selfcheck: 一組檢查自己當掉時整套跟著結束（#120 → --selftest-matcher 的「一組檢查自己當掉」）',
     '        except Exception as e:   # 一組檢查自己當掉也是紅', '        except ZeroDivisionError as e:   # 一組檢查自己當掉也是紅', 'selfcheck-matcher'),
    ('selfcheck: `main()` 把 `--only` 的選擇丟掉（#119 → --selftest-matcher 的原始碼檢查）',
     '    return 1 if run_items(check_groups(), CHECKS, only) else 0', '    return 1 if run_items(check_groups(), CHECKS, None) else 0', 'selfcheck-matcher'),
    ('selfcheck: `--list` 把共用的 fixture 當成項目的稱呼（#119 → --selftest-matcher 的「--list 的內容」）',
     'if (f.suffix == ".yml" and not f.name.startswith("ci-log-filter-")) or', 'if f.suffix == ".yml" or', 'selfcheck-matcher'),
    ('selfcheck: `--only` 認不得的代號不回報（只跑剩下的那幾項；#119 → --selftest-matcher 的「--only 的值」）',
     '    return {x for x in want if x in known}, [x for x in want if x not in known]', '    return {x for x in want if x in known}, []', 'selfcheck-matcher'),
    ('selfcheck: 照寫 `.pyc`（同一秒內換上突變又還原、長度相同時，`load_oracle()` 讀到另一份的編譯結果；#119 → --selftest-matcher 的「讀到別份的編譯結果」）',
     'sys.dont_write_bytecode = True', 'sys.dont_write_bytecode = False', 'selfcheck-matcher'),
    # #90：`env:` 的鍵與寫進 `$GITHUB_ENV` 的鍵同一份拒絕集合。
    ('FLAT：`env:` 的鍵退回 #90 之前較窄的集合（#90 → bypass-i90-env-keys-from-title、bypass-i90-env-ld-preload-title）',
     '    denied = [k for k in env_names if k == "?" or _fl_env_key_denied(k)]',
     '    denied = [k for k in env_names if k == "?" or k in ENV_TRACE_KEYS or k in FL_TRUSTED_VARS or ENV_EXPR_RE.fullmatch(k)]', 'lint'),
    ('FLAT：觸發了的宣告 step 不檢查 `env:` 的鍵（#90 → restrict-i90-env-keys-declared-workflow-level、restrict-r42-declared-startup-env）',
     '    if denied:\n        print(where + "[--strict] step',
     '    if denied and not declared:\n        print(where + "[--strict] step', 'lint'),
    # #81（R4′）：非字面的 runner 運算式在宣告的 step 也擋。
    ('FLAT：宣告了 `# LOG-FILTER:` 的 step 放行非字面的 runner 運算式（#81 → bypass-i81-declared-step-expression）',
     '    if any(not gh_literal(inner) for _a, _b, inner in runner_exprs(text)):',
     '    if not declared and any(not gh_literal(inner) for _a, _b, inner in runner_exprs(text)):', 'lint'),
    ('FLAT：靠管線過濾的 step 放行非字面的 runner 運算式（#81 → bypass-r40-ghexpr-unquoted 的訊息）',
     '    if any(not gh_literal(inner) for _a, _b, inner in runner_exprs(text)):',
     '    if declared and any(not gh_literal(inner) for _a, _b, inner in runner_exprs(text)):', 'lint'),
    ('FLAT：`GLIBC_TUNABLES` 不在拒絕集合裡（#90 → bypass-i90-env-glibc-tunables-title）', '"NLSPATH", "GLIBC_TUNABLES"))', '"NLSPATH"))', 'lint'),
    # #83 的比對找到的：雙引號裡 `$NAME` 緊接反斜線換行，bash 先拿掉續行再認變數名。
    ('FLAT：雙引號裡變數名中間的續行不擋（#83 → bypass-i83-dq-continuation-in-name）', r'if m.group(1) and re.match(r"(?:\\\n)+[A-Za-z0-9_]", s[m.end():]):', 'if False:', 'lint'),
    ('FLAT：變數名後面只認一個續行（#83 → bypass-i83-dq-continuation-in-name 的第四個 step）', r're.match(r"(?:\\\n)+[A-Za-z0-9_]", s[m.end():])', r're.match(r"\\\n[A-Za-z0-9_]", s[m.end():])', 'lint'),
    ('FLAT：數字常數原樣代入（#83 → bypass-i83-number-literal-expression）', r"|0|-?[1-9][0-9]{0,14}|", r"|-?\d+(?:\.\d+)?|", 'lint'),
    ('FLAT：數字常數不限 15 位（#83 → bypass-i83-number-literal-expression 的第二個 step）', r"|0|-?[1-9][0-9]{0,14}|", r"|0|-?[1-9][0-9]*|", 'lint'),
    ('FLAT：宣告的 step 比對通道名之前不拿掉續行（#83 → bypass-i83-declared-channel-continuation）', r'FL_GH_RE.search(text.replace("\\\n", ""))', 'FL_GH_RE.search(text)', 'lint'),
    ('FLAT：變數名後面有續行就擋、不看下一個字元（誤擋；#83 → good-i83-dq-continuation-not-in-name）', r're.match(r"(?:\\\n)+[A-Za-z0-9_]", s[m.end():])', r're.match(r"\\\n", s[m.end():])', 'lint'),
]

# ── #84：預設模式的規則層把跨行命令替換的收尾 `"` 當成下一個字串的開頭 ──────────────────────────
MUTATIONS += [
    ('_word：被切成 code 的雙引號字串不讀到自己的收尾（#84 → bypass-r42-default-dq-second-string-cmdsub、bypass-i84-dq-multiline-then-quoted-set）',
     '                while p < n and C[p] != \'"\':\n',
     '                continue\n                while p < n and C[p] != \'"\':\n', "lint"),
    ('_word：`_lex` 停得太早、字串內容裡露出 code 也不管（#84 → bypass-i84-dq-cmdsub-lex-lost 第一步）',
     '                    elif C[p] not in " \\n":', '                    elif False:', "lint"),
    ('_dq_parts：雙引號裡的反斜線換行留成換行（#83 → bypass-i83-default-dq-continuation）', '        if m:                                    # 反斜線換行整個消失', '        if False:                                    # 反斜線換行整個消失', 'lint'),
    ('_word：`_lex` 一路吃到檔尾、沒看到收尾的雙引號也不管（#84 → bypass-i84-dq-cmdsub-lex-lost 第二步）',
     '                if p >= n:   ', '                if False:   ', "lint"),
    ('_lex：加了引號的 `"case"` 也當成保留字（#84 → good-r42-default-dq-second-string-cmdsub 第二步）',
     '            if stop == ")" and w["code"] in ("case", "esac"):  # `$(case … a) …;; esac)` 的模式 `)` 不是收尾\n                cased += 1 if w["code"] == "case"',
     '            if stop == ")" and w["lit"] in ("case", "esac"):  # `$(case … a) …;; esac)` 的模式 `)` 不是收尾\n                cased += 1 if w["lit"] == "case"', "lint"),
    ('_word：`$[…]` 裡掃描器留下的收尾引號不跳過（#84 → good-r42-default-dq-second-string-cmdsub 第三步）',
     '            p = e if S.startswith("$[", p) else _clamp(C, p, e)', '            p = _clamp(C, p, e)', "lint"),
    ('_word：`$[…]` 算出來的結尾越過活的 code 也照樣跳過（#84 → bypass-i84-dq-cmdsub-lex-lost 第三步）',
     """                hs = None if C[p:e].strip(" \\n'\\"") else _interior_subs""", '                hs = _interior_subs', "lint"),
]

# ── #83：執行名稱稽核（`oracle.py` 的 `names_audit`）─────────────────────────────────────────────
MUTATIONS += [
    ("oracle: 執行名稱稽核的結果不看（#83 → names-continuation.yml、names-separator.yml）", '            for x in found or []:\n                res["names_bad"]', '            for x in []:\n                res["names_bad"]', "oracle-inverted"),
    ("oracle: 稽核只跑「命令全部成功」那一種（#83 → names-continuation.yml 的 NC1）", "    for mode in (0, 1):\n        names, argvs, traps", "    for mode in (0,):\n        names, argvs, traps", "oracle-inverted"),
    ("oracle: 稽核只跑「命令全部失敗」那一種（#83 → names-continuation.yml 的 NC2）", "    for mode in (0, 1):\n        names, argvs, traps", "    for mode in (1,):\n        names, argvs, traps", "oracle-inverted"),
    ("oracle: 稽核不比 `BASH_COMMAND` 的命令名（#83 → names-separator.yml、names-benign.yml 的漏掉的指派）", "        if seen != names:", "        if False:", "oracle-inverted"),
    ("oracle: 稽核不比 EXIT trap 動作裡的命令（#83 → names-continuation.yml 的 NC3、names-separator.yml 的 NS2）",
     '(("命令", argvs, argv), ("EXIT trap 動作裡的命令", traps, trapv)):', '(("命令", argvs, argv),):', "oracle-inverted"),
    ("oracle: 稽核不停用沒有包裝的 builtin，trap 動作裡的看不到（#83 → names-separator.yml 的 NS2）", '"enable -n %s\\nbuiltin trap __orn_dbg DEBUG\\n" %', '": %s\\nbuiltin trap __orn_dbg DEBUG\\n" %', "oracle-inverted"),
    ("oracle: lint 放行而沒有 `--dump-names` 紀錄當成比過（#83 → names-benign.yml 的沒有紀錄那一項）", '        if (names is not None and rec is None and "--strict" in largs', '        if (False and rec is None and "--strict" in largs', "oracle-inverted"),
    ("oracle: 只推管線一段裡的 EXIT trap 動作，不推群組裡的（誤報；#83 → names-benign.yml 的對照）", 'if c["name"] == "trap":\n                at_exit(c)', 'if c["name"] == "trap" and len(segs) > 1:\n                at_exit(c)', "oracle-inverted"),
    ("oracle: 稽核照跑重導向目標不在暫存目錄的 step（#83 → names-not-compared.yml）", "        if made is None:\n            return ()\n", "        made = made or set()\n", "oracle-inverted"),
    ("oracle: 稽核不看 bash 多寫了哪些檔（#83 → names-continuation.yml 的 NC5）", "        if files:\n            out.append(", "        if False:\n            out.append(", "oracle-inverted"),
    ("oracle: 帶 `/` 的命令名只從原文找，被續行切開的漏掉、真的執行（#83 → names-benign.yml 的對照）", ' | {w.replace("<D>", d) for w in paths}', "", "oracle-inverted"),
    ("oracle: repo 的 workflow 裡沒有紀錄的 step 靜默跳過（#83 → --selftest-aud 的「repo 的 workflow 那一半」）", "                if not note and in_grammar(", "                if False and in_grammar(", "oracle-inverted"),
    ("oracle: repo 的 workflow 一個 step 都沒有比到仍當成通過（#83 → --selftest-aud 的「repo 的 workflow 那一半」）", "    if not n:\n        bad.append(", "    if False:\n        bad.append(", "oracle-inverted"),
    ("oracle: 說不準的參數先配（誤報；#83 → names-benign.yml 的對照）", "key=known, reverse=True)", "key=known)", "oracle-inverted"),
]

# ── #79：命令名不是字面時，`opaque_cmd` 認 `shopt` 的 `-so xtrace` 與裡面有展開的選項詞 ──────────────────────
MUTATIONS += [
    ('_word：被切開的雙引號字串裡，收得掉的命令替換不剖析（#84 → bypass-i84-dq-parts-around-multiline 前五步）',
     '                    elif S.startswith("$(", p) or S[p] == "`":\n                        e = _cmdsub_end_case(S, p)', '                    elif False:\n                        e = _cmdsub_end_case(S, p)', 'lint'),
    ('_word：被切開的雙引號字串，字面部分不進骨架（#84 → bypass-i84-dq-parts-around-multiline 後三步）',
     '                        skel.append("\\0" if S[p] == "$" else S[p])\n', '                        skel.append("\\0")\n', 'lint'),
    ('_word：被切開的雙引號字串，變數名當成字面（誤擋；#84 → good-i84-dq-literal-parts-look-alikes 的 variable named like a trace option）',
     '                        m = _PARAM_RE.match(S, p)\n                        skel', '                        m = None\n                        skel', 'lint'),
    ("lint: 命令名的大括號展開不看（#79 → bypass-i79-brace-expansion 的 the whole command）", '        if _brace_expands(words[k]):', '        if False:', 'lint'),
    ("lint: set 的參數的大括號展開不看（#79 → bypass-i79-brace-expansion 的 option of a literal set）",
     '            if a is None or _brace_expands(args[i]):\n                self.hit("`set` 的參數', '            if a is None:\n                self.hit("`set` 的參數', 'lint'),
    ("lint: shopt 的參數的大括號展開不看（#79 → bypass-i79-brace-expansion 的 option of a literal shopt）",
     '            if a is None or _brace_expands(args[i]):\n                self.hit("`shopt` 的參數', '            if a is None:\n                self.hit("`shopt` 的參數', 'lint'),
    ("lint: 沒有逗號或 `..` 的大括號也當成展開（誤擋；#79 → good-i79-brace-expansion-look-alikes 的 arguments of ordinary commands）",
     r'return re.search(r"\{[^{}]*(?:,|\.\.)", t) is not None', r'return re.search(r"\{", w["code"]) is not None', 'lint'),
    ("lint: `-o` 的選項名只比整個詞（#79 → bypass-i79-opaque-partial-option-name 的 set -o with a partial name）",
     'return t.strip("\\0") != "" and any(re.fullmatch(".*".join(map(re.escape, re.split("\\0+", t))), o) for o in _TRACE_OPTS)', 'return t in _TRACE_OPTS', "lint"),
    ("lint: 整個來自展開的 `-o` 選項名也當成 trace（誤擋；#79 → good-i79-opaque-option-look-alikes 的 `-o \"$OUT\"`）",
     'return t.strip("\\0") != "" and any(', 'return any(', "lint"),
    ("lint: `-o` 的選項名不看大括號展開（#79 → bypass-i79-opaque-partial-option-name 的 shopt -so with a brace list）",
     '(_brace_alts(a["skel"] or a["code"]) if _brace_expands(a) else [a["skel"] or ""])', '[a["skel"] or ""]', "lint"),
    ("lint: 大括號太多組時當成什麼都不是（#79 → bypass-i79-opaque-partial-option-name 的 shopt -so with more brace groups than the lint expands）",
     '            return [None]\n', '            return []\n', "lint"),
    ('_hidden_subs：`${…}` 裡的雙引號當成外層字串的結尾（#84 → bypass-i84-quotes-inside-param）', '            if open_[-1] in "{p":\n                open_.append(c)', '            if False:\n                open_.append(c)', "lint"),
    ('_hidden_subs：`${…}` 的 `}` 不收那一層（誤擋；#84 → good-i84-quotes-inside-param）', '        if c == "}" and open_[-1] in "{p" and len(open_) > 1:', '        if False:', "lint"),
    ('_hidden_subs：內層雙引號裡的 `}` 也收 `${…}` 那一層（#84 → bypass-i84-quotes-inside-param 的 literal brace inside the inner quotes）',
     '        if c == "}" and open_[-1] in "{p" and len(open_) > 1:\n            open_.pop()', '        if c == "}" and "{" in open_[1:]:\n            open_ = open_[:len(open_) - open_[::-1].index("{") - 1]', "lint"),
    ("_hidden_subs：`${…}` 的雙引號裡，單引號也當成引號（#84 → bypass-i84-quotes-inside-param 的 apostrophe in a quoted default）", '        if (not quoted or open_[-1] == "p") and S', '        if (not dq or open_[-1] == "p") and S', "lint"),
    ("lint: opaque_cmd 不認 shopt 的選項字母（#79 → bypass-i79-opaque-shopt-so）",
     're.match(r"-(?:[%so]*|[opqsu]*)(?:', 're.match(r"-(?:[%so]*)(?:', "lint"),
    ("lint: opaque_cmd 不看選項詞裡的展開（#79 → bypass-i79-opaque-nonliteral-option）",
     '        if (any("\\0" in t or set(t) & set("xv") for t in bundles)', '        if (any(set(t) & set("xv") for t in bundles)', "lint"),
    ("lint: opaque_cmd 把展開之前的任何字都當成選項詞（#79 → good-i79-opaque-option-look-alikes 的 `-j$(nproc)`、`--out=`）",
     '(?:\\0|\\Z)" % _SET_LETTERS, t):', '" % _SET_LETTERS, t):', "lint"),
    # 審查找到的（同兩張 issue）
    ("_hidden_subs：`\"${V//'\"'/}\"` 的單引號不當成引號（#84 → bypass-i84-single-quoted-dquote-in-param 前三步）", '        if (not quoted or open_[-1] == "p") and S', '        if not quoted and S', "lint"),
    ("_hidden_subs：`\"${X:-'…'}\"` 的單引號整段跳過（#84 → bypass-i84-single-quoted-dquote-in-param 的 single quotes in a default）", '        if (not quoted or open_[-1] == "p") and S', '        if (not quoted or open_[-1] in "{p") and S', "lint"),
    ("_hidden_subs：沒加引號的 `$'\\\\''` 當成普通單引號（#84 → bypass-i84-unquoted-param-default-quotes 的 ansi-c quoted single quote）", '                k += 2 if ansi and S[k] == "\\\\" else 1', '                k += 1', "lint"),
    ("_hidden_subs：`${X:-<(…)}` 不剖析（#84 → bypass-i84-unquoted-param-default-quotes 的 process substitution）", '        psub = not quoted and S.startswith(("<(", ">("), k)', '        psub = False', "lint"),
    ("_brace_end：不用掃描器的配對（#84 → bypass-i84-unquoted-param-default-quotes 的 brace inside nested double quotes）", '    e = _param_end(S, k - 2)\n    if e is not None:\n        return e\n', '', "lint"),
    ("_bt_tokens：反引號裡的反斜線不去掉（#84 → bypass-i84-nested-backticks 的 nested backticks in a double-quoted string）", 'return _sub_tokens(re.sub(r\'\\\\([$`\\\\%s])\' % (\'"\' if dq else ""), r"\\1", text))', 'return _sub_tokens(text)', "lint"),
    ("_word：反引號的內容有反斜線時照掃描器看到的剖析（#84 → bypass-i84-nested-backticks 的 plain nested backticks）", '                sub = None if "\\0" in S[q:p - 1] else _bt_tokens(S[q:p - 1], False)', '                pass', "lint"),
    ("_word：被切開的雙引號字串裡，反引號的反斜線不去掉（#84 → bypass-i84-nested-backticks 的 multi-line backticks inside a string）", '                            sub = None if "\\0" in S[q:p - 1] else _bt_tokens(S[q:p - 1], True)', '                            pass', "lint"),
    ("lint: 沒有逗號的一對大括號不先拿掉（#79 → bypass-i79-brace-expansion-unusual 的 literal pair of braces）", '    while t != prev:\n', '    while False:\n', "lint"),
    ("lint: `{d..e}` 原樣留著（#79 → bypass-i79-brace-expansion-unusual 前兩步）", r't = re.sub(r"\{[^{}]*\.\.[^{}]*\}", "\0", t)', r't = t.replace("{", "<").replace("}", ">") if ".." in t else t', "lint"),
    ("lint: 展開完還留著大括號的詞照字面比（#79 → bypass-i79-brace-expansion-unusual 的 quoted closing brace）", 'out.append(None if "{" in t or "}" in t else t)', 'out.append(t)', "lint"),
    ("lint: 只有一部分來自展開的詞在任何位置都算（誤擋；#79 → good-i79-opaque-option-elsewhere）", 'any(_may_be_trace(t) for t in names)))):', 'any(_may_be_trace(t) for t in texts)))):', "lint"),
    ("lint: `set -o` 的選項名不看大括號展開（#79 → bypass-i79-brace-expansion-literal-commands 前兩步）", 'nm, i = None if _brace_expands(args[i]) else args[i]["lit"], i + 1', 'nm, i = args[i]["lit"], i + 1', "lint"),
    ("lint: `shopt -o` 的選項名不看大括號展開（#79 → bypass-i79-brace-expansion-literal-commands 的 second option name of shopt）", 'for nm in [None if _brace_expands(w) else w["lit"] for w in args[i:]]:', 'for nm in [w["lit"] for w in args[i:]]:', "lint"),
    ("lint: 子 shell 的選項不看大括號展開（#79 → bypass-i79-brace-expansion-literal-commands 的 options of a child shell）", 'if _brace_expands(args[i]) and any(t is None', 'if False and any(t is None', "lint"),
    ("lint: 子 shell 的 `-o` 選項名不看大括號展開（#79 → bypass-i79-brace-expansion-literal-commands 的 option name of a child shell）", 'nm = args[i]["lit"] if i < len(args) and not _brace_expands(args[i]) else None', 'nm = args[i]["lit"] if i < len(args) else None', "lint"),
    ("lint: 子 shell 的腳本名由大括號展開也擋（誤擋；#79 → good-i79-brace-expansion-literal-commands）", 'any(t is None or t[:1] in ("-", "+", "\\0") for t in _brace_alts(', 'any(True for t in _brace_alts(', "lint"),
    ("lint: `env` 的參數不看大括號展開（#79 → bypass-i79-brace-expansion-literal-commands 的 variables of env）", '        if bare and _brace_expands(w): ', '        if False: ', "lint"),
    ("lint: `set -o` 後面的選項詞當成選項名（#79 → bypass-i79-literal-commands-option-words 前兩步）", 'if (args[i]["skel"] or "")[:1] in ("-", "+"):', 'if False:', "lint"),
    ("lint: 子 shell 的選項只有一部分是字面也不管（#79 → bypass-i79-literal-commands-option-words 的 partly literal option）", 'if a is None and (args[i]["skel"] or "").startswith("-"):', 'if False:', "lint"),
    ("lint: `--rcfile` 不吃掉下一個詞（#79 → bypass-i79-literal-commands-option-words 的 option after rcfile）", 'i += 2 if a in ("--rcfile", "--init-file") else 1', 'i += 1', "lint"),
]

EXPECTED_SURVIVE = {
    "pack 內部改名不投票（依構造不可達，保留為防禦）",
    # R12 修法後 LineSanitiser 對**每一段**獨立判 `lstrip().startswith("::")`、不再靠行首旗標——
    # 換回 splitlines() 只會多切幾段、多消毒幾次，方向安全。靶保留是為了讓日後有人再引入行首旗標、使這個突變變成被殺時印出 ⚠（rc 不變，沒有任何測試會失敗）。
    "輸出邊界的行定義（runner 的，不是 splitlines）",
    # R44（#33 verify R43 第 4 列）：strict TAIL 的 `(?!-)` 是**第二層**。`flat_step_rules` 先跑 R1——`PIPED_RE` 自己也有 `(?!-)`——所有以 `-` 開頭的未加引號路徑
    # （`python3 -Xneutralise.py`、`-Wneutralise.py`、`-cneutralise.py`）在 R1 就被擋下、根本到不了文法的 TAIL；加了引號的形式（`""-X…`、`''-X…`）由別條規則
    # （路徑必須是單一未加引號字面）擋下，拿掉 TAIL 的 `(?!-)` 判定相同。**關掉它，哪一行輸出會變：沒有**（R44 實測五種寫法，基準與突變版逐字相同）。
    # 保留這一層是為了 R1 哪天改動時文法不單獨放行選項形狀的路徑；PIPED_RE 那一層另有靶（上面「路徑可以以 `-` 開頭」）。
    "FLAT：過濾器路徑可以以 `-` 開頭（R44 第 4 列 → bypass-r44-python-option-path）",
    # #81：`flat_step_rules` 的 R4（#81 起宣告的 step 也管）用同一個 `gh_literal` 先擋下帶非字面運算式的每一種 step，`flat_substitute` 的兩個呼叫點都在它之後——
    # 沒有任何輸入走得到這一支，關掉它沒有一行輸出會變。保留是為了 R4 哪天改動時文法不單獨放行；R4 自己另有兩個靶（清單最後），
    # 兩層一起拿掉時的外流由 `oracle_selfcheck.py` 的「payload 脈絡：運算式規則關掉、正面文法接受非字面（突變）」釘著。
    "FLAT：非字面的 runner 運算式照樣代換（R42；#81 起是第二層）",
    # R14 requirements F3：R13 把「pack_name 讀取的 containment」放進這裡，理由是「讀取結果不輸出」——假的：
    # check_bumped 的「找不到名為 X 的 pack」會 print(pack_name)，守衛拿掉時 repo 外 symlink 的 name 就進 log。
    # DA-5 預言的後門一輪之後就實現了。現在它有測試網（test_pack_name_containment_keeps_outside_name_out_of_log），
    # 從這裡移除。**每一條進來的靶都要能回答「關掉它，哪一行輸出會變」——答不出來就不是 equivalent，是沒測試。**
}


def suite_of(entry):
    """靶的第四欄選守備單位；省略＝`validate`（既有 114 個靶不用動）。"""
    return entry[3] if len(entry) > 3 else "validate"


def _on_term(signum, _frame):
    """R15 requirements F9：SIGTERM／SIGHUP（不是 Ctrl-C）砍掉一輪時，被 mutate 的 validate.py 無聲留在工作樹——
    BaseException 那條還原路徑只在 KeyboardInterrupt 才會走。把終止訊號轉成 SystemExit（同樣是 BaseException），
    讓同一條路徑還原並印提示。SIGKILL 仍救不了：那正是還原提示叫人跑 `git checkout` 的原因。"""
    raise SystemExit(128 + signum)


def install_restore_signals():
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, _on_term)


def _apply(name, old, new, src):
    """回傳 mutate 後的原始碼。靶不唯一時 raise —— 不默默替換第一個（見模組 docstring）。"""
    if old == "__SPECIAL_NOBASE__":
        i = src.index("    if not base:\n")
        # #42：no-base 分流搬進 resolve_cmp_base 之後，它後面緊接的是 R4 的 rev-parse 註解（R6 那句留在
        # check_bumped）。錨點跟著換，被替換的範圍仍然恰好是 no-base 那一段。
        j = src.index("    # #33 verify R4：先前只堵 returncode != 0。")
        return src[:i] + "    if not base:\n        return\n" + src[j:]
    n = src.count(old)
    if n != 1:
        raise ValueError(f"靶在目標檔中出現 {n} 次（需恰好 1 次）")
    return src.replace(old, new)


# #109：`oracle_selfcheck.py` 缺平台工具（`REQUIRES`：`sandbox-exec`、`/bin/dash`）時把那一項印成這一行、照樣 rc=0。對突變量測來說那一項等於不存在：只被它殺掉的靶在這個平台上會存活，
# 而基準驗證是綠的，看不出來。這個樣式從基準驗證的**完整** stdout 讀（不是 `precheck_suites` 回傳的 2000 字尾巴）。字樣與 `oracle_selfcheck.SKIP_LINE` 是同一行，改要兩邊一起改
# （`test_validate.py` 的 `test_mutation_skip_line_matches_what_oracle_selfcheck_prints` 把兩邊接起來）。
SKIP_RE = re.compile(r"^↷ 第 (\d+) 項 (.*)：跳過（沒有 (.+?)，或它在這裡跑不起來）$", re.M)


def skipped_items(stdout):
    """基準驗證的輸出裡，因為缺平台工具而跳過的項目：`[(項次, 說明, 缺的工具)]`，照輸出的順序。"""
    return [(int(n), what, tool) for n, what, tool in SKIP_RE.findall(stdout)]


def precheck_suites(suites, skipped=None):
    """對每個守備單位的驗證指令各跑一次（同指令＋同工作目錄去重），回傳紅的 `[(suite, rc, 輸出尾巴)]`。
    R28 D9：綠底線是 mutation 量測的前提——基準紅時「殺掉」與「什麼都沒量到」分不開（R9 M15 的洞）。
    測試網：`test_mutation_precheck_runs_every_suite_command`（用假 suite 釘「每條指令恰好跑一次、任一紅就點名」）。
    #109：`skipped` 給一個 dict 時，把每個守備單位的基準驗證裡因為缺平台工具而跳過的項目填進去（`{suite: [(項次, 說明, 工具)]}`；沒有跳過的守備單位不出現）。回傳值不變。"""
    seen, failures = {}, []
    for name, (_f, cmd, cwd) in suites.items():
        key = (tuple(cmd()), str(cwd))
        if key not in seen:
            r = subprocess.run(list(key[0]), cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
            seen[key] = (r.returncode, r.stdout[-2000:] + r.stderr[-2000:], skipped_items(r.stdout))
        rc, tail, skips = seen[key]
        if rc != 0:
            failures.append((name, rc, tail))
        if skips and skipped is not None:
            skipped[name] = list(skips)
    return failures


def cacheable(suite, skipped):
    """這個守備單位這一輪新量到的結果能不能寫進快取檔（#109）：基準驗證有項目因為缺平台工具被跳過的不行，理由見 `main()` 寫入的地方。"""
    return suite not in skipped


def skip_notice(skipped, sel_suites=None, withheld=None):
    """#109：基準驗證有項目因為缺平台工具被跳過時要印的告示（空 dict 回空清單）。逐個守備單位點名被跳過的項次與缺的工具，並說明三件事：跳過不算通過；
    這些守備單位的結果不能與有那個工具的平台互相比較；這一輪它們的新結果不寫進共用的快取檔。`sel_suites`（這一輪選到的靶所屬的守備單位）給了的話，
    標出哪些守備單位這一輪根本沒有靶；`withheld`（`{suite: 沒寫進快取的結果數}`）在收尾時給。"""
    if not skipped:
        return []
    lines = ["⚠ 缺少平台工具：下列守備單位的基準驗證有項目被跳過（跳過不算通過，那些項目在這個平台上沒有量到）："]
    for name, items in skipped.items():
        tools = sorted({t for _n, _w, t in items})
        note = "" if sel_suites is None or name in sel_suites else "（這一輪沒有選到它的靶）"
        lines.append("  守備單位 `%s`%s：第 %s 項被跳過，缺 %s" % (name, note, "、".join(str(n) for n, _w, _t in items), "、".join(tools)))
        for n, what, tool in items:
            lines.append("    第 %d 項（缺 %s）：%s" % (n, tool, what))
    lines.append("  這些守備單位的結果**不能**與有這些工具的平台的結果互相比較：只被這些項目殺掉的靶，在這裡會是「存活」。")
    lines.append("  這一輪這些守備單位**新量到**的結果不寫進快取檔（快取檔進了版控，會被帶到有這些工具的平台上）；鍵相同的既有條目照常沿用。")
    if withheld:
        lines.append("  沒有寫進快取檔的結果：%s。" % "、".join("`%s` %d 筆" % (k, v) for k, v in withheld.items()))
    return lines


def check_targets_only():
    """只驗每個靶是否恰好命中一次 —— 秒級，可以進 CI（#33 verify R9 M11/M24）。

    完整的 mutation 量測太慢（一輪 = 靶數 × 全套測試；實測數字見 `scripts/test_validate.py` 檔頭），不適合每個 PR 跑。但**靶清單
    相對 validate.py 的漂移**是可以便宜擋住的：有人改動被 mutate 的那幾行、或搬走一道閘門，
    靶就對不上。先前這件事只有在有人手動跑整輪時才會發現，而「忘了跑」是預設。
    """
    srcs = {k: f.read_text(encoding="utf-8") for k, (f, _c, _d) in SUITES.items()}
    src = srcs["validate"]
    broken = []
    # R13（regression R13-6）：EXPECTED_SURVIVE 只是名字集合 —— 靶被改名或刪掉後，這裡的名字會靜默
    # 失效（那個靶重新變成「要人判讀的存活」，或更糟：一個不存在的名字永遠「預期存活」）。
    names = {e[0] for e in MUTATIONS}
    for n in sorted(EXPECTED_SURVIVE - names):
        broken.append((n, "列在 EXPECTED_SURVIVE 但 MUTATIONS 裡沒有這個靶"))
    for entry in MUTATIONS:
        name, old, _new = entry[0], entry[1], entry[2]
        where = suite_of(entry)
        if old == "__SPECIAL_NOBASE__":
            # #33 verify R10 M5：先前只驗兩個 anchor 的其中一個、而且沒驗唯一性 ——
            # 於是它印「全部恰好命中一次」時，另一個 anchor（一句**註解**）可能早就
            # 被改掉了。`_apply` 用 `index()` 找兩個 anchor，兩個都得在、都得唯一。
            for anchor in ("    if not base:\n",
                           "    # #33 verify R4：先前只堵 returncode != 0。"):
                n = src.count(anchor)
                if n != 1:
                    broken.append((name, f"special anchor {anchor!r:.40} 出現 {n} 次（需 1 次）"))
            continue
        n = srcs[where].count(old)
        if n != 1:
            broken.append((name, f"在 {SUITES[where][0].name} 中出現 {n} 次（需恰好 1 次）"))
    if broken:
        print(f"::error::mutation 靶清單與被守備的檔漂移了（{len(broken)} 個對不上）—— "
              "改動閘門時請一併更新 scripts/mutation_check.py 的 MUTATIONS")
        for n, why in broken:
            print(f"  - {n} | {why}")
        return 1
    print(f"mutation 靶清單 {len(MUTATIONS)} 個全部恰好命中一次 ✓"
          "（這只驗靶解析得到，不代表測試抓得到 —— 那要跑完整輪）")
    return 0


def main():
    # #33 verify R10 M6：先前是 `if "--check-targets" in sys.argv[1:]` —— 手寫解析，
    # 打錯旗標（`--check-target`）會被靜默忽略，然後**直接跑整輪（一小時量級）的就地改寫迴圈**。
    # R9 才剛把 validate.py 的同一種解析拆掉，理由逐字適用於這裡。
    ap = argparse.ArgumentParser(
        prog="mutation_check.py",
        description="量測 test_validate.py 的鑑別力：逐一關掉 validate.py 的判定條件。")
    ap.add_argument("--check-targets", action="store_true",
                    help="只驗每個靶是否恰好命中一次（秒級，CI 會跑），不執行 mutation")
    ap.add_argument("--only", metavar="I,J,…",
                    help="只跑這些靶（MUTATIONS 的 0-based 索引，逗號分隔）；每個靶另印一行 `RESULT\\t<索引>\\t<結果>`")
    ap.add_argument("--jobs", type=int, default=1, metavar="N",
                    help="平行跑 N 個 worker（R39）：各自在一份 repo 副本（不含 .git）裡改寫與驗證，本樹不被改動")
    ap.add_argument("--cache", metavar="PATH", help="結果快取檔（預設 scripts/mutation-cache.json）")
    ap.add_argument("--no-cache", action="store_true", help="不讀快取、全部重跑（結果仍寫回），`oracle-inverted` 的靶每一個都跑整套、不先跑說明點名的項目（#119）——發版前的量測用這個")
    ap.add_argument("--explain-cache", action="store_true",
                    help="只算鍵（秒級）：印現在的環境指紋、它與快取檔記的差在哪一項、每個守備單位有幾個靶的鍵在快取檔裡；不跑前置檢查、不跑任何靶、不寫快取")
    ap.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)   # `--jobs` 內部用：不做前置檢查
    try:
        args = ap.parse_args()
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    if args.check_targets:
        return check_targets_only()
    if args.jobs < 1:
        print("✗ --jobs 必須 ≥ 1", file=sys.stderr)
        return 2
    try:
        sel = (list(range(len(MUTATIONS))) if args.only is None
               else sorted({int(x) for x in args.only.split(",") if x.strip()}))
    except ValueError:
        print("✗ --only 要逗號分隔的整數索引", file=sys.stderr)
        return 2
    if args.only is not None and not sel:        # `--only "$LIST"` 而 LIST 是空的：不是「全部」，也不是「跑完 0 個、一切正常」
        print("✗ --only 沒有給任何索引", file=sys.stderr)
        return 2
    if any(not 0 <= i < len(MUTATIONS) for i in sel):
        print("✗ --only 的索引超出範圍（0..%d）" % (len(MUTATIONS) - 1), file=sys.stderr)
        return 2
    t0 = time.monotonic()
    # **快取**（R39，使用者提議）：key 是「突變後被改寫檔的**原文** ＋ 守備單位讀得到的輸入檔 ＋ 驗證指令與判定規則（#91）＋ 工具版本與環境指紋」。
    # key 相同 ⇒ 驗證指令看到的東西逐位元組相同、量法也相同 ⇒ 結果相同，直接沿用。（R39 用剝掉註解與 docstring 的 AST，R40 改成原文——
    # `test_validate.py` 讀 `# READ-SITE` 註解，#33 verify R39 第 4 列；R41 第 17 列指出這裡的說明沒跟著改。）
    # 判斷「有沒有改變」的是雜湊，不是人對「是不是大改版」的判斷——一行 `#` 就可能改變某個靶的生死（R37 S29-6）。
    # 知道但不在 key 裡的一項：這棵樹有沒有 `.git`。`--jobs` 的副本沒有，selfcheck 的歷史重抽在那裡會跳過；凍結表另有一份獨立紀錄守著同一件事（見 `oracle_history.py`）。
    # key 若漏了某個輸入，快取會安靜地給出舊答案：所以發版前的量測用 `--no-cache`，摘要也分開印「重跑」與「沿用」。
    cache_path = pathlib.Path(args.cache) if args.cache else CACHE
    use_cache = not args.worker
    # `--no-cache` 只是「這一輪不沿用」：舊紀錄照樣讀進來，存檔時併回去（R39 實際踩到：`--only 389 --no-cache` 讓 433 筆
    # 只剩 1 筆）。key 對**所有**靶都算——存檔時只留現行 key，過期的清掉，快取大小以靶數為上限（前一版一輪後長到 868 筆）。
    stored, fp_stored, fp_problem = load_cache(cache_path, with_fingerprint=True) if use_cache else ({}, None, None)
    cache = {} if args.no_cache else stored
    keys, results = {}, {}
    fp_now, fp_state, fp_lines = None, "none", []
    if use_cache:
        bad = cache_unreadable(cache_path)
        if bad:
            print("⚠ 快取檔讀不懂（%s）：這一輪當成空的，一筆都不沿用；有寫入時會整份換成新的。要留著舊的，現在先停下來另存一份。快取檔：%s" % (bad, cache_path), flush=True)
        originals = {k: f.read_text(encoding="utf-8") for k, (f, _c, _d) in SUITES.items()}
        digests, tools, rules = {}, tool_versions(), judging_rules()
        fp_now = fingerprint_record(tools)
        for i in range(len(MUTATIONS)):
            entry = MUTATIONS[i]
            where = suite_of(entry)
            try:
                mutated = _apply(entry[0], entry[1], entry[2], originals[where])
            except (ValueError, IndexError):
                continue                         # 靶壞：不快取，照常跑到那條路徑去報
            if where not in digests:
                # 兩個快取檔都不算輸入：這一輪用的，和預設位置的那一份——用 `--cache <別的檔>` 量完再放回預設位置時，鍵要相同。
                digests[where] = suite_digest(SUITES[where][1](), SUITES[where][2], SUITE_INPUTS.get(where, []), {cache_path.resolve(), CACHE.resolve()}, rules, SUITES[where][0])
            keys[i] = target_key(where, SUITES[where][0], mutated, digests[where], tools)
            if i in sel and keys[i] in cache:
                results[i] = tuple(cache[keys[i]]) + (True,)
        # #91：鍵對不上時，先說快取檔記的環境指紋與現在的差在哪一項——在前置檢查之前印（前置檢查是分鐘量級，鍵全部對不上時接著是整輪重跑），收尾再印一次。
        fp_state, fp_lines = fingerprint_report(fp_stored, fp_problem, fp_now, tools, bool(stored))
        still = len(set(stored) & set(keys.values()))
        if fp_state == "differs" and still:
            fp_lines.append("  （但快取檔裡仍有 %d 筆的鍵與現在的相同：指紋欄位與條目不是同一次寫入的，以鍵為準。）" % still)
        for line in fp_lines:
            print(line, flush=True)
    if args.explain_cache:
        return explain_cache(sel, keys, stored, fp_now, cache_path) if use_cache else 2
    run_sel = [i for i in sel if i not in results]
    # #33 verify R9 M15：先前沒有綠底線前置檢查。測試套件本身是紅的時候（例如有人正在
    # 改 validate.py 改到一半），**每一個 mutation 都會被判為「殺掉」** —— harness 回報
    # 漂亮的「0 存活」，而它其實什麼都沒量到。這是它自己版本的「肯定式綠燈」。
    # R28 D9（G-R29-4）：前置檢查先前只跑 `test_validate.py`。R27 把守備範圍擴到 lint 之後，lint 靶的
    # 生死由 `--selftest` 判——而 selftest 紅的時候每個 lint 靶都被判「殺掉」，同一個洞換個 suite 又開了。
    # 現在對 SUITES 裡每一條不同的驗證指令各跑一次，任一紅就整輪不跑、點名是哪個 suite。
    # 全部命中快取時**也要跑**（#33 verify R39 第 4 列）：R39 以為「那些結果是在綠底線下量的」就夠了，但底線可以因為
    # 不在 key 裡的東西變紅，快取卻照樣回「殺掉」——R9 M15 的洞以快取的形狀重開。worker 由父行程檢查過。
    # #109：基準驗證是綠的，但其中有項目因為缺平台工具被跳過（`oracle_selfcheck.py` 的 `REQUIRES`）時，在這裡點名，收尾再印一次。
    skipped = {}
    if not args.worker and not precheck_ok(skipped):
        return 1
    sel_suites = {suite_of(MUTATIONS[i]) for i in sel}
    for line in skip_notice(skipped, sel_suites):
        print(line, flush=True)
    for i in sel:
        if i in results:
            kind = results[i][0]
            print({"killed": "  沿用 殺掉 ", "survived": "  沿用 存活 "}.get(kind, "  沿用 靶壞 ") + MUTATIONS[i][0], flush=True)
            if args.only:                        # `--only` 承諾每個靶一行 RESULT，不論是否沿用（R39 verify 第 17 列）
                print(f"RESULT\t{i}\t{kind}", flush=True)
    if args.jobs > 1 and run_sel:
        fresh = run_parallel(run_sel, args.jobs, named_first=not args.no_cache)
    else:
        fresh = run_serial(run_sel, emit=bool(args.only), named_first=not args.no_cache)
    current = set(keys.values())
    merged = {k: v for k, v in stored.items() if k in current}
    withheld = {}
    for i, (kind, why) in fresh.items():
        results[i] = (kind, why, False)
        if kind == "broken" and i in keys:
            merged.pop(keys[i], None)            # #120：判不出來時舊結果也不留——留著的話，照訊息重跑這個靶會直接沿用它
        if use_cache and i in keys and kind != "broken":
            # #109：守備單位的基準驗證有項目因為缺平台工具被跳過時，它這一輪新量到的結果不寫進快取檔——「存活」可能只是因為殺它的那一項沒跑，
            # 而鍵裡沒有記「哪些項目被跳過」（指紋有 `sandbox-exec` 的狀態，沒有 `/bin/dash` 在不在），寫進去之後可能在有那個工具的平台上被當成同一個答案沿用。同一個守備單位一律不寫（殺掉的也不寫：規則只有一條，不必逐筆判斷是哪一項殺的）。
            if not cacheable(suite_of(MUTATIONS[i]), skipped):
                withheld[suite_of(MUTATIONS[i])] = withheld.get(suite_of(MUTATIONS[i]), 0) + 1
                continue
            merged[keys[i]] = [kind, why]
    # #109：這一輪的新結果全部因為上面的規則沒寫時，不為了它們重寫快取檔（`merged != stored` 仍然會寫：過期的鍵照常清掉）。
    if use_cache and (len(fresh) > sum(withheld.values()) or merged != stored):
        save_cache(cache_path, merged, fp_now)
    killed = [MUTATIONS[i][0] for i in sel if results[i][0] == "killed"]
    survived = [(MUTATIONS[i][0], results[i][1]) for i in sel if results[i][0] == "survived"]
    broken = [(MUTATIONS[i][0], results[i][1]) for i in sel if results[i][0] == "broken"]
    if args.worker:
        return 1 if broken else 0
    reused = sum(1 for i in sel if results[i][2])
    rc = report(killed, survived, broken, time.monotonic() - t0, args.jobs, n_rerun=len(sel) - reused)
    if use_cache:
        why = ("（--no-cache：這一輪不沿用，結果仍寫回快取）" if args.no_cache
               else "（沿用的條件：key 相同——突變後的程式碼、守備單位的輸入、驗證指令、判定規則、工具版本都沒變；發版前的量測請加 --no-cache）")
        print(f"\n快取：沿用 {reused} 靶、重跑 {len(sel) - reused} 靶{why}。快取檔：{cache_path}")
        if fp_state not in ("none", "same"):    # 開頭印過一次，隔著整輪的輸出；「沿用 0」的原因要在摘要旁邊看得到（#91、#118）
            for line in fp_lines:
                print(line)
    notice = skip_notice(skipped, sel_suites, withheld)   # #109：前置檢查之後印過一次，隔著整輪的輸出；摘要旁邊要看得到
    if notice:
        print()
        for line in notice:
            print(line)
    return rc


def explain_cache(sel, keys, stored, fp_now, cache_path):
    """`--explain-cache`（#91；做法出自 #118 的收尾：一支只算鍵的腳本，兩個環境各跑一次，逐行比對指紋就看到差在哪一行）。
    只印工具本來就會算的東西：現在的環境指紋、每個守備單位有幾個靶的鍵在快取檔裡。不改變任何判定——真的要沿用時仍照原路徑跑，前置檢查一律會跑。"""
    print("\n現在的環境指紋（本機路徑已遮，與寫進快取檔的是同一份；sha256 %s）：" % fp_now["sha256"])
    for line in fp_now["items"]:
        print("  " + line)
    per, nokey = {}, 0
    for i in sel:
        where = suite_of(MUTATIONS[i])
        n = per.setdefault(where, [0, 0])
        n[0] += 1
        if i not in keys:
            nokey += 1
        elif keys[i] in stored:
            n[1] += 1
    print("\n各守備單位：靶數／鍵在快取檔裡的數（快取檔：%s，%d 筆）" % (cache_path, len(stored)))
    for where, (n, hit) in per.items():
        print("  %-18s %4d / %d" % (where, n, hit))
    print("  %-16s %4d / %d" % ("合計", sum(n for n, _ in per.values()), sum(h for _, h in per.values())))   # 兩個全形字佔四格
    if nokey:
        print("  （%d 個靶算不出鍵：靶壞，見 --check-targets）" % nokey)
    print("\n只算了鍵：沒有跑前置檢查，沒有跑任何靶，快取檔沒有被寫入。鍵不在快取檔裡的靶，照預設路徑跑時會重跑。")
    return 0


def _killer_evidence(out, err):
    """被殺的靶的殺手證據（R64，#33 verify R63 DA：前一版只記 rc≠0，『殺掉』不記是哪一項殺的，負載敏感的項目假紅時分不出來）：
    驗證輸出裡前三行失敗訊息（`✗`、`FAIL`、`not ok`、`ERROR:` 開頭），沒有就取最後一行非空輸出；每行截到 160 字，去掉 tab 與換行（`RESULT` 行是單行、以 tab 分欄）。
    R66（R65 logic L）：加上 unittest 的 `ERROR:`——測試本身出例外時，前一版只記到最後一行 `FAILED (errors=N)`，看不出是哪個測試、是不是環境錯誤。
    R66（R65 security／DA L）：每行先經 `_mask_local_paths`，證據會寫進公開 repo 的 `mutation-cache.json`。"""
    lines = [_mask_local_paths(l.strip()) for l in (out + "\n" + err).splitlines()]
    hits = [l for l in lines if l.startswith(("✗", "FAIL", "not ok", "ERROR:"))][:3]
    if not hits:
        hits = [l for l in lines if l][-1:]
    return " ‖ ".join(h[:160] for h in hits).replace("\t", " ")


# 已知限制（R69 logic、Codex；R70 沒有改）：這個字元類只認 ASCII。家目錄是 `/u/me` 時，另一個目錄 `/u/me甲/file`、`/u/meé/file` 的前綴也會被換成 `~`（變成 `~甲/file`、`~é/file`）——
# 多遮了別的路徑，不是漏遮自己的；家目錄本身含非 ASCII 字元時遮得對（2026-11-10 實測）。
_PATH_CH = r"A-Za-z0-9_+~\-"   # 字元類的內容；`-` 跳脫，後面再接 `.` 也不會變成範圍
_PER_USER_TMP_RE = re.compile(r"(?:/private)?/var/folders/[A-Za-z0-9_+-]{2}/[A-Za-z0-9_+-]+(?:/[A-Za-z0-9](?![%s.]))?" % _PATH_CH)
_SHARED_TMP = frozenset({"/tmp", "/private/tmp", "/var/tmp", "/private/var/tmp"})


def _sub_path(s, p, repl):
    """把 `p` 當成完整路徑或路徑前綴換掉：後面接的不能是路徑字元（`tmp-backup` 不是 `tmp`），句點後面再接路徑字元也不算邊界（`me.bak`）。
    前面不設邊界：`/host/Users/me` 這種掛載路徑一樣帶著使用者名稱，多遮比漏遮安全。"""
    return re.sub(re.escape(p) + r"(?![%s]|\.[%s])" % (_PATH_CH, _PATH_CH), lambda _m: repl, s)


def _mask_local_paths(s):
    """R66：殺手證據不得帶每個使用者不同的路徑。換掉：這次的暫存目錄（`tempfile.gettempdir()` 與它的 realpath）→ `<TMPDIR>`；
    macOS 每個使用者的 `/var/folders/<兩碼>/<雜湊>`（含其下一層的單字元子目錄 `T`／`C`／`X`／`0`）→ `<TMPDIR>`；家目錄（與它的 realpath）→ `~`。
    為了不外流：證據欄不進快取鍵。`suite_digest` 也用它把驗證指令裡的家目錄換成固定字樣，所以改這裡的規則可能讓整組的鍵都換掉。遮的是**執行者自己**的家目錄與暫存目錄（各兩個拼法：原樣與 realpath）；別人的家目錄、同一個目錄的其他別名不在這裡遮，
    由 `test_validate.py` 的 `test_committed_mutation_cache_has_no_per_user_paths` 在提交前擋（R69 Codex：前一版的說明讀起來像「任何使用者的路徑」）。
    R68（R67 logic／security／requirements／Codex L）：比對要有路徑邊界（`_sub_path`）；沒有尾斜線的家目錄也遮；共用的系統暫存目錄
    （`_SHARED_TMP`）不遮，前一版在 `TMPDIR=/tmp` 時把訊息裡的 `/private/tmp` 換掉；使用者設定的短 TMPDIR（例如 `/a`）照遮，前一版的
    `len > 4` 把它排除了；`/var/folders/…/0` 與沒有子目錄的 `/var/folders/<兩碼>/<雜湊>` 也遮。"""
    def spellings(path):
        # R70（R69 logic）：realpath 要在去掉尾斜線**之前**取——路徑是 `/`（沒有家目錄的容器、`TMPDIR=/`）時，去掉尾斜線剩空字串，`realpath("")` 是目前的目錄，
        # 前一版因此把目前的目錄當成家目錄遮成 `~`。去掉尾斜線後是空字串或單一字元的拼法不遮。
        return sorted({q.rstrip("/") for q in (path, os.path.realpath(path)) if len(q.rstrip("/")) > 1}, key=len, reverse=True)
    for p in spellings(tempfile.gettempdir()):
        if p not in _SHARED_TMP:
            s = _sub_path(s, p, "<TMPDIR>")
    s = _PER_USER_TMP_RE.sub("<TMPDIR>", s)
    for p in spellings(os.path.expanduser("~")):
        s = _sub_path(s, p, "~")
    return s


# ── 先跑說明點名的項目（#119）──────────────────────────────────────────────────────────
# `oracle-inverted` 的驗證指令是整套 `oracle_selfcheck.py`（一百多項，跑完才停），被殺的靶也要全部跑完，而靶的說明多半已經寫了是哪一項殺它。所以先只跑點名的項目，
# 有紅（而且歸因到突變，見下面的 `attribute_red`）就判殺；沒有才跑整套。**判定不變**：點名的項目是整套的子集，它紅整套一定紅；它沒紅時照舊由整套決定，所以說明點錯、點漏、點到在這個平台被跳過的項目，代價都只是慢，不會變成存活。
# 前提是項目彼此獨立（單獨跑與在整套裡跑結果相同）：每一項各自起一個神諭行程、用自己的暫存目錄（`oracle_selfcheck.run_items`）。
# 開著的時候，被殺的靶的證據只有點名的那幾項；要看整套有哪些項目紅，用 `--no-cache`（發版前的量測），它不先跑點名的項目。
ITEM_SUITES = frozenset({"oracle-inverted"})   # 驗證指令收 `--list`（印項目表）與 `--only 代號,…` 的守備單位
# 與 `oracle_selfcheck.RED_LINE` 是同一行，改要兩邊一起改（`test_validate.py` 的 `test_mutation_red_line_matches_what_oracle_selfcheck_prints` 把兩邊接起來）。
RED_RE = re.compile(r"^（紅的項目 (\d+) 個：(.+)）$", re.M)


def red_items(stdout):
    """驗證輸出裡紅的項目的代號，全部，不截斷；沒有那一行（沒有紅，或根本沒跑完）回空清單。"""
    m = RED_RE.findall(stdout)
    ids = m[-1][1].split("、") if m else []
    return ids if m and len(ids) == int(m[-1][0]) else []


def suite_items(cmd, cwd):
    """守備單位的項目表（`--list`）：`[(代號, [稱呼…], 說明)]`。讀不到就回空清單——沒有項目表就沒有點名，照舊跑整套。"""
    try:
        r = subprocess.run(cmd + ["--list"], cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
        rows = json.loads(r.stdout) if r.returncode == 0 else []
        return [(str(key), [str(n) for n in names], str(what)) for key, names, what in rows]
    except (OSError, ValueError, TypeError, subprocess.SubprocessError):
        return []


def named_items(desc, rows):
    """靶的說明點名的殺手項目的代號，照項目表的順序。只看第一個 `→` 之後（說明的慣例：`… → 殺手`；前半段的引號與數字講的是突變本身），三種寫法：
    「selfcheck 77」「oracle_selfcheck.py 第 1 項」（後面可以接 `、78`、`與 78`）的編號；項目的稱呼（探針檔名、`--selftest-aud`、「逐目標履行」）；`「…」` 裡的字是某一項說明的一部分（結尾的 `…` 不算）。"""
    where = desc.partition("→")[2]
    nums = {n for m in re.finditer(r"selfcheck(?:\.py)?\s*(?:第\s*)?(\d+(?:\s*[、／與]\s*\d+)*)", where) for n in re.findall(r"\d+", m.group(1))}
    labels = [t for t in (x.rstrip("…").strip() for x in re.findall(r"「([^「」]+)」", where)) if t]
    return [key for key, names, what in rows
            if key in nums or any(re.search(r"(?<![A-Za-z0-9-])%s(?![A-Za-z0-9-])" % re.escape(n), where) for n in names) or any(t in what for t in labels)]


# ── 殺掉要歸因到突變（#120）────────────────────────────────────────────────────────────
# selfcheck 有項目會因為環境而紅：神諭的步驟有 5 秒逾時（`oracle.TIMEOUT_S`），機器忙的時候最可能是第 71 項的深目錄樹先建不完（R70 的正式量測裡紅過的就是它），那一格變成「量不到（逾時）」、可比的 step 不足、項目紅，與突變無關。
# 基準驗證擋不到：它只在開跑時驗一次，負載是之後才上來的。所以一項在突變體上紅了之後，馬上在**未突變**的樹上單獨跑它（對照），綠了再在突變體上單獨跑一次，仍然紅才算是突變造成的。
# 對照夾在兩次之間，不是排在最後：負載一路下降時，「紅、紅、對照綠」會把負載造成的紅算給突變。這裡不維護「已知會因環境而紅的項目」清單——那份清單要靠人補，漏一項就回到原樣。
MIN_FREE = 1 << 30       # 1 GiB。#163 那一輪在可用空間低於它的 24 分鐘裡陸續出現 `Errno 28`
DISK_FULL_RE = re.compile(r"No space left on device|\[Errno 28\]|\bENOSPC\b|Disk quota exceeded|\bEDQUOT\b")


def disk_trouble(output, paths):
    """紅的那一次是不是磁碟滿了造成的（#163）：回原因，不是就回空字串。`output` 是驗證指令的 stdout 加 stderr，`paths` 是它會寫的地方。
    先看訊息：滿過之後可能馬上又有空間（別的行程刪了暫存檔）。再看可用空間：被測的程式常把錯誤吞掉，訊息也可能是別的語言。"""
    m = DISK_FULL_RE.search(output)
    if m:
        return "驗證輸出裡有「%s」" % m.group(0)
    for u in map(shutil.disk_usage, paths):
        need = min(MIN_FREE, u.total // 20)      # 總共不到 20 GiB 的檔案系統按比例：800 MB 的 tmpfs 清得再空也到不了 1 GiB
        if u.free < need:
            return "跑完時可用空間只剩 %d MB（低於 %d MB）" % (u.free >> 20, need >> 20)
    return ""


def attribute_red(item, run_mutant, run_original):
    """突變體上紅了的一項是不是突變造成的，回 `(判定, 突變體再跑的那一次)`：`"mutation"`（對照綠、突變體再跑一次仍紅）、`"transient"`（突變體再跑一次就沒有再紅）、
    `"environment"`（對照不是綠的）、`"unmeasured"`（對照綠，但再跑的那一次沒有量到這一項：被跳過，或沒有跑完）。
    單獨跑一項時被跳過（rc=0，沒有量到；`sandbox-exec` 的可用性檢查在高負載下會逾時）不算綠。
    `item` 是代號；`None` 是整套（沒跑完、沒有列出紅的項目時）——這時比的是「有沒有跑完」，不是「是不是全綠」：對照跑完了、突變體兩次都沒跑完，差別就來自突變，
    對照裡有沒有別的項目因為負載而紅不相干。再跑那一次跑完了就是 `"transient"`，由呼叫端看它列出的紅項。"""
    if item is None:
        def finished(r):
            return r.returncode == 0 or bool(red_items(r.stdout))
        if not finished(run_original([])):
            return "environment", None
        again = run_mutant([])
        return ("transient" if finished(again) else "mutation"), again

    def green(r):
        return r.returncode == 0 and not skipped_items(r.stdout)
    if not green(run_original([item])):
        return "environment", None
    again = run_mutant([item])
    if green(again):
        return "transient", again
    return ("mutation" if item in red_items(again.stdout) else "unmeasured"), again


def judge_items(desc, rows, run_mutant, run_original, named_first=True):
    """收 `--only` 的守備單位的一個靶：回 `(結果, 說明)`。`run_mutant(代號清單)`、`run_original(代號清單)` 在突變體／未突變的樹上跑那幾項，空清單是整套。
    先只跑點名的項目（#119），紅的項目裡有一項歸因到突變就是殺掉；沒有就跑整套，同樣逐項歸因。整套裡沒有任何一項歸因到突變時：每一個紅的項目重跑都綠了就是存活
    （每一項都在這個突變體上綠過）；有項目分不出來就是「靶壞」，不寫進快取——既沒有證據說它被殺，也不能說它存活。
    證據列出那一次**全部**紅的代號，不截斷（R70 的重跑比對只能從前三條猜）。"""
    named, once = named_items(desc, rows) if named_first else [], []
    for ids in ([named] if named else []) + [[]]:
        r = run_mutant(ids)
        if r.returncode == 0:
            red = []
        else:
            red = red_items(r.stdout) or ([] if ids else [None])    # 點名的那幾項沒跑完：不採用，交給整套
        verdicts, todo = {}, list(red)
        while todo:
            item = todo.pop(0)
            verdicts[item], again = attribute_red(item, run_mutant, run_original)
            if verdicts[item] == "mutation":
                scope = "只跑了點名的 %s" % "、".join(named) if ids else ("點名的 %s 沒有殺掉它，跑了整套" % "、".join(named) if named else "跑了整套")
                return "killed", "%s：紅 %s；%s未突變時綠、突變後兩次都紅 ‖ %s" % (
                    scope, _item_label(red), "" if item is None else item + " ", _killer_evidence(again.stdout, again.stderr))
            if item is None and verdicts[item] == "transient":      # 再跑那一次跑完了：它列出的紅項照樣逐項歸因，不能只憑「兩次都不是綠的」判殺
                red = red_items(again.stdout) or red
                todo += [k for k in red if k is not None]
        once += [k for k, v in verdicts.items() if v == "transient" and k not in once]   # 點名的項目那一輪紅過一次的也要寫出來，不只整套那一輪的
    unclear = ["%s 在突變體上紅，但%s" % (_item_label([k for k, v in verdicts.items() if v == kind]), why)
               for kind, why in (("environment", "在未突變的樹上現在也不是綠的（環境，例如負載）"), ("unmeasured", "再跑一次時沒有量到（被跳過，或沒有跑完）")) if kind in verdicts.values()]
    if unclear:
        return "broken", "判不出來：%s；其餘項目都沒有因為突變而紅。環境恢復之後重跑這個靶" % "；".join(unclear)
    return "survived", "%s 紅過一次，單獨重跑沒有再紅" % _item_label(once) if once else ""


def _item_label(items):
    return "、".join("整套（沒有列出紅的項目）" if k is None else k for k in items)


def run_serial(sel, emit, named_first=True):
    """就地改寫本樹、逐一跑驗證指令，回傳 {索引: (結果, 說明)}。`emit`：每個靶另印 `RESULT` 行（`--only`／worker 用）。`named_first`：見 `judge_items`（#119）。"""
    results, rows = {}, {}
    if not sel:
        return results
    originals = {k: f.read_text(encoding="utf-8") for k, (f, _c, _d) in SUITES.items()}
    install_restore_signals()
    try:
        for i in sel:
            entry = MUTATIONS[i]
            name, old, new = entry[0], entry[1], entry[2]
            where = suite_of(entry)
            target, cmd, cwd = SUITES[where]
            original = originals[where]
            try:
                mutated = _apply(name, old, new, original)
            except (ValueError, IndexError) as e:
                results[i] = ("broken", str(e))
            else:
                if mutated == original:
                    results[i] = ("broken", "替換後檔案沒變")
                else:
                    full = []
                    def run(ids, text=mutated):
                        target.write_text(text, encoding="utf-8")
                        try:
                            r = subprocess.run(cmd() + (["--only", ",".join(ids)] if ids else []), cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
                        finally:
                            target.write_text(original, encoding="utf-8")
                        if r.returncode != 0 and not full:
                            full.extend(filter(None, [disk_trouble(r.stdout + r.stderr, [cwd, tempfile.gettempdir()])]))
                        return r
                    if where in ITEM_SUITES:
                        if where not in rows:
                            rows[where] = suite_items(cmd(), cwd)
                        results[i] = judge_items(name, rows[where], run, lambda ids: run(ids, original), named_first)
                    else:
                        r = run([])
                        results[i] = ("survived", "") if r.returncode == 0 else ("killed", _killer_evidence(r.stdout, r.stderr))
                    if full and results[i][0] == "killed":
                        results[i] = ("broken", "磁碟空間不夠，這時的紅不能算是突變造成的：%s。清出空間之後重跑這個靶" % full[0])
            kind, why = results[i]
            print({"killed": "  殺掉 ", "survived": "  存活 "}.get(kind, "  靶壞 ") + name
                  + (" | " + why if why else ""), flush=True)
            if emit:
                print(f"RESULT\t{i}\t{kind}" + ("\t" + why if why else ""), flush=True)
    except BaseException:
        # #33 verify R9 M16：只有 finally 保護時，SIGINT/SIGTERM 或當機會把 `if False:`
        # 留在正式的 validate.py 裡 —— 一個被 mutate 過的 validator 看起來完全正常。
        # 這裡明確印出還原提示，讓「檔案現在可能是壞的」不會靜默。
        for k, (f, _c, _d) in SUITES.items():
            f.write_text(originals[k], encoding="utf-8")
        print("\n⚠ 中斷 —— 已把被 mutate 的檔還原。若程序被強制砍掉未跑到這裡，"
              "請執行 `git status` 與 `git checkout --` 確認。", flush=True)
        raise
    finally:
        for k, (f, _c, _d) in SUITES.items():
            f.write_text(originals[k], encoding="utf-8")
    return results

def precheck_ok(skipped=None):
    print("前置：確認每個守備單位未 mutate 的驗證指令都是綠的 …", flush=True)
    failures = precheck_suites(SUITES, skipped)
    for name, rc, tail in failures:
        print(f"✗ 守備單位 `{name}` 的基準驗證就沒過（rc={rc}）—— 先修綠再量 mutation，"
              "否則它的每個靶都會被誤判為『殺掉』。\n" + tail)
    return not failures


RESULT_RE = re.compile(r"^RESULT\t(\d+)\t(killed|survived|broken)(?:\t(.*))?$", re.M)


def run_parallel(sel, jobs, named_first=True):
    """`--jobs N`（R39）：串行一輪 433 靶在高負載下要 6 小時以上，每改一版就等半天。每個 worker 拿一份 repo 副本
    （不含 `.git`——與 `git archive` 的量測副本同一個條件），在副本裡以 `--only i --worker` 跑單一個靶；副本同一時間只給
    一個靶用（`queue` 借還），本樹從頭到尾不被改寫。結果依 MUTATIONS 原順序彙整，摘要與串行相同。
    worker 沒回報結果（當掉、被砍）一律算「靶壞」——fail-loud，不當成殺掉或存活。結束碼不是 0 的 worker，副本下次用之前重新複製（#163）：worker 可能停在還原之前（磁碟滿了時還原會失敗、檔案被截斷），
    留著的話，之後拿到這份副本的別的守備單位會因為那個壞檔而紅、記成殺掉。"""
    root = PACK.parent.parent
    script = pathlib.Path(__file__).resolve().relative_to(root)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="mutation-jobs-"))
    trees = queue.Queue()
    results, dirty = {}, set()
    def copy(d):
        shutil.copytree(root, d, symlinks=True, ignore=shutil.ignore_patterns(".git"))
    try:
        for k in range(jobs):
            d = tmp / ("w%d" % k)
            copy(d)
            trees.put(d)

        def one(i):
            d = trees.get()
            try:
                if d in dirty:
                    shutil.rmtree(d, ignore_errors=True)
                    copy(d)
                    dirty.discard(d)
                r = subprocess.run([sys.executable, str(d / script), "--only", str(i), "--worker"] + ([] if named_first else ["--no-cache"]),
                                   capture_output=True, text=True)
                if r.returncode:                 # 結果印出來之後還會把每個檔重寫一次，那時磁碟滿了檔案會被截斷：結果照收，副本不留
                    dirty.add(d)
                m = RESULT_RE.search(r.stdout)
                if not m or int(m.group(1)) != i:
                    dirty.add(d)
                    return i, "broken", "worker 沒有回報結果（rc=%d）：%s" % (r.returncode, (r.stdout + r.stderr)[-300:])
                return i, m.group(2), m.group(3) or ""
            except OSError as e:                 # `shutil.Error` 也是；副本建不起來時這個靶判不出來，下一個靶再試一次
                dirty.add(d)
                return i, "broken", "worker 的副本或行程建不起來：%s" % str(e)[-300:]
            finally:
                trees.put(d)

        with concurrent.futures.ThreadPoolExecutor(jobs) as ex:
            for fut in concurrent.futures.as_completed([ex.submit(one, i) for i in sel]):
                i, kind, why = fut.result()
                results[i] = (kind, why)
                name = MUTATIONS[i][0]
                print({"killed": "  殺掉 ", "survived": "  存活 "}.get(kind, "  靶壞 ") + name
                      + (" | " + why if why else ""), flush=True)
                print(f"RESULT\t{i}\t{kind}" + ("\t" + why if why else ""), flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return results


def report(killed, survived, broken, elapsed, jobs, n_rerun=None):
    # R17 DA-H：耗時別再手填。散文裡的區間會漂（R14→R17 連四輪被抓到低估），所以這一輪起
    # **由程式自己量並印出**；文件只保留粗估並指向這一行。`--jobs` 時印的也是這個行程自己量的時間：`time.monotonic()` 的差，機器睡眠期間不計（R69 DA：前一版在輸出裡把它標成「牆鐘」，R68 的量測中途睡了約 97 分鐘，兩者差了 90 分鐘）。
    # 分母只算真的重跑的靶（R39 verify 第 17 列）：沿用快取的靶沒有耗時，除進去的每靶秒數沒有意義。
    n_run = len(killed) + len(survived) + len(broken) if n_rerun is None else n_rerun
    if n_rerun == 0:
        print("\n本輪沒有重跑任何靶（全部沿用快取），不印每靶耗時。")
    elif n_run:
        print(f"\n本輪實測耗時：{elapsed/60:.1f} 分鐘 / {n_run} 靶 = 每靶 {elapsed/n_run:.1f} s"
              + (f"（--jobs {jobs}，單調時鐘，機器睡眠期間不計）" if jobs > 1 else "")
              + "（把這個數字填回 CHANGELOG 的量測段，不要沿用舊區間；不要填進 test_validate.py 檔頭——R50 起檔頭不抄量測數字）")
    expected = [n for n, _why in survived if n in EXPECTED_SURVIVE]
    survived = [(n, why) for n, why in survived if n not in EXPECTED_SURVIVE]
    print(f"\n殺掉 {len(killed)} / 存活 {len(survived)} / 預期存活 {len(expected)} / 靶壞 {len(broken)}")
    if survived:
        print("\n存活（可能缺測試，也可能是 equivalent mutant —— 逐條判讀）：")
        for n, why in survived:
            print("  - " + n + (" | " + why if why else ""))     # 紅過一次的要看得出來（#120）：時紅時綠的突變也落在這一格
    if expected:
        print("\n預期存活（列在 EXPECTED_SURVIVE；每輪仍需確認理由是否成立 —— 這個集合是可以藏東西的，R13 DA-5）：")
        for n in expected:
            print("  -", n)
    unexpected_kill = [n for n in killed if n in EXPECTED_SURVIVE]
    if unexpected_kill:
        # 被殺掉代表它變得可達了 —— 入口條件被放寬。那不是壞事，但 EXPECTED_SURVIVE 要跟著更新。
        print("\n⚠ 預期存活的靶被殺掉了（守衛變成可達，請把它從 EXPECTED_SURVIVE 移除）：")
        for n in unexpected_kill:
            print("  -", n)
    if broken:
        print("\n靶壞（mutation 定義與現行程式碼對不上，或這一輪判不出結果——原因寫在每一條後面；先處理這裡）：")
        for n, why in broken:
            print(f"  - {n} | {why}")
    # 靶壞是這支自己的缺陷，必須 fail-loud；存活留給人判讀，不當成失敗。
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
