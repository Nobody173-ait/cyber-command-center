import base64
import json
from datetime import datetime, timezone

PLUGIN_META = {
    "id": "jwt_decode",
    "name": "JWT Token Inspector",
    "category": "crypto",
    "version": "1.0.0",
    "description": "ถอดรหัสและตรวจสอบความปลอดภัยของ JWT Token (Header, Payload, วันหมดอายุ, alg=none) แบบออฟไลน์",
    "requires": [],
    "params": [
        {"name": "target", "type": "str", "required": True, "label": "JWT TOKEN", "placeholder": "eyJhbGciOi...", "help": "สตริง JWT Token (header.payload.signature)"}
    ],
}


def _b64_json(seg: str) -> dict:
    pad = "=" * (-len(seg) % 4)
    raw = base64.urlsafe_b64decode(seg + pad)
    return json.loads(raw.decode("utf-8"))


def run(params: dict) -> dict:
    token = params["target"].strip()
    parts = token.split(".")
    if len(parts) < 2:
        raise ValueError("รูปแบบ JWT ไม่ถูกต้อง (ต้องมีอย่างน้อย header.payload)")
    header = _b64_json(parts[0])
    payload = _b64_json(parts[1])

    warnings = []
    alg = str(header.get("alg", "")).lower()
    if alg in ("", "none"):
        warnings.append("คำเตือน: alg เป็น 'none' ไม่มีการลงลายเซ็น!")
    exp = payload.get("exp")
    exp_iso = None
    if isinstance(exp, (int, float)):
        dt = datetime.fromtimestamp(exp, tz=timezone.utc)
        exp_iso = dt.isoformat()
        if dt < datetime.now(timezone.utc):
            warnings.append("Token นี้หมดอายุ (expired) แล้ว")

    return {
        "header": header,
        "payload": payload,
        "has_signature": len(parts) == 3 and bool(parts[2]),
        "expires_at": exp_iso,
        "warnings": warnings,
    }
