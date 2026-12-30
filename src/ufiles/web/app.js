"use strict";
let S = null, J = null, ALL = [], W = [], open = null, sig = "", P = "/c/" + (localStorage.channel || "main");  // P: the channel on screen
const TABS = { overview: "Home", plan: "Plan", approval: "Approve", library: "Videos", analytics: "Analytics", money: "Money", health: "Settings" };
const ALIAS = { calendar: "plan", content: "plan", channels: "channels" };
const ICONS = { overview: "M4 11l8-7 8 7v9h-5v-6H9v6H4z", plan: "M4 6h16v14H4zM4 10h16M8 3v4M16 3v4", approval: "M4 12l5 5L20 6", library: "M4 5h16v14H4zM10 9l5 3-5 3z", analytics: "M5 20v-7M12 20V5M19 20v-11", money: "M12 3v18M17 7c-1-2-9-3-9 1s9 3 9 7-8 4-10 1", health: "M4 7h9M19 7h1M4 17h1M11 17h9M16 5v4M8 15v4", more: "M5 12h.01M12 12h.01M19 12h.01" };
const icon = k => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICONS[k]}"/></svg>`;
const NAMES = { research: "Research", script: "Script", storyboard: "Storyboard", narration: "Narration", previews: "Scene previews", animation: "Animation", edit: "Editing", quality: "Quality check" };
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => "&#" + c.charCodeAt(0) + ";");
const link = u => /^https:\/\//.test(u || "") ? esc(u) : "#";
const cap = s => s ? s[0].toUpperCase() + s.slice(1) : "";
const gb = n => (n / 1e9).toFixed(0) + " GB";
const dur = s => s < 90 ? Math.round(s) + " sec" : s < 5400 ? Math.round(s / 60) + " min" : (s / 3600).toFixed(1) + " hr";
const when = t => new Date(t * 1000).toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
const media = (j, f) => `${P}/media/${j}/${f}`;
const named = n => n === n.toUpperCase() ? cap(n.toLowerCase()).replace(/ \w/g, x => x.toUpperCase()) : n;
const cash = c => (c / 100).toLocaleString([], { style: "currency", currency: S.money.currency, minimumFractionDigits: c % 100 ? 2 : 0 });
const count = n => n == null ? "-" : n >= 1e6 ? (n / 1e6).toFixed(n % 1e6 ? 1 : 0) + " million" : Math.round(n).toLocaleString();

