# `bin/codex-call` — EXTERNAL-CONSUMER CONTRACT（v1，#35 / #37）

`bin/codex-call` 是實際發 HTTPS 的程式：預設對 `chatgpt.com/backend-api`，持有 OAuth 憑證與呼叫 payload；
`--auth api-key`（#112）時改對 `api.openai.com/v1/responses`，憑證是環境變數裡的 API key。
它被 `codex-pro` 以 byte-for-byte 快照 vendored（SHA-256 釘死，見該 repo 的 `codex-call-provenance.json`），
也被本 repo 的 ensemble engine 與 `issue-driven-dev` 的 verify codex leg 直接呼叫。

**在 #35 之前它沒有任何介面穩定性承諾**——codex-pro 的契約明文排除它、pai #20 凍結的是 engine。
ensemble engine 只在 `codexMode` 是 `"prompt"`（預設）時呼叫它；`"repo"` 走 `bin/pai-codex-repo`，契約是
`references/codex-repo-mode.md`（#125），與本檔無關。

本檔補上這一層。比照 pai #20 對 engine 的做法：**breaking change 需 major bump + CHANGELOG migration note。**

## 1. 同步模式

```
codex-call --output|-o FILE --model M --effort E [--service-tier T] [--max-time S]
           [--auth chatgpt|api-key] [--instructions TEXT] [--image FILE]... [--json-schema FILE]
           [--prompt-file FILE | PROMPT | -- PROMPT]
```

- 阻塞直到回應完成或 `--max-time` 到期（等更新 token 的鎖與更新 token 的時間另計，見 §9）。stdout 無輸出；stderr 有 `[codex-call] …` 診斷。
- exit `0` 且 `FILE` 非空 = 成功。**空輸出視為失敗**（exit 非零，不寫檔）——空檔會被 ensemble 誤讀成「通過」。
- **拒答與未完成的回覆視為失敗，有沒有 `--json-schema` 都一樣（#93）**：exit 非零、不寫檔，也不寫出已收到的部分文字。
  拒答從 `response.refusal.delta`、`response.refusal.done` 或 `response.output_item.done` 裡 `type` 是 `refusal` 的內容
  認出（#94；後兩者只在還沒收到 delta 時採用，同一段不會引用兩次）。拒答的訊息是
  `Codex refused to answer: <拒答原文>`；終止事件是 `response.incomplete`、或 `status` 是 `incomplete`（例如 `max_output_tokens`、`content_filter`）時是 `Codex response ended incomplete (reason: <reason>) — …`，沒有 reason
  就寫 `not given`。#93 之前，一般模式下只有拒答時印成「沒有文字輸出」，拒答之前已有文字、或回覆未完成時，那些文字照樣寫檔、exit `0`。
  拒答也從 `response.content_part.done` 與 `response.completed` 本身的 `output` 認。終止事件是 `response.incomplete` 就算未完成，
  不論它的 `status` 寫什麼。
  **一般模式沒收到完成事件**（或狀態是其他值）時仍照寫、exit `0`，stderr 多一行
  `[codex-call] warning: the reply ended without a completion event (status: <狀態或 none>) — it may be cut short`；`--json-schema` 下則拒收。
- **exit `4` = 失敗，而且主請求的本體（prompt、圖片、schema）一個 byte 都沒送出（#89；只有同步模式）**：
  參數、prompt、圖片或 schema 被拒收，token 檔缺少或讀不了，沒有 token 或 API key，token 更新失敗（含更新用的 lock），
  或主請求在本體送出之前就失敗（離線、DNS、連不上、TLS）。不列舉原因：**同步呼叫在送出之前的失敗一律是 `4`**，
  所以下面各旗標寫的「拒收」在同步模式是 exit `4`，在 `--detach` 是 exit `1`（它有自己的狀態，見 §2）。唯一的例外偏保守：任何一個引數（含 prompt）剛好等於
  背景模式的旗標（例如 `-- --poll`）時，拒收是 `1`。
  「沒送出」指本體：header（含 bearer token）可能已經送出，token 更新的請求也不算在內。
  **其餘非零狀態一律當成可能已送出**。
  判斷有沒有送出**只能看狀態，不能看訊息**：訊息會引用後端的文字，後端可以寫出任何句子，但影響不了這個狀態。
  不確定時（例如 `max-time + 5 s` 的兜底逾時）不用 `4`。背景模式的 worker 失敗不經過這個狀態，仍是 `--poll` 的
  `FAILED`／`TIMEOUT`。
- **沒收到回應時的訊息（#89）**：`no response (<domain> <code>; <已送出> of <總數> bytes sent): <說明>`，例如
  `no response (NSURLErrorDomain -1009; 0 of 1048576 bytes sent): …`；`-1001` 是逾時。以前一律是 `HTTP 0: (no body)`。
  200 之後中斷是 `stream interrupted (<domain> <code>): <說明>`；token 更新失敗以 `token refresh failed: ` 開頭；
  有收到回應的失敗維持 `HTTP <status>…`。這些文字給人看，不是判斷依據（見上一條）。
- **失敗時** exit 非零，stderr 最後是以 `error: ` 開頭的訊息（後端的文字可能讓它不只一行；第二行起以 `| ` 開頭）。
- 不給 `--instructions` 時不是沒有 system 指示：會送一句預設的（`You are a careful, rigorous reviewer. …`）。
- **誰走這條路**：codex-pro 的 visual-xval（圖片不支援背景模式）；它的 review、rescue、adversarial-review 已改用 `--detach` 加輪詢（§2）。
  **保證的範圍**見 §8：旗標、stdout 是空的、exit `0` 代表 `FILE` 已寫好而且非空。這裡以前寫「逐 byte 不變」，和下面各條已經改過的行為（#80、#28、#112 等）
  矛盾，所以拿掉；每一版改了什麼看 `CHANGELOG.md`。
- **`--model M`、`--effort E`（#49 起必填，沒有內建預設；同步模式與 `--detach` 皆然）**：少給任一個 → 拒收，在讀 prompt、
  讀 auth、建立任何 run 之前，訊息點名缺的旗標。空字串或只有空白視為沒給（`--model "$沒設的變數"` 就是這樣）。值本身不檢查，
  原樣送出，由後端判定。同步模式照舊先檢查 `--output`。`--poll`／`--abort`／`--force-reap` 不送請求，不需要這兩個旗標。
  以前沒給時用寫死的值，見 §8 的遷移說明。
- **`--image FILE`（v2.24.0+，#87；可重複，只限同步模式）**：每張圖以
  `{"type":"input_image","image_url":"data:<mime>;base64,…"}` 依命令列順序接在 user message 的
  `input_text` 之後。送出前逐張驗證，任何一張不合格整通呼叫拒收、**在讀 auth 之前**、不發任何請求：
  檔案不存在／不可讀／是目錄；原檔超過 20 MB（20,971,520 bytes）；檔頭不是 PNG／JPEG／WebP／GIF
  （看檔頭不看副檔名）；檔頭對但解不開。長邊超過 2048 px 時在記憶體內縮到長邊 2048（JPEG 維持 JPEG，
  其餘輸出 PNG），stderr 記一行 `downscaled WxH → wxh`。與 `--detach`／`--poll`／`--abort`／`--force-reap`
  並用 → exit `1`：worker 從 `meta.json`＋`prompt.txt` 重建請求，那裡不帶圖，接受它就等於默默送出沒有圖的請求。
- **`--json-schema FILE`（v2.25.0+，#92；不可重複，同步模式與 `--detach` 皆可）**：把回覆格式鎖在 API 層。
  請求的 `text` 變成 `{"verbosity":"medium","format":{"type":"json_schema","name":"codex_call_output",
  "schema":<檔案原文>,"strict":true}}`。**schema 以原文嵌入**：驗證過的檔案文字（去掉開頭 BOM 與前後空白）
  直接放進請求，property 順序與數值寫法都不變——strict 輸出依 schema 順序生成欄位，順序屬於 caller 的要求。
  `name` 固定、`strict` 固定開啟，沒有關閉的旗標（非 strict 只是提示，等於沒鎖）。送出前驗證，任一項不符
  就拒收、**在讀 auth 之前**、`--detach` 下也不建立 run：檔案不存在／不可讀／是目錄；超過 1 MiB（1,048,576 bytes，#94；
  最多讀到上限多一個 byte，symlink 看目標的內容）；不是合法 JSON（含空檔與尾逗號——
  Foundation 的 `JSONSerialization` 接受尾逗號，原文又是原樣送出，所以另外掃描字串外的尾逗號；UTF-16、UTF-32 的檔也不收，它會以夾滿 NUL 的文字送出）；頂層不是 object（陣列或純量）；旗標給了兩次。
  **這個檔整份送到後端，本工具不檢查它像不像 schema**（#94）：不要指到含機密的 JSON 檔。
  檢查順序（#94）：先報缺 `--output`，再報 prompt 的問題，然後才讀 schema。schema 是否符合 strict 模式的規則由後端判定，錯誤經既有的
  HTTP 錯誤路徑轉出（上限見下面「後端文字怎麼印」；實測 `code: invalid_json_schema`，訊息指出違反哪一條）。
  回覆端**只接受狀態為 `completed` 的回覆**：拒答、狀態 `incomplete`、沒收到完成事件
  或其他狀態、輸出不是合法 JSON（含尾逗號）、或不是 JSON object → exit 非零、**不寫檔**。`response.completed` 的
  `status` 欄位缺少或不是字串時，依事件類型視為 completed（`response.incomplete` 同理視為 incomplete）。
  重複的 key（例如兩個同名 property）在 JSON 語法上合法，本地不擋；以哪一個為準由後端決定。訊息引用的拒答原文、reason 與輸出
  片段照下面「後端文字怎麼印」處理。
  「不寫檔」指本次不寫；`--output` 若已有舊檔，本工具不去刪它，與其他失敗路徑一致。
  **分幀（#28，2.25.1 起）**：收到的位元組先累積，以位元組 `\n\n` 切事件，只解碼完整的事件。chunk 切在多位元組字
  中間不再丟資料；最後一個沒有結尾空行的事件，在正常結束（200、沒有傳輸錯誤、尚未記錄錯誤）時也會處理。
  解碼是 lossy 的，壞位元組換成 U+FFFD，**呼叫端不會收到任何提示**。替換數量只有兩類，不得依相似性類推：
  (1) 一個**合法字元**被截斷的前綴——起始位元組加上該字元合法的後續位元組，但不完整（例如 `E4 B8`、`F0 9F 98`）——
  整段換成**一個** U+FFFD；(2) 其餘每個不合法的位元組各換成一個（例如 `80 80 80` 是三個、`FF FE` 是兩個）。
  起始位元組看似合法、但後面接的不是任何合法字元的前綴時（overlong、surrogate、超過 U+10FFFF，例如 `E0 80 80`、
  `ED A0 80`、`F4 90 80 80`），屬於 (2)：`E0 80 80` 是三個。含有替換字元的回覆在
  `--json-schema` 下仍可能通過驗證。這是刻意的取捨：以前同一情況是整個 chunk 被丟掉。仍未處理：同一個
  callback 內的 early bail、CRLF 分隔、多個終端事件時誰勝出（#100）。與 `--poll`／`--abort`／`--force-reap`
  並用 → exit `1`。
  **不帶此旗標時**，請求的 `text` 仍是 `{"verbosity":"medium"}`；回覆端只有上面「拒答與未完成的回覆」與空輸出兩條規則。
- **不帶 `--image` 時請求結構不變**：仍是一則 user message、裡面恰好一個 `input_text`。「不變」指 JSON
  結構，不是位元組——request body 是 Swift `Dictionary` 經 `JSONSerialization` 序列化，key 順序本來就
  每次執行不同（實測同一份 body 連跑五次得到五種順序），所以位元組在 #87 之前就不是固定的。
- **參數解析（v2.24.0+，#80）**：不認得的旗標（任何以 `-` 開頭、不在旗標表裡的字串）→ 拒收，
  `unknown option: <flag>`，在讀 prompt、讀 auth、建立任何 run 之前。以 `-` 開頭的 PROMPT 放在 `--` 之後。
  旗標的值一律是下一個引數，不支援 `--x=<值>`；這樣寫時訊息只印 `=` 之前的部分（#112）。
  PROMPT 引數與 `--prompt-file` 同時給 → 拒收（以前 `--prompt-file` 默默勝出）。修之前不認得的旗標
  會變成 PROMPT：搭配 stdin 時旗標字串**取代**整份 stdin prompt、rc=0，模型沒看到 caller 送的內容。
- **`--auth chatgpt|api-key`（#112；不可重複，同步模式與 `--detach` 皆可）**：選擇這通呼叫由哪一組憑證付費。
  - `chatgpt`（預設）：ChatGPT 登入。**不帶旗標或帶 `--auth chatgpt` 時，請求的 URL、header 與 body 與 #112 之前相同。**
    本機端的登入流程（#35；承諾範圍見 §8，不承諾的見 §9）：
    - **讀什麼**：`~/.codex/auth.json`，也就是 Codex CLI 登入時寫的那一份。用到 `tokens.access_token`、
      `tokens.refresh_token`（缺一個就失敗）與 `tokens.account_id`（送成 `chatgpt-account-id`）。`~` 取自系統的帳號
      資料，**不看 `$HOME`**，也不讀 `CODEX_HOME`。本工具不做登入，沒有這個檔時先跑 `codex login`。
    - **什麼時候讀**：參數、prompt、圖片與 schema 都驗證過之後、送出請求之前。背景模式由 worker 讀，所以登入有問題時
      `--detach` 照樣印出 run id，由 `--poll` 回報，多半是 `FAILED <reason>`。例外是 `TIMEOUT`：更新 token 的請求逾時
      （或 token 端點回 HTTP 408），或等鎖等到超過 §5 的 poll 端期限。`TIMEOUT` 在 stdout 上不帶原因，所以看到它不能
      直接當成模型跑太久；前一種的原因在 stderr 的 `worker.log` 尾段。
    - **什麼時候更新 token**：送出請求前，access token 的 `exp` 剩 5 分鐘以內（含已過期、解不出 `exp`）時，先用
      refresh token 向 `https://auth.openai.com/oauth/token` 換新的；任何 2xx 都算成功（與官方 client 相同）。換到的 `access_token`、回應有給的
      `refresh_token` 與 `id_token`，以及 `last_refresh` 寫回 `auth.json`，其他欄位保留；先寫 `auth.json.tmp` 再
      `rename`，權限 0600。不需要更新時不寫這個檔。
    - **鎖檔**：更新期間以 `flock` 獨占 `~/.codex/.token-refresh.lock`（沒有就建立，用完不刪）。拿到鎖之後重讀
      `auth.json`，別的 codex-call 已經更新過就直接用，所以前一個更新成功時，平行啟動的多個 codex-call 不會重複用掉同一個
      refresh token。前一個若送出了更新、卻沒收到回應或寫不回檔案，下一個會把同一個 refresh token 再送一次。
    - **失敗**：讀不到檔、缺 `access_token` 或 `refresh_token`、更新不成 → 這通呼叫失敗（同步模式 exit `4`，#89），不送出模型請求、不重試；舊的 access token
      還剩幾分鐘時也一樣。請求送出後收到 401 也不會更新 token 再送一次。
      缺 `account_id` 不在本機擋：`chatgpt-account-id` 送空字串，由後端決定。
  - `api-key`：請求送到 `https://api.openai.com/v1/responses`，header 只有 `Authorization: Bearer <key>`、
    `Content-Type`、`Accept`；`OpenAI-Beta`、`originator`、`chatgpt-account-id` 三個不送。body 與 `chatgpt` 只差一欄：
    `reasoning.summary` 不送（本工具在兩條路上都不用摘要，而 API 可能對沒有驗證過的組織拒絕這個欄位）；其餘相同
    （`store: false` 保留；`fast` 照舊送成 `priority`）。不讀 `~/.codex/auth.json`、不更新 token、不取更新 token 的
    lock，所以沒有跑過 `codex login` 的機器也能用。
  - **key 只從環境變數來**：先 `CODEX_API_KEY`，沒有（未設、空字串或只有空白）才 `OPENAI_API_KEY`。沒有任何旗標或檔案
    可以放 key。兩個都沒有 → 拒收，在送出任何請求、建立任何 run 之前，訊息寫出兩個變數名。頭尾的空白與換行先去掉；中間含空白或非 ASCII
    字元 → 拒收，訊息只寫變數名，不寫值。
  - **環境裡有 key 不算選了這條路**：沒有 `--auth api-key` 就一律走 ChatGPT 登入。兩條路之間**沒有自動退路**：
    一條失敗就照實失敗，本工具不重試、不改走另一條。
  - 旗標的值不是 `chatgpt` 或 `api-key` → 拒收，**訊息不重印那個值**（誤把 key 貼在這裡時不會被印出來）。
    旗標給了兩次 → 拒收。與 `--poll`／`--abort`／`--force-reap` 並用 → exit `1`。
    寫成 `--auth=<值>`，或帶了 `--auth` 又多出一個位置引數（把 key 接在 `--auth api-key` 後面）→ 同樣拒收、
    不重印。攔不住的一種：沒有另外給 PROMPT 時，那個多出來的引數就是 PROMPT，本工具認不出它是 key，會照樣送出，
    `--detach` 也會把它寫進 `prompt.txt`。
  - **送出去的憑證不會出現在訊息裡（兩條路都一樣）**：後端寫的文字裡，API key 的原文換成 `[api key removed]`，
    ChatGPT 的 access token 與 refresh token 換成 `[credential removed]`，不論那段文字從哪個出口印出；`error.code`、`error.type`
    兩欄裡的換成 `api-key-removed`、`credential-removed`（這兩欄只留英數與 `_.-`）。只認得與送出值逐字相同的那一段（§9）。`chatgpt-account-id` 是識別碼，不是憑證，
    後端印出來時照樣留著。
  - **不跟隨轉址（主請求與 token 更新都是）**：端點是固定的，跟著走會把 bearer token（307、308 還有整份 prompt）送到
    呼叫端沒有指定的主機，再把那台主機的回答當成回覆寫檔。3xx 照其他非 200 處理：`HTTP 302: …`、不寫檔。
  - **非 200 的訊息（只有 `api-key` 這條路不同）**：開頭是 `HTTP <status> (error.code=<code> error.type=<type>): `，
    後面接回應本體；`<code>`、`<type>` 取自回應的 `error.code`、`error.type`，只留英數與 `_.-`、最長 80 字，
    沒有就是 `none`。呼叫端靠這兩個欄位分辨速率限制、計費停用、tier 不被允許。HTTP 401 的開頭是
    `HTTP 401: the API key was rejected (error.code=… error.type=…) — …`，指出 key 取自哪一個環境變數，不提 ChatGPT 登入的修法。
    `chatgpt` 這條路的訊息是 `HTTP <status>: <本體>`。200 之後才在串流裡出現的錯誤事件，`api-key` 這條路也帶這兩欄：
    `(error.code=<code> error.type=<type>): <訊息>`；兩欄都沒有就只印訊息。
  - **ChatGPT 額度用完（只有 `chatgpt` 這條路）**：`error.type` 或 `error.code` 是 `usage_limit_reached` 時，本體前面多一段
    `usage_limit_reached — ChatGPT quota used up; resets <本機時區的 ISO 8601 時間> (in <h> h <m> min). --auth api-key uses an
    OpenAI API key instead (billed separately; codex-call never switches by itself). Backend: `。串流內的錯誤事件也一樣。重置時間取自
    `error.resets_at`（Unix 秒或 RFC 3339 字串），沒有才用 `error.resets_in_seconds`；都沒有或不像時間就寫
    `the reply gave no reset time`。這段短到背景模式的 status 行放得下整段。本工具不重試，也不自動改走另一條路。
