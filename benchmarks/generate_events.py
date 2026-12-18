
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path


def generate_events(
    output_path: str = "data/large_events.jsonl",
    total_events: int = 100_000,
    total_sessions: int = 10_000,
):
    if total_events <= 0 or total_sessions <= 0:
        raise ValueError("Event and session counts must be positive")

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    start_time = datetime.now(timezone.utc)

    with output.open("w", encoding="utf-8") as file:
        for index in range(total_events):
            event = {
                "event_id": f"evt_{index}",
                "session_id": f"session_{index % total_sessions}",
                "timestamp": (
                    start_time + timedelta(seconds=index)
                ).isoformat(),
                "event_type": (
                    "page_view" if index % 2 == 0 else "click"
                ),
                "payload": {
                    "page": f"/page/{index % 100}",
                    "sequence": index,
                },
            }

            file.write(json.dumps(event) + "\n")

    print(f"Generated {total_events} events: {output}")


if __name__ == "__main__":
    generate_events()
