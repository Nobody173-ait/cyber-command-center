import urllib.parse
import urllib.request
from ccc_core import valid_http_url

PLUGIN_META = {
    "id": "xss_probe",
    "name": "Reflected XSS Probe",
    "category": "lab",
    "version": "1.0.0",
    "description": "ทดสอบการสะท้อนค่า (Reflected XSS) ของพารามิเตอร์บนเว็บ/Lab ที่ได้รับอนุญาต",
    "requires": [],
    "params": [
        {"name": "target", "type": "str", "required": True, "label": "TARGET URL", "placeholder": "http://127.0.0.1:5000", "help": "URL เป้าหมาย (เช่น Lab บน localhost)"},
        {"name": "param", "type": "str", "required": False, "default": "q", "label": "QUERY PARAM", "placeholder": "q", "help": "ชื่อ query parameter ที่ต้องการทดสอบ"},
        {"name": "payload", "type": "str", "required": False, "default": "<script>alert(1)</script>", "label": "TEST PAYLOAD", "placeholder": "<script>alert(1)</script>", "help": "Payload สำหรับทดสอบการสะท้อนค่า"}
    ],
}


def run(params: dict) -> dict:
    base_url = valid_http_url(params["target"])
    param = params.get("param") or "q"
    payload = params.get("payload") or "<script>alert(1)</script>"

    parsed = urllib.parse.urlsplit(base_url)
    query = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
    query[param] = [payload]
    new_query = urllib.parse.urlencode(query, doseq=True)
    test_url = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, new_query, parsed.fragment))

    req = urllib.request.Request(test_url, headers={"User-Agent": "CyberCommandCenter/2.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            reflected = payload in body
            return {
                "url": test_url,
                "status": resp.status,
                "param": param,
                "payload": payload,
                "reflected": reflected,
                "finding": "พบการสะท้อน payload โดยไม่ถูก escape (อาจมีช่องโหว่ Reflected XSS)" if reflected else "ไม่พบการสะท้อน payload แบบตรงตัว",
                "snippet": body[:500],
            }
    except Exception as e:
        return {"url": test_url, "error": str(e)}
