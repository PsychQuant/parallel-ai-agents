#!/usr/bin/env node
// pai-eval-grade 的 regression 測試（純 node，無框架）。
// 跑法：node test/pai-eval-grade.test.mjs
// 用合成 findings / manifest / 修正稿（temp 檔），透過 subprocess 跑真正的 bin/pai-eval-grade。

import { execFileSync } from 'node:child_process'
import { mkdtempSync, readFileSync, writeFileSync, rmSync } from 'node:fs'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { dirname, join } from 'node:path'
import { tmpdir } from 'node:os'
import assert from 'node:assert/strict'

const __dirname = dirname(fileURLToPath(import.meta.url))
const BIN = join(__dirname, '..', 'bin', 'pai-eval-grade')
const T = mkdtempSync(join(tmpdir(), 'pai-eval-grade-'))
process.on('exit', () => rmSync(T, { recursive: true, force: true }))

let fileSeq = 0
function tmpJSON(obj) {
  const p = join(T, `f${++fileSeq}.json`)
  writeFileSync(p, JSON.stringify(obj))
  return p
}
function tmpText(text) {
  const p = join(T, `f${++fileSeq}.md`)
  writeFileSync(p, text)
  return p
}

function run(args) {
  try {
    const out = execFileSync('node', [BIN, ...args], { encoding: 'utf8' })
    return { report: JSON.parse(out), status: 0 }
  } catch (e) {
    return { report: e.stdout ? JSON.parse(e.stdout || 'null') : null, status: e.status ?? 99 }
  }
}

const MANIFEST = tmpJSON({
  defects: [
    { id: 'ref', match_any: ['tanaka'] },
    { id: 'num', match_any: ['5.42', '4.42'] },
    { id: 'consist', match_all: ['120', '102'] },
  ],
  fix: [
    { id: 'ref', plantedAbsent: 'Tanaka' },
    { id: 'num', plantedAbsent: '5\\.42', correctedPresent: '4.42' },
  ],
})

const F = (title, body, lens = 'x') => ({ lens, severity: 'HIGH', title, body })

const tests = []
const test = (name, fn) => tests.push({ name, fn })

test('detect: match_any 命中 title 或 body（不分大小寫）', () => {
  const r1 = tmpJSON({ findings: [F('發現 TANAKA 引用可疑', '...')] })
  const r2 = tmpJSON({ findings: [F('數字問題', '其中 tanaka 2019 查無')] })
  const { report } = run(['detect', '--manifest', MANIFEST, '--min-hits', '2', r1, r2])
  assert.equal(report.defects.find((d) => d.id === 'ref').hits, 2)
})

test('detect: match_all 須在「同一個 finding」——拆在兩個 finding 不算', () => {
  const split = tmpJSON({ findings: [F('a', '說 120'), F('b', '說 102')] })
  const same = tmpJSON({ findings: [F('不一致', 'Abstract 120 vs Method 102')] })
  const { report } = run(['detect', '--manifest', MANIFEST, '--min-hits', '1', split, same])
  const d = report.defects.find((x) => x.id === 'consist')
  assert.deepEqual(d.runsHit, [2]) // 只有 same 那個 run 命中
})

test('detect: 容差聚合 — K=3 預設 minHits=2；2 hit pass、1 hit fail', () => {
  const hit = () => tmpJSON({ findings: [F('mean 錯', 'paper 5.42 vs truth')] })
  const miss = () => tmpJSON({ findings: [F('無關', 'nothing')] })
  const { report, status } = run(['detect', '--manifest', MANIFEST, hit(), hit(), miss()])
  assert.equal(report.minHits, 2)
  assert.equal(report.defects.find((d) => d.id === 'num').pass, true)
  assert.equal(report.defects.find((d) => d.id === 'ref').pass, false) // 0 hits
  assert.equal(status, 1) // 有 defect 未達標 → exit 1
})

test('detect: --min-hits 覆寫（1 → 單 run 命中即 pass）', () => {
  const r = tmpJSON({ findings: [F('TANAKA', ''), F('m', '4.42'), F('n', '120 vs 102')] })
  const { report, status } = run(['detect', '--manifest', MANIFEST, '--min-hits', '1', r])
  assert.equal(report.pass, true)
  assert.equal(status, 0)
})

test('detect: 裸 findings array 輸入也接受', () => {
  const r = tmpJSON([F('tanaka', ''), F('m', '5.42'), F('n', '120 與 102')])
  const { status } = run(['detect', '--manifest', MANIFEST, '--min-hits', '1', r])
  assert.equal(status, 0)
})

