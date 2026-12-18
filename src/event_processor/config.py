
import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AppConfig:
    """
    Central configuration for the event stream processor.

    Values can be supplied directly or loaded from environment variables.
    """

    # Input limits
    max_line_bytes: int = 64 * 1024

    # Duplicate detection
    max_dedup_entries: int = 100_000
    max_event_id_length: int = 128

    # Event-time processing
    allowed_lateness_seconds: int = 120

    # Session lifecycle
    inactivity_timeout_seconds: int = 1800
    max_session_lifetime_seconds: int = 86400

    # Aggregation limits
    max_active_sessions: int = 10_000
    max_event_types_per_session: int = 100
    max_events_per_session: int = 1_000_000

    # Memory monitoring
    max_memory_mb: float = 256.0
    memory_warning_threshold: float = 0.80

    def __post_init__(self):
        positive_integer_fields = {
            "max_line_bytes": self.max_line_bytes,
            "max_dedup_entries": self.max_dedup_entries,
            "max_event_id_length": self.max_event_id_length,
            "inactivity_timeout_seconds": self.inactivity_timeout_seconds,
            "max_session_lifetime_seconds": (
                self.max_session_lifetime_seconds
            ),
            "max_active_sessions": self.max_active_sessions,
            "max_event_types_per_session": (
                self.max_event_types_per_session
            ),
            "max_events_per_session": self.max_events_per_session,
        }

        for field_name, value in positive_integer_fields.items():
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{field_name} must be an integer")

            if value <= 0:
                raise ValueError(f"{field_name} must be positive")

        if (
            isinstance(self.allowed_lateness_seconds, bool)
            or not isinstance(self.allowed_lateness_seconds, int)
            or self.allowed_lateness_seconds < 0
        ):
            raise ValueError(
                "allowed_lateness_seconds must be a non-negative integer"
            )

        if self.max_memory_mb <= 0:
            raise ValueError("max_memory_mb must be positive")

        if not 0 < self.memory_warning_threshold < 1:
            raise ValueError(
                "memory_warning_threshold must be between 0 and 1"
            )

    @classmethod
    def from_env(cls) -> "AppConfig":
        """
        Load configuration from environment variables.

        If an environment variable is absent, use the default value.
        Invalid values raise ValueError rather than silently falling
        back to defaults.
        """

        converters = {
            "MAX_LINE_BYTES": int,
            "MAX_DEDUP_ENTRIES": int,
            "MAX_EVENT_ID_LENGTH": int,
            "ALLOWED_LATENESS_SECONDS": int,
            "INACTIVITY_TIMEOUT_SECONDS": int,
            "MAX_SESSION_LIFETIME_SECONDS": int,
            "MAX_ACTIVE_SESSIONS": int,
            "MAX_EVENT_TYPES_PER_SESSION": int,
            "MAX_EVENTS_PER_SESSION": int,
            "MAX_MEMORY_MB": float,
            "MEMORY_WARNING_THRESHOLD": float,
        }

        defaults = cls()
        values = {}

        for env_name, converter in converters.items():
            field_name = env_name.lower()

            # Convert environment naming to the dataclass field name.
            if env_name == "MAX_SESSION_LIFETIME_SECONDS":
                field_name = "max_session_lifetime_seconds"
            elif env_name == "MEMORY_WARNING_THRESHOLD":
                field_name = "memory_warning_threshold"

            raw_value = os.getenv(env_name)

            if raw_value is None:
                values[field_name] = getattr(defaults, field_name)
                continue

            try:
                values[field_name] = converter(raw_value)
            except ValueError as error:
                raise ValueError(
                    f"Invalid environment variable {env_name}: "
                    f"{raw_value!r}"
                ) from error

        return cls(**values)
