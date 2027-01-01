"""Widget Store - Capsula del tempo 2027: scrivi i tuoi obiettivi, il giorno dopo si nasconde e torna il 31 dicembre 2027, nello stesso punto."""
from datetime import date

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath, QPen
from PySide6.QtWidgets import QPlainTextEdit, QVBoxLayout, QWidget

from i18n import T
from widgets import C, DIM, INK, Kind, card, paragraph, scrollbar, text

VERSION = "1.0.0"
MIN = "2.2.0"
NAME = "Capsula del tempo 2027"
DESC = "Scrivi i tuoi obiettivi del 2027. Dal giorno dopo si nasconde e torna il 31 dicembre, nello stesso punto."
WORDS = "obiettivi propositi anno nuovo capodanno 2027 capsula tempo sorpresa ricordo"
RULES = ("Quando premi Aggiungi, la capsula va sul desktop: trascinala dove vuoi.",
         "Domani sparisce dal desktop. È normale: all'accensione del PC un avviso te lo ricorda.",
         "Torna a vedersi dalla mezzanotte del 31 dicembre 2027, nello stesso punto.",
         "Gli obiettivi restano solo su questo PC. Se rimuovi il widget o disinstalli Window Widget, si cancellano.")
HIDDEN = "Il widget è stato nascosto. Tornerà a vedersi dalla mezzanotte del 31 dicembre 2027, nello stesso punto."
OPENED, LOOK = "La tua capsula del tempo è stata riaperta", "Riguarda i tuoi obiettivi e vedi se li hai raggiunti."
TEXTS = {
    NAME: ("Time capsule 2027", "Capsule temporelle 2027", "Cápsula del tiempo 2027", "Zeitkapsel 2027"),
    DESC: ("Write your goals for 2027. The next day it hides, and it returns on 31 December in the same spot.", "Écrivez vos objectifs pour 2027. Le lendemain, elle se cache et revient le 31 décembre, au même endroit.", "Escribe tus objetivos de 2027. Al día siguiente se oculta y vuelve el 31 de diciembre, en el mismo sitio.", "Schreib deine Ziele für 2027 auf. Am nächsten Tag verschwindet sie und kommt am 31. Dezember an dieselbe Stelle zurück."),
    WORDS: ("goals resolutions new year 2027 time capsule surprise memory", "objectifs résolutions nouvel an 2027 capsule temps surprise souvenir", "objetivos propósitos año nuevo 2027 cápsula tiempo sorpresa recuerdo", "ziele vorsätze neujahr silvester 2027 zeitkapsel überraschung erinnerung"),
    "Scrivi i tuoi obiettivi per il 2027": ("Write your goals for 2027", "Écrivez vos objectifs pour 2027", "Escribe tus objetivos para 2027", "Schreib deine Ziele für 2027 auf"),
    "Un obiettivo per riga.": ("One goal per line.", "Un objectif par ligne.", "Un objetivo por línea.", "Ein Ziel pro Zeile."),
    "Che cosa succede adesso": ("What happens now", "Ce qui va se passer", "Qué pasa ahora", "So geht es weiter"),
    RULES[0]: ("When you press Add, the capsule goes on the desktop: drag it wherever you like.", "Quand vous appuyez sur Ajouter, la capsule va sur le bureau : placez-la où vous voulez.", "Al pulsar Añadir, la cápsula va al escritorio: arrástrala donde quieras.", "Wenn du auf Hinzufügen klickst, kommt die Kapsel auf den Desktop: Zieh sie, wohin du willst."),
    RULES[1]: ("Tomorrow it disappears from the desktop. That's normal: a message reminds you when the PC starts.", "Demain, elle disparaît du bureau. C’est normal : un message vous le rappelle au démarrage du PC.", "Mañana desaparece del escritorio. Es normal: un aviso te lo recuerda al encender el PC.", "Morgen verschwindet sie vom Desktop. Das ist normal: Beim Start des PCs erinnert dich ein Hinweis daran."),
    RULES[2]: ("It shows again from midnight on 31 December 2027, in the same spot.", "Elle réapparaît le 31 décembre 2027 dès minuit, au même endroit.", "Vuelve a verse desde la medianoche del 31 de diciembre de 2027, en el mismo sitio.", "Ab dem 31. Dezember 2027 um 0 Uhr ist sie wieder zu sehen, an derselben Stelle."),
    RULES[3]: ("Your goals stay on this PC only. If you remove the widget or uninstall Window Widget, they are deleted.", "Vos objectifs restent uniquement sur ce PC. Si vous supprimez le widget ou désinstallez Window Widget, ils sont effacés.", "Tus objetivos se quedan solo en este PC. Si quitas el widget o desinstalas Window Widget, se borran.", "Deine Ziele bleiben nur auf diesem PC. Wenn du das Widget entfernst oder Window Widget deinstallierst, werden sie gelöscht."),
    HIDDEN: ("The widget has been hidden. It will show again from midnight on 31 December 2027, in the same spot.", "Le widget a été caché. Il réapparaîtra le 31 décembre 2027 dès minuit, au même endroit.", "El widget se ha ocultado. Volverá a verse desde la medianoche del 31 de diciembre de 2027, en el mismo sitio.", "Das Widget wurde ausgeblendet. Ab dem 31. Dezember 2027 um 0 Uhr ist es wieder zu sehen, an derselben Stelle."),
    OPENED: ("Your time capsule has been reopened", "Votre capsule temporelle est rouverte", "Tu cápsula del tiempo se ha reabierto", "Deine Zeitkapsel ist wieder offen"),
    LOOK: ("Look back at your goals and see if you reached them.", "Relisez vos objectifs et voyez si vous les avez atteints.", "Repasa tus objetivos y mira si los has cumplido.", "Schau dir deine Ziele an und sieh nach, ob du sie erreicht hast."),
    "Modifica gli obiettivi": ("Edit goals", "Modifier les objectifs", "Editar los objetivos", "Ziele bearbeiten"),
    "Domani si nasconde": ("It hides tomorrow", "Elle se cache demain", "Mañana se oculta", "Morgen verschwindet sie"),
    "Clicca quelli che hai raggiunto": ("Click the ones you reached", "Cliquez sur ceux atteints", "Haz clic en los que cumpliste", "Klick die erreichten an"),
    "Raggiunti": ("Reached", "Atteints", "Cumplidos", "Erreicht"),
    "Si riapre il 31 dicembre 2027": ("Reopens on 31 December 2027", "Rouvre le 31 décembre 2027", "Se reabre el 31 de diciembre de 2027", "Öffnet sich am 31. Dezember 2027"),
    "Imparare a suonare la chitarra": ("Learn to play the guitar", "Apprendre la guitare", "Aprender a tocar la guitarra", "Gitarre spielen lernen"),
    "Leggere dodici libri": ("Read twelve books", "Lire douze livres", "Leer doce libros", "Zwölf Bücher lesen"),
    "Vedere l'aurora boreale": ("See the northern lights", "Voir une aurore boréale", "Ver la aurora boreal", "Die Polarlichter sehen"),
}
OPEN = date(2027, 12, 31)
MOST, LONG = 40, 200


