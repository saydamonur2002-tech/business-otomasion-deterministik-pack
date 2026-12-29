# 106 görev için yeniden sınama

Dört pilot ve 102 yerel görev çalıştı. Önceki yerel sürümde 99 görev çalışıyordu. 47 test geçti. Üç turda sıralı ve eş zamanlı 2.448 yerel çıktı ile arşiv ve güncel pilotun toplam 24.000 çıktısı tanımlı kontrollerden geçti. Bu sonuç yalnız sınanan işlemlere aittir.

## Üç ek görev

|Görev|İşlem|Kontrol|
|---|---|---|
|compute.04|AMD renderD128 aygıtında 1 MiB GPU tamponu|DMA-BUF boyutu 1.048.576 bayt. Tampon serbest bırakıldı. LOCAL_GPU=1 olmadan aygıt erişimi başarısız oldu.|
|compute.05|Yalıtılmış Google Functions Framework 3.10.3 üzerinde HTTP fonksiyonu|11 yük noktasındaki güç değerlerinin aritmetik toplamı 2823. Buluta dağıtım yapılmadı.|
|security.09|20 kurulu FaaS dağıtımının sürümlerini PyPI bildirimleriyle karşılaştırma|29 Aralık 2026 tarihli görünümde 20 eşleşme ve sıfır aktif bildirim. Sürümler ayrıca METADATA dosyalarından okundu.|

GPU tahsisi bir bellek tamponuyla sınırlıdır. Cihaz sürücüsü ana sistemle paylaşılır. Tam GPU veya hesaplama birimi rezervasyonu yapılmaz. Tarama yalnızca runtime/usr/faas paketlerini kapsar. İşletim sistemi, pip kurulum aracı ve diğer paketler kapsam dışıdır. PyPI sürüm bağlantıları pypi.json içindedir. Bildirim bulunmaması açık bulunmadığını kanıtlamaz. Pozitif bildirim içeren kurulu bir sürüm sınanmadı. Paket özetleri indirme sırasında PyPI kayıtlarıyla karşılaştırıldı.

## Performans

Her satır üç ayrı süreçte yapılan ölçümlerin medyanını verir. Çıktı sayısı tur başınadır.

|Sürüm|Mod|Çıktı|Süre sn|CPU sn|CPU %|Ana RSS MiB|Alt RSS MiB|Okuma MiB|Yazma MiB|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
|arşiv|sıralı|2000|0.175|0.175|100.1|21.76|0.00|0.00|0.00|
|arşiv|eş zamanlı|2000|0.250|0.262|104.6|21.67|0.00|0.00|0.00|
|yeni pilot|sıralı|2000|0.175|0.175|100.1|21.83|0.00|0.00|0.00|
|yeni pilot|eş zamanlı|2000|0.250|0.262|104.7|21.76|0.00|0.00|0.00|
|yerel|sıralı|408|25.944|23.905|92.1|34.61|52.06|0.00|49.85|
|yerel|eş zamanlı|408|16.251|20.763|127.8|36.65|52.05|0.00|49.85|

Yerel görevlerin eş zamanlı yürütülmesi süreyi %37.4 azalttı. Önceki 99 görevlik ölçümde süreler 23,927 ve 14,373 saniyeydi. İş yükü farklı olduğu için bu iki sürüm arasındaki fark tek başına hız değişimi olarak yorumlanamaz. Aynı dört pilot görev her sürümde 500 kez yürütüldü. Yeni 102 yerel görev her modda tur başına dört kez sınandı.

CPU ana ve sonlanan alt süreçlerin toplamıdır. %100 bir çekirdektir. Linux getrusage ile ölçülen tepe RSS değerleri ayrı verilmiştir. Eş zamanlı toplam RAM değildir. Disk sütunları /proc/self/io farklarıdır. Önbellek okuma değerini etkiler. Zamanlara sonuç kontrolleri dahildir.

## Mimari

Önceki teslimle karşılaştırmada workflow, koordinatör, ANTİ-JEPA, üç vektörün yardımcıları, katalog ve ana otomasyon betiği değişmedi. 100 düğüm sınırını aşmamak için 102 yerel görev çağrısı 99 ve 3 görevlik iki yönteme ayrılır. Dört pilot yöntem grubu ayrı çağrılır. Katalog 11 kategori ve 36 gruptan oluşur. 15 pilot ve 116 yerel yöntem kayıtlıdır. Yerel maruziyette 102 tekil görev önce tanımlandı ve sekiz ölçüm sıralamasıyla sınandı. Üç ayrılmış sıralamada grup kontrolleri uygulandı. Ödül, ceza veya dil modeli eklenmedi.

Tüm ek Python paketleri yalnız Bubblewrap ile çalışma klasöründeki runtime ağacına kuruldu. Ana sistem paketlerine ve GitHub dallarına yazılmadı. Yama orijinal kullanıcı arşivine uygulanır. Ek çalışma zamanı araçları tam pakettedir. YEREL.md çalıştırma adımlarını içerir. Geçici test kaynakları silinir. Üretim hizmetleri ve dış hesaplar test edilmedi.
