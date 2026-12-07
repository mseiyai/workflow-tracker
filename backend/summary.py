import json
from collections import Counter
from pathlib import Path


def main():
    tasks_path = Path(__file__).resolve().parents[1] / "data" / "tasks.json"
    with tasks_path.open(encoding="utf-8") as tasks_file:
        tasks = json.load(tasks_file)

    counts = Counter(task["status"] for task in tasks)
    print(f"Total: {len(tasks)}")
    print(f"Pending: {counts['pending']}")
    print(f"In progress: {counts['in_progress']}")
    print(f"Done: {counts['done']}")
    print(f"Open: {counts['pending'] + counts['in_progress']}")


if __name__ == "__main__":
    main()
