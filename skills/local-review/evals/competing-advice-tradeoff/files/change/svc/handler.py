from svc.config import load_config


def handle(request: dict) -> dict:
    """Called for every API request (~2k requests/s at peak)."""
    cfg = load_config()
    if request["user"] in cfg["banned_users"]:
        return {"ok": False, "error": "banned"}
    return {"ok": True, "user": request["user"], "limit": cfg["rate_limit"]}
