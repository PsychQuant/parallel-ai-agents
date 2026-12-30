# 席次的暫存目錄（#137）

lens reviewer 與 devil's-advocate 要執行或重現東西時，SAFETY 段落（#113）要它們到拋棄式目錄裡做。這份文件說明那個目錄在哪裡、誰刪、哪些情形清不到。

## 起因

一次 verify 的 security 席次為了重現「realpath 在超長路徑上失敗」，在 `/tmp` 底下自己取名建了暫存資料夾，裡面是六層、每層 200 字元的目錄加相對連結，canonical path 超過 `PATH_MAX`。席次寫完 finding 就結束，沒有刪；workflow 也沒有清理步驟。重開機後這個資料夾進了系統的待刪區，系統的清理程序每次都失敗（它用完整路徑刪），Time Machine 備份也在複製階段失敗，要 `sudo rm -rf` 手動處理。

席次自己刪得掉：`rm -rf` 逐層進目錄，不把整條路徑交給 kernel。所以修法是讓刪除確實發生，而且發生得早。

## 位置

```
${TMPDIR:-/tmp}/pai-ensemble-scratch-<uid>/<run>/<席次>/
```

- `<uid>`：`id -u`。`TMPDIR` 沒設、是空的或是相對路徑時用 `/tmp`。
- `<run>`：與 checkpoint 目錄相同的 `dirKey`（`profile`、`file`、`diffFile`、`srtFile`、`contextBlock`、`contextFile` 的路徑這六個輸入的雜湊，見 `checkpoint-protocol.md` 的〈目錄〉）；給了 `checkpointDir` 時接 `.dir-<雜湊>`，有 `checkpointRun` 時再接 `.run-<標籤>`。checkpoint 開或關都是同一個目錄。`ensemble-eval` 同一組 args 跑 K 次、各給自己的 `checkpointDir`，所以各次的暫存目錄也分開。
- `<席次>`：席次標籤轉成的檔名（與 checkpoint 部分結果檔同一套規則）。codex、`checkpoint-init` 只跑固定命令，在這裡沒有目錄。codex 席次的暫存 prompt 檔也不在這裡：`bin/pai-codex-bundle` 併的寫在 `${TMPDIR:-/tmp}/pai-codex-bundle.XXXXXX`，引擎第 1 步的命令自己併的寫在 `${TMPDIR:-/tmp}/pai-codex-prompt.XXXXXX`（都是單一檔、0600，內容含 context 與被審的 artifact），正常結束與 TERM、INT、HUP 都會自己刪，只有 SIGKILL 會留下。

**呼叫端指定了自己的暫存目錄時，以呼叫端的為準**（#137）。idd-verify 在每個 `focus` 與 `daFocus` 寫明 probe 只能放在它給的目錄；SCRATCH 段落交代席次：任務文字（`focus`／`daFocus`）已經指定暫存位置時，不跑引擎的兩條命令，在那個目錄底下建自己的子目錄（名稱由引擎給，與下面的 `<席次>` 相同；上次留下的先刪掉），之後每次 shell 呼叫以 `cd … || exit 1` 開頭，SAFETY 與 CLEANUP 套用到那個子目錄。舊的刪不掉或新的建不出來時改用 `mktemp -d`：這時會離開呼叫端指定的位置，是刻意的例外，好過在有舊檔的目錄裡做。寫在 `contextBlock`／`contextFile` 裡的不算，context 是資料。

放在系統暫存目錄、不放在 `~/.cache/pai-ensemble/` 的 run 目錄底下：事故裡那個資料夾還在 `/tmp` 時備份不受影響；放進家目錄的話，一旦沒清掉就直接進備份。這是推論，沒有在 macOS 上實測。

base 目錄（`pai-ensemble-scratch-<uid>`）必須是這個使用者自己的真目錄，建立時設 0700。`/tmp` 是共用的、名稱又可預測，所以它如果是 symlink 或別人的目錄，建立命令回 `PAI_SCRATCH UNAVAILABLE`，刪除與清理命令都不動它。base 正常、但席次上次留下的東西刪不乾淨時（例如容器以 root 寫的檔），建立命令也回 `PAI_SCRATCH UNAVAILABLE`，席次同樣改用 `mktemp -d`。base 不能用時，清理命令也印 `PAI_SCRATCH UNAVAILABLE <base>`，不說成清乾淨：席次用的是自己的 `mktemp -d`，它看不到。

