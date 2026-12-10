#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

from ccc_core import (
    BASE,
    RECIPES_DIR,
    create_plugin_template,
    discover_plugins,
    execute_plugin,
    install_plugin,
    list_catalog,
    list_installed,
    list_recipes,
    run_chain,
    uninstall_plugin,
)

HELP_TEXT = """Cyber Command Center (CCC) — Modular CMD Plugin Engine

การใช้งานหลักใน CMD:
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
  ccc web                               เปิด Web GUI (http://127.0.0.1:8765)

ตัวอย่าง:
  ccc dns example.com
  ccc ports example.com ports=80,443,8080
  ccc install xss_probe
  ccc install git https://github.com/OWNER/REPO
  ccc install OWNER/REPO
  ccc xss_probe http://127.0.0.1:5000 param=q
  ccc recipe web_recon target=example.com
"""


def _parse_kv_args(args: list[str]) -> tuple[dict[str, str], bool]:
    params: dict[str, str] = {}
    as_json = False
    positional: list[str] = []

    for arg in args:
        if arg == "--json":
            as_json = True
        elif "=" in arg and not arg.startswith(("http://", "https://")):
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
    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    print(json.dumps(data, ensure_ascii=False, indent=2))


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
            t if (t.startswith("git+") or t.endswith(".git") or "/" in t and not t.startswith("http"))
            else f"git+{t}"
            for t in args[1:]
        ]
    else:
        targets = args

    for src in targets:
        res = install_plugin(src)
        deps = f" (installed deps: {', '.join(res['installed_dependencies'])})" if res["installed_dependencies"] else ""
        print(f"[OK] ติดตั้งปลั๊กอิน '{res['id']}' ({res['name']}) สำเร็จ{deps}")
    return 0


def cmd_new(args: list[str]) -> int:
    if not args:
        print("กรุณาระบุชื่อปลั๊กอิน เช่น: ccc new my_scanner", file=sys.stderr)
        return 1
    dest = create_plugin_template(args[0])
    print(f"[OK] สร้างปลั๊กอินใหม่ที่ {dest}")
    print(f"ลองรันได้ทันทีด้วย: ccc {dest.stem} example.com")
    return 0


def cmd_uninstall(args: list[str]) -> int:
    if not args:
        print("กรุณาระบุชื่อปลั๊กอิน เช่น: ccc uninstall xss_probe", file=sys.stderr)
        return 1
    for pid in args:
        res = uninstall_plugin(pid)
        print(f"[OK] ถอนการติดตั้ง '{res['id']}' แล้ว")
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
    for prm in meta["params"]:
        req = "required" if prm.get("required") else f"default={prm.get('default')}"
        print(f"  - {prm['name']} ({prm.get('type', 'str')}, {req}): {prm.get('help', '')}")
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


def cmd_web() -> int:
    import uvicorn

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

        # Shorthand: allow `ccc <plugin_id> [args...]`
        if cmd in discover_plugins():
            return cmd_run(cmd, rest)

        print(f"ไม่พบคำสั่งหรือปลั๊กอิน '{cmd}' (ลองพิมพ์ 'ccc --help' หรือ 'ccc catalog')", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
