# test/

ensemble-* skill 的自動化測試。把過去人工 re-audit（多輪 self-dogfood）抓到的 bug 全部固化成 regression，取代「每次改邏輯都要重新人工審」。

## 哲學：把「LLM 編排」拆成「確定性核心 + 模型 seam」

ensemble-* 的程式表面看似都是「LLM 驅動的編排」，不可測。但把每條流程拆開，**80% 是確定性膠水**（可窮舉測），只有真正呼叫模型那幾步是非確定的。本目錄的策略（Functional Core, Imperative Shell）：

1. **抽出 decider / parser 純函式** → 窮舉單元測。例：`pai-iterate-decide`（迴圈狀態機）、`pai-parse-verdict`（收斂判定）、`pai-build-diff`（diff 建構）。
2. **Mock 模型 seam** → 注入確定性 oracle，測「接線」而非模型。例：`ensemble-workflow.test.mjs` 把 `agent()` 換成 mock。
3. **Fixture 測 side-effect** → 拋棄式 git repo 斷言 commit graph。例：`pai-iter-commit`（空輪不留空 commit）。
4. **真正不可單元測的（模型判斷品質）** → 屬 eval 範疇，**不進 CI**：`/parallel-ai-agents:ensemble-eval` 對 `eval/fixtures/` 埋好缺陷的論文跑 K 次真 ensemble，`bin/pai-eval-grade` 容差斷言（每缺陷 ≥ minHits 次被抓到）+ `--apply-fix` 驗證修稿。eval 的**評分器本身是確定性的** → 它有單元測試（`pai-eval-grade.test.mjs`）；非確定的只有「跑 ensemble」那步。

`--auto-iterate` 主迴圈即範例：halt 判定、mode 奇偶交替、focus-rotation、max-rounds clamp、per-round commit 全部抽出測（`pai-iterate-decide` + `pai-iter-commit`），未測表面縮到只剩 `apply_fixes` 一步。

## 測什麼

