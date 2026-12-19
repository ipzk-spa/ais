"""Compare exact-word and character matching on a held-out benchmark."""
import argparse
import json
from pathlib import Path

from assistant import CommandFinder, load_catalog


def evaluate(cases, entries):
    baseline = CommandFinder(entries, mode="words")
    model = CommandFinder(entries)
    rows = []
    for case in cases:
        outputs = {}
        for label, finder in (("words", baseline), ("chars", model)):
            result = finder.find(case["query"])
            outputs[label] = {
                "predicted": result.entry["id"] if result.entry else None,
                "similarity": round(result.similarity, 3),
                "margin": round(result.margin, 3),
            }
        rows.append({**case, **outputs})
    summary = {}
    for label in ("words", "chars"):
        summary[label] = {
            "correct": sum(row[label]["predicted"] == row["expected"] for row in rows),
            "supported_correct": sum(
                row[label]["predicted"] == row["expected"] for row in rows if row["expected"] is not None
            ),
            "outside_refused": sum(
                row[label]["predicted"] is None for row in rows if row["expected"] is None
            ),
        }
    return {
        "total": len(rows),
        "supported": sum(row["expected"] is not None for row in rows),
        "outside": sum(row["expected"] is None for row in rows),
        "summary": summary,
        "cases": rows,
    }


def main():
    parser = argparse.ArgumentParser(description="Зіставити пошук за словами та символьними фрагментами")
    parser.add_argument("--output", type=Path, help="Записати повний JSON-результат")
    args = parser.parse_args()
    cases_path = Path(__file__).resolve().parent.parent / "evidence" / "benchmark-cases.json"
    cases = json.loads(cases_path.read_text(encoding="utf-8"))
    results = evaluate(cases, load_catalog())
    if args.output:
        args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for label in ("words", "chars"):
        item = results["summary"][label]
        print(
            f"{label}: {item['correct']}/{results['total']} загалом, "
            f"{item['supported_correct']}/{results['supported']} команд, "
            f"{item['outside_refused']}/{results['outside']} коректних відмов"
        )


if __name__ == "__main__":
    main()
