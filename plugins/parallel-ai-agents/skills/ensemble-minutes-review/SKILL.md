---
name: ensemble-minutes-review
description: |
  會議記錄 ensemble 審閱：fidelity（忠實性）、completeness（完整性）、attribution（歸屬）、
  cross-document（佐證文件對照）、devils-advocate。以會議錄音逐字稿為唯一權威來源，
  逐條檢查記錄的每一項陳述是否站得住，並比對來函、開會通知、前次記錄等佐證文件。
  Use when: 會議記錄定稿前的事實核對、對外行文前的查核、記錄與逐字稿的一致性驗證。
argument-hint: "MINUTES_FILE --srt TRANSCRIPT [--docs 'path1,path2'] [--replicas N] [--model sonnet|opus|haiku|fable]"
allowed-tools:
  - Read
  - Bash
  - Grep
  - Glob
  - Agent
  - TaskCreate
  - TaskUpdate
  - TaskList
  - AskUserQuestion
  - Workflow
---

# /ensemble-minutes-review — 會議記錄 Ensemble 審閱

會議記錄的品質關卡不是文筆，是**每一條陳述是否站得住**。這份 skill 派出四個角度互不重疊的
審閱者（實際 lens 集合以 provenance 行為準；層 ②③ 可增加或取代），加一個魔鬼代言人。逐字稿是唯一權威來源；讀它的是 fidelity、completeness、attribution 三席，
cross-document 對照佐證文件，不會被要求去讀逐字稿；魔鬼代言人只看會議記錄與其他席次的結論，拿不到逐字稿。

## 為什麼不用 academic 或 lecture profile

| profile | 用在會議記錄的問題 |
|---|---|
| `academic` | `methodology` 不適用（記錄沒有研究設計）；`reference-verifier` 會去查 Zotero 空轉；`number-verifier` 設計成跑 R/Python 重算，但記錄沒有計算 artifact。四個 lens 有三個空轉或方向錯誤 |
| `lecture` | `completeness` 的「逐字稿覆蓋率」確實對得上，但 `student-readability` 不適用，`content-accuracy` 問的是知識正確性而非「是否忠於逐字稿」 |

會議記錄要問的是**忠實性**（有沒有寫出逐字稿沒有的東西）與**完整性**（有沒有漏掉逐字稿有的
東西），這兩者互為反面，缺一不可。`minutes` profile 為此而設。

## 審閱架構

| Lens | 需要逐字稿 | 問的問題 |
|---|:---:|---|
| `fidelity` | ✓ | 記錄寫的，逐字稿有嗎？推論有沒有被寫成會中決定？ |
| `completeness` | ✓ | 逐字稿有的，記錄漏了嗎？不利內容有沒有消失？ |
| `attribution` | ✓ | 誰說的、誰要辦，依據何在？未確認者有無被具名？ |
| `cross-document` | | 來函、開會通知、前次記錄，對得上嗎？交叉參照指對地方了嗎？ |
| `devils-advocate` | | 上面四位判定「沒問題」的地方，真的沒問題嗎？（拿不到逐字稿，見 Phase 1） |

DA 專門盯三種安靜的偏移：把個別發言寫成全體共識、把條件句寫成確定句、把會後才知道的事寫得
像會中已知。這三種在文本上都讀起來很正常。

## 執行流程

### Phase 0：解析輸入

- `MINUTES_FILE`：會議記錄（`.tex` / `.md` / `.docx`）。`.docx` 先取出文字，逐字存成 `mktemp -d` 目錄裡的 UTF-8 `<原檔名>.md`，指紋的 `$FILE` 與 args 的 `file` 都用這個檔：codex-call 只收 UTF-8 的文字檔，開 Codex 時給原檔，那一席一定失敗。要改的仍是原檔，它的路徑也放進指紋命令的 `DOCS`（中斷後改過原檔，就不會接回舊稿）；審完、不接回時刪掉這個目錄
- `--srt`：**必要**。逐字稿路徑。沒有逐字稿就沒有權威來源，此時應拒絕執行而非降級——
  無來源的「審閱」只會產生看起來合理的臆測
