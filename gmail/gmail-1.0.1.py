"""Widget Store - Gmail: le ultime email arrivate. Il PC parla direttamente con Google: nessun server in mezzo."""
import email, email.header, email.utils, imaplib, re, threading, time
from datetime import datetime

from PySide6.QtCore import QPointF, QRectF, Qt, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QPainterPath, QPen
from PySide6.QtWidgets import QLabel, QLineEdit, QVBoxLayout, QWidget

import store
from i18n import T
from sources import Source
from widgets import ACCENTS, C, DIM, INK, Kind, Opt, R, card, paragraph, scrollbar, text

VERSION = "1.0.1"
MIN = "1.4.0"
PAGE = "https://myaccount.google.com/apppasswords"
P1 = "Chi vede le tue email: solo tu. Il widget gira sul tuo PC e si collega direttamente ai server di Google (imap.gmail.com) con una connessione cifrata. Le email non passano da nessun server di Smart Web Tools, e noi non possiamo leggerle."
P2 = "Cosa legge: mittente, oggetto, data e se l'email è già stata letta, per le ultime email della posta in arrivo. Non scarica il testo delle email né gli allegati, non invia, non sposta, non cancella e non segna niente come letto."
P3 = "Cosa salva: il tuo indirizzo Gmail e la password per le app, solo su questo PC. La password viene cifrata da Windows e può essere riaperta solo dal tuo utente su questo computer. Le email restano in memoria e spariscono chiudendo il programma."
P4 = "Una cosa da sapere: una password per le app dà accesso alla casella di posta, quindi non darla a nessuno. Vale solo per questo widget se ne crei una apposta."
P5 = "Come togliere tutto: elimini il widget e indirizzo e password spariscono dal PC. Puoi anche revocare la password quando vuoi dalla stessa pagina di Google in cui l'hai creata."
TEXTS = {
    "Le ultime email arrivate, sempre sul desktop.": ("Your latest emails, always on the desktop.", "Vos derniers e-mails, toujours sur le bureau.", "Tus últimos correos, siempre en el escritorio.", "Deine neuesten E-Mails, immer auf dem Desktop."),
    "posta email mail messaggi google inbox arrivo": ("mail email messages google inbox", "courrier e-mail messages google boîte de réception", "correo email mensajes google bandeja", "post e-mail nachrichten google posteingang"),
    "Collega Gmail": ("Connect Gmail", "Connecter Gmail", "Conectar Gmail", "Gmail verbinden"),
    "Inserisci la password di Google": ("Enter the password from Google", "Saisissez le mot de passe de Google", "Introduce la contraseña de Google", "Passwort von Google eingeben"),
    "Funziona solo con Gmail e richiede la verifica in due passaggi attiva.": ("Works only with Gmail and requires 2-Step Verification to be on.", "Fonctionne uniquement avec Gmail et exige la validation en deux étapes activée.", "Funciona solo con Gmail y requiere la verificación en dos pasos activada.", "Funktioniert nur mit Gmail und erfordert die Bestätigung in zwei Schritten."),
    "Crea una password per le app": ("Create an app password", "Créez un mot de passe d’application", "Crea una contraseña de aplicación", "App-Passwort erstellen"),
    "Apri la pagina delle password per le app di Google, con il pulsante qui sotto.": ("Open Google's app passwords page with the button below.", "Ouvrez la page des mots de passe d’application de Google avec le bouton ci-dessous.", "Abre la página de contraseñas de aplicación de Google con el botón de abajo.", "Öffne mit der Schaltfläche unten die Seite für App-Passwörter von Google."),
    "Scrivi un nome, per esempio Window Widget, e premi Crea.": ("Type a name, for example Window Widget, and press Create.", "Saisissez un nom, par exemple Window Widget, puis cliquez sur Créer.", "Escribe un nombre, por ejemplo Window Widget, y pulsa Crear.", "Gib einen Namen ein, zum Beispiel Window Widget, und klicke auf Erstellen."),
    "Copia la password di 16 lettere che compare: la incollerai nella prossima schermata.": ("Copy the 16-letter password that appears: you will paste it on the next screen.", "Copiez le mot de passe de 16 lettres affiché : vous le collerez à l’écran suivant.", "Copia la contraseña de 16 letras que aparece: la pegarás en la siguiente pantalla.", "Kopiere das angezeigte Passwort mit 16 Buchstaben: Du fügst es im nächsten Schritt ein."),
    "Se la pagina dice che non è disponibile, attiva prima la verifica in due passaggi.": ("If the page says it is not available, turn on 2-Step Verification first.", "Si la page indique que ce n’est pas disponible, activez d’abord la validation en deux étapes.", "Si la página dice que no está disponible, activa antes la verificación en dos pasos.", "Falls die Seite nicht verfügbar ist, aktiviere zuerst die Bestätigung in zwei Schritten."),
    "Apri la pagina di Google": ("Open the Google page", "Ouvrir la page Google", "Abrir la página de Google", "Google-Seite öffnen"),
    "Informativa privacy": ("Privacy notice", "Politique de confidentialité", "Aviso de privacidad", "Datenschutzhinweis"),
    P1: ("Who sees your emails: only you. The widget runs on your PC and connects directly to Google's servers (imap.gmail.com) over an encrypted connection. Emails never pass through any Smart Web Tools server, and we cannot read them.", "Qui voit vos e-mails : vous seul. Le widget fonctionne sur votre PC et se connecte directement aux serveurs de Google (imap.gmail.com) par une connexion chiffrée. Les e-mails ne passent par aucun serveur de Smart Web Tools et nous ne pouvons pas les lire.", "Quién ve tus correos: solo tú. El widget funciona en tu PC y se conecta directamente a los servidores de Google (imap.gmail.com) con una conexión cifrada. Los correos no pasan por ningún servidor de Smart Web Tools y no podemos leerlos.", "Wer deine E-Mails sieht: nur du. Das Widget läuft auf deinem PC und verbindet sich verschlüsselt direkt mit den Google-Servern (imap.gmail.com). Die E-Mails laufen über keinen Server von Smart Web Tools, und wir können sie nicht lesen."),
    P2: ("What it reads: sender, subject, date and whether the email has been read, for the latest emails in your inbox. It does not download email text or attachments, and it never sends, moves, deletes or marks anything as read.", "Ce qu’il lit : expéditeur, objet, date et état de lecture des derniers e-mails de la boîte de réception. Il ne télécharge ni le texte ni les pièces jointes, n’envoie rien, ne déplace rien, ne supprime rien et ne marque rien comme lu.", "Qué lee: remitente, asunto, fecha y si el correo se ha leído, de los últimos correos de la bandeja de entrada. No descarga el texto ni los adjuntos, no envía, no mueve, no borra y no marca nada como leído.", "Was es liest: Absender, Betreff, Datum und Lesestatus der neuesten E-Mails im Posteingang. Es lädt weder Text noch Anhänge, und es sendet, verschiebt, löscht oder markiert nichts als gelesen."),
    P3: ("What it saves: your Gmail address and the app password, only on this PC. The password is encrypted by Windows and can only be opened by your user on this computer. Emails stay in memory and disappear when you close the program.", "Ce qu’il enregistre : votre adresse Gmail et le mot de passe d’application, uniquement sur ce PC. Le mot de passe est chiffré par Windows et ne peut être rouvert que par votre utilisateur sur cet ordinateur. Les e-mails restent en mémoire et disparaissent à la fermeture du programme.", "Qué guarda: tu dirección de Gmail y la contraseña de aplicación, solo en este PC. Windows cifra la contraseña y solo tu usuario puede abrirla en este ordenador. Los correos quedan en memoria y desaparecen al cerrar el programa.", "Was es speichert: deine Gmail-Adresse und das App-Passwort, nur auf diesem PC. Windows verschlüsselt das Passwort, nur dein Benutzer auf diesem Computer kann es öffnen. Die E-Mails bleiben im Arbeitsspeicher und verschwinden beim Schließen des Programms."),
    P4: ("Good to know: an app password gives access to the mailbox, so never share it with anyone. Create one just for this widget and it is used only here.", "À savoir : un mot de passe d’application donne accès à la boîte aux lettres, ne le donnez à personne. Créez-en un réservé à ce widget.", "Importante: una contraseña de aplicación da acceso al buzón, así que no se la des a nadie. Crea una solo para este widget.", "Gut zu wissen: Ein App-Passwort gibt Zugriff auf das Postfach, gib es also niemandem. Erstelle eines nur für dieses Widget."),
    P5: ("How to remove everything: delete the widget and the address and password disappear from the PC. You can also revoke the password at any time on the same Google page where you created it.", "Comment tout supprimer : supprimez le widget, l’adresse et le mot de passe disparaissent du PC. Vous pouvez aussi révoquer le mot de passe à tout moment sur la page Google où vous l’avez créé.", "Cómo quitarlo todo: elimina el widget y la dirección y la contraseña desaparecen del PC. También puedes revocar la contraseña cuando quieras en la misma página de Google.", "So entfernst du alles: Lösche das Widget, dann verschwinden Adresse und Passwort vom PC. Du kannst das Passwort auch jederzeit auf derselben Google-Seite widerrufen."),
    "Il tuo indirizzo Gmail": ("Your Gmail address", "Votre adresse Gmail", "Tu dirección de Gmail", "Deine Gmail-Adresse"),
    "La password per le app, 16 lettere": ("The app password, 16 letters", "Le mot de passe d’application, 16 lettres", "La contraseña de aplicación, 16 letras", "Das App-Passwort, 16 Buchstaben"),
    "Non usare la password normale di Google: qui serve quella di 16 lettere.": ("Do not use your normal Google password: you need the 16-letter one here.", "N’utilisez pas votre mot de passe Google habituel : il faut celui de 16 lettres.", "No uses tu contraseña normal de Google: aquí hace falta la de 16 letras.", "Nicht dein normales Google-Passwort verwenden: Hier wird das mit 16 Buchstaben gebraucht."),
    "Controllo la password…": ("Checking the password…", "Vérification du mot de passe…", "Comprobando la contraseña…", "Passwort wird geprüft…"),
    "Google non accetta questo indirizzo o questa password. Ricontrollali.": ("Google does not accept this address or password. Check them again.", "Google refuse cette adresse ou ce mot de passe. Vérifiez-les.", "Google no acepta esta dirección o contraseña. Revísalas.", "Google akzeptiert diese Adresse oder dieses Passwort nicht. Bitte prüfen."),
    "Password non più valida. Rimuovi il widget e aggiungilo di nuovo.": ("Password no longer valid. Remove the widget and add it again.", "Mot de passe plus valable. Supprimez le widget et ajoutez-le de nouveau.", "La contraseña ya no es válida. Quita el widget y añádelo de nuevo.", "Passwort nicht mehr gültig. Entferne das Widget und füge es neu hinzu."),
    "Carico le email…": ("Loading emails…", "Chargement des e-mails…", "Cargando correos…", "E-Mails werden geladen…"),
    "Nessuna email": ("No emails", "Aucun e-mail", "Ningún correo", "Keine E-Mails"),
    "Solo le email Principali": ("Primary emails only", "E-mails principaux uniquement", "Solo correos Principales", "Nur Allgemein-E-Mails"),
    "da leggere": ("unread", "non lus", "sin leer", "ungelesen"),
    "(senza oggetto)": ("(no subject)", "(sans objet)", "(sin asunto)", "(kein Betreff)"),
    "Ieri": ("Yesterday", "Hier", "Ayer", "Gestern"),
    "La cena di sabato è confermata": ("Saturday's dinner is confirmed", "Le dîner de samedi est confirmé", "La cena del sábado está confirmada", "Das Essen am Samstag steht"),
    "Le foto della gita": ("Photos from the trip", "Les photos de la sortie", "Las fotos de la excursión", "Die Fotos vom Ausflug"),
    "Il tuo ordine è in arrivo": ("Your order is on its way", "Votre commande est en route", "Tu pedido está en camino", "Deine Bestellung ist unterwegs"),
    "Orari della prossima settimana": ("Next week's schedule", "Horaires de la semaine prochaine", "Horarios de la próxima semana", "Zeiten für nächste Woche"),
    "Benvenuto nel gruppo": ("Welcome to the group", "Bienvenue dans le groupe", "Bienvenido al grupo", "Willkommen in der Gruppe"),
    "Ricevuta del pagamento": ("Payment receipt", "Reçu de paiement", "Recibo del pago", "Zahlungsbeleg"),
    "Ti va un caffè domani?": ("Coffee tomorrow?", "Un café demain ?", "¿Un café mañana?", "Morgen Kaffee?"),
}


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


