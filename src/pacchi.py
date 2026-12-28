"""Widget Store - Pacchi: gli articoli Amazon in arrivo, con foto e data. Il PC legge da solo le mail di Amazon in Gmail: nessun server in mezzo."""
import email, email.header, email.utils, html, imaplib, re, threading, time, urllib.request
from datetime import date, timedelta

from PySide6.QtCore import QRectF, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QImage, QPainter, QPainterPath
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

import i18n, store
from i18n import T
from sources import Source
from widgets import C, DIM, FAINT, INK, R, Kind, Opt, card, paragraph, text

VERSION = "2.0.0"
MIN = "2.0.0"
PAGE = "https://myaccount.google.com/apppasswords"
P1 = "Chi vede le tue email: solo tu. Il widget gira sul tuo PC e si collega direttamente ai server di Google con una connessione cifrata. Le email non passano da nessun server di Smart Web Tools, e noi non possiamo leggerle."
P2 = "Cosa legge: solo le email che arrivano da Amazon negli ultimi 45 giorni, per trovare articoli, foto, date e numeri d'ordine. Delle altre non apre niente. Non invia, non sposta, non cancella e non segna niente come letto."
P3 = "Cosa salva: il tuo indirizzo Gmail e la password per le app, solo su questo PC. La password viene cifrata da Windows. Gli ordini restano in memoria e spariscono chiudendo il programma."
P4 = "Le foto degli articoli vengono scaricate dal server delle immagini di Amazon, come quando apri l'email."
P5 = "Come togliere tutto: elimini il widget e indirizzo e password spariscono dal PC. Puoi anche revocare la password quando vuoi dalla stessa pagina di Google in cui l'hai creata."
TEXTS = {
    "Pacchi in arrivo": ("Incoming parcels", "Colis en route", "Paquetes en camino", "Pakete unterwegs"),
    "Gli articoli Amazon in arrivo, con foto e data. Quando arrivano, spariscono da soli.": ("Your incoming Amazon items, with photo and date. They disappear once delivered.", "Vos articles Amazon en route, avec photo et date. Ils disparaissent une fois livrés.", "Tus artículos de Amazon en camino, con foto y fecha. Desaparecen al entregarse.", "Deine Amazon-Artikel unterwegs, mit Foto und Datum. Nach der Lieferung verschwinden sie."),
    "amazon ordini spedizione consegna corriere tracciamento gmail": ("amazon orders shipping delivery courier tracking gmail", "amazon commandes livraison colis suivi gmail", "amazon pedidos envío entrega seguimiento gmail", "amazon bestellungen versand lieferung verfolgung gmail"),
    "Collega le email di Amazon": ("Connect your Amazon emails", "Connecter vos e-mails Amazon", "Conecta tus correos de Amazon", "Amazon-E-Mails verbinden"),
    "Accetto l'informativa privacy": ("I accept the privacy notice", "J’accepte la politique de confidentialité", "Acepto el aviso de privacidad", "Ich akzeptiere den Datenschutzhinweis"),
    "Usa quella del widget Gmail": ("Use the one from the Gmail widget", "Utiliser celui du widget Gmail", "Usar la del widget Gmail", "Das aus dem Gmail-Widget verwenden"),
    P1: ("Who sees your emails: only you. The widget runs on your PC and connects directly to Google's servers over an encrypted connection. Emails never pass through any Smart Web Tools server, and we cannot read them.", "Qui voit vos e-mails : vous seul. Le widget fonctionne sur votre PC et se connecte directement aux serveurs de Google par une connexion chiffrée. Les e-mails ne passent par aucun serveur de Smart Web Tools.", "Quién ve tus correos: solo tú. El widget funciona en tu PC y se conecta directamente a los servidores de Google con una conexión cifrada. Los correos no pasan por ningún servidor de Smart Web Tools.", "Wer deine E-Mails sieht: nur du. Das Widget läuft auf deinem PC und verbindet sich verschlüsselt direkt mit den Google-Servern. Die E-Mails laufen über keinen Server von Smart Web Tools."),
    P2: ("What it reads: only emails from Amazon in the last 45 days, to find items, photos, dates and order numbers. It opens nothing else. It never sends, moves, deletes or marks anything as read.", "Ce qu’il lit : uniquement les e-mails d’Amazon des 45 derniers jours, pour trouver articles, photos, dates et numéros de commande. Il n’ouvre rien d’autre, n’envoie, ne déplace, ne supprime et ne marque rien comme lu.", "Qué lee: solo los correos de Amazon de los últimos 45 días, para encontrar artículos, fotos, fechas y números de pedido. No abre nada más. No envía, no mueve, no borra y no marca nada como leído.", "Was es liest: nur E-Mails von Amazon aus den letzten 45 Tagen, um Artikel, Fotos, Daten und Bestellnummern zu finden. Andere öffnet es nicht. Es sendet, verschiebt, löscht oder markiert nichts."),
    P3: ("What it saves: your Gmail address and the app password, only on this PC. The password is encrypted by Windows. Orders stay in memory and disappear when you close the program.", "Ce qu’il enregistre : votre adresse Gmail et le mot de passe d’application, uniquement sur ce PC. Le mot de passe est chiffré par Windows. Les commandes restent en mémoire.", "Qué guarda: tu dirección de Gmail y la contraseña de aplicación, solo en este PC. Windows cifra la contraseña. Los pedidos quedan en memoria y desaparecen al cerrar el programa.", "Was es speichert: deine Gmail-Adresse und das App-Passwort, nur auf diesem PC, von Windows verschlüsselt. Bestellungen bleiben im Arbeitsspeicher."),
    P4: ("Item photos are downloaded from Amazon's image server, as when you open the email.", "Les photos sont téléchargées depuis le serveur d’images d’Amazon, comme à l’ouverture de l’e-mail.", "Las fotos se descargan del servidor de imágenes de Amazon, como al abrir el correo.", "Artikelfotos werden vom Bildserver von Amazon geladen, wie beim Öffnen der E-Mail."),
    P5: ("How to remove everything: delete the widget and the address and password disappear from the PC. You can also revoke the password at any time on the same Google page.", "Comment tout supprimer : supprimez le widget, l’adresse et le mot de passe disparaissent du PC. Vous pouvez aussi révoquer le mot de passe sur la même page Google.", "Cómo quitarlo todo: elimina el widget y la dirección y la contraseña desaparecen del PC. También puedes revocar la contraseña en la misma página de Google.", "So entfernst du alles: Lösche das Widget, dann verschwinden Adresse und Passwort. Du kannst das Passwort auch auf derselben Google-Seite widerrufen."),
    "Cerco i tuoi pacchi…": ("Looking for your parcels…", "Recherche de vos colis…", "Buscando tus paquetes…", "Deine Pakete werden gesucht…"),
    "Nessun pacco in arrivo": ("No parcels on the way", "Aucun colis en route", "Ningún paquete en camino", "Keine Pakete unterwegs"),
    "In consegna": ("Out for delivery", "En livraison", "En reparto", "In Zustellung"),
    "Domani": ("Tomorrow", "Demain", "Mañana", "Morgen"),
    "In ritardo": ("Delayed", "En retard", "Con retraso", "Verspätet"),
    "Ordinato": ("Ordered", "Commandé", "Pedido", "Bestellt"),
    "Spedito": ("Shipped", "Expédié", "Enviado", "Versandt"),
    "Consegnato": ("Delivered", "Livré", "Entregado", "Zugestellt"),
    "Layout": ("Layout", "Disposition", "Diseño", "Anordnung"),
    "A file": ("Grid", "En grille", "En filas", "Raster"),
    "Elenco": ("List", "Liste", "Lista", "Liste"),
    "Stato consegna in grassetto": ("Delivery status in bold", "Statut de livraison en gras", "Estado de entrega en negrita", "Lieferstatus fett"),
    "arriva il": ("arrives on", "arrive le", "llega el", "kommt am"),
    "arriva": ("arrives", "arrive", "llega", "kommt"),
    "Traccia il pacco": ("Track parcel", "Suivre le colis", "Seguir el paquete", "Paket verfolgen"),
    "Togli dal widget": ("Remove from widget", "Retirer du widget", "Quitar del widget", "Aus dem Widget entfernen"),
    "Cuffie senza fili": ("Wireless headphones", "Casque sans fil", "Auriculares inalámbricos", "Kabellose Kopfhörer"),
    "Lampada da scrivania": ("Desk lamp", "Lampe de bureau", "Lámpara de escritorio", "Schreibtischlampe"),
    "Zaino da viaggio": ("Travel backpack", "Sac à dos de voyage", "Mochila de viaje", "Reiserucksack"),
    "Libro di cucina": ("Cookbook", "Livre de cuisine", "Libro de cocina", "Kochbuch"),
    "Funziona solo con Gmail e richiede la verifica in due passaggi attiva.": ("Works only with Gmail and requires 2-Step Verification to be on.", "Fonctionne uniquement avec Gmail et exige la validation en deux étapes activée.", "Funciona solo con Gmail y requiere la verificación en dos pasos activada.", "Funktioniert nur mit Gmail und erfordert die Bestätigung in zwei Schritten."),
    "Crea una password per le app": ("Create an app password", "Créez un mot de passe d’application", "Crea una contraseña de aplicación", "App-Passwort erstellen"),
    "Apri la pagina delle password per le app di Google, con il pulsante qui sotto.": ("Open Google's app passwords page with the button below.", "Ouvrez la page des mots de passe d’application de Google avec le bouton ci-dessous.", "Abre la página de contraseñas de aplicación de Google con el botón de abajo.", "Öffne mit der Schaltfläche unten die Seite für App-Passwörter von Google."),
    "Scrivi un nome, per esempio Window Widget, e premi Crea.": ("Type a name, for example Window Widget, and press Create.", "Saisissez un nom, par exemple Window Widget, puis cliquez sur Créer.", "Escribe un nombre, por ejemplo Window Widget, y pulsa Crear.", "Gib einen Namen ein, zum Beispiel Window Widget, und klicke auf Erstellen."),
    "Copia la password di 16 lettere che compare: la incollerai nella prossima schermata.": ("Copy the 16-letter password that appears: you will paste it on the next screen.", "Copiez le mot de passe de 16 lettres affiché : vous le collerez à l’écran suivant.", "Copia la contraseña de 16 letras que aparece: la pegarás en la siguiente pantalla.", "Kopiere das angezeigte Passwort mit 16 Buchstaben: Du fügst es im nächsten Schritt ein."),
    "Se la pagina dice che non è disponibile, attiva prima la verifica in due passaggi.": ("If the page says it is not available, turn on 2-Step Verification first.", "Si la page indique que ce n’est pas disponible, activez d’abord la validation en deux étapes.", "Si la página dice que no está disponible, activa antes la verificación en dos pasos.", "Falls die Seite nicht verfügbar ist, aktiviere zuerst die Bestätigung in zwei Schritten."),
    "Apri la pagina di Google": ("Open the Google page", "Ouvrir la page Google", "Abrir la página de Google", "Google-Seite öffnen"),
    "Informativa privacy": ("Privacy notice", "Politique de confidentialité", "Aviso de privacidad", "Datenschutzhinweis"),
    "Il tuo indirizzo Gmail": ("Your Gmail address", "Votre adresse Gmail", "Tu dirección de Gmail", "Deine Gmail-Adresse"),
    "La password per le app, 16 lettere": ("The app password, 16 letters", "Le mot de passe d’application, 16 lettres", "La contraseña de aplicación, 16 letras", "Das App-Passwort, 16 Buchstaben"),
    "Non usare la password normale di Google: qui serve quella di 16 lettere.": ("Do not use your normal Google password: you need the 16-letter one here.", "N’utilisez pas votre mot de passe Google habituel : il faut celui de 16 lettres.", "No uses tu contraseña normal de Google: aquí hace falta la de 16 letras.", "Nicht dein normales Google-Passwort verwenden: Hier wird das mit 16 Buchstaben gebraucht."),
    "Controllo la password…": ("Checking the password…", "Vérification du mot de passe…", "Comprobando la contraseña…", "Passwort wird geprüft…"),
    "Google non accetta questo indirizzo o questa password. Ricontrollali.": ("Google does not accept this address or password. Check them again.", "Google refuse cette adresse ou ce mot de passe. Vérifiez-les.", "Google no acepta esta dirección o contraseña. Revísalas.", "Google akzeptiert diese Adresse oder dieses Passwort nicht. Bitte prüfen."),
    "Password non più valida. Rimuovi il widget e aggiungilo di nuovo.": ("Password no longer valid. Remove the widget and add it again.", "Mot de passe plus valable. Supprimez le widget et ajoutez-le de nouveau.", "La contraseña ya no es válida. Quita el widget y añádelo de nuevo.", "Passwort nicht mehr gültig. Entferne das Widget und füge es neu hinzu."),
    "Inserisci la password di Google": ("Enter the password from Google", "Saisissez le mot de passe de Google", "Introduce la contraseña de Google", "Passwort von Google eingeben"),
}
AMAZON = re.compile(r"amazon\.(it|com|de|fr|es|nl|be|pl|se|ie|ca|com\.be|co\.uk|com\.au|com\.mx|com\.br|co\.jp|in)")
STAGES = [("done", r"consegnat[oiae]|delivered|livr[ée]|zugestellt|geliefert|entregado"), ("near", r"in consegna|out for delivery|en cours de livraison|in zustellung|en reparto"),
          ("sent", r"spedit[oiae]|shipped|dispatched|exp[ée]di[ée]|versandt|versendet|enviado"), ("new", r"ordinat[oiae]|ordered|command[ée]|bestellt|pedido"),
          ("gone", r"annullat|cancel|annul|storniert")]
