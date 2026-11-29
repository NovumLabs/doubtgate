"""TF-IDF retrieval baseline for DoubtGate-QM.

Moved here from scripts/evaluate_harness.py so that the code lives in the
installable package and does not depend on the current working directory.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# src/doubtgate/retrieval.py -> parents[2] is the repository root
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CHUNKS_PATH = ROOT / "data" / "processed" / "chunks.json"

# Smoke-test queries. A "pass" means ONLY that the top-1 chunk's topic equals
# the expected topic. It says nothing about answer / flag / refuse behaviour.
BENCHMARK_QUERIES = [
    {
        "id": "q1",
        "query": "What is the physical significance of the wave function in quantum mechanics?",
        "expected_topic": "Wave function",
    },
    {
        "id": "q2",
        "query": "Explain Heisenberg's uncertainty principle regarding position and momentum.",
        "expected_topic": "Uncertainty principle",
    },
    {
        "id": "q3",
        "query": "How does the time-independent Schr\u00f6dinger equation describe quantum states?",
        "expected_topic": "Schr\u00f6dinger equation",
    },
    {
        "id": "q4",
        "query": "What is quantum tunnelling and how do particles pass through potential barriers?",
        "expected_topic": "Quantum tunnelling",
    },
    {
        "id": "q5",
        "query": "State the Pauli exclusion principle for fermions.",
        "expected_topic": "Pauli exclusion principle",
    },
]


class DoubtgateEvaluator:
    """TF-IDF + cosine-similarity retriever over the chunked corpus.

    Pass `chunks` (a list of dicts with "id", "topic", "text") to use an
    in-memory corpus, e.g. in tests. Otherwise chunks are read from
    `chunks_path` (default: <repo>/data/processed/chunks.json).
    """

    def __init__(self, chunks_path=None, chunks=None, verbose=True):
        if chunks is None:
            path = Path(chunks_path) if chunks_path else DEFAULT_CHUNKS_PATH
            if not path.exists():
                raise FileNotFoundError(
                    f"Chunks file not found at {path}. "
                    "Build the corpus first: python scripts/build_corpus.py"
                )
            with open(path, "r", encoding="utf-8") as f:
                chunks = json.load(f)
        if not chunks:
            raise ValueError("The chunk list is empty.")

        self.chunks = chunks
        self.chunk_texts = [c["text"] for c in chunks]
        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.tfidf_matrix = self.vectorizer.fit_transform(self.chunk_texts)
        self._analyzer = self.vectorizer.build_analyzer()
        if verbose:
            print(f"[*] Loaded {len(self.chunks)} chunks into evaluation engine.")

    def _similarities(self, query):
        query_vec = self.vectorizer.transform([query])
        return cosine_similarity(query_vec, self.tfidf_matrix).flatten()

    def retrieve(self, query, top_k=3):
        """Return the top_k most similar chunks (ties broken by chunk order)."""
        sims = self._similarities(query)
        order = np.argsort(-sims, kind="stable")[:top_k]
        return [
            {
                "id": self.chunks[i]["id"],
                "topic": self.chunks[i]["topic"],
                "score": float(sims[i]),
                "text": self.chunks[i]["text"],
            }
            for i in order
        ]

    def signals(self, query):
        """Raw confidence signals that an abstention rule can use.

        top1      cosine similarity of the best chunk
        top2      cosine similarity of the second-best chunk
        margin    top1 - top2 (small margin = ambiguous)
        coverage  fraction of the query's (non-stop-word) terms that occur in
                  the corpus vocabulary; low values suggest out-of-scope text
        """
        sims = self._similarities(query)
        order = np.argsort(-sims, kind="stable")
        top1 = float(sims[order[0]])
        top2 = float(sims[order[1]]) if len(order) > 1 else 0.0
        tokens = self._analyzer(query)
        vocab = self.vectorizer.vocabulary_
        coverage = sum(t in vocab for t in tokens) / len(tokens) if tokens else 0.0
        return {
            "top1": top1,
            "top2": top2,
            "margin": top1 - top2,
            "coverage": coverage,
            "n_terms": len(tokens),
            "top_topic": self.chunks[order[0]]["topic"],
        }


def run_benchmark(evaluator=None, verbose=True):
    """Run the 5-query smoke test and return a summary dict."""
    if evaluator is None:
        evaluator = DoubtgateEvaluator(verbose=verbose)

    if verbose:
        print("\n--- Running Doubtgate Benchmark Suite ---")
    results = []
    for item in BENCHMARK_QUERIES:
        retrieved = evaluator.retrieve(item["query"], top_k=1)
        top = retrieved[0] if retrieved else None
        passed = bool(top) and top["topic"].lower() == item["expected_topic"].lower()
        results.append({"id": item["id"], "passed": passed, "retrieved_topic": top["topic"] if top else None,
                        "score": top["score"] if top else None})
        if verbose:
            print(f"\n[Test {item['id']}] Query: \"{item['query']}\"")
            if top:
                print(f"  -> Retrieved Topic: {top['topic']} (Score: {top['score']:.4f})")
                status = "\u2705 PASS" if passed else "\u274c FAIL"
                print(f"  -> Match Status: {status}")
                print(f"  -> Snippet: {top['text'][:150]}...")
            else:
                print("  -> No chunks retrieved.")

    passed_n = sum(r["passed"] for r in results)
    total = len(results)
    accuracy = passed_n / total * 100
    if verbose:
        print("\n========================================")
        print(f"[+] Benchmark Complete! Top-1 topic match: {accuracy:.1f}% ({passed_n}/{total})")
        print("    (Smoke test only: it does not measure answer/flag/refuse behaviour.)")
        print("========================================")
    return {"passed": passed_n, "total": total, "accuracy": accuracy, "results": results}