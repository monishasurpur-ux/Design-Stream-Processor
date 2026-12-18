
import logging
from dataclasses import dataclass

import psutil


logger = logging.getLogger(__name__)


class MemoryLimitExceeded(MemoryError):
    """Raised when the process exceeds its configured memory budget."""


@dataclass(frozen=True, slots=True)
class MemorySnapshot:
    """A point-in-time snapshot of process memory usage."""

    used_bytes: int
    limit_bytes: int

    @property
    def used_mb(self) -> float:
        return self.used_bytes / (1024 * 1024)

    @property
    def limit_mb(self) -> float:
        return self.limit_bytes / (1024 * 1024)

    @property
    def usage_ratio(self) -> float:
        return self.used_bytes / self.limit_bytes


class MemoryManager:
    """
    Monitors process resident memory and checks it against
    a configurable application-level memory budget.
    """

    def __init__(
        self,
        max_memory_mb: float = 256,
        warning_threshold: float = 0.80,
    ):
        if max_memory_mb <= 0:
            raise ValueError("max_memory_mb must be positive")

        if not 0 < warning_threshold < 1:
            raise ValueError(
                "warning_threshold must be between 0 and 1"
            )

        self.max_memory_bytes = int(
            max_memory_mb * 1024 * 1024
        )
        self.warning_threshold = warning_threshold
        self._process = psutil.Process()

    def get_snapshot(self) -> MemorySnapshot:
        """Return current process memory usage."""

        used_bytes = self._process.memory_info().rss

        return MemorySnapshot(
            used_bytes=used_bytes,
            limit_bytes=self.max_memory_bytes,
        )

    def check_memory(self) -> MemorySnapshot:
        """Check whether process RSS exceeds the configured budget."""

        snapshot = self.get_snapshot()

        if snapshot.used_bytes > snapshot.limit_bytes:
            message = (
                "Memory budget exceeded: "
                f"{snapshot.used_mb:.2f} MB used, "
                f"limit is {snapshot.limit_mb:.2f} MB"
            )

            logger.error(message)
            raise MemoryLimitExceeded(message)

        if snapshot.usage_ratio >= self.warning_threshold:
            logger.warning(
                "Memory usage is high: %.1f%% of configured budget",
                snapshot.usage_ratio * 100,
            )

        return snapshot

    def is_within_limit(self) -> bool:
        """Return whether current process RSS is within the budget."""

        return (
            self.get_snapshot().used_bytes
            <= self.max_memory_bytes
        )
