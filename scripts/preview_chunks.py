import sys
from pathlib import Path
sys.path.insert(0, "scripts")
import chunk_texts as ct

OLD_TOTAL = 417
rows, total = [], 0
bad_brace, heavy, lens = [], [], []
for p in sorted(Path("data/clean").glob("*.txt")):
    text = p.read_text(encoding="utf-8")
    chunks = ct.chunk_text(text)
    texts = [c["text"] if isinstance(c, dict) else c for c in chunks]
    total += len(texts)
    rows.append((p.name, len(texts)))
    for i, t in enumerate(texts):
        lens.append(len(t))
        if t.count("{") != t.count("}"):
            bad_brace.append((p.name, i, t.count("{") - t.count("}")))
        sym = sum(t.count(ch) for ch in "\\{}^_")
        if sym / max(len(t), 1) > 0.10:
            heavy.append((p.name, i, round(sym / len(t), 2)))

for n, k in rows:
    print(f"  {n:36s}{k:4d}")
print("TOTAL chunks:", total, "(old:", OLD_TOTAL, ")")
print("chunk length min/max:", min(lens), max(lens))
print("chunks with unbalanced braces:", len(bad_brace), "of", total)
print("chunks that are >10% LaTeX symbols:", len(heavy), "of", total)
print("sample unbalanced:", bad_brace[:5])
print("sample heavy:", heavy[:5])
