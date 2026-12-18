
import heapq
from datetime import datetime, timedelta, timezone
from itertools import count
from typing import Any

from event_processor.aggregator import SessionAggregator, SessionState


class SessionManager:
    """
    Completes sessions using event-time inactivity and maximum-lifetime
    deadlines.

    A deadline is triggered only when the watermark moves strictly
    beyond it. This matches the watermark policy that accepts events
    exactly at the watermark.
    """

    def __init__(
        self,
        aggregator: SessionAggregator,
        inactivity_timeout_seconds: int = 1800,
        max_lifetime_seconds: int = 86400,
    ):
        if inactivity_timeout_seconds <= 0:
            raise ValueError("Inactivity timeout must be positive")

        if max_lifetime_seconds <= 0:
            raise ValueError("Maximum lifetime must be positive")

        self.aggregator = aggregator
        self.inactivity_timeout = timedelta(
            seconds=inactivity_timeout_seconds
        )
        self.max_lifetime = timedelta(
            seconds=max_lifetime_seconds
        )

        # Entries: (deadline, sequence, session_id, version, reason)
        self._deadlines: list[tuple] = []
        self._versions: dict[str, int] = {}
        self._sequence = count()

    def record_event(self, session: SessionState) -> None:
        """Update the deadlines after an event is added to a session."""

        version = self._versions.get(session.session_id, 0) + 1
        self._versions[session.session_id] = version

        inactivity_deadline = (
            session.end_time + self.inactivity_timeout
        )
        lifetime_deadline = (
            session.start_time + self.max_lifetime
        )

        heapq.heappush(
            self._deadlines,
            (
                inactivity_deadline,
                next(self._sequence),
                session.session_id,
                version,
                "inactivity_timeout",
            ),
        )

        heapq.heappush(
            self._deadlines,
            (
                lifetime_deadline,
                next(self._sequence),
                session.session_id,
                version,
                "maximum_lifetime",
            ),
        )

        self._compact_if_needed()

    def expire_due_sessions(
        self,
        watermark: datetime,
    ) -> list[dict[str, Any]]:
        """
        Complete sessions whose deadlines are strictly behind
        the event-time watermark.
        """

        watermark = self._normalize_timestamp(watermark)
        completed = []

        while (
            self._deadlines
            and self._deadlines[0][0] < watermark
        ):
            (
                deadline,
                _,
                session_id,
                version,
                reason,
            ) = heapq.heappop(self._deadlines)

            # Ignore outdated deadline entries.
            if self._versions.get(session_id) != version:
                continue

            session = self.aggregator.remove_session(session_id)

            if session is None:
                self._versions.pop(session_id, None)
                continue

            self._versions.pop(session_id, None)
            completed.append(self._make_summary(session, reason))

        self._compact_if_needed()
        return completed

    def flush_all(self) -> list[dict[str, Any]]:
        """
        Complete every remaining session when the input stream ends.
        """

        completed = []

        for session in self.aggregator.drain_sessions():
            self._versions.pop(session.session_id, None)
            completed.append(
                self._make_summary(session, "end_of_input")
            )

        self._deadlines.clear()
        return completed

    def _compact_if_needed(self) -> None:
        """
        Rebuild the heap when outdated entries become excessive.

        At most two current deadlines are needed per active session.
        """

        active_count = self.aggregator.active_session_count
        threshold = max(2, 2 * active_count)

        if len(self._deadlines) <= threshold:
            return

        rebuilt = []

        for session_id, version in self._versions.items():
            session = self.aggregator.get_session(session_id)

            if session is None:
                continue

            rebuilt.append(
                (
                    session.end_time + self.inactivity_timeout,
                    next(self._sequence),
                    session_id,
                    version,
                    "inactivity_timeout",
                )
            )

            rebuilt.append(
                (
                    session.start_time + self.max_lifetime,
                    next(self._sequence),
                    session_id,
                    version,
                    "maximum_lifetime",
                )
            )

        heapq.heapify(rebuilt)
        self._deadlines = rebuilt

    @staticmethod
    def _normalize_timestamp(timestamp: datetime) -> datetime:
        if not isinstance(timestamp, datetime):
            raise TypeError("Watermark must be a datetime")

        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError("Watermark must include a timezone")

        return timestamp.astimezone(timezone.utc)

    @staticmethod
    def _make_summary(
        session: SessionState,
        completion_reason: str,
    ) -> dict[str, Any]:
        """Convert compact session state into a JSON-friendly summary."""

        return {
            "session_id": session.session_id,
            "start_time": session.start_time.isoformat(),
            "end_time": session.end_time.isoformat(),
            "event_count": session.event_count,
            "event_types": dict(sorted(session.event_types.items())),
            "completion_reason": completion_reason,
        }