test('detect: integrity findings 不算命中、但列入 run 報表', () => {
  const r = tmpJSON({ findings: [F('tanaka lens did not complete', 'errored', 'tanaka')] })
  const { report } = run(['detect', '--manifest', MANIFEST, '--min-hits', '1', r])
  assert.equal(report.defects.find((d) => d.id === 'ref').hits, 0) // title 含 tanaka 但是 integrity → 排除
  assert.equal(report.runs[0].integrity, 1)
})

test('detect: caughtBy 回報命中的 lens', () => {
  const r = tmpJSON({ findings: [F('幻覺文獻', 'tanaka 查無', 'reference-verifier')] })
  const { report } = run(['detect', '--manifest', MANIFEST, '--min-hits', '1', r])
  assert.deepEqual(report.defects.find((d) => d.id === 'ref').caughtBy, ['reference-verifier'])
})

test('fix: planted 已消失 + corrected 出現 → pass', () => {
  const doc = tmpText('結果 M = 4.42（修正後），無可疑引用。')
  const { report, status } = run(['fix', '--manifest', MANIFEST, doc])
  assert.equal(report.pass, true)
  assert.equal(status, 0)
})

test('fix: planted 仍在 → fail', () => {
  const doc = tmpText('M = 5.42 還在，tanaka 也還在')
  const { report, status } = run(['fix', '--manifest', MANIFEST, doc])
  assert.equal(status, 1)
  assert.equal(report.checks.find((c) => c.id === 'ref').plantedGone, false)
  assert.equal(report.checks.find((c) => c.id === 'num').plantedGone, false)
})

test('fix: planted 消失但 corrected 沒出現 → 該 check fail', () => {
  const doc = tmpText('數字整段被刪掉了。')
  const { report, status } = run(['fix', '--manifest', MANIFEST, doc])
  assert.equal(status, 1)
  const num = report.checks.find((c) => c.id === 'num')
  assert.equal(num.plantedGone, true)
  assert.equal(num.correctedPresent, false)
})

test('用法錯誤：未知 mode / 缺 manifest / 非法 JSON → exit 2', () => {
  assert.equal(run(['bogus']).status, 2)
  assert.equal(run(['detect', tmpJSON({})]).status, 2) // 缺 --manifest
  const bad = join(T, 'bad.json')
  writeFileSync(bad, '{not json')
  assert.equal(run(['detect', '--manifest', bad, tmpJSON([])]).status, 2)
})

// ── #74：integrity 的判定不能只是「剛好」比對得到 harness 的 title ─────────────────
// 這一段拿**真的 harness**（workflows/ensemble-workflow.js，載入方式同 ensemble-workflow.test.mjs：
// 把 workflow script 的 body 包成 async 函式、注入 mock 的 agent）產生每一種「leg 沒跑完」的輸出，
// 再餵給真的 bin/pai-eval-grade。harness 改了 title 而 grader 沒跟上，這裡會紅。
const harnessSrc = readFileSync(join(__dirname, '..', 'workflows', 'ensemble-workflow.js'), 'utf8')
  .replace(/^export const meta/m, 'const meta')
const harnessFile = join(T, 'harness.mjs')
writeFileSync(harnessFile, `export async function runEnsemble({ agent, parallel, pipeline, phase, log, args }) {\n${harnessSrc}\n}\n`)
const { runEnsemble: rawRun } = await import(pathToFileURL(harnessFile).href)
const noop = () => {}
const ensemble = (args, agent) => rawRun({ agent, parallel: async (thunks) => Promise.all(thunks.map((f) => f())), pipeline: async () => [], phase: noop, log: noop, args })
const ARGS = { profile: 'code', file: '/x', codexEnabled: true, codexModel: 'test-model', codexEffort: 'test-effort', codexCallPath: '/bin/codex-call' }
// label → 'skip'（回 null）｜'throw'｜findings array；沒列到的 agent 回空 findings
const scripted = (plan) => async (_p, o) => {
  const what = plan[o && o.label]
  if (what === 'skip') return null
  if (what === 'throw') throw new Error('agent died: did not complete')
  return { findings: Array.isArray(what) ? what : [] }
}
// 這份 manifest 的 pattern 故意就是 integrity 紀錄的 title／body 裡會出現的字：被當成一般 finding 的話一定命中
const INTEGRITY_BAIT = tmpJSON({ defects: [{ id: 'bait', match_any: ['did not complete', 'incomplete', 'cross-model', 'errored', 'codex-call'] }] })
const grade = (manifest, obj) => run(['detect', '--manifest', manifest, '--min-hits', '1', tmpJSON(obj)]).report

