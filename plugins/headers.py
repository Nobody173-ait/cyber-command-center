import urllib.request
from ccc_core import valid_http_url

PLUGIN_META = {
    "id": "headers",
    "name": "HTTP Headers",
    "category": "web",
    "version": "1.0.0",
    "description": "ตรวจสอบ HTTP status และ response headers ของเว็บไซต์",
    "requires": [],
    "params": [
        {"name": "target", "type": "str", "required": True, "label": "WEBSITE URL", "placeholder": "https://example.com", "help": "URL ของเว็บไซต์ (HTTP/HTTPS)"}
    ],
}


def run(params: dict) -> dict:
    url = valid_http_url(params["target"])
    req = urllib.request.Request(url, headers={"User-Agent": "CyberCommandCenter/2.0"})
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            return {"url": url, "status": r.status, "final_url": r.geturl(), "headers": dict(r.headers.items())}
    except Exception as e:
        return {"url": url, "error": str(e)}
