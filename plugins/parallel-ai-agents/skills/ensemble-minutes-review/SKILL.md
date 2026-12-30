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
審閱者，加一個魔鬼代言人。逐字稿是唯一權威來源；讀它的是 fidelity、completeness、attribution 三席，
cross-document 對照佐證文件，魔鬼代言人只看會議記錄與其他席次的結論，兩者都拿不到逐字稿。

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

```javascript
Workflow({ name: "parallel-ai-agents:pai-ensemble", args: {
  profile: "minutes",
  file: "<會議記錄絕對路徑>",
  srtFile: "<逐字稿絕對路徑>",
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
>
> ⚠️ **`agentModel` 一定要給。** 不給時 harness 用 `opus`（#20 起不再繼承
> session 的 model）。#20 之前繼承高階 session，單輪曾燒掉 56–109 萬 token，並在 session limit 撞死 lens agent。
> 事實核對用 `sonnet` 即可；記錄爭議大或篇幅長再考慮 `opus`。

### Phase 3：讀結果

回傳 `{ findings, verdict, stats }`。解讀 findings 之前，先確認每一席都跑完了：

- 看 `stats.reviewers` 每一席的 `ok` 與 `stats.daOk`。有 `false` 就在報告裡寫出是哪個 lens 的幾席沒跑完，原因查 `journal.jsonl`。`replicas` 大於 1 時，一個 lens 只要有一席跑完就不會有 HIGH「… lens did not complete」，`verdict` 照樣可以是 `PASS`，所以不能只看 findings。
- **`stats.agents` 是派出的席次數**（lens 數 × replicas + DA，開 Codex 時再加 1），席次失敗時不會變少，不能拿來判斷有沒有席次沒跑完。它是 0 才表示 profile 沒吃到。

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