ARRIVES = re.compile(r"(in arrivo|arrivo|nuova data|arriving|arrives|now arriving|arriv[ée]e?|livraison|ankunft|lieferung|zustellung|llega|entrega)\b(.*)", re.I)
TODAY, NEXT = ("oggi", "today", "aujourd", "heute", "hoy"), ("domani", "tomorrow", "demain", "morgen", "mañana")


STAY = 600  # i consegnati restano in vista dieci minuti
STEPS = {"new": .1, "sent": .4, "near": .75, "done": 1.0}
NAMES = {"new": "Ordinato", "sent": "Spedito", "near": "In consegna", "done": "Consegnato"}


def clean_password(s): return re.sub(r"\s", "", s)


def words_of(raw):
    """Le intestazioni arrivano codificate: «=?UTF-8?B?...» torna testo normale."""
    out = ""
    for s, enc in email.header.decode_header(raw or ""):
        if isinstance(s, bytes):
            try:
                s = s.decode(enc or "utf-8", "replace")
            except LookupError:
                s = s.decode("latin-1", "replace")
        out += s
    return " ".join(out.split())


def stage_of(subject):
    """Lo stato e' la prima parola dell'oggetto: «Spedito: "Mouse..."»."""
    s = subject.lower().lstrip(" \"“”")
    return next((k for k, r in STAGES if re.match(r, s)), "gone" if re.search(STAGES[4][1], s) and re.search(r"\d{3}-\d{7}-\d{7}", s) else "")


