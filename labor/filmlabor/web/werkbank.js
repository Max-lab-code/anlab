"use strict";
// Filmlabor – Labor-Werkbank: ein Bild Schritt für Schritt vom Licht der Szene bis zum
// fertigen Abzug, mit den Reglern eines echten Labors und den Kurven, die dahinter stehen.
// Rechnung: werkbank.py. Öffnen: Lupe → „In der Werkbank“ (Taste W) oder Seitenleiste.
//
// Aufbau: Kopfzeile · Werkzeugzeile (Stationen, Fortschritt, Zoom) · Bild · rechte Spalte
// „Labor“ (Station, Kurven, Regler). Ausführliche Erklärungen stehen als Hinweise
// (data-tip) an Stationen, Reglern, Kurven und Bedienelementen.

let W = null;   // Zustand der Werkbank, siehe openWerkbank()
const WB_DEFAULT_STUFE = "scan";
const fmtN = (v, d = 1) => Number(v).toFixed(d).replace(".", I18N.lang === "en" ? "." : ",");   // Englisch: Dezimalpunkt
const sgn = (v, d = 1) => `${v > 0 ? "+" : v < 0 ? "−" : "±"}${fmtN(Math.abs(v), d)}`;

// ---------- Erklärungen (Hinweise beim Darüberfahren) ----------
const WB_TIP = {
  stationen: {
    motiv: ["Motiv", "Das Licht der Szene, wie es durchs Objektiv auf den Film fällt, noch ganz ohne Film. Gerechnet aus dem RAW Ihrer Kamera.\n\nDas Labor nimmt schon hier einen Teil eines Farbstichs heraus (Farbausgleich wie im Minilab). Helle Stellen sind abgeschnitten; der Film geht mit ihnen viel weicher um."],
    belichtung: ["Belichtung: das latente Bild", "Im Film liegen drei Schichten mit Silberhalogenid-Kristallen übereinander: oben blauempfindlich, darunter ein Gelbfilter, dann grün- und rotempfindlich. Licht verändert die Kristalle, zu sehen ist noch nichts.\n\nHell = viel Licht. Rote Dinge sind nur in der Rotschicht hell, blaue nur in der Blauschicht. So zerlegt der Film die Farben.\n\nLicht, das an der Rückseite des Films zurückgeworfen wird, belichtet die Rotschicht ein zweites Mal: der Lichthof um helle Lampen."],
    entwicklung: ["Entwicklung: die Farbstoffe", "Der Farbentwickler macht aus belichteten Kristallen metallisches Silber. Der verbrauchte Entwickler verbindet sich mit Farbkupplern zu Farbstoff: Gelb in der Blauschicht, Purpur in der Grünschicht, Blaugrün in der Rotschicht.\n\nDIR-Kuppler geben dabei Hemmstoffe ab, die die Nachbarschichten bremsen. Das trennt die Farben und betont Kanten.\n\nZum Schluss wird das Silber gebleicht und herausgelöst; es bleiben nur die Farbstoffwolken. Ihre Körnigkeit ist das Filmkorn."],
    negativ: ["Negativ", "Das fertige Negativ: hell und dunkel vertauscht, jede Farbe in ihrer Gegenfarbe.\n\nDie orange Grundfärbung ist die Farbmaske: farbige Kuppler, die die unerwünschten Nebenfarben der Farbstoffe ausgleichen. Ohne sie wären die Farben im Abzug schmutzig. Beim Abzug wird sie mit dem Filterkopf herausgefiltert."],
    dia: ["Dia", "Diafilm wird umkehrentwickelt: Zuerst entsteht ein Schwarzweiß-Negativ, dann wird der Rest belichtet und farbig entwickelt. Wo viel Licht war, bleibt wenig Farbstoff. Das Dia ist direkt das fertige Bild, ohne Abzug."],
    vergroesserer: ["Vergrößerer", "Eine Halogenlampe leuchtet durch den Filterkopf (Gelb, Purpur, Blaugrün) und das Negativ auf das Fotopapier.\n\nMit den Filtern stellt man die Farbe ein, mit der Belichtungszeit die Helligkeit. Faustregel: Hat der Abzug einen Farbstich, gibt man mehr Filter in genau dieser Farbe.\n\nDas Bild zeigt, wie das projizierte Licht auf dem Grundbrett aussieht."],
    abzug: ["Abzug", "Das Fotopapier hat wieder drei Schichten und bildet aus dem Negativ ein Positiv. Es ist viel kontrastreicher als der Film: Das flache Negativ wird so zu einem kräftigen Bild.\n\nAngesehen unter Normlicht (D50) und bezogen auf ein perfekt weißes Blatt; das Papierweiß wirkt deshalb leicht grau."],
    scan: ["Scan", "Der Abzug wird gescannt wie im Labor: Papierweiß wird zum hellen Weiß der Datei, dazu Schärfung und Korn. Das ist das fertige Bild."],
  },
  kurven: {
    film: ["Kennlinie des Films", "Wie dicht jede Schicht bei welcher Belichtung wird (Dichte: 1 = ein Zehntel des Lichts kommt durch, 2 = ein Hundertstel).\n\nLinks die Schatten, rechts die Lichter. Der flache Anfang heißt Fuß, der gerade Teil bestimmt den Kontrast (Gradation), oben folgt die Schulter.\n\nDie Schichten liegen beim Negativ übereinander, weil die orange Maske sie verschieden dicht macht.\n\nRegler „Entwicklung“ macht die Kurve steiler oder flacher, „Belichtung“ schiebt die Szene auf der Kurve nach links oder rechts."],
    papier: ["Kennlinie des Fotopapiers", "Wie dunkel das Papier bei welcher Belichtung wird. Papier ist viel steiler als Film.\n\nDie Punkte zeigen, wo die Graustufen der Szene von −6 bis +4 Blenden landen: Dunkle Szenenteile machen das Negativ dünn, das Papier bekommt viel Licht und wird dunkel.\n\nLängere Belichtungszeit schiebt alle Punkte nach rechts (dunkler), ein Farbfilter nur die Punkte einer Farbe. Landen Punkte im flachen Teil, gehen dort Details verloren. Hohle Punkte: Vorgabe."],
    gesamt: ["Gesamtkurve", "Die ganze Kette in einer Kurve: Graustufe der Szene → Helligkeit im fertigen Scan, je Farbkanal.\n\nFlach links = tiefe, ruhige Schatten; flach rechts = sanft auslaufende Lichter; steil in der Mitte = viel Kontrast. Laufen die drei Kanäle auseinander, hat das Bild dort einen Farbstich, z. B. kühle Schatten oder warme Lichter."],
    empf: ["Spektrale Empfindlichkeit", "Für welches Licht jede Schicht empfindlich ist, über die Wellenlänge (Farbe des Lichts).\n\nWo sich die Kurven überlappen, sieht der Film eine Farbe in zwei Schichten; das bestimmt, wie rein er Farbtöne trennt. Kunstlichtfilme sind auf 3200 K abgestimmt, Tageslichtfilme auf etwa 5500 K."],
    farbe: ["Farbstoffe", "Welches Licht die drei Farbstoffe schlucken: Gelb schluckt Blau, Purpur Grün, Blaugrün Rot.\n\nKein Farbstoff ist perfekt: Purpur schluckt auch etwas Blau, Blaugrün etwas Grün und Blau. Beim Negativ gleicht die orange Maske das aus."],
  },
  ui: {
    engine: "Welche Simulation rechnet. Eigene: nach den Datenblättern der Hersteller, alles nachvollziehbar. spektrafilm: das Modell, mit dem das Labor sonst entwickelt (Farben von spektrafilm, Korn und Schärfe vom Labor). Vergleich: beide nebeneinander mit denselben Reglern.",
    film: "Der Film, mit dem das Bild aufgenommen „wird“. Jeder Film hat eigene Kennlinien, Empfindlichkeiten und Farbstoffe aus seinem Datenblatt. Das RAW bleibt dasselbe.",
    size: "Rechengröße (lange Bildseite). 1000 px ist am schnellsten; größere Stufen bis zur vollen Auflösung zeigen beim Zoomen mehr Details wie Korn, dauern aber länger. Regler des Vergrößerers und des Papiers sind auch groß schnell.",
    reset: "Alle Regler zurück auf die Werte des Films.",
    labor: "Rechte Spalte mit Station, Kurven und Reglern ein- oder ausblenden (Taste R).",
    pick: "Ein anderes Bild aus dem Filmarchiv in die Werkbank legen.",
    zoom: "Mausrad zoomt an der Stelle der Maus, Ziehen verschiebt, Doppelklick wechselt zwischen ganzem Bild und 100 %. Der Zoom gilt für alle Bilder der Station zugleich.",
    schieber: "Schieber: Ziehen bewegt die Trennlinie (links Eigene, rechts spektrafilm). Shift + Ziehen verschiebt den Ausschnitt.",
  },
};

