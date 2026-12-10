import re
from pathlib import Path

PLUGIN_META = {
    "id": "log_grep",
    "name": "Security Log Analyzer",
    "category": "system",
    "version": "1.0.0",
    "description": "สแกนไฟล์ Log ในเครื่องเพื่อค้นหาเหตุการณ์ผิดปกติ (401/403/500, Failed password, SQL/XSS pattern)",
    "requires": [],
    "params": [
        {"name": "target", "type": "str", "required": True, "label": "LOG FILE PATH", "placeholder": "/var/log/auth.log", "help": "Path ของไฟล์ log ในเครื่อง (จำกัด 20 MB)"}
    ],
}

PATTERNS = {
    "auth_failure": re.compile(r"failed password|invalid user|authentication failure|401\s|403\s", re.I),
    "server_error": re.compile(r"\s500\s|\s502\s|\s503\s|exception|traceback", re.I),
    "sqli_xss_probe": re.compile(r"union\s+select|<script>|alert\(|or\s+1=1", re.I),
}


def run(params: dict) -> dict:
    p = Path(params["target"]).expanduser().resolve()
    if not p.is_file():
        raise ValueError("ไม่พบไฟล์ log")
    if p.stat().st_size > 20 * 1024 * 1024:
        raise ValueError("จำกัดขนาดไฟล์ไม่เกิน 20 MB")

    counts = {k: 0 for k in PATTERNS}
    samples = []
    total_lines = 0
    with p.open("r", encoding="utf-8", errors="replace") as f:
        for lineno, line in enumerate(f, start=1):
            total_lines = lineno
            for name, pat in PATTERNS.items():
                if pat.search(line):
                    counts[name] += 1
                    if len(samples) < 20:
                        samples.append({"line": lineno, "type": name, "text": line.strip()[:180]})

    return {"file": str(p), "total_lines": total_lines, "summary": counts, "samples": samples}
