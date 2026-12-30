# Business Otomasyon Deterministik Pack

**İşe özel deterministik otomasyon. Bağımsız, otonom ve eş zamanlı koordine edilen paketler.**

Bu proje genel amaçlı bir yapay zekâ değil, kapsamı önceden belirlenmiş aplikasyon işlerini otomatikleştirmek için tasarlanmış modüler bir otomasyon sistemidir.

anti-JEPA bu tasarıma baglı ve bagımsız ayrı eserdir.koşullar onun içinde geçerlidir.

## Lisanslar ve telif hakları

| Kullanım | Geçerli koşullar |
| --- | --- |
| Depo sahibine ait yazılım, betikler ve kod örnekleri | [GNU GPL v3](LICENSE) koşullarıyla ticari kullanım serbesttir. Tasarım telifi uygulanmaz. |
| Açıkça işaretli özgün çizimler, şemalar ve tasarım anlatımları | [Sanatçı ve eser sahibi atfı](ARTIST-LICENSE.md) ve [tasarım lisansı ve [5846 sayılı Fikir ve Sanat Eserleri Kanunu](<5846 sanatcı eseri>)](DESIGN-LICENSE.md) |
| Korunan tasarımın izin gerektiren ticari kullanımı | [Ayrı yazılı ticari lisans](COMMERCIAL-LICENSE.md) kapsamında ilgili işin 12 aylık cari kazancından %5 sanatçı payı alınır. Şirketin yıllık zararı bu kazançtan düşülmez. Tasarımın ilgili işte sağladığı yıllık verimlilik artışı %60’ı aşarsa aynı kazançtan %5 ek prim alınır. |

Ayrı lisanslı bileşenler ve arşiv teslimleri kendi koşullarını korur. [İki becerinin MIT lisansı ve bildirimleri](cloud_automation/skills/README.md) geçerliliğini sürdürür.

## Amaç ve kapsam

- Her paket, yalnızca kendisine tanımlanan işi gerçekleştirir.
- Paketler işlevlerine göre özelleştirilir; farklı görev kümeleri birbirinden ayrık tutulur.
- Birden fazla bağımsız paket gerektiğinde eş zamanlı olarak koordine edilebilir.
- Amaç tek bir modele mümkün olan en fazla işi yüklemek değil, her işi uygun ve dar kapsamlı otomasyona vermektir.
- Aynı koşullarda aynı girdinin aynı sonucu üretmesi, sonuçların doğrulanabilir olması ve belirsiz sonuçların kesinmiş gibi sunulmaması esastır.

Sistem LLM değildir ve çalışması için dil modeli gerektirmez. Genel amaçlı karar verme veya bağımsız biçimde görev kapsamını genişletme iddiası taşımaz; ANTİ-JEPA yalnız önceden tanımlı yöntemleri maruziyetle sınar.

## Uygulama alanı

Tanımlı girdi ve çıktı sözleşmelerine sahip tekrarlanabilir aplikasyon görevleri; veri işleme, iş kurallarının denetlenmesi ve ayrık görevlerin koordinasyonu.

Her kullanım alanı kendi iş kurallarına göre özelleştirilir. Veritabanı ve diğer dış sistemlere ilişkin işlemler, uygulamaya özel entegrasyonlar üzerinden gerçekleştirilir.

## Kullanım

Yeni normal işlem yolu (bulut otomasyonu pilotu):

```text
Görev tanımı → Workflow + ANTİ-JEPA yöntem hafızası
    → V1: nedensel parçalama → V2: bağımlılık sırası / eş zamanlı katmanlar
    → mevcut otomasyon betikleri ve koordinatör
    → V3: sıralı birleşim çıktısı
```

Veri olmadan sadece otomasyon tanımı (işlem yapılmaz):

```bash
python3 otomasyon_betigi.py --dogrula
echo '{"task_ids":["data.12","economics.03"]}' | python3 otomasyon_betigi.py --stdin
python3 mcp_server.py
```

`reference` girdisi ayrıca verilirse yalnız tanımlı 4 pilot iş çalışır. ANTİ-JEPA yöntemi sentetik mikro örneklerle sınar; hafızaya yalnız yöntem tanımı girer. Ödül, ceza, dil kümesi, aday arama ve zincir-doğrulayıcı çağrısı yeni yolda yoktur. Mevcut 36 grup / 106 görevden 102'si yürütücüsüzdür; çalıştırılmaz.

Eski 6.2.1-b teslimi ve eşleştirici, karşılaştırma/arşiv için korunur. Eski mini-app yolu yalnız açık `--legacy` ile otomasyon CLI/MCP üzerinden seçilebilir. Yeni işletim ve ölçüm detayları: [Workflow testi ve ölçüm](cloud_automation/WORKFLOW.md).

Bu README, kullanım kapsamını ve ölçülen sonuçları açıklar; ayrıntılı iç mekanizma ve özel tasarım kuralları kapsam dışındadır.

## Test sonuçları — 29 Aralık 2026

