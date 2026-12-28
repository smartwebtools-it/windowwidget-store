"""Widget Store - Animaletti: un cucciolo sul desktop che dorme quando il processore riposa e corre quando lavora."""
import math, random, time

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen

import core
from i18n import T
from widgets import DIM, FAINT, INK, R, Kind, Opt, card, font, text

VERSION = "1.1.0"
MIN = "2.0.0"
TEXTS = {
    "Animaletti": ("Little pets", "Petits animaux", "Mascotas", "Tierchen"),
    "Un cucciolo che dorme quando il PC riposa e corre quando lavora. Accarezzalo!": ("A pet that sleeps when the PC rests and runs when it works. Stroke it!", "Un animal qui dort quand le PC se repose et court quand il travaille. Caressez-le !", "Una mascota que duerme cuando el PC descansa y corre cuando trabaja. ¡Acaríciala!", "Ein Tierchen, das schläft, wenn der PC ruht, und rennt, wenn er arbeitet. Streichle es!"),
    "gatto gattino cane coniglio panda volpe cucciolo cpu processore fusa divertente": ("cat kitten dog rabbit panda fox pet cpu processor purr fun", "chat chaton chien lapin panda renard animal processeur ronron drôle", "gato gatito perro conejo panda zorro mascota procesador ronroneo divertido", "katze kätzchen hund hase panda fuchs haustier prozessor schnurren spaß"),
    "Animale": ("Pet", "Animal", "Animal", "Tier"),
    "Gatto": ("Cat", "Chat", "Gato", "Katze"),
    "Cane": ("Dog", "Chien", "Perro", "Hund"),
    "Coniglio": ("Rabbit", "Lapin", "Conejo", "Hase"),
    "Panda": ("Panda", "Panda", "Panda", "Panda"),
    "Volpe": ("Fox", "Renard", "Zorro", "Fuchs"),
    "Colore del gatto": ("Cat color", "Couleur du chat", "Color del gato", "Farbe der Katze"),
    "Arancione": ("Orange", "Orange", "Naranja", "Orange"),
    "Nero": ("Black", "Noir", "Negro", "Schwarz"),
    "Grigio": ("Gray", "Gris", "Gris", "Grau"),
    "Bianco": ("White", "Blanc", "Blanco", "Weiß"),
    "Dorme con CPU sotto": ("Sleeps below CPU", "Dort si CPU sous", "Duerme con CPU bajo", "Schläft bei CPU unter"),
    "Fa il suo verso": ("Makes its sound", "Fait son cri", "Hace su sonido", "Macht seinen Laut"),
    "Dorme": ("Sleeping", "Il dort", "Duerme", "Schläft"),
    "Passeggia": ("Strolling", "Il se promène", "Pasea", "Spaziert"),
    "Corre": ("Running", "Il court", "Corre", "Rennt"),
    "Corre a più non posso": ("Running flat out", "Il court à toute vitesse", "Corre a toda velocidad", "Rennt, was es kann"),
}
COATS = {"orange": ("#F0913A", "#C9641B", "#FFE3C2"), "black": ("#565B68", "#3A3E48", "#737987"), "gray": ("#9AA3B0", "#6C7582", "#DDE2E9"), "white": ("#F3F4F7", "#CDD2DB", "#FFFFFF")}
SKIN = {"cane": ("#C58A55", "#7E4F2A", "#F3E0CB"), "coniglio": ("#D9CFC4", "#B4A797", "#FFFFFF"), "panda": ("#F4F5F7", "#4B505C", "#FFFFFF"), "volpe": ("#EE7A2F", "#5A3322", "#FFF1E2")}
DARK, PINK, MOUTH = QColor("#1B1D22"), QColor("#F28FA0"), QColor("#A83246")


def purr():
    """Due secondi di fusa: un ronzio basso che va e viene come il respiro."""
    out, n = [], int(core.RATE * 2.2)
    for i in range(n):
        t = i / core.RATE
        puff = max(0, math.sin(math.tau * 25 * t)) ** 3
        breath = .45 + .55 * math.sin(math.pi * min(1, t / 1.1)) if t < 1.1 else .35 + .5 * math.sin(math.pi * min(1, (t - 1.1) / 1.1))
        edge = min(1, t * 8, (2.2 - t) * 8)
        out.append(edge * breath * puff * (math.sin(math.tau * 92 * t) + .5 * math.sin(math.tau * 151 * t) + .3 * math.sin(math.tau * 233 * t + math.sin(math.tau * 57 * t))))
    return out


