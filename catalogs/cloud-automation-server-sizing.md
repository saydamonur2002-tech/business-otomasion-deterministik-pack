# Bulut otomasyon kataloğu — sunucu iş hacmi ve Skillpack standardı

Tasarım eki / 2026-12-29. Katalog: `cloud-automation-triplets.json`.
Bu belge çalışma davranışı, kaynak kodu, kabul kapısı veya normatif standardı değiştirmez.

## 1. Dayanaklar ve normatif ayrım

- [Skillpack Standardı v3.0.0, §1, §3, §5, §6, §10 ve Ek A](https://github.com/saydamonur2002-tech/skillpack-factory/blob/3cdaadf86b8c05a3a1d3616f86f7ae1c7d8c6686/SKILLPACK_STANDARDI-v3.0.0.md).
- [Business otomasyon, README / test sonuçları](https://github.com/saydamonur2002-tech/business-otomasion-deterministik-pack/blob/519eab555e29d1c8f1a251ec37116a773d17ab3e/README.md).
- [Sunucu ve izolasyon prototipi F8](https://github.com/saydamonur2002-tech/skillpack-factory/blob/3cdaadf86b8c05a3a1d3616f86f7ae1c7d8c6686/chain/sunucu/README.md).

Standarttaki function profili tek bir görev, tek CLI girişi, ağsız ve yalıtılmış yürütme, açık JSON girdi/çıktı sözleşmesi, her çağrıda ayrı işçi ve doğrulama ister. Girdi üst sınırı 65.536 bayt; duvar süresi 10.000 ms; CPU süresi 1–10.000 ms; bellek, süreç ve çıktı limitleri paket künye `limits` alanında sayısal olarak ilan edilir (çıktı limiti en az 512 bayt). Bunlar sunucu-geneli kapasite veya bütün paketlerin aynı tüketimde çalışacağı anlamına gelmez.

36 üçlü grup bir sınıflandırmadır, tek işlevli paket veya zorunlu üç adımlı zincir değildir. 106 katalog kalemi henüz 106 standarda uygun işlev paketi değildir: VM yaşam döngüsü, dosya işlemleri ve CRUD gibi bileşik kalemler bağımsız işlere ayrılmalıdır. Belirlenmiş işlemin kural denetimi ve planı ağsız Skillpack'te; gerçek bulut API çağrısı, kalıcı veri işlemi, dosya aktarımı gibi dış etkiler mevcut uygulamaya özel entegrasyonda kalır. Dış entegrasyon yetki, idempotent işlem kimliği, uygun hata yönetimi ve gerçek sonuç kontrolü gerektirir. Bir sağlayıcıdaki gerçek işlem, çevrimdışı paket testinden geçmiş sayılmaz. F8 prototipi yalnız geri döngü adresinde dinler; üretim ağına açılmak bu belgede önerilmez.

## 2. Hacim sınıfları (tasarım önerisi; ölçüm sonucu değildir)

- K — kontrol/olay temelli yönetim: istek, durum değişikliği veya karar başına.
- A — akış/sürekli trafik: saniye başına istek, kayıt, mesaj, olay ve bayt.
- B — toplu/yoğun kaynak yükü: iş başına CPU-s, RAM, disk/ağ hacmi ve süre.

K/A/B etiketi görevlerin tipik icra biçimini gösterir. Hacmin düşük veya yüksek olduğu ölçülmeden ilan edilmez. Karma grupların üyeleri ve gerçek dış uygulama ayrı ölçülür. Aşağıdaki sayaçlar koordinatörün mevcut görevlerin çağrı hacmine göre kapasite hesabı yapabilmesi içindir; yeni otomasyon veya özel yürütme kuralı eklemez.

| Grup | İşlev | Tipik profil | İş hacmi ölçüsü | Ek kaynak ölçüleri |
|---|---|---|---|---|
| CLOUD-G01 | Çalıştırma ortamı | K | ortam işlemi/sn | VM/konteyner başlatma süresi, tahsis edilen CPU/RAM |
| CLOUD-G02 | İşlem kaynağı | K | tahsis kararı/sn | CPU/GPU/RAM kullanım oranı ve tahsis edilen kaynak |
| CLOUD-G03 | İş yükü yürütme | B/K | iş/sn; eşzamanlı iş | iş CPU-s, RAM, kuyruk gecikmesi |
| CLOUD-G04 | Depolama türleri | K | depolama kaynağı işlemi/sn | kapasite; gerçek aygıt IOPS ve MB/sn |
| CLOUD-G05 | Dosya yaşam döngüsü | A/B | dosya/sn; bayt/sn | aktarım, IOPS, depolama kapasitesi |
| CLOUD-G06 | Depolama kurtarma ve kapasite | B/K | yedekleme veya geri yükleme işi/sn; bayt/sn | depolama/net bant genişliği ve kurtarma süresi |
| CLOUD-G07 | Veritabanı yaşam döngüsü | K/B | şema veya taşıma işi/sn; aktarılan bayt/sn | DB kilit süresi, CPU, disk/ağ |
| CLOUD-G08 | Veri sorgusu ve kayıt işlemi | A | sorgu veya işlem/sn | işlem gecikmesi, DB CPU, IOPS |
| CLOUD-G09 | Veritabanı sürekliliği ve erişim performansı | A/B | çoğaltılan kayıt/sn; yedeklenen bayt/sn; önbellek isabeti | DB disk, ağ ve bellek |
| CLOUD-G10 | Ağ adresleme | K | ağ yapılandırma değişikliği/sn | uygulama gecikmesi ve API kotası |
| CLOUD-G11 | Trafik dağıtımı | A | istek/sn; aktarım baytı/sn | ağ kapasitesi, gecikme ve hata oranı |
| CLOUD-G12 | Ağ sınırları | K/A | politika değişikliği/sn; bağlantı/sn | bağlantı sayısı, ağ kapasitesi |
| CLOUD-G13 | Kimlik ve roller | A/K | kimlik doğrulama/sn; rol değişikliği/sn | CPU, kimlik doğrulama gecikmesi |
| CLOUD-G14 | Kriptografik işlemler | A/B | kriptografik operasyon/sn; şifrelenen bayt/sn | CPU, varsa kripto donanımı, veri hacmi |
| CLOUD-G15 | Güvenlik denetimi | K/B | denetlenen kaynak/sn; taranan bayt/sn | CPU, API kotası, tarama süresi |
| CLOUD-G16 | Derleme hazırlığı | B | derleme işi/sn | CPU-s, RAM, disk I/O |
| CLOUD-G17 | Paket doğrulama ve yayımlama | B/K | test veya paket/sn; yayımlama işlemi/sn | CPU-s, RAM, paket boyutu, dış API |
| CLOUD-G18 | Sürüm dağıtımı | K/B | dağıtım işlemi/sn | dağıtım süresi, ağ, kapasite |
| CLOUD-G19 | Telemetri | A | ölçüm, günlük veya iz olayı/sn; bayt/sn | yazma IOPS, ağ ve saklama kapasitesi |
| CLOUD-G20 | Sistem arızası tespiti | A/K | sağlık kontrolü/sn; arıza olayı/sn | algılama gecikmesi, sorgu oranı |
| CLOUD-G21 | Performans ve alarm | A/K | ölçüm/sn; alarm/sn | işlem gecikmesi, CPU, kuyruk |
| CLOUD-G22 | Veri alımı ve aktarımı | A/B | kayıt/sn; bayt/sn | I/O, ağ, CPU |
| CLOUD-G23 | Veri dönüştürme | A/B | kayıt/sn; bayt/sn | CPU-s, RAM, I/O |
| CLOUD-G24 | Veri doğrulama ve sınıflama | A/B | kayıt/sn; bayt/sn | CPU-s, RAM, doğruluk |
| CLOUD-G25 | Veri akışı ve rapor | A/B | olay/sn; rapor işi/sn | CPU, RAM, I/O ve çıktı boyutu |
| CLOUD-G26 | Entegrasyon tetikleyicileri | A | API/Webhook/olay/sn | ağ, dış kota, gecikme |
| CLOUD-G27 | Görev sıralama ve kuyruklama | A | mesaj veya görev/sn | kuyruk uzunluğu, gecikme, RAM |
| CLOUD-G28 | Eşzamanlı görev denetimi | A | görev/sn; eşzamanlı iş | CPU, RAM, bağımlılıklar ve tekrar oranı |
| CLOUD-G29 | Tüketim ve maliyet ölçümü | A/B | ölçüm/sn; işlenen kaydın sayısı | ölçüm I/O, CPU, enerji verisi |
| CLOUD-G30 | Kota ve bütçe | K/B | kota/bütçe kararı/sn; fatura işi/sn | hesap CPU-s, denetim ve API kotası |
| CLOUD-G31 | Otomatik arıza kurtarma | K | arıza olayı/sn | kurtarma süresi, ayrılmış yedek kapasite |
| CLOUD-G32 | Felaket kurtarma ve bütünlük | B/K | eşitlenen veya doğrulanan bayt/sn; kurtarma işi/sn | disk/ağ, kurtarma süresi |
| CLOUD-G33 | Güvenli altyapı hazırlığı | K | altyapı yapılandırma işlemi/sn | yetki ve dağıtım gecikmesi |
| CLOUD-G34 | Hizmet erişilebilirliği denetimi | A/K | kontrol veya denetim kaydı/sn | gecikme, I/O, ağ |
| CLOUD-G35 | Kalıcı iş akışı | A | iş akışı/sn; adım/sn | durum kaydı IOPS, kuyruk gecikmesi |
| CLOUD-G36 | Kaynak verimliliği | K/B | kaynak ölçümü veya önerisi/sn | CPU, kapasite ölçümü, kaynak etkisi |

## 3. Kaynak oranı ve kapasite hesabı

Her bağımsız görev i için ölç:

- lambda_i: tepe veya tanımlı yük penceresindeki kabul edilen görev/sn; tekrar ve zincir çağrıları ayrıca sayılır.
- c_i: işlemci-saniye/görev (paket, koordinasyon ve dış entegrasyon maliyetlerini ayrı kaydet).
- t_i: uçtan uca görev süresi (sn/görev), p50/p95/p99 ve başarısızlık.
- m_i: eş zamanlı işçi başına bellek üst sınırı ve ölçülen tepe RAM.
- d_i, b_i: görev başına disk ve ağ baytları; IOPS ve istek kotaları ayrıca ölçülür.

CPU yükü C = sum(lambda_i * c_i) (CPU-s/sn); görevin CPU hacim payı = lambda_i * c_i / C (C > 0).
Ağ bant genişliği = sum(lambda_i * b_i); disk bant genişliği = sum(lambda_i * d_i). Disk ve ağ paylarını kendi toplamlarıyla hesapla. CPU, RAM, disk, ağ ve GPU farklı birimlerdir, ölçülmeden tek bir yüzdeye toplanmaz. Ortalama eş zamanlılık kararlı sistemde sum(lambda_i * t_i); kuyruk ve ani yoğunluk için tepe eş zamanlılık ayrıca ölçülür. RAM bütçesinde eş zamanlı işçi sayısı × ilan edilen işçi bellek limiti ile koordinatör/işletim sistemi payı ayrıca ayrılır.

Sürdürülebilir kapasite S (görev/sn) gerçek hedef donanımda ve hedef SLA ile ölçülür.
Talep Q (görev/sn) için eşdeğer sunucu sayısının başlangıç tahmini ceil(Q / (u * S)); u seçilen emniyetli kapasite kullanım hedefi (0 < u <= 1). Çok sunuculu ölçeklenme, veri tabanı ve ağ darboğazları ölçülmeden doğrusal kabul edilmez. Her grup için CPU/GPU kaynak, RAM, disk I/O ve ağ kısıtları ayrı değerlendirilir.

## 4. Repo'da bulunan gerçek ölçümler

Aynı 1.024 veri yönetimi görevi, 100.000 başlangıç kaydı, yerel SQLite koşusu (README):

| Eş zamanlı işçi | Ölçülen görev/sn | 1 işçiye göre hızlanma | Örnek %70 planlama hedefi (görev/sn) |
|---:|---:|---:|---:|
| 1 | 86,98 | 1,00× | 60,89 |
| 2 | 163,41 | 1,88× | 114,39 |
| 4 | 278,96 | 3,21× | 195,27 |
| 8 | 385,13 | 4,43× | 269,59 |

%70 yalnız örnek kapasite planlama varsayımıdır; standart şartı veya ölçülmüş SLA değildir. İşçi sayısı sunucu veya çekirdek sayısı değildir. Ölçülen 8 işçinin 1 işçiye göre 4,43 kat artışı, 8 kat ölçeklenme varsayımını desteklemez. Bu ölçümler 36 bulut grubunun kapasitesi değildir. Gerçek uzak API ve üretim sunucusu ölçümü yoktur. Her gruba göre görev/sn, CPU-ms, RAM, I/O, p95 gecikme, enerji (J/görev; ölçülebilirse), maliyet ve hata oranı ölçülmeden kesin sunucu boyutu veya grup hacim payı belirlenemez.

## 5. Kabul ölçümü

Her işlev için açık kural/sözleşme, bağımsız beklenen sonuç, gerçek CLI/Runner testleri, sınır ve hata testleri, doğrulama ile kaynak sınırları standarda tabidir. İş yükü testi önce tek işçi, ardından farklı eş zamanlılıklarla kontrollü olarak yapılır. Gerçek dış entegrasyon testleri ayrı ve yetkili ortamda yürütülür; başarısızlık ile doğrulanmamış sonuç başarı değildir. Katalogdaki 36 grup, kaynak hacmi ölçülene kadar öncelik veya fiziksel dağıtım zorunluluğu taşımaz.
