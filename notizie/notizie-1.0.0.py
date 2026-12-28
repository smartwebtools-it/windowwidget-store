"""Widget Store - Ultime notizie: i titoli del momento che scorrono piano. Un clic apre l'articolo."""
import time, urllib.request
import xml.etree.ElementTree as ET

from PySide6.QtCore import QRectF, Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices

import core, i18n
from i18n import T
from sources import Source
from widgets import DIM, INK, R, Kind, Opt, card, paragraph, text

VERSION = "1.0.0"
MIN = "2.0.0"
TEXTS = {
    "Ultime notizie": ("Latest news", "Dernières infos", "Últimas noticias", "Aktuelle Nachrichten"),
    "I titoli del momento scorrono piano. Clicca e leggi l'articolo.": ("The latest headlines scroll slowly. Click to read the story.", "Les titres du moment défilent lentement. Cliquez pour lire l’article.", "Los titulares del momento pasan despacio. Haz clic para leer el artículo.", "Die aktuellen Schlagzeilen laufen langsam durch. Klick öffnet den Artikel."),
    "notizie giornale titoli attualità cronaca ansa news": ("news newspaper headlines current affairs bbc", "infos journal titres actualité france 24", "noticias periódico titulares actualidad el país", "nachrichten zeitung schlagzeilen aktuell tagesschau"),
    "Fai scorrere i titoli": ("Scroll the headlines", "Faire défiler les titres", "Desplazar los titulares", "Schlagzeilen laufen lassen"),
    "Carico le notizie…": ("Loading the news…", "Chargement des infos…", "Cargando noticias…", "Nachrichten werden geladen…"),
    "La squadra di casa vince all'ultimo minuto": ("The home team wins in the last minute", "L’équipe locale gagne à la dernière minute", "El equipo local gana en el último minuto", "Heimmannschaft gewinnt in letzter Minute"),
    "Scoperta una nuova specie di farfalla": ("A new species of butterfly is discovered", "Découverte d’une nouvelle espèce de papillon", "Descubren una nueva especie de mariposa", "Neue Schmetterlingsart entdeckt"),
    "Neve in arrivo sulle montagne nel fine settimana": ("Snow on the way to the mountains this weekend", "De la neige attendue en montagne ce week-end", "Llega la nieve a las montañas este fin de semana", "Schnee am Wochenende in den Bergen erwartet"),
    "Riapre il museo dopo due anni di lavori": ("The museum reopens after two years of works", "Le musée rouvre après deux ans de travaux", "El museo reabre tras dos años de obras", "Museum öffnet nach zwei Jahren Umbau wieder"),
}
FEEDS = {"it": ("ANSA", "https://www.ansa.it/sito/ansait_rss.xml"), "en": ("BBC News", "https://feeds.bbci.co.uk/news/rss.xml"),
         "fr": ("France 24", "https://www.france24.com/fr/rss"), "es": ("El País", "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/portada"),
         "de": ("tagesschau", "https://www.tagesschau.de/index~rss2.xml")}


def read_feed(raw):
    """I titoli e gli indirizzi di un elenco RSS."""
    out, seen = [], set()
    for a in ET.fromstring(raw).iter("item"):
        s, u = " ".join((a.findtext("title") or "").split()), (a.findtext("link") or "").strip()
        if s and u.startswith(("https://", "http://")) and s not in seen:
            seen.add(s)
            out.append({"text": s, "url": u})
    return out[:25]


class News(Source):
    """data: {lang, name, rows, at}. Ogni dieci minuti, nella lingua del programma."""

    def __init__(self, app):
        super().__init__()

    def run(self):
        while self.alive():
            l = i18n.lang()
            name, url = FEEDS[l]
            old = self.data or {}
            if old.get("lang") != l or time.time() - old.get("at", 0) > 600:
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": f"WindowWidget/{core.VERSION}"})
                    with urllib.request.urlopen(req, timeout=15) as r:
                        rows = read_feed(r.read(4_000_000))
                    if not rows:
                        raise ValueError("nessun titolo")
                    self.push({"lang": l, "name": name, "rows": rows, "at": time.time()})
                except (OSError, ValueError, ET.ParseError) as e:
                    self.push(old if old.get("lang") == l else None, repr(e))
                    self.wait(60)
                    continue
            self.wait(15)


