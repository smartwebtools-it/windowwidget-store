"""Widget Store - Convertitore: scrivi un numero e lo trasforma. Il cambio delle valute e' quello della Banca centrale europea."""
import re, time

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QCursor, QPainterPath, QPen
from PySide6.QtWidgets import QMenu

import core, i18n
from i18n import T
from sources import Source
from widgets import DIM, INK, Kind, card, paragraph, pill, text

VERSION = "1.0.0"
MIN = "2.0.0"
TEXTS = {
    "Convertitore": ("Converter", "Convertisseur", "Conversor", "Umrechner"),
    "Euro in dollari, chili in libbre, gradi in Fahrenheit: scrivi e lo sai.": ("Euros to dollars, kilos to pounds, Celsius to Fahrenheit: type and you know.", "Euros en dollars, kilos en livres, degrés en Fahrenheit : écrivez, c’est fait.", "Euros a dólares, kilos a libras, grados a Fahrenheit: escribe y listo.", "Euro in Dollar, Kilo in Pfund, Grad in Fahrenheit: eintippen, fertig."),
    "euro dollari sterline cambio valuta chili libbre chilometri miglia gradi fahrenheit misure": ("euro dollars pounds exchange currency kilos kilometers miles degrees fahrenheit units", "euro dollars livres change devise kilos kilomètres miles degrés fahrenheit mesures", "euro dólares libras cambio divisa kilos kilómetros millas grados fahrenheit medidas", "euro dollar pfund wechselkurs währung kilo kilometer meilen grad fahrenheit einheiten"),
    "Scrivi un numero": ("Type a number", "Saisissez un nombre", "Escribe un número", "Zahl eingeben"),
    "Scarico il cambio di oggi…": ("Getting today's rate…", "Récupération du taux du jour…", "Obteniendo el cambio de hoy…", "Heutiger Kurs wird geladen…"),
    "Cambio non disponibile": ("Rate not available", "Taux indisponible", "Cambio no disponible", "Kurs nicht verfügbar"),
    "Cambio del": ("Rate of", "Taux du", "Cambio del", "Kurs vom"),
    "Ultime conversioni": ("Latest conversions", "Dernières conversions", "Últimas conversiones", "Letzte Umrechnungen"),
    "Le ultime tre conversioni compaiono qui.": ("Your last three conversions appear here.", "Vos trois dernières conversions apparaissent ici.", "Tus tres últimas conversiones aparecen aquí.", "Hier erscheinen die letzten drei Umrechnungen."),
    "Euro e dollari": ("Euros and dollars", "Euros et dollars", "Euros y dólares", "Euro und Dollar"),
    "Euro e sterline": ("Euros and pounds", "Euros et livres sterling", "Euros y libras esterlinas", "Euro und Pfund Sterling"),
    "Euro e franchi svizzeri": ("Euros and Swiss francs", "Euros et francs suisses", "Euros y francos suizos", "Euro und Schweizer Franken"),
    "Euro e yen": ("Euros and yen", "Euros et yens", "Euros y yenes", "Euro und Yen"),
    "Chili e libbre": ("Kilos and pounds", "Kilos et livres", "Kilos y libras", "Kilo und Pfund"),
    "Grammi e once": ("Grams and ounces", "Grammes et onces", "Gramos y onzas", "Gramm und Unzen"),
    "Celsius e Fahrenheit": ("Celsius and Fahrenheit", "Celsius et Fahrenheit", "Celsius y Fahrenheit", "Celsius und Fahrenheit"),
    "Chilometri e miglia": ("Kilometers and miles", "Kilomètres et miles", "Kilómetros y millas", "Kilometer und Meilen"),
    "Metri e piedi": ("Meters and feet", "Mètres et pieds", "Metros y pies", "Meter und Fuß"),
    "Centimetri e pollici": ("Centimeters and inches", "Centimètres et pouces", "Centímetros y pulgadas", "Zentimeter und Zoll"),
    "Litri e galloni USA": ("Liters and US gallons", "Litres et gallons US", "Litros y galones de EE. UU.", "Liter und US-Gallonen"),
}
# chiave: nome, da, a, quanto vale uno (None: temperatura; testo: valuta)
WAYS = {"usd": ("Euro e dollari", "€", "$", "USD"), "gbp": ("Euro e sterline", "€", "£", "GBP"), "chf": ("Euro e franchi svizzeri", "€", "CHF", "CHF"), "jpy": ("Euro e yen", "€", "¥", "JPY"),
        "kg": ("Chili e libbre", "kg", "lb", 1 / .45359237), "g": ("Grammi e once", "g", "oz", 1 / 28.349523125), "c": ("Celsius e Fahrenheit", "°C", "°F", None),
        "km": ("Chilometri e miglia", "km", "mi", 1 / 1.609344), "m": ("Metri e piedi", "m", "ft", 1 / .3048), "cm": ("Centimetri e pollici", "cm", "in", 1 / 2.54),
        "l": ("Litri e galloni USA", "l", "gal", 1 / 3.785411784)}


