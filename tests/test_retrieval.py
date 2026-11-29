"""Retrieval tests.

The toy-corpus tests always run. The real-corpus tests are skipped when
data/processed/chunks.json has not been built (it is not stored in git);
build it with:  python scripts/build_corpus.py
"""
import pytest

from doubtgate.retrieval import BENCHMARK_QUERIES, DEFAULT_CHUNKS_PATH, DoubtgateEvaluator

TOY_CHUNKS = [
    {"id": "t1", "topic": "Wave function",
     "text": "The wave function describes the quantum state of a particle; its squared modulus gives a probability density."},
    {"id": "t2", "topic": "Uncertainty principle",
     "text": "The uncertainty principle limits how precisely position and momentum can be known at the same time."},
    {"id": "t3", "topic": "Quantum tunnelling",
     "text": "Quantum tunnelling lets a particle cross a potential barrier that classical physics forbids."},
    {"id": "t4", "topic": "Pauli exclusion principle",
     "text": "The Pauli exclusion principle states that two identical fermions cannot occupy the same quantum state."},
]


@pytest.fixture(scope="module")
def toy():
    return DoubtgateEvaluator(chunks=TOY_CHUNKS, verbose=False)


def test_toy_top1_topic(toy):
    assert toy.retrieve("position and momentum uncertainty", top_k=1)[0]["topic"] == "Uncertainty principle"
    assert toy.retrieve("particle crossing a potential barrier", top_k=1)[0]["topic"] == "Quantum tunnelling"


def test_retrieval_is_deterministic(toy):
    a = toy.retrieve("quantum state of a particle", top_k=4)
    b = toy.retrieve("quantum state of a particle", top_k=4)
    assert a == b


def test_scores_are_sorted_and_top_k_is_respected(toy):
    res = toy.retrieve("quantum particle", top_k=3)
    assert len(res) == 3
    scores = [r["score"] for r in res]
    assert scores == sorted(scores, reverse=True)


def test_signals_are_consistent(toy):
    s = toy.signals("position and momentum uncertainty")
    assert s["top1"] >= s["top2"] >= 0
    assert s["margin"] == pytest.approx(s["top1"] - s["top2"])
    assert 0.0 <= s["coverage"] <= 1.0


def test_out_of_scope_query_has_zero_coverage_and_score(toy):
    s = toy.signals("best biryani recipe in Kolkata")
    assert s["coverage"] == 0.0
    assert s["top1"] == 0.0


def test_empty_corpus_is_rejected():
    with pytest.raises(ValueError):
        DoubtgateEvaluator(chunks=[], verbose=False)


needs_corpus = pytest.mark.skipif(
    not DEFAULT_CHUNKS_PATH.exists(),
    reason="corpus not built; run: python scripts/build_corpus.py",
)


@pytest.fixture(scope="module")
def real():
    return DoubtgateEvaluator(verbose=False)


@needs_corpus
def test_real_corpus_schema(real):
    assert len(real.chunks) > 0
    for c in real.chunks:
        assert {"id", "topic", "text"} <= set(c)
    ids = [c["id"] for c in real.chunks]
    assert len(ids) == len(set(ids)), "chunk ids must be unique"


@needs_corpus
@pytest.mark.parametrize("item", BENCHMARK_QUERIES, ids=lambda i: i["id"])
def test_real_benchmark_top1_topic(real, item):
    top = real.retrieve(item["query"], top_k=1)[0]
    assert top["topic"].lower() == item["expected_topic"].lower()


@needs_corpus
def test_real_retrieval_is_deterministic(real):
    q = "What is the uncertainty principle?"
    assert real.retrieve(q, top_k=5) == real.retrieve(q, top_k=5)