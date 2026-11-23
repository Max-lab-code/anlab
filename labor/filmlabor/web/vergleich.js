"use strict";
// Filmlabor – Filme vergleichen: dasselbe Negativ mit bis zu 4 Filmen,
// auf Wunsch über bis zu 4 Bilder aus verschiedenen Lichtsituationen.
// Ansichten: Nebeneinander, Schieber (A/B), Umschalten (1–4).

let C = null;   // {images: [Nummern], films: [IDs], engine, mode, flip, split, img, onlyIdeal}
const CMP_MAX = 4;

// Lichtwert der Szene aus der Belichtung (wie die Nachtaufhellung im Labor)
function sceneEv(m) {
  if (!m || !m.fnumber || !m.exposure_s || !m.iso) return null;
  return Math.log2(m.fnumber * m.fnumber / m.exposure_s) - Math.log2(m.iso / 100) + (m.bias_ev || 0);
}
function sceneLight(m) {
  const ev = sceneEv(m);
  if (ev == null) return null;
  const l = ev >= 14 ? ["Sonnig", "helle Sonne"] : ev >= 11 ? ["Bewölkt", "Tageslicht, bewölkt oder Schatten"]
    : ev >= 7 ? ["Dämmerung", "Dämmerung oder Innenraum"] : ["Nacht", "Nacht"];
  return {light: l[0], text: l[1], ev: Math.round(ev)};
}
const cmpFrame = (n) => R.frames.find(f => f.number === n);
// Variante = Film + Simulation („spektrafilm“ oder „eigen“); Schalter „Beide“ zeigt jeden Film zweimal
const ENG_LABEL = {spektrafilm: "spektrafilm", eigen: "Eigene"};
function variants() {
  const engines = C.engine === "beide" ? ["spektrafilm", "eigen"] : [C.engine];
  const out = [];
  for (const film of C.films) for (const engine of engines) out.push({film, engine});
  return out;
}
const vkey = (v) => v.film + "@" + v.engine;
function cmpSrc(n, film, engine = "spektrafilm") {
  const f = cmpFrame(n);
  if (film === R.film_id && engine === (R.engine || "spektrafilm") && f) return f.large;   // der echte Abzug
  return `/compare?roll=${encodeURIComponent(R.id)}&n=${n}&film=${encodeURIComponent(film)}&engine=${engine}`;
}

function openCompare(f) {
  const own = R.film_id;
  const sl = sceneLight(f.meta);
  const ideal = sl ? S.catalog.filter(x => x.kind !== "Test" && x.id !== own && (x.light || {})[sl.light] === 2) : [];
  // Vorschlag: zwei Filme, die bei diesem Licht ideal sind, möglichst unterschiedlicher Art
  const picks = [];
  for (const x of ideal) if (picks.length < 2 && !picks.some(p => filmById(p).kind === x.kind)) picks.push(x.id);
  for (const x of [...ideal.map(i => i.id), "portra400", "gold200", "hp5plus400"])
    if (picks.length < 2 && x !== own && !picks.includes(x)) picks.push(x);
  C = {images: [f.number], films: [own, ...picks], engine: S.settings?.engine || "spektrafilm", mode: "grid", flip: 0,
       split: 50, img: f.number, onlyIdeal: !!sl};
  $("#compare").hidden = false;
  renderCompare();
}
function closeCompare() { $("#compare").hidden = true; C = null; }

function lightIcons(f) {
  return `<span class="clights">${S.lights.filter(l => (f.light || {})[l] === 2).map(l => `<span title="Ideal: ${esc(l)}">${ic(l)}</span>`).join("")}</span>`;
}
function cmpImg(n, film, extra = "", engine = "spektrafilm") {
  const f = filmById(film);
  return `<div class="cimg loading" ${extra}><img src="${esc(cmpSrc(n, film, engine))}" alt="" draggable="false"
      onload="this.parentNode.classList.remove('loading')" onerror="this.parentNode.classList.add('failed')">
    <span class="cload"><i></i>Entwickle als ${esc(f.shortName || f.name)} …</span><span class="cfail">Kein Negativ</span></div>`;
}
function filmLabel(film, small, engine) {
  const f = filmById(film);
  const own = film === R.film_id && (!engine || engine === (R.engine || "spektrafilm"));
  const eng = engine && C && C.engine === "beide" ? `<span class="badge eng ${engine}">${ENG_LABEL[engine]}</span>` : "";
  return `<span class="cdot" style="background:${esc(f.can?.[0] || "#888")}"></span><b>${esc(small ? (f.shortName || f.name) : f.name)}</b>${eng}${own ? `<span class="badge accent">Dein Abzug</span>` : ""}`;
}

