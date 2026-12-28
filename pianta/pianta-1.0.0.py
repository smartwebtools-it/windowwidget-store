"""Widget Store - Pianta: cresce un po' ogni giorno in cui accendi il PC, va innaffiata, e intanto ricorda di bere anche a te."""
import math, time
from datetime import date

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen

import core
from i18n import T
from widgets import C, DIM, FAINT, INK, Kind, Opt, card, text

VERSION = "1.0.0"
MIN = "2.0.0"
TEXTS = {
    "Pianta": ("Plant", "Plante", "Planta", "Pflanze"),
    "Cresce ogni giorno e ha bisogno d'acqua. Quando ha sete, bevi anche tu.": ("It grows every day and needs water. When it is thirsty, have a drink too.", "Elle pousse chaque jour et a besoin d’eau. Quand elle a soif, buvez aussi.", "Crece cada día y necesita agua. Cuando tenga sed, bebe tú también.", "Sie wächst jeden Tag und braucht Wasser. Hat sie Durst, trink auch du."),
    "pianta fiore vaso acqua innaffiare bere crescita natura": ("plant flower pot water drink growth nature", "plante fleur pot eau arroser boire croissance nature", "planta flor maceta agua regar beber crecimiento naturaleza", "pflanze blume topf wasser gießen trinken wachstum natur"),
    "Ti ricorda di bere": ("Reminds you to drink", "Vous rappelle de boire", "Te recuerda beber", "Erinnert ans Trinken"),
    "Ogni 30 min": ("Every 30 min", "Toutes les 30 min", "Cada 30 min", "Alle 30 Min."),
    "Ogni ora": ("Every hour", "Toutes les heures", "Cada hora", "Jede Stunde"),
    "Ogni 2 ore": ("Every 2 hours", "Toutes les 2 h", "Cada 2 horas", "Alle 2 Std."),
    "Mai": ("Never", "Jamais", "Nunca", "Nie"),
    "Ho sete, e anche tu?": ("I'm thirsty, are you?", "J’ai soif, et vous ?", "Tengo sed, ¿y tú?", "Ich hab Durst, du auch?"),
    "Grazie!": ("Thank you!", "Merci !", "¡Gracias!", "Danke!"),
    "Mi sto riprendendo": ("I'm recovering", "Je me remets", "Me estoy recuperando", "Ich erhole mich"),
    "Mi sento appassire": ("I'm wilting", "Je me fane", "Me estoy marchitando", "Ich welke"),
    "Giorno": ("Day", "Jour", "Día", "Tag"),
    "Crescita": ("Growth", "Croissance", "Crecimiento", "Wachstum"),
    "Salute": ("Health", "Santé", "Salud", "Zustand"),
}
FULL = 30          # giorni per diventare grande
DRY = 2 * 86400    # dopo due giorni senz'acqua inizia a soffrire
SICK, HEAL = 4 * 86400, 1.5 * 86400  # quanto ci mette ad appassire e a riprendersi


def mix(a, b, k):
    a, b = QColor(a), QColor(b)
    return QColor(*(round(x + (y - x) * k) for x, y in zip((a.red(), a.green(), a.blue()), (b.red(), b.green(), b.blue()))))


