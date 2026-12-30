// Fixture for lint-contract-enumerations.sh check F (#71): must be REFUSED. Never compiled.
// The key is a variable, so the field that is read cannot be enumerated from the text.
func readMeta(_ dir: String) -> [String: Any]? { nil }

func worker(dir: String, key: String) {
    guard let meta = readMeta(dir) else { return }
    print(meta["known"] ?? "", meta[key] ?? "")
}
