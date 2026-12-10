let TOKEN = localStorage.getItem("ccc_token") || "";
const $ = id => document.getElementById(id);

let TOOLS = [];
let CATALOG = [];
let selectedId = null;

async function api(path, opt = {}) {
  const r = await fetch(path, {
    ...opt,
    headers: {
      "Content-Type": "application/json",
      "X-Toolkit-Token": TOKEN,
      ...(opt.headers || {}),
    },
  });
  if (r.status === 401) {
    TOKEN = prompt("ใส่ Access Token จาก data/access.token") || "";
    localStorage.setItem("ccc_token", TOKEN);
    if (!TOKEN) throw Error("Token required");
    return api(path, opt);
  }
  const d = await r.json();
  if (!r.ok) throw Error(d.detail || "Request failed");
  return d;
}

function renderNav() {
  const nav = $("nav");
  nav.innerHTML = TOOLS.map(t => `
    <button class="${t.id === selectedId ? "active" : ""}" data-tool="${t.id}">
      ◈ ${t.name} <small style="opacity:.6">[${t.id}]</small>
    </button>
  `).join("");
  nav.querySelectorAll("button").forEach(b => {
    b.onclick = () => choose(b.dataset.tool);
  });
}

function choose(id) {
  const tool = TOOLS.find(t => t.id === id) || TOOLS[0];
  if (!tool) return;
  selectedId = tool.id;
  document.querySelectorAll("nav button").forEach(b => b.classList.toggle("active", b.dataset.tool === selectedId));

  $("tool-title").textContent = `${tool.name} (${tool.id})`;
  $("tool-desc").textContent = tool.description || "";

  const form = $("params-form");
  if (!tool.params || tool.params.length === 0) {
    form.innerHTML = `<p class="dim" style="font-size:11px">ปลั๊กอินนี้ไม่ต้องกรอกพารามิเตอร์ กด Execute ได้เลย</p>`;
  } else {
    form.innerHTML = tool.params.map(p => {
      const defVal = Array.isArray(p.default) ? p.default.join(",") : (p.default ?? "");
      return `
        <label for="param-${p.name}">${p.label || p.name.toUpperCase()} ${p.required ? "*" : ""}</label>
        <input id="param-${p.name}" data-param="${p.name}" data-type="${p.type || "str"}"
               placeholder="${p.placeholder || ""}" value="${String(defVal).replace(/"/g, "&quot;")}">
      `;
    }).join("");
  }

  $("result").innerHTML = `<span class="dim">CMD: ccc ${tool.id} ...</span>`;
}

function renderCatalog() {
  const el = $("catalog-list");
  if (!CATALOG.length) {
    el.innerHTML = `<span class="dim">No catalog plugins</span>`;
    return;
  }
  el.innerHTML = CATALOG.map(c => `
    <div class="envrow" style="align-items:center">
      <div>
        <b>${c.name}</b> <span class="dim">(${c.id})</span>
        <div class="dim" style="font-size:10px">${c.description}</div>
      </div>
      <button onclick="${c.installed ? `removePlugin('${c.id}')` : `installPlugin('${c.id}')`}"
              style="background:#202d37;color:${c.installed ? "#e8cf91" : "#b4ee69"};border:1px solid #273642;border-radius:5px;padding:6px 10px;font:10px var(--mono);cursor:pointer">
        ${c.installed ? "REMOVE" : "INSTALL"}
      </button>
    </div>
  `).join("");
}

window.installPlugin = async (id) => {
  $("result").textContent = `Installing plugin '${id}'…`;
  try {
    const res = await api("/api/install", { method: "POST", body: JSON.stringify({ source: id }) });
    $("result").textContent = JSON.stringify(res, null, 2);
    await refresh(id);
  } catch (e) {
    $("result").textContent = "ERROR: " + e.message;
  }
};

window.removePlugin = async (id) => {
  $("result").textContent = `Removing plugin '${id}'…`;
  try {
    const res = await api(`/api/plugins/${id}`, { method: "DELETE" });
    $("result").textContent = JSON.stringify(res, null, 2);
    await refresh();
  } catch (e) {
    $("result").textContent = "ERROR: " + e.message;
  }
};

$("run").onclick = async () => {
  const tool = TOOLS.find(t => t.id === selectedId);
  if (!tool) return;

  const params = {};
  document.querySelectorAll("#params-form input[data-param]").forEach(inp => {
    const val = inp.value.trim();
    if (val !== "") params[inp.dataset.param] = val;
  });

  $("run").disabled = true;
  $("run").textContent = "RUNNING…";
  $("result").textContent = "Executing plugin…";
  try {
    const d = await api("/api/run", {
      method: "POST",
      body: JSON.stringify({ tool: selectedId, params }),
    });
    $("result").textContent = JSON.stringify(d, null, 2);
  } catch (e) {
    $("result").textContent = "ERROR: " + e.message;
  } finally {
    $("run").disabled = false;
    $("run").textContent = "▶ EXECUTE PLUGIN";
  }
};

$("copy").onclick = async () => {
  try {
    await navigator.clipboard.writeText($("result").textContent);
    $("copy").textContent = "COPIED";
    setTimeout(() => ($("copy").textContent = "COPY"), 1200);
  } catch (e) {}
};

async function refresh(focusId = null) {
  const d = await api("/api/bootstrap");
  TOOLS = d.tools || [];
  CATALOG = d.catalog || [];
  if (focusId && TOOLS.some(t => t.id === focusId)) {
    selectedId = focusId;
  } else if (!selectedId || !TOOLS.some(t => t.id === selectedId)) {
    selectedId = TOOLS[0]?.id || null;
  }
  renderNav();
  renderCatalog();
  if (selectedId) choose(selectedId);
  $("environment").innerHTML = [
    ["Platform", d.platform],
    ["Hostname", d.hostname],
    ["Python", d.python],
    ["Installed plugins", TOOLS.length],
    ["CMD usage", "ccc list | ccc catalog | ccc install <id>"],
  ].map(x => `<div class="envrow"><span>${x[0]}</span><b>${x[1]}</b></div>`).join("");
}

refresh().catch(e => {
  $("environment").textContent = e.message;
});
