"""Widget Store - La tua squadra: la prossima partita e, mentre si gioca, il risultato in diretta. Dati pubblici di ESPN."""
import time, unicodedata, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QImage, QPainter, QPen
from PySide6.QtWidgets import QLineEdit, QVBoxLayout, QWidget

import core, i18n
from i18n import T
from sources import Source
from widgets import C, DIM, FAINT, INK, R, Kind, Opt, card, pill, text

VERSION = "1.0.0"
MIN = "2.0.0"
TEXTS = {
    "La tua squadra": ("Your team", "Votre équipe", "Tu equipo", "Dein Team"),
    "La prossima partita e il risultato in diretta. Al gol si illumina.": ("The next match and the live score. It lights up at every goal.", "Le prochain match et le score en direct. Il s’illumine à chaque but.", "El próximo partido y el resultado en directo. Se ilumina con cada gol.", "Das nächste Spiel und der Live-Stand. Bei jedem Tor leuchtet es auf."),
    "calcio partita risultato gol serie a campionato champions genoa juventus inter milan": ("football soccer match score goal league champions premier", "football match score but championnat ligue champions", "fútbol partido resultado gol liga champions", "fußball spiel ergebnis tor bundesliga champions"),
    "Per quale squadra tifi?": ("Which team do you support?", "Quelle est votre équipe ?", "¿De qué equipo eres?", "Welches Team unterstützt du?"),
    "Scrivi il nome, per esempio Genoa": ("Type the name, for example Arsenal", "Écrivez le nom, par exemple Lyon", "Escribe el nombre, por ejemplo Betis", "Name eingeben, zum Beispiel Bremen"),
    "Carico le squadre…": ("Loading teams…", "Chargement des équipes…", "Cargando equipos…", "Teams werden geladen…"),
    "Ci sono le squadre dei principali campionati europei, la Serie B e le nazionali.": ("Teams from the main European leagues, the Italian Serie B and national teams.", "Les équipes des grands championnats européens, de la Serie B et les sélections nationales.", "Equipos de las principales ligas europeas, la Serie B italiana y selecciones nacionales.", "Teams der großen europäischen Ligen, der Serie B und Nationalteams."),
    "Nessuna squadra con questo nome": ("No team with this name", "Aucune équipe de ce nom", "Ningún equipo con ese nombre", "Kein Team mit diesem Namen"),
    "Cambia squadra": ("Change team", "Changer d’équipe", "Cambiar de equipo", "Team wechseln"),
    "Suono quando segna": ("Sound when it scores", "Son quand elle marque", "Sonido cuando marca", "Ton bei einem Tor"),
    "Cerco le partite…": ("Looking for matches…", "Recherche des matchs…", "Buscando partidos…", "Spiele werden gesucht…"),
    "Nessuna partita in programma": ("No matches scheduled", "Aucun match prévu", "No hay partidos previstos", "Keine Spiele geplant"),
    "In diretta": ("Live", "En direct", "En directo", "Live"),
    "Intervallo": ("Half-time", "Mi-temps", "Descanso", "Halbzeit"),
    "Finita": ("Full time", "Terminé", "Final", "Beendet"),
    "Rinviata": ("Postponed", "Reporté", "Aplazado", "Verschoben"),
    "GOL!": ("GOAL!", "BUT !", "¡GOL!", "TOR!"),
    "Prossime partite": ("Next matches", "Prochains matchs", "Próximos partidos", "Nächste Spiele"),
    "Ultima partita": ("Last match", "Dernier match", "Último partido", "Letztes Spiel"),
    "Oggi": ("Today", "Aujourd’hui", "Hoy", "Heute"),
    "Domani": ("Tomorrow", "Demain", "Mañana", "Morgen"),
}
BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer/"
LEAGUES = {"ita.1": "Serie A", "ita.2": "Serie B", "eng.1": "Premier League", "esp.1": "La Liga", "ger.1": "Bundesliga", "fra.1": "Ligue 1", "por.1": "Primeira Liga",
           "ned.1": "Eredivisie", "uefa.nations": "Nazionali"}
