import socket
from ccc_core import valid_host

PLUGIN_META = {
    "id": "dns",
    "name": "DNS Lookup",
    "category": "network",
    "version": "1.0.0",
    "description": "ค้นหา IP address จากชื่อโดเมน (DNS resolution)",
    "requires": [],
    "params": [
        {"name": "target", "type": "str", "required": True, "label": "HOSTNAME / IP", "placeholder": "example.com", "help": "Hostname หรือ domain ที่ต้องการค้นหา"}
    ],
}


def run(params: dict) -> dict:
    host = valid_host(params["target"])
    rows = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    ips = sorted({r[4][0] for r in rows})
    return {"target": host, "addresses": ips}
