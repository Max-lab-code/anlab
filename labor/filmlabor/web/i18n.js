"use strict";
// Sprache der Oberfläche (Deutsch / Englisch).
// Die Oberfläche wird auf Deutsch gebaut. Ist Englisch gewählt, übersetzt diese Datei jeden
// Text, der im Fenster erscheint (Textknoten und die Attribute title/placeholder), mit den
// Wörterbüchern aus i18n-en.js und i18n-en-filme.js. Fehlt ein Eintrag, bleibt der Text deutsch.
// Ablauf der Suche: genauer Text → Zahlen als „#“ → Text in „…“ als „#“ → Muster (EN_RE).
// Standard: Sprache aus <html lang>; Anlab setzt dort „en“. Die Wahl merkt sich der Browser.
// Fehlende Texte sammelt I18N.missing (in der Konsole: [...I18N.missing]).

const I18N = (() => {
  const EN = Object.create(null);
  const EN_RE = [];                 // [RegExp, Ersatz oder Funktion]
  const missing = new Set();
  const rest = new Set();          // nicht übersetzt, ohne deutsches Merkmal (Namen, Zahlen … oder doch fehlend)
  const done = new Set();          // schon übersetzte Texte (nicht erneut als „fehlt“ melden)
  let lang = "de";
  try { lang = localStorage.getItem("lang") || document.documentElement.lang || "de"; } catch (e) { lang = document.documentElement.lang || "de"; }
  if (lang !== "en") lang = "de";
  document.documentElement.lang = lang;

  const NUM = /\d+(?:[.,:]\d+)*/g;
  const QUOTED = /„([^“]*)“/g;
  const GERMAN = /[äöüßÄÖÜ]|\b(der|die|das|und|nicht|mit|von|ein|eine|ist|wird|Bild|Bilder|Film|Filme|Karte|Kamera)\b/;

  function lookup(core) {
    if (core in EN) return EN[core];
    const nums = [];
    const k1 = core.replace(NUM, m => (nums.push(m), "#"));
    // Englisch schreibt Dezimalpunkt statt Komma (0,5 → 0.5)
    for (let i = 0; i < nums.length; i++) if (/^\d+,\d+$/.test(nums[i])) nums[i] = nums[i].replace(",", ".");
    if (nums.length && k1 in EN) { let i = 0; return EN[k1].replace(/#/g, () => nums[i++] ?? "#"); }
    // Zitate zuerst herausnehmen (mit ihren Zahlen, „Film 15 – Gold 200“ bleibt ganz), dann Zahlen außerhalb
    const quoted = [], qnums = [];
    const k2 = core.replace(QUOTED, (m, q) => (quoted.push(q), "„#“")).replace(NUM, m => (qnums.push(/^\d+,\d+$/.test(m) ? m.replace(",", ".") : m), "#"));
    if (quoted.length && k2 in EN) {
      let i = 0, j = 0;
      // Platzhalter der Reihe nach füllen: „#“ mit den Zitaten, übrige # mit den Zahlen
      return EN[k2].replace(/“#”|#/g, m => m === "#" ? (qnums[j++] ?? "#") : `“${tr(quoted[i++])}”`);
    }
    for (const [re, to] of EN_RE) {
      const m = core.match(re);
      if (m) return typeof to === "function" ? to(...m) : core.replace(re, to);
    }
    // Zusammengesetzte Zeilen („36 Bilder · Kodak Gold 200 · 3 Lieblinge“): jeden Teil einzeln
    if (core.includes(" · ")) {
      const teile = core.split(" · "), neu = teile.map(t => lookup(t) ?? t);
      if (neu.some((t, i) => t !== teile[i])) return neu.join(" · ");
    }
    return null;
  }

  function tr(text) {
    if (lang !== "en" || !text) return text;
    const core = text.replace(/\s+/g, " ").trim();
    if (!core) return text;
    if (!/[A-Za-zÄÖÜäöüß]/.test(core)) return text.replace(/(\d),(\d)/g, "$1.$2");   // nur Zahlen: Dezimalpunkt
    const hit = lookup(core);
    if (hit == null) {
      if (!done.has(core)) (GERMAN.test(core) ? missing : rest).add(core);
      return text;
    }
    done.add(hit);
    const lead = text.match(/^\s*/)[0], trail = text.match(/\s*$/)[0];
    return lead + hit + trail;
  }

  const SKIP = new Set(["SCRIPT", "STYLE", "TEXTAREA", "INPUT", "CODE", "PRE"]);
  const ATTRS = ["title", "placeholder"];
  const FIELDS = new Set(["INPUT", "TEXTAREA"]);
  function walk(root) {
    if (lang !== "en" || !root) return;
    if (root.nodeType === 3) { translateText(root); return; }
    if (root.nodeType === 1 && FIELDS.has(root.nodeName) && !root.closest?.("[data-noi18n]")) { translateAttrs(root); return; }
    if (root.nodeType !== 1 || SKIP.has(root.nodeName) || root.closest?.("[data-noi18n]")) return;
    translateAttrs(root);
    const it = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT, {
      // Eingabefelder: nur den Platzhalter übersetzen, nie den Inhalt
      acceptNode: n => n.nodeType === 1 && FIELDS.has(n.nodeName) && !n.hasAttribute("data-noi18n") ? (translateAttrs(n), NodeFilter.FILTER_REJECT)
        : n.nodeType === 1 && (SKIP.has(n.nodeName) || n.hasAttribute("data-noi18n")) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT,
    });
    for (let n = it.nextNode(); n; n = it.nextNode()) n.nodeType === 3 ? translateText(n) : translateAttrs(n);
  }
  function translateText(n) {
    const p = n.parentNode;
    if (!p || SKIP.has(p.nodeName) || p.closest?.("[data-noi18n]")) return;
    const t = tr(n.nodeValue);
    if (t !== n.nodeValue) n.nodeValue = t;
  }
  function translateAttrs(el) {
    for (const a of ATTRS) {
      const v = el.getAttribute?.(a);
      if (v) { const t = tr(v); if (t !== v) el.setAttribute(a, t); }
    }
  }

  function start() {
    walk(document.body);
    new MutationObserver(list => {
      for (const m of list) {
        if (m.type === "characterData") translateText(m.target);
        else if (m.type === "attributes") translateAttrs(m.target);
        else m.addedNodes.forEach(walk);
      }
      toggle();
    }).observe(document.body, {childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS});
    toggle();
  }

  // Umschalter DE | EN unten in der Seitenleiste
  function toggle() {
    const credit = document.querySelector("#side .credit");
    if (!credit || credit.querySelector(".langsw")) return;
    const sw = document.createElement("div");
    sw.className = "langsw";
    sw.setAttribute("data-noi18n", "");
    sw.innerHTML = `<button data-l="en" class="${lang === "en" ? "on" : ""}">EN</button><button data-l="de" class="${lang === "de" ? "on" : ""}">DE</button>`;
    sw.onclick = (e) => {
      const l = e.target.dataset?.l;
      if (!l || l === lang) return;
      try { localStorage.setItem("lang", l); } catch (err) { /* ohne Speicher */ }
      location.reload();
    };
    credit.appendChild(sw);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();

  return {
    get lang() { return lang; },
    get locale() { return lang === "en" ? "en-GB" : "de-DE"; },
    t: tr,
    add(dict, patterns = []) { Object.assign(EN, dict); EN_RE.push(...patterns); },
    missing,
    rest,
  };
})();
