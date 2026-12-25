---
name: ensemble-contribute-lenses
description: |
  把本機 user 層（~/.claude/pai-lenses/<profile>.csv）的 lens 備成公共 lens pack（pai-lenses）的一條驗證過的分支。
  在全新的臨時 clone 裡改 CSV、bump 版本、跑檢查；不推送、不 fork，最後給出推送與開 PR 的兩行指令。只收既有 profile。
  Use when: 自己寫的 lens 想貢獻回上游（「把這條 lens 送回去」「contribute lens」）。
argument-hint: "<profile> <key>... [--override-reason 'KEY=理由']"
allowed-tools:
  - Read
  - Edit
  - Bash
  - AskUserQuestion
---

# /ensemble-contribute-lenses — 把本機的 lens 備成貢獻分支

三層 lens 疊加的契約見 [`references/lens-layers.md`](../../references/lens-layers.md)。這個 skill 只做「層 ③ user → 層 ② lens pack」，而且只做到分支備好為止。需要**新 profile** 的 lens 屬於層 ①，照該文件的決策表手動做。

所有步驟都在 `bin/pai-contribute-lenses` 裡（一個 process 做完；為什麼不寫成一串 bash 區塊見 #39）。你負責三件它做不了的事：問使用者要送哪幾條、問取代理由、讓使用者看過內容再決定推不推。

## 1. 選 lens

使用者沒講 profile 或 key 時，先看本機有什麼（一個 profile 一個檔，檔名就是 profile），用 `AskUserQuestion` 問要送哪幾條。一次只收一個 profile；不同 profile 分開跑，而且前一條合併之後，再備下一條：同時開著兩條會寫同一個版本號，後合併的那條要重備。

提醒使用者：`focus` 全文與 commit 的作者（git 的 `user.name`／`user.email`）會公開。備好之後輸出會寫出作者是誰，給使用者確認；沒設定 email 時工具會停下，不會用帳號與主機名湊一個。內容提到私人專案、人名、本機路徑的，先請他改本機那一列。

## 2. 執行

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/bin/pai-contribute-lenses" <profile> <key>... [--override-reason 'KEY=理由']...
```

`KEY=理由` 一律整段用單引號包住：理由裡的反引號、`$` 與空白才不會被 shell 解讀。理由裡有單引號時寫成 `'\''`。

| 退出碼 | 意思 | 你要做的 |
|---|---|---|
| 0 | 分支備好了 | 走第 3 步 |
| 1 | 沒過，臨時目錄已刪，沒有任何東西離開本機 | 把訊息原樣給使用者；要改的是本機 CSV 就改完重跑（每次都從全新 clone 開始） |
| 2 | 用法錯（key 的形狀、理由空白等） | 照訊息修正 |
| 3 | 上游已有同名、內容不同的 lens，需要取代理由 | 把印出的**原文**與使用者的版本並列給他看，用 `AskUserQuestion` 問要不要換、原本那條為什麼不夠用。理由用他的話，不代填；他不換就拿掉那個 key 重跑 |
| 4 | 選的 lens 上游都已經有 | 告訴使用者沒有東西要送 |

取代會讓一條既有的 lens 從**所有人**的審閱裡消失，所以不要替使用者決定。

## 3. 給使用者看，再由他決定

1. 跑輸出裡的「看內容」指令，把 diff 給使用者看。檢查通過只代表形狀合法，沒有人看過 `focus` 寫了什麼；禁止的四類內容見 [`plugins/pai-lenses/README.md`](https://github.com/PsychQuant/parallel-ai-agents/blob/main/plugins/pai-lenses/README.md) 的「界線」。
2. 問他「這條 lens 抓什麼、既有的為什麼抓不到」，用 `Edit` 填進輸出指名的 PR 描述檔。
3. 把推送與開 PR 的兩行指令交給他。**使用者明確說要推，才可以代跑。**
4. 不要建議刪掉本機那一條：PR 合併、他也更新到含它的版本之前，刪了就兩頭落空。