def today(): return date.today()


def phase(o, t):
    """new: il giorno in cui la scrivi; hidden: nascosta; open: riaperta."""
    if t >= OPEN:
        return "open"
    return "hidden" if o["since"] and t.isoformat() > o["since"] else "new"


def parse(s, old=()):
    """Una riga, un obiettivo."""
    done = {g["t"] for g in old if g["ok"]}
    rows = [" ".join(r.split())[:LONG] for r in s.splitlines()]
    return [{"t": r, "ok": r in done} for r in rows if r][:MOST]


class Write(QWidget):
    """Il foglio dove si scrivono gli obiettivi."""

    def __init__(self, goals, change):
        from main import label
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(10)
        v.addWidget(label(T("Un obiettivo per riga."), "dim", True))
        self.box = QPlainTextEdit("\n".join(g["t"] for g in goals))
        self.box.setTabChangesFocus(True)
        self.box.setAccessibleName(T("Scrivi i tuoi obiettivi per il 2027"))
        self.box.setMinimumHeight(250)
        self.box.setStyleSheet("QPlainTextEdit { background: #17191D; color: white; border: 1px solid #4A4F59; border-radius: 8px; padding: 8px; font-size: 15px; } "
                               "QPlainTextEdit:focus { border: 1px solid #4A8FF8; }")
        self.goals, self.change = goals, change
        self.box.textChanged.connect(self.typed)
        v.addWidget(self.box, 1)

    def typed(self):
        self.goals = parse(self.box.toPlainText(), self.goals)
        self.change(self.goals)
        self.rename()

    def rename(self):
        ok = getattr(self.window(), "ok", None)
        if ok:
            ok.setText(T("Salva"))

    def showEvent(self, e):
        super().showEvent(e)
        self.rename()
        self.box.setFocus()


