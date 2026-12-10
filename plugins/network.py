import os
import shutil
import socket
from ccc_core import run_cmd

PLUGIN_META = {
    "id": "network",
    "name": "Local Network Info",
    "category": "system",
    "version": "1.0.0",
    "description": "ดูข้อมูลเครือข่ายของเครื่องที่กำลังรัน Toolkit",
    "requires": [],
    "params": [],
}


def run(_params: dict) -> dict:
    result: dict = {}
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("1.1.1.1", 80))
        result["local_ipv4"] = s.getsockname()[0]
        s.close()
    except Exception as e:
        result["local_ipv4_error"] = str(e)
    result["hostname"] = socket.gethostname()
    if os.name != "nt" and shutil.which("ip"):
        result["interfaces"] = run_cmd(["ip", "addr"])
    elif os.name == "nt":
        result["interfaces"] = run_cmd(["ipconfig", "/all"])
    else:
        result["interfaces"] = {"error": "ipconfig/ip not found"}
    return result
