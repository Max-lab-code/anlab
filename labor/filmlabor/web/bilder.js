// Bilder: stufenloser Zoom in der Lupe, Beschneiden, Mehrfachauswahl, Ansicht „Alle Bilder“.
// Nutzt die Hilfen und den Zustand aus app.js (R, cur, frames(), renderLoupe, …).

// ---------- Ansicht „Alle Bilder“ ----------
let libMode = "filme";
try { libMode = localStorage.getItem("libMode") || "filme"; } catch (e) { /* ohne Speicher */ }
function setLibMode(m) {
  libMode = m;
  try { localStorage.setItem("libMode", m); } catch (e) { /* egal */ }
  if (m === "bilder") openAll(); else { R = null; go("library"); }
}
const libSeg = () => `<div class="seg libseg"><button data-libmode="filme" class="${libMode === "filme" ? "on" : ""}" title="Jeder Film als Umschlag">${ic("film")}Filme</button><button data-libmode="bilder" class="${libMode === "bilder" ? "on" : ""}" title="Alle Bilder aller geöffneten Filme, neueste zuerst">${ic("grid")}Alle Bilder</button></div>`;
async function openAll(keep) {
  const r = await api("/api/frames");
  R = r; view = "roll";
  if (!keep) { filter = "all"; cur = 0; sel.clear(); }
  const y = $("#main").scrollTop;
  renderSide(); render();
  $("#main").scrollTop = keep ? y : 0;
  if (!$("#loupe").hidden) renderLoupe();
}
const rollOf = (f) => f.roll || R.id;
const keyOf = (f) => rollOf(f) + "|" + f.number;
async function reloadR() { if (R && R.all) return openAll(true); if (R) return openRoll(R.id, true); }
// Vergleich und Werkbank arbeiten mit einem Film: in „Alle Bilder“ erst den Film des Bildes öffnen
async function inOwnRoll(f, fn) {
  if (!R.all) return fn(f);
  closeLoupe();
  await openRoll(f.roll);
  const i = frames().findIndex(x => x.number === f.number);
  if (i >= 0) setCur(i);
  const g = frames()[i]; if (g) fn(g);
}
// Datum über den Bildern (nur in „Alle Bilder“)
function dayOf(f) { return String(f.time || "").slice(0, 10).replace(/:/g, "-"); }
function gridHtml(fs) {
  if (!R.all) return `<div class="grid">${fs.map((f, i) => cellHtml(f, i)).join("")}</div>`;
  let out = "", day = null;
  fs.forEach((f, i) => {
    const d = dayOf(f);
    if (d !== day) { day = d; out += `<div class="dayhead">${d ? fmtDate(d) : "ohne Datum"}</div>`; }
    out += cellHtml(f, i);
  });
  return `<div class="grid">${out}</div>`;
}

// ---------- Mehrfachauswahl ----------
const sel = new Set();          // Schlüssel "film|nummer"
let selAnchor = null;
const selFrames = () => frames().filter(f => sel.has(keyOf(f)));
function cellClick(e, i) {
  const fs = frames(); const f = fs[i]; if (!f) return;
  const k = keyOf(f);
  if (e.shiftKey && selAnchor != null) {
    const [a, b] = [selAnchor, i].sort((x, y) => x - y);
    fs.slice(a, b + 1).forEach(x => sel.add(keyOf(x)));
  } else if (e.metaKey || e.ctrlKey || e.target.closest(".tick") || sel.size) {
    sel.has(k) ? sel.delete(k) : sel.add(k);
    selAnchor = i;
  } else {
    selAnchor = i;
    return setCur(i);
  }
  setCur(i); updateSel();
}
function updateSel() {
  const fs = frames();
  $$(".cell[data-i]").forEach(el => { const f = fs[+el.dataset.i]; el.classList.toggle("sel", !!f && sel.has(keyOf(f))); });
  $("#main").classList.toggle("selecting", sel.size > 0);
  const bar = $("#selbar");
  if (!bar) return;
  bar.hidden = !sel.size;
  if (!sel.size) return;
  $("[data-selcount]", bar).textContent = `${sel.size} ${sel.size === 1 ? "Bild" : "Bilder"} ausgewählt`;
}
const selbarHtml = () => `<div class="actionbar selbar" id="selbar" hidden>
    <span class="count" data-selcount></span>
    <button class="btn ghost" data-selall title="Alle Bilder dieser Ansicht auswählen (⌘A)">Alle auswählen</button>
    <span style="flex:1"></span>
    <button class="btn" data-selphotos title="In die Fotos-App übertragen, ein Album je Film">${ic("photos")}In Fotos</button>
    <button class="btn" data-selfolder title="Als Kopie in einen Ordner">${ic("folder")}In Ordner</button>
    <button class="btn danger" data-seldel title="In den Papierkorb des Labors (⌫)">${ic("trash")}Löschen</button>
    <button class="btn icon ghost" data-selclear title="Auswahl aufheben (Esc)">${ic("x")}</button>
  </div>`;
