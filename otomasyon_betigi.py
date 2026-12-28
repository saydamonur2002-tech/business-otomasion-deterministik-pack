#!/usr/bin/env python3
"""Deterministik eşleştirme için yerel otomasyon ve doğrulama betiği."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

from eslestirici_mini_app import aday_zincirleri_listele


DEFAULT_REQUEST: Dict[str, Any] = {
    "cikti": "kelime_listesi",
    "girdiler": {"metin": "ifade"},
    "uygulama": "metin_araclari",
    "kabul": "gelistirme",
    "maks_derinlik": 2,
    "maks_aday": 20,
}


def calistir(request: Dict[str, Any]) -> Dict[str, Any]:
    result = aday_zincirleri_listele(request)
    return {"ok": True, "request": request, "result": result}


def main() -> int:
    parser = argparse.ArgumentParser(description="Skillpack eşleştirme otomasyonu")
    parser.add_argument("--girdi", type=Path, help="JSON istek dosyası")
    parser.add_argument("--stdin", action="store_true", help="JSON isteğini stdin'den oku")
    parser.add_argument("--cikti-dosyasi", type=Path, help="Sonucu JSON dosyasına yaz")
    parser.add_argument("--dogrula", action="store_true", help="Deterministik tekrar ve doğrulama uygula")
    args = parser.parse_args()

    try:
        if args.stdin:
            request = json.loads(sys.stdin.read())
        elif args.girdi:
            request = json.loads(args.girdi.read_text(encoding="utf-8"))
        else:
            request = dict(DEFAULT_REQUEST)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(json.dumps({"ok": False, "error": f"Geçersiz JSON: {exc}"}, ensure_ascii=False))
        return 2
    except OSError as exc:
        print(json.dumps({"ok": False, "error": f"Dosya hatası: {exc}"}, ensure_ascii=False))
        return 2

    try:
        report = calistir(request)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 2

    if args.dogrula:
        try:
            tekrar = calistir(request)
        except Exception as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
            return 2
        canonical_once = json.dumps(report, ensure_ascii=False, sort_keys=True)
        canonical_twice = json.dumps(tekrar, ensure_ascii=False, sort_keys=True)
        report["dogrulama"] = {
            "deterministik": canonical_once == canonical_twice,
            "aday_sayisi": len(report["result"]["adaylar"]),
            "kesildi": report["result"]["kesildi"],
        }
        if not report["dogrulama"]["deterministik"] or report["result"]["kesildi"]:
            report["ok"] = False

    rendered = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True)
    if args.cikti_dosyasi:
        try:
            args.cikti_dosyasi.parent.mkdir(parents=True, exist_ok=True)
            args.cikti_dosyasi.write_text(rendered + "\n", encoding="utf-8")
        except OSError as exc:
            print(json.dumps({"ok": False, "error": f"Çıktı dosyası hatası: {exc}"}, ensure_ascii=False))
            return 2
    print(rendered)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
