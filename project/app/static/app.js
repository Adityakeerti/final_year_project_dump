// Hire Sense recruiter page: plain JS, talks only to the local JSON API (no login, no external requests).
const $ = (id) => document.getElementById(id);
const titleCase = (s) => String(s).replace(/\b\w/g, (c) => c.toUpperCase());
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
let samples = [], pools = [], last = null;

const FEATURE_LABELS = {
  cov_must: "Must-have coverage", cov_duty: "Responsibilities coverage", cov_nice: "Nice-to-have coverage",
  cov_recent: "Recent-role coverage", neg: "'Not a fit' match (lowers score)", bm25: "Keyword match (BM25)",
  skill_ev: "Skills shown in work history", exp_fit: "Experience fit", constraint: "Location / notice / work mode",
};

async function api(path, body) {
  const r = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : (data.detail?.[0]?.msg || `HTTP ${r.status}`));
  return data;
}

function showError(msg) { const e = $("error"); e.textContent = msg; e.hidden = !msg; }

async function refreshPools() {
  pools = await api("/api/pools");
  const sel = $("pool"), cur = sel.value;
  sel.innerHTML = pools.map((p) => `<option value="${esc(p.key)}">${esc(p.label)}${p.status === "ready" ? "" : " — " + esc(p.status)}</option>`).join("");
  if (cur) sel.value = cur;
  const ready = pools.filter((p) => p.status === "ready").length;
  $("status").textContent = ready === pools.length ? "All candidate pools ready" : `Preparing candidate pools… (${ready}/${pools.length} ready)`;
  if (ready < pools.length && !pools.some((p) => p.status === "error")) setTimeout(refreshPools, 3000);
}

async function init() {
  try {
    await refreshPools();
    samples = await api("/api/sample-jobs");
    $("sample").innerHTML += samples.map((s, i) => `<option value="${i}">${esc(s.title)} (${esc(s.pool)})</option>`).join("");
    // demo shortcuts: /?sample=0&run=1&open=1 loads a sample job, ranks it and opens the first candidate
    const q = new URLSearchParams(location.search);
    if (q.has("sample") && samples[q.get("sample")]) {
      $("sample").value = q.get("sample");
      $("sample").dispatchEvent(new Event("change"));
      if (q.get("run") === "1") {
        await waitForPool($("pool").value);
        await runRank();
        if (q.get("open") === "1" && last?.results.length) await openDrawer(last.results[0]);
      }
    }
  } catch (e) { $("status").textContent = "API not reachable"; showError(e.message); }
}

$("sample").addEventListener("change", (ev) => {
  const s = samples[ev.target.value];
  if (!s) return;
  $("jd").value = s.text;
  $("pool").value = s.pool;
});

$("file").addEventListener("change", async (ev) => {
  const f = ev.target.files[0];
  if (f) { $("jd").value = await f.text(); $("sample").value = ""; }
  ev.target.value = "";
});

async function waitForPool(key) {
  for (let i = 0; i < 120 && pools.find((p) => p.key === key)?.status !== "ready"; i++) {
    await new Promise((r) => setTimeout(r, 2000));
    pools = await api("/api/pools");
  }
}

$("rank").addEventListener("click", () => runRank());

async function runRank() {
  showError("");
  const btn = $("rank");
  btn.disabled = true; btn.textContent = "Ranking…";
  try {
    last = await api("/api/rank", { jd_text: $("jd").value, pool: $("pool").value, top_n: +$("topn").value });
    renderJob(last.job);
    renderTable(last);
  } catch (e) { showError(e.message); }
  finally { btn.disabled = false; btn.textContent = "Rank candidates"; }
}

function renderJob(j) {
  const range = j.yoe_min != null ? `${j.yoe_min}${j.yoe_max != null ? "–" + j.yoe_max : "+"} years` : "not stated";
  const facts = [["Title", j.title || "—"], ["Experience", range], ["Location", titleCase(j.locations.join(", ")) || "any"],
    ["Work mode", j.work_modes.join(", ") || "any"], ["Max notice", j.notice_max_days != null ? j.notice_max_days + " days" : "not stated"]];
  $("job-facts").innerHTML = facts.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join("");
  const groups = [["must", "Must have"], ["duty", "Responsibilities"], ["nice", "Nice to have"], ["not", "Not a fit"]];
  let html = groups.filter(([k]) => j.requirements[k].length).map(([k, label]) =>
    `<div class="req-group"><b>${label} (${j.requirements[k].length})</b><ul>${j.requirements[k].map((r) => `<li>${esc(r)}</li>`).join("")}</ul></div>`).join("");
  const skills = [...j.skills_must, ...j.skills_nice];
  if (skills.length) html += `<div class="req-group"><b>Skills recognised</b><div class="chips">${skills.map((s) => `<span class="chip">${esc(s)}</span>`).join("")}</div></div>`;
  $("job-reqs").innerHTML = html;
  $("job").hidden = false;
}

const fitClass = (f) => ({ "Strong match": "strong", "Good fit": "good", "Partial fit": "partial" }[f] || "weak");

