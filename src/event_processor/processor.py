
import logging
from dataclasses import dataclass
from collections.abc import Iterable, Iterator
from typing import Any

from event_processor.aggregator import (
    SessionAggregator,
    SessionCapacityError,
    SessionLimitError,
)
from event_processor.config import AppConfig
from event_processor.deduplicator import BoundedDeduplicator
from event_processor.memory_manager import (
    MemoryLimitExceeded,
    MemoryManager,
)
from event_processor.reader import read_jsonl
from event_processor.session_manager import SessionManager
from event_processor.validator import validate_event
from event_processor.watermark import EventTimeWatermark

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class ProcessorStats:
    total_lines: int = 0
    accepted_events: int = 0
    invalid_events: int = 0
    duplicate_events: int = 0
    late_events: int = 0
    rejected_events: int = 0
    completed_sessions: int = 0
    memory_limit_reached: bool = False


class EventProcessor:
    def __init__(
        self,
        config: AppConfig | None = None,
        memory_check_interval: int = 1,
    ):
        if memory_check_interval <= 0:
            raise ValueError("memory_check_interval must be positive")

        self.config = config or AppConfig.from_env()
        self.memory_check_interval = memory_check_interval

        self.deduplicator = BoundedDeduplicator(
            max_entries=self.config.max_dedup_entries,
            max_event_id_length=self.config.max_event_id_length,
        )

        self.watermark = EventTimeWatermark(
            allowed_lateness_seconds=self.config.allowed_lateness_seconds
        )

        self.aggregator = SessionAggregator(
            max_active_sessions=self.config.max_active_sessions,
            max_event_types_per_session=self.config.max_event_types_per_session,
            max_events_per_session=self.config.max_events_per_session,
        )

        self.session_manager = SessionManager(
            aggregator=self.aggregator,
            inactivity_timeout_seconds=self.config.inactivity_timeout_seconds,
            max_lifetime_seconds=self.config.max_session_lifetime_seconds,
        )

        self.memory_manager = MemoryManager(
            max_memory_mb=self.config.max_memory_mb,
            warning_threshold=self.config.memory_warning_threshold,
        )

        self.stats = ProcessorStats()

    def process_lines(
        self,
        raw_events: Iterable[str],
    ) -> Iterator[dict[str, Any]]:

        for raw_event in raw_events:
            self.stats.total_lines += 1

            if not isinstance(raw_event, str):
                self.stats.invalid_events += 1
                logger.warning("Skipping non-string input")
                continue

            # Validate and enforce the input size limit.
            event = validate_event(
                raw_event,
                max_line_bytes=self.config.max_line_bytes,
            )

            if event is None:
                self.stats.invalid_events += 1
                continue

            # Ignore duplicate events.
            try:
                if self.deduplicator.is_duplicate(event.event_id):
                    self.stats.duplicate_events += 1
                    continue
            except (TypeError, ValueError) as error:
                self.stats.invalid_events += 1
                logger.warning("Invalid event ID: %s", error)
                continue

            # Check event-time lateness.
            is_late = self.watermark.observe(event.timestamp)

            if is_late:
                self.stats.late_events += 1
                continue

            current_watermark = self.watermark.watermark

            if current_watermark is not None:
                completed = self.session_manager.expire_due_sessions(
                    current_watermark
                )

                for summary in completed:
                    self.stats.completed_sessions += 1
                    yield summary

            # Aggregate the accepted event.
            try:
                session = self.aggregator.add_event(event)
                self.session_manager.record_event(session)
                self.stats.accepted_events += 1

            except (SessionCapacityError, SessionLimitError) as error:
                self.stats.rejected_events += 1
                logger.warning("Event rejected: %s", error)

            # Check process memory at the configured interval.
            if (
                self.stats.total_lines % self.memory_check_interval == 0
            ):
                try:
                    self.memory_manager.check_memory()

                except MemoryLimitExceeded:
                    self.stats.memory_limit_reached = True

                    logger.exception(
                        "Stopping processing because the memory budget was exceeded"
                    )
                    return

        # Complete remaining sessions at end of input.
        for summary in self.session_manager.flush_all():
            self.stats.completed_sessions += 1
            yield summary

    def process_file(
        self,
        file_path: str,
    ) -> Iterator[dict[str, Any]]:

        raw_events = read_jsonl(
            file_path,
            max_line_bytes=self.config.max_line_bytes,
        )

        yield from self.process_lines(raw_events)
