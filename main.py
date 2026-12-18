
import argparse
import logging
import sys
from pathlib import Path

from event_processor.config import AppConfig
from event_processor.logging_config import configure_logging
from event_processor.processor import EventProcessor
from event_processor.writer import JSONLWriter


logger = logging.getLogger(__name__)


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Memory-efficient JSON event stream processor"
    )

    parser.add_argument(
        "--input",
        required=True,
        help="Path to input JSONL file",
    )

    parser.add_argument(
        "--output",
        default="output/session_summaries.jsonl",
        help="Path to output JSONL file",
    )

    parser.add_argument(
        "--memory-check-interval",
        type=int,
        default=1,
        help="Check process memory after this many input lines",
    )

    return parser.parse_args()


def main() -> int:
    configure_logging()

    args = parse_arguments()

    input_path = Path(args.input)

    if not input_path.is_file():
        logger.error(
            "Input file does not exist: %s",
            input_path,
        )
        return 1

    try:
        config = AppConfig.from_env()

        processor = EventProcessor(
            config=config,
            memory_check_interval=args.memory_check_interval,
        )

        with JSONLWriter(args.output) as writer:
            for summary in processor.process_file(str(input_path)):
                writer.write(summary)

        stats = processor.stats

        logger.info("Processing completed")
        logger.info("Input lines: %d", stats.total_lines)
        logger.info("Accepted events: %d", stats.accepted_events)
        logger.info("Invalid events: %d", stats.invalid_events)
        logger.info("Duplicate events: %d", stats.duplicate_events)
        logger.info("Late events: %d", stats.late_events)
        logger.info("Rejected events: %d", stats.rejected_events)
        logger.info("Completed sessions: %d", stats.completed_sessions)
        logger.info(
            "Memory limit reached: %s",
            stats.memory_limit_reached,
        )
        logger.info("Output file: %s", args.output)

        return 0

    except (ValueError, OSError) as error:
        logger.error("Application error: %s", error)
        return 1


if __name__ == "__main__":
    sys.exit(main())