| 檔案 | 對象 |
|------|------|
| `pai-build-diff.bats` | `../bin/pai-build-diff`（ensemble-code-review 的 diff 模式建構器）|
| `pai-codex-bundle.bats` | `../bin/pai-codex-bundle` ＋ `../bin/pai-codex-bundle-dir`（Codex leg 的 artifact 組裝器：檔案直通 `--prompt-file`、目錄組成有上限的 bundle；#45）|
| `pai-codex-repo.bats` | `../bin/pai-codex-repo`（`codexMode: "repo"` 時有界地跑一次 `codex exec`；#125）。`codex` 是替身，驗的是參數、環境、時限、結局與拒絕條件；讀取限制在真的 CLI 上有沒有效不在這裡測，見 `../references/codex-repo-mode.md` |
| `ensemble-workflow.test.mjs` | `../workflows/ensemble-workflow.js`（共用 harness，六個 ensemble skill 的底層）|
| `skill-dispatch.bats` | `../skills/ensemble-*/SKILL.md` 與 `../references/engine-dispatch.md` 怎麼呼叫 engine（#154）：六個都以 `name: "<plugin 名稱>:<meta.name>"` 呼叫、不傳 `scriptPath`、啟動後核對 script、指到處置表；處置表每一列的情形與做法；backend 不可用時有 legacy 流程的四個改走 legacy、eval 不評分。只檢查文字，不啟動 Claude Code |
| `pai-artifact-fingerprint.test.mjs` | `../bin/pai-artifact-fingerprint`（審閱對象的內容指紋）：在拋棄式 repo 上真的執行，斷言哪些變動讓指紋改變、哪些不會，失敗時 stdout 空且 exit 非零，以及不執行被審 repo 設定的程式 |
| `pai-parse-lens-csv.bats` | `../bin/pai-parse-lens-csv`（ensemble-compose 的 `--lens-file` CSV 解析器）|
| `pai-collect-lens-layers.bats` | `../bin/pai-collect-lens-layers`（三層 lens 疊加的層 ②③ 蒐集器：lens 包與使用者自己的 lens；#29）。全部用拋棄式的假 cache 與假使用者目錄 |
| `pai-parse-verdict.bats` | `../bin/pai-parse-verdict`（ensemble-academic-review `--auto-iterate` 的 verdict tag 解析器）|
| `pai-iterate-decide.test.mjs` | `../bin/pai-iterate-decide`（`--auto-iterate` 主迴圈的純狀態機：halt / 還有 HIGH 時不停 / Codex 連續沒給判斷就停 / 套 fix / mode 交替 / focus-rotation）|
| `auto-iterate-verdict.test.mjs` | `ensemble-academic-review` 的 `--auto-iterate` 收斂標記：從 SKILL.md 抽出交給 Codex 的說明，跑真的 engine（agent 是 mock）、`pai-parse-verdict` 與 `pai-iterate-decide`，確認標記走得到停下的決策 |
| `pai-iter-commit.bats` | `../bin/pai-iter-commit`（`--auto-iterate` 的 per-round checkpoint commit + 空輪防護）|
| `pai-eval-grade.test.mjs` | `../bin/pai-eval-grade`（eval 評分器：detect 容差聚合 / fix 修稿驗證 —— eval 裡唯一確定性、可單元測的部分）。#74：integrity 紀錄的判定用**真的 harness 輸出**釘住（每一種「leg 沒跑完」各跑一次）——harness 改 title 而 grader 沒跟上會紅 |
| `pai-bound-external.test.mjs` | `../bin/pai-bound-external`（舊路徑 Backend B 把 codex-call 失敗輸出截斷、遮罩、加 fence 的 filter；#72）。它載入 harness 裡 `pai-external-text` 標記之間那一段，所以這裡釘的是**兩邊一致**（同一批輸入經真的 harness 與經這支，body 相同）、fail-closed（harness 壞掉時絕不把輸入原樣印出）與兩份 SKILL.md 的接線 |
| `codex-call-error-extract.bats` | `../bin/codex-call` 的 SSE error 訊息提取（`--selftest-error-extract`）—— **macOS-only**（codex-call 是 `#!/usr/bin/swift` script），在非 macOS 環境自我 skip |
| `codex-profile.bats` | repo root `.codex-pro/profile.yaml`（#48 專案層 codex-pro profile pin）—— 從 `references/codex-governance.md` 抽出解析命令實際執行，鎖住解析後字面、重複 key、git 追蹤；fixture 三層優先序（不依賴 codex-pro cache）；形狀驗證拒絕注入。與 governance 文件是連動點（codex-pro#18 / #19）|
| `plugin-manifest.bats` | `../.claude-plugin/plugin.json` 與 repo 根目錄 `marketplace.json` 的 description（#86）：不含版本號（兩段與三段都算）、兩處相同、最多 400 字元；`version` 兩處相同（版本紀錄只放 CHANGELOG）|
| `codex-call-image.bats` | `../bin/codex-call` 的圖片輸入（`--image`；#87）—— **macOS-only**（另需 `sips` 產生測試圖）。每一則都帶 `--_selftest-payload` 或在送出前就被拒絕：HOME 不隔離憑證，沒帶鉤子又通過驗證的呼叫會真的發 HTTPS |
| `codex-call-required.bats` | `../bin/codex-call` 的 `--model` 與 `--effort` 必填（#49）：少給、空值都在送出或建立 run 之前拒收（同步 exit 4，`--detach` exit 1）；worker 不替缺值的 run 補值 —— **macOS-only**。每一則都帶 selftest 鉤子 |
| `codex-governance.bats` | `../references/codex-governance.md` 的解析命令（#49）：從文件抽出來真的執行——codex-pro 缺席、或哪一層都沒給 model／effort 時非零結束並說怎麼辦，值含非法字元時點名哪個檔的哪一行；codex-pro 附有自己的解析器時照它的答案，它拒絕就停；另查會開 Codex 的 skill 都傳兩個值、都寫明解析失敗就停，而且不寫模型的世代名稱 |
| `codex-call-args.bats` | `../bin/codex-call` 的參數解析（#80）：不認得的旗標要報錯、不得當成 PROMPT；`--` 結束旗標；PROMPT 只能給一次 —— **macOS-only**。每一則都帶 `--_selftest-payload`（背景模式那則帶 `--_selftest-sleep`），解析錯放行時也不會發 HTTPS |
| `codex-call-json-schema.bats` | `../bin/codex-call` 的結構化輸出（`--json-schema`；#92）—— **macOS-only**。請求端用 `--_selftest-payload`、回覆端用 `--_selftest-stream`（把 SSE 事件檔餵進與真實串流相同的收尾邏輯）、背景模式用 `--_selftest-sleep`；每一則都帶鉤子或在送出前就被拒絕，不會發 HTTPS |
| `codex-call-stream-framing.bats` | `../bin/codex-call` 的 SSE 分幀（#28）：切在 UTF-8 字中間、切在事件中間、最後一個事件沒有結尾空行、壞位元組，以及已有錯誤時不處理殘留事件 —— **macOS-only**。每一則都帶 `--_selftest-stream`，用 `--_selftest-cuts` 依位元組位移切段重播（`all` 在同一個程序內窮舉每個切點）、用 `--_selftest-end timeout` 以逾時結束重播，另有一則把每個位元組都切開的逐位元組重播，不會發 HTTPS |
| `codex-call-auth.bats` | `../bin/codex-call` 的 `--auth chatgpt\|api-key` 與用量行（#112）—— **macOS-only**。請求端用 `--_selftest-request`（URL、method、header 名稱；`Authorization` 只印長度；`reads_auth_json` 是一般呼叫會不會讀 `auth.json`）與 `--_selftest-payload`，回覆端用 `--_selftest-stream`，非 200 的訊息用 `--_selftest-http-error`，背景模式用 `--_selftest-sleep`；兩個 key 變數在 setup 清掉，逐則給假值。每一則都帶鉤子或在送出前就被拒絕，不會發 HTTPS |
| `codex-call-schema-file.bats` | `../bin/codex-call --json-schema` 的請求端強化（#94）：檔案上限 1 MiB、UTF-16／UTF-32 的檔拒收、報錯順序、`--detach` 的 worker 重建的請求帶著 schema 原文（`--_worker <id> --_selftest-payload`）—— **macOS-only** |
| `codex-call-backend-errors.bats` | `../bin/codex-call` 在後端回錯誤時印出什麼：非 200 的回應本體（#98）、後端文字的每個出口走同一個 sanitizer（#101）、收到標頭之前的失敗與 exit `4`（#89）、一般模式的拒答與未完成（#93）、拒答的三種送法（#94）—— **macOS-only**。用 `--_selftest-stream FILE --_selftest-status N` 把檔案的位元組當成該狀態的回應本體，不發 HTTPS |
| `codex-call-loopback.bats` | `../bin/codex-call` 真的送出請求的那條路徑（#112、#89、#101、#111）：兩條 `--auth` 路徑各送到哪裡、背景 worker 用哪一組憑證、轉址、exit `4` 依據的 byte 數、後端回印憑證時移除、`--max-time` 真的管得到請求、對假的 `auth.json` 跑整套登入（更新與寫回）—— **macOS-only**。`--_selftest-loopback` 把請求送到 `loopback-server.py` 在 `127.0.0.1` 開的伺服器；不讀 `auth.json`，不是測試用的 key 就不送 |
| `codex-call-service-tier.bats` | `../bin/codex-call` 回報實際使用的 service tier（#111）—— **macOS-only**。同步用 `--_selftest-stream` 重播假的事件檔，背景模式用 `--_selftest-sleep` 與 `--_selftest-usage`（回覆視為 `service_tier=priority`）；不會發 HTTPS |
| `codex-call-spent.bats` | `../bin/codex-call` 對被放棄的 run 回報已知花費（#52）—— **macOS-only**。`FAILED`／`TIMEOUT`／`ABORTED` 與 24 h GC 在 stderr 的 `spent …` 行（時間、model、effort、worker 留下的用量），以及串流失敗前已到的用量、stderr 沒人讀時 `--poll` 與 `--abort` 仍印出結果；背景模式用 `--_selftest-sleep`，串流用 `--_selftest-stream`，不會發 HTTPS |
| `codex-call-detach.bats` | `../bin/codex-call` 的背景模式（`--detach`／`--poll`／`--abort`／`--force-reap`；#37）—— **macOS-only**、95 case；全部走同一條 detach／lock／claim／poll 路徑，只用 `--_selftest-*` 旗標把 HTTP 換成 sleep＋寫檔（任何沒帶 selftest 旗標的 detach 都會真的發 HTTPS）。**不可與另一組 bats 在同一 checkout 並行**（`own_workers` 斷言是 checkout 級） |
| `contract-run-id.bats` | `../references/codex-call-contract.md` §6 的跨 uid 列與 `../bin/codex-call`（#77）：worker 的 argv 帶著 run id，契約就必須寫明別的 uid 讀得到它、讀到之後能以檔名植入，以及它和 HOME 注入的組合。只比對文字，不是 macOS-only。前三案是 selftest |
| `codex-call-force-reap.bats` | `../bin/codex-call` 的 `--force-reap` 送訊號順序（#53）：每個 SIGTERM／SIGKILL 的前一次 `ps` 必須列出那個 pid，`ps` 失敗時不沿用舊清單 —— **macOS-only**。送訊號與等待的每一則都走 `--_selftest-reap`（`ps` 的答案照劇本給，等待印成 `wait`），不查也不動任何程序；最後一案只比對契約 §9；真的終止 worker 的路徑在 `codex-call-detach.bats` |
| `codex-protocol-conformance.bats` | `codex-protocol-conformance.py`（#123）：從官方 Codex 原始碼與 `codex-call` 抽出協定清單、做集合比對，並把差異開成 issue。全部離線：官方檔案與 `codex-call` 用 `fixtures/codex-protocol/` 的虛構檔，`git`／`gh` 用 stub。只有第一則讀真的 `../bin/codex-call` 與 `codex-protocol-accepted.json`：抽取程式認不得 `codex-call` 的寫法時它會紅，補上或記下一項差異不會。說明見下面「官方協定的每日檢查」|
| `skill-docs.bats` | repo 根目錄的 `README.md` 與 `../CLAUDE.md` 的 skill 表（#85）：`skills/` 底下每個目錄在兩個檔都要各有一列。前幾案是 selftest，在拋棄式副本上證明檢查會紅。另查本表：每一支 `.bats` 與 `.test.mjs` 恰好一列；CHANGELOG 同一條底下沒有兩個開頭相同的子項 |
| `repo-scripts.bats` | 維護者在 repo 裡跑的 script 不受呼叫者環境影響：使用者匯出 `CDPATH` 時三支 `lint-*.sh`、`run.sh` 與 `../references/regen-builtin-lenses.sh` 仍看自己所在的 plugin；repo 路徑含單引號時 catalog 照樣重生。另以兩支假測試實際執行 `run.sh` 與 CI 的 node 測試迴圈：一支失敗時其餘照跑、整體仍失敗 |
| `bats-teardown-safety.bats` | 護欄：macOS-only 的 `codex-call-*.bats` 在 setup 自我 skip 時，teardown 不能動到外部環境（#152：skip 發生在 `mktemp` 之前，teardown 卻 `rm -rf` 了繼承來的 `$TMP`）。以 `TMP` 指向 canary 目錄（並帶入同名的 `SETUP_DONE`、`BASE`、`HOME_ORIG`）跑每一支、斷言 canary 還在；detach 的 teardown 以 `chflags` stub 斷言沒有往下做；另外靜態地斷言每一支有 `teardown()` 而且 setup 會 skip 的 bats 檔都有 `SETUP_DONE` 記號（先證明少了記號的副本會紅）。macOS + swift 上那幾支不 skip，本檔自己 skip。新增會 skip 的 bats 檔若有 teardown，teardown 以 setup 設的記號開頭 |
| `lint-bats.sh` | 護欄：bats 檔內不得有裸 `!` 斷言（errexit 不觸發，斷言變 no-op；round 6 RC11）。`--selftest` 對 `fixtures/lint-bats-bad.bats` 必須拒絕 |
| `lint-changelog-counts.sh` | 護欄：CHANGELOG 每個「N 個 case（`grep -c "^@test" <file>`）」宣稱，N 必須等於那條命令此刻的輸出（RC13 第五度復發後機械化，#37 round 10）。`--selftest` 對 `fixtures/changelog-count-bad.md` 拒絕 |
| `lint-contract-enumerations.sh` | 護欄：`references/codex-call-contract.md` 自稱封閉的列舉（各命令的 stdout token、exit-1 答案、abort 表列數、§6 項數、`R10-B5s` pattern 唯一性、§6 第 (5) 項的 meta 欄位清單與個數）必須與 `bin/codex-call` 一致（#37 round 11——同型手打枚舉缺陷在一輪契約裡復發四次；meta 欄位那一項是 #71，從 `readMeta` 的回傳值一路跟到每個字面下標，看不懂的用法報錯而不略過）。`--selftest` 把**現行**的契約與 `codex-call` 各改壞一處（腳本裡的 `mutant` 清單，每一項檢查都有），每一份都必須恰好報一條、而且是檔名開頭字母那一項；要改的那段字找不到時 selftest 失敗，更新 `mutant` 即可。另以 `fixtures/contract-enum-meta-forms.swift` 鎖住抽取結果（每種讀取寫法各一、每種「長得像但不是 meta 讀取」的寫法各一），`fixtures/contract-enum-meta-unfollowed-*.swift` 三個檔必須被拒絕。`--meta-reads [檔]` 只印抽出的欄位與行號 |

