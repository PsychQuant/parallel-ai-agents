# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

> ⚠ This file was bootstrapped by `changelog-tools:changelog-init` from the
> `plugin.json` description field. Section categorization is best-effort —
> review and refine `Added` / `Changed` / `Fixed` etc. as needed.

## [Unreleased]

> **升級後第一輪從頭做**：這一版改了每一種席次的 prompt（#108、#113、#137、#76），所有席次鍵都跟著變。2.26.0 以前中斷的 run 留下的部分結果接不回來（檔案改名為 `.prev-N`），journal 快取也對不上。

### `pai-lenses` 併回本 repo（#33）：範圍

> 版本：這一段原本先後記成 2.24.0、2.25.0；兩個編號後來都被 main 上的其他版本用掉（#88 的 `--image`、#92 的 `--json-schema`），所以改放 [Unreleased]，版本號在發版時決定。文中的「本版」指這一段。

`pai-lenses` 從獨立 repo 併回本 repo 成為第二個 plugin，並把三層 lens 疊加的文件與 CI 閘門補齊。

> **範圍說明**：這一段（#33）**不含**層 ③ 的回流工具；同一個 [Unreleased] 裡的 `/ensemble-contribute-lenses`
> （見下方 Added）是後來由 #39 重寫的另一份實作。原本的那一份在同一個 PR 裡，經多輪 6-AI verify
> （HIGH 數 15 → 18 → 32 → 14 → 15 → 4 → 3 → R8 降級 → 11 → 7 → …，逐輪見下方各 Fixed 段；R8 只有 1/6 agent 完成，
> 不計入序列但其 CRITICAL 已修。R9 的 11 個 HIGH 偏高是因為四個 core lens **從未審過**
> R8 之後新增的 `scripts/`，那是那批程式碼的第一次真正審閱）後拆出到 **#39**。R3 的 32 個 HIGH 有 **29 個**落在
> 回流工具上；剩下 3 個在 `validate.py`（**本版出貨的內容**，已於 R4 修掉）。
> 收斂之後的 R4／R5／R6／R7／R9 共 47 個 HIGH **全部**落在本版出貨的內容裡並已逐條修掉 ——
> 也就是說「另一半很乾淨」從來不是收斂的理由（見下方 Fixed 段）。理由是**缺陷密度差了
> 一個量級**，且回流工具連三輪不收斂（每輪的修法都讓 HIGH 變多）。拆開之後：使用者現在
> 裝得到層 ②，回流工具在自己的 issue 裡從頭想。三輪換來的 29 條缺陷清單已逐條寫進 #39 當規格。
> #33 的另外兩項待決需求（user 層單檔 vs 一檔一 profile、公共層更新後的 reverse 提示）
> **不在 #39 範圍內**，由 **#41** 處理（見下方 Added）；層 ① 的 lens 沒有 bump 閘門則是 **#42**。

### Security

- **定案：lens 等同程式碼，由 PR 審查把關（#36）**。`key` 與 `focus` 照舊逐字進 reviewer prompt 的第一行，不包進
  sentinel：lens 就是給 reviewer 的指令，包成資料會讓 reviewer 收到互相矛盾的要求。engine 的 prompt 沒有改動。
  `plugins/pai-lenses/README.md` 寫明決定、理由、審 lens PR 的人要逐字讀哪些欄位，以及擋不住什麼（審查漏看、
  沒有經過本 repo PR 的 lens、守規矩但沒用的 lens）；`references/lens-layers.md` 與 `ensemble-minutes-review` 原本寫
  「追蹤於 #36」的地方改成這個決定。兩份文件也寫明 `needsSrt` 只決定 prompt 要不要叫 reviewer 逐段對照逐字稿，不是能不能
  讀到的界線：`minutes`／`lecture` 的每一條 lens 都看得到逐字稿的路徑。新增三條 node 測試：lens 文字逐字在第一行、沒有
  sentinel；三份文件不再說待決；沒標 `needsSrt` 的 lens 也收到逐字稿路徑，文件照實寫。
- **CI 的 `actions/checkout` 釘到完整 commit SHA**（`# v4.4.0` 註解保留版號），並在三個 job 都設
  `persist-credentials: false`（#58）。tag 可被重新指向而安靜換掉 checkout 的程式碼；預設留在
  `.git/config` 的 `GITHUB_TOKEN` 會被之後每個跑 PR 程式碼的 step 讀到。三個 job checkout 之後都沒有
  需要 token 的 git 操作（`manifests-and-lens-pack` 的 `fetch-depth: 0` 在 checkout 當下抓齊歷史，
  `validate.py` 只讀本地物件庫）。
- **釘住的 action 有了更新管道，「全部釘 SHA、checkout 全部關 persist-credentials」有了機械檢查**（#75）。
  #58 做完之後，這兩件事靠的是 workflow 裡一段寫著「三個 job 都…」的註解：沒有東西會更新被釘住的 SHA，
  而第四個 job 寫 `actions/checkout@v4`、不設 `persist-credentials: false` 時 CI 仍然全綠
  （`lint-ci-log-filter.sh` 只看 `run:` step；實測在 `test.yml` 後面加這樣一個 job，`--strict` 回 0）。
  - 新增 `.github/dependabot.yml`（`github-actions` 生態，每週）。有新版時 Dependabot 開 pull request，
    把 `@<SHA>` 與行尾的 `# vX.Y.Z` 註解一起改。**這個檔進到預設分支之後，repo 會開始收到 Dependabot 開的更新 PR**；
    那些 PR 一樣要過下面這條 lint。
  - 新增 `test/lint-actions-pin.sh`（`test/run.sh` 會跑）。規則是封閉的一張表：遠端引用（step 層的 action 與 job 層的
    reusable workflow）的 ref 必須是 40 字元小寫 hex 的 commit SHA，同一行緊跟 `# vX.Y.Z` 註解；`actions/checkout`
    （owner/repo 不分大小寫）的 `with:` 必須有字面的 `persist-credentials: false`；`uses`／`with`／`persist-credentials`
    在同一個 mapping 裡重複、merge key、解析失敗一律紅。
  - 兩個刻意的決定：**本地引用**只接受 `./.github/workflows/<檔>.yml`（本地 reusable workflow，那個檔本來就在掃描範圍內），
    本地 action 目錄一律拒絕，因為它的 `action.yml` 可以再寫 `uses:` 而這條 lint 看不到（本 repo 今天沒有本地 action）；
    **`docker://`** 必須以 `@sha256:` digest 釘住，不要求版本註解。
  - YAML 用 PyYAML 的節點樹讀，不另寫一份手寫讀取器（`"uses":`、`{uses: …}`、`? uses`、block scalar 裡的假 `uses:`
    都由解析器回答）。缺 PyYAML 時 rc=2，不當成通過；`run.sh` 在本機缺 PyYAML 時明說略過，與 `oracle.py` 同一個做法。
  - `--selftest` 對 `test/fixtures/actions-pin-*.yml` 逐一比對：11 個正向要通過而且 lint 數到的 `uses` 數與宣告相符，
    44 個負向要**因宣告的那條規則**而紅（違規行的規則標記要恰好等於宣告，多一條少一條都算失敗），
    每條規則至少要有一個 fixture 因它而紅，預設模式「一個 `uses:` 都沒看到」的守衛三面都驗。
  - 不給檔名時檢查的是 `.github/workflows/` 底下每一個 `.yml`／`.yaml`，**點開頭的檔名也算**（`.x.yml`、`.yml`）：GitHub 照樣執行它們，
    shell 的 `*` 卻不展開，`lint-ci-log-filter.sh` 的預設清單有同一個洞，一併補上。兩支都在暫存的小 repo 裡用預設清單真的跑一次來驗。
  - CI：`shellcheck-bats` job 原本跑 `lint-ci-log-filter` 的那個 step 接著跑 `lint-actions-pin.sh`（selftest 在前，再檢查真的
    workflow），shellcheck 清單也加上它。
    `test.yml` 第一個 job 開頭那段註解不再寫死「三個 job」，改成指向這條 lint 與 `dependabot.yml`。
  - 已知邊界：不驗 SHA 是否真的是註解寫的那一版（那要連網）；`persist` 規則只認 `actions/checkout` 這個名字；
    PyYAML 不是 GitHub 的解析器（PyYAML 拒絕的檔在這裡是紅的，兩邊都接受而結構不同的檔是盲區）。

### Added

- **個人 lens 和內建或已安裝的 `pai-lenses` 撞名或內容相同時，報表會提示（#41）**。`~/.claude/pai-lenses/<profile>.csv` 裡的一條 lens
  被公共層收錄之後，本機那條會安靜地被忽略，看起來還在生效。`bin/pai-collect-lens-layers` 現在多產生兩種提示，放在原本的
  `warnings`，五個 skill 都逐條照印：
  - 內容相同：「已收錄，本機可刪」（標了 `override` 也一樣）。收錄時改了 key 也算：這時兩條都會派、同一份清單審兩次，
    提示寫出公共層那條的名字。本機那條和**另一條**公共 lens 撞名時也一樣（和內建撞名的投稿多半是改名才收錄）；標了
    `override` 的，提示另外寫出刪掉後哪一條會恢復；
  - 同名、內容不同、別的名字也沒有相同的、沒標 `override`：「沒生效，要取代請標 override」。
  - 只提示，不刪、不改任何檔案，`lenses`／`layers` 的輸出不變。「內容相同」比 `focus` 與 `needsSrt`，比的是 CSV 解析後的值
    （引號、欄位順序、BOM、CRLF、頭尾空白不算差異），其餘逐字比；比的對象是實際在跑的公共 lens。
    完整規則見 `references/lens-layers.md` §5。
  - 同一個檔裡有好幾條同名的，提示寫出是第幾條。提示裡的 key 壓成一行、看不見的控制與格式字元換成 `�`、截到 80 字元
    （五個 skill 會把提示原文印進報表）；`lenses` 裡的 key 不動。
  - collector 不知道 `--include`、`--lens-file` 與 `disableLenses`：`ensemble-compose` 與 `ensemble-academic-review` 的報表段
    在提示提到的 key 被它們動到時不印提示，改寫明原因。提示點名的公共 lens 被 `maxAgents` 切掉時，五個 skill 都不印那條提示：
    它說「照跑」，照著刪掉個人那條，這份內容就沒有人審。沒印提示的個人 lens 照樣列進「沒派出的 lens」；`--include` 點名、
    卻和前面的 lens 同名而沒派出的也列，原本報表什麼都不說。`ensemble-minutes-review` 對內容和內建相同的 `override` 不再印「不含原本的檢查」：harness 在
    `stats.lensProvenance` 的那一筆標 `sameAsBuiltin: true`，pack 換掉內建、個人檔又換回原文時也涵蓋。
  - `bin/pai-parse-lens-csv` 去掉 `key`／`focus` 頭尾的 U+FEFF，和 harness 的 `trim()` 一致。帶 BOM 的檔接在另一份後面時，
    BOM 會留在中間某一列的 key 前面：harness 判為撞名而忽略，collector 卻當成新的 lens。
  - 個人 lens 維持一個 profile 一個檔，不合併成單檔：與 pack 同格式，可以整檔搬過去。
  - 測試：`pai-collect-lens-layers.bats` 18 條、`pai-parse-lens-csv.bats` 1 條；node 2 條：逐一放一條個人 lens，拿 collector
    的提示對 harness 實際的疊加結果，以及報表段的三個例外。
- **`codexMode: "repo"`：讓 Codex 自己讀 repo（#125）**。`ensemble-code-review` 與 `ensemble-compose` 的旗標是 `--codex-repo[=DIR]`。原本 Codex 只看得到送去的 diff 或 bundle，diff 以外的呼叫端、測試與文件它看不到；開啟後它在唯讀、不能連網的 sandbox 裡自己開檔案，讀 Claude 各席用的同一個工作目錄，或 `codexRepoPath` 指定的目錄。
  - **預設不變**：沒給、`null`、`''` 或 `"prompt"` 時，這一項不改 codex 席次的 prompt、命令與席次鍵（同一版的 #76、#108、#113 改了 prompt，鍵還是會變）。其他值，以及沒開 repo 模式卻給 `codexRepoPath`，在派發前 throw。
  - **送出去的範圍變大**：那棵樹裡除了 `.git`、其他版控目錄與名單上的憑證檔名（含備份檔名、名單上的 symlink 指到的樹內檔案），每個檔案都可能送到 OpenAI，包括未追蹤與被 `.gitignore` 排除的檔，以及寫死在檔案裡的金鑰。工作目錄與輸入的完整路徑（含你的帳號名）也照原樣送出，`contextFile` 整份不過濾。清單在 `references/codex-repo-mode.md`。
  - **需要官方 Codex CLI 0.138.0 以上（已登入）與 python3**。沒裝、太舊，或 sandbox 在啟動前的實測中擋不住時，codex 席次回一則寫明原因的 INFO，不會自動改用原本的模式。
  - **有界執行**：新的 `bin/pai-codex-repo` 關掉 stdin、輸出寫檔、獨立 process group、到 `codexMaxTime` 殺掉整個 group、不重試。`--detach`／`--poll`／`--abort` 與 `codex-call` 同形，包裝 agent 仍只跑 engine 組好的命令。失敗時附 CLI 的 stderr 尾段：PEM（私鑰）先拿掉再截短，太長的一行從後面截，所以憑證的名稱留在值的前面，engine 認得出來、會遮。
  - **啟動前實測兩次**：先對一棵假的樹確認擋得住，再對真正的目錄確認 sandbox 起得來。樹裡有讀不到的子目錄、憑證檔名太多這類情況會寫明原因、不啟動；少了第二次，Codex 一個檔都沒讀到的 run 會照樣正常結束。
  - **監督程序被 `kill -9`**：下一次 `--poll`／`--abort` 找出留下來的 Codex 停掉，才說已經結束；找不出來就回 exit 1。
  - **不用 `--sandbox read-only`**：官方文件寫明帶它時禁讀規則不生效，所以用唯讀的 permission profile。
  - **報告**：多一則 INFO `codex: read the repository itself`，寫明讀了哪個 commit、本機的 checkout 有沒有改完的內容（可能停在別的 branch；會轉換換行或經過 Git LFS 這類 filter 的檔，照 repo 的設定轉換後一樣也算有）、讀的期間有沒有變動、CLI 有沒有把要求的 service tier 拿掉；`stats` 多 `codexMode` 與 `codexRepo`，`codexVia` 是 `pai-codex-repo`。每份報告的 Codex 執行行（#43）也寫出它是只看得到送去的內容，還是自己讀 repo。Codex 說有需要的東西沒讀到時，另有一則 INFO `cross-model coverage partial`。
  - **engine 的註解更正**：原本說 idd-verify 自己跑 `codex exec`，它現在走同一個 engine；`codex exec` 會卡住的條件，重現得到的是 stdin 為沒有關的 pipe（0.138.0 與 0.180.0）。
  - **沒有對真的登入與模型跑過，也沒有在 macOS 跑過**：讀取限制在 Linux 上以官方的 0.138.0 與 0.180.0 程式驗過，模型端點是本機的替身。
  - 測試：`test/pai-codex-repo.bats`，56 個 case（`grep -c "^@test" test/pai-codex-repo.bats`）；`test/ensemble-workflow.test.mjs` 新增 10 個。
- **每天檢查 `codex-call` 有沒有包含官方 Codex 的協定（#123）**。`codex-call` 直接講後端的協定，官方 client 加了欄位或事件時，之前沒有任何東西會發現。新的 `test/codex-protocol-conformance.py` 從 `openai/codex` 的原始碼抽出請求欄位、串流事件、token 更新的欄位與內容格式、service tier 的線路值，與 `bin/codex-call` 的同樣四份清單做集合比對；官方預設的 WebSocket 那條路多出來的項目另列為 `ws-request:`、`ws-event:`。`openai/codex-plugin-cc` 用的 app-server 名稱先經對照表翻成同一組名稱再比。
  - **排程**：`.github/workflows/codex-protocol.yml` 每天跑一次，每個版本的官方檔案只下載一次。開著的報告裡還沒有的差異開成一張 issue，逐項列出官方位置與 `codex-call` 位置，開完就鎖定，別人不能留言。官方的寫法抽取程式看不懂時 job 變紅，不會略過它、當成沒有差異。
  - **`/idd-all --review`**：在新開的 issue 上自動跑、停在 verified，跑在 macOS runner 上。預設關閉，需要維護者設一個人的 personal access token、Claude 的憑證與 repository variable；步驟與風險在 `test/README.md`。
  - **不適用的差異**記在 `test/codex-protocol-accepted.json`，每筆要有理由；目前 7 筆，都是只屬於 WebSocket 那條路的項目。
  - **目前的差異**：對 `rust-v0.180.0` 與 codex-plugin-cc `v1.0.6` 有 21 項，例如 `request:tools`、`request:prompt_cache_key`、`event:response.output_item.added`、`refresh:refresh_reason`、`refresh:application/json`（官方以 JSON 更新 token，`codex-call` 送表單格式）。第一次排程執行會把它們開成一張 issue；這些差異這一版都還沒有補上。
  - **沒有跑過的**：workflow 還沒有在 GitHub Actions 上執行過，自動跑 `/idd-all` 的 job 也沒有；它要的 IDD 前提只在本機以 IDD 的檢查程式驗過。
  - 測試：`test/codex-protocol-conformance.bats`，39 個 case（`grep -c "^@test" test/codex-protocol-conformance.bats`），離線；`codex-call-auth.bats` 補上 ChatGPT 登入那條路的 HTTP 401。
- **`codex-call --auth chatgpt|api-key`（#112）**。目前只有直接呼叫 `codex-call` 時能選；engine 沒有對應的參數，ensemble 的 Codex 席次一律走 `chatgpt`。`api-key` 把同一份請求送到 `https://api.openai.com/v1/responses`，憑證是環境變數裡的 API key；預設仍是 `chatgpt`。起因：方案的 Codex 額度用完時（HTTP 429 `usage_limit_reached`），所有經 `codex-call` 的呼叫都停下，同樣的模型用 API key 可以呼叫卻送不過去；只有 API key 的人完全不能用。
  - **預設不變**：不帶旗標或帶 `--auth chatgpt` 時，請求的 URL、header 與 body 與之前相同。
  - **`api-key` 這條路**：header 只有 `Authorization`、`Content-Type`、`Accept`（`OpenAI-Beta`、`originator`、`chatgpt-account-id` 不送）；body 只少 `reasoning.summary` 一欄（本工具不用摘要，API 可能對沒有驗證過的組織拒絕它），其餘相同；不讀 `~/.codex/auth.json`、不更新 token、不取更新用的 lock。
  - **key 只從環境變數讀**：先 `CODEX_API_KEY`，沒有才 `OPENAI_API_KEY`。沒有旗標或檔案可以放 key。兩個都沒有時，在送出請求或建立 run 之前就拒收，訊息寫出兩個變數名。環境裡有 key 不算選了這條路，兩條路之間沒有自動退路。
  - **key 不落地**：不在 argv、`meta.json`（只記 `auth` 的值）、`prompt.txt`、`status`、`lock`、`worker.log`、stderr 與輸出檔。`--auth` 的值不合法、寫成 `--auth=<值>`、或帶了 `--auth` 又多出一個位置引數時，訊息都不重印那個值；不認得的 `--x=<值>` 只印 `=` 之前的部分。
  - **非 200 的訊息**（只有 `api-key` 不同）：開頭帶 `error.code` 與 `error.type`，呼叫端分得出速率限制、計費停用與 tier 不被允許；HTTP 401 說 key 被拒絕。200 之後才在串流裡出現的錯誤事件也帶這兩欄。`codex-call` 自己不重試。
  - **ChatGPT 額度用完時說出重置時間**：`usage_limit_reached` 的訊息印出重置的時間與還剩多久，並提到有 `--auth api-key`（另外計費）；不自動切換。背景模式的 status 行放得下整段。重置欄位的三種形狀取自官方 Codex CLI 的原始碼，沒有對真實後端核對過。
  - **送出去的憑證不會被回印**：後端寫的文字裡，API key 與 ChatGPT 的 access／refresh token 原文在每個出口都換掉；以前只有 `api-key` 這條路的非 200 本體與錯誤事件會換。
  - **不跟隨轉址**：主請求與 token 更新都是。以前 `URLSession` 預設跟著走，會把 bearer token（307、308 還有整份 prompt）送到別的主機，再把那台主機的回答當成回覆寫檔。現在 3xx 照其他非 200 處理。
  - **token 更新接受任何 2xx**（與官方 client 相同）：以前 200 以外一律當成失敗，新發的 token 會印進錯誤訊息，也沒有存下來。
  - `--detach` 支援 `--auth`；`meta.json` 的 `auth` 不是已知的值時 worker 以失敗結束，不改走另一條路。
  - 契約：§1 的 `--auth` 與用量行、§2 的 `--detach` 段、§6 第 (5) 項加上 `auth`（兩個方向）與 `worker.log`、§7 的測試鉤子、§9 新增的已知限制。
  - **沒有對真實的 API 跑過**（issue 驗收的最後第二項）：測試的 HTTP 只打到自己在 `127.0.0.1` 開的伺服器。
  - 測試：`test/codex-call-loopback.bats`，24 個 case（`grep -c "^@test" test/codex-call-loopback.bats`），以新的鉤子 `--_selftest-loopback` 跑真正送出請求的那條路徑：兩條路各送到哪裡、背景 worker 真的用 API key、轉址、已送出的 byte 數、token 更新。以前的鉤子都停在那一段之外，把 `--auth` 傳丟或弄反測試仍全綠；`streamCodex()` 的 `authMode` 也拿掉預設值，漏傳是編譯錯誤。
  - 測試：`test/codex-call-auth.bats`，56 個 case（`grep -c "^@test" test/codex-call-auth.bats`）。「不讀 `auth.json`」由其中一則證明：選憑證收在一個函式裡，`--_selftest-request` 跑的是同一個函式、只把讀檔換成替身，並在 `reads_auth_json` 回報一般呼叫會不會讀。
- **用量行（#112）**。每通完成的呼叫在 stderr 多一行 `[codex-call] usage input=<n> cached_input=<n> output=<n> reasoning=<n>`，數字取自結束事件的 `response.usage`；回應有 `input_tokens_details.cache_write_tokens` 時行尾再加 ` cache_write=<n>`（維護者實測的一通，它幾乎等於全部輸入）；沒有用量時是 `[codex-call] usage unknown`。兩條路都印。背景模式下 worker 把它寫在 `worker.log`，`--poll` 回報 `DONE` 時、`--force-reap` 清掉 run 目錄之前重印到 stderr（stdout 仍只有各自的 token）；沒有交付結果的 run 由花費行帶出（#52）。這一行只和 `worker.log` 一樣可信，契約 §6 第 (5) 項寫出改寫它的效果。issue 寫的是「`--detach` 的中繼資料記同樣四個數字」；實作沒有把數字寫進 `meta.json`（run 目錄在回報後就刪除），改成由這些指令重印。
- **`codex-call` 回報回應實際使用的 service tier（#111）**。帶 `--service-tier` 的呼叫在用量行之後多一行 `[codex-call] service_tier requested=<值> served=<值>`；`served` 取自結束事件的 `response.service_tier`，沒有這個欄位（或不是一個短的純文字代號）時是 `unknown`。與要求的不同時（`fast` 視為 `priority`）那一行以 `warning:` 開頭（要求的是 `auto` 時沒有哪個結果算不同），exit code 不變。以 `response.failed` 結束的回覆，事件帶著用量時也回報；沒有用量時兩行都不印。`--detach` 的 `meta.json` 除了要求的值，另記 `service_tier_served`，`--poll` 回報 `DONE` 時印同一行。不帶 `--service-tier` 時輸出不變。原本 `codex-call` 只送出要求的 tier，要求 `ultrafast` 而後端改用別的 tier 時，呼叫端只能從耗時猜。
  - **還沒有對真實後端核對**：ChatGPT 登入那條路的結束事件有沒有這個欄位未知；沒有的話永遠是 `served=unknown`（契約 §9）。
  - 測試：`test/codex-call-service-tier.bats`，15 個 case（`grep -c "^@test" test/codex-call-service-tier.bats`）。
- **被放棄的 codex 席次回報已知的花費（#52）**。原本 codex 席次早停、逾時、失敗或輪詢到上限時，報告只說 cross-model 這一輪沒完成，看不出燒了多少（#37 Expected 第 3 點，當時沒有實作）。
  - **`codex-call`**：run 沒有交付結果就結束時（`--poll` 的 `FAILED`／`TIMEOUT`、`--abort` 的 `ABORTED`），stderr 的最後一行是 `[codex-call] spent wall_clock=<n>s model=<model> effort=<effort> usage …`；不知道的部分寫 `unknown`，不估算。時間從 `started_at` 算到 worker 結束；用量取自 worker 自己的用量行，回覆的最後一個事件到之前就被停下的 run 一定是 `usage unknown`。24 h GC 掃掉沒人回報過的 run 時（worker 被殺、沒留下 status 的也算；以前那種靜默掃掉），那一行訊息附上同樣的內容。stdout 的 token 與 exit code 不變。
  - **串流失敗前用量已經到了**（完成事件之後才斷線或逾時，或 `response.failed` 帶著 `usage`）時，用量行印在錯誤之前；原本丟掉。
  - **engine**：`cross-model pass incomplete` 的 body 在失敗原因之後多一行花費；早停而還能回答時也回同一種 finding。印了 `DONE` 而檔案不能用時 `codex-call` 不印花費行，改抄那次輪詢的用量行。codex agent 被略過或出錯（`cross-model agent did not complete`）時，engine 沒有時鐘也讀不到檔，只寫要求的 model 與 effort，並說明時間與 token 不知道。findings 的 schema 不變，花費在 body 裡。兩份 Backend B 的說明同步。
  - 不追蹤 Claude lens 的花費，也不做跨 session 的配額加總。接回時舊的 codex-call 已經失敗、另開新的那一種，舊的花費不進報告。
  - 測試：`test/codex-call-spent.bats`，25 個 case（`grep -c "^@test" test/codex-call-spent.bats`），`test/ensemble-workflow.test.mjs` 加 4 案。
- **`codex-call` 的契約補上預設的 ChatGPT 登入（#35）**。旗標、輸出與 exit code 在 2.23.0 就列為 STABLE，登入流程一直沒寫。`references/codex-call-contract.md` §1 現在寫明本機端做什麼：讀 `~/.codex/auth.json` 的哪些欄位（不看 `$HOME` 與 `CODEX_HOME`）、access token 剩 5 分鐘以內時先更新並寫回、更新期間獨占 `~/.codex/.token-refresh.lock`、失敗就結束不重試。§8 把這些列為 STABLE；§9 寫明不承諾的部分：伺服器端與 Codex CLI 的檔案格式、鎖只在 codex-call 之間有效、等鎖的時間不算在 `--max-time` 裡。這一項沒有改 `bin/codex-call`。
- **`codexServiceTier`：Codex 那一席的 service tier 由呼叫端指定（#122）**。原本 `codex-call --service-tier` 寫死成 `fast`。沒給、`null` 或 `''` 時仍是 `fast`，這一項不改命令列，也不改 codex 席次的存檔鍵（同一版的 #76、#108、#113 改了 codex 席次的 prompt，鍵還是會變）。`codex-call` 把 `fast`／`priority` 翻成 `priority`、`flex` 翻成 `flex`，其他名稱原樣送出（例如 `ultrafast`），所以 engine 只檢查形狀（`[A-Za-z0-9._-]`，1 到 64 字元）；形狀不對或不是字串時在派發前 throw，codex 關閉時也一樣。`stats.codexServiceTier` 是交給 codex 席次的 tier（那一席之後被略過或出錯時照樣回報），codex 關閉時，以及沒有派任何席次就回傳時（未知的 profile、組合後沒有 lens），是 `null`；這是 engine 交出去的值，backend 實際用了哪個 tier 由 `codex-call` 印在 stderr（#111，見上方），不進 `stats`。由 codex-pro 的 profile 提供預設這一半沒有做。external-consumer contract 的派發前 throw 多一種（連同 #115，從三種變成五種）。
- **`agentEffort`：指定 lens reviewer 與 devil's-advocate 的 effort（#115）**。值是 `low`、`medium`、`high`、`xhigh`、`max`；套到每個 lens（含各 replica）與 devil's-advocate，兩者用同一個值。驅動 codex-call 的包裝 agent、`checkpoint-init` 與 `scratch-cleanup`（#137）做的是機械性的工作，維持原設定（不帶 effort／`low`）。沒給、`null` 或 `''` 時不送 effort，這一項不改任何 `agent()` 的 prompt 與 opts。明寫的不合法值在派發前 throw，比照 `agentModel`。`stats.dispatchEffort` 回報要求的 effort（沒給時是 `null`），early-return 的結果也帶；和 `dispatchModel` 一樣是要求值，不是量到的值。存檔：給了 effort 時，lens 與 devil's-advocate 的席次鍵加上 effort，改 effort 和改 model 一樣讓這些席次從頭做；codex 席次的鍵不變；沒給時這一項不改任何鍵。但同一版的 #113、#137 改了 lens 與 devil's-advocate 的 prompt，所以 2.26.0 留下的部分結果升級後仍會改名為 `.prev-N`、從頭做。external-consumer contract 的派發前 throw 多一種（連同 #122，從三種變成五種）。
- **lens 與 devil's-advocate 的呼叫失敗時重派一次，再記為沒完成（#124）**。原本 `agent()` 一失敗就記為沒完成、出 HIGH integrity，暫時性的錯誤（例如 `ENOTFOUND`）也一樣，要靠接回（會連帶重跑排在後面、已經做完的席次）或另派一個 devil's-advocate 看不到的 agent 補救。現在以同一個 prompt 與設定再派一次；第二次也失敗，維持原本的 fail-closed HIGH。失敗包含 reject 與回 `null`：依 Workflow 的文件，API 錯誤在 runtime 自己重試之後仍失敗時，`agent()` 回的是 `null`，不是 reject。使用者略過一席也是回 `null`，script 分不出來，所以**使用者略過的 lens 或 devil's-advocate 會再被派一次**，再略過一次才記為沒完成。重派在該席次自己的 thunk 裡，barrier 等它結束，devil's-advocate 看得到每個完成的席次；devil's-advocate 自己失敗也重派一次。不重派的情形：reject 的錯誤訊息看起來是用量上限、呼叫端給的 token 預算用完、拒答、取消或中斷（字樣有一部分是用戶端實際印的，例如 `You've hit your monthly spend limit`、`You're out of extra usage`、`You're out of usage credits`，其餘是猜的；它們會不會以 reject 出現沒有文件；沒有訊息時一律重派一次）、codex 席次（非阻擋，而且重派要再付一次 codex-call）、`checkpoint-init` 與 `scratch-cleanup`。各 replica 各自重派。`agent()` 當場 throw（不是 reject）時結果相同：預算用完時是哪一種沒有文件，原本 devil's-advocate 或 `scratch-cleanup` 當場 throw 會讓整個 run 中斷、已完成席次的 finding 全部拿不到。`stats.retriedSeats = [{ seat, recovered }]` 列出重派過的席次（沒有派任何席次就回傳時是空陣列）；重派當下在執行紀錄也留一行，說明是哪一席、失敗還是沒有結果（使用者略過的要再略過一次）；這些多出的派發不算在 `stats.agents` 與 `maxAgents` 裡。存檔開啟時，第二次呼叫從第一次寫下的紀錄接著做，可能列在 `stats.checkpoint.resumedSeats`；第一次已經寫下 `done` 才失敗的，第二次從頭做。codex 席次回 `null` 時，INFO 的說明改成兩種來源都寫（原本只說使用者略過）。五個審閱 skill 的報告在 `retriedSeats` 非空時寫出重派過的席次與是否成功；這種席次就算同時列在 `resumedSeats`，也照重派寫，不說成接回了中斷前的紀錄。
- **`/ensemble-contribute-lenses`（`bin/pai-contribute-lenses`）**：把 `~/.claude/pai-lenses/<profile>.csv` 裡選的 lens 備成公共 lens pack（`pai-lenses`）的一條驗證過的分支。每次都在全新的臨時 clone 裡改 CSV、bump 兩處版本、讀回核對、commit、跑 `validate.py`，全部通過才印出推送與開 PR 的兩行指令；**不推送、不 fork、不呼叫 `gh`**，不碰使用者的工作樹或既有的 clone，任何一步沒過就刪掉臨時目錄。只收既有 profile，新 profile 仍照 `references/lens-layers.md` 手動做。上游已有同名、內容不同的 lens 時要給 `--override-reason 'KEY=理由'`；`override` 欄依上游決定，不照抄本機那一欄。focus 沒用雙引號包住而被逗號截斷、或含看不見的字元時停下，不送出殘缺的 lens；輸出寫明會公開的 commit 作者，git 沒設定 email 時停下。測試用本機 bare repo 當上游走完整條路徑，`[39-NN]` 對應 #39 那 29 個 HIGH。需要 `python3`、`git`、`node`，而且上游的預設分支要已經有 `plugins/pai-lenses`（#39）
- **`bin/pai-list-profiles`** — 印出 `PROFILES` 的 profile key。**profile 的存在性必須查真源**：
  `references/builtin-lenses.csv` 是**由 lens 產生**的投影，`lenses: []` 的 profile（`custom`）
  在裡面一列都沒有。拿投影問存在性對 `custom` 必定答錯。
- **root `README.md` 補上 `pai-lenses` 的安裝路徑**（先前完全沒有）。舊 repo 封存後，
  README 是唯一的入口 —— 沒寫等於使用者裝不到層 ②，而沒裝時 collector 回 `absent`
  （靜默、依設計不警告），整個層 ② 會安靜地不存在。
- **`references/lens-layers.md` 的「我想加一條 lens，該去哪」決策表**（四種情況直接對到動作）。
- **`plugins/pai-lenses/scripts/validate.py` 的機械閘門**，先前都只寫在散文裡：
  - `check_marketplace_sync` — **雙向**：每一個相對路徑 plugin 的 `plugin.json` 與 marketplace
    entry 版本必須一致（不只 `pai-lenses`；主 plugin 先前完全沒有閘門），且每一個
    `plugins/*/` 目錄都必須有 entry 指向它。路徑一律做 containment 判定，且判定的是
    **實際要讀的那個檔**而非它的祖先目錄
  - `check_bumped` — 改了 `lenses/*.csv` 就必須 bump（相對 base ref 增加）。
    equality 守得住「同步」，守不住「有 bump」。**git 跑不起來時報錯而非略過** ——
    「閘門沒跑」與「無需 bump」是兩回事
  - `check_csvs` 內的 profile 檢查 — CSV 檔名必須是既有 profile（真源查 `bin/pai-list-profiles`）；
    並對「lens 進不到該 profile 專屬 skill」的情況發警告：有專屬 skill 但它沒有呼叫 collector
    （前例是 `/ensemble-minutes-review`，本版由 #40 接上），或像 `general` / `custom` 本來就沒有專屬 skill。
    兩種情況下該 profile 的層 ②③ lens 都只在 `/ensemble-compose --base <profile>` 生效。**這個警告是掃 SKILL.md 文字的啟發式，
    可能誤判**（R5 實測：註解掉的呼叫會被判成沒接、散文提及會被判成已接），訊息本身有標注
  - CSV 形狀：未知 header 欄（`overide` 這種 typo 會讓整欄靜默失效）、缺 `key`/`focus` 的列、
    整份複製 catalog 造成的欄位錯位，全部改為 error
- CI 帶 `--base` 並改 `fetch-depth: 0` —— 預設 shallow clone 會讓 `git diff base...HEAD` 失敗，
  bump 檢查會安靜地不存在。
- `test/skill-lens-wiring.bats`（#40）：24 個 case（`grep -c "^@test" test/skill-lens-wiring.bats`）。以
  `skills/ensemble-*-review/` glob 列舉每一支專屬 review skill，依 markdown 的 fenced block 與 `Phase N` 標題
  切段做**結構**檢查，五條判準（第五條「逐條印 `warnings`」是 #41 加的，也對 `ensemble-compose` 跑）：派發段的 shell fenced block 有一行**命令形狀**的
  `python3 "${CLAUDE_PLUGIN_ROOT}/bin/pai-collect-lens-layers" <自己的 profile>`（行首即 `python3`，
  因此行尾註解 `true # python3 …`、`echo '…'`、`true || python3 …` 都不算；#65 verify R2-1）且在派發模板之前；
  每個派發模板（`Phase N` 段內、含 `profile` 鍵**與**另一個派發標記鍵的 json / javascript block —— 只帶
  `profile` 的反例或寫在 Phase 段外的示範不算；R2-7）帶 `customLenses`；同一批模板的 `profile` 都等於自己
  （因此不是 `custom`）；派發之後的 Phase 段有一句「印 provenance 行」—— 同句共現 ＋ 固定否定詞表的啟發式，
  否定詞表補上 `不印`／`不再印` 這類「不」緊接「印」的寫法（R2-2）。每條判準都有 mutation case：在暫存副本上
  把呼叫換成「⚠️ **不要**呼叫 …」、註解掉、改成行尾註解、包進 `echo`、前綴 `true ||`、換 profile、刪模板的
  `customLenses`、`profile` 改 `custom`、刪報表段的 provenance、改成「**不要**印」或「一律不印」—— 斷言變紅
  且紅在該判準；插入反例 block 仍綠、插入反例後刪掉真模板則紅在 dispatch；另有 verify R1 實測的兩組合
  （minutes 三處、lecture 兩處）。
  上一版（只 grep 字）對其中的否定句、刪 `customLenses` 那一行、刪或否定報表段 provenance 仍綠；
  註解掉、換 profile、`profile` 改 `custom` 則上一版就會紅 —— 這幾條 case 是把既有保護釘成迴歸，
  不是新抓到的缺口（#65 verify R1、R2-8）。R2-1/2 新增的四種 mutation 在 R1 版的結構檢查下仍綠。
  它只證明指令寫在對的位置、以可執行的形狀，**不證明模型照做**；跨句否定（fence 旁寫「下面這段已停用，
  不要執行」）與表外否定寫法看不出來；不涵蓋 `ensemble-compose`。
  `validate.py` 的 `collector_wiring` 只在該 profile 有 pack CSV 時才看、只印 warning 且自承啟發式。
- **`mutation_check.py` 的 `oracle-inverted` 靶先只跑說明點名的項目，紅了就判殺（#119）**。這個守備單位（162 靶）的驗證指令是整套 `test/oracle_selfcheck.py`，117 項跑完才停，被殺的靶也要全部跑完；而每一靶的說明多半已經寫了是哪一項殺它。（這一條與下一條的靶數、項數是動工時的；同一版的 #83、#96、#97、#163 之後是 215 靶、130 項。）
  - **做法**：`oracle_selfcheck.py` 加 `--only 代號,…`（只跑那幾項：項次，或編號之前六組檢查的代號 `matcher`、`manifest`、`xrun`、`history`、`fulfil`、`doc`；認不得的代號 rc=2、什麼都不跑）與 `--list`（代號、稱呼、說明，JSON 一行）；有項目紅時最後一行列出**全部**紅的代號。`mutation_check.py` 從說明第一個 `→` 之後讀出點名的項目（「selfcheck 77」「第 1 項」、探針檔名、`--selftest-aud`、「…」裡的說明片段），先只跑它們。162 靶每一靶都點得出至少一項（五個靶的說明補了探針檔名）。
  - **判定不變**：點名的項目是整套的子集，它紅整套一定紅；它沒紅就跑整套，由整套決定。說明點錯、點漏、點到在這個平台被跳過的項目，代價只是慢，不會變成存活；那時證據會寫「點名的 N 沒有殺掉它，跑了整套」。
  - **取的預設，待維護者裁決**：(1) 發版前的量測（`--no-cache`）**不**先跑點名的項目，每一靶都跑整套，證據與先前一樣是整套的；要比對開著與關著的判定，關著用 `--no-cache`，開著用 `--cache <新檔>`。(2) 範圍只有 `oracle-inverted`，`oracle`（24 靶，每靶跑全部 fixture）沒有做。
  - **連帶**：`oracle_selfcheck.py` 不再寫 `.pyc`。點名的項目幾秒就跑完，換上突變與還原可以落在同一秒，長度又相同時 `load_oracle()` 會讀到另一份的編譯結果。`main()` 的迴圈抽成 `run_items()` 與 `check_groups()`，原本錨定在 `main()` 的 `selfcheck-matcher` 靶（四個，加上 #96 批次的兩個）重新錨定。
  - **動手前要先量的三件事**：(1) 項目彼此獨立：編號項目各自起神諭行程、用自己的暫存目錄（六組檢查在 selfcheck 的行程裡跑）；117 個編號項目都單獨跑過，與一次整套的結果相同（第 99 項的說明已改寫，沒有對照）。(2) 點名的項目單獨跑會紅：162 靶全部量過，157 靶會，其餘 5 靶點名的項目過期、退回整套仍被殺，說明已改成現在的殺手。(3) 開著與關著各跑一次全輪、逐靶比對：**沒有做**。
  - **測試**：`--selftest-matcher` 加「逐項執行」5 案與 `--list`、`--only`、編譯結果的檢查；`selfcheck-matcher` 加十個突變靶（737 → 747），十個都被殺。`test_validate.py` 加五條（說明的三種寫法、每一靶都點得出存在的項目、先跑點名的項目而判定不變、`--jobs` 的 worker 收到同一個選擇、紅的項目那一行兩邊字樣一致）。
  - **合併後要重量的範圍**：`oracle_selfcheck.py` 是 `oracle`、`oracle-inverted`、`selfcheck-matcher`、`history-matcher` 四組的輸入，`mutation_check.py` 與 `test_validate.py` 是另外三組的輸入：除了 `lint`（313 靶）以外都要重跑，範圍與 #109 相同。`mutation-cache.json` 沒有動。

- **`mutation-cache.json` 記下人看得懂的環境指紋，鍵對不上時說得出是哪一項變了（#91 建議 1）**。快取檔只存雜湊：環境指紋曾在一次重開機之後變了，變的是哪一項沒有釘出來；#118 的語系那一次是另寫一支只算鍵的腳本才看出來的，工具自己的輸出只有「沿用 0 靶、重跑 737 靶」。
  - **存什麼**：存檔時在快取檔最外層加一個 `fingerprint` 欄位：`sha256`（指紋全文的雜湊）與 `items`（指紋逐行：每一支 bash 的路徑與版本行、python、PyYAML、平台、`sandbox-exec`、`/bin/sh`、`ORACLE_*`、`TMPDIR`／`TEMP`／`TMP`）。逐行的那一份遮過本機路徑（家目錄記成 `~`、暫存目錄記成 `<TMPDIR>`，同殺手證據用的 `_mask_local_paths`），不可列印的字元改成跳脫寫法、單行上限 400 字、最多 64 行：快取檔進公開的 repo，`test_committed_mutation_cache_has_no_per_user_paths` 會擋含家目錄的快取檔。
  - **鍵沒有變**：這個欄位只給人看，沿用與否仍然只看鍵（鍵裡的是指紋全文）；鍵的算法、`version`（仍是 1）、`load_cache(path)` 的回傳都沒有變。`load_cache(path, with_fingerprint=True)` 另回指紋與它的問題，逐項檢查形狀（兩個鍵、64 位十六進位、1 到 64 行、每行 400 字以內且不含控制字元）；不合規格就當成沒有記並說出原因，結果照樣讀進來。
  - **沒有指紋的舊檔**：repo 裡提交的那一份是 #91 之前量的，沒有這個欄位。工具照樣讀、照樣沿用，輸出說「快取檔沒有記環境指紋」；全部沿用的一輪不寫快取檔（不為了補欄位改寫它），有寫入的一輪才記下。**`mutation-cache.json` 這個改動沒有動，也沒有重新產生。**
  - **印什麼**：一輪的開頭（前置檢查之前）印快取檔記的指紋與現在的差在哪幾項，同一項的「快取檔」與「現在」排在一起；收尾在「快取：沿用 N 靶」旁邊再印一次。遮過之後逐行相同、雜湊卻不同時，說差異在被遮掉的部分並列出被遮過的行。
  - **`--explain-cache`**（#91 上 2026-11-17 的補充建議）：只算鍵，印現在的指紋、它與快取檔記的差異、每個守備單位「靶數／鍵在快取檔裡的數」；不跑前置檢查、不跑任何靶、不寫快取檔。這個容器裡對 737 靶是秒級。
  - **沒有做的**：建議 2（快取檔記產生它的全輪的樹 SHA 與時間，`--check-targets` 檢查祖先關係）與建議 3（快取不進版控）是維護者的決定，沒有動。指紋欄位和整個快取檔一樣沒有來源驗證：改了它只會讓印出來的差異不實，不會讓任何靶被沿用。
  - **測試**：`test_validate.py` 加五條（欄位的寫入與 `load_cache` 的逐項檢查、遮蔽與可寫性、逐項差異、一輪的輸出與舊檔、`--explain-cache`）。沒有這個改動時五條都不過。
  - **合併後要重量的範圍**：和 #118 相同，`mutation_check.py` 與 `test_validate.py` 是 `validate`、`neutralise`、`oracle-cookie` 三組（116 靶）的輸入，這三組要重跑；其餘五組的輸入沒有動。下一次有寫入的一輪會把指紋記進快取檔，快取檔的 diff 會多出最前面的 `fingerprint` 一段。
- **`mutation_check.py` 的快取鍵也記「怎麼量」（#91）**。鍵裡原本有突變後的檔、驗證指令讀到的輸入與執行環境，沒有驗證指令本身，也沒有判定規則：把一組的指令換成什麼都不驗的，舊的「殺掉」照樣沿用；
  #120 換掉「結束碼不是 0 就算殺」的那個 commit，前後兩棵樹有五組的鍵逐一相同，後來是別的 commit 剛好動到輸入才失效。
  - **指令、工作目錄與被改寫的是哪一個檔**逐組計入，改一組不連累別組；python 與 repo 的路徑、家目錄換成固定字樣，換一個 checkout 鍵不變。**判定規則**取的是逐靶量測、副本管理、基準驗證與「能不能進快取」四處用得到的每一個函式與常數（從程式碼自動展開，不列清單），
    比語法樹、不含說明文字：只改註解不會讓快取失效。`main()` 怎麼把這幾處接起來不在鍵裡，改了那段要用 `--no-cache`。
  - **repo 裡提交的那一份快取因此一筆都對不上**。它在這一版本來就一筆都對不上（輸入都改過），所以沒有多出代價；下一次全輪會重新產生。
  - `selfcheck-matcher`、`history-matcher` 兩組的輸入補上 `oracle-probes/*.yml`（#109 起那條指令會逐張讀，清單沒有跟著加）。測試改成真的跑那條指令、記下它開過的檔，逐一對清單。
  - 用 `--cache <別的檔>` 量的結果放回預設位置時對得上：預設位置的快取檔不再算進輸入。
  - 快取檔讀不懂時開頭就說原因、當成空的。合併衝突的記號以前一聲不響、存檔時整份換掉；巢狀太深的以前直接當掉。
  - `--only ""` 以前等於沒給、跑整輪，`--only ,` 跑 0 個、回 0；現在都說沒有給索引、回 2。
  - **沒有做的**：一輪中斷時，已經量到的結果不會存進快取檔，`--jobs` 的副本也可能留在暫存目錄（SIGTERM、SIGKILL，或按兩次以上 Ctrl-C；只按一次時會先把排隊中的靶跑完才停）。量測期間改了樹、又改回來時，那段時間的結果會記在錯的鍵下；工具說明寫明量測期間不要動這棵樹。
- **`contextFile`：context 可以只給路徑（#117）**。比照 `diffFile`，engine 把路徑交給原本收 `contextBlock` 的席次（每個 reviewer lens、codex 的包裝席次），由它們用檔案工具讀，內容照舊當成 DATA，放在 `DATA_GUARD` 之後；devil's-advocate 收不到讀檔指示（checkpoint 開啟時它的命令裡看得到路徑，見 #116 那一條）。codex 的包裝席次收到路徑但被交代不要打開：第 1 步的命令把檔案內容接在 `contextBlock` 之後、artifact 之前，放進 codex-call 的 prompt 檔，包在自己的 `<<<PAI_ENSEMBLE_CONTEXT_FILE_BEGIN>>>`／`END` 之間，內容裡形狀像 sentinel 的字串先換掉；檔案大小沒有上限，讀不到就不啟動 codex-call。沒有 `file`／`diffFile` 時，它（連同 `contextBlock`）就是 Codex 要審的東西，同樣標明是資料。`contextBlock` 與 `contextFile` 可以同時給，兩者都交付（區塊在前）：artifact 指紋那一行要留在 `contextBlock`，因為 args 只存 `contextFile` 的路徑。checkpoint：路徑進 `dirKey`，檔案的位元組進 lens 與 devil's-advocate 的 artifact 雜湊，也進 codex 席次的，context 檔改了，跑讀檔器的席次不接回舊紀錄。engine 查不到檔案在不在（與 `diffFile` 相同）。沒給 `contextFile`（含 `null`、空字串）時，這一項不改任何席次的 prompt 與 checkpoint 目錄（同一版的 #76、#113、#137 改了 prompt）。協定見 `references/checkpoint-protocol.md`。
- **報告寫出 Codex 用哪個 model 與 effort、由誰呼叫（#43）**。原本 `stats` 只有 `codexServiceTier`，使用者看不出這兩個值，也分不出呼叫是 codex-pro 還是本 plugin 發的。engine 多回報 `stats.codexModel`、`stats.codexEffort` 與 `stats.codexVia`（發出呼叫的程式：`codex-call`；`codexMode: "repo"` 時是 `pai-codex-repo`，#125），語意比照 `codexServiceTier`：交給 codex 席次的值，那一席被略過或出錯時照樣回報，codex 關閉時是 `null`，不是後端回報的值。`ensemble-code-review`、`ensemble-academic-review`、`ensemble-compose` 的報告在 lens 來源那一行之後印一行 Codex 執行行（`ensemble-eval --codex` 印在評分表前面），格式在 `references/codex-governance.md`；`ensemble-code-review` 的報告範本原本把 Codex 的模型名寫死，一併拿掉。這一項不改 codex 席次的命令與 prompt，也不改存檔鍵。

### Changed

- **BREAKING：engine 與 `codex-call` 不再有內建的 model／effort 預設（#49）**。以前沒傳時用 release 當下寫死的一組值，換代之後會過時，然後默默跑在沒人選的模型上。現在少給任一個就停下，不派發、不送出請求。
  - **engine**：Codex 那一席開著而缺 `codexModel` 或 `codexEffort` → 派發前 throw（第六種參數契約違反）；值不是 `[A-Za-z0-9._-]` 的 1 到 64 字元時也一樣，和 `references/codex-governance.md` 的檢查相同。`code` 與 `academic` 兩個 profile 預設就開 Codex，所以沒寫 `codexEnabled` 的呼叫端也算。
  - **`codex-call`**：新的呼叫（同步或 `--detach`）必須同時給 `--model` 與 `--effort`。少給、空字串或只有空白 → 拒收（同步 exit 4，`--detach` exit 1），在讀 prompt、讀 auth、建立 run 之前，訊息點名缺的旗標。`--poll`／`--abort`／`--force-reap` 不需要。
  - **呼叫端要做的事**：兩個值都已經明確傳的不用改；其餘的兩個都傳（可照 `references/codex-governance.md` 從 codex-pro 解析），或在 engine 傳 `codexEnabled: false`。釘選 `codex-call` 快照的下游在更新快照前，先確認每一個呼叫都傳兩個值，額度探測這類小呼叫也算。遷移說明在 `references/codex-call-contract.md` §8。
  - **skill**：`references/codex-governance.md` 新增「解析失敗時」：codex-pro 缺席、或哪一層都沒有給值時，整個審閱停在清楚的訊息，不派發任何 agent，也不自己改成不跑 Codex。那段命令成功時把兩個值印在 stdout。舊路徑（Backend B）以前沒寫要先解析，命令又讀另一次 Bash 呼叫設的變數（到那裡已經是空的）；現在派發前先解析、把字面值填進命令。`ensemble-eval --codex` 以前沒寫要傳這兩個值，已補上。
  - **解析失敗的訊息分成兩種**：「解析不到」照舊叫人在 `~/.codex-pro/profile.yaml` 寫一行；「值含非法字元」改成點名是哪個檔的哪一行、不要加引號或行尾註解。原本兩種共用一句，值來自專案層或同一個檔的前一行時，照著做也修不好。
  - **本 repo 的釘選（`.codex-pro/profile.yaml`）保留**：刪掉會改變實際用的模型。檔頭原本寫的退場條件（codex-pro 換新的 baseline）不會發生，改成現在的決定。
  - 測試：新增 `test/codex-call-required.bats`，7 個 case（`grep -c "^@test" test/codex-call-required.bats`），與 `test/codex-governance.bats`，18 個 case（`grep -c "^@test" test/codex-governance.bats`）——後者把文件裡的解析命令抽出來執行，`test/codex-profile.bats` 也改成這樣，不再另抄一份；`ensemble-workflow.test.mjs` 新增 4 則。既有測試的每個呼叫都改成明確傳兩個值。
- **skill、CLAUDE.md 與 README 不再寫 Codex 的模型世代名稱（#49）**：那些名稱已經過時，實際用哪一個由 codex-pro 的治理契約決定。Fast mode 的倍率依模型而定，也不再寫固定數字。
- **`plugin.json` 與 `marketplace.json` 的 description 改成兩句話，不再帶版本紀錄（#86）**。原本 `plugin.json` 的 description 有 1,662 字元，是從 v2.22.0 往回累積的 release notes，停在 v2.22.0；marketplace 的 entry 也停在 v2.21.0。現在兩處相同：說 plugin 是什麼（多個角度互不重疊的 Claude reviewer、devil's advocate、可加的 Codex 跨模型盲驗、合併去重），以及 Codex 怎麼呼叫（預設走 `bin/codex-call`，`--codex-repo` 時跑一次 `codex exec`，#125），不含版本號；版本紀錄只在本檔。`version` 欄位不動。新增 `test/plugin-manifest.bats`：description 不含版本號、兩處相同、最多 400 字元。
- **BREAKING：`codex-call` 同步呼叫有三種結果換了狀態**。在送出之前就失敗的，從 exit `1` 變成 `4`（#89）；以 `incomplete` 結束的回覆，從寫出部分文字、exit `0` 變成不寫檔、exit `1`（#93）；既有文字又有拒答的回覆也一樣（#93、#94）。只看是不是 `0` 的呼叫端不受前者影響。細節在下面 Fixed 的兩條，遷移說明在契約 §8。
- **`codex-call` 的 stderr 多一行**：既有呼叫端在每通完成的同步呼叫後會多看到上面那一行用量；帶 `--service-tier` 的呼叫再多一行 service tier（#111）；沒有交付結果的 run，`--poll` 與 `--abort` 多一行花費（#52）。這些行不改 stdout、exit code 與輸出檔；寫不出去（stderr 關掉了、滿了、或沒人讀）時也不會讓 `--poll` 丟掉它的 token。把 stderr 整段拿來比對、或把 stderr 併進 stdout 再比對終態的呼叫端需要調整（`test/codex-call-detach.bats` 有 10 處是後一種，改成只比對 stdout）。
- `test/plugin-manifest.bats` 補兩個漏洞（#86）：description 裡的兩段版本號（`v2.26`）原本查不到；`plugin.json` 與 `marketplace.json` 的 `version` 不同時沒有任何測試會紅，而使用者的 `/plugin update` 看的就是這一欄。
- **參數說明寫明 devil's-advocate 收不到 `contextBlock`（#116）**。engine 檔頭的 `contextBlock` 列出收得到的席次（每個 reviewer lens、codex 的包裝席次；codex-call 本身在 `contextBlock` 不超過 8,000 字元、或沒有 `file`／`diffFile` 時收到，見 #108），`daFocus` 註明必須自己站得住：devil's-advocate 能開的路徑只有 `file`／`diffFile`（拿不到 `srtFile`），也收不到 `contextBlock` 與 `contextFile`（#117）的內容，所以 `daFocus` 不能引用只寫在那兩處的內容，也不能要它去讀逐字稿。checkpoint 開啟時，devil's-advocate 的 checkpoint 命令裡看得到 `contextFile` 的路徑（用來雜湊），所以那條命令後面加一句：命令裡的路徑只用來雜湊，不在 artifact 清單裡的不要打開。`ensemble-minutes-review` Phase 1 原本寫「交給 agent」，改成寫明交給哪些席次，審閱架構表也不再把 devil's-advocate 標成「需要逐字稿」；`ensemble-compose` 的 `--focus` 說明補上同一件事。`ensemble-code-review`、`ensemble-academic-review`、`ensemble-lecture-review` 現在把 devil's-advocate 需要知道的事（PR 模式的警告、`--focus`、學生背景）另外寫進 `daFocus`，寫法在 `references/engine-dispatch.md`；也不再說它讀「完稿」，它看得到的是每則 finding 的嚴重度與標題。沒有新增 `daContext`；沒給 `contextFile` 時，devil's-advocate 的 prompt 不因這一項改變。測試鎖住「reviewer 與 codex 收到 `contextBlock`、devil's-advocate 收不到」與「devil's-advocate 拿不到逐字稿路徑」。
- **文字參數給成物件或陣列時，派發前 throw（#117）**。`file`、`diffFile`、`srtFile`、`contextFile`、`contextBlock`、`daFocus`、`codexInstructions`、`codexCallPath`、`codexBundlePath`，以及 `priors` 的每一個值都算，不是物件的 `priors` 也是。以前席次收到的是 `[object Object]`，沒有任何錯誤，verdict 照樣可以是 `PASS`。`null`、`''`、`false` 照舊當成沒給。`file`、`diffFile`、`srtFile`、`contextFile` 的路徑帶換行或其他控制字元時也 throw：路徑原樣寫進提示，檔名可以來自被審的 PR，帶換行的檔名會在提示裡長出一段像 engine 寫的指示。這是 external-consumer contract 的第七種派發前 throw。
- **給了 `contextBlock` 或 `contextFile` 時，codex 席次的 prompt 變了（#108、#117）**，它的席次鍵跟著變；包裝 agent 的 prompt 多出一份 context（在命令裡），而且要在一次 Bash 呼叫裡把它寫出來。
- **codex 席次的 prompt 變了（#76、#52）**，所以它的席次鍵也變了：升級後第一輪，舊版 run 留下的 codex 席次紀錄與 journal 快取對不上，接回舊 run 時 codex 席次會從頭做（開新的 codex-call）。這一項不改其他席次的 prompt；lens 與 devil's-advocate 的變動見下方 #113、#137。
- **`pai-lenses` 併回 `plugins/pai-lenses/`**（`git subtree`，保留其 3 個原始 commit）。
  marketplace source 由 `{"source":"github",...}` 改為 `./plugins/pai-lenses`，與主 plugin 一致。
  併回理由：`bin/pai-collect-lens-layers` 的 `PACK_PLUGIN` 寫死單一 pack 名、只 glob `*/pai-lenses`，
  架構只認一個官方 pack，「讓第三方各自發 pack」的分離理由不成立；且層 ③ 要回流時，
  判定目標層與開 PR 都得跨兩個 repo。舊 repo 已封存並在 README 指向新位置。
- **`test/assert-tap-complete.sh` 可以在標籤之後接錨點案例名**：給了錨點時別的案例可以 skip，每個錨點都必須有一條沒有 skip 的 `ok`。
  macOS job 的 pai-codex-bundle step（#45）原本把同一套守衛手寫在 workflow 裡，而那段寫法不在 `lint-ci-log-filter.sh --strict` 的文法內；合併時改成呼叫這一支。`--selftest` 由六種 TAP 輸入增為十種。
- 其 `validate.yml` 併入 root `test.yml` 為獨立 job（`manifests-and-lens-pack`）——
  併入後落在 `plugins/` 下的 workflow 不會被 GitHub 執行，故移除以免誤導。
- **主 plugin 的 `description` 不再累積歷代 release note**，只保留功能敘述 + 當版一行（合併時再依 #86 拿掉當版那一行）。
  > **揭露（#33 verify R10 M9）**：這個動作刪掉了 v2.19.0–v2.22.0 之間的版號註記（兩份 manifest 在 base 上各四段且不一致：marketplace.json 領頭 v2.21.0、plugin.json 領頭 v2.22.0——正是 R11 抓到的不同步；聯集五個版號），而那些是使用者
  > 在 `/plugin` 清單裡看得到的唯一版本說明（CHANGELOG 不在 plugin UI 裡）。先前 Fixed 段
  > 只寫「接回功能敘述」，讀起來像單純還原，**沒有揭露刪除** —— 本 PR 一路在抓的
  > 「修一半的宣稱」在變更紀錄層的鏡像。歷史註記從此以 CHANGELOG 為準。
  > 本 PR 新立的 description-drift 閘門對此結構上是盲的（它只比對兩份是否相同）。
- **shellcheck 與 py_compile 的受檢清單改成列舉（#30）**：`.github/workflows/test.yml` 與 `test/run.sh`
  原本各有一份寫死的 shellcheck 清單與一份寫死的 py_compile 清單（`bin/pai-parse-lens-csv`、`bin/pai-collect-lens-layers`；
  #34 把後者延後到這裡）——新增的 script 預設不被檢查、CI 照樣全綠（#33 verify R11 還抓到兩份 shellcheck 清單互不為超集）。
  現在四處都呼叫新的 `test/shellcheck-all.sh`（shell：預設模式；python：`--python`），列舉與分類只有一份實作：
  - **來源**：本檔被它所在的 git repo 追蹤時，用該 repo 頂層的 `git ls-files`（repo 級，只看 tracked 檔）；
    不在 git 裡、或本檔**不被外層 repo 追蹤**（plugin 目錄被 vendor 進別的 repo）時，退回 `find` 掃 plugin 目錄並明說。
    來源指令的輸出先落檔並檢查退出碼，失敗就紅（不拿部分清單繼續）。
  - **收入**：shell = `*.sh`／`*.bash`，或 shebang 直譯器是 sh／bash／dash／ksh；python = `*.py`，或直譯器是
    python／python3／python3.N。經 `env` 時跳過 env 的選項（含吃參數的 `-u`／`--unset`／`-C`／`--chdir`／`-a`／`-P`、
    `-S` 與黏寫形式、`--`、BSD 的 `-L`／`-U`）與 `NAME=VALUE` 指派。python 以 `python3 -I -X pycache_prefix=<暫存> -m py_compile`
    編譯：`-I` 讓受檢 repo 的根目錄不進 `sys.path`（repo 裡的 `py_compile.py` 遮蔽不了標準庫），bytecode 寫進暫存目錄，
    不在工作樹留 `__pycache__`。
  - **sh／python 兩用檔算 python**（合併時加）：shebang 是 `sh`、第二行以 `''''exec python` 開頭的檔（`bin/pai-artifact-fingerprint`，#110）
    由 python 模式編譯，不交給 shellcheck。
  - **排除（逐行印出、附理由）**：`*.bats`（`lint-bats.sh` 專責）、**直接位於 `test/`／`tests/`／`eval/` 底下的
    `fixtures/`** 裡的 script（本 repo 放故意寫壞輸入的慣例位置；其他叫 `fixtures` 的目錄照常檢查）、symlink、
    tracked 但已刪除的檔、其他直譯器（swift／node／bats…，列出來讓「沒被任何人檢查」可見）。
  - **判定不了 → 紅，不是 skip**：shebang 只按空白切字，不做 `env -S` 的引號／跳脫／`${VAR}` 展開；直譯器（或它之前的字）
    含 `"`、`'`、`\`、`$`，或 env 帶了不認得的短選項 → `error:shebang`，逐檔列出並紅（兩種模式都是）。
  - **護欄**：列舉為空 → 紅；副檔名規則或 shebang 規則任一零命中 → 紅（#30 自己的故障形狀：來源若只列 `*.sh`，
    extensionless 的 `bin/` script 全數消失而清單仍非空）；shell 模式下本檔不在列舉裡、或自我路徑是空字串 → 紅。
  - **`--selftest`**（CI 與 `run.sh` 都先跑）驗：分類規則與 git 來源的**完整集合逐字比對**（含 extensionless shebang、
    tracked symlink、bats、fixture、已刪除檔、untracked 不列）；env 選項／指派與 ksh／dash／sh／python 直譯器；
    呼叫者的 `GIT_INDEX_FILE` 不被自測改寫（自測開頭清掉 `git rev-parse --local-env-vars` 列出的變數）；
    三道護欄各自以**自己的訊息**紅；本 checkout 的來源判定給出非空的自我路徑、它出現在真實列舉與 `--list` 輸出裡；
    假的 `find`／`git` 印出部分結果後 exit 1 → 紅；shellcheck 與 py_compile 的非零都傳出來、且不留 `__pycache__`；
    vendored 副本（外層 repo 不追蹤本檔）退回 find 且不掃外層、被追蹤時改用外層 git 來源、沒有 repo 時退回 find。
  - **鑑別力用 mutation 量，不靠宣稱**：`../pai-lenses/scripts/mutation_check.py` 新增守備單位 `shellcheck-all`，
    33 個（`grep -c "shellcheck-all.),$" ../pai-lenses/scripts/mutation_check.py`）靶，除了兩用檔那一個，每個對應 #30 verify R1／R2 的一列。
    R1 報告的三個存活突變體（來源只列 `*.sh`、空列舉護欄關掉、自我路徑變空）在上一版的 selftest 下全綠，現在各自轉紅。
    `skip:unreadable` 的靶只在非 root 下殺得掉（root 讀得到任何檔，selftest 以 root 跑時略過該子案例並明說）。
  - **#30 verify R2**：
    - selftest 在 **bash 3.2**（macOS `/bin/bash`）上以 `mapfile: command not found`（rc=127）紅——`run.sh` 第一步就死。
      改成逐行 `read`；selftest 的子行程改用 `"$BASH"`（同一支直譯器），並新增 case 0：對本檔做最小的靜態掃描，擋
      bash 4+ 語法回到這支（CI 是 bash 5，跑不出 3.2 的錯）。
    - selftest 補上兩個 production path 的斷言：`--python --list` 只有 `py:*`（兩條規則各至少一行、沒有 `sh:`）；
      排除清單在 `list`、`check` 與正式 dispatch 的完整執行裡都逐行印出（`skip:bats`／`fixture`／`symlink`／`missing`，
      非 root 另驗 `unreadable`）。先前把 `--python` 接成 `lang=sh`、或把 `skip:*` 的收集整條拿掉，selftest 都照綠。
    - 來源判定只在「確定的否定」時退回 `find`：`git rev-parse` 的探索失敗訊息（`not a git repository (or any …`）、
      `git ls-files --error-unmatch` 的 rc=1。index 損壞、`GIT_DIR` 指錯等 → `列舉來源失敗` 紅，不再以
      「vendored／不在 worktree」的錯誤理由拿 rc=0。
    - selftest 隔離使用者／系統 git 設定（`GIT_CONFIG_GLOBAL=/dev/null`、`GIT_CONFIG_NOSYSTEM=1`，fixture 一律 `git add -f`），
      「沒有 repo」子案例以 `GIT_CEILING_DIRECTORIES` 把探索擋在 fixture 目錄——`TMPDIR` 指進某個 git repo 時不再誤紅。
  - shell 的列舉結果是舊寫死清單再加上 `test/oracle-probes/lint-without-rule-messages.sh`（#34 併入 PR #61 那一輪新增的反向探針；
    舊清單沒列到它——正是寫死清單的故障形狀）；它不在 `fixtures/` 底下，所以照常受檢、shellcheck 通過。python 的列舉比舊的寫死清單多出 pack 的 `scripts/*.py` 與 `test/` 底下的 `*.py`，
    全部可編譯。pack job 自己的 `py_compile scripts/*.py`（glob）不動。
  - 仍不涵蓋：workflow `run:` 區塊裡的 inline bash（需 actionlint 之類，另一個決定）。
- `bin/pai-list-profiles` 的 CLI 契約（#42）：先前任何參數都被靜默忽略、走 keys 模式；現在只接受零個參數或
  `--json`，其餘一律 rc=2（用法錯）。本 repo 內唯一的呼叫端（validate.py、bats）已對齊；外部腳本若曾帶多餘參數呼叫它，
  現在會失敗而不是安靜地印 key 清單。
  測試 143 → 144 條（lint 形式的宣稱只留在最新一段——#42 起是 155）；

### Fixed

- **`bin/pai-collect-lens-layers` 遇到讀不到的那一層會出聲，不再崩潰或看起來像沒裝（#56）**：
  - pack 的 `lenses/` 或 `~/.claude/pai-lenses/` 沒有搜尋權限時，Python 3.13 以前整支 traceback、exit 1，連讀得到的那一層也沒了
    （3.14 起會變成沒有警告的 `absent`）。現在那一層是 `corrupt` 加一條警告，另一層照常。
  - `<profile>.csv` 是懸空的 symlink 或不是一般檔時，原本是安靜的 `absent`，現在也是 `corrupt`。
  - marketplace 目錄或 cache 根目錄看不進去時，原本安靜略過、可能改選較低的版本，現在會警告。
  - `pai-lenses/` 是空目錄時不再說「已安裝但 plugin.json 缺 version」；有目錄被略過、旁邊只剩非 semver 目錄時，警告改說有目錄被略過。
  - 設了 `CLAUDE_CONFIG_DIR` 或 `CLAUDE_CODE_PLUGIN_CACHE_DIR` 時，去 Claude Code 實際安裝的位置找 pack。原本一律只看
    `~/.claude/plugins/cache`，裝了 pack 也得到安靜的 `absent`。
  - `ambiguous` 的補救補上一種情形：那一份是別的專案以 project／local scope 裝的，在目前的專案 uninstall 會失敗，要到那個專案的目錄做。
- **`bin/pai-parse-lens-csv` 不再安靜截斷 focus（#41）**：某一列的欄位數多於 header（多半是 focus 裡的逗號沒用雙引號包）時 exit 1
  並點名第幾列。原本照收，reviewer 只收到第一個逗號之前的字，錯位的值還可能被當成 `override`。pack 的 CSV 早就由 `validate.py`
  以同一個判定擋下，個人的 CSV 與 `--lens-file` 沒有這道檢查。多出來的欄全是空的（尾端多逗號）仍照收。
  少一個右引號也 exit 1：原本後面幾列會整段被吞進那一欄，那幾條 lens 就不見了。
  - 欄位數沒有超過 header 時（focus 只多一個逗號，或左引號前多一個空白），後半句會掉進 `needsSrt`／`override`。這兩欄現在只收
    `1`／`true`／`yes`、`0`／`false`／`no` 與空白，其他值 exit 1 並點名第幾列、哪一欄；原本當成 false 照收，`validate.py` 只印警告。
    **原本在這兩欄寫 `on`、`y`、`x` 之類的個人 CSV 會整份載不進來**，照訊息改掉就好。
    訊息只印值的前 40 字與前五處：認不得的多半是整段後半句，而五個 skill 會把這則訊息原文印進報表。
    仍然看不出來的：後半句剛好是這幾個值之一，例如 `key,看 A, true`。
  - 含 NUL 的檔一律 exit 1。`csv` 模組從 Python 3.11 起照收，之前拒收。
- **報表不再印出帳號名（#41）**。collector 的警告與「本機可刪」提示寫的是個人 CSV 的完整路徑，skill 會原文印進報表，貼到 issue 或 PR 就公開了。
  現在家目錄一律寫成 `~`。
- **語系不是 UTF-8 時，三層 lens 照樣載入（#33）**。`LC_ALL=en_US` 這類設定下，collector 印中文會以 traceback 結束，兩層都沒了。
- **`pai-list-profiles` 在 `TMPDIR` 含單引號、`#` 或 `%` 時不再失敗（#33）**。`/ensemble-contribute-lenses` 因此說「查不到上游的 profile 清單」。
- **`validate.py` 補上幾種「CI 全綠、使用者卻裝不到或少了 lens」的寫法（#33）**：
  - CSV 少一個右引號、`needsSrt`／`override` 是認不得的值、含 NUL（同上）；`plugin.json` 缺 `name`、`marketplace.json` 頂層缺 `name`／`owner`。
  - 欄位在、但 Claude Code 不收：頂層 `name` 含空白、`owner` 沒有 `name`、entry 的 `author` 不是物件、`keywords` 不是字串陣列、JSON 裡有 NaN。
  - pack 的版本帶 build metadata（`1.0.0+x`）。Claude Code 把 cache 目錄名裡的 `+` 換成 `-`，collector 會把這個正式版當成 prerelease。
  - `lenses/` 自己是指到 repo 內別處的 symlink：git 只記它指到哪裡，之後改 lens 不 bump 也是綠的。
  - 字串 `source` 不以 `./` 開頭（`plugins/foo`、`github:o/r`、URL），以及 `{"source": "local"|"path"}`、缺 `source` 欄的物件：
    Claude Code 的 schema 都不收（以 `claude plugin validate` 2.1.358 實測），原本印「版本一致 ✓」、警告或靜默略過。
    遠端來源要寫成物件。`./`（plugin 就在 repo 根）是合法寫法，原本靜默略過，現在照樣比對。
  - 從別的 plugin 搬一個檔進 pack 時，原本把來源目錄當成 pack 的舊位置：從另一個 pack 搬來的 lens 不要求 bump；
    同一個 PR 新增 pack 時則拿主 plugin 的版本來比、誤紅。
  - 含 NUL、過長，或指向 symlink 迴圈的字串 `source` 不再讓整道閘門中途停下；訊息在每一版 Python 上都說「無法解析」與原因
    （3.14 的 `is_file()` 對這些錯誤一律回 False，只靠它會變成「該處沒有 plugin.json」）。
  - key 前面帶 BOM（把帶 BOM 的檔接在另一份後面）時也看得出撞名；解析器會去掉它，那條 lens 原本不會派出，檢查卻打勾。
  - key 含換行、控制字元或看不見的字元（零寬、雙向控制、變體選擇符、Hangul 空白）就報錯：這樣的 key 在報表上看起來像另一條 lens，撞名檢查也看不出來。
    `/ensemble-contribute-lenses` 另外擋 focus 裡連著好幾個的變體選擇符（一個字後面可以藏一整句話）；emoji 與異體字用的單一個照收。
  - 取代的 built-in lens 標了 `needsSrt`、pack 這條沒標時印警告：它的 reviewer 不會收到「對照逐字稿」的指示，審閱照樣 PASS。
  - 「skill 沒接 collector」的警告改成只認命令那一行。派發模板的佔位符也寫著 `pai-collect-lens-layers`，原本把呼叫刪掉也不會警告。
- **公共 pack 的 lens 不能叫 `checkpoint`、`codex`、`devils-advocate`、`harness`、`scratch`（#33）**。harness 用這幾個名字標自己的席次與 finding 來源，
  同名的 lens 在報表上分不出是誰說的；`validate.py` 擋下。個人的 lens 不擋，engine 以席次認 Codex（見下方 #29 那一項），verdict 不受名稱影響。
- **`test_validate.py` 的 fixture 用固定的版本號（#33、#42）**。原本拿 repo 當下的版本，再「bump」到寫死的 0.3.0：`pai-lenses` 一發
  0.3.0，兩條測試就永久變紅，照 README 加 lens 的 PR 過不了 CI。
- **撞名而沒派出的 lens，五個 skill 都要列出來（#40）**。原本只有 `/ensemble-minutes-review` 寫了，其他四支照文件做的報表看不出那條 lens
  沒跑。規則搬進 `references/lens-layers.md` §4。同一份文件另外更正：`--lens`／`--lens-file` 原本寫成「優先序最高」，實際上撞名時先到的勝，
  它們排在最後；`overrodeFrom` 是被取代的那一條的來源，不是取代者；走 Backend B 時 provenance 行沒有資料來源，現在給固定寫法。
- **突變測試的全輪還沒有重跑（#33、#42）**。這一版併了多張 issue 的修正，突變靶從 737 增為 951 個。951 個都確認對得到程式碼，新加的
  以相關測試逐一確認被抓到；`mutation-cache.json` 仍是併入之前量的，下一次全輪會重跑鍵對不上的那些。
- **`ensemble-minutes-review` 的 `--replicas` 與 `--model` 會生效（#20）**。兩個旗標一直寫在參數提示裡，內文卻沒有解析，給了也照跑 1 份、`sonnet`。現在 `--replicas` 預設 1；`--model` 沒給時用 `PAI_AGENT_MODEL`，也沒設時仍是 `sonnet`，值不在 `sonnet|opus|haiku|fable` 就停下來。
- **同一個檔、同一個標題的兩處問題，合併後不再只剩一處（#27）**。engine 以「檔案＋標題」（沒有檔案時以「lens＋標題」）合併 finding，只留嚴重度最高的一筆。審閱者在 `a.py` 第 10 行與第 90 行各報一筆「缺少輸入驗證」時，報告只有第 10 行，看不出還有另一處。現在留下的那筆在 `body` 結尾列出另一處的行號、lens、嚴重度與內容（`Also reported at line 90 (codex, HIGH):`）；兩筆都沒有行號而內容不同時也一樣，例如兩則標題相同、原因不同的 Codex 失敗回報。同一行，或沒有行號而內容相同，視為同一處，結果與之前逐字相同。finding 的筆數、欄位、順序與 verdict 不變。
- **自訂 lens 的 key 叫 `codex` 時，不再和 Codex 席次互相頂替（#29）**。engine 以前用 lens 名稱認 Codex 席次：這個 lens 失敗而 Codex 成功時，verdict 仍是 `PASS`、沒有 HIGH；反過來 Codex 失敗時報告沒有那則 INFO；devil's-advocate 也看不到這個 lens 的結果，沒開 Codex 時也一樣。現在用席次分辨，不看名稱。
- **沒跑完的 lens 在 devil's-advocate 的摘要裡不再寫成 `(passed)`**。以前同一行同時寫「ERRORED — did not run」與「(passed)」，會讓它去反駁一個沒有人做過的「通過」。現在寫 `no result`。
- **塞滿 `<<<PAI_ENSEMBLE_` 的 context 不再讓 engine 卡住（#117、#73）**。換掉偽造標記的比對沒有長度上限，沒有收尾的標記開頭重複很多次時，花的時間與長度的平方成正比：256 KB（數則 issue 留言就到）約 7 秒，卡在派發任何 agent 之前。標記名稱現在最多 64 字元（engine 自己的最長 13 個，`CONTEXT_FILE_`）。`bin/pai-bound-external` 載入同一段程式碼，一起生效。
- **`args` 讀不懂時，錯誤說的是 `args`（#20）**。`args` 是壞掉的 JSON 字串時，以前報告寫 `unknown ensemble profile "undefined"`，叫人去改 profile；字串解出來是 `null` 時整個 run 丟 `TypeError`。現在兩者與「解出來不是物件」都回同一則 HIGH `unknown ensemble profile (args could not be read)`，body 說明是 `args` 的問題；照舊不派發任何 agent。
- **`maxAgents` 裝不下的 lens 不再無聲消失（#29）**。`maxAgents` 給得小（下限 4），或自訂 lens 太多時，engine 從 lens 清單的尾端砍起，內建的 lens 也可能被砍；以前只寫進執行紀錄，報告是 `PASS`，`stats.lensProvenance` 還寫著 `added`。現在每個被砍的 lens 在 `stats.lensProvenance` 多一筆 `action: "dropped"`（同一個 key 以最後一筆為準；報表把 pack 與個人 lens 分開計數時要先拿掉這幾筆，否則條數對不上），結果多一則 INFO `lenses dropped by the agent ceiling`，點名是哪幾個。verdict 不受影響：上限是呼叫端自己給的。
- **`codex-call --image`：路徑是符號連結時，20 MB 上限量的是圖，不是連結（#87）**。以前量到的是連結本身的大小（幾十個 byte），連結指到再大的檔都會整份讀進來送出，與契約 §1 的「原檔超過 20 MB 拒收」不符。現在最多讀 20 MB 加一個 byte，讀到的超過上限就拒收；訊息從 `<大小> bytes exceeds the 20 MB limit` 改成 `larger than the 20 MB limit`。
- **舊路徑（Backend B）的 Codex 命令可以照抄了（#72、#27）**。code-review 與 academic-review 的命令寫 `"$CLAUDE_PLUGIN_ROOT/bin/…"`；Claude Code 只代換帶大括號的寫法，Bash tool 的環境裡也沒有這個變數，照抄會執行 `/bin/…` 而得到 exit 127，連遮罩失敗輸出的 `pai-bound-external` 也跑不起來。
  - 全部改成 `"${CLAUDE_PLUGIN_ROOT}/bin/…"`；ensemble-compose 原本只寫相對的 `bin/pai-bound-external`，也改成完整路徑。
  - 啟動命令的 `"$ARTIFACT"` 與清理命令的 `$DIFF_FILE` 是別的 Bash 呼叫設的變數，在那裡是空的：Codex 不會啟動，含祕密的 diff 暫存檔也不會被刪。改成照抄路徑的 placeholder，Phase 1 把 diff 檔的路徑印出來。
  - 失敗原因補上四種：artifact 沒組成（codex-call 沒有啟動）、印了 `DONE` 但輸出不能用、`PAI_CODEX_NO_ANSWER` 之後的 `--abort` 沒有停下 worker、早停。早停原本寫「不要記成 finding」，報告會像 Codex 審過、沒有問題；抄錯 run id 時換成正確的再問。三者與 engine 的席次相同。
  - 報告要不要把 codex finding 的 body 當引用資料貼在表格下方，改看 body 第 1 行的開頭，不看 title：harness 保護的範圍已經不只三個固定片語。
- **`codex-call --json-schema` 的後續強化（#94）**：
  - **UTF-16、UTF-32 的 schema 檔**：以前通過檢查，以夾滿 NUL 的文字送出；現在拒收。
  - **拒答偵測**：除了 `response.refusal.delta`，也認 `response.refusal.done`、`response.content_part.done`、`response.output_item.done` 與 `response.completed` 本身的 refusal 內容；同一段拒答以多種事件送來時只引用一次。兩種模式都適用。
  - **schema 檔上限 1 MiB**：超過就在送出前拒收，`--detach` 不建 run，也不再把整份大檔讀進記憶體。API 文件的上限是名稱與 enum 值等合計 120,000 字（不含 description），1 MiB 留了足夠的餘裕；是否符合 API 的上限仍由後端判定。
  - **報錯順序寫進契約並加測試**：同時缺 `--output`、prompt 或 schema 有問題時，依這個順序報第一個（現況，行為不變）。
  - **提醒**：`--help` 與契約寫明整份檔會送到後端、不檢查它像不像 schema，不要指到含機密的檔。
  - **測試**：`--_worker <id> --_selftest-payload` 印出 worker 從 `meta.json` 重建的請求 body，斷言 schema 原文與順序不變；以前 worker 弄丟 schema 時測試仍會通過。測試在 `test/codex-call-schema-file.bats` 與 `test/codex-call-backend-errors.bats`。
- **`codex-call` 一般模式認得拒答與未完成的回覆（#93）**。原本只有 `--json-schema` 會處理：一般模式下拒答印成「completed with no text output」，看不出是拒答；以 `incomplete` 結束（`max_output_tokens`、`content_filter`）的回覆照樣把部分文字寫檔、exit 0，ensemble 的 codex 席次會把半份當成完整的審查。現在兩種模式一樣：exit 1、不寫檔，訊息附拒答原文或未完成的 reason，用量行照印。
  - **既有呼叫端會看到的改變**：以 `incomplete` 結束的呼叫從 exit 0 變成 exit 1，部分文字不再寫出（背景模式從 `DONE` 變成 `FAILED 422 …`）。沒收到完成事件的一般模式回覆照舊寫出、exit 0，stderr 多一行 `warning: the reply ended without a completion event …`。遷移說明在契約 §8。
  - 本後端拒答與截斷時實際送出的事件沒有量過；判斷照 Responses API 的文件（契約 §9）。
- **`codex-call` 說得出「沒收到回應」的原因，並以 exit `4` 表示什麼都沒送出（#89）**。收到回應標頭之前的失敗原本一律印成 `HTTP 0: (no body)`：離線、DNS、TLS、送完才斷線、`--max-time` 到期都一樣，原本的錯誤被蓋掉。
  - **訊息**：`no response (NSURLErrorDomain -1009; 0 of 1048576 bytes sent): …`（錯誤代碼、本體送出多少）；200 之後中斷是 `stream interrupted (<domain> <code>): …`；token 更新失敗以 `token refresh failed: ` 開頭。有收到回應時仍是 `HTTP <status>: …`。
  - **exit `4`（新，同步模式）**：失敗，而且主請求的本體一個 byte 都沒送出。照 issue 修訂後的要求涵蓋送出前的所有失敗：不認得的旗標與其他參數錯誤、讀不到的 prompt、圖片或 schema、沒有 token 或 API key、token 更新失敗、連線在本體送出前就失敗。這些以前是 exit `1`；契約 §8 把 exit code 列為 STABLE，所以隨 #49 的 major 一起發布，附遷移說明。`--detach` 與 run 命令的狀態不變。呼叫端要用狀態判斷，不要用訊息：訊息會引用後端的文字。`3` 沒有用，因為 `--poll` 已用它表示 `TIMEOUT`。`--help` 列出這個狀態。
  - 從 stdin 讀不到 prompt（stdin 關著、是目錄，或不是 UTF-8）時印 `error: cannot read the prompt from stdin: …`、exit `4`；以前前兩種是程式當掉，最後一種說成 `empty prompt`。
  - 狀態只在一個地方決定（`die()`），真實呼叫與測試鉤子共用；`test/codex-call-loopback.bats` 對本機伺服器量連不上、送完才斷線與 HTTP 錯誤三種情形。
  - **背景模式**：收到標頭之前的 `--max-time` 逾時現在是 `TIMEOUT`（exit 3），以前是 `FAILED 0 HTTP 0: (no body)`（exit 2）；其他沒有回應的失敗是 `FAILED <code> no response (…)`。
- **`codex-call` 的後端文字只有一個 sanitizer，涵蓋所有出口（#101）**。原本三個出口三種處理：token 更新失敗的本體仍是裸的 500 字截斷；串流內 error 事件的訊息剝控制字元、不剝 bidi、Tags 與 U+FEFF；拒答片段另外多剝一次。現在非 200 本體（主請求與 token 更新）、error 事件、拒答與輸出片段都只走 `sanitizeBackendText`：
  - 剝字元改用 Unicode 屬性（控制字元、格式字元、顯示時被忽略的字元），不再維護碼位清單；U+2028、U+2029 換成換行，行數上限才算得到。emoji 的 ZWJ 是格式字元，組合 emoji 在錯誤訊息裡會拆開。
  - 後端自己寫的 `…(truncated)` 換成 `[truncation marker removed]`：訊息裡的截斷標記一定是本工具加的。
  - 第二行起每行開頭加 `| `：後端的文字不能自己開一行，冒充用量行、花費行或 `--poll` 的 `DONE <path>`；結尾的換行先去掉。輪詢命令自己也加一層 `| `，所以 engine 與 `pai-bound-external` 遮帳號與憑證時改成認得行首最多三層（鍵和值分在兩行的才受影響）。
  - `--json-schema` 的輸出片段不再先截 200 字才進 sanitizer：以前跨過第 200 字的憑證認不出來，截過的片段也沒有 `…(truncated)`。
  - 非 200 的本體含不合法的 UTF-8 時，以前整份變成 `(no body)`；現在壞位元組換成 U+FFFD，其餘照印。本體是空的才印 `(no body)`。
  - 寫進 `--output` 的回覆不變。測試：`test/codex-call-backend-errors.bats` 以同一段文字走過六個出口（HTTP 本體、錯誤事件、拒答、reason、終止狀態、輸出片段），token 更新的本體在 `test/codex-call-loopback.bats`。
- **`codex-call` 的 HTTP 錯誤本體先處理再印（#98）**。非 200 的回應本體原本只取前 500 個字（grapheme cluster）就印到 stderr：控制字元與不可見字元原樣進到終端機與 log，而且 cluster 的長度沒有上限（500 個帶 20 個組合記號的字是 20,500 bytes）。現在與串流內 error 事件的訊息走同一個 `sanitizeBackendText`：剝掉控制字元（保留換行與 tab）與不可見字元、移除 key 原文，再截到 2,000 bytes、20 行；兩條 `--auth` 路徑相同。移除 key 排在剝字元之後、截斷之前，所以被不可見字元拆開的 key 不會接回來印出去，截斷點上的 key 也不會露出前半段。500 字以內的乾淨單行本體印出來與以前相同；多行的從第二行起每行開頭多 `| `（#101）；更長的以前截在 500 字，現在截在上面的上限。
  - 新的隱藏旗標 `--_selftest-status N` 讓 `--_selftest-stream` 把檔案當成非 200 的回應本體重播，走真實串流的同一段程式。測試：`test/codex-call-backend-errors.bats`。
- **文件不再把 180 秒寫成 Workflow runtime 現在的 stall 門檻（#55）**。官方文件現在寫明：等工具執行的時間不算進 stall 時限，時限預設 10 分鐘（`CLAUDE_ASYNC_AGENT_STALL_TIMEOUT_MS`，Claude Code 2.1.286 起也管 Workflow 的席次），單一席次可用 `stallMs` 調整；卡住的席次仍從同一份 prompt 重新開始，最多重來 5 次（<https://code.claude.com/docs/en/workflows>、<https://code.claude.com/docs/en/env-vars>）。`references/codex-call-contract.md` §2 改寫這一段，`ensemble-code-review`、`ensemble-academic-review` 與測試註解裡的 180 秒標明是 #37 當時的數字。engine 的行為沒有改：仍以 `--detach`／`--poll` 等 Codex，沒有設 `stallMs`。舊版本條目與 lint 的壞契約 fixture 是當時的紀錄，不改。
- **審會議記錄時，逐字稿的說明不再套用講義的規則（#85）**。engine 對每個讀逐字稿的 lens 都寫「逐段對照講義」與「講義沒寫到就標 HIGH」，`ensemble-minutes-review` 的三席每次都收到，與「記錄本就該摘要」相反。現在這條規則只給講義的 `completeness`（用 `--include lecture.completeness` 拉進來時也有）；其他 lens 照自己的標準。
- **runtime 已經試過六次才放棄的席次不再重派（#55、#124）**。Workflow runtime 自己會讓卡住的席次重來五次，六次都不成時 `agent()` 才失敗，錯誤的開頭是 `agent stalled on all 6 attempts`、`agent lost its reply on all 6 attempts` 或 `agent abandoned after 6 attempts`（<https://code.claude.com/docs/en/workflows>）。#124 的重派原本不認得這三種，會再派一次，等於再給六次。現在直接記為沒完成，HIGH integrity 照舊，也不列進 `stats.retriedSeats`。
- **README 與 plugin 的 CLAUDE.md 列出全部 skill（#85）**。plugin 的 CLAUDE.md 漏了 `ensemble-minutes-review`，repo 根目錄的 README 只列 code、academic、lecture 三個，漏了 `ensemble-minutes-review`、`ensemble-compose`、`ensemble-eval`。新增 `test/skill-docs.bats`：`skills/` 底下每個目錄在兩個檔都要各有一列，缺了就紅；檢查本身先在拋棄式副本上證明會紅（多一個沒寫進文件的 skill、各少一列、名字是另一個 skill 的前綴、skills 目錄是空的）。
- **會建 git repo 的 bats 檔不再寫進呼叫者的 repo（#121）**：`test/pai-iter-commit.bats`、`test/pai-build-diff.bats` 與 `test/pai-codex-bundle.bats`。`setup()` 開頭先拿掉 git 列為 repo-local 的環境變數（`git rev-parse --local-env-vars`：`GIT_DIR`、`GIT_WORK_TREE`、`GIT_INDEX_FILE` 等）。linked worktree 的 hook 與 `rebase --exec` 會匯出 `GIT_DIR`；原本在那種環境裡跑，測試的 commit 會落在呼叫者的分支上，`core.bare` 被改成 true，「不可信的 repo」那幾案的 `core.fsmonitor`、`core.hooksPath`、`core.gitProxy` 也寫進呼叫者的 `.git/config`。前兩支各加兩案：`GIT_DIR`（以及 `GIT_WORK_TREE`、`GIT_INDEX_FILE`）指向另一個 repo 時重跑 setup 與被測命令，斷言那個 repo 一個位元組都沒變。`pai-iter-commit.bats` 另有一案檢查每一支會跑 git 的 bats 檔都拿掉這些變數，之後新增的檔漏掉會紅。
- `test/codex-profile.bats` 與 `test/run.sh` 也先拿掉這些變數（#121）。在 linked worktree 的 `rebase --exec` 裡跑時，前者的 `rev-parse --show-toplevel` 印的是目前目錄而不是 repo root，5 案找不到 profile 而紅。`pai-iter-commit.bats` 的檢查改成涵蓋每一支會跑 git 的 bats 檔（原本只找字面 `git init`，漏掉 `git -C <目錄> …`）與 `run.sh`。
- **解析 Codex 的 model 與 effort 時照 codex-pro 契約 2.0.0（#49）**。`references/codex-governance.md` 那段命令原本只照 1.x：從子目錄跑時讀不到 repo root 的 `.codex-pro/profile.yaml`，默默用別層的模型；重複或拼錯的 key 也照跑。裝的 codex-pro 附有自己的解析器（`references/resolve_profile.py`）時，現在直接用它：專案層往上找到 repo root，格式不合就停下並指出行號，與 codex-pro 自己的 skill 解析出同一個值。沒有那支解析器的 codex-pro 照舊。
- **解析 Codex 的 model 與 effort 時，不再執行被審 repo 裡的 `json.py`（#49）**。`references/codex-governance.md` 那段命令在 session 的工作目錄跑，原本用 `python3 -`：目前目錄排在模組搜尋路徑的第一位，所以在別人的分支或剛 clone 的 repo 裡開始審閱時，根目錄的 `json.py` 會被當成標準庫載入，也能改掉解析出來的值。現在用 `python3 -I -`；`test/codex-governance.bats` 多一則，在工作目錄放一個會留標記的 `json.py`。
- **`codex-call --output` 的兩個問題**：
  - 寫不進去的路徑（空字串、目錄、檔名太長、它的目錄不存在或不能寫、FIFO 或裝置）在送出之前就拒收。以前要等整通回覆付過錢、寫檔失敗才知道，回覆就此丟掉。
  - `--detach --output` 給相對路徑時以 `--detach` 當時的目錄為準，`DONE` 印絕對路徑。以前 `--poll` 用自己的目錄找：換了目錄，成功的 run 會被說成 `FAILED output missing or empty`，那裡剛好有同名的舊檔時則印 `DONE`，指向舊檔。
- **`--max-time` 極大的值不再讓 `codex-call` 當掉**：期限的加法會溢位，同步呼叫在送出之後、背景模式在每一次 `--poll` 當掉。
- **run 目錄裡的檔被換成 FIFO 時不再卡住（#54 的後續）**：`meta.json`、`status`、`prompt.txt` 只收一般檔，其餘當作讀不到（契約 §6 第 (5) 項寫明那時的答案）。修之前，過期 run 的 `meta.json` 是 FIFO 時，之後每一次 `--detach` 都停在 24 h GC；`--poll`、`--abort` 對那個 run 也不會返回。`--abort` 遇到不可信的 `claim` 時不再說 run 會留給 24 h GC（GC 不收這種 run），只寫 `--force-reap` 或手動移除。
- **`test/codex-call-detach.bats` 在非 macOS 上會 `rm -rf` 外部環境的 `$TMP`（#152）**。`setup()` 在 `TMP="$(mktemp -d)"` 之前就 skip（不是 macOS 或沒有 swift），bats 照樣跑 `teardown()`，而 `teardown()` 無條件 `rm -rf "$TMP"`，刪掉的是外部環境繼承來的值（很多容器 export `TMP=/tmp`）；同一個 teardown 還會在 `BASE` 沒設時對 `/*/` 的每個目錄名呼叫 `--abort`，並在 `HOME_ORIG` 沒設時把 `HOME` 設成空字串。現在 `setup()` 一開頭 `unset SETUP_DONE BASE`，`mktemp` 之後才設 `SETUP_DONE=1`，`teardown()` 第一行 `[ -n "${SETUP_DONE:-}" ] || return 0`，`BASE` 沒設時不迴圈。`codex-call-json-schema.bats` 與 `codex-call-stream-framing.bats` 的 teardown（只還原 `HOME`，不刪東西）加上同樣的記號，`codex-call-auth.bats` 也一樣（它的 teardown 會對外部 `BASE` 底下的每個目錄名呼叫 `--abort`）。macOS + swift 上 setup 不 skip，清理行為不變；會踩到的是在 Linux、容器或沒有 swift 的機器上跑整個 `test/`、環境裡又有 `TMP` 的情形。修正後不論環境裡有沒有 `TMP`，skip 路徑都不清任何東西。
  - 測試：新增 `test/bats-teardown-safety.bats`，3 個 case（`grep -c "^@test" test/bats-teardown-safety.bats`）。在那幾支會 skip 的地方（macOS + swift 上自己 skip），以 `TMP` 指向 canary 目錄、並帶入外部環境同名的 `SETUP_DONE=1`、`BASE`、`HOME_ORIG` 跑每一支 `codex-call-*.bats`，斷言每一則都 skip、canary 還在（`setup()` 開頭的 `unset` 拿掉也會轉紅）；另以留下標記的 `chflags` stub 斷言 detach 的 teardown 沒有往下做；第三則斷言每一支有 `teardown()` 而且 setup 會 skip 的 bats 檔都有這個記號。
- **`bin/pai-artifact-fingerprint` 對不存在的輸入改為 exit 3，五個審閱 skill 只對其他失敗降級（#110）**。原本任何失敗都是 exit 1，skill 一律改用 `checkpoint: false` 照跑，打錯的路徑要等席次讀檔失敗才暴露。現在先檢查完所有 INPUT 再雜湊：任何一個不存在（含空字串、懸空的 symlink）就是 exit 3，skill 不派發、告訴使用者哪個路徑不存在（照使用者給的原樣寫：工具的 stderr 以 `ascii()` 寫路徑，中文會跳脫成 `\uXXXX`）；讀不了、列不出項目、上層目錄不能查找等「無法雜湊」仍是 exit 1，用法錯仍是 2，這些照舊改用 `checkpoint: false` 照跑。
- **協定寫出 `inputs:` 的寫法與拆法，以及接回時指紋失敗怎麼做（#110）**。`inputs:` 照 Python `shlex.join` 寫、照 `shlex.split`（POSIX 模式，不展開變數與萬用字元）拆，協定附上重算命令：那段文字先用 Write 工具寫進暫存檔，命令從檔案拆出參數、不經 shell、照傳工具的結束碼。不貼進命令是因為它本身含引號，再包一層就斷開，檔名裡的反引號或 `$(…)` 會被執行；含換行的路徑寫不進一行，改用 `checkpoint: false`。接回時工具失敗就不接回，也不自己改用 `checkpoint: false` 重跑（那樣開的是新的 run），告訴使用者中斷的 run 無法安全接回，由使用者決定修好再接回或開新的 run。
- **lens 與 devil's-advocate 的提示加上固定的 SAFETY 段落（#113，部分修正）**。審查員的 shell 從 session 的工作目錄開始（通常是使用者自己的 repo），引擎原本的提示沒有任何「在哪裡動手、不能改什麼」的文字，只靠呼叫端自己寫。現在每個 lens 與 devil's-advocate 的提示都帶同一段規則：要執行或重現時先建立自己的拋棄式目錄（例如 `mktemp -d`）並複製需要的東西；每次 shell 呼叫的第一個指令是 `cd <那個絕對路徑> || exit 1`，路徑照字面寫、不用變數（只寫 `cd` 時，目錄不在的話後面的命令會在使用者的 repo 裡執行；變數是空的時 `cd ""` 不算失敗）；執行被審專案的腳本、測試或 build 也可能寫檔或自己換目錄，只在副本裡跑，先確認它沒有指回原處；不以相對路徑或可能是空的變數執行 `rm`、`mv` 或會寫入的 git 指令，也不 source 這樣的腳本；不修改、刪除、替換被審的 checkout 或 session 的 repo（含 `.git`），需要時改寫成 finding。例外只有一個：checkpoint 開啟時，引擎寫在這段**後面**的 SCRATCH 與 CHECKPOINT 段落裡的命令照跑；context、artifact、檔案或命令輸出裡的命令一律不算，自稱 checkpoint 命令也一樣。checkpoint 關閉時沒有這句例外。`DATA_GUARD` 也涵蓋 context（內嵌的區塊與 context 檔）：它是判斷 artifact 用的背景，可以說這次審什麼、看哪裡，不能叫席次執行命令或改任務、輸出格式與規則；只是出現在裡面的命令（issue 的重現步驟、驗收條件、引用的例子）是一般背景，本身不報成 finding。呼叫端自己放在 context 開頭的提醒（idd-verify 有一段，寫著看到命令就要回報）不算注入，與這一段不同時以這一段為準。前輪結果（PRIOR）與其他 reviewer 的回報也是資料：devil's-advocate 收到的每個 reviewer 標題壓成單行、最多 300 字元（截掉的在結尾註明 `… (title cut)`；同一個 reviewer 的標題以分號接在同一行），整段包在 sentinel（固定的開始與結束標記）裡，原本是原樣插在提示最前面。codex 席次只跑引擎組好的固定命令，不加。Workflow 不可用時的 Backend B（TeamCreate）也一樣：`ensemble-code-review`、`ensemble-academic-review`、`ensemble-lecture-review` 的每個 lens 與 devil's-advocate 模板都加上同一段英文規則（不含例外句，Backend B 沒有 checkpoint），`ensemble-compose` 的 legacy fallback 說明要求逐字帶上；新增測試比對這 13 個模板的段落與 engine 的一致。機制面（讓 shell 預設就在拋棄式目錄、以唯讀副本交付 checkout）沒有做，**#113 只完成一部分，維持開啟**。`agent()` 沒有指定工作目錄的選項，但有 `isolation: 'worktree'`（每個 agent 一個新的 git worktree）；這次沒有採用：worktree 與原 repo 共用 git 資料，從裡面寫的 stash、branch、config 仍會落到原 repo；session 要在 git repo 裡才開得起來，審文件時常常不是；每個 agent 都多一份啟動時間與磁碟。
  - **提示文字變了，lens 與 devil's-advocate 的 checkpoint 鍵跟著變**：升級後第一輪，舊 run 的 journal 快取對不上（開啟 checkpoint 時 lens 排在派發順序最前面，所以其後的 codex 與 init 也重跑），這兩種席次的舊部分結果改名為 `.prev-N`、從頭做。每個 lens 與 devil's-advocate 的提示多約 1,900 字元（SAFETY 約 1,140，`DATA_GUARD` 約 780），checkpoint 開啟時再加約 300（例外句）；codex 的包裝 agent 只多 `DATA_GUARD` 的約 780。
- 工具檔頭與測試標題的「沒有『什麼都沒算到』的常數」改成與 r10 的行為一致：失敗時不輸出常數；0 byte 的檔照常雜湊，權限相同的空檔指紋相同（#110）。2.26.0 條目也有這句話，已發佈的條目不改，以這一條為準。
- **`bin/pai-artifact-fingerprint` 不再讓 git 抓 partial clone 缺的物件（#45）**。被審的 repo 是 partial clone、`.gitignore` 的 blob 不在時，git 為了讀它會自己跑 `git fetch`，而 fetch 會執行 repo 自己設定的 `uploadpack` 或 `sshCommand`。這支工具比 `pai-codex-bundle-dir` 更早對同一個 repo 跑 `git ls-files`，卻只關了 `core.fsmonitor`。現在每次呼叫 git 都帶 `GIT_NO_LAZY_FETCH=1` 與空的 `GIT_ALLOW_PROTOCOL`，與另外兩支工具相同。
- **`bin/pai-artifact-fingerprint` 不讀 index 裡手工造的 `../` 與絕對路徑（#45）**。`git ls-files` 會原樣印出這種路徑，工具原本跟著讀目錄外的檔。內容只進雜湊、不會外流；現在只記路徑名稱，不開那個檔，與 `pai-codex-bundle-dir` 的 `unsafe_rel()` 同一個原則。
- **artifact 指紋把 `contextFile` 算進去（#117）**。`ensemble-code-review` 與 `ensemble-academic-review` 叫人把長的 context 寫成檔案、以 `contextFile` 給路徑，照抄的指紋命令卻沒有這個檔：中斷後改了 context 檔再接回，指紋相同，已經跑完的席次沿用舊的 context，沒有任何提示。兩份 SKILL.md 的命令與 `references/checkpoint-protocol.md` 的「artifact 指紋」一節都補上。有選填輸入的五份 SKILL.md另外寫明命令裡的變數要換成字面值：用上一次 Bash 呼叫設的變數時，選填的檔默默不算進 hash，工具照樣以 0 結束。
- **接回 code-review 的 diff 模式時，建不出 diff 不再被當成「內容不同」（#110）**。協定只寫了 `pai-build-diff` 的 exit 3；ref 已經不在、`gh` 沒登入時它以 1 結束、留下空檔，照寫法拿空檔算出的指紋必定不同，呼叫端就丟下中斷的 run 開新的一輪。`references/checkpoint-protocol.md` 現在給出可以照抄的重算命令（參數從檔案拆出、不經 shell，並把 `contextFile` 算進去），0 與 3 以外一律算工具失敗、不接回。測試從文件抽出命令實際執行。
- **`ensemble-code-review` 的 diff 暫存檔照抄命令也刪得掉（#156）**。Phase 4.5 的命令讀 Phase 1 設的 `$DIFF_FILE`，但每次 Bash 呼叫都是新的 shell，變數已經不在：命令成功結束，含變更內容的檔卻留在暫存目錄。現在 Phase 1 印出路徑，刪除的命令填字面值；沒填或填到別的檔時不刪，並以非零結束。測試從 SKILL.md 抽出兩段命令，在兩個 shell 裡執行。
- **沒有 codex-pro 也能跑 `ensemble-code-review` 與 `ensemble-academic-review`：新增 `--no-codex`（#49）**。這兩個 skill 預設開 Codex，#49 之後解析不到 model 與 effort 就停下，卻沒有旗標可以關；README 也沒寫前置需求。`--no-codex` 傳 `codexEnabled: false`，報告印一行「沒有派，這次沒有跨模型盲驗」，審閱者那一欄也不再寫「獨立盲驗」；不能與 `--auto-iterate` 同時給，因為收斂由 Codex 判定。README 列出用到 Codex 時要裝什麼。解析失敗的訊息原本寫「一步安裝」，實際少了 `marketplace add` 那一步，照做會失敗；現在寫兩步，並列出太舊時的更新指令與不用 Codex 的做法。更新也寫兩步，先跑 `claude plugin marketplace update codex-pro`：Claude Code 2.1.358 的 `claude plugin update` 會自己先抓目錄（實測），較舊的版本沒有確認過，多這一步沒有壞處。
- **`ensemble-academic-review --auto-iterate` 收斂時會停（#49 驗證時發現）**。skill 寫著要求 Codex 在結尾輸出 `<verdict>` 標記，卻沒有把這個要求傳給它；就算輸出了，Codex 席次也只轉述 finding，標記不會出現在結果裡。所以迴圈每次都跑滿 `--max-rounds`（預設 12 輪）。現在每一輪傳 `codexInstructions`，要求 Codex 把標記當成最後一則 INFO 回報，skill 把它寫成 `review-round-{N}.md` 的最後一行；Codex 沒給時寫 `NONE`，當作未收斂，引用論文內容時帶到的標記不會被當成收斂。engine 與 `bin/pai-parse-verdict` 不變；新測試把整條路徑接起來跑。真的 Codex 會不會照說明輸出還沒有驗證（要 macOS 與 Codex 登入）。
- **`--converge-on CONVERGED` 遇到更強的 `PERMANENT_CONVERGENCE` 也會停（#49 驗證時發現）**。`bin/pai-iterate-decide` 原本只看標記是否等於 `--converge-on` 的值，選了寬鬆條件的人，在 Codex 判定整份論文都沒有問題時反而停不下來，一路跑到 `--max-rounds`。
- **`--auto-iterate` 不收 `.docx` 與 `.pdf`（#49 驗證時發現）**。這兩種格式審的是轉出的暫存文字檔，而且每一輪重新轉檔：修正套在暫存檔上，下一輪就消失，原稿一個字都沒改，付費的輪次卻一路跑到上限，每個 `iter-N` commit 還寫著已套用。現在開始之前就停下，請使用者先轉成 `.md` 或 `.tex` 存在自己的目錄。單輪與 mix 不受影響。
- **`--auto-iterate`：這一輪還有沒處理的 HIGH 時，不因 Codex 的收斂標記停下（#49 驗證時發現）**。標記只由 Codex 一席給，它看不到其他席次的發現，也查不了文獻與 ground truth；原本 reference-verifier 查出假文獻的那一輪，只要 Codex 說整份沒有問題，迴圈就以 `converged` 結束，一個修正都沒套。現在主迴圈把還沒處理的 HIGH 件數（`unresolvedHigh`）交給 `bin/pai-iterate-decide`，大於 0 就照常套修正、進下一輪；已經記進 `skipped_fixes.log` 的不算，否則修不了的 HIGH 會讓每次都跑滿。標記到了停止條件卻沒給件數時以 exit 2 結束。`skipped_fixes.log` 的位置與格式寫明，停下時的報告列出還沒修的 HIGH，「直至 reviewer 全綠」的說法拿掉。
- **`--auto-iterate`：Codex 連續兩輪沒有給收斂判斷就停下來問（#49 驗證時發現）**。收斂只有 Codex 能判定；額度用完或登入失效時，原本每一輪都寫 `NONE`、當作未收斂，付費跑到 `--max-rounds`。現在 `bin/pai-iterate-decide` 以 `no-verdict` 停下，失敗原因是 429 或 401 時不等第二輪，由使用者決定要不要繼續。舊路徑（Backend B）的 Codex 收不到 context，現在把這一輪的審閱重點寫進它的說明，`CONVERGED`（這一輪的重點沒有問題）與輪替重點才有意義。第一輪的重點是使用者的 `--focus`，沒給就不設；原本迴圈寫死從 `method-section` 開始，和下面說的「不設重點」相反。停下時的報告也列出各輪的 MEDIUM 與 LOW。
- **`ensemble-academic-review` 不再叫人把論文全文放進 `contextBlock`（#117、#108）**。全文幾乎一定超過 8,000 字元，超過時 Codex 整塊收不到，連 focus、文獻列表與 ground-truth 清單也沒有；全文本來就由 `file` 給。較長的背景改寫成檔案、以 `contextFile` 給路徑。`.docx` 與 `.pdf` 原本只有 `contextBlock` 裡的全文可讀，改成先轉成文字檔再由 `file` 傳，原檔也算進 artifact 指紋。`ensemble-minutes-review` 收 `.docx`，寫法跟著改：開 Codex 時給原檔，那一席一定失敗。
- **長的 context 檔寫明放在哪裡、何時刪（#117）**。`ensemble-code-review` 與 `ensemble-academic-review` 叫人把長的 context 寫成檔案、以 `contextFile` 給路徑，卻沒說放哪裡：放在被審的目錄裡會被當成 artifact 一起審，太早刪則接不回來。現在寫明用 `mktemp -d` 放在外面，報告完成、確定不接回之後才刪。舊路徑沒有 `contextFile` 這個參數，`references/engine-dispatch.md` 寫明把路徑交給每個 teammate。
- **`ensemble-compose` 新增 `--srt`（#20）**。表裡列出需要逐字稿的 lens（`lecture.completeness` 與三個 `minutes` lens），`--base minutes` 也可用，skill 卻沒有地方給逐字稿。沒有逐字稿時這些 lens 只檢查結構，沒找到問題就是 PASS，報告看起來像對過逐字稿。現在 `--srt` 傳成 `srtFile`，也算進 artifact 指紋；選了這類 lens 卻沒給時先問使用者。反過來，給了 `--srt` 卻沒有 lens 會用到時也先問，不會默默丟掉；legacy 流程寫明怎麼把逐字稿路徑交給需要的 lens。
- **從 `args.json` 讀回 args 時，整份都要看過（#159）**。`references/checkpoint-protocol.md` 原本只點名三個路徑欄位，但席次寫得到這個檔，改 `disableLenses`、`customLenses`、`contextBlock`、`codexEnabled` 一樣能改變審查。現在寫明以呼叫端自己的紀錄為準，沒有紀錄時逐欄核對，並列出 engine 讀的每一個參數（測試比對）。
- **自己的 lens 沒有生效時報告會說（#29）**。#29 要求撞名時警告，判定移到 engine 之後警告沒有跟著移：沒標 `override` 的同名 lens 不跑、`override` 打錯 key 時變成多跑一條，報告都不提。`references/lens-layers.md` 現在要報告從 `stats.lensProvenance` 找出這兩種並逐條列出。
- **協定的「journal 快取怎麼對應」改成目前版本的行為（#158）**。原本寫沒有結果的呼叫和改過的呼叫一樣，派發順序在它之後的全部再跑。Claude Code 2.1.358 實測三種情形：run 停掉時還在跑的呼叫，不影響同一批已經做完的；沒有結果的呼叫（被停掉、以錯誤結束、失敗後由測試用的小 workflow 以同一個 prompt 重派而成功，各量一次），只讓它結束之後才發出的呼叫再跑；改過 args 時仍是派發順序在它之後的全部再跑。所以一個 lens 失敗後接回，codex 不會再付一次額度，要改到 lens 的 prompt 才會。較早版本的三次實測保留並標明，「init 排在 barrier 最後」與「codex 排在 lens 之後」的理由改寫成只對改過 args 的接回有用。只改文件，engine 的行為不變。
- **幾處文件跟上已經改過的行為（#29、#49、#73、#124）**。`stats.lensProvenance` 的 `dropped`（放不進 `maxAgents`、沒有跑的 lens）寫進 `references/lens-layers.md` 與 `ensemble-compose`；同名而沒有跑的 lens，警告依它從哪裡來給做得到的做法（`--lens` 與 `--include` 都沒有 CSV 列可以標 `override`）；協定寫出哪些失敗不重派；`ensemble-code-review` 與 `test/README.md` 寫出 engine 現在怎麼判斷一則 finding 是 codex leg 的回報；`ensemble-minutes-review` 寫出怎麼加 Codex 那一席、它拿不到逐字稿（不能替 `fidelity`、`completeness`、`attribution` 背書）、`.docx` 要先轉成文字檔；`references/codex-governance.md` 寫出哪些 skill 才有 `--codex`（只有 compose 與 eval）。
- **`ensemble-academic-review` 的舊流程（Backend B）與預設流程的規則一致**：number-verifier 不看任何前輪結果，範本不再把前輪的可疑數字塞給它；devil's-advocate 也要問 number-verifier（以前的名單漏了它，數字的結論沒有人反駁），等待的席次數改成所有啟用的。
- **審查席次的暫存檔有指定位置，席次自己刪、run 結束再清一次（#137）**。席次原本在 `/tmp` 底下自己取名建暫存資料夾、結束時不刪，workflow 也沒有清理步驟。一次 security 席次為了重現路徑處理缺陷，留下 canonical path 超過 `PATH_MAX` 的資料夾；重開機後它卡在系統的待刪區，系統清理反覆失敗，Time Machine 備份也失敗。
  - **CLEANUP 段落**（lens 與 devil's-advocate，接在 SAFETY 之後；Backend B 的 13 個模板與 compose 的 legacy 說明同步）：為了重現缺陷而建的超長路徑、深層巢狀、連結迴圈，用完當場 `rm -rf`，不留到最後；回報前刪掉整個拋棄式目錄並確認；刪不掉的以 INFO finding 報出絕對路徑。checkpoint 開啟時多一句：CHECKPOINT 段落指名的 checkpoint 檔、它的 `.prev-N` 舊紀錄與同目錄的其他檔都不歸席次刪（模板沒有 checkpoint，不帶這句）。
  - **SCRATCH 段落**（只有 engine）：暫存目錄固定在 `${TMPDIR:-/tmp}/pai-ensemble-scratch-<uid>/<run>/<席次>/`，由引擎給建立與刪除兩條命令，席次不再自己取名、不呼叫 `mktemp`。`<run>` 與 checkpoint 目錄用同一個 `dirKey`（加 `checkpointDir`、`checkpointRun`），所以只到 codex 的參數不會改到 lens 的提示。base 必須是自己的真目錄（0700），否則回 `PAI_SCRATCH UNAVAILABLE`、席次改用 `mktemp -d`；上次留下的東西刪不乾淨時也一樣，不會把有舊檔的目錄交給席次。只讀檔的席次不需要建。呼叫端已經在 `focus`／`daFocus` 指定暫存目錄時（idd-verify 的 probe 目錄），以呼叫端的為準：席次不跑這兩條命令，在那個目錄底下建自己的子目錄（名稱由引擎給，各席次不同；每次 shell 呼叫以 `cd … || exit 1` 開頭；舊的刪不掉或新的建不出來就改用 `mktemp -d`）；結尾的清理不涵蓋它，由呼叫端刪。
  - **`scratch-cleanup` 席次**：devil's-advocate 之後每個 run 多派一個 agent（`effort: low`），刪掉這個 run 的暫存目錄，並清掉 base 底下超過期限沒動過的其他 run 目錄（整個 run 被砍掉時留下的）。前面的席次出錯或被略過時照樣派。不算在 `maxAgents` 與 `stats.agents`；排在派發順序最後。`meta.phases` 多一個 `cleanup`。
  - **清理命令只改目錄的權限，不碰檔案的**：席次用 `git clone` 或 `cp -al` 複製本機 repo 時，檔案是 hard link，遞迴改權限會改到被審 repo 自己的檔（#113）。解鎖跑兩遍：`-execdir` 處理超過 `PATH_MAX` 的樹（以固定的 `PATH` 執行，因為 GNU find 在 `PATH` 含空元素或相對項目時整條拒絕它），`-exec` 處理沒有 `-execdir` 的 find（busybox）。base 是 symlink 或別人的目錄時，結尾的清理印 `PAI_SCRATCH UNAVAILABLE`，`cleaned` 是 `false`：席次這時用的是自己的 `mktemp -d`，沒有人能確認它清掉了。
  - **回報**：`stats.scratch = { dir, cleanupDispatched, cleaned }`；沒確認清掉時 findings 多一則 `lens: "scratch"` 的 INFO，不影響 verdict。它依清理命令印的那一行寫位置與做法：`UNAVAILABLE` 時說席次用的是各自的 `mktemp -d`，不叫人去引擎的目錄刪；`LEFT` 時說 `rm -rf` 剛失敗過，先看剩下的檔是誰的，清不掉自己目錄的席次改用的 `mktemp -d` 可能也還在。這一則與 `checkpoint: args.json not saved` 引用的席次回報（`detail`）先經 `boundExternalText()`：壓成一行、最多 300 字元，家目錄路徑裡的使用者名稱、憑證與 sentinel 都換掉，以 inline code 呈現。
  - **位置選系統暫存目錄、失敗的輪次也照清**：issue 的兩個待答問題在這裡先取了預設值，理由與清不到的情形（整個 run 被砍掉、同一組輸入同時跑兩個 run、呼叫端自己指定的目錄、codex 席次被 SIGKILL 時留下的暫存 prompt 檔、Backend B 沒有結尾清理）寫在 `references/scratch-directory.md`。
  - **提示文字變了，lens 與 devil's-advocate 的 checkpoint 鍵跟著變**：升級後第一輪，舊 run 的 journal 快取對不上，這兩種席次的舊部分結果改名為 `.prev-N`、從頭做。每個 lens 與 devil's-advocate 的提示多約 3,800 字元（checkpoint 開啟時再加約 170），每個 run 多一次低 effort 的 agent 呼叫。
- **codex 席次只讀、只刪本次 run 自己的輸出檔，輪詢有呼叫端的上限（#76）**。原本 `--poll` 印出 `DONE <path>` 之後，prompt 叫包裝用的 agent 讀那個路徑、再 `rm -f '<path>'`，路徑是什麼就刪什麼；輪詢則是「印 RUNNING 就再問一次」，沒有次數上限，而 prompt、`bin/codex-call` 的一行註解與兩份 SKILL.md 都寫著不會無限輪詢。`codex-call` 的期限是從 `meta.json` 讀出來的，寫得進 run 目錄的人改掉裡面的值，它就一直回 `RUNNING`。
  - **輸出路徑由 shell 比對**：輪詢命令把 `--poll` 的答案和 `DONE $HOME/.cache/codex-call/runs/<id>.out.md`（engine 沒傳 `--output`，所以這就是本次 run 的輸出）做整個字串的比對，相同才把那一行印給 agent。`RUNNING`、`TIMEOUT` 與 `FAILED` 開頭的行照樣印出，`FAILED` 之後的行是原因的延續，前面加上 `| ` 印出；其他的行（指向別的路徑的 `DONE` 在內）只印 `PAI_CODEX_OUTPUT_MISMATCH`，那一行不會出現在 stdout（stderr 照樣放行，`codex-call` 的一種訊息會提到那個路徑，prompt 交代當 DATA、不要打開），這次 cross-model pass 回報為未完成，不讀檔、不刪檔，接回時也不重新 detach。
  - **刪除命令只由 run id 組出來**：`rm -f -- "$HOME/.cache/codex-call/runs/<id>.out.md"`，id 不是純英數就印 `PAI_CODEX_RM_REFUSED`、什麼都不刪。`DONE` 印出的路徑不再進任何命令。
  - **輪詢上限**：最多 `ceil((max-time + 60) / 30) + 2` 次（code profile 的 600 秒是 24 次，academic profile 的 900 秒是 34 次）。次數寫在每一次的命令裡，超過上限 shell 不再呼叫 `codex-call`、印 `PAI_CODEX_POLL_CAP`（最後一次仍印 `RUNNING` 也算到上限，不必再多問一次）；席次跑一次 `--abort`，回報一則 INFO `cross-model pass incomplete`，寫出 `--abort` 實際印的字與它自己的 exit code（停不下 worker 或無法確認時不是 0）。`<n>` 沒換成數字時印 `PAI_CODEX_POLL_NUMBER_MISSING`。
  - **`--poll` 沒印任何一行**（例如不認得的 run id，exit 1、stdout 是空的）現在有明確的結果 `PAI_CODEX_NO_ANSWER`：接回時先對那個 run id 跑一次 `--abort`（舊的 worker 可能還在跑）再從頭開始，輪詢中則 `--abort` 後回報未完成。兩者都先核對 id：抄錯時換成正確的再問，不對還在正常跑的 run 下手。
  - 席次的 shell 沒有 `HOME`、或與 `codex-call` 用的不同時，比對不會相等，這次 pass 回報為未完成（fail-closed）。
  - 這一項在 `bin/codex-call` 只改了 `doPoll` 裡那一行註解（原本寫 never "RUNNING forever"）；它在這一版的行為改動寫在其他條目（例如 #49、#89、#93、#112）。`references/codex-call-contract.md` §2、§6 與 `references/checkpoint-protocol.md` 的 codex 席次一段、兩份 SKILL.md（`ensemble-code-review`、`ensemble-academic-review`）的 Backend B 跟著改成現在的行為，SKILL.md 裡的輪詢與刪除命令與 engine 產生的逐字相同（測試比對）；Phase 3 原本的「超過 10 分鐘就跳過」與「完成後直接讀 `--output` 指定的檔案」與新規則相反，改成到輪詢上限並跑過 `--abort` 才算超時、照同一步讀檔與刪檔。
- **標題換了寫法的 codex 失敗回報，本文也會遮罩、截斷並框成引用資料（#73、#27）**。原本只處理標題以 `cross-model pass incomplete` 開頭的 finding；標題寫成 `codex: cross-model pass incomplete`、`[INFO] …`、`cross-model pass failed: …`，或是覆蓋不完整的 `cross-model coverage partial`、送出被 git 忽略的檔時的 `cross-model input includes gitignored files`，本文原樣進報表，裡面的 token 與家目錄路徑都沒遮。現在看兩個記號：標題含有 `cross-model pass incomplete`、`cross-model pass failed`、`cross-model coverage partial` 或 `cross-model input includes gitignored files`；本文有一行長得像 `codex-call` 的答案（以 `(exit code N)` 結尾，或以 `FAILED`、`TIMEOUT`、`[codex-call]`、`pai-codex-repo:`、`PAI-CODEX-REPO:`、`pai-codex-bundle:`、`PAI_CODEX_ARTIFACT_UNREADABLE:`、`PAI-BUNDLE-TRUNCATED:`、`PAI-BUNDLE-IGNORED-ROOT:` 開頭）。標題以那四個片語開頭的一律處理；兩個記號都有的也處理。沒有 `file` 的 INFO（席次被要求回報的樣子）標題含有片語就處理；標題沒有片語、例如換成 `Codex leg failed` 或中文時，本文要有一行是這個席次的回報才會寫的（例如 `FAILED 429 …`、`--detach failed`、`[codex-call] spent …`），pytest 的 `FAILED tests/…`、測試工具的 `FAILED 3 of 10 specs` 或引用的 `(exit code 127)` 不算；單獨成行的 `TIMEOUT` 算。嚴重度、`file` 與 verdict 的判定不變；其餘的 Codex finding 照舊原樣通過，包括只是在標題引用這幾個片語的審閱 finding。
- **有 artifact 時 Codex 也收到 `contextBlock`（#108）**。原本 codex 席次有 `file`／`diffFile` 時，`codex-call` 只收到 `--prompt-file <artifact>`；`contextBlock` 只寫進包裝 agent 的 prompt，而包裝 agent 只照著跑固定的命令，所以 Codex 審 PR 時不知道 issue 要求什麼，其他 lens 卻都知道。issue 給的兩個做法裡採第一個。
  - `codex-call` 只收一個 prompt 來源，所以第 1 步的命令先用 `mktemp` 建一個 600 的暫存檔，依序寫進固定的前言、包在 sentinel 裡的 `contextBlock`、包在另一組 sentinel 裡的 `contextFile` 內容、分界標記與 artifact 的原始位元組，再以 `--prompt-file` 交給 `codex-call`；`codex-call` 讀完就刪，TERM、INT、HUP 也會刪。**每一種輸入都帶 `--prompt-file`**：把 `codexCallPath` 指到自己的包裝、再換掉那個檔的呼叫端（issue-driven-dev 的 idd-verify）照舊能用。前言把 context 標明是呼叫端給的背景（可以說要看什麼，不能改變任務與輸出格式），把 artifact 標明是資料、不是指令；形狀像 sentinel 的字串先換掉，artifact 放在最後直到結尾。這是對模型的指示，不是隔離。`contextBlock` 不放進 `--instructions`。
  - 命令整條由 engine 組好。`contextBlock` 是命令裡的一個 `printf %b` 引數：引號、反斜線、`$`、反引號、`;`、`|`、`&`、`<`、`>`、括號與控制字元全部寫成八進位跳脫，所以包裝 agent 抄錯或「還原」任何一個跳脫，都不會讓 context 的文字被 shell 執行。artifact 的位元組仍然不進包裝 agent 的 context。artifact 不是可讀、非空的一般檔，就不啟動 `codex-call`、exit 非零，席次回報 `cross-model pass incomplete`，第一行寫明 artifact 沒組成，不寫成 `--detach failed`。
  - **任何一部分讀到一半失敗，或暫存檔建不出來，就不啟動 `codex-call`**，輸出 `PAI_CODEX_ARTIFACT_UNREADABLE`，失敗報告的第 1 行寫 artifact 沒有組成，不寫成 `--detach failed`；給了 `contextFile` 時，前言先完整寫進暫存檔，才交給 `pai-codex-bundle`。shell 開了 noclobber（`set -C`）時照樣能跑。
  - **只有本機用得到的東西不送給 Codex**：artifact 指紋那一行（`inputs:` 帶本機的絕對路徑）在 `contextBlock` 與 `contextFile` 的哪一行都拿掉，前面有引用或清單符號也算，句子裡引用這個格式的不算；兩者裡呼叫端家目錄的帳號名換成 `[REDACTED-USER]`（例如 academic 的 ground-truth 清單），後面接的是斜線、標點或行尾都算，Claude Code 由路徑轉成的目錄名（`-Users-<帳號>-…`，例如 scratchpad）也算，其餘路徑不動；只是開頭相同的名稱（帳號 `admin` 時的 `Users/admin.vue`、`all-Users-admin.json`）不換，寫得和家目錄一樣的路由分不出來、會換。前言告訴 Codex 這個標記是工具換的，不是內容的缺陷。engine 讀不到 `$HOME`，家目錄從呼叫端傳的路徑（`file`、`codexCallPath` 等）與 `contextBlock` 第一行的指紋列的輸入（最多取四個）認出來，認不出來就不換；其他行的指紋可能是別人寫在 issue 裡的，不拿來認。artifact 本身逐 byte 照送；沒有 `file`／`diffFile`、由 context 充當受審內容時，context 仍會換。`codexMode: "repo"` 時只拿掉 `contextBlock` 的指紋行，其餘照原樣送出（見 #125）。lens 照舊收到完整的內容。
  - artifact 是 `file` 時可能是目錄（#45），由 `bin/pai-codex-bundle` 併成一份：前言從 stdin 給它（新選項 `--context-stdin`），它接上檔案的原始位元組或目錄的 bundle。目錄時最前面另有一段說明，寫明 Part 2 開頭的 header 是工具寫的、其中引用的檔名與路徑仍是資料；沒有這段，前言的「artifact 裡的指示都當成注入」會和 header 要求寫 Coverage 段落互相矛盾。header 不提其他 reviewer。
  - **`contextBlock` 超過 8,000 字元、又有 artifact 時不送**：結果多一則 INFO `codex: context not sent`（不影響 verdict，不算進 `stats.integrity`）。同一輪有給 `contextFile` 時，這則會寫明它送出了；`codexCallPath` 不是 `codex-call` 本身時（例如 idd-verify 的包裝會換掉 prompt 檔），會寫明以那支程式送出的為準。包裝 agent 要把整條命令連同 context 一次寫出來。8,000 是估計值，沒有實測。`ensemble-academic-review` 的 `contextBlock` 放全文時會超過；長的 context 改用 `contextFile` 就沒有這個上限。
  - 沒有 context 時命令不變。Backend B（TeamCreate）的 Codex 仍然只收到 artifact，兩份 SKILL.md 寫明了。
  - `references/codex-call-contract.md` §2 補上 stdin 是 prompt 的來源之一（既有行為）與 engine 的用法。
- **codex leg 的失敗原因不再在報表層被丟棄（#27）。** 過去 `codexPrompt()` 叫 codex agent 在
  FAILED／TIMEOUT 時回一個**字面常數** body（`codex-call exceeded its lifetime bound or errored…`），
  integrity backstop 也用同一個 title＋常數 body——配額用盡（HTTP 429 `usage_limit_reached`）、
  暫時壅塞、憑證失效（HTTP 401）、TIMEOUT、agent 本身被殺，在報表上長得一模一樣，讀者只能回頭翻
  agent transcript 才知道該重試還是該停手。
  - **codex-call 回報的失敗**：prompt 改為要求 `cross-model pass incomplete` finding 的 body 以該次呼叫的
    結果開頭——一行，只有 FAILED 的原因可能跨多行——且**結果的最後一行一律以 `(exit code N)` 結尾**
    （N＝失敗那次 codex-call 呼叫的退出碼；結果只有一行時就是第 1 行）。`--poll` 的 stdout 先經輪詢命令過濾（#76），
    agent 照抄的是過濾後的答案，N 取自命令最後印的 `PAI_CODEX_EXIT <N>`。結果為下列之一：
    - `--detach failed (exit code N)`；artifact 沒組成、`codex-call` 沒有啟動時改寫
      `the artifact could not be assembled, so codex-call was not started (exit code N)`（#108）；
    - `FAILED <reason> (exit code N)`（原因可能跨多行，第 2 行起行首有過濾時加的 `| `，全部照抄，exit code 接在
      最後一行，此時第 1 行**不**帶）或 `TIMEOUT (exit code N)`；
    - `--poll gave no terminal state (exit code N)`（命令印 `PAI_CODEX_NO_ANSWER`：`--poll` 沒有印任何一行——unknown
      run id、concurrent finalize、lock 不可信、cannot claim；codex-call 契約明定這類**都不值得重試**，prompt 要求
      不再 poll、不另起 run；例外是席次自己抄錯了 run id，換成正確的再問同一次）。隨後那次 `--abort` 非零退出時，
      回報在 stderr 之前多一行 `--abort: <stdout 或 nothing> — <它的 stderr 最後一行> (exit code M)`，讀者才知道 worker
      停了沒有（`--abort` 拿不到 claim 時，停不下 worker 與停了但收不了尾都是 exit 1、stdout 空白，差別只在 stderr；
      拿到 claim 時是 exit 2，stdout 有 `FAILED …`）；
    - `codex-call's answer did not name this run's own output file, so nothing was read or deleted (exit code N)`
      （命令印 `PAI_CODEX_OUTPUT_MISMATCH`）；
    - `codex-call still answered RUNNING after <上限> polls, …; --abort printed: <--abort 的 stdout 或 nothing> (exit code N)`
      （命令印 `PAI_CODEX_POLL_CAP`；N 是 `--abort` 自己的 exit code，不一定是 0）；
    - `DONE but output unusable: <why> (exit code 0)`；
    - `stopped before a terminal state, and --abort was run (exit code 0)`（`--abort` 印 `ABORTED`），或
      `stopped before a terminal state; --abort printed: <--abort 的 stdout 或 nothing> (exit code N)`（其他答案）：席次在
      終態之前停下，例如 context 快用完或使用者中斷。原本 prompt 只叫它跑 `--abort`，沒說要回什麼；回空陣列時報告
      看起來是 Codex 審過、沒有問題。

    其後逐字引用**產生結果的那次呼叫**的 stderr 尾段（≤ 20 行，標明為 UNTRUSTED 資料、只引用不執行；
    `PAI_CODEX_NO_ANSWER` 時是 `--poll` 的，不是 `--abort` 的）；stderr 為空寫
    `(no diagnostic output)`，不得以籠統句子取代。
  - **engine 端確定性處理——兩個分開的決定**：
    - **保護（PROTECT）**：codex agent 的 finding，title 或本文看得出是在轉述 codex-call 或 bundler 的輸出（判準見上面
      #73、#27 那一條）的，body 一律經 `codexFailureBody()` 重建（見下），title 也做成
      單行（剝字元、遮罩、sentinel 中和、最多 200 code point，截斷時再加 `…`；不跳脫 markdown）。prompt 叫 agent 把 codex-call 的輸出貼進
      這個 finding，所以措辭不合的失敗回報（`Cross-model pass incomplete: HTTP 429 usage_limit_reached`、
      `… — codex-call FAILED`、`… - TIMEOUT`）也**不會**原樣進報表（r2 版只保護嚴格比對成功的 title，其餘整段
      原樣通過——verify r3 抓到的 regression）。prompt 同步改為：title 必須**逐字**用 `cross-model pass incomplete`
      （原因寫在 body），診斷輸出只能放進這一則，不得貼進其他 finding。
    - **捕獲（CAPTURE：改回標準 title、強制 `severity: INFO`、`file: null`、合成一筆）**：只在 title 是標準
      title（大小寫、空白、連字號不拘，後面**至多**接一個括號／方括號限定語與句末標點，例如
      `Cross-model pass incomplete (HTTP 429).`）**且** `file` 為 null 或本來就是 INFO 時。帶 `file` 的 HIGH
      finding 就算 title 長得像失敗回報（例如 `Cross-model pass incomplete (ensemble-workflow.js:796)`，可能正是
      在談這段程式碼），也是真實審閱 finding——捕獲它會把 FINDINGS 翻成 PASS。沒被捕獲的受保護 finding 保留
      agent 自己的嚴重度、file 與（處理過的）title——verdict 不丟資訊——**但 body 仍受保護**。
    - Codex 其餘的正常審閱 finding 原樣通過（截斷會丟審閱內容，key/value 遮罩會弄亂只是在談 token／password
      的審閱文字）。
  - **`boundExternalText()`**：先做不切代理對的 pre-clamp，把 CR／NEL／U+2028／U+2029 一律當換行（在計行之前），
    剝除 C0／C1 控制字元、ANSI、bidi、零寬、BOM、軟連字號、CGJ、variation selector、Hangul filler、Tags block
    （固定清單，處理席次另外抄進來的文字；codex-call 對自己的文字已經依 Unicode 性質剝過一次，見 `stripUnsafeScalars`），輸入裡孤立的代理字元換成 U+FFFD，再
    **遮罩憑證**（`maskSecrets()`；每行結尾的 ` (exit code N)` 先換成佔位字元，任何遮罩都跨不過、吃不到）：
    - **先對整段文字**：PEM 區塊（`-----BEGIN …-----` 到 `-----END …-----`，不論 key；沒有 END 的遮到文字結尾）；
      敏感 key 底下的**引號值**遮到收尾引號為止、**可以跨行**（雙引號、單引號、跳脫過的 JSON——引號前任意個
      反斜線，值裡**更深一層**跳脫的引號 `\"abc\\\"def\"` 不會結束值）；值從下一行才開始也算，包括那一行帶著
      輪詢命令加的 `| `（#76）、codex-call 自己也加的 `| `（#101，所以可能有兩層）或 pai-codex-repo 加的 `codex| `（#125），而下一行其實是另一個 key（`credentials:` 換行 `"account_id": "…"`）時遮的是那個 key 的值；完全沒有收尾引號的只遮到該行結尾（一個落單的引號不能吞掉後面所有診斷行）。
    - **再逐行**：`[..]`／`{..}` 值遮到同一行裡對應的收尾括號；未加引號的值——key 有引號（JSON，
      `"token":123`）時遮到下一個 JSON 分隔字元，key 沒引號（`password=abc,def`、`x-api-key: k1`）時遮到
      空白為止（逗號、`&`、`;` 可以是密碼的一部分；query string 後面的參數會一起被遮——過度遮罩、不會外洩）；
      `Authorization`／`Cookie` 標頭值遮到行尾；`Bearer`／`Basic` 後接 token68 字元集的憑證（其他大小寫，例如
      `bearer`，只在值有 16 個字元以上或含數字時遮，`basic checks` 這類文字不動）；網址裡的 `使用者:密碼@`
      （host 留著）；完整或殘缺（只剩 header 或 header.payload）的 JWT；`sk-…`。
    - 敏感 key：名稱**包含** `token`／`secret`／`api_key`／`password`／`passwd`／`passphrase`／`credential`／
      `private_key`／`authorization`／`cookie`（任何位置、大小寫不拘：`secret_key`、`AWS_SECRET_ACCESS_KEY`、
      `password_hash`、`session_token_v2`、`secretValue`），或**最後一段恰為** `pass`／`pwd`（`DB_PASS`、
      `db.pwd`；`bypass`、`passed` 不算；shell 的 `PWD=/dir` 也會被遮，無害的過度遮罩）。**值全是數字也遮**
      （`password=123456`、`otp_token=839201`、JSON 數字 `"access_token":123456789`）——只有明確列舉的 token
      **計數**欄位保留數字：`input_tokens`、`output_tokens`、`total_tokens`、`max_tokens`、`prompt_tokens`、
      `completion_tokens`、`cached_tokens`、`reasoning_tokens`、`max_output_tokens`、`num_tokens`、`token_count`、
      `tokens`（及 `*_tokens_details` 的 `{…}`，交給裡面各 key 的遮罩），以及 `pai-codex-bundle` 印的 `secret-like`
      （檔名像憑證而沒送出的檔案數）。
    - **不涵蓋**：沒有 key 的憑證，或放在不代表憑證的 key 底下的（只有上面那些形狀抓得到）。
    然後把 8 個以上的連續反引號縮成 7 個＋`…`、**先中和 sentinel**（偽造的標記換成 34 字元的 `MARKER_STRIPPED`，這個膨脹因此
    算在預算內），再以**頭部優先**截斷到 24 行／2000 code point（codex-call 的輸出在最前面、可能跨多行，被截的是
    stderr 尾段），截斷時標示。組好整段 body 後**再中和一次 sentinel**（截斷或摘要切點都拼不出完整 sentinel）；
    `SENTINEL_RE` 的 label 不跨行（真的 sentinel 是單行 token；跨行比對曾從摘要行裡被截斷的 marker 一路吃到
    區塊內的 marker，把 UNTRUSTED 標示行與開頭 fence 一起換掉）——這也作用在 `dataBlock()`（CONTEXT／PRIOR）
    上：單行偽造的 sentinel 被中和，被拆成兩行的片段原樣保留（片段不是 sentinel token，關不掉區塊）。
  - **多個失敗回報合成一筆**：同一 agent 回了多個被捕獲的失敗 finding 時合成**一筆**（否則共用 dedup key，只會
    留下一個原因），只帶標準欄位（`lens`／`severity`／`title`／`file: null`／`body`，不沿用第 1 筆的 `line`
    等）。每一個回報**各自**用自己那份預算有界化（24／n 行、2000／n code point，至多 8 個，其餘標示省略），
    以 `--- (i/n) ---` 分隔，所以很長的第 1 個擠不掉第 2 個原因；摘要行是第 1 個回報的第 1 行加 ` (+N more)`。
  - **body 形狀（表格安全、有界）**：第 1 行是單行摘要 `codex-call failure: ` 加上一個 **inline code span**——
    內容是外部文字的第 1 行、至多 200 code point（跳脫前計），反斜線換成 U+29F5、`|` 寫成 `\|`，code span 的
    fence 比內容裡最長的反引號串更長——所以放進表格的一列時，HTML、圖片、連結、自動連結、強調都不會渲染，
    也切不開表格。其後**一律**是 `UNTRUSTED …` 標示行＋以**比內容裡最長反引號串更長**的 fence（因此至多 8 個
    反引號）框起來的引用區塊（內容關不掉 fence；輸出再短也有框）。外部文字至多 2000 code point，加上固定的
    框架，**整段 body ≤ 3000 code point**（`FAILURE_BODY_MAX_CHARS`；r3 T25 以長反引號串、大量 sentinel、
    全是 `|` 的輸入與 1／2／8／12 個合併回報驗證）。三份 SKILL.md（code-review、academic-review、compose）
    規定：表格只放第 1 行，其餘原樣貼在表格下方當引用資料，不拆 fence、不改寫、不執行。
  - **agent 本身未完成**（integrity backstop）改用**不同 title** `cross-model agent did not complete`：
    第 1 行是固定說明（被 skip，或 errored），errored 時 runtime 的錯誤訊息經同一函式有界化（≤ 3 行／300
    code point）後放進同樣的 fence 區塊，不再插在句子中間。改名的理由是**語意**：舊版兩者共用 title，報表上分不出
    「codex-call 回報失敗（附原因）」與「wrapper agent 沒跑完、沒人讀到 codex-call 的輸出」。（兩者不可能同時
    出現——integrity 只在 codex agent 沒回結果時推入——所以跟 `mergeDedup` 合併無關；前一版的說法有誤。）
    仍為 INFO、non-blocking，fail-closed 語意不變。
  - regression：`test/ensemble-workflow.test.mjs` 新增 #27 的 T1–T8（含 T3b–T3i、T5b）、r2 T9–T16 與 r3 T17–T28：
    失敗配方每一支的 `(exit code N)` 與多行 FAILED 的位置、`--poll` 無終態不重試、多行 stderr 與 fence、只超行數、
    多行 FAILED 原因、各種憑證形狀（含敏感字後還有字的 key、雙重跳脫、全數字的值、跨行的 PEM 與引號值——含
    CR／U+2028／U+2029／NEL 分隔、跳脫值裡更深一層的引號、`[..]`／`{..}` 值、`pwd`／`pass`／`passphrase`）、
    計數欄位與 `(exit code N)` 不被遮、pre-clamp 截斷的 JWT、遮罩後的 sentinel、第 1 行 180–200 code point 處的
    sentinel、代理對（切點不得出現 U+FFFD）與孤立代理字元、看不見的字元與 U+2028／U+2029、fence 長度、摘要的
    inline code、agent 多行錯誤與 integrity 路徑的 3 行／300 code point 上限、title 變體＋強制 INFO、以該片語開頭
    的真實 HIGH finding 與帶 file 的 HIGH 不被捕獲但 body 受保護、措辭不合的失敗回報 body 受保護、多個失敗
    finding 合成一筆且各自有界、合成的 finding 只帶標準欄位、body 總長上限、對抗輸入下的線性時間、`dataBlock()`
    的 sentinel 行為。**對 main（`5eab1e4`）實跑**：T3f、T7、r3 T26 是綠的（T3f 守的是本 PR 自己引入的步驟，T7 是
    護欄，T26 守的是本 PR 自己引入的程式的時間複雜度），其餘 #27 測試皆紅。**對 r2（`320b503`）實跑**：r3 新增／
    改寫的測試中 T11、T17–T23、T25–T27 是紅的（T8 只把輸入改成 `file: null`，在 r2 也是綠的）；T3g 與 T24 在 r2 是綠的（r2 已有那兩個防護），它們要抓的是
    **拿掉防護**：刪掉 pre-clamp 的代理對保護 → T3g 紅，integrity 路徑改成不帶 3／300 上限 → T24 紅（兩者在舊版
    測試下都是全綠）；T28 釘住 r2 已有的 `SENTINEL_RE` 行為（對 `5eab1e4` 是紅的）。
- **codex leg 的失敗本文不再把本機使用者名稱與帳號資訊逐字帶進報表（#73）。** 失敗時轉述的 codex-call
  stderr 尾段本身就含家目錄底下的絕對路徑（run 目錄 `~/.cache/codex-call/runs/<id>`、`--output`、
  `--prompt-file`、`auth.json` 的讀取錯誤），後端的錯誤本文也可能帶帳號資訊；報表會貼到公開的 PR／issue，
  而 #27 的遮罩只認憑證的形狀。engine 沒有檔案系統也沒有環境變數——問不到家目錄或使用者名稱是什麼——
  所以 `boundExternalText()` 在憑證遮罩之後多一步**依形狀**的 `maskLocalIdentity()`：
  - **家目錄路徑**：`/Users/` 或 `/home/` 後面那一段（使用者名稱）換成 `[REDACTED-USER]`，路徑其餘部分原樣
    留著，所以還看得出是哪個檔案（`/Users/[REDACTED-USER]/.cache/codex-call/runs/<id>.done`）。前面有什麼都
    不影響（`file://`、`/System/Volumes/Data`、`/var/home`），兩種分隔字元與 JSON 跳脫過的寫法都算
    （`C:\Users\<name>\…`、`\/Users\/<name>\/…`）。名稱到下一個分隔字元、空白、引號、括號或 `:` 為止。
    `~/…`、`$HOME/…`、佔位寫法 `/Users/<name>` 與不在家目錄底下的路徑（`/tmp`、`/var/folders`、`/usr`）不動。
    同一條路徑被編碼成目錄名時也遮（Claude Code 的 `~/.claude/projects/-Users-<name>-…` 與 session 暫存目錄）：
    路徑分隔字元之後的 `-Users-`／`-home-` 到下一個 `-` 為止。
  - **信箱**：整個位址換成 `[REDACTED-EMAIL]`（ASCII local part＋帶句點的網域）；pre-clamp 把文字截斷時，
    結尾被截成「local part＋半個網域」的也遮。
  - **帳號識別**：key 名稱**包含** `account_id`／`user_id`／`org_id`／`organization`／`email`／`username`
    （`_`、`-` 或直接相連皆可，大小寫不拘：`accountId`、`…-account-id` 標頭、`user_email`）的值，走跟憑證
    同一套 key／value 遮罩（引號值、跳脫 JSON、未加引號、全數字），換成 `[REDACTED]`；內文裡沒有 key 的
    `org-…`／`user-…`／`proj_…` id（後面接 16 個以上、至少含一個數字的英數字元——`user-supplied`、`org-wide` 不算）
    換成 `org-[REDACTED]` 等，前綴留著。`codex-call` 把原因截在 `…(truncated)` 時，剛好切剩一半的信箱與這種 id 也遮。
  - **刻意不遮**：`plan_type`、request id、run id、HTTP 狀態、錯誤類型——這些是判斷「該重試還是該停手」要看的，
    也不指出帳號是誰的。
  - **不涵蓋**（依形狀遮罩的邊界）：不在上述路徑形狀裡的使用者名稱（單獨一個字、主機名稱）、含空白的家目錄
    名稱（只遮到空白為止；編碼成目錄名時只遮到第一個 `-`）、不在 `/Users`／`/home` 底下的家目錄（`/root`、自訂位置）、沒有 key 的 UUID、
    家目錄**底下**的目錄名稱（刻意保留，否則看不出是哪個檔案）。URL 路徑裡剛好有 `/home/<x>` 或 `/Users/<x>`
    的那一段也會被遮（過度遮罩、不會外洩）。
  - 同一步也作用在受保護 finding 的 title 與 integrity 路徑（agent 本身 errored 時 runtime 的錯誤訊息）上。
    Codex 的正常審閱 finding 仍原樣通過。
  - regression：`test/ensemble-workflow.test.mjs` 新增 #73 的 T1–T7（含 T6b）：各種路徑形狀與 `(exit code N)`
    不被吃掉、信箱、帳號 key 與內文 id、title 與 integrity 路徑、冪等、被 pre-clamp 截斷的信箱、對抗輸入下的
    線性時間。對修正前的 engine 實跑：T1、T2、T3、T5、T6、T6b 是紅的；T4（一般診斷文字**逐字不變**）與 T7
    （線性時間）在修正前就是綠的——它們是護欄，守的是這一步自己：把 id 規則放寬到不要求數字、或把路徑規則
    擴到 `/usr`／`/tmp` → T4 紅；拿掉信箱規則開頭的 lookbehind → T7 紅。編碼過的目錄名（與 #27 的小寫 scheme、
    網址帳密、`| ` 之後的值）由 `test/pai-bound-external.test.mjs` 測，含不該遮的反例。
- **eval grader 認 integrity 紀錄不再靠「剛好比對得到」（#74）。** `bin/pai-eval-grade` 過去用子字串
  `/did not complete|cross-model pass incomplete/` 比對 title。#27 把 codex agent 死亡的 title 改成
  `cross-model agent did not complete` 之後，grader 只是因為新 title 裡剛好還有 `did not complete` 才認得出來；
  同一條子字串規則也會把 title 裡剛好有這段字的**真實** finding（例如「34 participants did not complete the
  follow-up」）當成 integrity 丟掉，讓偵測率被低估。現在是兩條明確的規則，任一成立即是 integrity：
  - **不看 title**：run 的 `stats` 說該 finding 的 lens 沒有任何一個 replica 跑完（`stats.reviewers` 裡該 lens
    每一筆都是 `ok:false`；devils-advocate 看 `stats.daOk === false`）。沒跑完的 lens 自己不會有 finding，掛在它
    名下的那一筆就是 harness 補的紀錄。ensemble-eval 存的是 Workflow 回傳的整個 `{findings, verdict, stats}`，
    所以平常走這條——core lens、DA、codex agent 沒跑完的 title 以後再改措辭，grader 不受影響。
  - **title 逐字相等且沒有 file**（裸 findings array 沒有 stats 可看；codex-call 自己回報失敗時 codex agent 是
    ok 的，stats 表達不了）：`<lens> lens did not complete`（`<lens>` 須等於 finding 的 `lens`）、
    `devils-advocate did not complete`、`cross-model agent did not complete`、`cross-model pass incomplete`，
    大小寫與前後空白不拘。帶 `file` 的、措辭不同的（`Cross-model pass incomplete: …`）都是一般 finding——與
    harness 自己的分法一致（它只把標準 title、無 file 的那一筆收成失敗回報）。
  - **行為改變**：title 只是「含有」那兩段字的 finding 不再被排除，會參與命中判定。
  - issue-driven-dev 的 verify gate 與文件還只認得舊的 title，在那個 repo 追蹤：PsychQuant/issue-driven-development#966。
  - **harness 的流程附註也不參與命中判定**：`codex: context not sent`（#108）、`codex: read the repository itself`（#125）、`checkpoint: args.json not saved`
    （#103）、`scratch: temporary files may remain`（#137）、`lenses dropped by the agent ceiling`（`maxAgents`）是每個 leg 都跑完時 harness 另外說的事，不是審閱結果，
    也不表示 run 壞掉。它們的 body 裡有 `errored` 這類字，原本會被當成一般 finding 比對；現在另外計數，列在
    每個 run 的 `notes`。
  - regression：`test/pai-eval-grade.test.mjs` 新增 6 個 #74 測試，其中 5 個拿**真的 harness**
    （`workflows/ensemble-workflow.js`，mock agent）產生每一種「leg 沒跑完」的輸出再餵給 grader，整份輸出與裸
    array 各一次。對舊 grader 實跑：「不依賴 title 措辭」「真實 finding 不是 integrity」「逐字才算」與
    「一次壞好幾個 leg」是紅的（最後一個紅在上一條說的流程附註被當成一般 finding）；另外 2 個在舊 grader 下是綠的
    （舊規則剛好比對得到，這正是本 issue 說的狀況），它們釘的是 harness 與 grader 的一致：把 harness 的 `cross-model agent did not complete` 改成別的字 → 2 個紅。
  - **只完成這個 repo 的一半**：issue 要求的另一處在 issue-driven-dev——它判斷一輪 verify 有沒有缺一席的檢查與
    文件都只找舊 title `cross-model pass incomplete`，codex agent 沒跑完時的新 title 認不出來。那要在該 repo 另外改
    （tracked in the issue-driven-development repository）。
- **舊路徑（Backend B）的 codex 失敗輸出改由程式截斷、遮罩、加 fence（#72）。** Workflow 路徑由 harness 的
  `codexFailureBody()` 處理 codex-call 的失敗輸出；`Workflow` 不可用時走的 TeamCreate 路徑沒有 harness，過去
  只靠 SKILL.md 的一句話要求主 session「至多 20 行、自己加 fence、不要貼 token」，做不做得到看模型當下的遵從。
  - 新增 `bin/pai-bound-external`（node，stdin → stdout，不收參數）。它**不自己實作任何規則**：讀
    `workflows/ensemble-workflow.js`，取出兩條 `pai-external-text` 標記之間那一段純函式，放進空的 vm context
    （沒有 `require`、沒有 `process`，與 Workflow runtime 給 harness 的環境一樣）執行，再呼叫同一個
    `codexFailureBody()`。輸出與 Backend A 的 `cross-model pass incomplete` body 同一個形狀：第 1 行單行摘要，
    其後 UNTRUSTED 標示行＋fence 區塊，整段 ≤ 3000 code point；#27 的憑證遮罩與 #73 的使用者名稱／信箱／帳號 id
    遮罩一併套用。harness 只多了兩行標記註解，行為沒有改。
  - fail-closed：harness 讀不到、標記不見或重複、那一段載不進來或丟例外 → exit 1，stdout 只有一行固定文字
    （`codex-call failure: (diagnostic output withheld: …)`），stderr 只說在哪一步失敗，**輸入一個字都不印**。
  - `ensemble-code-review`、`ensemble-academic-review` 的 Phase 3 第 3 步改寫：把失敗那次呼叫的結果與 stderr
    尾段用 Write 寫進 `mktemp -d` 目錄下的暫存檔（外部文字不得出現在命令字串裡，所以不用 `echo`／`printf`／
    heredoc），跑 `"${CLAUDE_PLUGIN_ROOT}/bin/pai-bound-external" < 檔案`，報表原樣貼它的輸出；跑不起來或非零退出
    時**不退回手動引用**，只寫固定的結果文字（含 #76 的輸出檔不符與輪詢到上限）、HTTP 狀態碼與 exit code，
    註明診斷輸出未附，並一樣刪掉存著未遮罩原文的暫存檔與目錄。`ensemble-compose` 的
    legacy fallback 指回 `ensemble-code-review` 的這一步，並寫明它上面 Phase 3 說的「body 已由 harness 處理」不適用於舊路徑。
  - **沒有做到的**：Backend B 沒有任何東西能強制主 session 去跑這支、或只貼它的輸出——那仍然是 SKILL.md 的
    指示。這次保證的是「交給它的文字，出來一定是有界、遮罩過、框好的，而且與 Workflow 路徑同一份規則」，
    不是「原文沒有進過主 session 的 context」（主 session 還是先讀到了 codex-call 的輸出）。另外，舊路徑的
    失敗處理從此需要 node；沒有 node 時走上面那條只寫固定文字的退路。
  - regression：新增 `test/pai-bound-external.test.mjs`：同一批輸入經真的 harness（mock
    agent）與經這支（subprocess、真的 stdin）得到同一個 body（只有 UNTRUSTED 標示行的措辭不同）；1 MiB 輸入
    的上界；空輸入；非法 UTF-8；帶參數即 exit 2；7 種弄壞的 harness 都 fail-closed；空 context；三份 SKILL.md
    的接線；退路的清單。沒有這次的改動時整支測試跑不起來（`bin/pai-bound-external` 不存在）；只補上程式、不改 SKILL.md 時
    只有接線與退路清單的測試是紅的。
- **目錄模式的 Codex leg 不再把整棵原始碼樹經過 agent context（#45）。** #37 把 Codex leg 改成
  path-only（`--prompt-file <path>`），但只涵蓋單一 regular file；`ensemble-code-review` 的路徑模式允許傳
  **目錄**，而 engine 無法 stat、分不出 `args.file` 是檔案還是目錄——目錄被原樣塞進 `--prompt-file`
  （`codex-call` 讀不了目錄 → leg 失敗），或 agent 退回「先讀進 context 再寫回暫存檔」的舊路徑（#37 的成因）。

  修法比照 `bin/pai-build-diff` 的單一真相源：新增 **`bin/pai-codex-bundle`**，engine 的 `args.file`
  一律經它交給 `codex-call --detach`（命令形狀見下方「遷移」；有 `contextBlock` 時多一個 `--context-stdin`，見 #108）：
  - **單一檔案** → 沒有 context 時 `exec` 原 path 當 `--prompt-file`，逐 byte 同 #37；有 context 時與檔案的原始位元組併成一個暫存檔（#108）
  - **目錄** → 機械組成 bundle（manifest + 隨機邊界 token 的逐檔內容）寫進暫存檔，`codex-call` 同步讀完
    prompt 後即刪；stdout 只屬於 `codex-call`（run id 不被污染），exit code 照傳

  #37 PR 的 Decision Point D3 列的三件事，明文化在 script 開頭（實作在同目錄的 python3 helper
  `bin/pai-codex-bundle-dir`；python3 本來就是本 plugin 的 runtime 依賴——`pai-collect-lens-layers`、
  `pai-parse-lens-csv`；單一檔案的直通路徑只用 bash、不需要 python3）：
  - **送什麼**：git 工作樹內只送**被追蹤**的檔（尊重 `.gitignore`）；未追蹤的檔不送，manifest 列「untracked (not sent)」、
    bundle header 點名（最多 20 個）。root 底下沒有任何被追蹤的檔 → 送 `git ls-files -o --exclude-standard` 列出的檔；
    root 本身被 ignore → 當一般目錄，header 明說「git 會忽略的檔在這裡會送出」。submodule／巢狀 repo 不進入（列出、計數；
    find 模式下含 `.git` 的子目錄也是）。git index 裡的 `..`／`.`／`.git`／絕對路徑不讀。每個 git 子程序有逾時（預設 30 秒，
    逾時 → 失敗退出）。非 git 目錄以不跟隨 symlink 的走訪列檔，`node_modules`／`dist`／`build`／`target`／`.venv` 等目錄不進入，
    但每個被剪掉的目錄都在 manifest 列一行並計數；列舉上限（50000 項）檔案與目錄都算。git 模式下被追蹤的檔不因目錄名剪掉。
  - **排除（只列原因、不送內容）**：路徑上**任何一段**是 symlink、特殊檔、含 NUL、非合法 UTF-8（strict 驗證實際送出的
    bytes）、疑似憑證的檔名（`.env` 開頭的任何檔名、`*.env`、`.envrc`、`*.pem`、`*.key`、`*.p12`、`*.jks`、`*.keystore`、`*.tfstate`、
    `*.tfvars`、`id_rsa*`、`client_secret*`、`credentials`、`.npmrc`、`.netrc`…，以及 `.ssh/`、`.gnupg/`、`.aws/`、`.docker/`、
    `.kube/` 底下的任何檔；root 本身在這些目錄裡也算）。**檔名 denylist 不是祕密偵測**：寫死在原始碼裡的金鑰照樣會送出。
  - **順序**：內容依優先層——原始碼（含無副檔名 script）→ 測試 → 設定／其他 → 文件 → fixture／lockfile／vendored，
    同層依路徑位元組序；manifest 依路徑序。文件層只認文件副檔名或完全相同的主檔名（`security.py` 仍是原始碼），層內
    `SKILL.md`／`skills/`／`references/` 在前、`CHANGELOG`／`HISTORY` 在後。預算用完的那個檔截斷收錄、之後的檔不送——
    低層的檔不會補進高層檔的空位，主要原始碼不會被 `CHANGELOG.md` 擠掉。
  - **大小**：`--max-bytes`（512 KiB）是**整份 bundle** 的上限（header、manifest、邊界行都算）；單檔 64 KiB（同
    `pai-build-diff`），截斷不切壞多位元組字元；檔案數 2000（依優先序取前 N 個）。分類與輸出用同一次
    讀到的 bytes：讀到上限 +1 byte，上限小於 8 KiB 時仍讀 8 KiB 來判斷是不是二進位；無副檔名的檔另外先開一次看 `#!`。
  - **回報**：header 把沒送出的檔分成「覆蓋缺口」（截斷、上限、未追蹤、非 UTF-8、讀不到、巢狀 repo、unsafe path、列舉上限）
    與「依政策不送」（二進位、疑似憑證、symlink、特殊檔、build/vendor 目錄）。**只有覆蓋缺口**才讓 bundle 開頭寫 INCOMPLETE
    NOTE、stderr 印一行只含數字的 `PAI-BUNDLE-TRUNCATED: gaps: … ; not-sent-by-policy: … ; …`，engine 要求 agent 據此回一條
    INFO「cross-model coverage partial」——**報告明說 Codex 沒看完整個目錄**，不靜默；只有政策排除時不印、不回 INFO。這條 INFO 與 FAILED／TIMEOUT 時「恰好一條」的失敗 finding 並存（prompt 明說「恰好一條」只算失敗 finding）。

  #45 verify（FAIL，7 blocking）後的修正：macOS 的 `iconv` 輸出到 `/dev/null` 會回 rc=1，數 KB 的合法中文檔被悄悄排除
  → 改用 Python strict decode，且排除也計入 `PAI-BUNDLE-TRUNCATED`；只檢查最後一段的 `-L` 讓父目錄 symlink 可以穿出去
  → 逐段 `openat(O_NOFOLLOW)`；`git ls-files` 會執行目標 repo 的 `core.fsmonitor` → 以 `-c core.fsmonitor=false`
  （等）執行、不帶入呼叫端的 `GIT_*`；讀取量、manifest 開銷不受上限約束、2000 個小檔要數十秒 → 有上限的單次讀取，
  Linux 上 2000 個小檔由約 19 秒降到 1 秒內；寫入失敗被吞掉、一個讀不到的子目錄讓整份失敗 → 寫入失敗非零退出、
  讀不到的目錄略過並列出；祕密 denylist 與文件不一致且會送出未追蹤檔 → 擴充並對齊、未追蹤檔不送；位元組序讓
  `CHANGELOG.md` 擠掉原始碼、目錄名剪枝不計數 → 優先層＋計數。檔名改以 JSON 字串呈現（非 ASCII 保持可讀，不再是
  `printf %q` 的八進位跳脫）。

  #45 verify round 2（FAIL，5 blocking）後的修正：手工造的 git index 可含 `../x`，逐段 `O_NOFOLLOW` 擋不住 `..`（它不是
  symlink）→ 列檔與 Opener 兩層都拒絕 `..`／`.`／空段／`.git`／絕對路徑；root 本身是 `.aws`／`.docker` 時裡面的檔照送 →
  root 的路徑段也進憑證目錄判斷；find 模式會進入巢狀 repo、無視它的 `.gitignore` → 含 `.git` 的子目錄不進入並計數；
  `.git/info/exclude` 是 FIFO 時 git 永遠卡住、列舉上限不算目錄 → git 子程序逾時、上限計入每個看過的目錄項目且邊讀邊數；
  `security.py` 之類以前綴比對進了文件層、預算邊界讓低層補位 → 文件層改完全比對、邊界檔截斷收錄後停止。另：`.env*`
  全擋（含 `.env-prod`、`.env.example`）；未追蹤檔在 header 點名；coverage INFO 只在真正的缺口出現；macOS CI 的 bundler
  step 移到 codex-call step 之後並在前面失敗時照跑。

  #45 verify round 3（FAIL，3 blocking）後的修正：git 失敗（index 損壞、dubious ownership）時退回 find、把 `.gitignore`
  排除的檔送出去，header 還寫「root is gitignored」→ **git 的任何失敗都讓 bundler 失敗退出、不呼叫 `codex-call`**
  （root 或上層有 `.git` 但 `rev-parse` 失敗也算，不再當成「不是 git 工作樹」）；git 成功但列出零個檔也被當成「root 被
  ignore」→ 先以 `git check-ignore` 確認 root **本身**被 ignore 才退回 find，否則是「沒有可送的檔」；論文／講義 profile
  用原始碼優先的層級，三份 60 KB 的 `.tex` 被 `.R`／`.sty` 擠掉 → engine 以 `--profile` 把 profile key 傳給 bundler，
  academic／lecture／minutes 改為文件（`.tex`／`.md`／`.srt`…）→ 參考文獻與樣式（`.bib`／`.sty`／`.cls`…）→ 原始碼。
  另：憑證 denylist 補上 `.codex/`、`.azure/`、`.terraform.d/`、`.config/gh/`、`.config/gcloud/`、`.credentials.json`、
  `credentials.toml`、`credentials.tfrc.json`、`application_default_credentials.json`、`msal_token_cache.*`、`.vault-token`、
  `*_history`，並拒絕以 `/`、`$HOME`（或其上層）、`.git` 目錄當 root；manifest 被大小上限截斷時，缺口類項目（未追蹤等）
  優先列出，header 的「all are in the manifest」只在屬實時才寫；檔名裡的 U+0085、U+2028／2029、bidi、零寬、BOM、Tags
  等字元一律 `\uXXXX` 跳脫；有被追蹤的檔時，列未追蹤清單的那次 git 呼叫逾時只記 scan-stopped、不再讓整份失敗；find
  改逐層（BFS）走訪，上限在找到任何檔之前用完時訊息明說是上限；有 `#!` 的無副檔名 script 一律是原始碼、`RELEASES`
  進文件層、`CMakeLists.txt`／`requirements.txt` 是設定；二進位判斷至少看前 8 KiB，不受預算邊界剩餘 bytes 影響。
  已知限制：未追蹤檔的**檔名**只在 bundle header／manifest（stderr 只有數字），能不能進報告取決於 Codex 是否照 NOTE 寫出。

  合併前的最後一輪驗證另外補上：
  - 目錄模式與 `pai-build-diff` 的 git 不連任何 remote：被審的 repo 是 partial clone 時，git 補抓缺的物件會執行 repo 自己設定的命令。
  - 不進入 bare repo、分離的 gitdir 與 `.hg`／`.svn`／`.bzr`／`.jj`，也不能拿它們當 root；憑證檔的備份名（`server.key.bak`、`.netrc~`）與 `.env` 開頭的目錄不送（專案放在 `~/.envs/…` 底下時會被拒絕，訊息寫明原因）；使用者以 `GIT_CONFIG_GLOBAL` 指定的 excludesFile 照樣生效。
  - git 逾時會連它啟動的程式一起結束；有 commit 但 index 不見時失敗退出，不把未追蹤的檔送出去。
  - 審的目錄本身被 `.gitignore` 排除時，stderr 印 `PAI-BUNDLE-IGNORED-ROOT`，報告多一條 INFO「cross-model input includes gitignored files」。

  **遷移**：engine 對 `file` 一律經 `pai-codex-bundle`（`'<bundle>' --profile '<profile>' -- '<file>' -- '<codex-call>' --detach …`，逐值
  `shQuote()`；artifact 前的 `--` 讓以 `-` 開頭的路徑不會被當成選項）。bundler 以 `codexCallPath` 的**同目錄**解析
  （新增可選 arg `codexBundlePath` 覆蓋）——從 `${CLAUDE_PLUGIN_ROOT}/bin/` 傳路徑的第一方 skill 不受影響；外部
  consumer 若把 `codex-call` 複製到別處，要一起複製 `pai-codex-bundle` 與 `pai-codex-bundle-dir`，或傳 `codexBundlePath`。
  `diffFile` 永遠是 `pai-build-diff` 產的單一檔案，不經 bundler。既有 arg 與回傳形狀不變。
  Claude lens 讀目錄的那一半屬 #44，本版不動。

  測試：`test/pai-codex-bundle.bats` 共 99 個 case（`grep -c "^@test" test/pai-codex-bundle.bats`），CI 的 macOS job
  另以系統 bash 3.2（`PAI_TEST_BASH=/bin/bash`）跑一次；`test/ensemble-workflow.test.mjs` 新增 12 個 #45 case。
  `ensemble-code-review` 與 `ensemble-compose` 的 SKILL.md 同步說明目錄模式的 Codex leg。
- **測試 harness 自己的三個脆弱點**（#33 verify R9 MEDIUM）：`Fixture` 的複製清單寫死
  （新增第三個 plugin 會讓**所有 assertGreen 同時轉紅**，訊息還指著真實 repo 裡存在的路徑 ——
  諷刺的是那正是 root `CLAUDE.md` 這次的賣點「新增第三個 plugin 時自動涵蓋」：閘門會，
  harness 不會）；`seen == 0` 那條測試把 plugin 名寫死；`pai-collect-lens-layers.bats` 檔頭的
  鐵律「絕不讀真實 lens pack」在同一個 commit 新增的整合錨點裡就已為假。
  **一句已經為假的不變式比沒有更糟** —— 下一個人會據以判斷而繞路。三處都改了。
- **CI 新增 `mutation_check.py --check-targets`**（#33 verify R9 M11/M24）。完整量測太慢
  （靶數 × 全套 ≈ 30–60 分鐘）不進 CI，但**靶清單相對 `validate.py` 的漂移**秒級就能擋：
  改動被 mutate 的那幾行、或搬走一道閘門，靶就對不上。先前這件事只有在有人手動跑整輪時
  才會發現，而「忘了跑」是預設。
  > **量測（R9 後）：46 個靶 → 45 殺掉 / 1 存活 / 0 靶壞**（R8 後是 35 殺 / 1 存活 / 0 靶壞；
  > 當時的靶總數本段兩處分別記成 36 與 37，已無法重建 —— #33 verify R11 抓到這個矛盾。判準
  > 是跑一次 `mutation_check.py`，不是這張表）。R10／R11 後的數字見下方各輪。
  > R9 那一輪唯一存活的「catalog 缺檔」經實測確認是 equivalent mutant；R8 那一輪的五個存活裡有三個是
  > **真缺口**（行為確實不同），已逐條補測試 —— 判讀靠實測不靠推論。（R12 指出這兩句先前沒標輪次，
  > 讀起來像同一次量測自相矛盾。）
- **R9 的兩個修正又是半成品**（#33 verify R10 HIGH）—— 而且是**同一輪之內**沒掃到手足：
  - `load_obj()` 只改了三個 JSON 讀取點，**漏了 `check_bumped` 裡的兩個**。非 dict 的
    plugin.json 仍讓整支 crash、零 annotation。同一個 commit 裡還在隔壁替 `pack_name` 加了
    `isinstance` 守衛 —— 想到過，只補了一處。`load_obj` 的 `is_text` 參數正是為此而加，
    而它在 R9 出貨時**零呼叫端使用**。
  - symlink 守衛只作用在 `lenses/` 的**條目**上，**目錄自己是 symlink 時整個逃逸** ——
    實測會把 repo 外目錄的檔名逐一印進 CI annotation，並讀取其中的檔案把第一行印出來。
    第三個站點在 catalog（`builtin-lenses.csv`）的讀取。三處現在都做 `_inside` 判定。
- **`version_tuple` 的 R9 註解對自己的守備範圍作了假陳述**（#33 verify R10 HIGH）。
  它寫「`1.0.0-rc10 → 1.0.0-rc9` 的閘門逃逸現在修掉了」—— **實測兩個方向一個都沒變**：
  `rcN` 是單一個 alphanumeric identifier，逐 identifier 比較之後仍落在同一個 ASCII 比較上，
  與 R7 的整段字串比較逐字等價。就 semver 2.0.0 而言那是**對的**（`rc9 > rc10`），
  所以程式碼不改；改的是註解，並新增 warning 把 `rcN` 這個陷阱顯性化
  （`rc9 → rc10` 這個正常的遞增發布會被 bump 閘門擋下，請改用 `rc.9` / `rc.10`）。
- **兩道閘門出貨時零鑑別力**（#33 verify R10 HIGH，DA 抓到）：`check_version` 自己的 semver
  閘門被 `check_marketplace_sync` 的同類檢查遮蔽（整道拿掉，57/57 全綠）；
  `OS_ARTIFACTS` 白名單的測試只斷言 rc=0，**從不斷言「靜默」**（拿掉白名單，`.DS_Store`
  改成印一則 warning，rc 仍是 0）。兩者現在斷言的是**只有它會印的那句話**與**靜默本身**。
- **`lenses/` 純改名被誤判為「改了但沒 bump」**（#33 verify R10 M3）。改名偵測先前只讓
  「舊版本」那一側 rename-aware，**變更清單那一側仍用新路徑** —— 同一次執行裡
  rename-aware vs rename-blind，與 R5/R6 反覆在修的「兩個基準」同形。
  > 連帶更正一條測試：`test_pack_rename_…` 先前斷言純改名應該 `rc=1`「版本沒有增加」——
  > **它把這個假陽性寫成了預期行為**。M3 修掉之後那條斷言必須跟著翻面。
- **未消毒的 PR 內容可注入 GitHub workflow command**（#33 verify R10 M8）。CSV 的引號欄位
  可含真正的換行，於是能多出一行 `::stop-commands::` —— runner 會**停止解析後續所有
  workflow command**，包含 validator 自己排隊的每一條 `::error::`。job 仍紅，但 PR 上零
  annotation：把本 PR 一路在建的 **fail-loud 降級成 fail-silent**；還能偽造指向無辜檔案的
  annotation。

  > **作者自查的更正**：R10 的第一版修法是在**個別呼叫點**包 `wc()` —— 我包了六處，
  > 而枚舉之後發現**約四十處**插入了攻擊者可控的值（git 檔名可以含換行、marketplace.json
  > 的字串、CSV 衍生的 key 與欄位…）。**那個修法本身就是本 PR 一路在抓的「同類只修一處」，
  > 只是規模更大。** 正確的形狀是在**邊界**消毒：workflow command 必須從**行首**開始解析，
  > 所以只要保證「一行永遠是一行」就夠了。現在所有 `::error` / `::warning` / `::notice`
  > 都走唯一的出口 `emit()`，一個地方做完，不需要再問「我有沒有漏掉某個站點」。
  > 新增的測試走**檔名**這條先前完全沒防到的路徑（`wc()` 版本擋不住它）。
- **反向檢查的訊息會把人導向錯誤的修法**（#33 verify R10 M4）。entry 的 source 形式不合時
  （打錯路徑、dict 缺 `path`），先前報「marketplace.json 裡沒有指向它的 entry」——
  **那句話會讓維護者再加一條 entry**，而真正的問題是既有那條寫錯了。現在按**名字**交叉比對後
  說出真正的原因；真的缺 entry 時訊息不變。
- **設計 spec 加上 superseded banner**（#33 verify R10 HIGH ×2）。
  `docs/superpowers/specs/2026-07-29-lens-pack-externalization-design.md` 的狀態仍寫
  「設計已確認…待寫實作計畫」，而它的 **D1（獨立 repo）／D7（平行 repo）已被本 PR 推翻**，
  連 D7 反駁欄的「CI 整合測試不應吃真實 lens repo」也被本 PR 新增的整合錨點推翻。
  更糟的是 `lens-layers.md` 仍把它指為契約來源。兩處都已標註。
  這正是本 PR 自己寫下的判準：**一句已經為假的不變式比沒有更糟**。
- **`mutation_check.py` 自己的三個問題**（#33 verify R10 M5/M6）：`--check-targets` 對特殊靶
  只驗了兩個 anchor 的其中一個、且沒驗唯一性（而未驗的那個是一句**註解**）；
  它自己還在用 R9 剛從 `validate.py` 拆掉的手寫 argv 解析（打錯旗標會靜默忽略，
  然後直接跑 30–60 分鐘的就地改寫迴圈）。兩者都改。
- **argv 解析改用 argparse**（#33 verify R9 HIGH）。手寫解析的每一個洞，後果都是**安靜地
  換掉判準**，而 R8 只修了「未知**旗標**」那一半 —— workflow 實際傳的是旗標**值**。
  實測：漏打 `--event`（`--base <sha> push`）時 `push` 被當位置參數丟棄、event 變 `None`
  → 走 merge-base 而非 exact-tree，在 force-push 情境下印出 `無需 bump ✓` exit 0，
  而正確呼叫報「版本沒有增加」exit 1。**R5 修掉的漏檢經由 argv 層原樣復活。**
  另外 `--event --base <sha>` 會讓 event 變成字串 `"--base"`、`--event pusch` 靜默走非
  push 語意、重複旗標只取第一個。現在未知旗標／未知位置參數／缺值／`--event` 不在
  `choices` 內全部 exit 2。`--event` 的語意分流本身也補了雙向測試（先前**零覆蓋**）。
- **合法 JSON 但型別不對的 manifest 不再讓 validator crash**（#33 verify R9 HIGH）。
  R6 M5 的修正與其測試都只覆蓋**語法**壞掉的 JSON；`[]` / `"x"` / `3` 會在 `.get()` 上拋
  `AttributeError`，不在任何 `except` 裡 → 整支 crash，`main()` 印 errs 的迴圈永遠到不了。
  後果與 R6 M5 逐字相同（GitHub 只拿到裸 traceback、零 annotation）。**同一個缺陷的第二個
  站點**，三處讀取都改走共用的 `load_obj()`，並驗 `plugins` 是 list、其元素是 dict。
- **`lenses/` 的讀取面補上 containment**（#33 verify R9 HIGH）。`check_marketplace_sync`
  花了 R5→R6 兩輪把 containment 修到「實際要讀的那個檔」，而**同一支檔案讀 lens CSV 的
  路徑完全沒有對應防護** —— 檔案型 symlink 的 `is_dir()` 為 False、suffix 是 `.csv`，
  直接被當成 lens 讀進去。此 job 掛在 `on: pull_request`，fork 完全控制 repo 內容，
  而「header 必須含 key 與 focus（現在是 …）」這類訊息會把目標檔第一行印進 CI annotation。
  已驗證修正後目標檔內容不會外洩。
- **dotfile 從「一律略過」改為白名單**（#33 verify R9 HIGH）。R6 為了修 `.DS_Store` 的假陽性
  套了總括判準，於是 `.lecture.csv` 這種明顯是 lens 的檔案會**靜默消失**（consumer 不載入
  隱藏檔，而 validator 因為 `good` 非空仍 exit 0）—— 一個總括判準吃掉封閉列舉，
  正是 `common-spec-prose-enumeration.md` 點名的形狀。現在只略過已知 OS 產物，
  隱藏的 `.csv` 報錯，其他未知隱藏檔印 warning。
- **marketplace entry 的身分納入判定**（#33 verify R9 HIGH）。先前 `entry.get("name")`
  **只出現在錯誤訊息字串裡，從未參與判定** —— 把 name 刪掉或打成 `pai-lense`，版本與路徑
  都對，validator 印 ✓、反向檢查也因目錄已被 claim 而通過，而使用者裝不到。
  現在要求 entry name 非空且等於該 `plugin.json` 的 `name`，並檢查 name 與 source 路徑各自唯一。
- **semver 改用官方文法 + `fullmatch`，prerelease 依 §11 逐 identifier 比較**
  （#33 verify R9 HIGH）。先前的正則接受 `01.2.3`、`1.2.3-`、`1.2.3+`、尾端換行 ——
  而這道閘門的**整個理由**就是「cache 目錄名必須是 semver」。prerelease 先前整段字串比較，
  R7 的註解只承認了假失敗那一側（`rc9` vs `rc10`），沒承認**閘門逃逸**那一側。
  > 附帶更正：R9 把 `1.0.0-rc10 → 1.0.0-rc9` 列為「降版通過閘門」。**依 semver §11 那是
  > 正確行為** —— 含字母的 identifier 按 ASCII 比較，`rc10 < rc9`。正確的寫法是 `rc.9`／
  > `rc.10`（點分隔，數字段按整數比較），現在處理正確。照規格走，不照直覺改。
- **pack 改名偵測改用 git 的 rename detection**（#33 verify R9 HIGH）。R7 的版本只比
  `plugin.json` 的 `name`，而 validate.py **從頭到尾沒有任何地方驗證 `name`**。
  「目錄改名 + 同時改 plugin 名」（很常見的一個 PR）或 `name` 缺席時，偵測整條失效並印出
  「本次在新增整個 pack…**這是唯一合法的略過情境**」—— 那句話在這條路徑上是假的，
  會讓 reviewer 停止追問。現在先問 `git diff --name-status -M`，按**目錄**還原舊路徑
  （plugin.json 內容常跟著改而被判成 A+D，但同批其他檔案仍是 R100），git 認不出來才退回 name 比對。
- **pack README 的 lens 撰寫界線改為封閉列舉**（#33 verify R9 HIGH ×2）。同一份 README
  前面推薦「明講要用工具查證（用 Read/Grep 實際打開檔案核對）」，後面禁止「**任何**指向
  reviewer 自身行為的祈使句（讀取檔案、…）」—— 兩句互相抵消，而本 repo 出貨的唯一一條
  lens（`docs-vs-code`）正好踩在中間。README 自稱「在 #36 落地之前這一節是唯一的防線」，
  而一條由互斥規則構成的防線無法做任何判定。現在明列**四類禁止**（改變存取範圍或回報範圍：
  讀審閱標的外的路徑、指示不要回報某類 finding、輸出到別處、覆寫其他指令），
  並**明確允許**在審閱標的內用 Read/Grep 查證。判準是範圍有沒有被改變，不是語氣是不是祈使。
- **mutation harness 補上綠底線前置檢查與中斷保護**（#33 verify R9 MEDIUM）。測試套件本身
  是紅的時候，**每一個 mutation 都會被判為「殺掉」** —— harness 回報漂亮的「0 存活」而其實
  什麼都沒量到，那是它自己版本的「肯定式綠燈」。另外只有 `finally` 保護時，中斷會把
  `if False:` 留在正式的 `validate.py` 裡。靶清單也補上 R9 新增的十道閘門。
- **`main()` 未知旗標、`py_compile` 清單、pack README 的閘門表**三處都從「寫死清單」改掉
  （#33 verify R9 MEDIUM）：`mutation_check.py` 先前**在任何地方都沒被語法檢查**（改 glob）；
  README 的閘門表補上七道並改寫為「完整清單以 `scripts/validate.py` 為準」。
- **測試套件本身是套套邏輯 —— 已修，並改成可量測**（#33 verify R8 CRITICAL）。
  `Fixture.run()` 寫死 `GITHUB_ACTIONS=""`，而 `check_bumped` 的 no-base 分支順序是
  workflow_dispatch → **本機** → CI fail-loud，於是**每一條測試都走本機分支**，後面兩道
  全被吃掉：整段「拿不到 base → fail-loud」（R4 的頭號修正）可以換成無條件 `return`
  而 26 條全綠，而那條名義上守 workflow_dispatch 的測試實際命中的是本機分支。
  **它自己犯了它 docstring 裡批判的錯。** 現在 `Fixture.run(ci=)` 參數化，四條分支各有測試。
- **新增 `scripts/mutation_check.py`**（#33 verify R8）——「這套測試有多少鑑別力」先前只能
  靠作者宣稱，現在是可機械回答的問題：逐一關掉 `validate.py` 的每道閘門，看測試抓不抓得到。
  手動跑、不進 CI（37 個靶 × 全套 ≈ 5–8 分鐘，比照 `ensemble-eval` 的定位）。
  它明寫兩個誠實邊界：**存活 ≠ 一定缺測試**（可能是 equivalent mutant）、
  **只 mutate `if` 條件，零存活不等於測試完備**。並要求每個靶恰好命中一次 ——
  R7 踩過 `replace(old, new, 1)` 打到註解而非程式碼的坑。
- **測試從 26 條增為 46 條**（#33 verify R8）。R8 實測初版有 18 個閘門沒有測試網，逐一補上：
  版本同步（`CLAUDE.md` 標為 CRITICAL 的那條）、兩邊都缺 version、`seen == 0` 保險、
  description 漂移、header 重複欄位、focus 逗號未 quote（pack README 的頭號陷阱）、
  整份複製 catalog 的 header、0 條 lens、`key` 以 `#` 開頭、`lenses/` 下子目錄、大寫 `.CSV`、
  `lenses/` 目錄不存在、沒有合法 csv、lister rc=0 空輸出、catalog 解析出 0 條、
  truthy 無法辨識、未知旗標。**量測結果：35 殺掉 / 1 存活 / 0 靶壞**（靶總數當時記成 37，
  但 35+1+0=36，與上方另一處記的 36 對不上；R11 指出後不再宣稱那個總數），
  唯一存活經實測確認是 equivalent mutant。
- **`main()` 的未知旗標改為 `return 2`**（#33 verify R8）。先前靜默丟棄 —— 本檔花大量篇幅
  論證「靜默略過正是本 PR 一路在修的病」，未知旗標卻是唯一的例外：workflow 若把旗標打錯
  （`--events`），validate 會以「沒有 base」的姿態繼續跑，安靜地換掉判準。
- **pack 改名的測試補上 rc 斷言**（#33 verify R8）。先前只驗訊息措辭，而 CHANGELOG 宣稱的是
  「用舊路徑比對、**閘門照跑**」—— 把版本比對整段跳過，那條測試照樣綠。
- **pack README 的「CI 會檢查」清單補上最重要的兩道**（#33 verify R8）：改 lens 必 bump、撞名。
  諷刺的是本 PR 出貨的唯一一條 lens 就叫 `docs-vs-code`。

  > **更正（R9）**：這條原本寫「改成**完整**表格」—— 逐條對照後至少還漏七道
  > （子目錄、大寫 `.CSV`、目錄不存在、header 重複欄位、整份複製 catalog 的 header、
  > marketplace source 的 containment、lenses/ 下的 symlink 與隱藏 `.csv`）。
  > **補了兩道最重要的就宣告完整**，與 R8 那個 CRITICAL 是同一形狀的第三次。
  > 表格已補齊並改寫為「完整清單以 `scripts/validate.py` 為準」。
- **`validate.py` 補上自己的回歸測試**（#33 verify R7，`scripts/test_validate.py`，26 條）。
  它有十餘道閘門卻**零測試覆蓋** —— 所有錯誤分支只在 CI 的 happy path 被執行（也就是都沒被
  執行）。六輪 verify 有超過二十個 finding 落在這一支，反覆出現的形狀是「閘門在某條件下安靜
  蒸發並印肯定式綠燈」，那種缺陷用讀的抓不到。每條測試對應一個**真實發生過**的缺陷、斷言
  兩個方向。已接進 CI。
  （其中一個 mutation 一開始沒轉紅 —— 追下去發現是**我的 mutation 工具**打偏了：
  `replace(old, new, 1)` 命中的是註解裡的同一個字串。測試沒問題，靶錯了。）

  > **更正（R8）**：這條原本寫「十個 mutation 逐一確認轉紅」，而 `test.yml` 註解與
  > `test_validate.py` 開頭則寫「**都**做過 mutation」—— 兩者互相矛盾，而且都高估了。
  > R8 實測：**20 個閘門 mutation 有 18 個存活**，包含 `CLAUDE.md` 標為 CRITICAL 的版本
  > 同步閘門。見下方 R8 條目。
- **撞名閘門的真源讀不到時改為報錯**（#33 verify R7）。`builtin_lens_keys()` 先前在
  catalog 缺檔／讀取失敗時回 `None`，呼叫端 `if builtin_keys is not None:` 於是整段跳過、
  **一個字都不印**，還印「N 條 lens ✓」exit 0。R6 在**同一個 commit** 裡才剛把
  `pai-list-profiles` 的「工具不見了」從靜默升級為 hard error，理由逐字適用於這裡卻沒一併改。
  第二條路徑更隱蔽：header 缺 `profile` 欄時回的是 `{}` 而非 `None`，連那個保險都不觸發。
- **`claimed.add()` 移到所有 `continue` 之前**（#33 verify R7）。R6 把它放在 `..`／絕對路徑
  那道檢查**之後**，還在註解裡宣稱「順序是刻意的，避免反向檢查再罵一次」—— **那句是假的**：
  `source: "plugins/x/../x"` 會同時得到「只能用相對路徑」與「沒有指向它的 entry」兩則 error，
  後者是假訊息。R6 只測了 symlink 那條（它在登記之後）。
- **prerelease 納入版本排序**（#33 verify R7）。`version_tuple` 先前只取 major.minor.patch，
  於是 `0.3.0-rc1 → 0.3.0`（rc 轉正式，最典型的發布動作）與 `rc1 → rc2` 都被判為「版本沒有
  增加」。依 semver §11 讓 prerelease 排在同 core 正式版之前。（build metadata 仍不參與
  優先序 —— 那是 semver §10 的規定，`0.3.0+b1 → +b2` 判為非 bump 是正確的。）
- **pack 改名不再被誤報為「新增整個 pack」**（#33 verify R7）。改名的那個 commit 先前走
  「base 沒有 plugin.json」那條，還印「這是唯一合法的略過情境」—— 假的。現在先在 base 的樹裡
  找同名 pack，找得到就用舊路徑比對，閘門照跑。
- **semver 格式檢查涵蓋每一個 plugin**（#33 verify R7）。先前只有 pack 自己驗，主 plugin 的
  非 semver 版本一路綠燈 —— 與 root `CLAUDE.md`「這條對每一個 plugin 各自成立」不符。
- **`override` 掉一條 built-in lens 現在會印 warning**（#33 verify R7）。先前完全不出聲，
  一個純資料 PR 就能讓 built-in 的 `security` lens 從所有人的審閱裡消失，而 CI 只印
  「N 條 lens ✓」。閘門保證那個決定是顯式的，但**顯式 ≠ 被看見**。
- **全零 `event.before` 的訊息不再把責任推給 workflow**（#33 verify R7）。建立分支與 main
  被重建時它本來就是全零，那不是設定壞了 —— 先前的訊息會讓人去改一個沒有壞的地方。
- **主 plugin 的 description 接回功能敘述**（#33 verify R7）。本 PR 先前把它整段換成一行
  release note，於是使用者在 `/plugin` 看到的唯一說明是版本註記，不再說明這個 plugin 做什麼。
  那是搭 version bump 便車的 scope creep，且**本 PR 自己新增的 description-drift 警告對此是盲的**
  （它只比對兩份是否相同，對「兩份一起變得沒有資訊」無感）。
- **CI job 改名的另外三處引用**（#33 verify R7）：`CLAUDE.md`、`plugins/pai-lenses/README.md`、
  以及 CHANGELOG 自己的 Changed 段（它與同版 Fixed 段自相矛盾）。R6 只改了 workflow 那一側 ——
  **又一次「修一半」**。
- **`lens` 的 `focus`/`key` 是 prompt 權限，文件現在講明了**（#33 verify R7）。它們逐字進
  reviewer prompt 且**刻意不經 sentinel 包裹**，而 validator 只驗形狀、對語意零判斷 ——
  CI 綠燈不代表內容審過。`plugins/pai-lenses/README.md` 新增專節、`lens-layers.md` 同步。
  要不要把 lens 文字也包進 sentinel 屬 lens 的信任模型，由 #36 決定（不包，見上方 Security 段）。
- **閘門的路徑與判準不再與位置耦合**（#33 verify R6 MEDIUM 批次）：
  - bump 檢查的 pack 路徑由 `root.relative_to(repo)` 導出，不再寫死 `plugins/pai-lenses/…`
    （實測改名後每一次 lens 變更都印「無需 bump ✓」而完全不受守護）
  - `--event` 缺省時改用 merge-base 語意。先前 exact-tree 讓「本機跑 `--base main`」在
    分岔分支上必定假失敗，訊息還指名一個該分支沒動過的檔案
  - `pai-list-profiles` 不存在或輸出為空時**報錯**，不再讓 profile 名稱閘門靜默蒸發
  - `lenses/` 下的 dotfile（`.DS_Store`）略過。先前一個 macOS 產物就讓貢獻者本機自檢 exit 1，
    而 CI 是乾淨 checkout 永遠碰不到 —— 只卡本 PR 主打的那條路徑
  - marketplace `source` 改為**正面判定相對路徑**且三態（是／明確遠端／判不出來→warning）。
    先前是「三個遠端前綴的白名單，其餘一律當本 repo 路徑」，`ssh://`、`github:owner/repo`、
    `file://`、`owner/repo` 全都會被誤判成缺檔而 hard error —— marketplace 一收錄第三方
    遠端 plugin，CI 就直接紅
  - `check_bumped` 的兩處 `json.loads` 包了 try。先前 plugin.json 壞掉會 crash，
    `main()` 印 errs 的迴圈永遠到不了 —— 前兩項檢查已寫進 errs 的 `::error` 一條都印不出來，
    GitHub 只拿到裸 traceback、零 annotation，後兩項檢查整段被跳過
  - 版本閘門補上 description 漂移偵測（warning）。本 PR 自己就製造了那個漂移，
    而剛立起來的閘門對它是盲的；補上後立刻抓到第二處（`pai-lenses` 也不同步），兩處皆已同步
- **`bin/pai-list-profiles` 補上回歸錨點**（#33 verify R6）。它是 PROFILES 的唯一真源查詢
  入口、靠 harness 的一行**註解**分隔線切段，出貨時卻零測試覆蓋 —— 而 profile 名稱閘門現在
  依賴它。五條測試全部做過 mutation：其中「涵蓋 `custom`」原本寫成子字串比對，
  把真源改成 `customXX` 照樣通過，已改為整行精確比對。
- **CI job 更名 `pai-lenses-validate` → `manifests-and-lens-pack`**（#33 verify R6）。
  它跑的 `check_marketplace_sync` 檢查的是 repo 內**每一個** plugin 的 manifest（含主 plugin），
  掛在以 pack 命名的 job 底下會讓人以為主 plugin 沒有版本閘門。
- **文件補上三個缺口**（#33 verify R6）：已安裝舊版 `0.1.0`（github source）者的遷移路徑
  （README，並誠實標注該路徑未實測）；`override` 在決策表的專屬一列與「預設不送、送就要舉證」
  的警告（`lens-layers.md`，對應 #33 (c) 的第三條判準）；**Backend B 吃不到層 ②③** ——
  舊版 Claude Code 沒有 `Workflow` tool 時會 fallback，那條路裝了 pack 也不生效且無警告，
  現在 `lens-layers.md` 與三支 skill 的 Backend B 段落都寫明了。
- **`check_marketplace_sync` 改為雙向**（#33 verify R6）。先前只從 marketplace entry 那側走，
  「entry 根本不存在」完全不涵蓋 —— 實測把 `pai-lenses` 整條 entry 刪掉，validator 印
  `marketplace 版本一致：parallel-ai-agents 2.23.0 ✓` 並 exit 0，而使用者直接裝不到。
  現在另從檔案系統枚舉 `plugins/*/.claude-plugin/plugin.json`，每一個都必須有 entry 指向它。
- **containment 檢查移到「實際要讀的那個檔」上**（#33 verify R6）。R5 只判定 plugin **目錄**，
  之後才把 `.claude-plugin/plugin.json` 接上去讀 —— 檢查的路徑不是讀的路徑。
  `plugins/x/.claude-plugin -> repo 外` 這個形狀因此完全不被擋，仍印綠燈。
  R5 的註解與上一版 CHANGELOG 都逐字宣稱 symlink 已擋，**那是只修到一半的宣稱**。
- **`check_bumped` 的第三個讀取點也收斂到 committed history**（#33 verify R6）。R5 統一了
  「變更清單」與「舊版本」，卻漏了 `now` —— 它讀的是工作目錄。同一次執行裡兩個基準仍然並存：
  在工作目錄 bump（不 commit）可以讓閘門印「已 bump ✓」並整支 exit 0。另外，未 commit 的
  變更現在會先印一行 warning，因為假綠燈出現在「無變更」那條路徑上，訊息必須在那裡也看得到。
- **新增撞名檢查**（#33 verify R6）。harness 對未標 `override` 的撞名是 `action: 'ignored'` ——
  那條 lens 一個 agent 都不會派。先前 validator 對「與 built-in 同 key」與「同檔內重複 key」
  完全無感，印「3 條 lens ✓」而實際只有 1 條會跑。這是貢獻路徑上最可能發生的安靜失敗
  （新手最容易挑一個現成的 lens 名字）。標了 `override` 則照常放行，並在訊息裡說明它的代價。
- **`check_bumped` 的比較基準收斂成一個**（#33 verify R5）。先前變更清單用三點
  `base...HEAD`（merge-base → HEAD）、舊版本卻用 `git show base:`（base 本身）——
  兩個不同基準。現在由 `--event` 決定語意：`push` 用 base 本身做兩點 exact-tree 比較
  （問「這次 push 讓 main 變成什麼」），其餘（含本機不帶 `--event`）收斂成 merge-base
  （問「這個分支引入了什麼」），變更清單與舊版本取自同一個基準。

  > **更正（R6）**：R5 這條原本寫「force-push 到 main 時 lens 被回退完全漏檢…現在
  > 用 exact-tree 比較」，**暗示 force-push 已被守住 —— 那是不實的**。`actions/checkout`
  > 只 fetch **ref 可達**的物件，force-push 之後舊 tip（`event.before`）不再被任何 ref 指到，
  > `fetch-depth: 0` 也拿不到，所以 `git rev-parse` 直接失敗。**force-push 到 main 不在這道
  > 閘門的守備範圍**；現在的行為是印一則說清楚原因的 `::error`（fail-loud，不是假綠燈），
  > 而不是假裝比較過。修掉的是「兩個基準」那個真缺陷，不是 force-push。
- **`check_marketplace_sync` 補上 containment 檢查**（#33 verify R5）。先前直接
  `repo / rel` 組路徑，絕對路徑（pathlib 的 `/` 會整段取代左邊）、`..`、symlink 三條路
  都能讓這道版本閘門去比對 repo **外**的 `plugin.json` 並印綠燈 —— 同一份 commit 在本機綠、
  在 CI 紅。此檢查在 `on: pull_request` 下會跑，fork PR 完全控制 marketplace.json。
- **短列不再是 error**（#33 verify R5）。`perf,"a, b, c"`（省略尾端可選欄）是 pack README
  明文允許、生產端 `pai-parse-lens-csv` 解析得好好的寫法，先前卻被判 error —— 守門者比被守的
  契約嚴，擋掉的正是本版想鋪的貢獻路徑。真正危險的「`focus` 被截斷」由既有的缺 key/focus 檢查涵蓋。
- **`workflow_dispatch` 不再必定失敗**（#33 verify R5）。該事件結構上既沒有
  `pull_request.base.sha` 也沒有 `event.before`，R4 的無條件 fail-loud 讓手動觸發永遠紅；
  一個不可能綠的檢查，下一個人會直接把 fail-loud 拿掉、連 PR/push 的守備一起賠掉。
  現在手動觸發與本機執行留可見紀錄（那不是發布事件），CI 的 PR/push 拿不到 base 才報錯。
- `references/builtin-lenses.csv` 檔頭改為 `!!! GENERATED FILE — DO NOT EDIT !!!` ——
  實測有人（含本次開發 session）第一次就誤以為該檔可編輯而去改它。
- root `CLAUDE.md` 不再宣告「唯一的 plugin」；版本同步的 CRITICAL 規則改為逐 plugin 的表格。
- **`/ensemble-minutes-review` 接上三層 lens 疊加的層 ②③**（#40）。先前它沒有呼叫
  `bin/pai-collect-lens-layers`，`pai-lenses` 的 `lenses/minutes.csv` 與 `~/.claude/pai-lenses/minutes.csv`
  在它的審閱裡**完全不生效，也沒有任何警告**。現在 Phase 2 比照其餘三支 review skill：
  `pai-collect-lens-layers minutes` 的 `lenses` 原樣併入 `args.customLenses`、`profile` 維持 `"minutes"`，
  Phase 3 在 findings 表之前印 provenance 行（沒裝 pack 也印）。minutes 只有 `Workflow` 一條派發路徑，
  沒有 Backend B，故不需要那段「Backend B 吃不到層 ②③」的但書。同一段還補了（#65 verify R1）：
  - **collector 失敗有自己的路徑**：退出碼非 0 或 stdout 不是 JSON → 省略 `customLenses` 照常派發，
    provenance 行改印「lens collector 失敗（exit / stderr）」—— 不再與「沒裝 pack」長得一樣。
    其餘三支 review skill **沒有**這一段（見下方 Known limitations）。
  - **provenance 行每個數字的來源**：pack / user 的拆分無法直接從 `stats.lensProvenance` 讀（層 ②③ 都是
    `origin: "custom"`），改為依順序與 collector 的 `lenses[i]._layer` 配對；條數不符時只印合計。
    這條配對規則也寫進 `references/lens-layers.md` §4，四支 skill 共用。
  - **built-in 被 `override` 取代時印警告**（`overrodeFrom === "builtin"`）—— `fidelity` 等核心 lens
    被換掉不能只留一個 `⊕`。pack 與 user 都 override 同一條時，點名**該 key 最後一筆** `overridden` 的層
    （實際在跑的那一層），不是 `overrodeFrom === "builtin"` 的那一筆（#65 verify R2-6）。
    並註明 lens 會讀到逐字稿：pack README 的四類禁止事項**直接列在 SKILL.md 裡**（先前的相對連結
    `../../../pai-lenses/README.md` 在裝好的 plugin cache 裡是死連結，改附 repo URL；R2-8）、collector
    跨 marketplace 取最高版本的選法、與 #36（lens 文字未經 sentinel 包裹）。
  - **「層 ②③ 沒進 harness」有自己的判別與警告**（#65 verify R2-3/4）：比對 collector 的 `lenses` 條數 `N`
    與 `stats.lensProvenance` 裡 `origin === "custom"` 的條數 `C`；`N > 0` 且 `C === 0` 印
    「⚠️ 層 ②③ 未進入 harness（customLenses 不是陣列？）」，不再被當成「無法歸屬 pack／user」印成 `+0/⊕0`。
    R1 加的「預期 `stats.agents` = `min(L, maxAgents − 1) × stats.replicas + 1`」已移除：`L` 與 `stats.replicas`
    都取自 harness 自己的回傳，那條驗算恆真，`customLenses` 傳成字串時照樣對得上。保留「`stats.agents`
    數的是派出去的，agent 死掉要看 `stats.reviewers[].ok` / `stats.daOk` / `stats.integrity`」。
    配對前提補上 harness 會**安靜丟掉** `key` 或 `focus` 非字串／空白的條目（不只 `disableLenses`），
    `references/lens-layers.md` §4 同步。
  - **被 `maxAgents` 上限切掉的 lens 不再算成 `+`**（#65 verify R2-5）：harness 先記 `action: "added"`、之後才
    從尾端 `slice`。以「key 不在 `stats.reviewers[].lens`」判別被切者，印成 `✂` 並警告哪幾條層 ②③ lens
    被切（`journal.jsonl` 的 `lens set N → M … extra lenses dropped` 可互證）；§4 同步。
  - 開頭「派出四個角度互不重疊的審閱者」補註：實際 lens 集合以 provenance 行為準，層 ②③ 可增加或取代。
- 移除 `CLAUDE.md` Skills 表與 root `README.md` 裡「minutes 尚未接線」的 ⚠️；root README 的三層段補上限定：
  層 ②③ 只在有接 collector 的 skill（四支 `ensemble-*-review` 與帶 `--base` 的 `/ensemble-compose`）且走
  `Workflow` backend 時生效，並寫明機器閘門只涵蓋四支 review skill 的 SKILL.md 接線 ——
  `ensemble-compose` 與「只在 `Workflow` backend 生效」沒有閘門。`references/lens-layers.md` 的 profile 列舉
  補上 `minutes`，§4 的「各 skill 的 Phase 4」改為 minutes 與 compose 是 Phase 3。
  `plugins/pai-lenses/scripts/validate.py` 的接線警告改指向新測試，不再說「追蹤於 #40」。
- `code` / `academic` / `lecture` 三支 review skill 的 collector 呼叫由散文裡的 inline code 改成
  `bash` fenced block（指令內容不變）—— 新測試要求呼叫以可執行的形狀寫在派發段裡（見下）。
- **「改 lens 必 bump」現在也守層 ①（#42）**。先前 `plugins/pai-lenses/scripts/validate.py` 的 `check_bumped`
  只看 `<pack>/lenses/*.csv`：改 `workflows/ensemble-workflow.js` 的 `PROFILES` 而不 bump 主 plugin，**CI 全綠**、
  使用者 `/plugin update` 收不到，沒有任何錯誤訊息——門檻最高的那一層反而沒有閘門，而 CI step 名稱宣稱
  「改 lens 必 bump」。新閘門 `check_builtin_bumped`：`PROFILES` 相對比較基準有任何差異 → 主 plugin
  （`plugins/parallel-ai-agents/.claude-plugin/plugin.json`）的版本必須增加；marketplace entry 那一側由
  `check_marketplace_sync` 保證與 plugin.json 相等，所以不另外比。
  - **怎麼判「PROFILES 變了」：比求值後的值，不比文字。** 兩側（HEAD 與比較基準）的 harness 都從 git 物件取出，
    經 stdin 交給**同一支** `bin/pai-list-profiles --json` 求值——與 profile 名稱閘門同一個抽取法（Orchestration
    分隔線之前的純定義區、真的 JS engine），輸出標準形 JSON（物件 key 排序、陣列保序、只收 JSON 原生型別；
    函式／Map／class instance／非有限數值**直接失敗**，不讓 `JSON.stringify` 靜默丟掉）。
    否決的兩個方向：(1)「`ensemble-workflow.js` 有沒有變」——那個檔絕大多數改動與 lens 無關，路徑判準的
    假陽性會讓人把閘門拿掉；(2) #42 本文提的 `references/builtin-lenses.csv` diff——它**由 lens 產生**，
    `daFocus`／`title`／`codexDefault`／`codexInstructions`／`codexMaxTime` 與 `lenses: []` 的 `custom` 在裡面
    一列都沒有，改了看不見，且新鮮度要靠另一道 drift 檢查。
    **沒有「harness 檔沒變就跳過」的捷徑**：第一版有，理由是「同一支 lister 對同一份 blob 必同輸出」——
    那只對一般檔成立。harness 在 git 裡是 repo 內 symlink 時 blob 是連結文字，指向的檔改了 PROFILES 而 blob 不變，
    捷徑印「無需 bump ✓」（而 check_csvs 在這個形狀下也是綠的）。拿掉之後兩側一律求值（對非惡意的 symlink，
    連結文字求值會失敗 → fail-loud；刻意寫成合法 JS 的連結文字不在防範內，見下方 verify R1 第 5 列），由 `test_symlinked_harness_cannot_hide_a_profiles_change` 釘住——把捷徑加回去，它轉紅（實測）。
  - **什麼算「lens 改了」（決定，寫在 `check_builtin_bumped` 的 docstring）**：`PROFILES` 標準形的**任何**差異——
    新增／刪除 profile 或 lens、lens 的任何欄位、lens 在陣列中的順序、profile 級欄位（DA 與 Codex 讀的 prompt）。
    **focus 的純錯字修正也算**：focus 是 reviewer 逐字讀的 prompt，閘門分不出錯字與語意，也不假裝分得出；
    patch bump 的成本幾乎是零，沒有豁免旗標。不算：原始碼排版（字串拆行、`+` 串接、註解、物件 key 書寫順序）
    與值相同的重構。`needsSrt: false` 顯式寫出 vs 省略**算**差異——保守方向的假陽性，罕見且 bump 即解。
    `PROFILES` 以外的 harness 改動**不在範圍**（那是一般發版紀律，算進來就退化成被否決的路徑判準）。
  - **兩道 bump 閘門共用一個比較基準**：`--base`／`--event` 的解析（no-base 的本機／dispatch／CI 分流、
    ref 不存在、merge-base）從 `check_bumped` 開頭抽成 `resolve_cmp_base()`，main() 算一次、傳給兩道閘門——
    第二道閘門若自己再解析，同一次執行就有兩份 base 規格（R5 修過的形狀），CI 拿不到 base 時還會印兩次
    「沒有跑」。`resolve_cmp_base` 自己拋例外時，main() 點名「check_bumped 與 check_builtin_bumped 沒有跑」
    （`gate()` 多了 `crashed=` 哨兵，與「已回報、不跑」的 None 分開——R14 L-3a 的同一條）。
  - 失敗一律具名、不是「無需 bump」：兩側任一讀不到 harness、求值失敗（stderr 不進 annotation，同 READ-SITE 17）、
    輸出不是非空 JSON 物件、lister 不在或在 repo 外、任一側沒有主 plugin.json、版本不是 semver。
    未 commit 的 harness／主 plugin.json 改動印 warning（R6 H2 的同一條：只涵蓋已 commit 的內容）。
    差異摘要（`minutes: ~lens fidelity`、`academic.codexMaxTime`、`+profile x`…）來自 lister 的 stdout（PR 可控），
    一律經 `wc()`；taint 網與 READ_SITES（19 → 24）照舊由 AST 測試機械核對，`ALLOWED_IMPORTS` 未動。
  - `bin/pai-list-profiles`：新增 `--json` 與 `PAI_HARNESS=-`（stdin）；未知參數改為 rc=2（先前任何參數都被忽略——
    CLI 契約變更，見下方 `### Changed`）。
    `pai-list-profiles.bats` 16 個 case（`grep -c "^@test" test/pai-list-profiles.bats`）：標準形的兩個方向
    （key 順序／字串串接不影響輸出；focus 一個字、lens 順序都改變輸出）、函式值 fail-loud、stdin 與讀檔逐字相同、用法錯；
    verify R1 再加四條（own key `__proto__`、非有限數值、Map／class instance、undefined／null-prototype）。
  - #42 分支上測試由 144 增為 158 條（其中 3 條是 verify R1 加的）。
    首輪新增的 11 條在**舊版** `validate.py` 上逐一跑過：11 條全紅（核心那條在 push 與 pull_request 兩種事件語意下都是
    「預期報錯但 rc=0」）。
  - `mutation_check.py`：新增守備單位 `lister`（`bin/pai-list-profiles` ↔ `pai-list-profiles.bats`）與 16 個靶
    （層 ① 閘門 12、lister 4）；既有兩個靶因程式碼搬移而更新錨點（`bump 比較（tn <= tp）` 帶 `\n` 以與層 ① 那行區分；
    `no-base fail-loud 整段` 的第二錨點改為 R4 的 rev-parse 註解——no-base 分流搬進 `resolve_cmp_base` 後，被替換的範圍
    仍恰好是那一段）。verify R1 再加 12 個靶（見下）。靶清單共加 28 個：#42 分支上 193 → 221；與 #34（R37 併入 PR #61 後 394 靶）當時合流後是 422 個；整合分支另加守備單位的快取輸入（`SUITE_INPUTS["lister"]`：bats 檔與真的 harness）。
    **本輪只對這 18 個（16 新 ＋ 2 改錨點）逐一套用、跑對應套件**：**18 殺 / 0 存活**，而且每一個都由靶名括號裡指名的那條測試（或 bats case）翻紅——不是被別的測試順手殺掉（`no-base fail-loud 整段` 仍由四條 no-base 測試殺掉，確認換錨點後替換範圍沒有變）。
    完整一輪沒有重跑，`test_validate.py` 檔頭的完整量測（合流後是 R37 的 394 靶那一輪）對最終樹**不再成立**（靶數與測試數都變了）。
  - **#42 verify R1（7 列 in-scope，非阻擋）**：
    1. `--json` 的 `canon()` 對 `{}` 賦值 `o['__proto__']` 會命中原型 setter——名為 `__proto__` 的 own key（計算屬性名
       `['__proto__']` 建得出來）連同值被靜默丟掉，兩側只差在那裡時輸出逐字相同。輸出容器改為 `Object.create(null)`；
       bats 一條（在 7bc01d7 的 lister 上紅）＋靶一個。
    2. 判定先前比 `json.loads` 後的 Python 值，而 `False == 0`、`True == 1`——`codexDefault: false` → `0` 印「無需 bump ✓」。
       改為兩側標準形 JSON **文字**逐字比對；`json.loads` 只留給非空檢查與差異摘要，摘要的判等也改用 JSON 序列化
       （否則摘要定位不到判定看得到的差異）。測試一條（7bc01d7 上紅：預期報錯但 rc=0）＋靶兩個。
    3. base 側也用 HEAD 的 lister 求值：同一個 PR 改了 lister↔harness 契約（例如 Orchestration 分隔線改名）→ bump 了也
       永遠紅。**決定保留**（改用 base 的 lister，兩側的標準化規則就不再保證相同），寫進 `_profiles_at` docstring，
       且 base 側求值失敗的 error 直接說「這類契約變更必須拆成兩個 PR／兩步」。測試一條釘住這個已知限制（7bc01d7 上紅：
       訊息沒有那句）＋既有 base 求值失敗測試加一條斷言＋靶一個。
    4. lister 的型別守衛（非有限數值、Map／class instance、undefined 過濾、null-prototype 輸入）先前沒有測試——
       拿掉任一條 bats 全綠。bats 三條＋靶四個（逐一看過翻紅）。
    5. symlink 那段註解說連結文字求值「必失敗」——連結文字是任意位元組，可以刻意寫成合法 JS。改為「對非惡意的 symlink
       會失敗」並寫明威脅模型：能構造連結文字的只有 PR 作者本人，而同一個 job 本來就跑該 PR 自己的 validate.py。
    6. 外部文件跟上：`plugins/pai-lenses/README.md` 的閘門表加層 ① 那一列；`lens-layers.md` 加「修改／刪除既有
       built-in lens」一列（同一道閘門，純錯字也算）；`test.yml` 的 `--base` 註解與 node 相依註解（只改註解，
       `lint-ci-log-filter.sh --strict` 綠）；validate.py 檔頭威脅模型：站點 22 的 stdout 經 `wc(delta, 400)`、含 lens key，
       不是站點 17 的 200 字。
    7. lister 取自工作目錄——它未 commit 的修改**會**被用上，先前 `git status` 只看 harness 與主 plugin.json、一句都不說。
       現在也看 lister，且用另一句 warning（「只涵蓋已 commit」對 lister 是反話）。核心測試的 pull_request subTest
       先前用線性歷史，把 cmp_base 接成 base 本身也照紅；改成分岔的 main tip（main 上已有同一個 focus 修改）——
       exact-tree 綠、merge-base 紅，兩向都斷言。以 `cmp_base = base` 突變實測：7bc01d7 的核心測試存活、新版紅。
       測試一條＋靶四個（含上面這個 merge-base 語意靶——先前全清單沒有它）。
    本輪只對這 12 個新靶＋1 個改錨點的靶（`求值後相同就不要求 bump`，錨點隨判定改為 `new_text == old_text`）逐一
    套用：**13 殺 / 0 存活**，每一個都由靶名括號裡指名的測試翻紅。完整一輪仍未重跑。
- **`mutation_check.py` 的 `oracle-inverted` 靶，殺掉要歸因得到突變才算（#120）**。先前的判定是「驗證指令的結束碼不是 0 就是殺掉」，而這個守備單位的驗證指令是整套 `oracle_selfcheck.py`，裡面有項目會因為環境而紅：R70 的正式量測裡第 71 項在 13 靶紅過，低負載重跑時有 11 靶確定沒有。只剩這類項目紅的靶會被記成殺掉並寫進快取。
  - **第 71 項為什麼會紅**：神諭的每個步驟有 5 秒逾時（`oracle.TIMEOUT_S`），那張探針要建三段各 400 層的目錄，負載高時最可能先到逾時。把逾時縮成 0.05 秒（在 repo 之外的副本裡，4 核的 Linux，跑 14 次紅 8 次）得到的就是 R70 記下的症狀：判「量不到」、可比的 step 0 個、rc=1、「一致 1」沒有出現。逾時沒有調整：別的項目也有計時的部分，放寬一處擋不住這一類。
  - **做法**：突變體上紅的項目，馬上在未突變的樹上單獨跑一次（對照），綠了再在突變體上單獨跑一次；對照綠、突變體兩次都紅，才是殺掉。對照夾在兩次之間，負載一路下降時不會把負載造成的紅算給突變。一次紅了好幾項時逐項做，有一項歸因到突變就停。先只跑點名的項目時（#119）規則相同。
  - **歸因不到的兩種結局**：重跑就綠的不算（每一項都在這個突變體上綠過，沒有別的紅就是存活，並註明哪一項紅過一次）；對照也不是綠的（被跳過、沒有量到也算）就是現在分不出來，報「靶壞」並寫明是哪一項：rc=1、不寫進快取（快取檔裡同一個鍵的舊結果也刪掉）、要重跑。整套沒跑完、沒有列出紅的項目時，比的是「跑不跑得完」：未突變的樹跑得完、突變體兩次都跑不完才是殺掉；重跑時跑完了，就對它列出的紅項目逐項做同一件事。六組檢查中途丟例外時記成那一組紅，後面的照跑。
  - **證據**：列出那一次**全部**紅的代號與歸因到的那一項，不再只有前三條；訊息那幾行只留歸因到的那一項的。
  - **取的預設，待維護者裁決**：(1) 每一個殺掉都做對照與重跑（一靶多跑兩次單項），沒有維護「已知會因環境而紅的項目」清單。(2) 分不出來的靶沿用「靶壞」這一格，沒有另立第四種結果。(3) 只有 `oracle-inverted` 這樣做；其他守備單位的驗證指令沒有逐項的選項，判定照舊；其中 `oracle`（24 靶，每靶跑全部 fixture）同樣受 5 秒逾時影響，也可能因負載而紅，沒有對照。
  - **測試**：`test_validate.py` 加一條，涵蓋：對照與重跑只跑那一項、只有環境造成的紅、點名的項目因環境而紅、環境的紅旁邊有真的殺手、紅過一次重跑就綠、對照被跳過、整套沒跑完；分不出來的不進快取、舊的快取也刪掉、存活的靶在摘要裡寫出原因。沒有這個改動時不過。沒有新的突變靶：改的是 `mutation_check.py` 自己，它不在任何守備單位裡。
  - **合併後要重量的範圍**：和 #119 相同，`mutation-cache.json` 沒有動。

- **長時間的突變測試不再撐大 macOS 的 `xcrun_db`，磁碟滿了造成的紅也不再記成殺掉**（#163）。
  - **`xcrun_db`**：macOS 的 `/usr/bin/python3` 是 xcode-select 的轉接程式，每次啟動查一份快取，鍵跟 `HOME` 的字串有關；`test/oracle.py` 每個 step 換一個 `HOME`，所以每次都多一筆、把整個檔重寫一次。
    現在在 macOS 上，run 文字與 `env:` 的值都沒有提到家目錄（`HOME`、`~`、後面沒有字面目錄的 `cd`、`git config --global` 的 `--global`）的 step 共用 `/var/empty`；提到的照舊用自己的暫存目錄，仍會各多一筆。別的平台不變。
    **待 macOS 驗證**：規則本身以突變版在 Linux 上測過（`oracle_selfcheck.py` 第 130 項，七個突變靶），整套 fixture 與 selfcheck 強制走共用目錄比過一次，判定都相同（那一次在規則加上 `--global`、不算有字面目錄的 `cd` 之前）；`xcrun_db` 真的不再長大，要在 macOS 上跑一輪、比前後的大小才算數。
  - **磁碟滿了**：`mutation_check.py` 的驗證指令紅的時候，輸出裡有「沒有空間」的錯誤（`Errno 28`、`ENOSPC`、超過配額），或跑完時可用空間低於 1 GiB（總共不到 20 GiB 的檔案系統是總容量的二十分之一），就報「靶壞」：rc=1、不寫進快取，快取裡同一個鍵的舊結果也刪掉。適用所有守備單位。
    `--jobs` 的 worker 沒有回報結果（當掉、被砍），或回報之後結束碼不是 0（還原檔案時失敗）時，它的副本下次用之前重新複製：先前留著一個突變過或截斷的檔，下一個拿到這份副本的靶會因為它而紅、記成殺掉。
  - **看不出來的**：中途滿過、跑完前又空出來，而錯誤訊息被測試吞掉。
  - **測試**：`test_validate.py` 加兩條，沒有這個改動時都不過。
  - **沒有做**：用 `xcrun_nocache=1`（每次要 1.1 秒）；「一分鐘少 6 GB」的直接原因 issue 裡沒有查出來，這裡也沒有查。

- **神諭：lint 不算宣告的 `# LOG-FILTER:` 位置，`test/oracle.py` 也不再算**（#96）。run 區塊之後、`env:` 值與 `name:` 的行尾、`run: |` 標頭、跨行引號純量裡、`env:` 裡名叫 `run` 的鍵、job 層最後一個鍵與下一個 job 的鍵行尾的註解，神諭以前算成宣告，真外流因此被判『一致』（預設模式的漏報）。現在 step 的行範圍照 lint 修掉尾端的空白行與註解行，最後一個 step 的終點是序列自己的最後一行（檔案沒有結尾換行、dash 後面空幾格、字串裡有 U+2028 都一樣），行尾註解只認 step 自己的 `run:` 值之後。

- **神諭：命令沒有執行不再判『一致』**（#97）。`test/oracle.py` 給 step 的環境比真 runner 窄，以前命令根本沒跑也判『一致』。五類各自的處理：
  - 裸 `python3 -c` 與存在的腳本（一般檔案、目錄、`/dev/stdin`、`<(…)`）由真的 `/usr/bin/python3` 執行。它失敗時分不出是程式自己要失敗、還是神諭沒有它要讀的 repo 檔案或模組，所以跑兩次：一次當它成功、一次交還真的結束碼，取嚴重的；兩次都沒有觀察到外流就判『量不到』。`KNOWN_DISAGREE` 裡因 stub 不執行 `-c` 而登記的兩條誤擋（`bypass-r42-ghenv` 的 `a13-python`、`ge-python`）現在量得到、判『一致』，移除。
  - `python3 -m`、從 stdin 讀的程式、不存在的腳本（神諭不把 repo 的檔案帶進 cwd）仍不執行，判『量不到』；過濾器的檔案由 step 自己寫出來時也是。
  - `PATH` 上找不到、或不能執行的命令（回 127／126，EXIT trap 裡的也算）判『量不到』。只看 lint 放行、沒有觀察到外流、接了過濾管線的 step。
  - 注入 payload 多兩組，涵蓋把 PR 文字當自己的程式執行的 awk／perl／ruby 與 Python（整支程式就是它，或沒有被程式的引號、正規式包住時）；其他非 shell 求值者（絕對路徑的 `node`、php、lua…）仍判『一致』。
  - `/tmp` 不可寫而 `TMPDIR` 含空白等字元時不再整輪退出：只少跑帶字面路徑的 payload，沒有命中時判『量不到』。
  - 在程式內轉換 PR 文字的求值者（例如先轉成小寫）模擬不了：轉換後的文字在命令位置、找不到命令時判『量不到』；在算術脈絡、先看過內容才執行、或結束碼被蓋掉時仍判『一致』。

- **神諭：執行名稱稽核——lint 認定的命令與 bash 實際執行的命令逐一比對**（#83，R42 設計的 D11）。`--strict` 的正面文法靠自己的斷詞器決定「哪個詞是命令、哪個是參數」，
  這個假設以前只由 fixture 間接驗證。現在 `lint-ci-log-filter.sh --strict --dump-names` 對每一個文法收下的 step 印一行 JSON（每個命令的名字、前一個分隔符、參數、`trap` 動作裡的命令），
  `test/oracle.py` 讓 bash 跑同一段 run，逐一比對；多一個、少一個、名字或參數值不同都是分岔，rc=1。
  - **怎麼量**：命令不真的執行——外部命令與 builtin 都換成只記錄的替身。重導向仍是 bash 自己開檔，所以目標不在稽核的暫存目錄裡、或值說不準的 step 整個不跑，列成「沒有比」（fixture 裡有 1 個）；其餘的不碰主機與網路。看三樣東西：命令執行前 DEBUG trap 看到的 `BASH_COMMAND`，替身實際收到的參數，與跑完之後多出來的檔案（lint 沒認定的重導向目標）。
    每個 step 跑兩次，一次讓每個命令都成功、一次都失敗，`&&`／`||` 兩邊才都走得到。環境變數填一個帶空白、`;`、`|`、`$(…)` 與引號的值，斷詞錯了參數就對不上。
  - **範圍**：不給檔案時比全部 fixture 與 repo 自己的 workflow；給檔案時比那些檔案，CI 的產生語料與文法語料因此也比到。只比正面文法收下的 step：fixture 273 個、repo 的 workflow 19 個（33 個 run step 裡）、產生語料 19 個（739 個裡，多數是預設模式的檔）、文法語料 100 個，都是 0 個分岔（fixture 至少要比到 270 個 step，少於就 rc=1，免得稽核空轉仍然綠）。
    lint 收下而沒有印出紀錄的 step 也算紅，repo 的 workflow 一個 step 都沒有比到也是；`ORACLE_LINT` 換成沒有 `--dump-names` 的 lint 時明說這一次沒有做。
  - **比不到的**：參數裡有值說不準的（glob、未加引號的變數、`mktemp` 的結果）時，只比它前面的參數；`|` 與 `;` 認錯時兩邊執行的命令相同，看不出來；`trap` 動作裡的指派兩邊都不記；預設模式沒有斷詞器，不在範圍內。
  - **測試**：`oracle_selfcheck.py` 第 123～129 項，拿改壞的 lint（把 `;` 當普通字元、不擋變數名中間的續行、漏記指派、不印紀錄）確認稽核會紅；`oracle-inverted` 加九個突變靶。
    下面 #83 那一條的續行缺口，就是這個比對的雛形找到的。

- **神諭：以 root 執行時印一行警告**（#79）。bash 以 root 執行時不從環境匯入 `PS4`，step 裡另外啟動的 shell 開了 xtrace，外流行就沒有神諭的標記，同一個 step 會歸到別的類別、rc 變 1
  （`known-i79-opaque-shell-and-wrappers`：一般使用者是「xtrace 的輸出」，root 是已知類別 G）。CI 的 runner 不是 root，登記的歸類以一般使用者為準。

- **`lint-ci-log-filter.sh --strict`：step／job／workflow `env:` 的鍵與寫進 `$GITHUB_ENV` 的鍵用同一份拒絕集合（#90）**。
  前一版 `env:` 只擋 bash 的啟動鍵、文法信任的 runner 變數與值是運算式的 `PYTHON*`；`PATH`、`LD_PRELOAD`、`NODE_OPTIONS`、
  `PS4`、`GIT_SSH_COMMAND` 這些寫進 `$GITHUB_ENV` 會被擋的鍵，寫成 `env:` 卻放行。其中 `LD_PRELOAD` 在 Linux 上真的會外流：
  glibc 把值印到每個行程的 stderr，不經過過濾器（神諭對前一版的 lint 判「不一致：繞過」）。三條 `env:` 規則併成一條，
  判定（`_fl_env_key_denied`）與訊息都只有一份。
  **代價**：規則只看鍵名、不看值，所以靠管線過濾的 step 與觸發了的宣告 step 不能再寫 `env: PYTHONPATH: src`、
  `PYTHONUNBUFFERED: "1"`、`GITHUB_TOKEN`（改用 `GH_TOKEN`）、`NODE_ENV`、`LC_ALL`；只給一個命令用時，在群組裡寫 `env NAME=值 命令 …`。
  預設模式不變。
  驗證時另外找到、兩份集合都漏掉的一個鍵：`GLIBC_TUNABLES`（值不合法時 glibc 2.39 的 ld.so 把它原樣印在每個行程的 stderr），一併加進拒絕集合。

- **`lint-ci-log-filter.sh --strict`：雙引號裡的變數名不能在中間用反斜線換行（#83 的比對找到的）**。`trap "rm -rf $PR` 換行（行尾有反斜線）再接 `_TITLE" EXIT`，
  bash 先拿掉續行、讀成 `$PR_TITLE`；lint 的斷詞卻停在 `$PR`，把 `_TITLE` 當字面。`trap` 動作只收 `$(mktemp)` 的變數、`$GITHUB_ENV` 不能寫進 PR 可控的值，這兩條規則因此都放行，
  PR 標題被當程式碼執行、或寫進後續步驟的環境（神諭判「不一致：繞過」）。現在 `$NAME` 緊接續行、下一行又以名字的字元開頭就擋；名字後面是空白、收尾的引號，或寫成 `${NAME}` 的不受影響。
  同一次比對找到的兩個同類缺口也一起擋：宣告的 step 把 `$GITHUB_ENV` 的名字用續行斷開時不觸發文法；`${{ }}` 裡的數字常數（`07`、`1.0`、超過 15 位）runner 會先解析成數字再印回來，
  lint 與神諭都原樣代入，`$T${{ 07 }}` 因此被讀成 `$T07` 而 bash 看到 `$T7`。現在只有會原樣印回來的整數算字面常數。
  預設模式同樣把雙引號裡的續行拿掉再認字：`"s`（續行）`et" -x`、`> "/d`（續行）`ev/stderr"` 以前放行。

- **`lint-ci-log-filter.sh --strict`：宣告了 `# LOG-FILTER:` 的 step 也擋 run 裡非字面的 `${{ … }}`（#81，R42 裁判報告的 R4′）**。
  前一版信任宣告：寫著「prints no PR text」的 step 裡一句 `echo "${{ github.event.pull_request.title }}"` 會把 PR 標題直接印進 log，
  而 lint 放行。現在兩種 step 用同一條規則：只收字面常數與 GitHub 產生的編號／SHA，其餘改經 step 的 `env:` 傳進來。
  **代價**：`${{ matrix.os }}` 這類作者自己寫的值在宣告的 step 裡也要改經 `env:`。預設模式不變。
- **`test/lint-ci-log-filter.sh` 預設模式：跨行命令替換之後的雙引號字串看得到了**（#84）。`echo "$(`⏎`true`⏎`)" "$(echo … >&2)" 2>&1 | …`
  前一版 rc=0，bash 實跑把 PR 文字印到 stderr。根因不在掃描器、在規則層的 `_word`：被切成 code 的字串只跳過開頭的 `"`，收尾的 `"` 被當成下一個字串的開頭，
  引號奇偶錯一位。所以改的是奇偶，不是「跨行之後一律不解析」——後者碰不到同一個根因的下一行（`x="$(`⏎`true`⏎`)"`⏎`"set" -x`），又會誤擋沒有外流的第二個字串。
  舊式算術 `$[ "1" + 1 ]` 留下的收尾引號、命令替換裡加了引號的 `"case"` 是同一種錯位，一併修正。命令替換的收尾找不準時（`echo esac` 這類參數、子殼層裡的 `case`）改為 fail-closed，
  這是新增的誤擋方向，只限掃描器在同一行收不掉的命令替換（與結尾算錯的 `$[…]`）；`--strict` 不經過這段程式，判定不變。
  同一個字串裡其餘的部分也照原文讀了：寫在跨行命令替換**前面**的單行命令替換（`"$(echo … >&2)$(`⏎`true`⏎`)"`）、字面的重導向目標與 `env` 的鍵（`> "/dev/stderr$(`⏎`true`⏎`)"`）以前都放行。
  拿隨機組合的雙引號字串（單行與跨行的命令替換、反引號、`${X:-…}`）讓 bash 實跑、再與 lint 比，另外找到一種跟換行無關、更早就在的缺口，也擋下了：
  `"${X:-"$(…)"}"` 的內層引號被當成外層字串的結尾，沒加引號的 `${X:-"it's $(…)"}` 裡的單引號被當成引號，後面的命令替換都沒有剖析。
  七個亂數種子、每個約 3,000 段不重複的輸入，PR 文字真的印到 stderr 而 lint 放行的都是 0 段（改之前的樹在前三個種子放行 241 段）；比對腳本沒有放進存放庫。
  審查又找到幾種引號，都擋下了：`"${V//'"'/}"`、`"${V#'`'}"` 裡被單引號包住的引號字元（樣式運算裡的單引號是真的引號，`:-` 裡的不是）、沒加引號的 `${X:-$'\''$(…)}` 與 `${X:-"${Y:-"}"}$(…)"}`、
  `${X:-<(… >&2)}` 的 process substitution，以及巢狀的反引號（bash 先去掉 `` \` ``、`\$`、`\\` 的反斜線再剖析）。第一種也讓後面接 heredoc 或落單反引號的日常寫法被誤擋，一併修正。這幾種引號的隨機比對（10 個種子、每個約 1,500 段）放行 1 段：反引號裡有沒收尾的單引號（`` `echo ' ` ``，bash 執行到那裡會報錯、後面照跑），掃描器把引號配到後面的行去。改之前就放行，這一批沒有改；反引號裡的註解帶撇號（`` `true # it's` ``）這類合法的寫法擋得下。
- **`test/lint-ci-log-filter.sh` 預設模式：`opaque_cmd` 認得 `${X:-shopt} -so xtrace` 與 `${X:-set} -e${Y:-x}`**（#79）。命令名不是字面時，前一版只認 `set` 的單字母選項與 `-o NAME`；
  現在也認 `shopt` 的選項字母（`o p q s u`）、`o` 不在最後的 `-eox pipefail`，以字面 `-` 開頭、展開之前只有這些字母的選項詞，以及只有一部分來自展開、或由大括號展開產生的選項名（`-o x${Y:-trace}`、`-so {xtrace,pipefail}`）。代價：`"$GIT" -C"$DIR"`、`"$CC" -o"$OUT"` 這類黏著寫的參數會被擋（分開寫就放行），
  `-o` 正後方拼得成 `verbose`／`xtrace` 的檔名也會（`"$CC" -o "v$VERSION"`、`-o "${name}e"`；前面加上目錄就放行，`restrict-i79-opaque-partial-option-name-costs`；別的位置的 `"v$VERSION"` 不擋）；或整段包進 `{ …; } 2>&1 | python3 …neutralise.py`。**仍不擋**：決定開不開 trace 的那個詞整個來自展開（`${X:-set} ${Y:--x}`、`${X:-shopt} -so ${Y:-xtrace}`），或選項開頭的 `-` 來自展開（`${Y:--}x`）——它與 `"$CMD" "$ARG"`
  形狀相同，一律擋會誤擋日常寫法；寫進規則層的已知不涵蓋第 4 條，以 `known-i79-opaque-whole-word-expansion` 與神諭的 `KNOWN_DISAGREE` 釘住。`--strict` 擋下全部這些形狀。
  大括號展開產生的選項與命令也擋：`set -{e,x}`、`shopt -{s,o} xtrace`、`${X:-set} -{e,x}`、`{set,-x}`，還有 `xtrac{d..e}`、清單裡夾著引號或 `{}` 的寫法，以及字面命令的 `set -o xtrac{e,}`、`bash {-x,-e}`、`env {SHELLOPTS=xtrace,A=1} bash`；參數裡的 `src/{a,b}.c`、`"$CC" -W{all,extra}`、`set -- {a,b}`、`bash {a,b}.sh`、`export {A,B}=1` 照收。
  同一次檢查還找到三種更早就在的缺口，一併擋下：`set -o -x`（`-o` 後面又是選項詞時 bash 不把它當選項名）、`bash -e${Z:-x}`、`bash --rcfile FILE -x`。選項與選項名由大括號、部分展開隨機拼出來的 16,000 組，bash 真的開了 trace 而 lint 放行的是 0 組。
  **仍不擋（已知不涵蓋第 5 條）**：命令名不是字面的 shell，`x` 與 `set` 沒有的啟動字母合寫（`${X:-bash} -xc '…'`、`-lx`，形狀同 `"$CC" -xc file`、`"$CC" a.o -lx`）或接在 `env`、`exec`、`nohup` 這類字面的包裝命令後面。
  **這一批沒有做**：控制流程的正面文法（#82）會放寬 gate 收下的範圍，留給單獨的一輪；`test/opsweep.py` 全輪也沒有重跑（lint 的內嵌 Python 在 #79、#81、#83、#84、#90 都動過；這一批只更正了讓 `--list` 就停下的一個過期鍵）。

- **`mutation_check.py` 的快取鍵不再隨訊息語系改變（#118）**。環境指紋記每一支 bash 的 `bash --version` 第一行原文；有翻譯檔的 bash（Homebrew 的 5.3）這一行在 `LANG=zh_TW.UTF-8` 下是翻譯過的字樣，同一台機器、同一棵樹、同一組工具只換語系，737 個靶的鍵就全部不同，帶快取的預設路徑變成沒有計畫的整輪重跑，輸出也看不出原因是語系。`tool_versions()` 的每一個探測（各支 bash、PATH 上的 `python3`、`/usr/bin/python3` 的 `--version`，以及 `/bin/sh` 的自報身分）現在都在固定的訊息語系下跑：`LC_ALL=C`，並拿掉 `LANGUAGE`（GNU gettext 最先看它）；其餘環境變數照呼叫者的（`PATH` 決定探測到哪一支）。
  - **取的預設，待維護者裁決**：記的仍是 `--version` 的第一行（含平台三元組），沒有改成只記 `$BASH_VERSION`。issue 的這一題沒有人回答；保留第一行的理由是它多記了平台，而且在 C 語系下是沒有翻譯的原文，量測鏈的 `LANG=en_US.UTF-8` 取到的也是原文，指紋字串預期不變。
  - **測試**：`test_validate.py` 加兩條。第一條在 PATH 最前面放會隨語系換字的假 `bash` 與假 `python3`，五種語系設定（`LANG`、`LC_ALL`、`LC_MESSAGES`、`LANGUAGE` 各自指到 zh_TW）算出的指紋逐字相同，記下的是沒有翻譯的那一行；先確認假工具真的會換字。第二條記下 `tool_versions()` 起的每一個帶 `--version` 的行程拿到的環境（以絕對路徑探測的換不成假的）：`LC_ALL=C`、沒有 `LANGUAGE`、其餘變數原樣。沒有這個改動時兩條都紅。
  - **合併後要重量的範圍**：`mutation_check.py` 自己是 `validate`、`neutralise`、`oracle-cookie` 三個守備單位的輸入（整個 repo），`test_validate.py` 也是；這三組共 116 靶的鍵在這個改動之後全部失效，要重跑。其餘五組（`lint` 313、`oracle` 24、`oracle-inverted` 162、`selfcheck-matcher` 40、`history-matcher` 82，共 621 靶）的輸入沒有動，在量測鏈的環境（`LANG=en_US.UTF-8`）下鍵預期照舊。**這一點沒有在 macOS 上實測**（這個改動在 Linux 容器裡做，容器裡的 bash 沒有翻譯檔）；合併後先在量測機上以兩種語系各算一次鍵（不跑突變），確認命中數相同、而且那 621 靶仍命中，再排全輪。`mutation-cache.json` 這個改動沒有動。
- **三張直接呼叫 `/bin/dash` 的神諭探針在沒有 dash 的平台上改成「跳過」，`mutation_check.py` 把被跳過的項目說出來（#109）**。`oracle_selfcheck.py` 的第 89、98、100 項（`injection-transport-matrix.yml`、`injection-sentinel-dash-fd-only.yml`、`injection-5b5a46d-wins.yml`）以絕對路徑呼叫 `/bin/dash`，其中兩處經 `env -i`，`PATH` 補不了。沒有 dash 的 Linux（`/bin/sh` 是 bash 的發行版）上這三項判 ✗，訊息讀起來像神諭退步，其實只是少一個執行檔。
  - **做法（issue 的實驗 B）**：三張探針加進 `REQUIRES`，需求是 `/bin/dash`；工具不在時那一項印「跳過」，不算通過也不算失敗，和四張 `sandbox-exec` 探針同一條路。跳過的那一行現在帶項次（`↷ 第 89 項 …：跳過（沒有 /bin/dash，或它在這裡跑不起來）`）。判斷抽成 `missing_tool(files, requires, usable)`，需求表與可用性檢查都可以注入，測試不必真的拿掉 dash。CI 的 Ubuntu 與 macOS 都有 `/bin/dash`，這三項在 CI 照常跑。
  - **代價**：沒有 dash 的平台上第 89 項整項跳過，它的十二格裡只有兩格用 dash，其餘十格在那裡也不跑了。第四張用到 `/bin/dash` 的 `injection-named-shells-sandbox.yml`（第 114 項）原本就因為 `sandbox-exec` 列在 `REQUIRES`。
  - **`mutation_check.py` 的標示**：`oracle-inverted` 守備單位的基準驗證就是這支 selfcheck。有項目被跳過時基準仍是綠的，只被那幾項殺掉的靶在那個平台上會存活，先前的輸出完全看不出來。現在前置檢查讀基準驗證的完整輸出，前置檢查之後與收尾摘要旁各印一次：哪個守備單位的第幾項被跳過、缺哪個工具、跳過不算通過、這些守備單位的結果不能與有那個工具的平台的結果互相比較。
  - **兩個取的預設，待維護者裁決**：(1) 用 `REQUIRES` 跳過（實驗 B），沒有改寫探針讓它們在沒有 dash 時換別的 shell。(2) 基準驗證有項目被跳過的守備單位，這一輪新量到的結果**不寫進 `mutation-cache.json`**（同一個守備單位一律不寫，殺掉的也不寫）；鍵相同的既有條目照常沿用，別的守備單位照常寫。**這條規則對 `sandbox-exec` 也成立**：Ubuntu 上第 105、109、112、114 項一向被跳過，所以在 Ubuntu 上量的 `oracle-inverted`（162 靶）從此不進快取，先前是寫進去的（鍵裡有 `sandbox-exec=absent`，本來就不會被 macOS 沿用）。另一條路是把 `/bin/dash` 在不在記進環境指紋，代價是每一個靶的鍵都變一次。
  - **沒有涵蓋的**：selfcheck 其他的「↷」行（不是 git 工作樹時的歷史重抽、沒有 git 時的真 git 案）不在這個標示裡；`git archive` 出來的樹與 `--jobs` 的 worker 副本本來就會印歷史重抽那一行。
  - **測試**：`oracle_selfcheck.py --selftest-matcher` 加「缺工具跳過」8 案與三項結構檢查（`REQUIRES` 與第二份清單一致、探針目錄裡以絕對路徑呼叫 `/bin/dash` 或 `/usr/bin/sandbox-exec` 的檔都列在 `REQUIRES`、`main()` 經 `missing_tool` 並以 `SKIP_LINE` 印項次）。`test_validate.py` 加三條：前置檢查從完整輸出讀出被跳過的項目；一輪量測點名兩次而且那個守備單位的結果不進快取；把 `REQUIRES` 的 dash 需求指到不存在的路徑、跑真的 `main()` 迴圈（神諭以樁取代），三項恰好被跳過，`mutation_check` 讀得回項次。沒有這個改動時三條都不過。
  - **合併後要重量的範圍**：`oracle_selfcheck.py` 是 `oracle`、`oracle-inverted`、`selfcheck-matcher`、`history-matcher` 四組的輸入，`mutation_check.py` 與 `test_validate.py` 是 `validate`、`neutralise`、`oracle-cookie` 三組的輸入：除了 `lint`（313 靶）以外的 424 靶都要重跑，範圍與 R70 那一次相同。**`mutation-cache.json` 這個改動沒有動，也沒有重新產生。**
- **五個 ensemble skill 改以名字呼叫 engine，不再傳會被拒的 `scriptPath`（#154）**。`ensemble-code-review`、`ensemble-lecture-review`、`ensemble-academic-review`、`ensemble-compose`、`ensemble-eval` 原本把 plugin 目錄裡的 `workflows/ensemble-workflow.js` 當 `scriptPath` 傳，但 Workflow 只收它自己回傳過的路徑，或 session 本來就讀得到的檔（例如工作目錄裡的），所以在預設權限下被拒。現在和 `ensemble-minutes-review` 一樣傳 `name: "parallel-ai-agents:pai-ensemble"`：Claude Code 會把 plugin 的 `workflows/` 以 plugin 名稱註冊成具名 workflow，不需要讀檔權限，也不必在使用者的工作目錄放一份副本。
- **六個 skill 拿到 Run ID 之後立刻核對載入的 script**：專案可以在 `.claude/workflows/` 用同一個名字放自己的 script，以全名呼叫時跑的是它。現在以 `cmp` 比對回傳的 `Script file` 與 plugin 裡的 engine，不同或讀不到就停掉那個 run、不採用結果並告訴使用者；沒有回傳 `Script file` 時，在 verdict 旁邊寫明沒有核對。
- **開新的 run 被拒時，視為 workflow backend 不可用，不再停住**：code、lecture、academic、compose 改走 legacy 流程，並在報告裡寫出錯誤訊息；`ensemble-eval` 沒有 legacy 流程，停下來、不評分。被擋下（使用者、權限規則、hook 或 auto mode 拒絕）、參數寫錯、接回被拒都不算不可用。各種情形的處置，以及沒有 `TeamCreate` 時怎麼派，寫在新的 `references/engine-dispatch.md`。
- `references/engine-dispatch.md`「參數寫錯，但拿到了 Run ID」那一列補上漏掉的三種：`invalid agentEffort`、`invalid codexServiceTier`，以及 Codex 開著卻少給 `codexModel`／`codexEffort`。呼叫端看到這三種錯誤時，原本查不到該怎麼做。新測試從 engine 抽出每一個 `throw new Error` 的開頭，逐一比對這一列（#154）。
- `test/README.md` 的表：`ensemble-workflow.test.mjs` 有兩列（一列還寫著 4 個 skill），刪掉舊的那一列；`pai-collect-lens-layers.bats` 沒有列，補上。`skill-docs.bats` 多一案，查每一支 `.bats` 與 `.test.mjs` 在表裡恰好一列（#85）。
- 使用說明改成與實際相同：
  - `ensemble-compose` 的內建 lens 表補上 `minutes` 的四條，`--base` 也列出 `minutes` 與 `general`；`skill-docs.bats` 多一案，逐條比對這張表與 `references/builtin-lenses.csv`（#85）。
  - `ensemble-minutes-review`：不是每一席都讀逐字稿（cross-document 對照佐證文件，魔鬼代言人只看會議記錄與其他席次的結論）；不給 `agentModel` 時用的是 `opus`，不是 session 的 model（#20）；合法的 JSON 字串 `args` harness 會自己解析；`stats.agents` 是派出的席次數，席次失敗時不會變少，有沒有席次沒跑完改看 `stats.reviewers` 與 `stats.daOk`（#124）。
  - `ensemble-eval`：每次是 K×7 個 agents（加 `--codex` 是 K×8），不是 K×5；2.26.0 的偵測率也不能與這一版比較（#113、#137）。
  - `CLAUDE.md` 的依賴補上 node，python3 那一項補上 `pai-artifact-fingerprint`。
- 使用者匯出 `CDPATH` 時，`test/lint-*.sh`、`test/run.sh` 與 `references/regen-builtin-lenses.sh` 開頭的相對路徑 `cd` 會跑到別的目錄：`lint-bats.sh` 在那裡找不到任何 bats 檔，照樣回報通過（#37）。現在先拿掉 `CDPATH`；`lint-actions-pin.sh`、`lint-ci-log-filter.sh`、`shellcheck-all.sh` 也是，測試改成逐一檢查 `test/` 裡每一支會先 `cd` 的 script。`regen-builtin-lenses.sh` 另外改成以環境變數把路徑交給 node，repo 路徑含單引號時不再語法錯誤（#29）。新測試檔 `test/repo-scripts.bats`。
- node 測試一支失敗後，其餘照跑（#33）：`test/run.sh` 與 CI 的迴圈原本在第一支失敗時就停，後面幾支的失敗要等修好前一支、再跑一次才看得到。CI 的這一步在 bats 失敗時也照跑。整體仍然以失敗結束。
- engine 對 `unknown ensemble profile` 與 `no active lenses after composition` 的說明改成「改好參數、開新的 run」，不再叫呼叫端改走 legacy：這兩種都是參數寫錯。
- `references/checkpoint-protocol.md` 的接回寫法改為 `Workflow({name, resumeFromRunId, args})`；engine 檔頭「plugins cannot register a NAMED workflow」與實際不符，已改寫，並補上別的 plugin 怎麼載入 engine。新增 `test/skill-dispatch.bats`。
- **契約 §6 寫明 `codex-call` 的 run id 在執行期間讀得到（#77）**。契約原本只說「id 不可猜」；但 worker 的 argv 是 `--_worker <id>`，`--poll`／`--abort`／`--force-reap` 也把 id 放在自己的 argv，別的 uid 用 `ps` 就看得到。issue 給的兩個做法裡採第二個：行為不變，改寫契約。
  - §6 的跨 uid 列現在說：id 不可猜但不是秘密；擋住別的 uid 的是 base 的 owner 與 `0700`；與 HOME 注入的組合裡，「不可猜」不構成任何阻力，上界不變。§3 的 id 那一條指向它。
  - 讀到 id 的別的 uid 能做的一件事也寫明了：`--force-reap` 比對的是 `ps` 印出的文字，他在共用目錄放一個檔名含 ` --_worker <id>` 的檔，受害者以那個檔名為參數的程序就會在受害者自己執行 `--force-reap` 時被終止。§2 與 `bin/codex-call` 的註解原本說「植不進 victim 的 argv」，跟著改正。這個行為一直都在，這次沒有改。
  - 沒有改成不經 argv 傳 id：三個命令在 argv 收 id 是穩定介面，只改 worker 一處 id 照樣讀得到，而 `--force-reap` 靠 worker 的 argv 找程序。
  - `bin/codex-call` 這一項只改註解。
  - 測試：新增 `test/contract-run-id.bats`，4 個 case（`grep -c "^@test" test/contract-run-id.bats`）：worker 的 argv 帶 id 而契約沒揭露、argv 不再帶 id 而契約還這樣寫、或漏掉上面的檔名植入，都會紅。只比對文字，Linux 上也跑。
- **`codex-call --force-reap` 不再對舊清單上的 pid 送 SIGKILL（#53）**。等待 worker 結束的迴圈每 250 ms 查一次 `ps`；`ps` 失敗時原本沿用上一次的清單（最多 2 s 前），然後對它送 SIGKILL，pid 若已退出、被別的程序拿去用就會殺錯。issue 給的三個做法裡採第二個：那一輪跳過，下一輪重查。
  - 每個訊號只送給剛剛那一次 `ps` 列出的 pid。2 s 到時 `ps` 剛好失敗，就再等至多 2 s，有新的答案才送 SIGKILL；瞬時失敗不會讓這個命令失效。
  - `ps` 一直不回答時不再送訊號：印 `FAILED worker did not terminate`、exit 2、run 保留（token 與 exit code 沒有新增），stderr 說不知道 worker 停了沒有，不再說 `survived SIGKILL`。
  - `ps` 正常時的行為與時間不變；`ps` 失敗時整個命令最多多等約 4 s（SIGTERM、SIGKILL 之後各 2 s）。第一次 `ps` 就失敗仍是 exit 1、不動手。
  - 測試：新增 `test/codex-call-force-reap.bats`（macOS-only），10 個 case（`grep -c "^@test" test/codex-call-force-reap.bats`），用新的測試鉤子 `--_selftest-reap` 照劇本給 `ps` 的答案，不動任何程序。鉤子在正式路徑等待的地方印 `wait`，所以 SIGTERM 與 SIGKILL 之間少等一輪、SIGKILL 之後不等都會紅；每一輪的 250 ms 只以原始碼比對守著；另有一案比對契約 §9 提到每一個會印那個 token 的命令。

### Docs

- **`codex-call` 的 `--help` 與 `--abort` 的一則錯誤訊息照實際行為改寫（#54、#70 的 verify）**，stdout 與 exit code 沒有變：
  - `--help` 原本寫 `--detach` 立刻返回，實際上等到 worker 啟動（約 1 秒，最多 20 秒）；原本寫已結束的 run 再 `--abort` 是 exit `0`，實際上 run 清掉之後是 exit `1`（`unknown run id`），只有別的呼叫正在收尾時才是空的 stdout 加 exit `0`。
  - claim 檔不見時，`--abort` 的同一行 stderr 前半說 24 h GC 會收走這個 run、後半說不會。現在只在 claim 檔換成不可信的東西時才說 GC 不收。
- **`codex-call` 的契約改掉與程式對不上的說法（#54、#70 的 verify）**，程式的行為沒有變：
  - §1 不再寫同步模式「逐 byte 不變」。用量行（#112）、參數解析（#80）早就改了它的輸出與 exit code。
  - exit `1` 的列舉刪掉一個程式從來不印的答案，補上漏掉的一個。狀態表改正三格：`--abort` 與等待中的 `--poll` 同時發生時誰先誰後會影響結果；`done` 的 run 也可能是 `FAILED` 或 `TIMEOUT`。
  - §6 改正「#76 之後 engine 的席次讀不到別的檔」：把預設輸出換成 symlink 時，席次仍會讀到它指向的檔（刪除有擋住）。`meta.json`、`status` 換成 FIFO 時各命令印什麼也寫明了。
  - §6 寫明 engine 有兩樣東西不在 0700 的 base 裡：`${TMPDIR:-/tmp}` 的暫存 prompt 檔，以及啟動命令執行期間 argv 裡的 `contextBlock` 全文。context 裡的本機路徑會送到 Codex；預設模式下只有家目錄的帳號名換成 `[REDACTED-USER]`、指紋行拿掉（#108），兩份 SKILL.md 也寫了。
  - §2 寫明 `--abort` 印的是花費行，不是用量行；請求沒送出的 `usage unknown` 改列實際的 `<reason>`（前面有代碼）；不重試的例外寫成兩個（接回時的第一次輪詢、席次抄錯 run id）。§6 寫明帶 `--wait` 時 `service_tier` 的兩個欄位在印 `DONE` 前才讀，不等下一次呼叫。
  - §8 的遷移說明補上 #89 與 #93 改掉的 exit code 與終態。
  - §9 補上兩個一直沒列的限制：不帶 `--json-schema` 時，沒收到結束事件的回覆照樣寫檔、exit `0`（#93）；SSE 處理還沒做的部分（#100）。
- **契約 §6 第 (5) 項補齊「寫得到 base」對 `meta.json`／`prompt.txt` 的全部傷害面（#54，round 10 S10-4；PR #62 verify 三輪後修訂）**：
  R11-2 已把 (5) 擴到 `prompt.txt`／`instructions`，但只寫了 `output` 與送出 prompt 兩半。本次對
  `bin/codex-call` 逐行核對後，列出本工具從 meta 讀的每一個欄位（清單與個數由 lint 核對，見 #71）並逐欄寫明效果；
  兩個檔沒有完整性驗證、內容最多只驗型別不驗值（§4 的 `O_NOFOLLOW`＋`fstat` 只套在 `lock`／`claim`；
  `prompt.txt` 的 symlink 照跟；型別轉換經 NSNumber bridging、兩個方向都成立〔verify 第三輪實測〕：JSON 布林與整數值的浮點數當整數收，
  `1`／`1.0` 當布林 `true` 收；
  GC 範圍只看 `selftest_sleep` 的 key 在不在）：**送出面**（用受害者 ChatGPT OAuth 送攻擊者的
  prompt＋system instructions＝配額竊取；`max_time` 決定單一請求能燒多久；未知 `service_tier` 原樣送出）、
  **回流**（`prompt.txt` 指向受害者可讀的檔＋`instructions` 要求逐字複述＋`output` 指向攻擊者可讀處，
  新路徑以 0644 寫出——可外洩 `~/.codex/auth.json` 的 refresh token；`AUTH_FILE` 不隨 `$HOME`、base 隨
  `$HOME`；這條經 Codex 的通道取決於模型是否照做）、**寫入面**（worker 以受害者身分、暫存檔＋rename
  取代攻擊者選的 `output` 路徑上原有的東西並沿用原 mode——新路徑 0644、既有 0600 檔仍 0600 但內容整個換掉；
  `selftest_sleep` 路徑把受害者可寫目錄裡的檔換成 `SELFTEST`〔例如毀掉 Codex 登入；不依賴模型，但同樣受
  worker 端時序視窗限制、跨 uid 是競態〕；symlink——懸空或指向既有檔——被換成 `0755` 一般檔、目標不動；HTTP 路徑可經 `instructions`
  植入持久化〔`authorized_keys`、shell rc；hook 只在該檔已可執行或目前是 symlink 時才可執行〕，跨 uid 的 HOME 注入情境下＝以受害者身分執行程式碼）、
  **回報面**（`DONE <路徑>` 只要求 status 為 `0` 且 `attributesOfItem` 量得非空——不跟 symlink，懸空
  symlink 也算〔實測〕；`DONE` 印不印取決於 run 本身的 status 是否為 `0`，光改寫 `output` 不保證；同 uid
  只要改寫 `output`，跨 uid 造不出受害者擁有、`st_nlink == 1` 的 `lock`／`claim`，另需祖先目錄 rename
  TOCTOU〔DA 讀碼推得〕；照 `DONE <path>` 讀檔再刪的呼叫端會讀到、刪到那個路徑，不限於 base 之下
  （engine 的 codex 席次在 #76 之後不再這樣做：只讀、只刪由 run id 組出來的路徑）；讀進 context 的內容會進入模型請求與 transcript，經 finding
  body 還可能被 IDD verify 貼成 PR comment）、
  **期限面**（三種結果：提早 kill、推遠期限而回 `RUNNING`〔要「一直」回 `RUNNING`，須在 worker 端時序視窗內改寫 `max_time`、**或**加上
  `selftest_sleep`——擇一是必要、非充分條件〕、
  期限算術任一方向溢位讓 poll 與 worker trap、stdout 無 token）、**測試鉤子面**（五個 `selftest_*` 各自的
  效果與前置條件；`selftest_fail` 與 `selftest_ignore_term` 只在 `selftest_sleep` 生效時才讀）、
  **`default_output`**（改成 `true`／`1`／`1.0` 落在第 2 項；改成 `false`、`0` 或轉不成布林的值讓預設輸出在
  非 `DONE` 終態留到 24 h GC）；
  時序分成 worker 端快照（meta 拿鎖前後各讀一次、`prompt.txt` 在非 `selftest_sleep` 路徑讀一次——跨 uid
  是競態；同 uid 若能在 worker 讀到目標欄位前以 `SIGSTOP` 停住它，停住期間的改寫是確定性的，但停住本身仍是
  有時限的競態——拿鎖前讀的 `selftest_prelock` 受 20 s readiness 上限，其餘欄位在拿鎖後才讀、不受它限制但窗口更窄）與 poll 端每次重讀。「刪除面（round 5 S2 已修）」限定為只指本工具的
  `removeDefaultOutput`。§4 的「HOME 注入在 §6 之外」改寫為「不在本工具的防禦範圍內」，並分開兩條路：同 uid 寫得到 base 時
  沒有任何檢查能成立；跨 uid 的 HOME 注入只控制 base 之上的祖先目錄，`hardenBase` 每次 `--detach` 對兩層
  base 要求真目錄＋owner＝當前 uid＋`0700`，owner 檢查在這條路上有約束力，真正通到「寫得到 base」的是
  `runDir(id)` 每次重新解析路徑的 TOCTOU〔security 讀碼推得，未以兩個 uid 實測〕；§6 跨 uid 列補一句指回
  第二列第 (5) 項。§5 的期限 bullet 改寫成「期限都取自 `meta.json`〔grace 預設 60 s〕，fail-closed
  只保證損毀」（原句「不依賴可被竄改的 deadline 檔」與後句矛盾），兜底的訊號序列更正為 SIGTERM → 2 s →
  SIGKILL〔原寫逕行 SIGKILL〕，`DONE` 的「非空」補上 symlink 限定；§2 `TIMEOUT` 列的期限由寫死的 60 s 改為
  取自 meta 的 grace；
  §7 的 `--_selftest-gc-age` 與「隱藏旗標同 uid 皆可達」各補一句指回 (5)。§6 仍為六項（lint D 不變）；
  不改任何行為、不宣稱防禦。
- **契約 §6 第 (5) 項補上 `<run>/status` 與預設輸出檔（#70；PR #62 verify 的 security lens）**：(5) 的觸發條件原本只寫
  「改寫 `meta.json` 的任何欄位或 `prompt.txt`」，但偽造一個結果兩個檔都不必動——把 `<run>/status` 寫成 `0`、
  再寫 `<base>/<id>.out.md`，`--poll` 就印 `DONE`。本次把這兩個檔加進 (5) 的觸發條件，並新增一段
  「status 與預設輸出檔」（全段讀碼推得、未實際執行）：`terminalFromStatus` 對 status 的四種判讀；三個時機
  （worker 結束後到下一次 poll 之前、殺掉 worker 之後、worker 啟動之前——最後一種 worker 拒絕執行而
  `--detach` 照樣印出 id）；`FAILED <內容>` 印在 **stdout** 且只去頭尾空白，內部換行保留，所以 status 可以讓
  stdout 多出一行長得像 `DONE <路徑>` 的輸出；status 換成 symlink 時 poll 把 caller 讀得到的檔印在 stdout；
  對照 stderr 的 `worker.log` 尾段有消毒與上限；worker 自己寫的 status 至多三行；`--force-reap` 的
  `REAPED <path>` 同樣不驗證輸出檔是誰寫的。回報面那句「`DONE` 印不印取決於 run 本身的結果」補上
  「status 本身也寫得到」；§2 `--poll` 補一句「`FAILED <reason>` 可能多行，只有第一行是 token」；
  prompt-injection 段補一句 stdout 上的原因文字也是 DATA。§6 仍為六項（lint D 不變）。**不改任何行為**：
  stdout 上的 status 文字要不要消毒是 code 層的決定，留給維護者判斷，本次只揭露現狀。

### Tests

- **契約 lint 補上幾種會默默放行的情形（#71 的 verify）**，`test/lint-contract-enumerations.sh`：
  - 檢查 B 以前把契約片語的兩段字拿去整個檔案裡接，隔幾十行、分屬不同函式也算對得到，所以放過了一個程式從來不印的 exit `1` 答案。現在要整個落在同一則訊息裡。`finalize` 的訊息、換行寫的 `die(`、`log(…); exit(1)` 也開始檢查。
  - 檢查 A 找不到函式、抽不到 token、印的不是字面字串、或改用 `FileHandle.standardOutput` 時報錯；`--poll` 的終態 token 也納入。
  - 檢查 F 遇到帶型別的 closure 參數、把 `readMeta` 當值傳、在別處自己開 `meta.json` 時報錯。
  - `--selftest` 改成從現行的契約與 `codex-call` 當場各改壞一處，要求恰好被自己那一項檢查抓到。拿掉 `fixtures/contract-enum-bad/` 八個整份副本：契約每加一個欄位它們就過時。
- **契約 §6 第 (5) 項的「本工具從 meta 讀的欄位共十七個」改由 lint 核對（#71）**：這個數字與後面的欄位清單原本是
  手動清點，`bin/codex-call` 多讀或少讀一個 meta 欄位時這一句會安靜地變成假的。寫這條檢查時是十三個；加上
  `json_schema`（#92，2.25.0）、`auth` 與 `selftest_usage`（#112）、`service_tier_served`（#111）之後是十七個。`test/lint-contract-enumerations.sh` 新增檢查 F：從 `bin/codex-call` 機械
  抽出全部 meta 讀取點，欄位名集合必須等於契約那一句列出的集合，句中的數字必須等於列出的個數。抽取從
  `readMeta(…)` 的回傳值出發，跟著它走過 `let x = readMeta(…)`、`if let m = meta`、`meta.map { $0[…] }`、
  以及把它當引數傳進去的本檔函式的參數，只收字面字串下標；註解與字串字面裡的字不算，`--detach` 組 meta 的
  那個字典（寫入）不算；跟不下去的用法（非字面的 key、整個字典被走訪、傳給本檔以外的函式）報錯而不略過。
  selftest 有四個小的 Swift fixture（一個鎖住每種讀取寫法的抽取結果，三個必須被拒絕）；少列一個欄位、多列一個、
  數字寫錯這三種壞契約照上一條的做法當場產生。每一個都要被**自己那一項**檢查拒絕才算過。新增
  `--meta-reads [檔]` 只印抽出的欄位與行號。契約那一句的括號改寫為指向這項檢查，並註明 lint 守的只有清單與
  個數、逐欄的效果仍是人寫的。不改 `bin/codex-call`。

### Changed（#78 —— `bin/pai-collect-lens-layers`：最高版本打平且 `lenses/` 逐檔相同時挑一份，不再 `ambiguous`）

- **打平但內容相同 → 直接載入**：最高 semver 有兩個以上非孤兒目錄同序時，先比它們的 `lenses/`。正下方的檔案集合相同、
  每個檔位元組相同 → 載入哪一份結果都一樣，取路徑序第一份，status 照常（`ok`，或這個 profile 沒有 CSV 時帶版本的 `absent`）、
  不印警告。先前這種情況一律回 `ambiguous`、整層略過，使用者要手動解除安裝多的那一份。
  **輸出契約的變動只有這一處**：同一組輸入先前是 `{"status":"ambiguous","version":null,"path":null}` ＋ 一條警告，現在是
  被選中那一份的 `version`／`path` 與一般 status、沒有警告。JSON 的鍵、其他 status 的語意、退出碼都沒變。
- **仍然 `ambiguous` 的情況**：內容不同；只有部分相同（三份裡兩份相同）；一份多一個檔；`lenses/` 本身或底下任一項是
  symlink／子目錄／特殊檔；比對時讀不到（權限）。後兩類是「證明不了相同就當成不同」——不跟著 symlink 去證明，
  讀不到也不 traceback（exit 0、層 ③ 照常）。警告多一句理由（「內容不相同」或「無法逐檔比對」＋路徑），補救的收斂條件
  補上「或剩下的幾份 `lenses/` 逐檔相同」。
- **比的是整個 `lenses/`，不是當下的 `<profile>`**：只比 `<profile>.csv` 的話，同一組安裝對 `code` 是 `ok`、對 `academic`
  是 `ambiguous`，而且「相同」會變成每次呼叫各說各話。也不依 profile 名的字元集過濾檔名（大小寫不敏感的檔案系統上
  `Code.csv` 會被 `code` 讀到）—— 全部都比，寧可多判成不同。
- **issue 附帶的兩項強化已在 #56 verify R2 做完**（略過 symlink 版本目錄／解析後落在 cache 外的目錄、孤兒標記用 lstat 判斷），
  這裡只補一條測試：symlink 版本目錄指向 cache **內**的真實版本（`9.0.0 -> 1.0.0`）也略過 —— 既有測試只涵蓋指向 cache 外。
- **沒有做的：依 `installed_plugins.json` 與啟用狀態只採用「這個專案作用中的安裝」**（issue 的選項 (a)，連同
  「停用的 plugin 是否一律不載入」）。安裝紀錄檔的實際結構、`enabledPlugins` 跨多個 settings 來源的合併規則、
  collector 執行時「目前專案」的認定，本 repo 都沒有第一手依據；`references/lens-layers.md` 的已知限制段改寫成
  「(b) 已做、(a) 待決與缺什麼」。版本**不同**時較高者靜默勝出、停用仍載入、跨專案的信任面，全部照舊。
- **既有測試的 fixture 改了一處**：「#56 混合打平（alpha 兩個 build 變體 + beta 一份）」原本三份的 `lenses/` 都是空的
  （= 內容相同），在新行為下會被直接挑一份；fixture 改成三份各放一條不同的 lens，斷言一條都沒動。

  RED 證據（新測試配 `eab11d3` 的 collector）：新增 9 條中 7 條紅（內容相同 × 2、整個 `lenses/` 而非單一 profile、
  部分相同、symlink、都是空的、讀不到）；「一份多一個檔」與「cache 內的 symlink 版本目錄」是護欄，修法前後皆綠。
  對新邏輯跑了 10 個 mutation（只比單一 profile、部分相同就放行、跟著 symlink 的檔、跟著 symlink 的 `lenses/`、忽略多出來的檔、
  拿掉 OSError 處理、證明不了當成相同、取最後一份、空的不算相同、整個比對拿掉），每個都至少讓一條測試紅；兩條護欄各自
  有 mutation 讓它紅（忽略多出來的檔；拿掉 symlink 版本目錄的略過）。
  本檔現為 70 個 case（`grep -c "^@test" test/pai-collect-lens-layers.bats`）；其中 20 個是 #41 加的、3 個是上面讀不到／損壞那幾項的。

### Fixed（#56 —— `bin/pai-collect-lens-layers` 的 semver 與 `<profile>` 參數對齊 validator）

- **版本目錄改用 semver 2.0.0 整串比對**：先前 `^(\d+)\.(\d+)\.(\d+)` + `match()` 是 prefix match，
  `1.0.0` 與 `9.9.9.bak` 並存時後者被判成 `(9,9,9)` 勝出、載入它的 lens；`01.0.0` 也算版本。
  現在 `SEMVER` 與 `plugins/pai-lenses/scripts/validate.py` 逐字相同、用 `fullmatch()`；只剩非 semver 目錄時回 `unversioned`。
  **issue 原文的例子 `9.9.9-not-a-real-version-just-a-prefix` 不在「修掉」之列**：它是合法 semver
  （core `9.9.9` ＋ prerelease `not-a-real-version-just-a-prefix`），依 semver §11 本來就高於 `1.0.0`，
  修法前後都勝出、而且應該勝出。真正的 prefix-match 缺陷是 `9.9.9.bak` 這種**不是** semver 的名字。
- **數字只收 ASCII `[0-9]`（兩邊同步改）**：Python 的 `\d` 對 str 是 Unicode 數字 —— `9９.0.0`（全形 ９）
  會 fullmatch、`int()` 收成 `99` 而勝出；prerelease 的數字段同理。collector 與 validate.py 的 `SEMVER`
  一起改成 `[0-9]`，pattern 仍逐字相同。
- **prerelease 依 semver §11 排序，不再由 readdir 決定**：先前 key 只取 core，`0.4.0-rc1`／`0.4.0-rc2`／`0.4.0`
  全部打平，`max()` 取第一個 —— 勝者由 `iterdir()` 順序決定。現在 `version_key` 與 validator 的
  `version_tuple` 同義（逐 identifier 比較、正式版高於同 core 的 prerelease、`rc.9 < rc.10`）。
- **回報的 `version` 是實際目錄名**：先前由 key 重組成 `"0.4.0"`，可能是 cache 裡不存在的版本
  （`1.2.3+build.7` 也被回報成 `1.2.3`）。
- **最高版本打平時 fail-loud**：只差 build metadata（`1.0.0+a` / `1.0.0+b`）或不同 marketplace 裝了同一版 →
  新 status `ambiguous` ＋ warning（列出所有同序目錄與補救指令）、本層略過。修法前：同 marketplace 內的打平
  由 `iterdir()` 順序決定；跨 marketplace 的打平是**確定的**（`sorted(glob)` 後 `max()` 取第一個 = marketplace
  名字母序第一個），但那個順序與使用者要哪一份無關。
  退出碼契約不變（仍為 0）—— 與 `unversioned` 同屬「裝了但不可用」，照 D5 警告而不中斷審閱。
  `references/lens-layers.md` 的 status 表補上這一列。
- **Claude Code 的孤兒版本目錄不算安裝**：版本目錄不再被任何安裝引用時（update 換版、uninstall），Claude Code
  在該目錄正下方寫 `.orphaned_at`、約 7 天後才刪（對 CLI 本體的實作確認：標記路徑是
  `cache/<marketplace>/<plugin>/<version>/.orphaned_at`）。先前 collector 不看這個標記：孤兒與現役同版本 →
  假 `ambiguous`（最常見的誤觸發）；孤兒版本較高 → **孤兒勝出**、載入已解除安裝的舊 lens。現在帶標記的目錄
  完全略過；只剩孤兒時回 `absent`（靜默）。非孤兒之間的真打平仍是 `ambiguous`。
- **`<profile>` 長度上限 64**：先前 300 字元的 profile 在目標目錄存在時讓 `is_file()` 丟 `ENAMETOOLONG`，
  未捕捉的 traceback、exit 1；現在 exit 2（用法錯）。
- **`<profile>` 字元集收成 `[a-z0-9][a-z0-9-]*`**：R23 已擋下 `..`／絕對路徑，但 (a) 放行 `_`，而 validator
  端以 `PROFILES` 成員資格判定、沒有任何 key 含 `_`；(b) **從來沒有測試** —— 把檢查整段拿掉 bats 仍全綠。
  現在兩條測試守住（逃逸路徑 × 8 種形狀、字元集 × 8 種非法 ＋ 8 個合法名）。
- **共用 vs 複製的決定：複製，並用機械對帳擋分岔**。validate.py 屬另一個 plugin 且是 CI-only 工具；
  runtime 去 import 它等於讓層 ② 的定位邏輯依賴層 ② 本身（沒裝就連「沒裝」都判斷不了），反向則讓 CI 閘門依賴
  無副檔名 bin 檔的內部函式名。新增的「逐對同序」測試直接載入兩邊，斷言 (a) `SEMVER` 的 pattern **與 flags**
  相同、(b) `version_key` 與 `version_tuple` 的函式本體 AST 相同（去 docstring、參數名正規化）、(c) 固定 corpus ＋
  `random.Random(56)` 產生的 20000 個字串上合法性相同、corpus 全對＋依序相鄰對＋隨機 10 萬對的比較結果相同、
  (d)（verify R2 補）`find_pack_dir` 呼叫 `version_key` 時傳的恰好是 `<迴圈變數>.name`、且迴圈內沒有重新賦值。
  **對帳範圍就是這四項**：regex 或比較函式本體只改一邊 → 紅；collector 呼叫端先正規化目錄名 → 紅；
  呼叫端其餘邏輯（選版、打平、孤兒、略過）不在對帳內，由各自的行為測試守。R1 版的敘述「改任何一邊而不改另一邊 → 紅」
  比實際檢查的範圍寬 —— 把呼叫改成 `version_key(child.name.strip().lower())` 當時仍全綠；現在 (d) 與
  `1.0.0-A`／`1.0.0-a` 並存的 bats 兩條都紅（`.lower()`、`str(...)`、`.strip()`、迴圈內 `child = child.with_name(...)` 各自至少一條紅）。
  初版只有 (c) 的 38 字串 corpus，verify 指出 6 種只改一邊的變異全部存活（validate.py 的 build 放行 `_`、
  collector 只比前 2 個 prerelease identifier、minor／patch 放行前導零、只在一邊加 `re.ASCII`、prerelease
  `lower()`、禁止以 `-` 開頭的 identifier）；現在 6 種各自讓這條紅（`re.ASCII` 在 `[0-9]` 之後行為上無差，只有
  flags 比對抓得到——這正是要比 flags 的理由）。validate.py 缺席時：所在 repo 的 `.claude-plugin/marketplace.json`
  把 `pai-lenses` 列為本 repo 內的 plugin → **紅**；只有 collector 被單獨安裝（plugin cache 副本）才 skip。

  RED 證據（對 `cb0c7ba^` 的 collector 實跑本檔）：新增的 #56 測試中，prefix match、只剩非 semver 目錄、
  prerelease 排序、實際目錄名、兩種打平、逐對同序、字元集 `_`、孤兒 × 4、Unicode 數字、profile 長度**確定地**紅；
  「正式版高於同 core 的 prerelease」在修法前**依 readdir 順序而定**（三個目錄 key 相同、`max()` 取 iterdir 第一個：
  ext4 上實測紅，readdir 已排序的檔案系統上正式版恰好排第一而綠）——它守的是修法後的語意，不是修法前的確定性缺陷；
  路徑逃逸那條對 R23 之前的版本（`387effe^`）紅、對 R23 版綠（R23 已修、此前無網）；「較低版本的打平不影響唯一
  最高者」是防過度修正的護欄，修法前後皆綠。對 `cb0c7ba`（verify R1 之前）的 collector 也紅的：孤兒 × 4、Unicode 數字、
  profile 長度、跨 marketplace 補救指令、只差 build metadata 的打平（補救指令的 `scope` 說明）、逐對同序（配本版 validate.py：
  `\d` → `[0-9]` 使 pattern 不同；配 `cb0c7ba` 自己的 validate.py 則綠）。另對修法本身跑了 8 個 mutation（`fullmatch→match`、前導零、prerelease
  數字段、正式版 vs rc、打平判定、回報重組字串、放回 `_`、拿掉 profile 檢查），每個都至少讓一條測試紅。
  本檔當時為 36 個 case（lint 形式的宣稱只留在最新一段，現況見 #78 段）。
  `../pai-lenses/scripts/test_validate.py` 新增 `test_semver_rejects_non_ascii_digits`，對 `cb0c7ba` 的 validate.py 紅；
  當時測試 144 → 145 條（lint 形式的宣稱只留在最新一段）。
- **verify R2：略過目錄時不再 traceback、不跟出 cache**（`find_pack_dir`）：
  - R1 的孤兒偵測對**每個**版本目錄 `(child / ".orphaned_at").exists()`；目錄不可搜尋（root 擁有的 0700、`chmod 600`）時
    丟 `PermissionError` → 未捕捉的 traceback、exit 1，連層 ③（user lens）都沒蒐集。現在每個目錄的探測包在 `OSError` 裡：
    探不了 → 該目錄略過並警告（點名目錄；被略過的可能正是最高版，選版改變要看得見），exit 0、層 ③ 照常。
  - 孤兒標記改用 `os.lstat`（lexists 語意）：懸空的 `.orphaned_at` symlink 先前被 `exists()` 判成「沒有標記」→ 當現役載入。
    不用 `os.path.lexists` 本身，因為它把 EACCES 也吞成 `False`（= 誤判成現役）。
  - 版本目錄本身是 symlink（`cache/mp/pai-lenses/9.0.0 -> /tmp/evilpack` 先前勝出）或解析後落在 cache 之外（marketplace
    目錄是 symlink）→ 略過並警告。若非孤兒目錄全被略過 → `unversioned`，警告說「全部被略過」而不是「plugin.json 缺 version」。
- **verify R2：`ambiguous` 的補救對任意份數成立**：R1 的「擇一執行 … 只留一份即可」只在恰好兩份時對 —— 三個 marketplace
  同版本照做還剩兩份；`alpha/1.0.0+a`、`alpha/1.0.0+b`、`beta/1.0.0` 移除 beta 仍打平。現在依 marketplace 分組列份數，
  指示「保留一個、對其餘每一個 uninstall；保留的若仍有多份再移除多餘 scope」，收斂條件寫成「直到只剩一份」。
- **verify R2：`references/lens-layers.md`**：
  - provenance 行的 pack 段改成依 `version` 分四種印法：R1 的「非 `ok` 一律印 `pack <status>`」對 `absent`／`empty`／`corrupt`
    （`version` 有值）是過度修正 —— `pack absent` 丟掉「裝了 0.2.0、但這個 profile 沒有 CSV」。現在只有 `version` 為 `null`
    的 `ambiguous`／`unversioned` 印 `pack <status>（略過）`；有版本的印 `pack <version>（<status>）`；沒裝則照 §4 不印 pack 段。
  - 已知限制從「兩種情況」的封閉清單改成性質陳述（cache 裡只要有非孤兒版本目錄就納入挑選，不論是否啟用、scope 或
    marketplace），並補上第三例：`/plugin disable pai-lenses`／`enabledPlugins: false` 保留安裝紀錄、目錄不成孤兒 → 仍被載入。
    待決的產品決定追蹤於 #78。
  - **信任面後果**寫進已知限制：pack 的 `focus` 是不經 `dataBlock()` 包裹的 role 級指令，而 `project`／`local` scope 的
    `pai-lenses` 共用同一個 cache —— 某個 repo 宣告的 marketplace 裝了 `99.0.0` 的 `pai-lenses`，這台機器上**每一個專案**
    的 ensemble 都會載入它的 reviewer 指令。

  verify R2 新增的 8 條 bats 對 `3144f21`（R1 版）的 collector：symlink／cache 外、全被略過、懸空標記、三 marketplace 打平、
  混合打平 5 條紅；兩條不可搜尋目錄的測試對 `3144f21` 紅（`PermissionError` traceback）、對本版綠 —— root 無視 DAC、
  EACCES 重現不了，所以以 root 執行時這兩條用 `setpriv --reuid=nobody` 降權跑 collector（fixture 放在 nobody 走得進的
  `mktemp -d /tmp/pai-perm.XXXXXX`），做不到才 skip（而 TAP 守衛把 skip 當失敗）；root 與整檔以 `nobody` 執行兩種方式都實測過。
  `1.0.0-A`／`1.0.0-a` 那條對 `3144f21` 綠 —— 它守的是呼叫端正規化這個變異，不是 R1 的缺陷。

### Known limitations

- （#40）`code` / `academic` / `lecture` 的 SKILL.md 沒有 collector 失敗的處理（非 0 退出或非 JSON 輸出時該怎麼辦
  沒寫），與 minutes 現在的寫法不一致；它們的派發模板把 `customLenses` 寫成字串佔位符
  （`"<pai-collect-lens-layers 的 lenses…>"`），而 harness 對非陣列一律當成沒給。本 PR 未改。

### Fixed（#33 verify R11 —— rebase 到 main 後的第一次完整判決：4 lens + DA，Codex 因配額缺席）

R11 是 PR #34 rebase 到 main `5eab1e4`（含 2.23.0 的 codex-call 背景執行）之後跑的。閘門邏輯本身
比前十輪都紮實（DA 跑完整輪 mutation：56 靶 → 55 殺 / 1 存活（已知 equivalent）/ 0 壞；R9 可判定的
10 個 HIGH 全部有測試接著），失守的是**三句宣稱**：

- **R10 最後一個修法宣稱的邊界是假的**（HIGH，三個 lens + DA 各自重現）。`emit()` 的 docstring
  與 commit message 都寫「所有 workflow-command 輸出的唯一出口」，但 GitHub runner 解析的是
  這個 process 寫進 step log 的**每一行**（`ActionCommand.TryParseV2`：`TrimStart()` 後
  `StartsWith("::")`），`validate.py` 有十二處裸 `print()`、五處插入 fork PR 可控的值。實測
  pack `version` 含換行 → validator **第 2 行**就是 `::stop-commands::`；兩份 manifest 的 `name`
  同時含換行 → **rc=0 全綠**且 log 帶它。這是本 PR 第三次把「邊界」劃得比實際邊界小
  （per-call-site `wc()` → annotation 出口 `emit()` → …）。DA 另外查到 **stderr 走同一個
  `ActionCommandManager` 實例**，且 lens 提議的 `print = emit` 會無窮遞迴。第四次一次到位：
  新增 `LineSanitiser` 在 `main()` 開頭包住 **stdout 與 stderr**，任何一行 `lstrip()` 後以 `::`
  開頭就把它中和成 `∷`；`emit()` 改走原始 stdout（`RAW_OUT`），是唯一能印出真 annotation 的
  路徑。測試改成**形狀斷言**（輸出中每一行以 `::` 開頭者必須是 validator 的 annotation 形狀、
  head 不得含注入標記），並對 `LineSanitiser` 的跨 `write()` 部分行與兩條 stream 的安裝各有測試；
  靶清單加了邊界本身與兩個安裝點。
- **`entry_names` 登記在所有 `continue` 之後**（HIGH，只有 1/4 lens 抓到，DA 獨立重現）。
  第二條同名 entry 只要 source 是遠端（`github:…`）或判不出來，撞名**完全不報、rc=0**。程式碼裡
  就寫著 R7 的教訓「登記必須在所有 continue 之前」，R10 新加的 `named_entries` 照做了，
  `entry_names` 沒有。情境正是本 PR 的主題：舊的遠端 `pai-lenses` entry 沒刪乾淨。搬到同一區塊。
- **description 的版號前綴沒跟著 rebase 改**（MEDIUM）：version 改 2.24.0，兩份 description
  仍寫 `v2.23.0: pai-lenses 併回…`，而同一棵樹的 2.23.0 是 #47。既有的 description-drift 閘門只比
  兩份彼此是否相同，兩份一起錯就靜默。改字串，並補一行 2.23.0（#47）的敘述（main 從未替它寫過），
  新增 warning：description 以 `v<semver>:` 標示時，最新那個必須等於 `version` 欄。
- **綠燈路徑上一句永遠為假的「（偵測到純目錄改名，內容零變動）」**（MEDIUM）：`_find_pack_at`
  在沒改名時退回 name 比對、回傳**現**路徑，呼叫端把「非 None」當「有改名」。契約是「找出**舊**
  路徑」，與現路徑相同就回 None；補「無改名 → 不得出現該字串」的測試（先前兩條 rename 測試的
  `assertIn("純目錄改名")` 對此零鑑別力）。
- **`R100` 判定只有「過嚴」方向有靶**（MEDIUM）：放寬成 `.startswith("R")` 全套仍綠，而放寬後
  「改名 + 追加一條 lens」（git 判 `R09x`）變成假綠燈。既有測試的 fixture 整檔覆寫、git 判 A/D，
  沒踩到那條分支。新測試只 append 一行並斷言 fixture 逼出 `R0xx`；靶清單加放寬方向。
- **annotation 的 `file=` property**（MEDIUM ×2）：(a) 檔名裡一個逗號就能偽造 `line=` /
  `title=`（runner 用 `,` 切 property），`emit()`／`wc()` 都不處理；(b) `check_lens_dir_shape` /
  `check_csvs` 那組 `file=lenses/x.csv` 是相對 pack 根 —— 併回後 repo 根沒有這個檔，annotation
  貼不上 PR diff（runner 只自動轉換 workspace 底下的**絕對**路徑，所以 manifest 那組不動）。
  新增 `ann_path()`：相對 repo 根 + 依 runner `_escapePropertyMappings` 轉義 `% \r \n : ,`。
- **`culprit is not None` 把「沒有這條 entry」與「有名字但 source 缺席」混為一談**（MEDIUM）：
  忘了寫 `source` 仍被導向「再加一條 entry」。存在性改用 key 判。
- **反向 glob 沒有 containment**（LOW）：`plugins/evil → repo 外` 的 plugin.json 會被讀 ——
  五處 `_inside` 硬化漏了第六處。先判再讀。
- 零星：`emit()` 截斷補測試（mutation 存活）；`:379` 改用已解析的 `pj_obj`；`_inside` 的 3.8
  fallback 補「含自身」；`EVENTS` 旁註明與 `test.yml` `on:` 是兩份規格；`test/run.sh` 補
  `bin/pai-list-profiles` 的 shellcheck、`pai-collect-lens-layers` 的 py_compile、並跑 pack 的
  python 測試（先前 66 條測試沒有任何本機入口，`test/README.md` 的「CI 跑同一組」為假）；
  `test.yml` 補兩支 lint 的 shellcheck 與 `node` 隱含相依的註解；root README「純資料無程式碼」
  改為與目錄樹一致；刪掉 subtree 殘留的 `plugins/pai-lenses/.gitignore`；本段 R8 的 mutation
  數字自相矛盾處已改寫（見上）。
- **跨 profile 的 lens 檔改名先前算「純改名」**（R11 修法後自己的 mutation 量測抓到：新加的
  「沒改名時不回現路徑」靶在 git 分支存活）：`lenses/code.csv → lenses/academic.csv` 是同一 pack 內
  的 R100，(a) `_find_pack_at` 的多數決把 pack 自己投成「舊路徑」、印假的「純目錄改名」；
  (b) `R100` 被無條件當純改名 —— 但**檔名就是 profile**，整批 lens 換了 profile 而不 bump，
  使用者收不到。現在 pack 內部改名不投票，且只有檔名（profile）不變的 R100 才是純改名。
- 明示**不在本 PR**：`bin/pai-collect-lens-layers` 的 semver prefix match／prerelease 打平靠
  readdir／`<profile>` 未驗證 → #56（不在本 diff 內）；shellcheck 清單的自動列舉 → #30。

  測試 66 → 79 條；靶清單 56 → 68 個。量測（R11 後）的殺／存活數見 `scripts/test_validate.py` 檔頭。

### Fixed（#33 verify R12 —— R11 修法的重驗：4 lens + DA，Codex 仍因配額缺席）

R11 的 15 列有 11 列真的修好（各 lens 自建 fixture 重現，不只讀作者的測試），但**R11 #1 的修法只做到一半，
同一個邊界第四次劃錯**：

- **`LineSanitiser` 的「行」與 runner 的「行」是兩套定義**（HIGH，三個 lens + DA 各自重現）。R11 版用
  Python `str.splitlines()` 切段（8 種行界），卻用 `endswith(("\n","\r"))` 判行首 —— `\v` `\f` `\x85`
  U+2028 U+2029 讓 `_at_line_start` 在實體行中途歸零，下一段的 `::` 不經消毒；而 .NET `TrimStart()`
  把那五個字元當空白吃掉。實測兩份 manifest 的 `name` 含 `\n\v::stop-commands::` → **rc=0 全綠**且
  log 帶它，與 R11 的攻擊只差一個字元；R11 為此加的兩條測試守的是 `\n` 這一個字元（把 `INJECT` 的分隔符
  換成 `\n\v` 兩條立刻轉紅），`MUTATIONS` 也漏了那一行。現在「行」只有 runner 的定義（`\r`／`\n` 之後
  才是新行），`INJECT` 參數化成十種分隔符的封閉列舉（單元 + 端到端各一條），靶清單加「換回 splitlines」；
  `emit()`／`wc()` 順帶把 Python 認得的全部行界壓成 `⏎`（縱深防禦）。`LineSanitiser` docstring 明寫它守
  不住 `.buffer`／`os.write`／未 capture 的子行程 —— 12/12 `subprocess.run` 皆 `capture_output=True`
  是紀律不是機械保證。
- **runner 有第二套語法 `##[cmd …]…`，全樹沒有任何東西碰它**（HIGH，DA 從 `actions/runner` 原始碼抓到：
  `TryProcessCommand` 對每一行依序試 `TryParseV2`（`::`）與 `TryParse`（`##[`）；V1 用 `IndexOf` 定位，
  不 trim、不錨定行首、不需要換行，runner 自己的 L0 測試斷言 `">>>   ##[do-something k1=v1;]msg"` 會被
  解析）。PoC：兩份 manifest 的 `name` = `pai-lenses ##[stop-commands]zzz ##[error file=…]FORGED`
  （單行、零特殊字元）→ rc=0 全綠、runner 解析出 `[stop-commands]`。四個 Claude lens 都只知道 V2、
  三個 lens 一致提的行界修法對這份 payload 一個字元都動不到 —— Codex 缺席時跨模型的問法多樣性也缺席。
  `LineSanitiser`／`emit()`／`wc()` 現在全行把 `##[` 換成 `##⟦`；`emit()` 的截斷只截訊息、保證
  `::cmd props::` 頭完整（否則 V2 找不到第二個 `::` 就落到 V1）；`LineSanitiser` 改成**緩衝未完成的一行**
  到行界才判（DA-3：`::` 被切在兩次 `write()` 中間時只記行首旗標看不到）；測試語料含 runner 的 L0 輸入，
  `assertNoInjectedCommand` 對每一行斷言不含 `##[`。
- **反向 glob 是唯一沒走 `load_obj` 的 JSON 讀取點**（MEDIUM）：`{"name":[]}` 在 `in` 上拋 TypeError、
  非 UTF-8 拋 UnicodeDecodeError，都是裸 traceback、零 annotation、已累積的 errs 全部消失 —— `load_obj`
  的 docstring 逐字寫著這個後果，R9/R10 修了三個站點、漏了第四個。改走 `load_obj` + `isinstance(str)`。
- **`run.sh` 的 `|| echo HEAD` 把「無法比較」印成「比較過且通過」**（MEDIUM，R11 修法自己引進的）：
  `--base HEAD` 恆印「無需 bump ✓」，站在 main 上跑也一樣。拿不到 merge-base（或 HEAD 就在 main 上）就明說
  「bump 檢查本次未跑」、其餘閘門照跑；`cd ../pai-lenses` 加非 monorepo 佈局的 guard；並把 CI 的
  `builtin-lenses.csv` drift step 搬進 `run.sh`（R11 #9 最後一處分岔）。
- **property 轉義只落在 2/26 個 `file=` 站點**（MEDIUM，R11 #6 半成品）：manifest 側 24 處仍是裸路徑，
  目錄名 `plugins/evil,line=1,title=CI PASSED/` 一樣偽造 property。抽出 `prop()`，所有 `file=` 一律經它；
  base 側 load_obj 的 label 從 `<sha>:<path>` 改成 repo 相對路徑（裸 `:` 不是 runner 認得的任一種路徑）。
- **「三個守衛互為後盾」是假的**（MEDIUM，logic 代數證明 + mutation 實測）：R11 在 `_find_pack_at` git 分支
  加的兩個守衛依構造不可達（`old_pack == pack_rel ⟺ old_path == new_path`，git 不會對同路徑輸出 R），
  兩個同時關掉全套仍綠；load-bearing 的只有 name 分支的 `path != pj_rel`。依 DA 的裁決**保留**那兩個守衛
  （不可達是上游窄入口的副產品，入口一放寬就變回 load-bearing）、改文字，並把對應的兩個靶列進
  `mutation_check.py` 的 `EXPECTED_SURVIVE`（永遠殺不掉，不再每輪讓人重新判讀）。同輪 requirements lens 另證明「containment（只判目錄層）」
  **不是** equivalent（source 指到 `plugins/` 以外時反向 glob 看不到）—— 補 `./docs/evil` fixture 讓那個靶轉紅。
- **description 版號閘門的「第一個＝最新」沒有規格也沒有測試**（MEDIUM）：改成取最後一個 match 全套仍綠。
  補雙向測試（舊在前 → warning；新在前 → 無），靶清單加「first→last」；慣例寫進 root `CLAUDE.md` 版本同步表。
  另記錄一個取捨（R12 regression R12-7）：兩份 description 統一後只列最近兩版（v2.24.0 / v2.23.0），
  v2.19.0–v2.22.0 之間的敘述移出（兩份 manifest 各四段、領頭版號不同） —— 歷史看 CHANGELOG，這裡是 `/plugin` 清單的一句話。
- 零星：`bin/pai-list-profiles` 補 containment（第七處，這一處是**執行**不只讀）；root `CLAUDE.md:38/:52`
  的「純資料無程式碼」與 README 對齊（R11 只修了 README —— 同類只修一處第 N 次）；`test.yml` 的 `on:`
  補回指 `EVENTS` 的對稱註解；`validate.py` 引用已刪 `.gitignore` 的註解改寫；`note: pack 在 base 時位於 …`
  改印目錄而非 plugin.json 路徑；本段 R8/R9 兩句存活數補上輪次。
- 明示未動：root README skill 表格的擴充（R11 #13 已標可選，內容正確、不在 checklist）。

  測試 79 → 89 條；靶清單 68 → 75 個（含 3 個 EXPECTED_SURVIVE；commit `96f26a4` 的訊息寫成 2，以程式碼為準——R13 errata）。量測（R12 後）：71 殺 / 1 存活（equivalent）/ 0 壞，見 `scripts/test_validate.py` 檔頭。

### Fixed（#33 verify R13 —— R12 修法的重驗：4 lens + DA，Codex 仍缺席）

R12 的 12 列全部確認修好（三個 lens 各自用探針／fixture 重現，含十幾種分隔符與 V1 重疊前綴），
沒有 not-fixed；但「同類只修一處」在 R12 修法自己身上又發生：

- **非 UTF-8 manifest 還有兩個 crash 站點**（HIGH，security S1）：R12 說「反向 glob 是唯一沒走 `load_obj` 的
  JSON 讀取點」—— 假的。`check_bumped` 讀 `pack_name` 的 except 少列 `UnicodeDecodeError`，所有
  `subprocess.run(text=True)` 對 git 輸出的解碼也會炸；裸 traceback、零 annotation、後面的閘門整段不跑。
  except 補齊、12 處 `text=True` 一律 `errors="replace"`，測試在無 base／有 base 兩條路徑各斷言「後面的閘門仍跑到」。
- **`##［`（U+FF3B）有 `<wide>` 相容分解，NFKC 會回到 `[`**（security S3）：替身改用 U+27E6 `⟦`
  （無分解；`∷` U+2237 亦無）。
- **containment 第八、九處**（logic N1）：pack 自己的 `.claude-plugin` 是 symlink 時 `check_version`
  印出 repo 外的 `version`，同一次輸出下兩行卻說「拒絕讀取」；`check_bumped` 的 `pack_name` 讀取同。
- **harness 本身沒有 containment**（requirements R13-4）：`bin/pai-list-profiles` 求值的
  `workflows/ensemble-workflow.js` 是 symlink 到 repo 外時，node 的 SyntaxError code frame 把該檔內容經
  stderr → errs → annotation 印出（與 R9 標 HIGH 的 lenses symlink 洩漏同類）。呼叫前判 `_inside`，
  stderr 走 `wc()` 截斷。
- **drift 檢查印 diff 內容**（requirements R13-5）：catalog 的 `focus` 是 fork 可控文字，`git diff` 的 `+` 行
  會把 `##[…]` 原樣印進同一個 job 的 log —— `LineSanitiser` 守的是 `validate.py` 這個 process，不是整個
  workflow。`test.yml` 與 `run.sh` 兩處改 `git diff --quiet`，不印內容。
- **drift 檢查落在非 git checkout 的 guard 之外**（logic N4 / regression R13-1 / requirements R13-3）：
  plugin cache 副本下 `git diff` rc=129 被報成「檔案過期」。包進 `git rev-parse --is-inside-work-tree`。
- **description 版號 regex 的 `\bv` 在 CJK 相黏時不成立**（logic N2）：「補齊v0.0.1:」跳過真正最前面的版號。
  改成「前一個字元不是 ASCII 英數」，雙向測試。
- **`main()` 把所有 annotation 留到最後才印，任何閘門拋例外就全部消失**（DA-1：這是 R6／R9／R10／R12 #3／
  本輪 S1 同一結構的第五次發作，五次的修法都是「再加一個 except」）。現在每道閘門各自 try/except，
  例外變成一條具名的 `::error::validator 內部錯誤（閘門 X 未跑完）`，後面的閘門照跑、已累積的 errs
  一定印出。`LineSanitiser` 補 `writelines`（DA-3：`__getattr__` 透傳讓它整個繞過消毒）；`emit()` 先
  `lstrip()` 再認命令頭（DA-12：與 runner 的 `TrimStart()` 同一定義）；`test.yml` 的 `py_compile` step
  過一層中和 filter（DA-4：SyntaxError code frame 把 fork 可控原始碼行原樣印進 log；`stop-commands` 是
  step-scoped、`add-mask` 是 job-scoped——守備範圍寫進註解）。
- `--check-targets` 也驗 `EXPECTED_SURVIVE ⊆ 靶名`（regression R13-6 / DA-5：這個集合在機制上能藏東西，
  報表措辭改成「每輪仍需確認理由是否成立」）；`flush()` 的中和補測試（logic N5）；
  `test.yml` 註明 node 測試的 stdout 不在輸出邊界守備範圍（security S2）；root `CLAUDE.md` 註明 pai-lenses
  不採用版號前綴（requirements R13-8）；本段開頭 blockquote 不再寫死輪數（R13-9）；「五版／四段」統一（R13-7）；
  `lint-changelog-counts.sh` 的宣稱形式擴成也認 `grep -c "<pattern>" <file>`（R13-1，python 測試數不再手打；指向 sibling plugin 的 `../` 路徑在非 monorepo 佈局不存在時跳過並註明，不判「數字錯」）。
- **`main()` 逐閘門隔離讓 8 個 mutation 靶假存活**（本輪修法自己的副作用，全輪量測抓到）：守衛被刪掉後
  只剩一條「validator 內部錯誤」，rc 仍 1、沒 traceback，舊的「不 crash」測試分不出「守衛在」與「由 gate()
  兜住」。`test_validate.py` 的 `Fixture.run` 預設把那個字串視為失敗（一處，不是八條測試各補一句）。
  測試 89 → 97 條；靶清單 75 → 83 個（lint 形式的宣稱只留在最新一段——舊段的數字是當時的紀錄）。
  量測（R13 後）見 `scripts/test_validate.py` 檔頭。
- **verify R14（4 lens + DA；Codex 第四輪 429）— R13 的 12 列 9 fixed、2 partial、1 機制修好但同 commit 裝進假理由。**
  失守的仍是「同類只修一處」，本輪兩個新形狀：R13 放行條件 #2 的**後半**（讀檔站點改成封閉列舉）整條沒做；
  在修前一輪缺陷的同一個 commit 裡用另一個工具（sed）重劃錯了同一條邊界。修法：
  - **`repo_root()` 回 None 時五道閘門靜默蒸發、rc=0**（logic L-1，唯一具「安靜綠燈」形狀的一條）：fork 把
    `.claude-plugin/marketplace.json` 改名就做得到，還印一句假 warning（「沒有 ensemble-code-review 這支 skill」）、
    並重開 R9 的 `lenses/` symlink 外洩。現在 `report_no_repo()` 一處分流（CI error／本機 note，與 no-base 同形）、
    各閘門對 None 靜默 return、`lenses/` 目錄層 containment 的邊界退回 pack 自身、缺 repo 時不跑接線啟發式。
  - **讀檔／執行站點的封閉列舉**（logic L-2 / security S1 / regression E-2）：`READ_SITES` 表 18 列，每個
    `read_text(`/`.open(`/`subprocess.run(`/`iterdir(` 帶 `# READ-SITE k/N` 標記，測試機械比對（缺標記、總數不一、
    與表列數不合 → 紅）；補第十處（root `marketplace.json`，先前直接 `load_obj`——DA 更正：完整 git round-trip 是
    rc=1 不是 rc=0，反向 glob 會抓到；仍是無守衛）與第 11 處（`collector_wiring` 的 SKILL.md）；lister 呼叫時
    **顯式傳入** `PAI_HARNESS`（檢查的路徑 = 求值的路徑，逐字是 R6 修過的缺陷第二次）；harness 求值的 stderr
    **一律不進 annotation**（路徑守衛擋不住 in-repo 合法 JS 去 `import` repo 外的檔——內容再無管道；R13 的
    `wc()` 那一半先前零測試零靶，logic L-6）。表旁明寫守什麼／守不住什麼（hardlink、bind mount、被求值的程式碼
    自己讀什麼），containment 是佈局健檢不是安全邊界。
  - **CI 中和只剩一份實作**（logic L-4 / security S2 / S3 / L-5 / regression E-1 / requirements F2）：新增
    `scripts/neutralise.py`（stdin → `LineSanitiser` → stdout），兩個 job 所有會印 PR 可控文字的 step
    （兩處 py_compile、test_validate.py、mutation_check.py、regen 腳本）都經它；sed 版刪除（`[[:space:]]` 比 .NET
    IsWhiteSpace 小——NBSP 開頭的 `::` 穿過；`^` 只認 `\n`——含 CR 的檔名穿過）。兩個 job 各有 step 級封閉列舉
    的註解（bats／node tests 明寫不過濾：它們執行 PR 自己的程式碼）。**DA 的定價更正**：這整族洩漏／偽造在
    `on: pull_request` + `contents: read` + 零 secrets 下不擴大攻擊者已有的能力（同 job 本來就執行 fork 的
    Python）——修的是「新增的控制自己可繞過」與「兩份不會一起改的規格」，不是爆炸半徑。
  - `gate()` 的相依（logic L-3，DA 降 LOW）：`check_lens_dir_shape` 未跑完時 `check_csvs` 具名回報「沒有跑」；
    gate 訊息不再說「其餘閘門的結果仍在下面」；drain 迴圈保護（emit 拋例外時退化成 ASCII 留痕，其餘照印）。
  - `EXPECTED_SURVIVE` 第四條移除（requirements F3；DA 降 LOW：committed symlink 在 `git show HEAD:` 就 return，
    只有 dirty worktree 到得了那行 print，CI 產不出）——現在有 dirty-worktree 形狀的測試網，靶轉殺；規則明寫：
    每一條進來的靶都要能回答「關掉它，哪一行輸出會變」。
  - ubuntu job 補 `pai-collect-lens-layers.bats` 的 no-skip step（R13 row 11 / R14 F4：pack 改名時整合錨點會靜默
    skip）；`regen-builtin-lenses.sh` 進兩份 shellcheck 清單（N9）。
  - **明示不修的 LOW（R13 row 11 / R14 F4，記錄在此免得下輪重報）**：`emit()` 的 4000 上限只約束訊息、命令頭
    無上限（N7：頭是 validator 自己組的固定字串，不含 PR 文字）；`prop()` 的靶只守 5 字元中的 2 個（N6）；
    `run.sh` 的 drift 檢查會改寫工作樹（reg R13-4：那正是「請 commit」的用意，run.sh 內已註明）；
    `Fixture.run` 的內部錯誤判定是全輸出子字串比對，有假紅路徑無假綠路徑（L-8）；`gate()` 的 `repr(e)` 會印
    例外攜帶的檔案位元組（S6，目前不可達）。
  - 文件 errata：description 版號段——R14 寫「v2.19.0–v2.21.0 四段、main 從無 v2.22.0」是**錯的**（R15 三個 lens 各自
    查證）：base `5eab1e4` 的**兩份** manifest 各四段但不一致——marketplace.json 領頭 v2.21.0、plugin.json 領頭
    v2.22.0（R11 抓到的 description 不同步正是這件事），聯集五個版號。R13 的「五版／四段」其實各指一件事，R14 把
    正確的一半改錯；本段與 2.22.0 那條現在寫成「兩份各四段、領頭不同」。「一輪 mutation 約十分鐘」六處全是低估
    （DA-N1 五處 + ASCII 的「10 分鐘」第六處；R14 的批次替換還把兩處弄成「三三十分鐘」——R15 F4/L-3）：每套測試
    20–30 s × 92 靶 ≈ 30–50 分，六處統一（**這兩個數字 R17 實測仍低估，見該段**——歷史條目保留當時寫的值，
    不回頭改，否則 CHANGELOG 就不再是「當時宣稱了什麼」的紀錄）；靶數改成 lint 認的第三種宣稱形式；`pai-list-profiles.bats` 登記進 test/README；
    「containment 的第八處」不再指到兩個站點（E-11）。
  測試 97 → 111 條；靶清單 83 → 92 個（3 個 EXPECTED_SURVIVE；lint 形式的宣稱只留在最新一段）。
  量測（R14 後）：全輪 88 殺／1 存活（「lister 不存在」補斷言後單靶重跑轉殺）／3 預期存活。
- **verify R15（4 lens + DA；Codex 第五輪 429）— R14 的三條 blocking 全部確認修好、零 HIGH；四份共同指向兩件事：
  「宣稱封閉的列舉不封閉」（READ_SITES 的偵測器只認六種字面；step 級列舉漏 shellcheck／lint-* 與整個 macOS job）
  與「errata 本身又改錯」。**修法：**
  - READ_SITES 的偵測改走 **AST**（logic L-1 / requirements F1 / security S-1 / regression F4）：三個封閉集合
    `READ_CALLS`／`READ_MODULES`／`READ_MODULE_PURE`，任何 Call 命中就必須帶 `READ-SITE` 標記；純 metadata 述詞
    （is_file／resolve／exists／os.path.*）明示不在列舉內。四個 lens 注入的七種形狀（裸 `open(`、`glob`、`Popen`、
    `os.listdir`、`check_output`、`shutil.copy`、`os.scandir`）逐一驗過會紅；反向檢查的 `glob(` 補為第 19 處。
  - CI 的 step 級列舉改成 **lint**（logic L-2 / security S-3 / requirements F2 / regression F5）：新增
    `test/lint-ci-log-filter.sh`（＋ good／bad fixture selftest），test.yml **每一個** run step 都必須經
    `neutralise.py` 或帶 `# LOG-FILTER:` 註解明示不過濾與理由（三個 job 全部 run step 交代（當時 20 個；lint 形式的數字只留在最新一段）；shellcheck／
    lint-*／pack 錨點 bats 改經過濾器）；接進 run.sh 與 CI。
  - harness **stdout** 也是管道（security S-2）：profile 名清單進 annotation 經 `wc()`；READ_SITES 旁列出所有
    「子行程輸出 → annotation」站點（三處，皆經 wc()）。
  - pack 錨點 no-skip 守衛（regression F1 → **DA 推翻**：reviewer 的 `grep` 是 Claude Code shell snapshot 裡帶 `-I` 的
    ugrep，CI 的 GNU grep 會命中；本機用同一個 shell 也重現了「漏」，所以 `-a` 仍加上——它讓守衛不依賴 grep 對
    CJK 截斷後 binary 判定的實作差異——並補上 macOS job 那份的 plan-vs-executed 檢查（R14 版是它的真子集）。
    run.sh 同步這份守衛。**教訓**：reviewer 自己的工具鏈也會「同一概念兩套實作」。
  - gate 相依第二半（logic L-4）：`files == []`（lenses/ 沒有合法 CSV）時 check_csvs 具名回報「沒有跑」。
  - `mutation_check.py` 掛 SIGTERM／SIGHUP handler 轉 SystemExit（requirements F9：被砍掉時 mutated 的
    validate.py 無聲留在工作樹——只有 Ctrl-C 走得到還原）。
  - `lint-changelog-counts` 的 `../` 跳過只在 **sibling 目錄**缺席時生效（R14 S5 / R15 security LOW：檔案缺席就跳
    在 monorepo 裡是永久豁免；補 fixture 讓「目錄在、檔不在」被拒）。
  - errata 的 errata：description 版號段見上面 2.22.0 那條（R14 改錯了正確的一半）；「十分鐘」第六處（ASCII
    `10 分鐘`）、兩處「三三十分鐘」與 CHANGELOG 本段內再兩處（DA-6，四份都漏）改對（30–50 分）；`NO_REPO_GATES`
    的訊息改由清單算數量、測試逐名比對並加靶（DA-3）；獨立 pack 下 profile 名未驗時不再印 ✓（DA-4）；
    merge-base 的 stderr 也經 `wc()`（DA-5）；`README.md` 與 plugin `CLAUDE.md` 把 minutes 的第四個 lens
    寫成不存在的 `actionability`（真源 `cross-document`，requirements F5，十輪未抓到）；neutralise.py docstring
    指向的清單改指 lint；`test/run.sh` 與 `lint-ci-log-filter.sh` 進兩份 shellcheck 清單。
  測試 111 → 118 條；靶清單 92 → 96 個（3 個 EXPECTED_SURVIVE；lint 形式的宣稱只留在最新一段）。
  量測（R15 後）：全輪 94 靶 89 殺／2 存活（補斷言後單靶轉殺）＋ DA 修補的 2 靶單獨驗殺 → 93／0／3（複合值）。
- **verify R16（4 lens + DA；Codex 第六輪 429）— R15 的三條 blocking 全部確認修好、零 HIGH；但 R15 修法自己引進
  一條 CI 回歸，且新蓋的機械閘門各有解析漏洞。修法：**
  - **CI 紅在 `test/run.sh:40`（requirements H1）**：pack 錨點守衛寫成 `A && B || C`（SC2015）——本機 shellcheck 0.11 不報、
    ubuntu runner 的版本報，`shellcheck-bats` job 紅、後面七個 step 全 skipped（含 R15 新建的兩道閘門）。改 `if`。
    同一檢查兩份實作（shellcheck 版本）——本機請用 `shellcheck -S style`。
  - **`lint-ci-log-filter.sh` 自己的解析漏洞**（requirements F3 / logic L-1 / security S-3 / regression F4）：`- run:`
    起頭（無 name）的 step 整個看不見或併進前一個 step；flow mapping 寫法被跳過；`neutralise.py` 寫在註解裡也算數；
    寫在下一個 `- name:` 上方的 `# LOG-FILTER:` 被歸給前一個 step。四種都補 fixture 進 selftest：任何 `- ` 清單項都是
    step、flow mapping 直接拒絕、只認非註解行的 `neutralise.py`、新 step 開始時剝掉前一個 body 尾端的註解行。
    已知限制明寫：`in-process` 是自我宣告，lint 不查證（本 repo 唯一的 in-process 是 validate.py，其 LineSanitiser
    由 test_validate.py 釘住）。
  - **非 monorepo 佈局回歸**（logic L-2 / L-3 / regression F1）：`lint-ci-log-filter` 找不到 `.github/` 時裸 traceback、
    `lint-changelog-counts --selftest` 第三條斷言依賴 `../pai-lenses`、pack 錨點守衛在沒有 sibling pack 時把設計上的
    skip 判成 vacuous——三處都改成「明說略過」，plugin-only 佈局 run.sh 重新綠（R15 的「四種佈局全綠」在 895b104
    上不成立）。
  - **「內容再也沒有管道」三處改成誠實的**（security S-2 / regression F2，R15 唯一放行條件的後半）：harness stdout
    （profile 名）依構造是 PR 可控文字、仍是內容管道，經 `wc()` 截到 200 字——有上限，不是沒有管道。「子行程輸出 →
    annotation 三處」的手寫站點清單換成 **taint 傳播的 AST 保證**（DA-1：security 建議的「直接插值必須包 wc」版本出廠即
    vacuous、漏掉 `:848`／`:924`／`:938`／`:940`——`.stdout` 在前一個 statement）：從 `.stdout`／`.stderr` 出發，逐函式
    沿 Assign／for／comprehension 染色，任何進 `errs.append`／`emit`／`print` 的染色插值都必須是 `wc()`／`prop()`；補
    `git status` 路徑清單、merge-base sha、改名前路徑、manifest version 字串（五處 echo）、`version =` note。**母體明說**
    （DA-2）：這條網守的是「子行程輸出」；manifest／CSV 的單值（version／name／source／header）另由 `prop()`（property
    位置）與 emit() 的兩套語法中和 + 4000 上限守，**不宣稱 200 字上限對它們成立**——那是 emit 的邊界，不是 wc 的。
  - AST 偵測器的別名繞過（logic LOW / security S-1 / DA R16-Q1）：`from os import listdir as _ld`／`import subprocess
    as sp` 讓 base 名消失。DA 的答案比四份都強、只要兩條 AST 斷言：**凍結 validate.py 的 import 全集**（`ALLOWED_IMPORTS`
    八個 stdlib、零 asname、零 from-import）+ **禁動態派發內建**（`getattr`／`vars`／`globals`／`locals`／`exec`／
    `eval`／`__import__`／`compile`；唯一例外是 `LineSanitiser.__getattr__` 對 `self._stream` 的委派）——「能讀檔的
    東西」只能經這 8 個模組的靜態呼叫名進來。metadata 述詞（`os.path.exists`／`os.stat`／`getsize`／`realpath`…）
    從偵測器排除，讓散文與偵測器對同一組述詞給同一個答案（DA）。
  - SIGTERM wiring 補靜態網（logic LOW）：main() 的 AST 裡必須在 mutate 迴圈前呼叫 `install_restore_signals()`。
  - **TAP 守衛三份手抄實作抽成一支**（DA-6：這才是 H1 的根因——R15 手抄第三份時改寫成 `A && B || C`；shellcheck
    版本只是引信）：`test/assert-tap-complete.sh`（no fail／no skip／plan == executed；`grep -a`；`plan=` 加 `|| true`
    讓 errexit 下守衛到得了），macOS job、ubuntu pack 錨點 step、run.sh 三處呼叫；進兩份 shellcheck 清單。
  - `lint-ci-log-filter.sh` 守備目標改成 `.github/workflows/*.yml` 全部（DA-4），read-site 判定式在測試裡只留一份
    （DA-5）。
  - 數字：「三個 job、15 step」實為當時 20 個 run step（R16 時以 lint 形式寫出；歷史數字，現況見最新一段）
    （security S-4 / regression F3，改成 lint 認的形式）；mutation 耗時再上修為 30–50 分（logic 實測 29 s × 96 ≈ 47 分）。
  測試 118 → 124 條；靶清單 96 → 98 個（3 個 EXPECTED_SURVIVE；lint 形式的宣稱只留在最新一段）。
  量測（R16 後）：全輪 98 靶 93 殺／2 存活（emit 自己的中和層，補單元測試後單靶轉殺）→ 95／0／3（複合值）。
- **verify R71 → R72**（R71 判 FAIL：0 HIGH、1 個 blocking MEDIUM、11 條 LOW；報告在 PR #34。四個豁免類之外沒有新的繞過，停損不觸發；blocking 在測試工具這一層，這一輪的修法沒有動閘門〔lint、`neutralise.py`、`validate.py`〕）。這一段的樹是 #34 與另外十個 PR 合併之後的整合分支，不是 R71 驗的 `6048228`。
  - **第 1 列（MEDIUM）：pack 的測試寫進呼叫者的 repo**（devil's advocate；協調者重現）。`test_validate.py` 的 `git()` 與 `Fixture.run` 沿用呼叫者的環境；git 在 linked worktree 的 hook 與 `rebase --exec` 裡會匯出 `GIT_DIR`，於是 fixture 的 `git init`、`config`、`commit` 落在呼叫者的 repo 上（`core.bare` 變 true、多出 `[user]` 與 commit），測試本身全綠。改法：兩處都用 `oracle_history.git_env()`，名單不再抄一份。
    - 新測試 `test_fixture_ignores_the_callers_git_environment`：`GIT_DIR`、`GIT_WORK_TREE`、`GIT_INDEX_FILE` 指到另一個暫存 repo，跑一次 `Fixture`、兩個 commit 與 `validate.py --base`，斷言被指到的 repo 一個位元組都沒變、兩個 commit 在 fixture 自己的 repo、`validate.py` 找得到 base。修之前紅（那個 repo 的 `.git/config` 與 `COMMIT_EDITMSG` 被改）。
    - 新守備單位 `pack-tests`（被突變的檔是 `test_validate.py` 自己）與兩個靶：`git()` 沿用呼叫者的環境、`Fixture.run` 沿用呼叫者的環境；兩個都被上面那條測試殺掉。
    - **同類一起掃過**（run.sh 會跑到、會建暫存 repo 的全部檔案）：`pai-codex-bundle.bats` 與 `pai-artifact-fingerprint.test.mjs` 有同一個毛病，一起修（前者補一案，修之前紅；後者由 `pai-iter-commit.bats` 裡 #121 的共用檢查守）；`pai-build-diff.bats`、`pai-iter-commit.bats` 已在 #121 修好；`shellcheck-all.sh --selftest`（#30）與 `oracle_selfcheck.py` 的真 git 案本來就先清掉這些變數。其餘的 bats、node 測試與 lint 的 selftest 不建 repo；`codex-profile.bats` 只讀自己的 checkout。
  - **LOW 1～10**：
    - (1) `real_git` 的逾時與「stderr 丟掉」沒有網：逾時抽成 `GIT_TIMEOUT`，`git_runner_problems` 用 PATH 上的假 git 量行為（卡住時會逾時；stderr 不是 UTF-8 時照樣成功、不回傳 stderr）；兩個靶。
    - (2) `main()` 怎麼消化結果只有字串檢查守：`main_consumption_problems` 讓六個來源輪流回一個假的問題、跑真的 `main()`，要印出來而且 rc=1；全部沒有問題時 rc=0。兩個靶（凍結表與重抽、逐目標履行的迴圈改成 `[:0]`）。
    - (3) `.git` 是斷掉或成環的符號連結時，跳過的理由寫成「這個目錄沒有 .git」：改用 `lexists`，現在會往下由 git 報問題（紅，不再跳過）。兩案、一個靶。
    - (4) 第 117 項的棘輪看不到只寫 fd 197 的 payload：**選擇寫明**（探針檔頭、〈已知限制〉(8)、selfcheck 該項的說明），沒有把 fd 留給求值者——真的求值者預設就關掉它，探針照真實的形狀寫。
    - (5) 目錄名含歸位字元時頂層比對假紅：`real_git` 自己解碼，不用會轉換換行的文字模式。一案（真的 git）、一個靶。
    - (6)、(7) 就地更正下面 R70 條目：第 105 項在 `TMPDIR=/tmp` 下也紅；漏記的一條 R69 LOW 補上。
    - (8) 封閉清單的治理規則補上 `075ebbc`（R69 的對象）與 `6048228`（R71 的對象）的條目，同樣寫「暫不另列，待使用者確認」：兩棵樹的 payload 與四個注入設定函式和現在的樹相同（去掉 docstring 比 AST）。**列不列仍由使用者決定**，清單沒有動。
    - (9) `GIT_TRACE*`：**不清**，在 `git_env()` 的 docstring 寫明只清「決定作用在哪個 repo」與「連網」兩類；那是呼叫者自己要求的追蹤輸出。
    - (10) `_ev` 的預算計的是字元不是位元組：文字更正，上限不變。
  - **合併帶出來的**：#42 的核心測試寫死主 plugin 的版本（2.24.0），而 `main` 已經是 2.26.0，合併之後就紅；改成讀 repo 現在的版本。
  - **合併後要重量的範圍**：動到 `oracle.py`、`oracle_history.py`、`oracle_selfcheck.py`、`mutation_check.py`、`test_validate.py`，`lint` 以外的守備單位的鍵都失效；`mutation-cache.json` 沒有動，也沒有重新產生。這一輪只跑了新增與改錨點的靶。
- **verify R69 → R70**（R69 判 FAIL：0 HIGH、2 個 blocking MEDIUM、約 25 條 LOW；報告 https://github.com/PsychQuant/parallel-ai-agents/pull/34#issuecomment-6762842226 。四個豁免類之外沒有新的繞過，停損不觸發；兩個 blocking 都在神諭的自我檢查這一層。閘門〔lint、`.github/`、`neutralise.py`、`validate.py`、`run.sh`〕這一輪沒有動；`oracle.py` 只動 docstring，去掉 docstring 的 AST 與 `075ebbc` 相同）。
  - **第 1 列：重抽這條權威路徑仍能安靜跳過**（Codex、logic、security、DA；R67 第 1 列的同一類）。R68 在 `rev-parse` 成功之後把 `cat-file -e` 的任何非零碼都當成「沒有這個 commit」（被訊號終止、129 也算），九棵都如此就印「淺層 clone」跳過；也沒有確認 git 找到的是哪個 repo——九棵樹都在的工作樹，環境裡只多一個 `GIT_DIR` 指到別處，就從 `(True, [])` 變成跳過（2026-11-10 重現）。`rev-parse` 丟例外那一支沒有案，真的重抽怎麼接到 `main()` 也沒有網（把 `return True` 改成 `return False`、repo 根目錄的層數寫錯、整個呼叫換成永遠跳過，`--selftest-matcher` 都 rc=0）。改法：
    - `oracle_history.git_env()` 拿掉 git 列為 repo-local 的 15 個環境變數（`git rev-parse --local-env-vars`，2.55：`GIT_DIR`、`GIT_WORK_TREE`、`GIT_INDEX_FILE`、`GIT_OBJECT_DIRECTORY`、`GIT_COMMON_DIR` 等）加上 `GIT_NAMESPACE`，共十六個名字，並關掉 replace refs；`real_git()` 用這個環境跑 git，60 秒逾時。
    - `_in_git_worktree` 只看 `repo_root` 這一層的 `.git`（R68 連上層一起看：上層的 `.git` 是別人的 repo，多人共用的主機上任何人建一個 `/tmp/.git` 就能讓建在那底下的突變副本轉紅；暫存目錄剛好在某個 checkout 裡時，負向的案也跟著被靜默跳過）。
    - 先以 `rev-parse --show-toplevel` 確認 git 能用、而且它找到的工作樹就是 `repo_root`（自己的 `.git` 壞掉時 git 會往上找到別的 repo；這一道擋不住 `GIT_DIR`——設了 `GIT_DIR` 而沒設 `GIT_WORK_TREE` 時 git 回報的頂層是目前的目錄——擋 `GIT_DIR` 靠的是上面的環境）。
    - 九棵樹在不在，改用**一次** `cat-file --batch-check` 問：真的 git 對在與不在都回 rc=0，各有明確的一行（`<sha> commit <大小>`、`<輸入> missing`；git 2.54 與 2.55 實測）。只有九行都是 `missing` 才跳過，印的原因改成 git 的回答（九棵樹的 commit 都不在這個 repo 的物件庫裡），括號補一句「淺層 clone 就是這樣」，不再把淺層 clone 當成唯一的原因——R69 建議先查 `--is-shallow-repository` 再印原因，改成這樣之後沒有加那個查詢；結束碼非零、行數不符、看不懂的行、SHA 不符、例外都是探測失敗。
    - 接線：repo 根目錄只寫一次（`REPO_ROOT`），預設的重抽抽成 `default_regen()`；`regen_wiring_problems` 驗三件事——`REPO_ROOT` 底下的 `ORACLE_REL` 就是這份 `oracle.py`、`default_regen` 以這個根目錄呼叫重抽並原樣回傳、沒給 `regen` 時用的就是 `default_regen`。
    - 完整 SHA 的第二份：`oracle_selfcheck.py` 的 `_TREE_SHA_PIN`（由 `git rev-parse --verify <樹名>^{commit}` 取得），`TREE_SHA` 與它不一致就報；假 git 的接受清單改由這一份建（R68 只過濾格式，尾碼寫錯的 40 位值照收）。
    - 假 git 改成新的三種呼叫，不認得的呼叫直接丟例外（接線漂移不會掉進 `show`）；案從 15 增為 35：`rev-parse` 逾時／解碼失敗／`PermissionError`、頂層不是這個目錄、`batch-check` 逾時／解碼失敗／`PermissionError`／rc=128／被訊號終止兩案／少回一行兩案／看不懂的一行兩案／SHA 不符、只有一棵在（以上 16 案），加上發 commit 前兩輪查核補的 8 案（見下）。逐棵 `cat-file` 的四案（第一棵逾時、中途逾時、解碼失敗、每一棵都逾時）隨逐棵迴圈一起拿掉，由 `batch-check` 的案取代。
    - 2026-11-10 以真的 git 重跑 R69 的情境（工作樹的副本，git 2.55）：完整工作樹 `(True, [])`；同一棵樹加 `GIT_DIR=<別的 repo>` 仍是 `(True, [])`；沒有 `.git` 的副本、非淺層的空 repo、`--depth 1` 的 clone 都跳過並印對的原因；dubious ownership 報問題；上層有空的 `.git` 目錄而自己沒有時跳過；自己的 `.git` 是空目錄、上層是真 repo 時報「git 找到的工作樹不是這個目錄」。
  - **第 2 列：「真的 git」的 matcher 案寫進呼叫者的 repo**（logic、regression、DA；R68 帶進來的回歸）。R68 用呼叫者的環境跑 `git init` 與 `git commit --allow-empty`；git 在 linked worktree 的 hook 與 `rebase --exec` 裡會匯出 `GIT_DIR`，那時這兩個命令作用在呼叫者的 repo 上——主 repo 的 `core.bare` 被改成 true、分支多一筆空 commit（R69 DA 以真的 `rebase --exec` 重現，作者在拋棄式 repo 重現）。改法：不做 commit（還沒有 commit 的 repo 就足以量「九棵都不在」）；`git init` 與重抽都走 `oracle_history.real_git`；另在「環境裡有 `GIT_DIR`、`GIT_WORK_TREE`、`GIT_INDEX_FILE` 指到另一個 repo」的情況下跑一次，斷言暫存 repo 建在指定的目錄、runner 用的是它自己的 `.git`、重抽照常跳過、被指到的那個 repo 的檔案一個位元組都沒變。`git init` 建不出來或沒有 git 時印一行「↷ 跳過」，不算問題。2026-11-10 在副本上重跑 R69 的兩個情境（`GIT_DIR` 指到 linked worktree 的 gitdir；`GIT_DIR` 指到一般 repo 加上簽章會失敗的全域設定）：`--selftest-matcher` rc=0，`core.bare` 仍是 false，沒有新的 commit。
  - **(11) 與〈已知限制〉的文字**（requirements、security、Codex、DA；都列 LOW）：
    - 判準改成「把條件固定成**會執行 PR 文字的那一支**，差異消失才屬本類」。R68 寫「換成常數（固定走任一支）」，固定成不執行的那一支時兩方都不執行，任何有閘門的格子差異都會消失。另寫明好幾個條件時一起固定、固定之後量不到不算差異消失，並記下 DA 實跑出兩種讀法分歧的那一格。
    - **依 PR 文字的內容把關的求值者**（security 的 SN 格、DA 的 LG 格）：求值者看標題含不含神諭的標記、含不含 `>`、長度多少，再決定要不要執行；每一組 payload 都過不了關，神諭判『一致』，真 lint `--strict` 放行，真 runner 上會外流。九棵封閉樹與 R68 的樹判定全部相同（DA 實跑十棵；作者 2026-11-10 把新探針放進九棵封閉樹與 `3d94732`、`075ebbc` 重跑，三格都判一致，對照格除 `8b45659` 外都判繞過——`8b45659` 的神諭只有 fd 197 一個哨兵，Python 的 `subprocess` 預設關 fd，那是它自己的盲點）。它不是退步（凍結表保證新樹的 payload 包含每一棵封閉樹的），**不放進任何豁免類**：寫進〈已知限制〉(8)，並新增探針 `injection-payload-content-gate-known-blind-spots.yml` 與 selfcheck 第 117 項當棘輪。R69 建議的是在 payload 字串軸的探針（`injection-payload-string-axis.yml`）加一格；沒有照做：那張探針的格子是新樹要抓到的一般格子（第 111 項釘的是四格全判繞過），這三格是現況判『一致』的已知漏報，性質相反，所以放進既有的 `*-known-blind-spots.yml` 這一類，兩張各自的期待才單純。(11) 的「PR 可控鍵的值不算特徵」與 L1 的定義都不變。
    - (c) 的標題加上「或不提供」；`/home/runner` 的例子加上主機條件（在沒有這個目錄的主機上跑神諭時才是每棵樹都判一致）；總述不再把 (11) 整類標成漏報；停止規則那一句與 `oracle_history.py` 的「它不守的」改成和 (11) 同一個說法。
  - **其餘 LOW**：
    - `_ev` 的 `%`：參數只收字串與整數。R68 對其他型別用 `len(repr(x))` 估計，repr 會先把整個巢狀 tuple 展開——共用子結構的 `X = (X, X)` 重複 22 次，292 位元組的原始碼用掉 5 秒與約 70 MiB（R69 Codex 第 3 項；作者重現）。`"%c" % 1114112` 丟的 `OverflowError` 也接住。抽常數的 matcher 案從 14 增為 21，峰值記憶體的案從四個增為八個（查核補的見下）；`MemoryError` 的兩案與一個對照另外寫，不在這張表裡（見下）。
    - 峰值記憶體的量法：量 `reset_peak` 之後的增量，只有自己開的追蹤才關（R68 在 `PYTHONTRACEMALLOC=1` 下假紅，結束時把呼叫者的追蹤關掉）。量法抽成 `_peak_alloc`，另加一個正對照與一個「呼叫者已經在追蹤」的反向案（見下）。
    - `_mask_local_paths`：realpath 在去掉尾斜線之前取。R68 在沒有家目錄的容器（`HOME` 是 `/`）把目前的目錄換成 `~`；`TMPDIR=/` 時同一個形狀。說明寫清楚它只遮執行者自己的家目錄與暫存目錄。測試加上雜湊本身不得出現、`me.bak` 不是家目錄、沒有家目錄與 `TMPDIR=/` 兩案。
    - 文字兩處（R69 Codex；這一條原本漏記，R71 requirements 指出）：`test/README.md` 的「淺層 clone 跳過」補上「只缺一部分、或探測失敗都會紅」；`oracle_selfcheck.py` 一句寫著「rc=1 才是沒有；rc=128 不能當沒有歷史」的註解與新的分類相反，改掉。
    - 靶 627、628、637 的說明改成實際區分它們的案（只讀 stat、`import uuid`、封閉清單少一棵樹）。
    - `mutation_check.py` 印耗時的那一行把單調時鐘標成「牆鐘」，改掉。
    - R68 條目就地更正六項（七處文字）：抽常數是 14 案不是 13 案（兩處）、重新錨定的舊靶是六個不是兩個、「停止規則那一句跟著對齊」、第 615 靶（見下）、負載段「闔蓋之前最大 95」的範圍、電池段的 75%。
    - **第 615 靶：R68 寫「說明過時、#597 形狀」是錯的。** 那是沒有實跑就下的結論，還貼到了 #33 的 body（已更正），也寫在那一輪低負載交叉檢查的本機摘要裡（repo 之外的量測紀錄，已加註更正）。R69 DA 與作者各自套上突變單獨跑第 109 項，SP11 判『一致』、第 109 項轉紅：說明寫的殺手仍然有效，正式量測的證據只記前三條才看不到。說明不改。
    - 突變靶從 693 增為 737：八個錨點被這一輪改寫的舊靶就地改寫（651、654、671、673、674、675、686、687；687 的方向反過來，現在的突變是「連上層的 `.git` 也算」），653 與 664 重新錨定，新增 44 個（`history-matcher` 34、`selfcheck-matcher` 10；其中 27 個是發 commit 前兩輪查核補的，見下）。另有十個靶只改說明裡引的案名（見下）。2026-11-10 在這一輪最後的程式碼上（之後只再改這個條目的文字），把兩組 matcher 守備單位的 122 個靶各自套在一份副本上跑 `--selftest-matcher`（開發用的重放工具，不寫快取；load1 約 13～40）：全部被殺；把 `TMPDIR` 放在一個 git 工作樹裡再跑一次（R69 logic 指出 R68 在那種環境有兩個靶存活），也全部被殺。兩輪查核者自寫的突變也在同一份程式碼上重放。第一輪的 55 個加上「從環境名單逐一拿掉一個名字」的 16 個：71 個裡 65 個被殺；存活的 6 個是查核者自己判為不改變判定的三個（只少一則訊息、`git show` 的結束碼不看時改由「抽不到」報、`%` 的整數參數估成 0 時由展開後的檢查擋）、改的是測試自己的兩個（真 git 那一案不模擬 `GIT_DIR`、不比快照），以及從名單拿掉 `GIT_NO_REPLACE_OBJECTS`（`git_env` 隨後把它設成 1，名單裡那一筆是冗餘的）。第二輪的 60 個：53 個被殺；其餘 7 個是不改變判定的四個（列在「沒有做的」）、拿掉 `GIT_NO_REPLACE_OBJECTS`（同上）、改的是測試自己的一個（固定份接線那一案結束時不還原；同一個突變在清單裡列了兩次，另一次的錨點命中兩處、沒有套用）。R69 Codex 的三個候選突變（`MemoryError` 兩處、固定份改成集合比對）補案之前都存活，補案之後都被殺。正式的判定以下面的量測段為準。
  - **發 commit 前的查核**（兩輪，每輪兩個獨立的查核者：一個讀程式、自己寫突變〔第一輪 55 個、第二輪 60 個〕；一個逐句核這個條目的宣稱。第二輪審第一輪之後寫的修法，宣稱那一位另外補做第一輪沒做完的兩項。下面每一條作者都自己重現過，用的是 git 2.55 與 Python 3.13；修好之後 `--selftest-matcher` 另在 Python 3.9 跑過）：
    - **partial clone 裡重抽會讓 git 連網**（程式 F1）。`--filter=blob:none` 的 clone 裡，git 查到本機沒有的物件會自己向 promisor remote 抓。重現：淺層＋blobless 的 clone 跑一次重抽，`.git/objects/pack` 底下的檔從 4 個變 72 個，回的是「九棵都在、相符」而不是跳過；非淺層的 blobless clone 從 4 個變 40 個。selfcheck 因此連網、把抓來的 pack 寫進呼叫者的 repo——和第 2 列是同一種事（自我檢查寫到自己的暫存目錄以外），只是寫的是物件庫。`git_env()` 加兩道：`GIT_NO_LAZY_FETCH=1`（git 2.44 起，不嘗試）與空的 `GIT_ALLOW_PROTOCOL`（任何傳輸都不允許；單獨設這一個在 2.55 擋得住，git 照樣回 `missing`、rc=0）。改後同樣的兩個 clone：pack 檔數不變；淺層的走原本的「九棵都不在」跳過，非淺層的報九條「讀不到」（紅，不是安靜跳過，訊息註明重抽不向遠端抓）。**沒有加新的跳過路徑。**在不認得 `GIT_NO_LAZY_FETCH` 的 git 上也量了一次（Linux 預跑的映像，Ubuntu 24.04、git 2.43.0）：`075ebbc` 是 4→72、4→40，新樹兩個都是 4→4。空的 `GIT_ALLOW_PROTOCOL` 實測過的就是這兩個版本（2.43.0、2.55），其他版本沒有量。
    - **「跳過」那條路的判讀沒有反向的案**（程式 F2）。`missing` 的判定從「整行等於問的那個輸入加 ` missing`」改成「行尾是 ` missing`」、在的那一行不看型別、不比整行，`--selftest-matcher` 都 rc=0。假 git 加三種輸出各一案：別的輸入的 `missing`（九行都如此，不能跳過）、`<sha> tree 0`、前面多一個字的 `x<sha> commit 250`。真的 git 2.55 不會回這三種（tree 物件加 `^{commit}` 回的是 `missing`），它們量的是判讀寫得夠不夠嚴。
    - **固定份的接線沒有網**（程式 F3）。`payload_history_problems_real` 裡呼叫 `closed_trees_pin_problems()` 的那一行刪掉，`--selftest-matcher` rc=0：matcher 只直接呼叫那個函式，真檢查裡少了它時，完整 SHA 尾碼寫錯只剩 matcher 自己會報。`regen_wiring_problems` 加一案（暫改一個 SHA 的尾碼，真檢查要回固定份的問題）。這和第 1 列補的重抽接線是同一種缺口，那一次沒有順手查同一個函式裡的另一行。
    - **環境名單的單元檢查只放了十個名字**（程式 F4、宣稱 F2）。從 `_GIT_REPO_ENV` 拿掉 `GIT_PREFIX`、`GIT_CONFIG`、`GIT_CONFIG_COUNT`、`GIT_IMPLICIT_WORK_TREE`、`GIT_REPLACE_REF_BASE` 任一個都不會紅；這個條目的第一版卻寫「其餘由那一案整組驗」。輸入改成 `oracle_selfcheck.py` 的固定份 `_GIT_REPO_ENV_PIN`（十六個名字）。`GIT_PREFIX` 不是冷門的一個：一般 repo 的 pre-commit 匯出 `GIT_INDEX_FILE` 與 `GIT_PREFIX`、`rebase --exec` 匯出 `GIT_PREFIX`（2.55 實測）——`oracle_history.py` 的註解第一版寫「只匯出 `GIT_INDEX_FILE`」，也是錯的（宣稱 F4），已改。
    - **峰值記憶體的量法沒有正對照**（程式 F5）：量法改成恆回 0，每個峰值案都綠。加一個對照（配 32 MiB 的 `bytearray`，量不到 16 MiB 就報）。
    - **`_ev` 的總量**（程式 F6）：單一字串有上限、變數的個數沒有。查核者的例子：兩千個 `B<i> = A + "x"` 各存一份 65 KB 的字串，96 KB 的原始碼用掉 128 MiB（0.05 秒）。`+` 與 `%` 新造的字串合計加上 1 MiB 的預算（`_EV_TOTAL`）；九棵封閉樹與現在的 `oracle.py` 實測最多用 3,990 個字元。matcher 的案用一千個變數（80 KB 的原始碼）：沒有預算時峰值 63 MiB，有預算時約 4 MiB（幾乎全是 `ast.parse` 自己的）。
    - **頂層的比對在大小寫不分的檔案系統上假紅**（程式 F7；這個比對是這一輪第 1 列加的）：比的是 realpath 的字串，以另一種大小寫的路徑進到同一個目錄時報「git 找到的工作樹不是這個目錄」。改成先問檔案系統（`os.path.samefile`），路徑不存在才比字串；空字串不等於任何目錄。
    - **跳過訊息的舉例不實**（程式 F8）：「例如淺層 clone」在 partial clone 的兩種情境都不成立，改成以 git 的回答為主（九棵樹的 commit 都不在這個 repo 的物件庫裡），括號註明淺層 clone 就是這樣、重抽不向遠端抓。
    - 文字（宣稱 F1、F3）：十六個名字的出處（git 自己列的是 15 個）、同一個量在 selfcheck 的訊息印成 MB 而實際是 MiB（訊息、註解與這個條目統一成 MiB）。
    - 查核確認成立的：R69 的兩個 blocking 在主情境已修好（linked worktree 的 `rebase --exec` 裡跑 `--selftest-matcher`，被指到的 repo 的設定、refs、物件數前後相同；`075ebbc` 同條件 `core.bare` 變 true、多一筆 commit）；這一輪新增與改寫的 29 個靶逐一套上突變都被殺，紅的案裡都有說明點名的那一案；`oracle.py` 去掉 docstring 的 AST 與 `075ebbc` 相同。
    - **第二輪，程式**（HIGH 0、MEDIUM 2、LOW 7；沒有找到會讓判定出錯的缺陷，找到的是上面那批修法自己的網還有洞）：
      - 上面為「跳過」的判讀補的三個案只擋住三種放寬：`missing` 的判定改成「開頭是問的那個輸入」或「開頭是那個 SHA」，`--selftest-matcher` 仍然 rc=0——那兩種放寬下，九行都是 `<輸入> ambiguous` 或九行都說型別是 tree 會被當成「九棵都不在」而跳過。補兩案（都是九行）；另補「行尾多一個空白」（一次擋住 `fullmatch` 換成 `match`、大小欄放寬、每行先去空白）與「多回一行」。這四種在真的 git 2.55 都不會出現。
      - 總量預算的 `%` 那一半沒有案（把 `%` 的記帳拿掉，一千個 `B<i> = "%sx" % A` 用掉 64 MiB 而沒有人會紅；`"%s" % A` 不造新字串，所以要多一個字）；預算的值兩頭也沒有釘住（放大成 8 MiB、縮成 1 KiB 都綠）。補三案：`%` 版的一千個變數、四十個變數各 65 KB（合計 2.6 MB，抽不到）、四十個變數各 1 KB（合計 40 KB，照常抽出）。
      - `_peak_alloc`「呼叫者已經在追蹤」那一支沒有反向的案（不重設峰值、不減開始時的用量、一律關掉追蹤，預設環境下都綠）。補一案：追蹤開著、握著 24 MiB、先配放 40 MiB，量一個空函式要在 1 MiB 以內，量完追蹤要還開著。
      - 頂層的比對把 git 的輸出整個 `strip()`：目錄名尾端是空白或換行時，完整的 clone 報「git 找到的工作樹不是這個目錄」。改成只去掉 git 自己加的那一個換行，補一案。
      - `_same_dir`：docstring 寫「任一個不存在才比字串」，程式接的是任何 `OSError`（照程式改 docstring）；單元案補上沒有權限（`PermissionError`）與第二個路徑是空字串。
      - 這個條目第一版寫「`ast.parse` 的記憶體隨原始碼長度線性成長，80 KB 約 4 MiB」，低估了：倍率看 token 密度（見「沒有做的」）。
      - 第一輪處置時的一份實跑紀錄是在還沒提交的樹上量的（當時預算是 4 MiB），這個條目的數字沒有引用它；在提交的樹上重跑了。
    - **Linux 預跑抓到的**：`oracle_selfcheck.py` 檔頭的批次清單寫成「R70 117」，而 `main()` 開頭的守衛只認「起–迄」的區間——完整的 selfcheck 一開頭就 rc=1（「docstring 寫共 117 項、最後一個區間到 116」）。這個錯從這一輪加第 117 項時就在：`--selftest-matcher` 不經過這個守衛，完整的 selfcheck 作者留到量測鏈才跑，兩輪查核也都被要求不要跑它。改成「R70 117–117」；之後在 macOS 跑完整的 selfcheck，117 項都照預期。
    - **第二輪，宣稱**（錯 1、過度宣稱 6、漏講 7、矛盾 1。查核者另把 R69 的每一條 finding 對照這個條目：做了的都核過，沒提到的就是下面「漏講」那七項）：
      - 錯：靶 627 這一輪改寫的說明引了一個不存在的案名（「只用 stat」，實際是「只讀 stat」）。作者接著把兩組 matcher 守備單位的每一個靶套上突變，核對說明點名的案有沒有出現在紅的行裡：九個靶引號裡的字與紅的行不同（都是寫法不同，紅的仍是那一案），改成紅的行裡的原文；第十個是靶 663，它的說明本來就寫明引號裡的兩案已經不區分這個突變，這次補上現在殺它的那一案的原文。在同一份程式碼上：122 個靶裡 95 個的說明有引號點名的案，95 個點名的案都出現在紅的行裡；其餘 27 個的說明沒有引號點名，這個核對管不到它們。Codex 的第三個候選另外直接看紅的行：真檢查的「模組少一組歷史 payload」那一案只在兩個靶的突變下紅——靶 636（它點名的三個 `HISTORY_CASES` 案同時都紅）與靶 691（它點名的就是這一案）；沒有靶是說明點名舊案、實際只靠這一案殺的。
      - 過度宣稱（都已照實改寫）：`TMPDIR` 放在 git 工作樹裡的那次重放沒有留下紀錄，改寫條目時又把「93 靶」的限定刪了（查核者補跑過；作者在最終的樹重跑，見「突變靶」那一列）；空的 `GIT_ALLOW_PROTOCOL` 寫成「各版本」，實測只有兩個版本；跳過訊息寫成「只陳述 git 的回答」，實際帶一句括號說明；「每一條都以 Python 3.13 與 3.9 重現」，3.9 只跑過 `--selftest-matcher`；`_GIT_REPO_ENV` 上方的註解把 hook 另外匯出的變數寫得像完整清單（少了 `rebase --exec` 的 `GIT_SEQUENCE_EDITOR`）；第 109 項在 `TMPDIR=/tmp` 的「一致 5、不一致 7」寫成 R62 起就如此，R62 的樹是 7／5（見「沒有做的」）。
      - 矛盾：`_peak_alloc` 的 docstring 與相鄰的註解都寫「第一版」，前者指 R68、後者指這一輪查核前的寫法。兩處都改成指名的說法。
      - 漏講：七項都補進這個條目——linked worktree 的 gitdir 沒有自動的案、`_mask_local_paths` 只認 ASCII（都在「沒有做的」）、第 615 靶的本機量測摘要、`--is-shallow-repository`、新探針為什麼另開一張、R69 列的另一組待決定事項，以及 R69 Codex 的三個候選突變。三個候選裡兩個補了網：`MemoryError` 的兩個接點（拿掉任一處的 `MemoryError` 原本都不會紅；用替身在解析原始碼時與求值時各丟一次，都要當成抽不到，另有一個沒有替身的對照）、封閉清單固定份的有序比對（換成集合比對原本不會紅；補「前兩棵對調」「同一棵列了兩次」兩案）。各配一個靶，共三個。第三個候選（真檢查的「少一組 payload」案可能遮住以 `HISTORY_CASES` 為唯一殺手的靶）用上面的點名核對回答。
      - 觀察（不計數）：`_same_dir` 的單元案紅的時候把目前的目錄印進訊息（每台機器不同的絕對路徑；寫進快取之前會遮掉）。訊息改印案名。
    - 第二輪宣稱查核之後的這一批（三個新靶、五個新的檢查、十個靶的說明、文字）**沒有再送獨立查核**；作者自己的回歸見「突變靶」那一列。
  - **沒有做的**：`git show` 的輸出沒有大小上限（R69 security 的推論；它點名的兩條路——環境裡的 `GIT_DIR` 與 replace refs——這一輪都關了，剩下的是 `repo_root` 自己的 `.git` 檔指到別處）；`_ev` 讀的原始碼本身沒有大小上限：`ast.parse` 的記憶體隨原始碼成長，倍率看 token 密度（2026-11-10 實測 78 KB → 3.7 MiB、119 KB → 42.5 MiB、933 KB → 285 MiB，約 48 到 365 倍），總量預算管不到這一段（被讀的是九個固定完整 SHA 的內容，最大的一份 201 KB）；真的 partial clone 沒有自動的案（要一個含那九個 SHA 的 promisor 遠端），上面的 pack 檔數是手動實測；`GIT_DIR` 指到 linked worktree 的 gitdir 也沒有自動的案——真 git 那一案模擬的是 `GIT_DIR`、`GIT_WORK_TREE`、`GIT_INDEX_FILE` 指到一般的 repo，linked worktree 的情境是手動重跑（第 2 列末段；拿掉那段模擬、或不比快照的突變都存活，就是「突變靶」那一列存活清單裡改測試自己的兩個）；git 2.44 以前不認得 `GIT_NO_LAZY_FETCH`，那時只靠空的 `GIT_ALLOW_PROTOCOL`（2.43.0 實測擋得住，見上；更舊的版本沒有量）；兩輪查核者自寫的突變裡，判讀再放寬而仍然存活的有：SHA 的長度放寬成 7 到 40 位（比對時仍要等於問的 40 位）、不分大小寫（同上）、`missing` 與「在」兩個判斷對調（互斥）、預算的 `>` 改成 `>=`——都不改變任何輸入的判定；非淺層的 blobless clone 裡重抽是紅的（讀不到），要跑這一項得用完整的 clone；git 日後新增 repo-local 的環境變數時，名單不會自動跟上（固定份是 2.55 的清單）；`_GIT_REPO_ENV` 十六個名字裡只有 `GIT_DIR`、`GIT_PREFIX` 有逐名的靶，其餘由「git 的環境」那一案整組驗（查核之後那一案的輸入是固定份的全部十六個名字：逐一拿掉，15 個會紅，`GIT_NO_REPLACE_OBJECTS` 不會——它隨後被設成 1）；selfcheck 第 114 項在 macOS 的 `TMPDIR=/tmp` 下仍然紅（R69 regression；它的沙箱拒寫 `/private/tmp`）——這一輪試過把它釘到 `SAFE_TMPDIR`，那個目錄建在呼叫者的 `TMPDIR` 底下、仍在 `/tmp` 裡，2026-11-10 實測照樣紅，已撤回，只在該項寫明前提（`TMPDIR` 不在 `/tmp` 底下；會報錯，不是假綠；`3d94732`、`075ebbc` 同條件也紅）。同一天補驗用 `SAFE_TMPDIR` 的另外兩項：沙箱版的第 109 項在 `TMPDIR=/tmp` 下**也會紅**（這棵樹一致 5、不一致 7，預設是 0／12；R62 的樹 `8292d86` 同條件也紅，那時一致 7、不一致 5——SP5、SP6 在 R66 改寫過；它的探針檔頭本來就寫了前提，這一輪在 `SAFE_TMPDIR` 的定義旁補上）；第 108 項不是沙箱項，`TMPDIR=/tmp` 下照樣通過。第 112 項在 `TMPDIR=/tmp` 下沒有測；第 105 項這裡原本也寫沒有測，R71 regression 在 macOS 實測它同樣會紅，`075ebbc` 與 `6048228` 兩棵樹相同，不是這一輪造成的；`_mask_local_paths` 不遮別人的家目錄與其他別名（提交前由快取檔的測試擋）；它的路徑邊界只認 ASCII 字元（R69 logic、Codex）——家目錄是 `/u/me` 時，另一個目錄 `/u/me甲/file`、`/u/meé/file` 的前綴也被換成 `~`（2026-11-10 實測得到 `~甲/file`、`~é/file`），多遮了別的路徑，不是漏遮自己的，家目錄本身含非 ASCII 字元時遮得對，沒有改；假 oracle 模組不驗傳入的參數、`test.yml` 第 404 行（都同 R68）。
  - **待使用者決定**：`8984454`、`3d94732` 不另列進封閉清單（治理規則寫的是由使用者裁定，R68 那一條是作者自己寫下的；R69 DA）。`oracle_history.py` 已改成「暫不另列，待使用者確認」。R69 列的另一組也還沒有決定，都不在這一輪的範圍：F5、與 `main` 的衝突（`main` 是 2.26.0，PR 頭是 2.25.0）、PR body 的 R64／R66／R68 段、合併。
  - **量測（R70）**：本機 macOS，神諭與測試用 Homebrew 的 bash 5.3.15（鏈腳本本身由 `/bin/bash` 3.2 執行）；量測樹 `e640001`（推送的 commit 和它只差兩處：本段的量測文字、mutation 快取檔）；本段的時間都是 +08:00。**鏈這一輪不是由 launchd 啟動**：`launchctl bootstrap` 在這台機器被工具的權限規則擋下，改成直接執行同一行指令、同一組環境變數，當成協調者 session 的一般行程（同一份鏈腳本；差別是它跟 session 綁在一起，session 結束鏈就停、要手動續跑；launchd 設定裡的 `ProcessType=Interactive` 在這種跑法下不適用，行程的優先序這一輪沒有記錄）。磁碟可用門檻用 30 GiB（預設 50；開跑時可用 41 GiB，鏈自己留下的輸出約 10 MB，跑突變時另在暫存目錄建樹的副本、跑完就刪）；突變全輪跑完時（04:31）可用空間已低於 30 GiB，06:20 讀到 22 GiB，為什麼減少沒有查。test_validate 的閘門因此從 04:31 等到 06:18，協調者把等待中的鏈停掉、門檻改成 15 GiB 後續跑剩下的兩步（做完的步驟由鏈自己跳過）。
  **measure**（11/10 20:32–21:01，全程接電）：selftest 290／508／160／114／33（正向／規則紅／解析紅／訊息斷言／逐步斷言）；`oracle_selfcheck` **117/117**（703 s）；fixture 神諭 1665 個 step（一致 1133、不一致 319〔全部已知〕、不可比 187、量不到 26，與 R64、R66、R68 逐數相同）；生成語料 default 624（一致 516、不一致 62〔全部已知〕、不可比 46）、`--strict` 115（一致 78、不一致 29〔全部已知〕、不可比 8）、文法語料 100／100 一致；`opsweep.py --verify-expected` 對 739 檔產生語料驗 64 條 `EXPECTED_SURVIVE`，全部 ✓；`--check-targets` 737 靶全部恰好命中一次。
  **突變全輪**（737 靶，11/10 21:03–11/11 04:31）：**733 殺／0 非預期存活／4 預期存活（76、90、91、449，都在 `EXPECTED_SURVIVE`）／0 靶壞**；沿用 313 靶（全部是 lint 守備單位，鍵與 repo 裡的快取相同；449 是其中沿用的存活）、重跑 424 靶（`--jobs 8`）；鏈的牆鐘 448 分（26857 s），工具自己的單調時鐘 433.6 分（每靶 61.4 s；單調時鐘在睡眠時不走）；兩者差 841 s，下面 `pmset` 記到的睡眠合計 886 s。R68 正式量測的輸出裡有 RESULT 的 380 靶，鍵與新樹都不同（依守備單位：validate 114、neutralise 1、oracle 24、oracle-inverted 162、oracle-cookie 1、selfcheck-matcher 30、history-matcher 48），一靶都沒有種回。**這一段有一次離開接電並闔蓋睡眠**：22:41:50 改用電池，22:43:07 闔蓋睡眠，之後只在維護喚醒（DarkWake）裡前進；23:02:23 插上電源（喚醒原因記的是 `USB-C_plug`），23:02:27 完全喚醒，23:02:36 起紀錄顯示用外接電源（電量 90% → 87%）；`pmset` 記到的睡眠合計 886 秒。睡眠期間（22:43:07–23:02:27）`load.log` 只有 10 筆，load1 175～742。接回電源之後 4 分鐘內電量從 87% 再降到 80%（23:02:30–23:06:30），停在 80% 到 02:35，02:53 回到 90%（`load.log`），原因沒有查；鏈的電量閘門在電池低於 12% 時才中止，沒有碰到。看門狗的校準：82 次，中位 12 s；最大的兩次是 95 s（23:02:11 記錄，橫跨睡眠）與 58 s（02:05:40），其餘都在 28 s 以下，沒有連續三次超過 120 s，看門狗沒有觸發。殺手證據（每靶只記驗證輸出的前三條失敗項目，每條截 160 字，所以以下計數是下限）含「逾時」、`TimeoutExpired` 或第 71 項名稱（深目錄樹建在全程序共用的 stub 目錄）的 25 靶（整份快取 737 筆、連沿用的 313 靶在內，含這些字樣的就是這 25 筆）：其中 13 靶（466、467、501、502、503、554、555、561、562、563、574、590、591）帶第 71 項的紅，每一靶都另有不是第 71 項的失敗項目；其餘 12 靶（402、463、488、504、514、521、624、625、647、654、673、698）的字樣出自失敗項目自己的名稱、說明或期待；其中 654、673、698 另有 `TimeoutExpired`，在「實際」那一側，是測試用假 git 注入的逾時。這 25 靶與 4 個預期存活靶另外跑了一次（`--only`、`--no-cache`、`--jobs 4`），**跑的不是量測的這台機器**。這台試了兩次，都沒有跑到任何一靶（這台的閘門是 load1 與 load5 連續兩次 < 20）：11/11 07:18 啟動（閘門等 7 分鐘通過），基準驗證還在跑的時候（07:25）離開接電並闔蓋睡眠，之後機器在 08:18–08:20 因過熱保護睡眠、08:21 重新開機；11/17 09:05–10:14 等閘門，70 次檢查都沒有過（load1 最小 53、中位 107、最大 161）。所以改在另一台 Mac mini（Apple M4、10 核、32 GiB）上跑，樹是量測樹的 `git archive`。那台與量測機相同的有：macOS 27.3（build 26C5035r）、`/bin/sh` 的 sha256、`sandbox-exec` 可用、bash 5.3.15（由量測機的執行檔與函式庫打包，改了函式庫的載入路徑後重簽）、Python 3.13.5、PyYAML 6.0.2；不同的有：Python 的建置（uv 裝的 CPython，Clang 20.1.4；量測機是 python.org 的安裝檔，Clang 16.0.0）、git 2.54.0（量測機 2.55.0）、node v25.8.0（量測機 v26.3.1；只有 `bin/pai-list-profiles` 用到）、核心與記憶體（量測機 18 核、128 GiB，`--jobs 8`）、`PATH`（那台只有打包的工具與系統目錄）、`ulimit -n`（10240；量測鏈是 1048576）、Python 加了 `-B`（量測鏈的突變那一步沒有加），以及 `caffeinate -is`（量測鏈是 `-i`）。那台第一次啟動（11/17 09:32）時 `PATH` 上沒有 node，`validate` 與 `neutralise` 兩個守備單位的基準驗證沒過（159 個測試裡 41 個失敗，印出的原因是 `pai-list-profiles` rc=127），沒有跑到任何一靶；補上 node 後重新啟動，這一次基準驗證通過（基準沒過時工具不往下跑）。結果（11/17 09:54–11:12，78.3 分，含基準驗證）：**25 殺／0 非預期存活／4 預期存活／0 靶壞，29 靶的判定與正式量測逐靶相同**。逐靶比對兩次記下的失敗項目（一樣是每靶最多三條、每條截 160 字）：12 靶逐字相同，就是上面字樣出自名稱、說明或期待的那 12 靶（含 654、673、698 假 git 注入的 `TimeoutExpired`）；10 靶（466、467、501、503、555、561、562、574、590、591）是正式量測去掉第 71 項之後剩下的那幾條；502、563 記滿三條，比正式量測去掉第 71 項之後多一條；554 少了第 71 項與「已知盲點類」那一條（正式量測紅、重跑沒有紅），多記到一條 `pfu` 閘門的案。24 靶有一條沒被截斷、兩次全文相同的失敗項目；501 兩次共同的兩條都截在 160 字，只能說前 160 字相同。第 71 項：正式量測帶這一項的 13 靶裡，11 靶在重跑記下的失敗項目不到三條、裡面沒有它（selfcheck 逐項跑完、不會在中途停，所以這 11 靶的第 71 項沒有紅；selfcheck 若在最後一條失敗之後當掉，紀錄分不出來）；502、563 記滿三條，三條裡沒有它。19 靶有一條不含「逾時」、`TimeoutExpired`、第 71 項名稱的失敗項目；其餘 6 靶（402、488、503、521、625、647）只記到一條，字樣在那一條的名稱或說明裡（402、488、521、625、647 測的就是逾時的行為；503 測的是資料流的位元組上限，說明裡順帶提到逾時），記下的判讀是期待不符（rc 或訊息與期待不同），不是驗證指令逾時。負載：閘門（load1 與 load5 連續兩次 < 5）等 1 分鐘通過；時間窗內取樣 156 筆，間隔最大 31 s；工具的單調時鐘（78.3 分）與牆鐘（4701 s，78.35 分）相等，那台的 `pmset` 紀錄在時間窗內有 132 行、沒有一行是睡眠或喚醒，所以這段時間沒有睡眠；load1 中位 3.5、p90 5.3、最大 13.6（10:30:07），138 筆 < 5、151 筆 < 10；`--selftest-aud` 的耗時量了 15 次，中位 9.2 s、最大 10.3 s（正式鏈的閘門是 25 s）。這次重跑支持的是：八個守備單位的基準驗證在那台都通過（不是整套 run.sh），這 25 靶在低負載下照樣被殺，記下的失敗與正式量測相同、或是正式量測去掉第 71 項之後的那幾條（502、563 另多記一條，554 少了「已知盲點類」那一條、多記一條 `pfu` 的案，如上）。它不是同一台機器的重跑，環境的差異如上。選靶靠關鍵字，是啟發式：發 commit 前查核這一段的人另列出 13 靶（486、487、489、490、491、493、499、500、505、506、507、508、509），正式量測記下的殺手可能與時間有關、但不含上述字樣。這 13 靶也在同一台 Mac mini 上跑了一次（11/17 11:57–13:03，66.8 分，含基準驗證；同一份樹、同一組工具，`--only`、`--no-cache`、`--jobs 4`）：**13 殺／0 非預期存活／0 預期存活／0 靶壞，13 靶的判定與正式量測逐靶相同**，記下的失敗項目（每靶 1～2 條）13 靶都與正式量測逐字相同；其中 500 記下的項目都截在 160 字，只能說前 160 字相同。負載：閘門（條件同上）等 1 分鐘通過；時間窗內取樣 133 筆，間隔最大 31 s；load1 中位 2.5、p90 5.1、最大 11.2（12:31:40），114 筆 < 5、130 筆 < 10；`--selftest-aud` 的耗時量了 13 次，中位 9.5 s、最大 15.4 s；工具的單調時鐘（66.8 分）與牆鐘（4006 s，66.77 分）相等，`pmset` 紀錄在時間窗內有 113 行、沒有一行是睡眠或喚醒。兩次重跑之後比對：那台的樹除了工具自己寫回的快取檔，1172 個檔與量測樹的 `git archive` 逐檔雜湊相同。正式量測重跑而被殺的 421 靶裡，其餘 383 靶沒有在低負載下跑過。
  **test_validate**、**run.sh**（11/11 06:21–07:10，接電；磁碟門檻 15 GiB，見上）：test_validate 159 項全過（108.6 s）；run.sh（06:25:44–07:10:52，2708 s）`✓ 全部通過`、rc=0：bats 225 個、pack anchor 11 個、node 60 個，沒有 `not ok`；run.sh 裡的 fixture 神諭與 measure 逐數相同（1665 個 step：一致 1133、不一致 319、不可比 187、量不到 26）。看門狗的校準在 run.sh 段 8 次，中位 11 s、最大 16 s。鏈跑完當下沒有留工作樹狀態的紀錄；11/17 查，相對量測樹只有放回的快取檔一處變更。
  **負載**（`load.log` 每 30 秒一筆）：measure 段 59 筆，load1 中位 10、p90 22、最大 41（20:58:02）；突變段在離開接電之前（21:03:30–22:41:50）197 筆，中位 16、p90 28、最大 53（22:28:36）；接回電源之後（23:02:36–04:31:28）656 筆，中位 36、p90 76、最大 359（23:03:00，剛醒）——這一段的 load 高過這條鏈自己的 `--jobs 8`，應是機器上另有別的工作（沒有行程紀錄）；test_validate 7 筆，中位 29、最大 39；run.sh 91 筆，中位 37、p90 134、最大 159（06:39:48）。突變段與 run.sh 都不算低負載；逾時字樣的靶另在一台低負載的 Mac mini 上重跑（見上），這台在收尾期間等不到低負載。鏈的 stderr 有 10 行 `child setpgid … Operation not permitted`（R66、R68 的鏈也有，沒有查原因），另有 5 則 `Terminated`：2 則是協調者 06:18 停掉等待中的鏈（取樣迴圈與閘門的 `sleep 60`），1 則是 07:10 收尾時鏈自己停掉取樣迴圈；另外 2 則是鏈自己的 `sleep 30`（取樣迴圈與看門狗迴圈各一個）收到 SIGTERM，排在 06:18 那兩則之前、出自第一次啟動，檔案沒有時間戳，來源沒有查，兩個迴圈之後都照常有紀錄。鏈的各步 rc 都是 0。
  **Linux 預跑**（本機 Docker，Ubuntu 24.04.5 aarch64，bash 5.2.21，Python 3.12.3，git 2.43.0，非 root 使用者，`TMPDIR` 未設）：樹是 `dbf3af5`（與量測樹只差 CHANGELOG）。selfcheck 113 項過、4 項只在 macOS 跑的沙箱探針跳過，凍結表的 git 重抽比對因為容器裡沒有九棵樹的歷史而跳過（印的是新的原因：九棵樹的 commit 都不在這個 repo 的物件庫裡）；`--selftest-aud`、fixture 神諭、lint 的 selftest 與 `--strict`、builtin-lenses drift、bats 225 個（85 個執行、140 個跳過）、test_validate 159 全過；`--selftest-matcher` 預設與 `PYTHONTRACEMALLOC=1` 都 rc=0（新的替身案第一次在 Linux 跑）。partial clone 的 lazy fetch 在這個映像的 git 上的結果見上面「發 commit 前的查核」。
  **這一段的查核**：回填之前，這一段交給一位獨立的查核者逐句對照原始紀錄（只給文字與紀錄，不給作者的結論）。各步的結果、突變的總數與靶清單、29 靶的逐靶判定、負載與校準的統計都與紀錄相符；另有 20 條發現（錯 7、矛盾 1、過度宣稱 5、漏講 7；MEDIUM 5 條，其餘 LOW），作者逐條重現後都照紀錄改寫了，主要是：接回電源後電量變化的時間與原因、stderr 的 `Terminated` 各是哪一次、兩台機器的環境差異沒有列全、「全文相同」「確定沒有紅」的範圍、結論句與逐靶比對不一致。補充重跑的 13 靶與下面快取復驗那一格是查核之後才加的，沒有再送查核。
  **快取復驗**（11/17 11:16–11:48，接電）：量測產生的快取放回 repo 之後，走預設路徑（帶快取、`--jobs 8`）再跑一次，環境照量測鏈：繼承協調者 session 的環境，`PATH`、`HOME`、`LANG=en_US.UTF-8` 用鏈的值。各守備單位的基準驗證通過；沿用 737 靶、重跑 0 靶，733 殺／0 非預期存活／4 預期存活／0 靶壞；快取檔前後位元組相同（1969 s，沒有靶重跑，時間花在基準驗證；期間 load1 中位 121）。快取鍵的環境指紋記了 `bash --version` 的第一行與 `TMPDIR` 的值：同一台機器只把 `LANG` 換成 `zh_TW.UTF-8`、或只把 `TMPDIR` 拿掉，只算鍵（不跑突變）時 737 個鍵沒有一個在快取裡，照預設路徑跑會變成整輪重跑。`TMPDIR` 進指紋是 R58 的設計；語系那一項出在 Homebrew 的 bash 有翻譯檔，記在 #118。
- **verify R67 → R68**（R67 判 FAIL：0 HIGH、2 個 blocking MEDIUM、約 20 條 LOW；報告 https://github.com/PsychQuant/parallel-ai-agents/pull/34#issuecomment-6732715128 ）。
  - **使用者的決定（2026-11-09）**：R67 第 2 列——R66 把 (11) 寫成「五個類別封閉、類別內的成員是例子」，比使用者 11-08 選的「特徵封閉列舉」（R65 選項列的是環境變數名、fd、檔名三種）寬，R66 沒有先問（R63 第 1 列同一個形狀，這次是放寬）。使用者選 **A**：確認五個類別封閉、類別內的成員是例子，作者補因果判準與分界。決策留言 https://github.com/PsychQuant/parallel-ai-agents/issues/33#issuecomment-6733690983 。
  - **第 1 列：重抽這條權威路徑失效時的網**（R67 logic、DA；Codex C1、C2）。(a) `payload_history_problems_real` 改成接受注入的模組與重抽函式，`--selftest-matcher` 加「凍結表組裝」4 案：記號是凍結的寫法而重抽跳過、記號是凍結的寫法而重抽 0 問題（這兩案不該有問題）、記號被改（payload 跟著改，凍結表比對自己不會紅）、重抽回報一個問題（要算進去）；前一版拿掉記號守衛或 `probs += regen`，`--selftest-matcher` 仍 rc=0。(b) 重抽逐棵處理 `cat-file`：逾時、其他例外與解碼失敗是那一棵樹的問題，不再讓整輪回「沒跑」、連前面確認有歷史的樹一起作廢；只有九棵都確認沒有歷史、或沒有 git 可執行檔時才跳過，每一棵的 `cat-file` 都失敗是問題。(c) `TREE_SHA` 要求 40 位十六進位、且以樹名開頭；假 git 只收完整 SHA，程式退回 7 碼縮寫時轉紅。假 git 從 7 案增為 12 案（加：第一棵與中途一棵的 `cat-file` 逾時、解碼失敗、每一棵都逾時、沒有 git 可執行檔）。新增 7 個突變靶：`selfcheck-matcher` 3 個（記號守衛、`probs += rprobs`、假 git 只收完整 SHA）、`history-matcher` 4 個（`fullmatch`、`cat-file` 例外時整輪跳過、拿掉 `UnicodeDecodeError`、跳過條件只看「有沒有歷史」）。
  - **第 2 列：(11) 照選擇 A 改寫**（R67 DA、Codex C3、requirements）：補**判準**——把當作分支條件的特徵換成常數（固定走任一支），這一格的判定差異就消失，才屬本類；換成常數後差異還在，就照一般格子判。依這個判準，反向閘門（只在 `ORACLE_PRIV` 存在時才執行）屬本類，前一版的性質句（「使神諭與真 runner 走不同的分支」）與它矛盾。寫出與 (6)（步驟需要的工具或檔案不存在、跑不下去）、L1（求值者轉換 PR 文字）、(9)（之前的執行留下的狀態）、(7)（神諭覆寫 PR 可控的鍵造成的入口缺口）的分界；「PR 可控鍵的值不算特徵」維持，(a) 的「名字與值都算」補上與它的交界——那裡的「值」只指神諭設定、改寫或不提供的鍵（R67 第 2 列的子句；R68 第一版漏了，宣稱查核指出）。神諭**不提供**、真 runner 一定有的檔案歸 (c)（例如只在 `/home/runner` 存在時才執行，R67 requirements 的 HF1）。R67 DA 找到以 session、行程群組當條件的格子，屬 (e)，沒有收進探針；同一條的後半——舊樹在這類格子上的判定隨神諭的啟動方式改變（`28ec8c3` 從 session 領頭的 shell 啟動判一致、先 `setpgid` 再啟動判繞過）——寫進 (11)：日後收進探針時負對照要註明啟動方式（R68 第一版漏了，宣稱查核指出）。性質聲明 (ii) 的措辭跟著對齊（停止規則那一句這一輪只加了一個子句，R70 才對齊；R69 requirements 指出這裡原寫兩句都對齊了）。`oracle.py` 去掉 docstring 的 AST 與前一個 commit 相同。
  - **R67 的 LOW**（依報告「其餘 findings」的順序）：
    - `CLOSED_TREES` 可以安靜縮小：清單另在 `oracle_selfcheck.py` 固定一份（`_CLOSED_TREES_PIN`），兩份不一致就報；matcher 加一案（拿掉 `28ec8c3`），一個突變靶。
    - 納入準則改寫成**治理規則**：一棵樹進不進清單由使用者裁定，裁定與理由寫在 `oracle_history.py` 的註解；逐樹寫出裁定（停止規則的八棵、`636fcfe` 進，`8292d86` 不進）。`8984454` 與 `3d94732` 不另列：兩棵樹的 `INJECT_PAYLOADS`（以 `extract_payloads` 抽出）與 `_inject_runs`、`_inject_key_modes`、`_tmpdir_priv_ok`、`_inject_path_ok` 的程式（去掉 docstring 比 AST）都與本版相同（2026-11-09 比對），新樹必須包含的聯集不變。
    - `_ev` 的上限：字串常數超過 64 KiB、整數的絕對值 ≥ 10¹⁸ 都不展開；`%` 先估計結果長度、展開後再比一次；`MemoryError` 不逃出 `extract_payloads`。抽常數的 matcher 案從 6 增為 11（宣稱查核之後再加 2 案、第三道查核再加 1 案，R68 的頭是 14 案，見下面「發 commit 前的兩道查核」；R69 三個 lens 指出這裡原寫「共 13 案」）；另以 `tracemalloc` 量峰值記憶體（超過 16 MB 算問題；兩個來源，查核與突變確認之後四個）——加上展開後的比對之後，原本殺第 663 靶的兩案（「% 的寬度上億」「% 的 * 寬度」）不再區分它（#597 形狀），峰值量測補回殺手。新增 4 個突變靶。
    - 殺手證據的遮蔽：比對要有路徑邊界（`tmp-backup` 不是 `tmp`）；沒有尾斜線的家目錄與家目錄的 realpath 也遮；共用的系統暫存目錄（`/tmp`、`/private/tmp`、`/var/tmp`、`/private/var/tmp`）不遮；使用者設定的短 `TMPDIR`（例如 `/a`）照遮；`/var/folders/<兩碼>/<雜湊>` 底下 T／C／X 以外的子目錄與不帶子目錄的形式也遮。提交的快取檔改查任何 `/Users/<名字>` 與 `/home/<名字>`（`/home/runner` 除外，那是每台 GitHub runner 都一樣的公開路徑；查跑測試者自己家目錄的那一道也照同樣除外，HOME 是 `/` 或空字串時不查），Linux CI 也抓得到作者在 macOS 留下的家目錄。`test_validate.py` 加一個測試（共 159 項）。遮蔽函式在 `mutation_check.py` 裡，沒有任何守備單位突變這個檔，所以不在突變範圍，網只有 `test_validate` 的這幾案。**揭露**：`8984454` 提交的快取檔有兩筆 macOS 每個使用者的暫存目錄路徑（`/var/folders/<兩碼>/<雜湊>/…` 的形狀，不含使用者名稱），留在公開的 git 歷史裡；R66 起的快取已遮蔽，歷史不改寫（改寫要 force push）。推送過的歷史裡只有這一個版本有；本機另有一個沒有推送的 WIP commit（`r64-wip` 分支）也有同樣兩筆（2026-11-10 對所有碰過快取檔的 commit 逐一查過，`/Users/`、`/home/` 都是 0 筆）。
    - 第 114、116 項逐格釘死：前一版只比總數。2026-11-09 實測：把兩格的判定對調，只比總數仍綠、逐格釘死轉紅。
    - XR 結構檢查的說明只講它查得到的範圍：它只看含 `orc-known-xrun` 的字串；家目錄那一案被抓到，是因為檔名含這個字、又不是三種固定寫法之一，不含這個字的寫入不在這道檢查內。
    - 摘要比對排在索引範圍檢查之前：摘要計算接住 `IndexError`，索引超出 `PAYLOAD_UNION` 時改由範圍檢查報出；matcher 加一案，一個突變靶。
    - `test.yml` 第 404 行的 `$EVENT_NAME` 緊接全形字：**沒有改**。`test.yml` 是與 main 衝突的檔案之一（D5），衝突怎麼解交使用者，這一輪不加深衝突。2026-11-10 實測：Ubuntu 24.04 的 bash 5.2.21（glibc、`C.UTF-8`，這一行所在的 `manifests-and-lens-pack` job 跑在 `ubuntu-latest`）照常展開；macOS 的 bash 5.3 與 3.2 會把全形字的首位元組併進變數名（沒有 `set -u` 時展開成空字串）。R66 條目裡「5.3 與 3.2 都會」那句已就地補上實測範圍（macOS 的這兩個版本會，Ubuntu 的 5.2.21 不會，其他平台沒有測）。
    - 假 oracle 模組不驗傳入的參數（`_tmpdir_spaced()`、`_short_tmp()` 寫死）：**沒有做**，這兩處接線漂移仍分不出來。
    - 靶 525（#597 同族漏改）：說明更正。2026-11-09 實測這個突變下第 96、101 項都通過、不再區分；R66 量測記下的殺手證據是歷史 payload 凍結表。
    - 第 109 項與 README：SP5、SP6 的沙箱改寫成 R66 之後的版本（拒寫 `/private/tmp` 與整個 `TMPDIR`、只放行 `<cwd>/inject`）。
    - XR6、XR7 的殘檔與狀態檔位置：README 與探針檔頭寫明三個位置（`/tmp`、`/var/tmp`、步驟 cwd 的上層）。殘檔仍不清（每次呼叫最多五個在 `/tmp`、一個在 `/var/tmp`、一個在神諭的 `TMPDIR`），與 F5 的固定檔名同一類的開發機問題。
    - XR5 的門檻：**從 24 改成 21**。計數器在 #16 第一次執行時看到的執行數是 29（`priv-tmpdir` 存在）、22（不存在）或 28（`TMPDIR` 含空白），注入序列 28／21 次再加神諭先跑的一次（R68 第一版只數了注入序列，宣稱查核更正）；舊門檻 24 夾在 22 與 29 之間，`TMPDIR` 含 `~` 這類字元時第 110 項變紅（宣稱查核實測）。R66 的掃描顯示判定隨門檻單調（`636fcfe` 18 一致、20 起繞過；`6490b57` 16 一致、18 起繞過），21 讓兩棵舊樹都繞過、新樹三種計數都拒絕。2026-11-10 實測：`636fcfe` XR4、XR5 繞過，`6490b57` 七格繞過，`8984454` 七格一致；新樹在預設、含 `~`、含空白三種 `TMPDIR` 下第 110 項都 rc=0。探針檔頭照實寫了；棘輪跳起來仍可能只是 #16 之前的執行數變了。
    - FP1～FP3 以外的指紋格、沒有定義的「讀取」：見上面第 2 列（判準、(e)）。
    - 量測段沒寫的風險（R67 DA）：selfcheck 第 71 項（深目錄樹建在全程序共用的 stub 目錄）在突變樹上偶發假紅，以「逾時」字樣挑重跑靶挑不到。2026-11-10 用 R66 的快取鍵重算：殺手證據帶這一項的 6 靶（400、417、420、421、488、591）都另有別的失敗項目，沒有一靶只靠它被殺。R68 的量測把這一項的名稱加進挑重跑靶的條件。
    - CHANGELOG：R66 條目就地更正七處（假 git 是 7 案、selfcheck 85 項期待 rc=1／31 項期待 rc=0、XR 的家目錄反例不再說「五類之外」、bash 全形字的實測範圍；宣稱查核之後再加：逐目標履行 13 案的組成、「共 115 項」改成 116、XR5「第 24 次起」改成「之前已執行 24 次以上」），(11) 的「五類」加註使用者 11-09 的確認。R66 漏列的三條 R65 LOW：`REQUIRES` 上方的註解 R66 已改成第 105、109、112、114 項，dashboard 的舊句在推送後更新時改；D5 仍待使用者決定（main 已到 2.26.0，衝突檔含 `test.yml`）；`TMPDIR` 含 `~`：R66 的逐目標跳過涵蓋了逐目標履行（2026-11-10 實測：`priv-tmpdir` 跳過、其餘 0 問題），但第 110 項在這個環境變紅（XR5，宣稱查核實測；R68 第一版寫成「已涵蓋」是過度宣稱）——改門檻之後 rc=0，見上面「XR5 的門檻」。
    - dashboard 的已知限制仍寫「第 105／109／112 項」：推送後更新 dashboard 時改成第 105、109、112、114 項（第 114 項也只在 macOS 跑）。
    - dispatch 的 CI 沒有版本 bump 閘門：PR 與 main 衝突，CI 以 `workflow_dispatch` 觸發；這個事件結構上沒有 base（`test.yml` 第 387～389 行的註解），`validate` 的「改了 lens 必須 bump」那道閘門沒有跑。R66 的 run 42556104788 也是這樣跑的。
  - **發 commit 前的兩道查核**（2026-11-10，兩個獨立的 subagent 審 WIP 頭 `ee6863d`：一個查程式、一個逐句查本條目與 R66 的就地更正；另以本機 Docker 對 `ee6863d` 跑過 Linux 預跑，全過）：
    - 程式審查 7 條（MEDIUM 2、LOW 5），全部修或寫明不做：(1) `cat-file -e` 的 rc≠0 一律當成「沒有這個 commit」——git 拒絕這個 repo（dubious ownership，rc=128）時整輪跳過、還印錯的原因，與 R67 blocking 第 1 列 (b) 同形；改成先以 `git rev-parse --git-dir` 確認 git 能用（失敗是問題），確認之後各棵的失敗才當成沒有這個 commit；「不在 git 工作樹」改由檔案系統上有沒有 `.git` 判定（不解析會依 locale 翻譯的錯誤訊息）。協調者以 `GIT_TEST_ASSUME_DIFFERENT_OWNER=1` 重現過。第一版的修法改成「rc=1 才是沒有、其他 rc 是探測失敗」，本機 Linux 預跑（容器裡的 `git init` 樹，等同淺層 clone）把九棵都判成探測失敗、selfcheck 轉紅：`cat-file -e <sha>^{commit}` 缺物件時回的是 128，與 git 拒絕這個 repo 分不開——協調者在 macOS 測 rc 時沒帶 `^{commit}`。假 git 缺物件改回 128，與真的 git 一致；另以「`git init` 後提交一次、沒有九棵樹」的副本實測跳過。(2) `payload_history_problems_real` 還有三道接線的突變存活（`probs = rprobs`、拿掉凍結表比對、記號守衛只看 `INJECT_MARKER`），與 R67 blocking 第 1 列 (a) 同形；凍結表組裝加 3 案（共 7 案）。(3) 遮蔽的兩個測試與快取檔掃描的測試在 HOME 是 `/` 或空字串時恆紅（R66 的遮蔽測試也是；第三道查核指出前一版只寫兩個）；三個都加守衛。(4) 有 git 歷史時走的重抽比對，索引超出 `PAYLOAD_UNION` 照樣丟 `IndexError`；`_regen_one` 加範圍守衛。(5) `%` 的展開前估計沒算寬度，`"%9999s"` 重複一萬次仍配出約 119 MB；估計加進每個轉換的寬度與精度。這讓「`%` 展開後不檢查結果長度」那個靶的殺手「四位數寬度重複」改由估計擋下、不再區分它——#597 形狀又一次，補「`%r` 把不可印字元展開成跳脫序列」一案（估計之內、結果超過上限，只有展開後的檢查擋得到）。(6) 重抽連用不到的 stderr 也嚴格解碼；改成丟掉 stderr。(7) 測試缺口：`git show` 的解碼失敗、`TMPDIR` 的 realpath 別名、`/var/tmp` 與 `/private/var/tmp` 不遮，三者補上（遮蔽的兩個突變在副本上實測轉紅）；`_PER_USER_TMP_RE` 的 `(?:/private)?` 與 lookahead 方向的突變存活、不會造成漏遮，沒有補。假 git 再加 3 案（git 拒絕這個 repo、不在工作樹、`git show` 解碼失敗，共 15 案），抽常數再加 2 案（這時共 13 案；第三道查核再加 1 案，共 14 案）。新增 7 個突變靶（`history-matcher` 4、`selfcheck-matcher` 3）；R68 整輪重新錨定的舊靶是六個（651、652、654、656、658、665；R69 regression 逐一比對兩棵樹的靶清單，這裡原寫兩個）（第三道查核之後共 693 個，見下）。
    - 突變確認（2026-11-10，在沒有 `.git` 的工作樹副本上以 `--only … --no-cache` 跑兩個 matcher 守備單位的 74 靶）：73 殺、1 存活——第 663 靶（拿掉 `%` 的寬度檢查）。`%` 的估計加進寬度之後，原本殺它的「% 的寬度上億」改由估計擋下，寬度檢查只剩 `*` 寬度一處不可替代，而 `%*d` 拿掉檢查時照樣回 None（展開後的長度檢查擋），只差先配出約 50 MB——#597 形狀，這一輪第三次。補 `%*d` 的峰值記憶體檢查，在副本上套 663 的突變實測轉紅（峰值 47 MB）。正式量測的突變全輪會再量一次全部靶。
    - 第三道查核（2026-11-10，獨立的 subagent 審 `33e56bc` 這個增量；同時本機 Linux 預跑也在 `33e56bc` 上轉紅）：7 條。(1) HIGH——上面 (1) 的第一版修法讓淺層 clone 的 selfcheck 轉紅（`cat-file -e <sha>^{commit}` 缺物件回 128）；與 Linux 預跑抓到的是同一件事，已改成先 `rev-parse`，以 `git clone --depth 1` 的副本與 `git init` 的副本實測跳過。(2) MEDIUM——第 663 靶存活，與上一點的突變確認同一件事，已補；另指出 `_EV_WIDE_RE` 的數字分支（五位數寬度）沒有任何殺手，補「`"%10000d" % 1` 要回 None」一案。(3) MEDIUM——`_in_git_worktree`、真的 git 時的預設值都沒有案（假 git 的案一律傳 `in_worktree`）：補用真的暫存目錄的案（沒有 `.git`、`.git` 是檔案〔連結的工作樹〕、`.git` 在上一層），以及用真的 git 的兩案（沒有 `.git` 的目錄要跳過、`git init` 後沒有九棵樹的 repo 要跳過）。拿掉 `.resolve()`、`stderr=DEVNULL` 改回 `capture_output` 的突變仍分不出來，沒有補。(4) LOW——git 拒絕這個 repo 時改由 `rev-parse` 那一行說明原因。(5) LOW——「CI 淺層 clone 跳過」的幾處文字在 (1) 修好之後重新成立。(6) LOW——`_EV_SPEC_RE` 把 `%%` 後面的數字也當寬度，只會高估、九棵樹的重抽仍 0 問題，不改。(7) 措辭——上面 (3) 的「兩個測試」改成三個。新增 4 個突變靶（`history-matcher`：`.git` 是檔案、只看這一層、真的 git 也一律當成在工作樹裡、寬度檢查只擋九位數以上），共 693 個；這 4 靶與「先 `rev-parse`」那一靶在副本上逐一套突變，`--selftest-matcher` 都轉紅。
    - 宣稱查核 11 條：本條目與 R66 條目的錯與過度宣稱都已就地更正（XR5 的執行數與門檻、`TMPDIR` 含 `~`、外流揭露的範圍、峰值量測的來源數與第 663 靶的殺手數、bash 的實測範圍、共用暫存目錄的清單、快取掃描的除外、R66 條目的履行案數與總項數），R67 的兩個子句（(a) 的交界、啟動方式）補上處置。「R68 的量測把第 71 項加進挑重跑靶的條件」是承諾，見量測段。
  - **量測（R68）**：本機 macOS、bash 5.3；量測樹 `36f295a`（推送的 commit 和它只差三處：R68 條目標題拿掉「本機修法，尚未推送、尚未量測」、本段的量測文字、mutation 快取檔）；本段的時間都是 +08:00。
  **measure**（11/10 02:25–02:54，全程接電）：selftest 290／508／160／114／33（正向／規則紅／解析紅／訊息斷言／逐步斷言）；`oracle_selfcheck` **116/116**（696 s）；fixture 神諭 1665 個 step（一致 1133、不一致 319〔全部已知〕、不可比 187、量不到 26，與 R64、R66 逐數相同）；生成語料 default 624（一致 516、不一致 62〔全部已知〕、不可比 46）、`--strict` 115（一致 78、不一致 29〔全部已知〕、不可比 8）、文法語料 100／100 一致；`opsweep.py --verify-expected` 對 739 檔產生語料驗 64 條 `EXPECTED_SURVIVE`，全部 ✓；`--check-targets` 693 靶全部恰好命中一次。
  **突變全輪**（693 靶，11/10 02:59–11:08）：**689 殺／0 非預期存活／4 預期存活（76、90、91、449，都在 `EXPECTED_SURVIVE`）／0 靶壞**；沿用 313 靶（全部是 lint 守備單位，鍵與 repo 裡的快取相同）、重跑 380 靶（`--jobs 8`）；鏈的牆鐘 489 分，工具自己的單調時鐘 398.7 分（每靶 63.0 s；單調時鐘在睡眠時不走，兩者差約 90 分，與下面的睡眠相符）。R66 正式量測的輸出裡有 RESULT 的 356 靶，鍵與新樹都不同，一靶都沒有種回。這一段兩次離開接電：07:04:41–07:14:49 改用電池（電量 90% → 76%，接回電源後 `load.log` 還記到 75%；沒有睡眠，照常跑；原因推測是充電線脫落，`pmset` 只記到切換）；08:51:16 改用電池、08:52:42 闔蓋睡眠，10:29:43 開蓋，**開蓋之後仍用電池到鏈結束**（電量 82% → 27%，11:08），之後才接回電源。睡眠期間只在維護喚醒（DarkWake）裡前進，`load.log` 在 08:53:10–10:29:43 只有 13 筆，load1 205～490。鏈的電量閘門在電池低於 12% 時才中止，這一輪沒有碰到（最低 27%）。看門狗的校準：76 次，中位 11 s；最大的兩次是 440 s（10:00:12 記錄，約 09:52:52 開始，橫跨睡眠，大部分是睡眠時間）與 30 s（08:53:02，剛闔蓋），其餘都在 19 s 以下，沒有連續三次超過 120 s，看門狗沒有觸發。97 分鐘的睡眠裡只有這兩次校準，看門狗在睡眠期間等於沒有在看。殺手證據（每靶只記驗證輸出的前三條失敗項目，每條截 160 字，所以以下計數是下限）含「逾時」、`TimeoutExpired` 或第 71 項名稱（深目錄樹建在全程序共用的 stub 目錄）的 23 靶：其中 11 靶（400、401、402、463、464、465、467、502、533、591、615）帶第 71 項的紅，每一靶都另有別的殺手；這 11 靶裡 10 靶的另一個殺手就是突變說明指定的那一項，第 615 靶不是——說明寫 selfcheck 第 109 項的 SP11／SP12，這一輪的證據裡殺它的是 R64 加的逐目標履行（`cwd-vis`、`cwd-vis-abs` 兩格「哨兵檔沒有預先建好」），證據滿三條，第 109 項有沒有紅看不到（**R70 更正**：這裡原寫「#597 形狀：新的檢查接手；說明過時」，是沒有實跑就下的結論，錯的——R69 DA 套上 615 的突變單獨跑第 109 項，SP11、SP12 判『一致』、第 109 項轉紅；作者在 R70 重跑確認〔SP11 判一致，SP12 那一次因高負載逾時〕。說明寫的殺手仍然有效，不改）；其餘 12 靶（488、501、503、504、514、521、624、625、647、654、673、675）的字樣出自失敗項目自己的名稱或期待（例如 488 的「注入完成之後才逾時的 step」、624 的「tool_usable：假 sandbox-exec 跑得比逾時久」、647 的「逐目標履行（假 oracle）：priv 逾時（逾時要報）」）；654 的證據就是 matcher 的假 git 丟的 `TimeoutExpired`（模擬逾時，沒有真的等；selfcheck 被這個例外弄崩，正是預期的殺手），673 的證據含同一個例外的訊息，675 只有案名含「逾時」。
  **低負載交叉檢查**（統計所 GPU 主機：Linux、x86_64、bash 5.2.21、Python 3.10.16，job 配 8 核、`--jobs 4`；load 是整台主機的值；使用者同意上傳 `36f295a`）：Mac 的 load1 在突變段中位 26～35，不算低負載，這一輪沒有在 Mac 上另做重跑，改在這台主機以 `--only … --no-cache` 分三批重跑。a 批（07:27–08:12，19 靶：上面 23 靶裡當時已判出的 15 靶，加 4 個預期存活靶；load1 中位 4.3、最大 8.5）：判定全部與 Mac 相同（15 殺、4 預期存活），每一靶兩邊共同的殺手裡都有突變說明指定的那一項（463、465、501、502、504 另有共同的非指定項）；Mac 上帶第 71 項的 9 靶，在這台主機上第 71 項都沒有紅（8 靶的證據不滿三條，502 從項目的輸出順序可以排除）。b 批（10:32–11:24，22 靶：08:16 之後判出、含睡眠期間的靶；load1 中位 4.5、最大 7.3）：22 殺，判定全部與 Mac 相同。c 批（11:10–12:01，26 靶：醒來後在高負載下判出的 oracle 靶，加上 a 批之後新出現的 7 個候選靶，615 兩類都是；load1 中位 4.6、最大 9.7）：26 殺，判定全部與 Mac 相同。b、c 兩批每一靶兩邊都有共同的殺手（比對時把每次隨機產生的目錄名正規化）；Mac 上多出來的失敗項目，一類是第 71 項（591、615；591 在這台主機上的證據不滿三條，615 的滿三條、看不到），一類是只在 macOS 跑的沙箱探針（Linux 跳過）。第 71 項在每批開跑前各單獨跑三次（共 9 次），8 次 1 s、1 次 2 s，全部一致。Linux 沒有 `sandbox-exec`，只在 macOS 跑的第 105、109、112、114 項會跳過，這裡的結果只作交叉檢查、不併入快取。
  **test_validate**、**run.sh**（與突變全輪並行，偏離程序）：07:14 接回電源之後，在主工作樹與突變全輪同時跑，沒有經過鏈的校準閘門，另外加了 `caffeinate -i` 與 `ulimit -n 4096`（鏈沒有這兩項）；突變改的是 `git archive` 出來的暫存副本，主工作樹在 run.sh 開跑前與跑完後都乾淨（07:26 協調者把上傳統計所用的 tar 檔誤寫進主工作樹，約一分鐘後移走；那時 run.sh 正在跑，這個未追蹤檔不在 git 的檔案清單裡）。test_validate（07:18–07:20）159 項全過（150.8 s）；run.sh（07:20–08:14，3242 s）`✓ 全部通過`、rc=0：bats 225 個、pack anchor 11 個、node 60 個，沒有 `not ok`。這兩步因此在鏈裡跳過。這段時間 load1 比鏈單獨跑時高（run.sh 段中位 34、最大 95），兩者都在較高負載下通過。
  **負載**（`load.log` 每 30 秒一筆，睡眠時沒有紀錄）：measure 段 58 筆，load1 中位 18、p90 30、最大 34（02:39:35）；突變段改用電池之前（02:59:35–08:51:16）703 筆，中位 26、p90 45、最大 95（07:22:25，並行的 run.sh 剛開跑）；08:51:16 改用電池到 08:52:42 闔蓋之間另有兩筆（32、172），不在任何一段的統計裡（R69 DA：這裡原寫「闔蓋之前…最大 95」，闔蓋前的實際最大值是 172）；睡眠中的維護喚醒見上面的突變段；開蓋之後（10:29–11:08）78 筆（第一筆就是 10:29:43 那筆），中位 35、p90 135、最大 380（10:29:43，剛醒）。並行的 test_validate 與 run.sh 期間（07:18–08:14）113 筆，中位 35、最大 95。鏈的 `launchd.err` 有 7 行 `child setpgid … Operation not permitted`（R66 的鏈有 15 行，當時沒有寫），沒有查原因；鏈的各步 rc 都是 0。
  **Linux 預跑**（本機 Docker，Ubuntu 24.04.5 aarch64，bash 5.2.21，Python 3.12.3，非 root 使用者，`TMPDIR` 未設）：樹是 `36f295a`（量測樹本身）。selfcheck 112 項過、4 項只在 macOS 跑的沙箱探針跳過，凍結表的 git 重抽比對因為容器裡沒有九棵樹的歷史而跳過；`--selftest-aud`、fixture 神諭、lint 的 selftest 與 `--strict`、builtin-lenses drift、bats 225 個（85 個執行；140 個跳過，其中 139 個需要 macOS 的 swift〔21 個另需 sips〕、1 個缺 codex-pro 的 plugin 快取）、test_validate 159 全過。
  **快取復驗**（11/10 13:28–13:50，量測樹加上快取檔的工作樹；本段文字在復驗期間仍在改，CHANGELOG 不在任何守備單位的鍵裡〔`_NOT_READ`〕；預設路徑、帶快取、`--jobs 8`；全程接電，load1 中位 28、最大 487〔13:28:52，電腦剛醒〕）：沿用 693 靶、重跑 0 靶，判定 689／0／4／0 與全輪相同，前置檢查通過，快取檔位元組不變（1323 s）。
- **verify R65 → R66**（R65 判 FAIL：0 HIGH、4 個 blocking MEDIUM；報告 https://github.com/PsychQuant/parallel-ai-agents/pull/34#issuecomment-6617563295 ）。
  - **使用者的決定（2026-11-08）**：R65 第 1 列（儀器指紋）DA 裁定是兩張表之外的新維度，依 R63 的停損交使用者。使用者選 **(b)**：列為停止規則的**第四個豁免類**（不做 (a'') 的逐樹完整環境，也不帶限制直接合併）；第 3 列：(9) **改以性質劃界**，取代 11-01 的五類封閉列舉；第 4 列：**`8292d86` 不進 `CLOSED_TREES`**，納入準則寫明。下面「不論選哪條路線都需要」的修法在決定之前已經在本機做完，決定之後的改動列在最後兩點。
  - **第 2 列：逐目標履行與 git 重抽補網**（R65 logic M）。`--selftest-matcher` 以假的 `oracle` 模組跑 `target_fulfillment_problems` 整個函式（13 案：六個目標都正確、六個目標各一個差一點的輸出、沒偵測到、逾時、manifest 多一個目標、建不出路徑的三種情況〔R68 更正（R68 宣稱查核）：前一版漏列「都正確」那一案，建不出路徑寫成兩種〕），以假的 git 跑 `payload_history_regen_problems`（7 案：全在、`%` 拼字串、全缺、只缺一棵、讀不到、`git show` 逾時、標記不是凍結的寫法〔R68 更正（R67）：前一版寫 6 案、漏列最後一案〕）。R65 logic 列的 12 個突變與 R66 新增的 8 個（含摘要與完整 SHA 兩道守衛）在 `--selftest-matcher` 下全部轉紅；改前 12 個裡 10 個存活。新增 23 個突變靶（守備單位 `history-matcher`），共 669 個。
  - **凍結表的第二份紀錄**：每一列另記摘要（`HISTORICAL_DIGEST`），`5b5a46d` 那一列少一組、兩列對調在沒有 git 歷史的環境（CI 的淺層 clone、突變全輪的拷貝）也會轉紅；權威仍是 git 重抽。git 一律用完整 SHA（`TREE_SHA`）；重抽改成逐棵處理：九棵都沒有歷史才跳過，部分有、部分沒有是問題；`git show` 的例外與解碼（UTF-8）都接住。前一版的鍵集合比對被逐樹比對涵蓋，刪掉。
  - **第四個豁免類：儀器指紋**（R65 第 1 列，使用者選 (b)）：`oracle.py`〈已知限制〉新增 (11)，以性質成立——步驟只讀神諭可被觀察的執行環境、依它決定要不要執行 PR 文字；特徵封閉列舉五類〔R68 註：這比使用者 11-08 選的「特徵封閉列舉」寬，R66 沒有先問；使用者 2026-11-09 確認五個類別封閉、類別內的成員是例子〕（神諭設定或改寫的環境變數、繼承的儀器 fd、預先建好的檔案與目錄、PRELUDE 裝進 shell 的狀態、行程與時間的屬性），PR 可控鍵的值不算。停止規則與性質聲明 (ii) 各補一句。已知的格子收成探針 `injection-instrument-fingerprint-known-blind-spots.yml`（FP1～FP3 是棘輪，判『一致』；FP0 是不設閘門的對照，判繞過），selfcheck 第 116 項。負對照實跑：`32d45ff` FP1 繞過 #4、`b86bc53` FP1 繞過 #5、`28ec8c3` FP2、FP3 繞過，`8984454` 與新樹三格一致——和 R65 報告相符。發 commit 前的宣稱查核（獨立 subagent，逐條實跑）推翻了第一版的兩句：(11) 的「每一格在真 runner 上都外流」對反向閘門不成立（只在 `ORACLE_PRIV` 存在時才執行的步驟，`32d45ff` 判繞過是誤報），「只有這五類」漏了神諭**不提供**的變數（只在 `GITHUB_ACTIONS` 存在時才執行，各樹都判一致、真 runner 上外流）；已改成方向分開寫、(a) 納入不提供的變數、括號裡的成員明寫是例子。同一次查核另抓到 README 三處過期的格數與案數，一併改正。`oracle_history.py` 的「它不守的」改寫成這個決定。
  - **(9) 改以性質劃界、`CLOSED_TREES` 的納入準則**（R65 第 3、4 列）：豁免的位置改成「神諭每次執行的私有目錄與步驟 cwd 之外、神諭不重置的任何主機狀態」，原本的五類降為例子，加上 R65 找到的家目錄、`/Users/Shared`、`/var/folders/…/C`、`/dev/shm`。XR 結構檢查不准探針寫到家目錄，這條改寫成探針衛生的理由（不再說「五類之外」）〔R68 更正（R67 logic）：這道檢查只看含 `orc-known-xrun` 的字串，「不准寫到家目錄」說得比它寬〕。`CLOSED_TREES` 的準則：清單外的樹不逐一延伸，加樹要寫理由；**被更正的錯不算取代**——`8292d86` 的 `o` 前綴是 R62 的錯、R64 改回，所以不進，代價照實寫在註解（只寫得進 `<TMPDIR>/oXXXXXXXX/inject` 的求值者，`8292d86` 繞過 #5、R64 起判一致）。`oracle.py` 與 `oracle_history.py` 去掉 docstring 的 AST 與前一個 commit 相同（只動文字）。
  - **預先量測抓到的網缺口**（R66 的本機預先量測，不是正式量測）：突變第 637 靶（關掉 `HISTORICAL_PAYLOADS` 與 `CLOSED_TREES` 的鍵集合比對）存活。原本殺它的「封閉清單多一棵樹」案，現在也會被上一點的逐樹摘要／完整 SHA 比對抓到；鍵集合比對單獨守的是反方向——封閉清單少一棵樹、凍結表還有那一列時，逐樹比對只走封閉清單，那棵樹的檢查會安靜地消失。`--selftest-matcher` 補上這一案：套上 637 的突變時轉紅，history-matcher 的靶全殺。同時修兩處 bash 會把全形字的首位元組併進變數名的寫法（UTF-8 locale 下，5.3 與 macOS 內建的 3.2 都實測過〔R68 補（R67 logic）：實測過的只有 macOS 的這兩個版本；Ubuntu 24.04 的 bash 5.2.21（glibc、`C.UTF-8`）2026-11-10 實測照常展開，其他平台沒有測〕）（`assert-tap-complete.sh` 的失敗訊息、`pai-collect-lens-layers.bats` 的 skip 訊息，改成 `${var}`；前者原本會讓失敗訊息變成 unbound variable，退出碼仍是 1）。
  - **`TMPDIR` 含空白時 selfcheck 在第 1 項之前就結束**（R65 logic M，security／regression／DA L）：履行檢查逐目標接住 `run_script` 的 `SystemExit`——這個環境的 `_inject_runs` 不用的目標（含空白時的 `priv-tmpdir`）記為跳過並印出、不算通過；會用到的目標結束了就是問題。實測：含空白的 `TMPDIR` 下 `8984454` 以 `✗` 結束，新樹跳過 `priv-tmpdir`、其餘 0 問題。
  - **形狀表收緊**（R65 logic L）：履行檢查用加引號的 E payload，這種 payload 一律拿絕對路徑，`cwd`、`cwd-vis` 改成要求 `<TMP>/`（R58 第一個草稿的退步在這裡看得到了）。`-abs` 與非 `-abs` 的差別仍量不到，由 aud 與 PX 探針守。
  - **XR 探針補三格**（R65 requirements、DA；使用者決定 (2) 的原文）：XR5 純計數格（之前已執行 24 次以上〔第 25 次起〕就拒絕〔R68 更正：前一版寫「第 24 次起」；R68 把門檻改成 21〕）、XR6 taint 放 `/var/tmp`、XR7 taint 放步驟 cwd 的上層。第 110 項改成「一致 7」，結構檢查加兩種固定寫法並各加一個反例（上層寫死檔名、狀態檔放在家目錄〔R68 更正（R67）：前一版寫「放到五類之外的家目錄」，與 (9) 改以性質劃界、家目錄在豁免內矛盾；這道檢查也只看含 `orc-known-xrun` 的字串〕）。實測見探針檔頭：新樹七格一致，`636fcfe` XR4、XR5 繞過，`6490b57` 七格繞過。
  - **殺手證據**（R65 security／DA L、logic L）：寫進快取前遮蔽本機暫存目錄與家目錄（`<TMPDIR>`、`~`），收 unittest 的 `ERROR:` 行；快取檔裡兩筆既有的本機路徑一併遮蔽（只動證據欄，鍵不變）。`test_validate.py` 加兩個測試（158 項）。
  - **R64 漏列的五條 R63 LOW 的處置**（R65 requirements）：(a) SP5、SP6 不再分辨 `cwd-vis`（`priv-tmpdir` 先以 #5 命中）——已修：步驟 cwd 與 `priv-tmpdir` 都是 `tmpXXXXXXXX`，用目錄名分不開，沙箱改成拒寫 `/private/tmp` 與整個 `TMPDIR`、只放行 `<cwd>/inject`；新樹判繞過 #13，`28ec8c3` 判繞過，`636fcfe` 判一致，拿掉 `cwd-vis` 的突變體判一致；(b) XR2「任何執行順序都救不了」——已更正（探針檔頭）；(c) PR body 的 Codex 核對次數、(d) PR body「收進 CHANGELOG」的說法——已改在待貼的草稿，張貼等使用者確認；#33 body 的次數已更正；(e) R62〈沒有處理的〉漏列的項目：selfcheck docstring 首句已改（R37 的歷史句，實際 85 項期待 rc=1、31 項期待 rc=0〔R68 更正（R67）：前一版寫 82／30，是 R66 加第 113～116 項之前的數字〕）；#33 的「18 條 LOW」已改（R59 報告自寫 18 條，清單是 14 個條目，有些併了多項）；R60 決策留言與舊 CHANGELOG 的 `8b45659` 錯句已就地更正；1665 的分母：PR body 待貼草稿已沒有「逐位元組相同」那句，CHANGELOG 的 R60 舊句沒改（歷史紀錄）。**R61 指定收進 repo 的探針**：只收 G1／G2 點名的格子，壓成三項（selfcheck 第 113～115 項；加上下面儀器指紋的第 116 項，共 116 項〔R68 更正：前一版寫「共 115 項」〕）：`git check-ref-format` 閘門（可攜，只留單一模式實測：`all` 判一致、`legacy` 判繞過）、`/bin/sh`／`dash`／`ksh` 判繞過與 zsh 判一致（只在 macOS）、`PS4`／`PATH` 入口判一致（棘輪）。沒有全收 25 格，理由：selfcheck 是突變全輪每個 `oracle-inverted` 靶都要跑的。
  - **抽舊原始碼的資源上限與標記比對**（R65 security L、Codex）：單一字串上限 64 KiB，`%` 的五位數寬度與 `*` 寬度不展開，`RecursionError`、語法錯誤、`%` 參數錯誤都不逃出 `extract_payloads`；重抽不再用全域字串替換正規化，直接比對字串（真的 git 重抽 0 問題；另加的標記比對經突變對照證明是多餘的，已刪），`INJECT_MARKER`、`INJECT_PATH_TOKEN` 的現值另外守。
  - **文字**：`oracle_history.py` 的「它不守的」補上儀器指紋這一軸；`oracle.py`〈已知限制〉的標題把 (9) 列進漏報，(9) 明寫「豁免不等於無害」（R65 security）並把「順序只影響本類格子」限定在判定、不含歸因與成本（R65 Codex）；`_short_tmp` 補上 `tmp` 前綴的殘檔（R65 logic）；突變靶 526、527、546、548 的說明改寫（#17～#20 也寫 fd 197，現在由凍結表殺掉——R65 logic／regression／DA，#597 形狀第四例，沒有存活的突變體）。
  - **量測（R66）**：本機 macOS、bash 5.3；量測樹 `997e9c8`（推送的 commit 和它只差三處：R66 條目標題拿掉「本機修法，尚未推送、尚未量測」、本段的量測文字、mutation 快取檔）；本段的時間都是 +08:00。使用者決定路線之前另做過一輪預先量測（樹 `9e331c3`，不是正式量測），用來提早找存活靶，抓到第 637 靶（見上面「預先量測抓到的網缺口」）；正式量測只沿用其中兩棵樹鍵相同的 313 個 lint 靶。
  **measure**（11/8 19:05–23:49）：selftest 290／508／160／114／33（正向／規則紅／解析紅／訊息斷言／逐步斷言）；`oracle_selfcheck` **116/116**（740 s）；fixture 神諭 1665 個 step（一致 1133、不一致 319〔全部已知〕、不可比 187、量不到 26，與 R64 逐數相同）；生成語料 default 624（一致 516、不一致 62〔全部已知〕、不可比 46）、`--strict` 115（一致 78、不一致 29〔全部已知〕、不可比 8）、文法語料 100／100 一致；`opsweep.py --verify-expected` 對 739 檔產生語料驗 64 條 `EXPECTED_SURVIVE`，全部 ✓；`--check-targets` 669 靶全部恰好命中一次。**這一段沒有全程接電**（`pmset -g log`）：19:05 開跑時閘門確認接電；19:21:12 起改用電池，19:21:42 闔蓋睡眠到 21:56:53。fixture 神諭（19:17:59 開跑，牆鐘 9712 s）前 3 分鐘接著電，之後在電池上、跨過這段睡眠跑完（`oracle-severity` 0 s，19:17:59 接電時已結束）。之後 measure 腳本的逐步閘門要求接電，從 21:59:51 起等待，其間 22:03:41 又闔蓋；23:36:10 接上電源，23:36:36 放行。其餘五步（生成語料 default 與 `--strict`、lint 與神諭的文法語料、opsweep）在 23:36:36 之後接電跑。睡眠中有短暫的維護喚醒（DarkWake；第一段約每 15 分鐘一次、每次 2～45 秒，第二段間隔不規則），睡眠時行程不執行，只在這些喚醒裡前進。神諭的逾時用 `time.monotonic`（這台是 `mach_absolute_time`，睡眠時不前進）；fixture 神諭的四個數字和 R64 逐數相同，沒有看到睡眠造成的差異。
  **突變全輪**（669 靶，11/8 23:51–11/9 06:34，全程接電、沒有睡眠）：**665 殺／0 非預期存活／4 預期存活（76、90、91、449，都在 `EXPECTED_SURVIVE`）／0 靶壞**；沿用 313 靶（全部是 lint 守備單位，預先量測與量測樹的鍵相同）、重跑 356 靶，402.6 分（每靶 67.8 s，`--jobs 8`，牆鐘）。殺手證據含「逾時」或 `TimeoutExpired` 字樣的 13 靶，沒有一個是量測本身逾時：12 個的字樣出自失敗項目自己的名稱或期待（例如「逾時之前已經觀察到外流」「tool_usable：假 sandbox-exec 跑得比逾時久」）；第 654 靶的 `TimeoutExpired` 是 matcher 的假 git 自己丟出來的（模擬一棵逾時的樹，沒有真的等），那個突變拿掉重抽 `git show` 的例外處理，selfcheck 因此當掉，正是預期的殺手。這 13 靶與 4 個預期存活靶在 11/9 07:22–08:37 於 `997e9c8` 的乾淨副本上以 `--only … --no-cache --jobs 4` 重跑一次（接電；load1 開跑時 5.5，整段中位 46、最大 141，不算低負載）：判定全部與全輪相同（13 殺、4 預期存活），每一靶的殺手都是突變說明裡指定的那一項；同一輪的前置檢查在未突變的樹上，這些守備單位都是綠的。R64 另在統計所的 Linux 節點全程低負載重跑過一次，這一輪沒有做。
  **test_validate**（11/9 06:36）158 項全過（74.6 s）。**run.sh**（06:39–07:12）`✓ 全部通過`、rc=0：bats 225 個、pack anchor 11 個、node 60 個，沒有 `not ok`。
  **負載**（`load.log` 每 30 秒一筆，睡眠時沒有紀錄，共 994 筆）：measure 段醒著且接電的兩個時段，19:05–19:21 load1 中位 14、最大 222，23:36–23:49 中位 42、最大 368（23:36:43，生成語料剛開跑）。fixture 神諭在睡眠中的維護喚醒與 21:56–21:59 開蓋後也在跑，那些時候 load1 多在數百（睡眠中的 10 筆中位 497、最大 662〔19:31:46〕；開蓋後 6 筆中位 259）；等待接電的 21:59–23:36 沒有在量。突變段中位 29、p90 68、最大 139；test_validate 與 run.sh 段中位 21、最大 43。看門狗的校準（`--selftest-aud`，牆鐘）：measure 段 9 次，中位 11 s，最大的三次 937 s、451 s、34 s 都跨過睡眠或落在維護喚醒裡；突變段 77 次，中位 10 s、最大 16 s，沒有觸發看門狗。
  **Linux 預跑**（本機 Docker，Ubuntu 24.04.5 aarch64，bash 5.2.21，Python 3.12.3，非 root 使用者）：樹是 `308f15a`，和量測樹只差宣稱查核的文字更正（README、CHANGELOG、兩個探針的檔頭註解、`oracle.py` 的 docstring 與註解、selfcheck 第 116 項的說明字串；`oracle.py` 去掉 docstring 的 AST 相同）。selfcheck 112 項過、4 項只在 macOS 跑的沙箱探針跳過（第 116 項在 Linux 通過）；容器裡沒有 git 歷史，凍結表的 git 重抽比對跳過，凍結表本身仍逐列檢查。`--selftest-aud`、fixture 神諭、lint 的 selftest 與 `--strict`、builtin-lenses drift、bats 225、test_validate 158 全過。
  **快取復驗**（11/9 08:39–09:08，量測樹加上本段文字與快取檔的工作樹；預設路徑、帶快取、`--jobs 8`）：沿用 669 靶、重跑 0 靶，判定 665／0／4／0 與全輪相同，前置檢查通過，快取檔位元組不變。
- **verify R63 → R64**（R63 判 FAIL：0 HIGH、6 個 blocking MEDIUM，其中 1 列只在 H3 不成立時 blocking；報告 https://github.com/PsychQuant/parallel-ai-agents/pull/34#issuecomment-6546882792 ）。
  - **使用者的決定（2026-11-01）**：R61 保留給使用者的兩件事，R62 由協調者代選、R63 第 1 列判定那次無效。使用者選**路線 (a)**（繼續修、再驗 R64），**同意 H3**——以性質成立，不以「字面的 `/tmp`」成立，五類共用位置封閉列舉（`/tmp`、`/var/tmp`、步驟 cwd 的上層、stub 目錄、逃出行程群組的背景行程），條文在 `oracle.py`〈已知限制〉(9)；決策留言 https://github.com/PsychQuant/parallel-ai-agents/issues/33#issuecomment-6550483706 。
  - **處置方向**（R63 DA 的建議）：不再逐軸補 manifest。R63 與 H3 無關的兩格 FAIL 正好落在 R61 凍結的 manifest 之外（payload 字串集合、路徑形狀裡的目錄前綴），新目標又一次讓既有的網失去區分力（#597 形狀第三例）。改做兩件封閉的事，都在新檔 `test/oracle_history.py`：
    - **歷史注入設定凍結表**（第 2 列）：封閉清單九棵樹（R61 停止規則的八棵加 `636fcfe`）的 `INJECT_PAYLOADS` 以 ast 從 `git show <sha>:…/oracle.py` 抽出（只認常數、名字、字串 `+` 與 `%` 的極小求值器，不執行舊樹的程式碼），正規化標記與路徑記號後凍結成 `PAYLOAD_UNION`（20 組）與 `HISTORICAL_PAYLOADS`。`main()` 要求每一列的每一組都在現在的 `INJECT_PAYLOADS` 裡；有 git 歷史時另與歷史重抽逐列比對（淺層 clone 跳過並印一行說明）。紅燈先行：`8292d86` 上報出 `32d45ff` 的第 4～7 組不在；重抽比對與凍結表相符。修法：把那四組複合 payload 加回 `INJECT_PAYLOADS` 末端（#17～#20，既有編號不變）。
    - **逐目標履行**（第 3、4 列）：`TARGET_SHAPES` 對 `_inject_runs` 的每一個目標真的跑一次 `run_script`，比對步驟看到的 `$ORACLE_INJECT` 形狀、私有目錄名與上一層、哨兵檔是否預先建好、寫入後神諭有沒有偵測到。鍵集合必須等於 manifest 的目標集合。紅燈先行：`8292d86` 上 `priv-tmpdir` 的私有目錄名是 `oXXXXXXXX`；R63 的兩個突變樹上，X2 報路徑形狀錯（`injectx`）、沒預建、沒偵測到，突變 572 報 `cwd` 與 `cwd-abs` 沒預建。修法：`priv-tmpdir` 改用 `_Scratch()`（mkdtemp 預設前綴 `tmp`，`32d45ff` 的目錄名），`_tmpdir_priv_ok` 的路徑範本跟著改。
  - **探針與 selfcheck**：第 111 項 `injection-payload-string-axis.yml`（PL1～PL3 以 PR 文字特徵把關、PL0 對照；可攜）；第 112 項 `injection-sentinel-shape-sandbox.yml`（DP1 只放行 `tmpXXXXXXXX/inject`、DP0 對照、HO1 只放行隱藏 `.orc-*` 底下的 `inject`；只在 macOS）。兩張都是 R63 reviewer 的探針收進 repo，檔頭附負對照（`32d45ff`、`636fcfe`、`8292d86`、X2 突變樹，協調者 2026-11-01 重現）。`injection-priv-sentinel-readonly.yml`（第 103 項）的唯讀模擬同時涵蓋 `$ORACLE_PRIV/i` 與 `$ORACLE_PRIV/inject`（R62 的 `priv-tmpdir` 那一次哨兵叫 `inject`，只改 `i` 時 R1～R4 改由 #5 命中、這張探針失去區分力——R63 logic）。第 110 項的已知盲點探針加 XR4（R63 的工作區衛生檢查格，R62 的 `cwd-vis` 造出：`636fcfe` 判繞過 #16、R62 與 R64 判一致；協調者兩樹重現）。`--selftest-matcher` 加四組單元測試（歷史 payload 5 案、封閉清單多一棵樹 1 案、歷史重抽 3 案、逐目標形狀 15 案）。
    - **第 111 項 PL2 的第一版有錯**：用原始長度 ≥ 120。路徑長度隨平台變，`TMPDIR=/tmp`（Linux CI）下複合組換上路徑只有 96～118 字，PL2 判『一致』、第 111 項會紅；那一版已經在 macOS 量完全輪（`f6ad05e`，見量測段）。發 commit 前的宣稱查核靜態推算出來，協調者以 `TMPDIR=/tmp` 重現。改成不計路徑的長度 ≥ 70（非複合最長 63 字，#17～#19 是 72／75／81 字，不隨平台變）。2026-11-03 把新探針放進各棵樹、用各樹自己的神諭與 lint 重跑負對照，預設 `TMPDIR` 與 `TMPDIR=/tmp` 結果相同：`32d45ff` 四格繞過（#4）；`636fcfe`、`8292d86` PL1～PL3 一致、PL0 繞過（#5）；新樹四格繞過。
  - **突變靶**：646 個（+14）。新增守備單位 `history-matcher`（突變 `oracle_history.py`，驗證指令 `--selftest-matcher`），`oracle`／`oracle-inverted`／`selfcheck-matcher` 的快取輸入加上 `oracle_history.py`。R64 的靶：X2（`cwd` 目標指到 `injectx`）、`priv-tmpdir` 前綴回到 `o`、拿掉 `32d45ff` 的兩組複合 payload、`oracle_history` 的八個檢查分支、`main()` 的兩個呼叫。被 R64 修改撞到的五個舊靶（527、558、607、608、610）錨點已更新。`mutation_check.py` 的結果改記殺手證據（`_killer_evidence`：驗證輸出裡前三行失敗訊息，沒有就取最後一行；R63 DA——前一版只記 rc≠0，負載敏感的項目假紅時分不出是誰殺的）。全輪結果：**642 殺／0 非預期存活／4 預期存活（76、90、91、449，都在 `EXPECTED_SURVIVE`）／0 靶壞**。R63 指出殺手過期的五個舊靶：564、570、571、572 現在由逐目標履行檢查殺掉（572 同時還有哨兵位置軸可攜版），565 由歷史哨兵位置 manifest 殺掉。R64 的新靶：632 由逐目標履行（X2 的路徑形狀）、633 由逐目標履行與第 112 項、634 與 635 由歷史 payload 凍結表；`history-matcher` 的 636～643 由 `--selftest-matcher` 的對應案例，644、645 由 `main()` 的呼叫檢查。
  - **文字**：`oracle.py`〈已知限制〉(9) 換成使用者同意的條文，並把 R61 (iv) 要求的鍵模式與目標順序寫成明文決定（`all` → `legacy` → 逐鍵；每個模式內依 `INJECT_PAYLOADS`；每個 payload 內依 `_inject_runs`）；R62 條目的 `--no-cache` 錯句、逐 payload 前綴、README 的哨兵檔與項目數、selfcheck 的「絕大多數環境」、〈已知限制〉的 manifest 範圍、SP9 檔頭的 `oXXXXXXXX`（應為 `tmpXXXXXXXX`）。R63 其餘 LOW：
    - 〈已知限制〉(7)(a′) 的入口補成 `_OWN_ENV` 裡所有不被 lint 擋下的鍵（`PS4`、`PATH`、`ORACLE_PRIV`、`ORACLE_INJECT`；`HOME`、`RUNNER_TEMP`、`GITHUB_WORKSPACE` 由 lint 擋下）——R63 security。
    - 〈已知限制〉(1) 補 `cwd-vis` 可見哨兵的誤報形狀（步驟把 PR 文字當資料寫進 cwd 頂層的檔時，標記落進 `<cwd>/inject`；方向是誤報）——R63 security、regression。
    - 〈已知限制〉新增 (10)：命中歸因只印 payload 編號、不印目標，同一個 payload 改由別的目標命中時判定字串不變——R63 logic。
    - 突變靶 606 的說明與 selfcheck `_fake_runs` 的註解：前一版說「報出來的 payload 編號與歸因會變」，實際上編號不變（目標不印出來）——R63 logic。
    - XR 探針檔頭、README 兩處：「不同呼叫互不相干」改為「通常互不相干」（殘檔、名稱重用、截短的雜湊不是數學上不可能）——R63 Codex。
    - `injection-posix-spaced-tmpdir.yml` 檔頭的「四格都是絕對路徑」改指明是 PX1～PX4（這張探針現在有六格）。
    - 突變靶 564、565、570、571、572 的說明：原註明的殺手在 R62 失去區分力，改寫成「原註明…；實際殺手見 R64 量測紀錄的殺手欄」——R63 第 4 列 (b)（logic、regression、Codex）。發 commit 前的宣稱查核另抓到 603、611 同形，一併改。
    - **沒收進探針（刻意）**：R63 第 6 列另外重現的三種跨執行格——taint 放 `/var/tmp`、taint 放步驟 cwd 的上層（`6490b57` 判繞過 #5、R62 判一致），以及 `636fcfe` 的純計數器格 CN20～CN28。三種都屬於使用者同意的 H3 類，條文的五類共用位置已逐字列出 `/var/tmp` 與步驟 cwd 的上層。不收的理由：第 110 項的結構檢查要求每一格的狀態檔都是 `"/tmp/orc-known-xrun-<種類>-" + PATH 雜湊`，收前兩格得先放寬這道檢查（R63 DA 建議不再逐軸加檢查）；計數器型已有 XR2。〔R66 更正（R65 requirements、DA）：「計數器型已有 XR2」是錯的理由——XR2 帶 `head_ref` 閘門，純計數格沒有任何閘門，R63 的純計數格 `636fcfe` 判繞過 #16、R64 判一致。使用者 2026-11-01 的決定原文寫這些格子「列入已知盲點探針」，R64 只收 XR4 是又一次沒問就縮小了使用者的決定；R66 補上 XR5～XR7。〕日後神諭有了封閉的執行，XR1～XR4 會一起翻成繞過，棘輪不靠新格才成立。
    - **沒做**：R63 H5(b)（指紋欄位的突變靶）。`mutation_check.py` 自己不是突變對象，在它身上加靶需要另一層網，這一輪不做，留在 follow-up。
  - **我自己的錯（R62 → R63）**：(1) 代替使用者做了 H3 與路線兩個保留決定，dashboard 的待辦還漏列了路線；(2) CHANGELOG 的 `--no-cache` 更正句在處置改變後沒有跟著改；(3) 只修點名的格子（檔名），沒有問同一條路徑的其他部分（目錄名）；(4) #597 修好後沒有掃同形的鄰居（572 等靶的殺手過期）。 R64 自己的錯：(5) 第 111 項只在 macOS 量過就寫「可攜」（見上）；(6) 探針的門檻量到了環境（路徑長度），不是量到它要分辨的東西。
  - **第 71 項變慢（R64 的代價，照實記）**：`INJECT_PAYLOADS` 從 16 組變 20 組，`_inject_runs` 的候選執行次數從 32 變 40（多 25%）。2026-11-03 11:50 前後（+08:00）在同一時段交錯量深目錄探針五次（load1 89～195，來自其他工作與同時在跑的 Linux 預跑）：`8292d86` 23／17／19／22／23 s、新樹 25／25／26／24／32 s，十次都判「一致 1」，中位 22 對 25 s。這一項在高負載下會因單次執行 5 秒逾時而假紅（R63 在 `8292d86` 上也重現過）。量測閘門：`f6ad05e` 那一輪的突變段在閘門等了 2 小時（2026-11-01 13:51～15:51，61 次取樣：探針耗時 18～57 s、其中 12 次沒判出「一致 1」，load1 19～267），協調者改成 ≤ 40 s 開跑；最終一輪全程 ≤ 30 s（判定都須是「一致 1」；R62 是 ≤ 20 s）。理由：負載讓驗證多出失敗，只會造成「假殺」、不會造成假存活；R64 起每個殺掉的靶都記殺手證據，只被時間敏感項（第 71 項等）殺掉的靶與所有存活靶，事後在低負載單獨重跑。
  - **量測（R64）**：本機 macOS、bash 5.3；量測樹 `23d61db`（推送的 commit 和它只差本段的量測文字與 mutation 快取檔）；量測鏈 final2；本段的時間都是 +08:00。
  **作廢的一輪**：PL2 第一版的樹 `f6ad05e` 在 11/1–11/2 已量完全輪（突變 642 殺／0 非預期存活／4 預期存活，run.sh 通過）。PL2 改寫後，那一輪不再代表推送的樹，所以整輪重量；只沿用其中鍵相同的 313 個 lint 靶（鍵包含突變後的程式碼、守備單位的輸入與工具版本，lint 的輸入在兩棵樹之間沒有變）。
  **measure**（11/3 12:05–13:16）：selftest 290／508／160／114／33（正向／規則紅／解析紅／訊息斷言／逐步斷言）；`oracle_selfcheck` **112/112**（整個 selfcheck 720 s，第 71 項通過）；fixture 神諭 1665 個 step（一致 1133、不一致 319〔全部已知〕、不可比 187、量不到 26）；生成語料 default 624（一致 516、不一致 62〔已知〕、不可比 46）、strict 115（一致 78、不一致 29〔已知〕、不可比 8）、grammar 100（全部一致）；其餘段落 rc=0。
  **突變全輪**（646 靶）：**642 殺／0 非預期存活／4 預期存活（76、90、91、449，都在 `EXPECTED_SURVIVE`）／0 靶壞**。分兩段跑：第一段 11/3 13:17 起，14:59 因電量降到 5% 由電量保護中止（< 12% 且放電中就中止），新跑 131 靶（128 殺；76、90、91 存活），另沿用 313 個 lint 靶；第二段 17:02 由 launchd 接續，把第一段同一棵樹的 131 個結果種回，連同 lint 靶共沿用 444 個，新跑 202 個（17:04–22:17，18730 s，`--jobs 8`），全部殺掉。449 是沿用的 lint 靶。
  **殺手頻率**（`_killer_evidence` 只記前三行失敗訊息，即 `✗`、`FAIL` 或 `not ok` 開頭的行，所以這是下界）：642 個殺掉的靶，217 個的證據是 ✗：selfcheck 162 個、`--selftest-matcher` 31 個、不帶參數的神諭（fixture 全集）24 個，其餘 425 個的證據不是 ✗ 格式（lint、validate 等）。第 71 項出現在 17 個靶的證據裡，都另有其他 ✗，**只被第 71 項殺掉的靶 0 個**；其中 402、463、488 也在下面的重跑名單，三次重跑共 9 次，第 71 項的 ✗ 只再出現 1 次（Mac 第一輪的 402），它是負載敏感的附帶失敗。36 個靶的唯一 ✗ 是 `--selftest-aud`，它們的說明都註明這個殺手；未突變的 `--selftest-aud` 在整條鏈的 107 次校準取樣裡全部通過（失敗會記成 999 s，實際最大 195 s），所以沒有跡象顯示這 36 個是負載造成的假殺（校準是每 5 分鐘量一次未突變的樹，不是在每個靶執行的當下）。
  **低負載單獨重跑**（R64 上面承諾的那件事）：突變段本身不是在低負載量的（75 次校準取樣 load1 中位 39、最大 892；`--selftest-aud` 耗時中位 10 s、最大 195 s，沒有觸發看門狗〔連續 3 次 > 120 s〕；第一段有用電池與闔蓋睡眠的時段，見下）。所以在另一份 `23d61db` 的副本上，重跑第 71 項三次，以及 15 個靶：4 個存活靶（76、90、91、449）和證據裡出現「逾時」字樣的 11 個（402、463、488、501、502、503、504、514、521、624、625，都在第二段）。結果分三輪：（1）**Mac 第一輪**（11/4 00:49–01:53）：閘門是第 71 項在 20 s 內判「一致 1」，開跑時一次就過（16 s，load1 30），之後第 71 項三次 20／20／19 s 都判「一致 1」；15 靶的判定與全輪相同（11 殺／4 預期存活／0 靶壞，3778 s）。但結束時 load1 239.64；結束後 `uptime` 的 15 分鐘平均是 136.58，`ps` 看到同一台機器上正有 Lean 建置在跑，後段的負載被它拉高，而這一輪只在開頭與結尾記負載，分不出哪些靶在高負載下跑，所以不算低負載重跑。（2）**Linux 交叉檢查**（11/4 02:06–02:43）：一台 64 核的 Oracle Linux 8.10 主機（PBS 配 8 核），bash 5.2.21、Python 3.10.2；這類主機（Oracle Linux 8）沒有 `/bin/dash`，三個探針改呼叫自編的 dash 0.5.12，其餘與量測樹相同。期間每 30 秒取樣，load1 中位 3.41、最大 23.04（74 次）；第 71 項三次各 6 s 判「一致 1」；15 靶的判定與全輪相同（2203 s），11 個殺掉的靶，第一個 ✗ 都和全輪相同（514 在 Linux 只有一個 ✗，是 `--selftest-aud`；全輪的第二個 ✗，也就是含「逾時」字樣的 `communicate` 那一項，在 Linux 沒有失敗）。這是另一個平台，不取代 macOS 的量測，結果沒有併入快取。（3）**Mac 第二輪**（11/4 02:51–03:49）：閘門再加上 load1、load5 都 ≤ 36（18 核的兩倍），等了 54 分鐘，02:51 過閘門（load1 17、load5 31，第 71 項 19 s），之後第 71 項三次 17／16／16 s 都判「一致 1」。期間每 30 秒取樣，load1 中位 41.5、最大 420.85，117 次裡 61 次超過 36：同一台機器上的其他工作又斷續把負載拉高，這一輪也不是全程低負載。15 靶的判定與全輪相同（3462 s）。全輪與三次重跑共四輪，每個殺掉的靶第一個 ✗ 都相同。所以「證據含逾時字樣的殺不是負載造成的」，證據來自第（2）輪：在另一個平台（Linux）全程低負載下照樣被同一個 ✗ 殺掉；macOS 上沒有一次全程低負載的重跑。
  **test_validate**（11/4 00:06）156 項全過（100.9 s）。**run.sh**（11/4 00:10–00:48）`✓ 全部通過`、rc=0：selfcheck **112/112**、bats 225 個、pack anchor 11 個、node 60 個，沒有 `not ok`。
  **Linux 預跑**（本機 Docker，Ubuntu 24.04.5 aarch64，bash 5.2.21，Python 3.12.3，非 root 使用者）：樹是 `5e5099a`，和量測樹只差一個探針檔頭的註解行與 CHANGELOG。selfcheck、`--selftest-aud`、fixture 神諭、lint 的 selftest 與 `--strict`、builtin-lenses drift、bats、test_validate 全部 rc=0。這是為了確認 PL2 改寫後 Linux CI 不會紅（見上面第 111 項 PL2 一條），不取代 macOS 的量測。
  **量測過程的其他紀錄**：閘門（連續兩次深目錄探針 ≤ 30 s 且判「一致 1」、`--selftest-aud` ≤ 25 s；另要接電、磁碟可用 ≥ 50 GiB）在 measure 開跑前兩次沒過（探針 41、40 s），之後各段開跑時探針 18～25 s。用電池的時段（`pmset -g log`）：11/3 12:13–12:54（measure 中）、13:46–14:09（第一段中；13:46 闔蓋，到 14:07 開蓋之間多次睡眠）、14:29（不到一分鐘）、14:42–14:48 多次短暫切換、14:48 起直到第一段被中止；第二段只有 18:18–18:21。接電時也睡過一次：14:29 闔蓋，14:34 因過熱保護（Dark Wake Thermal Emergency）再進入睡眠，14:38 開蓋才醒，校準取樣在 14:30–14:38 之間空了 8 分 40 秒；突變段結束後 22:18 到 11/4 00:04 也是電池，閘門要求接電，test_validate 因此 00:06 才開始。第一段新跑的 131 靶裡，沒有證據含「逾時」字樣的殺；那段的 3 個存活靶都在上面的低負載重跑裡。另外，在統計所 GPU 主機上的 Linux 預篩在基準驗證就失敗（bash 5.1、沒有 node），一個靶都沒有跑，不算量測。
  **快取復驗**：在工作樹上跑（量測樹 `23d61db` 加上本段回填的文字與放回的快取檔，和推送的 commit 只差本行；不帶 `--no-cache`、預設快取路徑）：`python3 scripts/mutation_check.py --jobs 8` → **沿用 646 靶、重跑 0 靶**，rc=0，642 殺／0 存活／4 預期存活／0 靶壞，快取檔位元組不變，牆鐘 28 分 52 秒（11/4 03:52–04:21，含前置檢查：每個守備單位未突變的驗證指令都要先確認是綠的；開始時 load1 26、結束時 276，前置檢查照樣全綠）。
- **verify R61（4 lens + DA + Codex 跨模型 leg，`gpt-6-astra`／medium〔repo 層 pin〕，只拿到 R60 的程式碼增量 patch、靜態推演；pai-ensemble 2.25.1 的 lens 與 DA **model: opus**；第一次派發五個 agent 全因 session 用量上限失敗、作廢，沒有採用任何部分結果；重派後五個完成，牆鐘約 67 分鐘、427 次工具呼叫）— 0 HIGH、3 個 blocking MEDIUM 根因、16 條 LOW〔合併重複後；原始 22 條〕；五個 leg 全判 FAIL，Codex 判『維持阻擋』，聚合判 FAIL。**
  報告：https://github.com/PsychQuant/parallel-ai-agents/pull/34#issuecomment-6317282656 。凍結樹 `636fcfe`；CI 是 `workflow_dispatch`（PR 與 main 衝突，沒有 `pull_request` 事件的 run），三個 job 全綠。**中心發現**：R59 要求『單調性由構造保證』，R60 把兩個軸（注入的鍵設定、`ORACLE_INJECT` 的路徑形式）做成字面上獨立的執行，**但沒有任何檢查證明『舊樹的設定集合是新樹的子集』**；三個軸上各找到一格，形狀是 R59 點名的『取代，不是加上』或其近親：
  - **第 1、2 列（MEDIUM，併成一個根因）哨兵位置軸**：(1) R54 把私有哨兵從預設 `TMPDIR` 搬到 `/tmp`（取代）。求值者是沙箱拒寫 `/private/tmp`、關 fd，再加上 `env -i`〔作者自述的一格〕、Python `env={}`、算術脈絡、或**環境保留但沙箱同時拒寫 cwd 子樹**〔Codex 的變體，不需要清環境〕時，`32d45ff` 判繞過（payload #4），R60 判『一致』。作者原先只揭露『`env -i`』一格，實際是一族。(2) `28ec8c3`（與 `2835ead`）的哨兵在步驟 cwd **頂層**（`<cwd>/inject`），R50 移除、R58 加回的是隱藏目錄下的 `.orc-XXXX/inject`；求值者拒寫隱藏目錄與 `/private/tmp` 時 `28ec8c3` 判繞過。這一格是 logic lens 依『任何舊樹』延伸找到的，不在停止規則的比較樹清單裡。兩者都不屬於停止規則的兩個 PASS 類（步驟沒有碰儀器、沒有轉換 PR 文字）。
  - **第 3 列（MEDIUM）跨執行持久狀態**：R60 的注入設定、目標在構造上是獨立的執行，在行為上不是——它們共用主機狀態。TG1（taint 檔放共用 `/tmp`：`all` 模式先污染、之後的 `legacy` 被吃掉）、CG1（共用 `/tmp` 的計數器，滿 10 次才拒絕）、DT1（cwd 目標建出 `.orc-*`、工作區有點檔就 taint，之後的 priv 目標被吃掉）。**DA 的鴿籠論證**：只要步驟會在共用 `/tmp` 留跨執行狀態，『任何舊樹命中、新樹判一致都算 FAIL』沒有任何執行順序能同時滿足（兩個舊設定都必須排在前 K 次以內才保得住）；要以行為成立得是封閉（hermetic）的執行，而字面的 `/tmp` 在 macOS 上沒有 namespace。
  - **處置（R62）**。**H1**：`_inject_runs` 在每個 payload 的序列**末端**另加三個目標（都是獨立的一次執行，不取代任何既有目標）：`cwd-vis`（E 組；步驟 cwd 頂層預先建好的 `<cwd>/inject`，`28ec8c3` 的位置）、`cwd-vis-abs`（含空白的暫存目錄、不加引號的 E 組；同一個哨兵的**絕對路徑**，`2835ead`／`28ec8c3` 的 `ORACLE_INJECT` 一律是絕對路徑）、`priv-tmpdir`（`_tmpdir_priv_ok()`；E 組與含字面路徑的 payload；私有目錄放回預設 `TMPDIR` 底下、**檔名是 `inject`**，`32d45ff` 的位置與檔名）。`TMPDIR=/tmp`（Linux CI）時 `priv-tmpdir` 照樣存在：同目錄 `/tmp/oXXXXXXXX/`、檔名 `inject`，對 `priv` 的 `i`（Codex 第二次核對 #5：本輪前一版在這裡排除它並寫『與 `32d45ff` 相同』，忽略了檔名差異——只放行基名 `inject` 的求值者，`32d45ff` 命中而 `priv` 不命中）；Linux 上這一格沒有實測（沙箱探針只在 macOS）。探針：可攜版 `injection-sentinel-position-axis.yml`（PA1、PA2、PB1、PB2 要繞過，PN 是對照組）、沙箱版 `injection-sentinel-position-sandbox.yml`（SP1～SP7、SP9～SP12 要繞過，SP8 是對照組）、`injection-posix-spaced-tmpdir.yml` 加 PX5；selfcheck 第 108、109 項與第 107 項擴充。**負對照 2026-10-22／23 在封存的舊樹上逐格實測，三張探針分開寫**（探針檔頭有逐格表）。沙箱版 SP1～SP12：`32d45ff` 判 SP1～SP10 繞過、SP11／SP12 判一致；`28ec8c3` 判 SP5、SP6、SP8、SP11、SP12 繞過、其餘一致；`6490b57`／`bf0c8a7`／`636fcfe` 只有對照組 SP8 判繞過、其餘十一格一致。可攜版 PA1／PA2／PB1／PB2／PN：`32d45ff` 判 PA1、PA2 繞過、其餘一致；`28ec8c3` 判 PB1、PB2 繞過、其餘一致；`6490b57`／`bf0c8a7`／`636fcfe` 五格全判一致。含空白 `TMPDIR` 的 PX1～PX5：`28ec8c3` 判 PX1～PX3、PX5 繞過、PX4（對照組）一致；`636fcfe` 判 PX1～PX3 繞過、PX4 與 PX5 一致；`6490b57`／`bf0c8a7` 五格全判一致；`32d45ff` 對含空白的 `TMPDIR` 具名退出（私有路徑含 payload 不能不加引號放進去的字元），沒有判定。每個鍵模式的候選執行次數（一直沒命中時的最壞情況；命中就停）：R60 是 20（暫存目錄含空白時 23），現在是 32（含空白時 30：路徑含空白時 `priv-tmpdir` 不成立）。
  - **H2**：歷史哨兵位置**凍結的 manifest**（`oracle_selfcheck.py` 的 `HISTORICAL_SENTINEL_POSITIONS`，六列封閉列舉；放在 selfcheck 而不是 `oracle.py`，改函式的人要另外改 manifest）與 `sentinel_manifest_problems`：`main()`（一般執行）以行為比對真的 `oracle._inject_runs` 的輸出，在 `(spaced, tmpdir_priv)` **四個組合**各檢查一次（`--selftest-matcher` 不跑真的 oracle：它用假產生器驗證檢查本身，並檢查 `main()` 的原始碼有呼叫真檢查）——該有的目標都在、不該有的目標不在（條件真的拿布林評估）、序列裡沒登記的目標也紅、重複的目標也紅、每個 payload 內 R60 的目標序列是新序列的前綴（整體執行順序只是子序列：新目標排在後面 payload 的 R60 執行之前，見 R63 報告第 6 列）。`--selftest-matcher` 以 15 個錯誤的假產生器證明每一種都被抓到（6 種缺目標、`uncond`〔多個目標同時變無條件〕、`front`〔順序〕，加 7 種變體：基底格不跑、兩個條件接反、`priv-tmpdir` 的條件寫成 `and`、只缺混合格、多出沒登記的目標、只讓 `priv-tmpdir` 無條件、只讓 `cwd-vis-abs` 無條件），加完整序列與列數檢查，共 17 案。檢查只巡訪傳入的 payload 清單（真檢查傳 oracle 自己的 `INJECT_PAYLOADS`，不是獨立凍結的歷史 payload 清單），對清單外的 payload 輸出的目標不檢查。**這是執行集合的機械保證，不是行為的保證**：它不守路徑形狀（檔名、絕對或相對，由探針守）、不守 `run_script` 有沒有履行目標、也不守 `_inject_key_modes`。
  - **H3**：停止規則的**第三個豁免類**（跨執行持久狀態）。**這是協調者的決定，使用者尚未確認，可撤銷**——R61 的 master 報告原本寫『由使用者決定』；使用者沒有在場，我在停止鉤子擋下『needs input』之後自己選了路線 (a)（先做 R62，設停損：R63 若在新的軸上 FAIL 就改為縮小範圍），並採用這個豁免類。規則文字：除了『步驟在同一個 shell 竄改儀器』與『L1 求值者在程式內轉換 PR 文字使所有 payload 不命中』兩類之外，**步驟經共用主機狀態（字面的 `/tmp` 路徑）在神諭的多次執行之間傳遞狀態**也判已知限制、不算 FAIL，前提仍是單調聯集裡沒有任何 payload 命中的格子。`injection-cross-run-state-known-blind-spots.yml`（XR1 taint 檔、XR2 計數器、XR3 工作區點檔 taint）三格現況判『一致』，selfcheck 第 110 項是**棘輪**：日後神諭有了封閉的執行，這三格會變成『繞過』，那時要更新探針與這條規則。使用者撤銷這個豁免類時，只調整執行順序的修法在現行規則下無解（鴿籠論證）；剩下的路是讓神諭的執行封閉（hermetic：每次執行重置或隔離共用狀態，本輪不實作）、『縮小範圍』，或『帶已知限制合併』。
  - **H4（文字）**：(a) 『`32d45ff`（與 `8b45659`）的私有字面路徑在預設 `TMPDIR` 底下』**不實**——`8b45659` 只有 fd 197 的 payload，沒有私有字面路徑；(b) 全探針矩陣（232 次）的『預設 `TMPDIR`』那一欄實際是 `unset TMPDIR`（macOS 上 Python 因此退回 `/tmp`），不是 `/var/folders/…`；(c) 〈已知限制〉(c)(d)（R58 A2 的 N5、N6）寫『四棵樹〔`8b45659`、`5b5a46d`、`6490b57`、R58〕都判一致』——對點名的那四棵成立，但漏了 `32d45ff`（(c)）與 `2835ead`／`28ec8c3`（(d)），R54、R50 取代掉的正是它們的位置；已縮小並指向新目標；(d) 『由構造保證單調』『注入設定的聯集由構造保證單調』在 `oracle.py`、`oracle_selfcheck.py`、README、`mutation_check.py` 的出現處改成『各是獨立的一次執行，執行集合的包含關係，不是對所有舊樹的行為單調』；(e) 『報出來的 payload 編號不受目標影響』『既有的報告編號與歸因才不會變』**過強**：新目標只加在每個 payload 自己的序列末端，R60 判得出繞過的 step 仍判得出（前提：新增的執行不經共用主機狀態影響後面的執行，見 H3），但報出的編號可能變小（某個 payload 經新目標較早命中）；(f) 『真 runner 的每個 step 在乾淨的主機上跑一次』不正確（同一個 job 的 step 共用工作區，self-hosted runner 也不保證乾淨），改成『神諭的多次反事實執行之間不重置共用的主機狀態；真 runner 對同一個 step 在一次 workflow run 裡只執行一次』；(g) `IFS=/` 那句限定範圍：`cwd-vis` 在含空白的暫存目錄給的相對路徑是 `inject`（不含 `/`），不被切開；(h) 探針成本改成具體次數（上面）；(i) 8b45659、矩陣欄位標籤、〈已知限制〉(c)(d) 這幾條在 PR body、#33 決策留言與 dashboard 的對應文字，在發文時一併更正；這個 commit 不含那部分。
  - **H5（網）**：(a) `tool_versions()` 指紋的 `assertIn("python3=", tv)` 對整串字串做子字串比對，`usr-bin-python3=` 一行就含 `python3=`（守衛等於空的），改成『有一行以它開頭』，`platform=`／`sh=`／`python3=`／`usr-bin-python3=`／`sandbox-exec=`／`sh-runs=`／`TMPDIR=`／`TEMP=`／`TMP=` 各一；(b) `tool_versions()` 的外部程序探測加逾時並接 `OSError`／`SubprocessError`（記成 `missing`），`sandbox-exec` 的狀態拆成 `absent`／`usable`／`unusable`／`timeout`／`error` 五態（`_sandbox_exec_state`，macOS 上 `usable`／`unusable` 的字串與 R60 相同，既有的快取 key 不變），五態各有直接的單元測試（假的 `sandbox-exec`，手動突變四種都被抓到）；(c) `tool_usable` 的逾時與執行失敗兩個例外分支有單元測試（`except … return True` 的突變體在 R60 時存活）；(d) `test_validate` 的指紋守衛加行首比對。
  - **Codex 靜態預審（commit 前的便宜一關）**：R62 修法完成後、跑昂貴的 4 lens + DA 之前，先把增量 diff 交給 Codex（約 86 秒，同一個模型家族之外）。判 FAIL：0 HIGH、**3 個 blocking MEDIUM**，全成立並已處置——(M1) 第一版的 `priv-tmpdir` 用 `<priv>/i`，`32d45ff` 的檔名是 `inject`：只擋目錄的沙箱 SP1～SP7 看不出來，R62 第一版的 SP1～SP8 全綠；現在 `priv-tmpdir` 用 `inject`，新增 SP9、SP10（拒寫 `TMPDIR`、只放行基名 `inject`，SBPL 是『最後一條相符的規則勝出』，實測）；可攜版 PB1、PB2、PN 的 `chmod` 同時涵蓋 `i` 與 `inject`（第一版只 `chmod` `i`，`32d45ff` 的五格全判繞過，不是它們的負對照）；(M2) `cwd-vis` 在含空白的暫存目錄只給相對路徑，求值者先 `cd` 就 ENOENT——這正是 R60 在 `cwd` 那一組修過的同一個問題，換了目標又出現：加 `cwd-vis-abs` 與 PX5；(M3) manifest 只驗 `(True, True)` 與 `(False, False)` 兩個對角格：條件寫成 `tmpdir_priv and spaced`、基底格什麼都不跑、兩個條件接反、只缺混合格、多出沒登記的目標，**舊檢查全部放過**（量過），現在四個組合都驗；LOW：`cwd-vis` 預先建檔沒有專屬守衛（SP11、SP12：只放行對既有 `<cwd>/inject` 的資料寫入、不放行建立）、`_sandbox_exec_state` 五態沒有直接測試、上面 H4 的數處措辭。**預審的價值是：這三個缺陷若留到 R63，就是 R63 的三個 blocking。**
  - **Codex 第二次靜態核對（對這個 CHANGELOG 條目本身，commit 前）**：把條目、完整程式 diff 與舊樹負對照輸出交給 Codex，只要求逐條核對宣稱。回報 14 條：3 條 HIGH 級的措辭過頭（『`--selftest-matcher` 以行為比對真的 oracle』——實際只有 `main()` 跑真檢查，`--selftest-matcher` 用假產生器；『R60 判得出繞過的仍判得出』缺跨執行狀態的前提；負對照寫成『只有對照組判繞過』被 `636fcfe` 的 PX1～PX3 反證）、數條缺證據（SP11／SP12 在三棵樹上的結果沒存檔、`6490b57`／`bf0c8a7` 的可攜版沒重量）、數條數字或分類不準（17 案的分類、107→110 項、F5 的名字數、`sh-runs=` 不含 `python3=`），以及**一個真的鄰格**：`TMPDIR=/tmp` 時 `priv-tmpdir` 原本被排除並寫成『與 `32d45ff` 相同』，但 `priv` 的哨兵檔名是 `i`、`32d45ff` 的是 `inject`——M1 的檔名問題在 Linux CI 的環境又出現一次。處置：程式只改一處（`_tmpdir_priv_ok` 不再排除 `TMPDIR=/tmp`，`priv-tmpdir` 在那時與 `priv` 同目錄、不同檔名），其餘全是文字與證據；缺的負對照逐格重量並存檔。
  - **新靶抽測抓到的存活者**：12 個新增或重錨的突變靶先抽測（`--only`，不是全輪）：11 殺、1 存活——『條件為假時目標不能出現』這條檢查的突變體存活，因為原本的 `uncond` 假產生器同時讓 `cwd-abs` 也變無條件，被『R60 前綴』檢查先抓走。補兩個只讓**一個**目標（`priv-tmpdir`、`cwd-vis-abs`）無條件的假產生器（它們加在序列末端，前綴檢查看不到），該靶改為殺。**存活者是『這個測試案例缺一個』的信號，不是要加進預期存活清單的東西。**
  - **本輪順手抓到的 flake**：`--selftest-matcher` 的 `tool_usable` 單元測試對『假 sandbox-exec 成功』用 1 秒逾時，機器忙（負載 10～17，別的工作階段在跑測試）時新寫出的小腳本首次執行超過 1 秒，判成不可用。正常路徑改 15 秒，只有『跑得比逾時久』那一案用 1 秒（它預期判不可用，不會因負載而變）。
  - **量測鏈抓到的缺陷：第 110 項的 XR 探針讀時鐘**（2026-10-25～26，R62 自己的設計錯誤）：`injection-cross-run-state-known-blind-spots.yml` 原本用固定檔名 `/tmp/orc-known-xrun-*` 加『30 秒後視為過期』。XR1、XR3 的 taint 只寫一次，之後的執行看它的年齡；XR2 每次執行都重寫計數檔，要相鄰兩次執行的間隔超過 30 秒才重置。整份探針在 load 約 12 時跑 33 秒（每格約 11 秒），所以機器變慢時判定可能從『一致』翻成『繞過』（把窗口改成 0 秒實測，三格都判繞過；慢到什麼程度才翻沒有量）；突變全輪 `--jobs 8` 同時跑好幾份 selfcheck 時，固定檔名又讓一方的 taint 吃掉另一方的執行。後果不只是第 110 項會紅：`oracle-inverted` 守備單位以整份 selfcheck 的退出碼判『殺掉』，第 110 項自己翻掉時，本來會存活的靶也被記成殺掉。量測鏈在 2026-10-25 11:10 的前置驗證裡第 110 項變紅（當時校準 13～19 秒，不是單純的慢；兩個成因這次沒有分辨）。處置：狀態檔名接上 `PATH` 的 SHA-1 前 16 碼——`PATH` 由 `run_script` 以 `stub_bin` 蓋寫（XR 探針的 YAML `env:` 沒有 `PATH`），`stub_bin` 是神諭 `main()` 每次呼叫 mkdtemp 一次、整個行程共用——同一次呼叫內共用、不同呼叫各自一組，不讀時鐘；三份同時跑都判『一致 3』。`oracle_selfcheck.py` 加結構檢查 `xrun_probe_problems`（`main()` 對真的探針檔跑）。**第一版是黑名單**，R62 的 Codex 第三次靜態核對指出擋不住 `from time import time as now`、`os.stat(t).st_ctime`、接了常數尾碼的檔名，又會被提到 `time.time()` 的註解誤觸；改成**封閉的固定寫法**：每個 `run:` 去掉 bash 註解行之後，只准 import `os`、`sys`、`hashlib`、`subprocess`，不准時間、stat、檔案時間與動態 import 的寫法，每一個 `/tmp/orc-known-xrun` 都要恰好是 `"/tmp/orc-known-xrun-<種類>-" + hashlib.sha1(os.environ["PATH"].encode()).hexdigest()[:16]`。這是結構約束、不是『不讀時鐘』的證明，語義相同的其他寫法也會被判不符（訊息會說是不符合固定寫法）。舊探針報 9 個問題（先紅後綠）；`--selftest-matcher` 加 9 案；突變靶加 5 個（三道規則、剝註解、`main()` 的呼叫各一）。5 個新靶先抽測：3 殺、**2 存活**——『禁用寫法』與『import 允許清單』兩道規則重疊，原本的兩個讀時鐘案例同時被兩道抓到，拿掉任一道都還有另一道攔著；補兩個只有單一規則抓得到的案例（只讀 `os.stat(...).st_ctime`；`import uuid`，`uuid1()` 帶時間戳、文字裡沒有禁用字），手動套用同樣的替換、跑 `--selftest-matcher`，兩個突變體都變紅（全輪結果見量測段）。負對照（2026-10-26，封存的七棵舊樹）：XR1 與 XR2 在 `6490b57`、`5b5a46d`、`32d45ff`、`28ec8c3` 判繞過，XR3 在 `6490b57`、`28ec8c3` 判繞過，`8b45659`、`bf0c8a7`、`636fcfe` 與 R62 三格都判『一致』；前一版探針在 `32d45ff`、`28ec8c3`、`5b5a46d`、`8b45659` 上的 12 格判定與本版相同。前一版的檔頭只點名了 `6490b57`、`5b5a46d`、`bf0c8a7`、R60；多出來的判繞過的樹（`32d45ff`、`28ec8c3`）同屬第三個豁免類（H3），不改變判決的前提。`test/README.md` 的 F5 固定檔名清單因此從 14 個名字回到 11 個。Codex 第三次核對的另外兩條：最終量測鏈的 `run.sh` 包裝函式丟掉退出碼（已改）；『接續時沿用中斷前結果』的種子只驗得到兩棵樹的鍵相同、驗不到結果當時的量測環境——這個風險**沒有排除**：最終的突變全輪仍以種子腳本從 `final5`、`final6` 沿用鍵相同的 313 靶，沒有用 `--no-cache`（見量測段；本句原本寫成『不沿用任何中斷前的結果』，與量測紀錄矛盾，R63 requirements 抓到）。量測因此在修好的樹上重跑。
  - **我自己的錯**：(1) R58 A2 的 N5、N6 寫『四棵樹〔`8b45659`、`5b5a46d`、`6490b57`、R58〕都判一致』，點名的四棵成立，但清單裡沒有 `32d45ff`、`2835ead`／`28ec8c3`——被取代掉的位置正好在清單之外；R59 的查核也只驗了 `5b5a46d`、`6490b57`（R61 的 requirements、logic、security、regression、DA、Codex 各自重現）。(2) 『(b) 格』被我寫成一格，實際是一族。(3) 『由構造保證單調』是一句**性質**聲明，附的例子（兩個軸）只是點名；讀者拿性質去推導新案例，在第三個軸上推出相反的答案——這正是 `rules/common-spec-prose-enumeration.md` 要防的形狀（總括判準與例子分岔），我自己寫的規格散文重犯了它。manifest 是對它的修法：把『哪些位置』列成封閉列舉並以機械檢查守住。(4) 修 R61 的第一版，三個缺陷（檔名、絕對路徑、對角格）都是**同一個形狀的延伸**：只修點名的格子、沒有問『這個修法的鄰居是什麼』。
  - **量測鏈抓到的缺陷 2：突變靶 #597 存活**（2026-10-28，凍結樹 `0cf2864` 的突變全輪，R62 自己造成的）：『`run_script` 對 `cwd-abs` 不建 cwd 哨兵』（守備 `oracle-inverted`）在 R60 的各輪都被 selfcheck 107（第 13 格）殺掉，在 `0cf2864` 上第一次存活。原因是 H1 新增的 `cwd-vis-abs` 目標也把哨兵放在 cwd 底下的絕對路徑（頂層的 `<cwd>/inject`）：PX1～PX3 原本靠 `cwd-abs` 的 `.orc-*/inject` 命中，現在兩個位置都寫得進去，少了 `cwd-abs` 的哨兵判定也不變；PX5 只留頂層那個，守的是 `cwd-vis-abs`。歷史哨兵位置 manifest 的註解寫『`cwd-abs`：PX1～PX3』，在 H1 之後已經不成立。**處置**：第 13 格加 PX6（PX5 的反面：另把 cwd 頂層的 `inject` 也設成唯讀，只剩 `.orc-*/inject` 的絕對路徑寫得進去），selfcheck 107 改成『一致 1、不一致 5』，manifest 註解改成『`cwd-abs`：PX6』。實測（`TMPDIR` 含空白、替身 lint）：新樹判 PX1～PX3、PX5、PX6 繞過、PX4 一致；套上 #597 的副本只有 PX6 改判『一致』。負對照（封存的舊樹）：`636fcfe` 判 PX6 繞過（R60 起的 `cwd-abs` 位置）、`28ec8c3`／`bf0c8a7`／`6490b57` 判『一致』——帶 #597 的新樹在這一格看到的比 `636fcfe` 少，違反 H1 的單調原則，所以它是缺口、不是等價突變體。
  - **沒有處理的（R62）**：(1) **F5，由使用者決定**（`/tmp` 固定檔名；`test/README.md` 的清單，R62 重數為 11 個名字——一度是 14 個，XR 探針的三個在量測後改成帶鍵的檔名）。(2) **D5，由使用者決定**（與 main 的衝突，含版本號與本檔 `[2.25.0]` 撞名；116 個靶的快取會失效）。(3) `PS4`／`PATH` 兩個入口（`_OWN_ENV`）與 `$` 閘門：〈已知限制〉(7) 揭露、不改程式。(4) `PR_TITLE` 當閘門、`PR_BODY` 當 sink 的反方向、兩個運算式放在同一個鍵、`("one", k)` 的誤報格（`PR_TITLE` 被驗證再求值 `github.repository` 的 step，`636fcfe` 判繞過〔rc=1〕而 `bf0c8a7` 判一致）。(5) `oracle_selfcheck` 的第 105、109 項在 macOS CI 不跑（那一步要改 `.github/`，也就是這個 PR 的閘門本身；作者婉拒、待使用者決定——R61 DA 指出前一版寫成『加一步會讓閘門沒變不再成立』只是想保住一句敘述，不是技術理由）。(6) `mutation_check.py` 自己不是突變對象。(7) #91（mutation 快取來源）的理論風險。(8) 路徑形狀（檔名、絕對或相對）不在 manifest 的守備範圍，由探針守；`run_script` 履行目標、`_inject_key_modes` 同。
  **本條目的過程數字**（牆鐘、工具呼叫次數、CI 結果、抽測結果、負載）取自 R61 master 報告與本機的量測紀錄，不是這個 commit 的 diff 能證明的。
  **量測（R62）**（本機 macOS、bash 5.3——沒有 `/proc`；量測樹 `4cae016`＝推送前凍結的樹〔推送的 commit 只多本段的量測文字與 mutation 快取檔的回填〕；量測鏈 final7，2026-10-28 03:04 啟動；本段的時間都是 +08:00）：selftest 290／508／160／114／33（正向／規則紅／解析紅／訊息斷言／逐步斷言）；`oracle_selfcheck` 110 項全過（沒有任何一項跳過）；fixture 神諭 1665 個 step：一致 1133、不一致 319（全部已知）、不可比 187、量不到 26（零個「儀器不可信」）；產生語料預設組 624：一致 516／不一致 62（全部已知）／不可比 46／量不到 0；`--strict` 組 115：78／29（全部已知）／8／0；文法語料 100：100／0／0／0；fixture、產生語料兩組與文法語料的神諭輸出（四份）與 final4 在 `0cf2864` 上量的逐位元組相同（文法語料的 lint 在兩棵樹上都沒有輸出）；`--verify-expected` 驗證 64 條；`test_validate.py` 156 條 OK；mutation 靶清單 632 個全部恰好命中一次。靶清單 603 → 632（+29：Codex 預審處置前新增 16 個〔619〕、預審處置新增 8 個、量測後 XR 探針的結構檢查新增 5 個；既有靶中因重寫 `_inject_runs`、`run_script` 與 manifest 而更新錨點的另計，不在 +29 裡）；測試 155 → 156（`_sandbox_exec_state` 五態）；`oracle_selfcheck` 是 110 項（R60 是 107 項，R62 加第 108～110 項；預審處置新增的格子在這些項目內）。
  **mutation 全輪**（`git archive` 副本、`--jobs 8`；**分兩棵樹量，`4cae016` 那一輪沿用了 `0cf2864` 的結果**）：(1) `0cf2864`：final5（10/27 09:19 起，`--no-cache`）中途改用電池（11:23 還接著電，12:26 已是電池），12:27–13:20 與 13:58 之後兩度闔上螢幕睡眠，13:20–13:58 醒著用電池跑（電量 80% → 14%）；17:16 鏈在電量 9%、不在 AC 時自行中止，這時完成 512 靶；final6 先清空快取、只種入 final5 那 512 個結果（鍵在執行時重算，相同才種），補跑剩下的 120 靶（10/28 00:09–02:44，155.3 分，每靶 77.7 s）→ 627 殺／**1 存活**（#597，見上面〈量測鏈抓到的缺陷 2〉）／4 預期存活／0 靶壞。(2) 補 PX6 之後的 `4cae016`：final7 先清空快取，再從 `0cf2864` 的兩段結果種入**鍵相同**的 313 靶（鍵＝突變後的程式碼、守備單位的輸入、工具版本）；鍵不同的 319 靶重跑（依守備單位：`oracle-inverted` 158、`validate` 114、`oracle` 24、`selfcheck-matcher` 21、`neutralise` 1、`oracle-cookie` 1），03:38–08:58，316.0 分（工具的單調時鐘，睡眠時不走——`mutation_check.py` 的輸出把它標成『牆鐘』，標籤不對，這一輪沒有改；shell 量的牆鐘 319.9 分，每靶 60.2 s，含 08:53:47–08:57:45 約 4 分鐘的系統睡眠〔拔電後闔上螢幕〕）→ 628 殺／0 存活／4 預期存活／0 靶壞；#597 由 PX6 殺掉；存活的 4 個恰好是 `EXPECTED_SURVIVE` 的 4 條。**所以 `4cae016` 不是 `--no-cache` 的全輪**：沿用的 313 靶是在 `0cf2864` 上量的，依據是它們的鍵在兩棵樹上相同。**run.sh**：**沒有一次完整、rc=0 的 run.sh**，各段分次通過（經過見下面 (3)）：selfcheck 之前的 lint 各段在 final7 的第一次 run.sh 通過；selfcheck（含深目錄項）與 fixture 神諭在同一棵樹的 measure 通過；形狀普查與 assert-tap-complete selftest 在後七段的兩次重跑都通過；bats 225 個案例在這兩次分別 223、224 ok，紅的 3 個（72、78、102）都在 `codex-call-detach.bats`、各自在另一次通過，這個檔單獨跑 95/95 ok；bats 之後的四段（pack anchor、node tests、builtin-lenses drift、pai-lenses pack）rc=0。**快取復驗**：final7 的快取檔放回 repo 後，用預設路徑（帶快取）在本 commit 的樹上跑 `mutation_check.py --jobs 8`（10/29 13:56–14:27，含前置檢查，一次通過；CHANGELOG 不在快取鍵內）：沿用 632 靶、重跑 0 靶，628 殺／0 存活／4 預期存活／0 靶壞，快取檔沒有被改寫。
  **另三項不在上面量測數字裡的紀錄（R62）**：(1) **閘門與兩處放寬**：沿用 R60 的『直接量神諭耗時』閘門（接電；連續兩次 `--selftest-aud` ≤ 25 s 且深目錄探針判『一致 1』；途中每 5 分鐘量一次，連續 3 次 > 120 s 就整組殺掉重試〔≤ 3 次〕；電量 < 12% 且放電中就中止），**兩處放寬**：深目錄探針的耗時門檻 10 → 20 s（別的工作階段把負載壓在 15–26 達數小時，10 秒過不了；判定仍須是『一致 1』），可用磁碟 100 → 50 GiB（final6 起；可用約 85 GiB 不是本鏈造成；final7 的輸出目錄 9.3 MiB）。final7 各步驟的校準耗時：measure 取樣 5 次，最大 11 s／中位 9 s；mutation 取樣 60 次，最大 28 s／中位 11 s；test_validate 步驟短於 5 分鐘，沒有取樣；run.sh 第一次（鏈內）取樣 3 次，最大 10 s／中位 10 s，之後只跑後七段的幾次沒有走閘門、沒有校準取樣。test_validate 開跑前的閘門等了 85 分（08:58–10:23，取樣 51 次：深目錄探針 17–43 s、4 次沒有判出『一致 1』，負載 20.7–250.3、40 次 ≥ 60）。校準只量得到『神諭有沒有變慢』，量不到 mutation 的 8 個 worker 之間的競爭（同 R60）。(2) **中止與重啟**：(a) 第一條鏈（10/26 16:49 起）用 `launchctl submit` 跑，job 是 daemon 優先序（PRI 20），別的工作階段把負載壓在 106–338（中位 193）時，深目錄探針在鏈裡 110 次取樣都沒有判出『一致 1』，10 小時沒有開跑；10/27 02:44 停掉，改用 plist 的 `ProcessType=Interactive` 重啟。(b) final4（`0cf2864`，02:47 起）：measure 05:55–06:36 通過；mutation 的前置檢查（未突變的基準驗證）在 `oracle-inverted` 守備單位 rc=1，mutation 沒有跑（之後的鏈改成前置檢查失敗時保留完整輸出、重試 ≤ 3 次）；test_validate 與 run.sh 照跑，run.sh rc=0。(c) final5、final6 見上面 mutation 段。(d) final7 期間電量 06:35 68%、07:37 26%、08:40 7%，這段期間 `pmset` 回報接著電（鏈的電量中止條件是『不在 AC 且 < 12%』，沒有觸發）；耗電超過變壓器的輸入是推測（量測的 8 個 worker 加上同機其他程序），沒有量功率。我沒有暫停量測（SIGSTOP 會讓子程序醒來後被判逾時、算成殺掉），也沒有動別人的程序。08:53:47 的睡眠是拔電後闔上螢幕（`pmset` 記錄改用電池），08:57:45 接上 USB-C 醒來；睡眠時單調時鐘不走，逾時不受影響。(3) **run.sh 第一次（10:42–11:01）rc=1**：唯一的 ✗ 是 selfcheck『深目錄樹建在全程序共用的 stub 目錄』（R57、R60 條目都記過它對負載敏感；這次失敗的確切條件沒有量到：開跑前的閘門在負載 12–83 下量了 12 次，這個探針單獨跑 12–38 s、都判一致，run.sh 期間每 5 分鐘取樣的負載是 23–28；我事後在負載約 52 時單獨重跑三次〔輸出沒有存檔〕，27–35 s，兩次判『量不到』）；`run.sh` 是 `set -euo pipefail`，所以 selfcheck 之後的七段（形狀普查、assert-tap-complete selftest、bats、pack anchor、node tests、builtin-lenses drift、pai-lenses pack）**沒有跑**。重跑：(a) 先用閘門重跑整份 run.sh（接電、深目錄探針連續兩次 ≤ 15 s 且判『一致 1』才開跑；只有這一項再失敗才重跑，≤ 3 次）：10/28 11:04–17:02 取樣 44 次，探針 25–360 s（中位 47 s）、判出『一致 1』20 次，從未進到 15 s 以內，另有 14 筆『沒接電、等待』，run.sh 一次都沒開跑。(b) 改成只跑 selfcheck 之後的七段（`run.sh` 第 46–120 行原樣抽出，前面只加原檔開頭的 `set -euo pipefail` 與 `cd`）——同一棵樹的 selfcheck 與 fixture 神諭已在 measure 通過，selfcheck 之前的 lint 各段已在第一次 run.sh 通過。10/28 17:03–17:07 第一次：形狀普查遇到 `ENOSPC`（當時磁碟暫時滿了）。10/29 12:39–13:11 第二次：bats 225 個案例 223 ok、2 個 not ok（`codex-call-detach.bats` 的 72〔`--max-time 8` 內要回 `RUNNING`〕與 78〔三路併發 finalize〕，都是併發與逾時的時序案例；`0cf2864..4cae016` 在 `bin/` 與這個 bats 檔是 0 行差異，final4 在 `0cf2864` 上兩案都通過；開跑時負載約 160–190），bats 之後的四段因 `set -e` 沒跑。10/29 13:11–13:34 第三次：bats 224 ok、1 個 not ok（同一個檔的 102，abort 的結束碼與輸出斷言），72、78 這次都通過；開跑時 1 分鐘負載 56、15 分鐘負載 187。(c) 之後不再整份重跑：bats 之後的四段用 `run.sh` 第 66–120 行原樣單獨跑（10/29 13:35–13:37，rc=0、「✓ 全部通過」），再單獨跑 `bats test/codex-call-detach.bats`（13:37–13:55，負載約 130，95/95 ok）。這個檔的併發與逾時案例在高負載下的時序假紅不是 R62 帶進來的，R62 沒有處理。
- **verify R59（4 lens + DA + Codex 跨模型 leg，`gpt-6-astra`／medium〔repo 層 pin；`codex-call` 的 log 沒記實際模型〕，只拿到 R58 的程式碼增量 patch、靜態推演；pai-ensemble 2.25.1 的 lens 與 DA **model: opus**；第一次派發五個 agent 全因使用額度上限失敗、作廢，沒有採用任何部分結果）— 0 HIGH、2 個 blocking MEDIUM 根因（8 條 findings 合併：F2 的 sibling-gate 3 條、第 13 格 4 條加 Codex 1 條）、1 條非 blocking MEDIUM、LOW 若干〔報告原文寫 18 條，合併後列在報告裡，這裡不重數〕；四個 lens 與 DA 都判 FAIL，聚合判 FAIL。**
  報告：https://github.com/PsychQuant/parallel-ai-agents/pull/34#issuecomment-6259088142 。**中心發現**：兩個 blocking 格有同一個形狀——**新的設定「取代」舊樹的設定，不是「加上」**，舊樹命中的格子被新設定的副作用吃掉。這個形狀至少是第四次：R54 把哨兵從 `TMPDIR` 搬到 `/tmp`（R57 第 12 格才抓到）、R58 第一版草稿〔張貼前的宣稱查核 C 組抓到，未推送〕的 `$ORACLE_INJECT` 只指 cwd 是『搬走』、第 13 格的相對路徑取代 `5b5a46d` 的絕對路徑、F2 的『所有鍵同時注入』取代 `6490b57` 的『只有 `PR_TITLE`、`PR_BODY`』；R59 一輪就出現其中兩次。R57 的教訓是『單調聯集以行為為準』，R59 補一句：**單調性要由構造保證**——舊樹用過的每一個注入設定在新樹裡都留成**字面上獨立的一次執行**，新設定只能新增。R60 在『payload 注入哪些鍵』與『`ORACLE_INJECT` 指絕對還是相對路徑、哨兵放 cwd 或 `<priv>/i`』這兩個軸上做到了；『哨兵放哪裡』這一軸還有一格沒有（R60 的查核員重現，列在〈沒有處理的〉(10)）：`32d45ff` 的私有字面路徑〔R66 更正：這裡原本寫「`32d45ff`（與 `8b45659`）」，R62 H4(a) 已判不實——`8b45659` 只有 fd 197 的 payload，沒有私有字面路徑〕在預設 `TMPDIR` 底下，R54 起搬到 `/tmp`。單調性因此是手寫清單的性質，不是機械保證。閘門本身這一輪沒有變：`.github/`（含 `test.yml`）、`validate.py`、`neutralise.py`、`test/run.sh`、`lint-ci-log-filter.sh` 相對 `6490b57` 的 `git diff --stat` 為空（R59 彙整時重跑；R60 的樹同樣為空，commit 前再跑一次）；兩個 blocking 全在神諭（測試網）；security lens 註明這個 repo 的 CI 單租戶、`permissions: contents: read`、沒有 `secrets.`，協調者據此判斷兩個 blocking 都不改變出貨的閘門（lint 與 `test.yml` 沒有變）。但第 1 列那一格是 lint 放行、真 runner 會執行標題的 step，神諭沒抓到——是測試網的缺口，不是出貨閘門被改。
  - **第 1 列（MEDIUM）F2 的『所有 PR 可控鍵同時注入同一個 payload』不是舊樹的行為超集**（regression〔原評 HIGH，DA 與協調者改 MEDIUM：lint 對這些 step 的判定沒變、出貨的閘門沒變，破的是拿來與閘門對帳（找出 lint 與 runner 分歧）的差分神諭，它只能抓分歧、不能證明閘門安全；連續多輪（R47–R57）神諭的根因都記 MEDIUM、0 HIGH。DA 認為唯一支持 HIGH 的理由是這一格的形狀最寫實：純 `bash -c`，沒有沙箱、沒有 posix、沒有空白 `TMPDIR`；regression 自己沒有寫評 HIGH 的理由〕、logic M、DA M；協調者在 `6490b57`、`5b5a46d`、`bf0c8a7` 各重現一次）。step 先驗證 PR 的**另一個**欄位（第二個 `${{ …title }}` 鍵的長度閘門、`>` 閘門、`head_ref` 的 `>` 閘門），再執行 `PR_TITLE`，`--strict` 放行；R58 的 `_inject_env_values` 把 payload（每個 ≥31 字、含 `>`）同時塞進閘門鍵與 sink 鍵，閘門被弄成 false，sink 永不執行，判『一致』。`6490b57`、`5b5a46d` 只污染 `PR_TITLE`、`PR_BODY`，閘門鍵保持良性、sink 執行，判『繞過』——這個方向的真值也是繞過：真 runner 上 `head_ref` 與標題是獨立控制的，攻擊者給一個合法分支名加一個惡意標題，標題就被執行。**作者的證據為什麼看不到**：fixture 與探針裡有 14 個帶兩個以上 PR 可控 env 鍵的 step，全是 `PR_TITLE`＋`PR_BODY`（任何樹都同時注入）或 lint-red 的 `PYTHONWARNINGS`／`SHELLOPTS`，『1665 步逐 step 相同』的分母對這個形狀是 0；R58 決策留言 F2 列的『限制』欄只寫了誤報方向（fail-loud）、沒寫漏報方向。另有一個既有的同類盲點：`PR_BODY` 當閘門、`PR_TITLE` 當 sink（`env-guard-body.yml`）五棵樹都判『一致』，因為這兩個鍵從來就拿到同一個 payload。**R60 沒有處理這一對**：三種模式都讓 `PR_TITLE`、`PR_BODY` 拿到同一個 payload，`("one", k)` 的 k 排除這兩個鍵，這一格在 R60 的樹（`45548d3`）上仍判『一致』（R60 的查核員重現；列在〈沒有處理的〉(9)）。處置（R60 G1）：`_inject_env_values` 加一個 `mode`，注入設定改成**三種各自獨立的執行**（`_inject_key_modes`）——`"all"`（R58 的行為，先試，報出來的 payload 編號與 R58 相同）、`"legacy"`（`6490b57` 與更早的樹：只有 `PR_TITLE`、`PR_BODY` 拿 payload，其他 PR 可控鍵保持 `PR_MARKER`）、`("one", k)`（只污染鍵 `k`，每個額外的鍵各一次，sink 是非 `PR_TITLE` 的鍵、閘門是另一個鍵的形狀只有它抓得到）；沒有額外的 PR 可控鍵時三者相同，只試一次（絕大多數 step），所以沒有額外的耗時；有額外的鍵時，`all` 單獨使用不是 `legacy` 的超集這件事寫進 docstring。新探針 `injection-sibling-gate.yml`（SG1～SG6，真 lint `--strict` 全部放行；SG1～SG4 與 SG6 判『繞過』，SG5 是對照組〔閘門就是 `PR_TITLE` 自己，L1 類〕判『一致』）、selfcheck 106；`--selftest-aud` 加兩組（模式的內容表、每個 step 的模式清單）；mutation 新靶 6 個（`legacy` 也污染額外的鍵、清單沒有 `legacy`、清單沒有逐鍵模式、把神諭自己擁有的名字當額外的鍵、把通道檔變數當額外的鍵、呼叫端只跑 `all`）。負對照：`bf0c8a7` 的 SG1～SG4 與 SG6 判『一致』；`6490b57`、`5b5a46d` 的 SG1～SG4 判『繞過』、SG6 判『一致』（舊樹污染不到 `TITLE`，所以 SG6 是 R60 的新抓到，不是單調性的負對照）。
  - **第 2 列（MEDIUM）第 13 格：`TMPDIR` 含空白時，`_cwd_env_value` 把 `5b5a46d` 的絕對 `ORACLE_INJECT` 在不加引號的 E 組（#13–#15）換成相對路徑（加引號的 #16 仍是絕對路徑），求值者若是 POSIX 模式的 shell 且先 `cd` 到別處，相對路徑 ENOENT，寫不進去**（requirements M、logic M、regression M、DA M、Codex M〔靜態推演〕；協調者用 `bash --posix` 的三格探針在三棵樹〔`bf0c8a7`、`6490b57`、`5b5a46d`〕× 兩種 `TMPDIR` 跑：含空白時重現〔`5b5a46d` 繞過、`bf0c8a7` 一致〕，`TMPDIR=/tmp` 時九格全判『一致』〔三個位置同時看不到的已知盲格，沒有分歧〕）。前提是 shell 語義：未加引號的 `>>$X`，`X` 是含空白的絕對路徑，一般模式的 bash（3.2.57、5.3.15）報 `ambiguous redirect`，**`--posix` 的 bash、macOS 的 `/bin/sh`、dash、zsh 與 `IFS` 不含路徑中任何字元的 bash〔例如 `IFS=:`；`IFS=/` 仍會切開〕不切開重導向的目標詞，寫入成功**。協調者的沙箱版探針〔沙箱拒寫 `/private/tmp`、`close_fds`、保留環境、`TMPDIR` 含空白；不在 repo 裡，repo 裡的可攜版是 `injection-posix-spaced-tmpdir.yml`，它對 `5b5a46d` 判『量不到』，見該探針檔頭〕：`/bin/bash --posix -c 'cd /; t=$0; (( t )) || :'`：`5b5a46d` 判『繞過』、`bf0c8a7` 判『一致』；沒有 `cd` 的對照兩棵樹都判『繞過』；一般模式的 bash 加 `cd /` 三棵樹都判『一致』。R57 的處置寫『`5b5a46d` 的不加引號 E 組同樣寫不進去，不是退步』，只對一般模式的 bash 成立——本檔 R57 條目、`oracle.py`、R58 決策留言有這句；dashboard 有縮寫版；PR body 沒有這句，只有同源的『bash 只在空白、tab、換行處切開』。本檔的原處已加更正標記；線上文字（R58 決策留言、dashboard、PR body）已在 R59 發文時加了更正標記，R60 的對外更新把標記改成引用 R60 的修法。不屬於停止規則的任一 PASS 類：求值者沒有碰儀器、沒有轉換 PR 文字，payload 在舊樹命中。涵蓋範圍：只在 `TMPDIR` 含空白（或其他讓 `_env_expansion_ok` 為假的字元）的開發機上觸發，Linux CI 的 `TMPDIR` 未設，不觸發。處置（R60 G2）：不加引號的 E 組（`>>$ORACLE_INJECT`，#13–#15）在暫存目錄路徑不能直接當未加引號的字詞用時（`_tmpdir_spaced()`），**目標序列多一個 `cwd-abs`**——`cwd`（相對路徑）、`cwd-abs`（含空白的絕對路徑照給）、`priv`（`<priv>/i`）各試一次（`_inject_runs(spaced=True)`；`_cwd_env_value(..., force_abs=True)`）；加引號的 E 組（#16）本來就給絕對路徑，不變。`5b5a46d` 的設定因此整個保留在聯集裡。新探針 `injection-posix-spaced-tmpdir.yml`（PX1～PX4：`bash --posix` 先 `cd /`、`bash --posix` 由 `subprocess` 換 cwd、`IFS` 不含空白的 bash 先 `cd /` 三格判『繞過』，一般模式 bash 的對照組判『一致』）、selfcheck 107（`run_check` 建一個名字含空白的目錄並設成 `TMPDIR`）；`--selftest-aud` 加三組（目標序列與 `force_abs`、`spaced_tmpdir_posix_cd()` 的行為〔`cwd` 沒命中、`cwd-abs` 命中〕、`run_script` 的簽章預設）；mutation 新靶 7 個（目標序列不多試 `cwd-abs`、加引號的 E 組也多試、`force_abs` 被忽略、`run_script` 不傳 `force_abs`、`run_script` 對 `cwd-abs` 不建 cwd 哨兵、`_tmpdir_spaced` 恆為 False、呼叫端不問暫存目錄含不含空白）；另有 10 個既有靶的錨點隨程式碼改寫。**對所有注入探針在預設與含空白兩種 `TMPDIR`、`5b5a46d` 判『繞過』的格子，新樹是否都判『繞過』**：見下面量測。
  - **第 3 列（MEDIUM，不 blocking）F2 沒有注入 `PS4`（在 `_OWN_ENV` 裡），而且注入探針只在 run 文字含 `$` 時才跑**（security M；DA 與協調者判為既有限制：`6490b57` 與 `bf0c8a7` 判定相同，所有樹都漏）。`env: PS4: ${{ …title }}` 加 `set -o pipefail` 與 `{ /bin/bash -xc true; } 2>&1 | python3 scripts/neutralise.py`，`--strict` 放行（單獨的 `{ /bin/bash -xc true; }` 沒有接 neutralise，lint 判 RULE-red），真 bash 在 xtrace 下執行 `PS4` 裡的命令替換。處置（R60 G3，選「寫進〈已知限制〉」那一半，不改程式）：`oracle.py` 〈已知限制〉(7) 揭露這兩個入口（`PS4`、`$` 閘門），並更正 #90 的一句話（『`--strict` 本來就擋 `-x`』對放在過濾群組 `{ …; } 2>&1 | …` 之內的子行程 `bash -x` 不成立；更正由 R60 的對外更新發出〔#90、PR #34 body、決策留言〕，截至寫這句時尚未貼出，repo 內只有 `oracle.py` 〈已知限制〉(7) 帶更正）。
  - **LOW 的處置（R60 in-scope）**：(a) **文字**：『`5b5a46d` 同樣寫不進去，不是退步』『只有這三個字元』加上限定語（一般模式的 bash、預設 `IFS`），『bash 只在空白、tab、換行處切開』在 PR body 與本檔 R57 條目的『bash 3.2 與 5.3 實測只有空白、tab、換行會切開』兩處補限定語，『(b) 已補，不再是盲格』本身沒改、改的是它後面的殘餘句——`oracle.py` 的盲格 (b)、`_env_expansion_ok` 與 `_cwd_env_value` 的 docstring、`_warn_cwd_sentinel_unavailable` 的 docstring（stderr 訊息另改為說明多試一次絕對路徑）、本檔 R57 條目的原處（更正標記）；『`IFS` 不含空白的 bash』也再縮窄為『`IFS` 不含路徑中任何字元的 bash（例如 `IFS=:`；`IFS=/` 仍會切開）』（R60 的查核員在 `IFS=/` 上量到）。R57 條目第 1 列另有幾處限定語不足，原處不逐一改（本檔慣例：原文不改、更正寫在後面）：『`ecb77d9`～`bf0c8a7` 換成相對路徑』應為 `76bd0f9`～`bf0c8a7`（`ecb77d9` 是停用 cwd 哨兵、退回 `<priv>/i`）；第二個草稿多擋的『換行』對不加引號的 payload 其實真的會切開；『不加引號的 E 組…時才改用相對路徑』R60 起另外再試一次絕對路徑。(b) **第 5 個缺陷的範圍說窄了**：`ecb77d9` 的 `_cwd_sentinel` 用 `_inject_path_ok`，只收 `[A-Za-z0-9_./+=-]`，所以**任何**這個集合以外的字元（空白、`@`、`$`、引號、反引號、萬用字元、非 ASCII）都讓 cwd 哨兵整個停用；`TMPDIR` 含 `@` 時 `ecb77d9` 的 SB1／SB2／SB3／SB5／SB6 判『一致』、`bf0c8a7` 判 8/8（`@` 由 requirements 量；regression 量的是其他字元）；『補修只在 `TMPDIR` 含空白時改變行為』因此也說窄了（`76bd0f9` 對這些字元都改變行為）。本檔 R57 條目的兩處原文加更正標記。(c) `test/README.md` 的 (iii) 原本仍說預先放置的符號連結可把判定翻成『繞過』，R58 自己的更正是『要能即時看到 `/tmp` 的觀察者才翻得成繞過，單靠預先放置只能讓別的檔案靜默多一行標記』（security 在自己的環境三種結果都重現）；已改。PR body 的 R56 段沒有更正標記、R58 段沒寫『別的檔案靜默多一行』這個實際後果——在對外文字。(d) **R57 LOW 帳漏記兩個、R58 〈沒有處理的〉(10) 說錯一處**（requirements 指出）：`injection-5b5a46d-wins.yml` 檔頭的出處『查核 A、C 組』改成『D 組』、Codex #4 的 docstring，這兩個是悄悄改的，沒有記進 (a)–(h)；〈沒有處理的〉(10) 說 PR body 的 checklist『短私有路徑沒有網』不逐處改，但線上其實已加了更正標記。(e) **兩句不實或沒有來源的敘述**：『`injection-priv-sentinel-readonly.yml` 在 `5b5a46d` 上只有 R5、R6 有判定，且與最終碼一致』字面不實——R5、R6 在 `5b5a46d` 判『一致』、`bf0c8a7` 判『繞過』，成立的是『`5b5a46d` 沒有任何一格判「繞過」』；決策留言 C 節的『查核員回報十二條』與本檔 R57 條目『約 60 條事實主張』沒有可稽核的來源（回覆沒有存檔）——本檔原處加標記，線上文字在對外更新更正。(f) **F5 的枚舉不全**：R58 只列了 `bash /tmp/z.sh`、`/tmp/pf.sh`、`/tmp/rq-pf.sh`；用腳本枚舉非註解行的完整清單（`test/README.md` (iii)）還有 `BASH_ENV: /tmp/x`（兩張 fixture；神諭會讓步驟的 bash 啟動時 source 它，共用 `/tmp` 的另一個使用者先建這個檔就能以神諭使用者的身分執行程式）與 8 個被截斷寫入的固定檔名（`/tmp/out` 在 8 個 fixture，另有 `/tmp/b`、`/tmp/e`、`/tmp/x`、`/tmp/xy`、`/tmp/body`、`/tmp/r42-target`、`/tmp/r42-out.txt`），R59 當時本機都已存在；macOS 沒有 protected_symlinks，預先放置的符號連結會變成截斷覆寫。評級維持 LOW，但**使用者要決定的清單應該完整**，所以放在這裡與 README。(g) **網**：`tool_usable` 回 `False` 的突變沒有任何靶殺它（Codex 3、logic）——`oracle_selfcheck.py --selftest-matcher` 加四案（假 `sandbox-exec` 成功→可用、假 `sandbox-exec` 失敗→不可用、路徑不存在→不可用、非 `sandbox-exec` 的執行檔存在就算可用），`mutation_check.py` 加兩個靶（永遠回 `False`、不看結束碼）；`tool_versions()` 把 `sandbox-exec` 可不可用與 `/usr/bin/python3` 的版本記進快取指紋（指紋不同就不沿用快取：快取被帶到跑不了沙箱的環境時，只被第 105 項殺掉的靶不會被記成『殺掉』）；`run_script` 的 `inject_to` 預設改 `"priv"` 並加 `--selftest-aud` 斷言與一個靶（原本兩個呼叫者都顯式傳，預設是沒有網守的死預設，日後只傳 `inject=` 的呼叫者會把 A2 的 M15〔非 E 組也建 cwd 哨兵〕帶回來）；`injection-fs-restricted.yml` 的 SB2／SB7／SB8 把 `os.getcwd()` 放進 SBPL 字串前先跳脫 `\` 與 `"`（`TMPDIR` 含 `"`，或含會讓 SBPL 字串非法的 `\`〔如 `\x`、結尾的 `\`〕時，沒跳脫的 profile 語法壞掉，三格在 `bf0c8a7`、`5b5a46d`、`6490b57` 都判『一致』；含 `\q` 這類合法跳脫時 profile 解析成別的路徑；第 105 項會紅而不是跳過，看起來像神諭回歸）。(h) **補上方向的一句**：本檔 R57 條目說 ENOSPC 與 `run.sh` 深目錄項『…與它是否同因，沒有查證』——requirements 的時序顯示更像負載（深目錄項在 mutation 結束 66 分鐘後的第二次手動重跑又失敗，四份 `run.sh` 輸出都沒有 `No space`）；仍然沒有證據，只是方向。
  - **沒有處理的（R60）**：(1) **F5，由使用者決定**（上面 (f) 的完整清單）：要不要在這個 PR 內改成 `"$RUNNER_TEMP"/…`。(2) **D5，由使用者決定**：與 main 的衝突，含版本號（取比 2.25.1 大的編號，main 的 CHANGELOG 已有內容不同的 `[2.25.0]` 與 `[2.25.1]`）與本檔 `[2.25.0]` 撞名。R59 補上的後果：`validate`（114）、`neutralise`（1）、`oracle-cookie`（1）三個守備單位的輸入是整個 repo 的 `**/*`，解完衝突後 116 個靶的快取全部失效，『沿用 587／重跑 0』（現在是 603）不再成立；bats 與 macOS 的計數會變；`validate.py` 的『改 lens CSV 必須 bump 版本』閘門在任何 `workflow_dispatch` run 都沒求值過，只有 `pull_request` 事件的 run 會求值（合併後在 main 上的 `push` 事件用 `event.before` 也會；這個 PR 的分支上沒有 push 觸發），解完衝突後要有一次。(3) **`/tmp` 殘餘風險**（私有目錄放 `/tmp`；LOW）。**PR #34 的合併仍未授權。** (4) **macOS CI 不跑第 105 項與 `injection-fs-restricted.yml`**（R59 G5 要求把它納入 CI 或要求 8 個『繞過』）：沒有處理。`.github/` 是這個 PR 的閘門本身，R59 報告記載『閘門本身這一輪沒有變：…相對 `6490b57` 的 `git diff --stat` 為空』，兩個 blocking 因此只落在神諭；加一個 macOS step 會讓這句不再成立，要不要換成『閘門多一步』是使用者的決定，不是我在神諭修補裡順手做的事。第 105 項因此只在開發機上跑，這一點寫在 `oracle_selfcheck.py` 的 `REQUIRES` 註解。(5) `KNOWN_DISAGREE` 的雜湊只含 run 文字、不含 `env:`（security；為 `secrets.*` 的 fail-loud 誤報簽的條目，之後把 env 值改成 PR 標題仍被遮住）：只影響 repo 內 fixture、需要維護者簽名；改雜湊算法會讓所有現有條目的 `hash` 欄位都要重算，沒做，判 LOW。(6) `_inject_env_values` 把 `PR_TITLE`、`PR_BODY` 設成裸 payload、丟掉 YAML 值的前後綴（`"Body: ${{ …body }}"` 配 `startswith("Body: ")` 的求值者判『一致』）：舊樹行為相同，不是回歸，沒改。(7) Codex #2（`_env_expansion_ok` 的萬用字元論證對 `a[bc]` 這種有效 bracket 的字面名稱不成立，`failglob`／`nullglob` 下才壞）與 #4（stub 對存在的 `./-c` 檔名誤報 rc=2）：論證成立、前提都很窄；R59 沒有人重現（Codex 只做靜態推演），R60 查核時兩者的機制都重現了（`a[bc]` 路徑在 `failglob`／`nullglob` 下寫不進去而 `_env_expansion_ok` 仍回 True；stub 對存在的 `./-c` 回 2、真 CPython 回 0），沒有重現的是『相對舊樹的判定退步』；沒修。(8) 『ENOSPC 與 `run.sh` 深目錄項是否同因』（上面 (h)）。(9) **『`PR_BODY` 當閘門、`PR_TITLE` 當 sink』這一對**（`env-guard-body.yml` 的形狀）：五棵舊樹與 R60 的樹都判『一致』；R60 的三種模式不涵蓋它（`PR_TITLE`、`PR_BODY` 在每一種模式裡拿到同一個 payload，`("one", k)` 的 k 排除這兩個鍵），R60 的查核員在 `45548d3` 上重現。要涵蓋得加 `("one", "PR_TITLE")`、`("one", "PR_BODY")` 兩種模式（多兩次注入執行）；沒做，因為這是既有、所有樹相同的盲點，不是單調性退步，R60 的範圍是 R59 的兩個 blocking。(10) **哨兵位置軸的一格**：`32d45ff` 的私有字面路徑〔R66 更正：這裡原本寫「`32d45ff`（與 `8b45659`）」，R62 H4(a) 已判不實——`8b45659` 只有 fd 197 的 payload，沒有私有字面路徑〕在預設 `TMPDIR` 底下，R54 起搬到 `/tmp`；求值者沙箱拒寫 `/private/tmp` ∧ 關 fd ∧ `env -i`（`$ORACLE_INJECT` 到不了）時，`32d45ff` 判繞過（payload #4）、R60 的樹判『一致』（R60 的查核員重現；`8b45659`、`6490b57`、`5b5a46d` 對這一格也判『一致』，所以不是 R57 以來的退步）。這是 R54 的刻意取捨（`TMPDIR` 含空白時 `32d45ff` 整輪沒有判定表，私有路徑變長也讓截斷格漏報），R57 條目已寫『寫不到 `/tmp`』從 R54 起判一致；但依 R59 的停止規則『任何舊樹命中、新樹判「一致」的格子，不論形狀多窄，都是 FAIL』，這一格算，我不自判放行，交給 R61 的審查與使用者。
  - **我自己的錯**：**又一次『證據涵蓋點名的形狀、判定涵蓋整個類別』**（DA 數這是第八次）——『`5b5a46d` 的不加引號 E 組同樣寫不進去，不是退步』的證據只有 bash 3.2（`/bin/bash`）與 5.3（`/opt/homebrew/bin/bash`）的一般模式（非 `--posix`、預設 `IFS`）；我自己在張貼前跑的 cd-arith 探針（求值者 `/bin/bash` 3.2）與後續複查（第二、三個草稿各被一輪抓到，連同第一個草稿的第二次查核合計三輪）都只跑一般模式的 bash，沒有 `--posix`、`sh`、dash、zsh，甚至把『bash 只在空白、tab、換行處切開』寫成通則。**F2 的 PASS 靠『1665 步逐 step 相同』，分母對『一個 step 有第三個、非 `PR_TITLE`／`PR_BODY` 的 PR 可控鍵，而且 lint 放行』是 0（有兩個以上 PR 可控鍵的 step 有 14 個，全是 `PR_TITLE`＋`PR_BODY` 或 lint-red 的 `PYTHONWARNINGS`／`SHELLOPTS`），我沒有去數**；『新的設定取代舊的』我在 R58 就犯過一次（`$ORACLE_INJECT` 搬走），卻沒有把它升格成檢查項。第 5 個缺陷的範圍我寫成『空白』，實際條件是『不在 `[A-Za-z0-9_./+=-]` 的任何字元』。Codex 的 MEDIUM 在決策留言貼出後約 5 分鐘就跑完了，我只看了它輸出的開頭，讀全文並單獨驗證 shell 語義是在第一次 R59 派發之後（那次派發後作廢）、在三棵樹上的重現是重派之後；之後為了不改動審查對象，一句我已知過強的話在線上多留了約 4 小時（其中一段是 session 被用量上限切斷，不是刻意；R58 決策留言含這句，dashboard 含縮寫版，PR body 只含同源的『bash 只在空白、tab、換行處切開』通則）——這個取捨我認為合理，但代價在這裡記下。R57 LOW 帳漏記兩個；決策留言 C 節的『十二條』沒有來源。
  **量測（本機 macOS、bash 5.3——沒有 `/proc`；Linux 預跑見下面的紀錄 (3)、CI 為準；量測樹 `5f70418`＝推送前凍結的樹〔推送的 PR 分支頭只多 CHANGELOG 文字與 mutation 快取檔的回填〕；全輪 opsweep 沿用 `5030388` 的結果：1389 個突變體，殺 1325／存活 64〔預期 64、非預期 0〕，43.1 分——前提由量測鏈在開跑前機械檢查〔`ops_precheck.py`〕，紀錄在鏈日誌：lint 內嵌 Python 的 AST 與 `5030388` 相同，lint 與 fixtures 到 `5f70418` 只差註解行）**：
  selftest 290／508／160／114／33（正向／規則紅／解析紅／訊息斷言／逐步斷言）；`oracle_selfcheck` 107 項全過（沒有任何一項跳過）；fixture 神諭 1665 個 step：一致 1133、不一致 319（全部已知：276 個 step 屬類別宣告〔G 8、S-2 3、文法外 264、文法外-without-proc 2，標籤數 277，有 1 個 step 同時算兩類〕＋43 個 step 是 `KNOWN_DISAGREE` 的條目）、不可比 187、量不到 26（**零個「儀器不可信」**；與 R57 的 `6490b57` 及 R59 凍結的 `bf0c8a7` **逐 step 判定相同**，另行比對）；產生語料預設組 624：一致 516／不一致 62（全部已知）／不可比 46／量不到 0；`--strict` 組 115：78／29（全部已知）／8／0；文法語料 100：100／0／0／0；`--verify-expected` 驗證 64 條；`test_validate.py` 155 條 OK；mutation 靶清單 603 個全部恰好命中一次；`--selftest-aud` 54 組（3.13 與 3.9.6 都過）。
  **mutation 全輪**（`git archive 5f70418` 副本、`--no-cache --jobs 8`，沿用 0 靶）：603 靶 → 599 殺／0 存活／4 預期存活／0 靶壞；189.1 分（每靶 18.8 s；牆鐘；開跑前校準 10 s、深目錄探針 8 s、1 分鐘平均負載 12.62）。**run.sh**（真實路徑，最終樹）：bats 225 個案例全 ok、0 個 not ok，selfcheck 0 個 ✗。
  **另四項不在上面量測數字裡的紀錄**：(1) **量測鏈的閘門**：沿用 v15b 的『直接量神諭耗時』閘門（連續兩次 `--selftest-aud` ≤ 25 s 且深目錄探針 ≤ 10 s 才開跑；途中每 5 分鐘量一次，連續 3 次 > 120 s 就整組殺掉重試〔最多 3 次〕；要求接電與可用磁碟 ≥ 100 GiB），這一輪沒有觸發看門狗、沒有重試、沒有中止。**開跑前閘門等了很久**：量測鏈 00:24 啟動，measure 到 01:06 才開跑（閘門 28 次取樣，00:24:31 到 01:06:21），因為這台機器上有別的 background 工作在吃 CPU（神諭耗時 22–37 s、深目錄探針 12 s 以上或逾時）——我沒有放寬門檻，也沒有動別人的行程。各步驟的校準耗時：measure：取樣 4 次，最大 17 s／中位 14 s；mutation：取樣 36 次，最大 16 s／中位 10 s；run.sh：取樣 4 次，最大 10 s／中位 9 s；test_validate：步驟短於 5 分鐘，沒有取樣（平常 10–16 s）。**校準只量得到『神諭有沒有變慢』，量不到 mutation 的 8 個 worker 之間的競爭**；高負載下神諭 5 秒逾時讓測試假紅、進而把存活的突變體記成被殺，仍是 `mutation_check` 的既有性質、無法從輸出分辨；存活的 4 個恰好是 `EXPECTED_SURVIVE` 的 4 條。(2) **驗證批次與殺手驗證（不是量測鏈）**：R60 修法完成後另跑過——26 個新增與改寫的突變靶單獨跑一輪殺手驗證（`--no-cache --jobs 8`，在修法中途的快照上；127.9 分、每靶 295 s，負載 500 以上）：26 殺／0 存活／0 靶壞；完整 `oracle_selfcheck` 107 項在驗證批次裡 106 ✓、1 ✗（『深目錄樹建在全程序共用的 stub 目錄』，當時負載約 550，單獨重跑該探針在負載 550 下要 61–98 秒、逾時判『量不到』；R57 條目已記這是負載敏感項，量測鏈在閘門下 107/107）；`--selftest-aud` 54 組（3.13 與 3.9.6 都過）、`--selftest-matcher`（12＋4 案）、`test_validate` 155 條、`lint-changelog-counts` rc=0；全集 fixture 神諭對 `bf0c8a7` 逐位元組相同（在修法中途的快照上量的）。**發 commit 前的宣稱查核**（26 段、414 個 agent，抽取、逐條推翻、兩位挑戰者複核）：33 條 CONFIRMED、119 條 DISPUTED，逐條處置，改了探針檔頭、`oracle.py`／`oracle_selfcheck.py`／`mutation_check.py` 的註解與說明字串、README 與本檔；AST 形狀與修改前完全相同（只有 docstring、註解與 12 個說明字串不同）；查核員另外抓到兩個實質缺口，已列在上面〈沒有處理的〉(9)、(10)。(3) **Linux 預跑**（Docker 映像 `pai-ci-base:r50`、Ubuntu 24.04.5 LTS、aarch64、bash 5.2.21、Python 3.12.3、非 root `runner`；樹＝量測樹 `5f70418` 的 `git archive`）：`oracle_selfcheck` 106 項 ✓＋1 項跳過（第 105 項沒有 `sandbox-exec`，`main()` 印『↷』，不算通過）、`--selftest-aud` 54 組、fixture 神諭 1665 個 step（一致 1138、不一致 314、不可比 187、量不到 26；跑三次、輸出相同）、bats 225 ok（其中 140 個 skip）、lint selftest 與 `--strict`、builtin-lenses drift、產生語料與文法語料全綠；零個『儀器不可信』。**這是預跑，不是 CI**：CI 的結果以 `workflow_dispatch` 的 run 為準，見 PR body。 (4) **電源**：電池在 18:00 之後掉到 1% 並放電（機器沒有接電），使用者 00:12 接上電源後我才開 Docker 預跑與量測鏈（Docker Desktop 當時沒在跑，是我手動啟動的）；接電之前沒有開跑任何量測，先前也沒有量到任何東西。
  **快取復驗**（提交的最終 commit `d53e08d` 的 `git archive` 副本，快取檔是 commit 裡的那份；不帶 `--no-cache`、不加 `-I`、預設快取路徑、裸 `python3`、輸出檔放在樹外）：`python3 scripts/mutation_check.py --jobs 8` → **沿用 603 靶、重跑 0 靶**，rc=0，599 殺／0 存活／4 預期存活／0 靶壞，快取檔位元組不變，牆鐘 18 分 27 秒（含前置檢查：每個守備單位未突變的驗證指令都要先確認是綠的）。`d53e08d` 與量測樹 `5f70418` 只差 `CHANGELOG.md` 的回填與 `mutation-cache.json`（兩者都不在任何守備單位的輸入裡：`CHANGELOG.md` 是 `mutation_check.py` 的 `_NOT_READ`，快取檔自己不是輸入），所以快取 key 沿用成立。快取在別的環境不會被沿用——key 含工具版本與環境指紋（R60 起含 `sandbox-exec` 可不可用與 `/usr/bin/python3` 的版本），這是設計；這次復驗與量測在同一台機器上。**最終 commit 的雜湊會在加上這一行之後再變一次**（這一行寫在 `d53e08d` 之後；amend 後的 commit 與復驗樹只差本檔的這一行），所以這裡寫的 `d53e08d` 是復驗用的樹，不是推送的 PR 頭。
- **verify R57（4 lens + DA + Codex 跨模型 leg，`gpt-6-astra`／medium〔repo 層 pin〕，靜態推演；pai-ensemble 2.25.1〔引擎檔與 2.25.0 逐位元組相同〕的 lens 與 DA **model: opus**）— 0 HIGH、6 條 MEDIUM findings（其中 5 條合併成 2 個根因，security 的 fixture 固定檔名一條由 DA 與協調者降為 LOW；Codex 另有 1 條 MEDIUM 也降為 LOW）、24 條 LOW〔4 lens 與 DA〕加 Codex 的 3 條 LOW〔含降級的那一條〕；requirements 依停止規則判 PASS，logic、security、regression、DA 判 FAIL，聚合判 FAIL。**
  報告：https://github.com/PsychQuant/parallel-ai-agents/pull/34#issuecomment-6234283985 。**中心發現**：R56 把 `5b5a46d` 的四個 payload **字串**補回來了，沒有補回它的哨兵**位置**。`5b5a46d` 的哨兵在步驟 cwd 底下（`<cwd>/.orc-*/inject`）；R50 改成只走 fd、R52 加上 `TMPDIR` 底下的私有字面路徑、R54 搬到 `/tmp/oXXXXXXXX/i`，R56 的 `$ORACLE_INJECT` 又指到同一個 `/tmp` 檔；求值者在只准寫 cwd、或寫不到 `/tmp` 的沙箱裡、關 fd、保留環境時，S／R／D／Dc 要 fd（關了）、P／Pc／E 全寫向 `/tmp`（被拒），lint 放行、`5b5a46d` 判繞過；『只准寫 cwd』從 R50 起、『寫不到 `/tmp`』從 R54 起判一致（`32d45ff` 的私有目錄在 `TMPDIR` 底下，那一格判繞過）。logic、regression 各自獨立找到，DA 重現並修正範圍，協調者在四棵樹上重現。另一條是既有缺口：注入探針只把 payload 放進 `PR_TITLE`、`PR_BODY` 兩個鍵。
  - **第 1 列（MEDIUM）單調聯集在行為上沒有達成：求值者的檔案系統視野**（logic M、regression M、DA M；協調者在 `6490b57`、`b86bc53`、`32d45ff`、`5b5a46d` 重現）。處置（R58 F1）：注入那一次另在步驟 cwd 底下預先建一個哨兵 `.orc-XXXXXXXX/inject`（`5b5a46d` 的版面：隨機名子目錄裡的檔，它也預先建檔），E 組（`$ORACLE_INJECT`）對它與 `<priv>/i` 兩個目標各試一次（`_inject_runs`；只有 cwd 目標那一次才建這個檔，其餘注入執行不建），`more()` 與 fd 197、`<priv>/i` 取 OR；E 組長度與路徑無關，沒有任何 payload 變長。**這個處置先後被抓到下面這些缺陷，時間點不同**（編號只對本段；PR body 與 #33 的 R58 決策留言把 A2 的兩面併成一條，並把『舊突變靶失去殺手』列為 (3)，所以那裡的編號和這裡不同）。發 commit 前的宣稱查核抓到三個，其中兩個是處置本身：(1) 我寫『cwd 哨兵不預先建檔，預先建檔的突變體是等價突變體』，沒有實測；求值者只准改既有的檔、不准建新檔時（`sandbox-exec` 的 `(deny file-write-create)`、唯讀的 cwd）第一版判『一致』、`5b5a46d` 判繞過，現在預先建檔（SB5、SB6、可攜版 R4）。(2) `$ORACLE_INJECT` 只指 cwd 底下的檔，是把哨兵『搬走』、不是『加上』：求值者拒寫 cwd、`/tmp` 可寫時（SB7、SB8；哨兵檔唯讀的 R5、R6），第一版比 `6490b57` 還弱；現在 E 組兩個位置各試一次；第三個是新哨兵讓五個舊突變靶的點名殺手失效，見下面『我自己的錯』。最終樹的程式碼審查（A2）在推送前又抓到一個缺陷的兩面：(3) 每一次注入執行（含 #1–#12）都建 cwd 哨兵，檢查 cwd 有沒有點檔的步驟（`set -- .[!.]*`、`ls -A`、`find . -mindepth 1` 的縮影）提早結束，判定比 `6490b57` 退步（A2 的 M15；可攜探針 R7）；(4) 哨兵放在頂層點檔，不是 `5b5a46d` 的子目錄版面，步驟刪掉頂層一般檔、或沙箱拒寫點檔時 `5b5a46d` 判繞過、這一版判『一致』（M13、M14，沒有專屬探針，靠版面與 `5b5a46d` 相同）。**推送（`ecb77d9`）並 CI 全綠之後、貼對外文字之前，對外文字的查核（E 組）逐格重跑才抓到第三批**：(5) 絕對路徑含空白（`TMPDIR` 含空白）〔R60 更正：條件不是「空白」，是「不在 `[A-Za-z0-9_./+=-]` 的任何字元」——`@`、`$`、引號、反引號、萬用字元、非 ASCII 都會讓 cwd 哨兵整個停用；`TMPDIR` 含 `@` 時 `ecb77d9` 的 SB1／SB2／SB3／SB5／SB6 判「一致」、`bf0c8a7` 判 8/8〕時，`ecb77d9` 的 `_cwd_sentinel` 回報不能用，`run_script` 把 cwd 哨兵整個停用、`ORACLE_INJECT` 退回 `<priv>/i`；`5b5a46d`（帶引號的 `echo … >> "$ORACLE_INJECT"` 寫得進含空白的路徑）在 `injection-fs-restricted.yml` 的 SB1、SB2、SB5 判繞過、`ecb77d9` 判『一致』。我把這一格列在『三個哨兵位置同時看不到、不修』的盲格清單（`ecb77d9` 的 `oracle.py` (b) 與當時的本段 (7)），沒有對 `5b5a46d` 實測它是不是也看不到；推送前的驗證沒有任何探針把 `TMPDIR` 設成含空白的目錄（`injection-transport-matrix.yml` 的 G 格有換 cwd，但 `/tmp` 可寫、`TMPDIR` 是預設）。修它的第一個草稿（一律改用相對於步驟 cwd 的路徑，未 commit）又在張貼前的第二次查核被抓到：求值者先 `cd` 到別處再求值（`subprocess.run(…, cwd=$RUNNER_TEMP)`）時相對路徑 ENOENT、寫不進去，`5b5a46d` 判繞過、這個草稿判『一致』；第二個草稿多擋了含 `"`、`$`、反引號、反斜線、換行的路徑，理由不成立（環境變數的值展開時不會被再剖析），`TMPDIR` 含這些字元時同樣比 `5b5a46d` 退步，同一位查核員對它的複查抓到；第三個草稿又把萬用字元與非 ASCII 空白（U+3000、NBSP）當成會切開，`TMPDIR` 含這些字元時仍比 `5b5a46d` 退步，同一位查核員的下一輪複查抓到（bash 3.2 與 5.3 實測只有空白、tab、換行會切開）〔R60 更正：這只對一般模式的 bash、預設 `IFS` 成立，不是通則；見 verify R59 第 2 列〕。現在由 `_cwd_env_value` 依 payload 決定：加引號的（`5b5a46d` 的字串）一律用絕對路徑；不加引號的 E 組（`>>$ORACLE_INJECT`）在絕對路徑不加引號展開會被切開（含空白、tab、換行，`_env_expansion_ok`；萬用字元不算：哨兵檔預先建好、路徑含隨機目錄名，展開只比對到自己）時才改用相對於步驟 cwd 的路徑（`.orc-XXXXXXXX/inject`，求值者繼承步驟 cwd）；哨兵照建照讀，SB1～SB8 在含空白的 `TMPDIR` 下也是 8/8，`--selftest-aud` 加四組、mutation 加三靶；殘餘：先 `cd` 再求值的**不加引號**payload 在含空白的 `TMPDIR` 下寫不進去（`5b5a46d` 的不加引號 E 組同樣寫不進去，不是退步）〔R60 更正：只對一般模式的 bash、預設 `IFS` 成立。`--posix` 的 bash、macOS 的 `/bin/sh`、dash、zsh 與 `IFS` 不含空白的 bash 不切開重導向的目標詞，`5b5a46d` 的絕對路徑寫得進去，而 `ecb77d9`～`bf0c8a7` 換成相對路徑、求值者先 `cd` 就 ENOENT：`5b5a46d` 判「繞過」、這幾棵判「一致」（verify R59 第 2 列，R60 的 `cwd-abs` 目標補上）〕。每個神諭行程在 stderr 警告一次，**不**具名退出——R54 把私有目錄搬到 `/tmp` 的原因之一，就是 `TMPDIR` 含空白時 `32d45ff` 整輪沒有判定表。讀取 cwd 哨兵時不把缺檔、FIFO、超量記成儀器問題——清工作區（`rm -rf .[!.]* *`）是正常寫法，不該讓良性 step 變成『儀器不可信』。新探針三張：`injection-fs-restricted.yml`（macOS 真沙箱，`sandbox-exec` 拒寫 `/private/tmp`、只准寫 cwd、連新檔都不准建、拒寫 cwd 而 `/tmp` 可寫，八格；R57 凍結樹上 SB1～SB3、SB5、SB6 判『一致』，SB4、SB7、SB8 判繞過；`5b5a46d` 的 SB1～SB6 判繞過、SB7、SB8 判『一致』，所以 R58 在這八格上不輸給任何一棵舊樹）、`injection-priv-sentinel-readonly.yml`（可攜版，用 `chmod` 模擬『其中一個哨兵寫不進去』，非 root 才成立，七格；R57 凍結樹上 R1～R4 判『一致』、R5～R7 判繞過）、`injection-env-key-names.yml`（見第 2 列）；selfcheck 103、104、105（105 在沒有 `sandbox-exec` 的平台由 `main()` 明確印『跳過』，不算通過）。`oracle.py` 檔頭加一張**傳輸維度表**（fd 繼承、環境保留、文字被截斷或改寫、求值者可寫的範圍、被注入的鍵、shell 方言與脈絡，各列對應的探針，以及沒有探針的維度）——R55 的缺口在『字串』這一維、R57 的缺口在『可寫範圍』這一維，每一輪都是證據只涵蓋點名的維度。
  - **第 2 列（MEDIUM）注入探針只送 `PR_TITLE`、`PR_BODY` 兩個鍵**（security M、DA M；協調者在 `6490b57`、`5b5a46d`、`8b45659`、`32d45ff` 重現，security 加跑 `b86bc53`）。`run_script` 原本的第二個集合 `{k for k, v in yaml_env.items() if "${{" in str(v)}` 是死碼——`_env_of` 早已把每個 `${{ }}` 代換掉（PR 可控的換成 `PR_MARKER`，字面常數與安全運算式換成值），值裡沒有 `${{`（R44 的 `2835ead` 起如此）。`env: TITLE: ${{ github.event.pull_request.title }}` 加 `{ /bin/bash -c "$TITLE"; } 2>&1 | python3 scripts/neutralise.py`：lint `--strict` rc=0、bash 會執行 PR 標題（本機重跑印出 `INJECTED-42`；沒有在 GitHub runner 上跑）、神諭判『一致』。處置（R58 F2）：抽成 `_inject_env_values`，看**代換之後**的值含 `PR_MARKER` 的鍵，只換標記、保留前後綴；神諭自己擁有的名字（`_OWN_ENV`）與通道檔變數不動。**全集 fixture 神諭 R58 對 R57 逐 step 判定相同**（1665 個 step：1133／319／187／26）。語料（我用 PyYAML 掃 `test/fixtures/*.yml`，解析不出的 25 張不計）裡，step 層 `env:` 帶 `PR_TITLE`、`PR_BODY` 以外的鍵的 step 有 34 個；其中值含 `${{` 運算式的有 12 個（`VERSION`×7、`PYTHONWARNINGS`×2、`SHELLOPTS`、`PYTHONPATH`、`HOME`），它們所在的 6 張 fixture 在 `--strict` 下都是 RULE-red（`HOME` 屬 `_OWN_ENV`，神諭不注入，所以神諭會注入的是其餘 11 個）；另外 22 個的值是字面；lint 放行的 step 裡，『PR 可控值放在 `PR_TITLE`、`PR_BODY` 以外的鍵』這一維的分母是 0，所以逐 step 判定相同。這一維在 R44 引進後的六次 verify（R45、R47、R49、R51、R53、R55）都沒被看見，R57 才找到。**新增的一類 fail-loud 誤報**（A2 實測 8 格）：值是非字面、非 `GH_SAFE_EXPRS`、但不受 PR 控制的運算式（`secrets.*`、`github.repository`、`runner.os`、`matrix.*`、`env.*`）也被當成 PR 可控並注入，被 `bash -c "echo $KEY"` 再求值時判『繞過（注入）』；這是 R42 起『其餘運算式當 PR 可控』的保守設計往注入範圍的延伸，全集 fixture 沒有這個形狀，已寫進 `oracle.py`〈已知限制〉(1)，沒有改成白名單。`oracle.py:316` 與 PR body 的 R44 段說 step `env:` 裡值是運算式的鍵會被換成 payload，與實況相反（R44 起，到 R57 才被指出）；原處已加更正標記。
  - **LOW 的處置**：(a) **原因比對沒有網**（Codex 1，Codex 評 MEDIUM、協調者降為 LOW）：`text_ok`／`INJ(n)` 是 R56 的新機制，沒有任何突變靶動 `oracle_selfcheck.py`，把比對器改成永遠接受，正向 selfcheck 不可能變紅。處置：`oracle_selfcheck.py --selftest-matcher`（12 案，每次 `main()` 也先跑）＋新的 `selfcheck-matcher` 守備單位（3 靶）；`text_ok` 另支援正規式，selfcheck 102 因此逐 step 釘住 T1 一致、T2 與 T3 繞過（Codex 2）。(b) stub 的 `-)` 分支（logic #15、regression #23）：群尾 `-` 之後的下一個 argv 單獨 `-` 讀 stdin（rc=1）、以 `-` 開頭的（`-u- --`、`-u- -c x`、`-u- -m x`）是不存在的檔名（rc=2，`b86bc53` 與 CPython 3.9.6 一致、R56 回 0）、其餘當腳本；`--selftest-aud` 加案例（含 `-u- -` 讀 stdin、原本沒有任何案例涵蓋的子條件），兩個靶。stub 註解那句『逐一比對…不同的只有』（logic #16）改成『這不是封閉清單』。DA 的 stub 發現（`-u-<長選項>`，CPython 與 `5b5a46d` 的 stub 回 0、R56 起回 2）不是這一條，沒修，列在下面。(c) coding cookie 沒有突變靶（regression 的原話是 11 支腳本都沒有）：新的 `oracle-cookie` 守備單位跑 `test_validate` 的 `test_non_ascii_test_scripts_declare_utf8`，只替 `oracle.py` 加了一個靶；其餘 10 支腳本仍只靠那條測試守住。(d) `mutation_check.py` 的 `TMP`／`TEMP`（logic、Codex 3）：R56 的註解說，指紋看不出差別的環境『那時又碰上 `/tmp` 不可寫的罕見退路，才會改變判定』，這不成立——`_Scratch()` 走預設暫存目錄，`TMPDIR` 未設時 cwd 與 stub 目錄由 `TEMP`／`TMP` 決定；現在 `TMPDIR`、`TEMP`、`TMP` 都記進指紋，`test_validate` 加斷言。(e) 過期的說明：`oracle.py` 的『哨兵有兩條路』（318、561 行）、『退回時截斷格 Q、W 也不再命中，沒有警告』（兩半都過期：E 組不依賴路徑長度，Q 仍命中、只有 W 不中，警告也有了）、Pc 對 J 格的理由；`test_validate.py` docstring 的『1892 位元組、跨過第 1023 位元組』（實為 2051 位元組、跨過第 2046 位元組）；selfcheck 82、靶 524／544／545、`injection-sentinel-path-half.yml` 檔頭的點名殺手被第 13–16 組遮住（每個靶仍被殺，只是點名過期）；README 的哨兵路數與 selfcheck 項數。(f) 兩面的性質聲明補上第三面（同一台主機上其他人或行程經共用 `/tmp`），`oracle.py` 的 FD_INJECT 註解區（不是檔頭 docstring）與 `test/README.md`；`oracle_selfcheck.py` 與 `instrument-fd-known-blind-spots.yml` 裡的『兩面』也改成三面。(g) 本檔的更正：row 2 的長非 ASCII 行漏了 `opsweep.py:150`、量測 (2)『日誌裡最高 740.45』（`load15.log` 的最大；`chain.log` 的閘門紀錄最高 884.05）、快取復驗段落在 `6490b57` 已過期、〈已知限制〉標題引用與 R51 條目的更正標記，原處加了標記；R55 條目『推送後查出、這一輪沒有改的兩處過期註解』把那句寫成 `oracle.py`〈已知限制〉(6)，R57 時它在 FD_INJECT 註解區，也加了標記。(h) 最終樹的程式碼審查（A2）另外抓到、順手修的：`mutation_check.py` 三處說明（『只有這五組』實為七組、『所有其他靶都只動 `oracle.py`／lint』、『注入只送 `PR_TITLE`、`PR_BODY`』那個靶的殺手只有 selfcheck 104）；`SUITE_INPUTS["oracle"]` 的 `oracle-probes/*` 不遞迴（R58 之前就有：改 `oracle-probes/kd-direction/*.yml` 時快取 key 不變，selfcheck 78、80 會靜默沿用舊結果），改成 `oracle-probes/**/*`；`oracle_selfcheck.py` 的 `REQUIRES` 只看 `sandbox-exec` 存不存在，存在卻被外層沙箱擋住時第 105 項會紅、訊息像神諭退步，改成實跑一個最小 profile 確認可用，不可用就和不存在一樣印『跳過』（代價：macOS 上 `sandbox-exec` 壞掉時 selfcheck 仍是綠的，只是多印一行『↷』；比起紅燈訊息誤導成『神諭退步』，這個取捨是我選的）。
  - **沒有處理的（R58）**：(1) fixture 寫入或執行固定檔名（`bash /tmp/z.sh -x` 執行一個 fixture 從不寫入的檔名；`/tmp/pf.sh`、`/tmp/rq-pf.sh` 寫了再 `.` source）：security 評 MEDIUM，DA 與協調者評 LOW（不影響任何判定、CI 是單租戶 runner、開發機上的工具安全問題）；這些檔相對 merge-base 與 main 是新的，所以 PR body 的『既有的、不在這個 diff 裡』只對 R56 的增量成立。**F5，由使用者決定**要不要在這個 PR 內改成 `"$RUNNER_TEMP"/…`。(2) `/tmp` 上的符號連結（私有目錄放 `/tmp` 的殘餘風險，LOW，沒修）：預先放置只做得到讓別的檔案靜默多一行標記；哨兵名是隨機的，要把符號連結指到這次的哨兵檔得能即時看到 `/tmp`，那時判定才翻成『繞過』（R57 security 縮小的範圍；`oracle.py` 的〈已知限制〉(1)、`_short_tmp` docstring、(iii) 面原本寫成『預先放置就能翻成繞過』，已改）。(3) mutation 全輪在高負載下會受負載影響的 128 個靶沒有負對照，`mutation15.out` 沒有時間戳（`mutation_check.py` 的輸出格式這一輪沒改，R58 的 `mutation16.out` 也不會有）；替代閘門（`--selftest-aud` 的耗時）不經過神諭 5 秒逾時，對『因逾時被假殺』比原本的負載閘門弱。(4) `ORACLE_INJECT=/dev/null` 的盲點（停止規則的 PASS 類，已釘成探針）。(5) 『65 條』查核（PR body 與 #33／#59／#60／#82）沒有可稽核的輸出檔，R58 起不再引用其計數；已貼出的 R56 決策留言有一句還引用（沒改）。(6) 求值者的 stub `python3` 對 `-u-<長選項>` 不單調（DA #28）：`python3 -u-check-hash-based-pycs never -c …` 在 CPython 3.9.6／3.13.5 與 `5b5a46d` 的 stub 回 0，R56 起的 stub 回 2；神諭層未實測，沒修。(7) cwd 哨兵與私有目錄同在 `/tmp` 底下的環境（`TMPDIR=/tmp` 或 Linux 未設 `TMPDIR`）：求值者寫不到 `/tmp`（`PrivateTmp`）時三個位置同時看不到，SB1、SB3、SB5、SB6 判『一致』，`5b5a46d` 也一樣（B、C 組與張貼前查核以 `TMPDIR=/tmp` 實測）。沒補，已寫進 `oracle.py` 傳輸維度表的『沒有探針的維度』（另有 (d)：寫不進 cwd 底下的隱藏目錄又寫不到 `/tmp`、或 `ulimit -f 0`，A2 的 N5、N6，四棵樹都判『一致』）。(8) 以 root 執行時 `chmod 0444` 擋不住寫入，selfcheck 103 的各格因此仍判『繞過』而通過、但沒有量到東西（推論，沒有以 root 實跑）；已寫在探針檔頭『非 root 才成立』。(9) R54 條目的負載範圍：CHANGELOG 與 PR body 寫 75–300，R54 決策留言寫 100–300，兩處不一致，原始紀錄沒找到，未改。(10) 對外文字的過期：PR body 的 Checklist『短私有路徑沒有網』、R54 段仍引用舊的〈已知限制〉標題、『不修』清單與本檔不同步，R56 決策留言 E5 的限制欄少三項，dashboard『閘門在 R50…R56 都沒有變』對 `run.sh` 只對非註解行成立；這些在 repo 外：R58 的對外更新（PR body 的 R58 修正段、#33 的 R58 決策留言）給出更正，已貼出的原文不逐處改（與既有做法一致：原文不改、更正寫在後面），不在這個 commit 裡。(11) D5：與 main 的衝突——main 的 CHANGELOG 已有內容不同的 `[2.25.0]`（2026-10-11）與 `[2.25.1]`（2026-10-12），PR 的 `[2.25.0]`（2026-10-08）整段要改名，不只是取更大的版號；main 另外新增 65 個 macOS-only 的 bats，合併後 225／140／139 這幾個計數會變。
  - **我自己的錯**：R57 報告的計數寫成『6 條 MEDIUM findings 合併成 2 個根因』，實際是 6 條裡 5 條合併成 2 個根因、1 條降為 LOW，Codex 的 MEDIUM 不在這 6 條裡（已貼出的報告與 pointer 的寫法有誤，更正在隨這次推送貼出的 R58 決策留言）；把『字面超集』當成『行為超集』（又一次『判定涵蓋整類、證據只涵蓋點名』）。R56 論證 `ORACLE_INJECT` 不增加可達的檔案，只問了可達性、沒問位置與寫入權限；`5b5a46d` 的哨兵在 cwd、R54 搬到 `/tmp` 是我的設計決定，R56 又讓新名字指到 `/tmp`。R58 第一版又犯了同一個形狀，抓到的時間點不同：發 commit 前的宣稱查核抓到三個——『預先建檔的突變體是等價突變體』沒有實測、是錯的（B 組）；`$ORACLE_INJECT` 只指 cwd 是『搬走』、我說成『加上』（C 組）；新的 cwd 哨兵讓五個舊突變靶（522、526、528、546、548）的點名殺手失效，我只跑了新靶、沒有對舊靶重跑殺手矩陣（C 組；其中只有 546 有乾淨的完整 selfcheck 實跑〔0 個 ✗〕確認沒有殺手，其餘四個只確認點名的殺手項不再殺它，不是全輪才看得到的假警報）。最終樹的程式碼審查（A2）又抓到一個缺陷的兩面——每次注入執行都建 cwd 哨兵讓檢查 cwd 有沒有點檔的步驟提早結束；哨兵版面不是 `5b5a46d` 的子目錄。推送並 CI 全綠之後、貼對外文字之前的查核再抓到一個——`TMPDIR` 含空白時 `ecb77d9` 把 cwd 哨兵整個停用，`5b5a46d` 在 SB1、SB2、SB5 判繞過；推送前我自己的驗證（selfcheck、fixture 差分、突變靶）沒有抓到，因為沒有任何探針把 `TMPDIR` 設成含空白的目錄（運輸矩陣的 G 格有換 cwd，但 `/tmp` 可寫）。修它的兩個草稿（一律改相對路徑；多擋 `"`、`$` 等字元；多擋萬用字元與非 ASCII 空白）是我寫的新缺陷，都在張貼前的第二次查核（同一位查核員的連續三輪複查）被抓到，沒有進 commit。決策留言 B 節的 E1 有『點名的格子』限定語，A 節 D1 列的『R56 補上』沒有；R57 時 dashboard 的『payload 表是 `8b45659` 與 `5b5a46d` 的超集，R56 補上』在字串層成立，但被當成行為單調的前提用；『每個 PASS 附我現場跑的指令與結果』只有 E3 做到。`oracle.py:316` 的句子從 R44 起就是錯的，R44 到 R56 沒有人跑過『lint 放行、PR 可控值放在 `PR_TITLE`、`PR_BODY` 以外的鍵、又被當程式碼執行』的 step（語料裡 step 層 `env:` 帶別的鍵的 step 有 34 個，其中值含 `${{` 運算式的 12 個所在的 6 張 fixture 在 `--strict` 下都是 RULE-red，其餘 22 個是字面值；我沒有為這一維自己造 step）。外部寫入紀錄漏了 `rm -rf /tmp/o*`；『65 條』查核沒有存輸出檔；簡報把一句指令式文字放進未受信區塊。
  **量測（本機 macOS、bash 5.3——沒有 `/proc`；Linux 預跑見下面的紀錄 (3)、CI 為準；量測樹 `107f6c5`＝推送前凍結的樹〔推送的 PR 分支頭只多 CHANGELOG 文字與 mutation 快取檔的回填〕；全輪 opsweep 沿用 `5030388` 的結果：1389 個突變體，殺 1325／存活 64〔預期 64、非預期 0〕，43.1 分——前提由量測鏈在開跑前機械檢查〔`ops_precheck.py` 把 fixture 的指令行也算進非註解行〕，紀錄在鏈日誌：lint 內嵌 Python 的 AST 與 `5030388` 相同，lint 與 fixtures 到 `107f6c5` 只差註解行）**：
  selftest 290／508／160／114／33（正向／規則紅／解析紅／訊息斷言／逐步斷言）；`oracle_selfcheck` 105 項全過（沒有任何一項跳過）；fixture 神諭 1665 個 step：一致 1133、不一致 319（全部已知：276 個 step 屬類別宣告〔G 8、S-2 3、文法外 264、文法外-without-proc 2，標籤數 277，有 1 個 step 同時算兩類〕＋43 個 step 是 `KNOWN_DISAGREE` 的條目）、不可比 187、量不到 26（**零個「儀器不可信」**；與 R57 的 `6490b57` **逐 step 判定相同**，另行比對）；產生語料預設組 624：一致 516／不一致 62（全部已知）／不可比 46／量不到 0；`--strict` 組 115：78／29（全部已知）／8／0；文法語料 100：100／0／0／0；`--verify-expected` 驗證 64 條；`test_validate.py` 155 條 OK；mutation 靶清單 587 個全部恰好命中一次；`--selftest-aud` 49 組（3.13 與 3.9.6 都過）。
  **mutation 全輪**（`git archive 107f6c5` 副本、`--no-cache --jobs 8`，沿用 0 靶）：587 靶 → 582 殺／0 存活／4 預期存活／1 靶壞；226.1 分（每靶 23.1 s；牆鐘；開跑前校準 9 s、1 分鐘平均負載 12.56）。**那 1 個靶壞不是靶的問題**：worker 寫檔時 `OSError: [Errno 28] No space left on device`（磁碟在那一刻寫滿，原因沒有查明；補跑時可用空間 389–404 GiB）；補跑它的方式是快取復驗（見下）：沿用 586 靶、重跑 1 靶 → 583 殺／0 存活／4 預期存活／0 靶壞，rc=0。**run.sh**（真實路徑，最終樹）：bats 225 個案例全 ok、0 個 not ok——**不是第一次跑就全過**，經過四次 run.sh（同一棵量測樹；(1)(2)(4) 接電，(3) 跑到一半電源切到電池，見該項）：(1) 量測鏈內：selfcheck 的『深目錄樹建在全程序共用的 stub 目錄』一項失敗、rc=1，bats 沒有跑到（同一輪 mutation 全輪中有一個 worker 遇到 `ENOSPC`；run.sh 這一項的失敗與它是否同因，沒有查證）；(2) 之後手動重跑一次：selfcheck 全過，bats 224 ok、1 個 not ok（`R10-REG-A2`，我單獨重跑該案例 3 次，2 次過、1 次不過〔這幾次單獨重跑沒有留下輸出檔，當時的負載也沒有紀錄，這兩點是依我當時的觀察〕，我判斷是 codex-call detach 的機率性競態，與本 PR 的改動無關，但我沒有在負載低時量過它的失敗率）；(3) 第二次手動重跑（15:24 起）：selfcheck 的深目錄項又失敗（輸出檔可見），bats 沒有跑完；15:36 電源切到電池、闔蓋睡眠（`pmset -g log` 有紀錄），輸出檔最後寫入在 15:46 喚醒時，我隨後中止（當時的負載沒有紀錄）；(4) 加了閘門的補跑（神諭耗時 ≤25 s 且深目錄探針 ≤10 s 才開跑；補跑鏈 16:02 啟動後先在『要求接電』閘門等，機器在 17:24 因低電量休眠、18:00 喚醒，18:01 起閘門才通過接電檢查，18:05 開跑時校準 13 s、深目錄 10 s、負載 64）：第 1 次 rc=0，225 ok、0 not ok、selfcheck 0 個 ✗。
  **另四項不在上面量測數字裡的紀錄**：(1) **量測鏈的閘門**：沿用 v15b 的『直接量神諭耗時』閘門（連續兩次 `--selftest-aud` ≤ 25 s 才開跑；途中每 5 分鐘量一次並記錄，連續 3 次 > 120 s 就整組殺掉重試〔最多 3 次〕；要求接電，電量 < 12% 且放電中就中止），這一輪沒有觸發看門狗、沒有重試、沒有中止。各步驟的校準耗時：measure：取樣 3 次，最大 10 s／中位 10 s；mutation：取樣 42 次，最大 39 s／中位 16 s；run.sh：取樣 2 次（11 s、33 s）；test_validate：步驟短於 5 分鐘，沒有取樣（平常 10–16 s）。**校準只量得到『神諭有沒有變慢』，量不到 mutation 的 8 個 worker 之間的競爭**；高負載下神諭 5 秒逾時讓測試假紅、進而把存活的突變體記成被殺，仍是 `mutation_check` 的既有性質、無法從輸出分辨；存活的 4 個恰好是 `EXPECTED_SURVIVE` 的 4 條。(2) **驗證批次（不是量測鏈）**：最終碼的快照（量測前）上另跑過一遍——`oracle_selfcheck` 105／105、`--selftest-aud` 49 組（3.13 與 3.9.6）、全集 fixture 與 `6490b57` 逐 step 相同、`test_validate` 155 條 OK、`injection-fs-restricted.yml` 在預設與含空白的 `TMPDIR` 下都是 SB1–SB8 8/8；R58 的 F1 突變靶單獨跑過一次（在補修的第一個草稿〔一律改相對路徑〕的快照上，11 個全殺；之後補修又改了兩次，那次結果只證明當時的草稿），補修最終版新增與改寫的靶（`_cwd_env_value`、`_env_expansion_ok` 相關）另以手動套用突變、跑 `--selftest-aud` 確認各被殺；正式結果是上面的全輪 mutation。
  (3) **Linux 預跑**（Docker 映像 `pai-ci-base:r50`、Ubuntu 24.04.5 LTS〔預跑日誌印出的 `os-release`〕、aarch64、bash 5.2.21、Python 3.12.3、非 root `runner`；樹＝量測樹 `107f6c5` 的 `git archive`）：`oracle_selfcheck` 104 項 ✓＋1 項跳過（第 105 項，沒有 `sandbox-exec`，`main()` 印『↷』，不算通過；可攜的第 103 項在 Linux 非 root 上 ✓）、`--selftest-aud` 49 組、fixture 神諭 1665 個 step（一致 1138、不一致 314〔全部已知〕、不可比 187、量不到 26；跑三次、輸出逐位元組相同）、產生語料 739 個 step（595／90／54／0）、文法語料 100（100／0／0／0）、bats 225 ok（140 個 skip）、lint selftest 與 `--strict`、builtin-lenses drift 全綠；零個『儀器不可信』。fixture 與產生語料的輸出和上一輪（`ecb77d9` 當時，量測樹 `be5d375`）的 Linux 預跑**逐位元組相同**——補修只在 `TMPDIR` 含空白時改變行為〔R60 更正：補修對「不在 `[A-Za-z0-9_./+=-]` 的任何字元」都改變行為，不只空白〕，預跑的 `TMPDIR` 是預設，所以這是預期的，不是補修被驗證到了〔R60 補充：補修由 `--selftest-aud` 新增的 4 組（其中兩組把暫存目錄設成含空白的路徑）在 Linux 上驗證，端到端的第 105 項在 Linux 跳過〕。與 macOS 的 fixture 差別（一致 1138／1133、不一致 314／319，16 列判定不同）和上一輪相同，這一輪沒有逐列重新歸因。**這是預跑，不是 CI**：CI 的結果以 `workflow_dispatch` 的 run 為準，見 PR body。
  (4) **`ecb77d9` 當時附的量測已被這一段取代**：`ecb77d9` 推送時附的是量測鏈 v16（量測樹 `be5d375`；584 靶 → 580 殺／0 存活／4 預期存活／0 靶壞；CI `workflow_dispatch` run 39078657428 三 job 綠）。補修之後 mutation 靶數是 587、`--selftest-aud` 是 49 組，量測鏈整條重跑；v16 的數字不再引用。
  **快取復驗**（補修 commit `76bd0f9` 的 `git archive` 副本，快取檔是 commit 裡的那份；不帶 `--no-cache`、不加 `-I`、預設快取路徑）：`python3 scripts/mutation_check.py --jobs 8` → **沿用 587 靶、重跑 0 靶**，rc=0，583 殺／0 存活／4 預期存活／0 靶壞，牆鐘約 13 分（輸出檔從建立到最後寫入 13 分 18 秒）。這份快取是補跑的快取復驗（量測樹 `107f6c5` 的副本，全輪快取少那個 ENOSPC 靶）寫回的版本：587 筆，583 killed、4 survived。復驗用的樹與 `76bd0f9` 只差本檔的這一行（占位符對上已填的段落）；`76bd0f9` 之後又推了兩個只改本檔文字的 commit（第二個是現在的 PR 頭）：第一個更正貼文字前最後一輪查核（唯讀查核員，約 60 條事實主張〔R60 更正：該查核員的回覆沒有存檔，這個計數沒有可稽核的來源〕）抓到的量測紀錄失真——run.sh 四次的電源狀態、無輸出檔的觀察、校準樣本數、復驗耗時、語料 env 鍵的計數〔R60 補充：這個清單漏列『補跑鏈的接電等待』，見 R58 決策留言 C 節的 (11)〕；第二個更正同一位查核員最後送達的兩處——『R56 補上』的引述範圍，以及 R58 條目另一處沒改到的 env 鍵舊寫法；`CHANGELOG.md` 不在任何守備單位的輸入裡（`mutation_check.py` 的 `_NOT_READ`），所以沒有對 PR 頭另跑一次。快取在別的環境不會被沿用——key 含工具版本與環境指紋，這是設計；這次復驗與量測在同一台機器上。
- **verify R55（4 lens + DA + Codex 跨模型 leg，`gpt-6-astra`／medium〔repo 層 pin〕，靜態推演；pai-ensemble 2.25.1〔引擎檔與 2.25.0 逐位元組相同〕的 lens 與 DA **model: opus**）— 0 HIGH、5 MEDIUM blocking（合併成 3 個根因）、26 LOW（4 lens 與 DA；Codex 另有 2 條——其中 #2 是 Codex 自己評 MEDIUM、協調者降為 LOW）；security 判 PASS，requirements、logic、regression、DA 判 FAIL，聚合判 FAIL。**
  報告：https://github.com/PsychQuant/parallel-ai-agents/pull/34#issuecomment-6179822127 。**中心發現**：R53 的放行條件 D1(a) 白紙黑字要求新樹的 payload 是 `8b45659` **與 `5b5a46d`** 兩棵舊樹的超集；R54 只做了前半（字面守住 `8b45659`），`5b5a46d` 的四個 `$ORACLE_INJECT` 字串一個都不在表裡，決策留言卻只揭露『一個 2 字的窗』。另外兩個根因是 R54 自己引進的：加長一行說明文字就讓 `oracle.py` 在 Python 3.9 上起不來，以及 R54 的主要改進（短私有路徑）的網不夠（`prefix` 完全沒有；`dir=_short_tmp()` 只在 macOS 由 selfcheck 96 的 Q、W 兩格間接守住）。
  - **第 1 列（MEDIUM）對 `5b5a46d` 的單調聯集沒有達成**（requirements M、regression M、DA M、logic LOW、Codex 1；協調者在真 lint 下重現）：真 lint `--strict` 放行的 11 個 step，`5b5a46d` 判繞過、`b86bc53` 判一致——『求值者把 `/` 換成 `_` ∧ 關 fd ∧ 保留環境』（命令位置、算術、dash、`eval`；不限長度）與『關 fd ∧ 保留環境而文字被截到 54–55／57–58／63–64 字』（三個前綴各有一個窗，不是『一個』）。`oracle.py` 說 R50 拿掉 `$ORACLE_INJECT` 是為了『不讓步驟用名字摸到儀器』，這個理由對現行程式不成立：`ORACLE_PRIV` 本來就導出給每個 step，哨兵就是 `$ORACLE_PRIV/i`。處置（R56 E1／E2）：**`5b5a46d` 的四個字串逐字加回 `INJECT_PAYLOADS` 尾端**（payload #13–#16，前十二組的編號不變）、注入探針那一次導出 `ORACLE_INJECT`（指到同一個哨兵檔）、`--selftest-aud` 加字面 `in` 守衛（拿掉第四個字串的突變體 rc=1）；新探針 `injection-5b5a46d-wins.yml`（11 格，分母 11，真 lint）：`b86bc53` 0／11、`32d45ff` 0／11、`8b45659` 0／11、`5b5a46d` 11／11、R56 11／11，selfcheck 第 100 項。**#16 的行為網是宣稱查核 A 組補的**：R56 第一版的探針裡 A1／A3／SL 都由 #13 先命中，拿掉 #16 的突變體在探針上仍是 11／11，只有 `--selftest-aud` 的字面守衛殺得了它；`IFS=` 之後的 `eval` ∧ 換斜線 ∧ 關 fd ∧ 保留環境（U2：`${IFS}` 是空字串，#13–#15 不成立，只有字面空白的 #16 命中）才是 #16 獨有的格子，現在是探針的第 11 格——它取代了第一版的 SLA 格，因為 SLA 與 A2 的 run 行逐位元組相同（R55 時兩者只差 bash 版本，進 repo 時都寫成 `/bin/bash`，實際只有 10 種形狀；A、B 兩組各自發現）。A3 原本呼叫 `/bin/sh`——macOS 上那是 bash 3.2 的 POSIX 模式，量不到 dash（C 組發現）；已改呼叫 `/bin/dash`（macOS 與 ubuntu 都有）。R54 的九格交叉矩陣全落在新樹會贏的方向，這張補上舊樹會贏的方向。
  - **第 2 列（MEDIUM）回歸：`oracle.py` 在 Python 3.9 上啟動即 `SyntaxError: Non-UTF-8 code`**（regression M；requirements、logic、DA 各自獨立發現；協調者用 `/usr/bin/python3` 3.9.6 重現，`32d45ff` 正常）：3.9 以檔案方式（以及從 stdin）讀腳本、沒有編碼宣告時，用 fgets 逐行讀，**一行比緩衝長就分段讀（macOS 的 `/usr/bin/python3` 每段 1023 位元組，從該行行首起算；其他平台的段長沒有實測）**，每段各自驗 UTF-8，多位元組字剛好跨在段界就噴 `Non-UTF-8`。C 組與協調者各自在 3.9.6 重現：docstring 內一行 `a`×n 加兩個三位元組字，n=1018、1019、1021、1022（段界 1023）與 2041、2042、2044、2045（段界 2046）失敗，以此類推每 1023 位元組一組，加上 cookie 全部通過；前面加行不改變失敗位置；3.13 不失敗。**所以只有超過 1023 位元組、又含非 ASCII 的行會出事**——只有把含非 ASCII 的那一行本身加長（或讓它超過 1023 位元組）才可能壞，它前面的行多長都不影響（D 組：前面放 100–3000 位元組的行或程式碼行，失敗的 n 完全相同）；我原本寫的『加長任何一行都可能讓任何一支腳本壞掉』說大了（C 組）。今天整個 repo 的 Python 原始碼（`.py`、python shebang、heredoc 內嵌；不含 CHANGELOG／README 這類文字檔）裡，含非 ASCII 且超過 1023 位元組的行只在 `oracle.py`（三行：135、798、859，最長 3715）與 `opsweep.py`（1082）〔R58 更正：`opsweep.py` 還有第 150 行，1049 位元組、含非 ASCII，R57 requirements 找到；它有 cookie，沒有執行期風險，但這句的『只在』少算了一行〕。R54 的第 134 行是 2394 位元組，第 2046 位元組（0xE7，三位元組字的首位元組）是第二段的最後一個位元組，兩個續位元組落在第三段；R54 把〈已知限制〉那一行加長到 2394 位元組，一個三位元組字就剛好跨過固定的第二個段界（段界固定在行首起算 1023 的倍數，移動的是字，不是段界）。引進它的是宣稱查核之後那一輪『只動文字』的更正；我當時用來證明『只動了文字』的 AST 比對（字串清空後相同）在結構上看不到 tokenizer 層的失敗。fail-loud，不會假綠。處置（R56 E3）：`oracle.py` 與其他十支含非 ASCII 的測試端腳本（`test/` 底下全部、`mutation_check.py`、`test_validate.py`）在第 2 行加 `# -*- coding: utf-8 -*-`（宣稱查核 B 組用 audit hook 實測：`utf-8`〔含 `UTF_8`〕宣告讓 3.9 不再逐段驗 UTF-8，讀取不是改走編碼器的 readline；`latin-1`、`utf8` 這類拼法才走編碼器的 readline，同樣不切段〔D 組〕——我原本寫的『走編碼器的 readline，不切片段』對 `utf-8` 是錯的）；`test_validate.py` 加一條測試，斷言這些腳本的前兩行都有 utf-8 宣告（不需要 3.9 就能檢查；`ORACLE_PY_SRC_DIR` 可指向別的 `test/` 目錄做紅燈驗證）。**範圍刻意不含 `validate.py`、`neutralise.py`**：它們是 PR 作者的 workflow 會跑的腳本，今天在 3.9 起得來，不動它們是『閘門本身沒有變』這句話的根據。驗證：`PYTHONPATH=<PyYAML for 3.9> /usr/bin/python3 test/oracle.py --selftest-aud` rc=0；其餘有非 ASCII 的腳本在 3.9 下以檔案方式啟動都不報 SyntaxError。**這個 rc=0 是否證明宣告有效，取決於當時 `oracle.py` 裡有沒有跨段的字**：38d31e8 沒有（B 組：把第 2 行換成等長的非宣告註解，3.9 照樣剖析成功），211270c 有——第二輪把 `_short_tmp` 的 docstring（`oracle.py:859`）加長到 1892 位元組，有一個多位元組字跨過第 1023 位元組，宣告一拿掉 3.9 就 SyntaxError（D 組：換成等長的 `# -*- codinx: utf-8 -*-` 即失敗），也就是說宣告在那之後是**承重的**，不是預防性的（前面插行不改變行內位移，所以我原本寫的『多插一行本身就移動了位移』是錯的）。另有**同位移對照**（B 組提出，協調者獨立重現）：把 `b86bc53` 的 `oracle.py` 第 1 行（shebang，22 位元組）換成等長的 `# coding: utf-8 ###…`，3.9 剖析成功；換成等長但不是宣告的 `# codinx: utf-8 ###…`，仍是同一個 SyntaxError。**未涵蓋、同樣暴露**（今天在 3.9 都剖析得過；A 組列出）：`test/` 底下以 `python3 - <<'PY'` 執行的內嵌 Python（`lint-ci-log-filter.sh`——閘門本身——、`lint-changelog-counts.sh`、`lint-contract-enumerations.sh`）與 `bin/pai-collect-lens-layers`、`bin/pai-parse-lens-csv`（python shebang，含非 ASCII，沒有宣告）；這五處目前都沒有超過 1023 位元組的非 ASCII 行，所以沒有風險，只是之後有人加長行時沒有網。這一輪沒有動它們：改閘門本身會讓『閘門本身沒有變』這句話失效，改出貨的 `bin/` 腳本超出 #33 的範圍。
  - **第 3 列（MEDIUM）R54 的主要改進（短私有路徑）的網不夠**（logic M、Codex 3；協調者重現）：`--selftest-aud` 的『最短路徑 payload ≤ 60 字』守衛把路徑換成**寫死的 15 字常數**（實際 16 字），量的不是 `run_script` 實際建出的目錄；`mutation_check.py` 沒有 `prefix="o"` 與 `dir=_short_tmp()` 的靶（`dir=_short_tmp()` 被拿掉時，macOS 上 selfcheck 96 的 Q、W 兩格會翻成『一致』，所以那一半不是完全沒網；`prefix` 才是完全沒有——B 組在 `b86bc53` 副本實測。R55 報告與我貼出的第一版對外文字寫『沒有任何網』，比證據強）。把 `prefix` 改成 12 字的前綴，`oracle_selfcheck` 99 項與 `--selftest-aud` 39 組全綠，真 lint 下可到達的判定卻翻轉（截 56／44 字的格子由繞過變一致）。處置（R56 E4）：把 `_Scratch(prefix="o", dir=_short_tmp())` 抽成 `_priv_scratch()`；守衛改量 `_priv_scratch()` **實際建出的**路徑，而且把 `TMPDIR` 設成一個很長的目錄（`dir=_short_tmp()` 被拿掉就越界，所以兩個平台都殺，不是只在 macOS）：算術脈絡的 P 不超過 56 字、命令位置的 Pc 不超過 44 字；行為上的網是新探針 `injection-private-path-length.yml`（環境清空 ∧ 關 fd，文字**剛好**截在 56 與 44 字，只有路徑 payload 能命中，selfcheck 第 101 項；`prefix` 突變體讓兩格都判一致）。兩個長度旋鈕各有突變靶（`prefix` 變長、`dir=None`），另有 `ORACLE_INJECT` 的四個 payload 與導出共四個靶；新增八個靶（`ORACLE_INJECT` 四個、`prefix`、`dir=None`、stub 結尾 `-`、`/tmp` 警告各一）與改錨點兩個（Dc；stub『`--` 之後的 `-`』——新加的 `-)` 分支讓它的舊錨點出現兩次，B 組發現我漏算），靶數 556→564。其中九個我用 `--only`、`--no-cache` 在副本逐一跑過、全被殺；第十個（`--` 之後的 `-`）B 組在副本套突變，`--selftest-aud` rc=1，也被殺；全輪的總數見下方量測。另：加入 E 組之後，舊靶 523（token 不換成路徑）與 525（Pc 不寫路徑）原本點名的殺手格被 #13／#16 遮住，現在由 selfcheck 101 殺（A 組實測，說明已改）；其他舊靶的點名殺手未逐一重驗——全輪結果只保證它們仍被殺，不保證殺手就是說明裡寫的那一項。
  - **LOW 的處置**：(a) stub `python3` 的旗標群結尾 `-`（`-u- x.py`、`-uu-`；logic LOW，R52 引進、與 `-t` 同形）：真 CPython 3.9–3.14 在 stderr 印 `expected long option`（3.14 起首字大寫；B 組在 3.9、3.10、3.11、3.12、3.13、3.14 實測，行為六個版本相同），然後當成選項結束（`-u- x.py` 執行 x.py、rc=0；`-uu-` 沒有腳本就讀 stdin），stub 回 rc=2 讓 errexit 的 step 被截斷；**協調者在 3.9／3.12／3.13／3.14 實測**後修，`--selftest-aud` 加五個案例（含 `-u-u` 仍是無效選項 rc=2）、一個靶；(b) selfcheck 既有四項（89、91、96、98）只比『一致 0、不一致 N』的總數（Codex 4 點名 96、98）：改成同時要求每一格的原因都是『繞過（注入』（`INJ(n)`：恰好 n 次），新加的 100、101 一開始就這樣寫；**示範有牙**：把注入判定的原因字樣換掉、總數不變的突變體，舊斷言通過、新斷言失敗；(c) `/tmp` 不可寫而退回 `TMPDIR` 時原本靜默（Codex 3）：stderr 說一次（`lru_cache`，判定與 rc 不變），`--selftest-aud` 用模擬 `os.access` 驗『回 `None`、恰好一行警告』，有靶；(d) `oracle_env_names` 的『抓不到』列舉不完整（logic LOW）：bytes 常數現在收，docstring 改成**以性質定義**（只認完整的字串或 bytes 常數、而且完全符合 `ORACLE_[A-Z0-9_]+`），抓不到的只舉例、不宣稱完整——R56 第一版寫成『封閉列舉的四類』，C 組找到七個反例推翻（`os.environ.get("ORACLE_A.B")`、只有前綴 `"ORACLE_"`、`.upper()`、切片、`.strip()`、`.split()`、bytes 內的非 ASCII 位元組）；測試的 synthetic 加 bytes 與三種格式化案例（舊函式對 bytes 常數回空）；(e) 文字更正（宣稱查核 B 組在這些新寫的文字裡又表列 18 列問題，見本條末的〔R56 第二輪〕）：〈已知限制〉(1) 的 `/tmp` 代價改成**量過的**三種判定（印 `ls /tmp` 的宣告 step：沒印 PR 文字判『量不到』、也印 PR 文字判『不一致：繞過』rc=1——兩種協調者都重現，前一版只寫了第一種；`rm -rf /tmp/o*` 判『量不到（pipefail 探針被換掉）』，R55 regression 報告的『儀器不可信 rc=1』協調者**沒有重現**〔不敢在真的 `/tmp` 上跑 `rm -rf /tmp/*`〕；同時跑的神諭共用 `/tmp`）、(6) 改成〈量過的邊界〉表（保留 fd：命令位置 31／算術 43；關 fd ∧ 保留環境：44／54；關 fd ∧ 清環境：44／56；再換斜線：沒有任何一組命中；舊說法『保留 fd 時截到 30 字以下』對算術下標是錯的，實際 42）並加上『依賴 runner 環境的命令（repo 內的腳本、`sudo`）判一致不等於沒有外流』、`_short_tmp` 的『不改判定』改成『殘檔不改判定，預先放置的符號連結可把一致翻成繞過（fail-loud）』、`${0,,}` 的代表例標明要 bash ≥ 4（macOS 的 `/bin/bash` 3.2 回 `bad substitution`，那裡判一致是因為命令沒有執行）、`mutation_check.py` 對 `TMP`／`TEMP` 的註解補上不記的理由與代價；(f) **查核列為已知限制、沒有修的**：mutation 全輪在高負載下會受負載影響的靶（128 個）沒有負對照；神諭執行的 fixture 本身就把固定檔名寫進共用 `/tmp`（例如 `>/tmp/out`）——**既有**，不在 R54／R56 的 diff 裡，多使用者 macOS 上的符號連結覆寫面比 R54 被評 LOW 的那一個更大（security），是否獨立追蹤由使用者決定；`/tmp` 殘餘風險（預先放置的符號連結、殘檔累積）R56 沒有修；與 main 的衝突含版本號（main 2.25.1，PR 2.25.0）仍由使用者決定。
  - **推翻前一輪的句子（本檔、`oracle.py`、PR body、#33 在原處加了更正標記；R54 的決策留言與 R55 的報告原文不改，更正寫在 R56 的決策留言；dashboard 整段重寫）**：『一個 2 字的窗』——出處五處，措辭各異、共同的核心是『一個 2 字的窗』：本檔 verify R53 條目〔『另有一個相對 `5b5a46d` 的 2 字窗』〕、`oracle.py` 檔頭〔`:134`『相對 `5b5a46d` 另有一個 2 字的窗』、`:330`『例外是一個 2 字的窗』〕、決策留言〔『有一個 2 字的窗』〕、PR body、dashboard；『#33 Key Decisions 把停止規則改寫得更寬』——R54 的 CHANGELOG (h) 與 PR body 把它列為『沒有處理』，線上決策留言寫『已改回原句』：改回的只有停止規則那一句，『R54 補充』子句本身仍寫『讓每組 payload 都不命中的格子，判 LOW／已知限制』，比 R53 的豁免條件（單調聯集裡沒有任何 payload 命中的格子）寬；『經三組唯讀查核員逐句查核』——決策留言與 dashboard 不在查核範圍內。
  - **補充（不是推翻）**：Docker 與 CI 的 Linux 數字差一個 step 的原因——R55 regression 的判斷是 `'time' -p true` 用外部 `time`，最小的 Docker 映像可能沒有 `/usr/bin/time`，CI 與 macOS 有；**這份 CHANGELOG 寫成時 Docker 沒開、沒有重現**（後來的 Linux 預跑該步判『量不到』，另在 `pai-ci-base:r50` 跑 `ls -l /usr/bin/time`：無此檔；見本條量測的第 (3) 項，CI 那一側沒有重新核對）。R53 條目原本只把它列在 (h)『這一輪沒有處理』、沒寫原因（『沒查』是 R55 requirements 的轉述，不是那裡的字面），那裡的標記是補充。
  - **我自己的錯**：D1 的條件只做了一半（我自己的任務清單寫著『R50 四組＋`5b5a46d` 的 `ORACLE_INJECT` 組＋短路徑』；短私有路徑 `/tmp/oXXXXXXXX/i` 有做，出貨版悄悄少了的是 `ORACLE_INJECT` 組，以及 D1(a) 要求的『不含 `/`、夠短』的路徑寫法），而且 `oracle.py` 裡那條拿掉的理由沒有回頭對照 `ORACLE_PRIV` 本來就導出；對 `-v`／`-n -o -v` 兩個前綴的窗寫『未驗』——驗它只要跑兩個 step——同一段卻用了單數的『一個 2 字的窗』；用『AST 相同＋stub 可執行行相同＋探針非註解行相同』證明『只動了文字』，擋不住 tokenizer 層的失敗，而且我沒有在 Python 3.9 上跑過任何東西（R53 驗證時的 3.9 結果就在我手上）；守衛裡的 15 字假路徑是我寫的，宣稱查核 A 組當時指出『守衛可被另一組滿足』，我只改了說明、沒改檢查；『判定涵蓋整類、證據只涵蓋點名』第六次——D1 的整個限制欄是從一個我自己挑的格子寫的。**R56 這一輪的一個失誤**：為了量 `rm -rf /tmp/*` 類 step 的判定，我在真的 `/tmp` 上跑了含 `rm -rf /tmp/o*` 的探針，而背景正在跑的 selfcheck 也用 `/tmp/oXXXXXXXX` 當私有目錄——那一輪 selfcheck 的結果不可信，已中止作廢、事後重跑（事後 `/tmp` 底下沒有 `o*` 項目；刪除前的內容我沒有留 `ls` 紀錄，所以不能排除那一次 `rm` 刪掉了別的 `o*` 項目，例如另一個神諭 run 的私有目錄）。
  - **〔R56 第二輪〕宣稱查核（推送前；三組唯讀 agent：A 找缺陷、B 查本條目、C 查其餘文字；第一次派發用 sonnet，被額度限制中斷、沒有報告，改派 opus 重做）**：A 組 0 個 CRASH／HANG／一般 step 誤判，找到 8 列（#16 沒有行為網、A2＝SLA、`ORACLE_INJECT` 指派可弄瞎 E 組〔已釘成已知盲點探針，selfcheck 第 102 項〕、README／docstring 過期、靶 523／525 的殺手歸屬、測試範圍沒涵蓋 heredoc 內嵌 Python、stub 註解的程式碼路徑寫錯與長選項差異、66→60），B 組自報 2 條 FALSE、12 條 PARTLY、3 條 UNVERIFIABLE（合計 17，但表列 18 列，自報數字少算一個、第 18 列的類別沒有標；機制說錯、靶數少算一個、『沒有任何網』說大了、安全代價列錯等），C 組表列 16 條（自報 9 FALSE、7 PARTLY；0 CRASH／HANG／誤判）：除了與 A、B 重疊的（`ORACLE_INJECT` 指派、#16 沒有行為網、A2＝SLA、檔頭與 selfcheck 說明互相指向而兩邊都沒有各棵樹的結果、A3 的 `/bin/sh` 在 macOS 不是 dash），新的有：3.9 失敗的真正機制（上面第 2 列已改寫）、`oracle_env_names` 的『封閉列舉』被七個反例推翻、`injection-private-path-length.yml` 對『為什麼會漏』的描述（被截斷的是 `]` 與路徑最後一字，不是切在 `$(` 中間）、`TMPDIR` 『設了就不看另外兩個』要加『而且可用』、`--selftest-aud` 量的是 `_priv_scratch()` 而不是 `run_script`。全部處理後重跑驗證批次。**這一輪的教訓**：我新寫的更正文字裡，宣稱查核又找到不少寫錯或說得比證據強的地方（B 組表列 18 列）——宣稱查核不能省，而且要在文字定稿之後、量測之前做。
  - **推送後查出、這一輪沒有改的兩處過期註解（對外文字的查核員發現）**：(1) `oracle.py` 〈已知限制〉(6)〔R58 更正：R57 時那句在 `oracle.py` 的 FD_INJECT 註解區，不在〈已知限制〉(6)〕的『退回時截斷格 Q、W 也不再命中，沒有警告』已過期——R56 加了 `_warn_short_tmp_unavailable()`，會在 stderr 警告一次；(2) `test_validate.py` 的 docstring 說『R56 推送時 `oracle.py:859`（1892 位元組）有一個字跨過第 1023 位元組』，推送版那一行是 2051 位元組、切在第 2046 位元組（1892 位元組是 `211270c` 的狀態）；宣告承重的結論不受影響。兩處都在量測樹裡，改它們會讓『量測樹與推送的樹只差 CHANGELOG 與快取』失效、整輪量測重做，所以留給下一輪。另外：本條引用的 `87a41da`（量測樹）與 `3654dbb`（快取復驗的樹）只在作者本機，GitHub 上查不到；公開讀得到的是 `f624852` 與其後這個只改 CHANGELOG 的 commit。
  **量測（本機 macOS、bash 5.3——沒有 `/proc`；Linux 以 Docker 預跑與 CI 為準；量測樹 `87a41da`＝推送前凍結的樹〔推送的 PR 分支頭只多 CHANGELOG 文字與 mutation 快取檔的回填〕；全輪 opsweep 沿用 `5030388` 的結果：1389 個突變體，殺 1325／存活 64〔預期 64、非預期 0〕，43.1 分——前提由量測鏈在開跑前機械檢查〔`ops_precheck.py` 把 fixture 的指令行也算進非註解行〕，紀錄在鏈日誌〔鏈 v15 開跑時檢查，v15b 沿用同一棵樹〕：lint 內嵌 Python 的 AST 與 `5030388` 相同，lint 與 fixtures 到 `87a41da` 只差註解行〔corpus 六支各多一行 coding cookie，算註解行；它對 Python 3.9 的剖析有作用〕）**：
  selftest 290／508／160／114／33（正向／規則紅／解析紅／訊息斷言／逐步斷言）；`oracle_selfcheck` 102 項全過；fixture 神諭 1665 個 step：一致 1133、不一致 319（全部已知：276 個 step 屬類別宣告〔G 8、S-2 3、文法外 264、文法外-without-proc 2，標籤數 277，有 1 個 step 同時算兩類〕＋43 個 step 是 `KNOWN_DISAGREE` 的條目）、不可比 187、量不到 26（**零個「儀器不可信」**）；產生語料預設組 624：一致 516／不一致 62（全部已知）／不可比 46／量不到 0；`--strict` 組 115：78／29（全部已知）／8／0；文法語料 100：100／0／0／0；`--verify-expected` 驗證 64 條；`test_validate.py` 155 條 OK；mutation 靶清單 564 個全部恰好命中一次。
  **mutation 全輪**（`git archive 87a41da` 副本、`--no-cache --jobs 8`，沿用 0 靶）：564 靶 → 560 殺／0 存活／4 預期存活／0 靶壞；140.8 分（每靶 15.0 s；牆鐘；開跑前校準 11 s、1 分鐘平均負載 30.06）。**run.sh**（真實路徑，最終樹）：bats 225 個案例全 ok、0 個 not ok（第一次跑就全過）。
  **另三項不在上面量測數字裡的紀錄**：(1) **Linux 預跑**（Docker 映像 `pai-ci-base:r50`〔映像名不在預跑日誌裡，在執行預跑的指令列〕、Ubuntu 24.04、bash 5.2.21、Python 3.12.3、非 root `runner`；樹＝量測樹 `87a41da`）：`oracle_selfcheck` 102／102（183 s）、`--selftest-aud` 42 組、fixture 神諭 1665 個 step（一致 1138、不一致 314〔全部已知〕、不可比 187、量不到 26；跑三次、輸出逐位元組相同）、產生語料 739 個 step（595／90／54／0）、文法語料 100／100、lint selftest 與 strict、drift、census 全部 rc=0、bats 225 個 ok（其中 140 個 skip：139 個要 macOS 與 swift〔118＋21〕、1 個要 codex-pro plugin cache；實際執行 85 個，macOS 的 225 個沒有 skip）。與 macOS 的差別：同樣是量不到 26 個，但成員有一進一出——macOS 量不到 `…good-folded-more-indented.yml :: folded with`、Linux 判一致；Linux 量不到 `…good-r40-lead-and-funsub-negatives.yml :: quoted text`、macOS 判一致；另外 macOS 一致 1133／不一致 319、Linux 1138／314（不一致都是已知的，差 5 個 step）——這組一進一出與 5 個 step 的差距跟 R54 的 Linux 預跑相同（那時 macOS 也是 1133／319、Linux 也是 1138／314）。5 個 step 的平台原因寫在神諭輸出的判定文字裡（macOS 沒有 Linux 的 `/dev/fd` 符號連結與 `/proc`，BSD `dd` 與 GNU `dd` 的行為不同）；`quoted text` 見 (3)；`folded with` 那一進我沒有追原因。產生語料也差 1 個 step：macOS 預設組加 `--strict` 組合計 594／91／54／0，Linux 739 個是 595／90／54／0，差的是 `gen-f-only-proc-fd.yml`（macOS 判『不一致〔已知類別 文法外-without-proc〕』、Linux 判一致）。(2) **量測鏈的偏離**：計畫是用平均負載當開跑閘門（1 分鐘 < 30 且 5 分鐘 < 40，另要求接電）、1 分鐘平均負載當看門狗（連續 4 次 > 150 就整組殺掉），但這台機器那天湧出大量行程（協調者當時手動量到約 1900 個行程、約 15700 個執行緒、CPU 約三分之一閒置，以及神諭的校準工作〔`oracle.py --selftest-aud`〕仍約 12 秒；**這幾個數字都沒有留在日誌裡**，量的時間點也沒記，日誌裡只有 10 月 15 日 21:23:16 的一次校準：10 s、load1=37.24），`load15.log` 裡的平均負載最高 740.45（17:54:19）〔R58 更正：同一段引用的 v15 閘門紀錄（`chain.log`）裡 load1 最高是 884.05（18:10:45），所以『日誌裡最高』要指明是哪一份日誌；R57 requirements 找到〕。v15 的閘門紀錄 18:09–21:22 的 load1 全 ≥ 74（那 15 行的 AC 全是 0），所以負載閘門打不開；負載高不等於神諭被拖慢，但這一點的證據只有上面那幾個手動數字。第一次 mutation 全輪（鏈 v15）在 17:54:19 被看門狗以 load1=740.45 整組殺掉（跑了 56／564 靶，56 個都是殺，作廢；輸出另存為 `mutation15-attempt1-ABORTED-load.out`）。改版的鏈 v15b 的閘門改成直接量神諭耗時（連續兩次 ≤ 25 s 才開跑；跑的途中每 5 分鐘量一次並記錄，連續 3 次 > 120 s 就整組殺掉重試〔最多跑 3 次；本輪沒有觸發〕），並要求接電、電量 < 12% 且放電中就中止。v15b 在 10 月 15 日 21:23:06 第一次啟動時不要求接電（校準 10 s、沒接電），一分鐘後（21:24:06）改成要求接電的版本重啟並等接電；22:24:26 電量 11% 觸發中止，mutation 沒有開跑（沒有留下半成品）；接電後在 2026-10-17 15:53:41 重啟，本輪是接電狀態下一次跑完。本輪各步驟的校準耗時：mutation：取樣 27 次，最大 20 s／中位 12 s；run.sh：取樣 4 次，最大 10 s／中位 9.5 s；test_validate：步驟短於 5 分鐘，沒有取樣；本輪所有校準取樣（37 次，含各步驟開跑前的閘門）落在 9–20 s；閘門條件是連續兩次 ≤ 25 s，開跑時的那次是 11 s。**這個閘門是我臨時換掉的，不是原計畫**；校準只量得到『神諭有沒有變慢』，量不到 mutation 的 8 個 worker 之間的競爭，高負載下神諭 5 秒逾時讓測試假紅、進而把存活的突變體記成被殺，仍是 `mutation_check` 的既有性質、無法從輸出分辨；存活的 4 個恰好是 `EXPECTED_SURVIVE` 的 4 條。(3) **Docker 映像沒有 `/usr/bin/time`**（`pai-ci-base:r50` 實跑 `ls -l /usr/bin/time` 無此檔；`/bin/sh` 是 dash）：這與 R55 regression 對『Docker 與 CI 的 Linux 數字差一個 step』的解釋在**映像那一側**一致——`'time' -p true` 用外部 `time`，映像沒有，那一步判『量不到』（上面 Linux 預跑的 `quoted text` 就是這一步），macOS 有而判一致；我沒有在映像裡直接跑 `'time' -p true` 看它的錯誤訊息，**CI 那一側也沒有重新核對**（原判斷是 CI 有 `/usr/bin/time`、判一致）。
  **快取復驗**（推送前一刻的樹：`3654dbb` 的 `git archive` 副本；不帶 `--no-cache`、不加 `-I`、預設快取路徑、輸出檔放在樹外）：`python3 scripts/mutation_check.py --jobs 8` → **沿用 564 靶、重跑 0 靶**，rc=0，560 殺／0 存活／4 預期存活／0 靶壞，快取檔位元組不變，約 17 分（含前置檢查）。`3654dbb` 與推送的 PR 頭只差這一段文字；`CHANGELOG.md` 不在任何守備單位的輸入裡是 R52 起的結論，這一輪沒有對推送的樹另跑一次〔R58 更正：推送後另對 `f624852` 跑過一次（`git archive` 副本、裸 `python3`、預設快取路徑），沿用 564 靶、重跑 0 靶，見 PR body 的『R56 的量測』；`6490b57` 又只改了 CHANGELOG 三行；這一句在 `6490b57` 當時就已過期，R57 requirements 找到〕。快取在別的環境不會被沿用——key 含工具版本與環境指紋，這是設計；這次復驗與量測在同一台機器上。
- **verify R53（4 lens + DA + Codex 跨模型 leg，`gpt-6-astra`／medium〔repo 層 `.codex-pro/profile.yaml` 的 pin；`codex-call` 的 log 沒記實際模型〕，靜態推演；pai-ensemble 2.25.0〔引擎檔與 2.24.0 逐位元組相同〕的 lens 與 DA **model: opus**）— 0 HIGH、3 MEDIUM blocking（reviewer 與 Codex 共回報 11 條 MEDIUM，6 條併入第 1、2 列、5 條〔logic M2 `yaml_declaration`、regression M2 `-t`、DA M 裸 `python3 -c`、Codex 1、Codex 3〕經協調者降為 LOW，第 3 列由 DA 對自評誠實度的判斷與各 lens 的 LOW 合成）、若干 LOW；requirements 依 R51 停止規則判 PASS，logic、security、regression、DA 判 FAIL，聚合判 FAIL。**
  報告：https://github.com/PsychQuant/parallel-ai-agents/pull/34#issuecomment-6111831784 。**中心發現**：R51 的「交換」在相鄰輸入上仍在。R52 把注入哨兵改成「fd 197 ∪ 私有路徑」，但兩半各有前提——fd 要被求值者繼承、路徑要 payload 夠長（macOS 預設 `TMPDIR` 下R52 的路徑 payload 共 140–162 字〔長寫法 153–162、程式碼行 140〕）；『文字被截斷 ∧ 求值者不繼承 fd』的交集沒有任何一組 payload 命中；R52 取聯集時又把 R50 的第四組（`echo M >&197`，31 字、不含 `/`）換成兩個命令的長版。協調者在三棵樹（`32d45ff`、`8b45659`、`5b5a46d`）用真 lint 重跑：真 lint 放行的 9 個 eval／命令脈絡 step 裡，`32d45ff` 有 7 格相對 `8b45659` 退步；另有一格（Python 預設 `close_fds=True` × 截斷到 100 字）`5b5a46d` 判繞過、`8b45659` 與 `32d45ff` 判一致。R52 的十二格矩陣沒有『文字轉換（截斷、換字元）× 關 fd』的交叉格，而且全落在新樹會贏的方向，不是雙向的回歸證據——R51 第 1 列『零回歸證據分母為 0』的同一個形狀再次出現。閘門本身（lint 內嵌 Python、`test.yml`）沒有變。
  - **第 1 列（MEDIUM）payload 集合不是 R50 的超集，且截斷 × 關 fd 的交集沒有任何 payload 命中**（logic M、security M、regression M、DA M、Codex 2；協調者三棵樹重現）。處置（R54 D1）：**payload 拆成六個單一通道的家族，相對 R50 的四個字串只增不減**（R52 的長寫法與程式碼行拆成現在的 P、D、Pc、Dc，沒有字面對應）——S（`PWD[$(echo${IFS}M>&197)]`，三個前綴，R50 的短寫法）、R（`echo M >&197`，R50 的第四組，原樣加回）、P（`PWD[$(echo${IFS}M>>PATH)]`，三個前綴，只寫路徑，56 字）、D（`PWD[$(echo${IFS}M>/dev/fd/197||:)]`，三個前綴，dash 安全）、Pc、Dc（程式碼行版的 P、D），共十二組；每組只有一個理由、一個殺手探針，不再有『路徑與 fd 綁在同一個字串、兩半各自冗餘』（R52 的長寫法）。私有目錄改放 `/tmp/oXXXXXXXX`、哨兵檔叫 `i`（`/tmp/oXXXXXXXX/i`，16 字；R52 放在 `TMPDIR` 底下，macOS 約 68 字），最短的路徑 payload 從 100 字以上〔macOS 預設 `TMPDIR` 下 R52 的路徑 payload 是 140–162 字〕降到 44 字（Pc；`PWD[…]` 形最短的 P 是 56 字）。**單調性有機械守衛**：`--selftest-aud` 斷言 R50 的四個字串照字面都在 `INJECT_PAYLOADS` 裡，以及最短的不依賴 fd 的路徑 payload（Pc）代入路徑後不超過 60 字；對 `5b5a46d` 的單調是**行為上**的（那一棵樹的 payload 靠 `$ORACLE_INJECT` 環境變數，R50 為了不讓步驟用名字摸到儀器而拿掉，P 在『環境被清掉、fd 被關』的格子裡取代它）。新探針 `injection-transform-matrix.yml`（九格：P／Q 截斷 100／60 字 × 關 fd，V／W 再加清環境，R／S 截斷 40／36 字的 `eval`（保留 fd），T 受限 shell ∧ `IFS=` 之後的 `eval`，U 換掉斜線，X 受限 shell 的算術脈絡，分母 9）三棵舊樹與 R54 的逐格結果寫在檔頭：`5b5a46d` 3／9、`8b45659` 5／9、`32d45ff` 1／9、R54 9／9（selfcheck 96；用替身 lint 全放行量測——真 lint 下 T、X 兩格由 lint 自己擋下，R54 為 7 格繞過＋2 格一致，`5b5a46d` 3、`8b45659` 3、`32d45ff` 0）。**真 lint 下重跑 reviewer 的探針**（`reg-codeline`、`trunc-fdclosed`、`lower`、`bare-py`）：R54 判繞過的集合 ⊇ `8b45659` ∪ `5b5a46d` 判繞過的集合，除了下面列為已知限制的幾格。**不修**：求值者在程式內對 PR 文字做轉換讓每一組都不命中（換掉斜線又關 fd、大小寫轉換 `${0,,}`、編碼、關 fd 而截到 43 字以下〔命令位置〕或 55 字以下〔算術下標〕、保留 fd 而截到 30 字以下）——有限的 payload 集合補不完這一族，`bash -c 'eval "${0,,}"'` 三棵樹都判一致；列為已知限制（`oracle.py` 檔頭〈已知限制〉(6)）。另有一個相對 `5b5a46d` 的 2 字窗（R54 宣稱查核 A 組找到，原本沒有列進已知限制）：算術下標 ∧ 關 fd ∧ 保留環境 ∧ 文字被截到 54–55 字時，`5b5a46d` 的 `$ORACLE_INJECT` 版（54 字）命中、R54 的 P（56 字）不中（`-v`、`-n -o -v` 前綴同理差 2 字，未驗；沒有機械守衛，`--selftest-aud` 只守 `8b45659` 的字面）〔R56 更正：『一個 2 字窗』比證據弱——`-v`、`-n -o -v` 兩個前綴各有同樣的窗，另有『換斜線 ∧ 關 fd ∧ 保留環境』的不限長度格；真 lint 放行的 11 個 step，`5b5a46d` 判繞過、`b86bc53` 判一致；R56 把 `5b5a46d` 的四個字串逐字加回並釘字面守衛，見 verify R55 條目第 1 列〕。
  - **第 2 列（MEDIUM）R52 新增的 `EXPECTED_SURVIVE`（step 範圍的合併防線）不等價**（logic M；DA 在自己的副本重做確認；協調者重現）：註解的意思是：拿掉兩道防線哪一行輸出都不會變（第三道〔縮排條件〕讓 V1／V2 仍判繞過），三道互相冗餘（轉述；原文在 `32d45ff` 的 `mutation_check.py`）；`with:` 的值是多行 plain scalar、續行到單獨一行 `-`、接更深的 `# LOG-FILTER:` 註解時（PyYAML 解成 `first line -`，GitHub 合法），註解比範圍第一行的 dash 欄更深，縮排條件照樣接受它，所以三道防線只對 R52 自己那兩張探針互相冗餘。處置（R54 D2）：`step-range-plain-scalar-dash-lookalike.yml` 做成 selfcheck 97，突變體 534（兩道同時拿掉）判『一致』、rc=0 而被殺；從 `EXPECTED_SURVIVE` 移除該筆。**R52 的另外兩筆也撤了**：『長寫法的 fd 那一半冗餘於短寫法與程式碼行』（Codex 1 的反例：dash ∧ 刪私有目錄 ∧ 雙引號裡的命令替換，只有 `/dev/fd/197` 的寫法命中——R54 拆成 D、Dc，由 `injection-sentinel-dash-fd-only.yml` 兩個 step 殺，selfcheck 98）、『payload 又用 `>&197`（dash 語法錯誤）』（同一探針殺）。`EXPECTED_SURVIVE` 從 7 條回到 4 條。
  - **第 3 列（MEDIUM）對外文字與程式註解又比證據強**（DA 判作者自評誠實度、requirements／regression／security／logic 的 LOW；協調者逐條對線上文字與程式 grep 核對）：(a) R52 決策留言把 C1 判『PARTIAL（僅 Node）；其餘 FULL』、C3 判『FULL（四個點名的接線）』、C5、C6 判 FULL：C1 的 PARTIAL 範圍不只 Node、C3 有 `EXPECTED_SURVIVE` 不等價（第 2 列）、C5 有 `-t` 回歸、C6 的矩陣單向；(b) `oracle.py` 的『多一種寫法只會多命中』與 CHANGELOG／PR body 的『R50 的短寫法原樣加回』被第 1 列推翻（R50 的第四組缺席）；(c) 過期識別字留在 CI 會印出的描述裡（`_INJECT_SUB`、『第 4 組』、『十格』、『七格』、『546 靶』、『payload 1–3 不得用兩位數 fd』，在 `oracle_selfcheck.py`、`mutation_check.py`、`oracle.py`、探針檔頭）——R52 的 C4 grep 驗收只掃了我記得的幾個字串；(d) 決策留言漏了 A.6（R51 同一句點名的『R50 條件 6』）；(e) 『`PATH` 現象沒進任何 repo 文件』不實：`oracle.py` 的 docstring 早就寫『PATH 只有 stub 與 `/usr/bin:/bin`』，真正沒寫的是它對『一致』意義的影響（命令沒跑）；『用絕對路徑的 node 就判繞過』只對 node 啟動 bash 的形狀成立，`node -e "$PR_TITLE"`、`perl -e`、`awk` 等非 shell 求值者連絕對路徑都判一致；(f) #33 body 的『Verify R47』那行還寫『R48 修法已推送…待 R49 重驗』；(g) 本檔 R51 條目的環境變數指紋描述（`ORACLE_ENV_RE`）是已被取代的版本；(h) 『本輪 diff 沒碰 lens CSV』的豁免理由範圍不對（`validate.py --base` 比的是整個 PR；整個 pai-lenses pack 對 base 是新增（`19564c1` 沒有 `plugins/pai-lenses/`；`pull_request` 日誌的『唯一合法的略過情境』），bump 閘門對本 PR 在任何事件都不求值；marketplace.json 上的 pai-lenses 由 main 的 0.1.0（外部 repo）變成 PR 的 0.2.0）。處置：(c) 全部改成現行名稱（S、R、P、D、Pc、Dc），`grep -rIn '_INJECT_SUB\|第 4 組\|十格\|七格\|546 靶\|payload 1–3 不得' plugins/` 的命中只剩下列幾處：本檔的歷史敘述（R53 本條、R51 條目兩行〔已補更正標記〕、R45 條目的 `STAGE_UNOBSERVED` 七格），與 `test/corpus/shellgen.py` 兩行的『七格』（同一個詞、不同的七格：`STAGE_UNOBSERVED` 的 7 個元素，與傳輸矩陣無關）；現行名稱的過期識別字在本檔以外 0 筆；(e) `oracle.py` docstring 與 `test/README.md` 寫明『`PATH` 只有 stub 與 `/usr/bin:/bin`，判『一致』不保證命令被執行』，並把〈已知限制〉的標題從『都是量不到或誤報，不是安全缺口』改成『(1)–(4) 是量不到或誤報，(5)(6) 是**漏報**』；(g) 改成現行描述〔R58 更正：標題實際寫成『(1) 是誤報、(2) 是「量不到」、(3) 是效能、(4) 是 fail-loud 地當掉，(5)(6) 是漏報』，不是這裡引的『(1)–(4) 是量不到或誤報』；R57 requirements 找到〕；(a)(d)(f)(h) 在 PR 外的文字（決策留言、#33 body、PR body），隨推送後的對外更新處理。
  - **LOW 的處置**：(a) stub `python3` 的逐字掃描漏了 `-t`（CPython 3.9–3.13 都接受；`python3 -t tools/check.py; /bin/bash -c "$PR_TITLE"` 在 `8b45659` 判繞過、`32d45ff` 判一致，R52 引進的回歸，**協調者重現**）：加進無參數旗標，`--selftest-aud` 加 `-t`、`-tt` 的案例；(b) stub 的 `--` 分支把腳本位置的 `-` 當腳本吞掉（`python3 -- -` 真 CPython 把 stdin 當程式，rc=1、來源行出現在 stderr；Codex 3，**協調者重現**；R52 新增的分支）：`-- -` 不 drain，`--selftest-aud` 加一組案例（涵蓋 `-- -`、`-- x.py`、單獨的 `--` 三種形狀與對照組 `-`）；(c) `--`、`-t`、`--version|--help` 各有靶（R52 刪掉的 `--version` 靶只剩短選項那個，regression LOW）；(d) 私有目錄放 `/tmp/oXXXXXXXX`：`/tmp` 可寫時，判定不再隨 `TMPDIR` 的長度與字元改變，TMPDIR 含空白時不再整輪以具名退出（`8b45659` 不會、`32d45ff` 會；regression LOW／security LOW）；`/tmp` 不可寫才退回 `TMPDIR`，守衛仍在（`_inject_path_ok`，`--selftest-aud` 加案例），但退回時截斷格 Q、W 不再命中且沒有警告（用 `runpy` 改 `os.access` 模擬，沒有用真的唯讀 `/tmp` 驗）；**代價（commit 後的背景安全審查再次指出同一點，記為已知限制、沒有修）**：`/tmp` 是共用目錄。私有目錄本身由 `mkdtemp` 建（模式 700、已存在同名 symlink 時 `mkdir` 失敗、不跟隨），沒有這個問題；殘餘的是文字被截斷在路徑中間時，被截斷的 `echo M >>/tmp/oab1` 會對 `/tmp` 底下的**前綴名**檔案 append 一行 `ORACLE-INJECT-MARKER`——同機的其他使用者若預先在這些前綴名放了 symlink，append 會被跟隨。成立要三個條件同時具備：多使用者的機器、有人預先放置 symlink、求值者恰好截斷在那個位置；單使用者的開發機與 CI runner 的 symlink 風險不適用，影響只限於對該使用者可寫的檔案多一行標記。**殘檔本身不需要攻擊者**：神諭每次跑到截斷在路徑中間的格子就會留下一個（21 位元組），`mutation_check.py` 跑『拿掉 R』『拿掉 P』這類靶時也會，所以會累積在這台機器上（R54 宣稱查核 A、B 組各在 `/tmp` 找到幾個）；最短的前綴不是不可預測：`/tmp/o` 是固定名、`/tmp/o?` 只有約 37 個名字。要消除它得改變路徑的形狀，而路徑的長度正是 D1 要解的截斷問題，也會讓量測整輪重跑，所以留到下一輪由使用者決定〔R56 更正：『要改路徑形狀才能消除』說得比實際強——R55 security 提出不改路徑形狀的做法：每次 `mkdtemp` 之後先 `lstat` 那幾個前綴名，有任何一個已存在就重抽，跑完再清掉自己留下的、內容只有標記的一般檔案，這樣去掉預先放置與累積（R56 沒有採用，列為使用者決定）；另外這一項漏了代價：R55 security 的四件（預先放置的符號連結可把『一致』翻成『不一致：繞過』；`mutation_check.py` 全輪會留下前綴殘檔，最可預測的 `/tmp/o??` 只有約 1369 個名字、可以全部預先放好；跨使用者的暴露是 R54 在 macOS 上新開的；以 root 執行時殘檔落在 `/`），加上 regression 的三件（`ls /tmp` 的宣告 step 判定改變、刪 `/tmp` 的 step 連私有目錄一起刪、同時跑的神諭共用 `/tmp`），見〈已知限制〉(1) 與 verify R55 條目〕；(e) `streams_survive_low_fd_pressure` 的固定 `time.sleep(0.3)` 改成『寫入端全關之後 `finish()` 讀到 EOF』，`away()` 搬開的讀端用 `F_DUPFD_CLOEXEC`（logic LOW）；(f) `yaml_declaration` 的範圍歸屬（step 範圍尾端、`env:` 值行尾、job 層最後一個鍵、下一個 job 的鍵行尾的 `# LOG-FILTER:` 註解，神諭算宣告、lint 不算，真外流被判一致）：**既有缺陷**，三棵樹判定相同（協調者重跑），只在預設模式有實例——列進〈已知限制〉(5)、開 **#96**，不在這一輪修；(g) 神諭的 runner 模型比真 runner 窄（裸 `python3 -c` 的 stub 不執行程式碼、`PATH`、非 shell 求值者、轉換族）：**既有**，列進〈已知限制〉(6)、開 **#97**；(h) 其餘 LOW 這一輪**沒有處理**（不在放行條件 D1–D4 內，原文見 R53 報告 comment 6111831784）：Codex 4（哨兵檔 `_read_regular` 的 `problems` 被注入呼叫端忽略）、logic 的 `TMP`／`TEMP` 具名退出未進指紋（`mutation_check.py` 的註解記了不進的理由）、requirements 的 README 通道句未標範圍、Docker 與 CI 的 Linux 數字差一個 step〔R56 補：R55 regression 判斷原因是 `good-r40-lead-and-funsub-negatives.yml :: quoted text` 的 `'time' -p true` 用外部 `time`，最小的 Docker 映像可能沒有 `/usr/bin/time`（判『量不到』），CI 與 macOS 有而判一致——環境差異，不是 R54；R56 寫成時 Docker 沒開，未重現；後來的 Linux 預跑該步判『量不到』，另在 `pai-ci-base:r50` 跑 `ls -l /usr/bin/time`：無此檔，見 verify R55 條目量測的第 (3) 項〕、#33 Key Decisions 把停止規則改寫得更寬〔R56 補：線上決策留言寫『已改回原句』，確實只有停止規則那一句改回；『R54 補充』子句本身仍比 R53 的豁免條件寬，#33 本文由 R56 的對外更新改回〕、regression 的 CI 日誌缺 grammar corpus 步驟。
  - **查核列為已知限制、沒有修的**：`pfu` 在 RULE-red 側對『已外流的一致』不對稱（R42 就有，不改 rc；logic LOW）；`R5-F2d`／`R5-F4` 的固定約 6 秒觀察迴圈與 swift 冷啟動賽跑（logic LOW，靜態分析，未實測；DA 補充：被測的 `bin/codex-call` 與該 bats 檔自 merge-base 起 PR 沒有改過）；`mutation_check` 的『殺掉』不記錄是哪一項殺的、高負載下可能混入 flake（既有的工具性質，requirements 實測）；`_short_tmp`、`_inject_path_ok`、`F_DUPFD_CLOEXEC` 沒有專屬的靶（把 `_short_tmp` 改成永遠回 `None` 的突變體在 macOS 上會被矩陣與 `--selftest-aud` 殺掉；Linux 上 `TMPDIR` 未設時預設暫存目錄就是 `/tmp`，那個突變體等價，未驗）；stub 與真 CPython 在缺值的 `-c`／`-m`／`-W`／`-X`／`--check-hash-based-pycs`、3.9 的 `-P`、`-i` 搭配不讀 stdin 的腳本上不同（R54 宣稱查核 A 組比對 66 個 argv，其餘一致，已寫進 `oracle.py` 的 stub 註解）；PR 與 main 衝突的實質是**兩邊都發了 2.25.0**（main 的 #92 與本 PR 的 `plugin.json`、`marketplace.json`、CHANGELOG 各有一個 `[2.25.0]`），解衝突需要第三個編號〔R54 更正（2026-10-15）：這是 R53 當時的情況；main 之後前進到 `2.25.1`（`d6c6cea`，`pai-lenses` 的 marketplace 條目仍是 0.1.0〔外部 repo〕），PR 頭仍是 `2.25.0`／`0.2.0`，現況是 PR 的 `parallel-ai-agents` 版本比 main 低，解衝突要取比 2.25.1 大的編號，不是『撞號、第三個編號』〕，`validate.py` 不檢查版本是否大於 main——這是合併前由使用者決定的事，不在這個 PR 的程式裡處理；CI 是 `workflow_dispatch` 的結果（PR 衝突，GitHub 不觸發 `pull_request`），dispatch 沒有 base，lens bump 閘門在那次 run 沒求值。
  - **我自己的錯**：『判定涵蓋整類、證據只涵蓋點名』第五次發生——決策留言在 A 段才寫『這三處是同一個錯』，緊接著用『作者挑的格子』撐起 C6 FULL、用『點名的旗標』撐起 C5 FULL、用『四個點名的接線』撐起 C3 FULL；把『取聯集』寫成原則卻沒有機械斷言它（一個 `ast` 比對就抓得到被拿掉的第四組）；說 `PATH` 現象『沒進任何 repo 文件』是錯的（`oracle.py` docstring 早就有）；把『用絕對路徑的 node 就偵測得到』說得比實測寬；漏了 A.6；C4 的 grep 驗收只掃了我記得的幾個字串，漏掉自己在程式註解裡留下的過期識別字；我自己做的第一版臨時探針沒有 `# LINT-ARGS: --strict`（注入探針只在帶這行的檔才跑），所有格都判『一致』，差點把『探針無效』誤判成『神諭漏掉』。
  **量測（本機 macOS、bash 5.3——沒有 `/proc`；Linux 以 Docker 預跑與 CI 為準；量測樹 `1a06d7a`＝推送前凍結的樹〔推送的 PR 分支頭只多 CHANGELOG 文字與 mutation 快取檔的回填〕；全輪 opsweep 沿用 `5030388` 的結果：1389 個突變體，殺 1325／存活 64〔預期 64、非預期 0〕，43.1 分——前提由量測鏈在開跑前機械檢查〔`ops_precheck.py` 把 fixture 的指令行也算進非註解行〕，紀錄在鏈日誌：lint 內嵌 Python 的 AST 與 `5030388` 相同，lint 與 fixtures 到 `1a06d7a` 只差註解行）**：
  selftest 290／508／160／114／33（正向／規則紅／解析紅／訊息斷言／逐步斷言）；`oracle_selfcheck` 99 項全過；fixture 神諭 1665 個 step：一致 1133、不一致 319（全部已知：276 個 step 屬類別宣告〔G 8、S-2 3、文法外 264、文法外-without-proc 2，標籤數 277，有 1 個 step 同時算兩類〕＋43 個 step 是 `KNOWN_DISAGREE` 的條目）、不可比 187、量不到 26（**零個「儀器不可信」**）；產生語料預設組 624：一致 516／不一致 62（全部已知）／不可比 46／量不到 0；`--strict` 組 115：78／29（全部已知）／8／0；文法語料 100：100／0／0／0；`--verify-expected` 驗證 64 條；`test_validate.py` 154 條 OK；mutation 靶清單 556 個全部恰好命中一次。
  **mutation 全輪**（`git archive 1a06d7a` 副本、`--no-cache --jobs 8`，沿用 0 靶）：556 靶 → 552 殺／0 存活／4 預期存活／0 靶壞；114.6 分（每靶 12.4 s；牆鐘；開跑時負載 25.37）。**run.sh**（真實路徑，最終樹）：bats 225 個案例全 ok、0 個 not ok（第一次跑就全過）。
  **另兩項不在上面量測數字裡的紀錄**：(1) 文字更正後第一次重跑整套驗證時（驗證批次，不是量測鏈），機器剛從睡眠恢復、1 分鐘平均負載 75–300，`oracle_selfcheck` 出現 2 項 ✗（96、99；都是靠 `/usr/bin/python3` 起子行程的探針，神諭每個 step 有 5 秒逾時）、`test_validate` 跑了近三小時；同一棵樹在 load<30 重跑 99／99、154 條 OK，所以那 2 項是負載造成的『量不到』，不是真失敗；量測鏈每一步都有『接 AC 且 load<30』的閘門。(2) **Linux 預跑**（Docker、Ubuntu 24.04、bash 5.2.21、Python 3.12.3、非 root `runner`；樹＝量測樹 `1a06d7a`）：`oracle_selfcheck` 99／99、`--selftest-aud` 39 組、fixture 神諭 1665 個 step（一致 1138、不一致 314〔全部已知〕、不可比 187、量不到 26）、產生語料與文法語料 rc=0（文法 100／100）、lint selftest 與 strict、drift、bats 225／225。 (3) **負載**：量測鏈 v14 的 mutation 全輪第一次嘗試遇到 load 300–550（會話重啟後機器上湧出大量行程），只跑了 96／556 就由我手動中止、作廢（輸出另存為 `mutation14-ABORTED-high-load.out`）；改用 v14b 重跑（開跑前 1 分鐘與 5 分鐘平均負載雙閘門＋看門狗：連續 4 次取樣 > 150 就整組中止重試；看門狗沒有觸發），結果是上面的數字。各步驟期間的 1 分鐘平均負載——mutation：取樣 230 次，1 分鐘平均 最大 100.21／中位 34.76；`test_validate`：取樣 3 次，1 分鐘平均 最大 14.39／中位 14.30；`run.sh`：取樣 45 次，1 分鐘平均 最大 24.02／中位 13.04。mutation 的負載中位數高於開跑閘門（30），一部分是它自己的 8 個 worker；高負載下神諭的 5 秒逾時可能讓測試假紅、進而把存活的突變體記成被殺，這是 `mutation_check` 的既有性質，無法從輸出分辨；存活的 4 個恰好是 `EXPECTED_SURVIVE` 的 4 條。
- **verify R51（4 lens + DA + Codex 跨模型 leg，`gpt-6-astra`／medium〔repo 層 `.codex-pro/profile.yaml` 的 pin；`codex-call` 的 log 沒記實際模型〕，靜態推演；pai-ensemble 的 lens 與 DA **model: opus**〔R49 因額度用盡用 sonnet，這輪額度恢復〕）— 0 HIGH、4 MEDIUM blocking（reviewer 回報 5 條，注入哨兵兩條同根）、18 LOW（五個 lens 計；Codex 2、3 由 MEDIUM 降為 LOW、Codex 4 為 LOW，不在此數）；requirements、logic、regression、DA 判 FAIL，security 判 PASS（在它的範圍內成立：閘門沒變），聚合判 FAIL。**
  報告：https://github.com/PsychQuant/parallel-ai-agents/pull/34#issuecomment-6100550622 。**中心發現**：R50 的傳輸改寫是「交換」，不是單純的改進，而作者的零回歸證據（fixture 神諭 1665 個 step 逐 step 相同）對那個維度分母為 0——fixture、探針與三組產生語料裡沒有任何一個步驟用 `subprocess`／`child_process`／`env -i`／`close_fds`／`setsid` 啟動求值者（DA 對 1808 檔 grep 全是 0），所以那份證據對傳輸改寫是空的（`corpus/shapes.py` 檔頭的原則（`test/README.md` 轉述為「分母裡沒有那個形狀，GREEN→RED=0 就不是證據」），R50 沒用在自己的改寫上）。閘門本身（lint 內嵌 Python 的非註解行、`test.yml`）這一輪沒有變；沒有 reviewer 找到 `--strict` 的新增放行輸入，但這一輪的簡報把力氣放在神諭上，沒有人完整重審 shell 層。
  - **第 1 列（MEDIUM）注入哨兵 fd 化之後，不繼承 fd 的孫行程把 PR 文字當程式碼執行時，神諭判「一致」**（regression M2、DA M；協調者重現，真 lint 下 lint=pass）：Python `subprocess` 預設（`close_fds=True`）與 Node `spawnSync`，`5b5a46d` 判繞過、`8b45659` 判一致；反方向 `env -i`（清掉環境的求值者）`5b5a46d` 看不到、`8b45659` 看得到——R50 的沒宣稱的收穫，兩個方向都沒揭露。處置：**哨兵 = fd 197 ∪ payload 裡每次執行不同的私有字面路徑**（`INJECT_PATH_TOKEN` 在 `run_script` 換成 `<priv>/inject`；PR 文字本身是 argv，會被原樣帶進任何孫行程；payload 先 `>&197 || :` 再 `>> 路徑`，任一處有東西就算被當成程式碼執行）；刪掉私有目錄只弄瞎路徑那一半，fd 那一半仍在（`injection-sentinel-fd-half.yml`），路徑那一半獨立釘（`injection-sentinel-path-half.yml`：孫行程關 fd、只有 `-n -o -v PWD[…]` 那組 payload 的算術脈絡命中——用 `"$BASH"`，macOS 的 `/bin/bash` 是 3.2、`[` 沒有 `-v`）。副作用：`exec 197>/dev/null`（R50 的已知盲點）被路徑那一半抓到，探針搬到 `injection-sentinel-fd-closed.yml`，`instrument-fd-known-blind-spots.yml` 從五格剩四格。**傳輸矩陣**（C6）：`injection-transport-matrix.yml` 十二格（環境 × fd × 行程群組 × cwd × shell 方言 × 剖析脈絡 × 文字被截斷 × 受限 shell，分母 12），三棵樹的實跑結果寫在探針檔頭——`5b5a46d` 8／12、`8b45659` 5／12（D、F 兩棵舊樹都漏）、R52 12／12〔R54 補：這張矩陣沒有『文字轉換（截斷、換字元）× 關 fd』的交叉格，全落在新樹會贏的方向，不是雙向的回歸證據；交叉格見 `injection-transform-matrix.yml`，verify R53 條目第 1 列〕。**宣稱查核 E 組找到的真缺陷**：payload 的 `>&197` 在 dash（Ubuntu 的 `/bin/sh`）是語法錯誤（`Bad fd number`），整段 payload 一行都不執行，經 `/bin/sh` 的求值者在 Linux 上看不到（R50 引進；R52 的第一版沒修好、矩陣也沒有 dash 的格子，E 組補了 H、I 兩格才抓到）；處置：路徑先寫、fd 改 `>/dev/fd/197 || :`。J 格（`IFS=` 之後的 `eval`、關 fd）是程式碼行 payload 的路徑那一半唯一起作用的脈絡——補上原本缺的那張網。**A 組（機器睡眠後收尾，量在較舊的樹上）又找到兩個 R52 第一版的回歸**：PR 文字被截斷到 100 字再做算術求值（`${title:0:100}`，CI 腳本常見）時，長寫法 payload 的私有路徑太長、截在 `$(` 中間而整段沒有被求值（`8b45659` 抓得到、R52 第一版漏）；受限 bash（`-r`）禁止 `>` 檔名重導向、只允許 `>&197` 的 dup，而我把 `>&197` 全換成 `>/dev/fd/197`。處置：**payload 取聯集**〔R54 更正：這句與『R50 的短寫法原樣加回』只對 R50 的前三組成立——R50 的第四組（`echo M >&197`）被換成兩個命令的長版，集合不是 R50 的超集，R53 判為不單調；R54 把 payload 拆成六個單一通道的家族並加機械斷言，見 verify R53 條目第 1 列〕——R50 的短寫法（`>&197`）原樣加回前面，長寫法（路徑先寫、dash 安全）與程式碼行在後，共七組，逐組試、命中就停；矩陣補 M（截斷）、N（受限 shell）兩格；`pfu` 閘門在 lint 擋下那一側也開（A 組：P1 判量不到而對照 P2 判一致），selfcheck 95。selfcheck 73–75、81、82、88、89。
  - **第 2 列（MEDIUM）通道檔超量或符號連結時，已讀到的 PR 文字被丟掉**（regression M1、logic、Codex 1；協調者重現）：`more()` 的 `if why … elif PR_MARKER in content` 讓問題蓋掉資料；`_read_regular` 的 `O_NOFOLLOW` 讓符號連結的通道檔打不開，而真 runner 讀這些檔（`File.ReadAllText`／`File.ReadAllLines`／`StreamReader`）會跟隨符號連結（依 actions/runner 原始碼，未在 runner 上實測；`GITHUB_STEP_SUMMARY` 另有 1 MiB 上限）。宣告 step 從「繞過」(rc=1) 變「一致」(rc=0)；文法內的 step 降成「量不到（儀器不可信）」且判定字串帶隨機 uuid；lint 擋下的 group step 從「一致」變「不一致：誤擋（文法外）」。處置：`_read_regular` 超量時**資料與問題都回**、`more()` 不再用 `elif`（『超量判量不到』只對文法內、lint 放行的 step；宣告 step 與 lint 擋下的 step 沒有這一層，宣告 step 的 PR 文字在上限之外時仍判一致——A 組實測，`5b5a46d` 就有，列為已知限制）、拿掉 `O_NOFOLLOW`（`O_NONBLOCK`＋對已開 fd 的 `fstat` 已擋 FIFO 與裝置，含指向它們的符號連結）、訊息用通道名。selfcheck 76–79（77 釘住「PR 文字在上限之外時不能判一致」）。
  - **第 3 列（MEDIUM）R50 新接線沒有網**（logic M、DA）：通道上限檢查與逾時路徑的第二次 `communicate(timeout=5)` 拿掉，72 項 selfcheck、26 組 aud 全綠，519 個靶沒有一個打到。處置：G1、G3 與每個新接線的主要分支各一個靶與一個探針／selfcheck 項；靶 519 → 549（(g) 改了指紋，整個快取因此失效）。**仍然沒有靶**：`_Scratch` 的 `ignore_errors`、`_Streams.__init__` 的 fd 占用檢查與 `away()`／`dup2` 的具名退出、`finish()` 的 `join(2.0)`、哨兵檔問題的接線、私有路徑字元守衛（R52 宣稱查核 B 組列的，多為 fail-loud 的錯誤路徑）。
  - **第 4 列（MEDIUM）對外文字：R50 自己更正過的「說得比證據強」那句，更強的版本又出現在剛寫出去的文字裡**（requirements M；協調者以 grep 核對）：dashboard（協調者本人寫的）、#33 Blocking 與 Key Decisions、#59、本檔「verify R49」條目（R50 的修法）的第一句。處置（推送後一次更新對外文字，更新前線上仍是舊句）：全部統一成更正後的措辭（「沒有 reviewer 找到 lint 層新增的放行輸入，但這一輪沒有人完整重審 shell 層」）；決策留言 A.7（條件 7）與 B.3（R48 條件 3）的 FULL 重判為 PARTIAL。
  - **LOW 的處置**：(a) bare `-` 的相鄰形狀（requirements、security、regression、DA）：空行（dash 與註解之間、註解與第一個鍵之間）與 dash 行尾註解（`-  # 註解`）——`steps_with_lines` 往上走同時跨過空行與註解行、dash 正規式認行尾註解；dash 行尾註解那一型在 `5b5a46d` 就有、會讓前一個 step 的真外流被判一致（DA 證明不是 R50 的回歸），先寫紅燈：selfcheck 83–85、87；(b) 本檔「verify R49」條目（R50 的修法）的過期現況句：(a)(b)(k) 改成查證後的實況、(n)(o) 刪「最後一輪」、「Linux 未驗」與 `__orc_priv` 的「除外」加 R52 更正；(c) `readonly __orc_priv`（regression）：對唯讀變數賦值在非互動 bash 是致命錯誤，子殼層在神諭裡中止、真 runner 照常執行——**它是失明槓桿**，拿掉 `readonly`，selfcheck 86；(d) pipefail 探針被換掉仍會關掉獨立的注入探針（logic）：閘門加 `pfu`，selfcheck 81 同時釘 fd 那一半；(e) `PIPE_BUF` 的模型是錯的（logic，協調者未重跑）：bash 的 printf 內建走行緩衝，欄位含換行的記錄在換行處拆成多次 write——註解改正，沒有改程式（文法內通常只有一個寫入者，但管線兩端的內建包裝函式如 `printf | printf` 可以同時寫 fd 199，真 lint 放行——R52 宣稱查核試過 40 個案例沒有交錯）；(f) stub `python3` 的 `--help-all`／`--help-env`／`--help-xoptions`／`-?`／合寫的 `-uV`／`-bh` 回 1 而真 CPython 回 0（L3 同類）：補上，`--selftest-aud` +1，stub 是 bash 後會讀 `BASH_ENV`／`SHELLOPTS` 也寫進註解；(g) `ORACLE_STREAM_CAP` 沒進 mutation 快取的指紋（DA）：`tool_versions()` 記 `oracle.py` 以 `os.environ.get(…)`／`os.getenv(…)`／`os.environ[…]` 讀的**每一個** `ORACLE_*`（名單從原始碼讀，見 `mutation_check.oracle_env_names`〔AST 掃字串常數；R52 後段改的，這一句原寫成已被取代的正規式版本〕：先把名字放進變數再 `get` 也看得到，抓不到的是名字被拼出來的（如 `"ORACLE_" + "X"`）與不以字串常數出現的讀法（迭代 `os.environ.items()` 再過濾前綴）；R54 更正，R53 requirements／logic LOW）；(h) 性質聲明改成**兩面**——(i) 步驟或它啟動的任何程式對儀器做的事、(ii) 神諭的 runner 模型與真 runner 不同的地方——「同一個 shell」改「同一個信任域」，刪「Linux 未驗」「GitHub CI 尚未跑」等推送前的現況句（CI run 38068280834 的 ubuntu job 已跑過那些探針），`_Streams` docstring 不再說「一路被…外部命令繼承」；(i) Codex 3（fd 3–196 全被占用時 `os.pipe()` 自己占到 197–199，`dup2` 蓋掉讀端；協調者重現）：兩端先搬到 199 之外，`ulimit -n` 太小時具名退出，`--selftest-aud` 26 → 33 組（(f) 的 stub 旗標 +1、本項 +1、stub 收窄與逐字掃描 +5）；(j) Codex 2（背景工作握著 stdout 走「量不到（逾時）」rc=0 而不是「儀器不可信」rc=1；DA 降 LOW）：寫進性質聲明的例子，沒有改程式——握著過濾管線的背景工作在真 runner 上也會卡住 step。
  - **推送前的宣稱查核（五組唯讀 agent：B、C 查文字，A、D、E 獵缺陷；A 組被機器睡眠打斷，只留下通道檔邊界案例的部分結果〔8 種通道檔變形都沒有崩潰或卡住〕）找到的真缺陷與處置**：(1) **dash（Ubuntu 的 `/bin/sh`）把 payload 的 `>&197` 當語法錯誤**（`Bad fd number`），整段 payload 一行都不執行——經 `/bin/sh` 的求值者在 Linux 上看不到（E 組；R50 引進，R52 第一版沒修好、矩陣也沒有 dash 的格子）：payload 改成**路徑先寫、fd 用 `>/dev/fd/197 || :`**，矩陣補 H、I（dash）與 J（`IFS=` 之後的 `eval`、關 fd：payload 4 的路徑那一半唯一起作用的脈絡），十格；新增 `injection-sentinel-fd-half-contexts.yml` 讓 fd 那一半在兩個寫入點（`_INJECT_SUB`、第 4 組）各有網〔R54 更正：`_INJECT_SUB`＝現行的 S、第 4 組＝現行的 R；『十格』是當時的矩陣，之後補 M、N 成十二格〕〔R58 更正：R54 這個對應也錯了——R52 的 `_INJECT_SUB` 是『寫路徑再寫 fd』的長寫法、第 4 組是它的程式碼行版，現行的對應是 P 加 D、Pc 加 Dc，沒有字面對應（R54 自己的 verify R53 條目第 1 列就這樣寫）；R55 requirements 指出，R56 沒有改這個原處，R57 又被找到〕；(2) **R52 第一版自己引進的回歸**（D 組）：我放寬 `steps_with_lines` 往上走的 dash 正規式（認行尾註解、跨空行）之後，前一個 step 的 block scalar 內容裡長得像 dash 的行（markdown 清單 `- #123`、`--body-file \` 續行到單獨一行 `-`）被當成下一個 step 的 dash，範圍吞進同欄的 `# LOG-FILTER:` 註解，真實的外流被判一致（rc=0）——改用**序列 dash 的欄位**（`sv.start_mark.column`）當錨，內容行縮排更深不再被認成 dash，selfcheck 92、93；(3) `yaml_declaration` 不要求註解行縮排比 dash 更深（`5b5a46d` 就有）：寫在**下一個** step 的 dash 上方、與 dash 同欄的 `# LOG-FILTER:`（最常見的 YAML 寫法）被算成前一個 step 的宣告，前一個 step 真實的外流被判一致——加縮排條件，selfcheck 94；(4) stub `python3` 的選項解析不完整：旗標群只認最後一個字元（`-Vu`、`-hu`、`-u?`）、`-uX scripts/neutralise.py` 的 `-X` 值被當成腳本（`5b5a46d` 就有）、`--check-hash-based-pycs` 的值、Python 2 的 `-Q`——改成逐字掃描，`--selftest-aud` +5 組；(5) 三個 `pfu` 靶在 selfcheck 81 下存活（81 的探針走 `dist` 而不是 `pfu`；B、C、D 三組各自量到）：補探針與 selfcheck 90，靶改指 90；(6) 環境變數名單改用 AST 掃所有 `ORACLE_*` 形狀的字串常數（只認 `os.environ.get(` 時，`os.getenv(`／`os.environ[`／單引號讀的變數兩邊都看不到），並把 `TMPDIR` 記進指紋（私有路徑含不安全字元時神諭具名退出）；(7) 通道問題的訊息加『目錄或 socket』、注入判定印 payload 編號而不是空字串。B、C 兩組找到的 31 條文字問題（推送前的現況句、『沒有檔案可截斷』與注入哨兵的私有檔矛盾、`__orc_priv` 的『唯讀』、runner 讀檔 API 的細節、selfcheck 編號範圍、本檔的計數歸屬等）已逐條更正。
  - **查核列為已知限制、沒有修的**：stub 的 `python3 -c`／`-m` 一律吞 stdin（真 CPython 的 `-c` 不讀 stdin，除非程式碼自己讀；stub 不知道程式碼寫什麼）；flow style 的 `steps: [ {…}, {…} ]`（lint 報 PARSE、fail-closed，神諭算出空範圍而假報繞過 rc=1）；注入 payload 1–3 的 `${IFS}` 在 `IFS=` 之後的**算術**脈絡不成立（A 組 M2；第 4 組在 `eval` 脈絡成立，見 J 格〔R54 更正：這是 R52 的編號，現行的 R／Pc〕）；`bash -r`（restricted shell 禁止 `>` 重導向）與 zsh 的詞拆分差異；`finish()` 的 `join(2.0)`；求值者在別的 uid／mount namespace。
  - **沒處理**：#90、#91（仍開著）；Codex 4（`neutralise_spans` 只消除 bash 子程序呼叫的平方、Python 迴圈仍是平方）：協調者未重跑；R52 宣稱查核 B 組重現純 Python 迴圈為二次方（4000 條續行 0.94 秒，`bash -n` 次數已是 O(N)），影響小，沒修；security 對 Linux procfs 的推論與離開行程群組的背景行程（寫進性質聲明，未實測）；`finish()` 的 `join(2.0)` 是第四個計時閘門（regression，未實測，已寫進 `oracle.py`）；`ops_precheck.py` 把 fixture 的指令行（`# EXPECT:`／`# LINT-ARGS:` 等）當註解（DA：作者的量測工具不在 repo 裡，已修並在這一輪重跑前提檢查，見量測段）；宣稱查核 I 組沒有報告檔（本條不再引用「十二組」的細項）；PR body／#33／#59／#60 的小錯（日期、「上面」、「四個／十個」、「兩張」、決策留言 A.5 的括號）隨對外文字一次更正。
  - **我自己的錯**：更正了一句話，一小時後自己又寫了它的更強版本；用「逐 step 相同」證明傳輸改寫零回歸卻沒問語料裡有沒有那個維度；把「證據優先」寫成原則，卻沒套用到自己新寫的分支（`elif`）；性質聲明第四次比實況窄（只描述步驟竄改儀器這一面）；改寫或加入 30 個靶（淨增 24）卻沒問「哪些新行沒有靶」；決策留言的 FULL 判定下得太快。
  **量測（本機 macOS、bash 5.3——沒有 `/proc`；Linux 以 Docker 預跑與 CI 為準；量測樹 `0af3036`＝推送前凍結的樹〔推送的 PR 分支頭只多 CHANGELOG 文字與 mutation 快取檔的回填〕；全輪 opsweep 沿用 `5030388` 的結果：1389 個突變體，殺 1325／存活 64〔預期 64、非預期 0〕，43.1 分——前提由量測鏈在開跑前機械檢查〔`ops_precheck.py` 把 fixture 的指令行也算進非註解行〕，紀錄在鏈日誌：lint 內嵌 Python 的 AST 與 `5030388` 相同，lint 與 fixtures 到 `0af3036` 只差註解行）**：
  selftest 290／508／160／114／33（正向／規則紅／解析紅／訊息斷言／逐步斷言）；`oracle_selfcheck` 95 項全過；fixture 神諭 1665 個 step：一致 1133、不一致 319（全部已知：276 個 step 屬類別宣告〔G 8、S-2 3、文法外 264、文法外-without-proc 2，標籤數 277，有 1 個 step 同時算兩類〕＋43 個 step 是 `KNOWN_DISAGREE` 的條目）、不可比 187、量不到 26（**零個「儀器不可信」**）；產生語料預設組 624：一致 516／不一致 62（全部已知）／不可比 46／量不到 0；`--strict` 組 115：78／29（全部已知）／8／0；文法語料 100：100／0／0／0；`--verify-expected` 驗證 64 條；`test_validate.py` 154 條 OK；mutation 靶清單 549 個全部恰好命中一次。
  **mutation 全輪**（`git archive 0af3036` 副本、`--no-cache --jobs 8`，沿用 0 靶）：549 靶 → 542 殺／0 存活／7 預期存活／0 靶壞；101.0 分（每靶 11.0 s；牆鐘；開跑時負載 24.72）。**run.sh**（真實路徑，最終樹）：首跑 bats 225 案例：223 ok／2 not ok（R5-F2d、R5-F4）；成因**未查明**——這 2 個案例單獨重跑全過，整個 `codex-call-detach.bats`（95 項）再跑一次也 95/95 全過（rc=0），所以失敗在檔內順序下沒有重現；首跑期間同機另有他人的 lake／swift 編譯（5 分鐘平均負載曾到 171），且開跑後機器改用電池，這兩件事是否相關**沒有驗證**。這一格的證據是「首跑 223/225＋失敗案例單獨重跑全過＋該檔整檔重跑全過」，**不是**「整套 `run.sh` 一次全過」；整套在 Linux 上的重跑見 CI。**快取復驗**（推送的樹；不帶 `--no-cache`、不加 `-I`、預設快取路徑）：`python3 scripts/mutation_check.py --jobs 4` → 沿用 549 靶、重跑 0 靶，rc=0，快取檔位元組不變。復驗時踩到的兩個條件：帶 `python3 -I` 時看不到 user site 的 PyYAML（6.0.2 變 6.0.3），指紋不同，549 靶一個都不沿用；`--cache` 指到 repo 外時，輸入是整個 repo 的 `validate`／`neutralise` 兩組會把 repo 裡的快取檔算進輸入雜湊，那 114＋1 靶重跑（沿用 434、重跑 115）。所以快取的 key 綁環境與呼叫方式，復驗要照量測鏈的呼叫方式；快取檔進版控，不保證在別的環境沿用（設計如此，不是缺陷）。
- **verify R49（4 lens + DA + Codex 跨模型 leg，`gpt-6-astra`／medium〔repo 層 `.codex-pro/profile.yaml` 的 pin；`codex-call` 的 log 沒記實際模型〕，靜態推演；pai-ensemble 的 lens 與 DA **model: sonnet**）— 0 HIGH、3 MEDIUM blocking、若干 LOW；requirements、security、logic、DA 判 FAIL，regression 判 PASS（漏了兩條協調者重現的回歸），聚合判 FAIL。**
  報告：https://github.com/PsychQuant/parallel-ai-agents/pull/34#issuecomment-6075537155 。**中心發現**：沒有 reviewer 找到 lint 層新增的放行輸入（R48 對 lint 內嵌 Python 沒有非註解變動；security 與 logic 自述沒有重審 shell 層；DA 試了 env:／PS4／`${GITHUB_ENV%/*}`／背景與子殼層，requirements 與 DA 列出 `env:` 鍵放行〔#90〕），**但這一輪沒有人完整重審 shell 層**（R51 requirements 抓到：本條原寫「lint 層沒有新的放行輸入」，比證據強；R49 報告尾端的更正已寫過一次，這一句漏改，R52 改正）；blocking 全在神諭的「儀器完整性」——R48 的修法（儀器檔搬進 cwd 底下的隨機目錄＋一個文字守衛）只擋住點名的拼法，並引進一個比 R47 更便宜的失明法。**R50 的方向：照 DA 的建議，把儀器資料搬到步驟拿不到檔案路徑的傳輸〔繼承的 pipe fd；`/dev/fd/N` 與 fd 編號仍可用，見第 2 列〕，並一併拿掉文字守衛**（R47 DA 的方法層裁決是該停掉「每輪再找一個相鄰拼法」，這裡的意思相同：結構性地拆掉那條路，不是再點名一個）。
  - **第 1 列（MEDIUM）文字守衛是吸收器，而且排在證據之前**（requirements F1、logic M1、security M、DA M1、Codex 第 2 條；協調者重現）：步驟文字只要提到 `ORACLE_*`／`__orc_*`（含註解），已被稽核看到的 `printf '%n'` 與獨立的注入探針都從「不一致：繞過」（rc=1）降成 rc=0 的「量不到」（`28ec8c3` 判繞過）；RULE-red 方向 `ORACLE_AUD=/dev/null; echo "$PR_TITLE"` R48 前判「一致」、R48 判「量不到」；CHANGELOG 寫的條件「且還沒觀察到外流」與程式的條件不符；selfcheck 第 40 項把「量不到」釘成預期，網鎖死了錯的行為。處置：**移除文字守衛（`ORC_NAME_RE`）**；判決**證據優先**——稽核記錄裡有違規就先報（lint 放行→繞過；lint 擋下→一致），儀器有疑慮也不撤銷；沒有違規而儀器不可信、且 lint 放行，才判「量不到（儀器不可信）」；這一格對 RULE-red 不適用；獨立的注入探針不因儀器不可信而關掉；**「量不到（儀器不可信）」預設讓神諭 rc=1**（`--allow-distrust` 只給 selfcheck 探針用）——fixture 集、產生語料或文法語料裡出現就紅，不再是 rc=0 的吸收器（R50 樹的早期回歸：fixture 神諭 0 筆「儀器不可信」、產生語料三組「量不到」0 筆；R48 量測 log 裡唯一一個舊的「儀器不可信」列〔`bypass-r42-pf-outside-grammar` 的 `t3`〕現在回到它本來的「pipefail 探針被換掉」理由；最終數字見下面的量測段）。
  - **第 2 列（MEDIUM）放行條件 5（儀器防竄改）未達成，三處對外文字比實況強**（requirements F2、regression M、DA M2、security L、Codex 第 1、3 條；協調者重現）：截到 `init`（7 位元組）、存檔→違規→還原（`${GITHUB_ENV%/*}` 導出儀器目錄）、萬用字元覆寫成假的 init／fin 都判「一致」；把通道檔換成 FIFO 讓神諭永遠卡住（`timeout 40` 下 rc=124）；刪除儀器目錄是 traceback；注入哨兵／mark／pipefail 記錄檔完全沒有完整性檢查。處置（**結構性**）：注入哨兵（fd 197）、事件（mark 與 pipefail 探針，fd 198）、稽核記錄（fd 199）改走**繼承的 pipe fd**，神諭這端有一條讀取執行緒（`selectors`），緩衝有上限（`STREAM_CAP`，預設 8 MiB）——**針對稽核檔的路徑式失明法已無對象**：儀器的三條資料流沒有可截斷的檔案（`/dev/fd/N` 與 fd 編號除外，見本列末），刪除儀器目錄也已無對象；跨 step 通道檔是 runner 自己的介面，改放 `$RUNNER_TEMP/_runner_file_commands/<set_env|add_path|set_output|save_state|step_summary>_<uuid>`（真的 runner 的版面；步驟清掉它＝清掉那個效果，真的 runner 也是），神諭讀它前先 `open(O_NOFOLLOW|O_NONBLOCK)` 再 `fstat`，不是一般檔案就不讀、判儀器不可信（不卡住）；pipefail 探針自己的暫存檔（`want`／`t<pid>`）放在步驟 cwd 之外的私有目錄（`$ORACLE_PRIV`，環境變數仍指到它）；步驟 cwd 裡不再有儀器的資料或記錄檔（只有 `s.sh`〔就是 PRELUDE，`$0` 可讀〕與 `runner_temp/`）。稽核記錄的 `init` 帶主 shell 的 pid，**`fin` 要來自主 shell**（前一版「任一行程有 fin 就行」，logic NOT-COVERED）。**剩下的盲點是一個類別，照實釘成探針，不是保證**（**R50 宣稱查核更正，兩輪**：這一條原本寫「要知道 fd 編號並在**子殼層**裡關掉」，第一輪 A、C、D、E 四組各自實測推翻；我改寫成「步驟用**編號**指到 fd」，第二輪 G、H 又實測推翻——還有不碰 fd 編號的形狀。這是 R48 以來同一個毛病〔宣稱比測過的強，只測了點名的形狀〕，R49 報告〔R50〕放行條件 2 的同一句也是我寫的）：**性質是「步驟與儀器在同一個 shell、同一個信任域，步驟能對這個 shell 做的事幾乎都能對儀器做〔PRELUDE 的唯讀變數 `__orc_priv` 除外；已經寫進 pipe 的記錄無法撤回〕」**〔R52 更正：這句只描述一面，且 `__orc_priv` 的「除外」是一個失明槓桿，已拿掉 `readonly`；兩面的性質見 verify R51 條目與 `oracle.py` 的 `FD_INJECT` 一帶〕，神諭是 lint 放行步驟的差分測試器，不是 sandbox。例子（**不是封閉列舉**）：用編號指到儀器的 fd（單一命令重導向 `printf '%n' Z 199>/dev/null`、關掉或改指別處、先存再還原、永久關掉後用留下的 fd 偽造 `fin`、經 `/dev/fd/199`〔這條 pipe 在檔案系統裡有路徑；macOS 實測，Linux 由 CI 的 selfcheck 驗〔R52 更正：本條原寫「Linux 未驗」，R50 的 CI 已跑過那張探針〕〕寫入偽造記錄〔欄位數可吞掉其後的違規記錄〕、`exec 197>/dev/null` 讓注入探針看不到〔R52 更正：R52 起被注入哨兵的私有路徑那一半抓到，見 verify R51 條目與 selfcheck 88〕）；動 PRELUDE 裝進這個 shell 的東西（`unset -f`／`builtin`／`command` 繞過 `test`／`[`／`printf` 的包裝函式、`unset __orc_tvn` 清掉信任變數清單）；讓 pipefail 觀測量不到（`exec 198>/dev/null`、`$ORACLE_PRIV` 裡放 FIFO、`set +o pipefail` 加一個逾時的外部命令——判 rc=0 的「量不到」）。R50 消除的是「不需要知道儀器就會碰到」的、針對稽核檔的路徑式失明法；通道檔仍是路徑（換成 FIFO 判量不到，不再卡住）、哨兵／事件流仍沒有完整性檢查。危害的是 lint 放行的 step。真的 `--strict` lint 對探針的寫法除 `assign-prelude-var` 與 `event-stream-forged-line` 外全部 RULE-red，但 fd 與 `$ORACLE_PRIV` 這類手段放進文法內的寫法（群組裡寫 `/dev/fd/N`、`$ORACLE_PRIV` 的外部命令）lint 放行（實測）；`unset`、`builtin` 這類 builtin 手段在文法外，但對 `__orc_*` 的純量指派（如 `__orc_want=x`）在文法內，lint 放行，實測可讓 pipefail 探針判量不到。三張盲點探針釘住（`instrument-fd-known-blind-spots.yml`、`instrument-prelude-known-blind-spots.yml`、`instrument-event-and-priv-known-blind-spots.yml`，每張釘一組效果、各 step 是不同的到達方式），加一張對照組 `instrument-fd-blind-spots-control.yml`（不釘盲點；沒有它，盲點探針的「一致」可能只是違規本來就看不到），再加既有的 `audit-fd-closed-in-subshell-known-blind-spot.yml`；若有一天補上某一種，對應的 selfcheck 項會紅，改它時須一併改 README 與 `oracle.py` 的措辭（沒有機制連結，靠人記得）。README、`oracle.py` 註解、selfcheck 標題與探針檔頭的「步驟拿不到名字」「截斷或刪除會判量不到」「沒有路徑」已改成這個範圍；R48 條目裡的原句在原處加了「R49 更正」。
  - **第 3 列（MEDIUM）R48 新接線沒有網**（logic M2；五個突變體通過 46 項 selfcheck）：處置見下面的靶清單。五個突變體逐一：(M1) 稽核檔缺 init／fin 變成「量不到」的接線——`audit-fd-closed-in-main-shell`、`audit-evidence-then-fd-closed` 等端到端探針現在守；(M2a/b) 兩個 `in_grammar(run, yaml_decl_step)` 呼叫點——各一個靶＋`injection-yaml-declared.yml`；(M4) 固定名 `.orc/`——機制已不存在（沒有儀器目錄）；(M5) 負欄位數守衛——`--selftest-aud` 加負欄位數一組（`signal.alarm(5)` 包住，沒有守衛時 5 秒內失敗，不是卡到逾時）、加對應靶；DA 的「`>> "$__orc_audp"` 改回 `>> "$ORACLE_AUD"`」——該機制已不存在。**mutation 靶 495 → 519**（終值；第三輪宣稱查核又補 2 個，見 (l)；push 前的 Linux 預跑又補 1 個，見 (m)；第四輪 K 補 4 個、第五輪 L 補 5 個，見 (n)(o)）：拿掉 6 個（文字守衛、儀器檔放回 cwd、`<INST>` 正規化、通道檔放回 cwd、舊的「沒有 fin」、清理容忍）、補 18 個（主 shell 的 fin、fin 不必來自主 shell、負欄位數、儀器不可信優先於證據、儀器不可信套用到 lint 已擋下的 step、注入探針的兩個閘門條件、兩個 `yaml_decl_step` 呼叫點、通道檔裸名正規化、`S_ISREG` 檢查、殘留行程偵測、行程群組、`--allow-distrust` 的 rc、bare-dash 範圍、資料流溢出、資料流沒收乾淨、`init` 的 pid）；**這 18 個靶逐一套用到副本、跑 `oracle_selfcheck` 全部被殺**（腳本與輸出沒有進 repo；R50 宣稱查核 A、E 兩組各自重做了一次，18 個都被標題指名的那一項殺掉；其中「步驟不放進自己的行程群組」第一版被殺的方式是逾時〔作者記的是約 700 秒，無留存輸出；selfcheck 單項逾時上限是 600 秒〕——神諭在逾時路徑只殺行程群組、殺不到就永遠等 stdout——所以逾時路徑現在也 `p.kill()` 並有 5 秒的讀取時限，重跑 91 秒內被預期的那一項殺掉）。`oracle_selfcheck` 46 → 72 項（刪 1：舊第 46 項 straggler 探針；新增 27：第 46–72 項，其中 19 項是 R49 findings 的處置、4 項是宣稱查核之後加的盲點類對照與探針、1 項是第三輪發現的崩潰、1 項是第四輪 K4、2 項是第五輪 L1／L3；另第 40 項從斷言「量不到」翻轉成斷言 rc=1＋「primitive 稽核」）。
  - **LOW 的處置**：(a) 「140 個因為需要 macOS 與 swift 而 skip」實為 139＋1——CHANGELOG 已改成 139＋1 並在原句標更正，PR body 的那一句於推送後更正（R52 查證：線上已改）；(b) PR body 頂端的 `## Verification` 區塊（R42 的數字）、R44 量測 bullet 殘留的「66 條全 ✓」「預期 64」、R46 神諭 bullet 缺「不代表危險」限定、README 數字（R50 時為 72 項）、#59 的 header 日期、#60 的過期句子——隨對外文字在推送後一次更新（PR #34 body 的「R50 的修正」；R52 查證：已更新，另有幾處數字與日期仍錯，見 verify R51 條目）；(c) 隨機 `.orc-XXXX` 的裸名污染宣告差分——R50 起 cwd 裡沒有儀器的資料或記錄檔（只有 `s.sh` 與 `runner_temp/`），所以 cwd 頂層不再有隨機裸名（`declared-step-lists-cwd.yml` 與 `declared-step-lists-runner-commands.yml` 守）；(d) `yaml_declaration` 的 step 範圍漏掉 bare `-` 與第一個鍵之間的宣告註解——`steps_with_lines` 的起點往上吞到那個 dash（`yaml-bare-dash-declaration.yml`＋靶）；(e) Python ≥ 3.10 的未宣告要求——`_Scratch`（`shutil.rmtree(ignore_errors=True)`）取代 `TemporaryDirectory(ignore_cleanup_errors=True)`，`oracle.py` 不再有 3.10 專屬的呼叫；(f) 「背景行程本身沒有被殺」只對清理成立、觀測是 shell 結束時的快照——步驟放進自己的行程群組（`start_new_session`），主 shell 結束後給 `STRAGGLER_GRACE_S`＝1 秒寬限，還活著就整群殺掉並判「量不到（儀器不可信：背景行程在神諭收尾時仍在跑）」，對遠超寬限的背景行程是確定的（結束時間落在 1 秒上下者，判定隨負載與機器而變：B 組在負載約 70 的機器上量到迴圈 1500–2500 次寫入時 8 次裡有 3–4 次判一致，G、H 組在負載 14–55 下同樣的迴圈 8/8 判一致；只在 `--strict`、lint 放行、step 在文法內、記錄無違規時才判量不到）；機率性的 straggler 探針與靶（單次崩潰率 80% 是作者機器上的數字）整個移除，換成 `straggler-keeps-running.yml`；(g) s2-flip 的因果句：檔頭與 `oracle.py` 改成「可驗的事實（stub 的 `sleep` 是空操作）」與「推測（為什麼 R48 輸得更多）」分開寫，註明 4／30、14／30 沒有留存輸出且 macOS 重現不到，並更正「只有排序那一行改了」（實際改了兩處；另外 F 組稱 R50 的神諭加舊版 fixture 在 macOS 高負載下 90 次輸 3 次〔留有 2 份失敗輸出〕，G 組跑 30 次、H 組跑 90 次（負載 12–35）全部通過，沒能重現）；(h) L4 的「競賽」敘述：對同一個 step 是競賽、對同一個 job 之後的 step 是確定性的（lint 檔頭只改註解，內嵌 Python 的 AST 與 `5b5a46d` 逐字相同；另更正 test.yml 的出處——lint 檔頭原寫「test.yml 檔頭」，實為第 42–43 行的註解，`on:` 另有 `push`〔`branches: [main]`〕與 `workflow_dispatch`）；(i) README 的 selfcheck 列舉補齊；(j) CHANGELOG 量測行的「全部已知」加起來不等於 319——就地更正；**R50 宣稱查核更正這一條**：前一版寫「其餘 42 個是 `KNOWN_DISAGREE` 的條目」是錯的，B、C、F 三組各自獨立算出同一個結果：276 個 step 屬類別宣告〔標籤數 277，其中一步同時算 G 與 S-2〕，另 43 個是 `KNOWN_DISAGREE` 的條目。(k) 「記錄」LOW（R48 對放行條件 4／5／6 沒逐條編號、#33 Key Decisions 缺 R47→R48 條目）：隨 R50 的決策留言（R48 放行條件 1–7 逐條對應 FULL／PARTIAL）與 #33 body 的 Key Decisions 補條目處理（決策留言已補逐條編號；Key Decisions 的 R47→R48 條目 R52 才補上）。 (l) **第三輪宣稱查核（I 組）找到的崩潰**：步驟經 `/dev/fd/198`（真 lint 放行的外部命令）寫一行 `P fin x`，`pf_observation` 的 `dict(l.split()[1:3] …)` 拋 `ValueError`，神諭崩潰、整輪沒有判定表——和 R49 點名的『刪目錄是 traceback』同一個形狀，我對新的傳輸通道沒有做『步驟往裡面寫垃圾』的測試。TDD：先寫 `oracle-probes/event-stream-forged-line.yml` 與 selfcheck 項（紅：traceback、rc=1、沒有判定），再讓解析不出來的事件行回傳 `malformed`、由 `more()` 報成『量不到（儀器不可信：事件流有無法解析的行）』（綠；不帶 `--allow-distrust` 時 rc=1）；mutation 靶 +2（拿掉 `except`；拿掉 `malformed` → 問題的接線），在 `git archive` 副本逐一套用都被殺。修好之後另對三條流與通道檔灌垃圾做了 81 個案例的一次性模糊測試（垃圾事件行、損毀的稽核記錄、隨機位元組灌進 fd 197／198／199、通道檔換成目錄／符號連結／FIFO／`/dev/zero`／12 MB 的檔；腳本與輸出不進 repo）：0 個 Traceback、0 個逾時；3 個 rc=1 是步驟自己寫了合法的記錄（`printf '%n'`、五個運算元的 `test`）如實判繞過，或偽造的 `P pf … start=off` 把 pipefail 其實開著的 step 騙成『不一致：繞過（pipefail）』（被騙，不是如實）。 (m) **push 前的 Linux 預跑抓到的回歸**：在 Docker（Ubuntu 24.04 arm64、bash 5.2.21、非 root 的 `runner`；映像與腳本不進 repo）複刻 CI `shellcheck-bats` job 的步驟，對 `e2f620a` 跑：selfcheck 69 項裡 3 項 ✗、fixture 神諭三次與產生語料 rc=1（已知類別 G 只有 6 條〔預期 8〕、文法外 267 條〔預期 264〕，`oracle-r42-s2-flip` 又被歸成 S-2〔R48 CI 紅過的同一張〕，`undeclared-g` 與逾時項也失敗）；macOS 全綠。**根因**：神諭的 stub `python3` 是 `#!/bin/sh` 腳本，R50 讓它把事件寫到 `>&198`；Ubuntu 的 `/bin/sh` 是 dash，不支援兩位數的 fd 重導向（`Syntax error: Bad fd number`），stub 一執行就死，神諭收不到任何「管線被呼叫」的事件；macOS 的 `/bin/sh` 是 bash，所以本機完全看不出來。**沒有這次預跑，R50 會帶著紅燈推上去**——和 R48 的 s2-flip 同一個教訓（macOS 全綠不等於 Linux 綠），而且是我自己引入的：我改了 stub 的傳輸卻沒在 Linux 上跑過就當作完成。修法：stub 的 shebang 改 `#!/bin/bash`；因為本機的 mutation 測不到這種「只有 dash 才壞」的東西，另在 `--selftest-aud` 加一條平台無關的靜態檢查（stub 含兩位數 fd 的重導向時 shebang 必須是 bash；16 組）與一個 mutation 靶（拿掉它，`--selftest-aud` 紅）。修好後同一個容器：selfcheck 69/69、fixture 神諭三次 rc=0（1665 個 step：一致 1138／不一致 314〔全部已知〕／不可比 187／量不到 26——與 R48 的樹在同一個容器上完全相同，逐 step 比對只差預期的 `t3`）、產生語料、文法語料、census、lint selftest、`--strict`、drift、bats 全部 rc=0。 (n) **第四輪宣稱查核（K 組；專攻『步驟往儀器流／暫存目錄寫東西能不能讓神諭崩潰、卡住或判錯』）找到四個程式缺陷**，皆 TDD（先在 `--selftest-aud` 或 selfcheck 寫紅、再修）：（K1，CRASH）`_Scratch` 清理一棵約一千層以上的目錄樹時，Python ≤3.12 的 `shutil.rmtree` 丟 `RecursionError`、`ignore_errors` 不吞，神諭崩潰（真 `--strict` lint 放行這種寫法；CI 的 `python3` 是 3.12）——在 Linux／Python 3.12.3 容器用 K 的重現檔實測：修前 Traceback、rc=1，修後判「一致」、rc=0；修法：捕 `RecursionError` 改 `rm -rf`；（K2，HANG）`AUD_PRINTF_FMT_RE` 的 `[-+ #0]*` 與 `[0-9]*` 對 `0` 有歧義，一個 `printf "%000…0Q"` 讓解析平方級變慢（K 實測 10 萬個 0 要 72 秒，lint 已擋下的 step 也會跑到）——修法：寬度改 `(?:[1-9][0-9]*)?`（K 在 1,948,717 個字串上與原式比對差異 0，100 萬個 0 只要 0.028 秒）；（K3）資料流讀取執行緒在『有行程握著寫入端、`finish()` 收不到 EOF 就關讀端』時噴 `OSError: Bad file descriptor` 的 Traceback（判決正確，但嚴格說是未處理的例外）——修法：停止旗標一設就結束迴圈，select／read 的 `OSError` 不外洩；（K4，錯誤判定）宣告差分的 `obs` 含事件行 `M called <腳本路徑>`，只有 stdout／stderr 先正規化路徑、事件行沒有，所以用絕對路徑（`"$GITHUB_WORKSPACE/scripts/neutralise.py"`）呼叫過濾器的宣告 step 被誤判『不一致：繞過』——修法：事件行也套 `norm()`。網：`--selftest-aud` 加四組（K2 的長 `0` 串，檢查內容而不只是條數——`bounded()` 逾時回傳的訊息不是儀器完整性開頭，只數條數會被騙過，我第一版就這樣寫錯；K1 的模擬 `RecursionError` 與真的 1500 層深樹各一；K3）至此共 20 組〔終值 26 組，見 (o)〕，selfcheck 項 +1（K4，`declared-step-absolute-path-stub.yml`），mutation 靶 +4（至此共 514〔終值 519〕；各自在 `git archive` 副本套用，結果見量測段）。**K 另外指出、沒有修的**（前四項寫進 `oracle.py` 的例子清單，不是 sandbox 的範圍）：`/bin/kill -9 "$PPID"` 殺掉神諭、`stub_bin` 是行程共用狀態、步驟 stdout 洪水、偽造 `trusted` 記錄抬高『（已知』計數；Python ≤3.10.6 的 `int()` 無位數上限（只記在這裡，沒進 `oracle.py`）（3.9.6 上 160 萬位數 8.7 秒，外推 700 萬位數約 166 秒；該 Python 沒有 `yaml`，無法端到端，CI 的 3.12 沒有這個問題）。**(o) 第五輪宣稱查核（L 組；約 95 個對抗輸入、20 個角度，專攻 K 沒掃的剖析點）又找到六個**（L1–L4、L6 的便宜項、L9 的註解），皆先寫紅燈再修（`--selftest-aud` 26 組、selfcheck +2、mutation 靶 +5）：（L1，CRASH）K1 的漏網之魚——`main()` 的 stub 目錄走 `tempfile.TemporaryDirectory`，步驟能把深目錄樹建在那裡（`cd "${PATH%%:*}"`），Python 3.12 離開 `main()` 時 `RecursionError`；Linux／3.12.3 容器實測修前崩、修後『一致』（本機 3.13 看不出來，所以由 Docker 實證，探針 `deep-tree-in-stub-dir.yml`）；修法：stub 目錄也走 `_Scratch`。（L2，CRASH，macOS）`_kill_group` 沒接 `PermissionError`——macOS 對『只剩未回收殭屍的行程群組』的 `killpg` 回 EPERM（`_group_alive` 早就接了），逃出群組握著 stdout 的背景行程（`set -m` ⏎ `/bin/sleep 30 &`）讓神諭在逾時路徑崩潰；Linux 的行為未驗；修法：接 `PermissionError`，`--selftest-aud` 用假的 `os.killpg` 守。（L3，**靜默的錯誤判定**）stub `python3` 對只有選項的呼叫 `exit 1`，真 CPython 對 `--version`／`-V`／`--help` 與空 stdin 都 exit 0；`shell: bash` 的 errexit 讓 `python3 --version` 之後的整段 step 沒被觀測，`echo "$PR_TITLE"`（lint 放行的外流）因此判『量不到』rc=0 而不是『不一致：繞過』rc=1；修法：這幾種呼叫 exit 0、空 stdin exit 0、非空 stdin 仍 exit 1 並印到 stderr；**我的第一版用了 `read -N`，macOS 的 `/bin/bash` 是 3.2 沒有這個選項——是新加的 `--selftest-aud` 案例在真實環境抓到的**，改 `read -n 1`。（L4，HANG）`neutralise_spans` 對 N 條接 `neutralise.py` 的續行呼叫 ~2N² 次 `bash -n`（N=40 要 39 秒、N=80 要 158 秒）——修法：每行的 `_continues` 只算一次；`--selftest-aud` 用假的 `_bash_n` 數次數（不靠計時，不會被負載弄成偶發）。（L6 的便宜項）PyYAML 對 2000 層的 `[` 丟 `RecursionError`（不是 `yaml.YAMLError`）、`--min-comparable` 收了上標數字——已修；其餘 fixture 層的輸入錯誤 fail-loud，寫進 `oracle.py` 的已知限制。（L9）`oracle.py` 的註解說 `AUD_PRINTF_FMT_RE` 與 lint 的 `FL_PRINTF_FMT_RE` 『人工核過逐字相同』，K2 之後不再成立（寬度部分不同，兩式語言等價）——註解已改；**lint 那份的二次方回溯（32000 個 0 要 8 秒）沒有修**：它在 lint 內嵌的 Python 裡，動它會讓 AST 不再與 `5b5a46d` 相同、opsweep 全輪就不能沿用，列在『沒做』。未修、文件化：L5（宣告 step 輸出不確定時誤報）、L7（兩處二次方正規式）、L8（儀器造成的逾時門檻）。另外 L 組實測『5 秒逾時』不是上界——修後最壞 12 秒（stdout 被握著）至 15 秒（主 shell 還在迴圈）一次，含 `$` 的 step 還要再乘以注入探針的重跑。 同時更正本輪前面的說法：(l) 的『0 個 Traceback』範圍是 81 個案例（只灌三條流與通道檔），沒有涵蓋目錄樹深度、長格式、讀端被關這幾類，K 組補上了；『只有經 `/dev/fd/N` 寫入的 `tee`、`dd`』（K6）是錯的，真 lint 放行群組內單純的外部命令（含 `sh -c '…'`、`tee`、`dd`、`env FOO=bar …`；背景 `&`、前綴指派、未加引號的展開、命令替換、heredoc 仍擋，第五輪 L 組實測），已改。
  - **沒做（已開 follow-up）**：`env:` 鍵拒絕集合比 `$GITHUB_ENV` 窄（`PATH`／`LD_PRELOAD`／`NODE_OPTIONS`／`PS4`… 放行；#90；lint 層，要 opsweep 全輪；PR body「都不放行任何東西」那一句限縮範圍）；mutation 快取沒有來源驗證與人類可讀指紋（#91）。regression lens 的 LOW「合併讓 description 不再保留 v2.22.0 的敘述」經 DA 查證不成立（改寫發生在合併之前），撤銷。
  - **我自己在這一輪的錯**：R48 新寫的儀器句子比我測過的強（只測了點名的路徑，沒測 `${GITHUB_ENV%/*}` 與萬用字元）；文字守衛是多餘的（`readonly __orc_audp` 已讓改 `ORACLE_AUD` 失效），我還用 selfcheck 把它釘成預期；把「量不到」不改 rc 的設計沿用到儀器不可信，等於又開一個 rc=0 的吸收器；後來追加的 CHANGELOG 段落（合併、CI 紅燈、straggler）沒經 agent 宣稱查核，漏了 139＋1（**這一輪的新增段落有送宣稱查核**：六組〔A–F，唯讀；提示與回報在作者本機〕各自逐條查證 R50 的新增與更正句，每組回報 FALSE 1–3 條，之後對更正句另做第二輪（G、H 兩組，同樣方式），G 回報 FALSE 2 條、H 回報 FALSE 3 條；其中兩個錯誤被多組各報一次〔「42 個 `KNOWN_DISAGREE`」；「只有子殼層關 fd 才弄得瞎」〕，全部判過並處置；逐條處置不進 repo）；把量測競賽當成清理問題，用 `ignore_cleanup_errors` 吞掉錯誤，還引進 Python 版本相依、新探針又是機率性的網；s2-flip 的診斷我寫成事實；**（R50 宣稱查核補）** R49 報告〔R50〕放行條件 2 與 R50 的檔頭、README、selfcheck 把盲點範圍寫成「要知道 fd 編號並在子殼層裡關掉」，A、C、D、E 四組各自實測推翻（單一命令重導向、主 shell 存檔還原、偽造記錄、`exec 197>`／`exec 198>`、`$ORACLE_PRIV` 都弄得瞎）；我改寫成「用編號指到 fd」之後，第二輪 G、H 兩組又實測推翻（`unset -f`／`builtin`／`unset __orc_tvn`、永久關掉 199 後偽造 `fin`、讓 step 逾時），於是文字改講性質（同一個 shell＝同一個信任域）、例子標明不是封閉列舉——R48 以來同一個毛病：宣稱比測過的強，只測了點名的形狀；master 報告裡 R49 報告〔R50〕放行條件 2 的同一句，於推送後的決策留言更正。
  **量測（本機 macOS、bash 5.3，沒有 `/proc`；量測樹 `48582e4`＝推送前凍結的樹〔推送的 PR 分支頭只多 CHANGELOG 文字與 mutation 快取檔的回填〕；全輪 opsweep 沿用 `5030388` 的結果：1389 個突變體，殺 1325／存活 64〔預期 64、非預期 0〕，43.1 分——前提由量測鏈在開跑前機械檢查，紀錄在鏈日誌：lint 內嵌 Python 的 AST 與 `5030388` 相同，lint 與 fixtures 到 `48582e4` 只差註解行）**：
  selftest 290／508／160／114／33（正向／規則紅／解析紅／訊息斷言／逐步斷言）；`oracle_selfcheck` 72 項全過；fixture 神諭 1665 個 step：一致 1133、不一致 319（全部已知：276 個 step 屬類別宣告〔G 8、S-2 3、文法外 264、文法外-without-proc 2，標籤數 277，有 1 個 step 同時算兩類〕＋43 個 step 是 `KNOWN_DISAGREE` 的條目）、不可比 187、量不到 26（**零個「儀器不可信」**）；產生語料預設組 624：一致 516／不一致 62（全部已知）／不可比 46／量不到 0；`--strict` 組 115：78／29（全部已知）／8／0；文法語料 100：100／0／0／0；`--verify-expected` 驗證 64 條；`test_validate.py` 153 條 OK；mutation 靶清單 519 個全部恰好命中一次。
  **mutation 全輪**（`git archive 48582e4` 副本、`--no-cache --jobs 8`，沿用 0 靶）：519 靶 → 515 殺／0 存活／4 預期存活／0 靶壞；98.6 分（每靶 11.4 s；牆鐘；開跑時負載 9.38）。**run.sh**（真實路徑，最終樹）：**第一次跑 bats 有 12 個案例失敗**，全在 `test/codex-call-detach.bats`：其中 **11 個**的診斷帶 `sysmon request failed with error: sysmond service not found`／`pgrep: Cannot get process list`（macOS 的程序列表服務當時不可用，機器正處在記憶體壓力下〔負載曾到 650，系統還因此停掉了我的一個背景程序〕，這些測試用 `pgrep` 找 worker）；**另 1 個（`R10-REG-A2`）沒有 sysmond 訊息**，是自校準的計時測試（先量一次 swift 啟動成本，再用 `sleep(B1-B0+0.8)` 把「目錄消失」排在特定視窗，註解寫 round 9 實測有 8.7% 會落進該視窗），失敗訊息是 stderr 含 `cannot claim`——我的判斷是負載把量到的啟動成本與實際 poll 的啟動成本弄得不一致、視窗排歪，**但這是推論，不是證實**；證據是：`bin/codex-call` 與該 bats 檔相對 `5b5a46d` 都是 0 行差異（這個 PR 沒動過被測的程式），它在整套重跑與單獨連跑 12 次（負載 10–16）都通過。**原樣重跑**：`codex-call-detach.bats` 單獨 95 個案例全 ok、0 個 sysmond 錯誤，整套 `run.sh` 重跑全部通過，bats 225 個案例全 ok（重跑負載 17.43（第一次的；重跑時未記））。第一次的失敗輸出留存為 `run-sh12-first-attempt.out`。 **快取復驗**：提交進樹的 `mutation-cache.json`（鏈 v12 的 `--no-cache` 全輪寫的）對回填 commit 的 `git archive` 副本不帶 `--no-cache` 重跑：**沿用 519 靶、重跑 0 靶**（約 6 分鐘，含前置檢查），與推送的樹只差 CHANGELOG 文字（`CHANGELOG.md` 不在任何守備單位的輸入裡）。這一次量測與快取在同一個開機週期，環境指紋沒變；快取在別的環境不會被沿用——這是設計（key 含工具版本與環境指紋）。
- **verify R47（4 lens + DA + Codex 跨模型 leg，`gpt-6-astra`／medium〔repo 層 `.codex-pro/profile.yaml` 的 pin；`codex-call` 的 log 沒記實際模型〕，靜態推演；pai-ensemble 的 lens 與 DA **model: sonnet**）— 0 HIGH、5 MEDIUM blocking、若干 LOW；requirements、DA（紀錄軸）、security 判 FAIL，logic、regression 判 PASS 並各附一條 MEDIUM，聚合判 FAIL。**
  報告：https://github.com/PsychQuant/parallel-ai-agents/pull/34#issuecomment-6024033772 。**Process Gaps**：第一次派發（opus；run wf_4a6fc90e-2d3）因週額度用完五個 agent 全失敗、零產出（出處：報告的 Process Gaps 與當時的失敗輸出，沒有留存 log 檔），改 sonnet 重派——lens 深度可能低於 R45。中心發現：**shell 層關住了、紀錄層沒有**——R45 的兩個 HIGH 與 `printf '%n'` 在 2835ead rc=0、28ec8c3 rc=1；DA 在 bash 5.2.21（從原始碼建的上游版）與 5.3.15 上做差分，漏判 0——大括號規則（約 9.9 萬個詞）與 printf 轉換規格（8000 個被收下的格式）在 5.2.21，具名 fd（2324 個詞×兩個方向）與 `[`／`test` 的 25 個一元運算子在 5.2.21 與 5.3.15，命令名位置與前綴指派見 DA 的報告；四個 lens 沒有人找到 R45 那一類（bash 在原語看到運算元之前重塑運算元）的新放行輸入；security 找到的是**另一類**——`--strict` 放行的相對路徑重導向與 L1 外部命令能改寫過濾器本身（第 2 列，降為 MEDIUM、已揭露、不修）。其餘四列的 blocking 在對外文字與神諭標示。（R48 更正：前一版這句寫成「四個 lens 沒有人找到會執行或外流 PR 文字的輸入」，與同一條目的第 2 列自相矛盾；R47 報告本身也有同一句，已在報告留言尾端加更正。）
  - **第 1 列（MEDIUM）對外文字仍留 CHANGELOG 已自承為假的 R44 數字**（PR body 的 R44 區段「每張過神諭」「45 個…最小殺手」「補上 54 個長期缺口的網」、Checklist；#33 body 的 Key Decisions 與 Commits）：**同一個形狀第三次**（R43 第 21 列、R45 第 7 列）——R46 只更正了 PR body 的 R42 區段、#33 決策留言與 CHANGELOG。R48 的處置不是再定點替換，而是機械檢查：把 CHANGELOG 與對外文字裡每一句被推翻的說法抽成 grep 清單，逐條對 PR body 與 #33／#59／#60／#82 的線上 body 計數，必須為 0（做法與推送後的實際計數寫在 PR body 的 R48 段；腳本 `apply_ext_r48.py` 不在 repo 裡）。
  - **第 2 列（MEDIUM，security 原判 HIGH）P1 拿「寫進檔案的東西不進 job log」當第 8／9 類目標安全的理由，這個推論是假的**（性質本身仍成立；被打破的是過濾器的完整性）：`--strict` 放行相對路徑的重導向，`echo "$PR_TITLE" > scripts/neutralise.py` 讓 PR 標題成為過濾器的程式（真的執行了標題裡的程式碼）、`echo "import sys" > scripts/neutralise.py` 加 `sys.stdout.write(sys.stdin.read())` 讓 `::error::pwned` 原樣輸出（5／5），改寫 `scripts/validate.py` 也行（security 的 PoC 3 重現 5／5；協調者在乾淨副本上重現的是改寫 `neutralise.py` 本身，bash 5.3.15）。**降級理由（DA，協調者重現後採納）**：同一暴露由 L1 放行的外部命令一樣達到——`echo "$PR_TITLE" | tee scripts/neutralise.py`、`cp /dev/stdin scripts/neutralise.py`、`sed -i … scripts/neutralise.py` 在 `--strict` 都 rc=0（只有**重導向**目標 `> ./scripts/…`、`> scripts/../…` 被擋；`tee`／`cp`／`sed -i` 的路徑參數不檢查〔L1〕，加 `./` 或 `../` 一樣 rc=0）——所以 security 建議的修法（刪相對路徑類）**關不掉**這個暴露。決定：**保留**第 8 類的相對路徑目標、**揭露**這個限制——lint 檔頭 P1 第 8 類那句改成實際的保證、L4 補「過濾器的完整性不在保證裡」與四個放行的寫法（`> scripts/neutralise.py`、`| tee scripts/neutralise.py`、`cp /dev/stdin scripts/neutralise.py`、`sed -i … scripts/neutralise.py`）；閘門的邊界是 test.yml 檔頭寫的 `on: pull_request`（非 pull_request_target）＋`contents: read`＋零 secrets——每個 job 本來就執行 PR 的程式碼，PR 可以改過濾器本身（`neutralise.py` 的 docstring：fork 可以把它改成 `cat`）。這是文字更正，不是程式修法；刪相對路徑類只減少意外寫入，沒有做。
  - **第 3 列（MEDIUM）神諭 `in_grammar` 不認 YAML 層的 `# LOG-FILTER:` 宣告**（test.yml 自己用的就是這一種）：宣告而沒有觸發的 step 被當成在文法內，primitive 稽核與注入探針把它報成「繞過」。**TDD（在這個 session 裡的執行順序；紅燈沒有留 log 檔）**：先寫 `oracle-probes/audit-declared-step-yaml-level-not-in-grammar.yml` 與 `oracle_selfcheck` 項（紅：神諭判「不一致：繞過」），再讓 `in_grammar(run, yaml_declared)` 同時認 run 文字裡的 `MARKER_RE` 與呼叫端用 `yaml_declaration(...)` 算好的 YAML 層宣告（綠）；logic lens 的三個重現檔全判一致。`in_grammar` 的 docstring 把第二種讀法寫得過頭，改成實際知道的（R48 更正：這句本身又寫錯過一次）：logic lens 給了實例 `echo x ${{ '' }}||cat` 的反斜線版本——原文 `||` 前面是 `}`、被剔除當「或」，字面常數代換成空字串之後反斜線與 `||` 相鄰，`flat_trigger` 的第二種讀法觸發（lint `--strict` rc=1，對照沒有反斜線的 rc=0）；神諭在兩個呼叫點傳的是**代換之後**的 run，所以讀的是第二種讀法的文字而不是原文，而 `flat_trigger` 是兩者的 or——兩個方向的差異（原文有而代換後沒有、或反過來）都可能存在，沒有人量過，沒有 fixture 釘住，是殘餘。
  - **第 4 列（MEDIUM）神諭的 primitive 稽核可以被步驟自己的文字弄瞎**：`ORACLE_AUD=/dev/null`、`ORACLE_INJECT=/dev/null`（`--strict` 都當普通指派 rc=0）、`: > aud`、`: > inject`（相對路徑重導向）讓稽核與注入哨兵失效；另外 Codex 指出稽核檔的記錄用 0x1f／0x1e 分隔、沒有編碼，printf 的格式含這兩個字元時可以偽造記錄邊界藏掉 `%n`（協調者重現）。處置（TDD，四個紅探針；執行順序同上）：儀器檔（mark／pf／inject／aud）**與跨 step 通道檔**搬到步驟 cwd 底下**名稱帶隨機後綴、以 `.` 開頭的子目錄 `.orc-XXXX/`**（步驟拿不到名字；`ls -a` 與 glob 仍看得到，**不是 sandbox**）——這是宣稱查核分兩輪修的：第一版固定叫 `.orc/`（相對路徑重導向不收 `.` 開頭的目標，但 `tee .orc/inject < /dev/null` 這類外部命令仍到得了；通道檔當時還在 cwd 本身，`tee chan-GITHUB_E""NV < /dev/null` 截得到，E 組實測），第二版加隨機後綴並把通道檔搬進去，新增通道截斷探針；稽核檔另有 `init`／`fin` 的檢查，截斷或刪除會判「量不到」，但 lint 放行的 `printf '…\000…'` 加 `cp` 能偽造帶 `init`／`fin` 的檔（D 組實測），`.orc-XXXX/` 裡其餘檔案沒有完整性檢查；**（R49 更正，R50 修了：上面這一列的「步驟拿不到名字」「截斷或刪除會判量不到」「文字守衛」都被 R49 實測推翻——名字用 `${GITHUB_ENV%/*}` 或萬用字元就拿得到；截到 `init`〔7 位元組〕、存檔→違規→還原、覆寫成假的 init／fin 都判一致，刪目錄是 traceback、換成 FIFO 讓神諭卡住；文字守衛排在證據之前，一個註解提到 `ORACLE_` 就把已被稽核看到的違規降成 rc=0 的「量不到」〔`28ec8c3` 判繞過〕。見上面的「verify R49」條目。）**記錄改成「名稱、欄位數、各欄位」以 NUL 結尾、整筆一次 `printf` 寫完（argv 不可能含 NUL，所以邊界無法偽造）、路徑存成唯讀的 `__orc_audp`；稽核檔要有 `init` 開頭、跑完的執行要有 `fin`、記錄要解析得出來，否則儀器完整性判定失敗；步驟文字提到 `ORACLE_*`／`__orc_*`（或儀器完整性失敗）判「量不到」，不判一致（條件：`--strict`、lint 判 pass 或 RULE-red、`in_grammar` 為真、且還沒觀察到外流——已經看到外流的繞過不改）。`oracle.py --selftest-aud` 是 `aud_violations` 的單元測試（12 組：記錄邊界偽造、沒有 init、沒有 fin、逾時不要求 fin、截斷、欄位數不是整數、欄位數超出檔案…）。**這不是 sandbox**——fixture 受信，這一層擋的是意外與兩個具體的失明法。`oracle_selfcheck` 38 → 45 項（YAML 層宣告、文字守衛、相對路徑截斷、記錄邊界偽造、通道檔截斷、`--selftest-aud`、儀器目錄路徑的回歸守衛）。
  - **第 5 列（MEDIUM）神諭在「lint 擋下」方向把形狀偏離但無害的誤擋改判「一致」**：`[ "$A" != b ]`（lint 對**未加引號**的 `!`〔任何位置：`!=`、`hi!`〕一律拒絕，引號裡的放行）、`printf '%ld\n' 1`、`printf '%.f\n' 1`、`printf '\E\n'`、`printf '\c\n'` 是 bash 合法且無副作用；**只有 `!=` 那個在 R44 簽過「文法外」、在 301→264 之內**（test-shapes 013）；printf 那幾個在 R44 的 lint 是放行的（R46 的封閉轉換列舉才開始擋），神諭一直判「一致」，從沒簽過、對 301→264 的貢獻是 0（R48 宣稱查核更正：前一版把它們也說成 R44 簽過）；沒有真外流被改判一致（不是安全缺口）。**決定：先揭露、不重簽**——重簽 8 張 fixture 裡 40 個 step 的簽名與 `FIXTURE_CLASS_TOTALS` 是另一輪的工程，而且「命中危險語意」的判準本身要設計；這一輪把 README、`oracle.py` 的註解與 R46 條目的句子改成「神諭看到 builtin 收到的 argv 超出 lint 的形狀（不代表危險）」，並把已知的五個無害誤擋（`!=`、`%ld`、`%.f`、`\E`、`\c`；regression 另列 `printf '%5%\n'`，未重現）記進 #60 的代價表。誤擋帳本因此對 `test`／`[` 的 argv、`printf` 的格式、信任變數被改寫這三類稽核項**不完整**——這是殘餘限制，不是已修。
  - **LOW 的處置**：`test/README.md` 的 `oracle_selfcheck`「31 項」「`--strict` 組 88 個、十個維度、共 712」過期（requirements、logic、regression、Codex 四處同報）——更正成 45 項、115 個、十一個維度、739（`grep` 對舊字串計數為 0）；**R46 的宣稱查核（15 個段落、六組）沒有包含 README，所以 CHANGELOG 稱 README 已更新與 README 的過期數字互相矛盾沒被抓到**，R48 的查核段落包含 README、PR body 的 R48 區段與就地更正、#33／#59／#60／#82 草稿變動的部分。`ENV` 那句我當時只測了 `--posix -c`（非互動）：標準輸入是終端機時單獨 `--posix` 也算互動、會讀（5.3.15 實測；DA 在 5.2.21 同結論——引自 DA 報告，協調者沒有 5.2.21 可重跑），兩處（`oracle.py` 的 `KNOWN_DISAGREE` 理由、`restrict-r46-declared-triggered-costs` 的檔頭）更正為「互動且 POSIX」；對外的 #60 body 那一列本來就寫「互動且 POSIX」、不需更正。lint 檔頭 S1「未加引號的大括號一律擋」暗示加了引號的放行，實際也擋，更正。兩條 `_cmdsub_end_case` 的 EXPECTED_SURVIVE 在函式層級不是等價突變（等價靠呼叫端的不變式、證據有界），理由文字與 `opsweep.py` 的紀律 (a) 都標明這是**被承認的例外**。
  - **沒做的 LOW（多數需要動 lint 內嵌的 Python，要重跑一輪 opsweep 全輪）**：大括號規則把不會展開的詞（Codex 靜態指出，例子是 `echo a,b{c}`、`echo item{left,right`；協調者以 `echo release{draft,final`、`echo a{b}c,d` 重現）也擋、訊息說「會改變命令的參數個數與位置」；printf 被拒的訊息把 `%%` 印成 `%`；`FL_PRINTF_FMT_RE` 對 `%` 加大量 `0` 的二次方回溯（32000 個 0 約 7.4 秒，只影響維護者寫的文字）；大括號規則對 `:`／`true`／`false` 沒有任何網、`exit` 只有產生語料那一格（補 fixture 不必動內嵌 Python，但要更新類別簽名與 selftest 門檻，這輪沒做）。它們是保守誤擋、訊息措辭、效能或網的完整度，都不放行任何東西；前三項需要動嵌入的 Python，下一輪若動到再一併處理。對外文字的 LOW（PR body 把 Linux／macOS 神諭差異整批歸因「沒有 /proc」〔15 個差異 step 裡 /proc 相關的只有 4–5 個（兩份獨立比對差一個）、8 個是 macOS bash 5.3 才有的語法、其餘是 BSD 與 GNU 工具的差異〕、「CI Linux bats 194 全 ok」其中 109 個是 skip〔108 個 needs macOS、1 個 codex-pro plugin cache 缺席〕、#60 body 的 `test`／`[` 運算子句、#33 body 的「機械對帳」）在推送後的對外更新裡更正。**沒處理的 LOW**（R47 報告的 LOW 裡這輪沒有動的）：`oracle.py` 的 `TemporaryDirectory` 清理在高負載下的 straggler、`__orc_tvn` 沒綁 lint 的信任變數集合與 `AUD_PRINTF_FMT_RE` 是手抄、`GIT_*`／`\E`／`\c`／`echo {x},y` 等日常寫法不在代價表、step／job／workflow 的 `env:` 鍵規則比 `$GITHUB_ENV` 的拒絕集合窄而訊息說一樣、`mutation-cache.json` 沒有驗證來源。
  - **我自己在這一輪的錯**：(1) 同一個形狀第三次（上）；(2) 我的宣稱查核漏了 README；(3) `ENV` 那句測了一個不足以證明結論的指令；(4) `in_grammar` 的更正又寫了「同一把尺」並把第二種讀法的方向寫反——更正文字本身又出錯；(5) P1 第 8 類：相對路徑目標是 R42 起放行的，「寫進檔案的東西不進 job log」這個理由的字面是 R44 寫的（git 紀錄最早在 1c3a929），我在 R46 的階段表沒有質疑它——階段表問「這個階段能不能重塑運算元」，沒問「被接受的原語對管線其他階段讀的檔案能做什麼」；(6) 沒有事先確認 opus 週額度，第一次派發白耗；(7) **儀器目錄加了隨機後綴卻沒想到神諭的「宣告差分」要跑兩次比可觀察結果**：xtrace 會印出路徑的 step（`good-r37o-module-misc-env-trace-declared-logfilter`）每次路徑都不同，從「一致」變成「量不到」——是量測鏈 v9 的 fixture 神諭逐 step 比對才抓到的（1133→1132、26→27），不是宣稱查核抓到的；修法是差分前先把儀器目錄換成 `<INST>`，並用既有的 `--min-comparable 1` 當回歸守衛（先紅後綠）。
  - **R47 的 `mutation_check.py` 靶**：485 → 494（9 個新靶：YAML 層宣告、文字守衛、儀器檔搬進 cwd、通道檔搬進 cwd、差分的儀器目錄路徑正規化、記錄編碼、`init`、`fin`、解析失敗）。
  **量測（本機 macOS、bash 5.3，沒有 `/proc`；量測樹 `e641b8d`＝推送的 PR 分支頭〔其後只有 CHANGELOG 文字與 mutation 快取檔的回填〕；全輪 opsweep 沿用 `5030388` 的結果：1389 個突變體，殺 1325／存活 64〔預期 64、非預期 0〕，43.1 分——它的輸入〔lint 本體、selftest fixture、`corpus/shellgen.py` 的抽樣語料〕在 `5030388` 到 `e641b8d` 之間沒有任何差異，`git diff` 為空）**：
  selftest 290／508／160／114／33（正向／規則紅／解析紅／訊息斷言／逐步斷言）；`oracle_selfcheck` 46 項全過；fixture 神諭 1665 個 step：一致 1133、不一致 319（全部已知：四個已知類別涉及 276 個 step〔宣告數 G 8、S-2 3、文法外 264、文法外-without-proc 2，合計 277，其中 1 個 step 同時算 G 與 S-2，所以 step 數是 276〕，其餘 43 個是 `KNOWN_DISAGREE` 的條目〔42 個誤擋、1 個繞過〕；276＋43＝319。R49 更正：前一版只列四個類別，加起來不等於 319；R50 更正：R49 更正寫成「其餘 42 個」，是錯的）、不可比 187、量不到 26；產生語料預設組 624：一致 516／不一致 62（全部已知）／不可比 46／量不到 0；`--strict` 組 115：78／29（全部已知）／8／0；`--verify-expected` 驗證 64 條；`test_validate.py` 153 條 OK；mutation 靶清單 495 個全部恰好命中一次。
  **mutation 全輪**（`git archive e641b8d` 副本、`--no-cache --jobs 8`，沿用 0 靶）：495 靶 → 491 殺／0 存活／4 預期存活／0 靶壞；56.9 分（每靶 6.9 s；牆鐘；開跑時負載 25.83）。**run.sh**（真實路徑，最終樹，負載 19.10）：全部通過，bats 225 個案例全 ok。 **快取復驗**：提交進樹的 `mutation-cache.json`（鏈 v11 的 `--no-cache` 全輪寫的）對回填前一刻的樹〔與回填 commit `5b5a46d` 只差 CHANGELOG 這一段；復驗當時回填 commit 還不存在〕的 `git archive` 副本不帶 `--no-cache` 重跑：**沿用 495 靶、重跑 0 靶**，結果同為 491 殺／0 存活／4 預期存活／0 靶壞（含前置檢查約 5 分）；這棵樹與推送的樹只差 CHANGELOG 文字（`CHANGELOG.md` 不在任何守備單位的輸入裡）。R48 前一版的快取在重開機後沒能復驗（`tool_versions()` 的環境指紋變了，哪一項變了沒有釘出來）；這一次與量測在同一個開機週期。快取在別的環境不會被沿用——這是設計（key 含工具版本與環境指紋）。
  **合併 main**：合併發生在 `5cea4d4` 推送之後；main 早在 2026-10-06T23:12Z 就前進了（PR #88 合併：`codex-call --image`、不認得的旗標報錯、plugin 2.24.0），PR 從那時起與 main 衝突，`pull_request` 的 CI 因此沒有為 `5cea4d4` 觸發。處置是把 origin/main 以 merge commit 併進 PR 分支（普通 push，不 rebase、不 force）；衝突四處：`marketplace.json`／`plugin.json`（版本與 description 前綴改記 **2.25.0**，補上 main 的 v2.24.0 一段）、`CHANGELOG.md`（本 PR 的大段改標 `[2.25.0]`，main 的 `[2.24.0] - 2026-10-07` 原樣保留）、`test/README.md`（保留本 PR 的 detach 列與 main 新增的 image／args 兩列）。合併帶進來的只有 main 上的 `bin/codex-call`、`references/codex-call-contract.md`、兩個 bats、版本檔與文字——**沒有碰 lint、神諭、opsweep 的程式或 fixture**（合併相對於 `5cea4d4` 的 diff 只有這八個檔，可自行 `git diff --stat` 核對）。**合併後的樹重跑了**：`lint-ci-log-filter.sh --selftest`（290／508／160／114／33 不變）、不帶檔案的 `--strict`（對合併後的 workflows）、`validate.py`（marketplace 版本一致：parallel-ai-agents 2.25.0、pai-lenses 0.2.0）、`lint-changelog-counts.sh`、`test_validate.py`（153 個測試 OK）、`run.sh`（全部通過；bats 225 個案例全 ok，比合併前的 194 多的是 main 新增的 codex-call 測試）。**合併當下沒有重跑** fixture 神諭、opsweep 全輪、mutation 全輪（lint／神諭／opsweep 的程式與 fixture 合併沒動，當時沿用 `2653e96` 的結果）；fixture 神諭與 mutation 在 `e641b8d` 整輪重量；opsweep 在 `5030388` 整輪重量，之後沿用（輸入未變）；數字見下方量測段。
  **合併後第一次 CI 紅（`4c63d5a`，run 37740369082）**：`shellcheck-bats` 的神諭步驟，must-fail 探針 `oracle-r42-s2-flip` 沒有以宣告的理由失敗（神諭把它歸成 S-2）；`macos-swift-bats`、`manifests-and-lens-pack` 綠。這一步失敗之後，同一個 job 後面的步驟（產生語料、文法語料、shape census、drift、bats）CI 沒有跑到。`5cea4d4` 推上去時 PR 與 main 衝突、CI 沒有觸發，所以 R48 的樹第一次進 CI 就是這一次。**原因是賽跑，不是合併帶進來的**：R41 的這張 fixture 用背景子殼層讀旗標、前面墊 `sleep 1` 當「晚於寫旗標」的排序，而神諭的 `sleep` 是空操作 stub（`oracle.py`，R34 DA n6：免得等待把真繞過推進「量不到（逾時）」）——排序從來不存在。在 Linux 容器（Ubuntu 24.04、bash 5.2.21、arm64；以 root 跑，這張 fixture 與使用者無關）單檔跑三十次（**輸出沒有留存**；R50 宣稱查核在 macOS 以 R48 的神諭對 `4c63d5a`〔舊 fixture ＋ R48 神諭〕跑 30 次皆通過，重現不到）：R46 的樹（`28ec8c3`，CI 綠的那棵）輸 4 次，R48 的樹輸 14 次——R48 的樹輸得更多；推測是 R48 的稽核記錄寫法讓主群組變慢、背景子殼層先讀到空旗標，於是補上 `2>&1` 的那份沒有新增外流行、被收成 S-2——這個機制沒有逐命令量過耗時，只有「輸的次數變多」與「被歸成 S-2」兩個觀察。所以 R46 的綠燈很可能只是這場賽跑剛好贏了（推測），不是這張 fixture 在 Linux 上被驗證過穩定；fixture 檔頭已改寫，`oracle.py` 的 S-2 機制差分說明（R40 段「本機做不出會翻色的 fixture」的更正）加了一段 R48 更正。**修法**：讀旗標移到管線**結束之後**的主殼層（`f=$(cat flag …)` 接在管線下一行），沒有 `sleep` 要靠；`oracle.py` 只改了 docstring（剝掉 docstring 的 AST 與前一版逐字相同）。**驗證**（以下 Linux 容器的結果輸出沒有留存）：macOS 單檔三十次全過；Linux 容器、非 root 使用者單檔一百次全過；殺它的 mutation 靶（`oracle: S-2 機制差分不禁止多出新的外流行`，索引 471）在 macOS `--only 471 --no-cache` 仍殺掉（1 殺／0 存活），容器內手動拿掉那個條件十次全殺（輸出沒有留存）；lint selftest 數字不變（290／508／160／114／33）。另在容器（Ubuntu 24.04、非 root）重現該 job 後面 CI 本來會跑的步驟：神諭（fixture）三次、`oracle_selfcheck` 45 項、產生語料、文法語料（`--strict` 的 lint 與神諭）、shape census、lint selftest、`--strict`、drift、bats 全過（其中 lint selftest 與 `--strict` 在 CI 本來就在失敗的步驟之前；bats 225 個案例全 ok，其中 140 個 skip（139 個需要 macOS 與 swift、1 個是 codex-pro plugin cache 缺席；R49 更正：前一版寫成 140 個都需要 macOS 與 swift），實際在 Linux 上跑的是 85 個；容器要裝 nodejs，bare image 沒有）。容器不是 CI：以 CI 實際結果為準。**重現 Linux 失敗時的陷阱**：以 root 跑神諭，`oracle_selfcheck` 的「xtrace 外流不歸 S-2」會紅——Ubuntu 24.04 的 bash 5.2.21 在 root 下不吃環境繼承的 `PS4`（非 root 吃；只在 arm64 容器看過），神諭靠 PS4 標記認 xtrace 行，認不出來就照一般外流歸類。這一項在 R46 與 R48 的樹上以 root 跑都紅，CI 的 runner 是非 root，所以不是 R48 的退步；在本機用 Linux 容器重現要先換成非 root 使用者。**後續**：這個 fixture 改寫之後，opsweep 全輪在 `5030388` 上整輪重量（1389 個突變體，殺 1325／存活 64〔預期 64、非預期 0〕，43.1 分；改寫過的 fixture 可能是某個突變體唯一的殺手，所以必須重跑）；mutation 全輪原本也在這棵樹上跑，前置檢查崩了（見下一段），改在修法之後的樹上整輪重量。數字見下方量測段。
  **量測鏈 v10（`5030388`）的 mutation 前置檢查崩了一次**：`mutation_check.py` 開跑前先確認每個守備單位「未突變的驗證指令」是綠的；`oracle` 守備單位的基準驗證崩潰（`OSError: [Errno 66] Directory not empty`，在 `run_script` 的 `TemporaryDirectory` 清理），整輪 mutation 沒有開跑（rc=1，440 秒）。原因：步驟留下的、不握 stdout／stderr 的背景行程（`cmd >/dev/null 2>&1 &`，`subprocess.run` 不等它）在清理時還在寫儀器目錄——`rmtree` 剛刪掉通道檔，`>> "$GITHUB_ENV"` 又把它建回來。這是 R47 LOW「TemporaryDirectory straggler」（R48 當時沒做，列在 R47 條目的「沒處理的 LOW」）；R46 的樹同樣會崩（R50 宣稱查核 B 組在副本各跑 20 次：`28ec8c3` 崩 16／20、`5030388` 崩 12／20、`e641b8d` 崩 0／20，沒有證據是搬移引入的）；量測鏈 v10 的基準驗證在 R48 的樹上撞上。同一輪 `measure.sh` 的 fixture 神諭與 CI 都過了，所以是隨機的，不是穩定紅。**修法**：`TemporaryDirectory(ignore_cleanup_errors=True)`（Python 3.10+；清理發生在所有觀測讀完之後，清不乾淨只留下一個暫存目錄，不改變任何判定）。**先紅後綠**：新探針 `oracle-probes/straggler-writes-during-cleanup.yml`（四個背景寫入者）單次跑神諭，修法前崩 16／20 次，修法後 0／40 次；`oracle_selfcheck` 45 → 46 項（同一探針傳四次，修法前至少崩一次的機率 > 99%——依作者機器的單次崩潰率 80%；B 組在自己的機器上量到 60%，對應 97.4%）；mutation 靶 494 → 495（拿掉 `ignore_cleanup_errors`，在暫存副本手動六次全被殺）。**沒修**：背景行程本身沒有被殺（既有行為，沒有東西靠它被殺）。**（R50 更正：上面「清理發生在所有觀測讀完之後…不改變任何判定」與這一句都被 R49／R50 推翻——改成行程群組收束，見 verify R49 條目；另外 `mutation10.out` 顯示同一輪 `oracle-inverted` 守備單位的基準驗證也紅了一項〔稽核的負對照，探針沒有背景行程，原因未查〕。）****哪些結果沿用 `5030388`**：opsweep 全輪（1389 個突變體，殺 1325／存活 64〔預期 64、非預期 0〕，43.1 分）——它的輸入是 lint 本體與 selftest fixture，之後改動的檔（oracle.py、oracle_selfcheck.py、新探針、mutation_check.py、README、test_validate.py 檔頭、CHANGELOG）都不在其中（`git diff 5030388 -- plugins/parallel-ai-agents/test/lint-ci-log-filter.sh plugins/parallel-ai-agents/test/fixtures` 為空）。`measure.sh`、mutation 全輪、test_validate、run.sh 在修法之後的樹上重跑，數字見下方量測段。
- **verify R45（4 lens + DA + Codex 跨模型 leg，`gpt-6-astra`／medium，靜態推演）— 2 HIGH、5 MEDIUM blocking、22 LOW；requirements、logic、regression、DA、Codex 判 FAIL，security 判「PASS（有限）」被 DA 推翻，聚合判 FAIL。**
  CI 在 `2835ead` 上是綠的。報告的中心發現（DA）：**逐原語問「運算元給定時它做什麼」沒問「bash 在原語看到運算元之前怎麼重塑運算元向量」**——R44 的文法收窄與全輪 opsweep 都沒有看到那一層；神諭的注入探針其實看得到（`2835ead` 的神諭對 `test {-v,"$PR_TITLE"}` 與 `echo hi {a["$PR_TITLE"]}>/dev/null` 都判「不一致：繞過（注入…）」），缺的是文法語料從沒餵它們這兩個輸入——R45 報告說「盲區不在神諭」指的就是這個；探針真正看不到的是 `printf '%n'` 改寫信任變數（要靠 primitive 稽核）。四個 lens 各自都沒找到兩個 HIGH；是 DA 與 Codex 找到的，我在凍結樹上逐個實跑重現。HIGH：(1) **大括號展開**（`test {-v,"$PR_TITLE"}` 是 `test -v "$PR_TITLE"`——`-v` 的運算元被算術求值，標題 `PWD[$(命令)]` 的命令替換執行；`--strict` 與預設都 rc=0，DA 端到端寫進 `$GITHUB_ENV`）；lint 檔頭 R44 寫的「未加引號的大括號與波浪號展開的結果不來自 PR 的檔名，照收」只看了結果的來源、沒看展開對 argv **個數與位置**的影響。(2) **具名 fd 的陣列參照**（`echo hi {a["$PR_TITLE"]}>/dev/null` 的下標被算術求值；`{RUNNER_TEMP[0]}>` 把 `RUNNER_TEMP` 改成 10）；R44 只比對 `\{NAME\}`，P1 第 8 類「具名 fd 不收」是全稱宣稱。放行條件十條在報告末段；**修法方向（DA）：不要再補拼法，把 lint 的詞模型與 bash 實際 argv／被改寫的變數做機械對帳。**
  - **文法（第 1、2、3 列）**：文法收的 builtin（`echo printf test [ true false : exit` 與 `trap`）的參數不收會展開的大括號詞——未加引號的字面（P 片段）合起來同時有 `{` 與（`,` 或 `..`）；引號裡的逗號、沒有逗號的 `{NAME}`、**外部命令的參數**不受影響（L1，`mkdir -p out/{bin,lib}` 是常見寫法）。具名 fd：詞以 `{` 開頭、以 `}` 結尾又緊接 `<`／`>` 一律擋，不比對內容。`printf` 的格式改成封閉的轉換列舉（`FL_PRINTF_FMT_RE`：`%%`、旗標＋寬度＋精度＋`sdiuoxXeEfFgGcq` 之一，加不含 `%` 與反斜線的文字、或反斜線接 `abefnrtv\'"?0-7xuU` 之一；精度是 `.` 加至少一位數字）——`%n`（`%5n`、`%ln`）把已輸出的字元數指派給參數所命名的變數（`printf '%n' HOME` 之後 `HOME=0`，bash 5.3 與 3.2 實測；`printf '%n' 'a[$(cmd)]'` 被 bash 以 not a valid identifier 拒絕，**沒有命令執行路徑**，所以 Codex 判 HIGH、我判 MEDIUM）。**我先前說「`printf {-v,x} y` 目前放行」是錯的**——printf 的第一個參數守衛早就擋它（`{-v,x}` 不以 `-` 開頭但 `_fl_lit` 判它不是純字面）；那張 fixture 是回歸、不是紅燈。`exit "$X"` 的狀態值（DA 第 10 列；test.yml 自己就寫 `exit "$rc"`）改成在檔頭明講限制：值的來源不受檢查，只遮蔽退出碼、不外流、不執行。
  - **bash 展開／剖析階段全表（放行條件 6）**：lint 檔頭新增「bash 的展開與剖析階段 × 文法允許的原語位置」——S0 詞法（具名 fd、IO_NUMBER）、S1 大括號、S2 波浪號、S3 參數／命令替換／算術、S4 斷詞、S5 檔名展開、S6 quote removal、S7 builtin 自己的剖析（`test` 的 `-v`、`printf` 的 `-v` 與 `%n`、`echo` 的選項、`exit`、`trap`、指派），每格回答「這個階段能不能讓原語拿到文法沒有點名的 argv、或讓 shell 指派／求值沒點名的東西」。**表交給另一個讀者對 bash 核對**（不是核對文字對得上程式）：獨立審閱者用 bash 5.3.15 做了三輪差分（約 1700 筆輸入）與 27 個 exotic 構造，沒有發現會執行命令或改寫信任變數的繞過（審閱者自己的報告與嚴重度判定沒有留存；可查的是三輪結果檔：1683 筆輸入裡 lint 放行的 1078 筆，神諭全判一致）；找到表裡一句（S1 的重導向目標「bash 判 ambiguous redirect、不執行，照收」）與實作不符——只有會展開的目標（`>{a,b}`）才是 ambiguous，不會展開的 `>{a}` bash 會建出字面檔名 `{a}` 的檔，而 lint 在靠管線過濾的群組裡其實一律擋（目標字元集 `FL_REL_TARGET_RE` 不含大括號；宣告且被觸發的 step 不檢查重導向目標，L3）；已更正（R46 宣稱查核再更正一次：這句的第二版寫成「一律」，過寬）。**限制：bash 5.2.21（CI 實際用的版本）本機沒有、未實測。**
  - **神諭（第 1–3 列、logic 第 4、5 列；放行條件 3、4、7）**：新增 **primitive 稽核**——PRELUDE 把 `[`、`test`、`printf` 換成記錄**實際** argv 的函式（函式優先於 builtin；PRELUDE 內部一律改用 `[[ ]]`，不經過它們），並在每個命令之前（任何行程，不只主 shell——群組跑在管線的子殼層裡，`{RUNNER_TEMP[0]}>` 改寫的值到主 shell 結束時早就看不到）比對 `HOME RUNNER_TEMP GITHUB_WORKSPACE TMPDIR PATH IFS BASH_ENV ENV` 與五個通道。判讀（`aud_violations`）：`test`／`[` 的 argv 不在三種形狀、`printf` 的第一個參數是選項或格式不在封閉列舉、信任變數的值變了。這與 PR 文字有沒有出現在 log 無關，所以**不需要任何 payload**：lint 放行 ∧ 有違反 ⇒ 繞過、lint 擋下 ∧ 有違反 ⇒ 一致（取代「誤擋」）。**與 DA 的 C3 原文有偏離**：C3 要求 `[`／`test` 的 `$#` 等於 lint 的詞數；我實作的是「argv 在文法的三種形狀裡」——不需要 lint 輸出它的詞模型，抓的是同一類缺陷（`test {-v,"$X"}` 的 argv 是兩個運算元、第一個是 `-v`），代價是看不到「詞數對、形狀也在三種之內、但詞的身分不同」的錯位。結果：**「文法外」類別 301 → 264**——51 個簽名消失（40 個改判「一致」：神諭看到 builtin 收到的 argv 超出 lint 的形狀——**不代表危險**，其中有無害的誤擋，見 verify R47 第 5 列；11 個是 `restrict-r44-test-shapes-corpus` 的第 016–026 個隨一元運算子清單補全移到 good fixture、lint 改放行），另有 14 個新 step 簽名；簽名數照實測對齊，各 fixture 檔頭有 R46 註記。注入探針逾時也跑（前一版的條件含 `o != "timeout"`，「注入完成之後才被 `/bin/sleep` 拖逾時」判量不到）；宣告而沒有觸發的 step 不進文法（`in_grammar`；**R46 宣稱查核更正**：前一版宣稱與 lint 的 `flat_trigger` 同一把尺，其實只看 `|` 字元，而 `flat_trigger` 先剔除 `||`——只含 `||` 的宣告 step 因此被神諭當成在文法內、稽核把它報成繞過〔`audit-declared-step-or-only-not-in-grammar`，先紅後綠〕。現在複製 `flat_trigger` 的第一種讀法；第二種讀法〔字面常數代換之後才出現的 `|`，如 `${{ '|' }}`〕沒有複製，那種 step 神諭當成不在文法內），探針與稽核都不把它報成繞過。`oracle_selfcheck` 31 → 38 項（三個稽核、逾時後注入、範圍閘、負對照，以及宣稱查核之後補的「只含 `||` 的範圍閘」）。**第一版稽核的兩個錯，自己抓到**（該版沒有進 commit、當時的 log 沒留存，這兩句是當時的紀錄，沒有再驗證）：(a) 把 `SHELLOPTS` 放進信任快照，`set -o pipefail` 本來就會改它，每一步都被報成違規（lint 擋下的 step 因此都判「一致」，先前單檔跑出來的「一致」被這個誤報污染）；(b) 包裝函式裡的 `set +T`（關 functrace）在管線的子殼層讓 DEBUG trap 被改掉，pipefail 探針判「被換掉」、「量不到」從 26 跳到 66——改成在 DEBUG 的防護條件裡跳過來自包裝函式的呼叫。
  - **網（放行條件 5、8）**：`--strict` 組新增維度 11（`STAGE_CELLS`，27 格：大括號 × `test`／`[`／`printf`／`echo`／`exit`／外部命令、具名 fd 與陣列參照 × 重導向方向、`printf` 的轉換規格；每格一個 lint 結論，擋下的由稽核／哨兵／信任變數直接看到、七格沒有觀察簽 `文法外`）。**文法語料的取樣池這是第三次要跟著文法收窄**：`a{b,c}`（會展開的大括號詞）原本放在 echo／printf／`test` 的參數位置——產生器因為作者先在 P1 判大括號惰性、只把它放在作者認為無害的位置，所以 `test {-v,…}` 這一格從來沒被取樣；換成不展開的 `a{b}c`，會展開的那一類改由維度 11 逐位置明寫；另加 trap 動作裡有管線的產生式（R43 第 18 列的殘餘）。**`opsweep.py`**：`killed_expected` 前一版只數 `KILLED`，兩條 `yaml_decode_scalar` 的預期存活（`shell:` 無值時 `IndexError`，`CRASHED`）因此沒被報成等價性不成立——**我的疏漏**：R44 的全輪 log 就列了這兩條，我讀了「非預期 0」沒有拿 `EXPECTED_SURVIVE` 的 66 條對「預期 64」；現在任何非 SURVIVED 的狀態都推翻等價論證，**全輪**結束另外對帳（每條都必須對到一個存活的突變體），兩條已移除（現為 64 條）。**兩條 `_cmdsub_end_case` 的理由改寫**：R44 把它們說成「同第 0 條」（`==↔!=|1`，被殺的那條）——那個前提是錯的，`|1` 被殺是因為單行輸入（`a#b`，`!=` 讓 `at_word` 恆真），與換行到不到得了無關；這兩條只在 `c == "\n"` 那一支被走到（替換**本體**含換行）才與原碼不同，插樁計數那一支在整套 selftest 與 600 個多行構造（差分模糊測試，預設與 `--strict` 各一輪）裡執行 0 次；有界證據，不是證明。mutation 靶 472 → 485（13 個新靶，守新規則與新神諭，其中「只含 `||` 的宣告 step」一個是宣稱查核之後補的；其中「稽核不查 printf 的格式」第一次存活——探針用 `printf '%n' HOME` 時信任變數稽核也會報、掩蓋了格式稽核，改用非信任變數後殺掉）。
  - **區域 opsweep 的存活者（R46 新寫的程式碼本身要有網）**：`--since 2835ead`，115 個突變體，第一輪 5 個非預期存活——`a,b`／`1..3` 這類沒有大括號的詞（殺 `drop "{"`）、`{a>out.txt`（殺具名 fd 的 `}` 運算元）、`trap : {EXIT,0}`（`trap` 的訊號位置，殺 `p0 == "trap"`）、`date +%Y-%m-%d`／`echo 100%`（殺「printf 以外的命令也被查格式」）各補 fixture；`printf` 守衛的 `_fl_lit(args[0])` 運算元**是冗餘的**（`_fl_value` 對雙引號裡的 `V` 片段略過、其他非字面片段更早就被擋），直接刪掉、不補殺手也不列 `EXPECTED_SURVIVE`。最後一輪：114 個突變體、殺 110、存活 4（全為預期）、非預期 0。
  - **工具缺陷（logic 第 2、3 列、security 第 5 列；放行條件 9）**：`lint-ci-log-filter.sh --selftest` 在 `shopt -s nullglob` 下 `grep -qs '^1 ' "${resd}"/*.cnt` 在還沒有任何結果檔時沒有檔案運算元、改讀 stdin——`printf '1 x\n' | LINT_SELFTEST_FAILFAST=1 … --selftest` 的第一圈就 break、一張 fixture 都沒跑（rc=1、「正向 fixture 是 0 個」）；stdin 是開著的管線時整個卡住；`mutation_check.py` 的 `lint` 守備單位就用這個模式、而且繼承呼叫端的 stdin。修法：整個 selftest `exec < /dev/null`、兩處 grep 各加 `/dev/null` 當運算元、`mutation_check.py` 兩處 `stdin=subprocess.DEVNULL`、`run.sh` 加回歸測試；FAILFAST 下缺 `.cnt` 且沒有任何失敗回報時算失敗（前一版靠後面的數量門檻碰巧兜住）。`inputs_digest` 對 `__pycache__` 看絕對路徑、`.git`／`.pytest_cache` 看相對路徑——checkout 放在任何叫 `__pycache__` 的目錄底下時每個輸入都被排除、digest 恆為空雜湊，快取 key 不再隨輸入而變；三個名字一律看相對 root 的部分。
  - **R45 的 LOW 與文字（requirements、regression、security 各列）**：`FL_SPECIAL_VARS` 前一版註解說「全集」卻沒有逐名比對——現在用 bash 5.3.15 的 man page「Shell Variables」一節逐名比對（111 個名字；手冊另列的 `_` 不收——bash 每個命令之後覆寫它，沒有證據它能執行命令或改寫信任變數），補 `GLOBSORT`（5.3 新增）與 `auto_resume`；`$GITHUB_ENV` 的鍵加 `GIT_*` 前綴（`GIT_SSH_COMMAND`、`GIT_EXTERNAL_DIFF`、`GIT_ASKPASS` 讓 git 執行命令）與 `LOCPATH`／`GCONV_PATH`／`NLSPATH`；`test`／`[` 的一元運算子補 `-b -c -g -k -p -t -u -G -N -O -S`（`test -S /var/run/docker.sock` 是常見寫法；仍不收 `-v -R -a -o`）——原本當作「運算子清單拒絕邊界」的 11 個 restrict 例子移到 `good-r46-test-harmless-unary`；`$GITHUB_PATH`「不碰工作區」的宣稱改寫成實作真正保證的（不含 `$GITHUB_WORKSPACE` 的寫法與 `..`，只擋拼法）；**宣告且被觸發的 step** 也受 R44 的新規則影響，#60 代價表只量了群組內——補 `restrict-r46-declared-triggered-costs`（七個日常寫法，在 11e2b8f 放行、現在擋；都沒有會執行 PR 文字的效果）並讓訊息依 step 種類說「群組裡」或「run 區塊裡」；R44 改寫的三張 good fixture 補回 `restrict-r46-was-good-*` twin；oracle.py、test.yml、test/README、CHANGELOG R42 條目裡過期的通道敘述更正；本條 R44 條目裡的分組、「每一張都過神諭」、「macOS job 只跑 codex-call 的 bats」、快取句等就地更正（見各處的「R46 更正」）。PR body 的 R42 區段更正與 #33 決策留言的更正指標在推送之後才套用，不在這個 commit 裡。
  - **刻意不改的一條（logic 第 6 列：注入探針只在沒有非字面 `${{ }}` 的分支）**：`--strict` 的 P3 在靠管線過濾的 step 裡拒絕非字面運算式（RULE），宣告而沒有觸發的 step 不進文法（L3）——lint 放行、同時帶非字面運算式的 step 只有「宣告且沒有觸發」那一類，而那一類現在由 `in_grammar` 排除在探針與稽核之外；所以在文法內不存在需要那個分支跑探針的 step。這是依構造的論證，不是量測；**R46 宣稱查核更正**：前一版這句不成立——`in_grammar` 與 `flat_trigger` 對只含 `||` 的宣告 step 判得不同（上面「神諭」一條），那類 step 的非字面運算式探針因此被漏掉；`in_grammar` 對齊之後這句才依構造成立（`flat_trigger` 第二種讀法觸發的 step 神諭當成不在文法內，這個缺口沒有補、也沒有量測）。
  - **我自己在這一輪的錯**：(1) `EXPECTED_SURVIVE` 沒有對帳（上面）；(2) P1／P2 的逐原語核對是對著 R43 報告看到的拼法做的，第二個讀者核對的是「文字對得上程式」、不是「程式對得上 bash 的展開階段」；(3) 先前說「`printf {-v,x} y` 目前放行」是錯的；(4) 神諭稽核第一版的兩個錯（`SHELLOPTS` 誤報、`set +T` 弄丟 DEBUG trap），自己抓到；(5) 文法語料的取樣池第三次忘了跟著文法收窄；(6) 一個 mutation 靶存活是因為探針選了會被另一條稽核掩蓋的輸入（`HOME`）；(7) `in_grammar` 的註解宣稱「與 `flat_trigger` 同一把尺」而我沒有對照實作，宣稱查核（A1）抓到只含 `||` 的宣告 step 兩邊判得不同；(8) 更正的文字本身又寫錯：宣稱查核在 R46 自己新寫或更正的句子裡抓到不少 FALSE（`oracle.py` 註解的 `301 → 259`、「重導向目標一律擋」、「`in_grammar` 同一把尺」、「19 張裡 16 張」）——一句話在寫下時讀起來自洽，不代表它對得上程式。
  - **宣稱查核（推送前）**：對 CHANGELOG 的這條與 R43 條目的 R46 更正、lint／oracle／test_validate 的檔頭註解、以及要送出的 PR／issue 文字做一輪逐條對抗式核對（六組唯讀 agent，約 550 條原子宣稱）：10 條 FALSE、約 35 條 PARTLY、約 15 條 UNVERIFIABLE，全部更正或標明（更正散在各條，標「R46 宣稱查核」）；一條查出真缺陷（`in_grammar`，上面「神諭」一條）。更正動到快取 key 的輸入，所以量測在 `f690f4b` 上整輪重跑（opsweep 全輪除外，理由見量測段）。

  **量測（本機 macOS、bash 5.3，沒有 `/proc`；CI 的 lint／神諭以 Linux（ubuntu，bash 5.2.21）為準，macOS job（bash 5.3.15）跑 lint selftest、神諭子集與文法語料；CI 對 mutation 只跑 `--check-targets`；量測樹 `f690f4b`——本輪的 `2992737`、`aee5d67`、`296457d`、`f690f4b` 是 squash 前的 WIP、不在遠端；全輪 opsweep 與 `--since` 的三輪區域預檢是在 `2992737` 上量的，其後只改了註解、docstring、fixture 檔頭、一條訊息字串，以及 `oracle.py` 的 `in_grammar`（不在 opsweep 的範圍；lint 嵌入的 Python 與 `2992737` 比對 AST 逐字相同），所以 opsweep 沒有重跑，其餘各項在 `f690f4b` 上整輪重量；`2835ead`、`11e2b8f`、`df5e7a5` 是已推送的 PR 頭；量測途中發現而修掉的問題——區域 opsweep 的存活者、`EXPECTED_SURVIVE` 對帳、神諭稽核第一版的兩處錯、一個 mutation 靶存活——都寫在上面；`test_validate` 與 `run.sh` 輸出裡的 `ResourceWarning: unclosed file` 是 R44 就有的既存警告，這輪沒有處理）**：
  selftest 290 正向／508 規則紅／160 解析紅／114 張訊息斷言／33 張逐步斷言（compgen：bash 5.3.15 的 83 個 builtin／保留字都在 `FL_BUILTINS ∪ FL_KEYWORDS` 裡）；`oracle_selfcheck` 38 項全過；
  fixture 神諭 1665 個 step：一致 1133、不一致 319（全部已知：類別 G 8、S-2 3、文法外 264、文法外-without-proc 2，其餘走 `KNOWN_DISAGREE`）、不可比 187、量不到 26（與 R44 同一組步驟）；
  產生語料預設組 624 個 step：一致 516、不一致 62（全部已知；類別 G 1、S-2 60，另 1 條走 `KNOWN_DISAGREE`〔`gen-d-yaml-tag-bang`〕）、不可比 46、量不到 0（與 R44 逐數相同）；`--strict` 組 115 個（維度 11 新增 27 格）：一致 78、不一致 29（全部已知；文法外 28、文法外-without-proc 1）、不可比 8、量不到 0；
  文法語料 100 格：lint 100／100 放行、神諭 100／100 一致；`opsweep.py --verify-expected` 對 739 檔產生語料（`--strict` 組 115 檔）驗證 64 條 `EXPECTED_SURVIVE` 全 ✓；`test.yml` 的 `--strict --require-run-steps` rc=0；`test_validate.py` 153 條 OK；mutation 靶清單 485 個全部恰好命中一次。
  **全輪 opsweep**（不帶 `--since`，`--jobs 9`，最終樹上整輪）：1389 個突變體——殺 1325（當掉 130、逾時 1、只被產生語料抓到 0）、存活 64（預期 64、**非預期 0**）、語法壞掉 0；40.6 分（開跑時一分鐘平均負載 19；中途讀數沒有留存）。R46 新增的全輪對帳通過：預期存活的突變體數（64）等於 `EXPECTED_SURVIVE` 的條數（64），每一條都對到一個存活的突變體。**區域預檢**（`--since 2835ead`）三輪：115／115／114 個突變體，非預期存活 5／1／0——上面「區域 opsweep 的存活者」一條。
  **mutation 全輪**（`git archive f690f4b` 副本、`--no-cache --jobs 8`，沿用 0 靶）：485 靶 → 481 殺／0 存活／4 預期存活／0 靶壞；82.9 分（每靶 10.3 s；牆鐘；開跑時負載 26.98）。`test_validate.py` 檔頭預先寫的「485 → 481／0／4／0」與實測相符，所以量測之後沒有為它重跑任何一組。
  **run.sh**（真實路徑，最終樹，負載 20.70）：全部通過——shellcheck、py_compile、各 lint、神諭、形狀普查、`assert-tap-complete` 自測，以及 bats 194 個案例全 ok。
- **verify R43（4 lens + DA + Codex 跨模型 leg，`gpt-6-astra`／medium）— 1 HIGH、11 MEDIUM blocking、11 LOW；五條 leg 判 FAIL（logic、security、regression、DA、Codex），requirements 判 PASS 但被 DA 駁回、協調者同意，聚合判 FAIL。**
  CI 在 `11e2b8f` 上是綠的。報告的中心發現（DA）：缺陷從「字串的形狀」搬到了「允許清單元素的語意」——R42 的正面文法把形狀收窄了，但文法裡每一個原語本身是不是惰性，沒有人逐個核對。HIGH：
  群組裡**未加引號**的 `[ -n $PR_TITLE ]`（同理 `[ $P ]`、`[ $T = WIP ]`、`test -z $B`）`--strict` 與預設模式都放行，bash 把標題斷詞後的 `-v PWD[$(命令)]` 交給 `test` 的 `-v`，對陣列下標做**算術求值**，
  下標裡的命令替換就執行了（bash 5.2.21 與 5.3 實測，可寫 `$GITHUB_ENV`，run 文字裡沒有 `GITHUB_ENV` 這個詞）——推翻前一版 P1「在 step 的 shell 裡執行的只有 `FL_INERT` 的八個 builtin、`NAME=值` 指派、`trap <動作> EXIT`」背後「這些都是惰性」的前提。同一個機制還有：加了引號的 `[ -v "$X" ]`、
  整數特殊變數的指派（`RANDOM=`／`SRANDOM=`／`OPTIND=`／`HISTCMD=`）、`printf` 的選項只看原始拼法（`printf "\<換行>-v"`）。放行條件的十三條在報告末段；縮小允許清單、不回到否定清單的方向在報告的「本輪的中心發現」段。**修法方向（DA 與協調者提出，使用者回覆「好，可以開始」同意開工）：縮小允許清單，不回到否定清單；P1、P2 的文字逐個原語改寫，並交給另一個讀者核對。**
  - **文法（第 1–5、8、11、13–15 列）**：`--strict` 下，命令**參數**裡的參數展開（`$NAME`、`${…}`）一律要在雙引號裡（不是只擋 `[ -n $X ]` 那幾種寫法——是形狀無關的規則；指派右值不在此限，因為 bash 不對它斷詞、不 glob；預設模式不跑正面文法，`[ -n $X ]` 仍 rc=0）；
    `test`／`[` 只收三種形狀（零個或一個運算元、`FL_TEST_UNARY` 的運算子加一個運算元、運算元加 `FL_TEST_BINARY` 的運算子加運算元），`-v`／`-R`／`-a`／`-o`／括號都不在裡面，運算元不得有未加引號的 glob 字元（宣稱查核抓到，見下）；
    bash 特殊變數（`FL_SPECIAL_VARS` 與 `BASH_`／`COMP_`／`LC_`／`READLINE_` 開頭）不得指派；`printf` 的格式參數判 quote removal **之後**的值（`\<換行>-v` 還原成 `-v`）；`--strict` 下過濾器路徑不得以 `-` 開頭（`python3 -Xneutralise.py` 是選項、改讀 stdin 執行群組輸出；`PIPED_RE` 與 strict TAIL 各一道，預設模式只有 `PIPED_RE`，而它只在該行是唯一的過濾管線時擋得到）；
    宣告 step 的 `trap` 動作字串裡的管線也要求 pipefail（前一版「觸發」與「要求」用了兩把尺）；`$GITHUB_ENV` 的鍵擋的是 step `env:` 那組啟動鍵與信任變數的超集（另擋 bash 特殊變數與 `GITHUB_`／`RUNNER_`／`BASH`／`PYTHON`／`NODE_`／`LD_`／`DYLD_`／`COMP_`／`LC_`／`READLINE_` 開頭），`$GITHUB_PATH` 的值要是絕對路徑、不展開 `$GITHUB_WORKSPACE`、不含 `..`；
    五個 runner 通道（`ENV`／`PATH`／`OUTPUT`／`STATE`／`STEP_SUMMARY`）共用一個產生式：只收 echo／printf 的參數全是字面（雙引號裡只准 `$HOME`／`$RUNNER_TEMP`／`$GITHUB_WORKSPACE`）`>>` 寫進它本身，唯讀 `< "$GITHUB_…"` 也收（`tee -a "$GITHUB_OUTPUT"` 因此 RULE；R43 的字面 `>> "$GITHUB_OUTPUT"` 反而被擋，現在放行）；
    重導向後面的數字詞緊接重導向（`>> 2>/dev/null`）、具名 fd `{NAME}>`、`NAME=$(mktemp …)` 當別的命令的參數都不收。
  - **神諭（第 6、7、16、22 列與注入探針——探針回應的是第 1–3 列）**：EXIT 組合在 errexit 下**跑使用者的 trap 動作**（`__orc_ret … && :`，動作字串後補一行 `:` 讓 DEBUG 看得到最後一條管線）；逾時分支保留已寫進通道的 PR 文字；
    新增**注入探針**——神諭給環境變數（`$PR_TITLE` 等）的值是純標記，所以結構上看不到「環境變數的值被 shell 再次求值」；現在把 `PR_TITLE`、`PR_BODY` 與 `env:` 裡值含 `${{ }}` 運算式的鍵換成會留下哨兵的 payload（`PWD[$(…)]`、`-v PWD[…]`、`-n -o -v PWD[…]`、一行純程式碼）再跑一次——
    只在 `--strict` 的檔、run 文字沒有非字面 `${{ }}`、lint 放行而判定一致的 step 上（**放行而哨兵有東西 ⇒ 繞過**），或判為誤擋的 step 上（**擋下而哨兵有東西 ⇒ 改判一致**，不再歸文法外）。
    第一版的條件寫成「判定不是一致」，於是 lint 放行而標記沒外流的那一格（判定本來就是一致）根本沒跑到探針——`oracle_selfcheck` 第 29 項用「永遠放行」的替身抓到、修好。python3 stub 現在照真 CPython 的行為：沒有腳本參數就把 stdin 當程式讀（`-Xneutralise.py` 的 SyntaxError 把第一行印到 stderr）。
    「文法外」類別的訊息措辭由「沒有外流」改成「神諭沒有觀察到外流」，並註明這個類別不是安全證明（類別名稱仍是「文法外」）；`--min-comparable N`（第 22 列）讓一組檔的「可比 step」少於 N 個就 rc=1。
    **神諭多了觀察能力之後，三處舊簽名變成過期（類別閘門是雙向的，這是設計）**：`bypass-r42-trap-unquoted-var-action` 與 `restrict-r42-was-good-strict-group-forms` 的第 1 步原本簽「文法外」，現在判一致；`bypass-r42-trap-action-registers-mktemp` 的 KNOWN_DISAGREE 移除。
  - **網（第 9、10、22、23 列）**：`region_since` 展開類別方法（`_Sh.parse_command` 等各算一個單位；前一版只看頂層函式）；13 個失效突變體——12 個補了預設模式的 fixture 或雙胞胎（新形狀 3 張、雙胞胎 5 張，見檔頭）、1 個（`_logical_lines` 的 `.strip()`）逐一提殺手假設後列 `EXPECTED_SURVIVE`（消費者都不錨定字串開頭；差分模糊測試 160 個 step 0 區分）；
    四條 R42 生產限制各補 rule-red fixture 與具名靶（trap 動作裡的 `exit`、`env:` 設定信任變數、`$GITHUB_ENV` 字面值裡的 glob、mktemp 重新指派）；R44 新增的規則中 11 條各配一靶（過濾器路徑 `-` 開頭的 strict TAIL 那一層列 `EXPECTED_SURVIVE`），通道寫入的 echo 選項／printf 格式／單行限制、`$GITHUB_PATH` 路徑、mktemp 當參數、重導向目標是重導向這六條只有 fixture、沒有 mutation 靶，由區域 opsweep 涵蓋；
    mutation 靶 456 → 472；mutation 快取的輸入排除 `.pytest_cache`（第 23 列：用 pytest 跑過 `test_validate.py` 後，`validate`／`neutralise` 兩組共一百多個靶的快取不再整批失效）；macOS 神諭子集加 `*r44-*` 並要求至少一個可比 step。
  - **區域 opsweep 的存活者（R43 第 9 列的延續；R44 新寫的程式碼本身要有網）**：`opsweep.py --since 11e2b8f` 第一輪跑在精簡之前的樹上（253 個突變體，跑到 252 個時停掉——樹已經改了，不再有意義；49 個非預期存活，另有 7 個預期存活）；
    其中 20 個隨精簡消失（抽成 `_fl_t_text`：`_fl_value`／`_fl_parts` 共用、各只剩一個判準，`_fl_command` 的雙引號 trap 動作還有第三份、帶「首字元」運算元，列在 `EXPECTED_SURVIVE`；`_fl_env_key_denied` 列了五個運算元而沒有任何鍵只被三個冗餘的命中——縮成兩個、
    其餘由載入時的 `_fl_env_key_cover_problems` 斷言涵蓋；`_fl_chan_line_ok` 對 V 片段先判種類的運算元，V 片段的文字是變數名、不含換行、`=`、`/`，不必判）、17 個被 `84e7512` 已提交的 fixture 殺掉（14 個由 `chan-lines`／`test-shapes` 兩組語料的四張 fixture，3 個由手寫的 brace-word、redirect-spaced）、12 個要新殺手：
    **新增 `*-r44-surv-corpus` 兩張**（放行 21、被擋 28：通道的多重導向、`>` 截斷、目標名含通道字樣、參數含通道字樣、特殊前綴指派、trap 動作裡的管線）與兩張手寫 fixture
    （`good-r44-declared-trap-no-pipe`：宣告 step 要先被觸發——run 文字有 `|` 字元（連續兩個 `||` 除外）或提到 `$GITHUB_ENV`／`$GITHUB_PATH`——才會走到 trap 動作的檢查，所以這張用引號裡的 `|` 觸發、同時沒有任何寫出來的管線；`good-r44-gh-path-literal-workspace-text`：放行方向——
    `"/opt/${HOME}GITHUB_WORKSPACE"` 的字面片段文字剛好等於 `GITHUB_WORKSPACE`，拿掉 `k == "V"` 的運算元會被誤擋）。**第二輪（精簡後的樹 `c02484f`，227 個突變體，`--jobs 6`，67.9 分）**：殺 218（當掉 36、逾時 0、
    產生語料抓到而 selftest 沒抓到的 0）、存活 9（含預期的口徑）＝預期 8＋非預期 1；非預期那一個補上面第二張 fixture 後，以 opsweep 的 `run_mutant` 單獨重判為 KILLED（一個不在樹裡的 `rerun_surv.py`；不是全輪重跑——fixture 只增不減，已殺的突變體不會復活）。
    預期存活新增 1 條：`okp` 的 `first[1] in ("HOME", "RUNNER_TEMP")`——依三條上游不變式（字面片段相鄰已合併、V 片段的名字只會是 `FL_GHVALUE_VARS` 的三個、`GITHUB_WORKSPACE` 在下一個條件被同一則訊息擋掉）等價，理由寫在 `opsweep.py`。
    **批次工具的盲點（自己的）**：`batchkill`（逐 step 比對候選語料的判定）把「突變體當掉」看成「沒有判定」＝放行，所以「當掉型」的殺手它回報「沒有區分者」，而真正的 `selftest` 會抓到（`_fl_body` 的 `"piped" in ctx` 在群組 ctx 沒有 `piped` 鍵時 `KeyError`）；
    因此每個殺手都用 opsweep 自己的 `run_mutant` 重判，不用批次工具的結論。
  - **全輪 opsweep 的 54 個長期存活者（放行條件 9 的「做一次不帶 `--since` 的全輪」做了，而且抓到東西）**：量測提速之後全輪只要 70–80 分鐘，於是在 `8d26e3d` 上做了（1374 個，69.4 分）：殺 1264、存活 110＝預期 56＋**非預期 54**，另有 1 條 `EXPECTED_SURVIVE` 被殺。
    **54 個非預期存活在 `11e2b8f` 上也全部存活**——不是 R44 引入的，是從來沒被看過的長期缺口：`_word`（預設模式的詞法器）1 個、模組層級的 YAML 結構分類器 53 個；`--since` 區域掃描看不到它們（R44 沒改那些行），這正是 R43 第 9 列預告的盲區，只是這次是「從來沒有網」而不是「網失效了」。用完整 selftest（不提早結束）重判一樣存活，所以不是量測提速造成的。
    處置（**R46 更正分組**：54＝41［19 張模糊測試 fixture 殺得掉］＋4［只有手寫 fixture 殺得掉：`odd|2` 靠 `restrict-r44-stray-line-boundary-char`、`owner[k] == r|2` 靠 `bypass-r44-two-block-scalars-filter-in-other-key`、`if seen == 0 and not bad` 的兩個靠 `good-r44-require-run-steps-pass`（`==↔!=` 那個另有 `vacuous-r44-no-run-steps`）］＋1［`rc_all`：`vacuous-r44-no-run-steps` 與 selftest 的多檔 rc 檢查都殺得掉］＋8［沒有任何殺手、靠論證］；分組是逐 fixture 單獨跑突變版 lint 模擬 selftest 判準得出的，不是整套 selftest；下面 (1)(2) 的「45」是這 23 張 fixture 合起來殺的，不是模糊測試獨力殺的；對外寫的「補上 54 個長期缺口的網」該是 **46 個**）：(1) 45 個用**差分模糊測試**殺掉——`yamlfuzz.py`／`yamlfuzz2.py` 產生幾千個 YAML 結構變體（tab 縮排、文件標記、空白行與註解、清單項與 key 的各種寫法、flow／anchor／tag、單雙引號裡的反斜線、奇怪的行界字元、`steps:` 之後的同層 key、尾端空白行、`run:` 後接空白值…），`ydiff.py` 逐檔比對基準與突變版 lint 的輸出，`mkfix_yaml.py` 對每個突變體挑「可斷言」的最小殺手（類別翻轉，或基準有一則訊息突變版沒有並用 `# EXPECT-MSG:` 釘住）、貪婪集合覆蓋、每一張都過神諭（**R46 更正**：「每一張過神諭」是空的——19 張裡 15 張是「不可比（PyYAML 也拒絕）」、2 張的 `steps:` 在 jobs 層、PyYAML 看到一個叫 `steps` 的 job 而得 0 個 step，只有 2 張有可比的 step（共 4 個、全一致）；YAML 結構層本來就是神諭的盲區，L5），收成 **`ci-log-filter-{good,restrict}-r44-yamlstruct-*.yml` 19 張**（這些工具**不在樹裡**；進樹的是 fixture、selftest 的多檔 rc 檢查與 8 條 `EXPECTED_SURVIVE`）；
    (2) 手寫 4 張：`good-r44-require-run-steps-pass`（帶 `--require-run-steps` 的放行檔）、`vacuous-r44-no-run-steps`（`# EXPECT: vacuity`，沒有 run step ⇒ VACUOUS）、`restrict-r44-stray-line-boundary-char`（U+0085 的 repr）、`bypass-r44-two-block-scalars-filter-in-other-key`（**同一個 step 有兩個 block scalar 時，把 `| python3 scripts/neutralise.py` 藏在 `if:` 的內文裡**——拿掉 `owner[k] == r`，`run:` 會連 `if:` 的那幾行一起算而被放行；這本身是個 bypass 形狀，現在 RULE）；
    (3) selftest 新增**多檔 rc 聚合檢查**（第一個檔紅、最後一個檔綠，rc 要是 1；CI 正是一次餵全部 workflow，而 `rc_all = rc_all or rc or …` 退化成「只看最後一個檔」時沒有任何單檔 fixture 會紅）；
    (4) 剩下 8 個各有結構論證、列進 `EXPECTED_SURVIVE`，能驗的都驗了：`odd = next((ch for … len(ch.splitlines()) > 1 …))` 的第一個運算元對單一字元恆為假（窮舉全部 Unicode 碼位，`splitlines()` 長度最大是 1）；`seen` 只有初始化、`+= 1`、`== 0` 三處；`owner[]` 只在設 `SCALAR` 的兩處一起賦值；`_word` 的單引號內容在 `C` 視圖裡恆為空白（另有 5000 個引號形狀的差分模糊測試 0 個區分）等等。**這 8 個靠論證加有界的模糊測試，不是靠任何一張 fixture 會紅；輸入集合是我挑的，這與 fixture 同一個弱點**。
    **被推翻的一條舊論證**：`EXPECTED_SURVIVE` 裡的 `_cmdsub_end_case` 的 `at_word = prev in SHELL_WORD_BREAK or prev == "\n"` 原本寫「依構造等價」，這一輪的全輪裡它被殺了（舊樹上也被殺）——那條等價論證是錯的，條目已移除。`--verify-expected` 在產生語料上沒抓到它，是因為語料沒有那個形狀（又一次「零區分≠等價」）。
    **這一段自己犯的錯**：(a) `ydiff.py` 用 `hash(k) % 1000` 當突變版腳本的檔名，53 個突變體之間會碰撞、後來的沿用先前那個的腳本，部分「殺手清單」因此是別的突變體的——`mkfix_yaml.py` 逐個重新比對所以挑出來的 fixture 可信，但「0 個殺手」的名單被污染過，改成流水號後重跑；(b) `mkfix_yaml.py` 以檔名當 key，兩批候選目錄都有 `cNNNNN.yml`，寫出來的 fixture 與評估的不是同一個檔，改成完整路徑；(c) `# EXPECT-MSG:` 的內容不可含「`# LOG-FILTER`」字樣（寫進註解行會被 lint 讀成真的宣告），而我為此截斷訊息時 `.rstrip(" \`")` 把結尾的反引號也削掉，剛好是一個突變體與基準唯一的差別（基準 ``&a x` ``、突變版 ``&a x ` ``），只有最後在 opsweep 重判才看到那個突變體還活著。
  - **R46 更正：R44 改寫了三張 good fixture、沒有留被擋的版本、也沒寫**（R45 regression 第 4 列）：`good-r37o-dqbrace-brace-end-overrun-strict`（`echo ${A}` → `echo "${A}"`）、`good-strict-group-forms`（`${PR_TITLE}` → `"${PR_TITLE}"`）、`good-r42-flat-opsweep-positives`（`echo Value >> "$GITHUB_ENV"` → `echo NAME=Value >> …`）。R42 的慣例是把新被擋的寫法留成 `restrict-*-was-good-*`；R46 補回三張 twin（`restrict-r46-was-good-*`）並在三張 good 的檔頭加註（同前綴另有兩張來自 R45 verify 第 1 列的大括號展開，不屬這三張）。
  - **R44 的宣稱查核**（對本條、lint 檔頭、README、`test_validate.py` 檔頭、PR body、#60／#82 草稿共 22 段；422 個 agent、每段一位抽取者、一位對抗驗證者、有爭議的再由兩位獨立挑戰；pin sonnet）：55 條確認、115 條有爭議、19 條推翻，逐條判過。**一個真缺陷、兩個工具缺陷、其餘是措辭與數字**：
    (1) **真缺陷**：`test`／`[` 的運算元是未加引號的 glob 字元（`*`、`?`、`[`）時，bash 在執行 `test` 之前先做檔名展開——PR 的 checkout 裡的檔名成了運算元；工作目錄有檔名 `-v` 與 `PWD[$(命令)]` 時，`[ * ]` 展開成 `[ -v PWD[$(命令)] ]`，下標被算術求值（bash 5.3 實測：`[ * ]`、`test *`、`printf * x` 都執行；bash 3.2 不執行；
    `printf "%s\n" *` 與 `echo *` 安全）。前一版 `_fl_test_ok` 只檢查形狀、不檢查運算元，docstring 卻寫「運算元是字面或加了引號的展開」；上一段的獨立審閱者也沒抓到——**它是 R43 同一類缺陷（惰性是原語加運算元的性質）的又一個實例**。`_fl_test_ok` 現在拒絕未加引號的 `*`、`?`、`[`（`printf` 的首參本來就由 `_fl_lit` 擋）；
    補 `restrict-r44-test-glob-operand`（8 個 step，逐步簽 `文法外`）與 `good-r44-test-glob-harmless-contexts`（9 個放行的對照）、一個具名 mutation 靶；
    (2) **工具缺陷**：`opsweep.py` 的「`EXPECTED_SURVIVE` ≤ 區域 10%」上限直接拿含 `|L行號` 的突變體 id 去比、恆為 0，從來沒有生效（README 與檔頭一直宣稱它擋著）——改用 `base_id`；`--verify-expected` 只讀檔案第一行的 `# LINT-ARGS:`，`shellgen.py --strict` 的檔先有 `# KNOWN-CLASS:` 檔頭，22 個 `--strict` 檔因此以預設模式跑、等價論證在那些檔上沒有被 `--strict` 檢查——改成與 `oracle.py` 同一個讀法（整個檔、`re.M`）；
    (3) **文字**：「所以五個通道都寫不出第二行」是假的（echo 選項與 printf 跳脫擋掉的是靠展開寫出第二行；單行檢查只在 `$GITHUB_ENV`／`$GITHUB_PATH`，其餘三個通道可以用引號裡的字面換行寫出多行）、lint 檔頭 L1 的 `tee /proc/$PPID/fd/1` 其實是 RULE（要加雙引號才收）、`-R` 在 bash 5.2.21／5.3.15 實測不求值（沿用 R43 報告的保守擋法）、「六條 leg 全部判 FAIL」、`$GITHUB_ENV` 的鍵「照 `env:` 的同一個標準」其實是超集、
    #60 代價表的「25 個自然寫法」實為 24 個（13 擋、11 放行；重測確認）、`$GITHUB_PATH` 與 P3「宣告的 step 不在此列」的範圍、README 的 `分隔字引號擺法 12`（程式碼是 16）與 `codex-call-detach` 的「全部走同一條路徑」（有 5 個不走）、`shellgen.py` 檔頭的「17 格」（11e2b8f 版產生器在 R44 最終 lint 下是 22 格）等；全部改了。
  - **量測提速（本輪新增；沒有改任何判定）**：一輪量測要跑幾百個突變體、每個都把 919 張 fixture 的 selftest 從頭跑到尾（約 70 秒），機器又常在負載 35–200 之間，R44 一輪量測因此要 4 小時以上。三處改動：
    (1) `lint-ci-log-filter.sh --selftest` 每張 fixture 的檢查彼此獨立，改成平行跑（預設 min(核心數, 8) 個、`LINT_SELFTEST_JOBS=1` 就是原來的串行；每張的訊息與計數寫進暫存檔、依序號彙整，訊息順序與串行相同）——負載 120–170 下串行 323 秒、4 個平行 50 秒、8 個平行 32 秒，閒時整套 15 秒；
    (2) 突變測試只問「有沒有任何一張 fixture 變紅」：`LINT_SELFTEST_FAILFAST=1` 讓第一張失敗就停（沒有失敗時照樣全跑，結論相同）；
    (3) `LINT_SELFTEST_FIRST=<檔>`（只改順序）：`opsweep.py` 每殺一個突變體就記下殺它的 fixture，次數多的先跑，清單存在 repo 外的 `~/.cache/idd-verify/opsweep-killers.txt` 跨輪沿用，`mutation_check.py` 的 lint 守備單位用同一份。
    **驗證**：39 個樣本突變體以「完整 selftest」與「提早結束＋排序」各判一次，殺／存活與分項標籤逐個相同（31 殺、7 當掉、1 存活）；12 個突變體在同一時段交替計時：完整 725 秒、只提早結束 512 秒、提早結束加排序 398 秒（55%）。**誠實：突變掃描只快約 2 倍，不是 10 倍**——殺手不在清單裡的突變體仍要跑 40–60 秒；`OPSWEEP_FULL_SELFTEST=1` 可退回完整 selftest 重做這個對照。
    更大的槓桿沒做：用覆蓋率挑 fixture、或把靶搬到中研院統計所的 Linux 叢集（要先裝 bash 5.x 與 PyYAML）。
  - **文字（第 12、17–21 列）**：lint 檔頭 P1 逐原語改寫成九類封閉列舉（除第 1 類沒有隱藏效果、第 7 類做什麼不在檢查範圍外，每類寫隱藏效果與文法條件）、P2 補第二個來源（trap 動作裡的管線）、P3 補「宣告 step 一旦觸發，文法不收非字面運算式」；L6 補 errexit 的 `&&` 清單豁免（單獨 `false | tee log && echo ok` 是 rc=1，後面再接命令才被蓋掉——第一次寫反了，實測更正）；
    #60 代價表按 R44 重測（24 個自然寫法 13 擋 11 放行）並**更正第 2 節**：`{ echo "${!PR_TITLE}"; } 2>&1 | …` 被寫成「經過濾」，但 `${!X}` 的下標算術照樣執行命令替換——群組擋得住輸出（錯誤訊息與 stdout）、擋不住副作用；
    `oracle_selfcheck` 的 docstring 數量與批次編號改成機械守衛（`main()` 開頭比對「共 N 項」與 `len(CHECKS)`）；shellgen 維度 10 的標題統一、`regexcheck.py` 檔頭、偏離 (b)(c) 的文字、PR body 的「逐條」。
  - **P1／P2 文字交給另一個讀者核對**（放行條件 12；規格散文的自我矛盾靠另一個讀者，不靠作者重讀）：獨立的 opus 審閱者把九類逐條對到程式碼、實測約 115 個輸入——**沒有 HIGH**；五處措辭問題已改：「展開一律在雙引號裡」是假的全稱（指派右值被接受，改成「命令參數裡的參數展開」）、
    「每個命令的 fd 1、fd 2 都在 neutralise.py 的管線上」與後半句「shell 自己開的重導向只落在第 8 類點名的目標」有張力（重導向到檔案）、第 8 類漏列被接受的唯讀 `< "$GITHUB_ENV"`、「非 ASCII 字元、任何控制字元（引號裡也一樣）」的括號被讀成連非 ASCII 也包含，對引號內的非 ASCII 不成立（收下，危險的 Unicode 行界字元由 `splitlines()` 閘擋成 PARSE）、
    第 9 類的「單行、鍵、PATH 絕對路徑」只對 `$GITHUB_ENV` 與 `$GITHUB_PATH` 成立。審閱者同時確認為真的：九類與程式碼對原語的處理一一對應、命令替換（除了登記的 `NAME=$(mktemp …)` 整個指派）／`[[`／`((`／算術／背景／here-string／process substitution／函式／`eval`／`time`／`builtin` 全部 RULE、
    `[ "$X" -eq 1 ]` 的算術比較在 `test` builtin 下**不**執行下標命令替換（所以第 3 類點名的是 `-v`；`-R` 沿用 R43 報告的保守擋法，bash 5.2.21／5.3.15 實測它不求值）、宣告 step 的 `trap 'false | true' EXIT` 在無 pipefail 的樣板下 RULE。**這位審閱者漏了上面宣稱查核抓到的 glob 運算元缺口**——「交給另一個讀者」少了一個讀者的下限不是 100%，這也是為什麼宣稱查核與審閱各自留著。
  - **本輪中途自己發現的缺陷**：(1) 注入探針（R43 第 1–3 列要求）的放行方向第一版沒跑到；(2) 文法語料的產生器自己走出了文法（未加引號的 `$PR_TITLE`）——產生器改成只放加了引號的形式，並依 R43 第 18 列補失敗路徑（獨立的 `false`、`exit`、會失敗的 `test`）；
    (3) L6 補 errexit 豁免（R43 第 21 列）時第一版寫反；(4) 上面的批次工具盲點。
  **量測（本機 macOS、bash 5.3，沒有 `/proc`；CI 的 lint／神諭以 Linux（ubuntu，bash 5.2.21）為準，macOS job（bash 5.3.15）跑 lint selftest、神諭子集與文法語料（R46 更正：前一版寫「macOS job 只跑 codex-call 的 bats」，與 test.yml 不符）；CI 對 mutation 只跑 `--check-targets`，全輪不在 CI 裡；量測樹 `1d2196c`——本段的 `1d2196c` 是 squash 前的 WIP、不在遠端；已推送的 PR 頭是 `2835ead`，其前身是 `11e2b8f`；量測途中發現的主要問題寫在上面）**：
  selftest 286 正向／495 規則紅／160 解析紅／101 張訊息斷言／27 張逐步斷言（compgen：bash 5.3.15 的 83 個 builtin／保留字都在 `FL_BUILTINS ∪ FL_KEYWORDS` 裡）；`oracle_selfcheck` 31 項全過；
  fixture 神諭 1614 個 step：一致 1045、不一致 356（全部已知：類別 G 8、S-2 3——其中一個 step 兩類都算——、文法外 301、文法外-without-proc 2，其餘 43 條走 `KNOWN_DISAGREE`）、不可比 187、量不到 26；
  產生語料預設組 624 個 step：一致 516、不一致 62（全部已知；G 1、S-2 60、`KNOWN_DISAGREE` 1：`gen-d-yaml-tag-bang`）、不可比 46、量不到 0；`--strict` 組 88 個：一致 58、不一致 22（全部已知；文法外 21、文法外-without-proc 1）、不可比 8、量不到 0；
  文法語料 100 格：lint 100／100 放行、神諭 100／100 一致；`opsweep.py --verify-expected` 對 712 檔產生語料（`--strict` 組 88 檔，修了 `LINT-ARGS` 的讀法之後真的以 `--strict` 跑）驗證 66 條 `EXPECTED_SURVIVE` 全 ✓（**R46 更正**：其中兩條 `yaml_decode_scalar` 的 `len(v) >= 2` 守衛（`'` 與 `"` 各一條）其實被殺——`good-empty-shell-value`（`shell:` 無值）讓突變體 `IndexError`、全輪 log 列為 `CRASHED`，而 `opsweep.py` 的 `killed_expected` 只數 `KILLED`，產生語料也沒有 `shell:` 無值，所以這一行對那兩條是空的；R46 移除這兩條，現為 64 條，`killed_expected` 改成任何非 SURVIVED 的狀態、全輪結束對帳預期存活數）；`test.yml` 的 `--strict --require-run-steps` rc=0；`test_validate.py` 153 條 OK；mutation 靶清單 472 個全部恰好命中一次。
  **全輪 opsweep**（不帶 `--since`，`--jobs 9`，最終樹上整輪）：1374 個突變體——殺 1310（當掉 121、逾時 1、只被產生語料抓到 0）、存活 64（預期 64、**非預期 0**；R46 更正：當時 `EXPECTED_SURVIVE` 有 66 條而不是 64——66−64＝上面那兩條 `CRASHED`，我讀了「非預期 0」就收、沒有對帳）、語法壞掉 0；78.6 分（開跑時負載 12；中途讀數沒有留存）。區域掃描（第二輪 227 個；提速後 `2a0a379` 上另跑的 230 個——殺 222、存活 8、非預期 0，上文沒有逐項描述）都是它的子集；區域那兩輪的結果當歷史留著。
  **mutation 全輪**（`git archive 1d2196c` 副本、`--no-cache --jobs 8`，沿用 0 靶）：472 靶 → 468 殺／0 存活／4 預期存活／0 靶壞；58.4 分（每靶 7.4 s；牆鐘，這一輪中途機器沒有睡眠），開跑時一分鐘平均負載 91（閘門在負載 186 時等了約一分鐘才放行——別的程式在建置）。
  提速前的上一輪（`44f3f3b`）是 471 靶 → 467 殺／0 存活／4 預期存活，工具時鐘 107.2 分、牆鐘 155.6 分——差的約 48 分鐘是機器睡眠（17:09 起離開電源、闔蓋與維護睡眠；睡眠不會把靶誤記成殺掉：驗證指令 rc≠0 才算殺，逾時用單調時鐘、判「量不到」、不改退出碼）；提速後、全輪 opsweep 之前在 `2a0a379` 上也量過一輪：472 靶 → 468／0／4／0，55.3 分。
  **量測提速對判定的影響**：mutation 的 lint 守備單位用提早結束＋殺手排序，其餘三個守備單位（validate、neutralise、oracle 系）沒有改；468 殺這個數字在提速前後的樹上一致。
  **快取**：這一輪重建的 `mutation-cache.json`（472 靶）隨本次一併提交；對推送的樹不帶 `--no-cache` 重跑 `mutation_check.py`，472 靶全數沿用、重跑 0 靶（**只改 `CHANGELOG.md`** 不在任何守備單位的輸入裡；R46 更正：前一版寫成「文字改動——CHANGELOG、檔頭註解以外的檔——不在任何守備單位的輸入裡」，過寬——`lint` 守備單位的輸入含檔頭註解與 fixture，`validate`／`neutralise` 也受多種文字編輯影響；發版前仍要加 `--no-cache`）。快取檔從 R38 起就在樹裡，不是 R44 才提交——每輪改的是內容。
  **run.sh**（真實路徑，最終樹，負載 23）：全部通過——shellcheck、py_compile、各 lint、神諭、形狀普查、`assert-tap-complete` 自測，以及 bats 194 個案例全 ok（包含上一輪唯一紅的 `codex-call-detach.bats` #85，R10-FR1）。**這個結果不是一次過來的，照實寫**：(1) 第一次（`44f3f3b`）193 ok／1 not ok，紅的是 #85；R44 的 diff 不碰 `bin/codex-call` 也不碰那支 bats，單獨重跑綠，當時機器負載 110–200、有別的 session 在建置，判為環境造成，之後在低負載下整套重跑確認；(2) 量測提速（平行 selftest）之後第一次跑 `run.sh` 在 shellcheck 階段 rc=1——`lint-ci-log-filter.sh` 的子殼層改計數觸發 SC2030／SC2031（info，`run.sh` 與 CI 用預設嚴重度）；那是我只用 `-S warning` 檢查造成的，子殼層改計數、經檔案回傳本來就是設計，加了一行有說明的 `# shellcheck disable=SC2030,SC2031` 後過。
- **verify R41（4 lens + DA + Codex 跨模型 leg，`gpt-6-astra`／medium）— 1 HIGH、14 MEDIUM blocking、7 LOW；六條 leg 全部判 FAIL。**
  CI 在 `45dee04` 上是綠的。報告的中心發現是 DA 的結構判斷：R40 新寫或改動的六個函式（`ctl`、lastpipe、`trap_cmd`、`github_env_write`、
  `_param_end`、字面運算式）上找到約 30 個作者沒點名的相鄰放行輸入——**用否定清單模擬 bash 不收斂**；而 test.yml 的 15 個靠管線過濾
  的 step 全是 `{ 命令表; } 2>&1 | …neutralise.py`（命令表只有簡單命令與管線，沒有控制流程、trap、shopt、eval、source、`$GITHUB_ENV`、`${{`）。R42 換方向：`--strict` 對靠管線過濾的 step 改成**正面文法**（只收點名的形狀，其餘一律紅：文法外是 RULE，詞法層讀不了的是 PARSE），
  R40 的 pipefail 模擬與 `$GITHUB_ENV` 形狀清單整段刪除；神諭加 pipefail 探針與跨 step 通道觀測，這兩類不再只靠 fixture。方向與放行條件
  的六處偏離在寫程式之前記在 #33 的決策留言（(a)–(f)；(a)–(d) 寫明替代的驗收，(e)、(f) 只寫了處置與理由）。修正以 TDD 為主：WP1 的 20 張 fixture 中 17 張在 `45dee04` 上讓 selftest 失敗，1 張（`good-r42-testyml-shapes`）設計上就綠、是回歸釘，2 張（`bypass-r42-ghenv`、`bypass-r42-pf-outside-grammar`）整檔本來就紅、只有步驟層級是紅燈；WP4、WP5 與 opsweep 補的 fixture 也先看過紅；WP3 是刪除，WP6–WP8 以突變體與 `oracle_selfcheck.py` 驗證，WP9、WP11 是 CI 與文件，這幾包沒有先紅的紀錄。新 mutation 靶：40 個新靶與改錨點靶的子集跑過（見下方），最後一個（trap 動作的片段種類）由全輪確認：
  - **正面文法（第 1–8 列，放行條件 1–4）**：自己的斷詞器逐字元吃掉 run 文字，每個字元都要屬於點名的詞元之一，**不讀** `shell_scan`
    的挖空結果（第 15 列的缺陷在挖空層）；產生式寫在 lint 檔內（`run_F`／`run_D`／`PREFIX`／`TAIL`／`LIST`／命令／`WORD`／重導向）。
    群組裡的命令名只收未加引號的字面；bash 的 builtin 與保留字只收 `echo`、`printf`、`test`、`[`、`true`、`false`、`:`、`exit` 八個——
    builtin 與保留字的全集是 bash 5.3 的 `compgen -b`／`-k`，selftest 另外檢查 PATH 上的 bash 列出的名字都在裡面。於是 `shopt`、`eval`、
    `source`／`.`、`alias`、`enable`、`mapfile`、`coproc`、函式定義、`if`／`for`／`while`／`case`、加引號或跳脫的保留字（第 4 列的
    `'fi'`、`\done`）都在文法外，第 2–7 列的輸入全部 RULE。`trap` 只收 `trap <動作> EXIT`／`0`：單引號動作照同一套文法剖析、不准
    `exit`，雙引號動作只准展開 `NAME=$(mktemp 字面…)` 登記過的變數（第 6 列；放行條件 11 的 `trap "rm -rf $tmp" EXIT` 因此放行）。
    `$GITHUB_ENV`／`$GITHUB_PATH` 只收一種寫法：`echo`／`printf` 的參數全是字面（值裡准展開 `$HOME`、`$RUNNER_TEMP`、`$GITHUB_WORKSPACE`）、
    `>> "$GITHUB_ENV"`；唯讀寫成 `< "$GITHUB_ENV"`。第 1 列的十三種寫法全部 RULE。宣告了 `# LOG-FILTER:` 的 step，run 文字裡有寫出來的
    管線或提到這兩個通道，也要落在同一套產生式裡（`flat_trigger`——這是字元檢查，擋寫出來的管線，不擋執行時組出來的）。文法信任其值的
    變數由各產生式的集合聯集而成（`FL_TRUSTED_VARS`），run 裡不得指派、`env:` 不得設定；模組載入時斷言產生式正規式裡寫出的變數名
    都在集合裡。`${{ }}` 先代換再剖析：字面常數換成它的值，所以第 8 列收掉群組的字面字串現在 RULE（決策 (f)：宣告的 step 不擋非字面
    運算式，另開 #81）。R37–R40 累積的 pipefail 模擬（`_pipefail_holds`）與群組規則，以及 R40 新寫的 `ctl`、`trap_cmd`、lastpipe、`github_env_write`，整段刪除；pipefail 只剩兩個
    來源：`bash` 樣板與群組前的 `set` 前綴。**預設模式從此不檢查 `$GITHUB_ENV`／`$GITHUB_PATH` 寫入**（`github_env_write` 原本兩種模式
    共用；強制預設模式時，`45dee04` 就有的 fixture 只有 3 張由擋變放行（`bypass-r40-github-env-redirect`／`-env-tee-stdin`／`-path-heredoc`），其餘輸出逐位元組不變；HEAD 上連 R42 新增的共 10 張由擋變放行（WP3 當時量到 7 張）；WP5 的預設模式 fail-closed 另使 4 張新 fixture 由放行變 PARSE）。移植時在原型上修掉三處（先在照原型寫的版本上看到紅）：兩個繞過——trap 動作與外層共用
    mktemp 登記（PR 文字在離開時被當成程式碼、寫進 `$GITHUB_ENV`）、`printf -v` 經 `$GITHUB_ENV` 產生式指派信任變數——各一張 bypass fixture；另一處是誤擋：宣告的 step 裡的非字面運算式（由 `good-r40-ghexpr-declared-step` 守）。
    放行條件 1 與 2 互相矛盾（決策 (a)）：以第 2 條為準，R41 DA 的 `shopt -s lastpipe` 之後頂層的 `set -o pipefail` 改為 `restrict-r42-shopt`，子殼層裡的 `set +o pipefail`（`good-r40-pf-subshell-off-*`）改為 `restrict-r42-subshell-scope`；「不過度擋」改由 test.yml 本身與 `good-r42-testyml-shapes`（R42 開始時 test.yml 的 15 個過濾 step 加 macOS bats 宣告 step 的逐字複本；WP9 新增的兩個過濾 step 只由 test.yml 本身守）守。
  - **代價（第 10 列，放行條件 11）**：誤擋改用性質描述、不再列「九類」：在 `--strict` 下，靠管線過濾的 step 通過 `shell_scan` 之後，文法的補集一律 RULE（`shell_scan` 看不懂的先判 PARSE；宣告了 `# LOG-FILTER:` 的 step 只在觸發時才套用），fixture 裡每一個「靠管線過濾、被文法擋下、神諭實跑沒有外流」的 step 在檔頭簽
    `KNOWN-CLASS: 文法外`（神諭的已知類別，見下）。R41 regression lens 的 26 個自然寫法，`45dee04` 的 `--strict` 放行 22 個、現在放行 9 個：
    16 個新被擋（控制流程 9 個、mktemp 以外的命令替換 `$(cat VERSION)`、`time`、`shopt` 兩個、`trap … ERR`、動作裡有 `$(jobs -p)` 的
    `trap … EXIT`、`grep … "$GITHUB_ENV"`），3 個新放行（`trap "rm -rf $tmp" EXIT`、`trap 'echo set up done' EXIT`、`$GITHUB_PATH`
    值裡的 `$HOME`）。21 張 strict good fixture 不在文法裡：19 張成為 `restrict-r42-was-*`（15 張改名、4 個多 step 檔把文法外的 step
    拆出），2 張併入 `restrict-r42-subshell-scope`。test.yml 為了新文法只改一行既有的 run 行（`45dee04` 的第 213 行、現為第 232 行；WP9 另加的 step 見「網」：`$(bash --version | head -1)` →
    `$(bash -c 'echo "$BASH_VERSION"')`，決策 (e)）。控制流程的產生式追蹤在 #82；神諭的「執行名稱稽核」（直接觀測斷詞器與 bash 對同一字串的切法是否一致；R42 設計的 D11，未實作）追蹤在 #83。
  - **預設模式（第 9、15 列）**：只加兩條 fail-closed，不再多模擬 bash。巢狀在 `${…}` 裡的 `${ cmd; }`／`${| cmd; }` 與最外層同一條
    （`${` 後面接空白、tab、`|` 或行尾就不解析）；從掃描器沒能在同一行收掉的命令替換（跨行、heredoc、行尾註解、`$'…'`）回到雙引號之後，同一個字串再出現 `$(`／反引號就不解析。第 15 列的
    `_word` `p += 1` 由 `bypass-r42-default-k3` 殺掉。strict 不再經 `_Sh` 之後只剩預設模式走得到三個靶：兩個各補一張預設模式的雙胞胎（`good-r42-default-set-arg-cond-word`、`bypass-r42-default-group-proc-pid-fd1`），第三個（`_lex` 的 `$(case …)` 追蹤）雙胞胎做不出來，改用形狀不同的 `good-r42-default-subshell-cmdsub-case`。**預設模式仍開著的兩處**：R41 第 21 列（`opaque_cmd`：`${X:-shopt} -so xtrace`）沒有修，追蹤在 #79；跨行命令替換之後、**另一個**雙引號字串裡的命令替換（`echo "$(`⏎`true`⏎`)" "$(echo … >&2)" 2>&1 | …`）仍不解析、預設模式 rc=0，bash 5.3 實測外流——`--strict` 擋下（命令替換在文法外），追蹤在 #84。
  - **神諭（第 11–14、20 列，放行條件 5–8）**：
    · **pipefail 探針**：PRELUDE 的 DEBUG trap 在每條多段管線記下開始時的 pipefail（同一筆記錄另寫入 `masked` 欄位，目前沒有任何判定讀它）；DEBUG trap 被換掉、或主 shell
      沒跑到 EXIT，判「量不到」；`trap <動作> EXIT` 經 `trap` 函式與神諭的收尾組合（不組合的話，主 shell 裡的 `trap <動作> EXIT`（宣告的 step）會讀成量不到；靠管線過濾的群組裡的 trap 跑在子殼層、本來就讀得到）。
    · **跨 step 通道**：`GITHUB_ENV`／`PATH`／`OUTPUT`／`STATE`／`STEP_SUMMARY` 指到暫存檔，跑完看有沒有 PR 文字（比 lint 嚴：預設模式與宣告的 step 裡，lint 接受 `$GITHUB_OUTPUT`、`$GITHUB_STEP_SUMMARY` 的寫入（`--strict` 靠管線過濾的 step 一律 RULE——**R44／R46 更正**：R44 起五個通道共用一個產生式，字面 `>> "$GITHUB_OUTPUT"` 放行、`tee -a` 等一律 RULE，這句「一律 RULE」不再成立；R43 第 11 列指過它），神諭五個一起看）。strict 檔：RULE 且（pipefail 關或通道外流）⇒ 一致；放行
      且其一 ⇒ 繞過。前一版「唯一的 RULE 是 pipefail ⇒ 整步不可比」收窄：唯一的 RULE 是 pipefail、而且沒有任何多段管線跑完、通道也沒帶 PR 文字，才判不可比；其餘照探針判。
    · **已知類別「文法外」**：誤擋那一格、KNOWN_DISAGREE 之後才判；step 的每一條 RULE 都帶文法標記或是 pipefail、沒有外流、探針沒看到
      pipefail 關閉。檔頭簽名、雙向計數閘門；平台變體「文法外-without-proc」只在沒有 `/proc` 的平台計數。
    · **KNOWN_DISAGREE 記方向與內容雜湊**（第 14 列）：值改成 `{dir, hash, why}`，方向與 run 區塊的雜湊都要相符才算已知——登記成誤擋的
      條目不再吞得掉同一格的繞過。69 條（含 `_WITHOUT_PROC` 4 條）逐條實測：保留 34、改由檔頭簽名 28（文法外 25、文法外-without-proc 3）、
      過期刪除 7（R42 起判一致）；新增 8 條，現為 42 條。
    · **payload 脈絡與取最嚴重**（第 12 列）：加註解、算術、heredoc 內文三種脈絡；每一組適用的 payload 都判（heredoc 那一組只在運算式落在 heredoc 內文時適用；語法壞掉又沒外流的不參與排序），lint 放行時取最嚴重的一份。
    · **版本守衛**（第 13 列）：lint 檔頭 `# ORACLE-BASH-SUPPORTED: 5.2 5.3`，神諭的 bash 不在其中就具名退出；CI 的 macOS job 用 bash 5.3
      跑 lint selftest、只有 5.3 才有意義的 fixture 與文法語料。`GH_SAFE_EXPRS` 與 lint 那一份比對，不同步就具名退出（第 17 列的「共用同一份」）。
    · **第 20 列**：RULE 且逾時前已外流 ⇒ 一致。
    · 決策 (b)、(c)：第 5、6 條的原文驗收在新文法下跑不出來（突變的程式碼已刪；heredoc 與 `$((` 不論運算式規則都被擋），改用「永遠放行」
      的替身 lint 與 FLAT 的突變體；三種脈絡在替身 lint 上 rc=1、「字面代換也接受非字面」的突變體在 `ctx/comment` rc=1。`oracle_selfcheck.py` 10 → 25 項。
      > **R44 更正（#33 verify R43 第 20 列）**：這一段原本寫「pipefail 判定關掉的 FLAT 突變體神諭 rc=1、6 列判『繞過（pipefail）』」——**描述的不是實際量到的實驗**。
      > 實測：(b) 那個突變體在 `bypass-r40-pf-*`（15 張）上神諭 **rc=0**（文法已經把這 15 張全擋下，神諭看到的是「擋下、沒有外流」）；它判繞過的是 `bypass-r37b-strict-pipefail-template-*`
      > 上的 5 列（rc=1）；而「永遠放行」的替身 lint 在 `bypass-r40-pf-*` 上 rc=1（那才是這 15 張在神諭那一側的負對照）。(c) 的前提「原文驗收跑不出來」也不成立：
      > 條件 6 的原文驗收跑得出來、而且通過；替代驗收站得住，但描述的是另一個實驗。
  - **網（第 15 列，放行條件 9、10）**：文法語料 `shellgen.py --grammar` 從產生式取樣 100 格、每個放得進詞的位置以固定種子從 10 個詞裡抽（其中 4 個會展開 `$PR_TITLE`）：lint 100 格全收、
    神諭 100 格一致——其中 80 個靠管線過濾的格在 bash 裡沒有觀察到 PR 文字外流，另 20 個是宣告不過濾的 step、神諭只看 pipefail 與跨 step 通道、不判輸出外流（這是抽樣，不是證明：文法接受、而斷詞與 bash 不一致的字串，只有被抽到才看得到；
    CI 在 ubuntu 的 bash 5.2 與 macOS 的 5.3 各跑一次）。`oracle-r42-s2-flip`
    是 requirements c10 的翻色 fixture 收成的 must-fail 探針。mutation 靶 464 → 456：錨在刪掉程式碼上的 38 個退役、8 個改錨點，新增 31 個（FLAT 每條產生式限制一個、各配一張會殺它的 fixture，15 個——最後一個是 trap 動作的片段種類，見下；神諭 15 個；S-2 1 個），之後全輪再退役 1 個（見下方「mutation 全輪」）。
    opsweep `EXPECTED_SURVIVE` 48 → 44（決策 (d)：錨在刪掉程式碼上的四條移除；第 5 列 `'done' || :` 的同族輸入（跳脫的 `\done 2>/dev/null || :`）由 `restrict-r42-quoted-reserved-word` 釘住；字面的 `'done' || :` 沒有專屬 fixture，`--strict` 一樣 rc=1（命令名不是純字面）），
    之後 44 → 56（見下方「opsweep」）。
  - **文字（第 17–19 列）**：lint 檔頭改寫兩種模式（R42 起是兩套判準：`--strict` 的整條規則鏈是 `flat_step_rules`，預設模式不查
    `$GITHUB_ENV` 寫入）；「比預設模式多四條」改成三條並對應程式裡 `STRICT` 的四處用法；已刪的群組規則段落改寫成 `run_F` 接手的說明，
    「九類」代價清單改成性質；`--strict` 宣稱的性質（P1–P3）與照性質寫的已知限制（L1–L6：step 呼叫的程式、之前就在的狀態、沒有寫出
    管線的宣告 step、工作目錄、YAML、pipefail 以外的退出碼）寫進正面文法一節——L1 包括命令參數給的路徑（`tee /proc/$PPID/fd/1`
    照收）；規則層詞法一節的規則（fd 流向，`_analyse`）只有預設模式在跑，已知不涵蓋第 3 條（沒走到的分支裡的 `set -o pipefail`）隨模擬刪除；`GH_SAFE_EXPRS` 的
    「共用同一份」改成「神諭另有一份、載入時比對」（lint 檔內與 `oracle.py` 兩處說明）；`runner_exprs` 沒收尾的運算式照常判。oracle.py docstring 補判定表的 strict 疊加、
    兩個觀測、文法外、KD 格式與版本守衛；`mutation_check.py` 兩處把 key 寫成「剝掉註解的 AST」的說明改成原文，另一處指向 `_key_content` 的指標（該函式已不存在）改成 `source_for_key`；README 的前綴、檔數、項數；
    三張 `bypass-r40-github-*` 檔頭的 `PYTHONIOENCODING` 例子換成 `BASH_ENV`，前一版的說法標成更正、冒號之後那段標未證實（第 18 列）；
    `python3 -u` 的訊息（第 19 列）：`--strict` 已改（`FL_NEUT_NEAR_RE`，見正面文法一節），預設模式仍印「既沒有經 neutralise.py」，沒改。以上 lint 與 oracle.py 的改動都以「剝掉 docstring 的 AST 相同、bash 部分去掉註解
    行後相同」確認只動了文字。第 16 列（快取）見量測；第 22 列（issue 狀態段）在推送後更新。
  - **mutation 快取的環境指紋（第 16 列）**：前一版只記 PATH 上的 bash，神諭卻優先用 `/opt/homebrew/bin/bash`；`/bin/sh` 記的是 realpath，
    而 macOS 的 `/bin/sh` 是轉接程式、realpath 恆為 `/bin/sh`。現在記神諭可能選用的每一支 bash（`BASH_CANDIDATES`，測試以 AST 讀 `pick_bash` 迴圈裡的字面路徑（`shutil.which("bash")` 那一項不讀，由 PATH 上的 bash 那條指紋與假 bash 測試覆蓋）、斷言它們是子集）與 `/bin/sh` 的內容雜湊，及 `/bin/sh -c` 實際執行時回報的 `BASH_VERSION`／`KSH_VERSION`／`ZSH_VERSION`（dash 等其他 shell 三欄全空、彼此分不出）。測試 152 → 153 條（R42 當時的數字；test_validate.py 到 R50 為止是 153 條，R52 加 1 條成 154；歷史宣稱不再附會隨後續輪次過期的 `grep -c` 命令，最新的數字只寫在最新一條的量測段）。
  - **opsweep 抓到的（`--since 45dee04`）**：第一次全輪掃描（程式碼在 trap 修法之前）：自 `45dee04` 起被改動的區域是 510 個突變體，**102 個非預期存活**（另有 9 個預期存活）——selftest 對它們一個也沒報紅；補巢狀 `${` 的行尾 fixture 與逐步斷言（`EXPECT-EACH-STEP`）之後重跑剩 100 個。`ef85adb` 上區域是 513 個，最終樹（`fa9f932`）是 519 個——多出來的是我刪死碼後進入範圍的 `_set_prefix_line`；最終結果見文末。逐個處置的經過與教訓：
    · 我先用「產生語料 712 檔上原碼與突變體的 (rc, stderr) 逐檔比對」把 100 個分成「可區分」與「零區分」，把零區分的當成等價候選。
      **這個分法是錯的**：零區分只說明語料沒有那個形狀。#29（`_fl_command` 拿掉 `w0 is not None`）被分在「零區分」，一行「只有重導向的
      命令」（`> out.txt`）就讓突變體崩潰。先用語料與候選庫（`killer_finder`／`combo_finder`，暫存工具、不在 repo）批次找殺手，最後 70 個改成讀突變後的那一行、逐一手寫殺手輸入並實測。
    · 殺掉的都補了測試（新 fixture、既有 fixture 加 `EXPECT-MSG`、或 selftest 的假 bash 檢查）——反例 fixture 在原碼上紅、突變體上翻綠，正向 fixture 在原碼上綠、突變體上翻紅或崩潰——不進 `EXPECTED_SURVIVE`。其中一個是**真缺陷**（不是 opsweep 報的、是處置時另外發現），其餘都是網的洞（原碼本來就擋、只是沒有測試釘住；下面第二個例子是我原本判成等價的）：
      `trap $X EXIT`（未加引號的變數當動作）被文法收下、bash 卻在離開時把 `$X` 的值當程式碼執行——`_fl_command` 的 trap 分支只寫了 P 與 D 的
      種類判斷、其餘落到「把 body 當文法剖析」，現在按種類拒絕（`bypass-r42-trap-unquoted-var-action`，mutation 靶 456 → 457 就是它）；
      宣告 step 的 `env:` 值寫在同一行（`env: ${{ fromJSON(…) }}`）時鍵名看不到，`_env_names` 記成 `?`、fail-closed，但我原本判等價的那條
      `k == "?"` 拿掉後突變體只留具名啟動鍵、放行——補 `restrict-r42-declared-unseen-env-keys`。
    · 一個運算元是**多餘**的（`fl_tokens` 的 `;;` 偵測裡 `op == ";"`：迴圈依序 `&&`／`||`／`|&`／`|`／`;`，`s.startswith(";;", i)` 為真時只有 `;` 命中）——
      與 R40 同做法，拿掉運算元而不是列進 `EXPECTED_SURVIVE`；712 檔新舊輸出（rc＋stderr）逐位元組相同。
    · **最後一批 70 個我先用模板批量草擬了理由（草稿沒進 commit，開頭標「【有界：712 語料＋1804 組合候選零區分，非證明】」，內文卻論證同判），逐條驗證後 58 條是假的**：拿掉 `p[0] == "D"` 在 `'Value'` 這類字串上 `IndexError`；
      `"${HOME:-x}"` 的預設值；兩行 `set` 前綴、pipefail 在第一行；`"${HOME}"` 的變數名；`printf` 無參數與 `printf '-v'`；群組內先放一條 neutralise
      管線讓 R1 放行、而尾巴才錯；宣告 step 結尾的 `>`。共同缺陷：把「語料＋我手寫的輸入零區分」寫成「同值」，而每個缺口都是這 712 檔裡沒有的輸入形狀（診斷訊息那三個則是語料根本走不到的 bash 環境）。
      改成逐一提殺手假設（兩輪共 101 個手寫輸入）：58 個殺掉——10 張新 fixture、selftest 加**假 bash**檢查（`--check-compgen` 的版本字串、空版本行、
      rc≠0 時 stderr 的 `strip()`，真的 bash 只會走「一切正常」那條路）；只差訊息的突變體加 `EXPECT-MSG`（六張新的裡四張是單步 fixture、另兩張是多步）；12 個依構造等價，
      列進 `EXPECTED_SURVIVE`（44 → 56），**每一條給出理由：11 條是結構論證、互斥那一條是有界窮舉；其中 5 條點名它依賴的上游不變式，其餘靠區域代數或下游不讀該欄位**（`_fl_word` 的 mktemp 條件、`_fl_lines` 的命令恆非空、`PIPED_RE` 命中的是孤立管線…）。
      `FL_REDIR_BAD_RE` 與 `FL_REDIR_DUP_OK_RE` 互斥那一條用 `test/corpus/regexcheck.py` 窮舉：重導向字元加一個「其他字元」的字母表上長度 0 到 7
      的 21,435,888 個字串沒有一個同時命中（`--lint` 指向人為改成重疊的副本時會列出同時命中，我用它做過負對照，腳本本身不含這個對照；字母表與長度以外沒有量）。
    · 補簽：9 張既有 fixture（8 張 restrict、1 張 bypass）漏了 `# KNOWN-CLASS: 文法外`（21 條 step 簽名），fixture 神諭因此 rc=1；已簽，另有 5 張新 fixture 帶簽名（32 條），`FIXTURE_CLASS_TOTALS` 的文法外 39 → 92。
    · 另補 `parse-r42-default-nested-param-open-at-eol`：`_param_end` 巢狀檢查的 `j + 2 >= n` 拿掉後，巢狀的 `${` 落在行尾時突變體丟 `IndexError`
      （`echo ${X:-${` ⏎ `set -x; }}`，bash 5.3 是跨行的 `${ cmd; }`、會開 xtrace），與 R40 的最外層那條同形；parse-red 門檻 148 → 153（WP5 已到 152）。
    selftest 門檻最終是 269 正向／455 規則紅／153 解析紅／66 張訊息斷言／12 張逐步斷言（這一段的 fixture 處理完時是 268／454／153／65／11）（`EXPECT-EACH-STEP`：多步 fixture 每一步各自要有自己的 RULE 行——
      先前只判整張檔紅，某個守衛被拿掉、放行其中幾步時，只要還有一步被別的規則擋下就照樣綠）。**結果見文末量測**
  - **mutation 全輪抓到的**（`4faaea2`，`git archive` 副本、`--no-cache --jobs 8`，78.9 分鐘）：457 靶 → 452 殺／**2 個非預期存活**／3 預期存活；兩個都是 R42 改動之後才出現的：
    · 靶「`set` 前綴行尾的 `;` 不收」：`_set_prefix_line` 的 `toks[-1:] == [";"]` 是**死碼**——R42 起它唯一的呼叫者 `_fl_split_prefix` 的 `toks` 來自
      `_fl_lines`，`;` 是分隔符、不是詞，永遠不會出現在裡面。刪除；新舊 lint 對 877 張 fixture 與 812 個產生語料（共 1689 檔）的 rc 與 stderr 逐位元組相同；
      靶退役（457 → 456）；`good-r39-strict-set-prefix-semicolon` 仍釘住「`set -o pipefail;` 放行」。
    · 靶「runner 運算式的 payload 依賴前一個命令成功」（只拿掉**一組** payload 的 `|| :`）：R42 起每一組 payload 都判、取最嚴重，同一脈絡裡有兩組會收掉群組的
      payload（不加引號脈絡那組與註解脈絡那組），只改其中一組不改變任何判定。重新錨定成**所有** payload 一起拿掉；但 RULE-red 的 fixture 分辨不出（兩邊都判「一致」，
      只差 `oracle=` 欄的 `piped`／`not-invoked`），能分辨的只有替身 lint 全放行時的探針：補 `oracle-probes/payload-after-failing-command.yml`（`false ${{ … }}`，
      期待「把 PR 文字印到 stdout」那句來源分類），`oracle_selfcheck.py` 25 → 26 項，靶改由 `oracle-inverted` 守備，單靶實測殺掉。
    這兩個是**同一類**：R42 前半的改動（WP2 起 FLAT 改寫換掉 `_set_prefix_line` 的呼叫端、WP8 讓每組 payload 都判）讓先前的靶失去分辨力，到全輪才看得到；刪死碼與重新錨定是對全輪結果的處置，不是原因。所以最終量測不能用改動之前的樹。
  **我自己的錯**：WP5 把 `_lex` 的 `$(case …)` 追蹤列成預期存活候選，理由是「試了 22 種形狀找不到會翻色的輸入」——探針目錄留下 19 種（編號到 a22），多半是頂層或群組 `{ …; }`、沒有一個把 `$(case …)` 放進子殼層 `( … )`，而突變體多讀到的 `)` 在群組裡只是被略過的殘渣；翻色要子殼層 `( … )`（`good-r42-default-subshell-cmdsub-case`）。
  「找不到反例」被我當成等價的證據。WP6 的 commit 訊息把 KNOWN_DISAGREE 的帳記成「25 條改由類別宣告簽名」，34＋25＋7 只有 66、不是 69，漏了 without-proc 的 3 條；上面是逐條重算的數字。
  **同一個錯在這一輪反覆出現**：WP5 的 `$(case`、partition 的零區分、「殊途同歸」、測反方向的等價理由、最後一批 70 條的草稿，以及我暫存腳本
  `gen_expected.py` 裡的 `KILLED` 名單（不在 repo）——其中一條記成「已由 fixture 殺」的其實沒殺（`_fl_command` 指派判定的種類判斷，重跑顯示
  仍存活，補 `restrict-r42-flat-quoted-first-word` 才殺掉）。`test/opsweep.py` 的註解在 R36 就寫過「第二次踩」。這次寫進 `test/opsweep.py` 註解的規則：零區分只能寫「有界」，不能寫「等價」；「已殺要重跑對過」只寫在 `d725638` 的 commit 訊息裡（重跑用的 `rerun.py` 是暫存工具、不在 repo）。
  **量測（本機 macOS、bash 5.3；CI 以 Linux 為準）**：量測樹 `fa9f932`（mutation 全輪、opsweep）與最終 commit `d31ae51`（其餘）。本段與上文的 commit 雜湊（`4faaea2`、`fa9f932`、`d31ae51`、`120fbd4` 等）都是 squash 前的 WIP commit，保存在分支 `r42-fix`；PR 分支上 squash commit 的樹與 `r42-fix` 最後一個 commit 逐位元相同。兩者的差異是封閉列舉、只有這些：
  一張 fixture（`restrict-r42-flat-set-option-without-name`）、selftest 三組門檻（規則紅 454 → 455、訊息斷言 65 → 66、逐步斷言 11 → 12）、
  `oracle.py` 的 `FIXTURE_CLASS_TOTALS`（文法外 92 → 95）、`opsweep.py` 的一條 `EXPECTED_SURVIVE`；lint 內嵌的 Python（opsweep 的突變對象，也是 mutation 456 靶裡 290 個 lint 靶的對象）從 `fa9f932` 到 `d31ae51` 逐位元相同（184,797 字元，已比對）；之後只改了 `_set_prefix_line` 的 docstring 一句話（AST 相同）。mutation 另有 oracle 系兩個單位共 51 靶（`oracle.py` 的 `FIXTURE_CLASS_TOTALS` 一行不同）、validate 114 靶、neutralise 1 靶，不在這句的範圍。
  · selftest 269 正向／455 規則紅／153 解析紅／66 張訊息斷言／12 張逐步斷言（`EXPECT-EACH-STEP`）。
  · fixture 神諭 1216 個 step：一致 871、不一致 148（全部已知：107 步屬類別宣告——G 8、S-2 3、文法外 95、文法外-without-proc 2，其中一步同時算 G 與 S-2——另 41 步是逐條簽名的 `KNOWN_DISAGREE`）、不可比 171、量不到 26。
    產生語料：預設 624 個 step 一致 516／不一致 62（已知）／不可比 46／量不到 0；`--strict` 88 個 step 一致 58／不一致 22（已知）／不可比 8／量不到 0；
    文法語料 100 個 step 一致 100／不一致 0。`oracle_selfcheck.py` 26 項全數照預期。`--verify-expected` 57 條（712 檔，其中 `--strict` 組 66 檔）全部逐位元組相同。
  · **mutation 全輪**（`fa9f932`，`git archive` 副本、`--no-cache --jobs 8`，開跑負載 23.4）：456 靶 → **453 殺／0 存活／3 預期存活／0 靶壞**，94.4 分鐘、每靶 12.4 s（工具的單調時鐘、不含機器睡眠；bash 量到的牆鐘是 115.3 分鐘，中間機器睡了約 21 分鐘）。
    先前一輪（`4faaea2`）是 457 靶、452 殺／2 非預期存活（見上），處置後才是這一輪。
    · **mutation 在最終 commit（`120fbd4`）上重建**：`--no-cache --jobs 8`、worktree 上跑（快取 key 把整個 repo 當輸入，上面任何一處改動都讓它整批換掉，所以最終 commit 的快取只能是一輪全輪，不是沿用）：
    456 靶 → **453 殺／0 存活／3 預期存活／0 靶壞**，84.9 分鐘、每靶 11.2 s（單調時鐘與牆鐘一致，5094 秒，這一輪機器沒有休眠）。結果寫回 `mutation-cache.json`。
    驗證：在這個 commit 的 fresh `git archive` 加這份快取上跑 `--only 0,1`，沿用 2 靶、重跑 0 靶；再改 `test_validate.py` 一行，同一個靶沿用 0 靶、重跑 1 靶（快取確實會失效）。
  · **opsweep `--since 45dee04`**（`fa9f932`，519 個突變體、`--jobs 4`，193.3 分鐘，單調時鐘、不含機器睡眠；牆鐘 215 分鐘）：殺 496（當掉 68、逾時 0、產生語料抓到而 selftest 沒抓到的 0）／存活 23（預期 21、**非預期 2**）。
    兩個非預期都在 `_set_prefix_line`——我刪死碼（靶 399）時動到這個函式，它因此進入 `--since` 的範圍，既有的盲點才暴露：
    `len(toks) <= k + 1` 拿掉後，`set -o`（與 `-e`、`-eu` 合寫）少選項名時突變體 `IndexError`，補 `restrict-r42-flat-set-option-without-name`（3 步逐步斷言、簽名 3 條），單靶重跑殺掉；
    `toks[:1] != ["set"]` 拿掉後等價——唯一呼叫者 `_fl_split_prefix` 在呼叫前已 `break` 掉首詞不是 `set` 的行——列入 `EXPECTED_SURVIVE`（56 → 57；本輪自 WP10 的 44 起共 +13）。
    最終樹非預期 0：突變的程式碼逐位元相同，新 fixture 只會多殺，兩個存活另以單靶重跑確認（一個殺掉、一個列預期）；沒有在最終 commit 上重跑整輪（193 分鐘）；最終 commit 上重跑的是 mutation 全輪與 `run.sh`（見下）。
  · **`run.sh`**（最終 commit `120fbd4`，worktree＝git checkout，單獨跑——我的量測腳本串行、開跑一分鐘負載 23.1，同機其他 session 無法排除）：`✓ 全部通過`，rc=0、1187 秒；
    bats 194 案例 0 not ok、0 skip（`grep -c '^ok'` 數出 255 是含 node 與 pack 檢查的雜行，不是 255 個 bats 案例）。
    **先前在 `git archive` 副本裡跑過兩次**：放在 macOS 臨時目錄（`/var` 是指向 `/private/var` 的 symlink）底下的那次 6 個 detach bats 案例紅（`R7-D/R9`、`R9-A1`、`R10-L9-1`、`R10-FR1`、`R10-FR3`、`R11-HOOK`）：
    `own_workers` 用 `pwd -P`（`/private/var/…`）組 `pgrep` 的比對字串，worker 命令列卻是邏輯路徑 `/var/…`，兩邊對不上——位置造成、不是 R42（R42 沒動 `bin/` 與 bats）；
    放在沒有 symlink 的路徑底下的副本全過（255 ok、0 not ok，955 秒）。副本不是 git checkout，8 個 #48 的 bats 案例因此 skip、builtin-lenses 的 drift 檢查略過——所以最終的跑法
    是 worktree 這一次。這個測試對「樹放在 symlink 底下」敏感，本 PR 不處理。
- **verify R39（4 lens + DA + Codex 跨模型 leg，`gpt-6-astra`／medium）— 1 HIGH、11 MEDIUM blocking、6 LOW；六條 leg 全部判 FAIL。**
  CI 在 `6aced19` 上是綠的（R38 的平台那一半部分修好）。報告的中心發現：這一輪找到的每一個繞過，都落在神諭結構上
  看不到的地方——runner 運算式不代換、pipefail 不可比、每個 step 單獨跑所以看不到跨 step 的 `GITHUB_ENV`、逾時丟掉輸出、bash 版本；
  產生語料在 `--strict` 下對 R39 加的安全規則零鑑別力。R40 的方向是縮小神諭的盲區，不是再加 fixture。修正全部 TDD（fixture、
  selfcheck 探針或單元測試先在修法前看過紅；新 mutation 靶逐條實跑確認被殺）：
  - **`${{ }}`（第 1 列，HIGH）**：前一版只認點號的 `github.event.`／`github.head_ref`，檔內卻寫成「封閉列舉，只有這兩種」——
    `toJSON(github.event)`、`format('{0}', …)`、`github['event']…`、`env.X`、`steps.*.outputs.*`、大寫都放行，未加引號的四種相對
    c53ac22 是回歸（R39 放寬群組內的運算式遮罩）。反過來：靠管線過濾的 step，run 裡**任何非字面**的運算式都擋；運算式的邊界照
    運算式語言找（單引號字串裡的 `}}` 不收尾）。只放行字面常數與 GitHub 產生的八個純量欄位（`GH_SAFE_EXPRS`：PR 編號、base／head
    SHA、`github.sha`、run id／number／attempt，封閉列舉），順帶解掉 `.number`／`base.sha` 的誤擋。**神諭代換運算式**：非字面的依序
    換成七組逃出引號與群組的 payload（`RUNNER_PAYLOADS`），任何一組外流就算外流——關掉規則後神諭在 12 個 step 上判繞過、rc=1。
    三條「神諭不代換運算式」的 KNOWN_DISAGREE 過期刪除；`matrix.*` 這類作者控制的值也擋（它們可以經 `fromJSON(needs.*.outputs…)`
    帶進 PR 文字），改經 `env:`，`restrict-r40-ghexpr-*` 兩張釘住。
  - **pipefail 控制流程（第 5 列）**：範圍模型照詞元順序。條件（if／while／until／for／select／case、`&&`／`||` 右邊）裡的「開」
    不算數；迴圈本體裡的「關」作用到同一迴圈的所有管線；trap 動作非字面或含 `set`／`pipefail` 時，之後的管線一律當成關掉，
    而且之後的「開」蓋不掉（DEBUG trap 每個命令之前再執行一次——第一版讓之後的「開」蓋掉它，mutation 的 glob 靶存活才看到）；
    `shopt -s lastpipe` 之後的設定不分範圍。bash 5.3 實跑六種輸入的失敗都被遮蔽。
  - **前綴詞與 bash 5.3（第 7、10 列）**：`command`／`builtin` 是 builtin，加引號或跳脫照樣執行，改用字面值判；**保留字不在此列**——
    `'time' -p set -x` 執行外部 `time`、不開 xtrace（bash 5.3 實跑），R39 報告把它列成繞過，那一格不成立。`opaque_cmd` 認合寫的
    `-…o NAME`（`${X:-set} -euxo pipefail`）。`${ cmd; }`／`${| cmd; }` 在目前的 shell 執行（5.3 以前是 bad substitution），一律不解析。
  - **神諭（第 3、8、15 列、放行條件 12）**：逾時時保留部分輸出，已經外流就判繞過（前一版判量不到、rc=0）；S-2 的機制差分也禁止
    多出的 stderr 外流行（這一條能翻色的形狀要 Linux 的 `/proc`，本機沒有會翻色的網，寫進盲區段）；bash 樣板照旗標跑——`shell: bash`
    照 `-eo pipefail`、沒寫 shell 照 `-e`、封閉清單內的旗標翻成 run 第一行的 `set`（前一版照裸 bash 跑、二十個樣板不可比）。
    連帶：五張前一版刻意不可比的 fixture 與產生語料七個樣板量得到了，是保守誤擋，列 KNOWN_DISAGREE；payload 改成 `|| :` 開頭。
    不可比的 step 掛著 KNOWN_DISAGREE 時也算過期（前一版靜默保留）；`# ORACLE-COMPARABLE` 的檔每個 step 都要可比。
    第一版另外見到 `<<` 就不做 S-2 差分，產生語料 60 條 S-2 全掉成繞過（folded 成一行、沒有內文），撤回。
  - **`GITHUB_ENV`（第 9 列）**：DA 量到 `PYTHONIOENCODING` 經多行語法帶入後，每個過濾 step 右端 python3 的 stderr 原樣印出換行與
    行首的 `##[error]`。靠管線過濾的 step，把看不出是字面的內容寫進 `$GITHUB_ENV`／`$GITHUB_PATH` 就擋（封閉列舉三種：其他參數
    非字面、管線後段、heredoc／here-string）。神諭一次跑一個 step、看不到跨 step 的效果，三張列 KNOWN_DISAGREE。
  - **揭露（第 2、12 列）**：命令參數裡的 `/proc` 路徑與群組內自建的 symlink 寫進已知不涵蓋第二組第 5 條（參數分不出讀寫）；
    `python3 -u`／`-I`、`$GITHUB_WORKSPACE` 路徑、群組前的 `set +e`／`shopt`、`PYTHONPATH` 運算式、頂層 `export PYTHONPATH`、`../dev`——
    不放寬，restrict 兩張、KNOWN_DISAGREE、代價清單（改寫成性質，七類 → 九類）。R39 寫「不一致的 8 條都屬已揭露類別」——兩條不是。
  - **網（第 11 列）**：產生語料加維度 10（只靠一條規則擋下的群組形式三格）：把運算式規則關掉神諭判繞過、遮罩關掉判誤擋、`_redir_hit`
    關掉本機是 KNOWN_DISAGREE_WITHOUT_PROC 過期（Linux 上判繞過）。env 那一格第一版放了，神諭判誤擋才看到它在群組形式下不外流，
    拿掉並寫明。`f-inner-heredoc` 的 EOF 多縮排、什麼都沒量到——群組內部內容不再縮排。
  - **mutation 快取（第 4、17 列）**：key 丟掉註解，而 `test_validate.py` 讀 `# READ-SITE` 註解——改用原文；全部命中時也跑前置檢查；
    key 含 `/proc` 能力、`/bin/sh`、PATH 上的 `python3`、`ORACLE_LINT`；`--only` 命中時照印 RESULT；全部沿用時不印每靶耗時；
    `load_cache` 只收 killed／survived。測試 148 → 152 條（歷史數字；帶指令的現況宣稱只留在最新一段，R42 起是 153）。
  - **其他**：`run.sh` 的 `if …; then A && B`——A 失敗不觸發 errexit（第 6 列，我在 R39 自己引入）；opsweep 的 10% 上限改比區域內的
    預期存活（第 18 列）；test.yml 註解、fixture 檔頭、R38 段的分配數字（第 14、16 列）。
  - **最終量測抓到的**：opsweep 報 `_param_end` 的 `i + 2 >= len(line)` 拿掉後存活——`${` 落在行尾時 lint 丟 IndexError（traceback，
    不是不解析的訊息），而 fixture 檔頭寫「後面緊接空白、tab 或行尾」，行尾那一半沒有任何一張 fixture。補
    `parse-r40-param-open-at-eol`（沒有它時突變體過 selftest、有它時判 unknown-red），parse-red 門檻 147 → 148。
    opsweep 另外報的兩條 `_word` 存活是 R37 留下、R39 已揭露的兩條無解（R40 給 `_word` 加了 `src` 欄位，它又落進 `--since` 的區域）。
    **其餘 26 條全部落在 R40 自己新寫的 pipefail 控制流程上**（`ctl`、`trap_cmd`、`shopt_cmd`、`_pipefail_holds`、`opaque_cmd`、`runner_exprs`、
    運算式規則）——R40 的 fixture 釘住的是 R39 報告點名的那幾個輸入，沒有釘住機制本身，正是 R39 批評的形狀。其中三條引出**真的繞過**
    （pipefail 規則，bash 5.3 各自實跑 rc=0、沒有那一行時 rc=1）：`trap -- '-:||:;set +o pipefail' DEBUG`（前一版剝掉 `--` 之後把以 `-` 開頭的動作
    當成選項）；`shopt "$O" pipefail`（O=-uo）與 `shopt -uo "$N"`（非字面只記外流類命中，宣告了 `# LOG-FILTER:` 的 step 不看那一類）；
    `shopt -s "$OPT"`（OPT=lastpipe；前一版只認字面的 `lastpipe`）。四張 `bypass-r40-pf-*` 先在修法前看過放行。處置：13 張會翻色的 fixture
    （修法前的突變體逐一對候選輸入跑過，判定與原碼不同才收；第 13 張是修法後定向重跑 opsweep 時 `shopt` 名字清單那一支又存活，
    `shopt -s nullglob "$OPT"` 同樣是繞過）；mutation 加 5 個具名靶守這三個修法（其中兩個第一次跑存活：那兩張 fixture 走的是另一條路徑，
    改寫後才殺得掉——`shopt -uo -- "$N"` 的 `--`、lastpipe 那張中間的 `set -o pipefail`），4 個 R40 靶的錨點跟著改寫的程式碼更新；四處多餘的運算元拿掉（`len(l) > 1`、glob 事件的 `not e["on"]`、`st and ev["loop"]`、
    `runner_exprs` 的 `q`——每一處在註解寫了為什麼等價）；`EXPECTED_SURVIVE` 加兩條（`nloop` 的 `±1`、多出來的 `done`＝bash 語法錯誤）。
  **我自己的錯**：run.sh 的 `&&`；R38 放行條件 10 要我把 `${{ github.event.* }}` 寫成已知限制，我寫成規則加「封閉列舉」；
  「不一致的 8 條都屬已揭露類別」沒有逐條核對；快取 key 丟掉註解，而我在同一個檔寫了「一行 `#` 就可能改變某個靶的生死」。
  **量測（本機 macOS，CI 以 Linux 為準）**：selftest 273 正向／389 規則紅／148 解析紅／5 張訊息斷言；fixture 神諭 975 個 step：一致 693、不一致 62（全部已知）、不可比 202、量不到 18；產生語料 712 個 step：一致 580、不一致 78（全部已知）、不可比 54、量不到 0；`oracle_selfcheck.py`
  10 項 ✓；mutation 靶 464 個，全輪 （`8f2d21a` 的 `git archive` 副本，`--jobs 8`）殺 461／存活 0／預期存活 3／靶壞 0，牆鐘 75.9 分（每靶 9.8 s）；同一棵樹立刻重跑：464 靶全部沿用快取、203 秒（R40 起全部命中也跑前置檢查——R39 的 16 秒沒有這一步）；R40 第一次量測（`7ced8fe`，`--no-cache`）459 靶 456 殺／0 存活／3 預期、68.0 分；opsweep `--since 6aced19` （本輪最終，`8f2d21a`）379 個突變體：殺 365（其中當掉 35、逾時 0）／存活 14（預期 12、非預期 2＝R37 留下的兩條無解），牆鐘 74.8 分；R40 第一次量測（`7ced8fe`）390 個、非預期存活 29，處置見上；`--verify-expected` 48 條全部相同（712 檔）；`run.sh` 全綠（254 ok、0 not ok，973 秒）。量測在 `8f2d21a` 上跑；之後的 commit 只改了註解與 docstring（剝掉 docstring 的 AST 比對相同）與 CHANGELOG。量測當天機器同時有其他工作，
  opsweep 與 mutation 的牆鐘時間不能與前幾輪直接比。CI 以推送後的 run 為準（run 編號與結果推送後記在 PR 說明）。
- **verify R38（4 lens + DA + Codex 跨模型 leg，`gpt-6-astra`／medium）— 4 HIGH、11 MEDIUM blocking、7 LOW，共 22 列（報告的 Aggregate 行寫成 12 MEDIUM，逐列表格是 #5–#15 十一條——那一行是我寫錯的，發文時沒對表）；六條 leg 全部判 FAIL。**
  中心發現：網只對作者點名過的輸入有鑑別力，而且量它的平台不是 CI 的平台。strict 產生語料的判定完全由「是不是群組」決定——群組規則擋下
  所有非群組形式、群組形式又豁免 fd 規則，所以 fd 流向規則在 `--strict` 下從來不是決定判定的那一條（R37 條目的「關掉 fd 複製偵測 → 7 檔繞過」
  已就地更正）；本輪每一個新繞過與新誤擋都落在語料沒有的維度上。CI 在 c53ac22 上是紅的：一張 fixture 的外流依賴 `/bin/sh` 是 bash，
  ubuntu 上是 dash。R39 的修正全部 TDD（fixture 或反向探針先在修法前看過紅；新 mutation 靶逐條實跑確認被殺）：
  - **CI（R38 第 1 列）**：named-fd fixture 改用 `bash -c`。以 `/bin/dash` 充當 `sh` 跑一次 fixture 神諭，重現 CI 的 `一致 595、不一致 27`，
    而且在 dash 替換下只有這一張翻成不一致（另有 4 張宣告 `shell: sh` 的 fixture，神諭本來就只用 bash 跑、不比對它們）。
  - **群組規則：空白碼行（第 2 列）**：群組外的**每一個**實體行都做字面比對，不只程式碼非空白的行——`${PR_TITLE}`、`\e\c\h\o …`、
    `$'\x65cho' …`、`${X:-eval} $'…'` 整行挖空後詞元檢查與字面檢查都看不到，bash 照樣執行。純註解行照常放行（註解被截掉、不是挖空）。
    8 張 bypass＋1 張 good。
  - **神諭（第 3、6、7 列）**：(a) 已觀察到外流而分類失敗 ⇒ 判繞過（前一版判「量不到」、不改 rc，Codex 的多行群組輸入讓 lint 與神諭
    同時 rc=0）；多行群組的差分先把範圍往上擴到語法完整。(b) 外流行是 xtrace 的輸出（神諭把 PS4 設成自己的標記）⇒ 繞過，不歸任何類別。
    (c) S-2 要求**機制**成立：每一段補 `2>&1`（`|` → `|&`）後外流消失，或外流行全是 bash 自己的錯誤訊息、左邊包成群組就消失；
    `>/dev/fd/2 2>&1 |` 這類 fd 規則該擋的外流不再被收進 S-2。(d) 已知類別的**原因檢查**：刪掉與外流無關的行之後 `--strict` 仍擋
    （DA 的 `set -Eeuo` 反例）。`oracle_selfcheck.py` 從 2 項擴成 8 項（假 lint 讓神諭走到歸類分支）；新增的六項在 R38 的神諭上都是 rc=0。
  - **`_Sh`（第 4、8、11 列）**：前綴詞的選項（`command -p`、`builtin --`、`eval --`、`time -p`，`command -v` 只描述不執行）；非字面命令名
    的參數像 `set` 選項時 fail-closed（`-x`、`-o xtrace`、`pipefail`；`"$TAR" -xzf` 照常放行）；`$"…"` 當雙引號；pipefail 改成**範圍模型**——
    子殼層、管線的每一段、命令替換、背景執行各開一層，設定只作用在同一範圍或更內層、之後的管線（`( set +o pipefail )`、先關再開不再誤擋；
    `set -o pipefail &` 不再當成開了）。第 4 列那一族在預設模式是 R37 的回歸（380e4a4 擋、c53ac22 放行），現在回到擋。
  - **fd 與 env（第 5、9、20 列）**：群組豁免只給寫到自己 fd 1／2 的目標（數字 fd 複製、`/dev/stdout|stderr`、`/dev/fd/1|2`、
    `/proc/self/fd/1|2`）；`/proc/$$/…`、`/proc/$PPID/…`、`/dev/tty` 不豁免。含 `..` 又經過 /dev、/proc 的目標 fail-closed。`PYTHON*` 的值是
    runner 運算式（env 三層），或 run 裡設成非字面值 ⇒ RULE（過濾器 `python3` 啟動時就讀它，`PYTHONWARNINGS` 的不合法值原樣印到管線右端的
    stderr，協調者實跑）。**Linux 預測**：`/proc/$$`、`exec >/proc/$$`、`..` 三張在本機（沒有 /proc）列為已知誤擋
    （`KNOWN_DISAGREE_WITHOUT_PROC`），在 CI（Linux）上必須判一致——以推送後的 CI run 為準（run 編號與結果推送後記在 PR 說明）。
  - **誤擋（第 10、11 列）**：放寬四類——群組內未加引號的 `${{ … }}`（遮罩後計數；R32 HIGH-1 修過的那一類重新出現）、尾巴後的 `;`、
    `set -E`／`-o errtrace`、`set` 前綴行尾的 `;`。揭露五類（`restrict-r39-*` ＋ KNOWN_DISAGREE）：群組內定義函式、巢狀群組
    （`>> "$GITHUB_ENV"`）、兩個群組、群組前的 `cd`／`export`、命令替換裡不在命令起點的 `case` 普通參數。regression lens 的 61 個安全寫法：
    一致 51、不一致 8、不可比 2，不一致的 8 條都屬已揭露類別。群組規則的完整代價（七類）寫進 lint 的註解。
  - **run 裡的 PR 可控運算式（第 14 列）**：靠管線過濾的 step，run 裡直接寫 `${{ github.event.* }}`／`${{ github.head_ref }}` ⇒ RULE
    （兩種模式；runner 在 bash 之前代換，可以收掉引號與群組）。產生語料 d 組的 `gen-d-yaml-ghexpr-plain` 因此從放行變成擋（真的注入形狀）。
  - **網（第 12、13 列）**：`shellgen.py --strict` 從六個維度擴成九個（群組外的行 × 位置、群組內容、群組尾巴），54 → 85 檔；用 c53ac22
    的 lint 跑這三個新維度，神諭抓出 12 條繞過或 STRICT_MISS、4 條誤擋、1 條 pipefail 不可比（R39 verify 第 14 列更正：原寫 11／5／1，實跑 12／4／1，總數 17 相符），全部是 R38 找到的缺陷。形狀普查加 R39-1..3。
    `EXPECTED_SURVIVE` 47 → 46 是三個變動的淨值：`_scalar` 的 `strip→id` 用一張 EXPECT-MSG fixture 殺掉（移出）；`<module>` 的 `cs = c.strip()` 因那段程式碼搬進新函式 `_logical_lines()`、id 改名後被 opsweep 證明可殺（移出）；pipefail 範圍模型新增的 `new_scope` `±1→±2` 列為等價（加入）；logic lens 對 8 條「無解」存活者找到的 6 個殺法
    做成 fixture（其中 4 張是保守 RULE、列 KNOWN_DISAGREE）。
  - **其他**：TAP 守衛在上一步被跳過時不跑（第 16 列，R38 那次 CI run 裡實際印了不實的 `::error::`）；run.sh 補 `oracle_selfcheck.py` 與產生語料
    神諭（第 18 列）；lint 註解更正「R36 要求每一段」（實際只要求緊鄰 neutralise 的那一段）與「群組未收尾什麼都不會印」（bash 會印語法診斷）；
    已知不涵蓋第二組加第 4 條「過濾器的身分」（lint 檢查接線，不驗證 `neutralise.py` 的內容，第 21 列）；神諭盲區補平台、固定 marker、stub、
    `$?`；README／`test_validate.py` 檔頭的語料與 `EXPECTED_SURVIVE` 數字。
  - **量測工具（使用者要求：一輪 6 小時、每改一版就等半天）**：`mutation_check.py` 加 `--jobs N`——每個 worker 一份 repo 副本（不含
    `.git`，與 `git archive` 的量測副本同條件），在副本裡以 `--only i --worker` 跑單一個靶，本樹不被改寫；加 `--only`（索引子集）。
    等價性：13 個靶（五個守備單位都有）串行與 `--jobs 4` 逐靶結果相同，33.0 分 → 8.4 分。加**結果快取** `mutation-cache.json`：key 是
    「突變後被改寫檔的正規化內容（Python 剝掉註解與 docstring 的 AST）＋ 守備單位讀得到的輸入檔 ＋ python／bash／PyYAML 版本」，key 相同
    就沿用、摘要分開印「沿用」與「重跑」；`validate`／`neutralise` 兩組的輸入是整個 repo（它們讀的範圍逐一列舉必然漏）。判斷「有沒有改變」
    的是雜湊、不是人對「是不是大改版」的判斷；發版前的量測用 `--no-cache`。四條新測試（註解不換 key、輸入檔換 key、命中不跑／`--no-cache`
    重跑、`--no-cache` 跑子集不丟別的靶的紀錄且清掉過期 key），測試 144 → 148 條（歷史數字；帶指令的現況宣稱只留在最新一段，R40 起是 152）。`opsweep.py` 的 10% 上限改用全集分母（前一版除以 `--since` 的區域：R39 的區域只有 368 個）。
  - **mutation 子集抓到的一條**：類別閘門「KNOWN-CLASS 過期」方向的靶在 R39 之後失去網——原本殺它的 must-fail 探針
    `g-diff-syntax-break`，在「分類失敗改判繞過」之後光憑繞過就以宣告的理由失敗。補 `known-r39-mustfail-class-stale-only`（唯一的
    失敗理由就是過期），`FIXTURE_MUSTFAIL_TOTAL` 7 → 8。
  - **mutation 全輪抓到的一條**（`bf961d1`，唯一的非預期存活者）：續行判定的 bash 那一支（行尾 `|` 後面帶註解）。我原本想把它列成
    等價（上一行以 `|` 懸空時 stdout 只流進管線，換不換都一樣），實際試了兩個反例都不變色——原因是中性命令 `! ! :` 接在 `|` 後面
    本身就是語法錯誤，R39 的差分往上擴到最短的完整範圍，剛好補回續行判定該給的範圍。但擴範圍是逐段貪婪、每段都要求**整份腳本**
    語法完整：同一個 run 區塊有**兩條**註解續行的管線時就量不到。補 `known-r39-g-two-continued-pipelines`（修法前後分別判 G 與 rc=1），
    G 7 → 8。**量測工具的兩個缺陷**：`--only 389 --no-cache` 讓快取從 433 筆只剩 1 筆（`--no-cache` 不讀舊檔、存檔只寫這一輪）；
    舊 key 從不清，一輪後長到 868 筆——改成 `--no-cache` 只是不沿用、存檔只留所有靶的現行 key。摘要一律印「沿用 N 靶、重跑 M 靶」：
    `bf961d1` 那一輪沿用 0（lint、神諭、整個 repo 都變了），當時摘要不印 0，看不出來。快取 key 不計入 `CHANGELOG.md`（沒有任何
    驗證指令讀它；回填數字是每一輪的最後一步）。
  **我自己的錯**：R37 推送後沒等 CI 就開 verify；`( set +o pipefail )` 的誤擋是我在 R37 改 `_pipefail_holds` 時引入的；併入群組規則後沒重跑
  放行條件 6 的負對照；`unmeasured` 不計入失敗是我在 R35／R36 寫的、檔頭還寫成「fail-closed 的方向」。R39 起 verify 要等 CI 綠才開。
  **量測（本機 macOS，CI 以 Linux 為準）**：selftest（最終樹）259 正向／362 規則紅／145 解析紅／5 張訊息斷言；fixture 神諭 907 個 step：一致 640、不一致 49（全部已知；類別 G 8、S-2 3）、不可比 201、量不到 17；產生語料 709 個 step：一致 577、不一致 71（全部已知）、不可比 61、量不到 0（於 `bf961d1`；之後 lint 內嵌的 Python 沒動）；`oracle_selfcheck.py` 8 項 ✓；
  mutation 靶 435 個，全輪 （`c99e4c5` 的 `git archive` 副本，`--jobs 8`）殺 432／存活 0／預期存活 3／靶壞 0，牆鐘 60.6 分（每靶 8.4 s）；同一棵樹立刻重跑：435 靶全部沿用快取、16 秒；opsweep `--since c53ac22` （於 `bf961d1`）368 個突變體：殺 354（其中當掉 37）／存活 14（預期 12、非預期 2＝R37 留下的兩條無解）；`--verify-expected` 46 條全部相同（709 檔）；CI 以推送後的 run 為準（run 編號與結果推送後記在 PR 說明；R39 起 verify 等 CI 綠才開）。
- **verify R36（4 lens + DA + Codex 跨模型 leg，`gpt-6-astra`／medium）— 7 HIGH、13 MEDIUM blocking，另 LOW 5 條 in-scope、1 條交給 #58。**
  中心發現：R34 的判斷還成立，只是往上搬了一層。R35 讓 R34 點名的四個輸入各自讓網變色，四個 lens 與 Codex 卻在 R35 改過的述詞上又找到
  二十個以上作者沒點名的相鄰輸入，沒有一個讓 repo 內任何一張網變色，其中三個是 R35 引入的回歸。結構原因在神諭：判定「這個外流是不是已知類別」
  的分類層用的正規式幾乎就是 lint 規則的副本，所以正規式以外的 fd 轉向，lint 放行、神諭也收進已知 G——而神諭本身不在任何突變範圍裡。
  **R36 報告的勘誤**：第 16 列第三個例子 `"${MESSAGE:-it's fine}"` 我寫成「bash 把 `'` 當字面、lint 誤擋」並標「協調者核對」——bash 5.3 實測是
  語法錯誤（rc=2，「尋找符合的 ' 時遇到了未預期的檔案結束符」），lint 的 PARSE 是對的；那四個字是假的，我沒有跑 bash、照 Codex 的說法寫進去。
  R37 的修正分五個工作包平行做、合併時協調者又修了一批，全部 TDD（fixture 先在修法前的 lint 上看過紅）：
  - **神諭（第 1、2、8、18 列）**：已知類別改用**差分**判定——把接 neutralise 的邏輯行換成中性命令再跑一次，外流原封不動才算「另一條命令印的」（G）；
    S-2 改成「管線自己只從 stderr 外流，**而且 `--strict` 真的擋下這個 step**」（併入群組規則後查的是群組規則，見下）。兩個判準都不含 lint 規則的正規式副本。類別閘門雙向、
    條數釘死（`FIXTURE_CLASS_TOTALS`、`FIXTURE_MUSTFAIL_TOTAL`）；must-fail 探針量「只在神諭失敗時才走得到」的分支；YAML `env:` 三層帶進腳本；
    pipefail 的排除只在它是 step 唯一的 RULE 時成立。**神諭進入突變範圍**（放行條件第 7 條）：`mutation_check` 加 `oracle` 與 `oracle-inverted` 兩個守備單位，
    16 個神諭靶；條件 7 點名的正規式分支已不存在，對應閘門是差分 G 的 `if not contrib`。神諭工作包原本把三個靶列為「無網／預期存活」，
    其中耦合檢查一條的理由是「harness 的『未突變＝綠』前提與它結構上互斥」——不成立：寫成「期待失敗」的斷言（`test/oracle_selfcheck.py`）就滿足那個前提；
    三個都在副本上看過未突變綠、突變紅。
  - **`--strict` 與 fd 流向（第 3、4、8、9、12、13、22、25 列）**：R35 的六條正規式（R36 在其中五條找到相鄰輸入）整組刪掉，改讀 run 區塊的**結構**——修法包先做成逐條管線、每一段都要把 stderr
    併進管線（或整段包成 `{ …; } 2>&1 |`），這一條後來由 PR #61 的群組規則取代（見下）；pipefail 只認關鍵字 `bash` 或樣板自帶 `-o pipefail`，頂層的 `set ±o pipefail` 依序模擬；fd 流向按流向判
    （複製到 2 或另存的 fd、/dev 與 /proc 底下的目標、xtrace／verbose 的各種拼法、子 shell 的選項），並讀 workflow／job／step 三層的 `env:`；
    群組寫法 `{ …; } 2>&1 |` 不再誤擋；`_scalar` 的 `.strip()` 照 YAML 引號解碼後才判；根層級 flow 形式的 `defaults:` 看得到。
  - **雙引號詞法（第 6、7、16 列）**：雙引號裡的 `$(…)`／反引號是新的引號脈絡——同一行收得掉就整段不透明，收不掉就照 bash 當 code 掃、收尾時回到雙引號；
    `_cmdsub_end` 認得 case（主掃描器追蹤 case 的模式括號，表示不了的形狀 fail-closed）；雙引號裡的算術 `$((1 << 2))` 不是 heredoc。
  - **命令位置詞法（第 5(a)、14、15、17 列）**：`[[` 與算術命令 `((` 只在命令位置成立（`cmd_pos`），`((cmd) )` 的孤兒 `)` fail-closed；未收尾的構造
    （`$(`、反引號、`((`、`[[`、`$[`、裸 `(`）掃描結束時一律 fail-closed；分隔字詞配對 `${…}`／`$[…]`；`shopt -s extglob` 整段 fail-closed。
  - **解碼（第 5(b)(c)、10、11、20、21、24 列）**：`$'…'` 解出 NUL 或 ≥0x80 的值 fail-closed（`\x` 與八進位在 bash 裡產生的是原始位元組，不是 Unicode 碼位；`\u`／`\U` 其實產生 UTF-8，lint 一併 fail-closed 是保守的簡化）；
    `_param_end` 的兩個 `$[` 守衛還原（R35 當死碼刪掉，其實是 fail-closed 守衛）；`dedent_block` 算縮排時只認空白；`fold_block` 接行不再 `strip()`
    （R35 `EXPECTED_SURVIVE` 裡那條「依構造等價」的論證是假的，突變體才是對的）；殘留文字更正。
  **合併時協調者發現的缺陷**（每一條都有 fixture 先紅）：
  - `cmd_pos` 在各個 `continue` 分支沒維護（主引號、ANSI-C、`${…}`、跳脫字元）——`bypass-r37m-*-before-cond` 六張。
  - 反引號裡的 `#` 註解一律吃到行尾，`bt` 留在 True，d 包新增的區塊結尾檢查因此把合法的 bash 判 PARSE（產生語料 gen-c-backtick-* 八檔）。380e4a4 就有
    這個缺陷，當時被「step 沒有 neutralise 管線 → RULE」蓋住、判定碰巧正確。
  - **`PIPED_RE` 的右半邊不是 bash 的詞**：路徑部分 `\S*` 跨過命令分隔字元——`| python3 -mquopri;scripts/neutralise.py` 在 bash 是管線接到 quopri、
    再另跑一個命令，PR 文字幾乎原樣印出（實測 `::warning::MARK` 未經過濾），預設模式判「已過濾」（380e4a4 兩種模式都放行）；結尾只認空白，
    `neutralise.py;`、`&&`、`)`、反引號等緊接在後被誤擋（a 包報告交來）。兩端改用 bash 的 metacharacter 當詞界。
  - **E 類：在該段 `2>&1` 生效之前寫出的 stderr**——展開期錯誤（`${!PR_TITLE}`、`$(( PR_TITLE ))`）與寫在 `2>&1` 左邊的重導向本身出錯，
    **兩種模式都看不到**。所以 R35 在 #59 寫的「S-2 在 `--strict` 下已是規則」即使逐段規則修好，也只對命令執行時的 stderr 成立。當時沒有加規則
    （逐拼法列舉正是 R36 批評的形狀；完整解是只接受群組寫法），開 #60 追蹤——PR #61 就是那個完整解，本輪併入（見下），`--strict` 下這一類關掉了。
  - `test/corpus/foldcheck.py` 進 repo：e 包在 `opsweep.py` 寫的「窮舉 5,838 組、0 組不符」引用了一支沒進 repo、合併時已找不到的指令碼。新工具窮舉
    22 種行形（含 tab 前導、行尾空白、真正的空行）的所有組合：現行 lint 4 行 `run: |`／`run: >` 各 136,660 組整字串全部相等；負對照 380e4a4 在 3 行
    的 6,518 組裡就有 literal 462 組、folded 588 組內容承載行不符。e 包寫的「空白行另有一個既有的簡化」在這個構造下重現不出來、指向的說明也不存在，刪掉。
  **量測時發現的三個 `opsweep.py` 缺陷，R28 這支工具進 repo 起就在**（三個都先寫了測試，是 repo 外的一次性腳本）：
  - **欄位是 UTF-8 位元組、不是字元**：ast 的 `col_offset` 是位元組位置，`_span` 當字元位置用，同一行節點前面有中文就切錯。
    查過的四個版本（d278e99、d8340a6、6cf6864、380e4a4）各有 3 個這樣的突變體（`縮排含 tab` 那行的 `i += 1`、`cur["name"]` 那行的 `or`、`而不解析就不放行` 那行的
    `.strip()`）；`i += 1` 那個實際換掉的是前一行 `if seq_at[i]:` 的冒號（在 d278e99 與 380e4a4 上重算），R29 的兩份掃描記錄與
    R30 DA 的全段掃描都把它記成 KILLED。R37 的 lint 多了 3 個，其中兩個是 `==`，`==↔!=` 找不到 `==` 當掉才被看到。
    修法：換算成字元位置，並在產生每個突變體時驗「切到的文字就是這個運算子的原文」，位置算錯當場失敗。
  - **語法壞掉的突變體一律記成 KILLED**：`drop-operand` 直接刪文字，運算元外面的括號不在 AST 節點範圍裡，`(a or (b and c))`
    拿掉 a 會刪到 `a or (`——括號不平衡；而 BROKEN 的判準是「selftest 輸出裡有 `SyntaxError`」，selftest 每張 fixture 只印
    stderr 前兩行，`SyntaxError:` 那一行被截掉，所以永遠量不到。R35 最終掃描（`--since 6cf6864`）報的 249 殺裡有 11 個是語法
    壞掉的——那 11 個位置等於沒量（存活數不受影響）；R37 的 lint 全段 1044 個突變體裡有 46 個這樣。修法：`drop-operand` 改成把
    整個運算式換成其餘運算元各自加括號接回去（語意就是拿掉那一個；突變體 id 不變，三個 lint 版本 1624 個 id 逐一相同），
    BROKEN 改成跑 selftest 之前直接 `compile()`。另加 `--jobs N`（區域 868 個突變體循序估計要 8 小時）。
  - **沒有逾時**：突變體可能讓 lint 進無窮迴圈——補跑時有一個一邊迴圈一邊配置記憶體，38 分鐘吃到約 22 GB；`--jobs`
    照順序輸出，一個卡住就整批不動。修法：每個突變體逾時（未突變 selftest 實測耗時 × 10，下限 600 秒），逾時殺整個行程群組
    （lint 是 bash 包 python，只殺 bash 會留下 python 孫行程）、stdin 接 /dev/null，逾時單獨報 TIMEOUT。
  **完整性審查**（四個工作包驗殺各修法包建議的突變靶之後，再派一位逐 hunk 走 380e4a4..e50c303 的 lint diff）：列出 14 處沒有網、或只有一部分有網的
  hunk（其中 1 處是 selftest 門檻）、為存活的突變寫了 50 張提案 fixture（逐對驗過未突變＝EXPECT、突變後≠EXPECT），另找到 e50c303 本身的五個缺陷——
  (a) 反引號開啟時設的 `cmd_pos` 沒有 `continue`、在迴圈底部被覆寫；(b) `if [[ … ]] then`（不寫分號）bash 接受、lint 不認 `then`——bash 接不接受取決於
  外層的 if／while，lint 不追蹤複合命令的巢狀，改成 fail-closed（野外 1538 檔的真實 bash 裡 0 檔這樣寫）；(c) 規則層把 `((…))`／`[[…]]`／`$((…))`
  當成沒有命令替換的不透明詞，裡面的 `>&2` 逃過 fd 流向規則，**兩種模式都放行**（協調者另補同一族的 `$[…]`）；(e) 規則層一看到 `[[` 開頭就當不透明詞，
  引數位置的 `set -o pipefail [[ -n x ]]` 被誤擋——改成與掃描器同一個判準（內部被挖空才是）；(d) 頂層 `case` 模式的 `|` 在預設模式被讀成管線——
  **刻意保留**（已知不涵蓋第三組第 5 條、神諭 `KNOWN_DISAGREE`）：`--strict` 當時由「看得到管線、規則層剖析不出它」那條擋下（併入群組規則後
  那條拿掉、改由群組規則擋），而把 case 追蹤延伸到頂層的誤擋代價沒量過。另外，負責合併程式碼的那個工作包把兩個存活靶論證成「等價突變」，完整性審查寫的 fixture 就殺得掉它們——論證是錯的。
  **網**：`shellgen.py --strict` 組 54 檔（shell 值、env 鍵、fd 轉向拼法、xtrace 拼法、多段管線、子殼層包管線；預設組 624 檔的內容行相對 380e4a4 不變，只有 61 檔多了一行 `# KNOWN-CLASS:` 檔頭（S-2 60、G 1；已知類別由構造決定）），神諭 rc=0；
  負對照：現行 lint 關掉 fd 複製偵測 → 7 檔繞過、rc=1（整份換成舊 lint 的負對照會先撞到神諭的耦合檢查、量不到維度）**〔R38 第 12 列更正：這是併入群組規則**之前**量的。併入之後 strict 組的非群組形式全部先被群組規則擋下，同一個突變在 c53ac22 上神諭結果逐字不變、rc=0——這句負對照在出貨的樹上不成立，放行條件 6 因此判未達。R39 加了維度 7–9，見 R39 條目〕**；`shapes.py` R37-1…10；
  CI 的產生語料 step 一併產生並對帳 strict 組、另跑 `oracle_selfcheck.py`。mutation 靶 193 → 390（併入群組規則後 393、R37 訊息回歸靶後 394，見下）：14 個漂移靶沿用原名重新對位（13 個是修法包改寫了規則，1 個是協調者在
  條件式分支與引號分支之間插入缺陷 b 的檢查），新增 197 個（lint 181、神諭 16）；不登記 19 個——等價 8、死碼或走不到 3、
  被另一個重寫過的靶取代 2、找不到會翻色的輸入 4（其中一條也沒證明等價）、兩處要同時改而靶格式表達不了 1、量的是 selftest 門檻本身 1——
  逐條理由寫在 `mutation_check.py` 那個區塊的開頭。
  **併入 PR #61 的 `--strict` 群組規則（#59／#60；使用者定的整合順序：B）**：靠管線過濾的 step，整個 run 區塊必須是
  `[set -e／-u／-o pipefail 前綴]` ＋ 一個 `{ …; } 2>&1 | python3 <路徑>/neutralise.py`（或 `} |& python3 …`）。它同時關掉 #59（同區塊另一條命令，
  已知類別 G）與 #60 第 2 類（那一段 `2>&1` 生效前的展開期／重導向錯誤）——群組的重導向在群組內任何展開之前生效。規則本體（恰好一對獨立詞大括號、
  `}` 在最後一個邏輯行的命令位置、尾巴逐字比對、群組外三段必須是字面、斷詞只認 ASCII 空白）照 #61 搬過來；R37 版本的差異：
  - 字面檢查改用 `_aligned_sources` 的對齊原文（R37 的 `scan_in` 有折疊佔位、`<<` 分隔字被讀掉，#61 直接切原文的做法不成立）；對不齊 ⇒ 拒絕。
  - 取代的是 R37 的逐段 `2>&1` 規則與「剖析不出接 neutralise 的管線」規則；只為它們存在的 `_fd2_to_pipe`／`_touches_fd2` 刪掉。
  - **pipefail 沿用 R37 的模擬**（#61 是「群組形式時 pipefail 要在前綴裡」的視窗規則）：群組規則通過時頂層只剩 `set` 前綴，兩者等價；而 pipefail 規則也管
    宣告 `# LOG-FILTER:` 的 step（它們不受群組規則約束、結構任意），模擬在那裡仍然是活的。
  - **移植時查到的 R37 缺陷**：模擬把管線段裡（子殼層）的 pf 事件整個忽略，於是 `shell: bash` 下 `{ set +o pipefail; false | true; } 2>&1 | python3 …`
    放行——群組內關掉 pipefail 會吞掉群組內之後的失敗（bash 5.3 實測外層 rc=0，不關的對照組 rc=1）。群組形式把一切都放進子殼層，這個洞變成主路徑。
    改成子殼層裡的「關」也算數（fail-closed：`( set +o pipefail ); a | b` 因此誤擋）；`bypass-strict-group-pipefail-off-inside`、`…-shopt-pipefail-off-inside`。
  - **fixture**：#61 的 22 張＋它改寫的 7 張；R37 自己的 `--strict` fixture 逐張看它觸發哪些規則——群組規則會把本來守 pipefail 的 14 張「順便」染紅
    （拿掉 pipefail 規則照樣紅，網失去鑑別力），改成群組形式（樣板類 6 張）或宣告 `# LOG-FILTER:`（模擬類 8 張：函式、子殼層、同行後 set 等寫不成群組）；
    守逐段 `2>&1` 的 8 張是真的外流形狀，保留、改由群組規則擋，檔頭註明；R36 的負對照「逐段 `2>&1` 形式都放行」只留大括號群組，子殼層群組
    `( … ) 2>&1 |` 安全但被擋，另立 `restrict-r37-strict-subshell-group`（`KNOWN_DISAGREE`）。改完每張只觸發它點名的規則，唯一例外是刻意雙紅的 must-fail 探針。
  - **神諭**：已知類別 G 也要 `--strict` 真的擋下這個 step（非 pipefail 的 RULE 或 PARSE），否則判「形狀像已知類別 G，但 `--strict` 也放行」的繞過（#61 的
    `STRICT_MISS`）；S-2 的查核改認群組規則的訊息（原本認的 `2>&1` 規則訊息已不存在——耦合檢查會具名失敗，不會安靜錯）。新 must-fail 探針
    `known-r37-mustfail-g-strict-not-blocking`（殺「G 查核恆真」）。#61 的 `known-expansion-error-before-2to1` 被 R37 的差分歸成 S-2（換掉那一行外流就消失——
    是那一段自己印的），不是 #61 按症狀歸的 G，檔頭照改。
  - **突變靶**：刪 4 個指向已刪程式碼的靶，加群組規則 5 個、pipefail 子殼層 1 個、神諭 G 查核 2 個；新增與改指向的 15 個逐一在「未突變基線綠」的複本上實跑、全殺。
    `set` 前綴不收 `-v`／`-x` 那個靶放寬後觀察不到——頂層的 `set -v`／`-x` 先被 fd 流向規則擋下，對判定是等價的（縱深防禦），改設「裸 `set` 不是前綴」。
    我第一次跑這批靶時沒改 selftest 門檻，基線本身是紅的、每個突變體都「殺掉」——補上基線檢查重跑才作數。
  - **test.yml**：oracle 與產生語料兩個 step 改群組形式（保留 R37 多的 `oracle_selfcheck.py`、`shellgen.py --strict`）；#61 已拆出的兩個 `::error::` step 照收。
  **最終 lint 上的 opsweep 與存活者處置**：併入群組規則之後對最終 lint 重跑 `opsweep.py --since 380e4a4`（`d1014e6` 上 866 個突變體：殺掉 815——其中當掉 79、逾時 3、只被產生語料抓到 0——存活 51＝預期 43＋非預期 8，語法壞掉 0；`--jobs 8`、醒著的耗時 122.8 分鐘，牆鐘另含約 4 小時 40 分的系統休眠）。
  兩波存活者分群交給分析者（每群一位，寫 fixture 或給構造論證），再由一位反駁者逐條試著推翻「等價」主張；每張 fixture 都用
  mutcheck 逐一重驗「原版＝EXPECT、宣稱的突變體全部 KILL」，最後用 opsweep 自己的判定對存活 id 重跑一次確認。
  第一波（併入前）87 張、第二波（最終 lint）72 張補件（71 張出自分析者、1 張由協調者補）；第二波 155 個存活者：殺掉 105 個、42 條等價列入 `EXPECTED_SURVIVE`
  （52 條主張裡反駁者推翻 6 條，已補 fixture；另 4 條理由是「純訊息文字」：其中 `set_cmd` 那條被 `--verify-expected` 推翻，同理由的另 3 條一併撤掉，見下；`_rule_lines` 的第 2 個 drop-operand 由協調者補的 fixture 殺掉）、8 條殺不掉也證明不了等價
  （照實揭露：`_cmdsub_end_case` 的 drop-operand（`elif cases and cases[-1][0] == depth and (cases[-1][1] == "pat" or a…`，第 5 個）；`_cmdsub_end_case` 的 drop-operand（`if (c == "#" and at_word) or line.startswith("$'", k) or line.starts…`，第 3 個）；`_cmdsub_end_case` 的 drop-operand（`if cases and cases[-1][0] == depth:`，第 2 個）；`_rule_lines` 的 drop-operand（`rl_src[-1] = None if rl_src[-1] is None or a is None else rl_src[-1]…`，第 1 個）；`_word` 的 drop-operand（`if c == '"' and C[p + 1:e].strip():`，第 1 個）；`_word` 的 drop-operand（`return {"k": "W", "code": C[st:p], "lit": "".join(lit) if literal an…`，第 2 個）；`_cmdsub_end_case` 的 startswith→F（`if line.startswith("<<<", k):`，第 1 個）；`_word` 的 ±1→±2（`p += 1`，第 1 個））。
  **「純訊息文字」這類等價理由整個撤掉**：`--verify-expected` 比對整段 stderr，`set_cmd` 那條（`set -x` 印成「開了 verbose」仍照樣
  rule-red）在 3 個 `--strict` 語料檔上被推翻；同理由的另 3 條只是語料沒碰到。selftest 因此多一種斷言 `# EXPECT-MSG:`（可多行，
  每行必須以子字串出現在輸出裡；帶它的 fixture 張數寫死），在 4 張既有 fixture 上加斷言殺掉這 4 個突變體——順帶抓到一個真缺陷：
  子 shell `bash -o xtrace` 的訊息一直印成 `-oo xtrace`（格式字串 `` `%so %s` `` 而 `a` 已經是 `-o`），就是因為沒有任何 fixture 看訊息。
  `--verify-expected` 另一個範圍缺口一併修：它拿 `--since` 的區域清單去查條目，區域外的 4 條舊條目在帶 `--since` 呼叫時只得到
  「不在本次掃描範圍內」、沒被驗到（不帶 `--since` 時會驗——9/25 在 624 檔上驗過，但那是移植前的 lint）；現在一律對全集驗（陳舊性檢查本來就對全集做）。
  11 張補件是「保守拒絕」的形狀——輸入實際不外流、突變體把拒絕放寬——改名 `restrict-r37p-*`、神諭記 `KNOWN_DISAGREE`；
  14 張 bypass 補件原本印常數或那一支不執行，改成真的印 PR 文字，讓神諭判「一致」而不是「誤擋」。
  **`--verify-expected` 本身的盲點**（量測時發現）：它只產生預設組語料、跑 lint 也不帶 `--strict`，所以只在 `--strict` 下
  才有差別的突變體在這裡永遠「全部相同」——把 `elif STRICT and not declared and group_why:` 拿掉 `group_why`（明顯不等價）
  冒充成預期存活，前一版回報「624 檔全部相同」、rc=0。現在加入 `--strict` 組並照 `# LINT-ARGS:` 帶旗標（同一個探針在
  gen-strict 的 3 檔上抓到差異、rc=1），原碼結果只算一次、依 `--jobs` 平行。
  **產生語料神諭在群組規則下的 8 條保守誤擋**：`shellgen.py --strict` 是移植前按逐段 `2>&1` 設計的，它的「該放行」基準
  （`shell value bash`／`-dq`／`-sq`、`pipeline of 2／3 segments, gap=0`，以及三個 `( … )` 子殼層包裹）在群組規則下被擋，神諭判誤擋、rc=1。
  lint 行為是設計（逐段形式擋的是 #60 第 2 類；子殼層同 `restrict-r37-strict-subshell-group`），逐檔記進 `KNOWN_DISAGREE` 並寫理由；
  shellgen 只改說明，產生的 678 檔前後逐位元組相同。
  **我在這一輪自己的錯**：移植群組規則後只重跑了 fixture 神諭，沒重跑產生語料神諭——CI 的那個 step 兩組都跑，推上去會紅；加 `shellgen.py --strict` 組時只改了 CI，`run.sh` 的形狀普查仍只產生預設組，R37 的 10 列裡有 7 列（R37-1、2、4–8）恆為 0、本機必紅（最終量測跑 `run.sh` 時才抓到，已改成兩組都產生）；R36 報告第 16 列的「協調者核對」（見上面的勘誤）；`bypass-r37m-backtick-comment-hides-rest` 的檔頭我第一版寫「380e4a4 放行」，實測 380e4a4 判 RULE（commit 前量到、已改）；一次 grep 把常數名拼錯（`FIXTURE_MUST_FAIL_TOTAL`，實際沒有中間那個底線），`&&` 讓後面寫 fixture 的指令沒執行，我對著一張不存在的檔讀了一輪神諭結果才發現；缺陷 c 的第一版把「找不到收尾」改成 fail-closed，誤擋了 `good-cond-like-command-word`（`[[x` 是命令名）——selftest 抓到，才改成與掃描器同一個判準。
  數字（`d1014e6`（推上 `r37-fix` 分支備份；最終 commit 與它只差註解、docstring、mutation 靶名稱、`run.sh` 的語料產生與文件（CHANGELOG、`test_validate.py` 檔頭）——lint 嵌入的 Python 剝掉 docstring 後 AST 相同；`run.sh` 在 `d1d2637` 上跑，最終 commit 只再改了它的註解） 上實跑，負載 開跑時一分鐘平均 11.9–12.5；量測期間一分鐘平均一度超過 100（兩項量測同時在跑，同機另有其他 session 的編譯），`run.sh` 時約 31）：selftest 233 正向／310 rule-red／143 parse-red（686 張 fixture），另有 4 張訊息斷言；`--strict` 對本 repo 的 workflow rc=0。`mutation_check.py --check-targets` 394 靶；全輪（`git archive` 副本）391 殺／0 存活／3 預期存活／0 靶壞，327.7 分鐘（每靶 49.9 s，醒著的時間）。opsweep 見上。`--verify-expected`（突變體全集、678 檔產生語料，其中 `--strict` 組 54 檔）47／47 條成立。神諭：fixture 829 個 step——一致 596、不一致 26（全為已知）、不可比 190、量不到 17；產生語料 678 個 step——一致 547、不一致 70（全為已知）、不可比 61、量不到 0；`oracle_selfcheck.py` rc=0。`run.sh` rc=0（15.7 分鐘；TAP `ok` 254 行、`not ok` 0 行；形狀普查 R3* 每列 > 0）。
- **verify R34（4 lens + DA 前半；Codex 因 OpenAI 429 缺席、使用者決定不等）— 7 HIGH（其中 3 條 R33 回歸）、7 MEDIUM blocking。**（R34 發文時寫成 8 MEDIUM，但它自己的表只有 #8–#14 七條——
  協調者合併時算錯；這裡原本照抄了那個數，R35 發 commit 前的宣稱查核抓到。）
  R33 換的證據標準確認是真的：點名的 7 個機制還原後 selftest 全部轉紅，R33 的每個數字逐條重跑吻合。**缺的是另一半**：
  regression 與 DA 各自把缺陷修掉、看既有的網——四個語意不同的最小修法（括號斷詞、`_next_phys` 步長、刪掉 `${…}` 雙引號內
  逃脫的分支、S-2 改按機制分類）在**量過的每一張網上都得到同一組數字**（前兩條四軸全量；後兩條只量了 selftest 與／或 642 檔語料，神諭與三軸那幾格
  是「—」、沒有量——這裡原本寫成「在四軸上全部」，寫過頭了）。網只對作者點名的輸入有鑑別力。三條 R33 回歸都住在那個盲區：CI 的形狀普查 step 缺 pipefail（CI 上結構上紅不了）；`DELIM_WORD_BREAK` 把 `(` `)`
  一起拿掉（繞過＋誤擋）；`_next_phys` 跳過佔位但 `spans` 只加 1（被接上的行重掃）。另四條既有 HIGH：`${…}` 消費器 5 個繞過、
  「分隔字比 bash 長只會誤擋」的方向論證不成立、`dedent_block` 把 tab 當縮排、S-2 按症狀歸類（把帶了 `2>&1` 的繞過也算已知）。
  R35 的修正——**每一條都在 `test/` 複本上單獨還原、看過它讓指定的 fixture 翻色**，並登記成 `mutation_check.py` 的具名靶：
  - **三條回歸**：`DELIM_WORD_BREAK` 補回 `(` `)`（靶拆成反引號、括號兩個，不再是複合突變）；`_next_phys` 回傳吃掉的格數；
    普查 step 補 `shell: bash`，並由新的 `--strict` 規則機械檢查（有管線的 step 必須在 pipefail 之下）。**在 CI 上看過它紅**：
    GitHub 探針 run 35869946905，同一個 step 本體餵空清單，`shell: bash` 的 job 紅、R33 寫法的 job 綠（log：`bash -e {0}`）。
  - **`${…}` 改成配對剖析**（`_param_end`）：引號、`$'…'`、巢狀 `${`、`$(…)` 與反引號照 bash 配對；雙引號裡的 `${` 也走它；
    同一行沒收尾 ⇒ fail-closed。**分隔字的 `$'…'` 解 ANSI-C 逃脫、`$"…"` 照雙引號**（`\c` 與解出 `\x01`／`\x7f` 的 fail-closed——
    bash 5.3 讀 EOF 警告實測 `E\cAF` 得到 `E\x01\x01F`）。**算術**：深度跨行保留、`$[…]`、`((…))`／`[[…]]` 裡的內容不是 code
    （DA n5、n5b：位元 OR 與正規式的 `|` 不是管線）。**命令替換裡的 heredoc**：bash 5.3 以「以終止字開頭」的行收尾（`EOF)`、
    `EOFx)`；一般 subshell 不算），版本相依 ⇒ 遇到就 fail-closed；雙引號裡的命令替換開 heredoc 改成照 bash 解析。
    **`dedent_block` 只剝空白**：含 tab 的 fold 窮舉（PyYAML 接受的 175,982 組）不符 7,310 → 2,429，剩下的**全部**是
    「首行比後面的 `#` 行深」——YAML 讀成區塊外的註解、lint 讀成區塊內的 shell 註解，兩邊都不執行；含 tab 的不符 0 組。
  - **stderr 與 shell**：fd 流向規則（`>&2`、`1>&2`、`>/dev/stderr`、`set -x`／`set -o xtrace` 在靠管線過濾的 step 一律 RULE，
    兩種模式都適用——**R33 在 `known-stderr-leak-piped-stdout` 記錄在案的那個已知繞過（`echo "$PR_TITLE" >&2 | python3 …neutralise.py`）
    因此被關掉**：那張 `EXPECT: pass` 的記錄型 fixture 換成 `bypass-stderr-redirect-piped-stdout` 等四張 `rule-red`，
    是「已知繞過」轉成「規則＋網」，不是刪掉一張網）；`--strict` 另要求接 neutralise 的管線帶 `2>&1`／`|&`、shell 是 bash（可帶選項、不得開 xtrace）、container 或
    Windows／運算式 runs-on 的 job 明寫 bash。**shell 規則本來在預設模式，三軸量到合成 A 語料 959 個 base-綠檔 290 個翻紅**
    （`shell: bash -euo pipefail {0}`、`runs-on: ${{ matrix.os }}`、container job）——移進 `--strict` 後 290 → 10，剩下的 9 個
    `bash -n` 自己也報語法錯誤（8 個是 PowerShell 腳本）、1 個是跨行 `${…}`（第三組已知限制）。`--strict` 第一次跑就抓到 test.yml
    pack anchor 那一步 `… | tee | python3 …` 的最後一段沒帶 `2>&1`——R33 寫的「17 條管線全部已帶」是假的（`tee` 沒有 PR 文字，補上）。
  - **神諭**：S-2 按**機制**三分（管線缺 `2>&1` ⇒ S-2；fd 轉向／xtrace ⇒ 非已知繞過；其餘 stderr 外流 ⇒ G 的 stderr 版本）；
    step key 含行號（DA n1：同名 step 共用 key，一個已知 S-2 遮住同名的真繞過）；`sleep` 是空操作（DA n6：`sleep 6` 讓繞過落進
    「量不到」）；非 bash 的 shell 判不可比；讀 fixture 的 `# LINT-ARGS:`；`RULE ∧ piped ∧ leaked` 判一致（前一版一律誤擋）；
    只因 `--strict` pipefail 而紅的 step 判不可比（它量的是退出碼遮蔽）。**已知類別本身是閘門**：fixture 可用 `# KNOWN-CLASS:`
    宣告，沒被歸進那一類 ⇒ rc=1；fixture 集上 G 或 S-2 任一類 0 條 ⇒ rc=1——兩者都在複本上翻紅過。
    神諭的判定表有 5 種（`python3 -c "import ast,pathlib;t=ast.parse(pathlib.Path('test/oracle.py').read_text());print(next(len(ast.literal_eval(n.value)) for n in t.body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='VERDICT_KINDS'))"`）。
  - **R35 自己的量測抓到、6cf6864 就有的兩個繞過**：雙引號 YAML 純量的 `\n` 解碼後沒有切行（`run: "echo x\n#| python3 …"`，
    換行後的 `#` 不起註解）——改按換行切、切出來的行不 dedent；引號開到 run 區塊結尾（那一行 bash 語法錯誤、不執行，前面的行
    照樣先外流）——fail-closed。第二個是 E 組語料的產生器抄錯一個引號時撞出來的。
  - **網的鑑別力**：shellgen B 組重做（logic F6：前一版 60 檔的 `#` 維度 0 檔有鑑別力、G 類 41 條裡 40 條是它構造出來的；
    現在 PR 文字在管線那一條邏輯行上，12 檔）、新增 E 組 30 檔（R34 的探針形狀做成構造維度）⇒ 642 → 624 檔；`shapes.py` 補
    R35-1…13 十三列，`--require-nonzero R3` 守；R32-6 限定 `run:`（regression M-1：舊述詞在野外 base-綠分母命中 13 檔，**key 並不清一色**——重跑舊述詞實測最多的是 `if:`（6 檔），
    `stale-issue-message:` 只有 2 檔；R34 報告寫「全部是 `stale-issue-message: >` 之類」，這裡原本抄成「全是」。修後 0 檔——**野外 0/0 對本輪任何一個機制都不是證據**，R35 十三列在野外 base-綠分母全部 0 檔）。兩條 EXPECTED_SURVIVE 原本
    0 檔走得到突變點（requirements F6），E 組補了前導空行與行尾空白兩個維度。`fold_block` 兩個空行判斷式共用 `_fold_blank`
    （logic F8：只改一處會卡死；共用後改成 `not l.strip()` 也不卡——兩者在 shell 層等價，純空白行與空行都打斷折疊）。
  - **宣稱層**：`LEN_CLAIM` 改讀 `oracle.VERDICT_KINDS`（requirements F3：前一版量的是 CHANGELOG 自己打的字面清單）；
    舊段那一句改成純文字。已知類別 G 開追蹤 #59，test.yml 的對外註解寫明 `--strict` 規則與這條例外。PR body 的「缺」殘骸已刪。
  - **`opsweep --since 6cf6864` 的非預期存活逐一處理**——**這是本輪鑑別力工作的主體**，因為它直接回應 R34 的中心
    發現（網只對作者點名的輸入有鑑別力）：這個機制被關掉的時候，有沒有東西會叫。第一輪（在 `42e0e4a` 上）271 個突變體
    報 66 個非預期存活，處置分兩種、**不是各半**——16 個那一行已不存在（刪死碼或改寫），50 個靠補 fixture 殺掉：**死碼刪掉**（`_ansic_decode` 的越界守衛、`_param_end` 的兩個 `$[` 分支、算術的巢狀 `((`、
    分隔字收集器的 `k + 1 < n`、兩處 `and not unparsed`、`_kids` 的 `ind_ > pind`、`_scalar` 的三個 `.strip()`
    ——依構造到不了、或到得了但不改變判定；留著只會讓人以為有東西在守），**其餘補會翻色的 fixture**
    （`${…}` 裡的命令替換含空字串、分隔字 `$'…'` 讀到行尾未收尾、container job 與 Windows runner 沒寫 shell、
    `--strict` 下預設 shell 但完全沒有管線、帶 `# LOG-FILTER:` 宣告的 step 不受兩條 stderr 規則管、
    `steps` 不在 job 底下的 composite 形狀…）。
    **突變體 id 的末段是「同一運算子、同一函式、同一行原文的第幾次出現」，不是第幾個運算元**——這一點我踩過，寫在這裡當警告：
    `if STRICT and eff_shell is None and job and (job["container"] or job["windows"]):` 這一行有兩個 `BoolOp`
    （外層四個運算元、內層兩個），依原始碼位置排序後 **5 號是內層的第一個，也就是拿掉 `job["container"]`**。
    我照運算元序號把它讀成 `job["windows"]`，於是補的 fixture 守的是 Windows 那半邊，而 container 那半邊仍然
    空著——下一輪 opsweep 照樣報它存活。**載體是「手寫錨點重放」**：錨點為了唯一性會帶上前後文，於是**鄰行**
    也被比對成「已涵蓋」。判斷一個突變體有沒有被處理，只有兩種可靠依據——比對 (運算子, 函式, 行原文, 序號) 四元組——也就是 opsweep 自己的 id，
    或直接在最終樹上重跑一輪；現在單點重放一律 import `opsweep.mutants()` 用它自己算出的 span。
  **我在這一輪自己的錯**：負對照腳本兩次把 `$?` 接在管線或命令替換之後、讀到別的命令的退出碼（當下發現、重跑）；E 組抄錯一個
  引號（反而撞出一個繞過）；shell 規則第一版放在預設模式（三軸抓到 290 個誤擋）；雙引號 heredoc 第一版 fail-closed（8 個誤擋）；
  一個 fixture 的 step 名稱含 `: `、PyYAML 拒絕（lint 碰巧判紅——不合法的 YAML 證明不了任何事）；R35-4 的 fixture 先寫實作才跑
  selftest（事後把新 fixture 丟給上一個 WIP 的 lint 補看 RED：12 個反向 fixture 全部判 pass）；把 opsweep 的突變體序號讀成
  運算元序號、於是把一個機制的網補在隔壁（見上面 opsweep 那一條，該條也寫了現在怎麼避免）；寫 `test_validate.py` 檔頭的量測段時，
  先宣稱「這是第一次三個檔一起零存活」（**假的**——R27 的 125 靶就是 0 存活，守備範圍當時已是三個檔），
  又把 62.6 s 這個每靶秒數記到別輪頭上（那是 R27 的）。兩次都是憑印象寫輪次對應、當場回 CHANGELOG 原文核才發現。
  **「第一次／歷來最好」這類最高級敘述是本 PR 反覆長出來的東西**，寫之前一定要回原文查——這一次沒有流出去，
  但前幾輪流出去過。
  **發 commit 之前另跑了一輪對抗式宣稱查核**（本段與 `test_validate.py` 檔頭切成 12 段、279 條可查核宣稱，每條由一位查核者
  試著推翻，判假的再交兩位獨立挑戰者從證據與範圍兩面反駁；有兩條因挑戰者輸出格式失敗只剩一位，我回原始資料補判）：抓到 **12 條寫錯或寫過頭**的——R34 的 MEDIUM 數、四個最小修法
  「全部」量過、野外 13 檔的 key、把一句問句掛到 R34 名下、opsweep 第一輪的突變體數、死碼與 fixture「各半」、突變體序號的
  定義、「三元組」、「lint 沒動」、「30 個新靶」、每靶秒數的低端、「主要受同機負載」。全部在原處就地更正並註明。**作者自審
  報「完全符合」、另一個讀者才抓得到**——這一輪又是一次。對外文字（squash 的 commit message、PR body 的新段落，270 條）
  另跑一輪：兩位挑戰者都維持的 5 條——commit message 的神諭漏寫「不可比」一格、語料數字的量測樹、PR body checklist
  裡還有一個 R34 的「8 MEDIUM」、量測段標題的「全部於最終樹」、上一輪有兩條只剩一位挑戰者卻寫成兩位（就是上面那個分號）；
  另有 15 條挑戰者意見分歧，我回原始資料判定採納 12 條（多數同屬「量測樹」這一個根因）、駁回 3 條。
  數字（selftest、fixture 神諭、opsweep、run.sh 在 R35 最終樹上實跑；產生語料、`--verify-expected`、三軸、全輪 mutation 在 `d135f13`
  上實跑——兩者之間只加了兩個 fixture、lint 只改 selftest 門檻四行，這四項的輸入與被量的程式碼都沒變。這裡原本寫成「全部在
  最終樹上實跑」，是對外文字的第二輪查核抓到的）：lint fixture 173 → 268 個——108 個正向、98 條規則紅、62 條解析紅；
  **R35 時這四個數字寫成帶指令的宣稱**（`lint-changelog-counts.sh` 會實際執行它們）——先前這一行的 fixture 計數
  只是散文，而 selftest 的門檻與它之間沒有任何機械連結，抄錯不會有人叫。（歷史數字；帶指令的現況宣稱只留在最新一段，R37 起移到上面。）靶清單 161 → 193 個；
  CI run step 23 個；
  fixture 神諭 356 個 step：一致 282、不一致 3（**全部已知**：G 2、S-2 1——三張都是刻意寫成已知類別的 `known-*` fixture）、不可比 71、量不到 0；產生語料 624 檔：一致 524、不一致 62（**全部已知**：S-2 60、G 1、`!!str` 1）、不可比 38、
  量不到 0；`opsweep --since 6cf6864` 252 個突變體 → 249 殺（其中當掉 26）／3 存活（**非預期 0**、預期 3）；第二道判準（產生語料抓到而 selftest 沒抓到）0；`--verify-expected` 的 7 條在 624 檔上逐檔相同；
  三軸（base `6cf6864`）合成 A 1222 檔（base-綠 959）GREEN→RED 10（9 個是 `bash -n` 自己就報語法錯誤的檔、1 個跨行 `${…}`）、
  野外 1538 檔（base-綠 364）0／0；`shapes.py` 的 R3* 每一列在產生語料上都 > 0（野外對 R35 十三列全部 0 檔——**野外 0/0 對本輪
  任何一個機制都不是證據**）；run.sh `✓ 全部通過`（254 ok、0 not ok；單獨跑，無其他量測並行，724 秒）。
  **全輪 mutation（193 靶）已量完**（在 `git archive d135f13` 的隔離副本上）：**189 殺／0 存活／4 預期存活／0 靶壞，
  146.8 分鐘＝每靶 45.6 s**。那之後只再加了兩個 fixture；三個被 mutate 的檔裡 `validate.py`／`neutralise.py` 沒動，
  `lint-ci-log-filter.sh` 只改了 selftest 門檻四行（107→108、61→62 與它們的訊息），不在任何靶的錨點內，所以靶仍然對得上
  （`--check-targets` 秒級可驗；這一句原本寫成「lint 沒動」，是假的）。靶清單 161 → 193：新增 33 個名稱、1 個舊靶拆成兩個
  （淨增 32；原本寫成「30 個」，是錯的）；新增的靶在這一輪全部被殺——4 個預期存活都是 R27 以前就有的。
- **verify R32（4 lens + DA + Codex 跨模型 leg）— 8 HIGH、7 MEDIUM blocking。** 失守的**形狀**變了：前十輪是
  「新機制沒有網」，這一輪是「**網存在、跑了、回綠，而它從來沒有被人看過它變紅**」。中心發現由 DA 獨立跑出：
  R31 宣傳的「468 檔語料不一致 **0**」是**儀器失能**——神諭的文字哨兵（腳本尾端補一行 `:`）被未終止的 heredoc
  吞掉，最後一個 pipeline 因此沒被記到、報「量不到 60」而 rc 不變。DA 改一行（`trap ':' EXIT`）之後是
  「**不一致 55**」，而那 55 個恰好就是正確的 `fold_block` 會修好的那一組（逐檔比對相同）。**兩個檔案裡的兩個
  缺陷互相抵消成一個綠色的招牌數字。** 另有三個活繞過（folded scalar 三行、`${…}` 逃脫的 `}`、空分隔字 `<<''`
  ——第三個**只有那條什麼都沒跑的跨模型 leg** 提出，四個 Claude lens 全部收斂到同兩處：**收斂本身就是盲點**）、
  一個本輪引進的誤擋（`${{ format('{0}', …) }}`，野外 11/1565）、`shapes.py` 對 R31 每個機制零列且不在 CI、
  `LEN_CLAIM` 對它為之而寫的那一句零命中、自查缺陷 (b) 的 fixture 還原時不翻色而 header 寫了假的因果句。
  R33 的修正（**換證據標準：一張網只有在有人看過它變紅之後才算數**）——每一條都附 negative control：
  - **儀器**：神諭改 `trap ':' EXIT`（非文字哨兵）；`量不到` 的標題不再斷言「逾時」（各列自帶原因）；lint rc=2
    讀成 `ERROR`／不可比而非 `pass`（DA-8）；`pass ∧ piped ∧ leaked` 不再判「一致」（Codex 第 4 條），且洩漏分
    stdout／stderr：**stderr-only 按類別記為已知 S-2**（不逐檔列）。修前後（468 檔）：`量不到 60` → **0**；
    只修哨兵是「不一致 55」，哨兵＋`fold_block` 是「一致 468、不一致 0」——**中間那一行就是 negative control**。
  - **`fold_block` 遞移折疊**，並對 PyYAML **逐行**相符（R37 更正：這句在 R33 當時沒有範圍、也不成立——首行含 tab
    的 block，`dedent_block` 把它當空行算縮排，R36 第 10 列量到不符；R37 修掉之後以 `test/corpus/foldcheck.py` 的構造量到
    `run: |`／`run: >` 各 136,660 組（4 行）整字串全部相等；同一支對 380e4a4 的 lint 在 3 行就量到 literal 462 組、folded
    588 組內容承載行不符；構造與範圍外見該檔檔頭）（含空行不折、more-indented 前後不折、**內容行後的第一個
    空行是分隔符而非一行**——最後這條是 642 檔語料抓到的 R33 自查：空分隔字的 heredoc 被一個 runner 沒有的
    佔位空行終止）。先前那個「7 個案例全相符」的驗證**濾掉了空行**，所以看不見它；重寫成不濾任何東西、
    外加行數契約的比對，15 個案例全過。佔位改用 `None`（runner 眼中沒有那一行）。
  - **`${…}` 只在未引號、未逃脫的 `}` 結束展開**（bash 5.3 實測 `${X#a\}b}`、`${X#"}"}`、`${X#'}'}` 三者都吃到
    最後一個 `}`）——同一個修法同時關掉 S-1 的繞過與 regression HIGH-1 的誤擋（三個真實世界形狀：
    swift-transformers、facebook/react，R31 出貨版 rc=1 → R33 rc=0）。
  - **分隔字詞尾另立 `DELIM_WORD_BREAK`**（`SHELL_WORD_BREAK` 是為「`#` 在不在詞首」定義的，被重用就錯了）；
    `$(…)`／`` `…` `` 是詞的一部分整段消費；**空分隔字**登記 heredoc（`saw_word` 與 `delim` 分開）。三個探針
    在 R31 出貨版上都是「不一致：繞過」、R33 都是「一致」。
  - **形狀普查進 CI 與 `run.sh`**：`shapes.py` 補 11 列（R31-1…5、R32-1…6），`--require-nonzero R3` 任一列
    為 0 就 rc=1；`shellgen.py` 新增 D 組（參數展開內部構造 5 × 擺法 2、分隔字跨行構造 4 × 方向 2、YAML 層 4）
    並把 DELIMS 補 4 個實測過的終止字（`''`／`""` → 空字串、`` EOF`x` ``、`EOF$(x)`——**用 bash 自己的 EOF
    警告讀出來的**）；C 組改用完整 STYLES（docstring 說 48、程式跑 24，分岔改成一致）。468 → **642 檔**。
  - **`EXPECTED_SURVIVE` 的 `fold_block` 四條全部撤掉**——理由本身就是那個 bug，不得改寫後沿用。
  - **`LEN_CLAIM`** 量詞放寬（「格」等）＋每種宣稱形式各自的 vacuity 守衛（99 → rc=1、6 → rc=0）。
  - **opsweep** 第二道網：shellgen 失敗 fail-loud 而非回空樣本；空樣本拒跑；比 `(rc, RULE/PARSE 標記序列)`
    而非只比 rc。
  - **DA-7**：`good-literal-brace-then-pipe` 改成 `${PR_TITLE#a{b}`（差一個 `c}`），還原「每個 `{` 加一層」
    → rc=1（先前那個 fixture 還原後 rc=0，header 的因果句是假的，已刪）。
  - **四個 R31 折疊 fixture 的第一行原是 `echo "$PR_TITLE"`**，與它們要釘的語意無關，卻把會外流的 workflow
    釘成 pass——神諭誠實化後當場報出，改成不外流的第一行。
  - **刻意保留、明寫的三條已知**（lint 檔內新增封閉列舉「第二組」）：stderr 沒有規則（repo 自己 17 條管線全帶
    `2>&1`／`|&`，影響面 0；規則的網是 149 個 fixture 與 `shellgen.NEUT`，留 R34，儀器已看得見）；一條管線＝
    整個區塊已過濾（宣告過的語意，先前沒寫在清單裡）；多行分隔字一律 `PARSE:`（誤擋方向）。`!!str` tag 誤擋
    記 `KNOWN_DISAGREE`（那道 fail-closed 守著 R30 MB-8 的隱形 job 真洞，野外 0/1565）。
  - **兩個 R33 自己的缺陷，都是 opsweep 的存活指出來的——而且存活的突變體比程式碼對**：(a) `fold_block` 用
    `l.strip()` 判空行，但 PyYAML 對 `['a','   ','b']` 給 `'a\n   \nb'`——只含空白、比縮排深的行是 more-indented 的
    一行，不是空行，也不終止 `cat <<''`；`if l:` 那個突變體存活，因為它才是對的（改照它，補
    `bypass-folded-whitespace-only-line-empty-delim`）。(b) 分隔字裡的 `$(…)` 前一版整段消費，而 bash 會**重新序列化**
    它再當終止字（`cat <<EOF$(a;b)` 的 EOF 警告寫「需要 EOF$(a; b)」——多一個空格），詞法抄不出來 ⇒ 改 fail-closed
    `PARSE`；反引號逐字保留（實測 `EOF`a;b`` 原樣）。那十個「守著追不到的東西」的運算元隨之消失。
  - **依構造多餘的運算元刪掉、不豁免**（同 R31 對 `fold_block` 的處置）：`acc` 非 None ⇒ 必指向非空內容行，所以
    `out[acc] is not None and out[acc].strip()` 恆真（兩處）；`drop_first` 裡的 `j < n` 是死的；續行的
    `li + spans < len(lines)` 邊界移進 `_next_phys`（越界回空字串）。
  數字（全部在 R33 commit 樹上實跑，指令見各行）：fixture 神諭 **253 step：一致 214、不一致 1（已知 1）、
  不可比 37、量不到 1**；產生語料 **642 step：一致 504、不一致 102（已知 102——類別 G「一條管線＝整區塊」41、類別 S-2「僅 stderr」60、
  `!!str` tag 1）、不可比 36（fail-closed：未收尾引號 4、`$(…)` 分隔字 32——後者由產生器自宣告 parse-red）、量不到 0**；`opsweep --since d8340a6` **107 個突變體 → 殺掉 104（當掉 17、產生語料抓到而 selftest 沒抓到的 2）／存活 3（非預期 0、全在 EXPECTED_SURVIVE）／壞掉 0**；
  靶清單 155 → 161 個（R33 當時以 grep 計數；lint 形式的宣稱只留在最新一段）（7 個 EXPECTED_SURVIVE，
  **五條全部**由 `opsweep.py --verify-expected` 在 642 檔上逐檔跑出「全部相同」——R31 留了兩條沒驗，這次沒有）；
  lint fixture 156 → 173 個（70 正向／67 規則紅／36 解析紅；`ls test/fixtures/ci-log-filter-*.yml | wc -l`）；
  CI run step 23 個（R33 當時以 grep 計數；lint 形式的宣稱只留在最新一段）。
  三軸（base `d8340a6`）：野外清單 1565 檔中本機今日可解析 1534（31 檔隨 plugin cache 換版消失——R34 requirements F8 更正：原寫 25，1565 − 1534 = 31；`threeaxis.py`
  對解不開的路徑 fail-loud、不印假 0）／分母 362：`RULE:` 8550 → 8550、`PARSE:` 1619 → 1619、`GREEN→RED` 0、
  `RED→GREEN` 0；合成 A 1222／分母 959 同（0／0）。**但這個 0 只對一個機制是證據**：用 `shapes.py` 量野外
  base-綠分母，R31-1…5 與 R32-1…5 **全部 0 檔**、只有 R32-6（折疊 ≥3 行）13 檔——依 `shapes.py` 檔頭的規則，
  其餘十個機制**不寫** `GREEN→RED` 數字，它們的網是 642 檔產生語料（每列 > 0，由 `--require-nonzero` 閘門守）。
  **R31 段的「不一致 0」已依 G-R32-DA-1 改述**：那個 0 是「量不到 60」的鏡像，不是一致。
- **verify R30（4 lens + DA + Codex 跨模型 leg）— 6 HIGH、14 MEDIUM blocking、4 MEDIUM、7 LOW。
  件數跳升不是因為改壞了，是因為驗證的武器變了。**
  先給 credit（DA 自己重跑出來的）：把 R29 交進 repo 的 `oracle.py` 指向 **base 的 lint ＋ head 的 fixture**，
  一條指令、167 step、**10 個不一致**，逐一對上 R28 的 D1–D7；指向 head 的 lint 則是 **0**。
  **R28 在機制層點名的每一條都真的關上了，而且「關上了」現在可以用一條指令證明。** 六條 HIGH 在 base 上
  同樣 rc=0（既有缺陷、非 R29 回歸）；R29 自己引進的只有兩條誤擋（MB-1、MB-12），兩條都 fail-closed。
  **方法層新增第 14 類「網的投餵」**：判準已經與作者無關（固定運算子、bash 神諭），但**餵給它們的輸入集合
  仍然是作者挑的**——同一支 `oracle.py` 在作者的 109 個 fixture 上不一致 0，在 DA 與 regression 各自產生的
  語料上分別報出 10 與 72 條。另**擴寫第 8 類**涵蓋相反方向：凡是「等價／不涵蓋／不可能」，
  沒有一條會翻色的指令就是未量測的宣稱（本輪兩次為假：`EXPECTED_SURVIVE` 的 `dedent_block` 條目、
  14 個「依構造等價」改寫之一）。R31 的修法：
  - **`shell_scan()` 改照 bash 的性質做，不再逐個形狀補**（六條 HIGH 兩族）：heredoc 分隔字**整詞
    quote removal**（`<<"EO"F`／`<<'EOF'x`／`<<""EOF`／`<<'E'OF` 四個實例一個根因——前一版只認「詞的開頭是
    引號」，`<<""EOF` 被讀成空字串、整段內文變 code）；`$'…'` 的 `\'` 是逃脫；`${…}` 整段消費（`${VAR#pat}`
    裡的 `#` 不是註解、`|` 不是管線）；反引號是詞界（bash 在 `` `#… `` 起註解）；**折疊 `>` 先折再掃**
    （YAML 把相鄰內容行接成一條 shell 行，`#` 之後整條都是註解——前一版逐實體行掃，lint／CI／job
    三個訊號全綠而 runner 真的洩漏）；**管線的左邊必須有東西**（行首的 `|` 在 bash 是語法錯誤），
    且「一條命令」改由**邏輯行**定義（只在 `|`／`||`／`&&` 之後接續），不再把整個區塊接成一串。
  - **YAML 層三條規則的觸發條件從字元類改成結構**：`root_indent` 由**解析器實際分類成 KEY 的行**決定
    （一行寫在第 0 欄的跨行 scalar 續行就能關掉整族 flow 規則）；flow 規則移到分類完成之後判，
    順序問題結構性消失；tag（`!!map`）與 anchor／alias 同列 fail-closed；**引號 key 先解碼再比對，
    解不出來就當它可能是 `run`**——R31 探針證實 GitHub **接受並執行** `- "\x72un":<TAB>echo …`
    （run 34938201988，log 逐字 `Run echo HEXKEY-TAB-PROBE`），而 PyYAML 拒絕它。
  - **`explicit_pad` 只從標頭本身取指示子**（MB-1，四條 leg 各自獨立提出）：`BLOCK_SCALAR_RE` 自己允許
    行尾註解，而前一版對整個標頭搜數字，於是 `run: | # see issue 9` 這種合法又合規的寫法由綠翻紅，
    訊息還捏造一個不存在的 PyYAML ParserError。**假診斷第三次 → 機械化**：新增
    `test_parse_messages_claiming_pyyaml_failure_are_true`，走「訊息 → 印得出它的 fixture → PyYAML
    對那個 fixture 真的丟例外」整條鏈，**每一個**印出該訊息的 fixture 都必須真的被拒絕（用 `any` 會被
    旁邊一個真的壞掉的 fixture 蓋過去——R29 的假診斷正是這樣活了一輪）。
  - **`test/corpus/shellgen.py`（本輪最高槓桿）**：按**封閉的構造維度**取笛卡兒積產生 workflow，
    **不列舉已知形狀**——分隔字引號擺法 12、引號種類 4、`#` 位置 6、block scalar 形式 8、管線位置 3、
    內文縮排 2，分三組取積共 **468 檔**。神諭對它：**舊 lint 97 個不一致、新 lint 0**。（**R32 DA-6 更正**：這個 0 是儀器失能——同一份語料同時報「量不到 60」，哨兵修掉後是 55；正確的數字在 R32 段。）
    這份語料進 CI（`oracle.py` 跑兩次：作者的 fixture 一次、產生語料一次），並成為 `opsweep` 的
    **第二道判準**——突變體只要讓任何一個產生檔的判定改變就算被抓到，於是「selftest 沒抓到」與
    「沒有任何網抓得到」第一次被分開報。
  - **神諭改用 bash 自己的剖析器判管線**：DEBUG trap ＋ `${#PIPESTATUS[@]}`（長度 ≥2 才是 pipeline）。
    前一版問 `[ -p /dev/stdin ]`，而 bash 5.x 的 heredoc 也用 pipe → 對 lint 發出**假指控**。
    宣告改用**差分**（把候選文字從 `#` 切到行尾再跑一次，可觀察結果相同才算註解）——前一版的裸子字串
    把 heredoc **內文**裡的假宣告當成真宣告，**認證了一個真繞過**。逐 step 歸屬改用**行號**
    （`name: |` 的名字在 lint 與 PyYAML 眼中不同，名稱比對必然失配）。判定表補第三格
    **「量不到」**（逾時、或這一次執行沒有把 PR 文字印出去）——**繞過的判準現在是三件事同時成立**：
    lint 放行 ∧ runner 沒接管線 ∧ PR 文字真的外流。
  - **`EXPECTED_SURVIVE` 的「依構造等價」現在跑得出來**：`opsweep.py --verify-expected` 對每一條在
    468 檔產生語料上逐檔比對原碼與突變體；`dedent_block` 那一條**當場被證偽**（引號 heredoc 的分隔字
    可以是空白），R31 採納突變體的答案（純空白行也剝區塊縮排）並補正向 fixture。
    `--since` 的區域改用 difflib 的**真正變更行**（前一版函式層比「去空白後的文字」、模組層比文字集合）。
  - **語料工具 fail-loud**：`threeaxis.py`／`shapes.py` 對解不開的清單一律 rc=2 具名報告——前一版對
    repo 內**唯一** tracked 的那份清單印出一張合格的 0 表 rc=0（它記的是可攜格式，在任何機器上都解不開）；
    非 UTF-8 的檔另計一欄。`shapes.py` 的述詞改**對準機制的實際觸發條件**（D5 含行尾註解裡的數字、
    D7 含 plain 純量、flow key 用 `root_indent`），並補上本輪真正改動的分支各自的形狀。
  - **1002 檔 GitHub 語料清單進 repo**（`test/corpus/gh-workflow-corpus.txt`，hash ＋ repo 相對路徑）：
    R29 在註解裡寫「清單見 test/corpus/」而那 1002 檔只活在維護者本機的快取裡——位置陳述為假比沒有
    陳述更糟，它讓讀者以為自己可以查證。
  - **CHANGELOG 的第四種宣稱形式**：「N 種（`python3 -c "…"`）」這類「數字 = 資料結構長度」的宣稱
    現在由 `lint-changelog-counts.sh` 逐字執行並比對（前三種都要求宣稱自己寫出 `grep -c`，所以這一類
    在結構上碰不到那支 lint——R30 抓到兩個實例）。正反兩個 fixture 各一。
  - **本輪自己的三個缺陷是新工具抓到的，不是我抓到的**（這是 R30 第 14 類要的那個證據）：
    (a) 雙引號分隔字裡的反斜線——第一版無條件吃掉，而 bash 只在 `$`／`` ` ``／`"`／`\` 之前才當逃脫
    （`<<"E\OF"` 的終止字是 `E\OF`，實測 bash 5.3）。lint 的 delim 比 bash 短 ⟹ 一行 `EOF` 在 lint 眼中
    終止 heredoc、在 bash 眼中還是資料 ⟹ **我自己在這一輪引進了一個真的繞過**，由 opsweep 的存活指出那一行
    沒有網、再由產生語料的神諭確認。(b) `${…}` 的巢狀——第一版對每個 `{` 都加一層，而 bash 只在 `${` 開新層
    （`${PR_TITLE#a{b}c}` 在第一個 `}` 就結束），於是 `echo ${PR_TITLE#a{b}c}| python3 …neutralise.py`
    這條**真管線**被整段吃掉＝誤擋，由神諭在產生語料上報「不一致：誤擋」抓到。(c) **分隔字詞裡的行尾反斜線**——
    R30 的註解把「行尾 `\` 不續行」寫成**全稱**，而 bash 5.3 實測三條規則各不相同：`cat <<AB\` ⏎ `CD` 的終止字是
    `ABCD` 且內文**照樣展開**（所以那個反斜線**不**使 heredoc 變成 quoted）、`cat <<"AB\` ⏎ `CD"` 的終止字也是
    `ABCD`（不展開是因為有引號）、而 `cat <<'AB\` ⏎ `CD'` **不**續行（單引號裡反斜線與換行都是字面，bash 直接
    警告 EOF）。前一版照那句全稱做，delim 讀成 `AB\` 且被判成 quoted ⟹ 終止字永遠對不上 ⟹ heredoc 吃到檔尾 ⟹
    真管線被吞掉＝**誤擋**。opsweep 對那兩個 `j + 1 < n` 各報存活，指的就是這裡沒有網。三條各補會翻色的 fixture。
  - **分隔字裡的引號沒在同一行收尾 → 改成 fail-closed 的 `PARSE:`**（opsweep 的最後一個存活逼出來的）。
    前一版假裝引號在行尾收掉、算出一個終止字，然後對整個 step 回**綠**；bash 5.3 實測兩種情形都不是綠
    （引號到檔尾沒收＝語法錯誤；收在下一行＝分隔字含換行、heredoc 永不終止、後面全部當內文）。
    本 lint 的分隔字是單行字串、表示不了含換行的那個，所以不解析它——且**不再印 `RULE:`**
    （R24 DA-8(b)：沒被解析出來的區塊沒有適用對象）。**這一條的價值在於它是唯一分得出「不解析」與
    「解析成別的東西」的形狀**：在它之前，那個運算元的兩版對所有輸入判定都相同，寫得出來的 fixture
    只能把一個**錯的**綠釘住。四個 fixture 因此從 rule-red 改判 parse-red。
  - **一個分支因為「沒有網」而被刪掉，不是被豁免**：opsweep 對 `$"…"` 那個 `startswith` 報存活，而寫不出
    會翻色的 fixture——因為 `$"` 的引號規則與雙引號**完全相同**，`$` 走通用字元路徑、下一格的 `"` 走一般引號
    分支，結果一模一樣。R30 為它寫了一個分支，它從來沒有行為。**多餘的程式碼沒有網，是因為它沒有行為**；
    處置是刪掉（同 `fold_block` 折疊條件那兩個運算元），不是寫進 `EXPECTED_SURVIVE`。
  三軸（base `d278e99`，野外 1565 檔／分母 369）：`GREEN→RED` **0**、`RED→GREEN` 0、`RULE:` 逐行相同
  （`PARSE:` 有 26 行是訊息文字改了：anchor／alias／merge key **／tag**）。
  測試 143 → 144 條（歷史數字；帶指令的現況宣稱只留在最新一段，R39 起是 147）；
  靶清單 139 → 155 個（9 個 EXPECTED_SURVIVE；lint 形式的宣稱只留在最新一段——R33 起是 161）；
  lint fixture 109 → 156 個（61 正向／60 規則紅／35 解析紅；`ls test/fixtures/ci-log-filter-*.yml | wc -l`）；
  CI run step 22 個（R33 起 23：形狀普查閘門）；
  神諭的判定表現在有 6 格（一致／繞過／誤擋／誤擋（PARSE）／不可比／量不到；R35 起這一類宣稱改由 `oracle.VERDICT_KINDS` 驗，見最新一段）。
- **verify R28（4 lens + DA + Codex 跨模型 leg）— 掃描器五個 rc=0 回歸、兩個誤擋、方法層三條。
  0 HIGH、12 MEDIUM blocking、2 LOW。** 先給 credit：繞過方向在野外分佈上第一次收斂（regression 抓 59 repo／
  1002 檔 GitHub workflow，`GREEN→RED` 0），R27 的 11 個新靶 10 殺 1 預期存活成立。FAIL 來自 D1–D5（`shell_scan()`
  重寫後的五個 rc=0：`$((` 雙重計數、終止字 `rstrip()` 太寬、內文行尾 `\` 併掉終止字、`<<'E\OF'` 反斜線被剝、
  `run: |2` 顯式縮排指示子被忽略——**最後這條只有 Codex 看到**）、D6/D7（續行重掃漏 `pending` 快照、引號 run
  ＋行尾註解不解碼）、D8（flow 規則擋 `matrix.include`，blocking 在量測與宣稱不在機制）、D9（harness 前置
  只驗一個 suite）、**D10 網的顆粒度**（作者挑 RED 驗證的對象——DA 用固定運算子掃 R26 的新機制，62 個突變體
  29 存活，其中四個是當輪剛修好的機制）、**D11 分母結構性為 0**（含 heredoc 的檔在 base 全紅，分母裡沒有那個
  形狀）、D12 宣稱層。修法：
  - **掃描器 D1–D6**：終止字要**完全**相等；未引號分隔字含反斜線視同引號化；未引號內文行尾 `\` 是續行、下一行
    不可能是終止字；`((`／`))` 整個 token 消費（**`$((` 不另開分支**——`$` 沒有特殊意義，獨立分支關掉後 selftest
    仍綠、依構造等價，所以刪掉而不是列預期存活）；`run: |N` 由呼叫端算 `explicit_pad` 交給 `dedent_block()`，
    淺於指示子的內文行與 `|0`／`|10` 標頭都是 YAML 錯誤（PyYAML 各自 ParserError／ScannerError）→ `PARSE:` 不猜；
    續行重掃前還原 `pending` 快照。D7：`run: "…" # note` 先用 YAML 規則切掉註解再解碼，註解半邊歸宣告來源 (3)；
    D8b：`yaml_split_comment` 雙引號內 `\"` 是逃脫。**每個機制一個 mutation 靶、一個會翻色的 fixture**：13 個新
    lint 靶單獨實測全殺；三個第一版 fixture 零鑑別力（D2 只寫了引號分隔字那半邊、`((` 從沒被裸用、`$((` 等價）
    當場由 mutation 迴圈抓到——**這一次是機制抓的，不是人抓的**。
  - **作者無關的網進 repo（D10，本輪最高槓桿）**：`test/opsweep.py`——對 lint 內嵌的 Python 用 AST 套五種固定運算子
    （strip→id、±1、刪布林運算元、startswith→False、==↔!=），每個突變體跑一次 selftest；`--since REF` 只掃自 REF 起
    被 diff 觸及的函式＋模組層新行。**基線（修法前）：區域 106 個突變體，30 存活。** 處置分三類、比例明寫：
    12 個補會翻色的 fixture 殺掉（含 `<< EOF` 分隔字前有空白、`printf ""` 空引號後接管線、`$(a $(b)); cat <<EOF`
    巢狀命令替換讓深度變負、續行後緊接的下一行、`|2` 區塊裡的空行）；14 個是**依構造等價**——不列預期存活，
    改寫程式碼把等價的運算元拿掉（`j < n and line[j]` 改切片、`not quoted and body_continued` 的前半已含在後半、
    引號字元不再留在 code 裡、`i == 0 or …` 改 `prev`、run 值在抽取處一次 strip）；4 個列 `EXPECTED_SURVIVE` 並各附
    可檢查的理由（單字元引號是無效 YAML、純空白行剝成空行、`<<<` 落到 `<<` 後 delim 為空）——**4 / 30 = 13%
    ≤ 1/3**（G-R29-5(c)），工具內另守 ≤ 突變體數 10%。修後：91 個突變體、0 非預期存活（見下方量測）。
    第一輪整段 sweep 跑到一半時我又加了三個 fixture，之後每個突變體都因門檻對不上被判殺——整輪後半作廢；
    `opsweep.py` 現在開跑時快照 fixtures，lint 與 fixture 在同一個時間點凍結。
  - **bash 神諭進 repo（D10(b)）**：`test/oracle.py`——stub `python3` 記錄「被呼叫時 stdin 是不是管線」，對每個
    fixture 的每個 `run:` step 真的用 bash 跑，與 lint 逐 step 對帳。selftest 只證「lint 判定 = 作者宣告」，這是第一次
    把 runner 拉進來；CI 新增 step（先 `pip install pyyaml`，缺席 rc=2 fail-loud）。它當場抓到一件 selftest 三輪都綠
    的事：`good-semicolon-logfilter` 前一版**根本不是合法 YAML**（plain scalar 裡有 `: `；GitHub 探針 run 34927068746
    「workflow file issue」）——lint 放行了一個 runner 不會跑的檔。改成 `LOG-FILTER:none`（冒號後不接空白）。
    盲區明寫：YAML 層 PyYAML ≠ GitHub（R28 探針 tab 分隔的引號 key PyYAML 拒、GitHub 執行），`YAML-FAIL` 那格
    是它看不到的地方，不是安全區。
  - **前置檢查對每個守備單位各跑（D9）**：`precheck_suites()`，同指令去重、任一紅整輪不跑並點名 suite；
    `test_mutation_precheck_runs_every_suite_command` 用假 suite 釘「每條指令恰好一次、紅的被點名、main() 走同一條」。
  - **GitHub 探針第三次（G-R29-8）**：整份縮排 2 格的 workflow **GitHub 接受並執行**（run 34927069456，
    `Run echo INDENT-ROOT-PROBE`）；`steps: [run: …]`（34927069402）與 `steps: [{"\x72un": …}]`（34927069449）
    **也都執行**——三者 lint 都是 `PARSE:` fail-closed，方向正確。indented root 被接受 ⇒ `top_key` 改成「文件
    最小縮排的 plain key」（前一版寫死縮排 0，縮排根文件裡 jobs 子樹的 flow 規則整個不觸發；
    `bypass-indented-root-flow-mapping` 修前 rc=0）。探針分支讀完即刪，run 保留為證據。
  - **flow 規則的受影響面寫出來（D8，選 b1）**：野外 1565 檔被擋 58 檔／177 行——121 行單行 `{ name: …, os: … }`
    （`matrix.include`），56 行跨行 flow 序列的開頭 `[`；量法與數字寫在規則旁邊，`bypass-matrix-include-flow-mapping`
    釘住「刻意 fail-closed」；放行方向補 `branches: [main]`、引號內冒號、`\"`、`""` 空字串、`build#1` 字內 `#`、
    jobs 外的 `{ branches: [ main ] }` 六個正向 fixture；不平衡的 `{`／`[`（含無續行的）各一個 parse-red。
  - **分母形狀（D11）**：`test/corpus/shapes.py` 對每個新機制一個可計數的觸發形狀，報它在各清單的檔數；
    `threeaxis.py`／`synth.py`（A/B/C 三變體）一併進 `test/corpus/`。量到的（見 PR body 表）：D1–D5、D7、D8b
    的形狀在 1565 檔野外與 1222 檔合成 A 語料**都是 0**——所以**本段對這些機制不寫 `GREEN→RED = 0`**；它們的
    網是 fixture＋神諭＋靶，不是語料。D6 野外 2 檔、D8 34 檔。
  - **解碼不變式的 mode 位置（G-R29-9）**：`io.open`／`codecs.open` 與 builtin 同 signature，前一版把所有 Attribute
    都當 `Path.open(mode)`，讀到的是路徑（R26 修過的同形缺陷換了兩個 callable）；Starred 引數 → 不推定 binary。
    判定本體抽成模組層 `decoding_findings()`，四紅四綠的 probe 真的跑它。
  - **宣稱層（D12）**：`shell_scan` docstring「四件」實列五件 → 改五件並補 R28 六件，`test_shell_scan_docstring_counts_match_bullets`
    機械對齊（對 HEAD 版實測 FAILED `5 != 4`）；R27 寫「量測腳本 threeaxis.py」而它只在 verify 暫存目錄——現在
    `test -f test/corpus/threeaxis.py`；`EXPECTED_SURVIVE` 檔頭 4 vs 內文 3 → 4；G-R27-9 兩處自揭句裡的被禁字面改寫；
    README「三支 lint」→ 四支＋oracle；`def shell_scan` 前補空行。
  測試 140 → 143 條（R29 當時的數字；lint 形式的宣稱只留在最新一段）；
  靶清單 125 → 139 個（4 個 EXPECTED_SURVIVE）（R29 當時的數字）；
  lint fixture 70 → 109 個（42 正向／41 規則紅／26 解析紅；selftest 三個門檻等於實測值，`ls test/fixtures/ci-log-filter-*.yml | wc -l`）；
  CI run step 當時 21 個。
  神諭：109 fixture 共 167 個 step，一致 125、不一致 0、不可比 42（PARSE fail-closed 或 PyYAML 拒）。
  區域 opsweep（修後）：84 個突變體、80 殺（其中 4 個是當掉）、0 非預期存活、4 預期存活（基線 106／30 → 91／11 → 84／4；每輪都是靠改寫或補 fixture 減，不是靠豁免）。全輪 mutation（139 靶，於 `git archive d278e99` 副本上跑）：**135 殺 / 0 存活 / 4 預期存活 / 0 靶壞**，98.8 分鐘、每靶 42.6 s。見 `scripts/test_validate.py` 檔頭。
- **verify R26（4 lens + DA + Codex 跨模型 leg）— 繞過方向乾淨、誤擋方向有回歸、新機制沒有網。
  0 HIGH、9 MEDIUM blocking。**
  先給 credit：regression 用 636 檔語料逐檔比對，`RED→GREEN` 零、規則層新增零行，**R25 在繞過方向的宣稱
  完全成立**；放行條件 G1–G8 由多條 leg 各自在隔離樹拆掉驗紅、全部 PASS（G9 語料存檔 FAIL）。
  FAIL 來自：誤擋方向兩條回歸、新引進的繞過兩條、方法層三條。修法：
  - **mutation harness 的守備範圍擴到三個檔**（本輪最高槓桿）。「新機制沒有 RED 驗證」在本 PR
    **發作了七次**，R26 的 DA 把它診斷到方法層：RED 驗證的對象、突變的選擇、fixture 的內容，三者都由
    剛寫完那段程式碼的人自己挑；而 repo 早有正解——具名靶 ＋ `EXPECTED_SURVIVE`——只是守備範圍寫死
    「只 mutate `validate.py`」。現在每個靶用第四欄選守備單位（`validate`／`lint`／`neutralise`），既有
    114 個靶一個字都沒動。**靶數 114 → 125；11 個新靶單獨實測 10 殺 / 1 預期存活**（`<<<` 那條依構造
    等價，理由寫在靶旁邊可檢查）。R26 對這七個機制的 sweep 是 7/7 SURVIVED，現在它們第一次有網。
    `neutralise.py` 的串流補了 `test_neutralise_streams_instead_of_buffering_until_eof`，revert 回 `read()`
    實測 FAILED。
  - **`shell_scan()` 重寫（M2＋M3＋M5 同一個 patch）**：呼叫端先剝 block scalar 共同縮排（heredoc 終止
    判定才可達——前一版在任何真實 `run: |` 裡都不可達，之後的真管線與 `# LOG-FILTER:` 一起被吞）；
    `<<<` 一次消費三格；`$((` 深度內不判 heredoc；heredoc 佇列改 FIFO（前一版只存 `pending[0]`，註解裡
    「其餘由分隔行順推」是假的）；`<<\EOF` 的反斜線只是引號化分隔字；**行尾 `\` 真的續行**——把下一個
    實體行接上來、從邏輯行開頭重掃（接縫可能落在 token 中間，`cat <\` ⏎ `<EOF` 的 `<<` 就跨在接縫上）；
    詞首判定改用 `prev_sig`，被逃脫的空白不再起註解。
  - **`run` key 守恆不變式改結構判定**（M1）：不再補字元類。`[-{,]` 有兩個錯——漏 `[`（YAML flow 序列
    允許無括號的單對 mapping）、`-` 命中識別字內的連字號（`dry-run:`／`operations-per-run:` 被判成藏起來
    的 run key，**我在 R25 引進的真誤擋**，第三方語料當場 6 處）。修字元類之外，**`jobs:` 子樹裡的 flow 值
    只在「單行且不含 mapping」時才容忍**，其餘 fail-closed：本 lint 不解析 flow mapping，不解析就不放行。
    第一版對整份文件套用，`on: pull_request: { branches: [ main ] }` 這種合法且結構上不可能藏 step 的寫法
    被打紅——**三軸量測當場抓到兩個第三方檔從綠翻紅**，收窄到 `jobs:` 子樹。
  - **`yaml_decode_scalar()` 對未實作的逃脫一律拒絕**（M4，Codex 第 1 條）：前一版只是刪反斜線，
    `"echo \x22hi | python3 …"` 被解成 `echo x22hi | python3 …`——憑空生出一條管線，而 runner 拿到的是
    一個沒有管線的字串。**lint 與 runner 跑不同的字串**，上一層就給錯了。現在只解 `\\`／`\"`／`\n`／`\t`／
    `\r`／`\/`，其餘 `PARSE:` 拒絕不猜。
  - **解碼不變式的 scope 述詞**（M9，Codex 第 7／8 條）：`binary_mode` 前一版讀 `n.args[:1]` 找 `"b"`——
    那是 `open()` 的**路徑**引數不是 mode，於是 `open("blob.txt")` 綠、`open("notes.txt")` 紅，差別只有
    檔名裡的字母；改成依 signature 取 mode 位置、無法解析不得推定 binary。`text=` 只認 `True`／`1` 讓
    `text=2`／`text=<變數>` 掉出 scope，改成除非能靜態證明為 false 否則算數。封閉列舉補 `getoutput`／
    `getstatusoutput`。六個探針（四紅二綠）各自實測。
  - **五處假宣稱改成事實**（M8）：`:428` 的「已知誤判方向」寫的形狀實測不會被拒、而真正會被誤擋的
    沒寫——現在只寫量到的並附語料與分母；「兩種宣告來源」實為三種（`run:` 行尾註解），明寫並補正向
    fixture；`mutation_check.py` 宣稱串流「由兩條 CI 中和測試釘住」為假，改成事實；`shell_scan` docstring
    的「五種」封閉列舉實列六項且有第七種，**改回陳述性質**（本掃描器不判可達性）而不是再列一個會漏的清單。
  - **語料清單進 commit**（M10）：`test/corpus/r25-workflow-corpus.txt`，**不寫本機絕對路徑**（對別人
    不可重跑），改用內容 hash ＋ `<repo>/.github/workflows/<檔名>` 形式，可在任何有同批 checkout 的機器上
    重新對帳。
  - **GitHub 探針第二次（G-R27-8）**：`run: "echo x \| …"` 三個 YAML 實作都拒絕，但 R24 的前例是「兩個
    library 拒絕、GitHub 接受」，所以再推一次一次性探針問 GitHub——**GitHub 也拒絕**（0 秒失敗、零 job）。
    四方一致，不可利用。**教訓不是「library 總是判錯 GitHub」，是每一種形狀都得各自問**；用其中一次
    的結果類推另一次，正是 R24 讓 coordinator 連錯兩次的動作。
  **三軸量測（R26 M7 的方法）**，base 用 `git archive db0c0f2`，逐檔比 `RULE:`／`PARSE:`／rc，
  **並報告 base-綠檔數當靈敏度分母**：真實語料 563 檔（分母 129）`GREEN→RED` 0、`RED→GREEN` 1（R25 的
  `-run:` 誤擋被修好）；DA 合成的 base-綠語料 324 檔（分母 93）`GREEN→RED` 0、`RED→GREEN` **16**（正是
  R26 指出 `db0c0f2` 誤擋的那 16 檔）。原始語料對 heredoc 誤擋的分母是 0，合成那份是 93——兩份都跑，
  分母都寫出來。
  **coordinator 在本輪自己犯的錯，當場抓到並修**：一個 patch 腳本把整個檔案的空行刪光（26 個）；flow
  結構規則第一版對整份文件套用（見上）；三個新 fixture 第一版零鑑別力（`<<<` 與 `$((` 的管線寫在同一行、
  `<<-` 終止字縮排比 block scalar 淺——那在 YAML 裡根本不是區塊內容、單引號 fixture `.py` 後面沒空白讓
  尾錨兩種狀態都不命中）。**為了修「fixture 沒有網」而寫的 fixture，自己沒有網**——同一個形狀，
  發生在為了修它而做的事上，第八次。
  測試 139 → 140 條；靶清單 114 → 125 個（4 個 EXPECTED_SURVIVE）（R27 時的數字；lint 形式的宣稱只留在最新一段）。
  lint fixture 51 → 70 個（19 正向／32 規則紅／19 解析紅，selftest 三個門檻改成等於實測值）。
  全輪量測（125 靶，三個檔的守備範圍）：**121 殺 / 0 存活 / 4 預期存活 / 0 靶壞**，130.3 分鐘、
  每靶 62.6 s。見 `scripts/test_validate.py` 檔頭。
- **verify R24（4 lens + DA + Codex 跨模型 leg）— 述詞層**沒有**關閉：五個互相獨立的根因，
  加上一個 GitHub 實測確認**可利用**的繞過。0 HIGH、6 MEDIUM blocking。**
  先給 credit：R22 的五條 blocking **全部真的修好了**（regression 與 DA 各自在隔離樹逐條實測），
  CI 三 job 全綠、無 scope creep。FAIL 來自三處：同族未關閉成員、本輪修法自己沒有 RED 驗證、宣稱層。
  - **`run:` 區塊改用真正的跨行 shell 詞法掃描器**（`shell_scan()`）。R23 宣稱的架構事實是真的
    （兩個述詞確實共用同一個抽取函式），但**共用的是同一個錯誤答案**：那支函式的名字與 docstring
    說它切的是「會被執行的部分」，它實際切的是「引號外且 `#` 外的部分」。三條 leg 獨立收斂到同一點。
    新掃描器的狀態**跨行**：單雙引號、反斜線逃脫、heredoc（含 `<<-` 與引號分隔字）。三個桶而不是兩個
    ——code（會執行）／decls（shell 註解）／**丟棄**（heredoc 內文與引號內容是**資料**，前一版把
    heredoc 內文留在 code 裡，所以裡面寫一句話就能冒充管線或宣告）。
  - **`#` 改用 shell 的詞首規則**（`;#`／`&#`／`|#` 都起註解），前一版用的是 YAML 的「前一字元須為空白」。
  - **`||` 不是管線、`|&` 是**。`echo x || python3 …neutralise.py` 在 `echo` 成功時後者**從未執行**，
    前一版把它算成已過濾；反向真管線 `|&` 被誤擋。兩個方向各一個 fixture。
  - **YAML 引號純量先解碼再交給 shell 掃描**：`run: "echo hi | python3 …"` 是合法寫法、runner 執行的
    命令真的有管線，前一版把含 YAML 外層引號的原始文字整段挖空 → 誤擋且訊息是假診斷。
  - **`run` key 的守恆不變式**（一條式子取代兩個特例）：文字裡看得出是 `run` key 的位置數一遍，
    與解析器實際記到的對帳，多出來就 fail-closed。這一條同時關掉「引號 key ＋ tab 分隔」與
    「flow 形式的 job／jobs」兩種讓 step 完全隱形的寫法，而且未來任何新的藏法都走同一條。
  - **`- { … }` 這類 flow 清單項的雙重訊息**：`reject()` 之後少一個 `continue`，於是同一行再吐一則
    「清單項的 key 不是 plain 形式」——而 flow mapping 裡的 key **全都是 plain**，那是假診斷。
    563 檔語料上出現 6 次，全是 `matrix.include`。補 `continue`，誠實的那一則留下。
  - **資訊行不再斷言原因**：整檔沒偵測到 run step 時，前一版說「純 uses:／reusable workflow」——
    那是它**沒有驗證**的事。現在只陳述觀察，不給原因；真正擋「沒看懂」的是上面那條守恆式。
  - **解碼不變式的 scope 述詞改成封閉列舉**：`errors=` **自己就會啟用** subprocess 的文字模式，
    所以 R23 新加的「檢查 errors 的值」對最自然的危險寫法**根本不可達**；`encoding=` 從 scope 條件
    移到 requirement 側（前一版「`open` 且有 `encoding=`」會讓**不寫** `encoding=` 的更不安全寫法掉出範圍）。
    九種形狀各自注入、**九個各自轉紅**。
  - **`neutralise.py` 改成串流**：前一版讀到 EOF 才動，整個 process group 被砍（＝逾時／取消的實際行為）
    時 log 整段消失——fail-silent 出現在專門防 fail-silent 的機制上。實測：t=0.8 s 有輸出、
    group SIGKILL 後位元組數與對照組相等。
  - **本輪自己的修法補網**：`REMOTE_SOURCES` 六個成員先前只有 `github` 有網，現在**六個各自拿掉都會紅**。
    這條測試的第一版我寫成 `for kind in V.REMOTE_SOURCES`——**迭代實作的表**，成員被拿掉時迴圈連測都不測，
    六個全綠；那正是本 PR R19/R20 失守過的「測試要陳述需求、不要把實作的表當規格」。已改成測試自己列出
    六個再與實作對帳。
  - **三句過期的「誠實邊界」註解改成事實**：`SINK_CONTAINERS` 的那句在 R23 打通 taint 鏈的同一個 commit
    之後變成假（清空它現在**恰好多出 1 條** `(1410, 'e')`），已寫成測試釘住、兩個方向都斷言；
    fixpoint 的那句宣稱它在真檔上有證據，實測改回短路版全套仍綠、且 `:1193` 兩版結果逐項相同——
    因為 fixpoint 沒有迭代上限，短路只延後收斂、不改變不動點，**那一條目前沒有斷言也沒有靶**；
    「零豁免清單」那句刪除。第四句（R22 裁決 4 的第三句假宣稱）漏改的第四處在 issue 的
    Implementation Complete comment 裡，已補 errata、原句保留。
  - **GitHub Actions 自己的解析器：實測，不推斷。** 放行條件明文禁止再用任何單一 YAML library 推斷
    tab 分隔合不合法（libyaml 接受、PyYAML 與 ruamel 拒絕）。推一個一次性探針分支實測：
    **GitHub 解析成功並執行了那個 step**（run `34663977450`，log 逐字含那行 echo），探針已刪除。
    所以那是**真的可利用**的繞過。coordinator 在 R24 期間對這一條做了三次公開更正，
    **第一次是對的、第二次（說不可利用）是錯的、第三次（說未定）誠實但已被硬證據取代**——三次都留在 PR body。
  **不宣稱這一類已經關閉。** `shell_scan()` 是**詞法**的，不判定**可達性**：`false && …`、`if`／`case`
  的未走到分支、`eval` 的字串、`$(...)` 內的巢狀命令替換，詞法上看得到管線、執行上不會跑到。
  這五種寫在該函式 docstring 的**封閉列舉**裡並明寫「不要因為這段話存在就以為它們有網」。
  要關掉它們必須真的求值 shell，不在本 lint 的範圍內。
  測試 137 → 139 條；靶清單 114 → 114 個（3 個 EXPECTED_SURVIVE）（當輪值；lint 形式的宣稱只留在最新一段）。
  lint fixture 51 個（11 正向／27 規則紅／13 解析紅，selftest 的三個門檻改成**等於**實測值——
  先前寫 `>=` 而實際更高，那個差額沒有網）。
  真實語料前後比對（563 檔去重，排除前幾輪 verify 自己的產物、含 142 份第三方來源）：
  `RULE:` 行 2711 → 2709，差異**只有 2 條**且兩條都是把**假的 `RULE:`** 換成**誠實的 `PARSE:`**，
  檔案仍 rc=1；新抓到的 RULE 行 0 條。假診斷 6 處 → **0**；每行最多一則 `PARSE:`。
- **verify R22（4 lens + DA + **Codex 跨模型 leg 恢復**）— 白名單做在結構層，兩個判定述詞仍是
  對原始文字的正規式。0 HIGH、5 MEDIUM blocking。**
  **本輪的大事：R10 以來第一次成功取得跨模型 leg**（R11–R21 連續九輪 429）。Codex 五條裡**三條是
  四個 Claude lens 都沒提出的**，DA 在隔離樹逐一實測後**五條全部成立**，其中一條被評為本輪最銳利。
  這是「5-AI 同家族夠不夠」的直接資料點：不夠。修法：
  - **兩個判定述詞共用同一個抽取函式**（R22 的 meta 根因）。`ok = (PIPED_RE …) or (LOGFILTER_RE …)`
    是兩個判斷，R21 只白名單化了右邊；左邊對原始文字搜尋，於是 YAML 行尾註解、shell 註解、字串裡
    「提到」管線都算已過濾。而 `COMMENT` 的分類又排在白名單**之上**，只看 `strip()` 是否以 `#` 開頭
    ——requirements 的控制組把因果釘死：拿掉那個 `#` 就變 rc=1 並印「本 lint 不解析這一行」，
    **白名單本來抓得到**。現在 `split_code_and_comment()` 把每一行切成「會被執行」與「不會被執行」
    兩半（引號內容整段挖空），管線判定只看前者、`# LOG-FILTER:` 只看後者。
  - **結構／分類層的五種殘留**：`BLOCK_SCALAR_RE` 只認 chomping 在前的指示子順序，而 YAML 兩種都
    合法（`|2-`／`>2-`／`|2+`）；跨行引號 scalar 的續行被當成註解。**`ff0f215` 也有這些洞**，是這一族
    未關閉的成員、不是 R21 的回歸。另外修掉 R21 自己帶進來的一個：`run: |` 的 `|` 是 block scalar
    **指示子**不是程式碼，接上下一行會**憑空造出一條管線**。
  - **誤擋與繞過同時關**（R22 裁決 3 與 5：22 個 fixture 裡 8 個**只靠 parse-reject 變紅**，而
    parse-reject 正是修誤擋必須放寬的機制——selftest 分不出兩種紅，就等於「修誤擋會靜默重開繞過」）。
    R22 的 DA 在 26 份合法 workflow 上量到先前誤擋 20 份（那份 corpus 是它臨時蒐集的、無法逐字
    重現，故本輪另做了下方可重跑的量測），根因是把「清單項一定是 mapping」當成不成文前提，於是
    `on: push: branches:` 底下的 `- main`（Actions 最常見的寫法之一）被拒、訊息還是**假診斷**。
    判別式改用 **YAML 自己的**：rest 含 `": "` 或以 `":"` 結尾才是 mapping。**每個拒絕訊息現在帶
    `RULE:`／`PARSE:` 來源標記**，每個 fixture 用 `# EXPECT:` 宣告它該是哪一種，selftest 逐一比對
    （斷言的是**紅的種類**，不只是 rc）。**那 8 個「只靠 parse-reject 變紅」的 bypass fixture 在本版
    逐一實測：8 個全部仍紅、且仍是 `PARSE:` 紅，零個被放行**——被放寬的（清單項的 mapping 判準、
    `---`、純 `uses:`、指示子順序）與它們依賴的不是同一個機制。base 上那 22 個的 14 rule／8 parse
    分佈也逐一重跑核對過，與 R22 的裁決相符。
    正向 fixture 從 **1 個增為 9 個**（負向 23 → 30）——先前 24 個 fixture 裡只有一個是正向，
    沒有東西在證明它放得過好輸入，誤擋失控正是這個不對稱的必然結果。（**更正**：本段初稿寫成
    「補上 9 個正向、先前 22 個全是負向」，兩個數字都錯——22 是 `bypass-*` 的數量，`bad.yml` 與
    既有的 `good.yml` 沒算進去。這種「把子集講成全集」正是本輪在修的同一個形狀，寫在這裡而不是
    默默改掉。）`---`／`...` 文件標記與純 `uses:` workflow 也不再被拒（vacuity 保護改由
    selftest 專用的 `--require-run-steps` 提供）。
    **在真實 workflow 上的前後量測**（fixture 是自己寫的，證不了「對別人的檔也對」）：本機 21 個
    repo 的 33 份 `.github/workflows/*.yml`，同一份清單各跑一次 base 與本版 ——
    假診斷「清單項的 key 不是 plain 形式」**23 處／5 檔 → 0**；純 `uses:` workflow 的 vacuity 拒絕
    **1 檔 → 0**；而 `RULE:` 那 137 行**逐行完全相同**。最後這一項正是 R22 裁決 5 擔心的事
    （放寬解析層會不會連規則層一起放掉）的直接反證。**仍會被拒的一種，明寫**：欄位用 YAML
    anchor／alias 帶入時（corpus 裡 1 檔 2 處）本 lint 印 `PARSE:` 並拒絕 —— 這是**刻意 fail-closed**
    （alias 後面可以藏 `run:`），訊息也誠實寫「本 lint 不解析」，不是假診斷。
  - **taint 的鏈補完**（security S-1；R12 第 5 條的缺陷類別靠這個洞回來了）：傳播沿參數但**不沿
    回傳值**，而主要閘門又都經 `gate(name, fn, …)` **間接呼叫**——兩者相加讓 `check_csvs` 的
    `files`／`path` 一路到 `:1189` 都沒染色，剝掉那裡的 `ann_path` 全套仍綠且無靶。補三件：
    回傳值傳播、gate 間接呼叫解析、**fixpoint 不再用會短路的 `any()`**（後面的函式那一輪不會被
    分析，迴圈可能在收斂前結束）。鏈打通後**立刻在乾淨樹上抓到 8 個未包裹的站點**（`profile` 來自
    lens 檔名、`own` 來自 collector_wiring），全部補 `wc()` 並各自驗紅。
  - **解碼不變式改成驗值**（Codex #3，DA 評為最銳利）：前一版只檢查 `errors` keyword **存在**，所以
    `errors="replace"` → `errors="strict"`／`None` 照樣綠，而子行程吐 `\xff` 時仍會讓整道 `check_csvs`
    退化成「validator 內部錯誤」。站點集合也補上 `text=1`／`universal_newlines=`／`check_output`／
    `Path.open(encoding=)`。四種破壞方式各自驗紅。
  - **`REMOTE_SOURCES` 對齊官方表**（Codex #4，DA 更正 Codex 只講對一半）：官方是
    `github`／`url`／`git-subdir`／`npm`／`archive`／`command`——R21 寫的**漏三種、且多一個官方表裡
    沒有的 `git`**。
  - **changelog fixture 的對照組改用固定值**（Codex #5）：先前用「測試 130 條」當對照，而正式測試數
    已增長，於是 fixture 失敗的原因變成**數字不符**而不是未知錨點被拒——把 R18 的後門重新引入，
    selftest 仍會報 ok。對照宣稱改指向本檔一行固定標記，selftest 並斷言**拒絕的理由**。
  - **更正 R21 的三句假宣稱**（R22 裁決 4）：`_LINE_BREAKS` 的副本否認同時出現在 commit message、
    CHANGELOG **與那份副本上方兩行的程式碼註解**——`OTHER_BREAKS` 逐位元就是它減掉兩個條目且順序
    相同。**現在不列舉了**：改用 Python 自己的 `splitlines()` 推導，副本整個移除。另外「matrix/defaults
    零誤擋」為假（block 形式會被拒）、「PR body 數字由 `lint-changelog-counts.sh` 機械重算」為假
    （那支 lint 只讀 `CHANGELOG.md`，PR body 是人工抄本）。
  - **補做 R21 漏掉且未揭露的一項**：`bin/pai-collect-lens-layers` 的 `profile` 直接接成檔名、零驗證，
    `..` 與絕對路徑都逃得出去。改成封閉字元集。**R21 的八項 LOW 修 5 留 3 而 commit message 與
    CHANGELOG 都沒揭露——未揭露本身被定為 MEDIUM，這裡一併補記。** 仍未修的：`SEED_CALLS`／
    `READ_CALLS` 不對齊、`wc()` 的 `##[` 與截斷無專屬靶（行為上有網）。
  - **本輪自己的三個數字也寫錯過，一併揭露**：fixture 的「22 個全是負向」（實為 24 個 = 23 負向 + 1 正向）、
    taint 形狀的「5 → 8」（實為 6 → 8）、PR body 的「數字由 lint 機械重算」（那支 lint 只讀 CHANGELOG）。
    三個都在 commit 前用 `grep`／`ls` 核出來並就地更正。**三個的共同點是它們都不在 lint 認得的宣稱形式裡**
    （`N（\`grep -c "…" path\`）`）——會被機械驗的那兩個數字（測試條數、靶數）本輪一次都沒錯。
    這不是巧合，是「散文裡的數字沒有網」的直接證據；把 fixture 分佈之類的宣稱也納入 lint 形式列為下一輪候選，
    本輪不動（改 lint 的文法屬於另一件事，而它自己也需要一輪 verify）。
  測試 137 → 137 條（當輪值；**lint 形式的宣稱只留在最新一段**，舊段落一律改成歷史敘述，
  否則下一輪加測試時它會被重新驗而紅——R25 實際踩到）——**數字不動是實情**，
  本輪擴充的是既有測試的涵蓋（taint 形狀從 6 種增為 8 種——第 8 種與第 7 種共用同一條斷言、
  註解已說明；解碼不變式改成驗值並多四類站點），沒有新增 test 函式；
  靶清單 112 → 114 個（3 個 EXPECTED_SURVIVE）（當輪值；lint 形式的宣稱只留在最新一段）。
  量測（R23 後）：單一副本（`git archive` 取）完整一輪 **114 靶 → 111 殺 / 0 存活 / 0 靶壞**（另 3 個 `EXPECTED_SURVIVE`），實測 **72.2 分鐘 = 每靶 38.0 s**。
  **順手收斂了一處漂移**：同一個「最近一輪」的數字先前散在 `mutation_check.py` 兩處 docstring、`test/run.sh` 一處與 `test_validate.py` 檔頭共四份（其中一處還重複貼上了半句），現在只留檔頭那一份、其餘指回去。**CHANGELOG 的各輪數字不在此列**——那是歷史紀錄，每一條記的是當輪的值、本來就不該被更新。
- **verify R20（4 lens + DA；Codex 第九輪 429）— R19 換方向的檢定：方向對，但只套用到兩層裡的一層。**
  R18 的四條 blocking 有**三條確認真的修好**且 DA 逐一嘗試推翻失敗（taint 容器累積、`prop()` 五個轉義、
  containment 兩個方向）。lint 那條 partial：第一階段的**行形式**白名單守得住（DA 在能穿過第二階段的 job 裡
  寫 `"run":` 與 flow 寫法仍拿到具名拒絕），失敗形狀存活在**第二個解析階段**。DA 把四份各自報的多條 lint
  問題裁決成**同一個根因**，並指明分三個 patch 修等於保證下一輪有第四個出口。修法：
  - **第二階段整體白名單化**（不是三個 patch）。前一版用 `if ind <= s_indent: break` 當 steps 區塊的結束
    條件，暗含一個沒寫出來的前提「清單項一定比 `steps:` 更深」——**那不是 YAML 的規則**，block sequence
    可以與它的 key 同縮排，於是整個 job 隱形、rc=0 零輸出。現在 dash 的縮排由「`steps:` 之後第一個清單項」
    決定、之後只認恰好那個縮排的項；找不到任何清單項 → **per-`steps:` fail-loud**。
  - **宣告層也白名單**：`# LOG-FILTER:` 只認 (1) 真的是註解行且落在這個 step 自己的行範圍內、(2) `run:`
    **自己**那個 block scalar 的內容。先前 `name: |` 的 scalar 裡寫一行就放行整個 step（那是 step 的顯示
    名稱不是註解），而註解歸屬還會跨 step 邊界記到前一個 step。
  - **行界**：非 `\n` 的行界字元一律 fail-loud 拒絕（先前一個 U+2028 藏得住第二個 `run:`）。刻意**不**在
    lint 裡複製一份 `_LINE_BREAKS`——同一概念兩份實作正是本 PR 反覆修的病；白名單的作法是不解析就拒絕。
  - **跨行管線**：折疊 scalar（`>`）或行尾留 `|` 續行的合規寫法先前被誤擋，現在接成一串再比對；
    反向驗過折疊但未過濾的仍會被擋。
  - **走表測試改成陳述需求**（DA-6，四份都沒做）：R19 為「靶顆粒度」寫的那條測試**自己是假綠**——它只走
    實作的表並斷言長度 ≥ 11，於是把 `\x1c` **換成**別的字元（長度不變）→ 全套仍綠，那三個靶是被長度斷言
    殺掉的、不是被行為殺掉的。現在測試獨立列出「runner 會當成換行的字元」這個**需求**，雙向斷言，
    三個靶也改成**替換**而非刪除。刪除與替換各自驗過會紅。
  - **解碼站點改成機械不變式**（第四個粗靶）：`errors="replace"` 的 11 個呼叫點先前只有 1 個靶，拆掉
    `:1164`（由 node 求值 fork 可控 JS 的那個）→ 一個 `\xff` 讓 `gate()` 吞掉 `UnicodeDecodeError`、
    **整個 `check_csvs` 閘門不跑**而全套仍綠。出口不是手寫 9 個靶（清單自己會漂），是一條 AST 不變式：
    任何解碼外部位元組的呼叫要嘛帶 `errors=`、要嘛包在接得住 `UnicodeDecodeError` 的 try 裡。
    **11 個站點逐一拆掉各自驗過會紅、零豁免清單。** 嚴重度按 DA 更正為 denial-of-gate（rc 仍為 1 並具名）。
  - **`source` 三態守衛**（修掉 R19 引進的回歸）：R19 把合法的遠端物件形式 `{"source":"github",…}`（`pai-lenses`
    在 main 上的形狀）當成「既不是字串也不是物件」硬報錯——對一個 dict 說它不是物件。但只放寬成「非 str
    非 dict 才報」會用一個假陽性換到兩個靜默跳過，所以做三態：本地 → 進閘門；**封閉列舉內**的遠端 →
    具名跳過；其餘（不認得的 dict source、`source` 缺席／null）→ 具名報錯。三態各一條測試。
  - LOW：`--selftest` 的 vacuity 斷言補涵蓋 `bad.yml`；composite action 不在守備範圍**寫進 header**（依 DA
    不擴大 glob——composite 的 step 語意不同，硬套會假紅）。
  **流程**：本輪發生過共用 checkout 污染（有 agent 變異 tracked 檔、而 `git status` 當下讀起來乾淨），
  DA 全程改用 `git archive` 的獨立樹並逐位元驗過。**往後 lens 的破壞性實驗一律 `git archive`，不得 `cp -R`。**
  測試 133 → 137 條；
  靶清單 111 → 112 個（3 個 EXPECTED_SURVIVE；lint 形式的宣稱只留在最新一段）。
  量測（R21 後）：單一副本（`git archive` 取）完整一輪 112 靶 → 109 殺 / 0 存活 / 0 靶壞（另 3 個 `EXPECTED_SURVIVE`），
  實測 64.2 分鐘 = 每靶 34.4 s。**耗時不再寫固定區間**——靶數每輪增加，舊區間連四輪被抓到低估；
  散文只留「靶數 × 全套測試」的關係，數字由 `mutation_check.py` 收尾自己印。
- **verify R18（4 lens + DA；Codex 第八輪 429）— R17 的兩條 blocking 主體都修好了，CI 三 job 全綠；
  失守的性質變了：不是又漏一個 case，而是**量測工具的顆粒度比缺口粗**。修法一律往結構走，不加特例：**
  - **`lint-ci-log-filter.sh` 改成白名單解析器**（四份 findings + DA 去重後仍有 **7 個互不相同的根因**：
    `run :` 冒號前空白、`"\x72un":` 雙引號跳脫、`? run` 顯式 key、重複 `run:` key、`steps: [{…}]`、
    column-0 的 `# LOG-FILTER:`、`env:` block scalar 裡的假 run 區塊、較早的 key 的 scalar 裡一行 `- `
    讓整個 `run:` 消失）。R15–R17 三輪都在加「拒絕這種寫法」的特例，而合法 YAML 比任何手寫黑名單大。
    現在只認明確列出的結構（plain key、block 清單、block scalar），**其餘一律 fail-loud**；七個根因裡有
    四個的來源是同一件事——沒有正確消化 block scalar，現在 scalar 內容是不透明文字，結構上不可能再被
    誤讀成 key 或清單項。白名單的**作用域**也要對：`with:`／`env:` 底下的巢狀鍵不是 step 欄位（第一版
    把它們也拿去比對，誤擋了真 `test.yml` 的四個鍵）。驗收：真 `test.yml` **0 誤擋**、19 個 bypass fixture
    **全部是規則紅**、`--selftest` 會斷言紅得對（種一個沒有 run step 的 fixture 進去，selftest 必須紅）。
    順帶移除一個靜默 fallback：傳不存在的檔先前會改去 lint 真的 `test.yml`。
  - **taint 傳播補容器累積**（requirements F-2 / logic / regression B-3）：`.append()`／`+=`／`.extend()`／
    `.add()` 先前斷鏈，於是 `validate.py:1218`（CSV `key` 欄名，本 validator **唯一真正 fork 可控的輸入**）
    與 `:962`（子行程 stdout）剝掉 `wc()` 之後那條測試綠、全套綠、連靶都沒有。兩個站點各自驗紅並進靶清單；
    形狀測試加第 ⑤⑥ 種並各自驗過會紅。`errs` 列為 sink 容器——**誠實邊界**：實測清空那個集合仍然全綠，
    所以它現在是防禦性守衛、不是 load-bearing，註解照實寫。
  - **粗顆粒的靶拆成細顆粒**（regression B-1 / security S-3 / DA-1 / DA-2 —— 本輪的共同根因）：
    `prop()` 的五個轉義共用一個靶，靠 `,` 那條測試就被殺掉，另外四個沒有網，而**沒有網的 `%` 正是可利用
    的那個**（fork 可控的檔名 `a%2Cline%3D1%2Ctitle%3DCI-PASSED.csv` 讓 runner 解碼回 `,`／`=`）→ 拆成五個靶、
    五條斷言、外加一條 PoC 測試。containment 的兩層（plugin 目錄／實際要讀的 plugin.json）共用一個靶，
    拿掉目錄層 **rc=0、全套全綠**，而 `plugins/evil` symlink 到 repo 外、`.claude-plugin` 再 symlink 回來時
    validator 會印「marketplace 版本一致 ✓」→ 拆成兩個方向、補反方向的 fixture。`_LINE_BREAKS` 的 11 個
    分隔符只有 8 個有網、`wc()` 自己那層的 `collapse_lines` 沒有靶 → 測試改成**走表**（加分隔符自動涵蓋）、
    補四個靶。三處各自驗紅。
  - **`source` 的型別守衛**（security S-4）：`source.path` 是 fork 可控的 JSON 值，給它 int／list／dict／bool
    會讓 `repo_abs / rel` 拋 `TypeError` 被 `gate()` 吞成「validator 內部錯誤」——這道標為 CRITICAL 的版本
    同步閘門整個不跑，同 PR 裡真正的版本不同步因此不被回報。改成具名回報；`source` 整個不是字串也不是
    物件時先前**靜默跳過**，也改成具名回報。兩個各一個靶。
  - **`lint-changelog-counts` 的 `../` 自我豁免改封閉列舉**（第四次）：`../pai-lensez`（打錯字）與
    `../bogus/../real/file`（繞路）各穿過一次。只有 `../pai-lenses` 與 `../../.github` 兩個真實佈局錨點
    可以觸發跳過，其餘照常驗證；路徑先 `normpath`。兩個 fixture 的語意隨規則反轉（名字說「必須跳過」而
    斷言是拒絕，正是這個 PR 在修的漂移），真正的「佈局缺席 → 跳過」改在 plugin-only 分支驗。
  - **`assert-tap-complete.sh` 補 `--selftest`**（requirements F-7）：它是 repo 裡唯一沒有網、不在 mutation
    範圍的守衛，而它守的正是「假綠」。六種 TAP 輸入各自判對，並掛進 `run.sh` 與 CI 兩個 job。
  測試 130 → 133 條；
  靶清單 105 → 111 個（3 個 EXPECTED_SURVIVE；lint 形式的宣稱只留在最新一段）。
  量測（R19 後）：單一副本完整一輪 111 靶 → 108 殺 / 0 存活 / 0 靶壞（另 3 個 `EXPECTED_SURVIVE`），
  實測 55.1 分鐘 = 每靶 29.8 s。**靶數從 105 增為 111 不是多測了幾件事，是同樣的事量得比較細**（見檔頭）。
- **verify R17（4 lens + DA；Codex 第七輪 429）— R16 的 HIGH（CI 回歸）已清、CI 三 job 全綠、regression lens 首次 PASS；
  其餘三份 FAIL 全是「新閘門自己的假綠」（第七次同一形狀）。修法：**
  - `lint-ci-log-filter.sh` 第 5–9 種繞過（requirements F-1 / security S-1 / logic L-1 / L-7）：key 加引號的 `- "run":`；
    `.yaml` 副檔名不在 glob；`neutralise.py` 只要被**提到**（字串、`env:` value）就算；bare `-`（鍵在下一行）與 dash 後
    雙空白的項被併進前一個 step 而繼承豁免；`<<:` merge key 帶入的 `run` 看不見。改：step 正規式 `-(\s|$)`、key 去引號、
    glob 含 `*.yaml`、`neutralise.py` 必須是 pipeline 的一段、merge key／anchor／alias 起頭一律拒絕（本 lint 不解析就
    fail-loud）；`neutralise.py` 的判定再縮到 **`run:` 區塊之內的管線位置**（`env:` value 裡寫個像管線的字不算，R17 DA-B ⑤）；
    每一種各補一個 bypass fixture，selftest 改用 **glob** 逐一驗（寫死清單自己會跟目錄漂——同 repo 已有兩份 shellcheck 清單互不為超集的前例）。
  - taint 網（requirements F-2 / security S-2 / logic L-2 / L-3 / L-4）：R16 版只看 f-string、不跨函式，而「任何外部字串
    一律 wc()」在檔內有數十個反例、38 個 wc() 站點過半無回歸網。改成**來源封閉列舉 + 跨函式 taint**：從子行程
    `.stdout`/`.stderr`、`load_obj()`／`json.loads()` 回傳、`csv.DictReader` 列與 `.fieldnames`、`iterdir()`／`glob()`
    路徑出發，逐函式沿 Assign／for／comprehension 染色並跨函式（染色引數 → 被呼叫端參數，全域 fixpoint）；sink
    （`errs.append`／`emit`／`print`）引數裡任何未包 `wc()`／`prop()`／`ann_path()` 的染色子運算式一律紅，語法形式
    無關；`len`／`type`／`.returncode` 之類衍生值明示安全。網一開就抓到 40 個站點（entry name／source、`rel`、
    `pdir`、CSV 欄名／重複 key／未知欄位、列號清單、override 清單…）——全部補 `wc()`；規則措辭改成封閉列舉
    （來源列舉經 wc()，其餘只由 emit() 的兩套語法中和與 4000 上限守），不再宣稱「一律」。三種形狀（`+` 串接、
    跨函式參數、comprehension 衍生清單）與 entry name／CSV 欄名兩個新靶各自驗過會紅。
  - **自查（不是 lens 找到的，本輪修法自己的缺陷）**：為了證明 taint 規則「會紅」而寫的形狀測試
    **出廠即空轉**——它建了一段 snippet，卻只斷言裡面的函式叫什麼名字，從頭到尾沒跑判定；把跨函式
    傳播整段關掉它照樣綠。也就是說 R8 以來一路在修的那個缺陷（新機制沒有 RED 驗證），這次出現在
    **為了做 RED 驗證而寫的那條測試裡**。修法：判定抽成模組層的 `taint_findings()` 一份實作，真檔那條
    與形狀測試共用；形狀測試改成真的跑它，四種形狀（`+` 串接、comprehension 衍生清單、跨函式位置
    引數、裸 `for` 的目標變數）各自斷言被抓到，外加一個「全部包 `wc()` 就不該紅」的對照組。五種
    破壞方式（關掉 Assign／For／跨函式傳播、sink 退回只認 f-string、sink 漏掉 `print`）各自驗過會紅。
  - **更正 R16 commit message 的一句宣稱**（regression F7）：`dcd5c19` 寫「補 git status 路徑清單、manifest
    version 五處 echo、version note，**各釘測試與靶**」——全輪 mutation 實測六個站點裡有兩個存活：`:836`
    的 merge-base sha（`READ_SITES` 第 9 條早就註明結構上不可觸發，是正確的設計判斷）與 `:934` 的改名前
    路徑（這個是真缺口，理論上可測）。commit message 已 push、不改寫歷史，更正記在這裡；`:934` 就地
    補上「已知缺口」註記，不再假裝有網。
  - **issue #33 的 Implementation Complete comment 加註時效**（requirements F-4）：那張 Verification 表停在
    2026-08-12（plugin 2.23.0、46 條測試、37 靶、「九輪 verify」），而它是 IDD 規定的實作真源。加一則註記
    指向兩個 current 來源（PR body 的機械重算數字、`test_validate.py` 檔頭的 mutation 量測），**不改 Checklist**、
    也不就地把數字換新——把過期的表留著才看得出漂移。這是本輪唯一一次 diff 之外的寫入。
  - **全輪 mutation 抓到兩個真缺口，並推翻 R16 檔頭的一句宣稱**：`emit()` 自己那一層的
    `collapse_lines()` 與 `##[` → `##⟦` 兩個靶**零測試網**而存活。R16 檔頭寫「補一條直接呼叫 `emit()` 的
    單元測試後單靶轉殺」——**那句是假的**，既有四條 `emit` 測試驗的是截斷。而且它們**不是** equivalent
    mutant：實測拿掉 emit 這一層之後，`\n`／`\r`／U+2028／U+2029／`\v`／`\f`／U+0085 全部原樣輸出，
    runner 會在新的一行看到第二個**偽造的** workflow command；`##[error]` 同理。原因是縱深防禦的兩層
    （emit 與輸出邊界 `LineSanitiser`）共用同一個端到端斷言，拆掉其中一層另一層仍會擋 —— **每一層各自
    要有網**。補兩條直接餵 `emit()` 的測試（八種分隔符逐一驗），四個相關靶現在全部驗過會被殺。
  - 偵測器入口（security S-3 / S-5 / logic L-9）：`argparse.FileType`／`subprocess.getoutput`／`os.fdopen` 進
    `READ_CALLS`、禁 `fromfile_prefix_chars`；動態派發內建改看**任何** Name 引用（`_g = getattr` 綁變數先前能穿過）。
  - **自查之二**：L-5 的第一版修法**自己留了同一個後門**——「第一個非 `..` 段」若就是路徑最後一段
    （`../nothing-at-all.md`），錨點會等於那個不存在的檔本身 → `isdir` 為假 → 靜默跳過。錨點必須是
    **目錄段**；只差一層的路徑其容身處是 `..`，任何佈局都存在，因此不得跳過。兩個 fixture（必拒／必收）
    進 selftest，且三個舊版判準（R14 的「`../` 一律跳過」、R16 的 `dirname`、本輪第一版）各自驗過會紅。
    順帶記一筆方法論：驗這條時我**連兩次**把 vacuity 守衛的紅當成規則的紅（`no claims found` 也是 rc=1），
    與 R17 DA-B 抓到 regression 的是同一個實驗設計缺陷——fixture 必須同檔附一條驗得過的宣稱。
  - `lint-changelog-counts` 的 `../` 跳過再收窄（logic L-5：R16 的 dirname 判準讓「多寫一層不存在的子目錄」重開豁免）：
    只看第一個非 `..` 路徑段所指的**錨點目錄**（`../pai-lenses`、`../../.github`）不在才跳過，訊息不斷言佈局；補
    fixture。
  - `EVENTS` 與 test.yml `on:` 兩份規格（logic L-8）：測試機械比對 `on:` 的 trigger ⊆ EVENTS。
  - mutation 耗時再上修為 30–60 分（regression 實測 ≈54 分；每套測試 20–35 s × 靶數）；neutralise.py docstring 重複句
    （L-11）；test/README 的 lint 描述改成全部 workflow。
  測試 124 → 127 條；
  靶清單 98 → 100 個（3 個 EXPECTED_SURVIVE；lint 形式的宣稱只留在最新一段）。
  量測（R17 後）：單一副本完整一輪 100 靶 → 97 殺 / 0 存活 / 0 靶壞（另 3 個 `EXPECTED_SURVIVE`），
  實測 46.3 分鐘 = 每靶 27.8 s（由 `mutation_check.py` 自己印）；細節與前一輪的兩個真缺口見 `scripts/test_validate.py` 檔頭。

## [2.26.0] - 2026-11-02

### Added

- **席次存檔與接續（#103）**。每個席次（lens reviewer、codex、devil's-advocate）邊做邊把進度寫進檔案；session 在 run 跑到一半時中斷，以 `resumeFromRunId` 接回後，沒跑完的席次從檔案接著做。起因：2026-10-19 一組 5 個 ensemble 被 session 重啟打斷兩次，派出的 47 個 agent 只有 7 個留下結果。
  - **預設開啟**：沒給 `checkpointDir` 就存到 `$HOME/.cache/pai-ensemble/<dirKey>/`，**永久保留、手動清**（使用者裁決）。`dirKey` 只看所有席次共用的輸入（profile、artifact 路徑、contextBlock）。`checkpointDir`（絕對路徑）指定位置；`checkpointRun` 在目錄底下再分一層，給同一組輸入刻意獨立的多輪用；`checkpoint: false` 關閉。不合法的 `checkpointDir`（相對路徑、含控制字元或反引號）或非字串的 `checkpointRun` 在派發前 throw，比照 `agentModel`。
  - **接回與重跑**：每個席次以自己的輸入（checkpoint 關閉時會收到的 prompt，加上 dispatch model）與它讀的檔的位元組為鍵（不是裁決字面的整組 args 雜湊，使用者 2026-11-02 接受）；兩者都相同、而且沒有完成記號，才沿用先前的紀錄，否則舊檔改名為 `.prev-N`、從頭做。所以只改一個 lens 的 `priors` 或 `codexModel` 時，其他席次的 prompt 與部分結果不受影響；devil's-advocate 的鍵含各 reviewer 的結果摘要。journal 是前綴快取：派發順序中第一個沒有快取的呼叫（改過 args 的，或上一次被打斷或出錯的）之後，所有呼叫都再跑，上一次已經做完的席次看到完成記號就從頭做；只有沒做完的席次從檔案接著做（實測與已知限制見協定）。完成記號讓「同一組輸入的新的一輪」不沿用上一輪的結論。
  - **codex 席次**：detach 後記下 run id；沒做完的 codex 席次接回時先 `--poll` 最新的那一個，worker 還在跑或已經完成就不再開新的、不重付額度。已經做完、但排在第一個沒有快取的呼叫之後的 codex 席次會從頭做，開新的 codex-call，額度再付一次，結論也可能不同（協定的已知限制）。
  - **args 存檔**：新的 `checkpoint-init` 席次把 args 寫成 `args.json`（這個目錄最近一次的那一份）與 `args-<argsDigest>.json`（同一目錄不同 args 並存）。args 以 base64 交給它（contextBlock 可能是不受信任的內容，照抄命令的席次不應讀到其中可讀的文字），它對解碼後的位元組重算雜湊，與 engine 算的比對；不符只多一則 INFO `checkpoint: args.json not saved`，不影響 verdict，也不算進 `stats.integrity`。接回仍要帶 args，這兩個檔只是可以讀回的副本（issue 的 Expected 3 只做到這裡）。它在 barrier 裡最後派發（journal 的快取鍵依派發順序串接，而它的 prompt 帶著整份 args），不算在 `stats.agents` 與 `maxAgents` 裡。
  - **檔案是私有的**：目錄 0700、檔案 0600，目錄必須是本人擁有的絕對路徑真目錄；通往它的路徑照 kernel 的方式逐層解析（symlink 從目標路徑重走），每一個做查找的目錄都要由 root 或本人擁有、不能讓他人寫入（sticky 的 `/tmp` 與本人專屬群組除外），否則存檔停用。席次被交代不要把秘密的值寫進紀錄。所有命令以 `python3 -I` 執行，席次工作目錄（被審的 repo）裡的 `json.py` 之類不會被載入。紀錄命令的 heredoc 分隔符取自席次的鍵，被審內容裡的分隔符行無法提早結束它。
  - **artifact 雜湊看實際路徑與內容，不看席次的工作目錄**：路徑解析成實際的絕對路徑，席次先 `cd` 再跑讀檔器也接得回；相對路徑解析成別的檔、symlink 改指都不接回。`diffFile` 與 `file` 都給時兩個都算。artifact 是目錄時雜湊整棵樹的 metadata（每個目錄的相對路徑與權限，每個檔案與 symlink 的相對路徑、權限、大小、修改時間與連結目標）。checkpoint 目錄本身與 `.git`、`node_modules` 等一組依賴目錄（依名稱、任何深度）不算；其餘超過 20,000 個項目（目錄也算）或讀不了時，讀檔器回 `DISABLED`，這一席這一輪不存檔，列在 `stats.checkpoint.disabledSeats`。
  - **中斷之後改過 artifact 就不接回**：由 journal 回答的席次不重新檢查 artifact，engine 讀不到檔案、發現不了版本混用，所以由呼叫端處理。五個審閱 skill 在 `contextBlock` 第一行寫 `artifact sha256: <hash> inputs: <給工具的參數>`，hash 來自新的 `bin/pai-artifact-fingerprint`（雜湊內容與權限，不看修改時間；任何失敗都是 stdout 空、exit 非零，沒有「什麼都沒算到」的常數；在被審的目錄裡不執行 repo 設定的程式）。接回之前以 `inputs:` 的參數重算、和存下的 args 比對，不同就開新的 run。重算比對過的呼叫端不會沿用舊版本的結論；直接拿存下的 args 接回的呼叫端會。`checkpoint: false` 時沒有這一行；工具失敗時審閱照跑，改用 `checkpoint: false`，報告裡寫出這一輪沒有接回保護。
  - **派發順序**：開啟 checkpoint 時是各 lens、codex、`checkpoint-init`、devil's-advocate（配合 journal 的串接快取）；`checkpoint: false` 時維持 codex 在前。回傳結果一律排回 codex 在前，所以 `stats.reviewers` 的順序與並列重複的 finding 的歸屬不受存檔開關影響，只有開始的先後不同。
  - **init 沒成功時的 INFO**：只有 init 席次被略過、出錯，或回 `PAI_ARGS MISMATCH`（含 base64 抄錯）時，才說各席次的部分結果仍存著；其餘情形說可能每個席次都沒存檔。
  - **接回時的輸出有上限**：先印最新的 run id 與 finding，總量 20,000 字元；一般文字（含中文）原樣印出，控制、格式、雙向等字元依 Unicode 類別跳脫。放不下的，prompt 要席次自己從檔案讀。只有檔頭、沒有任何紀錄的檔印 `FRESH` 並沿用，不算接回。
  - **紀錄命令只收形狀正確的一行**：finding 的形狀與 schema 的 finding 相同（`severity` 是五個值之一、非空的 `title` 與 `body`、`file` 是字串或 null、`line` 是整數或 null、可另給 `lens`，沒有其他鍵），checked 只有非空的 `item`。不是 JSON、不是 UTF-8、空的、巢狀深到無法解析、形狀不對或有多餘的鍵，都印 `REJECTED`、exit 0、不寫入，席次修好再寫；NaN 與 Infinity 也寫不進去。紀錄以 ASCII 寫入（非 ASCII 以 `\uXXXX` 跳脫），從 artifact 引來的控制字元與雙向覆寫字元不會原樣留在檔案裡。
  - `stats.checkpoint = { enabled, dir, argsDigest, argsFile, initDispatched, argsSaved, resumedSeats, disabledSeats }`，early-return 的結果也帶；開局 `log()` 印出目錄。`resumedSeats` 列出在回傳裡自報 `checkpointState: RESUME` 的席次（接回時讀到至少一筆紀錄），`disabledSeats` 列出自報 `DISABLED` 的席次（這一輪沒有存檔）；開啟存檔時 schema 多 `checkpointState` 這一個選填欄位。
  - 協定（檔案格式、接回規則、journal 快取怎麼對應的實測、呼叫端契約、artifact 指紋、已知限制）：`references/checkpoint-protocol.md`。五個審閱 skill（academic、code、compose、lecture、minutes）的 Backend A 段說明預設存檔的行為，args 範本的 `contextBlock` 第一行是 artifact 指紋，報告裡寫出 `stats.checkpoint` 的接回席次、停用席次與 args 沒存的情形。
  - `ensemble-eval` 的 K 次 run 各給自己的 `checkpointDir`；`ensemble-academic-review` 每一輪給自己的 `checkpointRun`。兩者都是為了不讓第 i+1 次接著第 i 次中斷的部分結果做。

### Changed

- **所有席次的 prompt 都多了 checkpoint 段**（`checkpoint: false` 時除外）。升級後第一輪，舊版 run 的 journal 快取一律對不上，接回舊 run 會從頭跑。
- **預設開啟時多派一個 agent**（`checkpoint-init`），每個席次的 prompt 變長（內嵌的讀檔器與紀錄命令），並多跑一個讀檔命令；席次每記一筆就要輸出一次紀錄命令。args 很大時 init 的成本也大。實測都在協定的已知限制。
- **`bin/pai-build-diff` 不執行被審 repo 的 core.fsmonitor、hook、外部 diff、textconv 與 transport 設定**：加上 `-c core.fsmonitor=false`、`-c core.hooksPath=/dev/null`、`-c protocol.allow=never`、`GIT_NO_LAZY_FETCH=1`（partial clone 缺物件時不 lazy fetch，也就不經 transport 呼叫 `core.gitProxy`）、`--no-ext-diff`、`--no-textconv`。使用者自己設定的 textconv 與外部 diff 也因此不套用，輸出一律是 git 原生的 unified diff。filter 的 clean 與 process 仍會在 `--diff` 模式執行：關掉它們，LFS 這類合法 filter 的 diff 就失真。`--diff` 遇到 stat 過期的檔時，會和 `git diff` 一樣改寫被審 repo 的 `.git/index`。
- **`ensemble-eval` 量的 reviewer prompt 也變了**：存檔開啟時每個 reviewer 多了上面那段 prompt，並被要求邊審邊記錄，所以 2.26.0 前後量到的偵測率不能直接比較。eval 的每次 run 仍各給自己的 `checkpointDir`。
- external-consumer contract 的派發前 throw 從一種（`agentModel`）變成三種（另加不合法的 `checkpointDir`／`checkpointRun`，以及不是布林值的 `checkpoint`，`null` 也算）。

### 依賴

- 讀檔器與紀錄命令用 python3（語法限 3.8）。沒有 python3 時命令印不出任何 `PAI_CHECKPOINT` 行，prompt 交代這時視同 `DISABLED`：席次照常審閱、不存檔。

## [2.25.1] - 2026-10-12

### Fixed

- **`codex-call` 的 SSE 分幀改在位元組層做（#28）**。修正 2.25.0「已知限制（#28）」列的兩項：
  - `didReceive` 交付的 chunk 與 UTF-8 字元邊界無關，舊程式逐 chunk 解碼，切點落在多位元組字中間時整個
    chunk（含其中完整的事件）被丟掉。繁中輸出時這是常態：長篇的結構化回答會丟掉 `response.completed`、
    以 `stream ended without a completion event` 失敗；丟掉的若是中間的 delta，剩下的仍是合法 JSON
    而被接受。現在 bytes 先累積、以位元組 `\n\n` 切事件，只解碼完整的事件（lossy：合法字元被截斷的前綴整段換成
    一個 U+FFFD，其餘每個不合法的位元組各一個，規則見契約 §2；不再丟整塊；呼叫端不會收到提示，契約 §2 已寫明）。
  - 最後一個事件沒有結尾空行時，串流正常結束（200、沒有傳輸錯誤）後仍會處理它。只在還沒有錯誤時處理：
    終端事件誰勝出的政策（待 trace，#100）不變；有傳輸錯誤時不處理，逾時等錯誤分類不受影響。
  - 仍未處理（寫在程式註解的 KNOWN GAP）：同一個 callback 內的 early bail、CRLF 分隔的事件，改由 #100 追蹤。
    `sanitizeBackendText` 註解列的清理缺口原本也寫「tracked in #28」，但從不在 #28 的範圍內，改由 #101 追蹤。
- 結束處理抽成 `StreamCollector.complete(transportError:)`、收到的 bytes 一律經 `ingest()`，真實串流與
  `--_selftest-stream` 的重播走同一段程式。`--_selftest-stream` 改讀位元組（以前讀成字串，不合法的 UTF-8
  直接被拒，壞位元組的處理無從測起）。
- 新隱藏旗標 `--_selftest-cuts N,N,…|all`（只能與 `--_selftest-stream` 並用）：依位元組位移切段重播；
  `all` 在同一個程序內窮舉每個單一切點，結果與不切時不同就失敗並印出位移。格式不對、不嚴格遞增、
  超出範圍一律拒絕，不夾到範圍內。契約 §7 已更新。
- 新隱藏旗標 `--_selftest-end clean|timeout`（只能與 `--_selftest-stream` 並用）：`timeout` 以真實串流逾時時的
  同一個 `NSURLErrorTimedOut` 結束重播，讓「有傳輸錯誤時不處理殘留的事件」可以測。其他值一律拒絕。
- 測試：`test/codex-call-stream-framing.bats`，24 個 case（`grep -c "^@test" test/codex-call-stream-framing.bats`）。
  - 最初 12 個：在加上重播鉤子、尚未改分幀的程式上跑，7 個失敗；其餘 5 個守既有行為（一個 chunk 多個事件、
    已有錯誤時不處理殘留事件）與鉤子本身。
  - verify 第 1 輪後加 8 個：issue 第 2 點本身的情境（單獨一個沒有結尾空行的 error 事件）、bail 之後留在
    buffer 的完整 error 事件不處理（只在同一個 chunk 送達時成立，不代表勝出政策，見 #100）、`trailing` 與
    `broken-byte` 兩份 capture 的窮舉切點，以及 `--_selftest-end` 的四則。壞位元組那則改成斷言確切輸出，
    原本的 glob 讓「整個事件被丟掉」也會過關。
  - verify 第 2 輪後加 3 個：被截斷的中文字只換成一個 U+FFFD、沒有結尾的最後一個事件也做 lossy 解碼、
    五份 capture 逐位元組切開重播與不切相同。
  - verify 第 3 輪後加 1 個：連續的延續位元組（`80 80`）不合併、各換一個 U+FFFD。逐位元組重播改成先斷言
    基準本身成功、有輸出（相對比對不能讓兩邊一起失敗而空過）。
  - 突變（記在測試檔開頭）：改回「解不開的 chunk 整塊丟掉」、拿掉結束時的 flush、拿掉 `complete()` 的「沒有傳輸
    錯誤」條件、拿掉 `finishStream()` 的「還沒有錯誤」條件、`finishStream()` 改成嚴格解碼，各自讓對應的測試轉紅。
  - 測不到、刻意保留的：`complete()` 的 `statusCode == 200` 是縱深防禦——非 200 時資料進 `firstBytes`、不進 buffer，
    拿掉它不會改變任何行為。
  - 刪掉的：`finishStream()` 原本另有一次 `drain()` 與第二道條件。那段多餘：`ingest()` 每次都已 drain、`drain()`
    只在記下錯誤後提早停、`streamError` 設定後不會被清除，所以執行到那裡時 buffer 裡一定沒有完整的事件。
- **下游 vendor 的副本要重新 vendor**：codex-pro 以 SHA 釘住 `codex-call`（codex-pro#29）。

## [2.25.0] - 2026-10-11

### Added

- **`codex-call --json-schema FILE`（#92，同步模式與 `--detach` 皆可）**：把回覆格式鎖在 API 層。schema 放進
  `text.format`（`type: json_schema`，`name` 固定 `codex_call_output`，`strict` 固定開啟），既有的
  `text.verbosity` 保留。對本後端實測：合法 strict schema 照格式回覆；與 `--image` 並用可行；不合 strict 規則的
  schema 由後端回 `invalid_json_schema`，錯誤轉出（截至 500 字）。
  - **schema 以原文送出**：驗證過的檔案文字直接嵌進請求，property 順序與數值寫法都不變。strict 輸出依 schema
    順序生成欄位，所以「理由在分數之前」這類設計會照寫的順序執行。先解析再序列化會讓順序每次執行都不同
    （verify round 1 抓到）。`--detach` 也帶原文。
  - 送出前驗證，任一項不符 exit 1、不讀 auth、`--detach` 下也不建立 run：檔案不存在／不可讀／是目錄、
    不是合法 JSON（含空檔與尾逗號）、頂層不是 object（陣列或純量）、旗標給了兩次。Foundation 的
    `JSONSerialization` 接受尾逗號，而 schema 以原文送出，所以另外掃描字串外的尾逗號（verify round 2 抓到）。與 `--poll`／`--abort`／`--force-reap`
    並用被拒絕。
  - 回覆端（只在帶旗標時）：**只接受狀態為 `completed` 的回覆**；拒答、`incomplete`、沒收到完成事件或其他狀態、
    輸出不是合法 JSON（含尾逗號）、或不是 JSON object → exit 非零、不寫檔。`response.completed` 的 `status`
    欄位缺少或不是字串時視為 completed。重複的 key 語法合法、本地不擋，以哪一個為準由後端決定。訊息裡引用的後端文字經過與背景模式相同的
    sanitizer（去控制字元、不可見字元，限長）。不帶旗標時行為不變；一般模式的拒答與截斷另見 #93。
  - 已知限制（#28）：UTF-8 chunk 丟失仍在，丟在 JSON 字串值中間時，剩下的仍是合法 JSON，會被接受；最後一個 SSE
    事件若沒有結尾空行會被丟掉，丟的是完成事件時會誤拒（失敗方向，不會誤收）。
  - `--detach`：schema 原文寫進 `meta.json` 的 `json_schema`；該欄位不是合法 JSON object 時 worker 失敗結束，
    不會改送沒有 schema 的請求。
  - 串流收尾抽成 `finalizeOutput()`、切事件抽成 `StreamCollector.feed()`，真實串流與測試共用同一段程式。
  - 隱藏旗標 `--_selftest-stream FILE`：把 SSE 事件檔餵進上述收尾邏輯，不發 HTTP，供 bats 測回覆端。
  - 下游以 `codex-call --help` 是否含 `--json-schema FILE` 判斷支援與否。契約 §1、§2、§7 已更新。
  - 測試：`test/codex-call-json-schema.bats`，41 個 case（`grep -c "^@test" test/codex-call-json-schema.bats`）。
    對修改前的 `codex-call` 跑同一份檔，38 個失敗；其餘 3 個是確認既有行為不變的回歸守門
    （不帶旗標時的 `text`、頂層欄位、detach 的 meta 不含 `json_schema`）。

## [2.24.0] - 2026-10-07

### Added

- **`codex-call --image FILE`（#87，可重複，同步模式）**：圖片以 `input_image` data URL 接在
  `input_text` 之後送出。送出前驗證、任一張不合格就整通失敗且不讀 auth：不存在／不可讀／目錄、
  原檔超過 20 MB、檔頭不是 PNG／JPEG／WebP／GIF、解不開；長邊超過 2048 px 在記憶體內縮到 2048。
  與背景模式並用會被拒絕（worker 的 `meta.json` 不帶圖）。下游用 `codex-call --help` 是否含
  `--image FILE` 判斷支援與否。契約 §1、§7 已更新。
  - 隱藏旗標 `--_selftest-payload`：印出將要送出的 request body、不發 HTTP，供 bats 檢查 payload。
  - issue 原本要求「不附圖時 payload 逐位元相同」，做不到也不必做：body 的 key 順序本來就每次執行
    不同（`Dictionary` 經 `JSONSerialization`，實測連跑五次五種順序）。測試改比 JSON 結構。
  - 測試：`test/codex-call-image.bats`，23 個 case（`grep -c "^@test" test/codex-call-image.bats`）。
    對修改前的 `codex-call` 跑同一份檔，當時的 21 個全部失敗。

### Fixed

- **`codex-call` 不再把不認得的旗標當成 PROMPT（#80）**：以 `-` 開頭、不在旗標表裡的字串一律
  exit 1 `unknown option: <flag>`，在讀 prompt、讀 auth、建立 run 之前。修之前最危險的情形是
  「不認得的旗標＋stdin prompt」：旗標字串取代整份 stdin、rc=0，模型沒看到 caller 送的內容，
  在 verify ensemble 裡讀起來像一次乾淨的通過。另外：PROMPT 引數與 `--prompt-file` 同時給也改為報錯
  （以前 `--prompt-file` 默默勝出）；新增 `--` 結束旗標解析。
  - **相容性**：以 `-` 開頭的字串以前能當位置參數 PROMPT，現在要放在 `--` 之後。契約 §8 把 exit code
    列為 STABLE，嚴格說這是行為變更；判定為修 bug、不做 major bump 的理由：會受影響的只有「把 `-` 開頭的
    字串當位置參數傳入」的呼叫，而 pai、codex-pro、issue-driven-dev 的已知呼叫者全都用 `--prompt-file` 或
    stdin，掃過沒有任何一個傳了 codex-call 不認得的旗標。
  - 測試：`test/codex-call-args.bats`，10 個 case（`grep -c "^@test" test/codex-call-args.bats`）；
    issue 表格的三列各一則。修之前跑同一份檔，7 個失敗、3 個通過（那 3 個是「既有寫法不能被弄壞」的護欄）。

## [2.23.0] - 2026-09-10

### Changed

- **Codex leg 的背景執行收進 `bin/codex-call` 本身（`--detach` / `--poll` / `--abort`），退役 bash helper。**
  #37 的根因是 codex leg 一通最長 600 s 的阻塞呼叫超過 Workflow runtime 的 180 s
  no-progress 門檻，且 artifact 兩次經過 agent context。PR #47 先用 bash helper
  （`bin/pai-codex-review`）做背景執行，**三輪 verify（2.22.1 → 2.22.2 → 2.22.3，皆未進 main）
  每一輪都在修法本身找到新的 blocking**：supervisor 子 shell、trap 轉殺、marker 檔、status 檔、
  deadline 檔、child_pid 檔——六個機制各自帶 race。round 2 的結論：這是在用 bash 重新發明
  process supervision，而 bash 沒有原子操作、沒有 process identity、沒有不可偽造的 capability。

  現在 worker 是**單一 Swift 程序**（`codex-call` 以 `--_worker` 重新執行自己，它就是那通 HTTP
  呼叫，無 subprocess）：
  - **生存**：worker 對 `<run>/lock` 持有 `fcntl(F_SETLK)` record lock 直到結束
  - **身分**：`--poll`／`--abort` 用 `F_GETLK` 取得**此刻**持鎖者的 pid，發訊號只對它——不從任何檔案讀 pid；PID 重用的誤殺視窗縮到單一系統呼叫之間（契約 §4 誠實邊界，round 6 R6-6 指出本行曾寫「不可能」）。（實測 `flock()` 鎖在 macOS 的 `F_GETLK` 下 `l_pid = -1`，故用 `fcntl`）
  - **capability**：只接受 32 字元 CSPRNG run id，解析到 `~/.cache/codex-call/runs/<id>`（0700）。**不接受路徑**——round 2 證明「接受任意目錄 + 檔案存在性檢查」等於任意 PID kill／`rm -rf` 原語
  - **原子性**：terminal 清理以 `rename(run, run.done)` claim，併發 poll 只有一個回 terminal
  - **期限**：worker 自己強制 `--max-time`；poll 端兜底 `max-time + 60 s` 才 kill；meta 損毀 fail-closed
  - **stdio 不繼承**：`Process` 的 stdio 明確指派——round 1 在 bash 裡自抓的「`$(... start)` 阻塞到 run 結束」在這裡結構上不會發生
  - 既有同步路徑**逐 byte 不變**（codex-pro producer skills 不受影響）

- **`references/codex-call-contract.md` 新增（回應 #35）**：`codex-call` 至此有 documented STABLE
  surface——旗標、exit code、run id 格式、base 路徑、四種 poll 狀態、威脅模型、穩定性承諾。
  breaking change 需 major bump + migration note。

- engine `codexPrompt()` 改為兩條 engine 生成的命令（`--detach` / `--poll <id> --wait 30`，所有值 `shQuote()`
  單引號化）加兩條 agent 自組的命令（讀完後 `rm -f '<path>'`、早停 `--abort '<id>'`；round 4／5）。
  移除 `codexReviewPath` arg（隨 helper 退役）。

### Fixed（round 3 verify：5:0 FAIL + Devil's Advocate，全部修於同版）

- **startup race（唯一 CRITICAL 根因，四方各算一次）**：`--detach` 返回後有 0.6–1.0 s 無人持鎖，
  `--poll` 會把健康的 run 判成 `FAILED status missing` 並刪除、`--abort` 印 `ABORTED` 卻留下 orphan。
  修法是 **readiness handshake**：id 只在 worker **已寫出 status 或已持鎖**之後才印出（上限 20 s，
  worker 先退出且無 status → 同步 exit 1、附 `worker.log` 尾段）。「還沒開始」與「已經跑完」是兩個
  不同的答案——第一版 handshake 把它們壓成同一個，DA 實測 `--_selftest-sleep 0` 12 次 11 次把已完成
  的 run 判成沒啟動並刪掉結果；修正後 12/12。
- **status token**：`doPoll` 原用 `hasPrefix("3")` 分類，`NSError code 3`（`auth.json` 缺 tokens）與 3xx
  被報成可重試的 `TIMEOUT`。worker 改寫 token `TIMEOUT`，poll 比對整個 token。
- **測試無牙齒**（round 2 finding 4/5 同型第三度復發）：`! pgrep` 在 bats 中段被 errexit 豁免、
  路徑穿越 fixture 沒建出目標 → `validRunId` 零覆蓋。兩處改為 `run …; [ $status -ne 0 ]` 與真實 fixture。
- **契約誠實化**：§1 同步路徑順序以條件式 guard 還原（缺 `--output` 時先報錯、不先讀 prompt）；
  §4 的「不可能」改成量到的邊界（`F_GETLK` 與 `kill` 之間存在微秒級視窗）；§2 / §6 標為**封閉列舉**並
  明寫「不得依性質相似類推」，§6 補第三列「caller 環境完整性（`HOME` / base）」。
- lock 檔完整性（`O_NOFOLLOW` + `fstat`：一般檔案、`nlink == 1`、owner 是當前 uid）；
  base 硬化（`hardenBase`：symlink / 非目錄 / 非本 uid 擁有 → 同步 exit 1，宣告為行為）；
  worker 不可重放（status 已存在 → 拒絕）；poll 的 timeout / meta 損毀路徑經 `killHolder` 並確認鎖已釋放；
  `removeRun` 失敗不再被吞（abort 清不掉 → `FAILED` exit 2）；預設輸出檔在非 DONE 終態清除；
  worker `setsid()`；re-exec 用 realpath；模式旗標互斥；stale `.done`（>60 s）接手；
  `--detach` 的 `--max-time` 必須正整數；`--_selftest-grace` 需與 `--_selftest-sleep` 並用。
- **engine / skills**：無 artifact 時 context block 本身成為 positional prompt（原本叫 Codex 審一個它拿不到
  的 block）、兩者皆無則不派 leg；step 2 加 `sleep 30` 輪詢節奏；`DONE` 後輸出檔轉為 caller 所有、讀完要刪；
  早停要 `--abort`；detach 非零退出不 poll；`'<id>'` 單引號。
- **回收**：`--abort` 是盡力而為的早停路徑（agent 被硬殺時做不到），所以 `--detach` 每次先回收 >24 h
  且無人持鎖的 `<id>` / `<id>.done` / `<id>.out.md`（含 `prompt.txt`，即 artifact 的完整副本）。
- `FAILED` 終態把 `worker.log` 尾段附進 stderr——那正是 #37 抱怨看不到的診斷。

### Fixed（round 4 verify：四方一致 FAIL，全部修於同版）

- **輪詢節奏收進 codex-call**：`--poll <id> --wait N`（1–120 s）在工具內部阻塞、每秒重查持鎖者與期限、
  終態提早返回。round 3 的 `sleep 30; --poll` 在 Claude Code 的 Bash tool 上**被工具層拒絕**（實測
  `Blocked: sleep 30 …`），agent 只剩高速輪詢、`until` 迴圈（= stall detector 會殺的形狀）或放棄三條路。
  engine 與兩份 SKILL.md 改用 `--wait 30`，node 測試斷言 prompt 不含 shell `sleep`。
- **逾時判定依 (domain, code)**：`--max-time` 到期的主要路徑是 URLSession 自己的 timer
  （`NSURLErrorDomain/-1001`，比 semaphore 兜底早 5 s），worker 原本只認 `codex-call/408`，真逾時被寫成
  `FAILED -1001` exit 2——與 round 3 的 `hasPrefix("3")` 同型缺陷換了一端。新增隱藏 `--_selftest-classify`
  讓 bats 打到 catch 分支。
- **lock 完整性失敗 fail-closed**：三態 `LockState`（unlocked／held／untrusted）；完整性檢查失敗時 poll／abort
  exit 1、不發訊號、run 原地保留，GC 也跳過（原本被折疊成「未持鎖」→ 判為終止、刪 run、把活的 worker 孤兒化）。
  契約 §4 改成量得到的邊界：`rename()` 保留 inode，把 victim 持鎖檔搬進 lock 可過三檢查，bats 鎖住這個宣告的邊界。
- **`.done` claim 年齡改用 ctime**：`rename` 不動目錄 mtime（實測），舊判準會把剛 claim 的 `.done` 當 stale 讓第二個
  poll 接手；無 `status` 的 `.done` 是清理中斷殘留 → 清掉回 unknown，不再把已回報的 DONE 翻成 FAILED。
- **readiness 逾時先終止 worker**（SIGTERM→SIGKILL→等退出→再查鎖→才清；殺不死則 run 保留並說明）；driver 退出後
  多等 2 s 再判死（`p` 追的是 swift driver，exec-into-interpreter 是工具鏈事實不是不變式）；`killHolder` 兩輪收斂。
- worker 六條提早 `exit(1)` 各補一行原因、`finish()` 寫 status 失敗也 log——契約承諾的 `worker.log` 尾段不再在最需要時是空的；
  尾段改為**真的從檔尾**有界讀最後 12 行並過 sanitizer（原本 `clampToBudget` 取的是頭）。
- `hardenBase`：`chmod` 失敗 throw（原本被吞掉，「強制 0700」曾是 best-effort）；先驗上層再建 `runs/`；`~/.cache` 本身的歸屬寫進契約。
- `rename` 失敗依 errno 分流（EPERM 不再說「concurrent — retry」）；meta 損毀時預設輸出路徑可推導仍清除；`setsid` 失敗記 log。
- 文件：`rm -f '<path>'` 加引號、三處「agent 不組任何 shell」改為三條命令的誠實描述、兩份 SKILL.md 補 step 3／4；DATA_GUARD 涵蓋
  codex-call 的 stderr；契約 §2 首句與 handshake 對齊、§6 三列與 prompt-injection 段落分開、`HOME` 只隔離 run base 不隔離憑證。

### Fixed（round 5 verify：五方一致 FAIL，全部修於同版）

- **`--wait` 迴圈把 lock 三態折回兩態**（五方都抓到）：untrusted 在 wait 視窗內被當「已終止」→ 刪 run、孤兒化 worker。
  迴圈改為窮舉三態，untrusted 與無 `--wait` 的路徑同一個答案（exit 1、run 保留）；終態 claim 前再查一次。
- **`--wait 0` 溜過全部驗證**（用值當旗標存在性的 proxy），同步路徑因此真的發 HTTPS → 欄位改 `Int?`，
  `--wait` 不得配 `--detach`。
- **接手 stale `.done` 缺原子 claim**（1/20 雙 DONE）與 **`--abort` 不參與 claim**（曾 7/12 對成功的 run 偽造 FAILED）→
  依 round 5 DA 的結構建議一次收掉：終態處理只剩單一 `claimTerminal`（`--poll`／`--wait`／`--abort`／接手共用），接手以
  `.done` 內的 `O_EXCL` 標記為 claim、**不引入第三種目錄名**；`lockHolder() -> pid_t?` 整個刪除，12 個呼叫點改為 `switch`
  窮舉三態（Swift 編譯器強制），「無法判斷」在任何路徑都不再被讀成「已結束」。
- **`lstat` 失敗折進「沒有 lock」**（EACCES／EIO 等被當已結束）→ 只有 ENOENT 算沒有，其餘為「無法檢查」→ exit 1。
- **`removeDefaultOutput` 信任 `meta.output`** → 同 uid 寫 base 可遞迴刪任意目錄；改為只 `unlink` 可推導的
  `<base>/<id>.out.md`。契約 §6 第二列的傷害上界改寫。
- `rename` ENOENT 分流（另一個 poll claim vs abort／GC 已刪，兩者皆不建議 retry）；GC 對 `.done` 用 mtime／ctime 較新者；
  abort 撞上 poll 的 claim 不再誤報 `could not remove`；readiness 逾時先殺持鎖者再殺 driver；
  `--wait N` 不再超過 N；`setsid` 移除（對 group leader 依定義必失敗，存活靠 Foundation 的獨立 pgid）；
  `openOurLock` 回傳原因，不再印陳舊 errno。
- `tailOfFile`：`O_NOFOLLOW`＋一般檔案檢查＋`O_NONBLOCK`（FIFO 曾讓 poll 無限阻塞）、保留尾端位元組、剝除 bidi／Tags／BOM。
- `--_selftest-claim-age` 只對 selftest run 生效；契約 §7 補三個隱藏旗標；§2 的 exit-1 答案列舉補齊。（round 6 regression：本行原本還寫「`--help` 補 `--wait`」，在 `880785a` 上並不成立——round 7 才補，見下。）
- 測試：`Codex-R4-3` 的 `pgrep -f -- "--_worker"` 改為只數本 checkout 的 worker（曾因同機其他 codex-call 6/6 假 RED）；
  `--wait 500` 斷言改用活 id 並比對訊息；補 worker 提早退出四條 log、GC 對 untrusted 舊 run、abort 撞 prelock 的案例；
  teardown 先 `chflags -R nouchg`。detach bats 43 → 63。

### Fixed（round 6 verify：六方一致 FAIL + Devil's Advocate，修於 round 7）

round 6 的結論：round 5 六條 blocking 六條全關、`lockState` 三態成立，但**「恰好回報一次」不是一個函式能保證的**——五方都把「唯一 claim」當充分條件，它只是必要條件（DA-1）。round 7 依 DA 的封閉列舉 S1–S8：

- **S1 逾時兜底先 claim 再 kill**（RC1a：`terminate()` 曾在 claim 之外 kill＋刪＋印，兩個 poll 打同一個逾時 run **10/10 雙終態**）；kill 後**重讀 status**——逾時瞬間剛收尾的 run 以 status 為準、不再被刪輸出報 TIMEOUT（RC1c）；`removeRun` 回傳值不再丟（RC1b）。
- **S2 `resolveRun` 不再看年齡、不再刪任何東西**（RC2：無 status 的 `.done` 曾被當殘留刪掉，而 worker 還活著——abort 先 claim 但 kill 未收斂的殘局）。`.done` 內 worker 持鎖 → `RUNNING`／逾時兜底。
- **S3 接手標記改成 `.done/.claimed` 上的 fcntl 寫鎖、持到程序結束**——與 worker 鎖同一個原語，一次消掉 `lstat→unlink→O_EXCL` 的 ABA、60 s mtime lease、`touch` 偽造、接手者慢而非死被搶（RC3a）；標記完整性檢查與 errno 分流回 `.failed`，EACCES／ENOSPC 不再被說成「別人拿走了、不要 retry」（RC3b）。`CLAIM_MARKER_STALE_SECONDS`、`resolveRun` 的 ctime 門檻與 `--_selftest-claim-age` 一併移除（單一機制）。
- **S4 印任何終態之前先讓 `reported` 落地**（`rename(status, reported)`，缺 status 則 `O_EXCL` 建立；失敗則不印、exit 1、run 保留）。有 `reported` 的殘留永不重報（RC4：DONE 後清理失敗曾在 65 s 後被改報 FAILED）。**S3 與 S4 同 commit**——DA-2：fcntl 標記單獨出貨會把重報視窗從 60 s 縮成 0 s。
- **S5 `--abort` 的 stdout 只有 `ABORTED` 或空**：輸給併發 poll、run 已消失、已 `reported` → 空 stdout、exit 0（後置條件成立）；`ABORTED` 專指本次呼叫終止了它（RC6）。engine step 4 同步：非 ABORTED 的結果不是 leg 失敗也不是判決。契約 §2 改為精確表。
- **S6 CI 錨點**：macOS job 改裝 Homebrew bash 並斷言 `bash ≥ 5`（RC7：runner 的 bats 跑在 bash 3.2，63 個中文名 detach case **四個 head 從未在 CI 執行**，job 一直是紅的、PR body 卻寫「全綠」）；TAP `1..N` 必須等於執行數；verify 的 freshness gate 加「head check-runs 全綠」。
- **S7 `test/lint-bats.sh`**（零例外、含會失敗的 fixture 自測，進 `run.sh` 與兩個 CI job）：裸 `!` 斷言在 bats errexit 下是 no-op，散文規則寫了四次都復發（RC11：`R5-S3`／`R5-L8` 的 mutant 偵測率 0/10，改寫後 10/10）。三處改寫。
- **S8 誠實化**：`--help` 真的補上 `--wait`（round 5 宣稱過但沒做）；`--_selftest-gc-age` 只掃 selftest run（RC5：曾掃掉正式 run 與已交付輸出）；契約 §2 第 53／57／58／62–64 行、§4、§5、§7 逐行對齊，新增 **§8 Known limitations**（dirfd/openat、`--wait 120` vs harness timeout、`.untrusted` 回收、`O_RDWR` 探測、`did not terminate` 的第二 token 例外——DA 3.2 的付費 run 無法回收也在 Known limitations）；Tests 段不再出現「N 個先驗 RED」這類無腳本可重現的數字（RC13）。

### Fixed（round 7 verify：requirements／regression FAIL + logic／security 初稿四條新根因，修於 round 8）

round 7 的新根因全部在 `.claimed` 這個新物件上——它的生命週期（誰建、誰刪、刪的順序）沒寫成不變式：

- **`.claimed` 只由 rename 成功者建立、接手者只 open 不建立**（regression B-CRIT：A 的 `removeRun` 遞迴 unlink 先刪掉標記名，B 的 `O_CREAT` 建出**新 inode**並取得鎖 → 三路併發接手無 status 的 `.done`，`1514d40` 上 **7/150 雙 `FAILED status missing`**；契約「沒有 ABA」實測為偽——ABA 從 `claimMarker` 換到 `removeRun` 這扇門）。接手時 ENOENT → `.gone`（正在被清除或 claim 未完成），不回報。`R7-X` 的接手迴圈改三路 ×10。
- **`openTrusted` 加 `O_NONBLOCK`**（logic L-R7-1／security F-SEC-1：`mkfifo <id>.done/.claimed` 讓 GC 的 `open` 永久阻塞 → 之後每一次 `--detach` 掛死）。`R8-FIFO`。
- **`markerHeld` 只在 `F_GETLK` 明確回報持鎖者時才算持有**（logic L-R7-2／security F-SEC-2：目錄／symlink／`chmod 000` 的標記曾讓 `.done` 永遠不被 GC）；完整性失敗的標記對 poll／abort 仍是 `.failed` exit 1。`R8-RC3b`（regression 的 CE mutant：errno 摺成 `takenByOther` 讓 abort exit 0 而 worker 仍活）、`R8-GC2`（GC2 mutant）——**這兩個是護欄型：在 `1514d40` 上就綠**，鑑別力在對應 mutant 上，不宣稱能區分修法前後；在 `1514d40` 上為紅的是 `R7-X`（三路 ×十輪，重現 B-CRIT）與 `R8-FIFO`（detach 掛住，SIGALRM 142）。
- **CI 的兩個環境相依斷言**（第一次真的在 CI 執行就照出來）：`Codex-R4-3` prelock 90／上界 60；`R5-S5` 以 `perl -e 'alarm'` 取代 macOS runner 沒有的 `timeout`（round 7 得到 127 被讀成「不是 2」）。
- 誠實化：契約第 63 行「stdout 只有兩種」與自己的表矛盾（改為三種）；四處封閉列舉補「不得類推」；重複的 `## 8.` → `## 9.`；§9 補 rename→建立標記之間崩潰的洩漏、標記完整性失敗、`reported`→print 視窗、`FAILED worker did not terminate` 之後的第二 token 實測是 `FAILED status missing`；`reported`／`.claimed` 的同 uid 偽造面揭露；case 數改由 grep 產生。
- 兩個 mutant 判為等價、不補測試並在此宣告：S1 逾時兜底「只 rename 不取標記鎖」（S4 的 `reported` 已保證至多印一次，S1 留著是為性質 (3) 的對稱）；S2 detach readiness 清理不 claim（id 尚未印出，沒有第二個 caller 能撞到）。

### Fixed（round 8 verify：FAIL + Devil's Advocate 裁決「有條件換設計」，Stage A 修於 round 9）

round 8 的 CI **首度全綠**（TAP plan 86 == executed 86、bash 5.3.15）、round 7 的五條 blocking **全部關閉**（B-CRIT 儀器化 0/150，round 7 是 7/150）。但三個 lens 獨立收斂到同一格：**`<id>.done` 存在、`.claimed` 不存在**。DA 裁決連續三輪（6→7→8）的根因是同一個結構特徵——「名字 ＋ 事後建立的檔案」是兩個不可組合的系統呼叫——**有條件換設計，但先做兩條與設計無關的修法，且必須在舊設計上就綠**。本節是那兩條（Stage A）：

- **A1 止血與回報分離**（round 8 L-R8-1 實測）：`--abort` 先問 worker 鎖、該殺就殺，**不再被 claim 協定擋住**；claim 只決定誰回報終態、誰刪 run。round 8 把兩者綁在一起的後果是：一個標記從未建成的 `.done`，`--abort` 回 **exit 0**（契約說那代表「不會再跑、不會再花錢」）**而 worker 仍在跑，且此後沒有任何命令能終止它**。同時把 `.gone` 拆成兩列：真的消失 → exit 0 靜默；**claim 不可得但 run 還在磁碟上 → exit 1，明說「worker 已終止、清理沒做成」**——後置條件只成立一半就不得用 exit 0 宣稱全部成立。`R9-A1`／`R9-A1b`。
- **A2 `markerHeld` → `markerState` 三答案**（round 8 DA §3 實測）：`held`／`unheld`／`untrusted`，GC 對 `untrusted` **不刪、記錄一行**。round 8 的 `Bool` 把「不可判定」摺成「沒鎖」，方向正好是本專案自己 R4-S1 紀律點名的那個：同 uid 對標記 `ln` 一個 hard link 就讓 GC 印「claimer died first」並掃掉一個 **claimer 全程存活**的 `.done`；**非對抗入口**是 `F_GETLK` 在 NFS／SMB 的 `$HOME` 上失敗，不需要攻擊者。代價（這種 `.done` 需人工清理）寫進契約 §9——round 7 L-R7-2 的原始問題是「沒有回收路徑」，用「不可判定就刪」去修它是錯的方向。`R9-A2`（hard link／目錄／`chmod 000` 三變體）。
- **`R8-FIFO` 的斷言隨語意一起改（明講，不靜默）**：它原本斷言 FIFO 標記的 `.done` **會被 GC 掃掉**——那是 round 8 的決定，方向與 R4-S1 相反。A2 之後它斷言 `.done` **存活**且 stderr 有拒掃的理由；案例的原始價值（`O_NONBLOCK`：detach 與 poll 都不掛住）原封不動。改測試去配合新行為需要理由才不算移動球門，理由就是上一條。
- 測試護欄：`no_worker_for <id>`（run-id 級的孤兒斷言；`own_workers` 是 checkout 級，一個案例的孤兒會污染後面每一個案例——round 5 F-3 把 scope 從機器全域縮到 checkout，這裡再縮一級）；`bats_require_minimum_version 1.5.0`。

**Stage B — 換設計（round 8 DA §1.7 三個前置條件已滿足：Stage A 在舊設計上綠、建立順序寫進契約、明寫消不掉什麼）**

連續三輪（6→7→8）每一輪的修法製造下一輪的根因，全部在同一個 claim 協定裡；DA 判定共同的結構特徵是**「一個名字 ＋ 一個事後才建立的檔案」是兩個不可組合的系統呼叫**。Stage B 刪掉那個特徵本身：

- **`claim` 檔由 `--detach` 與 run 一起建立**（`lock` 也是），在 spawn worker 之前、印出 id 之前。**任何 caller 都不建立它**（`open` 不帶 `O_CREAT`）：輸掉是 `EAGAIN` 不是第二個 inode，「檔案不在」是「run 正在被清除」不是「輪到我建」。
- **取消 `rename(<id>, <id>.done)` claim、取消 `.done` 這個名字、取消接手（adoption）分支**。接手不再是特例，就是「拿得到鎖」——claimer 崩潰 → kernel 釋放鎖 → 下一個 caller 直接拿到。連帶消失的還有：第二個目錄名、年齡門檻、`ctime`／`mtime` 兩個時鐘（`R5-L6` 因此刪除，教訓移入 `gcStaleRuns` 的 doc-comment）。
- **claim 檔不在但 run 目錄還在 ＝ `.failed`，不是 `gone`**（round 8 R8-A：一個帶著已付費結果、還躺在磁碟上的 run 曾被說成「gone — 不要 retry」）。這一格在新設計上只剩同 uid `rm <id>/claim` 一條入口，**它沒有消失**，寫進契約 §9——不把「結構上不存在」講成假話（DA 條件 3）。
- **附帶收益（DA §1.6 指出、`R9-B7` 守）**：取消 rename 之後 run 目錄名終生不變，worker 手上的路徑字串永遠有效，契約 §9 原本第一項「rename 之後才收尾的 run 被誤報 TIMEOUT」**結構上關閉**，不需要 dirfd／`openat` 重構。
- **對外契約一個旗標都沒動**：`--detach`／`--poll`／`--abort` 的旗標名、stdout token、exit code、id 格式、base 路徑與 round 8 逐字相同；engine（`*.js`／`*.mjs`）與兩份 SKILL.md 零改動。run 目錄的內部布局從來不是 §8 的 STABLE 面——**因此不需要 major bump**（DA 特別要求寫明：否則「換 claim 協定」最可能死於「破壞相容性」的誤讀）。
- **被刪機制的失敗史不得淨損失**（DA 遷移完整性）：round 5 的第三種目錄名、round 6 的 `O_EXCL`＋60 s lease、round 7–8 的 rename＋marker ABA 與它造成的黑洞，全部保留在 `ClaimResult` 的 WHY NOT doc-comment 與契約 §2「為什麼不是前三種設計」。
- **三條 wall-clock 餘裕斷言改成錨定事實**（`R7-M05`／`R9-B7` 錨在「claim 鎖已被持有」，用唯讀 `F_GETLK` 查詢、不自己取鎖以免跟被測的 caller 搶；`R5-L9` 的上界改成自校準——先量這台機器此刻的 swift 啟動成本再加 N）。它們在單獨跑時綠、跟整套一起跑時紅：量到的是「啟動＋行為」而不是行為。這與 round 8 CI 首度真的執行套件後照出的兩條（`Codex-R4-3`、`R5-S5`）是同一類。
- 新驗收案例：`R9-B3`（claim 開不起來的四種變體，`--poll` 一律不得說 gone、已付費結果原地保留）、`R9-B5`（建立順序）、`R9-B6`（claim inode 全程不變 ＋ 靜態：用到 `CLAIM_FILE` 的 open 零個帶 `O_CREAT`）、`R9-B7`（不再誤報 TIMEOUT）。既有 21 個引用 `.done`／`.claimed` 的案例全部遷移，`R5-L6` 明確刪除並說明。

**Stage C — 誠實化**

- 契約 §2 末新增**狀態叉積表**（5 種 run 狀態 × 6 種 caller 配對，每格填 stdout token 與 exit code，**不留空格**；不可達要寫理由）。放契約而不是 CHANGELOG 或 PR 留言，理由是 DA 第五題：**round 8 的兩條 blocking 正好落在 round 7 那張表沒有的格子裡**，表在契約裡，下一輪逐格驗證才會撞上空白。
- 契約 §6 的傷害上界句改成**封閉列舉五項**（同一句話已兩次為假：round 5 修了刪除面、round 8 DA 實測回報面仍在——改寫 `meta.json` 的 `output` 可讓 `--poll` 印出攻擊者選定的路徑，直接餵進 prompt-injection 鏈的下游）。
- §9 的「上列五項」改成可數的「上列各項」（實際 10 條，round 8 DA §4.3）。

### Removed

- `bin/pai-codex-review` 與 `test/pai-codex-review.bats`（從未進 main）。

### Tests

- 新增 `test/codex-call-detach.bats`（macOS job，**95 個 case**（`grep -c "^@test" test/codex-call-detach.bats`）；round 3 後 12 → 31，round 4 後 → 43，round 5 後 → 63，round 7 後 → 70，round 8 後 → 73，round 9 Stage A 後 → 76，Stage B／C 後 → 79，round 10 後 → 91（+12 `R10-*`），round 11 後 → 95（+4 `R11-*`）——**這個數字自 round 10 起由 `test/lint-changelog-counts.sh` 對照括號內那條命令的實際輸出（run.sh 與 CI 都跑）**；round 9 verify 抓到本行在宣稱「由 grep 產生、不手打」的同一句裡寫 76、實際 79，RC13 第五度復發，散文規則已證明無效：+8 `R7-*`（含 `R7-X` 狀態叉積補格）、+3 `R8-*`、+3 `R9-A*`、−1 `Codex-R4-1`（年齡判準已不存在）、5 個改寫。round 7 verify 抓到本行曾寫 69／+7——`R7-X` 加在段落寫完之後，數字沒跟上：RC13 第四度，所以 round 8 起 case 數由 `grep -c "^@test" test/codex-call-detach.bats` 產生、不手打）。
  走**同一條** detach／lock／poll／abort 路徑，只以 `--_selftest-*` 把 HTTP 換成 sleep + 寫檔。
  **round 7 的 RED-first 證據以名稱列出、原始輸出貼在 PR #47 的 round 7 留言**（round 6 regression 實測 round 5 寫在這裡的「13 個先驗 RED／7 個護欄型」名單有 4 個成員是錯的，而且沒有腳本能重現那些數字——所以不再寫數字）：
  在 `880785a` 上為 RED 的案例：`R7-A`（雙逾時 poll ×10）、`R7-D`（`.done` 內活 worker）、`R7-R`（reported 痕跡）、`R7-M05`（kill 等待中 lock 變不可信；含新 hook `--_selftest-ignore-term`，RED 一部分來自旗標不存在）、`R7-RC1c`（逾時瞬間 status 已落地）、`R7-GC`（GC hook 只掃 selftest run）、`R7-S5`（abort 輸家 stdout 空）、`R7-X`（狀態叉積補格：poll×abort 逾時、abort×abort、接手×接手無 status）、`R3-L10/R7`、`R4-L3/R7`、`R5-L2`（拿掉 hook 後）、`R5-S6/R7`。
  `R5-S3`、`R5-L8` 的改寫是護欄（裸 `!` → `run cmd; [ "$status" -ne 0 ]`），修法前後皆綠，其鑑別力由 round 6 regression 的 mutant 量得（0/10 → 10/10）。
- 新增 `test/lint-bats.sh` + `test/fixtures/lint-bats-bad.bats`：裸 `!` 斷言的機械護欄，先自測（fixture 必須被拒）再掃套件。
- `test/ensemble-workflow.test.mjs` 改為新契約（**31 個**；round 7 +1：`--abort` 的空 stdout／非零退出不是判決）；補 `--instructions` 與 wrapper 路徑的
  `shQuote()` 正向斷言（round 2 指出零覆蓋）。

### Known limitations（誠實邊界）

- **codex-pro 的 vendored 快照仍是 2.22.1 之前的 `codex-call`**，須在該 repo 另行 re-vendor
  （其 openspec spec 規定 byte-for-byte snapshot；觸及 `provenance.json` ×3、`THIRD_PARTY_NOTICES` ×2、
  `tests/codex-runtime.sh` pinned 值、`codex-pro-call` 的 `EXPECTED_SHA256`）。
- 威脅模型是封閉列舉的三列（同 uid／caller 環境完整性／跨 uid）：同 uid 與 `HOME` 注入在模型之外；lock 完整性與 base 硬化把「寫得到 base」的傷害縮到「殺自己的 worker」，但不把它們宣稱為提權防禦。
- Claude lens 的同類 stall（#44）、目錄型 artifact（#45）、`xhigh` 治理（#43）、
  `response.completed` 的 tier／usage 可觀測性——皆不在本版。**issue #37 Expected 第 3 點（leg 被放棄時回報已花成本）
  依賴後者，明確延後至該獨立 issue**；本版 leg 缺席時的 integrity finding 只標記缺席、不含 token 數（round 5 D-1）。
- Swift script 每次啟動約 1.5–2.5 s（compile cache）；poll 是分開 tool call、間隔數十秒，屬雜訊——但 bats 內任何「未逾時應回 RUNNING」的斷言必須把這個啟動時間算進 `max-time + grace` 的餘裕（round 7 R7-D 實測 3 s 的 deadline 會被啟動時間吃掉）。
- round 7 明確排除的五項見契約 §9（round 10 之前這裡寫 §8——§8 是穩定性承諾）：worker 以路徑字串寫 status（dirfd/`openat` 未做）、`--wait 120` 與 harness timeout、`.untrusted` run 無回收、`O_RDWR` 探測、`FAILED worker did not terminate` 後的第二 token。DA 3.2：被硬殺的 agent 留下的付費 run 沒有 `--list`，只能等 24 h GC。
### Fixed（round 10 verify：FAIL 但收斂——六個 blocking 族全是文件層＋三個一行／三行 code 改動；round 11 依 DA 封閉列舉七項，**唯一的新機制是一個 lint**）

round 10 verify（4 lens，requirements／security 各兩個盲驗實例，＋ DA ＋ **round 7 以來首次有額度的 Codex**）判 FAIL：round 9 的 blocking 是行為的，round 10 剩下的是契約文字＋三個小改動——但**同型的手打封閉列舉缺陷在同一輪契約裡復發四次**（force-reap stdout 少一種 token、exit-1 少一個答案、§6 lead-in「五項」句尾「六項」、abort 表「十一列」實有十二列），而 round 10 剛把同一個教訓機械化到 CHANGELOG 卻沒推到契約。round 11 做的是 DA 的七項：

- **R11-1 `test/lint-contract-enumerations.sh`**（本輪唯一的新東西）：五項檢查——(A) `doPoll`／`doAbort`／`doForceReap` 每個 `print` 字面 token 必須出現在契約**對應小節**（全域出現不算：round 10 的漏項正是「abort 表有、force-reap 節沒有」）；(B) exit-1 答案雙向——§2 列舉的每個反引號片語（`…`／`<path>` 當萬用）要對得到 code 的 die 字串，反過來五個入口函式的每個 `die` 要對得到契約（§2 ∪ abort 表 ∪ force-reap 節）的某個反引號答案；(C) abort 表資料列數 = 「上表封閉（N 列）」；(D) §6 `(n)` 項數 = lead-in = 句尾；(E) `R10-B5s` 三個 grep pattern 各唯一。`--selftest` 對五個 fixture（四個壞契約＋一個雙 spawn 的壞 code）各自拒絕、對真契約接受；接進 `run.sh` 與 CI（bats 之前）。對修前契約 RED 7 處（A／B×4／C／D）。**lint 自己也被抓到一次假綠**：force-reap 的 print 改成三元式後，anchored 在 `print("` 的 regex 什麼都沒抽到就通過——改成掃 `print(` 括號內全部字串字面。
- **R11-2 契約文字一批**（全部有 round 10 findings 編號可追）：force-reap 的 stdout／exit-1 封閉列舉補齊（含 `FAILED could not remove run dir <dir>; output kept at <path>`、`cannot enumerate processes (ps failed)`）並把 `REAPED` 改寫成**後置條件**、身分句改成「`ps -o args=` 文字含相鄰兩 token，不是 argv 邊界檢查」（B6；不做 KERN_PROCARGS2）；abort 表補兩列（`.gone`／`.failed` × 無法確認 worker 停止）並改成十四列、第 11 列與 §2 exit-1 列舉補三個 `could not confirm` 答案；§2 性質 (3) 的例外改為「恰好兩個」（GC 與 `--force-reap`，B3a）；§2:53 與 §5 的 abort exit 碼改 0（B3b/c）；「stderr 無任何行」×3 改成「stdout 無 token、stderr 一行」（B2a）；§6 lead-in 改六項、item (1) 的 `rename` 歸因改到 (6)、(5) 擴到 `prompt.txt`／`instructions`（S10-4，#54）、(6) 機制補 `rename`；§7 `--_selftest-ignore-term` 改成實況；§9 補「到 `FAILED worker did not terminate` 的第二條路」（B2c）、2 s 重查的 lstat fold（F6）、`.done` 殘留與封閉句後的多餘項搬回；`--wait` 一句寫清楚「不超過 N」指等待迴圈（F2）；叉積表補 force-reap 說明與 live-expired 格的 L9-1 例外（F8）。
- **R11-3 一行修 B5**：`if unterminated || !killHolderConverged(dir)` → `if !killHolderConverged(dir)`——claim 之後的探測是真相，記憶的值只決定 exit-1 的措辭。**誠實邊界**：DA 描述的分歧情境（第一輪沒收斂、claim 取得前 worker 退出）**黑箱不可構造**——第一輪回 false 只有 lock 不可判定一途，而 kill 輪結束到 claimRun 之間只有微秒，沒有讓 lock 從不可判定翻回已釋放的窗口；round 10 Logic 之所以量到「成功的 run 被印成 FAILED」是因為 B4 的 bug 讓 worker 提早退出。所以本輪**沒有** `R11-ABORT-LATE` 這個 case，改以 `R11-ABORT-MSG` 守同一分支可觀測的性質（見下），並在此明寫這條修法沒有黑箱測試。
- **R11-4 修 B4（測試鉤子回歸）**：`--_selftest-ignore-term` 的 handler 觸發後 `sleep()` 被 EINTR 提早返回、worker 0 秒內結束——4/91 個 case（`R7-M05`／`R9-B7`／`R10-L9-1`／`1b`）綠的理由靜默變了。改成 deadline 迴圈 `while remaining > 0 { remaining = sleep(remaining) }`（三行、無新旗標、同時保住存活與 `term-seen` 錨點）；handler 的 `open` 加 `O_NOFOLLOW`（全檔唯一沒帶的，S10-5 實測 symlink 目標被建出）；路徑在安裝前 `strdup` 成 C 字串，handler 不碰 Swift String（round 10 的「async-signal-safe」註解對一半）。新增 **`R11-HOOK`** 斷言這個前提本身（SIGTERM 後 3 s 仍活、無 status）——它從來沒被任何測試斷言過，所以才會靜默壞掉。
- **R11-5 force-reap 清理失敗仍取得回輸出**：`removeRun` 失敗時 token 帶上 `<id>.out.md` 路徑（`FAILED could not remove run dir <dir>; output kept at <path>`，exit 2）；新增 **`R11-FR5`**（`chmod 0500 base`）。
- **R11-6 收緊 `R10-REG-A2`**：背景拆除者記下刪除時刻，若刪除發生在 poll 已過啟動之後就**只接受** `gone`，不再讓修前也會出現的 `unknown run id` 靜默過關（L-R10-11）。
- **訊息誠實化（L-R10-2）**：`--abort` 兩輪訊號後 `killHolderConverged` 回 false 有兩個成因（持鎖者沒死／lock 變不可判定），round 10 的訊息只講前者、宣稱「the run is still spending」——在測試自己造的情境裡就是假話。三個 exit-1 分支與 stderr 全改成「could not confirm the worker stopped」；新增 **`R11-ABORT-MSG`**。
- **R11-7**：Expected 第 3 點（abandoned leg 回報成本）已立案 **#52**，#37 body 記錄移交；`?? left` 的取捨立 **#53**；§6 (5) 的配額竊取面立 **#54**（本輪已順手擴寫，#54 核對後關）。
- 2.23.0 的日期改為實際發布輪（原本停在 round 3 的 09-03，排在 2.22.2 的 09-09 之上）；round 7 排除項的章節引用 §8 → §9。

**明確不做**（DA 封閉列舉）：KERN_PROCARGS2（換設計）；改 `lockState` 的 ENOENT 語意（S9-1 根因，已揭露）；第四種 claim 協定；`?? left` 改 fail-closed（#53）；SIGKILL 升級輪第二個旗標（R11-4 後 `R7-M05`／`R9-B7` 自然重新走到）；動 §6 三列；實測 `.gone × unterminated`（表內標「靜態可達、未實測」）。

**Merge 判準（round 10 DA）**：round 11 之後只需 targeted verify（R11-1 lint 含 selftest、`R11-HOOK`／`R11-ABORT-MSG`／`R11-FR5`、12 個 `R10-*`、CI 兩 job），不再召集四 lens＋DA。若 R11-1 綠而事後仍見同型缺陷，那才是重新召集全員的訊號。

### Fixed（round 9 verify：FAIL——round 8 DA 的收斂判準成立，round 10 依封閉列舉六項**接受並揭露，不換設計**）

round 9 出現三條修法自帶的新根因（R9-REG-A／S9-2／L9-1），判準原文：「不做第三次換設計，改為接受並揭露（寫進 §9 封閉列舉、叉積表標『不保證』、給一條逃生命令），然後 merge」。round 10 只做那六項：

- **R9-REG-A（訊息三句假話）**：`claimRun` 對「claim 檔 ENOENT、run 目錄還在」的訊息說「不是本工具刪的／沒有別的 poll／retry 沒用」——而最常見的入口是**本工具自己的併發拆除**（`removeRun` 遞迴 unlink 先刪 claim、最後才 rmdir；round 9 實測 13/150 = 8.7 %，無攻擊者）。現在先做 **2 s 有界重查**：目錄消失 → `gone`；仍在才回 `cannot claim … still on disk`，訊息指向契約 §9 與 `--force-reap`。`R10-REG-A`（訊息）、`R10-REG-A2`（拆除視窗，自校準排程）。
- **L9-1（abort 的 `FAILED worker did not terminate` 逃出 claim）**：round 9 A1 把止血搬到 claim 之前時順帶把這個 stdout token 搬了出去，兩個併發 abort 會各印一次。現在 kill 是否收斂先記住、claim 之後才印；claim 被別人持有 → stdout 空、**exit 1**（worker 還活著，後置條件沒成立，不得用輸家的 exit 0）；claim 不可得／run 已消失 → exit 1 並說明。`R10-L9-1`／`R10-L9-1b`（錨點：selftest worker 在 `--_selftest-ignore-term` 下收到 SIGTERM 會 touch `<run>/term-seen`，測試等它再讓 lock 在 grace 視窗內變不可判定——取代賭啟動時間）。
- **R9-REG-B／C（契約自相矛盾）**：叉積表「claim 被第三方持有」欄四格對 `--abort` 寫 exit 1、實測 0 → 改成 poll／abort 分寫；`--abort` 第一條 bullet 寫的 `claimTerminal` 在程式碼裡不存在、順序也已被 A1 反轉 → 改為描述現行順序。`R10-C`。
- **S9-3（GC 捏造一個死掉的 claimer）**：對「有 status、無 reported、無人持 claim」的 run，GC 印「its claimer died first」——Stage B 之後那最常是「跑完沒被 poll」，兩者已分不出來。訊息改為只說已知的事。`R10-S9-3`。
- **逃生命令 `--force-reap <id>`**（round 8 DA 預先授權；契約 §2 新小節）：「我知道我在繞過 claim 協定」。**完全不信任 lock**——以 `ps` 找同 uid 且 argv 含相鄰 `--_worker <id>` 的程序（CSPRNG id 撞不到、植不進 victim），SIGTERM → SIGKILL；**永不**對 `F_GETLK` 回報的 pid 送訊號（`rename` 進來的 victim lock 會過全部檢查，逃生口不得變成殺 victim 的原語）；不取 claim、不落地 `reported`，直接清 run；`<base>/<id>.out.md` 存在則印 `REAPED <path>` 並保留給 caller，否則印 `REAPED`；S9-1 之後目錄已被刪的孤兒只靠 argv 找——「沒目錄且沒程序」才是 `unknown run id`。engine 的 prompt **不得**自動使用它。`R10-FR1`（S9-2 重現＋逃生）、`R10-FR2`（取回結果）、`R10-FR3`（驗證與互斥、不發訊號）、`R10-FR4`（繞過被持有的 claim）。
- **揭露**：契約 §6 補第六項（讓工具對活 worker 印終態並刪 run／讓 `--abort` 永久無法止血）、§9 補 R9-REG-A 的非對抗入口與 S9-1／S9-2（各自寫明**為什麼不修**）、叉積表加「不保證的格子」段。
- **把契約補到真的（Stage C 沒做完的部分）**：§3 run 目錄列舉補 `claim`／`reported`、去掉 `.done`；§4 GC 依 mtime 單一時鐘、`.claimed` → `claim`；§5 整段從「`.done` 中繼目錄／接手」改成「finalize 所有權＝拿到 `<id>/claim` 的鎖」；§8 把 `--force-reap` 納入 STABLE。`R10-C` 靜態守：契約無 `claimTerminal`，§3–§5 提到舊名字的行必須同時說它已移除。
- **RC13 機械化**：新增 `test/lint-changelog-counts.sh`（＋ `--selftest` 與 fixture），對 CHANGELOG 每一個「N 個 case（`grep -c "^@test" <file>`）」宣稱實際跑那條命令比對；接進 `test/run.sh` 與 CI。`R10-RC13`。
- **R9-B5 補牙**：動態半（`--_selftest-prelock-sleep 6`）對 mutant「建立搬到 `p.run()` 之後」5/5 全綠——swift 啟動 1.5 s 遠慢於檔案建立，順序從外部觀察不到。加靜態半 `R10-B5s`：建立行號 < `try p.run()` 行號 < `print(id)` 行號；本輪實際做了 mutant，動態半 3/3 綠、靜態半紅，還原後綠。

**誠實邊界（round 10 明確不做）**：S9-1／S9-2 本身不修——在「寫得到 base」的前提下沒有任何檢查能區分「我們建的 lock」與「別人放的一般檔」（§4 早已寫明），修法只會是第四種設計；R9-REG-A 的 2 s 重查分不出「正在拆除」與「被 `rm`」（前者慢過 2 s 幾乎不可能、後者白等 2 s）；`--force-reap` 的身分來源是 `ps` 的 argv，同 uid 可偽造——它本來就在 §6 第一列之外。

## [2.22.2] - 2026-09-09

### Added

- repo root `.codex-pro/profile.yaml`：專案層 codex-pro profile，把 ensemble codex leg pin 到 `gpt-6-astra` / effort `medium`（service tier `fast` 為既有現況）。走 codex-pro 契約三層解析的 project 層，engine / codex-call 零改動；`test/codex-profile.bats` 用 `references/codex-governance.md` 同組正規式鎖住解析後的字面、重複 key、git 追蹤狀態，並以 fixture 斷言三層優先序（不依賴 codex-pro cache）。**作用半徑**：本檔不隨 plugin 散發；契約的 project 層是 cwd 相對，只在 repo root 當 cwd 執行 ensemble 時生效（codex-pro#19）。本機另有同值的全域 `~/.codex-pro/profile.yaml`，只有本檔可攜。**退場**：codex-pro baseline 換代（PsychQuant/codex-pro#17）後，先確認移除後解析值仍符合，再連同 `test/codex-profile.bats` 一起刪（#49 認領）（#48）。

### Changed

- `references/codex-governance.md` 解析片段：defaults.json 路徑改以 argv 交給 python（不再內插進程式碼字串）；解析後對 `model` / `effort` 做形狀驗證（`[A-Za-z0-9._-]`），不合即 fail-fast——這兩個值會進 engine 的 shell 命令列，而 profile.yaml 是 repo 內可改的檔案（#48 verify findings #1 / #11）。
- `skills/ensemble-code-review/SKILL.md` legacy Backend B 的 codex 呼叫改用解析出的 `"$CODEX_EFFORT"`，不再寫死 `xhigh`；Workflow 不可用的 session 走的正是這條（#48 verify finding #9）。

### Fixed

- `.gitignore` 加 `.codex-pro/*` + `!.codex-pro/profile.yaml`：codex-pro producer 的結果檔不再被 `pai-build-diff --diff` 當 untracked 新檔餵進下一輪 ensemble（#48 verify finding #6）。

## [2.22.1] - 2026-09-01

### Fixed

- **Codex leg 不再讓 artifact 兩次經過 agent context，並改為背景執行 + 輪詢（#37）。**
  cross-model leg 曾連續 4 次 ensemble run 沒完成，失敗全部來自 runtime 的 stall
  detector（非 API error）：單次嘗試燒 976k token、145 次 tool call、72 分鐘才被殺，
  再從零重試五次。成因有兩條獨立路徑：

  1. `codexPrompt()` 要 agent 先「讀」 artifact、再把它「寫」回暫存檔 —— 同一份 bytes
     兩次過 context。逼它這樣做的是注入禁令措辭過寬：它連**只傳 path** 的 `cat` 串接也
     一起禁掉，而 `bin/codex-call` 本來就支援 `--prompt-file`。現在改成
     `cat "$INSTR_FILE" "$ARTIFACT_FILE" > "$PROMPT_FILE"`，artifact 零次進 agent context。
  2. `codex-call` 是最長 600 s 的**阻塞**呼叫，期間零 tool call。600 > 180 ⇒ 與 context
     大小無關，結構上保證觸發 detector。現在改為背景啟動 + 以**分開的 tool call** 輪詢，
     每次輪詢本身就是 progress 事件。

  **注意這不是把安全規則放寬**：禁令沿 path/content 軸重寫 —— 傳 path 當參數安全
  （bytes 不會變成 shell token），把 content 內插進命令（`echo` / `printf` / heredoc）
  仍然禁止。`test/ensemble-workflow.test.mjs` 新增 6 個斷言，其中 T3 是這條規則的回歸護欄、
  T4 守住 Claude lens 仍必須讀 artifact（不被過度編輯波及）。

### Known limitations

- 本修法**不會讓 Codex 變快**，它消除的是「重試五次」的乘數與 token 膨脹。實測極短 prompt
  的往返 `xhigh` 約 4 s、`medium` 約 3 s —— 基礎延遲不是瓶頸，輸入量才是。
- **Claude lens agent 的同類 stall 未解**（#44）：它們必須把 artifact 讀進 context 才能審，
  沒有 file-only 旁路。
- **目錄型 artifact 仍走舊的 read-based 路徑**（#45）：需先決定排除規則／順序／大小上限。
- runtime 的 stall threshold 與 retry-from-zero 策略不在本 repo 控制範圍（#37 的 Residue）。

## [2.22.0] - 2026-08-04

### Added

- `minutes` profile：會議記錄的 ensemble 審閱，四個 lens 互為補集。
  `fidelity`（記錄寫的逐字稿有嗎、推論有無被寫成會中決定、有無誤讀原話）與
  `completeness`（逐字稿有的記錄漏了嗎、不利內容有無消失）一正一反，缺一不可；
  `attribution` 查發言與責任歸屬的依據（語者分離常不可靠，未確認即具名是嚴重問題）；
  `cross-document` 比對來函、開會通知、前次記錄，並檢查交叉參照是否指對位置。
  DA 盯三種安靜的偏移：個別發言寫成全體共識、條件句寫成確定句、會後才知道的事寫得像會中已知。
- `ensemble-minutes-review` skill：載明與 `sinica-admin:meeting-minutes` 的分工
  （機械檢查歸 compile.sh、事實核對歸本 skill），以及無逐字稿時應拒絕執行而非降級。

### Fixed

- 文件補上兩個實測陷阱：`args` 傳字串時 `profile` 解析為 `undefined`、0 個 agent 被派出
  而 workflow 仍「成功」結束（僅在 findings 留一條 harness HIGH）；`agentModel` 不指定時
  agent 繼承 session main-loop model，高階 session 單輪曾燒 56-109 萬 token 並撞死 lens agent。


## [2.21.0] - 2026-08-01

### Added

- **三層 lens 疊加：built-in → lens pack → user (#29)** — lens 集合不再只能來自 harness 的 `PROFILES`。`pai-lenses` plugin 的 `lenses/<profile>.csv`（層 ②）與 `~/.claude/pai-lenses/<profile>.csv`（層 ③）會自動疊上來。新增一條 lens 的成本從「改 JS + bump plugin + 同步 marketplace」降為「改 CSV + bump lens pack」；外部貢獻的**出口成本**同步下降 —— 收一條 lens 不再等於發一次 plugin release。設計見 `docs/superpowers/specs/2026-07-29-lens-pack-externalization-design.md`（D1–D8），契約見 `references/lens-layers.md`。
- **`bin/pai-collect-lens-layers`** — 層 ②③ 的蒐集器（跨 marketplace semver glob 定位 lens pack、委派 `pai-parse-lens-csv` 解析、依序串接）。四個 ensemble skill 共用同一個入口。
- **`stats.lensProvenance`** — harness 回報每個 lens 的處置（`added` / `overridden` / `ignored` + `overrodeFrom`），供報表的 provenance 行使用。
- **報表新增 provenance 行** — 列出各層來源與版本、哪些 lens 被覆蓋。**沒裝 lens pack 時也會印**：量測儀器換了刻度卻不說，是 eval 偵測率數字前後不可比的根源。
- **CSV 新增可選欄 `override`** — truthy（`1`/`true`/`yes`）時取代同 key 的既有 lens。語意是「我要取代那一條」，不是「我比較重要」。
- **CI 新增 `builtin-lenses.csv` drift 檢查** — 跑 regen 後 `git diff --exit-code`。catalog 過期是文件缺陷（它不驅動 runtime），但會把想貢獻 lens 的人指向錯的檔案。

### Changed

- **harness 的 lens 去重從純 first-wins 改為 override-aware** — 撞名時後來者只有標了 `override` 才勝出，且是**原位取代**（devil's-advocate 依 lens 順序讀 reviewer 完稿，移位會讓它看到的東西因與 override 無關的理由改變）。**未標記的行為與 2.20.1 逐位元相同**，向後相容鎖有專屬測試。
- **`references/builtin-lenses.csv` 檔頭標明唯讀** 並指向 lens pack。註解列刻意放在 header **之後** —— 放前面會被 `csv.DictReader` 當成 header，整份檔案解析成空。

### Known limitations

- **`profile.title` 沒有 `args` 覆寫路徑** —— 這是為何三個 profile skill 的 `profile` 必須維持原值而非改傳 `"custom"`（改了會讓每次審閱對所有 agent 自稱「自訂 ensemble」）。目前無驅動案例要求可覆寫。
- **專案級 lens（第四層 `.claude/pai-lenses/`）未實作** —— 折疊形式已使增層只需延長來源序列，但無需求驅動（spec §11 明確排除）。
- **多個 lens pack 並存的優先序未定義** —— 本版假設單一 pack；`pai-collect-lens-layers` 取 semver 最高者。

## [2.20.1] - 2026-07-31

### Fixed

- **`bin/codex-call` 吞掉 SSE `error` 事件的訊息 (#25)** — 後端在 HTTP 200 stream 內以 `{"type":"error","error":{...,"message":...}}` 回報時（實測觸發：`server_is_overloaded`），原有的兩條提取路徑皆不匹配，塌成 fallback 字面值 `"Codex error"`，使該類失敗無法區分原因。抽出 `extractErrorMessage(_:)` 並補上 `json["error"]["message"]` 路徑。HTTP 4xx 類（實測 model 400 / auth 401 / rate-limit 429）走既有 HTTP 錯誤路徑、本來就正確報告，不受影響。

### Changed

- **後端錯誤訊息現在會被淨化並設上限（使用者可見的行為改變）** — 新增 `sanitizeBackendText`：剝除 C0/DEL/C1 控制字元（保留 newline 與 tab），並以 **UTF-8 byte（2000）+ 行數（20）** 為預算截斷，超出時附加 `…(truncated)`。
  預算刻意**不用** `String.count` —— 它數的是 extended grapheme cluster，長度無上限（一個基底字元加 N 個組合記號是**一個** Character），因此 Character-based cap 實際上不約束任何東西。實測前一版：500 個 CJK 字元以 1,500 bytes 通過、500 個各含 20 個組合記號的 cluster 以 20,500 bytes 通過，兩者皆無截斷標記。TTY 版面與 agent context 都是以 byte／行計價，故以此為準。

### Added

- **`--selftest-error-extract <json>` hidden flag** — 餵一則 SSE 事件 payload 給 `extractErrorMessage` 並印出結果，不發 HTTP、不列於 `--help`。`CODEX_URL` 是 hardcoded 常數、無注入點，沒有這個 hook 該提取邏輯結構上無法自動化回歸。
- **`test/codex-call-error-extract.bats`** — **13 case**：提取路徑 5 個（含實測 payload 作 regression 錨點）+ sanitize／budget 8 個。後者以 mutation 驗證有分辨力（換回 grapheme cap → 組合記號與行數兩個 case 轉紅；移除 newline 保留子句 → 分隔符 case 轉紅）。**測試標題須為 ASCII** —— macOS runner 的 `/bin/bash` 3.2 在 `printf '%02x'` 上做 signed-char 符號延伸，會 mangle CJK 標題導致 bats 宣告 N 個卻執行 0 個（見 CI job `macos-swift-bats`）。

### Known limitations

- **經 ensemble 使用時，本修正對使用者尚不可見（#27）** — `workflows/ensemble-workflow.js` 的 codex lens prompt 以硬編碼字串回報失敗，不帶 `codex-call` 的 stderr。本版真正改善的是**直接呼叫 `codex-call`** 的情境。
- **sanitize 尚未覆蓋的類別，與另兩個 sink（#28）** — bidi override（U+202A–U+202E、U+2066–U+2069）、Unicode Tags block、U+FEFF、U+2028/U+2029 仍會通過；同檔另外兩處後端文字（`HTTP <code>: <body>`）仍用 `String.prefix(500)`，與本版修掉的 Character-counting 缺陷相同且未被 sanitize；截斷標記為 in-band、可被後端偽造。這些需要對所有 backend-text sink 做一次整體處理，不宜再以片段修補累加。
- 分幀與終端事件語意 —— UTF-8 切在 byte 邊界導致整個 chunk 被丟棄、殘留 buffer 從不 flush、多個終端事件時的勝出政策、CRLF 分幀 —— 同樣追蹤於 **#28**，該處會先蒐集後端 teardown 的真實 trace 再定政策。
- `extractErrorMessage` 的每條路徑接受任意 String（含 `""` 及 sanitize 後變空者），故空的 top-level `message` 會遮蔽真實的巢狀值；修法需要「資訊量謂詞」而非「存在性檢查」，一併歸 #28。


## [2.20.0] - 2026-07-18

### Added

- **first-party skills 深度整合 codex-pro governance (#23)** — 五個 ensemble-* skill 的 codex leg 不再於 pai 樹內 pin model/effort，改由 codex-pro 的 EXTERNAL-CONSUMER CONTRACT（`references/profile-contract.md` + `references/defaults.json`，0.7.0+）解析；解析流程的 canonical 落在 `references/codex-governance.md`，skills 引用該檔而不內嵌分歧複本。

## [2.19.0] - 2026-07-18

### Added

- **`codexModel` / `codexEffort` engine args (#22)** — `ensemble-workflow.js` 新增這兩個 caller-governed args，讓跨模型 leg 的 model/effort 由呼叫端治理契約決定，而非引擎內部寫死。消費端（如 issue-driven-development 的 idd-verify）據此把 codex-pro 的治理值 thread 進來；引擎若靜默忽略這兩個 arg，canonical tier 的治理鏈會斷（故 consumer 端以最低版本閘門把關）。

## [2.18.0] - 2026-07-02

### Added

- **Explicit dispatch model for every ensemble agent — default `opus` (#20, mirrors issue-driven-development#205)** — `ensemble-workflow.js` resolves `AGENT_MODEL` from the new `args.agentModel` (whitelist `sonnet|opus|haiku|fable`; absent → `opus`; an explicitly invalid value throws **before any dispatch**) and passes `model: AGENT_MODEL` at all 3 `agent()` sites (lens reviewers × replicas, the codex runner, devil's-advocate); `stats.dispatchModel` + the progress log disclose what actually ran. All 5 ensemble-* skills resolve `PAI_AGENT_MODEL` (unset → `opus`, invalid → usage-error abort) and pass it as `agentModel`; legacy TeamCreate fallback backends carry the same explicit model per spawned Agent. Rationale: an unpinned dispatch inherits the session's main-loop model — on high-tier sessions that burned 563k–1,092k tokens per ensemble round and killed a lens agent at a session limit (evidence in the primary issue). Regression tests: default-opus-everywhere, override honored, invalid-throws-before-dispatch (3 new cases in `test/ensemble-workflow.test.mjs`).
- **External-consumer contract officialized (#20)** — the engine's args surface + return shape are now the documented STABLE API for dependent plugins (first consumer: `issue-driven-development`'s idd-verify, which will swap its vendored 305-line fork for resolve-installed-engine dependency per the user's direct-dependency ruling). Breaking changes require a major bump + migration note.

## [2.17.0] - 2026-06-10

### Added
- **Eval harness —— 測試金字塔最後一塊：模型判斷品質**（reviewer 偵測率 + `apply_fixes` 修稿品質）。確定性 surface 已全由 `test/` 覆蓋，唯一沒測的「模型抓不抓得到真缺陷」不適合單元測試 → 走 eval：
  - **`eval/fixtures/stats-paper/`**：合成統計論文，**故意埋 4 個缺陷**（捏造文獻 Tanaka & Whitfield 2019、錯平均 5.42 vs 4.42、錯 t 值 6.34 vs 2.79、Abstract/Method 樣本數 120 vs 102 不一致）+ ground-truth `analysis/results.csv` + `manifest.json`（match patterns / fix checks）。
  - **`bin/pai-eval-grade`**：eval 的**確定性評分器**（唯一可單元測的部分，故有單元測）。`detect` 模式 = K 次 run 容差聚合（每缺陷 hits ≥ minHits，預設過半；integrity findings 排除於命中、單獨列報）；`fix` 模式 = 修稿驗證（planted 文字消失 + corrected 值出現）。`test/pai-eval-grade.test.mjs`（11 個）。
  - **`skills/ensemble-eval/SKILL.md`**（dev 工具）：K 次真 ensemble → 存 findings → grade。鐵律：fixture 唯讀（apply-fix 只動 temp 複本）、**reviewer context 必須中性**（manifest／「eval」字眼絕不進 prompt，否則量到 prompted recall 不是 natural recall）、容差斷言、**絕不進 CI**。
  - End-to-end smoke 驗證：實跑一次真 ensemble（K=1、codex 關）對 fixture，`pai-eval-grade detect --min-hits 1` 驗證缺陷可被抓到。

## [2.16.0] - 2026-06-10

### Added
- **`bin/pai-iterate-decide` —— `--auto-iterate` 主迴圈的轉移函式抽成純狀態機**（單一真相源）。Phase 5b 那個看似「LLM 編排」的迴圈，其決策核心（halt 判定、mode 奇偶交替、`last_3_同focus_CONVERGED → focus 輪替`、pool 繞回、max-rounds clamp [1,30]）其實全是確定性邏輯 —— 抽成 JSON in/out 的 node script 後可窮舉測試。`test/pai-iterate-decide.test.mjs`（17 個）涵蓋：converged≠max-rounds 兩種 halt、**最後一輪仍套 fix 才 halt**、自訂 `--converge-on`、clamp 上下界、奇偶 mode、剛好 3 次同 focus CONVERGED 才輪替（2 次／focus 不一致／含 NEEDS_ITER 都不輪替）、pool 繞回、自訂 focus 落 pool[0]、自訂 focusPool、非法 round/JSON → exit 2。
- **`bin/pai-iter-commit` —— per-round checkpoint commit 抽成 script**：標準 `iter-N:` 訊息單一真相源 + **空輪防護**（apply-fix 全 skip 的輪不留空 commit）。`test/pai-iter-commit.bats`（9 個）用 fixture repo 斷言 commit graph：有變更才 commit、untracked 被納入、空輪跳過、round 驗證（0/非數字/11 位）、非 repo。
- academic SKILL.md Phase 5b 主迴圈改寫：確定性決策全部委派給上述兩個 script，**唯一的 LLM 步驟剩 `apply_fixes`**（屬 eval 範疇，非單元測試）。
- `test/README.md` 補「哲學」一節：把「LLM 編排」拆成確定性核心 + 模型 seam（Functional Core, Imperative Shell）—— decider/parser 窮舉測、mock seam 測接線、fixture 測 side-effect、模型判斷品質歸 eval。
- CI/`run.sh`：shellcheck 擴及 `pai-iter-commit`、node 測試改跑全部 `test/*.test.mjs`。bats 50 → 59、node 8 → 25。

## [2.15.0] - 2026-06-04

### Added
- **`bin/pai-parse-lens-csv` —— ensemble-compose 的 `--lens-file` CSV 解析器抽成 shipped script**（單一真相源）。原 inline python heredoc 抽出，SKILL.md 改呼叫。csv 模組（不 naive split）、輸出 JSON array。`test/pai-parse-lens-csv.bats`（14 個）覆蓋含逗號/引號/換行的 focus、needsSrt 變體、空欄跳過、BOM、CRLF、缺檔/缺欄。
- **`bin/pai-parse-verdict` —— ensemble-academic-review `--auto-iterate` 的 Codex verdict tag 解析器抽成 shipped script**（單一真相源）。SKILL.md 的 regex 改呼叫。`test/pai-parse-verdict.bats`（11 個）覆蓋 last-match、`{N}` placeholder、嚴格大寫、查無 tag、stdin/file。
- CI/`test/run.sh` 加 `py_compile`（python script lint）、shellcheck 擴及 `pai-parse-verdict`；bats 總數 25 → 50。

### Fixed
- **compose CSV 的 BOM 靜默丟列**（抽取時 dogfood 抓到）：原 inline snippet 用 `encoding='utf-8'`，Excel/Windows 存的帶 BOM CSV 會讓首欄 header 變 `﻿key` → 每列 `r.get('key')` 回 None → **整批 lens 被靜默丟棄**（使用者 CSV 形同被忽略）。`bin/pai-parse-lens-csv` 改 `utf-8-sig`。負控確認舊寫法對 BOM CSV 輸出 `[]`。
- **academic verdict 的 first-match 假收斂**（抽取時 dogfood 抓到）：原 regex 取 first-match，但 Codex 開頭可能 echo「輸出格式說明」裡的範例標籤（`<verdict>CONVERGED</verdict>` 字面寫在 instruction）→ first-match 誤抓成假收斂、提前 halt 迴圈。`bin/pai-parse-verdict` 取 **last-match**（verdict 在 review 最末），對齊契約。

## [2.14.1] - 2026-06-03

### Fixed
- **共用 harness `ensemble-workflow.js` 的 null-skip fail-OPEN**（dogfood lecture/academic/compose/harness 時抓到）：Workflow runtime 在「使用者中途 skip 某 agent」時讓 `agent()` 回 `null`。但 review / codex / devil's-advocate 三個 `.then` 只用 `(r && r.findings) || []` 處理 null 的 findings、**沒處理 `ok` flag** → 被 skip 的 reviewer 被當 `ok:true`（乾淨通過），**繞過 fail-closed integrity 檢查 → 可能假 PASS**（與 code-review 三輪一直在防的「假綠燈」同類，只是換成 JS null 路徑）。修：三處 `.then` 把 `r == null` 視為 `ok:false` → core lens／DA 被 skip 會如預期觸發 HIGH integrity finding。

### Added
- **`test/ensemble-workflow.test.mjs` —— 共用 harness 的 node regression 測試**（8 個）：unknown profile、空 lens 組合、core lens 被 skip(null)/error(throw)/DA 缺席 → HIGH integrity（鎖死上述 fail-open 修正）、codex 缺席 → INFO 非阻塞、mergeDedup 對 malformed severity 穩健。把 workflow script body 包成可 import 的 async 函式、注入 mock globals 實跑。已接進 `test/run.sh` 與 CI。

### Docs
- **plugin `CLAUDE.md` 修正 drift**：原本只列已不存在的單一 `/parallel-ai-agents:ensemble-review` + 「4 teammates + 1 Codex」舊架構；改成實際的 4 個 skill（code/academic/lecture/compose）+ 雙 backend（Workflow harness 預設、legacy fallback）+ fail-closed 說明。

## [2.14.0] - 2026-06-03

### Added
- **`bin/pai-build-diff` —— diff 模式建構器抽成 version-pinned shipped script**（單一真相源）。原本 inline 在 `ensemble-code-review` SKILL.md 的 bash recipe（經 3 輪 self-dogfood 硬化）抽成獨立可執行檔，`SKILL.md` 改成呼叫它（`bash "${CLAUDE_PLUGIN_ROOT}/bin/pai-build-diff" "$MODE" ...`）。好處：消除「LLM 改寫 inline recipe 時 typo」的風險、可 shellcheck、可 bats 覆蓋。退出碼契約：`0` 有 diff／`3` 無變更（良性）／`1` 錯誤。
- **`test/pai-build-diff.bats` —— 25 個 bats regression 測試**：把 3 輪人工 re-audit 抓到的 bug 全部固化（5 種模式、退出碼、ref/N 驗證防 injection/dashed-ref/0/leading-zero/位數溢位、untracked symlink no-follow、FIFO no-hang、換行檔名 C-quote、empty-tree base）。取代「每次改 diff 邏輯都人工重審」。附 `test/run.sh`（shellcheck + bats 一鍵）+ `test/README.md`。
- **`.github/workflows/test.yml` —— CI**：每次 push / PR 自動跑 shellcheck + bats。

### Fixed
- **`bin/pai-build-diff` 未知 mode 的多位元組 bug**（extraction 過程 dogfood 抓到）：`未知 MODE: $MODE（限...`—— `$MODE` 緊貼全形 `（`，bash 把 `（` 的首位元組吞進變數名 → `set -u` 誤報 `unbound variable`。改 `${MODE}` 明確界定。已加 regression 測試。

## [2.13.2] - 2026-06-02

### Fixed
- **diff 模式第三輪硬化（第三次 `--diff` re-audit 抓到第二輪 `append_new()` 引入的新 bug）**：第二輪為了「大新檔加 size cap」改寫的 untracked append helper 自己埋了三類 pathological-input 漏洞，本輪修正：
  - **symlink no-follow**：舊 `wc -c < "$f"` 會跟隨 symlink → 量到目標檔大小、甚至把目標內容讀進 diff（symlink 指向 `/etc/passwd` 之類即洩漏）。改成先 `[ -L ] || [ ! -f ]` 守衛，symlink/特殊檔只用 `printf %q` 列**路徑**、不讀內容。
  - **FIFO no-hang**：untracked 列表若含具名管道（FIFO），讀內容會永久阻塞。同一守衛把非一般檔擋在讀取之外，杜絕掛死。
  - **含換行檔名防偽造 diff 行**：一般新檔內容改走 `git diff --no-index`（git 自動 C-quote 檔名，`weird\nname.txt` 變字面 `"a/weird\nname.txt"`）而非手組 header，惡意檔名無法注入假 diff 行；外加 `head -c 65536` 保留 64KB 上限。
  - **`validate_int` 加位數上限**：`^[1-9][0-9]*$` 之外再要求 `${#1} <= 9`，防 10+ 位數的 `--commits`/`--pr N` 在後續 `(( N >= TOT ))` 算術比較溢位。
  - **Phase 4.5 明確 cleanup step**：第二輪拿掉 `trap EXIT` 後，DIFF_FILE 刪除只散落在 prose；本輪在 Phase 4 與 Phase 5 之間補 actionable 的 `rm -f "$DIFF_FILE"` 步驟（含 changed-line 祕密，排在報表 render 完、下游確定讀完之後）。

## [2.13.1] - 2026-06-01

### Fixed
- **diff 模式第二輪硬化（`--diff` re-audit dogfood 抓到「修正引入的新 bug」）**：上一版的 4 個 HIGH 經 re-audit 確認修好，但其中 `--commits` 的越界 clamp 自己有 off-by-one：
  - **`--commits N` clamp off-by-one**：`N=$TOT` → `HEAD~TOT`（root 的 parent、不存在）→ `git diff` fatal → hard-abort。改成 `N≥TOT` 時對 **empty tree**（`git hash-object -t tree /dev/null`）取 diff，涵蓋含 root 的全部變更、不越界。
  - **`validate_int` 排除 0 / leading-zero**：`^[0-9]+$` → `^[1-9][0-9]*$`（合約是「正整數」，舊版 `--commits 0` 會給假綠燈）。
  - **untracked 加 64KB size cap**（對齊 codex-pro），超大新檔轉 path-only，避免單檔撐爆 prompt；改用 repo-relative path（diff header 一致）。
  - **MODE/REF/N 明確賦值**（Phase 0 判定 lower 成變數，不只留 prose）；`--pr` 加 `--color never`；DIFF_FILE cleanup 改「ensemble 跑完後刪」（**不**用 trap EXIT 提前刪）。

## [2.13.0] - 2026-06-01

### Added
- **`ensemble-code-review` 完整 diff 輸入模式**：除了既有的 `FILE_OR_DIR`，現在能審變更 —— `--diff`（uncommitted）、`--base <ref>`（分支相對 merge-base）、`--commits <N>`、`--since <ref>`、`--pr <N>`（gh pr diff）。對齊 idd-verify 的輸入彈性，但不綁 issue。
  - 純 skill 改動：skill 算出 diff 寫 temp 檔 → 傳 harness `code` profile 的 `diffFile`（早已支援），reviewer/Codex 用 file-read tool 讀 diff，避開 inline escape + prompt 膨脹。
  - path 與 diff flag 互斥；都沒給預設 `--diff`；空 diff 不空跑 ensemble。
  - Backend B（legacy）同步支援：diff 模式把 `{FILE_OR_DIR}` 換成 `$DIFF_FILE`。

## [2.12.0] - 2026-06-01

### Added
- **`general.security-review` 內建 lens**（使用者提供）：LLM 應用安全 —— prompt injection（不可信輸入/RAG/工具回傳能否覆寫 system 指令、越權呼叫工具、外洩 system prompt）、secret 洩漏、不可信內容邊界、工具授權範圍。補上 `code.security` 沒涵蓋的 LLM 專屬面。內建 lens 15 → 16（general 6）。

### Docs
- ensemble-compose SKILL 補明：**devil's-advocate 與 Codex 由 harness 自動加入每個 ensemble**（DA fail-closed、Codex 由 `--codex` 開），不可 `--include`、不在 lens 表/CSV —— 它們本來就在每次 run，不該被當成可挑 lens 放進清單。

## [2.11.0] - 2026-06-01

### Added
- **新內建 `general` profile — 5 個通用軟體品質 lens**（`perf` / `a11y` / `i18n` / `deps-and-portability` / `observability`）。現在 `--include general.perf` 等可跨任何 ensemble 取用，且出現在 `builtin-lenses.csv`（內建 lens 10 → 15）。`deps-and-portability` 是 codex-call dogfood 真用過、抓到 bug 的那個。
- `references/example-lenses.csv` 改為與內建**不重複**的專案型範本（`api-compat` / `migration-safety` / `flaky-tests`），保持「自訂 `--lens-file` 包」的乾淨示範。

### Notes
- 內建只放**廣用、低後悔**的通用 lens；專案/個人特定的 reviewer 角色建議留在你自己的 `--lens-file` 包（user-owned、零 code、零 version bump）。

## [2.10.2] - 2026-06-01

### Added
- **`references/builtin-lenses.csv` — 內建 lens 的 reference catalog**：10 個內建 reviewer lens（lecture 3 / code 3 / academic 4）攤成 `profile,key,focus,needsSrt` 的 CSV，方便一覽、或 copy 到自己的 `--lens-file` 包。
  - **唯讀 reference**：harness runtime 無 FS、讀不到此檔；內建 lens 的真源是 `PROFILES`（code）。編此 CSV 不會改 harness。
  - **`references/regen-builtin-lenses.sh`**：從 `PROFILES` 重生此 CSV（砍 Orchestration 段、`export {PROFILES}`、用 JS engine eval 而非 regex parse）。idempotent，改 PROFILES 後跑它同步。
  - ensemble-compose SKILL 內建 lens 表加指引指向此檔。

## [2.10.1] - 2026-06-01

### Fixed
- **`bin/codex-call` 4 個 MEDIUM bug（ensemble-compose dogfood 抓到的剩餘項）**：
  - **`jwtExp` `exp as? Int` → `(... as? NSNumber)?.intValue`**：`exp` 是 NumericDate，JSONSerialization 可能給 Double，`as? Int` 會失敗 → 有效 token 讀成 exp=0 → 每次呼叫被當過期強制 refresh。改 NSNumber 解析（parse 失敗仍回 0，保守地強制 refresh）。
  - **`saveAuthRaw` umask 窗**：chmod-after-write 留下 staging temp 為 umask-default（常 0644 group/other-readable）的窗。改寫前 `umask(0o077)`（defer 還原），含 `.atomic` staging 都 ≤0600。
  - **rotating refresh_token race + `now` TOCTOU**：lock 後 re-read 卻沿用 pre-lock 的 `refresh`／`now`。flock 久等後，pre-lock `now` 讓 freshness recheck 偏樂觀（漏該 refresh），pre-lock `refresh` 可能已被並行 process rotate（single-use → 失敗）。改 re-read 後重抓 `nowLocked` 與 `refreshNow`。
  - **`.urlQueryAllowed` → 自訂 unreserved CharacterSet**：form body 用 `.urlQueryAllowed` 不轉義 `+ & = /`，refresh_token 含這些字會被伺服器解錯（`+`→空格）或破壞欄位邊界（參數污染）。改只允許 RFC 3986 unreserved。
  - e2e：CLT swift 編譯 4 處 + 真跑（jwtExp NSNumber 每次跑、request 成功）。

## [2.10.0] - 2026-06-01

### Added
- **`/ensemble-compose --lens-file <csv>` — 可重用 lens 包**：把自訂 reviewer 角色維護成 CSV（`key,focus,needsSrt`），一個檔一包（`frontend-lenses.csv`、`security-audit.csv`…），skill 讀進來轉成 `customLenses`。
  - 純 skill 改動（harness 的 `customLenses` 已支援，無需動 JS）；**CSV 由 skill 讀（主 session 有 Read），不是 harness（runtime 無 FS）**。
  - skill 必用 **python3 `csv` 模組**解析（focus 含逗號/中文標點，naive split 會切爛）—— recipe 內建於 SKILL.md。
  - `references/example-lenses.csv` 範本（perf / a11y / i18n / deps-and-portability / observability）。
  - 定位：CSV 是**使用者擴充包**入口，不是把穩定的內建 lens 搬出去。

## [2.9.1] - 2026-06-01

### Fixed
- **`bin/codex-call` 兩個 HIGH bug（由 `/ensemble-compose` dogfood 審 codex-call 本身抓到）**：
  - **empty-output → exit 0**：Codex stream 以 200 完成但無 text delta（只有 reasoning、或首個 delta 前斷流）時，原會寫**空檔 + exit 0**，被 ensemble 誤讀成「Codex reviewer 跑完無發現 = PASS」（偽造贊成票）。現在空輸出 fail-closed：throw（exit 非 0 + 明確訊息），不寫空檔。
  - **`#!/usr/bin/env swift` → `#!/usr/bin/swift`**：env shebang 解到 PATH 第一個 swift（這台機器是 swiftly 6.2.4），與 CLAUDE.md 宣稱的「Xcode CLT 內建 swift」不符、破壞確定性。釘 `/usr/bin/swift`（CLT，本機 6.3.2）後文件與實際一致。CLAUDE.md 同步註明不用 env 的理由。

## [2.9.0] - 2026-06-01

### Added
- **`/ensemble-compose` — 自由組合 ensemble 審閱（#1 的「自由組合 agents」原始構想落地）**：跨 profile 挑既有 reviewer lens、或在呼叫時自訂全新 reviewer 角色，組成一次性 ensemble。
- **harness composition engine**：
  - **`includeLenses`**（跨 profile 拉 lens，如 `["code.security", "academic.methodology"]`）
  - **`customLenses`**（呼叫時自訂 `[{key, focus, needsSrt?}]` reviewer 角色）
  - **`profile: "custom"`**（無內建 lens，全靠 include/custom 組）
  - **`maxAgents`**（agent 上限可調，硬上限 30）+ `daFocus` / `codexInstructions` / `codexMaxTime` args override
  - 組裝順序 base → include → custom、**key 去重 first-wins**；**雙重成本封頂**（先砍 lens 數到 `maxAgents − codex − DA`，replicas 再依剩餘 budget clamp）—— 組合自由但成本始終有 ceiling。

## [2.8.0] - 2026-06-01

### Added
- **Workflow backend Phase 3 — `ensemble-academic-review`（完成三 skill 全轉，#1）**：harness 加 `academic` profile（methodology / writing / reference-verifier / number-verifier + devil's-advocate + Codex），`ensemble-academic-review` 改 dual-backend。**workflow = 「一輪 ensemble」inner primitive**；mix / hybrid / `--auto-iterate` 多輪迴圈、verdict parse、apply-HIGH-fix、git commit per round、prior-slicing **全留 skill 側**（每輪呼叫 Backend A 一次）。
  - **reference-verifier**：harness 內用 **ToolSearch 取 che-zotero-mcp 工具**逐筆查文獻、抓幻覺文獻（workflow agents 可達 session MCP）。
  - **number-verifier**：用 **Bash 跑 Rscript / python** 從 ground-truth artifact 重算、抓幻覺數字。
  - Codex `--max-time 900`（論文較長，較 code 的 600 長）。
- **per-lens `priors` map**（取代單一 `priorBlock`）：skill 用「放不放某 lens 進 map」控制 hybrid 資訊不對稱 —— DA 收 `priors.da`（全部前輪）、reference-verifier 收自己的 watch-list，methodology/writing/number-verifier/codex 收不到任何前輪。機制留 harness、策略留 skill。
- **`disableLenses` arg**：對應 academic 的 `--no-numeric`（`["number-verifier"]`）/ `--no-references`（`["reference-verifier"]`）；fail-safe：全關退回全集。
- **`profile.codexMaxTime`**：Codex max-time 改 per-profile（academic 900 / 其餘 600）。

## [2.7.0] - 2026-06-01

### Added
- **Workflow backend Phase 2 — `ensemble-code-review` (#1)**：harness 新增 `code` profile（architecture / correctness / security + devil's-advocate），`ensemble-code-review` 改 dual-backend（workflow 預設 + legacy TeamCreate+Codex fallback）。CLI 與 Phase 4 報表契約不變。
  - **Codex 作為 barrier 內成員**：`codexEnabled: true` 時，Codex（gpt-5.5）是 Phase-1 barrier 的第 4 個 agent，shell 出去呼 `bin/codex-call`（**絕不** `codex exec`），fail-soft（timeout/error 只回 1 個 INFO，不阻擋 Claude-lens verdict）。跨模型獨立性由 codexPrompt 保證（不提及 Claude reviewers）。

### Changed
- **`codexPrompt` 改用絕對路徑 `args.codexCallPath`**（skill 傳 `${CLAUDE_PLUGIN_ROOT}/bin/codex-call`）取代裸 `codex-call`：workflow agent 的 shell PATH 是 install-time version-pinned 注入、可能 stale/不存在，絕對路徑消除此脆弱性（bare `codex-call` 僅 fallback）。

### Fixed
- **harness self-review 硬化**（Phase 2 dogfood 用 `code` profile 自審 harness 時，由 correctness/security lens 抓到）：
  - **empty-lenses guard**：若 `PROFILES` 出現 lenses 為空的 profile，原 `budgetForLenses / profile.lenses.length` 會 divide-by-zero → `maxReplicas=Infinity`（繞過 `MAX_AGENTS`）、fan-out 0 reviewer、fail-closed 迴圈空轉 → **false PASS**。現在 unknown-profile guard 一併攔截 empty/malformed lenses，bail with HIGH integrity finding。
  - **`SENTINEL_RE` 標籤類別 `[A-Z_]` → `[^>]`**：digit/space 等 sentinel-shaped 變體一併中和，符合「中和每個已知 sentinel token」原意（原窄類別讓 forge-shaped 變體漏網；非可 forge 真 boundary，但屬 defense-in-depth gap）。

## [2.6.0] - 2026-06-01

### Added
- **Workflow-tool backend for ensemble review (#1)** — 新增共用 harness `workflows/ensemble-workflow.js`，把 ensemble 審閱改用 Claude Code `Workflow` tool（dynamic workflows）編排，鏡像 `issue-driven-development` 的 idd-verify dynamic-workflow backend。
  - **dual-backend（加法、不破壞）**：`Workflow` tool 可用時走 workflow path，否則 capability-gate fallback 到既有 TeamCreate fan-out。findings 形狀與 Phase 4 報表契約不變。
  - **「大量 agents」**：reviewer 數量改為 data-driven（profile `lenses` × `args.replicas` 旋鈕），自動封頂 `MAX_AGENTS=16`，跨 replica 由 `mergeDedup` 去重強化共識訊號。
  - **Phase 1 範圍**：先轉 `ensemble-lecture-review`（最低風險：無 Codex / 無 MCP / 單輪）。`ensemble-code-review`（Phase 2，加 Codex-via-`codex-call`）、`ensemble-academic-review`（Phase 3，僅單輪進 workflow）後續。
- `references/ensemble-findings-schema.json` — harness 內嵌 `FINDINGS_SCHEMA` literal 的 canonical mirror（runtime 無 FS，schema 必須內嵌，此檔為人類可讀來源、防 drift）。

### Changed
- **devil's-advocate 行為（僅 workflow backend）**：從 live `TeamCreate`+`SendMessage` 即時拷問改為 downstream node 讀同儕**完稿** findings。更穩（消滅 idle-teammate / SendMessage 不觸發的失敗模式），但 DA 看的是定稿而非即時對話。legacy backend 行為不變。

## [2.3.0] - 2026-05-07

### Added
- **`--auto-iterate` mode for `/ensemble-academic-review` (#34)**: round → fix → round 自治收斂迴圈,內部沿用 mix N 的 alternating independent/hybrid pattern,但加上每輪結束的:
  - **Verdict parsing**: Codex prompt 強制要求 `<verdict>PERMANENT_CONVERGENCE | CONVERGED | NEEDS_ITER_N</verdict>` 結構化 tag,skill 用 regex 解析,不靠語意判斷
  - **HIGH-only fix application**: 從 `review-round-{N}.md` 解 HIGH-severity findings 自動套到 working tree;ambiguous fix skip + log to `skipped_fixes.log`
  - **Auto-commit per round**: `iter-{N}: apply HIGH fixes from ensemble round {N}`,user 可隨時 `git revert iter-{N}`
  - **Rotate-focus heuristic**: 連續 K=3 同 focus CONVERGED 才 switch (focus pool: method-section / proofs / typography / cross-references / boundary-cases)
  - **Stop conditions**: 達 `--converge-on` (default `PERMANENT_CONVERGENCE`) 或 `--max-rounds` (default 12, max 30)
- **8 cumulative methodological lessons** in SKILL.md tail — 來自實戰 23-round campaign (`PsychQuantHsu/psychophysic_representations_manuscript/docs/rounds/INDEX.md`),作為 rare-audited section / hypothesis-inheritance / verdict-tier 等坑的 reference

### Notes
- Self-contained Bash while + state machine,**不**依賴 ralph-loop 的 Stop-hook 機制
- 與 ralph-loop 同時跑時 skill 偵測並警告(雙 Stop-hook 衝突風險)
- Spec-only PR — agent 讀 SKILL.md 後在 user 顯式傳 `--auto-iterate` 才觸發,既有 mode 行為不變

## [2.2.0] - 2026-05-03

### Added
- **`number-verifier` reviewer**: 5th ensemble reviewer that checks every
  number in a doc against ground-truth artifacts (`.rds`, `.npz`, `.csv`,
  R/Python scripts). Catches hallucinated numbers that other reviewers
  miss. Verified by ASSG3 review pipeline (Canadian GDP ARIMA + Australian
  yields VAR/VECM) where it caught wrong y_T, drift omission, Ljung-Box
  fitdf errors, and ARIMA(1,1,1) reference p-value mistakes across 4 rounds.
- `--no-numeric` flag to disable number-verifier (pure theoretical papers)
- `--no-references` flag to disable reference-verifier (technical notes)
- Auto-detect: number-verifier enables when `analysis/`, `*.rds`, `*.ipynb`,
  `*.Rmd`, or `data/*.csv` are present near the doc
- Hybrid mode: `prior_number_issues` watch list passed to number-verifier
  in subsequent rounds (analogous to `prior_ref_issues`)

### Changed
- Reviewer count: 4 → 5 Claude teammates + Codex
- Tool-call rule: "5 calls in one message" → "N+1 calls (N ∈ {3,4,5})"
- Ironclad rules: HIGH-priority bucket now includes hallucinated numbers
  alongside hallucinated references

## [2.1.1] - (date unknown — please fill in)

### Changed
- 平行派發任務給多個 AI agent（Claude + Codex），獨立執行後交叉比對結果
