"use strict";
// Filmlabor – Oberfläche.
// Ansichten: Bibliothek, Film (Raster + Lupe), Filmkamera-Karte, Filmtasche, Import.
// Eigene Dateien: vergleich.js (Filme vergleichen), umschlag.js (Fotoumschlag),
// kamera.js (Kamera-App installieren).

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (t) => String(t ?? "").replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
const pad2 = (n) => String(n).padStart(2, "0");
function fmtDate(s) {            // "2026-11-02 18:24" oder "2026:11:02 18:24:52" -> "2. Nov. 2026"
  if (!s) return "";
  const m = s.match(/^(\d{4})[-:](\d\d)[-:](\d\d)/); if (!m) return s;
  return new Date(+m[1], +m[2] - 1, +m[3]).toLocaleDateString(I18N.locale, {day: "numeric", month: "short", year: "numeric"});
}
function fmtTime(s) { const m = (s || "").match(/\s(\d\d:\d\d)(?::\d\d)?\s*$/); return m ? m[1] : ""; }
const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;

// ---------- Symbole ----------
const P = {
  grid: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
  card: '<path d="M7 3h8l4 4v12a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/><path d="M9 7v3M12 7v3M15 7v3"/>',
  bag: '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 12h18"/>',
  import: '<path d="M12 3v12M7 10l5 5 5-5"/><path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/>',
  cloud: '<path d="M7 18a4 4 0 0 1-.6-7.95A6 6 0 0 1 18 9.5a4.25 4.25 0 0 1-.5 8.5z"/>',
  back: '<path d="M15 18l-6-6 6-6"/>',
  left: '<path d="M15 18l-6-6 6-6"/>',
  right: '<path d="M9 18l6-6-6-6"/>',
  folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  more: '<circle cx="5" cy="12" r="1.2"/><circle cx="12" cy="12" r="1.2"/><circle cx="19" cy="12" r="1.2"/>',
  share: '<path d="M12 3v12M8 7l4-4 4 4"/><path d="M5 12v7a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-7"/>',
  check: '<path d="M5 12l5 5 9-10"/>',
  x: '<path d="M6 6l12 12M18 6L6 18"/>',
  flag: '<path d="M5 21V4h11l-2 4 2 4H5"/>',
  sheet: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M3 15h18M9 4v16M15 4v16"/>',
  redo: '<path d="M20 11a8 8 0 1 0-2.3 5.7"/><path d="M20 4v7h-7"/>',
  photos: '<circle cx="12" cy="12" r="3"/><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1"/>',
  film: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 4v16M17 4v16M3 8h4M3 12h4M3 16h4M17 8h4M17 12h4M17 16h4"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  eject: '<path d="M12 5l7 8H5z"/><path d="M5 18h14"/>',
  image: '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="M21 17l-6-6-9 9"/>',
  expand: '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
  envelope: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>',
  compare: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M12 4v16"/>',
  slider: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M12 2v20"/><path d="M9.5 10.5L8 12l1.5 1.5M14.5 10.5L16 12l-1.5 1.5"/>',
  flipi: '<path d="M4 8h13l-3-3M20 16H7l3 3"/>',
  camera: '<path d="M4 8h3l2-3h6l2 3h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z"/><circle cx="12" cy="13" r="3.5"/>',
  heart: '<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>',
  up: '<path d="M6 15l6-6 6 6"/>',
  flask: '<path d="M9 3h6M10 3v6l-5.5 9.5A1.7 1.7 0 0 0 6 21h12a1.7 1.7 0 0 0 1.5-2.5L14 9V3"/><path d="M7.5 15h9"/>',
  phone: '<rect x="7" y="2.5" width="10" height="19" rx="2.2"/><path d="M10.5 18.5h3"/>',
  trash: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6"/>',
  crop: '<path d="M6 2v14a2 2 0 0 0 2 2h14"/><path d="M2 6h14a2 2 0 0 1 2 2v14"/>',
  lock: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
  // Lichtsituationen
  "Sonnig": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  "Bewölkt": '<path d="M7 18h10a4 4 0 0 0 .6-7.96A6 6 0 0 0 6.1 9.5 4.3 4.3 0 0 0 7 18z"/>',
  "Neblig & diesig": '<path d="M3 8h14M6 12h15M3 16h13M7 20h10"/>',
  "Gegenlicht": '<circle cx="15" cy="9" r="4"/><path d="M15 2v1.5M21.5 9H23M20 4l1-1M8 21v-5a2 2 0 0 1 4 0v5M10 12a2 2 0 1 0 0-.01"/>',
  "Goldene Stunde": '<path d="M7 16a5 5 0 0 1 10 0M2 16h20M5 20h14M12 6v3M5.6 9.6l1.4 1.4M18.4 9.6 17 11"/>',
  "Dämmerung": '<path d="M2 18h20M5 22h14M17 13a6 6 0 0 1-10 0 5 5 0 0 0 5-8 6 6 0 0 1 5 8z"/>',
  "Nacht": '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/><path d="M17 3v3M15.5 4.5h3"/>',
  "Innen & Kunstlicht": '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2V16h5v-.1c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z"/>',
  "Schnee & Strand": '<path d="M12 2v20M4.2 6.5l15.6 11M4.2 17.5l15.6-11M9 4l3 2 3-2M9 20l3-2 3 2"/>',
};
const ic = (n, cls = "") => `<svg class="i ${cls}" viewBox="0 0 24 24">${P[n]}</svg>`;
const STAR = '<path d="M12 2.8l2.8 5.9 6.4.8-4.7 4.4 1.2 6.4L12 17.2 6.3 20.3l1.2-6.4L2.8 9.5l6.4-.8z"/>';
const star = (on) => `<svg viewBox="0 0 24 24" class="${on ? "" : "off"}">${STAR}</svg>`;
const stars = (n) => `<span class="stars">${[1, 2, 3, 4, 5].map(i => star(i <= n)).join("")}</span>`;
const starBadge = `<svg class="i" viewBox="0 0 24 24" style="fill:currentColor;stroke:none">${STAR}</svg>`;

// ---------- Zustand ----------
let S = null, lastSig = "";
let view = "library";
let R = null;                         // geöffneter Film
let filter = "all", minStars = 3, cur = 0;
let quality = "fast";
let bagDraft = null;
let imp = { sources: [], path: null, scan: null, sel: new Set(), film: "portra400", title: "", last: null, laden: null, ladenUhr: null,
  nurNeu: false, aufteilen: true };
let bagSaved = false;                 // Filmtasche gerade auf die Karte geschrieben: Auswerfen anbieten
const merke = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* ohne Speicher */ } };
const gemerkt = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k)); return v ?? d; } catch (e) { return d; } };
imp.film = gemerkt("impFilm", imp.film); imp.aufteilen = gemerkt("impAufteilen", imp.aufteilen);
const seenDone = new Set();
let dismissed = new Set();
try { dismissed = new Set(JSON.parse(localStorage.getItem("dismissed") || "[]")); } catch (e) { /* ohne Speicher */ }
const saveDismissed = () => { try { localStorage.setItem("dismissed", JSON.stringify([...dismissed])); } catch (e) { /* egal */ } };

async function api(path, body) {
  const r = await fetch(path, body ? {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)} : {});
  return r.json();
}

// ---------- Meldung, Dialog, Menü ----------
function toast(msg, opts = {}) {
  const t = $("#toast");
  t.className = opts.err ? "err" : opts.busy ? "busy" : "";
  t.innerHTML = `${opts.busy ? `<span class="spin"></span>` : ""}<span>${esc(msg)}</span>${opts.action ? `<button class="btn">${esc(opts.action)}</button>` : ""}`;
  if (opts.action) $("button", t).onclick = () => { t.hidden = true; opts.onAction(); };
  t.hidden = false;
  // busy: bleibt stehen, bis die nächste Meldung kommt (höchstens eine Minute)
  clearTimeout(toast.h); toast.h = setTimeout(() => t.hidden = true, opts.busy ? 60000 : opts.err ? 8000 : opts.action ? 9000 : 3500);
}
function confirmDialog({title, body, ok, cancel = "Abbrechen"}) {
  return new Promise(res => {
    const m = $("#modal");
    m.innerHTML = `<div class="box"><h2>${esc(title)}</h2>${body}<div class="actions">
      <button class="btn" data-no>${esc(cancel)}</button><button class="btn primary" data-yes>${esc(ok)}</button></div></div>`;
    m.hidden = false;
    const close = (v) => { m.hidden = true; document.removeEventListener("keydown", key, true); res(v); };
    const key = (e) => { if (e.key === "Escape") { e.stopPropagation(); close(false); } else if (e.key === "Enter") { e.stopPropagation(); close(true); } };
    document.addEventListener("keydown", key, true);
    $("[data-no]", m).onclick = () => close(false);
    $("[data-yes]", m).onclick = () => close(true);
    m.onclick = (e) => { if (e.target === m) close(false); };
    $("[data-yes]", m).focus();
  });
}
function openMenu(anchor, items) {
  closeMenus();
  const menu = document.createElement("div");
  menu.className = "menu";
  menu.innerHTML = items.map((it, i) => it === "-" ? "<hr>" :
    `<button data-mi="${i}">${ic(it.icon)}<span>${esc(it.label)}${it.sub ? `<small>${esc(it.sub)}</small>` : ""}</span></button>`).join("");
  anchor.closest(".menuwrap").appendChild(menu);
  $$("[data-mi]", menu).forEach(b => b.onclick = (e) => { e.stopPropagation(); closeMenus(); items[+b.dataset.mi].run(); });
  setTimeout(() => document.addEventListener("click", closeMenus, {once: true}), 0);
}
function closeMenus() { $$(".menu").forEach(m => m.remove()); }

