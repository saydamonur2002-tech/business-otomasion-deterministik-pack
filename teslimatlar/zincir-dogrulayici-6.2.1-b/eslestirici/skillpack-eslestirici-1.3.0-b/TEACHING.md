# Öğretim kaydı: skillpack-eslestirici

Kural sürümü: 1.3.0-b (sürüm-b)

## Uygulanan iş kuralları

- Eşleşme: istenen etiketin çarpımı sağlananınkini tam böler ve istenen özellik sırası sağlananın içinde bozulmadan geçer (çarpım sırayı kaybeder, sıra ayrı tutulur).
- `islev` verilirse zincirin son adımının işlevi aynı kuralla süzülür.
- `kabul` gelistirme: kararı FAIL olmayan ve kendi testleri geçen paket.
- 1.3.0-b, Onur (16 Ara 14:51): "kaldır hepsini". Onun sözünden gelmeyen varsayılan ve sınırlar kaldırıldı: `maks_derinlik` varsayılanı 4 ve üst sınırı 5 (artık zorunlu), `kabul` varsayılanı (verilmezse süzme yok), metin uzunluğu 64 ve girdi alanı sayısı 1..16. 64 KB kaldı.
- Arama derinlik derinlik yapılır; plan sınırı aşılırsa bir önceki derinliğin tam sonucu döner, `kesildi` true olur.
- Aynı küme ve işlev etiketine sahip ikinci paket benzersizlik ihlalidir; INTERNAL_ERROR verir. Eş anlamlı etiket veya işlev (aynı özellik sırası) de INTERNAL_ERROR verir.
- Adaylar adım sayısı, sonra planın JCS metni sırasıyla dizilir.
- Paket çağrılmaz; doğrulama akış yürütücüsünündür.
- Sürüm-b. Onur (16 Ara 14:33): "Ek bir test yap. Zincir ve işlem sınırsız. ... Bu sürüm-b olarak say." Arama tavanı (20.000 plan) kaldırıldı; `maks_aday`'in üst sınırı ve varsayılanı kaldırıldı, verilmezse aday sınırı yok. 64 KB çıktı sınırı kaldı ("64 kb ise zaten olmalı"). Ölçüm: tavansız ağır sorgu (fol, derinlik 5) 70 saniyede 13,5 GB belleğe çıktı ve durduruldu; 10 saniyelik süre sınırında bitmez.
- `maks_aday` en çok 100 (1.2.0). Onur (16 Ara 14:17): "100 zincir". 50 sınırı Onur'un kuralı değildi. Arama sınırı (20.000 plan) ve 64 KB çıktı sınırı değişmedi; liste bunlarda yine kesilebilir ve `kesildi` true olur.

## Sınırlar

