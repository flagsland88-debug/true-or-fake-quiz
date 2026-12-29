#!/usr/bin/env python3
import argparse
import json
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parent
FACT_CHECK = ROOT / "fact_check.json"


def load_json(path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def validate(selected):
    if not FACT_CHECK.exists():
        raise RuntimeError("BLOCKER: fact_check.json is missing.")
    report = load_json(FACT_CHECK)
    if len(report) != len(selected):
        raise RuntimeError("BLOCKER: fact_check.json does not cover every selected question.")
    if [item.get("statement") for item in report] != [
        item["statement"] for item in selected
    ]:
        raise RuntimeError("BLOCKER: fact_check.json does not match the selected questions.")
    failures = [
        item for item in report
        if item.get("status") != "PASS"
        or not item.get("reason")
        or len(item.get("sources", [])) != 2
        or any(not source.get("opened") for source in item.get("sources", []))
    ]
    if failures:
        raise RuntimeError("BLOCKER: questions are not all independently source-checked PASS.")


def titles(format_name, count):
    if format_name == "short":
        return [
            "5 True or Fake Quiz Questions 🌍",
            "Can You Guess the 5 True or Fake Answers?",
            "Flags, History & Geography: True or Fake?",
        ]
    return [
        f"36 True or Fake Questions: History, Flags & Geography",
        f"Can You Beat This 36-Question True or Fake Quiz?",
        f"36 Mind-Blowing True or Fake Facts",
    ]


def description(format_name, count, questions):
    intro = (
        "Try this 5-question True or Fake quiz."
        if format_name == "short"
        else "Try this 36-question True or Fake quiz."
    )
    return (
        f"{intro}\n\n"
        "Topics include flags, history, geography, and general knowledge.\n"
        "Answer before the reveal. Do not search until the end!\n\n"
        "Rules:\n"
        "- TRUE if the statement is accurate\n"
        "- FAKE if the statement is inaccurate\n\n"
        "Sources:\n"
        + "\n".join(
            f"{index}. {item['source1']}\n   {item['source2']}"
            for index, item in enumerate(questions, 1)
        )
        + "\n\n"
        "#TrueOrFake #Quiz #Geography #History #GeneralKnowledge"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--format", choices=("short", "long"), required=True)
    parser.add_argument("--date", default=date.today().isoformat())
    args = parser.parse_args()

    count = 5 if args.format == "short" else 36
    questions = load_json(ROOT / "questions.json")
    report = load_json(FACT_CHECK) if FACT_CHECK.exists() else []
    if len(report) != count:
        raise RuntimeError(f"BLOCKER: need {count} fact-check records.")
    by_statement = {question["statement"]: question for question in questions}
    try:
        selected = [by_statement[item["statement"]] for item in report]
    except KeyError as exc:
        raise RuntimeError(
            f"BLOCKER: fact_check.json references a missing question: {exc.args[0]}"
        ) from exc
    validate(selected)

    destination = Path("/ready") / args.date / args.format
    destination.mkdir(parents=True, exist_ok=True)

    title_options = titles(args.format, count)
    package = {
        "format": args.format,
        "title_recommendation": title_options[0],
        "titles": title_options,
        "description": description(args.format, count, selected),
        "hashtags": [
            "#TrueOrFake",
            "#Quiz",
            "#Geography",
            "#History",
            "#GeneralKnowledge",
        ],
        "pinned_comment": "Which question surprised you most? Reply with TRUE or FAKE!",
        "upload_status": "NOT_UPLOADED",
        "board_approval": "REQUIRED",
    }
    (destination / "upload_package.json").write_text(
        json.dumps(package, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (destination / "titles.txt").write_text(
        "\n".join(f"{i}. {title}" for i, title in enumerate(title_options, 1)),
        encoding="utf-8",
    )
    (destination / "description.txt").write_text(
        package["description"],
        encoding="utf-8",
    )
    (destination / "hashtags.txt").write_text(
        " ".join(package["hashtags"]),
        encoding="utf-8",
    )
    (destination / "pinned_comment.txt").write_text(
        package["pinned_comment"],
        encoding="utf-8",
    )
    print(destination)


if __name__ == "__main__":
    main()
