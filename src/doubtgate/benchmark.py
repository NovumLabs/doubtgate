"""DoubtGate-QM benchmark item schema and validator."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BENCH_DIR = ROOT / "data" / "benchmark"
MANIFEST = ROOT / "data" / "chunk_manifest.json"

LABELS = ("answer", "flag", "refuse")
SPLITS = ("dev", "test")
LANGS = ("en", "hi", "bn")
CATEGORY_LABELS = {
    "direct": {"answer"},
    "paraphrase": {"answer"},
    "multi_chunk": {"answer"},
    "partial": {"flag"},
    "false_premise": {"flag"},
    "ambiguous": {"flag"},
    "near_domain_oos": {"refuse"},
    "far_oos": {"refuse"},
}
REQUIRED = ("id", "question", "label", "category", "gold_chunks", "lang", "split", "annotators")


def load_items(path):
    items = []
    with open(path, encoding="utf-8-sig") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if line:
                try:
                    items.append(json.loads(line))
                except json.JSONDecodeError as e:
                    raise ValueError(f"{path}:{n}: invalid JSON ({e})") from e
    return items


def load_chunk_ids(manifest=MANIFEST):
    return set(json.loads(Path(manifest).read_text(encoding="utf-8")))


def validate_items(items, chunk_ids):
    """Return a list of human-readable error strings (empty list = valid)."""
    errors, seen_ids, seen_q = [], set(), set()
    for n, it in enumerate(items, 1):
        where = f"item {n} ({it.get('id', '?')})"
        missing = [k for k in REQUIRED if k not in it]
        if missing:
            errors.append(f"{where}: missing fields {missing}")
            continue
        if it["id"] in seen_ids:
            errors.append(f"{where}: duplicate id")
        seen_ids.add(it["id"])
        q = it["question"]
        if not isinstance(q, str) or not q.strip():
            errors.append(f"{where}: empty question")
        else:
            key = " ".join(q.lower().split())
            if key in seen_q:
                errors.append(f"{where}: duplicate question text")
            seen_q.add(key)
        if it["label"] not in LABELS:
            errors.append(f"{where}: bad label {it['label']!r}")
        if it["category"] not in CATEGORY_LABELS:
            errors.append(f"{where}: bad category {it['category']!r}")
        elif it["label"] in LABELS and it["label"] not in CATEGORY_LABELS[it["category"]]:
            errors.append(f"{where}: label {it['label']!r} not allowed for category {it['category']!r}")
        gold = it["gold_chunks"]
        if not isinstance(gold, list) or not all(isinstance(g, str) for g in gold):
            errors.append(f"{where}: gold_chunks must be a list of strings")
            gold = []
        unknown = [g for g in gold if g not in chunk_ids]
        if unknown:
            errors.append(f"{where}: unknown chunk ids {unknown}")
        if it["label"] == "refuse" and gold:
            errors.append(f"{where}: refuse items must have no gold_chunks")
        if it["label"] in ("answer", "flag") and not gold:
            errors.append(f"{where}: {it['label']} items need at least one gold chunk")
        if it["category"] == "multi_chunk" and len(set(gold)) < 2:
            errors.append(f"{where}: multi_chunk needs at least 2 distinct gold chunks")
        if it["lang"] not in LANGS:
            errors.append(f"{where}: bad lang {it['lang']!r}")
        if it["split"] not in SPLITS:
            errors.append(f"{where}: bad split {it['split']!r}")
        if not isinstance(it["annotators"], list) or not it["annotators"]:
            errors.append(f"{where}: annotators must be a non-empty list")
    return errors
