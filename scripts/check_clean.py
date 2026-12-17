import re
from pathlib import Path
files = sorted(Path("data/clean").glob("*.txt"))
txt = {p.name: p.read_text(encoding="utf-8") for p in files}
def count(label, pat):
    n = sum(len(re.findall(pat, t)) for t in txt.values())
    print(f"{label:28s}{n}")
print("files:", len(txt))
count("bold/italic ''", r"''")
count("templates {{", r"\{\{")
count("== headings ==", r"(?m)^={2,6}.+={2,6}\s*$")
count("&nbsp; / entities", r"&[a-z]+;")
count("thumb| lines", r"(?m)^thumb\|")
count("Category: lines", r"(?m)^\s*Category:")
count("backslashes (LaTeX kept)", r"\\")
for k, t in sorted(txt.items()):
    print(f"  {k:36s}{len(t):8,d} chars  {t.count(chr(92)):5d} backslashes")
