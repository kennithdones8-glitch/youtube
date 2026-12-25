"use strict";
let S = null, J = null, open = null, sig = "";
const TABS = { overview: "Overview", plan: "Planner", content: "Content studio", animation: "Animation studio", library: "Video library", approval: "Approval center", analytics: "Analytics", health: "System health" };
const NAMES = { research: "Research", script: "Script", storyboard: "Storyboard", narration: "Narration", previews: "Scene previews", animation: "Animation", edit: "Editing", quality: "Quality check" };
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => "&#" + c.charCodeAt(0) + ";");
const link = u => /^https:\/\//.test(u || "") ? esc(u) : "#";
const cap = s => s ? s[0].toUpperCase() + s.slice(1) : "";
const gb = n => (n / 1e9).toFixed(0) + " GB";
const dur = s => s < 90 ? Math.round(s) + " sec" : s < 5400 ? Math.round(s / 60) + " min" : (s / 3600).toFixed(1) + " hr";
const when = t => new Date(t * 1000).toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
const media = (j, f) => `/media/${j}/${f}`;

function toast(m) { const t = document.getElementById("toast"); t.textContent = m; t.className = "on"; setTimeout(() => t.className = "", 3500); }
async function post(name, body = {}, said = "Done", form = null) {
  const r = await fetch("/api/" + name, { method: "POST", headers: { "X-Studio": "1", "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const d = await r.json();
  if (!d.error && form) dirty.delete(form);
  toast(d.error || said); sig = ""; await tick(); return d;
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

const STAGES = { idea: "Idea", making: "Being made", script: "Script needs your OK", review: "Video needs your OK", ready: "Ready to post", failed: "Stopped", posted: "Posted" };
const href = p => p.job ? "#job/" + p.job : p.video ? "https://www.youtube.com/shorts/" + p.video : "#plan/" + p.id;
const words = t => (t || "").split(/\s+/).filter(Boolean).length;
const field = t => { if (!t) return ""; const d = new Date(t * 1000); d.setMinutes(d.getMinutes() - d.getTimezoneOffset()); return d.toISOString().slice(0, 16); };
const stamp = v => v ? new Date(v).getTime() / 1000 : null;
const dayKey = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], weekday = d => (d.getDay() + 6) % 7;
let shift = 0;
const month = () => { const n = new Date(); return new Date(n.getFullYear(), n.getMonth() + shift, 1); };
const dirty = new Set();  // forms holding typing that is not saved yet; the page is not redrawn over them

function grid() {
  const first = month(), days = {}, today = dayKey(new Date()), tracked = new Set(S.calendar.posted.map(p => p.video));
  const put = (t, e) => (days[dayKey(new Date(t * 1000))] ||= []).push({ ...e, at: t });
  S.plan.filter(p => p.at).forEach(p => put(p.at, p));
  S.calendar.upcoming.filter(v => !v.chosen).forEach(v => put(v.at, { ...v, stage: "ready", loose: true }));
  S.calendar.posted.forEach(p => put(p.at, { ...p, stage: "posted" }));
  (S.youtube.videos || []).filter(v => !tracked.has(v.id)).forEach(v => put(Date.parse(v.published) / 1000, { title: v.title, video: v.id, stage: "posted" }));
  const views = Object.fromEntries((S.youtube.videos || []).map(v => [v.id, v.views]));
  const chip = p => `<a class="chip ${p.stage}${p.loose ? " loose" : ""}" href="${href(p)}" ${p.video && !p.job ? 'target="_blank" rel="noopener noreferrer"' : ""} ${p.stage === "posted" ? "" : `draggable="true" data-id="${p.id || ""}" data-job="${p.job || ""}" data-at="${p.at}"`}><b>${esc(p.title)}</b><span>${p.loose ? "Suggested slot" : STAGES[p.stage]}${p.stage === "posted" ? (views[p.video] == null ? "" : ", " + views[p.video].toLocaleString() + " views") : ", " + new Date(p.at * 1000).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}</span></a>`;
  const start = new Date(first); start.setDate(1 - weekday(first));
  let out = DAYS.map(d => `<div class="dow${S.rhythm.days.includes(d) ? " on" : ""}">${d}</div>`).join("");
  for (const d = start; d < new Date(first.getFullYear(), first.getMonth() + 1, 1) || weekday(d); d.setDate(d.getDate() + 1)) {
    const k = dayKey(d), e = (days[k] || []).sort((a, b) => a.at - b.at), past = k < today;
    out += `<div class="day${d.getMonth() === first.getMonth() ? "" : " out"}${k === today ? " today" : ""}${e.length ? " has" : ""}" data-day="${k}">${past ? `<span class="num"><i>${DAYS[weekday(d)]} </i>${d.getDate()}</span>` : `<a class="num" href="#plan/new-${k}" aria-label="Plan a video on ${d.toLocaleDateString([], { month: "long", day: "numeric" })}"><i>${DAYS[weekday(d)]} </i>${d.getDate()}</a>`}${e.map(chip).join("")}</div>`;
  }
  return `<div class="cal">${out}</div>`;
}
function byWeekday() {  // average views on each weekday; null until there is enough to mean something
  const D = S.youtube.days || [];
  if (D.length < 21 || D.reduce((a, d) => a + d[1], 0) < 100) return null;
  return DAYS.map((n, i) => { const v = D.filter(d => weekday(new Date(d[0] + "T12:00")) === i).map(d => d[1]); return [n, v.length ? Math.round(v.reduce((a, b) => a + b, 0) / v.length) : 0]; });
}
function busiest() {
  const w = byWeekday(); if (!w) return "";
  const b = w.reduce((a, x) => x[1] > a[1] ? x : a);
  return `Over the last four weeks your channel got the most views on ${new Date(2024, 0, 1 + DAYS.indexOf(b[0])).toLocaleDateString([], { weekday: "long" })}s, about ${b[1].toLocaleString()} a day.`;
}
function ideaPage(id) {
  const fresh = id.startsWith("new"), p = fresh ? { title: "", category: S.categories[0], angle: "", draft: "", at: id.length > 3 ? stamp(id.slice(4) + "T" + S.rhythm.time) : null } : S.plan.find(x => x.id === +id);
  if (!p) return `<div class="empty"><h3>This idea is not here any more</h3><p>It was deleted, or it is already being made.</p><a class="btn" href="#plan">Back to the planner</a></div>`;
  return `<form class="sheet" data-form="idea" data-id="${p.id || ""}"><h1>${fresh ? "Plan a video" : esc(p.title)}</h1>
    <label>Title<input name="title" maxlength="120" value="${esc(p.title)}" placeholder="The Jellyfish That Starts Over"></label>
    <label>Category<select name="category">${S.categories.map(c => `<option ${c === p.category ? "selected" : ""}>${c}</option>`).join("")}</select></label>
    <label>What is the surprise?<textarea name="angle" rows="3" maxlength="600" placeholder="It can grow young again instead of dying">${esc(p.angle)}</textarea><small>Research and the writer look for this.</small></label>
    <div><label>Goes out<input type="datetime-local" name="at" value="${field(p.at)}"></label><button type="button" data-do="slot">Use next free slot, ${when(S.calendar.next_slot)}</button></div>
    <label>Your script, if you want to write it yourself<textarea name="draft" rows="11" maxlength="4000" placeholder="One line for each scene, 6 to 9 lines">${esc(p.draft)}</textarea><small id="count">${tally(p.draft)}</small></label>
    <p class="dim">Leave the script empty and the studio writes one from its research. If you write it, your words are used exactly, and you link each line to a verified fact before it is recorded.</p>
    <div class="row"><button class="go" type="button" data-do="plan-save">Save idea</button>${fresh ? "" : `<button type="button" data-do="plan-start" data-id="${p.id}">Start making it</button><button type="button" data-do="plan-remove" data-id="${p.id}">Delete idea</button>`}<a href="#plan">Back to the planner</a></div></form>`;
}
const tally = t => { const n = words(t), l = (t || "").split("\n").filter(x => x.trim()).length; return n ? `${l} ${l === 1 ? "line" : "lines"}, ${n} words, about ${Math.round(n * 58 / 135)} seconds. Aim for 6 to 9 lines and 76 to 135 words.` : "Aim for 6 to 9 lines and 76 to 135 words, which is 33 to 58 seconds."; };
const scriptEditor = j => `<h2>Script</h2>${j.issues.length ? `<div class="fix"><h3>Fix before you can approve</h3><ul>${j.issues.map(x => `<li>${esc(x)}</li>`).join("")}</ul></div>` : ""}
  <form class="sheet" data-form="script" data-job="${j.id}"><label>Title<input name="title" maxlength="100" value="${esc(j.script.title)}"></label>
  <ol class="beats">${j.script.beats.map((b, i) => `<li><label class="hide" for="b${i}">Line ${i + 1}</label><textarea id="b${i}" name="line" rows="2" maxlength="400">${esc(b.line)}</textarea><details><summary>${b.fact_ids.length ? `Rests on ${b.fact_ids.length === 1 ? "1 fact" : b.fact_ids.length + " facts"}` : "No fact linked"}</summary>${j.claims.filter(c => j.facts.includes(c.id)).map(c => `<label class="pick"><input type="checkbox" value="${c.id}" ${b.fact_ids.includes(c.id) ? "checked" : ""}>${esc(c.text)}</label>`).join("")}</details></li>`).join("")}</ol>
  <small id="count">${tally(j.script.beats.map(b => b.line).join("\n"))}</small>
  <label>YouTube description<textarea name="description" rows="3" maxlength="1500">${esc(j.script.description)}</textarea><small>Sources, credits and hashtags are added underneath.</small></label>
  <div class="row"><button type="button" data-do="edit-script">Save changes</button></div></form>
  <div class="row"><button class="go" data-do="script" data-job="${j.id}" data-decision="approved">Approve script</button><button data-do="script" data-job="${j.id}" data-decision="rewrite">Have the studio write it again</button><button data-do="script" data-job="${j.id}" data-decision="rejected">Skip this story</button></div>`;
const scheduler = j => j.posted || j.status === "rejected" ? "" : `<form class="row" data-form="date" data-job="${j.id}"><label for="at">Goes out</label><input id="at" type="datetime-local" name="at" value="${field(j.at)}"><button type="button" data-do="schedule">Save date</button><span class="dim">${j.at ? "" : "No date chosen, so it takes the next free slot when it is ready."}</span></form>`;
function columns(D, tick, every) {
  const num = n => Number(n).toLocaleString(), top = Math.max(1, ...D.map(d => d[1])), w = 840 / D.length;
  const bar = ([d, v], i) => { const h = v ? Math.max(2, 150 * v / top) : 0, bw = Math.min(24, w - 2), x = i * w + (w - bw) / 2, r = Math.min(4, h, bw / 2), t = `${tick(d)}: ${num(v)} views`; return `<g class="b" tabindex="0" role="img" aria-label="${t}" data-tip="${t}"><rect x="${i * w}" y="0" width="${w}" height="170" fill="transparent"/>${h ? `<path d="M${x} 170v${-(h - r)}q0 ${-r} ${r} ${-r}h${bw - 2 * r}q${r} 0 ${r} ${r}v${h - r}z"/>` : ""}</g>`; };
  const ends = every ? D.map((d, i) => `<text x="${i * w + w / 2}" y="190" text-anchor="middle">${tick(d[0])}</text>`).join("") : `<text x="0" y="190">${tick(D[0][0])}</text><text x="840" y="190" text-anchor="end">${tick(D[D.length - 1][0])}</text>`;
  return `<figure><p class="tip dim" aria-live="polite">Highest: ${num(top)} views</p><svg viewBox="0 0 840 196" role="group" aria-label="Views"><line x1="0" x2="840" y1="170" y2="170"/>${D.map(bar).join("")}${ends}</svg></figure>
    <details><summary>As a table</summary><table><tr><th>Day</th><th class="n">Views</th></tr>${D.map(d => `<tr><td>${tick(d[0])}</td><td class="n">${num(d[1])}</td></tr>`).join("")}</table></details>`;
}
const connectForm = (y, err) => `<h2>Connect your channel</h2>${err}${y.connecting ? `<div class="empty"><h3>Finish signing in with Google</h3><p>A Google tab has opened on this computer. Allow both view permissions there; your numbers appear here afterwards.</p></div>` : `
  <p>This gives the studio view access only. It cannot post, change or delete anything. You set it up once, in about 10 minutes, and it is free.</p>
  ${y.client ? "" : `<ol class="steps"><li>Open <a href="https://console.cloud.google.com/projectcreate" target="_blank" rel="noopener noreferrer">Google Cloud</a> with the channel's Google account and create a project. Skip any offer of a trial.</li>
  <li>Enable the <a href="https://console.cloud.google.com/apis/library/youtube.googleapis.com" target="_blank" rel="noopener noreferrer">YouTube Data API</a> and the <a href="https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com" target="_blank" rel="noopener noreferrer">YouTube Analytics API</a>.</li>
  <li>In <a href="https://console.cloud.google.com/auth/overview" target="_blank" rel="noopener noreferrer">Google Auth Platform</a>, choose Get started, then External. Under Audience, choose Publish app, or Google signs you out every 7 days.</li>
  <li>Under Clients, create a client of type Desktop app and download its JSON file.</li><li>Choose that file here and connect. Google warns that the app is unverified; it is your own app, so choose Advanced and continue.</li></ol>`}
  <form class="row" data-form="connect">${y.client ? "" : `<label for="cf">Client file</label><input id="cf" type="file" name="client" accept=".json,application/json">`}<button class="go" type="button" data-do="connect">Connect YouTube</button></form>`}`;

const V = {
  overview() {
    const wait = by("awaiting approval"), act = by("running", "queued", "paused"), bad = by("failed"), next = [...S.plan.filter(p => p.at), ...S.calendar.upcoming.filter(v => !v.chosen).map(v => ({ ...v, stage: "ready" }))].sort((a, b) => a.at - b.at).slice(0, 4);
    return `<div class="facts"><div><b>${S.stock.ready}</b><span>approved, ready to post</span></div><div><b>${wait.length + S.stock.scripts}</b><span>waiting for you</span></div><div><b>${S.topics.filter(t => ["candidate", "researched"].includes(t.status)).length}</b><span>topics ready</span></div><div><b>$0</b><span>spent, everything runs on this computer</span></div></div>
      <div class="row"><button class="go" data-do="make">Make the next video</button><button data-do="autopilot" data-on="${S.autopilot ? "" : "1"}" aria-pressed="${S.autopilot}">Autopilot is ${S.autopilot ? "on" : "off"}</button>${wait.length + S.stock.scripts ? `<a class="btn" href="#approval">Review ${wait.length + S.stock.scripts}</a>` : ""}</div>
      <p class="dim">${S.autopilot ? `Autopilot keeps up to ${S.rhythm.stock} videos in the works while the studio is open. You approve each script and each video, and nothing is posted for you.` : "Turn autopilot on and it makes your dated ideas first, then finds stories of its own, writes scripts for your OK, and renders the ones you approve."}</p>
      <h2>Next to go out</h2>${next.length ? `<div class="list">${next.map(p => `<div class="item"><div><h3><a href="${href(p)}">${esc(p.title)}</a></h3><span class="dim">${when(p.at)}</span></div><span class="tag ${p.stage}">${STAGES[p.stage]}</span></div>`).join("")}</div>` : `<p class="dim">Nothing has a date yet. <a href="#plan">Open the planner</a> to choose what comes next.</p>`}<h2>In production</h2>${list(act, "Nothing is being made right now.")}${bad.length ? `<h2>Needs attention</h2>${list(bad)}` : ""}`;
  },
  content() {
    return `<h2>Topics</h2><div class="row"><label for="cat">Category</label><select id="cat">${S.categories.map(c => `<option>${c}</option>`).join("")}</select><button data-do="discover">Find topics</button></div>
      ${S.topics.length ? `<div class="scroll"><table><tr><th>Topic</th><th class="n">Score</th><th class="n">Curiosity</th><th class="n">Can we show it</th><th class="n">Evidence</th><th>Status</th><th></th></tr>${S.topics.map(t => `<tr><td><b>${esc(t.title)}</b><br><span class="dim">${esc(t.category)}</span></td><td class="n">${t.total}</td><td class="n">${t.scores.curiosity ?? "-"}</td><td class="n">${t.scores.visual ?? "-"}</td><td class="n">${t.scores.confidence ?? "not read yet"}</td><td>${esc(cap(t.status))}</td><td><div class="row tight"><button data-do="plan-topic" data-topic="${t.id}">Plan it</button><button data-do="make" data-topic="${t.id}">Make now</button></div></td></tr>`).join("")}</table></div><p class="dim">Curiosity is the writing model's opinion. Evidence counts the facts actually verified.</p>` : `<div class="empty">No topics yet. Pick a category and choose Find topics.</div>`}
      <p><a class="btn" href="#plan/new">Plan your own idea</a></p><h2>Scripts and storyboards</h2>${list(S.jobs.filter(j => j.title), "Scripts appear here once one is written.")}`;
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
    const scripts = sc.length ? `<h2>Scripts to read</h2><p class="dim">Nothing is recorded or rendered until you approve the script.</p><div class="list">${sc.map(j => `<div><h3><a href="#job/${j.id}">${esc(j.title || j.topic)}</a></h3><ol>${(j.lines || []).map(l => `<li>${esc(l)}</li>`).join("")}</ol>${j.issues.length ? `<p class="bad">${esc(j.issues[0])}</p>` : ""}<div class="row"><a class="btn" href="#job/${j.id}">Edit script</a><button class="go" data-do="script" data-job="${j.id}" data-decision="approved">Approve script</button><button data-do="script" data-job="${j.id}" data-decision="rewrite">Write it again</button><button data-do="script" data-job="${j.id}" data-decision="rejected">Skip this story</button></div></div>`).join("")}</div>` : "";
    return scripts + (w.length ? `<h2>Finished videos to decide on</h2>${w.map(j => `<div class="big" style="margin-bottom:3rem"><video controls playsinline preload="metadata" poster="${media(j.id, "cover.jpg")}" src="${media(j.id, "final.mp4")}"></video><div><h2>${esc(j.title)}</h2>${quality(j.quality)}${decide(j)}<a href="#job/${j.id}">See sources, script and storyboard</a></div></div>`).join("")}` : scripts ? "" : `<div class="empty">Nothing is waiting for you. Scripts and finished videos appear here for your OK.</div>`);
  },
  plan(id) {
    if (id) return ideaPage(id);
    const c = S.calendar, ideas = S.plan.filter(p => p.stage === "idea"), loose = ideas.filter(p => !p.at), works = S.plan.filter(p => !["idea", "ready"].includes(p.stage));
    const row = p => `<div class="item"><div><h3><a href="${href(p)}">${esc(p.title)}</a></h3><span class="dim">${esc(p.category)}. ${p.at ? "Goes out " + when(p.at) : "No date yet"}${p.draft ? ". Has your own script" : ""}</span></div>${p.id ? `<button data-do="plan-start" data-id="${p.id}">Start making it</button>` : `<span class="tag ${p.stage}">${STAGES[p.stage]}</span>`}</div>`;
    const known = new Set(c.posted.map(p => p.video)), links = (S.youtube.videos || []).filter(v => !known.has(v.id));
    return `<div class="bar"><h2>${month().toLocaleDateString([], { month: "long", year: "numeric" })}</h2><button data-do="month" data-by="-1" aria-label="Previous month">Earlier</button><button data-do="month" data-by="0">This month</button><button data-do="month" data-by="1" aria-label="Next month">Later</button><a class="btn go" href="#plan/new">Plan a video</a></div>
      ${grid()}
      <p class="dim">Amber days are your usual posting days (${S.rhythm.days.join(", ")} at ${esc(S.rhythm.time)}). Choose a day to plan a video on it, or drag a video to another day. ${busiest()}</p>
      <h2>Ready to post</h2>${c.upcoming.length ? `<p class="dim">You post each video yourself. Then paste its link here so its numbers can be followed.</p><div class="list">${c.upcoming.map(v => `<div><h3><a href="#job/${v.job}">${esc(v.title)}</a></h3><span class="${v.late ? "bad" : "dim"}">${v.late ? "Was due " : v.chosen ? "Goes out " : "Suggested slot "}${when(v.at)}</span><div class="row"><a class="btn" download="${v.job}.mp4" href="${media(v.job, "final.mp4")}">Download video</a><a class="btn" href="https://studio.youtube.com" target="_blank" rel="noopener noreferrer">Open YouTube Studio</a><label for="pl-${v.job}">Link after posting</label><input id="pl-${v.job}" list="mine" placeholder="youtube.com/shorts/…"><button data-do="posted" data-job="${v.job}">Mark as posted</button></div></div>`).join("")}</div><datalist id="mine">${links.map(v => `<option value="https://youtube.com/shorts/${esc(v.id)}">${esc(v.title)}</option>`).join("")}</datalist>` : `<p class="dim">No approved videos are ready. The next free slot is ${when(c.next_slot)}.</p>`}
      <h2>Ideas with a date</h2>${ideas.length > loose.length ? `<div class="list">${ideas.filter(p => p.at).map(row).join("")}</div><p class="dim">Autopilot makes these first, earliest date first.</p>` : `<p class="dim">None yet.</p>`}
      <h2>Ideas without a date</h2>${loose.length ? `<div class="list">${loose.map(row).join("")}</div>` : `<p class="dim">None. Save anything you might want to make later; it stays here until you give it a date or start it.</p>`}
      <h2>Being made</h2>${works.length ? `<div class="list">${works.map(row).join("")}</div>` : `<p class="dim">Nothing is being made right now.</p>`}`;
  },
  analytics() {
    const y = S.youtube, num = n => n == null ? "-" : Number(n).toLocaleString();
    const err = y.error ? `<p class="bad">${esc(y.error)}</p>` : "";
    if (y.synced) {
      const D = y.days, week = byWeekday(), nice = d => new Date(d + "T12:00").toLocaleDateString([], { month: "short", day: "numeric" });
      const chart = D.length ? columns(D, nice) : `<p class="dim">YouTube has no daily numbers yet. They usually lag by a day or two.</p>`;
      const weekly = week ? `<h2>Average views by weekday</h2>${columns(week, d => d, true)}<p class="dim">From the last four weeks. A day you posted on gets a lift, so treat this as a hint.</p>` : "";
      return `${y.connected ? err : connectForm(y, err)}<div class="facts"><div><b>${num(y.subs)}</b><span>subscribers</span></div><div><b>${num(y.views28)}</b><span>views, last 28 days</span></div><div><b>${num(y.views)}</b><span>views in total</span></div><div><b>${num(y.count)}</b><span>videos</span></div></div>
        <div class="row">${y.connected ? `<button data-do="sync">Refresh now</button><button data-do="disconnect">Disconnect</button>` : ""}<span class="dim">From YouTube, ${when(y.synced)}</span></div><h2>Views a day</h2>${chart}${weekly}
        <h2>Videos</h2>${y.videos.length ? `<div class="scroll"><table><tr><th>Video</th><th class="n">Views</th><th class="n">Watched</th><th class="n">Likes</th><th class="n">New subscribers</th></tr>${y.videos.map(v => `<tr><td><a href="https://www.youtube.com/shorts/${esc(v.id)}" target="_blank" rel="noopener noreferrer">${esc(v.title)}</a></td><td class="n">${num(v.views)}</td><td class="n">${v.watched_pct == null ? "-" : Math.round(v.watched_pct) + "%"}</td><td class="n">${num(v.likes)}</td><td class="n">${num(v.subs)}</td></tr>`).join("")}</table></div><p class="dim">Watched is the average share of the video people see. Over 100% means people replay it.</p>` : `<p class="dim">No videos on the channel yet.</p>`}`;
    }
    if (y.connected) return `<h2>Channel performance</h2>${err}<div class="empty"><h3>Connected, no numbers yet</h3><p>They arrive after the first refresh.</p><button data-do="sync">Refresh now</button></div>`;
    return connectForm(y, err);
  },
  health() {
    const h = S.health, ok = (b, y, n) => `<span class="${b ? "good" : "bad"}">${b ? y : n}</span>`;
    return `<div class="facts"><div><b>${h.cpu.toFixed(0)}%</b><span>processor, ${h.cores} cores</span></div><div><b>${gb(h.ram_used)}</b><span>memory used of ${gb(h.ram)}</span></div><div><b>${gb(h.disk_free)}</b><span>disk free of ${gb(h.disk)}</span></div><div><b>$0</b><span>production cost</span></div></div>
      <h2>Tools</h2><table><tr><td>Writing model, ${esc(h.model_name)}</td><td>${ok(h.model, "Ready", "Not running. Open the Ollama app.")}</td></tr><tr><td>Narration voice</td><td>${ok(h.voice, "Ready", "Missing. Run scripts/setup.sh")}</td></tr><tr><td>Blender</td><td>${ok(h.blender, "Ready", "Missing. Run scripts/setup.sh")}</td></tr><tr><td>Production</td><td>${S.paused ? "Paused" : S.working ? "Working" : "Idle"}</td></tr></table>
      <h2>Internet use</h2>${S.network.length ? `<div class="scroll"><table><tr><th>Site</th><th>Why</th><th class="n">Requests</th><th class="n">Refused</th><th class="n">Received</th><th>Last</th></tr>${S.network.map(n => `<tr><td>${esc(n.host)}</td><td>${esc(n.purpose)}</td><td class="n">${n.n}</td><td class="n">${n.failed}</td><td class="n">${(n.bytes / 1e6).toFixed(1)} MB</td><td>${when(n.last)}</td></tr>`).join("")}</table></div>` : `<p class="dim">None yet.</p>`}<p class="dim">These are the only sites the studio can contact while it works. It never uploads or posts anything.</p>`;
  },
};
const quality = q => q ? `<p><b>${q.score}/100</b> ${q.passed ? "Passed every required check." : "Did not pass."}</p><div class="scroll"><table>${q.checks.map(c => `<tr><td class="${c.ok ? "good" : c.critical ? "bad" : ""}">${c.ok ? "Pass" : c.critical ? "Fail" : "Note"}</td><td>${esc(c.name)}</td><td class="dim">${esc(c.detail)}</td></tr>`).join("")}</table></div><details><summary>What only you can judge</summary><ul>${q.human.map(h => `<li>${esc(h)}</li>`).join("")}</ul></details>` : "";
const decide = j => `<div class="row"><button class="go" data-do="review" data-job="${j.id}" data-decision="approved">Approve</button><button data-do="review" data-job="${j.id}" data-decision="rejected">Reject</button></div>
  <div class="row"><label for="rv-${j.id}">Redo from</label><select id="rv-${j.id}"><option value="script">Script</option><option value="storyboard">Storyboard</option><option value="narration">Narration</option><option value="animation">Animation</option><option value="edit">Editing</option></select><button data-do="revise" data-job="${j.id}">Request revision</button></div>`;

function jobPage(j) {
  if (!j) return "<p>Loading</p>";
  const st = j.storyboard || [];
  return `<div class="big">${j.video ? `<video controls playsinline preload="metadata" poster="${media(j.id, "cover.jpg")}" src="${media(j.id, "final.mp4")}"></video>` : `<div class="empty">The video appears here when it is finished.</div>`}
    <div><h1>${esc(j.title || j.topic)}</h1><p class="dim">${esc(j.category)}, ${esc(j.status)}, started ${when(j.created)}</p>${stageLine(j)}${scheduler(j)}
    ${j.video ? `<div class="row"><a class="btn" download="${j.id}.mp4" href="${media(j.id, "final.mp4")}">Download video</a><a class="btn" download="${j.id}.jpg" href="${media(j.id, "cover.jpg")}">Download cover</a></div>` : ""}${["awaiting approval", "approved", "rejected"].includes(j.status) ? decide(j) : ""}${quality(j.quality)}</div></div>
    ${j.status === "script review" && j.script?.beats && j.facts ? scriptEditor(j) : ""}
    ${st.length ? `<h2>Storyboard</h2><div class="shots">${st.map(s => `<div>${j.previews.includes(s.id + ".png") ? `<img loading="lazy" alt="${esc(s.visual)}" src="${media(j.id, "previews/" + s.id + ".png")}">` : ""}<p>${esc(s.narration)}</p><dl><dt>Scene</dt><dd>${esc(s.visual)}</dd><dt>Milo</dt><dd>${s.host?.on ? (s.host.talk ? "speaks to camera" : "acts it out") + ", " + esc(s.host.mood) : "off screen"}</dd><dt>Camera</dt><dd>${esc(s.camera_move.replace("_", " "))}</dd><dt>Light</dt><dd>${esc(s.lighting)}</dd><dt>Sound</dt><dd>${esc(s.sfx)}</dd><dt>Length</dt><dd>${s.duration ? s.duration.toFixed(1) + " sec" : "set by narration"}</dd><dt>Facts</dt><dd>${s.fact_ids.join(", ")}</dd></dl></div>`).join("")}</div>` : ""}
    <h2>Evidence</h2><div class="list">${j.claims.map(c => `<div><h3>${c.id}. ${esc(c.text)}</h3><span class="${c.status === "corroborated" ? "good" : c.status === "single" ? "" : "bad"}">${esc(c.note || cap(c.status))}</span><blockquote>${esc(c.quote)}</blockquote><a href="${link(c.url)}" target="_blank" rel="noopener noreferrer">${esc(c.source)} (${esc(c.year)})</a></div>`).join("") || "<div>No facts yet.</div>"}</div>
    ${j.description ? `<h2>YouTube description</h2><pre>${esc(j.description)}</pre>` : ""}
    <details><summary>Time spent and log</summary><table>${j.stages.map(s => `<tr><td>${NAMES[s.name]}</td><td>${s.status}</td><td class="n">${dur(s.wall)}</td><td class="n">${s.attempts} tries</td></tr>`).join("")}</table><pre>${j.logs.map(l => `${when(l.ts)}  ${l.stage || ""}  ${esc(l.message)}`).join("\n")}</pre></details>`;
}

function draw() {
  const [tab, id] = (location.hash.slice(1) || "overview").split("/");
  const wait = by("awaiting approval").length + S.stock.scripts;
  document.getElementById("tabs").innerHTML = Object.entries(TABS).map(([k, n]) => `<a href="#${k}" ${k === tab ? 'aria-current="page"' : ""}>${n}${k === "approval" && wait ? `<i>${wait}</i>` : ""}</a>`).join("");
  const [a, ...b] = S.channel.split(" ");
  document.getElementById("ch1").textContent = b.length ? a : ""; document.getElementById("ch2").textContent = b.join(" ") || a;
  document.getElementById("livetext").textContent = S.paused ? "Paused" : S.working ? "Working" : "Idle";
  const p = document.getElementById("pause"); p.textContent = S.paused ? "Resume" : "Pause everything"; p.dataset.do = S.paused ? "resume" : "pause";
  const html = tab === "job" ? jobPage(J?.id === id ? J : null) : (V[tab === "calendar" ? "plan" : tab] || V.overview)(id);
  const m = document.getElementById("main"), playing = [...m.querySelectorAll("video")].some(v => !v.paused || v.currentTime > 0), busy = m.contains(document.activeElement) && document.activeElement.matches("select,input,textarea");
  const key = tab + id + html;
  if (dirty.size && open === location.hash) return;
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
  const d = b.dataset, f = b.closest("form"); b.disabled = true;
  if (d.do === "make") { const r = await post("make", d.topic ? { topic: +d.topic } : {}); if (r.job) location.hash = "job/" + r.job; }
  else if (d.do === "month") { shift = +d.by ? shift + +d.by : 0; sig = ""; draw(); }
  else if (d.do === "slot") { f.elements.at.value = field(S.calendar.next_slot); dirty.add("idea"); }
  else if (d.do === "plan-save") { const v = f.elements, r = await post("plan", { id: +f.dataset.id || null, title: v.title.value, category: v.category.value, angle: v.angle.value, at: stamp(v.at.value), draft: v.draft.value }, "Idea saved", "idea"); if (r.plan) location.hash = "plan"; }
  else if (d.do === "plan-start") { if (dirty.has("idea")) toast("Save your changes first"); else { const r = await post("plan-start", { id: +d.id }, "Started"); if (r.job) location.hash = "job/" + r.job; } }
  else if (d.do === "plan-remove") { if (confirm("Delete this idea and its script?")) { dirty.delete("idea"); const r = await post("plan-remove", { id: +d.id }, "Idea deleted"); if (!r.error) location.hash = "plan"; } }
  else if (d.do === "plan-topic") { const r = await post("plan-topic", { topic: +d.topic }, "Added to the planner"); if (r.plan) location.hash = "plan/" + r.plan; }
  else if (d.do === "schedule") await post("schedule", { job: f.dataset.job, at: stamp(f.elements.at.value) }, "Date saved", "date");
  else if (d.do === "edit-script") await post("edit-script", { job: f.dataset.job, title: f.elements.title.value, description: f.elements.description.value, beats: [...f.querySelectorAll(".beats li")].map(li => ({ line: li.querySelector("textarea").value, fact_ids: [...li.querySelectorAll(":checked")].map(c => +c.value) })) }, "Script saved", "script");
  else if (d.do === "script" && dirty.has("script")) toast("Save your changes first");
  else if (d.do === "connect") { const file = f.elements.client?.files[0]; if (!S.youtube.client && !file) toast("Choose the client file you downloaded from Google"); else await post("connect", file ? { client: await file.text() } : {}, "Finish signing in on the Google tab", "connect"); }
  else if (d.do === "discover") { await post("discover", { category: document.getElementById("cat").value }); toast("Looking for topics. They appear here in a minute or two."); }
  else if (d.do === "revise") await post("review", { job: d.job, decision: "revise", note: document.getElementById("rv-" + d.job).value });
  else if (d.do === "autopilot") await post("autopilot", { on: !!d.on });
  else if (d.do === "posted") await post("posted", { job: d.job, url: document.getElementById("pl-" + d.job).value });
  else await post(d.do, { job: d.job, decision: d.decision });
  b.disabled = false;
});
for (const ev of ["pointerover", "focusin"]) document.addEventListener(ev, e => { const g = e.target.closest?.("[data-tip]"), t = g?.closest("figure").querySelector(".tip"); if (g && t) t.textContent = g.dataset.tip; });
document.addEventListener("input", e => {
  const f = e.target.closest("[data-form]"); if (!f) return;
  dirty.add(f.dataset.form);
  const n = document.getElementById("count"); if (n && e.target.matches("textarea")) n.textContent = tally(f.dataset.form === "idea" ? f.elements.draft.value : [...f.querySelectorAll("[name=line]")].map(x => x.value).join("\n"));
});
document.addEventListener("submit", e => { e.preventDefault(); e.target.querySelector("[data-do=plan-save],[data-do=schedule],[data-do=edit-script],[data-do=connect]")?.click(); });
document.addEventListener("click", e => {
  const a = e.target.closest('a[href^="#"]'); if (!a || !dirty.size) return;
  if (confirm("Leave without saving your changes?")) dirty.clear(); else e.preventDefault();
}, true);
addEventListener("beforeunload", e => { if (dirty.size) e.preventDefault(); });
let held = null;
document.addEventListener("dragstart", e => { held = e.target.closest?.(".chip[draggable]")?.dataset; });
document.addEventListener("dragover", e => { const c = held && e.target.closest(".day"); document.querySelectorAll(".over").forEach(x => x.classList.remove("over")); if (c) { e.preventDefault(); c.classList.add("over"); } });
document.addEventListener("dragend", () => { held = null; document.querySelectorAll(".over").forEach(x => x.classList.remove("over")); });
document.addEventListener("drop", async e => {
  const c = held && e.target.closest(".day"); if (!c) return;
  e.preventDefault();
  const h = held, at = stamp(c.dataset.day + "T" + field(+h.at).slice(11)); held = null;
  await post("schedule", { ...(h.id ? { id: +h.id } : { job: h.job }), at }, "Moved to " + when(at));
});
addEventListener("hashchange", () => { dirty.clear(); sig = ""; tick().then(() => { document.getElementById("main").focus(); scrollTo(0, 0); }); });
tick(); setInterval(tick, 3000);
