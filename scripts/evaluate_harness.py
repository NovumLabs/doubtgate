"""Backwards-compatible shim: the evaluator now lives in src/doubtgate/retrieval.py."""
from doubtgate.retrieval import DoubtgateEvaluator, run_benchmark  # noqa: F401

if __name__ == "__main__":
    run_benchmark()