- `derinlik-asgari`: maks_derinlik 1 yalnız tek adımlı zincirleri verir; 0 ve verilmemesi INVALID_INPUT (1.3.0'da 6 geçerli).

## Vektör kimliğiyle bağlı örnekler

- `uc-takma-ad`: `{"cikti":"sozcukler","girdiler":{"metin":"sonuc_metni"},"kabul":"gelistirme","maks_derinlik":1,"uygulama":"metin_araclari"}` → `{"ok":true,"result":{"adaylar":[{"adim_sayisi":1,"plan":{"adim":{"archive_sha256":"e50e9cdb61d907100ade6c9ec044c5cf3d94b79fdd8521af1fd80e7e4b592472","cikti_alani":"kelimeler","girdiler":{"metin":{"baslangic":"metin"}},"paket":"metin-ayir","surum":"1.0.0"}}}],"kesildi":false}}`
- `tipik-zincir-yok`: `{"cikti":"tarih","girdiler":{"metin":"metin"},"kabul":"gelistirme","maks_derinlik":2,"uygulama":"metin_araclari"}` → `{"ok":true,"result":{"adaylar":[],"kesildi":false}}`
- `sinir-derinlik-1`: `{"cikti":"kelime_listesi","girdiler":{"metin":"ifade"},"kabul":"gelistirme","maks_derinlik":1,"uygulama":"metin_araclari"}` → `{"ok":true,"result":{"adaylar":[{"adim_sayisi":1,"plan":{"adim":{"archive_sha256":"e50e9cdb61d907100ade6c9ec044c5cf3d94b79fdd8521af1fd80e7e4b592472","cikti_alani":"kelimeler","girdiler":{"metin":{"baslangic":"metin"}},"paket":"metin-ayir","surum":"1.0.0"}}}],"kesildi":false}}`
- `sinir-derinlik-sifir`: `{"cikti":"kelime_listesi","girdiler":{"metin":"ifade"},"kabul":"gelistirme","maks_derinlik":0,"uygulama":"metin_araclari"}` → `{"error":{"code":"INVALID_INPUT","message":"Girdi koşulları karşılanmadı."},"ok":false}`
- `uc-bilinmeyen-etiket`: `{"cikti":"renk","girdiler":{"metin":"ifade"},"kabul":"gelistirme","maks_derinlik":2,"uygulama":"metin_araclari"}` → `{"error":{"code":"INVALID_INPUT","message":"Girdi koşulları karşılanmadı."},"ok":false}`
- `gecersiz-eksik-cikti`: `{"girdiler":{"metin":"metin"},"uygulama":"metin_araclari"}` → `{"error":{"code":"INVALID_INPUT","message":"Girdi koşulları karşılanmadı."},"ok":false}`
- `gecersiz-kabul`: `{"cikti":"kelime_listesi","girdiler":{"metin":"ifade"},"kabul":"hepsi","maks_derinlik":2,"uygulama":"metin_araclari"}` → `{"error":{"code":"INVALID_INPUT","message":"Girdi koşulları karşılanmadı."},"ok":false}`
- `tipik-varsayilan-kabul`: `{"cikti":"kelime_listesi","girdiler":{"metin":"ifade"},"maks_derinlik":2,"uygulama":"metin_araclari"}` → `{"ok":true,"result":{"adaylar":[{"adim_sayisi":1,"plan":{"adim":{"archive_sha256":"e50e9cdb61d907100ade6c9ec044c5cf3d94b79fdd8521af1fd80e7e4b592472","cikti_alani":"kelimeler","girdiler":{"metin":{"baslangic":"metin"}},"paket":"metin-ayir","surum":"1.0.0"}}},{"adim_sayisi":2,"plan":{"adim":{"archive_sha256":"88e0d7792305d382a2b9e71eb19a401ea402937035efd8a9e66a6850b248b5af","cikti_alani":"sirali","girdiler":{"liste":{"adim":{"archive_sha256":"e50e9cdb61d907100ade6c9ec044c5cf3d94b79fdd8521af1fd80e7e4b592472","cikti_alani":"kelimeler","girdiler":{"metin":{"baslangic":"metin"}},"paket":"metin-ayir","surum":"1.0.0"}}},"paket":"liste-sirala","surum":"1.0.0"}}}],"kesildi":false}}`
- `tipik-islev-suzgeci`: `{"cikti":"liste","girdiler":{"metin":"ifade"},"islev":"permutasyon_uretimi","maks_derinlik":2,"uygulama":"metin_araclari"}` → `{"ok":true,"result":{"adaylar":[{"adim_sayisi":2,"plan":{"adim":{"archive_sha256":"274dec1415334014450df28cefa71d5dbe1527dbb84fc9c44684f633df736ec8","cikti_alani":"permutasyonlar","girdiler":{"liste":{"adim":{"archive_sha256":"e50e9cdb61d907100ade6c9ec044c5cf3d94b79fdd8521af1fd80e7e4b592472","cikti_alani":"kelimeler","girdiler":{"metin":{"baslangic":"metin"}},"paket":"metin-ayir","surum":"1.0.0"}}},"paket":"liste-permutasyon","surum":"1.0.0"}}}],"kesildi":false}}`
- `tipik-mantik-islev`: `{"cikti":"oge-dizisi-listesi","girdiler":{"dizi":"oge-dizisi"},"islev":"alt-dizi-uretimi","maks_derinlik":1,"uygulama":"mantik"}` → `{"ok":true,"result":{"adaylar":[{"adim_sayisi":1,"plan":{"adim":{"cikti_alani":"alt_diziler","girdiler":{"dizi":{"baslangic":"dizi"}},"manifest_sha256":"67983eb7c7cfa06d6946e6659539587fef97c0b467f754d8df560d32f015ceca","paket":"alt-dizi-uretimi","surum":"0.1.0"}}}],"kesildi":false}}`
- `uc-alt-tur`: `{"cikti":"onerme-formulu@aima","girdiler":{"formul":"onerme-formulu@aima"},"maks_derinlik":1,"uygulama":"mantik"}` → `{"ok":true,"result":{"adaylar":[{"adim_sayisi":1,"plan":{"adim":{"cikti_alani":"sonuc","girdiler":{"ifade":{"baslangic":"formul"}},"manifest_sha256":"247bf13714380eae3b83abb33612df9b0a388f75db039e7e3e7825e9f6289c66","paket":"ima-giderme","surum":"0.1.0"}}},{"adim_sayisi":1,"plan":{"adim":{"cikti_alani":"sonuc","girdiler":{"ifade":{"baslangic":"formul"}},"manifest_sha256":"ddf8816070389fe81865fcefae0236bd0df73eae19726ebdf2639f8ea89af1eb","paket":"cnf-donusumu","surum":"0.1.1"}}}],"kesildi":false}}`
- `uc-bilinmeyen-islev`: `{"cikti":"liste","girdiler":{"metin":"ifade"},"islev":"uretim","maks_derinlik":2,"uygulama":"metin_araclari"}` → `{"error":{"code":"INVALID_INPUT","message":"Girdi koşulları karşılanmadı."},"ok":false}`
- `gecersiz-sondaki-lf`: `{"cikti":"kelime_listesi","girdiler":{"metin":"ifade"},"kabul":"gelistirme","maks_derinlik":2,"uygulama":"metin_araclari\n"}` → `{"error":{"code":"INVALID_INPUT","message":"Girdi koşulları karşılanmadı."},"ok":false}`

Uzun girdili vektörler yalnız kimlikleriyle `tests/vectors.json` içindedir.
