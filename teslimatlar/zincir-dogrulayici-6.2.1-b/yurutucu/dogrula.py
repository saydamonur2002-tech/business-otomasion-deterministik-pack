"""Yerel yürütücü (gerçek Skill Runner yerine). Paket değildir.
Akış (6.2.0, sıfır toplam): eşleştirici -> doğrulayıcının sıra çağrısı (yalnız sıra döner) -> sıradaki zinciri çalıştır ->
doğrulayıcının zincir çağrısı (tek zincir ve sonucu) -> dönen küme hafızasını yaz -> geçtiyse dur, değilse sıradaki zincir.
Hiçbir doğrulayıcı çıktısı sonraki çağrıya geri verilmez. Geçen yoksa karar "bilmiyorum" (yürütücüde).
Durum klasörü, her küme için ayrı (merkez yok, kümeler birbirinin dosyasını okumaz):
  kume-ilkeleri/<kume>/agirlik.json   ağırlık katmanı: koordinat -> [doğru puanı, yanlış puanı] (birim 0,00001); silinmez
  kume-ilkeleri/<kume>/ilke.txt       ilke hafızası: yanlış koordinatlar, bayt.c kayıt biçiminde ("01001000 0")
Kullanım: python3 dogrula.py <sorgu.json> <ornek.json> <durum_klasoru>
"""
import hashlib, json, os, subprocess, sys, time
from pathlib import Path
from yansitma import komutu_coz, yansit, YansitmaHatasi
from usta_denetimi import inceleme_hazirla

ESL = Path(os.environ.get("ESL", "/home/user/w/esl/skillpack-eslestirici"))
DOG = Path(os.environ.get("DOG", "/home/user/w/build/zincir-dogrulayici"))
PAKETLER = Path(os.environ.get("PAKETLER", "/home/user/w/mantik/mantik-skillpack/paketler"))


def cagir(kok, girdi, komut):
    # 6.2.0 koşusu: JSON sıkışık yazılır (6.x'teki boşluklu yazım benim seçimimdi ve girdiyi ~%6,7 büyütüyordu).
    r = subprocess.run(komut, input=json.dumps(girdi, ensure_ascii=False, separators=(",", ":")).encode(), cwd=kok,
                       capture_output=True, timeout=10)
    return r.returncode, json.loads(r.stdout)


def py(kok, girdi):
    # eşleştirici ya da doğrulayıcı 10 saniyelik süre sınırını (manifest wall_ms) aşarsa test "çalışmadı" sayılır.
    try:
        return cagir(kok, girdi, [sys.executable, "-B", "tool/main.py"])
    except subprocess.TimeoutExpired:
        raise SystemExit("süre sınırı (10 s) aşıldı: %s" % Path(kok).name)


def oku(yol):
    return [json.loads(l) for l in open(yol)] if os.path.exists(yol) else []


def ekle(yol, satirlar):
    if not satirlar:
        return
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol, "a") as f:
        for s in satirlar:
            f.write(json.dumps(s, ensure_ascii=False, sort_keys=True) + "\n")


class AdimHatasi(Exception):
    def __init__(self, mesaj, inceleme=None):
        super().__init__(mesaj)
        self.inceleme = inceleme


def _adim_inceleme(adim, girdi, durum, sonuc=None):
    # Yalnız başarısız adımın insana gösterilecek geçici kanıtı.
    return {"paket": adim.get("paket"), "surum": adim.get("surum"),
            "cikti_alani": adim.get("cikti_alani"), "girdi": girdi,
            "durum": durum, "dogrulanmamis_sonuc": sonuc}