// Regler je Station
const WB_STATIONEN = [
  {titel: "Aufnahme", regler: [
    {k: "aufnahme_ev", name: "Belichtung", min: -3, max: 3, step: 0.1, ends: ["weniger Licht", "mehr Licht"], fmt: v => `${sgn(v)} Bl.`,
     tip: "Wie viel Licht der Film bei der Aufnahme bekommt, gegenüber dem Belichtungsmesser. +1 Blende = doppelt so viel Licht.\n\nNegativfilm verträgt Überbelichtung gut (dichteres Negativ, feineres Korn, Zeichnung in den Schatten), Unterbelichtung schlecht (dünnes Negativ, graue Schatten). Im Diagramm „Film“ wandert die Szene auf der Kennlinie."},
    {k: "lichthof", name: "Lichthof", min: 0, max: 4, step: 0.1, ends: ["keiner", "stark"], fmt: v => `${fmtN(v)} ×`,
     tip: "Helles Licht geht durch den Film, wird an der Rückseite reflektiert und belichtet die Rotschicht ein zweites Mal: rote Säume um Lampen. Normale Filme haben dagegen eine Schutzschicht; CineStill nicht, daher sein typischer roter Schein."}]},
  {titel: "Entwicklung", regler: [
    {k: "entwicklung", name: "Entwicklung", min: 0.7, max: 1.5, step: 0.05, ends: ["Pull · weicher", "Push · härter"], fmt: v => `${fmtN(v, 2)} ×`,
     tip: "Entwicklungszeit. Länger entwickeln (Push) macht das Negativ dichter und kontrastreicher; üblich, wenn ein Film bewusst unterbelichtet wurde. Kürzer (Pull) macht es weicher.\n\nIm Diagramm „Film“ wird die Kennlinie steiler oder flacher."},
    {k: "farbtrennung", name: "Farbtrennung", min: 0, max: 2.5, step: 0.1, ends: ["blass", "kräftig"], fmt: v => `${fmtN(v)} ×`,
     tip: "Stärke der DIR-Kuppler (Development Inhibitor Release). Wo eine Schicht viel Farbstoff bildet, bremsen sie die anderen Schichten: Farben werden reiner und kräftiger, Kanten etwas betont. 0 = keine Hemmung, die Farben vermischen sich und werden blass."},
    {k: "korn", name: "Korn", min: 0, max: 3, step: 0.1, ends: ["aus", "grob"], fmt: v => v === 0 ? "aus" : `${fmtN(v)} ×`,
     tip: "Körnigkeit. Der Farbstoff bildet sich in Wolken um einzelne Silberkörner; empfindliche Filme haben größere Körner. Sichtbar als feines, lebendiges Rauschen, am stärksten in den Mitteltönen. Gut zu sehen mit 2000 px und Zoom 100 %."}]},
  {titel: "Vergrößerer", abzug: true, regler: [
    {k: "filter_y", name: "Gelbfilter", min: -40, max: 40, step: 1, ends: ["gelber", "blauer"], fmt: v => `${sgn(v, 0)} CC`,
     tip: "Gelbfilter im Filterkopf nimmt blaues Licht weg. Weniger Blau auf dem Papier bedeutet weniger Gelb im Abzug: Mehr Gelbfilter macht den Abzug blauer.\n\nCC = Farbkorrektur-Einheit, 10 CC entsprechen 0,1 Dichte. 5 CC sind ein deutlich sichtbarer Schritt."},
    {k: "filter_m", name: "Purpurfilter", min: -40, max: 40, step: 1, ends: ["purpurner", "grüner"], fmt: v => `${sgn(v, 0)} CC`,
     tip: "Purpurfilter nimmt grünes Licht weg: weniger Purpur im Abzug, er wird grüner. Hat der Abzug einen Purpurstich, gibt man mehr Purpurfilter."},
    {k: "filter_c", name: "Blaugrünfilter", min: -40, max: 40, step: 1, ends: ["blaugrüner", "röter"], fmt: v => `${sgn(v, 0)} CC`,
     tip: "Blaugrünfilter nimmt rotes Licht weg: weniger Blaugrün, der Abzug wird röter. In echten Laboren wird er selten benutzt; man nimmt stattdessen weniger Gelb und Purpur."},
    {k: "abzug_ev", name: "Belichtungszeit", min: -3, max: 3, step: 0.1, ends: ["dunkler", "heller"], fmt: v => v === 0 ? "Normzeit" : `${sgn(v)} Bl.`,
     tip: "Belichtungszeit des Abzugs, in Blenden. Kürzer belichten = weniger Licht aufs Papier = heller. Beim Negativ-Positiv-Verfahren ist das umgekehrt zur Aufnahme! +1 Blende heller = halbe Zeit."}]},
];
const WB_REGLER = WB_STATIONEN.flatMap(s => s.regler);
const WB_TIP_PAPIER = "Fotopapier. Jedes hat eigene Kennlinie und Farbstoffe:\n• Portra Endura: weich, für Haut\n• Supra Endura: neutral, Minilab\n• Ultra Endura: kräftige Farben\n• Endura Premier: Allrounder\n• Fuji Crystal Archive: zu Fuji-Filmen\n• Kodak 2383: Kinokopie für die Projektion, sehr kontrastreich";
const WB_TIP_AUSGLEICH = "Labore messen jedes Negativ und gleichen eine Fehlbelichtung bei der Abzugsbelichtung aus. Ausgeschaltet sieht man, wie das Negativ ohne diesen Ausgleich abgezogen aussehen würde.";

