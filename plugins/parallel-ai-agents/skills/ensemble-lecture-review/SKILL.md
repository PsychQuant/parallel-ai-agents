---
name: ensemble-lecture-review
description: |
  教學講義 Ensemble 審閱：4 個 Claude teammates（教學審閱角色）各自獨立審閱講義品質。
  當用戶提到「review 講義」「審閱講義」「講義品質」「lecture review」時使用。
argument-hint: "[講義 HTML 路徑] [--srt 對應逐字稿路徑]"
---

# /ensemble-lecture-review — 教學講義 Ensemble 審閱

4 個 Claude teammates 各自獨立審閱講義，合成比較表找共識和盲點。

> **與 ensemble-academic-review 的差異**：角色從「學術論文審閱」改為「教學材料審閱」。不查文獻真偽，改查逐字稿覆蓋率。

## 審閱架構

```
/ensemble-lecture-review lecture.html [--srt transcript.srt]
│
├── Claude Team（4 teammates）
│   ├── content-accuracy — 內容正確性（統計、理論、公式）
│   ├── student-readability — 學生可讀性（白話程度、邏輯銜接）
│   ├── completeness — 完整性（對照逐字稿找遺漏）
│   └── devils-advocate — 反駁前三個的判斷
│
└── 比較表 + 修改建議
```

## 執行流程

### Phase 0: 解析輸入

```
Arguments:
  FILE — 講義 HTML 檔案路徑
  --srt — 對應的 SRT 逐字稿（可選，completeness reviewer 會用）

如果沒有 FILE，掃描 handout 目錄列出所有講義讓用戶選。
如果沒有 --srt，嘗試從 lectures/ 目錄自動匹配。
```

### Phase 1: 讀取文件 + 準備 context

1. 讀取講義 HTML 全文
2. 如果有 SRT，讀取逐字稿全文
3. 讀取 teaching.json（了解學生背景）
4. 準備 context 字串

### Phase 2: 派發審閱（雙 backend）

先選 backend：

- **`Workflow` tool 可用（預設、推薦）** → Backend A（workflow）。可大量 agent fan-out。
- **workflow backend 不可用**（`Workflow` tool 不存在，或開新的 run 被拒、沒有 Run ID，#154）→ fallback 到 Backend B（legacy TeamCreate fan-out），不要停在這裡，並在報告裡寫出錯誤訊息。先讀 [`references/engine-dispatch.md`](../../references/engine-dispatch.md)，照它的做法改走。**不算不可用、不得改走的**：被擋下（使用者、權限規則、hook 或 auto mode 拒絕）、參數寫錯、接回被拒，處置也在那份文件。

兩個 backend 產出**相同的 findings 形狀**，Phase 4 報表完全一致。

#### Backend A — Workflow（預設）

