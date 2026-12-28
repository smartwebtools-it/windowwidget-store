"""Widget Store - Occhi: due occhioni che seguono il cursore, sbattono le palpebre, si addormentano e vanno in tilt."""
import math, random, time

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QCursor, QPainterPath, QPen, QRadialGradient

import core
from widgets import Kind, font

VERSION = "1.0.0"
MIN = "2.0.0"
TEXTS = {
    "Occhi": ("Eyes", "Yeux", "Ojos", "Augen"),
    "Due occhioni che seguono il mouse. Se lo muovi velocissimo vanno in tilt.": ("Two big eyes that follow the mouse. Move it very fast and they go dizzy.", "Deux grands yeux qui suivent la souris. Allez très vite et ils ont le tournis.", "Dos ojazos que siguen el ratón. Si lo mueves muy rápido, se marean.", "Zwei große Augen folgen der Maus. Bei wildem Tempo wird ihnen schwindelig."),
    "occhi sguardo mouse cursore divertente buffo": ("eyes look mouse cursor fun funny", "yeux regard souris curseur drôle amusant", "ojos mirada ratón cursor divertido gracioso", "augen blick maus zeiger lustig spaß"),
    "Colore degli occhi": ("Eye color", "Couleur des yeux", "Color de los ojos", "Augenfarbe"),
}
RX, RY, GAP = 48, 56, 104  # mezza larghezza e mezza altezza di un occhio, distanza tra i due


