# B — Ön kural: anlam ve yansıtma

Onur'un kuralı (29 Aralık 2026): **Her parça komuttan anlamı çözer ve geri yansıtır. Yansıtma işin doğru yapılması ile mümkündür.**

## İşleyiş

1. Her adım, eşleştiriciden gelen yapılandırılmış komutun kendi paket kimliği, sürümü, girdi alanları ve çıktı alanını çözer. Anlam = tanımlı işlev ve girdi/çıktı sözleşmesi. Serbest dil tahmini yapılmaz.
2. Mevcut yürütücü, orijinal paketi ve özetini denetleyerek çağırır.
3. O parçanın kendi matematiksel yönergesi, yerel girdiden üretilen çıktıyı sınar. Sağlanırsa yalnız çıktı sonraki adıma aktarılır. Hata, bilinmeyen anlam, eksik girdi, başarısız yönerge veya süre/bütçe aşımında aktarım yoktur. Çalıştırılacak bağımlı adım çağrılmaz.
4. Mevcut zincir yönergesi de geçerse sonuç `yansitma: {cikti, deger}` olarak kullanıcıya döner. Geçmezse `yansitma` alanı yoktur; mevcut `bilmiyorum` kararı korunur.

Yeni hakem, merkez hafıza, LLM ya da öğrenme katmanı yoktur. B planlayıcısı, orijinal araçlar ve doğrulayıcı değişmedi. Mevcut B zincir seçimi ve başarılı zincir hafızası kuralları korunur. Ara sonuçların doğruluk denetimi kayıt tutmaz. Mevcut 64 KB ile 10 s çağrı sınırları korunur; yerel vektör çağrısı adımın kalan süresini kullanır.

## Yerel yönergeler

İlk uygulamada 8 özgün paket için 10 çıktı sözleşmesi tanımlı: totoloji-denetimi, gecisli-kapanis, atmosfer-kutlesi, denge-sicakligi, isinim-farki, cnf-donusumu, dpll-sat, cdcl-sat. Bunlar deneysel paketlerin mevcut sürümlerine özeldir. CDCL DIMACS SAT sonucu model ile sınanır; UNSAT sertifikası yoksa çelişki veya tam karşı örnek taraması kalan süre içinde doğrulanmalı, aksi halde çıktı yansıtılmaz. Bu politika P=NP kanıtı değildir.

Diğer parçalar için komutun `ornek` nesnesindeki `on_kurallar` alanında kendi açık yönergesini tanımla. Anahtar `paket@surum:cikti_alani`; `girdiler` doğrudan o parçanın alanlarıdır, bütün zincirin girdileri değildir. `yonerge` mevcut B matematiksel vektör dilinde olmalıdır. Örnek (varsayımsal bir aritmetik paketi):

```json
{"on_kurallar":{"fark-al@1.0.0:sonuc":{"anlam":"tamsayi-farki","girdiler":["a","b"],"yonerge":["esit",["deger"],["fark",["girdi","a"],["girdi","b"]]]}}}
```

Gerçek matematiksel anlam, yazılan yönergenin kapsamına bağlıdır; bir yönergenin biçimsel olarak geçerli olması evrensel doğruluk ispatı değildir. Yönerge yoksa parça çalıştırılmaz. Tanımlı yerel yönergeler komutla geçersiz kılınamaz. Bu nedenle diğer paketler, yönergeleri tanımlanana kadar yansıtmalı yürütmede bilinmeyen kalır.

## Çalıştırma

`OKU.md` içindeki ESL, DOG ve PAKETLER yollarını kullanarak yeni daldaki `yurutucu/dogrula.py` çalıştırılır. Orijinal teslimatın paketleri yüklenmiş olmalıdır.

```sh
python3 yurutucu/test_yansitma.py
SKILLPACK_REAL=1 python3 yurutucu/test_yansitma.py
```

İlk çağrı taşınabilir yerel kural testlerini, ikinci çağrı ortam değişkenleri sağlandığında gerçek B eşleştirici, zincir doğrulayıcı ve native paketlerle bütünleşme testlerini de çalıştırır.