> **存檔（#103）**：engine 預設把每個席次的進度存到 `~/.cache/pai-ensemble/`，永久保留、要清就手動刪。中斷後以 `resumeFromRunId` 接回時，沒跑完的席次會從檔案接著做；以同一組輸入開新的 run 也會接著做（要全新一輪就換 `checkpointRun`）。另外會多派一個 `checkpoint-init` agent 存 args。協定見 `references/checkpoint-protocol.md`；不要存檔就在 args 加 `"checkpoint": false`。紀錄會引用逐字稿的片段（第三方的原話），永久留在本機；不想留就關掉存檔。
>
> **暫存檔（#137）**：席次要執行或重現東西時，暫存檔放在 engine 指定的 `${TMPDIR:-/tmp}/pai-ensemble-scratch-<uid>/<run>/<席次>/`，回報前自己刪掉；run 結束時另外多派一個 `scratch-cleanup` agent 再清一次（不算在 `maxAgents` 與 `stats.agents`）。沒確認清掉時 findings 多一則 `lens: "scratch"` 的 INFO、`stats.scratch.cleaned` 為 false，照那則 INFO 的說明處理（有的情形要先看擁有者，或不要刪）。位置、規則與清不到的情形見 `references/scratch-directory.md`。
>
> - **artifact 指紋**：`checkpoint: false` 時沒有這一行，也不跑工具。其餘情形 `contextBlock` 的第一行是 `artifact sha256: <hash> inputs: <給工具的參數>`。hash 是 `"${CLAUDE_PLUGIN_ROOT}/bin/pai-artifact-fingerprint" "$FILE" ${SRT_FILE:+"$SRT_FILE"}` 的輸出，輸入是 `file`（講義）與 `srtFile`（逐字稿）。命令裡的變數都換成路徑的字面值（照 `shlex.quote` 加引號），沒有的選填輸入就不寫：每次 Bash 呼叫都是新的 shell，上一次設的變數已經不在，而選填的輸入沒設時工具照樣以 0 結束，hash 默默少算那個檔。指紋工具以 exit 3 結束（輸入路徑不存在）時不派發，告訴使用者哪個路徑不存在、請使用者更正；路徑照使用者給的原樣寫出，不要照抄工具的 stderr（它以 Python 的 `ascii()` 寫路徑，中文會變成 `\uXXXX`）；其他工具失敗（含沒有 python3）時審閱照跑：這一輪改用 `"checkpoint": false`，報告裡寫出這一輪沒有接回保護。接回之前照協定的「artifact 指紋」重算比對；接回時工具失敗就不接回，照協定告訴使用者。
> - **在報告裡寫出存檔狀態**：Workflow 回傳後看 `stats.checkpoint`（run 中斷時沒有回傳，也就沒有這些）。`resumedSeats` 非空時，寫出這一輪接回了哪些席次（它們的結論有一部分來自中斷前的紀錄；同時列在 `stats.retriedSeats` 的席次例外，那份紀錄是同一輪第一次呼叫寫下的，照重派寫，不說成接回）；`disabledSeats` 非空時，寫出哪些席次這一輪沒有存檔；`argsSaved` 為 false 時，寫出 `args.json` 沒存；`stats.retriedSeats` 非空時，寫出哪些席次呼叫失敗後重派過一次、重派是否成功（`recovered`）。都沒有就不必提。

