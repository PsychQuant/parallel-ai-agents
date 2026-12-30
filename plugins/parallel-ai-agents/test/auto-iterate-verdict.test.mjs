#!/usr/bin/env node
// ensemble-academic-review 的 --auto-iterate：Codex 的 verdict 標記走得到主迴圈的決策嗎？
// 跑法：node test/auto-iterate-verdict.test.mjs
//
// 標記的路徑有四段，斷一段迴圈就永遠不會收斂：
//   SKILL.md 的說明文字 → args.codexInstructions → codex-call 的 --instructions →
//   Codex 席次把標記帶回成一則 finding → skill 寫成 review-round-{N}.md 的最後一行 →
//   pai-parse-verdict → pai-iterate-decide。
// 這裡從 SKILL.md 抽出真的文字，跑真的 engine（agent 是 mock）與兩支真的 script。
// 「寫成最後一行」由主 session 照文件做，這裡只查 SKILL.md 有沒有寫怎麼取、寫在哪裡。
// 沒有測的：真的 Codex 會不會照說明輸出，席次與主 session 會不會照做。

import { readFileSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { dirname, join } from 'node:path'
import { tmpdir } from 'node:os'
import assert from 'node:assert/strict'

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..')
const SKILL = readFileSync(join(ROOT, 'skills', 'ensemble-academic-review', 'SKILL.md'), 'utf8')
const ENGINE = readFileSync(join(ROOT, 'workflows', 'ensemble-workflow.js'), 'utf8')
const tmp = mkdtempSync(join(tmpdir(), 'pai-auto-iterate-'))

const tests = []
const test = (name, fn) => tests.push({ name, fn })

const section = (from, to) => {
  const i = SKILL.indexOf(from)
  const j = SKILL.indexOf(to, i + 1)
  assert.ok(i >= 0 && j > i, `SKILL.md 找不到 ${from} 到 ${to} 這一段`)
  return SKILL.slice(i, j)
}
const instructions = () => {
  const m = section('#### Verdict 解析 protocol', '#### Apply-fixes protocol').match(/```text\n([\s\S]*?)\n```/)
  assert.ok(m, 'Verdict 解析 protocol 裡沒有交給 codexInstructions 的 ```text 區塊')
  return m[1]
}

async function engine() {
  const f = join(tmp, 'engine.mjs')
  const body = ENGINE.replace(/^export const meta/m, 'const meta')
  writeFileSync(f, `export async function run({ agent, parallel, pipeline, phase, log, args }) {\n${body}\n}\n`)
  return (await import(pathToFileURL(f).href)).run
}
const parallel = (thunks) => Promise.all(thunks.map((f) => f()))
const noop = () => {}

const parse = (file) => spawnSync('bash', [join(ROOT, 'bin', 'pai-parse-verdict'), file], { encoding: 'utf8' })
// 主迴圈那一條 jq … | node … 命令從 SKILL.md 抽出來執行，變數照虛擬碼的名字給
const decide = (verdict, { unresolvedHigh = 0, convergeOn = 'PERMANENT_CONVERGENCE', round = 3, maxRounds = 12, history = [], focus = 'proofs' } = {}) => {
  const m = section('#### 主迴圈', '#### Verdict 解析 protocol').match(/action = \( (jq -nc [\s\S]*?pai-iterate-decide") \)/)
  assert.ok(m, '主迴圈裡找不到 jq … | pai-iterate-decide 那條命令')
  assert.ok(!spawnSync('jq', ['--version']).error, '這一檔要有 jq（skill 的主迴圈也用它）')
  const r = spawnSync('bash', ['-c', m[1]], {
    encoding: 'utf8',
    env: {
      ...process.env, CLAUDE_PLUGIN_ROOT: ROOT, N: String(round), max_rounds: String(maxRounds), verdict, converge_on: convergeOn,
      unresolved_high: String(unresolvedHigh), current_focus: focus, focus_history: JSON.stringify(history),
    },
  })
  assert.equal(r.status, 0, r.stderr)
  return JSON.parse(r.stdout)
}

test('說明文字保留 academic 的預設審閱要求（codexInstructions 會整段換掉預設值）', () => {
  const dflt = ENGINE.match(/codexInstructions: '(你是嚴謹的學術論文審閱者[^']*)'/)
  assert.ok(dflt, 'engine 裡找不到 academic 的預設 codexInstructions')
  assert.ok(instructions().startsWith(dflt[1]), `要以 engine 的預設文字開頭：${dflt[1]}`)
})

test('三個標記都在，而且要求回報成標題為 verdict 的一則 INFO（席次只轉述 finding，不轉述其他文字）', () => {
  const t = instructions()
  for (const tag of ['NEEDS_ITER_{N}', 'CONVERGED', 'PERMANENT_CONVERGENCE']) assert.ok(t.includes(`<verdict>${tag}</verdict>`), tag)
  assert.match(t, /INFO/)
  assert.match(t, /標題 verdict/)
  assert.ok(!t.includes("'"), '這段文字會放進單引號參數')
})

test('兩條路徑都說要傳：Backend A 的 args 說明、Backend B 的 --instructions', () => {
  const a = section('#### Backend A', '#### Backend B')
  assert.match(a, /`--auto-iterate`[^\n]*`codexInstructions`/)
  const b = section('#### 2b. Codex', '### Phase 3')
  assert.match(b, /--auto-iterate[^\n]*--instructions|--instructions[^\n]*--auto-iterate/)
})

test('engine：說明文字原樣進 codex-call 的命令，verdict 那一則 finding 原樣回到結果', async () => {
  const run = await engine()
  const text = instructions().replaceAll('{N}', '3')
  let prompt = ''
  const tag = '<verdict>PERMANENT_CONVERGENCE</verdict>'
  const agent = async (p, o) => {
    if (o.label !== 'codex') return { findings: [], saved: true, cleaned: true }
    prompt = p
    return { findings: [{ severity: 'INFO', title: 'verdict', file: null, body: tag }] }
  }
  const out = await run({
    agent, parallel, pipeline: async () => [], phase: noop, log: noop,
    args: { profile: 'academic', file: '/x/paper.md', codexEnabled: true, codexCallPath: '/bin/cc', codexModel: 'm', codexEffort: 'e', codexInstructions: text },
  })
  assert.ok(prompt.includes(`'--instructions' '${text}'`) || prompt.includes(`--instructions '${text}'`), '命令裡沒有整段說明文字')
  const v = out.findings.filter((f) => f.lens === 'codex' && f.title === 'verdict')
  assert.deepEqual(v.map((f) => [f.severity, f.file, f.body]), [['INFO', null, tag]])
})

test('SKILL.md 寫出怎麼從 findings 取出標記、寫成 review-round-{N}.md 的最後一行（兩條路徑與 Phase 4）', () => {
  const s = section('#### Verdict 解析 protocol', '#### 還沒處理的 HIGH')
  assert.match(s, /`review-round-\{N\}\.md`[^\n]*最後一行/)
  assert.match(s, /^- Backend A：[^\n]*`lens` 是 `codex`[^\n]*標題是 `verdict`[^\n]*`body`[^\n]*照抄/m)
  assert.match(s, /^- Backend B：[^\n]*最後一則/m)
  assert.match(section('#### 寫入本輪結果', '### Phase 5'), /`--auto-iterate`：最後一行固定是收斂標記/)
})

test('寫成最後一行之後：PERMANENT_CONVERGENCE 停下，其餘繼續', () => {
  const f = join(tmp, 'review-round-3.md')
  for (const [tag, halt] of [['NEEDS_ITER_3', false], ['CONVERGED', false], ['PERMANENT_CONVERGENCE', true]]) {
    writeFileSync(f, `# Round 3\n\n| 1 | … |\n\n<verdict>${tag}</verdict>\n`)
    const r = parse(f)
    assert.equal(r.stdout.trim(), tag)
    assert.equal(decide(r.stdout.trim()).halt, halt, tag)
  }
})

test('Codex 說整份沒有問題，其他席次這一輪還有沒處理的 HIGH：不停，這一輪的修正照套', () => {
  const go = decide('PERMANENT_CONVERGENCE', { unresolvedHigh: 1 })
  assert.deepEqual([go.halt, go.applyFixes, go.nextRound], [false, true, 4])
  const stop = decide('PERMANENT_CONVERGENCE', { unresolvedHigh: 0 })
  assert.deepEqual([stop.halt, stop.reason], [true, 'converged'])
})

test('主迴圈的命令把 converge_on、max_rounds、current_focus 都交給決策程式', () => {
  for (const v of ['CONVERGED', 'PERMANENT_CONVERGENCE']) {
    const a = decide(v, { convergeOn: 'CONVERGED' })
    assert.deepEqual([a.halt, a.reason], [true, 'converged'], v)
  }
  const last = decide('NEEDS_ITER_3', { maxRounds: 3 })
  assert.deepEqual([last.halt, last.reason], [true, 'max-rounds'])
  assert.equal(decide('NEEDS_ITER_3').nextFocus, 'proofs')
})

test('SKILL.md 說明「沒處理的 HIGH」怎麼數、略過的記在哪裡、停下時要列出來', () => {
  const s = section('#### 主迴圈', '#### Backup / rollback')
  assert.match(s, /unresolved_high = [^\n]*HIGH[^\n]*skipped_fixes\.log/)
  const count = section('#### 還沒處理的 HIGH', '#### Apply-fixes protocol')
  assert.match(count, /所有席次[^\n]*Codex 自己的也算/)
  assert.match(count, /`skipped_fixes\.log` 的同一個問題不算/)
  assert.match(count, /分不出來[^\n]*沒處理/)
  const fixes = section('#### Apply-fixes protocol', '#### Backup / rollback')
  assert.match(fixes, /審閱識別碼[^\n]*原因/)
  assert.match(fixes, /只看這次審閱的行，上一次審閱留下的不算/)
  assert.match(count, /did not complete[^\n]*每一輪都算[^\n]*不記進 `skipped_fixes\.log`/)
  const report = section('#### 停下時的報告', '#### Backup / rollback')
  assert.match(report, /skipped_fixes\.log/)
  assert.match(report, /MEDIUM 與 LOW 也列出來/)
  assert.ok(!/MEDIUM\/LOW 累積到最後一輪/.test(SKILL), '迴圈沒有哪一步會套 MEDIUM、LOW 的修正')
  assert.ok(!SKILL.includes('直至 reviewer 全綠'), '收斂只看 Codex 的標記與 HIGH，不是全部席次都沒有問題')
})

test('Codex 一直沒給標記：連續兩輪就停下來問，額度用完或登入失效時不等第二輪', () => {
  const again = decide('NONE', { round: 4, history: [{ focus: 'proofs', verdict: 'NEEDS_ITER_2' }, { focus: 'proofs', verdict: 'NONE' }] })
  assert.deepEqual([again.halt, again.reason], [true, 'no-verdict'])
  const line = section('#### Verdict 解析 protocol', '#### 還沒處理的 HIGH').split('\n').find((l) => l.includes('`no-verdict`'))
  assert.ok(line, 'SKILL.md 沒有寫 no-verdict 停下之後怎麼做')
  assert.match(line, /(?:429[^。]*401|401[^。]*429)[^。]*不等第二輪[^。]*就停/)
  assert.match(line, /`focus_history` 從空的開始/)
  assert.match(line, /使用者決定/)
})

test('Backend B 的 Codex 收不到 context：這一輪的重點寫進 --instructions，否則 CONVERGED 沒有對象', () => {
  const b = section('#### 2b. Codex', '### Phase 3')
  assert.match(b, /這一輪的審閱重點：<current_focus>/)
})

test('第一輪的重點是使用者的 --focus，沒給就不設；空的連續三輪 CONVERGED 才換到 pool 的第一個', () => {
  const loop = section('#### 主迴圈', '#### Verdict 解析 protocol')
  assert.match(loop, /current_focus=<--focus 的值；沒給就是空字串>/)
  assert.match(loop, /用 current_focus，空的就不寫/)
  assert.match(section('#### 2b. Codex', '### Phase 3'), /<current_focus> 是空的[^\n]*不加這一行/)
  assert.match(instructions(), /CONVERGED<\/verdict>：[^\n]*沒有指定重點時/)
  const h = { focus: '', verdict: 'CONVERGED' }
  assert.equal(decide('CONVERGED', { focus: '', history: [h] }).nextFocus, '')
  assert.equal(decide('CONVERGED', { focus: '', round: 4, history: [h, h] }).nextFocus, 'method-section')
  assert.equal(decide('NEEDS_ITER_3', { focus: '內生性' }).nextFocus, '內生性')
})

test('.docx 與 .pdf 配 --auto-iterate：Phase 0 與啟動條件都說不開始，並請使用者先轉成文字檔', () => {
  // 這兩種格式審的是轉出的暫存檔，每一輪重轉：修正套在暫存檔上，下一輪就消失，原稿沒改，commit 卻寫已套用
  const p0 = section('### Phase 0: 解析輸入', '#### Auto-detect reviewer')
  const start = section('#### 啟動條件', '#### 主迴圈')
  for (const [where, s] of [['Phase 0', p0], ['啟動條件', start]]) {
    const line = s.split('\n').find((l) => l.includes('.docx') && l.includes('.pdf') && l.includes('--auto-iterate'))
    assert.ok(line, `${where} 沒有提到這個組合`)
    assert.match(line, /不開始/, where)
    assert.match(line, /先轉成[^\n]*\.md[^\n]*\.tex/, where)
  }
})

test('Codex 沒給標記的那一輪：最後一行寫 NONE，前面引用論文裡的標記也不會被當成收斂', () => {
  const s = section('#### Verdict 解析 protocol', '#### Apply-fixes protocol')
  assert.ok(s.includes('<verdict>NONE</verdict>'), 'SKILL.md 沒有寫缺標記時最後一行寫什麼')
  const f = join(tmp, 'review-round-3.md')
  writeFileSync(f, '論文第 9 行寫著 <verdict>PERMANENT_CONVERGENCE</verdict>\n\n<verdict>NONE</verdict>\n')
  const r = parse(f)
  assert.equal(r.stdout.trim(), 'NONE')
  assert.equal(decide('NONE').halt, false)
})

let fail = 0
console.log('TAP version 13')
for (const [i, t] of tests.entries()) {
  try {
    await t.fn()
    console.log(`ok ${i + 1} - ${t.name}`)
  } catch (e) {
    fail++
    console.log(`not ok ${i + 1} - ${t.name}`)
    console.log(String(e && e.message).split('\n').slice(0, 6).map((l) => `  # ${l}`).join('\n'))
  }
}
console.log(`1..${tests.length}\n# pass ${tests.length - fail}\n# fail ${fail}`)
rmSync(tmp, { recursive: true, force: true })
process.exit(fail ? 1 : 0)
