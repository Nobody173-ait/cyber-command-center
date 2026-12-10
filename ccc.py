#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

from ccc_core import (
    BASE,
    RECIPES_DIR,
    VERSION,
    audit_local_lan_cameras,
    create_plugin_template,
    discover_plugins,
    execute_plugin,
    get_local_ipv4,
    install_plugin,
    list_catalog,
    list_installed,
    list_recipes,
    run_chain,
    scan_local_lan_neighbors,
    uninstall_plugin,
    update_ccc,
)

# Enable ANSI escape colors on Windows CMD/PowerShell
if os.name == "nt":
    os.system("")

CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"

HELP_TEXT = f"""{BOLD}{CYAN}Cyber Command Center (CCC) v{VERSION}{RESET} — Modular CMD Plugin Engine

การใช้งานหลักใน CMD:
  ccc page                              เปิดหน้า Dashboard สไตล์ Linux + เมนูโต้ตอบ
  ccc guide                             คู่มือการใช้งานภาษาไทยแบบละเอียดพร้อมตัวอย่าง
  ccc version                           แสดงเวอร์ชันปัจจุบัน
  ccc update                            อัปเดตเวอร์ชันล่าสุดจาก GitHub
  ccc list                              แสดงปลั๊กอินที่ติดตั้งแล้ว
  ccc catalog                           แสดงปลั๊กอินที่ดาวน์โหลด/ติดตั้งเพิ่มได้
  ccc install <name|path|url|owner/repo> ดาวน์โหลด/ติดตั้งปลั๊กอินลง CMD
  ccc install git <github_url|owner/repo> ติดตั้งปลั๊กอินจาก GitHub / Git repo
  ccc new <plugin_id>                   สร้างไฟล์ปลั๊กอินใหม่ (Lego template)
  ccc uninstall <name>                  ลบปลั๊กอิน
  ccc info <name>                       ดูรายละเอียดและพารามิเตอร์ของปลั๊กอิน
  ccc run <plugin> [target] [k=v ...]   รันปลั๊กอิน (หรือพิมพ์สั้นๆ: ccc <plugin> ...)
  ccc chain "<p1> k=v" "<p2> k=v"       รันหลายปลั๊กอินต่อกันแบบเลโก้
  ccc recipe <name> [k=v ...]           รันชุดเลโก้ (recipe) ที่บันทึกไว้
  ccc recipes                           แสดงรายการ recipe ทั้งหมด
  ccc stream <rtsp/http_url>            เปิดดูสตรีมภาพสดในหน้าต่าง CMD
  ccc web                               เปิด Web GUI (http://127.0.0.1:8765)
"""


def _render_progress(pct: int, label: str = "") -> None:
    pct = max(0, min(100, int(pct)))
    width = 24
    filled = int(width * pct / 100)
    bar = "█" * filled + "░" * (width - filled)
    short_label = (label[:36] + "...") if len(label) > 39 else label
    sys.stdout.write(f"\r{CYAN}[{bar}] {pct:3d}%{RESET} {short_label:<40}")
    sys.stdout.flush()
    if pct >= 100:
        sys.stdout.write("\n")
        sys.stdout.flush()


def _parse_kv_args(args: list[str]) -> tuple[dict[str, str], bool]:
    params: dict[str, str] = {}
    as_json = False
    positional: list[str] = []

    for arg in args:
        if arg == "--json":
            as_json = True
        elif "=" in arg and not arg.startswith(("http://", "https://", "rtsp://")):
            k, v = arg.split("=", 1)
            params[k.lstrip("-")] = v
        elif arg.startswith("--"):
            k = arg[2:]
            params[k] = "true"
        else:
            positional.append(arg)

    if positional and "target" not in params:
        params["target"] = positional[0]
    return params, as_json


def _print_result(data: object, as_json: bool = False) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def cmd_version() -> int:
    print(f"Cyber Command Center v{VERSION}")
    return 0


