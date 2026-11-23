"use strict";
// Filmlabor – der Fotoumschlag: Ein neu entwickelter Film kommt verschlossen
// aus dem Labor. Öffnen, Abzüge einzeln durchblättern und dabei sortieren
// (↑ Liebling, ↓ aussortieren), am Ende Kontaktabzug, Negative und Notizen.

let E = null;   // {stage: "closed" | "prints" | "end", i, busy}
const PAPER_NOISE = "url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .09 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>\")";

document.documentElement.style.setProperty("--noise", PAPER_NOISE);   // Papierstruktur, auch für die Bibliothek

async function openEnvelope(id) {
  const r = await api("/api/roll?id=" + encodeURIComponent(id));
  if (r.ok === false) return toast(r.error, {err: true});
  R = r; view = "roll"; filter = "all"; cur = 0;
  renderSide(); render();
  E = {stage: "closed", i: 0, busy: false};
  const el = $("#envelope"); el.hidden = false;
  renderEnvelope();
}
function closeEnvelope() {
  $("#envelope").hidden = true; E = null;
  if (R) openRoll(R.id, true);
}

const envFilm = () => filmById(R.film_id);
const envName = () => R.envelope?.place || (R.roll_number != null ? `Film ${pad2(R.roll_number)}` : R.title);
function dateRange() {
  const a = fmtDate(R.first_time), b = fmtDate(R.last_time || R.first_time);
  return a === b ? a : `${a} – ${b}`;
}
const tilt = (n) => (((n * 37) % 9) - 4) * 0.35;   // jeder Abzug liegt etwas anders

// ---------- 1. Der verschlossene Umschlag ----------
function envelopeHtml() {
  const f = envFilm(); const [body, band] = f.can || ["#c9a24a", "#3a2a1a"];
  const nr = R.roll_number != null ? pad2(R.roll_number) : "—";
  const isSlide = f.kind === "Diafilm";
  return `
    <div class="etable">
      <div class="etop"><span class="note">Aus dem Labor</span><span style="flex:1"></span>
        <button class="btn ghost" data-eclose>${ic("x")}Schließen</button></div>
      <div class="env" style="--band:${esc(body)};--band2:${esc(band)}" data-eopen>
        <div class="einside"></div>
        <div class="eprints">${R.frames.slice(0, 3).map((fr, i) => `<div class="eprint" style="--r:${(i - 1) * 2.2}deg"><img src="${esc(fr.thumb)}" alt=""></div>`).join("")}</div>
        <div class="efront">
          <div class="ehead"><div class="ebrand">${esc((S.marke || "Filmlabor").toUpperCase())}</div><div class="esub">Fotoarbeiten · Entwicklung · Abzüge</div><div class="eno">Nr. ${esc(nr)}</div></div>
          <div class="eband"></div>
          <div class="eform">
            <div class="ef wide"><label>Auftrag</label><span class="hand">${esc(envName())}</span></div>
            <div class="ef"><label>Film</label><span class="type">${esc(f.name)}</span></div>
            <div class="ef"><label>Bilder</label><span class="type">${R.frames.length}</span></div>
            <div class="ef"><label>Aufgenommen</label><span class="type">${esc(dateRange())}</span></div>
            <div class="ef"><label>Fertig</label><span class="type">${esc(fmtDate(R.developed_at))}</span></div>
          </div>
          <div class="eticks"><span>☒ ${isSlide ? "Dia-Scans" : "Abzüge 10×15, glänzend"}</span><span>☒ Kontaktabzug</span><span>☒ Negative zurück</span></div>
          <div class="ecan">${canSvg(f, 150)}</div>
          <div class="ebar"></div>
          <div class="estamp"><b>ENTWICKELT</b><span>${esc(fmtDate(R.developed_at))}</span></div>
        </div>
        <div class="eflap"><div class="eseal">${R.envelope?.opened === false ? "NEU" : ""}</div></div>
      </div>
      <div class="ehint">${R.envelope?.opened === false ? "Dein Film ist fertig." : "Nochmal durchblättern?"} <b>Zum Öffnen klicken</b> oder <kbd>Leertaste</kbd></div>
    </div>`;
}
function openFlap() {
  if (!E || E.stage !== "closed" || E.busy) return;
  E.busy = true;
  const env = $("#envelope .env");
  env.classList.add("opening");
  if (R.envelope?.opened === false) {
    api("/api/envelope", {roll: R.id, opened: true}).then(r => { if (r.ok) R.envelope = r.envelope; lastSig = ""; refresh(); });
  }
  R.frames.slice(0, 2).forEach(x => { const im = new Image(); im.src = x.large; });
  setTimeout(() => env.classList.add("pulling"), 650);
  setTimeout(() => { E.stage = "prints"; E.i = 0; E.busy = false; renderEnvelope(true); }, 1500);
}

