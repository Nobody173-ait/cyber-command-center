import json
import urllib.parse
import urllib.request
from ccc_core import valid_host

PLUGIN_META = {
    "id": "dns_records",
    "name": "Deep DNS Records (A/MX/TXT/NS)",
    "category": "network",
    "version": "1.0.0",
    "description": "ตรวจสอบ DNS Records เชิงลึก (A, AAAA, MX, TXT, NS, CNAME) ผ่าน DoH ใช้ได้ทุกแพลตฟอร์มรวมถึง Termux",
    "requires": [],
    "params": [
        {"name": "target", "type": "str", "required": True, "label": "DOMAIN", "placeholder": "example.com", "help": "ชื่อโดเมนที่ต้องการตรวจสอบ เช่น example.com"},
        {"name": "types", "type": "list", "required": False, "default": ["A", "AAAA", "MX", "TXT", "NS"], "label": "RECORD TYPES", "placeholder": "A,MX,TXT,NS", "help": "ชนิด DNS record คั่นด้วยจุลภาค"}
    ],
}


def run(params: dict) -> dict:
    domain = valid_host(params["target"])
    rtypes = params.get("types") or ["A", "AAAA", "MX", "TXT", "NS"]
    results = {}
    for rtype in rtypes[:8]:
        rt = str(rtype).upper().strip()
        url = f"https://dns.google/resolve?name={urllib.parse.quote(domain)}&type={urllib.parse.quote(rt)}"
        req = urllib.request.Request(url, headers={"User-Agent": "CyberCommandCenter/2.4"})
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                answers = [a.get("data") for a in data.get("Answer", []) if a.get("data")]
                results[rt] = answers
        except Exception as e:
            results[rt] = {"error": str(e)}
    return {"domain": domain, "records": results}