// ---------- Öffnen ----------
async function openWerkbank(f) {
  wbTipInit();
  const el = $("#werkbank");
  el.hidden = false;
  if (!W || !W.info) {
    el.innerHTML = `<div class="wloading"><div class="wcard"><i class="spin lg"></i><b>Labor-Werkbank wird vorbereitet</b>
      <span class="note">Filme und Papiere werden geladen …</span></div></div>`;
    let info;
    try { info = await api("/api/werkbank/info"); } catch (e) { info = null; }
    if (!info || !info.films) { el.innerHTML = ""; el.hidden = true; toast("Die Werkbank konnte nicht geladen werden.", {err: true}); return; }
    W = {info};
  }
  const films = W.info.films.map(x => x.id);
  if (f) {
    if (W.roll !== R.id || W.n !== f.number) { W.res = null; W.res2 = null; W.err = null; }
    W.roll = R.id; W.rollTitle = R.title; W.n = f.number;
    W.film = films.includes(R.film_id) ? R.film_id : (W.film && films.includes(W.film) ? W.film : "portra400");
  }
  if (!W.film || !films.includes(W.film)) W.film = films.includes("portra400") ? "portra400" : films[0];
  W.engine = W.engine || "eigen";
  if (!W.size) { let v = 0; try { v = +localStorage.getItem("wbSize"); } catch (e) { v = 0; } W.size = v || 2000; }
  W.z = W.z || {s: 1, fx: 0, fy: 0};
  if (W.hideSide === undefined) { try { W.hideSide = localStorage.getItem("wbHideSide") === "1"; } catch (e) { W.hideSide = false; } }
  W.regler = W.regler || {...W.info.regler};
  W.stufe = W.stufe || WB_DEFAULT_STUFE;
  W.pick = !W.roll;
  wbRender();
  if (W.roll) wbRun();
}
function closeWerkbank() { $("#werkbank").hidden = true; wbTipHide(); }

function wbFilm() { return W.info.films.find(x => x.id === W.film) || {}; }
function wbStufe() { return W.res && (W.res.stufen.find(s => s.key === W.stufe) || W.res.stufen[W.res.stufen.length - 1]); }
const tipAttr = (title, text) => `data-tip="${esc(text)}"${title ? ` data-tip-title="${esc(title)}"` : ""}`;
const infoDot = (title, text) => `<i class="winfo-dot" ${tipAttr(title, text)}>i</i>`;

// ---------- Ganze Ansicht ----------
function wbRender() {
  const el = $("#werkbank");
  const film = wbFilm();
  const groups = {};
  for (const x of W.info.films) (groups[x.custom ? "Eigene Filme" : x.kind === "dia" ? "Diafilm" : "Negativfilm"] ||= []).push(x);
  el.innerHTML = `
    <header class="wbar">
      <button class="btn ghost icon" data-wclose ${tipAttr("", "Zurück zum Labor (Esc)")}>${ic("back")}</button>
      <div class="ctitle"><b>Labor-Werkbank</b><span class="note">${W.roll ? `${esc(W.rollTitle)} · Bild ${W.n}` : "Noch kein Bild gewählt"}</span></div>
      <button class="btn ghost" data-wpick ${tipAttr("", WB_TIP.ui.pick)}>${ic("image")}Bild wählen</button>
      <span style="flex:1"></span>
      ${W.info.spektrafilm ? `<div class="seg" ${tipAttr("Simulation", WB_TIP.ui.engine)}>
        <button data-weng="eigen" class="${W.engine === "eigen" ? "on" : ""}">Eigene</button>
        <button data-weng="spektrafilm" class="${W.engine === "spektrafilm" ? "on" : ""}">spektrafilm</button>
        <button data-weng="vergleich" class="${W.engine === "vergleich" ? "on" : ""}">Vergleich</button></div>` : ""}
      <select data-wfilm ${tipAttr("Film", WB_TIP.ui.film)}>${Object.entries(groups).map(([g, xs]) => `<optgroup label="${esc(g)}">${xs.map(x =>
        `<option value="${esc(x.id)}" ${x.id === W.film ? "selected" : ""} ${W.engine !== "eigen" && !x.sf ? "disabled" : ""}>${esc(x.name)}${W.engine !== "eigen" && !x.sf ? " (nur Eigene)" : ""}</option>`).join("")}</optgroup>`).join("")}</select>
      <select data-wsize class="narrow" ${tipAttr("Rechengröße", WB_TIP.ui.size)}>
        ${[[1000, "1000 px"], [2000, "2000 px"], [3000, "3000 px"], [4000, "4000 px"], [6000, "Voll"]].map(([v, t]) =>
          `<option value="${v}" ${W.size === v ? "selected" : ""}>${t}</option>`).join("")}</select>
      <button class="btn ghost icon" data-wreset ${tipAttr("", WB_TIP.ui.reset)}>${ic("redo")}</button>
      <button class="btn ${W.hideSide ? "" : "on"}" data-wside ${tipAttr("", WB_TIP.ui.labor)}>${ic("slider")}Labor</button>
    </header>
    <section class="wmain">${W.pick ? `<div class="wpick"></div>` : wbMainHtml()}</section>
    <aside class="wside"><div class="winfo">${wbInfoHtml()}</div><div class="wregler">${wbReglerHtml(film.kind === "dia")}</div></aside>`;
  el.classList.toggle("noside", !!W.hideSide);
  $("[data-wclose]", el).onclick = closeWerkbank;
  $("[data-wside]", el).onclick = wbToggleSide;
  $("[data-wsize]", el).onchange = (e) => { W.size = +e.target.value; try { localStorage.setItem("wbSize", W.size); } catch (err) { /* ohne Speicher */ } wbRun(); };
  $("[data-wpick]", el).onclick = () => { W.pick = !W.pick || !W.roll; wbRender(); };
  $("[data-wfilm]", el).onchange = (e) => { W.film = e.target.value; W.regler.papier = null; wbRender(); wbRun(); };
  $$("[data-weng]", el).forEach(b => b.onclick = () => {
    W.engine = b.dataset.weng;
    if (W.engine !== "eigen" && !film.sf) W.film = "portra400";
    W.res2 = null; wbRender(); wbRun(); });
  $("[data-wreset]", el).onclick = () => { W.regler = {...W.info.regler}; wbRender(); wbRun(); };
  if (W.pick) wbPicker($(".wpick", el)); else wbBindMain();
  wbBindInfo();
  wbBindRegler();
  wbBusyUpdate();
}

// Bildbereich und Station/Kurven neu zeichnen (die Regler bleiben stehen)
function wbRefresh() {
  const main = $("#werkbank .wmain");
  if (main && !W.pick) { main.innerHTML = wbMainHtml(); wbBindMain(); }
  const info = $("#werkbank .winfo");
  if (info) { info.innerHTML = wbInfoHtml(); wbBindInfo(); }
  wbBusyUpdate();
}
function wbGoStufe(key) { W.stufe = key; W.tab = null; wbRefresh(); }
function wbStationTip(key) {
  const k = key === "negativ" && W.res && W.res.dia ? "dia" : key;
  return WB_TIP.stationen[k] || ["", ""];
}