// ---------- 2. Abzüge durchblättern ----------
function printsHtml() {
  return `
    <div class="etable prints">
      <div class="etop"><b class="hand big">${esc(envName())}</b><span class="note">${esc(envFilm().name)} · ${esc(dateRange())}</span>
        <span style="flex:1"></span><span class="pos" id="epos"></span>
        <button class="btn ghost" data-eend>${ic("sheet")}Zum Schluss</button>
        <button class="btn ghost" data-eclose>${ic("grid")}Raster</button></div>
      <div class="pstage" id="pstage"></div>
      <div class="pbar">
        <div class="keys"><span><kbd>←</kbd>zurück</span><span><kbd>→</kbd><kbd>Leertaste</kbd>nächstes</span>
          <span><kbd>↑</kbd>Liebling</span><span><kbd>↓</kbd>aussortieren</span><span><kbd>1</kbd>–<kbd>5</kbd>Sterne</span></div>
        <span style="flex:1"></span>
        <div class="piles"><span class="pile fav" id="pfav">${ic("heart")}<b>0</b> Lieblinge</span><span class="pile rej" id="prej">${ic("x")}<b>0</b> aussortiert</span></div>
      </div>
    </div>`;
}
function printHtml(fr, cls = "") {
  const m = fr.meta || {};
  return `<div class="print ${cls}" style="--r:${tilt(fr.number)}deg" data-pn="${fr.number}">
      <div class="paper"><img src="${esc(fr.large)}" alt=""></div>
      <div class="pcap"><span class="hand">${pad2(fr.number)}</span><span>${esc(fmtTime(m.date || fr.time))}</span><span>${esc(shortExposure(m))}</span>
        <span class="pstars">${fr.rating ? stars(fr.rating) : ""}</span>${fr.flag === 1 ? `<span class="ptag fav">${ic("heart")}Liebling</span>` : fr.flag === -1 ? `<span class="ptag rej">${ic("x")}aussortiert</span>` : ""}</div>
    </div>`;
}
function renderPrint(enter) {
  const st = $("#pstage"); if (!st) return;
  const fr = R.frames[E.i];
  const under = Math.min(3, R.frames.length - E.i - 1);
  st.querySelectorAll(".print:not(.fly), .under").forEach(x => x.remove());
  st.insertAdjacentHTML("beforeend", [...Array(under)].map((_, k) => `<div class="under" style="--r:${tilt(E.i + k + 7)}deg;--k:${k + 1}"></div>`).join("") + printHtml(fr, enter || ""));
  $("#epos").textContent = `${E.i + 1} von ${R.frames.length}`;
  $("#pfav b").textContent = R.frames.filter(x => x.flag === 1).length;
  $("#prej b").textContent = R.frames.filter(x => x.flag === -1).length;
  R.frames.slice(E.i + 1, E.i + 3).forEach(x => { const im = new Image(); im.src = x.large; });
}
// Abzug weglegen (nach links, zu den Lieblingen oder aussortiert) und den nächsten zeigen
function nextPrint(how = "seen") {
  if (!E || E.stage !== "prints") return;
  const fr = R.frames[E.i];
  if (how === "fav") rate(fr, {flag: 1});
  if (how === "rej") rate(fr, {flag: -1});
  const el = $("#pstage .print:not(.fly)");
  if (el) { el.classList.add("fly", how); setTimeout(() => el.remove(), 560); }
  if (E.i >= R.frames.length - 1) { setTimeout(() => { E.stage = "end"; renderEnvelope(); }, 420); return; }
  E.i++; renderPrint("enter");
}
function prevPrint() {
  if (!E || E.stage !== "prints" || E.i === 0) return;
  E.i--; renderPrint("back");
}