function bindSel(m) {
  const b = (q, fn) => { const el = $(q, m); if (el) el.onclick = fn; };
  b("[data-selall]", () => { frames().forEach(f => sel.add(keyOf(f))); updateSel(); });
  b("[data-selclear]", () => { sel.clear(); updateSel(); });
  b("[data-selphotos]", () => exportFrames(selFrames(), "photos"));
  b("[data-selfolder]", () => exportFrames(selFrames(), "folder"));
  b("[data-seldel]", () => deleteFrames(selFrames()));
  updateSel();
}
async function exportFrames(list, target) {
  if (!list.length) return;
  toast(target === "photos" ? `Übergebe ${plural(list.length, "Bild", "Bilder")} an die Fotos-App …` : "Kopiere …");
  const r = await api("/api/export", {items: list.map(f => ({roll: rollOf(f), number: f.number})), target});
  toast(r.ok ? r.message : r.error, {err: !r.ok});
}
async function deleteFrames(list) {
  if (!list.length) return;
  const ok = await confirmDialog({
    title: list.length === 1 ? `Bild ${list[0].number} löschen?` : `${list.length} Bilder löschen?`,
    body: `<p>Abzug und Negativ (RAW) kommen in den <b>Papierkorb des Labors</b>. Dort bleiben sie 30 Tage und lassen sich bis dahin wiederherstellen.</p>`,
    ok: "Löschen"});
  if (!ok) return;
  const r = await api("/api/delete", {items: list.map(f => ({roll: rollOf(f), number: f.number}))});
  if (!r.ok) return toast(r.error, {err: true});
  sel.clear();
  if (!$("#loupe").hidden && !frames().some(f => !list.includes(f))) closeLoupe();
  await reloadR(); lastSig = ""; refresh();
  toast(`${plural(r.count, "Bild", "Bilder")} gelöscht.`, {action: "Rückgängig", onAction: async () => {
    const u = await api("/api/restore", {token: r.token});
    toast(u.ok ? `${plural(u.count, "Bild", "Bilder")} wiederhergestellt.` : u.error, {err: !u.ok});
    await reloadR(); lastSig = ""; refresh();
  }});
}
// Ganze Filme löschen: der Filmordner wandert in den Papierkorb des Labors (30 Tage wiederherstellbar)
async function deleteRolls(ids) {
  const rolls = ids.map(id => S.rolls.find(r => r.id === id)).filter(Boolean);
  if (!rolls.length) return;
  const n = rolls.reduce((a, r) => a + r.frames, 0);
  const ok = await confirmDialog({
    title: rolls.length === 1 ? `Film „${rolls[0].title}“ löschen?` : `${rolls.length} Filme löschen?`,
    body: `<p>${plural(n, "Abzug", "Abzüge")} mit Negativen (RAW), Sternen und Umschlag kommen in den <b>Papierkorb des Labors</b>. Dort bleiben sie 30 Tage und lassen sich bis dahin wiederherstellen.</p>
      <p class="note">Die Speicherkarte und deine Originaldateien bleiben unverändert. Du kannst den Film also jederzeit neu entwickeln.</p>`,
    ok: "Film löschen"});
  if (!ok) return;
  const r = await api("/api/rolls/delete", {ids: rolls.map(x => x.id)});
  if (r.ok === false) return toast(r.error, {err: true});
  if (view === "roll" && R && ids.includes(R.id)) go("library");
  lastSig = ""; refresh();
  toast(rolls.length === 1 ? `„${rolls[0].title}“ ist im Papierkorb.` : `${plural(r.count, "Film ist", "Filme sind")} im Papierkorb.`, {action: "Rückgängig", onAction: async () => {
    const u = await api("/api/restore", {token: r.token});
    toast(u.ok ? (rolls.length === 1 ? `„${rolls[0].title}“ ist wieder da.` : `${plural(r.count, "Film ist", "Filme sind")} wieder da.`) : u.error, {err: !u.ok});
    lastSig = ""; refresh();
  }});
}
function trashDialog() {
  const t = S.trash || {frames: 0, mb: 0, rolls: []};
  const rolls = t.rolls || [];
  const m = $("#modal");
  m.innerHTML = `<div class="box"><h2>Papierkorb des Labors</h2>
    <p>${plural(t.frames, "gelöschtes Bild", "gelöschte Bilder")} (${t.mb} MB), mit Abzug und Negativ. Gelöschtes bleibt 30 Tage hier, danach räumt das Labor es beim Start weg.</p>
    ${rolls.length ? `<h3 class="mh3">Gelöschte Filme</h3><div class="trashrolls">${rolls.map(r => `<div class="trashroll"><div><b>${esc(r.title)}</b>
      <span class="note">${plural(r.frames, "Bild", "Bilder")} · gelöscht ${fmtDate(r.at)}</span></div>
      <button class="btn" data-trestore="${esc(r.token)}">${ic("redo")}Wiederherstellen</button></div>`).join("")}</div>` : ""}
    <p class="note">Einzelne Bilder holst du direkt nach dem Löschen über „Rückgängig“ zurück.</p>
    <div class="actions"><button class="btn" data-no>Schließen</button><button class="btn danger" data-yes ${t.frames || rolls.length ? "" : "disabled"}>Endgültig leeren</button></div></div>`;
  m.hidden = false;
  const close = () => { m.hidden = true; };
  $$("[data-trestore]", m).forEach(b => b.onclick = async () => {
    b.disabled = true;
    const u = await api("/api/restore", {token: b.dataset.trestore});
    toast(u.ok ? "Der Film ist wieder in der Bibliothek." : u.error, {err: !u.ok});
    lastSig = ""; await refresh(); trashDialog();
  });
  $("[data-no]", m).onclick = close;
  m.onclick = (e) => { if (e.target === m) close(); };
  $("[data-yes]", m).onclick = async () => {
    close();
    const r = await api("/api/trash/empty", {});
    toast(r.ok ? `${plural(r.count, "Bild", "Bilder")} endgültig gelöscht.` : r.error, {err: !r.ok});
    lastSig = ""; refresh();
  };
}

