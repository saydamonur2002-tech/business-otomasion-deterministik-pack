# Kendi otomasyonunu oluştur / Build your own workflow

[Türkçe](#tr) · [English](#en) · [Örnekler / Examples](examples/akis)

<a id="tr"></a>

## Türkçe

Linux üzerinde depo kökünde Python 3.12 ile başlayın. Bu örnekler Python standart kütüphanesini kullanır. LLM, API anahtarı ve Windmill gerekmez. Önce [örnek akışı](examples/akis/filtre.json) okuyun.

```json
{
  "version": 1,
  "input": "pairs",
  "steps": [
    {"id": "sec", "task_id": "data.06", "from": "input", "check": "nonempty"},
    {"id": "csv", "task_id": "data.11", "from": "sec"}
  ]
}
```

**Görev** olarak iki sütundaki sayıları süzüp CSV üretmeyi seçtik. **İşlem** için mevcut `data.06` ilk sütunu 50 veya üstü olan satırları seçer. `data.11` yalnızca bu satırları CSV biçimine dönüştürür. **Denetim** her adımın çıktısını kontrol eder. Bu örnekte seçim boşsa işlem durur.

### 1. Planı incele

```bash
python3 otomasyon_betigi.py --akis examples/akis/filtre.json
```

`executed: false` çıktısı bu aşamada normaldir. `layers` içindeki her liste aynı anda başlayabilecek adımları gösterir.

### 2. Gerçek veriyi geçir, kontrol et ve yöntemi sakla

```bash
python3 otomasyon_betigi.py --akis examples/akis/filtre.json \
  --veri examples/akis/veri.json --beklenen examples/akis/beklenen.json \
  --kaydet yontem.json
```

Dört satırdan ikisi geçer. Son adımın `output` alanında aşağıdaki CSV metnini görürsünüz.

```csv
50,249
75,300
```

`verified` ve `saved` değerleri doğruysa yöntem kaydedildi. Aynı isimdeki bir dosyanın üzerine yazılmaz. Tekrar kaydetmek için farklı bir yol seçin.

### 3. Yeni veriyle tekrar kullan

```bash
python3 otomasyon_betigi.py --yontem yontem.json --veri examples/akis/yeni.json
```

Bu kez sonuç `90,12` ve `50,16` satırlarıdır. İş verileri ve örnek beklentiler yönteme yazılmaz. Yeni veriye özel bir beklenti varsa ayrıca `--beklenen` verin. Kalıcı adım kontrolleri her çalışmada tekrarlanır.

### 4. Başka bir iş tanımla

```bash
python3 otomasyon_betigi.py --katalog
python3 otomasyon_betigi.py --akis examples/akis/dallar.json \
  --veri cloud_automation/reference_server.json
```

[İkinci örnekte](examples/akis/dallar.json) satırlar seçildikten sonra SQLite sıralaması ve etiketleme aynı katmanda çalışır. CSV, sıralama sonucunu alır ve etiketlemenin bitmesini de bekler. `--seri` ile katmanları tek çalışanla sınayabilirsiniz.

| Alan | Nasıl kullanılır? |
|---|---|
| `id` | Harfle başlayan benzersiz kısa ad. İngilizce harf, rakam, alt çizgi ve tire kullanın. Aynı görev farklı adlarla tekrarlanabilir. |
| `task_id` | Katalogda kayıtlı işlem. Görev adı tek başına yeni bir beceri yaratmaz. |
| `from` | Tek veri kaynağı. `input` ilk veriyi, bir adım adı onun gerçek çıktısını seçer. |
| `after` | İsteğe bağlı bekleme listesi. Önceki adımların verisini birleştirmez. |
| `check` | Varsayılan `verified` işlemin kendi kontrolünü uygular. `nonempty` ayrıca boş sonucu reddeder. |
| `--beklenen` | Seçilen adımlar için tam beklenen JSON değerleri. [Örnek](examples/akis/beklenen.json). |

**Veri türleri.** `pairs` en fazla 4.096 adet iki tam sayılı satır alır. `reference` mevcut 11 ölçümlü [referans şemasını](cloud_automation/reference_server.json) kullanır. Katalogdaki `accepts` ve `returns` alanlarına göre bağlantı kurun. `result`, `csv`, `labels`, `lines`, `report` ve `energy` bu sürümde son çıktılardır. SQLite adımları geçici veritabanı kullanır ve benzersiz anahtar ister. `database.02` için -1 ayrılmıştır. `database.09` şema değişikliğini sınamak için en az bir satır ister.

**Kapsam.** 106 görev tek tek planlanabilir. 14 görev doğrudan sayı çiftleri alabilir. Diğer işlemler kendi referans verisini veya uyumlu ölçümleri bekler. `economics.02/05/06` için `--fiyat` ile örneğin `{"rate":1000000,"budget":2000}` içeren bir JSON dosyası verin. Bunlar GiB başına ve toplam mikro para birimleridir. Plan başına 100 adım ve 1.000 bağımlılık sınırı vardır. Her JSON dosyası en çok 1 MiB olabilir.

**Çalışma ortamı.** Donanım, sanal makine ve ağ görevleri yerel geliştirme dalındaki Linux araçlarına ve bazıları ayrı bir çalışma ortamına ihtiyaç duyar. [Ortam notları](https://github.com/saydamonur2002-tech/business-otomasion-deterministik-pack/blob/dfaf72ce0274a78c6979f8685c7a790999789a81/YEREL.md). Yalnızca güvendiğiniz dosyaları çalıştırın. Planı kontrol edin. İşlemler yerel test ortamına yöneliktir. Stok uygulaması veya canlı bulut hizmeti kurulmaz.

**Hata durumları.** Çıkış kodu 0 başarılı planı veya çalışmayı, 1 yürütme ya da denetim hatasını, 2 geçersiz tanımı veya dosya hatasını belirtir. `FAIL` alan adımın bağımlıları `BLOCKED` olur. Diğer dallar sürer. Başarısız yöntem kaydedilmez. Kod veya tanım değiştiğinde eski kaydı elle düzenlemek yerine örnek verilerle yeniden doğrulayın.

<a id="en"></a>

## English

Run the commands in sections 1–4 from the repository root on Linux with Python 3.12. The included examples need only the standard library. Start with [the filter example](examples/akis/filtre.json).

1. **Plan.** Use `--akis` alone. Inspect the bindings and execution layers. No worker runs.
2. **Verify.** Add `--veri` to supply data. The fixed filter keeps keys ≥ 50. CSV receives only the two surviving rows. Optional `--beklenen` checks exact results by step name. `--kaydet` writes a new method file only after every check passes.
3. **Replay.** Use `--yontem` with fresh data. The new rows are `90,12` and `50,16`. The method stores the graph and its verified plan, excluding input records, outputs and sample expectations. Supply new expectations separately. Re-verify after code changes.
4. **Compose.** Use `--katalog` to inspect accepted and returned types. Each step uses a unique `id` and an existing `task_id`. Set `from` to `input` or a single producer. Optional `after` adds ordering constraints without transferring data. `check` defaults to `verified`. Use `nonempty` to reject empty output. See [parallel branches](examples/akis/dallar.json). Add `--seri` for serial execution.

The local profile covers 106 task IDs. Fourteen accept `pairs` directly, with up to 4,096 signed integer pairs. Other tasks need the [11-point reference](cloud_automation/reference_server.json) or compatible measurements. SQLite keys must be unique. Step `database.02` reserves -1 and `database.09` requires a nonempty table. For `economics.02/05/06`, supply a JSON file with `rate` and `budget` via `--fiyat`. A graph supports 1–100 steps, up to 1,000 edges and up to 1 MiB per JSON file.

Review trusted workflows before running them. Hardware and system tasks require specific local tools and isolation. A plan alone does not verify runtime availability. No live cloud deployment or stock application is included. Exit codes are 0 for success, 1 for failed execution or checks and 2 for invalid definitions or file errors. A failed step blocks its dependents while independent branches continue.

## Testler / Tests

```bash
python3 -B -m unittest discover -v
python3 -B -m cloud_automation.check_combinations
```

| Deney / Check | Kapsam / Scope |
|---|---|
| 5.151 / 5,151 | 102 yerel görevin aynı ilk veriyi kullanan ikili **planları**. Shared-input plans only. |
| 154 | Sayı çiftleriyle gerçekten yürütülen sıralı bağlantılar. Executed ordered edges, including repeated operations. |
| 42 | Uyumsuz tür nedeniyle planlamada reddedilen bağlantılar. Invalid edges rejected before execution. |

Mevcut `task_ids` girişi ve doğrulanmış yöntemleri korunur. Yeni akışlar açıklanan yerel CLI üzerinden tanımlanır. / Existing `task_ids` methods retain their original restrictions. User-defined flows use the local CLI.
