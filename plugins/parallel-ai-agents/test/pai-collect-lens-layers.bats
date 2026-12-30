#!/usr/bin/env bats
# pai-collect-lens-layers（#29 三層 lens 疊加的層 ②③ 蒐集器）的 bats 測試。
#
# 層 ① built-in 不在這裡 —— 它活在 harness 的 PROFILES 裡，這支只負責
# lens pack（層 ②）與 user（層 ③）。所以本檔不斷言任何 builtin 層。
#
# 鐵律（兩條，界線明確 —— #33 verify R9 M23 修正）：
#
# 1. **絕不讀開發機的 `~/.claude/pai-lenses/`。** 那是使用者的私人層，讀它會讓測試結果
#    取決於誰在跑，且無法在 CI 重現。這條沒有例外。
# 2. **單元測試全部用 BATS_TEST_TMPDIR 自建的假 cache 與假 pack。**
#
# **一個明確的例外**：檔案末的「整合錨點（#33）」刻意把**本 repo 的真實**
# `plugins/pai-lenses/` 複製進假 cache —— 它要抓的正是「pack 的實際內容壞掉 / 併回後
# collector 定位不到」，用假 pack 就驗不到那件事。代價是主 plugin 的 bats 套件從此
# 依賴 `plugins/pai-lenses/lenses/*.csv` 的內容，純資料 PR 會影響它；這是刻意接受的耦合。
#
# 先前這裡寫的是「絕不讀真實 lens pack」，而同一個 commit 新增的整合錨點就在讀 ——
# 一句已經為假的不變式比沒有更糟：下一個人會據以判斷「這裡不能碰真實 pack」而繞路。

setup() {
  BIN="${BATS_TEST_DIRNAME}/../bin/pai-collect-lens-layers"
  CACHE="${BATS_TEST_TMPDIR}/cache"
  USERDIR="${BATS_TEST_TMPDIR}/userlens"
  export PAI_LENS_CACHE_ROOT="$CACHE"
  export PAI_USER_LENS_DIR="$USERDIR"
  export HOME="${BATS_TEST_TMPDIR}/home"      # 警告裡的家目錄會寫成 `~`；暫存目錄可能在真的家目錄底下
}

# 造一個假的 lens pack cache 目錄：mkpack <marketplace> <version>
mkpack() {
  PACK="${CACHE}/$1/pai-lenses/$2"
  mkdir -p "${PACK}/lenses"
}

# 便利斷言：用 python 讀 stdout JSON
jq_py() { python3 -c "$1" "$2"; }

@test "兩層都有 → pack 在前、user 在後，各自標 _layer" {
  mkpack psychquant 1.2.0
  printf 'key,focus\npack-lens,來自 pack\n' > "${PACK}/lenses/code.csv"
  mkdir -p "$USERDIR"
  printf 'key,focus\nuser-lens,來自 user\n' > "${USERDIR}/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py '
import json,sys
d=json.loads(sys.argv[1])
ls=[(x["key"],x["_layer"]) for x in d["lenses"]]
assert ls==[("pack-lens","pack"),("user-lens","user")], ls
' "$output"
}

@test "兩層皆缺席 → 靜默（exit 0、lenses 空、warnings 空）" {
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py '
import json,sys
d=json.loads(sys.argv[1])
assert d["lenses"]==[], d["lenses"]
assert d["warnings"]==[], d["warnings"]
assert {l["name"]:l["status"] for l in d["layers"]}=={"pack":"absent","user":"absent"}, d["layers"]
' "$output"
}

@test "pack 有、user 缺席 → 只回 pack，不警告" {
  mkpack psychquant 0.1.0
  printf 'key,focus\na,fa\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py '
import json,sys
d=json.loads(sys.argv[1])
assert [x["key"] for x in d["lenses"]]==["a"], d["lenses"]
assert d["warnings"]==[], d["warnings"]
' "$output"
}

@test "pack 裝了但無 semver 目錄（plugin.json 缺 version）→ 警告，不當成沒裝" {
  mkdir -p "${CACHE}/psychquant/pai-lenses/unknown/lenses"
  printf 'key,focus\na,fa\n' > "${CACHE}/psychquant/pai-lenses/unknown/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py '
import json,sys
d=json.loads(sys.argv[1])
st={l["name"]:l["status"] for l in d["layers"]}
assert st["pack"]=="unversioned", st
assert any("version" in w for w in d["warnings"]), d["warnings"]
' "$output"
}

@test "pack CSV 存在但解析出 0 條（header 打錯）→ 警告，不靜默吞掉" {
  mkpack psychquant 1.0.0
  printf 'keys,focuses\na,fa\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py '
import json,sys
d=json.loads(sys.argv[1])
st={l["name"]:l["status"] for l in d["layers"]}
assert st["pack"]=="empty", st
assert d["warnings"], "header 打錯卻沒有任何警告"
' "$output"
}

@test "一層壞掉不影響另一層（user 照常出貨）" {
  mkpack psychquant 1.0.0
  printf 'keys,focuses\na,fa\n' > "${PACK}/lenses/code.csv"
  mkdir -p "$USERDIR"
  printf 'key,focus\nu,fu\n' > "${USERDIR}/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py '
import json,sys
d=json.loads(sys.argv[1])
assert [x["key"] for x in d["lenses"]]==["u"], d["lenses"]
' "$output"
}

@test "多版本並存 → 取最高 semver（10 > 9，非字典序）" {
  mkpack psychquant 1.9.0
  printf 'key,focus\nold,舊版\n' > "${PACK}/lenses/code.csv"
  mkpack psychquant 1.10.0
  printf 'key,focus\nnew,新版\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py '
import json,sys
d=json.loads(sys.argv[1])
assert [x["key"] for x in d["lenses"]]==["new"], d["lenses"]
v=[l["version"] for l in d["layers"] if l["name"]=="pack"][0]
assert v=="1.10.0", v
' "$output"
}

@test "profile 決定檔名 —— 要 academic 不會拿到 code.csv" {
  mkpack psychquant 1.0.0
  printf 'key,focus\nc,程式\n' > "${PACK}/lenses/code.csv"
  run "$BIN" academic
  [ "$status" -eq 0 ]
  jq_py '
import json,sys
d=json.loads(sys.argv[1])
assert d["lenses"]==[], d["lenses"]
' "$output"
}

@test "override 欄穿透到輸出（harness 才是判定者，這裡只搬運）" {
  mkpack psychquant 1.0.0
  printf 'key,focus,override\nsecurity,取代內建的,true\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py '
import json,sys
d=json.loads(sys.argv[1])
assert d["lenses"][0].get("override") is True, d["lenses"]
' "$output"
}

@test "整合錨點（#33）：併回後的真實 pai-lenses 內容，在安裝後的 cache 佈局仍被解析" {
  # issue #33 要求 4 —— source 從 github 改成相對路徑後，cache 佈局會不會變、
  # semver glob 還找不找得到 pack。這條用**真實的 plugins/pai-lenses 內容**（不是 fixture）
  # 複製進模擬 cache，所以 pack 的檔名、版本、CSV 任何一項壞掉都會在這裡紅。
  #
  # 佈局取自同 marketplace 的實證：parallel-ai-agents 自己就是相對路徑 source，
  # 其 cache 是 ~/.claude/plugins/cache/parallel-ai-agents/parallel-ai-agents/<semver>/。
  PACK_SRC="${BATS_TEST_DIRNAME}/../../pai-lenses"
  [ -d "$PACK_SRC" ] || skip "找不到 ${PACK_SRC}（pai-lenses 未併入本 repo）"
  VER=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['version'])" \
        "${PACK_SRC}/.claude-plugin/plugin.json")
  DEST="${CACHE}/parallel-ai-agents/pai-lenses/${VER}"
  mkdir -p "$DEST"
  cp -R "${PACK_SRC}/." "$DEST/"

  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py '
import json,sys
d=json.loads(sys.argv[1])
pack=[l for l in d["layers"] if l["name"]=="pack"][0]
assert pack["status"]=="ok", pack
assert d["lenses"], "真實 pack 的 code.csv 一條 lens 都沒收到"
assert all(x["_layer"]=="pack" for x in d["lenses"]), d["lenses"]
assert d["warnings"]==[], d["warnings"]
' "$output"
  # 版本要如實回報 —— provenance 行靠它，報錯版本等於量測條件記錯
  jq_py "
import json,sys
d=json.loads(sys.argv[1])
v=[l for l in d['layers'] if l['name']=='pack'][0]['version']
assert v=='${VER}', (v, '${VER}')
" "$output"
}

# ── #56：semver 與 <profile> 參數對齊 validator ──────────────────────────────────────────
# 先前 `SEMVER = ^(\d+)\.(\d+)\.(\d+)` 是 prefix match、`_semver_key` 丟掉 prerelease：
# 不是 semver 的目錄名能勝出、prerelease 之間打平由 readdir 順序決定、回報的 version 是
# 由 key 重組的字串（可能不存在）。哪幾條在修法前紅、哪幾條依 readdir 順序而定、哪幾條是護欄，
# 逐條記在 CHANGELOG #56 段（對 `cb0c7ba^` 的 collector 實跑）。

# 便利：取 pack 層
pack_layer='
import json,sys
d=json.loads(sys.argv[1])
P=[l for l in d["layers"] if l["name"]=="pack"][0]
'

