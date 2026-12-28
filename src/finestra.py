"""Widget Store - Finestra sul mondo: una finestra con dietro la webcam di un posto a caso, che cambia ogni ora."""
import random, time, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen

import core
from i18n import T
from sources import Source
from widgets import C, INK, R, Kind, Opt, text

VERSION = "1.0.0"
MIN = "2.0.0"
TEXTS = {
    "Finestra sul mondo": ("Window on the world", "Fenêtre sur le monde", "Ventana al mundo", "Fenster zur Welt"),
    "Una webcam di un posto a caso nel mondo. Ogni ora cambia panorama.": ("A webcam from a random place in the world. A new view every hour.", "La webcam d’un lieu au hasard dans le monde. Une nouvelle vue chaque heure.", "La webcam de un lugar al azar del mundo. Cada hora cambia la vista.", "Eine Webcam von einem zufälligen Ort der Welt. Jede Stunde ein neuer Blick."),
    "webcam diretta viaggio panorama mondo città vulcano spiaggia neve": ("webcam live travel view world city volcano beach snow", "webcam direct voyage vue monde ville volcan plage neige", "webcam directo viaje vista mundo ciudad volcán playa nieve", "webcam live reise aussicht welt stadt vulkan strand schnee"),
    "Colore della finestra": ("Window color", "Couleur de la fenêtre", "Color de la ventana", "Fensterfarbe"),
    "Legno": ("Wood", "Bois", "Madera", "Holz"),
    "Bianca": ("White", "Blanche", "Blanca", "Weiß"),
    "Scura": ("Dark", "Sombre", "Oscura", "Dunkel"),
    "Cambia posto": ("Change place", "Changer de lieu", "Cambiar de lugar", "Ort wechseln"),
    "Apro la finestra…": ("Opening the window…", "Ouverture de la fenêtre…", "Abriendo la ventana…", "Fenster wird geöffnet…"),
    "Vulcano Kilauea, Hawaii": ("Kilauea volcano, Hawaii", "Volcan Kilauea, Hawaï", "Volcán Kilauea, Hawái", "Vulkan Kilauea, Hawaii"),
    "Spiaggia della California": ("California beach", "Plage de Californie", "Playa de California", "Strand in Kalifornien"),
    "Monte Rainier, Stati Uniti": ("Mount Rainier, United States", "Mont Rainier, États-Unis", "Monte Rainier, Estados Unidos", "Mount Rainier, USA"),
    "Yellowstone, Stati Uniti": ("Yellowstone, United States", "Yellowstone, États-Unis", "Yellowstone, Estados Unidos", "Yellowstone, USA"),
    "Times Square, New York": ("Times Square, New York", "Times Square, New York", "Times Square, Nueva York", "Times Square, New York"),
    "Piccadilly Circus, Londra": ("Piccadilly Circus, London", "Piccadilly Circus, Londres", "Piccadilly Circus, Londres", "Piccadilly Circus, London"),
    "Trafalgar Square, Londra": ("Trafalgar Square, London", "Trafalgar Square, Londres", "Trafalgar Square, Londres", "Trafalgar Square, London"),
    "Lapponia, Saariselkä": ("Lapland, Saariselkä", "Laponie, Saariselkä", "Laponia, Saariselkä", "Lappland, Saariselkä"),
    "Lapponia, Kilpisjärvi": ("Lapland, Kilpisjärvi", "Laponie, Kilpisjärvi", "Laponia, Kilpisjärvi", "Lappland, Kilpisjärvi"),
    "Confine tra Finlandia e Norvegia": ("Border of Finland and Norway", "Frontière Finlande-Norvège", "Frontera de Finlandia y Noruega", "Grenze Finnland-Norwegen"),
    "Baia di Hong Kong": ("Hong Kong harbour", "Baie de Hong Kong", "Bahía de Hong Kong", "Hafen von Hongkong"),
    "Strade di Hong Kong": ("Streets of Hong Kong", "Rues de Hong Kong", "Calles de Hong Kong", "Straßen von Hongkong"),
}
# chiave: nome, fuso, immagine, chi la pubblica, bella anche di notte. Solo webcam di enti pubblici
PLACES = {
    "kilauea": ("Vulcano Kilauea, Hawaii", "Pacific/Honolulu", "https://volcanoes.usgs.gov/observatories/hvo/cams/V1cam/images/M.jpg", "USGS", True),
    "california": ("Spiaggia della California", "America/Los_Angeles", "https://cmgp-coastcam.s3-us-west-2.amazonaws.com/cameras/sunset/latest/c1_snap.jpg", "USGS", False),
    "rainier": ("Monte Rainier, Stati Uniti", "America/Los_Angeles", "https://www.nps.gov/webcams-mora/mountain.jpg", "National Park Service", False),
    "yellowstone": ("Yellowstone, Stati Uniti", "America/Denver", "https://www.nps.gov/webcams-yell/mammoth_arch.jpg", "National Park Service", False),
    "newyork": ("Times Square, New York", "America/New_York", "https://webcams.nyctmc.org/api/cameras/1927b469-e2dc-4943-a70c-e6e52fd4c48c/image", "NYC DOT", True),
    "piccadilly": ("Piccadilly Circus, Londra", "Europe/London", "https://s3-eu-west-1.amazonaws.com/jamcams.tfl.gov.uk/00001.07450.jpg", "TfL", True),
    "trafalgar": ("Trafalgar Square, Londra", "Europe/London", "https://s3-eu-west-1.amazonaws.com/jamcams.tfl.gov.uk/00001.06502.jpg", "TfL", True),
    "saariselka": ("Lapponia, Saariselkä", "Europe/Helsinki", "https://weathercam.digitraffic.fi/C1450401.jpg", "Fintraffic", False),
    "kilpisjarvi": ("Lapponia, Kilpisjärvi", "Europe/Helsinki", "https://weathercam.digitraffic.fi/C1453501.jpg", "Fintraffic", False),
    "nuorgam": ("Confine tra Finlandia e Norvegia", "Europe/Helsinki", "https://weathercam.digitraffic.fi/C1453301.jpg", "Fintraffic", False),
    "victoria": ("Baia di Hong Kong", "Asia/Hong_Kong", "https://www.hko.gov.hk/wxinfo/aws/hko_mica/vpb/latest_VPB.jpg", "Hong Kong Observatory", True),
    "hongkong": ("Strade di Hong Kong", "Asia/Hong_Kong", "https://tdcctv.data.one.gov.hk/K107F.JPG", "data.gov.hk", True),
}