- **後端文字怎麼印（#98、#101）**：後端寫的、會出現在訊息裡的文字——非 200 的回應本體（主請求與 token 更新）、
  串流內 `error`／`response.failed` 事件的訊息、以及拒收回覆時引用的拒答原文、未完成的 reason、終止狀態與輸出片段——
  都經過同一個 `sanitizeBackendText`，依序：
  (1) 剝掉看不見的字元，依 Unicode 屬性判斷：控制字元（換行與 tab 保留）、格式字元（bidi、零寬、U+FEFF 等）、
  其他顯示時會被忽略的字元（變體選擇符、Tags、韓文填充字元）；U+2028、U+2029 換成換行；
  (2) 移除送出去的憑證原文（上面 `--auth` 一節）；
  (3) 後端自己寫的 `…(truncated)`（少了最後的 `)` 也算）換成 `[truncation marker removed]`，所以訊息裡的 `…(truncated)` 一定是本工具截的；
  (4) 去掉結尾的換行，第二行起每行開頭加上 `| `：後端的文字不能自己開一行，冒充本工具的行（`[codex-call] usage …`、`DONE <path>`）；
  (5) 截到上限，先到者為準：非 200 本體與 error 事件是 2,000 bytes、20 行，引用片段更短；截過的結尾是 `…(truncated)`。
  回應本體含不合法的 UTF-8 時，壞位元組換成 U+FFFD；空的本體印 `(no body)`。
  背景模式的 status 行與 `worker.log` 尾段轉述這些訊息時，再剝一次、再截一次（status 行 300 bytes、3 行）。
  寫進 `--output` 的回覆不經過這裡，原樣寫出。例外是 `error.code`、`error.type` 與 service tier 行的 `served`：它們不是引文，
  只印白名單字元。
- **用量行（#112；兩條路都印）**：回覆結束後、檢查輸出之前，stderr 多一行
  `[codex-call] usage input=<n> cached_input=<n> output=<n> reasoning=<n>[ cache_write=<n>]`，數字取自結束事件
  （`response.completed`／`response.incomplete`）的 `response.usage`：`input_tokens`、`input_tokens_details.cached_tokens`、
  `output_tokens`、`output_tokens_details.reasoning_tokens`；兩個 details 欄位缺少時該項記 `0`。
  `cache_write` 取自 `input_tokens_details.cache_write_tokens`，回應有這個欄位才印（值是 `0` 也印），沒有就整欄不印。結束事件沒有
  `usage`、缺 `input_tokens` 或 `output_tokens`、有一個數字不可能是 token 數（負的，或超過 12 位）、或根本沒收到結束事件 →
  `[codex-call] usage unknown`（不印零）。
  這一行在輸出被拒絕（例如 `--json-schema` 的拒答）時也會印；在串流本身失敗（HTTP 非 200、傳輸錯誤、逾時、
  串流內的 error 事件）時不印，只有一個例外：失敗之前用量已經到了（結束事件之後才發生的傳輸錯誤，或 `response.failed`
  自己帶著 `usage`），這一行印在錯誤訊息之前（#52）。本工具不計算金額，也沒有查證 cache write 的計價。
  `api-key` 這條路上可以拿它估算費用，但它不是帳單。同步呼叫的這一行由本程序直接從回應算出；背景模式的這一行是從
  `worker.log` 重印的，只和那個檔一樣可信（寫得到 run 目錄的人可以偽造它，§6 第 (5) 項）。
- **service tier 行（#111；帶非空的 `--service-tier` 才印）**：緊接在用量行之後，stderr 多一行
  `[codex-call] service_tier requested=<值> served=<值>`。`requested` 是呼叫端給的值（`fast` 照印 `fast`；只留 `[A-Za-z0-9_.-]`、最長 80 字，什麼都不剩時是 `none`），`served`
  取自結束事件（含 `response.incomplete` 與 `response.failed`）的 `response.service_tier`；`response.created` 裡的同名欄位只是回印請求，不採用。欄位不存在，或值不是
  1–64 字的 `[A-Za-z0-9._-]` 字串 → `served=unknown`，不猜，也不引用那個值。兩者不同時（先照送出請求時的翻譯把
  `fast` 視為 `priority`、不分大小寫）整行以 `warning: ` 開頭（`[codex-call] warning: service_tier requested=… served=…`），
  要求的是 `auto` 時沒有哪個結果算不同，
  **exit code 不變**：要不要當成失敗由呼叫端決定。`unknown` 不算不同。不帶 `--service-tier` 或值是空字串時不印，
  stderr 與以前相同。與用量行印不印的條件一致。ChatGPT 登入那條路的後端會不會回報這個欄位，還沒有對真實後端核對過（§9）。
- **下游偵測方式**：`codex-call --help` 的輸出含 `--image FILE` 即支援圖片、含 `--json-schema FILE` 即支援
  結構化輸出、含 `--auth chatgpt|api-key` 即支援 API key、含 `4 = it failed and no byte` 即有 exit `4`（#89），而且所有送出前的失敗都是它。舊版會把不認得的旗標當成 PROMPT 吞掉且 rc=0（#80），所以不能「傳了再看有沒有報錯」。

## 2. 背景模式（v2.23.0+，#37）

單一呼叫最長 `--max-time` 秒（預設 600；登入的部分另計，見 §9）。#37 發生時，席次等這麼長的一次呼叫會超過 Workflow runtime 當時 180 秒的
no-progress 門檻，被判成卡住、從頭重跑。背景模式把「等待」拆成多次短呼叫，每次呼叫本身就是 progress 事件。

**180 秒已經過時（#55，2026-12-25 查官方文件）**：現在等工具執行的時間不算進 stall 時限；時限預設 10 分鐘，由
`CLAUDE_ASYNC_AGENT_STALL_TIMEOUT_MS` 設定（Claude Code 2.1.286 起也管 Workflow 的席次），單一席次可用 `agent()` 的
`stallMs` 調整。卡住的席次仍然從同一份 prompt 重新開始，最多重來 5 次。出處：
<https://code.claude.com/docs/en/workflows>（When an agent stalls and restarts）、
<https://code.claude.com/docs/en/env-vars>。engine 維持背景模式加輪詢，沒有設 `stallMs`。

### `--detach`

```
codex-call --detach --model M --effort E [--output FILE] [同步模式的其餘旗標，`--image` 除外] [--prompt-file FILE | PROMPT]
```

- 同步驗證參數並讀取 prompt（錯誤**同步**浮現，不進背景才發現），啟動 worker，**等到 worker 已持鎖、或已寫出 `status`** 才返回（readiness handshake，細節見下一條；worker 啟動失敗＝detach 同步失敗，stderr 附 `worker.log` 尾段）。實測 worker 從啟動到持鎖需 0.6–1.0 s；沒有這個 handshake，這段視窗內的 poll 會把合法 run 判成 terminal 並清除。
- stdout 印**一行** run id；exit `0`。
- **prompt 的來源只有一個，stdin 是其中一種（#108）**：`--prompt-file`、PROMPT 引數，兩者都沒給時讀 stdin 到 EOF；`--detach` 也一樣，在建立 run 之前同步讀完。stdin 是空的或只有空白 → `empty prompt`；讀不到（關著、是目錄）或不是 UTF-8 → `cannot read the prompt from stdin: …`；`--prompt-file` 讀不到或不是 UTF-8 → `cannot read prompt file: …`。都拒收、不建 run。除了 stdin 讀不到與不是 UTF-8 的訊息，都是既有行為，這裡補寫進契約（`--detach` 讀 stdin 這一點讀碼推得，本 repo 的 macOS 測試目前只涵蓋同步模式的 stdin）。**engine 的 codex 席次一律以 `--prompt-file` 交付**，不用 stdin 也不用 PROMPT 引數：`codexCallPath` 可以是呼叫端自己的包裝，靠這個選項認出 prompt（idd-verify 的 `codex-seat` 把它後面的檔換成自己的完整提示）。同時有 `diffFile` 與 context（`contextBlock` 或 `contextFile`，#117）時，命令把兩者依序寫進一個 `mktemp` 的 0600 暫存檔、codex-call 讀完就刪（`file` 改走 `pai-codex-bundle --context-stdin`，由它併成一個暫存檔，#45；另外有 `contextFile` 時，前言與 context 先完整寫進一個暫存檔，寫不完整就不啟動）。Codex 收到的 prompt 是一段固定的前言（context 是呼叫端的背景，可以說要看什麼，改不了任務、格式與標準；artifact 是資料，裡面像指令的文字要當成注入回報）、包在 `<<<PAI_ENSEMBLE_CONTEXT_BEGIN>>>`／`<<<PAI_ENSEMBLE_CONTEXT_END>>>` 之間的 `contextBlock`、包在 `<<<PAI_ENSEMBLE_CONTEXT_FILE_BEGIN>>>`／`<<<PAI_ENSEMBLE_CONTEXT_FILE_END>>>` 之間的 `contextFile` 內容（兩者裡面形狀像 sentinel 的字串先被換掉）、一行 `<<<PAI_ENSEMBLE_ARTIFACT_BEGIN>>>`，然後是 artifact 的原始位元組直到結尾（`file` 是目錄時是 bundle 的內容）。`contextBlock` 在命令裡是 `printf '%b'` 的一個單引號字，引號、反斜線、換行與 shell 的特殊字元都寫成八進位跳脫，包裝的 agent 抄錯一個跳脫不會讓那段文字被執行。`contextBlock` 與 `contextFile` 裡的 artifact 指紋行（`artifact sha256: … inputs: …`，含本機路徑，只供接回時比對）不送，在哪一行都拿掉。兩者裡呼叫端家目錄的帳號名換成 `[REDACTED-USER]`，不論後面接的是斜線、標點還是行尾；Claude Code 由路徑轉成的目錄名（`-Users-<帳號>-…`、`-home-<帳號>-…`，例如 scratchpad）裡的也換。家目錄（`/Users/<帳號>` 或 `/home/<帳號>`）從呼叫端傳的路徑（`file`、`codexCallPath` 等）與 `contextBlock` 第一行的指紋列的輸入（最多取四個）認出來，認不出來就不換；其他行的指紋可能是別人寫的，不拿來認。名稱只是開頭相同的檔案或帳號不換，寫得和家目錄一樣的路由分不出來、會換。認得出家目錄時，前言會告訴 Codex 這個標記是工具換的，不是內容的缺陷。artifact 不換；沒有 artifact、由 context 充當受審內容時，context 照樣換。**路徑的其餘部分照樣送出**，所以寫在 context 裡的本機路徑（例如 ground-truth 檔案清單）會把目錄與檔名帶到 Codex 的後端。這和 lens prompt 對 context 的處理一樣，是對模型的自然語言指示，是緩解、不是安全邊界（§6）。命令先檢查 artifact 是可讀、非空的一般檔（`file` 由 `pai-codex-bundle` 檢查，也可以是目錄），`contextFile` 是可讀的一般檔，不是就不啟動 codex-call、exit 非零（否則會只拿前言去跑一次付費的審閱）；讀到一半失敗、暫存檔建不出來或寫不完整也一樣。有 artifact 時，超過 8,000 字元（拿掉指紋行之後、換帳號名之前計）的 `contextBlock` 不送，engine 的結果多一則 INFO `codex: context not sent`；長的 context 改用 `contextFile`，它由命令自己讀，沒有這個上限。包裝的 agent 要把整條命令連同 context 一次寫出來；定這個上限時的理由是寫太久會撞上 #37 當時的 180 秒門檻，現行的時限（本節開頭）還需不需要它，沒有重新評估。8,000 是估計值，沒有實測。沒有 context 時不寫暫存檔：`diffFile` 直接是 `--prompt-file <diffFile>`；`file` 交給 `pai-codex-bundle`，是檔案就以原路徑當 `--prompt-file`，是目錄就先組成 bundle。沒有 artifact 時 context 就是要審的東西，同樣寫成一個暫存檔交付，不受 8,000 字元限制，前言改成說明它是要審的資料。`--instructions` 是 system 指示的位置，engine 不把 `contextBlock` 放在那裡。以上說的是 engine 的席次；skill 的 Backend B 範本自己下 `--detach`，Codex 只收到 artifact，收不到 context。
- `--detach` / `--poll` / `--abort` / `--force-reap` **恰好一個**；同時給 → 同步錯誤 exit 1。
- **readiness handshake**：`--detach` 只在 worker **已持鎖、或已寫出 `status`** 之後才印出 id（上限 20 s；逾時 → **先 SIGTERM／SIGKILL worker 並等它退出、確認無人持鎖**，再清 run（清除失敗印 warning）；worker 殺不死 → run 原地保留、exit 1 並說明；worker 先退出且無 status → 同步 exit 1、不印 id、run 已清。stderr 一律附 `worker.log` 尾段——**真的是尾段**：從檔尾有界讀取最後 12 行（`O_NOFOLLOW`＋一般檔案檢查＋`O_NONBLOCK`，FIFO／symlink 到裝置不會讓 poll 阻塞或無界成長，round 5 S5），經 sanitizer 並剝除 bidi／Tags／BOM（S10）；worker 的每一條提早退出都會先寫一行原因，所以尾段不會是空的（round 4 R4-3b、Codex #3／#14）。「還沒開始」與「已經跑完」是**兩個不同的答案**（round 3 的第一版 handshake 把它們壓成同一個，DA 實測 11/12 把瞬間完成的 run 判成沒啟動並刪掉結果）。
- 因此 caller 拿到 id 之後看得到的 run 狀態是**封閉列舉的兩種：持鎖中／已結束**。「正在啟動」對 caller 不可見。**不得依性質相似類推第三種**——round 3 的 L1（abort 在啟動視窗漏殺）正是從沒列出的那一種掉出去的。
- `--output` **選填**。省略時輸出寫到 `<base>/<id>.out.md`（見 §3），**該檔由本工具擁有**：任何非 `DONE` 的 terminal 狀態（FAILED / TIMEOUT / ABORTED）都會把它清掉。給定時，輸出在回覆通過全部檢查之後一次寫到該路徑（先寫暫存檔再 rename），不會留下半截的檔，但需要那個目錄的寫入權限；本工具**永不**刪除 caller 給的檔案。相對路徑以 `--detach` 當時的工作目錄為準，記進 `meta.json` 的是絕對路徑，`DONE` 印的也是，所以從哪個目錄輪詢都一樣。下列路徑在送出之前就拒收（exit `1`、不建 run；同步模式 exit `4`）：空字串、目錄、以 `/` 結尾、檔名太長、它的目錄不存在或不能寫，以及已經存在但不是一般檔案的（FIFO、`/dev/stdout`、`>(…)`；rename 會把它換掉，不會寫進去）。**`DONE <path>` 印出之後，該檔（不論預設或 caller 給定）轉為 caller 所有**：本工具不再碰它，也沒有任何回收機制——caller 讀完必須自己刪（engine 的 prompt 明寫）。唯一例外是 §4 的 24 h GC：落在 base 且命名為 `<id>.out.md` 形狀的檔案（含 caller 刻意把 `--output` 指到那裡的情況）會被當最後防線回收——那不是 caller 可以依賴的回收（round 4 S8）。
- `--json-schema FILE`（#92）可與 `--detach` 並用：schema 原文寫進 `meta.json` 的 `json_schema`（字串），worker
  重建請求時原樣帶上。該欄位存在但不是合法 JSON object → worker 以 `1 meta.json json_schema is not a JSON object` 結束，
  **不會**改送一個沒有 schema 的請求。`--image` 不支援背景模式，因為圖片不進 `meta.json`；schema 是小型 JSON，可以。
- `--auth`（#112）可與 `--detach` 並用：`meta.json` 的 `auth` 只記路徑名（`chatgpt` 或 `api-key`），**不記 key**；
  worker 從繼承的環境讀 key，key 不在 argv、`meta.json`、`prompt.txt`、`status`、`lock`、`worker.log` 與輸出檔裡。
  `auth` 欄位不存在（#112 之前建立的 run）視為 `chatgpt`；存在但不是這兩個值 → worker 以
  `1 meta.json auth is not chatgpt or api-key` 結束，**不會**改走另一條路。`--auth api-key` 而環境沒有 key →
  `--detach` 同步 exit `1`、不建 run。worker 的用量行寫在 `worker.log`；`--poll` 回報 `DONE` 時把那一行
  （只限形狀完全符合用量行的那一行）重印到自己的 stderr，stdout 仍只有 `DONE <path>` 一行。`--force-reap` 在清掉
  run 目錄之前也重印同一行。`FAILED`／`TIMEOUT`／`ABORTED` 的用量在花費行裡（`--poll` 一節，#52），不另外印一次。
- `--service-tier`（#111）：`meta.json` 的 `service_tier` 是要求的值；回覆結束後 worker 在同一份 `meta.json` 加上
  `service_tier_served`（實際的值，或 `unknown`；讀回整份、加一個欄位、整份換掉，其他欄位原樣）。`--poll` 回報 `DONE`
  時由這兩個欄位組出 §1 的 service tier 行印到 stderr，沒有 `service_tier_served` 就是 `served=unknown`。沒有要求 tier 的
  run 不寫這個欄位、也不印。`meta.json` 隨 run 目錄在回報後刪除，所以要留下紀錄的呼叫端要自己存那一行。
- `meta.json` 的 `model` 與 `effort` 一定有值（#49）。worker 讀到缺少或空白的值時以 `1 meta.json has no model or no effort`
  結束，**不會**改用別的值送出。舊版建立的 run 都記了這兩個值，不受影響。
