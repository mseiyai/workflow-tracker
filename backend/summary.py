import json
from collections import Counter
from pathlib import Path


def summarize_tasks(tasks):
    counts = Counter(task["status"] for task in tasks)
    return {
        "total": len(tasks),
        "pending": counts["pending"],
        "in_progress": counts["in_progress"],
        "done": counts["done"],
        "open": counts["pending"] + counts["in_progress"],
    }


def main():
    tasks_path = Path(__file__).resolve().parents[1] / "data" / "tasks.json"
    with tasks_path.open(encoding="utf-8") as tasks_file:
        tasks = json.load(tasks_file)

    counts = summarize_tasks(tasks)
    print(f"Total: {counts['total']}")
    print(f"Pending: {counts['pending']}")
    print(f"In progress: {counts['in_progress']}")
    print(f"Done: {counts['done']}")
    print(f"Open: {counts['open']}")


if __name__ == "__main__":
    main()
