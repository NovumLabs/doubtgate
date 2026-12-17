from pathlib import Path

p = Path("scripts/parse_articles.py")
src = p.read_bytes().decode("utf-8")
old = "    return _PH_RE.sub(_restore, cleaned)\n"
assert src.count(old) == 1, "anchor not found exactly once"
new = '''    restored = _PH_RE.sub(_restore, cleaned)
    restored = re.sub(r"(?m)^[ \\t]*Category:[^\\n]*\\n?", "", restored)
    lines = restored.rstrip().split("\\n")
    tail = {"notes", "references", "further reading", "external links",
            "see also", "bibliography", "sources"}
    while lines and (not lines[-1].strip() or lines[-1].strip().lower() in tail):
        lines.pop()
    return "\\n".join(lines) + "\\n"
'''
p.write_bytes(src.replace(old, new).encode("utf-8"))
print("patched")
