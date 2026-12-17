from pathlib import Path

p = Path("scripts/parse_articles.py")
src = p.read_bytes().decode("utf-8")
if "_clean_wikitext_core" in src:
    print("already patched")
    raise SystemExit
marker = "def clean_wikitext(text):"
assert src.count(marker) == 1, "marker not found exactly once"

wrapper = r'''import re

_MATH_RE = re.compile(r"<math([^>]*)>(.*?)</math\s*>", re.S | re.I)
_PH_RE = re.compile(r"MATHPH(\d+)X")


def clean_wikitext(text):
    """Protect <math> blocks from the wikitext parser, clean, then restore them."""
    stash = []

    def _protect(m):
        attrs, body = m.group(1), m.group(2).strip()
        if not body:
            return ""
        stash.append((body, "block" in attrs.lower()))
        return f"MATHPH{len(stash) - 1}X"

    protected = _MATH_RE.sub(_protect, text)
    cleaned = _clean_wikitext_core(protected)

    def _restore(m):
        body, block = stash[int(m.group(1))]
        return f"\n{body}\n" if block else f" {body} "

    return _PH_RE.sub(_restore, cleaned)
'''
src = src.replace(marker, wrapper + "\n\ndef _clean_wikitext_core(text):")
p.write_bytes(src.encode("utf-8"))
print("patched")