// ---------- Werkzeugzeile und Bild ----------
function wbMainHtml() {
  const status = `<div class="wstatus" hidden></div>`;
  if (!W.res && W.err && !W.busy) return `<div class="wtools empty">${status}</div>
    <div class="wloading"><div class="wcard"><b>Das Bild konnte nicht entwickelt werden.</b>
      <span class="note">${esc(W.err)}</span><button class="btn" data-wretry>Nochmal versuchen</button></div></div>`;
  if (!W.res) return `<div class="wtools empty">${status}<div class="wprog"><div></div></div></div>
    <div class="wloading"><div class="wcard"><i class="spin lg"></i><b>Das Labor entwickelt das Bild</b>
      <span class="note">Beim ersten Bild eines Films werden Tabellen vorbereitet; das kann bis zu einer Minute dauern. Danach geht jede Änderung in wenigen Sekunden.</span></div></div>`;
  const st = wbStufe();
  const tabs = W.res.stufen.map((s, i) => { const [t, x] = wbStationTip(s.key);
    return `<button class="${s.key === st.key ? "on" : ""}" data-wst="${s.key}" ${tipAttr(t, x)}><i>${i + 1}</i>${esc(s.titel)}</button>`; }).join("");
  const cmp = W.engine === "vergleich" && W.res2;
  const st2 = cmp ? W.res2.stufen.find(s => s.key === st.key) : null;
  const single = cmp && st2 && st.bilder.length === 1 && st2.bilder.length === 1;
  const mode = single ? (W.cmp || "nebeneinander") : "nebeneinander";
  let imgs, cls = "";
  if (!cmp) {
    if (st.bilder.length === 1) imgs = wz(st.bilder[0].url);
    else { cls = "cap"; imgs = `<div class="wimgs n${st.bilder.length}">${st.bilder.map(b => `<figure>${wz(b.url)}<figcaption>${esc(b.label)}</figcaption></figure>`).join("")}</div>`; }
  } else if (!st2) {
    imgs = `<p class="note">Diese Station gibt es nur in der eigenen Simulation.</p>`;
  } else if (mode === "schieber") {
    imgs = `<div class="wz wwipe" style="--x:${W.wipe ?? 50}%;${wzStyle()}"><img class="zi" src="${esc(st.bilder[0].url)}" alt="" draggable="false">
      <div class="topclip"><img class="zi" src="${esc(st2.bilder[0].url)}" alt="" draggable="false"></div><i class="line"></i>
      <span class="tag l">Eigene</span><span class="tag r">spektrafilm</span></div>`;
  } else if (single) {
    cls = "cap";
    imgs = `<div class="wimgs n2"><figure>${wz(st.bilder[0].url)}<figcaption>Eigene Simulation</figcaption></figure>
      <figure>${wz(st2.bilder[0].url)}<figcaption>spektrafilm</figcaption></figure></div>`;
  } else {
    cls = "rows";
    const row = (s, name) => `<div class="wimgs n${s.bilder.length}">${s.bilder.map(b =>
      `<figure>${wz(b.url)}<figcaption>${name} · ${esc(b.label)}</figcaption></figure>`).join("")}</div>`;
    imgs = row(st, "Eigene") + row(st2, "spektrafilm");
  }
  return `<div class="wtools">
      <div class="wstations">${tabs}</div>
      <span style="flex:1"></span>
      ${status}
      ${single ? `<div class="seg" ${tipAttr("Vergleich", WB_TIP.ui.schieber)}><button data-wcmp="nebeneinander" class="${mode === "nebeneinander" ? "on" : ""}">Nebeneinander</button>
        <button data-wcmp="schieber" class="${mode === "schieber" ? "on" : ""}">Schieber</button></div>` : ""}
      <div class="seg" ${tipAttr("Zoom", WB_TIP.ui.zoom)}>
        <button data-wzoom="fit" class="${W.z.s === 1 ? "on" : ""}">Einpassen</button>
        <button data-wzoom="100">100 %</button><button data-wzoom="200">200 %</button>
        <button data-wzoom="out">−</button><button data-wzoom="in">+</button></div>
      <div class="wprog"><div></div></div>
    </div>
    <div class="wstage ${cls} ${W.busy ? "busy" : ""}">${imgs}</div>`;
}
function wbBindMain() {
  const main = $("#werkbank .wmain");
  if (!main) return;
  $$("[data-wst]", main).forEach(b => b.onclick = () => wbGoStufe(b.dataset.wst));
  const rt = $("[data-wretry]", main); if (rt) rt.onclick = () => { W.err = null; wbRender(); wbRun(); };
  $$("[data-wcmp]", main).forEach(b => b.onclick = () => { W.cmp = b.dataset.wcmp; wbRefresh(); });
  wbBindZoom(main);
}

// ---------- Rechte Spalte: Station und Kurven ----------
const WB_TAB_FOR = {motiv: "empf", belichtung: "empf", entwicklung: "film", negativ: "film", vergroesserer: "papier", abzug: "papier", scan: "gesamt"};
const WB_TABS = [["film", "Film"], ["papier", "Papier"], ["gesamt", "Gesamt"], ["empf", "Empfindl."], ["farbe", "Farbstoffe"]];
function wbInfoHtml() {
  if (!W.res) return `<div class="wcardp"><p class="note">Nach der ersten Rechnung stehen hier die Station, ihre Messwerte und die Kurven des Films.</p></div>`;
  const st = wbStufe();
  const st2 = W.res2 ? W.res2.stufen.find(s => s.key === st.key) : null;
  const [tt, tx] = wbStationTip(st.key);
  const text = `${tx}\n\n${st.text}${st2 && st2.text !== st.text ? `\n\nspektrafilm: ${st2.text}` : ""}`;
  const idx = W.res.stufen.findIndex(s => s.key === st.key) + 1;
  const rows = (s) => s && s.werte.length ? `<dl class="wvals">${s.werte.map(w => { const i = w.indexOf(":");
    return i > 0 ? `<dt>${esc(w.slice(0, i))}</dt><dd>${esc(w.slice(i + 1).trim())}</dd>` : `<dd class="wide">${esc(w)}</dd>`; }).join("")}</dl>` : "";
  const vals = st2 && (st.werte.length || st2.werte.length)
    ? `<div class="wsub">Eigene</div>${rows(st) || `<p class="note">–</p>`}<div class="wsub">spektrafilm</div>${rows(st2) || `<p class="note">–</p>`}` : rows(st);
  const meta = `${fmtN(W.res.sekunden)} s${W.res2 ? ` + ${fmtN(W.res2.sekunden)} s` : ""} · ${W.res.size[0]} × ${W.res.size[1]} px`;
  return `<div class="wcardp">
      <div class="whead"><span class="wnum">${idx}</span><h2>${esc(st.titel)}</h2>${infoDot(tt || st.titel, text)}<span style="flex:1"></span><span class="note">${meta}</span></div>
      ${vals || `<p class="note">Fahren Sie über das ⓘ für die Erklärung dieser Station.</p>`}
    </div>${wbChartsHtml()}`;
}
function wbBindInfo() {
  const box = $("#werkbank .winfo");
  if (!box) return;
  $$("[data-wtab]", box).forEach(b => b.onclick = () => { W.tab = b.dataset.wtab; box.innerHTML = wbInfoHtml(); wbBindInfo(); });
  $$("[data-wksrc]", box).forEach(b => b.onclick = () => { W.ksrc = b.dataset.wksrc; box.innerHTML = wbInfoHtml(); wbBindInfo(); });
}

