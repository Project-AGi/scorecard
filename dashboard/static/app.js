"use strict";
const $ = id => document.getElementById(id);
const token = new URLSearchParams(location.search).get("token") || "";
const headers = token ? {"X-Dashboard-Token": token} : {};
let suites = [], results = [], card = null, catalog = [], official = [];
let sys = null, runningSince = null, lastStatus = null, optima = {};
let selectedVersions = {}, includedSuites = null;
let modelFilter = "owned", compositeSort = null;

const theme = localStorage.getItem("tp-theme") || "dark";
document.documentElement.dataset.theme = theme;
$("themeBtn").onclick = () => {
  const t = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = t;
  localStorage.setItem("tp-theme", t);
  drawModelCharts(); drawSpark();
};
const VIEWS = ["queue", "custom", "official", "scorecard", "system"];
document.querySelectorAll("nav button").forEach(b => b.onclick = () => {
  document.querySelectorAll("nav button").forEach(x => x.classList.remove("active"));
  b.classList.add("active");
  VIEWS.forEach(v => $("view-" + v).classList.toggle("hidden", v !== b.dataset.view));
  if (b.dataset.view === "scorecard") drawModelCharts();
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
$("f-model").oninput = updateOptimum;
$("f-temp-preset").onchange = updateOptimum;
$("addBtn").onclick = async () => {
  const num = id => $(id).value === "" ? null : Number($(id).value);
  const presetSel = $("f-temp-preset");
  const preset = presetSel.value;
  const fixedTemp = presetSel.selectedOptions[0]?.dataset.temp;
  try {
    const r = await api("/api/queue", {method: "POST", body: JSON.stringify({
      suite: $("f-suite").value, version: $("f-version").value,
      model: $("f-model").value, endpoint: $("f-endpoint").value,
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
      `marked failed. Partial results may be incomplete. ` +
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

async function refreshStatus() {
  let st;
  try { st = await api("/api/status"); } catch (e) { return; }
  lastStatus = st;
  runningSince = st.current && st.current.started ? st.current.started : null;
  $("runningCard").classList.toggle("running", !!st.current);
  $("current").innerHTML = st.current
    ? `<span class="big">${esc(short(st.current.suite))} ${esc(st.current.version)}</span>
       · <b>${esc(st.current.model)}</b> · elapsed <b id="elapsedTick">${fmtDur(st.elapsed_s)}</b>` +
      etaText(st.current) +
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
  $("log").textContent = st.log_tail.join("\n");
  $("log").scrollTop = $("log").scrollHeight;
  const runRow = (r, i, hist) =>
    `<tr class="clickable" onclick="showRun('${r.id}')">` +
    (hist ? "" : `<td>${i + 1}</td>`) +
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
      ? `<td class="${r.status === "done" ? "good" : "bad"}">${esc(r.status)}</td>
         <td>${r.finished && r.started ? fmtDur(r.finished - r.started) : "-"}</td>`
      : `<td><button onclick="queueAction('${r.id}','move',-1,event)">↑</button>
         <button onclick="queueAction('${r.id}','move',1,event)">↓</button>
         <button onclick="queueAction('${r.id}','remove',0,event)">✕</button></td>`) +
    "</tr>";
  $("queueTbl").innerHTML =
    "<tr><th>#</th><th>Suite</th><th>Ver</th><th>Model</th><th>Backend</th>" +
    "<th>Harness</th><th>Env</th><th>Temp</th><th>Var</th><th>Est. duration</th><th></th></tr>" +
    (st.queue.map((r, i) => runRow(r, i, false)).join("") ||
     '<tr><td colspan="11" class="muted">Queue empty.</td></tr>');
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
    ["Scenario set", s.scenario_set || "-"], ["Date", s.date || "-"]];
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
  html += `<p class="muted">Source: ${esc(s.path)} · ` +
    `<a href="/api/result?path=${encodeURIComponent(s.path)}` +
    `${token ? "&token=" + encodeURIComponent(token) : ""}">JSON</a></p>`;
  return html;
}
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
function chosenVersion(suite) {
  const info = suiteList().find(x => x.suite === suite);
  return selectedVersions[suite] || info?.default_version;
}
function cellFor(model, suite) {
  return card?.matrix?.[model]?.[suite + "/" + chosenVersion(suite)] || null;
}
function compositeFor(model) {
  const scores = suiteList()
    .filter(x => !includedSuites || includedSuites.has(x.suite))
    .map(x => cellFor(model, x.suite)).filter(Boolean)
    .map(c => c.score / 100);
  return {score: scores.length
            ? Math.round(1000 * scores.reduce((a, b) => a + b, 0)
                         / scores.length) / 10 : null,
          count: scores.length};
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
    if (modelFilter === "archived") return r.registered && !r.owned;
    // Owned is the working view: owned models plus unregistered ones
    // awaiting a decision. Archived weights stay out of the way.
    return !r.registered || r.owned;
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
      `${model} marked ${owned ? "owned" : "archived"}.`;
    await loadResults();
  } catch (e) {
    $("registryMsg").textContent = "Registry update failed: " + e.message;
  }
}
window.setModelOwned = setModelOwned;
window.setSuiteVersion = (suite, version) => {
  selectedVersions[suite] = version;
  renderScorecard(); drawModelCharts();
};
window.toggleIncludedSuite = (suite, included) => {
  if (!includedSuites)
    includedSuites = new Set(suiteList().map(x => x.suite));
  included ? includedSuites.add(suite) : includedSuites.delete(suite);
  renderScorecard(); drawModelCharts();
};
window.sortComposite = () => {
  compositeSort = compositeSort === "desc" ? "asc" : "desc";
  renderScorecard();
};
document.querySelectorAll("[data-model-filter]").forEach(b =>
  b.onclick = () => {
    modelFilter = b.dataset.modelFilter;
    document.querySelectorAll("[data-model-filter]").forEach(x =>
      x.classList.toggle("active", x === b));
    renderScorecard(); drawModelCharts();
  });
$("latestAllBtn").onclick = () => {
  selectedVersions = {};
  renderScorecard(); drawModelCharts();
};

function renderScorecard() {
  if (!card) return;
  const suites = suiteList();
  const arrow = compositeSort === "desc" ? " ▼"
              : compositeSort === "asc" ? " ▲" : "";
  $("scoreTbl").innerHTML =
    "<tr><th>Model</th>" +
    `<th><button onclick="sortComposite()" title="Sort by composite">` +
    `Composite${arrow}</button><br><span class="muted">mean % (n)</span></th>` +
    suites.map(info => {
      const included = !includedSuites || includedSuites.has(info.suite);
      return `<th class="suiteHead">${esc(short(info.suite))}` +
        `<select aria-label="${esc(info.suite)} version" ` +
        `onchange="setSuiteVersion('${esc(info.suite)}',this.value)">` +
        info.versions.map(v =>
          `<option value="${esc(v)}"` +
          (v === chosenVersion(info.suite) ? " selected" : "") +
          `>${esc(v)}</option>`).join("") + "</select>" +
        `<label><input type="checkbox" ${included ? "checked" : ""} ` +
        `onchange="toggleIncludedSuite('${esc(info.suite)}',this.checked)">` +
        `in composite</label></th>`;
    }).join("") + "</tr>" +
    visibleModels().map(m => {
      const reg = registryState(m);
      const badge = !reg.registered
        ? `<span class="badge unregistered">unregistered</span>`
        : reg.owned ? `<span class="badge owned">owned</span>`
                    : `<span class="badge archived">archived</span>`;
      const toggle = reg.registered && reg.owned
        ? `<button onclick="setModelOwned('${esc(m)}',false,event)">Archive</button>`
        : `<button onclick="setModelOwned('${esc(m)}',true,event)">Mark owned</button>`;
      const archive = !reg.registered
        ? ` <button onclick="setModelOwned('${esc(m)}',false,event)">Mark archived</button>` : "";
      const comp = compositeFor(m);
      return `<tr class="clickable" onclick="selectModel('${esc(m)}')">` +
        `<td class="modelCell"><b>${esc(m)}</b><br>${badge} ${toggle}${archive}` +
        (reg.path ? `<br><span class="muted">${esc(reg.path)}</span>` : "") +
        (reg.notes ? `<br><span class="muted">${esc(reg.notes)}</span>` : "") +
        "</td>" +
        (comp.score == null
          ? `<td class="missing">missing (0)</td>`
          : `<td class="${cls(comp.score)}"><b>${comp.score.toFixed(1)}</b> ` +
            `<span class="muted">(${comp.count})</span></td>`) +
        suites.map(info => {
          const cell = cellFor(m, info.suite);
          if (!cell) return `<td class="missing">missing</td>`;
          const gap = cell.core != null && cell.variant != null
            ? ` <span class="muted">gap ${(cell.core - cell.variant).toFixed(1)}</span>` : "";
          return `<td class="${cls(cell.score)}">${cell.score}` +
            (cell.hard_fails ? ` ⚠${cell.hard_fails}` : "") + gap + "</td>";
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
  const comp = compositeFor(model);
  $("modelSummary").innerHTML =
    `<p><span class="big">${esc(model)}</span> · composite ` +
    `<b>${comp.score == null ? "-" : comp.score.toFixed(1) + "%"}</b> ` +
    `over ${comp.count} included suite(s) · ${mine.length}/${suites.length} ` +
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
}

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
  const h = sys.history, W = 720, H = 160;
  const line = (vals, color, label, y0) => {
    const pts = vals.map((v, i) =>
      `${(i / Math.max(h.length - 1, 1)) * W},${H - (v || 0) / 100 * (H - 20)}`)
      .join(" ");
    return `<polyline points="${pts}" fill="none" stroke="${color}" ` +
      `stroke-width="2"/><text x="4" y="${y0}" fill="${color}">■ ${label}</text>`;
  };
  let svg = `<svg width="760" height="${H + 10}" viewBox="0 0 760 ${H + 10}">`;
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
loadOptima();
loadCatalog();
loadResults();
refreshSystem();
setInterval(refreshStatus, 3000);
setInterval(refreshSystem, 2000);
setInterval(loadResults, 30000);
