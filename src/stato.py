"""Widget Store - Sta funzionando?: prova a raggiungere i servizi piu' usati e dice se rispondono."""
import threading, time, urllib.error, urllib.request

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor

import core
from i18n import T
from sources import Source
from widgets import DIM, INK, R, Kind, card, paragraph, pill, text

VERSION = "1.0.0"
MIN = "2.0.0"
TEXTS = {
    "Sta funzionando?": ("Is it working?", "Ça marche ?", "¿Funciona?", "Geht es gerade?"),
    "WhatsApp, Instagram, Gmail e gli altri: rispondono o sono in tilt?": ("WhatsApp, Instagram, Gmail and more: are they up or down?", "WhatsApp, Instagram, Gmail et les autres : en ligne ou en panne ?", "WhatsApp, Instagram, Gmail y otros: ¿responden o están caídos?", "WhatsApp, Instagram, Gmail und mehr: erreichbar oder gestört?"),
    "servizi down tilt offline internet whatsapp instagram gmail youtube stato problemi": ("services down outage offline internet whatsapp instagram gmail youtube status problems", "services panne hors ligne internet whatsapp instagram gmail youtube état problèmes", "servicios caída fallo internet whatsapp instagram gmail youtube estado problemas", "dienste störung ausfall offline internet whatsapp instagram gmail youtube status probleme"),
    "Controllo…": ("Checking…", "Vérification…", "Comprobando…", "Wird geprüft…"),
    "Controlla adesso": ("Check now", "Vérifier maintenant", "Comprobar ahora", "Jetzt prüfen"),
    "Funziona tutto": ("Everything works", "Tout fonctionne", "Todo funciona", "Alles funktioniert"),
    "Qualcuno è lento": ("Some are slow", "Certains sont lents", "Algunos van lentos", "Einige sind langsam"),
    "Il tuo internet non funziona": ("Your internet is not working", "Votre internet ne fonctionne pas", "Tu internet no funciona", "Dein Internet funktioniert nicht"),
    "Non risponde nessuno, quindi il problema è la tua connessione, non i servizi.": ("Nothing responds, so the problem is your connection, not the services.", "Rien ne répond : le problème vient de votre connexion, pas des services.", "No responde nada: el problema es tu conexión, no los servicios.", "Nichts antwortet: Das Problem ist deine Verbindung, nicht die Dienste."),
}
TEXTS["Qualcuno non risponde"] = ("Some are not responding", "Certains ne répondent pas", "Algunos no responden", "Einige antworten nicht")
# nome, colore, indirizzo da provare, pagina di stato ufficiale se c'e'
SITES = [("WhatsApp", "#25D366", "https://web.whatsapp.com/", ""), ("Instagram", "#E1306C", "https://www.instagram.com/", ""),
         ("Gmail", "#EA4335", "https://mail.google.com/mail/", ""), ("YouTube", "#FF3B30", "https://www.youtube.com/generate_204", ""),
         ("Facebook", "#1877F2", "https://www.facebook.com/", ""), ("Spotify", "#1DB954", "https://open.spotify.com/", ""),
         ("TikTok", "#25F4EE", "https://www.tiktok.com/", ""), ("Netflix", "#E50914", "https://www.netflix.com/", ""),
         ("Amazon", "#FF9900", "https://www.amazon.com/", ""), ("X", "#E6E9EF", "https://x.com/", ""),
         ("ChatGPT", "#10A37F", "https://chatgpt.com/", "https://status.openai.com/api/v2/status.json"),
         ("Discord", "#5865F2", "https://discord.com/", "https://discordstatus.com/api/v2/status.json")]
SLOW = 4.0


def ask(url, limit=10):
    """Quanto ci mette a rispondere e con che codice. None se non risponde affatto."""
    t = time.monotonic()
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) WindowWidget", "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=limit) as r:
            code = r.status
            r.read(512)
    except urllib.error.HTTPError as e:  # ha risposto: magari vuole l'accesso, ma e' in piedi
        code = e.code
    except Exception:
        return None
    return time.monotonic() - t, code


def judge(first, again, official=""):
    """g, y o r. Prima di dire che non risponde si riprova."""
    got = first or again
    if not got or got[1] >= 500 and (not again or again[1] >= 500):
        return "r"
    if official in ("major", "critical"):
        return "r"
    if official == "minor" or got[0] > SLOW and (not again or again[0] > SLOW):
        return "y"
    return "g"


