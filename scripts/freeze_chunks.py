import hashlib, json
from pathlib import Path

chunks = json.load(open("data/processed/chunks.json", encoding="utf-8"))
manifest = {
    c["id"]: hashlib.sha256(c["text"].encode("utf-8")).hexdigest()[:16]
    for c in chunks
}
out = Path("data/chunk_manifest.json")
out.write_text(json.dumps(manifest, indent=0, sort_keys=True), encoding="utf-8", newline="\n")
print("froze", len(manifest), "chunks ->", out)