def when(s, sent):
    """«domenica», «oggi», «15 - 17 dicembre», «December 15» -> la data vera, partendo dal giorno dell'email."""
    s = s.lower()
    if any(w in s for w in TODAY):
        return sent
    if any(re.search(rf"\b{w}\b", s) for w in NEXT):
        return sent + timedelta(1)
    found = []
    for names in i18n.MONTHS.values():
        for n, m in enumerate(names.lower().split()):
            r = rf"(?:{re.escape(m)}|{re.escape(m[:3])})\b\.?"
            x = list(re.finditer(rf"(\d{{1,2}})\.?\s*(?:de\s+)?{r}", s)) or list(re.finditer(rf"\b{r}\s*(\d{{1,2}})\b(?!:)", s))
            found += [(int(a.group(1)), n + 1) for a in x]
    for d, m in found[-1:]:
        for y in (sent.year, sent.year + 1):
            try:
                t = date(y, m, d)
            except ValueError:
                continue
            if t >= sent - timedelta(30):
                return t
    for names in i18n.DAYS.values():
        for n, w in enumerate(names.lower().split()):
            if re.search(rf"\b{re.escape(w)}\b", s):
                return sent + timedelta((n - sent.weekday() - 1) % 7 + 1)
    return None


def read_mail(raw):
    """Un'email di Amazon -> stato, ordine, spedizione, data prevista e articoli. None se non serve."""
    m = email.message_from_bytes(raw)
    host = email.utils.parseaddr(str(m["From"] or ""))[1].lower().rpartition("@")[2]
    if not AMAZON.fullmatch(host):
        return None
    subject = words_of(m["Subject"])
    stage = stage_of(subject)
    if not stage:
        return None
    plain = page = ""
    for part in m.walk():
        kind = part.get_content_type()
        if kind in ("text/plain", "text/html"):
            body = part.get_payload(decode=True) or b""
            try:
                s = body.decode(part.get_content_charset() or "utf-8", "replace")
            except LookupError:
                s = body.decode("utf-8", "replace")
            if kind == "text/plain":
                plain = plain or s
            else:
                page = page or s
    if not plain:
        plain = html.unescape(re.sub(r"<[^>]+>", "\n", re.sub(r"(?s)<(style|script).*?</\1>", "", page)))
    order = re.search(r"\b[\dD]\d{2}-\d{7}-\d{7}\b", plain + " " + subject)
    if not order:
        return None
    t = email.utils.parsedate_to_datetime(m["Date"]).astimezone()
    due = None
    for line in plain.splitlines():
        x = ARRIVES.match(line.strip())
        due = due or (when(x.group(2), t.date()) if x else None)
    items = {}
    for tag in re.findall(r"<img\b[^>]*>", page):
        if "productImage" in tag:
            src, alt = re.search(r'src="([^"]+)"', tag), re.search(r'alt="([^"]*)"', tag)
            u = html.unescape(src.group(1)) if src else ""
            pic = re.match(r"https://m\.media-amazon\.com/images/I/([\w+%-]+)\.", u)
            name = " ".join(html.unescape(alt.group(1)).split()) if alt else ""
            if name or pic:
                items[pic.group(1) if pic else name] = name
    ship = re.search(r"shipmentId=([\w-]+)", plain)
    return {"stage": stage, "order": order.group(0), "ship": ship.group(1) if ship else "", "due": due, "at": t.timestamp(), "items": items, "host": host}