`pai-parse-lens-csv.bats` 涵蓋：含逗號/引號/換行的 focus（csv 模組、不被切爛）、needsSrt 變體、空欄跳過、**BOM 不丟列（utf-8-sig regression）**、CRLF、缺檔/缺欄。
`codex-call-error-extract.bats` 的 SUT 是 macOS-only 的 Swift script，故在 ubuntu job 上會**自我 skip**；CI 另有 `macos-swift-bats` job 確保它真的被執行（只加 skip guard 而不加 job，錨點會變成永遠 skip 的 vacuous green —— #25 verify）。

`pai-codex-bundle.bats` 涵蓋：單一檔案逐 byte 直通（#37 路徑不變、不需要 python3）、目錄 → bundle 且 `<cmd>` 返回後刪暫存檔、stdout 只屬於 `<cmd>`、exit code 照傳；排除規則（剪掉的目錄要列出並計數、二進位含 8 KiB 之後的 NUL、strict UTF-8、擴充的憑證檔名 denylist、葉節點與**父目錄** symlink、FIFO、`.gitignore`、git 模式不送未追蹤檔、被追蹤的 `dist/` 不悄悄剪掉、巢狀 repo、root 被 ignore）；不執行目標 repo 的 `core.fsmonitor`、不吃呼叫端的 `GIT_DIR`；不依賴 macOS `iconv` 寫 `/dev/null` 的行為、數 KB 中文檔逐 byte 收錄、覆蓋缺口（非 UTF-8、截斷、未追蹤…）才印 `PAI-BUNDLE-TRUNCATED` 且與政策排除（二進位、憑證、build 目錄）分開計數；優先層（原始碼先於 CHANGELOG、文件層只認完全相同的主檔名、SKILL.md／references 先於 changelog、預算邊界的檔截斷收錄而不讓低層補位）、整份 bundle 不超過 `--max-bytes`、2000 個小檔 10 秒內；寫入失敗非零退出、讀不到的子目錄略過（root 身分會 skip）；隨機邊界 token、JSON 檔名（換行防偽造、非 ASCII 可讀）；以 `-` 開頭的路徑；verify round 2：手工 git index 的 `..`／`.git/` 路徑（列檔與 Opener 兩層都擋）、root 本身是 `.aws`／`.docker`、find 模式不進入巢狀 repo、`.git/info/exclude` 是 FIFO 時 git 逾時而不卡住、列舉上限計入目錄與超寬目錄、`.env*` 全擋、未追蹤檔在 header 點名、root 被 gitignore 的明示；verify round 3：git 失敗（index 損壞、dubious ownership）→ 失敗退出而不退回 find、git 列出零個檔但 root 沒被 ignore（`git check-ignore`）→ 不送、`--profile academic` 的文件優先層級、擴充的憑證 denylist 與拒絕 `/`／`$HOME`／`.git` 當 root、manifest 截斷時未追蹤項目優先列出、檔名的 bidi／U+2028 等跳脫、未追蹤清單逾時只記 scan-stopped、find 逐層走訪與「上限先到」的訊息、`#!` script／`RELEASES`／`*.txt` 的層級、預算邊界的二進位探測；空目錄／不存在／非法上限 → exit 1 且不呼叫 `<cmd>`。macOS CI 以 `PAI_TEST_BASH=/bin/bash`（系統 bash 3.2）再跑一次。

