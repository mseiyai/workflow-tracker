import argparse
import json
from pathlib import Path


STATUSES = ("pending", "in_progress", "done")


def load_tasks():
    tasks_path = Path(__file__).resolve().parents[1] / "data" / "tasks.json"
    with tasks_path.open(encoding="utf-8") as tasks_file:
        return json.load(tasks_file)


def filter_tasks(tasks, status=None):
    if status is None:
        return list(tasks)
    if status not in STATUSES:
        raise ValueError(f"Unsupported status: {status!r}")
    return [task for task in tasks if task["status"] == status]


def main():
    parser = argparse.ArgumentParser(description="List tasks by status.")
    parser.add_argument("--status", choices=STATUSES, help="only list tasks with this status")
    args = parser.parse_args()

    for task in filter_tasks(load_tasks(), args.status):
        print(f"{task['id']} | {task['status']} | {task['title']}")


if __name__ == "__main__":
    main()