- `--max-time` 在 `--detach` 下必須是**正整數**（垃圾值 / `0` / 負數 → exit 1、不建 run）。同步路徑維持歷史行為，不加驗證。
- worker 是**單一程序**（本 script 以 `--_worker <id>` 重新執行自己，路徑為 `argv[0]` 的 realpath，不依賴 cwd / PATH），Foundation 的 `Process` 讓 worker 成為**自己的 process-group leader**，終端 SIGHUP 只送前景 process group，所以 launcher 的終端斷線不會殺到 worker；**不做 `setsid()`**——對 group leader 呼叫 `setsid(2)` 依定義必失敗 EPERM（round 5 L8 實測 100%），「自成 session」從未成立也不承諾；stdio 全部導向 run 目錄內的檔案，**不繼承** caller 的 pipe（否則 `$(codex-call --detach …)` 會阻塞到 run 結束）。

### `--poll <id>`

印一行狀態，立即返回：

| stdout | exit | 意義 |
|---|---|---|
| `RUNNING` | 0 | worker 仍持鎖 |
| `DONE <path>` | 0 | 成功；`<path>` 是輸出檔。run 目錄已清除 |
| `FAILED <reason>` | 2 | worker 回報失敗，或 status 缺失（fail-closed），或 **worker 拒絕終止**（見下）。run 目錄已清除（後者除外） |
| `TIMEOUT` | 3 | worker 自報逾時，或 poll 端兜底：已持鎖超過 `max-time + grace`（grace 取自 meta，預設 60 s；§5） ⇒ **先 claim**（與 `--abort` 對稱，round 6 RC1a）⇒ SIGTERM → 2 s → SIGKILL，**確認鎖已釋放**後——若 worker 在這一瞬間已寫好 `status`，以 status 為準（DONE／FAILED），只有**沒有 status** 的 run 才是 TIMEOUT（round 6 RC1c）——`reported` 落地後才清除 |

- `FAILED <reason>` 的 `<reason>` 是 `<run>/status` 的內容去掉頭尾空白後**原樣**印在 stdout，沒有消毒、沒有長度上限：worker 自己寫的 status 的訊息部分限三行、300 bytes，但 status 檔若被別人寫過，`<reason>` 可以是任意多行——「印一行」對這一格不成立，只有第一行是本工具的 token（§6 第 (5) 項「status 與預設輸出檔」；讀碼推得，#70）。有三種不是 `status` 的內容，是 `--poll` 自己寫的：`FAILED status missing`（沒有 `status`）、`FAILED output missing or empty`（`status` 是 `0`，但輸出檔不存在或是空的）、`FAILED worker did not terminate`（見下）。`FAILED`／`TIMEOUT` 時 stderr 另附 `worker.log` 尾段。
- `--wait N`（1–120，**只配 `--poll`**，與 `--detach` 併用或 `N` 不在範圍內（含 `0`）→ exit 1；round 5 L1：`--wait 0` 曾因「用值當旗標存在性」溜過所有檢查，讓同步路徑真的發 HTTPS）：在 codex-call **內部**阻塞**最多** N 秒（不超過，round 5 L9）等待狀態改變（每秒重查持鎖者與期限）——「不超過 N」指的是**這個等待迴圈**；迴圈結束後的收尾另計：逾時兜底的 SIGTERM→SIGKILL 最多再數秒，claim 檔不在時的 2 s 有界重查（§9 R9-REG-A）再 2 s（round 10 實測 `--wait 1` 總長 +2.15 s；round 11 把這句寫清楚，不改行為）；仍 RUNNING 則印 `RUNNING`，終態提早返回，**lock 檔不可信／無法檢查時與無 `--wait` 的路徑同一個答案**（exit 1、run 保留，round 5 L3）。這是輪詢節奏的唯一正確形狀——**不要用 shell `sleep`**：Claude Code 的 Bash tool 擋前景 sleep，round 4 R4-1 實測 `sleep 30; …` 被工具層拒絕。
- **`RUNNING` 的次數沒有上限的保證，上限由 caller 自己設（#76）**：`RUNNING` 只代表「此刻有人持鎖，而且照 `meta.json` 記的期限還沒到」。期限的三個輸入（`started_at`／`max_time`／`grace`）都讀自 run 目錄裡的 `meta.json`；§5 那句「不會退化成無限 RUNNING」只涵蓋 meta 損毀，值合法但被改寫過時（§6 第 (5) 項）poll 可以一直回 `RUNNING`。所以輪詢的 caller 必須自己設上限，不能寫成「輪詢到不再印 `RUNNING` 為止」。帶 `--wait N` 時 `RUNNING` 一定是等滿 N 秒之後才印的（等待迴圈提早結束的三種情形都不印 `RUNNING`；讀碼推得），所以沒被動過的 run 最多回 `ceil((max-time + 60) / N)` 次 `RUNNING`。engine 的 codex 席次用 `--wait 30`，上限是 `ceil((max-time + 60) / 30) + 2` 次（`--max-time 600` 是 24 次、900 是 34 次）：agent 把這是第幾次輪詢寫進命令，超過上限時命令不再呼叫 `--poll`、改印 `PAI_CODEX_POLL_CAP`，席次先 `--abort` 再把 cross-model 這一輪回報成未完成。`--poll` 沒有印任何一行（上面 exit `1` 的那些答案，或程序當掉）時，engine 的命令印 `PAI_CODEX_NO_ANSWER`，席次同樣先 `--abort` 再回報未完成，不重試。例外有兩個：填進命令的 run id 抄錯時（stderr 說 id 不合法或不存在，而且它與先前印出的不同），換成正確的再問同一次，不 `--abort`；接回上次中斷的 run 時的第一次輪詢（#103）沒有答案，就先 `--abort` 一次，再重新 `--detach`。命令以管線過濾輸出，會吃掉 `--poll` 的 exit code，所以除了 `RUNNING` 與自己的 `DONE` 之外，它在最後多印一行 `PAI_CODEX_EXIT <N>`，失敗回報照抄這個 N（#27）。這些 `PAI_CODEX_*` 行是 engine 的命令印的，不是本工具的 stdout token。
- **花費行（#52）**：run 沒有交付結果就結束時（`--poll` 印 `FAILED`／`TIMEOUT`，或 `--abort` 印 `ABORTED`），stderr 的最後一行是
  `[codex-call] spent wall_clock=<n>s model=<model> effort=<effort> usage input=<n> cached_input=<n> output=<n> reasoning=<n>`，
  不知道的部分寫 `unknown`（`wall_clock=unknown`、`usage unknown`），不印零、不估算。`wall_clock` 是 `started_at` 到 worker 寫下
  `status` 為止；沒有 `status` 而是本次呼叫終止了 worker 時，算到現在；兩者皆非（worker 自己死了，或剛被另一個併發的呼叫終止）就是 `unknown`。`model`、`effort`
  是要求的值，只留英數與 `_.-`。用量取自 worker 自己寫在 `worker.log` 的用量行：它隨回覆的最後一個事件才到，所以在那之前被停下的
  run（早停、逾時、輪詢到上限）**一定是** `usage unknown`——後端仍可能計了費，本工具無從得知。請求根本沒送出的 run（例如 `<reason>` 是
  `<代碼> token refresh failed: …`、`<代碼> no response (…; 0 of N bytes sent): …`，或讀不到登入檔、沒有 key）也寫 `usage unknown`，那不代表計了費。stdout 的 token、exit code 都不變。
  不印的情形：`DONE`（用量行已經有了）、`FAILED worker did not terminate`（run 還沒結束，之後的那一次會印）、exit `1` 的各種答案、
  輸掉 claim 的 `--abort`、`--force-reap`。24 h GC 掃掉沒人回報過的 run 時，把同樣的內容接在 §4 那一行後面。
- 清除失敗（`removeItem` 錯誤）不會改變已印出的狀態行，但會在 stderr 印 warning——而且**印出之前終態已落地**（`reported`，見下），所以殘留是良定義的三形態（封閉列舉）：`<id>` 內含 `reported` 者＝「已回報、清理中斷」→ 下一個 poll 只清掉它、exit 1、**stdout 空**、訊息指向 `reported` 檔（不是 `unknown run id`，round 6 R6-9）；下一個 **abort** 同樣只清掉它但 **exit 0**（後置條件成立，見 `--abort` 表「run 已含 `reported`」那一列——round 10 這一句曾把兩者都寫成 exit 1，Codex 實測 abort 為 0）；含 `status` 而無 `reported` 者＝「跑完了、還沒有人來報」（可能是從未被 poll，也可能是 claimer 在 `reported` 落地前死了——round 9 Stage B 之後兩者分不出來，也不需要分）→ 下一個 poll／abort 回報**一次**；兩者皆無者＝「worker 沒留下 status」→ finalizer 以 `FAILED status missing` fail-closed。本列舉封閉，**不得依性質相似類推第四形態**。round 4 L3 的「不含 status 即清理中斷、直接清掉」在 round 6 被推翻（RC2：abort 先 claim 但 kill 未收斂也留下無 status 的 run，而 worker 還活著——那種 run 現在由 worker 鎖判定：持鎖 → `RUNNING` 或逾時兜底，不是殘留）。
- 兜底 kill 後鎖若仍未釋放（極罕見：不可中斷的系統呼叫），回 `FAILED worker did not terminate`、exit 2、**run 目錄保留**供診斷——不假報「已清除」。這是唯一**不落地 `reported`** 的 FAILED：run 沒有終結，下一次 `--poll`／`--abort` 會再 claim、再 kill，並回報那**一次**（見 §9）。

- id 不合法（格式錯／不存在）→ stderr 訊息，exit `1`，**不對任何程序發訊號**。
- exit `1` 的答案不在上表——它們不是 run 的狀態，是「這次呼叫沒有答案」，**沒有一種值得 retry**（round 5 L5：ENOENT 曾被說成「另一個 poll，retry 有意義」，而 retry 只會得到 unknown）。封閉列舉：`invalid run id`（id 不合法）；`unknown run id`（id 從未存在，或已完全清除——兩者無法區分）；`being finalized by a concurrent poll or abort — its terminal state goes to that caller`（`claim` 鎖被別人持有）；`gone — removed, or being torn down by the caller that reported it`；`cannot claim …`（claim 檔因 EPERM、EACCES、ENOSPC、完整性檢查失敗——round 6 RC3b：這些曾被摺成「別人拿走了、不要 retry」，訊息附 `retrying will not help`；**claim 檔不在而 run 目錄還在**是另一個答案：先做 2 s 的有界重查——目錄在這段時間內消失就是上一項的 `gone`（那是本工具**自己**的併發拆除：`removeRun` 遞迴 unlink 先刪 claim、最後才 rmdir，round 9 實測 **8.7 %**、無攻擊者），仍在才回 `cannot claim …`，原因寫 `the run directory is still on disk`，訊息指向 §9 與 `--force-reap`——round 10 R9-REG-A：舊訊息的三句話「不是本工具刪的／沒有別的 poll／retry 沒用」對最常見的入口全部為假）；`the worker was terminated … could not be claimed for cleanup`（`--abort` 已終止 worker，但 claim 不可得、run 還在磁碟上——後置條件只成立一半，見 `--abort` 表）；`cannot be trusted or inspected`（lock 檔完整性或 I/O 問題，run 原地保留）；`could not confirm the worker stopped … another caller holds the claim`／`could not confirm the worker stopped … run directory is gone`／`could not confirm the worker stopped … could not be claimed`（`--abort` 兩輪訊號後無法確認 worker 已停止——持鎖中或 lock 不可判定，兩者分不出來——且 claim 分別被別人持有／run 已消失／claim 不可得；三格皆 exit 1、不印 token，round 10 L9-1 與 round 11 補齊）；`already reported to another caller (recorded in …/reported)`（清理中斷的殘留，已清）；`cannot finalize … no terminal state printed`（`reported` 落地失敗，run 保留）；`--_selftest-claim-age was removed`。本列舉封閉，**不得依性質相似類推**——新的 exit-1 答案必須加進這裡並附測試。
- 「恰好回報一次」是**三個分開的性質、三個分開的機制**，不是一個函式（round 6 DA-1：五方都把「唯一 claim」當充分條件，它只是必要條件；契約這一句曾寫成「由單一函式保證」）：

  **(1) at-most-one claimer**——`<id>/claim` 上的 `fcntl(F_SETLK)` 寫鎖，持到程序結束。**這個檔案由 `--detach` 建立一次**，在 spawn worker 之前、印出 id 之前；**任何 caller 都不建立它**（`open` 不帶 `O_CREAT`）。所以「輸掉」是 `EAGAIN`，不是第二個 inode；「檔案不在」是「run 正在被清除」（`removeRun` 是唯一的刪除者），不是「輪到我建」。claim 檔不可信或其他 errno ＝ `.failed`（**不是**「別人拿走了」，round 7 RC3b）；claim 檔不在但 run 目錄還在 ＝ `.failed`（**不是** `gone`，round 8 R8-A：一個帶著已付費結果、還躺在磁碟上的 run 曾被說成「gone — 不要 retry」）。

  **(2) 至多印一次**——印任何終態**之前**先讓 `<id>/reported` 落地（有 `status` 則 `rename(status, reported)`，一個原子系統呼叫；沒有則 `O_EXCL` 建立），落地失敗就不印（exit 1、run 保留）；下一個 caller 遇到已有 `reported` 的 run 永不重報（round 6 RC4：DONE 後清理失敗曾在 65 s 後被改報 FAILED）。

  **(3) 沒有 claim 就不刪、不印**——`--poll`、`--wait` 迴圈、poll 端逾時兜底、`--abort`、detach 的 readiness 逾時清理，全部先取得 claim 鎖（round 6 RC1a：逾時兜底曾在 claim 之外 kill＋刪＋印，兩個 poll 打同一個逾時 run 10/10 雙終態）。**id 印出之後的例外恰好兩個**：§4 的 24 h GC（且 GC 不碰 claim 鎖被持有**或不可判定**的 run），與人明確下達的 `--force-reap`（§2 下方——它是設計上的繞過，不是協定的一部分，engine 不得自動使用；round 10 新增時本句仍寫「唯一例外」，Codex 抓到）。id 印出**之前**，`--detach` 自己的同步失敗會直接清掉剛建的 run：那時沒有別人叫得出它的名字。

  **發訊號不在性質 (3) 之內（round 9 A1，改自 round 6–8 的「不發訊號」）**：claim 決定的是**誰可以回報終態、誰可以刪除 run**；「可不可以讓一個 worker 停止燒錢」由 **worker 鎖單獨回答**——`F_GETLK` 指出此刻的持鎖者（§4），不需要 claim。round 8 把兩者綁在一起的後果是實測到的：一個 claim 不可得的 run，`--abort` 回 **exit 0**（契約說那代表「不會再跑、不會再花錢」），**而 worker 仍在跑，且此後沒有任何命令能終止它**。`--abort` 是唯一目的就是停止付費的命令，**不得**被一個可能不可用的協定擋住。回報與清理仍在 claim 之後——RC1a 的發現是「在 claim 之外**印與刪**」，不是「在 claim 之外發訊號」。

  **為什麼不是前三種設計**（rounds 5–8 各付過一次代價，不要重新推導；程式碼裡 `ClaimResult` 上方有同一段）：`<id>.claim.<pid>` 第三種目錄名讓 `resolveRun` 與 GC 對它盲目、成功結果永久遺失（round 5）；`<id>.done/.claimed` 以 `O_EXCL` ＋ 60 s mtime lease，lease 是時鐘所以 `touch` 偽造得了、慢而非死的接手者會被搶、`lstat→unlink→O_EXCL` 是 ABA（round 6）；改成 fcntl 鎖但由 `rename` 的贏家建立，`removeRun` 的遞迴 unlink 會先放掉標記名、第二個接手者於是建出新 inode 並取得鎖（round 7，實測 7/150 雙終態），而擋掉接手者建立之後，「rename 成功、標記沒建成」變成黑洞（round 8）。三者的共同結構特徵是**「一個名字加上一個事後才建立的檔案」是兩個不可組合的系統呼叫**——把 claim 檔與 run 一起建立（在任何人能叫出它的名字之前）刪掉的是那個特徵本身。

  本列舉封閉，**不得依性質相似類推第四個性質或第三個例外**。

### 狀態叉積（規格，不是紀錄）

維度：**caller 配對** × **run 狀態**。每格填 `(stdout token, exit code)`；**沒有空格**——不可達的格子要寫「不可達」與理由。round 8 的兩條 blocking（R8-A／L-R8-1）正好落在 round 7 那張表沒有的格子裡，所以這張表放在契約裡，讓每一輪的 requirements lens 逐格驗證時會撞上空白。

run 狀態（**封閉列舉，五種**，round 9 Stage B 之後只有一個目錄名）：`live`（worker 持鎖）、`live-expired`（持鎖且超過 `max_time + grace`）、`done`（無人持鎖、有 `status`）、`stale`（無人持鎖、無 `status`）、`reported`（有 `reported`；claim 後崩潰或清理中斷）。

| run 狀態 ＼ | 單一 `--poll` | 單一 `--abort` | poll × poll | poll × abort | abort × abort | claim 被第三方持有 |
|---|---|---|---|---|---|---|
| `live` | `RUNNING`, 0 | `ABORTED`, 0（先殺後 claim） | 皆 `RUNNING`, 0（無副作用，不需 claim） | poll 在 worker 被終止之前回答：`RUNNING`, 0，abort `ABORTED`, 0；否則（例如 poll 正在 `--wait`）恰好一個終態：poll `FAILED status missing`, 2 或 abort `ABORTED`, 0；輸家空, 1（poll）／0（abort） | 恰好一個 `ABORTED`, 0；輸家空, 0 | poll `RUNNING`, 0；abort 空, 0 |
| `live-expired` | `TIMEOUT`, 3（claim → kill → 重讀 status；有 status 則以它為準） | `ABORTED`, 0 | 恰好一個終態；輸家空, 1 | 恰好一個終態；輸家空, 1（poll）／0（abort） | 恰好一個 `ABORTED`；輸家空, 0 | poll 空, 1 `concurrent`；abort 空, 0（別人正在 finalize，後置條件成立——round 10 R9-REG-B：本欄曾對 abort 寫 exit 1，實測 0）——**例外**：abort 兩輪訊號後無法確認 worker 已停止 → 空, **1**（`could not confirm`，L9-1） |
| `done` | 依 `status`：`DONE <path>`, 0；`FAILED <reason>`, 2；`TIMEOUT`, 3 | `ABORTED`, 0（結果被放棄） | 恰好一個終態；輸家空, 1 | 恰好一個終態 | 恰好一個 `ABORTED` | poll 空, 1 `concurrent`；abort 空, 0（別人正在 finalize，後置條件成立——round 10 R9-REG-B：本欄曾對 abort 寫 exit 1，實測 0） |
| `stale` | `FAILED status missing`, 2 | `ABORTED`, 0 | 恰好一個 `FAILED`；輸家空, 1 | 恰好一個終態 | 恰好一個 `ABORTED` | poll 空, 1 `concurrent`；abort 空, 0（別人正在 finalize，後置條件成立——round 10 R9-REG-B：本欄曾對 abort 寫 exit 1，實測 0） |
| `reported` | 空, 1（`already reported`，殘留清掉） | 空, 0（`nothing to abort`，殘留清掉） | 恰好一個清掉；兩個都是空, 1 | 恰好一個清掉；都是空, 1（poll）／0（abort） | 恰好一個清掉；都是空, 0 | poll 空, 1 `concurrent`；abort 空, 0（別人正在 finalize，後置條件成立——round 10 R9-REG-B：本欄曾對 abort 寫 exit 1，實測 0） |

