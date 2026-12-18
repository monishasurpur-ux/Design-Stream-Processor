
from datetime import datetime, timezone
from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)


class Event(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    event_id: str = Field(min_length=1, max_length=128)
    session_id: str = Field(min_length=1, max_length=128)
    timestamp: datetime
    event_type: str = Field(min_length=1, max_length=100)
    payload: dict[str, Any]

    @field_validator(
        "event_id",
        "session_id",
        "event_type"
    )
    @classmethod
    def validate_non_empty_strings(cls, value: str) -> str:

        if not value.strip():
            raise ValueError("Field cannot contain only whitespace")

        return value

    @field_validator("timestamp", mode="before")
    @classmethod
    def parse_timestamp(cls, value):

        if isinstance(value, str):
            try:
                value = datetime.fromisoformat(
                    value.replace("Z", "+00:00")
                )
            except ValueError as error:
                raise ValueError("Invalid ISO 8601 timestamp") from error

        if not isinstance(value, datetime):
            raise ValueError("Timestamp must be a datetime or ISO 8601 string")

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Timestamp must include a timezone")

        return value.astimezone(timezone.utc)
