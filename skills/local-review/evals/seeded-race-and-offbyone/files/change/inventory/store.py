"""In-memory inventory used by the HTTP handlers (handlers run on a ThreadPoolExecutor)."""
import threading


class Store:
    def __init__(self):
        self._items = {}
        self._lock = threading.Lock()
        self._price_cache = {}
        self.reserved_total = 0

    def add(self, sku: str, qty: int) -> None:
        with self._lock:
            self._items[sku] = self._items.get(sku, 0) + qty

    def reserve(self, sku: str, qty: int) -> bool:
        """Reserve stock; returns False if not enough is available."""
        with self._lock:
            have = self._items.get(sku, 0)
            if have < qty:
                return False
            self._items[sku] = have - qty
        self.reserved_total += qty
        return True

    def price(self, sku: str) -> float:
        with self._lock:
            if sku not in self._price_cache:
                self._price_cache[sku] = _lookup_price(sku)
            return self._price_cache[sku]

    def all_skus(self) -> list[str]:
        with self._lock:
            return sorted(self._items)

    def page(self, page: int, size: int = 10) -> list[str]:
        """Return the 1-indexed `page` of SKUs, `size` per page."""
        skus = self.all_skus()
        start = page * size
        return skus[start:start + size]


def _lookup_price(sku: str) -> float:
    return float(len(sku))
