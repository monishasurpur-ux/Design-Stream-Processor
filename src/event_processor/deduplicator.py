
from collections import OrderedDict


class BoundedDeduplicator:
    """
    Bounded LRU-style event ID duplicate detector.

    Stores only a configurable number of event IDs.
    """

    def __init__(
        self,
        max_entries: int = 100_000,
        max_event_id_length: int = 128
    ):
        if max_entries <= 0:
            raise ValueError("max_entries must be positive")

        if max_event_id_length <= 0:
            raise ValueError("max_event_id_length must be positive")

        self.max_entries = max_entries
        self.max_event_id_length = max_event_id_length

        self._cache: OrderedDict[str, None] = OrderedDict()

    def is_duplicate(self, event_id: str) -> bool:
        """
        Check whether an event ID has already been seen.

        Returns:
            True: Duplicate event.
            False: New event, now recorded in the cache.
        """

        if not isinstance(event_id, str):
            raise TypeError("event_id must be a string")

        if not event_id or len(event_id) > self.max_event_id_length:
            raise ValueError("Invalid event_id length")

        if event_id in self._cache:
            # Mark the duplicate as recently accessed.
            self._cache.move_to_end(event_id)
            return True

        # Record the new event.
        self._cache[event_id] = None

        # Evict the least recently used entry.
        if len(self._cache) > self.max_entries:
            self._cache.popitem(last=False)

        return False

    @property
    def current_size(self) -> int:
        """Return the current number of cached event IDs."""
        return len(self._cache)

    def clear(self) -> None:
        """Clear all cached event IDs."""
        self._cache.clear()
