import urllib.parse
import urllib.request
from ccc_core import valid_http_url

PLUGIN_META = {
    "id": "sqli_probe",
    "name": "SQLi Error Probe",
    "category": "lab",
    "version": "1.0.0",
    "description": "ตรวจสอบเบื้องต้นว่าพารามิเตอร์แสดง SQL error signature บนเว็บ/Lab ที่ได้รับอนุญาตหรือไม่",
    "requires": [],
    "params": [
        {"name": "target", "type": "str", "required": True, "label": "TARGET URL", "placeholder": "http://127.0.0.1:5000/login", "help": "URL เป้าหมาย"},
        {"name": "param", "type": "str", "required": False, "default": "user", "label": "QUERY PARAM", "placeholder": "user", "help": "ชื่อ parameter ที่ต้องการทดสอบ"}
    ],
}

SQL_ERRORS = (
    "sql syntax",
    "sqlite",
    "operationalerror",
    "mysql",
    "postgresql",
    "ora-",
    "unclosed quotation mark",
    "syntax error",
)


def run(params: dict) -> dict:
    base_url = valid_http_url(params["target"])
    param = params.get("param") or "user"
    payloads = ["'", "' OR '1'='1", "\" OR \"1\"=\"1"]
    parsed = urllib.parse.urlsplit(base_url)

    findings = []
    for payload in payloads:
        query = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
        query[param] = [payload]
        test_url = urllib.parse.urlunsplit(
            (parsed.scheme, parsed.netloc, parsed.path, urllib.parse.urlencode(query, doseq=True), parsed.fragment)
        )
        req = urllib.request.Request(test_url, headers={"User-Agent": "CyberCommandCenter/2.0"})
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                body = resp.read().decode("utf-8", errors="replace").lower()
                hits = [sig for sig in SQL_ERRORS if sig in body]
                findings.append({"payload": payload, "status": resp.status, "error_signatures": hits})
        except urllib.error.HTTPError as he:
            body = he.read().decode("utf-8", errors="replace").lower()
            hits = [sig for sig in SQL_ERRORS if sig in body]
            findings.append({"payload": payload, "status": he.code, "error_signatures": hits})
        except Exception as e:
            findings.append({"payload": payload, "error": str(e)})

    return {"url": base_url, "param": param, "checks": findings}
