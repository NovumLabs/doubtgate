"""DoubtGate command-line entry point.

Usage:
    python run_doubtgate.py --benchmark
    python run_doubtgate.py --query "What is the uncertainty principle?" -k 3
"""
import argparse
import sys

from doubtgate.retrieval import DoubtgateEvaluator, run_benchmark


def main():
    parser = argparse.ArgumentParser(
        description="doubtgate: Quantum Mechanics retrieval benchmark and context lookup"
    )
    parser.add_argument("-q", "--query", type=str, help="Query to retrieve context for")
    parser.add_argument("-k", "--top_k", type=int, default=3, help="Number of chunks")
    parser.add_argument("--benchmark", action="store_true", help="Run the smoke-test benchmark")
    args = parser.parse_args()

    if not (args.benchmark or args.query):
        parser.print_help()
        return 0

    try:
        evaluator = DoubtgateEvaluator()
    except FileNotFoundError as err:
        print(f"[!] {err}")
        return 2

    if args.benchmark:
        summary = run_benchmark(evaluator)
        return 0 if summary["passed"] == summary["total"] else 1

    print(f"\n[+] Querying corpus for: \"{args.query}\" (top_k={args.top_k})")
    sig = evaluator.signals(args.query)
    print(f"    Signals: top1={sig['top1']:.4f}  margin={sig['margin']:.4f}  "
          f"coverage={sig['coverage']:.2f}  ({sig['n_terms']} terms)")
    results = evaluator.retrieve(args.query, top_k=args.top_k)
    if not results:
        print("[-] No matching chunks found.")
    for i, res in enumerate(results, 1):
        print(f"\n[{i}] Topic: {res['topic']} (Score: {res['score']:.4f})")
        print(f"    Snippet: {res['text'][:200]}...")
    return 0


if __name__ == "__main__":
    sys.exit(main())