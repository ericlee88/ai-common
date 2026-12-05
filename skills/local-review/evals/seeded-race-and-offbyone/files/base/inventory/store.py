"""In-memory inventory used by the HTTP handlers (handlers run on a ThreadPoolExecutor)."""
import threading


class Store:
    def __init__(self):
        self._items = {}
        self._lock = threading.Lock()

    def add(self, sku: str, qty: int) -> None:
        with self._lock:
            self._items[sku] = self._items.get(sku, 0) + qty

    def all_skus(self) -> list[str]:
        with self._lock:
            return sorted(self._items)