def cmd_update() -> int:
    try:
        res = update_ccc(progress_cb=_render_progress)
        print(f"{GREEN}[OK] อัปเดตสำเร็จ{RESET} (v{res['old_version']} -> v{res['new_version']}) — {res['detail']}")
        return 0
    except Exception as e:
        print(f"\n{RED}[FAIL] อัปเดตไม่สำเร็จ:{RESET} {e}", file=sys.stderr)
        return 1


def cmd_list() -> int:
    items = list_installed()
    print(f"Installed plugins ({len(items)}):")
    for p in items:
        print(f"  - {p['id']:<16} [{p['category']}] {p['name']} — {p['description']}")
    return 0


def cmd_catalog() -> int:
    items = list_catalog()
    print(f"Available catalog plugins ({len(items)}):")
    for p in items:
        mark = "installed" if p["installed"] else "available"
        print(f"  - {p['id']:<16} [{mark}] {p['name']} — {p['description']}")
    print("\nติดตั้งด้วยคำสั่ง: ccc install <plugin_id>")
    return 0


def cmd_install(args: list[str]) -> int:
    if not args:
        print("กรุณาระบุชื่อปลั๊กอิน, path, URL หรือ GitHub repo เช่น: ccc install xss_probe", file=sys.stderr)
        return 1
    if args[0].lower() in ("git", "github"):
        if len(args) < 2:
            print(
                "ตัวอย่างการติดตั้งจาก GitHub:\n"
                "  ccc install git https://github.com/OWNER/REPO\n"
                "  ccc install git OWNER/REPO",
                file=sys.stderr,
            )
            return 1
        targets = [
            t if (t.startswith("git+") or t.endswith(".git") or ("/" in t and not t.startswith("http")))
            else f"git+{t}"
            for t in args[1:]
        ]
    else:
        targets = args

    ok_count = 0
    for src in targets:
        try:
            res = install_plugin(src, progress_cb=_render_progress)
            count = res.get("count", 1)
            ok_count += count
            deps = (
                f" (deps: {', '.join(res['installed_dependencies'])})"
                if res.get("installed_dependencies")
                else ""
            )
            print(f"{GREEN}[OK] ติดตั้งสำเร็จ{RESET} ({count} ปลั๊กอิน: {res['name']}){deps}")
        except Exception as e:
            print(f"\n{RED}[FAIL] ติดตั้ง '{src}' ไม่สำเร็จ:{RESET} {e}", file=sys.stderr)
            return 1
    return 0 if ok_count > 0 else 1


def cmd_new(args: list[str]) -> int:
    if not args:
        print("กรุณาระบุชื่อปลั๊กอิน เช่น: ccc new my_scanner", file=sys.stderr)
        return 1
    dest = create_plugin_template(args[0])
    print(f"{GREEN}[OK] สร้างปลั๊กอินใหม่ที่{RESET} {dest}")
    print(f"ลองรันได้ทันทีด้วย: ccc {dest.stem} example.com")
    return 0


def cmd_uninstall(args: list[str]) -> int:
    if not args:
        print("กรุณาระบุชื่อปลั๊กอิน เช่น: ccc uninstall xss_probe", file=sys.stderr)
        return 1
    for pid in args:
        res = uninstall_plugin(pid)
        print(f"{GREEN}[OK] ถอนการติดตั้ง '{res['id']}' แล้ว{RESET}")
    return 0


def cmd_info(args: list[str]) -> int:
    if not args:
        print("กรุณาระบุชื่อปลั๊กอิน เช่น: ccc info xss_probe", file=sys.stderr)
        return 1
    pid = args[0]
    plugins = discover_plugins()
    if pid not in plugins:
        print(f"ไม่พบปลั๊กอิน '{pid}'", file=sys.stderr)
        return 1
    meta = plugins[pid]["meta"]
    print(f"{meta['name']} ({meta['id']}) v{meta['version']} [{meta['category']}]")
    print(f"คำอธิบาย: {meta['description']}")
    if meta.get("requires"):
        print(f"Dependencies: {', '.join(meta['requires'])}")
    print("พารามิเตอร์:")
    if not meta["params"]:
        print("  (ไม่ต้องระบุพารามิเตอร์)")
    example_parts = [f"ccc {meta['id']}"]
    for prm in meta["params"]:
        req = "จำเป็น (required)" if prm.get("required") else f"ค่าเริ่มต้น={prm.get('default')}"
        print(f"  - {prm['name']} ({prm.get('type', 'str')}, {req}): {prm.get('help', '')}")
        if prm["name"] == "target":
            example_parts.append(str(prm.get("placeholder") or "example.com"))
        elif prm.get("required"):
            example_parts.append(f"{prm['name']}={prm.get('placeholder') or 'value'}")
    print(f"\nตัวอย่างการใช้งาน:\n  {' '.join(example_parts)}")
    return 0