// ---------- Seitenleiste ----------
let sideSig = "";
function renderSide() {
  const active = view === "roll" ? "library" : view;
  // nur neu zeichnen, wenn sich etwas geändert hat (sonst flackern Hover und Klicks)
  const sig = JSON.stringify([active, S.rolls.map(r => [r.id, r.cover, r.sealed]), !!S.card, !!S.camera_usb, S.jobs, pfOk(), [...dismissed]]);
  if (sig === sideSig) return;
  sideSig = sig;
  const btn = (v, icon, label, extra = "") => `<button data-view="${v}" class="${active === v ? "on" : ""}">${ic(icon)}<span>${label}</span>${extra}</button>`;
  const jobs = S.jobs.filter(j => !dismissed.has(j.id));
  $("#side").innerHTML = `
    <div class="brand"><svg class="logo" xmlns="http://www.w3.org/2000/svg" viewBox="-3 -13 115 40" role="img" aria-label="anlab"><title>anlab</title><g fill="none" stroke="currentColor" stroke-width="5" stroke-linecap="round"><circle cx="10" cy="14" r="7.5"/><path d="M17.5 6.5V21.5"/><path d="M27.5 21.5V14a7.5 7.5 0 0 1 15 0V21.5"/><path d="M27.5 6.5V21.5"/><circle cx="74" cy="14" r="7.5"/><path d="M81.5 6.5V21.5"/><path d="M91.5 -8V21.5"/><circle cx="99.0" cy="14" r="7.5"/></g><mask id="p"><rect x="49" y="-12" width="11" height="37" fill="#fff"/><rect x="51.1" y="-8" width="1.9" height="2.4" rx=".5" fill="#000"/><rect x="56" y="-8" width="1.9" height="2.4" rx=".5" fill="#000"/><rect x="51.1" y="-3.2" width="1.9" height="2.4" rx=".5" fill="#000"/><rect x="56" y="-3.2" width="1.9" height="2.4" rx=".5" fill="#000"/><rect x="51.1" y="1.6" width="1.9" height="2.4" rx=".5" fill="#000"/><rect x="56" y="1.6" width="1.9" height="2.4" rx=".5" fill="#000"/><rect x="51.1" y="6.4" width="1.9" height="2.4" rx=".5" fill="#000"/><rect x="56" y="6.4" width="1.9" height="2.4" rx=".5" fill="#000"/><rect x="51.1" y="11.2" width="1.9" height="2.4" rx=".5" fill="#000"/><rect x="56" y="11.2" width="1.9" height="2.4" rx=".5" fill="#000"/><rect x="51.1" y="16" width="1.9" height="2.4" rx=".5" fill="#000"/><rect x="56" y="16" width="1.9" height="2.4" rx=".5" fill="#000"/><rect x="51.1" y="20.8" width="1.9" height="2.4" rx=".5" fill="#000"/><rect x="56" y="20.8" width="1.9" height="2.4" rx=".5" fill="#000"/></mask><rect x="50" y="-10.5" width="9" height="34.5" rx="1.6" fill="currentColor" mask="url(#p)"/></svg></div>
    <nav>
      <div class="navhead">Bibliothek</div>
      ${btn("library", "grid", "Bibliothek", S.rolls.some(r => r.sealed) ? `<span class="count new">${S.rolls.filter(r => r.sealed).length} neu</span>` : `<span class="count">${S.rolls.length || ""}</span>`)}
      ${has("werkbank") ? `<div class="navhead">Labor</div>
      <button data-werkbank>${ic("flask")}<span>Labor-Werkbank</span></button>` : ""}
      ${S.import_first ? `<div class="navhead">Entwickeln</div>${btn("import", "import", "RAWs importieren")}` : ""}
      <div class="navhead">${S.import_first ? "Sony RX100 III als Filmkamera" : "Filmkamera RX100"}</div>
      ${btn("card", "card", "Karte entwickeln", `<span class="status ${S.card ? "ok" : ""}" title="${S.card ? "Karte verbunden" : "keine Karte"}"></span>`)}
      ${btn("bag", "bag", "Filmtasche packen")}
      ${btn("camapp", "camera", "Kamera-App", `<span class="status ${S.camera_usb ? "ok" : ""}" title="${S.camera_usb ? "Kamera am USB" : "keine Kamera am USB"}"></span>`)}
      ${has("postfach") ? `<div class="navhead">Filmkamera iPhone</div>
      ${btn("postfach", "phone", "iCloud-Postfach", `<span class="status ${pfOk() ? "ok" : ""}" title="${pfOk() ? "Postfach erreichbar" : "kein iCloud-Postfach"}"></span>`)}` : ""}
      ${S.import_first ? "" : `<div class="navhead">Andere Kameras</div>${btn("import", "import", "RAWs importieren")}`}
    </nav>
    <div id="activity" ${jobs.length ? "" : "hidden"}>
      <div class="navhead"><span>Aktivität</span>${jobs.some(j => j.state === "fertig" || j.state === "fehler") ? `<button data-clear>Erledigte ausblenden</button>` : ""}</div>
      ${jobs.slice(-5).reverse().map(actHtml).join("")}
    </div>
    <div class="credit">film modeling powered by <a href="https://github.com/andreavolpato/spektrafilm" target="_blank">spektrafilm</a><br>© 2026 Max-lab-code</div>`;
  $$("#side [data-view]").forEach(b => b.onclick = () => go(b.dataset.view));
  const wbs = $("#side [data-werkbank]"); if (wbs) wbs.onclick = () => openWerkbank();
  $$("#side [data-act]").forEach(el => el.onclick = () => showRoll(el.dataset.act));
  $$("#side [data-dismiss]").forEach(el => el.onclick = (e) => { e.stopPropagation(); dismissed.add(el.dataset.dismiss); saveDismissed(); renderSide(); });
  const cl = $("#side [data-clear]");
  if (cl) cl.onclick = () => { S.jobs.filter(j => j.state === "fertig" || j.state === "fehler").forEach(j => dismissed.add(j.id)); saveDismissed(); renderSide(); };
}
function actHtml(j) {
  const roll = S.rolls.find(r => r.id === j.folder_name);
  const done = j.state === "fertig";
  const pct = j.total ? Math.round(100 * j.done / j.total) : 0;
  const eta = j.eta_seconds != null ? (j.eta_seconds < 60 ? "unter 1 Min." : `noch ca. ${Math.round(j.eta_seconds / 60)} Min.`) : "";
  const status = j.state === "fehler" ? `<span class="err">Fehler: ${esc(j.error)}</span>`
    : done ? `<span class="ok">Fertig · Ansehen</span>`
    : j.state === "wartet" ? `<span>Wartet</span>`
    : `<span>${esc(j.step)}${eta ? " · " + eta : ""}</span>`;
  return `<div class="act ${done && roll ? "link" : ""}" ${done && roll ? `data-act="${esc(roll.id)}"` : ""} title="${esc(j.title)}">
    <div class="thumb" style="${roll && roll.cover ? `background-image:url('${esc(roll.cover)}')` : ""}">${roll ? "" : ic("film")}</div>
    <div class="t"><b>${esc(j.title)}</b>${status}${j.state === "läuft" ? `<div class="bar"><div style="width:${pct}%"></div></div>` : ""}</div>
    ${done || j.state === "fehler" ? `<button class="x" data-dismiss="${esc(j.id)}" title="Ausblenden">${ic("x")}</button>` : "<span></span>"}</div>`;
}

// ---------- Navigation, Aktualisierung ----------
function go(v, arg) {
  closeMenus();
  if (v === "library" && libMode === "bilder") return openAll();
  view = v;
  camPoll(v === "camapp");
  if (v === "roll") return openRoll(arg);
  if (v === "import") loadSources();
  renderSide(); render();
  $("#main").scrollTop = 0;
}
async function refresh() {
  let s; try { s = await api("/api/state"); } catch (e) { return; }
  for (const j of s.jobs) {                 // fertig gewordene Aufträge melden
    if ((j.state === "fertig" || j.state === "fehler") && !seenDone.has(j.id)) {
      seenDone.add(j.id);
      if (j.state === "fehler") toast(`Fehler bei „${j.title}“: ${j.error}`, {err: true});
      else {
        toast(`„${j.title}“ ist fertig entwickelt.`, {action: "Ansehen", onAction: () => showRoll(j.folder_name)});
        if (view === "roll" && R && R.id === j.folder_name) setTimeout(() => openRoll(R.id, true), 300);
      }
    }
  }
  const sig = JSON.stringify([s.rolls, s.card_rolls, s.card, s.bag, s.status, s.postfach, s.trash]);
  const changed = sig !== lastSig; lastSig = sig; S = s;
  renderSide();
  if (changed && ["library", "card", "postfach"].includes(view)) render();
  if (changed && view === "bag" && !(document.activeElement && $("#main").contains(document.activeElement))) render();
}
function render() {
  if (!S) return;
  const m = $("#main");
  m.innerHTML = view === "library" ? libraryHtml() : view === "card" ? cardHtml() : view === "bag" ? bagHtml()
    : view === "import" ? importHtml() : view === "roll" ? rollHtml() : view === "camapp" ? camHtml()
    : view === "postfach" ? postfachHtml() : "";
  bind();
}
const emptyHtml = (icon, title, text) => `<div class="empty"><div class="ic">${ic(icon)}</div><b>${title}</b><p>${text}</p></div>`;

// ---------- Bibliothek ----------
function libraryHtml() {
  const frames = S.rolls.reduce((a, r) => a + r.frames, 0);
  return `<div class="topbar"><div class="titles"><h1>Bibliothek</h1>
      <div class="meta">${plural(S.rolls.length, "Film", "Filme")}<span class="sep"></span>${plural(frames, "Bild", "Bilder")}</div></div>
    ${libSeg()}<span class="spacer"></span>${trashBtn()}<button class="btn ghost" data-open="${esc(S.archive_dir)}">${ic("folder")}Im Finder</button></div>
  <div class="content">${!S.rolls.length ? welcomeHtml() :
    `<div class="rolls">${S.rolls.map(r => r.sealed ? sealedHtml(r) : `
      <div class="roll" data-roll="${esc(r.id)}">
        <div class="cover" style="background-image:url('${esc(r.cover)}')">${rollDelBtn(r)}<div class="badges">
          ${r.picked ? `<span class="badge" title="ausgewählt">${ic("flag")}${r.picked}</span>` : ""}${r.rated ? `<span class="badge" title="bewertet">${starBadge}${r.rated}</span>` : ""}</div></div>
        <div class="name">${esc(r.title)}</div>
        <div class="sub">${r.place ? `<span>${esc(r.place)}</span><span class="sep"></span>` : ""}<span>${fmtDate(r.first_time)}</span><span class="sep"></span><span>${plural(r.frames, "Bild", "Bilder")}</span>${r.camera ? `<span class="sep"></span><span>${esc(r.camera)}</span>` : ""}</div>
      </div>`).join("")}</div>`}</div>`;
}
// Leere Bibliothek: Einstieg in drei Schritten (erster Start)
function welcomeHtml() {
  const n = S.catalog.filter(f => !f.custom && f.id !== "testfilm3").length;
  const step = (i, title, text) => `<li><span class="wnum">${i}</span><div><b>${title}</b><p>${text}</p></div></li>`;
  return `<div class="welcome">
    <h2>Willkommen im ${esc(S.marke || "Filmlabor")}</h2>
    <p class="lead">Hier werden deine digitalen RAW-Bilder entwickelt wie ein echter Film: mit Farben, Korn und Lichthof des Vorbilds.</p>
    <ol class="wsteps">
      ${step(1, "RAWs wählen", "Speicherkarte einstecken oder einen Ordner mit RAW-Dateien wählen (Sony, Fujifilm, Canon, Nikon, DNG …). Jeder Import wird ein eigener Film.")}
      ${step(2, "Film aussuchen", `${n} Filme: Farbnegativ, Dia, Kino und Schwarzweiß, jeder mit Beschreibung, wofür er gut ist.`)}
      ${step(3, "Umschlag öffnen", "Der Film kommt verschlossen aus dem Labor. Öffne den Umschlag und blättere Abzug für Abzug durch.")}
    </ol>
    <div class="wact"><button class="btn primary" data-view-go="import">${ic("import")}RAWs importieren</button>
      <button class="btn" data-view-go="bag">${ic("film")}Filme ansehen</button></div>
    <p class="note wcam">${ic("camera")}<span>Du hast eine Sony RX100 III? Das Labor macht sie zur Filmkamera: Filmtasche, 36 Bilder, keine Vorschau. Unter „Kamera-App“.</span></p>
  </div>`;
}
const trashBtn = () => S.trash && (S.trash.frames || (S.trash.rolls || []).length) ? `<button class="btn ghost" data-trash title="Gelöschte Bilder und Filme (30 Tage aufbewahrt)">${ic("trash")}Papierkorb (${S.trash.frames})</button>` : "";
// Neu aus dem Labor: noch verschlossener Fotoumschlag
const rollDelBtn = (r) => `<button class="rolldel" data-rolldel="${esc(r.id)}" title="Film löschen (in den Papierkorb des Labors)">${ic("trash")}</button>`;
function sealedHtml(r) {
  const f = filmById(r.film_id);
  const name = r.place || (r.roll_number != null ? `Film ${pad2(r.roll_number)}` : r.title);
  return `<div class="roll" data-roll="${esc(r.id)}">
    <div class="cover sealed" style="--band:${esc(f.can?.[0] || "#c9a24a")}">${rollDelBtn(r)}
      <div class="mflap"></div><span class="badge mnew">Neu aus dem Labor</span>
      <div class="mhead"><b>${esc((S.marke || "Filmlabor").toUpperCase())}</b><span>Fotoarbeiten</span></div><div class="mband"></div>
      <div class="mname hand">${esc(name)}</div>
      <div class="mfilm type">${esc(f.shortName || f.name)} · ${r.frames} Bilder</div>
      <div class="mcan">${canSvg(f, 96)}</div>
    </div>
    <div class="name">${esc(r.title)}</div>
    <div class="sub"><span>${fmtDate(r.first_time)}</span><span class="sep"></span><span>Umschlag noch zu</span></div>
  </div>`;
}
function showRoll(id) {
  const r = S.rolls.find(x => x.id === id);
  if (r && r.sealed) openEnvelope(id); else go("roll", id);
}

