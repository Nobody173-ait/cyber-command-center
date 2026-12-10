import math
import re

PLUGIN_META = {
    "id": "pw_audit",
    "name": "Password Strength & Entropy Audit",
    "category": "crypto",
    "version": "1.0.0",
    "description": "วิเคราะห์ความแข็งแรงและค่า Entropy ของรหัสผ่านแบบออฟไลน์ (ไม่ส่งออกนอกเครื่อง)",
    "requires": [],
    "params": [
        {"name": "target", "type": "str", "required": True, "label": "PASSWORD", "placeholder": "MyP@ssw0rd!", "help": "รหัสผ่านตัวอย่างที่ต้องการประเมินความแข็งแรง"}
    ],
}


def run(params: dict) -> dict:
    pw = params["target"]
    pool = 0
    classes = []
    if re.search(r"[a-z]", pw):
        pool += 26
        classes.append("lowercase")
    if re.search(r"[A-Z]", pw):
        pool += 26
        classes.append("uppercase")
    if re.search(r"\d", pw):
        pool += 10
        classes.append("digits")
    if re.search(r"[^a-zA-Z0-9]", pw):
        pool += 32
        classes.append("symbols")

    entropy = round(len(pw) * math.log2(pool), 2) if pool and pw else 0.0
    rating = "อ่อนมาก (Weak)"
    if entropy >= 80:
        rating = "แข็งแรงมาก (Very Strong)"
    elif entropy >= 60:
        rating = "แข็งแรง (Strong)"
    elif entropy >= 40:
        rating = "ปานกลาง (Fair)"

    tips = []
    if len(pw) < 12:
        tips.append("ควรยาวอย่างน้อย 12 ตัวอักษร")
    if len(classes) < 3:
        tips.append("ควรผสมตัวพิมพ์เล็ก พิมพ์ใหญ่ ตัวเลข และสัญลักษณ์")

    return {
        "length": len(pw),
        "character_classes": classes,
        "entropy_bits": entropy,
        "rating": rating,
        "recommendations": tips,
    }