`pai-parse-verdict.bats` 涵蓋：**last-match（防 echoed instruction 範例造成假收斂的 regression）**、`{N}` placeholder 不匹配、嚴格大寫、查無 tag → 非零、stdin/file。

`pai-build-diff.bats` 涵蓋：5 種模式（`--diff`/`--base`/`--since`/`--commits`/`--pr`）、退出碼契約（0 有 diff／3 無變更／1 錯誤）、ref/N 驗證（injection、dashed-ref、0/leading-zero、位數溢位）、untracked 安全（symlink no-follow、FIFO no-hang、換行檔名 C-quote）、empty-tree base、未知 mode 的多位元組 regression、SKILL.md 建立與刪除 diff 暫存檔的命令（在兩個 shell 裡照抄執行，#156）。

`ensemble-workflow.test.mjs` 涵蓋 harness 的 **fail-closed 不變式**：unknown profile、空 lens 組合、core lens 被 skip（null）/ error（throw）/ devil's-advocate 缺席 → 一律 HIGH integrity（不可假 PASS）、codex 缺席 → INFO 非阻塞（#27：codex-call 回報的失敗原因——title 是標準 title 加至多一個括號限定語、且 file 為 null 或本來就是 INFO 才捕獲：強制 INFO、多筆合成一筆且各自有界、只帶標準欄位；其他讀起來像 codex leg 回報的 finding（title 以該片語開頭；title 提到它而且 body 帶 codex-call 或 bundler 的輸出行；或沒有 file 的 INFO 有其中一項）保留自己的嚴重度／file，但 body 一樣受保護——經 `boundExternalText()` 剝字元／遮罩憑證（整段文字上的 PEM 與跨行引號值、再逐行；全數字值只有 token 計數欄位保留；#73：再遮家目錄路徑裡的使用者名稱、信箱、帳號識別的 key 與內文裡的 `org-…`／`user-…` id，一般診斷文字原樣保留）／反引號串與 sentinel 先處理再頭部優先截斷，組成「inline code 單行摘要＋一律 fence 框起來的 UNTRUSTED 引用」、整段 ≤ 3000 code point，sentinel 中和最後再做一次；對抗輸入下的線性時間；agent 本身未完成用不同 title 並區分 skip／errored，錯誤訊息 ≤ 3 行／300 code point）、mergeDedup 對 malformed severity 穩健。把「null-skip fail-open」的修正鎖死成 regression。（純 node，無框架；把 workflow script body 包成可 import 的 async 函式、注入 mock globals 實跑。）checkpoint（#103）那幾案另外把 prompt 裡組好的 python 讀檔器、紀錄命令與 args 比對程式抽出來，以暫存目錄當 `HOME` **實際執行**（需要 python3），並比對 JS 與 python 算出的雜湊。