// ---------------------------------------------------------------- the worlds: every video is shown by the set it is staged in
const flat = t => " " + String(t || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim() + " ";
const HOME = { "World and geography": "map_flyover", "Animals and wildlife": "jelly_ocean", "Ancient civilizations": "temple", "History and forgotten events": "ancient_ship", "Science and discoveries": "sea_lab", "Space and astronomy": "star_watch", "Archaeology and ancient technology": "gears_macro", "Strange and unbelievable facts": "dance_street" };
const world = n => W.find(w => w.name === n);
const label = n => world(n)?.title || cap(n.replaceAll("_", " "));
const comic = () => S.format === "comedy";  // a made-up comedy channel for TikTok: a cast instead of facts, and TikTok instead of YouTube
const site = () => comic() ? "TikTok" : "YouTube";
const clip = v => /^https:/.test(v) ? link(v) : "https://www.youtube.com/shorts/" + v;
function match(text, category) {  // the set whose words fit an idea best; its category's set when none do
  const t = flat(text); let best = null, top = 0;
  for (const w of W) { const n = w.words.reduce((a, k) => a + (t.includes(` ${k} `) || t.includes(` ${k}s `) ? (k.includes(" ") ? 2 : 1) : 0), 0); if (n > top) [best, top] = [w, n]; }
  return best || world(HOME[category]) || W[0];
}
const lead = p => { const a = (p.art || []).filter(x => x.still || world(x.world)); return a.length ? a.reduce((m, x) => { const n = (world(x.world)?.words || []).filter(k => flat(p.title).includes(` ${k} `)).length; return n > m[1] ? [x, n] : m; }, [a[0], 0])[0] : null; };
const worldOf = p => world(lead(p)?.world) || match(`${p.title} ${p.angle || ""}`, p.category);
const still = (job, a) => a.still ? media(job, "previews/" + a.still) : `/worlds/${a.world}.jpg`;
const face = p => { const a = lead(p); return a ? still(p.job || p.id, a) : `/worlds/${worldOf(p)?.name}.jpg`; };

function toast(m) { const t = document.getElementById("toast"); t.textContent = m; t.className = "on"; setTimeout(() => t.className = "", 3500); }
async function post(name, body = {}, said = "Done", form = null) {
  let d;
  try { d = await (await fetch(`${P}/api/${name}`, { method: "POST", headers: { "X-Studio": "1", "Content-Type": "application/json" }, body: JSON.stringify(body) })).json(); }
  catch { d = { error: "The studio did not answer, so nothing was changed. Try again in a moment." }; toast(d.error); return d; }  // what was typed stays
  if (!d.error && form) { dirty.delete(form); document.activeElement?.blur(); }
  toast(d.error || said); if (!d.error && form) sig = ""; await tick();  // a saved form is drawn anew; everything else is patched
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
  const s = j.stages.find(x => x.status === "running"), p = s?.progress; if (!s) return { text: j.status === "needs voices" ? "Waiting for its recorded voices" : cap(j.status), part: null };
  const id = (p?.note || "").match(/^S\d+[a-z]?/)?.[0], scene = id ? j.art.findIndex(a => a.id === id) + 1 : 0, left = (p?.note || "").match(/about (\d+) min left/)?.[1];
  return { text: DOING[s.name] + (scene && s.name === "animation" ? ` scene ${scene} of ${j.art.length}` : ""), part: p ? p.done / p.total : null, left: left == null ? "" : `about ${long(+left)} left` };
}
function stageLine(j) {
  const bad = j.stages.find(s => s.status === "failed") || (j.status === "failed" && {}), n = doing(j);
  const bars = j.stages.map(s => { const p = s.status === "running" && s.progress ? 100 * s.progress.done / s.progress.total : 0; return `<i class="${s.status}" title="${NAMES[s.name]}: ${s.status}">${p ? `<u style="width:${p}%"></u>` : ""}</i>`; }).join("");
  const t = bad ? why(bad.error) + (S.aside.includes(j.id) ? "" : " The studio tries again by itself.") : j.status === "queued" ? "Waiting its turn" : [n.text, n.left].filter(Boolean).join(", ");
  return `<div class="line">${bars}</div><span class="${bad && S.aside.includes(j.id) ? "bad" : "dim"}">${esc(t)}</span>`;
}
const toggle = (what, on, name, text) => `<div class="set"><button role="switch" aria-checked="${!!on}" data-do="${what}" data-on="${on ? "" : "1"}" aria-label="${name}"></button><div><b>${name}</b>${text ? `<p class="dim">${text}</p>` : ""}</div></div>`;
const tell = () => S.notes.map(n => `<p class="note${n.help ? " help" : ""}">${esc(n.text)}${n.link ? ` <a href="${link(n.link)}" target="_blank" rel="noopener noreferrer">${esc(n.do)}</a>` : ""}${n.voices ? ` <button data-do="voices">Bring in the voices</button>` : ""}</p>`).join("");
const poster = (j, sub) => `<a class="pc" href="#job/${j.id}"><img alt="" loading="lazy" src="${j.cover ? media(j.id, "cover.jpg") : face(j)}"><b>${esc(j.title || j.topic)}</b>${sub ? `<span>${sub}</span>` : ""}</a>`;
const jobRow = j => `<div class="item"><div><h3><a href="#job/${j.id}">${esc(j.title || j.topic)}</a></h3>${stageLine(j)}</div>${j.status === "failed" ? `<button data-do="retry" data-job="${j.id}">Retry</button>` : j.quality ? `<b>${j.quality.score}/100</b>` : ""}</div>`;
const list = (a, none) => a.length ? `<div class="list">${a.map(jobRow).join("")}</div>` : `<p class="dim">${none}</p>`;
const by = (...st) => S.jobs.filter(j => st.includes(j.status));

const sent = () => S.calendar.posted.filter(p => p.at * 1000 > Date.now()).map(p => ({ ...p, stage: "sent" }));  // on YouTube, not public yet
const STAGES = { sent: "On YouTube, goes public at this time", idea: "Idea", making: "Being made", script: "Script needs your OK", review: "Video needs your OK", ready: "Ready to post", failed: "Stopped", posted: "Posted" };
const href = p => p.job ? "#job/" + p.job : p.video ? clip(p.video) : "#plan/" + p.id;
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
  const g = S.goal, y = S.youtube, name = m => m === "subs" ? (comic() ? "followers" : "subscribers") : comic() ? "views in 30 days" : "views in total";
  const form = `<form class="row" data-form="goal"><label for="gt">Reach</label><input id="gt" type="number" name="target" min="1" step="1" value="${g?.target ?? ""}" placeholder="1000" style="width:8rem"><label class="hide" for="gm">Of</label><select id="gm" name="metric"><option value="subs">${name("subs")}</option><option value="views" ${g?.metric === "views" ? "selected" : ""}>${name("views")}</option></select><label for="gb">by</label><input id="gb" type="date" name="by" value="${g?.by ?? ""}"><button type="button" data-do="goal">Save goal</button></form>`;
  if (!g) return `<p class="dim">Set a number to aim for and see how close you are.</p>${form}`;
  const now = comic() ? (g.metric === "subs" ? S.tiktok?.followers : S.tiktok?.views30) ?? null : y.synced ? y[g.metric] : null, pct = now == null ? 0 : Math.min(100, 100 * now / g.target);
  const left = g.by ? Math.ceil((new Date(g.by + "T23:59") - Date.now()) / 6048e5) : 0, short = now == null ? 0 : g.target - now;
  return `<h3>${g.target.toLocaleString()} ${name(g.metric)}${g.by ? " by " + new Date(g.by + "T12:00").toLocaleDateString([], { month: "long", day: "numeric", year: "numeric" }) : ""}</h3>${now == null ? `<p class="dim">${comic() ? "Progress shows once you type your numbers in under Analytics." : "Progress shows once YouTube is connected."}</p>` : `<div class="meter" role="img" aria-label="${Math.floor(pct)}% there"><i style="width:${pct}%"></i></div><p>${short <= 0 ? "You made it." : `${now.toLocaleString()} so far, ${short.toLocaleString()} to go.${left > 0 ? ` That is about ${Math.ceil(short / left).toLocaleString()} a week.` : g.by ? " The date has passed." : ""}`}</p>`}<details><summary>Change goal</summary>${form}<button class="quiet" data-do="goal-clear">Remove goal</button></details>`;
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
  const w = match(`${p.title} ${p.angle} ${p.draft}`, p.category);
  return `<div class="stage"><section class="preview"><img id="pv" alt="" src="/worlds/${w.name}.jpg"><div><b id="pt">${esc(p.title) || "Your title"}</b></div><p id="pw">${!comic() && S.host ? "Milo would go here" : "It would play here"}: ${label(w.name).toLowerCase()}</p></section>
    <form class="sheet" data-form="idea" data-id="${p.id || ""}"><h1>${fresh ? "Plan a video" : "Change this idea"}</h1>
    <label>Title<input class="huge" name="title" maxlength="120" value="${esc(p.title)}" placeholder="${comic() ? "My best friend got a job at the zoo" : "The Jellyfish That Starts Over"}"></label>
    <label>${comic() ? "What goes wrong, and what is the twist?" : "What is the surprise?"}<textarea name="angle" rows="2" maxlength="600" placeholder="${comic() ? "He lets the monkeys out on his first day. They elect him mayor." : "It can grow young again instead of dying"}">${esc(p.angle)}</textarea><small>${comic() ? "The writer builds the story around this." : "Research and the writer look for this."} The picture changes as you type, to the world that fits best.</small></label>
    <div class="two"><label>Category<select name="category">${S.categories.map(c => `<option ${c === p.category ? "selected" : ""}>${c}</option>`).join("")}</select></label><label>Goes out<input type="datetime-local" name="at" value="${field(p.at)}"></label></div>
    <div class="row"><button type="button" data-do="slot">Use next free slot, ${when(S.calendar.next_slot)}</button></div>
    <label>Your script, if you want to write it yourself<textarea class="write" name="draft" rows="9" maxlength="4000" placeholder="${comic() ? "My best friend got a job at the zoo.\nMoose: I opened all the doors.\nNia: Why?" : "One line for each scene, 6 to 9 lines"}">${esc(p.draft)}</textarea><small id="count">${tally(p.draft)}</small></label>
    <details><summary>A story shape that works</summary>${comic() ? `<ol><li>Say something absurd as if it were normal: “My best friend just got hired as a principal.”</li><li>He does the worst possible thing, with total confidence.</li><li>It gets worse three times, and each time is bigger than expected.</li><li>Someone reacts like a normal person would.</li><li>A small thing from the start comes back.</li><li>The last line changes what the whole story meant.</li></ol><p>Start a line with a name and a colon to let someone speak: ${W.filter(w => w.person && w.name !== "who_biscuit").map(w => esc(w.title)).join(", ")}. A line without a name is Jay telling it. Leave the script empty and the studio writes the whole story from your idea.</p>` : `<ol><li>Hook: one short, surprising question or fact, 14 words at most.</li><li>Where or when it was found, told like an adventure.</li><li>What it really is, once you look closely.</li><li>The most amazing thing it could do.</li><li>The clue that helped people understand it.</li><li>The detail nobody would expect.</li><li>A last thought that stays with the viewer.</li></ol><p>Leave the script empty and the studio writes one in this shape from its research. If you write it, your words are used exactly, and you link each line to a verified fact before it is recorded.</p>`}</details>
    <label>Notes, links and sources<textarea name="notes" rows="3" maxlength="3000">${esc(p.notes)}</textarea><small>Only for you. The studio does not read these.</small></label>
    <div class="row"><button class="go" type="button" data-do="plan-save">Save idea</button>${fresh ? "" : `<button type="button" data-do="plan-start" data-id="${p.id}">Start making it</button><button type="button" data-do="plan-remove" data-id="${p.id}">Delete idea</button>`}<a href="#plan">Back to the planner</a></div></form></div>`;
}
const tally = t => { if (comic()) { const n = words(t), [a, b] = S.words; return `${n ? `${n} words, about ${Math.round(n * .29)} seconds. ` : ""}Aim for ${a} to ${b} words, so it stays ${S.lengths[S.length].name}.`; } const n = words(t), l = (t || "").split("\n").filter(x => x.trim()).length; return n ? `${l} ${l === 1 ? "line" : "lines"}, ${n} words, about ${Math.round(n * 58 / 135)} seconds. Aim for 6 to 9 lines and 76 to 135 words.` : "Aim for 6 to 9 lines and 76 to 135 words, which is 33 to 58 seconds."; };
const scriptEditor = j => `${j.issues.length ? `<div class="fix"><h3>Fix before you can approve</h3><ul>${j.issues.map(x => `<li>${esc(x)}</li>`).join("")}</ul></div>` : ""}
  <form data-form="script" data-job="${j.id}"><label class="wide">Title<input class="huge" name="title" maxlength="100" value="${esc(j.script.title)}"></label>
  <ol class="beats">${comic() ? j.script.beats.map((b, i) => `<li>${world("who_" + b.who) ? `<img alt="${esc(b.name)}" src="/worlds/who_${esc(b.who)}.jpg">` : ""}<div><label for="b${i}"><b>${esc(b.name)}</b>${b.aside ? ` <span class="dim">tells it</span>` : ""}</label><textarea id="b${i}" name="line" rows="3" maxlength="400">${esc(b.line)}</textarea></div></li>`).join("") : j.script.beats.map((b, i) => `<li>${j.art[i] && (j.art[i].still || world(j.art[i].world)) ? `<img alt="Scene ${i + 1}: ${label(j.art[i].world)}" src="${still(j.id, j.art[i])}">` : ""}<div><label class="hide" for="b${i}">Line ${i + 1}</label><textarea id="b${i}" name="line" rows="3" maxlength="400">${esc(b.line)}</textarea><details><summary>${b.fact_ids.length ? `Rests on ${b.fact_ids.length === 1 ? "1 fact" : b.fact_ids.length + " facts"}` : "No fact linked"}</summary>${j.claims.filter(c => j.facts.includes(c.id)).map(c => `<label class="pick"><input type="checkbox" value="${c.id}" ${b.fact_ids.includes(c.id) ? "checked" : ""}>${esc(c.text)}</label>`).join("")}</details></div></li>`).join("")}</ol>
  <small id="count">${tally(j.script.beats.map(b => b.line).join("\n"))}</small>
  <label class="wide">${site()} ${comic() ? "caption" : "description"}<textarea name="description" rows="3" maxlength="1500">${esc(j.script.description)}</textarea><small>${comic() ? `Added after it: ${j.script.hashtags.map(h => "#" + esc(h)).join(" ")}. Swear words are bleeped by themselves.` : "Sources, credits and hashtags are added underneath."}</small></label>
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
  if (comic()) return "";  // by hand: TikTok keeps what small programs send private until it has reviewed the program
  const y = S.youtube, err = y.posting_error ? `<p class="bad">${esc(y.posting_error)}</p>` : "";
  if (y.posting) return `${err}<div class="row"><b class="good">Posting is on.</b> <span>Each approved video is sent up to two days early and goes public at its time.</span><button data-do="posting" data-on="">Turn posting off</button></div>`;
  if (!y.can_post) return `${err}<details><summary>Let the studio post approved videos for you</summary>${y.error ? `<p class="bad">${esc(y.error)}</p>` : ""}<p>${y.connected ? "Your sign-in only covers numbers. Connect again and allow adding videos." : "Connect your channel first."}</p>${y.connected ? `<button data-do="connect">Connect again</button>` : `<a class="btn" href="#analytics">Connect YouTube</a>`}</details>`;
  return `${err}<details><summary>Let the studio post approved videos for you</summary><div class="row"><label for="kids">Are your videos made for kids?</label><select id="kids"><option value="">Choose</option><option value="no">No</option><option value="yes">Yes</option></select></div><div class="row"><label for="ai">Do they show altered scenes that look real?</label><select id="ai"><option value="">Leave it to me in YouTube Studio</option><option value="no">No, they are clearly animated</option><option value="yes">Yes</option></select></div><p class="dim">Your Approve on a finished video then sends it to YouTube. It goes public at its time below. Videos that you have not approved are never sent.</p><button class="go" data-do="posting" data-on="1">Turn posting on</button></details>`;
};

const sceneNow = j => { const n = (j.stages.find(s => s.name === "animation")?.progress?.note || "").match(/^S\d+[a-z]?/)?.[0], a = n && j.art.find(x => x.id === n); return a && (a.still || world(a.world)) ? still(j.id, a) : face(j); };  // the scene being rendered

function needs() {  // everything that waits for the owner, the most useful first
  const out = [], v = by("awaiting approval"), s = by("script review"), pics = by("picture review"), help = by("failed").filter(j => S.aside.includes(j.id)), y = S.youtube, late = S.calendar.upcoming.filter(u => u.late || (!y.posting && u.at * 1000 < Date.now() + 864e5));
  const many = (n, a, b) => n === 1 ? a : `${n} ${b}`;
  if (v.length) out.push({ h: many(v.length, "A video is ready to watch", "videos are ready to watch"), p: "Approve it and it takes its place in the calendar.", go: "Watch it", to: "#approval/" + v[0].id, story: v[0], n: v.length });
  if (late.length) out.push({ h: many(late.length, `Post “${late[0].title}”`, "videos are due to go out"), p: y.posting ? "Its day has passed. Choose a new one." : comic() ? "Download it, add it in TikTok, then paste the link back." : "Download it, add it in YouTube Studio, then paste the link back.", go: y.posting ? "Choose a day" : "Show me how", to: y.posting ? "#job/" + late[0].job : "#library" });
  if (s.length) out.push({ h: many(s.length, "A script is ready to read", "scripts are ready to read"), p: "It takes about a minute each. Rendering starts after you approve.", go: "Read the first", to: "#approval/" + s[0].id, story: s[0], n: s.length });
  if (pics.length) out.push({ h: many(pics.length, "A storyboard is ready", "storyboards are ready"), p: "See every picture before it is rendered. Change the ones you do not like.", go: "See the pictures", to: "#approval/" + pics[0].id, story: pics[0], n: pics.length });
  if (help.length) out.push({ h: many(help.length, "A video needs your help", "videos need your help"), p: "The studio tried three times and stopped.", go: "See what happened", to: "#job/" + help[0].id });
  const due = S.results.videos.filter(r => r.due);
  if (due.length) out.push({ h: many(due.length, `Read the numbers of “${due[0].title}”`, "videos have their 72-hour numbers"), p: "It has been out for about 72 hours. These numbers are the ones that get compared.", go: "Type them in", to: "#analytics" });
  if (comic()) { if (!S.tiktok && S.calendar.posted.length) out.push({ h: "Add your TikTok numbers", p: "Followers and views, typed in once a week, show how close you are to being paid.", go: "Add them", to: "#analytics" }); }
  else if (!y.connected) out.push({ h: "Connect YouTube", p: "It takes about 10 minutes, once. Then your numbers and your progress towards being paid show up here.", go: "Connect YouTube", to: "#analytics" });
  return out;
}
function week() {
  const d = new Date(), all = [...coming(), ...S.calendar.posted.filter(p => p.at * 1000 <= Date.now()).map(p => ({ ...p, stage: "posted" }))];
  return `<div class="week">${[...Array(7)].map((_, i) => { const x = new Date(d.getFullYear(), d.getMonth(), d.getDate() + i), k = dayKey(x), a = all.filter(p => dayKey(new Date(p.at * 1000)) === k), p = a[0], slot = S.rhythm.days.includes(DAYS[weekday(x)]);
    const name = i === 0 ? "Today" : i === 1 ? "Tomorrow" : x.toLocaleDateString([], { weekday: "long" });
    return p ? `<a class="wd has" href="${href(p)}" ${p.job || p.id ? "" : 'target="_blank" rel="noopener noreferrer"'}><span>${name}</span><img alt="" src="${face(p)}"><b>${esc(p.title)}</b><small class="${["script", "review", "failed"].includes(p.stage) ? "ask" : ""}">${p.stage === "sent" ? "On YouTube, waiting" : STAGES[p.stage]}${a.length > 1 ? `, and ${a.length - 1} more` : ""}</small></a>` : `<a class="wd${slot ? " slot" : ""}" href="#plan/new-${k}"><span>${name}</span><b>${slot ? "Plan a video" : ""}</b>${slot ? "<small>Posting day, still free</small>" : `<small class="hide">Plan a video on ${name}</small>`}</a>`; }).join("")}</div>`;
}
const gauge = n => `<div class="gauge"><div><b>${n.what}</b><span>${n.have == null ? "Not known yet" : `${count(n.have)} of ${count(n.need)}`}</span></div><div class="meter" role="img" aria-label="${Math.floor(Math.min(100, 100 * (n.have || 0) / n.need))}% there"><i style="width:${Math.min(100, 100 * (n.have || 0) / n.need)}%"></i></div>${n.done ? `<p class="good">Reached</p>` : n.days ? `<p class="dim">At the pace of the last four weeks: ${n.days > 1825 ? "more than five years" : `around ${new Date(Date.now() + n.days * 864e5).toLocaleDateString([], { month: "long", year: "numeric" })}`}.</p>` : n.aim ? `<p class="dim">That is about ${n.aim.toLocaleString()} views a day. You get about ${n.daily.toLocaleString()} now. ${n.or ? `Or ${n.or.need.toLocaleString()} ${n.or.what}${n.or.have ? ` (${n.or.have.toLocaleString()} so far)` : ""}.` : ""}</p>` : ""}</div>`;
const tier = t => `<section class="panel"><div class="bar"><h2>${t.name}</h2>${t.open ? `<b class="good">You can apply</b>` : ""}</div><p class="dim">${t.unlocks}</p>${t.needs.map(gauge).join("") || comic() ? `<p>10,000 followers and 100,000 video views in the last 30 days.</p>` : `<p>${t.subs.toLocaleString()} subscribers and ${count(t.shorts)} Shorts views in 90 days${t.uploads ? `, with ${t.uploads} new public videos` : ""}.</p>`}${t.open ? comic() ? `<p>Apply in the TikTok app: your profile, TikTok Studio, Monetization.</p>` : `<a class="btn go" href="https://studio.youtube.com" target="_blank" rel="noopener noreferrer">Apply in YouTube Studio</a>` : ""}</section>`;
function nearest() {
  const r = S.money.road, t = r.tiers.find(t => !t.open);
  if (comic()) return r.known ? r.tiers[0].needs.map(gauge).join("") : `<p>TikTok pays from 10,000 followers and 100,000 views in 30 days. <a href="#analytics">Type your numbers in</a> to see how far along you are.</p>`;
  if (!r.known) return `<p>The first step is ${r.tiers[0].subs} subscribers and ${count(r.tiers[0].shorts)} Shorts views in 90 days. Ad money starts at 1,000 and 10 million.</p>`;
  return t ? `<p class="dim">Next step: ${t.name.toLowerCase()}</p>${t.needs.filter(n => n.what !== "Public videos in 90 days" || !n.done).map(gauge).join("")}` : `<p>Both of YouTube's thresholds are reached. Apply in YouTube Studio if you have not yet.</p>`;
}
const tiktokNow = () => S.tiktok ? `<div class="figs"><div><b>${S.tiktok.followers.toLocaleString()}</b><span>followers</span></div><div><b>${S.tiktok.views30.toLocaleString()}</b><span>views in 30 days</span></div><div><b>${cash(S.money.books.month)}</b><span>this month</span></div></div>${S.tiktok.days.length > 1 ? trend(S.tiktok.days.map(d => [d[0], d[1]]), "followers") : ""}` : `<p>Type in your followers and views once a week, and your progress shows up here.</p><a class="btn" href="#analytics">Add my numbers</a>`;
const channelForm = (c, fresh) => `<form class="sheet chanform${!fresh && c.format === "comedy" ? " comedy" : ""}" data-form="channel">${fresh ? `<fieldset class="kinds"><legend>What it makes</legend><label><input type="radio" name="format" value="facts" checked><img alt="" src="/worlds/temple.jpg"><b>True stories</b><span>Checked facts for YouTube Shorts</span></label><label><input type="radio" name="format" value="comedy"><img alt="" src="/worlds/who_moose.jpg"><b>Comedy</b><span>Made-up stories with a cast, for TikTok</span></label></fieldset>` : ""}<label>Name<input name="channel" maxlength="40" value="${esc(c.channel)}" placeholder="Tiny Machines"></label><label class="facts">Line under the name at the end of each video<input name="tagline" maxlength="48" value="${esc(c.tagline)}"></label>
  <label>What it is about, one subject on each line<textarea name="topics" rows="${fresh ? 5 : 8}" placeholder="How machines work\nInventions that failed">${esc((c.categories || []).join("\n"))}</textarea><small class="facts">The studio looks for topics in these. The ${W.length} scenes suit history, nature, science, space and mysteries best. A subject far from those, such as cooking, needs new scenes first.</small><small class="funny">Kinds of stories, such as Friends, Family, Work and school, Holidays. The studio adds what is coming up in the calendar by itself.</small></label>
  <div class="two"><label class="facts">Narrator<select name="voice">${Object.entries(S.voices).map(([k, v]) => `<option value="${k}" ${k === c.voice ? "selected" : ""}>${esc(v)}</option>`).join("")}</select></label><fieldset class="swatches"><legend>Colour</legend>${S.colors.map((x, i) => `<label style="--c:${x}"><input type="radio" name="color" value="${x}" aria-label="Colour ${i + 1}" ${x === c.color ? "checked" : ""}></label>`).join("")}</fieldset></div>
  <label class="pick facts"><input type="checkbox" name="host" ${c.host ? "checked" : ""}>Milo the cat appears in the videos</label><div class="row"><button type="button" data-main class="go" data-do="${fresh ? "channel-new" : "channel-save"}">${fresh ? "Create channel" : "Save channel"}</button></div></form>`;

