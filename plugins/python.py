import platform
import sys
from ccc_core import run_cmd

PLUGIN_META = {
    "id": "python",
    "name": "Python Environment",
    "category": "system",
    "version": "1.0.0",
    "description": "ดูเวอร์ชัน Python, executable และ pip",
    "requires": [],
    "params": [],
}


def run(_params: dict) -> dict:
    return {
        "version": sys.version,
        "executable": sys.executable,
        "platform": platform.platform(),
        "pip": run_cmd([sys.executable, "-m", "pip", "--version"]),
    }