CUPS = {"uefa.champions": "Champions League", "uefa.europa": "Europa League", "uefa.europa.conf": "Conference League", "ita.coppa_italia": "Coppa Italia", "ita.super_cup": "Supercoppa",
        "fifa.world": "Mondiali", "uefa.euro": "Europei", "uefa.nations": "Nations League", "fifa.friendly": "Amichevole", "club.friendly": "Amichevole", "eng.fa": "FA Cup", "esp.copa_del_rey": "Copa del Rey"}
TEXTS.update({"Nazionali": ("National teams", "Sélections", "Selecciones", "Nationalteams"), "Mondiali": ("World Cup", "Coupe du monde", "Mundial", "Weltmeisterschaft"),
              "Europei": ("European Championship", "Euro", "Eurocopa", "Europameisterschaft"), "Amichevole": ("Friendly", "Amical", "Amistoso", "Testspiel"), "Supercoppa": ("Super Cup", "Supercoupe", "Supercopa", "Supercup")})
NATIONS = {"Italy": "italia italie italien", "France": "francia frankreich", "Spain": "spagna espana espagne spanien", "Germany": "germania alemania allemagne deutschland", "England": "inghilterra inglaterra angleterre",
           "Portugal": "portogallo", "Netherlands": "olanda paesi bassi holanda pays-bas niederlande", "Belgium": "belgio belgica belgique belgien", "Croatia": "croazia croacia croatie kroatien",
           "Switzerland": "svizzera suiza suisse schweiz", "Austria": "autriche osterreich", "Poland": "polonia pologne polen", "Sweden": "svezia suecia suede schweden", "Norway": "norvegia noruega norvege norwegen",
           "Denmark": "danimarca dinamarca danemark", "Greece": "grecia grece griechenland", "Türkiye": "turchia turquia turquie turkei", "Scotland": "scozia escocia ecosse schottland", "Wales": "galles gales wales",
           "Ukraine": "ucraina ucrania", "Romania": "rumania roumanie rumanien", "Serbia": "serbie serbien", "Hungary": "ungheria hungria hongrie ungarn", "Czechia": "repubblica ceca chequia tchequie tschechien"}
OFF = ("STATUS_POSTPONED", "STATUS_CANCELED", "STATUS_ABANDONED")
TEAMS = []  # l'elenco si scarica una volta sola


def plain(s): return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c))


def all_teams():
    if not TEAMS:
        out = []
        for l in LEAGUES:
            try:
                for a in core.get_json(f"{BASE}{l}/teams")["sports"][0]["leagues"][0]["teams"]:
                    t = a["team"]
                    out.append({"id": str(t["id"]), "name": t["displayName"], "league": l})
            except (OSError, ValueError, KeyError, IndexError):
                continue
        if not out:
            raise OSError("elenco non disponibile")
        TEAMS.extend(out)
    return TEAMS


def read_event(e, slug=""):
    """Una partita, uguale da qualunque elenco arrivi."""
    g = e["competitions"][0]
    s = e.get("status") or g["status"]
    side = {}
    for c in g["competitors"]:
        t, v = c["team"], c.get("score")
        logo = t.get("logo") or next((x["href"] for x in t.get("logos") or []), "")
        v = v.get("displayValue") if isinstance(v, dict) else v
        side[c["homeAway"]] = {"id": str(t["id"]), "name": t.get("shortDisplayName") or t["displayName"], "logo": logo, "score": int(v) if str(v or "").isdigit() else 0}
    at = datetime.strptime(e["date"].replace("Z", "+0000"), "%Y-%m-%dT%H:%M%z").timestamp()
    return {"id": str(e["id"]), "at": at, "slug": (e.get("league") or {}).get("slug") or slug, "home": side["home"], "away": side["away"], "fixed": e.get("timeValid", True),
            "state": s["type"]["state"], "what": s["type"]["name"], "clock": s.get("displayClock") or ""}


def read_events(d, slug=""):
    out = []
    for e in d.get("events") or []:
        try:
            out.append(read_event(e, slug))
        except (KeyError, ValueError, IndexError, TypeError):
            continue
    return sorted(out, key=lambda a: a["at"])


