"""Widget Store - Monitor PC: temperature di processore e scheda video, con il grafico nel tempo.
Legge solo quello che Windows mette a disposizione di tutti: niente driver e niente amministratore."""
import ctypes
from collections import deque

import psutil
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen

from core import WIN
from i18n import T
from sources import Source
from widgets import DIM, FAINT, INK, R, Kind, Opt, card, paragraph, text

VERSION = "1.0.1"
MIN = "1.4.0"
TEXTS = {
    "Monitor PC": ("PC monitor", "Moniteur du PC", "Monitor del PC", "PC-Monitor"),
    "Temperature e lavoro di processore e scheda video, con il grafico nel tempo.": ("Processor and graphics card temperature and load, with a graph over time.", "Température et charge du processeur et de la carte graphique, avec un graphique.", "Temperatura y carga del procesador y la tarjeta gráfica, con gráfico en el tiempo.", "Temperatur und Last von Prozessor und Grafikkarte, mit Verlauf."),
    "temperatura gradi cpu gpu calore ventola giochi prestazioni grafico": ("temperature degrees cpu gpu heat games performance graph", "température degrés cpu gpu chaleur jeux performances", "temperatura grados cpu gpu calor juegos rendimiento", "temperatur grad cpu gpu hitze spiele leistung"),
    "Processore": ("Processor", "Processeur", "Procesador", "Prozessor"),
    "Scheda video": ("Graphics card", "Carte graphique", "Tarjeta gráfica", "Grafikkarte"),
    "Grafico": ("Graph", "Graphique", "Gráfico", "Verlauf"),
    "1 minuto": ("1 minute", "1 minute", "1 minuto", "1 Minute"),
    "10 minuti": ("10 minutes", "10 minutes", "10 minutos", "10 Minuten"),
    "1 ora": ("1 hour", "1 heure", "1 hora", "1 Stunde"),
    "Temperatura": ("Temperature", "Température", "Temperatura", "Temperatur"),
    "Lavoro": ("Load", "Charge", "Carga", "Last"),
    "al lavoro": ("load", "de charge", "de carga", "Last"),
    "Questo PC non comunica la temperatura.": ("This PC does not report its temperature.", "Ce PC ne communique pas sa température.", "Este PC no comunica la temperatura.", "Dieser PC meldet keine Temperatur."),
}


class Pdh:
    """I contatori di Windows, gli stessi di Gestione attività."""
    class Value(ctypes.Structure):
        _fields_ = [("status", ctypes.c_ulong), ("v", ctypes.c_double)]

    def __init__(self, paths):
        class Item(ctypes.Structure):
            _fields_ = [("name", ctypes.c_wchar_p), ("value", Pdh.Value)]
        self.Item, self.d = Item, ctypes.WinDLL("pdh")
        P = ctypes.c_void_p
        self.d.PdhOpenQueryW.argtypes = [P, ctypes.c_size_t, P]
        self.d.PdhAddEnglishCounterW.argtypes = [P, ctypes.c_wchar_p, ctypes.c_size_t, P]
        self.d.PdhCollectQueryData.argtypes = self.d.PdhCloseQuery.argtypes = [P]
        self.d.PdhGetFormattedCounterArrayW.argtypes = [P, ctypes.c_ulong, P, P, P]
        self.q, self.c = P(), {}
        self.d.PdhOpenQueryW(None, 0, ctypes.byref(self.q))
        for k, path in paths.items():
            c = P()
            if self.d.PdhAddEnglishCounterW(self.q, path, 0, ctypes.byref(c)) == 0:
                self.c[k] = c

    def read(self):
        self.d.PdhCollectQueryData(self.q)
        return {k: self.values(c) for k, c in self.c.items()}

    def values(self, c):
        size, n = ctypes.c_ulong(0), ctypes.c_ulong(0)
        self.d.PdhGetFormattedCounterArrayW(c, 0x200, ctypes.byref(size), ctypes.byref(n), None)
        if not size.value:
            return []
        b = ctypes.create_string_buffer(size.value)
        if self.d.PdhGetFormattedCounterArrayW(c, 0x200, ctypes.byref(size), ctypes.byref(n), b):
            return []
        rows = ctypes.cast(b, ctypes.POINTER(self.Item))
        return [(rows[i].name, rows[i].value.v) for i in range(n.value) if rows[i].value.status in (0, 1)]

    def close(self): self.d.PdhCloseQuery(self.q)


U = ctypes.c_uint  # queste strutture stanno qui fuori: crearle a ogni lettura riempirebbe la memoria


class Adapter(ctypes.Structure):
    _fields_ = [("h", U), ("luid", U * 2), ("sources", U), ("move", U)]


class Enum(ctypes.Structure):
    _fields_ = [("n", U), ("list", ctypes.POINTER(Adapter))]


class Ask(ctypes.Structure):
    _fields_ = [("h", U), ("kind", U), ("data", ctypes.c_void_p), ("size", U)]


