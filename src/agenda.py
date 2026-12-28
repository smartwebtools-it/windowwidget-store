"""Widget Store - Agenda: gli impegni di oggi e di domani dal calendario online, con il suo indirizzo segreto iCal."""
import re, threading, time, urllib.error, urllib.request
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from PySide6.QtCore import QRectF, Qt, QTimeZone, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices
from PySide6.QtWidgets import QLabel, QLineEdit, QVBoxLayout, QWidget

import core, i18n, store
from i18n import T
from sources import Source
from widgets import DIM, INK, R, Kind, Opt, card, paragraph, scrollbar, text

VERSION = "1.0.0"
MIN = "2.0.0"
HOW = "L'indirizzo è come una chiave: chi ce l'ha può leggere il calendario. Resta solo su questo PC, cifrato da Windows, e il widget si collega direttamente al tuo calendario. Non può modificare niente."
G1 = "Apri le impostazioni di Google Calendar con il pulsante qui sotto e, a sinistra, clicca il nome del tuo calendario."
G2 = "Scorri fino a «Integra calendario» e copia l'«Indirizzo segreto in formato iCal»."
G3 = "Incollalo nella prossima schermata."
OTHER = "Con Outlook: Impostazioni, Calendario, Calendari condivisi, Pubblica un calendario, poi copia il link ICS. Con Apple: nell'app Calendario condividi il calendario come pubblico e copia il link."
TEXTS = {
    "Agenda": ("Agenda", "Agenda", "Agenda", "Termine"),
    "Gli impegni di oggi e di domani, dal tuo calendario online.": ("Today's and tomorrow's events from your online calendar.", "Les rendez-vous d’aujourd’hui et de demain, depuis votre agenda en ligne.", "Los compromisos de hoy y mañana, de tu calendario online.", "Die Termine von heute und morgen aus deinem Online-Kalender."),
    "calendario impegni appuntamenti eventi google outlook apple riunioni": ("calendar events appointments google outlook apple meetings", "calendrier rendez-vous événements google outlook apple réunions", "calendario citas eventos google outlook apple reuniones", "kalender termine ereignisse google outlook apple besprechungen"),
    "Collega il tuo calendario": ("Connect your calendar", "Connecter votre agenda", "Conecta tu calendario", "Kalender verbinden"),
    "Con Google Calendar": ("With Google Calendar", "Avec Google Agenda", "Con Google Calendar", "Mit Google Kalender"),
    G1: ("Open the Google Calendar settings with the button below and, on the left, click the name of your calendar.", "Ouvrez les paramètres de Google Agenda avec le bouton ci-dessous puis, à gauche, cliquez sur le nom de votre agenda.", "Abre la configuración de Google Calendar con el botón de abajo y, a la izquierda, haz clic en el nombre de tu calendario.", "Öffne mit der Schaltfläche unten die Einstellungen von Google Kalender und klicke links auf den Namen deines Kalenders."),
    G2: ("Scroll to “Integrate calendar” and copy the “Secret address in iCal format”.", "Descendez jusqu’à « Intégrer l’agenda » et copiez l’« Adresse secrète au format iCal ».", "Baja hasta «Integrar el calendario» y copia la «Dirección secreta en formato iCal».", "Scrolle zu „Kalender integrieren“ und kopiere die „Privatadresse im iCal-Format“."),
    G3: ("Paste it on the next screen.", "Collez-la à l’écran suivant.", "Pégala en la siguiente pantalla.", "Füge sie im nächsten Schritt ein."),
    OTHER: ("With Outlook: Settings, Calendar, Shared calendars, Publish a calendar, then copy the ICS link. With Apple: in the Calendar app share the calendar as public and copy the link.", "Avec Outlook : Paramètres, Calendrier, Calendriers partagés, Publier un calendrier, puis copiez le lien ICS. Avec Apple : dans Calendrier, partagez-le en public et copiez le lien.", "Con Outlook: Configuración, Calendario, Calendarios compartidos, Publicar un calendario y copia el enlace ICS. Con Apple: en la app Calendario compártelo como público y copia el enlace.", "Mit Outlook: Einstellungen, Kalender, Freigegebene Kalender, Kalender veröffentlichen, dann den ICS-Link kopieren. Mit Apple: in der Kalender-App öffentlich freigeben und den Link kopieren."),
    HOW: ("The address is like a key: whoever has it can read the calendar. It stays only on this PC, encrypted by Windows, and the widget connects directly to your calendar. It cannot change anything.", "Cette adresse est comme une clé : qui l’a peut lire l’agenda. Elle reste uniquement sur ce PC, chiffrée par Windows, et le widget se connecte directement à votre agenda. Il ne peut rien modifier.", "La dirección es como una llave: quien la tiene puede leer el calendario. Se queda solo en este PC, cifrada por Windows, y el widget se conecta directamente a tu calendario. No puede cambiar nada.", "Die Adresse ist wie ein Schlüssel: Wer sie hat, kann den Kalender lesen. Sie bleibt nur auf diesem PC, von Windows verschlüsselt, und das Widget verbindet sich direkt mit deinem Kalender. Ändern kann es nichts."),
    "Apri Google Calendar": ("Open Google Calendar", "Ouvrir Google Agenda", "Abrir Google Calendar", "Google Kalender öffnen"),
    "Incolla l'indirizzo del calendario": ("Paste the calendar address", "Collez l’adresse de l’agenda", "Pega la dirección del calendario", "Kalenderadresse einfügen"),
    "Inizia con https:// oppure webcal:// e di solito finisce con .ics": ("It starts with https:// or webcal:// and usually ends with .ics", "Elle commence par https:// ou webcal:// et finit en général par .ics", "Empieza por https:// o webcal:// y suele terminar en .ics", "Sie beginnt mit https:// oder webcal:// und endet meist auf .ics"),
    "Controllo il calendario…": ("Checking the calendar…", "Vérification de l’agenda…", "Comprobando el calendario…", "Kalender wird geprüft…"),
    "A questo indirizzo non c'è un calendario. Ricontrollalo.": ("There is no calendar at this address. Check it again.", "Aucun agenda à cette adresse. Vérifiez-la.", "No hay ningún calendario en esta dirección. Revísala.", "Unter dieser Adresse gibt es keinen Kalender. Bitte prüfen."),
    "Oggi": ("Today", "Aujourd’hui", "Hoy", "Heute"),
    "Domani": ("Tomorrow", "Demain", "Mañana", "Morgen"),
    "Nessun impegno": ("Nothing planned", "Rien de prévu", "Sin compromisos", "Keine Termine"),
    "Tutto il giorno": ("All day", "Journée", "Todo el día", "Ganztägig"),
    "Leggo il calendario…": ("Reading the calendar…", "Lecture de l’agenda…", "Leyendo el calendario…", "Kalender wird gelesen…"),
    "Il calendario non risponde più. Rimuovi il widget e aggiungilo di nuovo.": ("The calendar no longer responds. Remove the widget and add it again.", "L’agenda ne répond plus. Supprimez le widget et ajoutez-le de nouveau.", "El calendario ya no responde. Quita el widget y añádelo de nuevo.", "Der Kalender antwortet nicht mehr. Entferne das Widget und füge es neu hinzu."),
    "Mostra il luogo": ("Show the place", "Afficher le lieu", "Mostrar el lugar", "Ort anzeigen"),
    "Dentista": ("Dentist", "Dentiste", "Dentista", "Zahnarzt"),
    "Pranzo con Marta": ("Lunch with Marta", "Déjeuner avec Marta", "Comida con Marta", "Mittagessen mit Marta"),
    "Allenamento": ("Training", "Entraînement", "Entrenamiento", "Training"),
    "Compleanno del nonno": ("Grandpa's birthday", "Anniversaire de papi", "Cumpleaños del abuelo", "Opas Geburtstag"),
}
DAYS = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]


