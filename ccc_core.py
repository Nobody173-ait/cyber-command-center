from __future__ import annotations

import importlib.util
import ipaddress
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

VERSION = "2.4.0"
DEFAULT_REPO_URL = "https://github.com/Nobody173-ait/cyber-command-center.git"

BASE = Path(__file__).resolve().parent
WORK_DIR = BASE if (BASE / "plugins").is_dir() else (Path.home() / ".cyber-command-center")
PLUGINS_DIR = WORK_DIR / "plugins"
REGISTRY_DIR = WORK_DIR / "registry"
RECIPES_DIR = WORK_DIR / "recipes"
DATA_DIR = WORK_DIR / "data"

for _d in (WORK_DIR, PLUGINS_DIR, REGISTRY_DIR, RECIPES_DIR, DATA_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def valid_host(raw: str) -> str:
    """Validate and extract a hostname or IP address."""
    raw = str(raw).strip()
    if not raw or len(raw) > 253 or any(c in raw for c in " /\\@"):
        raise ValueError("กรุณาระบุ hostname หรือ IP ที่ถูกต้อง")
    parsed = urllib.parse.urlsplit(raw if "://" in raw else "//" + raw)
    host = parsed.hostname
    if not host:
        raise ValueError("ไม่พบ hostname")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pattern = (
            r"(?=.{1,253}$)(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)"
            r"(?:\.(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?))*"
        )
        if not re.fullmatch(pattern, host):
            raise ValueError("รูปแบบ hostname ไม่ถูกต้อง")
    return host


def valid_http_url(raw: str) -> str:
    """Validate an HTTP/HTTPS URL, defaulting to https:// when no scheme is provided."""
    raw = str(raw).strip()
    if not raw:
        raise ValueError("กรุณาระบุ URL")
    url = raw if "://" in raw else "https://" + raw
    p = urllib.parse.urlsplit(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError("รองรับเฉพาะ HTTP/HTTPS URL")
    return url


def run_cmd(args: list[str], timeout: int = 15) -> dict[str, Any]:
    """Run a local OS command safely without shell=True."""
    try:
        p = subprocess.run(
            args, capture_output=True, text=True, errors="replace", timeout=timeout
        )
        return {
            "exit_code": p.returncode,
            "stdout": p.stdout[:20000],
            "stderr": p.stderr[:8000],
        }
    except FileNotFoundError:
        return {"error": f"ไม่พบเครื่องมือ: {args[0]} (อาจยังไม่ได้ติดตั้ง)"}
    except subprocess.TimeoutExpired:
        return {"error": f"หมดเวลา ({timeout}s)"}
    except Exception as e:
        return {"error": str(e)}


def _load_module_from_path(path: Path, prefix: str = "ccc_plugin"):
    mod_name = f"{prefix}_{path.stem}"
    spec = importlib.util.spec_from_file_location(mod_name, str(path))
    if not spec or not spec.loader:
        raise ImportError(f"Cannot load plugin from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    meta = getattr(mod, "PLUGIN_META", None)
    run_fn = getattr(mod, "run", None)
    if not isinstance(meta, dict) or not callable(run_fn):
        raise ValueError(f"Invalid plugin format in {path.name}: missing PLUGIN_META or run()")
    return mod


def _meta_summary(meta: dict[str, Any], path: Path, installed: bool) -> dict[str, Any]:
    return {
        "id": meta.get("id", path.stem),
        "name": meta.get("name", path.stem),
        "category": meta.get("category", "general"),
        "description": meta.get("description", ""),
        "version": meta.get("version", "1.0.0"),
        "requires": meta.get("requires", []),
        "params": meta.get("params", []),
        "installed": installed,
        "file": path.name,
    }


_SEED_MARKER = DATA_DIR / ".seeded"


def ensure_workspace_seeded() -> None:
    """When installed via pip (non-editable, e.g. Termux/macOS), seed plugins/registry/recipes once."""
    if WORK_DIR == BASE or _SEED_MARKER.exists():
        return
    if any(PLUGINS_DIR.glob("*.py")):
        _SEED_MARKER.write_text("1", encoding="utf-8")
        return
    git_bin = shutil.which("git")
    if not git_bin:
        return
    tmp = DATA_DIR / "_seed_clone"
    shutil.rmtree(tmp, ignore_errors=True)
    try:
        res = subprocess.run(
            [git_bin, "clone", "--depth", "1", DEFAULT_REPO_URL, str(tmp)],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=60,
        )
        if res.returncode == 0:
            for sub in ("plugins", "registry", "recipes"):
                src_sub = tmp / sub
                dst_sub = WORK_DIR / sub
                if src_sub.is_dir():
                    for f in src_sub.iterdir():
                        if f.is_file() and not (dst_sub / f.name).exists():
                            shutil.copy2(f, dst_sub / f.name)
            _SEED_MARKER.write_text("1", encoding="utf-8")
    except Exception:
        pass
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def discover_plugins() -> dict[str, dict[str, Any]]:
    """Return all installed plugins keyed by plugin ID."""
    ensure_workspace_seeded()
    plugins: dict[str, dict[str, Any]] = {}
    for path in sorted(PLUGINS_DIR.glob("*.py")):
        if path.name.startswith("_"):
            continue
        try:
            mod = _load_module_from_path(path, "ccc_installed")
            meta = mod.PLUGIN_META
            pid = meta.get("id", path.stem)
            plugins[pid] = {
                "meta": _meta_summary(meta, path, installed=True),
                "module": mod,
                "path": path,
            }
        except Exception as e:
            plugins[path.stem] = {
                "meta": {
                    "id": path.stem,
                    "name": path.stem,
                    "category": "error",
                    "description": f"Load error: {e}",
                    "version": "0.0.0",
                    "requires": [],
                    "params": [],
                    "installed": True,
                    "file": path.name,
                },
                "module": None,
                "path": path,
                "error": str(e),
            }
    return plugins


def list_installed() -> list[dict[str, Any]]:
    return [entry["meta"] for entry in discover_plugins().values()]


def list_catalog() -> list[dict[str, Any]]:
    """List plugins available in the local registry along with install status."""
    installed_ids = set(discover_plugins().keys())
    items: list[dict[str, Any]] = []
    for path in sorted(REGISTRY_DIR.glob("*.py")):
        if path.name.startswith("_"):
            continue
        try:
            mod = _load_module_from_path(path, "ccc_registry")
            meta = mod.PLUGIN_META
            pid = meta.get("id", path.stem)
            items.append(_meta_summary(meta, path, installed=pid in installed_ids))
        except Exception:
            continue
    return items


def _ensure_dependencies(requires: list[str]) -> list[str]:
    """Install missing pip dependencies declared by a plugin."""
    installed_now: list[str] = []
    for pkg in requires:
        mod_guess = pkg.split("==")[0].split(">=")[0].split("<")[0].strip().replace("-", "_")
        if importlib.util.find_spec(mod_guess) is None:
            res = subprocess.run(
                [sys.executable, "-m", "pip", "install", pkg],
                capture_output=True,
                text=True,
                errors="replace",
                timeout=120,
            )
            if res.returncode != 0:
                raise RuntimeError(f"ติดตั้ง dependency '{pkg}' ไม่สำเร็จ: {res.stderr or res.stdout}")
            installed_now.append(pkg)
    return installed_now


def _install_single_file(src_path: Path) -> dict[str, Any]:
    mod = _load_module_from_path(src_path, "ccc_verify")
    meta = mod.PLUGIN_META
    pid = re.sub(r"[^a-zA-Z0-9_-]", "_", meta.get("id", src_path.stem))
    dest_path = PLUGINS_DIR / f"{pid}.py"
    shutil.copy2(src_path, dest_path)
    installed_deps = _ensure_dependencies(meta.get("requires", []))
    return {
        "status": "installed",
        "id": pid,
        "name": meta.get("name", pid),
        "file": str(dest_path),
        "installed_dependencies": installed_deps,
    }


def _install_from_git(
    repo_url: str, progress_cb: Callable[[int, str], None] | None = None
) -> dict[str, Any]:
    def report(pct: int, msg: str) -> None:
        if progress_cb:
            progress_cb(pct, msg)

    git_bin = shutil.which("git")
    if not git_bin:
        raise RuntimeError("ไม่พบคำสั่ง git กรุณาติดตั้ง Git ในระบบก่อน")
    clean_url = repo_url[4:] if repo_url.startswith("git+") else repo_url
    clone_dir = DATA_DIR / "_tmp_git_clone"
    if clone_dir.exists():
        shutil.rmtree(clone_dir, ignore_errors=True)
    try:
        report(15, "กำลังเชื่อมต่อ GitHub/Git...")
        res = subprocess.run(
            [git_bin, "clone", "--depth", "1", clean_url, str(clone_dir)],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=60,
        )
        if res.returncode != 0:
            raise RuntimeError(f"git clone ไม่สำเร็จ: {res.stderr or res.stdout}")

        report(55, "กำลังตรวจสอบปลั๊กอิน...")
        search_dirs = [clone_dir / "plugins", clone_dir]
        candidates: list[Path] = []
        seen_names: set[str] = set()
        for d in search_dirs:
            if d.is_dir():
                for p in sorted(d.glob("*.py")):
                    if not p.name.startswith("_") and p.name not in seen_names:
                        seen_names.add(p.name)
                        candidates.append(p)

        installed: list[dict[str, Any]] = []
        total = max(len(candidates), 1)
        for idx, cand in enumerate(candidates, start=1):
            pct = 55 + int((idx / total) * 40)
            report(pct, f"ติดตั้ง {cand.stem}...")
            try:
                installed.append(_install_single_file(cand))
            except Exception:
                continue
        if not installed:
            raise ValueError("ไม่พบไฟล์ปลั๊กอินที่ถูกต้อง (ต้องมี PLUGIN_META และ run()) ใน Git repository")
        report(100, "เสร็จสิ้น")
        if len(installed) == 1:
            return installed[0]
        return {
            "status": "installed",
            "count": len(installed),
            "id": ", ".join(x["id"] for x in installed),
            "name": f"{len(installed)} plugins",
            "installed_dependencies": sorted({d for x in installed for d in x["installed_dependencies"]}),
            "plugins": installed,
        }
    finally:
        shutil.rmtree(clone_dir, ignore_errors=True)


def _normalize_source(source: str) -> str:
    """Normalize GitHub URLs and owner/repo shorthand into a git or raw URL."""
    s = source.strip()
    if s.startswith("git+") or s.endswith(".git"):
        return s

    # GitHub blob URL to a .py file -> raw.githubusercontent.com
    m_blob = re.fullmatch(
        r"https?://github\.com/([^/]+)/([^/]+)/blob/([^/]+/.+\.py)", s
    )
    if m_blob:
        owner, repo, rest = m_blob.groups()
        return f"https://raw.githubusercontent.com/{owner}/{repo}/{rest}"

    # GitHub repo URL without .git
    m_repo = re.fullmatch(r"https?://github\.com/([^/]+)/([^/]+?)/?", s)
    if m_repo:
        owner, repo = m_repo.groups()
        return f"git+https://github.com/{owner}/{repo}.git"

    # GitHub shorthand: owner/repo (only if not an existing local file/dir)
    if not Path(s).exists() and re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", s):
        return f"git+https://github.com/{s}.git"

    return s


def create_plugin_template(plugin_id: str) -> Path:
    """Create a starter Lego plugin file in plugins/."""
    pid = re.sub(r"[^a-zA-Z0-9_-]", "_", plugin_id.strip())
    if not pid:
        raise ValueError("กรุณาระบุชื่อปลั๊กอิน")
    dest = PLUGINS_DIR / f"{pid}.py"
    if dest.exists():
        raise FileExistsError(f"มีปลั๊กอิน '{pid}' อยู่แล้วที่ {dest}")
    template = f'''PLUGIN_META = {{
    "id": "{pid}",
    "name": "{pid.replace('_', ' ').title()}",
    "category": "custom",
    "version": "1.0.0",
    "description": "Custom Lego plugin",
    "requires": [],
    "params": [
        {{"name": "target", "type": "str", "required": True, "label": "TARGET", "placeholder": "example.com", "help": "เป้าหมาย"}}
    ],
}}


def run(params: dict) -> dict:
    target = params["target"]
    return {{"target": target, "message": "Hello from {pid}!"}}
'''
    dest.write_text(template, encoding="utf-8")
    return dest


def install_plugin(
    source: str, progress_cb: Callable[[int, str], None] | None = None
) -> dict[str, Any]:
    """Install a plugin from registry, local .py path, http(s) URL, or GitHub/git repository."""
    def report(pct: int, msg: str) -> None:
        if progress_cb:
            progress_cb(pct, msg)

    source = source.strip()
    if not source:
        raise ValueError("กรุณาระบุชื่อปลั๊กอิน, path, URL หรือ GitHub repo")

    source = _normalize_source(source)
    if source.startswith("git+") or source.endswith(".git"):
        return _install_from_git(source, progress_cb=progress_cb)

    temp_path: Path | None = None
    try:
        report(25, "กำลังดึงไฟล์ปลั๊กอิน...")
        if source.startswith(("http://", "https://")):
            req = urllib.request.Request(source, headers={"User-Agent": "CyberCommandCenter/2.2"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                code = resp.read().decode("utf-8")
            name = Path(urllib.parse.urlsplit(source).path).name or "remote_plugin.py"
            if not name.endswith(".py"):
                name += ".py"
            temp_path = DATA_DIR / f"_tmp_{name}"
            temp_path.write_text(code, encoding="utf-8")
            src_path = temp_path
        elif Path(source).is_file():
            src_path = Path(source).resolve()
        else:
            candidate = REGISTRY_DIR / (source if source.endswith(".py") else f"{source}.py")
            if not candidate.is_file():
                raise FileNotFoundError(f"ไม่พบปลั๊กอิน '{source}' ใน registry หรือ path")
            src_path = candidate

        report(70, "กำลังตรวจสอบและติดตั้ง...")
        res = _install_single_file(src_path)
        report(100, "เสร็จสิ้น")
        return res
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)


def uninstall_plugin(plugin_id: str) -> dict[str, Any]:
    plugins = discover_plugins()
    if plugin_id not in plugins:
        raise FileNotFoundError(f"ไม่พบปลั๊กอินที่ติดตั้งไว้: {plugin_id}")
    path: Path = plugins[plugin_id]["path"]
    path.unlink()
    return {"status": "uninstalled", "id": plugin_id}


def _coerce_param(spec: dict[str, Any], value: Any) -> Any:
    if value is None or value == "":
        if spec.get("required"):
            raise ValueError(f"กรุณาระบุพารามิเตอร์: {spec['name']}")
        return spec.get("default")

    ptype = spec.get("type", "str")
    if ptype == "int":
        return int(value)
    if ptype == "float":
        return float(value)
    if ptype == "bool":
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in ("1", "true", "yes", "on")
    if ptype == "list":
        if isinstance(value, list):
            return value
        return [x.strip() for x in str(value).split(",") if x.strip()]
    return str(value)


def execute_plugin(plugin_id: str, raw_params: dict[str, Any] | None = None) -> dict[str, Any]:
    plugins = discover_plugins()
    if plugin_id not in plugins:
        raise KeyError(f"ไม่พบปลั๊กอิน: {plugin_id}")
    entry = plugins[plugin_id]
    mod = entry.get("module")
    if mod is None:
        raise RuntimeError(entry.get("error", "Plugin failed to load"))

    raw_params = dict(raw_params or {})
    clean_params: dict[str, Any] = {}
    for spec in entry["meta"].get("params", []):
        pname = spec["name"]
        clean_params[pname] = _coerce_param(spec, raw_params.get(pname))

    # Preserve any extra options passed explicitly
    for k, v in raw_params.items():
        if k not in clean_params:
            clean_params[k] = v

    result = mod.run(clean_params)
    if not isinstance(result, dict):
        result = {"result": result}
    result.setdefault("plugin", plugin_id)
    result.setdefault("tool", entry["meta"]["name"])
    result["timestamp"] = datetime.now(timezone.utc).isoformat()
    return result


def _resolve_template(value: Any, context: dict[str, Any]) -> Any:
    """Resolve {{prev.key}} or {{vars.key}} placeholders inside Lego chain params."""
    if not isinstance(value, str):
        return value

    def repl(match: re.Match[str]) -> str:
        expr = match.group(1).strip()
        cur: Any = context
        for part in expr.split("."):
            if "[" in part and part.endswith("]"):
                key, idx_str = part[:-1].split("[", 1)
                cur = cur.get(key) if isinstance(cur, dict) else getattr(cur, key, None)
                if isinstance(cur, (list, tuple)):
                    cur = cur[int(idx_str)]
                else:
                    return match.group(0)
            else:
                if isinstance(cur, dict) and part in cur:
                    cur = cur[part]
                else:
                    return match.group(0)
        return str(cur)

    return re.sub(r"\{\{([^}]+)\}\}", repl, value)


def run_chain(steps: list[dict[str, Any]], shared_vars: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Execute multiple plugins sequentially like Lego blocks."""
    results: list[dict[str, Any]] = []
    prev: dict[str, Any] = {}
    vars_dict = dict(shared_vars or {})

    for idx, step in enumerate(steps, start=1):
        plugin_id = step.get("plugin") or step.get("tool")
        if not plugin_id:
            raise ValueError(f"Step {idx}: missing 'plugin' id")
        raw_params = step.get("params", {})
        ctx = {"prev": prev, "vars": vars_dict}
        resolved_params = {k: _resolve_template(v, ctx) for k, v in raw_params.items()}
        res = execute_plugin(plugin_id, resolved_params)
        results.append({"step": idx, "plugin": plugin_id, "params": resolved_params, "output": res})
        prev = res
    return results


def list_recipes() -> list[dict[str, Any]]:
    recipes: list[dict[str, Any]] = []
    for path in sorted(RECIPES_DIR.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            recipes.append({"id": path.stem, **data})
        except Exception:
            continue
    return recipes


def update_ccc(
    repo_url: str = DEFAULT_REPO_URL,
    progress_cb: Callable[[int, str], None] | None = None,
) -> dict[str, Any]:
    """Update Cyber Command Center from GitHub."""
    def report(pct: int, msg: str) -> None:
        if progress_cb:
            progress_cb(pct, msg)

    old_version = VERSION
    report(15, "กำลังตรวจสอบการอัปเดต...")

    if (BASE / ".git").is_dir() and shutil.which("git"):
        report(40, "กำลังดึงเวอร์ชันล่าสุดจาก GitHub...")
        res = subprocess.run(
            ["git", "-C", str(BASE), "pull", "--ff-only"],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=60,
        )
        if res.returncode != 0:
            raise RuntimeError(f"git pull ไม่สำเร็จ: {res.stderr or res.stdout}")
        report(75, "กำลังอัปเดตแพ็กเกจ Python...")
        pip_res = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-e", str(BASE), "--no-deps"],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=120,
        )
        if pip_res.returncode != 0:
            raise RuntimeError(f"pip update ไม่สำเร็จ: {pip_res.stderr or pip_res.stdout}")
        git_msg = (res.stdout or "").strip()
    else:
        report(45, "กำลังอัปเดตผ่าน pip จาก GitHub...")
        pip_res = subprocess.run(
            [sys.executable, "-m", "pip", "install", "--upgrade", f"git+{repo_url}"],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=120,
        )
        if pip_res.returncode != 0:
            raise RuntimeError(f"pip upgrade ไม่สำเร็จ: {pip_res.stderr or pip_res.stdout}")
        git_msg = "Upgraded via pip"

    new_version = VERSION
    pyproject = BASE / "pyproject.toml"
    if pyproject.is_file():
        m = re.search(r'version\s*=\s*"([^"]+)"', pyproject.read_text(encoding="utf-8"))
        if m:
            new_version = m.group(1)

    report(100, "อัปเดตเสร็จสิ้น")
    return {
        "status": "updated",
        "old_version": old_version,
        "new_version": new_version,
        "detail": git_msg,
    }


def get_local_ipv4() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("1.1.1.1", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def _get_local_lan_hosts() -> tuple[str, list[str]]:
    local_ip = get_local_ipv4()
    addr = ipaddress.ip_address(local_ip)
    if addr.is_loopback or not addr.is_private:
        return local_ip, [local_ip]
    net = ipaddress.ip_network(f"{local_ip}/24", strict=False)
    return local_ip, [str(h) for h in net.hosts()]


def _arp_table() -> dict[str, str]:
    table: dict[str, str] = {}
    if shutil.which("arp"):
        out = run_cmd(["arp", "-a"], timeout=6).get("stdout", "")
    elif shutil.which("ip"):
        out = run_cmd(["ip", "neigh"], timeout=6).get("stdout", "")
    else:
        out = ""
    for line in out.splitlines():
        m = re.search(r"(\d+\.\d+\.\d+\.\d+)\s+.*?([0-9a-fA-F]{2}(?:[:-][0-9a-fA-F]{2}){5})", line)
        if m:
            table[m.group(1)] = m.group(2)
    return table


def _resolve_ptr(ip: str) -> str:
    try:
        return socket.gethostbyaddr(ip)[0]
    except Exception:
        return ""


def _guess_device_role(ports: list[int], hostname: str) -> str:
    hl = hostname.lower()
    if any(p in ports for p in (554, 8554, 8000)):
        return "Camera / Media Stream"
    if 3389 in ports:
        return "Windows RDP Host"
    if 445 in ports and 22 not in ports:
        return "Windows / SMB Share"
    if 22 in ports:
        return "Linux / SSH Host"
    if 80 in ports or 443 in ports or 8080 in ports:
        return "Web / Router / IoT"
    if "router" in hl or "gateway" in hl:
        return "Router / Gateway"
    return "Local Network Device"


def scan_local_lan_neighbors(
    progress_cb: Callable[[int, str], None] | None = None,
) -> dict[str, Any]:
    """Discover reachable devices on the machine's own private /24 LAN."""
    local_ip, hosts = _get_local_lan_hosts()
    arp = _arp_table()
    check_ports = [80, 443, 22, 445, 3389, 8080]

    def probe(ip: str) -> dict[str, Any] | None:
        open_ports: list[int] = []
        for port in check_ports:
            try:
                with socket.create_connection((ip, port), timeout=0.25):
                    open_ports.append(port)
            except OSError:
                pass
        mac = arp.get(ip, "")
        if not open_ports and not mac and ip != local_ip:
            return None
        name = _resolve_ptr(ip)
        return {
            "ip": ip,
            "mac": mac or "-",
            "hostname": name or "-",
            "open_ports": open_ports,
            "role": _guess_device_role(open_ports, name),
        }

    found: list[dict[str, Any]] = []
    total = max(len(hosts), 1)
    with ThreadPoolExecutor(max_workers=48) as pool:
        for idx, item in enumerate(pool.map(probe, hosts), start=1):
            if progress_cb and (idx % 12 == 0 or idx == total):
                progress_cb(int((idx / total) * 100), f"สแกนวง LAN {idx}/{total}")
            if item:
                found.append(item)

    return {"local_ip": local_ip, "subnet": f"{local_ip}/24", "devices": found}


def audit_local_lan_cameras(
    progress_cb: Callable[[int, str], None] | None = None,
) -> dict[str, Any]:
    """Audit the user's own private /24 LAN for open camera/streaming ports (554, 8000, 8080, 8554)."""
    local_ip, hosts = _get_local_lan_hosts()
    cam_ports = [554, 8554, 8000, 8080, 80]

    def probe_cam(ip: str) -> dict[str, Any] | None:
        open_ports: list[int] = []
        for port in cam_ports:
            try:
                with socket.create_connection((ip, port), timeout=0.25):
                    open_ports.append(port)
            except OSError:
                pass
        # Prioritize hosts with RTSP/camera ports, or HTTP hosts with camera-like hostname
        rtsp_ports = [p for p in open_ports if p in (554, 8554, 8000, 8080)]
        if not rtsp_ports:
            return None
        name = _resolve_ptr(ip)
        if 554 in open_ports:
            stream_url = f"rtsp://{ip}:554/"
        elif 8554 in open_ports:
            stream_url = f"rtsp://{ip}:8554/"
        elif 8080 in open_ports:
            stream_url = f"http://{ip}:8080/"
        else:
            stream_url = f"http://{ip}:{rtsp_ports[0]}/"
        return {
            "ip": ip,
            "hostname": name or "-",
            "open_ports": open_ports,
            "stream_url": stream_url,
        }

    cameras: list[dict[str, Any]] = []
    total = max(len(hosts), 1)
    with ThreadPoolExecutor(max_workers=48) as pool:
        for idx, item in enumerate(pool.map(probe_cam, hosts), start=1):
            if progress_cb and (idx % 12 == 0 or idx == total):
                progress_cb(int((idx / total) * 100), f"ตรวจพอร์ตกล้องใน LAN {idx}/{total}")
            if item:
                cameras.append(item)

    return {"local_ip": local_ip, "subnet": f"{local_ip}/24", "cameras": cameras}