def parcels(mails, today):
    """Mette in fila le email e tiene solo quello che deve ancora arrivare."""
    have = {}
    for m in sorted(mails, key=lambda a: a["at"]):
        mine = [k for k in have if k[0] == m["order"]]
        keys = [(m["order"], i) for i in m["items"]]
        if m["stage"] in ("done", "gone"):
            for k in [k for k in mine if k in keys] or mine:
                if m["stage"] == "gone":
                    del have[k]
                else:
                    have[k].update(stage="done", at=m["at"])
            continue
        for k in keys or mine:
            old = have.get(k, {})
            have[k] = {"id": "/".join(k), "pic": k[1], "name": m["items"].get(k[1]) or old.get("name", ""), "order": m["order"], "ship": m["ship"] or old.get("ship", ""),
                       "stage": m["stage"], "due": m["due"] or old.get("due"), "at": m["at"], "host": m["host"]}
    now = time.time()
    have = {k: a for k, a in have.items() if a["stage"] != "done" or now - a["at"] < STAY}
    live = [a for a in have.values() if (today - a["due"]).days <= 10 if a["due"]] + [a for a in have.values() if not a["due"] and now - a["at"] < 30 * 86400]
    return sorted(live, key=lambda a: (a["due"] or date.max, a["name"]))