# ---------- lettura del formato iCal ----------
def zone(name):
    """Il fuso scritto nel calendario; Outlook usa i nomi di Windows."""
    for n in (name, bytes(QTimeZone.windowsIdToDefaultIanaId(name.encode()).data()).decode() if name else ""):
        try:
            if n:
                return ZoneInfo(n)
        except Exception:
            continue
    return None


def moment(value, params):
    """Una data (tutto il giorno) oppure un orario; quelli senza fuso valgono per l'ora del PC."""
    v = value.strip()
    if params.get("VALUE") == "DATE" or re.fullmatch(r"\d{8}", v):
        return datetime.strptime(v[:8], "%Y%m%d").date()
    if v.endswith("Z"):
        return datetime.strptime(v, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    t = datetime.strptime(v, "%Y%m%dT%H%M%S")
    z = zone(params.get("TZID", ""))
    return t.replace(tzinfo=z) if z else t.astimezone()


def clean(s): return re.sub(r"\\([nN,;\\])", lambda m: " " if m[1] in "nN" else m[1], s).strip()


def span(s):
    """Durata: P1D, PT1H30M..."""
    m = re.fullmatch(r"([+-]?)P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", s.strip())
    if not m:
        return timedelta(0)
    w, d, h, mi, se = (int(x or 0) for x in m.groups()[1:])
    return timedelta(weeks=w, days=d, hours=h, minutes=mi, seconds=se) * (-1 if m[1] == "-" else 1)


def parse(raw):
    """Gli eventi del calendario, ancora con le loro regole di ripetizione."""
    lines, out, e, deep = re.sub(r"\r?\n[ \t]", "", raw).splitlines(), [], None, 0
    for line in lines:
        if line == "BEGIN:VEVENT":
            e, deep = {"ex": []}, 0
        elif line.startswith("BEGIN:") and e is not None:
            deep += 1  # gli avvisi dentro l'evento non interessano
        elif line == "END:VEVENT" and e is not None:
            if "start" in e and e.get("status") != "CANCELLED" or "rid" in e:
                out.append(e)
            e = None
        elif line.startswith("END:") and deep:
            deep -= 1
        elif e is not None and not deep:
            m = re.match(r'([A-Za-z-]+)((?:;[A-Za-z-]+=(?:"[^"]*"|[^:;]*))*):(.*)', line)
            if not m:
                continue
            k, v = m[1].upper(), m[3]
            ps = {a.upper(): b.strip('"') for a, b in re.findall(r';([A-Za-z-]+)=("[^"]*"|[^:;]*)', m[2])}
            try:
                if k == "DTSTART":
                    e["start"] = moment(v, ps)
                elif k == "DTEND":
                    e["end"] = moment(v, ps)
                elif k == "DURATION":
                    e["long"] = span(v)
                elif k == "SUMMARY":
                    e["name"] = clean(v)
                elif k == "LOCATION":
                    e["where"] = clean(v)
                elif k in ("UID", "STATUS"):
                    e[k.lower()] = v.strip()
                elif k == "RRULE":
                    e["rule"] = dict(x.split("=", 1) for x in v.strip().upper().split(";") if "=" in x)
                elif k == "EXDATE":
                    e["ex"] += [moment(x, ps) for x in v.split(",")]
                elif k == "RECURRENCE-ID":
                    e["rid"] = moment(v, ps)
            except ValueError:
                continue
    return out


def month_days(y, m, rule, start):
    """I giorni di un mese che rispettano la regola."""
    n = monthrange(y, m)[1]
    if "BYMONTHDAY" in rule:
        got = {d if d > 0 else n + 1 + d for d in map(int, rule["BYMONTHDAY"].split(","))}
        if "BYDAY" in rule:
            want = {DAYS.index(x[-2:]) for x in rule["BYDAY"].split(",")}
            got = {d for d in got if 1 <= d <= n and date(y, m, d).weekday() in want}
    elif "BYDAY" in rule:
        got = set()
        for x in rule["BYDAY"].split(","):
            same = [d for d in range(1, n + 1) if date(y, m, d).weekday() == DAYS.index(x[-2:])]
            k = int(x[:-2] or 0)
            got |= set(same) if not k else {same[k - 1 if k > 0 else k]} if abs(k) <= len(same) else set()
    else:
        got = {start.day}
    got = sorted(d for d in got if 1 <= d <= n)
    if "BYSETPOS" in rule and got:
        got = [got[k - 1 if k > 0 else k] for k in map(int, rule["BYSETPOS"].split(",")) if abs(k) <= len(got)]
    return got


def fits(day, start, rule):
    """La regola cade in questo giorno? (senza guardare fine e numero di volte)"""
    freq, step = rule.get("FREQ"), max(1, int(rule.get("INTERVAL", 1)))
    if day < start:
        return False
    if "BYMONTH" in rule and str(day.month) not in rule["BYMONTH"].split(","):
        return False
    if freq == "DAILY":
        return (day - start).days % step == 0 and ("BYDAY" not in rule or DAYS[day.weekday()] in rule["BYDAY"].split(","))
    if freq == "WEEKLY":
        first = DAYS.index(rule.get("WKST", "MO"))
        week = lambda d: d - timedelta((d.weekday() - first) % 7)
        return (week(day) - week(start)).days // 7 % step == 0 and DAYS[day.weekday()] in rule.get("BYDAY", DAYS[start.weekday()]).split(",")
    if freq == "MONTHLY":
        return ((day.year - start.year) * 12 + day.month - start.month) % step == 0 and day.day in month_days(day.year, day.month, rule, start)
    if freq == "YEARLY":
        if (day.year - start.year) % step:
            return False
        if "BYDAY" in rule or "BYMONTHDAY" in rule:
            return ("BYMONTH" in rule or day.month == start.month) and day.day in month_days(day.year, day.month, rule, start)
        return ("BYMONTH" in rule or day.month == start.month) and day.day == start.day
    return False


def starts(e, a, b):
    """Gli inizi dell'evento nei giorni da a a b (nel fuso dell'evento)."""
    s, rule = e["start"], e.get("rule")
    whole = not isinstance(s, datetime)
    first = s if whole else s.date()
    if not rule:
        return [s] if a <= first <= b else []
    until = None
    if "UNTIL" in rule:
        until = moment(rule["UNTIL"], {})
        if whole and isinstance(until, datetime):
            until = until.date()
    left = int(rule["COUNT"]) if "COUNT" in rule else None
    out, d = [], first if left is not None else max(a, first)
    while d <= b:
        if fits(d, first, rule) or d == first:
            t = d if whole else datetime.combine(d, s.timetz())
            if until is not None:
                if whole and d > until or not whole and (t > until if isinstance(until, datetime) else d > until):
                    break
            if left is not None:
                left -= 1
                if left < 0:
                    break
            if d >= a:
                out.append(t)
        d += timedelta(1)
    return out


def agenda(events, today, days=2):
    """[(giorno, [{name, where, whole, from, to}])] nell'ora del PC."""
    lo = datetime.combine(today, datetime.min.time()).astimezone()
    out = {today + timedelta(i): [] for i in range(days)}
    moved = {(e.get("uid"), stamp(e["rid"])) for e in events if "rid" in e}
    for e in events:
        if "start" not in e or e.get("status") == "CANCELLED":
            continue
        s = e["start"]
        whole = not isinstance(s, datetime)
        end = e.get("end")
        long = e.get("long") or (end - s if end is not None and isinstance(end, datetime) == (not whole) else timedelta(1) if whole else timedelta(0))
        back = max(0, long.days) + 2
        gone = {stamp(x) for x in e["ex"]}
        for t in starts(e, today - timedelta(back), today + timedelta(days + 1)):
            if stamp(t) in gone or "rid" not in e and (e.get("uid"), stamp(t)) in moved:
                continue
            row = {"name": e.get("name") or "–", "where": e.get("where", ""), "whole": whole}
            for d in out:
                if whole:
                    if t <= d < max(t + long, t + timedelta(1)):
                        out[d].append({**row, "from": lo, "to": lo})
                else:
                    a, z = t.astimezone(), (t + long).astimezone()
                    if a.date() == d or a.date() < d and z > datetime.combine(d, datetime.min.time()).astimezone():
                        out[d].append({**row, "from": a, "to": z, "whole": a.date() < d and z.date() > d})
    return [(d, sorted(rows, key=lambda r: (not r["whole"], r["from"], r["name"]))) for d, rows in out.items()]


def stamp(t): return t.timestamp() if isinstance(t, datetime) else t.isoformat()


# ---------- collegamento ----------
def tidy(s):
    s = s.strip().strip("<>\"' ")
    return "https" + s[6:] if s.lower().startswith("webcal://") else s


def download(url):
    if not url.startswith("https://"):
        raise ValueError("indirizzo non valido")
    req = urllib.request.Request(url, headers={"User-Agent": f"WindowWidget/{core.VERSION}"})
    with urllib.request.urlopen(req, timeout=25) as r:
        raw = r.read(30_000_000).decode("utf-8-sig", "replace")
    if "BEGIN:VCALENDAR" not in raw[:2000]:
        raise ValueError("non e' un calendario")
    return raw


class Plans(Source):
    """data: {indirizzo cifrato: {days, day, error}}. Il calendario si riscarica ogni cinque minuti."""

    def __init__(self, app):
        super().__init__()
        self.app, self.data, self.kept = app, {}, {}

    def one(self, secret):
        old = self.data.get(secret) or {"days": None, "error": ""}
        error = ""
        try:
            url = store.unseal(secret)
        except (OSError, ValueError):  # cifrato da un altro utente o da un altro PC
            return {"days": None, "error": "gone"}
        try:
            self.kept[secret] = parse(download(url))
        except urllib.error.HTTPError as e:
            error = "gone" if e.code in (401, 403, 404, 410) else "net"
        except ValueError:
            error = "gone"
        except OSError:
            error = "net"
        events = self.kept.get(secret)
        return {"days": agenda(events, date.today()) if events is not None else old["days"], "error": error}

    def run(self):
        while self.alive():
            keys = {w["opts"].get("secret") for w in list(self.app.cfg.data["widgets"]) if w["kind"] == "agenda"} - {None, ""}
            self.kept = {k: v for k, v in self.kept.items() if k in keys}
            self.push({k: self.one(k) for k in keys})
            end, day = time.monotonic() + (60 if any(d["error"] for d in self.data.values()) else 300), date.today()
            while self.alive() and time.monotonic() < end and date.today() == day:  # a mezzanotte cambia giorno subito
                if self.wait(20):
                    break


SOURCES = {"agenda": Plans}


class Address(QWidget):
    done = Signal(str)

    def __init__(self, put):
        super().__init__()
        from main import label
        self.put, self.after, self.real = put, None, ""
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        self.edit = QLineEdit()
        self.edit.setEchoMode(QLineEdit.Password)
        self.edit.setPlaceholderText("https://…")
        self.edit.textChanged.connect(lambda _: put("secret", ""))
        v.addWidget(self.edit)
        self.msg = label(T("Inizia con https:// oppure webcal:// e di solito finisce con .ics"), "dim", True)
        v.addWidget(self.msg)
        v.addStretch()
        self.done.connect(self.finish, Qt.QueuedConnection)

    def ready(self): return re.match(r"https://\S+\.\S+/\S+$", tidy(self.edit.text()))

    def leave(self, after):
        self.after, self.real = after, tidy(self.edit.text())
        self.edit.setEnabled(False)
        self.msg.setText(T("Controllo il calendario…"))

        def run():
            try:
                download(self.real)
                r = ""
            except (ValueError, urllib.error.HTTPError):
                r = "A questo indirizzo non c'è un calendario. Ricontrollalo."
            except Exception:
                r = "Connessione assente. Controlla internet e riprova."
            try:
                self.done.emit(r)
            except RuntimeError:  # finestra gia' chiusa
                pass
        threading.Thread(target=run, daemon=True).start()

    def finish(self, error):
        self.edit.setEnabled(True)
        if not error:
            try:
                key = store.seal(self.real)
                self.edit.clear()
                self.put("secret", key)
            except OSError as e:
                error = str(e)
        self.msg.setText(T(error))
        self.after(not error)


class Agenda(Kind):
    id, name = "agenda", "Agenda"
    desc = "Gli impegni di oggi e di domani, dal tuo calendario online."
    words = "calendario impegni appuntamenti eventi google outlook apple riunioni"
    accent, sizes, source, wheel, guide = "#4CA3FF", ("m", "l"), "agenda", True, True
    options = [Opt("place", "Mostra il luogo", "bool", True)]

    def defaults(self): return {**super().defaults(), "secret": ""}

    def size(self, o): return (320, 270) if o["size"] == "m" else (360, 440)

    def steps(self, app, o, put):
        from main import button, label, scroll
        inner = QWidget()
        v = QVBoxLayout(inner)
        v.setContentsMargins(0, 0, 14, 0)
        v.setSpacing(10)
        v.addWidget(label(T("Con Google Calendar"), "h3"))
        for i, s in enumerate((G1, G2, G3)):
            r = QLabel(f"<b>{i + 1}. {T(s)}</b>")
            r.setTextFormat(Qt.RichText)
            r.setWordWrap(True)
            v.addWidget(r)
        b = button(T("Apri Google Calendar"), "", lambda: QDesktopServices.openUrl(QUrl("https://calendar.google.com/calendar/u/0/r/settings")))
        b.setAutoDefault(False)
        v.addWidget(b, 0, Qt.AlignLeft)
        v.addSpacing(6)
        v.addWidget(label(T(OTHER), "dim", True))
        v.addWidget(label(T(HOW), "dim", True))
        v.addStretch()
        s = scroll(inner)
        s.setFixedHeight(390)
        a = Address(put)
        return [(T("Collega il tuo calendario"), s, lambda: True), (T("Incolla l'indirizzo del calendario"), a, a.ready)]

    def scroll(self, st, step):
        a = st.get("top", 0)
        st["top"] = max(0, min(st.get("max", 0), a + 44 * step))
        return st["top"] != a

    def menu(self, act, o, st, app):
        return [(T("Aggiorna"), lambda: app.sources["agenda"].send("now"))], False

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        c = QColor(o["accent"])
        if ctx.preview:
            n = datetime.now().astimezone().replace(minute=0)
            a = lambda s, x, y=None, m=0, where="": {"name": T(s), "where": where, "whole": y is None, "from": n.replace(hour=x, minute=m), "to": n.replace(hour=y or x, minute=m)}
            d = {"error": "", "days": [(date.today(), [a("Dentista", 10, 11, 30, "Via Roma 12"), a("Pranzo con Marta", 13, 14)]), (date.today() + timedelta(1), [a("Compleanno del nonno", 0), a("Allenamento", 18, 19, 30)])]}
        else:
            d = (ctx.source("agenda") or {}).get(o["secret"])
        text(p, 18, 12, w - 36, 22, T("Agenda"), 15, 600)
        if not d or d["days"] is None or d["error"] == "gone":
            s = "Leggo il calendario…" if not d else "Il calendario non risponde più. Rimuovi il widget e aggiungilo di nuovo." if d["error"] == "gone" else "Nessuna connessione, riprovo tra poco"
            for i, r in enumerate(paragraph(13, 400, w - 36, T(s))):
                text(p, 18, 44 + 19 * i, w - 36, 19, r, 13, color=DIM)
            return
        now = datetime.now().astimezone()
        rows = []  # (altezza, disegno)
        for day, evs in d["days"]:
            n = (day - date.today()).days
            if n < 0:
                continue
            dot = "." if i18n.lang() == "de" else ""
            rows.append((26, "head", (T("Oggi") if n == 0 else T("Domani") if n == 1 else i18n.day(day.weekday()).capitalize(), f"{day.day}{dot} {i18n.month(day.month - 1)}")))
            rows += [(46, "event", e) for e in evs] or [(28, "none", None)]
            rows.append((8, "", None))
        top, room = 40, h - 40 - 10
        total = sum(r[0] for r in rows) - 8
        ctx.state["max"] = max(0, total - room)
        off = ctx.state["top"] = min(ctx.state.get("top", 0), ctx.state["max"])
        p.save()
        p.setClipRect(QRectF(0, top, w, room))
        y = top - off
        for t, what, e in rows:
            if y + t > top and y < top + room:
                if what == "head":
                    text(p, 18, y, 150, 22, e[0], 13, 600, c)
                    text(p, w - 168, y, 150, 22, e[1], 12, color=DIM, align=R)
                elif what == "none":
                    text(p, 18, y, w - 36, 22, T("Nessun impegno"), 13, color=DIM)
                elif what == "event":
                    over = not e["whole"] and e["to"] < now and not ctx.preview
                    ink = DIM if over else INK
                    p.setPen(Qt.NoPen)
                    p.setBrush(QColor(255, 255, 255, 16))
                    p.drawRoundedRect(QRectF(14, y, w - 28, 42), 6, 6)
                    p.setBrush(QColor(255, 255, 255, 60) if over else c)
                    p.drawRoundedRect(QRectF(14, y + 7, 3, 28), 1.5, 1.5)
                    side = 62
                    if e["whole"]:
                        text(p, 24, y + 3, w - 48, 20, e["name"], 14, 600, ink)
                        text(p, 24, y + 22, w - 48, 17, T("Tutto il giorno") + (f" · {e['where']}" if o["place"] and e["where"] else ""), 12, color=DIM)
                    else:
                        text(p, 24, y + 3, side, 20, e["from"].strftime("%H:%M"), 14, 600, ink)
                        text(p, 24, y + 22, side, 17, e["to"].strftime("%H:%M") if e["to"] > e["from"] else "", 12, color=DIM)
                        place = o["place"] and e["where"]
                        text(p, 24 + side - 8, y + (3 if place else 0), w - side - 40, 20 if place else 42, e["name"], 14, 500, ink)
                        if place:
                            text(p, 24 + side - 8, y + 22, w - side - 40, 17, e["where"], 12, color=DIM)
            y += t
        p.restore()
        scrollbar(p, w - 8, top, room, room, max(total, room), off)


KIND = Agenda()


def check():
    cal = """BEGIN:VCALENDAR
BEGIN:VEVENT
UID:1
DTSTART;TZID=Europe/Rome:20260105T090000
DTEND;TZID=Europe/Rome:20260105T100000
RRULE:FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,WE
EXDATE;TZID=Europe/Rome:20260121T090000
SUMMARY:Riunione\\, con vir
 gola
BEGIN:VALARM
SUMMARY:no
END:VALARM
END:VEVENT
BEGIN:VEVENT
UID:1
RECURRENCE-ID;TZID=Europe/Rome:20260119T090000
DTSTART;TZID=Europe/Rome:20260119T150000
DTEND;TZID=Europe/Rome:20260119T160000
SUMMARY:Spostata
END:VEVENT
BEGIN:VEVENT
UID:2
DTSTART;VALUE=DATE:20200120
RRULE:FREQ=YEARLY
SUMMARY:Compleanno
END:VEVENT
BEGIN:VEVENT
UID:3
DTSTART:20260119T230000Z
DTEND:20260120T010000Z
SUMMARY:Notte
END:VEVENT
BEGIN:VEVENT
UID:4
DTSTART;TZID=W. Europe Standard Time:20251222T080000
DURATION:PT30M
RRULE:FREQ=DAILY;COUNT=29
SUMMARY:Conta
END:VEVENT
BEGIN:VEVENT
UID:5
DTSTART;VALUE=DATE:20260118
DTEND;VALUE=DATE:20260120
SUMMARY:Gita
END:VEVENT
BEGIN:VEVENT
UID:6
DTSTART;TZID=Europe/Rome:20250919T120000
RRULE:FREQ=MONTHLY;BYDAY=3MO;UNTIL=20260201T000000Z
SUMMARY:Terzo
END:VEVENT
END:VCALENDAR""".replace("\n", "\r\n")
    ev = parse(cal)
    names = lambda d: {r["name"] for r in dict(agenda(ev, d))[d]}
    assert names(date(2026, 1, 19)) >= {"Spostata", "Gita", "Terzo", "Conta"} and "Riunione, con virgola" not in names(date(2026, 1, 19)), names(date(2026, 1, 19))
    assert "Conta" not in names(date(2026, 1, 20)) and "Compleanno" in names(date(2026, 1, 20)) and "Gita" not in names(date(2026, 1, 20)), names(date(2026, 1, 20))
    assert "Riunione, con virgola" not in names(date(2026, 1, 21)) and "Riunione, con virgola" in names(date(2026, 2, 2)) and "Riunione, con virgola" not in names(date(2026, 1, 26))
    assert tidy(" webcal://a.b/c.ics ") == "https://a.b/c.ics"
