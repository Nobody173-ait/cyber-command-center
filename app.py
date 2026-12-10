from __future__ import annotations

import platform
import secrets
import socket
import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ccc_core import (
    BASE,
    DATA_DIR,
    execute_plugin,
    install_plugin,
    list_catalog,
    list_installed,
    list_recipes,
    run_chain,
    uninstall_plugin,
)

TOKEN_FILE = DATA_DIR / "access.token"
if not TOKEN_FILE.exists():
    TOKEN_FILE.write_text(secrets.token_urlsafe(32), encoding="utf-8")
TOKEN = TOKEN_FILE.read_text(encoding="utf-8").strip()

app = FastAPI(title="Cyber Command Center", version="2.3.0")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")


class RunRequest(BaseModel):
    tool: str
    target: str = ""
    options: dict[str, Any] = Field(default_factory=dict)
    params: dict[str, Any] = Field(default_factory=dict)


class InstallRequest(BaseModel):
    source: str


class ChainRequest(BaseModel):
    steps: list[dict[str, Any]]
    vars: dict[str, Any] = Field(default_factory=dict)


def auth(token: str | None) -> None:
    if not token or not secrets.compare_digest(token, TOKEN):
        raise HTTPException(401, "Access token required")


@app.get("/", response_class=HTMLResponse)
def home():
    return (BASE / "static" / "index.html").read_text(encoding="utf-8")


@app.get("/api/bootstrap")
def bootstrap(x_toolkit_token: str | None = Header(default=None)):
    auth(x_toolkit_token)
    return {
        "platform": platform.platform(),
        "hostname": socket.gethostname(),
        "python": sys.version.split()[0],
        "tools": list_installed(),
        "catalog": list_catalog(),
        "recipes": list_recipes(),
    }


@app.post("/api/run")
def run_tool(req: RunRequest, x_toolkit_token: str | None = Header(default=None)):
    auth(x_toolkit_token)
    merged: dict[str, Any] = {}
    if req.target:
        merged["target"] = req.target
    merged.update(req.options)
    merged.update(req.params)

    try:
        return execute_plugin(req.tool, merged)
    except KeyError as e:
        raise HTTPException(404, str(e))
    except (ValueError, socket.gaierror) as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(500, str(e))


@app.get("/api/catalog")
def get_catalog(x_toolkit_token: str | None = Header(default=None)):
    auth(x_toolkit_token)
    return {"catalog": list_catalog()}


@app.post("/api/install")
def api_install(req: InstallRequest, x_toolkit_token: str | None = Header(default=None)):
    auth(x_toolkit_token)
    try:
        return install_plugin(req.source)
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(500, str(e))


@app.delete("/api/plugins/{plugin_id}")
def api_uninstall(plugin_id: str, x_toolkit_token: str | None = Header(default=None)):
    auth(x_toolkit_token)
    try:
        return uninstall_plugin(plugin_id)
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))
    except Exception as e:
        raise HTTPException(500, str(e))


@app.post("/api/chain")
def api_chain(req: ChainRequest, x_toolkit_token: str | None = Header(default=None)):
    auth(x_toolkit_token)
    try:
        return {"results": run_chain(req.steps, shared_vars=req.vars)}
    except (ValueError, KeyError) as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(500, str(e))


@app.get("/api/health")
def health():
    return {"ok": True, "version": app.version}