SOURCES = {"notizie": News}


class Notizie(Kind):
    id, name = "notizie", "Ultime notizie"
    desc = "I titoli del momento scorrono piano. Clicca e leggi l'articolo."
    words = "notizie giornale titoli attualità cronaca ansa news"
    accent, sizes, source, moves, hovers, wheel = "#FF6B61", ("m", "l"), "notizie", True, True, True
    options = [Opt("roll", "Fai scorrere i titoli", "bool", True)]
    SPEED = 11  # punti al secondo

    def size(self, o): return (350, 214) if o["size"] == "m" else (380, 420)

    def hover(self, x, y, o, st, app):
        st["over"] = time.monotonic()  # con il mouse sopra ci si ferma, cosi' si riesce a cliccare
        return False

    def frame(self, o, st, app):
        now = time.monotonic()
        dt = min(.1, now - st.get("now", now))
        st["now"] = now
        if not o["roll"] or now - st.get("over", -9) < 2.5 or not st.get("tall"):
            return False
        st["y"] = (st.get("y", 0) + self.SPEED * dt) % st["tall"]
        if abs(st["y"] - st.get("drawn", -9)) < .7:  # meno di un punto: non si vedrebbe
            return False
        st["drawn"] = st["y"]
        return True

    def scroll(self, st, step):
        if st.get("tall"):
            st["y"] = (st.get("y", 0) + 42 * step) % st["tall"]
            st["over"] = time.monotonic()
            return True
        return False

    def click(self, act, o, st, app):
        QDesktopServices.openUrl(QUrl(act[1]))
        return False

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        c = QColor(o["accent"])
        text(p, 18, 12, 200, 22, T("Ultime notizie"), 15, 600)
        d = {"name": FEEDS[i18n.lang()][0], "rows": [{"text": T(s), "url": ""} for s in ("La squadra di casa vince all'ultimo minuto", "Scoperta una nuova specie di farfalla",
             "Neve in arrivo sulle montagne nel fine settimana", "Riapre il museo dopo due anni di lavori")]} if ctx.preview else ctx.source("notizie")
        if not d or not d.get("rows"):
            bad = not ctx.preview and ctx.app.sources["notizie"].error
            text(p, 18, 44, w - 36, 20, T("Nessuna connessione, riprovo tra poco" if bad else "Carico le notizie…"), 13, color=DIM)
            return
        text(p, w - 128, 12, 110, 22, d["name"], 12, color=DIM, align=R)
        top, room, st = 42, h - 42 - 10, ctx.state
        if st.get("of") is not d["rows"]:
            st["of"], st["blocks"] = d["rows"], [paragraph(14, 400, w - 58, a["text"])[:3] for a in d["rows"]]
            st["tall"] = 0 if ctx.preview else sum(19 * len(b) + 15 for b in st["blocks"])
        if 0 < st["tall"] < room:  # pochi titoli: ci stanno tutti
            st["tall"] = 0
        y, i, n = top - (st.get("y", 0) if st["tall"] else 0), 0, len(d["rows"])
        p.save()
        p.setClipRect(QRectF(0, top, w, room))
        while y < top + room and (i < n or st["tall"]) and i < 3 * n:
            a, b = d["rows"][i % n], st["blocks"][i % n]
            t = 19 * len(b) + 15
            if y + t > top:
                p.setPen(Qt.NoPen)
                p.setBrush(c)
                p.drawRoundedRect(QRectF(18, y + 4, 3, t - 15), 1.5, 1.5)
                for j, s in enumerate(b):
                    text(p, 32, y + 19 * j, w - 50, 19, s, 14, color=INK)
                u, v = max(top, y - 6), min(top + room, y + t - 6)
                if a["url"] and v > u:
                    ctx.hit(10, u, w - 20, v - u, "open", a["url"])
            y += t
            i += 1
        p.restore()


KIND = Notizie()


def check():
    rows = read_feed(b'<?xml version="1.0"?><rss><channel><title>x</title><item><title><![CDATA[Uno  & due]]></title><link>https://a.it/1</link></item><item><title>Uno  &amp; due</title><link>https://a.it/2</link></item><item><title>Tre</title><link>javascript:1</link></item></channel></rss>')
    assert rows == [{"text": "Uno & due", "url": "https://a.it/1"}], rows