## 官方協定的每日檢查（#123）

`codex-call` 直接講後端的協定，所以官方 client 會送的欄位、會處理的事件，它都要能送、能處理。`codex-protocol-conformance.py` 檢查這件事，`.github/workflows/codex-protocol.yml` 每天跑一次。

**比什麼**：四份清單，做集合比對。官方有、`codex-call` 沒有的是差異；只在 `codex-call` 有的是允許的。

| 清單 | 官方來源（`openai/codex`） | `codex-call` |
|------|------|------|
| `request:` 請求欄位（巢狀寫成 `text.format.schema`） | `codex-api/src/common.rs` 的 `ResponsesApiRequest` | `buildRequestBody` |
| `event:` SSE 事件（官方只寫一行 log 的不算處理） | `codex-api/src/sse/responses.rs` | `processEvent` |
| `refresh:` token 更新：ChatGPT 登入會送的欄位，與內容格式（`application/json` 之類） | `login/src/oauth/client.rs`；格式與傳 `None` 的欄位看呼叫端 `login/src/auth/manager.rs` | `refreshIfNeeded` |
| `tier:` service tier 的線路值 | `protocol/src/config_types.rs` | `wireServiceTier` |
| `ws-request:`、`ws-event:` 只出現在 WebSocket 那條路的欄位與事件 | `common.rs` 的 `ResponseCreateWsRequest`、`codex-api/src/endpoint/responses_websocket.rs` | 同上 |