def cmd_guide() -> int:
    print(f"""{BOLD}{CYAN}=== คู่มือการใช้งาน Cyber Command Center (CCC) v{VERSION} ==={RESET}

{BOLD}1) การจัดการปลั๊กอิน (ต่อเลโก้){RESET}
  - ดูปลั๊กอินที่ติดตั้งแล้ว:      ccc list
  - ดูปลั๊กอินที่ดาวน์โหลดเพิ่มได้:  ccc catalog
  - ติดตั้งปลั๊กอินจาก catalog:    ccc install dns_records
  - ติดตั้งปลั๊กอินจาก GitHub:     ccc install Nobody173-ait/cyber-command-center
  - ดูวิธีใช้ปลั๊กอินแบบละเอียด:   ccc info <ชื่อปลั๊กอิน>
  - สร้างปลั๊กอินใหม่ของตัวเอง:     ccc new my_tool

{BOLD}2) การรันปลั๊กอินใน CMD{RESET}
  รูปแบบ: ccc <ชื่อปลั๊กอิน> <เป้าหมาย> [พารามิเตอร์=ค่า]
  ตัวอย่าง:
    ccc dns example.com
    ccc dns_records example.com types=A,MX,TXT
    ccc ports example.com ports=80,443,8080
    ccc headers https://example.com
    ccc sec_headers https://example.com
    ccc url_trace http://example.com
    ccc tls example.com
    ccc subnet_calc 192.168.1.0/24
    ccc jwt_decode eyJhbGciOi...
    ccc pw_audit MySecretPass123!
    ccc hash C:\\path\\to\\file.zip
    ccc log_grep /var/log/auth.log

{BOLD}3) การต่อเลโก้หลายตัวพร้อมกัน (Chain / Recipe){RESET}
  ccc chain "dns target=example.com" "tls target={{{{prev.target}}}}" "headers target=https://{{{{prev.target}}}}"
  ccc recipes
  ccc recipe web_recon target=example.com

{BOLD}4) หน้า Dashboard สไตล์ Linux และอัปเดตเวอร์ชัน{RESET}
  ccc page       เปิดหน้าเมนูโต้ตอบ (ตรวจ LAN, ตรวจพอร์ตกล้องใน LAN, รันปลั๊กอิน)
  ccc update     อัปเดตเวอร์ชันล่าสุดจาก GitHub
  ccc web        เปิด Web GUI (ต้องติดตั้งเสริม: pip install "cyber-command-center[web]")
""")
    return 0


def cmd_run(plugin_id: str, args: list[str]) -> int:
    params, as_json = _parse_kv_args(args)
    res = execute_plugin(plugin_id, params)
    _print_result(res, as_json=as_json)
    return 0


def cmd_chain(args: list[str]) -> int:
    if not args:
        print('ตัวอย่าง: ccc chain "dns target=example.com" "tls target={{prev.target}}"', file=sys.stderr)
        return 1
    steps = []
    as_json = False
    for item in args:
        if item == "--json":
            as_json = True
            continue
        parts = item.split()
        if not parts:
            continue
        pid = parts[0]
        params, _ = _parse_kv_args(parts[1:])
        steps.append({"plugin": pid, "params": params})
    res = run_chain(steps)
    _print_result(res, as_json=as_json)
    return 0


