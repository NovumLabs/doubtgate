import re
from pathlib import Path
clean = Path("data/clean"); raw = Path("data/raw")
txt = {p.name: p.read_text(encoding="utf-8") for p in clean.glob("*.txt")}
print("mojibake (Ã chars):", sum(t.count("\u00c3") for t in txt.values()))
print("has proper x sign :", sum(t.count("\u00d7") for t in txt.values()))
print("thumb| remnants   :", sum(len(re.findall(r"(?m)^thumb\|", t)) for t in txt.values()))
print("File:/Image: lines:", sum(len(re.findall(r"(?m)^(File|Image):", t)) for t in txt.values()))
print("math tags in raw  :", sum(p.read_text(encoding="utf-8").count("<math") for p in raw.glob("*.txt")))
orph = [len(re.findall(r"(?:is|are|by|as|where|given by|equals?) ?[.,:]", t)) for t in txt.values()]
print("orphan-formula sentences (rough):", sum(orph))