def good_now(k):
    """Di giorno vanno bene tutti; di notte solo le citta' illuminate e il vulcano."""
    _, tz, _, _, night = PLACES[k]
    return night or 8 <= datetime.now(ZoneInfo(tz)).hour < 17


def next_place(old, bad=()):
    some = [k for k in PLACES if k != old and k not in bad]
    return random.choice([k for k in some if good_now(k)] or some or list(PLACES))


def picture(url):
    req = urllib.request.Request(url, headers={"User-Agent": f"WindowWidget/{core.VERSION}"})
    with urllib.request.urlopen(req, timeout=15) as r:
        im = QImage.fromData(r.read(12_000_000))
    if im.isNull() or im.width() < 200:
        raise ValueError("immagine non valida")
    return im.scaled(QSize(1000, 1000), Qt.KeepAspectRatio, Qt.SmoothTransformation) if im.width() > 1000 or im.height() > 1000 else im


class World(Source):
    """data: {place, image, at}. L'immagine si aggiorna ogni minuto, il posto ogni ora."""
    HOUR = 3600

    def __init__(self, app):
        super().__init__()

    def run(self):
        place, since, bad = next_place(""), time.time(), []
        while self.alive():
            if time.time() - since > self.HOUR:
                bad = [place]
                place, since = next_place(place), time.time()
            try:
                im = picture(PLACES[place][2])
                self.push({"place": place, "image": im, "at": time.time()})
                bad = []
            except (OSError, ValueError) as e:
                bad.append(place)
                if len(bad) >= len(PLACES):  # non risponde nessuno: non c'e' internet
                    bad = []
                    self.push(self.data, repr(e))
                    if self.wait(60):
                        place = next_place(place)
                    continue
                place = next_place(place, bad)
                continue
            if self.wait(60):  # «Cambia posto»
                bad = [place]  # se il prossimo non risponde, non si torna a quello di prima
                place, since = next_place(place), time.time()


SOURCES = {"finestra": World}
WOOD = {"wood": ("#A9713F", "#7C4E27", "#C58E58"), "white": ("#EEF0F3", "#C3C9D2", "#FFFFFF"), "dark": ("#30343D", "#1B1E24", "#454B57")}