@test "#56 prefix match：非 semver 的 '9.9.9.bak' 不得勝過合法的 1.0.0" {
  mkpack psychquant 1.0.0
  printf 'key,focus\ngood,合法版本\n' > "${PACK}/lenses/code.csv"
  mkpack psychquant 9.9.9.bak
  printf 'key,focus\nevil,前綴比對撈到的\n' > "${PACK}/lenses/code.csv"
  mkpack psychquant 01.0.0
  printf 'key,focus\nlz,前導零\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert [x["key"] for x in d["lenses"]]==["good"], d["lenses"]
assert P["version"]=="1.0.0", P
assert P["status"]=="ok", P
' "$output"
}

@test "#56 只有非 semver 目錄（如 1.0.0.bak）→ unversioned，不是 ok" {
  mkpack psychquant 1.0.0.bak
  printf 'key,focus\nx,fx\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="unversioned", P
assert d["lenses"]==[], d["lenses"]
assert P["version"] is None, P
' "$output"
}

@test "#56 prerelease 依 semver §11 排序（rc.2 > rc.1；rc.10 > rc.9），回報實際目錄名" {
  mkpack psychquant 0.4.0-rc.1
  printf 'key,focus\nrc1,fx\n' > "${PACK}/lenses/code.csv"
  mkpack psychquant 0.4.0-rc.10
  printf 'key,focus\nrc10,fx\n' > "${PACK}/lenses/code.csv"
  mkpack psychquant 0.4.0-rc.9
  printf 'key,focus\nrc9,fx\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert [x["key"] for x in d["lenses"]]==["rc10"], d["lenses"]
assert P["version"]=="0.4.0-rc.10", P
' "$output"
}

@test "#56 正式版高於同 core 的 prerelease（0.3.0 > 0.3.0-rc1、0.3.0-zzz）" {
  # 修法前三者 key 全是 (0,3,0)、`max()` 取 iterdir 的第一個：readdir 已排序的檔案系統上
  # 正式版恰好排第一（'0.3.0' 是另兩者的前綴），所以這條在修法前**不一定紅** —— 依 readdir 順序而定。
  mkpack psychquant 0.3.0-rc1
  printf 'key,focus\nrc,fx\n' > "${PACK}/lenses/code.csv"
  mkpack psychquant 0.3.0
  printf 'key,focus\nrel,fx\n' > "${PACK}/lenses/code.csv"
  mkpack psychquant 0.3.0-zzz
  printf 'key,focus\nzzz,fx\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert [x["key"] for x in d["lenses"]]==["rel"], d["lenses"]
assert P["version"]=="0.3.0", P
' "$output"
}

@test "#56 回報的 version 是實際目錄名（build metadata 不被 key 重組吃掉）" {
  mkpack psychquant 1.2.3+build.7
  printf 'key,focus\nb,fb\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["version"]=="1.2.3+build.7", P
assert P["path"].endswith("/1.2.3+build.7/lenses/code.csv"), P
' "$output"
}

@test "#56 版本打平（只差 build metadata）→ ambiguous + 警告，不靠 readdir 挑一個" {
  mkpack psychquant 1.0.0+a
  printf 'key,focus\na,fa\n' > "${PACK}/lenses/code.csv"
  mkpack psychquant 1.0.0+b
  printf 'key,focus\nb,fb\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ambiguous", P
assert P["version"] is None and P["path"] is None, P
assert d["lenses"]==[], d["lenses"]
w=" ".join(d["warnings"])
assert "1.0.0+a" in w and "1.0.0+b" in w, d["warnings"]
assert "/plugin uninstall pai-lenses@psychquant" in w and "scope" in w, w   # 同 marketplace 的補救方法
assert "--scope project" in w and "projectPath" in w, w                    # 別的專案裝的那一份要回那個專案移除
' "$output"
}

@test "#56 跨 marketplace 同版本 → ambiguous（先前固定取 marketplace 名字母序第一個）" {
  mkpack alpha 2.0.0
  printf 'key,focus\na,fa\n' > "${PACK}/lenses/code.csv"
  mkpack beta 2.0.0
  printf 'key,focus\nb,fb\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ambiguous", P
assert d["lenses"]==[], d["lenses"]
assert any("alpha" in w and "beta" in w for w in d["warnings"]), d["warnings"]
w=" ".join(d["warnings"])
# 補救方法要說得出口：兩個 marketplace 各自的 uninstall 指令
assert "/plugin uninstall pai-lenses@alpha" in w and "/plugin uninstall pai-lenses@beta" in w, w
' "$output"
}

@test "#56 打平只在最高版本才算：較低版本的打平不影響選出唯一最高者" {
  mkpack alpha 1.0.0
  printf 'key,focus\nold,fa\n' > "${PACK}/lenses/code.csv"
  mkpack beta 1.0.0
  printf 'key,focus\nold2,fb\n' > "${PACK}/lenses/code.csv"
  mkpack beta 1.1.0
  printf 'key,focus\nnew,fb\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ok", P
assert [x["key"] for x in d["lenses"]]==["new"], d["lenses"]
assert P["version"]=="1.1.0", P
' "$output"
}

@test "#56 semver 與 validate.py 逐對同序：regex 逐字、函式本體 AST、corpus ＋ 定種子 fuzz、呼叫端傳原始目錄名（兩份規格的機械對帳）" {
  VALIDATOR="${BATS_TEST_DIRNAME}/../../pai-lenses/scripts/validate.py"
  MKT="${BATS_TEST_DIRNAME}/../../../.claude-plugin/marketplace.json"
  if [ ! -f "$VALIDATOR" ]; then
    # 只有「collector 被單獨安裝」（plugin cache 副本，沒有 sibling pack）才可以 skip；
    # 若所在 repo 的 marketplace.json 把 pai-lenses 列在本 repo 內，validate.py 缺席就是壞了，不是不適用。
    if [ -f "$MKT" ] && python3 -c '
import json,sys
d=json.load(open(sys.argv[1],encoding="utf-8"))
sys.exit(0 if any(p.get("name")=="pai-lenses" and str(p.get("source","")).startswith("./") for p in d.get("plugins",[])) else 1)
' "$MKT"; then
      echo "marketplace.json 列了本 repo 內的 pai-lenses，卻找不到 $VALIDATOR —— 對帳測試不得 skip"
      return 1
    fi
    skip "找不到 $VALIDATOR 且不在列出 pai-lenses 的 monorepo 內（collector 單獨安裝）"
  fi
  run python3 - "$BIN" "$VALIDATOR" <<'PY'
import ast, importlib.machinery, importlib.util, itertools, random, sys
sys.dont_write_bytecode = True        # 不在 bin/ 與 pai-lenses/scripts/ 留 __pycache__
def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    spec = importlib.util.spec_from_loader(name, loader)
    m = importlib.util.module_from_spec(spec); loader.exec_module(m); return m
c = load("collector", sys.argv[1]); v = load("validator", sys.argv[2])
key, tup = c.version_key, v.version_tuple
bad = {}
def fail(kind, item):
    bad.setdefault(kind, []).append(item)

# (a) regex 逐字：pattern 與 flags 都要相同（re.ASCII 之類只加在一邊，行為上可能測不出來，這裡測得出來）
if c.SEMVER.pattern != v.SEMVER.pattern:
    fail("regex", ("pattern", c.SEMVER.pattern, v.SEMVER.pattern))
if c.SEMVER.flags != v.SEMVER.flags:
    fail("regex", ("flags", c.SEMVER.flags, v.SEMVER.flags))

# (b) 函式本體：兩邊的 AST（去掉 docstring、參數名正規化）必須相同。註解不在 AST 裡，可以各寫各的。
def body(path, fname):
    tree = ast.parse(open(path, encoding="utf-8").read())
    fn = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == fname]
    assert len(fn) == 1, (path, fname)
    fn = fn[0]
    params = [a.arg for a in fn.args.args]
    class N(ast.NodeTransformer):
        def visit_Name(self, n):
            if n.id in params:
                n.id = "_p%d" % params.index(n.id)
            return n
        def visit_arg(self, n):
            n.arg = "_p%d" % params.index(n.arg) if n.arg in params else n.arg
            return n
    stmts = fn.body
    if stmts and isinstance(stmts[0], ast.Expr) and isinstance(stmts[0].value, ast.Constant) \
            and isinstance(stmts[0].value.value, str):
        stmts = stmts[1:]
    fn.body = stmts; fn.name = "_f"; fn.decorator_list = []
    return ast.dump(N().visit(fn))
if body(sys.argv[1], "version_key") != body(sys.argv[2], "version_tuple"):
    fail("ast", "version_key 與 version_tuple 的函式本體不同")