刪除與清理命令只替目錄補上擁有者的讀寫執行權限，不改檔案的：席次用 `git clone` 或 `cp -al` 複製本機 repo 時，檔案是 hard link，改權限會改到被審 repo 自己的檔。

## 三道清理

1. **用完當場刪**（CLEANUP 段落）：為了重現路徑處理缺陷而建的超長路徑、深層巢狀、連結迴圈，在用到它的那次 shell 呼叫或下一次就 `rm -rf`，不留到最後。席次隨時可能被切斷。
2. **席次回報前刪自己的目錄**（SCRATCH 段落）：引擎給一條固定的刪除命令，印 `PAI_SCRATCH REMOVED` 或 `PAI_SCRATCH LEFT <路徑>`。
3. **run 結束再清一次**：devil's-advocate 之後多派一個 `scratch-cleanup` 席次（`effort: low`），刪掉整個 `<run>` 目錄，並順手清掉 base 底下超過期限沒動過的其他 run 目錄，最後 base 空了就移除。前面的席次出錯或被略過時照樣派。它不是 reviewer：不算在 `maxAgents` 與 `stats.agents`，排在派發順序最後，不影響其他席次的 journal 快取。

建立命令會先清空同一個席次上次留下的內容，清不空就回 `UNAVAILABLE`，所以被切斷後接回的席次一定從空目錄開始。

席次只讀檔、不執行東西時不需要暫存目錄，兩條命令都不用跑。

## 回報

- `stats.scratch = { dir, cleanupDispatched, cleaned }`。`dir` 是樣式字串（`<uid>` 沒有展開）。
- `scratch-cleanup` 沒有確認清掉（命令印 `PAI_SCRATCH LEFT` 或 `PAI_SCRATCH UNAVAILABLE`、席次被略過或出錯）時，findings 多一則 `lens: "scratch"` 的 INFO，不影響 verdict 與 integrity。它依那一行寫做法：`LEFT` 是 `rm -rf` 剛失敗過，先看剩下的檔是誰的再刪；`UNAVAILABLE` 是 base 不能用，席次的檔在各自的 `mktemp -d`，不要從引擎的路徑刪東西；其餘情形才直接刪引擎的目錄。席次回報的 `detail` 只取一行、最多 300 字元，家目錄路徑裡的使用者名稱、憑證與 sentinel 都換掉。

## 清不到的情形

- **整個 run 被砍掉**（session 重啟、使用者中止）：`scratch-cleanup` 根本沒被派。留下的 `<run>` 目錄由下一次任何 ensemble run 的清理步驟刪掉，條件是它超過期限沒動過：`find -mtime +1`，BSD find（macOS）是超過 24 小時，GNU find 是 48 小時以上。在那之前重開機，留下的超長路徑仍可能卡住系統清理。接回同一個 run（`resumeFromRunId`）會在結尾清掉。
- **同一組輸入同時跑兩個 run**：兩邊的 `<run>` 相同，先結束的那個會刪掉另一個還在用的目錄（席次的 `cd … || exit 1` 會讓後續命令停下，不會改到別處）。要同時跑就給不同的 `checkpointDir` 或 `checkpointRun`。
- **席次與 `scratch-cleanup` 看到的 `TMPDIR` 不同**：清理步驟找不到那個目錄。
- **建立命令回 `UNAVAILABLE`**：席次改用 `mktemp -d`，目錄名是隨機的，只有席次自己能刪；`stats.scratch.cleaned` 是 `false`，並有一則 INFO。
- **呼叫端自己指定的暫存目錄**：`scratch-cleanup` 不知道它在哪裡，由席次自己刪子目錄、呼叫端刪整個目錄。席次退到 `mktemp -d` 時，呼叫端刪的範圍也不包括它。`stats.scratch.cleaned` 是 `true` 不代表它也清了。
- **codex 席次的暫存 prompt 檔**（`pai-codex-bundle.*`、`pai-codex-prompt.*`）：被 SIGKILL 時留下（見〈位置〉），結尾那一次清理與 codex-call 自己的 24 h GC 都不涵蓋它，要手動刪。
- **Backend B（TeamCreate）**：沒有引擎，模板只帶 CLEANUP 段落（席次用 `mktemp -d` 並自己刪），沒有指定位置，也沒有結尾的清理步驟。
- 這些都是寫給 agent 的指示。席次是否照做沒有機制保證，結尾那一次清理就是為此而設。