class Perf(ctypes.Structure):
    _fields_ = [("index", U), ("clocks", ctypes.c_ulonglong * 5), ("fan", U), ("power", U), ("temp", U), ("state", ctypes.c_ubyte)]


class Close(ctypes.Structure):
    _fields_ = [("h", U)]


def gpu_temperatures():
    """[(nome, gradi)] di ogni scheda video, come in Gestione attività. Le integrate spesso non la comunicano."""
    g = ctypes.WinDLL("gdi32")
    e = Enum(0, None)
    if g.D3DKMTEnumAdapters2(ctypes.byref(e)) or not e.n:
        return []
    box = (Adapter * e.n)()
    e.list = box
    if g.D3DKMTEnumAdapters2(ctypes.byref(e)):
        return []
    out = []
    for a in box[:e.n]:
        name, perf = ctypes.create_unicode_buffer(1040), Perf()
        g.D3DKMTQueryAdapterInfo(ctypes.byref(Ask(a.h, 8, ctypes.cast(name, ctypes.c_void_p), ctypes.sizeof(name))))
        ok = g.D3DKMTQueryAdapterInfo(ctypes.byref(Ask(a.h, 62, ctypes.cast(ctypes.byref(perf), ctypes.c_void_p), ctypes.sizeof(perf)))) == 0
        g.D3DKMTCloseAdapter(ctypes.byref(Close(a.h)))
        if "Basic Render" not in name.value:
            out.append((name.value, perf.temp / 10 if ok and 0 < perf.temp < 1500 else None))
    return out


def pick_cpu(zones):
    """La zona piu' calda tra quelle credibili (i valori arrivano in kelvin)."""
    v = [k - 273.15 for _, k in zones if 283 < k < 393]
    return max(v) if v else None


class Sensors(Source):
    KEYS = ("cpu", "gpu", "cpu_t", "gpu_t")

    def __init__(self, app):
        super().__init__()
        self.data = {k: None for k in self.KEYS} | {"gpu_name": "", "hist": {k: deque(maxlen=3600) for k in self.KEYS}}

    def run(self):
        pdh = Pdh({"zone": r"\Thermal Zone Information(*)\Temperature", "gpu": r"\GPU Engine(*)\Utilization Percentage"}) if WIN else None
        psutil.cpu_percent()
        try:
            while self.alive():
                self.wait(1)
                now = {"cpu": psutil.cpu_percent(), "gpu": None, "cpu_t": None, "gpu_t": None}
                name = ""
                if pdh:
                    d = pdh.read()
                    now["cpu_t"] = pick_cpu(d.get("zone", []))
                    kinds = {}
                    for n, v in d.get("gpu", []):  # ogni programma usa un po' di scheda: si somma per motore e vale il piu' carico
                        k = n[n.find("luid"):]
                        kinds[k] = kinds.get(k, 0) + v
                    now["gpu"] = min(100.0, max(kinds.values())) if kinds else None
                    try:
                        cards = gpu_temperatures()
                    except (OSError, AttributeError):  # Windows troppo vecchio
                        cards = []
                    if cards:
                        name, now["gpu_t"] = max(cards, key=lambda a: (a[1] is not None, a[1] or 0))
                h = self.data["hist"]
                for k, v in now.items():
                    h[k].append(v)
                self.push({**now, "gpu_name": name, "hist": h})
        finally:
            if pdh:
                pdh.close()


SOURCES = {"monitor": Sensors}


