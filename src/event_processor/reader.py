
import logging
from pathlib import Path
from collections.abc import Iterable, Iterator

logger = logging.getLogger(__name__)


def read_jsonl(
    file_path: str | Path,
    max_line_bytes: int = 64 * 1024,
) -> Iterator[str]:
    """
    Read a JSONL file one line at a time.

    Skips empty lines, oversized lines, and invalid UTF-8.
    Supports Windows and Linux line endings.
    """

    if max_line_bytes <= 0:
        raise ValueError("max_line_bytes must be positive")

    path = Path(file_path)

    with path.open("rb") as file:
        line_number = 0

        while True:
            line = file.readline(max_line_bytes + 1)

            if not line:
                break

            line_number += 1

            # Handle oversized lines, including lines without a newline.
            if len(line) > max_line_bytes:
                logger.warning(
                    "Skipping oversized line: %d",
                    line_number,
                )

                # Consume the remainder of this oversized line.
                if not line.endswith(b"\n"):
                    while True:
                        remaining = file.readline(8192)
                        if not remaining or remaining.endswith(b"\n"):
                            break

                continue

            # Remove only line-ending characters.
            line = line.rstrip(b"\r\n")

            if not line.strip():
                continue

            try:
                decoded_line = line.decode("utf-8")
            except UnicodeDecodeError:
                logger.warning(
                    "Skipping invalid UTF-8 line: %d",
                    line_number,
                )
                continue

            yield decoded_line


def read_from_iterable(
    events: Iterable[str],
) -> Iterator[str]:
    """
    Read event strings from an iterable or generator.
    """

    for event in events:
        if not isinstance(event, str):
            logger.warning("Skipping non-string event")
            continue

        yield event