def paket_calistir(adim, girdi, onbellek, sayac, kurallar=None):
    t0 = time.monotonic()
    try:
        anlam_komutu = komutu_coz(adim, girdi, kurallar)
    except YansitmaHatasi as h:
        raise AdimHatasi(str(h), _adim_inceleme(adim, girdi, "anlam-belirsiz")) from h
    anahtar = (adim["paket"], adim["surum"], adim["cikti_alani"], adim.get("manifest_sha256"), adim.get("archive_sha256"), json.dumps(girdi, sort_keys=True), json.dumps(anlam_komutu["yonerge"], sort_keys=True))
    if anahtar in onbellek:
        return onbellek[anahtar]
    kok = PAKETLER / adim["paket"]
    if "manifest_sha256" in adim:
        m = kok / "manifest.json"
        if not m.exists() or hashlib.sha256(m.read_bytes()).hexdigest() != adim["manifest_sha256"]:
            raise AdimHatasi("paket yok ya da özet tutmuyor: " + adim["paket"], _adim_inceleme(adim, girdi, "paket-guvenilir-degil"))
    else:
        raise AdimHatasi("ZIP paketi bu ortamda yok: " + adim["paket"], _adim_inceleme(adim, girdi, "paket-yok"))
    komut = ["tool/main"] if (kok / "tool/main").exists() else [sys.executable, "-B", "tool/main.py"]
    sayac["paket_cagrisi"] += 1
    try:
        kod, cikti = cagir(kok, girdi, komut)
    except Exception as h:
        raise AdimHatasi("çağrı: %s" % h, _adim_inceleme(adim, girdi, "cagri-hatasi"))
    if kod != 0 or not cikti.get("ok"):
        raise AdimHatasi("paket hata verdi: %s" % adim["paket"], _adim_inceleme(adim, girdi, "paket-hatasi", cikti))
    sonuc = cikti.get("result")
    if not isinstance(sonuc, dict):
        raise AdimHatasi("paket sonucu nesne değil", _adim_inceleme(adim, girdi, "sonuc-gecersiz", sonuc))
    if isinstance(sonuc, dict) and sonuc.get("durum") == "bilmiyorum":
        raise AdimHatasi("paket bilmiyorum dedi: %s" % adim["paket"], _adim_inceleme(adim, girdi, "bilmiyorum", sonuc))
    if adim["cikti_alani"] not in sonuc:
        raise AdimHatasi("çıktı alanı yok", _adim_inceleme(adim, girdi, "cikti-eksik", sonuc))
    try:
        onbellek[anahtar] = yansit(anlam_komutu, sonuc, DOG, sure=10.0-(time.monotonic()-t0))
    except YansitmaHatasi as h:
        raise AdimHatasi(str(h), _adim_inceleme(adim, girdi, "yerel-kural-gecmedi", sonuc)) from h
    return onbellek[anahtar]


def degerlendir(d, ornek_girdi, onbellek, sayac, kurallar=None):
    if "baslangic" in d:
        return ornek_girdi[d["baslangic"]]
    a = d["adim"]
    g = {alan: degerlendir(alt, ornek_girdi, onbellek, sayac, kurallar) for alan, alt in a["girdiler"].items()}
    return paket_calistir(a, g, onbellek, sayac, kurallar)


def hafiza_oku(durum):
    h = {}
    kd = Path(durum) / "kume-ilkeleri"
    if kd.exists():
        for p in sorted(kd.iterdir()):
            ag = json.load(open(p / "agirlik.json")) if (p / "agirlik.json").exists() else {}
            il = [l.split()[0] for l in open(p / "ilke.txt")] if (p / "ilke.txt").exists() else []
            h[p.name.replace("__", "/")] = {"agirlik": ag, "ilke": il}
    return h


def hafiza_yaz(durum, kume, k):
    p = Path(durum) / "kume-ilkeleri" / kume.replace("/", "__")
    p.mkdir(parents=True, exist_ok=True)
    (p / "agirlik.json").write_text(json.dumps(k["agirlik"], sort_keys=True, separators=(",", ":")) + "\n")
    (p / "ilke.txt").write_text("".join("%s 0\n" % c for c in k["ilke"]))


SURUM_B = json.loads((DOG / "manifest.json").read_text())["version"].endswith("-b")


def _yalin(d):
    if "baslangic" in d:
        return d
    a = {k: v for k, v in d["adim"].items() if k not in ("surum", "manifest_sha256", "archive_sha256")}
    a["girdiler"] = {k: _yalin(v) for k, v in a["girdiler"].items()}
    return {"adim": a}


