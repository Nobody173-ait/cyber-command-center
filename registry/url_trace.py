import urllib.error
import urllib.request
from ccc_core import valid_http_url

PLUGIN_META = {
    "id": "url_trace",
    "name": "HTTP Redirect Tracer",
    "category": "web",
    "version": "1.0.0",
    "description": "แกะรอยเส้นทาง HTTP Redirect (301/302/307) ทีละขั้นจนถึง URL ปลายทาง",
    "requires": [],
    "params": [
        {"name": "target", "type": "str", "required": True, "label": "URL", "placeholder": "http://example.com", "help": "URL เริ่มต้นที่ต้องการแกะรอย redirect"}
    ],
}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def run(params: dict) -> dict:
    cur = valid_http_url(params["target"])
    opener = urllib.request.build_opener(_NoRedirect)
    hops = []
    for step in range(1, 11):
        req = urllib.request.Request(cur, headers={"User-Agent": "CyberCommandCenter/2.4"})
        try:
            with opener.open(req, timeout=8) as resp:
                hops.append({"hop": step, "url": cur, "status": resp.status})
                break
        except urllib.error.HTTPError as he:
            loc = he.headers.get("Location")
            hops.append({"hop": step, "url": cur, "status": he.code, "location": loc})
            if he.code in (301, 302, 303, 307, 308) and loc:
                cur = urllib.parse.urljoin(cur, loc) if "urllib.parse" in globals() else loc
                if not cur.startswith(("http://", "https://")):
                    from urllib.parse import urljoin
                    cur = urljoin(hops[-1]["url"], loc)
                continue
            break
    return {"hops": hops, "final_url": hops[-1]["url"] if hops else cur}
