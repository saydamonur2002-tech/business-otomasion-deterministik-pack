#!/usr/bin/env python3
"""
Skillpack Eşleştirici — Tek dosyalı mini uygulama modülü.

Arşivdeki etiketlere bakarak istenen çıktı etiketine giden aday Skillpack zincirlerini listeler.
Leibniz tarzı asal çarpım eşleştirmesi kullanır.

Kullanım (modül olarak):
    from eslestirici_mini_app import eslestir
    sonuc = eslestir(
        cikti="kelime_listesi",
        girdiler={"metin": "ifade"},
        uygulama="metin_araclari",
        kabul="gelistirme",
        maks_derinlik=2
    )
    print(sonuc)

Kullanım (CLI):
    python3 eslestirici_mini_app.py
    # veya stdin'den JSON:
    echo '{"cikti":"kelime_listesi","girdiler":{"metin":"ifade"},"uygulama":"metin_araclari","kabul":"gelistirme","maks_derinlik":2}' | python3 eslestirici_mini_app.py --stdin
"""

import json
import itertools
import sys
from typing import Any, Dict, List

# ---------------------------------------------------------------------------
# Gömülü veri (orijinal assets/sozluk.json ve assets/arsiv.jsonl)
# ---------------------------------------------------------------------------
SOZLUK = {
    "etiketler": {
        "kelime_listesi": ["liste", "metin_ogesi"],
        "liste": ["liste"],
        "liste_listesi": ["liste", "ic_ice"],
        "metin": ["metin"],
        "sirali_kelime_listesi": ["liste", "metin_ogesi", "sirali"],
        "tamsayi": ["tamsayi"],
        "tarih": ["tarih"],
    },
    "ozellikler": {
        "altdizi": 29,
        "ayirma": 37,
        "birlestirme": 43,
        "ic_ice": 11,
        "liste": 2,
        "metin": 3,
        "metin_ogesi": 13,
        "permutasyon": 23,
        "sayma": 31,
        "siralama": 41,
        "sirali": 7,
        "tamsayi": 5,
        "tarih": 17,
        "uretim": 19,
    },
    "takma_adlar": {
        "adet": "tamsayi",
        "ayrac_sayisi": "tamsayi",
        "ifade": "metin",
        "sonuc_metni": "metin",
        "sozcukler": "kelime_listesi",
    },
}

