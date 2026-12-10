import socket
from concurrent.futures import ThreadPoolExecutor
from ccc_core import valid_host

PLUGIN_META = {
    "id": "ports",
    "name": "Common Port Check",
    "category": "network",
    "version": "1.0.0",
    "description": "ตรวจสอบพอร์ตมาตรฐานที่เลือกไว้บนระบบที่ได้รับอนุญาต (สูงสุด 30 พอร์ต)",
    "requires": [],
    "params": [
        {"name": "target", "type": "str", "required": True, "label": "HOSTNAME / IP", "placeholder": "example.com", "help": "Hostname หรือ IP เป้าหมาย"},
        {"name": "ports", "type": "list", "required": False, "default": [22, 53, 80, 443, 445, 3306, 3389, 5432, 8080, 8443], "label": "PORTS (comma separated)", "placeholder": "22,80,443,8080", "help": "รายการพอร์ตคั่นด้วยเครื่องหมายจุลภาค"}
    ],
}


def run(params: dict) -> dict:
    host = valid_host(params["target"])
    ports = params.get("ports") or [22, 53, 80, 443, 445, 3306, 3389, 5432, 8080, 8443]
    if not isinstance(ports, list) or len(ports) > 30:
        raise ValueError("เลือกพอร์ตได้ไม่เกิน 30 รายการ")
    clean = []
    for p in ports:
        n = int(p)
        if not 1 <= n <= 65535:
            raise ValueError("Port ต้องอยู่ระหว่าง 1-65535")
        clean.append(n)

    def check(port: int) -> dict:
        try:
            with socket.create_connection((host, port), timeout=1.2):
                return {"port": port, "state": "open"}
        except (TimeoutError, OSError):
            return {"port": port, "state": "closed_or_filtered"}

    with ThreadPoolExecutor(max_workers=10) as pool:
        rows = list(pool.map(check, clean))
    return {
        "host": host,
        "results": rows,
        "note": "ตรวจเฉพาะพอร์ตที่ระบุแบบจำกัดจำนวน; ใช้กับระบบที่ได้รับอนุญาตเท่านั้น",
    }
