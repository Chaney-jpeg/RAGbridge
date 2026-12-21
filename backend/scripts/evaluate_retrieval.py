"""Calculate offline retrieval and citation metrics against the versioned starter set."""

import argparse
import json
from pathlib import Path
from typing import Any

GOLD_SET = Path(__file__).resolve().parents[1] / "evaluation" / "gold_set.v1.json"


def evaluate(
    gold_cases: list[dict[str, Any]],
    results: list[dict[str, Any]],
    *,
    top_k: int = 5,
) -> dict[str, float]:
    if top_k < 1:
        raise ValueError("top_k must be positive.")
    gold_by_id = {case["id"]: case for case in gold_cases}
    results_by_id = {result["case_id"]: result for result in results}
    if len(gold_by_id) != len(gold_cases) or len(results_by_id) != len(results):
        raise ValueError("Evaluation case identifiers must be unique.")
    if gold_by_id.keys() != results_by_id.keys():
        raise ValueError("Results must contain exactly one row for every gold case.")

    answerable = [case for case in gold_cases if case["answerable"]]
    recall_values: list[float] = []
    precision_values: list[float] = []
    reciprocal_ranks: list[float] = []
    for case in answerable:
        relevant = set(case["relevant_evidence_ids"])
        retrieved = results_by_id[case["id"]]["retrieved_evidence_ids"][:top_k]
        hits = [item for item in retrieved if item in relevant]
        recall_values.append(len(set(hits)) / len(relevant) if relevant else 0.0)
        precision_values.append(len(set(hits)) / top_k)
        reciprocal_ranks.append(
            1 / (next(index for index, item in enumerate(retrieved, start=1) if item in relevant))
            if any(item in relevant for item in retrieved)
            else 0.0
        )

    citation_total = 0
    citation_hits = 0
    abstention_correct = 0
    for case in gold_cases:
        result = results_by_id[case["id"]]
        relevant = set(case["relevant_evidence_ids"])
        citations = result["citation_evidence_ids"]
        citation_total += len(citations)
        citation_hits += sum(item in relevant for item in citations)
        abstention_correct += bool(result["abstained"]) is (not case["answerable"])

    return {
        f"recall@{top_k}": sum(recall_values) / len(recall_values) if recall_values else 0.0,
        f"precision@{top_k}": sum(precision_values) / len(precision_values)
        if precision_values
        else 0.0,
        "mrr": sum(reciprocal_ranks) / len(reciprocal_ranks) if reciprocal_ranks else 0.0,
        "citation_precision": citation_hits / citation_total if citation_total else 0.0,
        "abstention_accuracy": abstention_correct / len(gold_cases) if gold_cases else 0.0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True, help="JSON retrieval observations.")
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()

    gold = json.loads(GOLD_SET.read_text())
    result_rows = json.loads(args.results.read_text())
    if not isinstance(result_rows, list):
        raise SystemExit("Results JSON must be a list of per-case observations.")
    metrics = evaluate(gold["cases"], result_rows, top_k=args.top_k)
    print(json.dumps({"dataset_version": gold["dataset_version"], "metrics": metrics}, indent=2))


if __name__ == "__main__":
    main()