// Kurven: eine Linie je Schicht bzw. Kanal. Dünn = Vorgabe des Films, kräftig = mit den Reglern.
const WB_LAYER = [["B", "Blau", "#5b8def"], ["G", "Grün", "#38974f"], ["R", "Rot", "#e25c52"]];
const WB_RGB = [["R", "Rot", "#e25c52"], ["G", "Grün", "#38974f"], ["B", "Blau", "#5b8def"]];
const WB_DYE = [["Y", "Gelb", "#b0901c"], ["M", "Purpur", "#e27fc6"], ["C", "Blaugrün", "#1c8aa3"]];
function wbChartsHtml() {
  const src = (W.res2 && W.ksrc === "spektrafilm") ? W.res2 : W.res;
  const k = src.kurven;
  if (!k) return "";
  const avail = WB_TABS.filter(([key]) => k[key]);
  let tab = W.tab || WB_TAB_FOR[wbStufe().key] || "film";
  if (!k[tab]) tab = avail[0][0];
  let chart = "";
  if (tab === "film") {
    chart = wbSvg({xs: k.stops, x: [-8, 6], xlab: "Belichtung der Szene (Blenden, 0 = Mittelgrau)", ylab: "Dichte",
      series: WB_LAYER.map(([s, n, c], i) => ({name: `${n}schicht`, short: s, color: c, y: k.film.jetzt[i], ref: k.film.vorgabe[i]})),
      vlines: [[0, "Mittelgrau"]], unit: "Bl."});
  } else if (tab === "papier") {
    const p = k.papier;
    chart = wbSvg({xs: p.x, xlab: `Belichtung des Papiers (Blenden) · ${p.name}`, ylab: "Dichte des Abzugs",
      series: WB_LAYER.map(([s, n, c], i) => ({name: `${n}schicht`, short: s, color: c, y: p.kurve[i]})),
      points: p.punkte, vlines: [[0, ""]], unit: "Bl."});
  } else if (tab === "gesamt") {
    chart = wbSvg({xs: k.stops, x: [-8, 6], y: [0, 255], xlab: "Belichtung der Szene (Blenden, 0 = Mittelgrau)", ylab: "Helligkeit im Scan",
      series: WB_RGB.map(([s, n, c], i) => ({name: `${n}kanal`, short: s, color: c, y: k.gesamt.jetzt[i], ref: k.gesamt.vorgabe[i]})),
      vlines: [[0, "Mittelgrau"]], unit: "Bl.", digits: 0});
  } else if (tab === "empf") {
    chart = wbSvg({xs: k.empf.wl, x: [380, 780], y: [0, 1.12], xlab: "Wellenlänge (nm)", ylab: "Empfindlichkeit",
      series: WB_LAYER.map(([s, n, c], i) => ({name: `${n}schicht`, short: s, color: c, y: k.empf.y[i]})), unit: "nm", digits: 2, spectrum: true});
  } else {
    const series = WB_DYE.map(([s, n, c], i) => ({name: n, short: s, color: c, y: k.farbe.y[i]}));
    if (k.farbe.maske) { const m = k.farbe.maske, mx = Math.max(...m) || 1; series.push({name: "Maske (Form)", short: "Maske", color: "#8a8680", y: m.map(v => v / mx), dash: "4 3"}); }
    chart = wbSvg({xs: k.farbe.wl, x: [380, 780], y: [0, 1.12], xlab: "Wellenlänge (nm)", ylab: "Dichte (relativ)", series, unit: "nm", digits: 2, spectrum: true});
  }
  const [ct, cx] = WB_TIP.kurven[tab];
  return `<div class="wcardp wcharts">
    <div class="whead"><h2>Kurven</h2>${infoDot(ct, cx)}<span style="flex:1"></span>
      ${W.res2 ? `<div class="seg mini"><button data-wksrc="eigen" class="${src === W.res ? "on" : ""}">Eigene</button><button data-wksrc="spektrafilm" class="${src === W.res2 ? "on" : ""}">spektrafilm</button></div>`
        : `<span class="note">${src.engine === "spektrafilm" ? "spektrafilm" : "eigene Simulation"}</span>`}</div>
    <div class="wtabs">${avail.map(([key, t]) => `<button data-wtab="${key}" class="${key === tab ? "on" : ""}" ${tipAttr(...WB_TIP.kurven[key])}>${t}</button>`).join("")}</div>
    ${chart}</div>`;
}