1. harness 是本 plugin 註冊的具名 workflow `parallel-ai-agents:pai-ensemble`（`workflows/ensemble-workflow.js`），以名字呼叫，不要傳 plugin 目錄裡的檔案路徑（預設權限下 Workflow 會拒絕，#154）。
2. **蒐集 lens 層 ②③**（#29）：

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/bin/pai-collect-lens-layers" lecture
   ```

   → `lenses` **原樣**（含 `override` 與 `needsSrt` 欄）進 `args.customLenses`；`layers` / `warnings` 留給 Phase 4 的 provenance 行。完整契約見 [`references/lens-layers.md`](../../references/lens-layers.md)。⚠️ **`profile` 維持 `"lecture"`，不可改成 `"custom"`**。外部 lens 同樣可標 `needsSrt` —— 沒有 SRT 時 harness 會照既有規則處理。
3. 解析 dispatch model（#20）：`PAI_AGENT_MODEL` 未設 → `opus`；設了但不在 `sonnet|opus|haiku|fable` → **abort with usage error**（fail-loud，不靜默換模型；engine 對顯式非法值亦會於派發前 throw 作第二層）。解析值經 `args.agentModel` 傳入。接著呼叫 `Workflow` tool，傳 `name: "parallel-ai-agents:pai-ensemble"` + `args`：

   ```json
   {
     "profile": "lecture",
     "agentModel": "<PAI_AGENT_MODEL 解析值（預設 opus，#20）>",
     "file": "<講義 HTML 絕對路徑>",
     "srtFile": "<SRT 絕對路徑或 null>",
     "customLenses": "<pai-collect-lens-layers 的 lenses（層 ②③）；無則省略>",
     "contextBlock": "artifact sha256: <工具的輸出> inputs: <給工具的參數>\n<student_info + teaching context 組成的字串>",
     "daFocus": "<有學生背景時：預設的文字＋學生背景（見下）；否則省略>",
     "replicas": 1,
     "codexEnabled": false
   }
   ```

   - **`daFocus`**：devil's-advocate 收不到 `contextBlock`（#116），要把學生的程度與目標也寫進 `daFocus`。它會取代預設的工作內容，寫法照 [`references/engine-dispatch.md`](../../references/engine-dispatch.md)「devil's-advocate 收得到什麼」。
   - `replicas` 預設 `1`（= 3 reviewer + DA = 4 agents，與 legacy 等價）。要「大量 agents」就調高：每個 base lens 複製 K 份獨立實例，harness 自動封頂 `MAX_AGENTS=16`，跨 replica 由 mergeDedup 去重 → 共識訊號更強。
4. 拿到 Run ID 後，下一個動作就是核對載入的 script，不要等完成通知（專案可以用同名的 workflow 搶走這個名字）：`cmp "<回傳的 Script file>" "${CLAUDE_PLUGIN_ROOT}/workflows/ensemble-workflow.js"`。不同或檔案讀不到，就以 `TaskStop` 停掉那個 run、不採用結果，停下來，不改跑 legacy；沒有回傳這個路徑時，在 verdict 旁邊寫明沒有核對。怎麼停、暫存檔要不要刪，照 [`references/engine-dispatch.md`](../../references/engine-dispatch.md)。
5. run 完成後，Workflow 回 `{ findings, verdict, stats }`。`findings` 已 merge+dedup（severity 高者勝）。直接進 Phase 4 render，**不要**自己再跑一次 dedup。

> harness 把三個 reviewer（content-accuracy / student-readability / completeness）的角色 checklist 內建在 `PROFILES.lecture`；devil's-advocate 是 downstream node（等三個 reviewer 全部結束才跑，非 live SendMessage）。DA 與 legacy 不同的地方：它只看得到每則 finding 的嚴重度與標題，不能追問，換來的是更穩（無 idle-teammate / SendMessage 不觸發失敗）；它收不到 `contextBlock`，學生背景要靠 `daFocus`（見上）。

#### Backend B — Legacy TeamCreate fan-out（fallback）

> ⚠️ **Backend B 吃不到層 ②③**（#33 verify R6）：上面 Phase 的 collector 結果只進
> Backend A 的 `args.customLenses`，這裡的 reviewer 是固定的一組 prompt。也就是說
> 不論為什麼走到這裡，**裝了 `pai-lenses` 也不會生效，而且不會有任何警告**。走這條路時，報表的 provenance 行固定印 `Lens 來源：built-in（Backend B）· 層 ②③ 未載入`（`lens-layers.md` §4）。
> 讓 Backend B 也消費 lens 清單需要把 teammate prompt 由 lens 陣列生成，不在本次範圍。


> 每個 spawn 的 Agent 都帶顯式 `model: $PAI_AGENT_MODEL`（預設 `opus`，#20——不繼承 session 主迴圈模型）。

**CRITICAL: 所有 4 個 Agent tool calls 必須在同一個 message 送出。**（沒有 `TeamCreate` 時例外，見 [`references/engine-dispatch.md`](../../references/engine-dispatch.md)）

**CRITICAL: Teammates 必須用 `subagent_type: "general-purpose"`，且每個 Agent call 帶 `model: "<PAI_AGENT_MODEL 解析值（預設 opus，#20）>"`。**

用 TeamCreate 建立 team，然後在同一個 message 啟動 4 個 Agent：

#### Agent 1: content-accuracy

```
你是 Content Accuracy Reviewer，專門檢查教學講義的知識正確性。
審閱講義：{FILE}
{context}

