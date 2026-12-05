def handle(request: dict) -> dict:
    return {"ok": True, "user": request["user"]}
