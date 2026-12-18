
# Memory-Efficient Event Stream Processor with Session Aggregation

A Python-based event stream processing system that reads newline-delimited JSON (JSONL) events, handles out-of-order events and duplicates, aggregates session activity, and generates completed session summaries while keeping application state bounded.

## 1. Project Overview

Modern applications generate large volumes of events such as page views, clicks, logins, and purchases.

Processing these events efficiently is challenging because:

- Events may arrive out of order.
- Duplicate event IDs may appear.
- Sessions may never send a closing event.
- Input streams may contain malformed data.
- Memory usage must be controlled during continuous processing.

This project addresses these challenges using incremental processing, bounded data structures, event-time watermarks, and session aggregation.

## 2. Key Features

- Incremental JSONL file processing.
- Generator-based event input.
- Out-of-order event handling.
- Bounded duplicate detection using an LRU cache.
- Event-time watermark management.
- Session aggregation.
- Inactivity-based session completion.
- Maximum session lifetime.
- End-of-input session flushing.
- Configurable active-session limits.
- Maximum event and event-type limits.
- Input line size validation.
- Process RSS memory monitoring.
- JSONL summary output.
- Automated unit and stress tests.
- Performance benchmarking.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11+ | Core programming language |
| Pydantic | Event validation |
| psutil | Process memory monitoring |
| pytest | Automated testing |
| Hypothesis | Property-based testing |
| pytest-benchmark | Performance benchmarking |
| Ruff | Code quality checks |

## 4. Architecture

Input JSONL / Generator
        |
        v
      Reader
        |
        v
     Validator
        |
        v
   Deduplicator
        |
        v
 Event Time Watermark
        |
        v
  Session Aggregator
        |
        v
   Session Manager
        |
        v
  Memory Monitoring
        |
        v
    JSONL Writer
        |
        v
 Session Summaries

## 5. Project Structure

```text
memory-efficient-event-processor/
│
├── src/
│   └── event_processor/
│       ├── config.py
│       ├── models.py
│       ├── reader.py
│       ├── validator.py
│       ├── deduplicator.py
│       ├── watermark.py
│       ├── aggregator.py
│       ├── session_manager.py
│       ├── memory_manager.py
│       ├── writer.py
│       ├── processor.py
│       └── logging_config.py
│
├── tests/
├── benchmarks/
├── data/
├── output/
├── main.py
├── requirements.txt
├── pyproject.toml
└── README.md
```

## 6. Installation

Clone the repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd memory-efficient-event-processor
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Install the project in editable mode:

```bash
pip install -e .
```

## 7. Run the Application

Process the sample dataset:

```bash
python main.py --input data/sample_events.jsonl --output output/session_summaries.jsonl
```

The generated session summaries will be stored in:

```text
output/session_summaries.jsonl
```

## 8. Generate Large Test Data

Generate 100,000 sample events:

```bash
python benchmarks/generate_events.py
```

Run the performance benchmark:

```bash
python benchmarks/run_benchmark.py
```

## 9. Run Tests

Run all automated tests:

```bash
python -m pytest -v
```

Run stress tests:

```bash
python -m pytest tests/test_stress.py -v
```

Run code quality checks:

```bash
ruff check src tests benchmarks main.py
```

## 10. Configuration

The application supports configurable limits, including:

| Configuration | Default |
|---|---:|
| Maximum input line size | 64 KB |
| Duplicate cache entries | 100,000 |
| Allowed lateness | 120 seconds |
| Inactivity timeout | 1,800 seconds |
| Maximum session lifetime | 86,400 seconds |
| Maximum active sessions | 10,000 |
| Maximum event types per session | 100 |
| Maximum events per session | 1,000,000 |
| Memory monitoring budget | 256 MB |

Configuration can be adjusted through the application configuration and supported environment variables.

## 11. Memory Management Strategy

The project controls application state using:

- Bounded LRU duplicate detection.
- Maximum active sessions.
- Maximum event types per session.
- Maximum events per session.
- Maximum input line size.
- Incremental input processing.
- Compact session aggregation state.
- Periodic process RSS monitoring.

Raw event payloads are not retained in session aggregation state.

**Limitation:** RSS monitoring detects memory-budget violations but does not enforce a strict operating-system memory ceiling. A hard limit requires OS-level process or container memory controls.

## 12. Design Decisions and Assumptions

- Event timestamps must include a timezone.
- Event timestamps are normalized to UTC.
- Duplicate detection is bounded and uses LRU eviction.
- Events older than the watermark are rejected.
- The watermark is global across sessions.
- Session summaries are emitted when their event-time deadlines are passed or when input ends.
- Sessions without closing events are flushed at end of input.
- The processor does not retain raw payloads after aggregation.
- Input processing is synchronous and incremental.

## 13. Known Limitations

- Duplicate detection is not permanent exactly-once processing because old IDs can be evicted.
- A global watermark can reject events from slower sessions.
- Event-time inactivity expiration requires incoming events to advance the watermark.
- A silent live stream does not trigger processing-time expiration.
- Process RSS monitoring is not a hard memory limit.
- Output is written in overwrite mode for each new run.

## 14. Future Enhancements

- OS-level memory enforcement.
- Per-session or partition-based watermarks.
- Processing-time expiration for live streams.
- Async and concurrent event ingestion.
- Database-backed state persistence.
- Checkpoint and recovery support.
- Exactly-once processing with durable deduplication.
- Monitoring dashboard.

## 15. Author

Developed as a Python engineering project demonstrating:

- Stream processing.
- Memory-aware programming.
- Data validation.
- Event-time processing.
- Session aggregation.
- Algorithmic problem solving.
- Automated testing and performance analysis.