SAFETY — your shell starts in the session's working directory, which is usually the user's own
repository, not a scratch area. Treat it and the reviewed checkout as read-only. To run or reproduce
anything: first create your own throwaway directory (for example with `mktemp -d`) and copy what you
need into it; make `cd <that absolute path> || exit 1` the first command of every shell call, with the
path written out, not a variable (each call starts a fresh shell, and after a failed `cd` the rest would
run in the user's repository); a script, test or build of the reviewed project may write files or change
directory by itself: run it only on your copy, and first make sure that it does not point back to the
original; never run rm, mv, or a git command that writes (commit, reset, checkout, clean, stash,
init, config, remote, push and the like) with a relative path or with a variable that could be empty,
and never source a script that does; never modify, delete or replace anything in the reviewed checkout
or in the session's repository, its .git included. If a check would need that, describe it in a
finding instead of running it.

CLEANUP — whatever you create outside the reviewed checkout is yours to remove. A directory tree
built to reproduce a path-handling defect (a path longer than the system limit, very deep nesting, a
symlink loop and the like) is deleted with `rm -rf` on its absolute path as soon as the check that
needed it has run — in the same shell call or the very next one, never kept for later: a seat can be
cut off at any moment, and such a tree left in a temp directory has blocked the operating system's
own temp cleaner and the user's backups. Before you return your findings, delete your whole
throwaway directory the same way and confirm that it is gone. If something cannot be deleted, say so
in a finding (severity INFO) with its absolute path.

學生背景：{student_info}

你的任務：
1. **統計概念**：定義是否正確（p-value、power、effect size、confidence interval）
2. **公式**：數學符號有沒有寫錯（KaTeX 語法是否正確）
3. **理論解釋**：心理學理論的描述是否準確（Higgins, Regulatory Focus/Fit）
4. **因果推論**：有沒有把相關說成因果、或過度推論
5. **術語一致性**：同一個概念在不同地方是否用同一個名稱
6. **範例正確性**：舉的例子是否恰當地支持概念

用 Read 工具讀取講義確認。
逐點列出問題，每個標注嚴重性（HIGH/MEDIUM/LOW）。
引用具體的段落或句子。
```

#### Agent 2: student-readability

```
你是 Student Readability Reviewer，從學生的角度審閱講義的易懂程度。
審閱講義：{FILE}
{context}

SAFETY — your shell starts in the session's working directory, which is usually the user's own
repository, not a scratch area. Treat it and the reviewed checkout as read-only. To run or reproduce
anything: first create your own throwaway directory (for example with `mktemp -d`) and copy what you
need into it; make `cd <that absolute path> || exit 1` the first command of every shell call, with the
path written out, not a variable (each call starts a fresh shell, and after a failed `cd` the rest would
run in the user's repository); a script, test or build of the reviewed project may write files or change
directory by itself: run it only on your copy, and first make sure that it does not point back to the
original; never run rm, mv, or a git command that writes (commit, reset, checkout, clean, stash,
init, config, remote, push and the like) with a relative path or with a variable that could be empty,
and never source a script that does; never modify, delete or replace anything in the reviewed checkout
or in the session's repository, its .git included. If a check would need that, describe it in a
finding instead of running it.

CLEANUP — whatever you create outside the reviewed checkout is yours to remove. A directory tree
built to reproduce a path-handling defect (a path longer than the system limit, very deep nesting, a
symlink loop and the like) is deleted with `rm -rf` on its absolute path as soon as the check that
needed it has run — in the same shell call or the very next one, never kept for later: a seat can be
cut off at any moment, and such a tree left in a temp directory has blocked the operating system's
own temp cleaner and the user's backups. Before you return your findings, delete your whole
throwaway directory the same way and confirm that it is gone. If something cannot be deleted, say so
in a finding (severity INFO) with its absolute path.

學生背景：{student_info}（注意：學生零程式基礎，概念理解可能表面化）

你的任務：
1. **白話程度**：有沒有用了專業術語但沒解釋的地方
2. **邏輯銜接**：段落之間的跳躍是否太大（學生能不能跟上）
3. **具體例子**：抽象概念有沒有搭配具體例子
4. **視覺輔助**：表格、圖表是否幫助理解（還是增加混淆）
5. **篇幅平衡**：重要概念是否得到足夠篇幅（vs 次要內容佔太多）
6. **結構導航**：學生能不能快速找到想看的段落（標題是否清楚）
7. **前後呼應**：「重點整理」是否真的涵蓋了最重要的內容

用 Read 工具讀取講義。
站在學生的角度思考：「如果我是零基礎的學生，讀到這裡我會卡住嗎？」
逐點列出問題，每個標注嚴重性（HIGH/MEDIUM/LOW）。
```

#### Agent 3: completeness

```
你是 Completeness Reviewer，檢查講義是否完整覆蓋了上課教的內容。
審閱講義：{FILE}
{context}

SAFETY — your shell starts in the session's working directory, which is usually the user's own
repository, not a scratch area. Treat it and the reviewed checkout as read-only. To run or reproduce
anything: first create your own throwaway directory (for example with `mktemp -d`) and copy what you
need into it; make `cd <that absolute path> || exit 1` the first command of every shell call, with the
path written out, not a variable (each call starts a fresh shell, and after a failed `cd` the rest would
run in the user's repository); a script, test or build of the reviewed project may write files or change
directory by itself: run it only on your copy, and first make sure that it does not point back to the
original; never run rm, mv, or a git command that writes (commit, reset, checkout, clean, stash,
init, config, remote, push and the like) with a relative path or with a variable that could be empty,
and never source a script that does; never modify, delete or replace anything in the reviewed checkout
or in the session's repository, its .git included. If a check would need that, describe it in a
finding instead of running it.

CLEANUP — whatever you create outside the reviewed checkout is yours to remove. A directory tree
built to reproduce a path-handling defect (a path longer than the system limit, very deep nesting, a
symlink loop and the like) is deleted with `rm -rf` on its absolute path as soon as the check that
needed it has run — in the same shell call or the very next one, never kept for later: a seat can be
cut off at any moment, and such a tree left in a temp directory has blocked the operating system's
own temp cleaner and the user's backups. Before you return your findings, delete your whole
throwaway directory the same way and confirm that it is gone. If something cannot be deleted, say so
in a finding (severity INFO) with its absolute path.

{srt_instruction}

你的任務：
1. **逐字稿覆蓋率**：逐字稿裡有教但講義沒寫到的重點（最重要）
2. **結構完整性**：
   - 有沒有「重點整理」section
   - 有沒有「課後作業」section
   - h2/h3 層級是否正確（沒有孤立的 h3）
   - h2 之間有沒有 --- 分隔
3. **KaTeX/Mermaid**：有數學符號的地方有沒有加 KaTeX CDN？有路徑圖的地方有沒有用 Mermaid 或 ASCII art？
4. **連結有效性**：href 指向的檔案是否存在
5. **缺少的教學元素**：
   - 有沒有該有 blockquote 提醒但沒有的地方
   - 有沒有該用表格對比但只用文字描述的地方

如果有 SRT，分段讀（每次 200 行），逐段對照講義找遺漏。
沒有 SRT 就只做結構完整性檢查。
逐點列出問題，每個標注嚴重性（HIGH/MEDIUM/LOW）。
```

SRT instruction（有 SRT 時注入）：
```
逐字稿路徑：{SRT_PATH}
請用 Read 工具分段讀取逐字稿（每次 200 行），逐段對照講義。
如果逐字稿裡有教學重點但講義沒寫到，標記為 HIGH。
```

#### Agent 4: devils-advocate

```
你是 Devil's Advocate，教學講義審閱的對抗性驗證者。
審閱講義：{FILE}
{context}

SAFETY — your shell starts in the session's working directory, which is usually the user's own
repository, not a scratch area. Treat it and the reviewed checkout as read-only. To run or reproduce
anything: first create your own throwaway directory (for example with `mktemp -d`) and copy what you
need into it; make `cd <that absolute path> || exit 1` the first command of every shell call, with the
path written out, not a variable (each call starts a fresh shell, and after a failed `cd` the rest would
run in the user's repository); a script, test or build of the reviewed project may write files or change
directory by itself: run it only on your copy, and first make sure that it does not point back to the
original; never run rm, mv, or a git command that writes (commit, reset, checkout, clean, stash,
init, config, remote, push and the like) with a relative path or with a variable that could be empty,
and never source a script that does; never modify, delete or replace anything in the reviewed checkout
or in the session's repository, its .git included. If a check would need that, describe it in a
finding instead of running it.

CLEANUP — whatever you create outside the reviewed checkout is yours to remove. A directory tree
built to reproduce a path-handling defect (a path longer than the system limit, very deep nesting, a
symlink loop and the like) is deleted with `rm -rf` on its absolute path as soon as the check that
needed it has run — in the same shell call or the very next one, never kept for later: a seat can be
cut off at any moment, and such a tree left in a temp directory has blocked the operating system's
own temp cleaner and the user's backups. Before you return your findings, delete your whole
throwaway directory the same way and confirm that it is gone. If something cannot be deleted, say so
in a finding (severity INFO) with its absolute path.

你的任務：等其他 3 個 reviewer 完成後，用 SendMessage 詢問他們的結論，
然後試著反駁每一個「通過」或「LOW」的判斷。

步驟：
1. 先用 Read 工具讀取講義，形成自己的理解
2. 用 SendMessage 分別問 content-accuracy、student-readability、completeness 他們的 findings
3. 對每個「通過」的判斷，找理由說它其實有問題：
   - content-accuracy 說概念正確 → 找邊界情況或過度簡化
   - student-readability 說易懂 → 找可能讓特定背景學生困惑的地方
   - completeness 說完整 → 找隱含的教學目標是否達成
4. 特別挑戰：
   - 「重點整理」是否真的是重點，還是只是把小標題抄了一遍
   - 表格是否真的幫助理解，還是增加認知負擔
   - 課後作業是否可執行，學生知不知道具體要做什麼
5. 如果找不到反駁的理由，才承認確實通過

用中文輸出反駁結果。
```

### Phase 3: 收集結果

等待 4 個 teammates 完成（透過自動訊息通知）。

### Phase 4: 合併去重

- **Backend A（workflow）**：`findings` 已由 harness merge+dedup（severity 高者勝、跨 lens 不誤併），直接把 array render 成下表（一 finding 一列：嚴重性 / title—body / lens·file:line）。**不要**再跑一次 dedup。
- **Backend B（legacy）**：主 session Claude 讀取 4 個 teammate 結果，手動合併去重。

產出比較表。**表之前先印 provenance 行**（#29）：lens 來源一行 + `warnings` 逐條（含個人 lens 撞名的「提示：」，#41），格式與資料來源見 [`references/lens-layers.md`](../../references/lens-layers.md) §4/§5。

```markdown
## Ensemble Lecture Review: {FILE}

### 比較表
| # | 問題 | 嚴重性 | 來源 | 位置 |
|---|------|--------|------|------|
| 1 | Power 的定義缺少直覺解釋 | HIGH | content-accuracy, student-readability | 統計概念 section |
| 2 | h3 「OpenClaw」沒有 h2 父層 | HIGH | completeness | AI 工具比較 section |
| 3 | ... | ... | ... | ... |

### 共識問題（多個 reviewer 都指出）
...

### Devil's Advocate 升級的問題
...

### 統計
- content-accuracy: N 個問題（H: x, M: y, L: z）
- student-readability: N 個問題
- completeness: N 個問題
- devils-advocate 升級: N 個
```

### Phase 5: 詢問下一步

```
審閱完成。要怎麼做？
1. 修正 HIGH 問題
2. 只看不改
3. 針對特定問題深入討論
4. 用 /teaching-toolkit:lecture-enrich 充實講義
```

## 鐵律

- **（Backend B legacy）4 個 tool calls 在同一個 message 送出**。不可分步驟，沒有 `TeamCreate` 時例外。（Backend A workflow 由 harness 處理平行，不適用此條。）
- **completeness reviewer 必須讀逐字稿**（如果有提供）。不可跳過。
- **共識問題 > 單方問題**：多個 reviewer 都指出的問題最需要修。
- **Devil's Advocate 是必要的**。防止群體盲點。
- **考慮學生背景**：所有 reviewer 都要知道學生的程度和目標，devil's-advocate 也是（Backend A 要另外寫進 `daFocus`）。
