import urllib.request
from ccc_core import valid_http_url

PLUGIN_META = {
    "id": "sec_headers",
    "name": "Security Headers Audit",
    "category": "web",
    "version": "1.0.0",
    "description": "ตรวจสอบ HTTP Security Headers ที่สำคัญของเว็บไซต์ (HSTS, CSP, X-Frame-Options ฯลฯ)",
    "requires": [],
    "params": [
        {"name": "target", "type": "str", "required": True, "label": "WEBSITE URL", "placeholder": "https://example.com", "help": "URL ของเว็บไซต์ที่ต้องการตรวจสอบ"}
    ],
}

RECOMMENDED = [
    "Strict-Transport-Security",
    "Content-Security-Policy",
    "X-Frame-Options",
    "X-Content-Type-Options",
    "Referrer-Policy",
    "Permissions-Policy",
]


def run(params: dict) -> dict:
    url = valid_http_url(params["target"])
    req = urllib.request.Request(url, headers={"User-Agent": "CyberCommandCenter/2.0"})
    with urllib.request.urlopen(req, timeout=12) as resp:
        headers = {k.lower(): v for k, v in resp.headers.items()}
        present = {}
        missing = []
        for h in RECOMMENDED:
            val = headers.get(h.lower())
            if val:
                present[h] = val
            else:
                missing.append(h)
        score = f"{len(present)}/{len(RECOMMENDED)}"
        return {"url": resp.geturl(), "status": resp.status, "score": score, "present": present, "missing": missing}