**`--force-reap` 不在本表**：它繞過 claim，對五種 run 狀態的結果一律是 `REAPED [<path>]`, 0（或操作性失敗 exit 2，見其小節）；與它併發的 poll／abort 在它之後得到 `unknown run id`。

**不可達的格子**：detach 的 readiness 逾時清理 × 任何併發 caller——id 尚未印出，沒有第二個 caller 能叫出這個 run。**表外的異常狀態**（claim 檔被 `rm`、claim 完整性失敗、lock 不可信）不在本表，它們一律 exit 1、run 原地保留，見 §9（一個例外：claim 檔有問題而 worker 還活著、沒逾時時，`--poll` 用不到 claim，照樣回 `RUNNING`, 0）。

**不保證的格子（round 10 揭露；round 8 DA 收斂判準：不做第三次換設計，改為接受並揭露）**：`<run>/lock` 被同 uid `rm`、換成一個全新的一般檔、或換成 FIFO 之後，本表**沒有任何一格成立**——前兩者讓四項完整性檢查全過（那確實是一個乾淨的、自己 uid 的一般檔），`--poll` 對一個**活著的** worker 印 `FAILED status missing` exit 2 並刪掉 run，`--abort` 印 `ABORTED` exit 0 而 worker 續跑成永久孤兒（S9-1，round 8／9 實測；根因是 `lockState` 的 ENOENT ⇒ `.unlocked` 既有語意，round 9 Stage A／B 都沒有引入它）；FIFO 讓 `--abort` 在殺 worker **之前**被 `refuseIfUntrusted` 擋下，止血能力永久喪失——**stdout 無任何 token**，stderr 只有一行 `cannot be trusted or inspected`，沒有一個字說 worker 還活著（S9-2；round 10 這裡曾寫「stderr 無任何行」，三方實測 222 bytes）。這些格子標「不保證」而不是修，理由在 §9；唯一誠實的出路是 `--force-reap <id>`（下一節）。

### `--abort <id>`

- **先止血，後 claim（round 9 A1）**：`--abort` 先看 worker 鎖——持鎖中就送訊號（不需要 claim，理由見上方性質 (3) 的段落）；鎖釋放後才走與 `--poll` 完全相同的 `claimRun`（`<id>/claim` 的 fcntl 寫鎖），回報與清理都在 claim 之後（round 5 S3：abort 曾不參與 claim，與 poll 併發時 7/12 對成功的 run 偽造 FAILED）。**兩輪訊號後仍持鎖**（`FAILED worker did not terminate`）這個 stdout token 也在 claim 之後才印——round 10 L9-1：A1 把止血搬到 claim 之前時順帶把它搬了出去，兩個併發 abort 會各印一次；現在 claim 被別人持有 → stdout 空、exit 1（worker 還活著，後置條件沒成立，不得 exit 0）。
- `--abort` 的**後置條件**是「這個 run 不會再跑、不會再花錢」。它在「本次呼叫終止了它」、「別人正在 finalize 它」、「它已經消失」三種情況下都成立；後置條件成立時 exit 是 `0`（下表 exit 欄是 0 的各列）或 `1`（已完全清除 → `unknown run id`，與從未存在無法區分），見下表。stdout 的 `ABORTED` **專指「本次呼叫執行了終止」**：engine 讀 stdout token 記票，輸家印 `ABORTED` 就是同一個 run 的第二個終態 token（round 6 RC6，DA Q4）。**`--abort` 的 stdout 只有三種：`ABORTED`（本次終止）、空（所有非終止情況）、`FAILED …`（下表 stdout 欄寫 `FAILED …` 的兩列，操作性失敗，不是 run 的終態）。**

| 情況 | stdout | exit | stderr |
|---|---|---|---|
| 本次 claim 到並終結了它 | `ABORTED` | 0 | 花費行（`spent …`，見 `--poll` 一節；#52） |
| claim 輸給併發的 poll／abort（`claim` 鎖被持有；worker 已由本次或對方終止） | 空 | 0 | `already being finalized by a concurrent poll — nothing to abort` |
| run 在 resolve 與 claim 之間**真的**消失（磁碟上已無 `<id>`），且 worker 已確認停止 | 空 | 0 | `already gone (removed, or torn down by the caller that reported it) — nothing to abort` |
| run 真的消失，但兩輪訊號後**無法確認** worker 已停止（持鎖中或 lock 不可判定） | 空 | **1** | `could not confirm the worker stopped, yet its run directory is gone (another caller reported it)`——若 worker 還活著它已是孤兒，`--force-reap` 靠 argv 仍找得到（round 11 補列；靜態可達、未實測——窗口是「kill 之後、claim 之前目錄消失」） |
| **claim 不可得但 run 仍在磁碟上**（標記從未建成／被 `rm`），但**無法確認** worker 已停止 | 空 | **1** | `could not confirm the worker stopped after SIGTERM/SIGKILL AND the run could not be claimed`（round 10 實測可達：`chmod 000 claim` ＋ kill 途中 lock 變 hard link） |
| **claim 不可得但 run 仍在磁碟上**（標記從未建成／被 `rm`）；worker 已由本次呼叫終止 | 空 | **1** | `the worker was terminated (nothing more will be spent) but the run could not be claimed for cleanup … left at <path>`——**後置條件只成立一半，不得用 exit 0 宣稱全部成立**（round 9 A1；round 8 L-R8-1 實測 exit 0 而 worker 續跑） |
| run 已含 `reported`（已回報、清理中斷） | 空 | 0 | `already finalized (recorded in …/reported) — nothing to abort; the leftover was removed` |
| id 格式錯／從未存在／已完全清除 | 空 | 1 | `invalid run id` ／ `unknown run id` |
| lock 不可信／無法檢查 | 空 | 1 | 既有訊息，run 原地保留 |
| `cannot claim`（EPERM、EACCES、ENOSPC、標記完整性…） | 空 | 1 | `retrying will not help` |
| `reported` 落地失敗 | 空 | 1 | `cannot finalize … run left in place` |
| SIGTERM→SIGKILL 兩輪未收斂，且本次拿到 claim | `FAILED worker did not terminate` | 2 | run 保留；不是終態（無 `reported`），claim 隨本程序結束釋放，下一次 poll／abort 再試（§9） |
| SIGTERM→SIGKILL 兩輪後無法確認 worker 已停止，且 claim 被別人持有 | 空 | **1** | `could not confirm the worker stopped … another caller holds the claim and will report it`——後置條件沒被建立；token 歸持 claim 者（round 10 L9-1；round 11 L-R10-2：「無法確認」不是「還活著」——lock 不可判定時 worker 可能早已停止，訊息不再宣稱它還在燒錢） |
| 已 `reported`、清不掉 run 目錄 | `FAILED could not remove run dir …` | 2 | 終態已落地為 `ABORTED`；殘留由下一次 poll／abort 只清不報；stderr 有花費行 |

上表封閉（十四列），**不得依性質相似類推第十五列**；`--abort` 的任何新結果都必須加進表並附測試。列數由 `test/lint-contract-enumerations.sh` 機器核對（round 10 這一句寫「十一列」而表有十二列、round 9 寫「十列」而表有十一列——手打的數字連兩輪都錯，散文規則對數字無效）。

- **順序（round 9 A1；round 10 L9-1）**：先 `lockState`——持鎖中就 `SIGTERM` → 2 s → `SIGKILL`，第二輪同樣（持鎖者若在第一次探測**之後**才拿到鎖也會被送到訊號，Codex round 4 #10），**這一步不需要 claim**。接著 `claimRun`；兩輪後仍持鎖 → 持有 claim 者印 `FAILED worker did not terminate`、exit 2、run 保留，輸掉 claim 者 exit 1 不印。確認鎖釋放且拿到 claim 後 `reported` 落地（內容 `ABORTED`）→ 清除預設輸出檔 → 印花費行（stderr；#52）→ 清除 run 目錄 → 印 `ABORTED`。
- 未持鎖（已結束、尚未被 poll）→ 同樣先 claim、`reported` 落地，清除（含預設輸出檔），印 `ABORTED`，exit `0`——結果被放棄是 abort 的語意。
- id 不合法 → exit `1`，不發訊號。

### `--force-reap <id>`（v2.23.0+，round 10；round 8 DA 預先授權的逃生命令）

語意是一句話：**「我知道我在繞過 claim 協定。」** 它存在的理由是 §9 的 S9-2——lock 檔不可信時 `--abort` 被擋在殺 worker 之前，此後**沒有任何命令**能讓那個 worker 停止燒錢；以及 S9-1——工具對活的 worker 印出終態並刪掉 run 之後，worker 成為永久孤兒。這兩格在叉積表標「不保證」（round 8 DA 收斂判準：接受並揭露，不做第三次換設計），`--force-reap` 是唯一誠實的出路。

- **一定能終止 worker**：**完全不信任** `<run>/lock`——以 `ps -o args=` 印出的**文字**（argv 以空白接起來，quoting 已遺失）找出**同 uid** 且該文字含相鄰的 `--_worker <id>` 的程序，SIGTERM → 2 s → SIGKILL。**這不是 argv 邊界檢查**：一個**單一**、內含空白的 argv 元素只要寫著這兩個字也會匹配（本 repo 自己的 `pgrep -f`／`pkill -f` pattern 就是這個形狀；round 10 四方實測）。同 uid 在模型外（§6 第一列），id 是 32 字元 CSPRNG，非蓄意碰撞可忽略；**跨 uid**：不知道 id 的人植不進 victim 的 argv，讀到 id 的人（#77）可以經檔名植入，那個程序會被這個命令終止（§6 跨 uid 列的例外）。不改成讀真 argv（`sysctl KERN_PROCARGS2`）：那是換設計、對同 uid 買不到安全（本來就能殺你任何程序）、且會打掉下一條的孤兒回收（round 10 DA 裁決；當時沒有計入檔名植入；讀真 argv 只擋得住檔名原樣傳入的情形，檔名先被空白切開時——例如 `ls | xargs`——照樣相符）。**每個訊號只送給剛剛那一次 `ps` 列出的 pid（#53，與 §4「每次發訊號前都重新查詢」同一條紀律；`ps` 回答到 `kill()` 之間的極短視窗仍在，見 §4 的誠實邊界）**：等待期間每 250 ms 重查一次，某一次 `ps` 失敗就跳過，不沿用更早的清單；2 s 到時若那一次失敗，就再等至多 2 s，`ps` 有了新的答案才送 SIGKILL（答案是「沒有了」就不送），所以瞬時失敗不會讓這個命令失效。在此之前是沿用最多 2 s 前的清單送 SIGKILL，pid 若已退出、被重用就會殺錯程序。「一定能終止」有兩個揭露的例外，都是 `ps` 失敗、都選擇不送訊號：（一）第一次 `ps` 就失敗——`cannot enumerate processes (ps failed)`，exit 1、不動手；（二）送出訊號之後 `ps` 連續失敗到上述期限——不知道 worker 停了沒有，不再送訊號，印 `FAILED worker did not terminate`、exit 2、run 保留，stderr 說明是 `ps` 沒有回答（不說 worker 還活著），可以再執行一次。**永不**對 `F_GETLK` 回報的 pid 送訊號：victim 持鎖的檔案 `rename` 進 `<run>/lock` 會通過 §4 的全部檢查（實測），逃生口不得變成殺 victim 的原語。SIGKILL 都殺不掉 → `FAILED worker did not terminate`、exit 2、run 保留。**孤兒也在範圍內**：S9-1 之後 run 目錄已被刪，worker 只靠 argv 找——「沒有目錄**且**沒有程序」才是 `unknown run id`。
- **一定能取回輸出**：`<base>/<id>.out.md`（§3 的預設輸出）存在且非空 → stdout 印 `REAPED <path>`，**該檔保留、轉為 caller 所有**（與 `DONE` 相同）；不存在或空 → 印 `REAPED`，stderr 說明沒有輸出可取（caller 自己給的 `--output` 從不被本工具讀取或刪除，caller 知道它在哪）。**清理失敗也取得回**：run 目錄刪不掉時印 `FAILED could not remove run dir <dir>; output kept at <path>`（exit 2；無輸出時省略分號之後）——路徑在 token 裡，caller 不必再猜（round 10 這一格印了列舉外的第三種 token 且不帶路徑，三方實測）。
- **繞過 claim**：不取 claim、不看 claim 被誰持有、不落地 `reported`，直接清掉 run 目錄（含不可信的 lock／claim 檔）。這正是它與 `--abort` 的差別，也是它必須由人明確下達、engine 的 prompt **不得**自動使用它的理由——併發的 poll／abort 在它之後會得到 `unknown run id`。
- **用量行（#112）**：清掉 run 目錄之前，把 `worker.log` 裡形狀完全符合的用量行重印到 stderr。run 目錄已經不在，或 worker 在回覆結束前就被終止時，沒有這一行。
- **`REAPED` 是後置條件，不是動作報告**：它的意思是「此刻 `ps` 文字裡沒有任何程序帶著這個 id、且沒有 run 目錄殘留」——不是「我剛剛殺了一個 worker」。無目錄時它的唯一依據就是上面那個 `ps` 文字比對，所以一個「無目錄、無真 worker、但有別的同 uid 程序 argv 裡寫著這個 id」的情況會被 reap 並印 `REAPED`（round 10 實測；同 uid 在模型外，揭露不防禦；別的 uid 也能以檔名造成，見 §6）。
- exit 1（不發訊號、不刪東西）：`invalid run id`（格式錯）；`unknown run id`（**沒有目錄且** `ps` 文字裡沒有程序帶此 id——S9-1 的孤兒只靠後者找到，所以「有程序沒目錄」不是 unknown）；`cannot enumerate processes (ps failed)`（無身分來源，見上）。與 `--detach`／`--poll`／`--abort` 互斥（同時給 → exit 1）。
- stdout 只有兩種成功 token：`REAPED <path>`、`REAPED`；操作性失敗（exit 2）兩種：`FAILED worker did not terminate`、`FAILED could not remove run dir <dir>; output kept at <path>`（無輸出時無分號後段）。**封閉列舉，不得依性質相似類推**；由 `test/lint-contract-enumerations.sh` 對 `bin/codex-call` 的 `print` 字面逐節核對。

## 3. Run id 與狀態目錄

- id：`^[A-Za-z0-9]{32}$`，由 CSPRNG 產生——不可猜，但不是秘密：執行期間別的 uid 經 argv 讀得到（§6 的跨 uid 列，#77）。**`--poll` / `--abort` / `--force-reap` 只接受 id，不接受路徑。**
- base：`$HOME/.cache/codex-call/runs/`（`0700`）。run 目錄 `<base>/<id>/`（`0700`）含 `meta.json`、`prompt.txt`、`lock`、`claim`、`worker.log`（皆由 `--detach` 在 spawn worker 之前建立），`status`（worker 在同一程序寫入），以及 `reported`（finalizer 在印出終態**之前**落地，§2 性質 (2)）。round 9 Stage B 之後**只有這一個目錄名**——沒有 `.done`、沒有 `.claimed`（兩者已移除，失敗史見 §2「為什麼不是前三種設計」）。預設輸出檔在 base 下與 run 目錄並列：`<base>/<id>.out.md`。
- **base 硬化**（每次 `--detach`）：`~/.cache/codex-call` 與 `runs` 兩層各自 `lstat`——必須是真目錄（拒 symlink）、owner 必須是當前 uid、權限修正為 `0700`（`createDirectory` 不會修正預先存在的 0755，實測），**`chmod` 失敗也是失敗**（round 4 S2：原本被吞掉，「強制」曾是 best-effort）。任一不符 → detach 同步失敗。硬化**先驗上層再建 `runs/`**，拒絕前不在不受信目標下建任何東西（S4）。硬化只涵蓋這兩層：`~/.cache` 本身（含它是 symlink 到另一顆磁碟這種合法配置）屬 §6 第二列「caller 環境完整性」，run 樹會落在其目標且不受本工具的權限承諾涵蓋（S3）。
- 為什麼不收路徑：round 2 verify（PR #47）證明「接受任意目錄 + 檔案存在性檢查」等於任意 PID kill / `rm -rf` 原語。id 只能解析到 HOME 之下的 0700 目錄，跨使用者偽造面消失。

## 4. 生存與身分（為什麼 PID 重用不會誤殺）

- worker 對 `<run>/lock` 持有 **`fcntl(F_SETLK)` POSIX record lock**，直到程序結束（含被 kill）。
- `--poll` / `--abort` 用 **`F_GETLK`** 判斷：`F_UNLCK` = 已結束；否則 `l_pid` 是**查詢當下**持鎖的程序。
- **run 目錄的回收**：`--detach` 每次啟動前掃 base，刪除超過 24 h **且無人持鎖、lock 檔可信、claim 鎖無人持有且可判定**的 `<id>`／`<id>.out.md`（依 mtime＝最後寫入；round 9 Stage B 取消 rename 之後只有一個目錄名、一個時鐘——round 5 L6 的 max(mtime, ctime) 是 rename 只更新 ctime 逼出來的，已隨 rename 一起移除）。`--abort` 是**盡力而為**的早停路徑（engine step 4 要求 agent 早停時先 abort），agent 被硬殺時不可用，所以 GC 仍是最後防線；被放棄的 run（含 `prompt.txt`，即 artifact 與 context 的完整副本）要到滿 24 h 之後的下一次 `--detach` 才會清掉；之後沒有人再 `--detach`，或它的 lock／claim 不可判定，就一直留著。 GC **不碰**任何 `claim` 鎖被持有的 run（有人正在 finalize），並且是 id 印出之後**唯一**自動在 claim 之外刪除 run 的路徑（§2 性質 (3) 的例外；`--force-reap` 是人明確下達的第二個，見 §2）；隱藏旗標 `--_selftest-gc-age` 生效時**只掃 meta 含 `selftest_sleep` 的 run**（round 6 RC5：它曾掃掉同 base 的正式 run 與已交付的輸出）。掃到沒有 `reported` 的 run 會在 stderr 記一行——有 `status` 的寫「finished but was never reported」，沒有 `status` 的寫「never finished」（worker 被殺或機器關機，#52）——id 只印前 8 個字（讀這段輸出的人要認的是 stdout 上那個新的 id），行尾附上它的花費（`spent …`，§2 `--poll` 一節；印在那一次 `--detach` 的 stderr，不是被放棄的那一次呼叫；#52）——round 10 S9-3：那可能是「跑完了沒人來 poll」也可能是「claimer 在 `reported` 落地前死了」，Stage B 之後兩者分不出來，「finished」那一句不再宣稱後者（round 9 的「its claimer died first」對前者是捏造）。