def voice(buf, at, long, pitch, vowels, loud, air=0.0, rough=0.0):
    """Un verso: le corde vocali (pitch, da 0 a 1 nel tempo) filtrate dalla bocca, che risuona sulle frequenze di vowels."""
    n, a, ph, rnd = int(core.RATE * long), int(core.RATE * at), 0.0, random.Random(7)
    top, hiss, slow, gain = min(core.RATE / 2.2, 6500), 0.0, 0.0, []
    for i in range(n):
        u = i / n
        f = pitch(u)
        ph += math.tau * f / core.RATE
        if not i % 64:  # la forma della bocca cambia piano: basta ricalcolarla ogni tanto
            m = vowels(u)
            gain = [sum(g * math.exp(-((k * f - c) / w) ** 2) for c, w, g in m) / k ** .35 for k in range(1, int(min(top / f, 40)) + 1)]
        v = sum(g * math.sin(k * ph) for k, g in enumerate(gain, 1) if g > .004)
        if air:
            slow += .35 * (rnd.uniform(-1, 1) - slow)
            hiss = slow
        if rough:
            v *= 1 - rough * (.5 + .5 * math.sin(math.tau * 24 * i / core.RATE))
        buf[a + i] += loud(u) * (v + air * hiss)


def meow():
    out = [0.0] * int(core.RATE * .85)
    voice(out, .02, .75, lambda u: 480 + 260 * math.sin(math.pi * u ** .8) - 90 * u,
          lambda u: ((500 + 900 * math.sin(math.pi * u) ** 1.5, 380, 1), (2500 - 900 * u, 500, .5), (4200, 700, .12)),
          lambda u: min(1, u * 9) * (1 - u) ** .7, .06)
    return out


def bark():
    out = [0.0] * int(core.RATE * .8)
    for t in WOOF:
        voice(out, t, .19, lambda u: 210 + 250 * math.exp(-((u - .22) / .3) ** 2),
              lambda u: ((750 - 250 * u, 330, 1), (1350, 420, .7), (2600, 600, .2)), lambda u: min(1, u * 22) * math.exp(-4.2 * u) * (1 - u), .9)
    return out


def yip():
    out = [0.0] * int(core.RATE * .8)
    for t in YIP:
        voice(out, t, .13, lambda u: 640 + 420 * math.sin(math.pi * u), lambda u: ((1150, 500, 1), (2700, 600, .5)), lambda u: min(1, u * 14) * (1 - u), .3)
    return out


def munch():
    """Un piccolo belato, poi il bambù che scrocchia."""
    out, rnd = [0.0] * int(core.RATE * 2.6), random.Random(3)
    voice(out, .02, .55, lambda u: 430 + 60 * math.sin(math.pi * u), lambda u: ((800, 350, 1), (1700, 450, .5)), lambda u: min(1, u * 12) * (1 - u) ** .8, .05, .75)
    for t in CRUNCH:
        for _ in range(9):
            a, f, v = int(core.RATE * (t + rnd.uniform(0, .11))), rnd.uniform(1500, 4200), rnd.uniform(.25, .8)
            for i in range(int(core.RATE * .014)):
                x = i / core.RATE
                out[a + i] += v * math.exp(-320 * x) * (math.sin(math.tau * f * x) + rnd.uniform(-.8, .8))
    return out


def thump():
    out = [0.0] * int(core.RATE * .7)
    for t in THUMP:
        a = int(core.RATE * t)
        for i in range(int(core.RATE * .2)):
            x = i / core.RATE
            out[a + i] += math.exp(-22 * x) * math.sin(math.tau * (150 * x - 190 * x * x)) + .25 * math.exp(-160 * x) * math.sin(math.tau * 620 * x)
    return out


# quando, dentro ogni verso, si apre la bocca o batte la zampa
WOOF, YIP, CRUNCH, THUMP = (.03, .36), (.03, .23, .43), (.85, 1.25, 1.65, 2.05), (.03, .3)
VOICES = {"gatto": ("miao", meow, .9), "cane": ("bau", bark, .9), "volpe": ("volpe", yip, .9), "panda": ("panda", munch, 2.8), "coniglio": ("tump", thump, 1.8)}


