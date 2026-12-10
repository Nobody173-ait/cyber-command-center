import socket
import ssl
from ccc_core import valid_host

PLUGIN_META = {
    "id": "tls",
    "name": "TLS Certificate",
    "category": "web",
    "version": "1.0.0",
    "description": "ตรวจสอบใบรับรอง TLS/SSL, issuer และวันหมดอายุ",
    "requires": [],
    "params": [
        {"name": "target", "type": "str", "required": True, "label": "HOSTNAME", "placeholder": "example.com", "help": "Hostname ที่เปิด TLS พอร์ต 443"}
    ],
}


def run(params: dict) -> dict:
    host = valid_host(params["target"])
    ctx = ssl.create_default_context()
    with socket.create_connection((host, 443), timeout=8) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as s:
            cert = s.getpeercert()
            return {
                "host": host,
                "tls_version": s.version(),
                "cipher": s.cipher(),
                "certificate_subject": cert.get("subject"),
                "issuer": cert.get("issuer"),
                "not_before": cert.get("notBefore"),
                "not_after": cert.get("notAfter"),
                "subject_alt_names": cert.get("subjectAltName", [])[:30],
            }