class Pianta(Kind):
    id, name = "pianta", "Pianta"
    desc = "Cresce ogni giorno e ha bisogno d'acqua. Quando ha sete, bevi anche tu."
    words = "pianta fiore vaso acqua innaffiare bere crescita natura"
    accent, accent_name, sizes, size0, moves = "#FF6FA5", "Colore", ("s", "m"), "s", True
    options = [Opt("every", "Ti ricorda di bere", "choice", 60, [(30, "Ogni 30 min"), (60, "Ogni ora"), (120, "Ogni 2 ore"), (0, "Mai")])]

    def defaults(self):
        t = time.time()
        return {**super().defaults(), "grow": 1, "day": date.today().isoformat(), "water": t, "health": 1.0, "seen": t, "sip": t}

    def size(self, o): return (190, 230) if o["size"] == "s" else (330, 230)

    @staticmethod
    def live(o, now, today):
        """Porta la pianta fino ad adesso, anche se il PC e' stato spento. Vero se e' cominciato un giorno nuovo."""
        t, new = min(o["seen"], now), False
        dry = max(t, o["water"] + DRY)
        good, bad = max(0, min(now, dry) - t), max(0, now - dry)
        o["health"] = max(.12, min(1.0, o["health"] + good / HEAL) - bad / SICK)
        o["seen"] = now
        if today > o["day"]:
            o["day"], new = today, True
            if o["health"] > .4:  # quando soffre non cresce
                o["grow"] += 1
        return new

    def tick(self, o, st, app):
        now = time.time()
        new = self.live(o, now, date.today().isoformat())
        if core.idle_seconds() < 300 and o["every"] and now - o["sip"] > o["every"] * 60:
            st["thirst"] = True
        if new or now - st.get("saved", 0) > 600:
            st["saved"] = now
            return True
        return False

    def click(self, act, o, st, app):
        o["water"] = o["sip"] = time.time()
        st.update(thirst=False, pour=time.monotonic())
        app.cfg.save()
        return True

    def frame(self, o, st, app):
        now = time.monotonic()
        if now - st.get("pour", -9) < 2.2 or st.get("thirst"):
            return True
        st["skip"] = (st.get("skip", 0) + 1) % 4  # il vento e' lento: bastano pochi disegni
        return not st["skip"]

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        st, now = ctx.state, time.monotonic()
        k, health = (.75, 1.0) if ctx.preview else (min(1, o["grow"] / FULL), o["health"])
        dry = not ctx.preview and time.time() - o["water"] > DRY
        thirst = (st.get("thirst") or dry) and not ctx.preview
        pour = now - st.get("pour", -9)
        self.plant(p, 95, 172, k, health, now, QColor(o["accent"]))
        if pour < 1.6:
            p.setPen(Qt.NoPen)
            for j in range(9):
                t = (pour * 1.5 + j * .11) % 1
                self.drop(p, 95 + 34 * math.sin(j * 2.3), 34 + 118 * t, 4.5, QColor(76, 163, 255, int(255 * min(1, (1.6 - pour) * 3))))
        elif thirst:
            self.drop(p, 95, 30 + 4 * math.sin(now * 3), 12, QColor("#4CA3FF"))
        s = "Grazie!" if pour < 2.2 else "Mi sento appassire" if dry and health < .6 else "Ho sete, e anche tu?" if thirst else "Mi sto riprendendo" if health < .75 else ""
        text(p, 8, 203, 174, 20, T(s) if s else f"{T('Giorno')} {23 if ctx.preview else o['grow']}", 13, 600 if s else 400, INK if s else DIM, C)
        if not ctx.preview:
            ctx.hit(20, 20, 150, h - 30, "water", 0)
        if o["size"] == "m":
            y0, y1 = 36, 176
            for i, (name, v, c) in enumerate((("Crescita", k, "#5BD66F"), ("Salute", health, "#4CA3FF"))):
                x = 218 + 62 * i
                p.setPen(Qt.NoPen)
                p.setBrush(FAINT)
                p.drawRoundedRect(QRectF(x - 7, y0, 14, y1 - y0), 7, 7)
                g = QLinearGradient(0, y1, 0, y0)
                g.setColorAt(0, QColor(c).darker(125))
                g.setColorAt(1, QColor(c))
                p.setBrush(g)
                a = max(14, (y1 - y0) * v)
                p.drawRoundedRect(QRectF(x - 7, y1 - a, 14, a), 7, 7)
                text(p, x - 34, 12, 68, 20, f"{round(100 * v)}%", 14, 700, align=C)
                text(p, x - 36, 184, 72, 18, T(name), 12, color=DIM, align=C)

    @staticmethod
    def drop(p, x, y, r, c):
        q = QPainterPath(QPointF(x, y - r * 1.5))
        q.cubicTo(QPointF(x + r * .5, y - r * .7), QPointF(x + r, y - r * .2), QPointF(x + r, y + r * .3))
        q.arcTo(QRectF(x - r, y - r * .7, 2 * r, 2 * r), 0, -180)
        q.cubicTo(QPointF(x - r, y - r * .2), QPointF(x - r * .5, y - r * .7), QPointF(x, y - r * 1.5))
        p.fillPath(q, c)
        if r > 8:
            p.setPen(QPen(QColor(255, 255, 255, 190), 2, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(x - r * .6, y - r * .3, r * 1.2, r * 1.2), 190 * 16, 60 * 16)

    def plant(self, p, x, y, k, health, now, bloom):
        """Stelo curvo con le foglie a coppie; se soffre si piega e ingiallisce. Alla fine sboccia il fiore."""
        sick = 1 - health
        tall = 18 + 104 * k ** .8
        green, leaf = mix("#3E9B4F", "#A58F3A", sick), mix("#5BC26B", "#D9BE4A", sick)
        wind = math.sin(now * 1.1) * (1.6 + 2 * k)
        bend = wind + sick * 46
        fall = sick * tall * .38
        base, tip = QPointF(x, y - 22), QPointF(x + bend, y - 22 - tall + fall)
        mid = QPointF(x - 5 * (1 - sick) + bend * .15, y - 22 - tall * .62)
        at = lambda t: QPointF((1 - t) ** 2 * base.x() + 2 * t * (1 - t) * mid.x() + t * t * tip.x(), (1 - t) ** 2 * base.y() + 2 * t * (1 - t) * mid.y() + t * t * tip.y())
        q = QPainterPath(base)
        q.quadTo(mid, tip)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(green, 3 + 2.2 * k, Qt.SolidLine, Qt.RoundCap))
        p.drawPath(q)
        n = 1 + round(5 * k)
        for i in range(n):
            t = .28 + .66 * i / max(1, n - 1) if n > 1 else .85
            c, size = at(t), (13 + 15 * k) * (1 - .38 * t)
            for side in (-1, 1):
                a = -34 + 14 * t + sick * 78 + math.sin(now * 1.3 + i) * 2
                p.save()
                p.translate(c)
                p.scale(side, 1)
                p.rotate(a)
                f = QPainterPath(QPointF(0, 0))
                f.cubicTo(QPointF(size * .3, -size * .55), QPointF(size * .9, -size * .5), QPointF(size * 1.35, 0))
                f.cubicTo(QPointF(size * .9, size * .4), QPointF(size * .3, size * .35), QPointF(0, 0))
                p.fillPath(f, leaf if side > 0 else leaf.darker(108))
                p.setPen(QPen(green, 1.3, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(QPointF(size * .1, 0), QPointF(size * 1.05, -size * .02))
                p.restore()
        if k >= .6:  # il fiore
            b = min(1, (k - .6) / .25)
            r = 7 + 6 * b
            petal = mix(bloom, "#B58E63", sick * .8)
            p.setPen(Qt.NoPen)
            for j in range(6):
                a = math.tau * j / 6 + .1 * math.sin(now * .8)
                p.setBrush(petal if j % 2 else petal.lighter(112))
                p.drawEllipse(QPointF(tip.x() + math.cos(a) * r * .95, tip.y() + math.sin(a) * r * .95), r * .72, r * .72)
            p.setBrush(QColor("#FFD24A"))
            p.drawEllipse(tip, r * .55, r * .55)
        elif k < .12:  # appena nata
            p.setPen(Qt.NoPen)
            p.setBrush(leaf)
            p.drawEllipse(tip, 3.4, 3.4)
        # il vaso
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 60))
        p.drawEllipse(QPointF(x, y + 25), 36, 5)
        v = QPainterPath(QPointF(x - 30, y - 16))
        v.lineTo(x - 22, y + 20)
        v.quadTo(QPointF(x - 21, y + 25), QPointF(x - 16, y + 25))
        v.lineTo(x + 16, y + 25)
        v.quadTo(QPointF(x + 21, y + 25), QPointF(x + 22, y + 20))
        v.lineTo(x + 30, y - 16)
        g = QLinearGradient(x - 30, 0, x + 30, 0)
        g.setColorAt(0, QColor("#DB7B4B"))
        g.setColorAt(1, QColor("#A9532B"))
        p.fillPath(v, g)
        p.setBrush(QColor("#E58B5B"))
        p.drawRoundedRect(QRectF(x - 35, y - 25, 70, 12), 4, 4)
        p.setBrush(QColor("#4A3021"))
        p.drawRoundedRect(QRectF(x - 29, y - 25, 58, 4), 2, 2)


KIND = Pianta()


def check():
    o, d = KIND.defaults(), 86400
    t = o["seen"]
    KIND.live(o, t + 1.9 * d, "2999-01-01")
    assert o["health"] == 1 and o["grow"] == 2, "deve stare bene"
    KIND.live(o, t + 30 * d, "2999-01-02")
    assert o["health"] == .12 and o["grow"] == 2, "non deve morire, e malata non cresce"
    o["water"] = t + 30 * d
    KIND.live(o, t + 31.5 * d, "2999-01-03")
    assert o["health"] > .95 and o["grow"] == 3, "deve riprendersi in un giorno e mezzo"