官方對 OpenAI 預設走 WebSocket，`codex-call` 走 HTTP SSE，所以 `ws-` 的項目多半不適用；仍然列出來由人判斷，因為那是官方實際使用的那條路。它們另有前綴：記成不適用之後，同一個名稱若也出現在 HTTP 那條路，會以 `request:`／`event:` 再報一次。

第二個基準 `openai/codex-plugin-cc` 講的是本機 `codex app-server` 的 JSON-RPC，名稱不同，所以先用程式裡的 `APP_SERVER` 對照表翻成上面的名稱；對照表沒有的名稱以 `app-server:` 開頭列為差異。

**不比的**：HTTP header（官方散在多個檔案裡組）、token 更新的 URL、欄位的值、`input` 裡每一項的內部欄位、WebSocket 的握手與 `response.interrupt` 這則控制訊息，以及官方在上表以外的檔案裡處理的事件。

**手動跑**（需要網路；官方檔案每個版本只下載一次，放在 `~/.cache/codex-protocol`）：

```bash
python3 test/codex-protocol-conformance.py check; echo "exit $?"   # 0 沒有差異、3 有差異、1 沒有比成
```

**每日的流程**：

1. 查兩個官方 repo 最新的正式版 tag。官方檔案每個版本只下載一次，放在 Actions cache；「上次比過哪個版本」就是它的 key，不寫進 repo，cache 沒了只會多下載一次。
2. 比對，每天都做（讀的是下載好的檔案，不到一秒）。官方改了寫法或搬了檔案，抽取程式看不懂時，job 變紅，訊息寫出是哪個檔、哪一行；修好之前每天都會紅。看不懂的寫法一律停下、不略過：它可能就是新的欄位或事件。
3. 開著的報告裡還沒有的差異，開成一張 IDD 格式的 issue，列出每一項的官方位置與 `codex-call` 位置；都已經有了就什麼都不寫。開完立刻鎖定：只有能寫這個 repo 的人可以留言。鎖定失敗時 job 變紅，下一次執行會補鎖。
4. 在新開的 issue 上跑 `/idd-all --pr --review`，停在 verified。**這一步預設不跑**，見下面的設定。鎖定之前就有人留言的那一張也不跑。

