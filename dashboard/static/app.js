"use strict";
const $ = id => document.getElementById(id);
const token = new URLSearchParams(location.search).get("token") || "";
const headers = token ? {"X-Dashboard-Token": token} : {};
let suites = [], results = [], card = null;

const theme = localStorage.getItem("tp-theme") || "dark";
document.documentElement.dataset.theme = theme;
$("themeBtn").onclick = () => {
  const t = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = t;
  localStorage.setItem("tp-theme", t);
  drawCharts();
};
document.querySelectorAll("nav button").forEach(b => b.onclick = () => {
  document.querySelectorAll("nav button").forEach(x => x.classList.remove("active"));
  b.classList.add("active");
  ["queue","scorecard","charts","runs"].forEach(v =>
    $("view-"+v).classList.toggle("hidden", v !== b.dataset.view));
  if (b.dataset.view === "charts") drawCharts();
});

async function api(path, opts) {
  const r = await fetch(path, {...opts, headers: {...headers,
    "Content-Type": "application/json"}});
  if (!r.ok) throw new Error((await r.json().catch(()=>({}))).error || r.status);
  return r.json();
}
const esc = s => String(s ?? "").replace(/[&<>"]/g,
  c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const cls = s => s >= 85 ? "good" : s >= 60 ? "mid" : "bad";
const COLORS = [1,2,3,4,5,6].map(i => `var(--tp-chart-${i})`);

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

$("addBtn").onclick = async () => {
  const num = id => $(id).value === "" ? null : Number($(id).value);
  try {
    await api("/api/queue", {method: "POST", body: JSON.stringify({
      suite: $("f-suite").value, version: $("f-version").value,
      model: $("f-model").value, endpoint: $("f-endpoint").value,
      backend: $("f-backend").value, harness: $("f-harness").value,
      env_backend: $("f-env").value || null,
      temperature: num("f-temp"), variants: num("f-variants"),
      seed: num("f-seed")})});
    $("addMsg").textContent = "Queued.";
    refreshStatus();
  } catch (e) { $("addMsg").textContent = "Error: " + e.message; }
};
const control = a => api("/api/control",
  {method: "POST", body: JSON.stringify({action: a})}).then(refreshStatus);
$("startBtn").onclick = () => control("start");
$("pauseBtn").onclick = () => control("pause");
$("cancelBtn").onclick = () => control("cancel");

async function queueAction(id, action, delta) {
  await api(`/api/queue/${id}/${action}`,
    {method: "POST", body: JSON.stringify({delta})});
  refreshStatus();
}
window.queueAction = queueAction;

async function refreshStatus() {
  const st = await api("/api/status");
  $("current").textContent = st.current
    ? `Running: ${st.current.suite} ${st.current.version} · ` +
      `${st.current.model} · ${st.elapsed_s ?? 0}s elapsed` +
      (st.paused ? " · (queue paused after this)" : "")
    : (st.paused ? "Paused." : "Idle.");
  $("log").textContent = st.log_tail.join("\n");
  $("log").scrollTop = $("log").scrollHeight;
  $("queueTbl").innerHTML =
    "<tr><th>#</th><th>Suite</th><th>Ver</th><th>Model</th><th>Backend</th>" +
    "<th>Harness</th><th>Env</th><th>Temp</th><th>Var</th><th></th></tr>" +
    st.queue.map((r, i) => `<tr><td>${i+1}</td><td>${esc(r.suite)}</td>` +
      `<td>${esc(r.version)}</td><td>${esc(r.model)}</td>` +
      `<td>${esc(r.backend)}</td><td>${esc(r.harness)}</td>` +
      `<td>${esc(r.env_backend || "-")}</td><td>${r.temperature ?? "-"}</td>` +
      `<td>${r.variants ?? "-"}</td><td>` +
      `<button onclick="queueAction('${r.id}','move',-1)">↑</button> ` +
      `<button onclick="queueAction('${r.id}','move',1)">↓</button> ` +
      `<button onclick="queueAction('${r.id}','remove',0)">✕</button>` +
      `</td></tr>`).join("");
  $("histTbl").innerHTML =
    "<tr><th>Suite</th><th>Ver</th><th>Model</th><th>Status</th>" +
    "<th>Exit</th><th>Duration</th></tr>" +
    st.history.map(r => `<tr><td>${esc(r.suite)}</td><td>${esc(r.version)}</td>` +
      `<td>${esc(r.model)}</td><td class="${r.status==="done"?"good":"bad"}">` +
      `${esc(r.status)}</td><td>${r.exit_code ?? "-"}</td>` +
      `<td>${r.finished && r.started ? Math.round(r.finished-r.started)+"s" : "-"}` +
      `</td></tr>`).join("");
}

async function loadResults() {
  results = await api("/api/results");
  card = await api("/api/scorecard");
  $("scoreTbl").innerHTML =
    "<tr><th>Model</th>" + card.cells.map(c =>
      `<th>${esc(c.replace("aiva_","").replace("_eval",""))}</th>`).join("") +
    "</tr>" + card.models.map(m => `<tr><td><b>${esc(m)}</b></td>` +
      card.cells.map(c => {
        const cell = card.matrix[m][c];
        if (!cell) return `<td class="missing">missing</td>`;
        const gap = cell.core != null && cell.variant != null
          ? ` <span class="muted">gap ${(cell.core-cell.variant).toFixed(1)}</span>` : "";
        return `<td class="${cls(cell.score)}">${cell.score}` +
          (cell.hard_fails ? ` ⚠${cell.hard_fails}` : "") + gap + "</td>";
      }).join("") + "</tr>").join("");
  $("chartCell").innerHTML = card.cells.map(c =>
    `<option>${esc(c)}</option>`).join("");
  $("runsTbl").innerHTML =
    "<tr><th>Date</th><th>Model</th><th>Suite</th><th>Ver</th><th>Score</th>" +
    "<th>Core</th><th>Variant</th><th>Hard fails</th><th>Backend</th>" +
    "<th>Elapsed</th></tr>" +
    [...results].reverse().map(r => `<tr><td>${esc(r.date)}</td>` +
      `<td>${esc(r.model)}</td><td>${esc((r.suite||"").replace("aiva_",""))}</td>` +
      `<td>${esc(r.version)}</td><td class="${cls(r.score)}">${r.score}</td>` +
      `<td>${r.core_score ?? "-"}</td><td>${r.variant_score ?? "-"}</td>` +
      `<td>${r.hard_fails || ""}</td><td>${esc(r.backend || "-")}</td>` +
      `<td>${r.elapsed_s ? Math.round(r.elapsed_s)+"s" : "-"}</td></tr>`).join("");
}

function latestByModelSuite() {
  const map = {};
  for (const r of results) map[r.model + "|" + r.suite + "/" + r.version] = r;
  return Object.values(map);
}
function drawCharts() {
  if (!card) return;
  // radar: axes = cells (cap 12), series = models (cap 6)
  const cells = card.cells.slice(0, 12), models = card.models.slice(0, 6);
  const cx = 260, cy = 210, R = 150;
  const pt = (i, frac) => {
    const a = -Math.PI/2 + i * 2*Math.PI / Math.max(cells.length, 1);
    return [cx + R*frac*Math.cos(a), cy + R*frac*Math.sin(a)];
  };
  let svg = `<svg width="760" height="430" viewBox="0 0 760 430">`;
  [0.25,0.5,0.75,1].forEach(f => {
    svg += `<polygon class="grid" fill="none" points="` +
      cells.map((_,i) => pt(i,f).join(",")).join(" ") + `"/>`;
  });
  cells.forEach((c,i) => {
    const [x,y] = pt(i,1.14);
    svg += `<text x="${x}" y="${y}" text-anchor="middle">` +
      esc(c.replace("aiva_","").replace("_eval","")) + "</text>";
  });
  models.forEach((m,mi) => {
    const pts = cells.map((c,i) => {
      const cell = card.matrix[m][c];
      return pt(i, cell ? cell.score/100 : 0).join(",");
    }).join(" ");
    svg += `<polygon points="${pts}" fill="${COLORS[mi%6]}" ` +
      `fill-opacity="0.15" stroke="${COLORS[mi%6]}" stroke-width="2"/>`;
    svg += `<text x="560" y="${40+mi*20}" fill="${COLORS[mi%6]}">■ ${esc(m)}</text>`;
  });
  $("radar").innerHTML = svg + "</svg>";

  // bars for selected cell
  const cellName = $("chartCell").value || card.cells[0];
  const rows = card.models.map(m => [m, card.matrix[m][cellName]])
    .filter(([,c]) => c).sort((a,b) => b[1].score - a[1].score);
  const bw = 640;
  svg = `<svg width="760" height="${rows.length*30+30}">`;
  rows.forEach(([m,c],i) => {
    svg += `<text x="0" y="${22+i*30}">${esc(m)}</text>` +
      `<rect x="200" y="${10+i*30}" width="${bw*0.62*c.score/100}" height="18" ` +
      `fill="${COLORS[i%6]}"/><text x="${206+bw*0.62*c.score/100}" ` +
      `y="${24+i*30}">${c.score}</text>`;
  });
  $("bars").innerHTML = svg + "</svg>";
  $("chartCell").onchange = drawCharts;

  // pareto scatter score vs elapsed
  const pts = latestByModelSuite().filter(r => r.elapsed_s);
  const maxT = Math.max(...pts.map(r => r.elapsed_s), 1);
  svg = `<svg width="760" height="380" viewBox="0 0 760 380">` +
    `<line class="axis" x1="60" y1="330" x2="720" y2="330"/>` +
    `<line class="axis" x1="60" y1="30" x2="60" y2="330"/>` +
    `<text x="640" y="355">elapsed s →</text>` +
    `<text x="5" y="40">score %</text>`;
  const modelIdx = {};
  pts.forEach(r => {
    if (!(r.model in modelIdx)) modelIdx[r.model] = Object.keys(modelIdx).length;
    const x = 60 + 650 * r.elapsed_s / maxT, y = 330 - 290 * r.score / 100;
    svg += `<circle cx="${x}" cy="${y}" r="5" ` +
      `fill="${COLORS[modelIdx[r.model]%6]}"><title>${esc(r.model)} ` +
      `${esc(r.suite)}/${esc(r.version)} ${r.score}% ${Math.round(r.elapsed_s)}s` +
      `</title></circle>`;
  });
  Object.entries(modelIdx).slice(0,6).forEach(([m,i]) => {
    svg += `<text x="580" y="${45+i*18}" fill="${COLORS[i%6]}">■ ${esc(m)}</text>`;
  });
  $("pareto").innerHTML = svg + "</svg>";
}

loadSuites().then(refreshStatus);
loadResults();
setInterval(refreshStatus, 3000);
setInterval(loadResults, 30000);
