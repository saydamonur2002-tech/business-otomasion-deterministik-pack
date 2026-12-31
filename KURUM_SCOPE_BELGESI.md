# Kurumsal kapsam, çalışma mekanikleri ve uygulama sınırları

## 1. Amaç

Bu belge, deterministik iş otomasyonu tasarımının çalışma mantığını, iş
kabiliyetini, ANTİ-JEPA bileşeninin sınırlarını ve başka kurumlarda uygulamadan
önce kurulması gereken kapsamı açıklar. Belge teknik ön değerlendirme sağlar;
kurumla bağlayıcı bir sözleşme veya yazılı lisans yerine geçmez.

## 2. Tasarımın çalışma mekanikleri

Sistem; dil modeli, tek bir genel amaçlı karar verici veya canlı bir bulut
otomasyonu yerine, dar kapsamlı modüllerden oluşan bir iş akışı olarak çalışır.

```text
Açık görev kimliği
  -> Görev yönlendirme
  -> Nedensel bağımlılık üretimi
  -> Topolojik iş sırası
  -> Yöntem seçimi
  -> Mevcut koordinatör ve yerel yürütücü
  -> Bağımlılık sırasına göre doğrulanmış çıktı
```

Temel mekanikler:

- **Açık görev tanımı:** Yalnızca kayıtlı görev kimlikleri işlenir.
- **Nedensel parçalama:** Birden fazla görev varsa bağımlılıklar belirlenir.
- **Topolojik sıralama:** İşi tek yolu olmayan bağımlılıklarına göre sıraya koyar.
- **Katmanlı eş zamanlılık:** Birbirinden bağımsız görevler birlikte, bağımlı
  görevler hazır olduktan sonra çalıştırılır.
- **Yöntem hafızası:** Önceden doğrulanmış ve kaynak parmak izine bağlı yöntem
  tanımları kullanılır. Çalışma anında yeni yöntem üretilmez.
- **Kanıtlanmış yürütücü:** Yalnızca gerçek bağlaması bulunan koordinatör işler
  çalıştırır. Bağlantısız görevler kesin olarak uygulanmaz.
- **Deterministik tekrar:** Aynı kod, aynı girdi ve aynı doğrulanmış veriyle aynı
  sonucu vermeyi hedefler. Girdi sırası, hash tohumu ve tekrar çalıştırmalar
  testlerle denetlenir.
- **Fail-closed davranış:** Bilinmeyen, eksik, tutarsız veya belirsiz girdi
  sonucunu kesinmiş gibi sunmaz; hata veya ek veri talebi döndürür.

## 3. Mevcut iş kabiliyeti

Mevcut depoda gerçek bağlaması olan dört pilot iş vardır:

| Görev | İşlev |
|---|---|
| `data.05` | Başvuru verisini doğrulama |
| `database.03` | SQLite bellek veritabanında sıralı sorgu |
| `data.12` | Referans eğrisi ve rapor çıktısı |
| `economics.03` | Referans satırlarından 60 saniyelik enerji hesabı |

Diğer mevcut katalog görevleri için tanım ve yönlendirme vardır, ancak
yürütücü bağlaması bulunmadıklarında `BLOCKED_NO_EXECUTOR` döner. Bilinmeyen
görev `UNKNOWN_TASK` döner.

Mevcut sistemin kanıtladığı düzey:

- Belirli yerel veri, SQLite ve rapor işleri tekrar çalıştırılabilir.
- Yöntem tanımları ve bağımlılık sıraları deterministik testlerle denetlenir.
- CLI, MCP stdio ve otomasyon betikleri gerçek süreç sınırında sınanır.
- Belirsiz birim, para birimi ve tarih girişleri için ek veri ya da olası
  anlamların açıkça verilmesini sağlayan sözleşmeler eklenebilir.

Mevcut sistem kanıtladıklarıyla üretim kurumsal iş kabiliyeti arasında
farklıdır. Yerel testler; canlı üretim trafiği, gerçek bulut hesapları,
gerçek müşteri verisi veya kurum dışı onay mekanizması kanıtı değildir.

## 4. ANTİ-JEPA tanımı

Bu tasarımda ANTİ-JEPA; bir dil modelinin öğrenme veya akıl yürütme yöntemi
olarak değil, önceden tanımlı otomasyon işlerini sentetik maruziyetle sınayan,
başarılı sabit yöntemleri hafızada tutan bir yöntem doğrulama bileşeni olarak
anlaşılmalıdır.

Mevcut uygulama şu döngüyü kullanır:

1. Görevler için bağımlılık yöntemi tanımlanır.
2. Sentetik, bağımsız doğrulama verileri üretilir.
3. Yöntem mevcut koordinatör yürütücülerinde sınanır.
4. Beklenen çıktı bağımsız oracle ile karşılaştırılır.
5. Yöntem kaynak parmak iziyle birlikte doğrulanmış hafızaya kaydedilir.
6. Çalışma anında yeni aday aranmadan hafızadaki yöntem alınır.

Bu bileşen ödül/ceza, veri tabanlı notlandırma, dil modeli prompt fabrikası,
otomatik fabrika altyapısı veya yeni görev icadı değildir.

### ANTİ-JEPA kullanımı

