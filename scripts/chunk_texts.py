
import csv
import json
from pathlib import Path


# Project directories
ROOT = Path(__file__).resolve().parents[1]
CLEAN_DIR = ROOT / "data" / "clean"
OUTPUT_DIR = ROOT / "data" / "processed"
MANIFEST = ROOT / "data" / "corpus_manifest.csv"

# Chunking configuration
CHUNK_SIZE = 1000
OVERLAP = 200


def validate_config(chunk_size, overlap):
    """Validate chunk size and overlap settings."""

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "overlap must be >= 0 and smaller than chunk_size."
        )


def find_boundary(text, start, chunk_size):
    """
    Find a natural chunk boundary.

    Preference:
    1. Paragraph boundary
    2. Sentence boundary
    3. Line boundary
    4. Word boundary
    """

    minimum = start + int(chunk_size * 0.70)
    maximum = min(start + chunk_size + 150, len(text))

    paragraph = text.rfind("\n\n", minimum, maximum)

    if paragraph != -1:
        return paragraph + 2

    sentence = text.rfind(". ", minimum, maximum)

    if sentence != -1:
        return sentence + 1

    newline = text.rfind("\n", minimum, maximum)

    if newline != -1:
        return newline + 1

    whitespace = text.rfind(" ", minimum, maximum)

    if whitespace != -1:
        return whitespace + 1

    return maximum


def chunk_text(text, chunk_size=CHUNK_SIZE, overlap=OVERLAP):
    """Split text into overlapping chunks using natural boundaries."""

    validate_config(chunk_size, overlap)

    text = text.strip()

    if not text:
        return []

    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:

        target_end = start + chunk_size

        if target_end >= text_length:
            end = text_length
        else:
            end = find_boundary(text, start, chunk_size)

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= text_length:
            break

        next_start = end - overlap

        # Guarantee forward progress.
        if next_start <= start:
            next_start = end

        start = next_start

    return chunks


def main():

    validate_config(CHUNK_SIZE, OVERLAP)

    if not MANIFEST.exists():
        raise FileNotFoundError(
            f"Manifest not found: {MANIFEST}"
        )

    if not CLEAN_DIR.exists():
        raise FileNotFoundError(
            f"Clean directory not found: {CLEAN_DIR}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Load canonical article names and source metadata.
    with MANIFEST.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as f:
        rows = list(csv.DictReader(f))

    required = {
        "title",
        "filename",
        "revision_id",
        "url",
    }

    if not rows or not required.issubset(rows[0]):
        raise ValueError(
            "Manifest must contain title, filename, "
            "revision_id and url columns."
        )

    all_chunks = []
    failures = []

    print("Starting text chunking process...\n")

    # Deterministic processing order.
    for row in sorted(rows, key=lambda r: r["filename"]):

        title = row["title"]
        filename = row["filename"]

        input_path = CLEAN_DIR / filename

        if not input_path.is_file():
            failures.append(
                f"{title}: cleaned file not found"
            )
            continue

        content = input_path.read_text(
            encoding="utf-8"
        )

        chunks = chunk_text(
            content,
            chunk_size=CHUNK_SIZE,
            overlap=OVERLAP,
        )

        if not chunks:
            failures.append(
                f"{title}: no chunks generated"
            )
            continue

        print(
            f"[OK] {title}: Created {len(chunks)} chunks"
        )

        for index, chunk in enumerate(chunks):

            chunk_record = {
                "id": f"{filename}_chunk_{index:03d}",
                "topic": title,
                "source_file": filename,
                "source_revision_id": row["revision_id"],
                "source_url": row["url"],
                "chunk_index": index,
                "text": chunk,
                "char_length": len(chunk),
            }

            all_chunks.append(chunk_record)

    if failures:
        print("\nErrors encountered:")

        for failure in failures:
            print(f"[ERROR] {failure}")

        raise SystemExit(1)

    # Save all chunks.
    output_file = OUTPUT_DIR / "chunks.json"

    output_file.write_text(
        json.dumps(
            all_chunks,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("\nStage 3 Chunking Complete!")
    print(f"Articles processed: {len(rows)}")
    print(f"Total chunks generated: {len(all_chunks)}")
    print(f"Output file: {output_file}")


if __name__ == "__main__":
    main()