ARSIV = [
    {
        "cikti": {"ayrac_sayisi": 5, "kelimeler": 26},
        "girdi": {"metin": 3},
        "islev": "Metni boşluklardan kelimelere ayırır",
        "islev_etiketi": 37,
        "kanit": {"karar": "TECHNICALLY_ACCEPTED", "on_test": "PASS", "truth_level": "bagimsiz"},
        "kimlik": "metin-ayir@1.0.0",
        "kume": "metin_araclari/metin",
        "ozet": "e50e9cdb61d907100ade6c9ec044c5cf3d94b79fdd8521af1fd80e7e4b592472",
    },
    {
        "cikti": {"permutasyonlar": 22},
        "girdi": {"liste": 26},
        "islev": "Listenin bütün permütasyonlarını üretir",
        "islev_etiketi": 437,
        "kanit": {"karar": "TECHNICALLY_ACCEPTED", "on_test": "PASS", "truth_level": "bagimsiz"},
        "kimlik": "liste-permutasyon@1.0.0",
        "kume": "metin_araclari/kombinatorik",
        "ozet": "274dec1415334014450df28cefa71d5dbe1527dbb84fc9c44684f633df736ec8",
    },
    {
        "cikti": {"altdiziler": 22},
        "girdi": {"liste": 26},
        "islev": "Listenin bütün alt dizilerini üretir",
        "islev_etiketi": 551,
        "kanit": {"karar": "TECHNICALLY_ACCEPTED", "on_test": "PASS", "truth_level": "bagimsiz"},
        "kimlik": "liste-altdizi@1.0.0",
        "kume": "metin_araclari/kombinatorik",
        "ozet": "83298323abb424cba14a50df4d8729602d873997cd3218d4d76211558f07dc0c",
    },
    {
        "cikti": {"adet": 5},
        "girdi": {"liste": 2},
        "islev": "Listenin öğe sayısını verir",
        "islev_etiketi": 31,
        "kanit": {"karar": "TECHNICALLY_ACCEPTED", "on_test": "PASS", "truth_level": "bagimsiz"},
        "kimlik": "liste-say@1.0.0",
        "kume": "metin_araclari/kombinatorik",
        "ozet": "5542d6f891a7232ae48688d4144e954d6b69e568b990a56ba62a25fa74c3342d",
    },
    {
        "cikti": {"sirali": 182},
        "girdi": {"liste": 26},
        "islev": "Kelime listesini kod noktası sırasına dizer",
        "islev_etiketi": 41,
        "kanit": {"karar": "TECHNICALLY_ACCEPTED", "on_test": "PASS", "truth_level": "bagimsiz"},
        "kimlik": "liste-sirala@1.0.0",
        "kume": "metin_araclari/liste",
        "ozet": "88e0d7792305d382a2b9e71eb19a401ea402937035efd8a9e66a6850b248b5af",
    },
    {
        "cikti": {"sirali": 182},
        "girdi": {"liste": 26},
        "islev": "Tablo sütun değerlerini sıralar",
        "islev_etiketi": 41,
        "kanit": {"karar": "TECHNICALLY_ACCEPTED", "on_test": "PASS", "truth_level": "bagimsiz"},
        "kimlik": "liste-sirala@1.0.0",
        "kume": "tablo_araclari/siralama",
        "ozet": "88e0d7792305d382a2b9e71eb19a401ea402937035efd8a9e66a6850b248b5af",
    },
    {
        "cikti": {"metin": 3},
        "girdi": {"liste": 26},
        "islev": "Kelime listesini boşlukla metne birleştirir",
        "islev_etiketi": 43,
        "kanit": {"karar": "TECHNICALLY_ACCEPTED", "on_test": "PASS", "truth_level": "bagimsiz"},
        "kimlik": "liste-birlestir@1.0.0",
        "kume": "metin_araclari/metin",
        "ozet": "9b4ec9d94e0953192587e3fac7932bf3c4b104adbc9877e3cfc6cb8eb55c740f",
    },
]

TAVAN = 20000
KABUL = {
    "yayin": lambda k: k["karar"] == "RELEASE_READY",
    "gelistirme": lambda k: k["karar"] in ("BLOCKED", "RELEASE_READY", "TECHNICALLY_ACCEPTED")
    and k["on_test"] == "PASS",
}


class GirdiHatasi(Exception):
    pass


def _etiket(sozluk: dict, ad: str) -> int:
    ad = sozluk["takma_adlar"].get(ad, ad)
    if ad not in sozluk["etiketler"]:
        raise GirdiHatasi(f"Bilinmeyen etiket: {ad}")
    n = 1
    for ozellik in sozluk["etiketler"][ad]:
        n *= sozluk["ozellikler"][ozellik]
    return n


def _adim(d: dict) -> int:
    return 0 if "baslangic" in d else 1 + sum(_adim(c) for c in d["adim"]["girdiler"].values())


