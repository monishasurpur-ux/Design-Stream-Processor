
import json
import logging
from pathlib import Path
from typing import Any, Iterable

logger = logging.getLogger(__name__)


class JSONLWriter:
    """Writes session summaries incrementally in JSONL format."""

    def __init__(self, output_path: str | Path):
        self.output_path = Path(output_path)
        self.output_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self._file = None
        self.records_written = 0

    def __enter__(self):
        self._file = self.output_path.open(
            "w",
            encoding="utf-8",
        )
        return self

    def write(self, summary: dict[str, Any]) -> None:
        if self._file is None:
            raise RuntimeError("Writer must be opened before writing")

        line = json.dumps(
            summary,
            ensure_ascii=False,
            separators=(",", ":"),
        )

        self._file.write(line + "\n")
        self.records_written += 1

    def write_many(
        self,
        summaries: Iterable[dict[str, Any]],
    ) -> None:
        for summary in summaries:
            self.write(summary)

    def close(self) -> None:
        if self._file is not None:
            self._file.close()
            self._file = None

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False
