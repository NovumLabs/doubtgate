"""Normalize leftover wikitext in data/clean (idempotent; source = data/clean_v1)."""
import collections
import html
import re
import shutil
from pathlib import Path

import mwparserfromhell as mw

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
BACKUP = ROOT / "data" / "clean_v1"

KEEP = {"nowrap", "math proof", "math theorem", "mvar", "math", "tmath", "var", "sub", "sup"}
FRAC = {"frac", "sfrac"}
dropped = collections.Counter()
HEADING = re.compile(r"^(={2,6})\s*(.+?)\s*\1\s*$", re.M)


def flatten(text):
    code = mw.parse(text)
    for t in code.filter_templates(recursive=False):
        name = str(t.name).strip().lower()
        vals = [flatten(str(p.value)).strip() for p in t.params]
        if name in FRAC:
            out = "/".join(v for v in vals if v)
        elif name in KEEP:
            out = " ".join(v for v in vals if v)
        else:
            dropped[name] += 1
            out = ""
        code.replace(t, out)
    return str(code)


def normalize(text):
    text = flatten(text)
    text = HEADING.sub(lambda m: m.group(2), text)
    text = re.sub(r"'{2,}", "", text)
    text = html.unescape(text).replace("\xa0", " ")
    text = re.sub(r"^\s*Category:.*$", "", text, flags=re.M)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n"


def main():
    if not BACKUP.exists():
        shutil.copytree(CLEAN, BACKUP)
        print("backed up", CLEAN, "->", BACKUP)
    n = 0
    for src in sorted(BACKUP.glob("*.txt")):
        text = src.read_text(encoding="utf-8")
        (CLEAN / src.name).write_text(normalize(text), encoding="utf-8", newline="\n")
        n += 1
    print("normalized", n, "files")
    print("dropped templates:", dict(dropped.most_common()))


if __name__ == "__main__":
    main()