// ---------- Film ----------
async function openRoll(id, keep) {
  const r = await api("/api/roll?id=" + encodeURIComponent(id));
  if (r.ok === false) { toast(r.error, {err: true}); return go("library"); }
  R = r; view = "roll";
  if (!keep) { filter = "all"; cur = 0; sel.clear(); }
  const y = $("#main").scrollTop;
  renderSide(); render();
  $("#main").scrollTop = keep ? y : 0;
  if (!$("#loupe").hidden) renderLoupe();
}
function frames() {
  if (!R) return [];
  return R.frames.filter(f => filter === "all" || (filter === "picks" && f.flag === 1) ||
    (filter === "stars" && f.rating >= minStars) || (filter === "norej" && f.flag !== -1));
}
function counts() {
  return { all: R.frames.length, picks: R.frames.filter(f => f.flag === 1).length,
    stars: R.frames.filter(f => f.rating >= minStars).length, norej: R.frames.filter(f => f.flag !== -1).length };
}
function shortExposure(m) {
  if (!m) return "";
  const p = [];
  if (m.fnumber) p.push("f/" + (+m.fnumber.toFixed(1)));
  if (m.exposure_s) p.push(m.exposure_s >= 0.3 ? (+m.exposure_s.toFixed(1)) + "″" : "1/" + Math.round(1 / m.exposure_s));
  return p.join("  ");
}
function rollHtml() {
  const fs = frames(); cur = Math.min(cur, Math.max(0, fs.length - 1));
  const c = counts(); const m0 = R.frames[0]?.meta || {};
  const segBtn = (f, label) => `<button data-filter="${f}" class="${filter === f ? "on" : ""}">${label}<span class="n">${c[f]}</span></button>`;
  if (R.all) return `<div class="topbar"><div class="titles"><h1>Bibliothek</h1>
      <div class="meta">${plural(R.frames.length, "Bild", "Bilder")} aus ${plural(new Set(R.frames.map(f => f.roll)).size, "Film", "Filmen")}${R.sealed ? `<span class="sep"></span><span title="Bilder aus verschlossenen Umschlägen erscheinen erst nach dem Öffnen">${plural(R.sealed, "Umschlag", "Umschläge")} noch zu</span>` : ""}</div></div>
      ${libSeg()}<span class="spacer"></span>${trashBtn()}
      <button class="btn" data-compare ${fs.length ? "" : "disabled"} title="Das gewählte Bild mit anderen Filmen vergleichen (V)">${ic("compare")}Filme vergleichen</button>
      <div class="menuwrap"><button class="btn primary" data-share ${fs.length ? "" : "disabled"}>${ic("share")}<span>Weitergeben (${fs.length})</span></button></div>
    </div>
    <div class="content">${rollToolbar(segBtn)}
      ${fs.length ? gridHtml(fs) : emptyHtml("image", R.frames.length ? "Keine Bilder in dieser Auswahl" : "Noch keine Bilder", R.frames.length ? "Vergib Sterne oder behalte Bilder mit P, dann erscheinen sie hier." : "Entwickle einen Film und öffne seinen Umschlag, dann erscheinen die Bilder hier.")}
      ${selbarHtml()}
    </div>`;
  return `<div class="topbar">
      <button class="btn icon ghost" data-go="library" title="Zur Bibliothek">${ic("back")}</button>
      <div class="titles"><h1>${esc(R.title)}</h1>
        <div class="meta"><span>${esc(R.film_name)}</span><span class="sep"></span><span>${fmtDate(R.first_time)}</span>
          <span class="sep"></span><span>${plural(R.frames.length, "Bild", "Bilder")}</span>${R.camera ? `<span class="sep"></span><span>${esc(R.camera)}</span>` : ""}${m0.lens ? `<span class="sep"></span><span>${esc(m0.lens)}</span>` : ""}
          ${R.engine === "eigen" ? `<span class="sep"></span><span class="badge accent" title="Entwickelt mit der eigenen Simulation nach Datenblättern">Eigene Simulation</span>` : ""}
          <span class="sep"></span><span title="Stand der Abzüge">entwickelt ${fmtDate(R.developed_at)}, ${fmtTime(R.developed_at)}${R.revision > 1 ? ` (${R.revision}. Entwicklung)` : ""}${R.print_adjust ? `, Abzüge ${R.print_adjust > 0 ? "heller" : "dunkler"}` : ""}</span></div></div>
      <span class="spacer"></span>
      <button class="btn" data-envelope title="Abzug für Abzug durchblättern wie aus dem Fotoumschlag">${ic("envelope")}Durchblättern</button>
      <button class="btn" data-compare ${fs.length ? "" : "disabled"} title="Das gewählte Bild mit anderen Filmen vergleichen (V)">${ic("compare")}Filme vergleichen</button>
      <div class="menuwrap"><button class="btn icon" data-more title="Weitere Aktionen">${ic("more")}</button></div>
      <div class="menuwrap"><button class="btn primary" data-share ${fs.length ? "" : "disabled"}>${ic("share")}<span>Weitergeben (${fs.length})</span></button></div>
    </div>
    <div class="content">${rollToolbar(segBtn)}
      ${fs.length ? gridHtml(fs)
        : emptyHtml("image", "Keine Bilder in dieser Auswahl", "Vergib Sterne oder behalte Bilder mit P, dann erscheinen sie hier.")}
      ${selbarHtml()}
    </div>`;
}
function rollToolbar(segBtn) {
  return `<div class="toolbar">
        <div class="seg">${segBtn("all", "Alle")}${segBtn("picks", "Behalten")}${segBtn("stars", `ab ${minStars} ★`)}${segBtn("norej", "Ohne Aussortierte")}</div>
        <select id="minstars" title="Mindestbewertung für den Sterne-Filter">${[1, 2, 3, 4, 5].map(n => `<option value="${n}" ${n === minStars ? "selected" : ""}>ab ${n} Stern${n > 1 ? "en" : ""}</option>`).join("")}</select>
        <span class="spacer"></span>
        <span class="note">Größe</span><input type="range" id="cellsize" min="150" max="440" value="${parseInt(getComputedStyle(document.documentElement).getPropertyValue("--cell")) || 230}">
      </div>
      <div class="shortcuts"><span><kbd>←</kbd><kbd>→</kbd>blättern</span><span><kbd>1</kbd>–<kbd>5</kbd>Sterne</span><span><kbd>P</kbd>behalten</span><span><kbd>X</kbd>aussortieren</span><span><kbd>U</kbd>Markierung weg</span><span><kbd>↵</kbd>groß ansehen</span><span><kbd>C</kbd>beschneiden</span><span><kbd>⌘</kbd>-Klick mehrere auswählen</span><span><kbd>⌫</kbd>löschen</span><span><kbd>V</kbd>Filme vergleichen</span></div>`;
}
function cellHtml(f, i) {
  return `<div class="cell ${i === cur ? "cur" : ""} ${f.flag === -1 ? "rej" : ""} ${sel.has(keyOf(f)) ? "sel" : ""}" data-i="${i}" ${R.all ? `title="${esc(f.roll_title)} · Bild ${f.number}"` : ""}>
    <span class="tick" title="Auswählen (⌘-Klick)">${ic("check")}</span>
    <div class="marks">${f.flag === 1 ? `<span class="mark pick" title="Behalten">${ic("flag")}</span>` : f.flag === -1 ? `<span class="mark rej" title="Aussortiert">${ic("x")}</span>` : ""}${f.crop ? `<span class="mark crop" title="Zugeschnitten">${ic("crop")}</span>` : ""}</div>
    <div class="frame"><img loading="lazy" src="${esc(f.thumb)}" alt=""></div>
    <div class="foot"><span>${pad2(f.number)}</span>${f.rating ? stars(f.rating) : `<span>${esc(shortExposure(f.meta))}</span>`}</div></div>`;
}
function updateCell(i) {
  const f = frames()[i]; const el = $(`.cell[data-i="${i}"]`);
  if (el && f) { el.outerHTML = cellHtml(f, i); bindCells(); }
}
function updateCounts() {
  const c = counts();
  $$("[data-filter]").forEach(b => { const n = $(".n", b); if (n) n.textContent = c[b.dataset.filter]; });
  const sh = $("[data-share] span"); if (sh) sh.textContent = `Weitergeben (${frames().length})`;
  updateSel();
}
function setCur(i) {
  const fs = frames(); if (!fs.length) return;
  const old = cur; cur = Math.max(0, Math.min(fs.length - 1, i));
  $(`.cell[data-i="${old}"]`)?.classList.remove("cur");
  const el = $(`.cell[data-i="${cur}"]`);
  if (el) { el.classList.add("cur"); el.scrollIntoView({block: "nearest", behavior: "smooth"}); }
  if (!$("#loupe").hidden) renderLoupe();
}
// sofort anzeigen, im Hintergrund speichern
function rate(f, patch) {
  Object.assign(f, patch);
  api("/api/rate", {roll: rollOf(f), number: f.number, ...patch})
    .then(r => { if (!r.ok) toast(r.error || "Speichern ging nicht", {err: true}); })
    .catch(() => toast("Speichern ging nicht", {err: true}));
}
function applyKey(e) {
  const idx = cur; const f = frames()[idx]; if (!f) return false;
  const k = e.key.toLowerCase();
  if (k.length === 1 && k >= "0" && k <= "5") rate(f, {rating: +k});
  else if (k === "p") rate(f, {flag: f.flag === 1 ? 0 : 1});
  else if (k === "x") rate(f, {flag: f.flag === -1 ? 0 : -1});
  else if (k === "u") rate(f, {flag: 0});
  else return false;
  if (frames().indexOf(f) < 0) { render(); setCur(Math.min(idx, frames().length - 1)); }
  else { updateCell(idx); updateCounts(); }
  if (!$("#loupe").hidden) renderLoupe();
  return true;
}
const ADJUST = [[-0.67, "Deutlich dunkler"], [-0.33, "Etwas dunkler"], [0, "Normal"], [0.33, "Etwas heller"], [0.67, "Deutlich heller"]];
function redevelop() {
  const min = Math.max(1, Math.round(R.frames.length * 5 / 60));
  const curAdj = R.print_adjust || 0;
  let chosen = ADJUST.reduce((a, b) => Math.abs(b[0] - curAdj) < Math.abs(a[0] - curAdj) ? b : a)[0];
  const eigenOk = (S.eigen_films || []).includes(R.film_id);
  let engine = R.engine || "spektrafilm";
  const m = $("#modal");
  m.innerHTML = `<div class="box"><h2>„${esc(R.title)}“ neu entwickeln?</h2>
    <p>Das Labor entwickelt den Film noch einmal aus den gesicherten Negativen, mit dem aktuellen Stand.</p>
    <ul><li>Die bisherigen Abzüge werden <b>ersetzt</b>.</li><li>Sterne und Markierungen bleiben erhalten.</li>
    <li>Die Negative (RAWs) bleiben unverändert.</li></ul>
    <h3 class="mh3">Abzüge</h3>
    <div class="seg adj">${ADJUST.map(([v, l]) => `<button data-adj="${v}" class="${v === chosen ? "on" : ""}">${l}</button>`).join("")}</div>
    ${eigenOk ? `<h3 class="mh3">Simulation</h3>
    <div class="seg adj">${[["spektrafilm", "spektrafilm"], ["eigen", "Eigene (Datenblätter)"]].map(([v, l]) => `<button data-reng="${v}" class="${v === engine ? "on" : ""}">${l}</button>`).join("")}</div>` : ""}
    <p class="note" style="margin-top:8px">Wie ein Wunsch an das Labor: Der ganze Film wird heller oder dunkler abgezogen. Dauer etwa ${min} Min.</p>
    <div class="actions"><button class="btn" data-no>Abbrechen</button><button class="btn primary" data-yes>Neu entwickeln</button></div></div>`;
  m.hidden = false;
  const close = () => { m.hidden = true; document.removeEventListener("keydown", key, true); };
  const key = (e) => { if (e.key === "Escape") { e.stopPropagation(); close(); } };
  document.addEventListener("keydown", key, true);
  $$("[data-adj]", m).forEach(b => b.onclick = () => { chosen = +b.dataset.adj; $$("[data-adj]", m).forEach(x => x.classList.toggle("on", x === b)); });
  $$("[data-reng]", m).forEach(b => b.onclick = () => { engine = b.dataset.reng; $$("[data-reng]", m).forEach(x => x.classList.toggle("on", x === b)); });
  $("[data-no]", m).onclick = close;
  m.onclick = (e) => { if (e.target === m) close(); };
  $("[data-yes]", m).onclick = async () => {
    close();
    const r = await api("/api/redevelop", {roll: R.id, quality, print_adjust: chosen, engine: eigenOk ? engine : undefined});
    toast(r.ok ? "Wird neu entwickelt …" : r.error, {err: !r.ok}); refresh();
  };
}
function share(target) { return exportFrames(frames(), target); }