def curve(p, x, y, w, h, vals, lo, hi, color, fill=True):
    """Una linea nel tempo: il presente e' a destra, dove manca il dato la linea si interrompe."""
    runs, now = [], []
    for i, v in enumerate(vals):
        if v is None:
            if len(now) > 1:
                runs.append(now)
            now = []
        else:
            now.append(QPointF(x + w * i / max(1, len(vals) - 1), y + h - h * (max(lo, min(hi, v)) - lo) / (hi - lo)))
    if len(now) > 1:
        runs.append(now)
    for pts in runs:
        line = QPainterPath(pts[0])
        for q in pts[1:]:
            line.lineTo(q)
        if fill:
            a = QPainterPath(line)
            a.lineTo(pts[-1].x(), y + h)
            a.lineTo(pts[0].x(), y + h)
            c = QColor(color)
            c.setAlpha(34)
            p.fillPath(a, c)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(color, 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(line)


def squeeze(hist, seconds, points=90):
    """Gli ultimi secondi ridotti a pochi punti: di ogni gruppo resta il valore piu' alto, cosi' i picchi si vedono."""
    v = list(hist)[-seconds:]
    v = [None] * (seconds - len(v)) + v
    k = max(1, seconds // points)
    out = []
    for i in range(0, seconds, k):
        g = [a for a in v[i:i + k] if a is not None]
        out.append(max(g) if g else None)
    return out


class Monitor(Kind):
    id, name = "monitor", "Monitor PC"
    desc = "Temperature e lavoro di processore e scheda video, con il grafico nel tempo."
    words = "temperatura gradi cpu gpu calore ventola giochi prestazioni grafico"
    accent, sizes, source = "#4CA3FF", ("m", "l"), "monitor"
    options = [Opt("span", "Grafico", "choice", 600, [(60, "1 minuto"), (600, "10 minuti"), (3600, "1 ora")]),
               Opt("unit", "Temperatura", "choice", "c", [("c", "°C"), ("f", "°F")])]

    def size(self, o): return (360, 236) if o["size"] == "m" else (360, 408)

    @staticmethod
    def sample():
        t = [46, 47, 47, 49, 52, 58, 63, 66, 68, 67, 69, 71, 70, 66, 61, 57, 55, 54, 56, 58, 57, 56]
        u = [12, 14, 13, 30, 52, 61, 70, 74, 68, 72, 77, 71, 60, 41, 30, 22, 18, 24, 31, 28, 22, 24]
        return {"cpu": 24, "gpu": 41, "cpu_t": 56, "gpu_t": 62, "gpu_name": ""}, {
            "cpu_t": t, "gpu_t": [a + 5 - (i % 5) + (4 if i > 14 else 0) for i, a in enumerate(t)], "cpu": u, "gpu": [max(4, min(96, 96 - a)) for a in u]}

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        if ctx.preview:
            d, hist = self.sample()
        else:
            d = ctx.source("monitor")
            if not d:
                text(p, 18, 13, w - 36, 20, T("Monitor PC"), 14, 600)
                return
            hist = {k: squeeze(v, o["span"]) for k, v in d["hist"].items()}
        a = QColor(o["accent"])
        b = QColor("#FF8A4C" if o["accent"].lower() != "#ff8a4c" else "#4CA3FF")
        deg = lambda v: "–" if v is None else f"{round(v * 9 / 5 + 32 if o['unit'] == 'f' else v)}°"
        hw = (w - 36) / 2
        for i, (name, k, c) in enumerate((("Processore", "cpu", a), ("Scheda video", "gpu", b))):
            x, t, use = 18 + hw * i, d[k + "_t"], d[k]
            p.setPen(Qt.NoPen)
            p.setBrush(c)
            p.drawEllipse(QPointF(x + 4, 23), 4, 4)
            text(p, x + 15, 13, hw - 20, 20, T(name), 13, 600)
            text(p, x, 34, hw, 44, deg(t), 36, 600, QColor("#FF6B6B") if t is not None and t >= 90 else INK)
            text(p, x, 78, hw - 8, 18, "–" if use is None else f"{round(use)}% {T('al lavoro')}", 12, color=DIM)
        temps = [v for k in ("cpu_t", "gpu_t") for v in hist[k] if v is not None]
        some = bool(temps) or d["cpu_t"] is not None or d["gpu_t"] is not None
        if o["size"] == "l":
            self.plot(p, o, T("Temperatura"), 110, 122, w, hist, "_t", a, b, temps, some)
            self.plot(p, o, T("Lavoro"), 258, 122, w, hist, "", a, b, None, True)
        else:
            self.plot(p, o, "", 104, 104, w, hist, "_t" if some else "", a, b, temps if some else None, True)

    @staticmethod
    def plot(p, o, name, y, h, w, hist, tail, a, b, temps, some):
        if name:
            text(p, 18, y, w - 36, 18, name, 12, 600, DIM)
            y, h = y + 22, h - 22
        if not some:
            for i, s in enumerate(paragraph(13, 400, w - 36, T("Questo PC non comunica la temperatura."))):
                text(p, 18, y + 14 + 19 * i, w - 36, 19, s, 13, color=DIM)
            return
        lo, hi = (max(0, min(temps) // 10 * 10 - 10), max(80, max(temps) // 10 * 10 + 10)) if temps else (0, 100)
        gw = w - 36 - 34
        for i in range(3):
            yy, v = y + h * i / 2, hi - (hi - lo) * i / 2
            p.setPen(QPen(FAINT, 1))
            p.drawLine(QPointF(18, yy), QPointF(18 + gw, yy))
            v = v * 9 / 5 + 32 if tail and o["unit"] == "f" else v
            text(p, w - 50, yy - 8, 32, 16, f"{round(v)}{'°' if tail else '%'}", 11, color=DIM, align=R)
        curve(p, 18, y, gw, h, hist["gpu" + tail], lo, hi, b)
        curve(p, 18, y, gw, h, hist["cpu" + tail], lo, hi, a)
        word = {60: "1 minuto", 600: "10 minuti", 3600: "1 ora"}[o["span"]]
        if y + h + 20 < Monitor().size(o)[1]:
            text(p, 18, y + h + 3, gw, 16, T(word), 11, color=DIM)


KIND = Monitor()
