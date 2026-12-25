"use strict";
let S = null, J = null, W = [], open = null, sig = "", pick = null;
const TABS = { overview: "Now", plan: "Planner", approval: "Your OK", library: "Videos", analytics: "Analytics", content: "Find topics", animation: "Worlds", health: "Settings" };
const MORE = ["content", "animation", "health"];
const NAMES = { research: "Research", script: "Script", storyboard: "Storyboard", narration: "Narration", previews: "Scene previews", animation: "Animation", edit: "Editing", quality: "Quality check" };
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => "&#" + c.charCodeAt(0) + ";");
const link = u => /^https:\/\//.test(u || "") ? esc(u) : "#";
const cap = s => s ? s[0].toUpperCase() + s.slice(1) : "";
const gb = n => (n / 1e9).toFixed(0) + " GB";
const dur = s => s < 90 ? Math.round(s) + " sec" : s < 5400 ? Math.round(s / 60) + " min" : (s / 3600).toFixed(1) + " hr";
const when = t => new Date(t * 1000).toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
const media = (j, f) => `/media/${j}/${f}`;

// ---------------------------------------------------------------- the worlds: every video is shown by the set it is staged in
const flat = t => " " + String(t || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim() + " ";
const HOME = { "World and geography": "map_flyover", "Animals and wildlife": "jelly_ocean", "Ancient civilizations": "temple", "History and forgotten events": "ancient_ship", "Science and discoveries": "sea_lab", "Space and astronomy": "star_watch", "Archaeology and ancient technology": "gears_macro", "Strange and unbelievable facts": "dance_street" };
const world = n => W.find(w => w.name === n);
const label = n => cap(n.replaceAll("_", " "));
function match(text, category) {  // the set whose words fit an idea best; its category's set when none do
  const t = flat(text); let best = null, top = 0;
  for (const w of W) { const n = w.words.reduce((a, k) => a + (t.includes(` ${k} `) || t.includes(` ${k}s `) ? (k.includes(" ") ? 2 : 1) : 0), 0); if (n > top) [best, top] = [w, n]; }
  return best || world(HOME[category]) || W[0];
}
const lead = p => { const a = (p.art || []).filter(x => x.still || world(x.world)); return a.length ? a.reduce((m, x) => { const n = (world(x.world)?.words || []).filter(k => flat(p.title).includes(` ${k} `)).length; return n > m[1] ? [x, n] : m; }, [a[0], 0])[0] : null; };
const worldOf = p => world(lead(p)?.world) || match(`${p.title} ${p.angle || ""}`, p.category);
const still = (job, a) => a.still ? media(job, "previews/" + a.still) : `/worlds/${a.world}.jpg`;
const face = p => { const a = lead(p); return a ? still(p.job || p.id, a) : `/worlds/${worldOf(p)?.name}.jpg`; };
const glow = w => document.body.style.setProperty("--world", w?.tint || "#3a2a16");

function toast(m) { const t = document.getElementById("toast"); t.textContent = m; t.className = "on"; setTimeout(() => t.className = "", 3500); }
async function post(name, body = {}, said = "Done", form = null) {
  let d;
  try { d = await (await fetch("/api/" + name, { method: "POST", headers: { "X-Studio": "1", "Content-Type": "application/json" }, body: JSON.stringify(body) })).json(); }
  catch { d = { error: "The studio did not answer, so nothing was changed. Try again in a moment." }; toast(d.error); return d; }  // what was typed stays
  if (!d.error && form) { dirty.delete(form); document.activeElement?.blur(); }
  toast(d.error || said); sig = ""; await tick();
  if (!d.error && ["script", "review"].includes(name) && location.hash.startsWith("#approval")) scrollTo({ top: 0, behavior: "smooth" });  // the next one is up
  return d;
}

const DOING = { research: "Reading sources", script: "Writing the script", storyboard: "Choosing the scenes", narration: "Recording the voice", previews: "Drawing a test picture of each scene", animation: "Rendering", edit: "Editing sound and picture", quality: "Checking the finished video" };
const long = m => m < 60 ? `${Math.max(1, Math.round(m))} min` : m < 2880 ? `${Math.floor(m / 60)} h ${Math.round(m % 60 / 5) * 5 % 60 || ""}${Math.round(m % 60 / 5) * 5 % 60 ? " min" : ""}`.trim() : `${Math.round(m / 1440)} days`;
function why(e) {  // what stopped a video, without the technical text (that stays on its page, under the log)
  const t = String(e || "");
  for (const [k, v] of [[/no space|disk/i, "The disk was full."], [/facts could be verified|open sources/i, "Not enough sources could be checked."], [/truthful line|script|draft/i, "No script passed the fact check."], [/blender|preview|frames/i, "The renderer stopped."], [/timed? ?out|urlerror|connection|http/i, "The internet did not answer."], [/quality/i, "The finished video did not pass its checks."]]) if (k.test(t)) return v;
  return "Something went wrong.";
}
function doing(j) {  // {text, part, left} of the step in hand
  const s = j.stages.find(x => x.status === "running"), p = s?.progress; if (!s) return { text: cap(j.status), part: null };
  const scene = +(p?.note || "").match(/^S(\d+)/)?.[1], left = (p?.note || "").match(/about (\d+) min left/)?.[1];
  return { text: DOING[s.name] + (scene && s.name === "animation" ? ` scene ${scene} of ${j.art.length}` : ""), part: p ? p.done / p.total : null, left: left == null ? "" : `about ${long(+left)} left` };
}
function stageLine(j) {
  const bad = j.stages.find(s => s.status === "failed") || (j.status === "failed" && {}), n = doing(j);
  const bars = j.stages.map(s => { const p = s.status === "running" && s.progress ? 100 * s.progress.done / s.progress.total : 0; return `<i class="${s.status}" title="${NAMES[s.name]}: ${s.status}">${p ? `<u style="width:${p}%"></u>` : ""}</i>`; }).join("");
  const t = bad ? why(bad.error) + (S.aside.includes(j.id) ? "" : " The studio tries again by itself.") : j.status === "queued" ? "Waiting its turn" : [n.text, n.left].filter(Boolean).join(", ");
  return `<div class="line">${bars}</div><span class="${bad && S.aside.includes(j.id) ? "bad" : "dim"}">${esc(t)}</span>`;
}
const toggle = (what, on, name, text) => `<div class="set"><button role="switch" aria-checked="${!!on}" data-do="${what}" data-on="${on ? "" : "1"}" aria-label="${name}"></button><div><b>${name}</b><p class="dim">${text}</p></div></div>`;
const tell = () => S.notes.map(n => `<p class="note${n.help ? " help" : ""}">${esc(n.text)}${n.link ? ` <a href="${link(n.link)}" target="_blank" rel="noopener noreferrer">${esc(n.do)}</a>` : ""}</p>`).join("");
const poster = (j, sub) => `<a class="pc" href="#job/${j.id}"><img alt="" loading="lazy" src="${j.cover ? media(j.id, "cover.jpg") : face(j)}"><b>${esc(j.title || j.topic)}</b>${sub ? `<span>${sub}</span>` : ""}</a>`;
const jobRow = j => `<div class="item"><div><h3><a href="#job/${j.id}">${esc(j.title || j.topic)}</a></h3>${stageLine(j)}</div>${j.status === "failed" ? `<button data-do="retry" data-job="${j.id}">Retry</button>` : j.quality ? `<b>${j.quality.score}/100</b>` : ""}</div>`;
const list = (a, none) => a.length ? `<div class="list">${a.map(jobRow).join("")}</div>` : `<p class="dim">${none}</p>`;
const by = (...st) => S.jobs.filter(j => st.includes(j.status));

const sent = () => S.calendar.posted.filter(p => p.at * 1000 > Date.now()).map(p => ({ ...p, stage: "sent" }));  // on YouTube, not public yet
const STAGES = { sent: "On YouTube, goes public at this time", idea: "Idea", making: "Being made", script: "Script needs your OK", review: "Video needs your OK", ready: "Ready to post", failed: "Stopped", posted: "Posted" };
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
  const note = p => p.stage === "posted" ? (p.at * 1000 > Date.now() ? "Sent, goes public then" : views[p.video] == null ? "Posted" : views[p.video].toLocaleString() + " views") : p.loose ? "Suggested day" : STAGES[p.stage];
  const chip = p => `<a class="chip ${p.stage}${p.loose ? " loose" : ""}" style="--world:${worldOf(p)?.tint}" href="${href(p)}" ${p.stage === "posted" ? 'target="_blank" rel="noopener noreferrer"' : `draggable="true" data-id="${p.id || ""}" data-job="${p.job || ""}" data-at="${p.at}"`}><img alt="" loading="lazy" draggable="false" src="${face(p)}"><b>${esc(p.title)}</b><span>${note(p)}</span></a>`;
  const start = new Date(first); start.setDate(1 - weekday(first));
  let out = DAYS.map(d => `<div class="dow${S.rhythm.days.includes(d) ? " on" : ""}">${d}</div>`).join("");
  for (const d = start; d < new Date(first.getFullYear(), first.getMonth() + 1, 1) || weekday(d); d.setDate(d.getDate() + 1)) {
    const k = dayKey(d), e = (days[k] || []).sort((a, b) => a.at - b.at), past = k < today, n = `<i>${DAYS[weekday(d)]} </i>${d.getDate()}`, slot = !past && !e.length && S.rhythm.days.includes(DAYS[weekday(d)]);
    out += `<div class="day${d.getMonth() === first.getMonth() ? "" : " out"}${past ? " past" : ""}${slot ? " slot" : ""}${k === today ? " today" : ""}${e.length ? " has" : ""}" data-day="${k}">${past ? `<span class="num">${n}</span>` : `<a class="num" href="#plan/new-${k}" aria-label="Plan a video on ${d.toLocaleDateString([], { month: "long", day: "numeric" })}">${n}</a>`}${e.map(chip).join("")}</div>`;
  }
  return `<div class="cal">${out}</div>`;
}
function byWeekday() {  // average views on each weekday; null until there is enough to mean something
  const D = S.youtube.days || [];
  if (D.length < 21 || D.reduce((a, d) => a + d[1], 0) < 100) return null;
  return DAYS.map((n, i) => { const v = D.filter(d => weekday(new Date(d[0] + "T12:00")) === i).map(d => d[1]); return [n, v.length ? Math.round(v.reduce((a, b) => a + b, 0) / v.length) : 0]; });
}
const coming = () => [...sent(), ...S.plan.filter(p => p.at), ...S.calendar.upcoming.filter(v => !v.chosen).map(v => ({ ...v, stage: "ready" }))].sort((a, b) => a.at - b.at);
function until(t) {
  const a = new Date(), b = new Date(t * 1000), days = Math.round((new Date(b).setHours(0, 0, 0, 0) - a.setHours(0, 0, 0, 0)) / 864e5);
  return days < 0 ? `${-days} ${days === -1 ? "day" : "days"} ago` : days === 0 ? "today" : days === 1 ? "tomorrow" : `in ${days} days`;
}
function reel() {  // what goes out next, in order, with the empty posting days left visible
  const list = coming().map(p => ({ ...p, key: p.job || "i" + p.id })), have = new Set([...list, ...S.calendar.posted].map(p => dayKey(new Date(p.at * 1000)))), d = new Date();
  for (let i = 0; i < 14; i++, d.setDate(d.getDate() + 1)) { const k = dayKey(d); if (S.rhythm.days.includes(DAYS[weekday(d)]) && !have.has(k)) { const at = stamp(k + "T" + S.rhythm.time); if (at * 1000 > Date.now()) list.push({ key: k, gap: k, at }); } }
  return list.sort((a, b) => a.at - b.at).slice(0, 12);
}
const short = t => new Date(t * 1000).toLocaleDateString([], { weekday: "short", day: "numeric", month: "short" });
const strip = (job, art) => `<div class="strip">${art.filter(a => a.still || world(a.world)).map(a => `<img alt="" loading="lazy" src="${still(job, a)}">`).join("")}</div>`;
function boardView() {
  const cols = [["Ideas", ["idea"]], ["Script to read", ["script"]], ["Being made", ["making", "failed"]], ["Video to watch", ["review"]], ["Ready to post", ["ready"]]];
  const slot = Object.fromEntries(S.calendar.upcoming.map(v => [v.job, v]));
  const card = p => `<a class="chip ${p.stage}" style="--world:${worldOf(p)?.tint}" href="${href(p)}" ${p.stage === "posted" ? 'target="_blank" rel="noopener noreferrer"' : ""}><img alt="" loading="lazy" src="${face(p)}"><b>${esc(p.title)}</b><span>${p.stage === "failed" ? "Stopped" : p.at || slot[p.job] ? short(p.at || slot[p.job].at) : "No date yet"}</span></a>`;
  const col = (n, a, total = a.length) => `<section><h2>${n} <span>${total}</span></h2>${a.map(card).join("")}</section>`;
  const done = S.calendar.posted;
  return `<div class="board">${cols.map(([n, st]) => col(n, S.plan.filter(p => st.includes(p.stage)))).join("")}${col("Posted", done.slice(0, 6).map(p => ({ ...p, stage: "posted" })), done.length)}</div>`;
}
function goal() {
  const g = S.goal, y = S.youtube, name = m => m === "subs" ? "subscribers" : "views in total";
  const form = `<form class="row" data-form="goal"><label for="gt">Reach</label><input id="gt" type="number" name="target" min="1" step="1" value="${g?.target ?? ""}" placeholder="1000" style="width:8rem"><label class="hide" for="gm">Of</label><select id="gm" name="metric"><option value="subs">subscribers</option><option value="views" ${g?.metric === "views" ? "selected" : ""}>views in total</option></select><label for="gb">by</label><input id="gb" type="date" name="by" value="${g?.by ?? ""}"><button type="button" data-do="goal">Save goal</button></form>`;
  if (!g) return `<p class="dim">Set a number to aim for and see how close you are.</p>${form}`;
  const now = y.synced ? y[g.metric] : null, pct = now == null ? 0 : Math.min(100, 100 * now / g.target);
  const left = g.by ? Math.ceil((new Date(g.by + "T23:59") - Date.now()) / 6048e5) : 0, short = now == null ? 0 : g.target - now;
  return `<h3>${g.target.toLocaleString()} ${name(g.metric)}${g.by ? " by " + new Date(g.by + "T12:00").toLocaleDateString([], { month: "long", day: "numeric", year: "numeric" }) : ""}</h3>${now == null ? `<p class="dim">Progress shows once YouTube is connected.</p>` : `<div class="meter" role="img" aria-label="${Math.floor(pct)}% there"><i style="width:${pct}%"></i></div><p>${short <= 0 ? "You made it." : `${now.toLocaleString()} so far, ${short.toLocaleString()} to go.${left > 0 ? ` That is about ${Math.ceil(short / left).toLocaleString()} a week.` : g.by ? " The date has passed." : ""}`}</p>`}<details><summary>Change goal</summary>${form}<button class="quiet" data-do="goal-clear">Remove goal</button></details>`;
}
const nice = d => new Date(d + "T12:00").toLocaleDateString([], { month: "short", day: "numeric" });
function trend(D, unit) {  // one line over time, with the last value named
  const W = 840, H = 170, vals = D.map(d => d[1]), hi = Math.max(1, ...vals), lo = unit === "views" ? 0 : Math.min(...vals), span = hi - lo || 1, t0 = Date.parse(D[0][0]), t1 = Date.parse(D.at(-1)[0]) || 1;
  const x = d => (Date.parse(d) - t0) / (t1 - t0 || 1) * (W - 12) + 4, yy = v => H - 8 - (v - lo) / span * (H - 24), p = D.map(d => `${x(d[0]).toFixed(1)} ${yy(d[1]).toFixed(1)}`), e = D.at(-1), num = n => Math.round(n).toLocaleString();
  return `<figure class="trend"><p class="tip dim" aria-live="polite">${nice(e[0])}: ${num(e[1])} ${unit}</p><svg viewBox="0 0 ${W} 172" role="group" aria-label="${unit} over time"><line x1="0" x2="${W}" y1="${H}" y2="${H}"/>${lo ? "" : `<path class="wash" d="M${x(D[0][0])} ${H}L${p.join("L")}L${x(e[0])} ${H}z"/>`}<path d="M${p.join("L")}"/><circle cx="${x(e[0])}" cy="${yy(e[1])}" r="5"/>${D.map(d => `<g tabindex="0" class="t" role="img" aria-label="${nice(d[0])}: ${num(d[1])} ${unit}" data-tip="${nice(d[0])}: ${num(d[1])} ${unit}"><rect fill="transparent" x="${x(d[0]) - W / D.length / 2}" y="0" width="${W / D.length}" height="${H}"/><circle class="h" cx="${x(d[0])}" cy="${yy(d[1])}" r="5"/></g>`).join("")}</svg><div class="ends"><span>${nice(D[0][0])}: ${num(D[0][1])}</span><span>${nice(e[0])}: ${num(e[1])}</span></div></figure>`;
}
const spark = D => { if (!D || D.length < 2) return ""; const hi = Math.max(...D.map(d => d[1])), lo = Math.min(...D.map(d => d[1])); return `<svg class="spark" viewBox="0 0 100 30" preserveAspectRatio="none" role="img" aria-label="Views went from ${lo.toLocaleString()} to ${hi.toLocaleString()}"><path d="M${D.map((d, i) => `${100 * i / (D.length - 1)} ${28 - 26 * (d[1] - lo) / (hi - lo || 1)}`).join("L")}"/></svg>`; };
const bars = a => { const top = Math.max(1, ...a.map(r => r.views)); return a.map(r => `<div class="hbar"><span>${esc(r.name)}<br><small>${r.videos} ${r.videos === 1 ? "video" : "videos"}${r.watched == null ? "" : `, ${r.watched}% watched`}</small></span><div><i style="width:${80 * r.views / top}%"></i><b>${r.views.toLocaleString()}</b></div></div>`).join(""); };
const asSeen = v => { const p = S.calendar.posted.find(p => p.video === v.id); return p ? { ...p, id: p.job } : v; };
function posters(D, videos) {  // the video that went out on each day, under that day's bar
  const at = Object.fromEntries(D.map((d, i) => [d[0], i])), seen = {};
  videos.forEach(v => { const i = at[dayKey(new Date(v.published))]; if (i != null) (seen[i] ||= []).push(v); });
  return Object.keys(seen).length ? `<div class="under">${Object.entries(seen).map(([i, a]) => `<a href="https://www.youtube.com/shorts/${esc(a[0].id)}" target="_blank" rel="noopener noreferrer" style="left:${(+i + .5) * 100 / D.length}%"><img src="${face(asSeen(a[0]))}" alt="${esc(a.map(v => v.title).join(", "))} went out ${nice(D[i][0])}" title="${esc(a.map(v => v.title).join(", "))}"></a>`).join("")}</div><p class="dim">Pictures mark the day each video went out.</p>` : "";
}
function skyline(videos) {  // each video stands as tall as its views
  const v = videos.filter(x => x.privacy !== "private").sort((a, b) => b.views - a.views).slice(0, 9); if (!v.length) return "";
  const top = Math.max(1, v[0].views);
  return `<h2>Your videos, as tall as their views</h2><div class="sky">${v.map(x => { return `<a href="https://www.youtube.com/shorts/${esc(x.id)}" target="_blank" rel="noopener noreferrer"><b>${x.views.toLocaleString()}</b><i style="height:${24 * x.views / top}rem;background-image:url(${face(asSeen(x))})"></i><span>${esc(x.title)}</span></a>`; }).join("")}</div>`;
}
function whatWorks() {
  const w = S.working_well;
  if (w.videos < 3) return `<p class="dim">After three posted videos with their links added in the Planner, this compares your categories and opening styles. ${w.videos} so far.</p>`;
  return `<div class="cols"><section style="margin-top:0"><h3>Average views by category</h3>${bars(w.category)}</section><section style="margin-top:0"><h3>Average views by opening</h3>${bars(w.opening)}</section></div><p class="dim">${w.videos < 10 ? `Based on only ${w.videos} videos, so one hit can swing it. ` : ""}Older videos have had longer to collect views.</p>`;
}
function busiest() {
  const w = byWeekday(); if (!w) return "";
  const b = w.reduce((a, x) => x[1] > a[1] ? x : a);
  return `Over the last four weeks your channel got the most views on ${new Date(2024, 0, 1 + DAYS.indexOf(b[0])).toLocaleDateString([], { weekday: "long" })}s, about ${b[1].toLocaleString()} a day.`;
}
function ideaPage(id) {
  const fresh = id.startsWith("new"), p = fresh ? { title: "", category: localStorage.category || S.categories[0], angle: "", draft: "", notes: "", at: id.length > 3 ? stamp(id.slice(4) + "T" + S.rhythm.time) : null } : S.plan.find(x => x.id === +id);
  if (!p) return `<div class="empty"><h3>This idea is not here any more</h3><p>It was deleted, or it is already being made.</p><a class="btn" href="#plan">Back to the planner</a></div>`;
  const w = match(`${p.title} ${p.angle} ${p.draft}`, p.category); glow(w);
  return `<div class="stage"><section class="preview"><img id="pv" alt="" src="/worlds/${w.name}.jpg"><div><b id="pt">${esc(p.title) || "Your title"}</b></div><p id="pw">Milo would go here: ${label(w.name).toLowerCase()}</p></section>
    <form class="sheet" data-form="idea" data-id="${p.id || ""}"><h1>${fresh ? "Plan a video" : "Change this idea"}</h1>
    <label>Title<input class="huge" name="title" maxlength="120" value="${esc(p.title)}" placeholder="The Jellyfish That Starts Over"></label>
    <label>What is the surprise?<textarea name="angle" rows="2" maxlength="600" placeholder="It can grow young again instead of dying">${esc(p.angle)}</textarea><small>Research and the writer look for this. The picture changes as you type, to the world that fits best.</small></label>
    <div class="two"><label>Category<select name="category">${S.categories.map(c => `<option ${c === p.category ? "selected" : ""}>${c}</option>`).join("")}</select></label><label>Goes out<input type="datetime-local" name="at" value="${field(p.at)}"></label></div>
    <div class="row"><button type="button" data-do="slot">Use next free slot, ${when(S.calendar.next_slot)}</button></div>
    <label>Your script, if you want to write it yourself<textarea class="write" name="draft" rows="9" maxlength="4000" placeholder="One line for each scene, 6 to 9 lines">${esc(p.draft)}</textarea><small id="count">${tally(p.draft)}</small></label>
    <details><summary>A story shape that works</summary><ol><li>Hook: one short, surprising question or fact, 14 words at most.</li><li>Where or when it was found, told like an adventure.</li><li>What it really is, once you look closely.</li><li>The most amazing thing it could do.</li><li>The clue that helped people understand it.</li><li>The detail nobody would expect.</li><li>A last thought that stays with the viewer.</li></ol><p>Leave the script empty and the studio writes one in this shape from its research. If you write it, your words are used exactly, and you link each line to a verified fact before it is recorded.</p></details>
    <label>Notes, links and sources<textarea name="notes" rows="3" maxlength="3000">${esc(p.notes)}</textarea><small>Only for you. The studio does not read these.</small></label>
    <div class="row"><button class="go" type="button" data-do="plan-save">Save idea</button>${fresh ? "" : `<button type="button" data-do="plan-start" data-id="${p.id}">Start making it</button><button type="button" data-do="plan-remove" data-id="${p.id}">Delete idea</button>`}<a href="#plan">Back to the planner</a></div></form></div>`;
}
const tally = t => { const n = words(t), l = (t || "").split("\n").filter(x => x.trim()).length; return n ? `${l} ${l === 1 ? "line" : "lines"}, ${n} words, about ${Math.round(n * 58 / 135)} seconds. Aim for 6 to 9 lines and 76 to 135 words.` : "Aim for 6 to 9 lines and 76 to 135 words, which is 33 to 58 seconds."; };
const scriptEditor = j => `${j.issues.length ? `<div class="fix"><h3>Fix before you can approve</h3><ul>${j.issues.map(x => `<li>${esc(x)}</li>`).join("")}</ul></div>` : ""}
  <form data-form="script" data-job="${j.id}"><label class="wide">Title<input class="huge" name="title" maxlength="100" value="${esc(j.script.title)}"></label>
  <ol class="beats">${j.script.beats.map((b, i) => `<li>${j.art[i] && (j.art[i].still || world(j.art[i].world)) ? `<img alt="Scene ${i + 1}: ${label(j.art[i].world)}" src="${still(j.id, j.art[i])}">` : ""}<div><label class="hide" for="b${i}">Line ${i + 1}</label><textarea id="b${i}" name="line" rows="3" maxlength="400">${esc(b.line)}</textarea><details><summary>${b.fact_ids.length ? `Rests on ${b.fact_ids.length === 1 ? "1 fact" : b.fact_ids.length + " facts"}` : "No fact linked"}</summary>${j.claims.filter(c => j.facts.includes(c.id)).map(c => `<label class="pick"><input type="checkbox" value="${c.id}" ${b.fact_ids.includes(c.id) ? "checked" : ""}>${esc(c.text)}</label>`).join("")}</details></div></li>`).join("")}</ol>
  <small id="count">${tally(j.script.beats.map(b => b.line).join("\n"))}</small>
  <label class="wide">YouTube description<textarea name="description" rows="3" maxlength="1500">${esc(j.script.description)}</textarea><small>Sources, credits and hashtags are added underneath.</small></label>
  <div class="row"><button type="button" data-do="edit-script">Save changes</button><button type="button" class="go" data-do="script" data-job="${j.id}" data-decision="approved">Approve script</button><button type="button" data-do="script" data-job="${j.id}" data-decision="rewrite">Have the studio write it again</button><button type="button" data-do="script" data-job="${j.id}" data-decision="rejected">Skip this story</button></div></form>`;
