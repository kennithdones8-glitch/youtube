"use strict";
let S = null, J = null, open = null, sig = "";
const TABS = { overview: "Overview", content: "Content studio", animation: "Animation studio", library: "Video library", approval: "Approval center", analytics: "Analytics", health: "System health" };
const NAMES = { research: "Research", script: "Script", storyboard: "Storyboard", narration: "Narration", previews: "Scene previews", animation: "Animation", edit: "Editing", quality: "Quality check" };
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => "&#" + c.charCodeAt(0) + ";");
const link = u => /^https:\/\//.test(u || "") ? esc(u) : "#";
const cap = s => s ? s[0].toUpperCase() + s.slice(1) : "";
const gb = n => (n / 1e9).toFixed(0) + " GB";
const dur = s => s < 90 ? Math.round(s) + " sec" : s < 5400 ? Math.round(s / 60) + " min" : (s / 3600).toFixed(1) + " hr";
const when = t => new Date(t * 1000).toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
const media = (j, f) => `/media/${j}/${f}`;

function toast(m) { const t = document.getElementById("toast"); t.textContent = m; t.className = "on"; setTimeout(() => t.className = "", 3500); }
async function post(name, body = {}) {
  const r = await fetch("/api/" + name, { method: "POST", headers: { "X-Studio": "1", "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const d = await r.json();
  toast(d.error || "Done"); sig = ""; await tick(); return d;
}

function stageLine(j) {
  const now = j.stages.find(s => s.status === "running") || j.stages.find(s => s.status === "failed");
  const bars = j.stages.map(s => { const p = s.status === "running" && s.progress ? 100 * s.progress.done / s.progress.total : 0; return `<i class="${s.status}" title="${NAMES[s.name]}: ${s.status}">${p ? `<u style="width:${p}%"></u>` : ""}</i>`; }).join("");
  let t = now ? NAMES[now.name] + (now.status === "failed" ? " stopped: " + now.error : now.progress ? `: ${now.progress.done} of ${now.progress.total}. ${now.progress.note}` : " in progress") : cap(j.status);
  return `<div class="line">${bars}</div><span class="${now?.status === "failed" ? "bad" : "dim"}">${esc(t)}</span>`;
}
const jobRow = j => `<div class="item"><div><h3><a href="#job/${j.id}">${esc(j.title || j.topic)}</a></h3>${stageLine(j)}</div>${j.status === "failed" ? `<button data-do="retry" data-job="${j.id}">Retry</button>` : j.quality ? `<b>${j.quality.score}/100</b>` : ""}</div>`;
const list = (a, none) => a.length ? `<div class="list">${a.map(jobRow).join("")}</div>` : `<p class="dim">${none}</p>`;
const by = (...st) => S.jobs.filter(j => st.includes(j.status));

const V = {
  overview() {
    const wait = by("awaiting approval"), act = by("running", "queued", "paused"), bad = by("failed");
    return `<div class="facts"><div><b>${S.today.finished} of ${S.today.target}</b><span>videos finished today</span></div><div><b>${wait.length}</b><span>waiting for you</span></div><div><b>${S.topics.filter(t => ["candidate", "researched"].includes(t.status)).length}</b><span>topics ready</span></div><div><b>$0</b><span>spent, everything runs on this computer</span></div></div>
      <div class="row"><button class="go" data-do="make">Make the next video</button>${wait.length ? `<a class="btn" href="#approval">Review ${wait.length} finished</a>` : ""}</div>
      <h2>In production</h2>${list(act, "Nothing is being made right now.")}${bad.length ? `<h2>Needs attention</h2>${list(bad)}` : ""}`;
  },
  content() {
    const cats = ["World and geography", "Animals and wildlife", "Ancient civilizations", "History and forgotten events", "Science and discoveries", "Space and astronomy", "Archaeology and ancient technology", "Strange and unbelievable facts"];
    return `<h2>Topics</h2><div class="row"><label for="cat">Category</label><select id="cat">${cats.map(c => `<option>${c}</option>`).join("")}</select><button data-do="discover">Find topics</button></div>
      ${S.topics.length ? `<div class="scroll"><table><tr><th>Topic</th><th class="n">Score</th><th class="n">Curiosity</th><th class="n">Can we show it</th><th class="n">Evidence</th><th>Status</th><th></th></tr>${S.topics.map(t => `<tr><td><b>${esc(t.title)}</b><br><span class="dim">${esc(t.category)}</span></td><td class="n">${t.total}</td><td class="n">${t.scores.curiosity ?? "-"}</td><td class="n">${t.scores.visual ?? "-"}</td><td class="n">${t.scores.confidence ?? "not read yet"}</td><td>${esc(cap(t.status))}</td><td><button data-do="make" data-topic="${t.id}">Make video</button></td></tr>`).join("")}</table></div><p class="dim">Curiosity is the writing model's opinion. Evidence counts the facts actually verified.</p>` : `<div class="empty">No topics yet. Pick a category and choose Find topics.</div>`}
      <h2>Scripts and storyboards</h2>${list(S.jobs.filter(j => j.title), "Scripts appear here once one is written.")}`;
  },
  animation() {
    const h = S.health, jobs = S.jobs.filter(j => j.previews.length);
    return `<h2>Render settings</h2><p>${cap(h.engine)} renderer, ${h.render_width}x${h.render_width * 16 / 9} at ${h.samples} samples, ${30 / h.frame_step} rendered frames a second${h.frame_step > 1 ? ", smoothed to 30" : ""}. Finished files are always 1080x1920. Change these in config.json.</p>
      <h2>Rendering</h2>${list(S.jobs.filter(j => j.stages.some(s => s.name === "animation" && s.status !== "pending")), "No renders yet.")}
      <h2>Scene previews</h2>${jobs.length ? jobs.map(j => `<details ${j === jobs[0] ? "open" : ""}><summary>${esc(j.title || j.topic)}</summary><div class="lib">${j.previews.map(p => `<img loading="lazy" alt="Preview of scene ${p.slice(0, 3)}" src="${media(j.id, "previews/" + p)}">`).join("")}</div></details>`).join("") : `<p class="dim">Previews appear before each full render.</p>`}
      <h2>Asset licences</h2><div class="scroll"><table><tr><th>Asset</th><th>Source</th><th>Licence</th><th>Attribution</th><th>Restrictions</th></tr>${S.assets.map(a => `<tr><td>${esc(a.kind)}</td><td>${esc(a.source)}</td><td>${esc(a.licence)}</td><td>${esc(a.attribution)}</td><td>${esc(a.restrictions)}</td></tr>`).join("")}</table></div>`;
  },
  library() {
    const v = S.jobs.filter(j => j.video);
    return `<h2>Finished videos</h2>${v.length ? `<div class="lib">${v.map(j => `<a href="#job/${j.id}">${j.cover ? `<img loading="lazy" alt="" src="${media(j.id, "cover.jpg")}">` : ""}<h3>${esc(j.title || j.topic)}</h3><span class="dim">${esc(cap(j.status))}${j.quality ? ", " + j.quality.score + "/100" : ""}</span></a>`).join("")}</div>` : `<div class="empty">No finished videos yet.</div>`}`;
  },
  approval() {
    const w = by("awaiting approval");
    return w.length ? `<h2>Waiting for your decision</h2>${w.map(j => `<div class="big" style="margin-bottom:3rem"><video controls playsinline preload="metadata" poster="${media(j.id, "cover.jpg")}" src="${media(j.id, "final.mp4")}"></video><div><h2>${esc(j.title)}</h2>${quality(j.quality)}${decide(j)}<a href="#job/${j.id}">See sources, script and storyboard</a></div></div>`).join("")}` : `<div class="empty">Nothing is waiting for you. Finished videos appear here after they pass the quality check.</div>`;
  },
  analytics() {
    return `<h2>Channel performance</h2><div class="empty"><h3>Not connected to YouTube</h3><p>Views, retention, swipe-away rate and subscribers will show here once a channel is connected. No figures are estimated in the meantime.</p></div>`;
  },
  health() {
    const h = S.health, ok = (b, y, n) => `<span class="${b ? "good" : "bad"}">${b ? y : n}</span>`;
    return `<div class="facts"><div><b>${h.cpu.toFixed(0)}%</b><span>processor, ${h.cores} cores</span></div><div><b>${gb(h.ram_used)}</b><span>memory used of ${gb(h.ram)}</span></div><div><b>${gb(h.disk_free)}</b><span>disk free of ${gb(h.disk)}</span></div><div><b>$0</b><span>production cost</span></div></div>
      <h2>Tools</h2><table><tr><td>Writing model, ${esc(h.model_name)}</td><td>${ok(h.model, "Ready", "Not running. Open the Ollama app.")}</td></tr><tr><td>Narration voice</td><td>${ok(h.voice, "Ready", "Missing. Run scripts/setup.sh")}</td></tr><tr><td>Blender</td><td>${ok(h.blender, "Ready", "Missing. Run scripts/setup.sh")}</td></tr><tr><td>Production</td><td>${S.paused ? "Paused" : S.working ? "Working" : "Idle"}</td></tr></table>
      <h2>Internet use</h2>${S.network.length ? `<div class="scroll"><table><tr><th>Site</th><th>Why</th><th class="n">Requests</th><th class="n">Refused</th><th class="n">Received</th><th>Last</th></tr>${S.network.map(n => `<tr><td>${esc(n.host)}</td><td>${esc(n.purpose)}</td><td class="n">${n.n}</td><td class="n">${n.failed}</td><td class="n">${(n.bytes / 1e6).toFixed(1)} MB</td><td>${when(n.last)}</td></tr>`).join("")}</table></div>` : `<p class="dim">None yet.</p>`}<p class="dim">These are the only sites the studio can contact while it works. It never uploads anything.</p>`;
  },
};
const quality = q => q ? `<p><b>${q.score}/100</b> ${q.passed ? "Passed every required check." : "Did not pass."}</p><div class="scroll"><table>${q.checks.map(c => `<tr><td class="${c.ok ? "good" : c.critical ? "bad" : ""}">${c.ok ? "Pass" : c.critical ? "Fail" : "Note"}</td><td>${esc(c.name)}</td><td class="dim">${esc(c.detail)}</td></tr>`).join("")}</table></div><details><summary>What only you can judge</summary><ul>${q.human.map(h => `<li>${esc(h)}</li>`).join("")}</ul></details>` : "";
const decide = j => `<div class="row"><button class="go" data-do="review" data-job="${j.id}" data-decision="approved">Approve</button><button data-do="review" data-job="${j.id}" data-decision="rejected">Reject</button></div>
  <div class="row"><label for="rv-${j.id}">Redo from</label><select id="rv-${j.id}"><option value="script">Script</option><option value="storyboard">Storyboard</option><option value="narration">Narration</option><option value="animation">Animation</option><option value="edit">Editing</option></select><button data-do="revise" data-job="${j.id}">Request revision</button></div>`;

function jobPage(j) {
  if (!j) return "<p>Loading</p>";
  const st = j.storyboard || [];
  return `<div class="big">${j.video ? `<video controls playsinline preload="metadata" poster="${media(j.id, "cover.jpg")}" src="${media(j.id, "final.mp4")}"></video>` : `<div class="empty">The video appears here when it is finished.</div>`}
    <div><h1>${esc(j.title || j.topic)}</h1><p class="dim">${esc(j.category)}, ${esc(j.status)}, started ${when(j.created)}</p>${stageLine(j)}
    ${j.video ? `<div class="row"><a class="btn" download="${j.id}.mp4" href="${media(j.id, "final.mp4")}">Download video</a><a class="btn" download="${j.id}.jpg" href="${media(j.id, "cover.jpg")}">Download cover</a></div>` : ""}${["awaiting approval", "approved", "rejected"].includes(j.status) ? decide(j) : ""}${quality(j.quality)}</div></div>
    ${st.length ? `<h2>Storyboard</h2><div class="shots">${st.map(s => `<div>${j.previews.includes(s.id + ".png") ? `<img loading="lazy" alt="${esc(s.visual)}" src="${media(j.id, "previews/" + s.id + ".png")}">` : ""}<p>${esc(s.narration)}</p><dl><dt>Scene</dt><dd>${esc(s.visual)}</dd><dt>Milo</dt><dd>${s.host?.on ? (s.host.talk ? "speaks to camera" : "acts it out") + ", " + esc(s.host.mood) : "off screen"}</dd><dt>Camera</dt><dd>${esc(s.camera_move.replace("_", " "))}</dd><dt>Light</dt><dd>${esc(s.lighting)}</dd><dt>Sound</dt><dd>${esc(s.sfx)}</dd><dt>Length</dt><dd>${s.duration ? s.duration.toFixed(1) + " sec" : "set by narration"}</dd><dt>Facts</dt><dd>${s.fact_ids.join(", ")}</dd></dl></div>`).join("")}</div>` : ""}
    <h2>Evidence</h2><div class="list">${j.claims.map(c => `<div><h3>${c.id}. ${esc(c.text)}</h3><span class="${c.status === "corroborated" ? "good" : c.status === "single" ? "" : "bad"}">${esc(c.note || cap(c.status))}</span><blockquote>${esc(c.quote)}</blockquote><a href="${link(c.url)}" target="_blank" rel="noopener noreferrer">${esc(c.source)} (${esc(c.year)})</a></div>`).join("") || "<div>No facts yet.</div>"}</div>
    ${j.description ? `<h2>YouTube description</h2><pre>${esc(j.description)}</pre>` : ""}
    <details><summary>Time spent and log</summary><table>${j.stages.map(s => `<tr><td>${NAMES[s.name]}</td><td>${s.status}</td><td class="n">${dur(s.wall)}</td><td class="n">${s.attempts} tries</td></tr>`).join("")}</table><pre>${j.logs.map(l => `${when(l.ts)}  ${l.stage || ""}  ${esc(l.message)}`).join("\n")}</pre></details>`;
}

function draw() {
  const [tab, id] = (location.hash.slice(1) || "overview").split("/");
  const wait = by("awaiting approval").length;
  document.getElementById("tabs").innerHTML = Object.entries(TABS).map(([k, n]) => `<a href="#${k}" ${k === tab ? 'aria-current="page"' : ""}>${n}${k === "approval" && wait ? `<i>${wait}</i>` : ""}</a>`).join("");
  const [a, ...b] = S.channel.split(" ");
  document.getElementById("ch1").textContent = b.length ? a : ""; document.getElementById("ch2").textContent = b.join(" ") || a;
  document.getElementById("livetext").textContent = S.paused ? "Paused" : S.working ? "Working" : "Idle";
  const p = document.getElementById("pause"); p.textContent = S.paused ? "Resume" : "Pause everything"; p.dataset.do = S.paused ? "resume" : "pause";
  const html = tab === "job" ? jobPage(J?.id === id ? J : null) : (V[tab] || V.overview)();
  const m = document.getElementById("main"), playing = [...m.querySelectorAll("video")].some(v => !v.paused || v.currentTime > 0), busy = m.contains(document.activeElement) && document.activeElement.matches("select,input");
  const key = tab + id + html;
  if (key !== sig && !((playing || busy) && open === location.hash)) { m.innerHTML = html; sig = key; }
  open = location.hash;
}
async function tick() {
  try {
    S = await (await fetch("/api/state")).json();
    const [tab, id] = location.hash.slice(1).split("/");
    if (tab === "job") J = await (await fetch("/api/job/" + id)).json();
    draw();
  } catch { document.getElementById("livetext").textContent = "Studio is closed. Start it again to reconnect."; }
}
document.addEventListener("click", async e => {
  const b = e.target.closest("[data-do]"); if (!b) return;
  const d = b.dataset; b.disabled = true;
  if (d.do === "make") { const r = await post("make", d.topic ? { topic: +d.topic } : {}); if (r.job) location.hash = "job/" + r.job; }
  else if (d.do === "discover") { await post("discover", { category: document.getElementById("cat").value }); toast("Looking for topics. They appear here in a minute or two."); }
  else if (d.do === "revise") await post("review", { job: d.job, decision: "revise", note: document.getElementById("rv-" + d.job).value });
  else await post(d.do, { job: d.job, decision: d.decision });
  b.disabled = false;
});
addEventListener("hashchange", () => { sig = ""; tick().then(() => { document.getElementById("main").focus(); scrollTo(0, 0); }); });
tick(); setInterval(tick, 3000);