// ---------- Lupe ----------
function openLoupe(i, full) { cur = i; Z.key = null; const L = $("#loupe"); L.hidden = false; renderLoupe(); if (full) setFull(true); }
function closeLoupe() { if (CROP) { CROP = null; $("#loupe").classList.remove("cropping"); } setFull(false); $("#loupe").hidden = true; render(); setTimeout(() => setCur(cur), 0); }
// Vollbild: nur das Bild, schwarzer Hintergrund, ganzer Bildschirm
function setFull(on) {
  const L = $("#loupe");
  L.classList.toggle("full", on);
  try {
    if (on && !document.fullscreenElement) document.documentElement.requestFullscreen?.();
    if (!on && document.fullscreenElement) document.exitFullscreen?.();
  } catch (e) { /* Browser ohne Vollbild: nur die Ansicht */ }
  setTimeout(() => Z.refit && Z.refit(), 120);
}
document.addEventListener("fullscreenchange", () => { if (!document.fullscreenElement) $("#loupe").classList.remove("full"); });
function renderLoupe() {
  const fs = frames(); const f = fs[cur]; if (!f) return closeLoupe();
  const m = f.meta || {}; const L = $("#loupe");
  if (CROP) return;
  const row = (k, v) => v ? `<dt>${k}</dt><dd>${esc(v)}</dd>` : "";
  const title = R.all ? f.roll_title : R.title;
  L.innerHTML = `
    <div class="lbar"><button class="btn ghost" data-close>${ic("back")}${R.all ? "Alle Bilder" : "Raster"}</button><span class="title">${esc(title)}</span>
      <span class="pos">Bild ${f.number} · ${cur + 1} von ${fs.length}</span><span style="flex:1"></span>
      <span class="note"><kbd>F</kbd>Vollbild&nbsp;&nbsp;&nbsp;<kbd>Z</kbd>100 %&nbsp;&nbsp;&nbsp;<kbd>C</kbd>beschneiden&nbsp;&nbsp;&nbsp;<kbd>Esc</kbd>zurück</span>
      <button class="btn" data-crop title="Bild beschneiden (C)">${ic("crop")}Beschneiden</button>
      <button class="btn" data-full title="Vollbild (F)">${ic("expand")}Vollbild</button></div>
    <div class="stage"><img src="${esc(f.large)}" data-zoom alt="" draggable="false">
      <button class="navbtn" style="left:16px" data-step="-1">${ic("left")}</button><button class="navbtn" style="right:16px" data-step="1">${ic("right")}</button>
      ${zoomHudHtml()}</div>
    <div class="side">
      <div class="section"><h3>Bewertung</h3>
        <div class="rate">${[1, 2, 3, 4, 5].map(n => `<button data-star="${n}" class="${n <= f.rating ? "on" : ""}" title="${n} Stern${n > 1 ? "e" : ""}">${star(true)}</button>`).join("")}</div>
        <div class="flagrow"><button class="btn pick ${f.flag === 1 ? "on" : ""}" data-flag="1" title="Behalten (P)">${ic("flag")}Behalten</button>
          <button class="btn rej ${f.flag === -1 ? "on" : ""}" data-flag="-1" title="Aussortieren (X)">${ic("x")}Aussortieren</button></div></div>
      ${R.all ? `<div class="section"><h3>Film</h3><button class="btn" data-lroll style="width:100%;justify-content:center">${ic("film")}${esc(f.roll_title)}</button></div>` : ""}
      <div class="section"><h3>Aufnahme</h3><dl class="props">
        ${row("Film", f.film_name || R.film_name)}${row("Kamera", m.camera || f.camera || R.camera)}${row("Objektiv", m.lens)}
        ${row("Datum", m.date ? `${fmtDate(m.date)}, ${fmtTime(m.date)}` : fmtDate(f.time))}
        ${row("Belichtung", shortExposure(m))}${row("ISO", m.iso)}
        ${row("Korrektur", m.bias_ev ? (m.bias_ev > 0 ? "+" : "") + m.bias_ev.toFixed(1) + " EV" : "")}
        ${row("Brennweite", m.focal35 ? Math.round(m.focal35) + " mm (KB)" : m.focal ? m.focal + " mm" : "")}
        ${row("Blitz", m.flash ? "ja" : m.flash === false ? "nein" : "")}${row("Negativ", (f.raw || "").split("/").pop())}
        ${row("Zuschnitt", f.crop ? `${Math.round((f.crop[2] - f.crop[0]) * 100)} × ${Math.round((f.crop[3] - f.crop[1]) * 100)} % des Abzugs` : "")}</dl></div>
      <div class="section"><h3>Wie sähe es aus mit …</h3>
        <button class="btn" data-lcompare style="width:100%;justify-content:center">${ic("compare")}Mit anderen Filmen vergleichen</button>
        <p class="note" style="margin:8px 0 0">Dasselbe Negativ, entwickelt als anderer Film. Taste <kbd>V</kbd>.</p>
        ${f.raw && has("werkbank") ? `<button class="btn" data-lwerkbank style="width:100%;justify-content:center;margin-top:10px">${ic("flask")}In der Labor-Werkbank öffnen</button>
        <p class="note" style="margin:8px 0 0">Schritt für Schritt vom Licht bis zum Abzug, mit Filterkopf und Entwicklung. Taste <kbd>W</kbd>.</p>` : ""}</div>
      <button class="btn" data-finder>${ic("folder")}Im Finder zeigen</button>
      <button class="btn ghost danger" data-ldel style="margin-top:8px" title="In den Papierkorb des Labors (⌫)">${ic("trash")}Bild löschen</button>
    </div>
    <div class="strip">${fs.map((x, i) => `<img src="${esc(x.thumb)}" data-si="${i}" class="${i === cur ? "cur" : ""}" alt="">`).join("")}</div>`;
  $("[data-close]", L).onclick = closeLoupe;
  $("[data-full]", L).onclick = () => setFull(!L.classList.contains("full"));
  $$("[data-step]", L).forEach(b => b.onclick = () => setCur(cur + +b.dataset.step));
  $$("[data-si]", L).forEach(b => b.onclick = () => setCur(+b.dataset.si));
  $$("[data-star]", L).forEach(b => b.onclick = () => { const n = +b.dataset.star; rate(f, {rating: f.rating === n ? 0 : n}); renderLoupe(); });
  $$("[data-flag]", L).forEach(b => b.onclick = () => { const v = +b.dataset.flag; rate(f, {flag: f.flag === v ? 0 : v}); renderLoupe(); });
  zoomInit(L, f);
  $("[data-crop]", L).onclick = () => openCrop(f);
  $("[data-ldel]", L).onclick = () => deleteFrames([f]);
  const lr = $("[data-lroll]", L); if (lr) lr.onclick = () => inOwnRoll(f, () => {});
  $("[data-finder]", L).onclick = () => api("/api/open", {path: R.all ? S.archive_dir + "/" + f.roll : R.folder});
  $("[data-lcompare]", L).onclick = () => inOwnRoll(f, openCompare);
  const wb = $("[data-lwerkbank]", L); if (wb) wb.onclick = () => inOwnRoll(f, openWerkbank);
  $(".strip .cur", L)?.scrollIntoView({inline: "center", block: "nearest"});
  const n = fs[cur + 1]; if (n) { const im = new Image(); im.src = n.large; }
}
document.addEventListener("keydown", (e) => {
  if (e.target.matches("input, select, textarea") || !$("#modal").hidden) return;
  if (!$("#compare").hidden || !$("#envelope").hidden || !$("#werkbank").hidden) return;     // eigene Tasten dort
  if (CROP) return;
  const loupe = !$("#loupe").hidden;
  if (view !== "roll" && !loupe) return;
  const k = e.key;
  if ((e.metaKey || e.ctrlKey) && k.toLowerCase() === "a" && !loupe) { frames().forEach(f => sel.add(keyOf(f))); updateSel(); e.preventDefault(); return; }
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  if (k === "Escape" && !loupe && sel.size) { sel.clear(); updateSel(); return; }
  if (k === "Backspace" || k === "Delete") { const list = !loupe && sel.size ? selFrames() : [frames()[cur]].filter(Boolean); deleteFrames(list); e.preventDefault(); return; }
  if (k.toLowerCase() === "c") { const f = frames()[cur]; if (f) { if (!loupe) openLoupe(cur); openCrop(frames()[cur]); } e.preventDefault(); return; }
  if (loupe && (k === "+" || k === "=")) { Z.step && Z.step(1.5); return; }
  if (loupe && k === "-") { Z.step && Z.step(1 / 1.5); return; }
  if (k === "ArrowRight") { setCur(cur + 1); e.preventDefault(); }
  else if (k === "ArrowLeft") { setCur(cur - 1); e.preventDefault(); }
  else if (!loupe && (k === "ArrowDown" || k === "ArrowUp")) {
    const cells = $$(".cell"); if (!cells.length) return;
    const perRow = cells.filter(c => c.offsetTop === cells[0].offsetTop).length || 1;
    setCur(cur + (k === "ArrowDown" ? perRow : -perRow)); e.preventDefault();
  }
  else if (k === "Enter" || k.toLowerCase() === "e") { if (!loupe) openLoupe(cur); }
  else if (k.toLowerCase() === "f") { if (!loupe) openLoupe(cur, true); else setFull(!$("#loupe").classList.contains("full")); e.preventDefault(); }
  else if (k === "Escape") { if (loupe && $("#loupe").classList.contains("full")) setFull(false); else if (loupe) closeLoupe(); }
  else if (k.toLowerCase() === "g") { if (loupe) closeLoupe(); }
  else if (k.toLowerCase() === "v") { const f = frames()[cur]; if (f) inOwnRoll(f, openCompare); }
  else if (k.toLowerCase() === "z" && loupe) { const st = $("#loupe .stage"); if (st && Z.toggleAt) Z.toggleAt(st.clientWidth / 2, st.clientHeight / 2); }
  else if (applyKey(e)) e.preventDefault();
});

// ---------- Filmkamera-Karte ----------
function qualityHtml() {
  const q = (v, title, sub) => `<label class="radio"><input type="radio" name="q" value="${v}" ${quality === v ? "checked" : ""}><span><b>${title}</b><small>${sub}</small></span></label>`;
  const eng = S.settings?.engine || "spektrafilm";
  const e = (v, title, sub) => `<label class="radio"><input type="radio" name="eng" value="${v}" ${eng === v ? "checked" : ""}><span><b>${title}</b><small>${sub}</small></span></label>`;
  return `<div class="optrow"><span class="note flab2">Simulation</span>${e("spektrafilm", "spektrafilm", "Bewährt · Lizenz GPL / CC BY-SA")}${e("eigen", "Eigene (neu)", "Nach Datenblättern · ohne fremde Lizenz")}</div>
    ${eng === "spektrafilm" ? `<div class="optrow"><span class="note flab2">Qualität</span>${q("fast", "Standard", "Volle Auflösung · ca. 5 s pro Bild")}${q("full", "Vollsimulation", "6 MP · ca. 25 s pro Bild · Korn von spektrafilm")}</div>` : ""}
    ${customErrorsHtml()}`;
}
function customErrorsHtml() {
  // Eigene Filme (~/Pictures/Filmlabor/Eigene Filme), die wegen eines Fehlers nicht geladen wurden
  const errs = Object.entries(S.custom_errors || {});
  if (!errs.length) return "";
  return `<div class="optrow"><span class="note flab2">Eigene Filme</span><span class="note">${errs.map(([f, why]) =>
    `<b>${esc(f)}</b>: ${esc(why)}`).join("<br>")}</span></div>`;
}
function cardHtml() {
  const archived = (key) => S.rolls.find(r => r.key === key);
  return `<div class="topbar"><div class="titles"><h1>Karte entwickeln</h1>
      <div class="meta">${S.card ? `Karte „${esc(S.card.split("/").pop())}“ verbunden` : "Keine Karte der Filmkamera"}</div></div>
    <span class="spacer"></span>${S.card ? `<button class="btn" data-eject>${ic("eject")}Auswerfen</button>` : ""}</div>
  <div class="content">
    ${!S.card ? emptyHtml("card", "Keine Karte", "Steck die SD-Karte der Filmkamera in den Mac. Belichtete Filme erscheinen dann hier.") : `
    <p class="lead">Belichtete Filme der Filmkamera-App. Beim Entwickeln werden die RAWs ins Archiv kopiert, die Karte bleibt unverändert.</p>
    ${qualityHtml()}
    ${!S.card_rolls.length ? emptyHtml("film", "Noch kein belichteter Film", "Sobald du mit der Filmkamera fotografiert hast, erscheinen die Filme hier.") :
      `<div class="list">${S.card_rolls.slice().reverse().map(r => { const a = archived(r.key); return `
      <div class="item"><div class="nr">${pad2(r.number)}</div>
        <div><div class="name">${esc(r.film_name)}</div><div class="sub">${plural(r.frames, "Bild", "Bilder")} · ${fmtDate(r.first_time)} · ${r.raws === r.frames ? "RAW" : r.raws ? `${r.raws} von ${r.frames} als RAW` : "kein RAW"}</div></div>
        <div class="right">${r.queued ? `<span class="badge accent">Wird entwickelt</span>`
          : a && r.developed_frames < r.frames ? `<span class="badge accent">${r.frames - r.developed_frames} neue Bilder</span><button class="btn" data-roll="${esc(a.id)}">Ansehen</button><button class="btn primary" data-dev="${esc(r.key)}">Neue Bilder entwickeln</button>`
          : a ? `<span class="badge ok">${ic("check")}Entwickelt</span><button class="btn ghost" data-redev="${esc(r.key)}" title="Noch einmal von der Karte entwickeln, mit den Einstellungen oben">${ic("redo")}Neu entwickeln</button><button class="btn" data-roll="${esc(a.id)}">Ansehen</button>`
          : `<button class="btn primary" data-dev="${esc(r.key)}">Entwickeln</button>`}</div></div>`; }).join("")}</div>`}`}
  </div>`;
}