function cmpBodyHtml() {
  const n = C.img;
  const vs = variants();
  if (C.mode === "slider" && vs.length >= 2) {
    const [a, b] = vs;
    return `<div class="wipe" style="--x:${C.split}%">${cmpImg(n, a.film, 'data-wa', a.engine)}${cmpImg(n, b.film, 'data-wb', b.engine)}
        <div class="handle"><span>${ic("left")}${ic("right")}</span></div>
        <div class="wlab l">${filmLabel(a.film, false, a.engine)}</div><div class="wlab r">${filmLabel(b.film, false, b.engine)}</div></div>
      <div class="cnote">Schieber ziehen. Links ${esc(filmById(a.film).shortName)}${C.engine === "beide" ? " (" + ENG_LABEL[a.engine] + ")" : ""}, rechts ${esc(filmById(b.film).shortName)}${C.engine === "beide" ? " (" + ENG_LABEL[b.engine] + ")" : ""}. Die Reihenfolge änderst du rechts mit ↑.</div>`;
  }
  if (C.mode === "flip") {
    return `<div class="flip">${vs.map((v, i) => `<div class="flayer ${i === C.flip ? "on" : ""}">${cmpImg(n, v.film, "", v.engine)}</div>`).join("")}</div>
      <div class="fbtns">${vs.map((v, i) => `<button data-flip="${i}" class="${i === C.flip ? "on" : ""}"><kbd>${i + 1}</kbd>${filmLabel(v.film, true, v.engine)}</button>`).join("")}</div>
      <div class="cnote">Mit <kbd>1</kbd>–<kbd>${Math.min(vs.length, 9)}</kbd> oder <kbd>←</kbd><kbd>→</kbd> umschalten. Das Auge sieht Unterschiede beim Umschalten am besten.</div>`;
  }
  if (C.images.length === 1) {
    return `<div class="ctiles n${Math.min(vs.length, 4)}">${vs.map(v => { const f = filmById(v.film); return `
      <figure class="ctile">${cmpImg(n, v.film, "", v.engine)}
        <figcaption><div class="cl">${filmLabel(v.film, false, v.engine)}</div><div class="ct">${esc(f.tagline || "")}</div>${lightIcons(f)}</figcaption></figure>`; }).join("")}</div>`;
  }
  // Matrix: Zeilen = Filme, Spalten = Bilder
  return `<div class="cmatrix" style="--cols:${C.images.length}">
    <div class="mh"></div>${C.images.map(i => { const fr = cmpFrame(i); const sl = sceneLight(fr?.meta); return `
      <div class="mh col"><b>Bild ${pad2(i)}</b><span>${sl ? `${ic(sl.light)}${esc(sl.text)}` : "Licht unbekannt"}</span></div>`; }).join("")}
    ${vs.map(v => { const f = filmById(v.film); return `
      <div class="mh row"><div class="mcan">${canSvg(f, 120)}</div>${filmLabel(v.film, false, v.engine)}<div class="ct">${esc(f.tagline || "")}</div>${lightIcons(f)}</div>
      ${C.images.map(i => cmpImg(i, v.film, "", v.engine)).join("")}`; }).join("")}
  </div>`;
}