class Animaletti(Kind):
    id, name = "animaletti", "Animaletti"
    desc = "Un cucciolo che dorme quando il PC riposa e corre quando lavora. Accarezzalo!"
    words = "gatto gattino cane coniglio panda volpe cucciolo cpu processore fusa divertente"
    accent, accent_name, sizes, moves, hovers = "#F0913A", "", ("m",), True, True
    options = [Opt("pet", "Animale", "choice", "gatto", [("gatto", "Gatto"), ("cane", "Cane"), ("coniglio", "Coniglio"), ("panda", "Panda"), ("volpe", "Volpe")]),
               Opt("coat", "Colore del gatto", "choice", "orange", [("orange", "Arancione"), ("black", "Nero"), ("gray", "Grigio"), ("white", "Bianco")], when=lambda o: o["pet"] == "gatto"),
               Opt("wake", "Dorme con CPU sotto", "choice", "5", [(x, x + "%") for x in ("5", "10", "20", "30", "50")]),
               Opt("sound", "Fa il suo verso", "bool", True)]
    FLOOR = 158

    def size(self, o): return 320, 190

    def frame(self, o, st, app):
        now = time.monotonic()
        dt = min(.1, now - st.get("now", now))
        st["now"], cpu = now, app.system.cpu
        # il valore cambia ogni secondo: si segue con dolcezza, e per addormentarsi servono tre secondi di calma
        st["cpu"] = c = st.get("cpu", cpu) + (cpu - st.get("cpu", cpu)) * (1 - math.exp(-1.6 * dt))
        if cpu >= float(o["wake"]):
            st["awake"] = now
        st["sleep"] = now - st.get("awake", now - 9) > 3
        doing = self.doing(o, st, now)
        if not st["sleep"] and not doing:
            st["turn"] = st.get("turn", 0) + dt * (.9 + 3.6 * min(1, c / 90))
            st["road"] = st.get("road", 0) + dt * (50 + 330 * min(1, c / 90))
        if st["sleep"] and not doing:  # il respiro e' lento: bastano pochi disegni al secondo
            st["skip"] = (st.get("skip", 0) + 1) % 3
            return not st["skip"]
        return True

    @staticmethod
    def doing(o, st, now):
        """Cosa sta facendo oltre a correre: "verso", "steso" (il coniglio coccolato a lungo) o niente."""
        if o["pet"] == "coniglio" and now - st.get("lie", -9) < 3:
            return "steso"
        return "verso" if now - st.get("act", -9) < VOICES[o["pet"]][2] else ""

    def cry(self, o, st, now):
        name, make, long = VOICES[o["pet"]]
        st["act"] = now
        if o["sound"]:
            core.play("animaletto-" + name, make)

    def click(self, act, o, st, app):
        now = time.monotonic()
        if act[0] == "pet" and now - st.get("act", -9) > .5:  # il gatto cliccato miagola
            self.cry(o, st, now)
        return True

    def hover(self, x, y, o, st, app):
        """Una carezza e' il mouse che si muove sopra l'animale."""
        now = time.monotonic()
        if 90 < x < 230 and 60 < y < 165:
            a, b = st.get("hand", (x, y))
            if o["pet"] != "gatto" and (not st.get("inside") or now - st.get("touched", 0) > 4) and now - st.get("act", -9) > 3 and not self.doing(o, st, now):
                self.cry(o, st, now)  # il gatto invece fa le fusa, quando lo si accarezza
            st["inside"] = True
            st["stroke"] = st.get("stroke", 0) * (.5 if now - st.get("touched", 0) > .6 else 1) + math.hypot(x - a, y - b)
            st["touched"] = now
            if st["stroke"] > 60:
                st["love"] = now
                if o["pet"] == "gatto" and o["sound"] and now - st.get("sang", -9) > 2.1 and now - st.get("act", -9) > .9:
                    st["sang"] = now
                    core.play("fusa", purr)
                if st["stroke"] > 900:
                    st["lie"] = now
        else:
            st["inside"] = False
        st["hand"] = (x, y)
        return False

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        st, now = ctx.state, time.monotonic()
        cpu = 34 if ctx.preview else ctx.system.cpu
        sleep = st.get("sleep", False) and not ctx.preview
        turn = .12 if ctx.preview else st.get("turn", 0)
        mood = "Dorme" if sleep else "Passeggia" if cpu < 25 else "Corre" if cpu < 70 else "Corre a più non posso"
        doing = "" if ctx.preview else self.doing(o, st, now)
        if o["pet"] == "gatto":
            ctx.hit(90, 60, 140, 105, "pet", 0)
        if not doing or sleep and doing == "steso":
            text(p, 18, 12, 200, 20, T(mood), 13, color=DIM)
        text(p, w - 110, 10, 92, 24, f"CPU {round(cpu)}%", 14, 600, align=R)
        # la strada
        p.setPen(QPen(FAINT, 2, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(18, self.FLOOR + 5), QPointF(w - 18, self.FLOOR + 5))
        p.save()
        p.setClipRect(QRectF(16, self.FLOOR, w - 32, 30))
        p.setPen(QPen(QColor(255, 255, 255, 60), 2.4, Qt.SolidLine, Qt.RoundCap))
        for i in range(-1, 6):
            x = 66 * i + 20 - st.get("road", 0) % 66
            p.drawLine(QPointF(x, self.FLOOR + 15), QPointF(x + 26, self.FLOOR + 15))
        p.restore()
        love = now - st.get("love", -9) < 1.6
        Pet(p, o, turn, now, love, min(1, cpu / 90)).draw(sleep, doing, now - st.get("act", now))
        if sleep and not doing:
            for j in range(3):
                t = (now * .3 + j / 3) % 1
                p.setFont(font(12 + round(9 * t), 700))
                p.setPen(QColor(255, 255, 255, int(220 * math.sin(math.pi * t))))
                p.drawText(QPointF(214 + 16 * t, 104 - 40 * t), "z")
        if love:
            for j in range(3):
                t = (now * .7 + j / 3) % 1
                self.heart(p, 178 + 26 * j - 10 + 6 * math.sin(now * 3 + j), 74 - 34 * t, 5 + 3 * t, int(255 * math.sin(math.pi * t)))

    @staticmethod
    def heart(p, x, y, r, a):
        q = QPainterPath(QPointF(x, y + r))
        q.cubicTo(QPointF(x - 2 * r, y - r * .3), QPointF(x - r, y - 1.5 * r), QPointF(x, y - r * .4))
        q.cubicTo(QPointF(x + r, y - 1.5 * r), QPointF(x + 2 * r, y - r * .3), QPointF(x, y + r))
        c = QColor("#FF5F7E")
        c.setAlpha(a)
        p.fillPath(q, c)


class Pet:
    """Il disegno: guarda a destra, zampe sul pavimento. turn conta i passi, un giro ogni passo completo."""

    def __init__(self, p, o, turn, now, love, effort):
        self.p, self.kind, self.now, self.love, self.effort = p, o["pet"], now, love, effort
        a, b, c = COATS[o["coat"]] if self.kind == "gatto" else SKIN[self.kind]
        self.fur, self.dark, self.light = QColor(a), QColor(b), QColor(c)
        self.a = math.tau * turn
        self.still = False   # fermo sulle zampe
        self.open = 0.0      # bocca aperta, da 0 a 1
        self.nose = 0.0
        self.stripes = self.kind == "gatto" and o["coat"] in ("orange", "gray")
        self.black = self.kind == "gatto" and o["coat"] == "black"

    def oval(self, x, y, rx, ry, c, turn=0):
        self.p.save()
        self.p.translate(x, y)
        self.p.rotate(turn)
        self.p.setPen(Qt.NoPen)
        self.p.setBrush(c)
        self.p.drawEllipse(QPointF(0, 0), rx, ry)
        self.p.restore()

    def line(self, pts, c, width):
        q = QPainterPath(QPointF(*pts[0]))
        if len(pts) == 3:
            q.quadTo(QPointF(*pts[1]), QPointF(*pts[2]))
        else:
            for a in pts[1:]:
                q.lineTo(*a)
        self.p.setBrush(Qt.NoBrush)
        self.p.setPen(QPen(c, width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        self.p.drawPath(q)

    @staticmethod
    def pulse(t, times, long):
        """Da 0 a 1 e ritorno, ogni volta che scatta uno dei momenti di times."""
        return max((math.sin(math.pi * (t - x) / long) for x in times if 0 < t - x < long), default=0)

    def draw(self, sleep, doing="", t=0.0):
        p, y = self.p, Animaletti.FLOOR
        p.save()
        p.translate(160, y + 4)
        self.oval(0, 1, 52 if not sleep else 48, 5, QColor(0, 0, 0, 70))
        if doing == "verso":
            self.still, self.a = True, 0
            if self.kind == "panda":
                self.bamboo(t)
            elif self.kind == "coniglio":
                self.nose = math.sin(self.now * 34)
                self.run(self.pulse(t, THUMP, .2))
            else:
                self.open = self.pulse(t, {"gatto": (.02,), "cane": WOOF, "volpe": YIP}[self.kind], {"gatto": .78, "cane": .2, "volpe": .16}[self.kind])
                self.run()
        elif sleep or doing:
            self.love = self.love or bool(doing)
            self.curled()
        elif self.kind == "panda" and self.effort > .12:
            self.roll()
        else:
            self.run()
        p.restore()

    def leg(self, x, y, swing, c, foot, long=26, lift=0):
        """Una zampa: dall'anca al ginocchio al piede."""
        fx = x + swing * 17
        fy = -2 - max(0, lift) * 9
        kx, ky = (x + fx) / 2 + (4 if swing < 0 else -1), (y + fy) / 2
        self.line([(x, y), (kx, ky), (fx, fy)], c, 10)
        self.oval(fx + 2.5, fy + .3, 6.5, 4, foot)

    def run(self, stamp=0.0):
        s, a = math.sin, self.a
        hop = self.kind == "coniglio"
        up = -abs(s(a / 2)) * (24 + 10 * self.effort) if hop else -abs(s(a)) * (2 + 3.5 * self.effort)
        lean = (-9 * math.cos(a / 2) * (1 if s(a / 2) > 0 else -1)) if hop else 2.2 * s(a * 2) * self.effort
        g = .55 + .45 * self.effort
        if self.still:
            up, lean, g = 0, -5 * self.open, 0
        p = self.p
        far = self.dark if self.kind in ("panda", "volpe") else self.fur.darker(125)
        near = self.dark if self.kind in ("panda", "volpe") else self.fur
        foot = self.dark if self.kind in ("panda", "volpe") else self.light if not self.black else self.fur.darker(110)
        if hop:
            p.translate(0, up)
        else:
            self.leg(-25, -28 + up, s(a + 2.5) * g, far, foot if self.kind in ("panda", "volpe") else far, lift=math.cos(a + 2.5) * g)
            self.leg(26, -28 + up, s(a + math.pi + .4) * g, far, foot if self.kind in ("panda", "volpe") else far, lift=math.cos(a + math.pi + .4) * g)
            p.translate(0, up)
        p.save()
        p.translate(0, -36)
        p.rotate(lean)
        self.tail()
        if hop:  # le zampe raccolte in aria, distese a terra
            k = abs(s(a / 2))
            self.oval(-24, 22 - 6 * k, 17, 8, self.fur.darker(108), 18 * k)
            self.oval(-15 - 12 * k, 32 - 10 * k - 9 * stamp, 14, 5, self.light, 30 * k - 22 * stamp)
            self.oval(24 + 8 * k, 28 - 8 * k, 6, 11, self.fur.darker(108), -40 * k)
        self.body()
        self.head(44, -20, False)
        p.restore()
        if not hop:
            self.leg(-19, -24, s(a) * g, near, foot, lift=math.cos(a) * g)
            self.leg(31, -24, s(a + math.pi - .5) * g, near, foot, lift=math.cos(a + math.pi - .5) * g)

    def body(self):
        k = self.kind
        self.oval(2, 0, 41, 21 if k != "coniglio" else 25, self.fur)
        self.oval(8, 9, 28, 11, self.light if not self.black else self.fur.lighter(115))
        if k == "panda":
            self.oval(25, 2, 13, 21, self.dark)
        if self.stripes:
            for x in (-22, -9, 4):
                self.line([(x, -18.5), (x + 3, -10), (x + 1, -3)], self.dark, 4)

    def tail(self):
        k, a, n = self.kind, self.a, self.now
        if k == "gatto":
            e = 9 * math.sin(a * .5)
            self.line([(-36, -4), (-62, -8 + e), (-60, -36 + e)], self.fur, 9)
            self.line([(-61.5, -24 + e), (-60, -36 + e)], self.dark if self.stripes else self.fur, 9)
        elif k == "cane":  # scodinzola sempre, di piu' quando corre
            e = math.sin(n * (9 + 12 * self.effort)) * 20
            self.line([(-36, -8), (-50, -16), (-56 - e * .25, -34 + abs(e) * .3)], self.fur, 8)
        elif k == "volpe":
            e = 6 * math.sin(a * .5)
            self.p.save()
            self.p.translate(-36, -3)
            self.p.rotate(12 + e)
            self.oval(-24, 0, 27, 11, self.fur)
            self.oval(-43, 0, 10, 7.5, self.light)
            self.p.restore()
        else:
            self.oval(-39, -4, 9, 9, self.light if k == "coniglio" else self.fur)

    def head(self, x, y, shut):
        p, k = self.p, self.kind
        p.save()
        p.translate(x, y)
        s = math.sin(self.a * (.5 if k == "coniglio" else 1))
        ink = DARK if not self.black else QColor("#F5D547")
        if k in ("gatto", "volpe"):
            for d in (-1, 1):
                q = QPainterPath(QPointF(d * 18, -9))
                q.lineTo(d * 15.5, -29 if k == "gatto" else -33)
                q.lineTo(d * 3, -17)
                q.closeSubpath()
                p.fillPath(q, self.fur if k == "gatto" else self.dark)
                q = QPainterPath(QPointF(d * 15, -12))
                q.lineTo(d * 14, -23)
                q.lineTo(d * 7, -17)
                q.closeSubpath()
                p.fillPath(q, PINK if k == "gatto" else self.fur)
        elif k == "coniglio":
            for d in (-1, 1):
                p.save()
                p.translate(d * 7, -14)
                p.rotate(d * 9 - 14 - 12 * s)
                self.oval(0, -17, 6.5, 20, self.fur)
                self.oval(0, -16, 3.2, 14, PINK)
                p.restore()
        elif k == "panda":
            for d in (-1, 1):
                self.oval(d * 15, -15, 8, 8, self.dark)
        self.oval(0, 0, 22, 19.5, self.fur)
        if k == "cane":
            self.oval(7, 7, 12, 9, self.light)
            for d in (-1, 1):
                self.oval(d * 19 - 1, 1 + 2 * s, 7, 14, self.dark, d * -14)
        elif k == "volpe":
            self.oval(4, 9, 15, 9, self.light)
        elif k == "panda":
            for x0 in (-6, 11):
                self.oval(x0, -2, 6.5, 7.5, QColor("#2A2D35"), 20 if x0 < 0 else -20)
        elif k == "coniglio":
            self.oval(5, 8, 10, 7, self.light)
        elif not self.black:
            self.oval(5, 8, 11, 7.5, self.light)
        if self.stripes:
            for x0 in (-5, 1, 7):
                self.line([(x0, -18), (x0 + .5, -11)], self.dark, 2.8)
        # occhi, naso e bocca
        if shut or self.love:
            for x0 in (-6, 11):
                self.p.setBrush(Qt.NoBrush)
                self.p.setPen(QPen(INK if k == "panda" else ink, 2.4, Qt.SolidLine, Qt.RoundCap))
                self.p.drawArc(QRectF(x0 - 4, -5, 8, 7), (180 if shut and not self.love else 0) * 16, 180 * 16)
        else:
            for x0 in (-6, 11):
                self.oval(x0, -2, 3.1, 4.1, INK if k == "panda" else ink)
                if k != "panda":
                    self.oval(x0 + 1, -3.4, 1.1, 1.3, INK if not self.black else DARK)
                else:
                    self.oval(x0 + .6, -1.6, 1.9, 2.4, DARK)
        if self.open > .05:
            self.oval(6, 12 + 2 * self.open, 5, 1 + 5 * self.open, MOUTH)
        self.oval(5 + .7 * self.nose, (6 if k != "volpe" else 7) - 1.3 * abs(self.nose), 3.4 if k != "cane" else 4.4, 2.5 if k != "cane" else 3.3, DARK if k in ("cane", "volpe", "panda") else PINK)
        self.p.setBrush(Qt.NoBrush)
        self.p.setPen(QPen(DARK if not self.black else INK, 1.6, Qt.SolidLine, Qt.RoundCap))
        self.p.drawArc(QRectF(0, 7, 5, 5), 190 * 16, 160 * 16)
        self.p.drawArc(QRectF(5, 7, 5, 5), 190 * 16, 160 * 16)
        if k == "cane" and self.effort > .4 and not shut and not self.still:
            self.oval(7, 15, 3.4, 5, PINK)
        if k == "gatto":
            self.p.setPen(QPen(QColor(255, 255, 255, 170), 1.2, Qt.SolidLine, Qt.RoundCap))
            for d, x0 in ((-1, -8), (1, 16)):
                for e in (-2, 3):
                    self.p.drawLine(QPointF(x0, 7 + e * .5), QPointF(x0 + d * 13, 6 + e * 1.6))
        p.restore()

    def roll(self):
        """Il panda si appallottola e rotola."""
        p = self.p
        p.translate(0, -37 - abs(math.sin(self.a)) * 4)
        p.rotate(math.degrees(self.a) * .5 % 360)
        self.oval(0, 0, 36, 36, self.fur)
        self.oval(-20, 16, 14, 19, self.dark, 40)
        self.oval(24, 14, 12, 18, self.dark, -40)
        self.oval(-4, 28, 12, 8, self.dark, 8)
        p.scale(.95, .95)
        self.head(4, -14, False)

    def bamboo(self, t):
        """Il panda seduto che sgranocchia una canna di bambù, sempre più corta."""
        p, bite = self.p, self.pulse(t, CRUNCH, .3)
        left = 1 - .16 * sum(t > x + .15 for x in CRUNCH)
        self.oval(0, -26, 31, 27, self.fur)
        self.oval(-24, -7, 14, 9, self.dark, -14)
        self.oval(24, -7, 14, 9, self.dark, 14)
        for x in (-24, 24):
            self.oval(x, -8, 5.5, 4, self.fur.darker(125))
        self.open = max(.75 * self.pulse(t, (.02,), .55), .55 * bite)
        self.oval(0, -40, 29, 12, self.dark)
        self.head(-3, -60 + 1.5 * bite, False)
        green, joint = QColor("#7CC34A"), QColor("#4F8F2C")
        p.save()
        p.translate(7, -47)
        p.rotate(38)
        n = 46 * left
        self.line([(0, 0), (n, 0)], green, 6.5)
        for x in range(9, int(n), 12):
            self.line([(x, -2.6), (x, 2.6)], joint, 1.8)
        self.oval(n + 3, -7, 9, 3.2, green, -40)
        self.oval(n + 5, 5, 9, 3.2, joint, 25)
        p.restore()
        self.line([(24, -38), (34, -26), (20, -33)], self.dark, 11)
        self.line([(-23, -38), (-22, -24), (10, -36)], self.dark, 11)

    def curled(self):
        """Acciambellato, con il fianco che si alza e si abbassa."""
        k, b = self.kind, 1.6 * math.sin(self.now * 1.9)
        self.oval(-4, -22 - b / 2, 47, 23 + b, self.fur)
        if k == "panda":
            self.oval(20, -16, 20, 17, self.dark)
            self.oval(-34, -9, 13, 9, self.dark)
        if self.stripes:
            for x in (-26, -13, 0):
                self.line([(x, -43 - b), (x + 4, -34 - b), (x + 2, -26 - b)], self.dark, 4)
        if k in ("gatto", "volpe"):
            self.line([(-44, -14), (-34, 2), (4, -4)], self.fur.darker(108), 11 if k == "gatto" else 17)
            if k == "volpe":
                self.oval(8, -5, 10, 7.5, self.light, -6)
        elif k == "coniglio":
            self.oval(-48, -16, 9, 9, self.light)
        elif k == "cane":
            self.line([(-46, -16), (-56, -8), (-46, -4)], self.fur.darker(108), 8)
        self.oval(16, -5, 13, 5, self.light if k not in ("panda", "volpe") and not self.black else self.dark)
        self.p.save()
        self.p.translate(33, -20 - b * .4)
        self.p.rotate(10)
        self.a = 0
        self.head(0, 0, True)
        self.p.restore()


KIND = Animaletti()


def check():
    a = purr()
    assert len(a) > 40000 and max(map(abs, a)) > .3, "fusa mute"
    for name, make, long in VOICES.values():
        a = make()
        assert .4 < len(a) / core.RATE < 3 and max(map(abs, a)) > .2, "verso muto: " + name
