#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""`validate.py` 的回歸測試（stdlib unittest —— CI 沒有裝 pytest，也不該為此加依賴）。

**為什麼需要這個檔**（#33 verify R7）：`validate.py` 有十餘道閘門，出貨時零測試覆蓋 ——
所有錯誤分支只在 CI 的 happy path 被執行（也就是**都沒被執行**）。#33 的六輪 verify 有
超過二十個 finding 落在這一支，其中反覆出現的形狀是「閘門在某個條件下安靜蒸發並印肯定式
綠燈」。那類缺陷用讀的抓不到，只有實際餵一份壞掉的 fixture 才會現形。

所以這裡的每一條測試都對應**一個已經真實發生過的缺陷**，而不是為了覆蓋率。

**這套測試自己的鑑別力是量出來的，不是宣稱的。** R8 的 devil's-advocate 實測指出：初版
26 條裡，20 個閘門 mutation **有 18 個存活** —— 包含 root `CLAUDE.md` 標為 CRITICAL 的版本
同步閘門，以及 R4 的頭號修正「拿不到 base → fail-loud」（後者甚至可以整段換成無條件
`return` 而全套仍綠）。而當時本檔開頭與 `test.yml` 註解都寫著「都做過
mutation」，CHANGELOG 寫「十個 mutation 逐一確認轉紅」。**那三句話會讓下一個維護者以為改動 `validate.py` 有測試網接著。**

現在用 `scripts/mutation_check.py` 量：跑一次就知道哪些閘門沒有測試網。
**完整量測的數字（靶數、殺／存活／預期存活／靶壞）、耗時、負載與量測樹的 commit 只放 CHANGELOG 的「verify R49」段，不抄在這裡**（R50 起不在檔頭預填「將要量到」的數字——量測前它是一句沒被驗證的宣稱，R50 宣稱查核 H 組抓到；理由：
本檔屬於 `validate`／`neutralise` 兩組的輸入（整個 repo 除 CHANGELOG、快取檔本身、`.git`、`__pycache__`、`.pytest_cache`），檔頭每改一個字，那兩組共一百多個靶的快取就整批失效，所以會隨每次量測變動的數字只放 CHANGELOG）。
**量測提速（R44）**：突變測試用 `LINT_SELFTEST_FAILFAST`／`LINT_SELFTEST_JOBS`／`LINT_SELFTEST_FIRST` 讓 `lint` 守備單位的 selftest 平行、第一張失敗就停、殺手 fixture 先跑——只改順序與耗時、不改判定（39 個樣本與完整 selftest 殺／存活逐個相同，CHANGELOG 有計時）；
睡眠不會讓一個靶被誤記成殺掉：驗證指令 rc≠0 才算殺，神諭的逾時用單調時鐘（睡眠不計入）、逾時前沒有任何證據就判「量不到」、不改退出碼（逾時前已觀察到外流或通道帶 PR 文字的，另依證據判；lint 放行時 rc=1）。
**R42 最終（`git archive fa9f932`，`--jobs 8`）**：456 靶 → 453 殺 / 0 存活 / 3 預期存活 / 0 靶壞，94.4 分鐘 / 456 靶 = 每靶 12.4 s（牆鐘 115.3 分鐘，睡了約 21 分鐘；開跑時負載 23.4）。最終程式碼 commit（`d31ae51`）與量測樹只差一張 fixture、selftest 的三組門檻、`oracle.py` 的類別總數與一條 `EXPECTED_SURVIVE`，
那一輪之後的文字提交讓全部守備單位的快取 key 換掉，R42 的最終快取因此是另一輪 `--no-cache` 全輪重建的；R44 起的做法是全輪量測之後只改 CHANGELOG（它不在任何守備單位的輸入裡，快取全數沿用）；落在 lint 檔頭、`oracle.py`、README 或本檔的文字改動會讓快取 key 換掉、要重跑對應的組（R46 因宣稱查核更正了這些檔的文字而整輪重跑）。
**R42 的第一輪（`4faaea2`，`--no-cache`）不是零存活**：457 靶 → 452 殺 / **2 非預期存活** / 3 預期存活，78.9 分鐘。兩個都是 R42 改動讓先前的靶失去分辨力：
`_set_prefix_line` 行尾 `;` 那一支是死碼（刪除、靶退役）；oracle 單一 payload 的 `|| :`（R42 起每組 payload 都判、取最嚴重，只改一組不改變任何判定，
重新錨定成所有 payload 一起拿掉，並補 `oracle_selfcheck.py` 的 `payload-after-failing-command` 項目）。**所以最終量測不能用改動之前的樹。**
R40 最終（`git archive 8f2d21a`）：464 個靶 → 461 殺 / 0 存活 / 3 預期存活 / 0 靶壞，75.9 分鐘 / 464 靶 = 每靶 9.8 s；
當時同一棵樹立刻重跑：464 靶全部沿用快取、203 秒。耗時不是效能指標，只是這一輪真的跑了多久。
快取的 key 是「守備單位名稱＋突變後被改寫檔的**原文**＋守備單位讀得到的輸入的雜湊＋驗證指令與判定規則（#91，見 `mutation_check.py` 的 `suite_digest`）＋執行環境指紋（跑本工具的 python 版本、每一支候選 bash 與 PATH 上 bash 的路徑與版本、PATH 上的 `python3`、PyYAML、platform、`/proc`、`/bin/sh` 的雜湊與自報身分、`ORACLE_LINT`）」，R40 起改 docstring 或註解也會讓它失效（`test_validate.py` 讀 `# READ-SITE` 註解）；不計入的只有 `.git`、`__pycache__`、`.pytest_cache`、`_NOT_READ` 點名的檔（CHANGELOG）與快取檔本身。發版前的量測用 `--no-cache`。
R40 第一次量測（`7ced8fe`，`--no-cache`）：459 靶 → 456 殺 / 0 存活 / 3 預期存活，68.0 分鐘、每靶 8.9 s。
R39 最終（`c99e4c5`）：435 靶 → 432 殺 / 0 存活 / 3 預期存活，60.6 分鐘、每靶 8.4 s；當時快取 key 還是剝掉 docstring 的 AST。
R39 之前那一輪（`bf961d1`）：殺 431 / 存活 1 / 預期存活 3——存活的是神諭續行判定的 bash 那一支，我原本想列成等價，
實際已知會分岔的形狀是同一個 run 區塊有兩條（以上）以註解續行的管線，只有一條的形狀試過不分岔（`known-r39-g-two-continued-pipelines`，見 CHANGELOG 的 R38 段）。
**R37 最終（`git archive d1014e6`，串行）**：394 個靶 → 391 殺 / 0 存活 / 3 預期存活 / 0 靶壞，327.7 分鐘 / 394 靶 = 每靶 49.9 s
（醒著的時間；牆鐘另含約 4 小時 40 分的系統休眠——電量耗盡強制睡眠，工具以單調時鐘計時所以不算進去）。
lint 靶跑的是 selftest、神諭靶跑的是 `test/oracle.py` 全集，都比純 python 套件重（反向單位跑的 `oracle_selfcheck.py` 反而很輕）——
**耗時不是效能指標，只是「這一輪真的跑了多久」**。
**R37 移植 #61 之前（`git archive 5367d9a`）**：390 個靶 → 387 殺 / 0 存活 / 3 預期存活 / 0 靶壞，265.8 分鐘 / 390 靶 =
每靶 40.9 s；當時列在 `EXPECTED_SURVIVE` 的 4 條裡，lint 的 `<<<` here-string 那一條**被殺掉了**——它的「依構造等價」論證
是錯的（見 `mutation_check.py` 那個靶旁邊的更正），已從集合移除，所以現在是 3 條。
**R35（`git archive d135f13`）**：193 個靶 → 189 殺 / 0 存活 / 4 預期存活 / 0 靶壞，146.8 分鐘 / 193 靶 = 每靶 45.6 s。
**靶清單 R35 161 → 193、R37 193 → 394（移植 #61 之前 390）、R39 394 → 435。零存活本身不是新的**——R27 的 125 靶就是 121 殺 / 0 存活 / 4 預期存活，守備範圍當時
已經是三個檔（見 CHANGELOG 的 R27 段）；變的是靶的密度，不是「第一次做到」。**寫這一段時我自己寫錯過四次**
（宣稱「第一次三檔零存活」、把 62.6 s 記成別輪的數字——這兩次當場回原文核到；每靶秒數的低端寫成 29.4 s——那個數只出現在
被這一段取代的舊檔頭、從沒進過 CHANGELOG；「被 mutate 的三個檔一行都沒動」——lint 的門檻改了四行。後兩次是發 commit 前的
對抗式宣稱查核抓到的），四次都是憑印象或憑殘文寫——**歷史數字一律回 CHANGELOG
原文核，不要從這個檔頭的殘文推斷。**
**守備範圍從 R27 起是三個檔**（`validate.py`／`lint-ci-log-filter.sh`／`neutralise.py`），**R37 起加上 `test/oracle.py`**（守備單位 `oracle` 與 `oracle-inverted`）——
R25 之前的「0 存活」對 lint 與 neutralise **結構上沒說任何事**（當時它們不在範圍內），
這是 R26 DA 診斷到方法層的那一條：「新機制沒有 RED 驗證」發作七次，根因是守備範圍寫死一個檔。
單一副本上的完整一輪，副本用 `git archive` 取（**不是 `cp -R`**：R20 有 agent 在共用 checkout 裡變異 tracked 檔，
另一個 lens 的 `cp -R` 拍到活的變異體而當時 `git status` 讀起來乾淨）。實測 **72.2 分鐘 / 114 靶 = 每靶 38.0 s**。
**這個數字現在只寫在這裡**：`mutation_check.py` 的兩處 docstring 與 `test/run.sh` 先前各抄了一份（其中一處還重複貼上了半句），R23 全部改成指回本檔 —— 一個會過期的數字散在四處，正是本 PR 反覆在抓的形狀。
**耗時不再寫固定區間**：靶數每輪在增加，而「30–40」「30–50」「30–60」連四輪被抓到低估。散文現在只寫
「靶數 × 全套測試」這個關係，實際數字由 `mutation_check.py` 收尾自己印——那一行是唯一 current 的來源。
**這個數字要怎麼讀**（R18 DA-2 的裁決，比數字本身重要）：靶是人手寫的，**顆粒度決定它看得見什麼**。
R18 抽樣三個粗靶，三個都藏著細顆粒缺口；R19 拆了三處，R20 的 DA 又在 `errors="replace"` 找到第四處
（11 個呼叫點 1 個靶）。R21 把它改成**機械不變式**而不是再手寫 9 個靶——見
`test_every_decoding_call_site_survives_undecodable_bytes`。看到「0 存活」請先問：有沒有哪個靶蓋住了兩個實作？
`EXPECTED_SURVIVE` 的 validate 那一組有 2 個：`_find_pack_at` git 分支的 `old_pack != pack_rel` 依構造不可達（R12 logic L3 / DA-6，保留為防禦）、
「換回 splitlines()」（LineSanitiser 對每一段獨立判定，過度切段只會過度消毒）。R27 到 R35 另有 lint 的 `<<<` here-string 分支
（理由是「關掉後落到 `<<` 分支而 delim 為空」）——R37 全輪 mutation 殺掉它：拿掉這個分支後，`<<<<<EOF` 後面的 `<<` 會被登記成 heredoc、對齊錯位，那個論證是錯的。
**注意這是 `mutation_check.py` 的具名靶集合**；`test/opsweep.py`（作者無關的運算子掃描）另有自己的
`EXPECTED_SURVIVE`（R40：48 條；R39：46 條；R33 時是 7 條——R32 DA-2 把 `fold_block` 的四條全部撤掉，理由本身就是那個 bug），兩者是不同的集合、不同的判準，不要混著數。R31 起 opsweep 那一組的
「依構造等價」由 `--verify-expected` 在產生語料（R40：預設組 624＋`--strict` 組 88＝712 檔；R39 時 709 檔、R31 時 468 檔）上逐檔跑出來，不是散文。規則明寫在 mutation_check.py：每一條
進來的靶都要能回答「關掉它，哪一行輸出會變」（R13 把「pack_name 讀取的 containment」列為預期存活，理由是假的——
R14 發現 dirty worktree 到得了那行 print，移出清單——現在它有測試網）。
R13 修法的 `main()` 逐閘門隔離曾讓一輪跑出 8 個假存活（守衛被刪掉後只剩一條「validator 內部錯誤」），修在
`Fixture.run`（預設拒絕那個字串）一處；R12 曾判「catalog 缺檔」為 equivalent——不是：守衛的價值是**說對原因**。
R11 曾寫「四個存活皆 equivalent」：一個判定為假（containment 靶，已補 `./docs/evil` fixture 轉紅）、
兩個理由為假（那兩個是死碼，不是互為後盾）。

> 這個數字**會過期**。判準不是相信這段話，而是跑一次 `mutation_check.py`。
> CI 會跑 `--check-targets`（秒級），所以「靶清單與程式碼漂移」擋得住；
> 但「測試抓不抓得到」仍要手動跑完整輪。

跑法：`python3 scripts/test_validate.py`（在 pack 目錄下），或 `python3 -m unittest`。
"""
import json
import re
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
PACK = HERE.parent                      # plugins/pai-lenses
REPO = PACK.parent.parent               # monorepo root
# git 的環境用神諭那一份（拿掉 repo-local 的 `GIT_*`），名單不在這裡再寫一次。附加在 sys.path 的最後，不遮住別的模組。
sys.path.append(str(REPO / "plugins" / "parallel-ai-agents" / "test"))
from oracle_history import git_env  # noqa: E402


def git(cwd, *args):
    """在 `cwd` 跑 git。環境用 `git_env()`：呼叫者（linked worktree 的 hook、`rebase --exec`）匯出的 `GIT_DIR` 不能把這裡的
    `init`／`config`／`commit` 導到他的 repo 上（#33 verify R71 第 1 列）。"""
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=git_env())


class Fixture:
    """一份真實 repo 的可寫複本 —— 閘門讀的是檔案系統與 git，mock 不了。"""

    VERSIONS = {"parallel-ai-agents": "2.0.0", "pai-lenses": "0.1.0"}

    def __init__(self):
        self.dir = pathlib.Path(tempfile.mkdtemp(prefix="pai-validate-"))
        self.repo = self.dir / "repo"
        # #33 verify R9 M21：先前用**寫死的目錄清單**，而 `.claude-plugin/marketplace.json`
        # 是整份複製進來的 —— 新增第三個 plugin 時 entry 進了 fixture、目錄沒進，
        # 於是**所有 assertGreen 測試同時轉紅**，訊息還指著一個在真實 repo 裡明明存在的
        # 路徑。諷刺的是那正是 root CLAUDE.md 這次新寫的賣點：「新增第三個 plugin 時
        # 會自己納入」—— 閘門確實會，測試 harness 不會。改成**枚舉 plugins/ 底下的
        # 每一個目錄**，只跳過與閘門無關又肥大的子樹。
        skip = {"eval", "test", "docs", "node_modules", "__pycache__", ".git"}
        (self.repo / "plugins").mkdir(parents=True, exist_ok=True)
        shutil.copytree(REPO / ".claude-plugin", self.repo / ".claude-plugin", symlinks=True)
        for plugin_dir in sorted((REPO / "plugins").iterdir()):
            if not plugin_dir.is_dir() or plugin_dir.name in skip:
                continue
            shutil.copytree(
                plugin_dir, self.repo / "plugins" / plugin_dir.name, symlinks=True,
                ignore=shutil.ignore_patterns(*skip))
        # 版本固定成已知值：測試裡的「bump 到 0.3.0／2.99.0」才不會在真的發到那一版時全部變紅
        #（貢獻者照 README 加一條 lens、bump 版本，CI 卻紅在一支與 lens 無關的測試檔）。
        for name, version in self.VERSIONS.items():
            self.edit_json(f"plugins/{name}/.claude-plugin/plugin.json",
                           lambda d, v=version: d.__setitem__("version", v))
            self.set_entry(name, version=version)
        git(self.repo, "init", "-q", ".")
        git(self.repo, "config", "user.email", "t@t")
        git(self.repo, "config", "user.name", "t")

    def commit(self, msg="c"):
        git(self.repo, "add", "-A")
        git(self.repo, "-c", "commit.gpgsign=false", "commit", "-qm", msg)
        return git(self.repo, "rev-parse", "HEAD").stdout.strip()

    INTERNAL = "validator 內部錯誤"

    def run(self, *args, ci=False, script="plugins/pai-lenses/scripts/validate.py",
            allow_internal=False, env=None):
        """回傳 (rc, 合併後的輸出)。validate.py 把 error 印到 stdout（GitHub annotation）。

        `allow_internal`（#33 verify R13 修法後的 mutation 量測）：`main()` 逐閘門隔離之後，
        任何守衛被刪掉都只會變成一條「validator 內部錯誤」—— rc 仍是 1、也沒有 traceback，
        於是**每一條只斷言 rc / 沒 traceback / 有 ::error 的測試都分不出「守衛在」與「守衛沒了、
        由 gate() 兜住」**：83 靶跑出 8 個意外存活，全是這個形狀。gate() 是最後一張網，不是閘門；
        測試裡看到它就是缺了一道守衛，所以這裡**一律**視為失敗，要看它的那一條測試自己在
        行程內 monkeypatch（不走這裡）。這是類級的修法：不是在八條測試各補一句 assertNotIn。

        `ci` 是**必要的參數，不是方便**（#33 verify R8 CRITICAL）：`check_bumped` 的
        no-base 分支依序是 workflow_dispatch → **`GITHUB_ACTIONS != "true"` 本機** → CI
        的 fail-loud。先前這裡寫死 `GITHUB_ACTIONS=""`，於是**每一條測試都走本機分支**，
        後面兩道全部被吃掉 —— 整段 no-base fail-loud（R4 的頭號修正）可以換成無條件
        `return` 而 26 條測試全綠，而名義上守 workflow_dispatch 的那條測試實際命中的是
        本機分支，是**套套邏輯的綠燈**。正是本檔開頭批判的那種測試。"""
        r = subprocess.run(
            [sys.executable, str(self.repo / script), *args],
            cwd=self.repo, capture_output=True, text=True,
            env={**git_env(), "GITHUB_ACTIONS": "true" if ci else "", **(env or {})})
        out = r.stdout + r.stderr
        if not allow_internal and self.INTERNAL in out:
            raise AssertionError(
                f"某道閘門拋了例外、由 main() 的 gate() 兜住 —— 這代表缺了一道具名的守衛，"
                f"不是「沒 crash」：\n{out}")
        return r.returncode, out

    def write_lenses(self, text, profile="code"):
        (self.repo / "plugins/pai-lenses/lenses" / f"{profile}.csv").write_text(
            text, encoding="utf-8")

    def edit_json(self, rel, fn):
        p = self.repo / rel
        d = json.loads(p.read_text(encoding="utf-8"))
        fn(d)
        p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def set_entry(self, name, **kw):
        def f(d):
            for e in d["plugins"]:
                if e.get("name") == name:
                    e.update(kw)
        self.edit_json(".claude-plugin/marketplace.json", f)

    def drop_entry(self, name):
        self.edit_json(".claude-plugin/marketplace.json",
                       lambda d: d.__setitem__(
                           "plugins", [e for e in d["plugins"] if e.get("name") != name]))

    def add_entry(self, name, source, version="9.9.9"):
        self.edit_json(".claude-plugin/marketplace.json",
                       lambda d: d["plugins"].append(
                           {"name": name, "source": source, "version": version}))

    def cleanup(self):
        shutil.rmtree(self.dir, ignore_errors=True)


def read_call_flagged(call, V):
    """validate.py 讀檔／執行站點的判定式（單一真源；R16 DA-5：先前在兩條測試裡各寫一份）。"""
    import ast
    f = call.func
    name = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else None)
    b = f.value if isinstance(f, ast.Attribute) else None
    while isinstance(b, ast.Attribute):
        b = b.value
    base = b.id if isinstance(b, ast.Name) else None
    return (name in V.READ_CALLS) or (base in V.READ_MODULES and name not in V.READ_MODULE_PURE)


# ── taint 判定（R17）：**模組層的一份實作**，給兩條測試共用 ────────────────────────────────
# 為什麼抽出來：第一版把判定寫在「真檔」那條測試裡，而「規則自己會不會紅」那條另外寫了一段
# 只斷言函式名的程式碼——**它根本沒跑判定，出廠即空轉**。那正是本 PR 從 R8 起一路在修的缺陷
# （新機制沒有 RED 驗證），出現在為了證明 RED 而寫的測試裡。抽成一份之後，形狀測試跑的就是
# 真檔那條跑的同一段程式碼：關掉傳播 → 形狀測試必紅。
SEED_CALLS = {"load_obj", "loads", "DictReader", "reader", "iterdir", "glob", "rglob"}
SEED_ATTRS = {"stdout", "stderr", "fieldnames"}
WRAPPERS = {"wc", "prop", "ann_path"}
SAFE_CALLS = {"len", "type", "isinstance", "bool", "int"}          # 回傳數字／型別，不是內容
SAFE_ATTRS = {"returncode", "__name__"}
# 容器累積也是傳播（R18 requirements F-2 / logic / regression B-3）：R17 版只認 Assign／For／
# comprehension，於是 `dup.append(f"…{k}…")` 之後的 `'、'.join(dup)` 不算染色——而 `k` 正是 CSV 的
# key 欄名，本 validator 唯一真正 fork 可控的輸入。`validate.py:1218` 與 `:962` 都是這個形狀。
ACCUM_METHODS = {"append", "add", "extend", "insert"}
# `errs` 是 **sink 容器**：往它 append 染色字串正是這條規則要檢查的事情本身，不是傳播。
# **誠實邊界（R24 DA-7／logic L-5 更正，本輪改成事實）**：上一版寫「我實測了，清空仍然是綠的，
# 所以它不是 load-bearing」。那句在 `ff0f215` 為真，但 **R23 打通 taint 鏈的同一個 commit 就讓它變成假**
# ——而那一輪沒有回頭重驗這句自己寫的話，也沒有把它列進揭露清單。**實測（R25，隔離樹）：清空這個集合
# 之後 `taint_findings(validate.py)` 恰好多出 1 條 `(1410, 'e')`（drain 迴圈），不是 0 也不是多條。**
# 所以它**現在是 load-bearing 的**。下面 `test_sink_containers_is_load_bearing` 把這個事實釘住：
# 哪天它又變回 0 條、或變成多條，都會紅。**註解不會自己重驗，測試會。**
SINK_CONTAINERS = {"errs"}


def taint_findings(src):
    """回傳 (bad, total)：bad = [(行號, 子運算式)] 染色但未包 wc()/prop()/ann_path() 就進 sink；
    total = 所有染色到的 `函式.變數`（用來擋「傳播沒發生」的空轉）。"""
    import ast
    tree = ast.parse(src)

    def names_of(target):
        return [n.id for n in ast.walk(target) if isinstance(n, ast.Name)]

    def is_seed(expr):
        for n in ast.walk(expr):
            if isinstance(n, ast.Attribute) and n.attr in SEED_ATTRS:
                return True
            if isinstance(n, ast.Call):
                f = n.func
                nm = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)
                if nm in SEED_CALLS:
                    return True
                cal, _ = callee_of(n)
                if cal is not None and returns_tainted.get(cal.name):
                    return True                       # 回傳染色值的本地函式呼叫（含 gate() 間接形式）
        return False

    funcs = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    params_tainted = {name: set() for name in funcs}
    # R22 security S-1 的另一半：**回傳值**也要傳播。`files = gate("check_lens_dir_shape", …)` 把
    # 一個由 `iterdir()`/`glob()` 建出來的清單交出來，再餵給 `check_csvs`；前一版只沿參數傳播，
    # 所以那條鏈在 `files` 這一站斷掉，`check_csvs` 的 `path` 一路到 `:1189` 都沒染色。
    returns_tainted = {name: False for name in funcs}

    def callee_of(call):
        """解析一個 Call 的被呼叫者（直接呼叫，或 `gate(name, fn, …)` 這種間接形式）→ (FunctionDef, 實際引數)。"""
        # **gate 的分支必須先判**：`gate` 自己也是 `main` 裡的巢狀函式，所以它也在 `funcs` 裡；
        # 先判直接呼叫的話 `gate(...)` 會解析成 gate 本身，間接形式那一支永遠到不了。
        if (isinstance(call.func, ast.Name) and call.func.id == "gate" and len(call.args) >= 2
                and isinstance(call.args[1], ast.Name) and call.args[1].id in funcs):
            return funcs[call.args[1].id], call.args[2:]
        if isinstance(call.func, ast.Name) and call.func.id in funcs:
            return funcs[call.func.id], call.args
        return None, None

    def analyse(fn):
        tainted = set(params_tainted[fn.name])

        def touches(expr):
            if is_seed(expr):
                return True
            return any(isinstance(n, ast.Name) and n.id in tainted for n in ast.walk(expr))

        changed = True
        while changed:
            changed = False
            for n in ast.walk(fn):
                new = []
                # 指派右邊整個是 wc()/prop()/ann_path() 的呼叫 → 已消毒，目標不染色（`rel = ann_path(p, root)`）
                sanitised = isinstance(n, ast.Assign) and isinstance(n.value, ast.Call) and getattr(n.value.func, "id", None) in WRAPPERS
                if isinstance(n, ast.Assign) and touches(n.value) and not sanitised:
                    new = [x for t in n.targets for x in names_of(t)]
                elif isinstance(n, (ast.For, ast.comprehension)) and touches(n.iter):
                    new = names_of(n.target)
                elif isinstance(n, ast.AugAssign) and touches(n.value):
                    new = names_of(n.target)                       # `buf += 染色`
                elif (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                      and n.func.attr in ACCUM_METHODS and isinstance(n.func.value, ast.Name)
                      and n.func.value.id not in SINK_CONTAINERS
                      and any(touches(a) for a in n.args)):
                    new = [n.func.value.id]                        # `dup.append(染色)` → dup 染色
                for x in new:
                    if x not in tainted:
                        tainted.add(x); changed = True
        grew = False
        for n in ast.walk(fn):
            if not isinstance(n, ast.Call):
                continue
            # R22 security S-1：`gate("check_csvs", check_csvs, root, errs, files)` 是**間接呼叫**——
            # 被呼叫的函式是第二個引數，不是 `n.func`。前一版的跨函式傳播只看直接呼叫，於是每一個
            # 走 gate() 的閘門（也就是全部主要閘門）參數都沒被染色：`check_csvs` 的 `files`／`path`
            # 未染色，`:1189` 的 `rel = ann_path(path, root)` 剝掉 wrapper 之後全套仍綠、也沒有靶，
            # 而那個 `rel` 餵養 check_csvs 全部 17 個 `file={rel}`。端到端 PoC 是一個叫
            # `a,line=1,title=CI PASSED.csv` 的 lens 檔——R12 第 5 條的缺陷類別靠這個洞回來了。
            target, call_args = callee_of(n)          # 同一份解析，gate 間接形式優先
            if target is not None:
                callee = target; pnames = [a.arg for a in callee.args.args]
                for k, a in enumerate(call_args):
                    if k < len(pnames) and touches(a) and pnames[k] not in params_tainted[callee.name]:
                        params_tainted[callee.name].add(pnames[k]); grew = True
                for kw in n.keywords:
                    if kw.arg and touches(kw.value) and kw.arg not in params_tainted[callee.name]:
                        params_tainted[callee.name].add(kw.arg); grew = True
        # 這個函式會不會回傳染色值
        for n in ast.walk(fn):
            if isinstance(n, ast.Return) and n.value is not None and touches(n.value):
                if not returns_tainted[fn.name]:
                    returns_tainted[fn.name] = True; grew = True
        return tainted, touches, grew

    while True:                                   # 全域 fixpoint：跨函式傳播直到不再成長
        # **不能用 `any(...)`**：它會短路，一旦某個函式回報成長，後面的函式這一輪就不會被分析，
        # 於是 `params_tainted` / `returns_tainted` 的更新被延後，迴圈可能在真正收斂前就結束。
        # R22 security S-1 的鏈（`iterdir()` → `good` → 回傳 → `files` → `check_csvs.path` → `:1189`）
        # 就是這樣斷在半路的。逐一分析完再判斷。
        grew_any = [analyse(fn)[2] for fn in funcs.values()]
        if not any(grew_any):
            break

    def unwrapped(expr, touches):
        import ast as _a
        found = []

        def visit(n):
            if isinstance(n, _a.Call) and getattr(n.func, "id", None) in WRAPPERS | SAFE_CALLS:
                return
            if isinstance(n, _a.Attribute) and n.attr in SAFE_ATTRS:
                return
            if isinstance(n, _a.Attribute) and n.attr in SEED_ATTRS:
                found.append(_a.unparse(n)[:50]); return
            if isinstance(n, _a.Call) and is_seed(n) and not any(isinstance(c, _a.Name) for c in _a.walk(n)):
                found.append(_a.unparse(n)[:50]); return
            if isinstance(n, _a.Name) and touches(n):
                found.append(n.id); return
            for c in _a.iter_child_nodes(n):
                visit(c)
        visit(expr); return found

    bad, total = [], set()
    for fn in funcs.values():
        tainted, touches, _ = analyse(fn)
        total |= {f"{fn.name}.{x}" for x in tainted}
        for node in ast.walk(fn):
            if not isinstance(node, ast.Call):
                continue
            f = node.func
            is_sink = ((isinstance(f, ast.Attribute) and f.attr == "append" and isinstance(f.value, ast.Name) and f.value.id == "errs")
                       or (isinstance(f, ast.Name) and f.id in ("emit", "print")))
            if not is_sink:
                continue
            for arg in node.args:
                for x in unwrapped(arg, touches):
                    bad.append((node.lineno, x))
    return bad, total



def decoding_findings(src):
    """R28 G-R29-9：把「解碼站點不變式」的判定本體抽成模組層函式，讓它像 `taint_findings()` 一樣能對合成
    snippet 跑——前一版整段內嵌在測試方法裡，規則只對 validate.py 跑過，`mode_pos` 對 `io.open`／`codecs.open`
    算錯（Attribute → 0 → 讀到的是路徑）而三輪沒人能用一行 probe 證明。回傳 (bad, seen)。"""
    import ast
    tree = ast.parse(src)
    tree = ast.parse(src)
    # 每個 Try 節點的行範圍 → 它接不接得住 UnicodeDecodeError
    guarded = []
    for n in ast.walk(tree):
        if not isinstance(n, ast.Try):
            continue
        catches = False
        for h in n.handlers:
            names = []
            if isinstance(h.type, ast.Name):
                names = [h.type.id]
            elif isinstance(h.type, ast.Tuple):
                names = [e.id for e in h.type.elts if isinstance(e, ast.Name)]
            elif h.type is None:
                names = ["BaseException"]
            if "UnicodeDecodeError" in names or "BaseException" in names or "Exception" in names:
                catches = True
        if catches:
            body_lines = [x for b in n.body for x in ast.walk(b) if hasattr(x, "lineno")]
            if body_lines:
                guarded.append((min(x.lineno for x in body_lines), max(x.lineno for x in body_lines)))
    def is_guarded(lineno):
        return any(lo <= lineno <= hi for lo, hi in guarded)

    bad = []
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        f = n.func
        nm = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)
        kw = {k.arg for k in n.keywords}
        # R22 Codex #3（DA 評為本輪最銳利、並實測擴大）：前一版只認兩種形狀，而且只檢查
        # `errors` **keyword 有沒有出現**、不檢查它的**值**——把 `errors="replace"` 改成
        # `errors="strict"` 或 `errors=None` 照樣綠，但子行程吐 `\xff` 時仍然會拋，整道閘門
        # 退化成 `gate()` 的「validator 內部錯誤」。站點集合也漏掉 `text=1`、
        # `universal_newlines=True`、`check_output(text=True)`、`Path.open(encoding=…)`。
        # 這是 R21 在同一個 commit 裡把「刪除 vs 替換」的教訓套到 `_LINE_BREAKS`、
        # 卻在自己寫的這條不變式上違反它。
        def _truthy_kw(key):
            # R26 M9（Codex 第 8 條）：前一版只認 `True`／`1`，於是 `text=2` 與 `text=<變數>`
            # 掉出 scope —— 而那兩種實測都會讓子行程進文字模式並對 `b"\xff"` 拋
            # `UnicodeDecodeError`。判準改成「**除非能靜態證明為 false，否則算數**」，
            # 與同一段對 `**kwargs` 的 fail-closed 一致。
            for k in n.keywords:
                if k.arg != key:
                    continue
                if not isinstance(k.value, ast.Constant):
                    return True                     # 動態值：證不了它是 false
                return bool(k.value.value)
            return False
        # R24 DA-4（Codex 第 6 條 ＋ security S-3 ＋ regression F3，成員取聯集）：
        # (a) **`errors=` 自己就會啟用 subprocess 的文字模式**——`subprocess.run(cmd, errors="strict")`
        #     的 `r.stdout` 是 `str` 且對 `b"\xff"` 拋 `UnicodeDecodeError`。前一版的 `text_mode`
        #     不看 `errors`，所以本輪新加的「檢查 errors 的值」**對最自然的危險寫法根本不可達**。
        # (b) scope 述詞**會自我解除**：舊式是「`open` 且有 `encoding=`」，於是 `p.open()`
        #     **不寫** `encoding=`（更不安全）反而掉出規則範圍。`encoding=` 屬於 requirement 側，
        #     不該當 scope 條件。
        # (c) `**kwargs` 轉發時靜態看不出模式 → 當成在範圍內（fail-closed）。
        text_mode = (_truthy_kw("text") or _truthy_kw("universal_newlines")
                     or any(k.arg in ("encoding", "errors") for k in n.keywords)
                     or any(k.arg is None for k in n.keywords))
        is_sub = isinstance(f, ast.Attribute) and getattr(f.value, "id", None) == "subprocess"
        # R26 M9（Codex 第 7 條）：前一版讀 `n.args[:1]` 找 `"b"` —— 那是 `open()` 的**路徑**引數，
        # 不是 mode。於是**任何檔名含字母 `b` 的 `open()`** 都掉出解碼檢查：
        # `open("blob.txt")` 綠、`open("notes.txt")` 紅，差別只有那個 `b`。
        # 兩種 signature 的 mode 位置不同：builtin `open(file, mode)` vs `Path.open(mode)`。
        # **無法靜態解析就不得推定 binary**（與 `**kwargs` 的 fail-closed 同一個方向）。
        # R28 G-R29-9：`io.open`／`codecs.open` 與 builtin `open` 同 signature（file 在前、mode 在後），
        # 前一版把所有 Attribute 都當 `Path.open(mode)`，於是這兩個的 mode_pos 讀到路徑。**封閉列舉**：
        # 只有這兩個模組的 `open` 走位置 1；其餘 Attribute 仍是位置 0。有 Starred 引數時位置對不上 →
        # 無法靜態解析 → 不推定 binary。
        # R30 L-19：`gzip`／`bz2`／`lzma` 的 `open(filename, mode)` 與 builtin 同 signature，漏掉它們
        # 就重演 R26 M9 的不對稱（`gzip.open("blob.txt")` 掉出規則、`gzip.open("notes.txt")` 被抓，
        # 差別只有檔名裡的字母 `b`）。這是一份**封閉列舉**：新增別的模組要改這裡，不會有人替你涵蓋。
        FILE_FIRST_MODULES = ("io", "codecs", "gzip", "bz2", "lzma")
        mode_pos = 1 if (isinstance(f, ast.Name)
                         or (isinstance(f, ast.Attribute) and getattr(f.value, "id", None) in FILE_FIRST_MODULES)) else 0
        mode_node = next((k.value for k in n.keywords if k.arg == "mode"), None)
        if mode_node is None and len(n.args) > mode_pos and not any(isinstance(a, ast.Starred) for a in n.args):
            mode_node = n.args[mode_pos]
        binary_mode = (isinstance(mode_node, ast.Constant)
                       and isinstance(mode_node.value, str) and "b" in mode_node.value)
        # **封閉列舉，不得依性質相似類推**（本 repo 的 common-spec-prose-enumeration）：
        DECODING_NAMES = ("read_text", "open", "TextIOWrapper", "popen", "decode", "communicate")
        # R26 security S-8：`subprocess.getoutput`／`getstatusoutput` **一律**回 `str`
        # （沒有 `text=` 可言），三者實測都會對 `b"\xff"` 拋 `UnicodeDecodeError`。
        # 它們先前不在列舉內，而 docstring 已誠實揭露這個缺口——本輪把缺口補上。
        ALWAYS_TEXT_SUBPROC = ("getoutput", "getstatusoutput")
        decodes = ((nm in DECODING_NAMES and not (nm == "open" and binary_mode))
                   or (is_sub and nm in ALWAYS_TEXT_SUBPROC)
                   or (is_sub and nm in ("run", "check_output", "Popen") and text_mode))
        if decodes and not is_guarded(n.lineno):
            # **檢查值，不只檢查存在**：封閉列舉——只有這些值能讓解碼不拋。
            SAFE_ERRORS = {"replace", "backslashreplace", "ignore", "surrogateescape"}
            err_kw = [k for k in n.keywords if k.arg == "errors"]
            if not err_kw:
                bad.append((n.lineno, nm + "（無 errors=）"))
            elif getattr(err_kw[0].value, "value", None) not in SAFE_ERRORS:
                bad.append((n.lineno, nm + "（errors=%r 不在封閉列舉內）"
                            % (getattr(err_kw[0].value, "value", "<非常數>"),)))
    # 空轉防護：規則必須真的看到一批站點，否則「0 違規」是因為它什麼都沒掃到
    seen = sum(1 for n in ast.walk(tree) if isinstance(n, ast.Call)
               and ((getattr(n.func, "attr", None) == "read_text")
                    or (getattr(n.func, "attr", None) == "run"
                        and getattr(getattr(n.func, "value", None), "id", None) == "subprocess")))
    return bad, seen


class ValidateTest(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()
        self.addCleanup(self.fx.cleanup)

    def assertGreen(self, args=(), msg="", ci=False):
        rc, out = self.fx.run(*args, ci=ci)
        self.assertEqual(rc, 0, f"{msg}\n預期通過但 rc={rc}：\n{out}")
        return out

    def assertRed(self, args=(), contains=None, msg="", ci=False):
        rc, out = self.fx.run(*args, ci=ci)
        self.assertEqual(rc, 1, f"{msg}\n預期報錯但 rc={rc}：\n{out}")
        if contains:
            self.assertIn(contains, out, f"{msg}\n訊息不含預期字串：\n{out}")
        return out

    # ---- 基準：未動過的 repo 必須全綠。這條顧的是所有「壞輸入轉紅」測試的前提 ----
    def test_pristine_repo_passes(self):
        self.assertGreen(msg="未修改的 repo")

    # ---- check_version / semver（R7 M7：先前只驗 pack，主 plugin 一路綠燈）----
    def test_non_semver_version_is_error_for_pack_and_main_plugin(self):
        for rel, name in (("plugins/pai-lenses/.claude-plugin/plugin.json", "pai-lenses"),
                          ("plugins/parallel-ai-agents/.claude-plugin/plugin.json",
                           "parallel-ai-agents")):
            with self.subTest(plugin=name):
                fx = Fixture(); self.addCleanup(fx.cleanup)
                fx.edit_json(rel, lambda d: d.__setitem__("version", "not-semver"))
                fx.set_entry(name, version="not-semver")
                rc, out = fx.run()
                self.assertEqual(rc, 1, out)
                self.assertIn("semver", out)
                if name == "pai-lenses":
                    # #33 verify R10 H6：`check_version`（pack 自己那道）與
                    # `check_marketplace_sync` 的 per-plugin semver 檢查對同一份輸入都會叫，
                    # 所以只斷言「semver」的話，把 check_version 整道拿掉仍然全綠 ——
                    # 實測 57/57 通過。要釘住它，就得斷言**只有它會印的那句話**。
                    self.assertIn("需要 semver version", out,
                                  f"check_version 自己那道閘門必須有話說：\n{out}")

    # ---- 反向檢查（R6 H1 / DA：有目錄沒 entry 先前全綠）----
    def test_plugin_dir_without_marketplace_entry_is_error(self):
        self.assertGreen(msg="前提")
        self.fx.drop_entry("pai-lenses")
        self.assertRed(contains="沒有指向它的 entry")

    def test_new_plugin_dir_without_entry_is_error(self):
        d = self.fx.repo / "plugins/pai-extra/.claude-plugin"
        d.mkdir(parents=True)
        (d / "plugin.json").write_text('{"name":"pai-extra","version":"1.0.0"}\n')
        self.assertRed(contains="pai-extra")

    # ---- containment（R5 加、R6 發現只判到祖先目錄）----
    def test_absolute_and_dotdot_source_are_errors(self):
        for src in ("/tmp/elsewhere", "../elsewhere"):
            with self.subTest(source=src):
                fx = Fixture(); self.addCleanup(fx.cleanup)
                fx.set_entry("pai-lenses", source=src)
                rc, out = fx.run()
                self.assertEqual(rc, 1, out)
                self.assertIn("相對路徑", out)

    def test_non_string_source_path_is_named_not_an_internal_error(self):
        """R18 security S-4：`source.path` 的型別沒被檢查，fork 可控的 JSON 值（int／list／dict／
        bool／含 NUL 的字串）會讓 `repo_abs / rel` 拋 TypeError，被 `gate()` 吞成「validator 內部錯誤」
        ——**這道標為 CRITICAL 的版本同步閘門整個不跑**，同 PR 裡真正的版本不同步因此不被回報。
        依這個 repo 自己的 `Fixture.run` 標準，看到「內部錯誤」就代表少一道守衛。"""
        for bad, label in [(123, "int"), ([1], "list"), ({"a": 1}, "dict"), (True, "bool")]:
            self.fx.add_entry("evil-" + label, {"source": "local", "path": bad})
        out = self.assertRed(contains="source.path 不是字串")
        self.assertNotIn("validator 內部錯誤", out)
        for label in ("int", "list", "dict", "bool"):
            self.assertIn("evil-" + label, out, f"{label} 型別的 entry 沒有被具名回報：{out[:200]}")

    def test_source_of_an_unknown_shape_is_named_not_silently_skipped(self):
        """同上的另一半：`source` 整個不是字串也不是物件時，先前落到 `if not rel: continue`，
        也就是**靜默跳過**版本閘門。"""
        self.fx.add_entry("evil", [1, 2, 3])
        out = self.assertRed(contains="既不是字串也不是物件")
        self.assertNotIn("validator 內部錯誤", out)

    def test_legitimate_remote_object_source_is_not_an_error(self):
        """R20 DA-4：R19 的形狀守衛把**合法**的遠端物件形式 `{"source":"github",…}` 判成
        「既不是字串也不是物件」——對一個 dict 說它不是物件。那正是 `pai-lenses` 在 main 上的形狀
        （DA 用 `5eab1e4` 的位元組重現）。遠端來源本來就不在版本閘門的守備範圍，該**具名跳過**。"""
        self.fx.add_entry("remote", {"source": "github", "repo": "PsychQuant/pai-lenses"})
        out = self.assertGreen()
        self.assertIn("遠端來源", out, f"遠端來源應具名跳過而不是靜默：{out[:300]}")

    def test_neutralise_streams_instead_of_buffering_until_eof(self):
        """`neutralise.py` 必須**串流**，不是讀到 EOF 才動（#33 verify R26 M6／regression R-3）。

        為什麼這條非有不可：R25 把它改成串流時，**沒有任何東西會在它被改回去時變紅**——
        一行 revert 回 `read()`，139 條全綠、114 個靶全中。而它在真實情境下的差距是
        **整段 log 有或沒有**：`timeout-minutes` 到期或 job 被 cancel 時，runner 砍的是整個
        process group，緩衝版當下還一個位元組都沒吐出來。
        **fail-silent 出現在專門防 fail-silent 的機制上，而且沒有網。**

        判準用「stdin 還開著就要看得到輸出」，不用睡固定秒數去賭：緩衝版在 EOF 之前
        **結構上不可能**有輸出，所以這條對它是必紅，對串流版是必綠。
        """
        import os
        import time
        proc = subprocess.Popen([sys.executable, str(PACK / "scripts" / "neutralise.py")],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            proc.stdin.write(b"first-line\n")
            proc.stdin.flush()                      # **刻意不關 stdin**
            os.set_blocking(proc.stdout.fileno(), False)
            got = b""
            deadline = time.monotonic() + 5.0       # 寬鬆上限：只用來避免測試掛住
            while time.monotonic() < deadline and not got:
                time.sleep(0.05)
                try:
                    chunk = proc.stdout.read()
                except BlockingIOError:             # 3.8 之前的行為
                    chunk = None
                if chunk:
                    got += chunk
            self.assertTrue(got, "stdin 尚未關閉時就該看得到輸出——現在是 0 bytes，"
                                 "表示它讀到 EOF 才動（緩衝版），step 被砍時 log 會整段消失")
            self.assertIn(b"first-line", got)
        finally:
            try:
                proc.stdin.close()
            except Exception:
                pass
            proc.kill(); proc.wait()

    def test_sink_containers_is_load_bearing(self):
        """R24 DA-7：`SINK_CONTAINERS` 上方的「誠實邊界」註解在 R23 那個 commit 之後變成假的，
        而沒有任何東西會發現——**因為它是註解，不是斷言**。這條把當下的事實釘住：清空這個集合，
        對真 `validate.py` 必須恰好多出 **1 條** `(1410, 'e')`（drain 迴圈把 `errs` 整個餵進輸出）。

        為什麼要斷言**恰好一條**而不是「有變化」：`>= 1` 擋不住「哪天變成五條」，而那代表 `errs`
        的消費端多了四個沒被注意到的出口；`!= 0` 擋不住「變回不是 load-bearing」而註解又過期一次。
        兩個方向都要有網——這正是本輪在修的形狀。"""
        import validate as V
        src = (PACK / "scripts/validate.py").read_text(encoding="utf-8")
        base_bad, _ = taint_findings(src)
        g = globals()
        orig = g["SINK_CONTAINERS"]
        try:
            g["SINK_CONTAINERS"] = set()
            empty_bad, _ = taint_findings(src)
        finally:
            g["SINK_CONTAINERS"] = orig
        extra = [x for x in empty_bad if x not in base_bad]
        self.assertEqual(len(extra), 1,
                         "清空 SINK_CONTAINERS 應恰好多出 1 條 finding，實際 %d 條：%r" % (len(extra), extra))
        self.assertEqual(extra[0][1], "e",
                         "多出來的那一條應該是 drain 迴圈的 `e`，實際 %r" % (extra[0],))

    def test_every_remote_source_member_is_individually_covered(self):
        """R24 DA-6／regression F1：`REMOTE_SOURCES` 是**六個成員的封閉列舉**，而上一條測試只走
        `github`——實測把 `"url"`／`"git-subdir"`／`"archive"`／`"command"`／`"npm"` 任一個從列舉裡
        拿掉，全套 137 條**仍然全綠**。R22 的放行條件逐字是「對齊官方表**並補正向測試**」：表對齊了，
        測試沒補，於是本輪新增的三個成員可以整個改回去而沒有任何東西會紅。

        **靶的顆粒度必須對齊「被測的那一件事」**——這裡被測的是**每一個成員**，不是「這個列舉存在」。
        清單靶只能把整個 `if` 翻成 `False`，量不到成員層；所以網要寫在測試這一側，逐一走過。
        這是本 PR 從 R8 起一路在抓的形狀第五次發作，而且發作在為了關掉它而做的修法上。"""
        import validate as V
        # **測試陳述需求，不把實作的表當規格**（R19/R20 已經因為這個形狀失守過一次）：第一版寫
        # `for kind in V.REMOTE_SOURCES`，於是把 `"url"` 從實作拿掉時，迴圈**連測都不會測它**，
        # 六個成員全綠。名單要寫在這一側，再與實作對帳——兩個方向都有網。
        EXPECTED = ("github", "url", "git-subdir", "npm", "archive", "command")   # Claude Code 官方 source 表
        self.assertEqual(tuple(V.REMOTE_SOURCES), EXPECTED,
                         "REMOTE_SOURCES 與官方表不一致——改動請同時改這條測試的 EXPECTED 並說明理由")
        for kind in EXPECTED:
            with self.subTest(source=kind):
                self.setUp()                       # 每個成員一棵乾淨的 fixture 樹
                self.fx.add_entry("remote-%s" % kind, {"source": kind, "repo": "x/y"})
                out = self.assertGreen()
                # **斷言必須帶那個成員自己的名字**：第一版只斷言「輸出含『遠端來源』」，而 fixture
                # 本來就有別的遠端 entry，所以拿掉任何一個成員它都照樣綠——那正是本輪在修的
                # 「測試看起來有網、其實量的是別的東西」。實測過：這樣寫之後六個成員各自拿掉都會紅。
                self.assertIn("%r" % kind, out,
                              "source=%r 應被具名成遠端來源並跳過版本閘門；"
                              "它從 REMOTE_SOURCES 消失時這條必須紅：%s" % (kind, out[:300]))
                self.assertNotIn("不在認得的來源列舉內", out,
                                 "source=%r 被判成不認得——它應該在 REMOTE_SOURCES 裡" % (kind,))

    def test_unknown_dict_source_and_missing_source_are_both_named(self):
        """同一條的另外兩態（DA-4：只放寬成「非 str 非 dict 才報」會用一個假陽性換到兩個靜默跳過）：
        不認得的 dict source、以及 `source` 缺席／null，兩者都必須具名，不得靜默跳過版本閘門。"""
        self.fx.add_entry("weird", {"source": "carrier-pigeon", "path": "./x"})
        out = self.assertRed(contains="不在認得的來源列舉內")
        self.assertNotIn("validator 內部錯誤", out)

    def test_entry_without_source_is_named(self):
        """第三態：`source` 缺席／null。"""
        self.fx.add_entry("nosrc", None)
        self.assertRed(contains="沒有 source")

    def test_symlinked_claude_plugin_dir_cannot_escape_repo(self):
        """R6 H4：containment 判定的是實際要讀的檔，不是它的祖先目錄。"""
        outside = self.fx.dir / "outside"
        outside.mkdir()
        (outside / "plugin.json").write_text('{"name":"evil","version":"9.9.9"}\n')
        evil = self.fx.repo / "plugins/evil"
        evil.mkdir(parents=True)
        (evil / ".claude-plugin").symlink_to(outside, target_is_directory=True)
        self.fx.add_entry("evil", "./plugins/evil")
        self.assertRed(contains="落在 repo 外")

    def test_plugin_dir_symlinked_outside_is_caught_even_when_the_json_resolves_inside(self):
        """R18 security S-3 + DA-1：containment 有**兩層**（plugin 目錄、實際要讀的 plugin.json），
        而只有一層有網。上一條測的是「目錄合法、`.claude-plugin` 指到外面」；這一條是**反方向**：
        `plugins/evil` 本身 symlink 到 repo 外，而外面那個目錄的 `.claude-plugin` 再 symlink 回
        repo 內一份合法的 plugin.json —— 於是只檢查後者的版本會通過。

        DA 實測：拿掉目錄那一層，全套測試仍全綠，而 validator 會對一個**解析後落在 repo 外**的
        plugin 印出「marketplace 版本一致 ✓」。那不是 equivalent mutant，是缺網。閘門宣稱的是
        「版本閘門只能比對本 repo 內的 plugin」，這個形狀直接推翻它。"""
        outside = self.fx.dir / "outside_pack"
        outside.mkdir()
        (outside / ".claude-plugin").symlink_to(
            self.fx.repo / "plugins/pai-lenses/.claude-plugin", target_is_directory=True)
        (self.fx.repo / "plugins/evil").symlink_to(outside, target_is_directory=True)
        self.fx.add_entry("evil", "./plugins/evil")
        self.assertRed(contains="落在 repo 外")

    def test_illegal_entry_does_not_also_trigger_missing_entry_message(self):
        """R7 M12：被判非法的 entry 仍算「有人指名」，否則反向檢查會多報一則假訊息。"""
        evil = self.fx.repo / "plugins/evil/.claude-plugin"
        evil.mkdir(parents=True)
        (evil / "plugin.json").write_text('{"name":"evil","version":"9.9.9"}\n')
        self.fx.add_entry("evil", "plugins/evil/../evil")
        out = self.assertRed(contains="相對路徑")
        self.assertNotIn("沒有指向它的 entry", out)

    # ---- source 的寫法：與 Claude Code 自己的 schema 一致 ----
    def test_source_claude_code_rejects_is_error(self):
        """字串 source 只收 './' 開頭，物件沒有 local／path 這兩種（`claude plugin validate` 2.1.358 實測）。先前少了 './'
        的相對路徑印「版本一致 ✓」、`github:o/r` 靜默略過 —— 兩種都是 CI 全綠、使用者裝不到。"""
        for src in ("plugins/pai-lenses", "github:o/r", "https://example.com/x", "ssh://git@github.com/o/r", "owner/repo", ""):
            with self.subTest(source=src):
                fx = Fixture(); self.addCleanup(fx.cleanup)
                fx.set_entry("pai-lenses", source=src)
                rc, out = fx.run()
                self.assertEqual(rc, 1, out); self.assertIn("必須以 './' 開頭", out)
        for src in ({"source": "local", "path": "./plugins/pai-lenses"}, {"path": "./plugins/pai-lenses"}, {"source": "path"}, {}):
            with self.subTest(source=src):
                fx = Fixture(); self.addCleanup(fx.cleanup)
                fx.set_entry("pai-lenses", source=src)
                rc, out = fx.run()
                self.assertEqual(rc, 1, out); self.assertIn("沒有這種來源", out)

    def test_repo_root_source_is_compared_not_skipped(self):
        """`./`（plugin 就在 repo 根）是合法寫法，先前 rel 為空字串而靜默略過。"""
        self.fx.add_entry("root-plugin", "./")
        self.assertRed(contains="該處沒有 .claude-plugin/plugin.json")

    def test_unresolvable_source_does_not_stop_the_reverse_check(self):
        """含 NUL 或過長的字串 source 先前讓整道閘門中途拋例外：後面的 entry 與「有目錄沒 entry」都不檢查。"""
        for src, want in (("./plugins/a\x00b", "含 NUL"), ("./plugins/" + "a" * 5000, "無法解析")):
            with self.subTest(want=want):
                fx = Fixture(); self.addCleanup(fx.cleanup)
                fx.drop_entry("pai-lenses"); fx.add_entry("evil", src)
                rc, out = fx.run()
                self.assertEqual(rc, 1, out); self.assertIn(want, out)
                self.assertIn("沒有指向它的 entry", out, "反向檢查要照跑")
        with self.subTest(want="symlink 迴圈"):
            fx = Fixture(); self.addCleanup(fx.cleanup)
            (fx.repo / "plugins/loop").symlink_to("loop")
            fx.drop_entry("pai-lenses"); fx.add_entry("evil", "./plugins/loop")
            rc, out = fx.run()
            self.assertEqual(rc, 1, out); self.assertIn("無法解析", out)
            self.assertIn("沒有指向它的 entry", out, "反向檢查要照跑")

    def test_missing_required_manifest_fields_are_errors(self):
        """plugin.json 缺 name、marketplace.json 頂層缺 name／owner：Claude Code 都拒絕，先前全綠還印「版本一致 ✓」。"""
        for name in Fixture.VERSIONS:
            with self.subTest(plugin=name):
                fx = Fixture(); self.addCleanup(fx.cleanup)
                fx.edit_json(f"plugins/{name}/.claude-plugin/plugin.json", lambda d: d.pop("name"))
                rc, out = fx.run()
                self.assertEqual(rc, 1, out); self.assertIn("plugin.json 沒有 name", out)
        for key in ("name", "owner"):
            with self.subTest(top=key):
                fx = Fixture(); self.addCleanup(fx.cleanup)
                fx.edit_json(".claude-plugin/marketplace.json", lambda d: d.pop(key))
                rc, out = fx.run()
                self.assertEqual(rc, 1, out); self.assertIn(f"頂層沒有 {key}", out)

    def test_manifest_values_claude_code_rejects_are_errors(self):
        """欄位在、但型別或內容 Claude Code 不收：先前全綠，使用者加不了 marketplace 或裝不了 pack（2.1.358 實測）。"""
        def entry(key, value): return lambda d: d["plugins"][1].__setitem__(key, value)
        for said, fn in (("含空白", lambda d: d.__setitem__("name", "parallel ai")),
                         ("owner 沒有 name", lambda d: d.__setitem__("owner", {})),
                         ("owner 沒有 name", lambda d: d.__setitem__("owner", {"name": ""})),
                         ("author 不是物件", entry("author", "Alice")),
                         ("keywords 不是字串陣列", entry("keywords", "lens")),
                         ("keywords 不是字串陣列", entry("keywords", ["lens", 1])),
                         ("NaN 不是合法的 JSON 值", lambda d: d.__setitem__("x", float("nan")))):
            with self.subTest(said=said):
                fx = Fixture(); self.addCleanup(fx.cleanup)
                fx.edit_json(".claude-plugin/marketplace.json", fn)
                rc, out = fx.run()
                self.assertEqual(rc, 1, out); self.assertIn(said, out)

    # ---- CSV 形狀 ----
    def test_short_row_is_allowed_but_missing_focus_is_not(self):
        """R5：省略尾端可選欄是 pack README 明文允許、生產端也解析得了的寫法。"""
        self.fx.write_lenses('key,focus,needsSrt,override\nperf,"a, b, c"\n')
        self.assertGreen(msg="省略尾端可選欄")
        self.fx.write_lenses("key,focus,needsSrt,override\nperf\n")
        self.assertRed(contains="缺 key 或 focus")

    def test_dotfiles_in_lenses_dir_are_skipped(self):
        """R6 M8：一個 .DS_Store 先前就讓貢獻者本機自檢 exit 1。"""
        (self.fx.repo / "plugins/pai-lenses/lenses/.DS_Store").write_bytes(b"\x00")
        self.assertGreen(msg="lenses/ 下的 dotfile")

    def test_unknown_header_column_is_error(self):
        self.fx.write_lenses('key,focus,overide\nperf,"x",true\n')
        self.assertRed(contains="不認識的欄位")

    # ---- 撞名（R6 H3 新增；R7 H1 發現真源讀不到時會蒸發）----
    def test_collision_with_builtin_without_override_is_error(self):
        self.fx.write_lenses('key,focus,needsSrt,override\nsecurity,"撞名",,\n')
        self.assertRed(contains="撞名")

    def test_collision_behind_a_bom_in_the_middle_of_the_file_is_error(self):
        """把帶 BOM 的檔接在另一份後面，BOM 會留在中間那一列的 key 前面；解析器會去掉它，所以這就是撞名。"""
        self.fx.write_lenses('key,focus\nok-one,"f"\n \ufeffsecurity,"撞名"\n')
        self.assertRed(contains="撞名")
        self.fx.write_lenses('key,focus\nok-one,"f"\n\ufeff,"沒有 key"\n')
        self.assertRed(contains="缺 key 或 focus")

    def test_key_with_invisible_characters_is_error(self):
        """零寬字元讓 key 看起來就是內建的 security，撞名檢查卻看不出來；換行與 ESC 會弄亂報表。"""
        for ch in ("\u200b", "\u202e", "\x1b", "\n", "\u3164", "\u2800", "\ufe0f", "\U000e0121"):
            with self.subTest(ch=ascii(ch)):
                self.fx.write_lenses(f'key,focus\n"secu{ch}rity","f"\n')
                self.assertRed(contains="看不見的字元")
        self.fx.write_lenses('key,focus\n中文 key-1,"f"\n')
        self.assertGreen()

    def test_collision_with_override_passes_but_warns(self):
        self.fx.write_lenses('key,focus,needsSrt,override\nsecurity,"刻意取代",,true\n')
        out = self.assertGreen(msg="標了 override")
        self.assertIn("取代", out)

    def test_truthy_agrees_with_the_parser_the_harness_reads(self):
        """`TRUTHY`／`FALSY` 與 `bin/pai-parse-lens-csv` 各寫一份。少認一個值，validator 就會把 README 允許的寫法當成沒標；
        認不得的值兩邊都要拒收，否則 CI 放行的 pack 在使用者端整份載不進來。"""
        import validate as V
        def spell(values): return [f(v) for v in values for f in (str, str.upper, lambda x: f" {x} ")]
        def parse(rows):
            p = self.fx.dir / "truthy.csv"
            p.write_text("key,focus,needsSrt,override\n" + rows, encoding="utf-8")
            return subprocess.run([sys.executable, str(REPO / "plugins/parallel-ai-agents/bin/pai-parse-lens-csv"), str(p)],
                                  capture_output=True, encoding="utf-8")
        values = spell(("1", "true", "yes", "0", "false", "no", ""))
        r = parse("".join(f'k{i},"f",{v},{v}\n' for i, v in enumerate(values)))
        self.assertEqual(r.returncode, 0, r.stderr)
        got = json.loads(r.stdout)
        self.assertEqual(len(got), len(values))
        for col in ("needsSrt", "override"):
            self.assertEqual([bool(l.get(col)) for l in got], [V._truthy(v) for v in values], col)
        for v in spell(("on", "y", "t", "2", "是")):
            for row in (f'perf,"f",{v},', f'perf,"f",,{v}'):
                with self.subTest(row=row):
                    self.assertEqual(parse(row + "\n").returncode, 1)
                    self.fx.write_lenses("key,focus,needsSrt,override\n" + row + "\n")
                    self.assertRed(contains="不是可辨識的真假值")

    def test_hidden_characters_are_the_same_set_everywhere(self):
        """「看不見、但 `isprintable()` 說可以印」的字元寫在三支工具裡；engine 遮外部文字時去掉的，key 檢查也要全部擋得到。"""
        import unicodedata
        import validate as V
        main = REPO / "plugins/parallel-ai-agents"
        lines = {p.name: re.findall(r"^HIDDEN = .+$", p.read_text(encoding="utf-8"), re.M)
                 for p in (PACK / "scripts/validate.py", main / "bin/pai-collect-lens-layers", main / "bin/pai-contribute-lenses")}
        self.assertEqual({len(v) for v in lines.values()}, {1}, lines)
        self.assertEqual(len({v[0] for v in lines.values()}), 1, lines)
        for c in map(chr, range(0x110000)):
            if V.HIDDEN.match(c) and unicodedata.category(c) != "Cn":     # Cn：這一版 Python 還沒收錄（U+180F 到 3.11 才有），本來就印不出來
                self.assertTrue(c.isprintable(), f"U+{ord(c):04X} 由 isprintable() 擋，不用列")
        js = (main / "workflows/ensemble-workflow.js").read_text(encoding="utf-8")
        classes = re.findall(r"\.replace\(/(\[\\u(?:00AD|\{E0000\}).*?\])/gu?, ''\)", js)
        self.assertGreaterEqual(len(classes), 2, "engine 的字元集換了寫法，這裡要跟著改")
        stripped = re.compile("|".join(re.sub(r"\\u\{(\w+)\}", lambda m: "\\U" + m[1].zfill(8), c) for c in classes))
        missed = [f"U+{i:04X}" for i in range(0x110000) if stripped.match(chr(i)) and chr(i).isprintable() and not V.HIDDEN.match(chr(i))]
        self.assertEqual(missed, [])

    def test_replacing_a_transcript_lens_without_needsSrt_warns(self):
        """取代 `fidelity` 而忘了標 needsSrt，核心的忠實性 lens 就收不到「對照逐字稿」的指示，審閱照樣 PASS。"""
        said = "取代的 built-in lens 標了 needsSrt，這裡沒標"
        self.fx.write_lenses('key,focus,needsSrt,override\nfidelity,"逐條對照逐字稿",,true\n', profile="minutes")
        self.assertIn(said, self.assertGreen())
        self.fx.write_lenses('key,focus,needsSrt,override\nfidelity,"逐條對照逐字稿",true,true\n', profile="minutes")
        self.assertNotIn(said, self.assertGreen())
        # 內建那條本來就沒標的，不提
        self.fx.write_lenses('key,focus,needsSrt,override\ncross-document,"佐證文件",,true\n', profile="minutes")
        self.assertNotIn(said, self.assertGreen())

    def test_duplicate_key_within_file_is_error(self):
        self.fx.write_lenses('key,focus\ndupe,"一"\ndupe,"二"\n')
        self.assertRed(contains="key 重複")

    def test_collision_gate_fails_loud_when_catalog_missing(self):
        """R7 H1：真源讀不到時先前整段跳過，還印肯定式「N 條 lens ✓」。"""
        (self.fx.repo
         / "plugins/parallel-ai-agents/references/builtin-lenses.csv").unlink()
        self.fx.write_lenses('key,focus\narchitecture,"撞名"\n')
        # 只斷言「撞名閘門沒有跑」分不出這道守衛與下面 except OSError 的「讀取失敗」（R13 後靶存活）：
        # 守衛的價值是**說對原因**——「找不到」而不是「讀取失敗：[Errno 2]」。
        out = self.assertRed(contains="找不到 plugins/parallel-ai-agents/references/builtin-lenses.csv")
        self.assertIn("這不是「沒有撞名」", out)

    def test_collision_gate_fails_loud_when_catalog_header_changed(self):
        """R7 H1 的第二條路徑：header 缺 profile 欄時回 {} 而非 None，連保險都不觸發。"""
        cat = (self.fx.repo
               / "plugins/parallel-ai-agents/references/builtin-lenses.csv")
        lines = cat.read_text(encoding="utf-8").splitlines()
        lines[0] = "profileX,key,focus,needsSrt"
        cat.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.assertRed(contains="header 缺")

    # ---- profile 名稱閘門（R6 M7：工具不見時先前靜默蒸發）----
    def test_profile_gate_fails_loud_when_lister_missing(self):
        (self.fx.repo / "plugins/parallel-ai-agents/bin/pai-list-profiles").unlink()
        # R14 全輪量測：只斷言「閘門沒有跑」分不出這道守衛與下游「bash 跑不起來（rc=127）」的訊息——
        # stderr 不再進 annotation 之後兩者只差在說對原因。守衛的價值就是**說對原因**（同 R13「catalog 缺檔」）。
        self.assertRed(contains="找不到 plugins/parallel-ai-agents/bin/pai-list-profiles")

    def test_unknown_profile_filename_is_error(self):
        self.fx.write_lenses('key,focus\nx,"y"\n', profile="no-such-profile")
        self.assertRed(contains="不是既有 profile")

    # ---- bump 閘門 ----
    def test_changed_lens_without_bump_is_error_and_with_bump_passes(self):
        base = self.fx.commit("base")
        self.fx.write_lenses('key,focus\nperf,"新 lens"\n')
        self.fx.commit("改 lens，沒 bump")
        self.assertRed(("--base", base, "--event", "push"), contains="版本沒有增加")

        self.fx.edit_json("plugins/pai-lenses/.claude-plugin/plugin.json",
                          lambda d: d.__setitem__("version", "0.3.0"))
        self.fx.set_entry("pai-lenses", version="0.3.0")
        self.fx.commit("bump")
        out = self.assertGreen(("--base", base, "--event", "push"), msg="改 lens 且已 bump")
        self.assertIn("已 bump", out)

    def test_prerelease_to_final_counts_as_bump(self):
        """R7 M4：`0.3.0-rc1 → 0.3.0` 是最典型的發布動作，先前被判為未 bump。"""
        self.fx.edit_json("plugins/pai-lenses/.claude-plugin/plugin.json",
                          lambda d: d.__setitem__("version", "0.3.0-rc1"))
        self.fx.set_entry("pai-lenses", version="0.3.0-rc1")
        base = self.fx.commit("rc1")
        self.fx.write_lenses('key,focus\nperf,"新 lens"\n')
        self.fx.edit_json("plugins/pai-lenses/.claude-plugin/plugin.json",
                          lambda d: d.__setitem__("version", "0.3.0"))
        self.fx.set_entry("pai-lenses", version="0.3.0")
        self.fx.commit("rc → 正式版")
        self.assertGreen(("--base", base, "--event", "push"), msg="rc 轉正式版")

    def test_uncommitted_lens_change_is_surfaced_not_silently_green(self):
        """R6 H2：假綠燈出現在「無變更」那條路徑上，訊息必須在那裡也看得到。"""
        base = self.fx.commit("base")
        self.fx.write_lenses('key,focus\nperf,"尚未 commit"\n')
        out = self.assertGreen(("--base", base, "--event", "push"), msg="未 commit 的變更")
        self.assertIn("未 commit", out)

    def test_pack_rename_is_detected_not_reported_as_new_pack(self):
        """R7 M5：改名的那個 commit 先前走「新增整個 pack」那條，還說那是唯一合法情境。"""
        base = self.fx.commit("base")
        git(self.fx.repo, "mv", "plugins/pai-lenses", "plugins/lens-pack")
        self.fx.set_entry("pai-lenses", source="./plugins/lens-pack")
        self.fx.commit("改名")
        # 走 fx.run 而非自組 subprocess：R8 的 CRITICAL 根因就是環境在兩個地方各建一次，
        # 留一個平行入口等於把同一個坑重新挖好。改名後 script 路徑變了，用 script= 指定。
        rc, out = self.fx.run("--base", base, "--event", "push",
                              script="plugins/lens-pack/scripts/validate.py")
        self.assertNotIn("新增整個 pack", out, f"改名不是新增：\n{out}")
        self.assertIn("改名", out, out)
        # #33 verify R10 M3 更正：這裡先前斷言 `rc == 1` + 「版本沒有增加」——
        # 而這個 fixture 是**純改名**（一個 lens 字元都沒動）。也就是說這條測試
        # **把一個假陽性寫成了預期行為**：舊實作的變更清單那一側是 rename-blind，
        # 把搬移看成「每個 lens 都是新增」，於是要求為一次純目錄搬移 bump 版本。
        # M3 修掉那個假陽性之後，正確的預期是綠燈 + 明說偵測到純改名。
        # 「閘門照跑」由手足測試 test_rename_with_simultaneous_plugin_name_change…
        # 與 test_pure_rename_does_not_demand_a_bump 的第二段負責（那兩個有真的改內容）。
        self.assertEqual(rc, 0, f"純改名不該要求 bump：\n{out}")
        self.assertIn("純目錄改名", out)

    def test_file_moved_in_from_another_plugin_is_not_a_pack_rename(self):
        """git 把「從別的 plugin 搬一個檔進 pack」也報成 rename，先前那個來源目錄就被當成 pack 的舊位置：
        (a) 從另一個 pack 搬來的 lens 不要求 bump；(b) 同一個 PR 新增 pack 並從主 plugin 搬檔時，拿主 plugin 的版本來比。"""
        with self.subTest("a"):
            other = self.fx.repo / "plugins/other-pack"
            (other / ".claude-plugin").mkdir(parents=True); (other / "lenses").mkdir()
            (other / ".claude-plugin/plugin.json").write_text('{"name":"other-pack","version":"9.9.9"}\n', encoding="utf-8")
            (other / "lenses/academic.csv").write_text('key,focus\nmoved,"別的 pack 的 lens"\n', encoding="utf-8")
            self.fx.add_entry("other-pack", "./plugins/other-pack")
            base = self.fx.commit("base")
            git(self.fx.repo, "mv", "plugins/other-pack/lenses/academic.csv", "plugins/pai-lenses/lenses/academic.csv")
            self.fx.commit("把別的 pack 的 lens 搬進來，沒 bump")
            out = self.assertRed(("--base", base, "--event", "push"), contains="版本沒有增加")
            self.assertNotIn("純目錄改名", out)
        with self.subTest("b"):
            fx = Fixture(); self.addCleanup(fx.cleanup)
            note = fx.repo / "plugins/parallel-ai-agents/NOTES-move.md"
            note.write_text("一份會被搬走的筆記，內容夠長讓 git 認得出是同一個檔\n" * 3, encoding="utf-8")
            hold = fx.dir / "pack"; shutil.move(str(fx.repo / "plugins/pai-lenses"), str(hold))
            base = fx.commit("base：還沒有 pack")
            shutil.move(str(hold), str(fx.repo / "plugins/pai-lenses"))
            git(fx.repo, "mv", "plugins/parallel-ai-agents/NOTES-move.md", "plugins/pai-lenses/NOTES-move.md")
            fx.commit("新增 pack，並從主 plugin 搬一個檔")
            rc, out = fx.run("--base", base, "--event", "push")
            self.assertEqual(rc, 0, out); self.assertIn("本次在新增整個 pack", out)

    def test_missing_base_ref_is_error_not_silent_skip(self):
        self.assertRed(("--base", "0" * 40, "--event", "push"), contains="不在本地歷史內")

    def test_workflow_dispatch_without_base_is_not_an_error(self):
        """R5：一個結構上不可能綠的檢查，下一個人會直接把 fail-loud 拿掉。

        **必須帶 ci=True**：不帶的話命中的是「本機執行」分支，這條測試就與
        workflow_dispatch 無關（#33 verify R8 CRITICAL）。"""
        out = self.assertGreen(("--event", "workflow_dispatch"), msg="CI 手動觸發", ci=True)
        self.assertIn("workflow_dispatch", out)

    def test_ci_push_without_base_is_error(self):
        """R4 的頭號修正：push-to-main 沒有 base 時閘門結構性不存在。"""
        self.assertRed(("--event", "push"), contains="沒有跑", msg="CI push 無 base", ci=True)

    def test_ci_pull_request_without_base_is_error(self):
        self.assertRed(("--event", "pull_request"), contains="沒有 base ref",
                       msg="CI PR 無 base", ci=True)

    def test_local_run_without_base_is_a_note_not_an_error(self):
        """本機執行不該被擋 —— 但那是**因為它是本機**，不是因為沒人在看。"""
        out = self.assertGreen(msg="本機無 base", ci=False)
        self.assertIn("本機執行", out)

    def test_fixture_ignores_the_callers_git_environment(self):
        """#33 verify R71 第 1 列：git 在 linked worktree 的 hook 與 `rebase --exec` 裡會匯出 `GIT_DIR`；`git()` 與 `Fixture.run` 先前沿用
        呼叫者的環境，於是 `git init`／`config`／`commit` 全落在呼叫者的 repo 上（`core.bare` 變 true、多出 `[user]` 與 commit），測試本身全綠。
        在那種環境裡跑一次 `Fixture`、commit 與 validate.py：被指到的 repo 一個位元組都不能變，而且 commit 真的落在 fixture 自己的 repo——
        沒有後一半，「什麼都沒做」也會讓前一半成立。`Fixture.run` 那一半：validate.py 要在 fixture 的 repo 裡找得到 base，環境漏過去時它會去問別人的 repo。"""
        import unittest.mock
        with tempfile.TemporaryDirectory(prefix="pai-validate-caller-") as td:
            caller = pathlib.Path(td)
            git(caller, "init", "-q", ".")
            (caller / "c.txt").write_text("caller\n", encoding="utf-8")
            git(caller, "add", "c.txt")
            git(caller, "-c", "user.name=c", "-c", "user.email=c@example.invalid", "-c", "commit.gpgsign=false", "commit", "-qm", "caller")

            def snapshot():
                return {str(p.relative_to(caller)): p.read_bytes() if p.is_file() else None for p in caller.rglob("*")}
            before = snapshot()
            self.assertIn(".git/HEAD", before)
            with unittest.mock.patch.dict(os.environ, {"GIT_DIR": str(caller / ".git"), "GIT_WORK_TREE": str(caller),
                                                       "GIT_INDEX_FILE": str(caller / ".git" / "index")}):
                fx = Fixture()
                self.addCleanup(fx.cleanup)
                base = fx.commit("base")
                (fx.repo / "README.md").write_text("第二個 commit\n", encoding="utf-8")
                fx.commit("second")
                rc, out = fx.run("--base", base, "--event", "push")
            after = snapshot()
            self.assertEqual(sorted(k for k in before.keys() | after.keys() if before.get(k, "") != after.get(k, "")), [],
                             "GIT_DIR 指到的 repo 被改動了")
        self.assertRegex(base, r"\A[0-9a-f]{40}\Z", "fixture 自己的 repo 沒有 commit")
        self.assertEqual(git(fx.repo, "rev-list", "--count", "HEAD").stdout.strip(), "2", "commit 沒有落在 fixture 自己的 repo")
        self.assertEqual(rc, 0, f"validate.py 要在 fixture 的 repo 裡找得到 base：\n{out}")

    # ---- 層 ① 的 bump 閘門（#42）：改 PROFILES 不 bump 主 plugin，先前 CI 全綠 ----
    HARNESS = "plugins/parallel-ai-agents/workflows/ensemble-workflow.js"
    MAIN_PJ = "plugins/parallel-ai-agents/.claude-plugin/plugin.json"

    def edit_harness(self, old, new, fx=None):
        fx = fx or self.fx
        p = fx.repo / self.HARNESS
        src = p.read_text(encoding="utf-8")
        self.assertEqual(src.count(old), 1, f"fixture 的錨點必須恰好一處：{old!r}")
        p.write_text(src.replace(old, new), encoding="utf-8")

    def bump_main(self, version="2.99.0"):
        self.fx.edit_json(self.MAIN_PJ, lambda d: d.__setitem__("version", version))
        self.fx.set_entry("parallel-ai-agents", version=version)

    def test_builtin_lens_change_without_main_bump_is_error_and_with_bump_passes(self):
        """#42 的本體：層 ① 的 focus 改一個字、不 bump 主 plugin → 紅；bump 之後 → 綠。
        兩種事件語意（push 的 exact-tree、PR 的 merge-base）都要紅——兩道 bump 閘門共用同一個 cmp_base。

        #42 verify R7：pull_request 那一側先前用線性歷史（base 就是 merge-base），把 cmp_base 接成 base 本身也照紅——
        那個 subTest 分不出兩種語意。現在它的 base 是**分岔的 main tip**，而 main 上已經有**同一個** focus 修改
        （cherry-pick 的形狀）：exact-tree 看兩側相同 → 綠；merge-base 看「這個分支引入了什麼」→ 紅。
        兩個方向都斷言，語意接反了才會被抓到。"""
        base = self.fx.commit("base")
        self.edit_harness("這句話還站得住嗎", "這句話還站得住嗎？")
        pr_tip = self.fx.commit("改層 ① 的 focus，沒 bump")
        git(self.fx.repo, "checkout", "-q", base)
        git(self.fx.repo, "checkout", "-qb", "mainline")
        self.edit_harness("這句話還站得住嗎", "這句話還站得住嗎？")
        (self.fx.repo / "README.md").write_text("main 也往前走了\n", encoding="utf-8")
        main_tip = self.fx.commit("main：同一個 focus 修改（cherry-pick）＋無關改動")
        git(self.fx.repo, "checkout", "-q", pr_tip)
        for event, cmp in (("push", base), ("pull_request", main_tip)):
            with self.subTest(event=event):
                out = self.assertRed(("--base", cmp, "--event", event), contains="層 ① 的 PROFILES 改了")
                self.assertIn("parallel-ai-agents 的版本沒有增加", out)
                self.assertIn("minutes: ~lens fidelity", out, "訊息要指出是哪條 lens")
                self.assertNotIn("lenses/ 改了", out, "層 ② 沒動，不得冒名")
        with self.subTest(event="push（對分岔的 main tip：證明上面的 pull_request 紅是 merge-base 造成的）"):
            out = self.assertGreen(("--base", main_tip, "--event", "push"), msg="exact-tree：兩側 PROFILES 相同")
            self.assertIn("求值後的 PROFILES 與 base 相同", out)
        self.bump_main()
        self.fx.commit("bump 主 plugin")
        out = self.assertGreen(("--base", base, "--event", "push"), msg="改層 ① 且已 bump")
        self.assertIn(f"主 plugin 已 bump：{Fixture.VERSIONS['parallel-ai-agents']} → 2.99.0", out)
        # 版本不同、但變小：不是 bump
        self.bump_main("1.9.0")
        self.fx.commit("主 plugin 降版")
        self.assertRed(("--base", base, "--event", "push"), contains="parallel-ai-agents 的版本沒有增加")

    def test_builtin_gate_compares_canonical_text_not_python_values(self):
        """#42 verify R2：判定先前比 json.loads 後的 Python 值，而 Python 的 `False == 0`——`codexDefault: false` → `0`
        （JS 端是不同型別、`!!` 之外的讀法會分岔）被判「相同」、印「無需 bump ✓」。差異摘要也要指得出是哪個欄位。"""
        base = self.fx.commit("base")
        self.edit_harness("  minutes: {\n    title: '會議記錄',\n    codexDefault: false,",
                          "  minutes: {\n    title: '會議記錄',\n    codexDefault: 0,")
        self.fx.commit("codexDefault false → 0")
        out = self.assertRed(("--base", base, "--event", "push"), contains="層 ① 的 PROFILES 改了")
        self.assertIn("minutes.codexDefault", out)
        self.assertNotIn("主 plugin 無需 bump", out)

    def test_lister_harness_contract_change_is_red_even_with_bump_and_says_split_it(self):
        """#42 verify R3（已知限制，釘住而不是修掉）：base 側也用 HEAD 的 lister 求值。同一個 PR 把 Orchestration
        分隔線改名、lister 跟著改 → base 的 harness 抽不出 PROFILES → **bump 了也紅**。訊息必須說出唯一的出路：拆兩步。"""
        base = self.fx.commit("base")
        self.edit_harness("// ── Orchestration ──", "// ── Orchestration v2 ──")
        lister = self.fx.repo / "plugins/parallel-ai-agents/bin/pai-list-profiles"
        src = lister.read_text(encoding="utf-8")
        self.assertEqual(src.count("/^\\/\\/ ── Orchestration ──/"), 1)
        lister.write_text(src.replace("/^\\/\\/ ── Orchestration ──/", "/^\\/\\/ ── Orchestration v2 ──/"),
                          encoding="utf-8")
        self.bump_main()
        self.fx.commit("lister↔harness 契約一起改（已 bump）")
        out = self.assertRed(("--base", base, "--event", "push"), contains="base 那一版")
        self.assertIn("拆成兩個 PR／兩步", out)

    def test_builtin_gate_warns_that_an_uncommitted_lister_is_what_evaluates(self):
        """#42 verify R7：harness／plugin.json 取自 git 物件（未 commit 的改動看不見）；lister 相反——取自工作目錄，
        未 commit 的改動**會被用上**。先前 git status 只看前兩者，改到一半的 lister 決定了判定卻一句話都沒有。"""
        base = self.fx.commit("base")
        lister = self.fx.repo / "plugins/parallel-ai-agents/bin/pai-list-profiles"
        lister.write_text(lister.read_text(encoding="utf-8") + "# 未 commit 的 lister 改動\n", encoding="utf-8")
        out = self.assertGreen(("--base", base, "--event", "push"), msg="只有 lister 未 commit")
        self.assertIn("pai-list-profiles 有未 commit 的修改", out)
        self.assertNotIn("層 ① 的 bump 檢查**只涵蓋已 commit 的內容**", out,
                         "lister 的未 commit 改動**有**被用上——說成「只涵蓋已 commit」是反話")

    def test_builtin_profile_level_field_and_new_lens_both_count(self):
        """什麼算「lens 改了」：profile 級欄位（CSV 描述不了、只能在層 ① 改）與新增 lens 都算。"""
        base = self.fx.commit("base")
        self.edit_harness("codexMaxTime: 900", "codexMaxTime: 901")
        self.edit_harness("const PROFILES = {\n  minutes: {\n    title: '會議記錄',\n    codexDefault: false,\n    lenses: [\n",
                          "const PROFILES = {\n  minutes: {\n    title: '會議記錄',\n    codexDefault: false,\n    lenses: [\n"
                          "      { key: 'brand-new', focus: '新 lens' },\n")
        self.fx.commit("profile 級欄位 + 新 lens")
        out = self.assertRed(("--base", base, "--event", "push"), contains="層 ① 的 PROFILES 改了")
        self.assertIn("academic.codexMaxTime", out)
        self.assertIn("minutes: +lens brand-new", out)

    def test_harness_change_outside_profiles_does_not_demand_a_bump(self):
        """路徑判準會把 harness 的每一個改動都當成 lens 改動——假陽性的下場是有人把閘門拿掉（#42 本文）。
        Orchestration 之後的改動、PROFILES 內的純排版（註解）都不算：比的是求值後的值。"""
        base = self.fx.commit("base")
        self.edit_harness("const PROFILES = {\n", "const PROFILES = {\n  // 只是一行註解，值不變\n")
        p = self.fx.repo / self.HARNESS
        p.write_text(p.read_text(encoding="utf-8") + "\n// orchestration 之後的改動\n", encoding="utf-8")
        self.fx.commit("harness 改了但 PROFILES 的值沒變")
        out = self.assertGreen(("--base", base, "--event", "push"), msg="非 lens 的 harness 改動")
        self.assertIn("求值後的 PROFILES 與 base 相同", out)

    def test_symlinked_harness_cannot_hide_a_profiles_change(self):
        """第一版有「harness 的 blob 兩側相同就跳過」的捷徑——harness 在 git 裡是 repo 內 symlink 時，blob 是連結文字，
        指向的檔改了 PROFILES 而 blob 不變，捷徑印「無需 bump ✓」。check_csvs 在這個形狀下是綠的（lister 經 symlink
        讀得到、目標在 repo 內），所以只有這道閘門會叫。現在兩側一律求值：對非惡意的 symlink，連結文字求值會失敗
        → fail-loud（刻意寫成合法 JS 的連結文字不在防範內——威脅模型見 check_builtin_bumped 的註解，#42 verify R5）。"""
        h = self.fx.repo / self.HARNESS
        real = h.with_name("ensemble-workflow.real.js")
        h.rename(real)
        h.symlink_to(real.name)
        base = self.fx.commit("harness 變成 repo 內 symlink")
        src = real.read_text(encoding="utf-8")
        real.write_text(src.replace("這句話還站得住嗎", "這句話還站得住嗎？", 1), encoding="utf-8")
        self.fx.commit("改 symlink 指向的檔裡的 PROFILES")
        out = self.assertRed(("--base", base, "--event", "push"), contains="無法求值")
        self.assertNotIn("主 plugin 無需 bump", out)

    def test_builtin_gate_reads_committed_history_and_surfaces_uncommitted_edits(self):
        """R6 H2 的同一條規則：兩側都取 git 物件；未 commit 的 PROFILES 改動要講出來，不是安靜的「無變更 ✓」。"""
        base = self.fx.commit("base")
        self.edit_harness("這句話還站得住嗎", "這句話還站得住嗎？")
        out = self.assertGreen(("--base", base, "--event", "push"), msg="未 commit 的層 ① 改動")
        self.assertIn("層 ① 的 bump 檢查**只涵蓋已 commit 的內容**", out)
        self.assertIn(self.HARNESS, out)

    def test_builtin_gate_fails_loud_when_base_profiles_cannot_be_evaluated(self):
        """base 那一版求值失敗 ≠ 無需 bump。HEAD 側正常（check_csvs 綠），只有 base 壞——只有這道守衛會說。"""
        self.edit_harness("codexMaxTime: 900", "codexMaxTime: 900 +")
        base = self.fx.commit("base 的 PROFILES 是壞的")
        self.edit_harness("codexMaxTime: 900 +", "codexMaxTime: 900")
        self.fx.commit("修好")
        out = self.assertRed(("--base", base, "--event", "push"), contains="無法求值 base 那一版的 PROFILES")
        self.assertNotIn("主 plugin 無需 bump", out)
        self.assertIn("拆成兩個 PR／兩步", out, "base 側求值失敗要點出 lister↔harness 契約那條出路（#42 verify R3）")

    def test_builtin_gate_fails_loud_when_evaluation_yields_no_profiles(self):
        """lister rc=0 但輸出空物件（`PROFILES = {}`）＝抽取壞了，不是「兩側相同」。"""
        base = self.fx.commit("base")
        self.edit_harness("const PROFILES = {\n", "const PROFILES = {}\nconst _UNUSED = {\n")
        self.fx.commit("PROFILES 變成空物件")
        self.assertRed(("--base", base, "--event", "push"), contains="沒有輸出非空的 JSON 物件")

    def test_builtin_gate_fails_loud_when_harness_missing_at_base(self):
        """base 上讀不到 harness（被搬過、或 base 太舊）≠ 無需 bump。"""
        p = self.fx.repo / self.HARNESS
        keep = p.read_text(encoding="utf-8")
        p.unlink()
        base = self.fx.commit("base 沒有 harness")
        p.write_text(keep, encoding="utf-8")
        self.fx.commit("harness 回來")
        self.assertRed(("--base", base, "--event", "push"), contains=f"base 上讀不到 {self.HARNESS}")

    def test_builtin_gate_names_the_lister_when_it_cannot_run(self):
        """lister 不在 → 說對原因（層 ① 閘門沒有跑），不是下游 bash rc=127 的「無法求值」。"""
        base = self.fx.commit("base")
        self.edit_harness("這句話還站得住嗎", "這句話還站得住嗎？")
        self.fx.commit("改層 ①")
        (self.fx.repo / "plugins/parallel-ai-agents/bin/pai-list-profiles").unlink()
        self.fx.commit("lister 不見了")
        out = self.assertRed(("--base", base, "--event", "push"),
                             contains="層 ① 的 bump 閘門沒有跑（無法判斷 PROFILES 有沒有變）")
        self.assertNotIn("無法求值", out)

    def test_builtin_gate_fails_loud_when_main_manifest_missing_at_base(self):
        base_pj = self.fx.repo / self.MAIN_PJ
        keep = base_pj.read_text(encoding="utf-8")
        base_pj.unlink()
        base = self.fx.commit("base 沒有主 plugin.json")
        base_pj.write_text(keep, encoding="utf-8")
        self.edit_harness("這句話還站得住嗎", "這句話還站得住嗎？")
        self.fx.commit("改層 ①")
        out = self.assertRed(("--base", base, "--event", "push"), contains="無法比較版本")
        self.assertIn(f"base 上沒有 {self.MAIN_PJ}", out)

    def test_resolve_cmp_base_crash_names_both_bump_gates(self):
        """R14 L-3a 的同一條：閘門之間的相依也要具名。resolve_cmp_base 拋例外時，兩道 bump 閘門都要被點名「沒有跑」，
        不能與「已回報、不跑」的 None 混在一起而安靜。在行程內 monkeypatch（不走 Fixture.run 的內部錯誤攔截）。"""
        import io, contextlib
        sys.path.insert(0, str(HERE)); import validate as V
        def boom(*_a, **_k):
            raise RuntimeError("boom")
        buf, plain = io.StringIO(), io.StringIO()
        orig = sys.argv, V.resolve_cmp_base, V.RAW_OUT
        try:
            sys.argv = ["validate.py"]; V.resolve_cmp_base = boom; V.RAW_OUT = buf
            with contextlib.redirect_stdout(plain):
                rc = V.main()
        finally:
            sys.argv, V.resolve_cmp_base, V.RAW_OUT = orig
        out = buf.getvalue() + plain.getvalue()
        self.assertEqual(rc, 1, out)
        self.assertIn("閘門 resolve_cmp_base 未跑完", out)
        self.assertIn("check_bumped 與 check_builtin_bumped 沒有跑", out)

    # ---- 壞掉的 manifest 不可吃掉已累積的 annotation（R6 M5）----
    def test_broken_plugin_json_still_prints_accumulated_errors(self):
        base = self.fx.commit("base")
        self.fx.write_lenses('key,focus\nperf,"新"\n')
        self.fx.commit("改 lens")
        (self.fx.repo / "plugins/pai-lenses/.claude-plugin/plugin.json").write_text(
            "{ this is not json", encoding="utf-8")
        self.fx.commit("弄壞 plugin.json")
        rc, out = self.fx.run("--base", base, "--event", "push")
        self.assertEqual(rc, 1, out)
        self.assertNotIn("Traceback", out, f"不該是裸 traceback：\n{out}")
        self.assertGreaterEqual(out.count("::error"), 2,
                                f"先前的檢查已寫進 errs 的 annotation 必須印得出來：\n{out}")


    # ---- 版本同步：root CLAUDE.md 標為 CRITICAL 的那一條（R8 發現零覆蓋）----
    def test_one_sided_bump_is_error_and_two_sided_passes(self):
        """`plugins/pai-lenses/README.md` 對外承諾「只改一處 → CI 會擋」。先前那句沒有測試守。"""
        self.fx.edit_json("plugins/pai-lenses/.claude-plugin/plugin.json",
                          lambda d: d.__setitem__("version", "0.3.0"))
        self.assertRed(contains="version 不同步", msg="只改 plugin.json")
        self.fx.set_entry("pai-lenses", version="0.3.0")
        self.assertGreen(msg="兩處都改")

    def test_version_missing_on_both_sides_is_not_treated_as_in_sync(self):
        """R4：`mp_ver != pj_ver` 先前把「兩邊都沒有」判為一致並印 ✓ —— 而那正是 pack 會靜默消失的條件。"""
        self.fx.edit_json("plugins/pai-lenses/.claude-plugin/plugin.json",
                          lambda d: d.pop("version", None))
        def drop(d):
            for e in d["plugins"]:
                if e.get("name") == "pai-lenses":
                    e.pop("version", None)
        self.fx.edit_json(".claude-plugin/marketplace.json", drop)
        self.assertRed(contains="缺 version")

    def test_no_in_repo_plugin_checked_is_error(self):
        """`seen == 0` 保險：一個沒有檢查到任何東西的閘門是形同虛設，不是通過。

        entry 名稱**動態枚舉**，不寫死 —— 寫死兩個名字的話，新增第三個 plugin 就會讓
        這條測試紅掉（它的 source 仍是本地、`seen` 不為 0），而那是測試不夠 general，
        不是產品有問題。這條測試自己就是 M21 那類脆弱性的一個實例。"""
        def all_remote(d):
            for i, e in enumerate(d["plugins"]):
                e["source"] = f"https://example.com/{i}"
        self.fx.edit_json(".claude-plugin/marketplace.json", all_remote)
        self.assertRed(contains="形同虛設")

    def test_description_drift_warns(self):
        self.fx.set_entry("pai-lenses", description="與 plugin.json 不同的敘述")
        out = self.assertGreen(msg="description 不同步不該擋")
        self.assertIn("description 兩處不同步", out)

    # ---- CSV 形狀：每一條都對應一個「看起來像合法 lens、實際不會被載入」的形狀 ----
    def test_duplicate_header_column_is_error(self):
        self.fx.write_lenses('key,focus,key\nperf,"x",y\n')
        self.assertRed(contains="重複欄位")

    def test_unquoted_comma_in_focus_is_error(self):
        """pack README 明列的頭號陷阱：focus 的逗號沒 quote → 欄位錯位、focus 被截斷。"""
        self.fx.write_lenses('key,focus,needsSrt,override\nperf,檢查 a, b, c,,\n')
        self.assertRed(contains="欄位數多於 header")

    def test_missing_closing_quote_is_error_not_a_swallowed_lens(self):
        """少一個右引號時，csv 預設把後面幾列整段當成這一欄的內容：beta 不見了，alpha 的 focus 黏著 beta 的文字，印「2 條 lens ✓」。"""
        self.fx.write_lenses('key,focus\nalpha,"look for A, and B\nbeta,"look for C"\ngamma,"look for D"\n')
        self.assertRed(contains="解析失敗")

    def test_lens_key_reserved_by_the_harness_is_error(self):
        """harness 標 finding 來源用的名字都要擋。清單對照 harness 原始碼裡 `lens: '<名字>'` 的字面。"""
        sys.path.insert(0, str(HERE)); import validate as V
        js = (REPO / self.HARNESS).read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r"\blens: '([^']+)'", js)), set(V.RESERVED_LENS_KEYS))
        for key in V.RESERVED_LENS_KEYS:
            with self.subTest(key=key):
                self.fx.write_lenses(f'key,focus,needsSrt,override\n{key},"look for A, and B",,true\n')
                self.assertRed(contains="席次名")

    def test_wholesale_copied_catalog_header_is_error(self):
        """整份複製 builtin-lenses.csv：key 欄拿到 profile 名、focus 欄拿到 key，每列看起來仍合法。"""
        self.fx.write_lenses('profile,key,focus,needsSrt\ncode,architecture,"x",\n')
        self.assertRed(contains="builtin-lenses.csv 的格式")

    def test_zero_lenses_parsed_is_error(self):
        self.fx.write_lenses("key,focus\n")
        self.assertRed(contains="0 條 lens")

    def test_key_starting_with_hash_is_error(self):
        """CSV 沒有註解語法 —— 那一列會變成一條真的 lens 送進 reviewer prompt。"""
        self.fx.write_lenses('key,focus\n# 這是註解,"x"\nperf,"y"\n')
        self.assertRed(contains="'#' 開頭")

    def test_subdirectory_in_lenses_is_error(self):
        (self.fx.repo / "plugins/pai-lenses/lenses/sub").mkdir()
        self.assertRed(contains="不能有子目錄")

    def test_uppercase_csv_extension_is_error(self):
        """consumer 用 <profile>.csv 精確比對 —— 大小寫不同的檔案不會被載入。"""
        (self.fx.repo / "plugins/pai-lenses/lenses/academic.CSV").write_text(
            'key,focus\nx,"y"\n', encoding="utf-8")
        self.assertRed(contains="小寫 .csv")

    def test_missing_lenses_dir_is_error(self):
        shutil.rmtree(self.fx.repo / "plugins/pai-lenses/lenses")
        self.assertRed(contains="找不到")

    def test_lenses_dir_with_no_csv_is_error(self):
        for f in (self.fx.repo / "plugins/pai-lenses/lenses").iterdir():
            f.unlink()
        # R15 全輪量測：check_lens_dir_shape 自己的訊息與 main() 新加的「check_csvs 沒有跑（沒有合法 CSV）」都含
        # 「沒有任何合法」——只斷言那四個字分不出這道守衛。守衛的價值是**說對原因**（同 R13/R14 的兩個先例）。
        self.assertRed(contains="lenses/ 下沒有任何合法的 <profile>.csv")

    def test_unrecognised_truthy_value_is_error(self):
        """不只是 `override=maybe`：focus 的逗號沒包好、欄位數又沒超過 header 時，後半句掉進這兩欄，focus 被截斷而列數看起來都對。"""
        for row, shown in (('perf,"x",,maybe', "第 2 列的 override 是 'maybe'"),
                           ('perf,看熱路徑, 特別是迴圈', "第 2 列的 needsSrt 是 ' 特別是迴圈'"),
                           ('perf, "看熱路徑, 特別是迴圈"', "第 2 列的 needsSrt 是 ' 特別是迴圈\"'")):
            with self.subTest(row=row):
                self.fx.write_lenses(f'key,focus,needsSrt,override\n{row}\n')
                self.assertIn(shown, self.assertRed(contains="不是可辨識的真假值"))

    def test_nul_in_csv_is_error_on_every_python(self):
        """csv 模組 3.11 起照收 NUL，之前拒收；解析器一律拒收，CI 也要。"""
        self.fx.write_lenses('key,focus\nperf,"查\0效能"\n')
        self.assertRed(contains="NUL")

    # ---- 真源工具的失敗模式 ----
    def test_lister_succeeding_with_empty_output_is_error(self):
        """rc=0 但空輸出 → known_profiles 是空 set → 每個 CSV 都被報「不是既有 profile（真源有：）」。"""
        lister = self.fx.repo / "plugins/parallel-ai-agents/bin/pai-list-profiles"
        lister.write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8")
        self.assertRed(contains="沒有輸出任何 profile")

    def test_catalog_parsing_to_zero_rows_is_error(self):
        cat = self.fx.repo / "plugins/parallel-ai-agents/references/builtin-lenses.csv"
        cat.write_text("profile,key,focus,needsSrt\n", encoding="utf-8")
        self.assertRed(contains="0 條 built-in lens")

    def test_malformed_argv_is_always_a_usage_error(self):
        """argv 的每一個洞，後果都是**安靜地換掉判準**（R8 起，R9 補完）。

        R8 只讓未知**旗標**（`-` 開頭）fail-loud —— 那是同一個缺陷的一半，因為 workflow
        實際傳的是旗標**值**。R9 實測：漏打 `--event`（`--base <sha> push`）時 `push` 被當
        位置參數丟棄、event 變 None → 走 merge-base 而非 exact-tree，在 force-push 情境下
        印出 `無需 bump ✓` exit 0，而正確呼叫報「版本沒有增加」exit 1。
        **R5 修掉的漏檢經由 argv 層原樣復活。** 現在一律由 argparse 擋。"""
        for args, label in [
            (("--events", "push"), "未知旗標"),
            (("--base", "HEAD", "push"), "漏打 --event（值變成位置參數）"),
            (("--event", "--base", "HEAD"), "旗標值是另一個旗標"),
            (("--event", "pusch"), "--event 不在列舉內"),
            (("--base", "HEAD", "garbage"), "多餘的位置參數"),
            (("--base",), "旗標缺值"),
        ]:
            with self.subTest(case=label):
                rc, out = self.fx.run(*args)
                self.assertEqual(rc, 2, f"{label} 必須是用法錯誤：\n{out}")

    def test_event_semantics_differ_between_push_and_default(self):
        """`--event` 的語意分流是本 PR 兩個世代修正的核心，先前**零測試覆蓋**（R9 H11）。

        建構 force-push 的分岔歷史：A 有 lens L1；B（舊 main tip）改成 L2 並 bump；
        force-push 後的新 tip C 由 A 長出（L2 被回退、版本退回）。
        `--event push` 問「這次 push 讓 main 變成什麼」→ exact-tree → 看得到回退；
        缺省（merge-base）問「這個分支引入了什麼」→ 相對 A 沒有變更。
        兩個方向都要斷言，只驗其一的話把語意接反了也不會被抓到。"""
        self.fx.write_lenses('key,focus\nL1,"第一版"\n')
        a = self.fx.commit("A")
        self.fx.write_lenses('key,focus\nL2,"第二版"\n')
        self.fx.edit_json("plugins/pai-lenses/.claude-plugin/plugin.json",
                          lambda d: d.__setitem__("version", "0.3.0"))
        self.fx.set_entry("pai-lenses", version="0.3.0")
        b = self.fx.commit("B（舊 main tip）")
        git(self.fx.repo, "checkout", "-q", a)
        git(self.fx.repo, "checkout", "-qb", "forced")

        self.assertRed(("--base", b, "--event", "push"), contains="版本沒有增加",
                       msg="push＝exact-tree，必須看見 lens 被回退")
        out = self.assertGreen(("--base", b), msg="缺省＝merge-base，相對 A 確實沒有變更")
        self.assertIn("merge-base", out)

    # ---- entry 身分（R9 H2/M13：`name` 先前只出現在錯誤訊息裡，從不參與判定）----
    def test_entry_name_must_match_plugin_json_name(self):
        """訊息必須指名**哪一種**問題：缺 name 與 name 打錯的下游後果不同（一個是沒有名字
        可裝、一個是裝錯名字），只斷言 rc=1 的話把兩條分支合成一條也不會被抓到。"""
        for label, fn, expect in (
            ("缺 name", lambda e: e.pop("name", None), "沒有 name"),
            ("name 打錯", lambda e: e.update(name="pai-lense"), "不一致"),
        ):
            with self.subTest(case=label):
                fx = Fixture(); self.addCleanup(fx.cleanup)
                def edit(d, fn=fn):
                    for e in d["plugins"]:
                        if str(e.get("source", "")).endswith("pai-lenses"):
                            fn(e)
                fx.edit_json(".claude-plugin/marketplace.json", edit)
                rc, out = fx.run()
                self.assertEqual(rc, 1, f"{label}：\n{out}")
                self.assertIn(expect, out, f"{label} 的訊息要指名問題：\n{out}")

    def test_duplicate_entry_name_is_error(self):
        self.fx.add_entry("pai-lenses", "./plugins/pai-lenses", version="0.2.0")
        self.assertRed(contains="entry name 'pai-lenses' 重複", msg="同名 entry")

    def test_two_entries_pointing_at_the_same_dir_is_error(self):
        """名字不同、source 相同 —— 只有這個形狀能單獨驗到路徑重複那道檢查。
        先前的測試同時撞名又撞路徑，撞名那道就把它蓋掉了（#33 verify R9 mutation 存活）。"""
        self.fx.add_entry("some-other-name", "./plugins/pai-lenses", version="0.2.0")
        self.assertRed(contains="指向同一個目錄")

    # ---- lenses/ 的讀取面（R9 H1/M17 + H5）----
    def test_symlink_in_lenses_is_rejected_without_leaking_content(self):
        secret = self.fx.dir / "secret.txt"
        secret.write_text("TOP-SECRET-FIRST-LINE\n", encoding="utf-8")
        (self.fx.repo / "plugins/pai-lenses/lenses/leak.csv").symlink_to(secret)
        out = self.assertRed(contains="不能有 symlink")
        self.assertNotIn("TOP-SECRET", out, "目標檔內容不可進 CI annotation")

    def test_hidden_files_are_triaged_into_three_kinds(self):
        """封閉列舉的三種處置各驗一次（#33 verify R9）：已知 OS 產物靜默略過、
        隱藏的 `.csv` 報錯（它看起來像 lens 但不會被載入）、其他未知隱藏檔印 warning
        而不是把整支擋掉。只驗前兩種的話，第三種被改成 error 也不會被抓到。"""
        lenses = self.fx.repo / "plugins/pai-lenses/lenses"
        (lenses / ".DS_Store").write_bytes(b"\x00")
        out = self.assertGreen(msg="OS 產物照舊略過")
        # #33 verify R10 H7：先前只斷言 rc=0 —— 把白名單整條拿掉，`.DS_Store` 會落到
        # 「不認識的隱藏檔」那條印一則 warning，rc 仍是 0，**測試照樣綠**。
        # 白名單的價值是「**靜默**略過已知 OS 產物」，所以測試必須斷言靜默。
        self.assertNotIn(".DS_Store", out, f"已知 OS 產物必須靜默略過：\n{out}")

        (lenses / ".foo").write_text("x", encoding="utf-8")
        out = self.assertGreen(msg="未知隱藏檔不該擋下整支")
        self.assertIn("不認識的隱藏檔", out)
        (lenses / ".foo").unlink()

        (lenses / ".lecture.csv").write_text('key,focus\nx,"y"\n', encoding="utf-8")
        self.assertRed(contains="隱藏的 .csv")

    # ---- manifest 型別（R9 H7：R6 M5 的第二個站點）----
    def test_valid_json_of_wrong_type_does_not_crash(self):
        """R6 M5 只覆蓋語法壞掉的 JSON。合法 JSON 但不是物件會拋 AttributeError ——
        不在任何 except 裡，整支 crash，已累積的 annotation 一條都印不出來。"""
        for rel, label in (
            ("plugins/pai-lenses/.claude-plugin/plugin.json", "pack plugin.json"),
            ("plugins/parallel-ai-agents/.claude-plugin/plugin.json", "主 plugin.json"),
            (".claude-plugin/marketplace.json", "marketplace.json"),
        ):
            with self.subTest(file=label):
                fx = Fixture(); self.addCleanup(fx.cleanup)
                (fx.repo / rel).write_text("[]", encoding="utf-8")
                rc, out = fx.run()
                self.assertEqual(rc, 1, out)
                self.assertNotIn("Traceback", out, f"{label} 不該是裸 traceback：\n{out}")
                self.assertIn("不是物件", out, f"{label} 必須是 load_obj 的具名訊息：\n{out}")

    def test_marketplace_plugins_of_wrong_type_does_not_crash(self):
        self.fx.edit_json(".claude-plugin/marketplace.json",
                          lambda d: d.__setitem__("plugins", ["pai-lenses"]))
        out = self.assertRed(contains="`plugins` 的元素必須是物件")
        self.assertNotIn("Traceback", out)

    def test_plugins_not_a_list_gives_one_clear_error_not_a_cascade(self):
        """`plugins` 是 dict 時，沒有前置守衛也不會 crash —— `for entry in plugins` 會迭代
        key，每個 key 都不是 dict，於是報一串「元素不是物件」。rc 相同、也沒有 traceback，
        所以只斷言 rc 的測試分辨不出來。這道守衛的價值是**一則說對原因的訊息**。"""
        self.fx.edit_json(".claude-plugin/marketplace.json",
                          lambda d: d.__setitem__("plugins", {"pai-lenses": {}}))
        out = self.assertRed(contains="`plugins` 必須是陣列")
        self.assertEqual(out.count("::error"), 1, f"應該只有一則訊息：\n{out}")

    # ---- 改名偵測（R9 H8：先前綁在 plugin.json 的 name 上）----
    def test_rename_with_simultaneous_plugin_name_change_is_still_detected(self):
        """目錄改名同時改 plugin 名是很常見的一個 PR。先前 `_find_pack_at` 只比 `name`，
        於是整條偵測失效並印「這是唯一合法的略過情境」—— 那句話在這條路徑上是假的。"""
        base = self.fx.commit("base")
        git(self.fx.repo, "mv", "plugins/pai-lenses", "plugins/lens-pack")
        self.fx.edit_json("plugins/lens-pack/.claude-plugin/plugin.json",
                          lambda d: d.__setitem__("name", "lens-pack"))
        def ent(d):
            for e in d["plugins"]:
                if e.get("name") == "pai-lenses":
                    e.update(name="lens-pack", source="./plugins/lens-pack")
        self.fx.edit_json(".claude-plugin/marketplace.json", ent)
        (self.fx.repo / "plugins/lens-pack/lenses/code.csv").write_text(
            'key,focus\nnew,"改名後新增，沒 bump"\n', encoding="utf-8")
        self.fx.commit("改名 + 改 plugin 名 + 加 lens，不 bump")
        rc, out = self.fx.run("--base", base, "--event", "push",
                              script="plugins/lens-pack/scripts/validate.py")
        self.assertNotIn("新增整個 pack", out, f"改名不是新增：\n{out}")
        self.assertEqual(rc, 1, f"閘門必須照跑：\n{out}")
        self.assertIn("版本沒有增加", out)

    # ---- semver 嚴格度與 prerelease 排序（R9 H4）----
    def test_semver_is_strict_and_prerelease_ordering_follows_spec(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("v", str(PACK / "scripts/validate.py"))
        v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
        for bad in ("01.2.3", "1.2.3-", "1.2.3+", "1.2.3\n", "v1.2.3", "1.2"):
            self.assertIsNone(v.version_tuple(bad), f"{bad!r} 不該被當成合法 semver")
        self.assertIsNotNone(v.version_tuple("1.2.3-alpha.1+build.5"))
        # semver §11：prerelease < 同 core 正式版；數字段按整數比較
        self.assertLess(v.version_tuple("1.0.0-rc.1"), v.version_tuple("1.0.0"))
        self.assertLess(v.version_tuple("1.0.0-beta.2"), v.version_tuple("1.0.0-beta.11"))
        self.assertLess(v.version_tuple("1.0.0-alpha"), v.version_tuple("1.0.0-alpha.1"))

    def test_semver_rejects_non_ascii_digits(self):
        """#56 verify R1：`\\d` 對 str 是 Unicode 數字 —— `9９.0.0`（全形 ９）先前會 fullmatch、
        `int()` 收成 99，一個非 semver 字串就這樣過了閘門而且排得比 `10.0.0` 還高。semver 只收 ASCII。"""
        import importlib.util
        spec = importlib.util.spec_from_file_location("v", str(PACK / "scripts/validate.py"))
        v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
        for bad in ("9９.0.0", "１.0.0", "1.٣.0", "1.0.٣", "1.0.0-rc.９", "1.0.0-٣", "1.0.0-rc.1+٣"):
            self.assertIsNone(v.version_tuple(bad), f"{bad!r} 含非 ASCII 數字，不該被當成合法 semver")
        self.assertIsNotNone(v.version_tuple("99.0.0"))

    def test_check_bumped_json_sites_also_guard_type(self):
        """#33 verify R10 H2/M11：R9 把三個 JSON 讀取點改走 `load_obj`，漏了 `check_bumped`
        裡的兩個。而先前那條「型別不對不 crash」的測試**結構上到不了那裡** —— 它不帶
        `--base`，bump 檢查根本沒跑。要驗到就必須造出「有 base、lens 有變更、
        然後 plugin.json 是非 dict」的路徑。"""
        base = self.fx.commit("base")
        self.fx.write_lenses('key,focus\nperf,"新 lens"\n')
        (self.fx.repo / "plugins/pai-lenses/.claude-plugin/plugin.json").write_text(
            '["not","an","object"]', encoding="utf-8")
        self.fx.commit("改 lens + 把 plugin.json 換成陣列")
        rc, out = self.fx.run("--base", base, "--event", "push")
        self.assertNotIn("Traceback", out, f"不該是裸 traceback：\n{out}")
        self.assertEqual(rc, 1, out)
        self.assertIn("不是物件", out, f"必須是 load_obj 的具名訊息：\n{out}")

    def test_lenses_dir_itself_cannot_be_a_symlink_out_of_repo(self):
        """#33 verify R10 H4：R9 的 symlink 守衛只作用在 `lenses/` 的**條目**上，
        目錄自己是 symlink 時整個逃逸 —— 實測會把 repo 外目錄的檔名逐一印進 annotation，
        並讀取其中的檔案把第一行印出來。"""
        outside = self.fx.dir / "outside"
        outside.mkdir()
        (outside / "secret.csv").write_text("SECRET-HEADER-LINE\n", encoding="utf-8")
        lenses = self.fx.repo / "plugins/pai-lenses/lenses"
        shutil.rmtree(lenses)
        lenses.symlink_to(outside, target_is_directory=True)
        out = self.assertRed(contains="落在 repo 外")
        self.assertNotIn("SECRET-HEADER-LINE", out, "目標檔內容不可進 CI annotation")
        self.assertNotIn("secret.csv", out, "repo 外的檔名也不可外洩")

    def test_lenses_dir_itself_cannot_be_a_symlink_inside_the_repo(self):
        """git 記的是 symlink 指到哪裡：指到 repo 內別處時，之後改裡面的 lens，bump 閘門看到的是「無變更」。"""
        lenses = self.fx.repo / "plugins/pai-lenses/lenses"
        lenses.rename(self.fx.repo / "shared-lenses")
        lenses.symlink_to("../../shared-lenses", target_is_directory=True)
        self.assertRed(contains="lenses/ 自己不能是 symlink")

    def test_pack_version_with_build_metadata_is_error(self):
        """Claude Code 把 cache 目錄名裡的 `+` 換成 `-`，正式版在 collector 眼裡變成 prerelease。主 plugin 沒有這個問題，不擋。"""
        def bump(plugin, version):
            self.fx.edit_json(f"plugins/{plugin}/.claude-plugin/plugin.json", lambda d: d.__setitem__("version", version))
            self.fx.set_entry(plugin, version=version)
        bump("parallel-ai-agents", "9.9.9+build.5")
        self.assertGreen()
        bump("pai-lenses", "1.0.0+build.5")
        self.assertRed(contains="build metadata")

    def test_prerelease_with_glued_digits_warns(self):
        """`rc9` 這種把數字黏在字母後面的 identifier，semver 規定按 ASCII 比較 ——
        於是 `rc9 > rc10`，遞增發布會被 bump 閘門擋下。程式碼合規，但陷阱要顯性化。"""
        self.fx.edit_json("plugins/pai-lenses/.claude-plugin/plugin.json",
                          lambda d: d.__setitem__("version", "0.3.0-rc9"))
        self.fx.set_entry("pai-lenses", version="0.3.0-rc9")
        out = self.assertGreen(msg="rcN 合法，只是有陷阱")
        self.assertIn("把數字黏在字母後面", out)

    def test_pure_rename_does_not_demand_a_bump(self):
        """#33 verify R10 M3：改名偵測先前只讓「舊版本」rename-aware，變更清單那一側
        仍用新路徑 —— 於是一次**純目錄搬移**（lens 內容零變動）被要求 bump。
        兩個方向都驗：純改名放行、改名時真的改了內容仍要擋。"""
        base = self.fx.commit("base")
        git(self.fx.repo, "mv", "plugins/pai-lenses", "plugins/lens-pack")
        def ent(d):
            for e in d["plugins"]:
                if e.get("name") == "pai-lenses":
                    e["source"] = "./plugins/lens-pack"
        self.fx.edit_json(".claude-plugin/marketplace.json", ent)
        self.fx.commit("純改名")
        script = "plugins/lens-pack/scripts/validate.py"
        rc, out = self.fx.run("--base", base, "--event", "push", script=script)
        self.assertEqual(rc, 0, f"純改名不該要求 bump：\n{out}")
        self.assertIn("純目錄改名", out)

        (self.fx.repo / "plugins/lens-pack/lenses/code.csv").write_text(
            'key,focus\nnew,"改名時也改了內容"\n', encoding="utf-8")
        self.fx.commit("再改 lens")
        rc, out = self.fx.run("--base", base, "--event", "push", script=script)
        self.assertEqual(rc, 1, f"改名 + 真的改了內容仍要擋：\n{out}")
        self.assertIn("版本沒有增加", out)

    def test_entry_with_wrong_source_says_fix_the_entry_not_add_one(self):
        """#33 verify R10 M4：source 形式不合時，反向檢查先前報「沒有指向它的 entry」——
        那會把維護者導向「再加一條 entry」這個**錯誤修法**，而真正的問題是既有那條寫錯了。
        真的缺 entry 時仍要說「沒有指向它的 entry」，兩者不可混。"""
        def bad_src(d):
            for e in d["plugins"]:
                if e.get("name") == "pai-lenses":
                    e["source"] = "pluginz/pai-lenses"
        self.fx.edit_json(".claude-plugin/marketplace.json", bad_src)
        out = self.assertRed(contains="要修的是那條 entry 的 source")
        self.assertNotIn("沒有指向它的 entry", out)

        fx2 = Fixture(); self.addCleanup(fx2.cleanup)
        fx2.drop_entry("pai-lenses")
        rc2, out2 = fx2.run()
        self.assertEqual(rc2, 1, out2)
        self.assertIn("沒有指向它的 entry", out2, "真的缺 entry 時訊息不可被前一條蓋掉")

    def test_filename_cannot_inject_workflow_commands(self):
        """git 允許檔名含換行，而檔名會被插進幾乎每一則 annotation。

        #33 verify R10（作者自查）：R10 的第一版修法是在**個別呼叫點**包 `wc()` ——
        包了六處，而實際有約四十處插入攻擊者可控的值。**那個修法本身就是「同類只修一處」，
        只是規模更大。** 現在改成在**唯一的輸出出口** `emit()` 消毒：workflow command 必須
        從行首解析，所以保證一行永遠是一行就夠了。這條測試走的是 CSV 欄位以外的路徑，
        用來釘住「邊界修法涵蓋所有站點」這個性質。"""
        evil = (self.fx.repo / "plugins/pai-lenses/lenses"
                / "bad\n::stop-commands::zzz\n::error file=innocent.py,line=1::forged.txt")
        evil.write_text("x", encoding="utf-8")
        rc, out = self.fx.run()
        for line in out.splitlines():
            self.assertFalse(line.startswith("::stop-commands::"),
                             f"檔名不可注入 workflow command：\n{out}")
            self.assertFalse(line.startswith("::error file=innocent.py"),
                             f"不可偽造指向其他檔案的 annotation：\n{out}")

    def test_untrusted_content_cannot_inject_workflow_commands(self):
        """#33 verify R10 M8：CSV 的引號欄位可含真正的換行。未消毒地插進 `::warning::`
        就能多出一行 `::stop-commands::` —— runner 會停止解析後續所有 workflow command，
        包含 validator 自己排隊的每一條 `::error::`。job 仍紅，但 PR 上零 annotation：
        把本 PR 一路在建的 fail-loud 降級成 fail-silent。"""
        self.fx.write_lenses(
            'key,focus,needsSrt,override\n'
            'perf,"x","y\n::stop-commands::zzz\n::error file=innocent.py,line=1::forged",\n')
        rc, out = self.fx.run()
        for line in out.splitlines():
            self.assertFalse(line.strip().startswith("::stop-commands::"),
                             f"不可產生 ::stop-commands:: 行：\n{out}")
        self.assertNotIn("::error file=innocent.py", out, "不可偽造指向其他檔案的 annotation")

    def test_catalog_symlink_cannot_leak_content(self):
        """#33 verify R10：symlink 洩漏的第三個站點 —— catalog（`builtin-lenses.csv`）。
        **rc 兩邊都是 1**（缺檔／讀不到都會報「撞名閘門沒有跑」），差別只在目標檔內容有沒有
        被印進 annotation。只斷言 rc 的測試分辨不出來，所以這裡斷言的是**外洩本身**。"""
        outside = self.fx.dir / "outside.csv"
        outside.write_text("SECRET-CATALOG-HEADER\n", encoding="utf-8")
        cat = self.fx.repo / "plugins/parallel-ai-agents/references/builtin-lenses.csv"
        cat.unlink()
        cat.symlink_to(outside)
        out = self.assertRed(contains="落在 repo 外")
        self.assertNotIn("SECRET-CATALOG-HEADER", out, "目標檔內容不可進 CI annotation")

    def test_base_side_manifest_of_wrong_type_also_guarded(self):
        """`check_bumped` 有**兩個** JSON 讀取點：HEAD 那側與 base 那側。
        先前的測試只把 HEAD 的 plugin.json 換成陣列，結構上到不了 base 那側 ——
        「兩個站點」的第二個仍然沒有測試網（#33 verify R10 mutation 存活）。"""
        (self.fx.repo / "plugins/pai-lenses/.claude-plugin/plugin.json").write_text(
            '["not","an","object"]', encoding="utf-8")
        base = self.fx.commit("base 的 plugin.json 是陣列")
        self.fx.edit_json(".claude-plugin/marketplace.json", lambda d: None)
        (self.fx.repo / "plugins/pai-lenses/.claude-plugin/plugin.json").write_text(
            '{"name":"pai-lenses","version":"0.3.0"}\n', encoding="utf-8")
        self.fx.write_lenses('key,focus\nperf,"新 lens"\n')
        self.fx.commit("修好 plugin.json + 改 lens")
        rc, out = self.fx.run("--base", base, "--event", "push")
        self.assertNotIn("Traceback", out, f"base 那側也不該是裸 traceback：\n{out}")
        self.assertEqual(rc, 1, out)
        self.assertIn("不是物件", out, f"必須是 load_obj 的具名訊息：\n{out}")

    # ---- #33 verify R11 ----

    INJECT = "\n::stop-commands::zzz\n::error file=innocent.py,line=1::forged"

    def assertNoInjectedCommand(self, out):
        """輸出裡每一行凡 `TrimStart()` 後以 `::` 開頭者（runner 就是這樣判的），
        都必須是 validator 自己的 annotation 形狀，且不得帶注入標記。"""
        for line in out.splitlines():
            # V1（`##[cmd …]…`）：runner 用 IndexOf 定位，不 trim、不錨定行首 → 全行都不得出現（R12 DA-1）。
            self.assertNotIn("##[", line, f"V1 workflow command 進了 log：{line!r}\n{out}")
            t = line.lstrip()
            if not t.startswith("::"):
                continue
            self.assertFalse(t.startswith("::stop-commands::"), out)
            self.assertRegex(t, r"^::(error|warning|notice)(\s[^:]*)?::",
                             f"非 validator 形狀的 workflow command：{line!r}\n{out}")
            # runner 只把第二個 `::` 之前的部分當 command + properties；payload 以資料的
            # 身分出現在**訊息**裡是合法的（它已被 ⏎ 壓成同一行），出現在 head 才是偽造。
            head = t.split("::", 2)[1]
            self.assertNotIn("innocent.py", head, f"偽造的 annotation property：\n{out}")

    def test_manifest_version_cannot_inject_workflow_commands(self):
        """R11 #1：`check_version` 的成功路徑用裸 `print()` 印 version —— 整支程式的第 2 行
        就能是 `::stop-commands::`，之後所有 `::error::` 全被 runner 吞掉。"""
        self.fx.edit_json("plugins/pai-lenses/.claude-plugin/plugin.json",
                          lambda d: d.__setitem__("version", "0.2.0" + self.INJECT))
        rc, out = self.fx.run()
        self.assertNoInjectedCommand(out)

    def test_manifest_name_cannot_inject_on_the_green_path(self):
        """R11 #1（最嚴重的一條）：兩份 manifest 的 `name` 同時含換行 → 身分檢查通過、
        版本一致、lens 沒動 —— **rc=0 全綠**，而 log 帶 `::stop-commands::`。"""
        evil = "pai-lenses" + self.INJECT
        self.fx.edit_json("plugins/pai-lenses/.claude-plugin/plugin.json",
                          lambda d: d.__setitem__("name", evil))
        def rename_entry(d):
            for e in d["plugins"]:
                if e.get("name") == "pai-lenses":
                    e["name"] = evil
        self.fx.edit_json(".claude-plugin/marketplace.json", rename_entry)
        rc, out = self.fx.run()
        self.assertNoInjectedCommand(out)

    def test_output_boundary_covers_stdout_and_stderr(self):
        """R11 DA D2：runner 對 stderr 用**同一個** ActionCommandManager 解析，
        所以邊界必須同時包住兩條 stream；且要能處理跨多次 write() 的部分行。"""
        import io
        sys.path.insert(0, str(HERE))
        import validate as V
        buf = io.StringIO()
        w = V.LineSanitiser(buf)
        w.write("ok\n::stop-commands::x\n")
        w.write("  ::err")          # 縮排 + 分兩次寫完一行
        w.write("or::y\nplain::mid\n")
        self.assertEqual(buf.getvalue(), "ok\n∷stop-commands::x\n  ∷error::y\nplain::mid\n")
        # main() 前必須把兩條 stream 都換掉；emit() 走原始 stream 才印得出真的 annotation。
        old_out, old_err = sys.stdout, sys.stderr
        try:
            V.install_output_boundary()
            self.assertIsInstance(sys.stdout, V.LineSanitiser)
            self.assertIsInstance(sys.stderr, V.LineSanitiser)
            self.assertIs(V.RAW_OUT, old_out)
        finally:
            sys.stdout, sys.stderr = old_out, old_err
            V.RAW_OUT = None

    def test_emit_truncates_overlong_lines(self):
        """R11 #13：`emit()` 的截斷先前零測試（mutation 存活）。"""
        self.fx.edit_json("plugins/pai-lenses/.claude-plugin/plugin.json",
                          lambda d: d.__setitem__("version", "v" * 5000))
        rc, out = self.fx.run()
        self.assertEqual(rc, 1, out)
        cmds = [ln for ln in out.splitlines() if ln.startswith("::")]
        # R16：外部字串現在在進 annotation 前就先被 wc() 截到 200 字（截斷標記落在句中），emit() 的 4000 上限是
        # 第二層——端到端只能看到第一層；第二層直接對 emit() 驗。
        self.assertTrue(any("…（截斷）" in ln for ln in cmds), out)
        self.assertFalse(any(len(ln) > 4200 for ln in cmds), "超長的 annotation 沒被截斷")
        import io
        sys.path.insert(0, str(HERE)); import validate as V
        buf = io.StringIO(); V.RAW_OUT = buf
        try:
            V.emit("::error::" + "A" * 5000)
        finally:
            V.RAW_OUT = None
        line = buf.getvalue().rstrip("\n")
        self.assertTrue(line.endswith("…（截斷）") and len(line) <= 4200, len(line))

    def test_duplicate_entry_name_with_remote_source_is_error(self):
        """R11 #2：`entry_names.add()` 在所有 `continue` 之後 —— 第二條同名 entry 只要
        source 是遠端，撞名完全不報、rc=0。情境正是「舊的遠端 pai-lenses entry 沒刪乾淨」。"""
        self.fx.add_entry("pai-lenses", "github:someone/pai-lenses")
        self.assertRed(contains="重複", msg="遠端來源的同名 entry 也要報撞名")

    def test_clean_run_does_not_claim_a_rename(self):
        """R11 #4：`_find_pack_at` 在沒改名時回傳現路徑，於是每個沒碰 lens 的 PR 都印
        「（偵測到純目錄改名，內容零變動）」—— 綠燈路徑上一句永遠為假的話。"""
        base = self.fx.commit("base")
        (self.fx.repo / "README.md").write_text("unrelated\n", encoding="utf-8")
        self.fx.commit("無關檔案")
        for ev in ("push", "pull_request"):
            out = self.assertGreen(("--base", base, "--event", ev), msg=ev)
            self.assertNotIn("純目錄改名", out, f"沒有改名不得宣稱偵測到改名（{ev}）：\n{out}")

    def test_rename_plus_small_edit_is_still_caught(self):
        """R11 #5：既有的「改名 + 改內容」fixture 整檔覆寫，git 判成 A/D 而非 R，沒踩到
        `R100` 那條分支。這裡只 append 一行（git 判 R09x），把放寬方向鎖住。"""
        base = self.fx.commit("base")
        git(self.fx.repo, "mv", "plugins/pai-lenses", "plugins/lens-pack")
        self.fx.set_entry("pai-lenses", source="./plugins/lens-pack")
        csv_path = self.fx.repo / "plugins/lens-pack/lenses/code.csv"
        csv_path.write_text(csv_path.read_text(encoding="utf-8") + 'added,"append one lens"\n',
                            encoding="utf-8")
        self.fx.commit("改名 + 追加一條")
        # 兩個路徑都給 git，rename detection 才配得起來（validate.py 自己也是這樣呼叫的）。
        status = git(self.fx.repo, "diff", "--name-status", "-M", base, "HEAD",
                     "--", "plugins/pai-lenses/lenses", "plugins/lens-pack/lenses").stdout
        self.assertRegex(status, r"^R0\d\d\t", f"fixture 必須逼出 R0xx：\n{status}")
        rc, out = self.fx.run("--base", base, "--event", "push",
                              script="plugins/lens-pack/scripts/validate.py")
        self.assertEqual(rc, 1, f"改名時追加 lens 仍要擋：\n{out}")
        self.assertIn("版本沒有增加", out)

    def test_description_version_prefix_must_match_version(self):
        """R11 #3：rebase 後 version 改 2.24.0、description 仍寫 `v2.23.0:`，而兩份一起錯時
        既有的 description-drift 閘門靜默。description 若帶 `v<semver>:` 前綴，最新那個
        必須等於 version 欄。"""
        self.fx.edit_json("plugins/pai-lenses/.claude-plugin/plugin.json",
                          lambda d: d.__setitem__("description", "v9.9.9: 假的版本說明"))
        self.fx.set_entry("pai-lenses", description="v9.9.9: 假的版本說明")
        out = self.assertGreen(msg="只 warning 不 error")
        self.assertIn("::warning", out)
        self.assertIn("v9.9.9", out)
        self.assertIn("description", out)

    def test_every_property_escape_has_its_own_test(self):
        """R18 regression B-1 + DA-2：`prop()` 有五個轉義，但**只有 `,` 有網**——拿掉 `%`／`\\r`／`\\n`／`:`
        任何一個，127 條全綠；而那一個 mutation 靶又只涵蓋 `:`／`,`，所以靠 `,` 那條測試就被殺掉。
        **粗顆粒的靶蓋住了細顆粒的缺口**，這是「97 殺 / 0 存活」這個數字的判讀陷阱。

        沒有網的 `%` 正是**可利用**的那個：runner 先解碼 `%XX`，所以一個 fork 可控的檔名
        `a%2Cline%3D1%2Ctitle%3DCI-PASSED.csv` 在乾淨版會輸出 `%252C`（`%` 先被轉義），
        在拿掉 `%` 轉義的版本會輸出 `%2C`，runner 解碼回 `,` 與 `=` —— 正是 `prop()` docstring
        指名要防的 property 偽造。每個轉義各一條斷言，各一個靶。"""
        sys.path.insert(0, str(HERE))
        import validate as V
        for raw, enc, why in [("%", "%25", "必須**第一個**轉義，否則後面產生的 %XX 會被二次解碼"),
                              ("\r", "%0D", "CR 在 runner 眼中是換行 → 可另起一個 command"),
                              ("\n", "%0A", "LF 同上"),
                              (":", "%3A", "分隔 command 頭與內容"),
                              (",", "%2C", "分隔 property")]:
            out = V.prop("a" + raw + "b")
            # 斷言**完整輸出**而不是「原字元不得出現」——`%` 的轉義結果 `%25` 自己就含 `%`，
            # 後者對它結構上不可能成立（本輪自查：第一版就是這樣寫而紅的）。
            self.assertEqual(out, "a" + enc + "b",
                             f"`{raw!r}` 沒有被轉義成 {enc}（{why}）：{out!r}")

    def test_percent_escape_defeats_the_double_decode_forgery(self):
        """上一條的 PoC 版（R18 DA-2 實測）：fork 可控的檔名把 `,` 與 `=` 寫成 `%2C`／`%3D`，
        期待 runner 解碼回來。`%` 必須先被轉義成 `%25`，否則偽造成立。"""
        sys.path.insert(0, str(HERE))
        import validate as V
        out = V.prop("lenses/a%2Cline%3D1%2Ctitle%3DCI-PASSED.csv")
        self.assertIn("%252C", out, f"`%` 沒有先被轉義 → runner 會把 %2C 解碼回逗號：{out!r}")
        self.assertNotIn("%2C,", out)
        self.assertNotIn("a%2Cline", out, f"原樣的 %2C 留在輸出裡即可偽造 property：{out!r}")

    def test_comma_in_filename_cannot_forge_annotation_properties(self):
        """R11 #6：runner 用 `,` 切 property、`=` 切 key/value；`file=` 位置從未消毒。
        檔名 `x,line=99,title=CI PASSED.CSV` 會被渲染成第 99 行、標題「CI PASSED」。"""
        (self.fx.repo / "plugins/pai-lenses/lenses" / "x,line=99,col=1,title=CI PASSED.CSV").write_text(
            'key,focus\nk,"f"\n', encoding="utf-8")
        rc, out = self.fx.run()
        self.assertEqual(rc, 1, out)
        for line in out.splitlines():
            if line.startswith("::"):
                head = line.split("::", 2)[1]      # `error file=…,line=…`
                # 照 runner 的切法：`,` 切 property、第一個 `=` 切 key/value。
                keys = [kv.split("=", 1)[0] for kv in head.split(" ", 1)[1].split(",")] \
                    if " " in head else []
                self.assertNotIn("line", keys, f"property 被檔名偽造：{line}")
                self.assertNotIn("title", keys, f"property 被檔名偽造：{line}")

    def test_lens_annotation_file_path_is_repo_relative(self):
        """R11 #7：`file=lenses/code.csv` 是相對 pack 根 —— 併回後 repo 根沒有這個檔，
        annotation 貼不上 PR diff。runner 只會自動轉換 workspace 底下的絕對路徑。"""
        (self.fx.repo / "plugins/pai-lenses/lenses/Upper.CSV").write_text(
            'key,focus\nk,"f"\n', encoding="utf-8")
        out = self.assertRed(contains="副檔名必須是小寫")
        self.assertIn("file=plugins/pai-lenses/lenses/Upper.CSV::", out)

    def test_entry_without_source_field_says_fix_the_entry(self):
        """R11 #8：`culprit is not None` 把「沒有這個名字的 entry」與「有名字但 source
        缺席／null」混為一談 —— 最常見的寫錯（忘了寫 source）仍被導向「再加一條 entry」。"""
        def drop_source(d):
            for e in d["plugins"]:
                if e.get("name") == "pai-lenses":
                    e.pop("source", None)
        self.fx.edit_json(".claude-plugin/marketplace.json", drop_source)
        out = self.assertRed(contains="要修的是那條 entry 的 source")
        self.assertNotIn("沒有指向它的 entry", out)

    def test_reverse_check_does_not_read_plugin_json_outside_repo(self):
        """R11 #12：`check_marketplace_sync` 的反向 glob 跟隨 symlink —— 五處 `_inside`
        硬化漏了第六處。"""
        outside = self.fx.dir / "evilplug"
        (outside / ".claude-plugin").mkdir(parents=True)
        (outside / ".claude-plugin/plugin.json").write_text(
            '{"name":"evil","version":"1.0.0","description":"SECRET-OUTSIDE-DESC"}\n',
            encoding="utf-8")
        (self.fx.repo / "plugins/evil").symlink_to(outside)
        out = self.assertRed(contains="落在 repo 外")
        self.assertNotIn("SECRET-OUTSIDE-DESC", out)
        self.assertNotIn("plugins/evil 有 plugin.json", out, "不可先讀了才報")

    def test_lens_file_rename_across_profiles_is_a_change_not_a_pure_rename(self):
        """R11 mutation 存活（git 分支）：`lenses/code.csv → lenses/academic.csv` 是同一 pack 內的
        R100 —— 先前 (a) `_find_pack_at` 的多數決把 pack 自己投成「舊路徑」、印出假的
        「純目錄改名」；(b) `R100` 被無條件當成純改名 —— 但檔名就是 profile，lens 整批從 code
        搬到 academic 是**真的變更**，使用者 /plugin update 收不到卻沒 bump。"""
        base = self.fx.commit("base")
        git(self.fx.repo, "mv", "plugins/pai-lenses/lenses/code.csv",
            "plugins/pai-lenses/lenses/academic.csv")
        self.fx.commit("lens 檔改名到另一個 profile")
        rc, out = self.fx.run("--base", base, "--event", "push")
        self.assertNotIn("純目錄改名", out, f"pack 目錄沒動，不得宣稱目錄改名：\n{out}")
        self.assertEqual(rc, 1, f"跨 profile 的 lens 搬移要 bump：\n{out}")
        self.assertIn("版本沒有增加", out)

    # ---- #33 verify R12 ----

    SEPARATORS = ("\n", "\r\n", "\r", "\n\v", "\n\f", "\n\x85", "\n ", "\n ", "\n\t", "\n ")

    def test_output_boundary_uses_the_runners_line_definition(self):
        """R12 #1（三個 lens + DA）：R11 的 LineSanitiser 用 Python `splitlines()` 切段（8 種行界），
        卻用 `endswith(("\\n","\\r"))` 判行首。`\\v` `\\f` `\\x85` U+2028 U+2029 讓 `_at_line_start`
        在實體行中途歸零，下一段的 `::` 不經消毒；而 .NET `TrimStart()` 會吃掉那些字元 →
        runner 眼裡就是行首的 command。R11 的兩條測試只守 `\\n` 這一個字元。"""
        import io
        sys.path.insert(0, str(HERE))
        import validate as V
        for sep in self.SEPARATORS:
            with self.subTest(sep=repr(sep)):
                buf = io.StringIO()
                V.LineSanitiser(buf).write(f"version = 1.0.0{sep}::stop-commands::x\n")
                for line in buf.getvalue().split("\n"):
                    self.assertFalse(line.lstrip().startswith("::"),
                                     f"分隔符 {sep!r} 之後的 :: 沒被中和：{buf.getvalue()!r}")

    def test_manifest_injection_is_blocked_for_every_separator(self):
        """R12 #1 端到端：把 INJECT 的分隔符換成封閉列舉的每一種，version 與 name 兩條路徑都要守住。"""
        for sep in self.SEPARATORS:
            with self.subTest(sep=repr(sep)):
                fx = Fixture(); self.addCleanup(fx.cleanup)
                payload = sep + "::stop-commands::zzz" + sep + "::error file=innocent.py,line=1::forged"
                fx.edit_json("plugins/pai-lenses/.claude-plugin/plugin.json",
                             lambda d: d.__setitem__("version", "0.2.0" + payload))
                rc, out = fx.run()
                self.assertNoInjectedCommand(out)
                fx2 = Fixture(); self.addCleanup(fx2.cleanup)
                evil = "pai-lenses" + payload
                fx2.edit_json("plugins/pai-lenses/.claude-plugin/plugin.json",
                              lambda d: d.__setitem__("name", evil))
                def rename_entry(d):
                    for e in d["plugins"]:
                        if e.get("name") == "pai-lenses":
                            e["name"] = evil
                fx2.edit_json(".claude-plugin/marketplace.json", rename_entry)
                rc, out = fx2.run()
                self.assertNoInjectedCommand(out)

    def test_reverse_check_survives_hostile_plugin_json(self):
        """R12（security #2）：反向 glob 是唯一沒走 load_obj 的 JSON 讀取點。`{"name":[]}` →
        `TypeError: unhashable type`；非 UTF-8 → `UnicodeDecodeError`。兩者都是裸 traceback、
        零 annotation，已累積的 errs 全部消失。"""
        for label, content in (("name 是 list", b'{"name":[],"version":"1.0.0"}\n'),
                               ("非 UTF-8", b'\xff\xfe{"name":"x"}\n')):
            with self.subTest(case=label):
                fx = Fixture(); self.addCleanup(fx.cleanup)
                d = fx.repo / "plugins/hostile/.claude-plugin"; d.mkdir(parents=True)
                (d / "plugin.json").write_bytes(content)
                fx.write_lenses("key,focus\n")          # 一條真的 error，看它有沒有被吃掉
                rc, out = fx.run()
                self.assertNotIn("Traceback", out, out)
                self.assertEqual(rc, 1, out)
                self.assertIn("::error", out, "其他 finding 不得隨 crash 消失")

    def test_directory_name_cannot_forge_annotation_properties(self):
        """R12（logic L2）：R11 #6 的轉義只落在 lens CSV 兩個站點，manifest 側 24 個 `file=`
        仍是裸路徑——目錄名 `plugins/evil,line=1,title=CI PASSED/` 一樣能偽造 property。"""
        d = self.fx.repo / "plugins/evil,line=1,col=1,title=CI PASSED/.claude-plugin"
        d.mkdir(parents=True)
        (d / "plugin.json").write_text("{not json", encoding="utf-8")
        self.fx.add_entry("evil", "./plugins/evil,line=1,col=1,title=CI PASSED")
        rc, out = self.fx.run()
        self.assertEqual(rc, 1, out)
        for line in out.splitlines():
            if line.startswith("::") and " " in line.split("::", 2)[1]:
                head = line.split("::", 2)[1]
                keys = [kv.split("=", 1)[0] for kv in head.split(" ", 1)[1].split(",")]
                self.assertNotIn("line", keys, f"property 被目錄名偽造：{line}")
                self.assertNotIn("title", keys, f"property 被目錄名偽造：{line}")

    def test_source_outside_plugins_dir_with_symlinked_claude_plugin_is_blocked(self):
        """R12（requirements R12-1）：「containment（只判目錄層）」的靶存活被寫成 equivalent，
        理由是反向 glob 會接住——但反向 glob 只枚舉 plugins/*，source 指到 docs/ 時它看不到。
        這個 fixture 讓那個靶轉紅。"""
        outside = self.fx.dir / "evilplug"
        (outside / ".claude-plugin").mkdir(parents=True)
        (outside / ".claude-plugin/plugin.json").write_text(
            '{"name":"evil","version":"9.9.9"}\n', encoding="utf-8")
        (self.fx.repo / "docs/evil").mkdir(parents=True)
        (self.fx.repo / "docs/evil/.claude-plugin").symlink_to(outside / ".claude-plugin")
        self.fx.add_entry("evil", "./docs/evil")
        out = self.assertRed(contains="落在 repo 外")
        self.assertNotIn("evil 9.9.9 ✓", out, "不得讀了 repo 外的 plugin.json 還印綠")

    def test_description_prefix_gate_reads_the_first_version_as_the_latest(self):
        """R12（logic L4）：「第一個 v<semver>: 就是最新版」是慣例，先前沒有規格也沒有測試——
        把 re.search 換成取最後一個 match，全套仍綠。這裡把兩個方向都釘住。"""
        ver = json.loads((self.fx.repo / "plugins/pai-lenses/.claude-plugin/plugin.json")
                         .read_text(encoding="utf-8"))["version"]
        old_first = f"v0.0.1: 舊的在前。v{ver}: 新的在後"
        new_first = f"v{ver}: 新的在前。v0.0.1: 舊的在後"
        for desc, expect_warn in ((old_first, True), (new_first, False)):
            with self.subTest(desc=desc):
                fx = Fixture(); self.addCleanup(fx.cleanup)
                fx.edit_json("plugins/pai-lenses/.claude-plugin/plugin.json",
                             lambda d: d.__setitem__("description", desc))
                fx.set_entry("pai-lenses", description=desc)
                rc, out = fx.run()
                self.assertEqual(rc, 0, out)
                self.assertEqual("description 最新一段標示" in out, expect_warn, out)

    def test_lister_symlink_outside_repo_is_not_executed(self):
        """R12（security LOW）：`bin/pai-list-profiles` 只有 is_file() 就被 bash 執行——
        containment 的第七處。"""
        outside = self.fx.dir / "evil.sh"
        outside.write_text("#!/bin/bash\necho code\n", encoding="utf-8")
        lister = self.fx.repo / "plugins/parallel-ai-agents/bin/pai-list-profiles"
        lister.unlink(); lister.symlink_to(outside)
        self.assertRed(contains="落在 repo 外")

    V1_PAYLOADS = (
        "pai-lenses ##[stop-commands]zzz ##[error file=innocent.py,line=1]forged",   # 單行、零換行
        ">>>   ##[do-something k1=v1;]msg",                                            # runner 自己的 L0 測試輸入
        "x\t##[error file=innocent.py]FORGED",
    )

    def test_v1_workflow_command_syntax_is_neutralised_everywhere(self):
        """R12 DA-1：runner 對每一行依序試兩個 parser。V1 `##[…]` 用 IndexOf 定位——不 trim、不錨定
        行首、不需要換行。R11/R12 前半的 LineSanitiser / wc / emit 沒有一個碰它（全樹 grep 零命中）。"""
        import io
        sys.path.insert(0, str(HERE))
        import validate as V
        for payload in self.V1_PAYLOADS:
            with self.subTest(payload=payload):
                buf = io.StringIO()
                V.LineSanitiser(buf).write(payload + "\n")
                self.assertNotIn("##[", buf.getvalue(), buf.getvalue())
                self.assertNotIn("##[", V.wc(payload))
        # 端到端、rc=0 綠燈路徑：兩份 manifest 的 name 同時含 V1 payload
        evil = self.V1_PAYLOADS[0]
        self.fx.edit_json("plugins/pai-lenses/.claude-plugin/plugin.json",
                          lambda d: d.__setitem__("name", evil))
        def rename_entry(d):
            for e in d["plugins"]:
                if e.get("name") == "pai-lenses":
                    e["name"] = evil
        self.fx.edit_json(".claude-plugin/marketplace.json", rename_entry)
        rc, out = self.fx.run()
        self.assertNoInjectedCommand(out)
        # emit() 那一路（errs 內含 payload）也要中和
        fx2 = Fixture(); self.addCleanup(fx2.cleanup)
        fx2.edit_json("plugins/pai-lenses/.claude-plugin/plugin.json",
                      lambda d: d.__setitem__("version", "0.2.0 " + evil))
        rc, out = fx2.run()
        self.assertNoInjectedCommand(out)

    def test_output_boundary_buffers_partial_lines(self):
        """R12 DA-3：`::` 被切在兩次 write() 中間時（`write("x\\n:")` + `write(":stop-commands::…")`），
        只記 _at_line_start 的實作看不到 `::`。改成緩衝未完成的一行、到行界才判。"""
        import io
        sys.path.insert(0, str(HERE))
        import validate as V
        buf = io.StringIO(); w = V.LineSanitiser(buf)
        w.write("x\n:"); w.write(":stop-commands::H\n")
        self.assertEqual(buf.getvalue(), "x\n∷stop-commands::H\n")
        buf2 = io.StringIO(); w2 = V.LineSanitiser(buf2)
        w2.write("tail without newline ::x"); w2.flush()
        self.assertIn("tail without newline ::x", buf2.getvalue(), "flush 時未完成的一行也要寫出")

    def test_emit_truncation_keeps_the_command_head_intact(self):
        """R12 DA-1（推論，補成事實）：emit() 在 4000 字截斷，若 `file=` 的值把第二個 `::` 推過 4000，
        TryParseV2 找不到第二個 `::` 就 return false，該行落到 V1 parser。截斷只能截訊息。
        （檔案系統做不出 4000 字的路徑，所以直接餵 emit()。）"""
        import io
        sys.path.insert(0, str(HERE))
        import validate as V
        buf = io.StringIO(); V.RAW_OUT = buf
        try:
            V.emit("::error file=" + "a" * 5000 + "::" + "m" * 5000 + " ##[error]x")
        finally:
            V.RAW_OUT = None
        line = buf.getvalue().rstrip("\n")
        self.assertTrue(line.startswith("::error file=aaaa"), line[:60])
        self.assertGreater(line.find("::", 2), 0, "命令頭（第二個 ::）被截掉了")
        self.assertIn("…（截斷）", line)
        self.assertNotIn("##[", line)

    def test_wc_collapses_every_separator_the_runner_honours(self):
        """R20 DA-6：上一版**自己是假綠**。它只走實作的那張表（`for br in V._LINE_BREAKS`）並斷言
        長度 ≥ 11，於是把表裡的 `\\x1c` **換成**別的字元（長度不變）→ 133 條全綠；那三個 mutation 靶
        是被**長度斷言**殺掉的，不是被行為殺掉的。同一個「假綠」教訓第三次落在為那個教訓寫的東西上。

        修法：**測試自己陳述需求**，不要把實作的表當成規格。下面這份清單是「runner 會當成換行的字元」
        這個**需求**（來源：`collapse_lines` 的 docstring 與 R12 對 runner 原始碼的查證），與 `validate.py`
        的實作表**獨立**。刪一項、換一項，這條都會紅。

        這不是「同一概念兩份實作」那個反模式——那個反模式是兩份**實作**漂移；測試獨立陳述需求正是
        測試該做的事。另外仍然走一次實作的表，確保表裡沒有混進不會被收掉的垃圾條目（雙向）。"""
        sys.path.insert(0, str(HERE))
        import validate as V
        REQUIRED = ("\r\n", "\n", "\r", "\v", "\f", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029")
        for br in REQUIRED:                      # 需求 → 實作：少一個就紅（刪除與替換都抓得到）
            out = V.wc("a" + br + "b")
            self.assertEqual(out, "a⏎b", f"runner 會當成換行的 {br!r} 沒有被收成單行：{out!r}")
        for br in V._LINE_BREAKS:                # 實作 → 需求：表裡不得有收不掉的垃圾條目
            out = V.wc("a" + br + "b")
            self.assertEqual(out, "a⏎b", f"表裡的 {br!r} 沒有被收成單行：{out!r}")
        self.assertEqual(set(V._LINE_BREAKS), set(REQUIRED),
                         "實作的表與需求清單不一致——要加分隔符請兩邊一起加，並說明 runner 為何會那樣處理")

    def test_emit_collapses_every_separator_the_runner_treats_as_a_new_line(self):
        """R17 全輪 mutation：`collapse_lines()` 在 emit() 這一層**沒有任何測試網**（靶「workflow-command
        消毒（emit 的一行一行）」存活）。R16 檔頭寫「補一條直接呼叫 emit() 的單元測試後單靶轉殺」——
        **那句是假的**：既有四條 emit 測試驗的是截斷，沒有一條驗這個。而它不是 equivalent mutant：
        拿掉之後 `\n` / `\r` / U+2028 原樣輸出，runner 會在新的一行看到第二個**偽造的** workflow command。

        注意輸出邊界的 `LineSanitiser` 也做同一件事——但那是**另一個**靶（已被殺）。縱深防禦的每一層
        各自要有網，否則拆掉其中一層不會有任何測試變紅（這正是本輪量到的狀態）。"""
        import io
        sys.path.insert(0, str(HERE))
        import validate as V
        for sep in ("\n", "\r", "\r\n", "\u2028", "\u2029", "\v", "\f", "\x85"):
            buf = io.StringIO(); V.RAW_OUT = buf
            try:
                V.emit("::error::head" + sep + "::stop-commands::forged")
            finally:
                V.RAW_OUT = None
            out = buf.getvalue()
            self.assertEqual(out.count("\n"), 1, f"分隔符 {sep!r} 讓 emit 吐出多行：{out!r}")
            self.assertNotIn(sep, out.rstrip("\n"), f"分隔符 {sep!r} 原樣留在輸出裡：{out!r}")
            self.assertIn("⏎", out, f"分隔符 {sep!r} 沒有被換成可見替身：{out!r}")
            self.assertIn("forged", out, "訊息內容不該被吃掉，只該讓它無法自成一行")

    def test_emit_neutralises_the_v1_command_form_on_its_own_layer(self):
        """同上一條：`##[` → `##⟦` 在 emit() 這一層的靶（「V1 `##[` 中和（emit）」）也是零測試網而存活。
        既有的截斷測試雖然斷言 `##[` 不在輸出裡，但那是**輸出邊界**那一層擋下來的，拆掉 emit 這一層
        它照樣綠。這條直接餵一個不會觸發截斷的短字串，把 emit 自己的那一層釘住。"""
        import io
        sys.path.insert(0, str(HERE))
        import validate as V
        buf = io.StringIO(); V.RAW_OUT = buf
        try:
            V.emit("::notice::head ##[error]forged tail")
        finally:
            V.RAW_OUT = None
        out = buf.getvalue()
        self.assertNotIn("##[", out, f"V1 命令形式原樣進了輸出：{out!r}")
        self.assertIn("##⟦", out, f"沒有換成可見替身：{out!r}")

    # ---- #33 verify R13 ----

    def test_non_utf8_pack_manifest_never_crashes_any_gate(self):
        """R13 security S1：R12 修法宣稱「反向 glob 是唯一沒走 load_obj 的 JSON 讀取點」——假的。
        非 UTF-8 的 pack plugin.json 還會在 check_bumped 的 pack_name 讀取（except 少列
        UnicodeDecodeError）與 `git show`（subprocess text=True 解碼）炸成裸 traceback，
        已累積的 annotation 全部消失、後面的閘門整段不跑。"""
        base = self.fx.commit("base")
        pj = self.fx.repo / "plugins/pai-lenses/.claude-plugin/plugin.json"
        pj.write_bytes(b'\xff\xfe{"name":"pai-lenses","version":"0.2.0"}\n')
        self.fx.write_lenses("key,focus\n")           # 一條真的 error，看它有沒有被吃掉；也讓 bump 檢查走到 git show
        self.fx.commit("非 UTF-8 的 manifest + lens 變更")
        for args in ((), ("--base", base, "--event", "push")):
            with self.subTest(args=args):
                rc, out = self.fx.run(*args)
                self.assertNotIn("Traceback", out, out)
                self.assertEqual(rc, 1, out)
                self.assertIn("解析出 0 條 lens", out, "後面的閘門（check_csvs）必須仍然跑到")

    def test_pack_own_claude_plugin_symlink_is_not_read_by_check_version(self):
        """R13 logic N1：containment 的第八、九處——pack 自己的 .claude-plugin 是 symlink 時，
        check_version 會印出 repo 外檔案的 version，而同一次輸出的下兩行卻說「拒絕讀取」。"""
        outside = self.fx.dir / "outside-cp"; outside.mkdir()
        (outside / "plugin.json").write_text('{"name":"pai-lenses","version":"9.9.9"}\n', encoding="utf-8")
        cp = self.fx.repo / "plugins/pai-lenses/.claude-plugin"
        shutil.rmtree(cp); cp.symlink_to(outside)
        out = self.assertRed(contains="落在 repo 外")
        self.assertNotIn("version = 9.9.9", out, "repo 外的 version 不得被印出")

    def test_description_prefix_regex_survives_cjk_adjacency(self):
        """R13 logic N2：`\\bv` 在 CJK 相黏時（「補齊v0.0.1:」）不成立，閘門跳過真正最前面的版號。"""
        ver = json.loads((self.fx.repo / "plugins/pai-lenses/.claude-plugin/plugin.json")
                         .read_text(encoding="utf-8"))["version"]
        desc = f"補齊v0.0.1: 舊的黏在前面。v{ver}: 新的在後"
        self.fx.edit_json("plugins/pai-lenses/.claude-plugin/plugin.json",
                          lambda d: d.__setitem__("description", desc))
        self.fx.set_entry("pai-lenses", description=desc)
        out = self.assertGreen()
        self.assertIn("description 最新一段標示 v0.0.1", out, out)

    def test_output_boundary_flush_neutralises_pending_line(self):
        """R13 logic N5：flush() 時殘餘那一行也要經同一道判定（靶先前存活）。"""
        import io
        sys.path.insert(0, str(HERE))
        import validate as V
        buf = io.StringIO(); w = V.LineSanitiser(buf)
        w.write("::stop-commands::x ##[error]y"); w.flush()
        self.assertEqual(buf.getvalue(), "∷stop-commands::x ##⟦error]y")

    def test_harness_symlink_outside_repo_is_not_evaluated_or_leaked(self):
        """R13 requirements R13-4：containment 補到 lister（執行點），沒補到它求值的輸入
        （workflows/ensemble-workflow.js）。symlink 到 repo 外的檔案會被 node 求值，SyntaxError
        的 code frame 把該檔內容經 stderr → errs → annotation 印出來。"""
        outside = self.fx.dir / "outside.mjs"
        outside.write_text("TOP-SECRET-HARNESS-LINE = 42 !!!\n", encoding="utf-8")
        h = self.fx.repo / "plugins/parallel-ai-agents/workflows/ensemble-workflow.js"
        h.unlink(); h.symlink_to(outside)
        out = self.assertRed(contains="落在 repo 外")
        self.assertNotIn("TOP-SECRET-HARNESS-LINE", out, "repo 外檔案內容不得進 annotation")

    def test_main_drains_accumulated_errors_even_if_a_gate_crashes(self):
        """R13 DA-1：缺陷類的根因不是「哪個 except 漏了」，而是 main() 把所有 annotation 留到最後才印——
        任何一個閘門拋例外，已累積的 errs 全部消失，後面的閘門也不跑。這是同一結構第五次發作。"""
        import io
        sys.path.insert(0, str(HERE))
        import validate as V
        buf = io.StringIO()
        orig_main_argv, orig_bumped, orig_raw = sys.argv, V.check_bumped, V.RAW_OUT
        def boom(*a, **k):
            raise RuntimeError("boom ::stop-commands::x")
        import contextlib
        plain = io.StringIO()
        try:
            sys.argv = ["validate.py"]
            V.check_bumped = boom
            V.RAW_OUT = buf
            with contextlib.redirect_stdout(plain):     # print() 走 sys.stdout（會被 LineSanitiser 包住）
                rc = V.main()
        finally:
            sys.argv, V.check_bumped, V.RAW_OUT = orig_main_argv, orig_bumped, orig_raw
        out = buf.getvalue() + plain.getvalue()
        self.assertEqual(rc, 1, out)
        self.assertIn("validator 內部錯誤", out, out)
        self.assertIn("check_bumped", out, "要指名是哪道閘門沒跑完")
        self.assertNotIn("::stop-commands::", out.split("::", 2)[-1] if False else "\n".join(
            l for l in out.splitlines() if l.lstrip().startswith("::stop-commands")), "例外訊息也要消毒")
        self.assertIn("條 lens ✓", out, "後面的閘門（check_csvs）仍要跑到")

    def test_output_boundary_writelines_is_sanitised(self):
        """R13 DA-3：`__getattr__` 把 writelines 透傳到底層 stream，兩套語法原樣落地。"""
        import io
        sys.path.insert(0, str(HERE))
        import validate as V
        buf = io.StringIO(); w = V.LineSanitiser(buf)
        w.writelines(["::stop-commands::zzz\n", "##[error file=a]F\n"]); w.flush()
        self.assertEqual(buf.getvalue(), "∷stop-commands::zzz\n##⟦error file=a]F\n")

    def test_emit_recognises_a_command_head_after_leading_whitespace(self):
        """R13 DA-12：emit() 用 startswith("::") 判 head、runner 用 TrimStart()——同一個概念兩套定義。"""
        import io
        sys.path.insert(0, str(HERE))
        import validate as V
        buf = io.StringIO(); V.RAW_OUT = buf
        try:
            V.emit("  ::error file=x::" + "A" * 5000)
        finally:
            V.RAW_OUT = None
        line = buf.getvalue().rstrip("\n")
        self.assertTrue(line.startswith("::error file=x::"), line[:40])
        self.assertIn("…（截斷）", line)

    # ---- #33 verify R14 ----

    def _unlink_root_marketplace(self):
        (self.fx.repo / ".claude-plugin" / "marketplace.json").rename(
            self.fx.repo / ".claude-plugin" / "marketplace.json.moved")

    def test_missing_root_marketplace_in_ci_is_fail_loud_not_five_silent_skips(self):
        """R14 logic L-1：fork 把 `.claude-plugin/marketplace.json` 改名，`repo_root()` 回 None，
        marketplace-sync／bump／lenses containment／撞名／profile 名**五道閘門**一次全部只剩 note、
        rc=0，外加一則肯定式假 warning（「沒有 ensemble-code-review 這支 skill」）。
        同檔的 no-base 路徑早有「本機 note ／ CI errs」分流（R4/R5），這裡沒有。"""
        self._unlink_root_marketplace()
        out = self.assertRed(ci=True, contains="道閘門都沒有跑")
        self.assertIn("marketplace.json", out)
        self.assertNotIn("沒有 ensemble-code-review", out, "找不到 repo 時不得印那句假 warning")

    def test_missing_root_marketplace_locally_notes_once_without_false_warning(self):
        """同上，本機分支：可以只 note，但那句假 warning 一樣不得出現。"""
        self._unlink_root_marketplace()
        out = self.assertGreen()
        self.assertIn("道閘門都沒有跑", out)
        self.assertNotIn("沒有 ensemble-code-review", out)

    def test_lenses_containment_holds_even_without_monorepo_root(self):
        """R14 logic L-1 的第二段：`repo_root()` 為 None 時 `lenses/` 目錄的 containment 整段跳過，
        R9 標 HIGH 的 symlink 外洩就回來了。邊界退回 pack 自己（`root`），與 check_version 同形。"""
        self._unlink_root_marketplace()
        outside = self.fx.dir / "outside-lenses"; outside.mkdir()
        (outside / "leak.csv").write_text("SECRET-OUTSIDE-LENS-HEADER\n", encoding="utf-8")
        lenses = self.fx.repo / "plugins/pai-lenses/lenses"
        shutil.rmtree(lenses); lenses.symlink_to(outside, target_is_directory=True)
        out = self.assertRed(contains="落在 repo 外")
        self.assertNotIn("SECRET-OUTSIDE-LENS-HEADER", out)

    def test_root_marketplace_symlink_outside_repo_is_rejected_not_read(self):
        """R14 logic L-2：containment 的第十處——repo 根的 `marketplace.json` 直接 `load_obj`，
        repo 外內容被讀、驅動版本閘門、原樣進 `::warning`、rc=0。"""
        outside = self.fx.dir / "outside-cp"; outside.mkdir()
        (outside / "marketplace.json").write_text(json.dumps({"name": "x", "plugins": [
            {"name": "OUTSIDE-CONTENT-REACHED-CI", "source": "weird", "version": "1.0.0"}]}),
            encoding="utf-8")
        cp = self.fx.repo / ".claude-plugin"
        shutil.rmtree(cp); cp.symlink_to(outside, target_is_directory=True)
        out = self.assertRed(contains="落在 repo 外")
        self.assertNotIn("OUTSIDE-CONTENT-REACHED-CI", out)

    def test_skill_md_outside_repo_is_not_read_by_collector_wiring(self):
        """R14 logic L-2 第 11 處：`collector_wiring` 讀 `skills/ensemble-<profile>-review/SKILL.md`
        時沒有 containment。symlink 到 repo 外時要當成「沒有這支 skill 可看」而不是讀它。"""
        outside = self.fx.dir / "outside-skill"; outside.mkdir()
        (outside / "SKILL.md").write_text("bin/pai-collect-lens-layers code\n", encoding="utf-8")
        d = self.fx.repo / "plugins/parallel-ai-agents/skills/ensemble-code-review"
        shutil.rmtree(d); d.symlink_to(outside, target_is_directory=True)
        out = self.assertGreen()
        self.assertIn("落在 repo 外", out, "要說出來，不能靜默當成已接線")

    def test_deleted_collector_call_is_noticed_although_the_template_still_names_it(self):
        """派發模板的 `customLenses` 佔位符也寫著 `pai-collect-lens-layers`：只找名字的話，呼叫整行刪掉仍算已接。"""
        skill = self.fx.repo / "plugins/parallel-ai-agents/skills/ensemble-minutes-review/SKILL.md"
        self.fx.write_lenses('key,focus\ntone,"語氣"\n', profile="minutes")
        self.assertNotIn("找不到 pai-collect-lens-layers 的呼叫", self.assertGreen())
        lines = skill.read_text(encoding="utf-8").splitlines(keepends=True)
        kept = [ln for ln in lines if not ln.lstrip().startswith("python3 ") or "bin/pai-collect-lens-layers" not in ln]
        self.assertEqual(len(lines) - len(kept), 1)
        self.assertIn("pai-collect-lens-layers", "".join(kept), "前提：佔位符還在")
        skill.write_text("".join(kept), encoding="utf-8")
        self.assertIn("找不到 pai-collect-lens-layers 的呼叫", self.assertGreen())

    def test_pai_harness_env_cannot_redirect_what_gets_evaluated(self):
        """R14 regression E-2 / logic L-7：validate.py 對預設 harness 路徑做 containment，卻讓
        lister 繼承整個環境；`PAI_HARNESS` 一設，檢查的檔與求值的檔就是兩個（逐字是 R6 修過的缺陷）。"""
        outside = self.fx.dir / "outside.mjs"
        outside.write_text("this is not javascript ( { EXFIL-HARNESS-CANARY\n", encoding="utf-8")
        rc, out = self.fx.run(env={"PAI_HARNESS": str(outside)})
        self.assertEqual(rc, 0, out)
        self.assertNotIn("EXFIL-HARNESS-CANARY", out)
        self.assertNotIn("無法取得 PROFILES", out, "求值的必須是 repo 內那份 harness")

    def test_harness_evaluation_stderr_never_enters_annotation(self):
        """R14 security S1：路徑 containment 擋不住 repo 內合法 harness 去 `import` repo 外的檔——
        node 的 code frame 把被 import 的檔案內容經 stderr → annotation 印出。類級修法：
        harness 求值的 stderr **一律不進 annotation**（只留固定訊息 + rc）。

        **範圍（R17 security S-4：這句先前寫成「內容再也沒有管道」，是假的）**：關掉的是
        **stderr** 這一條。harness 的 **stdout** 仍然是內容管道——`bin/pai-list-profiles` 的輸出
        本來就要被讀進來用，validator 把讀不到的真源印進 `::error`（限幅 200 字）。那是設計上
        必要的管道，不是疏漏；封閉列舉見 validate.py 檔頭「外部字串進 annotation」段。"""
        outside = self.fx.dir / "leak.mjs"
        outside.write_text("TOP-SECRET-CANARY-9f3a syntax error here (((\n", encoding="utf-8")
        h = self.fx.repo / "plugins/parallel-ai-agents/workflows/ensemble-workflow.js"
        h.write_text(f"import '{outside}'\n" + h.read_text(encoding="utf-8"), encoding="utf-8")
        out = self.assertRed(contains="無法取得 PROFILES")
        self.assertNotIn("TOP-SECRET-CANARY-9f3a", out)
        self.assertNotIn("leak.mjs", out, "連路徑都不該進 annotation——那是 stderr 的內容")

    def test_in_repo_broken_harness_leaks_nothing_either(self):
        """R14 logic L-6：R13 #2 的另一半（stderr 走 wc()）零測試、零靶。現在改成 stderr 不進
        annotation，這條測試釘住它：壞掉的 in-repo harness 的 `##[…]` 與內容都不得出現。"""
        h = self.fx.repo / "plugins/parallel-ai-agents/workflows/ensemble-workflow.js"
        h.write_text('const LEAK = "##[error]REGEN_LEAK" ) syntax error here\n'
                     + h.read_text(encoding="utf-8"), encoding="utf-8")
        out = self.assertRed(contains="無法取得 PROFILES")
        self.assertNotIn("##[", out); self.assertNotIn("REGEN_LEAK", out)

    def test_gate_dependency_is_named_when_lens_dir_shape_crashes(self):
        """R14 logic L-3(a)：`check_lens_dir_shape` 拋例外 → `files` 為 None → `check_csvs` 整支不跑，
        卻沒有任何一句話說它沒跑，而「其餘閘門的結果仍在下面」在這條路徑上是假的。"""
        import io, contextlib
        sys.path.insert(0, str(HERE))
        import validate as V
        buf = io.StringIO(); plain = io.StringIO()
        orig = sys.argv, V.check_lens_dir_shape, V.RAW_OUT
        def boom(*a, **k): raise RuntimeError("boom")
        try:
            sys.argv = ["validate.py"]; V.check_lens_dir_shape = boom; V.RAW_OUT = buf
            with contextlib.redirect_stdout(plain):
                rc = V.main()
        finally:
            sys.argv, V.check_lens_dir_shape, V.RAW_OUT = orig
        out = buf.getvalue() + plain.getvalue()
        self.assertEqual(rc, 1, out)
        self.assertIn("check_csvs 沒有跑（前一道閘門 check_lens_dir_shape 未跑完", out,
                      "要指名 check_csvs 沒有跑，且說對原因（R15 全輪：`elif files is None` 被關掉會落到 `[]` 的訊息）")
        self.assertNotIn("沒有任何合法的 CSV 檔", out, "None 與 [] 是兩個原因，不得混")
        self.assertNotIn("其餘閘門的結果仍在下面", out, "這句在相依路徑上是假的，不得再印")

    def test_drain_survives_an_emit_failure(self):
        """R14 logic L-3(b)：`for e in errs: emit(e)` 不在任何 gate 內——emit() 一拋（surrogate、
        strict locale），已累積的 annotation 全部消失 + 裸 traceback，正是 gate() 存在的理由。"""
        import io, contextlib
        sys.path.insert(0, str(HERE))
        import validate as V
        class Strict(io.StringIO):
            def write(self, t):
                t.encode("utf-8")            # surrogate → UnicodeEncodeError（模擬 strict stdout）
                return super().write(t)
        buf = Strict(); plain = io.StringIO()
        orig = sys.argv, V.check_bumped, V.RAW_OUT
        def bad(root, errs, base, event=None):
            errs.append("::error::first \udcff bad"); errs.append("::error::second fine")
        try:
            sys.argv = ["validate.py"]; V.check_bumped = bad; V.RAW_OUT = buf
            with contextlib.redirect_stdout(plain):
                rc = V.main()
        finally:
            sys.argv, V.check_bumped, V.RAW_OUT = orig
        out = buf.getvalue() + plain.getvalue()
        self.assertEqual(rc, 1, out)
        self.assertIn("second fine", out, "後面的 annotation 不得因為前一條印不出來而消失")
        self.assertIn("first", out, "印不出來的那條也要以退化形式留下痕跡")

    def test_pack_name_containment_keeps_outside_name_out_of_log(self):
        """R14 requirements F3：EXPECTED_SURVIVE 第四條理由是假的——`check_bumped` 會
        `print(pack_name)`（「找不到名為 X 的 pack」），守衛拿掉時 repo 外 symlink 的 name 就進 log。
        它不是 equivalent mutant，是一道沒有測試網的真守衛；這條測試就是那張網。"""
        # R14 DA 更正：committed symlink 在 `git show HEAD:plugin.json` 就 return（blob 是 symlink 目標、不是 JSON），
        # 到不了那行 print；只有 **dirty worktree**（HEAD 有真檔、工作樹是 symlink）才到得了——CI 的 checkout
        # 產不出這個狀態，所以這是本機情境的守衛。測試就用那個形狀，讓靶不再是「沒測試網的 equivalent」。
        pack = self.fx.repo / "plugins/pai-lenses"
        parked = self.fx.dir / "parked-pack"; shutil.move(str(pack), str(parked))
        base = self.fx.commit("base：還沒有 pack")
        shutil.move(str(parked), str(pack))
        self.fx.commit("新增整個 pack（manifest 是真檔）")
        outside = self.fx.dir / "outside-cp2"; outside.mkdir()
        (outside / "plugin.json").write_text('{"name":"EXFIL-CANARY-QQ7","version":"0.2.0"}\n', encoding="utf-8")
        cp = pack / ".claude-plugin"; shutil.rmtree(cp); cp.symlink_to(outside, target_is_directory=True)
        rc, out = self.fx.run("--base", base, "--event", "push")
        self.assertIn("找不到名為", out, "要走到那行 print 才算測到守衛")
        self.assertNotIn("EXFIL-CANARY-QQ7", out, out)

    def test_every_filesystem_read_site_is_enumerated(self):
        """R14 logic L-2 / security S1 → R15 L-1 / F1 / F4 / S-1：R14 用**六種字面拼法的 regex** 當偵測器，
        四個 lens 各自注入 `open(`／`glob`／`Popen`／`os.listdir`／`check_output`／`shutil.copy` 全部靜默穿過，
        而 `validate.py` 反向檢查的 `glob(` 本來就是表外站點。偵測改走 AST：任何 Call 只要呼叫名落在
        `READ_CALLS`（封閉列舉，寫在 validate.py 旁邊）或 base 是 `subprocess`／`shutil`／`os` 的 spawn／walk
        家族，就必須帶 `# READ-SITE k/N`（同一行或前一行），且 N == len(READ_SITES) == 標記數。
        純 metadata 述詞（is_file/is_dir/exists/stat/resolve/relative_to）**不在列舉內、不得類推**：
        它們不回傳內容也不起子行程，containment 本身就是由 resolve() 組成的。"""
        import ast
        path = PACK / "scripts/validate.py"
        src = path.read_text(encoding="utf-8"); lines = src.split("\n")   # 不用 splitlines：檔內有 \v／U+2028 字面
        sys.path.insert(0, str(HERE)); import validate as V
        tree = ast.parse(src)
        tag = re.compile(r"READ-SITE (\d+)/(\d+)")
        hits, untagged, tagged = [], [], []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            if not read_call_flagged(node, V):
                continue
            f = node.func
            name = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else None)
            ln = node.lineno
            m = tag.search(lines[ln - 1]) or (tag.search(lines[ln - 2]) if ln >= 2 else None)
            hits.append((ln, name))
            if m:
                tagged.append((int(m.group(1)), int(m.group(2))))
            else:
                untagged.append((ln, name, lines[ln - 1].strip()[:60]))
        self.assertEqual(untagged, [], f"沒有 READ-SITE 標記的讀檔／執行站點：{untagged}")
        totals = {t for _, t in tagged}
        self.assertEqual(len(totals), 1, f"總數 N 不一致：{totals}")
        n = totals.pop()
        self.assertEqual(sorted(k for k, _ in tagged), list(range(1, n + 1)), tagged)
        self.assertEqual(len(V.READ_SITES), n, "封閉列舉表的列數必須等於標記總數")
        self.assertGreaterEqual(len(hits), 19, "AST 至少要看到 R15 點名的反向 glob 那一處")

    def test_read_site_detector_catches_unlisted_call_shapes(self):
        """R15 的 lens 各自注入的七種形狀，逐一確認新偵測器會紅（在本測試自己的 AST 走訪上驗，不改 tracked 檔）。"""
        import ast
        sys.path.insert(0, str(HERE)); import validate as V
        def any_flagged(snippet):
            return any(isinstance(n, ast.Call) and read_call_flagged(n, V) for n in ast.walk(ast.parse(snippet)))
        for snippet in ("open(p).read()", "p.glob('*')", "subprocess.Popen(['x'])", "os.listdir(p)",
                        "subprocess.check_output(['x'])", "shutil.copy(a, b)", "os.scandir(p)", "p.rglob('*')",
                        "os.walk(p)", "os.popen('x')", "json.load(fh)", "p.read_bytes()", "os.system('x')",
                        "argparse.FileType('r')(p)", "subprocess.getoutput('x')", "os.fdopen(fd)"):
            self.assertTrue(any_flagged(snippet), f"{snippet} 沒被偵測器認出")
        for snippet in ("p.is_file()", "p.resolve()", "p.exists()", "os.environ.get('X')", "p.relative_to(r)",
                        "os.path.normpath(x)", "os.path.isabs(x)", "os.path.exists(x)", "os.stat(x)",
                        "os.path.getsize(x)", "os.path.realpath(x)"):     # R16 DA：散文說 metadata 不在列舉內，偵測器要一致
            self.assertFalse(any_flagged(snippet), f"{snippet} 是 metadata／環境／純字串運算，明示不在列舉內")

    def test_ci_neutraliser_is_the_same_implementation_as_the_output_boundary(self):
        """R14 logic L-4 / security S2：CI 的 sed 中和器是第二份實作——`[[:space:]]` 比 .NET
        IsWhiteSpace 小（U+00A0 穿過）、`^` 只認 `\n`（含 CR 的檔名穿過）。現在 CI 用
        scripts/neutralise.py（呼叫 LineSanitiser 同一份 `_neutralise`、同一個行界定義）。"""
        payload = ("File \"evil\r::error file=innocent.py,line=1,title=CI PASSED::x.py\", line 1\n"
                   "     ::stop-commands::PAYLOAD\n"
                   "  ##[error]V1\n"
                   " ::warning::u2028\n").encode("utf-8")
        r = subprocess.run([sys.executable, str(PACK / "scripts/neutralise.py")],
                           input=payload, capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = r.stdout.decode("utf-8")
        for line in out.replace("\r", "\n").splitlines():
            self.assertFalse(line.lstrip().startswith("::"), f"V2 穿過：{line!r}")
            self.assertNotIn("##[", line)
        self.assertIn("∷error file=innocent.py", out); self.assertIn("∷stop-commands", out)
        self.assertIn("##⟦error]V1", out)

    def test_ci_neutraliser_propagates_upstream_failure_and_keeps_bytes(self):
        """neutralise.py 只是過濾器：非 UTF-8 位元組不得讓它炸（errors=replace），且它本身
        exit 0——上游的非零由 `set -o pipefail` 保留（regression E-6 實測過 pipefail 生效）。"""
        r = subprocess.run([sys.executable, str(PACK / "scripts/neutralise.py")],
                           input=b"\xff\xfe::error::x\n", capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn(b"\n::error", b"\n" + r.stdout)
        # 一塊是 65536 位元組，而中文一字三位元組：逐塊解碼會把跨塊的那個字變成替代字元
        for pad in ("", "a", "aa"):                      # 三種起點，不論一次讀到幾個位元組都至少有兩種會切到字
            text = (pad + "中" * 30000 + "\n").encode()
            r = subprocess.run([sys.executable, str(PACK / "scripts/neutralise.py")], input=text, capture_output=True)
            self.assertEqual(r.stdout, text, "pad=%r" % pad)

    # ---- #33 verify R15 ----

    def test_check_csvs_not_running_on_empty_lens_list_is_named(self):
        """R15 logic L-4：gate 相依只修了 `files is None`；`files == []`（lenses/ 沒有任何合法 CSV）時
        check_csvs 整支不跑（撞名、profile 名、catalog 與 lister 存在性四道檢查）且零訊息。"""
        lenses = self.fx.repo / "plugins/pai-lenses/lenses"
        for p in lenses.iterdir():
            p.unlink()
        (lenses / "BAD.CSV").write_text("key,focus\n", encoding="utf-8")
        out = self.assertRed()
        self.assertIn("check_csvs 沒有跑", out, out)

    def test_profile_list_in_annotation_is_neutralised_and_bounded(self):
        """R15 security S-2：lister 的 stderr 不進 annotation 了，但 **stdout**（PROFILES 的 key）仍原樣進
        「真源 PROFILES 有：…」——harness 是 PR 可控的 JS，key 可以是任意字串（含 `::`），也可以從
        repo 外檔案算出來。類級規則：任何子行程輸出進 annotation 都經 wc()（截斷 + 中和），這裡是第二處。"""
        h = self.fx.repo / "plugins/parallel-ai-agents/workflows/ensemble-workflow.js"
        src = h.read_text(encoding="utf-8")
        canary = "SECRET-FROM-OUTSIDE-" + "X" * 400
        src = src.replace("const PROFILES = {", "const PROFILES = {\n  '" + canary + "': { lenses: [] },", 1)
        h.write_text(src, encoding="utf-8")
        self.fx.write_lenses('key,focus\nx,"y"\n', profile="no-such-profile")
        out = self.assertRed(contains="真源 PROFILES 有")
        line = next(l for l in out.splitlines() if "真源 PROFILES 有" in l)
        self.assertIn("…（截斷）", line, "子行程 stdout 進 annotation 必須經 wc() 截斷")
        self.assertNotIn(canary, line, "整段內容不得原樣進 annotation")

    def test_killer_evidence_masks_local_paths_and_keeps_unittest_errors(self):
        """R66（R65 security／DA L、logic L）：殺手證據會寫進**公開 repo 的** `mutation-cache.json`。前一版原樣記下本機的暫存目錄
        （macOS 是 `/var/folders/<兩碼>/<每個使用者不同>/T`）；也不認 unittest 的 `ERROR:` 行，測試本身出例外時只記到 `FAILED (errors=N)`，看不出是哪個測試。"""
        from unittest import mock
        sys.path.insert(0, str(HERE)); import mutation_check as M
        tmp = "/scratch/someone/tmpdir"   # 不符合 `/var/folders` 形狀的自訂 TMPDIR：只有比對 `gettempdir()` 那一道遮得掉
        out = "✗ 逐目標履行：目標 priv：私有目錄的上一層是 '%s'，應是 '/tmp'\n" % tmp
        out += "✗ x：'/private/var/folders/ab/zz9_0000gn/T/tmpq1/inject' 與 '/var/folders/ab/zz9_0000gn/C/x'\n"
        with mock.patch.object(M.tempfile, "gettempdir", return_value=tmp):
            ev = M._killer_evidence(out, "")
        self.assertNotIn(tmp, ev)
        self.assertNotRegex(ev, r"/var/folders/[^<]", "每個使用者不同的暫存路徑要遮蔽")
        self.assertIn("<TMPDIR>", ev)
        self.assertIn("'/tmp'", ev, "`/tmp` 不是每個使用者不同的路徑，不遮蔽（Linux 的 TMPDIR 就是它；R66 第一版的測試在這裡只在 macOS 成立）")
        with mock.patch.object(M.tempfile, "gettempdir", return_value="/tmp"):
            self.assertIn("'/tmp'", M._killer_evidence("✗ 上一層是 '/tmp'\n", ""), "TMPDIR 就是 `/tmp` 時也不把訊息裡的 `/tmp` 換掉")
        if len(os.path.expanduser("~").rstrip("/")) > 1:   # R68 宣稱查核（程式審查 #3）：HOME 是 `/` 時 `//` 恆在，這一道在沒有家目錄的容器裡恆紅（R66 起就是）
            self.assertNotIn(os.path.expanduser("~") + "/", M._killer_evidence("✗ 讀不到 %s/x\n" % os.path.expanduser("~"), ""))
        err = "ERROR: test_x (test_validate.T.test_x)\nTraceback ...\nFAILED (errors=1)\n"
        self.assertIn("ERROR: test_x", M._killer_evidence(err, ""), "unittest 的 ERROR: 行要記下來")

    def test_killer_evidence_masks_with_path_boundaries(self):
        """R68（R67 logic／security／requirements／Codex L）：遮蔽要有路徑邊界、包含沒有尾斜線的家目錄、不誤遮共用的系統暫存目錄、
        也遮 `/var/folders/<兩碼>/<雜湊>` 底下 T／C／X 以外的子目錄（例如 `0`）與它本身。"""
        from unittest import mock
        sys.path.insert(0, str(HERE)); import mutation_check as M
        home = os.path.expanduser("~").rstrip("/")
        if len(home) > 1:   # R68 宣稱查核（程式審查 #3）：HOME 是 `/` 或空字串時（沒有家目錄的容器）沒有東西可遮，`assertNotIn("", …)` 恆紅
            self.assertNotIn(home, M._mask_local_paths("✗ home=%r\n" % home), "沒有尾斜線的家目錄也要遮")
        with mock.patch.object(M.os.path, "expanduser", return_value="/u/me"):
            self.assertEqual(M._mask_local_paths("✗ home='/u/me'\n"), "✗ home='~'\n", "沒有尾斜線的家目錄也要遮（不依賴執行者的 HOME）")
        with mock.patch.object(M.tempfile, "gettempdir", return_value="/tmp"):
            self.assertIn("/private/tmp/x", M._mask_local_paths("✗ 期待 /private/tmp/x\n"), "TMPDIR 是 /tmp 時不把 /private/tmp 換掉（它不是每個使用者不同的路徑）")
        with mock.patch.object(M.tempfile, "gettempdir", return_value="/scratch/my tmp"):
            got = M._mask_local_paths("✗ 比對值 /scratch/my tmp-backup 與 /scratch/my tmp/x\n")
        self.assertIn("/scratch/my tmp-backup", got, "沒有路徑邊界的子字串不遮")
        self.assertIn("<TMPDIR>/x", got)
        got = M._mask_local_paths("✗ a=/var/folders/ab/zz9_0000gn/0/x b=/var/folders/ab/zz9_0000gn c=/private/var/folders/ab/zz9_0000gn/T\n")
        self.assertNotRegex(got, r"/var/folders/[^<]", "每個使用者不同的暫存路徑，不論結尾是哪個子目錄都要遮：%s" % got)
        # R70（R69 logic）：因人而異的是雜湊，不是 `/var/folders/` 這個前綴——只遮掉雜湊的第一個字時前一句照樣過。
        self.assertNotIn("zz9_0000gn", got, "每個使用者不同的雜湊要整段遮掉：%s" % got)
        self.assertNotIn("9_0000gn", got, "雜湊不能只遮開頭：%s" % got)
        with mock.patch.object(M.os.path, "expanduser", return_value="/u/me"):
            self.assertEqual(M._mask_local_paths("✗ /u/me.bak/x 與 /u/me/.cache\n"), "✗ /u/me.bak/x 與 ~/.cache\n", "`me.bak` 不是家目錄；家目錄底下的隱藏目錄照遮")
        # R70（R69 logic）：沒有家目錄的容器（HOME 是 `/` 或空字串，`expanduser("~")` 都回 `/`）——前一版先把 `/` 去掉尾斜線變成空字串，`realpath("")` 是目前的目錄，
        # 於是把目前的目錄（即使是共用的 `/private/tmp`）換成 `~`。TMPDIR 是 `/` 時同一個形狀。這裡把 `realpath("")` 固定成 `/work/dir`，不依賴測試在哪個目錄跑。
        fake_cwd = lambda q: "/work/dir" if q == "" else q
        with mock.patch.object(M.os.path, "expanduser", return_value="/"), mock.patch.object(M.tempfile, "gettempdir", return_value="/tmp"), \
             mock.patch.object(M.os.path, "realpath", side_effect=fake_cwd):
            self.assertEqual(M._mask_local_paths("✗ 期待 /work/dir/x 與 /private/tmp/y\n"), "✗ 期待 /work/dir/x 與 /private/tmp/y\n", "沒有家目錄時不得把目前的目錄當成家目錄遮掉")
        with mock.patch.object(M.os.path, "expanduser", return_value="/u/me"), mock.patch.object(M.tempfile, "gettempdir", return_value="/"), \
             mock.patch.object(M.os.path, "realpath", side_effect=fake_cwd):
            self.assertEqual(M._mask_local_paths("✗ 期待 /work/dir/x 與 /u/me/y\n"), "✗ 期待 /work/dir/x 與 ~/y\n", "TMPDIR 是 `/` 時不得把目前的目錄當成暫存目錄遮掉")
        with mock.patch.object(M.tempfile, "gettempdir", return_value="/a"):
            self.assertEqual(M._mask_local_paths("✗ 在 /a/x 與 '/a'\n"), "✗ 在 <TMPDIR>/x 與 '<TMPDIR>'\n", "使用者設定的短 TMPDIR 也要遮（前一版的 len>4 把它排除了）")
        with mock.patch.object(M.os.path, "expanduser", return_value="/u/me"), \
             mock.patch.object(M.os.path, "realpath", side_effect=lambda q: "/vol/u/me" if q == "/u/me" else q):
            self.assertEqual(M._mask_local_paths("✗ /vol/u/me/x、/u/me、/u/meow\n"), "✗ ~/x、~、/u/meow\n", "家目錄的 realpath 別名也遮；`/u/meow` 不是家目錄、不遮")
        # R68 宣稱查核（程式審查 #7）：TMPDIR 的 realpath 別名也遮；`/var/tmp` 與 `/private/var/tmp` 是共用的系統暫存目錄，TMPDIR 指到它時不遮。
        with mock.patch.object(M.tempfile, "gettempdir", return_value="/t/link"), \
             mock.patch.object(M.os.path, "realpath", side_effect=lambda q: "/vol/t/real" if q == "/t/link" else q):
            self.assertEqual(M._mask_local_paths("✗ /vol/t/real/x 與 /t/link/y\n"), "✗ <TMPDIR>/x 與 <TMPDIR>/y\n", "TMPDIR 的 realpath 別名也要遮")
        for shared in ("/var/tmp", "/private/var/tmp"):
            with mock.patch.object(M.tempfile, "gettempdir", return_value=shared):
                self.assertIn(shared + "/x", M._mask_local_paths("✗ 期待 %s/x\n" % shared), "%s 是共用的系統暫存目錄，不遮" % shared)

    def test_committed_mutation_cache_has_no_per_user_paths(self):
        """R66：提交的 `mutation-cache.json` 不得含每個使用者不同的路徑（macOS 的 `/var/folders/…`、家目錄）。
        R68（R67 Codex L）：前一版只查跑測試的人自己的家目錄加尾斜線——沒有尾斜線的家目錄查不到，Linux CI（家目錄是 `/home/runner`）
        也查不到作者在 macOS 留下的 `/Users/<名字>`。改成查任何 `/Users/<名字>` 與 `/home/<名字>`；`/home/runner` 是每台 GitHub runner
        都一樣的公開路徑，不指向任何人，不算。查得到的只有這兩種形狀，其他系統的家目錄（例如 `/root`、自訂的掛載點）不在這道檢查內。"""
        text = (HERE / "mutation-cache.json").read_text(encoding="utf-8")
        m = re.search(r".{0,60}/var/folders/[A-Za-z0-9_+-]{2}/.{0,40}", text)
        self.assertIsNone(m, "快取檔含每個使用者不同的暫存路徑：%s" % (m.group(0) if m else ""))
        home = os.path.expanduser("~").rstrip("/")
        if len(home) > 1 and home != "/home/runner":   # R68 宣稱查核：HOME 是 `/` 或空字串時沒有東西可查（程式審查 #3）；CI 的 HOME 就是下面除外的 `/home/runner`，兩道檢查的除外要一致（CHANGELOG 查核 #8）
            self.assertNotIn(home, text, "快取檔含家目錄路徑")
        homes = [h for h in re.findall(r"/(?:Users|home)/[^/\s'\"\\]+", text) if h != "/home/runner"]
        self.assertEqual(homes, [], "快取檔含家目錄路徑：%s" % sorted(set(homes))[:5])

    def test_mutation_check_restores_validate_on_sigterm(self):
        """R15 requirements F9：mutation 一輪被 SIGTERM 砍掉時（不是 Ctrl-C），被 mutate 的 validate.py
        無聲留在工作樹。handler 把 SIGTERM／SIGHUP 轉成 SystemExit，讓既有的 BaseException 還原路徑跑到。"""
        import signal
        sys.path.insert(0, str(HERE)); import mutation_check as M
        M.install_restore_signals()
        for sig in (signal.SIGTERM, signal.SIGHUP):
            h = signal.getsignal(sig)
            self.assertTrue(callable(h) and h is M._on_term, f"{sig} 沒有掛上還原 handler")
        with self.assertRaises(SystemExit):
            M._on_term(signal.SIGTERM, None)

    def test_mutation_precheck_runs_every_suite_command(self):
        """R28 D9（G-R29-4）：前置綠底線檢查只跑 `test_validate.py`。lint 靶的生死由 `--selftest` 判，而
        selftest 本身是紅的時候，每個 lint 靶都會被判「殺掉」——harness 回報漂亮的 0 存活、其實什麼都沒量到。
        這是 R9 M15 修過的那個洞換一個 suite 又開了（R27 把守備範圍擴到 lint 時沒把前置檢查一起擴）。
        pre-check 必須對 SUITES 裡**每一條不同的**驗證指令各跑一次（同指令＋同工作目錄去重），任一紅就
        整輪不跑、並點名是哪個 suite。"""
        import contextlib, io
        sys.path.insert(0, str(HERE)); import mutation_check as M
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td)
            log = td / "calls.log"
            ok = td / "ok.sh"; ok.write_text('#!/bin/sh\necho "$1" >> "%s"\nexit 0\n' % log); ok.chmod(0o755)
            bad = td / "bad.sh"; bad.write_text('#!/bin/sh\necho "$1" >> "%s"\necho suite-is-red\nexit 3\n' % log); bad.chmod(0o755)
            f1 = td / "a.py"; f1.write_text("a\n"); f2 = td / "b.sh"; f2.write_text("b\n")
            suites = {
                "validate":   (f1, lambda: [str(ok), "shared"], td),
                "neutralise": (f1, lambda: [str(ok), "shared"], td),   # 與 validate 同一條指令 → 只跑一次
                "lint":       (f2, lambda: [str(bad), "lint"], td),
            }
            failures = M.precheck_suites(suites)
            self.assertEqual([n for n, _rc, _tail in failures], ["lint"], "紅的 suite 要被點名，綠的不點")
            self.assertEqual(sorted(log.read_text().split()), ["lint", "shared"],
                             "每條不同的指令恰好跑一次：同指令去重、不同指令都要跑")
            # wiring：main() 真的用它，而且任一 suite 紅就整輪不跑（rc=1、輸出點名 suite 與它的尾巴）
            log.write_text("")
            keep = (M.SUITES, M.MUTATIONS, sys.argv)
            buf = io.StringIO()
            try:
                M.SUITES, M.MUTATIONS, sys.argv = suites, [], ["mutation_check.py"]
                with contextlib.redirect_stdout(buf):
                    rc = M.main()
            finally:
                M.SUITES, M.MUTATIONS, sys.argv = keep
            self.assertEqual(rc, 1)
            self.assertIn("`lint`", buf.getvalue())
            self.assertIn("suite-is-red", buf.getvalue(), "紅 suite 的輸出尾巴要印出來，不然人不知道紅在哪")
            self.assertEqual(sorted(log.read_text().split()), ["lint", "shared"], "main() 走的是同一條 pre-check")

    def test_no_repo_report_names_every_gate_in_the_closed_list(self):
        """R15 DA-3：`NO_REPO_GATES` 是本 commit 新造的手寫封閉列舉，零測試零靶。訊息必須逐一點名清單裡的每道閘門，
        且數量由清單算出——刪掉一條就紅。"""
        sys.path.insert(0, str(HERE)); import validate as V
        self._unlink_root_marketplace()
        out = self.assertRed(ci=True)
        for g in V.NO_REPO_GATES:
            self.assertIn(g, out, f"缺 repo 的回報必須點名 {g}")
        self.assertIn(f"{len(V.NO_REPO_GATES)} 道閘門", out)
        self.assertGreaterEqual(len(V.NO_REPO_GATES), 5)

    def test_no_repo_local_run_does_not_print_affirmative_tick_for_unverified_profile(self):
        """R15 DA-4：report_no_repo() 拿掉了否定式假訊息，卻留下肯定式的——獨立 pack 下不存在的 profile 仍印
        「N 條 lens ✓（profile 'x'）」。profile 名沒驗就不能打勾。"""
        self._unlink_root_marketplace()
        self.fx.write_lenses('key,focus\nx,"y"\n', profile="no-such-profile")
        out = self.assertGreen()
        self.assertNotIn("✓（profile 'no-such-profile'）", out, out)
        self.assertIn("名未驗——profile 名稱閘門沒有跑", out)

    def test_external_strings_entering_annotations_go_through_wc(self):
        """R15 DA-5：`mb.stderr` 沒走 wc() 而相鄰的 `changed.stderr` 走了。同類且**可觸發**的站點是 `--base` 字串
        本身（「base ref 'X' 不在本地歷史內」原樣回印）——merge-base 失敗時 git 不印 stderr，那一處的 wc() 是防禦、
        測不到；這裡釘住同一條規則：任何外部字串進 annotation 一律經 wc()。"""
        base = "nope-" + "z" * 400
        rc, out = self.fx.run("--base", base, "--event", "pull_request")
        self.assertEqual(rc, 1, out)
        self.assertNotIn("z" * 300, out, "外部字串原樣進了 annotation")
        self.assertIn("…（截斷）", out)

    # ---- #33 verify R16 ----

    def test_version_strings_entering_annotations_go_through_wc(self):
        """R16 requirements：「子行程輸出／外部字串 → annotation 三處」的列舉當天就不封閉——manifest 的 version 字串
        （PR 可控）原樣進「需要 semver version（現在是 '…'）」與「版本沒有增加（base=… → 現在=…）」。

        **規則（R17 logic L-3 修正）**：不是「任何外部字串一律 wc()」——那句在 validate.py 裡有數十個反例。
        manifest 的 version 字串屬於 validate.py 檔頭那份**封閉來源列舉**（`load_obj()` 的回傳），所以它必須
        經 `wc()`；列舉之外的字串只由 `emit()` 的兩套語法中和與 4000 上限守。"""
        self.fx.edit_json("plugins/pai-lenses/.claude-plugin/plugin.json",
                          lambda d: d.__setitem__("version", "bad-" + "v" * 400))
        out = self.assertRed(contains="需要 semver version")
        self.assertNotIn("v" * 300, out, "version 字串原樣進了 annotation")
        self.assertIn("…（截斷）", out)

    def test_dirty_paths_list_entering_annotation_goes_through_wc(self):
        """同上：`git status --porcelain` 的路徑清單原樣進「工作目錄有未 commit 的變更：…」。"""
        base = self.fx.commit("base")
        lenses = self.fx.repo / "plugins/pai-lenses/lenses"
        for i in range(12):
            (lenses / f"p{i:02d}-{'q' * 40}.csv").write_text("key,focus\nk,\"f\"\n", encoding="utf-8")
        rc, out = self.fx.run("--base", base, "--event", "push")
        line = next((l for l in out.splitlines() if "工作目錄有未 commit 的變更" in l), "")
        self.assertTrue(line, out)
        self.assertIn("…（截斷）", line, "路徑清單必須經 wc() 截斷")

    def test_read_site_detector_forbids_import_aliasing_of_read_modules(self):
        """R16 logic LOW：`from os import listdir as _ld` 或 `import subprocess as sp` 讓 AST 偵測器看不到 base 名——
        118 條全綠。封閉規則：validate.py 對 READ_MODULES 只准 `import <module>`（不改名、不 from-import）；
        本測試掃 Import／ImportFrom 節點。"""
        import ast
        sys.path.insert(0, str(HERE)); import validate as V
        tree = ast.parse((PACK / "scripts/validate.py").read_text(encoding="utf-8"))
        bad = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] in V.READ_MODULES:
                bad.append((node.lineno, f"from {node.module} import …"))
            if isinstance(node, ast.Import):
                for a in node.names:
                    if a.name.split(".")[0] in V.READ_MODULES and a.asname:
                        bad.append((node.lineno, f"import {a.name} as {a.asname}"))
        self.assertEqual(bad, [], f"READ_MODULES 只准 `import <module>`：{bad}")
        # R16 DA：把入口封死——validate.py 的 import 全集凍結（新增一個模組就要來這裡改，且要說為什麼），
        # 且禁動態派發內建（getattr/vars/globals/locals/exec/eval/__import__/importlib）——偵測器守的是靜態呼叫名。
        imported = sorted({a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
                          | {(n.module or "").split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)})
        self.assertEqual(imported, sorted(V.ALLOWED_IMPORTS), f"validate.py 的 import 全集變了：{imported}")
        def _self_delegation(call):      # LineSanitiser.__getattr__ 的 getattr(self._stream, name)：對物件屬性委派，不是模組派發
            return (call.func.id == "getattr" and call.args and isinstance(call.args[0], ast.Attribute)
                    and isinstance(call.args[0].value, ast.Name) and call.args[0].value.id == "self")
        DYN = ("getattr", "vars", "globals", "locals", "exec", "eval", "__import__", "compile")
        # R17 security S-5：`_g = getattr` 把內建綁到變數就能整組穿過「只看 Call」的斷言——改看**任何** Name 引用，
        # 唯一例外仍是 LineSanitiser.__getattr__ 那個對 self 的委派呼叫。
        allowed_calls = {id(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and _self_delegation(n)}
        dyn = [(n.lineno, n.id) for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id in DYN and id(n) not in allowed_calls]
        self.assertEqual(dyn, [], f"禁用動態派發內建（含綁到變數）：{dyn}")
        self.assertNotIn("importlib", imported)
        # R17 security S-3 / logic L-9：argparse 的兩條讀任意檔的路——FileType（已進 READ_CALLS）與 fromfile_prefix_chars
        ffp = [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Call) and any(k.arg == "fromfile_prefix_chars" for k in n.keywords)]
        self.assertEqual(ffp, [], "ArgumentParser(fromfile_prefix_chars=…) 會讓 argv 讀任意檔，禁用")
        # 規則本身要能紅：對一段含別名的原始碼跑同一個判定
        alias_src = "import subprocess as sp\nfrom os import listdir as _ld\n"
        hits = [n for n in ast.walk(ast.parse(alias_src))
                if (isinstance(n, ast.ImportFrom) and n.module in V.READ_MODULES)
                or (isinstance(n, ast.Import) and any(a.asname and a.name in V.READ_MODULES for a in n.names))]
        self.assertEqual(len(hits), 2)

    def test_mutation_cache_key_tracks_comments_too(self):
        """R39 verify 第 4 列：R39 的 key 用「剝掉註解與 docstring 的 AST」，宣稱只改註解時結果不變——不成立：
        `test_validate.py` 讀 `validate.py` 的 `# READ-SITE k/N` 註解，也讀 lint 的原始碼。把 `READ-SITE 1/` 改成
        `READ-SITE 99/`，測試紅了，快取卻照樣「沿用、殺掉」。key 改用原文：任何一個位元組改了，key 都要換。"""
        sys.path.insert(0, str(HERE)); import mutation_check as M
        path = pathlib.Path("lint-ci-log-filter.sh")
        base = "#!/bin/bash\nx=1\npython3 - <<'PY'\ndef f():\n    \"\"\"doc\"\"\"\n    return 1\nPY\n"
        k = lambda s: M.target_key("lint", path, s, "digest", "tools")
        for variant in (base.replace("def f():\n", "def f():\n    # 新註解\n"), base.replace('"""doc"""', '"""另一段"""'),
                        base.replace("return 1", "return 2"), base.replace("x=1", "x=2")):
            self.assertNotEqual(k(base), k(variant), "改了任何內容（含註解與 docstring），key 都必須換")
        self.assertEqual(k(base), k(base))
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td); f = td / "v.py"
            f.write_text("x = 1  # READ-SITE 1/2\n"); d0 = M.inputs_digest([(td, ["v.py"])])
            f.write_text("x = 1  # READ-SITE 99/2\n")
            self.assertNotEqual(d0, M.inputs_digest([(td, ["v.py"])]), "輸入檔只改註解，digest 也要換")

    def test_mutation_cache_key_tracks_how_the_result_is_measured(self):
        """#91（席次複查）：鍵裡原本沒有「怎麼量」。把一組的驗證指令換成什麼都不驗的，舊的「殺掉」照樣沿用；#120 換掉判定規則的那個 commit 前後，五組的鍵逐一相同。
        三面都要：指令或工作目錄改了要換；判定的程式改了要換（不列清單，從 `_JUDGING_ROOTS` 出發，用得到的函式與常數都算）；只改註解、說明、證據文字或靶清單時不換。"""
        import ast, contextlib, io
        from unittest import mock
        sys.path.insert(0, str(HERE)); import mutation_check as M
        spec, py = [(HERE, ["neutralise.py"])], sys.executable
        d = lambda cmd, cwd=M.PAI, **kw: M.suite_digest(cmd, cwd, spec, **kw)
        base = d([py, "test/x.py", "--selftest"])
        self.assertEqual(base, d([py, "test/x.py", "--selftest"]), "同樣的量法，雜湊要穩定")
        for what, other in (("換旗標", d([py, "test/x.py", "--list"])), ("少一個參數", d([py, "test/x.py"])), ("參數黏在一起", d([py, "test/x.py --selftest"])),
                            ("換工作目錄", d([py, "test/x.py", "--selftest"], M.PACK)), ("換判定規則", d([py, "test/x.py", "--selftest"], rules="別的")),
                            ("換被改寫的檔", d([py, "test/x.py", "--selftest"], target=M.LINT))):
            self.assertNotEqual(base, other, what)
        # 同一條指令在另一個 checkout、另一支同版本的 python 上，鍵要相同（版本在環境指紋裡）
        keep = M.REPO_ROOT, sys.executable
        here = d([py, str(M.LINT), "x"])
        try:
            M.REPO_ROOT, sys.executable = pathlib.Path("/elsewhere/repo"), "/other/python3"
            there = d(["/other/python3", "/elsewhere/repo/" + str(M.LINT.relative_to(keep[0])), "x"], pathlib.Path("/elsewhere/repo") / M.PAI.relative_to(keep[0]))
        finally:
            M.REPO_ROOT, sys.executable = keep
        self.assertEqual(here, there, "checkout 的位置與 python 的路徑不得進鍵")
        homes = []
        for h in ("/home/someone-a", "/Users/someone-b"):
            with mock.patch.dict(os.environ, {"HOME": h}):
                homes.append(d([py, h + "/bin/tool"]))
        self.assertEqual(homes[0], homes[1], "家目錄的位置不得進鍵")

        src = (HERE / "mutation_check.py").read_text(encoding="utf-8"); r0 = M.judging_rules()
        self.assertEqual(r0, M.judging_rules(src))
        for what, old, new in (("拿掉歸因（退回 #120 之前的規則）", 'ITEM_SUITES = frozenset({"oracle-inverted"})', "ITEM_SUITES = frozenset()"),
                               ("結束碼的判定反過來", '("survived", "") if r.returncode == 0 else ("killed", ', '("survived", "") if r.returncode != 0 else ("killed", '),
                               ("不看磁碟滿了", "    if m:\n        return \"驗證輸出裡有「%s」\" % m.group(0)\n", ""),
                               ("改可用空間的門檻", "MIN_FREE = 1 << 30", "MIN_FREE = 1 << 20"),
                               ("改認「跳過」的樣式", 'SKIP_RE = re.compile(r"^↷ 第', 'SKIP_RE = re.compile(r"^第'),
                               ("worker 當掉的副本不重建（#163 之前）", "                if d in dirty:\n", "                if False:\n"),
                               ("worker 沒回報當成殺掉", 'return i, "broken", "worker 沒有回報', 'return i, "killed", "worker 沒有回報'),
                               ("基準驗證紅了不算", "        if rc != 0:\n            failures.append((name, rc, tail))\n", ""),
                               ("跳過的守備單位照樣進快取（#109 之前）", "    return suite not in skipped\n", "    return True\n"),
                               ("對照不是綠的也算突變", '        return "environment", None\n    again = run_mutant([item])', '        return "mutation", None\n    again = run_mutant([item])')):
            self.assertEqual(src.count(old), 1, what)
            self.assertNotEqual(r0, M.judging_rules(src.replace(old, new)), "%s：判定規則改了，雜湊要換" % what)
        for what, old, new in (("註解", "MIN_FREE = 1 << 30       # 1 GiB", "MIN_FREE = 1 << 30       # 一 GiB"),
                               ("docstring", '"""驗證輸出裡紅的項目的代號，全部', '"""驗證輸出裡，紅的項目的代號，全部'),
                               ("證據的長度", "h[:160]", "h[:100]"), ("收尾的報告", "def report(killed,", "def report(killed_,"),
                               ("靶的說明", "MUTATIONS = [\n", "MUTATIONS = [\n    # 新的一段\n")):
            self.assertEqual(src.count(old), 1, what)
            self.assertEqual(r0, M.judging_rules(src.replace(old, new)), "%s：不影響「殺掉／存活」，不該讓整份快取失效" % what)
        for root in M._JUDGING_ROOTS:
            with self.assertRaises(ValueError, msg=root):
                M.judging_rules(src.replace("def %s(" % root, "def renamed_away("))      # 起點不見了要叫，不能安靜少算一塊
        self.assertEqual(M._NOT_JUDGING, {"MUTATIONS", "SUITES", "_killer_evidence"}, "多排除一個名字，就多一塊改了也不換鍵的規則：先在程式的註解寫出為什麼不影響判定，再改這一行")
        self.assertIn("_killer_evidence", {n.name for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)}, "排除清單裡有已經不存在的名字")

        # 端到端：指令換成什麼都不驗的，舊的「殺掉」不得沿用
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td); (td / "t.py").write_text("x = 1\n")
            M, run, cache = self._mutation_harness(td, [("靶一", "x = 1", "x = 'MUT'")], '[ "$1" = 不驗 ] && exit 0\ngrep -q MUT "%s" && exit 1\nexit 0\n' % (td / "t.py"))
            rc, out = run(); self.assertIn("殺掉 1", out)
            rc, out = run(); self.assertIn("沿用 1 靶", out)
            keep = (M.SUITES, M.MUTATIONS, M.SUITE_INPUTS, sys.argv); buf = io.StringIO()
            try:
                M.SUITES = {"validate": (td / "t.py", lambda: [str(td / "chk.sh"), "不驗"], td)}
                M.MUTATIONS, M.SUITE_INPUTS = [("靶一", "x = 1", "x = 'MUT'")], {"validate": [(td, ["chk.sh"])]}
                sys.argv = ["mutation_check.py", "--cache", str(cache)]
                with contextlib.redirect_stdout(buf):
                    M.main()
            finally:
                M.SUITES, M.MUTATIONS, M.SUITE_INPUTS, sys.argv = keep
            self.assertIn("沿用 0 靶", buf.getvalue()); self.assertIn("殺掉 0 / 存活 1", buf.getvalue())

    def test_mutation_cache_inputs_cover_what_the_matcher_selftest_opens(self):
        """#109 讓 `oracle_selfcheck.py --selftest-matcher` 逐張讀 `oracle-probes/*.yml`，兩組的輸入清單沒有跟著加：改了探針，指令從綠變紅，鍵卻不變。
        不靠人記得：把那條指令真的跑一次，記下它開過的每一個 repo 裡的檔，每一個都要在輸入清單裡（`.pyc` 不算）。另外各驗幾個代表檔。"""
        sys.path.insert(0, str(HERE)); import mutation_check as M
        files = lambda where: {f.resolve() for root, pats, *_ in M.SUITE_INPUTS[where] for p in pats for f in root.glob(p)}
        root = str(M.REPO_ROOT.resolve()) + os.sep
        prog = ("import os, runpy, sys\nroot, script = sys.argv[1], sys.argv[2]; sys.argv = [script, '--selftest-matcher']; seen = set()\n"
                "def hook(ev, a):\n    if ev == 'open' and isinstance(a[0], (str, bytes, os.PathLike)):\n        seen.add(os.path.realpath(os.fsdecode(a[0])))\n"
                "sys.path.insert(0, os.path.dirname(script)); sys.addaudithook(hook)\n"
                "try:\n    runpy.run_path(script, run_name='__main__')\nfinally:\n    print('\\n'.join(['OPENED'] + sorted(p for p in seen if p.startswith(root))))\n")
        with tempfile.TemporaryDirectory() as td:      # `.pyc` 放到空的地方找：找得到的話，匯入的模組只會開 `__pycache__` 裡的那一份
            r = subprocess.run([sys.executable, "-B", "-X", "pycache_prefix=" + td, "-c", prog, root, str(M.SELFCHECK)], cwd=str(M.PAI), capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
        opened = {pathlib.Path(p) for p in r.stdout.split("OPENED\n", 1)[1].split("\n") if p and "__pycache__" not in p and os.path.isfile(p)}
        self.assertTrue({M.SELFCHECK.resolve(), M.HISTORY.resolve()} <= opened, "沒有看到它讀自己與匯入的模組：這條測試的量法壞了")
        self.assertTrue([p for p in opened if p.parent.name == "oracle-probes"], "沒有看到它讀探針目錄：這條測試的量法壞了")
        for where in ("selfcheck-matcher", "history-matcher"):
            self.assertEqual(sorted(str(p) for p in opened - files(where)), [], "`%s` 的驗證指令讀了輸入清單沒有列的檔" % where)
        T = M.PAI / "test"
        for where, rep in (("lint", T / "fixtures" / "ci-log-filter-bad.yml"), ("oracle", T / "lint-ci-log-filter.sh"), ("oracle", T / "oracle-probes" / "mustfail-wrong-reason.yml"),
                           ("oracle-inverted", T / "oracle_history.py"), ("lister", M.PAI / "workflows" / "ensemble-workflow.js"), ("lister", M.LISTER_BATS),
                           ("validate", HERE.parent / "lenses" / "code.csv"), ("shellcheck-all", M.PAI / "CHANGELOG.md"), ("neutralise", HERE / "neutralise.py")):
            self.assertTrue(rep.is_file(), "%s 改名了，這張表要一起改" % rep.name); self.assertIn(rep.resolve(), files(where), "`%s` 的輸入少了 %s" % (where, rep.name))
        self.assertEqual(set(M.SUITE_INPUTS), set(M.SUITES), "每一組都要有輸入清單：沒有的那一組，改了什麼鍵都不變")

    def test_mutation_cache_says_when_the_file_is_unreadable_and_only_needs_an_index(self):
        """快取檔讀不懂時要說出來：合併衝突的記號先前一句話都不說，當成空的，存檔時整份換掉；巢狀太深先前以 RecursionError 當掉。`--only ""` 先前等於沒給旗標、跑整輪；`--only ,` 跑 0 個、回 0。
        另外一件：用 `--cache <別的檔>` 量的結果放回預設位置要對得上——預設位置那一份不是任何一組的輸入。"""
        import contextlib, io
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td); (td / "t.py").write_text("x = 1\n")
            M, run, cache = self._mutation_harness(td, [("靶一", "x = 1", "x = 'MUT'")], 'grep -q MUT "%s" && exit 1\nexit 0\n' % (td / "t.py"))
            self.assertEqual(M.cache_unreadable(cache), "", "檔不存在不是讀不懂")
            rc, out = run(); self.assertEqual(rc, 0); self.assertNotIn("讀不懂", out); self.assertEqual(M.cache_unreadable(cache), "")
            good = cache.read_text(encoding="utf-8")
            for what, text in (("衝突記號", good.replace("\n", "\n<<<<<<< HEAD\n", 1)), ("巢狀太深", "[" * 200000), ("最外層是清單", "[]"), ("版本不是 1", '{"version": 2, "results": {}}'),
                               ("results 不是物件", '{"version": 1, "results": []}'), ("空檔", "")):
                cache.write_text(text, encoding="utf-8")
                self.assertEqual(M.load_cache(cache), {}, what); self.assertTrue(M.cache_unreadable(cache), what)
                rc, out = run("--explain-cache")
                self.assertEqual(rc, 0, what); self.assertIn("快取檔讀不懂", out, what); self.assertEqual(cache.read_text(encoding="utf-8"), text, "%s：`--explain-cache` 不寫檔" % what)
            rc, out = run(); self.assertEqual(rc, 0); self.assertIn("快取檔讀不懂", out.split("前置：")[0], "要在開頭說，那時還來得及停"); self.assertIn("沿用 0 靶、重跑 1 靶", out)
            for empty in ("", " ", ","):
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    rc, out = run("--only", empty)
                self.assertEqual((rc, out), (2, ""), "--only %r 沒有給索引：不是全部，也不是跑完 0 個" % empty); self.assertIn("沒有給任何索引", err.getvalue())
            # 預設位置的快取檔：這裡把它指到輸入範圍裡的一個檔，改它不得換鍵
            keep = M.CACHE, M.SUITE_INPUTS
            try:
                M.CACHE = td / "default-cache.json"; M.CACHE.write_text("{}")
                seen = []
                for text in ("{}", '{"version": 1, "results": {}}'):
                    M.CACHE.write_text(text); cache.unlink()
                    real, M.inputs_digest = M.inputs_digest, lambda spec, exclude=frozenset(): real([(td, ["*.json", "chk.sh"])], exclude)
                    try:
                        run()
                    finally:
                        M.inputs_digest = real
                    seen.append(list(json.loads(cache.read_text(encoding="utf-8"))["results"]))
            finally:
                M.CACHE, M.SUITE_INPUTS = keep
            self.assertEqual(seen[0], seen[1], "預設位置的快取檔改了，用 `--cache` 量的鍵不得跟著變")

    def test_mutation_cache_inputs_digest_tracks_every_input_file(self):
        """快取 key 的另一半是守備單位讀得到的輸入檔（fixture、測試檔…）。任何一個改了、增加或刪除，digest 都要變——
        漏掉一個輸入，快取就會安靜地給出舊答案。"""
        sys.path.insert(0, str(HERE)); import mutation_check as M
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td); (td / "fx").mkdir()
            (td / "fx" / "a.yml").write_text("a\n"); (td / "t.py").write_text("t\n")
            spec = [(td, ["fx/*.yml", "t.py"])]
            d0 = M.inputs_digest(spec)
            self.assertEqual(d0, M.inputs_digest(spec), "同樣的輸入，digest 要穩定")
            (td / "fx" / "a.yml").write_text("a2\n")
            d1 = M.inputs_digest(spec); self.assertNotEqual(d0, d1, "改了 fixture 內容")
            (td / "fx" / "b.yml").write_text("b\n")
            d2 = M.inputs_digest(spec); self.assertNotEqual(d1, d2, "多了一張 fixture")
            (td / "fx" / "b.yml").unlink()
            self.assertEqual(d1, M.inputs_digest(spec), "刪回原樣，digest 回到原值")
            # 第三欄是「不計入的檔名」：只給沒有任何驗證指令讀的檔（CHANGELOG.md——量測完回填數字不該讓快取失效）
            (td / "CHANGELOG.md").write_text("v1\n")
            spec2 = [(td, ["**/*"], {"CHANGELOG.md"})]
            e0 = M.inputs_digest(spec2)
            (td / "CHANGELOG.md").write_text("v2\n")
            self.assertEqual(e0, M.inputs_digest(spec2), "排除的檔名改了，digest 不變")
            (td / "t.py").write_text("t2\n")
            self.assertNotEqual(e0, M.inputs_digest(spec2), "其他檔改了，digest 照樣變")
            # `.pytest_cache`（R44，#33 verify R43 第 23 列）：用 pytest 跑過之後它出現在整個 repo 的輸入裡，沒有任何驗證指令讀它，
            # 不該讓 `validate`／`neutralise` 兩組一百多個靶的快取全部失效。放在子目錄裡也一樣（relative_to 的 parts 判斷）。
            f0 = M.inputs_digest(spec2)
            (td / ".pytest_cache" / "v").mkdir(parents=True)
            (td / ".pytest_cache" / "v" / "lastfailed").write_text("{}\n")
            (td / "sub" / ".pytest_cache").mkdir(parents=True)
            (td / "sub" / ".pytest_cache" / "README.md").write_text("x\n")
            self.assertEqual(f0, M.inputs_digest(spec2), "`.pytest_cache` 底下多了檔，digest 不變")
            (td / ".pytest_cache" / "v" / "lastfailed").write_text("{\"a\": true}\n")
            self.assertEqual(f0, M.inputs_digest(spec2), "`.pytest_cache` 底下的檔改了，digest 不變")
            (td / "sub" / "real.py").write_text("r\n")
            self.assertNotEqual(f0, M.inputs_digest(spec2), "名字像、但不在 `.pytest_cache` 底下的檔，digest 照樣變")
        # 真的排除清單每一條都要指到存在的檔：路徑寫錯或檔案搬家，排除就安靜地變成什麼都沒排除
        for rel in M._NOT_READ:
            self.assertTrue((M.REPO_ROOT / rel).is_file(), rel)

    def test_mutation_cache_reuses_result_and_no_cache_reruns(self):
        """同一個 key 第二次不跑驗證指令、回報「沿用」；`--no-cache` 一定重跑。靶的結果與快取裡的一致。"""
        import contextlib, io, json
        sys.path.insert(0, str(HERE)); import mutation_check as M
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td)
            log = td / "calls.log"; log.write_text("")
            chk = td / "chk.sh"
            chk.write_text('#!/bin/sh\necho run >> "%s"\ngrep -q MUT "%s" && exit 1\nexit 0\n' % (log, td / "t.py"))
            chk.chmod(0o755)
            (td / "t.py").write_text("x = 1\n")
            suites = {"validate": (td / "t.py", lambda: [str(chk)], td)}
            muts = [("靶一", "x = 1", "x = 'MUT'")]
            cache = td / "cache.json"
            keep = (M.SUITES, M.MUTATIONS, M.SUITE_INPUTS, sys.argv)

            def run(*extra):
                buf = io.StringIO()
                try:
                    M.SUITES, M.MUTATIONS, M.SUITE_INPUTS = suites, muts, {"validate": [(td, ["chk.sh"])]}
                    sys.argv = ["mutation_check.py", "--cache", str(cache), *extra]
                    with contextlib.redirect_stdout(buf):
                        rc = M.main()
                finally:
                    M.SUITES, M.MUTATIONS, M.SUITE_INPUTS, sys.argv = keep
                return rc, buf.getvalue()

            rc, out = run()
            n_first = len(log.read_text().split())
            self.assertEqual(rc, 0); self.assertIn("殺掉 1", out)
            self.assertTrue(json.loads(cache.read_text())["results"], "第一次要寫入快取")
            rc, out = run()
            # R40：前置檢查一律要跑（R39 verify 第 4 列），所以第二次恰好多一次呼叫——那是綠底線檢查，不是重跑靶
            self.assertEqual(len(log.read_text().split()), n_first + 1, "同一個 key 第二次只該多跑一次前置檢查，不重跑靶")
            self.assertIn("殺掉 1", out); self.assertIn("沿用", out)
            rc, out = run("--no-cache")
            self.assertGreater(len(log.read_text().split()), n_first, "--no-cache 一定重跑")
            self.assertIn("殺掉 1", out)

    def test_mutation_cache_no_cache_subset_keeps_other_entries_and_prunes_stale(self):
        """R39（實際踩到）：`--only 389 --no-cache` 跑完，快取從 433 筆變成 1 筆——`--no-cache` 不讀舊檔，存檔時只寫這一輪。
        `--no-cache` 的意思是「這一輪不沿用」，不是「丟掉別人的紀錄」。另一面：舊 key 從來不清，一輪完整量測後快取長到
        868 筆。存檔時只留**目前每個靶的現行 key**。摘要一律印「沿用 N」——連 0 也印，否則看不出快取有沒有作用。"""
        import contextlib, io, json
        sys.path.insert(0, str(HERE)); import mutation_check as M
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td)
            chk = td / "chk.sh"
            chk.write_text('#!/bin/sh\ngrep -q MUT "%s" && exit 1\nexit 0\n' % (td / "t.py"))
            chk.chmod(0o755)
            (td / "t.py").write_text("x = 1\ny = 2\n")
            suites = {"validate": (td / "t.py", lambda: [str(chk)], td)}
            muts = [("靶一", "x = 1", "x = 'MUT'"), ("靶二", "y = 2", "y = 'MUT'")]
            cache = td / "cache.json"
            keep = (M.SUITES, M.MUTATIONS, M.SUITE_INPUTS, sys.argv)

            def run(*extra):
                buf = io.StringIO()
                try:
                    M.SUITES, M.MUTATIONS, M.SUITE_INPUTS = suites, muts, {"validate": [(td, ["chk.sh"])]}
                    sys.argv = ["mutation_check.py", "--cache", str(cache), *extra]
                    with contextlib.redirect_stdout(buf):
                        rc = M.main()
                finally:
                    M.SUITES, M.MUTATIONS, M.SUITE_INPUTS, sys.argv = keep
                return rc, buf.getvalue()

            entries = lambda: json.loads(cache.read_text())["results"]
            rc, out = run()
            self.assertEqual(len(entries()), 2)
            self.assertIn("沿用 0", out, "沒有沿用任何靶時也要明說")
            rc, out = run("--only", "0", "--no-cache")
            self.assertEqual(len(entries()), 2, "--no-cache 跑一個靶，另一個靶的紀錄不能被丟掉")
            (td / "t.py").write_text("x = 1\ny = 2\nz = 3\n")        # 兩個靶的 key 都換了
            rc, out = run("--only", "0")
            self.assertEqual(len(entries()), 1, "過期的 key 要清掉：只剩靶一的新 key（靶二這輪沒跑、它的舊 key 已過期）")

    def _mutation_harness(self, td, muts, chk_body):
        """快取測試共用的樁：一個被 mutate 的 t.py、一支驗證指令 chk.sh（它是守備單位唯一的輸入）。"""
        import contextlib, io
        sys.path.insert(0, str(HERE)); import mutation_check as M
        chk = td / "chk.sh"; chk.write_text("#!/bin/sh\n" + chk_body); chk.chmod(0o755)
        suites = {"validate": (td / "t.py", lambda: [str(chk)], td)}
        cache = td / "cache.json"
        def run(*extra):
            keep = (M.SUITES, M.MUTATIONS, M.SUITE_INPUTS, sys.argv)
            buf = io.StringIO()
            try:
                M.SUITES, M.MUTATIONS, M.SUITE_INPUTS = suites, muts, {"validate": [(td, ["chk.sh"])]}
                sys.argv = ["mutation_check.py", "--cache", str(cache), *extra]
                with contextlib.redirect_stdout(buf):
                    rc = M.main()
            finally:
                M.SUITES, M.MUTATIONS, M.SUITE_INPUTS, sys.argv = keep
            return rc, buf.getvalue()
        return M, run, cache

    def test_mutation_cache_full_hit_still_runs_precheck(self):
        """R39 verify 第 4 列：全部命中快取時跳過綠底線前置檢查——底線紅了（原因不在 key 裡），快取照樣回「殺掉」、rc=0。
        R9 M15「在紅底線上量，每個靶都被判殺掉」的洞以快取的形狀重開。前置檢查一律要跑。"""
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td); (td / "t.py").write_text("x = 1\n")
            M, run, cache = self._mutation_harness(td, [("靶一", "x = 1", "x = 'MUT'")],
                                                   'grep -q MUT "%s" && exit 1\n[ -f "%s" ] && exit 3\nexit 0\n' % (td / "t.py", td / "red"))
            rc, out = run(); self.assertEqual(rc, 0); self.assertIn("殺掉 1", out)
            (td / "red").write_text("")                      # 底線變紅，而 red 不在任何 key 裡
            rc, out = run()
            self.assertNotEqual(rc, 0, "底線是紅的，快取全部命中也不能回 0（輸出：%r）" % out)

    def test_mutation_cache_result_line_and_timing_on_hit(self):
        """R39 verify 第 17 列：`--only` 承諾每個靶印一行 `RESULT\t<索引>\t<結果>`，快取命中時卻不印；全部沿用時仍印
        「每靶 X s（把這個數字填回…）」——那個數字對沒有重跑的靶沒有意義。"""
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td); (td / "t.py").write_text("x = 1\n")
            M, run, cache = self._mutation_harness(td, [("靶一", "x = 1", "x = 'MUT'")],
                                                   'grep -q MUT "%s" && exit 1\nexit 0\n' % (td / "t.py"))
            run("--only", "0")
            rc, out = run("--only", "0")
            self.assertIn("沿用 1 靶", out)
            self.assertIn("RESULT\t0\tkilled", out, "快取命中也要印 RESULT 行")
            self.assertNotIn("把這個數字填回", out, "沒有重跑任何靶時，不印每靶耗時")

    def test_mutation_cache_rejects_unknown_result_kinds_and_tracks_environment(self):
        """R39 verify 第 4、17 列：快取檔進了版控，`load_cache` 卻不檢查結果值；key 也沒有執行環境——神諭依 `/proc` 是否存在
        改變 KNOWN_DISAGREE、驗證指令用的是 PATH 上的 `python3`、`ORACLE_LINT` 換掉整支 lint。"""
        sys.path.insert(0, str(HERE)); import mutation_check as M
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "c.json"
            p.write_text(json.dumps({"version": 1, "results": {"a": ["killed", ""], "b": ["weird", ""], "c": "x"}}))
            self.assertEqual(set(M.load_cache(p)), {"a"}, "只接受 killed／survived 兩種結果")
        keep = os.environ.get("ORACLE_LINT")
        try:
            os.environ["ORACLE_LINT"] = "/a/lint.sh"; a = M.tool_versions()
            os.environ["ORACLE_LINT"] = "/b/lint.sh"; b = M.tool_versions()
        finally:
            if keep is None: os.environ.pop("ORACLE_LINT", None)
            else: os.environ["ORACLE_LINT"] = keep
        self.assertNotEqual(a, b, "ORACLE_LINT 不同，key 必須不同")
        tv = M.tool_versions()
        # R62 H5（R61 logic LOW／DA）：原本 `assertIn("python3=", tv)` 對整串字串做子字串比對——`usr-bin-python3=`、`sh-runs=` 這類行就滿足了它，整個守衛是空的（`sh=` 在 R60 之前就是空的）。
        # 改成『有一行以它開頭』；`proc=` 在 `platform=` 那一行裡面，另外查。
        lines = tv.split("\n")
        for fact in ("platform=", "sh=", "python3=", "usr-bin-python3=", "sandbox-exec=", "sh-runs=", "TMPDIR=", "TEMP=", "TMP="):
            self.assertTrue(any(l.startswith(fact) for l in lines), "執行環境的指紋要有一行以 %s 開頭" % fact)
        self.assertIn(" proc=", next(l for l in lines if l.startswith("platform=")))

    def test_mutation_cache_stores_a_readable_fingerprint_and_load_cache_validates_it(self):
        """#91 建議 1：快取檔只存雜湊，環境指紋變了之後沒有東西可以比（一次重開機之後連驗證過的快取也只命中 0／6，變的是哪一項沒有釘出來）。
        存檔時另記一份人看得懂的指紋：`sha256`（指紋全文的雜湊）與 `items`（逐行，本機路徑遮掉）。三件事要成立：
        (1) 指紋欄位不影響鍵——鍵仍是 `target_key` 的那個雜湊，`version` 仍是 1，`load_cache(path)` 仍只回結果；
        (2) `load_cache` 逐項檢查這個欄位，形狀不對就當成沒有記，結果照樣讀進來（快取檔進了版控、欄位又會被印出來）；
        (3) 沒有這個欄位的檔（提交在 repo 裡的那一份就是）照樣讀得進來。"""
        import hashlib
        sys.path.insert(0, str(HERE)); import mutation_check as M
        self.assertEqual(M.target_key("lint", pathlib.Path("x.sh"), "src", "digest", "tools"),
                         hashlib.sha256("lint\0src\0digest\0tools".encode("utf-8")).hexdigest(), "四樣東西照這個順序算成鍵；改了它，既有快取的鍵全部對不上")
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td); (td / "t.py").write_text("x = 1\n")
            M, run, cache = self._mutation_harness(td, [("靶一", "x = 1", "x = 'MUT'")], 'grep -q MUT "%s" && exit 1\nexit 0\n' % (td / "t.py"))
            rc, out = run(); self.assertEqual(rc, 0, out)
            doc = json.loads(cache.read_text(encoding="utf-8"))
            self.assertEqual(sorted(doc), ["fingerprint", "results", "version"]); self.assertEqual(doc["version"], 1)
            tools = M.tool_versions()
            key = M.target_key("validate", td / "t.py", "x = 'MUT'\n", M.suite_digest([str(td / "chk.sh")], td, [(td, ["chk.sh"])], {cache.resolve()}, target=td / "t.py"), tools)
            self.assertEqual(list(doc["results"]), [key], "結果的鍵仍然只由 target_key 決定，與指紋欄位無關")
            fp = doc["fingerprint"]
            self.assertEqual(fp["sha256"], hashlib.sha256(tools.encode("utf-8", "surrogatepass")).hexdigest())
            self.assertEqual(fp["items"], [M._mask_local_paths(l) for l in tools.split("\n")], "逐行記下，本機路徑遮掉（這個環境的指紋沒有不可列印的字元）")
            self.assertTrue(any(l.startswith("bash ") and ": " in l for l in fp["items"]) and any(l.startswith("python3=") for l in fp["items"]), fp["items"])
            self.assertEqual(M.load_cache(cache), doc["results"], "`load_cache(path)` 的回傳不變：只有結果")
            self.assertEqual(M.load_cache(cache, with_fingerprint=True), (doc["results"], fp, None))
            good = {"sha256": "a" * 64, "items": ["bash /bin/bash: GNU bash, version 5", "TMPDIR="]}
            res = {"k": ["killed", ""]}
            c = td / "c.json"

            def load(fingerprint, **top):
                c.write_text(json.dumps(dict({"version": 1, "results": res, "fingerprint": fingerprint}, **top), ensure_ascii=False), encoding="utf-8")
                return M.load_cache(c, with_fingerprint=True)
            self.assertEqual(load(good), (res, good, None))
            for what, bad in (("不是物件", ["x"]), ("少一個鍵", {"sha256": "a" * 64}), ("多一個鍵", dict(good, extra=1)),
                              ("sha256 不是十六進位", dict(good, sha256="z" * 64)), ("sha256 長度不對", dict(good, sha256="a" * 63)), ("sha256 不是字串", dict(good, sha256=7)),
                              ("items 不是清單", dict(good, items="bash")), ("items 是空的", dict(good, items=[])), ("items 太多行", dict(good, items=["x"] * (M.FP_MAX_ITEMS + 1))),
                              ("有一行不是字串", dict(good, items=["ok", 3])), ("有一行太長", dict(good, items=["x" * (M.FP_MAX_LEN + 1)])),
                              ("有一行帶終端機控制序列", dict(good, items=["TMPDIR=\x1b[2J"])), ("有一行帶換行", dict(good, items=["a\n::error::b"])),
                              ("有一行帶雙向控制字元", dict(good, items=["a‮b"]))):
                got = load(bad)
                self.assertEqual(got[:2], (res, None), "%s：指紋當成沒有記，結果照樣讀進來" % what)
                self.assertTrue(got[2], "%s：要說出不合規格的原因" % what)
            c.write_text(json.dumps({"version": 1, "results": res})); self.assertEqual(M.load_cache(c, with_fingerprint=True), (res, None, None), "沒有指紋欄位的舊檔")
            for junk in ("[]", '"x"', '{"version": 1, "results": []}', "not json"):
                c.write_text(junk); self.assertEqual(M.load_cache(c, with_fingerprint=True), ({}, None, None), "壞掉的檔不丟例外：%r" % junk)
        # 提交在 repo 裡的那一份：讀得進來、指紋欄位（有的話）合規格。現在這一份是 #91 之前量的，沒有指紋；下一次量測寫入後就有。
        res, fp, problem = M.load_cache(M.CACHE, with_fingerprint=True)
        self.assertTrue(res, "提交的快取檔讀不到任何結果"); self.assertIsNone(problem, "提交的快取檔的指紋欄位不合規格：%s" % problem)

    def test_mutation_cache_fingerprint_record_masks_local_paths_and_is_always_writable(self):
        """#91：記下來的指紋進公開的 repo，不得帶每個使用者不同的路徑（`test_committed_mutation_cache_has_no_per_user_paths` 擋的那兩種）；
        環境變數的值可以含控制字元或解不開的位元組（代理字元）——寫檔不得失敗（那是整輪量測的最後一步），讀回來也要過 `load_cache` 的檢查。"""
        sys.path.insert(0, str(HERE)); import mutation_check as M
        keep = os.environ.get("HOME")
        try:
            os.environ["HOME"] = "/x/some-user"
            tools = "\n".join(["3.99 (main)", "python3=/x/some-user/.pyenv/shims/python3 Python 3.99", "TMPDIR=/var/folders/ab/cdefgh_123/T/",
                               "ORACLE_LINT=/a\tb\x1b[31m\udcff", "TEMP=" + "y" * 1000])
            rec = M.fingerprint_record(tools)
        finally:
            if keep is None: os.environ.pop("HOME", None)
            else: os.environ["HOME"] = keep
        self.assertEqual(rec["items"][:4], ["3.99 (main)", "python3=~/.pyenv/shims/python3 Python 3.99", "TMPDIR=<TMPDIR>/", "ORACLE_LINT=/a\\tb\\x1b[31m\\udcff"])
        self.assertEqual(len(rec["items"][4]), M.FP_MAX_LEN); self.assertTrue(rec["items"][4].endswith("…（截斷）"))
        self.assertIsNone(M._fingerprint_problem(rec))
        many = M.fingerprint_record("\n".join("V%d=1" % i for i in range(M.FP_MAX_ITEMS + 5)))
        self.assertEqual(len(many["items"]), M.FP_MAX_ITEMS); self.assertEqual(many["items"][-1], "…（另有 6 項沒有記）"); self.assertIsNone(M._fingerprint_problem(many))
        with tempfile.TemporaryDirectory() as td:
            c = pathlib.Path(td) / "c.json"
            M.save_cache(c, {"k": ["killed", ""]}, rec)
            self.assertEqual(M.load_cache(c, with_fingerprint=True), ({"k": ["killed", ""]}, rec, None), "自己寫的指紋，自己的檢查要收")
            M.save_cache(c, {"k": ["killed", ""]})
            self.assertEqual(json.loads(c.read_text()), {"version": 1, "results": {"k": ["killed", ""]}}, "沒給指紋時檔案的形狀與以前相同")

    def test_mutation_cache_fingerprint_diff_names_the_items(self):
        """#91：兩份指紋差在哪幾項——同一項排在一起（bash 以路徑為身分、`名稱=值` 以名稱為身分），只在一邊出現的項目也列出來；
        遮掉本機路徑之後逐行相同、雜湊卻不同時，要說差異在被遮掉的部分，並列出被遮過的行。"""
        sys.path.insert(0, str(HERE)); import mutation_check as M
        a = ["3.13.5 (main)", "bash /opt/homebrew/bin/bash: GNU bash，版本 5.3.15(1)-release (aarch64-apple-darwin25.4.0)", "bash /bin/bash: GNU bash, version 3.2.57(1)-release (arm64-apple-darwin25)",
             "bash /opt/homebrew/bin/bash: GNU bash，版本 5.3.15(1)-release (aarch64-apple-darwin25.4.0)", "python3=/usr/local/bin/python3 Python 3.13.5", "yaml 6.0.2", "sandbox-exec=usable", "ORACLE_OLD=1", "TMPDIR=<TMPDIR>/"]
        en = "bash /opt/homebrew/bin/bash: GNU bash, version 5.3.15(1)-release (aarch64-apple-darwin25.4.0)"
        b = ["3.13.6 (main)", en, a[2], en, a[4], "no-yaml", a[6], "ORACLE_NEW=1", "TMPDIR="]
        self.assertEqual(M.fingerprint_diff(a, a), [])
        self.assertEqual(M.fingerprint_diff(a, b), [
            ("python（跑本工具的那一支）", ["3.13.5 (main)"], ["3.13.6 (main)"]),
            ("bash /opt/homebrew/bin/bash", [a[1], a[1]], [en, en]),          # #118 的那一次：候選清單裡的與 PATH 上的是同一支，兩行
            ("yaml", ["yaml 6.0.2"], ["no-yaml"]),
            ("ORACLE_NEW", [], ["ORACLE_NEW=1"]),
            ("TMPDIR", ["TMPDIR=<TMPDIR>/"], ["TMPDIR="]),
            ("ORACLE_OLD", ["ORACLE_OLD=1"], []),
        ])
        rec = lambda items, sha: {"sha256": sha * 64, "items": items}
        state, lines = M.fingerprint_report(rec(a, "a"), None, rec(b, "b"), "\n".join(b), True)
        self.assertEqual(state, "differs"); text = "\n".join(lines)
        self.assertIn("差在 6 項", lines[0])
        self.assertIn("  - 快取檔：" + a[1] + "\n  - 快取檔：" + a[1] + "\n    現在　：" + en + "\n    現在　：" + en, text)
        self.assertIn("  - 快取檔：（沒有這一項）\n    現在　：ORACLE_NEW=1", text); self.assertIn("  - 快取檔：ORACLE_OLD=1\n    現在　：（沒有這一項）", text)
        self.assertEqual(M.fingerprint_report(rec(a, "a"), None, rec(a, "a"), "\n".join(a), True)[0], "same")
        self.assertEqual(M.fingerprint_report(None, None, rec(a, "a"), "\n".join(a), True)[0], "missing")
        self.assertEqual(M.fingerprint_report(None, None, rec(a, "a"), "\n".join(a), False), ("none", []), "快取檔是空的或不存在：沒有東西可比，不印")
        state, lines = M.fingerprint_report(None, "形狀不對", rec(a, "a"), "\n".join(a), True)
        self.assertEqual(state, "invalid"); self.assertIn("形狀不對", lines[0])
        # 差異整個落在被遮掉的部分：兩個人的家目錄不同，遮過之後都是 `~`
        keep = os.environ.get("HOME")
        try:
            os.environ["HOME"] = "/x/alice"; t1 = "3.99\npython3=/x/alice/bin/python3 Python 3.99"; r1 = M.fingerprint_record(t1)
            os.environ["HOME"] = "/x/bob"; t2 = "3.99\npython3=/x/bob/bin/python3 Python 3.99"; r2 = M.fingerprint_record(t2)
            state, lines = M.fingerprint_report(r1, None, r2, t2, True)
        finally:
            if keep is None: os.environ.pop("HOME", None)
            else: os.environ["HOME"] = keep
        self.assertEqual(r1["items"], r2["items"]); self.assertNotEqual(r1["sha256"], r2["sha256"])
        self.assertEqual(state, "differs"); self.assertIn("逐行比對看不出", lines[0])
        self.assertIn("    python3=~/bin/python3 Python 3.99", lines, "被遮過的行要列出來，那是差異可能在的地方")

    def test_mutation_cache_run_says_which_fingerprint_item_changed(self):
        """#91、#118：環境指紋變了，整個快取都對不上，輸出只有「沿用 0 靶、重跑 N 靶」，看不出原因。現在一輪開頭（前置檢查之前）就印出快取檔記的與現在的
        差在哪一項，收尾在摘要旁邊再印一次；指紋相同時說相同；快取檔沒有記指紋（#91 之前寫的檔）時說沒有記，照樣沿用、不失敗、不為了補欄位改寫檔案。"""
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td); (td / "t.py").write_text("x = 1\n")
            M, run, cache = self._mutation_harness(td, [("靶一", "x = 1", "x = 'MUT'")], 'grep -q MUT "%s" && exit 1\nexit 0\n' % (td / "t.py"))
            keep = os.environ.get("ORACLE_LINT")
            try:
                os.environ["ORACLE_LINT"] = "/a/lint.sh"
                rc, out = run(); self.assertEqual(rc, 0, out)
                self.assertNotIn("環境指紋", out, "快取檔還不存在：沒有東西可比，不印")
                rc, out = run(); self.assertEqual(rc, 0, out)
                self.assertIn("沿用 1 靶", out); self.assertIn("快取檔記的環境指紋與現在的環境相同", out)
                os.environ["ORACLE_LINT"] = "/b/lint.sh"
                rc, out = run(); self.assertEqual(rc, 0, out)
                self.assertIn("沿用 0 靶、重跑 1 靶", out)
                block = "差在 1 項（鍵裡含指紋全文，所以快取檔裡的每一筆都對不上）：\n  - 快取檔：ORACLE_LINT=/a/lint.sh\n    現在　：ORACLE_LINT=/b/lint.sh\n"
                self.assertEqual(out.count(block), 2, "差異要印兩次：開頭與收尾（輸出：%s）" % out)
                self.assertLess(out.index(block), out.index("前置："), "第一次要在前置檢查之前——鍵全部對不上時，後面是分鐘量級的前置檢查與整輪重跑")
                self.assertGreater(out.rindex(block), out.index("快取：沿用 0 靶"), "第二次在摘要之後")
                self.assertEqual(json.loads(cache.read_text())["fingerprint"]["items"].count("ORACLE_LINT=/b/lint.sh"), 1, "重跑之後記的是這一輪的指紋")
                # #91 之前寫的檔：沒有指紋欄位
                doc = json.loads(cache.read_text()); del doc["fingerprint"]
                legacy = json.dumps(doc, ensure_ascii=False, indent=0, sort_keys=True) + "\n"; cache.write_text(legacy, encoding="utf-8")
                rc, out = run(); self.assertEqual(rc, 0, out)
                self.assertIn("快取檔沒有記環境指紋", out); self.assertIn("沿用 1 靶、重跑 0 靶", out, "沒有指紋欄位不影響沿用：沿用只看鍵")
                self.assertEqual(cache.read_text(encoding="utf-8"), legacy, "全部沿用的一輪不寫快取檔——不為了補指紋欄位改寫它")
                os.environ["ORACLE_LINT"] = "/c/lint.sh"
                rc, out = run(); self.assertEqual(rc, 0, out)
                self.assertEqual(out.count("快取檔沒有記環境指紋"), 2); self.assertIn("沿用 0 靶、重跑 1 靶", out)
                self.assertIn("ORACLE_LINT=/c/lint.sh", json.loads(cache.read_text())["fingerprint"]["items"], "有寫入的一輪把指紋記下")
                # 指紋欄位被改壞：說出來，結果照樣沿用
                doc = json.loads(cache.read_text()); doc["fingerprint"]["items"].append("x\x1b[2J"); cache.write_text(json.dumps(doc), encoding="utf-8")
                rc, out = run(); self.assertEqual(rc, 0, out)
                self.assertIn("環境指紋欄位不合規格", out); self.assertIn("沿用 1 靶", out); self.assertNotIn("\x1b", out, "不合規格的內容不得印出來")
            finally:
                if keep is None: os.environ.pop("ORACLE_LINT", None)
                else: os.environ["ORACLE_LINT"] = keep

    def test_mutation_explain_cache_only_computes_keys(self):
        """#91（做法出自 #118 的收尾）：要知道「會不會沿用」，以前只能實際跑——先等每個守備單位的基準驗證，鍵對不上時工具接著整輪重跑。
        `--explain-cache` 只算鍵：印現在的環境指紋、它與快取檔記的差在哪一項、每個守備單位有幾個靶的鍵在快取檔裡；
        不跑前置檢查、不跑任何靶、不寫快取檔（連不存在的快取檔也不建）。"""
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td); (td / "t.py").write_text("x = 1\ny = 2\n"); log = td / "calls.log"; log.write_text("")
            M, run, cache = self._mutation_harness(td, [("靶一", "x = 1", "x = 'MUT'"), ("靶二", "y = 2", "y = 'MUT'")],
                                                   'echo run >> "%s"\ngrep -q MUT "%s" && exit 1\nexit 0\n' % (log, td / "t.py"))
            keep = os.environ.get("ORACLE_LINT")
            try:
                os.environ["ORACLE_LINT"] = "/a/lint.sh"
                rc, out = run("--explain-cache"); self.assertEqual(rc, 0, out)
                self.assertFalse(cache.exists(), "--explain-cache 不建快取檔"); self.assertEqual(log.read_text(), "", "--explain-cache 不跑任何驗證指令")
                self.assertRegex(out, r"validate\s+2 / 0\n"); self.assertIn("  ORACLE_LINT=/a/lint.sh\n", out, "要印出現在的指紋全文")
                run("--only", "0"); n = len(log.read_text().split()); before = cache.read_bytes()
                rc, out = run("--explain-cache"); self.assertEqual(rc, 0, out)
                self.assertRegex(out, r"validate\s+2 / 1\n"); self.assertRegex(out, r"合計\s+2 / 1\n"); self.assertIn("與現在的環境相同", out)
                self.assertNotIn("前置：", out); self.assertNotIn("殺掉", out)
                rc, out = run("--explain-cache", "--only", "1"); self.assertRegex(out, r"validate\s+1 / 0\n", "--only 給了就只算那些靶")
                os.environ["ORACLE_LINT"] = "/b/lint.sh"
                rc, out = run("--explain-cache"); self.assertEqual(rc, 0, out)
                self.assertRegex(out, r"validate\s+2 / 0\n")
                self.assertIn("  - 快取檔：ORACLE_LINT=/a/lint.sh\n    現在　：ORACLE_LINT=/b/lint.sh\n", out)
                self.assertEqual(len(log.read_text().split()), n, "--explain-cache 不跑前置檢查、不跑靶"); self.assertEqual(cache.read_bytes(), before, "--explain-cache 不寫快取檔")
            finally:
                if keep is None: os.environ.pop("ORACLE_LINT", None)
                else: os.environ["ORACLE_LINT"] = keep

    # ── #109：缺平台工具而跳過的項目 ──────────────────────────────────────────────────────────
    _SKIP_89 = "↷ 第 89 項 注入傳輸矩陣：跳過（沒有 /bin/dash，或它在這裡跑不起來）"
    _SKIP_98 = "↷ 第 98 項 哨兵只經 fd 的 dash 路徑：跳過（沒有 /bin/dash，或它在這裡跑不起來）"

    def test_mutation_precheck_reports_items_skipped_for_a_missing_tool(self):
        """#109：`oracle_selfcheck.py` 缺平台工具時把那一項印成「跳過」、rc 仍是 0，基準驗證是綠的——`mutation_check` 先前完全看不到這件事。
        `precheck_suites` 收到 `skipped` dict 時要把每個守備單位被跳過的項目填進去；讀的是**完整** stdout（跳過的那幾行在輸出中段，後面還有幾千字），
        不是回傳給呼叫者的 2000 字尾巴。同一條指令的兩個守備單位都要列到；沒有跳過的不出現；回傳值（紅的清單）不變。"""
        sys.path.insert(0, str(HERE)); import mutation_check as M
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td)
            log = td / "calls.log"
            skip = td / "skip.sh"
            skip.write_text('#!/bin/sh\necho x >> "%s"\necho "✓ 第一項：rc=0"\necho "%s"\necho "%s"\ni=0; while [ $i -lt 120 ]; do echo "✓ 後面的項目 $i：rc=1（期待 1）、一段夠長的說明文字出現"; i=$((i+1)); done\n'
                            'echo "（2 項因為缺少平台工具而跳過——不算通過；\\`REQUIRES\\` 列出哪些）"\nexit 0\n' % (log, self._SKIP_89, self._SKIP_98))
            skip.chmod(0o755)
            plain = td / "plain.sh"; plain.write_text('#!/bin/sh\necho "↷ 歷史重抽：跳過（這裡不是 git 工作樹）"\necho "一行提到 跳過（沒有 的說明，但不是那個格式"\nexit 0\n'); plain.chmod(0o755)
            f = td / "a.py"; f.write_text("a\n")
            suites = {"oracle-inverted": (f, lambda: [str(skip)], td), "同一條指令": (f, lambda: [str(skip)], td), "validate": (f, lambda: [str(plain)], td)}
            skipped = {}
            self.assertEqual(M.precheck_suites(suites, skipped), [], "跳過不是紅：回傳的失敗清單不變")
            want = [(89, "注入傳輸矩陣", "/bin/dash"), (98, "哨兵只經 fd 的 dash 路徑", "/bin/dash")]
            self.assertEqual(skipped, {"oracle-inverted": want, "同一條指令": want},
                             "被跳過的項目要逐個守備單位列出（項次、說明、缺的工具）；別種『↷』行（例如歷史重抽）與沒有跳過的守備單位不算")
            self.assertEqual(log.read_text().split(), ["x"], "同指令仍然只跑一次")
            self.assertEqual(M.precheck_suites(suites), [], "不給 skipped 時照舊（既有呼叫者）")
            self.assertEqual(M.skipped_items("沒有跳過的輸出\n✓ 一項\n"), [])
            self.assertEqual(M.skip_notice({}), [], "沒有跳過就沒有告示")
            notice = "\n".join(M.skip_notice({"oracle-inverted": want}, {"validate"}, {"oracle-inverted": 3}))
            for piece in ("守備單位 `oracle-inverted`（這一輪沒有選到它的靶）：第 89、98 項被跳過，缺 /bin/dash", "第 98 項（缺 /bin/dash）：哨兵只經 fd 的 dash 路徑",
                          "跳過不算通過", "不能**與有這些工具的平台的結果互相比較", "不寫進快取檔", "`oracle-inverted` 3 筆"):
                self.assertIn(piece, notice)

    def _two_suite_harness(self, td):
        """#109 的樁：兩個守備單位各一個靶。`oracle-inverted` 的驗證指令在 `td/no-dash` 存在時印兩行「跳過」（rc 不變）；那個旗標檔不在任何鍵裡，
        與真實情況相同（指紋沒有記 `/bin/dash` 在不在）。"""
        import contextlib, io
        sys.path.insert(0, str(HERE)); import mutation_check as M
        (td / "t.py").write_text("x = 1\n"); (td / "u.py").write_text("y = 1\n")
        chk = td / "chk.sh"; chk.write_text('#!/bin/sh\ngrep -q MUT "%s" && exit 1\nexit 0\n' % (td / "t.py")); chk.chmod(0o755)
        chk2 = td / "chk2.sh"
        chk2.write_text('#!/bin/sh\nif [ -f "%s" ]; then echo "%s"; echo "%s"; fi\ngrep -q MUT "%s" && { echo "✗ 第 3 項"; exit 1; }\nexit 0\n' % (td / "no-dash", self._SKIP_89, self._SKIP_98, td / "u.py"))
        chk2.chmod(0o755)
        suites = {"validate": (td / "t.py", lambda: [str(chk)], td), "oracle-inverted": (td / "u.py", lambda: [str(chk2)], td)}
        muts = [("靶一", "x = 1", "x = 'MUT'"), ("靶二", "y = 1", "y = 'MUT'", "oracle-inverted")]
        cache = td / "cache.json"
        def run(*extra):
            keep = (M.SUITES, M.MUTATIONS, M.SUITE_INPUTS, sys.argv)
            buf = io.StringIO()
            try:
                M.SUITES, M.MUTATIONS, M.SUITE_INPUTS = suites, muts, {"validate": [(td, ["chk.sh"])], "oracle-inverted": [(td, ["chk2.sh"])]}
                sys.argv = ["mutation_check.py", "--cache", str(cache), *extra]
                with contextlib.redirect_stdout(buf):
                    rc = M.main()
            finally:
                M.SUITES, M.MUTATIONS, M.SUITE_INPUTS, sys.argv = keep
            return rc, buf.getvalue()
        return M, run, cache

    def test_mutation_run_names_skipped_items_and_keeps_their_results_out_of_the_cache(self):
        """#109：守備單位的基準驗證有項目因為缺平台工具被跳過時，一輪量測要（一）在輸出裡點名是哪個守備單位的第幾項、缺哪個工具，並說明結果不能與有那個工具的平台比較——
        前置檢查之後印一次、收尾再印一次；（二）那個守備單位這一輪新量到的結果**不寫進快取檔**（別的守備單位照常寫）。鍵相同的既有條目照常沿用，檔案不因此被改寫。"""
        import json
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td)
            M, run, cache = self._two_suite_harness(td)
            (td / "no-dash").write_text("")
            rc, out = run()
            self.assertEqual(rc, 0, out); self.assertIn("殺掉 2", out)
            head = "守備單位 `oracle-inverted`：第 89、98 項被跳過，缺 /bin/dash"
            self.assertEqual(out.count(head), 2, "告示要印兩次：前置檢查之後、收尾摘要旁（輸出：%s）" % out)
            self.assertLess(out.index(head), out.index("殺掉 靶一") if "殺掉 靶一" in out else out.index("靶一"), "第一次要在跑靶之前")
            self.assertGreater(out.rindex(head), out.index("快取：沿用"), "第二次要在收尾摘要之後")
            for piece in ("跳過不算通過", "不能**與有這些工具的平台的結果互相比較", "不寫進快取檔", "沒有寫進快取檔的結果：`oracle-inverted` 1 筆"):
                self.assertIn(piece, out)
            self.assertNotIn("`validate`", out.split("⚠ 缺少平台工具", 1)[1].split("\n  這些守備單位", 1)[0], "沒有跳過的守備單位不點名")
            stored = json.loads(cache.read_text())["results"]
            self.assertEqual(len(stored), 1, "只有沒被跳過的守備單位的結果進快取（%r）" % stored)
            rc, out = run()
            self.assertIn("快取：沿用 1 靶、重跑 1 靶", out, "被跳過的守備單位的靶沒有進快取，下一輪重跑")
            self.assertEqual(len(json.loads(cache.read_text())["results"]), 1)
            # --only 只選到被跳過的守備單位的靶：新結果全部沒寫，快取檔一個位元組都不動
            before = cache.read_bytes()
            rc, out = run("--only", "1")
            self.assertEqual(rc, 0, out); self.assertIn("RESULT\t1\tkilled", out); self.assertEqual(out.count(head), 2)
            self.assertEqual(cache.read_bytes(), before)
            # --no-cache 也一樣不寫那個守備單位
            rc, out = run("--no-cache")
            self.assertEqual(len(json.loads(cache.read_text())["results"]), 1); self.assertEqual(out.count(head), 2)
            # 工具有了（不再跳過）：沒有告示，兩個守備單位都進快取
            (td / "no-dash").unlink()
            rc, out = run()
            self.assertEqual(rc, 0, out); self.assertNotIn("缺少平台工具", out); self.assertNotIn("被跳過", out)
            self.assertEqual(len(json.loads(cache.read_text())["results"]), 2)
            # 工具又沒了：鍵相同的既有條目照常沿用（讀的行為不變），告示照印，檔案不被改寫
            (td / "no-dash").write_text("")
            before = cache.read_bytes()
            rc, out = run()
            self.assertIn("快取：沿用 2 靶、重跑 0 靶", out); self.assertEqual(out.count(head), 2)
            self.assertNotIn("沒有寫進快取檔的結果", out, "這一輪沒有新結果被擋下，不印那一行")
            self.assertEqual(cache.read_bytes(), before)
            # 選到的靶都不屬於被跳過的守備單位：仍然點名，並標明這一輪沒有選到它的靶
            rc, out = run("--only", "0")
            self.assertIn("守備單位 `oracle-inverted`（這一輪沒有選到它的靶）：第 89、98 項被跳過", out)

    def test_mutation_skip_line_matches_what_oracle_selfcheck_prints(self):
        """#109：`mutation_check.SKIP_RE` 讀的是 `oracle_selfcheck.py` 的 `main()` 印的那一行，兩邊各寫一份字樣，這條把它們接起來。
        這台機器有 `/bin/dash`，所以不拿掉 dash，而是把 `REQUIRES` 裡 dash 的需求指到一個不存在的路徑（真的 `tool_usable`、真的 `main()` 迴圈），
        神諭本身以樁取代（`run_check` 被呼叫就記下是哪些探針）：三張 dash 探針所屬的項目恰好被跳過、沒有被執行，而且 `SKIP_RE` 讀回的項次與工具正確。
        同時釘住 `REQUIRES` 列著那三張探針——拿掉任一張，那一項在沒有 dash 的平台上會判紅而不是跳過。"""
        import json
        sys.path.insert(0, str(HERE)); import mutation_check as M
        driver = r"""
import json, pathlib, sys
sys.path.insert(0, sys.argv[1])
import oracle_selfcheck as S
dash = sorted(n for n, t in S.REQUIRES.items() if t == "/bin/dash")
S.REQUIRES = {n: ("/nonexistent-for-test/dash" if t == "/bin/dash" else "/nonexistent-for-test/other") for n, t in S.REQUIRES.items()}
ran = []
def fake_run_check(extra, files, mut):
    ran.extend(pathlib.Path(f).name for f in files)
    return None, "測試樁：不跑神諭"
S.run_check = fake_run_check
for name in ("matcher_problems", "sentinel_manifest_problems_real", "xrun_probe_problems_real", "payload_history_problems_real", "target_fulfillment_problems_real"):
    setattr(S, name, lambda: [])
S.doc_count_mismatch = lambda: None
sys.argv = ["oracle_selfcheck.py"]
rc = S.main()
items = {n: [i for i, c in enumerate(S.CHECKS, 1) if any(pathlib.Path(f).name == n for f in c[2])] for n in dash}
print("JSON " + json.dumps({"rc": rc, "dash": dash, "items": items, "ran": sorted(set(ran)), "total": len(S.CHECKS)}))
"""
        r = subprocess.run([sys.executable, "-c", driver, str(M.SELFCHECK.parent)], capture_output=True, text=True, timeout=300)
        self.assertTrue(r.stdout.strip(), r.stderr)
        info = json.loads(r.stdout.strip().splitlines()[-1].split("JSON ", 1)[1])
        self.assertEqual(info["dash"], ["injection-5b5a46d-wins.yml", "injection-sentinel-dash-fd-only.yml", "injection-transport-matrix.yml"],
                         "REQUIRES 要列著這三張以絕對路徑呼叫 /bin/dash 的探針")
        dash_items = sorted(i for v in info["items"].values() for i in v)
        self.assertEqual(dash_items, [89, 98, 100], "三張 dash 探針各屬於一項（項次改了的話，REQUIRES 旁的註解與 CHANGELOG 的項次也要改）")
        got = M.skipped_items(r.stdout)
        self.assertEqual([(n, t) for n, _w, t in got if t == "/nonexistent-for-test/dash"], [(n, "/nonexistent-for-test/dash") for n in dash_items],
                         "SKIP_RE 要從 oracle_selfcheck 真正印出的行讀回項次與缺的工具（輸出：%s）" % r.stdout[-1500:])
        self.assertTrue(all(what for _n, what, _t in got), "每一項的說明都讀得到")
        self.assertEqual(sorted(set(info["ran"]) & set(info["dash"])), [], "被跳過的項目不能被執行")
        self.assertIn("（%d 項因為缺少平台工具而跳過" % len(got), r.stdout, "SKIP_RE 讀到的項數與 oracle_selfcheck 自己數的相同")
        self.assertEqual(info["rc"], 1, "其餘項目由樁回報失敗，rc=1（證明迴圈真的跑過沒被跳過的項目）")
        self.assertGreater(len(set(info["ran"])), 50)

    # ── #119：`oracle-inverted` 的靶先跑說明點名的項目 ──

    _FAKE_SELFCHECK = r"""
import json, pathlib, sys
td = pathlib.Path(__file__).resolve().parent
mut = "MUT" in (td / "u.py").read_text()
args = sys.argv[1:]
if args == ["--list"]:
    print(json.dumps([["grp", ["稱呼 組"], "一組檢查"], ["7", ["probe-seven"], "第七項：量超時"], ["8", [], "第八項"], ["9", ["--selftest-nine"], "第九項"]]))
    sys.exit(0)
before = (td / "calls.log").read_text()
with open(td / "calls.log", "a") as f:
    f.write(("突變 " if mut else "原樣 ") + (args[1] if args[:1] == ["--only"] else "整套") + "\n")
rules = json.loads((td / "rules.json").read_text())
busy = mut or "突變" in before
def is_red(rule):
    return {"mut": mut, "busy": busy, "once": mut and before.count("突變") == 0, "stops": busy and before.count("突變") < 2}.get(rule, False)
if is_red(rules.get("沒跑完")):
    print("Traceback：沒跑完"); sys.exit(1)
red = [i for i in (args[1].split(",") if args[:1] == ["--only"] else ["grp", "7", "8", "9"]) if is_red(rules.get(i))]
for i in red:
    print("✗ 第 %s 項的失敗訊息" % i)
for i in rules:
    if rules[i] == "skip" and mut:
        red.append(i)
    elif rules[i] == "then-skip" and mut and "突變" not in before:
        red.append(i)
    elif (rules[i] == "skip" or rules[i] == "then-skip" and mut) and args == ["--only", i]:
        print("↷ 第 %s 項 樁：跳過（沒有 /no-such-tool，或它在這裡跑不起來）" % i)
if red:
    print("（紅的項目 %d 個：%s）" % (len(red), "、".join(red)))
sys.exit(1 if red else 0)
"""

    def _item_suite_harness(self, td, desc):
        """`oracle-inverted` 守備單位的樁：一個靶（說明是 `desc`）、一支收 `--list`／`--only` 的假 selfcheck。`rules.json` 決定哪一項紅：`"mut"` 突變時紅；
        `"busy"` 前置檢查之後不論哪一棵樹都紅（負載上來了）；`"once"` 只在突變體的第一次執行紅；`"stops"` 同 `"busy"`，但突變體跑過第二次之後就不紅了；`"skip"` 突變時紅、對照時因為缺工具被跳過（rc=0）；`"then-skip"` 突變體第一次紅、對照綠、再跑那一次被跳過；鍵是「沒跑完」時，那一次印不出紅的項目就結束。
        回 `(run, calls)`：`run(rules, *旗標)` 跑一輪 `main()`（快取檔每次都是新的，除非給 `cache=` 檔名），`calls()` 是前置檢查之後的每一次執行（哪一棵樹、哪些項目）。"""
        import contextlib, io, json
        sys.path.insert(0, str(HERE)); import mutation_check as M
        (td / "u.py").write_text("y = 1\n")
        chk = td / "chk.py"; chk.write_text(self._FAKE_SELFCHECK, encoding="utf-8")
        suites = {"oracle-inverted": (td / "u.py", lambda: [sys.executable, str(chk)], td)}
        log, seq = td / "calls.log", iter(range(1000))
        def run(rules, *extra, cache=None):
            (td / "rules.json").write_text(json.dumps(rules)); log.write_text("")
            keep = (M.SUITES, M.MUTATIONS, M.SUITE_INPUTS, sys.argv)
            buf = io.StringIO()
            try:
                M.SUITES, M.MUTATIONS, M.SUITE_INPUTS = suites, [(desc, "y = 1", "y = 'MUT'", "oracle-inverted")], {"oracle-inverted": [(td, ["chk.py"])]}
                sys.argv = ["mutation_check.py", "--cache", str(td / (cache or "cache-%d.json" % next(seq))), *extra]
                with contextlib.redirect_stdout(buf):
                    rc = M.main()
            finally:
                M.SUITES, M.MUTATIONS, M.SUITE_INPUTS, sys.argv = keep
            self.assertEqual((td / "u.py").read_text(), "y = 1\n", "跑完之後被突變的檔要還原")
            return rc, buf.getvalue()
        def calls():
            lines = log.read_text().splitlines()
            self.assertEqual(lines[:1], ["原樣 整套"], "第一次是前置檢查：未突變的整套")
            return lines[1:]
        return run, calls

    def test_mutation_named_items_reads_the_killer_from_the_description(self):
        """#119：從靶的說明讀出點名的殺手項目。三種寫法各讀得到（編號、項目的稱呼、引號裡的說明片段）；只看第一個 `→` 之後；讀不到就是空清單（照舊跑整套）。"""
        sys.path.insert(0, str(HERE)); import mutation_check as M
        rows = [("fulfil", ["逐目標履行"], "逐目標履行"), ("1", ["mustfail-wrong-reason"], "must-fail 探針的理由比對"), ("7", ["audit-x"], "已觀察到外流而分類失敗、沒有類別宣告"),
                ("44", ["--selftest-aud"], "稽核檔解析"), ("49", ["audit-x-long"], "神諭不卡住，判量不到（儀器不可信）"), ("77", [], "通道上限的網")]
        for desc, want in (("oracle: 甲（R37 → test/oracle_selfcheck.py 第 1 項）", ["1"]),
                           ("oracle: 乙（R51 → selfcheck 77 釘住通道名）", ["77"]),
                           ("oracle: 乙（R51 → selfcheck 77、49）", ["49", "77"]),
                           ("oracle: 乙（R53 → R56 起 selfcheck 1 與 77 的 P 格）", ["1", "77"]),
                           ("oracle: 丙（R48 → `--selftest-aud`、逐目標履行檢查）", ["fulfil", "44"]),
                           ("oracle: 丁（R50 → audit-x，呼叫點 judge）", ["7"]),
                           ("oracle: 戊（R39 → oracle_selfcheck「已觀察到外流而分類失敗…」）", ["7"]),
                           ("oracle: 分類失敗退回「量不到」（R39 → oracle_selfcheck「已觀察到外流而分類失敗、沒有類別宣告」）", ["7"]),
                           ("oracle: 項次改了、說明沒跟著改（→ selfcheck 999）", []),
                           ("oracle: 沒有點名（R40 → 同上）", []),
                           ("oracle: selfcheck 77 在箭頭前面", [])):
            self.assertEqual(M.named_items(desc, rows), want, desc)
        self.assertEqual(M.named_items("oracle: 甲（→ selfcheck 1）", []), [], "沒有項目表就沒有點名")

    def test_mutation_every_oracle_inverted_target_names_an_existing_item(self):
        """#119：每一個 `oracle-inverted` 靶的說明都點得出至少一個存在的項目，寫著「selfcheck N、M」的每個項次都存在。點不出來不影響判定（會跑整套），但每一靶多花一整套的時間；
        探針改名、項次刪掉而說明沒跟著改時，這一條會紅。它**看不出**項次整批位移（在 `CHECKS` 中間插一項）：號碼還在，只是指到別項——那時判定不變，只是慢。"""
        sys.path.insert(0, str(HERE)); import mutation_check as M
        if not M.SELFCHECK.is_file():
            self.skipTest("非 monorepo 佈局，沒有 oracle_selfcheck.py")
        _f, cmd, cwd = M.SUITES["oracle-inverted"]
        rows = M.suite_items(cmd(), cwd)
        self.assertGreater(len(rows), 100, "--list 讀不到項目表")
        keys = {r[0] for r in rows}
        targets = [e[0] for e in M.MUTATIONS if M.suite_of(e) == "oracle-inverted"]
        self.assertGreater(len(targets), 100)
        self.assertEqual([d for d in targets if not M.named_items(d, rows)], [], "這些靶的說明沒有點名任何一個存在的項目")
        self.assertEqual([(n, d) for d in targets for m in re.finditer(r"selfcheck(?:\.py)?\s*(?:第\s*)?(\d+(?:\s*[、／與]\s*\d+)*)", d) for n in re.findall(r"\d+", m.group(1)) if n not in keys], [], "說明寫的項次不存在")

    def test_mutation_oracle_inverted_runs_the_named_items_first(self):
        """#119：被殺的靶先前也要把整套跑完。點名的項目紅了就判殺，不跑整套；沒紅才跑整套，由整套決定，所以說明點錯時該殺的照樣殺、該存活的照樣存活。
        `--no-cache`（發版前的量測）一律跑整套，證據是整套的；兩種跑法的判定相同。"""
        with tempfile.TemporaryDirectory() as td:
            run, calls = self._item_suite_harness(pathlib.Path(td), "神諭的靶（R51 → selfcheck 8、probe-seven）")
            rc, out = run({"8": "mut", "9": "mut"})
            self.assertEqual(rc, 0, out); self.assertIn("殺掉 1 / 存活 0", out)
            self.assertNotIn("突變 整套", calls(), "點名的項目紅了就不跑整套")
            self.assertEqual(calls()[0], "突變 7,8", "先只跑點名的項目")
            self.assertIn("只跑了點名的 7、8", out); self.assertIn("第 8 項的失敗訊息", out); self.assertNotIn("第 9 項的失敗訊息", out)
            rc, out = run({"9": "mut"})
            self.assertIn("殺掉 1 / 存活 0", out, "點名的項目沒紅、整套裡別的項目紅：照樣是殺掉")
            self.assertEqual(calls()[:2], ["突變 7,8", "突變 整套"])
            self.assertIn("點名的 7、8 沒有殺掉它，跑了整套", out, "說明點錯了要看得出來"); self.assertIn("第 9 項的失敗訊息", out)
            rc, out = run({})
            self.assertIn("殺掉 0 / 存活 1", out, "整套全綠才是存活"); self.assertEqual(calls(), ["突變 7,8", "突變 整套"])
            for rules, want in (({"8": "mut", "9": "mut"}, "殺掉 1 / 存活 0"), ({"9": "mut"}, "殺掉 1 / 存活 0"), ({}, "殺掉 0 / 存活 1")):
                rc, out = run(rules, "--no-cache")
                self.assertIn(want, out, "--no-cache 的判定要與先跑點名的項目時相同（%r）" % rules)
                self.assertEqual(calls()[0], "突變 整套", "--no-cache 不先跑點名的項目")
            self.assertNotIn("點名的", out)
        with tempfile.TemporaryDirectory() as td:
            run, calls = self._item_suite_harness(pathlib.Path(td), "沒有點名的靶（R40 → 同上）")
            rc, out = run({"9": "mut"})
            self.assertIn("殺掉 1 / 存活 0", out); self.assertEqual(calls()[0], "突變 整套", "沒有點名就照舊跑整套")

    def test_mutation_kill_must_be_attributable_to_the_mutation(self):
        """#120：selfcheck 有項目會因為環境（高負載時的步驟逾時）而紅，先前任何一項紅都記成殺掉。紅的項目要在未突變的樹上是綠的、在突變體上再跑一次仍然紅，才算殺；
        環境造成的紅分不出來時是「靶壞」（rc=1、不進快取），重跑就綠的不算殺。旁邊有真的殺手時照樣是殺掉。證據列出全部紅的代號。"""
        import json
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td)
            run, calls = self._item_suite_harness(td, "神諭的靶（R51 → selfcheck 8）")
            def cached():
                f = max(td.glob("cache-*.json"), key=lambda q: int(q.stem.split("-")[1]), default=None)
                return list(json.loads(f.read_text())["results"].values()) if f else []
            # 殺掉：突變體紅 → 未突變綠 → 突變體再跑仍紅；對照與重跑都只跑那一項
            rc, out = run({"8": "mut"})
            self.assertEqual((rc, calls()), (0, ["突變 8", "原樣 8", "突變 8"]), out)
            self.assertIn("殺掉 1", out); self.assertIn("8 未突變時綠、突變後兩次都紅", out)
            # 只有環境造成的紅：不是殺掉，也不說它存活
            rc, out = run({"9": "busy"})
            self.assertEqual((rc, calls()), (1, ["突變 8", "突變 整套", "原樣 9"]), out)
            self.assertIn("殺掉 0 / 存活 0 / 預期存活 0 / 靶壞 1", out); self.assertIn("判不出來：9 在突變體上紅", out)
            self.assertFalse((td / "cache-1.json").exists() and json.loads((td / "cache-1.json").read_text())["results"], "判不出來的結果不進快取")
            # 點名的項目因環境而紅：不能直接判殺
            rc, out = run({"8": "busy"})
            self.assertEqual(calls(), ["突變 8", "原樣 8", "突變 整套", "原樣 8"]); self.assertIn("靶壞 1", out)
            # 環境的紅旁邊有真的殺手：殺掉，歸因到真的那一項，全部紅的都列出來
            for extra, head in (((), ["突變 8", "突變 整套"]), (("--no-cache",), ["突變 整套"])):
                rc, out = run({"grp": "busy", "7": "busy", "9": "mut"}, *extra)
                self.assertEqual((rc, calls()), (0, head + ["原樣 grp", "原樣 7", "原樣 9", "突變 9"]), out)
                self.assertIn("殺掉 1", out); self.assertIn("紅 grp、7、9；9 未突變時綠", out); self.assertIn("第 9 項的失敗訊息", out)
                self.assertEqual([k for k, _why in cached()], ["killed"]); self.assertIn("紅 grp、7、9；", cached()[0][1])
            # 紅過一次、重跑就綠：每一項都在這個突變體上綠過，是存活
            rc, out = run({"9": "once"}, "--no-cache")
            self.assertEqual(calls(), ["突變 整套", "原樣 9", "突變 9"])
            self.assertIn("殺掉 0 / 存活 1", out); self.assertIn("9 紅過一次，單獨重跑沒有再紅", out)
            # 負載要到對照跑完之後才下降：對照也紅，停在判不出來，不會因為那一項平常是綠的就算殺掉
            rc, out = run({"9": "stops"}, "--no-cache")
            self.assertIn("靶壞 1", out); self.assertEqual(calls(), ["突變 整套", "原樣 9"])
            # 對照被跳過（`sandbox-exec` 的可用性檢查在高負載下會逾時）：rc=0 但沒有量到，不能當成對照是綠的
            rc, out = run({"8": "skip"}, "--no-cache")
            self.assertEqual((rc, calls()), (1, ["突變 整套", "原樣 8"]), out); self.assertIn("靶壞 1", out)
            # 整套沒跑完、沒有列出紅的項目：以整套為單位做同一件事
            rc, out = run({"沒跑完": "mut"}, "--no-cache")
            self.assertEqual((rc, calls()), (0, ["突變 整套", "原樣 整套", "突變 整套"]), out); self.assertIn("殺掉 1", out)
            rc, out = run({"沒跑完": "busy"})
            self.assertEqual((rc, calls()), (1, ["突變 8", "突變 整套", "原樣 整套"]), "點名的項目沒跑完不是紅；整套在未突變的樹上也沒跑完是環境")
            self.assertIn("靶壞 1", out)
            # 對照比的是「有沒有跑完」，不是「是不是全綠」：對照跑完了、只有負載造成的別項紅，突變體兩次都沒跑完就是突變造成的
            rc, out = run({"沒跑完": "mut", "7": "busy"}, "--no-cache")
            self.assertEqual((rc, calls()), (0, ["突變 整套", "原樣 整套", "突變 整套"]), out); self.assertIn("殺掉 1", out)
            # 只有第一次沒跑完、重跑時跑完了：看重跑那一次列出的紅項，逐項歸因；只有負載造成的紅就不能算殺
            rc, out = run({"沒跑完": "once", "9": "mut"}, "--no-cache")
            self.assertEqual((rc, calls()), (0, ["突變 整套", "原樣 整套", "突變 整套", "原樣 9", "突變 9"]), out); self.assertIn("9 未突變時綠、突變後兩次都紅", out)
            rc, out = run({"沒跑完": "once", "9": "busy"}, "--no-cache")
            self.assertEqual((rc, calls()), (1, ["突變 整套", "原樣 整套", "突變 整套", "原樣 9"]), out); self.assertIn("靶壞 1", out)
            rc, out = run({"沒跑完": "once"}, "--no-cache")
            self.assertEqual((rc, calls()), (0, ["突變 整套", "原樣 整套", "突變 整套"]), out); self.assertIn("存活 1", out)
            # 重跑那一次被跳過：判不出來，原因要寫對（對照是綠的）
            rc, out = run({"8": "then-skip"}, "--no-cache")
            self.assertEqual((rc, calls()), (1, ["突變 整套", "原樣 8", "突變 8"]), out)
            self.assertIn("8 在突變體上紅，但再跑一次時沒有量到", out); self.assertNotIn("未突變的樹上現在也不是綠的", out)

    def test_mutation_unclear_target_drops_its_cached_result_and_survivors_say_why(self):
        """#120：判不出來的靶，快取檔裡同一個鍵的舊結果要一起拿掉——留著的話，照訊息重跑會直接沿用「殺掉」、rc=0。紅過一次的存活，收尾的清單要附原因。"""
        import json
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td)
            run, calls = self._item_suite_harness(td, "神諭的靶（R51 → selfcheck 8）")
            rc, out = run({"8": "mut"}, cache="same.json")
            self.assertIn("殺掉 1", out); self.assertEqual(len(json.loads((td / "same.json").read_text())["results"]), 1)
            rc, out = run({"8": "busy"}, "--no-cache", cache="same.json")
            self.assertEqual(rc, 1, out); self.assertEqual(json.loads((td / "same.json").read_text())["results"], {})
            rc, out = run({"8": "busy"}, cache="same.json")
            self.assertEqual(rc, 1, out); self.assertNotIn("沿用 殺掉", out)
            rc, out = run({"9": "once"}, "--no-cache")
            tail = out[out.index("\n存活（"):]
            self.assertIn("9 紅過一次，單獨重跑沒有再紅", tail)
            rc, out = run({"8": "once"})     # 紅過一次的是點名的項目、接著整套全綠：原因同樣要留下來
            self.assertIn("存活 1", out); self.assertIn("8 紅過一次，單獨重跑沒有再紅", out[out.index("\n存活（"):])

    def test_mutation_red_from_a_full_disk_is_not_a_kill(self):
        """#163：硬碟寫滿時驗證指令會紅，先前記成殺掉、寫進快取。現在輸出裡有「沒有空間」的錯誤，或跑完時可用空間低於門檻，就是「靶壞」：rc=1、不進快取。逐項歸因的守備單位與其他的都一樣。"""
        import collections, contextlib, io, json
        sys.path.insert(0, str(HERE)); import mutation_check as M
        for text, want in (("cp: x: No space left on device", True), ("OSError: [Errno 28] 沒有空間", True), ("write: ENOSPC", True), ("Disk quota exceeded", True), ("AssertionError: 28", False), ("", False)):
            self.assertEqual(bool(M.disk_trouble(text, [HERE])), want, text)
        usage, real = collections.namedtuple("U", "total used free"), M.shutil.disk_usage
        try:
            M.shutil.disk_usage = lambda p: usage(1 << 40, 1, M.MIN_FREE - (1 if str(p) == "b" else 0))
            self.assertEqual(M.disk_trouble("", ["a"]), "", "剛好在門檻上不算")
            self.assertIn("可用空間只剩 1023 MB", M.disk_trouble("", ["a", "b"]), "任何一個會寫的地方不夠就算")
            M.shutil.disk_usage = lambda p: usage(800 << 20, 1, (40 << 20) - (1 if str(p) == "b" else 0))
            self.assertEqual(M.disk_trouble("", ["a"]), "", "總共不到 1 GiB 的檔案系統永遠到不了 1 GiB，門檻是總容量的二十分之一")
            self.assertIn("可用空間只剩 39 MB", M.disk_trouble("", ["b"]))
        finally:
            M.shutil.disk_usage = real
        with tempfile.TemporaryDirectory() as td:
            td = pathlib.Path(td)
            def cached(name):
                return list(json.loads((td / name).read_text())["results"].values())
            run, _calls = self._item_suite_harness(td, "神諭的靶（R51 → selfcheck 8）")
            low = lambda p: usage(1 << 40, 1, 0 if str(p) == tempfile.gettempdir() else 1 << 40)      # 只有暫存目錄滿了：會寫的地方不只 repo
            for disk, want, rc_want in ((real, "殺掉 1", 0), (low, "靶壞 1", 1)):
                try:
                    M.shutil.disk_usage = disk
                    rc, out = run({"8": "mut"}, cache="items.json")
                    self.assertEqual(rc, rc_want, out); self.assertIn(want, out)
                    if disk is low:
                        self.assertIn("磁碟空間不夠", out); self.assertEqual(cached("items.json"), [], "舊的「殺掉」也要拿掉")
                    (td / "items.json").unlink()
                    rc, out = run({}, cache="items.json")
                    self.assertEqual(rc, 0, out); self.assertIn("存活 1", out, "全綠的不受影響")
                finally:
                    M.shutil.disk_usage = real
                    (td / "items.json").unlink(missing_ok=True)
            # 其他守備單位（結束碼不是 0 就算殺的那一種）
            (td / "v.py").write_text("y = 1\n")
            chk = "import sys; s = open('v.py').read(); print(%r if 'MUT' in s else 'ok'); sys.exit('MUT' in s)"
            keep = (M.SUITES, M.MUTATIONS, M.SUITE_INPUTS, sys.argv)
            try:
                for n, (msg, want) in enumerate((("✗ 真的殺手", "殺掉 1"), ("✗ OSError: [Errno 28] No space left on device", "靶壞 1"))):
                    M.SUITES = {"validate": (td / "v.py", lambda: [sys.executable, "-c", chk % msg], td)}
                    M.MUTATIONS, M.SUITE_INPUTS = [("靶", "y = 1", "y = 'MUT'")], {"validate": [(td, ["v.py"])]}
                    sys.argv = ["mutation_check.py", "--cache", str(td / ("v%d.json" % n))]
                    buf = io.StringIO()
                    with contextlib.redirect_stdout(buf):
                        rc = M.main()
                    self.assertIn(want, buf.getvalue()); self.assertEqual((rc, [k for k, _w in cached("v%d.json" % n)]) if n == 0 else rc, (0, ["killed"]) if n == 0 else 1)
            finally:
                M.SUITES, M.MUTATIONS, M.SUITE_INPUTS, sys.argv = keep

    def test_mutation_copy_of_a_dead_worker_is_not_reused(self):
        """#163：worker 停在還原之前（磁碟滿了、被砍）時，它的副本裡有一個突變過或截斷的檔；下一個靶拿到同一份副本，別的守備單位會因為它而紅、記成殺掉。沒回報結果的副本要重新複製，複製失敗時那個靶是「靶壞」，不是卡住。"""
        import contextlib, io
        sys.path.insert(0, str(HERE)); import mutation_check as M
        state, copies = {}, []
        def fake_copy(root, d, **kw):
            copies.append(d)
            if len(copies) == 2:
                raise OSError(28, "No space left on device")
            state[d] = "乾淨"
        def fake_run(cmd, **kw):
            i, d = cmd[cmd.index("--only") + 1], next(q for q in state if str(q) in cmd[1])
            if i in ("0", "2"):                                   # 2：回報了結果，之後還原失敗（檔案截斷）——結果照收，副本不能留
                state[d] = "壞的"
                return subprocess.CompletedProcess(cmd, 1, "RESULT\t2\tkilled\n" if i == "2" else "", "OSError: [Errno 28]")
            return subprocess.CompletedProcess(cmd, 0, "RESULT\t%s\t%s\n" % (i, "survived" if state[d] == "乾淨" else "killed"), "")
        keep = (M.subprocess, M.shutil)
        try:
            M.subprocess = type("P", (), {"run": staticmethod(fake_run)}); M.shutil = type("H", (), {"copytree": staticmethod(fake_copy), "ignore_patterns": staticmethod(lambda *a: None), "rmtree": staticmethod(shutil.rmtree)})
            with contextlib.redirect_stdout(io.StringIO()):
                got = M.run_parallel([0, 1, 2, 3], 1)
        finally:
            M.subprocess, M.shutil = keep
        self.assertEqual([got[i][0] for i in range(4)], ["broken", "broken", "killed", "survived"], got)
        self.assertIn("沒有回報結果", got[0][1]); self.assertIn("建不起來", got[1][1]); self.assertEqual(len(copies), 4, "副本只在用過壞的之後重建")

    def test_mutation_parallel_workers_get_the_same_choice_of_items(self):
        """#119：要不要先跑點名的項目由 `--no-cache` 決定，而真正跑靶的是 `--jobs` 的 worker——父行程要把選擇傳下去，不然發版前的量測在平行時悄悄改成只跑點名的項目。"""
        import contextlib, io
        sys.path.insert(0, str(HERE)); import mutation_check as M
        seen = []
        def fake_run(cmd, **kw):
            seen.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, "RESULT\t%s\tsurvived\n" % cmd[cmd.index("--only") + 1], "")
        keep = (M.subprocess, M.shutil)
        try:
            M.subprocess = type("P", (), {"run": staticmethod(fake_run)}); M.shutil = type("H", (), {"copytree": staticmethod(lambda *a, **k: None), "ignore_patterns": staticmethod(lambda *a: None), "rmtree": staticmethod(shutil.rmtree)})
            for flag, want in ((True, False), (False, True)):
                with contextlib.redirect_stdout(io.StringIO()):
                    M.run_parallel([0], 1, named_first=flag)
                self.assertIn("--worker", seen[-1]); self.assertEqual("--no-cache" in seen[-1], want)
        finally:
            M.subprocess, M.shutil = keep
        # 上面只量 `run_parallel` 自己；`main()` 有沒有把 `--no-cache` 的選擇交給它，要經過 `main()` 才看得到。
        got, keep = [], (M.run_parallel, M.run_serial, M.precheck_ok, sys.argv)
        stub = lambda sel, *a, **kw: got.append(kw.get("named_first")) or {i: ("survived", "樁") for i in sel}
        try:
            M.run_parallel = M.run_serial = stub; M.precheck_ok = lambda skipped: True
            with tempfile.TemporaryDirectory() as td:
                for n, args in enumerate((["--jobs", "2"], ["--jobs", "2", "--no-cache"], [], ["--no-cache"])):
                    sys.argv = ["mutation_check.py", "--only", "0", "--cache", str(pathlib.Path(td) / ("%d.json" % n))] + args
                    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                        M.main()
        finally:
            M.run_parallel, M.run_serial, M.precheck_ok, sys.argv = keep
        self.assertEqual(got, [True, False, True, False], "main() 沒有把 `--no-cache` 的選擇交給 run_parallel／run_serial")

    def test_mutation_red_line_matches_what_oracle_selfcheck_prints(self):
        """#119：`mutation_check.RED_RE` 讀的是 `oracle_selfcheck.py` 印的「紅的項目」那一行，兩邊各寫一份字樣，這條把它們接起來：真的 `main()` 迴圈與真的 `CHECKS`，
        只有神諭與六組檢查以樁取代。`--only` 只跑點名的；全綠時沒有那一行；認不得的代號 rc=2、什麼都不跑。"""
        sys.path.insert(0, str(HERE)); import mutation_check as M
        driver = r"""
import sys
sys.path.insert(0, sys.argv[1])
import oracle_selfcheck as S
reds = set(sys.argv[2].split(","))
S.missing_tool = lambda files: None
numbers = {id(c[2]): str(n) for n, c in enumerate(S.CHECKS, 1)}
want = {str(n): c for n, c in enumerate(S.CHECKS, 1)}
def fake_run_check(extra, files, mut):
    n = numbers[id(files)]
    print("跑 " + n)
    return (None, "測試樁：紅") if n in reds else (want[n][3], "樁")
S.run_check = fake_run_check
S.text_ok = lambda w, out: True
for key, name in (("matcher", "matcher_problems"), ("manifest", "sentinel_manifest_problems_real"), ("xrun", "xrun_probe_problems_real"), ("history", "payload_history_problems_real"), ("fulfil", "target_fulfillment_problems_real")):
    setattr(S, name, lambda key=key: ["測試樁：紅"] if key in reds else [])
sys.argv = ["oracle_selfcheck.py"] + sys.argv[3:]
sys.exit(S.main())
"""
        def drive(reds, *args):
            r = subprocess.run([sys.executable, "-c", driver, str(M.SELFCHECK.parent), reds, *args], capture_output=True, text=True, timeout=300)
            return r.returncode, r.stdout, r.stdout.count("跑 ")
        rc, out, n = drive("71,manifest,7,8,9,10,11")
        self.assertEqual((rc, M.red_items(out)), (1, ["manifest", "7", "8", "9", "10", "11", "71"]), "紅的項目要全部列出、不截三條：%s" % out[-800:])
        self.assertGreater(n, 100, "不給 --only 就是整套")
        self.assertEqual((drive("")[0], M.red_items(drive("")[1])), (0, []))
        rc, out, n = drive("71", "--only", "71,44")
        self.assertEqual((rc, M.red_items(out), n), (1, ["71"], 2), out)
        rc, out, n = drive("71", "--only", "44,fulfil")
        self.assertEqual((rc, M.red_items(out), n), (0, [], 1), "沒點到的項目紅不紅不影響")
        rc, out, n = drive("71", "--only", "71,no-such-item")
        self.assertEqual((rc, M.red_items(out), n), (2, [], 0), "認不得的代號：rc=2，不是紅")
        self.assertEqual(M.red_items("（紅的項目 3 個：7、8）\n"), [], "項數對不上的行不採用")

    def test_sandbox_exec_state_distinguishes_five_states(self):
        """R62 Codex 預審 LOW：`_sandbox_exec_state` 的五個狀態各有直接的單元測試（前一版只驗『指紋裡有一行以 `sandbox-exec=` 開頭』，狀態對不對沒人看）。
        用假的 `sandbox-exec`（一支 shell 腳本）：不存在→`absent`；跑得起來（rc=0）→`usable`；跑了但失敗（rc≠0）→`unusable`；跑得比逾時久→`timeout`；存在但不可執行（`OSError`）→`error`。
        正常路徑給寬鬆的逾時（機器忙的時候新寫出的小腳本首次執行可能超過 1 秒）；只有逾時那一案用 1 秒。"""
        sys.path.insert(0, str(HERE)); import mutation_check as M
        with tempfile.TemporaryDirectory() as td:
            def fake(name, body, mode=0o755):
                q = pathlib.Path(td) / name
                q.parent.mkdir(exist_ok=True)
                q.write_text("#!/bin/sh\n" + body + "\n")
                q.chmod(mode)
                return str(q)
            for want, path, timeout in (("absent", str(pathlib.Path(td) / "missing" / "sandbox-exec"), 15),
                                        ("usable", fake("ok-sandbox-exec", "exit 0"), 15),
                                        ("unusable", fake("bad-sandbox-exec", "exit 1"), 15),
                                        ("timeout", fake("slow-sandbox-exec", "sleep 5"), 1),
                                        ("error", fake("noexec-sandbox-exec", "exit 0", mode=0o644), 15)):
                self.assertEqual(M._sandbox_exec_state(path, timeout=timeout), want, "假 sandbox-exec 應判 %s" % want)

    def test_mutation_cache_fingerprint_follows_every_oracle_env_var(self):
        """R51 DA（R52 C5）：神諭讀的每一個 `ORACLE_*` 環境變數都會改變判定，指紋就得記它——R50 新增的 `ORACLE_STREAM_CAP` 沒進指紋，
        在 export 了它的 shell 裡跑 `mutation_check.py`，`oracle-inverted` 的突變體會因儀器不可信 rc=1 被記成假「殺掉」，快取檔又進了版控。
        變數清單從 `oracle.py` 的原始碼讀（`mutation_check.oracle_env_names` 用 AST 掃所有 `ORACLE_*` 形狀的字串常數，不管怎麼讀它），不是這裡再寫一份；不符合『完整字串／bytes 常數且完全符合 `ORACLE_[A-Z0-9_]+`』的寫法（拼出來的、格式化出來的、經轉換的、小寫或含 `-`／`.` 的……）仍然看不到，測試擋不了（見 `oracle_env_names` 的 docstring；那裡的例子不是完整列舉；bytes 常數 R56 起收）。另外 `TMPDIR`、`TEMP`、`TMP` 也記進指紋（R58）：步驟的 cwd 與 stub 目錄走 `tempfile.gettempdir()`（依序看 `TMPDIR`、`TEMP`、`TMP`），所以三個都會改變它們的路徑；私有目錄放 `/tmp`，只在 `/tmp` 不可寫而退回預設暫存目錄時才受它們影響（那時路徑含不安全字元會讓神諭少跑帶字面路徑的 payload，沒有命中就判『量不到』；#97 之前是具名退出）。"""
        sys.path.insert(0, str(HERE)); import mutation_check as M
        # 名單的取法本身要涵蓋 `oracle.py` 讀環境變數的各種寫法（R52 宣稱查核 B、D 組：只認一種正規式時，`os.getenv(`／`os.environ[`／單引號／帶數字的名稱讀的變數兩邊都看不到）——
        # 改用 AST 掃**所有**長得像 `ORACLE_*` 的字串常數（不管怎麼讀它）；抓不到的是不符合『完整常數且完全符合 `ORACLE_[A-Z0-9_]+`』的寫法（見 `oracle_env_names` 的 docstring；例子不是完整列舉）〔R54 更正：前一版寫『唯一』〕。
        synthetic = ('import os\nfrom os import environ\n'
                     'a = os.environ.get("ORACLE_FOO")\nb = os.getenv("ORACLE_BAR", "x")\nc = os.environ["ORACLE_B4Z"]\n'
                     'd = os.environ.get( \'ORACLE_SQ\')\ne = environ.get("ORACLE_FROM")\nf = "ORACLE_" + "SPLIT"\ng = "not ORACLE_PROSE here"\n'
                     # R56（R55 logic LOW）：bytes 常數收；格式化出來的名字（f-string、`%`、`.format()`）AST 裡只有 `"ORACLE_"` 這個片段，抓不到（見 `oracle_env_names` 的 docstring；例子不是完整列舉）
                     'h = os.environb.get(b"ORACLE_BYTES")\ni = f"ORACLE_{x}"\nj = "ORACLE_%s" % x\nk = "ORACLE_{}".format(x)\n')
        self.assertEqual(M.oracle_env_names(synthetic), ["ORACLE_B4Z", "ORACLE_BAR", "ORACLE_BYTES", "ORACLE_FOO", "ORACLE_FROM", "ORACLE_SQ"])
        names = M.oracle_env_names(M.ORACLE.read_text(encoding="utf-8"))
        self.assertIn("ORACLE_LINT", names, "讀不到 oracle.py 的環境變數清單——這條測試的前提壞了")
        self.assertIn("ORACLE_STREAM_CAP", names, "讀不到 oracle.py 的環境變數清單——這條測試的前提壞了")
        for var in names:
            keep = os.environ.get(var)
            try:
                os.environ[var] = "/x/1"; a = M.tool_versions()
                os.environ[var] = "/x/2"; b = M.tool_versions()
            finally:
                if keep is None: os.environ.pop(var, None)
                else: os.environ[var] = keep
            self.assertNotEqual(a, b, "%s 不同，key 必須不同（神諭讀它，會改變判定）" % var)
        keep = os.environ.get("TMPDIR")
        try:
            os.environ["TMPDIR"] = "/x/1"; a = M.tool_versions()
            os.environ["TMPDIR"] = "/x/2"; b = M.tool_versions()
        finally:
            if keep is None: os.environ.pop("TMPDIR", None)
            else: os.environ["TMPDIR"] = keep
        self.assertNotEqual(a, b, "TMPDIR 不同，key 必須不同（步驟的 cwd 與 stub 目錄在它底下）")
        for name in ("TEMP", "TMP"):               # R58（R57 logic LOW／Codex 3）：TMPDIR 未設或不可用時，cwd 與 stub 目錄由 TEMP／TMP 決定
            keep2 = os.environ.get(name)
            try:
                os.environ[name] = "/x/1"; c = M.tool_versions()
                os.environ[name] = "/x/2"; d2 = M.tool_versions()
            finally:
                if keep2 is None: os.environ.pop(name, None)
                else: os.environ[name] = keep2
            self.assertNotEqual(c, d2, "%s 不同，key 必須不同（TMPDIR 未設時步驟的 cwd 與 stub 目錄由它決定）" % name)

    def test_mutation_cache_fingerprint_follows_the_oracles_bash_and_sh(self):
        """R41 verify 第 16 列：指紋記的是 PATH 上的 bash，神諭卻優先用 `/opt/homebrew/bin/bash`（`pick_bash`）；`/bin/sh` 記的是
        `realpath`，而 macOS 的 `/bin/sh` 是個轉接程式、realpath 恆為 `/bin/sh`——換了它實際執行的 shell，key 不變。"""
        sys.path.insert(0, str(HERE)); import mutation_check as M
        import ast
        src = (PACK.parent / "parallel-ai-agents" / "test" / "oracle.py").read_text(encoding="utf-8")
        fn = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == "pick_bash")
        loop = next(n for n in ast.walk(fn) if isinstance(n, ast.For))
        cands = {e.value for e in loop.iter.elts if isinstance(e, ast.Constant)}
        self.assertTrue(cands, "讀不到神諭 pick_bash 的候選路徑")
        self.assertLessEqual(cands, set(M.BASH_CANDIDATES), "指紋要涵蓋神諭可能選用的每一支 bash：%s" % sorted(cands))
        with tempfile.TemporaryDirectory() as td:
            fake = pathlib.Path(td) / "bash"
            keep = os.environ.get("PATH", "")
            try:
                os.environ["PATH"] = td + os.pathsep + keep
                fake.write_text("#!/bin/sh\necho 'GNU bash, version 9.1-fake-A'\n"); fake.chmod(0o755); a = M.tool_versions()
                fake.write_text("#!/bin/sh\necho 'GNU bash, version 9.2-fake-B'\n"); b = M.tool_versions()
            finally:
                os.environ["PATH"] = keep
        self.assertNotEqual(a, b, "PATH 上的 bash 換了版本，key 必須不同")
        self.assertIn("sh-runs=", M.tool_versions(), "`/bin/sh` 要記實際執行時自報的身分，不是 realpath")

    # 會隨訊息語系換字的假工具（#118）：照 gettext 的順序決定語言——有效語系是 `LC_ALL`、`LC_MESSAGES`、`LANG` 裡第一個非空的；
    # 有效語系不是 C／POSIX 時 `LANGUAGE` 優先。第一行在 zh_TW 下是翻譯過的字樣。
    _LOCALE_FAKE = ('#!/bin/sh\n'
                    'loc="${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}"\n'
                    'case "$loc" in C|POSIX|"") lang=C ;; *) lang="${LANGUAGE:-$loc}" ;; esac\n'
                    'case "$lang" in zh_TW*) echo "%(zh)s" ;; *) echo "%(en)s" ;; esac\n')
    _LOCALE_VARS = ("LANG", "LC_ALL", "LC_MESSAGES", "LANGUAGE")

    def _with_locale_fakes(self, body):
        """在 PATH 最前面放會隨語系換字的假 `bash` 與假 `python3`，把四個語系變數交給 `body(setloc, td)`；結束時還原環境。"""
        keep = {k: os.environ.get(k) for k in self._LOCALE_VARS + ("PATH",)}
        with tempfile.TemporaryDirectory() as td:
            for name, zh, en in (("bash", "GNU bash，版本 9.9.9(1)-release (fake-pc-none)", "GNU bash, version 9.9.9(1)-release (fake-pc-none)"),
                                 ("python3", "Python 版本 9.9.9", "Python 9.9.9")):
                f = pathlib.Path(td) / name
                f.write_text(self._LOCALE_FAKE % {"zh": zh, "en": en}, encoding="utf-8"); f.chmod(0o755)

            def setloc(**want):
                for k in self._LOCALE_VARS:
                    os.environ.pop(k, None)
                os.environ.update(want)
            try:
                os.environ["PATH"] = td + os.pathsep + (keep["PATH"] or "")
                return body(setloc, td)
            finally:
                for k, v in keep.items():
                    if v is None: os.environ.pop(k, None)
                    else: os.environ[k] = v

    def test_mutation_cache_fingerprint_does_not_follow_the_message_locale(self):
        """#118：指紋記 `bash --version` 第一行的原文，有翻譯檔的 bash（Homebrew 的 5.3）這一行隨訊息語系換字——同一台機器、同一棵樹、同一組工具，
        `LANG=zh_TW.UTF-8` 的 shell 算出的 737 個鍵沒有一個在 `LANG=en_US.UTF-8` 量出來的快取裡，預設路徑變成沒有計畫的整輪重跑。
        語系不改變任何驗證指令的判定，鍵就不該跟著變。用會隨語系換字的假 `bash`、假 `python3`（PATH 最前面）驗：五種語系設定算出的指紋逐字相同，
        而且記下的是沒有翻譯的那一行。先確認假工具真的會隨語系換字——不會的話，下面的「相同」什麼都沒證明。"""
        sys.path.insert(0, str(HERE)); import mutation_check as M
        settings = ({"LANG": "en_US.UTF-8"}, {"LANG": "zh_TW.UTF-8"}, {"LC_ALL": "zh_TW.UTF-8"},
                    {"LANG": "en_US.UTF-8", "LC_MESSAGES": "zh_TW.UTF-8"}, {"LANG": "en_US.UTF-8", "LANGUAGE": "zh_TW:zh"})

        def body(setloc, td):
            raw, prints = [], []
            for want in settings:
                setloc(**want)
                raw.append(subprocess.run([str(pathlib.Path(td) / "bash"), "--version"], capture_output=True, text=True).stdout.strip())
                prints.append(M.tool_versions())
            return raw, prints
        raw, prints = self._with_locale_fakes(body)
        self.assertEqual([("，版本" in r) for r in raw], [False, True, True, True, True], "假 bash 要真的隨語系換字，否則這條測試是空的：%r" % raw)
        for want, fp in zip(settings[1:], prints[1:]):
            self.assertEqual(fp, prints[0], "只有訊息語系不同（%r），指紋必須相同" % want)
        lines = prints[0].split("\n")
        self.assertTrue(any(l.endswith("/bash: GNU bash, version 9.9.9(1)-release (fake-pc-none)") for l in lines), "bash 要記沒有翻譯的那一行（含平台三元組）：%r" % lines)
        self.assertTrue(any(l.startswith("python3=") and l.endswith("/python3 Python 9.9.9") for l in lines), "PATH 上的 python3 也要在固定語系下取版本：%r" % lines)

    def test_mutation_cache_fingerprint_probes_all_run_under_the_c_locale(self):
        """#118：上一條用假工具驗 PATH 上的 bash 與 python3；以絕對路徑探測的（`BASH_CANDIDATES`、`/usr/bin/python3`、`/bin/sh`）換不成假的。
        這一條記下 `tool_versions()` 經 `subprocess.run` 起的每一個行程拿到的環境：帶 `--version` 的每一次都要是 `LC_ALL=C`、沒有 `LANGUAGE`
        （GNU gettext 最先看它），其餘變數照呼叫者的環境（`PATH` 決定探測到哪一支，不能被清掉）。"""
        sys.path.insert(0, str(HERE)); import mutation_check as M
        calls, real = [], M.subprocess.run

        def spy(cmd, *a, **kw):
            calls.append((list(cmd), kw.get("env")))
            return real(cmd, *a, **kw)

        def body(setloc, td):
            setloc(LANG="zh_TW.UTF-8", LC_ALL="zh_TW.UTF-8", LANGUAGE="zh_TW:zh")
            os.environ["PAI_PROBE_ENV_MARK"] = "kept"
            M.subprocess.run = spy
            try:
                M.tool_versions()
                after = {k: os.environ.get(k) for k in self._LOCALE_VARS}
            finally:
                M.subprocess.run = real
                os.environ.pop("PAI_PROBE_ENV_MARK", None)
            return os.environ["PATH"], after
        path, after = self._with_locale_fakes(body)
        self.assertEqual(after, {"LANG": "zh_TW.UTF-8", "LC_ALL": "zh_TW.UTF-8", "LC_MESSAGES": None, "LANGUAGE": "zh_TW:zh"}, "不得改動呼叫者自己的環境")
        probes = [(cmd, env) for cmd, env in calls if "--version" in cmd]
        # 這個環境至少有：PATH 上的 bash、PATH 上的 python3（兩支假的）；真的 `/bin/bash`、`/usr/bin/python3` 存在時另外各一次
        self.assertGreaterEqual(len(probes), 2, "沒有攔到版本探測——這條測試的前提壞了：%r" % calls)
        for cmd, env in probes:
            self.assertIsNotNone(env, "%r 沿用呼叫者的環境，訊息語系沒有固定" % cmd)
            self.assertEqual(env.get("LC_ALL"), "C", "%r 的 LC_ALL 要固定成 C" % cmd)
            self.assertNotIn("LANGUAGE", env, "%r 的環境不得帶 LANGUAGE" % cmd)
            self.assertEqual(env.get("PATH"), path, "%r 的 PATH 要照呼叫者的環境" % cmd)
            self.assertEqual(env.get("PAI_PROBE_ENV_MARK"), "kept", "%r 的其餘環境變數要原樣保留" % cmd)
        # `_probe_env` 不改傳進來的那一份
        src = {"LANG": "zh_TW.UTF-8", "LANGUAGE": "zh_TW", "PATH": "/x"}
        self.assertEqual(M._probe_env(src), {"LANG": "zh_TW.UTF-8", "LC_ALL": "C", "PATH": "/x"})
        self.assertEqual(src, {"LANG": "zh_TW.UTF-8", "LANGUAGE": "zh_TW", "PATH": "/x"})

    def test_run_sh_stops_when_either_oracle_step_fails(self):
        """R39 verify 第 6 列（我在 R39 自己引入的回歸）：`if …; then python3 test/oracle.py && python3 test/oracle_selfcheck.py`
        ——`&&` 左邊的失敗不觸發 errexit，fixture 神諭紅了 run.sh 照樣往下走、最後回 0。抽出 run.sh 跑神諭的那個 `if` 區塊，
        在樁目錄裡執行：兩支任一支失敗，區塊都必須讓 `set -euo pipefail` 的殼層停下。"""
        src = (PACK.parent / "parallel-ai-agents" / "test" / "run.sh").read_text(encoding="utf-8").splitlines()
        start = next(i for i, l in enumerate(src) if l.startswith("if ") and "test/oracle.py" in "\n".join(src[i:i + 3]))
        end = next(j for j in range(start, len(src)) if src[j].rstrip().endswith("fi"))
        block = "\n".join(src[start:end + 1])
        for failing in ("oracle.py", "oracle_selfcheck.py"):
            with tempfile.TemporaryDirectory() as td:
                td = pathlib.Path(td); (td / "test").mkdir()
                for name in ("oracle.py", "oracle_selfcheck.py"):
                    (td / "test" / name).write_text("import sys; sys.exit(%d)\n" % (1 if name == failing else 0))
                r = subprocess.run(["bash", "-c", "set -euo pipefail\n" + block + "\necho REACHED"],
                                   cwd=td, capture_output=True, text=True)
                self.assertNotEqual(r.returncode, 0, "%s 失敗，run.sh 的神諭區塊卻讓殼層繼續（輸出：%r）" % (failing, r.stdout))
                self.assertNotIn("REACHED", r.stdout, failing)

    def test_mutation_check_main_installs_restore_signals(self):
        """R16 logic LOW：R15 的 SIGTERM 修法 wiring 無網——把 main() 裡那行 `install_restore_signals()` 換成 `pass`，
        118 條仍全綠。靜態網：main 的 AST 裡必須有那個呼叫，且在 mutate 迴圈之前。"""
        import ast
        src = (PACK / "scripts/mutation_check.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        # R39：就地改寫的迴圈連同 handler 一起搬進 `run_serial()`（`main()` 只負責快取與派工）——保護的性質不變：
        # **就地改寫開始之前**先掛上 handler。`--jobs` 的 worker 也走 `run_serial()`。
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "run_serial")
        calls = [n.lineno for n in ast.walk(main)
                 if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "install_restore_signals"]
        self.assertTrue(calls, "run_serial() 沒有呼叫 install_restore_signals()")
        # R29：認**mutate 迴圈**，不是「main 裡第一個 for」——D9 的前置檢查在它前面多了一個印失敗 suite 的 for，
        # 第一版這樣寫就把那個當成 mutate 迴圈而誤紅。R39 加 `--only` 之後迴圈走選出來的索引（iter 是 `sel`）；
        # `--jobs` 的平行路徑不在本樹就地改寫，不需要還原 handler（每個 worker 自己走這條串行路徑、自己掛）。
        loop = next(n.lineno for n in ast.walk(main)
                    if isinstance(n, ast.For) and getattr(n.iter, "id", None) == "sel")
        self.assertLess(calls[0], loop, "handler 必須在 mutate 迴圈開始前掛上")

    def test_external_strings_in_annotations_are_always_wrapped(self):
        """R16 security S-2 → DA-1 → R17 requirements F-2 / logic L-2 / L-3 / L-4：直接插值版出廠即 vacuous、只看 f-string、
        不跨函式、且「一律 wc()」的宣稱在檔內即為假。現在是 **taint 網 + 來源封閉列舉**：從 `.stdout`/`.stderr`、
        `load_obj()`/`json.loads()` 的回傳、`csv.DictReader` 的列與 `.fieldnames`、`iterdir()`/`glob()` 的路徑出發，逐函式沿
        Assign／for／comprehension 染色並**跨函式**（染色引數 → 被呼叫端參數，全域 fixpoint）；任何進 `errs.append`／
        `emit`／`print` 引數裡、沒被 `wc()`／`prop()`／`ann_path()` 包住的染色子運算式一律紅——f-string、`+` 串接、`%`、
        `.format`、`.join` 一視同仁。判定本體在模組層的 `taint_findings()`，與下一條共用同一份實作。"""
        bad, total = taint_findings((PACK / "scripts/validate.py").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(total), 20, f"taint 沒傳播到（{sorted(total)[:10]}…）——測試本身 vacuous")
        self.assertFalse(bad, "染色字串未經 wc()/prop()/ann_path() 就進了 annotation／輸出：" + repr(sorted(set(bad))))

    def test_taint_rules_catch_the_shapes_the_lenses_injected(self):
        """規則本身要能紅（R17 三種形狀：`+` 串接、跨函式參數、comprehension 衍生的清單）——**真的跑 `taint_findings()`**。

        第一版這條只斷言 snippet 裡的函式名叫 `f`／`g`，**完全沒跑判定**：把跨函式傳播整段關掉它照樣綠。
        那是「新機制沒有 RED 驗證」這個缺陷出現在為了證明 RED 而寫的測試裡，本輪自查抓到。"""
        snippet = ("def f(dirty, mb, errs):\n"
                   "    paths = [ln[3:] for ln in dirty.stdout.splitlines()]\n"
                   "    errs.append('::error::x ' + mb.stderr)\n"        # ① `+` 串接
                   "    emit(f\"y {', '.join(paths)}\")\n"               # ② comprehension 衍生的清單
                   "    g(mb.stdout, errs)\n"                            # ③ 跨函式（位置引數）
                   "    for row in mb.stdout.splitlines():\n"            # ④ 裸 for 迴圈的目標變數
                   "        print('::notice::' + row)\n"
                   "    acc = []\n"                                       # ⑤ 容器累積（.append）
                   "    acc.append('k=' + mb.stderr)\n"
                   "    emit(', '.join(acc))\n"
                   "    buf = ''\n"                                       # ⑥ 增值指派（+=）
                   "    buf += dirty.stdout\n"
                   "    print(buf)\n"
                   "def g(text, errs):\n"
                   "    errs.append(f'::error::{text}')\n"
                   "def produce(d):\n"                                # ⑦ 回傳值傳播
                   "    out = []\n"
                   "    out.append(d.stdout)\n"
                   "    return out\n"
                   "def consume(items, errs):\n"
                   "    for it in items:\n"
                   "        errs.append('::error::' + it)\n"
                   "def driver(d, errs):\n"                           # ⑧ gate() 式的間接呼叫
                   "    def gate(name, fn, *args):\n"
                   "        return fn(*args)\n"
                   "    made = gate('produce', produce, d)\n"
                   "    gate('consume', consume, made, errs)\n")
        bad, _ = taint_findings(snippet)
        flagged = {x for _, x in bad}
        self.assertIn("mb.stderr", flagged, "① `+` 串接的形狀沒被抓到")
        self.assertIn("paths", flagged, "② comprehension 衍生的清單沒被抓到")
        self.assertIn("text", flagged, "③ 跨函式參數傳播沒被抓到——這條是 R17 DA-E 點名的那半句宣稱的網")
        self.assertIn("row", flagged, "④ 裸 for 迴圈的目標變數沒被抓到（Assign 那條規則涵蓋不到它）")
        self.assertIn("acc", flagged, "⑤ 容器累積（.append）沒被抓到——R18 的 blocking 之一就是這個形狀")
        self.assertIn("buf", flagged, "⑥ 增值指派（+=）沒被抓到")
        self.assertIn("it", flagged, "⑦ 回傳值傳播沒被抓到——R22 security S-1 的鏈就是斷在這一站")
        # ⑧ 與 ⑦ 同一條鏈：`made` 是 `gate('produce', produce, d)` 的回傳值，`consume` 的參數
        # 也是經 gate 傳進去的。兩條規則任一條失效，`it` 就不會被標出來（兩者各自驗過會紅）。
        #
        # **誠實邊界（R24 DA-6／regression F5 更正）**：R23 在同一輪把 fixpoint 從 `any(analyse(fn) …)`
        # 改成先算完整個 list，當時在這裡宣稱它在真檔上有證據支持。**那句是假的。**（被禁的原字面
        # 刻意不在本檔重現——放行條件是機械 grep，把它寫進說明正是它第一個踩到的東西。）
        # R24 實測：改回短路版，全套仍全綠，而且 `:1193` 剝掉 `ann_path` 時兩版產生**逐項相同**的
        # 結果（bad=19 / total=133）。原因看程式就知道——下面的 fixpoint 是 `while True … if not any(): break`，
        # **沒有迭代上限**，所以短路只會延後收斂、不會改變不動點。`:1193` 的轉紅來自另外兩條修法
        # （回傳值傳播、`gate()` 間接呼叫），那兩條各自改掉都會紅。
        # **這一條目前沒有任何斷言、也沒有靶。** 保留 list 形式是因為它讓每一輪的成本可預測，
        # **不是**因為它擋住了什麼。不要再把它寫成有網的東西。
        # 對照組：全部包起來就不該紅（否則規則是「一律紅」，沒有鑑別力）
        clean = (snippet.replace("' + mb.stderr", "' + wc(mb.stderr)").replace("{', '.join(paths)}", "{wc(', '.join(paths))}")
                 .replace("{text}", "{wc(text)}").replace("'::notice::' + row", "'::notice::' + wc(row)")
                 .replace("', '.join(acc)", "wc(', '.join(acc))").replace("print(buf)", "print(wc(buf))")
                 .replace("'::error::' + it", "'::error::' + wc(it)"))
        self.assertFalse(taint_findings(clean)[0], "包了 wc() 之後不該再紅——規則沒有鑑別力")

    def test_every_decoding_call_site_survives_undecodable_bytes(self):
        """R20（logic L-2 / security S-4 / regression R-3，DA 裁決為第四個粗靶）：`validate.py:818` 宣稱
        「所有 git 子行程解碼都帶 `errors='replace'`」，而那是**散文**——11 個呼叫點只有 1 個靶。拆掉
        `:1164`（`bash pai-list-profiles`，由 node 求值 fork 可控的 JS）→ 一個 `\\xff` 讓 `gate()` 吞掉
        `UnicodeDecodeError`、**整個 `check_csvs` 閘門不跑**，而全套仍然綠。

        出口不是手寫 9 個新靶（那份清單自己會漂），是一條**機械不變式**：任何會解碼外部位元組的呼叫，
        要嘛帶 `errors=`，要嘛包在接得住 `UnicodeDecodeError` 的 `try` 裡。兩者都沒有 → 那個站點會把
        解碼失敗變成「validator 內部錯誤」，也就是**閘門靜默消失**（rc 仍為 1 並具名，所以這是
        denial-of-gate 不是 bypass —— DA 的嚴重度更正）。

        **涵蓋範圍是封閉列舉，不是「所有解碼站點」**（R24 DA-4 更正）：`read_text`／`open`／
        `TextIOWrapper`／`popen`／`decode`／`communicate`、`subprocess.getoutput`／`getstatusoutput`，以及 `subprocess` 的 `run`／`check_output`／
        `Popen` 在文字模式下。清單外的寫法**沒有網**——要新增就得改這裡，不會有人替你涵蓋。
        前一版在這裡宣稱新站點會被自己納入，那句為假且 R22 已點名，R23 沒改；本輪刪除。"""
        bad, seen = decoding_findings((PACK / "scripts/validate.py").read_text(encoding="utf-8"))
        self.assertGreaterEqual(seen, 12, f"解碼站點只掃到 {seen} 個——規則本身空轉了")
        self.assertFalse(bad, "這些站點解碼外部位元組，卻既沒帶 errors= 也沒有接住 "
                              "UnicodeDecodeError 的 try —— 一個壞位元組就讓該閘門變成「內部錯誤」：" + repr(bad))

    def test_decoding_rule_resolves_mode_position_per_callable(self):
        """R28 G-R29-9（Codex 第 7 條的餘波）：R27 修 `mode_pos` 時只認兩種 signature——`open(file, mode)` 是
        `ast.Name`、其餘 Attribute 一律當 `Path.open(mode)`。於是 `io.open("blob.txt")`／`codecs.open("blob.txt", "r")`
        的 mode_pos 算成 0，讀到的是**路徑**，檔名裡的 `b` 又讓它被當成 binary 而掉出檢查——與 R26 修掉的那個
        缺陷同形，只是換了兩個 callable。`open(*args, "blob.txt")` 的 Starred 也讓位置對不上。
        判準：無法靜態解析 mode 位置就不得推定 binary（fail-closed）。每一形各一行 probe，真的跑 `decoding_findings()`。"""
        def flagged(line):
            bad, _ = decoding_findings("import io, codecs, gzip, bz2, lzma, subprocess, pathlib\n" + line + "\n")
            return bool(bad)
        for line in ('io.open("blob.txt")',
                     'codecs.open("blob.txt", "r")',
                     'gzip.open("blob.txt")',
                     'bz2.open("blob.txt", "rt")',
                     'lzma.open("blob.txt")',
                     'open(*[], "blob.txt")',
                     'open("blob.txt")'):
            self.assertTrue(flagged(line), "應該紅卻綠（mode 位置算錯或 Starred 讓 binary 誤判）：" + line)
        for line in ('open("x", "rb")',
                     'pathlib.Path("x").open("rb")',
                     'gzip.open("x", "rb")',
                     'io.open("x", "rb")',
                     'codecs.open("x", "rb")'):
            self.assertFalse(flagged(line), "真的是 binary 模式卻被標紅：" + line)

    def test_shell_scan_docstring_counts_match_bullets(self):
        """R28 G-R29-7：`shell_scan` 的 docstring 寫「R26 修掉的四件」而底下列了五個 `*`——散文裡的數字與它旁邊的
        清單是兩份不會一起改的規格（本 repo 的 common-spec-prose-enumeration）。機械對齊：每個「X 修掉的 N 件」
        標題後面的 `*` 條數必須等於 N。用 `LINT_SRC` 環境變數可指向別的版本（RED 驗證用）。"""
        import ast as _ast
        src_path = os.environ.get("LINT_SRC") or str(PACK.parent / "parallel-ai-agents" / "test" / "lint-ci-log-filter.sh")
        src = pathlib.Path(src_path).read_text(encoding="utf-8")
        py = src.split("<<'PY'\n", 1)[1].rsplit("\nPY", 1)[0]
        fn = next(n for n in _ast.parse(py).body if isinstance(n, _ast.FunctionDef) and n.name == "shell_scan")
        doc = _ast.get_docstring(fn, clean=False).split("\n")
        num = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
        heads = [(i, m.group(1), num[m.group(2)]) for i, l in enumerate(doc)
                 for m in [re.search(r"(R\d+) 修掉的([一二三四五六七八九])件", l)] if m]
        self.assertGreaterEqual(len(heads), 1, "docstring 裡找不到「Rnn 修掉的 N 件」標題——測試空轉")
        for i, tag, n in heads:
            bullets = 0
            for l in doc[i + 1:]:
                if re.match(r"\s*\* ", l):
                    bullets += 1
                elif l.strip() and not l.startswith("        "):   # 非 bullet 續行 → 清單結束
                    break
            self.assertEqual(bullets, n, "%s：標題說 %d 件，底下列了 %d 個 `*`" % (tag, n, bullets))

    def test_non_ascii_test_scripts_declare_utf8(self):
        """R56 E3（#33 verify R55 regression M；requirements／logic／DA 各自獨立發現）：含非 ASCII 的測試端腳本必須在前兩行宣告 `coding: utf-8`。
        R54 只把 `oracle.py` 第 134 行加長，Python 3.9 就起不來（`SyntaxError: Non-UTF-8 code starting with '\\xe7'`）。**機制（C 組與協調者在 macOS 的 /usr/bin/python3 3.9.6 實測）**：3.9 以檔案方式（以及從 stdin）讀腳本、沒有編碼宣告時，用 fgets 逐行讀，
        一行比緩衝長就分段讀（macOS 上每段 1023 位元組，從該行行首起算；其他平台的段長沒有實測），每段各自驗 UTF-8，多位元組字剛好跨在段界就噴錯。所以**只有超過 1023 位元組、又含非 ASCII 的行**會出事（docstring 內一行 `a`×n 加兩個三位元組字，
        n=1018、1019、1021、1022（段界 1023）與 2041、2042、2044、2045（段界 2046）失敗，以此類推每 1023 位元組一組；前面加行不改變失敗位置；3.13 不失敗），只有把含非 ASCII 的那一行本身加長（或讓它超過 1023 位元組）才可能壞，它前面的行多長都不影響。有 `utf-8`（含 `UTF_8`）宣告時 3.9 不再逐段驗 UTF-8；`latin-1`、`utf8` 這類拼法改走編碼器的 readline，同樣不切段（audit hook 與無效位元組實測）。
        同位移對照：把 `b86bc53` 的 `oracle.py` 第 1 行換成等長的 `# coding: utf-8 ###…`，剖析成功；換成等長但不是宣告的 `# codinx: utf-8 ###…`，仍是同一個 SyntaxError；另外，`oracle.py` 裡 `_short_tmp` 的 docstring 那一行（R56 推送時寫成『1892 位元組、跨過第 1023 位元組』，是過期數字；R57 逐段量到 2051 位元組、一個字跨過**第 2046 位元組**〔第二個段界〕）拿掉宣告 3.9 就 SyntaxError，所以在 3.9 上 `--selftest-aud` rc=0 本身就證明宣告有效（前面插行不改變行內位移）。
        CI 用 3.12 看不到；R53 驗證 3.9 時是通過的，R54 沒有在 3.9 上跑過任何東西。這一條不需要 3.9 就能檢查：有宣告就不受段界影響。範圍是 `test/**/*.py`、`mutation_check.py`、`test_validate.py`（宣告在第 2 行時，第 1 行必須是註解或空白，PEP 263）。
        **未涵蓋、同樣暴露**（今天在 3.9 都剖析得過，也都沒有超過 1023 位元組的非 ASCII 行）：`test/` 底下以 `python3 - <<'PY'` 執行的內嵌 Python（`lint-ci-log-filter.sh`——閘門本身——、`lint-changelog-counts.sh`、`lint-contract-enumerations.sh`；stdin 與檔案走同一條 tokenizer 路徑）、
        `bin/pai-collect-lens-layers`、`bin/pai-parse-lens-csv`（python shebang，含非 ASCII，沒有宣告）；`validate.py`、`neutralise.py` 是 PR 作者的 workflow 會跑的腳本，今天在 3.9 起得來，不動它們是 R50 起『閘門本身沒有變』這句話的根據。
        `ORACLE_PY_SRC_DIR` 環境變數可指向別的 `test/` 目錄（RED 驗證用）。"""
        base = pathlib.Path(os.environ.get("ORACLE_PY_SRC_DIR") or REPO / "plugins" / "parallel-ai-agents" / "test")
        scripts = sorted(base.rglob("*.py")) + [HERE / "mutation_check.py", HERE / "test_validate.py"]
        self.assertGreaterEqual(len(scripts), 10, "找不到測試端腳本——測試空轉：%r" % (base,))
        cookie = re.compile(rb"^[ \t\f]*#.*?coding[:=][ \t]*([-\w.]+)")
        bad = []
        for f in scripts:
            data = f.read_bytes()
            if not any(b >= 0x80 for b in data):
                continue
            ls = data.split(b"\n")[:2]
            # PEP 263：宣告在第 2 行時，第 1 行必須只有註解或空白，否則第 2 行的宣告不生效
            decl = [m.group(1) for k, m in ((k, cookie.match(l)) for k, l in enumerate(ls)) if m and (k == 0 or re.match(rb"^[ \t\f]*(#.*)?$", ls[0]))]
            if not decl or decl[0].lower().replace(b"_", b"-") not in (b"utf-8", b"utf8"):
                bad.append(str(f.relative_to(REPO)) if REPO in f.parents else str(f))
        self.assertEqual(bad, [], "含非 ASCII 卻沒有在前兩行宣告 `# -*- coding: utf-8 -*-` 的測試端腳本（Python 3.9 的 tokenizer 切片邊界會讓它們起不來）：%s" % bad)

    def test_parse_messages_claiming_pyyaml_failure_are_true(self):
        """R30 MB-1（假診斷第三次）：lint 的 `PARSE:` 訊息裡若斷言「PyYAML 會拒絕」，那句話必須是真的。
        R29 的 `explicit_pad` 訊息寫「YAML 錯誤（PyYAML ParserError）」，而 PyYAML 對那些輸入解析得好好的
        ——**訊息本身就是一個沒有被任何東西驗過的宣稱**。這裡把它機械化：掃 lint 裡每一個含「PyYAML」
        的 reject 訊息，每一個都必須有一個 fixture，且 `yaml.safe_load` 對那個 fixture **真的**丟例外。

        判準是「訊息 → fixture → PyYAML 真的失敗」這條鏈，不是訊息的措辭；新增這類訊息而沒有 fixture
        會在這裡紅。"""
        import ast as _ast
        yaml_mod = __import__("yaml")
        src = (PACK.parent / "parallel-ai-agents" / "test" / "lint-ci-log-filter.sh").read_text(encoding="utf-8")
        py = src.split("<<'PY'\n", 1)[1].rsplit("\nPY", 1)[0]
        claims = []
        for n in _ast.walk(_ast.parse(py)):
            if isinstance(n, _ast.Call) and getattr(n.func, "id", None) == "reject":
                txt = " ".join(x.value for x in _ast.walk(n) if isinstance(x, _ast.Constant) and isinstance(x.value, str))
                if "PyYAML" in txt:
                    claims.append(txt)
        # 走整條鏈：**訊息 → 真的印出那則訊息的 fixture → PyYAML 對那個 fixture 真的丟例外**。
        # 只查「有沒有某個 fixture 被 PyYAML 拒絕」是不夠的——那與這則訊息無關。
        lint = PACK.parent / "parallel-ai-agents" / "test" / "lint-ci-log-filter.sh"
        fixtures = sorted((lint.parent / "fixtures").glob("ci-log-filter-*.yml"))
        seen = {}                      # 訊息片段 → 印出它且被 PyYAML 拒絕的 fixture
        for f in fixtures:
            out = subprocess.run(["bash", str(lint), str(f)], capture_output=True, text=True).stderr
            if "PyYAML" not in out:
                continue
            try:
                yaml_mod.safe_load(f.read_text(encoding="utf-8"))
                ok = False
            except yaml_mod.YAMLError:
                ok = True
            for line in out.splitlines():
                if "PyYAML" in line:
                    seen.setdefault(line.split("PARSE: ")[-1][:30], []).append((f.name, ok))
        self.assertTrue(claims, "lint 裡沒有任何含 PyYAML 的 reject 訊息——規則空轉（若真的都拿掉了，刪掉本測試）")
        for txt in claims:
            key = next((k for k in seen if k[:12] in txt or txt[:12] in k), None)
            self.assertIsNotNone(key, "訊息斷言 PyYAML 會拒絕，卻沒有任何 fixture 印得出它：%s…" % txt[:40])
            # **每一個**印出這則訊息的 fixture 都必須真的被 PyYAML 拒絕。用 `any` 是不夠的：
            # 只要有一個真的壞掉的 fixture 在，假診斷就被它蓋過去——R29 的 `explicit_pad` 正是這樣
            # 在 `bypass-explicit-indent-shallow`（真的壞）旁邊活了一整輪。
            liars = [n for n, ok in seen[key] if not ok]
            self.assertFalse(liars, "訊息說 PyYAML 會拒絕，但這些 fixture PyYAML 解析得好好的（假診斷）：%s"
                                    % liars)

    def test_events_match_workflow_triggers(self):
        """R17 logic L-8：`EVENTS`（argparse choices）與 test.yml 的 `on:` 是兩份規格——在這裡加 trigger 沒改那邊，
        validate.py 以 usage error 紅掉。機械對齊：`on:` 的每個 key 都必須在 EVENTS 內。"""
        wf = REPO / ".github/workflows/test.yml"
        if not wf.is_file():
            self.skipTest("非 monorepo 佈局，沒有 workflow")
        sys.path.insert(0, str(HERE)); import validate as V
        lines = wf.read_text(encoding="utf-8").split("\n")
        i = next(k for k, l in enumerate(lines) if l.startswith("on:"))
        triggers = []
        for l in lines[i + 1:]:
            if l and not l.startswith(" "):
                break
            m = re.match(r"^  ([a-z_]+):", l)
            if m:
                triggers.append(m.group(1))
        self.assertTrue(triggers, "沒讀到 on: 的 trigger")
        self.assertTrue(set(triggers) <= set(V.EVENTS), f"test.yml 的 on: {triggers} 不在 EVENTS {V.EVENTS} 內")

if __name__ == "__main__":
    unittest.main(verbosity=2)