def parse(meta, head):
    """Una risposta di Gmail -> quello che serve al widget."""
    m = email.message_from_bytes(head)
    name, addr = email.utils.parseaddr(str(m["From"] or ""))  # prima si divide, poi si decodifica: «Rossi, Mario» ha una virgola
    name = words_of(name)
    n = lambda k: int(x.group(1)) if (x := re.search(rf"{k} (\d+)", meta)) else 0
    t = imaplib.Internaldate2tuple(meta.encode())
    return {"uid": n("UID"), "thread": n("X-GM-THRID"), "from": name or addr, "subject": words_of(m["Subject"]),
            "time": time.mktime(t) if t else 0, "seen": "\\Seen" in meta}


class Box:
    """Una casella: si apre in sola lettura, quindi non puo' cambiare niente."""

    def __init__(self, mail, password):
        self.c = imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=20)
        try:
            self.c.login(mail, password)
        except BaseException:
            self.close()
            raise

    def latest(self, primary, n=20):
        ok, d = self.c.select("INBOX", readonly=True)
        if ok != "OK":
            raise OSError("casella non disponibile")
        rule = "category:primary" if primary else "in:inbox"
        ids = self.c.uid("SEARCH", "X-GM-RAW", f'"{rule}"')[1][0].split()
        unread = len(self.c.uid("SEARCH", "UNSEEN", "X-GM-RAW", f'"{rule}"')[1][0].split())
        out = []
        if ids:
            _, rows = self.c.uid("FETCH", b",".join(ids[-n:]).decode(), "(UID FLAGS INTERNALDATE X-GM-THRID BODY.PEEK[HEADER.FIELDS (FROM SUBJECT)])")
            for i, r in enumerate(rows):
                if isinstance(r, tuple):
                    tail = rows[i + 1] if i + 1 < len(rows) and isinstance(rows[i + 1], bytes) else b""  # Gmail puo' mettere i dati dopo il testo
                    out.append(parse((r[0] + b" " + tail).decode("utf-8", "replace"), r[1]))
        return {"mails": sorted(out, key=lambda a: -a["time"]), "unread": unread}

    def close(self):
        try:
            self.c.logout()
        except Exception:
            pass


