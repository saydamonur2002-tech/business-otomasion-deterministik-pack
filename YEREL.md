# Linux için yalıtılmış yerel profil

Ubuntu 24.04 tabanlı x86-64 sistemde Python 3.12 ile sınandı. Paket içindeki proje dizininden çalışın. `../runtime/usr` yalıtılmış ek araçları içerir. Bu ağaç sadece Bubblewrap içinde /opt/tools konumuna salt okunur bağlanır. Kullanıcı ad alanları ve Bubblewrap desteği gerekir. Ana sistemde paket kurulumu veya sudo gerekmez. Dağıtım paketleri bu makinedeki testler için ayrılmıştır.

## Giriş

Varsayılan profil ve eski girişler korunur. Yerel profil için `profile` alanını `local` yapın. Yalnız tanım almak için aşağıdaki komutu çalıştırın.

```bash
echo '{"profile":"local","task_ids":["database.01"]}' | bash isolated.sh . python3 otomasyon_betigi.py --stdin
```

Gerçek yürütme için mevcut referans sözleşmesi kullanılır.

```bash
bash isolated.sh . python3 -c 'from cloud_automation import coordinator as c,workflow as w; print(w.request(dict(profile="local",task_ids=["data.02","database.01","compute.07"],reference=c.read_reference(c.DEFAULT_REFERENCE))))'
```

Kayıtlı yöntemler tek bir görev, bir kategorideki yeni görevlerin tamamı, yukarıdaki üçlü veya tüm yeni görevlerdir. Mevcut dört görevin kendi kombinasyonları eski hafızada kalır. Diğer birleşimler doğrulanana kadar reddedilir. 100 düğüm sınırı korunur. 102 yerel hedef birlikte istendiğinde 99 ve 3 görevlik iki kayıtlı yöntem sırayla çalışır. Tüm 106 görev tek istekle gönderilmez. Yeni ekonomi görevleri 02, 05 ve 06 için negatif olmayan tam sayı olarak GiB başına mikro para birimi cinsinden `rate` ve aynı birimde `budget` gerekir.

Girdiler 11 ölçümlü mevcut referansa bağlıdır. Yerel profilde dosya, uygulama ve hesaplar test diziniyle sınırlıdır. Geçici kaynaklar silinir. Dönen vektör sonuçları tutulabilir. Süreler, süreç ölçümleri, geçici yollar ve arşiv zaman damgaları değişebilir. Yerel profilde çıktıyı iki kez birebir karşılaştıran --dogrula yerine aşağıdaki bağımsız kontrolleri kullanın.

## Yeniden sınama

```bash
bash isolated.sh . python3 -m unittest discover
LOCAL_GPU=1 bash isolated.sh . python3 -m cloud_automation.local_exposure > ../exposure.json
LOCAL_GPU=1 bash isolated.sh . python3 benchmark_local.py local serial
LOCAL_GPU=1 bash isolated.sh . python3 benchmark_local.py local parallel
bash isolated.sh . python3 benchmark_local.py pilot serial
bash isolated.sh . python3 benchmark_local.py pilot parallel
```

Maruziyet çıktısının ikinci öğesi doğrulanan yöntem hafızasıdır. Kaynak değiştiğinde parmak izi kontrolü eski kayıtları reddeder. Başarısız maruziyet hafızayı değiştirmez. Süre ölçümleri bağımsız kontrolleri de içerir. Karşılaştırma için benchmark_local.py dosyasını orijinal arşivdeki proje köküne kopyalayarak pilot komutlarını aynı yalıtım altında çalıştırın.

İç ağ işlemlerinde CAP_NET_ADMIN yalnızca yeni kullanıcı ve ağ ad alanında bulunur. QEMU kullanıcı modunda hızlandırmasız çalışır, konuk işletim sistemi kurulmaz. Yerel profil komutlarını isolated.sh üzerinden çalıştırın. Betik /usr ve proje dizinini salt okunur bağlar, geçici yazma alanını çıkışta temizler. Üretim sırları, harici API hedefleri veya kişisel dosyalar bu profile verilmemelidir.

## Üç ek görev

Aşağıdaki komut ana sistemdeki AMD render aygıtını yalnız ilgili yalıtılmış çalışmaya açar. Bu izin olmadan GPU yürütmesi başarısız olur. Görev tanımı ve diğer görevler aygıt gerektirmez.

```bash
LOCAL_GPU=1 bash isolated.sh . python3 -c 'from cloud_automation import coordinator as c,workflow as w; print(w.request(dict(profile="local",task_ids=["compute.04","compute.05","security.09"],reference=c.read_reference(c.DEFAULT_REFERENCE))))'
```

- compute.04 bu makinenin /dev/dri/renderD128 aygıtında libdrm_amdgpu ile 1 MiB GPU tamponu ayırır. DMA-BUF boyutunu okur ve kaynakları bırakır. Aygıtın sürücü bilgileri salt okunur bağlanır. İşletim sistemi GPU sürücüsü paylaşılır.
- compute.05 Google Functions Framework 3.10.3 üzerinde bir HTTP fonksiyonuna 11 ölçümü gönderir ve güç değerleri toplamını döndürür. Çalışma yereldir.
- security.09 yalnızca /opt/tools/faas içindeki 20 dağıtımı /opt/tools/advisories.json ile karşılaştırır. Liste tarihli bir PyPI anlık görüntüsüdür. Yeni sürüm ve eksik kapsam hata verir. Bildirim yokluğu güvenlik garantisi sağlamaz. Sürüm değiştiğinde veri ve kabul testleri yenilenmelidir.

Testleri projenin ve runtime dizininin yan yana açıldığı konumdan başlatın. Aygıt iznini yalnızca güvendiğiniz kodla kullanın.

## GitHub kopyasından çalışma ortamını hazırlama

[Test raporu](raporlar/yerel-106/rapor.md) ve [106 görevin kapsamı](raporlar/yerel-106/gorevler.md) bu dalda yer alır. Makineye özgü çalışma ortamı ve üçüncü taraf ikili dosyaları Git geçmişine eklenmedi. Tam teslim arşivini açtıysanız yanındaki runtime dizinini kullanabilirsiniz.

Temiz Ubuntu 24.04 amd64 kopyasında, proje kökünden aşağıdaki komutu çalıştırın. Python 3.12, apt-get, dpkg-deb, curl ve Bubblewrap gerekir. Betik sabit sürümleri indirir, özetleri karşılaştırır ve yalnız yeni bir ../runtime dizini hazırlar. Paket depolarında eski bir sürüm bulunamazsa işlem durur. Önceden indirilmiş paketlerle çalışmak için DEB ve wheel dosyalarının birlikte bulunduğu dizini tek argüman olarak verin.

```bash
python3 prepare_runtime.py
```

Tam testler bu bilgisayardaki AMD render aygıtına, çekirdek özelliklerine ve sistem araçlarına bağlıdır. GitHub Actions üzerinde aynı donanımın bulunduğu varsayılmamalıdır.