- **標記狀態也有三個答案（round 9 A2）**：`held`（`F_GETLK` 明確回報持鎖者）／`unheld`（檔案在而沒有人持鎖，或 ENOENT）／`untrusted`（完整性四檢查任一不符，或 `F_GETLK` 本身失敗）。GC 只在 `unheld` 時掃除；**`untrusted` 不刪、記錄一行**——與本節對 lock 檔 `.untrusted` 的處置同一紀律（R4-S1：「沒有鎖檔」「不信任鎖檔」「持鎖中」是三個答案，把第二個摺進第一個會讓完整性失敗看起來像已結束的 run）。round 8 曾把它摺成兩答案且方向正好相反：同 uid 對標記 `ln` 一個 hard link（nlink 2）就讓 GC 印出「claimer died first」並**掃掉一個 claimer 全程存活的 `.done`**（round 8 DA §3 實測）；**非對抗入口**是 `F_GETLK` 在 NFS／SMB 掛載的 `$HOME` 上回 `ENOLCK`／`EIO`，不需要任何攻擊者。靜默刪掉一個活的 claim 會讓已付費的結果永久消失，比留下一個看得見的殘留嚴重——所以這裡選擇留下，並在 §9 列出人工清理。
  `--poll`／`--abort` 發訊號的對象永遠是 `F_GETLK` 回報的 pid，**不從任何檔案讀 pid**（`--force-reap` 相反，它用 `ps`、從不用 `F_GETLK` 的 pid，見 §2；`--detach` 的 readiness 逾時直接送給自己的子程序）——這消滅了「讀到陳舊 pid 檔」這一類誤殺。
- **誠實邊界（PID 重用）**：`F_GETLK` 與 `kill()` 之間仍有微秒級 TOCTOU——持鎖者可能在查詢後、訊號前退出，且該 pid 理論上可被回收。本工具的緩解是**每次發訊號前都重新查詢持鎖者**（`killHolder`），把視窗縮到單一系統呼叫之間；macOS 沒有 pidfd 一類可把查詢與訊號原子綁定的原語，所以這不是「不可能」，是「機率極低且已縮到最小」。
- 實測（macOS 26）：`flock()` 鎖在 `F_GETLK` 下 `l_pid = -1`（BSD 行為），**不可用**；`fcntl` record lock 回報真實 pid。這是選 `fcntl` 的唯一理由。
- 誠實邊界：`fcntl` 鎖在程序關閉**任何**指向該檔的 fd 時釋放。worker 只開一次且不關閉；不得在 worker 內對 `lock` 另開 fd。
- **lock 檔完整性**：`<run>/lock` 以 `O_NOFOLLOW` 開啟，並 `fstat` 驗證它是一般檔案、`st_nlink == 1`、owner 是當前 uid。任一不符、**或根本無法檢查**（`lstat`／`open`／`F_GETLK` 因 EACCES、ELOOP、EIO 等失敗——round 5 L4：這是「無法判斷」，不是「沒有 lock 檔」，只有 ENOENT 才算沒有）→ `--poll`／`--abort`／`--poll --wait` **exit 1、不發訊號、run 原地保留**，訊息附原因（不判為終止、不清除——round 4 S1 實測原本把它當「已結束」刪掉 run，把活的 worker 孤兒化，是 lifecycle 的 fail-open）；GC 也跳過它。這三個檢查**排除的是 symlink、hard link 與非一般檔案**，它們**不**建立「這是我們建立的 inode」：`rename()` 保留 inode，把 victim 正持鎖的檔案**搬**進 `<run>/lock` 可讓三個檢查全過，abort 會殺掉它（實測，bats 鎖住這個宣告的邊界）。對**同 uid** 而言，在「寫得到 base」這個前提下沒有任何檢查能成立——`meta.json` 與 `lock` 同在一個可寫目錄。**跨 uid** 則不是直接取得這個前提：HOME 注入控制的是 base **之上**的祖先目錄，而 `hardenBase`（`bin/codex-call`）在每次 `--detach` 對 `~/.cache/codex-call` 與 `runs` 兩層各自 `lstat`，要求真目錄、owner 等於當前 uid、`0700`，否則拒絕——「讓 base 直接落在攻擊者自己的目錄」會被這道 owner 檢查擋下，`lock`／`claim` 的 owner 與 `st_nlink == 1` 檢查（`openTrusted`）也讓攻擊者造不出受害者擁有的這兩個檔，所以在這條路線上檢查**有**約束力。真正通到「寫得到 base」的是路徑重解析的 TOCTOU：硬化只在 `--detach` 時做一次，而 `runDir(id)`（經 `runsBase()` 從 `$HOME` 串出字串路徑）在之後每一次存取都重新解析，控制祖先目錄者可在檢查之後以 rename 換掉其下的路徑（security lens 讀碼推得，未以兩個 uid 實測）。同 uid 與這條跨 uid 路線都**不在本工具的防禦範圍內**：§6 第二列列出寫得到 base 者能做什麼、不宣稱防禦其中任何一項（第 (5) 項引用的「#54 的 HOME 注入情境」即指後者）。這三個檢查買到的是消掉最便宜的兩種變體，與一行誠實。
- **worker 不可重放（已完成的 run）**：run 已有 `status` 時，第二個 `--_worker` 直接退出，不重跑 HTTP、不覆寫 status。未完成（無 status）且無人持鎖的 run **可以**被第二個 `--_worker` 接手——那是隱藏旗標，只有同 uid 能碰到（Codex round 4 #13）。

## 5. 期限與清理

- worker **自己**強制 `--max-time`（URLSession timeout + semaphore，既有機制；從送出主請求開始算，在那之前等鎖與更新 token 的時間不算在內，見 §9），到期寫 status token **`TIMEOUT`**（其餘失敗寫 `<錯誤代碼> <message>`，代碼是 HTTP 狀態碼或 NSError 的 code，不是任何程序的 exit code；成功寫 `0`）。逾時的判定依 **(domain, code)**：`codex-call/408`（semaphore 兜底，`max-time + 5 s`）與 `NSURLErrorDomain/-1001`（URLSession 自己的 timer，設在 `max-time`，**比兜底早 5 s、是主要路徑**）都寫 `TIMEOUT`，不論逾時時有沒有收到回應標頭（#89 之前，沒收到標頭的逾時寫成 `0 HTTP 0: (no body)`，poll 回 `FAILED`）。round 4 L1：只認 408 讓主要路徑寫成 `FAILED -1001`——與 round 3 L3 同型（拿 code 數字當分類鍵），換了一端。poll 比對的是**整個 token**，不是數字前綴——round 3 L3：`NSError code 3`（auth.json 缺 tokens）曾被誤判成可重試的逾時。
- poll 端另有兜底：持鎖超過 `max-time + grace`（grace 取自 meta，預設 60 s）⇒ 先 claim，再 SIGTERM → 2 s → SIGKILL（`killHolder`，`bin/codex-call`；`killHolderConverged` 至多兩輪，見 §2 的 `TIMEOUT` 列）。兩者的期限都取自 `meta.json`（worker 在拿鎖後讀一次 `max_time`；poll 每次呼叫讀 `started_at`／`max_time`／`grace`）——沒有另一個 deadline 檔，但 `meta.json` 本身寫得到 base 者就能改寫（§6 第 (5) 項）。本 bullet 保證的只有**損毀**：meta 不可解析，或 `started_at`／`max_time` 缺失或型別錯時，poll **fail-closed**（視為逾時，kill + TIMEOUT），不會退化成無限 RUNNING（`grace` 缺失或型別錯則退回 60 s）。值合法但由攻擊者選定的期限**不在此保證內**，§6 第 (5) 項的期限面列了它的兩種結果：提早 kill、推遠期限而回 `RUNNING`。
- **finalize 的所有權不看年齡**：下一次 `--poll`／`--abort` 能拿到 `<id>/claim` 的 fcntl 寫鎖就是 finalizer，拿不到就是有人正在 finalize（`--poll` exit 1、`--abort` exit 0——後者的後置條件由對方成立，見 §2 的 `--abort` 表；訊息明說「concurrent」。round 10 這裡對兩者都寫 exit 1，Codex 抓到）。沒有接手分支、沒有第二個目錄名、沒有第二個時鐘（round 9 Stage B）。round 5 的「claim 超過 60 s（ctime）才可接手」與「claim → 清理只需毫秒、門檻不會誤傷活的 claim」在 round 6 被推翻：abort 先 claim 但 kill 未收斂會留下 worker 仍活的 run（RC2），而慢但活著的 finalizer 會被 60 s 後的第三者搶走（R6-3）；round 6–8 的 `.done` 中繼目錄與 `.claimed` 標記已於 round 9 取消（失敗史見 §2「為什麼不是前三種設計」）。run 內 worker 仍持鎖 → poll 回 `RUNNING`（未逾時）或走逾時兜底（先 claim 再 kill）——它不是殘留。
- `status` 由 worker 在**同一程序**寫入；寫失敗 ⇒ 無 status ⇒ poll 回 FAILED。沒有「半截輸出 + 非零退出被當成功」的路徑：DONE 要求 status 為 `0` **且**輸出檔非空——「非空」是對 meta 裡的 `output` 路徑取 `attributesOfItem` 的 size，不跟 symlink，**懸空 symlink 也算非空**（實測）；那個路徑本身可被改寫，見 §6 第 (5) 項的回報面。

## 6. 威脅模型

以下是**封閉列舉的三列**（同 uid／caller 環境完整性／跨 uid），**不得依性質相似類推第四列**。round 3 security 的 H1（hard-link lock）從「同 uid」與「跨 uid」之間的縫掉出去，因為第二列當時不存在。（下方的 prompt-injection 段落**不是**第四列，是對緩解措施的說明——round 4 R4-4 指出原本的排版讓讀者數成四列。）