class Rates(Source):
    """data: {rates, date}. Il cambio esce una volta al giorno: si rilegge ogni sei ore."""

    def __init__(self, app):
        super().__init__()

    def run(self):
        while self.alive():
            try:
                d = core.get_json("https://api.frankfurter.dev/v1/latest?base=EUR&symbols=USD,GBP,CHF,JPY")
                self.push({"rates": {k: float(v) for k, v in d["rates"].items()}, "date": str(d["date"])})
            except (OSError, ValueError, KeyError) as e:
                self.push(self.data, repr(e))
                self.wait(60)
                continue
            self.wait(6 * 3600)


SOURCES = {"cambio": Rates}


def number(s):
    """«1.250,50», «1,250.50», «12,5», «-3» -> il numero, o None."""
    s = re.sub(r"[\s'’]", "", s)
    if not re.fullmatch(r"[+-−]?[\d.,]*\d[\d.,]*", s):
        return None
    s = s.replace("−", "-")
    a, b = s.rfind(","), s.rfind(".")
    if a >= 0 and b >= 0:
        s = s.replace("." if a > b else ",", "").replace(",", ".")
    elif s.count(",") > 1 or s.count(".") > 1:  # 1.250.000
        s = s.replace(",", "").replace(".", "")
    else:
        if b >= 0 and i18n.lang() != "en" and re.fullmatch(r"[+-]?[1-9]\d{0,2}\.\d{3}", s):  # 1.250 in italiano sono milleduecentocinquanta
            s = s.replace(".", "")
        elif a >= 0 and i18n.lang() == "en" and re.fullmatch(r"[+-]?[1-9]\d{0,2},\d{3}", s):
            s = s.replace(",", "")
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def convert(x, way, back, rates):
    k = WAYS[way][3]
    if k is None:
        return (x - 32) / 1.8 if back else x * 1.8 + 32
    if isinstance(k, str):
        k = (rates or {}).get(k)
        if not k:
            return None
    return x / k if back else x * k


def show(x):
    """Due decimali, di piu' solo per i numeri piccolissimi."""
    n = 2 if abs(x) >= .1 or not x else 4
    s = f"{x:,.{n}f}"
    if float(s.replace(",", "")) == int(float(s.replace(",", ""))) and "." in s:
        s = s.split(".")[0]
    if n == 4:
        s = s.rstrip("0")
    s = "0" if s in ("-0", "-0.", "0.") else s
    return s if i18n.lang() == "en" else s.replace(",", "§").replace(".", ",").replace("§", ".")