const scheduler = j => j.posted || j.status === "rejected" ? "" : `<form class="row" data-form="date" data-job="${j.id}"><label for="at">Goes out</label><input id="at" type="datetime-local" name="at" value="${field(j.at)}"><button type="button" data-do="schedule">Save date</button><span class="dim">${j.at ? "" : "No date chosen, so it takes the next free slot when it is ready."}</span></form>`;
function columns(D, tick, every, under = "") {
  const num = n => Number(n).toLocaleString(), top = Math.max(1, ...D.map(d => d[1])), w = 840 / D.length;
  const bar = ([d, v], i) => { const h = v ? Math.max(2, 150 * v / top) : 0, bw = Math.min(24, w - 2), x = i * w + (w - bw) / 2, r = Math.min(4, h, bw / 2), t = `${tick(d)}: ${num(v)} views`; return `<g class="b" tabindex="0" role="img" aria-label="${t}" data-tip="${t}"><rect x="${i * w}" y="0" width="${w}" height="170" fill="transparent"/>${h ? `<path d="M${x} 170v${-(h - r)}q0 ${-r} ${r} ${-r}h${bw - 2 * r}q${r} 0 ${r} ${r}v${h - r}z"/>` : ""}</g>`; };
  const ends = every ? `<div class="ends each">${D.map(d => `<span>${tick(d[0])}</span>`).join("")}</div>` : `<div class="ends"><span>${tick(D[0][0])}</span><span>${tick(D[D.length - 1][0])}</span></div>`;
  return `<figure><p class="tip dim" aria-live="polite">Highest: ${num(top)} views</p><svg viewBox="0 0 840 172" role="group" aria-label="Views"><line x1="0" x2="840" y1="170" y2="170"/>${D.map(bar).join("")}</svg>${ends}${under}</figure>
    <details><summary>As a table</summary><table><tr><th>Day</th><th class="n">Views</th></tr>${D.map(d => `<tr><td>${tick(d[0])}</td><td class="n">${num(d[1])}</td></tr>`).join("")}</table></details>`;
}
const connectForm = (y, err) => `<h2>Connect your channel</h2>${err}${y.connecting ? `<div class="empty"><h3>Finish signing in with Google</h3><p>A Google tab has opened on this computer. Allow all three permissions there; your numbers appear here afterwards.</p></div>` : `
  <p>The studio can then see your numbers and, only if you turn posting on, add videos you approved. It cannot edit or delete anything. You set it up once, in about 10 minutes, and it is free.</p>
  <ol class="steps"><li>Open <a href="https://console.cloud.google.com/projectcreate" target="_blank" rel="noopener noreferrer">Google Cloud</a> with the channel's Google account and create a project. Skip any offer of a trial.</li>
  <li>Enable the <a href="https://console.cloud.google.com/apis/library/youtube.googleapis.com" target="_blank" rel="noopener noreferrer">YouTube Data API</a> and the <a href="https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com" target="_blank" rel="noopener noreferrer">YouTube Analytics API</a>.</li>
  <li>In <a href="https://console.cloud.google.com/auth/overview" target="_blank" rel="noopener noreferrer">Google Auth Platform</a>, choose Get started, then External. Under Audience, choose Publish app, or Google signs you out every 7 days.</li>
  <li>Under Clients, create a client of type Desktop app and download its JSON file. Leave it in Downloads.</li><li>Connect here. Google warns that the app is unverified; it is your own app, so choose Advanced and continue.</li></ol>
  <button class="go" data-do="connect">Connect YouTube</button>
  <details><summary>File not in Downloads?</summary><div class="row"><label for="cf">Choose the file</label><input id="cf" type="file" accept=".json,application/json"></div><p>Or paste the two codes Google shows:</p><div class="row"><label for="cid">Client ID</label><input id="cid" autocomplete="off" spellcheck="false"><label for="csec">Client secret</label><input id="csec" type="password" autocomplete="off"></div><button data-do="connect" data-own="1">Connect with these</button><p class="dim">They are saved on this computer only.</p></details>`}`;
