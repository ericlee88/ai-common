from concurrent.futures import ThreadPoolExecutor

from inventory.store import Store

STORE = Store()
POOL = ThreadPoolExecutor(max_workers=16)


def handle_add(sku: str, qty: int):
    return POOL.submit(STORE.add, sku, qty)


def handle_reserve(sku: str, qty: int):
    return POOL.submit(STORE.reserve, sku, qty)


def handle_list(page: int = 1):
    """GET /skus?page=N (pages start at 1)."""
    return STORE.page(page)
