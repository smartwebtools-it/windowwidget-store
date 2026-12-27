"""Widget Store - Cartella: i file di una cartella scelta, sempre sul desktop."""
import os, stat, subprocess, time
from datetime import datetime

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath
from PySide6.QtWidgets import QVBoxLayout, QWidget

from core import WIN
from i18n import T
from sources import Source
from widgets import C, DIM, Kind, Opt, card, pill, scrollbar, text

VERSION = "1.0.0"
MIN = "1.4.0"
TEXTS = {
    "Cartella": ("Folder", "Dossier", "Carpeta", "Ordner"),
    "I file di una cartella a tua scelta. Doppio clic e si aprono.": ("The files in a folder you choose. Double-click to open them.", "Les fichiers d’un dossier de votre choix. Double-cliquez pour les ouvrir.", "Los archivos de la carpeta que elijas. Doble clic para abrirlos.", "Die Dateien eines Ordners deiner Wahl. Doppelklick zum Öffnen."),
    "file documenti download desktop esplora aprire": ("files documents downloads explorer open", "fichiers documents téléchargements explorateur ouvrir", "archivos documentos descargas explorador abrir", "dateien dokumente downloads explorer öffnen"),
    "Quale cartella vuoi vedere?": ("Which folder do you want to see?", "Quel dossier voulez-vous voir ?", "¿Qué carpeta quieres ver?", "Welchen Ordner möchtest du sehen?"),
    "Scegli una cartella, per esempio Download: il widget mostra i file che ci sono dentro.": ("Choose a folder, for example Downloads: the widget shows the files inside it.", "Choisissez un dossier, par exemple Téléchargements : le widget affiche les fichiers qu’il contient.", "Elige una carpeta, por ejemplo Descargas: el widget muestra los archivos que contiene.", "Wähle einen Ordner, zum Beispiel Downloads: Das Widget zeigt die Dateien darin."),
    "Impaginazione": ("Layout", "Disposition", "Diseño", "Anordnung"),
    "Elenco": ("List", "Liste", "Lista", "Liste"),
    "Riquadri": ("Tiles", "Vignettes", "Mosaico", "Kacheln"),
    "Ordina per": ("Sort by", "Trier par", "Ordenar por", "Sortieren nach"),
    "Più recenti": ("Newest", "Plus récents", "Más recientes", "Neueste"),
    "Nome": ("Name", "Nom", "Nombre", "Name"),
    "La cartella è vuota": ("The folder is empty", "Le dossier est vide", "La carpeta está vacía", "Der Ordner ist leer"),
    "Non trovo questa cartella": ("I can't find this folder", "Dossier introuvable", "No encuentro esta carpeta", "Ordner nicht gefunden"),
    "Mostra in Esplora file": ("Show in File Explorer", "Afficher dans l’Explorateur", "Mostrar en el Explorador", "Im Explorer anzeigen"),
    "Apri la cartella": ("Open the folder", "Ouvrir le dossier", "Abrir la carpeta", "Ordner öffnen"),
}


class Folders(Source):
    """Rilegge le cartelle ogni due secondi in un filo a parte: una chiavetta lenta non blocca i widget."""

    def __init__(self, app):
        super().__init__()
        self.app, self.data = app, {}

    @staticmethod
    def read(path):
        out = []
        with os.scandir(path) as d:
            for e in d:
                try:
                    s = e.stat()
                    if e.name.startswith(".") or getattr(s, "st_file_attributes", 0) & (stat.FILE_ATTRIBUTE_HIDDEN | stat.FILE_ATTRIBUTE_SYSTEM):
                        continue
                    out.append({"name": e.name, "path": e.path, "time": s.st_mtime, "dir": e.is_dir()})
                except OSError:
                    continue
        return out

    def run(self):
        while self.alive():
            new = {}
            for w in list(self.app.cfg.data["widgets"]):
                p = w["opts"].get("dir") if w["kind"] == "cartella" else ""
                if p and p not in new:
                    try:
                        new[p] = self.read(p)
                    except OSError:
                        new[p] = None
            if new != self.data:
                self.push(new)
            self.wait(2)


SOURCES = {"cartella": Folders}