- **同一 uid 的攻擊者在模型之外。** base 是 `0700`，同 uid 本來就能 kill 你的任何程序。
- 硬化（§3）與 lock 完整性（§4）**不建立**針對「寫得到 base」的安全邊界。它們買到的是消掉最便宜的兩種 lock 檔變體與一行誠實。**寫得到 base 者可以，封閉列舉六項：** (1) 殺掉本工具的 worker（直接 kill——同 uid 本來就能）；注意把 victim 持鎖的檔案 `rename` 進 `<run>/lock` 的效果是**相反**的：`--abort` 對 `F_GETLK` 回報的 pid 送訊號，殺的是 **victim**、worker 反而活成孤兒、run 被刪、印 `ABORTED` exit 0（round 10 實測）——那落在第 (6) 項，不是這裡（round 10 把它寫在 (1) 底下，歸因反了）；(2) 刪掉 base 下的任何 run 與預設輸出；(3) `touch <run>/reported`——讓一個已付費的成功結果被下一個 caller 只清不報，caller 得到 exit 1（round 7 Q3）；(4) 把 `<run>/claim` 換成 symlink／FIFO／目錄／hard link 或直接 `rm`——讓 claim `.failed`（run 原地保留、需人工清理），**或**讓 GC 誤判（round 9 A2 之後 GC 對不可判定一律不刪，所以這一項的傷害從「掃掉正在被 finalize 的 run」降為「留下需人工清理的殘留」）；(5) 改寫 `meta.json` 的**任何欄位**或 `prompt.txt`，**或寫入 `<run>/status`、預設輸出檔 `<base>/<id>.out.md`、`<run>/worker.log`**（後三者不需要動前兩者，見本項末的「status 與預設輸出檔」〔#70〕與「worker.log」〔#112〕）——前兩個檔**沒有完整性驗證，內容最多只驗型別、不驗值**（例外是 `auth` 與 `json_schema`，worker 會檢查值，見送出面）：§4 的 `O_NOFOLLOW`＋`fstat` 只套在 `lock`／`claim`；`meta.json` 只要能解析成 JSON 物件就收（`readMeta`），欄位只做 `as?` 型別轉換、不查範圍，型別不符的欄位多半退回預設值；型別轉換經 Foundation 的 NSNumber bridging，**兩個方向都成立**：JSON 布林與整數值的浮點數會被 `as? Int` 當成整數接受（`true`→`1`、`1.0`→`1`），反過來 `1` 與 `1.0` 會被 `as? Bool` 當成 `true`、`0` 當成 `false`，而 `2`、`1.5`、`"1"` 轉 `Bool` 得 nil——所以數值欄位收布林，布林欄位（`default_output`、`selftest_fail`、`selftest_ignore_term`、`selftest_usage`）收 `1`／`1.0`（Darwin；實測（verify 第三輪，三個 lens 各以 swift））；有的效果連型別都不看、只看 key 在不在（GC 範圍，見測試鉤子面）；`prompt.txt` 以一般路徑讀取（symlink 照跟）；這兩個檔與 `status` 只收一般檔，FIFO 或裝置當作讀不到，不會卡住：`meta.json` 讀不到等同損毀，worker 還活著時下一次 `--poll` 終止它、印 `TIMEOUT`（帶 `--wait N` 時先等滿 N 秒），`--abort` 照常終止它、印 `ABORTED`；worker 已經結束時，成功的 run 也印 `FAILED output missing or empty`。`status` 讀不到等同缺失，worker 結束後的 `--poll` 印 `FAILED status missing`。這兩種 `FAILED` 都連已付費的預設輸出一起刪掉（以上都在 Linux 上實際執行過；效果落在第 (1)、(2) 項之內）。本工具從 meta 讀的欄位共十七個——`output`、`default_output`、`max_time`、`started_at`、`grace`、`model`、`effort`、`service_tier`、`service_tier_served`、`auth`、`instructions`、`json_schema`、`selftest_prelock`、`selftest_sleep`、`selftest_fail`、`selftest_ignore_term`、`selftest_usage`（欄位名與個數由 `test/lint-contract-enumerations.sh` 的檢查 F 核對：它從 `bin/codex-call` 機械抽出全部 meta 讀取點，code 多讀或少讀一個欄位而這一句沒跟著改，lint 就失敗〔#71；在此之前這個數字是手動清點〕。lint 守的只有這份清單與個數，下面逐欄的效果仍是人寫的）——逐欄的效果如下（#54 對 `bin/codex-call` 逐行核對；標「讀碼推得」者未實際執行）。**時序**——欄位分兩類。worker 端的欄位是快照：worker 在拿鎖**之前**讀一次 meta（只取 `selftest_prelock`）、拿鎖**之後**再讀一次（其餘欄位），之後不再讀任何欄位（帶 `--service-tier` 的 run 在回覆結束時會把整份檔讀回、加上 `service_tier_served` 再寫回，#111；期間被改寫的其他欄位照改寫後的樣子寫回）；不走 `selftest_sleep` 路徑時再讀 `prompt.txt` 一次。所以送出面、回流、寫入面、測試鉤子面與 worker 自己的 `max_time`，要在 `--detach` 寫完這兩個檔之後、worker 讀到之前改寫（這個視窗含 swift 啟動；`doDetach` 註解實測 spawn 後 0.6–1.0 s 才拿到鎖）：對只能寫檔的跨 uid 寫入者，這是競態、不是不可達；**同 uid** 者可以縮小它、但不能消除它——在 worker 讀到目標欄位之前取得它的 PID 並送 `SIGSTOP`，本身仍是有時限的競態：目標是 `selftest_prelock`（拿鎖前讀，`runWorker`）就得在拿鎖前停住，還得在 `--detach` 的 20 s readiness 視窗內 `SIGCONT`，否則 detach 終止 worker 並清掉 run；其餘欄位在拿鎖之後才讀，在拿鎖之後、讀 meta 之前停住則 detach 已返回、20 s 上限不適用，但拿鎖與讀 meta 之間只隔幾個系統呼叫，窗口更窄；**若能在 worker 讀到該欄位前將其停住，停住期間的改寫是確定性的**（同 uid 本來就能對你的任何程序送訊號，見本節第一列；讀碼推得）。poll 端的欄位——期限用的 `started_at`／`max_time`／`grace`、回報用的 `output`、花費行用的 `started_at`／`model`／`effort`（#52：非 `DONE` 的終態才用，改寫它們只能偽造那一行；數字用不會溢位的算術，算不出來就是 `unknown`）、`service_tier` 與 `service_tier_served`（只決定 `DONE` 時 stderr 的 service tier 行，改寫它們只能偽造那一行，而且只剩英數與 `_.-`，#111）、清理用的 `default_output`——`--poll` 每次呼叫在開始時重讀一次（帶 `--wait` 時，等待途中的改寫要到下一次呼叫才生效；例外是 `service_tier` 與 `service_tier_served`：回報 `DONE` 之前會再讀一次 meta，等待途中的改寫在同一次呼叫就生效），run 存在的整段期間都可達（`--abort` 也讀一次，只用 `default_output` 與花費行的三個欄位）。**送出面**——`prompt.txt`＋`instructions`＋`model`／`effort`／`service_tier`（未知的 tier 值原樣送出）讓 worker **用受害者的 ChatGPT OAuth 送出攻擊者寫的 prompt 與 system instructions**，即**配額竊取＋任意生成**；把 `auth` 改成 `api-key` 則是**用 worker 環境裡的 API key** 送出（#112：只有 worker 的環境本來就帶著 key 時才成立，費用記在那把 key 的帳上）；反過來，把 `api-key` 改成 `chatgpt` 或把 `auth` 整欄刪掉，worker 就改讀 `~/.codex/auth.json`、用受害者的 ChatGPT OAuth 把 prompt 送到 `chatgpt.com`——扣用量的帳號與收到內容的服務都不是 caller 選的那一個，而且沒有任何訊息說明換了路（刪掉與改掉兩種都實際執行過：在沒有網路、沒有 `auth.json` 的環境，兩者都停在讀那個檔）；`json_schema`（#92）決定回應的格式：刪掉它，caller 就會拿自由文字去當 JSON 剖析，換掉它則連欄位都由攻擊者選——這兩個欄位的值不合法時（`auth` 不是 `chatgpt`／`api-key`、`json_schema` 不是 JSON 物件的字串），worker 不發請求、寫 status `1 …` → poll 印 `FAILED`；`max_time` 同時是 worker 的 URLSession timeout 與 semaphore 兜底，所以單一請求能燒多久也由攻擊者決定；`prompt.txt` 換成 symlink，worker 就把受害者讀得到的那個檔的內容送給 Codex。**回流**——送出面只是一半：同一個攻擊者也控制 `instructions`（例如「逐字複述輸入」）與 `output`，而 worker 用 `write(toFile:atomically:)` 寫到**新路徑**的檔在 umask 022 下是 `0644`（security lens 實測；寫到既有檔則沿用原本的 mode，見寫入面），所以受害者讀得到的任意檔**可以被讀回來**——`prompt.txt` 指向它、`output` 指向攻擊者讀得到的位置。最直接的目標是 `~/.codex/auth.json`：`AUTH_FILE` 取自 `homeDirectoryForCurrentUser`（security lens 實測不隨 `$HOME`），而 base（`runsBase()`）取自 `$HOME`——在 #54 引用的 HOME 注入情境下，base 被攻擊者影響、憑證仍在受害者真正的家目錄。這是**憑證外洩**（`auth.json` 含 refresh token），不只是配額竊取；經 Codex 這條通道，它是否發生**取決於模型是否照 instructions 逐字複述**，本工具沒有任何一層阻止或偵測它；回報面另有一條**不經 Codex** 的讀出通道——它不靠 Codex 照做，靠的是照 `DONE <path>` 讀檔的 caller（見下）。**寫入面**——`output` 是 worker 寫結果的路徑：一般路徑寫 Codex 的回應，`selftest_sleep` 路徑不發 HTTP、寫固定內容 `SELFTEST`；兩者都以受害者身分經 Foundation 的 `write(toFile:atomically: true)`，也就是先寫暫存檔再 rename 到該路徑。rename **取代該路徑上原有的東西，並沿用原本的 mode**（協調者以 swift 實測，umask 022）：寫到新路徑得 `0644`；寫到既有的 `0600` 檔，寫完仍是 `0600`、inode 換新、內容整個被取代；寫到 symlink——不論懸空、或指向既有的 `0600` 檔——被換掉的是 symlink 本身，換成 `0755` 的一般檔，目標檔不受影響（寫入從不經過 symlink；協調者與 verify 第三輪以 swift 實測）。所以既有檔**並不因此安全**——它不是被原地寫入，而是被整個換掉。實際寫得到哪裡取決於受害者對該路徑所在目錄的權限與 Foundation 的暫存檔處理，**不等於**「受害者有權寫入的任意檔」（DA 實測兩個方向都有例外；本契約不列舉其邊界）。兩個後果：（a）經 `selftest_sleep` 路徑，把受害者可寫目錄裡的檔（邊界見上句）換成 `SELFTEST`——不依賴模型，但仍受上面的時序限制（跨 uid 是競態）——例如 `~/.codex/auth.json`，毀掉受害者的 Codex 登入；（b）經 HTTP 路徑，用 `instructions` 引導內容（取決於模型是否照做），**以受害者身分植入持久化**——例如 `~/.ssh/authorized_keys`（沿用 `0600`，sshd 會接受）、shell rc、hook——但新路徑以 `0644` 寫出、不可執行，所以「可執行的 hook」只在該檔已存在且可執行（沿用原 mode）、或目前是 symlink（換成 `0755`）時才成立。在 HOME 注入的跨 uid 情境下，（b）就是**以受害者身分執行程式碼**，比送出面的配額竊取與回流的憑證外洩更重。**回報面**——`--poll` 印 `DONE <output>` 的條件只有兩個：`<run>/status` 去掉空白後等於 `0`，且對 `output` 取 `attributesOfItem` 得到的 size 大於 0。它不要求那個檔是 worker 寫的；`attributesOfItem` 不跟 symlink，量到的是 symlink 自己——**懸空 symlink 也會讓 poll 印 `DONE`**（實測）。直接照 `DONE <path>` 去讀檔的 caller 就會讀到那個路徑（round 8 DA §4.1 實測）。#76 之前 engine 的 codex leg 也是這樣，讀完還執行 `rm -f '<path>'`；**#76 起 engine 的席次不會讀、也不會刪 `DONE` 後面的別的路徑**：輪詢命令只放行指向本次 run 自己的預設輸出的 `DONE`，刪除命令只由 id 組出路徑（本節末 prompt-injection 段落）。**但那是比對路徑字串，不看檔案本身**：寫得到 base 者把本次 run 自己的 `<base>/<id>.out.md` 換成 symlink，字串仍然相等，席次照樣讀到它指向的檔（Linux 上實際執行過；連 `meta.json` 都不必動）。刪除時刪的是 symlink，目標檔還在——所以這種情況下刪除擋住了，讀取沒有。本項以下說的是**沒有做這層比對的 caller**。poll 每次都重讀 meta，所以 run 存在的整段期間，改寫 `output` 都會改變 `DONE` 後面印的路徑——但改寫 `output` 不能讓 `status` 不是 `0` 的 run 印出 `DONE`：`terminalFromStatus`只在 status 等於 `0` 時印 `DONE`，這取決於 `<run>/status` 的內容——沒有人動它時是 run 本身的結果（正常 run 多半如此，但光改寫 `output` 不保證；status 不是 `0` 時印 `FAILED`／`TIMEOUT`，`output` 的路徑不外露），而 status 本身也是寫得到 base 者寫得到的檔，所以這個條件並不在寫入者的控制之外（見「status 與預設輸出檔」）。反過來，把 `output` 改成不存在的路徑，成功的 run 就變成 `FAILED output missing or empty`，已付費的預設輸出也跟著被刪（Linux 上實際執行過；效果落在第 (2) 項之內）。在這個前提下，**同 uid**（直接寫得進 run 目錄）只要改寫 `output`；**跨 uid** 另有前提——寫入者造不出受害者擁有、`st_nlink == 1` 的 `lock`／`claim`（`openTrusted`），所以要讓 poll 走到印 `DONE` 那一步，得靠 §4 的祖先目錄 rename TOCTOU，讓 `lock`／`claim` 的檢查打在受害者真正的 run 目錄、`meta.json` 的讀取打在攻擊者的目錄（DA 讀碼推得）。所以結果是：前提成立時，照 `DONE <path>` 讀檔、讀完再刪的 caller 會**把受害者讀得到、刪得掉的檔讀進來，再刪掉它**——例如 `~/.codex/auth.json`（`AUTH_FILE` 不隨 `$HOME`，見回流；DA 亦實測）。這條通道**不經 Codex**（不依賴 Codex 是否照 instructions 做）；caller 是 agent 時，它依賴 agent 照指示做、以及 caller 的權限設定（預設權限下 `rm -f` 會先跳出確認）；本工具只印出路徑。讀進 agent context 的內容會隨之進入之後的模型請求與 session transcript；engine 要求席次的 agent 把 Codex 回報的 issue 忠實寫進 finding body，而 IDD verify 會把 findings 貼成 PR comment——後者取決於模型怎麼轉述，但對第三方更可見。連同送出面，攻擊者自撰的文字會被當成「Codex 的審閱」交給 wrapper agent（round 10 S10-4，#54）。**期限面**——`started_at`／`max_time`／`grace` 是 poll 逾時兜底的全部輸入，只在 worker 持鎖時用到，結果有兩種：（a）值合法但選成已過期 → poll 對活的 worker 提早 claim、kill 並印 `TIMEOUT`（kill 之後 `status` 已經存在就以它為準：寫入者先放好 `status`＝`0` 與預設輸出、再把期限改成已過期，得到的就是 `DONE`，不必送任何訊號；Linux 上實際執行過）；（b）把期限推遠 → poll 回 `RUNNING`，但 worker 拿鎖時讀到的 `max_time` 仍會終止它，所以在上面的時序視窗內改寫 worker 端的 `max_time`（或加上 `selftest_sleep`，該路徑完全不經 `max_time`）是「一直」回 `RUNNING` 的**必要條件、不是充分條件**——worker 自己的 run 也不能因其他原因結束（例如 HTTP 請求正常完成、`selftest_sleep` 睡完）。型別合法的極端值（例如 `max_time` 接近 `Int.max`、`started_at` 夠負）落在這兩種裡：期限以浮點數比較，worker 端的 semaphore 期限另有上限，都不會溢位（以前會讓每一次 `--poll` 當掉、stdout 沒有 token；直接給 `--max-time` 極大的值也一樣）。§5 的 fail-closed 只擋「meta 不可解析，或 `started_at`／`max_time` 缺失或型別錯」，不擋這兩種。**測試鉤子面**——五個 `selftest_*` 在 worker 端是從 meta 讀、不是從旗標讀（旗標只決定 `--detach` 寫不寫進 meta），時序同 worker 端欄位：`selftest_prelock`（拿鎖前讀，只在值為正整數時生效）讓 worker 拿鎖前睡該秒數，超過 `--detach` 的 20 s readiness 視窗時 detach 終止 worker、清掉 run 並失敗，值超過 `UInt32` 上限則 trap（讀碼推得）；`selftest_sleep`（值能轉成 `Int` 就生效——含 JSON 布林與整數值的浮點數，見上；負值當 0）讓一個正式 run 不發 HTTP、睡該秒數（期間不受 `max_time` 約束）、再把 `SELFTEST` 寫進 `output` 並寫 status `0` → poll 印 `DONE`，值超過 `UInt32` 上限同樣 trap（讀碼推得），另外讓該 run 落入 `--_selftest-gc-age` 的覆寫範圍——這個效果只看 key 在不在、不看型別（GC 的判斷是 `readMeta(...)?["selftest_sleep"] != nil`），連 worker 不會當成整數的值也算（任何帶該旗標的 `--detach` 的 GC 都可能掃掉它，效果不超出第 2 項；這一點不受上面的時序限制——GC 每次掃描都重讀 meta）；`selftest_fail` **只在 `selftest_sleep` 生效時**才讀，睡完寫 status `9 selftest failure`、不寫 `output` → poll 印 `FAILED 9 selftest failure`，把正式 run 換成一個不發 HTTP 的失敗；`selftest_ignore_term` **只在 `selftest_sleep` 生效時**才讀，讓 worker 對 SIGTERM 裝 handler（touch `<run>/term-seen`）並睡回剩餘秒數——poll／abort 在 SIGTERM 後 2 s 升級成 SIGKILL，所以它只延後終止、不讓 worker 逃過終止；`selftest_usage` **只在 `selftest_sleep` 生效時**才讀，讓 worker 在 worker.log 寫一行固定數字的用量，`--poll` 印 `DONE` 時與 `--force-reap` 清掉 run 之前會在 stderr 重複它（#112），`FAILED`／`TIMEOUT`／`ABORTED` 的花費行也會用它（#52）。**`default_output`**——只決定可推導的 `<base>/<id>.out.md` 在非 `DONE` 終態刪不刪（`removeDefaultOutput`：meta 可讀而值經 `as? Bool` 不得 `true`——含 `false`、`0`、缺失、`2`／`1.5`／`"1"` 這類轉不成 `Bool` 的值——就不刪；`1`／`1.0` 經 NSNumber bridging 等於 `true`，**會刪**（實測，見上）；只 unlink 一般檔），刪除路徑從不取自 meta（round 5 S2）。改成 `true`（或 `1`／`1.0`）的效果（多刪 base 下這個檔）落在第 2 項之內；改成 `false`（或上述不得 `true` 的值）則讓預設輸出在非 `DONE` 終態留著不刪、直到 24 h GC——是殘留，不是刪除。**status 與預設輸出檔**（#70；本段各點皆**讀碼推得**、未實際執行）——偽造一個結果**不需要動 `meta.json` 或 `prompt.txt`**：`<run>/status` 與預設輸出檔 `<base>/<id>.out.md` 都在 base 之下，前提成立時同樣寫得到，而本工具對兩者都沒有完整性驗證。`terminalFromStatus`以 `readRunFile` 讀 `<run>/status`（只收一般檔；symlink 照跟，不經 `openTrusted`、不查 owner、不設長度上限），去掉頭尾空白後分四種：恰為 `0` 且 `output` 量得非空 → `DONE <output>`；恰為 `0` 而輸出不存在或為空 → `FAILED output missing or empty`；等於 `TIMEOUT` 或以 `TIMEOUT ` 開頭 → `TIMEOUT`（後面的文字不印）；其餘任何內容 → `FAILED <內容>`。`--detach` 沒帶 `--output` 時，meta 裡的 `output` 就是 `<base>/<id>.out.md`（`doDetach`），所以把 status 寫成 `0`、再寫這個檔，`--poll` 就印 `DONE <base>/<id>.out.md`、exit 0，caller 讀到的是寫入者的文字——與回報面末句是同一個結果（自撰的文字被當成「Codex 的審閱」），但連 meta 都不必改。caller 自己給了 `--output` 時，那個路徑寫不寫得到不由本前提決定；寫不到時，status 仍可把終態改成 `FAILED`／`TIMEOUT`，或讓 poll 對一個 worker 沒寫過的既有非空檔印 `DONE`。**時序**——poll 只在 worker **未持鎖**時才讀 status（持鎖時印 `RUNNING`；唯一的例外是 poll 端的兜底 kill——期限已過或 meta 損毀——kill 之後 status 存在就以它為準，`doPoll`），而 worker 結束時以暫存檔＋rename 寫自己的 status（成功時連同輸出），會蓋掉先前放的。所以不動 `meta.json` 時，時機有三個：（a）**worker 結束之後、caller 的下一次 poll 之前**改寫——caller 正在 `--wait` 迴圈裡時這個窗口至多約 1 s（每秒重查），否則到下一次呼叫為止；只換輸出檔內容的話，窗口還延伸到 `DONE` 印出之後、agent 讀檔之前（poll 清掉的是 run 目錄，預設輸出檔留在 base，直到 agent 讀完刪掉或 24 h GC），那時連 status 都不必動；（b）**殺掉 worker 之後**寫——被 kill 的 worker 不寫 status，寫入者放的就是終態（同 uid 是確定性的；殺 worker 本身是第 (1) 項）；（c）**worker 啟動之前**寫——worker 看到 status 已存在就拒絕執行（`runWorker`：不拿鎖、不發 HTTP），而 `--detach` 的 readiness 把「status 存在」當成就緒（`doDetach`，先於持鎖檢查），照樣印出 id、exit 0，於是 caller 拿到的是一個**從未送出請求**的 run 的「終態」；這個窗口是 `--detach` 建好 run 目錄到 worker 檢查 status 之間（含 swift 啟動），寫入者還得先看到新的 run 目錄，是競態。把成功改成 `FAILED`／`TIMEOUT` 時，已付費的結果連同預設輸出一起被清掉（非 `DONE` 終態的 `removeDefaultOutput`），效果不超出第 (2)、第 (3) 項。**stdout 上的 status 文字沒有消毒**——`FAILED <內容>` 由 `print` 印在 **stdout**（exit 2），內容只去頭尾空白：內部換行、控制字元、bidi 字元原樣保留，長度不設上限（整個檔讀進來；不是合法 UTF-8 則當成 status 缺失，印 `FAILED status missing`）。所以把 status 寫成 `1 x`、換行、`DONE /任意路徑`，stdout 就多出一行長得像終態 token 的輸出——**不動 meta 也能讓寫入者選的路徑出現在 `DONE` 後面**。第一行仍是 `FAILED …`、exit code 仍是 2；第二行會不會被當成終態，取決於 caller 怎麼讀 stdout：engine 的 codex leg 用的輪詢命令把 `FAILED` 之後的每一行加上 `| ` 印出（#76），夾在原因裡的 `DONE` 不會被當成終態；逐行比對 `DONE ` 的其他 caller 則會，之後的讀取與刪除同回報面。`<run>/status` 換成 symlink 時，poll 把 **caller 讀得到的任意 UTF-8 檔的全文**印在 stdout 的 `FAILED ` 之後（內容恰為 `0`、或等於 `TIMEOUT`／以 `TIMEOUT ` 開頭者除外）——一條不經 Codex、也不需要 agent 再去讀檔的讀出通道：內容直接進 caller 的 stdout 與 agent 的 context，之後的去向同回報面；`reported` 落地時被 rename 的是 symlink 本身，目標檔不被改寫（同寫入面的 symlink 行為）。對照：stderr 上的 `worker.log` 尾段以 `O_NOFOLLOW` 開檔、去 C0／C1、去 bidi 與不可見字元、限 12 行／1200 bytes（`tailOfFile`；S7／S10），stdout 這一條都沒有。worker **自己**寫的 status 在寫入時有界（`statusToken`：錯誤訊息限 300 bytes／3 行、去掉看不見的字元，換行與 tab 保留，見 §1「後端文字怎麼印」），所以即使沒有人寫 base，`FAILED <reason>` 也可能多行（至多三行），其中可能含後端回應的文字（HTTP 錯誤 body、SSE error message）；poll 讀回時不再消毒，那個上限只對 worker 寫的 status 成立。`--force-reap` 不讀 status，但 `REAPED <path>` 同樣只要求 `<base>/<id>.out.md` 是非空的一般檔（`doForceReap`），不驗證內容是 worker 寫的。**worker.log**（#112；以 selftest 的 run 實際執行過）——`<run>/worker.log` 也沒有完整性驗證：`tailOfFile` 只擋 symlink 與非一般檔，不查 owner。改寫它的效果只到 stderr，不改變 stdout 的 token 與 exit code：（a）`--poll` 印 `DONE` 時與 `--force-reap` 清掉 run 之前重印用量行，`FAILED`／`TIMEOUT`／`ABORTED` 的花費行也引用它（#52）；都只收形狀完全符合用量行的一行，所以寫入者能放進去的是**一行偽造的用量**，也可以讓真的那一行消失；（b）`--poll` 印 `FAILED`／`TIMEOUT` 時（以及 `--detach` 的 readiness 失敗時）印的是整個尾段，所以能放進**至多 12 行、1200 bytes 的任意文字**（只去掉控制字元、bidi 與不可見字元），讀 stderr 的 agent 會讀到它。本工具**不防禦**以上任何一點；stdout 要不要消毒是 code 層的決定，本契約在這裡只揭露現狀。**這一項直接餵進本節末的 prompt-injection 鏈**，是本工具自己的「刪除面」（round 5 S2 已修——**只指本工具的 `removeDefaultOutput`**；caller 自己對 `DONE` 路徑做的刪除不在此列，見回報面）之外的「送出面」「回流」「寫入面」「回報面」「期限面」「測試鉤子面」「status 與預設輸出檔」與「worker.log」，同一句上界曾因此兩次為假（#54 是第三次補齊；#70 補上不必動 `meta.json`／`prompt.txt` 的那一條）；這一項的上界：在 HOME 注入的跨 uid 情境下（取得前提的路徑見 §4：路徑重解析 TOCTOU，讀碼推得），最重是經寫入面 (b) 的持久化**以受害者身分執行程式碼**，不只配額竊取與憑證外洩；(6) **讓工具對一個活著的 worker 印出終態並刪掉 run，或讓 `--abort` 永久無法止血**——`rm <run>/lock`、換成全新一般檔、或把 victim 持鎖的檔案 `rename` 進來（前兩者四項完整性檢查全過，第三者三檢查全過）→ `--poll` 印 `FAILED status missing` 並刪 run、`--abort` 印 `ABORTED` exit 0，worker 續跑成永久孤兒（S9-1）；`mkfifo <run>/lock` → `--abort` 在殺 worker 之前被拒：**stdout 無 token、stderr 一行 `cannot be trusted or inspected`**（S9-2；round 10 曾寫「無任何 stderr 行」，為假）。`meta.json` 或 `status` 換成 FIFO 不屬於這一項：命令不會停住，`--abort` 仍然終止得了 worker（見第 (5) 項）。round 9 security 指出這既不是第 1 項（殺自己的 worker）也不是第 2 項（刪自己的 run），是第六類傷害；逃生命令 `--force-reap <id>`（§2）。**以上六項為封閉列舉，不得依性質相似類推第七項。** 本工具**不宣稱防禦**其中任何一項；列出它們是為了讓 caller 知道「同 uid 在模型外」這句話具體換來的是什麼。
- 跨 uid：run 的狀態不在 `/tmp`（base 在 HOME）；id 不可猜（CSPRNG 32 字元），**但不是秘密**（下述）；poll 不收路徑。這三點擋的是**沒有**取得「寫得到 base」前提的跨 uid 攻擊者；經 HOME 注入加上 §4 的路徑重解析 TOCTOU 取得該前提者，落在上一列（封閉的六項），上界見其第 (5) 項——以受害者身分執行程式碼。**id 在執行期間經 argv 讀得到（#77）**：worker 的 argv 含 `--_worker <id>`，從啟動到結束都在；`--poll`／`--abort`／`--force-reap <id>` 在各自執行期間也一樣（呼叫它們的 shell 若把整條命令放在自己的 argv，也算）。別的 uid 用 `ps -axo user,args` 就看得到完整的 argv（security lens 在 macOS 上確認）。沒有上述前提的人拿到 id 動不到那個 run：base 是受害者擁有的 `0700` 目錄，別的 uid 進不去；他自己執行 `--poll <id>`，id 解析到的是他自己的 `$HOME`；他也不能直接對別的 uid 的程序送訊號。所以擋住跨 uid 的是 base 的 owner 與權限，不是「id 沒人知道」。**例外一項，借的是受害者自己的 `--force-reap <id>`**：它比對的是 `ps` 印出的文字（§2），所以讀到 id 的人只要在共用目錄放一個檔名含 ` --_worker <id>` 的檔，受害者以那個檔名為參數的程序（例如 `tail -f <共用目錄>/*`）就會被當成 worker，在受害者執行 `--force-reap <id>` 時被終止。後果有兩項：（1）被終止的只會是受害者自己的程序，而且要他自己下這個命令、當時正好有這樣的程序在跑；（2）那個程序若會被迴圈或 supervisor 重新啟動，每次都再被當成 worker，這個命令就一直回 `FAILED worker did not terminate`、run 清不掉，雖然真正的 worker 已經停了——先停掉那個程序或刪掉那個檔再試（以兩個 uid 在 Linux 上跑同一段比對與送訊號的程式實測；macOS 沒有實測）。`--poll`／`--abort` 的訊號對象取自 lock 的持有者（§4），與 argv 無關。**與 HOME 注入的組合**：控制祖先目錄的人要讓換上去的目錄樹對得上某一個 run，需要那個 run 的 id；`runs/` 是 `0700`，他列不出名字，argv 卻把它公開了。所以在那條路線上，「不可猜」不構成任何阻力；上界不變，仍是上一列第 (5) 項（讀碼推得，未以兩個 uid 實測）。不改成不經 argv 傳 id：三個命令在 argv 收 id 是 §8 的 STABLE 介面，只改 worker 一處，id 照樣讀得到；`--force-reap` 找 worker 靠的也正是它的 argv（§2）。**有三樣東西在 base 之外**（前兩樣是 engine 的 codex 席次，#45、#108）：（一）給 `--prompt-file` 的暫存檔在 `${TMPDIR:-/tmp}`，檔名隨機、權限 0600，內容是 artifact 與 context 的全文；平常由 `trap` 刪掉，啟動命令被 SIGKILL 時會留著，本工具的 GC 不管它（見 `references/scratch-directory.md`〈清不到的情形〉）。（二）`contextBlock` 的全文寫在啟動命令的字串裡，而執行它的 shell 是 `bash -c <整條命令>` 的形狀，所以啟動期間（通常幾秒）別的 uid 從 argv 就讀得到（Linux 上實際執行過；macOS 依 `ps` 的行為推得）。同機有別的使用者、內容不能給他們看時改用 `contextFile`，命令裡只有它的路徑。（三）直接當引數給的 PROMPT 與 `--instructions`：同步呼叫從頭到尾都在自己的 argv 裡，別的 uid 讀得到；`--detach` 只有啟動那一下，worker 的 argv 只有 id。內容不能給別人看時用 `--prompt-file` 或 stdin。

