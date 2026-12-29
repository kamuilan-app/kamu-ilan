# Resmî Gazete'deki personel alım ilanlarını ilanlar.json dosyasına yazar
import io, json, os, re
from datetime import datetime, timedelta
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo
from pypdf import PdfReader

DOSYA = "ilanlar.json"
veri = {"bakilan": [], "ilanlar": []}
ilk = not os.path.exists(DOSYA)
if not ilk:
    with open(DOSYA, encoding="utf-8") as f:
        veri = json.load(f)

def indir(url):
    try:
        istek = Request(url, headers={"User-Agent": "kamu-ilan"})
        icerik = urlopen(istek, timeout=30).read()
    except HTTPError as hata:
        if hata.code == 404:
            return None
        raise
    return icerik if icerik.startswith(b"%PDF") else None

bugun = datetime.now(ZoneInfo("Europe/Istanbul")).date()
for geri in range(15 if ilk else 2):
    gun = bugun - timedelta(days=geri)
    for no in range(1, 80):
        url = f"https://www.resmigazete.gov.tr/ilanlar/eskiilanlar/{gun:%Y/%m/%Y%m%d}-4-{no}.pdf"
        if url in veri["bakilan"]:
            continue
        pdf = indir(url)
        if pdf is None:
            break
        metin = "\n".join(s.extract_text() or "" for s in PdfReader(io.BytesIO(pdf)).pages)
        kucuk = metin.replace("İ", "i").replace("I", "ı").lower()
        veri["bakilan"].append(url)
        if re.search(r"(personel|eleman|üye|görevli|işçi|memur)[^.]{0,80}(alım|alınacak)", kucuk):
            adlar = re.findall(r"^\s*(.{3,90}?(?:ndan|nden))\s*:", metin, re.M)
            kurum = ", ".join(dict.fromkeys(a.strip() for a in adlar)) or "Personel alım ilanı"
            veri["ilanlar"].append({"kurum": kurum, "tarih": str(gun), "url": url})

sinir = str(bugun - timedelta(days=30))
veri["ilanlar"] = sorted((i for i in veri["ilanlar"] if i["tarih"] >= sinir),
                         key=lambda i: i["tarih"], reverse=True)
with open(DOSYA, "w", encoding="utf-8") as f:
    json.dump(veri, f, ensure_ascii=False, indent=1)
print(len(veri["ilanlar"]), "ilan")
