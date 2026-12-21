# Evaluation baseline

`backend/evaluation/gold_set.v1.json` is a versioned 20-question starter
dataset with answerable and unanswerable cases. It uses synthetic course
content and expected source identifiers. `human_reviewed` is explicitly
`false`; the questions, expected facts, source mappings, and course-owner
permissions must be verified before treating any score as a quality or
release gate. It is a harness fixture, not evidence of a live-model result.

The offline evaluator reports Recall@k, Precision@k, MRR, citation precision,
and abstention accuracy:

```sh
cd backend
.venv/bin/python scripts/evaluate_retrieval.py --results path/to/observations.json --top-k 5
```

The results file is a JSON list with one row per gold case:

```json
[
  {
    "case_id": "db-001",
    "retrieved_evidence_ids": ["relational-model-page-1"],
    "citation_evidence_ids": ["relational-model-page-1"],
    "abstained": false
  }
]
```

Use stable page/chunk identifiers in observations. Every case must have one
result row; missing, duplicate, or unexpected case IDs are errors rather than
implicitly counted as success. Retrieval metrics are averaged over
answerable cases; citation precision is micro-averaged over returned
citations; abstention accuracy is measured over all cases. Empty citations
produce a citation precision of zero.

The current checks test the metric calculations and security/grounding
contracts offline. No production corpus, human-reviewed labels, live
PostgreSQL/pgvector benchmark, or real provider output has been evaluated.
Add course-owner verified expected facts/evidence and hold out a portion of
the data before using this baseline to compare model or chunking changes.