class Locked(Exception):
    """La password salvata non si puo' aprire su questo PC."""


class Mail(Source):
    """data: {(indirizzo, solo principali): {mails, unread, error}}. Controlla ogni minuto."""

    def __init__(self, app):
        super().__init__()
        self.app, self.data, self.refused, self.boxes = app, {}, set(), {}

    def run(self):
        try:
            self.loop()
        finally:
            for b in self.boxes.values():
                b.close()
            self.boxes = {}

    def read(self, o):
        """Il collegamento resta aperto tra un controllo e l'altro: rifare l'accesso ogni minuto insospettirebbe Google."""
        k = (o["mail"], o["secret"])
        old = self.boxes.get(k)
        if old:
            try:
                return old.latest(o["primary"])
            except (imaplib.IMAP4.error, OSError):  # caduto: se ne apre uno nuovo
                self.boxes.pop(k).close()
        try:
            word = store.unseal(o["secret"])
        except (OSError, ValueError):  # impostazioni copiate da un altro PC: qui la password non si apre
            raise Locked
        self.boxes[k] = Box(o["mail"], word)
        return self.boxes[k].latest(o["primary"])

    def loop(self):
        while self.alive():
            new, used = {}, set()
            for w in list(self.app.cfg.data["widgets"]):
                o = w["opts"]
                if w["kind"] != "gmail" or not o.get("secret"):
                    continue
                k = (o["mail"], o["primary"])
                if k in new:
                    continue
                if (o["mail"], o["secret"]) in self.refused:  # rifiutata: insistere farebbe bloccare l'account
                    new[k] = {"mails": [], "unread": 0, "error": "login"}
                    continue
                used.add((o["mail"], o["secret"]))
                try:
                    new[k] = {**self.read(o), "error": ""}
                except Locked:
                    self.refused.add((o["mail"], o["secret"]))
                    new[k] = {"mails": [], "unread": 0, "error": "login"}
                except imaplib.IMAP4.abort:
                    new[k] = {**(self.data.get(k) or {"mails": [], "unread": 0}), "error": "net"}
                except imaplib.IMAP4.error as e:
                    if "AUTH" in str(e).upper() or "CREDENTIALS" in str(e).upper():
                        self.refused.add((o["mail"], o["secret"]))
                        new[k] = {"mails": [], "unread": 0, "error": "login"}
                    else:
                        new[k] = {**(self.data.get(k) or {"mails": [], "unread": 0}), "error": "net"}
                except OSError:
                    new[k] = {**(self.data.get(k) or {"mails": [], "unread": 0}), "error": "net"}
            for k in [k for k in self.boxes if k not in used]:  # widget rimosso: ci si scollega
                self.boxes.pop(k).close()
            self.push(new)
            end = time.monotonic() + 60
            while self.alive() and time.monotonic() < end:
                if self.wait(end - time.monotonic()) or not self.alive():  # aggiunto un widget o chiesto Aggiorna
                    break


