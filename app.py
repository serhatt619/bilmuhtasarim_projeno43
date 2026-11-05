"""Flask sunucusu: arayüzü sunar ve barkod sorgusu için API sağlar."""
import re
import sqlite3

from flask import Flask, jsonify, render_template

import veritabani

app = Flask(__name__)
app.config["DB_YOLU"] = veritabani.VARSAYILAN_DB
app.json.ensure_ascii = False  # Türkçe karakterler JSON'da okunur kalsın

BARKOD_DESENI = re.compile(r"^[0-9]{1,32}$")


@app.route("/")
def ana_sayfa():
    return render_template("index.html")


@app.route("/api/urun/", defaults={"barkod": ""})
@app.route("/api/urun/<barkod>")
def urun_sorgula(barkod):
    barkod = barkod.strip()

    if not barkod:
        return jsonify(bulundu=False, mesaj="Barkod numarası boş olamaz."), 400

    if not BARKOD_DESENI.match(barkod):
        return jsonify(
            bulundu=False,
            mesaj="Barkod yalnızca rakamlardan oluşmalıdır.",
        ), 400

    try:
        urun = veritabani.barkod_ara(barkod, app.config["DB_YOLU"])
    except sqlite3.Error:
        app.logger.exception("Veritabanı hatası")
        return jsonify(
            bulundu=False,
            mesaj="Veritabanına erişilemedi. Lütfen daha sonra tekrar deneyin.",
        ), 500

    if urun is None:
        return jsonify(bulundu=False, mesaj="Kayıt bulunamadı"), 404

    return jsonify(bulundu=True, urun=urun)


if __name__ == "__main__":
    veritabani.veritabani_hazirla(app.config["DB_YOLU"])
    app.run(host="127.0.0.1", port=5000, debug=False)
