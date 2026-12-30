# 三層 lens 疊加（#29）

所有審閱用的 ensemble skill 的 lens 集合由**三層**疊出來。這份文件是五個 skill（四支 `ensemble-*-review` ＋ `ensemble-compose`）共用的契約 ——
**要改行為就改這裡**，不要在個別 SKILL.md 裡各寫一份（三份文案會漂移，那正是 #29
診斷時記下的風險）。同 `codex-governance.md` 的引用模式。

| 層 | 來源 | 誰讀它 |
|---|---|---|
| ① built-in | `workflows/ensemble-workflow.js` 的 `PROFILES` | **harness 自己**（workflow runtime 無檔案系統，讀不到任何 CSV） |
| ② lens pack | `pai-lenses` plugin 的 `lenses/<profile>.csv` | skill（Phase 2） |
| ③ user | `~/.claude/pai-lenses/<profile>.csv` | skill（Phase 2） |

層 ① 由 harness 供給，層 ②③ 由 skill 蒐集後經 `args.customLenses` 送進去。**陣列順序即優先序**。

## 我想加一條 lens，該去哪？

| 你的情況 | 去哪 | 怎麼做 |
|---|---|---|
| 只想自己用 | 層 ③ user | 編 `~/.claude/pai-lenses/<profile>.csv`，立即生效，不必發布 |
| 想貢獻，且是**既有** profile 的 lens | 層 ② lens pack | 編 `plugins/pai-lenses/lenses/<profile>.csv` + bump **兩處** version（`plugin.json` 與 `marketplace.json` 對應 entry）|
| 想貢獻，且需要**新 profile** | 層 ① built-in | 改 `workflows/ensemble-workflow.js` 的 `PROFILES` → 跑 `references/regen-builtin-lenses.sh` → bump 兩處 version（**有機械閘門**：`PROFILES` 求值後有任何差異——含 focus 錯字、profile 級欄位——而主 plugin 版本沒增加，CI 紅，#42）|
| 要**修改或刪除**一條既有的 built-in lens（含 focus 純錯字、改順序、profile 級欄位）| 層 ① built-in | 同上一列：改 `PROFILES` → regen → bump 兩處 version。**同一道機械閘門**——它比的是 `PROFILES` 求值後的整份值，不分新增或修改；純錯字也算（focus 是 reviewer 逐字讀的 prompt），沒有豁免旗標，#42 |
| 想貢獻，且要**取代**一條既有 lens（`override`）| 層 ② lens pack | 同上，但 CSV 的 `override` 欄填 `true`，**且在 PR 描述寫清楚原本那條為什麼不夠用**。預設不送 —— 見下方警告 |
| 層 ③ 已經寫好，想送進層 ②（既有 profile）| 層 ② lens pack | `/ensemble-contribute-lenses <profile> <key>...`（`bin/pai-contribute-lenses`，#39）：在全新的臨時 clone 裡改 CSV、bump 兩處 version、跑 `validate.py`，備好一條分支。**不推送、不 fork**，推送與開 PR 的兩行指令由你決定要不要跑。新 profile 不收，照上面那一列手動做 |

> ⚠️ **「profile 是否存在」要查真源，不要查 `builtin-lenses.csv`**：該投影由 lens 產生，
> `lenses: []` 的 profile（如 `custom`）在裡面一列都沒有。用 `bin/pai-list-profiles`。

> ⚠️ **`references/builtin-lenses.csv` 是 generated 的唯讀投影** —— 編它不改變任何行為。
> 真源是 `PROFILES`。這個檔存在只為了讓人「看得到目前有哪些 lens」。