class Box:
    """La casella, aperta in sola lettura."""

    def __init__(self, mail, password):
        self.seen, self.c = {}, imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=30)
        try:
            self.c.login(mail, password)
        except BaseException:
            self.close()
            raise

    def folder(self):
        """«Tutti i messaggi», cosi' si trovano anche le email archiviate. Il nome cambia con la lingua, il segno \\All no."""
        for r in self.c.list()[1] or []:
            x = re.match(rb'\((.*?)\) (?:"[^"]*"|NIL) (.+)', r) if isinstance(r, bytes) else None
            if x and b"\\All" in x.group(1):
                return x.group(2).decode("ascii")
        return "INBOX"

    def mails(self):
        ok, _ = self.c.select(self.folder(), readonly=True)
        if ok != "OK" and self.c.select("INBOX", readonly=True)[0] != "OK":
            raise OSError("casella non disponibile")
        ids = self.c.uid("SEARCH", "X-GM-RAW", '"from:amazon newer_than:45d"')[1][0].split()
        self.seen = {k: v for k, v in self.seen.items() if k in ids}
        todo = [i for i in ids if i not in self.seen]
        for n in range(0, len(todo), 40):
            _, rows = self.c.uid("FETCH", b",".join(todo[n:n + 40]).decode(), "(UID BODY.PEEK[HEADER.FIELDS (FROM SUBJECT)])")
            for i, r in enumerate(rows):
                if isinstance(r, tuple):
                    tail = rows[i + 1] if i + 1 < len(rows) and isinstance(rows[i + 1], bytes) else b""
                    uid, h = re.search(rb"UID (\d+)", r[0] + b" " + tail).group(1), email.message_from_bytes(r[1])
                    self.seen[uid] = None
                    if AMAZON.fullmatch(email.utils.parseaddr(str(h["From"] or ""))[1].lower().rpartition("@")[2]) and stage_of(words_of(h["Subject"])):
                        _, body = self.c.uid("FETCH", uid.decode(), "(BODY.PEEK[])")
                        raw = next((b[1] for b in body if isinstance(b, tuple)), b"")
                        try:
                            self.seen[uid] = read_mail(raw)
                        except (ValueError, TypeError):  # un'email strana non deve fermare le altre
                            pass
        return [a for a in self.seen.values() if a]

    def close(self):
        try:
            self.c.logout()
        except Exception:
            pass


class Locked(Exception):
    """La password salvata non si puo' aprire su questo PC."""


class Parcels(Source):
    """data: {indirizzo: {items, error}}. Controlla ogni cinque minuti."""

    def __init__(self, app):
        super().__init__()
        self.app, self.data, self.refused, self.boxes, self.pics = app, {}, set(), {}, {}

    def run(self):
        try:
            self.loop()
        finally:
            for b in self.boxes.values():
                b.close()
            self.boxes = {}

    def read(self, o):
        k = (o["mail"], o["secret"])
        if k in self.boxes:
            try:
                return self.boxes[k].mails()
            except (imaplib.IMAP4.error, OSError):
                self.boxes.pop(k).close()
        try:
            word = store.unseal(o["secret"])
        except (OSError, ValueError):
            raise Locked
        self.boxes[k] = Box(o["mail"], word)
        return self.boxes[k].mails()

    def photo(self, pic):
        if pic not in self.pics and re.fullmatch(r"[\w+%-]+", pic):
            try:
                with urllib.request.urlopen(f"https://m.media-amazon.com/images/I/{pic}._SS200_.jpg", timeout=10) as r:
                    self.pics[pic] = r.read(2_000_000)
            except (OSError, ValueError):
                pass  # si riprova al prossimo giro

    def loop(self):
        while self.alive():
            new, used = {}, set()
            for w in list(self.app.cfg.data["widgets"]):
                o = w["opts"]
                if w["kind"] != "pacchi" or not o.get("secret") or o["mail"] in new:
                    continue
                k, was = (o["mail"], o["secret"]), (self.data.get(o["mail"]) or {}).get("items", [])
                if k in self.refused:
                    new[o["mail"]] = {"items": [], "error": "login"}
                    continue
                used.add(k)
                try:
                    new[o["mail"]] = {"items": parcels(self.read(o), date.today()), "error": ""}
                except imaplib.IMAP4.abort:
                    new[o["mail"]] = {"items": was, "error": "net"}
                except (Locked, imaplib.IMAP4.error) as e:
                    if isinstance(e, Locked) or "AUTH" in str(e).upper() or "CREDENTIALS" in str(e).upper():
                        self.refused.add(k)
                        new[o["mail"]] = {"items": [], "error": "login"}
                    else:
                        new[o["mail"]] = {"items": was, "error": "net"}
                except OSError:
                    new[o["mail"]] = {"items": was, "error": "net"}
            for k in [k for k in self.boxes if k not in used]:
                self.boxes.pop(k).close()
            self.push(new)
            want = {a["pic"] for d in new.values() for a in d["items"]}
            self.pics = {k: v for k, v in self.pics.items() if k in want}
            for p in want:
                self.photo(p)
            self.push(new)
            end = time.monotonic() + (60 if any(d["error"] == "net" for d in new.values()) else 300)
            while self.alive() and time.monotonic() < end:
                if self.wait(max(.1, end - time.monotonic())):
                    break


SOURCES = {"pacchi": Parcels}


