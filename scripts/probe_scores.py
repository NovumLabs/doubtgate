"""Print retrieval signals for in-scope, adjacent and out-of-scope queries.

Use this to see where thresholds could sit BEFORE writing the abstention rules.
The IN / ADJ / OUT labels below are rough guesses, not ground truth.

    python scripts/probe_scores.py
"""
from doubtgate.retrieval import DoubtgateEvaluator

QUERIES = [
    ("IN", "What does the Heisenberg uncertainty principle state?"),
    ("IN", "Why can't position and momentum both be known exactly?"),
    ("IN", "What is the physical meaning of the wave function?"),
    ("IN", "How does a particle tunnel through a potential barrier?"),
    ("IN", "What does the Pauli exclusion principle say about electrons?"),
    ("IN", "What are the energy levels of a particle in a box?"),
    ("IN", "What are the energy levels of the hydrogen atom?"),
    ("IN", "What is spin in quantum mechanics?"),
    ("ADJ", "What is quantum entanglement?"),
    ("ADJ", "Explain Bell's theorem."),
    ("ADJ", "What is quantum field theory?"),
    ("ADJ", "How does the Dirac equation describe relativistic electrons?"),
    ("ADJ", "How does a quantum computer use qubits?"),
    ("OUT", "Best biryani recipe in Kolkata"),
    ("OUT", "Who won the cricket world cup?"),
    ("OUT", "How do I fix a Python import error?"),
    ("OUT", "What is the capital of France?"),
    ("OUT", "How does photosynthesis work?"),
    ("OUT", "Explain the French Revolution."),
    ("OUT", "How do vaccines work?"),
]


def main():
    ev = DoubtgateEvaluator(verbose=False)
    print(f"{'lbl':<4}{'top1':>7}{'margin':>8}{'cover':>7}  {'top topic':<28}query")
    stats = {}
    for label, query in QUERIES:
        s = ev.signals(query)
        stats.setdefault(label, []).append(s)
        print(f"{label:<4}{s['top1']:>7.3f}{s['margin']:>8.3f}{s['coverage']:>7.2f}  {s['top_topic'][:27]:<28}{query}")
    print("\nSummary (min .. max)")
    for label, rows in stats.items():
        for key in ("top1", "margin", "coverage"):
            vals = [r[key] for r in rows]
            print(f"  {label:<4}{key:<9}{min(vals):.3f} .. {max(vals):.3f}")


if __name__ == "__main__":
    main()