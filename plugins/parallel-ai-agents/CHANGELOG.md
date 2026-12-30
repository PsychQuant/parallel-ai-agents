# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

> ⚠ This file was bootstrapped by `changelog-tools:changelog-init` from the
> `plugin.json` description field. Section categorization is best-effort —
> review and refine `Added` / `Changed` / `Fixed` etc. as needed.

## [Unreleased]

> **升級後第一輪從頭做**：這一版改了每一種席次的 prompt（#108、#113、#137、#76），所有席次鍵都跟著變。2.26.0 以前中斷的 run 留下的部分結果接不回來（檔案改名為 `.prev-N`），journal 快取也對不上。

### Added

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

### Fixed

- **`ensemble-minutes-review` 的 `--replicas` 與 `--model` 會生效（#20）**。兩個旗標一直寫在參數提示裡，內文卻沒有解析，給了也照跑 1 份、`sonnet`。現在 `--replicas` 預設 1；`--model` 沒給時用 `PAI_AGENT_MODEL`，也沒設時仍是 `sonnet`，值不在 `sonnet|opus|haiku|fable` 就停下來。
- **同一個檔、同一個標題的兩處問題，合併後不再只剩一處（#27）**。engine 以「檔案＋標題」（沒有檔案時以「lens＋標題」）合併 finding，只留嚴重度最高的一筆。審閱者在 `a.py` 第 10 行與第 90 行各報一筆「缺少輸入驗證」時，報告只有第 10 行，看不出還有另一處。現在留下的那筆在 `body` 結尾列出另一處的行號、lens、嚴重度與內容（`Also reported at line 90 (codex, HIGH):`）；兩筆都沒有行號而內容不同時也一樣，例如兩則標題相同、原因不同的 Codex 失敗回報。同一行，或沒有行號而內容相同，視為同一處，結果與之前逐字相同。finding 的筆數、欄位、順序與 verdict 不變。
- **自訂 lens 的 key 叫 `codex` 時，不再和 Codex 席次互相頂替（#29）**。engine 以前用 lens 名稱認 Codex 席次：這個 lens 失敗而 Codex 成功時，verdict 仍是 `PASS`、沒有 HIGH；反過來 Codex 失敗時報告沒有那則 INFO；devil's-advocate 也看不到這個 lens 的結果，沒開 Codex 時也一樣。現在用席次分辨，不看名稱。
- **沒跑完的 lens 在 devil's-advocate 的摘要裡不再寫成 `(passed)`**。以前同一行同時寫「ERRORED — did not run」與「(passed)」，會讓它去反駁一個沒有人做過的「通過」。現在寫 `no result`。
- **塞滿 `<<<PAI_ENSEMBLE_` 的 context 不再讓 engine 卡住（#117、#73）**。換掉偽造標記的比對沒有長度上限，沒有收尾的標記開頭重複很多次時，花的時間與長度的平方成正比：256 KB（數則 issue 留言就到）約 7 秒，卡在派發任何 agent 之前。標記名稱現在最多 64 字元（engine 自己的最長 13 個，`CONTEXT_FILE_`）。`bin/pai-bound-external` 載入同一段程式碼，一起生效。
- **`args` 讀不懂時，錯誤說的是 `args`（#20）**。`args` 是壞掉的 JSON 字串時，以前報告寫 `unknown ensemble profile "undefined"`，叫人去改 profile；字串解出來是 `null` 時整個 run 丟 `TypeError`。現在兩者與「解出來不是物件」都回同一則 HIGH `unknown ensemble profile (args could not be read)`，body 說明是 `args` 的問題；照舊不派發任何 agent。
- **`codex-call --image`：路徑是符號連結時，20 MB 上限量的是圖，不是連結（#87）**。以前量到的是連結本身的大小（幾十個 byte），連結指到再大的檔都會整份讀進來送出，與契約 §1 的「原檔超過 20 MB 拒收」不符。現在最多讀 20 MB 加一個 byte，讀到的超過上限就拒收；訊息從 `<大小> bytes exceeds the 20 MB limit` 改成 `larger than the 20 MB limit`。
- **`maxAgents` 裝不下的 lens 不再無聲消失（#29）**。`maxAgents` 給得小（下限 4），或自訂 lens 太多時，engine 從 lens 清單的尾端砍起，內建的 lens 也可能被砍；以前只寫進執行紀錄，報告是 `PASS`，`stats.lensProvenance` 還寫著 `added`。現在每個被砍的 lens 在 `stats.lensProvenance` 多一筆 `action: "dropped"`（同一個 key 以最後一筆為準），結果多一則 INFO `lenses dropped by the agent ceiling`，點名是哪幾個。verdict 不受影響：上限是呼叫端自己給的。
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
- **README 與 plugin 的 CLAUDE.md 列出全部六個 skill（#85）**。plugin 的 CLAUDE.md 漏了 `ensemble-minutes-review`，repo 根目錄的 README 只列 code、academic、lecture 三個，漏了 `ensemble-minutes-review`、`ensemble-compose`、`ensemble-eval`。新增 `test/skill-docs.bats`：`skills/` 底下每個目錄在兩個檔都要各有一列，缺了就紅；檢查本身先在拋棄式副本上證明會紅（多一個沒寫進文件的 skill、各少一列、名字是另一個 skill 的前綴、skills 目錄是空的）。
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
- **協定的「journal 快取怎麼對應」改成目前版本的行為（#158）**。原本寫沒有結果的呼叫和改過的呼叫一樣，派發順序在它之後的全部再跑。Claude Code 2.1.358 實測三種情形：run 停掉時還在跑的呼叫，不影響同一批已經做完的；沒有結果的呼叫（被停掉、以錯誤結束、失敗後由測試用的小 workflow 以同一個 prompt 重派而成功，各量一次），只讓它結束之後才發出的呼叫再跑；改過 args 時仍是派發順序在它之後的全部再跑。所以一個 lens 失敗後接回，codex 不會再付一次額度，要改到 lens 的 prompt 才會。較早版本的三次實測保留並標明，「init 排在 barrier 最後」與「codex 排在 lens 之後」的理由改寫成只對改過 args 的接回有用。只改文件，engine 的行為不變。
- **幾處文件跟上已經改過的行為（#29、#49、#73、#124）**。`stats.lensProvenance` 的 `dropped`（放不進 `maxAgents`、沒有跑的 lens）寫進 `references/lens-layers.md` 與 `ensemble-compose`；同名而沒有跑的 lens，警告依它從哪裡來給做得到的做法（`--lens` 與 `--include` 都沒有 CSV 列可以標 `override`）；協定寫出哪些失敗不重派；`ensemble-code-review` 與 `test/README.md` 寫出 engine 現在怎麼判斷一則 finding 是 codex leg 的回報；`ensemble-minutes-review` 寫出怎麼加 Codex 那一席、它拿不到逐字稿（不能替 `fidelity`、`completeness`、`attribution` 背書）、`.docx` 要先轉成文字檔；`references/codex-governance.md` 寫出哪些 skill 才有 `--codex`（只有 compose 與 eval）。
- **`ensemble-academic-review` 的舊流程（Backend B）與預設流程的規則一致**：number-verifier 不看任何前輪結果，範本不再把前輪的可疑數字塞給它；devil's-advocate 也要問 number-verifier（以前的名單漏了它，數字的結論沒有人反駁），等待的席次數改成所有啟用的。
- **自己的 lens 沒有生效時報告會說（#29）**。#29 要求撞名時警告，判定移到 engine 之後警告沒有跟著移：沒標 `override` 的同名 lens 不跑、`override` 打錯 key 時變成多跑一條，報告都不提。`references/lens-layers.md` 現在要報告從 `stats.lensProvenance` 找出這兩種並逐條列出。同一份文件也寫明 `ensemble-minutes-review` 與 `ensemble-eval` 不疊外部 lens，README 補上選裝的 `pai-lenses`。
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

  測試：`test/pai-codex-bundle.bats` 共 98 個 case（`grep -c "^@test" test/pai-codex-bundle.bats`），CI 的 macOS job
  另以系統 bash 3.2（`PAI_TEST_BASH=/bin/bash`）跑一次；`test/ensemble-workflow.test.mjs` 新增 12 個 #45 case。
  `ensemble-code-review` 與 `ensemble-compose` 的 SKILL.md 同步說明目錄模式的 Codex leg。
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
- 使用者匯出 `CDPATH` 時，`test/lint-*.sh`、`test/run.sh` 與 `references/regen-builtin-lenses.sh` 開頭的相對路徑 `cd` 會跑到別的目錄：`lint-bats.sh` 在那裡找不到任何 bats 檔，照樣回報通過（#37）。現在先拿掉 `CDPATH`。`regen-builtin-lenses.sh` 另外改成以環境變數把路徑交給 node，repo 路徑含單引號時不再語法錯誤（#29）。新測試檔 `test/repo-scripts.bats`。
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
