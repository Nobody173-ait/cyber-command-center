import urllib.parse
import urllib.request
from ccc_core import valid_http_url

PLUGIN_META = {
    "id": "http_post_test",
    "name": "HTTP POST Form Tester",
    "category": "lab",
    "version": "1.0.0",
    "description": "ทดสอบส่งค่า POST form ไปยัง Lab/Endpoint ที่ได้รับอนุญาต (เช่น ทดสอบรหัสผ่านตัวอย่าง)",
    "requires": [],
    "params": [
        {"name": "target", "type": "str", "required": True, "label": "TARGET URL", "placeholder": "http://127.0.0.1:5000", "help": "URL ของ endpoint ที่รับ POST"},
        {"name": "field", "type": "str", "required": False, "default": "password", "label": "FORM FIELD", "placeholder": "password", "help": "ชื่อ field ที่ต้องการส่งค่า"},
        {"name": "values", "type": "list", "required": False, "default": ["0000", "1234", "admin"], "label": "VALUES (comma separated)", "placeholder": "0000,1234,admin", "help": "รายการค่าที่ต้องการทดสอบคั่นด้วยจุลภาค"},
        {"name": "match", "type": "str", "required": False, "default": "สำเร็จ", "label": "SUCCESS KEYWORD", "placeholder": "สำเร็จ", "help": "คำที่บ่งชี้ว่าสำเร็จใน response"}
    ],
}


def run(params: dict) -> dict:
    url = valid_http_url(params["target"])
    field = params.get("field") or "password"
    values = params.get("values") or ["0000", "1234", "admin"]
    if len(values) > 50:
        raise ValueError("จำกัดค่าทดสอบไม่เกิน 50 รายการต่อครั้ง")
    match_kw = params.get("match") or "สำเร็จ"

    attempts = []
    matched = []
    for val in values:
        data = urllib.parse.urlencode({field: str(val)}).encode("utf-8")
        req = urllib.request.Request(url, data=data, method="POST", headers={"User-Agent": "CyberCommandCenter/2.0"})
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                text = resp.read().decode("utf-8", errors="replace")
                hit = match_kw in text
                attempts.append({"value": val, "status": resp.status, "matched": hit})
                if hit:
                    matched.append(val)
        except Exception as e:
            attempts.append({"value": val, "error": str(e)})

    return {
        "url": url,
        "field": field,
        "match_keyword": match_kw,
        "matched_values": matched,
        "attempts": attempts,
    }
