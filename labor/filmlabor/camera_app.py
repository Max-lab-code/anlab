"""Filmkamera-App auf die RX100 III bringen, direkt aus dem Labor.

- Versionen: alle APKs in dist/, dazu „Was ist neu“ aus CHANGELOG.md.
- Installation über Sony-PMCA-RE (tools/pmca). Benutzt werden ausschließlich
  die Befehle `info` und `install -f`, nie Firmware- oder Service-Befehle.
- Ohne Administratorrechte: macOS reserviert eine angesteckte Kamera für
  Fotos/Digitale Bilder (Dienst ptpcamerad, läuft unter dem eigenen Benutzer).
  Solange das Werkzeug arbeitet, wird dieser Dienst angehalten; macOS startet
  ihn danach von selbst neu. Reicht das nicht, bietet das Labor das normale
  Passwortfenster von macOS an (das Passwort tippt nur der Besitzer).
"""

from __future__ import annotations

import json
import re
import shlex
import subprocess
import threading
import time
from pathlib import Path

from . import card as cardmod
from . import library

REPO = cardmod.REPO
DIST = REPO / "dist"
CHANGELOG = REPO / "CHANGELOG.md"
PMCA_DIR = REPO / "tools" / "pmca"
HISTORY = library.ARCHIVE / ".kamera-app.json"
SONY_VENDOR_ID = 0x054C
TIMEOUT_S = 240
OK_TEXT = "Task completed successfully"
MODEL = "DSC-RX100M3"          # Installiert wird nur auf der RX100 III (Ausgabe von `info`)

_lock = threading.Lock()
_job: dict | None = None


# ----- Versionen ------------------------------------------------------------------

def _vkey(v: str) -> tuple:
    return tuple(int(x) for x in v.split(".") if x.isdigit())


def _changelog() -> dict[str, dict]:
    """{"0.4.0": {"date": "03.11.2026", "notes": [...]}} aus dem Abschnitt „Kamera-App“."""
    out: dict[str, dict] = {}
    if not CHANGELOG.exists():
        return out
    text = CHANGELOG.read_text("utf-8")
    head = "## Camera app" if "## Camera app" in text else "## Kamera-App"   # Anlab: englische Fassung
    part = text.split(head, 1)[-1].split("\n## ", 1)[0]
    cur = None
    for line in part.splitlines():
        m = re.match(r"###\s+(\d+(?:\.\d+)+)\s*(?:\(([^)]*)\))?", line)
        if m:
            cur = out.setdefault(m.group(1), {"date": m.group(2) or "", "notes": []})
        elif cur is not None and line.startswith("- "):
            cur["notes"].append(line[2:].strip())
        elif cur is not None and line.startswith("  ") and cur["notes"]:
            cur["notes"][-1] += " " + line.strip()
    return out


def versions() -> list[dict]:
    notes = _changelog()
    hist = history()
    items = []
    for apk in DIST.glob("Filmkamera-RX100-*.apk"):
        m = re.fullmatch(r"Filmkamera-RX100-(\d+(?:\.\d+)+)\.apk", apk.name)
        if not m:
            continue
        v = m.group(1)
        last = next((h for h in reversed(hist) if h["version"] == v and h["ok"]), None)
        items.append({"version": v, "file": apk.name, "size": apk.stat().st_size,
                      "date": notes.get(v, {}).get("date", ""), "notes": notes.get(v, {}).get("notes", []),
                      "installed_at": last["at"] if last else None})
    items.sort(key=lambda x: _vkey(x["version"]), reverse=True)
    return items


# ----- Kamera und Protokoll ---------------------------------------------------------