const LEG_GAPS = [
  // [說明, mock 計畫, harness 應產生的 title, lens]
  ['core lens 被 skip', { 'review:security': 'skip' }, 'security lens did not complete', 'security'],
  ['core lens errored', { 'review:correctness': 'throw' }, 'correctness lens did not complete', 'correctness'],
  ['devils-advocate 被 skip', { 'devils-advocate': 'skip' }, 'devils-advocate did not complete', 'devils-advocate'],
  ['codex agent 被 skip', { codex: 'skip' }, 'cross-model agent did not complete', 'codex'],
  ['codex agent errored', { codex: 'throw' }, 'cross-model agent did not complete', 'codex'],
  ['codex-call 回報失敗', { codex: [{ severity: 'INFO', title: 'cross-model pass incomplete', file: null, body: 'FAILED 2 HTTP 429 (exit code 2)\nerror: codex-call said no' }] }, 'cross-model pass incomplete', 'codex'],
]

test('#74 真的 harness 產生的每一種「leg 沒跑完」紀錄都被認成 integrity：整份輸出（有 stats）與裸 findings array（只剩 title）皆然', async () => {
  for (const [what, plan, title, lens] of LEG_GAPS) {
    const out = await ensemble(ARGS, scripted(plan))
    const gap = out.findings.filter((f) => f.lens === lens)
    assert.deepEqual(gap.map((f) => f.title), [title], `${what}：harness 的輸出不是預期的那一筆 —— title 改了的話，bin/pai-eval-grade 的 INTEGRITY_TITLES 要一起改`)
    for (const [shape, input] of [['整份輸出', out], ['裸 array', out.findings]]) {
      const report = grade(INTEGRITY_BAIT, input)
      assert.equal(report.runs[0].integrity, 1, `${what}／${shape}：integrity 數不對`)
      assert.equal(report.defects[0].hits, 0, `${what}／${shape}：integrity 紀錄被當成命中`)
    }
  }
})

test('#74 一次壞好幾個 leg：每一筆都列入 integrity，沒有一筆算命中', async () => {
  const out = await ensemble(ARGS, scripted({ 'review:security': 'skip', 'devils-advocate': 'throw', codex: 'throw' }))
  for (const input of [out, out.findings]) {
    const report = grade(INTEGRITY_BAIT, input)
    assert.equal(report.runs[0].integrity, 3)
    assert.equal(report.runs[0].findings, 0)
    assert.equal(report.defects[0].hits, 0)
  }
})

test('#74 有 stats 時不依賴 title 的措辭：把沒跑完的 lens／DA／codex agent 的 title 換成別的字，仍是 integrity', async () => {
  for (const [what, plan, title, lens] of LEG_GAPS.slice(0, 5)) {
    const out = await ensemble(ARGS, scripted(plan))
    const renamed = { ...out, findings: out.findings.map((f) => (f.title === title ? { ...f, title: `${lens}: reworded gap notice` } : f)) }
    const report = grade(INTEGRITY_BAIT, renamed)
    assert.equal(report.runs[0].integrity, 1, `${what}：title 改寫後就認不出來了（判定仍綁在 title 的字面上）`)
    assert.equal(report.defects[0].hits, 0, `${what}：title 改寫後被當成命中`)
  }
})

test('#74 title 裡剛好有 "did not complete" 的真實 finding 不是 integrity（有 stats／裸 array 皆然）', async () => {
  const real = { severity: 'HIGH', title: '34 participants did not complete the follow-up (attrition unreported)', file: null, body: 'tanaka 2019 not found either' }
  const out = await ensemble({ ...ARGS, codexEnabled: false }, scripted({ 'review:correctness': [real] }))
  for (const input of [out, out.findings]) {
    const report = grade(MANIFEST, input)
    assert.equal(report.runs[0].integrity, 0, '真實 finding 被算成 integrity')
    assert.deepEqual(report.defects.find((d) => d.id === 'ref').caughtBy, ['correctness'])
  }
})