def aday_zincirleri_listele(girdi: dict) -> dict:
    """Çıktıdan geriye: hedef | sağlanan ise eşleşir (Leibniz bölünebilirliği)."""
    sozluk = SOZLUK
    satirlar = ARSIV
    hedef = _etiket(sozluk, girdi["cikti"])
    kaynak = sorted((alan, _etiket(sozluk, ad)) for alan, ad in girdi["girdiler"].items())
    onek = girdi["uygulama"] + "/"
    gorulen, paketler = set(), []
    kabul_fn = KABUL.get(girdi.get("kabul", "yayin"), KABUL["yayin"])
    for s in satirlar:
        anahtar = (s["kume"], s["islev_etiketi"])
        if anahtar in gorulen:
            continue
        gorulen.add(anahtar)
        if s["kume"].startswith(onek) and kabul_fn(s["kanit"]):
            paketler.append(s)
    indeks = {}
    for s in paketler:
        for alan, c in sorted(s["cikti"].items()):
            for p in sozluk["ozellikler"].values():
                if c % p == 0:
                    indeks.setdefault(p, []).append((s, alan))
    asallar = sorted(sozluk["ozellikler"].values())
    sayac, kesildi, bellek = [0], [False], {}

    def geri(h: int, derinlik: int):
        if (h, derinlik) in bellek:
            return bellek[(h, derinlik)]
        sonuc = [{"baslangic": alan} for alan, etiket in kaynak if etiket % h == 0]
        if derinlik > 0:
            h_asal = [p for p in asallar if h % p == 0]
            adaylar = min((indeks.get(p, []) for p in h_asal), key=len) if h_asal else []
            for s, calan in adaylar:
                if s["cikti"][calan] % h:
                    continue
                alanlar = sorted(s["girdi"])
                alt = [geri(s["girdi"][a], derinlik - 1) for a in alanlar]
                ad, surum = s["kimlik"].split("@")
                for kombin in itertools.product(*alt):
                    sayac[0] += 1
                    if sayac[0] > TAVAN:
                        kesildi[0] = True
                        break
                    sonuc.append({
                        "adim": {
                            "paket": ad,
                            "surum": surum,
                            "archive_sha256": s["ozet"],
                            "cikti_alani": calan,
                            "girdiler": dict(zip(alanlar, kombin)),
                        }
                    })
        bellek[(h, derinlik)] = sonuc
        return sonuc

    tekil = {}
    maks_derinlik = girdi.get("maks_derinlik", 4)
    maks_aday = girdi.get("maks_aday", 20)
    for d in geri(hedef, maks_derinlik):
        if "adim" in d:
            anahtar = json.dumps(d, sort_keys=True, ensure_ascii=False)
            tekil[anahtar] = d
    sirali = sorted(tekil.values(), key=lambda d: (_adim(d), json.dumps(d, sort_keys=True, ensure_ascii=False)))
    if len(sirali) > maks_aday:
        kesildi[0] = True
    return {
        "adaylar": [{"adim_sayisi": _adim(d), "plan": d} for d in sirali[:maks_aday]],
        "kesildi": kesildi[0],
    }


def eslestir(
    cikti: str,
    girdiler: Dict[str, str],
    uygulama: str,
    kabul: str = "gelistirme",
    maks_derinlik: int = 4,
    maks_aday: int = 20,
) -> dict:
    """Kolay kullanım API'si."""
    girdi = {
        "cikti": cikti,
        "girdiler": girdiler,
        "uygulama": uygulama,
        "kabul": kabul,
        "maks_derinlik": maks_derinlik,
        "maks_aday": maks_aday,
    }
    try:
        return {"ok": True, "result": aday_zincirleri_listele(girdi)}
    except GirdiHatasi as e:
        return {"ok": False, "error": str(e)}
    except Exception as e:
        return {"ok": False, "error": f"INTERNAL: {e}"}


def demo():
    print("=== Skillpack Eşleştirici Mini App Demo ===\n")
    ornekler = [
        {
            "cikti": "kelime_listesi",
            "girdiler": {"metin": "ifade"},
            "uygulama": "metin_araclari",
            "kabul": "gelistirme",
            "maks_derinlik": 2,
        },
        {
            "cikti": "tamsayi",
            "girdiler": {"metin": "ifade"},
            "uygulama": "metin_araclari",
            "kabul": "gelistirme",
            "maks_derinlik": 3,
        },
    ]
    for i, girdi in enumerate(ornekler, 1):
        print(f"--- Örnek {i} ---")
        print(f"İstek: {json.dumps(girdi, ensure_ascii=False)}")
        sonuc = aday_zincirleri_listele(girdi)
        print(f"Aday sayısı: {len(sonuc['adaylar'])}, kesildi: {sonuc['kesildi']}")
        for j, aday in enumerate(sonuc["adaylar"][:3], 1):
            print(f"  {j}. adım_sayisi={aday['adim_sayisi']} plan={json.dumps(aday['plan'], ensure_ascii=False)[:200]}...")
        print()


def main():
    if "--stdin" in sys.argv or not sys.stdin.isatty():
        try:
            ham = sys.stdin.read()
            if not ham.strip():
                demo()
                return
            girdi = json.loads(ham)
            sonuc = aday_zincirleri_listele(girdi)
            print(json.dumps({"ok": True, "result": sonuc}, ensure_ascii=False, indent=2))
        except Exception as e:
            print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
            sys.exit(1)
    else:
        demo()


if __name__ == "__main__":
    main()
