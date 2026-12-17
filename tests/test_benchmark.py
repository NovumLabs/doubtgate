import json
from pathlib import Path

import pytest

from doubtgate import benchmark as bm

IDS = {"c1", "c2", "c3"}


def item(**kw):
    base = dict(id="q1", question="What is X?", label="answer", category="direct",
                gold_chunks=["c1"], lang="en", split="dev", annotators=["A"])
    base.update(kw)
    return base


def test_valid_item_passes():
    assert bm.validate_items([item()], IDS) == []


def test_refuse_with_gold_fails():
    errs = bm.validate_items([item(label="refuse", category="far_oos")], IDS)
    assert any("no gold_chunks" in e for e in errs)


def test_answer_without_gold_fails():
    errs = bm.validate_items([item(gold_chunks=[])], IDS)
    assert any("at least one gold" in e for e in errs)


def test_label_category_mismatch_fails():
    errs = bm.validate_items([item(label="refuse", gold_chunks=[])], IDS)
    assert any("not allowed for category" in e for e in errs)


def test_unknown_chunk_and_duplicates_fail():
    errs = bm.validate_items([item(gold_chunks=["zzz"]), item()], IDS)
    assert any("unknown chunk" in e for e in errs)
    assert any("duplicate id" in e for e in errs)


def test_multi_chunk_needs_two():
    errs = bm.validate_items([item(category="multi_chunk")], IDS)
    assert any("at least 2" in e for e in errs)


@pytest.mark.parametrize("split", ["dev", "test"])
def test_real_benchmark_files_are_valid(split):
    path = bm.BENCH_DIR / f"{split}.jsonl"
    if not path.exists() or not bm.MANIFEST.exists():
        pytest.skip("benchmark file or manifest missing")
    items = bm.load_items(path)
    assert bm.validate_items(items, bm.load_chunk_ids()) == []