const V = {
  overview() {  // what needs you, what is being made, what goes out this week, how close the money is
    const act = by("running"), line = by("queued").sort((a, b) => b.priority - a.priority || a.created - b.created), bad = by("failed"), y = S.youtube, [one, ...more] = needs();
    const cell = (j, s) => { const p = s.status === "running" && s.progress ? 100 * s.progress.done / s.progress.total : 0; return `<i class="${s.status}" title="${NAMES[s.name]}">${s.status === "running" ? `<u style="width:${p || 100}%"></u>` : ""}</i>`; };
    const row = j => { const n = doing(j), on = j.status === "running"; return `<a class="reelrow${on ? " on" : ""}" data-key="${j.id}" href="#job/${j.id}"><img alt="" loading="lazy" src="${on ? sceneNow(j) : face(j)}"><div><b>${esc(j.title || j.topic)}</b><span>${on ? esc([n.text, n.part == null ? "" : Math.floor(100 * n.part) + "%", n.left].filter(Boolean).join(", ")) : j.status === "failed" ? "Hit a problem, tries again by itself" : "Waiting its turn"}</span></div><p>${j.stages.map(s => cell(j, s)).join("")}</p></a>`; };
    const rows = [...act, ...line.slice(0, act.length ? 5 : 6), ...bad.filter(j => !S.aside.includes(j.id)).slice(0, 2)], rest = line.length - (act.length ? 5 : 6);
    const shown = one?.story || act[0] || line[0] || S.plan[0];
    return `${tell()}<section class="lead">${shown ? `<img alt="" src="${face(shown)}">` : ""}<div><h1>${esc(one ? one.h : "Nothing needs you")}</h1>${one?.story ? `<h3>${esc(one.story.title || one.story.topic)}</h3>` : ""}<p>${esc(one ? one.p : `${S.autopilot ? "The studio carries on by itself." : "Autopilot is off, so the studio makes only what you start."} ${S.notifies ? "Your Mac tells you when something comes up." : ""}`)}</p><a class="btn go" href="${one ? one.to : "#plan/new"}">${one ? one.go : "Plan a video"}</a></div></section>
      ${more.length ? `<ul class="also">${more.map(t => `<li><a href="${t.to}">${esc(t.h)}</a></li>`).join("")}</ul>` : ""}
      <div class="bar"><h2>In production</h2><button data-do="make">Make one more</button>${toggle("autopilot", S.autopilot, "Autopilot", "")}</div>
      ${rows.length ? `<div class="sheetboard panel"><div class="heads" aria-hidden="true">${S.stages.map(k => `<span>${{ research: comic() ? "Idea" : "Facts", previews: "Test", storyboard: "Scenes", narration: "Voice", animation: "Render", edit: "Edit", quality: "Check" }[k] || NAMES[k]}</span>`).join("")}</div>${rows.map(row).join("")}</div>${rest > 0 ? `<p><a href="#library">${rest} more in line</a></p>` : ""}` : `<p>${S.paused ? "Everything on this channel is paused." : "No video is being made. Start one, or turn autopilot on and the studio finds its own."}</p>`}
      ${!act.length && line.length ? `<p class="dim">${S.paused ? "Paused. Resume to carry on." : S.channels.some(c => c.slug !== S.slug && c.now) ? "Another channel has the computer now. This one is next in turn." : "The first one is about to start."}</p>` : ""}
      <div class="bar"><h2>This week</h2><a href="#plan">Calendar</a></div>${week()}
      <section class="field"><div class="panel"><div class="bar"><h2>${S.money.road.tiers.every(t => t.open) ? "Ready to be paid" : `Until ${site()} pays you`}</h2><a href="#money">Money</a></div>${nearest()}</div>
      <div class="panel"><div class="bar"><h2>Your channel</h2>${y.synced || comic() ? `<a href="#analytics">Analytics</a>` : ""}</div>${comic() ? tiktokNow() : y.synced ? `<div class="figs"><div><b>${(y.subs ?? 0).toLocaleString()}</b><span>subscribers</span></div><div><b>${y.views28.toLocaleString()}</b><span>views in 28 days</span></div><div><b>${cash(S.money.books.month)}</b><span>this month</span></div></div>${y.days.length > 1 ? trend(y.days, "views") : ""}` : `<p>Connect YouTube and your subscribers, views and progress show up here.</p><a class="btn" href="#analytics">${y.connected ? "Open Analytics" : "Connect YouTube"}</a>`}</div></section>`;
  },
  animation() {
    const h = S.health, used = {};
    if (comic()) { const wall = a => `<div class="wall">${a.map(w => `<figure><img alt="${esc(w.shows)}" loading="lazy" src="/worlds/${w.name}.jpg"><figcaption><b>${esc(w.title)}</b><span>${esc(cap(w.shows.replace(/^.*?: /, m => w.person ? "" : m)))}</span></figcaption></figure>`).join("")}</div>`;
      const one = w => { const k = w.name.replace("who_", ""), c = S.cast[k] || {}; return `<figure><img alt="${esc(w.shows)}" loading="lazy" src="/worlds/${w.name}.jpg"><figcaption><b>${esc(w.title)}</b><span>${esc(cap(c.about || ""))}</span><span class="dim">${c.videos ? `In ${c.videos === 1 ? "1 video" : c.videos + " videos"}, last in “${esc(c.last)}”` : "Not in a video yet"}</span>${c.voice ? `<button class="quiet" data-do="hear" data-who="${k}">Hear the voice</button>` : ""}</figcaption></figure>`; };
      return `<h1>The cast</h1><p>The same people come back in every story, each with their own voice. That is what makes viewers follow a channel.</p><div class="wall">${W.filter(w => w.person).map(one).join("")}</div><h2>Places</h2>${wall(W.filter(w => !w.person))}`; }
    S.jobs.forEach(j => new Set(j.art.map(a => a.world)).forEach(w => (used[w] ||= []).push(j)));
    return `<div class="head"><h1>Scenes</h1><label class="hide" for="wq">Find a scene</label><input id="wq" type="search" placeholder="Find: ocean, ghost, winter"></div><p>${W.length} places a video can be set in. The studio picks the ones that fit each line of a script.</p>
      <div class="wall">${W.map(w => `<figure data-find="${esc([label(w.name), w.shows, ...w.words].join(" ").toLowerCase())}"><img alt="${esc(w.shows)}" loading="lazy" src="/worlds/${w.name}.jpg"><figcaption><b>${label(w.name)}</b><span>${used[w.name] ? `In ${used[w.name].length === 1 ? "1 video" : used[w.name].length + " videos"}` : "Not used yet"}</span></figcaption></figure>`).join("")}</div>
      <h2>Render settings</h2><p>${cap(h.engine)} renderer, ${h.render_width}x${h.render_width * 16 / 9} at ${h.samples} samples, ${30 / h.frame_step} rendered frames a second${h.frame_step > 1 ? ", smoothed to 30" : ""}. Finished files are always 1080x1920. Change these in config.json.</p>
      <details><summary>Asset licences</summary><div class="scroll"><table><tr><th>Asset</th><th>Source</th><th>Licence</th><th>Attribution</th><th>Restrictions</th></tr>${S.assets.map(a => `<tr><td>${esc(a.kind)}</td><td>${esc(a.source)}</td><td>${esc(a.licence)}</td><td>${esc(a.attribution)}</td><td>${esc(a.restrictions)}</td></tr>`).join("")}</table></div></details>`;
  },
  library() {
    const c = S.calendar, v = S.jobs.filter(j => j.video), rest = S.jobs.filter(j => !j.video && !["rejected", "approved"].includes(j.status)), order = ["running", "picture review", "script review", "queued", "failed", "paused"];
    const says = { running: "Being made", "script review": "Script to read", "picture review": "Pictures to see", queued: "In line", failed: "Hit a problem", paused: "Paused" };
    const known = new Set(c.posted.map(p => p.video)), links = (S.youtube.videos || []).filter(x => !known.has(x.id));
    return `<h1>Videos</h1><h2>Ready to post</h2>${posting()}${c.upcoming.length ? `<div class="list">${c.upcoming.map(v => `<div class="post"><img alt="" loading="lazy" src="${v.cover ? media(v.job, "cover.jpg") : face(v)}"><div><h3><a href="#job/${v.job}">${esc(v.title)}</a></h3><span class="${v.late ? "bad" : "dim"}">${v.late && S.youtube.posting ? "Not sent, its day has passed. Open it and choose a new one. Was due " : v.late ? "Was due " : v.chosen ? "Goes out " : "Suggested slot "}${when(v.at)}</span>
        ${S.youtube.posting ? "" : `<ol class="do3"><li><a class="btn" download="${v.job}.mp4" href="${media(v.job, "final.mp4")}">Download video</a></li><li>${comic() ? "" : `<button data-do="copy" data-job="${v.job}" data-what="title">Copy title</button>`}${v.description ? `<button data-do="copy" data-job="${v.job}" data-what="description">Copy ${comic() ? "caption" : "description"}</button>` : ""}</li><li><a class="btn" href="${comic() ? "https://www.tiktok.com/tiktokstudio/upload" : "https://studio.youtube.com"}" target="_blank" rel="noopener noreferrer">Open ${comic() ? "TikTok upload" : "YouTube Studio"}</a></li><li><label class="hide" for="pl-${v.job}">Link after posting</label><input id="pl-${v.job}" list="mine" placeholder="Paste the link here"><button data-do="posted" data-job="${v.job}">Mark as posted</button></li></ol>`}</div></div>`).join("")}</div><datalist id="mine">${links.map(v => `<option value="https://youtube.com/shorts/${esc(v.id)}">${esc(v.title)}</option>`).join("")}</datalist>` : `<p class="dim">Videos you approve wait here until they go out. The next free slot is ${when(c.next_slot)}.</p>`}
      ${rest.length ? `<h2>On the way</h2><div class="shelf">${rest.sort((a, b) => order.indexOf(a.status) - order.indexOf(b.status)).map(j => poster(j, says[j.status])).join("")}</div>` : ""}
      <h2>Finished</h2>${v.length ? `<div class="shelf">${v.map(j => poster(j, { approved: known.size && c.posted.some(p => p.job === j.id) ? "Posted" : "Approved", rejected: "Rejected", "awaiting approval": "Needs your OK" }[j.status] || cap(j.status))).join("")}</div>` : `<p class="dim">The first one appears once a script is approved and rendered.</p>`}`;
  },
  approval(id) {  // one thing at a time; the next one comes up by itself
    const all = [...by("awaiting approval"), ...by("picture review"), ...by("script review")], j = all.find(x => x.id === id) || all[0];
    if (!j) return `<h1>Nothing to approve</h1><p>Scripts and finished videos come here for your OK. You get one at a time, and the next comes up by itself.</p><a class="btn" href="#overview">Back to Home</a>`;
      const n = all.indexOf(j), pic = a => a && (a.still || world(a.world)) ? `<img alt="${label(a.world)}" loading="lazy" src="${still(j.id, a)}">` : "";
    const queue = all.length > 1 ? `<div class="top"><span class="dim">${n + 1} of ${all.length}</span><a href="#approval/${all[(n + 1) % all.length].id}">Skip for now</a></div>` : "";
    const rest = all.length > 1 ? `<h2>Also waiting</h2><div class="row4 small">${all.filter(x => x !== j).map(x => `<a class="pc" href="#approval/${x.id}"><img alt="" loading="lazy" src="${x.cover ? media(x.id, "cover.jpg") : face(x)}"><b>${esc(x.title || x.topic)}</b><span>${x.lines ? "Script" : x.status === "picture review" ? "Pictures" : "Video"}</span></a>`).join("")}</div>` : "";
    if (j.status === "awaiting approval") return queue + `<section class="big"><video controls playsinline preload="metadata" poster="${media(j.id, "cover.jpg")}" src="${media(j.id, "final.mp4")}"></video><div><h2>${esc(j.title)}</h2>${decide(j)}${quality(j.quality)}<a href="#job/${j.id}">See ${comic() ? "the script and storyboard" : "sources, script and storyboard"}</a></div></section>` + rest;
    if (j.status === "picture review") return queue + boardOf(j) + rest;
    return queue + `<section class="tale"><h2><a href="#job/${j.id}">${esc(j.title || j.topic)}</a></h2>${j.issues.length ? `<p class="bad">${esc(j.issues[0])}</p>` : ""}${craftOf(j)}<ol class="frames">${(j.lines || []).map((l, i) => `<li>${pic(j.art[j.pics ? j.pics[i] : i])}<p>${j.who?.[i] ? `<b>${esc(j.who[i])}</b> ` : ""}${esc(l)}</p></li>`).join("")}</ol><div class="row decide"><button class="go" data-do="script" data-job="${j.id}" data-decision="approved">Approve script</button><a class="btn" href="#job/${j.id}">Edit script</a><button data-do="script" data-job="${j.id}" data-decision="rewrite">Write it again</button><button data-do="script" data-job="${j.id}" data-decision="rejected">Skip this story</button></div></section>` + rest;
  },
  plan(id) {
    if (id && !["post", "board", "ideas"].includes(id)) return ideaPage(id);
    const ideas = S.plan.filter(p => p.stage === "idea"), view = id === "board" || id === "ideas" ? id : "calendar", tab = (k, t) => `<a href="#plan${k === "calendar" ? "" : "/" + k}" ${k === view ? 'aria-current="page"' : ""}>${t}</a>`;
    const row = p => `<div class="item pic"><img alt="" loading="lazy" src="${face(p)}"><div><h3><a href="${href(p)}">${esc(p.title)}</a></h3><span class="dim">${esc(p.category)}. ${p.at ? "Goes out " + when(p.at) : "No date yet"}${p.draft ? ". Has your own script" : ""}</span></div><button data-do="plan-start" data-id="${p.id}">Start making it</button></div>`;
    const quick = `<form class="quick" data-form="quick"><label class="hide" for="qi">Quick idea</label><input id="qi" name="title" maxlength="120" placeholder="Had an idea? Write it here and press Enter"><label class="hide" for="qc">Subject</label><select id="qc" name="category">${S.categories.map(x => `<option ${x === localStorage.category ? "selected" : ""}>${esc(x)}</option>`).join("")}</select><button type="button" data-do="quick">Save idea</button></form>`;
    const head = `<div class="head"><h1>${view === "calendar" ? month().toLocaleDateString([], { month: "long", year: "numeric" }) : view === "board" ? "Every video" : "Ideas"}</h1>${view === "calendar" ? `<div class="pair"><button data-do="month" data-by="-1" aria-label="Previous month">Earlier</button><button data-do="month" data-by="0">Today</button><button data-do="month" data-by="1" aria-label="Next month">Later</button></div>` : ""}<nav class="switch" aria-label="View">${tab("calendar", "Calendar")}${tab("board", "Board")}${tab("ideas", "Ideas")}</nav><a class="btn go" href="#plan/new">Plan a video</a></div>`;
    if (view === "board") return head + boardView();
    if (view === "calendar") return `${head}${grid()}<p class="dim">Choose a day to plan a video on it, or drag a video to another day. ${busiest()}</p>${quick}
      <h2>Posting days</h2><p class="dim">Videos without a date of their own go out on these days.</p><form class="row" data-form="rhythm"><fieldset class="days"><legend class="hide">Days</legend>${DAYS.map(d => `<label><input type="checkbox" name="day" value="${d}" ${S.rhythm.days.includes(d) ? "checked" : ""}>${d}</label>`).join("")}</fieldset><label for="rt">at</label><input id="rt" type="time" name="time" value="${esc(S.rhythm.time)}"><button type="button" data-do="rhythm">Save posting days</button></form>`;
    const topics = S.topics.filter(t => ["candidate", "researched"].includes(t.status));
    return `${head}${quick}${ideas.length ? `<div class="list">${ideas.map(row).join("")}</div><p class="dim">Autopilot makes ideas with a date first. The rest wait until you give them a date or start them.</p>` : `<p class="dim">No ideas saved yet.</p>`}
      ${S.radar.found.length || S.radar.soon.length ? `<h2>What people are looking up</h2>${S.radar.soon.length ? `<p>Coming up: ${S.radar.soon.map(x => `${esc(x.name)} ${x.days ? `in ${x.days} ${x.days === 1 ? "day" : "days"}` : "today"}`).join(", ")}.</p>` : ""}${S.radar.found.length ? `<p class="dim">From Wikipedia's page counts for ${nice(S.radar.day)}, against a week before. Hints only: nothing is made of them until you say so.</p><div class="list">${S.radar.found.map(r => `<div class="row"><b>${esc(r.name)}</b><span class="dim">${esc(r.what)}, read ${r.times} times as much</span><a href="${link(r.link)}" target="_blank" rel="noopener noreferrer">Read</a>${comic() ? `<button data-do="trend" data-text="Everybody is talking about ${esc(r.name)} (${esc(r.what)})">Make it a story</button>` : `<button data-do="radar-plan" data-title="${esc(r.name)}">Add to my ideas</button>`}</div>`).join("")}</div>` : ""}` : ""}
      ${comic() ? `<h2>Seen a trend?</h2><p class="dim">Write what is going around on TikTok, in your own words. The studio turns it into its own stories and makes those first.</p>
      <form class="quick" data-form="trend"><label class="hide" for="ti">Trend</label><input id="ti" name="text" maxlength="160" placeholder="People are filming their dad's reaction to the price of coffee"><button type="button" data-do="trend">Make it a story</button></form>
      ${S.trends.length ? `<ul class="plain">${S.trends.map(t => `<li>${esc(t.text)} <span class="dim">${t.used ? "Used" : "Next"}</span></li>`).join("")}</ul>` : ""}` : ""}
      <div class="bar"><h2>Found by the studio</h2><div class="row"><label class="hide" for="cat">Subject</label><select id="cat">${S.categories.map(c => `<option>${esc(c)}</option>`).join("")}</select><button data-do="discover">Find topics</button></div></div>
      ${topics.length ? `<div class="scroll"><table><tr><th>Topic</th><th class="n">Score</th><th class="n">${comic() ? "Surprise" : "Curiosity"}</th><th class="n">${comic() ? "Works as a picture" : "Can we show it"}</th><th></th></tr>${topics.slice(0, 60).map(t => `<tr><td><b>${esc(t.title)}</b><br><span class="dim">${esc(t.category)}</span></td><td class="n">${t.total}</td><td class="n">${t.scores.curiosity ?? t.scores.surprise ?? "-"}</td><td class="n">${t.scores.visual ?? "-"}</td><td><div class="row tight"><button data-do="plan-topic" data-topic="${t.id}">Plan it</button><button data-do="make" data-topic="${t.id}">Make now</button></div></td></tr>`).join("")}</table></div>` : `<p class="dim">Pick a subject and choose Find topics. Autopilot also does this by itself.</p>`}
      <p><a href="#animation">${comic() ? "Meet the cast and see the places" : `See the ${W.length} scenes a video can be set in`}</a></p>`;
  },
  money() {
    const m = S.money, b = m.books, o = m.original, today = dayKey(new Date()), hi = Math.max(1, ...b.months.flatMap(x => x.slice(1))), left = m.checks.filter(c => !c.on).length;
    const names = { talking: "Talking", agreed: "Agreed", delivered: "Delivered", paid: "Paid" };
    const dealForm = (d = {}) => `<form class="deal" data-form="deal${d.id || ""}" data-id="${d.id || ""}"><label>Who<input name="brand" maxlength="80" value="${esc(d.brand)}" placeholder="Brand or company"></label><label>Amount<input name="amount" inputmode="decimal" value="${d.cents ? d.cents / 100 : ""}" placeholder="0.00"></label><label>Due<input type="date" name="due" value="${esc(d.due)}"></label><label>Step<select name="status">${Object.entries(names).map(([k, v]) => `<option value="${k}" ${k === d.status ? "selected" : ""}>${v}</option>`).join("")}</select></label><label>Video<select name="job"><option value="">None yet</option>${S.jobs.filter(x => x.title && (x.id === d.job_id || !["rejected", "cancelled"].includes(x.status))).map(x => `<option value="${x.id}" ${x.id === d.job_id ? "selected" : ""}>${esc(x.title)}</option>`).join("")}</select></label><label class="grow">Note<input name="note" maxlength="200" value="${esc(d.note)}"></label><button type="button" data-main data-do="deal">${d.id ? "Save" : "Add deal"}</button>${d.id ? `<button type="button" class="quiet" data-do="deal-remove" data-id="${d.id}">Remove</button>` : ""}</form>`;
    return `<h1>Money</h1>${comic() || m.road.known ? "" : `<p class="note">Connect YouTube to see how far along you are. <a href="#analytics">Connect YouTube</a></p>`}
      <div class="cols">${m.road.tiers.map(tier).join("")}</div><p><b>When?</b> ${esc(m.forecast.text)}</p>
      <details><summary>What the rules say</summary><p>${comic() ? "A qualified view is a real person on the For You page who watches for more than five seconds. Bleeped words are common on TikTok, but it decides per video." : "YouTube reviews every channel that applies, usually within about a month. It counts only public views that it accepts, so its own Earn page can show less than this. Channels already in the program must accept the new terms in YouTube Studio by January 31, 2027."}</p><ul>${m.rules.map(r => `<li>${esc(r.text)} <a href="${link(r.link)}" target="_blank" rel="noopener noreferrer">Read on ${nice(r.read)}</a>${r.old ? ` <b class="bad">Older than six weeks. Check the page before you count on it.</b>` : ""}</li>`).join("")}</ul></details>
      <div class="cols"><section class="panel"><h2>Would it pass the review?</h2><p class="dim">${comic() ? "TikTok pays only for original videos. These are signs the studio can count, not TikTok's verdict." : "YouTube does not pay channels that look mass-produced, and it judges the whole channel. These are signs the studio can count, not YouTube's verdict."}</p>${o.signs.length ? `<ul class="signs">${o.signs.map(s => `<li class="${s.ok ? "yes" : "no"}">${esc(s.text)}</li>`).join("")}</ul>` : `<p>This starts once three scripts are written. ${o.videos} so far.</p>`}${comic() ? "" : `<p><a href="https://support.google.com/youtube/answer/1311392" target="_blank" rel="noopener noreferrer">Read YouTube's rule</a></p>`}</section>
      <section class="panel"><div class="bar"><h2>Before you apply</h2><span class="dim">${left ? `${left} left` : "All done"}</span></div>${m.checks.map(c => `<label class="pick"><input type="checkbox" data-check="${c.id}" ${c.on ? "checked" : ""}>${esc(c.text)}</label>`).join("")}</section></div>
      <div class="bar"><h2>Income and costs</h2><div class="row"><button data-do="pitch">Copy my numbers for a sponsor</button>${b.entries.length ? `<a class="btn" download="${S.slug}-money.csv" href="${P}/api/money.csv">Download for a spreadsheet</a>` : ""}</div></div>
      <div class="figs"><div><b>${cash(b.month)}</b><span>this month</span></div><div><b>${cash(b.in)}</b><span>earned in all</span></div><div><b>${cash(b.out)}</b><span>spent in all</span></div><div><b>${cash(b.total)}</b><span>left over</span></div>${b.per1000 == null ? "" : `<div><b>${cash(b.per1000)}</b><span>earned per 1,000 views</span></div>`}</div>
      <form class="deal" data-form="money"><label>Type<select name="kind">${Object.entries(b.names).map(([k, v]) => `<option value="${k}">${esc(v)}</option>`).join("")}</select></label><label>Amount<input name="amount" inputmode="decimal" placeholder="0.00"></label><label>Date<input type="date" name="day" value="${today}"></label><label>Video<select name="job"><option value="">The whole channel</option>${S.jobs.filter(x => x.title && ["approved", "awaiting approval"].includes(x.status)).map(x => `<option value="${x.id}">${esc(x.title)}</option>`).join("")}</select></label><label class="grow">Note<input name="note" maxlength="200"></label><button type="button" data-main data-do="money-add">Add</button></form>
      ${b.entries.length ? `<div class="months" role="img" aria-label="Income and costs by month">${b.months.map(([k, i, c]) => `<div title="${k}: ${cash(i)} in, ${cash(c)} out"><p><i style="height:${100 * i / hi}%"></i><u style="height:${100 * c / hi}%"></u></p><span>${new Date(k + "-15").toLocaleDateString([], { month: "short" })}</span></div>`).join("")}</div><p class="key"><i></i>Income <u></u>Costs</p>
      <div class="scroll"><table><tr><th>Date</th><th>Type</th><th>Note</th><th class="n">Amount</th><th></th></tr>${b.entries.map(e => `<tr><td>${nice(e.day)}</td><td>${esc(b.names[e.kind])}</td><td>${esc(e.note)}</td><td class="n">${e.kind === "cost" ? "-" : ""}${cash(e.cents)}</td><td>${e.deal ? `<span class="dim">From a deal</span>` : `<button class="quiet" data-do="money-remove" data-id="${e.id}">Remove</button>`}</td></tr>`).join("")}</table></div>` : `<p class="dim">Nothing written down yet. ${site()}'s payments are not read automatically, so add them when they arrive.</p>`}
      <h2>Sponsor deals</h2><p class="dim">A paid deal goes into your income by itself. Choose its video, and the words “Paid partnership with” go into that ${comic() ? "caption" : "description"} from the step Agreed on. You still have to switch on ${site()}'s paid promotion label yourself; the studio never posts a sponsored video for you.</p>${b.deals.map(d => `<details class="dealrow" data-key="d${d.id}"><summary><b>${esc(d.brand)}</b><span>${names[d.status]}</span><span>${d.cents ? cash(d.cents) : "No amount yet"}</span><span class="${d.due && d.due < today && !["delivered", "paid"].includes(d.status) ? "bad" : "dim"}">${d.due ? "Due " + nice(d.due) : ""}</span></summary>${dealForm(d)}</details>`).join("")}${dealForm()}
      <h2>Links that pay</h2><p class="dim">${comic() ? "Captions on TikTok have no links, so these go in your profile once TikTok shows you a place for a link there." : "Added to every description from now on, with the words that say you earn from them."} Only for things you would tell a friend to buy.</p>
      ${b.offers.length ? `<div class="list">${b.offers.map(o => `<div class="row"><b>${esc(o.name)}</b><a href="${link(o.link)}" target="_blank" rel="noopener noreferrer">${esc(o.link.slice(8, 48))}</a><button data-do="offer" data-id="${o.id}" data-on="${o.active ? "" : "1"}">${o.active ? "Pause" : "Use again"}</button><button class="quiet" data-do="offer" data-remove="${o.id}">Remove</button></div>`).join("")}</div>` : ""}
      <form class="deal" data-form="offer"><label>What it is<input name="name" maxlength="80"></label><label class="grow">Your link<input name="link" type="url" placeholder="https://"></label><button type="button" data-main data-do="offer">Add link</button></form>`;
  },
  channels(id) {
    if (id === "new") return `<h1>New channel</h1><p>It works the way ${esc(named(S.channel))} does, with its own videos, calendar, money and account. The computer makes one video at a time and the channels take turns.</p>${channelForm({ colors: S.colors, color: S.colors.find(c => !S.channels.some(x => x.color === c)) || S.colors[1], voice: S.voice, host: false, format: "" }, true)}`;
    const on = S.channels.filter(c => !c.archived), away = S.channels.filter(c => c.archived), sum = k => on.reduce((a, c) => a + (c[k] || 0), 0);
    const waits = c => c.stock.review + c.stock.scripts;
    return `<div class="head"><h1>Channels</h1><a class="btn go" href="#channels/new">New channel</a></div>${on.length > 1 ? `<div class="figs"><div><b>${sum("subs").toLocaleString()}</b><span>subscribers</span></div><div><b>${sum("views28").toLocaleString()}</b><span>views in 28 days</span></div><div><b>${cash(sum("month"))}</b><span>this month</span></div><div><b>${cash(sum("total"))}</b><span>left over in all</span></div></div>` : ""}
      <div class="chans">${on.map(c => `<button class="chan" data-do="channel-open" data-slug="${c.slug}" style="--c:${c.color}"><b>${esc(named(c.name))}</b><span>${c.paused ? "Paused" : c.now ? `Making “${esc(c.now.title)}”` : c.stock.making ? `${c.stock.making} waiting for a turn` : c.autopilot ? "Autopilot on" : "Resting"}</span><span class="${waits(c) ? "ask" : ""}">${waits(c) ? `${waits(c)} to approve` : "Nothing to approve"}</span><span>${c.next ? "Next out " + when(c.next.at) : "Nothing ready to go out"}</span><span>${c.synced ? `${(c.subs ?? 0).toLocaleString()} subscribers, ${(c.views28 || 0).toLocaleString()} views in 28 days` : c.format === "comedy" ? (c.tiktok ? `${c.tiktok.followers.toLocaleString()} followers, ${c.tiktok.views30.toLocaleString()} views in 30 days` : "Comedy for TikTok") : "YouTube not connected"}</span><span>${cash(c.month)} this month</span></button>`).join("")}</div>
      ${away.length ? `<h2>Put away</h2><div class="list">${away.map(c => `<div class="item"><h3>${esc(named(c.name))}</h3><button data-do="channel-back" data-slug="${c.slug}">Bring back</button></div>`).join("")}</div>` : ""}`;
  },
  analytics() {
    if (comic()) {
      const t = S.tiktok, D = (t?.days || []);
      return `<h1>Analytics</h1>${t ? `<div class="figs"><div><b>${t.followers.toLocaleString()}</b><span>followers</span></div><div><b>${t.views30.toLocaleString()}</b><span>views in 30 days</span></div><div><b>${S.calendar.posted.length}</b><span>videos posted</span></div></div>` : ""}
        <form class="row" data-form="tiktok"><label for="tf">Followers</label><input id="tf" name="followers" inputmode="numeric" style="width:8rem" value="${t?.followers ?? ""}"><label for="tv">Video views, last 30 days</label><input id="tv" name="views30" inputmode="numeric" style="width:9rem" value="${t?.views30 ?? ""}"><button type="button" data-main class="go" data-do="tiktok">Save numbers</button>${t ? `<span class="dim">Last typed in ${when(t.at)}</span>` : ""}</form>
        <p class="dim">In the TikTok app: your profile, TikTok Studio, Analytics, and choose 28 or 30 days. Once a week is enough. TikTok does not hand these numbers to programs without a review, so they are typed in.</p>
        <div class="cols"><section class="panel"><h2>Until TikTok pays you</h2>${nearest()}</section><section class="panel"><h2>Your goal</h2>${goal()}</section></div>${results()}${advised()}${tests()}${D.length > 1 ? `<h2>Followers over time</h2>${trend(D.map(d => [d[0], d[1]]), "followers")}<h2>Views in 30 days</h2>${trend(D.map(d => [d[0], d[2]]), "views")}` : ""}`;
    }
    const y = S.youtube, num = n => n == null ? "-" : Number(n).toLocaleString();
    const head = "<h1>Analytics</h1>", err = y.error ? `<p class="bad">${esc(y.error)}</p>` : "";
    if (y.synced) {
      const D = y.days, week = byWeekday(), grown = S.history.subs;
      const chart = D.length ? columns(D, nice, false, posters(D, y.videos)) : `<p class="dim">YouTube has no daily numbers yet. They usually lag by a day or two.</p>`;
      const weekly = week ? `<h2>Average views by weekday</h2>${columns(week, d => d, true)}<p class="dim">From the last four weeks. A day you posted on gets a lift, so treat this as a hint.</p>` : "";
      return `${head}${y.connected ? err : connectForm(y, err)}<div class="figs"><div><b>${num(y.subs)}</b><span>subscribers</span></div><div><b>${num(y.views28)}</b><span>views in 28 days</span></div><div><b>${num(y.views)}</b><span>views in all</span></div></div>
        <div class="row">${y.connected ? `<button data-do="sync">Refresh now</button><button data-do="disconnect">Disconnect</button>` : ""}<span class="dim">From YouTube, ${when(y.synced)}</span></div>${skyline(y.videos)}<div class="cols"><section class="panel"><h2>Your goal</h2>${goal()}</section><section class="panel"><h2>What is working</h2>${whatWorks()}</section></div>${results()}${advised()}${tests()}<h2>Views a day</h2>${chart}<div class="cols"><div><h2>Subscribers over time</h2>${grown.length > 1 ? trend(grown, "subscribers") : `<p class="dim">The line starts once there are two days of numbers. One is saved each day the studio is open.</p>`}</div><div>${weekly}</div></div><h2>Every video in numbers</h2>${y.videos.length ? `<div class="scroll"><table><tr><th>Video</th><th>Growth</th><th class="n">Views</th><th class="n">Watched</th><th class="n">Likes</th><th class="n">New subscribers</th></tr>${y.videos.map(v => `<tr><td><a href="https://www.youtube.com/shorts/${esc(v.id)}" target="_blank" rel="noopener noreferrer">${esc(v.title)}</a></td><td>${spark(S.history.videos[v.id]) || `<span class="dim">Needs two days</span>`}</td><td class="n">${num(v.views)}</td><td class="n">${v.watched_pct == null ? "-" : Math.round(v.watched_pct) + "%"}</td><td class="n">${num(v.likes)}</td><td class="n">${num(v.subs)}</td></tr>`).join("")}</table></div><p class="dim">Watched is the average share of the video people see. Over 100% means people replay it.</p>` : `<p class="dim">No videos on the channel yet.</p>`}`;
    }
    if (y.connected) return `${head}${err}<div class="empty"><h3>Connected, no numbers yet</h3><p>They arrive after the first refresh.</p><button data-do="sync">Refresh now</button></div>`;
    return head + connectForm(y, err);
  },
  health() {
    const h = S.health, ok = (b, y, n) => `<span class="${b ? "good" : "bad"}">${b ? y : n}</span>`;
    return `<h1>Settings</h1>${tell()}<h2>How it works</h2><div class="sets">${toggle("autopilot", S.autopilot, "Autopilot", comic() ? "Thinks up stories, writes them and renders the ones you approve, without being asked." : "Finds stories, writes scripts and renders the ones you approve, without being asked.")}
      ${toggle("script-check", S.approve_scripts, "Ask me about every script", `Off: scripts that pass the ${comic() ? "story" : "fact"} check go straight to rendering, including the ones waiting now. Scripts you wrote or changed always wait for you, and so does every finished video.`)}
      ${toggle("picture-check", S.approve_pictures, "Show me the pictures first", "On: before anything is rendered you see one picture of every scene, with what is happening in it, and can change the camera and the light. Off: it goes straight to rendering.")}
      ${S.actors ? toggle("actors", S.actors.on, "Voice actors", { ready: "Everybody talks like a real person telling a friend. The voices are made up and belong to nobody.", next: "Everybody talks like a real person telling a friend. They are fetched with your next video, about 5 GB, once and free." }[S.actors.state] || `This computer cannot record them: ${esc(S.actors.state)}. A video waits until its recordings are brought in. Turn this off to use the plain voices instead.`) : ""}
      ${S.actors?.on ? `<div class="set"><div><b>Who records them</b><p class="dim">${S.actors.engine === "light" ? `The light voices: recorded on this computer. They talk the way you chose, but do not sound quite as close.${S.actors.light === "next" ? " They are fetched with your next video, about 700 MB, once and free." : ""}` : "The voices you chose: relaxed talking, with the sound of your first videos. Macs with an Intel processor cannot record these, so they are made elsewhere and brought in."} Recordings that already exist are always used first.</p><div class="row"><button data-do="voice-engine" data-engine="mix" aria-pressed="${S.actors.engine !== "light"}">The voices I chose</button><button data-do="voice-engine" data-engine="light" aria-pressed="${S.actors.engine === "light"}">Light voices</button></div></div></div>` : ""}
      ${comic() ? toggle("swearing", S.swearing, "Swearing out loud", "On: you hear it. Off: a beep covers it. The captions always have stars. TikTok says vulgar videos may not earn, so turn this off if views or pay drop.") : ""}
      ${comic() ? `<div class="set"><div><b>Length of the videos</b><p class="dim">${esc(S.lengths[S.length].why)}</p><div class="row">${Object.entries(S.lengths).map(([k, v]) => `<button data-do="length" data-length="${k}" aria-pressed="${k === S.length}">${cap(v.name)}</button>`).join("")}</div></div></div>` : ""}
      ${toggle("crisp", S.crisp, "Sharper opening and close-ups", "The first seconds of each video are smoother and full size, and close-ups are sharper. Off renders a little faster.")}
      ${S.host && !comic() ? "" : "<!--"}${toggle("edge", S.edge, "Light along Milo's edge", "A thin line of light that shows his ears, arms and legs. Off keeps him completely flat black.")}${S.host && !comic() ? "" : "-->"}
      ${S.managed ? toggle("auto-update", S.auto_update, "Update by itself", `Between two videos, and only to a version that starts properly. ${S.update ? "A new version is ready." : ""}`) : ""}</div>
      ${S.managed ? `<div class="row"><button data-do="update">${S.update ? "Update now" : "Look for an update"}</button></div>` : ""}
      <h2>This channel</h2>${channelForm(S)}${S.slug === "main" ? "" : `<button class="quiet" data-do="channel-away">Put this channel away</button>`}
      ${comic() ? `<h2>Posting</h2><p>You post by hand: Videos gives you the file, the caption and TikTok's upload page. TikTok keeps everything a small program sends private until it has reviewed that program, so the studio does not send videos itself.</p>` : `<h2>Posting</h2>${posting()}<p><a href="#analytics">YouTube connection</a></p>`}
      ${undoing()}${wellness()}
      <h2>This computer</h2><table><tr><td>Writing program</td><td>${ok(h.model, "Ready", "Not ready")}</td></tr><tr><td>Narration voice</td><td>${ok(h.voice, "Ready", "Missing")}</td></tr><tr><td>Renderer</td><td>${ok(h.blender, "Ready", "Missing")}</td></tr><tr><td>Free disk</td><td>${gb(h.disk_free)} of ${gb(h.disk)}</td></tr><tr><td>Memory in use</td><td>${gb(h.ram_used)} of ${gb(h.ram)}</td></tr><tr><td>Processor</td><td>${h.cpu.toFixed(0)}% busy, ${h.cores} cores</td></tr></table>
      <h2>Internet use</h2>${S.network.length ? `<div class="scroll"><table><tr><th>Site</th><th>Why</th><th class="n">Requests</th><th class="n">Refused</th><th class="n">Received</th><th>Last</th></tr>${S.network.map(n => `<tr><td>${esc(n.host)}</td><td>${esc(n.purpose)}</td><td class="n">${n.n}</td><td class="n">${n.failed}</td><td class="n">${(n.bytes / 1e6).toFixed(1)} MB</td><td>${when(n.last)}</td></tr>`).join("")}</table></div>` : `<p class="dim">None yet.</p>`}<p class="dim">These are the only sites the studio can contact while it works. It uploads nothing unless you turn posting on, and then only videos that you approved.</p>`;
  },
};
const quality = q => q ? `<details ${q.passed ? "" : "open"}><summary>${q.passed ? "Passed the technical check" : "Did not pass the technical check"}, ${q.score}/100</summary><p class="dim">Counts what a program can measure: picture, sound, timing, words. It says nothing about whether the video is funny or good. That is for you to judge.</p><div class="scroll"><table>${q.checks.map(c => `<tr><td class="${c.ok ? "good" : c.critical ? "bad" : ""}">${c.ok ? "Pass" : c.critical ? "Fail" : "Note"}</td><td>${esc(c.name)}</td><td class="dim">${esc(c.detail)}</td></tr>`).join("")}</table></div></details><details><summary>What only you can judge</summary><ul>${q.human.map(h => `<li>${esc(h)}</li>`).join("")}</ul></details>` : "";
const decide = j => `${S.youtube.posting && j.status === "awaiting approval" ? `<p>Posting is on: when you approve this, it is sent to YouTube and goes public at its time.</p>` : ""}<div class="row"><button class="go" data-do="review" data-job="${j.id}" data-decision="approved">Approve</button><button data-do="review" data-job="${j.id}" data-decision="rejected">Reject</button></div>
  <details><summary>Something to fix?</summary><div class="row"><label for="rv-${j.id}">Make it again from the</label><select id="rv-${j.id}"><option value="script">script</option><option value="storyboard">scenes</option><option value="narration">voice</option><option value="animation">rendering</option><option value="edit">editing</option></select><button data-do="revise" data-job="${j.id}">Make it again</button></div></details>`;

const out = j => { const ahead = j.posted.at * 1000 > Date.now(); return `<p><b class="good">${ahead ? "Sent to YouTube" : "Posted"}</b> ${ahead ? "It goes public" : "Out since"} ${when(j.posted.at)}. <a href="${clip(j.posted.video)}" target="_blank" rel="noopener noreferrer">Open it</a>${j.also.map(a => `, <a href="${link(a.link)}" target="_blank" rel="noopener noreferrer">${a.platform === "tiktok" ? "TikTok" : "YouTube"}</a>`).join("")}</p>
  <details><summary>Posted it somewhere else too?</summary><div class="row"><label for="pl-${j.id}">Link</label><input id="pl-${j.id}" placeholder="Paste the TikTok or YouTube link"><button data-do="posted" data-job="${j.id}">Save link</button></div></details>
  <details><summary>Want it back?</summary><p>The studio cannot delete a video for you. Delete it ${ahead ? `in <a href="https://studio.youtube.com" target="_blank" rel="noopener noreferrer">YouTube Studio</a>` : `on ${site()}`} first. Then tell the studio, and it waits for a new decision from you.</p><button data-do="taken-back" data-job="${j.id}">I deleted it</button></details>`; };

const clock = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const KINDS = { close: "Close on the face", two: "Two people", wide: "The whole room", full: "Head to toe", low: "From below" };
function boardOf(j) {  // every picture of the video, what is on the screen, and what can still be changed
  const off = j.board.filter(b => b.trouble.length), own = i => j.art[i]?.still ? `<img loading="lazy" alt="${esc(j.board[i].what)}" src="${still(j.id, j.art[i])}">` : "";
  return `<section class="storyboard"><h2><a href="#job/${j.id}">${esc(j.title || j.topic)}</a></h2><p>${j.board.length} pictures. ${off.length ? `<span class="bad">${off.length} still ${off.length === 1 ? "has" : "have"} something wrong, marked below.</span>` : "The picture check found nothing covered, cut off or too dark. Whether it is funny is for you to judge."}</p>
    <ol class="shots">${j.board.map((b, i) => `<li data-shot="${b.id}">${own(i)}<div class="at">${clock(b.at)}</div><p class="what">${esc(b.what)}</p>${b.trouble.map(t => `<p class="bad">${esc(t)}</p>`).join("")}${b.was.length && !b.trouble.length ? `<p class="dim">Put right by the studio: ${esc(b.was[0].toLowerCase())}</p>` : ""}<p class="dim">${b.who ? `${esc(b.who)}: ` : ""}${esc(b.says)}</p>
      <details><summary>Change this picture</summary><label>Camera<select data-pick="kind">${Object.entries(KINDS).filter(([k]) => k !== "two" || b.two).map(([k, t]) => `<option value="${k}" ${k === b.kind ? "selected" : ""}>${t}</option>`).join("")}${KINDS[b.kind] ? "" : `<option value="" selected>As it is</option>`}</select></label><label>Light<select data-pick="light">${Object.entries(j.lights).map(([k, t]) => `<option value="${k}" ${k === b.light ? "selected" : ""}>${t}</option>`).join("")}</select></label></details></li>`).join("")}</ol>
    <div class="row decide"><button class="go" data-do="pictures" data-job="${j.id}" data-decision="approved">Looks good, render it</button><button data-do="pictures" data-job="${j.id}" data-decision="redraw">Draw my changes</button><button data-do="pictures" data-job="${j.id}" data-decision="rejected">Drop this video</button></div></section>`;
}
const covers = j => j.previews.length && !j.posted && j.status !== "rejected" ? `<details><summary>Choose another cover</summary><div class="covers">${j.art.filter(a => a.still).map(a => `<button data-do="cover" data-job="${j.id}" data-shot="${a.id}"><img loading="lazy" alt="Use picture ${a.id.slice(1)} as the cover" src="${still(j.id, a)}"></button>`).join("")}</div></details>` : "";

const craftOf = j => !j.craft?.length ? "" : `<details class="craft"><summary>Notes on the script: ${(n => n ? `${n} ${n === 1 ? "thing" : "things"} to look at` : "nothing stands out")(j.craft.filter(c => !c.ok).length)}</summary><ul>${j.craft.filter(c => c.key !== "send").map(c => `<li class="${c.ok ? "" : "look"}">${esc(c.text)}</li>`).join("")}</ul>
  <form class="row" data-form="send"><label for="sd">People will send this to</label><input id="sd" name="text" maxlength="160" placeholder="the friend who always says he is not hungry, because it is him" value="${esc(j.send || "")}"><button type="button" data-main data-do="send" data-job="${j.id}">Save</button></form>
  <p class="dim">Counted in the text. Nobody can measure funny before people have watched it, so there is no score.</p></details>`;

function results() {  // what people did with each video, compared at the same age
  const r = S.results, pc = (v, u = "") => v == null ? `<span class="dim">-</span>` : v.toLocaleString() + u, two = Object.keys(r.lately).length > 1;
  if (!r.videos.length) return `<h2>Each video</h2><p class="dim">A video appears here once it is marked as posted.</p>`;
  const cell = (v, k, u) => { const a = v.at72, l = v.last; return a ? pc(a[k], u) : l && l[k] != null ? `<span class="dim" title="Not at 72 hours, so not compared">${pc(l[k], u)}</span>` : pc(null); };
  return `<h2>Each video</h2>${Object.entries(r.lately).map(([w, a]) => a.some(x => x.now != null) ? `${two ? `<h3>${w === "tiktok" ? "TikTok" : "YouTube"}</h3>` : ""}<div class="figs">${a.filter(x => x.now != null).map(x => `<div><b>${pc(x.now, x.unit)}</b><span>${x.name.toLowerCase()}${x.aim ? `, aim ${x.aim.toLocaleString()}${x.unit}` : ""}${x.before != null ? `, before ${pc(x.before, x.unit)}` : ""}</span></div>`).join("")}</div>` : "").join("")}
    <p class="dim">All at 72 hours, because an older video has simply had more time. Middle value of the last eight.${r.videos.some(v => v.platform === "tiktok") ? " In TikTok: open the video, More data." : ""}</p>
    <div class="list numbers">${r.videos.map((v, i) => `<details class="res${v.due ? " due" : ""}"${v.due && i < 3 ? " open" : ""}><summary><b>${esc(v.title)}</b><span class="dim">${v.platform === "tiktok" ? "TikTok" : "YouTube"}, ${when(v.posted)}${v.made_in ? `, made in ${dur(v.made_in)}` : ""}${S.money.earned[v.job]?.in ? `, earned ${cash(S.money.earned[v.job].in)}` : ""}</span><span class="n">${cell(v, "views")}<small> views</small></span><span class="n">${cell(v, "share", "%")}<small> watched</small></span><span class="n">${cell(v, "per1000")}<small> shares / 1,000</small></span></summary>
      ${v.platform === "tiktok" ? `<form class="row" data-form="res-${v.job}">${v.due ? `<p class="good">It is 72 hours old. These are the numbers that count.</p>` : ""}${[["views", "Views"], ["likes", "Likes"], ["comments", "Comments"], ["shares", "Shares"], ["saves", "Saves"], ["follows", "New followers"], ["watched", "Average seconds watched"]].map(([k, n]) => `<label>${n}<input name="${k}" inputmode="decimal" value="${v.last?.[k] ?? ""}"></label>`).join("")}<button type="button" data-main class="go" data-do="result" data-job="${v.job}" data-platform="tiktok">Save numbers</button></form>` : `<p class="dim">YouTube fills these in by itself${v.last ? `, last at ${Math.round(v.last.hours)} hours` : ""}.</p>`}</details>`).join("")}</div>`;
}

let hearing = null;  // the voice being played
const undoing = () => { const c = S.advice.changes; return c.length ? `<h2>What was changed</h2><div class="list">${c.map(x => `<div class="row"><b>${esc(x.name)}</b><span>${esc(x.old)} to ${esc(x.new)}</span><span class="dim">${when(x.at)}${x.why ? `. ${esc(x.why)}` : ""}</span>${x.can ? `<button data-do="undo" data-at="${x.at}">Undo</button>` : x.undone ? `<span class="dim">Undone</span>` : ""}</div>`).join("")}</div>` : ""; };

function wellness() {  // every part tried for real, and what went wrong lately
  const c = S.checkup, off = c.parts.filter(p => !p.ok).length;
  return `<div class="bar"><h2>Is everything working?</h2><button data-do="checkup" ${c.busy ? "disabled" : ""}>${c.busy ? "Checking" : "Check now"}</button></div>
    ${c.at ? `<p>${off ? `${off} ${off === 1 ? "part needs" : "parts need"} a look.` : "Every part works."} <span class="dim">Tried ${when(c.at)}, and again every week.</span></p><table>${c.parts.map(p => `<tr><td>${esc(p.name)}</td><td class="${p.ok ? "good" : "bad"}">${p.ok ? "Works" : "Look here"}</td><td>${esc(p.text)}</td></tr>`).join("")}</table>` : `<p class="dim">Not checked yet.</p>`}
    <h3>What went wrong in the last 30 days</h3>${c.problems.length ? `<div class="list">${c.problems.map(p => `<details class="res" data-key="pr${esc(p.kind)}"><summary><b>${esc(p.kind)}</b><span class="dim">${p.times === 1 ? "once" : p.times + " times"}, last ${when(p.last)}</span><span class="${p.open ? "bad" : "good"}">${p.open ? `${p.open} ${p.open === 1 ? "video is" : "videos are"} not finished` : p.quiet ? "Not again for a week" : "The studio got past it"}</span></summary><p class="dim">${esc(p.said)}</p></details>`).join("")}</div>` : `<p class="dim">Nothing.</p>`}`;
}

function advised() {  // what the numbers say, never done without a yes
  const a = S.advice;
  return `<section class="panel"><h2>What the numbers suggest</h2>${a.now.length ? a.now.map(x => `<h3>${esc(x.text)}</h3><p>${esc(x.why)}</p><div class="row"><button class="go" data-do="advice" data-key="${x.key}" data-on="1">Do this</button><button data-do="advice" data-key="${x.key}">Not now</button></div>`).join("") + `<p class="dim">You can undo it later under Settings.</p>`
    : `<p>${S.trials.now ? "A test is running. One change at a time, so nothing else is suggested until it ends." : a.measured < a.need ? `Nothing yet. ${a.measured} of at least ${a.need} videos have their 72-hour numbers with the seconds watched.` : "Nothing stands out clearly enough to change."}</p>`}</section>`;
}

function tests() {
  const t = S.trials, n = t.now;
  if (!n && !t.offered.length && !t.past.length) return "";
  return `<section class="panel"><h2>Tests</h2>${n ? `<h3>${esc(n.ask)}</h3><div class="figs" style="margin-top:1rem">${["a", "b"].map(k => `<div><b class="${n.win === k ? "good" : ""}">${n.arms[k].value == null ? "-" : n.arms[k].value.toLocaleString() + n.unit}</b><span>${esc(n.arms[k].name)}, ${n.arms[k].videos} ${n.arms[k].videos === 1 ? "video" : "videos"}</span></div>`).join("")}</div><p>${esc(n.text)}</p><p class="dim">Average ${n.reads}.</p>
    <div class="row">${n.win && n.can_use ? `<button class="go" data-do="trial" data-use="${n.win}">Use “${esc(n.arms[n.win].name)}” from now on</button>` : ""}<button data-do="trial">End the test</button></div>`
    : `<p class="dim">One change at a time: half of the next videos get it, half do not, and after 72 hours the numbers decide.</p><div class="list">${t.offered.map(o => `<div class="row"><b>${esc(o.ask)}</b><button data-do="trial" data-on="1" data-key="${o.key}">Start</button></div>`).join("")}</div>`}
    ${t.past.length ? `<h3>Done</h3><ul>${t.past.map(p => `<li>${esc(p.ask)} ${esc(p.text)}${p.used ? ` Since then: ${esc(p.used)}.` : ""}</li>`).join("")}</ul>` : ""}</section>`;
}

function jobPage(j) {
  if (!j) return "<p>Loading</p>";
  const st = j.storyboard || [];
  return `<div class="big">${j.video ? `<video controls playsinline preload="metadata" poster="${media(j.id, "cover.jpg")}" src="${media(j.id, "final.mp4")}"></video>` : `<img class="poster" alt="" src="${face(j)}">`}
    <div><h1>${esc(j.title || j.topic)}</h1><p class="dim">${esc(j.category)}, ${esc(j.status)}, started ${when(j.created)}</p>${stageLine(j)}${scheduler(j)}
    ${j.video ? `<div class="row"><a class="btn" download="${j.id}.mp4" href="${media(j.id, "final.mp4")}">Download video</a><a class="btn" download="${j.id}.jpg" href="${media(j.id, "cover.jpg")}">Download cover</a></div>` : ""}${j.posted ? out(j) : ["awaiting approval", "approved", "rejected"].includes(j.status) ? decide(j) : ""}${j.video ? covers(j) : ""}${quality(j.quality)}</div></div>
    ${j.status === "picture review" ? boardOf(j) : ""}
    ${j.status === "script review" ? craftOf(j) : ""}${j.status === "script review" && j.script?.beats && j.facts ? scriptEditor(j) : ""}
    ${j.notes ? `<h2>Your notes</h2><pre>${esc(j.notes)}</pre>` : ""}
    ${st.length && !["script review", "picture review"].includes(j.status) ? `<h2>Storyboard</h2><div class="shots">${comic() ? st.map((s, i) => `<div><img loading="lazy" alt="" src="${still(j.id, j.art[i])}">${j.board?.[i] ? `<p class="what">${esc(j.board[i].what)}</p>` : ""}<p>${s.aside ? "" : `<b>${esc(label("who_" + s.who))}</b> `}${esc(s.narration)}</p></div>`).join("") : st.map(s => `<div>${j.previews.includes(s.id + ".png") ? `<img loading="lazy" alt="${esc(s.visual)}" src="${media(j.id, "previews/" + s.id + ".png")}">` : world(s.template) ? `<img loading="lazy" alt="${esc(s.visual)}" src="/worlds/${s.template}.jpg">` : ""}<p>${esc(s.narration)}</p><dl><dt>Scene</dt><dd>${esc(s.visual)}</dd>${S.host ? "<dt>Milo</dt><dd>" : "<!--"}${s.host?.on ? (s.host.talk ? "speaks to camera" : "acts it out") + ", " + esc(s.host.mood) : "off screen"}</dd>${S.host ? "" : "-->"}<dt>Camera</dt><dd>${esc(s.camera_move.replace("_", " "))}</dd><dt>Light</dt><dd>${esc(s.lighting)}</dd><dt>Sound</dt><dd>${esc(s.sfx)}</dd><dt>Length</dt><dd>${s.duration ? s.duration.toFixed(1) + " sec" : "set by narration"}</dd><dt>Facts</dt><dd>${s.fact_ids.join(", ")}</dd></dl></div>`).join("")}</div>` : ""}
    ${comic() ? "" : `<h2>Evidence</h2><div class="list">${j.claims.map(c => `<div><h3>${c.id}. ${esc(c.text)}</h3><span class="${c.status === "corroborated" ? "good" : c.status === "single" ? "" : "bad"}">${esc(c.note || cap(c.status))}</span><blockquote>${esc(c.quote)}</blockquote><a href="${link(c.url)}" target="_blank" rel="noopener noreferrer">${esc(c.source)} (${esc(c.year)})</a></div>`).join("") || "<div>No facts yet.</div>"}</div>`}
    ${j.description ? `<h2>${site()} ${comic() ? "caption" : "description"}</h2><button data-do="copy" data-what="page">Copy ${comic() ? "caption" : "description"}</button><pre>${esc(j.description)}</pre>` : ""}
    <details><summary>Time spent and log</summary><table>${j.stages.map(s => `<tr><td>${NAMES[s.name]}</td><td>${s.status}</td><td class="n">${dur(s.wall)}</td><td class="n">${s.attempts} tries</td></tr>`).join("")}</table><pre>${j.logs.map(l => `${when(l.ts)}  ${l.stage || ""}  ${esc(l.message)}`).join("\n")}</pre></details>`;
}

function find() {  // narrows the Worlds page to what is typed there
  const q = document.getElementById("wq"); if (!q) return;
  const t = q.value.toLowerCase().trim(); document.querySelectorAll("[data-find]").forEach(x => { x.hidden = !x.dataset.find.includes(t); });
}
function patch(a, b) {  // makes a look like b, touching only what differs, so nothing flickers, scrolls back or loses its place
  const A = [...a.childNodes], B = [...b.childNodes];
  B.forEach((n, i) => {
    const o = A[i];
    if (!o) return a.append(n);
    if (o.nodeType !== n.nodeType || o.nodeName !== n.nodeName || (o.dataset?.key || "") !== (n.dataset?.key || "")) return o.replaceWith(n);
    if (o.nodeType !== 1) { if (o.data !== n.data) o.data = n.data; return; }
    for (const { name, value } of [...n.attributes]) if (o.getAttribute(name) !== value) o.setAttribute(name, value);
    for (const { name } of [...o.attributes]) if (!n.hasAttribute(name) && !["open", "disabled", "hidden"].includes(name)) o.removeAttribute(name);
    if (o.nodeName !== "TEXTAREA") patch(o, n);
  });
  A.slice(B.length).forEach(x => x.remove());
}
let set_ = "";
function masthead() {  // the channel's name set like a poster: every word as wide as the column
  const el = document.getElementById("brand"), wide = matchMedia("(min-width:821px)").matches, ready = document.fonts.check("40px Anton"), key = S.channel + wide + ready;
  if (key === set_) return; set_ = key;
  const words = S.channel.toUpperCase().split(/\s+/).reduce((a, w) => a.length && (w.length < 3 || a.at(-1).length < 3) ? [...a.slice(0, -1), a.at(-1) + " " + w] : [...a, w], []), c = document.createElement("canvas").getContext("2d");
  c.font = "100px Anton";
  el.innerHTML = wide ? words.map(w => `<span style="font-size:${Math.min(104, 17600 / c.measureText(w).width).toFixed(1)}px">${esc(w)}</span>`).join(" ") : esc(named(S.channel));
}
document.fonts.load("40px Anton").then(() => S && masthead());
addEventListener("resize", () => S && masthead());
function draw() {
  let [tab, id] = (location.hash.slice(1) || "overview").split("/");
  if (tab === "content") [tab, id] = ["plan", "ideas"];
  if (tab === "plan" && id === "post") [tab, id] = ["library"];
  const wait = by("awaiting approval").length + S.stock.scripts, page = tab === "job" ? "library" : tab === "animation" ? "plan" : tab, menu = document.getElementById("more"), side = document.getElementById("tabs");
  const go = k => `<a href="#${k}" ${k === page ? 'aria-current="page"' : ""}>${icon(k)}<span>${TABS[k]}</span>${k === "approval" && wait ? `<i>${wait}</i>` : ""}</a>`, set = (el, html) => { const t = document.createElement(el.tagName); t.innerHTML = html; patch(el, t); };
  set(side, Object.keys(TABS).map(go).join(""));
  set(menu.querySelector("div"), ["analytics", "money", "health"].map(go).join("") + `<a href="#channels">${icon("overview")}<span>Channels</span></a>`); menu.classList.toggle("here", ["analytics", "money", "health", "channels"].includes(page));
  const others = S.channels.filter(c => !c.archived);
  set(document.getElementById("chans"), others.map(c => `<button data-do="channel-open" data-slug="${c.slug}" style="--c:${c.color}" ${c.slug === S.slug ? 'aria-current="true"' : ""}><b></b><span>${esc(named(c.name))}</span>${c.stock.review + c.stock.scripts ? `<i>${c.stock.review + c.stock.scripts}</i>` : ""}</button>`).join("") + `<a href="#channels">All channels</a><a href="#channels/new">New channel</a>`);
  masthead(); document.title = named(S.channel);
  document.documentElement.style.setProperty("--c", S.color);
  document.getElementById("livetext").textContent = S.paused ? "Paused" : (n => n ? "Rendering " + n : by("running").length ? "Working" : S.autopilot ? "Autopilot on" : "Resting")(by("running").map(j => doing(j)).filter(n => n.part != null).map(n => Math.floor(100 * n.part) + "%")[0]);
  const p = document.getElementById("pause"); p.textContent = S.paused ? "Resume" : "Pause"; p.dataset.do = S.paused ? "resume" : "pause";
  const same = open === P + location.hash;
  if (dirty.size && same) return;
  const html = tab === "job" ? jobPage(J?.id === id ? J : null) : (V[tab] || V.overview)(id), m = document.getElementById("main"), key = P + tab + id + html;
  if (key === sig && same) return;
  const next = document.createElement("main"); next.innerHTML = html;
  if (same && sig) patch(m, next);
  else {
    const shown = same ? [...m.querySelectorAll("details[open]>summary")].map(x => x.textContent) : [], typed = same ? [...m.querySelectorAll("input[id]:not([type=file],form *),select[id]:not(form *)")].map(x => [x.id, x.value]) : [];
    m.replaceChildren(...next.childNodes);
    for (const x of m.querySelectorAll("details>summary")) if (shown.includes(x.textContent)) x.parentNode.open = true;
    for (const [i, v] of typed) { const x = document.getElementById(i); if (x) x.value = v; }
  }
  sig = key; find();
  open = P + location.hash;
}
let ver, missed = 0;
async function tick() {
  const at = P, get = async u => { const r = await fetch(u); if (!r.ok) throw Object.assign(new TypeError(u), { status: r.status }); return r.json(); };
  try {
    if (!ALL.length) ALL = await get("/api/worlds");
    const [tab, id] = location.hash.slice(1).split("/"), [s, j] = await Promise.all([get(at + "/api/state"), tab === "job" ? get(`${at}/api/job/${id}`).catch(e => { if (e.status === 404) location.hash = "library"; else throw e; }) : J]);
    if (at !== P) return;  // another channel was opened meanwhile
    const art = Object.fromEntries(s.jobs.map(x => [x.id, x.art]));
    for (const x of [...s.plan, ...s.calendar.upcoming, ...s.calendar.posted]) if (x.job && !x.art) x.art = art[x.job];
    S = s; J = j; W = ALL.filter(w => !!w.comedy === comic());
    if (ver !== undefined && ver !== S.version && !dirty.size) return location.reload();  // a new studio is running
    ver = S.version; missed = 0; document.body.classList.remove("away");
    draw();
  } catch (e) {
    if (e.status === 404 && at !== "/c/main") { P = "/c/main"; delete localStorage.channel; return tick(); }
    if (e instanceof TypeError || e instanceof SyntaxError) { if (++missed > 1) document.body.classList.add("away"); } else throw e;
  }
}
async function openChannel(slug, to = "overview") {
  P = "/c/" + slug; localStorage.channel = slug; sig = ""; shift = 0; dirty.clear(); document.getElementById("switch").open = false;
  if (location.hash === "#" + to) { await tick(); scrollTo(0, 0); } else location.hash = to;
}
document.addEventListener("click", async e => {
  const b = e.target.closest("[data-do]"); if (!b) return;
  const d = b.dataset, f = b.closest("form"); b.disabled = true;
  if (d.do === "make") { const r = await post("make", d.topic ? { topic: +d.topic } : {}); if (r.job) location.hash = "job/" + r.job; }
  else if (d.do === "month") { shift = +d.by ? shift + +d.by : 0; sig = ""; draw(); }
  else if (d.do === "quick") { const v = f.elements; localStorage.category = v.category.value; if (!(await post("plan", { title: v.title.value, category: v.category.value }, "Idea saved", "quick")).error) document.getElementById("qi")?.focus(); }
  else if (d.do === "channel-open") { if (!dirty.size || confirm("Leave without saving your changes?")) await openChannel(d.slug); }
  else if (["channel-new", "channel-save"].includes(d.do)) {
    const v = f.elements, r = await post(d.do === "channel-new" ? "channel-new" : "channel", { channel: v.channel.value, tagline: v.tagline.value, topics: v.topics.value, voice: v.voice.value, color: v.color.value, host: v.host.checked, format: v.format?.value, like: S.slug === "main" ? "" : S.slug }, d.do === "channel-new" ? "Channel created" : "Channel saved", "channel");
    if (r.channel) await openChannel(r.channel);
  }
  else if (d.do === "channel-away") { if (confirm("Put this channel away? Nothing is deleted, and you can bring it back from All channels.") && !(await post("channel-away", { on: true }, "Put away")).error) await openChannel("main", "channels"); }
  else if (d.do === "channel-back") { const was = P; P = "/c/" + d.slug; const r = await post("channel-away", { on: false }, "It is back"); P = was; sig = ""; await tick(); if (!r.error) await openChannel(d.slug); }
  else if (d.do === "money-add") { const v = f.elements; await post("money-add", { kind: v.kind.value, amount: v.amount.value, day: v.day.value, note: v.note.value, job: v.job.value }, "Added", "money"); }
  else if (d.do === "money-remove") { if (confirm("Remove this line from your books?")) await post("money-remove", { id: +d.id }, "Removed"); }
  else if (d.do === "deal") { const v = f.elements; await post("deal", { id: +f.dataset.id || null, brand: v.brand.value, amount: v.amount.value, due: v.due.value, status: v.status.value, note: v.note.value, job: v.job.value }, "Deal saved", f.dataset.form); }
  else if (d.do === "deal-remove") { if (confirm("Remove this deal?")) await post("deal-remove", { id: +d.id }, "Removed", f.dataset.form); }
  else if (d.do === "pitch") {
    const y = S.youtube, w = (y.videos || []).filter(v => v.privacy !== "private"), seen = w.filter(v => v.watched_pct != null), top = [...w].sort((a, b) => b.views - a.views)[0];
    if (!y.synced) toast("Connect YouTube first, so the numbers are real");
    else { const t = [named(S.channel), S.tagline, "", `Subscribers: ${(y.subs ?? 0).toLocaleString()}`, `Views in the last 28 days: ${y.views28.toLocaleString()}`, w.length ? `Average views per video: ${Math.round(w.reduce((a, v) => a + v.views, 0) / w.length).toLocaleString()}` : "", seen.length ? `Average share of a video watched: ${Math.round(seen.reduce((a, v) => a + v.watched_pct, 0) / seen.length)}%` : "", top ? `Most watched: ${top.title}, ${top.views.toLocaleString()} views, https://youtube.com/shorts/${top.id}` : "", `Subjects: ${S.categories.join(", ")}`, `From YouTube on ${new Date(y.synced * 1000).toLocaleDateString()}`].filter((x, i) => x || i === 2).join("\n"); try { await navigator.clipboard.writeText(t); toast("Copied. Paste it into an email"); } catch { toast("The browser did not allow copying"); } }
  }
  else if (d.do === "goal") { const v = f.elements; if (!+v.target.value) toast("Write a number to aim for"); else await post("goal", { target: +v.target.value, metric: v.metric.value, by: v.by.value }, "Goal saved", "goal"); }
  else if (d.do === "goal-clear") await post("goal", {}, "Goal removed", "goal");
  else if (d.do === "rhythm") await post("rhythm", { days: [...f.querySelectorAll(":checked")].map(x => x.value), time: f.elements.time.value }, "Posting days saved", "rhythm");
  else if (d.do === "copy") { const v = S.calendar.upcoming.find(x => x.job === d.job); try { await navigator.clipboard.writeText(d.what === "page" ? J.description : v[d.what]); toast(d.what === "title" ? "Title copied" : comic() ? "Caption copied" : "Description copied"); } catch { toast("The browser did not allow copying. Open the video's page and select the text."); } }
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
  else if (d.do === "posting") await post("posting", { on: !!d.on, kids: document.getElementById("kids")?.value, ai: document.getElementById("ai")?.value }, d.on ? "Posting is on" : "Posting is off");
  else if (d.do === "voices") { const r = await post("voices", {}, "Looking in Downloads"); if (r.brought) toast(`${r.brought} recordings brought in`); }
  else if (d.do === "pictures") {
    const changes = {}, now = (S.jobs.find(x => x.id === d.job)?.board || J?.board || []);
    if (d.decision === "redraw") {
      document.querySelectorAll("[data-shot]").forEach(li => { const b = now.find(x => x.id === li.dataset.shot), c = {}; if (!b || li.nodeName !== "LI") return; li.querySelectorAll("[data-pick]").forEach(s => { if (s.value !== b[s.dataset.pick]) c[s.dataset.pick] = s.value; }); if (Object.keys(c).length) changes[b.id] = c; });
      if (!Object.keys(changes).length) return toast("Open a picture and choose what should be different first");
    } else if (d.decision === "rejected" && !confirm("Drop this video? Its script and pictures are kept, but it is not made.")) return;
    await post("pictures", { job: d.job, decision: d.decision, changes }, { approved: "It is being rendered", redraw: `${Object.keys(changes).length} ${Object.keys(changes).length === 1 ? "picture is" : "pictures are"} drawn again`, rejected: "Dropped" }[d.decision]);
  }
  else if (d.do === "cover") { if (!(await post("cover", { job: d.job, shot: d.shot }, "That is the cover now")).error) document.querySelectorAll(".big video").forEach(v => { v.poster = v.poster.split("?")[0] + "?" + Date.now(); }); }
  else if (d.do === "voice-engine") await post("voice-engine", { engine: d.engine }, "Saved");
  else if (d.do === "radar-plan") await post("plan", { title: d.title, category: localStorage.category && S.categories.includes(localStorage.category) ? localStorage.category : S.categories[0] }, "Added to your ideas");
  else if (d.do === "hear") { hearing?.pause(); hearing = hearing?.who === d.who && !hearing.ended ? null : Object.assign(new Audio("/voice/" + d.who), { who: d.who }); await hearing?.play(); b.disabled = false; }
  else if (d.do === "checkup") await post("checkup", {}, "Checking every part. This takes a minute.");
  else if (d.do === "advice") await post("advice", { key: d.key, on: !!d.on }, d.on ? "Changed. You can undo it under Settings." : "Not suggested again for a month");
  else if (d.do === "undo") await post("undo", { at: +d.at }, "Put back");
  else if (d.do === "offer") { if (d.remove && !confirm("Remove this link?")) return void (b.disabled = false); const v = f?.elements; await post("offer", d.remove ? { remove: +d.remove } : d.id ? { id: +d.id, on: !!d.on } : { name: v.name.value, link: v.link.value }, "Saved", "offer"); }
  else if (d.do === "result") { const v = f.elements; await post("result", { job: d.job, platform: d.platform, ...Object.fromEntries(["views", "likes", "comments", "shares", "saves", "follows", "watched"].map(k => [k, v[k].value])) }, "Numbers saved", f.dataset.form); }
  else if (d.do === "send") await post("send", { job: d.job, text: f.elements.text.value }, "Saved", "send");
  else if (d.do === "trial") { if (d.on || d.use || confirm("End this test? What it found so far is kept.")) await post("trial", { on: !!d.on, key: d.key, use: d.use }, d.on ? "The test starts with the next video" : "The test is over"); }
  else if (d.do === "length") await post("length", { length: d.length }, "Saved");
  else if (d.do === "taken-back") { if (confirm("Did you delete it there already? The studio only changes its own list.")) await post("taken-back", { job: d.job }, "It waits for your decision again"); }
  else if (d.do === "discover") { await post("discover", { category: document.getElementById("cat").value }); toast("Looking for topics. They appear here in a minute or two."); }
  else if (d.do === "revise") await post("review", { job: d.job, decision: "revise", note: document.getElementById("rv-" + d.job).value });
  else if (["script-check", "picture-check", "auto-update", "crisp", "edge", "actors", "swearing"].includes(d.do)) await post(d.do, { on: !!d.on }, "Saved");
  else if (d.do === "update") await post("update", {}, "Updating. The page comes back by itself in a minute or two.");
  else if (d.do === "autopilot") await post("autopilot", { on: !!d.on });
  else if (d.do === "trend") { const r = await post("trend", { text: d.text || f.elements.text.value, category: localStorage.category }, "Trend saved", "trend"); if (r.trend && !r.writing) toast("Saved. Stories follow once the writing program runs"); }
  else if (d.do === "tiktok") await post("tiktok", { followers: f.elements.followers.value, views30: f.elements.views30.value }, "Numbers saved", "tiktok");
  else if (d.do === "posted") await post("posted", { job: d.job, url: document.getElementById("pl-" + d.job).value });
  else await post(d.do, { job: d.job, decision: d.decision });
  b.disabled = false;
});
for (const ev of ["pointerover", "focusin"]) document.addEventListener(ev, e => { const g = e.target.closest?.("[data-tip]"), t = g?.closest("figure").querySelector(".tip"); if (g && t) t.textContent = g.dataset.tip; });
document.addEventListener("input", e => {
  if (e.target.id === "wq") return find();
  if (e.target.name === "format") { const t = e.target.form.elements.topics; if (e.target.value === "comedy") { const n = e.target.form.elements.channel; t.value ||= "Friends\nFamily\nDating\nWork and school\nHolidays"; n.value ||= "Bro What Happened"; } }
  const f = e.target.closest("[data-form]"); if (!f) return;
  dirty.add(f.dataset.form);
  if (f.dataset.form === "idea") { const v = f.elements, w = match(`${v.title.value} ${v.angle.value} ${v.draft.value}`, v.category.value), im = document.getElementById("pv"), src = `/worlds/${w.name}.jpg`; if (!im.src.endsWith(src)) im.src = src; document.getElementById("pt").textContent = v.title.value || "Your title"; document.getElementById("pw").textContent = `${!comic() && S.host ? "Milo would go here" : "It would play here"}: ${label(w.name).toLowerCase()}`; }
  const n = document.getElementById("count"); if (n && e.target.matches("textarea")) n.textContent = tally(f.dataset.form === "idea" ? f.elements.draft.value : [...f.querySelectorAll("[name=line]")].map(x => x.value).join("\n"));
});
document.addEventListener("submit", e => e.preventDefault());
document.addEventListener("keydown", e => {  // Enter in any field does what the form's main button does
  if (e.key !== "Enter" || e.isComposing || !e.target.matches("form[data-form] input:not([type=checkbox],[type=radio],[type=file])")) return;
  e.preventDefault(); e.target.form.querySelector("[data-do=plan-save],[data-do=quick],[data-do=goal],[data-do=rhythm],[data-do=schedule],[data-do=edit-script],[data-do=connect],[data-main]")?.click(); });
document.addEventListener("change", e => { const c = e.target.dataset?.check; if (c) post("pay-check", { key: c, on: e.target.checked }, "Saved"); });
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
addEventListener("hashchange", () => { dirty.clear(); if (S) draw(); scrollTo(0, 0); document.getElementById("main").focus({ preventScroll: true }); tick(); });
(async function beat() { try { await tick(); } finally { setTimeout(beat, document.hidden ? 15000 : 3000); } })();
document.addEventListener("visibilitychange", () => document.hidden || tick());
document.addEventListener("click", e => { for (const i of ["more", "switch"]) if (!e.target.closest(`#${i} summary`)) document.getElementById(i).open = false; });
addEventListener("keydown", e => { if (e.key === "Escape") for (const i of ["more", "switch"]) document.getElementById(i).open = false; });