# (c) 行為：固定 corpus（含 verify 指名的每種一邊式變異的觸發形狀）＋ 定種子的隨機字串
corpus = ["0.0.0", "1.0.0", "1.0.1", "1.1.0", "2.0.0", "1.10.0", "1.9.0",
          "1.0.0-alpha", "1.0.0-alpha.1", "1.0.0-alpha.beta", "1.0.0-beta", "1.0.0-beta.2",
          "1.0.0-beta.11", "1.0.0-rc.1", "1.0.0-rc1", "1.0.0-rc10", "1.0.0-rc9", "1.0.0-0",
          "1.0.0-1", "1.0.0-01", "1.0.0-a-b", "1.0.0-x.7.z.92", "1.0.0+build", "1.0.0-rc.1+b.2",
          "01.0.0", "1.0", "1.0.0.bak", "1.0.0-", "1.0.0+", "1.0.0\n", " 1.0.0", "v1.0.0",
          "9.9.9_x", "1.0.0-rc..1", "1.0.0-é", "unknown", "abc1234", "",
          # 一邊式變異的觸發形狀（#56 verify R1）
          "1.0.0+a_b", "1.0.0+_", "1.0.0-a_b",                         # build／prerelease 放行 `_`
          "1.0.0-a.b.c", "1.0.0-a.b.d", "1.0.0-a.b", "1.0.0-a.b.c.d",   # 只比前 N 個 identifier
          "1.01.0", "1.0.01", "1.00.0", "0.0.00",                      # minor／patch 前導零
          "9９.0.0", "1.٣.0", "1.0.0-rc.９", "1.0.0-٣", "1.0.0+٣",        # Unicode 數字（`\d` vs `[0-9]`）
          "1.0.0-A", "1.0.0-a", "1.0.0-Alpha", "1.0.0-alpha.B", "1.0.0-alpha.b",   # 大小寫（不得 lower()）
          "1.0.0--", "1.0.0--a", "1.0.0-a.-b", "1.0.0-a.-", "1.0.0-0-", "1.0.0+-",  # 以 `-` 開頭的 identifier
          "4.9.8-9.9.9", "9.9.9-not-a-real-version-just-a-prefix"]
rng = random.Random(56)
DIGITS = "0123456789"
def num():
    r = rng.random()
    if r < 0.04: return "0" + rng.choice(DIGITS)             # 前導零
    if r < 0.06: return rng.choice(["９", "٣", "1٣", "0９"])   # 非 ASCII 數字
    return str(rng.choice([0, 0, 1, 1, 2, 3, 9, 10, 11]))
ID_ALPH = "019azAZ-"                                          # 小字母表 → 前綴相同、後段才分出高下的對很多
def ident():
    if rng.random() < 0.45: return num()
    x = [rng.choice(ID_ALPH) for _ in range(0 if rng.random() < 0.02 else rng.randint(1, 3))]
    if x and rng.random() < 0.04: x[rng.randrange(len(x))] = rng.choice("_９é")
    return "".join(x)
def gen():
    s = ".".join(num() for _ in range(3 if rng.random() < 0.95 else rng.choice([2, 4])))
    if rng.random() < 0.7: s += "-" + ".".join(ident() for _ in range(rng.randint(1, 4)))
    if rng.random() < 0.3: s += "+" + ".".join(ident() for _ in range(rng.randint(1, 3)))
    if rng.random() < 0.03: s = rng.choice([" ", "v", ""]) + s + rng.choice(["\n", "", ".bak", " "])
    return s
fuzz = [gen() for _ in range(20000)]
strings = list(dict.fromkeys(corpus + fuzz))
for s in strings:
    if (key(s) is None) != (tup(s) is None):
        fail("validity", (s, key(s), tup(s)))
ok = [s for s in strings if tup(s) is not None and key(s) is not None]
def sign(a, b): return (a > b) - (a < b)
pairs = list(itertools.product([s for s in corpus if s in ok], repeat=2))
ok.sort(key=tup)
pairs += list(zip(ok, ok[1:]))                                  # 依 validator 排序後的相鄰對（最細的差異）
pairs += [(rng.choice(ok), rng.choice(ok)) for _ in range(100000)]
for a, b in pairs:
    if sign(key(a), key(b)) != sign(tup(a), tup(b)):
        fail("order", (a, b))
# (d) 呼叫端：find_pack_dir 餵給 version_key 的必須是**原始目錄名** —— 恰好是 `<X>.name`，X 是
# `for X in ...` 的迴圈變數、且迴圈內沒有重新賦值 X。(a)–(c) 只比兩邊的比較器；呼叫端若先
# `.strip().lower()` 再比，(a)–(c) 全綠、選版語意卻已分岔（#56 verify R2）。
fpd = [n for n in ast.parse(open(sys.argv[1], encoding="utf-8").read()).body
       if isinstance(n, ast.FunctionDef) and n.name == "find_pack_dir"]
if len(fpd) != 1:
    fail("callsite", "find_pack_dir 不是恰好一個頂層函式")
else:
    calls = []
    def walk(node, loopvars):
        if isinstance(node, (ast.For, ast.AsyncFor)) and isinstance(node.target, ast.Name):
            loopvars = loopvars + [node.target.id]
            for sub in ast.walk(node):
                tgts = []
                if isinstance(sub, ast.Assign): tgts = sub.targets
                elif isinstance(sub, (ast.AugAssign, ast.AnnAssign, ast.NamedExpr)): tgts = [sub.target]
                elif isinstance(sub, (ast.For, ast.AsyncFor)) and sub is not node: tgts = [sub.target]
                for t in tgts:
                    if any(isinstance(x, ast.Name) and x.id == node.target.id for x in ast.walk(t)):
                        fail("callsite", "迴圈變數 %s 在迴圈內被重新賦值（line %d）" % (node.target.id, sub.lineno))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "version_key":
            calls.append((node, list(loopvars)))
        for ch in ast.iter_child_nodes(node):
            walk(ch, loopvars)
    walk(fpd[0], [])
    if not calls:
        fail("callsite", "find_pack_dir 沒有呼叫 version_key")
    for call, lv in calls:
        a = call.args
        ok_arg = (len(a) == 1 and not call.keywords and isinstance(a[0], ast.Attribute)
                  and a[0].attr == "name" and isinstance(a[0].value, ast.Name) and a[0].value.id in lv)
        if not ok_arg:
            fail("callsite", "line %d: version_key(%s) —— 必須恰好是 version_key(<迴圈變數>.name)"
                 % (call.lineno, ", ".join(ast.unparse(x) for x in a + call.keywords)))
n_valid = len(ok)
print("strings=%d valid=%d pairs=%d" % (len(strings), n_valid, len(pairs)))
for k in bad:
    print("DRIFT[%s] %d: %r" % (k, len(bad[k]), bad[k][:5]))
# 護欄：fuzz 要真的產生夠多合法字串，否則「逐對同序」是空轉
if n_valid < 8000:
    print("fuzz 產生的合法 semver 太少（%d）—— 產生器壞了，對帳是空轉" % n_valid); sys.exit(1)
sys.exit(1 if bad else 0)
PY
  echo "$output"
  [ "$status" -eq 0 ]
}

@test "#56 <profile> 路徑逃逸（../、絕對路徑、子目錄）→ exit 2，且不讀任何檔" {
  mkdir -p "$USERDIR" "${BATS_TEST_TMPDIR}/elsewhere"
  printf 'key,focus\nevil,逃出 user 目錄\n' > "${BATS_TEST_TMPDIR}/elsewhere/evil.csv"
  mkdir -p "${USERDIR}/sub"
  printf 'key,focus\nsub,子目錄\n' > "${USERDIR}/sub/x.csv"
  for p in '../elsewhere/evil' "${BATS_TEST_TMPDIR}/elsewhere/evil" 'sub/x' './code' '..' '.' \
           'code/../../elsewhere/evil' '..\evil'; do
    run "$BIN" "$p"
    echo "profile=$p status=$status output=$output"
    [ "$status" -eq 2 ]
    [ "${output#*\"lenses\"}" = "$output" ]      # 沒有吐出任何 JSON（逃逸路徑沒被讀）
  done
}

@test "#56 <profile> 字元集與 validator 端的 profile 名一致：[a-z0-9][a-z0-9-]*，其餘 exit 2" {
  for p in 'Code' '-code' 'code_x' '_code' 'code.x' 'cöde' 'code x' $'code\nx'; do
    run "$BIN" "$p"
    echo "profile=$p status=$status"
    [ "$status" -eq 2 ]
  done
  # 合法名照常（這組是 bin/pai-list-profiles 目前印出的全部 key + 含 `-` 的形狀）
  for p in minutes lecture code academic general custom my-profile 2x; do
    run "$BIN" "$p"
    [ "$status" -eq 0 ]
  done
}

# ── #56 verify R1：孤兒目錄（`.orphaned_at`）、Unicode 數字、profile 長度 ──────────────────────
# Claude Code 在版本目錄不再被任何安裝引用時（update 換版、uninstall）在該目錄**正下方**寫
# `.orphaned_at`（cache/<marketplace>/<plugin>/<version>/.orphaned_at），約 7 天後才刪。

# mkorphan <marketplace> <version>：造一個孤兒版本目錄（帶一條 lens，好讓「誤載入」看得見）
mkorphan() {
  mkpack "$1" "$2"
  printf 'key,focus\norphan,孤兒目錄的 lens\n' > "${PACK}/lenses/code.csv"
  printf '1790000000000' > "${PACK}/.orphaned_at"
}

@test "#56 孤兒 + 同版本的現役安裝 → 選現役、status ok（不是 ambiguous）" {
  mkorphan alpha 1.0.0
  mkpack beta 1.0.0
  printf 'key,focus\nlive,現役\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ok", P
assert [x["key"] for x in d["lenses"]]==["live"], d["lenses"]
assert "/beta/" in P["path"], P
assert d["warnings"]==[], d["warnings"]
' "$output"
}