class Convertitore(Kind):
    id, name = "convertitore", "Convertitore"
    desc = "Euro in dollari, chili in libbre, gradi in Fahrenheit: scrivi e lo sai."
    words = "euro dollari sterline cambio valuta chili libbre chilometri miglia gradi fahrenheit misure"
    accent, sizes, size0, source, keyboard, hint = "#3DD6C6", ("s", "m"), "s", "cambio", True, "Scrivi un numero"

    def defaults(self): return {**super().defaults(), "way": "usd", "back": False, "last": []}

    def size(self, o): return (240, 196) if o["size"] == "s" else (300, 316)

    def field(self, o, st=None):
        w, _ = self.size(o)
        return 14, 56, w - 28 - 44, 36

    def units(self, o): return WAYS[o["way"]][1:3][::-1] if o["back"] else WAYS[o["way"]][1:3]

    def typing(self, s, o, st, app): st.update(text=s, when=time.monotonic(), kept=False)

    def typed(self, s, o, st, app):
        st["text"] = s
        self.keep(o, st, (app.sources["cambio"].data or {}).get("rates"))
        return False  # il numero resta li', con il risultato sotto

    def keep(self, o, st, rates):
        x = number(st.get("text", ""))
        y = None if x is None else convert(x, o["way"], o["back"], rates)
        if y is not None and not st.get("kept"):
            a, b = self.units(o)
            row = [f"{show(x)} {a}", f"{show(y)} {b}"]
            o["last"] = ([row] + [r for r in o["last"] if r != row])[:3]
            st["kept"] = True
            return True
        return False

    def tick(self, o, st, app):
        """Se il numero resta fermo due secondi, la conversione entra tra le ultime."""
        return bool(st.get("text") and not st.get("kept") and time.monotonic() - st.get("when", 0) > 2 and self.keep(o, st, (app.sources["cambio"].data or {}).get("rates")))

    def click(self, act, o, st, app):
        if act[0] == "swap":
            o["back"] = not o["back"]
        else:
            from main import CSS
            m = QMenu()
            m.setStyleSheet(CSS)
            for k, a in WAYS.items():
                x = m.addAction(T(a[0]))
                x.setData(k)
                x.setCheckable(True)
                x.setChecked(k == o["way"])
            got = m.exec(QCursor.pos())
            if not got:
                return False
            o.update(way=got.data(), back=False)
        st.update(kept=False, when=time.monotonic())
        app.cfg.save()
        return True

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        c, (a, b) = QColor(o["accent"]), self.units(o)
        pill(p, 14, 14, w - 28, 32, "", QColor(255, 255, 255, 26), r=8)
        text(p, 26, 14, w - 70, 32, T(WAYS[o["way"]][0]), 14, 600)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(DIM, 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPolyline([QPointF(w - 37, 28), QPointF(w - 32, 33), QPointF(w - 27, 28)])
        d = {"rates": {"USD": 1.07}} if ctx.preview else ctx.source("cambio")
        s = "100" if ctx.preview else ctx.state.get("text", "")
        if ctx.preview:
            x, y, ww, hh = self.field(o)
            pill(p, x, y, ww, hh, "", QColor(255, 255, 255, 20), r=6)
            text(p, x + 12, y, ww - 24, hh, s, 14)
        text(p, w - 50, 56, 40, 36, a, 14, 600, DIM)
        x = number(s)
        y = None if x is None else convert(x, o["way"], o["back"], (d or {}).get("rates"))
        money = isinstance(WAYS[o["way"]][3], str)
        if money and not d:
            bad = ctx.app.sources["cambio"].error
            text(p, 18, 108, w - 70, 30, T("Cambio non disponibile" if bad else "Scarico il cambio di oggi…"), 13, color=DIM)
        else:
            r = show(y) if y is not None else "0" if not s else "?"
            px = 32 if len(r) < 8 else 25 if len(r) < 11 else 19
            text(p, 17, 102, w - 34 - 40, 42, f"{r} {b}", px, 700, c if y is not None else DIM)
        # pulsante che scambia i due versi
        pill(p, w - 50, 106, 36, 34, "", QColor(255, 255, 255, 30), r=8)
        p.setPen(QPen(INK, 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        for e, xx in ((1, w - 37), (-1, w - 27)):
            q = QPainterPath(QPointF(xx, 123 - 7 * e))
            q.lineTo(xx, 123 + 7 * e)
            q.moveTo(xx - 3.5, 123 + 3.5 * e)
            q.lineTo(xx, 123 + 7 * e)
            q.lineTo(xx + 3.5, 123 + 3.5 * e)
            p.drawPath(q)
        if not ctx.preview:
            ctx.hit(10, 10, w - 20, 40, "way", 0)
            ctx.hit(w - 54, 102, 44, 42, "swap", 0)
        small = f"1 € = {show(d['rates'][WAYS[o['way']][3]])} {WAYS[o['way']][2]}" if money and d else ""
        if small and d.get("date"):
            small += f" · {T('Cambio del')} {int(d['date'][8:])}/{int(d['date'][5:7])}"
        text(p, 18, 156, w - 32, 18, small, 12, color=DIM)
        if o["size"] == "m":
            p.setPen(QPen(QColor(255, 255, 255, 34), 1))
            p.drawLine(QPointF(18, 188), QPointF(w - 18, 188))
            text(p, 18, 198, w - 36, 18, T("Ultime conversioni"), 13, 600)
            rows = [["100 €", "107 $"], ["70 kg", f"{show(154.32)} lb"], ["20 °C", "68 °F"]] if ctx.preview else o["last"]
            for i, (u, v) in enumerate(rows):
                text(p, 18, 222 + 27 * i, 110, 22, u, 13, color=DIM)
                text(p, 132, 222 + 27 * i, w - 150, 22, "=  " + v, 14, 600)
            if not rows:
                for i, t in enumerate(paragraph(13, 400, w - 36, T("Le ultime tre conversioni compaiono qui."))):
                    text(p, 18, 222 + 19 * i, w - 36, 19, t, 13, color=DIM)


KIND = Convertitore()


def check():
    old = i18n.lang()
    try:
        for l, s, n in (("it", "12,5", 12.5), ("it", "1.250", 1250), ("it", "1.250,50", 1250.5), ("en", "1,250.50", 1250.5), ("en", "1.250", 1.25), ("it", "0.125", .125), ("it", "-3", -3), ("it", "abc", None), ("it", ",", None), ("it", "1.000.000", 1e6)):
            i18n.set_lang(l)
            assert number(s) == n, (l, s, number(s))
        assert convert(100, "c", False, None) == 212 and round(convert(32, "c", True, None), 6) == 0
        assert round(convert(10, "kg", False, None), 3) == 22.046 and convert(2, "usd", False, {"USD": 1.5}) == 3 and convert(3, "usd", True, {"USD": 1.5}) == 2
        i18n.set_lang("it")
        assert show(1234.5) == "1.234,50" and show(68.0) == "68" and show(-.001) == "-0,001", show(-.001)
    finally:
        i18n.set_lang(old)