// ---------- Zoom in der Lupe ----------
// Z.s = Vergrößerung gegenüber „eingepasst“ (1). Mausrad/Pinch zoomt stufenlos am Mauszeiger,
// Klick springt auf 100 % genau an die geklickte Stelle, Ziehen verschiebt.
const Z = {key: null, s: 1, x: 0, y: 0, fitW: 0, fitH: 0, natW: 0, full: null, fullOk: false};
function zoomInit(L, f) {
  const st = $(".stage", L), img = $("img[data-zoom]", st);
  if (!st || !img) return;
  const key = keyOf(f) + "|" + f.full;
  if (Z.key !== key) Object.assign(Z, {key, s: 1, x: 0, y: 0, natW: 0, full: null, fullOk: false});
  const W = () => st.clientWidth, H = () => st.clientHeight;
  const pad = () => L.classList.contains("full") ? 0 : 22;
  const fit = () => {
    const iw = img.naturalWidth, ih = img.naturalHeight; if (!iw) return false;
    const k = Math.min((W() - 2 * pad()) / iw, (H() - 2 * pad()) / ih);
    Z.fitW = iw * k; Z.fitH = ih * k;
    img.style.width = Z.fitW + "px"; img.style.height = Z.fitH + "px";
    return true;
  };
  const maxS = () => Math.max(2, (Z.natW || img.naturalWidth * 2.3) * 2 / Z.fitW);
  const clamp = () => {
    const w = Z.fitW * Z.s, h = Z.fitH * Z.s;
    Z.x = w <= W() ? (W() - w) / 2 : Math.min(0, Math.max(W() - w, Z.x));
    Z.y = h <= H() ? (H() - h) / 2 : Math.min(0, Math.max(H() - h, Z.y));
  };
  const apply = (anim) => {
    clamp();
    img.classList.toggle("anim", !!anim);
    img.style.transform = `translate(${Z.x}px, ${Z.y}px) scale(${Z.s})`;
    st.classList.toggle("zoomed", Z.s > 1.001);
    const pct = $("[data-zpct]", L);
    if (pct) pct.textContent = Z.natW ? Math.round(100 * Z.s * Z.fitW / Z.natW) + " %" : Z.s > 1.001 ? "×" + Z.s.toFixed(1) : "Eingepasst";
    if (Z.s * Z.fitW * (window.devicePixelRatio || 1) > img.naturalWidth * 1.05) loadFull();
  };
  // volle Auflösung erst laden, wenn man sie sieht; Größe bleibt gleich, nur schärfer
  const loadFull = (then) => {
    if (Z.fullOk) { if (then) then(); return; }
    if (then) Z.after = then;
    if (Z.full) return;
    Z.full = new Image();
    Z.full.onload = () => {
      if (Z.key !== key) return;
      Z.fullOk = true; Z.natW = Z.full.naturalWidth;
      img.src = Z.full.src; st.classList.remove("loading");
      apply(); if (Z.after) { const a = Z.after; Z.after = null; a(); }
    };
    st.classList.add("loading");
    Z.full.src = f.full;
  };
  const zoomAt = (px, py, s2, anim) => {
    s2 = Math.max(1, Math.min(maxS(), s2));
    const u = (px - Z.x) / Z.s, v = (py - Z.y) / Z.s;     // Bildpunkt unter dem Zeiger bleibt dort
    Z.x = px - u * s2; Z.y = py - v * s2; Z.s = s2;
    apply(anim);
  };
  Z.toggleAt = (px, py) => {
    if (Z.s > 1.001) return zoomAt(px, py, 1, true);
    loadFull(() => zoomAt(px, py, Z.natW / Z.fitW, true));
  };
  Z.step = (factor) => zoomAt(W() / 2, H() / 2, Z.s * factor, true);
  const start = () => { if (!fit()) return; if (Z.s === 1) { Z.x = (W() - Z.fitW) / 2; Z.y = (H() - Z.fitH) / 2; } apply(); };
  if (img.complete && img.naturalWidth) start(); else img.onload = start;
  if (Z.fullOk) { img.src = Z.full.src; }
  const rect = () => st.getBoundingClientRect();
  st.onwheel = (e) => {
    e.preventDefault();
    if (CROP) return;
    const r = rect();
    const dy = e.deltaMode === 1 ? e.deltaY * 16 : e.deltaY;
    zoomAt(e.clientX - r.left, e.clientY - r.top, Z.s * Math.exp(-dy * (e.ctrlKey ? 0.01 : 0.0022)));
  };
  // Safari: Pinch auf dem Trackpad
  let g0 = 1;
  st.addEventListener("gesturestart", (e) => { e.preventDefault(); g0 = Z.s; });
  st.addEventListener("gesturechange", (e) => { e.preventDefault(); const r = rect(); zoomAt(e.clientX - r.left, e.clientY - r.top, g0 * e.scale); });
  st.onpointerdown = (e) => {
    if (CROP || e.button !== 0 || e.target.closest(".navbtn, .zoomhud")) return;
    const r = rect(), x0 = e.clientX, y0 = e.clientY, zx = Z.x, zy = Z.y, onImg = e.target === img;
    let moved = false;
    st.setPointerCapture(e.pointerId);
    st.onpointermove = (m) => {
      if (Math.abs(m.clientX - x0) + Math.abs(m.clientY - y0) > 4) moved = true;
      if (moved && Z.s > 1.001) { Z.x = zx + m.clientX - x0; Z.y = zy + m.clientY - y0; st.classList.add("panning"); apply(); }
    };
    st.onpointerup = (u) => {
      st.onpointermove = st.onpointerup = null; st.classList.remove("panning");
      if (!moved && onImg) Z.toggleAt(u.clientX - r.left, u.clientY - r.top);
    };
  };
  const hud = $(".zoomhud", L);
  if (hud) {
    $("[data-zin]", hud).onclick = () => Z.step(1.5);
    $("[data-zout]", hud).onclick = () => Z.step(1 / 1.5);
    $("[data-zfit]", hud).onclick = () => zoomAt(W() / 2, H() / 2, 1, true);
    $("[data-z100]", hud).onclick = () => loadFull(() => zoomAt(W() / 2, H() / 2, Z.natW / Z.fitW, true));
  }
  Z.refit = () => { if (fit()) apply(); };
}
window.addEventListener("resize", () => { if (!$("#loupe").hidden && Z.refit) Z.refit(); });
const zoomHudHtml = () => `<div class="zoomhud" title="Zoomen: Mausrad oder zwei Finger · Klick: 100 % an dieser Stelle · Ziehen: verschieben">
  <button data-zout title="Verkleinern (−)">−</button><span data-zpct>Eingepasst</span><button data-zin title="Vergrößern (+)">+</button>
  <button data-zfit title="Ganzes Bild (Z)">Ganz</button><button data-z100 title="Originalgröße">100 %</button></div>`;

