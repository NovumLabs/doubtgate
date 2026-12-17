import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHUNKS = ROOT / "data" / "processed" / "chunks.json"
MANIFEST = ROOT / "data" / "chunk_manifest.json"


def test_chunks_match_frozen_manifest():
    if not CHUNKS.exists() or not MANIFEST.exists():
        import pytest
        pytest.skip("corpus not built locally")
    frozen = json.loads(MANIFEST.read_text(encoding="utf-8"))
    chunks = json.loads(CHUNKS.read_text(encoding="utf-8"))
    current = {c["id"]: hashlib.sha256(c["text"].encode("utf-8")).hexdigest()[:16] for c in chunks}
    assert current == frozen, "chunk text or IDs changed since freeze; benchmark labels may be stale"
