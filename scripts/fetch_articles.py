"""Fetch the Wikipedia articles listed in data/sources.csv and record provenance.

Wikipedia text is CC BY-SA 4.0 and is NOT redistributed in this repository.
Instead, data/corpus_manifest.csv records exactly which revision of each page
was used, so the corpus can be rebuilt.

Modes
    (default)           fetch the latest revision of every page
    --pinned            fetch the exact revisions listed in the manifest
    --as-of 2026-10-18  fetch the revision that was current at that date/time
                        (use this once to recover what an old download used)
    --dry-run           fetch and compare only; write nothing

Existing raw files are compared to what was fetched (ignoring CRLF/LF), so you
can see whether a rebuild reproduces your current local corpus.
"""
import argparse
import csv
import hashlib
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import requests

ROOT = Path(__file__).resolve().parents[1]
API = "https://en.wikipedia.org/w/api.php"
# Wikimedia asks for a descriptive User-Agent with a way to contact you.
USER_AGENT = "DoubtGate/0.1 (https://github.com/NovumLabs/doubtgate; contact@novumlabs.com)"
LICENSE = "CC BY-SA 4.0"
MANIFEST_FIELDS = [
    "title", "filename", "pageid", "revision_id", "revision_timestamp",
    "retrieved_at", "url", "sha256", "license",
]


def safe_filename(title):
    """Same rule as the original script, so existing filenames still match."""
    return "".join(
        c if c.isalnum() or c in (" ", "_", "-") else "_" for c in title
    ).strip().replace(" ", "_")


def normalise_as_of(value):
    if value is None:
        return None
    return value + "T23:59:59Z" if len(value) == 10 else value


def fetch_revision(session, title, revid=None, as_of=None):
    """Return {"pageid", "title", "revid", "timestamp", "content"} or None."""
    params = {
        "action": "query", "prop": "revisions", "rvprop": "content|ids|timestamp",
        "rvslots": "main", "format": "json", "formatversion": "2", "redirects": "1",
    }
    if revid:
        params["revids"] = str(revid)
    else:
        params["titles"] = title
        if as_of:
            params.update({"rvstart": as_of, "rvdir": "older", "rvlimit": "1"})
    try:
        resp = session.get(API, params=params, timeout=30)
        resp.raise_for_status()
        pages = resp.json().get("query", {}).get("pages", [])
    except Exception as err:  # network / JSON errors
        print(f"[!] Error fetching {title}: {err}")
        return None
    for page in pages:
        if page.get("missing") or not page.get("revisions"):
            print(f"[-] Page or revision not found: {title}")
            return None
        rev = page["revisions"][0]
        return {
            "pageid": page.get("pageid"),
            "title": page.get("title", title),
            "revid": rev["revid"],
            "timestamp": rev.get("timestamp", ""),
            "content": rev["slots"]["main"]["content"],
        }
    return None


def read_manifest(path):
    if not path.exists():
        return {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        return {row["title"]: row for row in csv.DictReader(f)}


def compare_with_local(path, content):
    if not path.exists():
        return "new file"
    old = path.read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n")
    return "SAME as local file" if old == content.replace("\r\n", "\n") else "DIFFERS from local file"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--pinned", action="store_true", help="use revision IDs from the manifest")
    mode.add_argument("--as-of", metavar="DATE", help="revision current at DATE (YYYY-MM-DD or ISO time, UTC)")
    ap.add_argument("--dry-run", action="store_true", help="do not write any files")
    ap.add_argument("--sources", default=str(ROOT / "data" / "sources.csv"))
    ap.add_argument("--raw-dir", default=str(ROOT / "data" / "raw"))
    ap.add_argument("--manifest", default=str(ROOT / "data" / "corpus_manifest.csv"))
    args = ap.parse_args(argv)

    sources, raw_dir, manifest_path = Path(args.sources), Path(args.raw_dir), Path(args.manifest)
    if not sources.exists():
        print(f"[!] {sources} not found.")
        return 2
    pinned = read_manifest(manifest_path) if args.pinned else {}
    if args.pinned and not pinned:
        print(f"[!] --pinned needs a manifest at {manifest_path}. Run once without --pinned first.")
        return 2
    as_of = normalise_as_of(args.as_of)

    with open(sources, newline="", encoding="utf-8-sig") as f:
        titles = [r["title"].replace("\ufeff", "").strip() for r in csv.DictReader(f)]

    if not args.dry_run:
        raw_dir.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    retrieved_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    rows, failures = [], 0
    for title in titles:
        revid = None
        if args.pinned:
            if title not in pinned:
                print(f"[-] {title}: not in manifest")
                failures += 1
                continue
            revid = pinned[title]["revision_id"]
        print(f"[*] Fetching {title}" + (f" (revision {revid})" if revid else "") + " ...")
        art = fetch_revision(session, title, revid=revid, as_of=as_of)
        if art is None:
            failures += 1
            continue
        filename = safe_filename(title) + ".txt"
        out_path = raw_dir / filename
        status = compare_with_local(out_path, art["content"])
        url = f"https://en.wikipedia.org/w/index.php?title={quote(art['title'].replace(' ', '_'))}&oldid={art['revid']}"
        print(f"    revision {art['revid']} ({art['timestamp']}), {len(art['content']):,} chars, {status}")
        if not args.dry_run:
            with open(out_path, "w", encoding="utf-8", newline="\n") as out:
                out.write(art["content"])
        rows.append({
            "title": title, "filename": filename, "pageid": art["pageid"],
            "revision_id": art["revid"], "revision_timestamp": art["timestamp"],
            "retrieved_at": retrieved_at, "url": url,
            "sha256": hashlib.sha256(art["content"].encode("utf-8")).hexdigest(),
            "license": LICENSE,
        })
        time.sleep(0.5)  # be polite to the API

    if rows and failures and not args.dry_run and not args.pinned:
        print("\n[!] Some pages failed, so the manifest was NOT updated. Fix the failures and re-run.")
    elif rows and not args.dry_run and not args.pinned:
        with open(manifest_path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS)
            w.writeheader()
            w.writerows(rows)
        print(f"\n[+] Wrote manifest: {manifest_path}")

    print(f"\n[+] Done: {len(rows)} fetched, {failures} failed.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())