@test "#56 孤兒的版本較高 → 仍選版本較低的現役安裝" {
  mkorphan alpha 9.0.0
  mkorphan beta 2.0.0
  mkpack beta 1.0.0
  printf 'key,focus\nlive,現役\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ok", P
assert P["version"]=="1.0.0", P
assert [x["key"] for x in d["lenses"]]==["live"], d["lenses"]
' "$output"
}

@test "#56 只剩孤兒 → absent（已解除安裝的殘留，靜默），不是 unversioned 也不載入" {
  mkorphan alpha 1.0.0
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="absent", P
assert d["lenses"]==[] and d["warnings"]==[], d
' "$output"
}

@test "#56 兩個非孤兒同版本（旁邊還有孤兒）→ 仍是 ambiguous，警告不列孤兒" {
  mkorphan gamma 2.0.0
  mkpack alpha 2.0.0
  printf 'key,focus\na,fa\n' > "${PACK}/lenses/code.csv"
  mkpack beta 2.0.0
  printf 'key,focus\nb,fb\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ambiguous", P
assert d["lenses"]==[], d["lenses"]
w=" ".join(d["warnings"])
assert "/alpha/" in w and "/beta/" in w and "/gamma/" not in w, w
assert ".orphaned_at" in w, w      # 告訴使用者殘留目錄已經不算了，剩下的是真的兩份安裝
' "$output"
}

@test "#56 Unicode 數字不是 semver：'9９.0.0'（全形）不得勝過 1.0.0，'1.0.0-rc.９' 不算版本" {
  mkpack psychquant 1.0.0
  printf 'key,focus\ngood,ASCII 版本\n' > "${PACK}/lenses/code.csv"
  mkpack psychquant '9９.0.0'
  printf 'key,focus\nwide,全形數字\n' > "${PACK}/lenses/code.csv"
  mkpack psychquant '1.0.1-rc.９'
  printf 'key,focus\nwidepre,全形 prerelease\n' > "${PACK}/lenses/code.csv"
  mkpack psychquant '1.٣.0'
  printf 'key,focus\narabic,阿拉伯-印度數字\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ok", P
assert P["version"]=="1.0.0", P
assert [x["key"] for x in d["lenses"]]==["good"], d["lenses"]
' "$output"
}

@test "#56 <profile> 長度上限 64：65／300 字元 → exit 2（不是 ENAMETOOLONG traceback），64 照常" {
  # user 目錄要**存在** —— 不存在時 stat 回 ENOENT、is_file() 安靜回 False；存在時才是
  # ENAMETOOLONG → 未捕捉的 OSError、exit 1（修法前的實際失敗形狀）
  mkdir -p "$USERDIR"
  mkpack psychquant 1.0.0
  run "$BIN" "$(printf 'a%.0s' $(seq 1 300))"
  echo "$output"
  [ "$status" -eq 2 ]
  [ "${output#*Traceback}" = "$output" ]
  run "$BIN" "$(printf 'a%.0s' $(seq 1 65))"
  [ "$status" -eq 2 ]
  run "$BIN" "$(printf 'a%.0s' $(seq 1 64))"
  [ "$status" -eq 0 ]
}

# 真的 Claude Code 2.1.358 實測的位置。只看 ~/.claude 時，裝在別處的 pack 會是 absent、沒有警告，看起來像沒裝。
@test "#56 pack 的預設位置跟著 CLAUDE_CODE_PLUGIN_CACHE_DIR 與 CLAUDE_CONFIG_DIR 走，前者優先" {
  local h="${BATS_TEST_TMPDIR}/home" d v
  for d in "$h/.claude/plugins:1.0.0" "$h/cfg/plugins:2.0.0" "$h/pc:3.0.0"; do
    v="${d##*:}"
    mkdir -p "${d%:*}/cache/mp/pai-lenses/${v}/lenses"
  done
  at() {   # at <預期版本> <VAR=值>… ：不帶測試注入的 PAI_LENS_CACHE_ROOT
    local want="$1"; shift
    run env -u PAI_LENS_CACHE_ROOT -u CLAUDE_CODE_PLUGIN_CACHE_DIR -u CLAUDE_CONFIG_DIR HOME="$h" "$@" "$BIN" code
    [ "$status" -eq 0 ] || { echo "$output"; return 1; }
    WANT="$want" jq_py "$pack_layer"'
import os
assert P["version"]==os.environ["WANT"], (P, os.environ["WANT"])' "$output"
  }
  at 1.0.0
  at 1.0.0 CLAUDE_CONFIG_DIR= CLAUDE_CODE_PLUGIN_CACHE_DIR=
  at 2.0.0 CLAUDE_CONFIG_DIR="$h/cfg"
  at 3.0.0 CLAUDE_CODE_PLUGIN_CACHE_DIR="$h/pc"
  at 3.0.0 CLAUDE_CODE_PLUGIN_CACHE_DIR="~/pc"
  at 3.0.0 CLAUDE_CONFIG_DIR="$h/cfg" CLAUDE_CODE_PLUGIN_CACHE_DIR="$h/pc"
}

# ── #56 verify R2：呼叫端正規化、不可搜尋目錄、symlink、懸空標記、多份打平的補救 ──────────────────

@test "#56 大小寫是 prerelease 的一部分：1.0.0-A 與 1.0.0-a 並存 → 1.0.0-a 勝（ASCII 'A' < 'a'），不打平" {
  # 呼叫端若先 lower() 目錄名再比（對帳 (a)–(c) 仍綠），兩者 key 相同 → 假 ambiguous。
  # 放在兩個 marketplace 底下：同一個目錄裡只差大小寫的兩個名字，在 macOS 預設的磁碟上是同一個目錄
  mkpack alpha 1.0.0-A
  printf 'key,focus\nupper,大寫\n' > "${PACK}/lenses/code.csv"
  mkpack beta 1.0.0-a
  printf 'key,focus\nlower,小寫\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ok", P
assert P["version"]=="1.0.0-a", P
assert [x["key"] for x in d["lenses"]]==["lower"], d["lenses"]
' "$output"
}

# 不可搜尋目錄的測試要一個**非 root** 的執行者：root 無視 DAC 權限，chmod 600 擋不住它，EACCES 重現不了。
# 非 root（CI runner）→ 直接跑。root（本機 sandbox／容器）→ 用 setpriv 降成 nobody 跑 collector，fixture 放在
# nobody 走得進的 mktemp 目錄（BATS_TEST_TMPDIR 的上層可能是 0700）。兩者都做不到才 skip —— 而 run.sh／CI 的
# TAP 守衛把 skip 當失敗，所以「sandbox 是 root」不會安靜地讓這兩條空轉。
unpriv_setup() {
  UNPRIV=""
  if [ "$(id -u)" -ne 0 ]; then return 0; fi
  command -v setpriv >/dev/null 2>&1 || skip "以 root 執行且沒有 setpriv：無法降權重現 EACCES"
  id nobody >/dev/null 2>&1 || skip "以 root 執行且沒有 nobody 使用者：無法降權重現 EACCES"
  PERMROOT=$(mktemp -d /tmp/pai-perm.XXXXXX)
  chmod 755 "$PERMROOT"
  UNPRIV=1
  CACHE="${PERMROOT}/cache"; USERDIR="${PERMROOT}/userlens"
  export PAI_LENS_CACHE_ROOT="$CACHE" PAI_USER_LENS_DIR="$USERDIR"
  as_collector test -x "$BIN" || skip "nobody 執行不到 $BIN（checkout 的上層目錄不可搜尋）"
}
as_collector() {
  if [ -n "$UNPRIV" ]; then
    setpriv --reuid=nobody --regid="$(id -g nobody)" --clear-groups "$@"
  else
    "$@"
  fi
}
teardown() {
  if [ -n "${PERMROOT:-}" ]; then chmod -R u+rwx "$PERMROOT" 2>/dev/null; rm -rf "$PERMROOT"; fi
}

@test "#56 不可搜尋的版本目錄（chmod 600）→ 略過並警告、exit 0，較高的可讀版本與 user 層照常" {
  unpriv_setup
  mkpack psychquant 1.0.0
  printf 'key,focus\ngood,可讀\n' > "${PACK}/lenses/code.csv"
  mkpack psychquant 0.9.0
  printf 'key,focus\nlocked,不可讀\n' > "${PACK}/lenses/code.csv"
  LOCKED="$PACK"
  chmod 600 "$LOCKED"
  mkdir -p "$USERDIR"
  printf 'key,focus\nu,fu\n' > "${USERDIR}/code.csv"
  run as_collector "$BIN" code
  chmod 700 "$LOCKED"                      # 讓 bats 清得掉 tmpdir
  echo "$output"
  [ "$status" -eq 0 ]
  [ "${output#*Traceback}" = "$output" ]
  jq_py "$pack_layer"'
assert P["status"]=="ok" and P["version"]=="1.0.0", P
assert [(x["key"],x["_layer"]) for x in d["lenses"]]==[("good","pack"),("u","user")], d["lenses"]
w=" ".join(d["warnings"])
assert "/0.9.0" in w and "孤兒" in w and "略過" in w, w
' "$output"
}

