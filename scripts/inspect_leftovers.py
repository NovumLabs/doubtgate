import re
from pathlib import Path
for p in sorted(Path("data/clean").glob("*.txt")):
    t = p.read_text(encoding="utf-8")
    hits = [(m.start(), m.group(0)) for m in re.finditer(r"''|\{\{|(?m:^[^\n]*Category:[^\n]*$)", t)]
    if not hits:
        continue
    print(f"\n=== {p.name}: {len(hits)} hits")
    for pos, frag in hits[:3]:
        print("  ", repr(t[max(0, pos-60):pos+110]))