**一項差異有兩種結束方式**：在 `codex-call` 補上；或不適用（例如 `codex-call` 不送工具），在 `codex-protocol-accepted.json` 加一筆 `"<差異>": "<理由>"`。只關 issue 而兩樣都不做，隔天會再開一張。官方位置註明「型別在別的檔裡」的，補上之後檢查會以 exit 1 停下，因為它看不到那個型別的內部欄位；型別只有值的話，把它加進比對程式的 `OPAQUE_TYPES`。

**維護者要做的設定**：

- 步驟 1 到 3 不需要設定，用的是 workflow 自帶的 `GITHUB_TOKEN`。
- 步驟 4 要三樣，缺一不可：
  1. secret `CODEX_PROTOCOL_GITHUB_TOKEN`：能寫這個 repo 的**一個人的** fine-grained personal access token，範圍只選這個 repo，權限 Contents、Issues、Pull requests 都是 Read and write，期限設短。不能用 GitHub App 或 workflow 自帶的 token：IDD 以 `gh api user` 認出自己寫的 Diagnosis 與 PR，那兩種 token 沒有這個身分，會停在開 PR 之前。Diagnosis、PR 與 commit 的推送都會以這個人的名義出現。
  2. secret `ANTHROPIC_API_KEY` 或 `CLAUDE_CODE_OAUTH_TOKEN` 其中一個。
  3. repository variable `CODEX_PROTOCOL_IDD_ALL` 設成 `true`。

  打開就表示接受 job 會安裝 Spectra 的指令（npm 套件 `@kaochenlong/spxa`）與它的授權。沒打開時，在開出來的 issue 上手動執行 `/idd-all #N --review`。
