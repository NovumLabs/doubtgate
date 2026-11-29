"""Rebuild the whole corpus with one command: fetch -> parse -> chunk.

    python scripts/build_corpus.py             # latest Wikipedia revisions
    python scripts/build_corpus.py --pinned    # exact revisions in data/corpus_manifest.csv
    python scripts/build_corpus.py --skip-fetch  # reuse data/raw, just parse + chunk

The parse and chunk steps run the existing scripts unchanged.
Note: chunk counts depend on the Wikipedia revision, so they can differ from
older releases unless you rebuild with --pinned.
"""
import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHUNKS = ROOT / "data" / "processed" / "chunks.json"


def run(script, extra=()):
    cmd = [sys.executable, str(ROOT / "scripts" / script), *extra]
    print(f"\n=== {' '.join(['python', 'scripts/' + script, *extra])} ===")
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode != 0:
        print(f"[!] {script} failed (exit code {result.returncode}). Stopping.")
        sys.exit(result.returncode)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pinned", action="store_true", help="fetch the revisions recorded in the manifest")
    ap.add_argument("--skip-fetch", action="store_true", help="do not download; reuse data/raw")
    args = ap.parse_args()

    if not args.skip_fetch:
        run("fetch_articles.py", ["--pinned"] if args.pinned else [])
    run("parse_articles.py")
    run("chunk_texts.py")

    chunks = json.loads(CHUNKS.read_text(encoding="utf-8"))
    print(f"\n[+] Corpus ready: {len(chunks)} chunks")
    for topic, n in sorted(Counter(c["topic"] for c in chunks).items(), key=lambda kv: -kv[1]):
        print(f"    {topic}: {n}")


if __name__ == "__main__":
    main()