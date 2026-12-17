"""Usage: python scripts/find_chunks.py term1 term2 ...   (ranks chunks by total term hits)"""
import json
import sys
from pathlib import Path

chunks = json.load(open(Path(__file__).resolve().parents[1] / "data" / "processed" / "chunks.json", encoding="utf-8"))
terms = [t.lower() for t in sys.argv[1:]]
if not terms:
    raise SystemExit(__doc__)
for t in terms:
    n = sum(t in c["text"].lower() for c in chunks)
    print(f"chunks mentioning {t!r}: {n}")
scored = []
for c in chunks:
    low = c["text"].lower()
    s = sum(low.count(t) for t in terms)
    if s:
        scored.append((s, c))
scored.sort(key=lambda x: -x[0])
print()
for s, c in scored[:8]:
    snippet = " ".join(c["text"].split())[:170]
    print(f"[{s:3d} hits] {c['id']}\n      {snippet}\n")
if not scored:
    print("No chunk mentions any term -> a refuse label may be valid.")
