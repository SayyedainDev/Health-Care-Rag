"""Retrieval evaluation: baseline similarity search vs HyDE.

For each labeled question, checks whether the expected source document
appears in the top-k retrieved chunks (hit@k), and at which rank (MRR).

Run with:
    python evals/retrieval_eval.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from clinic_assistant.agent import build_llm
from clinic_assistant.config import load_settings
from clinic_assistant.ingestion import build_vector_store
from clinic_assistant.retrieval import hyde_search_query

EVAL_FILE = Path(__file__).parent / "eval_questions.json"


def retrieved_sources(vector_store, query: str, k: int) -> list[str]:
    docs = vector_store.similarity_search(query, k=k)
    return [Path(d.metadata.get("source", "")).name for d in docs]


def evaluate(vector_store, llm, cases: list[dict], k: int, use_hyde: bool) -> dict:
    hits, reciprocal_ranks, rows = 0, [], []
    for case in cases:
        question, expected = case["question"], case["expected_source"]
        query = hyde_search_query(llm, question) if use_hyde else question
        sources = retrieved_sources(vector_store, query, k)

        hit = expected in sources
        rank = sources.index(expected) + 1 if hit else None
        hits += hit
        reciprocal_ranks.append(1 / rank if rank else 0)
        rows.append({"question": question, "expected": expected, "hit": hit, "rank": rank})

    return {
        "hit_rate": hits / len(cases),
        "mrr": sum(reciprocal_ranks) / len(cases),
        "rows": rows,
    }


def print_report(name: str, result: dict, k: int) -> None:
    print(f"\n{name}")
    print("-" * 72)
    for row in result["rows"]:
        status = f"hit @ rank {row['rank']}" if row["hit"] else "MISS"
        print(f"  [{status:>12}]  {row['question']}")
    print("-" * 72)
    print(f"  hit@{k}: {result['hit_rate']:.0%}    MRR: {result['mrr']:.3f}")


def main() -> None:
    settings = load_settings()
    cases = json.loads(EVAL_FILE.read_text())
    k = settings.retrieval_k

    vector_store = build_vector_store(settings)
    llm = build_llm(settings)

    print(f"\nEvaluating retrieval on {len(cases)} labeled questions (k={k})")

    baseline = evaluate(vector_store, llm, cases, k, use_hyde=False)
    hyde = evaluate(vector_store, llm, cases, k, use_hyde=True)

    print_report("BASELINE (raw question -> FAISS)", baseline, k)
    print_report("HYDE (question + hypothetical excerpt -> FAISS)", hyde, k)

    print("\nSUMMARY")
    print(f"  {'metric':<10}{'baseline':>10}{'hyde':>10}")
    print(f"  {'hit@' + str(k):<10}{baseline['hit_rate']:>10.0%}{hyde['hit_rate']:>10.0%}")
    print(f"  {'MRR':<10}{baseline['mrr']:>10.3f}{hyde['mrr']:>10.3f}")


if __name__ == "__main__":
    main()