Aşağıdaki değerler farklı koşuların ölçümleridir; tek bir üretim testi veya birbirine eklenebilir benzersiz görev sayıları olarak değerlendirilmemelidir. B sürümünün ek doğrulama ve insan denetimi içeren deneysel değişiklikleri ayrı dalda test edilmiştir; ana dalın parçası oldukları varsayılmamalıdır.

| Test | Ölçülen sonuç |
| --- | ---: |
| B sürümü, ayrık görev yükü | 50.000 / 50.000 doğru |
| İlk yük testinde paket çağrısı | 60.000 |
| İlk yük testinde süre | 144,77 sn |
| Kalıcı iş akışı koordinasyonu | 1.584 / 1.584 tamamlandı |
| Ek sonuç doğrulaması, ayrı deney dalı | 5.000 / 5.000 doğru |
| İnsan denetimi kuralları, yerel birim testleri | 23 / 23 geçti |
| Aynı deney dalında GitHub Actions | 15 geçti, 8 atlandı |
| Karar sınırı ve belirsizlik testi | 239 / 340 doğrudan doğrulandı, 101 denetime ayrıldı |
| Denetime ayrılan sonuçların bağımsız kontrolü | 101 / 101 gerçek sonuç bağımsız olarak belirlendi |
| Veri yönetimi ve eş zamanlı yük testi | 13.568 / 13.568 beklenen sonuç |
| Veri yönetimi testinde yanlış işlem / bütünlük hatası | 0 |

Karar sınırı testinde denetime ayrılan 101 durumun 39'unda ilk sonuç doğru fakat otomatik doğrulama tamamlanamamış, 62'sinde ilk otomasyon kesin sonuç üretememiştir. Bağımsız kontrol bu 101 durumu aydınlatmıştır; bu, otomasyonun hepsini kendiliğinden çözdüğü veya insan onayının tamamlandığı anlamına gelmez.

### Veri yönetimi ve iş yükü

Yerel SQLite veritabanında sentetik kayıtlar üzerinde gerçek okuma, ekleme, güncelleme, silme, özetleme ve ilişki görevleri çalıştırılmıştır. Paketler iş kurallarını denetlemiş, veritabanı işlemleri harici test entegrasyonu tarafından yürütülmüştür. 16 ayrık veri kümesi ve 1 milyon kayda kadar veri kullanılmıştır.

| Görev sayısı | Süre (sn) | Görev/sn |
| ---: | ---: | ---: |
| 256 | 0,90 | 282,96 |
| 512 | 1,76 | 291,14 |
| 1.024 | 3,42 | 299,68 |
| 2.048 | 7,09 | 288,75 |
| 4.096 | 15,52 | 263,87 |

Tablo: 100.000 başlangıç kaydı, 4 eş zamanlı işçi. İş yükü 16 kat arttığında süre 17,16 kat arttı. Bu test aralığında süre artışı yaklaşık doğrusaldır; ölçülen kuvvet yasası üssü 1,025'tir. Bu, genel bir karmaşıklık garantisi veya üstel hızlanma iddiası değildir.

| Eş zamanlı işçi | Görev/sn | 1 işçiye göre hızlanma |
| ---: | ---: | ---: |
| 1 | 86,98 | 1,00× |
| 2 | 163,41 | 1,88× |
| 4 | 278,96 | 3,21× |
| 8 | 385,13 | 4,43× |

Tablo: aynı 1.024 görev, 100.000 başlangıç kaydı. Veri yönetimi koşularının toplamında 15.331 paket çağrısı, 10.015 izinli görev, 3.553 doğru biçimde reddedilen görev ve 4.879 kayıt değiştiren işlem doğrulandı.

### Ölçümlerin sınırları

- Bu sonuçlar belirli test verileri, donanım, sürümler ve yerel çalışma ortamı için geçerlidir.
- Veri yönetimi deneyi gerçek SQL üzerinde yapılmıştır; canlı uzak sunucu veya üretim API testi değildir.
- Aynı 1.024 görevli referans koşusunda doğrudan SQL ve referans iş kuralı uygulaması 1.016,22 görev/sn; paketli doğrulama 299,68 görev/sn üretmiştir. Ek doğrulamanın işlem maliyeti vardır.
- Ek doğrulamalı 5.000 görev koşusu 142,82 görev/sn, önceki aynı iş yükü 378,59 görev/sn üretmiştir.
- Önceki standart eşleştirici testinde mevcut beklenti uyuşmazlıkları nedeniyle 35/39 test geçmiştir. Atlanan GitHub testleri yerel çalıştırılabilir paketlerin repoda bulunmamasından kaynaklanır.
- Bu ölçümler bütün sektörler için doğruluk, verimlilik, LLM üstünlüğü veya genel matematiksel karmaşıklık iddiası oluşturmaz.

---

**Yaklaşım:** Dar kapsam. İşe özel paket. Ayrık görev. Eş zamanlı koordinasyon.
