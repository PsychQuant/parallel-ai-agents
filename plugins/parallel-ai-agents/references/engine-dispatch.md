# 派發 engine（#154）

ensemble-* skill 怎麼呼叫 `workflows/ensemble-workflow.js`，以及呼叫不成時怎麼辦。

## 呼叫

`Workflow({name: "parallel-ai-agents:pai-ensemble", args})`。

Claude Code 會把 plugin 的 `workflows/` 註冊成具名 workflow，名字是 `<plugin 名稱>:<meta.name>`。不要把 plugin 目錄裡的檔案路徑當 `scriptPath` 傳：Workflow 只收它自己回傳過的路徑，或 session 本來就讀得到的檔（工作目錄、`/add-dir` 目錄、Read 允許規則涵蓋的）。plugin 目錄通常都不在裡面，會被拒絕，先用 Read 讀過也一樣。

## 呼叫不成時

| 情形 | 怎麼辦 |
|---|---|
| 沒有 `Workflow` tool（舊版 Claude Code） | workflow backend 不可用 |
| 開新的 run（沒有 `resumeFromRunId`）、參數也對，仍被拒，沒有 Run ID。例如 `Workflow "parallel-ai-agents:pai-ensemble" not found` | workflow backend 不可用 |
| 參數寫錯（例如同時給了 `script` 與 `name`） | 照錯誤訊息改好再呼叫 |
| 接回（帶 `resumeFromRunId`）被拒 | 照錯誤訊息處理：原來的 run 還在跑就等它結束或停掉它；沒有可以接回的紀錄，就以同一組 args 開新的 run。原來的 run 還在跑時，不得改跑 legacy 流程 |
| 被權限擋下：使用者選了不執行，或權限規則不允許 | 停下來告訴使用者，不改跑 legacy 流程；先刪掉這次審閱自己建的暫存檔（code-review 的 `$DIFF_FILE`） |
| 有 Run ID，之後才失敗 | 是 run 失敗，不是 backend 不可用：依 `checkpoint-protocol.md` 接回，或回報失敗。engine 回傳的 finding 另有指示時照它做 |

## workflow backend 不可用時

- **code、lecture、academic（Backend B）與 compose（Legacy fallback）**：改走 legacy 流程，不要停在這裡。報告裡寫出改用了 legacy 流程與錯誤原文。多輪審閱從這一輪起都走 legacy 流程，不必每一輪再試一次。沒有 `TeamCreate` 的 Claude Code 略過建隊那一步，直接平行派發同樣的 Agent。
- **eval**：量的就是這支 engine，沒有 legacy 流程可以代替。第一次被拒就停，不跑評分與 `--apply-fix`，不要報成偵測率 0。報告裡寫出錯誤原文與 K 次裡跑完幾次；有跑完的就留著 results 目錄並印出路徑。
- **minutes**：沒有 legacy 流程，停下來告訴使用者。
