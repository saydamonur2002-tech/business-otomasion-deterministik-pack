# Deterministik regresyon testleri

GitHub Actions: **Deterministik testler**. Push, pull request ve manuel çalıştırma
olaylarında kodu değiştirmeden testler koşulur.

- Mini uygulama: Python 3.10, 3.11, 3.12; standart kütüphane ile mevcut ve yeni testler.
- Yeni regresyonlar: altın plan, zincir derinliği, etiket takma adları,
  küme/kabul izolasyonu, sıralama/tekilleştirme, aday sınırı, farklı hash
  tohumları ve girdi sırası, gerçek CLI ve MCP stdio oturumu.
- Teslimat: eşleştirici 1.3.0-b ve ZIP içindeki doğrulayıcı 6.2.1-b'nin
  mevcut sözleşme ve kural testleri, ayrı pytest süreçlerinde.
- ZIP'in SHA-256 özeti teslimat belgesindeki değerle karşılaştırılır.

Yerel mini uygulama:

```bash
python3 -m unittest discover -s . -p 'test_*.py' -v
python3 otomasyon_betigi.py --dogrula
```

Teslimat testleri için pytest 8.3.5 gerekir. Workflow ilgili komutları içerir.
Doğrulayıcı ZIP değiştiğinde belgeyle birlikte beklenen SHA-256 değerini de
yeniden doğrulayarak güncelleyin.

**Kapsam sınırı:** Mini uygulama aday planları üretir; gerçek paketlerin
başarıyla yürütüldüğünü bu testler kanıtlamaz. Büyük teslimat ZIP'i içindeki
19.200 geçmiş uçtan uca koşu, harici paketler/ikili dosyalar gerektirdiğinden
bu CI kapsamına alınmamıştır.

## İlk yerel doğrulama (28 Aralık 2026)

- Mini uygulama: 22/22 (10 mevcut + 12 yeni).
- Eşleştirici CLI sözleşme vektörleri: 14/15. `uc-alt-tur` mevcut
  arşivdeki `cnf-donusumu@0.1.1` yerine `0.1.0`
  sürümünü ve eski manifest özetini bekliyor. Eski altın vektör
  değiştirilmedi; CI bu farkı başarısızlık olarak gösterecek.
- Doğrulayıcı CLI sözleşme vektörleri: 27/27.
- Yerel ortamda pytest bulunmadığı için paketlerin tam pytest takımları
  yerel olarak çalıştırılmadı; GitHub Actions bunları bağımsız işler olarak koşar.

Sonraki düzeltmede eşleştirici vektörleri mevcut arşiv kayıtlarına uyarlandı.
Özgün teslimattaki `assets/arsiv.jsonl` manifest özeti uyuşmazlığı ayrı olarak
devam eder; bu düzeltme bütünlük kapısını veya özgün ZIP'i değiştirmez.