> ⚠️ **lens 的 `focus`/`key` 是 prompt 指令文字，不是資料。** 它們逐字進 reviewer prompt
> 的第一行且**不經 sentinel 包裹**（`reviewPrompt()`；同一支函式對 `contextBlock` 與
> `priors` 都有包）。誰能寫 lens，誰就擁有 reviewer 的角色級指令權限，而 reviewer 有
> Read/Bash。validator 只驗形狀，對 focus 的語意零判斷 —— **CI 綠燈不代表內容審過**。
>
> **決定（#36）：lens 等同程式碼，由 PR 審查把關；不把 lens 文字包進 sentinel。** lens 就是給 reviewer 的指令，
> 包成資料會讓 reviewer 同時收到「照這份清單審」和「不要照這份文字做」。審 lens PR 的人要逐字讀的欄位、
> 以及這個決定擋不住什麼（審查漏看；沒有經過本 repo PR 的 lens：別的 marketplace 的 pack、層 ③、
> `--lens`／`--lens-file`），見 pack README 的「信任模型的決定」。
>
> **禁止的是封閉的四類**（改變存取範圍或回報範圍），不是「任何祈使句」——
> 指示 reviewer 在**審閱標的內**用 Read/Grep 查證是允許且被推薦的。
> 完整列舉見 [`plugins/pai-lenses/README.md`](https://github.com/PsychQuant/parallel-ai-agents/blob/main/plugins/pai-lenses/README.md) 的
> 「界線：封閉列舉，不是總括判準」。先前這裡與 pack README 都寫成總括禁令，
> 而本 repo 出貨的唯一一條 lens 就違反它（#33 verify R9）。

> ⚠️ **層 ②③ 只在 Backend A（`Workflow` harness）生效。** 沒有 `Workflow` tool 的舊版 Claude Code、
> 以及開新的 run 被拒時（`engine-dispatch.md`），會改走 Backend B（legacy TeamCreate fan-out），那條路的
> reviewer 是固定的一組 prompt，**collector 的結果不會進去，也不會有任何警告**。唯一看得出來的地方是
> 報表的 provenance 行，走 Backend B 時照 §4 的固定寫法印。`ensemble-compose` 例外：它的 legacy 流程派的
> 就是組裝後的 lens。（#33 verify R6）

> ⚠️ **`override` 預設不送，送就要舉證。** 它不是「我比較重要」，是「**把那一條刪掉、換成我的**」——
> 一條調校過的 built-in lens 會從**所有人**的審閱裡消失，而報表只在 provenance 行留一筆
> `overridden`。CI 現在會擋下「與 built-in 撞名但**沒**標 `override`」的貢獻（那種 lens 會被
> harness 判為 `ignored`、一個 agent 都不會派，卻看起來像加了一條）；但**標了 `override`
> 的貢獻機械上一律放行** —— 該不該取代是人的判斷，閘門只保證那個決定是顯式的。
> Reviewer 請把它當成刪除既有 lens 的 PR 來審。

> ⚠️ **新 profile 不能只靠 lens pack**：CSV 描述得了 lens，描述不了 profile 級的
> `title` / `daFocus` / `codexDefault`。harness 的 `PROFILES` 沒有該 key 時，用它呼叫會回
> `unknown ensemble profile` 且 **0 個 agent 被派出**，workflow 卻仍「成功」結束。

## Skill 該做的事

### 1. 蒐集（Phase 2，呼叫 Workflow 之前）

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/bin/pai-collect-lens-layers" <profile>
```

`<profile>` = 該 skill 的 profile 名（`code` / `academic` / `lecture` / `minutes`；`ensemble-compose`
用 `--base` 的值，預設不帶則跳過本步）。

輸出：

```json
{
  "lenses":   [{"key":"…","focus":"…","needsSrt":true?,"override":true?,"_layer":"pack"|"user"}],
  "layers":   [{"name":"pack"|"user","path":…,"version":…,"status":"…"}],
  "warnings": ["…"]
}
```

`layers[].path` 是給程式用的完整路徑，含帳號名，**不要印進報表**；`warnings` 裡的家目錄已經寫成 `~`，照原文印。

把 `lenses` **原樣** append 進 `args.customLenses`（`override` 欄必須保留 —— 它就是取代語意的載體；
`_layer` 留著無妨，harness 只讀 `key`/`focus`/`needsSrt`/`override`）。若 skill 另有自己的
custom lens（`--lens` / `--lens-file`），那些排在**後面**：撞名時先到的勝，所以與層 ②③ 同 key 的那一條不會派出，
要取代就用 `--lens-file` 並標 `override`（`--lens` 沒有這個寫法），或換一個 key。沒派出的條目照 §4 列出。

### 2. `profile` 維持原值 —— 不要改成 `"custom"`

```json
{ "profile": "code", "customLenses": [ …層 ②③… ] }
```

**這一點是刻意的，不是疏漏。** 把 profile 換成 `"custom"` 會讓 built-in lens 不再是 baseline，
連帶換掉 `profile.title` —— 而 title 被寫進 reviewer、devil's-advocate、Codex 三種 prompt 的
四個位置，且**沒有 `args` 覆寫路徑**。改了之後每次審閱都會對所有 agent 自稱「自訂 ensemble」，
是安靜的 prompt 品質退化。

### 3. 撞名判定全在 harness，skill 不去重

- 預設 **first-wins**：同 key 時先到的勝（built-in → include → 層 ② → 層 ③）
- CSV 標了 `override`（`1`/`true`/`yes`）的才**原位取代**先前同 key 的 lens
- 因此層 ③ 要蓋層 ② 同樣需要 `override` —— 判定對象是**當前累積集合**，不是 built-in

單一去重點才不會兩邊語意漂移。skill 只搬運。

### 4. 報表印 provenance 行

合併/報表階段（`code` / `academic` / `lecture` 為 Phase 4；`ensemble-minutes-review` 與 `ensemble-compose` 為 Phase 3）在 findings 表**之前**印一行：

```
Lens 來源：built-in <n> 條 · pack <version> +<a>/⊕<b> · user +<c>/⊕<d>
（⊕ = 覆蓋，被覆蓋者：security←pack）
```

資料來自兩處：`pai-collect-lens-layers` 的 `layers`（哪幾層在、版本多少）與 harness 回傳的
`stats.lensProvenance`（每個 lens 的處置：`added` / `overridden` / `ignored`，被 `maxAgents` 切掉的另有一筆 `dropped`；`overridden` 的 `overrodeFrom` 是**被取代的那一條**
原本的來源：`builtin` / `include` / `custom`）。

**走 Backend B 時**沒有 `stats.lensProvenance`，層 ②③ 也沒有載入。固定印這一行，不要拿 collector 的輸出填：
`Lens 來源：built-in（Backend B）· 層 ②③ 未載入`。`ensemble-compose` 的 legacy 流程派的就是組裝後的 lens，
照本節的模板印實際派出的那些，並寫明走的是 legacy 流程。

pack 與 user 的拆分**不能**直接從 `stats.lensProvenance` 讀：harness 看不到 `_layer`，層 ②③ 的條目
一律是 `origin: "custom"`（skill 自己的 `--lens` / `--lens-file` 也是）。harness 依 `customLenses` 的順序
逐條記錄，所以**依順序配對**：第 i 筆 `origin === "custom"` 的條目對應 `customLenses[i]`，取其 `_layer`
（沒有 `_layer` 的是 skill 自己的 `--lens` / `--lens-file`）。
配對的前提 —— harness 在下列情況**不留** provenance 條目，配對會錯位：
(a) 該 key 在 `disableLenses` 裡；(b) 該條的 `key` 或 `focus` 不是字串、或 `trim()` 後為空
（`workflows/ensemble-workflow.js` 的 `customs` 過濾，安靜丟掉、不警告）。
因此先拿掉 `action === "dropped"` 的條目（見下），`customLenses` 也先拿掉 key 在本輪 `disableLenses` 裡的那幾條（`ensemble-academic-review` 的停用旗標），
再比條數：令 `N` = `customLenses` 剩下的條數、`C` = `origin === "custom"` 的條目數。

- `C === N` → 依序配對。
- `N > 0` 且 `C === 0` → 這**不是**歸屬問題，是層 ②③ 整批沒進 harness（典型成因：`customLenses` 被傳成
  字串 —— harness 對非陣列一律當成沒給）。印警告 `⚠️ 層 ②③ 未進入 harness`，不要印成 `+0/⊕0`。
  `stats.agents` 在這種情況下與「沒裝 pack」一模一樣，拿 harness 自己回傳的 lens 數與 replicas 去驗算
  `stats.agents` 永遠對得上，驗不出這件事。
- 其他（`0 < C ≠ N`）→ 不要硬配，改印層 ②③ 的合計並註明條數不符。

**被上限切掉的 lens 多一筆 `dropped`。** harness 先記 provenance，之後才依 `maxAgents` 從 lens 集合**尾端**切
（新增的層 ③ 排最後、先被切），並為每條被切的 lens 在陣列最後再記一筆 `action: "dropped"`；原本那筆 `added`／`overridden` 還在。
所以上面的配對與條數都要先拿掉 `dropped`，否則 `C` 會比 `N` 多、配對整個放棄；key 有 `dropped` 條目的就是被切掉的。這些要印成 `✂`（不是 `+`），並警告哪幾條層 ②③ lens 被切。

**同一條 built-in 被 pack 與 user 都 override** 時會有兩筆 `overridden`（第一筆 `overrodeFrom: "builtin"`、
第二筆 `overrodeFrom: "custom"`）；實際在跑的是**該 key 最後一筆** `overridden` 的那一層，警告要點名它。
那一筆帶 `sameAsBuiltin: true` 時，在跑的內容（`focus` 與 `needsSrt`）和這個 profile 的同名 built-in 相同，檢查沒有少，
不印「built-in 被取代」的警告（#41）。

**沒派出的 lens 要列出來。** `action === "ignored"` 的條目（和排在前面的 lens 撞名，一個 agent 都沒派）在 `warnings` 之後逐條印，句尾寫做得到的辦法：

- `origin === "custom"`：`⚠️ <來源> 的 lens「<key>」與既有 lens 撞名且沒標 override，本次沒有派出；<怎麼辦>`。來源依上面的配對
  （`pack`／`user`；沒有 `_layer` 的是 `--lens`／`--lens-file`），配不了對就只印 key、不寫怎麼辦。`user` 與 `--lens-file` 的寫
  `要取代它就在 CSV 那一列標 override`；`pack` 的 CSV 是安裝出來的副本，改了也留不住，寫 `要取代它就把那一列抄進 --lens-file 的 CSV 並標 override`
  （沒有這個旗標的 skill 寫 `抄進 ~/.claude/pai-lenses/<profile>.csv 並標 override`）；
  以 `--lens` 給的沒有地方標，寫 `要取代它就改放進 --lens-file 的 CSV 並標 override`。
- `origin` 是 `include` 的（只有 `ensemble-compose` 有）：`⚠️ --include 的 lens「<key>」與排在前面的 lens 撞名，本次沒有派出；要跑這一條就拿掉先到的那條，或把這一條的 focus 與 needsSrt 抄進 --lens-file 的 CSV（同一個 key 標 override 是取代，換一個 key 是兩條都跑）`。
  不要叫人改用 `--lens`：它沒有地方標 `needsSrt`，會派出一條不對照逐字稿的 `completeness`。抄過去的那條不帶 `lecture.completeness` 另有的「講義沒寫到就標 HIGH」，要的話一併寫進 focus。
  先到的就是同一條內建 lens 時（例如 `--base code --include code.security`）它已經跑了，不印。這些條目不參與上面 `customLenses` 的配對，也不算進 `C`。

報表上**實際印出來**的「提示：」（§5）已經點名的個人 lens 不重複列。照 §5 不印的提示不算，那條照列。

**標了 `override` 卻沒取代到任何一條，也要列出來。** `customLenses` 那一條標了 `override`、它的處置卻是 `added`：沒有同名的 lens
可以取代，它變成多跑的一條，原本想取代的那條也照跑，多半是 key 打錯。印
`⚠️ <來源> 的 lens「<key>」標了 override，但沒有同名的 lens 可以取代；確認 key 有沒有打錯`。來源的寫法同上。

`ensemble-minutes-review` 的 Phase 3 有逐欄的來源表與上述各警告的文案。

**沒裝 lens pack 時這行仍要印**（只會顯示 built-in），這樣「今天的報表跟昨天不同」永遠有據可查 ——
量測儀器換了刻度卻不說，是 eval 數字不可比的根源。

### 5. 警告照實印

`warnings` 非空 → 在 provenance 行下方逐條列出。**缺席是靜默的，損壞不是**（spec D5）：

| status | 意思 | 印警告？ |
|---|---|---|
| `absent` | 沒裝 / 沒這個檔 | ❌ 靜默 |
| `ok` | 正常 | ❌ |
| `empty` | 檔案在、卻解析出 0 條（多半 header 打錯） | ✅ |
| `corrupt` | 檔案在、卻讀不到（權限、懸空的 symlink、不是一般檔），或解析器非零退出（編碼壞、含 NUL、少一個右引號、某一列的欄位數多於 header，或 `needsSrt`／`override` 是認不得的值） | ✅ |
| `unversioned` | 裝了 `pai-lenses` 但無可載入的 semver 目錄（`plugin.json` 缺 `version`，或目錄被略過） | ✅ |
| `ambiguous` | 最高 semver 有兩個以上**非孤兒**目錄同序（只差 build metadata，或跨 marketplace 同版本），**且它們的 `lenses/` 不是逐檔相同** → 本層略過（#56、#78） | ✅ |

**個人 lens 撞名或內容相同的提示（#41）**也走 `warnings`，以「提示：」開頭，五個 skill 都照上面的規則原文逐條印
（有三種情形不印，見下方「沒有比的」）。它與層的 `status`
無關（`ok` 也會有），不是損壞：

| 層 ③ 的一條 lens，和內建清單或已安裝的 pack 裡的一條比 | 提示 |
|---|---|
| 同 key、內容相同（標不標 `override` 都一樣） | 已收錄，本機可刪 |
| key 不同、內容相同（標不標 `override` 都一樣） | 已收錄，本機可刪；寫出公共層那條的名字。兩條都會派，同一份清單審兩次 |
| 同 key 的那條內容不同，但和**另一個 key** 的公共 lens 內容相同（收錄時改了名字） | 已收錄，本機可刪；寫出那條的名字。沒標 `override`：本機這條沒有跑，刪掉後不變。標了：同一份清單審兩次，被它取代的那條不見了，刪掉後恢復 |
| 同 key、內容不同，別的 key 也沒有相同的，沒標 `override` | 沒生效，要取代請標 override |
| 同上，標了 `override` | 不提示（它正在取代那一條） |

- **只提示。** collector 不刪、不改任何檔案，`lenses` 也照舊原樣輸出。
- **「內容相同」比 `key`、`override` 以外的每一個欄位**，也就是 `focus` 與 `needsSrt`。`needsSrt` 不同就是不同：
  它只決定 prompt 要不要叫 reviewer 逐段對照逐字稿，不決定讀不讀得到（`minutes`／`lecture` 的每一條 lens 都看得到
  逐字稿的路徑，在 `contextBlock` 的第一行）。`override` 不算，它決定要不要取代，不決定 reviewer 收到什麼。
  比的是 CSV 解析後的值，所以引號寫法、欄位順序、BOM、換行符號（CRLF／LF）、整段文字頭尾的空白與換行都不算差異；
  其餘逐字比，差一個標點、全形半形或中間某一行的行尾空白就是不同。
- **比的對象是實際在跑的那一條**：同一個 key 在內建與 pack 都有時，pack 標了 `override` 就和 pack 的比，沒標就和內建的比。
  所以「已收錄」表示刪掉本機那條之後，這份內容照樣有人審：同 key 時跑的 lens 不變，換了 key 時少掉重複的那一份，
  被它取代的公共 lens 會恢復。和 pack 相同、但 pack 那條自己也被內建擋下時，那份內容沒在跑，說的是「沒生效」。
- **提示裡的 key 是顯示用的**：壓成一行，看不見的字元換成 `�`，超過 80 字元截斷；`lenses` 裡的 key 不動。
  同一個個人檔裡這個 key 不只一條時，提示寫出是第幾條（不算標題列與缺 `key`／`focus` 的列），只指那一條。
- **沒有比的**：collector 只知道 profile，不知道這一輪的其他參數，所以下面三種情形上一條不保證成立，由 skill 的報表段處理：
  - `ensemble-compose` 的 `--include`、`--lens`、`--lens-file`。include 的 lens 排在層 ②③ 之前，會佔掉同名的 key；
    `--lens-file` 標了 `override` 的列排在之後，會取代同名的 lens。提示提到的 key 與它們同名時不印那條提示。
    `--lens` 與沒標 `override` 的列不會動到層 ②③。被 include 擋下的個人 lens 沒有提示，由 §4「沒派出的 lens 要列出來」列出。
  - `disableLenses`（`ensemble-academic-review` 的 `--no-numeric`／`--no-references`）。被停用的 key 每一層都不跑，標了
    `override` 也一樣，而且不留 provenance；提示提到的 key 被停用時不印那條提示，改印「本輪停用」。
  - `maxAgents`（五個 skill 都可能）。提示寫出「名字不同的 lens」、而那一條在 `stats.lensProvenance` 有 `dropped` 條目時，它沒有跑，
    「它照跑」「那一條照跑」不成立，照著刪掉個人那條，這份內容就沒有人審。不印那條提示，改印
    `個人 lens「<key>」這一輪沒有比對：內容相同的「<被切掉的 key>」被 maxAgents 切掉，沒有跑`。

  另外也沒有比：同一個個人檔裡自己重複的 key；`ambiguous`／`unversioned` 而沒載入的 pack。內建清單讀的是
  `references/builtin-lenses.csv`，讀不到時多一條警告，只和 pack 比。

`empty` 與 `unversioned` 是刻意加的防安靜失敗：前者會讓一個存在的檔案什麼都不貢獻，
後者會讓「裝了但定位不到」看起來像「沒裝」。
`ambiguous` 則是不讓排序替使用者決定載入哪一份 pack（修法前：同 marketplace 內的打平由 readdir 順序決定，
跨 marketplace 的打平固定取 marketplace 名字母序第一個）。警告會列出同序的目錄、依 marketplace 分組的份數與補救指令：
選定要保留的 marketplace，對**其餘每一個**執行 `/plugin uninstall pai-lenses@<marketplace>`；保留的那個若仍有多份
（只差 build metadata —— 多半是不同 scope 各裝一份），再到多餘的 scope 移除或更新到同一版，**直到只剩一份**
（或剩下的幾份 `lenses/` 逐檔相同）。cache 是整台機器共用的，那一份可能是**別的專案**以 `project`／`local` scope 裝的：
在目前的專案執行 uninstall 會失敗，要到那個專案的目錄加 `--scope project`（或 `local`）執行；專案路徑見 plugins 目錄裡
`installed_plugins.json` 的 `projectPath`。

**打平但內容相同 → 直接載入，不是 `ambiguous`（#78）**：同序的幾份若 `lenses/` 正下方的檔案集合相同、每個檔位元組相同，
載入哪一份結果都一樣，所以 collector 取**路徑序第一份**（`cache/<marketplace>/pai-lenses/<version>` 排序後的第一個），
status 照常（`ok`；這個 profile 沒有 CSV 則是帶版本的 `absent`）、**不印警告**；`layers[].version`／`path` 回報的就是
被選中的那一份（只差 build metadata 時，版本字串是那一份的實際目錄名）。規則：

- 比的是**整個 `lenses/`**，不是當下這個 `<profile>` 的那一個檔 —— 否則同一組安裝對 `code` 是 `ok`、對 `academic` 是 `ambiguous`。
- 要**全部**同序的目錄都相同才算；三份裡兩份相同、一份不同仍是 `ambiguous`。
- 位元組相同才算（只差換行符號或欄位順序也算不同）。
- **證明不了就當成不同**：`lenses/` 本身是 symlink、底下任一項是 symlink／子目錄／特殊檔、或讀不到（權限）→ 維持 `ambiguous`，
  警告會寫「無法逐檔比對」與是哪一個路徑。不跟著 symlink 去證明「其實相同」。
- 幾份的 `lenses/` 都是空的或都不存在，也算相同（都不供給任何 lens）。

provenance 行的 pack 段（補充 §4 的模板，依 `layers[]` 裡 pack 那一列的 `version` 與 `status`）：

| `version` | `status` | 印法 | 例 |
|---|---|---|---|
| 有值 | `ok` | `pack <version> +<a>/⊕<b>`（§4 模板） | `pack 0.2.0 +3/⊕1` |
| 有值 | `absent`／`empty`／`corrupt` | `pack <version>（<status>）` —— 裝了這一版，但這個 profile 沒有可用的 CSV | `pack 0.2.0（absent）` |
| `null` | `absent` | 不印 pack 段（沒裝；§4「只會顯示 built-in」） | — |
| `null` | `ambiguous`／`unversioned` | `pack <status>（略過）` | `pack ambiguous（略過）` |

`version` 為 `null` 時**不可**照模板硬印 —— 會變成 `pack null +0/⊕0`，看起來像「裝了、貢獻 0 條」而不是
「這層沒載入」；反過來，`version` 有值時也不可只印 `pack <status>`，會丟掉「裝了哪一版」。警告本身照上表逐條印。

**孤兒目錄不算安裝**：Claude Code 在版本目錄不再被任何安裝引用時（update 換版、uninstall）會在
`~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/` **正下方**寫一個 `.orphaned_at` 檔，約 7 天後才刪。
collector 略過帶這個檔的目錄（以 lstat 探測，懸空的 symlink 也算）：它不參與選版、不參與打平；只剩孤兒時層 ② 回
`absent`（已解除安裝，靜默）。

**略過但會警告的目錄**（#56 verify R2）：版本目錄本身是 symlink、解析後落在 cache 之外（例如 marketplace 目錄是指向別處的
symlink）、或無法判斷是否為孤兒（目錄不可搜尋 → 探 `.orphaned_at` 得 EACCES）。這些目錄不參與選版，所以**可能改變選到的版本**
（被略過的也許正是最高版）—— 每一個都印警告點名。若非孤兒的目錄全被略過，status 是 `unversioned`、警告說明「全部被略過」。
marketplace 目錄本身看不進去時也一樣警告並略過（連裡面有沒有 pack 都不知道，所以只有它時 status 是 `absent`）。
這些情況都不中斷：exit 0，層 ③ 照常蒐集。

版本目錄以 semver 2.0.0 **整串**比對（`9.9.9.bak`、`01.0.0` 不是版本），排序依 §11（`0.3.0-rc.1` < `0.3.0`、
`rc.9` < `rc.10`、`1.0.0-A` < `1.0.0-a`），與 `pai-lenses` 的 `scripts/validate.py` 同一套；比較的是**原始目錄名**（不做
大小寫或空白正規化），`layers[].version` 回報的也是實際目錄名。
Claude Code 建目錄時把版本裡的 `+` 換成 `-`（2.1.358 實測）：`1.0.0+build.5` 裝成 `1.0.0-build.5`，在這裡就是 prerelease，低於 `1.0.0`。
所以 pack 的版本不能帶 build metadata（`validate.py` 會擋），上面說的「只差 build metadata」只會出現在手工建的目錄。
數字只收 ASCII `[0-9]`（`9９.0.0` 不是版本）。注意 `9.9.9-not-a-real-version-just-a-prefix` **是**合法 semver
（prerelease `not-a-real-version-just-a-prefix`），依規則它就是高於 `1.0.0` —— 這不是缺陷，是 semver 本身。

**已知限制（待決，追蹤見 #78）：選版是「全 cache 最高者勝」，不看這台機器／這個專案實際啟用的是哪一份。**
cache 裡只要有非孤兒的版本目錄就會被納入挑選，不論是否啟用、屬於哪個 scope 或哪個 marketplace；版本較高者勝，
且**不會**有任何警告。例：
- 不同 marketplace 各裝了一份 `pai-lenses`、版本不同 → 版本較高者勝，不論哪一個是使用者想用的；
- 同一 marketplace 在不同 scope（`managed`／`user`／`project`／`local`）各裝了不同版本 → 版本較高者勝，不論目前專案套用哪個 scope；
- `/plugin disable pai-lenses`（或 settings 的 `enabledPlugins` 設 `false`）只關掉啟用、不移除安裝紀錄，目錄不會被標成孤兒
  → **停用的 pack 仍被載入**。
- 選中的版本目錄裡，`lenses/` 或 `<profile>.csv` 是指向 cache 之外的 symlink → 照樣跟著走、沒有警告（只有版本目錄自己是
  symlink 時才略過並警告）。

**信任面後果**：pack 的 `focus` 是 **role 級的 reviewer 指令**，不經 `dataBlock()` sentinel 包裹（見本文件開頭的信任警告
與 pack README）。而 `project`／`local` scope 的 `pai-lenses` 與其他 scope 共用同一個 `~/.claude/plugins/cache/`：
某個 repo 在自己的 `.claude/settings.json` 宣告一個 marketplace、裝了版本號 `99.0.0` 的 `pai-lenses`，這份目錄從此在全 cache
最高 —— **這台機器上每一個專案**的 ensemble 審閱都會載入它的 reviewer 指令，而不只宣告它的那個 repo。在上述產品決定落地前，
對來源不明的 marketplace 不要安裝 `pai-lenses`，並以報表的 provenance 行確認 pack 的版本是預期的那一份。

#78 列的兩個方向，目前的狀態：

- 「打平時內容相同就挑一份」**已做**（見上方 §5）。它只處理**打平**；上面三個例子都是版本**不同**的情況，仍然成立。
- 「讀 `~/.claude/plugins/installed_plugins.json`，只採用與目前專案 scope 相符、且啟用中的安裝」**尚未做，仍待決**。
  安裝紀錄檔的結構已經知道（Claude Code 2.1.358 實測，檔案自己寫 `"version": 2`）：`plugins["<plugin>@<marketplace>"]`
  是陣列，每筆有 `scope`、`installPath`、`version`，`project` scope 的另有 `projectPath`；設定檔的 `enabledPlugins` 是
  `"<plugin>@<marketplace>": true`／`false`。還缺兩件事的依據：「啟用中」怎麼從多個 settings 來源（使用者／專案／本機／
  受管）合併判定，以及 collector 執行時「目前專案」該怎麼認定。猜錯的後果是兩面的：判鬆了照樣載入停用或別的專案的 pack，判緊了使用者裝好的 pack 被安靜丟掉。

## Lens pack 的 CSV 格式

```csv
key,focus,needsSrt,override
perf,"檢查每個 hot path 的時間複雜度與不必要的重算",,
security,"（取代內建的 security lens）……",,true
```

- `key` / `focus` 必填，其餘可選；公共 pack 的 `key` 不能是 `checkpoint`、`codex`、`devils-advocate`、`harness`、`scratch`（harness 自己的席次名，
  報表上會分不出是誰說的）。個人層不擋，但一樣會分不出來
- `needsSrt` / `override` 用同一套判準（不分大小寫）：`1` / `true` / `yes` 是 true，`0` / `false` / `no` 與空白是 false，其他值整份檔案拒收，
  訊息點名第幾列。多半是 focus 的逗號沒包好，後半句掉進這兩欄。後半句剛好是這幾個值之一時（`key,看 A, true`）看不出來
- **一個 profile 一個檔**，profile 由檔名決定（`lenses/code.csv`）。層 ③ 也一樣，不合併成單一檔（#41 的決定）：
  兩層同格式，個人的檔可以整檔搬進 pack；代價是要寫好幾個 profile 時得分開編幾個檔
- 解析一律走 `bin/pai-parse-lens-csv`（BOM-safe、csv 模組、bats 覆蓋），**不可** naive split ——
  focus 是含逗號與中文標點的長 prose

`override` 的語意是「**我要取代那一條**」，不是「我比較重要」。不標記 = 純新增。標記需要理由，
因為它會讓一條經過調校的 built-in lens消失。

## 相關

- `references/builtin-lenses.csv` — 層 ① 的唯讀 catalog（**編它不改變任何行為**；真源是 `PROFILES`）
- `bin/pai-collect-lens-layers` — 層 ②③ 的蒐集器，也產生個人 lens 撞名或內容相同的提示（#41）
- `bin/pai-parse-lens-csv` — CSV 解析的單一真相源
- `bin/pai-contribute-lenses` — 層 ③ → 層 ② 的貢獻分支（只到分支備好）
- 設計 spec（**歷史紀錄**）：`docs/superpowers/specs/2026-07-29-lens-pack-externalization-design.md`
  —— **D1／D7（獨立 repo、平行 repo）與 D7 反駁欄的「不應吃真實 lens repo」已於 #33 推翻**，
  該檔頂部有 superseded banner。D2–D6／D8 仍成立。**現行契約以本檔為準。**
