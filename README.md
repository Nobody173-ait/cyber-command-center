# Cyber Command Center (Modular CMD + Web Plugin Engine)

A local-first, Lego-style plugin toolkit for defensive security, cyber labs, and system inspection. Run tools directly from **CMD** (`ccc`) or via the **Web GUI**.

## Quick Setup (Native CMD via `pip` + Web)
- Windows / Linux / macOS:
  ```cmd
  pip install -e .
  ```
  *(Or double-click `install_cmd.bat` on Windows)* — this installs `ccc` natively into Python's `Scripts/` directory (like `pip` or `git`), so you can run `ccc` from any CMD window!
- Web UI: run `ccc web` (or double-click `run.bat`) and open `http://127.0.0.1:8765`.

## CMD Usage (Lego-Style Plugins)
```cmd
ccc list
ccc catalog
ccc install xss_probe
ccc dns example.com
ccc ports example.com ports=80,443,8080
ccc xss_probe http://127.0.0.1:5000 param=q
ccc recipe web_recon target=example.com
ccc chain "dns target=example.com" "tls target={{prev.target}}"
```

## Included & Catalog Plugins
- **Installed (`plugins/`):** `dns`, `ping`, `headers`, `tls`, `ports`, `whois`, `network`, `hash`, `python`
- **Catalog (`registry/` — install with `ccc install <id>`):** `xss_probe`, `http_post_test`, `sqli_probe`, `sec_headers`, `dir_check`
- You can also install external `.py` plugins from a local path or URL: `ccc install https://.../my_plugin.py`

## Safety and limitations
- Use only on systems/domains/labs you own or have explicit permission to assess.
- Keep bound to `127.0.0.1`. Do not expose publicly without hardened auth, TLS, CSRF defenses, and rate limits.
