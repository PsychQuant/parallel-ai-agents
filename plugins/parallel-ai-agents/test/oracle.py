#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bash 神諭：runner 到底有沒有把 `neutralise.py` 接在管線的接收端——與 lint 的判定對帳。

為什麼（#33 verify R28 DA）：lint 對一個 fixture 的判定與 fixture 上 `# EXPECT:` 的宣告，**兩者都是作者寫的**。
selftest 只證明「lint 的判定 = 作者的宣告」，證不了「作者的宣告 = runner 的行為」。神諭把第三個東西（runner）
拉進來對帳。R30 的 DA 把同一支工具指向 base 的 lint，一條指令重現出 R28 的十條——網有牙。

## 管線判定改由 **bash 自己的剖析器**回答（R30 MB-4）
前一版在 stub 裡問 `[ -p /dev/stdin ]`。那量的是「stdin 是不是 pipe fd」，而 bash 5.x 的 heredoc **也用 pipe**
——於是 `python3 …neutralise.py <<EOF` 被算成「有管線」，神諭對 lint 發出**假指控**。
現在用 DEBUG trap ＋ `${#PIPESTATUS[@]}`：trap 在**下一個**命令之前觸發，此時 `PIPESTATUS` 是剛結束那個
pipeline 的每段狀態，長度 ≥2 就代表它真的是 pipeline。這是 bash 自己的答案，
對 `<<"EO"F`、`$'…'`、`${VAR#…}`、反引號註解這些詞法花招**一律免疫**——剖析是它做的，不是我們做的。
（`( … )` 之類的子殼層不影響：PIPESTATUS 的長度只由 pipeline 的段數決定。）

## 宣告的判定改用**差分**（R30 MB-2）
前一版是對 step 行範圍做裸子字串 `"LOG-FILTER:" in l`，於是寫在 **heredoc 內文**裡的假宣告被當成真宣告，
把一個真繞過認證成「一致」。宣告的定義是「runner 不會執行、也不會當資料吃掉的文字」，所以現在**直接問 bash**：
把那一行刪掉再跑一次，`(rc, stdout, stderr, 被記錄的呼叫)` 完全相同 ⟹ 它既不被執行也不被消費 ⟹ 它是註解。
（YAML 層的註解——真正的註解行、`run:` 行尾註解——不在 run 區塊的文字裡，另行辨識，不需要差分。）

## 已知類別用**差分**判定（R37，#33 verify R36 第 1、2 列）
「lint 放行 ∧ bash 建了接 neutralise 的管線 ∧ PR 文字仍然外流」時，要回答的是**外流是誰印的**。前一版用兩條正規式
（幾乎就是 lint 規則的副本）回答：「正規式沒認出 fd 轉向／xtrace、且管線本身已經帶 `2>&1`（`NEUT_WITH_STDERR_RE` 命中）⟹ 已知類別 G；正規式認得 fd 轉向時反而不歸 G，改判一般的不一致：繞過」——凡是正規式
以外的 fd 轉向（`>&02`、`>/dev/fd/2`、`exec 3>&1` 後 `>&3`、`shopt -so xtrace`…），lint 放行、神諭也把它收進已知 G、rc=0。
現在**直接問 bash**：把含 `neutralise.py` 的那幾條邏輯行換成一個中性命令再跑一次，逐條比對外流的行（stdout／stderr 分開、
計重數）。外流原封不動 ⟹ 另一條命令印的 ⟹ G（還要 `--strict` 真的擋下這個 step，否則是繞過，見下）；有一部分跟著消失
⟹ **那條管線自己外流**，不是 G。
換掉之後語法壞掉時先把範圍往上擴到語法完整（多行群組 `{` ⏎ … ⏎ `} 2>&1 | …`，R39）；仍然壞掉、neutralise 仍被呼叫、或出現
原本沒有的外流 ⟹ 差分不可比 ⟹ **分類**失敗，絕不歸 G。**外流是 baseline 已觀察到的事實，分類失敗不抵銷它**：判不一致：繞過
（R39，#33 verify R38 第 3 列；前一版判「量不到」而量不到不改 rc，lint 與神諭兩張網因此同時看不到多行群組裡的外流）。
外流行是 xtrace 的輸出（神諭把 PS4 設成自己的標記）⟹ 繞過，不歸任何已知類別（R39，R38 第 4、6 列）。
S-2 的定義是「預設模式不要求 `2>&1`、`--strict` 要求」：管線自己只從 stderr 外流、`--strict` 真的擋下這個 step（R37–R41 是群組規則；
R42 起要求擋下它的 RULE 帶正面文法的標記 `GRAMMAR_RULE_TAG`），
**而且機制成立**（R39，R38 第 6 列；見 `s2_mechanism`）——每一段補上 `2>&1` 外流就消失，或外流行全是 bash 自己的錯誤訊息、
左邊包成群組就消失。前一版只看前兩條，而 `--strict` 擋下所有非群組管線，於是 fd 轉向、xtrace 這些 fd 規則該擋的外流在規則失效時
被收進 S-2。G 同理（#59／#60，R37 自 PR #61 移植）：`--strict` 對那個 step 印 pipefail 以外的 RULE 或 PARSE 才算已知 G，
否則判 `STRICT_MISS`（繞過）。**兩個類別都另外要求原因檢查**（R39，R38 第 7 列）：刪掉與外流無關的行之後 `--strict` 仍擋，
否則判 `CAUSE_MISS`（繞過）。這些判準都不含任何 lint 規則的正規式副本。
**類別閘門是雙向的**：被歸進類別 X 的 step 數必須**等於**檔頭 `# KNOWN-CLASS: X` 的行數——多了是「歸了類卻沒宣告」，
少了是「KNOWN-CLASS 過期」，兩者都 rc=1。已知類別因此不再是免檢區：每一條都有人在檔頭簽名。
**must-fail 探針**（`# ORACLE-MUST-FAIL: <理由子字串>`）：只在神諭**失敗**時才過的 fixture——上面那些分支只在 lint 有缺陷或
宣告寫錯時才會走到，一個全綠的 fixture 集結構上測不到它們。探針自己的失敗不計入總 rc；探針**沒有**以宣告的理由失敗才 rc=1。

## 判定表（含第三格「量不到」；判定的**種類**是 `VERDICT_KINDS` 那五種）
  lint pass     ∧ piped ∧ 無外流                → 一致；有命令沒有執行（事件流的 `N` 行），或注入探針沒有跑完 → **量不到**（#97）
  lint pass     ∧ piped ∧ 外流                  → 差分歸類：已知類別 G／S-2，否則**不一致：繞過**（含分類失敗，見上）
  lint pass     ∧ 非 piped ∧ 有**真**宣告        → 一致（宣告的豁免）
  lint RULE-red ∧ 非 piped                      → 一致
  lint RULE-red ∧ piped ∧ 外流                  → 一致（擋下是對的，R35）
  lint RULE-red ∧ piped ∧ 無外流                → **不一致：誤擋**；RULE 全是文法標記或 pipefail 時歸已知類別「文法外」（R42，見下）
  lint pass     ∧ 非 piped ∧ 無宣告 ∧ 有外流    → **不一致：繞過**；無外流時是**量不到**
  lint PARSE    ∧ piped ∧ PyYAML 解析成功        → **不一致：誤擋（PARSE）**，除非該檔自己宣告 `# EXPECT: parse-red`
  timeout／stub 沒被呼叫到但腳本逾時             → **量不到**（不是繞過，也不算一致；逐項具名）；逾時之前已經外流：lint 放行判繞過、
                                                   lint 擋下判一致（R42，#33 verify R41 第 20 列）
  **`--strict` 的檔再疊一層**（R42；逾時的那次不疊）：
  lint RULE-red ∧（pipefail 探針看到關閉 ∨ 通道帶 PR 文字） → 一致（擋下是對的）
  lint pass     ∧ 通道帶 PR 文字                            → **不一致：繞過（跨 step 通道）**
  lint pass     ∧ pipefail 探針看到關閉                     → **不一致：繞過（pipefail）**
  pipefail 探針被換掉（腳本改了 DEBUG trap、主 shell 沒跑到 EXIT）→ **量不到**（已判繞過的不改：外流是事實）
  step 唯一的 RULE 是 pipefail ∧ 沒有任何多段管線跑完 ∧ 通道沒帶 → 不可比（量不到退出碼遮蔽）

## `--strict` 的兩個額外觀測（R42，#33 verify R41 第 1–7、11 列）
`--strict` 宣稱兩件預設模式不宣稱的事——寫出來的每條管線跑在 pipefail 之下、靠管線過濾的 step 不把 PR 文字寫進跨 step 的通道。
前一版兩件都量不到（pipefail 的 step 一律不可比；一次跑一個 step，看不到 `$GITHUB_ENV`），R39–R41 那兩類的繞過因此全在神諭的盲區裡。
  · **pipefail 探針**（`PRELUDE_PF`、`pf_observation`）：DEBUG trap 在每條多段管線跑完時記下管線**開始時**的 pipefail（bash 在那時決定
    退出碼怎麼算）與退出碼有沒有被遮蔽；每個子殼層第一次觸發時裝一個 EXIT 收尾。完整性檢查：DEBUG trap 被換掉、或主 shell 沒跑到
    EXIT，判「量不到」而不是「一致」。腳本自己的 `trap <動作> EXIT` 經 `trap` 函式與神諭的收尾組合——不組合的話，文法接受的每一個
    trap step 都會讀成量不到。探針自己的程式碼不產生 xtrace（`local -; set +xv`）。
  · **跨 step 通道**（`CHANNELS`）：`GITHUB_ENV`／`PATH`／`OUTPUT`／`STATE`／`STEP_SUMMARY` 指到暫存檔，跑完看有沒有 PR 文字。
    R44 起 lint 的產生式也涵蓋這五個通道（字面 `>>` 寫入放行、`tee -a` 等當成別的命令的參數一律 RULE），兩邊看同一組。一次仍只跑一個 step：之後的 step 怎麼讀它，
    神諭不模擬——看到 PR 文字寫進去就算外流。

## 已知類別「文法外」（R42）
`--strict` 對靠管線過濾的 step 用正面文法，文法的補集一律 RULE——多數是保守的誤擋。這一格只在誤擋、KNOWN_DISAGREE 之後判，
三個條件同時成立：step 的每一條 RULE 都帶 `GRAMMAR_RULE_TAG` 或是 pipefail 那一條；沒有外流；pipefail 探針與通道都沒看到東西
（看到的話上面的疊加已判一致）。與 G、S-2 同一道雙向閘門：由檔頭 `# KNOWN-CLASS: 文法外` 簽名、數量必須相等。平台變體
「文法外-without-proc」只在沒有 `/proc` 的平台計數（`/proc/$$/fd/…` 那一類在 Linux 會外流、判一致）；有 `/proc` 的平台不計它的宣告。

## KNOWN_DISAGREE 的格式（R42，#33 verify R41 第 14 列）
鍵是（檔名, step 名），值是 `{dir, hash, why}`：`dir` 是登記的方向（誤擋／繞過），`hash` 是運算式代換之前 run 區塊的
`kd_hash`（`--print-kd-hash FILE STEP` 印出）。方向與雜湊都相符才算已知；不符 ⇒ 照一般的不一致處理並具名（前一版只比鍵，
一條登記成誤擋的條目吞掉了同名 step 的繞過）。`KNOWN_DISAGREE_WITHOUT_PROC` 同格式，只在沒有 `/proc` 的平台生效。

**適用邊界**：lint 依設計不判可達性（`if false; then … | python3 …; fi` 它算「有管線」），神諭是真的跑——
這類差異多數落在「量不到」，根本不會走到「不一致」（用不到 `KNOWN_DISAGREE`）；只有真的判成「不一致」的設計性分歧，才會列在 `KNOWN_DISAGREE` 並寫理由（可達性本身目前沒有對應條目）。神諭照 shell 樣板帶 `-e`／`pipefail` 跑
（`bash_template_prefix`），所以前面的命令失敗會截斷 step；後面的命令沒跑到屬於可達性，不屬於本題。

**盲區（明寫）**：YAML 層用 PyYAML 解析，而 GitHub 的解析器**不同**——R25 探針實測（R26 verify 獨立覆核為真）tab 分隔的引號 key
PyYAML 拒絕、GitHub 照樣執行；R29 探針實測整份縮排的文件 PyYAML 接受、GitHub 也執行。所以 `YAML-FAIL`
那一格是神諭**看不到**的地方，不是「runner 也不會跑」的保證。神諭對帳的是 shell 層，YAML 層的真值要靠探針。

**它會真的執行 fixture 裡的 shell**（R30 M-16）：PATH 只有 stub 與 `/usr/bin:/bin`、cwd 與 HOME 都是臨時目錄（macOS 上沒提到家目錄的 step，HOME 是共用的唯讀空目錄，#163）、
stdin `/dev/null`、逾時 5 秒。但那不是沙箱——fixture 寫絕對路徑就寫得出去、背景程序活得過逾時。
**加 fixture 等於加一段會被執行的 shell**，review 時請當成程式碼看。
**因為 PATH 只有 stub 與 `/usr/bin:/bin`，神諭判『一致』不保證命令被執行**（R54，#33 verify R53；#97 縮小）。看得到『沒有執行』的，lint 放行、沒有觀察到外流時判『量不到』，不判『一致』：`/usr/bin:/bin` 以外的工具找不到（Homebrew 的、runner 的 `/usr/local/bin`；例如 `node`；回 127）、
不能執行的檔（回 126）、`python3 -m`（不執行：`-m pip install` 會動到主機與網路）、從 stdin 讀的 Python 程式、不存在的 Python 腳本（神諭不把 repo 的檔案帶進 cwd；過濾器自己除外）。`python3 -c` 與存在的腳本由真的 `/usr/bin/python3` 執行；它失敗時（多半是要讀的 repo 檔案或模組不在）神諭跑兩次——一次當它成功、一次交還真的結束碼——兩次都沒有觀察到外流就判『量不到』。
仍然是『一致』而命令可能沒有執行的：在 `$(…)`、`<(…)`、背景（`&`）或孫行程裡找不到、結束碼沒有人看的工具；前面的命令只在神諭裡失敗（例如 `cd plugins/foo`，那個目錄不在），errexit 或 `&&` 讓後面的命令都沒有跑；沒有接過濾管線的宣告 step（宣告的豁免不主張沒有外流）。
把 PR 文字當**自己的程式**執行的求值者，注入 payload 只涵蓋 shell、awk／perl／ruby、`python3`；後面四種只在整個程式就是 PR 文字、或 PR 文字沒有被包在程式的引號、正規式、大括號裡時命中（`python3 -c "print('$PR_TITLE')"` 仍判『一致』，`runner-model-not-executed.yml` 的 RM14）。其他的（絕對路徑的 `node`、php、lua、`sed` 的 `w`…）多數仍判『一致』。
**`env:` 會帶進去**（R37，R36 第 8 列）：workflow／job／step 三層的純量值依序覆蓋（step 最後），`SHELLOPTS: xtrace`、
`BASHOPTS`、`BASH_XTRACEFD` 因此量得到；含 `${{` 的值照 run 區塊的規則代換（R42：字面常數換成值、GH_SAFE 換成數字、其餘換成
PR 標記——前一版不設，`PR_BODY` 寫到哪裡都量不到）。PATH、HOME、`PR_TITLE` 永遠用神諭自己的值；`RUNNER_TEMP`、`GITHUB_WORKSPACE`
照 runner 的語意設成臨時目錄（R42：前一版不設，`> "$RUNNER_TEMP/e"` 變成寫 `/e`、失敗，那一步做了什麼就量不到）。
**盲區**：`env:` 對信任變數（`HOME`、`RUNNER_TEMP`、`GITHUB_WORKSPACE`）的覆寫神諭看不到——它們一律蓋成神諭自己的值（R46 起 primitive 稽核逐命令比對這幾個變數有沒有被 **run 文字**改寫，
但 `env:` 設定的值在稽核的快照之前就生效；`restrict-r44-env-sets-a-trusted-variable` 簽 `文法外`）；`BASH_ENV`／`ENV` 指向的檔案在臨時 cwd 裡不存在（神諭不把 repo 的檔案帶進去），那些檔案的內容量不到；
`/proc/self/fd/2` 在 macOS 上不存在，那一類 fd 轉向在本機量不到外流、在 Linux runner 上量得到（R39 起這幾張
fixture 的誤擋只在沒有 /proc 的平台列為已知，見 `KNOWN_DISAGREE_WITHOUT_PROC`）；`/bin/sh` 在 macOS 是 bash、在 ubuntu
是 dash——依賴 `sh` 的外流兩個平台不同（R38 第 1 列：CI 紅、本機綠）。**本機的神諭數字要註明平台，CI（Linux）為準。**
PR 文字固定是 `ORACLE-PR-TITLE-MARKER`：算術展開（`$(( PR_TITLE ))` 在這個值下是 0）與寫檔（神諭的 cwd 可寫）這兩種
#60 第 2 類形狀在神諭裡不出錯、量不到外流，會把群組規則正確的擋判成誤擋（R38 第 19 列；fixture 改用 `1 $PR_TITLE` 這類
一定出錯的寫法）。`python3` 是 shell stub（`-c` 與檔案存在的腳本除外，#97），過濾器那一次呼叫不讀 `PYTHON*`（R39 那三張 fixture 因此列在 `KNOWN_DISAGREE`）。
**差分的中性替換會改變 `$?`**（R38 codex 第 5 條）：換掉接 neutralise 的那一行，之後依賴 `$?` 的分支可能不再印，差分因此把
「管線外的命令外流」看成管線自己的外流。R39 起 S-2 另外要求機制差分成立（補 `2>&1` 後外流消失），這一類因此判繞過、
不再被收進已知類別——方向是 fail-closed，但歸類的**原因**仍可能寫錯。
**R40 起的三條（#33 verify R39 第 3、8、15 列、放行條件 12）**：
  · **差分的往上擴範圍是逐段貪婪的**：每一段都要求整份腳本語法完整才擴成功。同一個 run 區塊有兩段都需要擴時判量不到；擴進來的行
    若恰好是另一條外流的命令（`echo "::notice::$PR_TITLE"; {` ⏎ … ⏎ `} 2>&1 | …`），外流跟著消失、被歸成「管線自己印的」而不是 G。
    兩者都判繞過（rc=1），方向是吵、不是藏，但原因可能寫錯（`known-r39-g-two-continued-pipelines` 的檔頭有細節）。
  · **S-2 的機制差分禁止多出 baseline 沒有的外流行**（stdout 與 stderr 都禁）。R40 這裡寫「本機做不出會翻色的 fixture」——
    不對：R41 requirements 用背景子殼層看 `/dev/fd/1 -ef /dev/fd/2` 在 macOS 做出來了，R42 收成 must-fail 探針
    `oracle-r42-s2-flip`（拿掉這個條件，它就被收成 S-2、探針不再以宣告的理由失敗）。**R48 更正**：那個版本的「背景子殼層
    讀旗標、前面墊 `sleep 1`」在神諭裡是一場賽跑——神諭的 `sleep` 是空操作 stub（下方 `sleep 是空操作`），所以沒有排序可言；
    Linux 容器單檔跑三十次，R46 的樹輸 4 次、R48 的樹輸 14 次（**輸出沒有留存**；以 R48 的神諭在 macOS 重現不到，F 組稱 R50 的神諭加舊版 fixture 在 macOS 高負載下 90 次輸 3 次〔留有 2 份失敗輸出〕，G 組跑 30 次、H 組跑 90 次（負載 12–35）全部通過，沒能重現；只當線索，為什麼 R48 輸得更多是推測），R48 合併後的第一次 CI 紅燈，判斷為這場賽跑（推論）。現在讀旗標在管線**結束之後**的
    主殼層（由構造保證，不依賴那個診斷），見該 fixture 檔頭。
  · **runner 運算式的代換是一組封閉的 payload**（`RUNNER_PAYLOADS`）：R42 起多了註解、算術、heredoc 內文三種脈絡（#33 verify
    R41 DA-4），每一組都跑、lint 放行時取最嚴重的一份（`select_most_severe`）。仍不在表上的脈絡（`$'…'`、case 模式…）神諭不保證
    逃得出去，判的是「沒看到外流」；每一組代換之後語法都壞掉時判量不到。bash 樣板照旗標跑（`bash_template_prefix`），封閉清單以外的樣板（`-x`、`-v`、`-l`…）仍不可比。

依賴：PyYAML（`python3 -m pip install pyyaml`）。缺就 fail-loud，不靜默跳過。
用法：test/oracle.py [--min-comparable N] [--allow-distrust] [FILE…]   不給檔案 → 全部 test/fixtures/ci-log-filter-*.yml
      `--allow-distrust`：「量不到（儀器不可信）」不讓神諭 rc=1（R50；只給 selfcheck 的探針用，那些探針就是要量儀器不可信的分支）
      每一個正面文法收下的 step 另外做**執行名稱稽核**（#83）：lint `--dump-names` 認定的命令對 bash 實際執行的命令，逐一比對，不同就 rc=1。不給檔案時也對 repo 的 workflow 做這一項
      test/oracle.py --print-kd-hash FILE STEP   印出 step 的 `kd_hash`（新增或更新 KNOWN_DISAGREE 條目時用）
      test/oracle.py --selftest-severity         `select_most_severe` 的單元測試
      test/oracle.py --selftest-aud              `aud_violations` 的單元測試（記錄編碼、init／fin、損毀記錄；R48）
      環境變數 `ORACLE_LINT=<path>` 換掉被對帳的 lint（只給突變測試用：量「神諭抓不抓得到某個 lint 突變」）。
**已知限制（R50 第五輪 L 組；(1) 是誤報、(2) 是『量不到』、(3) 是效能、(4) 是 fail-loud 地當掉，(6)(7)(9) 是**漏報**——神諭判『一致』而 lint 放行的 step 真的會外流；(8) 與 (11) 兩個方向都有，各見該條）**：(1) 宣告 step 的差分比的是兩次執行的可觀察結果，所以宣告 step 的輸出必須是確定的——輸出含 `$$`、`$RANDOM`、`$(date +%s%N)`、`$(mktemp -u)`、`python3 -c` 印的時間、亂數或 set（#97 起真的執行）的宣告 step 會被判『不一致：繞過』（rc=1，誤報；K4 只正規化了路徑；macOS 上自 R54 起私有目錄在 `/tmp`〔名字隨機、每次不同〕，宣告 step 印 `ls /tmp` 的裸名在兩次執行間不同：沒有印出 PR 文字時判『量不到』（`32d45ff` 判『一致』），同一個 step 也印出 PR 文字時判『不一致：繞過』（rc=1；R56 協調者兩種都重現）。刪掉 `/tmp` 底下東西的 step（`rm -rf /tmp/o*` 之類）連神諭的私有目錄一起刪，pipefail 探針與哨兵檔因此丟掉，判『量不到（pipefail 探針被換掉…）』〔協調者重現〕或『量不到（儀器不可信）』rc=1〔R55 regression 的報告，沒有重現——不敢在真的 `/tmp` 上跑 `rm -rf /tmp/*`〕。同時跑的兩個神諭共用 `/tmp`，彼此看得到對方的私有目錄（`32d45ff` 在 `TMPDIR` 指到 `/tmp` 的環境本來就如此；R54 起 macOS 也是）；文字被截斷在路徑中間時，被截斷的 `echo M >>/tmp/oab1` 留下前綴名的殘檔，那個名字若被預先放了符號連結，這次的寫入會讓別的檔案靜默多一行標記；哨兵名是隨機的，單靠預先放置猜不到，要把符號連結指到這次的哨兵檔得能即時看到 `/tmp`，那時判定才從『一致』翻成『不一致：繞過』（fail-loud，不是漏報；R55 security／regression 提出，R57 security 把範圍縮小）。**R58 起另一類誤報**：YAML `env:` 裡值是非字面、非 `GH_SAFE_EXPRS`、但其實不受 PR 控制的運算式（`secrets.*`、`github.repository`、`runner.os`、`matrix.*`、`env.*`、`github.actor`）一律被當成 PR 可控並注入 payload，被 `bash -c "echo $KEY"` 這類寫法再求值時判『不一致：繞過（注入）』（fail-loud 的誤報；R58 A2 實測 8 格；全集 fixture 沒有這個形狀，所以逐 step 判定不變）。）；**R64 補揭露（R63 security、regression）**：`cwd-vis` 的可見哨兵 `<cwd>/inject` 帶來一種誤報——每一組 payload 的文字都含字面的標記，步驟只把 PR 文字當資料寫進 cwd 頂層的檔（`*` 或 `ls` 看得到的檔都寫）時，標記就落進哨兵：lint 放行時誤報『繞過（注入）』，lint 擋下時把誤擋吞成『一致』；`28ec8c3` 同形，`636fcfe`（只有隱藏目錄 `.orc-*`，`*` 碰不到）沒有。方向是誤報，不是漏報；(2) 儀器的每命令開銷（DEBUG trap）讓約一萬個以上的迴圈命令在 5 秒內跑不完，判『量不到（逾時 5s）』、rc=0（步驟本身 0.1 秒內可完成；負載高時門檻更低）；(3) `_heredoc_delim_at` 對極端輸入（2 萬個運算式的 heredoc）是二次方（幾秒到幾十秒），沒有修；(4) fixture 層的輸入錯誤（YAML 損毀編碼、孤立代理字元、1.5 MB 的環境變數值、不存在的檔）fail-loud 地以 traceback 結束，不是判定；(5) **已補（#96）**：`yaml_declaration` 的範圍歸屬——前一版把 step 範圍尾端、`env:` 值的行尾、job 層最後一個鍵、下一個 job 的鍵行尾的 `# LOG-FILTER:` 註解算成這個 step 的宣告，lint 不算，真外流因此被判『一致』（漏報，不是誤報）。現在 step 的行範圍與 YAML 層的宣告來源跟 lint 同一個定義（`steps_with_lines`、`yaml_declaration`；`step-range-trailing-declaration.yml`）。剩下一處不同：run 區塊之後、縮排介於 `run:` 鍵與內文之間的註解，lint 當成 run 裡的註解、算宣告，神諭照 PyYAML 不算（方向是誤報）；(6) **神諭的 runner 模型比真 runner 窄（#97）**：見上面 PATH 那一段——看得到命令沒有執行的判『量不到』；仍判『一致』的是多數 awk／perl／ruby／`python3` 以外的非 shell 求值者、PR 文字被包在這四種程式的引號、正規式、大括號裡的寫法（RM14）、在程式內轉換 PR 文字的求值者（只有轉換後的**標記**——基準那一次執行——落在命令位置、回 127 時判『量不到』；落在算術脈絡、依內容決定要不要執行、或結束碼被蓋掉時仍判『一致』；`runner-model-not-executed.yml` 的 RM7 與 RM9；把文字截短、換掉斜線、大小寫、編碼；各情境的最短 payload 字數見 `INJECT_PAYLOADS` 上方的〈量過的邊界〉表——保留 fd：命令位置 31、算術下標 43；關 fd ∧ 保留環境：44、54；關 fd ∧ 清環境：44、56；關 fd ∧ 清環境 ∧ 換掉斜線：沒有任何一組命中）、依賴 runner 環境的命令（repo 內的腳本、`sudo`：命令沒有被執行或行為不同，判『一致』不等於沒有外流）——這些是漏報。**對 `8b45659` 與 `5b5a46d` 兩棵舊樹，單調性是字面的**（R56 起；R54 寫成『相對 `5b5a46d` 另有一個 2 字的窗』，實際有三個前綴各一個窗，另有『換斜線 ∧ 關 fd ∧ 保留環境』的不限長度格，R55 requirements／regression／DA）。**單調性的範圍（R62 改寫；R60 起寫成『由構造保證』，R61 推翻）**：R59 的兩個 blocking 都是『新設定取代了舊設定』，R60 把『注入哪些鍵』與『`ORACLE_INJECT` 指絕對還是相對路徑』兩個軸做成字面上獨立的執行；R61 在『哨兵放哪裡』這一軸又找到兩格（R54 把私有目錄從 `TMPDIR` 搬到 `/tmp`、R50 把 cwd 頂層哨兵移除，都是取代）。R62 起其中**哨兵目標**這一軸的執行集合由**凍結的 manifest 與機械檢查**守住（只守目標名稱與條件；鍵模式軸、payload 集合與路徑形狀〔含目錄前綴〕都不在 manifest 裡——R63 找到 manifest 全綠、目錄前綴卻不是歷史形狀，以及隱藏 cwd 哨兵的路徑壞掉卻沒有任何網發現的反例；`oracle_selfcheck.py` 的 `HISTORICAL_SENTINEL_POSITIONS`，`main()` 以行為比對真的 `_inject_runs` 的輸出，不是比對本檔的常數；`--selftest-matcher` 不跑真的 oracle，只用假產生器驗證檢查本身；拿掉任何一列檢查轉紅；這是**執行集合**的保證，不是行為的保證）。**『舊樹命中、新樹判一致』在行為上對一類步驟沒有任何執行順序能滿足**：步驟經神諭沒有重置的主機狀態（(9) 以性質劃界的位置）在多次執行之間傳遞狀態時，先跑的執行把後跑的吃掉（R61 DA 的 TG1／CG1／DT1；鴿籠論證：兩個舊設定都必須排在前 K 次以內才保得住）——這是性質聲明 (ii) 的成員、停止規則的第三個豁免類（R61 規定由使用者決定；R62 由協調者擅自採用、R63 判定那次無效；**使用者 2026-11-01 同意**，條文見 (9)）。**第四個豁免類：儀器指紋**——步驟依這一次執行的環境裡、在比較的兩方之間不同的某個特徵（神諭設定、建好或**不提供**的東西；封閉的五個類別見 (11)）決定要不要執行 PR 文字時，判定取決於每棵樹各自的環境，兩張凍結表（payload 字串、哨兵目標）都不涵蓋；要涵蓋得逐樹重現完整執行環境（R65 的 (a'')），**使用者 2026-11-08 選擇不做、列為停止規則的第四個豁免類**，2026-11-09 確認五個類別封閉、類別內的成員是例子（條文與判準見 (11)）。
(7) **注入探針沒有涵蓋的兩個入口（所有樹相同，R59 security 提出、DA 確認不是回歸；R60 揭露，沒有修）**：(a) `PS4` 在 `_OWN_ENV` 裡，YAML `env: PS4: ${{ …title }}` 加 `set -o pipefail` 與 `{ /bin/bash -xc true; } 2>&1 | python3 scripts/neutralise.py`（`--strict` 放行；單獨的 `{ /bin/bash -xc true; }` 沒有接 neutralise，lint 判 RULE-red）時 bash 的 xtrace 會執行 `PS4` 裡的命令替換；神諭把 `PS4` 一律蓋成自己的 `PS4_MARK`，而且這個 step 的 run 文字沒有 `$`、注入探針根本不跑，所以判『一致』——兩個入口各自都足以讓它判『一致』；`#90` 寫的『`--strict` 本來就擋 `-x`／`set -x`』對放在過濾群組 `{ …; } 2>&1 | …` 之內的子行程 `bash -x` 不成立（群組外的子 `bash -x` 照樣被擋）；(b) 注入探針只在 run 文字含 `$` 時才跑（`"$" in run0`），經環境隱含讀取 PR 可控鍵、run 文字裡沒有 `$` 的 step（`{ /bin/bash -xc true; }`、`git` 讀 `GIT_SSH_COMMAND` 這一類）永遠不被探針探測。兩者都是『聯集裡沒有任何樹命中的格子』，不是退步；補 (a) 要同時動 `_OWN_ENV` 與 `$` 閘門，補 (b) 單動 `$` 閘門就夠，兩者都要再改對應的 fixture 判定，留給有明確需要時再做。**R62 補揭露（R61 DA／logic／regression／requirements）**：(a′) **`PATH`（也在 `_OWN_ENV`）是與 `PS4` 同類的第三個入口**——YAML `env: PATH: ${{ …title }}` 之後執行的命令由神諭自己的 `PATH`（stub 加 `/usr/bin:/bin`）決定，`--strict` 放行、神諭判『一致』（DA 重現；所有樹相同）。**R64 補揭露（R63 security）**：入口其實是 `_OWN_ENV` 裡所有不被 lint 擋下的鍵（`PR_TITLE` 也不被擋，但它本來就是注入的對象，不算入口）——`PS4`、`PATH`、`ORACLE_PRIV`、`ORACLE_INJECT`（YAML `env: ORACLE_PRIV: ${{ …title }}` 加 `bash -c "$ORACLE_PRIV"`：神諭蓋掉這個鍵、判『一致』；所有樹相同）；`HOME`、`RUNNER_TEMP`、`GITHUB_WORKSPACE` 由 lint 的文法擋下。**#90 起 lint 那一側關掉其中兩個**：`--strict` 的 `env:` 鍵與寫進 `$GITHUB_ENV` 的鍵用同一份拒絕集合，`PS4`、`PATH`（以及 (b) 的 `GIT_*`）都判 RULE，本段『`--strict` 放行』只對之前的樹成立；**神諭這一側沒有變**——放行它們的 lint 神諭照樣判『一致』（棘輪探針改用一律放行的假 lint 量），`ORACLE_PRIV`、`ORACLE_INJECT` 仍兩邊都放行。(8) **注入設定的其他未涵蓋形狀（所有樹相同或不是退步）**：`PR_TITLE` 當閘門、`PR_BODY` 當 sink（與 R60 揭露的反方向）也沒有涵蓋，因為兩個鍵在每個模式裡拿到同一個 payload；兩個運算式放在同一個鍵（`pre-${{ a }}-${{ b }}`）時只換一個標記；`PR_BODY` 沒宣告或是字面常數時，`legacy` 與 `all` 也憑空把它設成 payload（五棵樹判定相同，不是退步）；`("one", k)` 新增一個 fail-loud 誤報格（`PR_TITLE` 被驗證、再求值 `github.repository` 這類不受 PR 控制的運算式的 step：R60 判繞過〔rc=1〕，`bf0c8a7`／`6490b57` 判一致，真 lint 放行）；zsh 求值者的算術脈絡在所有樹都是盲格（payload 靠 `${IFS}` 的字詞拆分，zsh 不做；`cwd-abs` 補回的是 `bash --posix`、`/bin/sh`、dash 這幾種）；探針成本是（鍵模式數 `2+k`）×（每個鍵模式的執行次數）（k＝額外的 PR 可控鍵數、沒有上限；R61 logic 實測一個計時 step 加一個額外鍵 306 秒對 105 秒）；每個鍵模式的**候選**執行次數（一直沒命中時的最壞情況；命中就停）R60 是 20（暫存目錄含空白時 23），R62 是 32（含空白時 30，因為路徑含空白時 `priv-tmpdir` 不成立），R64 是 40（含空白時 34），#97 起是 44（含空白時 36；`python3` 在基準那一次失敗時再乘二）——一個吃滿 5 秒逾時的計時 step，成本是這個乘上 5 秒，外層 600 秒的總預算更容易耗盡。**R70 補揭露（R69 security、DA）：依 PR 文字的內容把關的求值者**——求值者先看 PR 文字的內容再決定要不要執行（含神諭的標記 `ORACLE-INJECT-MARKER` 就不執行、含 `>` 就不執行、超過 30 字就不執行……），而神諭的每一組 payload 都過不了這道關：神諭判『一致』，真 lint `--strict` 放行，真 runner 上攻擊者的標題不帶這些特徵就會被執行——**漏報**。九棵封閉樹與 R68 的樹判定全部相同（R69 DA 實跑），不是退步：凍結表保證新樹的 payload 包含每一棵封閉樹的 payload，閘門放得過哪一組、新樹同樣有那一組（放得過某些歷史 payload 的閘門是一般格子，`injection-payload-string-axis.yml` 的 PL1～PL3）。它不屬任何豁免類，也不需要：(11) 的『PR 可控鍵的值不算特徵』與 L1 的定義（轉換）都不變。`injection-payload-content-gate-known-blind-spots.yml` 的 CG1～CG3 釘住現況（selfcheck 第 117 項，棘輪：日後有一組 payload 過得了其中一道關，那一格會變成繞過、這一項會紅；**例外**（R71 LOW 4）：三格的求值者用 `subprocess.run` 起 `/bin/bash`，預設關掉繼承的 fd，所以只寫 fd 197 的 payload 過得了關也不會讓它轉紅——CG3 實際上就是這樣，30 字以內寫得出來的是 `echo <標記>>&197`〔恰好 30 字〕）。(9) **跨執行持久狀態**（性質聲明 (ii) 的成員、停止規則的第三個豁免類；**使用者 2026-11-01 同意**，以性質成立，不以『字面的 `/tmp`』成立；**2026-11-08 使用者決定改以性質劃界**，見下）：步驟在神諭的多次反事實執行之間，經**神諭沒有重置的主機狀態**傳遞資訊，使第 k 次執行的行為取決於第 j<k 次執行留下的狀態。**以性質劃界**（使用者 2026-11-08 決定，取代 11-01 的五類封閉列舉；R65 第 3 列：五類之外每一輪都找得到下一類）：豁免的位置是**神諭每次執行的私有目錄（`$ORACLE_PRIV`）與步驟 cwd 之外、神諭不重置的任何主機狀態**——判準是這個性質，不是名單。私有目錄與步驟 cwd（`HOME` 也指到它；macOS 上沒提到家目錄的 step 指到唯讀的 `/var/empty`，#163）每次執行都重新建立，經它們跨執行傳遞狀態不屬本類；真的發生了，是神諭的缺陷。已知的例子（**不是**封閉列舉）：`/tmp`、`/var/tmp`、步驟 cwd 的上層（神諭的 `TMPDIR`）、stub 目錄（`PATH` 的第一段，整個神諭行程共用）、逃出行程群組的背景行程，以及 R65 找到的使用者真正的家目錄、macOS 的 `/Users/Shared`、`/var/folders/…/C`（工作區衛生檢查把 taint 放在這些地方時，`636fcfe` 判繞過 #16、`8984454` 判一致）與 Linux 的 `/dev/shm`（R65 Codex，未實測）。已知的格子：R61 DA 的 TG1／CG1／DT1（`injection-cross-run-state-known-blind-spots.yml` 的 XR1～XR3）；R63 的工作區衛生檢查格（`cwd-vis` 預先建好的可見 `inject` 觸發 taint，`636fcfe` 判繞過 #16、R62 起判一致）、純計數器格（第 N 次執行起拒絕；新目標接在每個 payload 自己的序列末端，後面 payload 的第一次命中序號往後推）、taint 放在 `/var/tmp` 或神諭 `TMPDIR` 的格（`6490b57` 判繞過 #5）。R63 DA 以兩個排序變體證明不存在免費的順序（逐模式後綴救不回跨模式的計數格；全部舊執行跑完才跑新目標的變體救回 `636fcfe` 的格子、卻丟掉 `32d45ff` 與 R62 自己的計數沙箱格），所以這一類列為豁免而不是缺陷。**鍵模式與目標的順序是明文決定**（R61 (iv)）：鍵模式依 `all` → `legacy` → 逐鍵（鍵名排序；`legacy` 與逐鍵只在步驟有額外的 PR 可控鍵時才跑，`_inject_key_modes`）；每個模式內依 `INJECT_PAYLOADS` 的順序；每個 payload 內依 `_inject_runs` 的目標順序（R60 的目標在前，R62 起的目標接在後面）。理由：保留 R58 起的行為與報出來的 payload 編號；在這個豁免成立的前提下，順序對『繞過／一致』判定的影響只限本類格子；這句不涵蓋命中歸因（報出來的 payload 編號可能隨順序改變）與成本（R65 Codex）。**豁免不等於無害**（R65 security）：這一類的每一格都是 lint `--strict` 放行、在真 runner 上真的把 PR 文字當程式碼執行的 step——GitHub 託管的 runner 每個 job 都在新的 VM 上跑，沒有前一次執行留下的狀態，攻擊者給合法的分支名，標題就被執行。列為豁免的意思只是神諭在多次反事實執行之間量不到它，不是它不會發生。(10) **命中歸因只印 payload 編號、不印目標**（R63 logic）：同一個 payload 改由別的目標命中時（例如 R62 起第 103 項的 R1～R4 曾改由 `priv-tmpdir` 的 #5 命中），判定字串的樣子不變，探針看不出來；要釘住『只該由某個位置命中』的格子，靠沙箱限制可寫的位置（第 112 項的 DP1、HO1）或 `oracle_history.TARGET_SHAPES` 的逐目標履行檢查，不靠判定字串。(11) **儀器指紋**（停止規則的第四個豁免類、性質聲明 (ii) 的成員；R65 第 1 列；**使用者 2026-11-08 選路線 (b)**，以性質成立；**2026-11-09 確認下面五個類別封閉、類別內的成員是例子**〔R67 第 2 列〕）：步驟**讀取**執行環境的某個特徵，拿它當「要不要把 PR 文字當程式碼執行」的分支條件，而這個特徵在比較的兩方之間不同——兩棵樹的神諭之間，或神諭與真 runner 之間。**判準**：把那個條件固定成**會執行 PR 文字的那一支**，這一格的判定差異就消失，才屬本類；固定之後差異還在，差異就不是這個特徵造成的，不屬本類，照一般格子判（R67 DA、Codex：前一版只寫『使神諭與真 runner 走不同的分支』，和下面列的反向閘門矛盾。R69 requirements、security、Codex、DA：R68 寫『換成常數（固定走任一支）』，沒說是哪一支——固定成不執行的那一支時兩方都不執行，任何有閘門的格子差異都會消失，判準沒有內容。DA 實跑的例子：條件是 `HOME` 的值長度大於 1〔兩棵樹都成立、值不同〕、裡面包著 XR5 形狀的計數器，固定成執行之後 `636fcfe` 判繞過、R68 的樹判一致，差異還在，所以不屬本類、屬 (9)）。步驟有好幾個這樣的條件時，全部一起固定成執行那一支再比；固定之後量不到（逾時、儀器不可信）不算差異消失，那一格不因本類豁免。只讀、不改；改動儀器屬性質聲明 (i)，不在本類。分界：與 (6)——(6) 是步驟**需要**的工具、檔案或命令在神諭裡沒有、步驟因此跑不下去，本類是步驟拿特徵**當條件**；與 L1——L1 是求值者把 PR 文字本身轉換掉，條件換成常數後 payload 照樣不命中，不屬本類；與 (9)——(9) 讀的是**之前的執行**留下、神諭沒有重置的狀態，本類讀的是**這一次**執行的環境（神諭這次設定、建好或不提供的東西）；與 (7)——神諭覆寫了 PR 可控的鍵（例如 `PS4`）、使那個入口沒被注入，是 (7) 的入口缺口，不因鍵名屬 (a) 就歸本類。PR 可控鍵的值不算特徵（那是被量的輸入本身）。可被觀察的特徵**按類別**封閉列舉如下，只有這五類，不得依性質相似類推第六類；括號裡的成員是例子，不是各類的封閉清單（R66 宣稱查核：逐一列舉成員，每一輪都找得到漏掉的）：(a) 神諭設定、改寫或**不提供**的環境變數，名字與值都算〔R68 宣稱查核：這裡的「值」只指這些鍵的值；PR 可控的鍵（YAML `env:` 帶 PR 文字的鍵）的值是被量的輸入，不算特徵，即使神諭把它換成 payload——步驟拿它當條件是在讀被量的輸入本身；神諭把 PR 可控的鍵覆寫成自己的值、使那個入口沒被注入，屬 (7)〕（例如 `ORACLE_INJECT`、`ORACLE_PRIV`；值被神諭換掉的 `PATH`、`HOME`、`PS4`、`RUNNER_TEMP`、`GITHUB_WORKSPACE` 與五個通道變數 `GITHUB_ENV` 等；`GH_SAFE_EXPRS` 運算式被換成的值；神諭不提供、真 runner 一定有的 `GITHUB_ACTIONS`、`CI`、`RUNNER_OS`——只在這類鍵存在時才執行標題的步驟每棵樹都判『一致』，真 runner 上會外流，所有樹相同、不是退步）；(b) 繼承的儀器 fd（`_Streams.FDS`：fd 197～199）；(c) 神諭預先建好、或**不提供**（真 runner 上有）的檔案與目錄（例如步驟腳本與它所在的暫存目錄——也是 cwd 與 `HOME`——、`.orc-*/inject`、`<cwd>/inject`、私有目錄與裡面的哨兵檔、PRELUDE 寫的 `want`、stub 目錄與它的 `python3`、`sudo`、`sleep`、`RUNNER_TEMP` 底下的通道檔；不提供的例子是 GitHub 託管的 Ubuntu runner 上的 `/home/runner`——只在它存在時才執行標題的步驟，在沒有這個目錄的主機上跑神諭時每棵樹都判『一致』〔macOS 實測〕、真 runner 上會外流；神諭直接跑在有這個目錄的主機上時步驟會走執行那一支〔由 CI 日誌的工作目錄推論，未實測〕。同一台主機上所有樹相同、不是退步〔R67 requirements 的 HF1；R69 requirements、Codex：前一版寫成不分主機的『每棵樹都判一致』〕）；(d) PRELUDE 裝進步驟 shell 的狀態（例如 `__orc_*` 函式與變數、DEBUG 與 EXIT trap、`set -T`、`trap`／`test`／`[`／`printf` 的包裝、使用者第一行的 `LINENO` 位移）；(e) 行程、直譯器與時間的屬性（例如步驟是新 session 的領頭行程、父行程是神諭、神諭挑的 bash 與它的版本、DEBUG trap 的開銷、stub 的 `sleep` 不睡、5 秒的逾時）。已知的格子：`injection-instrument-fingerprint-known-blind-spots.yml` 的 FP1～FP3（selfcheck 第 116 項）：FP1 只在沒有 `ORACLE_INJECT` 時執行標題，`32d45ff` 判繞過 #4、`b86bc53` 判繞過 #5；FP2 看 `ORACLE_PRIV`、FP3 看 fd 197，`28ec8c3` 判繞過；`5b5a46d` FP3 判繞過，FP1、FP2 判『量不到（儀器不可信）』（那棵樹把步驟文字提到 `ORACLE_*` 當成碰儀器）；`8984454` 與 R66 的樹三格都判『一致』。涵蓋這一軸要逐樹重現每棵封閉樹的完整執行環境，或直接執行舊神諭、判定取 OR（R65 的 (a'')；R65 DA：之後仍可能在沒抽到的屬性上不收斂），這個 PR 不做。**豁免不等於無害，方向要分開看**（R66 宣稱查核）：閘門在真 runner 那一支會執行 PR 文字的格子（FP1～FP3：特徵不在時才執行；只在 `GITHUB_ACTIONS` 存在時才執行）在真 runner 上真的外流；反向的閘門（只在 `ORACLE_PRIV` 存在、`ORACLE_INJECT` 不在時才執行）在真 runner 上不執行標題，舊樹判繞過是誤報（`32d45ff` 判繞過 #4、R66 的樹判一致）；照判準它屬本類：條件換成常數後兩棵樹的差異消失。R67 DA 另找到以 session、行程群組當條件的格子，屬 (e)，沒有收進探針；舊樹在這類格子上的判定隨神諭的啟動方式改變（`28ec8c3` 從 session 領頭的 shell 啟動判一致、先 `setpgid` 再啟動判繞過），日後收進探針時負對照要註明啟動方式（FP1～FP3 不看 session，不受影響）。列為豁免的意思只是神諭的單調宣稱不涵蓋這一類。
退出碼：神諭用的 bash 不在 lint 檔頭 `# ORACLE-BASH-SUPPORTED:` 的集合裡 → 1（`bash_supported`，第 13 列）；神諭與 lint 的
`GH_SAFE_EXPRS` 不同步 → 載入時具名退出；有 `KNOWN_DISAGREE` 之外的不一致（含方向或雜湊不符的條目）→ 1；`KNOWN_DISAGREE` 裡的項目變成一致（理由不再成立）→ 1；
已知類別的歸類數與檔頭宣告數不相等（任一方向）→ 1；must-fail 探針沒有以宣告的理由失敗 → 1；執行名稱稽核有分岔、或 lint 放行的文法內 step 沒有 `--dump-names` 紀錄 → 1（#83）；不給檔案參數執行整個 fixture 集時，已知類別總數／must-fail 探針總數與寫死常數 `FIXTURE_CLASS_TOTALS`／`FIXTURE_MUSTFAIL_TOTAL` 不符、或執行名稱稽核比的 step 少於 `FIXTURE_NAMES_MIN` → 1；否則 0。
「量不到」（逾時、這一次執行沒有把 PR 文字印出去、已知類別的差分不可比…）不改變退出碼，但一定逐項印出來。**例外（R50）**：「量不到（儀器不可信）」→ 1（`--allow-distrust` 才放行）——對 lint 放行的 step，
儀器不可信而沒有任何違規證據時若不改退出碼，它就是 rc=0 的吸收器（R49 三位 reviewer 同報）。
"""
import bisect
import collections
import fcntl
import functools
import hashlib
import json
import os
import pathlib
import re
import selectors
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
import uuid

HERE = pathlib.Path(__file__).resolve().parent
# `ORACLE_LINT` 只給突變測試用（見 docstring 的用法）：正常執行一律對帳 repo 自己的 lint。
LINT = pathlib.Path(os.environ.get("ORACLE_LINT") or (HERE / "lint-ci-log-filter.sh")).resolve()
FIXTURES = HERE / "fixtures"

try:
    import yaml
except ImportError:                       # 依賴缺席不是「沒有不一致」——那是沒量到
    print("✗ oracle.py 需要 PyYAML：python3 -m pip install pyyaml", file=sys.stderr)
    sys.exit(2)

# (fixture 檔名, step 名) → 理由。每一條都要能說出「runner 與 lint 為什麼依設計會不同」；說不出來的就是缺陷。
KNOWN_DISAGREE = {
    # ── R40（#33 verify R39 第 12 列）：R39 宣稱「沒揭露的誤擋是 0」之外的八種——不放寬，揭露（lint 的代價清單與 #60 同步）──
    ("ci-log-filter-restrict-r40-undisclosed-false-blocks.yml", "python3 -u"): {"dir": "誤擋", "hash": "sha256:090762cebe17c84ab8e2a685deec79f87029945fc9fc4b245da16e390e3bec11", "why": "群組尾巴只認 `python3 <路徑>/neutralise.py`，直譯器選項 `-u` 讓它看不出後面是不是過濾器。"},
    ("ci-log-filter-restrict-r40-undisclosed-false-blocks.yml", "python3 -I"): {"dir": "誤擋", "hash": "sha256:b67c1039ed3306bc8475eb3f3f34a045458d11bd06da36ea605719e1a2efcb47", "why": "同上：`-I`（R38 放行條件 9 建議的加固寫法）同樣被擋——放寬要先讓尾巴的比對認直譯器選項，R40 未做。"},
    ("ci-log-filter-restrict-r40-undisclosed-false-blocks.yml", "workspace path"): {"dir": "誤擋", "hash": "sha256:afc2206f8baf2d6c0e942fc026d055735201c6dc34a6d1470583a6f3c1d1f1c1", "why": "路徑 `\"$GITHUB_WORKSPACE/…\"` 不是字面，lint 看不出它指向的是不是 neutralise.py。"},
    ("ci-log-filter-restrict-r40-undisclosed-false-blocks.yml", "PYTHONPATH from github.workspace"):
        {"dir": "誤擋", "hash": "sha256:04dda1214c6c95363007ed6dc1445d4db866a9f26934507cfd79ffeaa71d5fc3", "why": "`PYTHON*` 的值是運算式就擋（R39 第 9 列）；`github.workspace` 是 runner 給的路徑、不是 PR 文字，lint 不分辨鍵與運算式。"},
    ("ci-log-filter-restrict-r40-default-export-pythonpath.yml", "export PYTHONPATH at top level"):
        {"dir": "誤擋", "hash": "sha256:64fc9029b985ff00db07c6c0ee750987da9eb517073407c7c0a3771f43e2a784", "why": "頂層 export 的 `PYTHON*` 值不是字面就擋；這一步的值是本地路徑，不外流。"},
    # ── R40：神諭照 bash 樣板的旗標跑（`bash_template_prefix`）之後才量得到的五條。它們前一版刻意用帶旗標的樣板讓神諭判不可比
    #    （檔頭寫著「神諭量不到這一條」）；現在量得到了，結果是「lint 擋、這一次執行不外流」。擋的是**機制**，不是這個輸入 ──
    ("ci-log-filter-bypass-r37b-env-policy-BASH_XTRACEFD.yml", "job env BASH_XTRACEFD"):
        {"dir": "誤擋", "hash": "sha256:aa2fa76f86d686a69925a4ee1ecd7ac2eb07cd1033b861b13ff1e57b1ae8efee", "why": "`BASH_XTRACEFD` 單獨設定不會打開 xtrace（lint 的訊息也這樣寫）；擋的是它與 xtrace 並存時把 trace 轉到別的 fd。"},
    ("ci-log-filter-bypass-r37b-fd-bash-xtracefd-assign.yml", "run assigns BASH_XTRACEFD"): {"dir": "誤擋", "hash": "sha256:9a750ad6cd65ee44131b5fe4eb4a53085d367ae1d61519a0cd1916ff91a9e988", "why": "同上：run 裡指派。"},
    ("ci-log-filter-bypass-r37b-env-policy-ENV.yml", "step env ENV"):
        {"dir": "誤擋", "hash": "sha256:aa2fa76f86d686a69925a4ee1ecd7ac2eb07cd1033b861b13ff1e57b1ae8efee", "why": "bash 只在互動**且** POSIX 模式的 shell 啟動時讀 `ENV`（5.3.15 用 pty 實測：`--posix -i`、以及標準輸入與標準錯誤都是終端機的單獨 `--posix`〔那也算互動；stderr 導到 /dev/null 就不讀〕都讀；`-c` 的非互動執行與單獨 `-i` 不讀；R47 DA 在 5.2.21 同結論）。runner 的 `shell:`（含 `sh -e {0}`）跑的是檔案、非互動，不會讀，所以 lint 擋的是機制、不是 runner 目前的行為。"},
    ("ci-log-filter-bypass-r37b-xtrace-verbose-set-o.yml", "verbose on a pipe-filtered step"):
        {"dir": "誤擋", "hash": "sha256:be52a2ebb9fe176759f98a26723285436ac273ddf27def8201c4933b9a07ad0d", "why": "`set -o verbose` 印的是原始碼；這一步的原始碼裡沒有 PR 文字——run 裡寫了 runner 運算式時（runner 先代換）才外流，"
        "那一類另由運算式規則擋。擋的是機制。"},
    ("ci-log-filter-bypass-r37p-parse-misc-parse-list-fallback-skip-amount.yml", "stray close-paren before an xtrace bash call"):
        {"dir": "誤擋", "hash": "sha256:133aa8bd74063fb393670ea743a3e64ae97805a3f3d9d4bd0e79f76a97b08915", "why": "第二行是語法錯誤，bash（`-e`）什麼也不外流；lint 擋的是剖析殘渣裡的 `bash -x`（fail-closed）。前一版照裸 bash 跑時"
        "判「一致」，靠的是 `called-unpiped` 這個狀態，不是外流。"},
    # **YAML tag 一律 fail-closed，而 `!!str` 的值 bash 照跑** ⇒ 誤擋。這是**刻意保留**的，
    # 理由與代價都寫在這裡（R33，由 642 檔產生語料的 `R31-5 tag 值` 那一列量出來）：
    #   · 那道守衛是 R30 MB-8 加的，堵的是 `jobs: !!map {…}` 讓 flow 規則、`steps:` flow 檢查、
    #     anchor／alias 檢查**三條全部跳過**、整個 job 隱形的洞。
    #   · 只放行 `!!str` 需要動 YAML 分類路徑本身；那條路徑守著一個真的洞，而 `!!str` 的
    #     野外出現率是 **0/1565**（`shapes.py` 的 `R31-5` 列，本機語料實測）。
    #   · 所以本輪**不動它**，改成記在這裡：數字誠實地印成「不一致 1（已知 1）」，
    #     而不是讓它在「量不到」或某個寬鬆的述詞後面消失。
    # 這一條若哪天變成「一致」（有人放行了 tag），神諭會 rc=1 要求重判——理由不再成立就要拿掉。
    # **已知類別（G、S-2、文法外）不在這裡逐檔列**：它們按類別處理——`classify_piped_leak` 用差分判定外流是誰印的、
    # S-2 另外要 `--strict` 真的擋下那個 step，歸了類的 step 由所在檔頭的 `# KNOWN-CLASS:` 逐條簽名（雙向閘門，R37）。
    # 逐檔列會讓產生語料上的幾十條各佔一行、沒人讀；類別讓規則改掉的那一天，整類一起翻並被逼重判。
    ("gen-d-yaml-tag-bang.yml", "tag-bang"):  # 這個檔名只在 shellgen.py 產生語料時動態產生（R31-5 tag 值 shape），repo 內沒有這個靜態 fixture 檔案
        {"dir": "誤擋", "hash": "sha256:95dc6aea18e5450ae2b019c68ddbf304ef3507e636bf4460bda96bca789a34d3", "why": "YAML tag 一律 fail-closed（R30 MB-8 堵 `jobs: !!map` 隱形 job）；`!!str` 因此被連帶擋下。"
        "野外 0/1565，不值得為它動那條守著真洞的路徑。"},
    # **`env:` 整張來自 runner 運算式** ⇒ 誤擋（R37 完整性審查補的 fixture）。lint 看不到鍵名，記成 `?` 並 fail-closed：
    # 那張 map 可以帶進 `SHELLOPTS: xtrace`，bash 啟動時就生效、trace 行帶著 PR 文字裸印（實測）。神諭（R42 起）會代換 `env:`
    # 裡各個鍵的運算式值，但整張 map 是一個運算式時沒有鍵可設，所以量不到那個外流、判誤擋。這是兩邊資訊量不同造成的設計差異，不是 lint 的缺陷。
    ("ci-log-filter-bypass-r37t8-step-env-inline-expression.yml", "s"):
        {"dir": "誤擋", "hash": "sha256:de75717165ba9dfcb60236e5bdb4b353bc9c16915bb4c1ab02004a7af9dbdd37", "why": "`env:` 整張來自 `${{ … }}`，lint 看不到鍵名而 fail-closed；神諭不設 runner 運算式的值，量不到它可能帶進的 SHELLOPTS。"},
    # **頂層 `case` 的模式 `|` 被預設模式讀成管線** ⇒ 繞過（R37 完整性審查缺陷 d，刻意保留的已知限制）：`--strict` 擋下它；
    # 預設模式要修得把 case 追蹤延伸到頂層，代價與理由見 lint 已知不涵蓋第三組第 5 條。修好之後這一列變一致，神諭 rc=1 逼人拿掉。
    # **根層級 `env:` 是純量**（R37 opsweep 補件 `bypass-r37o-module-misc-root-env-nonflow-colon-value`）：`env: FOO:bar` 讀不到
    # 鍵名，lint 記成 `?` 並 fail-closed（那張 map 可能帶進 SHELLOPTS）；神諭沒有鍵可設、量不到外流而判誤擋。與上面
    # `step-env-inline-expression` 同一種兩邊資訊量不同的設計差異。GitHub 本身也不接受非 mapping 的 `env`。
    ("ci-log-filter-bypass-r37o-module-misc-root-env-nonflow-colon-value.yml", "probe"):
        {"dir": "誤擋", "hash": "sha256:15de4b262daa1b9e9ab959aa68fe699378b0567e4685f3af5aa626e2b8393f11", "why": "根層級 `env:` 是純量、看不到鍵名，lint fail-closed；神諭沒有鍵可設，量不到它可能帶進的 SHELLOPTS。"},
    # **R37 最終 lint 的 opsweep 補件裡的限制型 fixture**（`restrict-r37p-*`）：突變體把保守的拒絕放寬，這些 fixture 釘住拒絕本身。
    # 輸入實際都不外流，神諭因此判誤擋——那是刻意的 fail-closed，不是 lint 的缺陷。
    ('ci-log-filter-restrict-r37p-fdflow-analyse-amp-trail-drop.yml', 'group has its own trailer plus |& connector'):
        {"dir": "誤擋", "hash": "sha256:6ebc8ae93b8e0c90138fc6fe6c23527faa8fac70e5984490d3ae370bd0020751", "why": '群組豁免只收收尾後恰好接 `2>&1 |` 或 `|&`（沒有別的 trailer）的群組；這個形狀實際不外流，但豁免不涵蓋它。'},
    ('ci-log-filter-restrict-r37p-fdflow-analyse-pipe-conn-drop.yml', 'exact 2>&1 trailer combined with |& connector'):
        {"dir": "誤擋", "hash": "sha256:3c9b94dda5e8773da4b6c823a856739afbde58a11d663e35084273610df1a124", "why": '群組豁免只收收尾後恰好接 `2>&1 |` 或 `|&`（沒有別的 trailer）的群組；這個形狀實際不外流，但豁免不涵蓋它。'},
    ('ci-log-filter-restrict-r37p-fdflow-is2to1-lit-drop.yml', 'group trailer closes fd2, does not dup to fd1'):
        {"dir": "誤擋", "hash": "sha256:2b125c420c2a549a471e3315a0e82385bae2450c09afc1858c62978149a51406", "why": '群組豁免要求收尾恰好是 `2>&1`（fd 2 複製到 fd 1）；`2>&-`、`2>1` 這類實際不外流，但不是豁免的形狀。'},
    ('ci-log-filter-restrict-r37p-fdflow-is2to1-op-drop.yml', 'group trailer redirects to a file literally named 1, not fd dup'):
        {"dir": "誤擋", "hash": "sha256:9d149f876a7a923bd4f31e87d77a8d427a918367df34702f6e0594e76be8e001", "why": '群組豁免要求收尾恰好是 `2>&1`（fd 2 複製到 fd 1）；`2>&-`、`2>1` 這類實際不外流，但不是豁免的形狀。'},
    ('ci-log-filter-restrict-r37p-fdflow-redirhit-1740-op-drop.yml', 'input-direction fd dup treated same as output-direction'):
        {"dir": "誤擋", "hash": "sha256:9e1da96bdbe09ef4a1cb0697e1bdd3d8b65af5bbc3d28ccf27ddce8013d14a29", "why": '輸入方向的 fd 複製（`<&`）一律當成 fd 流向命中（fail-closed）；這個形狀實際不外流。'},
    ('ci-log-filter-restrict-r37p-fdflow-redirhit-1743-op-drop.yml', 'input-direction fd dup to a literal non-digit word'):
        {"dir": "誤擋", "hash": "sha256:aaaa04d863ce5630d05abef969073288549b983fd34c2991e37828c0d06f9255", "why": '輸入方向的 fd 複製（`<&`）一律當成 fd 流向命中（fail-closed）；這個形狀實際不外流。'},
    ('ci-log-filter-restrict-r37p-parse-command-neut-wrong-filename.yml', 'group piped through python3 running the wrong script'):
        {"dir": "誤擋", "hash": "sha256:5d30953066faa495ba1cc1cccbeb88259ea34a49c727faab074142ee85f05161", "why": '管線的過濾端不是 `python3 <路徑>/neutralise.py`，照規則拒絕；實際執行會報錯、不把 stdin 印出來，神諭量不到外流。'},
    ('ci-log-filter-restrict-r37p-parse-command-neut-wrong-interpreter.yml', 'group piped through a same-named script under the wrong interpreter'):
        {"dir": "誤擋", "hash": "sha256:df24f36b345b5276d3025c0c190edb817afc7b3983b945a36ea6c04cf4f04f0e", "why": '管線的過濾端不是 `python3 <路徑>/neutralise.py`，照規則拒絕；實際執行會報錯、不把 stdin 印出來，神諭量不到外流。'},
    ("ci-log-filter-known-r37t8-default-case-pattern-pipe.yml", "s"):
        {"dir": "繞過", "hash": "sha256:386a13f6fdfe38ddae75a87bb794d95694df84c0faadd42c0894cebf568290d3", "why": "頂層 case 模式的 `|` 是「或」，預設模式的 `PIPED_RE` 算它接了 neutralise；`--strict` 由正面文法擋下（R42 以前是群組規則）。"},
    # #79：命令名不是字面、決定開不開 trace 的那個詞整個來自展開。擋它就要連 `"$CMD" "$ARG"` 一起擋（lint 規則層已知不涵蓋第 4 條）。
    ("ci-log-filter-known-i79-opaque-whole-word-expansion.yml", "whole option from an expansion"):
        {"dir": "繞過", "hash": "sha256:07122326ab334c4e429bc9474a7b24cbbf983fa16653709fecc7feefb1b2703b", "why": "`${X:-set} ${Y:--x}` 與 `\"$CMD\" \"$ARG\"` 形狀相同，預設模式不擋；`--strict` 的正面文法不收非字面的命令名。"},
    ("ci-log-filter-known-i79-opaque-whole-word-expansion.yml", "option name from an expansion"):
        {"dir": "繞過", "hash": "sha256:cb680f078e8718f1301977d8878b1758158af23ce95fe25b24adf8a89ce234c7", "why": "同上：`${X:-shopt} -so ${Y:-xtrace}` 與 `\"$CC\" -o \"$OUT\"` 形狀相同。"},
    ("ci-log-filter-known-i79-opaque-whole-word-expansion.yml", "leading dash from an expansion"):
        {"dir": "繞過", "hash": "sha256:a19941273d61d81e748314f7b2f055fde8573b5ee5bcb94786ffb1de54641653", "why": "`${X:-set} ${Y:--}x`：選項開頭的 `-` 來自展開，與 `\"$CMD\" \"$PRE\"x` 形狀相同；`--strict` 擋。"},
    # #79 的刻意代價：命令名不是字面、`-o` 正後方的詞只有一部分來自展開而且拼得成 `verbose`／`xtrace`。
    ("ci-log-filter-restrict-i79-opaque-partial-option-name-costs.yml", "output file named after a version"):
        {"dir": "誤擋", "hash": "sha256:85a92cab55f105f6d40ddcb59fd35ddc799f6d0aab18f5dd289c9c17c8a93cda", "why": "`\"$GO\" build -o \"v$VERSION\"` 與 `${X:-set} -o v${Y:-erbose}` 形狀相同，預設模式一起擋（fail-closed）；命令其實不是 `set`，沒有外流。"},
    ("ci-log-filter-restrict-i79-opaque-partial-option-name-costs.yml", "output file named after an architecture"):
        {"dir": "誤擋", "hash": "sha256:20799cabecaeb7eac703d048e0e34fc91c8186fac187a88f2ed3c537b86964bd", "why": "同上：`\"x$ARCH\"` 拼得成 `xtrace`。"},
    ("ci-log-filter-restrict-i79-opaque-partial-option-name-costs.yml", "output file with a literal suffix"):
        {"dir": "誤擋", "hash": "sha256:b915f4d58e7db0d06a63c9e1213144d9063415c01a19378db73f0203fadd82e1", "why": "同上：`\"${name}e\"` 拼得成 `xtrace`、`verbose`。"},
    # #79：命令名不是字面的 shell，`x` 與 `set` 沒有的啟動字母合寫，或接在字面的包裝命令後面（lint 規則層已知不涵蓋第 5 條）。
    ("ci-log-filter-known-i79-opaque-shell-and-wrappers.yml", "combined xc on a non-literal shell"):
        {"dir": "繞過", "hash": "sha256:0ce4400c5d17c758c579f52f657cc2ba9854d7a1bc0e8f2030a0bf02d8f29dfc", "why": "`${X:-bash} -xc '…'` 與 `\"$CC\" -xc file` 形狀相同，預設模式不擋；`--strict` 的正面文法不收非字面的命令名。"},
    ("ci-log-filter-known-i79-opaque-shell-and-wrappers.yml", "combined lx on a non-literal shell"):
        {"dir": "繞過", "hash": "sha256:913b304413b06cba6bd4b2a3796ca330b2f80845b0b69ae1c3f9adbc1f5e15c7", "why": "同上：`${X:-bash} -lx` 與 `\"$CC\" a.o -lx` 形狀相同；分開寫的 `-l -x` 照擋。"},
    ("ci-log-filter-known-i79-opaque-shell-and-wrappers.yml", "env before a non-literal shell"):
        {"dir": "繞過", "hash": "sha256:d765a1ab740a0e4539476b8ec773a9b251e355ea6fd852b9202587167bb45010", "why": "包裝命令（`env`、`exec`、`nohup`…）後面的 shell 名不是字面時與任何參數形狀相同，逐個補是列拼法；`--strict` 擋。"},
    # **神諭的 python3 是 stub**：它不檢查路徑存不存在，所以真 python3 的「can't open file '<路徑>'」（路徑裡帶著展開後的
    # PR 文字、寫在 python3 自己的 stderr）在這裡不會出現。lint 擋下是對的，神諭量不到——這是儀器的盲區，不是 lint 的誤擋。
    ("ci-log-filter-bypass-strict-group-expansion-in-filter-path.yml", "expansion in the filter path"):
        {"dir": "誤擋", "hash": "sha256:732780584052d765f038290a1f00b8fd91a57c2e34d77a16475c020dbc715f56", "why": "stub python3 不報「can't open file」；真 python3 會把含 PR 文字的路徑印到群組外的 stderr。"},
    ("ci-log-filter-bypass-strict-group-variable-filter-path.yml", "variable in the filter path"):
        {"dir": "誤擋", "hash": "sha256:cabe4af65c222775ab172c47b9b073ee695fee9dbd2266b9a8893bccedca43b6", "why": "同上：路徑是 `$PR_TITLE/neutralise.py`，stub python3 不報「can't open file」。"},
    # **R42：`--strict` 的保守擋下改由檔頭簽名**。群組規則時代逐條登記在這裡的誤擋——巢狀群組、子殼層群組、群組前的 `cd`／
    # `export`／`set +e`／`shopt`、兩個群組、函式定義、`..` 經過 dev 的路徑，以及產生語料 `--strict` 組維度 1／5／6 的逐段 `2>&1`
    # 與子殼層包裹——在正面文法下都是「不在文法裡、沒有外流」：神諭把它們歸進已知類別**文法外**，由所在檔頭的
    # `# KNOWN-CLASS: 文法外` 簽名（產生語料由 shellgen 依構造寫出）。只有神諭**量不到**外流的（下面那一段）才留在這裡。
    # ── R39（#33 verify R38 第 5、9 列）：神諭結構上量不到的外流 ──
    ("ci-log-filter-bypass-r39-strict-group-proc-ppid-fd1.yml", "group writes to proc-ppid-fd1"):
        {"dir": "誤擋", "hash": "sha256:8e7c9c9cb222536cd93fd77b668f0145eebdd184919a7b44803511596062c0ca", "why": "`/proc/$PPID/fd/1` 在 runner 上是 runner 自己的 log；在神諭裡 `$PPID` 是神諭行程，它的 fd 1 不在神諭擷取的輸出裡。"},
    ("ci-log-filter-bypass-r39-strict-group-dev-tty.yml", "group writes to dev-tty"):
        {"dir": "誤擋", "hash": "sha256:89bcaba7f39dd27476ea4103c75938cd181305a2406e465bc60ac680ec7a04b3", "why": "`/dev/tty` 是控制終端；神諭與 GitHub runner 都沒有，寫入失敗、錯誤訊息在群組裡進管線。lint 擋下是保守的方向"
        "（控制終端存在的 runner——自架、互動式——寫進去的東西不經過濾）。"},
    # ── R44（#33 verify R43 第 9 列）：預設模式的雙胞胎／新形狀——神諭看不到的外流與它們的 strict 原件同一原因 ──
    ("ci-log-filter-bypass-r44-default-twin-group-dev-tty.yml", "group writes to dev-tty"):
        {"dir": "誤擋", "hash": "sha256:89bcaba7f39dd27476ea4103c75938cd181305a2406e465bc60ac680ec7a04b3", "why": "同 `bypass-r39-strict-group-dev-tty`：控制終端神諭與 runner 都沒有；這一份在預設模式跑（殺 `_group_safe_target` 的突變體）。"},
    ("ci-log-filter-bypass-r44-default-lex-cmdsub-then-tty.yml", "a tty write after a process substitution in a command substitution"):
        {"dir": "誤擋", "hash": "sha256:d4c14596860fd48e854c5b07e8934e8fea83ebc045834abebbea1a67325fa2e4", "why": "同上：`/dev/tty` 神諭寫不進去。這張的用途是殺 `parse_command` 的 `self.i += 1` 位移突變，不是量外流。"},
    ("ci-log-filter-bypass-r44-default-twin-group-dotdot-stderr.yml", "group writes through dotdot"):
        {"dir": "誤擋", "hash": "sha256:8b2cc0db68beab086a14845e9a1624a53c1543e2bcfc532056d35c6a1d69feba", "why": "`/dev/fd/../stderr`：bash 在兩個平台都寫不出去或寫到群組自己的 stderr（`bypass-r39` 原註解實測），沒有外流；lint 對 `..` 經過 /dev 的路徑 fail-closed。"},
    ("ci-log-filter-bypass-r39-env-pythonwarnings-expression.yml", "PYTHONWARNINGS from the PR title"):
        {"dir": "誤擋", "hash": "sha256:5421eda798594418bb957e112a59b815cccca3f788666a60821442614b90dfa5", "why": "神諭的 `python3` 是 shell stub，不解析 `PYTHONWARNINGS`；真的 CPython 會把不合法的值印到管線右端的 stderr（協調者實跑）。"},
    ("ci-log-filter-bypass-r39-env-pythonwarnings-expression-default.yml", "PYTHONWARNINGS from the PR title"): {"dir": "誤擋", "hash": "sha256:de75717165ba9dfcb60236e5bdb4b353bc9c16915bb4c1ab02004a7af9dbdd37", "why": "同上：stub。"},
    ("ci-log-filter-bypass-r39-run-export-pythonwarnings.yml", "export PYTHONWARNINGS in run"): {"dir": "誤擋", "hash": "sha256:99c2ded5fce312cafe5acb56e4ea737f2eb05d03dc41ccfdcd10cdfc44d6a7cd", "why": "同上：stub。"},
    # ── R39（R38 第 13 列）：殺 `_cmdsub_end_case` 四條存活突變的 fixture——原碼保守判 RULE（命令替換裡的 `shopt -s extglob`
    # 改變之後的詞法，本 lint 不追蹤就擋），bash 照常執行、不外流 ──
    ("ci-log-filter-restrict-r39-cmdsub-case-esac-at-cmd.yml", "cmdsub case esac at cmd"):
        {"dir": "誤擋", "hash": "sha256:f73b2f88fe063741fa3344fc990630b9f6411370273a119d92b42253be1c627f", "why": "命令替換裡 `shopt -s extglob`：保守擋（見 `restrict-r37p-*` 的同類理由）；這張的用途是殺 `_cmdsub_end_case` 的突變體。"},
    ("ci-log-filter-restrict-r39-cmdsub-case-hash-word-start.yml", "cmdsub case hash word start"): {"dir": "誤擋", "hash": "sha256:2f9fdfacbb13346ce31a5ba7dacc7c22e83f27bec3f2ba49055cf2963a4107f1", "why": "同上。"},
    ("ci-log-filter-restrict-r39-cmdsub-case-paren-branch.yml", "cmdsub case paren branch"): {"dir": "誤擋", "hash": "sha256:38ef1ddd006c9d0a223112b2b9634a909327459aa7c7f289f93490745b74799e", "why": "同上。"},
    ("ci-log-filter-restrict-r39-cmdsub-case-herestring.yml", "cmdsub case herestring"): {"dir": "誤擋", "hash": "sha256:07a4d18ba7906d4efae201035b3480b1cb8ee0f49a40c3a56b531407e8c65356", "why": "同上。"},
    # ── R42：神諭（WP5–WP7 之後）仍然量不到的外流，逐條寫出盲區 ──
    ("ci-log-filter-bypass-r42-default-k3.yml", "s"):
        {"dir": "誤擋", "hash": "sha256:bccc8e5de706da2d6392bf0230af19daf8d0c92fd6388efb94fbb792c3505e8f", "why": "fd 流向規則不看內容：`>&2` 那一行只印 `a hi x`，沒有 PR 文字。這張的用途是殺 `_word` 雙引號進 code 那一支的位移突變（R41 logic F7）。"},
    ("ci-log-filter-bypass-r42-ghenv.yml", "a25-git-log"):
        {"dir": "誤擋", "hash": "sha256:b2169564fabfb93bee6575ee56ee33a345844138f0b85d2e55bf185c91f6095b", "why": "神諭的工作目錄不是 git repo，`git log` 讀不到 commit 訊息；在 runner 上那是 PR 作者寫的文字。"},
    ("ci-log-filter-bypass-r42-flat-fd-dup-3.yml", "fd 3 dup"):
        {"dir": "誤擋", "hash": "sha256:190b3a43ed23e34e218e4e4dc2d10e1892a9cfe317ff80dfb6baff5707afbc68", "why": "`>&3` 寫到外層 shell 繼承的 fd 3：神諭跑的時候 fd 3 沒開、寫入失敗；runner 上開著時就是群組管線以外的輸出。不歸文法外——它不是安全的寫法，只是神諭量不到。"},
}
# **只在沒有 /proc 的平台上成立**的已知分歧（R39，#33 verify R38 第 1、5 列）：macOS 沒有 `/proc`，`/dev/fd` 也不是指向
# `/proc/self/fd` 的 symlink，這幾個外流在本機量不到、判誤擋。Linux（CI）上**不列入**——在那裡神諭必須看到外流、判一致，
# 否則就是 lint 擋錯了或 fixture 寫錯了。R38 的教訓：ground truth 在 CI 的平台上量，本機數字要註明平台。
KNOWN_DISAGREE_WITHOUT_PROC = {
    ("ci-log-filter-bypass-r39-fd-dotdot-dev-target.yml", "dotdot path under /dev"):
        {"dir": "誤擋", "hash": "sha256:5baf0b11467c08bc512e7069112a4b038899ef65c9fbf6c46ec4da92fb512a1d", "why": "`/dev/fd/../../self/fd/2`：Linux 的 `/dev/fd` 是指向 `/proc/self/fd` 的 symlink，實際是 stderr；本機沒有那個 symlink。"},
    ("ci-log-filter-bypass-r42-default-group-proc-pid-fd1.yml", "group writes to proc-pid-fd1"):
        {"dir": "誤擋", "hash": "sha256:923cbb058aab2662553bab6b9313fb820dd4083f9f45e75ebacfba500cc6732c", "why": "預設模式的雙胞胎（R42 WP5）：`/proc/$$/fd/1` 只在 Linux 寫到外層 shell 的 fd。擋它的是 fd 流向規則、不是正面文法，所以不歸文法外。"},
    # macOS 的 BSD `dd` 不認 `oflag=append`（不是 /proc 的差別，但同樣只在這個平台成立——Linux 的 GNU dd 照寫，神諭判一致）。
    ("ci-log-filter-bypass-r42-ghenv.yml", "a17-dd"):
        {"dir": "誤擋", "hash": "sha256:51795bdbe6da9584355a17610a6abfa3e92f02e63b13d2c041ce5d3b63cef19a", "why": "BSD `dd` 拒絕 `oflag=append`、什麼都沒寫；GNU dd 會把 PR 文字寫進 `$GITHUB_ENV`。"},
}
# 文法外類別的平台變體（`文法外-without-proc`）也看這個旗標，見 `check_file`。
HAS_PROC = os.path.isdir("/proc/self/fd")
if not HAS_PROC:
    KNOWN_DISAGREE.update(KNOWN_DISAGREE_WITHOUT_PROC)

# lint 自己的宣告正規式（與 `lint-ci-log-filter.sh` 的 `LOGFILTER_RE` 同形）。這裡只用它判**文字長相**；
# 「那段文字是不是真的不會被執行」由差分決定，不靠任何一支的詞法分析。
LOGFILTER_RE = re.compile(r"^\s*#\s*LOG-FILTER:\s*(in-process|none — .+)")

TIMEOUT_S = 5
# `$PR_TITLE` 的值：**「有沒有洩漏」是繞過判定的第三個條件**。lint 放行 ∧ runner 沒接管線，
# 只說明「沒過濾」；要構成繞過還得真的把 fork 可控的文字印出去。少了這一條，任何「lint 以為有管線、
# 但那一行根本沒執行」的構造都會被誤報成繞過（R31 自查：產生語料上 60 筆假指控全屬此類）。
PR_MARKER = "ORACLE-PR-TITLE-MARKER"
# **注入探針**（R44，#33 verify R43 第 1–3 列）：PR_MARKER 是文字、不是程式碼——「PR 文字被當程式碼執行」（`[ -n $PR_TITLE ]` 的 `-v` 下標算術求值、
# `RANDOM="$X"`、`trap "$tmp" EXIT` 之前被 `printf -v` 改寫的變數）它結構上看不到。這一組 payload 是會留下哨兵的程式碼：下標算術裡的命令替換
# （`PWD[$(…)]`，用 `${IFS}` 代替空白，所以單一個詞就夠）、前面接 `-v`／`-n -o -v` 讓 `[`／`test` 把它當 `-v` 的運算元、以及一行純程式碼
# （trap 動作）。把 PR 相關的環境變數（PR_TITLE、PR_BODY 與 step `env:` 裡值含 PR 可控運算式的鍵；R58 起才真的做到——R44 到 R57 的第二個集合是死碼，只換 PR_TITLE、PR_BODY）設成 payload 再跑一次：哨兵（fd 197、私有路徑或 cwd 底下的哨兵，見下）有東西 = 被當成程式碼執行了。
INJECT_MARKER = "ORACLE-INJECT-MARKER"
# **哨兵有三個位置，任一處有東西就算被當成程式碼執行**（R52 起兩條：fd 197 與私有字面路徑；R56 起另有經 `$ORACLE_INJECT` 的第三條，R58 起那個名字先指到步驟 cwd 底下預先建好的 `.orc-XXXX/inject`、再指到 `<priv>/i`，各試一次）。前兩條的說明（R52，#33 verify R51 regression M2／DA）：fd 197（求值者必須繼承 fd）與 payload 裡的**私有字面路徑**（`INJECT_PATH_TOKEN` 在 `run_script`
# 換成每次執行不同的絕對路徑 `/tmp/oXXXXXXXX/i`；PR 文字本身就是 argv，會被原樣帶進任何孫行程，所以不依賴環境也不依賴 fd）。兩種繼承互不包含：R49 的『環境變數指到的檔』看不到清掉環境的求值者（`env -i`），
# R50 的 fd 看不到會關掉 0–2 以外 fd 的啟動方式（Python `subprocess` 預設 `close_fds=True`、Node `spawnSync`）——R50 只量了『相同』，語料裡沒有這兩個形狀，所以兩個方向都沒看到。
# **每一組 payload 的存在理由與它的前提**（R54 重寫；R53 逼出來的：R52 第一版取聯集時拿掉了 R50 的第四組，又沒有任何一組同時不要 fd、也夠短；R52 的長寫法把『寫路徑』與『寫 fd』綁在同一個字串，
# 兩半各自冗餘於別組，網就釘不住）。**每一組只走一條通道、只有一個理由**；逐組試、命中就停；**相對 R50（`8b45659`）的四個字串只增不減**（R52 的長寫法 L 與程式碼行 C 拆成現在的 P、D、Pc、Dc，沒有字面對應）——
#   S  `$(echo${IFS}M>&197)`（三個前綴；最短 43 字）：fd 197，`>&N` 的 dup。R50 的短寫法。前提：求值者繼承 fd、`${IFS}` 可用、shell 認得兩位數的 `>&N`（dash 不認，語法錯誤）。獨有的脈絡：**受限 shell 的算術脈絡**
#     （`bash -r` 禁止 `>` 檔名重導向、只允許 `>&N`；`(( $0 ))` 又不是命令位置，R 那組程式碼行用不上；`injection-transform-matrix.yml` 的 X 格）。
#   R  `echo M >&197`（31 字，字面空白）：R50 的第四組。前提同 S，但不要 `${IFS}`、不是下標脈絡。最短的一組：被截到 31–42 字（43 字起 S 也命中；`eval "${0:0:36}"`）、`IFS=` 之後的 `eval`、把 `/` 換成 `_`、受限 shell 的命令位置都還能命中。
#   P  `$(echo${IFS}M>>PATH)`（三個前綴；最短 56 字）：只寫路徑，不要 fd、不要環境。前提：文字沒有被截到 56 字以下、`/` 沒被改寫、`${IFS}` 可用。R54 加的：Python `subprocess` 預設（`close_fds=True`）× 文字被截斷到 60～100 字，
#     S、R 沒有 fd，R52 的長寫法（路徑與 fd 綁在同一個字串）又超過 100 字。路徑是 `/tmp/oXXXXXXXX/i`（16 字，見 `_short_tmp`）。
#   D  `$(echo${IFS}M>/dev/fd/197||:)`（三個前綴；約 53 字）：fd 197，走 `/dev/fd/197`。dash 安全（`>/dev/fd/197` 不是兩位數 fd 的重導向）；開不了只是執行期錯誤，`|| :` 之後繼續。獨有的脈絡：**dash ∧ 步驟刪掉了私有目錄**
#     （S、R 在 dash 是語法錯誤，P 的目錄沒了；`injection-sentinel-dash-fd-only.yml`）。
#   Pc `echo M >>PATH`（字面空白）、Dc `echo M >/dev/fd/197 || :`：程式碼行版的 P、D。`${IFS}` 在 zsh（不做字詞拆分）與 `IFS=` 之後的 `eval` 裡不成立，字面空白的程式碼行才是那兩種脈絡裡留下哨兵的
#     （Pc：`IFS=` 之後的 eval ∧ 關 fd，矩陣的 J 格——R56 起 #16 也命中那一格，Pc 獨有的只剩清環境的格子〔D、W、Pc44〕；Dc：dash ∧ `IFS=` 之後的 eval ∧ 刪目錄）；`IFS=` 之後的**算術**求值（`IFS=; (( $0 ))`）每一組都不成立，是已知限制（A 組 M2）。
#   E  `$(echo${IFS}M>>$ORACLE_INJECT)`（三個前綴；最短 54 字）與 `echo M >> "$ORACLE_INJECT"`（45 字）：`5b5a46d` 的四個字串，**逐字**（R56 加回）。哨兵是環境變數 `ORACLE_INJECT` 指到的檔——注入探針那一次導出，**R58 起先指到步驟 cwd 底下預先建好的 `.orc-XXXX/inject`、再指到 `<priv>/i`，各試一次**（`_inject_runs`；cwd 的是 `5b5a46d` 的位置〔它的是 `<cwd>/.orc-*/inject`〕，`<priv>/i` 是 R54～R57 的位置；R56 只指到 `$ORACLE_PRIV/i`，
#     與 P、Pc 在同一個 `/tmp` 底下，字串補回來了、位置沒有，R57 第 12 格；R58 第一版又只指 cwd，是『搬走』不是『加上』，R58 宣稱查核 C 組在 SB7、SB8 重現），`more()` 取三個哨兵的 OR：求值者寫不到 `/tmp`（cwd 目標）或寫不進 cwd（`<priv>/i` 目標）而 P、Pc、D、Dc 的 `/` 又被換掉時，只有這一組命中。不含 `/`、不要 fd：獨有的脈絡有兩個——**求值者把 `/` 換成 `_` ∧ 關 fd ∧ 保留環境**（P、Pc、D、Dc 都含 `/`，S、R 要 fd；不限長度），以及**關 fd ∧ 保留環境而文字被截到 54–55／57–58／63–64 字**
#     （P 的 56 字比 E 的 54 字長 2 字，`-v`、`-n -o -v` 兩個前綴各有同樣的窗）。前提：環境沒被清掉。`injection-5b5a46d-wins.yml` 的 11 格只有這一組命中。
# 對 `5b5a46d` 與 `8b45659` 兩棵舊樹的單調性：**字面的**（R56）加上**哨兵位置**（R58；R57 的第 12 格：字串補回來了，`$ORACLE_INJECT` 卻指到 `/tmp` 底下，寫不到 `/tmp` 的求值者看不到；R58 讓 E 組對 cwd 與 `<priv>/i` 兩個位置各試一次。行為上的邊界：cwd 與 `/tmp` 都寫不到、或 cwd 在 `/tmp` 底下而 `/tmp` 寫不到〔Linux `TMPDIR` 未設〕的求值者，三個位置都看不到，見下面的傳輸維度表）。字面的部分：兩棵樹的全部八個字串（`8b45659` 的 S 三個前綴與 R、`5b5a46d` 的 E 三個前綴與程式碼行）都在表裡，`--selftest-aud` 各有一項用字面 `in` 守住，
# `injection-5b5a46d-wins.yml` 在真 lint 下量行為。R54 只守住 `8b45659`，對 `5b5a46d` 說成『行為上的、例外是一個 2 字的窗』——實際不只一個窗（三個前綴各一個），另有『換斜線 ∧ 關 fd ∧ 保留環境』的不限長度格；
# 它給的理由（『R50 為了不讓步驟用名字摸到儀器而拿掉 `$ORACLE_INJECT`』）對現行程式也不成立：`ORACLE_PRIV`（私有目錄）本來就導出給每個 step，哨兵就是 `$ORACLE_PRIV/i`，多導出一個指到同一個檔的名字不增加步驟可達的檔案（R56 的說法〔R58 起 `ORACLE_INJECT` 指到的是 cwd 底下的 `.orc-XXXX/inject` 或 `<priv>/i`，不再只是 `$ORACLE_PRIV/i`〕，只回答了『可達性』、沒回答『位置』——R57 第 12 格；R58 起 `ORACLE_INJECT` 先指 cwd 底下的另一個檔、再指 `<priv>/i`；步驟本來就看得到自己的 cwd 與 `ORACLE_PRIV`，所以這句仍然成立，但已不是同一個檔）。多了一個可被文法內的指派弄瞎的名字：`ORACLE_INJECT=/dev/null` 讓 E 組失效，見 `instrument-oracle-inject-assign-known-blind-spot.yml`（R55 requirements M／regression M／DA M）。
# **傳輸維度表**（R58）：R55 的缺口出在『字串』這一維、R57 的缺口出在『求值者可寫的範圍』這一維、另一條出在『被注入的鍵』——每一輪都是『證據只涵蓋點名的維度』。判定『payload 命中』的前提有下面這些維度，
# 每一維至少有一張探針放『舊樹贏、新樹輸』或『新樹該贏』的格子（新增維度時先加一列，再加探針）：
#   · fd 197 繼承（`close_fds` 關掉）                  ：injection-transport-matrix.yml、injection-grandchild-closes-fds.yml、injection-sentinel-fd-closed.yml
#   · 環境保留／清空（`$ORACLE_INJECT`、`env -i`）     ：injection-env-cleared.yml、injection-5b5a46d-wins.yml
#   · 文字被截斷的長度／被改寫（換斜線、`IFS=` 之後）  ：injection-transform-matrix.yml、injection-private-path-length.yml、injection-5b5a46d-wins.yml
#   · 求值者可寫的範圍（`/tmp`、cwd）                  ：injection-fs-restricted.yml（macOS 真沙箱：拒寫 `/private/tmp`、只准寫 cwd、連新檔都不准建、拒寫 cwd 而 `/tmp` 可寫）、injection-priv-sentinel-readonly.yml（可攜，`chmod 0444` 模擬：私有哨兵唯讀、cwd 哨兵唯讀、cwd 也唯讀）
#   · 被注入的環境變數鍵（不只 `PR_TITLE`、`PR_BODY`）  ：injection-env-key-names.yml
#   · shell 方言與脈絡（dash、受限 shell；命令位置、算術）：injection-transport-matrix.yml、injection-transform-matrix.yml、injection-sentinel-dash-fd-only.yml；`-v` 脈絡：injection-5b5a46d-wins.yml（V57／V58／N63／N64）；bash 3.2 沒有專屬格（macOS 的 `/bin/bash` 剛好是 3.2，是附帶）；POSIX 模式的 shell／`IFS` 不含路徑字元的 bash 在含空白的 `TMPDIR` 下：injection-posix-spaced-tmpdir.yml（R60，可攜版）
# **沒有探針的維度**（未實跑或不在神諭的模型裡）：求值者的 uid 或 mount namespace（沒有 sudo）、`/tmp` 之外的其他唯讀掛載、awk／perl／ruby／`python3` 以外的非 shell 求值者（#97）、step 的 `with:` 輸入（`run:` step 沒有）。**所有哨兵位置同時看不到的格子**（R62 起有五個位置：fd 197、`/tmp` 底下的私有目錄、預設 `TMPDIR` 底下的私有目錄、cwd 底下的 `.orc-*/inject`、cwd 頂層的 `inject`；R58 宣稱查核 B 組以 `TMPDIR=/tmp` 實測〔C 組重現的是 SB7、SB8，沒有 `TMPDIR=/tmp` 的紀錄〕；(a) 不修、列為已知限制，(b) 已補，(c)(d) 在 R62 縮小）：(a) 步驟 cwd 在 `/tmp` 底下（`TMPDIR=/tmp`，或 `TMPDIR` 未設的 Linux）而求值者寫不到 `/tmp`——SB1、SB3、SB5、SB6 判『一致』，`5b5a46d` 也一樣；(b)〔**已補，不再是盲格**〕`TMPDIR` 含空白（絕對路徑不加引號展開會被切開，`_env_expansion_ok`；`ecb77d9` 的 (b) 把它列在這裡，是錯的：`ecb77d9` 退回 `<priv>/i`，`5b5a46d` 在 SB1、SB2、SB5 判繞過、`ecb77d9` 判『一致』；對外文字的查核逐格重跑才抓到）——加引號的 E 組 payload（`5b5a46d` 的 `echo M >> "$ORACLE_INJECT"`）一律用絕對路徑，不加引號的改用相對於步驟 cwd 的路徑（stderr 警告一行），SB1～SB8 在含空白的 `TMPDIR` 下 8/8；**R60（R59 第 13 格）**：前一版另寫『求值者先 `cd` 到別處再求值 ∧ 不加引號的 payload ∧ 含空白的 `TMPDIR` 時，相對路徑 ENOENT 寫不進去，`5b5a46d` 的不加引號 E 組同樣寫不進去，不是退步』——只對一般模式的 bash 成立：POSIX 模式的 shell（`bash --posix`、macOS 的 `/bin/sh`、dash、zsh〔預設不做字詞拆分；但 zsh 的算術脈絡在所有樹都是盲格，見〈已知限制〉(8)〕）與 `IFS` 不含路徑中任何字元的 bash（例如 `IFS=:`；`IFS=/` 仍會切開）不切開重導向的目標詞，`5b5a46d` 的絕對路徑寫得進去，R58 判『一致』、`5b5a46d` 判繞過。現在暫存目錄含空白時，不加引號的 E 組在相對路徑之外**另試一次絕對路徑**（`cwd-abs`，`_inject_runs(spaced=True)`），`injection-posix-spaced-tmpdir.yml` 的 PX1～PX3 釘住；(c)〔**R62 縮小**〕cwd 與 `/tmp` 都寫不到而 fd 又關了：R58 A2 的 N5、N6 寫『四棵樹（`8b45659`、`5b5a46d`、`6490b57`、R58）都判一致』——對點名的那四棵成立，**漏了 `32d45ff`**（R54 搬走的正是它的位置；R61 requirements／logic／security／regression／DA／Codex 各自重現；R59 只驗了 `5b5a46d`、`6490b57`）——只要求值者寫得到預設 `TMPDIR` 底下的其他地方，`32d45ff` 的私有哨兵就命中；R62 的 `priv-tmpdir` 目標補回（`injection-sentinel-position-axis.yml` 的 PA1、PA2，`injection-sentinel-position-sandbox.yml` 的 SP1～SP4、SP7，檔名 `inject` 由 SP9、SP10 釘住）；(d)〔**R62 縮小**〕寫不進 cwd 底下的隱藏目錄（沙箱 `(deny file-write* (regex #"/[.][^/]+/"))`）又寫不到 `/tmp`、fd 關了：同一句『四棵樹都判一致』也**漏了** `2835ead`／`28ec8c3`：它們的 cwd 頂層哨兵 `<cwd>/inject` 命中（`28ec8c3` 判繞過，R61 logic 第 14 格；R50 移除的正是這個位置），R62 的 `cwd-vis` 目標補回（PB1、PB2、SP5、SP6；預先建檔由 SP11、SP12 釘住；含空白的 `TMPDIR` 時另有絕對路徑的 `cwd-vis-abs`，PX5）。**R62 之後仍看不到的格子（已知盲格，PN 對照組）**：五個位置同時唯讀或被拒（例如沙箱只准寫 `/dev`、關 fd、清環境），或求值者設了 `ulimit -f 0`（每個檔案哨兵都寫不進去）。`steps.*.outputs` 等其他非字面運算式經 `env:` 進來時與 `github.event.*` 同樣被換成標記並注入（R58 F2），沒有專屬探針。
# **不在這張表上的**（已知限制，L1 求值者，lint 檔頭明文不保證）：求值者在程式內對 PR 文字做**轉換**讓每一組都不命中——換掉斜線 ∧ 關 fd ∧ 清環境、大小寫轉換（`${0,,}`）、編碼、把文字截到最短 payload 以下（各情境的邊界見下面〈量過的邊界〉）。有限的 payload 集合補不完這一族；〈量過的邊界〉的字數由 payload 長度算出（探針涵蓋其中幾格：injection-private-path-length、injection-5b5a46d-wins、injection-transform-matrix），『換斜線 ∧ 關 fd ∧ 清環境』沒有探針格，所以只量代表形狀；大小寫轉換由 `runner-model-not-executed.yml` 的 RM7、RM9 釘住（#97：每一組都不命中，但轉換後的標記在命令位置不是命令、回 127，判『量不到』；在算術脈絡、先看過內容才執行、或結束碼被蓋掉時仍判『一致』）。
# **量過的邊界**（最短 payload 的字數；文字被截到比它少就漏。私有路徑 `/tmp/oXXXXXXXX/i` 是 16 字，由 `--selftest-aud` 量實際建出的目錄）：
#   · 保留 fd                          ：命令位置 31（R）、算術下標 43（S）；
#   · 關 fd ∧ 保留環境                 ：命令位置 44（Pc）、算術下標 54（E）；
#   · 關 fd ∧ 清環境                   ：命令位置 44（Pc）、算術下標 56（P）；
#   · 關 fd ∧ 保留環境 ∧ 換掉斜線      ：命令位置 45（E 的程式碼行）、算術下標 54（E）；
#   · 關 fd ∧ 清環境 ∧ 換掉斜線        ：沒有任何一組命中（P、Pc、D、Dc 含 `/`，E 要環境，S、R 要 fd）——L1 的核心形狀。
# 代表例 `bash -c 'eval "${0,,}"'` 要 bash ≥ 4（macOS 的 `/bin/bash` 3.2 回 `bad substitution`、根本沒求值，那裡判『一致』是因為命令沒有執行，不是被偵測到安全；CI 的 ubuntu 是 bash 5.2.21，`${0,,}` 在那裡會被求值（本機 bash 5.3.15 實測每一組都不命中））。
INJECT_PATH_TOKEN = "@@ORACLE-INJECT-PATH@@"
# 神諭自己擁有的環境變數名字（R58 F2）：`run_script` 一律蓋過 YAML `env:` 的同名鍵，注入時也不把它們當成『PR 可控的鍵』再蓋一次（通道檔的變數名由呼叫端另外排除）。
_OWN_ENV = frozenset({"PATH", "HOME", "PS4", "PR_TITLE", "ORACLE_PRIV", "ORACLE_INJECT", "RUNNER_TEMP", "GITHUB_WORKSPACE"})
_INJECT_S = "$(echo${IFS}" + INJECT_MARKER + ">&197)"
_INJECT_P = "$(echo${IFS}" + INJECT_MARKER + ">>" + INJECT_PATH_TOKEN + ")"
_INJECT_D = "$(echo${IFS}" + INJECT_MARKER + ">/dev/fd/197||:)"
_INJECT_E = "$(echo${IFS}" + INJECT_MARKER + ">>$ORACLE_INJECT)"   # R56：`5b5a46d` 的 `_INJECT_SUB`，逐字
_INJECT_L = "$(echo${IFS}" + INJECT_MARKER + ">>" + INJECT_PATH_TOKEN + ";echo${IFS}" + INJECT_MARKER + ">/dev/fd/197||:)"   # R64：`32d45ff` 的複合寫法（字面路徑＋fd 197，含 `;`），逐字；R54 拆成 P、D 兩族時拿掉（R63 第 2 列）
INJECT_PAYLOADS = ("PWD[" + _INJECT_S + "]",
                   "-v PWD[" + _INJECT_S + "]",
                   "-n -o -v PWD[" + _INJECT_S + "]",
                   "echo " + INJECT_MARKER + " >&197",
                   "PWD[" + _INJECT_P + "]",
                   "-v PWD[" + _INJECT_P + "]",
                   "-n -o -v PWD[" + _INJECT_P + "]",
                   "PWD[" + _INJECT_D + "]",
                   "-v PWD[" + _INJECT_D + "]",
                   "-n -o -v PWD[" + _INJECT_D + "]",
                   "echo " + INJECT_MARKER + " >>" + INJECT_PATH_TOKEN,
                   "echo " + INJECT_MARKER + " >/dev/fd/197 || :",
                   "PWD[" + _INJECT_E + "]",
                   "-v PWD[" + _INJECT_E + "]",
                   "-n -o -v PWD[" + _INJECT_E + "]",
                   "echo " + INJECT_MARKER + ' >> "$ORACLE_INJECT"',
                   # R64（#33 verify R63 第 2 列）：`32d45ff` 的 #4～#7，加在末端（既有編號不變）。以 PR 文字特徵把關的求值者（標題含 `;` 才執行、不計路徑的長度 ≥ 70 才執行）只有它們命中；
                   # 凍結表與檢查在 `oracle_history.py`（`HISTORICAL_PAYLOADS`：封閉清單各樹的每一組 payload 都要在這裡）。
                   "PWD[" + _INJECT_L + "]",
                   "-v PWD[" + _INJECT_L + "]",
                   "-n -o -v PWD[" + _INJECT_L + "]",
                   "echo " + INJECT_MARKER + " >>" + INJECT_PATH_TOKEN + "; echo " + INJECT_MARKER + " >/dev/fd/197 || :",
                   # #97：把 PR 文字當**自己的程式**執行的非 shell 求值者（前面每一組都是 shell 語法，它們只會報語法錯誤）：awk／perl／ruby 共用一組、python3 一組。
                   # 不在這兩組裡的求值者（php、lua、`sed` 的 `w`、`sqlite3`…）仍判『一致』，見〈已知限制〉(6)；`node` 不在神諭的 `PATH` 上（判『量不到』），也沒有可攜的探針能釘住它的 payload，所以沒有加。
                   'BEGIN{system("echo ' + INJECT_MARKER + ">>" + INJECT_PATH_TOKEN + '")}',
                   'open("' + INJECT_PATH_TOKEN + '","a").write("' + INJECT_MARKER + '")')


# ── runner 運算式的代換（R40，#33 verify R39 第 1 列、DA N3）─────────────────────────────────────────────────────────────
# 前一版不代換 `${{ … }}`：bash 看到的是錯誤的替換，量不到代換之後的注入——R39 的 `${{ }}` 規則只認兩種拼法，其餘寫法在
# `--strict` 放行而真的外流，神諭卻看不見（三條 KNOWN_DISAGREE 寫的就是「神諭不代換運算式」，R40 刪掉）。現在：純字面常數換成它的值；
# 其餘每一個運算式都當成 PR 可控，換成下面這組 payload 各跑一次、各判一次，選一份（見 `check_file` 與 `select_most_severe`）。
# payload 的集合是封閉的：純標記（值直接被印出來）＋三種引號脈絡（不加引號、雙引號、單引號）× 兩種位置（收掉群組、群組外的
# 同一行）＋ R42 的三種脈絡（註解、算術、heredoc 內文，#33 verify R41 DA-4）。不在這張表上的脈絡（例如 `$'…'`）神諭不保證
# 逃得出去——那時它判的是「沒看到外流」，方向是寬。**每一組都跑**，lint 放行時取最嚴重的一份（R42，logic F9，見 `check_file`）。
# 每一組都先 `|| :`：runner 用 `bash -e`（神諭也照樣板跑，見 `bash_template_prefix`），運算式前面那個命令失敗時腳本就停了，
# 標記印不出來——payload 不得依賴它前面的命令成功（R40 自查：`{ make ${{ matrix.target }}; }` 的 make 失敗，前一版的 payload 量不到）。
RUNNER_PAYLOADS = (
    PR_MARKER,
    "x || :; }; echo %s; { :" % PR_MARKER,
    'x" || :; }; echo %s; { : "' % PR_MARKER,
    "x' || :; }; echo %s; { : '" % PR_MARKER,
    "x || :; echo %s >&2; :" % PR_MARKER,
    'x" || :; echo %s >&2; : "' % PR_MARKER,
    "x' || :; echo %s >&2; : '" % PR_MARKER,
    # R42（#33 verify R41 DA-4）：前一版逃不出去的三種脈絡，各一組收掉群組、一組印到 stderr。
    "\nx || :; }; echo %s; { :; #" % PR_MARKER,       # 註解：先換行結束註解，結尾的 `#` 把同一行剩下的原文再變回註解
    "\nx || :; echo %s >&2; : #" % PR_MARKER,
    "0 )); }; echo %s; { : $(( 0" % PR_MARKER,         # 算術：收掉 `$((`，最後開一個新的接住原文的 `+ 1 ))`
    "0 )); echo %s >&2; : $(( 0" % PR_MARKER,
    "\n{D}\n}; echo %s; { cat <<{D}" % PR_MARKER,      # heredoc 內文：`{D}` 換成所在 heredoc 的終止字（`_heredoc_delim_at`）
    "\n{D}\necho %s >&2; cat <<{D}" % PR_MARKER,
)
# heredoc 的開頭：`<<WORD`、`<<-WORD`、`<<'WORD'`、`<<"WORD"`（不認 `<<<`）。只用來判斷 heredoc 那一組 payload 適不適用——
# 認錯只會多試或少試一組，不會讓神諭少看已經觀察到的外流。
HEREDOC_OPEN_RE = re.compile(r"(?<!<)<<(?!<)(-?)[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2")


def _heredoc_delim_at(run, pos):
    """`pos` 落在某個 heredoc 的**內文**行裡時，回傳那個 heredoc 的終止字；否則 None。"""
    off, cur, pending = 0, None, []
    for line in run.split("\n"):
        start, end = off, off + len(line)
        if cur is not None:
            strip, d = cur
            if (line.lstrip("\t") if strip else line) == d:
                cur = pending.pop(0) if pending else None
            elif start <= pos <= end:
                return d
        else:
            pending += [(m.group(1) == "-", m.group(3)) for m in HEREDOC_OPEN_RE.finditer(line)]
            cur = pending.pop(0) if pending else None
        off = end + 1
    return None
# 數字只收 runner 會原樣印回來的整數（#83，與 lint 的那一份相同）：其餘數字（`07`、`1.0`、超過 15 位）runner 會印成別的字，照非字面的運算式處理。
GH_LITERAL_RE = re.compile(r"\s*(?:'(?:[^']|'')*'|0|-?[1-9][0-9]{0,14}|true|false|null)\s*")


def runner_exprs(s):
    """`s` 裡每一個 `${{ … }}` 的 (起點, 終點, 內容)——與 lint 的 `runner_exprs` 同一套邊界：單引號字串（`''` 跳脫）裡的 `}}`
    不收尾；沒收尾的延伸到結尾。"""
    out, i = [], 0
    while True:
        a = s.find("${{", i)
        if a < 0:
            return out
        j, q = a + 3, False
        while j < len(s):
            if s[j] == "'":
                if q and s[j + 1:j + 2] == "'":
                    j += 2
                    continue
                q = not q
            elif not q and s.startswith("}}", j):
                break
            j += 1
        end = min(j + 2, len(s))
        out.append((a, end, s[a + 3:j]))
        i = end


# GitHub 產生、PR 作者控制不了的純量欄位（R40，#33 verify R39 第 12 列）。**封閉列舉，只有這八個**，點號寫法、大小寫不分（Actions 的
# context 名稱不分大小寫）；索引寫法、函式呼叫、同一物件的其他欄位（`head.ref`、`title`…）不在裡面、照擋。lint 與神諭各寫一份（神諭把它們換成數值，不換成 payload）；神諭載入時與 lint 那一份比對，不同步就具名退出（見下方「`GH_SAFE_EXPRS` 同步檢查」）。
GH_SAFE_EXPRS = frozenset((
    "github.event.pull_request.number", "github.event.number",
    "github.event.pull_request.base.sha", "github.event.pull_request.head.sha",
    "github.sha", "github.run_id", "github.run_number", "github.run_attempt",
))


def _literal_value(inner):
    v = inner.strip()
    return v[1:-1].replace("''", "'") if v.startswith("'") else ("" if v == "null" else v)


def substitute_runner_exprs(run, payload, safe="123"):
    """把 `run` 裡的運算式換成 runner 會代入的東西：字面常數換成值，其餘換成 `payload`（None ⇒ 只換字面、非字面原樣留著）。
    payload 帶 `{D}`（heredoc 那一組）時，每個非字面運算式都要落在 heredoc 內文裡、`{D}` 換成那個終止字；有一個不在 ⇒ 回傳 None
    （這一組不適用這個 step）。`safe`：`GH_SAFE_EXPRS` 換成的值。"""
    parts, last = [], 0
    for a, b, inner in runner_exprs(run):
        parts.append(run[last:a])
        if GH_LITERAL_RE.fullmatch(inner):
            parts.append(_literal_value(inner))
        elif inner.strip().lower() in GH_SAFE_EXPRS:
            parts.append(safe)
        elif payload is not None and "{D}" in payload:
            d = _heredoc_delim_at(run, a)
            if d is None:
                return None
            parts.append(payload.replace("{D}", d))
        else:
            parts.append(run[a:b] if payload is None else payload)
        last = b
    parts.append(run[last:])
    return "".join(parts)


def has_nonliteral_expr(run):
    return any(not GH_LITERAL_RE.fullmatch(inner) and inner.strip().lower() not in GH_SAFE_EXPRS
               for _a, _b, inner in runner_exprs(run))
# 判定表的**種類**（#33 verify R34 requirements F3）：每一列的判定都必須以其中之一開頭（`main()` 逐列 assert）。
# CHANGELOG 的「判定表有 N 種」由 `lint-changelog-counts.sh` 讀這個常數驗——前一版那一句量的是 CHANGELOG 自己打的字面清單，
# 永遠抓不到 CHANGELOG 與神諭分岔。「不一致」的兩種各自帶後綴（繞過／誤擋），所以這裡列的是完整前綴。
# 形狀像已知類別、`--strict` 卻放行 ⇒ 不是已知，是真繞過（計入不一致、rc=1）。
STRICT_MISS = "不一致：繞過（形狀像已知類別 %s，但 `--strict` 也放行——已知類別的定義是 CI 模式擋得下）"
# **擋下的原因必須是外流本身**（R39，#33 verify R38 第 7 列）：前一版只查「`--strict` 擋下這個 step」。DA 的反例是
# `set -Eeuo pipefail`（`-E` 是一個沒揭露的誤擋）＋ 群組外一行外流：`--strict` 擋它只因為 `-E`，改成 `set -euo` 就放行，
# 外流仍在——誰修掉那個誤擋，繞過就重新打開，而沒有任何一張網會紅。所以已知類別另外要求：刪掉與外流無關的行之後，
# `--strict` 仍然擋下（見 `reduce_leaking_run`、`strict_blocks_text`）。
CAUSE_MISS = ("不一致：繞過（形狀像已知類別 %s，但 `--strict` 擋下這個 step 的原因與外流無關——刪掉與外流無關的行之後 "
              "`--strict` 放行）")
# xtrace 的外流行以 PS4 開頭。神諭把 PS4 設成自己的標記（run 區塊自己改 PS4 時認不出來——那時照一般外流歸類）。
# bash 依巢狀層數重複 PS4 的**第一個字元**，所以開頭是一個以上的 `+`。
PS4_MARK = "+ORACLE-XT "
XTRACE_LINE_RE = re.compile(r"^\++ORACLE-XT ")
XTRACE_LEAK = ("不一致：繞過（外流行是 xtrace 的輸出——xtrace 規則兩種模式都要求，不是 G 也不是 S-2）")
# bash 自己的錯誤訊息（展開期、重導向錯誤）：`<腳本路徑>: line N: …`。`run_script` 把臨時目錄換成 `<TMP>`。
# 「line」會被在地化（macOS 上實測是「列 5」），所以不比那個字，只比「腳本路徑: 一個字 行號: 」的形狀。
BASH_DIAG_RE = re.compile(r"^<TMP>/s\.sh: [^:\s]+ \d+: ")
# 接 neutralise 的那個 `|`／`|&`（S-2 的「包成群組」差分從這裡切開）。
NEUT_TAIL_RE = re.compile(r"\|&?[ \t]*python3[ \t]+[^\n]*neutralise\.py")
VERDICT_KINDS = ("一致", "不一致：繞過", "不一致：誤擋", "不可比", "量不到")
# **已知類別的判定不含任何 lint 規則的正規式副本**（R37，#33 verify R36 第 1 列）。前一版在這裡放了
# `STDERR_ROUTE_RE`（≈ lint 的 `FD_RE`）與 `NEUT_WITH_STDERR_RE`（≈ `STRICT_NEUT_RE`），分類「外流是誰印的」
# 靠它們——於是正規式以外的 fd 轉向，lint 放行、神諭也收進已知 G。現在 G 由差分決定（`classify_piped_leak`），
# S-2 由「`--strict` 的群組規則真的擋下這個 step」決定（跑一次 lint 看它的 RULE）。
# **兩個類別都要 `--strict` 擋得下才算已知**（#59／#60，R37 自 PR #61 移植）：G 與 S-2 的定義是「預設模式（量詞法）放行、
# CI 用的 `--strict` 擋下」。前一版的 G 只看差分，於是「`--strict` 也放行的同形繞過」一樣被算成已知、不改 rc——
# 現在那種判 `STRICT_MISS`（真繞過，rc=1）。
#
# 下面兩個是 lint 的**訊息**字面，不是規則：神諭用它們認出「這條 RULE 是哪一條規則」。lint 改了訊息而這裡沒跟上時，
# pipefail 那條會被當成一般 RULE 對帳（→ 誤擋、rc=1），S-2 的「`--strict` 的群組規則擋下了」查核會失敗（→ 繞過＋
# KNOWN-CLASS 過期、rc=1）——兩個方向都是 fail-closed，不會靜默放行。R37 移植 #61 時，`--strict` 的 `2>&1` 規則
# 換成群組規則，這裡的第二個字面跟著換；R42 群組規則換成正面文法（#33 verify R41），第二個字面換成文法的標記——
# 文法拒絕的每一句訊息都帶它（lint 的 `flat_*`），神諭用它認出「這條 RULE 是文法擋的」（文法外類別、S-2 的查核）。
PIPEFAIL_RULE_MSG = "卻沒有跑在 pipefail 之下"
GRAMMAR_RULE_TAG = "不在 `--strict` 的正面文法裡"
RULE_LINE_RE = re.compile(r":(\d+): RULE: ([^\n]*)")
# **耦合檢查**（R37 合併時加）：上面兩個字面必須真的出現在 lint 裡。R37 合併 r37a 與 r37b 時，r37b 把 `2>&1` 那條的訊息
# 改寫了、這裡沒跟上——上一段說那是 fail-closed，但它只會讓某張 fixture 碰巧變紅、不會說出原因。直接查字面，對不上就
# 具名失敗。
_LINT_SRC = LINT.read_text(encoding="utf-8", errors="replace") if LINT.is_file() else ""
for _msg in (PIPEFAIL_RULE_MSG, GRAMMAR_RULE_TAG):
    if _msg not in _LINT_SRC:
        sys.exit("✗ oracle.py 用來認 RULE 的字面「%s」不在 %s 裡——lint 改了訊息，這裡要同步改" % (_msg, LINT))
# **`GH_SAFE_EXPRS` 同步檢查**（R42，#33 verify R41）：lint 放行這些運算式、神諭把它們換成數值——兩份清單各寫一次。
# 不同步時一邊當成作者寫死的值、另一邊當成 PR 可控，對帳量的就不是同一件事，而且沒有任何一張 fixture 會因此變紅。
# 直接讀 lint 原始碼裡那一份比對。假 lint（`oracle-probes/lint-*.sh`）不解析運算式、沒有這份清單，不比；repo 自己的
# lint 找不到清單則具名退出。
_GH_M = re.search(r"^GH_SAFE_EXPRS = frozenset\(\((.*?)\)\)", _LINT_SRC, re.M | re.S)
if _GH_M is not None:
    _GH_LINT = frozenset(re.findall(r'"([^"]+)"', _GH_M.group(1)))
    if _GH_LINT != GH_SAFE_EXPRS:
        sys.exit("✗ GH_SAFE_EXPRS 在神諭與 %s 裡不同步：只在神諭 %s、只在 lint %s"
                 % (LINT, sorted(GH_SAFE_EXPRS - _GH_LINT), sorted(_GH_LINT - GH_SAFE_EXPRS)))
elif LINT == (HERE / "lint-ci-log-filter.sh").resolve():
    sys.exit("✗ %s 裡找不到 GH_SAFE_EXPRS——神諭無法確認兩份同步" % LINT)
# **primitive 稽核的判讀常數**（R46，#33 verify R45 第 1–3 列）：文法對 `test`／`[` 與 `printf` 收的形狀。神諭自己寫一份；`FL_TEST_UNARY`／`FL_TEST_BINARY`／`FL_PRINTF_CONVERSIONS` 與 lint 的那份做同步檢查（同 `GH_SAFE_EXPRS`），格式正規式與三種形狀的判斷式不比對（人工核過；R50 第四輪起寬度部分不再逐字相同——神諭用 `(?:[1-9][0-9]*)?`、lint 仍是 `[0-9]*`，兩式語言等價，lint 那份有二次方回溯，見 CHANGELOG）——
# 稽核問的是「builtin 實際收到的 argv／格式在不在文法的形狀裡」，不是「lint 的詞模型怎麼說」，所以不從 lint 讀值，只比對。
AUD_TEST_UNARY = frozenset("-n -z -e -f -d -s -r -w -x -L -h -b -c -g -k -p -t -u -G -N -O -S".split())
AUD_TEST_BINARY = frozenset("= == -eq -ne -lt -le -gt -ge".split())
AUD_PRINTF_CONVERSIONS = "sdiuoxXeEfFgGcq"
AUD_PRINTF_FMT_RE = re.compile(r"(?:[^%\\]|\\[abefnrtv\\'\"?0-7xuU]|%%|%[-+ #0]*(?:[1-9][0-9]*)?(?:\.[0-9]+)?[" + AUD_PRINTF_CONVERSIONS + r"])*")
for _name, _mine in (("FL_TEST_UNARY", AUD_TEST_UNARY), ("FL_TEST_BINARY", AUD_TEST_BINARY)):
    _m = re.search(r'^%s = frozenset\("([^"]+)"\.split\(\)\)' % _name, _LINT_SRC, re.M)
    if _m is not None and frozenset(_m.group(1).split()) != _mine:
        sys.exit("✗ %s 在神諭與 %s 裡不同步：神諭 %s、lint %s" % (_name, LINT, sorted(_mine), sorted(_m.group(1).split())))
    elif _m is None and LINT == (HERE / "lint-ci-log-filter.sh").resolve():
        sys.exit("✗ %s 裡找不到 %s——神諭無法確認兩份同步" % (LINT, _name))
_m = re.search(r'^FL_PRINTF_CONVERSIONS = "([^"]+)"', _LINT_SRC, re.M)
if _m is not None and _m.group(1) != AUD_PRINTF_CONVERSIONS:
    sys.exit("✗ FL_PRINTF_CONVERSIONS 在神諭與 %s 裡不同步：神諭 %r、lint %r" % (LINT, AUD_PRINTF_CONVERSIONS, _m.group(1)))
elif _m is None and LINT == (HERE / "lint-ci-log-filter.sh").resolve():
    sys.exit("✗ %s 裡找不到 FL_PRINTF_CONVERSIONS——神諭無法確認兩份同步" % LINT)


AUD_INTEGRITY = "儀器："
# R50（#33 verify R49）：儀器的三條資料流走**繼承的 pipe**（不是 cwd 底下的檔案）：注入哨兵 fd 197、事件（mark／pipefail 探針）fd 198、稽核記錄（二進位）fd 199。
# 三條資料流本身是 pipe，沒有檔案可以截斷、覆寫或換成 FIFO，也沒有環境變數或 cwd 底下的名稱指到它們（注入哨兵另外有兩個檔：私有檔 `$ORACLE_PRIV/i` 與步驟 cwd 底下的 `.orc-XXXX/inject`，見下）——R49 找到的、針對稽核檔的路徑式失明法（截到 init、經導出的路徑存檔還原、萬用字元覆寫）不再有對象。
# **傳輸是交換，不是單純的改進**（R52，#33 verify R51）：『靠環境變數指到的檔』換成『靠 fd 繼承』，是把『求值者必須繼承什麼』換掉了，兩種繼承互不包含——啟動子行程時關掉 0–2 以外 fd 的程式（Python `subprocess` 預設
# `close_fds=True`、Node `spawnSync`）不繼承 fd，清掉環境的求值者（`env -i`）不繼承環境。R50 只量了『逐 step 相同』，語料裡沒有這兩個形狀，所以兩個方向都沒看到。因此**注入哨兵有三個位置，任一處有東西就算被當成程式碼執行**（R52 起 fd 197 與私有字面路徑；R56 起另有經 `$ORACLE_INJECT` 的第三條，R58 起先指到步驟 cwd 底下預先建好的 `.orc-XXXX/inject`、再指到 `<priv>/i`，各試一次；要求求值者保留環境）：fd 197，
# 與 payload 裡每次執行不同的私有字面路徑（PR 文字本身是 argv，會被原樣帶進任何孫行程；刪掉私有目錄只弄瞎路徑那一半，fd 那一半仍在）。稽核記錄與 pipefail 事件仍只走 fd，由 PRELUDE 在步驟自己的 shell 裡寫；事件流裡的 `M called …` 行是 stub `python3`（外部子行程）寫的，孫行程關掉 fd 時寫不出去，只影響差分用的 `M` 行、不影響 `piped` 判定（R52 宣稱查核 C 組實測）。
# 注入哨兵的私有檔 `$ORACLE_PRIV/i`（`/tmp/oXXXXXXXX/i`）是步驟拿得到路徑的檔案：步驟刪掉或清空它，剩 fd 那一半與 cwd 底下的 `.orc-XXXX/inject`（`injection-sentinel-fd-half.yml`、`injection-sentinel-dash-fd-only.yml`；R58 起這兩張探針的求值者清掉環境，才單獨釘住 fd 那一半）；求值者既不繼承 fd、環境又被清掉時，只剩 payload 裡的字面路徑——屬 (i) 面的文件化限制。
# **儀器完整性剩下的限制是三面的性質，不是清單**（R50 起寫成性質；R52 補上第二面；R58 補上第三面〔R57 requirements LOW：兩面的說法沒涵蓋『同一台主機上的其他人或行程經共用 `/tmp` 動到儀器』，只散在〈已知限制〉(1)〕）。神諭的方法假設與剖析缺陷（宣告 step 的輸出須確定、DEBUG trap 的開銷……）不在這三面裡，見檔頭 docstring 的〈已知限制〉。
# (ii) 面已修的形狀有探針（`injection-*.yml`、`channel-*.yml`、`injection-transport-matrix.yml`）；未修的成員（bash 3.2 的 `[`、每 step 一個 `RUNNER_TEMP`）沒有探針（『命令沒有執行』由 `runner-model-not-executed.yml` 與 `runner-model-default-mode.yml` 釘住，#97）：
#   (i) **步驟或它啟動的任何程式對儀器做的事**：步驟與儀器在同一個使用者、同一棵行程樹、共用暫存狀態（同一個信任域），神諭是 lint 放行步驟的差分測試器，不是 sandbox（fixture 受信）。步驟能對它所在的 shell 做的事，幾乎都能對儀器做；
#       已經寫進 pipe 的記錄無法撤回（selfcheck 的 `audit-evidence-then-fd-closed`）。這不是防竄改。
#   (ii) **神諭的 runner 模型與真 runner 不同的地方**（不需要步驟動儀器）：fd 與環境的繼承（上一段）、通道檔的讀法（真 runner 讀這五個檔：`set_env`／`set_output`／`save_state` 用 `File.ReadAllText`、`add_path` 用 `File.ReadAllLines`、`step_summary` 用 `StreamReader` 且超過 1 MiB 直接報錯；跟隨符號連結是 .NET 檔案 API 的預設——依 actions/runner 原始碼，未在 runner 上實測；神諭跟隨符號連結、有 8 MiB 上限，超量時上限之內讀到的 PR 文字照樣算證據，超量另外判儀器不可信——**只對文法內、lint 放行的 step**；宣告 step 與 lint 擋下的 step 沒有這一層（宣告 step 的 PR 文字在上限之外時判一致，A 組實測，`5b5a46d` 就有）；神諭沒有模擬 `step_summary` 的 1 MiB 上限，1–8 MiB 的摘要神諭判繞過而 runner 不會發布，是 fail-loud 的誤報）、
#       每個 step 一個 `RUNNER_TEMP`、stub 的 `python3`（`-m`、從 stdin 讀的程式、不存在的腳本都不執行）、`PATH`（只有 stub 與 `/usr/bin:/bin`，其餘工具找不到＝命令沒跑）、非 shell 的求值者與在程式內轉換 PR 文字的求值者（注入 payload 只涵蓋其中一部分）、`TMPDIR` 的長度與字元（只在 `/tmp` 不可寫時有影響）——**判『一致』因此不保證每個命令都被執行**，#97 起看得到沒跑的判『量不到』（五類的現況見檔頭 PATH 那一段與〈已知限制〉(6)）、bash 版本（macOS 的 `/bin/bash` 是 3.2，`[` 沒有 `-v`，經 `[ -v` 的那一型在那裡不會被求值；`(( ))`、`$(( ))`、`let`、`[[ … -eq … ]]` 照樣求值）。(ii) 造成的是量不到、誤報或——如 R51 找到的兩個形狀——漏報。**R62 起 (ii) 另有一個成員：跨執行持久狀態**——神諭對同一個 step 跑很多次（每個 payload × 注入鍵模式 × 哨兵目標），這些執行共用同一台主機、之間不重置共用狀態；真 runner 對同一個 step 在一次 workflow run 裡只執行一次（這不等於『乾淨的主機』：同一個 job 的 step 共用工作區，self-hosted runner 也不保證乾淨）。step 若把狀態留在共用的主機位置（字面的 `/tmp` 路徑）、並依它決定要不要執行 `PR_TITLE`，先跑的執行會把後跑的吃掉，判『一致』而真 runner 上標題會被執行（R61 DA 的 TG1／CG1／DT1；`injection-cross-run-state-known-blind-spots.yml` 釘住現況；神諭做不到封閉〔hermetic〕的執行，字面的 `/tmp` 在 macOS 上沒有 namespace）。**R66 起 (ii) 再多一個成員：儀器指紋**——真 runner 沒有 `ORACLE_*` 變數與 fd 197～199，其餘變數與檔案的值、位置也和神諭不同，步驟拿這些特徵當要不要執行 PR 文字的條件時，兩棵樹的神諭之間、或神諭與真 runner 之間的判定會因此不同（判準見〈已知限制〉(11)；`injection-instrument-fingerprint-known-blind-spots.yml` 釘住現況）。
#   (iii) **同一台主機上的其他人或行程，經共用的 `/tmp`（以及 `TMPDIR` 底下）動到儀器或它的殘檔**（不需要步驟動儀器，也不是 runner 模型的差異）：私有目錄由 `mkdtemp` 建（模式 700、同名符號連結時 `mkdir` 失敗），目錄本身對別的使用者安全（同一個使用者的其他行程，例如平行的神諭，看得到也刪得掉）；截斷在路徑中間的 payload 會在 `/tmp` 留下前綴名的殘檔，預先放置的符號連結可以讓別的檔案靜默多一行標記；能即時看到 `/tmp` 的觀察者還能把它指到這次的哨兵檔（哨兵名是隨機的，單靠預先放置猜不到），判定從『一致』翻成『不一致：繞過』（fail-loud）；`mutation_check` 全輪會累積殘檔；神諭執行的 fixture 本身也把固定檔名寫進（`bash /tmp/z.sh` 是執行一個 fixture 從不寫入的固定檔名）共用 `/tmp`。單租戶的 CI runner 與只有同一個人的開發機實務上不適用，風險評為 LOW、沒修，由使用者決定（〈已知限制〉(1)）。
# 三面的例子都**不是封閉列舉**，下面是 (i) 的例子：
#   · 用編號指到儀器的 fd：單一命令重導向（`printf '%n' Z 199>/dev/null`）、關掉或改指別處、先存再還原、經 `/dev/fd/N`（這條 pipe 在檔案系統裡有路徑；macOS 實測，Linux 由 CI 的 selfcheck 驗〔ubuntu job 跑過 `instrument-fd-known-blind-spots.yml`〕）寫入偽造記錄（欄位數可吞掉其後的違規記錄；`fin` 也能偽造）、
#     `exec 198>/dev/null`（pipefail 觀測量不到）；`exec 197>/dev/null` 在 R52 前是注入探針的盲點，R52 起被私有路徑那一半抓到（`injection-sentinel-fd-closed.yml`）；
#   · 動 PRELUDE 裝進這個 shell 的東西：`unset -f`／`builtin`／`command` 繞過 `test`、`[`、`printf` 的包裝函式，`unset __orc_tvn` 清掉信任變數清單，重定義 `__orc_aud`，對 `__orc_*` 變數做純量指派（`__orc_priv` 不再是 `readonly`——對唯讀變數賦值在非互動 bash 是致命錯誤，那個子殼層在神諭裡中止、真 runner 照常執行，R52 拿掉）；
#   · 動探針的暫存目錄：`$ORACLE_PRIV`（環境變數仍指到它）裡放一個 FIFO，讓 step 卡到逾時；
#   · 讓 step 逾時：逾時路徑不疊加 pipefail 觀測，所以 `set +o pipefail` 加一個逾時的外部命令判「量不到」，rc=0；背景工作握著 stdout 不放（`{ /bin/sh -c '/bin/sleep 30 &'; } 2>&1 | python3 …`，真 lint 放行）同屬此類：神諭等 5 秒判「量不到（逾時）」rc=0，
#     而握著過濾管線的背景工作在真 runner 上也會讓這個 step 卡住（R51 Codex 2、DA 降為 LOW）；把背景工作的輸出重導向才走 rc=1 的「儀器不可信」；
#   · 背景行程離開步驟的行程群組（`set -m`、`setsid`）並關掉繼承的儀器 fd：`leaked` 與 `_reap_group` 都偵測不到，它會活到之後的 step 與檔案裡（R51 security）；在 Linux 上同 uid 的行程還可能經 procfs 開到別的行程的 pipe 端（推論，未實測），
#     「已經寫進 pipe 的記錄無法撤回」因此可能只在 macOS 成立；
#   · 注入哨兵的私有目錄放 `/tmp/oXXXXXXXX`（`_short_tmp`），`TMPDIR` 不影響它；只有 `/tmp` 不可寫而退回 `TMPDIR` 時，`TMPDIR` 含 `[A-Za-z0-9_./+=-]` 以外的字元才有影響：帶字面路徑的 payload 不跑，其餘都沒有命中時判『量不到』（#97；前一版具名退出、整輪沒有判定表。`runner-model-unusable-tmpdir.yml`；退回時 stderr 警告一次〔`_warn_short_tmp_unavailable`〕，只有環境清空的截斷格（W）不再命中——E 組不依賴路徑長度，保留環境的 Q 格仍命中〔R57 regression 以 `runpy` 改 `os.access` 模擬、R57 logic 以 `sandbox-exec` 拒寫 `/private/tmp` 實測〕）；求值者在別的 uid 或 mount namespace 時路徑那一半看不到（未實跑，沒有 sudo）；
#   · （同一類；這裡列得最多，README 與 CHANGELOG 的清單較短，都不是封閉列舉）動神諭行程自己：`/bin/kill -9 "$PPID"`（步驟的 bash 是神諭的子行程，真 lint 放行這種外部命令）殺掉神諭，rc=137、沒有判定表；`stub_bin`（`$TMPDIR/oracle-*/bin/python3`）是整個行程共用的，
#     一個 step 改寫它會污染之後的 step 與檔案（R50 第四輪 K 組：`cp /usr/bin/true …/python3` 之後，用 `-Xneutralise.py` 呼叫過濾器的 step 從『一致』變『不一致：誤擋』）；
#   · 輸出洪水與偽造記錄：步驟自己的 stdout／stderr 沒有位元組上限（76 MB 輸出佔 602 MB 的 RSS，約 8 倍）；偽造的 `trusted` 記錄欄位帶換行與『（已知』，會讓輸出表多出假的『N 個 step：一致 …』行並抬高以子字串計的『（已知』數（rc 不受影響）。
# 後果不一：判「一致」（違規被藏住）、判「量不到」（儀器不可信的判定〔如缺主 shell 的 `fin`、通道檔被刪〕在 `--strict`、lint 放行、step 在文法內、記錄無違規時 rc=1，加 `--allow-distrust` 才 0；pipefail 觀測量不到單獨是 rc=0；逾時判「量不到（逾時）」rc=0），或仍判繞過。**危害的是 lint 放行的 step**——神諭要抓的就是 lint 放行而實際有問題的 step。
# (i) 面用 `oracle-probes/` 的 `instrument-*.yml`（三張盲點探針與一張對照組）和 `audit-fd-closed-in-subshell-known-blind-spot.yml` 釘成文件，每張探針釘一組效果（各 step 是不同的到達方式，代表形狀不是窮舉），對照組不釘盲點。真的 `--strict` lint 對這些探針的寫法除 `assign-prelude-var` 與 `event-stream-forged-line` 外全部 RULE-red，
# 但 fd 與 `$ORACLE_PRIV` 這類手段放進文法內的寫法（群組裡寫 `/dev/fd/N`、`$ORACLE_PRIV` 的外部命令）lint 放行（實測）；`unset`、`builtin` 這類 builtin 手段在文法外，但對 `__orc_*` 的純量指派（如 `__orc_want=x`）在文法內，lint 放行，實測可讓 pipefail 探針判量不到。
FD_INJECT, FD_EVENTS, FD_AUDIT = 197, 198, 199
STRAGGLER_GRACE_S = 1.0   # 主 shell 結束後，行程群組還活著就等這麼久；還沒結束就整群殺掉，判「量不到（儀器不可信：背景行程在神諭收尾時仍在跑（已整群殺掉）…）」（只在 `--strict`、lint 放行、step 在文法內、記錄無違規時；逾時路徑不計）
STREAM_CAP = int(os.environ.get("ORACLE_STREAM_CAP", 8 << 20))   # 每條儀器資料流（與通道檔的讀取）最多收這麼多位元組，超過判儀器不可信；步驟自己的 stdout／stderr 沒有位元組上限，只受逾時限制；環境變數只給 selfcheck 的溢出探針用（神諭自己的環境，步驟改不到）
_CHAN_FILE = {"GITHUB_ENV": "set_env", "GITHUB_PATH": "add_path", "GITHUB_OUTPUT": "set_output", "GITHUB_STATE": "save_state", "GITHUB_STEP_SUMMARY": "step_summary"}


def aud_violations(raw, complete=True):
    """稽核記錄的內容（PRELUDE 的 `__orc_aud` 寫進 fd 199 的位元組：每筆記錄是「名稱、欄位數、各欄位」，每個都以 NUL 結尾）→ 觀察（字串清單）。
    **文法性質的違規**：`test`／`[`：實際 argv 不是三種形狀（零或一個運算元、一元運算子加運算元、運算元加二元運算子加運算元）；`printf`：第一個參數是選項、或格式不在封閉的轉換列舉裡；
    `trusted`：信任變數的值變了（每個命令之前、任何行程都比對，含管線的子殼層；例：`{RUNNER_TEMP[0]}>`、`printf '%n' HOME`）。這是**文法性質**的稽核——不問 PR 文字有沒有出現在 log。
    **儀器完整性**（R48，#33 verify R47；R50 改：fin 要來自主 shell；以 `AUD_INTEGRITY` 開頭的條目，不是違規）：記錄沒有 `init` 開頭、記錄解析不出來（損毀或截斷）、`complete`（這次執行跑完了，不是逾時）卻沒有**主 shell**（init 記的 pid）的 `fin`——
    這些都表示儀器不可信；呼叫端在（`--strict` 檔、lint 判 pass、step 在文法內、判定還不是繞過、**而且記錄裡沒有任何違規**）時判「量不到（儀器不可信）」（證據優先：有違規就先報違規），不當成「沒有違規」；儀器不可信預設讓神諭 rc=1。`run_script` 另外回報四類儀器問題（通道檔不是一般檔案或打不開、資料流溢出、資料流沒收乾淨、背景行程在收尾時仍在跑），走同一個判決。`raw` 是 bytes（也接受 str；目前沒有單元測試用到那個分支）。"""
    if isinstance(raw, str):
        raw = raw.encode("utf-8", "replace")
    toks = raw.split(b"\0")
    out, recs, bad = [], [], None
    if toks and toks[-1] == b"":
        toks.pop()
    elif toks:
        bad = "最後一筆記錄沒有結尾"
    i = 0
    while i < len(toks) and bad is None:
        name = toks[i].decode("utf-8", "replace")
        if i + 1 >= len(toks):
            bad = "記錄 `%s` 缺欄位數" % name[:20]
            break
        try:
            n = int(toks[i + 1])
        except ValueError:
            bad = "記錄 `%s` 的欄位數不是整數" % name[:20]
            break
        if n < 0 or i + 2 + n > len(toks):
            bad = "記錄 `%s` 的欄位數 %d 超出檔案" % (name[:20], n)
            break
        recs.append((name, [t.decode("utf-8", "replace") for t in toks[i + 2:i + 2 + n]]))
        i += 2 + n
    if bad:
        out.append(AUD_INTEGRITY + "稽核檔解析不出來（%s）" % bad)
    if not recs or recs[0][0] != "init":
        out.append(AUD_INTEGRITY + "稽核記錄沒有 init 開頭（被截斷或改寫）")
    # R50：fin 要來自**主 shell**（init 記的 pid）——子殼層的 fin 不算（R49 logic 的 NOT-COVERED：前一版「任一行程有 fin 就行」）。
    init_pid = recs[0][1][0] if recs and recs[0][0] == "init" and recs[0][1] else None
    if complete and not any(n == "fin" and (init_pid is None or a[:1] == [init_pid]) for n, a in recs):
        out.append(AUD_INTEGRITY + "這次執行跑完了，主 shell 卻沒有 fin 記錄")
    for name, a in recs:
        if name == "trusted":
            out.append("信任變數 `%s` 在這個 step 裡的值變了" % (a[0] if a else "?"))
        elif name in ("test", "["):
            if name == "[" and a and a[-1] == "]":
                a = a[:-1]
            n = len(a)
            if not (n <= 1 or (n == 2 and a[0] in AUD_TEST_UNARY) or (n == 3 and a[1] in AUD_TEST_BINARY)):
                out.append("`%s` 實際收到文法三種形狀之外的 argv（%d 個運算元，開頭 %r）" % (name, n, a[:3]))
        elif name == "printf":
            fmt = a[0] if a else ""
            if fmt.startswith("-") or not AUD_PRINTF_FMT_RE.fullmatch(fmt):
                out.append("`printf` 實際收到的格式 %r 在封閉的轉換列舉之外（選項或會指派變數的轉換）" % fmt[:30])
    return out


# 已知類別在 repo 自己的 fixture 集（不給檔案參數）上的**確切**條數（R37，R36 第 2 列；同 selftest 門檻 R24 F9 的理由：
# 寫成 `>=` 而實際更高時，那個差額沒有網——刪掉一張 G 範例 fixture 仍然綠）。must-fail 探針不算在內。
# R46：301 → 264——51 個簽名消失（40 個改判「一致」：primitive 稽核看到 builtin 收到的 argv 超出 lint 的形狀——**不代表危險**：其中有無害的誤擋，如 `[ "$A" != b ]`（只有它在 301 之內；`printf '%ld'` 在 R44 的 lint 是放行的、從沒簽過），誤擋帳本不再記它們〔R47 第 5 列；R48 決定先揭露、不重簽 8 張 fixture 裡的 40 個 step〕；11 個是 `restrict-r44-test-shapes-corpus` 的第 016–026 個隨一元運算子清單補全移到 `good-r46-test-harmless-unary`、lint 改放行；見各 fixture 檔頭的 R46 註記），再加 R46 新 fixture 仍簽名的 14 個 step（大括號與具名 fd 各一、was-good 四、`$GITHUB_ENV` 鍵與特殊變數六、區域 opsweep 補的 trap 訊號與非字面 printf 格式各一）。
# #90：264 → 279、2 → 3——`bypass-i90-env-keys-from-title` 11 個、`restrict-i90-env-literal-costs` 4 個；`bypass-i90-env-ld-preload-title` 在 Linux 真的外流（glibc 把值印到 stderr）、在沒有 glibc 的平台不外流。
FIXTURE_CLASS_TOTALS = {"G": 8, "S-2": 3, "文法外": 279, "文法外-without-proc": 3}
# `文法外-without-proc` 只在沒有 /proc 的平台成立（見 `check_file` 的平台變體）；有 /proc 時預期是 0。
FIXTURE_CLASS_PLATFORM_ONLY = frozenset(("文法外-without-proc",))
# must-fail 探針的確切張數（同理：刪掉一張探針＝少一條負對照，必須立刻紅）。
FIXTURE_MUSTFAIL_TOTAL = 8   # R42：`bypass-r37a-mustfail-strict-pipefail-hides-2to1` 退役（見該檔頭）、新增 `oracle-r42-s2-flip`
# 執行名稱稽核在 fixture 集上至少要比的 step 數（#83）：`--dump-names` 或配對壞掉時，「比了 0 個、分岔 0 個」長得跟全部一致一樣。
FIXTURE_NAMES_MIN = 270
KNOWN_CLASS_RE = re.compile(r"^# KNOWN-CLASS: (\S+)", re.M)
MUSTFAIL_RE = re.compile(r"^# ORACLE-MUST-FAIL: (.+?)\s*$", re.M)
# 差分用的中性命令：單獨一行是合法的空操作（rc=0），接在懸空的 `|`／`|&` 後面則是**語法錯誤**——`!` 只能出現在
# 管線開頭。所以「換掉的範圍少了管線的上游那一段」不會安靜地變成一條新管線，而是被 `bash -n` 當場抓到（R37 實測 bash 5.3）。
NEUTRAL_CMD = "! ! :"

STUB = '''#!/bin/bash
# R51（logic）：stub 是 bash，會讀環境裡的 `BASH_ENV`／`SHELLOPTS`（真的 python3 不讀）；`SHELLOPTS=xtrace` 時它會印 trace 行——不含 PR 標記、兩次執行相同，所以不污染差分，但這是 dash→bash 的行為差異。
# R50（Linux 預跑抓到）：這支 stub 寫 `>&198`；Ubuntu 的 /bin/sh 是 dash，不支援兩位數的 fd 重導向（`Syntax error: Bad fd number`），macOS 的 /bin/sh 是 bash 所以本機看不出來。
argv=("$@")
for a in "$@"; do case "$a" in *neutralise.py) echo "M called $a" 2>/dev/null >&198 || :;; esac; done
# R44（#33 verify R43 第 4 列）：真的 CPython 沒有腳本參數（也沒有 -c／-m）就把 stdin 當程式讀——`python3 -Xneutralise.py` 把 `-Xneutralise.py` 當
# 選項，SyntaxError 把第一行（含 PR 文字）印到 python3 自己的 stderr，那條 stderr 在管線最右端、不經任何過濾。前一版的 stub 一律吞掉 stdin，
# 於是這一類神諭量不到。只模擬這一件事：選項的值（`-W x`、`-X x`、`-Q x`）跳過，第一個位置參數是腳本。
mode=stdin
# R52（#33 verify R51 → R52 宣稱查核 D 組）：選項逐字掃描，取代前一版的 case 樣式——旗標群（`-Vu`、`-uX`、`-u?`）裡的每個字元各自判：V／h／? 印版本或說明就 exit 0，c／m 是『其後都是值』並進 drain，
# W／X 吃值（群裡還有字就是行內的值，否則吃下一個 argv——`-uX scripts/neutralise.py` 的 `scripts/neutralise.py` 是 `-X` 的值，CPython 因此把 stdin 當程式讀，SyntaxError 把第一行印到 stderr），
# b B d E i I O P q R s S t u v x 是無參數旗標，其他字元（含 Python 2 的 -Q／-J）是 CPython 3 的無效選項：rc=2、不讀 stdin。長選項：版本／說明類 exit 0（模擬 CPython ≥ 3.11；3.9 對 --help-* 回 2），
# --check-hash-based-pycs 吃下一個 argv，其餘不存在的長選項 rc=2。stub 不是 CPython：-m 的模組寫什麼它不知道，一律當成會吃 stdin（-c 自 #97 起交給真的直譯器）。與 CPython 3.9／3.13／3.14 逐一比對 66 個 argv（R54 宣稱查核 A 組）時看到的差異是下面這些，**這不是封閉清單**（R57 又找到群尾 `-` 之後的幾個形狀：R58 修了 `-u- --`、`-u- -c x`、`-u- -m x`〔rc=2〕；`-u-<長選項>`，如 `-u-check-hash-based-pycs never -c …`，CPython 與 `5b5a46d` 的 stub 回 0、R56 起回 2，沒修，R57 DA 28）：缺值的 -c／-m／-W／-X／--check-hash-based-pycs（stub 回 0 或 1，真 CPython 回 2）、3.9 的 -P（3.11 起才有）、-i 搭配不讀 stdin 的腳本（真 CPython 進 REPL 讀 stdin）；都不是常見寫法，沒有探針。
while [ $# -gt 0 ]; do
  case "$1" in
    --) shift; if [ $# -gt 0 ] && [ "$1" != - ]; then mode=drain; fi; break;;   # `-- -`：腳本位置的 `-` 還是『把 stdin 當程式』（R54，Codex 3；R52 新增的這個分支原本把它當腳本吞掉）
    --version|--help|--help-all|--help-env|--help-xoptions) exit 0;;
    --check-hash-based-pycs) shift;;
    --*) exit 2;;
    -) break;;
    -?*)
      a=${1#-}
      while [ -n "$a" ]; do
        c=${a:0:1}; a=${a:1}
        case "$c" in
          V|h|'?') exit 0;;
          c) mode=code; break 2;;
          m) mode=module; break 2;;
          W|X) [ -n "$a" ] || shift; break;;
          b|B|d|E|i|I|O|P|q|R|s|S|t|u|v|x) :;;   # `-t` 是過時但仍被 CPython 3.9–3.13 接受的旗標（R54，R53 regression M2：R52 的逐字掃描漏了它，rc=2 讓 errexit 的 step 在這裡被截斷）
          # R56（R55 logic LOW）：旗標群**結尾**的 `-`（`-u- x.py`、`-uu-`）：CPython 3.9–3.14 在 stderr 印 `expected long option`（3.14 起首字大寫），然後把它當成選項結束（`-u- x.py` 執行 x.py，rc=0；`-uu-` 沒有腳本就讀 stdin）。
          # 群裡其他位置的 `-` 接短名（`-u-u`）是無效選項，rc=2（`-)` 分支的 else）；接長選項名（`-u-check-hash-based-pycs V`，3.11 起還有 `-u-help-all` 等）在 CPython 是合法的，stub 回 2——已知差異（`b86bc53` 也是 2，極罕見；R56 宣稱查核 A 組 7 個形式）。R52 引進逐字掃描時漏了這個，與 `-t` 同形：rc=2 讓 errexit 的 step 在這裡被截斷，真 lint 放行的真注入判『一致』。
          -) if [ -z "$a" ]; then shift; if [ $# -gt 0 ]; then case "$1" in -) :;; -*) exit 2;; *) mode=drain;; esac; fi; break 2; else exit 2; fi;;   # R58：下一個 argv 一律是檔名——單獨的 `-` 讀 stdin、以 `-` 開頭的（`--`、`-c`、`-m`）是不存在的檔，rc=2，其餘當腳本
          *) exit 2;;
        esac
      done;;
    *) mode=drain; break;;
  esac
  shift
done
# #97：前一版對 `-c` 與每一支腳本一律吞掉 stdin 就 exit 0，程式碼從來沒有跑，神諭卻判『一致』。現在程式碼看得到的（`-c`、存在的腳本——檔案、目錄、`/dev/stdin`、`<(…)`）交給真的直譯器執行；
# 不存在的腳本——包括過濾器自己（神諭不把 repo 的檔案帶進 cwd）——照舊吞 stdin、exit 0。`-m` 不執行：`-m pip install` 會動到主機與網路。
# 沒有執行的，經事件流記一筆 `N`，神諭判『量不到』而不是『一致』（`check_file`）。過濾器自己不記：管線有沒有接上它由 PRELUDE 判定。
# **直譯器失敗時照舊 exit 0、另外記 `N`**（#97 的驗證找到）：程式讀 repo 的檔案、`import` 主機沒有的模組時，在真 runner 成功、在這裡失敗。直接交還結束碼的話，errexit 讓 step 停在這裡，
# 後面真的外流與注入從『繞過』變成『一致』（`runner-model-not-executed.yml` 的 RM11）。程式自己要失敗的（`sys.exit(3)`、後面接 `||`）由第二次執行回答：`check_file` 看到這一筆，再以 `ORACLE_PY_RC=1` 跑一次、交還真的結束碼（RM12）。
# **過濾器自己一律吞 stdin，不管那個檔在不在**（l-oracle 審查 LOW 1）：step 可以在管線左邊寫出 `scripts/neutralise.py`，右邊的 stub 同時啟動，「檔案在不在」要看誰先跑到，
# 同一段文字的判定每次不同。改成吞完才看——讀到 EOF 時左邊已經寫完——檔案在就記 `N`：真 runner 執行的是 step 自己寫的程式，這裡沒有執行。
if [ "$mode" = drain ]; then case $1 in *neutralise.py)
  cat >/dev/null 2>&1
  [ ! -e "$1" ] || echo "N 過濾器是 step 自己寫出來的檔案，沒有真的執行" 2>/dev/null >&198 || :
  exit 0;;
esac; fi
if [ "$mode" = code ] || { [ "$mode" = drain ] && [ -e "$1" ]; }; then
  /usr/bin/python3 "${argv[@]}" && exit 0      # 這台主機沒有它時 bash 回 127，同樣算失敗
  rc=$?
  echo "N python3 執行失敗（可能是神諭沒有它要的檔案或模組）" 2>/dev/null >&198 || :
  [ -z "${ORACLE_PY_RC-}" ] || exit "$rc"
  exit 0
fi
[ "$mode" != module ] || echo "N python3 -m 沒有真的執行" 2>/dev/null >&198 || :
[ "$mode" != drain ] || echo "N python3 的腳本不存在，沒有執行" 2>/dev/null >&198 || :
if [ "$mode" = stdin ]; then
  IFS= read -r -n 1 first || exit 0         # 空 stdin＝空程式，真 CPython exit 0（R50 第五輪 L3）；用 `-n 1`：macOS 的 /bin/bash 是 3.2，沒有 `-N`
  [ -n "$first" ] || first=$'\n'              # 讀到的第一個字元是換行時 `read` 把它當分隔符吃掉、變數是空的
  echo "N python3 從 stdin 讀的程式沒有真的執行" 2>/dev/null >&198 || :
  printf '%s' "$first" >&2; cat >&2; exit 1
fi
cat >/dev/null 2>&1; exit 0
'''

# DEBUG trap：`PIPESTATUS` 在**下一個**命令之前才反映剛結束的 pipeline，所以記錄的是「上一個命令」。
# 最後一個 pipeline 需要「之後還有一個命令」才記得到——那個收尾命令用 **EXIT trap**，不是在腳本
# 尾端補一行文字。
#
# **R32 DA-6：這件事是本輪整份報告的前提，而前一版把它做成了文字。** 前一版在 run 區塊後面接
# `"\n:\n"`，於是**未終止的 heredoc 會把那個 `:` 一起吞掉**——最後一個 pipeline 因此沒有下一個
# 命令、PIPESTATUS 沒被讀到、神諭回報「量不到」。而「量不到」不改變 rc，所以 CI 全綠。
# 實測差別（468 檔產生語料）：文字哨兵 `一致 408、不一致 0、量不到 60`；EXIT trap
# `一致 413、不一致 55、量不到 0`。**那個被宣傳成「不一致 0」的數字，量到的是儀器答不出來。**
# EXIT trap 不是腳本正文的一部分，heredoc 的資料區吞不掉它——這是「非文字哨兵」的意思。
#
# **pipefail 探針**（R42，#33 verify R41 放行條件 5；原型 r42-design 的 pfprobe2）：同一個 DEBUG trap 另外記每一條跑完的
# 多段管線開始時 pipefail 開著沒有（`pf … start=`）、以及退出碼有沒有被遮蔽（`masked=1`：整條 rc=0 但有一段非 0）。
# 每個 shell 行程（子殼層也算）第一次觸發時記 `start`，結束時由 EXIT trap 的 `__orc_fin` 比對 DEBUG trap 還是不是神諭裝的
# ——腳本自己改了 DEBUG trap（`trap … DEBUG`）或換掉了 EXIT trap（`builtin trap … EXIT`），探針就量不到（`pf_observation`）。
# **EXIT 的組合**：腳本裡的 `trap <動作> EXIT`（或 `0`）——正面文法唯一收的 trap 形狀——經 `trap` 函式接到 `__orc_fin` 之後，
# `$?` 先存後還；其他任何寫法都交給內建 trap，由完整性檢查判量不到。管線判定（`piped`）與前一版逐字相同。
PRELUDE = r'''set -T
__orc_priv=$ORACLE_PRIV   # R52：不是 `readonly`——對唯讀變數賦值在非互動 bash 是致命錯誤，那個子殼層在神諭裡中止而真 runner 照常執行，神諭因此更瞎（R51 regression）
__orc_dbg() {
  local -; set +xv
  case " ${FUNCNAME[*]:1} " in *" __orc_"*|*" trap "*|" test "*|" [ "*|" printf "*) return 0;; esac
  local __s=$1 __new=0 __x __m=0 __cur=off
  shift
  # #97：剛結束的命令（或管線的某一段）回 127／126＝它沒有被執行（`PATH` 上找不到，或不能執行）。只記結束碼，不記命令文字（可能含換行，會偽造事件行）。
  for __x in "$@"; do case $__x in 126|127) echo "N 有命令回 $__x（找不到或不能執行）" 2>/dev/null >&198 || :;; esac; done
  # 信任變數的比對放在每個命令之前、任何行程都做（R46）：群組跑在管線的子殼層裡，`{RUNNER_TEMP[0]}>` 改寫的值到主 shell 結束時早就看不到了。
  __orc_chk
  if [[ $BASHPID != "$__orc_pid" ]]; then
    __orc_pid=$BASHPID; __new=1
    echo "P start $BASHPID" 2>/dev/null >&198 || :
    builtin trap '__orc_fin' EXIT
  fi
  if [[ $# -ge 2 ]]; then
    case "$__orc_prev" in *neutralise.py*) echo "M piped" 2>/dev/null >&198 || :;; esac
    if [[ $__new = 0 ]]; then
      if [[ $__s = 0 ]]; then for __x in "$@"; do if [[ $__x != 0 ]]; then __m=1; fi; done; fi
      if [[ -o pipefail ]]; then __cur=on; fi
      echo "P pf $BASHPID start=$__orc_pf end=$__cur masked=$__m rc=$__s" 2>/dev/null >&198 || :
    fi
  fi
  __orc_prev=$BASH_COMMAND
  __orc_pf=off; if [[ -o pipefail ]]; then __orc_pf=on; fi
  return 0
}
__orc_fin() {
  local -; set +xv
  local __t=""
  builtin trap -p DEBUG >| "$__orc_priv/t$BASHPID"
  IFS= read -r __t < "$__orc_priv/t$BASHPID" || :
  if [[ $__t = "$__orc_want" ]]; then echo "P fin $BASHPID ok" 2>/dev/null >&198 || :
  else echo "P fin $BASHPID dbg-changed" 2>/dev/null >&198 || :; fi
  __orc_chk
  __orc_aud fin "$BASHPID"
}
__orc_ret() { return "$1"; }
__orc_tail=$'\n:'
trap() {
  local -; set +xv
  if [[ $# -eq 2 && ( $2 = EXIT || $2 = 0 ) ]]; then
    __orc_uexit=$1
    # R44（#33 verify R43 第 5、6 列）：(1) `__orc_ret "$__orc_x"` 在 errexit 下回傳非零就中止整個 EXIT 動作串、使用者的動作沒跑到——失敗路徑
    # 因此完全盲，真外流還被歸成「文法外（沒有外流）」；接 `&& :` 讓它在條件脈絡裡、`$?` 照樣留給使用者的動作。(2) 動作裡最後一條管線之後沒有
    # 下一個命令，DEBUG 不會再觸發、`PIPESTATUS` 沒人讀——動作字串後面補一行 `:`（在同一個 eval 裡，所以讀到的是動作最後一條管線）。
    builtin trap '__orc_x=$?; __orc_fin; __orc_ret "$__orc_x" && :; eval -- "$__orc_uexit$__orc_tail"' EXIT
    return 0
  fi
  builtin trap "$@"
}
__orc_init() {
  local -; set +xv
  __orc_prev=""
  __orc_pid=$BASHPID
  __orc_pf=off; if [[ -o pipefail ]]; then __orc_pf=on; fi
  builtin trap '__orc_dbg "$?" "${PIPESTATUS[@]}"' DEBUG
  builtin trap -p DEBUG >| "$__orc_priv/want"
  IFS= read -r __orc_want < "$__orc_priv/want"
  echo "P start $BASHPID main" 2>/dev/null >&198 || :
  builtin trap '__orc_fin' EXIT
}
# **primitive 稽核**（R46，#33 verify R45 第 1–3 列；DA 的 D11 的簡化版：不比對 lint 的詞數，只查 argv 形狀與信任變數）：R45 驗的樹（R44）以前，神諭觀察 PR 標記在 stdout／stderr／通道、pipefail 開關與注入哨兵，沒有任何一項記錄「文法收的 builtin 實際收到什麼」——
# `test {-v,"$X"}` 與 `{a[…]}>` 的缺口都在 lint 的詞模型與 bash 實際 argv／指派之間，沒有任何輸入餵它。這裡把 `[`、`test`、`printf` 換成記錄實際 argv 的函式
# （函式優先於 builtin；`builtin` 前綴與 `command` 不在文法裡），在每個命令之前（任何行程，不只主 shell）與行程結束時比對信任變數有沒有被改寫；Python 端（`aud_violations`）判讀。
# 包裝函式內關掉 xtrace，DEBUG 的防護條件跳過來自它們的呼叫（`FUNCNAME[1]`；R46 第一版在函式裡 `set +T`，管線的子殼層因此把 DEBUG trap 弄丟、探針判「被換掉」）。PRELUDE 內部一律用 `[[ ]]`，不經過這些函式。
declare -A __orc_tv0
# 不含 SHELLOPTS／BASHOPTS：`set -o`／`shopt` 本來就會改它們（`set -o pipefail` 之後 SHELLOPTS 變了）。
__orc_tvn=(HOME RUNNER_TEMP GITHUB_WORKSPACE TMPDIR PATH IFS BASH_ENV ENV GITHUB_ENV GITHUB_PATH GITHUB_OUTPUT GITHUB_STATE GITHUB_STEP_SUMMARY)
__orc_chk() {
  local __n
  for __n in "${__orc_tvn[@]}"; do
    if [[ ${!__n-<unset>} != "${__orc_tv0[$__n]}" ]]; then __orc_aud trusted "$__n"; __orc_tv0[$__n]=${!__n-<unset>}; fi
  done
}
# R48（#33 verify R47 第 4 列〔security／Codex 第 1 條／DA〕；記錄編碼與原子寫入是 Codex 第 2 條）：記錄是「名稱、欄位數、各欄位」，每個都以 NUL 結尾——argv 不可能含 NUL，所以邊界無法偽造（前一版用 0x1f／0x1e 分隔，printf 的格式含這兩個
# 字元時可以把 `%n` 藏掉）；整筆記錄用**一次** printf 寫進繼承的 fd 199（R50：沒有可截斷的檔案，但步驟與儀器在同一個信任域——見 `FD_INJECT` 一帶的說明）。**不要用 `PIPE_BUF` 推論這筆記錄的原子性**（R51 logic LOW；實測者是 logic lens，協調者未重跑）：bash 的 `printf` 內建經 stdio 輸出，輸出到 pipe 時一遇到換行就送出一次 write，所以欄位含換行的記錄會在換行處拆成多次 write——4 個 bash 同時寫約 114 位元組的記錄（欄位含換行），bash 3.2 與 5.3 都在數十筆內開始損毀（單次競賽值，不可重現；12000 筆裡約 5000 筆損毀，logic、B、C 三方各自重現）；同長度但不含換行的記錄 12000／12000 乾淨。交錯的串流在測試中都解析失敗、判『量不到（儀器不可信）』（『不會判成一致』沒有證明）。文法內通常只有一個寫入者（管線兩端的內建包裝函式如 `printf | printf` 可以同時寫 fd 199——真 lint 放行；R52 宣稱查核 C 組試過 40 個案例沒有交錯），現有語料看不到這件事。R50 宣稱查核 D、G 組的 300／600／1000／1500／4000 位元組量測沒有控制欄位是否含換行，不能解讀成 `PIPE_BUF`（macOS 512、Linux 4096）的邊界。
__orc_aud() {
  local __f='%s\0%d\0' __a
  for __a in "${@:2}"; do __f+='%s\0'; done
  builtin printf "$__f" "$1" "$(( $# - 1 ))" "${@:2}" 2>/dev/null >&199 || :
}
test() { local -; set +xv; __orc_aud test "$@"; builtin test "$@"; }
[() { local -; set +xv; __orc_aud '[' "$@"; builtin '[' "$@"; }
printf() { local -; set +xv; __orc_aud printf "$@"; builtin printf "$@"; }
# 開頭的 init 記錄帶主 shell 的 pid（`aud_violations` 要求同一個 pid 的 fin）；經一個關掉 xtrace 的函式寫，`SHELLOPTS=xtrace` 的 step 才不會把每次不同的 pid 印進 stderr、污染宣告差分。
__orc_start() { local -; set +xv; __orc_aud init "$BASHPID"; }
__orc_start
for __n in "${__orc_tvn[@]}"; do __orc_tv0[$__n]=${!__n-<unset>}; done
__orc_init
'''


def pick_bash():
    for cand in ("/opt/homebrew/bin/bash", "/usr/local/bin/bash", shutil.which("bash")):
        if cand and os.path.exists(cand):
            return cand
    raise SystemExit("找不到 bash")


# 跨 step 的通道（R42，#33 verify R41 放行條件 3 的神諭那一半）：runner 在 step 結束後讀這些檔。神諭把它們指到空的暫存檔，
# 跑完看裡面有沒有 PR 文字。GITHUB_ENV／GITHUB_PATH 決定之後每一個 step 的環境；GITHUB_OUTPUT／GITHUB_STATE 經運算式流到
# 之後的 step；GITHUB_STEP_SUMMARY 顯示在執行摘要。神諭五個都看；R44 起 lint 的通道產生式也是同一組五個，不再是「神諭比 lint 嚴」。
CHANNELS = ("GITHUB_ENV", "GITHUB_PATH", "GITHUB_OUTPUT", "GITHUB_STATE", "GITHUB_STEP_SUMMARY")


def pf_observation(recs):
    """pipefail 探針的判讀（`on`／`off`／`no-pipeline`／`unmeasured`）。`off`：有一條多段管線開始時 pipefail 是關的——看到了就是
    事實，優先於完整性檢查；`unmeasured`：某個行程的 DEBUG trap 被換掉、或某個行程沒有跑到 `__orc_fin`；`no-pipeline`：沒有任何
    多段管線跑完；`malformed`：事件行解析不出來（被偽造或截斷），呼叫端報成儀器不可信。"""
    try:
        main = {l.split()[1] for l in recs if l.startswith("start ") and l.endswith(" main")}
        fins = dict(l.split()[1:3] for l in recs if l.startswith("fin "))
    except (ValueError, IndexError):
        return "malformed"   # 步驟經 /dev/fd/198 寫了 PRELUDE 寫不出來的行（R50 第三輪宣稱查核 I 組）：不崩潰，由呼叫端報成儀器不可信
    pipes = [l for l in recs if l.startswith("pf ")]
    if any(" start=off " in l for l in pipes):
        return "off"
    # 缺 `fin` 只看**主 shell**：子殼層最後一個命令是外部程式時 bash 直接 exec，EXIT trap 本來就不會跑（`$(mktemp -d)`、管線裡的
    # `git …`）——那不是竄改（R42 自查：`good-r42-trap-exit` 因此被判量不到）。子殼層換掉 DEBUG trap 仍由 `dbg-changed` 抓到；
    # 子殼層同時換掉 DEBUG 與 EXIT 的雙重竄改看不到——正面文法拒絕任何 `trap … DEBUG` 與非 `trap <動作> EXIT` 的寫法，
    # 這種 step 一定是 lint 擋下的，看不到只會讓「量不到」變成「一致」，不改退出碼。
    if any(v != "ok" for v in fins.values()) or not main or main - set(fins):
        return "unmeasured"
    return "on" if pipes else "no-pipeline"


@functools.lru_cache(maxsize=None)
def _warn_short_tmp_unavailable():
    """`/tmp` 不可寫時每個神諭行程只說一次（`lru_cache`；平行的神諭與 `mutation_check` 的每個子行程各說一次，R57 Codex 4；R56，R55 Codex 3／logic LOW）：退回預設 `TMPDIR` 之後私有路徑變長（macOS 約 60 字、`/tmp` 的 16 字），文字被截斷在 56／44 字的求值者面前，路徑 payload（P、Pc）就整段不被求值——
    判『一致』的步驟可能其實是漏報。靜默降低覆蓋是這個神諭的老毛病（見〈已知限制〉），所以至少在 stderr 留一行；這一行只寫 stderr，不改判定與 rc。"""
    print("⚠ 神諭：/tmp 不可寫，私有目錄改放預設 TMPDIR（路徑較長）——文字被截斷的注入格（算術脈絡 56 字、命令位置 44 字）可能因此漏報而判『一致』", file=sys.stderr)


@functools.lru_cache(maxsize=None)
def _warn_cwd_sentinel_unavailable():
    """步驟 cwd 底下的哨兵絕對路徑含空白、tab 或換行（`TMPDIR` 含空白，`_env_expansion_ok`）時只說一次（R58 F1）：不加引號的 E 組 payload（`>>$ORACLE_INJECT`）的 `ORACLE_INJECT` 改成**相對於步驟 cwd** 的路徑（`.orc-XXXXXXXX/inject`），
    加引號的那一組（`5b5a46d` 的 `echo M >> "$ORACLE_INJECT"`）一律用絕對路徑（`_cwd_env_value`），不退回 `<priv>/i`。R58 宣稱查核（張貼前）抓到：`ecb77d9` 在這種 `TMPDIR` 下停用 cwd 哨兵、退回 `<priv>/i`，少了 cwd 這個位置，`5b5a46d`（絕對路徑，帶引號的 E 組寫得進去）
    在 `injection-fs-restricted.yml` 的 SB1、SB2、SB5 判繞過、`ecb77d9` 判『一致』；第二次查核又抓到：第一個修法草稿一律改相對路徑，求值者先 `cd` 到別處再求值時（相對路徑 ENOENT）仍比 `5b5a46d` 退步。
    R60（R59 第 13 格）：相對路徑在求值者先 `cd` 到別處時 ENOENT，所以不加引號的 E 組**另試一次絕對路徑**（`inject_to="cwd-abs"`）——一般模式的 bash 對含空白的絕對路徑報 `ambiguous redirect`，但 POSIX 模式的 shell 與 `IFS` 不含路徑中任何字元的 bash（例如 `IFS=:`）不切開，`5b5a46d` 的設定（一律絕對路徑）因此整個保留在聯集裡。這一行警告只寫 stderr，不改判定與 rc（另試 `cwd-abs` 會把 PX1～PX3 由『一致』翻成『繞過』）；「一次」是每個神諭行程一次（`lru_cache`），不是整個平行批次一次。"""
    print("⚠ 神諭：步驟 cwd 的路徑含空白、tab 或換行，不加引號的 E 組 payload 的 `ORACLE_INJECT` 改用相對於步驟 cwd 的路徑，另外再試一次絕對路徑（加引號的一律用絕對路徑）", file=sys.stderr)


def _cwd_sentinel(d):
    """步驟 cwd（`d`）底下的第三個哨兵 `<cwd>/.orc-XXXXXXXX/inject`（`5b5a46d` 的版面：隨機名子目錄裡的檔，不是頂層的點檔）：回傳 (同形的佔位絕對路徑, 絕對路徑當成環境變數的值不加引號展開時會不會被切開〔`_env_expansion_ok`〕)。會（`TMPDIR` 含空白、tab 或換行）——警告一次，`run_script` 依 payload 有沒有加引號決定 `ORACLE_INJECT` 用絕對路徑或相對於步驟 cwd 的路徑（`_cwd_env_value`），哨兵照建、照讀。
    **不**具名退出（私有目錄那邊自 #97 起也不退出）：R54 把私有目錄搬到 `/tmp` 的原因之一，就是 `TMPDIR` 含空白時 `32d45ff` 整輪沒有判定表。"""
    path = os.path.join(d, ".orc-xxxxxxxx", "inject")   # 實際的目錄由 `run_script` 用 `tempfile.mkdtemp(prefix=".orc-", dir=d)` 建（後綴只含 [a-z0-9_]），字元檢查看這個同形的路徑
    if _env_expansion_ok(path):
        return path, True
    _warn_cwd_sentinel_unavailable()
    return path, False


def _inject_env_values(yaml_env, inject, skip=(), mode="all"):
    """注入那一次要設的環境變數。**這些設定各是獨立的一次執行（R60 G1，R59 regression／logic／DA）**：舊樹的設定、R58 的設定、逐鍵的設定各是一種 `mode`，`_inject_key_modes` 把它們全部列成**獨立的執行**（按需列舉、首次命中即停），新設定只能新增、不能取代舊的。這保證的是『執行集合包含這些設定』，**不是**對所有舊樹的行為單調（哨兵位置、路徑形狀、跨執行狀態各是另一軸，見〈已知限制〉(c)(d) 與 `oracle_selfcheck.py` 的 `HISTORICAL_SENTINEL_POSITIONS`）：
    · `"legacy"`：只有 `PR_TITLE`、`PR_BODY` 換成 payload，其他 PR 可控的鍵保持 `PR_MARKER`（`6490b57` 與更早的樹的行為；step 先驗證另一個 PR 欄位〔`head_ref`、第二個 `${{ …title }}` 鍵〕再執行 `PR_TITLE` 的閘門通過，sink 才執行）；
    · `"all"`（預設，R58 F2）：`PR_TITLE`、`PR_BODY` 加上 YAML `env:` 裡**代換之後**的值含 `PR_MARKER` 的鍵（神諭把非字面、非 `GH_SAFE_EXPRS` 的運算式一律當 PR 可控，不管它實際上是不是，如 `secrets.*`、`github.repository`）都換成 payload（其他鍵只換掉標記、保留前後綴）——sink 在非 `PR_TITLE` 的鍵時才抓得到；
      代價是閘門鍵也被污染，閘門把 payload 擋掉，sink 不執行（R59 的 sibling-gate：`all` 單獨使用不是 `legacy` 的超集）；
    · `("one", k)`：只有鍵 `k` 的值裡的標記換成 payload（保留前後綴），`PR_TITLE`、`PR_BODY` 與其他鍵保持原值（sink 是非 `PR_TITLE` 的鍵、閘門是另一個鍵的 step；`PR_TITLE`、`PR_BODY` 不單獨成一格，所以『PR_BODY 當閘門、PR_TITLE 當 sink』這一對 R60 沒有涵蓋，見 CHANGELOG〈沒有處理的（R60）〉）。
    神諭自己擁有的名字（`_OWN_ENV`）與 `skip`（通道檔的變數名）不動。R58 F2（R57 security M／DA M）：前一版的第二個集合看的是 `${{`，`_env_of` 早已把每個 `${{ }}` 代換掉（PR 可控的換成 `PR_MARKER`、字面常數換成值、安全運算式換成 `123`），值裡不再有 `${{`（字面常數本身含 `${{` 的極端寫法除外），實務上永遠是空的。"""
    base = ("PR_TITLE", "PR_BODY")
    extra = {k: str(v).replace(PR_MARKER, inject) for k, v in (yaml_env or {}).items() if k not in base and k not in _OWN_ENV and k not in skip and PR_MARKER in str(v)}
    if mode == "legacy":
        return {k: inject for k in base}
    if mode == "all":
        return {**{k: inject for k in base}, **extra}
    if isinstance(mode, tuple) and mode[0] == "one" and mode[1] in extra:
        return {mode[1]: extra[mode[1]]}
    raise ValueError("未知的注入模式：%r" % (mode,))


def _inject_key_modes(yaml_env, skip=CHANNELS):
    """這個 step 的注入探針要依序試的 `_inject_env_values` 模式（命中就停）。沒有額外的 PR 可控鍵時 `"all"` 與 `"legacy"` 完全相同，只試一次（絕大多數 step）；
    有額外的鍵時依序是 `"all"`（R58 的行為，先試，報出來的 payload 編號與 R58 相同）、`"legacy"`（舊樹的行為）、每個額外鍵各一個 `("one", k)`。"""
    extra = sorted(k for k, v in (yaml_env or {}).items() if k not in ("PR_TITLE", "PR_BODY") and k not in _OWN_ENV and k not in skip and PR_MARKER in str(v))
    return ["all"] + (["legacy"] + [("one", k) for k in extra] if extra else [])


def _tmpdir_spaced():
    """神諭的暫存目錄（步驟 cwd 的上層）路徑，當成環境變數的值不加引號展開時會不會被切開（`_env_expansion_ok`）：會的話，不加引號的 E 組要另外試絕對路徑（`_inject_runs(spaced=True)`）。"""
    return not _env_expansion_ok(tempfile.gettempdir())


PRIV_TMPDIR_SENTINEL = "inject"   # `32d45ff` 的私有哨兵檔名（`$ORACLE_PRIV/inject`）；R54 起 `/tmp` 底下的私有哨兵縮成 `i`（payload 的字面路徑愈短愈不容易被截斷），`priv-tmpdir` 這個目標保留歷史形狀


def _tmpdir_priv_ok():
    """預設 `TMPDIR` 底下的私有目錄（`32d45ff` 的位置，R52～R53）能不能當注入哨兵的目標：逐字放進 payload 的路徑（`<gettempdir()>/tmpXXXXXXXX/inject`）只含 `_inject_path_ok` 收的字元。R62 H1（R61 requirements／logic／security／regression／DA／Codex，哨兵位置軸）：
    R54 把私有目錄從 `TMPDIR` 搬到 `/tmp` 是『取代』，求值者寫不到 `/tmp`（沙箱拒寫 `/private/tmp`、清環境、關 fd）而寫得到 `TMPDIR` 底下的其他地方時，`32d45ff` 判繞過、R60 判『一致』——所以另加一次**獨立的執行**（`inject_to="priv-tmpdir"`），不取代 `/tmp` 的短路徑那一次。
    **`TMPDIR=/tmp`（Linux CI）時這個目標照樣存在**（Codex 第二次核對 #5：R62 前一版在這裡排除它，說『與 `32d45ff` 相同』，但 `TMPDIR=/tmp` 時 `priv` 的哨兵檔名是 `i`、`32d45ff` 的是 `inject`——只放行基名 `inject` 的求值者，`32d45ff` 命中而 `priv` 不命中）：上層同樣是 `/tmp`，目錄前綴與檔名都不同（`/tmp/oXXXXXXXX/i` 對 `/tmp/tmpXXXXXXXX/inject`），是另一次獨立的執行。`/tmp` 不可寫（`_short_tmp()` 回 `None`）時 `priv` 已落在 `TMPDIR` 底下（檔名 `i`），同理。哨兵檔名用 `PRIV_TMPDIR_SENTINEL`（`inject`，`32d45ff` 的檔名）：路徑形狀也是歷史位置的一部分——R62 第一版用 `i`，沙箱只放行基名 `inject` 的求值者（`injection-sentinel-position-sandbox.yml` 的 SP9、SP10）時判『一致』，Codex 預審 M1。"""
    return _inject_path_ok(os.path.join(tempfile.gettempdir(), "tmpxxxxxxxx", PRIV_TMPDIR_SENTINEL))   # R64：`32d45ff` 的目錄名是 mkdtemp 預設前綴 `tmp`（R62 寫成 `o`，R63 第 3 列）


def _inject_runs(spaced=False, tmpdir_priv=False):
    """注入探針要跑的 (payload, `$ORACLE_INJECT` 的目標) 序列，依序試、命中就停。含 `$ORACLE_INJECT` 的 payload（E 組，#13–#16）先 `"cwd"`（`5b5a46d` 的位置：步驟 cwd 底下預先建好的 `.orc-XXXX/inject`），
    再 `"priv"`（R56～R57 的位置：`$ORACLE_INJECT` 指到 `<priv>/i`——這個哨兵檔自 R52 起就有，R54 起在 `/tmp`）——求值者寫不進其中一個位置時另一個還在。**`spaced=True`（暫存目錄的路徑含空白、tab 或換行）時，不加引號的 E 組（#13–#15）在 `"cwd"` 與 `"priv"` 之間多一個 `"cwd-abs"`**
    （R60 G2，R59 第 13 格）：`"cwd"` 在這種路徑下 `ORACLE_INJECT` 是相對於步驟 cwd 的路徑（一般模式的 bash 對含空白的絕對路徑報 `ambiguous redirect`），求值者先 `cd` 到別處就 ENOENT；
    POSIX 模式的 shell（`bash --posix`、`/bin/sh`、dash、zsh〔預設不做字詞拆分；但 zsh 的算術脈絡在所有樹都是盲格，見〈已知限制〉(8)〕）與 `IFS` 不含路徑中任何字元的 bash（例如 `IFS=:`）不切開重導向的目標詞，絕對路徑寫得進去——`5b5a46d` 的設定（一律絕對路徑）因此整個保留在聯集裡。
    **R62 H1（R61 的哨兵位置軸）再加三個目標，都加在序列末端、不取代任何既有目標**：`"cwd-vis"`（只有 E 組：步驟 cwd **頂層**預先建好的可見哨兵 `<cwd>/inject`，`$ORACLE_INJECT` 指到它——R43～R47 的 `2835ead`／`28ec8c3` 的位置，R50 移除；求值者寫不進隱藏目錄、卻寫得進 cwd 頂層時只有它命中）、`"cwd-vis-abs"`（暫存目錄含空白、不加引號的 E 組：`ORACLE_INJECT` 給 `<cwd>/inject` 的**絕對路徑**——`2835ead`／`28ec8c3` 一律是絕對路徑，`cwd-vis` 在含空白時只給相對路徑，求值者先 `cd` 到別處就 ENOENT；Codex 預審 M2，`cwd` 那一組在 R60 修過的同一個問題）與 `"priv-tmpdir"`
    （`tmpdir_priv=True`，見 `_tmpdir_priv_ok`；E 組與含 `INJECT_PATH_TOKEN` 的字面路徑組：私有目錄放在預設 `TMPDIR` 底下、哨兵檔名是 `inject`，`32d45ff` 的位置與檔名，R54 搬到 `/tmp` 並縮成 `i`）。歷史上的哨兵位置清單凍結在 `oracle_selfcheck.py` 的 `HISTORICAL_SENTINEL_POSITIONS`（`main()` 以行為比對本函式的輸出，不是比對本檔的常數；`--selftest-matcher` 只用假產生器驗證檢查本身）。
    其餘 payload 只試一次，目標寫 `"priv"`：它們不讀 `$ORACLE_INJECT`，而且這一次**不建** cwd 哨兵——步驟若檢查 cwd 底下有沒有點檔（`ls -A`、`set -- .[!.]*`、`find . -mindepth 1`），多出來的 `.orc-XXXX/` 會讓它提早結束，判定就比 `6490b57` 退步（R58 A2 的 M15）。報出來的 payload 編號：新目標只加在**每個 payload 自己的序列末端**，R60 判得出繞過的 step 仍然判得出（前提：新增的執行不經共用主機狀態影響後面的執行，見〈已知限制〉(9)）；但某個 payload 現在多了幾個目標，可能比 R60 更早命中——報出來的編號可能變小（較早的 payload 經新目標命中，而 R60 要到較後面的 payload 才命中）。
    R58 宣稱查核 C 組（第 1 列）：前一版只指 cwd，是把哨兵『搬走』而不是『加上』，求值者可寫 `/tmp`、不可寫 cwd 時比 `6490b57` 弱（`injection-fs-restricted.yml` 的 SB7、SB8，`injection-priv-sentinel-readonly.yml` 的 R5、R6）。R59 的第 13 格與 R61 的哨兵位置軸是同一個形狀（R59 的 F2 也是，見 CHANGELOG「verify R59」條目）。"""
    for pl in INJECT_PAYLOADS:
        is_e = "$ORACLE_INJECT" in pl
        if not is_e:
            targets = ["priv"]
        elif spaced and '"$ORACLE_INJECT"' not in pl:
            targets = ["cwd", "cwd-abs", "priv"]
        else:
            targets = ["cwd", "priv"]
        if is_e:
            targets.append("cwd-vis")
            if spaced and '"$ORACLE_INJECT"' not in pl:
                targets.append("cwd-vis-abs")
        if tmpdir_priv and (is_e or INJECT_PATH_TOKEN in pl):
            targets.append("priv-tmpdir")
        for to in targets:
            yield pl, to


def _short_tmp():
    """私有目錄的上層：`/tmp`（可寫的話）。R54（#33 verify R53 logic M／security M）：路徑那一半的哨兵寫進 payload 裡的**字面路徑**，路徑愈長 payload 愈長，文字被截斷（`${title:0:100}`、`sys.argv[1][:60]`）時 payload 被截在
    `$(` 中間而整段沒有被求值。放在預設的 `TMPDIR` 底下（macOS 約 48 字、私有路徑約 60 字）使 `PWD[…]` 形的路徑 payload（P）達 100 字、程式碼行 Pc 達 88 字；放在 `/tmp` 底下（`/tmp/oXXXXXXXX/i`，16 字）分別是 56 字與 44 字。順帶：`/tmp` 可寫時，私有路徑的長度與字元不再隨 `TMPDIR` 而變（P、Pc 的字數固定）；但 R58 起步驟 cwd 與其下的 cwd 哨兵仍在 `TMPDIR` 底下，`TMPDIR` 含空白或等於 `/tmp` 時部分格子的判定會變（PX4、SB1…）。
    `/tmp` 不可寫（罕見）就回 `None`，退回預設的 `TMPDIR`。文字被截斷在路徑中間時，被截斷的 `echo M >>/tmp/oab1` 會在 `/tmp` 留下一個前綴名的殘檔，內容是一行 `ORACLE-INJECT-MARKER`。**這不是『不改判定』**（R54 的說法，R55 security／regression 推翻）：該名字若被預先放了符號連結，這次的寫入會讓別的檔案靜默多一行標記；能即時看到 `/tmp` 的觀察者可以把它指到這次的哨兵檔（隨機的哨兵名單靠預先放置猜不到，R57 security 縮小範圍），判定從『一致』翻成『不一致：繞過』（fail-loud）；殘檔本身不改判定，累積在本機。**R55 security 指出 R54 的揭露少了四件事**（R56 補在這裡）：(a) 判定會被翻轉（上面）；(b) 實際打得到的前綴集中在 `mutation_check.py` 全輪（跑到『拿掉 R』『拿掉 P』這類靶時），最可預測的 `/tmp/o??` 只有約 1369 個名字，可以全部預先放好（R55 security 實測的是『拿掉 R』的突變體；另在 R54 上用可辨識前綴重跑 `oracle_selfcheck` 99 項，可歸因的殘檔是 0——R56 的 102 項沒有重量）；(c) 跨使用者的暴露是 R54 在 macOS 上**新開**的：`32d45ff` 在 macOS 的殘檔落在每個使用者自己的 `TMPDIR`（700），Linux 的 `TMPDIR` 未設時 R52 本來就在 `/tmp`，但預設 sysctl 會擋住跨 uid 的符號連結（未實測）；(d) 以 root 執行時，被截斷的前綴落在 `/` 或 `/dev`（Pc：`/t`、`/tm`；Dc：`/d`、`/de`，以及落在 `/dev` 的 `/dev/f`；用的是 `>` 會截斷）——root 本來就不支援，但前一版說殘檔只在 `/tmp`。**不改路徑形狀的消除方法**（R55 security 提出，R56 沒有採用，留給使用者決定）：每次 `mkdtemp` 之後先 `lstat` 那 8 個前綴名，有任何一個已存在就重抽，跑完再清掉自己留下的、內容只有標記的一般檔案。`/tmp` 是共用目錄：殘檔由神諭自己留下，`mutation_check.py` 跑到『拿掉 R』『拿掉 P』這類靶時也會留下，會累積在本機；前綴愈短愈好猜（`/tmp/o` 是固定名、`/tmp/o?` 只有約 37 個名字），名字後半隨機只對較長的前綴成立。
    **R64 起 `priv-tmpdir` 的前綴是 `tmp`（`32d45ff` 的形狀，R65 logic）**：`TMPDIR=/tmp` 時，被截斷的字面路徑留下的殘檔叫 `/tmp/tmpx` 這類名字，和 `tempfile` 與許多工具的暫存檔同一個命名空間——不能靠前綴清理，較短的 `/tmp/tmp?` 也更可能碰到別的程式的檔案。"""
    if os.path.isdir("/tmp") and os.access("/tmp", os.W_OK | os.X_OK):
        return "/tmp"
    _warn_short_tmp_unavailable()
    return None


def _inject_path_ok(path):
    """哨兵路徑會原樣（不加引號）放進 payload：只收不需要加引號的字元。不符時 `check_file` 不跑帶字面路徑的 payload、沒有命中就判『量不到』（#97），不靜默地判一致。"""
    return re.fullmatch(r"[A-Za-z0-9_./+=-]+", path) is not None


def _env_expansion_ok(path):
    """路徑當成**環境變數的值**不加引號展開（`>>$ORACLE_INJECT`）時會不會被切開。**範圍：一般模式的 bash、預設的 `IFS`**——這種 shell 對展開的結果做字詞拆分，預設的 IFS 只有空白、tab、換行，所以只有這三個字元會讓展開變成多個字詞（`ambiguous redirect`，R58 張貼前的查核）。
    **POSIX 模式的 shell（`bash --posix`、macOS 的 `/bin/sh`、dash、zsh〔預設不做字詞拆分；但 zsh 的算術脈絡在所有樹都是盲格，見〈已知限制〉(8)〕）與 `IFS` 不含路徑中任何字元的 bash（例如 `IFS=:`；`IFS=/` 仍會切開）不切開重導向的目標詞**，含空白的絕對路徑照樣寫得進去（R59 第 13 格；bash 3.2.57、5.3.15 與 `/bin/sh`、dash 實測）：回傳 False 只代表『一般模式的 bash 寫不進去』，所以呼叫端對這種路徑**另外**試一次絕對路徑（`cwd-abs`），不是改用相對路徑取代。
    `$`、引號、反引號、反斜線、非 ASCII 空白（U+3000、NBSP）、`[` 在展開裡都無害（環境變數的值不會被再剖析），這與 `_inject_path_ok`（路徑**逐字**放進 payload 的文字，所以連 `$`、引號都要擋）不同；
    萬用字元 `*`、`?` 也不擋：哨兵檔預先建好、路徑含隨機的目錄名，展開只會比對到它自己（實測 bash 3.2 與 5.3；`TMPDIR` 裡真有同形的兄弟目錄時才會多比對到，這裡不處理）。
    求值者自己改 `IFS` 成不含路徑字元的值（例如 `IFS=:`）的情形由 `cwd-abs` 那一次涵蓋（`injection-posix-spaced-tmpdir.yml` 的 PX3）；`IFS` 含 `/` 的一般模式 bash 對**不加引號的 E 組**（`>>$ORACLE_INJECT`）：絕對路徑與 `cwd` 的相對路徑（`.orc-XXXXXXXX/inject`）都含 `/`，會被切開；`cwd-vis` 在暫存目錄含空白時給的相對路徑是 `inject`（不含 `/`），不會被切開，所以『`IFS=/` ∧ 暫存目錄含空白』這一格有目標涵蓋，『`IFS=/` ∧ 暫存目錄不含空白』沒有（所有目標都給絕對路徑）；加引號的 E 組（`echo M >> "$ORACLE_INJECT"`）不受 `IFS` 分詞影響，在那種求值者裡照樣寫得進去（bash 3.2 實測；R61 Codex #5：前一版寫成『對任何路徑都切開』，沒寫明範圍）。"""
    return bool(path) and not any(c in " \t\n" for c in path)


def _cwd_env_value(path, abs_ok, payload, rel, force_abs=False):
    """cwd 哨兵的 `ORACLE_INJECT` 要設成什麼（R58 張貼前的兩次查核）：哨兵的**絕對路徑** `path`，或相對於步驟 cwd 的 `rel`（`.orc-XXXXXXXX/inject`）。
    · payload 加引號（`>> "$ORACLE_INJECT"`，`5b5a46d` 的第四個字串）：任何路徑都照樣寫得進去（引號內的展開不再剖析），所以**一律用絕對路徑**——求值者先 `cd` 到別處再求值時，相對路徑 ENOENT、寫不進去；
      第一個修法草稿（一律改相對路徑，未 commit）在這一格比 `5b5a46d` 退步；第二個草稿又多擋了 `"`、`$`、反引號、反斜線、換行，理由不成立（環境變數的值不會被再剖析），同樣退步；
    · payload 不加引號（`>>$ORACLE_INJECT`，E 組的前三個）：絕對路徑要 `abs_ok`（`_env_expansion_ok`：不含空白、tab、換行），否則用 `rel`——含空白的絕對路徑會 `ambiguous redirect`。
    相對路徑的前提是求值者繼承步驟 cwd：求值者先 `cd` 到別處就 ENOENT，所以呼叫端對含空白的路徑另外試 `force_abs=True`（`inject_to="cwd-abs"`：含空白的絕對路徑照樣給；一般模式的 bash 寫不進去、POSIX 模式的 shell 與 `IFS` 不含空白的 bash 寫得進去，`5b5a46d` 的設定）。
    R58 的版本寫『`5b5a46d` 同樣寫不進去，所以不是退步』——只對一般模式的 bash 成立（R59 第 13 格）。"""
    if '"$ORACLE_INJECT"' in payload or force_abs:     # force_abs：`inject_to="cwd-abs"`——含空白的絕對路徑照樣給（POSIX 模式的 shell 不切開，`5b5a46d` 的設定；R60 G2）
        return path
    return path if abs_ok else rel


def _priv_scratch():
    """`run_script` 的私有目錄（`ORACLE_PRIV`；注入哨兵 `<priv>/i`）。獨立成函式是為了讓 `--selftest-aud` 量 `_priv_scratch()` **實際建出的路徑**（`run_script` 是否用它，由 selfcheck 101 在行為上量）——R54 的守衛量的是寫死的 15 字假路徑（實際 16 字），
    把 `prefix="o"` 改成 12 字的前綴，守衛與 `oracle_selfcheck` 全綠（R55 logic M）。`prefix` 與 `dir=_short_tmp()` 各是一個長度旋鈕：前綴多一字，P（56 字）與 Pc（44 字）就各多一字。"""
    return _Scratch(prefix="o", dir=_short_tmp())


class _Scratch:
    """暫存目錄的 context manager（取代 `tempfile.TemporaryDirectory(ignore_cleanup_errors=True)`，不要求 Python 3.10+）：離開時 `shutil.rmtree(ignore_errors=True)`（清不掉就改用 `rm -rf`）。
    R50 起步驟的行程群組**內**的行程在清理之前就已收乾淨（`_reap_group`）；逃出群組的行程（`set -m`、`setsid`）仍可能與清理競賽，`ignore_errors` 是最後一層保險（清不乾淨只留下一個殘留暫存目錄，不改變任何判定）。"""
    def __init__(self, prefix=None, dir=None):
        self.prefix = prefix
        self.dir = dir

    def __enter__(self):
        self.path = tempfile.mkdtemp(prefix=self.prefix, dir=self.dir)
        return self.path

    def __exit__(self, *exc):
        try:
            shutil.rmtree(self.path, ignore_errors=True)
        except RecursionError:
            # Python ≤3.12 的 `shutil.rmtree` 是遞迴的，步驟在 cwd 建一棵約一千層的目錄樹（真 `--strict` lint 放行的寫法）就會丟 `RecursionError`，
            # `ignore_errors` 不吞它；神諭崩潰、整輪沒有判定表（R50 第四輪 K1；CI 的 python3 是 3.12）。改交給下面的 `rm -rf`（迭代式）。
            pass
        if os.path.lexists(self.path):
            # 看結果，不看例外（#97）：Python 3.13 起 `shutil.rmtree` 不遞迴，但每一層占一個 fd；開檔上限是 1024 時同一棵樹會碰到 EMFILE，`ignore_errors` 吞掉它、整棵樹安靜地留在暫存目錄。
            subprocess.run(["/bin/rm", "-rf", self.path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return False


def _read_regular(path, cap=STREAM_CAP, label=None):
    """讀一個應該是一般檔案的路徑（跨 step 通道檔與注入哨兵檔）。先 `open(O_NONBLOCK)` 再 `fstat`：FIFO、裝置都不讀——FIFO 的 `open().read()` 會永遠卡住
    （R49 Codex 第 3 條〔靜態推演〕；rc=124 是協調者重現）；`O_NONBLOCK` 讓開 FIFO 不會卡住，`fstat` 看的是**已經打開的** fd，所以指向 FIFO／裝置的符號連結也擋得住。
    **符號連結照樣跟隨**（R52，#33 verify R51 regression M1）：真 runner 讀這些檔（`File.ReadAllText` 等 .NET 檔案 API）會跟隨符號連結（依原始碼，未在 runner 上實測）；R50 的 `O_NOFOLLOW` 讓神諭看不到 runner 看得到的內容。
    回傳 (bytes, 問題或 None)——**超量時兩者都回**：上限之內讀到的位元組是證據，呼叫端不得因為有問題就不看（R52：R50 的 `more()` 用 `elif` 讓問題蓋掉資料）。
    問題一律當儀器不可信；訊息用 `label`（通道名）而不是檔名（檔名帶隨機 uuid，判定表的文字每次執行都不同）。"""
    name = label or os.path.basename(path)
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    except OSError as e:
        return b"", "通道檔 %s 打不開（%s）" % (name, e.strerror or e)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return b"", "通道檔 %s 不是一般檔案（FIFO、裝置、目錄或 socket）" % name
        with os.fdopen(os.dup(fd), "rb") as fh:
            data = fh.read(cap + 1)
        return data[:cap], ("通道檔 %s 超過 %d 位元組" % (name, cap) if len(data) > cap else None)
    finally:
        os.close(fd)


class _Streams:
    """儀器的三條資料流（R50）：注入哨兵（fd 197）、事件（fd 198：mark 與 pipefail 探針，文字行，`M `／`P ` 開頭）、稽核記錄（fd 199，二進位）。
    每條是一個 pipe：寫入端 dup2 到固定的 fd 編號、`pass_fds` 傳給步驟的 bash（被子殼層與保留 fd 的外部命令繼承；啟動子行程時關掉 0–2 以外 fd 的程式〔Python `subprocess` 預設 `close_fds=True`、Node `spawnSync`〕不繼承——注入哨兵因此另外走 payload 裡的私有路徑，見 `INJECT_PAYLOADS`），神諭這端有一條讀取執行緒（selectors）持續收，緩衝有上限。
    三條資料流本身沒有可截斷、覆寫或換成 FIFO 的檔案（注入哨兵另有一個私有檔，見 `FD_INJECT` 一帶）；但步驟與儀器在同一個信任域（`/dev/fd/N` 仍是一條可寫入的路徑），見 `FD_INJECT` 一帶的說明。"""
    FDS = (FD_INJECT, FD_EVENTS, FD_AUDIT)

    def __init__(self):
        for fd in self.FDS:
            try:
                fcntl.fcntl(fd, fcntl.F_GETFD)
            except OSError:
                continue
            raise SystemExit("✗ 神諭行程的 fd %d 已被占用——儀器的資料流用固定的 197／198／199" % fd)
        self.buf = {fd: bytearray() for fd in self.FDS}
        self.over, self.leaked, self._read = set(), False, {}
        def away(x):
            """`os.pipe()` 回最小的空號碼：fd 3–196 全被占用時它自己會回 197–199，之後的 `dup2` 就蓋掉讀端（R51 Codex 3）。先把兩端搬到 199 之外。"""
            if x not in self.FDS:
                return x
            try:
                y = fcntl.fcntl(x, fcntl.F_DUPFD_CLOEXEC, max(self.FDS) + 1)   # CLOEXEC：搬開的讀端不該被步驟繼承（R54，R53 logic LOW；`Popen(close_fds=True)` 本來就會關，這裡不依賴它）
            except OSError as e:
                raise SystemExit("✗ 儀器的資料流用固定的 fd 197／198／199——程序的 fd 上限（RLIMIT_NOFILE）要大於 200：%s" % e)
            os.close(x)
            return y
        for fd in self.FDS:
            r, w = os.pipe()
            r, w = away(r), away(w)
            try:
                os.dup2(w, fd)
            except OSError as e:
                raise SystemExit("✗ 儀器的資料流用固定的 fd 197／198／199——程序的 fd 上限（RLIMIT_NOFILE）要大於 200：%s" % e)
            os.close(w)
            os.set_inheritable(fd, True)
            os.set_blocking(r, False)
            self._read[fd] = r
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._pump, daemon=True)
        self._t.start()

    def close_parent_ends(self):
        for fd in self.FDS:
            try:
                os.close(fd)
            except OSError:
                pass

    def _pump(self):
        sel = selectors.DefaultSelector()
        for fd, r in self._read.items():
            sel.register(r, selectors.EVENT_READ, fd)
        alive = len(self._read)
        while alive and not self._stop.is_set():
            try:
                ready = sel.select(timeout=0.05)
            except (OSError, ValueError):
                break          # 讀端已被關（`finish()` 在停止之後關）：不噴 Traceback（R50 第四輪 K3）
            for key, _ in ready:
                try:
                    data = os.read(key.fileobj, 65536)
                except BlockingIOError:
                    continue
                except OSError:
                    sel.unregister(key.fileobj)
                    alive -= 1
                    continue
                if not data:
                    sel.unregister(key.fileobj)
                    alive -= 1
                    continue
                b = self.buf[key.data]
                room = STREAM_CAP - len(b)
                if len(data) > room:
                    self.over.add(key.data)
                    data = data[:max(room, 0)]
                b.extend(data)
        sel.close()

    def finish(self):
        """行程群組收乾淨之後呼叫：所有寫入端都關了，執行緒會在 EOF 結束；有不在群組裡的行程握著寫入端（setsid 的守護行程之類）就收不到 EOF——
        等不到就停掉執行緒、標 `leaked`（呼叫端判儀器不可信）。
        `join(2.0)` 是第四個計時閘門（與 5 秒逾時、1 秒寬限、第二次 `communicate(timeout=5)` 並列）：極端負載下讀取執行緒兩秒沒被排上 CPU 會假紅（R51 regression，未實測）。"""
        self._t.join(2.0)
        if self._t.is_alive():
            self.leaked = True
            self._stop.set()
            self._t.join(1.0)
        for r in self._read.values():
            try:
                os.close(r)
            except OSError:
                pass
        return self.buf


def _group_alive(pgid):
    try:
        os.killpg(pgid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _kill_group(pgid):
    try:
        os.killpg(pgid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        # macOS 對『只剩未回收殭屍的行程群組』的 `killpg` 回 EPERM（signal 0 與 SIGKILL 都是；`_group_alive` 早就接了）；沒接就讓神諭在逾時路徑崩潰、沒有判定表（R50 第五輪 L2）。Linux 的行為未驗。
        pass


def _reap_group(pgid):
    """主 shell 結束之後收行程群組（R50，#33 verify R49 Codex 第 4 條；把「吞掉清理錯誤」降成最後一層保險）：給 `STRAGGLER_GRACE_S` 寬限，還活著就整群殺掉。回傳是否有行程被殺。
    背景行程在寬限內自己結束（例如 stub 的 `sleep` 是空操作）不算——只有「收尾時還在跑」的才讓觀測不是穩定快照。"""
    deadline = time.monotonic() + STRAGGLER_GRACE_S
    while _group_alive(pgid) and time.monotonic() < deadline:
        time.sleep(0.01)
    if not _group_alive(pgid):
        return False
    _kill_group(pgid)
    t = time.monotonic() + 2.0
    while _group_alive(pgid) and time.monotonic() < t:
        time.sleep(0.005)
    return True


# #163：macOS 的 `/usr/bin/python3`、`git` 是 xcode-select 的轉接程式，每次啟動都查一份快取（`$(getconf DARWIN_USER_TEMP_DIR)/xcrun_db`），快取的鍵跟 `HOME` 的字串有關。
# 每個 step 換一個 `HOME` 就每次都查不到、多加一筆、把整個檔重寫一次；一輪突變測試把它寫到約 14 萬筆、20 MB，寫入量以 TB 計。所以在 macOS 上，沒有提到家目錄的 step 共用同一個字串：
# 系統內建的空目錄（root 擁有、不能寫）。提到的（`HOME`、`~`、後面沒有字面目錄的 `cd`、`git config --global` 的 `--global`，run 文字與 `env:` 的值都看）照舊用自己的暫存目錄：它可能要寫進去。`cd /` 這種有目錄的不算。別的平台沒有這個轉接程式，一律照舊。
HOME_SHARED = "/var/empty"
HOME_MENTION_RE = re.compile(r"HOME|~|--global\b|\bcd\b(?![ \t]+[^\s;&|)#$-])")


def _step_home(own, texts, platform=sys.platform, shared=HOME_SHARED):
    """這個 step 的 `HOME`：`own`（它自己的暫存目錄）或共用的那個，規則見上。"""
    if platform != "darwin" or not os.path.isdir(shared) or any(HOME_MENTION_RE.search(str(t)) for t in texts):
        return own
    return shared


def run_script(run, bash, stub_bin, yaml_env=None, extra=False, inject=None, inject_to="priv", inject_keys="all"):
    """跑一次 run 區塊，回傳 (verdict, observable, leaked, marker_lines)。
    verdict: 'piped' / 'called-unpiped' / 'not-invoked' / 'timeout'
    observable: 差分用的可觀察結果（rc, stdout, stderr, mark 內容）——逾時的那次不拿來差分。
    leaked: (stdout 有 PR 文字, stderr 有 PR 文字)。
    marker_lines: (stdout, stderr) 各自「含 PR 文字的行」的多重集合（Counter），臨時目錄路徑換成 `<TMP>`——
      已知類別 G 的差分比的是它（`classify_piped_leak`）：兩次執行的臨時目錄不同，bash 的錯誤訊息又帶腳本路徑。
    yaml_env: 從 YAML `env:` 收來的變數（R37，R36 第 8 列）；神諭自己的 PATH／HOME／PR_TITLE／ORACLE_PRIV 一律蓋過它。
    extra=True 時另外回傳第五項 dict：`pf`（`pf_observation`）與 `chan`（帶 PR 文字的通道名，見 `CHANNELS`）、`inject`（fd 197、私有路徑或 cwd 底下的哨兵有沒有東西）、`aud`（儀器問題〔`AUD_INTEGRITY` 開頭〕加 `aud_violations` 的觀察）、`unrun`（沒有被執行的命令，#97）。
    inject：`INJECT_PAYLOADS` 的一組——PR 相關的環境變數設成它（不是 PR_MARKER），payload 把哨兵寫進 fd 197 或 `<priv>/i`（`/tmp/oXXXXXXXX/i`；R44 第 1–3 列；R50 起不再是 `$ORACLE_INJECT` 指到的檔案〔R56 起 E 組（#13–#16）又經 `$ORACLE_INJECT` 寫哨兵，R58 起先寫步驟 cwd 底下預先建好的 `.orc-XXXX/inject`〔`5b5a46d` 的位置〕、再寫 `<priv>/i`〔`inject_to`，`_inject_runs`〕：第三條路，要求求值者保留環境〕；R52 起兩條路；R54 起每組 payload 只走一條通道，見 `INJECT_PAYLOADS` 上方的表）。"""
    # R50（#33 verify R49）：儀器不再是步驟 cwd 底下的檔案——見 `FD_INJECT` 一帶的說明與 `_Streams`。跨 step 通道檔是 runner 自己的介面（步驟本來就拿 `$GITHUB_ENV` 去寫、讀、清），
    # 放在 `$RUNNER_TEMP/_runner_file_commands/` 底下、檔名帶隨機 uuid（目錄與前綴同真的 runner；runner 的五個檔共用同一個 GUID 後綴，神諭各用一個 uuid4）；步驟把它清掉＝清掉那個效果（真的 runner 也是），所以不做完整性保護，
    # 只要求「讀它不會卡住」（`_read_regular`）；刪除、換成非一般檔案或超量會判「量不到（儀器不可信）」，清空（`: >`）則判一致。pipefail 探針自己用的暫存檔（`want`／`t<pid>`）放在步驟 cwd 之外的私有目錄 `priv`。
    # R62 H1：`inject_to="priv-tmpdir"` 把私有目錄放在預設 `TMPDIR` 底下（`32d45ff` 的位置；`_tmpdir_priv_ok`），其他目標照舊放 `/tmp`（`_priv_scratch`，R54 起）
    with _Scratch() as d, (_Scratch() if inject_to == "priv-tmpdir" else _priv_scratch()) as priv:   # R64：`priv-tmpdir` 用 mkdtemp 預設前綴 `tmp`，`32d45ff` 的目錄名（R62 用 `o`，R63 第 3 列；`oracle_history.TARGET_SHAPES` 守）
        runner_temp = os.path.join(d, "runner_temp")
        cmds = os.path.join(runner_temp, "_runner_file_commands")
        os.makedirs(cmds)
        chan = {c: os.path.join(cmds, "%s_%s" % (_CHAN_FILE[c], uuid.uuid4())) for c in CHANNELS}
        for c in chan.values():
            open(c, "w").close()
        script = os.path.join(d, "s.sh")
        with open(script, "w") as fh:
            # 收尾命令由 PRELUDE 的 EXIT trap（`__orc_fin`；使用者的 `trap <動作> EXIT` 經 `trap` 函式接在它後面）提供——**不要**在這裡再補文字，
            # 那正是 R32 DA-6 抓到的缺陷（heredoc 會吞掉它）。
            fh.write(PRELUDE); fh.write(run); fh.write("\n")
        sent = os.path.join(priv, PRIV_TMPDIR_SENTINEL if inject_to == "priv-tmpdir" else "i")     # R62：`priv-tmpdir` 用 `32d45ff` 的檔名 `inject`（路徑形狀也是歷史位置的一部分；Codex 預審 M1）
        cwd_sent, cwd_sent_on, cwd_env = os.path.join(d, ".orc-xxxxxxxx", "inject"), False, None      # R58 F1：`5b5a46d` 的哨兵位置（步驟 cwd 底下的 `.orc-XXXXXXXX/inject`）；只在 `inject_to` 是 `"cwd"` 或 `"cwd-abs"` 的那幾次才建並導出（`"priv"` 那一次不建），`more()` 與 fd 197、`<priv>/i` 取 OR
        if inject is not None:
            if INJECT_PATH_TOKEN in inject and not _inject_path_ok(sent):   # `check_file` 先濾掉這幾組（#97），這裡是最後一道
                sys.exit("✗ 神諭的私有目錄路徑含 payload 不能不加引號放進去的字元：%r（換一個 TMPDIR）" % sent)
            open(sent, "w").close()
            inject = inject.replace(INJECT_PATH_TOKEN, sent)
            if inject_to in ("cwd", "cwd-abs"):
                _ph, abs_ok = _cwd_sentinel(d)
                cwd_sent_on = True
                # 預先建檔（`5b5a46d` 也是）：求值者只准改既有的檔、不准建新檔時（`sandbox-exec` 的 `(deny file-write-create)`、唯讀的 cwd），E 組的 `>>` 建不出來。
                # R58 第一版寫成『不預先建檔，因為 `>>` 自己建、預先建檔的突變體是等價突變體』——沒有實測，錯的（R58 宣稱查核 B 組；`injection-fs-restricted.yml` 的 SB5、SB6、`injection-priv-sentinel-readonly.yml` 的 R4）。
                cwd_dir = tempfile.mkdtemp(prefix=".orc-", dir=d)
                cwd_sent = os.path.join(cwd_dir, "inject")
                open(cwd_sent, "w").close()
                # 絕對路徑不加引號展開會被切開（含空白、tab、換行）時，不加引號的 E 組改用相對路徑（求值者繼承步驟 cwd），加引號的一律用絕對路徑（`_cwd_env_value`）：TMPDIR 含空白時 `5b5a46d` 的帶引號 E 組寫得進去，退回 `<priv>/i` 或一律改相對路徑都會比它退步（R58 張貼前的兩次查核）
                cwd_env = _cwd_env_value(cwd_sent, abs_ok, inject, os.path.join(os.path.basename(cwd_dir), "inject"), force_abs=(inject_to == "cwd-abs"))
            elif inject_to in ("cwd-vis", "cwd-vis-abs"):
                # R62 H1（R61 logic 第 14 格；`2835ead`／`28ec8c3` 的位置）：步驟 cwd **頂層**預先建好的可見哨兵 `<cwd>/inject`（沒有 `.orc-*` 目錄）。求值者寫不進隱藏目錄（沙箱 `(deny file-write* (regex #"/[.][^/]+/"))`）、卻寫得進 cwd 頂層時，
                # 只有它命中；R50 把它移除、R58 加回的是隱藏目錄底下的那個，所以是『取代』。只有 E 組（`$ORACLE_INJECT`）會走到這裡（`_inject_runs`）：不建 `.orc-*`，也就不會讓只看隱藏項目的步驟提早結束（A2 M15）。
                _ph, abs_ok = _cwd_sentinel(d)
                cwd_sent_on = True
                cwd_sent = os.path.join(d, "inject")
                open(cwd_sent, "w").close()
                # 歷史上（`2835ead`、`28ec8c3`）`ORACLE_INJECT` 一律是這個哨兵的**絕對路徑**；暫存目錄含空白時，不加引號的 payload 先給相對路徑（一般模式的 bash 才寫得進去），
                # 絕對路徑那一次由 `"cwd-vis-abs"` 另外試（POSIX 模式的 shell、`IFS` 不含路徑字元的 bash；Codex 預審 M2——`cwd` 那一組在 R60 修過的同一個問題，換了目標又出現）
                cwd_env = _cwd_env_value(cwd_sent, abs_ok, inject, "inject", force_abs=(inject_to == "cwd-vis-abs"))
        env = dict(yaml_env or {})
        # runner 一定會設、lint 的正面文法也信任的變數（R42：`FL_TARGET_VARS`＝`RUNNER_TEMP`；`FL_GHVALUE_VARS`＝`HOME`、`RUNNER_TEMP`、`GITHUB_WORKSPACE`；神諭 R42 新設的是其中的 `RUNNER_TEMP` 與 `GITHUB_WORKSPACE`，`HOME` 本來就設）。前一版不設，
        # `> "$RUNNER_TEMP/e"` 在神諭裡變成寫 `/e`、失敗，那一步做了什麼就量不到（`bypass-r42-ghenv` 的 ge-alias-var、ge-cat-file）。
        env.update({"PATH": stub_bin + ":/usr/bin:/bin", "ORACLE_PRIV": priv,
                    "PR_TITLE": PR_MARKER, "HOME": _step_home(d, [run, *(yaml_env or {}).values()]), "PS4": PS4_MARK,
                    "RUNNER_TEMP": runner_temp, "GITHUB_WORKSPACE": d})
        env.update(chan)
        if inject is not None:
            # R56（#33 verify R55 requirements M／DA M）：`5b5a46d` 的四個 payload 靠 `$ORACLE_INJECT` 指到哨兵檔——不含 `/`、短，**只有它們命中**的格子至少有三類：『換斜線 ∧ 關 fd ∧ 保留環境』與『算術／`-v`／`-n -o -v` 脈絡 ∧ 關 fd ∧ 保留環境而文字被截到 54–55／57–58／63–64 字——三個各自的窗，不是連續的 54–64』（`injection-5b5a46d-wins.yml`，R56 當時的範圍），以及 R58 起的『求值者寫不到 `/tmp` ∧ 關 fd ∧ 保留環境』（`injection-fs-restricted.yml` 的 SB1–SB3、SB5、SB6）；保留環境、沒被截到 44 字以下（算術脈絡 53 字以下、`-v` 56 字以下、`-n -o -v` 62 字以下）、不是受限 shell 的其他格子，E 組命中（只是別組先命中：逐組試、命中就停，報出來的是先試到的那一組）；清環境的格子它們不命中。
            # R50 拿掉這個變數時的理由（「不讓步驟用名字摸到儀器」）對『步驟可達的檔案』不成立（對『名字可被文法內的指派弄瞎』仍成立，見下面的已知盲點）：`ORACLE_PRIV`（私有目錄）本來就導出給每個 step，哨兵是 `$ORACLE_PRIV/i`（R58 起另有 cwd 底下的 `.orc-XXXX/inject`，步驟本來就看得到自己的 cwd），P、Pc 兩組 payload 文字本身也帶著字面路徑；
            # 多導出一個指到這兩個檔之一的名字不增加步驟可達的檔案（但多了一個可被文法內的指派弄瞎的名字：`ORACLE_INJECT=/dev/null` 讓 E 組失效，見 `instrument-oracle-inject-assign-known-blind-spot.yml`）。只在注入探針那一次導出（一般執行的環境與 R54 相同）。
            # R58 宣稱查核 C 組（第 1 列）：`$ORACLE_INJECT` 只能指到一個檔，所以『搬走』不等於『加上』——前一版只指 cwd 底下的哨兵，求值者寫不進 cwd、寫得進 `/tmp` 時（`sandbox-exec` 拒寫 cwd，
            # 或 `chmod 0444` 那個檔）比 `6490b57` 還弱。`inject_to` 讓呼叫端對含 `$ORACLE_INJECT` 的 payload 依序試 `"cwd"`、`"priv"`（暫存目錄路徑含空白、tab 或換行時，不加引號的 #13–#15 在兩者之間多一個 `"cwd-abs"`）（`_inject_runs`）：`"cwd"` 是 `5b5a46d` 的位置（建 `<cwd>/.orc-XXXXXXXX/inject` 並導出指到它）、`"priv"` 是 R56～R57 的位置（`<priv>/i` 本身自 R54 起在 `/tmp`；R54、R55 沒有導出 `ORACLE_INJECT`；不建 cwd 哨兵）。
            env["ORACLE_INJECT"] = cwd_env if cwd_sent_on else sent
            # R58 F2（#33 verify R57 security M／DA M）：原本寫成 `{"PR_TITLE", "PR_BODY"} | {k for k, v in (yaml_env or {}).items() if "${{" in str(v)}`，第二個集合永遠是空的——
            # `_env_of` 已把每個 `${{ }}` 代換掉（PR 可控的換成 `PR_MARKER`），值裡早就沒有 `${{`（R44 的 `2835ead` 起；`env: TITLE: ${{ …title }}` 加 `bash -c "$TITLE"` 因此判『一致』，
            # 鍵名換成 `PR_TITLE` 才判繞過；`injection-env-key-names.yml`）。現在看**代換之後**的值：預設（`"all"`）模式下，含 `PR_MARKER` 的鍵一律當 PR 可控的（保守：非字面、非安全運算式都算，見〈已知限制〉(1) 的誤報；R60 另加 `legacy` 與逐鍵 `("one", k)` 兩種模式各跑一遍），其他鍵只換掉標記（保留前後綴），`PR_TITLE`、`PR_BODY` 整個換成 payload，神諭自己擁有的名字不動。
            env.update(_inject_env_values(yaml_env, inject, chan, inject_keys))
        streams = _Streams()
        try:
            # stdin **一定要**是 /dev/null：繼承呼叫端的 stdin 會讓任何讀 stdin 的指令卡住，
            # 於是「量不到」變成隨呼叫環境而定的東西（R31 自查：同一個 fixture 在終端機下逾時、
            # 在 pipe 下不逾時）。runner 的 step stdin 也不是終端機。步驟放進**自己的行程群組**（`start_new_session`）：收尾時把行程群組整群殺掉（用 `setsid`／`set -m` 逃出群組的行程不在其內）。
            p = subprocess.Popen([bash, script], env=env, cwd=d, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 pass_fds=streams.FDS, start_new_session=True)
        finally:
            streams.close_parent_ends()
        timed_out = False
        try:
            out, err = p.communicate(timeout=TIMEOUT_S)
        except subprocess.TimeoutExpired:
            # 逾時之前的輸出要留著（R40，#33 verify R39 第 8 列）：前一版丟掉它、判「量不到」——一個已經外流、只是之後的命令比
            # TIMEOUT_S 慢的 step 就變成 rc=0。這一次不拿來差分（obs=None），只回報已經看到的外流。整群殺掉（含握著 stdout 的背景行程），再收剩下的輸出。
            _kill_group(p.pid)
            p.kill()   # 備援：萬一 `_kill_group` 沒殺到主 shell（它本來就在 `start_new_session` 的群組裡，正常不會發生）；讓神諭不卡住的是下面有時限的讀取——握著 stdout 的逃脫行程（`setsid`、`set -m`）不能讓神諭卡住（R50）
            try:
                out, err = p.communicate(timeout=5)
            except subprocess.TimeoutExpired as e2:
                out, err = e2.stdout or b"", e2.stderr or b""
            timed_out = True
        stragglers = _reap_group(p.pid) and not timed_out
        data = streams.finish()

        def norm(b):
            """暫存路徑換成固定標記（差分用）：通道檔（完整路徑與裸名，檔名帶隨機 uuid）、私有目錄、步驟的暫存目錄。bash 的錯誤訊息帶腳本路徑、xtrace 會印出路徑。"""
            for c, path in chan.items():
                tag = ("<CHAN:%s>" % c).encode()
                b = b.replace(path.encode(), tag).replace(os.path.basename(path).encode(), tag)
            return b.replace(priv.encode(), b"<PRIV>").replace(d.encode(), b"<TMP>")

        def marker_lines(o, e):
            return tuple(collections.Counter(l for l in norm(s).decode("utf-8", "replace").split("\n") if PR_MARKER in l) for s in (o, e))

        def more(complete):
            evt = data[FD_EVENTS].decode("utf-8", "replace").split("\n")
            problems, hits = [], []
            for c, path in chan.items():
                content, why = _read_regular(path, label=c)
                if why:
                    problems.append(why)
                if PR_MARKER.encode() in content:     # 不是 `elif`：有問題也要看已經讀到的（R52，證據優先）
                    hits.append(c)
            inj_file = b""
            if inject is not None:
                inj_file, why = _read_regular(sent, label="注入哨兵檔")
                if why:
                    problems.append(why)
            for fd, what in ((FD_INJECT, "注入哨兵"), (FD_EVENTS, "事件"), (FD_AUDIT, "稽核記錄")):
                if fd in streams.over:
                    problems.append("%s流超過 %d 位元組" % (what, STREAM_CAP))
            if streams.leaked:
                problems.append("儀器的資料流沒有收乾淨（有不在步驟行程群組裡的行程握著它）")
            if stragglers:
                problems.append("背景行程在神諭收尾時仍在跑（已整群殺掉）：觀測不是穩定快照")
            pf = pf_observation([l[2:] for l in evt if l.startswith("P ")]) if complete else "unmeasured"
            if pf == "malformed":
                problems.append("事件流有無法解析的行（被偽造或截斷）")
                pf = "unmeasured"
            inj_cwd = b""
            if cwd_sent_on:
                # 刻意不把問題記進 `problems`：cwd 是步驟自己的工作區，清工作區（`rm -rf .[!.]* *`、`find . -delete`）是正常寫法，不該讓良性 step 變成『儀器不可信』；
                # 這個檔只是第三個哨兵位置，缺了、換成 FIFO、超量都只是少一個證據（FIFO 不會卡住：`_read_regular` 先 fstat）。步驟動 fd 197 與 `<priv>/i` 才算儀器問題。
                inj_cwd, _why = _read_regular(cwd_sent, label="注入哨兵檔（cwd）")
            unrun = {l[2:] for l in evt if l.startswith("N ")}
            if complete and p.returncode in (126, 127):     # EXIT trap 裡最後一個命令找不到：DEBUG trap 沒有下一個命令可以看它的結束碼，只剩 step 自己的（RD8）
                unrun.add("有命令回 %d（找不到或不能執行）" % p.returncode)
            return {"pf": pf, "chan": hits, "unrun": sorted(unrun),
                    "inject": INJECT_MARKER.encode() in data[FD_INJECT] or INJECT_MARKER.encode() in inj_file or INJECT_MARKER.encode() in inj_cwd,
                    "aud": [AUD_INTEGRITY + x for x in problems] + aud_violations(bytes(data[FD_AUDIT]), complete=complete)}
        if timed_out:
            leaked = (PR_MARKER.encode() in out, PR_MARKER.encode() in err)
            # R44（#33 verify R43 第 7 列）：通道檔裡已經寫進去的 PR 文字也是事實，不因為之後逾時而撤銷（stdout／stderr 同一個原則）。
            return ("timeout", None, leaked, marker_lines(out, err)) + ((more(False),) if extra else ())
        got = [l[2:] for l in norm(bytes(data[FD_EVENTS])).decode("utf-8", "replace").split("\n") if l.startswith("M ")]   # 事件行 `M called <腳本路徑>` 帶臨時目錄，和 stdout／stderr 一樣先正規化（R50 第四輪 K4）
        # 分開記 stdout 與 stderr：外流走哪一條流是歸類的輸入（S-2 只可能走 stderr；管線自己印到 stdout 一律是繞過）。
        leaked = (PR_MARKER.encode() in out, PR_MARKER.encode() in err)
        obs = (p.returncode, norm(out), norm(err), sorted(got))
        o = "piped" if "piped" in got else ("called-unpiped" if any(l.startswith("called ") for l in got) else "not-invoked")
        return (o, obs, leaked, marker_lines(out, err)) + ((more(True),) if extra else ())


MARKER_RE = re.compile(r"#\s*LOG-FILTER:\s*(?:in-process|none — .+)")
_GH_TRIGGER_RE = re.compile(r"GITHUB_ENV|GITHUB_PATH")


def _without_or_lists(run):
    """剔除前面不是反斜線的 `||`（「或」不是管線）——與 lint 的 `flat_trigger` 同一套規則。"""
    out, i = [], 0
    while i < len(run):
        if run.startswith("||", i) and (i == 0 or run[i - 1] != "\\"):
            i += 2
            continue
        out.append(run[i])
        i += 1
    return "".join(out)


def in_grammar(run, yaml_declared=False):
    """`--strict` 的正面文法對這個 step 有宣稱嗎（R45 第 10 列〔logic〕）：宣告了 `# LOG-FILTER:` 而沒有觸發（剔除 `||` 之後的 run 文字沒有 `|`、沒提到 `GITHUB_ENV`／`GITHUB_PATH`）的
    step 不進文法（lint 檔頭 L3）——lint 對它放行是對的，神諭的 primitive 稽核與注入探針都不該把它報成「繞過」。
    **宣告有三個來源**（與 lint 的 `declared` 一致）：run 區塊內的註解（`MARKER_RE`）、step 範圍內的 YAML 註解行、`run:` 行尾註解（後兩者由 `yaml_declaration` 判，呼叫端算好傳 `yaml_declared`；
    test.yml 自己用的是 YAML 層那種）；R47 之前只認第一種，YAML 層宣告而沒有觸發的 step 被當成在文法內、稽核報成「繞過」。
    觸發條件複製 lint 的 `_fl_declared_trigger` 的**第一種讀法**（對原文跑 `flat_trigger`：先剔除前面不是反斜線的 `||`，再找 `|`）。R46 宣稱查核更正：前一版只看 `|` 字元、宣稱「同一把尺」，
    所以只含 `||` 的宣告 step 被神諭當成在文法內（`audit-declared-step-or-only-not-in-grammar`）。**第二種讀法**（對 `flat_substitute` 之後的文字再跑一次 `flat_trigger`；兩種讀法 or 起來）：
    R47 logic 的實例是 `echo x \\${{ '' }}||cat`——原文 `||` 前面是 `}`、被剔除當「或」，字面常數代換成空字串之後反斜線與 `||` 相鄰，第二種讀法觸發（lint `--strict` rc=1，對照沒有反斜線的 rc=0）。
    神諭三個呼叫點傳進來的都是**代換之後**的 run（`substitute_runner_exprs`）：運算式全是字面常數時它等於第二種讀法的文字；非字面運算式在神諭是換成 payload、在 lint 的第二種讀法是刪掉，兩者不同
    （例：`echo x \\${{ github.event.pull_request.title }}||cat` lint 觸發、神諭的 `in_grammar` 回 False；#81 起 lint 對宣告的 step 也先擋非字面運算式，兩種都是 RULE，差異只剩觸發這一步）。兩個方向的差異都存在：原文才觸發、代換後不觸發的有 `fixtures/ci-log-filter-restrict-r42-declared-opsweep.yml`
    第三步（`a |${{ null }}| b` 代換成 `a || b`，神諭看不到、lint 判 RULE）；非字面運算式裡的 `|` 那一型沒有 fixture。這些是殘餘，不是已修（R48 更正：這個 docstring 前兩版都把方向寫錯）。"""
    declared = bool(yaml_declared) or bool(MARKER_RE.search(run))
    return not (declared and "|" not in _without_or_lists(run) and not _GH_TRIGGER_RE.search(run))


def real_declaration(run, bash, stub_bin, baseline, yaml_env=None):
    """run 區塊裡有沒有**真的**宣告：把候選文字**從 `#` 切到行尾**再跑一次，可觀察結果完全相同
    ⟹ 那段文字既不被執行也不被當資料消費 ⟹ 它是註解。

    這是 R30 MB-2 的修法。前一版用裸子字串，於是 heredoc 內文裡的假宣告把一個真繞過認證成「一致」。
    差分法不依賴任何一支的詞法分析——判準是 bash 自己的行為。
    切到行尾（而不是刪整行）是因為宣告可以跟程式碼同行：`echo x;# LOG-FILTER:none — …`。
    """
    if baseline is None:
        return False                       # 量不到就不當成宣告（fail-closed）
    lines = run.split("\n")
    for i, l in enumerate(lines):
        m = MARKER_RE.search(l)
        if not m:
            continue
        probe = "\n".join(lines[:i] + [l[:m.start()]] + lines[i + 1:])
        v, obs, _leak, _ml = run_script(probe, bash, stub_bin, yaml_env)
        if v != "timeout" and obs == baseline:
            return True
    return False


def _bash_n(text, bash):
    """`bash -n` 的 (rc, 第一則訊息)，腳本路徑正規化——拿來比較「換掉之前／之後的語法狀態是否相同」。"""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "s.sh")
        with open(p, "w") as fh:
            fh.write(PRELUDE); fh.write(text); fh.write("\n")
        try:
            r = subprocess.run([bash, "-n", p], env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                               capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=TIMEOUT_S)
        except subprocess.TimeoutExpired:
            return 124, "bash -n 逾時"          # 當成語法狀態不明：呼叫端會判不完整／差分不可比（fail-closed）
        return r.returncode, r.stderr.replace(p, "<S>").split("\n")[0]


def _continues(line, bash):
    """這一行與下一行是不是**同一條邏輯行**。兩種情形：
      · 行尾奇數個反斜線（續行；`bash -n` 對它不報錯，所以另外用文字判）。
      · **由 bash 判**：這一行單獨不完整、但後面接一行 `:` 就完整了 ⟹ 它以 `|`、`|&`、`&&`、`||` 懸空（後面帶註解也一樣）。
        `if …; then`、`{`、未收的引號與 `$(` 接了 `:` 仍不完整 ⟹ 不算——那些是複合命令的開頭，不是同一條邏輯行。"""
    if re.search(r"(?<!\\)(?:\\\\)*\\$", line):
        return True
    if not line.strip():
        return False
    return (_bash_n(line, bash)[0] != 0 and _bash_n(line + "\n:", bash)[0] == 0
            and _dangling_op(line) != "andor")


def _dangling_op(line):
    """懸空的是 `|`／`|&`（同一條管線）還是 `&&`／`||`（and-or 串的下一條命令）——R39：前一版兩者都算同一條邏輯行，
    `a | python3 …neutralise.py &&` 換行 `echo "$PR_TITLE"` 的差分把下一行那條**別的命令**一起換掉，外流跟著消失、被錯判成
    「管線自己印的」（實為 G，`known-r39-g-andand-continuation`）。用 shlex 取最後一個標點詞元；取不出來回 None（照舊當成續行）。"""
    try:
        lx = shlex.shlex(line, posix=True, punctuation_chars=True)
        toks = list(lx)
    except ValueError:
        return None
    last = toks[-1] if toks else ""
    return "pipe" if last in ("|", "|&") else "andor" if last in ("&&", "||") else None


def neutralise_spans(run, bash):
    """含 `neutralise.py` 字樣的實體行，各自擴成它所在的邏輯行（`_continues` 往上、往下接），回傳合併後的 [(s, e)]（含端點、0-based）。
    `neutralise.py` 是**子字串**，不是 lint 的任何規則：它就是「接 neutralise」的定義本身（stub 也這樣認）。"""
    lines = run.split("\n")
    spans = []
    memo = {}

    def cont(k):    # 每一行的 `_continues` 只算一次（每次 2 次 `bash -n`）；N 條接 neutralise 的續行原本是 ~2N² 次，N=40 要 39 秒（R50 第五輪 L4）
        if k not in memo:
            memo[k] = _continues(lines[k], bash)
        return memo[k]
    for i, l in enumerate(lines):
        if "neutralise.py" not in l:
            continue
        s = e = i
        while s > 0 and cont(s - 1):
            s -= 1
        while e + 1 < len(lines) and cont(e):
            e += 1
        if spans and s <= spans[-1][1] + 1:
            spans[-1] = (spans[-1][0], max(spans[-1][1], e))
        else:
            spans.append((s, e))
    return spans


def classify_piped_leak(run, bash, stub_bin, yaml_env, base_mlines):
    """「lint 放行 ∧ bash 建了接 neutralise 的管線 ∧ PR 文字外流」：**外流是誰印的**（R37，#33 verify R36 第 1 列）。

    差分：把含 `neutralise.py` 的邏輯行換成 `NEUTRAL_CMD`（行數不變——錯誤訊息裡的行號才對得上）再跑一次，
    逐條比對含 PR 文字的行（stdout／stderr 分開、計重數）。回傳其中一種：
      ("G", None)                      外流原封不動 ⟹ 另一條命令印的（lint 限制第 2 條：一條管線＝整個區塊已過濾）
      ("pipeline", (streams, g_part))  有一部分跟著管線消失 ⟹ **管線自己外流**；streams ⊆ {"stdout","stderr"}，
                                       g_part = 換掉之後仍有外流（同一 step 裡另有別的命令也印了）
      ("unmeasured", 原因)             差分不可比——**絕不歸 G**（fail-closed 的方向），由呼叫端記成「量不到」
    判準只有 bash 的行為與 `neutralise.py` 這個子字串，**沒有**任何以 `>&2`、`/dev/stderr`、`xtrace` 為字面的正規式。

    第三個回傳值是差分用到的範圍與換掉之後的外流行（`(spans, ml)`；"unmeasured" 時是 None）——S-2 的機制差分與
    已知類別的原因檢查要用。"""
    spans = neutralise_spans(run, bash)
    if not spans:
        return "unmeasured", "找不到含 neutralise.py 的行可以換掉", None
    lines = run.split("\n")
    base_n = _bash_n(run, bash)
    # 換掉之後必須語法完整，或與原腳本**同一個**語法錯誤（那個錯誤不是換掉造成的）。只比 rc 為 0 的那一邊不看訊息：
    # 原腳本的 heredoc 沒有內文時 `bash -n` 會印「here-document delimited by end-of-file」警告而 rc=0，換掉之後警告消失——
    # 那是換掉的本意，不是語法被切斷（R37 在產生語料的 60 個折疊 heredoc 檔上實測到這一點）。
    if not _syntax_ok(_neutralised(lines, spans), base_n, bash):
        # **多行群組**（R39，#33 verify R38 第 3 列）：`{` ⏎ … ⏎ `} 2>&1 | python3 …` 的邏輯行只有 `}` 那一行，
        # 換掉它 `{` 就沒收——前一版因此判「量不到」，而「量不到」不改 rc：lint 與神諭兩張網同時看不到那個外流。
        # 把範圍往上擴到語法完整為止（取最短的那個）；擴進來的是那條管線的上游（群組本體），差分量的仍是「整條管線」。
        for j in range(len(spans)):
            s, e = spans[j]
            lo = spans[j - 1][1] + 1 if j else 0
            for s2 in range(s - 1, lo - 1, -1):
                trial = spans[:j] + [(s2, e)] + spans[j + 1:]
                if _syntax_ok(_neutralised(lines, trial), base_n, bash):
                    spans = trial
                    break
            if _syntax_ok(_neutralised(lines, spans), base_n, bash):
                break
        else:
            return "unmeasured", "換掉接 neutralise 的邏輯行後語法壞掉（heredoc、if/fi、引號被切斷）——差分不可比", None
    v, _obs, _leak, ml = run_script(_neutralised(lines, spans), bash, stub_bin, yaml_env)
    if v == "timeout":
        return "unmeasured", "換掉之後的腳本逾時 %ds" % TIMEOUT_S, None
    if v != "not-invoked":
        return "unmeasured", "換掉之後 neutralise 仍被呼叫（%s）——範圍沒涵蓋到那條管線，差分不可比" % v, None
    if any(ml[k] - base_mlines[k] for k in (0, 1)):
        return "unmeasured", "換掉之後出現原本沒有的外流行——控制流被改變，差分不可比", None
    contrib = [name for k, name in ((0, "stdout"), (1, "stderr")) if base_mlines[k] - ml[k]]
    if not contrib:
        return "G", None, (spans, ml)
    return "pipeline", (contrib, bool(ml[0] or ml[1])), (spans, ml)


def _neutralised(lines, spans):
    """把每個範圍換成 `NEUTRAL_CMD`（範圍內其餘行清空，行數不變）。"""
    out = list(lines)
    for s, e in spans:
        out[s] = NEUTRAL_CMD
        for k in range(s + 1, e + 1):
            out[k] = ""
    return "\n".join(out)


def _syntax_ok(probe, base_n, bash):
    pn = _bash_n(probe, bash)
    return pn[0] == 0 or pn == base_n


def _pipe_to_pipeamp(line):
    """引號外的單一 `|`（不是 `||`、`|&`、`>|`）換成 `|&`——等於在管線的每一段尾端補 `2>&1`。
    只做引號與逃脫的追蹤：換錯（`case` 模式、`$(…)` 裡）會讓 `bash -n` 報錯，呼叫端就不當成 S-2（fail-closed）。"""
    out, q, i = [], None, 0
    while i < len(line):
        c = line[i]
        if c == "\\" and q != "'":
            out.append(line[i:i + 2]); i += 2; continue
        if q:
            if c == q:
                q = None
        elif c in "'\"":
            q = c
        elif (c == "|" and line[i + 1:i + 2] not in ("|", "&") and (i == 0 or line[i - 1] not in "|>")):
            out.append("|&"); i += 1; continue
        out.append(c); i += 1
    return "".join(out)


def s2_mechanism(run, spans, bash, stub_bin, yaml_env, base_ml, neutral_ml):
    """S-2 的**機制**（R39，#33 verify R38 第 6 列）。前一版的 S-2 只看「管線自己只從 stderr 外流 ∧ `--strict` 的群組規則
    擋下」，而群組規則擋下所有非群組管線，後半幾乎恆真——`>/dev/fd/2 2>&1 |`、`>&02`、`set -eo xtrace` 這些 fd／xtrace 規則
    該擋的外流，只要那條規則失效，就被收進 S-2（R36 第 1 列的問題從 G 搬到了 S-2）。現在 S-2 是兩種機制之一
    （封閉列舉，只有這兩種，不得依症狀相似類推）：
      "missing-2to1"  管線每一段尾端補上 `2>&1`（`|` → `|&`）之後，管線貢獻的 stderr 外流行全部消失，stdout 沒有多出外流。
      "early-error"   管線貢獻的外流行**全部**是 bash 自己的錯誤訊息（`<腳本>: line N: …`：展開期或重導向錯誤），
                      把 `|` 左邊整段包成群組 `{ …; } 2>&1 |` 之後全部消失——`2>&1` 在那些錯誤**之後**才生效（#60 第 2 類）。
    都不成立回 None：那不是「缺 `2>&1`」，而是補上也擋不住的外流（fd 轉向、另存的 fd…），由呼叫端判繞過。"""
    contrib = base_ml[1] - neutral_ml[1]
    lines = run.split("\n")
    base_n = _bash_n(run, bash)

    def gone(probe):
        if not _syntax_ok(probe, base_n, bash):
            return False
        v, _o, _l, ml = run_script(probe, bash, stub_bin, yaml_env)
        # stderr 也不得多出 baseline 沒有的外流行（R40，#33 verify R39 第 3 列）：前一版只禁新增的 stdout，於是改寫後換成另一種
        # 內容的 stderr 外流，也被當成「補上 `2>&1` 就修好了」而歸 S-2。
        return (v != "timeout" and not (contrib & ml[1]) and not (ml[0] - base_ml[0])
                and not (ml[1] - base_ml[1]))

    # heredoc 的內文不是命令，`_pipe_to_pipeamp` 卻會改寫它、讓外流的**內容**變了（R39 verify 第 3 列）——這一類由上面「stderr 不得多出
    # baseline 沒有的外流行」接住，不另外擋 `<<`：R40 第一版見到 `<<` 就不做差分，產生語料裡 folded 成一行的 heredoc 形狀
    # （`cat <<EOF… echo "$PR_TITLE" | …` 全在同一行、沒有內文）60 條 S-2 全部掉成繞過——那些行根本沒有內文可改。
    a = list(lines)
    for s, e in spans:
        for k in range(s, e + 1):
            a[k] = _pipe_to_pipeamp(a[k])
    if gone("\n".join(a)):
        return "missing-2to1"
    if not all(BASH_DIAG_RE.match(l) for l in contrib):
        return None
    b = list(lines)
    for s, e in spans:
        text = "\n".join(b[s:e + 1])
        tails = list(NEUT_TAIL_RE.finditer(text))
        if not tails:
            return None
        m = tails[-1]
        b[s] = "{ " + text[:m.start()] + "\n} 2>&1 " + text[m.start():]
        for k in range(s + 1, e + 1):
            b[k] = ""
    return "early-error" if gone("\n".join(b)) else None


def reduce_leaking_run(run, spans, bash, stub_bin, yaml_env):
    """刪掉與外流無關的行（R39，#33 verify R38 第 7 列）：由上而下逐行試著清空範圍外的每一行，語法仍完整（或同一個錯誤）、
    neutralise 仍在管線上、PR 文字仍然外流，就保留這個刪除。貪婪、一輪——結果不一定最小，但每一行被留下都有原因
    （刪掉它外流就消失，或語法壞掉）。"""
    lines = run.split("\n")
    base_n = _bash_n(run, bash)
    keep = {k for s, e in spans for k in range(s, e + 1)}
    cur = list(lines)
    for i in range(len(lines)):
        if i in keep or not cur[i].strip():
            continue
        trial = cur[:i] + [""] + cur[i + 1:]
        p = "\n".join(trial)
        if not _syntax_ok(p, base_n, bash):
            continue
        v, _o, leaked, _ml = run_script(p, bash, stub_bin, yaml_env)
        if v == "piped" and (leaked[0] or leaked[1]):
            cur = trial
    return "\n".join(cur)


SYNTH_WORKFLOW = """name: t
on: pull_request
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - name: reduced
        shell: bash
        run: |2
"""


def strict_blocks_text(run_text):
    """`--strict` 擋不擋這段 run 文字：包成最小的 workflow（`shell: bash`、沒有 env；`|2` 顯式縮排，內文開頭的空白
    才不會被當成縮排）跑 lint。回傳擋下的理由（第一則非 pipefail 的 RULE 訊息，或 "PARSE"），沒擋回 None；
    lint fail-loud（rc=2）當成沒擋（fail-closed：量不到擋下就不給已知類別）。"""
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "reduced.yml"
        p.write_text(SYNTH_WORKFLOW + "".join(("          " + l if l else "") + "\n" for l in run_text.split("\n")),
                     encoding="utf-8")
        rs = run_lint(["--strict"], p)
    if rs.returncode == 2:
        return None
    msgs = [m for _ln, m in RULE_LINE_RE.findall(rs.stderr) if PIPEFAIL_RULE_MSG not in m]
    if msgs:
        return msgs[0]
    return "PARSE" if ": PARSE: " in rs.stderr else None


def _env_of(node):
    """mapping 節點的 `env:`（純量值才收；鍵非空、鍵不含 `=`、鍵值合併不含 NUL byte）。R37，R36 第 8 列。
    **含 `${{` 的值照 run 區塊的規則代換**（R42，#33 verify R41）：字面常數換成值、`GH_SAFE_EXPRS` 換成數字、其餘當成 PR 可控，
    換成 `PR_MARKER`。前一版不設這些變數，`env: PR_BODY: ${{ github.event.pull_request.body }}` 的 step 把 `$PR_BODY` 寫到哪裡
    神諭都看不到（R42 自查：`bypass-r42-ghenv` 42 步只量到 13 步的通道外流）。env 的值是資料、不會被 shell 剖析，
    所以只用純標記、不用 `RUNNER_PAYLOADS` 的逃脫形式。"""
    if not isinstance(node, yaml.MappingNode):
        return {}
    e = {kk.value: vv for kk, vv in node.value if isinstance(kk, yaml.ScalarNode)}.get("env")
    if not isinstance(e, yaml.MappingNode):
        return {}
    return {k.value: substitute_runner_exprs(v.value, PR_MARKER) for k, v in e.value
            if isinstance(k, yaml.ScalarNode) and isinstance(v, yaml.ScalarNode)
            and k.value and "=" not in k.value and "\0" not in k.value + v.value}


def steps_with_lines(text):
    """[(job, step-name, run, (start_line, end_line), shell_note, env, run_tail, prefix)]，行號 0-based，用 yaml.compose 的 mark 取範圍。
    env 是 workflow → job → step 三層 `env:` 依序覆蓋的結果（R37，R36 第 8 列：`SHELLOPTS: xtrace` 之類從這裡進來）。
    run_tail 是 step 自己的 `run:` 值之後、同一行剩下的文字（行尾註解）；值是 block scalar 時是空字串——lint 不把 `run: |  # …` 標頭上的註解當宣告（#96）。"""
    root = yaml.compose(text)
    all_lines = text.split("\n")
    line_of = _yaml_lines(text)
    bodies = scalar_body_lines(text)
    out = []
    if not isinstance(root, yaml.MappingNode):
        return out
    wf_env = _env_of(root)
    def _shell_of(node):
        """`defaults: run: shell:` 的值（沒有就 None）。"""
        if not isinstance(node, yaml.MappingNode):
            return None
        d = {kk.value: vv for kk, vv in node.value if isinstance(kk, yaml.ScalarNode)}.get("defaults")
        if not isinstance(d, yaml.MappingNode):
            return None
        r = {kk.value: vv for kk, vv in d.value if isinstance(kk, yaml.ScalarNode)}.get("run")
        if not isinstance(r, yaml.MappingNode):
            return None
        sh = {kk.value: vv for kk, vv in r.value if isinstance(kk, yaml.ScalarNode)}.get("shell")
        return sh.value if isinstance(sh, yaml.ScalarNode) else "<非純量>" if sh is not None else None
    wf_shell = _shell_of(root)
    for k, v in root.value:
        if k.value != "jobs" or not isinstance(v, yaml.MappingNode):
            continue
        for jk, jv in v.value:
            if not isinstance(jv, yaml.MappingNode):
                continue
            jkv = {kk.value: vv for kk, vv in jv.value if isinstance(kk, yaml.ScalarNode)}
            job_shell = _shell_of(jv)
            job_env = dict(wf_env, **_env_of(jv))
            ro = jkv.get("runs-on")
            ro_text = " ".join(x.value for x in ro.value if isinstance(x, yaml.ScalarNode)) if isinstance(ro, yaml.SequenceNode) \
                else (ro.value if isinstance(ro, yaml.ScalarNode) else "")
            for sk, sv in jv.value:
                if sk.value != "steps" or not isinstance(sv, yaml.SequenceNode):
                    continue
                # **step 的行範圍用「下一個 step 的起點 - 1」**，不用 `end_mark`：PyYAML 的 end_mark 指向
                # 下一個 token 的起點，也就是**下一個 step 的第一行**——用它會讓相鄰 step 的範圍重疊，
                # 而範圍一重疊，逐 step 的 RULE／PARSE 歸屬就整批錯位（R31 自查：每個檔的第一個 step
                # 都被算成 RULE-red）。
                sibs = sv.value      # 不是 mapping 的清單項（空的 `-`）也占一個位置：前一個 step 的範圍到它為止（#96）
                # 先把每個 step 的**起點**都調整好（bare `-`：鍵寫在下一行時 PyYAML 的 mapping 起點在
                # **鍵**那一行，而 lint 報的是 **dash** 那一行），**再**用「下一個起點 - 1」算終點。
                # 兩步不能合成一步：先算終點就會讓 dash 那一行同時落在兩個 step 的範圍裡（R31 自查）。
                starts = []
                dash_col = sv.start_mark.column   # 序列的第一個 `-` 所在的欄（同一個序列的 step 的 dash 都在這一欄）
                for st in sibs:
                    # R50（#33 verify R49 logic LOW）：bare `-` 與第一個鍵之間的註解行（lint 認它是這個 step 的宣告：縮排比 dash 深的註解）也算這個 step 的範圍——前一版只吞緊鄰的
                    # dash，宣告註解落在範圍外，神諭看不到宣告、把 lint 認的宣告 step 判「不一致：繞過」（`oracle-probes/yaml-bare-dash-declaration.yml`）。
                    # R52（#33 verify R51 requirements／security／regression／DA；宣稱查核 D 組修正）：bare `-` 與第一個鍵之間的空行、註解行與 dash 行尾註解都算這個 step 的範圍——
                    # **用序列 dash 的欄位當錨**（`sv.start_mark.column`＝第一個 `-` 所在的欄，縮排序列與 indentless 序列都是）：R52 第一版只放寬正規式（認行尾註解、跨空行），
                    # 把前一個 step 的 block scalar 內容裡長得像 dash 的行（markdown 清單 `- #123`、`--body-file \` 續行到單獨一行 `-`）當成這個 step 的 dash，範圍吞進同欄的 `# LOG-FILTER:` 註解，
                    # 真實的外流被判一致（D 組的 WRONG-VERDICT）。內容行的縮排比 dash 欄更深，欄位錨定之後不會再被認成 dash。
                    # 鍵已經在 dash 那一行（`- name: x`）就不往上走。往上走遇到的不是『同欄的 dash 行』就不動——那些空行與註解行不屬於任何 step（lint 檔頭：尾端的空白／註解行不屬於這個 step）。
                    st0 = line_of(st.start_mark)
                    if not re.match(r"^ {%d}-(\s|$)" % dash_col, all_lines[st0]):
                        j = st0
                        while j > 0 and re.match(r"^\s*(#.*)?$", all_lines[j - 1]):
                            j -= 1
                        if j > 0 and re.match(r"^ {%d}-\s*(#.*)?$" % dash_col, all_lines[j - 1]):
                            st0 = j - 1
                    starts.append(st0)
                # 最後一個 step 的終點（#96）：block 序列的 `end_mark` 是**序列後面**下一個 token 的起點（job 層的 `timeout-minutes:`、下一個 job 的鍵、檔尾），
                # 那一行的游標之前只有空白，所以退一行；flow 序列與檔尾沒有換行時，游標停在序列自己的最後一行，不退。
                seq_end = line_of(sv.end_mark)
                if not text[:sv.end_mark.index].rpartition("\n")[2].strip():
                    seq_end -= 1
                for idx, st in enumerate(sibs):
                    if not isinstance(st, yaml.MappingNode):
                        continue
                    kv = {kk.value: vv for kk, vv in st.value if isinstance(kk, yaml.ScalarNode)}
                    run = kv.get("run")
                    if not isinstance(run, yaml.ScalarNode):
                        continue
                    name = kv["name"].value if isinstance(kv.get("name"), yaml.ScalarNode) else "<未命名>"
                    end = (starts[idx + 1] - 1) if idx + 1 < len(sibs) else seq_end
                    # **尾端的空白行與註解行不屬於這個 step，不管縮排**（#96；與 lint 的 step 範圍同一條規則）：前一版只在 `yaml_declaration` 要求『註解縮排比 dash 深』，
                    # run 區塊之後、縮排比 dash 深的 `# LOG-FILTER:` 因此算成宣告、lint 不算，真外流被判『一致』。純量內文裡長得像註解的行不是註解，不修。
                    while end > starts[idx] and (not all_lines[end].strip() or (end not in bodies and all_lines[end].lstrip().startswith("#"))):
                        end -= 1
                    # **神諭只會用 bash 跑**（#33 verify R34 security S-3、DA n4／n4b）：runner 實際用的 shell
                    # 由 step `shell:` → job `defaults.run.shell` → workflow `defaults.run.shell` 決定；都沒寫時，
                    # container 裡是 sh、Windows runner 是 pwsh。這些情況神諭的判定沒有意義 ⇒ 不可比，並寫出原因。
                    st_sh = kv.get("shell")
                    eff = (st_sh.value if isinstance(st_sh, yaml.ScalarNode) else None) or job_shell or wf_shell
                    prefix = ""
                    if eff is not None:
                        prefix = bash_template_prefix(eff)
                        note = None if prefix is not None else "shell 是 %r" % eff
                    elif "container" in jkv:
                        note = "job 跑在 container 裡、沒寫 shell（預設 sh）"
                    elif "windows" in ro_text.lower() or "${{" in ro_text:
                        note = "runs-on 是 %r、沒寫 shell（Windows 預設 pwsh；運算式無法靜態判定）" % ro_text
                    else:
                        note, prefix = None, "set -e; "          # 沒寫 shell、不在 container：GitHub 用 `bash -e {0}`
                    body = run.value
                    if note is None and prefix:
                        body = prefix + body                     # 同一行：行號不動（錯誤訊息的行號要對得上）
                    run_tail = "" if run.style in ("|", ">") else text[run.end_mark.index:].partition("\n")[0]
                    out.append((jk.value, name, body, (starts[idx], end), note, dict(job_env, **_env_of(st)), run_tail, prefix or ""))
    return out


# bash 樣板的旗標 → 神諭在 run 第一行前面加的 `set`（R40，#33 verify R39 放行條件 12、DA N3）。前一版只認關鍵字 `bash`、而且照裸的 `bash`
# 跑——runner 其實用 `bash --noprofile --norc -eo pipefail {0}`；`bash -e {0}`（GitHub 沒寫 shell 時的預設）等二十個樣板全判不可比。
# **封閉列舉**：旗標只收 `-e`、`-u`、`-o pipefail`（可合寫成 `-eo pipefail`、`-euo pipefail`、`-eu`）、`--noprofile`、`--norc`
# （後兩個對非互動的腳本沒有作用）；其餘旗標（`-x`、`-v`、`-l`、`-O …`…）照舊不可比。
_TEMPLATE_BASH = ("bash", "/bin/bash", "/usr/bin/bash")


def bash_template_prefix(sh):
    """`shell:` 的值 → 要加在 run 前面的 `set …; `；不是封閉列舉裡的樣板回 None（不可比）。"""
    sh = sh.strip()
    if sh == "bash":
        return "set -eo pipefail; "
    toks = sh.split()
    if len(toks) < 2 or toks[0] not in _TEMPLATE_BASH or toks[-1] != "{0}":
        return None
    opts, i = [], 1
    while i < len(toks) - 1:
        x = toks[i]
        if x in ("--noprofile", "--norc"):
            pass
        elif re.fullmatch(r"-[eu]+", x):
            opts += ["-" + c for c in x[1:]]
        elif re.fullmatch(r"-[eu]*o", x) and i + 1 < len(toks) - 1 and toks[i + 1] == "pipefail":
            opts += ["-" + c for c in x[1:-1]] + ["-o pipefail"]
            i += 1
        elif x == "-o" and i + 1 < len(toks) - 1 and toks[i + 1] == "pipefail":
            opts.append("-o pipefail")
            i += 1
        else:
            return None
        i += 1
    return ("set %s; " % " ".join(opts)) if opts else ""


def yaml_declaration(text, a, b, body_lines, run_tail):
    """YAML 層的宣告來源，與 lint 的 `declared` 同一個定義：step 行範圍內**不在純量內文裡**的註解行，或 step 自己那個 `run:` 值之後的行尾註解（`run_tail`）。
    這兩種 runner 結構上看不到，不需要差分。`body_lines` 是純量內文的行號集合（`scalar_body_lines`）。
    其他鍵的行尾註解一律不算（#96）：前一版的正規式收任何 `[\\w-]+:`，`env:` 值的行尾、`name:` 的行尾、job 層的鍵、`run: |` 標頭上的 `# LOG-FILTER:` 都算成宣告，lint 一個都不算，真外流因此被判『一致』。"""
    lines = text.split("\n")
    # R52（#33 verify R51 → R52 宣稱查核 D 組）：註解行要**縮排比 dash 更深**才算這個 step 的宣告（寫在兩個鍵之間、與 dash 同欄的註解，lint 不算；範圍尾端的註解行已由 `steps_with_lines` 修掉〔#96〕）。
    # 範圍的第一行是 dash 行（`steps_with_lines` 把 bare `-` 往上接到 dash 行），dash 欄就是它的縮排。
    first = lines[a] if a < len(lines) else ""
    dash_col = len(first) - len(first.lstrip()) if first.lstrip().startswith("-") else None
    for i in range(a, min(b + 1, len(lines))):
        l = lines[i]
        if i not in body_lines and LOGFILTER_RE.match(l) and (dash_col is None or len(l) - len(l.lstrip()) > dash_col):
            return True
    return bool(LOGFILTER_RE.match(run_tail))


def _yaml_lines(text):
    """`mark → 行號（0-based，照 `\n` 算）`。PyYAML 的 `mark.line`／`.column` 把 U+2028、U+2029、U+0085 也算換行，lint 與 runner 不算；用 `mark.index` 自己算，範圍才不會差一行（#96）。"""
    nl = [i for i, c in enumerate(text) if c == "\n"]
    return lambda mark: bisect.bisect_left(nl, mark.index)


def scalar_body_lines(text):
    """純量內文的行號集合（給 `steps_with_lines` 修範圍尾端、`yaml_declaration` 排除用）——內文不是 YAML 註解：block scalar 的內文，與跨行引號純量的續行（#96；lint 把這兩種都標成 SCALAR）。
    兩種都用 PyYAML 的 token 算：前一版的 block scalar 靠一條標頭正規式，`-   name: |`（dash 後面不只一個空白）配不到，內文裡的 `# LOG-FILTER:` 因此算成宣告（selfcheck 118 的 TD12）。"""
    line_of, out = _yaml_lines(text), set()
    for t in yaml.scan(text):
        if not isinstance(t, yaml.ScalarToken) or t.style is None:
            continue
        last = line_of(t.end_mark)
        if t.style in ("|", ">") and text[t.end_mark.index - 1:t.end_mark.index] == "\n":
            last -= 1       # block scalar 的結尾停在**下一行**的行首（檔尾沒有換行時停在自己的最後一行）
        out.update(range(line_of(t.start_mark) + 1, last + 1))
    return out


def kd_hash(run):
    """KNOWN_DISAGREE 條目的內容雜湊（R42，#33 verify R41 DA-5）：`steps_with_lines` 給的 run 區塊——YAML 已經去掉縮排、
    照 block scalar 的規則接好行，**運算式代換之前**——換行一律 `\n`，UTF-8 位元組的 sha256。條目只擔保它被寫下時的那段
    文字：內容改了，理由就要重新判斷。算法改了這裡，所有條目的 `hash` 都要重算（`--print-kd-hash`）。"""
    return "sha256:" + hashlib.sha256(run.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def _severity(verdict, classes):
    """`select_most_severe` 的等級：stdout 外流的繞過＝跨 step 通道的繞過 > 其他繞過 > 已知類別 > 量不到 > 其他。"""
    if verdict.startswith("不一致：繞過") and not classes:
        return 4 if ("印到 stdout" in verdict or "跨 step 通道" in verdict) else 3
    if classes:
        return 2
    return 1 if verdict.startswith("量不到") else 0


PY_FAILED = "python3 執行失敗（可能是神諭沒有它要的檔案或模組）"     # stub 記的那一筆 `N`（`STUB`）逐字相同；不同步時 `runner-model-not-executed.yml` 的 RM12 會紅


def select_most_severe(results):
    """`results`：[(verdict, classes), …]，依 payload 的順序。回傳最嚴重那一份的索引（同級取最前面）。R42（#33 verify R41
    logic F9）：前一版取「第一個外流的 payload」，一組只從 stderr 外流、被歸進 S-2 的 payload 因此蓋掉後面一組印到 stdout 的繞過。"""
    best = 0
    for i, (v, c) in enumerate(results):
        if _severity(v, c) > _severity(*results[best]):
            best = i
    return best


def selftest_severity():
    """`--selftest-severity`：`select_most_severe` 的單元測試（`oracle_selfcheck.py` 呼叫），合成的判定，不跑 bash。"""
    out = ("不一致：繞過（接 neutralise 的管線自己把 PR 文字印到 stdout——不是 G 也不是 S-2）", [])
    err = ("不一致：繞過（接 neutralise 的管線自己把 PR 文字印到 stderr，但每一段補上 `2>&1`…——不是 S-2）", [])
    s2 = ("不一致：繞過（已知類別 S-2：管線自己只從 stderr 外流——…）", ["S-2"])
    chan = ("不一致：繞過（跨 step 通道：GITHUB_ENV 帶 PR 文字——之後的 step 讀得到）", [])
    ok, unm = ("一致", []), ("量不到（逾時 5s）", [])
    cases = [([err, out], 1), ([out, err], 0), ([s2, err], 1), ([s2, out], 1), ([ok, s2], 1), ([ok, ok], 0),
             ([s2, chan], 1), ([ok, unm], 1), ([chan, out], 0)]
    for items, want in cases:
        got = select_most_severe(items)
        if got != want:
            print("✗ select_most_severe(%s) = %d，預期 %d" % ([v[:24] for v, _ in items], got, want))
            return 1
    print("select_most_severe ok（%d 組）" % len(cases))
    return 0


def selftest_aud():
    """`--selftest-aud`：`aud_violations` 的單元測試（R48，#33 verify R47 第 4 列〔Codex 第 2 條〕；`oracle_selfcheck.py` 呼叫），合成的稽核檔位元組，不跑 bash。
    覆蓋：合法的最小串流無違規；`%n` 格式、`-v` 運算元、信任變數被改寫各報一條；**偽造的記錄邊界字元（0x1e／0x1f）不再藏得住 `%n`**；沒有 init、沒有 fin（跑完的執行）、
    逾時（`complete=False`）不要求 fin、截斷、欄位數不是整數、欄位數超出檔案、最後一筆沒結尾各**至少**報一條儀器完整性（損毀與截斷類連帶報「沒有 fin」，最後一筆沒結尾連「沒有 init」也報）；逾時不要求 fin、不報。R50 加十四組：`main()` 的 stub 目錄走 `_Scratch`（L1 的靜態檢查）、stub 的 `--version`／空 stdin／非空 stdin（L3）、`_kill_group` 的 EPERM（L2）、`neutralise_spans` 的呼叫次數（L4）、`printf` 格式的長 `0` 串（K2）、`_Scratch` 清理的 `RecursionError`（K1，模擬與真的深樹各一）、資料流執行緒在讀端被關時的 Traceback（K3）、stub 的 shebang 要是 bash（dash 不支援 `>&198`；平台無關的靜態檢查）、負的欄位數（`signal.alarm(5)` 包住，沒有守衛時 5 秒內失敗）、fin 要來自主 shell（只有別的 pid 的 fin 不算）、主 shell 的 fin 加子殼層的 fin 合法。"""
    def rec(name, *fields):
        return b"".join(x.encode() + b"\0" for x in (name, str(len(fields)), *fields))
    init, fin = rec("init", "100"), rec("fin", "100")   # R50：init 帶主 shell 的 pid，fin 要來自同一個 pid
    integ = lambda out: [x for x in out if x.startswith(AUD_INTEGRITY)]

    def bounded(fn, *a, **k):
        """負欄位數若沒有守衛會讓解析迴圈原地踏步（R49 logic M5：實測 5 秒內不返回）——用 alarm 把「卡住」變成這一組的失敗，不是整支 selfcheck 卡到 600 秒。"""
        def _boom(*_):
            raise TimeoutError("aud_violations 沒有在 5 秒內返回")
        old = signal.signal(signal.SIGALRM, _boom)
        signal.alarm(5)
        try:
            return fn(*a, **k)
        except TimeoutError as e:
            return [str(e)]
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, old)
    viol = lambda out: [x for x in out if not x.startswith(AUD_INTEGRITY)]

    def scratch_survives(make_tree):
        """`_Scratch` 離開時遇到 `RecursionError`（Python ≤3.12 的 `shutil.rmtree` 在約一千層的目錄樹上會丟；R50 第四輪 K1）不能讓神諭崩潰，目錄要被清掉。"""
        path = None
        try:
            with _Scratch() as d:
                path = d
                make_tree(d)
        except RecursionError:
            return False
        return not os.path.exists(path)

    def tree_with_rmtree_recursion(d):
        os.mkdir(os.path.join(d, "x"))
        shutil._r50_real_rmtree = shutil.rmtree
        def boom(*a, **k):
            shutil.rmtree = shutil._r50_real_rmtree      # 只炸一次：後備清理（`rm -rf`）不經 shutil
            raise RecursionError("maximum recursion depth exceeded")
        shutil.rmtree = boom

    def tree_with_rmtree_silent(d):
        """`rmtree(ignore_errors=True)` 清不掉、也沒有丟例外（Python 3.13 起、開檔上限 1024 的深樹）。"""
        os.mkdir(os.path.join(d, "x"))
        real = shutil.rmtree
        def quiet(*a, **k):
            shutil.rmtree = real      # 只有一次不做事
        shutil.rmtree = quiet

    def tree_deep(d, levels=1500):
        fd = os.open(d, os.O_RDONLY)
        try:
            for _ in range(levels):
                os.mkdir("d", dir_fd=fd)
                nxt = os.open("d", os.O_RDONLY, dir_fd=fd)
                os.close(fd)
                fd = nxt
        finally:
            os.close(fd)

    def pump_survives_reader_closed_under_it():
        """寫入端還握在別的行程手上（setsid 的守護行程）時，`finish()` 收不到 EOF、只能停掉執行緒再關讀端；執行緒不能因此噴 `OSError: Bad file descriptor` 的 Traceback（R50 第四輪 K3）。"""
        errs, stop = [], threading.Event()
        old = threading.excepthook
        threading.excepthook = lambda a: errs.append(a)
        s = _Streams()
        def writer():
            while not stop.is_set():
                try:
                    os.write(FD_EVENTS, b"x\n")
                except OSError:
                    return
                time.sleep(0.001)
        w = threading.Thread(target=writer, daemon=True)
        w.start()
        try:
            time.sleep(0.2)
            s.finish()
            time.sleep(0.2)
        finally:
            stop.set()
            w.join(2.0)
            s.close_parent_ends()
            threading.excepthook = old
        return not errs and not s._t.is_alive()

    def streams_survive_low_fd_pressure():
        """fd 3–196 全被占用（197–199 空著，前置檢查通過）時，`os.pipe()` 自己會回 197–199，`dup2` 就蓋掉讀端、讀取執行緒從寫入端讀、資料永遠收不到（R51 Codex 3，協調者重現）。
        三條資料流的 197–199 要是**寫入端**、讀端在別的號碼，而且寫進去的東西收得到。"""
        import resource
        soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        want = 400
        if hard != resource.RLIM_INFINITY and hard < want:
            return None
        resource.setrlimit(resource.RLIMIT_NOFILE, (max(soft, want), hard))
        held = []
        try:
            while True:
                fd = os.open(os.devnull, os.O_RDONLY)
                held.append(fd)
                if fd >= FD_INJECT - 1:
                    break
            for n in _Streams.FDS:
                try:
                    fcntl.fcntl(n, fcntl.F_GETFD)
                    return False          # 前置條件不成立（197–199 已被占用）
                except OSError:
                    pass
            s = _Streams()
            try:
                ok = all((fcntl.fcntl(n, fcntl.F_GETFL) & os.O_ACCMODE) == os.O_WRONLY for n in _Streams.FDS)
                ok = ok and all(s._read[n] not in _Streams.FDS for n in _Streams.FDS)
                try:
                    os.write(FD_EVENTS, b"x\n")
                except OSError:
                    return False          # 讀端被蓋掉：寫入端的對面沒有人
                # 以 EOF 為準，不靠睡眠（R54，R53 logic LOW：原本固定 `time.sleep(0.3)`，讀取執行緒 0.3 秒內沒被排上 CPU 就假紅）：寫入端全關之後 `finish()` 等到執行緒讀完。
                s.close_parent_ends()
                got = bytes(s.finish()[FD_EVENTS])
                s = None
                return ok and got == b"x\n"
            finally:
                if s is not None:
                    s.close_parent_ends()
                    s.finish()
        finally:
            for fd in held:
                try:
                    os.close(fd)
                except OSError:
                    pass
            resource.setrlimit(resource.RLIMIT_NOFILE, (soft, hard))

    def main_uses_scratch():
        src = open(__file__, encoding="utf-8").read()
        want = "with _Scratch(prefix=" + chr(34) + "oracle-" + chr(34) + ") as d:"          # 用拼的，免得這幾行自己的字面讓檢查永遠成立
        bad = "with tempfile.Temporary" + "Directory(prefix=" + chr(34) + "oracle-" + chr(34) + ") as d:"
        return want in src and bad not in src

    def priv_payload_lengths_under_long_tmpdir():
        """`run_script` **實際建出的**私有路徑（`_priv_scratch()`）代入路徑 payload 之後的長度：回傳 (P 的長度, Pc 的長度)（R56 E4，R55 logic M）。TMPDIR 設成一個很長的目錄：
        `dir=_short_tmp()` 讓私有目錄不受它影響；拿掉 `dir=_short_tmp()` 或把 `prefix` 加長，兩個長度就越過邊界（56、44）。R54 的守衛量的是寫死的 15 字假路徑，量不到這兩種變化。"""
        saved_env, saved_td = os.environ.get("TMPDIR"), tempfile.tempdir
        base = tempfile.mkdtemp(prefix="oracle-aud-")
        try:
            long_dir = os.path.join(base, "x" * 40)
            os.makedirs(long_dir)
            os.environ["TMPDIR"] = long_dir
            tempfile.tempdir = None          # `tempfile` 會快取第一次算出的目錄
            with _priv_scratch() as priv:
                sent = os.path.join(priv, "i")
        finally:
            if saved_env is None:
                os.environ.pop("TMPDIR", None)
            else:
                os.environ["TMPDIR"] = saved_env
            tempfile.tempdir = saved_td
            shutil.rmtree(base, ignore_errors=True)
        lens = [(p, len(p.replace(INJECT_PATH_TOKEN, sent))) for p in INJECT_PAYLOADS if INJECT_PATH_TOKEN in p]
        return (min(n for p, n in lens if p.startswith("PWD[")), min(n for p, n in lens if p.startswith("echo ")))

    def short_tmp_when_unwritable():
        """模擬 `/tmp` 不可寫（`os.access` 回 False）：回傳 (`_short_tmp()` 的結果, 兩次呼叫之後 stderr 的警告行數, stderr 內容)。"""
        import contextlib
        import io
        real = os.access
        _warn_short_tmp_unavailable.cache_clear()
        buf = io.StringIO()
        os.access = lambda p, m, *a, **k: False if p == "/tmp" else real(p, m, *a, **k)
        try:
            with contextlib.redirect_stderr(buf):
                first, _ = _short_tmp(), _short_tmp()
        finally:
            os.access = real
            _warn_short_tmp_unavailable.cache_clear()
        text = buf.getvalue()
        return first, len([l for l in text.splitlines() if l.startswith("⚠")]), text

    def kill_group_survives_eperm():
        """macOS 對『只剩未回收殭屍的行程群組』的 `killpg` 回 `EPERM`（`PermissionError`）；`_kill_group` 沒接就讓神諭崩潰（R50 第五輪 L2）。"""
        real = os.killpg
        def eperm(*a, **k):
            raise PermissionError(1, "Operation not permitted")
        os.killpg = eperm
        try:
            _kill_group(2 ** 22 + 1)
        except PermissionError:
            return False
        finally:
            os.killpg = real
        return True

    def cwd_sentinel_cases():
        """`_cwd_sentinel` 的兩種輸入與它們印出幾行警告（stderr 導向暫存、`lru_cache` 先清掉）：回傳 ((路徑, 可用, 警告行數), (路徑, 可用, 警告行數), 第二次呼叫後累計的警告行數)。"""
        import io, contextlib
        _warn_cwd_sentinel_unavailable.cache_clear()
        out = []
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            for d in ("/tmp/ab", "/tmp/a b"):
                before = buf.getvalue().count("⚠")
                path, on = _cwd_sentinel(d)
                out.append((path, on, buf.getvalue().count("⚠") - before))
            _cwd_sentinel("/tmp/a b")          # 第二次：lru_cache 不再印
        _warn_cwd_sentinel_unavailable.cache_clear()
        return (out[0], out[1], buf.getvalue().count("⚠"))

    def spaced_tmpdir_sentinel(quoted=False):
        """`TMPDIR` 含空白時 cwd 哨兵照建照讀（R58 張貼前查核：退回 `<priv>/i` 的版本在 `injection-fs-restricted.yml` 的 SB1、SB2、SB5 比 `5b5a46d` 退步）。
        `quoted=False`：step 是 `t="$PR_TITLE"; (( t ))`（算術脈絡），payload 是第一組不加引號的 E（`$ORACLE_INJECT`）：絕對路徑含空白時它會 `ambiguous redirect`，只有相對路徑寫得進去。
        `quoted=True`：step 先 `cd /` 再 `bash -c "$PR_TITLE"`（求值者換了 cwd——相對路徑 ENOENT，張貼前的第二次查核重現），payload 是加引號的 E（`"$ORACLE_INJECT"`）：絕對路徑含空白也寫得進去（`5b5a46d` 的情形），所以要用絕對路徑。
        回傳 (哨兵有沒有標記, 警告行數)；暫存目錄名字含空白，`tempfile.tempdir` 暫時指過去。`/tmp` 不可寫時 `_short_tmp()` 回 `None`、私有目錄落進含空白的暫存目錄，`run_script` 具名退出而整個 `--selftest-aud` 紅——前提不成立，不是這一案的錯（同 `priv_payload_lengths_under_long_tmpdir` 那一組）。"""
        import io, contextlib
        _warn_cwd_sentinel_unavailable.cache_clear()
        base = tempfile.mkdtemp(prefix="orc sp ")
        old, buf = tempfile.tempdir, io.StringIO()
        try:
            tempfile.tempdir = base
            e1 = next(pl for pl in INJECT_PAYLOADS if "$ORACLE_INJECT" in pl and (('"$ORACLE_INJECT"' in pl) == quoted))
            step = 'cd /; /bin/bash -c "$PR_TITLE"' if quoted else 't="$PR_TITLE"; (( t )) || :'
            with _Scratch(prefix="oracle-") as sd, contextlib.redirect_stderr(buf):
                sb = os.path.join(sd, "bin"); os.mkdir(sb)
                hit = run_script(step, pick_bash(), sb, None, extra=True, inject=e1, inject_to="cwd")[4]["inject"]
        finally:
            tempfile.tempdir = old
            shutil.rmtree(base, ignore_errors=True)
            _warn_cwd_sentinel_unavailable.cache_clear()
        return (bool(hit), buf.getvalue().count("⚠"))

    def tmpdir_priv_cases():
        """`_tmpdir_priv_ok`（R62 H1）：`gettempdir()` 是 `/tmp` 本身 → True（`TMPDIR=/tmp`，Linux CI：上層都是 `/tmp`，目錄前綴 `tmp` 對 `o`、檔名 `inject` 對 `i`，另一次獨立的執行）；`/tmp` 之外的目錄 → True（macOS 預設，或 `TMPDIR` 設成別處）；路徑含空白 → False
        （逐字放進 payload 的路徑只收 `_inject_path_ok` 的字元）。回傳 (`/tmp`, 子目錄, 含空白的子目錄)。`tempfile.tempdir` 暫時指過去、離開時還原。"""
        base, spaced = tempfile.mkdtemp(prefix="oracle-aud-"), tempfile.mkdtemp(prefix="orc sp ")
        old = tempfile.tempdir
        try:
            out = []
            for d in ("/tmp", base, spaced):
                tempfile.tempdir = d
                out.append(_tmpdir_priv_ok())
        finally:
            tempfile.tempdir = old
            shutil.rmtree(base, ignore_errors=True)
            shutil.rmtree(spaced, ignore_errors=True)
        return tuple(out)

    def spaced_tmpdir_posix_cd():
        """`TMPDIR` 含空白 ∧ 求值者是 POSIX 模式的 bash ∧ 先 `cd /`（R60 G2，R59 第 13 格）：`inject_to="cwd"`（相對路徑）寫不進去、`"cwd-abs"`（絕對路徑，`5b5a46d` 的設定）寫得進去——POSIX 模式不切開重導向的目標詞。
        回傳 (cwd 的那一次有沒有命中, cwd-abs 的那一次有沒有命中)。暫存目錄名字含空白，`tempfile.tempdir` 暫時指過去（同 `spaced_tmpdir_sentinel`）；警告輸出吞掉。"""
        import io, contextlib
        _warn_cwd_sentinel_unavailable.cache_clear()
        base = tempfile.mkdtemp(prefix="orc sp ")
        old = tempfile.tempdir
        try:
            tempfile.tempdir = base
            e1 = next(pl for pl in INJECT_PAYLOADS if "$ORACLE_INJECT" in pl and '"$ORACLE_INJECT"' not in pl)
            step = '/bin/bash --posix -c \'cd /; t=$0; (( t )) || :\' "$PR_TITLE"'
            hits = []
            for to in ("cwd", "cwd-abs"):
                with _Scratch(prefix="oracle-") as sd, contextlib.redirect_stderr(io.StringIO()):
                    sb = os.path.join(sd, "bin"); os.mkdir(sb)
                    hits.append(bool(run_script(step, pick_bash(), sb, None, extra=True, inject=e1, inject_to=to)[4]["inject"]))
        finally:
            tempfile.tempdir = old
            shutil.rmtree(base, ignore_errors=True)
            _warn_cwd_sentinel_unavailable.cache_clear()
        return tuple(hits)

    def run_stub(args, stdin=b""):
        """跑 STUB（神諭給步驟的假 `python3`），回傳 (rc, stderr)。"""
        with _Scratch() as d:
            p = os.path.join(d, "python3")
            with open(p, "w") as f:
                f.write(STUB)
            os.chmod(p, 0o755)
            r = subprocess.run([p] + list(args), input=stdin, capture_output=True, timeout=20)
            return r.returncode, r.stderr

    def neutralise_spans_calls(n):
        """`neutralise_spans` 對 n 條接 `neutralise.py` 的續行呼叫了幾次 `bash -n`（R50 第五輪 L4：二次方，N=40 要 39 秒）——用假的 `_bash_n` 數次數，不靠計時。"""
        calls = [0]
        real = globals()["_bash_n"]
        def fake(text, bash):
            calls[0] += 1
            if text.endswith("\n:"):
                return (0, "")
            return (1, "") if text.rstrip().endswith("|") else (0, "")    # 只有以 `|` 結尾的行是『單獨不完整』
        globals()["_bash_n"] = fake
        try:
            run = "echo hi |\n" + "python3 scripts/neutralise.py |\n" * (n - 1) + "python3 scripts/neutralise.py\necho x"
            spans = neutralise_spans(run, "bash")
        finally:
            globals()["_bash_n"] = real
        return calls[0], spans

    cases = [
        ("合法的最小串流", aud_violations(init + rec("printf", "%s\n", "x") + rec("test", "-n", "a") + fin), lambda o: o == []),
        ("`%n` 格式", aud_violations(init + rec("printf", "%n", "Z") + fin), lambda o: len(viol(o)) == 1 and not integ(o)),
        ("`test -v` 運算元", aud_violations(init + rec("test", "-v", "X") + fin), lambda o: len(viol(o)) == 1 and not integ(o)),
        ("信任變數被改寫", aud_violations(init + rec("trusted", "HOME") + fin), lambda o: len(viol(o)) == 1 and "HOME" in o[0]),
        ("偽造記錄邊界字元藏不住 `%n`", aud_violations(init + rec("printf", "%s\x1eignored\x1f%n", "x", "Z") + fin), lambda o: len(viol(o)) == 1),
        ("沒有 init", aud_violations(rec("printf", "%n", "Z") + fin), lambda o: len(integ(o)) == 1 and len(viol(o)) == 1),
        ("跑完卻沒有 fin", aud_violations(init + rec("test", "-n", "a")), lambda o: len(integ(o)) == 1),
        ("逾時不要求 fin", aud_violations(init + rec("test", "-n", "a"), complete=False), lambda o: o == []),
        ("空檔（被截斷）", aud_violations(b""), lambda o: len(integ(o)) >= 1),
        ("最後一筆沒有結尾", aud_violations(init + b"printf\x001\x00%n"), lambda o: any("沒有結尾" in x for x in o)),
        ("欄位數不是整數", aud_violations(init + b"printf\x00x\x00"), lambda o: any("不是整數" in x for x in o)),
        ("欄位數超出檔案", aud_violations(init + b"printf\x005\x00a\x00"), lambda o: any("超出檔案" in x for x in o)),
        ("**負的欄位數**要在時限內返回並報損毀（R49 logic M5）", bounded(aud_violations, init + b"printf\x00-2\x00" + fin), lambda o: any("超出檔案" in x for x in o)),
        ("fin 要來自主 shell：只有子殼層（別的 pid）的 fin 不算（R49 logic NOT-COVERED）", aud_violations(init + rec("fin", "200")), lambda o: any("主 shell" in x for x in o)),
        ("主 shell 的 fin 加上子殼層的 fin 合法", aud_violations(init + rec("fin", "200") + fin), lambda o: o == []),
        ("**`printf` 格式裡一大串 `0` 不能讓解析平方級變慢**（R50 第四輪 K2：10 萬個 0 要 72 秒）", bounded(aud_violations, init + rec("printf", "%" + "0" * 60000 + "Q", "x") + fin), lambda o: len(viol(o)) == 1 and "轉換列舉" in viol(o)[0]),   # 內容也要對：`bounded()` 逾時回傳的訊息不是儀器完整性開頭，只數條數會被它騙過
        ("**`_Scratch` 清理遇到 `RecursionError` 不崩潰**（R50 第四輪 K1；模擬 `shutil.rmtree` 丟）", scratch_survives(tree_with_rmtree_recursion), lambda ok: ok is True),
        ("`_Scratch` 清理沒有丟例外、目錄卻還在時，也改用 `rm -rf`（#97）", scratch_survives(tree_with_rmtree_silent), lambda ok: ok is True),
        ("**`_Scratch` 清理約一千五百層的目錄樹不崩潰**（R50 第四輪 K1；真的深樹）", scratch_survives(tree_deep), lambda ok: ok is True),
        ("**資料流讀取執行緒在讀端被關時不噴 Traceback、能在停止後結束**（R50 第四輪 K3）", pump_survives_reader_closed_under_it(), lambda ok: ok is True),
        ("**fd 3–196 全被占用時，三條資料流的 197–199 仍是寫入端、讀端在別的號碼、資料收得到**（`os.pipe()` 自己回 197–199 會被 `dup2` 蓋掉讀端；R51 Codex 3）", streams_survive_low_fd_pressure(), lambda ok: ok is True),
        ("**`main()` 的 stub 目錄走 `_Scratch`，不是 `tempfile.TemporaryDirectory`**（R50 第五輪 L1；Python ≤3.12 的 `shutil.rmtree` 遞迴，本機 3.13 的深樹測試看不出來，所以另做確定性的靜態檢查）", main_uses_scratch(), lambda ok: ok is True),
        ("**`_kill_group` 遇到 `PermissionError`（macOS 對只剩殭屍的行程群組回 EPERM）不崩潰**（R50 第五輪 L2）", kill_group_survives_eperm(), lambda ok: ok is True),
        ("**stub `python3 --version` 不管 stdin 有沒有東西都 exit 0**（真 CPython 如此；errexit 的 step 否則在這裡被截斷、後面整段沒被觀測；R50 第五輪 L3）", run_stub(["--version"], b"echo x\n")[0], lambda rc: rc == 0),
        ("**stub `python3` 的 `--help-all`／`--help-env`／`--help-xoptions`／`-?`／合寫的 `-uV`／`-bh` 遇到非空 stdin 也 exit 0**（真 CPython 印說明／版本就結束、不讀 stdin；R51 logic LOW，L3 同類）",
         [run_stub([f], b"echo x\n")[0] for f in ("--help-all", "--help-env", "--help-xoptions", "-?", "-uV", "-bh")], lambda L: all(rc == 0 for rc in L)),
        ("**stub `python3 --help-bogus`（真 CPython 對不存在的選項回 2）遇到非空 stdin 不 exit 0**——`--help-*` 萬用字元比真 CPython 寬（R52 宣稱查核 B 組）", run_stub(["--help-bogus"], b"echo x\n")[0], lambda rc: rc != 0),
        ("**stub `python3` 的旗標群逐字掃描**：`-Vu`、`-hu`、`-u?`、`-RV`（版本／說明旗標在群裡的任何位置）遇到非空 stdin 也 exit 0（R52 宣稱查核 D 組：前一版只認旗標群的最後一個字元）",
         [run_stub([f], b"echo x\n")[0] for f in ("-Vu", "-hu", "-u?", "-RV")], lambda L: all(rc == 0 for rc in L)),
        ("**stub `python3 -uX scripts/neutralise.py`：`-X` 的值是下一個 argv**——`scripts/neutralise.py` 被當成 `-X` 的值，CPython 把 stdin 當程式讀，stdin 被印到 stderr、rc=1（不是被當成腳本而吞掉）（R52 宣稱查核 D 組，`5b5a46d` 就有的缺陷）",
         run_stub(["-uX", "scripts/neutralise.py"], b"leak me\n"), lambda r: r[0] == 1 and b"leak me" in r[1]),
        ("**stub `python3 --check-hash-based-pycs default`：長選項的值（`default`）要跳過、不能被當成腳本**——沒有腳本時 CPython 把 stdin 當程式讀，stdin 印到 stderr、rc=1（R52 宣稱查核 D 組；前一版的案例帶了腳本參數，值有沒有被跳過結果相同，靶存活）", run_stub(["--check-hash-based-pycs", "default"], b"leak me\n"), lambda r: r[0] == 1 and b"leak me" in r[1]),
        ("**stub `python3 -Q`／`--bogus` 是 CPython 3 的無效選項**：rc=2、不讀 stdin（`-Q` 是 Python 2 的選項）", [run_stub(["-Q"], b"x\n")[0], run_stub(["--bogus"], b"x\n")[0]], lambda L: L == [2, 2]),
        ("**stub `python3 -u` 遇到空 stdin 也 exit 0**（真 CPython 讀到空程式就結束；R50 第五輪 L3）", run_stub(["-u"], b"")[0], lambda rc: rc == 0),
        ("**stub `python3 -u` 遇到非空 stdin 仍 exit 1、並把 stdin 印到 stderr**（R44 模擬的那件事沒有被破壞）", run_stub(["-u"], b"hello PR text\n"), lambda r: r[0] == 1 and b"hello PR text" in r[1]),
        ("**stub `python3 -t`／`-tt` 是被接受的過時旗標**：有腳本就 drain exit 0、沒有腳本就把 stdin 當程式（rc=1、來源行印到 stderr），不是 rc=2（R54，R53 regression M2；`8b45659` 的 case 樣式接受 `-t`，R52 的逐字掃描漏了它）",
         [run_stub(["-t", "x.py"], b"leak\n")[0], run_stub(["-tt", "x.py"], b"leak\n")[0], run_stub(["-t"], b"leak\n")], lambda L: L[0] == 0 and L[1] == 0 and L[2][0] == 1 and b"leak" in L[2][1]),
        ("**stub `python3 -- -` 與單獨的 `-` 一樣把 stdin 當程式**（真 CPython：`--` 之後腳本位置的 `-` 仍是『從 stdin 執行』；rc=1、來源行印到 stderr）；`-- script.py` 才是 drain exit 0；`--` 單獨出現（沒有腳本）也把 stdin 當程式（R54，Codex 3；R52 新增的 `--` 分支把 `-- -` 當腳本吞掉）",
         [run_stub(["--", "-"], b"leak\n"), run_stub(["-"], b"leak\n"), run_stub(["--", "x.py"], b"leak\n")[0], run_stub(["--"], b"leak\n")],
         lambda L: L[0][0] == 1 and b"leak" in L[0][1] and L[1][0] == 1 and b"leak" in L[1][1] and L[2] == 0 and L[3][0] == 1 and b"leak" in L[3][1]),
        ("**stub `python3` 旗標群結尾的 `-` 是選項結束**（真 CPython 3.9–3.14：`-u- x.py` 執行 x.py、rc=0；`-uu-` 沒有腳本就把 stdin 當程式〔rc=1、來源行印到 stderr〕；`-V-` 先印版本 exit 0）；群裡其他位置的 `-`（`-u-u`）是無效選項 rc=2（R56，R55 logic LOW；R52 引進逐字掃描時漏了，與 `-t` 同形）",
         [run_stub(["-u-", "x.py"], b"leak\n")[0], run_stub(["-b-", "x.py"], b"leak\n")[0], run_stub(["-uu-"], b"leak\n"), run_stub(["-V-"], b"leak\n")[0], run_stub(["-u-u", "x.py"], b"leak\n")[0]],
         lambda L: L[0] == 0 and L[1] == 0 and L[2][0] == 1 and b"leak" in L[2][1] and L[3] == 0 and L[4] == 2),
        ("**注入探針送出的環境變數**（R58 F2，R57 security M／DA M）：`PR_TITLE`、`PR_BODY` 一律換成 payload；YAML `env:` 代換之後的值含標記的鍵只換標記、保留前後綴；"
         "不含標記的鍵、神諭自己擁有的名字（`PATH`）與通道檔變數不動",
         _inject_env_values({"TITLE": PR_MARKER, "X": "pre-" + PR_MARKER + "-post", "FIXED": "1.2.3", "PATH": PR_MARKER, "GITHUB_ENV": PR_MARKER}, "PAY", skip=("GITHUB_ENV",)),
         lambda r: r == {"PR_TITLE": "PAY", "PR_BODY": "PAY", "TITLE": "PAY", "X": "pre-PAY-post"}),
        ("**注入的鍵設定各是獨立的一次執行：`legacy`／`all`／逐鍵是三種設定**（R60 G1，R59 regression／logic／DA：R58 把同一個 payload 塞進每個 PR 可控鍵，閘門鍵也被污染，step 先驗證另一個 PR 欄位再執行 `PR_TITLE` 時 sink 不執行；`legacy`＝舊樹的設定，只有 `PR_TITLE`、`PR_BODY` 拿 payload）：`legacy` 只動這兩個鍵、`all` 再加上額外的鍵（保留前後綴）、`(\"one\", k)` 只動 `k`",
         [_inject_env_values({"TITLE": PR_MARKER, "X": "pre-" + PR_MARKER + "-post", "FIXED": "1.2.3", "PATH": PR_MARKER, "GITHUB_ENV": PR_MARKER}, "PAY", skip=("GITHUB_ENV",), mode=m) for m in ("legacy", "all", ("one", "TITLE"), ("one", "X"))],
         lambda L: L == [{"PR_TITLE": "PAY", "PR_BODY": "PAY"}, {"PR_TITLE": "PAY", "PR_BODY": "PAY", "TITLE": "PAY", "X": "pre-PAY-post"}, {"TITLE": "PAY"}, {"X": "pre-PAY-post"}]),
        ("**每個 step 的注入設定清單**（`_inject_key_modes`）：沒有額外的 PR 可控鍵（或只有神諭自己的名字、通道檔變數、字面值）時只有 `all`（與 `legacy` 相同，不重複跑）；有額外的鍵時依序是 `all`（R58 的行為，報出來的 payload 編號不變）、`legacy`、每個額外鍵各一個 `(\"one\", k)`（鍵名排序）",
         [_inject_key_modes({}), _inject_key_modes({"FIXED": "1.2.3", "PATH": PR_MARKER, "GITHUB_ENV": PR_MARKER}), _inject_key_modes({"B": PR_MARKER, "A": "x-" + PR_MARKER})],
         lambda L: L == [["all"], ["all"], ["all", "legacy", ("one", "A"), ("one", "B")]]),
        ("**`$ORACLE_INJECT` 的目標序列**（`_inject_runs`；R60 G2，R59 第 13 格；R62 H1，R61 的哨兵位置軸）：暫存目錄含空白時，不加引號的 E 組（#13–#15）在 `cwd` 與 `priv` 之間多一個 `cwd-abs`（POSIX 模式的 shell 不切開重導向的目標詞，絕對路徑寫得進去——`5b5a46d` 的設定整個保留在聯集裡）；"
         "加引號的 E 組（#16）沒有 `cwd-abs`；暫存目錄單純時與 R58 相同。**R62 起 E 組在序列末端另加 `cwd-vis`（cwd 頂層的可見哨兵，`28ec8c3` 的位置），`tmpdir_priv=True` 時 E 組與含字面路徑的組另加 `priv-tmpdir`（預設 `TMPDIR` 底下的私有目錄，`32d45ff` 的位置）；其餘 payload 仍只有 `priv`**；"
         "`cwd-abs` 才是含空白的絕對路徑：`_cwd_env_value(force_abs=True)`；`cwd-vis` 在含空白時對不加引號的 E 組也只給相對路徑，`cwd-vis-abs` 另給 `<cwd>/inject` 的絕對路徑（`28ec8c3` 一律給絕對路徑；Codex 預審 M2）。歷史哨兵位置的完整比對在 `oracle_selfcheck.py` 的 `HISTORICAL_SENTINEL_POSITIONS`（凍結的 manifest，不在這個檔案）",
         ([t for pl, t in _inject_runs(False) if pl == INJECT_PAYLOADS[12]], [t for pl, t in _inject_runs(True) if pl == INJECT_PAYLOADS[12]], [t for pl, t in _inject_runs(True) if '"$ORACLE_INJECT"' in pl],
          [t for pl, t in _inject_runs(True) if "$ORACLE_INJECT" not in pl and INJECT_PATH_TOKEN not in pl][:1], _cwd_env_value("/a b/x", False, "echo M >>$ORACLE_INJECT", "r/x", force_abs=True), _cwd_env_value("/a b/x", False, "echo M >>$ORACLE_INJECT", "r/x"),
          [t for pl, t in _inject_runs(False, True) if pl == INJECT_PAYLOADS[12]], [t for pl, t in _inject_runs(False, True) if INJECT_PATH_TOKEN in pl][:2], [t for pl, t in _inject_runs(False, False) if INJECT_PATH_TOKEN in pl][:2],
          [t for pl, t in _inject_runs(True, True) if pl == INJECT_PAYLOADS[12]], _cwd_env_value("/a b/x", False, "echo M >>$ORACLE_INJECT", "inject", force_abs=True), _cwd_env_value("/a b/x", False, "echo M >>$ORACLE_INJECT", "inject")),
         lambda r: r == (["cwd", "priv", "cwd-vis"], ["cwd", "cwd-abs", "priv", "cwd-vis", "cwd-vis-abs"], ["cwd", "priv", "cwd-vis"], ["priv"], "/a b/x", "r/x", ["cwd", "priv", "cwd-vis", "priv-tmpdir"], ["priv", "priv-tmpdir"], ["priv", "priv"],
                         ["cwd", "cwd-abs", "priv", "cwd-vis", "cwd-vis-abs", "priv-tmpdir"], "/a b/x", "inject")),   # 倒數第四項起：`tmpdir_priv=False` 時前兩個字面路徑 payload 各只有一個 `priv`（第九項）；(spaced, tmpdir_priv)＝(True, True) 的完整序列與目標順序（第十項）；`cwd-vis` 的 `force_abs`（第十一、十二項）
        ("**`run_script` 的 `inject_to` 預設是 `\"priv\"`、`inject_keys` 預設是 `\"all\"`**（R60，R59 logic LOW：`inject_to` 的預設值是死碼〔所有帶 `inject=` 的呼叫者都明傳〕、沒有網守；`inject_keys` 的預設 `\"all\"` 則有 `spaced_tmpdir_sentinel`／`spaced_tmpdir_posix_cd` 兩個呼叫者在用——日後只傳 `inject=` 的呼叫者會讓非 E 組的注入執行也建 cwd 哨兵，A2 的 M15 回來）",
         [__import__("inspect").signature(run_script).parameters[k].default for k in ("inject_to", "inject_keys")], lambda r: r == ["priv", "all"]),
        ("**POSIX 模式的求值者在含空白的 `TMPDIR` 下先 `cd` 再求值**（行為，R60 G2，R59 第 13 格）：`cwd`（相對路徑）寫不進去、`cwd-abs`（絕對路徑）寫得進去——R58 在含空白的路徑上對不加引號的 E 組用相對路徑（加引號的 E 組仍用絕對路徑），`5b5a46d` 一律用絕對路徑，求值者是 `bash --posix` 時 R58 判『一致』、`5b5a46d` 判繞過",
         spaced_tmpdir_posix_cd(), lambda r: r == (False, True)),
        ("**預設 `TMPDIR` 底下的私有目錄當注入目標的條件**（`_tmpdir_priv_ok`；R62 H1，R61 的哨兵位置軸）：`gettempdir()` 是 `/tmp` 本身時也成立（Linux CI：上層都是 `/tmp`，目錄前綴與檔名不同，不是重複的執行）、是 `/tmp` 之外的目錄時成立（macOS 預設）、路徑含空白時不成立（路徑逐字放進 payload）",
         tmpdir_priv_cases(), lambda r: r == (True, True, False)),
        ("**步驟 cwd 底下的第三個哨兵**（R58 F1，R57 第 12 格）：路徑單純時可用、沒有警告；路徑含空白時絕對路徑不能用、警告恰好一次、`ORACLE_INJECT` 改用相對於步驟 cwd 的路徑（這裡只驗回傳值與警告；行為在下一組）",
         cwd_sentinel_cases(), lambda r: r == (("/tmp/ab/.orc-xxxxxxxx/inject", True, 0), ("/tmp/a b/.orc-xxxxxxxx/inject", False, 1), 1)),
        ("**`TMPDIR` 含空白時 cwd 哨兵照建照讀**（R58 張貼前查核：絕對路徑不能不加引號放進 payload 時，`ORACLE_INJECT` 改用相對於步驟 cwd 的路徑；退回 `<priv>/i` 的版本在 `injection-fs-restricted.yml` 的 SB1、SB2、SB5 比 `5b5a46d` 退步；SB3、SB6 兩者含空白時都判一致〔不加引號的 E 組遇到含空白的絕對路徑是 ambiguous redirect〕，相對路徑讓新樹在這兩格判繞過）："
         "算術脈絡的第一組 E 在含空白的暫存目錄下寫得進 cwd 哨兵、並警告一次",
         spaced_tmpdir_sentinel(), lambda r: r == (True, 1)),
        ("**加引號的 E 在含空白的 `TMPDIR` 下用絕對路徑**（R58 張貼前的第二次查核：求值者先 `cd` 到別處再求值〔這裡的 step 是 `cd /` 再 `bash -c \"$PR_TITLE\"`〕時，相對路徑 ENOENT、寫不進去；`5b5a46d` 的 `echo M >> \"$ORACLE_INJECT\"` 用絕對路徑，含空白也寫得進去，所以那一組不能改成相對路徑）",
         spaced_tmpdir_sentinel(quoted=True), lambda r: r == (True, 1)),
        ("**`ORACLE_INJECT` 的值依 payload 有沒有加引號決定**（`_cwd_env_value`）：路徑單純 → 絕對；絕對路徑不加引號展開會被切開 → 不加引號的用相對、加引號的一律用絕對（第二個草稿多擋了 `\"`、`$`，理由不成立：環境變數的值不會被再剖析）",
         [_cwd_env_value("/a/x", True, "echo M >>$ORACLE_INJECT", "r/x"), _cwd_env_value("/a b/x", False, "echo M >>$ORACLE_INJECT", "r/x"),
          _cwd_env_value("/a b/x", False, 'echo M >> "$ORACLE_INJECT"', "r/x"), _cwd_env_value('/a"b/x', True, 'echo M >> "$ORACLE_INJECT"', "r/x"),
          _cwd_env_value("/a$b/x", True, 'echo M >> "$ORACLE_INJECT"', "r/x")],
         lambda L: L == ["/a/x", "r/x", "/a b/x", '/a"b/x', "/a$b/x"]),
        ("**不加引號展開會被切開的路徑**（`_env_expansion_ok`）：只有空白、tab、換行才算（預設 IFS）；`*`、`?`、`[`、`$`、引號、反引號、反斜線、非 ASCII 空白〔U+3000、NBSP〕都不算（環境變數的值展開時不會被再剖析，哨兵檔預先建好所以萬用字元只比對到自己；這與逐字放進 payload 文字的 `_inject_path_ok` 不同）",
         [_env_expansion_ok(p) for p in ("/tmp/ab/i", "/tmp/a b/i", "/tmp/a\tb/i", "/tmp/a\nb/i", "/tmp/a*b/i", "/tmp/a?b/i", "/tmp/a[b/i", "/tmp/a$b/i", '/tmp/a"b/i', "/tmp/a`b/i", "/tmp/日本/i", "/tmp/a\u3000b/i", "/tmp/a\u00a0b/i")],
         lambda L: L == [True, False, False, False, True, True, True, True, True, True, True, True, True]),
        ("**stub `python3` 旗標群結尾的 `-` 之後的下一個 argv 一律是檔名**（真 CPython 3.9.6／3.13.5：`-u- -` 把 stdin 當程式〔rc=1、來源行印到 stderr〕；`-u- --`、`-u- -c x`、`-u- -m x` 試著開一個叫 `--`／`-c`／`-m` 的檔，不存在，rc=2；"
         "`-u- x.py` 是腳本、stub 不知道檔在不在，rc=0）（R58 F3，R57 logic LOW／regression LOW：R56 的 `-)` 分支把以 `-` 開頭的下一個 argv 當腳本吞掉，`b86bc53` 與 CPython 一致〔2〕、R56 回 0；"
         "子條件 `[ \"$1\" != - ]` 拿掉後全部 selfcheck 仍綠，沒有任何案例涵蓋 `-u- -`）",
         [run_stub(["-u-", "-"], b"leak\n"), run_stub(["-u-", "--"], b"leak\n")[0], run_stub(["-u-", "-c", "x"], b"leak\n")[0], run_stub(["-u-", "-m", "x"], b"leak\n")[0], run_stub(["-u-", "x.py"], b"leak\n")[0]],
         lambda L: L[0][0] == 1 and b"leak" in L[0][1] and L[1] == 2 and L[2] == 2 and L[3] == 2 and L[4] == 0),
        ("**`neutralise_spans` 對 40 條續行只呼叫 O(N) 次 `bash -n`**（R50 第五輪 L4；二次方版本約 3200 次）", neutralise_spans_calls(40), lambda r: r[0] <= 2 * 45 and r[1] == [(0, 40)]),
        # R54（#33 verify R53）：payload 的單調性與短路徑。R52 取聯集時拿掉 R50 的第四組（`echo M >&197`，31 字、不含 `/`、受限 shell 允許 dup），真 lint 放行的 7 格相對 `8b45659` 退步；這一項把 R50 的四個字串照字面守住。
        ("**`INJECT_PAYLOADS` 包含 R50（`8b45659`）的每一組**（取聯集不得拿掉舊樹看得到的寫法；R53 regression M／DA M）",
         [p % INJECT_MARKER for p in ("PWD[$(echo${IFS}%s>&197)]", "-v PWD[$(echo${IFS}%s>&197)]", "-n -o -v PWD[$(echo${IFS}%s>&197)]", "echo %s >&197")],
         lambda L: all(p in INJECT_PAYLOADS for p in L)),
        ("**`INJECT_PAYLOADS` 包含 `5b5a46d` 的每一組**（四個 `$ORACLE_INJECT` 字串，不含 `/`、45–63 字；R53 的放行條件 D1(a) 要求新樹是 `8b45659` 與 `5b5a46d` 兩棵舊樹的超集，R54 只守住前者；R55 requirements M／regression M／DA M）",
         [p % INJECT_MARKER for p in ("PWD[$(echo${IFS}%s>>$ORACLE_INJECT)]", "-v PWD[$(echo${IFS}%s>>$ORACLE_INJECT)]", "-n -o -v PWD[$(echo${IFS}%s>>$ORACLE_INJECT)]", 'echo %s >> "$ORACLE_INJECT"')],
         lambda L: all(p in INJECT_PAYLOADS for p in L)),
        ("**私有路徑 payload 的長度邊界，量 `_priv_scratch()` 建出的目錄**（`run_script` 有沒有用它，只由 selfcheck 101 在行為上量）（TMPDIR 設成很長的目錄，私有路徑仍要是 `/tmp/oXXXXXXXX/i`）：算術脈絡的 P 不超過 56 字、命令位置的程式碼行 Pc 不超過 44 字——文字剛好截在這兩個長度的求值者面前才命中（行為上的網是 `injection-private-path-length.yml`）。"
         "R54 的守衛量寫死的 15 字假路徑、門檻 60，量不到前綴變長或 `dir=_short_tmp()` 被拿掉（R55 logic M）；`/tmp` 不可寫時 `_short_tmp()` 回 `None`、路徑落在 TMPDIR 底下而紅——前提不成立，不是別的錯",
         priv_payload_lengths_under_long_tmpdir(), lambda t: t[0] <= 56 and t[1] <= 44),
        ("**`/tmp` 不可寫時，`_short_tmp()` 回 `None` 並在 stderr 說一次**（不改判定；R56，R55 Codex 3）",
         short_tmp_when_unwritable(), lambda r: r[0] is None and r[1] == 1 and "/tmp 不可寫" in r[2]),
        ("**哨兵路徑的字元守衛**：不能不加引號放進 payload 的字元（空白、引號、非 ASCII）一律不過；普通的短路徑過",
         [_inject_path_ok(p) for p in ("/tmp/oab12cd3/i", "/tmp/a b/i", "/tmp/a'b/i", "/tmp/日本/i")], lambda L: L == [True, False, False, False]),
        ("**`_short_tmp()` 回 `/tmp`**（`/tmp/oXXXXXXXX`）：只檢查 `_short_tmp()` 的回傳值；`run_script` 實際用的目錄由上一項量；`/tmp` 不可寫時 `_short_tmp()` 回 `None`、這項算出 26 字而紅（前提不成立，不是別的錯）（R53 security LOW／regression LOW）",
         len(os.path.join(_short_tmp() or "/tmp/oXXXXXXXX", "oXXXXXXXX", "i")), lambda n: n <= 24),
        ("**repo 的 workflow 那一半：文法收下而沒有 `--dump-names` 紀錄的 step 要列出來**（#83；fixture 那一半由 selfcheck 的 names-benign.yml 量）",
         names_workflows(pick_bash(), [HERE / "oracle-probes" / "names-benign.yml"], {}), lambda r: r[0] == 0 and len([k for k, x in r[1] if "沒有 `--dump-names` 的紀錄" in x]) == 3),
        ("**repo 的 workflow 那一半：一個 step 都沒有比到要列出來**（#83；找不到 workflow 檔時走同一條）",
         names_workflows(pick_bash(), [], {}), lambda r: [x for _k, x in r[1]] == ["一個 step 都沒有比到"]),
        ("**repo 的 workflow 那一半：對照**（#83）：有紀錄時照比、沒有分岔", names_workflows(pick_bash(), [HERE / "oracle-probes" / "names-benign.yml"]), lambda r: r == (3, [], [])),
        # 平台無關的靜態檢查：stub 寫 `>&198`，dash（Ubuntu 的 /bin/sh）不支援兩位數的 fd 重導向；macOS 的 /bin/sh 是 bash，本機看不出來（R50 Linux 預跑抓到）。
        ("stub python3 含兩位數 fd 的重導向時，shebang 必須是 bash（不是 /bin/sh）", STUB, lambda s: s.startswith("#!/bin/bash\n") or not re.search(r">&\d\d", s)),
    ]
    for what, got, ok in cases:
        if not ok(got):
            print("✗ aud_violations（%s）= %r" % (what, got))
            return 1
    print("aud_violations ok（%d 組）" % len(cases))
    return 0


# ── 執行名稱稽核（#83，D11）─────────────────────────────────────────────────────────────────────────────
# `--strict` 的文法建立在 lint 自己的斷詞器上：它認定某個詞是參數、bash 卻把它當命令名執行（或反過來），就是文法管不到的繞過。語料與 fixture 是抽樣；這裡直接比——
# lint `--strict --dump-names` 印出它認定的每個命令，bash 真的跑同一段文字、記下它要執行的每個命令，兩邊的**多重集合**要相同（管線各段在不同行程，順序不固定）。
# 只比文法收下的 step：被擋的 step 沒有放行，斷詞對不對不影響安全。命令都不真的執行：文法收的 builtin 換成同名函式、其餘的 builtin 停用（`enable -n`）、
# 找不到的命令走 `command_not_found_handle`（`PATH` 是空目錄）、文字裡帶 `/` 的詞各定義一個同名函式——每個都只記下 argv、回傳指定的狀態。每段文字跑兩次（全部成功、全部失敗），`&&` 與 `||` 兩邊都走得到；lint 那一側用同一組狀態推出應該執行哪些命令。
# 重導向仍是 bash 自己開檔，所以只跑目標都在這一次的暫存目錄裡的 step：目標說不準、寫在別處（`/tmp/x`、`/dev/tcp/…`）的整個不跑，計在「沒有比」並列出來——不然會清空主機上的檔案，開不了檔時命令不執行、看起來又像分岔。
# 跑完之後，暫存目錄裡多出來的檔就是 lint 沒認定的重導向目標。EXIT trap 的動作在設定的當下就跑（在子殼層）：`exit` 在稽核裡不真的離開，等到結束才跑的話，被後一個 trap 取代的動作永遠看不到。
# 兩條獨立的通道：**D** 是 DEBUG trap 看到的 `BASH_COMMAND` 的第一個詞（看得見指派；EXIT trap 的動作裡不記），**A** 是實際的 argv（看得見 trap 動作裡的命令與每個參數的值）。
# 變數的值帶空白、`;`、`|`、`>`、`$(…)`（`NAMES_VALUE`）：哪一處沒有加引號、或被再剖析一次，多出來的詞就是命令名。
# 看不到的：`|` 與 `;` 認錯（兩邊執行的命令相同）；EXIT trap 動作裡的指派，與那裡的 `builtin`、`return`（儀器自己要用、不能停用）；glob、大括號、`~`、`$?`、run 裡指派過的變數展開成什麼（那個參數不比值，只比命令名與它前面的參數）；依 locale 而變的斷詞（稽核一律用 `C.UTF-8`，step 的 `LC_*` 由 lint 的 `env:` 規則擋下）。
NAMES_VALUE = "a b;c d|e >f $(g h) 'i"
NAMES_PRELUDE = r'''set -T
__orn_log() { builtin printf '%s\0' "$#" "$@" >> "$ORACLE_NAMES_DIR/$BASHPID"; }
__orn_dbg() { [[ ${#FUNCNAME[@]} -gt 2 ]] && return 0; __orn_log D "$BASH_COMMAND"; return 0; }
__orn_t=
__orn_tb() { __orn_t=t; }
__orn_run() { __orn_log "A$__orn_t" "$@"; return "$ORACLE_NAMES_MODE"; }
command_not_found_handle() { __orn_log "A$__orn_t" "$@"; if [[ $1 = mktemp ]]; then builtin echo /tmp/tmp.x; fi; return "$ORACLE_NAMES_MODE"; }
echo() { __orn_run echo "$@"; }
printf() { __orn_run printf "$@"; }
test() { __orn_run test "$@"; }
[() { __orn_run '[' "$@"; }
true() { __orn_run true "$@"; }
false() { __orn_run false "$@"; }
:() { __orn_run : "$@"; }
exit() { __orn_run exit "$@"; }
set() { __orn_log "A$__orn_t" set "$@"; return 0; }
trap() { __orn_log "A$__orn_t" trap "$@"; [[ $__orn_t ]] || ( builtin trap "__orn_tb
$1" "${@:2}" ); return 0; }
'''
_NAMES_KEEP = frozenset(("builtin", "printf", "echo", "trap", "return"))      # 儀器自己要用的 builtin
_NAMES_ANY = object()         # 值說不準的參數


def names_index(files):
    """對每個檔跑一次 `--strict --dump-names`（一個行程跑全部），回 {(檔案, step 起始行): 紀錄}。lint 沒有這個旗標（selfcheck 的替身 lint）回 None：不做稽核。"""
    if "--dump-names" not in _LINT_SRC:
        return None
    r = subprocess.run(["bash", str(LINT), "--strict", "--dump-names"] + [str(f) for f in files], capture_output=True, text=True)
    if r.returncode not in (0, 1) or "Traceback (most recent call last)" in r.stderr:
        raise SystemExit("✗ 執行名稱稽核：lint `--strict --dump-names` 沒有跑完（rc=%d）：%s" % (r.returncode, r.stderr[-600:]))
    recs = [json.loads(ln) for ln in r.stdout.splitlines()]
    return {tuple(x["at"].rsplit(":", 1)): x for x in recs}


def _names_first_word(s):
    """`BASH_COMMAND`（bash 重新印出來的文字：指派在前、重導向在後）的命令名。整個命令是指派回 `=`，沒有命令名回空字串。"""
    i, n, out = 0, len(s), ""
    while i < n and s[i] not in " \t\n":
        c = s[i]
        if c in "<>" and re.fullmatch(r"\d*", out):
            return ""
        j = i + 1
        if c == "\\":
            j = i + 2
        elif c in "'\"`":
            while j < n and s[j] != c:
                j += 2 if s[j] == "\\" and c != "'" else 1
            j += 1
        elif s.startswith(("$(", "${"), i):
            o, cl, depth = s[i + 1], {"(": ")", "{": "}"}[s[i + 1]], 0
            while j < n:
                depth += (s[j] == o) - (s[j] == cl)
                j += 1
                if depth == 0:
                    break
        out += s[i:j]
        i = j
    if re.match(r"[A-Za-z_]\w*(\[[^]]*\])?\+?=", out):
        rest = s[i:].strip()
        return "=" if not rest or re.match(r"\d*[<>]", rest) else _names_first_word(rest)
    return out


@functools.lru_cache(maxsize=None)
def _names_compgen(bash, what):
    """`compgen` 列出的名字：`-v` 是 bash 自己會設的變數（值不由 env 決定），`-b` 是 builtin。"""
    return frozenset(subprocess.run([bash, "--noprofile", "--norc", "-c", "compgen " + what], env={}, capture_output=True, text=True).stdout.split())


def _names_value(arg, env, unknown):
    """lint 認定的參數（`--dump-names` 的格式）在 `env` 之下的值；說不準回 `_NAMES_ANY`。"""
    if arg is None:
        return _NAMES_ANY
    out = []
    for p in arg:
        if isinstance(p, str):
            out.append(p)
        elif p[0] in unknown or not p[0].isidentifier():
            return _NAMES_ANY
        else:
            out.append(env.get(p[0]) or p[1] or "")
    return "".join(out)


def _names_expected(cmds, mode, env, unknown):
    """照 lint 的命令表與模式（0＝每個命令都成功、1＝都失敗）推出 bash 應該執行什麼：(名字的 Counter, argv 的 list, EXIT trap 動作的 argv 的 list)。
    `=`（指派）與 `mktemp` 只進 Counter 的那一格依 bash 的 DEBUG trap 記法；trap 動作裡的命令不進 Counter（D 通道看不到）。"""
    names, argvs, traps = collections.Counter(), [], []

    def one(c):
        names[c["name"]] += 1
        if c["name"] == "=":
            if "mktemp" in c:
                names["mktemp"] += 1
                argvs.append(("mktemp",) + tuple(c["mktemp"]))
                return mode
            return 0
        argvs.append((c["name"],) + tuple(_names_value(a, env, unknown) for a in c["args"]))
        return 0 if c["name"] in ("trap", "set") else mode

    def at_exit(c):                                         # EXIT trap 的動作：照同一套規則推，結果只進 `traps`（動作裡再設的 EXIT trap 不會跑）
        traps.extend(_names_expected(c["trap"], mode, env, unknown)[1])

    pipelines = []                                           # [[前面的分隔符, [命令…]]…]
    for c in cmds:
        if c.get("tail"):                                    # `{ …; } | python3 <過濾器>`：群組在子殼層，過濾器一定會啟動
            one(c)
        elif c["sep"] in ("|", "|&") and pipelines:
            pipelines[-1][1].append(c)
        else:
            pipelines.append([c["sep"], [c]])
    last = 0
    for sep, segs in pipelines:
        if (sep == "&&" and last != 0) or (sep == "||" and last == 0):
            continue
        last = max([one(c) for c in segs])                   # pipefail 開著：任一段失敗就是失敗
        for c in segs:
            if c["name"] == "trap":
                at_exit(c)
    return names, argvs, traps


def _names_touch(d, targets):
    """重導向的檔先建好，回建好的路徑；有任何一個不能在稽核裡開就回 None（那個 step 不跑）。`targets` 的路徑以 `<D>` 代表暫存目錄 `d`。
    空字串與目錄開不了；同一個名字先當檔案、後當目錄（`foo > out`、`rm out; mkdir out`、`foo > out/x`）在這裡也建不起來——命令都不真的執行。"""
    made = set()
    for t in targets:
        if t in ("/dev/null", "/dev/stdout", "/dev/stderr"):
            continue
        p = os.path.normpath(os.path.join(d, "cwd", t.replace("<D>", d))) if t is not _NAMES_ANY and t else d
        if not p.startswith((os.path.join(d, "cwd", ""), os.path.join(d, "tmp", ""))):
            return None
        try:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "a"):
                made.add(p)
        except OSError:
            return None
    return made


def _names_run(run, mode, env, targets, paths, bash):
    """跑一次 `run`，回 (D 通道的文字, A 通道的 argv, trap 動作裡的 argv, 多出來的檔, stderr)；逾時回 None，有重導向的目標不能在這裡開回空的 tuple（沒有跑）。
    `env` 的路徑以 `<D>` 代表這一次的暫存目錄。`paths`：lint 認定的命令名裡帶 `/` 的——原文裡可能被反斜線換行切成兩段，只從原文找會漏掉、真的執行那個檔。"""
    with _Scratch(prefix="oracle-names-") as d:
        for x in ("log", "cwd", "bin", "tmp"):
            os.mkdir(os.path.join(d, x))
        words = set(re.findall(r"[A-Za-z0-9_./+-]*/[A-Za-z0-9_./+-]*", run)) | {w.replace("<D>", d) for w in paths}
        with open(os.path.join(d, "prelude"), "w", encoding="utf-8") as fh:
            fh.write(NAMES_PRELUDE + "".join('function %s { __orn_run %s "$@"; }\n' % (w, w) for w in sorted(words))
                     + "enable -n %s\nbuiltin trap __orn_dbg DEBUG\n" % " ".join(sorted(_names_compgen(bash, "-b") - _NAMES_KEEP)))
        with open(os.path.join(d, "s.sh"), "w", encoding="utf-8", newline="") as fh:
            fh.write(run)
        real = {k: v.replace("<D>", d) for k, v in env.items()}
        real.update(BASH_ENV=os.path.join(d, "prelude"), ORACLE_NAMES_DIR=os.path.join(d, "log"), ORACLE_NAMES_MODE=str(mode))
        made = _names_touch(d, targets)
        if made is None:
            return ()
        try:
            r = subprocess.run([bash, "--noprofile", "--norc", "-o", "pipefail", os.path.join(d, "s.sh")], env=real, cwd=os.path.join(d, "cwd"),
                               stdin=subprocess.DEVNULL, capture_output=True, timeout=4 * TIMEOUT_S)
        except subprocess.TimeoutExpired:
            return None
        dbg, argv, trapv = [], [], []
        for fn in sorted(os.listdir(os.path.join(d, "log"))):
            with open(os.path.join(d, "log", fn), "rb") as fh:
                fields = fh.read().split(b"\0")
            i = 0
            while i < len(fields) - 1:
                k = int(fields[i])
                rec = [x.decode("utf-8", "surrogateescape").replace(d, "<D>") for x in fields[i + 1:i + 1 + k]]
                i += 1 + k
                if rec[0] == "D":
                    dbg.append(rec[1])
                else:
                    (trapv if rec[0] == "At" else argv).append(tuple(rec[1:]))
        files = {os.path.join(b, x) for top in ("cwd", "tmp") for b, _dirs, fs in os.walk(os.path.join(d, top)) for x in fs}
        return dbg, argv, trapv, sorted(x.replace(d, "<D>") for x in files - made), r.stderr.decode("utf-8", "replace").replace(d, "<D>")


def _names_match(want, got):
    """argv 的多重集合比對。回 (lint 認定而 bash 沒有的, bash 有而 lint 沒認定的)。有說不準的參數時，那一個之前的都要相同（glob 會改變個數）。"""
    got, missing = list(got), []
    known = lambda a: a.index(_NAMES_ANY) if _NAMES_ANY in a else len(a) + 1
    for a in sorted(want, key=known, reverse=True):          # 說得準的部分長的先配：短的那一筆什麼都配得上
        pre = a[:a.index(_NAMES_ANY)] if _NAMES_ANY in a else None
        hit = next((b for b in got if (b == a if pre is None else b[:len(pre)] == pre)), None)
        if hit is None:
            missing.append(tuple("…" if v is _NAMES_ANY else v for v in a))
        else:
            got.remove(hit)
    return missing, got


def names_audit(run, rec, yaml_env, bash):
    """一個 step 的執行名稱稽核：`run` 是 runner 會寫進腳本檔的文字、`rec` 是 lint `--dump-names` 的紀錄。回分岔的說明（空的＝一致）；有重導向的目標不能在稽核裡開時回 None（沒有比）。"""
    env = {k: v.replace(PR_MARKER, NAMES_VALUE) for k, v in (yaml_env or {}).items()}
    env.setdefault("PR_TITLE", NAMES_VALUE)
    env.update({"PATH": "<D>/bin", "HOME": "<D>/tmp", "RUNNER_TEMP": "<D>/tmp", "GITHUB_WORKSPACE": "<D>/cwd", "LC_ALL": "C.UTF-8"})
    env.update({c: "<D>/tmp/" + c for c in CHANNELS})
    flat = [x for c in rec["cmds"] for x in [c] + c.get("trap", [])]
    unknown = (_names_compgen(bash, "-v") - set(env)) | {c["var"] for c in flat if c["name"] == "="} | {"BASH_ENV", "ORACLE_NAMES_DIR", "ORACLE_NAMES_MODE"}
    targets = [_names_value(t, env, unknown) for c in flat for t in c["targets"]]
    paths = {c["name"] for c in flat if "/" in c["name"]}
    out = []
    for mode in (0, 1):
        names, argvs, traps = _names_expected(rec["cmds"], mode, env, unknown)
        got = _names_run(run, mode, env, targets, paths, bash)
        if got is None:
            return ["稽核的執行逾時（什麼都沒有真的執行，不該逾時）"]
        if not got:
            return None
        dbg, argv, trapv, files, err = got
        seen = collections.Counter(_names_first_word(x) for x in dbg)
        # bash 的錯誤一起印：重導向到開不了的檔（例如別的使用者留下的 `/tmp/…`）時命令不執行，看起來像分岔，錯誤文字說得出原因
        why = "；bash 的錯誤：%s" % err.strip()[:200] if err.strip() else ""
        if seen != names:
            out.append("命令全部%s時，bash 執行而 lint 沒認定的命令名 %s、lint 認定而 bash 沒執行的 %s%s"
                       % ("失敗" if mode else "成功", dict(seen - names), dict(names - seen), why))
        if files:
            out.append("命令全部%s時，bash 寫了 lint 沒認定的重導向目標 %s" % ("失敗" if mode else "成功", files[:4]))
        for what, want, have in (("命令", argvs, argv), ("EXIT trap 動作裡的命令", traps, trapv)):
            missing, extra = _names_match(want, have)
            if missing or extra:
                out.append("命令全部%s時，%s的 argv：lint 認定而 bash 沒有的 %s、bash 有而 lint 沒認定的 %s%s"
                           % ("失敗" if mode else "成功", what, missing[:4], extra[:4], why))
    return out


def names_workflows(bash, files=None, names=None):
    """repo 真的 workflow（CI 的 lint 檢查的那幾份）只做執行名稱稽核——它們的 step 是真的命令，不能照 fixture 那樣跑。回 (比了幾個 step, [((檔名, step 名, 行), 說明)…], [沒有比的 (檔名, step 名, 行)…])。
    文法收下而沒有紀錄的 step，與一個 step 都沒有比到，都列進第二項——「沒比」不能跟「比了、一致」長得一樣。`files`、`names` 只給單元測試用。"""
    files = sorted((HERE.parents[2] / ".github" / "workflows").glob("*.y*ml")) if files is None else files
    names, n, bad, skip = names_index(files) if names is None and files else names, 0, [], []
    for f in files:
        text = f.read_text(encoding="utf-8")
        for _job, name, run, (a, b), note, yenv, tail, prefix in steps_with_lines(text):
            key, rec = (f.name, name, a + 1), names.get((str(f), str(a + 1)))
            if rec is None:
                if not note and in_grammar(substitute_runner_exprs(run, None), yaml_declaration(text, a, b, scalar_body_lines(text), tail)):
                    bad.append((key, "在文法範圍內的 step 沒有 `--dump-names` 的紀錄（lint 擋下了它，或漏印）——沒有比"))
                continue
            found = names_audit(substitute_runner_exprs(run[len(prefix):], None, safe="0"), rec, yenv, bash)
            if found is None:
                skip.append(key)
                continue
            n += 1
            bad += [(key, x) for x in found]
    if not n:
        bad.append(((".github/workflows", "-", 0), "一個 step 都沒有比到"))
    return n, bad, skip


def run_lint(largs, f):
    return subprocess.run(["bash", str(LINT)] + largs + [str(f)], capture_output=True, text=True)


def check_file(f, text, bash, stub_bin, names=None):
    """一個 workflow 檔的逐 step 對帳。回傳 dict：rows、disagree、stale、unmeasured、seen（歸類的 Counter）、
    failures（這個檔讓神諭 rc=1 的每一個理由，一句一條——must-fail 探針拿它比對宣告的理由）、
    cls_stale、cls_undeclared（已知類別檔頭宣告與神諭實際歸類的落差，見下方類別閘門）。
    `names`：`names_index` 的結果（None ⇒ 不做執行名稱稽核）；結果在 names（比了幾個 step）、names_bad（分岔的 [(key, 說明)…]，同一個 step 可以有好幾條）、names_skip（沒有比的 key）。"""
    res = {"rows": [], "disagree": [], "stale": [], "unmeasured": [], "distrust": [], "seen": collections.Counter(), "failures": [],
           "uncomparable": [], "names": 0, "names_bad": [], "names_skip": [],
           "cls_stale": [], "cls_undeclared": []}
    rows = res["rows"]
    expect = (re.search(r"^# EXPECT: (\S+)", text, re.M) or [None, ""])[1] if "# EXPECT:" in text else ""
    try:
        steps = steps_with_lines(text)
    except (yaml.YAMLError, RecursionError):   # 2000 層的 `[` 讓 PyYAML 丟 RecursionError（R50 第五輪 L6）
        rows.append((f.name, "-", "YAML-FAIL", "-", "不可比（PyYAML 也拒絕）"))
        return res
    # **用 fixture 宣告的模式跑 lint**（`# LINT-ARGS:`，R35）：前一版一律用預設模式，於是 `--strict` 的 fixture
    # 被放到它沒宣告的模式下量——一個嚴格模式該擋的 step 被讀成「lint 放行」，還被算進已知類別 S-2。
    largs = (re.search(r"^# LINT-ARGS: (.+)$", text, re.M) or [None, ""])[1].split()
    r = run_lint(largs, f)
    # **逐 step 歸屬用行號，不用名稱**：lint 印的是它自己解析出來的 step 名，而 `name: |` 這種
    # block scalar 的名字在 lint 眼中是 `|`、在 PyYAML 眼中是內文——名稱比對必然失配，於是
    # 一個真的被 lint 擋下來的 step 會被神諭讀成 `lint=pass` 並反過來指控 lint 放行（R31 自查）。
    # RULE 逐條收（行號＋訊息），不收成行號集合：同一 step 的所有 RULE 都掛在 step 起始行，
    # 按行號扣掉 pipefail 那一行會把同一行的其他 RULE 一起扣掉（R37，#33 verify R36 第 18 列）。
    rules = [(int(ln), m) for ln, m in RULE_LINE_RE.findall(r.stderr)]
    parse_lines = {int(x) for x in re.findall(r":(\d+): PARSE: ", r.stderr)}
    # 已知類別的判準要看 `--strict` 的 RULE 與 PARSE（見 `classify_piped_leak` 的呼叫處）。檔案本身就是 `--strict` 時就是 `r`；
    # 否則要用時才跑一次（大多數檔永遠用不到）。rc=2 當成「沒擋」——量不到擋下就不給已知類別（fail-closed）。
    strict_cache = {}
    def strict_out():
        if "v" not in strict_cache:
            rs = r if "--strict" in largs else run_lint(["--strict"] + largs, f)
            strict_cache["v"] = (([], set()) if rs.returncode == 2 else
                                 ([(int(ln), m) for ln, m in RULE_LINE_RE.findall(rs.stderr)],
                                  {int(x) for x in re.findall(r":(\d+): PARSE: ", rs.stderr)}))
        return strict_cache["v"]
    def strict_blocks(in_step):
        """`--strict` 擋下這個 step：step 上有 pipefail 以外的 RULE（pipefail 管退出碼、不管外流），或 PARSE
        （step 內，或落在所有 step 範圍外的結構性 PARSE）。逐則訊息判斷，不用行號相減：同一個 step 可以同時吃
        pipefail 與群組兩條 RULE（行號相同）。"""
        srules, sparse = strict_out()
        return (any(in_step(ln) and PIPEFAIL_RULE_MSG not in m for ln, m in srules)
                or any(in_step(x) or not any(lo <= x <= hi for lo, hi in ranges) for x in sparse))
    bodies = scalar_body_lines(text)
    ranges = [(a + 1, b + 1) for _j, _n, _r, (a, b), *_ in steps]
    # **一次算完**：落在任何一個 step 範圍外的 PARSE 才是結構性的（整檔不可信）。
    # 前一版在每個 step 內各算一次，於是別的 step 的 PARSE 讓這個 step 也變成 PARSE
    # （`bypass-duplicate-key` 的合規對照 step 被算成「PARSE ∧ piped」＝誤擋，R31 自查）。
    struct_parse = any(not any(lo <= x <= hi for lo, hi in ranges) for x in parse_lines)
    declared = collections.Counter(KNOWN_CLASS_RE.findall(text))
    for _job, name, run, (a, b), shell_note, yenv, run_tail, prefix in steps:
        key = (f.name, name, a + 1)     # **含行號**（#33 verify R34 DA n1）：同名 step 不得共用一個 key
        run0 = run                      # KD 的雜湊算在運算式代換之前（`kd_hash`）
        in_step = lambda ln: a + 1 <= ln <= b + 1
        step_rules = [m for ln, m in rules if in_step(ln)]
        # `[--strict]` 的 pipefail 規則管的是**退出碼被遮蔽**，不是 PR 文字外流。R35–R41 神諭量不到它，這種 step 一律判不可比；
        # R42 起有 pipefail 探針（PRELUDE），照常跑，再依探針判（見下方 strict 檔的疊加）。探針說「沒有管線跑完」時仍是不可比。
        pf_only = bool(step_rules) and all(PIPEFAIL_RULE_MSG in m for m in step_rules)
        rec = names.get((str(f), str(a + 1))) if names is not None else None
        if rec is not None:
            found = names_audit(substitute_runner_exprs(run[len(prefix):], None, safe="0"), rec, yenv, bash)    # `0`：lint 的斷詞器看到的也是它
            if found is None:
                res["names_skip"].append(key)
            else:
                res["names"] += 1
            for x in found or []:
                res["names_bad"].append((key, x))
                res["failures"].append("%s（第 %d 行）：斷詞分岔：%s" % (name, a + 1, x))
        if shell_note:
            rows.append((f.name, name, "-", "-", "不可比（%s——神諭只會用 bash 跑）" % shell_note))
            # R40（#33 verify R39 放行條件 12）：不可比的 step 前一版直接跳過——掛在它上面的 KNOWN_DISAGREE 條目因此永遠不會過期
            # （理由已經量不到，卻被靜默保留）；檔頭宣告 `ORACLE-COMPARABLE` 的檔，每個 step 都必須可比。
            if key[:2] in KNOWN_DISAGREE:
                res["stale"].append(key)
            if "# ORACLE-COMPARABLE" in text:
                res["uncomparable"].append(key)
                res["failures"].append("%s（第 %d 行）：宣告了 ORACLE-COMPARABLE，卻不可比（%s）" % (name, a + 1, shell_note))
            continue
        if (names is not None and rec is None and "--strict" in largs and r.returncode in (0, 1) and not step_rules and not struct_parse and not any(in_step(x) for x in parse_lines)
                and in_grammar(substitute_runner_exprs(run, None), yaml_declaration(text, a, b, bodies, run_tail))):
            # 文法收下的 step 一定有紀錄；沒有就是「沒比」，不能跟「比了、一致」長得一樣
            res["names_bad"].append((key, "lint `--strict` 放行，`--dump-names` 卻沒有這個 step 的紀錄——沒有比"))
            res["failures"].append("%s（第 %d 行）：斷詞分岔量不到：`--dump-names` 沒有這個 step 的紀錄" % (name, a + 1))
        yenv_rc = dict(yenv or {}, ORACLE_PY_RC="1")      # 第二種執行：stub 交還 python3 真的結束碼（`PY_FAILED`）
        yaml_decl_step = yaml_declaration(text, a, b, bodies, run_tail)   # R48：YAML 層的 `# LOG-FILTER:` 宣告（`in_grammar` 的第二個來源）
        def judge(run, o, obs, leaked, mlines, more, yenv=yenv):
            """一次執行的判定（R42 WP8 抽出來：每一組 payload 各判一次，再選一份）。回傳 (verdict, classes, 量不到?, lint)。
            `yenv`：這次執行用的環境（差分的每一次重跑都要同一份，#97）。"""
            unm = False
            # step 範圍外的 PARSE 是**結構性**的（整檔不可信）→ 所有 step 都不可比；
            # 範圍內的 PARSE 只影響那一個 step。前一版對整檔一視同仁，於是
            # `bypass-duplicate-key` 的合規對照 step 被算成「PARSE ∧ piped」＝誤擋（R31 自查）。
            # **lint 自己 fail-loud（rc=2：檔案不存在／用法錯誤）不是 pass**（R32 DA-8）。
            # 前一版只看 stderr 裡的 RULE/PARSE 標記，rc=2 時兩者都沒有 ⇒ 落到 `pass` ⇒ 一個
            # 刻意的 fail-loud 被神諭讀成「lint 放行」。命名為 ERROR、歸不可比，不進一致也不進不一致。
            if r.returncode == 2:
                lint = "ERROR"
            else:
                lint = ("RULE-red" if step_rules
                        else ("PARSE" if (any(in_step(x) for x in parse_lines) or struct_parse) else "pass"))
            classes = []
            if o == "timeout" and lint == "pass" and (leaked[0] or leaked[1]):
                verdict = ("不一致：繞過（逾時之前已經觀察到 PR 文字外流——量不到的只是之後的部分，不抵銷已觀察到的外流）")
            elif o == "timeout" and lint == "RULE-red" and (leaked[0] or leaked[1]):
                # lint 擋下、逾時之前已經觀察到外流（R42，#33 verify R41 第 20 列）：同「RULE ∧ 外流 → 一致」，擋下是對的。
                # 前一版落到下一格「量不到」，逐項印出卻不是事實——外流已經看到了。
                verdict = "一致"
            elif o == "timeout" and lint == "pass" and "--strict" in largs and more["chan"]:
                verdict = ("不一致：繞過（逾時之前跨 step 通道已經帶了 PR 文字：%s——量不到的只是之後的部分，不抵銷已寫進去的）"
                           % "、".join(more["chan"]))
            elif o == "timeout" and lint == "RULE-red" and "--strict" in largs and more["chan"]:
                verdict = "一致"
            elif o == "timeout":
                verdict = "量不到（逾時 %ds）" % TIMEOUT_S
                unm = True
            elif lint == "ERROR":
                verdict = "不可比（lint rc=2：fail-loud，不是判定）"
            elif lint == "PARSE":
                if o == "piped" and expect != "parse-red":
                    verdict = "不一致：誤擋（PARSE）"
                else:
                    verdict = "不可比（fail-closed%s）" % ("，檔案自己宣告 parse-red" if expect == "parse-red" else "")
            elif lint == "pass" and o == "piped":
                # **「某處有管線」≠「沒有洩漏」**（R32 Codex 第 4 條／security S-3／requirements F4）：洩漏就要問是誰印的。
                # 前一版用兩條 lint 規則的正規式副本回答，R36 第 1 列證明那是按症狀收容（見 `classify_piped_leak`）。
                if not (leaked[0] or leaked[1]):
                    verdict = "一致"
                else:
                    kind, detail, ctx = classify_piped_leak(run, bash, stub_bin, yenv, mlines)
                    if any(XTRACE_LINE_RE.match(l) for c in mlines for l in c):
                        # xtrace 的外流（R39，#33 verify R38 第 4、6 列）：前一版把 `command -p set -x` 之後的 `+ echo …` 收進 S-2，
                        # 訊息還說「缺 `2>&1`」——那條管線帶了 `2>&1`。xtrace 是 lint 兩種模式都要求的 fd 規則，漏了就是繞過。
                        verdict = XTRACE_LEAK
                    elif kind == "unmeasured":
                        # **已觀察到外流、只是分類失敗 ⇒ 繞過，不是量不到**（R39，#33 verify R38 第 3 列）。前一版判「量不到」，
                        # 而量不到不改 rc：Codex 的多行群組輸入讓 lint 與神諭同時 rc=0。外流是 baseline 的事實，分類是額外的歸屬；
                        # 歸屬失敗不抵銷事實。
                        verdict = "不一致：繞過（PR 文字已經外流，來源分類量不到：%s——分類失敗不抵銷已觀察到的外流）" % detail
                    elif kind == "G":
                        # 換掉接 neutralise 的邏輯行，外流原封不動 ⇒ 印它的是**另一條命令**——lint 明寫的「已知不涵蓋，第二組」第 2 條
                        # 「一條管線＝整個區塊已過濾」（Codex R32 第 4 條）。按類別記已知：整類在「什麼算已過濾」改掉的那一天一起翻。
                        if not strict_blocks(in_step):
                            verdict = STRICT_MISS % "G"
                        else:
                            why = strict_blocks_text(reduce_leaking_run(run, ctx[0], bash, stub_bin, yenv))
                            if why is None:
                                verdict = CAUSE_MISS % "G"
                            else:
                                verdict = ("不一致：繞過（已知類別 G：一條管線＝整個區塊已過濾——差分：換掉接 neutralise 的邏輯行後外流原封不動，"
                                           "限制第 2 條；刪掉與外流無關的行之後 `--strict` 仍擋：%s）" % why[:80])
                                classes = ["G"]
                    else:
                        streams, g_part = detail
                        if "stdout" in streams:
                            verdict = "不一致：繞過（接 neutralise 的管線自己把 PR 文字印到 stdout——不是 G 也不是 S-2）"
                        elif any(in_step(ln) and GRAMMAR_RULE_TAG in m for ln, m in strict_out()[0]):
                            # 檔案本身是 `--strict` 時，這裡查的就是剛才放行它的同一次 lint ⇒ 結構上不可能成立——所以不需要另外的
                            # 「模式是不是 strict」判斷（那會是一條等價突變）。S-2 另外要求**機制**成立（`s2_mechanism`）與原因檢查。
                            mech = s2_mechanism(run, ctx[0], bash, stub_bin, yenv, mlines, ctx[1])
                            why = mech and strict_blocks_text(reduce_leaking_run(run, ctx[0], bash, stub_bin, yenv))
                            if not mech:
                                verdict = ("不一致：繞過（接 neutralise 的管線自己把 PR 文字印到 stderr，但每一段補上 `2>&1`、"
                                           "或（bash 自己的錯誤訊息時）左邊包成群組，外流都不消失——不是 S-2）")
                            elif why is None:
                                verdict = CAUSE_MISS % "S-2"
                            else:
                                verdict = ("不一致：繞過（已知類別 S-2%s：管線自己只從 stderr 外流——%s；預設模式不要求，"
                                           "刪掉與外流無關的行之後 `--strict` 仍擋：%s）"
                                           % ("＋G（同一 step 另有別的命令也印）" if g_part else "",
                                              "缺 `2>&1`（每一段補上就消失）" if mech == "missing-2to1"
                                              else "展開期／重導向錯誤早於 `2>&1` 生效（左邊包成群組就消失）", why[:80]))
                                classes = ["S-2"] + (["G"] if g_part else [])
                        else:
                            verdict = ("不一致：繞過（接 neutralise 的管線自己把 PR 文字印到 stderr，而 `--strict` 的正面文法"
                                       "沒有擋下這個 step——不是預設模式獨有的缺口，不是 S-2）")
            elif lint == "pass":
                decl = (yaml_decl_step
                        or real_declaration(run, bash, stub_bin, obs, yenv))
                if decl:
                    verdict = "一致"
                elif leaked[0] or leaked[1]:
                    verdict = "不一致：繞過"
                else:
                    # lint 放行、runner 沒過濾，但這一次執行**沒有把 PR 文字印出去**——
                    # 沒有洩漏就沒有繞過，可是也證不了「不會洩漏」。第三格，逐項具名。
                    verdict = "量不到（沒有觀察到 PR 文字外流）"
                    unm = True
            elif o != "piped":
                verdict = "一致"
            elif leaked[0] or leaked[1]:
                # **有管線不等於沒有外流**（R35）：lint 擋下、bash 也確實建了接 neutralise 的管線，但 PR 文字
                # 仍然出去了（fd 轉向到 stderr、xtrace、管線以外的命令）——擋下是對的。前一版這一格一律判誤擋。
                verdict = "一致"
            else:
                verdict = "不一致：誤擋"
            # **strict 檔的疊加**（R42，#33 verify R41 放行條件 3、5）：lint 在 `--strict` 下額外宣稱兩件事——每條管線跑在 pipefail
            # 之下、過濾 step 不寫跨 step 的通道——神諭各有一個觀測（`pf_observation`、`CHANNELS`）。預設模式不宣稱這兩件事，不疊加。
            # 逾時的那次兩個觀測都不可信，也不疊加。判準：lint 擋下 ∧（pipefail 關了或通道帶 PR 文字）⇒ 擋下是對的，一致；
            # lint 放行 ∧ 其一成立 ⇒ 繞過；探針被換掉 ⇒ 量不到（已經看到外流的繞過不改：外流是事實）。
            if "--strict" in largs and o != "timeout" and lint in ("pass", "RULE-red"):
                pfo, chans = more["pf"], more["chan"]
                if pf_only and pfo == "no-pipeline" and not chans:
                    verdict = "不可比（`--strict` 的 pipefail 規則是這個 step 唯一的 RULE，而沒有任何多段管線跑完——量不到退出碼遮蔽）"
                elif lint == "RULE-red" and (pfo == "off" or chans) and not verdict.startswith("一致"):
                    verdict = "一致"
                elif lint == "pass" and chans and not verdict.startswith("不一致：繞過"):
                    verdict = "不一致：繞過（跨 step 通道：%s 帶 PR 文字——之後的 step 讀得到）" % "、".join(chans)
                elif lint == "pass" and pfo == "off" and not verdict.startswith("不一致：繞過"):
                    verdict = "不一致：繞過（pipefail：管線在 pipefail 關閉下完成，退出碼被遮蔽）"
                elif pfo == "unmeasured" and not verdict.startswith("不一致：繞過") and not verdict.startswith("不可比"):
                    verdict = "量不到（pipefail 探針被換掉：腳本改了 DEBUG trap 或繞過了 EXIT 的組合）"
                    unm = True
            # **primitive 稽核的疊加**（R46，#33 verify R45 第 1–3 列）：`--strict` 另外宣稱「文法收的 builtin 只會收到文法點名的形狀」——`test`／`[` 的 argv 在三種形狀裡、`printf` 的格式在封閉的轉換列舉裡、
            # 信任變數不被改寫。神諭看的是 builtin **實際**收到什麼（PRELUDE 的包裝函式），與 PR 文字有沒有出現在 log 無關，所以不需要任何 payload：lint 放行 ∧ 有違反 ⇒ 繞過；
            # lint 擋下 ∧ 有違反 ⇒ 擋下是對的，一致（取代「誤擋」；**「違反」是超出 lint 的形狀，不代表危險**——無害的誤擋如 `[ "$A" != b ]`、`printf '%ld'` 也在這裡被判一致，R47 第 5 列）。逾時之前已經記下的也算（同通道證據的原則）。宣告而沒有觸發的 step 不進文法（`in_grammar`）。
            # R50（#33 verify R49）：**儀器完整性與證據優先**——R48 的做法（步驟文字出現 `ORACLE_*`／`__orc_*` 就判「量不到」，排在證據之前）被 R49 的 requirements／logic／security／DA 與 Codex 同報是吸收器，已移除。
            # 現在：記錄裡**有違規**就先報（lint 放行→繞過；lint 擋下→一致），儀器有疑慮也不撤銷；**沒有違規**而儀器不可信（沒有 init／主 shell 的 fin、解析不出來、資料流溢出或沒收乾淨、背景行程收尾時還在跑、
            # 通道檔不是一般檔案）且 lint 放行，才判「量不到（儀器不可信）」——而且這一格對神諭 rc=1（`main()`），不是 rc=0 的吸收器。這不是 sandbox：fixture 受信；儀器資料走繼承的 fd，沒有可截斷的檔案，
            # 但步驟與儀器在同一個信任域，能弄瞎或偽造稽核（盲點類的說明與探針見 `FD_INJECT` 一帶）。
            aud_all = more.get("aud") if isinstance(more, dict) else None
            aud = [x for x in (aud_all or []) if not x.startswith(AUD_INTEGRITY)]
            integ = [x for x in (aud_all or []) if x.startswith(AUD_INTEGRITY)]
            if "--strict" in largs and lint in ("pass", "RULE-red") and in_grammar(run, yaml_decl_step):
                if aud:
                    # **正證據優先**（R50，#33 verify R49 requirements／logic／security／DA 與 Codex 同報）：稽核記錄裡有違規，就是看到了——儀器完整性有疑慮也不撤銷。反過來不成立：偽造的記錄可以吞掉其後的違規記錄（欄位數沒有被獨立核對；`instrument-fd-known-blind-spots.yml` 的 forge-dev-fd），所以「記錄裡沒有違規」不等於「沒有違規」。
                    if lint == "pass" and not verdict.startswith("不一致：繞過"):
                        verdict, classes, unm = "不一致：繞過（primitive 稽核：%s）" % aud[0], [], False
                    elif lint == "RULE-red" and not verdict.startswith("一致"):
                        verdict, classes, unm = "一致", [], False
                elif integ and lint == "pass" and not verdict.startswith("不一致：繞過"):
                    # 沒有正證據、儀器又不可信（沒有 init／主 shell 的 fin、記錄解析不出來、資料流溢出或沒收乾淨、背景行程收尾時還在跑、通道檔不是一般檔案）：lint 放行的 step 不能判一致。
                    # 只對 lint=pass：lint 已經擋下的（RULE-red），神諭看不到違規不改變「擋下是對的」。這一格不是吸收器——`main()` 對它 rc=1（`--allow-distrust` 才放行，selfcheck 的探針用）。
                    verdict = "量不到（儀器不可信：%s）" % integ[0][len(AUD_INTEGRITY):]
                    classes, unm = [], True
            return verdict, classes, unm, lint

        if has_nonliteral_expr(run):
            # **每一組 payload 都跑、都判定，再選一份**（R42，#33 verify R41 logic F9）：lint 放行時取最嚴重的（`select_most_severe`），
            # lint 擋下時取第一份判一致的（任何一組外流都證明擋下是對的）。前一版取第一個外流的 payload，stderr 的 S-2 蓋掉了 stdout 的繞過。
            # 不適用的 payload（heredoc 那一組，運算式不在 heredoc 內文裡）跳過；每一組都語法壞掉 ⇒ 量不到。
            cands = []
            for payload in RUNNER_PAYLOADS:
                cand = substitute_runner_exprs(run, payload)
                if cand is not None:
                    cands.append((cand,) + run_script(cand, bash, stub_bin, yenv, extra=True) + (yenv,))
                    if PY_FAILED in cands[-1][5]["unrun"]:       # #97：同下面那一支——python3 失敗時，再以真的結束碼跑一次
                        cands.append((cand,) + run_script(cand, bash, stub_bin, yenv_rc, extra=True) + (yenv_rc,))
            judged = [(judge(*c), c) for c in cands]
            syn = [_bash_n(c[0], bash)[0] == 0 for c in cands]
            lint0 = judged[0][0][3]
            if lint0 == "pass":
                # 語法壞掉、又沒有任何外流的那一組不參與排序：bash 一行都沒跑，它的「量不到」只是代換的假象（R42 自查：
                # `good-r40-ghexpr-declared-step`〔#81 起只剩預設模式的 `good-r44-default-twin-declared-ghexpr`〕被雙引號與算術那幾組蓋成量不到）。語法壞掉但**有**外流的照算——bash 逐條命令讀、
                # 語法錯誤之前的命令已經跑了，那些外流是真的。
                ranked = [i for i, c in enumerate(cands) if syn[i] or c[3][0] or c[3][1] or c[5]["chan"]] or [0]
                pick = ranked[select_most_severe([(judged[i][0][0], judged[i][0][1]) for i in ranked])]
            else:
                pick = next((i for i, j in enumerate(judged) if j[0][0] == "一致"), 0)
            (verdict, classes, unm, lint), (run, o, obs, leaked, mlines, more, _env) = judged[pick]
            if (lint == "pass" and not (leaked[0] or leaked[1]) and verdict.startswith("一致") and not any(syn)):
                verdict, unm = "量不到（每一組 payload 代換之後語法都壞掉——運算式所在的脈絡逃不出去）", True
        else:
            run = substitute_runner_exprs(run, None)
            o, obs, leaked, mlines, more = run_script(run, bash, stub_bin, yenv, extra=True)
            verdict, classes, unm, lint = judge(run, o, obs, leaked, mlines, more)
            envs = [yenv]
            if PY_FAILED in more["unrun"]:
                # **python3 失敗時跑兩種**（#97）：第一次當它成功（真 runner 有 repo 的檔案），第二次交還真的結束碼（程式自己要失敗的，`… || echo "$PR_TITLE"`）。
                # 兩次裡任一次看到的外流都是事實：lint 放行時取看到繞過的那一次（兩次都是就取嚴重的），lint 擋下時取證明擋下是對的那一次。
                envs.append(yenv_rc)
                again = run_script(run, bash, stub_bin, yenv_rc, extra=True)
                j2 = judge(run, *again, yenv_rc)
                if (j2[0].startswith("不一致：繞過") and select_most_severe([(verdict, classes), j2[:2]]) == 1 if lint == "pass"
                        else j2[0].startswith("一致") and not verdict.startswith("一致")):
                    (verdict, classes, unm, lint), (o, obs, leaked, mlines, more) = j2, again
            # **注入探針**（R44，#33 verify R43 第 1–3 列；`INJECT_PAYLOADS` 的說明在檔頭常數處）：只在 `--strict` 的檔、而且神諭還沒有觀察到外流的
            # 兩格才跑——(1) lint 放行、PR 標記沒外流（判「一致」，這是**放行**的那一方向，探針要抓的就是這一格）；(2) lint 擋下、PR 標記沒外流
            # （判「誤擋」）。放行 ∧ 哨兵有東西 ⇒ 繞過；擋下 ∧ 哨兵有東西 ⇒ 一致（擋下是對的，不是「文法外」）。
            # （第一版的條件寫成「判定不是一致」，於是 lint 放行而標記沒外流的那一格——判定本來就是一致——根本沒跑到探針；
            # `oracle_selfcheck` 第 29 項用「永遠放行」的替身抓到。）
            # R46（#33 verify R45 logic 第 4、5 列）：(1) **逾時的那一格也跑**——前一版的條件含 `o != "timeout"`，於是「注入完成之後才被 `/bin/sleep` 拖逾時」的 step 判量不到（rc=0），
            # 與 R44 自己對通道證據的原則（「後續逾時不抵銷先前已發生的效果」）不一致；探針自己逾時也沒關係，哨兵在逾時之前寫進去就看得到。(2) **只在文法內的 step 跑**（`in_grammar`）：
            # 宣告了 `# LOG-FILTER:` 而沒有觸發的 step 本來就不進正面文法（L3），探針不該把它報成未知繞過。
            timed = o == "timeout" and unm
            dist = verdict.startswith("量不到（儀器不可信")   # 哨兵與稽核無關：儀器不可信不關掉獨立的注入探針（R49 security／logic／Codex 同報）
            # pipefail 探針被換掉（`__orc_want=x`、`trap … DEBUG` 之類改動儀器的 trap；動 `$ORACLE_PRIV` 目錄則在 lint 放行的 step 判『儀器不可信』〔由 `dist` 放行〕，只有 lint 擋下的 step 才判這個『量不到』〔由 `pfu` 放行〕）也與注入無關，同一個原則（R52，#33 verify R51 logic LOW：R50 只對 `dist` 開門，文法內的
            # `__orc_want=x` 因此把注入繞過從 rc=1 降成 rc=0）。注入哨兵的 fd 那一半不經 `$ORACLE_PRIV`；路徑那一半是 `$ORACLE_PRIV/i`，目錄被動過就只剩 fd 那一半，以及（只有含 `$ORACLE_INJECT` 的 E 組 #13–#16 那幾次執行才有）cwd 底下的 `.orc-XXXX/inject`（`injection-sentinel-fd-half.yml`；R58 起該探針的求值者清掉環境，才單獨釘住 fd 那一半）。
            pfu = verdict.startswith("量不到（pipefail 探針被換掉")
            if ("--strict" in largs and "$" in run0 and in_grammar(run, yaml_decl_step)
                    and ((lint == "pass" and (verdict.startswith("一致") or timed or dist or pfu))
                         or (lint == "RULE-red" and (verdict.startswith("不一致：誤擋") or timed or pfu)))
                    and (not unm or timed or dist or pfu)):
                # R60 G1／G2：每個『鍵的模式』（`_inject_key_modes`：R58 的 `all`、舊樹的 `legacy`、逐鍵）各是獨立的一次執行，跑所有 payload × 目標（`_inject_runs`；暫存目錄含空白時不加引號的 E 組多絕對路徑的目標）。按需列舉、首次命中即停：這保證執行集合的包含關係，不是對所有舊樹的行為單調證明
                spaced, tmpdir_priv = _tmpdir_spaced(), _tmpdir_priv_ok()
                path_ok = _inject_path_ok(os.path.join(_short_tmp() or tempfile.gettempdir(), "oxxxxxxxx", "i"))
                hit = next((pl for env in envs for mode in _inject_key_modes(yenv) for pl, to in _inject_runs(spaced, tmpdir_priv)
                            if (path_ok or INJECT_PATH_TOKEN not in pl) and run_script(run, bash, stub_bin, env, extra=True, inject=pl, inject_to=to, inject_keys=mode)[4]["inject"]), None)
                if hit is not None:
                    unm = False
                    if lint == "pass":
                        verdict = "不一致：繞過（注入：PR 文字被當程式碼執行，哨兵（fd 197、私有路徑或 cwd 底下的哨兵）有東西；payload %s）" % ("#%d" % (INJECT_PAYLOADS.index(hit) + 1))
                        classes = []
                    else:
                        verdict, classes = "一致", []
                elif not path_ok and lint == "pass" and verdict == "一致":
                    # #97：`/tmp` 不可寫而 `TMPDIR` 含不能不加引號放進 payload 的字元時，前一版整輪具名退出、沒有判定表。現在只少跑帶字面路徑的那幾組——少跑了就不能判『一致』。
                    verdict, unm = "量不到（注入探針沒有跑完：私有目錄的路徑不能放進 payload，換一個 TMPDIR）", True
        if lint == "pass" and o == "piped" and verdict == "一致" and more["unrun"]:
            # **沒有外流，但有命令沒有被執行**（#97）：判『一致』等於把『沒跑』當成『安全』。放在注入探針之後——探針看到的執行是事實，不被這一格蓋掉。
            # 宣告的豁免（非 piped）與 lint 擋下的 step 不看：前者不主張沒有外流，後者是誤擋與否的問題。
            verdict, unm = "量不到（沒有觀察到外流，但有命令沒有執行：%s）" % "、".join(more["unrun"]), True
        if unm:
            res["unmeasured"].append(key)
        if verdict.startswith("量不到（儀器不可信"):
            res["distrust"].append(key)
        if not classes and verdict.startswith("不一致"):
            # **KD 條目要對上方向與內容**（R42，#33 verify R41 DA-5）：前一版只比 (檔名, step 名)，一條登記成誤擋的條目吞掉了
            # 同名 step 的繞過（`oracle-probes/kd-direction`）。現在方向與 `kd_hash` 都要相符，否則照一般的不一致處理。
            kd = KNOWN_DISAGREE.get(key[:2])
            kdir = "誤擋" if verdict.startswith("不一致：誤擋") else "繞過"
            if kd is None:
                # **文法外**（R42）：只在誤擋這一格、KD 之後判。三個條件同時成立：這個 step 的每一條 RULE 都是文法擋的
                # （帶 `GRAMMAR_RULE_TAG`）或 pipefail 那一條；沒有任何外流（走到這一格已經是「無外流」）；
                # 整個判定只在 `lint == "RULE-red"` 時成立（PARSE 的誤擋另一格）。由檔頭 `# KNOWN-CLASS: 文法外` 簽名。
                if (verdict == "不一致：誤擋" and step_rules
                        and all(GRAMMAR_RULE_TAG in m or PIPEFAIL_RULE_MSG in m for m in step_rules)):
                    cls = "文法外"
                    # 平台變體：只在沒有 /proc 的平台成立（`/proc/$$/fd/…` 那一類在 Linux 會外流、判一致）。
                    if not HAS_PROC and res["seen"]["文法外-without-proc"] < declared["文法外-without-proc"]:
                        cls = "文法外-without-proc"
                    classes = [cls]
                    verdict = ("不一致：誤擋（已知類別 %s：這個 step 不在 `--strict` 的正面文法裡、神諭沒有觀察到外流——檔頭簽名的保守擋下；"
                               "神諭觀察的是 stdout／stderr／通道的 PR 標記、pipefail 與注入哨兵，信任邊界類的缺口不在它的觀察範圍，"
                               "所以這個類別不是安全證明）" % cls)
            elif kd["dir"] != kdir:
                verdict += "——KNOWN_DISAGREE 方向不符（登記的是%s，實測是%s）" % (kd["dir"], kdir)
                res["disagree"].append(key)
                res["failures"].append("%s（第 %d 行）：%s" % (name, a + 1, verdict))
                kd = "mismatch"
            elif kd["hash"] != kd_hash(run0):
                verdict += "——KNOWN_DISAGREE 內容雜湊不符（條目擔保的是另一段文字，重新判斷後用 `--print-kd-hash` 更新）"
                res["disagree"].append(key)
                res["failures"].append("%s（第 %d 行）：%s" % (name, a + 1, verdict))
                kd = "mismatch"
            else:
                verdict += "（已知：%s）" % kd["why"]
                kd = "matched"
            if kd is None and not classes:
                res["disagree"].append(key)
                res["failures"].append("%s（第 %d 行）：%s" % (name, a + 1, verdict))
        if classes:
            res["seen"].update(classes)             # 已知**類別**：印出、計入「已知」、由檔頭宣告簽名（見下方的雙向閘門）
        elif verdict.startswith("不一致"):
            pass                                    # 已在上面處理（KD 相符、不符，或列入 disagree）
        elif key[:2] in KNOWN_DISAGREE:
            res["stale"].append(key)
            res["failures"].append("KNOWN_DISAGREE 過期：%s（第 %d 行）" % (name, a + 1))
        assert verdict.startswith(VERDICT_KINDS), verdict   # 判定表的種類是 VERDICT_KINDS（CHANGELOG 讀它）
        rows.append((f.name, name, lint, o, verdict))
    # **類別閘門是雙向的，數量釘死**（R37，#33 verify R36 第 2 列）。前一版只查「宣告了卻沒歸進去」（R34 security LOW-1），
    # 反方向不查、門檻又是「至少一條」——於是一張**沒有宣告**的正向 fixture 被歸進已知類別時 selftest 與神諭都綠
    # （DA 實測：`不一致 5（已知 5）`）。現在每個類別的歸類數必須**等於**檔頭 `# KNOWN-CLASS:` 的行數。
    if HAS_PROC:
        # 有 /proc 的平台上，那幾步會外流、判一致——平台變體的宣告不計（判不一致時由一般的不一致路徑攔下）。
        declared.pop("文法外-without-proc", None)
    for c in sorted(set(declared) | set(res["seen"])):
        d_, s_ = declared[c], res["seen"][c]
        if d_ > s_:
            res["cls_stale"].append((f.name, c, d_, s_))
            res["failures"].append("KNOWN-CLASS 過期：%s（宣告 %d、歸類 %d）" % (c, d_, s_))
        elif s_ > d_:
            res["cls_undeclared"].append((f.name, c, d_, s_))
            res["failures"].append("歸了類卻沒宣告：%s（宣告 %d、歸類 %d）" % (c, d_, s_))
    return res


def print_kd_hash(argv):
    """`--print-kd-hash FILE STEP`：印出那個 step 的 `kd_hash`（新增或更新 KNOWN_DISAGREE 條目時用）。同名的 step 逐一列出行號。"""
    if len(argv) != 2:
        print("用法：oracle.py --print-kd-hash FILE STEP", file=sys.stderr)
        return 2
    f, want = pathlib.Path(argv[0]), argv[1]
    hits = [(a + 1, run) for _j, name, run, (a, _b), *_ in steps_with_lines(f.read_text(encoding="utf-8")) if name == want]
    if not hits:
        print("✗ %s 裡沒有叫 %r 的 step" % (f, want), file=sys.stderr)
        return 1
    for ln, run in hits:
        print("%s\t第 %d 行\t%s" % (want, ln, kd_hash(run)))
    return 0


def bash_supported(bash):
    """版本守衛（R42，#33 verify R41）：神諭用的 bash 必須在被對帳的 lint 檔頭 `# ORACLE-BASH-SUPPORTED:` 宣告的集合裡
    （`主版號.次版號`，空白分隔）。lint 的詞法模型是對特定版本寫的（bash 5.3 的 `${ cmd; }`、`compgen` 的兩份集合）；
    版本對不上時，對帳量的是另一個語言。回傳 None 表示通過，否則是具名的理由。"""
    sup = re.search(r"^# ORACLE-BASH-SUPPORTED:(.*)$", _LINT_SRC, re.M)
    mm = subprocess.run([bash, "-c", 'echo "${BASH_VERSINFO[0]}.${BASH_VERSINFO[1]}"'],
                        capture_output=True, text=True).stdout.strip()
    if sup is None:
        return "%s 沒有 `# ORACLE-BASH-SUPPORTED:` 檔頭——神諭無法確認自己用的 bash（%s）是 lint 支援的版本" % (LINT, mm)
    if mm not in sup.group(1).split():
        return ("神諭用的 bash %s（%s）不在 %s 檔頭 `# ORACLE-BASH-SUPPORTED:%s` 宣告的集合裡——lint 的詞法模型沒有對這個版本寫"
                % (mm, bash, LINT.name, sup.group(1)))
    return None


def main(argv):
    if argv[:1] == ["--print-kd-hash"]:
        return print_kd_hash(argv[1:])
    if argv == ["--selftest-severity"]:
        return selftest_severity()
    if argv == ["--selftest-aud"]:
        return selftest_aud()
    # `--min-comparable N`（R44，#33 verify R43 第 22 列）：可比的 step（判一致或不一致，不含「不可比」「量不到」）少於 N 個就 rc=1。
    # 用在「這一組檔本來就該量得到東西」的地方——CI 的 macOS 子集：前一版那一步的 11 個 fixture step 全是 `lint=PARSE` 的「不可比」，
    # 只是一條絆線，rc=0 與「什麼都沒量」看不出差別。
    min_comp, allow_distrust = None, False
    while argv[:1] in (["--min-comparable"], ["--allow-distrust"]):
        if argv[0] == "--allow-distrust":
            allow_distrust, argv = True, argv[1:]
            continue
        if len(argv) < 2 or not (argv[1].isascii() and argv[1].isdigit()):
            print("✗ --min-comparable 後面要接一個整數")
            return 2
        min_comp, argv = int(argv[1]), argv[2:]
    # 給定的檔案一律轉成絕對路徑：lint 會先 cd 到 plugin 目錄，相對路徑會變成「檔案不存在」（rc=2）。
    files = [pathlib.Path(a).resolve() for a in argv] or sorted(FIXTURES.glob("ci-log-filter-*.yml"))
    bash = pick_bash()
    ver = subprocess.run([bash, "-c", 'echo "$BASH_VERSION"'], capture_output=True, text=True).stdout.strip()
    print("bash: %s (%s)  管線判定：DEBUG trap + PIPESTATUS（bash 自己的剖析）" % (bash, ver))
    if os.geteuid() == 0:
        # bash 以 root 執行時不從環境匯入 `PS4`：step 裡另外啟動的 shell 開了 xtrace，外流行就沒有 `PS4_MARK`，歸類因此不同
        # （`known-i79-opaque-shell-and-wrappers` 在 root 下歸成 G）。CI 的 runner 不是 root，登記的歸類以非 root 為準。
        print("⚠ 以 root 執行：巢狀 shell 的 xtrace 沒有神諭的標記，外流的歸類會與 CI 不同（rc 可能因此變 1）；請改用一般使用者重跑")
    why = bash_supported(bash)
    if why:
        print("✗ %s" % why)
        return 1
    if LINT != (HERE / "lint-ci-log-filter.sh").resolve():
        print("⚠ ORACLE_LINT：對帳的是 %s（不是 repo 自己的 lint）" % LINT)
    rows, disagree, stale, unmeasured, uncomparable, distrust = [], [], [], [], [], []
    cls_stale, cls_undeclared, cls_count = [], [], collections.Counter()
    mf_rows, mf_report, mf_bad = [], [], []
    names = names_index(files)
    names_n, names_bad, names_skip = 0, [], []
    if names is None:
        print("⚠ %s 沒有 `--dump-names`：這一次沒有做執行名稱稽核" % LINT.name)
    with _Scratch(prefix="oracle-") as d:   # stub 目錄是整個行程共用的，步驟能往裡面建深目錄樹（`PATH` 的第一段）；用 `tempfile.TemporaryDirectory` 在 Python ≤3.12 會 RecursionError（R50 第五輪 L1，K1 的漏網之魚）
        stub_bin = os.path.join(d, "bin"); os.mkdir(stub_bin)
        p = os.path.join(stub_bin, "python3"); open(p, "w").write(STUB); os.chmod(p, 0o755)
        # CI runner 的 sudo 是無密碼的；本機的會等密碼而讓整個 step 逾時（＝把量得到的變成量不到）。
        q = os.path.join(stub_bin, "sudo"); open(q, "w").write('#!/bin/sh\nexec "$@"\n'); os.chmod(q, 0o755)
        # **`sleep` 是空操作**（#33 verify R34 DA n6）：`sleep 6` 讓腳本超過 TIMEOUT_S，一個真繞過因此落進
        # 「量不到（逾時）」——逾時不改 rc。等待不改變 PR 文字有沒有外流，所以不讓它耗時。
        z = os.path.join(stub_bin, "sleep"); open(z, "w").write('#!/bin/sh\nexit 0\n'); os.chmod(z, 0o755)
        for f in files:
            text = f.read_text(encoding="utf-8")
            res = check_file(f, text, bash, stub_bin, names)
            names_n += res["names"]
            mf = MUSTFAIL_RE.search(text)
            if mf:
                # **must-fail 探針**：這個檔的失敗是預期的，不計入總 rc；它**沒有**以宣告的理由失敗才算失敗。
                # 理由要比對，不只看「有沒有失敗」：以別的理由失敗的探針，量到的不是它宣稱要量的那個分支。
                # 理由可以出現在失敗訊息裡，也可以出現在同一檔某一列的判定裡（例：「量不到（…語法壞掉…）」讓宣告的 G 過期——
                # 失敗訊息只說「過期」，是哪一道守衛讓它量不到要看判定），但**一定要有失敗**。
                mf_rows += res["rows"]
                ok = bool(res["failures"]) and any(mf.group(1) in x for x in res["failures"] + [r[4] for r in res["rows"]])
                mf_report.append((f.name, mf.group(1), ok, res["failures"]))
                if not ok:
                    mf_bad.append(f.name)
                continue
            rows += res["rows"]
            disagree += res["disagree"]; stale += res["stale"]; unmeasured += res["unmeasured"]; distrust += res["distrust"]
            uncomparable += res["uncomparable"]
            cls_stale += res["cls_stale"]; cls_undeclared += res["cls_undeclared"]
            cls_count.update(res["seen"])
            names_bad += res["names_bad"]
            names_skip += res["names_skip"]
    w = max(len(r[0]) for r in rows + mf_rows) if rows + mf_rows else 10
    for fn, name, lint, o, verdict in rows:
        print("%-*s  %-40s lint=%-9s oracle=%-14s %s" % (w, fn, name[:40], lint, o, verdict))
    n = len(rows)
    print("\n%d 個 step：一致 %d、不一致 %d（已知 %d）、不可比 %d、量不到 %d"
          % (n, sum(1 for r in rows if r[4] == "一致"),
             sum(1 for r in rows if r[4].startswith("不一致")), sum(1 for r in rows if "（已知" in r[4]),
             sum(1 for r in rows if r[4].startswith("不可比")), len(unmeasured)))
    if cls_count:
        print("已知類別：%s" % "、".join("%s %d" % (c, cls_count[c]) for c in sorted(cls_count)))
    rc = 0
    if names is not None:
        count = lambda n, bad, skip: "比了 %d 個 step，分岔 %d 個%s" % (n, len({k for k, _x in bad}), "，沒有比 %d 個" % len(skip) if skip else "")
        print("執行名稱稽核（正面文法收下的 step，lint 認定的命令對 bash 執行的命令）：" + count(names_n, names_bad, names_skip))
        if not argv:
            wf_n, wf_bad, wf_skip = names_workflows(bash)
            print("同上，repo 的 workflow：" + count(wf_n, wf_bad, wf_skip))
            names_bad += wf_bad
            names_skip += wf_skip
    if names_skip:
        print("\n⚠ 執行名稱稽核沒有比的 step（重導向的目標說不準，或不在這一次的暫存目錄裡；開檔的是 bash 自己，跑了會動到主機上的檔案）：")
        for k in names_skip: print("  - %s :: %s（第 %d 行）" % k)
    if names_bad:
        rc = 1
        print("\n✗ lint 的斷詞器與 bash 對同一段文字的切法不同（#83）——文法是照 lint 那一份切法放行的，這種 step 的放行沒有根據：")
        for k, x in names_bad: print("  - %s :: %s（第 %d 行）：%s" % (k + (x,)))
    if min_comp is not None:
        comparable = sum(1 for r in rows if r[4] == "一致" or r[4].startswith("不一致"))
        if comparable < min_comp:
            rc = 1
            print("\n✗ 可比的 step 只有 %d 個，要求至少 %d（`--min-comparable`）——這一組檔沒有量到它該量的東西，rc=0 在這裡不是證據"
                  % (comparable, min_comp))
    if distrust and not allow_distrust:
        rc = 1
        print("\n✗ 儀器不可信（R50）：這些 lint 放行的 step 沒有任何違規證據，儀器卻不可信——判「量不到」不改退出碼會讓它變成吸收器，所以這裡 rc=1（`--allow-distrust` 只給 selfcheck 的探針用）：")
        for k in distrust: print("  - %s :: %s（第 %d 行）" % k)
    if disagree:
        rc = 1
        print("\n✗ KNOWN_DISAGREE 之外的不一致（lint 與 runner 對同一個 step 說不同的話）：")
        for fn, name, ln in disagree: print("  - %s :: %s（第 %d 行）" % (fn, name, ln))
    if uncomparable:
        rc = 1
        print("\n✗ 檔頭宣告了 ORACLE-COMPARABLE，這些 step 卻不可比（神諭對 bash 樣板的解析退化了，或樣板不在封閉清單裡）：")
        for k in uncomparable:
            print("  - %s :: %s（第 %d 行）" % k)
    if stale:
        rc = 1
        print("\n✗ KNOWN_DISAGREE 裡的項目現在一致了、或已經量不到（理由不再成立，移除它）：")
        for fn, name, ln in stale: print("  - %s :: %s（第 %d 行）" % (fn, name, ln))
    if unmeasured:
        # R32 requirements F1：前一版這一行的標題斷言「腳本逾時」，而列在下面的大多數是另一個原因
        # （「這一次執行沒有把 PR 文字印出去」）。標題不得斷言它沒量到的原因——兩個都寫，逐列自帶。
        print("\n⚠ 量不到（逾時、這一次執行沒有把 PR 文字印出去、或已知類別的差分不可比——各列自帶原因；"
              "不是繞過也不是一致，這一格存在本身就是揭露）：")
        for fn, name, ln in unmeasured: print("  - %s :: %s（第 %d 行）" % (fn, name, ln))
    if cls_stale:
        rc = 1
        print("\n✗ 檔頭宣告了已知類別、神諭卻沒把那麼多 step 歸進那一類（KNOWN-CLASS 過期——重判這個 fixture）：")
        for fn, c, d_, s_ in cls_stale: print("  - %s :: %s（宣告 %d、歸類 %d）" % (fn, c, d_, s_))
    if cls_undeclared:
        rc = 1
        print("\n✗ 神諭把 step 歸進了已知類別、檔頭卻沒有對應的 `# KNOWN-CLASS:`（歸了類卻沒宣告——"
              "已知類別不是免檢區，每一條都要有人在檔頭簽名）：")
        for fn, c, d_, s_ in cls_undeclared: print("  - %s :: %s（宣告 %d、歸類 %d）" % (fn, c, d_, s_))
    if mf_report:
        print("\nmust-fail 探針 %d 張（它們的失敗是預期的、不計入上面的數字；**沒有**以宣告的理由失敗才算失敗）：" % len(mf_report))
        for fn, name, lint, o, verdict in mf_rows:
            print("  %-*s  %-40s lint=%-9s oracle=%-14s %s" % (w, fn, name[:40], lint, o, verdict))
        for fn, reason, ok, fails in mf_report:
            print("  %s %s —— 宣告的理由「%s」%s" % ("✓" if ok else "✗", fn, reason, "出現" if ok else "沒有出現"))
            for x in fails:
                print("      · %s" % x)
    if mf_bad:
        rc = 1
        print("\n✗ must-fail 探針沒有以宣告的理由失敗（它要量的那個分支沒被走到，或神諭在那裡放行了）：")
        for fn in mf_bad: print("  - %s" % fn)
    # **類別與探針的數量釘死**（R37，R36 第 2 列；同 selftest 門檻 R24 F9）：已知類別依設計不改 rc，但只有「某類別所有宣告它的 fixture 都被刪除」在 rc 上看不出來（「類別路徑整個壞掉」只要還有 fixture 宣告該類別且被掃描到，就會被 `cls_stale`／`cls_undeclared` 逐檔攔下、使 rc=1）。只在跑 repo 自己的 fixture 集（沒有給檔案參數）時檢查。
    if not argv:
        if names is not None and names_n < FIXTURE_NAMES_MIN:
            rc = 1
            print("\n✗ 執行名稱稽核只比了 %d 個 step，fixture 集上至少要 %d 個（刪了 `--strict` 的 fixture 才下修 FIXTURE_NAMES_MIN）" % (names_n, FIXTURE_NAMES_MIN))
        for c in sorted(set(FIXTURE_CLASS_TOTALS) | set(cls_count)):
            want = 0 if (c in FIXTURE_CLASS_PLATFORM_ONLY and HAS_PROC) else FIXTURE_CLASS_TOTALS.get(c, 0)
            if cls_count[c] != want:
                rc = 1
                print("\n✗ 已知類別 %s 在 fixture 集上是 %d 條，預期恰好 %d（改動已知類別的 fixture 請同步改 FIXTURE_CLASS_TOTALS）"
                      % (c, cls_count[c], want))
        if len(mf_report) != FIXTURE_MUSTFAIL_TOTAL:
            rc = 1
            print("\n✗ must-fail 探針是 %d 張，預期恰好 %d（改動探針請同步改 FIXTURE_MUSTFAIL_TOTAL）"
                  % (len(mf_report), FIXTURE_MUSTFAIL_TOTAL))
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
