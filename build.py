"""Prepara lo store: copia ogni widget con la sua versione nel nome, disegna le anteprime e scrive index.json.
Uso: python build.py CARTELLA_DI_WINDOWWIDGET"""
import hashlib, importlib.util, json, os, shutil, sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.abspath(sys.argv[1]))
sys.dont_write_bytecode = True
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication, QPainter, QPixmap
import i18n
from widgets import Ctx

here = os.path.dirname(os.path.abspath(__file__))
app, rows = QGuiApplication([]), []
for f in ("capsula", "pacchi", "animaletti", "pianta", "finestra", "agenda", "squadra", "notizie", "convertitore", "occhi", "stato", "tempopc", "gmail", "cartella", "monitor"):  # outfitday si aggiunge quando c'e' la chiave Google
    src = os.path.join(here, "src", f + ".py")
    spec = importlib.util.spec_from_file_location("ww_" + f, src)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    i18n.TEXTS.update({k: v for k, v in m.TEXTS.items() if k not in i18n.TEXTS})
    k, d = m.KIND, os.path.join(here, f)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    name = f"{f}/{f}-{m.VERSION}.py"
    code = open(src, "rb").read()
    open(os.path.join(here, name), "wb").write(code)
    a = {"id": f, "version": m.VERSION, "min": m.MIN, "file": name, "sha256": hashlib.sha256(code).hexdigest(), "name": {}, "desc": {}, "words": {}, "preview": {}}
    for lang, _ in i18n.LANGS:
        i18n.set_lang(lang)
        for key in ("name", "desc", "words"):
            a[key][lang] = i18n.T(getattr(k, key))
        o = {**k.defaults(), "size": "m", "opacity": 100}
        w, h = k.size(o)
        pm = QPixmap(w * 2, h * 2)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        p.scale(2, 2)
        k.paint(p, o, Ctx(preview=True))
        p.end()
        a["preview"][lang] = f"{f}/{f}-{m.VERSION}-{lang}.png"
        pm.save(os.path.join(here, a["preview"][lang]))
    rows.append(a)
json.dump({"widgets": rows}, open(os.path.join(here, "index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print([(r["id"], r["version"]) for r in rows])
