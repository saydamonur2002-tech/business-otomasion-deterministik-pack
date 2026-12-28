# Business Otomasyon Deterministik Pack

**Tek dosyalı, kurulumu kolay, deterministik otomasyon eşleştirici.**

Aplikasyonlarda tekrar eden işleri zincirlemek için tasarlanmış basit bir modül. Dış bağımlılık yok, tek Python dosyası. Girdi etiketlerinden istenen çıktıya giden aday planları anında listeler.

---

## Ne işe yarar?

Aplikasyonlarında (metin araçları, tablo araçları vb.) **basit ve kolay kurulabilen otomasyon** sağlar.

- “Bu girdilerden şu çıktıyı nasıl üretirim?” sorusuna cevap verir.
- Mevcut küçük araçları (skillpack’leri) otomatik olarak zincirler.
- Kurulum: dosyayı kopyala, `import` et, çağır. Bitti.

Tek satırlık API ile kullanılır:

```python
from eslestirici_mini_app import eslestir

sonuc = eslestir(
    cikti="kelime_listesi",
    girdiler={"metin": "ifade"},
    uygulama="metin_araclari",
    kabul="gelistirme",
    maks_derinlik=2
)
```

---

## Çalışma Mekanizması

Eşleştirme **Leibniz tarzı asal çarpım** ile yapılır (bölünebilirlik).

1. **Etiketler → asal sayılar**  
   Her etiket (metin, liste, tamsayı vb.) bir veya daha fazla asal özelliğin çarpımıdır.

2. **Arşiv taraması**  
   Seçilen uygulama kümesi içindeki araçlar (skillpack’ler) filtrelenir. Kabul moduna göre (`yayin` / `gelistirme`) geçerli olanlar alınır.

3. **Geriye doğru arama**  
   İstenen çıktı etiketinden başlanır. Hangi araçların çıktısı bu etiketi üretebiliyorsa (bölünebilirlik) onlar aday olur. Girdileri için aynı işlem özyinelemeli olarak tekrarlanır (derinlik sınırına kadar).

4. **Plan üretimi**  
   Bulunan zincirler adım sayısına göre sıralanır, tekrarlar elenir, en kısa ve en uygun adaylar döndürülür.

Sonuç deterministiktir: aynı girdi her zaman aynı plan listesini üretir.

---

## Hızlı Başlangıç

```bash
python3 eslestirici_mini_app.py
```

veya stdin ile:

```bash
echo '{"cikti":"kelime_listesi","girdiler":{"metin":"ifade"},"uygulama":"metin_araclari","kabul":"gelistirme","maks_derinlik":2}' | python3 eslestirici_mini_app.py --stdin
```

---

## Özellikler

- Sıfır dış bağımlılık
- Tek dosya, anında çalışır
- Deterministik ve tekrarlanabilir
- Kolay genişletilebilir arşiv (yeni araç eklemek için sadece veri güncellenir)

---

**Business Otomasyon Deterministik Pack** — Aplikasyonlarında basit otomasyon için.