// Auswerfen dauert ein paar Sekunden (macOS schreibt erst alles zu Ende). Deshalb sofort Rückmeldung:
// Meldung mit Drehkreis, alle Auswerfen-Knöpfe gesperrt und mit „Wird ausgeworfen …“.
async function ejectCard(path) {
  if (ejectCard.laeuft) return;
  ejectCard.laeuft = true;
  toast("Karte wird ausgeworfen …", {busy: true});
  const knoepfe = $$("[data-eject], [data-ejectcard], [data-ejectsrc]").map(b => {
    const vorher = b.innerHTML;
    b.disabled = true; b.classList.add("ejecting");
    b.innerHTML = `<span class="spin"></span>${b.classList.contains("srceject") || b.classList.contains("linkbtn") ? "" : "Wird ausgeworfen …"}`;
    return [b, vorher];
  });
  let r;
  try { r = await api("/api/eject", {card: path}); } catch (e) { r = {ok: false, message: "Das Labor antwortet nicht."}; }
  ejectCard.laeuft = false;
  if (!r.ok) knoepfe.forEach(([b, vorher]) => { b.disabled = false; b.classList.remove("ejecting"); b.innerHTML = vorher; });
  toast(r.ok ? "Karte ausgeworfen. Du kannst sie jetzt herausnehmen." : "Auswerfen ging nicht: " + r.message, {err: !r.ok});
  if (r.ok) { bagSaved = false; if (imp.path && imp.path.startsWith(path.replace(/\/DCIM$/, "") + "/")) { imp.path = null; imp.scan = null; imp.sel.clear(); } }
  if (view === "import") loadSources();
  refresh();
}

// ---------- iCloud-Postfach (iPhone-Filmkamera) ----------
// Teile, die in der öffentlichen Version (Anlab) fehlen, meldet der Server unter S.features.
const has = (k) => !S || !S.features || S.features[k] !== false;
const pfOk = () => !!(S && S.postfach && S.postfach.ordner && !S.postfach.fehler);
const PF_BADGE = {"wird geladen": "", "wird entwickelt": "accent", "entwickelt": "ok", "fehler": "err"};
function postfachHtml() {
  const pf = S.postfach || {};
  const rollen = pf.rollen || [];
  const film = (id) => (S.catalog.find(f => f.id === id) || {}).name || id || "";
  return `<div class="topbar"><div class="titles"><h1>iCloud-Postfach</h1>
      <div class="meta">${pf.ordner ? esc(pf.ordner.replace(/^.*com~apple~CloudDocs/, "iCloud Drive")) : "nicht gefunden"}${pf.zeit ? `<span class="sep"></span>zuletzt nachgesehen ${esc(pf.zeit)}` : ""}</div></div>
    <span class="spacer"></span><button class="btn" data-pfcheck>${ic("redo")}Jetzt nachsehen</button></div>
  <div class="content">
    <p class="lead">Filme der iPhone-Filmkamera kommen über deine iCloud. Solange das Labor offen ist, sieht es jede Minute nach,
      entwickelt neue Filme und legt sie verschlossen in die Bibliothek. Den Filmkatalog für das iPhone legt es dort ebenfalls ab.</p>
    ${pf.fehler ? emptyHtml("phone", "Postfach nicht erreichbar", esc(pf.fehler))
      : !rollen.length ? emptyHtml("phone", "Kein Film unterwegs", "Sobald du am iPhone einen Film zurückspulst, erscheint er hier.")
      : `<div class="list">${rollen.map(r => `
      <div class="item"><div class="nr">${ic("film")}</div>
        <div><div class="name">${esc(film(r.film) || r.datei)}</div><div class="sub">${r.bilder ? plural(r.bilder, "Bild", "Bilder") + " · " : ""}${esc(r.datei)}${r.hinweis ? " · " + esc(r.hinweis) : ""}</div></div>
        <div class="right"><span class="badge ${PF_BADGE[r.zustand] || ""}">${r.zustand === "entwickelt" ? ic("check") : ""}${esc(r.zustand[0].toUpperCase() + r.zustand.slice(1))}</span></div></div>`).join("")}</div>`}
  </div>`;
}

// ---------- Filmtasche ----------
let bagFilter = {kind: "Alle", purpose: null, light: null};
const LEVEL = {2: "Ideal", 1: "Geht gut", 0: "Eher nicht"};

// Filmpatrone als Grafik: Farben ans Original angelehnt (Orientierung), aber ohne Herstellerlogo
// und ohne Herstellernamen auf der Dose; der Hersteller steht nur im Text daneben.
function canSvg(f, w = 220) {
  const [body, band, ink] = f.can || ["#888", "#444", "#fff"];
  const id = "c" + f.id;
  const iso = String(f.iso);
  const name = (f.shortName || f.name).toUpperCase();
  const fs = name.length > 12 ? 13 : name.length > 9 ? 15 : 17;
  return `<svg viewBox="0 0 240 120" width="${w}" style="display:block" aria-label="${esc(f.name)}">
    <defs>
      <linearGradient id="${id}s" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#fff" stop-opacity=".35"/><stop offset=".18" stop-color="#fff" stop-opacity=".08"/>
        <stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".45"/></linearGradient>
      <linearGradient id="${id}m" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#e9e9e9"/><stop offset=".25" stop-color="#9a9a9a"/><stop offset=".6" stop-color="#cfcfcf"/><stop offset="1" stop-color="#5a5a5a"/></linearGradient>
      <clipPath id="${id}c"><rect x="44" y="22" width="150" height="76" rx="3"/></clipPath>
    </defs>
    <path d="M196 34 h34 a4 4 0 0 1 4 4 v44 a4 4 0 0 1 -4 4 h-34 z" fill="#2b2622"/>
    <path d="M200 40 h28 v40 h-28 z" fill="#3a332c"/>
    ${[0, 1, 2, 3].map(i => `<rect x="${202 + i * 7}" y="36" width="4" height="3" rx="1" fill="#14110f"/><rect x="${202 + i * 7}" y="81" width="4" height="3" rx="1" fill="#14110f"/>`).join("")}
    <rect x="24" y="44" width="16" height="32" rx="3" fill="url(#${id}m)"/>
    <rect x="34" y="18" width="12" height="84" rx="4" fill="url(#${id}m)"/>
    <rect x="192" y="18" width="12" height="84" rx="4" fill="url(#${id}m)"/>
    <g clip-path="url(#${id}c)">
      <rect x="44" y="22" width="150" height="76" fill="${body}"/>
      <rect x="44" y="68" width="150" height="12" fill="${band}"/>
      <text x="54" y="${fs > 14 ? 52 : 50}" font-family="Barlow C, -apple-system, Helvetica" font-size="${fs}" font-weight="700" letter-spacing=".5" fill="${ink}">${esc(name)}</text>
      <text x="186" y="${fs > 14 ? 52 : 50}" text-anchor="end" font-family="Barlow C, -apple-system, Helvetica" font-size="26" font-weight="700" fill="${ink}">${iso}</text>
      <text x="54" y="77.5" font-family="-apple-system, Helvetica" font-size="7" font-weight="700" letter-spacing="1.2" fill="${body}">${f.kind === "Diafilm" ? "SLIDE · E-6" : f.kind === "Schwarzweiß" ? "BLACK & WHITE" : f.kind === "Kinofilm" ? "MOTION PICTURE · ECN-2" : "COLOR NEGATIVE · C-41"}</text>
      <text x="186" y="92" text-anchor="end" font-family="-apple-system, Helvetica" font-size="7" font-weight="600" fill="${ink}" opacity=".75">${f.exposures} EXP</text>
      <rect x="44" y="22" width="150" height="76" fill="url(#${id}s)"/>
    </g>
  </svg>`;
}

function bagCount(id) { return bagDraft?.counts[id] || 0; }
function initBag() {
  if (bagDraft) return;
  const counts = {}; (S.bag?.films || []).forEach(f => counts[f.film] = f.count);
  const d = new Date().toLocaleDateString("de-DE", {day: "2-digit", month: "2-digit"});
  bagDraft = {name: (S.bag?.name ? S.bag.name.replace(/\s*\(\d\d\.\d\d\.?\)$/, "") : I18N.t("Neue Filmtasche")) + ` (${d.replace(/\.?$/, ".")})`, counts};
}
function filmById(id) { return S.catalog.find(f => f.id === id) || {id, name: id, shortName: id, iso: "", kind: "", can: ["#666", "#333", "#fff"], exposures: 36}; }
function catalogFiltered(flt = bagFilter) {
  const q = (flt.q || "").trim().toLowerCase();
  const text = (f) => [f.name, f.shortName, f.manufacturer, f.tagline, f.description, ...(f.best || []), ...Object.values(f.traits || {})]
    .map(x => I18N.t(String(x || ""))).join(" ").toLowerCase();
  return S.catalog.filter(f => (flt.kind === "Alle" ? f.kind !== "Test" : f.kind === flt.kind) &&
    (!flt.purpose || (f.best || []).includes(flt.purpose)) &&
    (!flt.light || (f.light || {})[flt.light] === 2) &&
    (!q || q.split(/\s+/).every(w => text(f).includes(w))));
}
function bagHtml() {
  initBag();
  const cur = S.bag; const used = (id) => S.status?.entnommen?.[id] || 0;
  const entries = Object.entries(bagDraft.counts).filter(([, n]) => n > 0);
  const total = entries.reduce((a, [, n]) => a + n, 0);
  const shots = entries.reduce((a, [id, n]) => a + n * (filmById(id).exposures || 36), 0);
  const same = cur && bagDraft.name.trim() === cur.name;
  const kinds = ["Alle", ...S.kinds];
  const list = catalogFiltered();
  return `<div class="topbar"><div class="titles"><h1>Filmtasche packen</h1>
      <div class="meta">${S.catalog.filter(f => f.kind !== "Test").length} Filme im Katalog${cur ? `<span class="sep"></span>Auf der Karte: „${esc(cur.name)}“${S.status ? `, ${S.status.filmeUebrig} von ${S.status.filmeGesamt} übrig` : ""}` : ""}</div></div></div>
  <div class="bagwrap">
    <div class="catalog">
      <div class="toolbar">
        <div class="seg">${kinds.map(k => `<button data-kind="${esc(k)}" class="${bagFilter.kind === k ? "on" : ""}">${esc(k)}</button>`).join("")}</div>
      </div>
      <div class="chips"><span class="note flab">Licht</span>${S.lights.map(l => `<button class="chip lchip ${bagFilter.light === l ? "on" : ""}" data-light="${esc(l)}" title="Filme, die bei „${esc(l)}“ ideal sind">${ic(l)}${esc(l)}</button>`).join("")}</div>
      <div class="chips"><span class="note flab">Motiv</span>${S.purposes.map(p => `<button class="chip ${bagFilter.purpose === p ? "on" : ""}" data-purpose="${esc(p)}">${esc(p)}</button>`).join("")}</div>
      ${bagFilter.light || bagFilter.purpose ? `<div class="note" style="margin:-8px 0 14px">${list.length} ${list.length === 1 ? "Film passt" : "Filme passen"}${bagFilter.light ? ` · ideal bei „${esc(bagFilter.light)}“` : ""}${bagFilter.purpose ? ` · für ${esc(bagFilter.purpose)}` : ""} <button class="btn ghost" data-resetfilter style="height:22px;padding:0 8px;margin-left:6px">Filter zurücksetzen</button></div>` : ""}
      ${list.length ? `<div class="catgrid">${list.map(f => `
        <div class="fcard ${bagCount(f.id) ? "in" : ""}" draggable="true" data-film="${f.id}">
          <div class="can" data-detail="${f.id}">${canSvg(f)}</div>
          <div class="fbody">
            <div class="ftop"><b>${esc(f.name)}</b>${bagCount(f.id) ? `<span class="badge accent">${bagCount(f.id)}× in der Tasche</span>` : ""}</div>
            <div class="fmeta">${esc(f.kind)} · ISO ${f.iso} · ${f.exposures} Bilder</div>
            <p>${esc(f.tagline)}</p>
            <div class="lights">${S.lights.filter(l => (f.light || {})[l] === 2).map(l => `<span title="Ideal: ${esc(l)}">${ic(l)}</span>`).join("")}</div>
            <div class="tags">${(f.best || []).slice(0, 4).map(b => `<span>${esc(b)}</span>`).join("")}</div>
            <div class="factions"><button class="btn ghost" data-detail="${f.id}">Details</button><button class="btn" data-add="${f.id}">${ic("plus")}In die Tasche</button></div>
          </div></div>`).join("")}</div>` : emptyHtml("bag", "Kein Film passt", "Für diese Kombination gibt es keinen Film. Wähle einen anderen Zweck oder eine andere Filmart.")}
    </div>
    <aside class="bagpanel" id="bagdrop">
      <div class="bphead">${ic("bag")}<b>Deine Tasche</b><span class="note">${plural(total, "Film", "Filme")} · ${shots} Bilder</span></div>
      <input type="text" id="bagname" value="${esc(bagDraft.name)}" placeholder="Name, z. B. Lissabon">
      <div class="note ${same ? "warn" : ""}" id="bagnote" style="margin:6px 2px 12px">${same ? "Gleicher Name wie auf der Karte: verbrauchte Filme bleiben verbraucht." : "Neuer Name: die Tasche gilt als frisch gepackt."}</div>
      <div class="bagitems">${entries.length ? entries.map(([id, n]) => { const f = filmById(id); return `
        <div class="bagitem"><div class="mini">${canSvg(f, 74)}</div>
          <div class="bi"><b>${esc(f.shortName || f.name)}</b><span class="note">${same && used(id) ? `${used(id)} entnommen · ` : ""}${f.kind || ""}</span></div>
          <div class="stepper"><button data-bd="-1" data-id="${id}">−</button><span class="n">${n}</span><button data-bd="1" data-id="${id}">+</button></div></div>`; }).join("")
        : `<div class="dropzone">${ic("import")}<span>Filme hierher ziehen<br>oder „In die Tasche“ klicken</span></div>`}</div>
      ${bagSaved && S.card ? `<div class="savedbox">${ic("check")}<div><b>Die Tasche ist auf der Karte.</b><span>Wirf die Karte aus und steck sie in die Kamera. Sie übernimmt die Tasche beim nächsten Öffnen der Filmauswahl.</span></div></div>
        <button class="btn primary lg" style="width:100%;justify-content:center;margin-top:12px" data-ejectcard>${ic("eject")}Karte auswerfen</button>` : ""}
      <button class="btn ${bagSaved && S.card ? "" : "primary"} lg" style="width:100%;justify-content:center;margin-top:${bagSaved && S.card ? 8 : 14}px" data-savebag ${total && S.card ? "" : "disabled"}>${ic("card")}Auf die Karte schreiben</button>
      <div class="note" style="margin-top:8px;text-align:center">${S.card ? `Karte „${esc(S.card.split("/").pop())}“ ist verbunden.${bagSaved ? "" : ` <button class="linkbtn" data-ejectcard>Auswerfen</button>`}` : "Steck die Karte der Filmkamera ein, um die Tasche zu übertragen."}</div>
    </aside>
  </div>`;
}
function filmDetail(id, pick) {
  const f = filmById(id);
  const m = $("#modal");
  const n = bagCount(id);
  m.innerHTML = `<div class="box detail">
    <div class="dcan">${canSvg(f, 360)}</div>
    <div class="dhead"><div><h2>${esc(f.name)}</h2><div class="note">${esc(f.kind)} · ISO ${f.iso} · ${f.exposures} Bilder</div></div>
      <button class="btn icon ghost" data-x title="Schließen">${ic("x")}</button></div>
    <p class="dtag">${esc(f.tagline)}</p>
    <p>${esc(f.description)}</p>
    ${Object.keys(f.traits || {}).length ? `<dl class="props dprops">${Object.entries(f.traits).map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join("")}</dl>` : ""}
    ${f.light ? `<h3 class="mh3" style="margin-top:4px">Lichtsituationen</h3><div class="lgrid">${S.lights.map(l => { const v = f.light[l] ?? 0;
      return `<div class="lcell l${v}">${ic(l)}<span>${esc(l)}</span><b>${LEVEL[v]}</b></div>`; }).join("")}</div>` : ""}
    <div class="dcols">
      ${(f.best || []).length ? `<div><h3>Ideal für</h3><div class="tags">${f.best.map(b => `<span class="good">${esc(b)}</span>`).join("")}</div></div>` : ""}
      ${(f.avoid || []).length ? `<div><h3>Weniger geeignet</h3><div class="tags">${f.avoid.map(b => `<span class="bad">${esc(b)}</span>`).join("")}</div></div>` : ""}
    </div>
    ${f.tip ? `<div class="tipbox"><b>Tipp</b> ${esc(f.tip)}</div>` : ""}
    <div class="note" style="margin-top:12px">Im Labor: ${esc(f.lab)}</div>
    <div class="actions">${pick ? `<span style="margin-right:auto"></span><button class="btn" data-x>Zurück</button><button class="btn primary" data-addx="${f.id}">${ic("check")}Diesen Film nehmen</button>`
      : `<span class="note" style="margin-right:auto">${n ? `${n}× in der Tasche` : ""}</span>
      <button class="btn" data-x>Schließen</button><button class="btn primary" data-addx="${f.id}">${ic("plus")}In die Tasche</button>`}</div>
  </div>`;
  m.hidden = false;
  const close = () => { m.hidden = true; document.removeEventListener("keydown", key, true); if (pick) pick.back(); };
  const key = (e) => { if (e.key === "Escape") { e.stopPropagation(); close(); } };
  document.addEventListener("keydown", key, true);
  $$("[data-x]", m).forEach(b => b.onclick = close);
  m.onclick = (e) => { if (e.target === m) close(); };
  $("[data-addx]", m).onclick = () => {
    if (pick) { m.hidden = true; document.removeEventListener("keydown", key, true); pick.choose(id); }
    else { addToBag(id); close(); }
  };
}
function addToBag(id, n = 1) {
  initBag(); bagSaved = false;
  bagDraft.counts[id] = Math.max(0, Math.min(99, (bagDraft.counts[id] || 0) + n));
  if (n > 0) toast(`${filmById(id).name} ist in der Tasche.`);
  if (view === "bag") keepScroll(render);
}

