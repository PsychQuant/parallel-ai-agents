#!/usr/bin/env bash
# 本地一鍵跑 lint + 測試。
# 前置：brew install bats-core shellcheck jq
set -euo pipefail
# 使用者匯出的 CDPATH 會讓下一行的相對路徑 cd 到別的目錄
unset CDPATH
cd "$(dirname "$0")/.."
# 從 git hook 或 linked worktree 的 `rebase --exec` 跑時，環境裡有 GIT_DIR、GIT_INDEX_FILE 等變數，
# 底下的檢查會照它們去看（甚至寫）呼叫者的 repo。先全部拿掉（#121）。
for v in $(git rev-parse --local-env-vars); do unset "$v"; done

echo "── shellcheck (bash scripts) ──"
shellcheck bin/pai-build-diff bin/pai-codex-bundle bin/pai-parse-verdict bin/pai-iter-commit test/lint-bats.sh test/lint-changelog-counts.sh test/lint-contract-enumerations.sh

echo "── py_compile (python scripts) ──"
python3 -m py_compile bin/pai-parse-lens-csv bin/pai-collect-lens-layers bin/pai-artifact-fingerprint bin/pai-codex-bundle-dir bin/pai-codex-repo test/codex-protocol-conformance.py

echo "── lint-bats (bare ! assertions are no-ops under bats errexit — round 6 RC11) ──"
bash test/lint-bats.sh --selftest
bash test/lint-bats.sh

echo "── lint-changelog-counts (CHANGELOG case counts must equal grep -c — RC13, fifth recurrence) ──"
bash test/lint-changelog-counts.sh --selftest
bash test/lint-changelog-counts.sh

echo "── lint-contract-enumerations (contract closed lists vs bin/codex-call — round 11 R11-1) ──"
bash test/lint-contract-enumerations.sh --selftest
bash test/lint-contract-enumerations.sh

echo "── bats test/ ──"
bats test/

echo "── node tests ──"
for t in test/*.test.mjs; do echo "  $t"; node "$t" || failed="${failed:-} $t"; done   # 一支失敗也把其餘跑完
[ -z "${failed:-}" ] || { echo "node 測試失敗：$failed"; exit 1; }

echo "✓ 全部通過"
