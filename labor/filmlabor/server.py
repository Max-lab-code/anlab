"""Filmlabor: Web-Oberfläche auf dem eigenen Mac (nur 127.0.0.1).

Start: tools/labor-venv/bin/python -m filmlabor.server  (aus dem Ordner labor/)
"""

from __future__ import annotations

import json
import mimetypes
import os
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from . import card as cardmod
from . import marke
from . import camera_app, catalog, compare, export, importer, library

# Werkbank und iCloud-Postfach fehlen in der öffentlichen Version (Anlab,
# scripts/anlab_export.py). Ohne sie blendet die Oberfläche beides aus.
try:
    from . import werkbank
except ImportError:
    werkbank = None
try:
    from . import postfach
except ImportError:
    postfach = None
from .eigen import katalog as eigen_katalog
from .films import all_stocks, stock_for

WEB = Path(__file__).parent / "web"
FONTS = cardmod.REPO / "app" / "src" / "main" / "assets" / "fonts"
PORT = int(os.environ.get("FILMLABOR_PORT", marke.PORT))   # anderer Port z. B. zum Testen


def _custom_errors() -> dict:
    """Eigene Filme, die nicht geladen werden konnten (Dateiname → Grund), für die Oberfläche."""
    from .eigen import eigene_filme
    return eigene_filme.fehler()