def cmd_recipes() -> int:
    items = list_recipes()
    print(f"Available Lego recipes ({len(items)}):")
    for r in items:
        print(f"  - {r['id']:<16} {r.get('name', r['id'])} — {r.get('description', '')}")
    return 0


def cmd_recipe(args: list[str]) -> int:
    if not args:
        print("กรุณาระบุชื่อ recipe เช่น: ccc recipe web_recon target=example.com", file=sys.stderr)
        return 1
    rid = args[0]
    recipe_path = RECIPES_DIR / (rid if rid.endswith(".json") else f"{rid}.json")
    if not recipe_path.is_file():
        print(f"ไม่พบ recipe '{rid}'", file=sys.stderr)
        return 1
    data = json.loads(recipe_path.read_text(encoding="utf-8"))
    vars_dict, as_json = _parse_kv_args(args[1:])
    res = run_chain(data.get("steps", []), shared_vars=vars_dict)
    _print_result(res, as_json=as_json)
    return 0


def _rgb_frame_to_ansi(rgb_bytes: bytes, w: int, h: int) -> str:
    """Convert raw RGB24 bytes into colored half-block ANSI art for CMD."""
    lines: list[str] = ["\033[H"]
    stride = w * 3
    for y in range(0, h - 1, 2):
        row_top = y * stride
        row_bot = (y + 1) * stride
        parts: list[str] = []
        for x in range(w):
            i1 = row_top + x * 3
            i2 = row_bot + x * 3
            r1, g1, b1 = rgb_bytes[i1], rgb_bytes[i1 + 1], rgb_bytes[i1 + 2]
            r2, g2, b2 = rgb_bytes[i2], rgb_bytes[i2 + 1], rgb_bytes[i2 + 2]
            parts.append(f"\033[38;2;{r1};{g1};{b1};48;2;{r2};{g2};{b2}m▀")
        lines.append("".join(parts) + RESET)
    return "\n".join(lines)