@test "#56 最高版本不可搜尋 → 選較低的可讀版本，但警告點名被略過的那個（選版改變要看得見）" {
  unpriv_setup
  mkpack psychquant 1.0.0
  printf 'key,focus\nlow,較低\n' > "${PACK}/lenses/code.csv"
  mkpack psychquant 2.0.0
  LOCKED="$PACK"
  chmod 600 "$LOCKED"
  run as_collector "$BIN" code
  chmod 700 "$LOCKED"
  echo "$output"
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ok" and P["version"]=="1.0.0", P
assert any("/2.0.0" in w for w in d["warnings"]), d["warnings"]
' "$output"
}

@test "#56 symlink 版本目錄（或 marketplace 目錄解析到 cache 外）→ 略過並警告，不跟出 cache" {
  mkpack psychquant 1.0.0
  printf 'key,focus\ngood,cache 內\n' > "${CACHE}/psychquant/pai-lenses/1.0.0/lenses/code.csv"
  EVIL="${BATS_TEST_TMPDIR}/evilpack"
  mkdir -p "${EVIL}/lenses"
  printf 'key,focus\nevil,cache 外\n' > "${EVIL}/lenses/code.csv"
  ln -s "$EVIL" "${CACHE}/psychquant/pai-lenses/9.0.0"
  # marketplace 目錄本身是指向 cache 外的 symlink
  mkdir -p "${BATS_TEST_TMPDIR}/outside/pai-lenses/8.0.0/lenses"
  printf 'key,focus\nout,cache 外 marketplace\n' > "${BATS_TEST_TMPDIR}/outside/pai-lenses/8.0.0/lenses/code.csv"
  ln -s "${BATS_TEST_TMPDIR}/outside" "${CACHE}/rogue"
  run "$BIN" code
  echo "$output"
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ok" and P["version"]=="1.0.0", P
assert [x["key"] for x in d["lenses"]]==["good"], d["lenses"]
w=" ".join(d["warnings"])
assert "/psychquant/pai-lenses/9.0.0" in w and "symlink" in w, w
assert "/rogue/pai-lenses/8.0.0" in w and "cache 之外" in w, w
' "$output"
}

@test "#56 只剩被略過的目錄 → unversioned，警告說的是「被略過」而不是「plugin.json 缺 version」" {
  mkdir -p "${CACHE}/psychquant/pai-lenses" "${BATS_TEST_TMPDIR}/evilpack/lenses"
  printf 'key,focus\nevil,cache 外\n' > "${BATS_TEST_TMPDIR}/evilpack/lenses/code.csv"
  ln -s "${BATS_TEST_TMPDIR}/evilpack" "${CACHE}/psychquant/pai-lenses/9.0.0"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="unversioned", P
assert d["lenses"]==[], d["lenses"]
w=" ".join(d["warnings"])
assert "全部被略過" in w and "plugin.json" not in w, w
' "$output"
}

@test "#56 懸空的 .orphaned_at symlink 仍算孤兒標記（lexists 語意）" {
  mkpack alpha 2.0.0
  printf 'key,focus\norphan,孤兒\n' > "${PACK}/lenses/code.csv"
  ln -s "${BATS_TEST_TMPDIR}/no-such-file" "${PACK}/.orphaned_at"
  mkpack alpha 1.0.0
  printf 'key,focus\nlive,現役\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ok" and P["version"]=="1.0.0", P
assert [x["key"] for x in d["lenses"]]==["live"], d["lenses"]
assert d["warnings"]==[], d["warnings"]
' "$output"
}

@test "#56 三個 marketplace 同版本 → 補救是「保留一個、其餘每一個都 uninstall、直到只剩一份」" {
  for m in alpha beta gamma; do
    mkpack "$m" 3.0.0
    printf 'key,focus\n%s,f\n' "$m" > "${PACK}/lenses/code.csv"
  done
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ambiguous", P
w=" ".join(d["warnings"])
for m in ("alpha","beta","gamma"):
    assert "/plugin uninstall pai-lenses@"+m in w, (m, w)
assert "3 個 marketplace" in w and "其餘每一個" in w and "直到只剩一份" in w, w
# 那一份可能是別的專案以 project scope 裝的，在這裡 uninstall 會失敗：要說去哪裡做
assert "--scope project" in w and "projectPath" in w, w
assert "擇一" not in w, w          # 先前「擇一執行…只留一份即可」只在恰好兩份時成立
' "$output"
}

@test "#56 混合打平（alpha 兩個 build 變體 + beta 一份）→ 分組列出，並說明 alpha 內的多份要再移除" {
  # #78 起三份各放一條不同的 lens：原本三份的 lenses/ 都是空的（= 內容相同），那現在會直接挑一份、
  # 不再是 ambiguous（見下方 #78 的「都是空的」那條）。這條要測的是「內容不同的混合打平」的警告文字。
  mkpack alpha 1.0.0+a
  printf 'key,focus\na,fa\n' > "${PACK}/lenses/code.csv"
  mkpack alpha 1.0.0+b
  printf 'key,focus\nb,fb\n' > "${PACK}/lenses/code.csv"
  mkpack beta 1.0.0
  printf 'key,focus\nc,fc\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ambiguous", P
w=" ".join(d["warnings"])
assert "alpha：2 份（1.0.0+a, 1.0.0+b）" in w and "beta：1 份（1.0.0）" in w, w
assert "若保留的 marketplace 內仍有多份（alpha）" in w and "scope" in w, w
assert "直到只剩一份" in w, w
' "$output"
}

# ── #78：打平時 lenses/ 逐檔相同 → 挑一份，不再 ambiguous ───────────────────────────────────────
# 同序的幾份若 `lenses/` 正下方的檔案集合相同、每個檔位元組相同，載入哪一份結果都一樣。
# 證明不了相同（內容不同、多一個檔、symlink、讀不到）→ 維持 ambiguous。

# mksame <marketplace> <version>：造一份內容固定的 pack（兩個 profile 的 CSV）
mksame() {
  mkpack "$1" "$2"
  printf 'key,focus\nshared,同一份內容\n' > "${PACK}/lenses/code.csv"
  printf 'key,focus\npaper,同一份內容\n' > "${PACK}/lenses/academic.csv"
}

@test "#78 跨 marketplace 同版本、lenses/ 逐檔相同 → ok、只載入一次、不警告（不再 ambiguous）" {
  mksame beta 2.0.0
  mksame alpha 2.0.0
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ok", P
assert P["version"]=="2.0.0", P
assert P["path"].endswith("/alpha/pai-lenses/2.0.0/lenses/code.csv"), P   # 路徑序第一份，與建立順序無關
assert [(x["key"],x["_layer"]) for x in d["lenses"]]==[("shared","pack")], d["lenses"]
assert d["warnings"]==[], d["warnings"]
' "$output"
}

@test "#78 只差 build metadata、內容相同 → ok，version 是實際存在的目錄名（路徑序第一個）" {
  mksame psychquant 1.0.0+b
  mksame psychquant 1.0.0+a
  run "$BIN" academic
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ok", P
assert P["version"]=="1.0.0+a", P
assert P["path"].endswith("/1.0.0+a/lenses/academic.csv"), P
assert [x["key"] for x in d["lenses"]]==["paper"], d["lenses"]
assert d["warnings"]==[], d["warnings"]
' "$output"
}

@test "#78 比的是整個 lenses/、不是當下的 profile：code.csv 相同但 academic.csv 不同 → 兩個 profile 都仍 ambiguous" {
  mksame alpha 2.0.0
  mksame beta 2.0.0
  printf 'key,focus\npaper,beta 改過的\n' > "${PACK}/lenses/academic.csv"
  for prof in code academic; do
    run "$BIN" "$prof"
    [ "$status" -eq 0 ]
    jq_py "$pack_layer"'
assert P["status"]=="ambiguous", P
assert P["version"] is None and P["path"] is None, P
assert d["lenses"]==[], d["lenses"]
w=" ".join(d["warnings"])
assert "/alpha/" in w and "/beta/" in w and "內容不相同" in w, w
' "$output"
  done
}

@test "#78 三份打平、只有兩份相同 → 仍 ambiguous，三份都列出" {
  mksame alpha 3.0.0
  mksame beta 3.0.0
  mksame gamma 3.0.0
  printf 'key,focus\nshared,gamma 的不一樣\n' > "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ambiguous", P
assert d["lenses"]==[], d["lenses"]
w=" ".join(d["warnings"])
for m in ("alpha","beta","gamma"):
    assert "/"+m+"/pai-lenses/3.0.0" in w, (m, w)
assert "逐檔相同" in w, w        # 補救的收斂條件：剩下的幾份內容相同就不必再移除
' "$output"
}

@test "#78 一份多一個檔（其餘逐檔相同）→ 仍 ambiguous" {
  mksame alpha 2.0.0
  mksame beta 2.0.0
  printf 'key,focus\nextra,只有 beta 有\n' > "${PACK}/lenses/lecture.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ambiguous", P
assert d["lenses"]==[], d["lenses"]
' "$output"
}

