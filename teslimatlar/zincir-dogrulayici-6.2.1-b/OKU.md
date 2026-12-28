# İçerik

- dogrulayici/zincir-dogrulayici-6.2.1-b.zip : doğrulayıcı (sha256 5f42fca7e5e8c382fb69c49e1c909df374e65cf93a4236408d560c4111ff0403, 63 test geçer)
- eslestirici/skillpack-eslestirici-1.3.0-b : eşleştirici, arşivde kurallı dört paketin özeti (0.1.1)
- paketler/paketler : koşuda kullanılan paketler. cnf-donusumu, dpll-sat, cdcl-sat, ve-veya-dagitimi 0.1.1 (kural), gerisi özgün paketlerin kopyası (değişmedi)
- kural-paketler/ : dört kurallı paketin tarball'ları, fark.txt (özgüne göre fark), arsiv-kural.jsonl
- yurutucu/dogrula.py : yürütücü (sıfır toplam)
- testler/ : bütün test setleri ve varyasyonları (t240, t480, t1600, t1600z; -s, -s100, -s100k, -sb, -sbk; karisik1-3; testler*.json), üreticiler (uret*.py, sirasiz.py, cevir*.py), kos.py, kos_derin.py, kahin.py (kaba kuvvet), kap64b.py (bu koşu)
- sonuclar/kap64b/ : 12 koşunun sonuçları (.jsonl), hataları (.err), ilke hafızaları; kap64b.log
- sonuclar/t4z8/ : 12 çalışmayan testin ölçümü
- OZET.md : çıktı özeti

# Çalıştırma (örnek)
unzip dogrulayici/zincir-dogrulayici-6.2.1-b.zip -d dog
cd testler
DOG=../dog/skillpack-zincir-dogrulayici ESL=../eslestirici/skillpack-eslestirici-1.3.0-b PAKETLER=../paketler/paketler YURUTUCU=../yurutucu python3 kos_derin.py <durum-klasoru> t1600-sbk-kimlik.json > sonuc.jsonl

Bu zip'in içinden denendi: temel setten 20 test (mutlak yollarla) 20/20, zor setten 8 test (yukarıdaki göreli yollarla) 8/8 kaba kuvvetle aynı.
kap64b.py kendi makinemdeki mutlak yolları kullanır; olduğu gibi çalışmaz, yukarıdaki gibi yolları verin.
Paketlerdeki C araçları ikili olarak gelir; başka mimaride yeniden derlenmeleri gerekebilir.
İmza, usta onayı, push, paylaşım yok.