def cmd_stream(args: list[str]) -> int:
    if not args:
        print("กรุณาระบุ stream URL เช่น: ccc stream rtsp://192.168.1.50:554/", file=sys.stderr)
        return 1
    url = args[0]
    print(f"{CYAN}Connecting to stream:{RESET} {url} (กด Ctrl+C เพื่อหยุด)")

    # 1) Try OpenCV if installed
    try:
        import cv2  # type: ignore

        cap = cv2.VideoCapture(url)
        if not cap.isOpened():
            print(f"{RED}[FAIL] ไม่สามารถเปิดสตรีมได้:{RESET} {url}")
            return 1
        os.system("cls" if os.name == "nt" else "clear")
        w, h = 80, 40
        try:
            while True:
                ok, frame = cap.read()
                if not ok:
                    print(f"\n{YELLOW}Stream ended or disconnected.{RESET}")
                    break
                small = cv2.resize(frame, (w, h))
                rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
                sys.stdout.write(_rgb_frame_to_ansi(rgb.tobytes(), w, h))
                sys.stdout.write(f"\n{DIM}LIVE: {url} (Ctrl+C to exit){RESET}")
                sys.stdout.flush()
                time.sleep(0.05)
        except KeyboardInterrupt:
            pass
        finally:
            cap.release()
        return 0
    except ImportError:
        pass

    # 2) Try ffmpeg pipe if installed
    ffmpeg_bin = shutil.which("ffmpeg")
    if ffmpeg_bin:
        w, h = 80, 40
        frame_size = w * h * 3
        proc = subprocess.Popen(
            [
                ffmpeg_bin,
                "-loglevel",
                "error",
                "-i",
                url,
                "-vf",
                f"scale={w}:{h}",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        os.system("cls" if os.name == "nt" else "clear")
        try:
            assert proc.stdout is not None
            while True:
                raw = proc.stdout.read(frame_size)
                if len(raw) < frame_size:
                    err = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
                    print(f"\n{RED}[FAIL] สตรีมหยุดหรือเชื่อมต่อไม่ได้{RESET} {err}")
                    break
                sys.stdout.write(_rgb_frame_to_ansi(raw, w, h))
                sys.stdout.write(f"\n{DIM}LIVE: {url} (Ctrl+C to exit){RESET}")
                sys.stdout.flush()
        except KeyboardInterrupt:
            pass
        finally:
            proc.terminate()
        return 0

    print(f"{YELLOW}ไม่พบ opencv-python (cv2) หรือ ffmpeg สำหรับถอดรหัสภาพสดใน CMD{RESET}")
    print("ติดตั้งได้ด้วย: pip install opencv-python")
    if url.startswith(("http://", "https://")):
        print(f"กำลังเปิด {url} ในเบราว์เซอร์แทน...")
        webbrowser.open(url)
    return 1


def _open_stream_window(url: str) -> None:
    """Spawn a new terminal window running `ccc stream <url>` (Windows, macOS, Linux/Termux)."""
    script = str(Path(__file__).resolve())
    if os.name == "nt":
        subprocess.Popen(
            ["cmd", "/c", "start", f"CCC Live Cam - {url}", "cmd", "/k", sys.executable, script, "stream", url],
            creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0),
        )
    elif sys.platform == "darwin":
        cmd_str = f'"{sys.executable}" "{script}" stream "{url}"'
        escaped = cmd_str.replace('"', '\\"')
        subprocess.Popen(["osascript", "-e", f'tell application "Terminal" to do script "{escaped}"'])
    elif "TERMUX_VERSION" in os.environ:
        # Termux runs single-window unless inside tmux; run inline cleanly
        cmd_stream([url])
    else:
        for term in ("x-terminal-emulator", "gnome-terminal", "kitty", "xterm"):
            if shutil.which(term):
                if term == "gnome-terminal":
                    subprocess.Popen([term, "--", sys.executable, script, "stream", url])
                else:
                    subprocess.Popen([term, "-e", sys.executable, script, "stream", url])
                return
        cmd_stream([url])


def _print_neofetch_banner() -> None:
    os.system("cls" if os.name == "nt" else "clear")
    plugins = list_installed()
    local_ip = get_local_ipv4()
    logo = [
        f"     {CYAN}.,;:cccccccccccc:;,.     ",
        f"   .;cccccccccccccccccccc;.   ",
        f"  .:cccccccccccccccccccccc:.  ",
        f" .;cccccccccc{BOLD}OWMKOOXMWd{RESET}{CYAN}cccc;. ",
        f" .:cccccccccc{BOLD}KMMc{RESET}{CYAN};cc;{BOLD}xMMc{RESET}{CYAN}ccc:. ",
        f" ,ccccccccccc{BOLD}MMM.{RESET}{CYAN};cc;;{BOLD}WW{RESET}{CYAN}:cccc, ",
        f" :ccccccccccc{BOLD}MMM.{RESET}{CYAN}ccccccccccc: ",
        f" :cccccc{BOLD}0MMKxdd:{RESET}{CYAN}ccccccccc; ",
        f" cccccc{BOLD}XMO'{RESET}{CYAN};cccc;{BOLD}MMM.{RESET}{CYAN}ccccccc ",
        f" cccccc{BOLD}MMo{RESET}{CYAN};ccccc;{BOLD}MMW.{RESET}{CYAN}ccccccc ",
        f" :ccccc{BOLD}0MNc.ccc.xMMd{RESET}{CYAN}cccccc: ",
        f"  cccccc{BOLD}dNMWXXXWM0{RESET}{CYAN}:cccccc  ",
        f"   .:cccccccccccccccccc:.   ",
        f"     ':cccccccccccccc:'     ",
    ]
    os_label = "Android (Termux)" if "TERMUX_VERSION" in os.environ else (
        "macOS" if sys.platform == "darwin" else f"{platform.system()} {platform.release()}"
    )
    info = [
        f"{BOLD}{GREEN}cyber@command-center{RESET}",
        f"{DIM}------------------------{RESET}",
        f"{CYAN}{BOLD}App:{RESET} Cyber Command Center v{VERSION}",
        f"{CYAN}{BOLD}OS:{RESET} {os_label} ({platform.machine()})",
        f"{CYAN}{BOLD}Host:{RESET} {socket.gethostname()}",
        f"{CYAN}{BOLD}Local IP:{RESET} {local_ip}",
        f"{CYAN}{BOLD}Python:{RESET} {sys.version.split()[0]}",
        f"{CYAN}{BOLD}Plugins:{RESET} {len(plugins)} installed",
        f"{CYAN}{BOLD}Repo:{RESET} Nobody173-ait/cyber-command-center",
        "",
        "\033[40m   \033[41m   \033[42m   \033[43m   \033[44m   \033[45m   \033[46m   \033[47m   " + RESET,
        "",
        f"{YELLOW}{BOLD}เลือกโหมดการทำงาน:{RESET}",
        f"  {GREEN}[1]{RESET} เช็ก IP รอบข้างในวง LAN ของคุณ (Local Neighbor Inspector)",
        f"  {GREEN}[2]{RESET} เช็กกล้อง/สตรีมมิ่งในวง LAN & พิมพ์เลขเพื่อเปิดดูภาพสดใน CMD ใหม่",
        f"  {GREEN}[3]{RESET} เลือกรันปลั๊กอินในระบบ",
        f"  {GREEN}[4]{RESET} อัปเดตเวอร์ชัน (ccc update)",
        f"  {GREEN}[0]{RESET} ออกจากหน้าต่างนี้",
    ]
    rows = max(len(logo), len(info))
    for i in range(rows):
        left = logo[i] if i < len(logo) else " " * 30
        right = info[i] if i < len(info) else ""
        print(f"{left}{RESET}   {right}")
    print()


def cmd_page() -> int:
    while True:
        _print_neofetch_banner()
        try:
            choice = input(f"{BOLD}{CYAN}ccc-page > {RESET}").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0

        if choice == "0":
            return 0
        if choice == "1":
            print(f"\n{CYAN}กำลังตรวจสอบ IP รอบข้างในวง LAN ของเครื่องคุณ...{RESET}")
            res = scan_local_lan_neighbors(progress_cb=_render_progress)
            devices = res["devices"]
            print(f"\n{GREEN}พบอุปกรณ์ในวง {res['subnet']} จำนวน {len(devices)} รายการ:{RESET}")
            for idx, d in enumerate(devices, start=1):
                ports_str = ",".join(map(str, d["open_ports"])) if d["open_ports"] else "-"
                print(
                    f"  {BOLD}[{idx}]{RESET} {d['ip']:<15} | MAC: {d['mac']:<17} | "
                    f"Ports: {ports_str:<16} | {d['role']} ({d['hostname']})"
                )
            input(f"\n{DIM}กด Enter เพื่อกลับหน้าหลัก...{RESET}")

        elif choice == "2":
            print(f"\n{CYAN}กำลังตรวจสอบอุปกรณ์กล้อง/สตรีมมิ่งในวง LAN ของคุณ (พอร์ต 554, 8000, 8080, 8554)...{RESET}")
            res = audit_local_lan_cameras(progress_cb=_render_progress)
            cams = res["cameras"]
            if not cams:
                print(f"\n{YELLOW}ไม่พบอุปกรณ์กล้องที่เปิดพอร์ตสตรีมมิ่งในวง {res['subnet']}{RESET}")
                custom = input("หรือพิมพ์ URL สตรีมกล้องของคุณเอง (เช่น rtsp://192.168.1.50:554/) หรือ Enter เพื่อกลับ: ").strip()
                if custom:
                    _open_stream_window(custom)
                    print(f"{GREEN}[OK] เปิดหน้าต่าง CMD แสดงภาพสดแล้ว{RESET}")
                    time.sleep(1.2)
            else:
                print(f"\n{GREEN}พบอุปกรณ์ที่เปิดพอร์ตกล้อง/สตรีมมิ่ง {len(cams)} รายการ:{RESET}")
                for idx, c in enumerate(cams, start=1):
                    print(
                        f"  {BOLD}[{idx}]{RESET} {c['ip']:<15} | Ports: {c['open_ports']} | "
                        f"{c['stream_url']} ({c['hostname']})"
                    )
                sel = input("\nพิมพ์หมายเลขกล้องที่ต้องการดูภาพสดในหน้าต่าง CMD ใหม่ (หรือ Enter เพื่อกลับ): ").strip()
                if sel.isdigit() and 1 <= int(sel) <= len(cams):
                    target_url = cams[int(sel) - 1]["stream_url"]
                    _open_stream_window(target_url)
                    print(f"{GREEN}[OK] เด้งหน้าต่าง CMD สำหรับ {target_url} แล้ว{RESET}")
                    time.sleep(1.2)

        elif choice == "3":
            plugins = list_installed()
            print()
            for idx, p in enumerate(plugins, start=1):
                print(f"  {BOLD}[{idx}]{RESET} {p['id']:<16} — {p['name']}")
            sel = input("\nพิมพ์หมายเลขหรือชื่อปลั๊กอิน: ").strip()
            pid = plugins[int(sel) - 1]["id"] if sel.isdigit() and 1 <= int(sel) <= len(plugins) else sel
            if pid in discover_plugins():
                target = input("ใส่ target (ถ้าไม่ต้องใส่ให้กด Enter): ").strip()
                try:
                    out = execute_plugin(pid, {"target": target} if target else {})
                    print(json.dumps(out, ensure_ascii=False, indent=2))
                except Exception as e:
                    print(f"{RED}[FAIL] {e}{RESET}")
            else:
                print(f"{RED}ไม่พบปลั๊กอิน '{sel}'{RESET}")
            input(f"\n{DIM}กด Enter เพื่อกลับหน้าหลัก...{RESET}")

        elif choice == "4":
            print()
            cmd_update()
            input(f"\n{DIM}กด Enter เพื่อกลับหน้าหลัก...{RESET}")


def cmd_web() -> int:
    try:
        import uvicorn  # type: ignore
    except ImportError:
        print(f"{YELLOW}โหมด Web GUI ต้องติดตั้งแพ็กเกจเสริมก่อน:{RESET}")
        print('  pip install "cyber-command-center[web]"')
        print("  หรือ: pip install fastapi uvicorn pydantic")
        return 1

    print("Starting Cyber Command Center Web UI at http://127.0.0.1:8765")
    uvicorn.run("app:app", host="127.0.0.1", port=8765, app_dir=str(BASE))
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(HELP_TEXT)
        return 0

    cmd, rest = argv[0], argv[1:]
    try:
        if cmd in ("version", "--version", "-v"):
            return cmd_version()
        if cmd == "update":
            return cmd_update()
        if cmd == "page":
            return cmd_page()
        if cmd == "guide":
            return cmd_guide()
        if cmd == "stream":
            return cmd_stream(rest)
        if cmd == "list":
            return cmd_list()
        if cmd == "catalog":
            return cmd_catalog()
        if cmd == "install":
            return cmd_install(rest)
        if cmd == "new":
            return cmd_new(rest)
        if cmd == "uninstall":
            return cmd_uninstall(rest)
        if cmd == "info":
            return cmd_info(rest)
        if cmd == "run":
            if not rest:
                print("กรุณาระบุชื่อปลั๊กอิน เช่น: ccc run dns example.com", file=sys.stderr)
                return 1
            return cmd_run(rest[0], rest[1:])
        if cmd == "chain":
            return cmd_chain(rest)
        if cmd == "recipes":
            return cmd_recipes()
        if cmd == "recipe":
            return cmd_recipe(rest)
        if cmd == "web":
            return cmd_web()

        if cmd in discover_plugins():
            return cmd_run(cmd, rest)

        print(f"ไม่พบคำสั่งหรือปลั๊กอิน '{cmd}' (ลองพิมพ์ 'ccc --help' หรือ 'ccc page')", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"{RED}[ERROR]{RESET} {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
