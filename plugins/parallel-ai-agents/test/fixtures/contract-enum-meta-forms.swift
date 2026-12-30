// Fixture for test/lint-contract-enumerations.sh check F (#71). Never compiled, never run.
//
// Every way bin/codex-call reads a field out of the dictionary `readMeta` returns appears here once,
// each with a field name that says which way it is. Everything that only LOOKS like a meta read
// uses a name starting with `not_`. The selftest requires the extracted list to be exactly the
// first group: a missing name means the extractor lost a read, a `not_` name means it invented one.

func readMeta(_ dir: String) -> [String: Any]? {
    guard let d = FileManager.default.contents(atPath: dir + "/meta.json"),
          let j = try? JSONSerialization.jsonObject(with: d) as? [String: Any] else { return nil }
    return j
}

// --- reads -----------------------------------------------------------------------------------

func positional(_ meta: [String: Any]?, id: String) {
    if let m = meta, m["alias_unwrap"] as? Bool != true { return }
    if meta?["param_positional"] != nil { labelled(id, meta: meta) }   // … and hands it on by label
}

func labelled(_ id: String, meta: [String: Any]?) -> String {
    if let out = meta?["optional_chain"] as? String, !out.isEmpty { return out }
    let copy = meta
    let url = "https://example.invalid/a//b"; let n = meta?["param_labelled"] as? Int ?? 0
    return "\(copy?["alias_copy"] as? String ?? "none") (\(n)) \(meta?["interpolated"] ?? "")"
}

func worker(dir: String, base: String, stem: String, suffix: String) {
    if let n = readMeta(dir)?["call_direct"] as? Int, n > 0 { sleep(UInt32(n)) }
    guard readMeta(suffix == ".out.md" ? base + "/" + stem : dir)?["call_nilcheck"] != nil else { return }
    let meta = readMeta(dir)
    let ok = meta.map { $0["closure_shorthand"] as? Int != nil } ?? false
    let also = meta.map { d in d["closure_named"] as? Int != nil } ?? false
    if meta == nil || !ok || !also { positional(meta, id: stem) }
}

let topMeta = readMeta(".")
if let t = topMeta?["top_level"] as? Int { print(t) }

// --- not reads -------------------------------------------------------------------------------

// A comment that quotes code: meta["not_comment"], m["not_comment"], $0["not_comment"].
/* A block comment: readMeta(dir)?["not_block_comment"] */
/// A doc comment: `meta?["not_doc_comment"]`.

func detach(dir: String, sleepFor: Int?) throws {
    // The dictionary --detach WRITES to meta.json is also called `meta`; it never came from readMeta.
    var meta: [String: Any] = ["not_written": 1, "not_written_either": true]
    if let s = sleepFor { meta["not_assigned"] = s }
    if meta["not_fresh_dict"] != nil { print("still not a read of meta.json") }
    print("the text meta[not_text] and meta[\"not_escaped\"] inside a string literal")
    try JSONSerialization.data(withJSONObject: meta).write(to: URL(fileURLWithPath: dir + "/meta.json"))
}

func otherDictionaries(_ json: [String: Any], rows: [[String: Any]], a: Args) {
    // Same short names as the meta readers above, bound to something else in THIS function.
    if let m = json["not_json"] as? [String: Any], let x = m["not_other_m"] as? String { print(x) }
    let meta = json
    print(meta["not_shadowing_name"] ?? "", rows.map { $0["not_other_closure"] ?? "" }, a.meta["not_member"] ?? "")
}
