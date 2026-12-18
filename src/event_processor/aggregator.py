
from dataclasses import dataclass, field
from datetime import datetime

from event_processor.models import Event


class SessionCapacityError(Exception):
    """Raised when the active session limit is reached."""


class SessionLimitError(Exception):
    """Raised when a session exceeds its configured limits."""


@dataclass(slots=True)
class SessionState:
    """Compact aggregation state for one session."""

    session_id: str
    start_time: datetime
    end_time: datetime
    event_count: int = 0
    event_types: dict[str, int] = field(default_factory=dict)


class SessionAggregator:
    """
    Maintains bounded aggregation state for active sessions.

    Raw event payloads are not retained.
    """

    def __init__(
        self,
        max_active_sessions: int = 10_000,
        max_event_types_per_session: int = 100,
        max_events_per_session: int = 1_000_000,
    ):
        if max_active_sessions <= 0:
            raise ValueError("max_active_sessions must be positive")

        if max_event_types_per_session <= 0:
            raise ValueError(
                "max_event_types_per_session must be positive"
            )

        if max_events_per_session <= 0:
            raise ValueError(
                "max_events_per_session must be positive"
            )

        self.max_active_sessions = max_active_sessions
        self.max_event_types_per_session = (
            max_event_types_per_session
        )
        self.max_events_per_session = max_events_per_session

        self._sessions: dict[str, SessionState] = {}

    def add_event(self, event: Event) -> SessionState:
        """
        Add an event to its corresponding session.

        Events may arrive out of chronological order.
        Start and end times are maintained using min/max.
        """

        session = self._sessions.get(event.session_id)

        # Check active session capacity before creating state.
        if session is None:
            if len(self._sessions) >= self.max_active_sessions:
                raise SessionCapacityError(
                    "Maximum active session capacity reached"
                )

            session = SessionState(
                session_id=event.session_id,
                start_time=event.timestamp,
                end_time=event.timestamp,
            )

        # Validate limits before modifying session state.
        if session.event_count >= self.max_events_per_session:
            raise SessionLimitError(
                f"Event limit reached for session {event.session_id}"
            )

        is_new_type = event.event_type not in session.event_types

        if (
            is_new_type
            and len(session.event_types)
            >= self.max_event_types_per_session
        ):
            raise SessionLimitError(
                f"Event type limit reached for session {event.session_id}"
            )

        # Update event-time boundaries.
        new_start = min(session.start_time, event.timestamp)
        new_end = max(session.end_time, event.timestamp)

        # Update event statistics.
        session.event_count += 1

        session.event_types[event.event_type] = (
            session.event_types.get(event.event_type, 0) + 1
        )

        session.start_time = new_start
        session.end_time = new_end

        # Store newly created session after validation.
        if event.session_id not in self._sessions:
            self._sessions[event.session_id] = session

        return session

    def get_session(self, session_id: str) -> SessionState | None:
        """Return an active session, if present."""
        return self._sessions.get(session_id)

    def remove_session(self, session_id: str) -> SessionState | None:
        """Remove and return a session from active state."""
        return self._sessions.pop(session_id, None)

    @property
    def active_session_count(self) -> int:
        """Return the number of active sessions."""
        return len(self._sessions)

    def drain_sessions(self):
        """
        Remove and yield all active sessions one at a time.

        Used when the input stream ends so sessions without
        closing events can still be completed.
        """
        while self._sessions:
            session_id = next(iter(self._sessions))
            yield self._sessions.pop(session_id)