class Login(QWidget):
    """Indirizzo e password; prima di andare avanti li prova davvero."""
    done = Signal(str)

    def __init__(self, o, put, known=None):
        super().__init__()
        from main import button, label
        self.o, self.put, self.after = o, put, None
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        v.addWidget(label(T("Il tuo indirizzo Gmail"), "h3"))
        self.mail = QLineEdit()
        self.mail.setPlaceholderText("nome@gmail.com")
        v.addWidget(self.mail)
        v.addSpacing(8)
        v.addWidget(label(T("La password per le app, 16 lettere"), "h3"))
        self.word = QLineEdit()
        self.word.setEchoMode(QLineEdit.Password)
        v.addWidget(self.word)
        self.msg = label(T("Non usare la password normale di Google: qui serve quella di 16 lettere."), "dim", True)
        v.addWidget(self.msg)
        self.known = known  # chi ha gia' il widget Gmail non deve creare un'altra password
        if known:
            b = button(f"{T('Usa quella del widget Gmail')}: {known[0]}", "", self.same)
            b.setAutoDefault(False)
            v.addWidget(b)
        v.addStretch()
        for e in (self.mail, self.word):
            e.textChanged.connect(lambda _: put("mail", self.mail.text().strip()))
        self.done.connect(self.finish, Qt.QueuedConnection)

    def same(self):
        self.mail.setText(self.known[0])
        self.word.setText("x" * 16)

    def ready(self):
        return re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", self.mail.text().strip()) and re.fullmatch(r"[A-Za-z]{16}", clean_password(self.word.text()))

    def leave(self, after):
        self.after = after
        for e in (self.mail, self.word):  # niente modifiche mentre si controlla
            e.setEnabled(False)
        self.msg.setText(T("Controllo la password…"))
        mail, word = self.mail.text().strip(), clean_password(self.word.text())
        if self.known and mail == self.known[0] and word == "x" * 16:
            try:
                word = store.unseal(self.known[1])
            except (OSError, ValueError):
                pass
        self.real = word

        def run():
            try:
                Box(mail, word).close()
                r = ""
            except imaplib.IMAP4.error:
                r = "Google non accetta questo indirizzo o questa password. Ricontrollali."
            except Exception:
                r = "Connessione assente. Controlla internet e riprova."
            try:
                self.done.emit(r)
            except RuntimeError:  # finestra gia' chiusa
                pass
        threading.Thread(target=run, daemon=True).start()

    def finish(self, error):
        for e in (self.mail, self.word):
            e.setEnabled(True)
        if not error:
            try:
                self.put("secret", store.seal(self.real))
                self.word.clear()
                self.put("mail", self.mail.text().strip())
            except OSError as e:
                error = str(e)
        self.msg.setText(T(error))
        self.after(not error)


