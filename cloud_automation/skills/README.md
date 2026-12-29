# İki mevcut Skillpack işlevi

İki bağımsız saf Python `perform` işlevi kaynak bytes'ları değiştirilmeden alınmıştır;
fabrika yürütücüsü, fabrika plan derleyicisi, RAR, sözlük veya paket arama sistemi
bu çalışma yoluna bağlanmamıştır.

- V1: rule-forward-chain 0.1.0 (5.15), `rule_forward_chain.py`.
- V2: workflow-topological-order 0.1.0 (8.17), `workflow_topological_order.py`.

Kaynak: mevcut Skillpack 0.1.0 uygulamalarının perform.py işlevleri.
İki işlevin MIT lisansı ve NOTICE dosyaları yanındadır. Burada bağımsız
işlevler olarak çağrılırlar; bir Skillpack paketinin tamamının bu yeni
uygulamada yeniden RELEASE_READY sertifikası aldığı iddia edilmez.
V3 mevcut iş çıktılarının V2 sırasına göre birleştirilmesidir (gömme vektörü değildir).
