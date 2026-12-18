
from datetime import datetime, timedelta, timezone


class EventTimeWatermark:
    """
    Tracks maximum observed event time and calculates
    a monotonically increasing event-time watermark.
    """

    def __init__(self, allowed_lateness_seconds: int = 120):
        if allowed_lateness_seconds < 0:
            raise ValueError(
                "Allowed lateness cannot be negative"
            )

        self.allowed_lateness = timedelta(
            seconds=allowed_lateness_seconds
        )

        self.max_event_time: datetime | None = None
        self._watermark: datetime | None = None

    @staticmethod
    def _normalize_timestamp(timestamp: datetime) -> datetime:
        """Validate and normalize timestamps to UTC."""

        if not isinstance(timestamp, datetime):
            raise TypeError("timestamp must be a datetime")

        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError("Timestamp must include a timezone")

        return timestamp.astimezone(timezone.utc)

    def observe(self, timestamp: datetime) -> bool:
        """
        Observe an incoming event timestamp.

        Returns:
            True: Event is too late and should be rejected.
            False: Event is accepted.
        """

        timestamp = self._normalize_timestamp(timestamp)

        # Check against the watermark BEFORE advancing it.
        if self._watermark is not None:
            if timestamp < self._watermark:
                return True

        # Update maximum observed event time.
        if (
            self.max_event_time is None
            or timestamp > self.max_event_time
        ):
            self.max_event_time = timestamp

        # Calculate the candidate watermark.
        candidate = (
            self.max_event_time - self.allowed_lateness
        )

        # Watermark must never move backwards.
        if (
            self._watermark is None
            or candidate > self._watermark
        ):
            self._watermark = candidate

        return False

    @property
    def watermark(self) -> datetime | None:
        """Return the current watermark."""
        return self._watermark

    def is_late(self, timestamp: datetime) -> bool:
        """Check lateness without modifying watermark state."""

        timestamp = self._normalize_timestamp(timestamp)

        if self._watermark is None:
            return False

        return timestamp < self._watermark