class Pacchi(Kind):
    id, name = "pacchi", "Pacchi in arrivo"
    desc = "Gli articoli Amazon in arrivo, con foto e data. Quando arrivano, spariscono da soli."
    words = "amazon ordini spedizione consegna corriere tracciamento gmail"
    accent, sizes, source, wheel, guide = "#F5A742", ("s", "m", "l"), "pacchi", True, True
    COLS, ROWS = {"s": 3, "m": 3, "l": 4}, {"s": 1, "m": 2, "l": 6}
    CW, CH, LH = 102, 146, 76
    LINES = {"s": 2, "m": 4, "l": 10}  # nell'elenco: un pacco per riga
    options = [Opt("layout", "Layout", "choice", "grid", [("grid", "A file"), ("list", "Elenco")]),
               Opt("bold", "Stato consegna in grassetto", "bool", False)]

    def defaults(self): return {**super().defaults(), "mail": "", "secret": "", "rows": 2, "hidden": []}

    def lines(self, o):
        if o["layout"] == "list":
            return max(2, min(o["rows"], self.LINES["l"])) if o["size"] == "l" else self.LINES[o["size"]]
        return max(1, min(o["rows"], 6)) if o["size"] == "l" else self.ROWS[o["size"]]

    def size(self, o):
        w = 20 + self.CW * self.COLS[o["size"]]
        return (w, 48 + self.LH * self.lines(o)) if o["layout"] == "list" else (w, 48 + self.CH * self.lines(o))

    def steps(self, app, o, put):
        from main import Switch, button, label, scroll
        inner, ok = QWidget(), {}
        v = QVBoxLayout(inner)
        v.setContentsMargins(0, 0, 14, 0)
        v.setSpacing(10)
        v.addWidget(label(T("Funziona solo con Gmail e richiede la verifica in due passaggi attiva."), "h3", True))
        v.addSpacing(6)
        v.addWidget(label(T("Crea una password per le app"), "h3"))
        for i, s in enumerate(("Apri la pagina delle password per le app di Google, con il pulsante qui sotto.", "Scrivi un nome, per esempio Window Widget, e premi Crea.",
                               "Copia la password di 16 lettere che compare: la incollerai nella prossima schermata.")):
            r = QLabel(f"<b>{i + 1}. {T(s)}</b>")
            r.setTextFormat(Qt.RichText)
            r.setWordWrap(True)
            v.addWidget(r)
        b = button(T("Apri la pagina di Google"), "", lambda: QDesktopServices.openUrl(QUrl(PAGE)))
        b.setAutoDefault(False)
        v.addWidget(b, 0, Qt.AlignLeft)
        v.addWidget(label(T("Se la pagina dice che non è disponibile, attiva prima la verifica in due passaggi."), "dim", True))
        v.addSpacing(10)
        v.addWidget(label(T("Informativa privacy"), "h3"))
        for s in (P1, P2, P3, P4, P5):
            v.addWidget(label(T(s), "dim", True))
        v.addStretch()
        s = scroll(inner)
        s.setFixedHeight(390)
        first = QWidget()
        f = QVBoxLayout(first)
        f.setContentsMargins(0, 0, 0, 0)
        f.setSpacing(12)
        f.addWidget(s)
        h = QHBoxLayout()
        h.setSpacing(12)
        h.addWidget(Switch(False, lambda on: (ok.update(on=on), put("mail", o["mail"])), T("Accetto l'informativa privacy")))
        h.addWidget(label(T("Accetto l'informativa privacy")), 1)
        f.addLayout(h)
        g = next((w["opts"] for w in app.cfg.data["widgets"] if w["kind"] == "gmail" and w["opts"].get("secret")), None)
        login = Login(o, put, (g["mail"], g["secret"]) if g else None)
        return [(T("Collega le email di Amazon"), first, lambda: ok.get("on")), (T("Inserisci la password di Google"), login, login.ready)]

    def scroll(self, st, step):
        a = st.get("top", 0)
        st["top"] = max(0, min(st.get("max", 0), a + step))
        return st["top"] != a

    @staticmethod
    def track(a):
        u = QUrl(f"https://www.{a['host']}/" + (f"progress-tracker/package?orderId={a['order']}&shipmentId={a['ship']}" if a["ship"] else f"your-orders/order-details?orderID={a['order']}"))
        QDesktopServices.openUrl(u)

    def click(self, act, o, st, app):
        self.track(act[1])
        return False

    def menu(self, act, o, st, app):
        if not act:
            return [(T("Aggiorna"), lambda: app.sources["pacchi"].send("now"))], False
        a = act[1]

        def hide():
            o["hidden"] = (o["hidden"] + [a["id"]])[-60:]
            app.cfg.save()
            app.refresh()
        return [(T("Traccia il pacco"), lambda: self.track(a)), (T("Togli dal widget"), hide)], True

    @staticmethod
    def label(a, today):
        """Quando arriva, in poche parole, e se e' una cosa da mettere in evidenza."""
        n = (a["due"] - today).days if a["due"] else None
        if a["stage"] == "done":
            return T("Consegnato"), True
        if a["stage"] == "near" and (n is None or n <= 0):
            return T("In consegna"), True
        if n is None:
            return T("Spedito" if a["stage"] == "sent" else "Ordinato"), False
        if n < 0:
            return T("In ritardo"), False
        if n < 2:
            return T("Domani" if n else "Oggi"), not n
        dot = "." if i18n.lang() == "de" else ""
        return (i18n.day(a["due"].weekday()).capitalize() if n < 7 else f"{a['due'].day}{dot} {i18n.month(a['due'].month - 1)}"), False

    @staticmethod
    def track_bar(p, x, y, w, stage, c):
        """A che punto e': ordinato, spedito, in consegna, consegnato."""
        k, done = STEPS.get(stage, .1), stage == "done"
        c = QColor("#3DDC68") if done else c
        p.setPen(Qt.NoPen)
        p.setBrush(FAINT)
        p.drawRoundedRect(QRectF(x, y, w, 5), 2.5, 2.5)
        p.setBrush(c)
        p.drawRoundedRect(QRectF(x, y, max(5, w * k), 5), 2.5, 2.5)

    @staticmethod
    def parcel(p, x, y, s, c):
        """Una scatola disegnata: nell'anteprima, o finche' non arriva la foto."""
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(c))
        p.drawRoundedRect(QRectF(x + s * .18, y + s * .30, s * .64, s * .50), 3, 3)
        p.setBrush(QColor(c).darker(118))
        p.drawRect(QRectF(x + s * .18, y + s * .30, s * .64, s * .13))
        p.setBrush(QColor(255, 255, 255, 150))
        p.drawRect(QRectF(x + s * .45, y + s * .30, s * .10, s * .24))

    def photo(self, p, box, a, raw, pics):
        clip = QPainterPath()
        clip.addRoundedRect(box, 9, 9)
        p.fillPath(clip, QColor("#FFFFFF"))
        if raw and pics.get(a["pic"], (None,))[0] is not raw:
            pics[a["pic"]] = (raw, QImage.fromData(raw))
        im = pics[a["pic"]][1] if raw else None
        if im and not im.isNull():
            k = min((box.width() - 8) / im.width(), (box.height() - 8) / im.height())
            p.save()
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawImage(QRectF(box.center().x() - im.width() * k / 2, box.center().y() - im.height() * k / 2, im.width() * k, im.height() * k), im)
            p.restore()
        else:
            self.parcel(p, box.x(), box.y(), box.width(), a.get("tone", "#C98B4B"))

    def paint(self, p, o, ctx):
        today = date.today()
        flat = o["layout"] == "list"
        cols = 1 if flat else self.COLS[o["size"]]
        if ctx.preview:
            d = {"error": "", "items": [{"id": str(i), "pic": "", "name": T(n), "due": today + timedelta(k), "stage": s, "tone": c} for i, (n, k, s, c) in enumerate(
                (("Cuffie senza fili", 0, "near", "#C98B4B"), ("Lampada da scrivania", 1, "sent", "#7B95B8"), ("Zaino da viaggio", 3, "sent", "#8FA96B"), ("Libro di cucina", 9, "new", "#B87B8F")))]}
        else:
            d = (ctx.source("pacchi") or {}).get(o["mail"])
            if d is None and not ctx.state.get("asked"):
                ctx.state["asked"] = True
                ctx.app.sources["pacchi"].send("now")
        rows = [a for a in d["items"] if a["id"] not in o["hidden"] and (ctx.preview or a["stage"] != "done" or time.time() - a["at"] < STAY)] if d else []
        need = max(2, min(self.LINES["l"], len(rows))) if flat else max(1, min(6, -(-len(rows) // cols)))
        if ctx.app and not ctx.preview and d and o["size"] == "l" and o["rows"] != need:  # il grande si allunga e si accorcia con i pacchi
            o["rows"] = need
            QTimer.singleShot(0, lambda: ctx.app.relayout(o))
        w, h = self.size(o)
        card(p, w, h, o)
        c = QColor(o["accent"])
        text(p, 16, 11, w - 70, 22, T("Pacchi in arrivo"), 14, 600)
        if not rows:
            s = "Cerco i tuoi pacchi…" if not d else {"login": "Password non più valida. Rimuovi il widget e aggiungilo di nuovo.", "net": "Nessuna connessione, riprovo tra poco"}.get(
                d["error"], "Nessun pacco in arrivo")
            for i, r in enumerate(paragraph(13, 400, w - 32, T(s))):
                text(p, 16, 46 + 19 * i, w - 32, 19, r, 13, color=DIM)
            return
        text(p, w - 60, 11, 44, 22, str(len(rows)), 14, 600, c, R)
        n = self.lines(o)
        total = -(-len(rows) // cols)
        ctx.state["max"] = max(0, total - n)
        first = ctx.state["top"] = min(ctx.state.get("top", 0), ctx.state["max"])
        raws, pics = {} if ctx.preview else ctx.app.sources["pacchi"].pics, ctx.state.setdefault("pics", {})
        for k in [k for k in pics if k not in {a["pic"] for a in rows}]:
            del pics[k]
        side = 60 if flat else 82
        for i, a in enumerate(rows[first * cols:(first + n) * cols]):
            if flat:
                x, y = 10, 42 + self.LH * i
                box = QRectF(x + 6, y + 4, side, side)
            else:
                x, y = 10 + self.CW * (i % cols), 40 + self.CH * (i // cols)
                box = QRectF(x + (self.CW - side) / 2, y, side, side)
            self.photo(p, box, a, raws.get(a["pic"]), pics)
            s, hot = self.label(a, today)
            ink = QColor("#3DDC68") if a["stage"] == "done" else c if hot else INK
            if flat:
                tx, ww = box.right() + 12, w - box.right() - 12 - 20
                names = paragraph(14, 500, ww, a["name"])
                if len(names) > 2:
                    names = [names[0], " ".join(names[1:])]
                for j, t in enumerate(names):
                    text(p, tx, y + 1 + 18 * j + (9 if len(names) == 1 else 0), ww, 18, t, 14, 500)
                word = T(NAMES.get(a["stage"], "Ordinato"))
                if a["stage"] in ("new", "sent") and a["due"]:
                    word += f" · {s}" if (a["due"] - today).days < 0 else f" · {T('arriva' if (a['due'] - today).days < 7 else 'arriva il')} {s.lower() if i18n.lang() in ('it', 'fr', 'es') else s}"
                text(p, tx, y + 38, ww, 18, word, 14 if o["bold"] else 13, 800 if o["bold"] else 500, ink if hot else INK if o["bold"] else DIM)
                self.track_bar(p, tx, y + 60, ww, a["stage"], c)
                if not ctx.preview:
                    ctx.hit(x, y, w - 20, self.LH - 4, "item", a)
                continue
            text(p, x + 2, y + side + 4, self.CW - 4, 19, s, 15 if o["bold"] else 13, 800 if o["bold"] else 600, ink, C)
            self.track_bar(p, box.x() + 4, y + side + 26, side - 8, a["stage"], c)
            text(p, x + 6, y + side + 34, self.CW - 12, 17, a["name"], 12, color=DIM, align=C)
            if not ctx.preview:
                ctx.hit(x, y - 4, self.CW, self.CH - 4, "item", a)
        if total > n:
            k = (h - 60) * n / total
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 70))
            p.drawRoundedRect(QRectF(w - 7, 44 + (h - 60 - k) * first / (total - n), 3, k), 1.5, 1.5)


KIND = Pacchi()


def check():
    t, day = time.time(), date.today()
    m = lambda stage, ago, *names: {"stage": stage, "order": "1", "ship": "", "due": day, "at": t - ago, "items": {n: n for n in names}, "host": "amazon.it"}
    assert [a["stage"] for a in parcels([m("new", 9000, "a", "b"), m("sent", 8000, "a"), m("done", 300, "a")], day)] == ["done", "new"], "consegnato da poco"
    assert [a["name"] for a in parcels([m("new", 9000, "a", "b"), m("done", 700, "a")], day)] == ["b"], "dopo dieci minuti sparisce"
    assert not parcels([m("new", 9000, "a"), m("gone", 10, "a")], day), "annullato"
    assert stage_of("Ordinati: \u201cUno\u201d e 1 altro articolo") == "new" and stage_of("Consegnati: 2") == "done"
