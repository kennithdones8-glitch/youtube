"use strict";
let S = null, J = null, open = null, sig = "";
const TABS = { overview: "Overview", content: "Content studio", animation: "Animation studio", library: "Video library", approval: "Approval center", calendar: "Posting calendar", analytics: "Analytics", health: "System health" };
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
    return `<div class="facts"><div><b>${S.stock.ready}</b><span>approved, ready to post</span></div><div><b>${wait.length + S.stock.scripts}</b><span>waiting for you</span></div><div><b>${S.topics.filter(t => ["candidate", "researched"].includes(t.status)).length}</b><span>topics ready</span></div><div><b>$0</b><span>spent, everything runs on this computer</span></div></div>
      <div class="row"><button class="go" data-do="make">Make the next video</button><button data-do="autopilot" data-on="${S.autopilot ? "" : "1"}" aria-pressed="${S.autopilot}">Autopilot is ${S.autopilot ? "on" : "off"}</button>${wait.length + S.stock.scripts ? `<a class="btn" href="#approval">Review ${wait.length + S.stock.scripts}</a>` : ""}</div>
      <p class="dim">${S.autopilot ? `Autopilot keeps up to ${S.rhythm.stock} videos in the works while the studio is open. You approve each script and each video, and ${S.youtube.posting ? "approved videos are posted at their time" : "nothing is posted for you"}.` : "Turn autopilot on and it finds stories, writes scripts for your OK, and renders the ones you approve."}</p>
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
    const sc = by("script review");
    const scripts = sc.length ? `<h2>Scripts to read</h2><p class="dim">Nothing is recorded or rendered until you approve the script.</p><div class="list">${sc.map(j => `<div><h3><a href="#job/${j.id}">${esc(j.title || j.topic)}</a></h3><ol>${(j.lines || []).map(l => `<li>${esc(l)}</li>`).join("")}</ol><div class="row"><button class="go" data-do="script" data-job="${j.id}" data-decision="approved">Approve script</button><button data-do="script" data-job="${j.id}" data-decision="rewrite">Write it again</button><button data-do="script" data-job="${j.id}" data-decision="rejected">Skip this story</button></div></div>`).join("")}</div>` : "";
    return scripts + (w.length ? `<h2>Finished videos to decide on</h2>${w.map(j => `<div class="big" style="margin-bottom:3rem"><video controls playsinline preload="metadata" poster="${media(j.id, "cover.jpg")}" src="${media(j.id, "final.mp4")}"></video><div><h2>${esc(j.title)}</h2>${quality(j.quality)}${decide(j)}<a href="#job/${j.id}">See sources, script and storyboard</a></div></div>`).join("")}` : scripts ? "" : `<div class="empty">Nothing is waiting for you. Scripts and finished videos appear here for your OK.</div>`);
  },
  calendar() {
    const c = S.calendar, t = [...c.upcoming];
    return `<h2>Coming up</h2><p class="dim">${S.rhythm.days.join(", ")} at ${esc(S.rhythm.time)}. Change this in config.json. ${S.youtube.posting ? "Each approved video is sent to YouTube up to two days early and goes public at its time." : "For now you post each video yourself; then paste its link here so its numbers can be followed."}</p>${posting()}
      ${t.length ? `<div class="list">${t.map(v => `<div><h3>${when(v.at)}: <a href="#job/${v.job}">${esc(v.title)}</a></h3><div class="row"><a class="btn" download="${v.job}.mp4" href="${media(v.job, "final.mp4")}">Download video</a><a class="btn" href="https://studio.youtube.com" target="_blank" rel="noopener noreferrer">Open YouTube Studio</a><button data-do="copy" data-text="${esc(v.title)}">Copy title</button><button data-do="copy" data-text="${esc(v.description)}">Copy description</button><label for="pl-${v.job}">Link after posting</label><input id="pl-${v.job}" placeholder="youtube.com/shorts/…"><button data-do="posted" data-job="${v.job}">Mark as posted</button></div></div>`).join("")}</div>` : `<div class="empty">No approved videos are ready. The next slot is ${when(c.next_slot)}.</div>`}
      <h2>Posted</h2>${c.posted.length ? `<div class="list">${c.posted.map(p => `<div><a href="https://www.youtube.com/shorts/${esc(p.video)}" target="_blank" rel="noopener noreferrer">${esc(p.title)}</a> <span class="dim">${when(p.at)}</span></div>`).join("")}</div>` : `<p class="dim">Nothing posted yet.</p>`}`;
  },
  analytics() {
    const y = S.youtube, num = n => n == null ? "-" : Number(n).toLocaleString();
    const err = y.error ? `<p class="bad">${esc(y.error)}</p>` : "";
    if (y.synced) {
      const D = y.days, top = Math.max(1, ...D.map(d => d[1])), w = D.length ? 840 / D.length : 0;
      const nice = d => new Date(d + "T12:00").toLocaleDateString([], { month: "short", day: "numeric" });
      const bar = ([d, v], i) => { const h = v ? Math.max(2, 150 * v / top) : 0, bw = Math.min(24, w - 2), x = i * w + (w - bw) / 2, r = Math.min(4, h, bw / 2); return `<g class="b" tabindex="0" role="img" aria-label="${nice(d)}: ${num(v)} views" data-tip="${nice(d)}: ${num(v)} views"><rect x="${i * w}" y="0" width="${w}" height="170" fill="transparent"/>${h ? `<path d="M${x} 170v${-(h - r)}q0 ${-r} ${r} ${-r}h${bw - 2 * r}q${r} 0 ${r} ${r}v${h - r}z"/>` : ""}</g>`; };
      const chart = D.length ? `<figure><p id="tip" class="dim" aria-live="polite">Busiest day: ${num(top)} views</p><svg viewBox="0 0 840 196" role="group" aria-label="Views a day"><line x1="0" x2="840" y1="170" y2="170"/>${D.map(bar).join("")}<text x="0" y="190">${nice(D[0][0])}</text><text x="840" y="190" text-anchor="end">${nice(D[D.length - 1][0])}</text></svg></figure>
        <details><summary>Views a day as a table</summary><table><tr><th>Day</th><th class="n">Views</th></tr>${D.map(d => `<tr><td>${nice(d[0])}</td><td class="n">${num(d[1])}</td></tr>`).join("")}</table></details>` : `<p class="dim">YouTube has no daily numbers yet. They usually lag by a day or two.</p>`;
      return `${err}<div class="facts"><div><b>${num(y.subs)}</b><span>subscribers</span></div><div><b>${num(y.views28)}</b><span>views, last 28 days</span></div><div><b>${num(y.views)}</b><span>views in total</span></div><div><b>${num(y.count)}</b><span>videos</span></div></div>
        <div class="row"><button data-do="sync">Refresh now</button><span class="dim">From YouTube, ${when(y.synced)}</span></div><h2>Views a day</h2>${chart}
        <h2>Videos</h2>${y.videos.length ? `<div class="scroll"><table><tr><th>Video</th><th class="n">Views</th><th class="n">Watched</th><th class="n">Likes</th><th class="n">New subscribers</th></tr>${y.videos.map(v => `<tr><td><a href="https://www.youtube.com/shorts/${esc(v.id)}" target="_blank" rel="noopener noreferrer">${esc(v.title)}</a></td><td class="n">${num(v.views)}</td><td class="n">${v.watched_pct == null ? "-" : Math.round(v.watched_pct) + "%"}</td><td class="n">${num(v.likes)}</td><td class="n">${num(v.subs)}</td></tr>`).join("")}</table></div><p class="dim">Watched is the average share of the video people see. Over 100% means people replay it.</p>` : `<p class="dim">No videos on the channel yet.</p>`}`;
    }
    if (y.connected) return `<h2>Channel performance</h2>${err}<div class="empty"><h3>Connected, no numbers yet</h3><p>They arrive after the first refresh.</p><button data-do="sync">Refresh now</button></div>`;
    return `<h2>Channel performance</h2><div class="empty"><h3>Not connected to YouTube</h3>${err}<button class="go" data-do="connect">Connect YouTube</button><details><summary>No file from Google? Paste the two codes</summary><div class="row"><label for="cid">Client ID</label><input id="cid" autocomplete="off" spellcheck="false"></div><div class="row"><label for="csec">Client secret</label><input id="csec" type="password" autocomplete="off"></div><button data-do="connect" data-paste="1">Connect with these codes</button><p class="dim">They are saved on this computer only.</p></details><p>Views, how much of each video people watch, likes and subscribers show here once your channel is connected. No figures are estimated in the meantime. The steps are in docs/CHANNEL.md.</p></div>`;
  },
  health() {
    const h = S.health, ok = (b, y, n) => `<span class="${b ? "good" : "bad"}">${b ? y : n}</span>`;
    return `<div class="facts"><div><b>${h.cpu.toFixed(0)}%</b><span>processor, ${h.cores} cores</span></div><div><b>${gb(h.ram_used)}</b><span>memory used of ${gb(h.ram)}</span></div><div><b>${gb(h.disk_free)}</b><span>disk free of ${gb(h.disk)}</span></div><div><b>$0</b><span>production cost</span></div></div>
      <h2>Tools</h2><table><tr><td>Writing model, ${esc(h.model_name)}</td><td>${ok(h.model, "Ready", "Not running. Open the Ollama app.")}</td></tr><tr><td>Narration voice</td><td>${ok(h.voice, "Ready", "Missing. Run scripts/setup.sh")}</td></tr><tr><td>Blender</td><td>${ok(h.blender, "Ready", "Missing. Run scripts/setup.sh")}</td></tr><tr><td>Production</td><td>${S.paused ? "Paused" : S.working ? "Working" : "Idle"}</td></tr></table>
      <h2>Internet use</h2>${S.network.length ? `<div class="scroll"><table><tr><th>Site</th><th>Why</th><th class="n">Requests</th><th class="n">Refused</th><th class="n">Received</th><th>Last</th></tr>${S.network.map(n => `<tr><td>${esc(n.host)}</td><td>${esc(n.purpose)}</td><td class="n">${n.n}</td><td class="n">${n.failed}</td><td class="n">${(n.bytes / 1e6).toFixed(1)} MB</td><td>${when(n.last)}</td></tr>`).join("")}</table></div>` : `<p class="dim">None yet.</p>`}<p class="dim">These are the only sites the studio can contact while it works. It uploads nothing unless you turn posting on, and then only videos that you approved.</p>`;
  },
};
const posting = () => {
  const y = S.youtube, err = y.posting_error ? `<p class="bad">${esc(y.posting_error)}</p>` : "";
  if (y.posting) return `${err}<div class="row"><button data-do="posting" data-on="">Posting approved videos is on. Turn off</button></div>`;
  if (!y.can_post) return `${err}<details><summary>Let the studio post approved videos for you</summary>${y.error ? `<p class="bad">${esc(y.error)}</p>` : ""}<p>Connect your channel first. The steps are in docs/CHANNEL.md.</p><button data-do="connect">Connect YouTube</button></details>`;
  return `${err}<details><summary>Let the studio post approved videos for you</summary><div class="row"><label for="kids">Are your videos made for kids?</label><select id="kids"><option value="">Choose</option><option value="no">No</option><option value="yes">Yes</option></select></div><div class="row"><label><input type="checkbox" id="reviewed"> Google has reviewed and approved my app</label></div><p class="dim">Before that review, YouTube locks every video sent this way as private, for good.</p><button class="go" data-do="posting" data-on="1">Turn posting on</button></details>`;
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
  if (key !== sig && !((playing || busy) && open === location.hash)) {
    const same = open === location.hash, shown = same ? [...m.querySelectorAll("details[open]>summary")].map(x => x.textContent) : [];  // a refresh keeps open sections and typed text
    const typed = same ? [...m.querySelectorAll("input[id],select[id]")].map(x => [x.id, x.value, x.checked]) : [];
    m.innerHTML = html; sig = key;
    for (const x of m.querySelectorAll("details>summary")) if (shown.includes(x.textContent)) x.parentNode.open = true;
    for (const [i, v, c] of typed) { const x = document.getElementById(i); if (x) { x.value = v; x.checked = c; } }
  }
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
  else if (d.do === "autopilot") await post("autopilot", { on: !!d.on });
  else if (d.do === "copy") { await navigator.clipboard.writeText(d.text); toast("Copied"); }
  else if (d.do === "connect") { const val = n => document.getElementById(n)?.value || ""; const r = await post("connect", d.paste ? { id: val("cid") || " ", secret: val("csec") } : {}); if (!r.error) toast("Google's sign-in page opens in your browser."); }
  else if (d.do === "posting") await post("posting", { on: !!d.on, kids: document.getElementById("kids")?.value, reviewed: document.getElementById("reviewed")?.checked });
  else if (d.do === "posted") await post("posted", { job: d.job, url: document.getElementById("pl-" + d.job).value });
  else await post(d.do, { job: d.job, decision: d.decision });
  b.disabled = false;
});
for (const ev of ["pointerover", "focusin"]) document.addEventListener(ev, e => { const g = e.target.closest?.("[data-tip]"), t = document.getElementById("tip"); if (g && t) t.textContent = g.dataset.tip; });
addEventListener("hashchange", () => { sig = ""; tick().then(() => { document.getElementById("main").focus(); scrollTo(0, 0); }); });
tick(); setInterval(tick, 3000);