// ---------- Import ----------
async function loadSources() { imp.sources = await api("/api/import/sources"); if (view === "import") render(); }
async function scanSource(path) {
  imp.path = path; imp.scan = null; imp.sel = new Set(); render();
  const s = await api("/api/import/scan?path=" + encodeURIComponent(path));
  imp.scan = s.ok === false ? null : s; if (s.ok === false) toast(s.error, {err: true});
  render();
  impLadenPruefen();          // falls noch geladen wird, etwa nach dem Neuladen der Seite
}
const impBilder = () => imp.scan ? imp.scan.days.flatMap(d => d.items) : [];
const impCloudBilder = () => impBilder().filter(i => i.cloud);
const impFooter = (it) => it.cloud ? `<span>${esc(it.name)}</span><span class="wolke">in der Cloud</span>` : `<span>${esc(it.name)}</span><span>${esc(it.summary)}</span>`;
const impBild = (it) => it.cloud ? `<div class="cloudbild">${ic("cloud")}</div>` : `<img loading="lazy" src="${esc(it.thumb)}" alt="">`;
// Nur neue Bilder zeigen: schon entwickelte ausblenden. Die Tage behalten ihre Nummer (data-day).
const impTage = () => !imp.scan ? [] : imp.scan.days.map((d, di) => ({...d, di, items: imp.nurNeu ? d.items.filter(i => !i.developed) : d.items}))
  .filter(d => d.items.length);
const impSichtbar = () => impTage().flatMap(d => d.items);
const impFilm = () => filmById(imp.film);
// Ausgewählte Bilder in Aufnahmereihenfolge (so werden sie auch auf Filme verteilt)
const impGewaehlt = () => impBilder().filter(i => imp.sel.has(i.path));
const impProFilm = () => impFilm().exposures || 36;
const impTeile = () => imp.aufteilen && imp.sel.size > impProFilm() ? Math.ceil(imp.sel.size / impProFilm()) : 1;

// Lichtwert (EV bei ISO 100) aus Blende, Zeit und ISO, vom Server je Bild berechnet.
// Der Median der Auswahl (sonst aller Bilder) schlägt eine Lichtsituation vor.
const LICHT_STUFEN = [[15.5, "Schnee & Strand"], [13.5, "Sonnig"], [11, "Bewölkt"], [8, "Dämmerung"], [5, "Innen & Kunstlicht"], [-99, "Nacht"]];
function impLicht() {
  const quelle = imp.sel.size ? impGewaehlt() : impSichtbar();
  const ev = quelle.map(i => i.ev).filter(v => typeof v === "number").sort((a, b) => a - b);
  if (!ev.length) return null;
  const med = ev.length % 2 ? ev[(ev.length - 1) / 2] : (ev[ev.length / 2 - 1] + ev[ev.length / 2]) / 2;
  const licht = LICHT_STUFEN.find(([ab]) => med >= ab)[1];
  return S.lights.includes(licht) ? {ev: med, licht, n: ev.length, auswahl: imp.sel.size > 0} : null;
}
function impSplitText() {
  const n = imp.sel.size, pro = impProFilm();
  if (n <= pro) return "";
  const teile = Math.ceil(n / pro);
  return `In ${teile} Filme zu je ${pro} Bildern aufteilen`;
}
function impZelle(path) { return $$("[data-ip]", $("#main")).find(el => el.dataset.ip === path); }

// Cloud-Bilder laden: Der Mac holt sie im Hintergrund, jede Zelle wird einzeln getauscht. Nichts wird neu aufgebaut.
async function impLaden(pfade) {
  const r = await api("/api/import/laden", {files: pfade});
  if (r.ok === false) return toast(r.error, {err: true});
  impLadenStand(r); impLadenPlanen();
}
async function impLadenPruefen() {
  clearTimeout(imp.ladenUhr);
  let r; try { r = await api("/api/import/laden"); } catch (e) { return; }
  impLadenStand(r);
  if (r.laeuft) impLadenPlanen();
}
function impLadenPlanen() { clearTimeout(imp.ladenUhr); imp.ladenUhr = setTimeout(impLadenPruefen, 1500); }
function impLadenStand(r) {
  imp.laden = r;
  if (!imp.scan) return;
  const items = new Map(impBilder().map(i => [i.path, i]));
  for (const neu of r.fertig) {
    const it = items.get(neu.path);
    if (!it || !it.cloud || neu.cloud) continue;
    Object.assign(it, {cloud: false, thumb: neu.thumb, summary: neu.summary, camera: neu.camera});
    const el = impZelle(neu.path);
    if (el) { $(".frame", el).innerHTML = impBild(it); $(".foot", el).innerHTML = impFooter(it); el.classList.remove("laedt"); }
  }
  for (const [pfad, grund] of Object.entries(r.fehler)) {
    const el = impZelle(pfad);
    if (el) { el.classList.remove("laedt"); el.title = "Nicht geladen: " + grund; }
  }
  impCloudLeiste();
}
// Die Leiste über den Bildern: wie viele liegen in der Cloud, und was gerade passiert.
function impCloudLeiste() {
  const b = $("#cloudleiste"); if (!b) return;
  const offen = impCloudBilder(), l = imp.laden, laeuft = !!(l && l.laeuft);
  const gewaehlt = offen.filter(i => imp.sel.has(i.path)).length;
  const fehler = l ? Object.keys(l.fehler).length : 0;
  b.hidden = !offen.length && !laeuft && !fehler;
  $(".text", b).textContent = laeuft ? `Aus der Cloud: ${l.fertig.length} von ${l.gesamt} geladen`
    : offen.length ? `${plural(offen.length, "Bild liegt", "Bilder liegen")} noch in der Cloud` : "";
  const hinweis = $(".hinweis", b);
  hinweis.textContent = fehler ? `${plural(fehler, "Bild", "Bilder")} nicht geladen. Bist du online?`
    : laeuft ? "Du kannst währenddessen schon auswählen." : "Laden musst du sie nur für die Vorschau. Beim Entwickeln holt das Labor sie von selbst.";
  $(".balken", b).hidden = !laeuft;
  $(".balken i", b).style.width = laeuft && l.gesamt ? `${Math.round(100 * l.fertig.length / l.gesamt)}%` : "0";
  $("[data-cloudalle]", b).hidden = laeuft || !offen.length;
  const ausw = $("[data-cloudausw]", b); ausw.hidden = laeuft || !gewaehlt; ausw.textContent = `Auswahl laden (${gewaehlt})`;
  $("[data-cloudstopp]", b).hidden = !laeuft;
  if (laeuft) {
    const wartend = new Set(l.offen);
    $$("[data-ip]", $("#main")).forEach(el => el.classList.toggle("laedt", wartend.has(el.dataset.ip)));
  } else {
    $$("[data-ip].laedt", $("#main")).forEach(el => el.classList.remove("laedt"));
  }
}
function impFilmKnopf() {
  const f = impFilm();
  return `<button class="filmwahl" data-pickfilm title="Film wählen: alle Filme mit Infos und Filtern"><span class="mini">${canSvg(f, 58)}</span>
    <span class="fw"><b>${esc(f.name)}</b><small>${esc(f.tagline || f.kind || "")}</small></span><span class="fwchange">Ändern</span></button>`;
}
function importHtml() {
  const all = imp.scan ? imp.scan.days.flatMap(d => d.items) : [];
  const srcs = imp.sources.filter(s => !s.filmkamera);
  const fertig = all.filter(i => i.developed).length, neu = all.length - fertig;
  return `<div class="topbar"><div class="titles"><h1>RAWs importieren</h1><div class="meta">Bilder anderer Kameras, z. B. Sony Alpha 7C, wie einen Film entwickeln</div></div></div>
  <div class="content">
    <div class="sources">${srcs.map(s => `<div class="source ${imp.path === s.path ? "on" : ""}" data-src="${esc(s.path)}">${ic(s.kind === "karte" ? "card" : "folder")}<div><b>${esc(s.name)}</b><small>${s.kind === "karte" ? "Speicherkarte" : esc(s.path)}</small></div>${s.kind === "karte" ? `<button class="srceject" data-ejectsrc="${esc(s.path)}" title="Karte auswerfen">${ic("eject")}</button>` : ""}</div>`).join("")}
      <div class="source" data-choose>${ic("plus")}<div><b>Ordner wählen …</b><small>Ordner mit RAW-Dateien</small></div></div></div>
    ${qualityHtml()}
    <div id="cloudleiste" class="cloudleiste" hidden>${ic("cloud")}<div class="wort"><b class="text"></b><span class="hinweis"></span><div class="balken" hidden><i></i></div></div>
      <button class="btn" data-cloudausw hidden></button><button class="btn" data-cloudalle hidden>Alle laden</button><button class="btn ghost" data-cloudstopp hidden>Anhalten</button></div>
    ${!imp.path ? emptyHtml("import", "Quelle wählen", "Speicherkarte der Kamera einstecken oder einen Ordner mit RAW-Bildern wählen. Jeder Import wird ein eigener Film in der Bibliothek.") :
      !imp.scan ? `<div class="empty"><p>Lese Bilder …</p></div>` :
      !imp.scan.count ? emptyHtml("image", "Keine RAW-Dateien", "In diesem Ordner liegen keine RAW-Bilder.") :
      `<div class="toolbar imptools"><span class="note">${plural(all.length, "Bild", "Bilder")}${fertig ? ` · ${fertig} schon entwickelt` : ""}</span><span class="spacer"></span>
        ${fertig ? `<button class="btn ghost" data-nurneu>${imp.nurNeu ? "Alle zeigen" : "Entwickelte ausblenden"}</button>` : ""}
        ${neu ? `<button class="btn" data-neuwaehlen>${fertig ? `Alle neuen wählen (${neu})` : `Alle wählen (${neu})`}</button>` : ""}</div>
      ${!impTage().length ? emptyHtml("check", "Alles entwickelt", "Alle Bilder in diesem Ordner sind schon als Film entwickelt.") : ""}` +
      impTage().map(({di, ...d}) => `<div class="day"><div class="dayhead"><b>${fmtDate(d.day)}</b><span>${plural(d.items.length, "Bild", "Bilder")}</span>
        <button class="btn ghost" data-day="${di}">${d.items.every(i => imp.sel.has(i.path)) ? "Auswahl aufheben" : "Alle wählen"}</button></div>
        <div class="grid" style="--cell:180px">${d.items.map(it => `<div class="cell icell ${imp.sel.has(it.path) ? "sel" : ""}" data-ip="${esc(it.path)}">
          ${it.developed ? `<span class="done badge ok">${ic("check")}entwickelt</span>` : ""}<span class="tick">${ic("check")}</span>
          <div class="frame">${impBild(it)}</div>
          <div class="foot">${impFooter(it)}</div></div>`).join("")}</div></div>`).join("")}
    ${imp.scan && imp.scan.count ? `<div class="actionbar"><span class="count">${imp.sel.size} von ${all.length} gewählt</span>
      ${impFilmKnopf()}
      <input type="text" id="imptitle" placeholder="Titel (optional), z. B. Lissabon" value="${esc(imp.title)}">
      <label class="split" id="impsplit" ${impSplitText() ? "" : "hidden"} title="Ein echter Film hat nur ${impProFilm()} Bilder. Aufgeteilt wird nach Aufnahmezeit."><input type="checkbox" ${imp.aufteilen ? "checked" : ""}><span>${esc(impSplitText())}</span></label>
      <span style="flex:1"></span>
      <button class="btn ghost" data-selnone ${imp.sel.size ? "" : "hidden"}>Auswahl leeren</button>
      <button class="btn primary" data-impdev ${imp.sel.size ? "" : "disabled"}>Als Film entwickeln</button></div>` : ""}
  </div>`;
}
// Auswahl ändern, ohne die Seite neu aufzubauen: Sonst werden bei jedem Klick alle Vorschauen neu gesetzt, und es flackert.
function impAuswahlZeigen() {
  const m = $("#main");
  $$("[data-ip]", m).forEach(el => el.classList.toggle("sel", imp.sel.has(el.dataset.ip)));
  $$("[data-day]", m).forEach(el => {
    const alle = impTagBilder(+el.dataset.day).every(i => imp.sel.has(i.path));
    el.textContent = alle ? "Auswahl aufheben" : "Alle wählen";
  });
  const zahl = imp.scan ? imp.scan.days.reduce((n, d) => n + d.items.length, 0) : 0;
  const z = $(".actionbar .count", m); if (z) z.textContent = `${imp.sel.size} von ${zahl} gewählt`;
  const leeren = $("[data-selnone]", m); if (leeren) leeren.hidden = !imp.sel.size;
  const los = $("[data-impdev]", m); if (los) los.disabled = !imp.sel.size;
  const sp = $("#impsplit", m); if (sp) { const t = impSplitText(); sp.hidden = !t; $("span", sp).textContent = t; }
  impCloudLeiste();
}
const impTagBilder = (di) => (impTage().find(d => d.di === di) || {items: []}).items;