class Matches(Source):
    """data: {id squadra: {next, last, live, error}}. Mezz'ora tra un giro e l'altro; venti secondi mentre si gioca."""

    def __init__(self, app):
        super().__init__()
        self.app, self.data, self.logos, self.fresh = app, {}, {}, {}

    def logo(self, url):
        """Prima lo stemma per gli sfondi scuri, poi quello normale."""
        if not url.startswith("https://a.espncdn.com/") or url in self.logos:
            return
        for u in dict.fromkeys((url.replace("/soccer/500/", "/soccer/500-dark/"), url)):
            try:
                with urllib.request.urlopen(u, timeout=10) as r:
                    im = QImage.fromData(r.read(3_000_000))
            except (OSError, ValueError):
                continue
            if not im.isNull():
                self.logos[url] = im.scaled(120, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                return

    def plan(self, team):
        """Le partite che vengono, l'ultima giocata e quella in corso."""
        i, mine = team["id"], lambda e: team["id"] in (e["home"]["id"], e["away"]["id"])
        coming = read_events(core.get_json(f"{BASE}all/teams/{i}/schedule?fixture=true"))
        played = read_events(core.get_json(f"{BASE}all/teams/{i}/schedule"))
        live = None
        if team["league"] in LEAGUES:
            now = [e for e in read_events(core.get_json(f"{BASE}{team['league']}/scoreboard"), team["league"]) if mine(e)]
            live = next((e for e in now if e["state"] == "in"), None)
        live = live or next((e for e in coming if e["state"] == "in"), None)
        done = [e for e in played if e["state"] == "post" and e["what"] not in OFF]
        return {"next": [e for e in coming if e["state"] == "pre" and e["at"] > time.time() - 3 * 3600][:6], "last": done[-1] if done else None, "live": live, "error": ""}

    @staticmethod
    def day(at):
        """Gli elenchi di ESPN vanno per giorni americani."""
        return datetime.fromtimestamp(at, ZoneInfo("America/New_York")).strftime("%Y%m%d")

    def follow(self, d):
        """Mentre si gioca: si rilegge solo quella partita."""
        e = d["live"] or d["next"][0]
        new = next((x for x in read_events(core.get_json(f"{BASE}{e['slug'] or 'all'}/scoreboard?dates={self.day(e['at'])}"), e["slug"]) if x["id"] == e["id"]), None)
        if not new:
            return d
        if new["state"] == "in":
            return {**d, "live": new, "next": [x for x in d["next"] if x["id"] != new["id"]], "error": ""}
        if new["state"] == "post":
            return {**d, "live": None, "last": new, "next": [x for x in d["next"] if x["id"] != new["id"]], "error": ""}
        return d

    @staticmethod
    def hot(d):
        """Si gioca adesso, o manca poco."""
        return bool(d and (d["live"] or d["next"] and d["next"][0]["at"] - 600 < time.time() < d["next"][0]["at"] + 3 * 3600))

    def run(self):
        while self.alive():
            new = {}
            for w in list(self.app.cfg.data["widgets"]):
                t = w["opts"].get("team") if w["kind"] == "squadra" else None
                if not t or t["id"] in new:
                    continue
                d = self.data.get(t["id"])
                try:
                    if self.hot(d):
                        d = self.follow(d)
                    if not d or d["error"] or time.time() - self.fresh.get(t["id"], 0) > 1800 and not d["live"]:
                        d = self.plan(t)
                        self.fresh[t["id"]] = time.time()
                    d = {**d, "error": ""}
                except (OSError, ValueError, KeyError) as e:
                    d = {**(d or {"next": [], "last": None, "live": None}), "error": repr(e)}
                new[t["id"]] = d
            self.push(new)
            for d in new.values():
                for e in [d["live"], d["last"]] + d["next"][:5]:
                    if e:
                        self.logo(e["home"]["logo"])
                        self.logo(e["away"]["logo"])
            self.push(new)
            self.wait(20 if any(self.hot(d) for d in new.values()) else 60)


SOURCES = {"squadra": Matches}


class TeamPick(QWidget):
    def __init__(self, app, slot):
        super().__init__()
        from main import label
        self.slot, self.teams, self.label = slot, None, label
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText(T("Scrivi il nome, per esempio Genoa"))
        self.edit.setClearButtonEnabled(True)
        self.edit.textEdited.connect(lambda _: (slot(None), self.show_found()))
        v.addWidget(self.edit)
        self.box = QVBoxLayout()
        self.box.setSpacing(6)
        v.addLayout(self.box)
        v.addStretch()
        self.setMinimumHeight(330)
        self.show_found()
        app.later.go(all_teams, self.got)
        QTimer.singleShot(0, self, self.edit.setFocus)

    def got(self, teams):
        try:
            self.teams = teams or []
            self.show_found()
        except RuntimeError:  # finestra gia' chiusa
            pass

    def show_found(self):
        from main import button, clear
        clear(self.box)
        q = plain(self.edit.text().strip())
        if self.teams is None or len(q) < 2:
            self.box.addWidget(self.label(T("Carico le squadre…" if self.teams is None else "Ci sono le squadre dei principali campionati europei, la Serie B e le nazionali."), "dim", True))
            return
        found = sorted((a for a in self.teams if q in plain(a["name"] + " " + NATIONS.get(a["name"], ""))), key=lambda a: (not plain(a["name"]).startswith(q), list(LEAGUES).index(a["league"]), a["name"]))[:5]
        if not found:
            self.box.addWidget(self.label(T("Connessione assente. Controlla internet e riprova." if not self.teams else "Nessuna squadra con questo nome"), "dim", True))
        for i, a in enumerate(found):
            b = button(f"{a['name']}   {T(LEAGUES[a['league']])}", "result")
            b.setCheckable(True)
            b.setAutoExclusive(True)
            b.setAutoDefault(False)
            b.setChecked(i == 0)
            b.clicked.connect(lambda _=False, a=a: self.slot(dict(a)))
            self.box.addWidget(b)
        if found:
            self.slot(dict(found[0]))


def when(at, fixed=True, long=True):
    t, n = datetime.fromtimestamp(at), datetime.now()
    k = (t.date() - n.date()).days
    dot = "." if i18n.lang() == "de" else ""
    d = T("Oggi") if k == 0 else T("Domani") if k == 1 else f"{i18n.day(t.weekday())[:3].capitalize()} {t.day}{dot} {i18n.month(t.month - 1) if long else i18n.month(t.month - 1)[:3]}"
    return d, t.strftime("%H:%M") if fixed else "–"


def cup(e): return T(LEAGUES.get(e["slug"]) if e["slug"] in LEAGUES and e["slug"] != "uefa.nations" else CUPS.get(e["slug"], ""))


class Squadra(Kind):
    id, name = "squadra", "La tua squadra"
    desc = "La prossima partita e il risultato in diretta. Al gol si illumina."
    words = "calcio partita risultato gol serie a campionato champions genoa juventus inter milan"
    accent, sizes, source, moves = "#3DDC68", ("m", "l"), "squadra", True
    options = [Opt("sound", "Suono quando segna", "bool", False)]

    def defaults(self): return {**super().defaults(), "team": None}

    def title(self, o): return o["team"]["name"] if o.get("team") else T(self.name)

    def size(self, o): return (340, 186) if o["size"] == "m" else (360, 412)

    def steps(self, app, o, put):
        return [(T("Per quale squadra tifi?"), TeamPick(app, lambda t: put("team", t)), lambda: bool(o.get("team")))]

    def menu(self, act, o, st, app):
        def change():
            from main import Dialog
            d, new = Dialog(T("Per quale squadra tifi?"), 480), {}
            d.v.addWidget(TeamPick(app, lambda t: (new.update(t=t), d.ok.setEnabled(bool(t))) if hasattr(d, "ok") else None))
            d.buttons(T("Salva"), d.accept)
            d.ok.setEnabled(False)
            d.setWindowModality(Qt.ApplicationModal)
            if d.exec() and new.get("t"):
                o["team"] = new["t"]
                st.clear()
                app.cfg.save()
                app.sources["squadra"].send("now")
                app.refresh()
        return [(T("Cambia squadra"), change)], False

    @staticmethod
    def goals(o, d):
        """(partita, gol della tua squadra) in questo momento."""
        e = d and d.get("live")
        return (e["id"], e["home" if e["home"]["id"] == o["team"]["id"] else "away"]["score"]) if e else None

    def scored(self, o, st, d):
        """Vero nel momento in cui la tua squadra segna: stessa partita, un gol in piu'."""
        old, new = st.get("goals"), self.goals(o, d)
        st["goals"] = new or old
        return bool(old and new and old[0] == new[0] and new[1] > old[1])

    def tick(self, o, st, app):
        if o.get("team") and self.scored(o, st, (app.sources["squadra"].data or {}).get(o["team"]["id"])):
            st["flash"] = time.monotonic()
            if o["sound"]:
                core.play("gol", lambda: core.tune([(523, 0), (659, .12), (784, .24), (1047, .36), (784, .56), (1047, .68)], 2.0))
        return False

    def frame(self, o, st, app): return time.monotonic() - st.get("flash", -99) < 12

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        t = time.monotonic() - ctx.state.get("flash", -99)
        lit = t < 11.8
        glow = abs((t * 1.4) % 2 - 1) if lit else 0
        c = QColor(o["accent"])
        card(p, w, h, o, "#1F6B3A" if lit and glow > .5 else None)
        if lit:
            p.setBrush(Qt.NoBrush)
            q = QColor(c)
            q.setAlpha(90 + int(165 * glow))
            p.setPen(QPen(q, 4))
            p.drawRoundedRect(QRectF(2.5, 2.5, w - 5, h - 5), 11, 11)
        if ctx.preview:
            now = time.time()
            side = lambda n, col, s=0: {"id": n, "name": n, "logo": "", "tone": col, "score": s}
            a, b = side("Rossoblù", "#C8324A"), side("Biancoverdi", "#3E9B4F")
            e = {"id": "1", "at": now, "slug": "ita.1", "home": {**a, "score": 2}, "away": {**b, "score": 1}, "state": "in", "what": "", "clock": "67'", "fixed": True}
            d = {"live": e, "error": "", "last": None, "next": [{**e, "at": now + 86400 * k, "home": x, "away": y, "state": "pre"} for k, x, y in
                                                              ((5, side("Gialloneri", "#E5B93C"), a), (12, a, side("Azzurri", "#4CA3FF")), (19, side("Granata", "#8B2F3C"), a), (26, a, side("Viola", "#8E5BD6")))]}
        else:
            d = (ctx.source("squadra") or {}).get((o.get("team") or {}).get("id"))
        if not d or d["error"] and not (d["next"] or d["last"] or d["live"]):
            text(p, 18, 12, w - 36, 22, self.title(o), 15, 600)
            text(p, 18, 42, w - 36, 20, T("Nessuna connessione, riprovo tra poco" if d else "Cerco le partite…"), 13, color=DIM)
            return
        last = d["last"] if d["last"] and time.time() - d["last"]["at"] < 5 * 3600 else None  # appena finita: resta in vista
        e = d["live"] or last or (d["next"] or [d["last"]])[0]
        if not e:
            text(p, 18, 12, w - 36, 22, self.title(o), 15, 600)
            text(p, 18, 42, w - 36, 20, T("Nessuna partita in programma"), 13, color=DIM)
            return
        text(p, 18, 12, 190, 20, cup(e), 13, 600, DIM)
        if e["state"] == "in":
            s = T("GOL!") if lit else T("In diretta")
            pw = 74
            pill(p, w - 14 - pw, 11, pw, 22, s, QColor("#E5343F") if not lit else c, INK if not lit else QColor("#101216"), 12, 700, 6)
        elif e["state"] == "post":
            text(p, w - 128, 12, 110, 20, T("Finita"), 13, color=DIM, align=R)
        self.match(p, w, e, ctx, c)
        if o["size"] == "l":
            y = 192
            p.setPen(QPen(FAINT, 1))
            p.drawLine(18, y, w - 18, y)
            rest = [x for x in d["next"] if x is not e]
            text(p, 18, y + 8, w - 36, 20, T("Prossime partite"), 13, 600)
            for i, x in enumerate(rest[:4]):
                yy = y + 34 + 45 * i
                a, b = when(x["at"], x["fixed"], False)
                pill(p, 14, yy, w - 28, 40, "", QColor(255, 255, 255, 16), r=7)
                text(p, 24, yy + 3, 90, 18, a, 12, 600)
                text(p, 24, yy + 19, 90, 17, b, 12, color=DIM)
                self.badge(p, 116, yy + 9, 22, x["home"], ctx)
                text(p, 142, yy, 76, 40, x["home"]["name"], 13)
                self.badge(p, 226, yy + 9, 22, x["away"], ctx)
                text(p, 252, yy, w - 252 - 18, 40, x["away"]["name"], 13)
            if not rest:
                text(p, 18, y + 34, w - 36, 20, T("Nessuna partita in programma"), 13, color=DIM)

    def match(self, p, w, e, ctx, c):
        for x, a in ((18, e["home"]), (w - 18 - 96, e["away"])):
            self.badge(p, x + 22, 44, 52, a, ctx)
            text(p, x - 6, 100, 108, 20, a["name"], 14, 600, align=C)
        mid = w / 2
        if e["state"] == "pre" or e["what"] in OFF:
            late = e["what"] in OFF
            a, b = when(e["at"], e["fixed"])
            text(p, mid - 60, 48, 120, 40, T("Rinviata") if late else b, 18 if late else 30, 700, align=C)
            text(p, 18, 134, w - 36, 22, a, 15, 600, c, C)
        else:
            text(p, mid - 60, 44, 120, 50, f"{e['home']['score']} – {e['away']['score']}", 36, 700, align=C)
            s = "" if e["state"] == "post" else T("Intervallo") if e["what"] == "STATUS_HALFTIME" else e["clock"]
            text(p, mid - 60, 92, 120, 22, s, 14, 600, c, C)
            text(p, 18, 134, w - 36, 22, " · ".join(when(e["at"])), 13, color=DIM, align=C)

    @staticmethod
    def badge(p, x, y, s, a, ctx):
        im = None if ctx.preview else ctx.app.sources["squadra"].logos.get(a["logo"])
        if im:
            k = min(s / im.width(), s / im.height())
            p.save()
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawImage(QRectF(x + (s - im.width() * k) / 2, y + (s - im.height() * k) / 2, im.width() * k, im.height() * k), im)
            p.restore()
        else:
            pill(p, x, y, s, s, a["name"][:1], QColor(a.get("tone", "#5A6272")), INK, round(s * .5), 700, s / 2)


KIND = Squadra()


def check():
    e = {"id": 9, "date": "2027-01-02T11:30Z", "league": {"slug": "ita.1"}, "competitions": [{"status": {"type": {"state": "in", "name": "X"}, "displayClock": "10'"}, "competitors": [
        {"homeAway": "home", "score": {"displayValue": "1"}, "team": {"id": 2925, "displayName": "Cagliari", "logos": [{"href": "https://a"}]}},
        {"homeAway": "away", "score": "0", "team": {"id": "3263", "displayName": "Genoa", "logo": "https://b"}}]}]}
    a = read_events({"events": [e, {"rotta": 1}]})
    assert len(a) == 1 and a[0]["home"]["score"] == 1 and a[0]["at"] == datetime(2027, 1, 2, 11, 30, tzinfo=timezone.utc).timestamp(), a
    o, st, d = {"team": {"id": "3263"}}, {}, {"live": a[0]}
    assert not KIND.scored(o, st, d)
    a[0]["home"]["score"] = 2
    assert not KIND.scored(o, st, d), "ha segnato l'altra"
    a[0]["away"]["score"] = 1
    assert KIND.scored(o, st, d) and not KIND.scored(o, st, d), "gol"
