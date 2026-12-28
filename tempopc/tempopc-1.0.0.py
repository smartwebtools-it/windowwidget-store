"""Widget Store - Tempo al PC: quante ore hai usato il computer oggi e questa settimana, con l'invito a fare una pausa."""
import time
from datetime import date, timedelta

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor

import core
from i18n import T
from widgets import C, DIM, FAINT, INK, R, Kind, Opt, card, pill, text

VERSION = "1.0.0"
MIN = "2.0.0"
TEXTS = {
    "Tempo al PC": ("PC time", "Temps sur le PC", "Tiempo en el PC", "Zeit am PC"),
    "Quante ore stai al computer. Ogni tanto ti dice di fare una pausa.": ("How many hours you spend at the computer. Now and then it suggests a break.", "Combien d’heures vous passez sur l’ordinateur, avec des pauses conseillées.", "Cuántas horas pasas en el ordenador. De vez en cuando te propone una pausa.", "Wie viele Stunden du am Computer sitzt. Ab und zu schlägt es eine Pause vor."),
    "ore tempo schermo pausa occhi riposo uso computer": ("hours time screen break eyes rest usage computer", "heures temps écran pause yeux repos utilisation ordinateur", "horas tiempo pantalla pausa ojos descanso uso ordenador", "stunden zeit bildschirm pause augen erholung nutzung computer"),
    "Avviso per la pausa": ("Break reminder", "Rappel de pause", "Aviso de pausa", "Pausenhinweis"),
    "30 min": ("30 min", "30 min", "30 min", "30 Min."),
    "1 ora": ("1 hour", "1 heure", "1 hora", "1 Stunde"),
    "2 ore": ("2 hours", "2 heures", "2 horas", "2 Stunden"),
    "Mai": ("Never", "Jamais", "Nunca", "Nie"),
    "Ore al giorno": ("Hours per day", "Heures par jour", "Horas al día", "Stunden pro Tag"),
    "Fai una pausa": ("Take a break", "Faites une pause", "Haz una pausa", "Mach eine Pause"),
    "Fai una pausa: guarda lontano per venti secondi": ("Take a break: look into the distance for twenty seconds", "Faites une pause : regardez au loin vingt secondes", "Haz una pausa: mira a lo lejos veinte segundos", "Mach Pause: Schau kurz in die Ferne"),
    "al computer oggi": ("at the computer today", "sur l’ordinateur aujourd’hui", "en el ordenador hoy", "heute am Computer"),
    "Oggi": ("Today", "Aujourd’hui", "Hoy", "Heute"),
    "Questa settimana": ("This week", "Cette semaine", "Esta semana", "Diese Woche"),
}


def hours(sec): return f"{int(sec // 3600)} h {int(sec % 3600 // 60):02d}"


class TempoPC(Kind):
    id, name = "tempopc", "Tempo al PC"
    desc = "Quante ore stai al computer. Ogni tanto ti dice di fare una pausa."
    words = "ore tempo schermo pausa occhi riposo uso computer"
    accent, sizes, size0 = "#A78BFA", ("s", "m"), "s"
    options = [Opt("every", "Avviso per la pausa", "choice", 60, [(30, "30 min"), (60, "1 ora"), (120, "2 ore"), (0, "Mai")]),
               Opt("goal", "Ore al giorno", "steps", 8, (1, 14))]
    AWAY, REST = 120, 240  # dopo due minuti fermi non si conta piu'; quattro minuti fermi valgono come pausa

    def defaults(self): return {**super().defaults(), "log": {}}

    def size(self, o): return (190, 170) if o["size"] == "s" else (320, 196)

    def count(self, o, st, idle, now, today):
        """Un secondo in piu', se il PC e' in uso. now va avanti anche quando il PC dorme: quei salti non contano."""
        dt, st["last"] = now - st.get("last", now), now
        if idle >= self.REST or dt > self.REST:
            st.update(run=0, rest=False)
        if idle < self.AWAY and 0 < dt < 10:
            o["log"][today] = o["log"].get(today, 0) + dt
            st["run"] = st.get("run", 0) + dt
        if o["every"] and st.get("run", 0) >= o["every"] * 60:
            st["rest"] = True
        elif not o["every"]:
            st["rest"] = False

    def tick(self, o, st, app):
        now, t = time.time(), date.today()
        self.count(o, st, core.idle_seconds(), now, t.isoformat())
        if now - st.get("saved", now - 50) > 60:
            st["saved"] = now
            old = (t - timedelta(14)).isoformat()
            o["log"] = {k: v for k, v in o["log"].items() if k >= old}
            return True
        st.setdefault("saved", now)
        return False

    def click(self, act, o, st, app):
        st.update(run=0, rest=False)
        return True

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        t, c, small = date.today(), QColor(o["accent"]), o["size"] == "s"
        if ctx.preview:
            day, week, rest = 3 * 3600 + 25 * 60, 17 * 3600 + 600, False
        else:
            day = o["log"].get(t.isoformat(), 0)
            week = sum(o["log"].get((t - timedelta(i)).isoformat(), 0) for i in range(t.weekday() + 1))
            rest = ctx.state.get("rest", False)
        over = day > o["goal"] * 3600
        text(p, 16 if small else 18, 12, w - 32, 20, T(self.name), 14, 600)
        if small:
            text(p, 8, 48, w - 16, 42, hours(day), 34, 700, QColor("#FF6B61") if over else INK, C)
            text(p, 8, 90, w - 16, 18, T("al computer oggi"), 12, color=DIM, align=C)
        else:
            for i, (s, v, top) in enumerate((("Oggi", day, o["goal"]), ("Questa settimana", week, o["goal"] * 7))):
                y = 44 + 50 * i
                col = QColor("#FF6B61") if v > top * 3600 else c
                text(p, 18, y, 160, 22, T(s), 14, color=DIM)
                text(p, w - 158, y - 2, 140, 26, hours(v), 20, 700, align=R)
                p.setPen(Qt.NoPen)
                p.setBrush(FAINT)
                p.drawRoundedRect(QRectF(18, y + 28, w - 36, 9), 4.5, 4.5)
                p.setBrush(col)
                p.drawRoundedRect(QRectF(18, y + 28, max(9, (w - 36) * min(1, v / top / 3600)), 9), 4.5, 4.5)
        if rest:
            s = T("Fai una pausa" if small else "Fai una pausa: guarda lontano per venti secondi")
            pill(p, 12, h - 42, w - 24, 30, s, QColor("#C42B37"), INK, 13 if small else 12, r=8)
            ctx.hit(8, h - 46, w - 16, 40, "rest", 0)


KIND = TempoPC()


def check():
    o, st, d = KIND.defaults(), {}, "2026-01-01"
    for i in range(3601):
        KIND.count(o, st, 0, 1000 + i, d)
    assert round(o["log"][d]) == 3600 and st["rest"], "un'ora di uso"
    KIND.count(o, st, 0, 1000 + 3601 + 28800, d)  # il PC ha dormito otto ore
    assert round(o["log"][d]) == 3600 and not st["rest"], "il sonno non conta"
    for i in range(300):
        KIND.count(o, st, 500, 40000 + i, d)
    assert round(o["log"][d]) == 3600, "seduti altrove non conta"