class Checks(Source):
    """data: {stato: {nome: g/y/r}, at}. Gira ogni tre minuti, tutti insieme."""

    def __init__(self, app):
        super().__init__()
        self.data = None

    @staticmethod
    def one(site, out):
        name, _, url, page = site
        a = ask(url)
        b = ask(url) if not a or a[1] >= 500 or a[0] > SLOW else None
        off = ""
        if page:
            try:
                off = str(core.get_json(page)["status"]["indicator"])
            except Exception:
                pass
        out[name] = judge(a, b, off)

    def run(self):
        while self.alive():
            out = {}
            ts = [threading.Thread(target=self.one, args=(s, out), daemon=True) for s in SITES]
            for t in ts:
                t.start()
            for t in ts:
                t.join(45)
            self.push({"state": {s[0]: out.get(s[0], "r") for s in SITES}, "at": time.time()})
            bad = any(v != "g" for v in out.values())
            self.wait(60 if bad else 180)


SOURCES = {"stato": Checks}
LAMP = {"g": "#3DDC68", "y": "#F5C542", "r": "#FF453A", "": "#6B7280"}


class Stato(Kind):
    id, name = "stato", "Sta funzionando?"
    desc = "WhatsApp, Instagram, Gmail e gli altri: rispondono o sono in tilt?"
    words = "servizi down tilt offline internet whatsapp instagram gmail youtube stato problemi"
    accent, accent_name, sizes, source = "#3DDC68", "", ("m", "l"), "stato"

    def size(self, o): return (330, 192) if o["size"] == "m" else (330, 318)

    def menu(self, act, o, st, app):
        return [(T("Controlla adesso"), lambda: app.sources["stato"].send("now"))], False

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        text(p, 18, 12, w - 36, 22, T(self.name), 15, 600)
        d = {"state": {s[0]: "y" if s[0] == "Gmail" else "g" for s in SITES}} if ctx.preview else ctx.source("stato")
        state = (d or {}).get("state") or {}
        if state and all(v == "r" for v in state.values()):
            text(p, 18, 44, w - 36, 22, T("Il tuo internet non funziona"), 15, 600, QColor("#FF8A80"))
            for i, s in enumerate(paragraph(13, 400, w - 36, T("Non risponde nessuno, quindi il problema è la tua connessione, non i servizi."))):
                text(p, 18, 70 + 19 * i, w - 36, 19, s, 13, color=DIM)
            return
        for i, (name, col, _, _) in enumerate(SITES[:6 if o["size"] == "m" else 12]):
            x, y = 14 + 153 * (i % 2), 42 + 42 * (i // 2)
            pill(p, x, y, 149, 36, "", QColor(255, 255, 255, 18), r=8)
            pill(p, x + 7, y + 7, 22, 22, name[0], QColor(col), QColor("#101216") if QColor(col).lightness() > 130 else INK, 13, 700, 6)
            text(p, x + 37, y, 84, 36, name, 13, 500)
            v = state.get(name, "")
            c = QColor(LAMP[v])
            p.setPen(Qt.NoPen)
            q = QColor(c)
            q.setAlpha(60)
            p.setBrush(q)
            p.drawEllipse(QPointF(x + 133, y + 18), 8, 8)
            p.setBrush(c)
            p.drawEllipse(QPointF(x + 133, y + 18), 5, 5)
        seen = [state.get(s[0]) for s in SITES[:6 if o["size"] == "m" else 12]]
        words = "Controllo…" if not state else "Qualcuno non risponde" if "r" in seen else "Qualcuno è lento" if "y" in seen else "Funziona tutto"
        text(p, 18, h - 23, 200, 16, T(words), 12, color=DIM)
        if state and not ctx.preview:
            text(p, w - 98, h - 23, 80, 16, time.strftime("%H:%M", time.localtime(d["at"])), 12, color=DIM, align=R)


KIND = Stato()


def check():
    assert judge((.3, 200), None) == "g" and judge(None, None) == "r" and judge(None, (.5, 200)) == "g" and judge((.3, 403), None) == "g"
    assert judge((.3, 503), (.3, 503)) == "r" and judge((6, 200), (7, 200)) == "y" and judge((.2, 200), None, "major") == "r"
