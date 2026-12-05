"""Service configuration.

Operators edit config.json in place and the change must take effect on the
next request without a restart (hot reload); see docs/ops.md.
"""
import json
from pathlib import Path

CONFIG_PATH = Path(__file__).with_name("config.json")


def load_config() -> dict:
    return json.loads(CONFIG_PATH.read_text())