function cmpSideHtml() {
  const fr = cmpFrame(C.img); const sl = sceneLight(fr?.meta);
  const pool = S.catalog.filter(f => f.kind !== "Test" && !C.films.includes(f.id) &&
    (!C.onlyIdeal || !sl || (f.light || {})[sl.light] === 2));
  return `
    <div class="section"><h3>Filme <span class="n">${C.films.length} von ${CMP_MAX}</span></h3>
      <div class="cfilms">${C.films.map((film, i) => `<div class="cfilm"><div class="mini">${canSvg(filmById(film), 64)}</div>
        <div class="t">${filmLabel(film, true)}<small>${esc(filmById(film).kind || "")} · ISO ${filmById(film).iso}</small></div>
        <div class="b">${i > 0 ? `<button class="btn icon ghost" data-up="${i}" title="Nach vorn">${ic("up")}</button>` : ""}
          ${C.films.length > 1 ? `<button class="btn icon ghost" data-rm="${esc(film)}" title="Entfernen">${ic("x")}</button>` : ""}</div></div>`).join("")}</div></div>
    <div class="section"><h3>Film hinzufügen</h3>
      ${sl ? `<label class="cideal"><input type="checkbox" data-ideal ${C.onlyIdeal ? "checked" : ""}> Nur Filme, die bei „${esc(sl.light)}“ ideal sind</label>` : ""}
      <div class="cpool ${C.films.length >= CMP_MAX ? "full" : ""}">${pool.length ? pool.map(f => `
        <button class="cpf" data-addf="${esc(f.id)}" title="${esc(f.tagline)}"><span class="cdot" style="background:${esc(f.can?.[0] || "#888")}"></span>
          <span class="nm">${esc(f.shortName || f.name)}</span><span class="k">${esc(f.kind)}</span>${ic("plus")}</button>`).join("")
        : `<div class="note">Kein weiterer Film passt. Haken oben entfernen, um alle zu sehen.</div>`}</div>
      ${C.films.length >= CMP_MAX ? `<div class="note" style="margin-top:6px">Höchstens ${CMP_MAX} Filme. Entferne einen, um einen anderen zu nehmen.</div>` : ""}</div>
    <div class="section"><h3>Bilder <span class="n">${C.images.length} von ${CMP_MAX}</span></h3>
      <p class="note" style="margin:0 0 8px">Nimm Bilder aus verschiedenen Lichtsituationen dazu. Dann siehst du, <b>wann</b> welcher Film wirkt.</p>
      <div class="cthumbs">${R.frames.filter(f => f.raw).map(f => { const on = C.images.includes(f.number); const s = sceneLight(f.meta); return `
        <button class="cth ${on ? "on" : ""} ${f.number === C.img ? "act" : ""}" data-img="${f.number}" title="Bild ${f.number}${s ? " · " + s.text : ""}">
          <img src="${esc(f.thumb)}" alt="" loading="lazy">${on ? `<span class="tick">${ic("check")}</span>` : ""}</button>`; }).join("")}</div></div>`;
}

function renderCompare() {
  const el = $("#compare"); if (!C) return;
  const fr = cmpFrame(C.img); const sl = sceneLight(fr?.meta);
  const single = C.images.length === 1;
  if (!single && C.mode !== "grid" && !C.images.includes(C.img)) C.img = C.images[0];
  el.innerHTML = `
    <div class="cbar"><button class="btn ghost" data-cclose>${ic("back")}Zurück</button>
      <div class="ctitle"><b>Filme vergleichen</b><span class="note">${esc(R.title)} · ${single || C.mode !== "grid" ? `Bild ${C.img}` : `${C.images.length} Bilder`}${sl && (single || C.mode !== "grid") ? ` · ${esc(sl.text)} (geschätzt, LW ${sl.ev})` : ""}</span></div>
      <span style="flex:1"></span>
      ${!single && C.mode !== "grid" ? `<div class="seg">${C.images.map(i => `<button data-act="${i}" class="${i === C.img ? "on" : ""}">Bild ${i}</button>`).join("")}</div>` : ""}
      <div class="seg" title="Welche Filmsimulation">
        ${["spektrafilm", "eigen", "beide"].map(e => `<button data-eng="${e}" class="${C.engine === e ? "on" : ""}">${e === "beide" ? "Beide" : ENG_LABEL[e]}</button>`).join("")}</div>
      <div class="seg">
        <button data-mode="grid" class="${C.mode === "grid" ? "on" : ""}">${ic("grid")}Nebeneinander</button>
        <button data-mode="slider" class="${C.mode === "slider" ? "on" : ""}" ${C.films.length < 2 ? "disabled" : ""}>${ic("slider")}Schieber</button>
        <button data-mode="flip" class="${C.mode === "flip" ? "on" : ""}">${ic("flipi")}Umschalten</button></div>
    </div>
    <div class="cbody">${cmpBodyHtml()}</div>
    <div class="cside">${cmpSideHtml()}</div>`;
  bindCompare();
}

