const form = document.getElementById("sorgu-formu");
const girdi = document.getElementById("barkod");
const dugme = document.getElementById("sorgula");
const sonuc = document.getElementById("sonuc");

const paraBicimi = new Intl.NumberFormat("tr-TR", { style: "currency", currency: "TRY" });

function mesajGoster(metin, sinif) {
  sonuc.hidden = false;
  sonuc.replaceChildren();
  const kutu = document.createElement("div");
  kutu.className = "mesaj " + sinif;
  kutu.textContent = metin;
  sonuc.appendChild(kutu);
}

function urunGoster(urun) {
  sonuc.hidden = false;
  sonuc.replaceChildren();

  const etiket = document.createElement("article");
  etiket.className = "etiket";

  const baslik = document.createElement("h2");
  baslik.textContent = urun.urun_adi;
  etiket.appendChild(baslik);

  const liste = document.createElement("dl");
  const stokVar = urun.stok > 0;
  const satirlar = [
    ["Kategori", urun.kategori, ""],
    ["Fiyat", paraBicimi.format(urun.fiyat), ""],
    ["Stok", stokVar ? urun.stok + " adet" : "Stokta yok", stokVar ? "stok-var" : "stok-yok"],
  ];
  for (const [ad, deger, sinif] of satirlar) {
    const dt = document.createElement("dt");
    dt.textContent = ad;
    const dd = document.createElement("dd");
    dd.textContent = deger;
    if (sinif) dd.className = sinif;
    liste.append(dt, dd);
  }
  etiket.appendChild(liste);

  const no = document.createElement("div");
  no.className = "barkod-no";
  no.textContent = "Barkod: " + urun.barkod;
  etiket.appendChild(no);

  sonuc.appendChild(etiket);
}

form.addEventListener("submit", async (olay) => {
  olay.preventDefault();
  // Baştaki sıfırlar korunur: değer asla sayıya çevrilmez, yalnızca kenar boşlukları kırpılır.
  const barkod = girdi.value.trim();

  if (!barkod) {
    mesajGoster("Lütfen bir barkod numarası girin.", "hata");
    girdi.focus();
    return;
  }

  dugme.disabled = true;
  dugme.textContent = "Sorgulanıyor...";
  mesajGoster("Ürün aranıyor...", "bekle");

  try {
    const yanit = await fetch("/api/urun/" + encodeURIComponent(barkod));
    let veri = null;
    try { veri = await yanit.json(); } catch (_) { /* JSON olmayan yanıt */ }

    if (yanit.ok && veri && veri.bulundu) {
      urunGoster(veri.urun);
    } else if (yanit.status === 404) {
      mesajGoster("Kayıt bulunamadı", "bulunamadi");
    } else {
      mesajGoster((veri && veri.mesaj) || "Beklenmeyen bir hata oluştu (kod " + yanit.status + ").", "hata");
    }
  } catch (_) {
    mesajGoster("Sunucuya ulaşılamadı. Sunucunun çalıştığından ve bağlantınızdan emin olun.", "hata");
  } finally {
    dugme.disabled = false;
    dugme.textContent = "Sorgula";
  }
});