**prompt-injection 鏈（緩解說明，不屬於上面三列）**：artifact → Codex 輸出 → wrapper agent 讀取，是一條 **prompt-injection 鏈**。engine 的「strictly as DATA」與 `DATA_GUARD` 是對同一個 LLM 的自然語言指示，是**緩解、不是安全邊界**——本契約不宣稱已建立隔離。caller 端的硬性規則：poll 用的 id **只能**來自 `--detach` 的 tool output，不得來自任何檔案內容。engine 有**一個例外**（#103）：checkpoint 接回時，id 來自讀檔器印出的 `codex-run` 紀錄。讀檔器只驗格式，不驗那是不是本次審閱開的 run；保護靠 checkpoint 目錄的擁有者與權限檢查（`references/checkpoint-protocol.md`）。改得到 checkpoint 檔的人因此能決定席次去讀、讀完刪掉哪一個 run 的預設輸出；agent 可執行的命令面由 caller 的 tool 權限決定，本工具不擴大它。round 4 起 engine 的 codex leg 要求 agent 在讀取 Codex 輸出檔**之後**刪掉它，早停時執行 `--abort '<id>'`——這擴大的是 **engine 指示的動作面**，不是本工具的權限。**#76 起，`DONE` 印出的路徑不進 agent 的任何命令**：engine 不傳 `--output`，本次 run 的輸出就是 §3 的預設路徑，輪詢命令在 shell 裡只放行四種行：`RUNNING`、`TIMEOUT`、`FAILED` 開頭的行，以及整行與 `DONE $HOME/.cache/codex-call/runs/<id>.out.md` 字串相等的行（`$HOME` 原樣串接，與 `--detach` 寫進 meta 的字串同一個組法；`test/codex-call-detach.bats` 斷言的就是這個相等）。`FAILED` 那一行之後的每一行是原因的延續（worker 自己寫的訊息最多三行，被改寫過的 `status` 檔可以有任意多行），前面加上 `| ` 印出，所以夾在原因裡的 `DONE <path>` 不會被當成本工具的答案。其他的行（指向別的路徑的 `DONE`、前面多了空白的 `DONE`、不認得的行）一律改印 `PAI_CODEX_OUTPUT_MISMATCH`、不把那一行交給 agent（指 stdout；run 目錄刪不掉時，codex-call 自己的 stderr 警告仍會帶出那個路徑，它同樣是 DATA），席次不讀也不刪任何檔，把 cross-model 這一輪回報成未完成；刪除命令只由 id 組出同一個路徑，id 含英數以外的字元就拒絕。兩條命令的可變部分只有 `--detach` 印出的 id（輪詢另有次數，見 §2 `--poll`），除了上面的接回例外，agent 不得從任何檔案內容取 id（S5／S9）。這擋的是第 (5) 項的 `output` 被改寫之後「agent 讀進並刪掉攻擊者選定的檔」；第 (5) 項的其他部分不變：寫得到 base 者仍能改寫 `<base>/<id>.out.md` 本身的內容，或把它換成指向別的檔的 symlink（席次會讀到目標檔的內容，見回報面），那仍經本段的鏈交給 agent。seat 的 shell 沒有 `HOME`、或它與 codex-call 看到的 `HOME` 不同時，比對不會相等，這一輪回報成未完成（fail-closed，不是通過）。codex-call 印到 stderr 的一切（`FAILED` 原因、`worker.log` 尾段）同樣是 DATA（S7）；**stdout** 上 `FAILED` 之後的原因文字也是 DATA，而且沒有 stderr 那一側的消毒與上限（第二列第 (5) 項「status 與預設輸出檔」，#70）；engine 的輪詢命令只在後續的行前面加 `| `（#76），不改內容。

## 7. 隱藏旗標（internal，不在穩定性承諾內）

用錯時的狀態與其他參數相同：同步模式 exit `4`，`--detach`、`--_worker`、`--_selftest-reap` 與 run 命令 exit `1`。下面只寫「拒收」。

- `--_worker <id>`：由 `--detach` 呼叫。id 不合法或 run 不存在 → exit 1。
- `--_selftest-sleep N` / `--_selftest-fail` / `--_selftest-grace N` / `--_selftest-prelock-sleep N`：與 `--detach` 並用，worker 以 sleep + 寫檔取代 HTTP（測試 detach / lock / poll / abort 路徑，不發網路）；`prelock-sleep` 讓 worker 在拿鎖**之前**卡住（測 readiness 逾時路徑）。後三個與 `--_selftest-usage`、`--_selftest-ignore-term`、`--_selftest-gc-age` 都要和 `--_selftest-sleep` 一起給，否則拒收。
- `--_selftest-claim-age N`：**已於 round 7 移除**（接手不再有時間門檻，沒有東西可覆寫）；給了就拒收、零副作用。
- `--_selftest-ignore-term`：與 `--_selftest-sleep` 並用，selftest worker **活過** SIGTERM：安裝 handler，收到訊號時 touch `<run>/term-seen`（測試錨點，round 10）並把被中斷的 `sleep()` 睡回剩餘秒數直到期限（round 11）。這個前提由 `R11-HOOK` 斷言——round 10 換掉 `SIG_IGN` 時 `sleep()` 被 EINTR 提早返回、worker 0 秒內結束，4/91 個 case 綠的理由靜默變了而沒有任何測試發現。用途：測「kill 等待中 lock 變不可信不得視為已釋放」、「逾時瞬間 status 已落地」與 SIGKILL 升級輪。
- `--_selftest-gc-age N`：與 `--_selftest-sleep` 並用，覆寫 24 h 的 GC 門檻——**只對 meta 含 `selftest_sleep` 的 run 生效**（只看 key 在不在；round 6 RC5），沒帶 `--_selftest-sleep` 啟動的正式 run 不受影響——前提是它的 meta 沒被改寫：`selftest_sleep` 是從 meta 讀的，寫得到 base 者在正式 run 的 meta 加上它，該 run 就落入覆寫範圍（§6 第 (5) 項的測試鉤子面）。
- `--_selftest-reap SPEC`（#53）：以照劇本給的 `ps` 答案跑 `--force-reap` 的送訊號順序（`reapWorkers`），每一步印一行，exit `0`；不查、不等（正式路徑等 250 ms 的地方印 `wait`）、不對任何程序送訊號。`SPEC` 以 `;` 分隔，一格是一次 `ps` 的答案（pid 以 `,` 分隔、空＝沒有 worker 了、`x`＝`ps` 失敗），最後一格重複；第一格必須有 pid；整份先解析，任何一格寫錯（包括走不到的）→ exit `1`。
- `--_selftest-classify DOMAIN CODE`：印出該 NSError 會寫成的 status token，無副作用（測 catch 分支的 (domain, code) 分類）。
- **隱藏旗標同 uid 皆可達**：它們是測試鉤子不是安全邊界，契約 §6 第一列已把同 uid 排除。worker 端的 `selftest_*` 鉤子讀的是 `meta.json` 而不是旗標，所以寫得到 base 者不需要呼叫本工具就能對正式 run 開啟它們（§6 第 (5) 項的測試鉤子面）。
- `--selftest-error-extract`（#25，既有）。
- `--_selftest-payload`（#87）：同步模式專用。跑完參數解析、prompt 讀取與圖片驗證，把**將要送出**的
  request body 以 sorted-key JSON 印到 stdout、exit `0`；不讀 auth、不發 HTTP。與背景模式旗標並用 → 拒收，
  唯一例外是 `--_worker <id> --_selftest-payload`（#94）：worker 照常取鎖、從 `meta.json`＋`prompt.txt` 重建請求，
  在讀憑證之前把 body 印到 stdout、寫 status `0`，不發 HTTP、不寫輸出檔。
  它的位置就在圖片驗證之後、讀 auth 之前，所以「壞圖被拒時沒印出 payload」同時證明驗證先於送出。
- `--_selftest-request`（#112）：同步模式專用。把**將要送出**的請求的 URL、method、header 與 `--auth` 的值以
  sorted-key JSON 印到 stdout、exit `0`；不讀 `auth.json`、不發 HTTP。`Authorization` 的值只印
  `Bearer [<n> characters]`；`key_source` 是 key 來自的變數名（`chatgpt` 這條路是 `none`，憑證以固定的替身字串代入）。
  `reads_auth_json` 是一般呼叫走到這裡會不會讀 `auth.json`：鉤子跑的是一般呼叫選憑證的同一個函式（`credentials()`），
  只把讀檔那一步換成替身並記下它有沒有被叫到。
  `--auth api-key` 時 key 的讀取與一般呼叫相同，沒有 key 一樣拒收。與背景模式旗標並用 → 拒收。
- `--_selftest-http-error STATUS BODY`（#112）：印出該 status 與本體在所選路徑（`--auth`）上會產生的非 200 訊息、
  exit `0`；不發 HTTP、不需要 `--output`。
- `--_selftest-no-response CODE SENT TOTAL`、`--_selftest-refresh-failure CODE`（#89）：前者模擬以
  `NSURLErrorDomain`/`CODE` 結束、沒有回應標頭、本體 `TOTAL` bytes 已送出 `SENT` 的主請求，後者模擬以同一個錯誤失敗的
  token 更新；走與真實呼叫相同的訊息與結束狀態，並把背景模式會寫的 status 行印到 stdout。不發 HTTP、不需要
  `--output`。數字不合法（`SENT` 不在 `0`–`TOTAL`）→ 拒收。
- `--_selftest-usage`（#112）：只能與 `--_selftest-sleep` 並用（否則拒收）。selftest worker 在 `worker.log` 多寫
  一行固定的用量行，用來測 `--poll`、`--abort` 與 `--force-reap` 的重印與花費行（#52；與 `--_selftest-fail` 並用時先寫這一行再失敗）；帶了 `--service-tier` 時，回覆另視為 `service_tier=priority`（#111）。
- `--_selftest-stream FILE`（#92）：同步模式專用。把一份 SSE 事件檔（以位元組讀入）餵進與真實串流相同的
  `ingest()`、`complete(transportError:)`（預設以一個正常結束的 200 串流重播：最後一個沒有結尾空行的事件也會
  處理，#28；`--_selftest-end` 可改成逾時結束）與 `finalizeOutput()`（含 `--json-schema` 的回覆端檢查），照常寫 `--output` 或 exit 非零；
  不讀 auth、不發 HTTP。與背景模式旗標並用 → 拒收。
- `--_selftest-cuts N,N,…|all`（#28）：只能與 `--_selftest-stream` 並用（否則拒收）。`N,N,…` 依位元組
  位移把事件檔切段，依序餵進 `ingest()`，重現 TCP 切在字元或事件中間；位移必須是 `1..<檔案大小` 的整數、
  嚴格遞增，否則拒收（不夾到範圍內）。`all` 在同一個程序內對每個單一切點各重播一次，結果
  （累積文字、拒答、終端狀態、未完成的原因、錯誤）與不切時不同就以非零結束並印出位移；全部相同就照不切的結果繼續。
- `--_selftest-end clean|timeout`（#28）：只能與 `--_selftest-stream` 並用（否則拒收）。決定重播的 200 串流
  怎麼結束：`clean`（預設）是正常結束；`timeout` 以真實串流在 `--max-time` 到期時收到的同一個
  `NSURLErrorTimedOut` 結束，用來測「有傳輸錯誤時不處理殘留的事件，逾時分類不被蓋掉」。其他值一律拒收。
- `--_selftest-status N`（#98）：只能與 `--_selftest-stream` 並用（否則拒收）。把事件檔當成 HTTP 狀態 `N`
  （`100`–`599`，其他值拒收）的回應本體重播：位元組走真實串流的非 200 路徑，照 `--auth` 的路徑產生訊息。
- `--_selftest-loopback http://127.0.0.1:PORT`（#112、#89、#101）：同步模式，或與 `--_worker <id>` 並用。整條真實的呼叫照跑
  ——選路徑、讀 key、組請求、`URLSession`、已送出的 byte 數、轉址、結束狀態、訊息、寫檔——只把主請求與 token 更新的
  scheme、host 與 port 換成測試自己開的伺服器。只收 `127.0.0.1`。它帶不出真的憑證：ChatGPT 登入換成固定的替身
  （`auth.json` 不讀），環境裡的 API key 必須以 `fake-key-for-tests` 開頭，否則不送。
- `--_selftest-refresh`：只能與 `--_selftest-loopback` 並用（否則拒收）。替身登入之前先用替身的 refresh token 發一次
  token 更新的請求，用來測更新失敗的訊息與狀態。