SOURCES = {"gmail": Mail}


class Login(QWidget):
    """Indirizzo e password; prima di andare avanti li prova davvero."""
    done = Signal(str)

    def __init__(self, o, put):
        super().__init__()
        from main import label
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
        v.addStretch()
        for e in (self.mail, self.word):
            e.textChanged.connect(lambda _: put("mail", self.mail.text().strip()))
        self.done.connect(self.finish, Qt.QueuedConnection)

    def ready(self):
        return re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", self.mail.text().strip()) and re.fullmatch(r"[A-Za-z]{16}", clean_password(self.word.text()))

    def leave(self, after):
        self.after = after
        for e in (self.mail, self.word):  # niente modifiche mentre si controlla
            e.setEnabled(False)
        self.msg.setText(T("Controllo la password…"))
        mail, word = self.mail.text().strip(), clean_password(self.word.text())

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
                self.put("secret", store.seal(clean_password(self.word.text())))
                self.word.clear()
                self.put("mail", self.mail.text().strip())
            except OSError as e:
                error = str(e)
        self.msg.setText(T(error))
        self.after(not error)


class Gmail(Kind):
    id, name = "gmail", "Gmail"
    desc = "Le ultime email arrivate, sempre sul desktop."
    words = "posta email mail messaggi google inbox arrivo"
    accent, sizes, source, wheel, guide = "#FF6B5E", ("s", "m", "l"), "gmail", True, True
    options = [Opt("primary", "Solo le email Principali", "bool", True)]
    ROWS = {"s": 2, "m": 4, "l": 7}

    def defaults(self): return {**super().defaults(), "mail": "", "secret": ""}

    def title(self, o): return f"Gmail · {o['mail']}" if o["mail"] else "Gmail"

    def size(self, o): return {"s": 300, "m": 360, "l": 380}[o["size"]], 54 + 54 * self.ROWS[o["size"]]

    def steps(self, app, o, put):
        from main import button, label, scroll
        inner = QWidget()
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
        s.setFixedHeight(430)
        login = Login(o, put)
        return [(T("Collega Gmail"), s, lambda: True), (T("Inserisci la password di Google"), login, login.ready)]

    def scroll(self, st, step):
        a = st.get("top", 0)
        st["top"] = max(0, min(st.get("max", 0), a + step))
        return st["top"] != a

    def click(self, act, o, st, app):
        u = QUrl("https://mail.google.com/mail/")
        u.setQuery("authuser=" + o["mail"])
        u.setFragment(f"inbox/{act[1]:x}" if act[1] else "inbox")
        QDesktopServices.openUrl(u)
        return False

    def menu(self, act, o, st, app): return [(T("Aggiorna"), lambda: app.sources["gmail"].send("now"))], False

    @staticmethod
    def when(t):
        d, now = datetime.fromtimestamp(t), datetime.now()
        n = (now.date() - d.date()).days
        return d.strftime("%H:%M") if n <= 0 else T("Ieri") if n == 1 else d.strftime("%d/%m") if d.year == now.year else d.strftime("%d/%m/%y")

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        c, n = QColor(o["accent"]), self.ROWS[o["size"]]
        if ctx.preview:
            t = time.time()
            d = {"unread": 2, "error": "", "mails": [{"from": a, "subject": T(b), "time": t - k, "seen": s, "thread": 0} for a, b, k, s in
                 (("Giulia", "La cena di sabato è confermata", 60, False), ("Marco Rossi", "Le foto della gita", 300, False), ("Negozio", "Il tuo ordine è in arrivo", 90000, True),
                  ("Palestra", "Orari della prossima settimana", 100000, True), ("Club di lettura", "Benvenuto nel gruppo", 180000, True), ("Libreria", "Ricevuta del pagamento", 270000, True), ("Sara", "Ti va un caffè domani?", 350000, True))]}
        else:
            d = (ctx.source("gmail") or {}).get((o["mail"], o["primary"]))
            if d is None and not ctx.state.get("asked"):  # widget appena messo: non si aspetta il prossimo minuto
                ctx.state["asked"] = True
                ctx.app.sources["gmail"].send("now")
        # busta
        p.setPen(QPen(c, 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(QRectF(18, 16, 20, 15), 3, 3)
        q = QPainterPath(QPointF(19, 18.5))
        q.lineTo(28, 25)
        q.lineTo(37, 18.5)
        p.drawPath(q)
        text(p, 47, 13, 110, 21, "Gmail", 14, 600)
        if not ctx.preview:
            ctx.hit(8, 6, w - 16, 34, "open", 0)
        if d and d["unread"]:
            text(p, w - 158, 13, 140, 21, f"{d['unread']} {T('da leggere')}", 12, 600, c, R)
        rows = d["mails"] if d else []
        if not rows:
            s = "Carico le email…" if not d else {"login": "Password non più valida. Rimuovi il widget e aggiungilo di nuovo.", "net": "Nessuna connessione, riprovo tra poco"}.get(d["error"], "Nessuna email")
            for i, r in enumerate(paragraph(13, 400, w - 36, T(s))):
                text(p, 18, 50 + 19 * i, w - 36, 19, r, 13, color=DIM)
            return
        ctx.state["max"] = max(0, len(rows) - n)
        first = ctx.state["top"] = min(ctx.state.get("top", 0), ctx.state["max"])
        for i, m in enumerate(rows[first:first + n]):
            y, new = 46 + 54 * i, not m["seen"]
            who = m["from"] or "?"
            tone = QColor(ACCENTS[sum(map(ord, who)) % 7])
            p.setPen(Qt.NoPen)
            p.setBrush(tone)
            p.drawEllipse(QRectF(16, y + 9, 34, 34))
            text(p, 16, y + 9, 34, 34, next((x for x in who if x.isalnum()), "?").upper(), 15, 700, QColor("#101216"), C)
            text(p, 60, y + 7, w - 60 - 72, 20, who, 13, 700 if new else 400)
            text(p, w - 74, y + 7, 54, 20, self.when(m["time"]), 12, 600 if new else 400, c if new else DIM, R)
            text(p, 60, y + 26, w - 60 - (36 if new else 22), 19, m["subject"] or T("(senza oggetto)"), 13, 500 if new else 400, INK if new else DIM)
            if new:
                p.setPen(Qt.NoPen)
                p.setBrush(c)
                p.drawEllipse(QPointF(w - 25, y + 36), 4, 4)
            if not ctx.preview:
                ctx.hit(8, y + 2, w - 22, 50, "open", m["thread"])
        scrollbar(p, w - 8, 50, h - 62, n, len(rows), first)


KIND = Gmail()
