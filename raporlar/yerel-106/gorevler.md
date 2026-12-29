# 106 görev ve sınanan kapsam

Yerel işlemler geçici test kaynaklarını kullanır. Kapsam sütunu her kimlik için doğrulanan en geniş iddiayı gösterir.

|Kimlik|Grup|Görev|Durum|Kapsam veya engel|
|---|---|---|---|---|
|compute.01|CLOUD-G01|Sanal makine oluşturma, başlatma, durdurma ve silme|Yerel|QMP ile QEMU oluştur, çalıştır, durdur ve kapat|
|compute.02|CLOUD-G01|Konteyner oluşturma ve çalıştırma|Yerel|İç Bubblewrap konteynerinde Python ve sağlama toplamı|
|compute.03|CLOUD-G02|İşlemci ve RAM tahsisi|Yerel|Alt süreç için tek çekirdek ve 64 MiB adres alanı sınırı|
|compute.04|CLOUD-G02|GPU tahsisi|Yerel|AMD GPU 1 MiB tampon tahsisi, DMA-BUF boyutu ve bırakma|
|compute.05|CLOUD-G01|Sunucusuz fonksiyon çalıştırma|Yerel|Functions Framework 3.10.3 yerel HTTP çağrısı|
|compute.06|CLOUD-G03|Toplu işlem yürütme|Yerel|Dört parçalı sha256sum dizisi|
|compute.07|CLOUD-G03|Paralel işlem yürütme|Yerel|Dört paralel iş|
|compute.08|CLOUD-G02|Kaynak ölçeklendirme|Yerel|İşçi sayısını birden dörde çıkarma|
|compute.09|CLOUD-G03|İşlem zamanlama|Yerel|10 ms gecikmeli iş|
|continuity.01|CLOUD-G31|Otomatik yeniden başlatma|Yerel|Sonlandırılan cat sürecini yeniden başlat|
|continuity.02|CLOUD-G31|Arızalı kaynağı değiştirme|Yerel|Bozuk dosyayı sağlam kopyayla değiştir|
|continuity.03|CLOUD-G31|Yedek sisteme geçiş|Yerel|Birincil dosya silindiğinde yedekten oku|
|continuity.04|CLOUD-G32|Felaket kurtarma|Yerel|Silinen veriyi tar arşivinden kurtar|
|continuity.05|CLOUD-G32|Sistem durumunu eşitleme|Yerel|Dosya durumunu ikinci kopyaya eşitle|
|continuity.06|CLOUD-G32|Veri bütünlüğü doğrulama|Yerel|sha256sum ve hashlib|
|continuity.07|CLOUD-G34|Hizmet sürekliliği denetimi|Yerel|Bir HTTP hizmetinde ardışık üç okuma|
|data.01|CLOUD-G22|Veri toplama|Yerel|/proc süreç bilgileri|
|data.02|CLOUD-G22|Veri ayrıştırma|Yerel|Ölçüm JSON ayrıştırma|
|data.03|CLOUD-G23|Veri temizleme|Yerel|Ölçüm satırlarında boşluk ve tekrar temizliği|
|data.04|CLOUD-G23|Veri dönüştürme|Yerel|W → mW|
|data.05|CLOUD-G24|Veri doğrulama|Pilot|Mevcut referans doğrulama|
|data.06|CLOUD-G24|Veri filtreleme|Yerel|En az %50 yük|
|data.07|CLOUD-G25|Veri birleştirme|Yerel|Güç ve işlem hacmini yük düzeyinde birleştir|
|data.08|CLOUD-G24|Veri sınıflandırma|Yerel|250 W eşiği|
|data.09|CLOUD-G25|Akış verisi işleme|Yerel|JSONL satır akışı|
|data.10|CLOUD-G22|Veri aktarımı|Yerel|HTTP POST ve GET|
|data.11|CLOUD-G23|Veri biçimi dönüştürme|Yerel|CSV üretimi|
|data.12|CLOUD-G25|Rapor oluşturma|Pilot|Mevcut referans eğrisi|
|database.01|CLOUD-G07|Veritabanı oluşturma|Yerel|SQLite dosyası|
|database.02|CLOUD-G08|Kayıt ekleme, okuma, güncelleme ve silme|Yerel|SQL CRUD|
|database.03|CLOUD-G08|Sorgu çalıştırma|Pilot|Mevcut SQLite sorgusu|
|database.04|CLOUD-G08|İndeks oluşturma|Yerel|İndeks ve sorgu planı|
|database.05|CLOUD-G09|Veri çoğaltma|Yerel|SQL dökümünden tek seferlik çoğaltma|
|database.06|CLOUD-G07|Veri taşıma|Yerel|Tablo taşıma|
|database.07|CLOUD-G09|Veritabanı yedekleme|Yerel|SQLite backup API|
|database.08|CLOUD-G09|Önbellek yönetimi|Yerel|Sayfa önbelleği sınırı ve boşaltma|
|database.09|CLOUD-G07|Şema yönetimi|Yerel|ALTER TABLE|
|deployment.01|CLOUD-G16|Kaynak kodu alma|Yerel|Yerel kaynak kopyası|
|deployment.02|CLOUD-G16|Bağımlılık kurma|Yerel|Çevrimdışı pip wheel kurulumu ve sürüm okuma|
|deployment.03|CLOUD-G16|Kod derleme|Yerel|Python bayt kodu derleme|
|deployment.04|CLOUD-G17|Test çalıştırma|Yerel|Geçici Python birim testi|
|deployment.05|CLOUD-G17|Paket oluşturma|Yerel|ZIP paketi|
|deployment.06|CLOUD-G17|Paket yayımlama|Yerel|Yerel releases dizininde yayımlama|
|deployment.07|CLOUD-G18|Uygulama dağıtma|Yerel|Çalışan sürüm bağlantısı|
|deployment.08|CLOUD-G18|Sürüm güncelleme|Yerel|Atomik v2 geçişi|
|deployment.09|CLOUD-G18|Önceki sürüme dönme|Yerel|v2 → v1 geri dönüşü|
|deployment.10|CLOUD-G33|Ortam yapılandırma|Yerel|Alt süreç ortam değişkeni|
|deployment.11|CLOUD-G33|Altyapı sağlama|Yerel|QEMU ve 16 MiB sanal disk|
|economics.01|CLOUD-G29|Kaynak tüketimi ölçme|Yerel|Süreç CPU ve RSS|
|economics.02|CLOUD-G29|İşlem maliyeti hesaplama|Yerel|Bayt başına tarife hesabı|
|economics.03|CLOUD-G29|Enerji tüketimi ölçme|Pilot|Mevcut referans enerjisi hesabı|
|economics.04|CLOUD-G30|Kota yönetimi|Yerel|SQLite sayfa kotası ve SQLITE_FULL|
|economics.05|CLOUD-G30|Bütçe denetimi|Yerel|Tarife tutarını bütçeyle karşılaştır|
|economics.06|CLOUD-G30|Faturalandırma|Yerel|CSV fatura, tahsilat yok|
|economics.07|CLOUD-G36|Kullanılmayan kaynakları tespit etme|Yerel|Manifest dışı dosya|
|economics.08|CLOUD-G36|Kaynak kullanımını optimize etme|Yerel|Gzip boyut karşılaştırması|
|integration.01|CLOUD-G26|API çağırma|Yerel|HTTP API|
|integration.02|CLOUD-G26|Webhook çalıştırma|Yerel|POST ile sağlama toplamı tetikleme|
|integration.03|CLOUD-G27|Mesaj kuyruğu yönetimi|Yerel|Bellekte FIFO|
|integration.04|CLOUD-G26|Olay tetikleme|Yerel|Threading.Event|
|integration.05|CLOUD-G27|Görev sıralama|Yerel|Seri iş kuyruğu|
|integration.06|CLOUD-G27|Görev zincirleme|Yerel|Gzip sıkıştırma ve açma zinciri|
|integration.07|CLOUD-G28|Eşzamanlı görev yürütme|Yerel|Dört eşzamanlı parça|
|integration.08|CLOUD-G28|Bağımlılık denetimi|Yerel|Araç yolu ve sürümü|
|integration.09|CLOUD-G28|Başarısız işlemi yeniden deneme|Yerel|Başarısız cp sonrasında kaynağı hazırla ve yeniden dene|
|integration.10|CLOUD-G35|Görev durumu saklama|Yerel|JSON görev kaydı|
|integration.11|CLOUD-G35|İş akışı yürütme|Yerel|Workflow içinde gzip zinciri|
|monitoring.01|CLOUD-G19|Sistem ölçümlerini toplama|Yerel|/proc süreç ölçümleri|
|monitoring.02|CLOUD-G19|Günlük kayıtlarını toplama|Yerel|stat günlükleri|
|monitoring.03|CLOUD-G19|İşlem izleme|Yerel|cat PID ve dönüş kodu|
|monitoring.04|CLOUD-G20|Hata tespiti|Yerel|Eksik dosya hatası|
|monitoring.05|CLOUD-G20|Sağlık kontrolü|Yerel|HTTP yanıt kontrolü|
|monitoring.06|CLOUD-G21|Performans ölçümü|Yerel|Nanosaniye süre ölçümü|
|monitoring.07|CLOUD-G21|Eşik denetimi|Yerel|1 ms sınırı|
|monitoring.08|CLOUD-G21|Alarm oluşturma|Yerel|Yerel alarm dosyası|
|monitoring.09|CLOUD-G20|Kesinti tespiti|Yerel|Kapatılan HTTP portuna yeniden bağlanma kontrolü|
|monitoring.10|CLOUD-G34|Denetim kaydı oluşturma|Yerel|İşlem ve özet günlüğü|
|network.01|CLOUD-G10|Sanal ağ oluşturma|Yerel|Yeni ağ ad alanı|
|network.02|CLOUD-G10|IP adresi tahsisi|Yerel|127/8 adresini sokete bağlama|
|network.03|CLOUD-G10|DNS yönetimi|Yerel|dnsmasq ve dig ile özel bölge|
|network.04|CLOUD-G11|Trafik yönlendirme|Yerel|TCP uygulama yönlendirmesi|
|network.05|CLOUD-G11|Yük dengeleme|Yerel|İki arka uca sıralı dağıtım|
|network.06|CLOUD-G12|VPN yönetimi|Yerel|İki yerel WireGuard eşi|
|network.07|CLOUD-G12|Port yönetimi|Yerel|Dinleme portu açma ve kapama|
|network.08|CLOUD-G12|Güvenlik duvarı yönetimi|Yerel|nftables tablosu, kural ve silme|
|network.09|CLOUD-G11|İçerik dağıtımı|Yerel|HTTP dosya servisi|
|network.10|CLOUD-G34|Ağ bağlantısı denetimi|Yerel|Gidiş dönüş bayt karşılaştırması|
|security.01|CLOUD-G13|Kullanıcı yönetimi|Yerel|SQLite uygulama kullanıcısı oluşturma ve silme|
|security.02|CLOUD-G13|Rol ve yetki atama|Yerel|Uygulama rolü atama|
|security.03|CLOUD-G13|Kimlik doğrulama|Yerel|Ed25519 anahtar sahipliği kontrolü|
|security.04|CLOUD-G15|Erişim denetimi|Yerel|SQLite yetkilendiricisi|
|security.05|CLOUD-G14|Anahtar yönetimi|Yerel|Geçici anahtar üretimi ve imza doğrulama|
|security.06|CLOUD-G14|Sertifika yönetimi|Yerel|OpenSSL yerel sertifika ve doğrulama|
|security.07|CLOUD-G14|Şifreleme ve şifre çözme|Yerel|Fernet çift yönlü işlem|
|security.08|CLOUD-G33|Gizli bilgi yönetimi|Yerel|Şifreli geçici dosya|
|security.09|CLOUD-G15|Güvenlik açığı tarama|Yerel|20 yerel paketin PyPI sürüm ve açık bildirimi denetimi|
|security.10|CLOUD-G15|Güvenlik politikası doğrulama|Yerel|0600 dosya izni|
|storage.01|CLOUD-G05|Dosya yükleme, indirme, kopyalama ve silme|Yerel|HTTP aktarımı, kopyalama ve silme|
|storage.02|CLOUD-G04|Nesne depolama|Yerel|Özet adresli yerel nesne|
|storage.03|CLOUD-G04|Blok depolama|Yerel|Sanal disk dosyasında ofsetli yazma|
|storage.04|CLOUD-G04|Dosya sistemi yönetimi|Yerel|ext4 görüntüsü ve debugfs|
|storage.05|CLOUD-G05|Dosya sürümleme|Yerel|İki dosya sürümü|
|storage.06|CLOUD-G05|Arşivleme|Yerel|ZIP ve geri okuma|
|storage.07|CLOUD-G06|Yedekleme|Yerel|copy2 yedeği|
|storage.08|CLOUD-G06|Veri geri yükleme|Yerel|Silinen dosyayı geri yükleme|
|storage.09|CLOUD-G06|Depolama kapasitesi yönetimi|Yerel|64 KiB alan ayırma ve küçültme|