class Finestra(Kind):
    id, name = "finestra", "Finestra sul mondo"
    desc = "Una webcam di un posto a caso nel mondo. Ogni ora cambia panorama."
    words = "webcam diretta viaggio panorama mondo città vulcano spiaggia neve"
    accent, accent_name, sizes, source, back = "#4CA3FF", "", ("m", "l"), "finestra", False
    options = [Opt("wood", "Colore della finestra", "choice", "white", [("white", "Bianca"), ("wood", "Legno"), ("dark", "Scura")])]

    def size(self, o): return (350, 268) if o["size"] == "m" else (520, 384)

    def menu(self, act, o, st, app):
        return [(T("Cambia posto"), lambda: app.sources["finestra"].send("next"))], False

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        main, low, high = (QColor(x) for x in WOOD[o["wood"]])
        b, sill = 14, 46  # spessore della cornice, davanzale
        glass = QRectF(b, b, w - 2 * b, h - b - sill)
        frame = QPainterPath()
        frame.addRoundedRect(QRectF(1, 1, w - 2, h - 22), 6, 6)
        g = QLinearGradient(0, 0, w, h)
        g.setColorAt(0, high)
        g.setColorAt(.5, main)
        g.setColorAt(1, low)
        p.fillPath(frame, g)
        d = None if ctx.preview else ctx.source("finestra")
        p.save()
        p.setClipRect(glass)
        if d:
            im = d["image"]
            k = max(glass.width() / im.width(), glass.height() / im.height())
            ww, hh = im.width() * k, im.height() * k
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawImage(QRectF(glass.center().x() - ww / 2, glass.center().y() - hh / 2, ww, hh), im)
        else:
            self.view(p, glass)
            if not ctx.preview:
                bad = ctx.app.sources["finestra"].error
                text(p, glass.x() + 10, glass.center().y() - 14, glass.width() - 20, 28, T("Nessuna connessione, riprovo tra poco" if bad else "Apro la finestra…"), 15, 600, align=C)
        shine = QPainterPath(QPointF(glass.x() + glass.width() * .08, glass.y()))  # un riflesso leggero sul vetro
        for x, y in ((.26, 0), (.06, 1), (-.12, 1)):
            shine.lineTo(glass.x() + glass.width() * x, glass.y() + glass.height() * y)
        shine.closeSubpath()
        p.fillPath(shine, QColor(255, 255, 255, 20))
        p.restore()
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(0, 0, 0, 90), 2))
        p.drawRect(glass)
        # il davanzale con il nome del posto
        s = QRectF(0, h - 40, w, 40)
        q = QPainterPath()
        q.addRoundedRect(s, 5, 5)
        g = QLinearGradient(0, s.y(), 0, h)
        g.setColorAt(0, high)
        g.setColorAt(.25, main)
        g.setColorAt(1, low)
        p.fillPath(q, g)
        ink = QColor("#22262D") if o["wood"] == "white" else INK
        name, tz, _, who, _ = PLACES[d["place"]] if d else PLACES["california"]
        now = datetime.now(ZoneInfo(tz))
        text(p, 14, h - 39, w - 92, 22, T(name), 14, 600, ink)
        soft = QColor(ink)
        soft.setAlpha(180)
        text(p, 14, h - 21, w - 92, 16, who, 11, color=soft)
        text(p, w - 74, h - 38, 60, 36, now.strftime("%H:%M"), 17, 700, ink, R)

    @staticmethod
    def view(p, r):
        """Il panorama disegnato, per l'anteprima e finche' non arriva la foto."""
        g = QLinearGradient(0, r.y(), 0, r.bottom())
        g.setColorAt(0, QColor("#5BB4F5"))
        g.setColorAt(.6, QColor("#D8F0FF"))
        p.fillRect(r, g)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#FFE28A"))
        p.drawEllipse(QPointF(r.right() - r.width() * .2, r.y() + r.height() * .22), r.height() * .09, r.height() * .09)
        for c, pts in (("#7FA3C7", ((0, .62), (.18, .36), (.34, .56), (.55, .3), (.78, .58), (1, .42), (1, 1), (0, 1))), ("#4F8F6B", ((0, .7), (.3, .58), (.6, .7), (1, .6), (1, 1), (0, 1)))):
            q = QPainterPath(QPointF(r.x() + r.width() * pts[0][0], r.y() + r.height() * pts[0][1]))
            for x, y in pts[1:]:
                q.lineTo(r.x() + r.width() * x, r.y() + r.height() * y)
            p.fillPath(q, QColor(c))
        p.fillRect(QRectF(r.x(), r.y() + r.height() * .76, r.width(), r.height() * .24), QColor("#2F86C9"))
        q = QPainterPath(QPointF(r.x(), r.bottom()))
        q.quadTo(QPointF(r.center().x(), r.y() + r.height() * .8), QPointF(r.right(), r.bottom()))
        p.fillPath(q, QColor("#F2DDA8"))


KIND = Finestra()


def check():
    for k, (name, tz, url, who, _) in PLACES.items():
        ZoneInfo(tz)
        assert url.startswith("https://") and name in TEXTS, k
    a = next_place("kilauea")
    assert a != "kilauea" and next_place("x", [k for k in PLACES if k != "piccadilly"]) == "piccadilly"