const posting = () => {
  const y = S.youtube, err = y.posting_error ? `<p class="bad">${esc(y.posting_error)}</p>` : "";
  if (y.posting) return `${err}<div class="row"><b class="good">Posting is on.</b> <span>Each approved video is sent up to two days early and goes public at its time.</span><button data-do="posting" data-on="">Turn posting off</button></div>`;
  if (!y.can_post) return `${err}<details><summary>Let the studio post approved videos for you</summary>${y.error ? `<p class="bad">${esc(y.error)}</p>` : ""}<p>${y.connected ? "Your sign-in only covers numbers. Connect again and allow adding videos." : "Connect your channel first."}</p>${y.connected ? `<button data-do="connect">Connect again</button>` : `<a class="btn" href="#analytics">Connect YouTube</a>`}</details>`;
  return `${err}<details><summary>Let the studio post approved videos for you</summary><div class="row"><label for="kids">Are your videos made for kids?</label><select id="kids"><option value="">Choose</option><option value="no">No</option><option value="yes">Yes</option></select></div><p class="dim">Your Approve on a finished video then sends it to YouTube. It goes public at its time below. Videos that you have not approved are never sent.</p><button class="go" data-do="posting" data-on="1">Turn posting on</button></details>`;
};

const sceneNow = j => { const n = +(j.stages.find(s => s.name === "animation")?.progress?.note || "").match(/^S(\d+)/)?.[1], a = n && j.art[n - 1]; return a && (a.still || world(a.world)) ? still(j.id, a) : face(j); };  // the scene being rendered

