# codexMode "repo"：讓 Codex 自己讀 repo（#125）

預設（`codexMode` 沒給或 `"prompt"`）時，Codex 只看得到 `codex-call` 送去的 artifact 或有上限的 bundle。
`codexMode: "repo"` 是加成選項：`bin/pai-codex-repo` 跑一次有界的 `codex exec`，Codex 自己開檔案，
看得到 diff 以外的呼叫端、定義、測試與文件。模型、effort、service tier、`codexMaxTime` 用同一組參數。

**開啟等於同意**：下面「讀得到」的每個檔案，Codex 都可能讀，讀到的內容會送到 OpenAI。

## 讀哪棵樹

- 沒給 `codexRepoPath`：codex 席次的工作目錄（與 Claude 各席相同），在 git 裡則是整個工作樹。
- 給了 `codexRepoPath`：那個目錄（絕對路徑）。審 PR 而本機停在別的 branch 時，把 PR head 放進另一個 worktree 再指過去。
- 不接受：`/`、家目錄與它的上層、`.git`、憑證目錄、裡面有 `CODEX_HOME` 的目錄、路徑含控制字元或 `* ? [ ] { } \` 的目錄。
- `file` 必須在那棵樹裡；`diffFile` 與 `contextFile` 可以在外面（複製到本次 run 的目錄再交出去，結束後刪掉）。

報告會有一則 INFO `codex: read the repository itself`，寫明 commit、branch、未 commit 的項目數；`diffFile` 有給時，
也寫出那棵樹有沒有改完的內容（`git apply --check -R`，只檢查不寫）。沒有，多半是本機停在別的 branch。
讀的期間 commit、branch 或 `git status` 變了也會寫出來。同樣的內容在 `stats.codexMode` 與 `stats.codexRepo`。

## 讀得到與讀不到的東西

| | |
|---|---|
| **讀不到** | `.git`（所以 Codex 看不到 commit 歷史，也跑不了 `git log`／`git blame`）；憑證目錄與憑證檔名，名單就是 `bin/pai-codex-bundle-dir` 的那一份（`.env*`、`*.pem`、`*.key`、`id_rsa*`、`.ssh/`、`.aws/`…，不分大小寫）；那棵樹以外的使用者檔案，包括家目錄與 `~/.codex` |
| **仍然讀得到** | 那棵樹裡**其他每一個檔案**，包括未追蹤與被 `.gitignore` 排除的檔；寫死在原始碼、設定或資料檔裡的金鑰與個人資料（檔名名單不是祕密偵測）；系統目錄（官方的 `:minimal`，例如 `/etc` 與 `/usr`）；Codex CLI 自己的程式目錄 |
| **不能做** | 寫檔、連網（指令在 sandbox 裡沒有網路；Codex 本身仍要連 OpenAI） |
| **仍會送給 Codex 的指令** | 使用者自己的 `~/.codex/AGENTS.md`。repo 裡的 `AGENTS.md`、skill 與 `.codex/config.toml` 不當成指令載入，但 Codex 可以把它們當一般檔案讀 |

樹裡有不能送出去的內容時，不要開這個模式，或用 `codexRepoPath` 指到一份乾淨的 checkout。

## 為什麼不是 `--sandbox read-only`

[官方的 permissions 文件](https://learn.chatgpt.com/docs/permissions)寫明：帶 `--sandbox` 時用的是舊的 sandbox 設定，
permission profile 不生效；舊的 read-only 只擋寫入，沒有禁讀清單。所以改用自己的 profile（唯讀、不能連網、禁讀清單），
這是同一份文件提供的做法，標示為 Beta。沒有設 `glob_scan_max_depth`：設成 4 時，Linux 上更深的 `.env` 讀得到。

每次啟動前先用同一套規則對一棵假的樹實測（`codex sandbox`）：憑證檔、`.git`、樹外的檔讀得到，或寫得進去，就不啟動。

## 有界執行

`codex exec` 會卡住的條件，目前重現得到的是這一種：stdin 是沒有關的 pipe。它會先讀到 EOF 才開始，給了 prompt 引數也一樣
（0.138.0 與 0.180.0；stdin 關掉就立刻開始）。別種卡法由時限處理。所以：stdin 是 `/dev/null`，輸出寫檔不經 pipe，自己的 process group，
到 `codexMaxTime` 殺掉整個 group，不重試，每種結局都有紀錄。agent 只跑 engine 組好的命令，不自己跑 `codex`。

## 介面

```
pai-codex-repo --detach [--root DIR] [--diff FILE | --path PATH] [--context-stdin] [--context-file FILE]
               --model M --effort E --service-tier T --max-time SECONDS --instructions TEXT
pai-codex-repo --poll ID [--wait 1-120]
pai-codex-repo --abort ID
```

- `--detach`：stdout 一行 32 碼的 run id。`--poll`：`RUNNING`、`DONE <path>`、`FAILED <reason>`、`TIMEOUT`。`--abort`：`ABORTED`，已經結束時沒有輸出。
- exit：`0`（id、`RUNNING`、`DONE`、`ABORTED`）、`2`（`FAILED`）、`3`（`TIMEOUT`）、`1`（這次呼叫沒有答案：stdout 空，stderr 一行原因）。
- stderr 一行 `PAI-CODEX-REPO: codex=<版本> commit=<sha|none> branch=<名稱> changed=<n|unknown> diff=<none|applied|not-applied|unknown> moved=<no|yes|unknown>`，啟動時與終態各一次。engine 只認這個格式。
- 位置：`$HOME/.cache/pai-codex-repo/runs/<id>.out.md` 與 `<id>/`，只有自己讀得到；輸入、prompt 與 log 在 run 結束時刪掉，其餘 24 小時後在下一次啟動時清掉。
- 以 `--name=value` 傳值，開頭是 `-` 的值才不會被當成旗標。

## 需要什麼、失敗時怎樣

- 官方 Codex CLI **0.138.0 以上**，在 PATH 上而且已登入；python3；`pai-codex-repo` 與 `pai-codex-bundle-dir` 在 `codexCallPath` 的同一個目錄。
- 用的是 CLI 自己的登入（`CODEX_HOME`，預設 `~/.codex`）。使用者的 `config.toml` 不載入，所以登入存在系統鑰匙圈（`cli_auth_credentials_store`）時會找不到。
  環境裡的 `CODEX_API_KEY`、`OPENAI_API_KEY` 與其他 token 不傳給 Codex。
- CLI 沒裝、太舊、sandbox 擋不住或不能用、逾時、額度用完：codex 席次回**一則** INFO `cross-model pass incomplete`，寫明原因，不擋 verdict。
  **不會自動改用 `"prompt"`**。要那個結果，就拿掉 `codexMode` 重跑。

## 試過什麼、沒試過什麼

- 試過（Linux，官方的 0.138.0 與 0.180.0 程式，沒有登入，模型端點是本機的替身）：上表的讀、寫與連網限制，含深層的憑證檔與內建的看圖工具；逾時；stdin 的卡住條件。
- **沒試過**：真的登入與真的模型；macOS（用的是另一套 sandbox；啟動前的實測在那裡照樣會跑，擋不住就不啟動）；公司管理的設定（`requirements.toml`）；兩者之間的其他版本。
- 已知限制：監督程序被 `kill -9` 時，Codex 會繼續跑到自己結束，輪詢回 `FAILED`；啟動前的實測只涵蓋假的樹，不是逐檔檢查；
  sub-agent 在 0.180.0 關不掉，只在 prompt 裡寫了不要用，它們受同一個 profile 限制這件事沒有測。