// ---------- Beschneiden ----------
const RATIOS = [["frei", "Frei", 0], ["orig", "Original", -1], ["1:1", "1:1", 1], ["3:2", "3:2", 1.5], ["4:3", "4:3", 4 / 3], ["5:4", "5:4", 1.25], ["16:9", "16:9", 16 / 9]];
let CROP = null;
function openCrop(f) {
  const L = $("#loupe"); const st = $(".stage", L); if (!st) return;
  CROP = {f, ratio: "frei", flip: false, rect: null};
  L.classList.add("cropping");
  st.onpointerdown = st.onpointermove = st.onpointerup = st.onwheel = null;   // Zoom aus
  st.innerHTML = `<div class="cropwrap"><img src="${esc(f.orig_large || f.large)}" alt="" draggable="false"><div class="shade"><div class="hole"></div></div><div class="cropbox">
      <i class="third v1"></i><i class="third v2"></i><i class="third h1"></i><i class="third h2"></i>
      ${["nw", "n", "ne", "e", "se", "s", "sw", "w"].map(h => `<b class="h ${h}" data-h="${h}"></b>`).join("")}</div></div>
    <div class="cropbar">
      <div class="seg">${RATIOS.map(([k, l]) => `<button data-ratio="${k}" class="${k === "frei" ? "on" : ""}">${l}</button>`).join("")}</div>
      <button class="btn" data-cflip title="Hochformat und Querformat tauschen">${ic("flipi")}Hoch/Quer</button>
      <button class="btn ghost" data-creset title="Zuschnitt aufheben, ganzes Bild">Ganzes Bild</button>
      <span style="flex:1"></span>
      <button class="btn" data-cno>Abbrechen</button><button class="btn primary" data-cyes>${ic("check")}Übernehmen</button>
    </div>`;
  const wrap = $(".cropwrap", st), img = $("img", wrap), box = $(".cropbox", wrap);
  const MIN = 24;
  let dw = 0, dh = 0;
  const ratio = () => {
    const def = RATIOS.find(r => r[0] === CROP.ratio)[2];
    if (!def) return 0;
    let r = def === -1 ? img.naturalWidth / img.naturalHeight : def;
    const portrait = img.naturalHeight > img.naturalWidth;
    if (def !== -1 && portrait) r = 1 / r;
    return CROP.flip ? 1 / r : r;
  };
  const hole = $(".hole", wrap);
  const draw = () => { const q = CROP.rect; for (const el of [box, hole]) Object.assign(el.style, {left: q.x + "px", top: q.y + "px", width: q.w + "px", height: q.h + "px"}); };
  const layout = () => {
    const bar = $(".cropbar", st).offsetHeight + 24;
    const k = Math.min((st.clientWidth - 48) / img.naturalWidth, (st.clientHeight - bar - 36) / img.naturalHeight);
    const old = CROP.rect && dw ? {x: CROP.rect.x / dw, y: CROP.rect.y / dh, w: CROP.rect.w / dw, h: CROP.rect.h / dh} : null;
    dw = img.naturalWidth * k; dh = img.naturalHeight * k;
    wrap.style.width = dw + "px"; wrap.style.height = dh + "px";
    const c = old || (f.crop ? {x: f.crop[0], y: f.crop[1], w: f.crop[2] - f.crop[0], h: f.crop[3] - f.crop[1]} : {x: 0, y: 0, w: 1, h: 1});
    CROP.rect = {x: c.x * dw, y: c.y * dh, w: c.w * dw, h: c.h * dh};
    draw();
  };
  // größtes Rechteck im gewünschten Format um die Mitte des bisherigen Zuschnitts
  const fitRatio = () => {
    const r = ratio(); if (!r) return;
    const q = CROP.rect, cx = q.x + q.w / 2, cy = q.y + q.h / 2;
    let w = Math.max(q.w, q.h * r), h = w / r;
    if (w > dw) { w = dw; h = w / r; }
    if (h > dh) { h = dh; w = h * r; }
    CROP.rect = {x: Math.min(dw - w, Math.max(0, cx - w / 2)), y: Math.min(dh - h, Math.max(0, cy - h / 2)), w, h};
    draw();
  };
  CROP.relayout = layout;
  if (img.complete && img.naturalWidth) layout(); else img.onload = layout;
  wrap.onpointerdown = (e) => {
    e.preventDefault();
    const hnd = e.target.dataset.h || (e.target.closest(".cropbox") ? "move" : null);
    if (!hnd) return;
    const r0 = {...CROP.rect}, x0 = e.clientX, y0 = e.clientY;
    wrap.setPointerCapture(e.pointerId);
    wrap.onpointermove = (m) => {
      const dx = m.clientX - x0, dy = m.clientY - y0;
      if (hnd === "move") {
        CROP.rect = {...r0, x: Math.min(dw - r0.w, Math.max(0, r0.x + dx)), y: Math.min(dh - r0.h, Math.max(0, r0.y + dy))};
        return draw();
      }
      let x1 = r0.x, y1 = r0.y, x2 = r0.x + r0.w, y2 = r0.y + r0.h;
      if (hnd.includes("w")) x1 = Math.min(x2 - MIN, Math.max(0, r0.x + dx));
      if (hnd.includes("e")) x2 = Math.max(x1 + MIN, Math.min(dw, r0.x + r0.w + dx));
      if (hnd.includes("n")) y1 = Math.min(y2 - MIN, Math.max(0, r0.y + dy));
      if (hnd.includes("s")) y2 = Math.max(y1 + MIN, Math.min(dh, r0.y + r0.h + dy));
      const r = ratio();
      if (r) {
        // Format halten: Gegenecke bzw. Mitte der Gegenkante bleibt fest
        let w = x2 - x1, h = y2 - y1;
        const ax = hnd.includes("w") ? x2 : hnd.includes("e") ? x1 : (x1 + x2) / 2;
        const ay = hnd.includes("n") ? y2 : hnd.includes("s") ? y1 : (y1 + y2) / 2;
        if (hnd === "n" || hnd === "s") w = h * r; else if (hnd === "e" || hnd === "w") h = w / r;
        else if (w / h > r) h = w / r; else w = h * r;
        const fx = hnd.includes("w") ? 1 : hnd.includes("e") ? 0 : 0.5;
        const fy = hnd.includes("n") ? 1 : hnd.includes("s") ? 0 : 0.5;
        // zu groß für das Bild: um den festen Punkt verkleinern
        const lim = Math.min(1,
          fx > 0 ? ax / (w * fx) : Infinity, fx < 1 ? (dw - ax) / (w * (1 - fx)) : Infinity,
          fy > 0 ? ay / (h * fy) : Infinity, fy < 1 ? (dh - ay) / (h * (1 - fy)) : Infinity);
        w *= lim; h *= lim;
        x1 = ax - w * fx; y1 = ay - h * fy; x2 = x1 + w; y2 = y1 + h;
      }
      CROP.rect = {x: x1, y: y1, w: x2 - x1, h: y2 - y1};
      draw();
    };
    wrap.onpointerup = () => { wrap.onpointermove = wrap.onpointerup = null; };
  };
  $$("[data-ratio]", st).forEach(b => b.onclick = () => {
    CROP.ratio = b.dataset.ratio; CROP.flip = false;
    $$("[data-ratio]", st).forEach(x => x.classList.toggle("on", x === b)); fitRatio();
  });
  $("[data-cflip]", st).onclick = () => { if (!ratio()) { CROP.ratio = "orig"; $$("[data-ratio]", st).forEach(x => x.classList.toggle("on", x.dataset.ratio === "orig")); } CROP.flip = !CROP.flip; fitRatio(); };
  $("[data-creset]", st).onclick = () => { CROP.ratio = "frei"; CROP.flip = false; $$("[data-ratio]", st).forEach(x => x.classList.toggle("on", x.dataset.ratio === "frei")); CROP.rect = {x: 0, y: 0, w: dw, h: dh}; draw(); };
  $("[data-cno]", st).onclick = closeCrop;
  $("[data-cyes]", st).onclick = applyCrop;
}
async function applyCrop() {
  if (!CROP) return;
  const {f, rect: q} = CROP; const wrap = $(".cropwrap");
  const dw = wrap.clientWidth, dh = wrap.clientHeight;
  const crop = [q.x / dw, q.y / dh, (q.x + q.w) / dw, (q.y + q.h) / dh];
  const r = await api("/api/crop", {roll: rollOf(f), number: f.number, crop});
  if (!r.ok) return toast(r.error, {err: true});
  const keep = {roll: f.roll, roll_title: f.roll_title, film_name: f.film_name, film_id: f.film_id, camera: f.camera, time: f.time};
  Object.assign(f, r.frame); if (R.all) Object.assign(f, keep);
  toast(r.frame.crop ? "Zugeschnitten. Der volle Abzug bleibt erhalten." : "Zuschnitt aufgehoben.");
  closeCrop();
  render();
}
function closeCrop() { CROP = null; const L = $("#loupe"); L.classList.remove("cropping"); Z.key = null; renderLoupe(); }
window.addEventListener("resize", () => { if (CROP && CROP.relayout) CROP.relayout(); });
document.addEventListener("keydown", (e) => {
  if (!CROP || !$("#modal").hidden) return;
  if (e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); closeCrop(); }
  else if (e.key === "Enter") { e.preventDefault(); e.stopImmediatePropagation(); applyCrop(); }
}, true);