def usb_camera() -> dict | None:
    """Angesteckte Sony-Kamera laut macOS (ohne sie anzusprechen)."""
    try:
        out = subprocess.run(["ioreg", "-p", "IOUSB", "-c", "IOUSBHostDevice", "-r", "-l", "-w0"],
                             capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    for block in out.split("+-o ")[1:]:
        vid = re.search(r'"idVendor" = (\d+)', block)
        if vid and int(vid.group(1)) == SONY_VENDOR_ID:
            name = re.search(r'"(?:USB Product Name|kUSBProductString)" = "([^"]*)"', block)
            return {"name": name.group(1) if name else "Sony-Kamera"}
    return None


def seen_on_card(card: Path | None) -> dict | None:
    """Welche App-Version zuletzt auf der Kamera lief (LOG.TXT auf der Karte).
    Wird gemerkt, weil die Karte beim Installieren in der Kamera steckt."""
    data = _read_history()
    if card is not None:
        log = card / "FILMCAM" / "LOG.TXT"
        try:
            with log.open("rb") as fh:
                fh.seek(max(0, log.stat().st_size - 400_000))
                tail = fh.read().decode("utf-8", "replace")
            found = re.findall(r"^(\S+ \S+).*App-Start, Version (\S+)", tail, re.MULTILINE)
            if found:
                at, v = found[-1]
                if data.get("seen") != {"version": v, "at": at}:
                    data["seen"] = {"version": v, "at": at}
                    _write_history(data)
        except OSError:
            pass
    return data.get("seen")


def _read_history() -> dict:
    try:
        return json.loads(HISTORY.read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def _write_history(data: dict) -> None:
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    tmp = HISTORY.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf-8")
    tmp.replace(HISTORY)


def history() -> list[dict]:
    return _read_history().get("installs", [])


def _remember(entry: dict) -> None:
    data = _read_history()
    data.setdefault("installs", []).append(entry)
    _write_history(data)


# ----- Werkzeug ausführen -----------------------------------------------------------

def _pmca() -> Path:
    tools = sorted(PMCA_DIR.glob("pmca-console*osx*"))
    if not tools:
        raise RuntimeError("Sony-PMCA-RE fehlt (tools/pmca). Siehe INSTALL_CHECKLIST.md, Schritt A2.")
    return tools[-1]


def _hide_serial(text: str) -> str:
    return re.sub(r"(?im)^(\s*Serial number:\s*).*$", r"\1(ausgeblendet)", text)


def _command(action: str, version: str | None) -> list[str]:
    cmd = [str(_pmca())]
    if action == "info":
        return cmd + ["info"]
    if action == "install":
        apk = DIST / f"Filmkamera-RX100-{version}.apk"
        if not version or not re.fullmatch(r"\d+(?:\.\d+)+", version) or not apk.exists():
            raise ValueError("Diese Version gibt es nicht.")
        return cmd + ["install", "-f", str(apk)]
    raise ValueError("Unbekannte Aktion")


class _QuietPtp:
    """Hält den macOS-Kameradienst an, solange das Werkzeug läuft. Er ignoriert
    ein normales Beenden (SIGTERM) und wird von macOS nach wenigen Sekunden neu
    gestartet; deshalb hart (SIGKILL) und wiederholt, auch nach dem Moduswechsel
    der Kamera. Er hält keine Daten, die verloren gehen könnten."""

    def __init__(self):
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self._stop.is_set():
            subprocess.run(["pkill", "-9", "-x", "ptpcamerad"], capture_output=True)
            self._stop.wait(0.3)

    def __enter__(self):
        self._t.start()
        time.sleep(0.8)
        return self

    def __exit__(self, *exc):
        self._stop.set()
        self._t.join(timeout=2)


def job() -> dict | None:
    return dict(_job) if _job else None


def start(action: str, version: str | None = None, admin: bool = False) -> dict:
    global _job
    cmd = _command(action, version)          # prüft die Eingaben vor dem Start
    with _lock:
        if _job and _job["state"] == "läuft":
            raise RuntimeError("Das Werkzeug läuft schon.")
        _job = {"id": f"cam{time.time_ns()}", "action": action, "version": version, "admin": admin,
                "state": "läuft", "step": "Starte das Werkzeug, das dauert etwa 20 Sekunden …", "log": "", "started": time.time(),
                "result": None}
        threading.Thread(target=_run, args=(_job, cmd, admin), daemon=True).start()
        return dict(_job)


def _run(j: dict, cmd: list[str], admin: bool) -> None:
    """Vor jeder Installation liest `info` das Modell. Ist es keine RX100 III, wird
    nicht installiert (wichtig für die öffentliche Version Anlab: fremde Kameras)."""
    # UNVERIFIED: `info` und direkt danach `install` in einem Durchgang ist an der Kamera noch
    # nicht getestet (TESTPLAN, Anlab A-01).
    info = [cmd[0], "info"]
    try:
        if admin:
            j["step"] = "Wartet auf dein Mac-Passwort …"
            shell = " ".join(shlex.quote(c) for c in cmd) + " 2>&1"
            if j["action"] == "install":   # beides mit einer Passwortabfrage
                shell = (f"out=$({' '.join(shlex.quote(c) for c in info)} 2>&1); echo \"$out\"; "
                         f"echo \"$out\" | grep -q {MODEL} && {shell}")
            script = f"do shell script {json.dumps(shell, ensure_ascii=False)} with administrator privileges"
            r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=TIMEOUT_S)
            out = r.stdout + ("\n" + r.stderr if r.returncode else "")
            if r.returncode and "-128" in r.stderr:
                out = "Abgebrochen: Das Passwortfenster wurde geschlossen."
            j["log"] = _hide_serial(out.replace("\r", "\n"))
        else:
            with _QuietPtp():
                if j["action"] == "install":
                    _stream(j, info)
                    if MODEL in j["log"]:
                        _stream(j, cmd)
                else:
                    _stream(j, cmd)
        log = j["log"]
        if "Access denied" in log or "insufficient permissions" in log:
            j["result"] = "needs_admin"
        elif "No device found" in log or "No camera" in log.lower() or "no device" in log.lower():
            j["result"] = "no_camera"
        elif j["action"] == "install" and MODEL not in log and "Model" in log:
            j["result"] = "wrong_model"
            j["log"] += f"\nNicht installiert: Das ist keine RX100 III ({MODEL}).\n"
        elif OK_TEXT in log or (j["action"] == "info" and "Model" in log):
            j["result"] = "ok"
        else:
            j["result"] = "error"
    except Exception as e:  # noqa: BLE001 - in der Oberfläche anzeigen
        j["log"] += f"\n{e}\n"
        j["result"] = "error"
    finally:
        j["state"] = "fertig"
        j["finished"] = time.time()
        if j["action"] == "install":
            _remember({"version": j["version"], "at": time.strftime("%Y-%m-%d %H:%M"),
                       "ok": j["result"] == "ok", "admin": j["admin"]})


def _stream(j: dict, cmd: list[str]) -> None:
    # über ein Pseudo-Terminal (script), sonst puffert das Werkzeug seine Ausgabe bis zum Ende
    p = subprocess.Popen(["script", "-q", "/dev/null", *cmd], stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    guard = threading.Timer(TIMEOUT_S, p.kill)   # hängt das Werkzeug ohne Ausgabe
    guard.start()
    try:
        for line in p.stdout:
            line = line.replace("\r\n", "\n").replace("\r", "\n").replace("^D\x08\x08", "")
            j["log"] += _hide_serial(line)
            if line.strip():
                j["step"] = line.strip()[:120]
        p.wait(timeout=10)
    finally:
        guard.cancel()
    if p.returncode and p.returncode < 0:
        j["log"] += "\nZeitüberschreitung: abgebrochen.\n"


def state(card: Path | None) -> dict:
    return {"versions": versions(), "usb": usb_camera(), "seen": seen_on_card(card), "job": job(),
            "history": history()[-10:]}