- 步驟 4 的風險：這個 session 有寫入權限與 API 憑證，也能讀這個公開 repo 上別人寫的文字。鎖定只擋住它要處理的那一張 issue 的留言，擋不住它在過程中讀到的其他 issue 與 PR。打開之前替 `main` 設 branch protection（要求審核，也不讓這個 token 的帳號略過）；它推的其他 branch 不受保護。
- 步驟 4 跑在 macOS runner 上，因為 `codex-call` 只能在 macOS 執行，它的 bats 在別的系統上全部略過。runner 上沒有 Codex 的登入，所以 verify 沒有跨模型那一席；PR 的 `test.yml` 照常跑。
- 公開 repo 連續 60 天沒有活動時，GitHub 會停用排程的 workflow，要到 Actions 頁面重新啟用。

**結果到 codex-pro**：走 codex-pro 既有的 re-vendor 流程，這裡不推送。本機的 Codex CLI 與這項檢查無關（比的是原始碼），不需要為它升級。

**429 與 401**：兩條路（ChatGPT 登入、API key）都在 `codex-call-auth.bats` 模擬。真實發生過的 429（方案的週用量用完）記在 #27：`usage_limit_reached` 在 `error.type`，沒有 `code`，另有 `plan_type`、`resets_at`、`resets_in_seconds`；ChatGPT 登入那一案用的就是這個形狀。401 還沒有真實案例，#25 記的那一次是用無效 token 探測的；發生時把回應內容去掉帳號資訊，加成一個案例。

## 跑法

```bash
# 前置（一次性）
brew install bats-core shellcheck jq

# 一鍵：shellcheck + py_compile + 三支 lint（各含 selftest）+ bats + node
./test/run.sh

# 或分開
shellcheck bin/pai-build-diff bin/pai-codex-bundle
python3 -m py_compile bin/pai-codex-bundle-dir bin/pai-codex-repo
bats test/
```

CI（`.github/workflows/test.yml`）在推到 main 與每個 PR 自動跑同一組，另外檢查 `references/builtin-lenses.csv` 有沒有過期。`codex-call-*.bats` 只在 macOS 的 job 真的執行；`lint-changelog-counts.sh` 與 `lint-contract-enumerations.sh` 也在那個 job 跑，它另外以系統的 bash 3.2 與 BSD 工具再跑一次 `pai-codex-bundle.bats`、`pai-codex-repo.bats` 與 engine 的測試。

## 加測試的原則

改 `bin/pai-build-diff` 的行為 → **先在 `pai-build-diff.bats` 加一個會 fail 的 case（RED），再改 script 讓它 pass（GREEN）**。不要在 `SKILL.md` inline 重寫 diff 邏輯 —— script 是單一真相源，SKILL.md 只呼叫它。