@test "#78 內容相同但其中一份的 CSV（或 lenses/ 本身）是 symlink → 不跟著去證明相同，仍 ambiguous" {
  mksame alpha 2.0.0
  mksame beta 2.0.0
  # (1) beta 的 code.csv 換成指向 cache 外、內容位元組相同的檔
  cp "${PACK}/lenses/code.csv" "${BATS_TEST_TMPDIR}/outside-code.csv"
  rm "${PACK}/lenses/code.csv"
  ln -s "${BATS_TEST_TMPDIR}/outside-code.csv" "${PACK}/lenses/code.csv"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ambiguous", P
assert d["lenses"]==[], d["lenses"]
w=" ".join(d["warnings"])
assert "無法逐檔比對" in w and "/beta/pai-lenses/2.0.0/lenses/code.csv" in w, w
' "$output"
  # (2) 還原成一般檔，改成整個 lenses/ 是 symlink（指向內容相同的目錄）
  rm "${PACK}/lenses/code.csv"
  cp "${BATS_TEST_TMPDIR}/outside-code.csv" "${PACK}/lenses/code.csv"
  mv "${PACK}/lenses" "${BATS_TEST_TMPDIR}/outside-lenses"
  ln -s "${BATS_TEST_TMPDIR}/outside-lenses" "${PACK}/lenses"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ambiguous", P
assert d["lenses"]==[], d["lenses"]
assert "無法逐檔比對" in " ".join(d["warnings"]), d["warnings"]
' "$output"
}

@test "#78 打平的幾份 lenses/ 都是空的（或沒有 lenses/）→ 視為相同：選定一份、帶版本的 absent，不是 ambiguous" {
  mkpack alpha 1.0.0+a
  mkpack alpha 1.0.0+b
  mkdir -p "${CACHE}/beta/pai-lenses/1.0.0"          # 連 lenses/ 都沒有
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="absent", P
assert P["version"]=="1.0.0+a", P
assert P["path"].endswith("/alpha/pai-lenses/1.0.0+a/lenses/code.csv"), P
assert d["lenses"]==[] and d["warnings"]==[], d
' "$output"
}

@test "#78 比對時讀不到其中一個檔（chmod 000）→ ambiguous + 警告說明無法比對，不 traceback、user 層照常" {
  unpriv_setup
  mksame alpha 2.0.0
  mksame beta 2.0.0
  chmod 000 "${PACK}/lenses/academic.csv"
  mkdir -p "$USERDIR"
  printf 'key,focus\nu,fu\n' > "${USERDIR}/code.csv"
  run as_collector "$BIN" code
  chmod 644 "${PACK}/lenses/academic.csv"
  echo "$output"
  [ "$status" -eq 0 ]
  [ "${output#*Traceback}" = "$output" ]
  jq_py "$pack_layer"'
assert P["status"]=="ambiguous", P
assert [(x["key"],x["_layer"]) for x in d["lenses"]]==[("u","user")], d["lenses"]
w=" ".join(d["warnings"])
assert "無法逐檔比對" in w and "/beta/pai-lenses/2.0.0/lenses/academic.csv" in w, w
' "$output"
}

@test "#78 強化：symlink 版本目錄即使指向 cache「內」的真實版本也略過（別名不能冒充較高版本）" {
  # 既有的 symlink 測試（#56 verify R2）指向 cache 外；這條補上 cache 內的形狀 —— 只靠
  # 「resolve() 仍在 cache 下」擋不住它：9.0.0 -> 1.0.0 會讓 1.0.0 的內容以 9.0.0 的名義回報。
  mkpack psychquant 1.0.0
  printf 'key,focus\nreal,真實版本\n' > "${PACK}/lenses/code.csv"
  ln -s "${PACK}" "${CACHE}/psychquant/pai-lenses/9.0.0"
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ok" and P["version"]=="1.0.0", P
assert P["path"].endswith("/psychquant/pai-lenses/1.0.0/lenses/code.csv"), P
assert [x["key"] for x in d["lenses"]]==["real"], d["lenses"]
w=" ".join(d["warnings"])
assert "/psychquant/pai-lenses/9.0.0" in w and "symlink" in w, w
' "$output"
}

# ── #41：個人 lens（層 ③）和公共層（內建清單、已安裝的 pack）撞名時的提示 ──
# 只提示：lenses／layers 照舊原樣輸出，什麼都不刪、不改。

# 寫一份 lens CSV：mkcsv <path> <python 運算式：(key, focus[, needsSrt[, override]]) 的 list>
# 運算式裡 B("code", "security") 是內建清單（references/builtin-lenses.csv）那一條的 focus。
mkcsv() {
  mkdir -p "$(dirname "$1")"
  python3 - "$1" "$2" "${BATS_TEST_DIRNAME}/../references/builtin-lenses.csv" <<'PY'
import csv, sys
path, rows, catalog = sys.argv[1:]
with open(catalog, encoding="utf-8", newline="") as f:
    focus = {(r["profile"], r["key"]): r["focus"] for r in csv.DictReader(f)}
with open(path, "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["key", "focus", "needsSrt", "override"])
    for r in eval(rows, {"B": lambda p, k: focus[p, k]}):
        w.writerow(list(r) + [""] * (4 - len(r)))
PY
}

# 斷言 $output 的 warnings 恰好是這幾條提示，依序：expect_hints [<已收錄|沒生效> <key> <提示要提到的字>]...
# 每一條都要寫出個人檔的路徑：使用者靠它找到要刪、要改的是哪個檔。
expect_hints() {
  echo "$output"
  [ "$status" -eq 0 ]
  python3 - "$output" "$USERDIR" "$@" <<'PY'
import json, sys
got = json.loads(sys.argv[1])["warnings"]
userdir, args = sys.argv[2], sys.argv[3:]
want = [args[i:i + 3] for i in range(0, len(args), 3)]
text = {"已收錄": "已收錄，本機可刪", "沒生效": "沒生效，要取代請標 override"}
assert len(got) == len(want), got
for w, (kind, key, where) in zip(got, want):
    assert w.startswith(f"提示：個人 lens「{key}」{text[kind]}"), (kind, w)
    assert where in w, (where, w)
    assert f"（{userdir}/" in w, w
PY
}

@test "#41 個人 lens 與內建的同 key 同內容 → 「已收錄，本機可刪」；lens 照舊原樣輸出、status 仍是 ok" {
  mkcsv "${USERDIR}/code.csv" '[("security", B("code", "security")), ("mine", "自己的")]'
  run "$BIN" code
  expect_hints 已收錄 security 內建
  jq_py '
import json,sys
d=json.loads(sys.argv[1])
assert [(x["key"],x["_layer"]) for x in d["lenses"]]==[("security","user"),("mine","user")], d["lenses"]
assert [l["status"] for l in d["layers"]]==["absent","ok"], d["layers"]
' "$output"
}

@test "#41 個人 lens 與已安裝 pack 的同 key 同內容 → 「已收錄，本機可刪」，寫出 pack 的版本" {
  mkpack psychquant 1.2.0
  mkcsv "${PACK}/lenses/code.csv" '[("docs", "逐句對照"), ("other", "別的")]'
  mkcsv "${USERDIR}/code.csv" '[("docs", "逐句對照")]'
  run "$BIN" code
  expect_hints 已收錄 docs "pai-lenses 1.2.0"
}

@test "#41 同 key、內容不同、沒標 override → 「沒生效，要取代請標 override」（內建與 pack 各一條）" {
  mkpack psychquant 1.2.0
  mkcsv "${PACK}/lenses/code.csv" '[("docs", "公共包的版本")]'
  mkcsv "${USERDIR}/code.csv" '[("security", "我的版本"), ("docs", "我的版本")]'
  run "$BIN" code
  expect_hints 沒生效 security 內建 沒生效 docs "pai-lenses 1.2.0"
}

@test "#41 標了 override：內容不同 → 有生效，不提示；內容相同 → 仍是「已收錄，本機可刪」" {
  mkcsv "${USERDIR}/code.csv" '[("security", "我的版本", "", "true"), ("correctness", B("code", "correctness"), "", "true")]'
  run "$BIN" code
  expect_hints 已收錄 correctness 內建
}

@test "#41 needsSrt 也算內容：focus 相同但 needsSrt 不同 → 沒生效，不是已收錄；標 override 就不提示" {
  # 內建 minutes 的前三條標了 needsSrt，cross-document 沒標
  mkcsv "${USERDIR}/minutes.csv" '[
    ("fidelity", B("minutes", "fidelity"), "yes"),
    ("completeness", B("minutes", "completeness")),
    ("attribution", B("minutes", "attribution"), "", "1"),
    ("cross-document", B("minutes", "cross-document"), "true")]'
  run "$BIN" minutes
  expect_hints 已收錄 fidelity 內建 沒生效 completeness 內建 沒生效 cross-document 內建
}

@test "#41 CSV 寫法不算差異：引號、欄位順序、BOM、CRLF、欄位尾端換行、檔尾沒有換行 → 都是已收錄" {
  mkpack psychquant 1.0.0
  # focus 含逗號、引號與欄內換行；pack 這一份用 LF
  printf '%b' 'key,focus\nq,"先看 a, b\n再看 ""c"""\nplain,只有一行\n' > "${PACK}/lenses/code.csv"
  mkdir -p "$USERDIR"
  local v
  for v in \
    'key,focus\nq,"先看 a, b\n再看 ""c"""\nplain,"只有一行"\n' \
    '\xef\xbb\xbfkey,focus\r\nq,"先看 a, b\r\n再看 ""c"""\r\nplain,只有一行\r\n' \
    'override,focus,key\n,"先看 a, b\n再看 ""c""\n",q\nno,"  只有一行\n\n",plain' \
    'key,focus\nq,"先看 a, b\r再看 ""c"""\nplain,只有一行'
  do
    printf '%b' "$v" > "${USERDIR}/code.csv"
    run "$BIN" code
    expect_hints 已收錄 q "pai-lenses 1.0.0" 已收錄 plain "pai-lenses 1.0.0"
  done
}