function renderTable(res) {
  const top = res.results[0]?.score || 1;
  $("tbody").innerHTML = res.results.map((r, i) => `
    <tr data-i="${i}">
      <td class="num">${r.rank}</td>
      <td class="cand"><b>${esc(r.name || "—")}</b><small>${esc(r.candidate_id)}</small></td>
      <td><span class="tag ${fitClass(r.fit)}">${esc(r.fit)}</span><br><small>${r.requirements_met}/${r.requirements_total} key reqs</small></td>
      <td class="num">${r.score.toFixed(3)}<div class="bar"><span style="width:${Math.max(0, Math.min(100, (r.score / top) * 100))}%"></span></div></td>
      <td class="num">${r.years ?? "—"}</td>
      <td>${esc(r.location) || "—"}</td>
      <td>${r.integrity_flags.length ? r.integrity_flags.map((f) => `<span class="tag flag">${esc(f.replaceAll("_", " "))}</span>`).join(" ") : '<span class="tag clear">none</span>'}</td>
      <td><small>${esc(r.availability)}</small></td>
    </tr>`).join("");
  $("table").hidden = false;
  $("export").disabled = false;
  $("meta").textContent = `Top ${res.results.length} of ${res.pool_size.toLocaleString()} candidates · ranked in ${(res.elapsed_ms / 1000).toFixed(1)} s`;
}

$("tbody").addEventListener("click", (ev) => {
  const tr = ev.target.closest("tr");
  if (tr) openDrawer(last.results[+tr.dataset.i]);
});

async function openDrawer(r) {
  $("d-title").textContent = `#${r.rank} · ${r.name || r.candidate_id}`;
  const feats = Object.entries(FEATURE_LABELS).map(([k, label]) =>
    `<div class="feat"><span>${label}</span><div class="bar"><span style="width:${Math.max(0, Math.min(1, r[k])) * 100}%"></span></div><span class="num">${r[k].toFixed(2)}</span></div>`).join("");
  let html = `<h3>Why this candidate</h3><div class="explain">${esc(r.explanation)}</div>`;
  if (r.gaps.length) html += `<h3>Requirements not evidenced</h3><ul>${r.gaps.map((g) => `<li>${esc(g)}</li>`).join("")}</ul>`;
  html += `<h3>Score breakdown</h3>${feats}`;
  $("d-body").innerHTML = html + `<h3>Profile</h3><p class="footnote">Loading profile…</p>`;
  $("drawer").hidden = false;
  try {
    const c = await api(`/api/candidates/${encodeURIComponent(last.pool)}/${encodeURIComponent(r.candidate_id)}`);
    $("d-body").innerHTML = html + profileHtml(c);
  } catch (e) { $("d-body").innerHTML = html + `<p class="error">${esc(e.message)}</p>`; }
}

function profileHtml(c) {
  let h = "<h3>Integrity checks</h3>" + (c.integrity_flags.length
    ? `<ul>${c.integrity_flags.map((f) => `<li><span class="tag flag">${f.severity === 2 ? "high" : "review"}</span> ${esc(f.message)}</li>`).join("")}</ul>`
    : "<p class='footnote'>No inconsistencies found.</p>");
  if (c.summary) h += `<h3>Summary</h3><p>${esc(c.summary)}</p>`;
  h += "<h3>Experience</h3>" + (c.experiences.length ? c.experiences.map((e) => `
    <div class="job-item"><b>${esc(e.title || "Role")}</b> · ${esc(e.company)}<br>
    <small>${esc(e.start || "?")} – ${e.is_current ? "present" : esc(e.end || "?")}</small>
    ${e.description ? `<p>${esc(e.description)}</p>` : ""}</div>`).join("") : "<p class='footnote'>None listed.</p>");
  if (c.skills.length) h += `<h3>Listed skills</h3><div class="chips">${c.skills.map((s) => `<span class="chip">${esc(s.name)}${s.proficiency ? " · " + esc(s.proficiency) : ""}</span>`).join("")}</div>`;
  if (c.education.length) h += `<h3>Education</h3><ul>${c.education.map((e) => `<li>${esc([e.degree, e.field_of_study].filter(Boolean).join(", "))} — ${esc(e.institution)}</li>`).join("")}</ul>`;
  if (c.note) h += `<p class="footnote">${esc(c.note)}</p>`;
  return h;
}

$("d-close").addEventListener("click", () => { $("drawer").hidden = true; });
document.addEventListener("keydown", (e) => { if (e.key === "Escape") $("drawer").hidden = true; });

$("export").addEventListener("click", () => {
  const cols = ["rank", "candidate_id", "name", "fit", "score", "years", "location", "integrity_flags", "availability", "explanation"];
  const cell = (v) => `"${String(Array.isArray(v) ? v.join(" ") : v ?? "").replaceAll('"', '""')}"`;
  const csv = [cols.join(","), ...last.results.map((r) => cols.map((k) => cell(r[k])).join(","))].join("\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
  a.download = "hiresense_shortlist.csv";
  a.click();
});

init();