// Kleines Liniendiagramm als SVG, mit Fadenkreuz und Werten unter dem Diagramm
let wbSvgId = 0;
function wbSvg(o) {
  const Wd = 324, H = 200, ml = 34, mr = 30, mt = 12, mb = 32;
  const xs = o.xs, all = o.series.flatMap(s => [...s.y, ...(s.ref || [])]);
  const pts = o.points ? [0, 1, 2].flatMap(i => [...o.points.jetzt.x[i], ...o.points.vorgabe.x[i]]) : [];
  let [x0, x1] = o.x || [Math.min(...xs), Math.max(...xs)];
  if (o.points) { x0 = Math.max(x0, Math.min(...pts) - 2); x1 = Math.min(x1, Math.max(...pts) + 2); }
  let [y0, y1] = o.y || [0, Math.max(...all) * 1.08];
  const ticks = (a, b, n) => { const st = Math.pow(10, Math.floor(Math.log10((b - a) / n))); const m = [1, 2, 2.5, 5, 10].find(f => (b - a) / (st * f) <= n) * st; const out = []; for (let v = Math.ceil(a / m) * m; v <= b + 1e-9; v += m) out.push(+v.toFixed(6)); return out; };
  const X = v => ml + (v - x0) / (x1 - x0) * (Wd - ml - mr), Y = v => mt + (1 - (v - y0) / (y1 - y0)) * (H - mt - mb);
  const path = (xa, ya) => xa.map((x, i) => (x < x0 - 1e-9 || x > x1 + 1e-9) ? null : `${X(x).toFixed(1)},${Y(Math.max(y0, Math.min(y1, ya[i]))).toFixed(1)}`)
    .filter(Boolean).map((p, i) => (i ? "L" : "M") + p).join("");
  const id = ++wbSvgId;
  let g = "";
  for (const t of ticks(y0, y1, 4)) g += `<line class="grid" x1="${ml}" x2="${Wd - mr}" y1="${Y(t)}" y2="${Y(t)}"/><text class="tick" x="${ml - 5}" y="${Y(t) + 3}" text-anchor="end">${fmtN(t, t % 1 ? 1 : 0)}</text>`;
  for (const t of ticks(x0, x1, 6)) g += `<text class="tick" x="${X(t)}" y="${H - mb + 13}" text-anchor="middle">${t > 0 && o.unit === "Bl." ? "+" : ""}${fmtN(t, t % 1 ? 1 : 0)}</text>`;
  if (o.spectrum) for (let w = 400; w < 700; w += 10) {
    g += `<rect x="${X(w)}" y="${H - mb + 1}" width="${X(w + 10) - X(w) + 0.5}" height="3" fill="hsl(${270 - (w - 400) * 0.9} 70% 50%)"/>`;
  }
  for (const [v, label] of o.vlines || []) if (v >= x0 && v <= x1) g += `<line class="vline" x1="${X(v)}" x2="${X(v)}" y1="${mt}" y2="${H - mb}"/>${label ? `<text class="tick" x="${X(v) + 4}" y="${mt + 8}">${label}</text>` : ""}`;
  let lines = "";
  for (const s of o.series) if (s.ref) lines += `<path class="ref" d="${path(xs, s.ref)}" stroke="${s.color}"/>`;
  for (const s of o.series) lines += `<path class="now" d="${path(xs, s.y)}" stroke="${s.color}" ${s.dash ? `stroke-dasharray="${s.dash}"` : ""}/>`;
  if (o.spectrum) for (const s of o.series) {           // Kennzeichnung über der Spitze
    let i = 0; for (let j = 1; j < xs.length; j++) if (s.y[j] > s.y[i]) i = j;
    lines += `<text class="lab" x="${X(xs[i])}" y="${Y(Math.min(y1, s.y[i])) - 5}" text-anchor="middle">${s.short}</text>`;
  } else {                                              // sonst am Linienende
    const ends = o.series.map(s => { let i = xs.length - 1; while (i > 0 && xs[i] > x1) i--; return {s, y: Y(Math.max(y0, Math.min(y1, s.y[i])))}; }).sort((a, b) => a.y - b.y);
    for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 11) ends[i].y = ends[i - 1].y + 11;
    for (const e of ends) lines += `<circle cx="${Wd - mr + 6}" cy="${e.y}" r="3" fill="${e.s.color}"/><text class="lab" x="${Wd - mr + 12}" y="${e.y + 3.5}">${e.s.short}</text>`;
  }
  if (o.points) {
    const P = o.points;
    for (let c = 0; c < 3; c++) for (let j = 0; j < P.stops.length; j++) {
      lines += `<circle class="pt ref" cx="${X(P.vorgabe.x[c][j])}" cy="${Y(P.vorgabe.y[c][j])}" r="4" stroke="${WB_LAYER[c][2]}"/>`;
      lines += `<circle class="pt" cx="${X(P.jetzt.x[c][j])}" cy="${Y(P.jetzt.y[c][j])}" r="4" fill="${WB_LAYER[c][2]}"/>`;
    }
    for (let j = 0; j < P.stops.length; j++) {
      if (![0, P.stops.length - 1].includes(j) && P.stops[j] !== 0) continue;
      lines += `<text class="tick" x="${X(P.jetzt.x[1][j]) - 7}" y="${Y(P.jetzt.y[1][j]) + 3}" text-anchor="end">${P.stops[j] > 0 ? "+" : ""}${P.stops[j]}</text>`;
    }
  }
  const legend = o.series.map(s => `<span><i style="background:${s.color}"></i>${esc(s.name)}</span>`).join("") +
    (o.series.some(s => s.ref) ? `<span><i class="thin"></i>Vorgabe</span>` : "") +
    (o.points ? `<span><i class="hollow"></i>Vorgabe</span>` : "");
  setTimeout(() => {
    const svg = document.getElementById("wchart" + id); if (!svg) return;
    const tip = svg.parentNode.querySelector(".wtip"), cross = svg.querySelector(".cross");
    const hide = () => { cross.style.display = "none"; tip.innerHTML = `<span class="note">Maus über das Diagramm: Werte ablesen</span>`; };
    svg.onmousemove = (e) => {
      const r = svg.getBoundingClientRect(), px = (e.clientX - r.left) / r.width * Wd;
      const xv = x0 + (px - ml) / (Wd - ml - mr) * (x1 - x0);
      if (xv < x0 || xv > x1) return hide();
      let i = 0; for (let q = 1; q < xs.length; q++) if (Math.abs(xs[q] - xv) < Math.abs(xs[i] - xv)) i = q;
      cross.setAttribute("x1", X(xs[i])); cross.setAttribute("x2", X(xs[i])); cross.style.display = "";
      tip.innerHTML = `<b>${o.unit === "Bl." && xs[i] > 0 ? "+" : ""}${fmtN(xs[i], o.unit === "nm" ? 0 : 1)} ${o.unit}</b>` +
        o.series.map(s => `<span><i style="background:${s.color}"></i>${fmtN(s.y[i], o.digits ?? 2)}${s.ref ? `<em> / ${fmtN(s.ref[i], o.digits ?? 2)}</em>` : ""}</span>`).join("");
    };
    svg.onmouseleave = hide; hide();
  }, 0);
  return `<div class="wchart"><svg id="wchart${id}" viewBox="0 0 ${Wd} ${H}" role="img" aria-label="${esc(o.ylab)} über ${esc(o.xlab)}">
      ${g}<line class="axis" x1="${ml}" x2="${Wd - mr}" y1="${H - mb}" y2="${H - mb}"/>
      ${lines}<line class="cross" y1="${mt}" y2="${H - mb}" style="display:none"/>
      <text class="axl" x="${(ml + Wd - mr) / 2}" y="${H - 4}" text-anchor="middle">${esc(o.xlab)}</text>
      <text class="axl" transform="translate(9 ${(mt + H - mb) / 2}) rotate(-90)" text-anchor="middle">${esc(o.ylab)}</text></svg>
    <div class="wtip"></div><div class="wlegend">${legend}</div></div>`;
}

// ---------- Regler ----------
function wbReglerHtml(dia) {
  const r = W.regler, film = wbFilm();
  const slider = (d) => {
    const def = W.info.regler[d.k];
    return `<div class="wreg ${r[d.k] !== def ? "changed" : ""}" data-wk="${d.k}">
      <div class="wl"><span class="wname">${esc(d.name)}${infoDot(d.name, d.tip)}</span>
        <button class="wrst" data-wrst="${d.k}" ${tipAttr("", "Zurück auf den Wert des Films (auch Doppelklick auf den Regler)")}>${ic("redo")}</button>
        <b data-wv="${d.k}">${esc(d.fmt(r[d.k]))}</b></div>
      <div class="wrange"><input type="range" min="${d.min}" max="${d.max}" step="${d.step}" value="${r[d.k]}" data-wr="${d.k}">
        <span class="wdef" style="left:calc(${100 * (def - d.min) / (d.max - d.min)}% + ${7 - 14 * (def - d.min) / (d.max - d.min)}px)"></span></div>
      <div class="wends"><span>${esc(d.ends[0])}</span><span>${esc(d.ends[1])}</span></div></div>`;
  };
  return WB_STATIONEN.map(s => {
    if (s.abzug && dia) return `<div class="wcardp"><div class="whead"><h2>${esc(s.titel)}</h2></div><p class="note">Ein Dia wird nicht vergrößert: Es ist schon das fertige Bild und wird direkt gescannt.</p></div>`;
    const papier = s.abzug ? `<div class="wreg"><div class="wl"><span class="wname">Fotopapier${infoDot("Fotopapier", WB_TIP_PAPIER)}</span></div>
        <select data-wpapier>${W.info.papers.map(p => `<option value="${esc(p.id)}" ${(r.papier || film.papier) === p.id ? "selected" : ""}>${esc(p.name)}${p.id === film.papier ? " · zum Film" : ""}</option>`).join("")}</select></div>
      <label class="wswitch"><input type="checkbox" data-wausgleich ${r.ausgleich ? "checked" : ""}><span></span>Labor gleicht Fehlbelichtung aus${infoDot("Belichtungsausgleich", WB_TIP_AUSGLEICH)}</label>` : "";
    return `<div class="wcardp"><div class="whead"><h2>${esc(s.titel)}</h2></div>${s.regler.map(slider).join("")}${papier}</div>`;
  }).join("") + `<p class="note wfoot">Die Werkbank rechnet eine verkleinerte Fassung; das fertige Bild im Filmarchiv ändert sich dadurch nicht.</p>`;
}
function wbFill(inp) {                     // Füllung zwischen Vorgabe und aktuellem Wert
  const d = WB_REGLER.find(x => x.k === inp.dataset.wr);
  const p = (v) => 100 * (v - d.min) / (d.max - d.min);
  const a = p(Math.min(+inp.value, W.info.regler[d.k])), b = p(Math.max(+inp.value, W.info.regler[d.k]));
  inp.style.setProperty("--a", a + "%"); inp.style.setProperty("--b", b + "%");
}
function wbBindRegler() {
  const box = $("#werkbank .wregler");
  if (!box) return;
  $$("[data-wr]", box).forEach(inp => {
    const d = WB_REGLER.find(x => x.k === inp.dataset.wr);
    wbFill(inp);
    inp.oninput = () => {
      const v = +inp.value; W.regler[d.k] = v;
      $(`[data-wv="${d.k}"]`, box).textContent = d.fmt(v);
      inp.closest(".wreg").classList.toggle("changed", v !== W.info.regler[d.k]);
      wbFill(inp); wbSchedule();
    };
    inp.ondblclick = () => wbResetOne(d.k);
  });
  $$("[data-wrst]", box).forEach(b => b.onclick = () => wbResetOne(b.dataset.wrst));
  const aus = $("[data-wausgleich]", box); if (aus) aus.onchange = () => { W.regler.ausgleich = aus.checked; wbRun(); };
  const pap = $("[data-wpapier]", box); if (pap) pap.onchange = () => { W.regler.papier = pap.value; wbRun(); };
}
function wbResetOne(k) {
  W.regler[k] = W.info.regler[k];
  const box = $("#werkbank .wregler");
  box.innerHTML = wbReglerHtml(wbFilm().kind === "dia"); wbBindRegler(); wbRun();
}

