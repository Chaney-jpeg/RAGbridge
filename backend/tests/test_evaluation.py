import pytest

from scripts.evaluate_retrieval import evaluate


def test_evaluation_reports_retrieval_citation_and_abstention_metrics() -> None:
    metrics = evaluate(
        [
            {
                "id": "answerable",
                "answerable": True,
                "relevant_evidence_ids": ["source-a", "source-b"],
            },
            {
                "id": "unanswerable",
                "answerable": False,
                "relevant_evidence_ids": [],
            },
        ],
        [
            {
                "case_id": "answerable",
                "retrieved_evidence_ids": ["source-x", "source-a", "source-b"],
                "citation_evidence_ids": ["source-a"],
                "abstained": False,
            },
            {
                "case_id": "unanswerable",
                "retrieved_evidence_ids": [],
                "citation_evidence_ids": [],
                "abstained": True,
            },
        ],
        top_k=3,
    )

    assert metrics == {
        "recall@3": 1.0,
        "precision@3": pytest.approx(2 / 3),
        "mrr": pytest.approx(0.5),
        "citation_precision": 1.0,
        "abstention_accuracy": 1.0,
    }


def test_evaluation_rejects_missing_or_duplicate_cases() -> None:
    with pytest.raises(ValueError, match="exactly one row"):
        evaluate(
            [{"id": "case", "answerable": False, "relevant_evidence_ids": []}],
            [],
        )
