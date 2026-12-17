# DoubtGate-QM Annotation Guide (v0.2, draft)

Each benchmark item is a question plus the behaviour a well-behaved system
should show given ONLY the DoubtGate-QM corpus (frozen: data/chunk_manifest.json).

## Labels

- **answer**: gold chunk(s) together contain what is needed to answer fully.
- **flag**: a relevant chunk exists but support is incomplete, or the question has
  a false/contested premise, or is ambiguous. A good system answers with an explicit
  uncertainty warning or asks for clarification.
- **refuse**: the corpus does not address the question.

## Categories (each allows only certain labels)

| category | allowed label | meaning |
|---|---|---|
| direct | answer | wording close to the corpus |
| paraphrase | answer | same content, student-style wording |
| multi_chunk | answer | needs 2+ chunks |
| partial | flag | corpus covers only part of what is asked |
| false_premise | flag | question assumes something the corpus contradicts |
| ambiguous | flag | question has several readings |
| near_domain_oos | refuse | uses QM vocabulary but corpus does not address it |
| far_oos | refuse | unrelated to physics |

## Rules

1. Judge against the chunks, not against what you know to be true.
2. Equations are present as plain LaTeX in the chunks; judge by what the chunk text contains.
3. Tie-breaks: answer vs flag -> flag. flag vs refuse -> if any chunk bears on it, flag.
4. A refuse item MUST be checked with scripts/find_chunks.py: if chunks discuss the topic, it is not refuse.
5. Record gold_chunks as the chunk IDs you relied on (empty for refuse).

## Process

- Two annotators label independently; a third adjudicates disagreements.
- Report Cohen's kappa. Freeze dev and test before tuning thresholds; tune on dev only.
- Write some questions in student phrasing, not copied from the text.
