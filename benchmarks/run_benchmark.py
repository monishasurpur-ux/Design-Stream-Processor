
import time
import tracemalloc
from pathlib import Path

import psutil

from event_processor.config import AppConfig
from event_processor.processor import EventProcessor
from event_processor.writer import JSONLWriter


def run_benchmark():
    input_path = Path("data/large_events.jsonl")
    output_path = Path("output/benchmark_summaries.jsonl")

    if not input_path.exists():
        raise FileNotFoundError(
            "Generate the dataset first using generate_events.py"
        )

    config = AppConfig(
        max_memory_mb=512,
        max_active_sessions=10_000,
        max_dedup_entries=100_000,
    )

    processor = EventProcessor(
        config=config,
        memory_check_interval=100,
    )

    process = psutil.Process()

    tracemalloc.start()

    start_rss = process.memory_info().rss
    start_time = time.perf_counter()

    with JSONLWriter(output_path) as writer:
        for summary in processor.process_file(str(input_path)):
            writer.write(summary)

    elapsed = time.perf_counter() - start_time

    current_memory, peak_memory = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    end_rss = process.memory_info().rss

    total_events = processor.stats.total_lines

    print("\n========== PERFORMANCE REPORT ==========")
    print(f"Total events: {total_events}")
    print(f"Accepted events: {processor.stats.accepted_events}")
    print(f"Invalid events: {processor.stats.invalid_events}")
    print(f"Duplicate events: {processor.stats.duplicate_events}")
    print(f"Late events: {processor.stats.late_events}")
    print(f"Rejected events: {processor.stats.rejected_events}")
    print(f"Completed sessions: {processor.stats.completed_sessions}")

    print(f"\nProcessing time: {elapsed:.3f} seconds")

    if elapsed > 0:
        print(
            f"Throughput: {total_events / elapsed:.2f} events/second"
        )

    print(f"\nStarting RSS: {start_rss / (1024 * 1024):.2f} MB")
    print(f"Ending RSS: {end_rss / (1024 * 1024):.2f} MB")

    print(
        f"Python peak memory: {peak_memory / (1024 * 1024):.2f} MB"
    )

    print(
        f"Python current memory: {current_memory / (1024 * 1024):.2f} MB"
    )

    print("========================================")


if __name__ == "__main__":
    run_benchmark()