class Cartella(Kind):
    id, name = "cartella", "Cartella"
    desc = "I file di una cartella a tua scelta. Doppio clic e si aprono."
    words = "file documenti download desktop esplora aprire"
    sizes, accent_name, source, wheel = ("s", "m", "l"), "", "cartella", True
    options = [Opt("dir", "Cartella", "dir", ""),
               Opt("view", "Impaginazione", "choice", "list", [("list", "Elenco"), ("grid", "Riquadri")]),
               Opt("sort", "Ordina per", "choice", "time", [("time", "Più recenti"), ("name", "Nome")])]
    ROWS = {"s": 2, "m": 4, "l": 7}

    def title(self, o): return f"{T(self.name)} · {os.path.basename(o['dir']) or o['dir']}" if o["dir"] else T(self.name)

    def size(self, o):
        n = self.ROWS[o["size"]]
        return (20 + 96 * n, 166) if o["view"] == "grid" else (320, 52 + 50 * n)

    def steps(self, app, o, put):
        from main import FolderPick, label
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(14)
        v.addWidget(label(T("Scegli una cartella, per esempio Download: il widget mostra i file che ci sono dentro."), "dim", True))
        f = FolderPick("", False)
        f.chosen.connect(lambda d: put("dir", os.path.normpath(d)))
        v.addWidget(f)
        v.addStretch()
        return [(T("Quale cartella vuoi vedere?"), w, lambda: o["dir"])]

    def scroll(self, st, step):
        a = st.get("top", 0)
        st["top"] = max(0, min(st.get("max", 0), a + step))
        return st["top"] != a

    def click(self, act, o, st, app):
        st["sel"] = act[1]["path"]
        return True

    def double(self, act, o, st, app):
        st["sel"] = act[1]["path"]
        app.launch({"id": act[1]["path"], "file": True})
        return True

    def menu(self, act, o, st, app):
        if not act:
            return ([(T("Apri la cartella"), lambda: app.launch({"id": o["dir"], "file": True}))] if o["dir"] else []), False
        p = act[1]["path"]
        return [(T("Apri"), lambda: app.launch({"id": p, "file": True})),
                (T("Mostra in Esplora file"), lambda: WIN and subprocess.Popen(f'explorer /select,"{p}"'))], True

    @staticmethod
    def sign(p, x, y, s, f):
        """Disegno di riserva finche' non c'e' l'icona vera: una cartellina o un foglio con l'estensione."""
        if f["dir"]:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#E0A431"))
            p.drawRoundedRect(QRectF(x + s * .06, y + s * .14, s * .42, s * .3), s * .06, s * .06)
            p.setBrush(QColor("#FFC94D"))
            p.drawRoundedRect(QRectF(x + s * .06, y + s * .25, s * .88, s * .6), s * .07, s * .07)
            return
        q = QPainterPath(QPointF(x + s * .18, y + s * .05))
        for a, b in ((.6, .05), (.84, .29), (.84, .95), (.18, .95)):
            q.lineTo(x + s * a, y + s * b)
        q.closeSubpath()
        p.fillPath(q, QColor("#E6E9EF"))
        ext = os.path.splitext(f["name"])[1][1:5].upper()
        text(p, x + s * .16, y + s * .5, s * .7, s * .34, ext, max(8, round(s * .23)), 700, QColor("#3A4252"), C)

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        grid, n = o["view"] == "grid", self.ROWS[o["size"]]
        if ctx.preview:
            t = time.time()
            fs = [{"name": a, "path": "", "time": t - b, "dir": c} for a, b, c in
                  (("Biglietto treno.pdf", 900, False), ("Foto vacanze", 7200, True), ("Ricetta torta.docx", 86400, False), ("Canzone.mp3", 100000, False),
                   ("Budget 2027.xlsx", 190000, False), ("Logo.png", 280000, False), ("Appunti.txt", 400000, False))]
        else:
            fs = (ctx.source("cartella") or {}).get(o["dir"], [])
        text(p, 18, 12, w - 36, 22, (os.path.basename(o["dir"]) or o["dir"]) if o["dir"] else "Download" if ctx.preview else T("Cartella"), 14, 600)
        if not fs:
            text(p, 18, 44, w - 36, 24, T("Non trovo questa cartella" if fs is None else "La cartella è vuota"), 13, color=DIM)
            return
        fs = sorted(fs, key=(lambda f: -f["time"]) if o["sort"] == "time" else (lambda f: (not f["dir"], f["name"].lower())))
        ctx.state["max"] = max(0, len(fs) - n)
        first = ctx.state["top"] = min(ctx.state.get("top", 0), ctx.state["max"])
        for i, f in enumerate(fs[first:first + n]):
            pic = ctx.app.app_icon({"id": f["path"], "file": True}) if ctx.app and not ctx.preview else None
            s = 48 if grid else 32
            x, y, cw, ch = (10 + 96 * i, 42, 96, 108) if grid else (8, 42 + 50 * i, w - 22, 50)
            if ctx.state.get("sel") == f["path"] and f["path"]:
                pill(p, x + 2, y + 1, cw - 4, ch - 2, "", QColor(255, 255, 255, 28), r=8)
            ix, iy = (x + (cw - s) / 2, y + 12) if grid else (x + 10, y + 9)
            if pic:
                p.save()
                p.setRenderHint(QPainter.SmoothPixmapTransform)
                p.drawPixmap(QRectF(ix, iy, s, s), pic, QRectF(pic.rect()))
                p.restore()
            else:
                self.sign(p, ix, iy, s, f)
            if grid:
                text(p, x + 6, y + 70, cw - 12, 20, f["name"], 12, align=C)
            else:
                text(p, x + 54, y + 6, cw - 62, 20, f["name"], 13, 500)
                text(p, x + 54, y + 25, cw - 62, 18, datetime.fromtimestamp(f["time"]).strftime("%d/%m/%Y  %H:%M"), 12, color=DIM)
            if f["path"]:
                ctx.hit(x, y, cw, ch, "file", f)
        if grid and len(fs) > n:
            k = (w - 36) * n / len(fs)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 70))
            p.drawRoundedRect(QRectF(18 + (w - 36 - k) * first / (len(fs) - n), h - 9, k, 3), 1.5, 1.5)
        elif not grid:
            scrollbar(p, w - 8, 44, h - 56, n, len(fs), first)


KIND = Cartella()