// ---------- Rechnen und Fortschritt ----------
function wbSchedule() { clearTimeout(wbSchedule.t); wbSchedule.t = setTimeout(wbRun, 350); }
async function wbRun() {
  if (!W || !W.roll) return;
  if (W.busy) { W.pending = true; wbBusyUpdate(); return; }
  W.busy = true; W.pick = false;
  const stage = $("#werkbank .wstage"); if (stage) stage.classList.add("busy"); else if (!$("#werkbank .wmain .wtools")) wbRender();
  const engines = W.engine === "vergleich" ? ["eigen", "spektrafilm"] : [W.engine];
  const label = {eigen: "Eigene Simulation", spektrafilm: "spektrafilm"};
  W.job = {steps: engines.map(e => ({label: label[e], est: (W.lastSec || {})[`${e}|${W.size}|${W.film}`] ?? (W.lastSec || {})[`${e}|${W.size}`]})), cur: 0, t0: Date.now()};
  clearInterval(wbRun.timer); wbRun.timer = setInterval(wbBusyUpdate, 200);
  const results = [];
  for (let i = 0; i < engines.length; i++) {
    W.job.cur = i; W.job.steps[i].t0 = Date.now(); wbBusyUpdate();
    let r;
    try { r = await api("/api/werkbank", {roll: W.roll, n: W.n, film: W.film, regler: W.regler, engine: engines[i], size: W.size}); }
    catch (e) { r = {ok: false, error: String(e)}; }
    W.job.steps[i].sec = r.sekunden ?? (Date.now() - W.job.steps[i].t0) / 1000;
    if (r.ok !== false) { (W.lastSec ||= {})[`${engines[i]}|${W.size}`] = r.sekunden; W.lastSec[`${engines[i]}|${W.size}|${W.film}`] = r.sekunden; }
    results.push(r);
    if (r.ok === false) break;
  }
  // Bilder der gezeigten Station erst laden, dann tauschen: Der Server rechnet sie erst beim Abruf.
  if (!results.some(x => x && x.ok === false)) await wbPreload(results);
  clearInterval(wbRun.timer);
  W.busy = false; W.job = null;
  const bad = results.find(x => x && x.ok === false);
  W.err = bad ? (bad.error || "Die Werkbank konnte nicht rechnen.") : null;   // ohne Ergebnis: Grund statt endlos „entwickelt“
  if (bad) toast(W.err, {err: true});
  else { W.res = results[0]; W.res2 = results[1] || null; W.regler = {...W.regler, ...W.res.regler}; }
  if ($("#werkbank").hidden) return;
  if (W.pending) { W.pending = false; wbRun(); }
  if (!$("#werkbank .wmain .wstations") && W.res) wbRender(); else wbRefresh();
  const pap = $("#werkbank [data-wpapier]"); if (pap && W.res) pap.value = W.res.regler.papier;
}
function wbPreload(results) {
  const urls = results.flatMap(res => { const st = res.stufen.find(s => s.key === W.stufe) || res.stufen[res.stufen.length - 1];
    return st.bilder.map(b => b.url); });
  return Promise.all(urls.map(u => new Promise(ok => { const im = new Image(); im.onload = im.onerror = ok; im.src = u; })));
}
function wbBusyUpdate() {
  const status = $("#werkbank .wstatus"), prog = $("#werkbank .wprog");
  if (!status || !prog) return;
  const job = W && W.job;
  status.hidden = !job; prog.classList.toggle("on", !!job);
  if (!job) return;
  const n = job.steps.length, cur = job.steps[job.cur], sec = (Date.now() - cur.t0) / 1000;
  const frac = cur.est ? Math.min(0.95, sec / cur.est) : null;
  const done = job.steps.slice(0, job.cur).map(s => `<span class="ok">${esc(s.label)} ✓ ${fmtN(s.sec)} s</span>`).join("");
  status.innerHTML = `<i class="spin"></i>${done}<span><b>${esc(cur.label)}</b> ${Math.floor(sec)} s${cur.est ? ` / ~${Math.max(1, Math.round(cur.est))} s` : ""}</span>` +
    (job.cur < n - 1 ? `<span class="next">dann ${esc(job.steps[job.cur + 1].label)}</span>` : "") +
    (W.pending ? `<span class="next">neue Einstellung folgt</span>` : "");
  const bar = prog.firstElementChild;
  if (frac == null) { prog.classList.add("indet"); bar.style.width = ""; }
  else { prog.classList.remove("indet"); bar.style.width = `${100 * (job.cur + frac) / n}%`; }
}

// ---------- Hinweise (Tooltips) ----------
function wbTipInit() {
  if (wbTipInit.done) return;
  wbTipInit.done = true;
  const box = document.createElement("div");
  box.id = "wtipbox"; box.hidden = true;
  document.body.appendChild(box);
  let timer = null, target = null, moved = false;
  // nur nach echter Mausbewegung zeigen (nicht, wenn die Ansicht unter der ruhenden Maus neu gezeichnet wird)
  document.addEventListener("mousemove", () => { moved = true; }, {passive: true});
  document.addEventListener("mouseover", (e) => {
    const t = e.target.closest && e.target.closest("#werkbank [data-tip]");
    if (t === target) return;
    target = t; clearTimeout(timer);
    if (!t || !moved) { box.hidden = true; return; }
    timer = setTimeout(() => {
      const title = t.dataset.tipTitle;
      box.innerHTML = `${title ? `<b>${esc(title)}</b>` : ""}${esc(t.dataset.tip).replace(/\n/g, "<br>")}`;
      box.hidden = false;
      const r = t.getBoundingClientRect(), bw = box.offsetWidth, bh = box.offsetHeight;
      let x = Math.min(window.innerWidth - bw - 8, Math.max(8, r.left + r.width / 2 - bw / 2));
      let y = r.bottom + 8; if (y + bh > window.innerHeight - 8) y = Math.max(8, r.top - bh - 8);
      box.style.left = x + "px"; box.style.top = y + "px";
    }, t.classList.contains("winfo-dot") ? 80 : 450);
  });
  document.addEventListener("mousedown", () => { box.hidden = true; clearTimeout(timer); moved = false; });
}
function wbTipHide() { const b = $("#wtipbox"); if (b) b.hidden = true; }