- `--_selftest-auth-file PATH`（#35）：只能與 `--_selftest-loopback` 並用（否則拒收）。登入不用替身，對 PATH 這份假的
  `auth.json` 照 §1 的流程跑：判斷剩多久、鎖（`PATH.lock`）、更新、寫回。它的 `refresh_token` 必須以
  `fake-key-for-tests` 開頭，否則不送。

## 8. 穩定性承諾

- §1、§2 的旗標名（含 round 10 新增的 `--force-reap`）、stdout 格式、exit code、§3 的 id 格式與 base 路徑：**STABLE**。變更需 major bump + migration note。新增旗標與新增 stdout token（`REAPED`）不是 breaking change——既有 caller 不會收到它們。
- §1 `--auth chatgpt` 的本機登入流程（#35）：讀哪個檔與哪些欄位、token 快到期時先更新再送、寫回同一個檔、鎖檔的路徑與取法、失敗就結束：**STABLE**。鎖檔路徑在承諾內，因為各 consumer 釘選的不同版本 codex-call 靠同一個檔互斥。「5 分鐘」這個數字可在 minor 內調整。伺服器端不在承諾內（§9）。
- §7 隱藏旗標：可在 minor 內變更。
- 消費者釘 SHA（codex-pro）時，用 `CHANGELOG.md` 判斷要不要 re-vendor。本檔標題的「v1」從建立起沒有改過，不能拿來判斷。
- stderr 的診斷文字**不在**承諾內，可在 minor 內新增或改字；本檔寫明形狀的行（`error: ` 開頭的失敗訊息、§1 的用量行等）除外。

### 遷移說明：`--model` 與 `--effort` 變成必填（#49，breaking）

隨下一個 major 版發布。這一節只說這兩個旗標；同一版裡失敗時的 exit code 與終態也有改，見下一節。其他旗標、stdout 的格式、id 格式與 base 路徑都沒變。

| 呼叫端現在怎麼叫 | 要做什麼 |
|---|---|
| 兩個都給，而且值不會是空的 | 不用改。同一條命令在舊版與新版都能用，不需要先偵測版本 |
| 少給一個或兩個都沒給 | 兩個都給。以前補上的是 release 當下寫死的一組值，會過時；現在拒收 |
| 從變數帶入，變數可能沒設 | 先確認解析有結果。空值以前原樣送到後端，現在拒收 |

- 值從哪裡來由呼叫端決定。本 plugin 的 skill 依 `references/codex-governance.md` 從 codex-pro 解析；其他呼叫端可以照用，也可以自己指定。
- 只想知道「通不通」的小呼叫（例如額度探測）也算新的呼叫，一樣要給兩個。把非零狀態當成「不知道」處理的探測程式不會報錯，但從此問不出結果，要特別檢查。已知的一個是 issue-driven-dev（7.1.0）的 `scripts/close-stage.py`：它的額度探測不帶 `--model`，換版後永遠答「不知道」，「額度用完就不自動合併」那一條因此失效，要先改它再升級。
- engine（`workflows/ensemble-workflow.js`）同時改：Codex 那一席開著而缺 `codexModel` 或 `codexEffort` 時在派發前 throw。

### 遷移說明：失敗時的 exit code 與終態（#89、#93）

與 #49 同一版發布。完整、沒有拒答的回覆不受影響。

| 情形 | 以前 | 現在 | 要做什麼 |
|---|---|---|---|
| 同步模式：什麼都還沒送出就失敗（參數、prompt、圖片或 schema 被拒收，沒有 token 或 API key，token 更新失敗，離線、DNS、TLS） | exit `1` | exit `4` | 只看「是不是 `0`」的不用改；拿 `1` 去比的要把 `4` 也算成失敗。想知道「確定沒送出，可以重來」就看 `4`，不要看訊息 |
| 回覆以未完成結束（`response.incomplete`），沒帶 `--json-schema` | 部分文字寫檔，exit `0`／`DONE` | 不寫檔，exit `1`／`FAILED 422 …` | 要接住這種失敗；以前拿到的檔可能是半份 |
| 回覆裡既有文字又有拒答，沒帶 `--json-schema` | 文字寫檔，exit `0`／`DONE` | 不寫檔，exit `1`／`FAILED 422 Codex refused to answer: …` | 同上 |
| 背景模式：`--max-time` 到期時還沒收到回應標頭 | `FAILED 0 HTTP 0: (no body)`，exit `2` | `TIMEOUT`，exit `3` | 逾時與其他失敗分開處理的，這種情形現在歸在逾時 |

## 9. Known limitations（round 7 明確排除——寫在這裡，不是默默不做）

- ~~**worker 用路徑字串寫 status**~~ —— **round 9 Stage B 已關閉**：取消 `rename` 之後 run 目錄的名字終生不變，worker 手上的路徑字串永遠有效，「rename 之後才收尾的 run 被誤報 TIMEOUT」在結構上不再發生（round 8 DA §1.6 指出這是取消 rename 的附帶收益；`R9-B7` 守它）。**不需要** dirfd／`openat` 重構。
- **`--wait` 上限 120 s 與 Claude Code Bash tool 的前景 timeout 衝突**：`--wait 120` 實測 121 s、被工具層移到背景（round 6 regression）。engine 用 `--wait 30`；上限未降。
- **lock 檔不可信的 run 不會自動回收**（round 6 L-R6-4）：poll／abort／GC 三方皆拒。出路是 `--force-reap <id>`（它不看 lock，先終止 worker 再清）；不要直接手動刪目錄，worker 還活著時會變成繼續計費的孤兒。
- **探測用 `O_RDWR` 開 lock**（round 6 S5-R6）：`chmod 400 lock` 讓三方皆拒、run 只剩 `--force-reap` 收得掉；`F_GETLK` 用 `O_RDONLY` 即可，未改。
- **同 uid `rm <id>/claim`**：run 從此不可 claim——`--poll` 回 exit 1「claim 檔不見了、run 還在磁碟上」（**不是** `gone`），`--abort` 仍會終止 worker 並說「已止血、清理沒做成」，run 原地保留待人工、24 h GC 或 `--force-reap`。**這一項在替代設計上沒有消失**（round 8 DA 攻擊 4 預言、round 9 實測確認）；把它寫在這裡，就是不把「結構上不存在」講成一句假話。
- **同一個狀態有一個非對抗入口（round 10 R9-REG-A）**：本工具自己的併發拆除——`removeRun` 是遞迴 unlink，claim 先於目錄消失；round 9 實測 150 輪 **13 次（8.7 %）** 第二個 poll 落在這個視窗，無攻擊者、無故障。`claimRun` 對「claim 不在、目錄還在」現在先做 **2 s 有界重查**：目錄消失就是 `gone`；仍在才回 `cannot claim … still on disk`。誠實邊界：**2 s 內分不出「正在拆除」與「被 `rm`」**——拆除慢過 2 s 的 run（幾乎不可能，目錄只有六個小檔）會被說成 `rm`；而被 `rm` 的 run 這 2 s 是白等的。
- **`<run>/lock` 被 `rm`、換成全新一般檔（S9-1）**：`lockState` 的 ENOENT ⇒ `.unlocked` 是既有語意，四項完整性檢查也擋不住一個乾淨的、自己 uid 的一般檔——`--poll` 對活的 worker 印 `FAILED status missing` exit 2 並刪 run，`--abort` 印 `ABORTED` exit 0 並刪 run，worker 續跑成永久孤兒，此後任何呼叫得到 `unknown run id`。**不修**（收斂判準）：在「寫得到 base」的前提下沒有任何檢查能區分「我們建的 lock」與「別人放的一般檔」（§4 早已寫明）。叉積表對這種狀態標「不保證」；逃生：`--force-reap <id>`（它不信任 lock，改以 argv 找 worker）。
- **`<run>/lock` 換成 FIFO（S9-2）**：`--abort` 被 `refuseIfUntrusted` 擋在**殺 worker 之前**，止血能力永久喪失——stdout 無 token、stderr 一行 `cannot be trusted or inspected`（沒有一個字說 worker 還活著；round 10 曾寫「stderr 無任何行」，為假）——**直接違反 A1 自己寫的原則**（`--abort` 不得被一個可能不可用的協定擋住）。**不修** abort 本身：A1 的「不需要 claim」是對的，但「不需要可信的 lock」不成立——沒有可信的 lock 就沒有可信的持鎖者 pid，對 F_GETLK 回報的 pid 送訊號會殺到 victim（R3-Sec-H1 實測）。出路是 `--force-reap`，它用另一個身分來源（同 uid ＋ argv 含 CSPRNG id）。
- **`claim` 完整性失敗**（目錄／symlink／hard link／FIFO／`chmod 000`／`F_GETLK` 失敗）：poll／abort exit 1（`cannot claim`）、run 原地保留；**GC 也不掃**（round 9 A2：不可判定時刪除會靜默丟掉一個活 claim 的已付費結果），只記錄一行——因此**這種 run 需要人工清理**（或 `--force-reap`），與上一列的 lock 檔同型。round 7 L-R7-2 的原始問題是「沒有任何回收路徑」，round 8 用「不可判定就刪」去修它是錯的方向；正確的代價分配是「留下、但說出來」。
- **`reported` 落地與 `print` 之間被 SIGKILL**：終態永久遺失（下一個 caller 得到 `already reported`；run 目錄已經刪掉時是 `unknown run id`）。這是 at-most-once 的方向，round 6 DA Q5 選擇了它而不是重報。
- **`FAILED worker did not terminate` 之後的第二個 token**：worker 後來自然死亡 → 下一次 poll 走 `.unlocked` 路徑，得到 `FAILED status missing`；仍持鎖且再逾時 → `TIMEOUT`。兩者都是第二個 stdout token（上一條所述的例外）。
- **`reported` 與 `claim` 的偽造面（同 uid）**：在活的 `<id>` 內預放一個 `reported` 檔，claimer 會把它讀成「已回報」而只清不報——**一個 `touch` 就讓已付費的成功結果被清掉**；把 `claim` 換成 symlink 會讓 claim `.failed`、run 永久保留，直到人工清理或 `--force-reap`（GC 也不掃，見上面「`claim` 完整性失敗」）。兩者都在 §6 第一列（同 uid）之外，但比 round 6 的 `meta.output` 遞迴刪更容易觸發；本工具不宣稱防禦，只在此揭露。
- **`FAILED worker did not terminate` 之後 run 保留、不落地 `reported`**：`--poll` 與 `--abort` 到這一格，是 SIGKILL 都殺不掉的 worker（kernel 層異常），或 lock 在 kill 等待中變得**不可判定**（`lockReleasedForSure` 的三態：不可判定永遠不是「已釋放」）——後者 worker 可能**從未被送過任何訊號**（`killHolder` 只對 `.held` 發訊號；`R7-M05` 正是這一格，round 10 這裡寫「只有 kernel 層異常才會到這裡」，Logic 抓到）。`--force-reap` 不看 lock，它到這一格是 SIGKILL 殺不掉、被終止的程序又被重新啟動而文字仍然相符（`survived` 只表示最後一次 `ps` 還列出相符的程序，不一定是同一個；§6 跨 uid 列），或送出訊號之後 `ps` 連續失敗到期限（§2，#53）——最後一種不知道 worker 停了沒有，worker 也可能**從未收到 SIGKILL**，不是 kernel 層異常。此時下一次 poll 的 TIMEOUT 是同一 run 的第二個 stdout token——§2 性質 (2) 在這一格有明寫的例外。
- **claim 檔不在時的 2 s 有界重查把任何 `lstat` 錯誤摺成 `gone`**（不只 ENOENT；EACCES／EIO 也是），且最後一次觀測在 1.95 s、之後的 50 ms 沒看——與 round 9 的單次 lstat 同一語意，只是觀測窗放大 40 倍。誠實邊界：訊息說「waited 2 s — it is not being torn down」證明的只是「2 s 內目錄仍可見」（round 10 Logic L-R10-8／Codex）。
- **`.done` 這個名字與接手（adoption）分支已於 round 9 Stage B 移除**；它們的失敗史保存在 `bin/codex-call` 的 `ClaimResult` doc-comment 與 §2 的「為什麼不是前三種設計」，不是隨程式碼一起消失（round 8 DA 的遷移完整性要求：被刪機制的失敗史不得淨損失）。
- **一般模式（不帶 `--json-schema`）沒收到結束事件的回覆照樣寫檔、exit `0`（#93）**：串流正常關閉而沒有 `response.completed`／`response.incomplete` 時，已收到的部分文字被當成完整的結果，背景模式印 `DONE`，engine 也把它算成完整的一票。跡象只有 stderr：`warning: the reply ended without a completion event …`（背景模式在 `worker.log`，`DONE` 之後就刪了）與 `usage unknown`。明說自己未完成的回覆（`response.incomplete`）不在此列，它是失敗（§1）。要連這一種也擋下就用 `--json-schema`。
- **SSE 處理還有沒做的部分（#100）**：同一個 callback 內的 early bail、CRLF 分隔的事件、多個終端事件時誰勝出、空的頂層 `message` 蓋掉真正的訊息、收資料的 buffer 沒有上限。沒有真實後端結束連線的 trace 之前不動。
- **預設的 ChatGPT 登入：伺服器端不在承諾內（#35）**。`auth.openai.com` 與 `chatgpt.com/backend-api` 接不接受這份
  token、refresh token 何時失效、回應的格式、方案的額度，以及 Codex CLI 日後改變 `auth.json` 的位置或格式，都不由本
  repo 決定。為這些變動改版不算 breaking change。變了之後呼叫多半會失敗，但**回應的格式是例外**：不認得的事件
  會略過，而不帶 `--json-schema` 時，沒收到完成事件的回覆照樣寫檔、exit `0`（§1），跡象只有 stderr 的
  `warning:` 行與 `usage unknown`。長期執行的 consumer 除了釘選版本，要在啟動時自己先跑一通短的呼叫，並把 `usage unknown` 當成異常。
- **更新 token 的鎖只在 codex-call 之間有效，等鎖沒有上限（#35）**。其他也會寫 `auth.json` 的程式（Codex CLI 在內）取不取
  這把鎖，本工具不保證；兩邊同時更新時，後到的一邊可能拿到已經用掉的 refresh token 而失敗。等鎖與更新 token 的時間
  不算在 `--max-time` 裡：更新請求在 30 秒沒收到資料時逾時（不是總時限：一直有資料進來就不會到期），等鎖沒有逾時。背景模式仍有 §5 的 poll 端兜底。
- **`--auth api-key`：key 在環境裡，同 uid 的程序讀得到（#112）**。worker 從 `--detach` 繼承整份環境，執行期間
  key 一直在它的環境裡；同 uid 可以用 `ps eww` 之類讀到任何程序的環境。本工具保證的是 key 不出現在 argv 與它寫的
  任何檔案，**不**保證環境不被讀取（§6 第一列：同 uid 在模型之外）。Codex CLI 的文件對 `CODEX_API_KEY` 的要求相同：
  只設在需要它的那一次呼叫上。
- **訊息裡只移除與送出值逐字相同的憑證（#112）**，串流的錯誤事件也一樣。後端以遮罩、截斷或編碼過的形式回印 key 或 token 時，
  那一段照原樣出現在訊息裡。
- **`--auth api-key` 的 body 除了 `reasoning.summary`，與 `chatgpt` 那條路逐欄相同（#112）**，包括 `include: ["reasoning.encrypted_content"]`、
  `tool_choice`、`parallel_tool_calls` 與 `text.verbosity`。公開的 Responses API 是否接受每一個欄位由 API 判定，
  被拒時經上面的非 200 訊息轉出。
- **`--auth api-key` 沒有對真實的 API 驗證過（#112）**：測試經 `--_selftest-*` 鉤子，HTTP 只打到測試自己在 `127.0.0.1` 開的伺服器。URL、
  header、key 的來源、訊息格式、用量行的解析與背景 worker 走的路徑有測試；「API 實際接受這個請求並回傳帶 `usage` 的結束事件」沒有。
- **額度用完的回應長什麼樣沒有對真後端量過（#112）**：`usage_limit_reached` 與三種重置欄位取自官方 Codex CLI 的原始碼與它的歷史版本。
  後端若改用別的欄位，訊息會寫 `the reply gave no reset time`，本體照樣引用在後面。
- **已送出的 byte 數與轉址在 Apple 的網路堆疊上只有測試裡的 HTTP/1.1 走過（#89）**：exit `4` 依據 `URLSession` 回報的本體 byte 數；
  HTTP/2、HTTP/3 與連線中途換路時它怎麼計，沒有量過。只要它回報過一個大於 0 的數字，就不會是 `4`。
- **後端說不支援要求的 tier 時，只看 `error.code`／`error.type` 分不出來（#112）**：它與其他不合法的參數共用同一組代碼，要看後面引用的本體。
- **拒答與未完成的事件序列沒有對真後端量過（#93）**：判斷依據是 Responses API 的文件（拒答的三種事件、
  `response.incomplete`、`status: "incomplete"`）；測試全部重播自己寫的事件檔。本後端若以別的事件表示截斷，部分文字仍會
  寫檔、exit `0`（見上面「一般模式沒收到結束事件」）。
- **背景模式的用量來自 `worker.log` 尾段（#112）**：最後 12 行、1,200 bytes 內，`worker finished:` 之前，形狀完全符合用量行的那一行。
  `DONE` 時由 `--poll` 重印，`FAILED`／`TIMEOUT`／`ABORTED` 時進花費行（#52），`--force-reap` 清掉 run 目錄之前重印；`meta.json` 不記用量數字，
  run 目錄在回報後即刪除，所以那一次呼叫的 stderr 是最後看得到它的地方。
- **被停下的 run 不知道 token 數（#52）**：用量只在回覆的最後一個事件裡，worker 在那之前被終止就沒有。花費行這時只有時間、model 與 effort，
  後端實際計了多少只能看帳號的用量頁。GC 掃掉的 run，花費印在之後某一次不相干的 `--detach` 的 stderr，
  被放棄的那一輪報告裡不會有它。
- **後端是否回報實際的 service tier 未核對（#111）**：service tier 行的測試全部重播假的事件檔。OpenAI 的 API 文件說請求帶
  `service_tier` 時回應本體會帶實際使用的 tier；ChatGPT 登入那條路的後端是否相同，還沒有對真實後端跑過。它若不回報，
  這條路上永遠是 `served=unknown`，呼叫端仍然無從核對。

上列各項（逐條以 `-` 起首、可數）為封閉列舉，**不得依性質相似類推**——新的排除項必須寫進這裡並附理由，不得默默不做。**這句是本節的最後一句**：round 9 與 round 10 都曾在它之後再長出一個 `-` 起首的項目（Logic L-R10-12），round 11 把它搬回列舉內。