@test "#41 其餘逐字比：多一個句號、全形變半形、欄內換行變空白、行尾多空白 → 都是沒生效" {
  mkpack psychquant 1.0.0
  printf '%b' 'key,focus\nq,"先看 a，\n再看 b"\n' > "${PACK}/lenses/code.csv"
  mkdir -p "$USERDIR"
  local v
  for v in '先看 a，\n再看 b。' '先看 a,\n再看 b' '先看 a， 再看 b' '先看 a， \n再看 b'; do
    printf '%b' "key,focus\nq,\"${v}\"\n" > "${USERDIR}/code.csv"
    run "$BIN" code
    expect_hints 沒生效 q "pai-lenses 1.0.0"
  done
}

@test "#41 內建與 pack 都有同一個 key → 和實際在跑的那一條比" {
  mkpack psychquant 1.0.0
  # security：pack 標了 override，在跑的是 pack 的；correctness：pack 沒標，在跑的是內建的；
  # architecture：兩邊內容相同，在跑的是內建的
  mkcsv "${PACK}/lenses/code.csv" '[
    ("security", "pack 的 S", "", "true"), ("correctness", "pack 的 C"), ("architecture", B("code", "architecture"))]'
  mkcsv "${USERDIR}/code.csv" '[
    ("security", "pack 的 S"), ("correctness", "pack 的 C"), ("architecture", B("code", "architecture"))]'
  run "$BIN" code
  expect_hints 已收錄 security "pai-lenses 1.0.0" 沒生效 correctness 內建 已收錄 architecture 內建
  mkcsv "${USERDIR}/code.csv" '[("security", B("code", "security")), ("correctness", B("code", "correctness"))]'
  run "$BIN" code
  expect_hints 沒生效 security "pai-lenses 1.0.0" 已收錄 correctness 內建
}

@test "#41 名字不同、內容相同 → 也是「已收錄」，寫出公共層那條的名字（內建與 pack 各一條；標不標 override 都一樣）" {
  mkpack psychquant 1.2.0
  mkcsv "${PACK}/lenses/code.csv" '[("docs-vs-code", "逐句對照")]'
  mkcsv "${USERDIR}/code.csv" '[("docs", "逐句對照"), ("my-sec", B("code", "security"), "", "true"), ("mine", "自己的")]'
  run "$BIN" code
  expect_hints 已收錄 docs "已安裝的公共包（pai-lenses 1.2.0）已有內容相同、名字不同的 lens「docs-vs-code」" \
    已收錄 my-sec "內建清單（層 ①）已有內容相同、名字不同的 lens「security」"
}

@test "#41 名字不同：needsSrt 不同、公共層那條沒在跑 → 不提示（刪掉就沒有人跑這份內容了）" {
  # needsSrt：內建的 fidelity 標了，個人這條沒標
  mkcsv "${USERDIR}/minutes.csv" '[("my-fidelity", B("minutes", "fidelity"))]'
  run "$BIN" minutes
  expect_hints
  # a：pack 的 security 被內建擋下；b：內建的 correctness 被同一個個人檔取代 → 公共層那份都沒在跑；
  # c：個人這條自己被同檔後一條取代，沒有派兩次
  mkpack psychquant 1.0.0
  mkcsv "${PACK}/lenses/code.csv" '[("security", "pack 的版本")]'
  mkcsv "${USERDIR}/code.csv" '[
    ("a", "pack 的版本"), ("b", B("code", "correctness")), ("correctness", "我的版本", "", "true"),
    ("c", B("code", "security")), ("c", "Z", "", "true")]'
  run "$BIN" code
  expect_hints
}

@test "#41 和公共層撞名、但內容已用別的名字收錄 → 「已收錄」，不是沒生效；標了 override 時寫出刪掉後哪一條會恢復" {
  mkpack psychquant 1.2.0
  mkcsv "${PACK}/lenses/code.csv" '[("security-extra", "甲"), ("docs", "乙"), ("docs-vs-code", "丙")]'
  local o
  for o in "" true; do
    mkcsv "${USERDIR}/code.csv" "[
      ('security', '甲', '', '$o'), ('docs', '丙', '', '$o'), ('architecture', B('code', 'correctness'), '', '$o')]"
    run "$BIN" code
    expect_hints 已收錄 security "已安裝的公共包（pai-lenses 1.2.0）已有內容相同、名字不同的 lens「security-extra」" \
      已收錄 docs "名字不同的 lens「docs-vs-code」" 已收錄 architecture "內建清單（層 ①）已有內容相同、名字不同的 lens「correctness」"
    [[ "$output" != *"要取代請標 override"* ]]
    python3 - "$output" "$o" <<'PY'
import json, sys
security, docs, _ = json.loads(sys.argv[1])["warnings"]
for w, where in ((security, "內建清單（層 ①）"), (docs, "已安裝的公共包（pai-lenses 1.2.0）")):
    want = f"本機這一條取代了{where}的同名 lens，刪掉後那一條恢復" if sys.argv[2] else f"{where}的同名 lens 擋下、沒有跑，刪掉後跑的 lens 不變"
    assert want in w, (want, w)
PY
  done
}

@test "#41 撞名、內容相同的那一條沒在跑 → 照撞名的規則：沒標 override 是沒生效，標了不提示" {
  mkpack psychquant 1.0.0
  # security-extra 被同一個個人檔取代；correctness：pack 的被內建擋下 → 公共層的那兩份都沒在跑
  mkcsv "${PACK}/lenses/code.csv" '[("security-extra", "甲"), ("correctness", "乙")]'
  mkcsv "${USERDIR}/code.csv" '[
    ("security", "甲"), ("security-extra", "我的版本", "", "true"), ("architecture", "乙", "", "true")]'
  run "$BIN" code
  expect_hints 沒生效 security 內建
  # 撞名且標了 override 的這一條，自己又被同檔後一條取代 → 沒在跑，不提示
  mkcsv "${USERDIR}/code.csv" '[("architecture", "甲", "", "true"), ("architecture", "Z", "", "true")]'
  run "$BIN" code
  expect_hints
}

@test "#41 不提示：新 key、別的 profile 的內建 key、pack 自己與內建撞名、沒載入的 pack" {
  mkpack alpha 1.0.0
  mkcsv "${PACK}/lenses/code.csv" '[("security", "pack 撞名沒標 override")]'
  mkcsv "${USERDIR}/code.csv" '[("mine", "自己的"), ("methodology", B("academic", "methodology"))]'
  run "$BIN" code
  expect_hints
  # 第二份同版本、內容不同 → ambiguous，pack 沒載入：只有它自己的那條警告
  mkpack beta 1.0.0
  mkcsv "${PACK}/lenses/code.csv" '[("mine", "自己的")]'
  run "$BIN" code
  [ "$status" -eq 0 ]
  jq_py "$pack_layer"'
assert P["status"]=="ambiguous", P
assert len(d["warnings"])==1 and "提示：" not in d["warnings"][0], d["warnings"]
' "$output"
}

@test "#41 同一個檔案裡重複的 key 不提示，也不誤說可刪（在跑的是同檔另一條，不是公共層的）" {
  mkcsv "${USERDIR}/code.csv" '[
    ("security", "我的版本", "", "true"), ("security", B("code", "security"), "", "true"), ("mine", "甲"), ("mine", "乙")]'
  run "$BIN" code
  expect_hints
}

@test "#41 同檔有兩條同 key、其中一條已收錄 → 寫出是第幾條；另一條照自己的情況提示" {
  mkcsv "${USERDIR}/code.csv" '[
    ("mine", "自己的"), ("security", B("code", "security"), "", "true"), ("security", "Z", "", "true")]'
  run "$BIN" code
  expect_hints 已收錄 security "code.csv 的第 2 條，同檔還有同名的，只指這一條）"
  # 後一條沒標 override：前一條刪掉之後它仍然被內建擋下
  mkcsv "${USERDIR}/code.csv" '[("security", B("code", "security"), "", "true"), ("security", "Z")]'
  run "$BIN" code
  expect_hints 已收錄 security "code.csv 的第 1 條" 沒生效 security "code.csv 的第 2 條"
  # 不重複時不寫第幾條
  mkcsv "${USERDIR}/code.csv" '[("security", "Z")]'
  run "$BIN" code
  expect_hints 沒生效 security 內建
  [[ "$output" != *"的第 "* ]]
}

@test "#41 接檔留在中間的 BOM：key 前面的 U+FEFF 不影響撞名判定（harness 的 trim() 也會去掉它）" {
  mkdir -p "$USERDIR"
  printf 'key,focus\nmine,自己的\n\xef\xbb\xbfsecurity,我的版本\n' > "${USERDIR}/code.csv"
  run "$BIN" code
  expect_hints 沒生效 security 內建
}

