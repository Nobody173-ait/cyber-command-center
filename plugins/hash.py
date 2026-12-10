import hashlib
from pathlib import Path

PLUGIN_META = {
    "id": "hash",
    "name": "SHA-256 File Hash",
    "category": "crypto",
    "version": "1.0.0",
    "description": "คำนวณ SHA-256 ของไฟล์ในเครื่องเซิร์ฟเวอร์ (จำกัด 100 MB)",
    "requires": [],
    "params": [
        {"name": "target", "type": "str", "required": True, "label": "FILE PATH", "placeholder": "C:\\Users\\User\\Desktop\\file.zip", "help": "Path ของไฟล์ที่ต้องการคำนวณ hash"}
    ],
}


def run(params: dict) -> dict:
    p = Path(params["target"]).expanduser().resolve()
    if not p.is_file():
        raise ValueError("ไม่พบไฟล์")
    if p.stat().st_size > 100 * 1024 * 1024:
        raise ValueError("จำกัดไฟล์ไม่เกิน 100 MB")
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return {"file": str(p), "size_bytes": p.stat().st_size, "sha256": h.hexdigest()}
