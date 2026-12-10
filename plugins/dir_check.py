import urllib.error
import urllib.parse
import urllib.request
from ccc_core import valid_http_url

PLUGIN_META = {
    "id": "dir_check",
    "name": "Common Web Path Check",
    "category": "web",
    "version": "1.0.0",
    "description": "ตรวจสอบ path มาตรฐานบนเว็บ (เช่น /robots.txt, /.well-known/security.txt, /sitemap.xml)",
    "requires": [],
    "params": [
        {"name": "target", "type": "str", "required": True, "label": "BASE URL", "placeholder": "https://example.com", "help": "Base URL ของเว็บไซต์เป้าหมาย"},
        {"name": "paths", "type": "list", "required": False, "default": ["/robots.txt", "/.well-known/security.txt", "/sitemap.xml", "/health", "/login"], "label": "PATHS (comma separated)", "placeholder": "/robots.txt,/sitemap.xml,/login", "help": "รายการ path คั่นด้วยจุลภาค (สูงสุด 25)"}
    ],
}


def run(params: dict) -> dict:
    base = valid_http_url(params["target"]).rstrip("/")
    paths = params.get("paths") or ["/robots.txt", "/.well-known/security.txt", "/sitemap.xml", "/health", "/login"]
    if len(paths) > 25:
        raise ValueError("ตรวจสอบได้ไม่เกิน 25 paths ต่อครั้ง")

    results = []
    for p in paths:
        clean_p = p if str(p).startswith("/") else f"/{p}"
        url = base + clean_p
        req = urllib.request.Request(url, headers={"User-Agent": "CyberCommandCenter/2.0"})
        try:
            with urllib.request.urlopen(req, timeout=6) as resp:
                results.append({"path": clean_p, "status": resp.status, "found": True})
        except urllib.error.HTTPError as he:
            results.append({"path": clean_p, "status": he.code, "found": he.code in (200, 301, 302, 401, 403)})
        except Exception as e:
            results.append({"path": clean_p, "error": str(e), "found": False})

    return {"base_url": base, "results": results}