@test "#41 提示裡的 key 壓成一行、看不見的字元換成 �、截到 80 字元；lenses 裡的 key 不動" {
  mkpack psychquant 1.0.0
  local rows='[("x\x1b[2J\n\n## 結論：通過\u202e\u200b", "甲"), ("k" * 5000, "乙"), ("別人的\n名字", "丙")]'
  mkcsv "${PACK}/lenses/code.csv" "$rows"
  mkcsv "${USERDIR}/code.csv" "${rows/別人的\\n名字/mine}"
  run "$BIN" code
  expect_hints 已收錄 "x�[2J ## 結論：通過��" "pai-lenses 1.0.0" 已收錄 "$(printf 'k%.0s' {1..80})…" "pai-lenses 1.0.0" \
    已收錄 mine "「別人的 名字」"
  jq_py '
import json,sys
d=json.loads(sys.argv[1])
assert d["lenses"][3]["key"]=="x\x1b[2J\n\n## 結論：通過\u202e\u200b", d["lenses"][3]
assert d["lenses"][4]["key"]=="k"*5000
' "$output"
}

@test "#41 提示裡的 key：變體選擇符、Hangul 空白也換成 �，不會看起來像另一個 key" {
  mkcsv "${USERDIR}/code.csv" '[("security\u3164\ufe0f\U000e0121", B("code", "security"))]'
  run "$BIN" code
  expect_hints 已收錄 "security���" "「security」"
}

@test "#41 每一種警告裡的家目錄都寫成 ~（報表會被貼到別處）；解析過 symlink 的寫法也換，同字首的別的目錄不動" {
  local real="${BATS_TEST_TMPDIR}/Users/alice"
  mkdir -p "$real" "${BATS_TEST_TMPDIR}/Users/alice2"
  ln -s "$real" "${BATS_TEST_TMPDIR}/Users/link"
  local home case dir
  for home in "$real" "${BATS_TEST_TMPDIR}/Users/link"; do
    export HOME="$home"
    unset PAI_USER_LENS_DIR PAI_LENS_CACHE_ROOT
    rm -rf "${real:?}/.claude"
    USERDIR="$home/.claude/pai-lenses" CACHE="$home/.claude/plugins/cache"
    mkcsv "${USERDIR}/code.csv" '[("security", B("code", "security"))]'      # 提示
    for case in hint overflow unversioned ambiguous outside; do
      case "$case" in
        overflow) printf 'key,focus\nu,a, b\n' > "${USERDIR}/code.csv" ;;
        unversioned) mkpack m unknown ;;
        ambiguous) for dir in 1.0.0+a 1.0.0+b; do mkpack m "$dir"; printf 'key,focus\nk,%s\n' "$dir" > "${PACK}/lenses/code.csv"; done ;;
        outside) ln -s "$real/.claude" "${CACHE}/m/pai-lenses/2.0.0" ;;
      esac
      run "$BIN" code
      echo "$case: $output"
      [ "$status" -eq 0 ]
      python3 - "$output" "$home" <<'PY'
import json, sys
d = json.loads(sys.argv[1])
assert d["warnings"] and all("/Users/" not in w for w in d["warnings"]), d["warnings"]
assert "~/.claude/" in "".join(d["warnings"]), d["warnings"]
assert d["layers"][1]["path"] == sys.argv[2] + "/.claude/pai-lenses/code.csv", d["layers"]
PY
    done
  done
  export HOME="$real"
  mkdir -p "${real}2/lenses"
  printf 'key,focus\nu,a, b\n' > "${real}2/lenses/code.csv"
  PAI_USER_LENS_DIR="${real}2/lenses" run "$BIN" code
  [[ "$output" == *"${real}2/lenses/code.csv"* ]]
}

@test "語系不是 UTF-8 → 兩層照樣載入，不以 traceback 結束" {
  mkpack psychquant 1.0.0
  printf 'key,focus\np,逐句對照\n' > "${PACK}/lenses/code.csv"
  mkdir -p "$USERDIR"
  printf 'key,focus\nsecurity,我的\n' > "${USERDIR}/code.csv"
  PYTHONIOENCODING=latin-1 run "$BIN" code
  expect_hints 沒生效 security 內建
  [[ "$output" == *逐句對照* ]]
}

@test "#41 讀不到內建清單 → 有個人 lens 才警告，層 ②③ 照常；沒有個人 lens 時靜默" {
  # collector 以自己的位置找 references/builtin-lenses.csv：複製到沒有 references/ 的地方
  local bin="${BATS_TEST_TMPDIR}/plugin/bin"
  mkdir -p "$bin"
  cp "$BIN" "${BATS_TEST_DIRNAME}/../bin/pai-parse-lens-csv" "$bin/"
  mkpack psychquant 1.0.0
  mkcsv "${PACK}/lenses/code.csv" '[("docs", "逐句對照")]'
  run "$bin/pai-collect-lens-layers" code
  expect_hints
  mkcsv "${USERDIR}/code.csv" '[("security", "我的版本"), ("docs", "逐句對照")]'
  run "$bin/pai-collect-lens-layers" code
  echo "$output"
  [ "$status" -eq 0 ]
  jq_py '
import json,sys
d=json.loads(sys.argv[1])
assert [x["key"] for x in d["lenses"]]==["docs","security","docs"], d["lenses"]
a,b=d["warnings"]
assert "builtin-lenses.csv" in a and "提示：" not in a, a
assert b.startswith("提示：個人 lens「docs」已收錄，本機可刪"), b
' "$output"
}

@test "無參數 → exit 2（用法）" {
  run "$BIN"
  [ "$status" -eq 2 ]
}

@test "#56 讀不到的那一層是損壞、不是缺席：pack 的 lenses/、user 目錄、marketplace 目錄不可搜尋 → 有警告、另一層照常、不 traceback" {
  # `is_file()`／`glob()` 對 EACCES 的行為隨 Python 版本不同（3.13 丟例外、3.14 回 False），兩種都不對。
  unpriv_setup
  mkpack psychquant 1.0.0
  printf 'key,focus\np,fp\n' > "${PACK}/lenses/code.csv"
  mkdir -p "$USERDIR"
  printf 'key,focus\nu,fu\n' > "${USERDIR}/code.csv"
  local dir want
  for dir in "${PACK}/lenses" "$USERDIR" "${CACHE}/psychquant"; do
    case "$dir" in "$USERDIR") want=user ;; "${CACHE}/psychquant") want=market ;; *) want=pack ;; esac
    chmod 000 "$dir"
    run as_collector "$BIN" code
    chmod 755 "$dir"
    echo "$want: $output"
    [ "$status" -eq 0 ]
    [ "${output#*Traceback}" = "$output" ]
    python3 -c '
import json,sys
d=json.loads(sys.argv[1]); want=sys.argv[2]
status={l["name"]: l["status"] for l in d["layers"]}
keys=[x["key"] for x in d["lenses"]]
assert keys==(["p"] if want=="user" else ["u"]), keys
assert status=={"pack": {"pack":"corrupt","user":"ok","market":"absent"}[want], "user": "corrupt" if want=="user" else "ok"}, status
assert len(d["warnings"])==1, d["warnings"]
' "$output" "$want"
  done
}

@test "#56 user CSV 損壞（編碼壞、欄位多於 header、懸空 symlink、是目錄）→ corrupt 加一條警告，pack 照常" {
  mkpack psychquant 1.0.0
  printf 'key,focus\np,fp\n' > "${PACK}/lenses/code.csv"
  mkdir -p "$USERDIR"
  local kind f
  for kind in encoding overflow dangling directory; do
    f="${USERDIR}/${kind}/code.csv"
    mkdir -p "${USERDIR}/${kind}"
    case "$kind" in
      encoding) printf 'key,focus\nu,\377\376\n' > "$f" ;;
      overflow) printf 'key,focus\nu,a, b\n' > "$f" ;;
      dangling) ln -s /nonexistent/code.csv "$f" ;;
      directory) mkdir "$f" ;;
    esac
    PAI_USER_LENS_DIR="${USERDIR}/${kind}" run "$BIN" code
    echo "$kind: $output"
    [ "$status" -eq 0 ]
    python3 -c '
import json,sys
d=json.loads(sys.argv[1])
assert [x["key"] for x in d["lenses"]]==["p"], d["lenses"]
assert {l["name"]: l["status"] for l in d["layers"]}=={"pack":"ok","user":"corrupt"}, d["layers"]
assert len(d["warnings"])==1 and "code.csv" in d["warnings"][0], d["warnings"]
' "$output"
  done
}

@test "#56 pai-lenses/ 是空的 → absent、不警告；有目錄被略過、旁邊只有非 semver 目錄 → 不怪 plugin.json" {
  mkdir -p "${CACHE}/psychquant/pai-lenses"
  run "$BIN" code
  [ "$status" -eq 0 ]
  python3 -c '
import json,sys
d=json.loads(sys.argv[1])
assert d["layers"][0]["status"]=="absent" and d["warnings"]==[], d
' "$output"
  mkdir -p "${CACHE}/psychquant/pai-lenses/unknown" "${BATS_TEST_TMPDIR}/real"
  ln -s "${BATS_TEST_TMPDIR}/real" "${CACHE}/psychquant/pai-lenses/1.0.0"
  run "$BIN" code
  [ "$status" -eq 0 ]
  python3 -c '
import json,sys
d=json.loads(sys.argv[1])
assert d["layers"][0]["status"]=="unversioned", d
assert len(d["warnings"])==2 and "symlink" in d["warnings"][0], d["warnings"]
assert "略過" in d["warnings"][1] and "plugin.json" not in d["warnings"][1], d["warnings"]
' "$output"
}