// ---------- 3. Zum Schluss: Kontaktabzug, Negative, Notizen ----------
function sleeveHtml() {
  const f = envFilm(); const kind = f.kind === "Schwarzweiß" ? "bw" : f.kind === "Diafilm" ? "slide" : "neg";
  const edge = `${(f.manufacturer || "").toUpperCase()} ${(f.shortName || f.name).toUpperCase()}`;
  const strips = [];
  for (let i = 0; i < R.frames.length; i += 6) strips.push(R.frames.slice(i, i + 6));
  return `<div class="sleeve ${kind}">${strips.map(s => `<div class="strip35">
      <div class="edge">${s.map(fr => `<span>${esc(edge)} ▸ ${fr.number}</span>`).join("")}</div>
      <div class="frames">${s.map(fr => `<div class="nf"><img src="${esc(fr.thumb)}" alt="" loading="lazy"></div>`).join("")}</div>
      <div class="edge">${s.map(fr => `<span>${fr.number}A</span>`).join("")}</div></div>`).join("")}</div>`;
}
function endHtml() {
  const favs = R.frames.filter(x => x.flag === 1).length;
  const rej = R.frames.filter(x => x.flag === -1).length;
  const env = R.envelope || {};
  return `
    <div class="etable end">
      <div class="etop"><span style="flex:1"></span><button class="btn ghost" data-eclose>${ic("x")}Schließen</button></div>
      <div class="endwrap">
        <div class="endhead"><div class="hand huge">Das war ${esc(envName())}</div>
          <div class="note">${plural(R.frames.length, "Bild", "Bilder")} · ${esc(envFilm().name)} · ${esc(dateRange())}${favs ? ` · ${plural(favs, "Liebling", "Lieblinge")}` : ""}${rej ? ` · ${rej} aussortiert` : ""}</div></div>
        <div class="endgrid">
          <a class="contact" href="${esc(R.contact)}" target="_blank" title="Kontaktabzug groß öffnen"><img src="${esc(R.contact)}" alt="Kontaktabzug"></a>
          <div class="endside">
            <div class="notecard">
              <label>Wo warst du?</label><input type="text" id="eplace" class="hand" value="${esc(env.place || "")}" placeholder="z. B. Lissabon, Sommer 2026" maxlength="80">
              <label>Notiz</label><textarea id="enote" class="hand" rows="3" placeholder="Was du nicht vergessen willst …" maxlength="400">${esc(env.note || "")}</textarea>
              <div class="note" id="esaved">Steht dann auf dem Umschlag.</div>
            </div>
            <div class="sleevelab">Negative</div>
            ${sleeveHtml()}
          </div>
        </div>
        <div class="endactions">
          <button class="btn" data-eagain>${ic("redo")}Nochmal durchblättern</button>
          <button class="btn" data-eclose>${ic("grid")}Alle im Raster</button>
          ${favs ? `<button class="btn" data-efavs>${ic("heart")}Lieblinge ansehen (${favs})</button>
          <button class="btn primary" data-ephotos>${ic("photos")}Lieblinge in die Fotos-App</button>` : ""}
        </div>
      </div>
    </div>`;
}

function renderEnvelope(fromEnvelope) {
  const el = $("#envelope"); if (!E) return;
  el.innerHTML = E.stage === "closed" ? envelopeHtml() : E.stage === "prints" ? printsHtml() : endHtml();
  $$("[data-eclose]", el).forEach(b => b.onclick = closeEnvelope);
  const env = $("[data-eopen]", el); if (env) env.onclick = openFlap;
  if (E.stage === "prints") {
    renderPrint(fromEnvelope ? "rise" : "enter");
    $("[data-eend]", el).onclick = () => { E.stage = "end"; renderEnvelope(); };
    $("#pstage").onclick = (e) => { if (e.target.closest(".print")) nextPrint(); };
  }
  if (E.stage === "end") {
    $("[data-eagain]", el).onclick = () => { E.stage = "prints"; E.i = 0; renderEnvelope(); };
    const fv = $("[data-efavs]", el); if (fv) fv.onclick = () => { $("#envelope").hidden = true; E = null; filter = "picks"; cur = 0; render(); };
    const ph = $("[data-ephotos]", el); if (ph) ph.onclick = async () => {
      const nums = R.frames.filter(x => x.flag === 1).map(x => x.number);
      toast("Übergebe an die Fotos-App …");
      const r = await api("/api/export", {roll: R.id, numbers: nums, target: "photos"});
      toast(r.ok ? r.message : r.error, {err: !r.ok});
    };
    let h = null;
    const save = () => { clearTimeout(h); h = setTimeout(async () => {
      const r = await api("/api/envelope", {roll: R.id, place: $("#eplace").value, note: $("#enote").value});
      if (r.ok) { R.envelope = r.envelope; $("#esaved").textContent = "Gespeichert."; lastSig = ""; refresh(); }
    }, 500); };
    $("#eplace").oninput = save; $("#enote").oninput = save;
  }
}

document.addEventListener("keydown", (e) => {
  if (!E || $("#envelope").hidden || e.target.matches("input, select, textarea")) return;
  const k = e.key;
  if (k === "Escape") closeEnvelope();
  else if (E.stage === "closed" && (k === " " || k === "Enter")) openFlap();
  else if (E.stage === "prints" && (k === "ArrowRight" || k === " ")) nextPrint();
  else if (E.stage === "prints" && k === "ArrowLeft") prevPrint();
  else if (E.stage === "prints" && k === "ArrowUp") nextPrint("fav");
  else if (E.stage === "prints" && k === "ArrowDown") nextPrint("rej");
  else if (E.stage === "prints" && k >= "0" && k <= "5") {
    const fr = R.frames[E.i]; rate(fr, {rating: +k});
    const c = $("#pstage .print:not(.fly) .pstars"); if (c) c.innerHTML = fr.rating ? stars(fr.rating) : "";
  }
  else return;
  e.preventDefault(); e.stopImmediatePropagation();
}, true);
