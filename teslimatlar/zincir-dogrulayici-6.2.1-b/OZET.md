# Zincir doğrulayıcı 6.2.1-b: çıktı özeti

Sayılar sonuclar/kap64b/*.jsonl dosyalarından sayıldı. "Doğru" = kaba kuvvetle (kahin.py) aynı sonuç.
Koşu 16 Ara 2026, 14:07'de bitti (sonuclar/kap64b.bitti). 12 koşu, 19.200 test.

| Koşu | Test | Doğru | Farklı | Bilmiyorum | Çalışmadı |
|---|---|---|---|---|---|
| g1-1600 | 1600 | 1600 | 0 | 0 | 0 |
| g1-1600-karisik1 | 1600 | 1600 | 0 | 0 | 0 |
| g1-1600-karisik2 | 1600 | 1600 | 0 | 0 | 0 |
| g1-1600-karisik3 | 1600 | 1600 | 0 | 0 | 0 |
| g2-1600 | 1600 | 1600 | 0 | 0 | 0 |
| aktarim-1600 | 1600 | 1600 | 0 | 0 | 0 |
| g1-1600z | 1600 | 1588 | 0 | 0 | 12 |
| g1-1600z-karisik1 | 1600 | 1588 | 0 | 0 | 12 |
| g1-1600z-karisik2 | 1600 | 1588 | 0 | 0 | 12 |
| g1-1600z-karisik3 | 1600 | 1588 | 0 | 0 | 12 |
| g2-1600z | 1600 | 1588 | 0 | 0 | 12 |
| aktarim-1600z | 1600 | 1588 | 0 | 0 | 12 |

- 1600: temel set. 1600z: zor set. karisik1-3: aynı testler başka sırada. g2: g1'in ilke hafızasıyla. aktarim: eski 480 testin ilke hafızasıyla (testler/kap54/...).
- Çalışmadı (12, her zor koşuda aynı): T4-z8 çift numaralılar (2, 4, …, 24), doğrulayıcı INPUT_TOO_LARGE.
  Araç var (alt-dizi-uretimi@0.1.0), eşleştirici 2 aday buldu, zincir 4.096 alt diziyi yazdı.
  Doğrulayıcıya giden girdi 107.101 B, bunun 106.498 B'si bu cevap; sınır 65.536 B. Ayrıntı: sonuclar/t4z8/OKU.md.

## Önceki sürümle karşılaştırma (dosyalardan)
- 6.2.0-b (eski paketler): 1600 setinde her koşu 1581 doğru / 0 farklı / 12 bilmiyorum / 7 çalışmadı.
  Zor set yarım kaldı (konteyner yeniden başladı, sonra yeni kod için durduruldu).
- 12 bilmiyorum, dört pakete yazılan kural (boş/hep doğru ya da tekrar eden parça eklenmez) ve
  doğrulayıcının sabit True'yu CNF sayması (Onur: "Saysın") ile 12/12 kaba kuvvetle aynı oldu.
- 7 çalışmadı (1600 seti) bu sürümde 0.