const V = {
  overview() {
    const need = [...by("script review"), ...by("awaiting approval")], act = by("running", "queued", "paused"), bad = by("failed"), y = S.youtube, R = reel(), real = R.filter(p => !p.gap);
    const p = R.find(x => x.key === pick) || real.find(x => x.at * 1000 > Date.now() - 36e5) || real[0] || R[0], now = act.filter(j => j.status === "running"), line = act.filter(j => j.status === "queued").sort((a, b) => b.priority - a.priority || a.created - b.created), help = bad.filter(j => S.aside.includes(j.id));
    glow(!p || p.gap ? null : worldOf(p));
    const btn = !p || p.gap ? `<a class="btn go" href="#plan/new${p ? "-" + p.gap : ""}">Plan a video</a><button data-do="make">Let the studio choose</button>` : p.stage === "idea" ? `<button class="go" data-do="plan-start" data-id="${p.id}">Start making it</button><a class="btn" href="${href(p)}">Open the idea</a>` : p.stage === "sent" || (p.stage === "ready" && S.youtube.posting) ? `<a class="btn go" href="${href(p)}">Watch it</a>` : p.stage === "ready" ? `<a class="btn go" href="#plan/post">Post it</a><a class="btn" href="${href(p)}">Watch it</a>` : `<a class="btn go" href="${href(p)}">${{ script: "Read the script", review: "Watch and decide", failed: "See what stopped it" }[p.stage] || "See progress"}</a>`;
    return `<section class="show"><div class="bill"><p>${p ? `${cap(until(p.at))}, ${when(p.at)}` : "Nothing is planned"}</p><h1>${!p || p.gap ? "Nothing goes out this day" : esc(p.title)}</h1><p>${!p || p.gap ? "Milo is free. Where should he go?" : p.stage === "ready" && S.youtube.posting ? (p.at * 1000 < Date.now() ? "Its day has passed. Choose a new one to send it" : "Ready, and posts itself") : STAGES[p.stage]}</p><div class="row">${btn}</div></div>
      <div class="reel">${R.map(x => `<button data-do="feature" data-key="${x.key}" ${x === p ? 'aria-current="true"' : ""} class="${x.gap ? "gap" : ""}" style="view-transition-name:p${x.key}" aria-label="${esc(x.gap ? "Empty day" : x.title)}, ${short(x.at)}">${x.gap ? `<img alt="" src="/milo.png">` : `<img alt="" src="${face(x)}">`}<span>${short(x.at)}</span></button>`).join("")}</div></section>
      <div class="floor">${tell()}${now.map(j => { const n = doing(j); return `<section class="making"><a href="#job/${j.id}"><img alt="" src="${sceneNow(j)}"></a><div><p>Making now</p><h2><a href="#job/${j.id}">${esc(j.title || j.topic)}</a></h2>${n.part == null ? "" : `<b class="pct">${Math.floor(100 * n.part)}%</b><div class="meter"><i style="width:${100 * n.part}%"></i></div>`}<p>${esc([n.text, n.left].filter(Boolean).join(", "))}</p></div></section>`; }).join("") || `<p class="lede">${S.paused ? "Everything is paused." : line.length ? "Starting the next video." : S.autopilot ? "All caught up." : "The studio is resting. Turn autopilot on and it works by itself."}</p>`}
      ${need.length ? `<div class="top"><h2>${need.length === 1 ? "One thing needs" : need.length + " things need"} your OK</h2><a class="btn go" href="#approval">Start with the first</a></div><div class="row4">${need.slice(0, 12).map(j => poster(j, j.lines ? "Script to read" : "Video to watch")).join("")}</div>` : `<h2>Nothing needs you right now</h2><p class="dim">${S.notifies ? "Your Mac tells you when something does." : "Scripts and finished videos appear here when they do."}</p>`}
      ${line.length ? `<div class="top"><h2>Up next</h2><span class="dim">${line.length === 1 ? "1 video in line" : line.length + " videos in line"}</span></div><div class="row4 small">${line.slice(0, 14).map(j => poster(j)).join("")}</div>` : ""}
      ${help.length ? `<h2>Needs your help</h2><div class="list">${help.map(jobRow).join("")}</div>` : ""}${bad.length > help.length ? `<p class="dim">${bad.length - help.length === 1 ? "One video hit a problem. The studio tries it" : `${bad.length - help.length} videos hit a problem. The studio tries them`} again by itself.</p>` : ""}
      <div class="run">${toggle("autopilot", S.autopilot, "Autopilot", `Makes your dated ideas first, then finds its own, up to ${S.rhythm.stock} at a time. ${S.youtube.posting ? "Videos you approve are posted at their time." : "Nothing is posted for you."}`)}<button data-do="make">Make one more video</button></div>
      ${y.synced ? `<section class="tally"><div><b>${(y.subs ?? 0).toLocaleString()}</b><span>subscribers</span></div><div><b>${y.views28.toLocaleString()}</b><span>views in 28 days</span></div><div class="aim">${goal()}</div></section>${y.days.length > 1 ? `<h2>Views a day</h2>` + trend(y.days, "views") : ""}` : `<section class="tally"><div class="aim"><h2>Your channel</h2><p>Connect YouTube to see subscribers and views here.</p><a class="btn" href="#analytics">${y.connected ? "Open analytics" : "Connect YouTube"}</a></div><div class="aim">${goal()}</div></section>`}</div>`;
  },
  content() {
    return `<h2>Topics</h2><div class="row"><label for="cat">Category</label><select id="cat">${S.categories.map(c => `<option>${c}</option>`).join("")}</select><button data-do="discover">Find topics</button></div>
      ${S.topics.length ? `<div class="scroll"><table><tr><th>Topic</th><th class="n">Score</th><th class="n">Curiosity</th><th class="n">Can we show it</th><th class="n">Evidence</th><th>Status</th><th></th></tr>${S.topics.map(t => `<tr><td><b>${esc(t.title)}</b><br><span class="dim">${esc(t.category)}</span></td><td class="n">${t.total}</td><td class="n">${t.scores.curiosity ?? "-"}</td><td class="n">${t.scores.visual ?? "-"}</td><td class="n">${t.scores.confidence ?? "not read yet"}</td><td>${esc(cap(t.status))}</td><td><div class="row tight"><button data-do="plan-topic" data-topic="${t.id}">Plan it</button><button data-do="make" data-topic="${t.id}">Make now</button></div></td></tr>`).join("")}</table></div><p class="dim">Curiosity is the writing model's opinion. Evidence counts the facts actually verified.</p>` : `<div class="empty">No topics yet. Pick a category and choose Find topics.</div>`}
      <p><a class="btn" href="#plan/new">Plan your own idea</a></p><h2>Scripts and storyboards</h2>${list(S.jobs.filter(j => j.title), "Scripts appear here once one is written.")}`;
  },
  animation() {
    const h = S.health, used = {};
    S.jobs.forEach(j => new Set(j.art.map(a => a.world)).forEach(w => (used[w] ||= []).push(j)));
    return `<p class="lede">Milo has ${W.length} places to go. The studio picks the ones that fit each line of a script.</p><div class="row"><label for="wq">Find a world</label><input id="wq" type="search" placeholder="ocean, ghost, winter"></div>
      <div class="wall">${W.map(w => `<figure data-find="${esc([label(w.name), w.shows, ...w.words].join(" ").toLowerCase())}" style="--world:${w.tint}"><img alt="${esc(w.shows)}" loading="lazy" src="/worlds/${w.name}.jpg"><figcaption><b>${label(w.name)}</b><span>${used[w.name] ? `In ${used[w.name].length === 1 ? "1 video" : used[w.name].length + " videos"}` : "Not used yet"}</span><small>Words that call for it: ${w.words.slice(0, 6).map(esc).join(", ")}</small></figcaption></figure>`).join("")}</div>
      <h2>Rendering</h2>${list(S.jobs.filter(j => j.stages.some(s => s.name === "animation" && s.status !== "pending")), "No renders yet.")}
      <h2>Render settings</h2><p>${cap(h.engine)} renderer, ${h.render_width}x${h.render_width * 16 / 9} at ${h.samples} samples, ${30 / h.frame_step} rendered frames a second${h.frame_step > 1 ? ", smoothed to 30" : ""}. Finished files are always 1080x1920. Change these in config.json.</p>
      <details><summary>Asset licences</summary><div class="scroll"><table><tr><th>Asset</th><th>Source</th><th>Licence</th><th>Attribution</th><th>Restrictions</th></tr>${S.assets.map(a => `<tr><td>${esc(a.kind)}</td><td>${esc(a.source)}</td><td>${esc(a.licence)}</td><td>${esc(a.attribution)}</td><td>${esc(a.restrictions)}</td></tr>`).join("")}</table></div></details>`;
  },
  library() {
    const v = S.jobs.filter(j => j.video), rest = S.jobs.filter(j => !j.video && !["rejected", "approved"].includes(j.status)), order = ["running", "script review", "queued", "failed", "paused"];
    const says = { running: "Being made", "script review": "Script to read", queued: "In line", failed: "Hit a problem", paused: "Paused" };
    return (v.length ? `<div class="wall">${v.map(j => `<a href="#job/${j.id}" style="--world:${worldOf(j)?.tint}"><img loading="lazy" alt="" src="${j.cover ? media(j.id, "cover.jpg") : face(j)}"><div><b>${esc(j.title || j.topic)}</b><span>${{ approved: "Approved", rejected: "Rejected", "awaiting approval": "Needs your OK" }[j.status] || esc(cap(j.status))}</span></div></a>`).join("")}</div>` : `<p class="lede">No finished videos yet.${rest.length ? " These are on their way." : " The first one appears once you approve a script and it renders."}</p>`)
      + (rest.length ? `<h2>On the way</h2><div class="shelf">${rest.sort((a, b) => order.indexOf(a.status) - order.indexOf(b.status)).map(j => poster(j, says[j.status])).join("")}</div>` : "");
  },
  approval(id) {  // one thing at a time; the next one comes up by itself
    const all = [...by("awaiting approval"), ...by("script review")], j = all.find(x => x.id === id) || all[0];
    if (!j) return `<p class="lede">You are all caught up. Scripts and finished videos come here for your OK.</p>`;
    glow(worldOf(j));
    const n = all.indexOf(j), pic = a => a && (a.still || world(a.world)) ? `<img alt="${label(a.world)}" loading="lazy" src="${still(j.id, a)}">` : "";
    const queue = all.length > 1 ? `<div class="top"><span class="dim">${n + 1} of ${all.length}</span><a href="#approval/${all[(n + 1) % all.length].id}">Decide later, show the next</a></div>` : "";
    const rest = all.length > 1 ? `<h2>Also waiting</h2><div class="row4 small">${all.filter(x => x !== j).map(x => `<a class="pc" href="#approval/${x.id}"><img alt="" loading="lazy" src="${x.cover ? media(x.id, "cover.jpg") : face(x)}"><b>${esc(x.title || x.topic)}</b><span>${x.lines ? "Script" : "Video"}</span></a>`).join("")}</div>` : "";
    if (j.status === "awaiting approval") return queue + `<section class="big"><video controls playsinline preload="metadata" poster="${media(j.id, "cover.jpg")}" src="${media(j.id, "final.mp4")}"></video><div><h2>${esc(j.title)}</h2>${decide(j)}${quality(j.quality)}<a href="#job/${j.id}">See sources, script and storyboard</a></div></section>` + rest;
    return queue + `<section class="tale"><h2><a href="#job/${j.id}">${esc(j.title || j.topic)}</a></h2>${j.issues.length ? `<p class="bad">${esc(j.issues[0])}</p>` : ""}<ol class="frames">${(j.lines || []).map((l, i) => `<li>${pic(j.art[i])}<p>${esc(l)}</p></li>`).join("")}</ol><div class="row decide"><button class="go" data-do="script" data-job="${j.id}" data-decision="approved">Approve script</button><a class="btn" href="#job/${j.id}">Edit script</a><button data-do="script" data-job="${j.id}" data-decision="rewrite">Write it again</button><button data-do="script" data-job="${j.id}" data-decision="rejected">Skip this story</button></div></section>` + rest;
  },
  plan(id) {
    if (id && id !== "post") return ideaPage(id);
    const c = S.calendar, ideas = S.plan.filter(p => p.stage === "idea"), board = localStorage.view === "board";
    const row = p => `<div class="item pic"><img alt="" loading="lazy" src="${face(p)}"><div><h3><a href="${href(p)}">${esc(p.title)}</a></h3><span class="dim">${esc(p.category)}. ${p.at ? "Goes out " + when(p.at) : "No date yet"}${p.draft ? ". Has your own script" : ""}</span></div><button data-do="plan-start" data-id="${p.id}">Start making it</button></div>`;
    const known = new Set(c.posted.map(p => p.video)), links = (S.youtube.videos || []).filter(v => !known.has(v.id));
    return `<div class="head"><h1>${board ? "Every video" : month().toLocaleDateString([], { month: "long", year: "numeric" })}</h1>${board ? "" : `<button data-do="month" data-by="-1" aria-label="Previous month">Earlier</button><button data-do="month" data-by="0">This month</button><button data-do="month" data-by="1" aria-label="Next month">Later</button>`}<div class="switch" role="group" aria-label="View"><button data-do="view" data-view="calendar" aria-pressed="${!board}">Calendar</button><button data-do="view" data-view="board" aria-pressed="${board}">Board</button></div><a class="btn go" href="#plan/new">Plan a video</a></div>
      ${board ? boardView() : grid()}
      <form class="quick" data-form="quick"><label class="hide" for="qi">Quick idea</label><input id="qi" name="title" maxlength="120" placeholder="Had an idea? Write it here and press Enter"><label class="hide" for="qc">Category</label><select id="qc" name="category">${S.categories.map(x => `<option ${x === localStorage.category ? "selected" : ""}>${x}</option>`).join("")}</select><button type="button" data-do="quick">Save idea</button></form>
      ${board ? "" : `<p class="dim">Choose a day to plan a video on it, or drag a video to another day. ${busiest()}</p>`}
      <h2 id="post">Ready to post</h2>${posting()}${c.upcoming.length ? `${S.youtube.posting ? "" : `<p class="dim">Copy the title and description into YouTube Studio with the video. Then paste the link back here so its numbers can be followed.</p>`}<div class="list">${c.upcoming.map(v => `<div class="post"><img alt="" loading="lazy" src="${v.cover ? media(v.job, "cover.jpg") : face(v)}"><div><h3><a href="#job/${v.job}">${esc(v.title)}</a></h3><span class="${v.late ? "bad" : "dim"}">${v.late && S.youtube.posting ? "Not sent, its day has passed. Open it and choose a new one. Was due " : v.late ? "Was due " : v.chosen ? "Goes out " : "Suggested slot "}${when(v.at)}</span><div class="row"><a class="btn" download="${v.job}.mp4" href="${media(v.job, "final.mp4")}">Download video</a><button data-do="copy" data-job="${v.job}" data-what="title">Copy title</button>${v.description ? `<button data-do="copy" data-job="${v.job}" data-what="description">Copy description</button>` : ""}<a class="btn" href="https://studio.youtube.com" target="_blank" rel="noopener noreferrer">Open YouTube Studio</a></div><div class="row"><label for="pl-${v.job}">Link after posting</label><input id="pl-${v.job}" list="mine" placeholder="youtube.com/shorts/…"><button data-do="posted" data-job="${v.job}">Mark as posted</button></div></div></div>`).join("")}</div><datalist id="mine">${links.map(v => `<option value="https://youtube.com/shorts/${esc(v.id)}">${esc(v.title)}</option>`).join("")}</datalist>` : `<p class="dim">No approved videos are ready. The next free slot is ${when(c.next_slot)}.</p>`}
      ${board ? "" : `<h2>Ideas</h2>${ideas.length ? `<div class="list">${ideas.map(row).join("")}</div><p class="dim">Autopilot makes ideas with a date first, earliest first. The rest wait until you give them a date or start them.</p>` : `<p class="dim">No ideas saved yet.</p>`}`}
      <h2>Posting days</h2><p class="dim">Videos without a date of their own go out on these days.</p><form class="row" data-form="rhythm"><fieldset class="days"><legend class="hide">Days</legend>${DAYS.map(d => `<label><input type="checkbox" name="day" value="${d}" ${S.rhythm.days.includes(d) ? "checked" : ""}>${d}</label>`).join("")}</fieldset><label for="rt">at</label><input id="rt" type="time" name="time" value="${esc(S.rhythm.time)}"><button type="button" data-do="rhythm">Save posting days</button></form>`;
  },
  analytics() {
    const y = S.youtube, num = n => n == null ? "-" : Number(n).toLocaleString();
    const err = y.error ? `<p class="bad">${esc(y.error)}</p>` : "";
    if (y.synced) {
      const D = y.days, week = byWeekday(), grown = S.history.subs;
      const chart = D.length ? columns(D, nice, false, posters(D, y.videos)) : `<p class="dim">YouTube has no daily numbers yet. They usually lag by a day or two.</p>`;
      const weekly = week ? `<h2>Average views by weekday</h2>${columns(week, d => d, true)}<p class="dim">From the last four weeks. A day you posted on gets a lift, so treat this as a hint.</p>` : "";
      return `${y.connected ? err : connectForm(y, err)}<p class="lede say"><em>${num(y.subs)}</em> people subscribe. The channel got <em>${num(y.views28)}</em> views in the last 28 days, and <em>${num(y.views)}</em> since it began.</p>
        <div class="row">${y.connected ? `<button data-do="sync">Refresh now</button><button data-do="disconnect">Disconnect</button>` : ""}<span class="dim">From YouTube, ${when(y.synced)}</span></div>${skyline(y.videos)}<h2>Views a day</h2>${chart}<div class="cols"><div><h2>Subscribers over time</h2>${grown.length > 1 ? trend(grown, "subscribers") : `<p class="dim">The line starts once there are two days of numbers. One is saved each day the studio is open.</p>`}</div><div>${weekly}</div></div><h2>What is working</h2>${whatWorks()}
        <h2>Every video in numbers</h2>${y.videos.length ? `<div class="scroll"><table><tr><th>Video</th><th>Growth</th><th class="n">Views</th><th class="n">Watched</th><th class="n">Likes</th><th class="n">New subscribers</th></tr>${y.videos.map(v => `<tr><td><a href="https://www.youtube.com/shorts/${esc(v.id)}" target="_blank" rel="noopener noreferrer">${esc(v.title)}</a></td><td>${spark(S.history.videos[v.id]) || `<span class="dim">Needs two days</span>`}</td><td class="n">${num(v.views)}</td><td class="n">${v.watched_pct == null ? "-" : Math.round(v.watched_pct) + "%"}</td><td class="n">${num(v.likes)}</td><td class="n">${num(v.subs)}</td></tr>`).join("")}</table></div><p class="dim">Watched is the average share of the video people see. Over 100% means people replay it.</p>` : `<p class="dim">No videos on the channel yet.</p>`}`;
    }
    if (y.connected) return `<h2>Channel performance</h2>${err}<div class="empty"><h3>Connected, no numbers yet</h3><p>They arrive after the first refresh.</p><button data-do="sync">Refresh now</button></div>`;
    return connectForm(y, err);
  },
  health() {
    const h = S.health, ok = (b, y, n) => `<span class="${b ? "good" : "bad"}">${b ? y : n}</span>`;
    return `${tell()}<div class="sets">${toggle("autopilot", S.autopilot, "Autopilot", "Finds stories, writes scripts and renders the ones you approve, without being asked.")}
      ${toggle("script-check", S.approve_scripts, "Ask me about every script", "Off: scripts that pass the fact check go straight to rendering, including the ones waiting now. Scripts you wrote or changed always wait for you, and so does every finished video.")}
      ${toggle("crisp", S.crisp, "Sharper opening and close-ups", "The first seconds of each video are smoother and full size, and Milo's close-ups are sharper. Off renders a little faster.")}
      ${toggle("edge", S.edge, "Light along Milo's edge", "A thin line of light that shows his ears, arms and legs. Off keeps him completely flat black.")}
      ${S.managed ? toggle("auto-update", S.auto_update, "Update by itself", `Between two videos, and only to a version that starts properly. ${S.update ? "A new version is ready." : ""}`) : ""}</div>
      ${S.managed ? `<div class="row"><button data-do="update">${S.update ? "Update now" : "Look for an update"}</button></div>` : ""}
      ${posting()}
      <h2>This computer</h2><table><tr><td>Writing program</td><td>${ok(h.model, "Ready", "Not ready")}</td></tr><tr><td>Narration voice</td><td>${ok(h.voice, "Ready", "Missing")}</td></tr><tr><td>Renderer</td><td>${ok(h.blender, "Ready", "Missing")}</td></tr><tr><td>Free disk</td><td>${gb(h.disk_free)} of ${gb(h.disk)}</td></tr><tr><td>Memory in use</td><td>${gb(h.ram_used)} of ${gb(h.ram)}</td></tr><tr><td>Processor</td><td>${h.cpu.toFixed(0)}% busy, ${h.cores} cores</td></tr></table>
      <h2>Internet use</h2>${S.network.length ? `<div class="scroll"><table><tr><th>Site</th><th>Why</th><th class="n">Requests</th><th class="n">Refused</th><th class="n">Received</th><th>Last</th></tr>${S.network.map(n => `<tr><td>${esc(n.host)}</td><td>${esc(n.purpose)}</td><td class="n">${n.n}</td><td class="n">${n.failed}</td><td class="n">${(n.bytes / 1e6).toFixed(1)} MB</td><td>${when(n.last)}</td></tr>`).join("")}</table></div>` : `<p class="dim">None yet.</p>`}<p class="dim">These are the only sites the studio can contact while it works. It uploads nothing unless you turn posting on, and then only videos that you approved.</p>`;
  },
};
const quality = q => q ? `<details ${q.passed ? "" : "open"}><summary>${q.passed ? "Passed every required check" : "Did not pass the checks"}, ${q.score}/100</summary><div class="scroll"><table>${q.checks.map(c => `<tr><td class="${c.ok ? "good" : c.critical ? "bad" : ""}">${c.ok ? "Pass" : c.critical ? "Fail" : "Note"}</td><td>${esc(c.name)}</td><td class="dim">${esc(c.detail)}</td></tr>`).join("")}</table></div></details><details><summary>What only you can judge</summary><ul>${q.human.map(h => `<li>${esc(h)}</li>`).join("")}</ul></details>` : "";
const decide = j => `${S.youtube.posting && j.status === "awaiting approval" ? `<p>Posting is on: when you approve this, it is sent to YouTube and goes public at its time.</p>` : ""}<div class="row"><button class="go" data-do="review" data-job="${j.id}" data-decision="approved">Approve</button><button data-do="review" data-job="${j.id}" data-decision="rejected">Reject</button></div>
  <details><summary>Something to fix?</summary><div class="row"><label for="rv-${j.id}">Make it again from the</label><select id="rv-${j.id}"><option value="script">script</option><option value="storyboard">scenes</option><option value="narration">voice</option><option value="animation">rendering</option><option value="edit">editing</option></select><button data-do="revise" data-job="${j.id}">Make it again</button></div></details>`;

function jobPage(j) {
  if (!j) return "<p>Loading</p>";
  glow(worldOf(j));
  const st = j.storyboard || [];
  return `<div class="big">${j.video ? `<video controls playsinline preload="metadata" poster="${media(j.id, "cover.jpg")}" src="${media(j.id, "final.mp4")}"></video>` : `<img class="poster" alt="" src="${face(j)}">`}
    <div><h1>${esc(j.title || j.topic)}</h1><p class="dim">${esc(j.category)}, ${esc(j.status)}, started ${when(j.created)}</p>${stageLine(j)}${scheduler(j)}
    ${j.video ? `<div class="row"><a class="btn" download="${j.id}.mp4" href="${media(j.id, "final.mp4")}">Download video</a><a class="btn" download="${j.id}.jpg" href="${media(j.id, "cover.jpg")}">Download cover</a></div>` : ""}${["awaiting approval", "approved", "rejected"].includes(j.status) ? decide(j) : ""}${quality(j.quality)}</div></div>
    ${j.status === "script review" && j.script?.beats && j.facts ? scriptEditor(j) : ""}
    ${j.notes ? `<h2>Your notes</h2><pre>${esc(j.notes)}</pre>` : ""}
    ${st.length && j.status !== "script review" ? `<h2>Storyboard</h2><div class="shots">${st.map(s => `<div>${j.previews.includes(s.id + ".png") ? `<img loading="lazy" alt="${esc(s.visual)}" src="${media(j.id, "previews/" + s.id + ".png")}">` : world(s.template) ? `<img loading="lazy" alt="${esc(s.visual)}" src="/worlds/${s.template}.jpg">` : ""}<p>${esc(s.narration)}</p><dl><dt>Scene</dt><dd>${esc(s.visual)}</dd><dt>Milo</dt><dd>${s.host?.on ? (s.host.talk ? "speaks to camera" : "acts it out") + ", " + esc(s.host.mood) : "off screen"}</dd><dt>Camera</dt><dd>${esc(s.camera_move.replace("_", " "))}</dd><dt>Light</dt><dd>${esc(s.lighting)}</dd><dt>Sound</dt><dd>${esc(s.sfx)}</dd><dt>Length</dt><dd>${s.duration ? s.duration.toFixed(1) + " sec" : "set by narration"}</dd><dt>Facts</dt><dd>${s.fact_ids.join(", ")}</dd></dl></div>`).join("")}</div>` : ""}
    <h2>Evidence</h2><div class="list">${j.claims.map(c => `<div><h3>${c.id}. ${esc(c.text)}</h3><span class="${c.status === "corroborated" ? "good" : c.status === "single" ? "" : "bad"}">${esc(c.note || cap(c.status))}</span><blockquote>${esc(c.quote)}</blockquote><a href="${link(c.url)}" target="_blank" rel="noopener noreferrer">${esc(c.source)} (${esc(c.year)})</a></div>`).join("") || "<div>No facts yet.</div>"}</div>
    ${j.description ? `<h2>YouTube description</h2><button data-do="copy" data-what="page">Copy description</button><pre>${esc(j.description)}</pre>` : ""}
    <details><summary>Time spent and log</summary><table>${j.stages.map(s => `<tr><td>${NAMES[s.name]}</td><td>${s.status}</td><td class="n">${dur(s.wall)}</td><td class="n">${s.attempts} tries</td></tr>`).join("")}</table><pre>${j.logs.map(l => `${when(l.ts)}  ${l.stage || ""}  ${esc(l.message)}`).join("\n")}</pre></details>`;
}

function find() {  // narrows the Worlds page to what is typed there
  const q = document.getElementById("wq"); if (!q) return;
  const t = q.value.toLowerCase().trim(); document.querySelectorAll("[data-find]").forEach(x => { x.hidden = !x.dataset.find.includes(t); });
}
function draw() {
  const [tab, id] = (location.hash.slice(1) || "overview").split("/");
  const wait = by("awaiting approval").length + S.stock.scripts;
  const go = (k, x = "") => `<a href="#${k}" ${k === tab ? 'aria-current="page"' : ""}>${TABS[k]}${x}</a>`, menu = document.getElementById("more");
  document.getElementById("tabs").innerHTML = Object.keys(TABS).filter(k => !MORE.includes(k)).map(k => go(k, k === "approval" && wait ? `<i>${wait}</i>` : "")).join("");
  menu.querySelector("div").innerHTML = MORE.map(k => go(k)).join(""); menu.classList.toggle("here", MORE.includes(tab));
  document.getElementById("brand").textContent = cap(S.channel.toLowerCase()).replace(/ \w/g, x => x.toUpperCase());
  document.body.dataset.page = tab === "plan" && id && id !== "post" ? "idea" : tab in TABS || tab === "job" ? tab : "overview";
  document.getElementById("livetext").textContent = S.paused ? "Paused" : S.working ? (n => n ? "Rendering " + n : "Working")(by("running").map(j => doing(j)).filter(n => n.part != null).map(n => Math.floor(100 * n.part) + "%")[0]) : S.autopilot ? "Autopilot on" : "Resting";
  const p = document.getElementById("pause"); p.textContent = S.paused ? "Resume" : "Pause"; p.dataset.do = S.paused ? "resume" : "pause";
  const plain = { content: 1, animation: 1, library: 1, approval: 1, health: 1, analytics: 1 };
  const html = (plain[tab] ? `<div class="head"><h1>${TABS[tab]}</h1></div>` : "") + (tab === "job" ? jobPage(J?.id === id ? J : null) : (V[tab === "calendar" ? "plan" : tab] || V.overview)(id));
  const m = document.getElementById("main"), playing = [...m.querySelectorAll("video")].some(v => !v.paused || v.currentTime > 0), busy = m.contains(document.activeElement) && document.activeElement.matches("select,input,textarea");
  const key = tab + id + html;
  if (dirty.size && open === location.hash) return;
  if (key !== sig && !(((playing && sig) || busy) && open === location.hash)) {
    const same = open === location.hash, shown = same ? [...m.querySelectorAll("details[open]>summary")].map(x => x.textContent) : [];  // a refresh keeps open sections, and typing outside the forms
    const typed = same ? [...m.querySelectorAll("input[id]:not([type=file],form *),select[id]:not(form *)")].map(x => [x.id, x.value]) : [];
    m.innerHTML = html; sig = key;
    for (const x of m.querySelectorAll("details>summary")) if (shown.includes(x.textContent)) x.parentNode.open = true;
    for (const [i, v] of typed) { const x = document.getElementById(i); if (x) x.value = v; }
    find();
  }
  open = location.hash;
}
let ver, missed = 0;
async function tick() {
  try {
    if (!W.length) W = await (await fetch("/api/worlds")).json();
    S = await (await fetch("/api/state")).json();
    const [tab, id] = location.hash.slice(1).split("/");
    if (tab === "job") J = await (await fetch("/api/job/" + id)).json();
    if (ver !== undefined && ver !== S.version && !dirty.size) return location.reload();  // a new studio is running
    ver = S.version; missed = 0; document.body.classList.remove("away");
    draw();
  } catch (e) { if (e instanceof TypeError || e instanceof SyntaxError) { if (++missed > 1) document.body.classList.add("away"); } else throw e; }
}
document.addEventListener("click", async e => {
  const b = e.target.closest("[data-do]"); if (!b) return;
  const d = b.dataset, f = b.closest("form"); b.disabled = true;
  if (d.do === "make") { const r = await post("make", d.topic ? { topic: +d.topic } : {}); if (r.job) location.hash = "job/" + r.job; }
  else if (d.do === "month") { shift = +d.by ? shift + +d.by : 0; sig = ""; draw(); }
  else if (d.do === "feature") { const go = () => { pick = d.key; sig = ""; const at = document.querySelector(".reel").scrollLeft; draw(); document.querySelector(".reel").scrollLeft = at; }; document.startViewTransition && !matchMedia("(prefers-reduced-motion:reduce)").matches ? document.startViewTransition(go) : go(); }
  else if (d.do === "view") { localStorage.view = d.view; sig = ""; draw(); }
  else if (d.do === "quick") { const v = f.elements; localStorage.category = v.category.value; if (!(await post("plan", { title: v.title.value, category: v.category.value }, "Idea saved", "quick")).error) document.getElementById("qi")?.focus(); }
  else if (d.do === "goal") { const v = f.elements; if (!+v.target.value) toast("Write a number to aim for"); else await post("goal", { target: +v.target.value, metric: v.metric.value, by: v.by.value }, "Goal saved", "goal"); }
  else if (d.do === "goal-clear") await post("goal", {}, "Goal removed", "goal");
  else if (d.do === "rhythm") await post("rhythm", { days: [...f.querySelectorAll(":checked")].map(x => x.value), time: f.elements.time.value }, "Posting days saved", "rhythm");
  else if (d.do === "copy") { const v = S.calendar.upcoming.find(x => x.job === d.job); try { await navigator.clipboard.writeText(d.what === "page" ? J.description : v[d.what]); toast(d.what === "title" ? "Title copied" : "Description copied"); } catch { toast("The browser did not allow copying. Open the video's page and select the text."); } }
  else if (d.do === "slot") { f.elements.at.value = field(S.calendar.next_slot); dirty.add("idea"); }
  else if (d.do === "plan-save") { const v = f.elements, r = await post("plan", { id: +f.dataset.id || null, title: v.title.value, category: v.category.value, angle: v.angle.value, at: stamp(v.at.value), draft: v.draft.value, notes: v.notes.value }, "Idea saved", "idea"); if (r.plan) location.hash = "plan"; }
  else if (d.do === "plan-start") { if (dirty.has("idea")) toast("Save your changes first"); else { const r = await post("plan-start", { id: +d.id }, "Started"); if (r.job) location.hash = "job/" + r.job; } }
  else if (d.do === "plan-remove") { if (confirm("Delete this idea and its script?")) { dirty.delete("idea"); const r = await post("plan-remove", { id: +d.id }, "Idea deleted"); if (!r.error) location.hash = "plan"; } }
  else if (d.do === "plan-topic") { const r = await post("plan-topic", { topic: +d.topic }, "Added to the planner"); if (r.plan) location.hash = "plan/" + r.plan; }
  else if (d.do === "schedule") await post("schedule", { job: f.dataset.job, at: stamp(f.elements.at.value) }, "Date saved", "date");
  else if (d.do === "edit-script") await post("edit-script", { job: f.dataset.job, title: f.elements.title.value, description: f.elements.description.value, beats: [...f.querySelectorAll(".beats li")].map(li => ({ line: li.querySelector("textarea").value, fact_ids: [...li.querySelectorAll(":checked")].map(c => +c.value) })) }, "Script saved", "script");
  else if (d.do === "script" && dirty.has("script")) toast("Save your changes first");
  else if (d.do === "connect") {
    const val = n => document.getElementById(n)?.value.trim() || "", file = d.own && document.getElementById("cf")?.files[0];
    if (d.own && !file && !val("cid")) toast("Choose the file or paste both codes");
    else await post("connect", file ? { client: await file.text() } : d.own ? { id: val("cid"), secret: val("csec") } : {}, "Finish signing in on the Google tab");
  }
  else if (d.do === "posting") await post("posting", { on: !!d.on, kids: document.getElementById("kids")?.value }, d.on ? "Posting is on" : "Posting is off");
  else if (d.do === "discover") { await post("discover", { category: document.getElementById("cat").value }); toast("Looking for topics. They appear here in a minute or two."); }
  else if (d.do === "revise") await post("review", { job: d.job, decision: "revise", note: document.getElementById("rv-" + d.job).value });
  else if (["script-check", "auto-update", "crisp", "edge"].includes(d.do)) await post(d.do, { on: !!d.on }, "Saved");
  else if (d.do === "update") await post("update", {}, "Updating. The page comes back by itself in a minute or two.");
  else if (d.do === "autopilot") await post("autopilot", { on: !!d.on });
  else if (d.do === "posted") await post("posted", { job: d.job, url: document.getElementById("pl-" + d.job).value });
  else await post(d.do, { job: d.job, decision: d.decision });
  b.disabled = false;
});
for (const ev of ["pointerover", "focusin"]) document.addEventListener(ev, e => { const g = e.target.closest?.("[data-tip]"), t = g?.closest("figure").querySelector(".tip"); if (g && t) t.textContent = g.dataset.tip; });
document.addEventListener("input", e => {
  if (e.target.id === "wq") return find();
  const f = e.target.closest("[data-form]"); if (!f) return;
  dirty.add(f.dataset.form);
  if (f.dataset.form === "idea") { const v = f.elements, w = match(`${v.title.value} ${v.angle.value} ${v.draft.value}`, v.category.value), im = document.getElementById("pv"), src = `/worlds/${w.name}.jpg`; if (!im.src.endsWith(src)) im.src = src; glow(w); document.getElementById("pt").textContent = v.title.value || "Your title"; document.getElementById("pw").textContent = `Milo would go here: ${label(w.name).toLowerCase()}`; }
  const n = document.getElementById("count"); if (n && e.target.matches("textarea")) n.textContent = tally(f.dataset.form === "idea" ? f.elements.draft.value : [...f.querySelectorAll("[name=line]")].map(x => x.value).join("\n"));
});
document.addEventListener("submit", e => { e.preventDefault(); e.target.querySelector("[data-do=plan-save],[data-do=quick],[data-do=goal],[data-do=rhythm],[data-do=schedule],[data-do=edit-script],[data-do=connect]")?.click(); });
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
addEventListener("hashchange", () => { dirty.clear(); sig = ""; tick().then(() => { document.getElementById("main").focus({ preventScroll: true }); const p = location.hash === "#plan/post" && document.getElementById("post"); p ? p.scrollIntoView() : scrollTo(0, 0); }); });
(async function beat() { try { await tick(); } finally { setTimeout(beat, document.hidden ? 15000 : 3000); } })();
document.addEventListener("visibilitychange", () => document.hidden || tick());
document.addEventListener("click", e => { const m = document.getElementById("more"); if (!e.target.closest("#more summary")) m.open = false; });
