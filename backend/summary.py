from collections import Counter

if __package__:
    from .tasks import load_tasks
else:
    from tasks import load_tasks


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
    counts = summarize_tasks(load_tasks())
    print(f"Total: {counts['total']}")
    print(f"Pending: {counts['pending']}")
    print(f"In progress: {counts['in_progress']}")
    print(f"Done: {counts['done']}")
    print(f"Open: {counts['open']}")


if __name__ == "__main__":
    main()
