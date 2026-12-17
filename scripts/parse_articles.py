
import csv
import re
from pathlib import Path

import mwparserfromhell


# Project directories
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
CLEAN_DIR = ROOT / "data" / "clean"
MANIFEST = ROOT / "data" / "corpus_manifest.csv"


# Sections that are not part of the main explanatory article.
NON_CONTENT_SECTIONS = {
    "references",
    "notes",
    "further reading",
    "external links",
    "see also",
    "bibliography",
}


def remove_non_content_sections(text):
    """Remove designated Wikipedia sections while retaining other sections."""
    lines = text.splitlines()
    kept = []
    skip_level = None

    for line in lines:
        heading = re.match(
            r"^(={2,6})\s*(.*?)\s*\1\s*$",
            line.strip()
        )

        if heading:
            level = len(heading.group(1))
            title = heading.group(2).strip().lower()

            # Stop skipping when a heading of equal or higher level appears.
            if skip_level is not None and level <= skip_level:
                skip_level = None

            if title in NON_CONTENT_SECTIONS:
                skip_level = level
                continue

        if skip_level is None:
            kept.append(line)

    return "\n".join(kept)

import re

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

    restored = _PH_RE.sub(_restore, cleaned)
    restored = re.sub(r"(?m)^[ \t]*Category:[^\n]*\n?", "", restored)
    lines = restored.rstrip().split("\n")
    tail = {"notes", "references", "further reading", "external links",
            "see also", "bibliography", "sources"}
    while lines and (not lines[-1].strip() or lines[-1].strip().lower() in tail):
        lines.pop()
    return "\n".join(lines) + "\n"


def _clean_wikitext_core(text):
    """Convert Wikipedia wikitext into readable text while preserving equations."""

    code = mwparserfromhell.parse(text)

    # Remove comments.
    for comment in list(code.filter_comments()):
        code.remove(comment)

    # Preserve mathematical tags before converting the remaining wikitext.
    for tag in list(code.filter_tags()):
        tag_name = str(tag.tag).strip().lower()

        if tag_name == "math":
            math_content = str(tag.contents).strip()
            if math_content:
                code.replace(tag, f"\n{math_content}\n")
            else:
                code.remove(tag)

        elif tag_name in {
            "ref", "references", "gallery", "timeline",
            "score", "syntaxhighlight", "source"
        }:
            code.remove(tag)

    # Templates whose contents should be retained.
    inline_templates = {
        "math", "tmath", "mvar", "var", "nowrap",
        "small", "sub", "sup", "overline", "frac", "sfrac"
    }

    preserve_templates = {
        "math proof", "math proof2", "math proof3",
        "notetag", "note tag"
    }

    # Process templates recursively, from innermost to outermost.
    templates = list(code.filter_templates(recursive=True))

    for template in reversed(templates):
        name = str(template.name).strip().lower()

        if name in inline_templates:
            values = [
                str(param.value).strip()
                for param in template.params
                if not param.showkey and str(param.value).strip()
            ]
            code.replace(template, " ".join(values))

        elif name in preserve_templates:
            values = []

            for param in template.params:
                value = str(param.value).strip()
                if value:
                    values.append(value)

            code.replace(template, "\n".join(values))

        elif name in {"equation box", "equationbox"}:
            values = []

            for param in template.params:
                key = str(param.name).strip().lower()
                if key in {"title", "equation"}:
                    value = str(param.value).strip()
                    if value:
                        values.append(value)

            code.replace(template, "\n".join(values))

        else:
            code.remove(template)

    # Convert remaining wikitext markup to text.
    text = code.strip_code(
        normalize=True,
        collapse=False,
    )

    # Remove residual image and category namespace markup.
    text = re.sub(
        r"\[\[(?:Category|File|Image):.*?\]\]",
        "",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )

    # Remove residual URLs.
    text = re.sub(r"https?://\S+", "", text)

    # Remove common residual image parameters.
    text = re.sub(
        r"(?im)^\s*(?:thumb|thumbnail|frame|frameless)"
        r"(?:\|[^|\n]*)+\|?",
        "",
        text,
    )

    text = re.sub(
        r"(?im)^\s*\d+(?:x\d+)?px(?:\|[^|\n]*)+\|?",
        "",
        text,
    )

    # Normalize whitespace.
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n[ \t]+", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Remove non-content sections.
    text = remove_non_content_sections(text)

    return text.strip()


def main():

    if not MANIFEST.exists():
        raise FileNotFoundError(
            f"Manifest not found: {MANIFEST}"
        )

    if not RAW_DIR.exists():
        raise FileNotFoundError(
            f"Raw directory not found: {RAW_DIR}"
        )

    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    # Read article metadata from the manifest.
    with MANIFEST.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as f:
        rows = list(csv.DictReader(f))

    required = {"title", "filename"}

    if not rows or not required.issubset(rows[0]):
        raise ValueError(
            "Manifest must contain title and filename columns."
        )

    processed = 0
    failures = []

    print("Starting data parsing and cleaning...\n")

    # Process articles in a deterministic order.
    for row in sorted(rows, key=lambda r: r["filename"]):

        filename = row["filename"]
        title = row["title"]

        input_path = RAW_DIR / filename
        output_path = CLEAN_DIR / filename

        if not input_path.is_file():
            failures.append(
                f"{title}: missing raw file {filename}"
            )
            continue

        raw_content = input_path.read_text(
            encoding="utf-8"
        )

        cleaned_content = clean_wikitext(raw_content)

        if not cleaned_content:
            failures.append(
                f"{title}: cleaned text is empty"
            )
            continue

        output_path.write_text(
            cleaned_content,
            encoding="utf-8"
        )

        processed += 1

        print(
            f"[OK] {title}: "
            f"{len(cleaned_content):,} characters"
        )

    print(
        f"\nStage 2 Parsing Complete: "
        f"{processed}/{len(rows)} articles processed."
    )

    if failures:
        print("\nErrors encountered:")

        for failure in failures:
            print(f"[ERROR] {failure}")

        raise SystemExit(1)


if __name__ == "__main__":
    main()