def dogrula(sorgu, ornek, durum):
    t0 = time.time()
    # Ön kural yalnız bu komuttan gelir; eski doğrulayıcı şemasına ek alan gönderilmez.
    ornek = dict(ornek)
    kurallar = ornek.pop("on_kurallar", {})
    if not isinstance(kurallar, dict):
        raise AdimHatasi("on_kurallar nesne olmalı")
    kod, e = py(ESL, sorgu)
    if kod != 0:
        raise SystemExit("eşleştirici: %s" % e)
    adaylar, kesildi = e["result"]["adaylar"], e["result"]["kesildi"]
    hafiza = hafiza_oku(durum)
    hafiza_once = json.loads(json.dumps(hafiza))
    sayac = {"paket_cagrisi": 0, "dogrulayici_cagrisi": 1}
    # Sıra çağrısına planlar sürüm ve özet olmadan gider; doğrulayıcı onları kullanmaz (benim seçimim, 64 KB için).
    kod, k = py(DOG, {"adaylar": [{"adim_sayisi": a["adim_sayisi"], "plan": _yalin(a["plan"])} for a in adaylar],
                      "ornek": ornek, "hafiza": hafiza})
    if kod != 0:
        raise SystemExit("doğrulayıcı: %s" % k)
    sira = k["result"]["sira"]
    durumlar = ["denenmedi"] * len(adaylar)
    onbellek, hatalar, sonuclar, dokunulan, yazilan = {}, {}, [], {}, {}
    incelemeler = []  # yalnız bu çağrıda, Usta için; disk kaydı yok
    gecen = None
    for i in sira:
        anahtar = str(i)
        try:
            deger = degerlendir(adaylar[i]["plan"], ornek["girdi"], onbellek, sayac, kurallar)
            sonuc = {"durum": "cikti", "deger": deger}
        except (AdimHatasi, subprocess.TimeoutExpired) as h:
            sonuc = {"durum": "hata"}
            hatalar[anahtar] = str(h)
            incelemeler.append({"anahtar": anahtar, "neden": str(h), "adim": getattr(h, "inceleme", None)})
        sonuclar.append(dict(sonuc, anahtar=anahtar))
        girdi = {"aday": adaylar[i], "sonuc": sonuc, "ornek": ornek, "hafiza": hafiza}
        if not SURUM_B and yazilan:
            girdi["yazilan"] = yazilan
        sayac["dogrulayici_cagrisi"] += 1
        kod, k = py(DOG, girdi)
        if kod != 0:
            raise SystemExit("doğrulayıcı: %s" % k)
        r = k["result"]
        durumlar[i] = r["durum"]
        if r["durum"] != "gecti" and sonuc["durum"] == "cikti":
            incelemeler.append({"anahtar": anahtar, "neden": "zincir-vektoru-gecmedi", "dogrulanmamis_sonuc": sonuc["deger"]})
        for kume, kh in r["hafiza"].items():          # dönen kümelerin hafızası o kümenin dosyasına yazılır
            hafiza_yaz(durum, kume, kh)
            hafiza[kume] = kh
            dokunulan[kume] = kh
        if not SURUM_B:
            yazilan = r["yazilan"]
        if r["durum"] == "gecti":
            gecen = anahtar
            break
    # Tanı (test düzeni, doğrulayıcıda yok): geçen yoksa neden.
    if gecen:
        karar = {"tur": "dogrulandi", "neden": None, "gecen": [gecen]}
    elif not adaylar:
        karar = {"tur": "bilmiyorum", "neden": "zincir-yok", "gecen": []}
    elif kesildi:
        karar = {"tur": "bilmiyorum", "neden": "arama-kesildi", "gecen": []}
    elif all(s["durum"] == "hata" for s in sonuclar):
        karar = {"tur": "bilmiyorum", "neden": "calistirilamadi", "gecen": []}
    else:
        karar = {"tur": "bilmiyorum", "neden": "kurala-uyan-yok", "gecen": []}
    r = {"karar": karar, "sira": [str(i) for i in sira], "hafiza": dokunulan,
         "adaylar": [{"anahtar": str(i), "durum": durumlar[i], "adim_sayisi": a["adim_sayisi"]} for i, a in enumerate(adaylar)]}
    if gecen is not None:
        # Yalnız başarıyla tamamlanan komutun nihai çıktısı geri yansır.
        r["yansitma"] = {"cikti": sorgu["cikti"], "deger": next(s["deger"] for s in sonuclar if s["anahtar"] == gecen)}
    else:
        # Yalnız kesin yanıt bulunmadığında Usta'ya döner; onay ya da yansıtma değildir.
        r["usta_denetimi"] = inceleme_hazirla(karar, sorgu, {**ornek, "on_kurallar": kurallar}, incelemeler)
    r["_olcum"] = {"sure_sn": round(time.time() - t0, 2), "paket_cagrisi": sayac["paket_cagrisi"],
                   "dogrulayici_cagrisi": sayac["dogrulayici_cagrisi"], "hatalar": hatalar,
                   "hafiza_once": hafiza_once, "sonuclar": sonuclar}
    return r


if __name__ == "__main__":
    s, o, d = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), sys.argv[3]
    r = dogrula(s, o, d)
    r.pop("_olcum")
    print(json.dumps(r, ensure_ascii=False, indent=1))
