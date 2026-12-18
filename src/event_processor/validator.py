
import json
import logging

from pydantic import ValidationError

from event_processor.models import Event

logger = logging.getLogger(__name__)


def validate_event(
    raw_event: str,
    max_line_bytes: int = 64 * 1024,
) -> Event | None:
    """Validate one JSON event while enforcing its input size limit."""

    if not isinstance(raw_event, str):
        logger.warning("Input event must be a string")
        return None

    if max_line_bytes <= 0:
        raise ValueError("max_line_bytes must be positive")

    # Fast rejection before encoding potentially large strings.
    if len(raw_event) > max_line_bytes:
        logger.warning("Event exceeds maximum input size")
        return None

    try:
        if len(raw_event.encode("utf-8")) > max_line_bytes:
            logger.warning("Event exceeds maximum input size")
            return None

        data = json.loads(raw_event)

        if not isinstance(data, dict):
            raise ValueError("Event must be a JSON object")

        return Event.model_validate(data)

    except (
        json.JSONDecodeError,
        ValidationError,
        ValueError,
        UnicodeEncodeError,
    ) as error:
        logger.warning("Invalid event: %s", error)
        return None
