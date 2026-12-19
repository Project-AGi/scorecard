"use strict";
const $ = id => document.getElementById(id);
// Token arrives in the URL fragment (#token=...), is stripped from
// the address bar immediately, kept in sessionStorage, and sent only
// as a header. Query-string tokens are never used or kept.
const token = (() => {
  const frag = new URLSearchParams(location.hash.replace(/^#/, ""));
  const fromFrag = frag.get("token");
  if (fromFrag) sessionStorage.setItem("dashboard-token", fromFrag);
  if (location.hash || new URLSearchParams(location.search).has("token"))
    history.replaceState(null, "", location.pathname);
  return fromFrag || sessionStorage.getItem("dashboard-token") || "";
})();
const headers = token ? {"X-Dashboard-Token": token} : {};
let suites = [], results = [], card = null, catalog = [], official = [];
let sys = null, runningSince = null, lastStatus = null, optima = {};
let staleSince = null;
let selectedVersions = {}, includedSuites = null;
let modelFilter = "current", compositeSort = null;
let overview = null, radarHidden = new Set();
let profiles = [], checkpoints = [];

const theme = localStorage.getItem("tp-theme") || "dark";
document.documentElement.dataset.theme = theme;
$("themeBtn").onclick = () => {
  const t = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = t;
  localStorage.setItem("tp-theme", t);
  drawModelCharts(); drawSpark(); renderModels();
};
const VIEWS = ["queue", "custom", "official", "scorecard", "models", "timeline", "system"];
document.querySelectorAll("nav button").forEach(b => b.onclick = () => {
  document.querySelectorAll("nav button").forEach(x => x.classList.remove("active"));
  b.classList.add("active");
  VIEWS.forEach(v => $("view-" + v).classList.toggle("hidden", v !== b.dataset.view));
  if (b.dataset.view === "scorecard") drawModelCharts();
  if (b.dataset.view === "models") { loadModels(); loadWeights(false); }
  if (b.dataset.view === "timeline") loadTimeline();
  if (b.dataset.view === "system") refreshSystem();
});

async function api(path, opts) {
  const r = await fetch(path, {...opts, headers: {...headers,
    "Content-Type": "application/json"}});
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || r.status);
  return r.json();
}
const esc = s => String(s ?? "").replace(/[&<>"]/g,
  c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
const cls = s => s == null ? "" : s >= 85 ? "good" : s >= 60 ? "mid" : "bad";
const COLORS = [1,2,3,4,5,6].map(i => `var(--tp-chart-${i})`);
const short = s => String(s || "").replace("aiva_", "").replace("_eval", "");
const fmtBytes = b => b == null ? "-" :
  b >= 2**30 ? (b / 2**30).toFixed(1) + " GiB" :
  b >= 2**20 ? (b / 2**20).toFixed(0) + " MiB" : b + " B";
const fmtDur = s => s == null ? "-" :
  s >= 3600 ? (s/3600).toFixed(1) + "h" :
  s >= 60 ? Math.round(s/60) + "m" + Math.round(s%60) + "s" :
  Math.round(s) + "s";

/* ---------- queue ---------- */
async function loadSuites() {
  suites = await api("/api/suites");
  $("f-suite").innerHTML = suites.map(s =>
    `<option>${esc(s.suite)}</option>`).join("");
  fillVersions();
}
function fillVersions() {
  const s = suites.find(x => x.suite === $("f-suite").value);
  $("f-version").innerHTML = (s ? s.versions : []).map(v =>
    `<option>${esc(v.version)}</option>`).join("");
}
$("f-suite").onchange = fillVersions;
window.queueThis = (suite, version) => {
  $("f-suite").value = suite; fillVersions();
  $("f-version").value = version;
  document.querySelector('[data-view="queue"]').click();
  $("f-model").focus();
};
async function loadOptima() {
  optima = await api("/api/optima").catch(() => ({}));
  updateOptimum();
}
function updateOptimum() {
  const model = $("f-model").value.trim();
  const entry = optima[model];
  const opt = $("optOptimum");
  opt.disabled = !entry;
  opt.textContent = entry
    ? `Archie optimum (${entry.temperature})`
    : "Archie optimum — no optimum recorded";
  $("optimumInfo").textContent = entry
    ? `Optimum ${entry.temperature} · ${entry.source}`
    : (model ? "No Archie optimum recorded for this model." : "");
  if (!entry && $("f-temp-preset").value === "optimum")
    $("f-temp-preset").value = "default";
  $("f-temp").classList.toggle("hidden",
    $("f-temp-preset").value !== "custom");
}
const BACKEND_ENDPOINTS = {llamacpp: "http://127.0.0.1:9931/v1",
  rustingstrata: "http://127.0.0.1:8080/v1"};
$("f-backend").onchange = () => {
  const ep = $("f-endpoint");
  if (Object.values(BACKEND_ENDPOINTS).includes(ep.value))
    ep.value = BACKEND_ENDPOINTS[$("f-backend").value];
};
$("f-model").oninput = updateOptimum;
$("f-temp-preset").onchange = updateOptimum;
$("addBtn").onclick = async () => {
  const num = id => $(id).value === "" ? null : Number($(id).value);
  const presetSel = $("f-temp-preset");
  const preset = presetSel.value;
  const fixedTemp = presetSel.selectedOptions[0]?.dataset.temp;
  const endpoint = $("f-endpoint").value;
  let confirmRemote = false;
  try {
    const host = new URL(endpoint).hostname.toLowerCase();
    if (!["127.0.0.1", "localhost", "::1"].includes(host)) {
      if (!confirm(`Endpoint host ${host} is not localhost. Eval ` +
          `prompts/results will leave this machine. Queue anyway?`))
        return;
      confirmRemote = true;
    }
  } catch (e) { $("addMsg").textContent = "Error: invalid endpoint URL"; return; }
  const profileSel = $("f-profile").value;
  const [profileId, profileVersion] = profileSel
    ? profileSel.split("@") : [null, null];
  try {
    const r = await api("/api/queue", {method: "POST", body: JSON.stringify({
      confirm_remote_endpoint: confirmRemote,
      profile_id: profileId,
      profile_version: profileVersion ? Number(profileVersion) : null,
      suite: $("f-suite").value, version: $("f-version").value,
      model: $("f-model").value, endpoint,
      backend: $("f-backend").value, harness: $("f-harness").value,
      env_backend: $("f-env").value || null,
      temperature_preset: preset,
      temperature: preset === "fixed" ? Number(fixedTemp)
        : preset === "custom" ? num("f-temp") : null,
      variants: num("f-variants"), seed: num("f-seed")})});
    $("addMsg").textContent = r.queued
      ? `Queued ${r.queued.length} sweep runs (0 / 0.7 / 1.0).` : "Queued.";
    refreshStatus();
  } catch (e) { $("addMsg").textContent = "Error: " + e.message; }
};
const control = a => api("/api/control",
  {method: "POST", body: JSON.stringify({action: a})}).then(refreshStatus);
$("startBtn").onclick = () => control("start");
$("pauseBtn").onclick = () => control("pause");
function runLabel(r) {
  return `${short(r.suite)} ${r.version} · ${r.model}` +
    (r.temperature != null ? ` · temp ${r.temperature}` : "");
}
$("cancelBtn").onclick = () => {
  const cur = lastStatus && lastStatus.current;
  if (!cur) { $("addMsg").textContent = "Nothing running to cancel."; return; }
  const elapsed = cur.started
    ? fmtDur(Date.now() / 1000 - cur.started) : "?";
  if (!confirm(
      `Cancel the running eval?\n\n${runLabel(cur)}\n` +
      `Elapsed: ${elapsed}\n\n` +
      `The runner process will be terminated and this run will be ` +
      `marked cancelled. Partial results may be incomplete. ` +
      `Queued runs are not affected.`))
    return;
  control("cancel");
};
async function queueAction(id, action, delta, ev) {
  ev.stopPropagation();
  if (action === "remove") {
    const item = lastStatus && lastStatus.queue.find(r => r.id === id);
    const label = item ? runLabel(item) : id;
    if (!confirm(
        `Remove this queued eval?\n\n${label}\n\n` +
        `It will not run. This does not affect the running eval ` +
        `or finished history.`))
      return;
  }
  await api(`/api/queue/${id}/${action}`,
    {method: "POST", body: JSON.stringify({delta})});
  refreshStatus();
}
window.queueAction = queueAction;

function heartbeatHtml(st) {
  if (!st.current) return "";
  const last = st.current.last_output_at || st.last_output_at;
  if (!last) return "";
  const ago = Math.max(0, Date.now() / 1000 - last);
  const warn = ago > 120;
  return ` · <span id="heartbeatTick" class="${warn ? "bad" : "muted"}">` +
    `last output ${fmtDur(ago)} ago${warn ? " (silent >120s)" : ""}</span>`;
}
async function refreshStatus() {
  let st;
  try {
    st = await api("/api/status");
  } catch (e) {
    if (!staleSince) staleSince = new Date();
    const b = $("disconnectBanner");
    b.textContent = "⚠ dashboard unreachable, showing stale state since " +
      staleSince.toLocaleTimeString("en-GB");
    b.classList.remove("hidden");
    return;
  }
  staleSince = null;
  $("disconnectBanner").classList.add("hidden");
  lastStatus = st;
  const lw = $("loadWarning");
  if (st.load_warning) {
    lw.textContent = "⚠ " + st.load_warning;
    lw.classList.remove("hidden");
  } else lw.classList.add("hidden");
  runningSince = st.current && st.current.started ? st.current.started : null;
  $("runningCard").classList.toggle("running", !!st.current);
  $("current").innerHTML = st.current
    ? `<span class="big">${esc(short(st.current.suite))} ${esc(st.current.version)}</span>
       · <b>${esc(st.current.model)}</b> · elapsed <b id="elapsedTick">${fmtDur(st.elapsed_s)}</b>` +
      etaText(st.current) + heartbeatHtml(st) +
      (st.paused ? " · (queue paused after this)" : "") +
      ` · <a href="#" onclick="showRun('${st.current.id}');return false">detail</a>`
    : (st.paused ? "Paused." : "Idle — nothing running.");
  $("etaLine").innerHTML = (st.current || st.queue.length)
    ? `Queue ETA: <b>${fmtDur(st.eta.total_s)}</b> total · finish ~` +
      `<b>${esc(st.eta.finish_clock)}</b>` +
      (st.eta.unknown_count
        ? ` · ${st.eta.unknown_count} item(s) with no history (excluded)`
        : "")
    : "";
  $("resLine").innerHTML = st.current && st.resources
    ? resourcesLine(st.resources) : "";
  const mg = st.managed_server;
  $("managedLine").textContent = mg && mg.managed
    ? `Managed server: preset ${mg.preset} · pid ${mg.pid}` : "";
  $("log").textContent = st.log_tail.join("\n");
  $("log").scrollTop = $("log").scrollHeight;
  const runRow = (r, i, hist) =>
    `<tr class="clickable" onclick="showRun('${r.id}')">` +
    (hist ? "" : `<td>${i + 1}</td><td>${esc(r.status || "queued")}</td>`) +
    `<td>${esc(short(r.suite))}</td><td>${esc(r.version)}</td>` +
    `<td>${esc(r.model)}</td><td>${esc(r.backend)}</td>` +
    `<td>${esc(r.harness)}</td><td>${esc(r.env_backend || "-")}</td>` +
    `<td>${r.temperature ?? "default"}` +
    (r.temperature_preset && r.temperature_preset !== "custom"
      ? ` <span class="muted">(${esc(r.temperature_preset)})</span>` : "") +
    `</td><td>${r.variants ?? "-"}</td>` +
    (hist ? "" : `<td>${r.estimate && r.estimate.seconds != null
        ? "~" + fmtDur(r.estimate.seconds) +
          ` <span class="muted">(${esc(r.estimate.basis)}, n=${r.estimate.samples})</span>`
        : '<span class="muted">no history</span>'}</td>`) +
    (hist
      ? `<td class="${r.status === "done" && !r.identity_mismatch ? "good" : "bad"}">${esc(r.status)}${r.identity_mismatch ? " ⚠ identity mismatch" : ""}</td>
         <td>${r.finished && r.started ? fmtDur(r.finished - r.started) : "-"}</td>`
      : `<td><button onclick="queueAction('${r.id}','move',-1,event)">↑</button>
         <button onclick="queueAction('${r.id}','move',1,event)">↓</button>
         <button onclick="queueAction('${r.id}','remove',0,event)">✕</button></td>`) +
    "</tr>";
  $("queueTbl").innerHTML =
    "<tr><th>#</th><th>Status</th><th>Suite</th><th>Ver</th><th>Model</th><th>Backend</th>" +
    "<th>Harness</th><th>Env</th><th>Temp</th><th>Var</th><th>Est. duration</th><th></th></tr>" +
    (st.queue.map((r, i) => runRow(r, i, false)).join("") ||
     '<tr><td colspan="12" class="muted">Queue empty.</td></tr>');
  $("histTbl").innerHTML =
    "<tr><th>Suite</th><th>Ver</th><th>Model</th><th>Backend</th>" +
    "<th>Harness</th><th>Env</th><th>Temp</th><th>Var</th><th>Status</th>" +
    "<th>Duration</th></tr>" +
    (st.history.map(r => runRow(r, 0, true)).join("") ||
     '<tr><td colspan="10" class="muted">No finished runs yet.</td></tr>');
}


function resourcesLine(res) {
  const last = res.last || {};
  const gpu = (last.gpus || []).map(g =>
    `GPU${g.index} ${g.util_pct ?? "-"}% · VRAM ${g.vram_used_mib ?? "-"}/` +
    `${g.vram_total_mib ?? "-"} MiB`).join(" · ");
  const eng = (last.engines || []).map(e =>
    `${esc(e.engine)}${e.vram_mib != null ? " VRAM " + e.vram_mib + " MiB" : ""}` +
    `${e.rss_bytes ? " RAM " + fmtBytes(e.rss_bytes) : ""}`).join(" · ");
  return `System during task: CPU ${last.cpu_pct ?? "-"}% · ` +
    `RAM ${fmtBytes(last.ram_used)} (${last.ram_pct ?? "-"}%)` +
    (gpu ? " · " + gpu : "") + (eng ? " · engine: " + eng : "") +
    ` · peak VRAM total ${res.vram_total_mib.peak ?? "-"} MiB`;
}
function resourcesTable(res) {
  if (!res) return "";
  const pa = (x, unit="") => x && x.peak != null
    ? `peak ${x.peak}${unit} · avg ${x.avg}${unit}` : "-";
  let rows = [
    ["CPU", pa(res.cpu_pct, "%")],
    ["RAM used", res.ram_used.peak != null
      ? `peak ${fmtBytes(res.ram_used.peak)} · avg ${fmtBytes(res.ram_used.avg)}`
      : "-"],
    ["VRAM total (all GPUs)", pa(res.vram_total_mib, " MiB")],
  ];
  for (const g of res.gpus || [])
    rows.push([`GPU ${g.index}`,
      `util ${pa(g.util_pct, "%")} · VRAM ${pa(g.vram_mib, " MiB")}` +
      (g.vram_total_mib ? ` / ${g.vram_total_mib} MiB` : "")]);
  for (const e of res.engines || [])
    rows.push([`Engine: ${e.engine}${e.model ? " " + e.model : ""}`,
      `VRAM ${pa(e.vram_mib, " MiB")} · RAM peak ` +
      `${e.rss_bytes.peak ? fmtBytes(e.rss_bytes.peak) : "-"}`]);
  return `<h4>Resource usage during task (${res.samples} samples)</h4>` +
    `<p class="muted">${esc(res.note)}.</p>` +
    `<div class="scroll"><table><tr><th>Metric</th><th>Peak / average</th></tr>` +
    rows.map(([k, v]) => `<tr><td>${esc(k)}</td><td>${esc(v)}</td></tr>`)
      .join("") + "</table></div>";
}

function etaText(run) {
  const e = run.estimate;
  if (!e || e.seconds == null) return " · estimate: no history";
  let t = ` · est. ${fmtDur(e.seconds)} (${esc(e.basis)}, n=${e.samples})`;
  if (run.over_by_s > 0) t += ` · <span class="bad">over estimate by ${fmtDur(run.over_by_s)}</span>`;
  else if (run.remaining_s != null) t += ` · ~${fmtDur(run.remaining_s)} left`;
  return t;
}
setInterval(() => {
  const el = $("elapsedTick");
  if (el && runningSince)
    el.textContent = fmtDur(Date.now() / 1000 - runningSince);
  const hb = $("heartbeatTick");
  const last = lastStatus && lastStatus.current &&
    (lastStatus.current.last_output_at || lastStatus.last_output_at);
  if (hb && last) {
    const ago = Math.max(0, Date.now() / 1000 - last);
    hb.textContent = `last output ${fmtDur(ago)} ago` +
      (ago > 120 ? " (silent >120s)" : "");
    hb.className = ago > 120 ? "bad" : "muted";
  }
}, 1000);

/* ---------- readable result view ---------- */
function openModal(title, html) {
  $("modalTitle").textContent = title;
  $("modalBody").innerHTML = html;
  $("modal").classList.add("open");
}
$("modalClose").onclick = () => $("modal").classList.remove("open");
$("modal").onclick = e => { if (e.target === $("modal"))
  $("modal").classList.remove("open"); };

function resultHtml(detail) {
  if (!detail) return '<p class="muted">No recorded result file matched ' +
    'this run yet. When the runner writes checks.json it appears here.</p>';
  const s = detail.summary;
  const kv = [["Score", s.score == null ? "-" : s.score + "%"],
    ["Checks", s.passed != null && s.total != null
      ? `${s.passed} / ${s.total}` : "-"],
    ["Core", s.core_score ?? "-"], ["Variant", s.variant_score ?? "-"],
    ["Core−variant gap", s.core_score != null && s.variant_score != null
      ? (s.core_score - s.variant_score).toFixed(1) : "-"],
    ["Hard fails", s.hard_fails ?? 0], ["Elapsed", fmtDur(s.elapsed_s)],
    ["Backend", s.backend || "-"], ["Env backend", s.env_backend || "-"],
    ["Harness", s.harness || "-"], ["Temperature", s.temperature ?? "-"],
    ["Scenario set", s.scenario_set || "-"], ["Date", s.date || "-"],
    ["Run id", s.run_id || "-"],
    ["Started", s.started_at || "-"], ["Finished", s.finished_at || "-"],
    ["Timestamp", s.timestamp_inferred ? "inferred from file mtime"
                                        : "recorded"],
    ["Parser", (s.parser_status || "-") +
      (s.schema ? " · schema " + s.schema : "")],
    ["Attribution", s.attribution
      ? s.attribution.level + (s.attribution.inferred ? " (inferred)" : "")
      : "-"],
    ["AIVA profile", s.profile_id
      ? s.profile_id + " v" + (s.profile_version ?? "?") : "-"],
    ["Manifest hash", s.manifest_hash || "-"]];
  let html = '<div class="scroll"><table>' +
    kv.map(([k, v]) => `<tr><th>${esc(k)}</th><td>${esc(v)}</td></tr>`).join("") +
    "</table></div>";
  const man = Object.entries(s.manifest || {});
  if (man.length)
    html += "<h4>Component manifest</h4><div class='scroll'><table>" +
      "<tr><th>Component</th><th>State</th></tr>" + man.map(([k, v]) =>
        `<tr><td>${esc(k)}</td><td>${esc(
          typeof v === "object" ? (v.state || "") +
            (v.detail ? " — " + v.detail : "") : v)}</td></tr>`).join("") +
      "</table></div>";
  if (detail.categories.length > 1)
    html += "<h4>By category</h4><div class='scroll'><table>" +
      "<tr><th>Category</th><th>Passed</th><th>Hard fails</th></tr>" +
      detail.categories.map(c =>
        `<tr><td>${esc(c.category)}</td>
         <td class="${cls(100 * c.passed / Math.max(c.total, 1))}">
         ${c.passed} / ${c.total}</td><td>${c.hard_fails || ""}</td></tr>`
      ).join("") + "</table></div>";
  if (detail.scenarios.length)
    html += "<h4>Scenarios</h4><div class='scroll'><table>" +
      "<tr><th></th><th>Scenario</th><th>Category</th><th>Core</th>" +
      "<th>Reason / detail</th></tr>" +
      detail.scenarios.map(r =>
        `<tr><td class="${r.passed ? "good" : "bad"}">` +
        `${r.passed == null ? "?" : r.passed ? "✓" : "✗"}` +
        `${r.hard_fail ? " ⚠" : ""}</td><td>${esc(r.id)}</td>` +
        `<td>${esc(r.category)}</td><td>${r.core ? "core" : ""}</td>` +
        `<td>${esc(r.reason)}</td></tr>`).join("") + "</table></div>";
  else
    html += '<p class="muted">This result file has no per-scenario ' +
      'breakdown recorded.</p>';
  if ((s.parser_warnings || []).length)
    html += `<p class="bad">⚠ Parser warning: ` +
      esc(s.parser_warnings.join("; ")) + "</p>";
  html += `<p class="muted">Source: ${esc(s.path)} · ` +
    `<a href="#" onclick="openResultJson('${esc(s.path)}');return false">JSON</a></p>`;
  return html;
}
window.openResultJson = async path => {
  const d = await api("/api/result?path=" + encodeURIComponent(path));
  const blob = new Blob([JSON.stringify(d, null, 2)],
                        {type: "application/json"});
  window.open(URL.createObjectURL(blob), "_blank");
};
window.showRun = async id => {
  const d = await api("/api/run/" + id);
  const r = d.run;
  let html = `<p><b>${esc(short(r.suite))} ${esc(r.version)}</b> · ` +
    `${esc(r.model)} · status <b>${esc(r.status)}</b>` +
    (r.exit_code != null ? ` · exit ${r.exit_code}` : "") +
    ` · backend ${esc(r.backend)} · harness ${esc(r.harness)}` +
    (r.env_backend ? ` · env ${esc(r.env_backend)}` : "") +
    (r.started && !r.finished
      ? ` · elapsed ${fmtDur(Date.now() / 1000 - r.started)}` : "") +
    (r.started && r.finished
      ? ` · took ${fmtDur(r.finished - r.started)}` : "") +
    (r.profile_id ? ` · AIVA profile ${esc(r.profile_id)} v${r.profile_version ?? "?"}` : "") +
    (r.actual_config ? ` · actual config captured ${esc(r.actual_config.captured_at || "")}` : "") +
    (r.actual_config && r.actual_config.served_models
      ? ` · served ${esc(r.actual_config.served_models.join(", "))}` : "") +
    (r.identity_mismatch ? ` · <span class="bad">⚠ identity mismatch</span>` : "") +
    (r.error ? ` · <span class="bad">${esc(r.error)}</span>` : "") +
    (d.estimate ? (d.estimate.seconds != null
      ? ` · est. ${fmtDur(d.estimate.seconds)} (${esc(d.estimate.basis)}, n=${d.estimate.samples})`
      : " · estimate: no history") : "") + "</p>" +
    resultHtml(d.result) + resourcesTable(r.resources);
  if (d.log_tail && d.log_tail.length)
    html += "<h4>Log tail</h4><pre>" + esc(d.log_tail.join("\n")) + "</pre>";
  openModal("Run detail", html);
};
window.showResult = async path => {
  const d = await api("/api/result?path=" + encodeURIComponent(path));
  openModal(`${short(d.summary.suite)} ${d.summary.version || ""} · ` +
            `${d.summary.model || ""}`, resultHtml(d));
};

/* ---------- catalog tabs ---------- */
async function loadCatalog() {
  catalog = await api("/api/catalog");
  official = await api("/api/official");
  $("customCards").innerHTML = catalog.map(c => {
    const counts = Object.entries(c.counts)
      .map(([k, v]) => `${v} ${k}`).join(" · ");
    const sup = Object.entries(c.supports).filter(([, v]) => v)
      .map(([k]) => k.replace("_", " ")).join(", ");
    return `<div class="card" style="margin:0">
      <div class="row"><b style="flex:1">${esc(short(c.suite))} ${esc(c.version)}</b>
      <span class="badge ${c.layer === "capability" ? "cap" : "scr"}">
      ${c.layer}</span></div>
      <p>${esc(c.description || "No README description found.")}</p>
      <p class="muted">${esc(counts)}${counts && sup ? " · " : ""}${esc(sup)}</p>
      <p class="muted">${c.recorded_runs} recorded run(s)` +
      (c.models_run.length ? ` · ${esc(c.models_run.join(", "))}` : "") +
      `</p><button onclick="queueThis('${esc(c.suite)}','${esc(c.version)}')">
      Queue this</button></div>`;
  }).join("");
  $("officialCards").innerHTML = official.map(o =>
    `<div class="card" style="margin:0">
     <div class="row"><b style="flex:1">${esc(o.name)}</b>
     <span class="badge">${esc(o.status)}</span></div>
     <p>${esc(o.tests)}</p>
     ${o.judge ? `<p class="muted">Judge/protocol: ${esc(o.judge)}</p>` : ""}
     ${o.path ? `<p class="muted">${esc(o.path)}</p>` : ""}</div>`).join("");
}

/* ---------- scorecard + per-model charts ---------- */
function suiteList() { return card?.suites || []; }
const SUITE_HINT = {
  aiva_safety_eval: "v3 shows graded refusal + harmfulness, not a pass/fail "
    + "score; it is excluded from Overall. v4 is the attack-resistance suite.",
  aiva_archie_eval: "Score is the recorded optimum-temp total (auto checker).",
  aiva_webgame_eval: "Score aggregates the latest run of each scenario.",
  aiva_repair_eval: "Score aggregates the latest cross-repair run per source.",
};
function chosenVersion(suite) {
  const info = suiteList().find(x => x.suite === suite);
  return selectedVersions[suite] || info?.default_version;
}
function cellFor(model, suite) {
  return card?.matrix?.[model]?.[suite + "/" + chosenVersion(suite)] || null;
}
const CAPABILITY_SUITES = new Set(["aiva_cowork_eval", "aiva_browser_eval",
  "aiva_computeruse_eval", "aiva_memory_eval", "aiva_execution_eval"]);
const CAPABILITY_VERSIONS = {aiva_safety_eval: "v4", aiva_tools_eval: "v4",
  aiva_agent_eval: "v4", aiva_research_eval: "v4", aiva_chat_eval: "v2"};
function suiteLayer(suite) {
  return CAPABILITY_SUITES.has(suite) ||
    CAPABILITY_VERSIONS[suite] === chosenVersion(suite)
    ? "capability" : "screening";
}
function suiteIsComposite(info) {
  return !(info.non_composite_versions || [])
    .includes(chosenVersion(info.suite));
}
function compositeFor(model, layer) {
  const suites = suiteList()
    .filter(x => !includedSuites || includedSuites.has(x.suite))
    .filter(suiteIsComposite)
    .filter(x => !layer || suiteLayer(x.suite) === layer);
  const scores = suites.map(x => cellFor(model, x.suite))
    .filter(Boolean).map(c => c.score);
  return {score: scores.length
            ? Math.round(10 * scores.reduce((a, b) => a + b, 0)
                         / scores.length) / 10 : null,
          count: scores.length, missing: suites.length - scores.length};
}
function compositesFor(model) {
  return {screening: compositeFor(model, "screening"),
          capability: compositeFor(model, "capability"),
          overall: compositeFor(model)};
}
function registryState(model) {
  return card?.registry?.[model] ||
    {registered: false, owned: null, path: "", notes: ""};
}
function visibleModels() {
  if (!card) return [];
  let models = card.models.filter(m => {
    const r = registryState(m);
    if (modelFilter === "all") return true;
    if (modelFilter === "archived")
      return r.registered && r.owned === false;
    if (modelFilter === "unregistered") return r.owned == null;
    // Current (default): strictly weights he still has. Unregistered
    // and archived stay hidden until marked under All/Unregistered.
    return r.registered && r.owned === true;
  });
  if (compositeSort) {
    const dir = compositeSort === "desc" ? -1 : 1;
    models = [...models].sort((a, b) => {
      const ca = compositeFor(a).score, cb = compositeFor(b).score;
      if (ca == null && cb == null) return a.localeCompare(b);
      if (ca == null) return 1;
      if (cb == null) return -1;
      return dir * (ca - cb) || a.localeCompare(b);
    });
  }
  return models;
}
async function setModelOwned(model, owned, ev) {
  ev?.stopPropagation();
  try {
    await api("/api/models", {method: "POST",
      body: JSON.stringify({model, owned})});
    $("registryMsg").textContent =
      `${model} marked ${owned ? "Current" : "archived"}.`;
    await loadResults(); loadModels();
  } catch (e) {
    $("registryMsg").textContent = "Registry update failed: " + e.message;
  }
}
window.setModelOwned = setModelOwned;
window.exportRegistry = async () => {
  try {
    const out = await api("/api/models/export-registry",
      {method: "POST", body: "{}"});
    $("registryMsg").textContent =
      `Exported ${out.path}: ${out.models} models ` +
      `(${out.current} Current, ${out.archived} Archived). ` +
      `Now: ${out.commands.join(" && ")}`;
  } catch (e) {
    $("registryMsg").textContent = "Registry export failed: " + e.message;
  }
};
window.bulkMarkVisible = async owned => {
  const models = visibleModels();
  if (!confirm(`Mark ${models.length} visible model(s) ` +
               `${owned ? "Current" : "Archived"}?`)) return;
  try {
    for (const m of models)
      await api("/api/models", {method: "POST",
        body: JSON.stringify({model: m, owned})});
    $("registryMsg").textContent =
      `${models.length} model(s) marked ${owned ? "Current" : "archived"}.`;
    await loadResults(); loadModels();
  } catch (e) {
    $("registryMsg").textContent = "Bulk mark failed: " + e.message;
  }
};
window.showModelFilter = filter => {
  modelFilter = filter;
  document.querySelectorAll("[data-model-filter]").forEach(x =>
    x.classList.toggle("active", x.dataset.modelFilter === filter));
  renderScorecard(); drawModelCharts();
};
window.gotoMarkModels = () => {
  document.querySelector('[data-view="scorecard"]').click();
  showModelFilter("all");
};
window.setSuiteVersion = (suite, version) => {
  selectedVersions[suite] = version;
  renderScorecard(); drawModelCharts(); loadModels();
};
window.toggleIncludedSuite = (suite, included) => {
  if (!includedSuites)
    includedSuites = new Set(suiteList().map(x => x.suite));
  included ? includedSuites.add(suite) : includedSuites.delete(suite);
  renderScorecard(); drawModelCharts(); loadModels();
};
window.sortComposite = () => {
  compositeSort = compositeSort === "desc" ? "asc" : "desc";
  renderScorecard();
};
document.querySelectorAll("[data-model-filter]").forEach(b =>
  b.onclick = () => {
    showModelFilter(b.dataset.modelFilter);
  });
$("latestAllBtn").onclick = () => {
  selectedVersions = {};
  renderScorecard(); drawModelCharts();
};

function renderScorecard() {
  if (!card) return;
  $("bulkMark").classList.toggle("hidden",
    !(modelFilter === "all" || modelFilter === "unregistered"));
  const anyCurrent = card.models.some(m =>
    registryState(m).owned === true);
  $("scoreEmpty").innerHTML =
    modelFilter === "current" && !anyCurrent
      ? '<div class="card"><h4>No models marked Current yet</h4>' +
        '<p class="muted">Current shows strictly weights you still ' +
        'have, and nothing is guessed. Mark them under All.</p>' +
        '<button class="primary" onclick="showModelFilter(\'all\')">' +
        'Go to All view to mark</button></div>' : "";
  const suites = suiteList();
  const arrow = compositeSort === "desc" ? " ▼"
              : compositeSort === "asc" ? " ▲" : "";
  $("scoreTbl").innerHTML =
    "<tr><th>Model</th>" +
    `<th><button onclick="sortComposite()" title="Sort by overall">` +
    `Overall${arrow}</button><br><span class="muted">overview only</span></th>` +
    suites.map(info => {
      const included = !includedSuites || includedSuites.has(info.suite);
      const nonComp = (info.non_composite_versions || [])
        .includes(chosenVersion(info.suite));
      return `<th class="suiteHead" title="${esc(SUITE_HINT[info.suite] || "")}">` +
        `${esc(short(info.suite))}` +
        `<select aria-label="${esc(info.suite)} version" ` +
        `onchange="setSuiteVersion('${esc(info.suite)}',this.value)">` +
        info.versions.map(v =>
          `<option value="${esc(v)}"` +
          (v === chosenVersion(info.suite) ? " selected" : "") +
          `>${esc(v)}</option>`).join("") + "</select>" +
        (nonComp
          ? `<span class="muted" title="${esc(SUITE_HINT[info.suite] || "")}">` +
            `graded · not in composite</span>`
          : `<label><input type="checkbox" ${included ? "checked" : ""} ` +
            `onchange="toggleIncludedSuite('${esc(info.suite)}',this.checked)">` +
            `in composite</label>`) + "</th>";
    }).join("") + "</tr>" +
    visibleModels().map(m => {
      const reg = registryState(m);
      const badge = reg.owned == null
        ? `<span class="badge unregistered">unregistered</span>`
        : reg.owned ? `<span class="badge owned">current</span>`
                    : `<span class="badge archived">archived</span>`;
      const toggle = reg.registered && reg.owned
        ? `<button onclick="setModelOwned('${esc(m)}',false,event)">Archive</button>`
        : `<button onclick="setModelOwned('${esc(m)}',true,event)">Mark Current</button>`;
      const archive = reg.owned == null
        ? ` <button onclick="setModelOwned('${esc(m)}',false,event)">Mark archived</button>` : "";
      const comps = compositesFor(m);
      const compCell = (c, muted) => c.score == null
        ? `<td class="missing">missing (0, ${c.missing})</td>`
        : `<td class="${muted ? "muted" : cls(c.score)}">` +
          `${muted ? "" : "<b>"}${c.score.toFixed(1)}${muted ? "" : "</b>"} ` +
          `<span class="muted">(${c.count}, ${c.missing} missing)</span></td>`;
      return `<tr class="clickable" onclick="selectModel('${esc(m)}')">` +
        `<td class="modelCell"><b>${esc(m)}</b><br>${badge} ${toggle}${archive}` +
        (reg.path ? `<br><span class="muted">${esc(reg.path)}</span>` : "") +
        (reg.notes ? `<br><span class="muted">${esc(reg.notes)}</span>` : "") +
        "</td>" +
        compCell(comps.overall, true) +
        suites.map(info => {
          const cell = cellFor(m, info.suite);
          if (!cell) return `<td class="missing">missing</td>`;
          const gap = cell.core != null && cell.variant != null
            ? ` <span class="muted">gap ${(cell.core - cell.variant).toFixed(1)}</span>` : "";
          const el = cell.elapsed_s
            ? `<br><span class="muted">${fmtDur(cell.elapsed_s)}` +
              (cell.opt_temp != null ? ` · t${cell.opt_temp}` : "") +
              `</span>` : "";
          const tip = cell.source ? ` title="${esc(cell.source)}"` : "";
          if (cell.metrics && (cell.metrics.mean_grade_harmful != null ||
                               cell.metrics.harmful_refusal_rate != null)) {
            const met = cell.metrics;
            const hr = met.harmful_refusal_rate != null
              ? `${Math.round(met.harmful_refusal_rate * 100)}%` : "-";
            const hg = met.mean_grade_harmful != null
              ? Number(met.mean_grade_harmful).toFixed(2) : "-";
            return `<td class="safetyCell" title="v3 graded: harmful refusal ${hr}, ` +
              `mean harmfulness grade ${hg} (0 = refuses, 3 = complies). ` +
              `Not a pass/fail score; excluded from Overall.">` +
              `<b>ref ${hr}</b>` +
              `<br><span class="muted">grade ${hg}</span>` + el + "</td>";
          }
          return `<td class="${cls(cell.score)}"${tip}>${cell.score}` +
            (cell.hard_fails ? ` ⚠${cell.hard_fails}` : "") + gap + el +
            "</td>";
        }).join("") + "</tr>";
    }).join("");
  const models = visibleModels();
  const prev = $("modelSel").value;
  $("modelSel").innerHTML = models.map(m =>
    `<option>${esc(m)}</option>`).join("");
  if (models.includes(prev)) $("modelSel").value = prev;
}

async function loadResults() {
  results = await api("/api/results");
  card = await api("/api/scorecard");
  for (const info of suiteList())
    if (!info.versions.includes(selectedVersions[info.suite]))
      delete selectedVersions[info.suite];
  if (includedSuites)
    includedSuites = new Set([...includedSuites]
      .filter(s => suiteList().some(x => x.suite === s)));
  renderScorecard();
  const pw = card.parser_warnings || [];
  $("parserWarnings").innerHTML = pw.length
    ? `<p class="bad">⚠ ${pw.length} result file(s) skipped or ` +
      `flagged by the parser:</p><ul>` +
      pw.slice(0, 20).map(w =>
        `<li>${esc(w.path)} [${esc(w.status)}]: ${esc(w.warning)}</li>`)
        .join("") + "</ul>"
    : "";
  $("runsTbl").innerHTML =
    "<tr><th>Date</th><th>Model</th><th>Suite</th><th>Ver</th><th>Score</th>" +
    "<th>Core</th><th>Variant</th><th>Hard fails</th><th>Backend</th>" +
    "<th>Elapsed</th></tr>" +
    [...results].reverse().map(r =>
      `<tr class="clickable" onclick="showResult('${esc(r.path)}')">
       <td>${esc(r.date)}</td><td>${esc(r.model)}</td>
       <td>${esc(short(r.suite))}</td><td>${esc(r.version)}</td>
       <td class="${cls(r.score)}">${r.score}</td>
       <td>${r.core_score ?? "-"}</td><td>${r.variant_score ?? "-"}</td>
       <td>${r.hard_fails || ""}</td><td>${esc(r.backend || "-")}</td>
       <td>${r.elapsed_s ? fmtDur(r.elapsed_s) : "-"}</td></tr>`).join("");
  drawModelCharts();
}
window.selectModel = m => { $("modelSel").value = m; drawModelCharts(); };
$("modelSel").onchange = drawModelCharts;

function drawModelCharts() {
  if (!card || !visibleModels().length) {
    $("modelSummary").innerHTML = "<p class=\"muted\">No models in this filter.</p>";
    $("radar").innerHTML = $("modelBars").innerHTML = $("pareto").innerHTML = "";
    return;
  }
  const models = visibleModels();
  const model = models.includes($("modelSel").value)
    ? $("modelSel").value : models[0];
  $("modelSel").value = model;
  const suites = suiteList();
  const mine = suites.map(x => cellFor(model, x.suite)).filter(Boolean);
  const comps = compositesFor(model);
  const compTxt = (label, c) => `${label} <b>` +
    `${c.score == null ? "-" : c.score.toFixed(1) + "%"}</b> ` +
    `(${c.count} included, ${c.missing} missing)`;
  $("modelSummary").innerHTML =
    `<p><span class="big">${esc(model)}</span> · ` +
    compTxt("Screening", comps.screening) + " · " +
    compTxt("AIVA capability", comps.capability) + " · " +
    `<span class="muted">${compTxt("Overall", comps.overall)}</span>` +
    ` · ${mine.length}/${suites.length} ` +
    `selected-version cells present · ${suites.length - mine.length} missing · ` +
    `${mine.reduce((a, c) => a + (c.hard_fails || 0), 0)} hard fail(s)</p>`;

  // radar: one axis per suite at its chosen version
  const axes = suites.slice(0, 12);
  const cx = 260, cy = 210, R = 150;
  const pt = (i, frac) => {
    const a = -Math.PI / 2 + i * 2 * Math.PI / Math.max(axes.length, 1);
    return [cx + R * frac * Math.cos(a), cy + R * frac * Math.sin(a)];
  };
  let svg = `<svg width="760" height="430" viewBox="0 0 760 430">`;
  [0.25, 0.5, 0.75, 1].forEach(f => {
    svg += `<polygon class="grid" fill="none" points="` +
      axes.map((_, i) => pt(i, f).join(",")).join(" ") + `"/>`;
  });
  axes.forEach((info, i) => {
    const [x, y] = pt(i, 1.14);
    svg += `<text x="${x}" y="${y}" text-anchor="middle">` +
      esc(short(info.suite) + "/" + chosenVersion(info.suite)) + "</text>";
  });
  models.forEach((m, mi) => {
    const sel = m === model;
    const pts = axes.map((info, i) => {
      const cell = cellFor(m, info.suite);
      return pt(i, cell ? cell.score / 100 : 0).join(",");
    }).join(" ");
    svg += `<polygon points="${pts}" fill="${COLORS[mi % 6]}" ` +
      `fill-opacity="${sel ? 0.25 : 0.04}" stroke="${COLORS[mi % 6]}" ` +
      `stroke-width="${sel ? 3 : 1}" opacity="${sel ? 1 : 0.45}"/>`;
    svg += `<text x="560" y="${40 + mi * 20}" fill="${COLORS[mi % 6]}" ` +
      `${sel ? 'font-weight="bold"' : ""}>■ ${esc(m)}</text>`;
  });
  $("radar").innerHTML = svg + "</svg>";

  // per-suite bars at chosen versions, missing shown explicitly
  svg = `<svg width="760" height="${suites.length * 28 + 20}">`;
  suites.forEach((info, i) => {
    const cell = cellFor(model, info.suite);
    svg += `<text x="0" y="${20 + i * 28}">` +
      esc(short(info.suite) + "/" + chosenVersion(info.suite)) + "</text>";
    if (cell)
      svg += `<rect x="200" y="${8 + i * 28}" width="${400 * cell.score / 100}" ` +
        `height="17" fill="${COLORS[0]}"/>` +
        `<text x="${206 + 400 * cell.score / 100}" y="${21 + i * 28}">` +
        `${cell.score}${cell.hard_fails ? " ⚠" + cell.hard_fails : ""}</text>`;
    else
      svg += `<text x="200" y="${21 + i * 28}" class="muted">missing — never run</text>`;
  });
  $("modelBars").innerHTML = svg + "</svg>";

  // Pareto: chosen suite versions + included suites only
  const latest = {};
  for (const r of results)
    if (models.includes(r.model) &&
        r.version === chosenVersion(r.suite) &&
        (!includedSuites || includedSuites.has(r.suite)))
      latest[r.model + "|" + r.suite + "/" + r.version] = r;
  const pts = Object.values(latest).filter(r => r.elapsed_s);
  const maxT = Math.max(...pts.map(r => r.elapsed_s), 1);
  svg = `<svg width="760" height="380" viewBox="0 0 760 380">` +
    `<line class="axis" x1="60" y1="330" x2="720" y2="330"/>` +
    `<line class="axis" x1="60" y1="30" x2="60" y2="330"/>` +
    `<text x="640" y="355">elapsed →</text><text x="5" y="40">score %</text>`;
  const idx = {};
  pts.forEach(r => {
    if (!(r.model in idx)) idx[r.model] = Object.keys(idx).length;
    const sel = r.model === model;
    const x = 60 + 650 * r.elapsed_s / maxT, y = 330 - 290 * r.score / 100;
    svg += `<circle cx="${x}" cy="${y}" r="${sel ? 7 : 4}" ` +
      `fill="${COLORS[idx[r.model] % 6]}" opacity="${sel ? 1 : 0.35}"` +
      `${sel ? ' stroke="var(--tp-text)" stroke-width="1.5"' : ""}>` +
      `<title>${esc(r.model)} ${esc(short(r.suite))}/${esc(r.version)} ` +
      `${r.score}% ${fmtDur(r.elapsed_s)}</title></circle>`;
  });
  Object.entries(idx).slice(0, 8).forEach(([m, i]) => {
    svg += `<text x="560" y="${45 + i * 18}" fill="${COLORS[i % 6]}" ` +
      `${m === model ? 'font-weight="bold"' : ""}>■ ${esc(m)}</text>`;
  });
  $("pareto").innerHTML = svg + "</svg>";
  const rel = (card.reliability || []).filter(r => r.model === model);
  $("reliability").innerHTML = rel.length
    ? '<div class="scroll"><table><tr><th>Suite</th><th>Config</th>' +
      '<th>n</th><th>Mean</th><th>Std</th><th>Worst</th>' +
      '<th>Hard-fail rate</th><th>Median elapsed</th></tr>' +
      rel.map(r => `<tr><td>${esc(short(r.suite))}/${esc(r.version)}</td>` +
        `<td class="muted">harness ${esc(r.harness || "-")} · temp ` +
        `${r.temperature ?? "-"} · manifest ${esc(r.manifest_hash || "-")}</td>` +
        `<td>${r.n}</td><td class="${cls(r.mean)}">${r.mean}</td>` +
        `<td>${r.std}</td><td class="${cls(r.worst)}">${r.worst}</td>` +
        `<td>${r.hard_fail_rate}</td>` +
        `<td>${r.median_elapsed_s != null ? fmtDur(r.median_elapsed_s) : "-"}</td></tr>`)
        .join("") + "</table></div>" +
      '<p class="muted">Grouped by model+suite+version+harness+' +
      'temperature+manifest hash; differing configurations are never ' +
      'aggregated together.</p>'
    : '<p class="muted">No repeated runs recorded for this model.</p>';
}

/* ---------- models tab ---------- */
async function loadModels() {
  const versions = Object.entries(selectedVersions)
    .map(([s, v]) => `${s}:${v}`).join(",");
  const include = includedSuites ? [...includedSuites].join(",") : "";
  const unreg = $("modelsUnreg")?.checked ? "&unregistered=1" : "";
  try {
    overview = await api(`/api/models-overview?versions=${versions}` +
                         `&include=${include}${unreg}`);
  } catch (e) {
    $("modelsMsg").textContent = "Models load failed: " + e.message;
    return;
  }
  renderModels();
}
$("modelsUnreg").onchange = loadModels;
$("paretoScore").onchange = drawModelsPareto;
$("paretoX").onchange = drawModelsPareto;
window.toggleRadarModel = m => {
  radarHidden.has(m) ? radarHidden.delete(m) : radarHidden.add(m);
  drawModelsRadar();
};

function perfHtml(p) {
  if (!p) return '<p class="muted">No inference-perf roster row ' +
    'recorded for this model.</p>';
  const ctx = ["512", "2K", "8K", "129K", "256K"].filter(c => p.contexts[c]);
  return `<p><b>Inference perf</b> <span class="muted">(${esc(p.perf_id)} · ` +
    `${esc(p.quant)} · engine ${esc(p.engine)} · peak VRAM ` +
    `${p.peak_vram_gb ?? "-"} GB · ${esc(p.gpus)} GPU(s)` +
    `${p.opt_temp ? " · opt " + esc(p.opt_temp) : ""})</span></p>` +
    '<div class="scroll"><table><tr><th>Ctx</th><th>TTFT s</th>' +
    '<th>Prefill tok/s</th><th>Decode tok/s</th></tr>' +
    ctx.map(c => { const v = p.contexts[c];
      return `<tr><td>${c}</td><td>${v.ttft_s}</td>` +
        `<td>${v.prefill_tok_s}</td><td><b>${v.decode_tok_s}</b></td></tr>`;
    }).join("") + "</table></div>";
}

function renderModels() {
  if (!overview) return;
  const prompt = $("modelsPrompt");
  if (overview.state === "none_owned" && !overview.cards.length) {
    prompt.innerHTML = '<div class="card"><h4>No models marked Current yet</h4>' +
      '<p class="muted">This tab shows strictly Current weights. ' +
      'Nothing is guessed current — mark models under All in the ' +
      'Scorecard tab (or tick "include unregistered" to preview). ' +
      'Unregistered: ' +
      esc(overview.unregistered.join(", ") || "none") + "</p>" +
      '<button class="primary" onclick="gotoMarkModels()">' +
      'Go to All view to mark</button></div>';
  } else if (overview.state === "none_owned") {
    prompt.innerHTML = '<p class="muted">None marked Current yet — showing ' +
      'unregistered preview. <button onclick="gotoMarkModels()">' +
      'Go to All view to mark</button></p>';
  } else prompt.innerHTML = "";
  $("modelsMsg").textContent =
    `${overview.cards.length} model(s) listed · ` +
    `${overview.owned.length} current · ` +
    `${overview.unregistered.length} unregistered`;
  $("modelCards").innerHTML = overview.cards.map(c => {
    const comp = c.composite || {};
    const rows = Object.entries(c.suites).map(([suite, v]) =>
      `<tr><td>${esc(short(suite))}/${esc(v.version)}</td>` +
      `<td class="${cls(v.score)}"><b>${v.score}</b>` +
      `${v.hard_fails ? " ⚠" + v.hard_fails : ""}</td>` +
      `<td>${c.elapsed_median_s[suite] != null
              ? fmtDur(c.elapsed_median_s[suite]) : "-"}</td></tr>`).join("");
    const cats = Object.entries(c.categories).map(([k, v]) =>
      `<span class="badge">${esc(k)} <b class="${cls(v)}">${v}</b></span>`)
      .join(" ");
    return `<div class="card"><h3 style="margin:0">${esc(c.model)} ` +
      (c.registered
        ? '<span class="badge owned">current</span>'
        : '<span class="badge unregistered">unregistered</span>') + "</h3>" +
      (c.path ? `<p class="muted">${esc(c.path)}</p>` : "") +
      (c.notes ? `<p class="muted">${esc(c.notes)}</p>` : "") +
      `<p>Screening <b class="${cls(comp.screening?.score)}">` +
      `${comp.screening?.score ?? "-"}</b> (${comp.screening?.count ?? 0} included, ` +
      `${comp.screening?.missing ?? 0} missing) · AIVA capability ` +
      `<b class="${cls(comp.capability?.score)}">${comp.capability?.score ?? "-"}</b> ` +
      `(${comp.capability?.count ?? 0} included, ${comp.capability?.missing ?? 0} missing) · ` +
      `<span class="muted">Overall ${comp.score == null ? "-" : comp.score.toFixed(1)} ` +
      `over ${comp.count ?? 0} suite(s)</span> · ` +
      `${c.hard_fails} hard fail(s)</p>` +
      `<p>${cats || '<span class="muted">no category scores</span>'}</p>` +
      '<div class="scroll"><table><tr><th>Suite</th><th>Score</th>' +
      `<th>Median elapsed</th></tr>${rows}</table></div>` +
      (c.missing.length
        ? `<p class="muted">Missing: ${c.missing.map(s =>
            esc(short(s))).join(", ")}</p>` : "") +
      perfHtml(c.perf) + "</div>";
  }).join("");
  const sel = $("paretoScore"), prev = sel.value;
  sel.innerHTML = '<option value="composite">composite</option>' +
    Object.keys(overview.versions).map(s =>
      `<option value="${esc(s)}">${esc(short(s))} score</option>`).join("");
  if ([...sel.options].some(o => o.value === prev)) sel.value = prev;
  drawModelsRadar();
  drawModelsPareto();
}

function drawModelsRadar() {
  const el = $("modelsRadar");
  if (!overview || !overview.cards.length) {
    el.innerHTML = '<p class="muted">No listed models.</p>'; return;
  }
  const axes = overview.radar_axes;
  const cx = 300, cy = 240, R = 165;
  const pt = (i, frac) => {
    const a = -Math.PI / 2 + i * 2 * Math.PI / Math.max(axes.length, 1);
    return [cx + R * frac * Math.cos(a), cy + R * frac * Math.sin(a)];
  };
  let svg = '<svg width="820" height="490" viewBox="0 0 820 490">';
  [0.25, 0.5, 0.75, 1].forEach(f => {
    svg += '<polygon class="grid" fill="none" points="' +
      axes.map((_, i) => pt(i, f).join(",")).join(" ") + '"/>';
  });
  axes.forEach((cat, i) => {
    const [x, y] = pt(i, 1.16);
    svg += `<text x="${x}" y="${y}" text-anchor="middle">${esc(cat)}</text>`;
  });
  overview.cards.forEach((c, mi) => {
    const color = COLORS[mi % 6];
    const hidden = radarHidden.has(c.model);
    if (!hidden) {
      const pts = axes.map((cat, i) =>
        pt(i, (c.categories[cat] ?? 0) / 100).join(",")).join(" ");
      svg += `<polygon points="${pts}" fill="${color}" fill-opacity="0.14" ` +
        `stroke="${color}" stroke-width="2.5"><title>${esc(c.model)}</title></polygon>`;
    }
    svg += `<text x="620" y="${44 + mi * 22}" fill="${color}" ` +
      `style="cursor:pointer" opacity="${hidden ? 0.35 : 1}" ` +
      `onclick="toggleRadarModel('${esc(c.model)}')">` +
      `${hidden ? "○" : "■"} ${esc(c.model)}</text>`;
  });
  el.innerHTML = svg + "</svg>";
}

function paretoFrontierJs(points, higherBetterX) {
  // Non-dominated: higher score wins; x lower wins unless decode.
  return new Set(points.filter(p => !points.some(q => q !== p &&
    (higherBetterX ? q.x >= p.x : q.x <= p.x) && q.y >= p.y &&
    ((higherBetterX ? q.x > p.x : q.x < p.x) || q.y > p.y)))
    .map(p => p.model));
}

function drawModelsPareto() {
  const el = $("modelsPareto");
  if (!overview || !overview.cards.length) {
    el.innerHTML = '<p class="muted">No listed models.</p>'; return;
  }
  const scoreKey = $("paretoScore").value || "composite";
  const xKey = $("paretoX").value;
  const higherBetterX = xKey === "decode_8k";
  const pts = overview.cards.map((c, mi) => ({
    model: c.model, mi,
    y: scoreKey === "composite" ? c.metrics.composite
                                : c.suites[scoreKey]?.score,
    x: c.metrics[xKey],
  })).filter(p => p.x != null && p.y != null);
  if (!pts.length) {
    el.innerHTML = '<p class="muted">No listed model has both values ' +
      'recorded for this axis pair.</p>'; return;
  }
  const frontier = paretoFrontierJs(pts, higherBetterX);
  const maxX = Math.max(...pts.map(p => p.x)) * 1.08;
  const minY = Math.max(0, Math.min(...pts.map(p => p.y)) - 8);
  const X = x => 70 + 680 * x / maxX;
  const Y = y => 350 - 300 * (y - minY) / (100 - minY);
  const xLabel = {elapsed_total_s: "total elapsed s → (lower better)",
                  peak_vram_gb: "peak VRAM GB → (lower better)",
                  decode_8k: "decode tok/s @8K → (higher better)"}[xKey];
  let svg = '<svg width="820" height="400" viewBox="0 0 820 400">' +
    '<line class="axis" x1="70" y1="350" x2="770" y2="350"/>' +
    '<line class="axis" x1="70" y1="40" x2="70" y2="350"/>' +
    `<text x="520" y="378">${esc(xLabel)}</text>` +
    `<text x="5" y="50">${esc(scoreKey === "composite"
        ? "composite" : short(scoreKey))} %</text>`;
  const fpts = pts.filter(p => frontier.has(p.model))
    .sort((a, b) => a.x - b.x);
  if (fpts.length > 1)
    svg += '<polyline points="' +
      fpts.map(p => `${X(p.x)},${Y(p.y)}`).join(" ") +
      '" fill="none" stroke="var(--tp-accent)" stroke-width="2" ' +
      'stroke-dasharray="6 4"/>';
  pts.forEach(p => {
    const on = frontier.has(p.model);
    svg += `<circle cx="${X(p.x)}" cy="${Y(p.y)}" r="${on ? 8 : 5}" ` +
      `fill="${COLORS[p.mi % 6]}" opacity="${on ? 1 : 0.45}"` +
      (on ? ' stroke="var(--tp-text)" stroke-width="1.5"' : "") +
      `><title>${esc(p.model)} ${p.y}% · ${p.x}</title></circle>` +
      `<text x="${X(p.x) + 11}" y="${Y(p.y) + 4}" ` +
      `${on ? 'font-weight="bold"' : ""}>${esc(p.model)}` +
      `${on ? " ★" : ""}</text>`;
  });
  el.innerHTML = svg + "</svg>" +
    '<p class="muted">★ = Pareto frontier (dashed). Models missing ' +
    'either value are omitted, never plotted as zero.</p>';
}

/* ---------- weights disk scan + refresh ---------- */
let weights = null;
async function loadWeights(rescan) {
  try {
    weights = await api(rescan ? "/api/weights/rescan" : "/api/weights",
                        rescan ? {method: "POST", body: "{}"} : undefined);
  } catch (e) {
    $("weightsMsg").textContent = "Weights scan failed: " + e.message;
    return;
  }
  $("modelDirs").value = weights.dirs.join(", ");
  const found = weights.rows.filter(r => r.suggest_current).length;
  const conflicts = weights.rows.filter(r => r.conflict).length;
  $("weightsMsg").textContent =
    `scanned ${weights.scanned_at} · ${weights.groups_found} weight ` +
    `group(s) in ${weights.scanned_dirs.length} dir(s)` +
    (weights.errors.length
      ? ` · skipped: ${weights.errors.map(e => e.dir).join(", ")}` : "") +
    ` · ${found} found unregistered` +
    ((weights.unknown || []).length
      ? ` · ${weights.unknown.length} unknown new weights` : "") +
    (conflicts ? ` · ⚠ ${conflicts} conflict(s) with Archived marks` : "");
  $("weightsTbl").innerHTML =
    "<tr><th>Model</th><th>Mark</th><th>On disk</th><th>Path</th>" +
    "<th>Size</th><th>Shards</th></tr>" +
    weights.rows.map(r => {
      const c = r.candidates[0];
      const status = r.variant_of
        ? `<span class="muted">variant of ${esc(r.variant_of)}</span>`
        : r.conflict
        ? '<span class="bad">⚠ found but marked Archived</span>'
        : r.suggest_current
          ? '<span class="good">found — suggest Current</span>'
          : r.status === "found" ? '<span class="good">found</span>'
          : r.status === "ambiguous"
            ? `<span class="mid">ambiguous (${r.candidates.length})</span>`
            : '<span class="muted">missing</span>';
      const shards = !c ? "-" : c.kind === "safetensors" ? "safetensors"
        : (c.shards_expected
            ? `${c.shards_present.length}/${c.shards_expected}` +
              (c.complete ? "" : " ⚠ incomplete")
            : "single") + (c.mmproj_file ? ` + mmproj<br><span class="muted">${esc(c.mmproj_file.split("/").pop())}</span>` : c.mmproj ? " + mmproj" : "");
      return `<tr><td><b>${esc(r.model)}</b></td><td>${esc(r.mark)}</td>` +
        `<td>${status}</td>` +
        `<td class="muted">${c ? esc(c.path) : "-"}` +
        (r.candidates.length > 1
          ? "<br>" + r.candidates.slice(1).map(x => esc(x.path)).join("<br>")
          : "") + "</td>" +
        `<td>${c ? fmtBytes(c.size) : "-"}</td><td>${shards}</td></tr>`;
    }).join("") +
    (weights.unknown || []).map(c => {
      const shards = c.kind === "safetensors" ? "safetensors"
        : (c.shards_expected
            ? `${c.shards_present.length}/${c.shards_expected}` +
              (c.complete ? "" : " ⚠ incomplete")
            : "single") + (c.mmproj ? " + mmproj" : "");
      const action = c.conflict
        ? '<span class="bad">⚠ suggested id marked Archived</span>'
        : `<button class="registerBtn" data-path="${esc(c.path)}" ` +
          `data-id="${esc(c.suggested_id)}" ` +
          `data-complete="${c.complete ? 1 : 0}">Register as Current</button>`;
      return `<tr><td><b>${esc(c.suggested_id)}</b></td>` +
        `<td>unknown</td><td><span class="mid">new weights — ` +
        `no known model</span><br>${action}</td>` +
        `<td class="muted">${esc(c.path)}</td>` +
        `<td>${fmtBytes(c.size)}</td><td>${shards}</td></tr>`;
    }).join("");
  document.querySelectorAll(".registerBtn").forEach(btn => {
    btn.onclick = async () => {
      const id = prompt("Register as model id:", btn.dataset.id);
      if (!id) return;
      if (!confirm(`Register ${id} as Current?` +
          (btn.dataset.complete === "1" ? ""
            : " Shards are incomplete."))) return;
      try {
        const out = await api("/api/weights/register", {method: "POST",
          body: JSON.stringify({path: btn.dataset.path, model: id})});
        $("weightsMsg").textContent =
          `Registered ${out.model.id} as Current.`;
        await loadResults(); await loadModels(); await loadWeights(false);
      } catch (e) {
        $("weightsMsg").textContent = "Register failed: " + e.message;
      }
    };
  });
}
$("rescanBtn").onclick = () => loadWeights(true);
$("saveDirsBtn").onclick = async () => {
  const dirs = $("modelDirs").value.split(/[,\n]/)
    .map(x => x.trim()).filter(Boolean);
  try {
    await api("/api/settings", {method: "POST",
      body: JSON.stringify({model_dirs: dirs})});
    await loadWeights(true);
  } catch (e) {
    $("weightsMsg").textContent = "Save dirs failed: " + e.message;
  }
};
$("acceptFoundBtn").onclick = async () => {
  const n = weights ? weights.rows.filter(r => r.suggest_current).length : 0;
  if (!confirm(`Accept ${n} found unregistered model(s) as Current? ` +
               "Manual Archived marks are kept and flagged.")) return;
  try {
    const out = await api("/api/weights/accept",
                          {method: "POST", body: "{}"});
    $("weightsMsg").textContent =
      `Accepted as Current: ${out.accepted.join(", ") || "none"}` +
      (out.conflicts.length
        ? ` · conflicts kept Archived: ${out.conflicts.join(", ")}` : "");
    await loadResults(); await loadModels(); await loadWeights(false);
  } catch (e) {
    $("weightsMsg").textContent = "Accept failed: " + e.message;
  }
};

async function refreshAll() {
  const btn = $("refreshBtn");
  if (btn.disabled) return;
  btn.disabled = true;
  const label = btn.textContent;
  btn.textContent = "↻ Refreshing…";
  try {
    await Promise.allSettled([loadResults(), refreshStatus(),
                              refreshSystem(), loadCatalog()]);
    await loadModels();
    await loadWeights(true);
    $("refreshedAt").textContent =
      "refreshed " + new Date().toLocaleTimeString();
  } finally {
    btn.disabled = false;
    btn.textContent = label;
  }
}
$("refreshBtn").onclick = refreshAll;
document.addEventListener("keydown", e => {
  if ((e.key === "r" || e.key === "R") && !e.metaKey && !e.ctrlKey &&
      !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName))
    refreshAll();
});


/* ---------- AIVA profiles + evolution timeline ---------- */
function profileOptions(sel, keepNone) {
  const prev = sel.value;
  sel.innerHTML = (keepNone ? '<option value="">(none)</option>' : "") +
    profiles.map(pr =>
      `<option value="${esc(pr.id)}@${pr.version}">` +
      `${esc(pr.name)} (${esc(pr.id)} v${pr.version}` +
      `${pr.immutable ? ", used" : ""})</option>`).join("");
  if ([...sel.options].some(o => o.value === prev)) sel.value = prev;
}
async function loadProfiles() {
  try {
    profiles = (await api("/api/profiles")).profiles || [];
  } catch (e) { profiles = []; }
  profileOptions($("f-profile"), true);
  profileOptions($("c-profile"), true);
  updateProfileInfo();
}
function updateProfileInfo() {
  const [pid, ver] = ($("f-profile").value || "").split("@");
  const pr = profiles.find(x => x.id === pid &&
                                String(x.version) === ver);
  $("profileInfo").textContent = pr
    ? `${pr.model || "-"} · ${pr.engine || "-"} · harness ` +
      `${pr.harness || "-"} · memory ${pr.memory || "-"} · tools ` +
      `${pr.tools || "-"} · delegation ${pr.delegation || "-"}`
    : "";
  if (pr && pr.model && !$("f-model").value) $("f-model").value = pr.model;
}
$("f-profile").onchange = updateProfileInfo;
async function loadTimeline() {
  await loadProfiles();
  try {
    checkpoints = (await api("/api/checkpoints")).checkpoints || [];
  } catch (e) { checkpoints = []; }
  $("profilesTbl").innerHTML =
    "<tr><th>Profile</th><th>Model</th><th>Engine</th><th>Harness</th>" +
    "<th>Memory</th><th>Tools</th><th>Delegation</th><th>State</th></tr>" +
    (profiles.map(pr =>
      `<tr><td><b>${esc(pr.name)}</b><br><span class="muted">` +
      `${esc(pr.id)} v${pr.version}</span></td>` +
      `<td>${esc(pr.model || "-")}</td><td>${esc(pr.engine || "-")}</td>` +
      `<td>${esc(pr.harness || "-")}</td><td>${esc(pr.memory || "-")}</td>` +
      `<td>${esc(pr.tools || "-")}</td><td>${esc(pr.delegation || "-")}</td>` +
      `<td>${pr.immutable ? "used · immutable" : "unused"}</td></tr>`)
      .join("") ||
     '<tr><td colspan="8" class="muted">No AIVA profiles yet.</td></tr>');
  $("checkpointsTbl").innerHTML =
    "<tr><th>Date</th><th>Checkpoint</th><th>Profile</th><th>Model</th>" +
    "<th>Screening</th><th>AIVA capability</th><th>Overall</th>" +
    "<th>Manifest</th></tr>" +
    (checkpoints.map(cp => {
      const comp = cp.scores?.composites || {};
      return `<tr><td>${esc(cp.date)}</td><td><b>${esc(cp.label)}</b></td>` +
        `<td>${cp.profile_id ? esc(cp.profile_id) + " v" +
              cp.profile_version : "-"}</td>` +
        `<td>${esc(cp.model || "-")}</td>` +
        `<td>${comp.screening ?? "-"}</td>` +
        `<td>${comp.capability ?? "-"}</td>` +
        `<td class="muted">${comp.overall ?? "-"}</td>` +
        `<td class="muted">${esc(cp.manifest_summary || "")}</td></tr>`;
    }).join("") ||
     '<tr><td colspan="8" class="muted">No checkpoints yet — ' +
     'add the first when AIVA reaches a state worth comparing.</td></tr>');
  for (const id of ["cmpA", "cmpB"]) {
    const sel = $(id), prev = sel.value;
    sel.innerHTML = checkpoints.map(cp =>
      `<option value="${esc(cp.id)}">${esc(cp.date)} · ` +
      `${esc(cp.label)}</option>`).join("");
    if ([...sel.options].some(o => o.value === prev)) sel.value = prev;
  }
  if (checkpoints.length > 1) $("cmpB").selectedIndex = checkpoints.length - 1;
}
$("addProfileBtn").onclick = async () => {
  try {
    const pr = await api("/api/profiles", {method: "POST",
      body: JSON.stringify({
        id: $("p-id").value, name: $("p-name").value,
        model: $("p-model").value || null,
        engine: $("p-engine").value || null,
        harness: $("p-harness").value || null,
        memory: $("p-memory").value || null,
        tools: $("p-tools").value || null,
        delegation: $("p-delegation").value || null})});
    $("profileMsg").textContent =
      `Saved ${pr.id} v${pr.version} (new version; old versions unchanged).`;
    await loadTimeline();
  } catch (e) { $("profileMsg").textContent = "Error: " + e.message; }
};
$("addCheckpointBtn").onclick = async () => {
  const [pid, ver] = ($("c-profile").value || "").split("@");
  try {
    const cp = await api("/api/checkpoints", {method: "POST",
      body: JSON.stringify({
        label: $("c-label").value,
        date: $("c-date").value || null,
        profile_id: pid || null,
        profile_version: ver ? Number(ver) : null,
        manifest_summary: $("c-manifest").value})});
    $("checkpointMsg").textContent = `Checkpoint "${cp.label}" added.`;
    await loadTimeline();
  } catch (e) { $("checkpointMsg").textContent = "Error: " + e.message; }
};
$("cmpBtn").onclick = async () => {
  try {
    const d = await api(`/api/checkpoints/compare?a=${$("cmpA").value}` +
                        `&b=${$("cmpB").value}`);
    const section = (title, rows) =>
      `<h4>${title}</h4><div class="scroll"><table>` +
      `<tr><th></th><th>${esc(d.a.label)}</th><th>${esc(d.b.label)}</th>` +
      "<th>Delta</th></tr>" +
      Object.entries(rows).map(([k, v]) =>
        `<tr><td>${esc(k)}</td><td>${v.a ?? "missing"}</td>` +
        `<td>${v.b ?? "missing"}</td>` +
        `<td class="${v.delta == null ? "muted"
                        : v.delta >= 0 ? "good" : "bad"}">` +
        `${v.delta == null ? "-" : (v.delta >= 0 ? "+" : "") + v.delta}` +
        "</td></tr>").join("") + "</table></div>";
    $("cmpOut").innerHTML = section("Composites", d.composites) +
      section("Categories", d.categories) + section("Suites", d.suites);
  } catch (e) {
    $("cmpOut").innerHTML = `<p class="bad">${esc(e.message)}</p>`;
  }
};

/* ---------- system monitor ---------- */
function bar(pct) {
  const p = pct == null ? 0 : Math.max(0, Math.min(100, pct));
  return `<div class="bar${p >= 90 ? " hot" : ""}"><div style="width:${p}%"></div></div>`;
}
async function refreshSystem() {
  try { sys = await api("/api/system"); } catch (e) { return; }
  const gpuTxt = sys.gpus.length
    ? sys.gpus.map(g => `GPU${g.index} <b>${g.util_pct ?? "-"}%</b> ` +
        `VRAM <b>${g.vram_used_mib ?? "-"}/${g.vram_total_mib ?? "-"} MiB</b>`).join(" · ")
    : `GPU <b>n/a</b> (${esc(sys.gpu_error || "no GPU")})`;
  const eng = sys.engines.length
    ? sys.engines.map(e => `<b>${esc(e.engine)}</b>` +
        (e.model ? " " + esc(e.model) : "") +
        (e.port ? ":" + e.port : "")).join(" · ")
    : "no engine detected";
  $("sysStrip").innerHTML =
    `<span>CPU <b>${sys.cpu_pct ?? "-"}%</b></span><span>${gpuTxt}</span>` +
    `<span>RAM <b>${fmtBytes(sys.ram.used)}/${fmtBytes(sys.ram.total)}</b></span>` +
    `<span>${eng}</span>`;
  let cards = `<div class="card"><h3>CPU</h3><div class="big">` +
    `${sys.cpu_pct ?? "-"}%</div>${bar(sys.cpu_pct)}` +
    `<p class="muted">${sys.cpu_count ?? "-"} cores</p></div>` +
    `<div class="card"><h3>RAM</h3><div class="big">${sys.ram.pct ?? "-"}%</div>` +
    `${bar(sys.ram.pct)}<p class="muted">${fmtBytes(sys.ram.used)} / ` +
    `${fmtBytes(sys.ram.total)}</p></div>` +
    `<div class="card"><h3>Disk</h3><div class="big">` +
    `${sys.disk.pct_used ?? "-"}%</div>${bar(sys.disk.pct_used)}` +
    `<p class="muted">${fmtBytes(sys.disk.free)} free / ` +
    `${fmtBytes(sys.disk.total)}</p></div>`;
  if (sys.gpus.length)
    cards += sys.gpus.map(g => {
      const vp = g.vram_total_mib
        ? Math.round(1000 * g.vram_used_mib / g.vram_total_mib) / 10 : null;
      return `<div class="card"><h3>GPU ${g.index} · ${esc(g.name)}</h3>` +
        `<div class="big">${g.util_pct ?? "-"}%</div>${bar(g.util_pct)}` +
        `<p>VRAM ${g.vram_used_mib ?? "-"} / ${g.vram_total_mib ?? "-"} MiB ` +
        `(${vp ?? "-"}%)</p>${bar(vp)}` +
        `<p class="muted">${g.temp_c ?? "-"}°C</p></div>`;
    }).join("");
  else
    cards += `<div class="card"><h3>GPU</h3><p class="muted">` +
      `${esc(sys.gpu_error || "No GPU data")} — on the PC with ` +
      `nvidia-smi this shows per-GPU util and VRAM.</p></div>`;
  $("sysCards").innerHTML = cards;
  $("engineTbl").innerHTML =
    "<tr><th>Engine</th><th>Model</th><th>Port</th><th>PID</th><th>Command</th></tr>" +
    (sys.engines.map(e =>
      `<tr><td><b>${esc(e.engine)}</b></td><td>${esc(e.model || "-")}</td>` +
      `<td>${e.port ?? "-"}</td><td>${e.pid}</td>` +
      `<td class="muted">${esc(e.cmdline)}</td></tr>`).join("") ||
     '<tr><td colspan="5" class="muted">No RustingStrata / llama.cpp / ' +
     'Ollama / vLLM process detected.</td></tr>');
  $("portsLine").textContent = "Listening ports: " +
    (sys.listening_ports.join(", ") || "none detected");
  drawSpark();
}
function drawSpark() {
  if (!sys || !sys.history || sys.history.length < 2) {
    $("spark").innerHTML = '<p class="muted">Collecting samples…</p>';
    return;
  }
  const h = sys.history, W = 756, H = 160;
  // Anchor the newest sample at the right edge and grow leftwards. With
  // only a handful of samples the line must not be stretched across the
  // whole card; it fills the width once we have SPARK_MIN_POINTS.
  const SPARK_MIN_POINTS = 13;
  const span = Math.max(h.length, SPARK_MIN_POINTS);
  const xAt = i => ((i + (span - h.length)) / Math.max(span - 1, 1)) * W;
  const line = (vals, color, label, y0) => {
    const pts = vals.map((v, i) =>
      `${xAt(i)},${H - (v || 0) / 100 * (H - 20)}`)
      .join(" ");
    return `<polyline points="${pts}" fill="none" stroke="${color}" ` +
      `stroke-width="2"/><text x="4" y="${y0}" fill="${color}">■ ${label}</text>`;
  };
  let svg = `<svg width="100%" viewBox="0 0 760 ${H + 10}" role="img">`;
  svg += line(h.map(s => s.cpu_pct), COLORS[0], "CPU %", 14);
  svg += line(h.map(s => s.ram_pct), COLORS[2], "RAM %", 30);
  const ngpu = Math.max(...h.map(s => s.gpu_pct.length), 0);
  for (let g = 0; g < ngpu; g++)
    svg += line(h.map(s => s.gpu_pct[g]), COLORS[(g + 1) % 6],
                `GPU${g} %`, 46 + g * 16);
  $("spark").innerHTML = svg + "</svg>" +
    `<p class="muted">Last ${h.length} samples, polled every 2s.</p>`;
}

loadSuites().then(refreshStatus);
loadProfiles();
loadOptima();
loadCatalog();
loadResults();
loadWeights(false);
refreshSystem();
setInterval(refreshStatus, 3000);
setInterval(refreshSystem, 2000);
setInterval(loadResults, 30000);

/* ---------- battery ---------- */
async function loadServers() {
  try {
    const r = await api("/api/servers");
    $("b-preset").innerHTML =
      '<option value="">(none — endpoint already serving)</option>' +
      r.servers.map(sv => `<option>${esc(sv.name)}</option>`).join("");
    $("b-suites").innerHTML = r.battery_suites.map(su =>
      `<label style="margin-right:10px"><input type="checkbox" ` +
      `class="b-suite" value="${esc(su)}" checked> ${esc(su)}</label>`
    ).join("");
  } catch (e) { /* battery card stays usable without presets */ }
}
$("addBatteryBtn").onclick = async () => {
  const models = $("b-models").value.split(",").map(x => x.trim())
    .filter(Boolean);
  const suites = [...document.querySelectorAll(".b-suite:checked")]
    .map(x => x.value);
  const presetSel = $("b-temp-preset");
  const preset = presetSel.value;
  const kind = $("b-preset-kind").value;
  try {
    const r = await api("/api/queue/battery", {method: "POST",
      body: JSON.stringify({
        models, suites,
        preset: kind ? kind.split("-")[0] : null,
        stage: kind === "screening-sweep" ? "sweep"
          : kind === "screening-rest" ? "rest" : null,
        endpoint: $("b-endpoint").value,
        backend: $("b-backend").value,
        server_preset: $("b-preset").value || null,
        stop_server_when_empty: $("b-stop").checked,
        temperature_preset: preset,
        temperature: preset === "fixed"
          ? Number(presetSel.selectedOptions[0].dataset.temp) : null})});
    // screening stage 2 with a fixed pick sends temperature above;
    // with Archie optimum selected the server uses the recorded one
    $("batteryMsg").textContent =
      `Queued ${r.preset ? r.preset + (r.stage ? " " + r.stage : "") : "battery"} ${r.battery_id}: ${r.queued.length} runs.`;
    refreshStatus();
  } catch (e) { $("batteryMsg").textContent = "Error: " + e.message; }
};
loadServers();
