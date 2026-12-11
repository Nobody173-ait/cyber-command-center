# Cyber Command Center (Modular CMD + Web Plugin Engine)

A local-first, Lego-style plugin toolkit for defensive security, cyber labs, and system inspection. Run tools directly from **CMD / Terminal** (`ccc`) or via the **Web GUI**.

---

## Install from GitHub (Windows / macOS / Linux / Termux)

Requires **Python 3.10+** and **Git**.

### 1. CLI Only (Lightweight — works on Windows, macOS, Linux, and Android Termux)
```bash
pip install git+https://github.com/Nobody173-ait/cyber-command-center.git
```
*(If using `python3` on macOS/Linux, run `pip3 install git+https://github.com/Nobody173-ait/cyber-command-center.git`)*

**Termux (Android) quick setup:**
```bash
pkg update && pkg install python git -y
pip install --upgrade git+https://github.com/Nobody173-ait/cyber-command-center.git
```

### 2. With Web GUI (`ccc web`)
```bash
pip install "cyber-command-center[web] @ git+https://github.com/Nobody173-ait/cyber-command-center.git"
```

### 3. Local Development Setup
```bash
git clone https://github.com/Nobody173-ait/cyber-command-center.git
cd cyber-command-center
pip install -e .
```
*(Or double-click `install_cmd.bat` on Windows)*

---

## Update to Latest Version
```bash
ccc update
```
Or force reinstall from GitHub:
```bash
pip install --force-reinstall git+https://github.com/Nobody173-ait/cyber-command-center.git
```

---

## Quick Usage in CMD / Terminal
```bash
ccc page                  # Interactive Linux-style dashboard (LAN check, camera port audit, plugin runner)
ccc guide                 # Detailed Thai manual & examples
ccc version               # Show current version
ccc list                  # List installed plugins
ccc catalog               # List downloadable catalog plugins
ccc install dns_records   # Install a plugin from catalog (or GitHub: ccc install owner/repo)
ccc info subnet_calc      # Show parameters and example for a plugin
ccc new my_tool           # Create a new Lego plugin template
ccc web                   # Start Web GUI at http://127.0.0.1:8765
```

### Lego-Style Plugin Examples
```bash
ccc dns example.com
ccc dns_records example.com types=A,MX,TXT
ccc ports example.com ports=80,443,8080
ccc headers https://example.com
ccc sec_headers https://example.com
ccc url_trace http://example.com
ccc tls example.com
ccc subnet_calc 192.168.1.0/24
ccc jwt_decode eyJhbGciOi...
ccc pw_audit "MyPass@2026!"
ccc recipe web_recon target=example.com
ccc chain "dns target=example.com" "tls target={{prev.target}}"
```

---

## Included & Catalog Plugins
- **Core (`plugins/`):** `dns`, `ping`, `headers`, `tls`, `ports`, `whois`, `network`, `hash`, `python`
- **Catalog (`registry/` — install with `ccc install <id>`):**
  - Network & Web: `dns_records`, `subnet_calc`, `sec_headers`, `dir_check`, `url_trace`
  - Crypto & System: `jwt_decode`, `pw_audit`, `log_grep`
  - Cyber Lab Testing: `xss_probe`, `http_post_test`, `sqli_probe`
- Install external `.py` plugins or GitHub repos:
  - `ccc install https://.../my_plugin.py`
  - `ccc install OWNER/REPO`

---

## Safety and Limitations
- Use only on systems, networks, domains, and labs you own or have explicit permission to assess.
- Keep Web GUI bound to `127.0.0.1`. Do not expose publicly without hardened auth, TLS, CSRF defenses, and rate limits.