function bindCompare() {
  const el = $("#compare");
  $("[data-cclose]", el).onclick = closeCompare;
  $$("[data-mode]", el).forEach(b => b.onclick = () => { C.mode = b.dataset.mode; C.flip = 0; renderCompare(); });
  $$("[data-eng]", el).forEach(b => b.onclick = () => { C.engine = b.dataset.eng; C.flip = 0; renderCompare(); });
  $$("[data-act]", el).forEach(b => b.onclick = () => { C.img = +b.dataset.act; renderCompare(); });
  $$("[data-flip]", el).forEach(b => b.onclick = () => setFlip(+b.dataset.flip));
  $$("[data-rm]", el).forEach(b => b.onclick = () => { C.films = C.films.filter(x => x !== b.dataset.rm); C.flip = 0; if (C.films.length < 2 && C.mode === "slider") C.mode = "grid"; renderCompare(); });
  $$("[data-up]", el).forEach(b => b.onclick = () => { const i = +b.dataset.up; [C.films[i - 1], C.films[i]] = [C.films[i], C.films[i - 1]]; renderCompare(); });
  $$("[data-addf]", el).forEach(b => b.onclick = () => { if (C.films.length < CMP_MAX) { C.films.push(b.dataset.addf); renderCompare(); } });
  const ideal = $("[data-ideal]", el); if (ideal) ideal.onchange = () => { C.onlyIdeal = ideal.checked; renderCompare(); };
  $$("[data-img]", el).forEach(b => b.onclick = () => {
    const n = +b.dataset.img;
    if (C.images.includes(n)) { if (C.images.length > 1) C.images = C.images.filter(x => x !== n); C.img = C.images.includes(C.img) ? C.img : C.images[0]; }
    else if (C.images.length < CMP_MAX) { C.images.push(n); C.images.sort((a, b) => a - b); C.img = n; }
    else toast(`Höchstens ${CMP_MAX} Bilder. Entferne erst eines.`);
    renderCompare();
  });
  const wipe = $(".wipe", el);
  if (wipe) {
    const move = (e) => { const r = wipe.getBoundingClientRect(); C.split = Math.max(0, Math.min(100, (e.clientX - r.left) / r.width * 100)); wipe.style.setProperty("--x", C.split + "%"); };
    wipe.onpointerdown = (e) => { wipe.setPointerCapture(e.pointerId); move(e); wipe.onpointermove = move; };
    wipe.onpointerup = () => { wipe.onpointermove = null; };
  }
}
function setFlip(i) {
  if (!C || C.mode !== "flip") return;
  const n = variants().length;
  C.flip = (i + n) % n;
  $$("#compare .flayer").forEach((l, k) => l.classList.toggle("on", k === C.flip));
  $$("#compare [data-flip]").forEach((b, k) => b.classList.toggle("on", k === C.flip));
}
document.addEventListener("keydown", (e) => {
  if (!C || $("#compare").hidden || e.target.matches("input, select, textarea")) return;
  const k = e.key;
  if (k === "Escape") closeCompare();
  else if (C.mode === "flip" && k >= "1" && k <= String(Math.min(variants().length, 9))) setFlip(+k - 1);
  else if (C.mode === "flip" && (k === "ArrowRight" || k === " ")) setFlip(C.flip + 1);
  else if (C.mode === "flip" && k === "ArrowLeft") setFlip(C.flip - 1);
  else return;
  e.preventDefault(); e.stopImmediatePropagation();
}, true);