test('#74 逐字的 title 才算：措辭不同的、帶 file 的、lens 對不上的都是一般 finding（與 harness 的分法一致）', () => {
  const G = (title, extra = {}) => ({ lens: 'codex', severity: 'HIGH', title, file: null, body: 'tanaka', ...extra })
  const report = grade(MANIFEST, [
    G('Cross-model pass incomplete: tanaka citation never checked'),                 // 以該片語開頭的真實 finding（harness 不捕獲）
    G('cross-model pass incomplete', { file: 'paper.md' }),                           // 逐字，但帶 file → harness 當真實 finding
    G('security lens did not complete', { lens: 'correctness' }),                     // lens 對不上 → 不是 harness 補的那一筆
    G('the lens did not complete its sweep', { lens: 'optics' }),                     // 只是含有同一段字
    G('Cross-Model Pass Incomplete '),                                                // 逐字（大小寫／前後空白不拘）→ integrity
    G('optics lens did not complete', { lens: 'optics' }),                            // → integrity
    G('devils-advocate did not complete', { lens: 'devils-advocate' }),               // → integrity
  ])
  assert.equal(report.runs[0].integrity, 3)
  assert.equal(report.runs[0].findings, 4)
  assert.equal(report.defects.find((d) => d.id === 'ref').hits, 1)
})

test('流程附註（context not sent／args.json not saved／scratch／lenses dropped）不是審閱 finding 也不是 integrity：另外計數，不算命中', async () => {
  const bait = tmpJSON({ defects: [{ id: 'bait', match_any: ['did not', 'not sent', 'not saved', 'may remain', 'scratch', 'checkpoint', 'security'] }] })
  // 每個 leg 都跑完；context 太長、args.json 沒存、暫存目錄沒確認清掉、有一個 lens 裝不下 → 四則附註都出現
  const out = await ensemble({ ...ARGS, contextBlock: 'x'.repeat(8001), maxAgents: 4 }, scripted({}))
  assert.deepEqual(out.findings.map((f) => f.title).sort(), ['checkpoint: args.json not saved', 'codex: context not sent', 'lenses dropped by the agent ceiling', 'scratch: temporary files may remain'],
    'harness 的流程附註不是預期的那四則 —— 新增或改名時，bin/pai-eval-grade 的 PROCESS_NOTES 要一起改')
  for (const input of [out, out.findings]) {
    const { runs: [r], defects: [d] } = grade(bait, input)
    assert.deepEqual([r.findings, r.integrity, r.notes, d.hits], [0, 0, 4, 0])
  }
  // #125：repo 模式多一則，body 裡有 "not a git commit" 這類字
  const repo = await ensemble({ ...ARGS, codexMode: 'repo' }, async (_p, o) => (o.label === 'codex' ? { findings: [] } : { findings: [], saved: true, cleaned: true }))
  assert.deepEqual(repo.findings.map((f) => f.title), ['codex: read the repository itself'])
  const { runs: [rr], defects: [rd] } = grade(bait, repo)
  assert.deepEqual([rr.findings, rr.integrity, rr.notes, rd.hits], [0, 0, 1, 0])
  // 同樣的 title 但帶 file、或掛在別的 lens 名下的是真實 finding
  const real = grade(bait, [
    { lens: 'correctness', severity: 'LOW', title: 'scratch: temporary files may remain', file: null, body: 'b' },
    { lens: 'scratch', severity: 'LOW', title: 'scratch: temporary files may remain', file: 'a.js', body: 'b' },
  ]).runs[0]
  assert.deepEqual([real.findings, real.notes], [2, 0])
})

test('#74 replicas：同一個 lens 只要有一個 replica 跑完，它的 finding 就是真實 finding（stats 規則不過度排除）', async () => {
  const real = { severity: 'HIGH', title: 'hallucinated reference', file: 'paper.md', body: 'tanaka 2019 not found' }
  const agent = async (_p, o) => {
    if (o && o.label === 'review:security#1') return null // 每次都沒有結果：null 會重派一次（#124）
    if (o && /^review:security#/.test(o.label)) return { findings: [real] }
    return { findings: [] }
  }
  const out = await ensemble({ profile: 'code', file: '/x', codexEnabled: false, replicas: 2 }, agent)
  assert.deepEqual(out.stats.reviewers.filter((r) => r.lens === 'security').map((r) => r.ok).sort(), [false, true])
  const report = grade(MANIFEST, out)
  assert.equal(report.runs[0].integrity, 0)
  assert.deepEqual(report.defects.find((d) => d.id === 'ref').caughtBy, ['security'])
})

let pass = 0
let fail = 0
for (const t of tests) {
  try {
    await t.fn()
    console.log(`ok - ${t.name}`)
    pass++
  } catch (e) {
    console.log(`not ok - ${t.name}\n  ${e.message}`)
    fail++
  }
}
console.log(`\n${pass}/${tests.length} passed`)
process.exit(fail === 0 ? 0 : 1)