async function impEntwickeln() {
  const bilder = impGewaehlt(), f = impFilm(), teile = impTeile(), pro = impProFilm();
  const cloud = bilder.some(i => i.cloud);
  // Ohne Titel: wie das Labor ihn sonst bildet (Kamera – Film), damit die Teile zusammen erkennbar sind
  const basis = imp.title.trim() || `${(bilder.find(i => i.camera) || {}).camera || "Kamera"} – ${f.name}`;
  for (let k = 0; k < teile; k++) {
    const stueck = teile > 1 ? bilder.slice(k * pro, (k + 1) * pro) : bilder;
    // Der Titel wird gespeichert und steht auf dem Kontaktabzug, deshalb gleich in der Sprache der Oberfläche
    const title = teile > 1 ? `${basis} · ${I18N.lang === "en" ? `Roll ${k + 1} of ${teile}` : `Film ${k + 1} von ${teile}`}` : imp.title;
    const r = await api("/api/import/develop", {files: stueck.map(i => i.path), film: imp.film, title, quality});
    if (r.ok === false) { toast(r.error, {err: true}); refresh(); return; }
  }
  toast(`${plural(bilder.length, "Bild wird", "Bilder werden")} als ${f.name} entwickelt${teile > 1 ? `, aufgeteilt in ${teile} Filme` : ""}.${cloud ? " Cloud-Bilder werden dabei geladen." : ""} Fortschritt links unter „Aktivität“.`);
  imp.sel.clear(); impAuswahlZeigen(); refresh();
}

// Filmwahl beim Import: der ganze Katalog mit Infos und Filtern, wie in der Filmtasche
let wahlFilter = {kind: "Alle", purpose: null, light: null, q: ""};
function filmWahl() {
  const m = $("#modal");
  const licht = impLicht();
  const wahlKarte = (f) => {
    const lv = licht ? (f.light || {})[licht.licht] : undefined;
    const tr = Object.entries(f.traits || {}).slice(0, 3);
    return `<div class="fcard pick ${f.id === imp.film ? "in" : ""}" data-pick="${f.id}">
      <div class="can">${canSvg(f)}</div>
      <div class="fbody">
        <div class="ftop"><b>${esc(f.name)}</b>${f.id === imp.film ? `<span class="badge accent">${ic("check")}Gewählt</span>` : ""}</div>
        <div class="fmeta">${esc(f.kind)} · ISO ${f.iso} · ${f.exposures} Bilder</div>
        <p>${esc(f.tagline || "")}</p>
        ${tr.length ? `<dl class="ftraits">${tr.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join("")}</dl>` : ""}
        ${lv !== undefined ? `<div class="lichtfit l${lv}">${ic(licht.licht)}<span>Bei „${esc(licht.licht)}“: <b>${LEVEL[lv]}</b></span></div>` : ""}
        <div class="lights">${S.lights.filter(l => (f.light || {})[l] === 2).map(l => `<span title="Ideal: ${esc(l)}">${ic(l)}</span>`).join("")}</div>
        <div class="tags">${(f.best || []).slice(0, 4).map(b => `<span>${esc(b)}</span>`).join("")}</div>
        <div class="factions"><button class="btn ghost" data-pdetail="${f.id}">Details</button><button class="btn primary" data-pick="${f.id}">Diesen Film nehmen</button></div>
      </div></div>`;
  };
  const gitter = () => {
    const list = catalogFiltered(wahlFilter), flt = wahlFilter.light || wahlFilter.purpose || wahlFilter.q;
    return `${flt ? `<div class="note" style="margin:0 0 12px">${list.length} ${list.length === 1 ? "Film passt" : "Filme passen"}${wahlFilter.light ? ` · ideal bei „${esc(wahlFilter.light)}“` : ""}${wahlFilter.purpose ? ` · für ${esc(wahlFilter.purpose)}` : ""}
        <button class="btn ghost" data-wreset style="height:22px;padding:0 8px;margin-left:6px">Filter zurücksetzen</button></div>` : ""}
      ${list.length ? `<div class="catgrid">${list.map(wahlKarte).join("")}</div>` : emptyHtml("film", "Kein Film passt", "Für diese Kombination gibt es keinen Film. Lockere einen Filter.")}`;
  };
  const kopf = () => `<div class="pkhead"><div><h2>Film wählen</h2><div class="note">Alle Filme mit ihren Eigenschaften. Klick auf „Details“ zeigt alles über einen Film.</div></div>
      <button class="btn icon ghost" data-x title="Schließen">${ic("x")}</button></div>
    ${licht ? `<div class="tipbox lichttip">${ic(licht.licht)}<span>${licht.auswahl ? "Deine Auswahl hat" : "Deine Bilder haben"} einen Lichtwert um ${String(Math.round(licht.ev))}. Das ist typisch für <b>${esc(licht.licht)}</b>.</span>
      ${wahlFilter.light === licht.licht ? "" : `<button class="btn" data-wlicht="${esc(licht.licht)}">Passende Filme zeigen</button>`}</div>` : ""}
    <div class="pkfilter">
      <div class="toolbar"><div class="seg">${["Alle", ...S.kinds].map(k => `<button data-wkind="${esc(k)}" class="${wahlFilter.kind === k ? "on" : ""}">${esc(k)}</button>`).join("")}</div>
        <input type="search" id="wsuche" placeholder="Suchen, z. B. warm, Korn, Porträt" value="${esc(wahlFilter.q)}"></div>
      <div class="chips"><span class="note flab">Licht</span>${S.lights.map(l => `<button class="chip lchip ${wahlFilter.light === l ? "on" : ""}" data-wlight="${esc(l)}" title="Filme, die bei „${esc(l)}“ ideal sind">${ic(l)}${esc(l)}</button>`).join("")}</div>
      <div class="chips"><span class="note flab">Motiv</span>${S.purposes.map(p => `<button class="chip ${wahlFilter.purpose === p ? "on" : ""}" data-wpurpose="${esc(p)}">${esc(p)}</button>`).join("")}</div>
    </div>`;
  m.innerHTML = `<div class="box picker"><div class="pktop">${kopf()}</div><div class="pkgrid">${gitter()}</div></div>`;
  m.hidden = false;
  const close = () => { m.hidden = true; document.removeEventListener("keydown", key, true); };
  const key = (e) => { if (e.key === "Escape") { e.stopPropagation(); close(); } };
  document.addEventListener("keydown", key, true);
  const choose = (id) => {
    close(); imp.film = id; merke("impFilm", id);
    const ab = $(".actionbar [data-pickfilm]"); if (ab) { ab.outerHTML = impFilmKnopf(); $(".actionbar [data-pickfilm]").onclick = filmWahl; }
    const sp = $("#impsplit"); if (sp) { const t = impSplitText(); sp.hidden = !t; $("span", sp).textContent = t; sp.title = `Ein echter Film hat nur ${impProFilm()} Bilder. Aufgeteilt wird nach Aufnahmezeit.`; }
    toast(`Film: ${filmById(id).name}`);
  };
  const neu = (nurGitter) => {
    const g = $(".pkgrid", m), y = g.scrollTop;
    if (!nurGitter) { $(".pktop", m).innerHTML = kopf(); bindKopf(); }
    g.innerHTML = gitter(); g.scrollTop = nurGitter ? y : 0; bindGitter();
  };
  const bindKopf = () => {
    $$("[data-x]", m).forEach(b => b.onclick = close);
    $$("[data-wkind]", m).forEach(b => b.onclick = () => { wahlFilter.kind = b.dataset.wkind; neu(); });
    $$("[data-wlight]", m).forEach(b => b.onclick = () => { wahlFilter.light = wahlFilter.light === b.dataset.wlight ? null : b.dataset.wlight; neu(); });
    $$("[data-wpurpose]", m).forEach(b => b.onclick = () => { wahlFilter.purpose = wahlFilter.purpose === b.dataset.wpurpose ? null : b.dataset.wpurpose; neu(); });
    const wl = $("[data-wlicht]", m); if (wl) wl.onclick = () => { wahlFilter.light = wl.dataset.wlicht; neu(); };
    const su = $("#wsuche", m); if (su) su.oninput = () => { wahlFilter.q = su.value; neu(true); };
  };
  const bindGitter = () => {
    const wr = $("[data-wreset]", m); if (wr) wr.onclick = () => { wahlFilter = {kind: wahlFilter.kind, purpose: null, light: null, q: ""}; neu(); };
    $$("[data-pick]", m).forEach(el => el.onclick = (e) => { e.stopPropagation(); choose(el.dataset.pick); });
    $$("[data-pdetail]", m).forEach(b => b.onclick = (e) => {
      e.stopPropagation(); document.removeEventListener("keydown", key, true);
      filmDetail(b.dataset.pdetail, {choose, back: filmWahl});
    });
  };
  bindKopf(); bindGitter();
  m.onclick = (e) => { if (e.target === m) close(); };
  const aktiv = $(".fcard.in", m); if (aktiv && !wahlFilter.light && !wahlFilter.purpose && !wahlFilter.q) aktiv.scrollIntoView({block: "center"});
}