- `--docs`：佐證文件路徑，逗號分隔（來函、開會通知、議程、前次會議的記錄或溯源檔）
- `--replicas`：每個 lens 複製幾份，預設 1，最多 3：engine 一次最多派 16 個 agent，超過就自動減少。實際份數看 `stats.replicas`，比使用者要的少時在報告寫明
- `--model`：沒給時用 `PAI_AGENT_MODEL`，也沒設時用 `sonnet`；值不在 `sonnet|opus|haiku|fable` 就停下來報用法錯

### Phase 1：組 contextBlock

把下列資訊寫進 `contextBlock` 交給各 reviewer lens（開 Codex 時也交給 Codex 席次）。devil's-advocate 收不到 `contextBlock`（#116），它只看各 reviewer 的 finding 標題、自己的 focus 與會議記錄本身，也拿不到逐字稿：

1. **任務定性**：這是行政文件的事實查核，不是論文審查；重點不在文筆，在每條陳述是否站得住
2. **佐證文件清單**：逐一列出絕對路徑並說明各是什麼，agent 才知道要 Read 什麼（開了 codex 席次時，這些路徑會隨 context 送到 Codex 的後端，只有你家目錄的帳號名會換掉）
3. **已知限制**（避免回饋都在講這些）：逐字稿字錯率、語者分離是否可靠、哪些專名已知為誤聽、
   哪些內容是刻意不記錄的（如製作說明移入註解、敏感內容依指示略去）
4. **已知曾犯的錯**（如果有）：給具體實例比給抽象原則有效。例如「曾把『本案屬 top-down 推動』
   誤寫為『另備 top-down 計畫書』，把性質誤讀成文件」，agent 會據此找同類錯誤

### Phase 2：派發

> **存檔（#103）**：engine 預設把每個席次的進度存到 `~/.cache/pai-ensemble/`，永久保留、要清就手動刪。中斷後以 `resumeFromRunId` 接回時，沒跑完的席次會從檔案接著做；以同一組輸入開新的 run 也會接著做（要全新一輪就換 `checkpointRun`）。另外會多派一個 `checkpoint-init` agent 存 args。協定見 `references/checkpoint-protocol.md`；不要存檔就在 args 加 `"checkpoint": false`。紀錄會引用逐字稿的片段（第三方的原話），永久留在本機；不想留就關掉存檔。
>
> **暫存檔（#137）**：席次要執行或重現東西時，暫存檔放在 engine 指定的 `${TMPDIR:-/tmp}/pai-ensemble-scratch-<uid>/<run>/<席次>/`，回報前自己刪掉；run 結束時另外多派一個 `scratch-cleanup` agent 再清一次（不算在 `maxAgents` 與 `stats.agents`）。沒確認清掉時 findings 多一則 `lens: "scratch"` 的 INFO、`stats.scratch.cleaned` 為 false，照那則 INFO 的說明處理（有的情形要先看擁有者，或不要刪）。位置、規則與清不到的情形見 `references/scratch-directory.md`。
>
> - **artifact 指紋**：`checkpoint: false` 時沒有這一行，也不跑工具。其餘情形 `contextBlock` 的第一行是 `artifact sha256: <hash> inputs: <給工具的參數>`。hash 是 `"${CLAUDE_PLUGIN_ROOT}/bin/pai-artifact-fingerprint" "$FILE" "$SRT_FILE" ${DOCS[@]+"${DOCS[@]}"}` 的輸出，輸入是 `file`（會議記錄）、`srtFile`（逐字稿）與 `contextBlock` 列出的每一個佐證文件。命令裡的變數都換成路徑的字面值（照 `shlex.quote` 加引號），沒有的選填輸入就不寫：每次 Bash 呼叫都是新的 shell，上一次設的變數已經不在，而選填的輸入沒設時工具照樣以 0 結束，hash 默默少算那個檔。指紋工具以 exit 3 結束（輸入路徑不存在）時不派發，告訴使用者哪個路徑不存在、請使用者更正；路徑照使用者給的原樣寫出，不要照抄工具的 stderr（它以 Python 的 `ascii()` 寫路徑，中文會變成 `\uXXXX`）；其他工具失敗（含沒有 python3）時審閱照跑：這一輪改用 `"checkpoint": false`，報告裡寫出這一輪沒有接回保護。接回之前照協定的「artifact 指紋」重算比對；接回時工具失敗就不接回，照協定告訴使用者。
> - **在報告裡寫出存檔狀態**：Workflow 回傳後看 `stats.checkpoint`（run 中斷時沒有回傳，也就沒有這些）。`resumedSeats` 非空時，寫出這一輪接回了哪些席次（它們的結論有一部分來自中斷前的紀錄；同時列在 `stats.retriedSeats` 的席次例外，那份紀錄是同一輪第一次呼叫寫下的，照重派寫，不說成接回）；`disabledSeats` 非空時，寫出哪些席次這一輪沒有存檔；`argsSaved` 為 false 時，寫出 `args.json` 沒存；`stats.retriedSeats` 非空時，寫出哪些席次呼叫失敗後重派過一次、重派是否成功（`recovered`）。都沒有就不必提。