- Kullanılacağı: önceden tanımlı ve bağımlılıkları bilinen yöntemlerin doğrulanması.
- Kullanılacağı: sentetik maruziyetle deterministik tekrarların sınanması.
- Kullanılacağı: doğrulanmış yöntemlerin kaynak sürümüyle birlikte saklanması.
- Kullanılacağı: canlı veri verilmeden yöntem tanımını göstermek.
- Kullanılmayacağı: kayıtlı olmayan görevi icat etmek veya çalıştırmak.
- Kullanılmayacağı: belirsiz girdiye temel oluşturmadan kesin sonuç üretmek.
- Kullanılmayacağı: dil modeli yerine genel amaçlı karar motoru gibi sunmak.

### ANTİ-JEPA sınırları

- Yalnızca yöntemi doğrular; yürütücü yeteneği yoksa işi icra etmez.
- Yeni işin nasıl yapılacağına dair otomatik kod üretmez.
- Canlı ağ, bulut, banka, üretim veritabanı veya yasal işlem yapmaz.
- Sentetik başarı, gerçek kurum verisi veya gerçek dünya doğruluğu kanıtı değildir.
- Yöntem hafızası; kaynak dosyaları veya katalog değişirse mevcut parmak iziyle
  eskimiş sayılır ve yeniden maruziyet gerektirir.
- Genel dil anlama, muğlak niyet çözme veya model konuşlandırma kabiliyeti sunmaz.
- Kişisel verilere, gizli belgelere veya güvenlik açısından kritik kararların
  tek başına kabulüne kullanılmadan önce kurumun risk ve erişim kontrolü gerekir.

## 5. Kurumsal kapsam dosyası zorunlu alanları

Başka bir kurum için uygulama yapılmadan önce aşağıdaki alanlar yazılı olarak
tanımlanmalıdır:

1. Kurum ve lisans alanı.
2. İlgili iş adı, süreç sahibi ve hedef kullanıcılar.
3. İş kimlikleri ve mevcut uygulanabilir bağlamalar.
4. Girdi sözleşmesi, veri tipi ve zorunlu alanlar.
5. Çıktı sözleşmesi ve başarı kriterleri.
6. Kayıtlı olmayan görevlerin davranışı.
7. Belirsiz girdi davranışı: hata, ek veri talebi veya olası sonuçlar.
8. İnsan onayı gereken işlemler.
9. Veri kaynakları, saklama süresi, erişim rolü ve dışa aktarım politikası.
10. Yetki sınırları, gizli anahtarların yönetimi ve ağ erişimi.
11. Bağımlılıklar ve dış sistemler.
12. Tekrar çalıştırma, gecikme, zaman aşımı ve idempotans koşulları.
13. Denetim kaydı, hata sınıfları ve geri alma prosedürü.
14. Kabul testleri, performans sınırları ve üretim kanarya oranı.
15. Sorun bildirimi, bakım, sürüm yükseltme ve sözleşme sonlandırma şartları.

## 6. Kuruma özel kapsam şablonu

```yaml
kurum:
  ad: "<kurum adı>"
  uygulama_sahibi: "<ad/rol>"
  isbirligi_tarihi: "<YYYY-AA-GG>"

ilk_uygulama:
  ad: "<iş adı>"
  amac: "<tek cümlelik ölçülebilir amaç>"
  kapsamdaki_gorevler:
    - "<task_id>"
  kapsam_disindakiler:
    - "<açıkça yürütülmeyecek iş>"

sozlesmeler:
  girdiler:
    zorunlu: []
    opsiyonel: []
  ciktilar:
    basari: []
    hata: []
  belirsizlik:
    politikasi: "ek_veri_iste" # veya "olasi_degerler_dondur"

yetkiler:
  insan_onayi_gereken_isler: []
  canli_sistem_yazma: false
  dis_veri_agina_erisim: false
  veri_kaydi: "belirtilir"

testler:
  deterministik_tekrar: true
  minimum_kabul_orani: "<yüzde>"
  canli_pilot_oncesi_kosullar: []

lisans:
  tasarim_kapsami: "<sermaye/ürün iş alanı>"
  yazili_ticari_lisans: "<gerekiyorsa sözleşme no>"
  butun_lisans_bilesenleri: ["GPL-3.0", "tasarım lisansı", "üçüncü taraf lisansları"]
```

## 7. Kabul edilen dış sınırlar

Bu tasarım aşağıdakileri tek başına yapmaz:

- Gerçek üretim bulutu veya kurum sistemi üzerinde yazma işlemi.
- Canlı para transferi, faturalandırma veya muhasebe kesinleşmesi.
- Hukuki, mali veya tıbbi karar yerine geçme.
- Bilinmeyen görev için kendiliğinden yürütücü tasarlama.
- Dil modelinin güvenilir doğrusal akıl yürütme garantisi.
- Yalnız sentetik testlerden türetilmiş üretim performansı garantisi.

Kuruma özgü iş kurallarının uygulanması, ayrı bağlayıcı sözleşme, izinler,
güvenlik incelemesi ve ölçülen kabul testleriyle yapılmalıdır.

## 8. İlgili belgeler

- `README.md`: genel amaç, kapsam ve yerel kullanım.
- `cloud_automation/WORKFLOW.md`: mevcut workflow mekanikleri ve ölçümler.
- `cloud_automation/TESTS.md`: ölçüm kayıtları ve doğrulama sınırı.
- `DESIGN-LICENSE.md`: tasarım lisansı.
- `COMMERCIAL-LICENSE.md`: yazılı izin gerektiren ticari kullanım koşulları.
- `LICENSE`: depo yazılım lisansı.
