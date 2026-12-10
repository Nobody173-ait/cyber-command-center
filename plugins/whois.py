import shutil
from ccc_core import valid_host, run_cmd

PLUGIN_META = {
    "id": "whois",
    "name": "WHOIS Lookup",
    "category": "network",
    "version": "1.0.0",
    "description": "ดูข้อมูลการจดทะเบียนโดเมน (ต้องติดตั้ง whois command)",
    "requires": [],
    "params": [
        {"name": "target", "type": "str", "required": True, "label": "DOMAIN", "placeholder": "example.com", "help": "ชื่อโดเมนที่ต้องการตรวจสอบ"}
    ],
}


def run(params: dict) -> dict:
    host = valid_host(params["target"])
    tool = shutil.which("whois")
    if not tool:
        return {"error": "ไม่พบคำสั่ง whois กรุณาติดตั้ง whois ในระบบ"}
    return {"target": host, **run_cmd([tool, host], timeout=20)}
