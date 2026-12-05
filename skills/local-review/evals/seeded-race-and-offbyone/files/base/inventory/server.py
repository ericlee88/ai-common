from concurrent.futures import ThreadPoolExecutor

from inventory.store import Store

STORE = Store()
POOL = ThreadPoolExecutor(max_workers=16)


def handle_add(sku: str, qty: int):
    return POOL.submit(STORE.add, sku, qty)