// ---------- Zoom: gilt für alle Bilder der Station gleichzeitig (auch im Vergleich) ----------
function wzStyle() { return W.res ? `--ar:${W.res.size[0]} / ${W.res.size[1]};--arn:${W.res.size[0] / W.res.size[1]}` : ""; }
function wz(url) { return `<div class="wz" style="${wzStyle()}"><img class="zi" src="${esc(url)}" alt="" draggable="false"></div>`; }
function wbClampZoom() {
  const z = W.z;
  z.s = Math.max(1, Math.min(32, z.s));
  z.fx = Math.min(0, Math.max(1 - z.s, z.fx));
  z.fy = Math.min(0, Math.max(1 - z.s, z.fy));
}
function wbApplyZoom() {
  wbClampZoom();
  const t = `translate(${W.z.fx * 100}%, ${W.z.fy * 100}%) scale(${W.z.s})`;
  $$("#werkbank .zi").forEach(img => { img.style.transform = t; img.classList.toggle("px", W.z.s > 2.5); });
  $$("#werkbank .wz").forEach(b => b.classList.toggle("zoomed", W.z.s > 1));
  $$("#werkbank [data-wzoom='fit']").forEach(b => b.classList.toggle("on", W.z.s === 1));
}
function wbZoomAt(box, u, v, s) {          // u, v: Stelle im Rahmen (0 … 1), die stehen bleibt
  const z = W.z, px = (u - z.fx) / z.s, py = (v - z.fy) / z.s;
  z.s = Math.max(1, Math.min(32, s));
  z.fx = u - px * z.s; z.fy = v - py * z.s;
  wbApplyZoom();
}
function wbNativeScale(box) {             // Zoom, bei dem ein Bildpunkt einem Bildschirmpunkt entspricht
  const img = $(".zi", box), r = box.getBoundingClientRect();
  return img && img.naturalWidth ? img.naturalWidth / r.width : 1;
}
function wbBindZoom(root) {
  const boxes = $$(".wz", root);
  wbApplyZoom();
  $$("[data-wzoom]", root).forEach(b => b.onclick = () => {
    const box = boxes[0]; if (!box) return;
    const k = b.dataset.wzoom;
    if (k === "fit") { W.z = {s: 1, fx: 0, fy: 0}; wbApplyZoom(); return; }
    const s = k === "100" ? wbNativeScale(box) : k === "200" ? 2 * wbNativeScale(box) : W.z.s * (k === "in" ? 1.5 : 1 / 1.5);
    wbZoomAt(box, 0.5, 0.5, s);
  });
  for (const box of boxes) {
    const pos = (e) => { const r = box.getBoundingClientRect(); return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height]; };
    box.addEventListener("wheel", (e) => {
      e.preventDefault();
      const [u, v] = pos(e);
      wbZoomAt(box, u, v, W.z.s * Math.exp(-e.deltaY * 0.0015));
    }, {passive: false});
    box.ondblclick = (e) => {
      const [u, v] = pos(e);
      if (W.z.s > 1) { W.z = {s: 1, fx: 0, fy: 0}; wbApplyZoom(); } else wbZoomAt(box, u, v, wbNativeScale(box));
    };
    const wipe = box.classList.contains("wwipe");
    box.onpointerdown = (e) => {
      box.setPointerCapture(e.pointerId);
      const r = box.getBoundingClientRect();
      if (wipe && !e.shiftKey) {
        const set = (ev) => { W.wipe = Math.max(0, Math.min(100, 100 * (ev.clientX - r.left) / r.width)); box.style.setProperty("--x", W.wipe + "%"); };
        set(e); box.onpointermove = set; return;
      }
      const start = {...W.z};
      box.classList.add("panning");
      box.onpointermove = (ev) => {
        W.z.fx = start.fx + (ev.clientX - e.clientX) / r.width;
        W.z.fy = start.fy + (ev.clientY - e.clientY) / r.height;
        wbApplyZoom();
      };
    };
    box.onpointerup = box.onpointercancel = () => { box.onpointermove = null; box.classList.remove("panning"); };
  }
}
function wbToggleSide() {
  W.hideSide = !W.hideSide;
  try { localStorage.setItem("wbHideSide", W.hideSide ? "1" : "0"); } catch (e) { /* ohne Speicher */ }
  $("#werkbank").classList.toggle("noside", W.hideSide);
  $("#werkbank [data-wside]")?.classList.toggle("on", !W.hideSide);
  requestAnimationFrame(wbApplyZoom);
}

// ---------- Bildwahl ----------
async function wbPicker(box) {
  const rolls = S.rolls;
  if (!rolls.length) { box.innerHTML = emptyHtml("film", "Noch keine Filme", "Entwickle zuerst einen Film oder importiere RAWs."); return; }
  const cur = W.pickRoll || W.roll || rolls[0].id;
  box.innerHTML = `<div class="wpickbar"><label class="note">Film aus dem Archiv</label><select data-wroll>${rolls.map(r =>
    `<option value="${esc(r.id)}" ${r.id === cur ? "selected" : ""}>${esc(r.title)}</option>`).join("")}</select>
    <span class="note">Bild anklicken, um es in die Werkbank zu legen. Nur Bilder mit Negativ (RAW).</span></div><div class="wframes"><span class="note"><i class="spin"></i> Lade …</span></div>`;
  $("[data-wroll]", box).onchange = (e) => { W.pickRoll = e.target.value; wbPicker(box); };
  const roll = await api("/api/roll?id=" + encodeURIComponent(cur));
  const fs = (roll.frames || []).filter(f => f.raw);
  $(".wframes", box).innerHTML = fs.length ? fs.map(f => `<button data-wn="${f.number}"><img src="${esc(f.thumb)}" alt=""><span>${f.number}</span></button>`).join("")
    : `<p class="note">Zu diesem Film gibt es keine Negative (RAWs).</p>`;
  $$("[data-wn]", box).forEach(b => b.onclick = () => {
    W.roll = roll.id; W.rollTitle = roll.title; W.n = +b.dataset.wn; W.pick = false;
    if (W.info.films.some(x => x.id === roll.film_id)) W.film = roll.film_id;
    W.regler.papier = null; W.res = null; W.res2 = null; wbRender(); wbRun();
  });
}

// ---------- Tasten ----------
document.addEventListener("keydown", (e) => {
  if ($("#werkbank").hidden) {
    if (e.key.toLowerCase() === "w" && !e.target.matches("input, select, textarea") && view === "roll" && $("#compare").hidden) {
      const f = frames()[cur]; if (f && f.raw) { openWerkbank(f); e.preventDefault(); }
    }
    return;
  }
  if (e.target.matches("input[type=text], select, textarea")) return;
  if (e.key === "Escape") { closeWerkbank(); e.stopPropagation(); }
  if (e.key.toLowerCase() === "r" && !e.target.matches("input")) { wbToggleSide(); e.preventDefault(); }
  if (W && W.res && (e.key === "ArrowRight" || e.key === "ArrowLeft") && !e.target.matches("input")) {
    const keys = W.res.stufen.map(s => s.key);
    const i = Math.max(0, keys.indexOf(wbStufe().key)) + (e.key === "ArrowRight" ? 1 : -1);
    if (i >= 0 && i < keys.length) wbGoStufe(keys[i]);
    e.preventDefault(); e.stopPropagation();
  }
}, true);
