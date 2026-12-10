import os
from ccc_core import valid_host, run_cmd

PLUGIN_META = {
    "id": "ping",
    "name": "Ping Test",
    "category": "network",
    "version": "1.0.0",
    "description": "ทดสอบการเชื่อมต่อและ latency ไปยัง host",
    "requires": [],
    "params": [
        {"name": "target", "type": "str", "required": True, "label": "HOSTNAME / IP", "placeholder": "example.com", "help": "Hostname หรือ IP เป้าหมาย"},
        {"name": "count", "type": "int", "required": False, "default": 4, "label": "COUNT", "placeholder": "4", "help": "จำนวนครั้งที่ ping"}
    ],
}


def run(params: dict) -> dict:
    host = valid_host(params["target"])
    count = max(1, min(int(params.get("count", 4)), 10))
    args = ["ping", "-n", str(count), host] if os.name == "nt" else ["ping", "-c", str(count), "-W", "2", host]
    return {"target": host, **run_cmd(args, timeout=15)}