// ---------- Ereignisse ----------
function keepScroll(fn) { const y = $("#main").scrollTop; fn(); $("#main").scrollTop = y; }
function bind() {
  const m = $("#main");
  $$("[data-roll]", m).forEach(el => el.onclick = () => showRoll(el.dataset.roll));
  $$("[data-rolldel]", m).forEach(b => b.onclick = (e) => { e.stopPropagation(); deleteRolls([b.dataset.rolldel]); });
  const env = $("[data-envelope]", m); if (env) env.onclick = () => openEnvelope(R.id);
  const cmp = $("[data-compare]", m); if (cmp) cmp.onclick = () => { const f = frames()[cur]; if (f) inOwnRoll(f, openCompare); };
  $$("[data-libmode]", m).forEach(el => el.onclick = () => setLibMode(el.dataset.libmode));
  $$("[data-view-go]", m).forEach(el => el.onclick = () => go(el.dataset.viewGo));
  const tr = $("[data-trash]", m); if (tr) tr.onclick = trashDialog;
  if (view === "roll") bindSel(m);
  if (view === "camapp") bindCam(m);
  const pfc = $("[data-pfcheck]", m); if (pfc) pfc.onclick = async () => {
    pfc.disabled = true; const r = await api("/api/postfach", {}); pfc.disabled = false;
    if (r.ok === false) toast(r.error, {err: true}); else refresh();
  };
  $$("[data-go]", m).forEach(el => el.onclick = () => go(el.dataset.go));
  $$("[data-open]", m).forEach(el => el.onclick = () => api("/api/open", {path: el.dataset.open}));
  // Film
  $$("[data-filter]", m).forEach(el => el.onclick = () => { filter = el.dataset.filter; cur = 0; render(); });
  const ms = $("#minstars"); if (ms) ms.onchange = () => { minStars = +ms.value; if (filter === "stars") cur = 0; render(); };
  const cs = $("#cellsize"); if (cs) cs.oninput = () => document.documentElement.style.setProperty("--cell", cs.value + "px");
  const more = $("[data-more]", m); if (more) more.onclick = (e) => { e.stopPropagation(); openMenu(more, [
    {icon: "sheet", label: "Kontaktabzug ansehen", run: () => window.open(R.contact, "_blank")},
    {icon: "folder", label: "Im Finder zeigen", run: () => api("/api/open", {path: R.folder})},
    {icon: "envelope", label: "Fotoumschlag ansehen", sub: "Umschlag, Abzüge, Negative und Notizen", run: () => openEnvelope(R.id)},
    "-",
    {icon: "redo", label: "Neu entwickeln …", sub: "Mit dem aktuellen Labor-Stand, ersetzt die Abzüge", run: redevelop},
    "-",
    {icon: "trash", label: "Film löschen …", sub: "In den Papierkorb des Labors, 30 Tage wiederherstellbar", run: () => deleteRolls([R.id])},
  ]); };
  const sh = $("[data-share]", m); if (sh) sh.onclick = (e) => { e.stopPropagation(); const n = frames().length; openMenu(sh, [
    {icon: "photos", label: `In die Fotos-App (${n})`, sub: R.all ? "Ein Album je Film, 5 Sterne = Favorit" : `Album „${S.marke || "Filmlabor"} · ${R.title}“, 5 Sterne = Favorit`, run: () => share("photos")},
    {icon: "folder", label: `In einen Ordner kopieren (${n})`, sub: `Bilder › ${S.archive_name || "Filmlabor"} › ${S.auswahl_name || "Auswahl"}, mit Sternen`, run: () => share("folder")},
  ]); };
  bindCells();
  // Karte
  $$("input[name=q]", m).forEach(i => i.onchange = () => quality = i.value);
  $$("input[name=eng]", m).forEach(i => i.onchange = async () => {
    const r = await api("/api/settings", {engine: i.value});
    if (r.ok) { S.settings = r.settings; toast(i.value === "eigen" ? "Neue Filme werden mit der eigenen Simulation entwickelt." : "Neue Filme werden mit spektrafilm entwickelt."); keepScroll(render); }
  });
  $$("[data-redev]", m).forEach(el => el.onclick = async () => {
    const cr = S.card_rolls.find(x => x.key === el.dataset.redev), a = S.rolls.find(x => x.key === el.dataset.redev);
    const ok = await confirmDialog({title: `„${a ? a.title : cr.film_name}“ neu entwickeln?`,
      body: `<p>Das Labor entwickelt den Film noch einmal von der Karte, mit der Simulation und Qualität, die oben gewählt sind. Die neuen Abzüge ersetzen die bisherigen.</p>
        <p class="note">Sterne, Markierungen und Umschlag bleiben. Der bisherige Stand bleibt als Sicherung im Filmordner. Im Labor gelöschte Bilder kommen nicht zurück.</p>`,
      ok: "Neu entwickeln"});
    if (!ok) return;
    el.disabled = true; const r = await api("/api/develop", {card: S.card, key: el.dataset.redev, quality});
    if (!r.ok) toast(r.error, {err: true}); else toast("Wird entwickelt … Fortschritt links unter „Aktivität“."); refresh();
  });
  $$("[data-dev]", m).forEach(el => el.onclick = async () => {
    el.disabled = true; const r = await api("/api/develop", {card: S.card, key: el.dataset.dev, quality});
    if (!r.ok) toast(r.error, {err: true}); else toast("Wird entwickelt … Fortschritt links unter „Aktivität“."); refresh();
  });
  const ej = $("[data-eject]", m); if (ej) ej.onclick = () => ejectCard(S.card);
  $$("[data-ejectcard]", m).forEach(b => b.onclick = () => ejectCard(S.card));
  // Filmtasche
  $$("[data-kind]", m).forEach(b => b.onclick = () => { bagFilter.kind = b.dataset.kind; keepScroll(render); });
  $$("[data-purpose]", m).forEach(b => b.onclick = () => { bagFilter.purpose = bagFilter.purpose === b.dataset.purpose ? null : b.dataset.purpose; keepScroll(render); });
  $$("[data-light]", m).forEach(b => b.onclick = () => { bagFilter.light = bagFilter.light === b.dataset.light ? null : b.dataset.light; keepScroll(render); });
  const rf = $("[data-resetfilter]", m); if (rf) rf.onclick = () => { bagFilter.light = null; bagFilter.purpose = null; keepScroll(render); };
  $$("[data-detail]", m).forEach(b => b.onclick = (e) => { e.stopPropagation(); filmDetail(b.dataset.detail); });
  $$("[data-add]", m).forEach(b => b.onclick = (e) => { e.stopPropagation(); addToBag(b.dataset.add); });
  $$("[data-bd]", m).forEach(b => b.onclick = () => addToBag(b.dataset.id, +b.dataset.bd));
  $$(".fcard[draggable]", m).forEach(c => c.ondragstart = (e) => { e.dataTransfer.setData("text/plain", c.dataset.film); e.dataTransfer.effectAllowed = "copy"; c.classList.add("dragging"); });
  $$(".fcard[draggable]", m).forEach(c => c.ondragend = () => c.classList.remove("dragging"));
  const drop = $("#bagdrop");
  if (drop) {
    drop.ondragover = (e) => { e.preventDefault(); drop.classList.add("over"); };
    drop.ondragleave = (e) => { if (!drop.contains(e.relatedTarget)) drop.classList.remove("over"); };
    drop.ondrop = (e) => { e.preventDefault(); drop.classList.remove("over"); const id = e.dataTransfer.getData("text/plain"); if (id) addToBag(id); };
  }
  const bn = $("#bagname"); if (bn) bn.oninput = () => { bagDraft.name = bn.value; bagSaved = false; const same = S.bag && bn.value.trim() === S.bag.name;
    const note = $("#bagnote"); note.className = "note" + (same ? " warn" : ""); note.textContent = same ? "Gleicher Name wie auf der Karte: verbrauchte Filme bleiben verbraucht." : "Neuer Name: die Tasche gilt als frisch gepackt."; };
  const sb = $("[data-savebag]", m); if (sb) sb.onclick = async () => {
    const films = Object.entries(bagDraft.counts).filter(([, n]) => n > 0).map(([film, count]) => ({film, count}));
    const r = await api("/api/bag", {card: S.card, name: bagDraft.name, films});
    if (r.ok) toast("Filmtasche ist auf der Karte.", {action: "Karte auswerfen", onAction: () => ejectCard(S.card)});
    else toast(r.error, {err: true});
    if (r.ok) { bagDraft = null; bagSaved = true; lastSig = ""; refresh(); }
  };
  // Import
  $$("[data-src]", m).forEach(el => el.onclick = () => scanSource(el.dataset.src));
  $$("[data-ejectsrc]", m).forEach(b => b.onclick = (e) => { e.stopPropagation(); ejectCard(b.dataset.ejectsrc); });
  const nn = $("[data-nurneu]", m); if (nn) nn.onclick = () => {
    imp.nurNeu = !imp.nurNeu;
    if (imp.nurNeu) impBilder().filter(i => i.developed).forEach(i => imp.sel.delete(i.path));
    keepScroll(render);
  };
  const nw = $("[data-neuwaehlen]", m); if (nw) nw.onclick = () => { impBilder().filter(i => !i.developed).forEach(i => imp.sel.add(i.path)); impAuswahlZeigen(); };
  const pf = $("[data-pickfilm]", m); if (pf) pf.onclick = filmWahl;
  const spl = $("#impsplit input", m); if (spl) spl.onchange = () => { imp.aufteilen = spl.checked; merke("impAufteilen", imp.aufteilen); };
  const ch = $("[data-choose]", m); if (ch) ch.onclick = async () => { const r = await api("/api/import/choose", {}); if (r.path) { await loadSources(); scanSource(r.path); } };
  $$("[data-ip]", m).forEach(el => el.onclick = (e) => {
    const all = impSichtbar().map(i => i.path); const p = el.dataset.ip;
    if (e.shiftKey && imp.last) { const [a, b] = [all.indexOf(imp.last), all.indexOf(p)].sort((x, y) => x - y); all.slice(a, b + 1).forEach(x => imp.sel.add(x)); }
    else imp.sel.has(p) ? imp.sel.delete(p) : imp.sel.add(p);
    imp.last = p; impAuswahlZeigen();
  });
  $$("[data-day]", m).forEach(el => el.onclick = () => { const items = impTagBilder(+el.dataset.day); const allSel = items.every(i => imp.sel.has(i.path));
    items.forEach(i => allSel ? imp.sel.delete(i.path) : imp.sel.add(i.path)); impAuswahlZeigen(); });
  const sn = $("[data-selnone]", m); if (sn) sn.onclick = () => { imp.sel.clear(); impAuswahlZeigen(); };
  const cloudAlle = $("[data-cloudalle]", m); if (cloudAlle) cloudAlle.onclick = () => impLaden(impCloudBilder().map(i => i.path));
  const cloudAusw = $("[data-cloudausw]", m); if (cloudAusw) cloudAusw.onclick = () => impLaden(impCloudBilder().filter(i => imp.sel.has(i.path)).map(i => i.path));
  const cloudStopp = $("[data-cloudstopp]", m); if (cloudStopp) cloudStopp.onclick = async () => { impLadenStand(await api("/api/import/laden", {stopp: true})); };
  if (view === "import") impCloudLeiste();
  const t = $("#imptitle"); if (t) t.oninput = () => imp.title = t.value;
  const d = $("[data-impdev]", m); if (d) d.onclick = impEntwickeln;
}
function bindCells() {
  $$(".cell[data-i]").forEach(el => { el.onclick = (e) => cellClick(e, +el.dataset.i); el.ondblclick = (e) => { if (!e.metaKey && !e.ctrlKey && !e.shiftKey) openLoupe(+el.dataset.i); }; });
}

// Start: bereits abgeschlossene Aufträge nicht erneut melden
api("/api/state").then(s => {
  s.jobs.forEach(j => { if (j.state === "fertig" || j.state === "fehler") seenDone.add(j.id); });
  S = s; if (libMode === "bilder") openAll(); else go("library"); setInterval(refresh, 2500);
});
