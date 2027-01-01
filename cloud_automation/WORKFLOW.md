# Workflow + ANTİ-JEPA — otomasyon başlangıcı

**Tasarım lisansı:** Bu belgedeki hak sahibine ait özgün ve telif hakkıyla korunabilir tasarım anlatımı ve çizimi [5846 sayılı Kanun / ayrı ticari lisans](../DESIGN-LICENSE.md) kapsamındadır. Kod örnekleri, komutlar, olgusal ölçümler ve soyut çalışma yöntemleri bu tasarım kısıtlamasına tabi değildir.

**Kapsam:** 106 kayıtlı bulut görevi; 4 mevcut gerçek pilot bağlaması.
Yeni sistemin başlangıcı eski eşleştirici ve 6.2.1-b zincir doğrulayıcıyı çağırmaz.
Orijinal teslim, koordinatör, data_automation.py, capacity.py ve standard_adapter.py korunur.
Bu, yürütücüye sahip olmayan bir görevin yürütücüsünü üretmez. Fabrika çalışma altyapısı yoktur.

```text
Açık task_ids
  -> V1 rule-forward-chain: bağımlı işlerin tanımı
  -> V2 workflow-topological-order: sıralı / eş zamanlı katman
  -> ANTİ-JEPA yöntem hafızası (doğrulanmış sabit tanım)
  -> mevcut coordinator.dispatch ve data otomasyonu
  -> V3: V2 sırasına göre çıktı dizisi
```

İlk maruziyette tanım oluşturulur, bağımsız tam-sayı oracle ile test edilir,
başarılı yöntem tutulur. Çalışma anında hafızadan yöntem alınır; yeni bir
aday aranmaz. Verisiz istek yalnız yöntemi döndürür. Veri verilirse mevcut
işlevler uygulanır. İş verileri, skorlar veya örnek çıktıları hafızada saklanmaz.
Yöntem hafızası bir kaynak parmak izi taşır; kaynak ya da katalog değişirse
yeniden maruziyet gerekir. Çalışan süreç yalnız yöntemleri önbellekler;
kod güncellemesinde süreç yeniden başlatılır.

- `data.05`: doğrulama, `database.03`: SQLite sorgusu.
- `data.12`: raporlama ve `economics.03`: referans enerji hesabı, son katmanda eş zamanlı.
- 102 görev: BLOCKED_NO_EXECUTOR. Bilinmeyen görev: UNKNOWN_TASK.
- Yeni giriş yalnız açık görev kimlikleri kabul eder. Dil ve eski aday seçme
  sistemi sadece ayrı `--legacy` regresyon modunda erişilebilir.

## Tekrar çalıştırma

```sh
python3 -B -m cloud_automation.anti_jepa --memory-out /tmp/methods.json
cmp /tmp/methods.json cloud_automation/verified_methods.json
python3 -B -m unittest -v cloud_automation.test_public_server cloud_automation.test_workflow test_eslestirici test_deterministik_ci
python3 -B otomasyon_betigi.py --dogrula
python3 -B -m cloud_automation.benchmark_workflow --mode old --count 1000
python3 -B -m cloud_automation.benchmark_workflow --mode serial --count 1000
python3 -B -m cloud_automation.benchmark_workflow --mode entry --count 1000
```

GitHub Actions üzerindeki `Workflow benchmark` işi, Windmill olmadan yalnızca
`entry` modunu çalıştırır. Elle başlatırken 1.000, 100.000 veya 1.000.000
sentetik girdi seçilebilir; ilgili kaynaklara yapılan push 1.000 girdi kullanır. Sonuçlar
bağımsız Anti-JEPA oracle ile karşılaştırılır; ölçüm iş özetinde ve
`workflow-benchmark-<tekrar sayısı>` artifact'inde JSON olarak bulunur. Bu tek koşu, eski ve seri yolların
karşılaştırması değildir; runner'a göre süreler değişir.

360 farklı yapay girdi (240 maruziyet, 120 ayrı sınama), 15 görev birleşimi,
1080 alt işlem. 360/360 tam çıktı karşılaştırması doğru. 41 birim/regresyon
testi geçti. 106 görevin tamamı yönlendirme sınamasından geçti; bunların 102'si
bilerek çalıştırılmadı. Son katmanın gerçekten eş zamanlı başlatıldığı ve
sonucun bağımlılık sırasına göre toplandığı test edildi.

İşlem yükü karşılaştırması aynı dört pilot işlemi, 1000 sentetik veriyle üç
tekrarda ölçer. Eski doğrudan yol raporu, yeni yol tüm birleşim çıktısını
döndürür; eski 6.2.1-b matematik/mantık doğrulayıcısı eşdeğer bir iş-yükü
karşılaştırması değildir ve bu yeni yolda kullanılmamıştır. Her koşunun
ölçümü ve özeti [WORKFLOW_TEST_RESULTS.json](WORKFLOW_TEST_RESULTS.json) içinde.
Yeni eş zamanlı başlangıç bu küçük işlerde zaman/CPU maliyetini artırır;
eş zamanlılık daha büyük işler için bir özellik, hızlanma garantisi değildir.
Canlı veri, üretim trafiği veya gerçek enerji/ekonomik maliyet ölçülmedi.