class Capsula(Kind):
    id, name, desc, words = "capsula", NAME, DESC, WORDS
    accent, sizes, size0, wheel = "#F5C542", ("m", "l"), "m", True
    ROWS = {"m": 5, "l": 11}

    def defaults(self): return {**super().defaults(), "goals": [], "since": "", "told": ""}

    def size(self, o): return (320 if o["size"] == "m" else 360), 92 + 26 * self.ROWS[o["size"]]

    def steps(self, app, o, put):
        from main import label

        def change(goals):
            o["since"] = today().isoformat()
            put("goals", goals)
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(14)
        for i, s in enumerate(RULES):
            v.addWidget(label(T(s), "dim" if i == 3 else "lead", True))
        v.addStretch()
        return [(T("Scrivi i tuoi obiettivi per il 2027"), Write([], change), lambda: bool(o["goals"])), (T("Che cosa succede adesso"), w, lambda: True)]

    def menu(self, act, o, st, app):
        if phase(o, today()) != "new":
            return [], False

        def edit():
            from main import Dialog
            d = st["pop"] = Dialog(T("Scrivi i tuoi obiettivi per il 2027"), 480)
            d.setWindowModality(Qt.ApplicationModal)
            d.setAttribute(Qt.WA_DeleteOnClose)
            w = Write([dict(g) for g in o["goals"]], lambda goals: d.ok.setEnabled(bool(goals)))

            def save():
                o["goals"] = w.goals
                app.cfg.save()
                app.refresh()
                d.accept()
            d.v.addWidget(w)
            d.buttons(T("Salva"), save)
            d.show()
            d.activateWindow()
        return [(T("Modifica gli obiettivi"), edit)], False

    def tick(self, o, st, app):
        now = phase(o, today())
        if now == "new" or o["told"] == now or not o["since"] or o["since"] >= OPEN.isoformat():
            return False
        o["told"] = now
        st["top"] = 0
        st["pop"] = app.popup(T(NAME), T(HIDDEN), "", T("Ho capito"), lambda: None) if now == "hidden" else \
            app.popup(T(OPENED), T(LOOK), "", T("Ho capito"), lambda: None)
        return True

    def scroll(self, st, step):
        a = st.get("top", 0)
        st["top"] = max(0, min(st.get("max", 0), a + step))
        return st["top"] != a

    def click(self, act, o, st, app):
        if phase(o, today()) != "open" or act[0] != "goal" or act[1] >= len(o["goals"]):
            return False
        o["goals"][act[1]]["ok"] ^= True
        app.cfg.save()
        return True

    @staticmethod
    def pod(p, cx, cy, s, color):
        """La capsula: un cilindro arrotondato, inclinato."""
        p.save()
        p.translate(cx, cy)
        p.rotate(35)
        box = QRectF(-s * .28, -s * .5, s * .56, s)
        g = QLinearGradient(box.topLeft(), box.topRight())
        g.setColorAt(0, QColor(color).lighter(125))
        g.setColorAt(1, QColor(color).darker(135))
        q = QPainterPath()
        q.addRoundedRect(box, s * .28, s * .28)
        p.fillPath(q, g)
        p.setPen(QPen(QColor(20, 22, 26, 170), max(1.2, s * .05)))
        p.drawLine(QPointF(-s * .28, 0), QPointF(s * .28, 0))
        p.restore()

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        now = "new" if ctx.preview else phase(o, today())
        if now == "hidden" and ctx.app and any(v.state is ctx.state for v in ctx.app.live.values()):
            return  # sul desktop non si vede niente, e i clic passano a quello che c'e' sotto
        card(p, w, h, o)
        if now == "hidden":  # nella finestra del programma si vede chiusa, senza gli obiettivi
            self.pod(p, w / 2, h / 2 - 34, 84, o["accent"])
            text(p, 12, h / 2 + 30, w - 24, 24, T(NAME), 16, 600, align=C)
            text(p, 12, h / 2 + 54, w - 24, 20, T("Si riapre il 31 dicembre 2027"), 13, color=DIM, align=C)
            return
        goals = o["goals"] or ([{"t": T(s), "ok": False} for s in ("Imparare a suonare la chitarra", "Leggere dodici libri", "Vedere l'aurora boreale")] if ctx.preview else [])
        self.pod(p, 30, 31, 30, o["accent"])
        text(p, 52, 18, w - 66, 26, T(NAME), 16, 600)
        rows = [(i, n == 0, r) for i, g in enumerate(goals) for n, r in enumerate(paragraph(14, 400, w - 72, g["t"]))]
        shown = self.ROWS[o["size"]]
        st = ctx.state
        st["max"] = max(0, len(rows) - shown)
        top = min(st.get("top", 0), st["max"])
        for k, (i, first, r) in enumerate(rows[top:top + shown]):
            y, ok = 54 + 26 * k, goals[i]["ok"]
            if first:
                p.setPen(QPen(QColor(o["accent"]), 1.8))
                p.setBrush(QColor(o["accent"]) if ok else Qt.NoBrush)
                p.drawEllipse(QPointF(27, y + 13), 7, 7)
                if ok:
                    p.setBrush(Qt.NoBrush)
                    p.setPen(QPen(QColor("#1F2126"), 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                    q = QPainterPath(QPointF(23.6, y + 13))
                    q.lineTo(26, y + 15.6)
                    q.lineTo(30.4, y + 10.4)
                    p.drawPath(q)
            text(p, 44, y, w - 70, 26, r, 14, color=DIM if ok else INK)
            ctx.hit(12, y, w - 30, 26, "goal", i)
        scrollbar(p, w - 11, 56, 26 * shown - 4, shown, len(rows), top)
        done = sum(g["ok"] for g in goals)
        s = T("Domani si nasconde") if now == "new" else f"{T('Raggiunti')}: {done}/{len(goals)}" if done else T("Clicca quelli che hai raggiunto")
        text(p, 18, h - 32, w - 36, 20, s, 13, color=DIM)


KIND = Capsula()


def check():
    o = {**KIND.defaults(), "since": "2027-01-01"}
    for d, want in (((2027, 1, 1), "new"), ((2027, 1, 2), "hidden"), ((2027, 12, 30), "hidden"), ((2027, 12, 31), "open"), ((2028, 2, 1), "open")):
        assert phase(o, date(*d)) == want, d
    assert phase(KIND.defaults(), date(2027, 3, 1)) == "new", "senza data non si nasconde"
    assert [g["t"] for g in parse("  uno \n\n due  tre\n")] == ["uno", "due tre"], "una riga, un obiettivo"
