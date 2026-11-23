"use strict";
// Filmlabor – Kamera-App: Versionen mit „Was ist neu“, Installation per USB.

let CAM = null, camSig = "", camTimer = null, camLogOpen = false, camShowAll = false, camErr = null;

async function loadCam(force) {
  let c, err = null;
  try { c = await api("/api/camera"); if (!c || !Array.isArray(c.versions)) err = c?.error || "Unerwartete Antwort vom Labor."; }
  catch (e) { err = "Das Labor antwortet nicht. Läuft es noch?"; }
  if (err) {                       // nicht endlos „Lade …“ zeigen, sondern den Grund
    if (err !== camErr) { camErr = err; camSig = ""; if (view === "camapp" && $("#modal").hidden) keepScroll(render); }
    return;
  }
  if (camErr) { camErr = null; force = true; }
  const sig = JSON.stringify(c);
  if (sig === camSig && !force) return;
  const before = CAM?.job; camSig = sig; CAM = c;
  if (before && before.state === "läuft" && c.job && c.job.state === "fertig") camFinished(c.job);
  if (view === "camapp" && $("#modal").hidden) keepScroll(render);
}
function camPoll(on) {
  clearInterval(camTimer); camTimer = null;
  if (on) { loadCam(true); camTimer = setInterval(loadCam, 1500); }
}
function camFinished(j) {
  if (j.result === "ok") toast(j.action === "install" ? `Filmkamera ${j.version} ist auf der Kamera.` : "Kamera ist erreichbar.");
  else if (j.result === "needs_admin") toast("macOS möchte einmal dein Passwort, siehe oben.", {err: true});
}
const md = (t) => esc(t).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/`([^`]+)`/g, "<code>$1</code>");

function camInfo(log) {
  const g = (k) => (log.match(new RegExp(k + ":\\s*(.+)")) || [])[1]?.trim();
  return {model: g("Model"), firmware: g("Firmware version")};
}

function camJobHtml(j) {
  if (!j) return "";
  const what = j.action === "install" ? `Filmkamera ${esc(j.version)} installieren` : "Verbindung testen";
  const running = j.state === "läuft";
  const info = camInfo(j.log || "");
  const head = running ? `<div class="jhead"><span class="spin"></span><b>${what}</b><span class="note">${esc(j.step || "")}</span></div>`
    : j.result === "ok" ? `<div class="jhead ok">${ic("check")}<b>${j.action === "install" ? `Filmkamera ${esc(j.version)} ist auf der Kamera.` : `Verbunden${info.model ? `: ${esc(info.model)}` : ""}`}</b>
        <span class="note">${j.action === "install" ? "USB-Kabel abziehen, dann in der Kamera: MENU → Anwendung → Anwendungsliste → Filmkamera." : info.firmware ? `Firmware ${esc(info.firmware)}. Alles bereit zum Installieren.` : ""}</span></div>`
    : j.result === "needs_admin" ? `<div class="jhead warn">${ic("lock")}<b>macOS lässt den USB-Zugriff nur mit deinem Passwort zu.</b>
        <span class="note">Klick auf „Mit Mac-Passwort fortsetzen“. macOS fragt dann in seinem eigenen Fenster danach. Das Labor sieht das Passwort nicht.</span>
        <button class="btn primary" data-camadmin>${ic("lock")}Mit Mac-Passwort fortsetzen</button></div>`
    : j.result === "no_camera" ? `<div class="jhead warn">${ic("x")}<b>Keine Kamera gefunden.</b>
        <span class="note">Ist sie eingeschaltet, per USB direkt am Mac und auf MTP gestellt? Dann nochmal versuchen.</span></div>`
    : j.result === "wrong_model" ? `<div class="jhead warn">${ic("x")}<b>Nicht installiert: Das ist keine RX100 III.</b>
        <span class="note">Die Filmkamera läuft nur auf der Sony RX100 III. An anderen Kameras installiert das Labor nichts.</span></div>`
    : `<div class="jhead err">${ic("x")}<b>Das hat nicht geklappt.</b><span class="note">Was genau passiert ist, steht im Protokoll.</span></div>`;
  return `<div class="card camjob">${head}
    <details ${camLogOpen || (!running && j.result === "error") ? "open" : ""} data-camlog><summary>Protokoll</summary><pre>${esc(j.log || "…")}</pre></details></div>`;
}

function camHtml() {
  if (camErr && !CAM) return `<div class="topbar"><div class="titles"><h1>Kamera-App</h1></div></div><div class="content camwrap">
    <div class="card camjob"><div class="jhead err">${ic("x")}<b>Die Kamera-App lässt sich gerade nicht anzeigen.</b>
      <span class="note">${esc(camErr)}</span><button class="btn" data-camretry>Nochmal versuchen</button></div></div></div>`;
  if (!CAM) return `<div class="topbar"><div class="titles"><h1>Kamera-App</h1></div></div><div class="content"><div class="empty"><p>Lade …</p></div></div>`;
  const vs = CAM.versions; const newest = vs[0];
  const running = CAM.job && CAM.job.state === "läuft";
  const seen = CAM.seen;
  const usb = CAM.usb;
  const shown = camShowAll ? vs : vs.slice(0, 4);
  return `<div class="topbar"><div class="titles"><h1>Kamera-App</h1>
      <div class="meta">${newest ? `Neueste Version ${esc(newest.version)}` : "Keine Version in dist/"}${seen ? `<span class="sep"></span>Auf der Kamera zuletzt: ${esc(seen.version)} (${esc(fmtDate(seen.at))})` : ""}</div></div></div>
  <div class="content camwrap">
    <div class="card conn">
      <div class="connhead"><span class="dot ${usb ? "ok" : ""}"></span><b>${usb ? `${esc(usb.name)} ist angeschlossen` : "Keine Kamera am USB"}</b>
        <span style="flex:1"></span><button class="btn" data-caminfo ${running ? "disabled" : ""}>Verbindung testen</button></div>
      <ol class="steps">
        <li><b>Einmalig in der Kamera:</b> MENU → Werkzeugkoffer → USB-Verbindung → <b>MTP</b></li>
        <li>Kamera mit dem USB-Kabel <b>direkt</b> am Mac anstecken (kein Hub) und einschalten</li>
        <li>Fotos, Digitale Bilder und Lightroom schließen</li>
      </ol>
      <p class="note">Ein Passwort im Terminal brauchst du nicht mehr. macOS reserviert eine angesteckte Kamera sonst für die Fotos-App. Das Labor hält diesen Dienst deshalb kurz an, und macOS startet ihn danach von selbst wieder. Verlangt macOS trotzdem dein Passwort, fragt es in seinem eigenen Fenster.</p>
    </div>
    ${camJobHtml(CAM.job)}
    <h2 class="vhead">Versionen</h2>
    <div class="versions">${shown.map((v, i) => { const isNew = v === newest; const onCam = seen && seen.version === v.version; return `
      <div class="ver ${isNew ? "new" : ""}">
        <div class="vl"><div class="vnum">${esc(v.version)}</div><div class="note">${esc(v.date)}</div></div>
        <div class="vb">
          <div class="vbadges">${isNew ? `<span class="badge accent">Neueste</span>` : ""}${onCam ? `<span class="badge ok">${ic("check")}Auf der Kamera</span>` : ""}${v.installed_at ? `<span class="badge">Installiert ${esc(fmtDate(v.installed_at))}, ${esc(fmtTime(v.installed_at))}</span>` : ""}</div>
          ${v.notes.length ? `<ul>${v.notes.map(n => `<li>${md(n)}</li>`).join("")}</ul>` : `<p class="note">Keine Beschreibung im Changelog.</p>`}
        </div>
        <div class="vr"><button class="btn ${isNew ? "primary" : ""}" data-caminst="${esc(v.version)}" ${running ? "disabled" : ""}>${ic("import")}${isNew ? "Installieren" : "Diese installieren"}</button>
          <div class="note">${Math.round(v.size / 1024)} KB</div></div>
      </div>`; }).join("")}</div>
    ${vs.length > 4 ? `<button class="btn ghost" data-camall>${camShowAll ? "Weniger anzeigen" : `Ältere Versionen anzeigen (${vs.length - 4})`}</button>` : ""}
    <p class="note" style="margin-top:22px">Neue Versionen erscheinen hier von selbst, sobald ihre APK in <code>dist/</code> liegt. „Was ist neu“ kommt aus <code>CHANGELOG.md</code>.</p>
  </div>`;
}

async function camRun(action, version, admin = false) {
  const r = await api("/api/camera/run", {action, version, admin});
  if (!r.ok) return toast(r.error, {err: true});
  camLogOpen = false; loadCam(true);
}
async function camInstall(version) {
  const newest = CAM.versions[0];
  const older = newest && version !== newest.version;
  const ok = await confirmDialog({title: `Filmkamera ${version} installieren?`, ok: "Installieren", body: `
    <ul><li>Die Kamera bleibt eingeschaltet. Das USB-Kabel nicht abziehen, bis „fertig“ erscheint (etwa eine Minute).</li>
      <li>Film, Zähler und Filmtasche bleiben erhalten. Die App wird über die alte installiert.</li>
      ${older ? `<li><b>Ältere Version:</b> Ob die Kamera ein Zurückgehen erlaubt, ist nicht getestet. Angefangene Filme („Film wechseln“) kennt erst 0.4.0.</li>` : ""}</ul>
    ${CAM.usb ? "" : `<p class="note warn">Gerade ist keine Kamera am USB zu sehen.</p>`}`});
  if (ok) camRun("install", version);
}
function bindCam(m) {
  const rt = $("[data-camretry]", m); if (rt) rt.onclick = () => loadCam(true);
  const ci = $("[data-caminfo]", m); if (ci) ci.onclick = () => camRun("info");
  $$("[data-caminst]", m).forEach(b => b.onclick = () => camInstall(b.dataset.caminst));
  const ad = $("[data-camadmin]", m); if (ad) ad.onclick = () => camRun(CAM.job.action, CAM.job.version, true);
  const all = $("[data-camall]", m); if (all) all.onclick = () => { camShowAll = !camShowAll; keepScroll(render); };
  const lg = $("[data-camlog]", m); if (lg) lg.ontoggle = () => { camLogOpen = lg.open; };
}
