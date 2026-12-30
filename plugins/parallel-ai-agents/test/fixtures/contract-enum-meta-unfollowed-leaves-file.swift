// Fixture for lint-contract-enumerations.sh check F (#71): must be REFUSED. Never compiled.
// The dictionary is handed to something that is not a function of this file, so whatever is read
// from it there is out of the extractor's sight.
func readMeta(_ dir: String) -> [String: Any]? { nil }

func worker(dir: String) {
    let meta = readMeta(dir)
    print(meta?["known"] ?? "")
    Reporter.shared.describe(meta)
}