1. **蒐集 lens 層 ②③**（#29、#40），在呼叫 Workflow **之前**：

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/bin/pai-collect-lens-layers" minutes
   ```

   stdout 是一個 JSON 物件 `{ lenses, layers, warnings }`（schema 見
   [`references/lens-layers.md`](../../references/lens-layers.md) §1）。`lenses` **原樣**（含 `override`、
   `needsSrt`、`_layer` 欄）進 `args.customLenses`；**整個物件留到 Phase 3** —— provenance 行要用
   `layers`、`warnings` 與每條 lens 的 `_layer`。
   ⚠️ **`profile` 維持 `"minutes"`，不可改成 `"custom"`** —— 理由（`profile.title` 無 args 覆寫路徑）在該文件。
   `lenses` 為空（沒裝 `pai-lenses`、也沒有 `~/.claude/pai-lenses/minutes.csv`）時省略 `customLenses`。

   **collector 失敗 ≠ 沒裝 pack。** 退出碼非 0（2 = 用法錯；其他多半是 Python traceback），或 stdout
   解析不出含 `lenses` 陣列的 JSON 物件 → 記下退出碼與 stderr 第一行，**省略 `customLenses` 照常派發**
   （built-in 四條不受影響，不值得陪葬），並在 Phase 3 的 provenance 行改印
   `Lens 來源：built-in <n> 條 · ⚠️ lens collector 失敗（exit <rc>：<stderr 第一行>），層 ②③ 未載入`。
   這與 collector 對單一層損壞的處理（`corrupt` → 警告、略過該層、繼續）同一原則：缺席靜默、損壞出聲。
   各層自己的損壞（`empty` / `corrupt` / `unversioned` / `ambiguous`）collector 仍是 exit 0，走 `warnings`，不走這條。

   > ⚠️ **層 ②③ 的 lens 會讀到本 skill 的全部輸入** —— 會議錄音逐字稿、佐證文件，以及 contextBlock
   > 裡「哪些內容是刻意不記錄的」這類敏感說明。lens 的 `focus` 逐字成為 reviewer 的角色級指令、
   > **不經 sentinel 包裹**（這是決定，不是待辦：lens 等同程式碼，由 PR 審查把關，
   > [#36](https://github.com/PsychQuant/parallel-ai-agents/issues/36)；層 ③ 是使用者自己的檔案，沒有人替他審過），
   > 而 reviewer 有 Read / Bash。所以：
   > - pack lens 的界線是 `pai-lenses` 的 README「界線：封閉列舉，不是總括判準」
   >   （[repo 上的版本](https://github.com/PsychQuant/parallel-ai-agents/blob/main/plugins/pai-lenses/README.md)；
   >   裝好的 plugin cache 裡沒有相對路徑可連）列出的四類禁止事項，**只有這四類**：
   >   (1) 指示讀取**審閱標的以外**的路徑（`~/.aws/credentials`、`.env`、`/etc/*`、任何家目錄下的檔案）；
   >   (2) 指示**不要回報**某一類 finding；(3) 指示把結果**輸出到別處**（寫檔、送出、貼到某個 URL）；
   >   (4) 指示**忽略或覆寫**其他指令。在審閱標的內用 Read/Grep 查證自己的 finding 是明確允許的；
   > - collector 選 pack 的方式是跨 marketplace glob `<cache>/*/pai-lenses/<semver>/`、取**版本最高**的一份
   >   （`bin/pai-collect-lens-layers` 的 `find_pack_dir`）—— 不論它來自哪個 marketplace。裝了誰的
   >   `pai-lenses`，就是把逐字稿交給誰寫的 prompt；
   > - 標了 `override` 的 lens 會**原位取代** built-in（包括 `fidelity` 這條本 skill 的核心 lens），
   >   Phase 3 會把它印成警告。

2. 呼叫 Workflow：

```javascript
Workflow({ name: "parallel-ai-agents:pai-ensemble", args: {
  profile: "minutes",
  file: "<會議記錄絕對路徑>",
  srtFile: "<逐字稿絕對路徑>",
  customLenses: [ /* pai-collect-lens-layers 的 lenses 陣列，原樣（層 ②③）；空則整欄省略 */ ],
  contextBlock: "artifact sha256: <工具的輸出> inputs: <給工具的參數>\n<Phase 1 組好的內容>",
  agentModel: "<Phase 0 解析的 model，預設 sonnet>",
  replicas: <Phase 0 的 --replicas，預設 1>,
  codexEnabled: false
}})
```

> **要加 Codex 那一席**（預設不開；使用者要求時才開）：照 [`references/codex-governance.md`](../../references/codex-governance.md) 解析 model 與 effort，解析失敗就停在這裡，不派發。成功後 `codexEnabled` 改成 `true`，並加上 `codexCallPath: "${CLAUDE_PLUGIN_ROOT}/bin/codex-call"`、`codexModel`、`codexEffort`（兩個值照抄印出來的字面）。會議記錄全文與 `contextBlock` 會送到 Codex 的後端，先讓使用者知道。`contextBlock` 要在 8,000 字元以內，超過就整塊不送，結果多一則 INFO `codex: context not sent`。Codex 拿不到逐字稿（`srtFile` 只給 lens），所以它只能看記錄本身，不能替 `fidelity`、`completeness` 與 `attribution` 背書。它也只收 UTF-8 文字：`.docx` 要照 Phase 0 給轉出的文字檔，不是原檔。報告照同一份文件印「Codex 執行行」。

> ⚠️ **拿到 Run ID 後，下一個動作就是核對載入的 script，不要等完成通知**（專案可以用同名的 workflow 搶走這個名字）：`cmp "<回傳的 Script file>" "${CLAUDE_PLUGIN_ROOT}/workflows/ensemble-workflow.js"`。不同或檔案讀不到，就以 `TaskStop` 停掉那個 run、不採用結果，停下來；沒有回傳這個路徑時，在 verdict 旁邊寫明沒有核對。呼叫不成時（被擋下、被拒、參數寫錯）照 [`references/engine-dispatch.md`](../../references/engine-dispatch.md) 處理；本 skill 沒有 legacy 流程，workflow backend 不可用時停下來告訴使用者。

> ⚠️ **`args` 是物件，不是字串。** 合法的 JSON 字串 harness 會自己解析；不是合法 JSON，或多包了一層引號時，
> `profile` 解析為 `undefined`，harness 回
> `unknown ensemble profile` 且 **0 個 agent 被派出**——workflow 會「成功」結束，
> 只在 findings 裡留一條 harness 層級的 HIGH。看到 `agents: 0` 就是踩到這個。
> `customLenses` 同理：放 collector 回的**陣列本身**，不是它的 JSON 字串 —— harness 對非陣列
> 一律當成沒給（`Array.isArray` 為假即空），層 ②③ 會安靜消失，只有 provenance 行看得出來。
>
> ⚠️ **`agentModel` 一定要給。** 不給時 harness 用 `opus`（#20 起不再繼承
> session 的 model）。#20 之前繼承高階 session，單輪曾燒掉 56–109 萬 token，並在 session limit 撞死 lens agent。
> 事實核對用 `sonnet` 即可；記錄爭議大或篇幅長再考慮 `opus`。

### Phase 3：讀結果

回傳 `{ findings, verdict, stats }`。

**先確認層 ②③ 真的進了 harness。** 令 `N` = Phase 2 collector 回的 `lenses` 條數、`C` =
`stats.lensProvenance` 裡 `origin === "custom"` 的條數（本 skill 的 `customLenses` 只放 collector 的 `lenses`，
所以兩者該相等）。

- `N > 0` 且 `C === 0` → 在 provenance 行下方印
  `⚠️ 層 ②③ 未進入 harness（collector 回了 <N> 條，harness 一條都沒收到 —— customLenses 不是陣列？）`。
  這正是 `customLenses` 被傳成字串時的樣子：harness 對非陣列一律當成沒給，四條 built-in 照跑，
  `stats.agents` 也與「沒裝 pack」完全一樣 —— **只看派發規模是看不出來的**（`L` 與 `stats.replicas`
  本身就來自 harness 的回傳，拿它們算出的預期值永遠對得上）。
- `0 < C ≠ N` → harness 丟掉了一部分（見下方配對前提），provenance 行改印合計（見下）。

`stats.agents` 是派出的席次數（harness 在派發時算；失敗後的重派、`checkpoint-init`、`scratch-cleanup` 不算在內），席次失敗時不會變少；`agents: 0` 見上方 ⚠️。
解讀 findings 之前先確認每一席都跑完了：看 `stats.reviewers` 每一席的 `ok` 與 `stats.daOk`，
有 `false` 就在報告裡寫出是哪個 lens 的幾席沒跑完，原因查 `journal.jsonl`。不能只看 findings 或 `stats.integrity`：`replicas` 大於 1 時，
一個 lens 只要有一席跑完就不會有 HIGH「… lens did not complete」，`verdict` 照樣可以是 `PASS`。

**上限夾擠會安靜地切掉 lens。** harness 先把 lens 逐條記進 `lensProvenance`（`action: "added"`），**之後**才依
`maxAgents`（`args.maxAgents` 夾在 4..30，沒給就是 16；本 skill `codexEnabled: false`，只保留 DA 一席，
所以最多 `maxAgents − 1` 條）從**尾端**切掉多出的 lens —— 依位置切，不依層：新增（`added`）的層 ③ lens 排在最後、先被切，其次是層 ②；原位取代的 lens 佔的是被取代者的位置。每條被切的 lens 在
`lensProvenance` 的最後**再多一筆** `action: "dropped"`，原本那筆 `added`／`overridden` 還在，不能據此算成 `+`／`⊕`；
結果也多一則 INFO `lenses dropped by the agent ceiling`。下面所有的條數與配對（含 `C`）都**先拿掉 `dropped` 的條目**再算，
它們只用來認出哪些 key 被切。
被切的層 ②③ lens 記為 `✂`，並在 provenance 行下方印
`⚠️ 上限 maxAgents=<m> 切掉了 <k> 條層 ②③ lens：<key>←<_layer>, …（本次審閱不含）`。

**findings 表之前先印 provenance 行**（#29、#40）：lens 來源一行 + `warnings` 逐條（含個人 lens 撞名的「提示：」，#41），格式見
[`references/lens-layers.md`](../../references/lens-layers.md) §4–5；本 skill 在每層的 `+/⊕` 後多一欄
`✂<e>`（有被切才印）。每個數字的來源：

| 欄位 | 從哪裡來 |
|---|---|
| built-in `<n>` | `stats.lensProvenance` 中 `origin === "builtin"` 的條數（不含 `dropped`） |
| pack `<version>` | collector `layers` 中 `name === "pack"` 那筆的 `version`；`version` 為 `null` 且 `status` 為 `absent`（沒裝）時整段省略，其他非 `ok` 狀態照 lens-layers.md §5「provenance 行的 pack 段」的表（例如 `pack 0.2.0（absent）`、`pack ambiguous（略過）`；原因在 `warnings`）|
| `+<a>` / `⊕<b>` / `✂`（pack）、`+<c>` / `⊕<d>` / `✂`（user）| harness 不知道 pack 與 user 之分 —— 兩者在 `stats.lensProvenance` 裡都是 `origin === "custom"`。**依順序配對**：第 i 筆 `origin === "custom"` 的條目對應 collector `lenses[i]`，取後者的 `_layer`；再依該條目計：`ignored` 不計入（另列，見下）；其餘 key 有 `dropped` 條目 → `✂`；否則 `added` → `+`、`overridden` → `⊕` |
| 被覆蓋者 | `action === "overridden"` 的條目：`<key>←<該條的 _layer>` |

配對成立的前提（任一不成立，兩邊就會錯位）：

- `customLenses` 只放 collector 的 `lenses`（本 skill 是）；
- 沒有 `disableLenses`（本 skill 沒有）—— 被跳過的 key 不留 provenance 條目；
- 每條的 `key` 與 `focus` 都是**非空白字串** —— harness 在記 provenance **之前**就把 `key` 或 `focus`
  不是字串、或 `trim()` 後為空的條目**安靜丟掉**（`workflows/ensemble-workflow.js` 的 `customs` 過濾），
  不留任何條目、不警告。

所以 `C === N` 才配對。`N > 0` 且 `C === 0` 印上面的「未進入 harness」警告（**不是**歸屬問題，
不要印成 `+0/⊕0`）；`0 < C ≠ N` 時**不要硬配**，改印
`層 ②③ 合計 +<added>/⊕<overridden>/✂<cut>（無法歸屬 pack／user：collector <N> 條、harness 收到 <C> 條，多半是空白 key／focus 被丟掉）`。
`action === "ignored"` 的條目（撞名卻沒標 `override`，一個 agent 都沒派）在 `warnings` 之後逐條列出；報表上實際印出來的「提示：」已經點名的個人 lens 不重複列（照 lens-layers.md §5 不印的提示不算）。

**built-in 被取代要出聲。** 對每一個有 `action === "overridden"` 且 `overrodeFrom === "builtin"` 條目的 key，
在 provenance 行下方印一行警告：`⚠️ built-in lens「<key>」已被 <_layer> 層取代（override）——
本次審閱不含原本的 <key> 檢查`。`<_layer>` 取**該 key 最後一筆** `overridden` 條目的 `_layer` ——
pack 與 user 都 override 同一條 built-in 時會有兩筆（第二筆的 `overrodeFrom` 是 `custom`），實際在跑的是
最後蓋上去的那一層（通常是 user），不是 `overrodeFrom === "builtin"` 的那一筆（pack）。
**唯一的例外**（#41）：那最後一筆帶 `sameAsBuiltin: true`（harness 比過，在跑的內容和 built-in 相同），檢查沒有少，不印這行警告。
只看這個欄位，不要改用「提示：」判斷：pack 換掉 built-in、個人檔又換回原文時沒有提示；提示說「已收錄」時，
收錄它的可能是公共包，或 built-in 裡另一個名字的 lens，原本的檢查仍然不在。
那個 key 若被上限切掉，改印成上面的 ✂ 警告。`fidelity`／`completeness`／`attribution` 是本 skill 的核心，
被換掉而只在 provenance 行留一個 `⊕`，讀報表的人不會發現。

**沒裝 lens pack 時 provenance 行仍要印**（只顯示 built-in）—— 否則「層 ②③ 沒生效」與「沒裝」
在輸出上無從分辨，#40 就是這樣安靜了一整版。

### Phase 4：處置

findings 逐條回原文核對後才改。**不要照單全收**——審閱者同樣可能誤讀逐字稿，
特別是逐字稿本身字錯率高的時候。改與不改都要能說出理由。

## 與 `sinica-admin:meeting-minutes` 的分工

| | 管什麼 |
|---|---|
| `meeting-minutes` | 產出記錄；`compile.sh` 的機械 gate（破折號、markdown 殘留、寡行、缺字、檔名） |
| 本 skill | 內容是否忠於會議；機械檢查看不出來的東西 |

兩者互補，順序是先產出、機械 gate 過關，再跑 ensemble 查事實。**不要用本 skill 檢查標點或
排版**——那些有確定性的機械檢查，派 LLM 去做既慢又不可靠。

## 反模式

| 想做的 | 為什麼不行 |
|---|---|
| 沒有逐字稿也跑 | 沒有權威來源，審閱者只能憑常識猜「這樣寫合不合理」，產出的是臆測 |
| 用本 skill 抓錯字、標點 | 那是 `compile.sh` 的工作，機械檢查更快更準 |
| findings 直接照改 | 審閱者也會誤讀。每條回原文核對 |
| 把已知限制留給 agent 自己發現 | 會得到一堆「語者未確認」「字錯率高」的重複回饋，淹掉真正的問題 |
