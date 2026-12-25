// Fixture for lint-contract-enumerations.sh check F (#71): must be REFUSED. Never compiled.
// The whole dictionary is walked, so every key in meta.json is read — no finite list to compare.
func readMeta(_ dir: String) -> [String: Any]? { nil }

func worker(dir: String) {
    guard let meta = readMeta(dir) else { return }
    print(meta["known"] ?? "")
    for (k, v) in meta { print(k, v) }
}