class Occhi(Kind):
    id, name = "occhi", "Occhi"
    desc = "Due occhioni che seguono il mouse. Se lo muovi velocissimo vanno in tilt."
    words = "occhi sguardo mouse cursore divertente buffo"
    accent, accent_name, moves, back = "#4CA3FF", "Colore degli occhi", True, False
    SLEEP, FAST = 120, 5200  # secondi senza toccare il PC; punti al secondo

    def size(self, o): return 220, 130

    def frame(self, o, st, app):
        now, q = time.monotonic(), QCursor.pos()
        x, y, k = st["at"]
        return self.step(st, now, (q.x() - x) / k, (q.y() - y) / k, core.idle_seconds())

    def step(self, st, now, x, y, idle):
        """Un passo dell'animazione; x e y sono il cursore visto dal widget. Vero se bisogna ridisegnare."""
        dt = min(.2, max(.001, now - st.get("now", now - .033)))
        px, py = st.get("cur", (x, y))
        v = math.hypot(x - px, y - py) / dt
        st.update(now=now, cur=(x, y))
        st["speed"] = st.get("speed", 0) * .8 + v * .2
        if st["speed"] > self.FAST:
            st["dizzy"] = now + 2.6
        asleep = idle > self.SLEEP
        old = (st.get("look"), st.get("lid"), st.get("dizzy", 0) > now, asleep)
        # dove guardano: ogni occhio per conto suo, cosi' da vicino diventano strabici
        want, look = [], st.get("look") or ((0, 0), (0, 0))
        for i in range(2):
            dx, dy = x - (58 + GAP * i), y - 66
            d = math.hypot(dx, dy) or 1
            k = min(1, d / 90)
            want.append((dx / d * k, dy / d * k))
        e = 1 - math.exp(-14 * dt)
        look = tuple((round(a[0] + (b[0] - a[0]) * e, 3), round(a[1] + (b[1] - a[1]) * e, 3)) for a, b in zip(look, want))
        # palpebre
        if now > st.get("blink", 0) + .22:
            if now > st.setdefault("next", now + 2):
                st.update(blink=now, next=now + random.uniform(2.2, 6.5))
        t = (now - st.get("blink", -9)) / .22
        lid = 1 if asleep else 1 - abs(1 - 2 * t) if 0 <= t <= 1 else 0
        lid = round(st.get("lid", 0) + (lid - st.get("lid", 0)) * (1 - math.exp(-(4 if asleep else 45) * dt)), 3)
        lid = 1 if lid > .96 else lid
        st.update(look=look, lid=lid, asleep=asleep)
        return old != (look, lid, st.get("dizzy", 0) > now, asleep) or st.get("dizzy", 0) > now or asleep and lid > .9

    def paint(self, p, o, ctx):
        st, now = ctx.state, time.monotonic()
        look, lid = st.get("look") or ((.45, .35), (.45, .35)), st.get("lid", 0)
        dizzy = st.get("dizzy", 0) > now
        for i in range(2):
            x, y = 58 + GAP * i, 66
            eye = QPainterPath()
            eye.addEllipse(QPointF(x, y), RX, RY)
            g = QRadialGradient(QPointF(x - 12, y - 18), RY * 1.5)
            g.setColorAt(0, QColor("#FFFFFF"))
            g.setColorAt(1, QColor("#CBD3DF"))
            p.fillPath(eye, g)
            p.save()
            p.setClipPath(eye)
            if dizzy:  # girano, uno al contrario dell'altro
                a = now * 13 * (1 if i else -1)
                lx, ly = math.cos(a) * .75, math.sin(a) * .75
            else:
                lx, ly = look[i]
            cx, cy = x + lx * 21, y + ly * 27
            p.setPen(Qt.NoPen)
            c = QColor(o["accent"])
            g = QRadialGradient(QPointF(cx, cy), 25)
            g.setColorAt(.3, c.lighter(125))
            g.setColorAt(1, c.darker(150))
            p.setBrush(g)
            p.drawEllipse(QPointF(cx, cy), 25, 25)
            p.setBrush(QColor("#101216"))
            p.drawEllipse(QPointF(cx, cy), 14, 14)
            p.setBrush(QColor(255, 255, 255, 235))
            p.drawEllipse(QPointF(cx - 7, cy - 8), 5.5, 5.5)
            p.drawEllipse(QPointF(cx + 6, cy + 6), 2.6, 2.6)
            if lid > .01:  # la palpebra scende dall'alto, quella sotto sale un poco
                skin = QColor("#F1B98F")
                yy, up = y - RY + 1.5 * RY * lid, y + RY - .64 * RY * lid
                q = QPainterPath(QPointF(x - RX - 4, up - 10))
                q.quadTo(QPointF(x, up + 12), QPointF(x + RX + 4, up - 10))
                q.lineTo(x + RX + 4, y + RY + 4)
                q.lineTo(x - RX - 4, y + RY + 4)
                p.fillPath(q, skin.darker(106))
                q = QPainterPath(QPointF(x - RX - 4, y - RY - 4))
                q.lineTo(x + RX + 4, y - RY - 4)
                q.lineTo(x + RX + 4, yy - 10)
                q.quadTo(QPointF(x, yy + 12), QPointF(x - RX - 4, yy - 10))
                p.fillPath(q, skin)
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor("#8A5530"), 3.4, Qt.SolidLine, Qt.RoundCap))
                q = QPainterPath(QPointF(x - RX - 4, yy - 10))
                q.quadTo(QPointF(x, yy + 12), QPointF(x + RX + 4, yy - 10))
                p.drawPath(q)
            p.restore()
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor("#20242B"), 4))
            p.drawEllipse(QPointF(x, y), RX, RY)
        if st.get("asleep") and lid > .9:
            for j in range(3):
                t = (now * .35 + j / 3) % 1
                c = QColor(255, 255, 255, int(230 * math.sin(math.pi * t)))
                p.setFont(font(12 + round(10 * t), 700))
                p.setPen(QPen(QColor(0, 0, 0, c.alpha() // 2), 1))
                p.drawText(QPointF(108 + 14 * t + 1, 34 - 24 * t + 1), "z")
                p.setPen(c)
                p.drawText(QPointF(108 + 14 * t, 34 - 24 * t), "z")


KIND = Occhi()


def check():
    st = {}
    for i in range(60):
        KIND.step(st, i * .033, 700, 66, 0)
    assert st["look"][0][0] > .95 and st["lid"] < .05, "non guardano a destra"
    for i in range(60, 90):
        KIND.step(st, i * .033, (i % 2) * 1500, 66, 0)
    assert st["dizzy"] > 90 * .033, "non vanno in tilt"
    for i in range(90, 200):
        KIND.step(st, i * .033, 0, 0, 500)
    assert st["lid"] > .95 and st["asleep"], "non si addormentano"