def state() -> dict:
    """Kamerakarte, Warteschlange, Bibliothek (ohne Einzelbilder)."""
    cards = cardmod.find_cards()
    c = next((x for x in cards if (x / "FILMCAM").is_dir()), None)
    recipes = cardmod.load_recipes(c)
    # Entwickelte Filme: Schlüssel -> Anzahl Bilder. Ein Film, der später in der
    # Kamera weiterbelichtet wurde (Film wechseln), hat dann neue Bilder.
    done = {r["key"]: r.get("frames_shot", r["frames"]) for r in library.list_rolls() if r.get("key") and r["complete"]}
    queued = {j["key"] for j in library.jobs() if j["state"] in ("wartet", "läuft")}
    data = {
        "card": str(c) if c else None,
        "recipes": [{k: r.get(k) for k in ("id", "name", "shortName", "manufacturer", "iso", "exposures",
                                            "accentColor", "description")} for r in recipes],
        "stocks": {rid: {"name": st.name, "note": st.note, "iso": st.iso} for rid, st in all_stocks().items()
                   if rid != "testfilm3"},
        "catalog": [catalog.public(f) for f in catalog.all_films()],
        "custom_errors": _custom_errors(),
        "kinds": catalog.KINDS, "purposes": catalog.PURPOSES, "lights": catalog.LIGHTS,
        "bag": None, "status": None, "card_rolls": [],
        "jobs": library.jobs(),
        "rolls": library.list_rolls(),
        "archive_dir": str(library.ARCHIVE),
        "camera_usb": camera_app.usb_camera(),
        "settings": library.settings(),
        "eigen_films": eigen_katalog.supported(),
        "postfach": postfach.zustand() if postfach else None,
        "features": {"werkbank": werkbank is not None, "postfach": postfach is not None},
        "trash": library.trash_info(),
        "marke": marke.NAME, "archive_name": marke.ORDNER, "auswahl_name": marke.AUSWAHL,
        "import_first": marke.IMPORT_ZUERST,
    }
    if c:
        data["bag"] = cardmod.read_bag(c)
        data["status"] = cardmod.read_status(c)
        for r in cardmod.read_rolls(c):
            raws = sum(1 for f in r.frames if cardmod.resolve_files(c, f)[0])
            data["card_rolls"].append({
                "key": r.key, "number": r.number, "film": r.film, "film_name": stock_for(r.film).name,
                "frames": len(r.frames), "raws": raws, "first_time": r.first_time,
                "developed": r.key in done and done[r.key] >= len(r.frames),
                "developed_frames": done.get(r.key, 0), "queued": r.key in queued,
            })
    return data


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # ruhig
        pass

    def _send(self, body: bytes, ctype: str, code=200, cache=False):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "max-age=86400" if cache else "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", code)

    def _file(self, path: Path, cache=False):
        if not path.is_file():
            self.send_error(404)
            return
        self._send(path.read_bytes(), mimetypes.guess_type(path.name)[0] or "application/octet-stream", cache=cache)

    def do_GET(self):
        url = urlparse(self.path)
        p = unquote(url.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if p == "/":
                return self._file(WEB / "index.html")
            if p.startswith("/static/"):
                return self._file(WEB / Path(p).name)
            if p.startswith("/fonts/"):
                return self._file(FONTS / Path(p).name, cache=True)
            if p == "/api/state":
                return self._json(state())
            if p == "/api/frames":
                return self._json(library.all_frames())
            if p == "/api/roll":
                return self._json(library.roll_detail(q["id"]))
            if p == "/api/import/sources":
                return self._json(importer.sources())
            if p == "/api/import/scan":
                return self._json(importer.scan(q["path"], library.imported_files()))
            if p == "/api/import/laden":
                return self._json(importer.laden_stand())
            if p == "/api/camera":
                try:
                    c = next((x for x in cardmod.find_cards() if (x / "FILMCAM").is_dir()), None)
                    return self._json(camera_app.state(c))
                except Exception as e:  # noqa: BLE001  (die Ansicht zeigt den Grund statt endlos „Lade …“)
                    return self._json({"ok": False, "error": f"{type(e).__name__}: {e}"}, 500)
            if p == "/compare":
                return self._send(compare.render(q["roll"], int(q["n"]), q["film"], q.get("engine", "spektrafilm")),
                                  "image/jpeg")
            if p.startswith(("/api/werkbank", "/werkbank/")) and werkbank is None:
                return self.send_error(404)
            if p == "/api/werkbank/info":
                return self._json(werkbank.info())
            if p == "/werkbank/bild":
                return self._send(werkbank.image(q["id"], q["k"]), "image/jpeg")
            if p == "/thumb":
                return self._send(importer.thumbnail(q["path"]), "image/jpeg", cache=True)
            if p.startswith("/archive/"):
                target = (library.ARCHIVE / p[len("/archive/"):]).resolve()
                if library.ARCHIVE.resolve() in target.parents:
                    return self._file(target, cache=True)
        except (KeyError, ValueError, FileNotFoundError) as e:
            return self._json({"ok": False, "error": str(e)}, 404)
        self.send_error(404)

    def do_POST(self):
        p = urlparse(self.path).path
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length) or b"{}")
        try:
            if p == "/api/bag":
                f = cardmod.write_bag(Path(body["card"]), body["name"], body["films"])
                return self._json({"ok": True, "file": str(f)})
            if p == "/api/develop":
                c = Path(body["card"])
                roll = next(r for r in cardmod.read_rolls(c) if r.key == body["key"])
                library.enqueue_card_roll(c, roll, body.get("quality", "fast"))
                return self._json({"ok": True})
            if p == "/api/redevelop":
                library.enqueue_redevelop(body["roll"], body.get("quality", "fast"), body.get("print_adjust"),
                                          body.get("engine"))
                return self._json({"ok": True})
            if p == "/api/import/choose":
                return self._json({"ok": True, "path": importer.choose_folder()})
            if p == "/api/import/laden":
                if body.get("stopp"):
                    return self._json({"ok": True, **importer.laden_stoppen()})
                return self._json({"ok": True, **importer.laden_starten(body["files"], library.imported_files())})
            if p == "/api/import/develop":
                files = [Path(x) for x in body["files"]]
                library.enqueue_import(files, body["film"], body.get("title"), body.get("quality", "fast"))
                return self._json({"ok": True})
            if p == "/api/rate":
                cur = library.set_selection(body["roll"], int(body["number"]), body.get("rating"), body.get("flag"))
                return self._json({"ok": True, **cur})
            if p == "/api/export":
                # {roll, numbers} oder {items: [{roll, number}, …]} (Mehrfachauswahl über mehrere Filme)
                wanted: dict[str, set[int]] = {}
                for it in body.get("items") or [{"roll": body["roll"], "number": n} for n in body["numbers"]]:
                    wanted.setdefault(it["roll"], set()).add(int(it["number"]))
                n_total, dests = 0, []
                for roll_id, nums in wanted.items():
                    roll = library.roll_detail(roll_id)
                    folder = Path(roll["folder"])
                    items = [(folder / f["export"], f["rating"]) for f in roll["frames"] if f["number"] in nums]
                    if body["target"] == "photos":
                        n_total += int(export.to_photos(f"{marke.NAME} · {roll['title']}", items) or 0)
                    else:
                        dests.append(export.to_folder(roll["title"], items))
                        n_total += len(items)
                if body["target"] == "photos":
                    return self._json({"ok": True, "message": f"{n_total} Bilder in Fotos importiert."})
                if dests:
                    subprocess.run(["open", str(dests[0] if len(dests) == 1 else dests[0].parent)], check=False)
                return self._json({"ok": True, "message": f"{n_total} Bilder nach {dests[0] if len(dests) == 1 else export.EXPORT_DIR} kopiert."})
            if p == "/api/crop":
                return self._json({"ok": True, "frame": library.set_crop(body["roll"], int(body["number"]), body.get("crop"))})
            if p == "/api/delete":
                return self._json({"ok": True, **library.delete_frames([(it["roll"], int(it["number"])) for it in body["items"]])})
            if p == "/api/rolls/delete":
                return self._json({"ok": True, **library.delete_rolls(body["ids"])})
            if p == "/api/restore":
                return self._json({"ok": True, "count": library.restore_frames(body["token"])})
            if p == "/api/trash/empty":
                return self._json({"ok": True, "count": library.empty_trash()})
            if p in ("/api/werkbank", "/api/postfach") and (werkbank if p == "/api/werkbank" else postfach) is None:
                return self.send_error(404)
            if p == "/api/werkbank":
                return self._json(werkbank.run(body["roll"], int(body["n"]), body["film"], body.get("regler", {}),
                                               body.get("engine", "eigen"), int(body.get("size", 1000))))
            if p == "/api/postfach":
                return self._json({"ok": True, **postfach.pruefen()})
            if p == "/api/settings":
                return self._json({"ok": True, "settings": library.set_settings(**body)})
            if p == "/api/envelope":
                env = library.set_envelope(body["roll"], body.get("opened"), body.get("place"), body.get("note"))
                return self._json({"ok": True, "envelope": env})
            if p == "/api/camera/run":
                j = camera_app.start(body["action"], body.get("version"), bool(body.get("admin")))
                return self._json({"ok": True, "job": j})
            if p == "/api/open":
                target = Path(body["path"])
                if target == library.ARCHIVE or library.ARCHIVE in target.parents:
                    target.mkdir(parents=True, exist_ok=True)
                    subprocess.run(["open", str(target)], check=False)
                return self._json({"ok": True})
            if p == "/api/eject":
                vol = importer.volume_of(body["card"])
                if vol is None:
                    return self._json({"ok": False, "message": "Das ist keine Speicherkarte."})
                if library.volume_busy(vol):
                    return self._json({"ok": False, "message": "Das Labor liest noch Bilder von der Karte. Warte, bis die Entwicklung fertig ist."})
                r = subprocess.run(["diskutil", "eject", str(vol)], capture_output=True, text=True)
                return self._json({"ok": r.returncode == 0, "message": (r.stdout + r.stderr).strip()})
        except Exception as e:  # noqa: BLE001
            return self._json({"ok": False, "error": str(e)}, 400)
        self.send_error(404)


def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://127.0.0.1:{PORT}/"
    print(f"{marke.NAME} läuft: {url}", flush=True)
    if postfach:
        postfach.start()      # iPhone-Filme abholen, solange das Labor offen ist
    try:
        library.empty_trash(library.TRASH_DAYS)   # Papierkorb: nach 30 Tagen endgültig weg
    except OSError:
        pass
    if "--no-browser" not in sys.argv:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
