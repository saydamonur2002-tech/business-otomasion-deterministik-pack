"""Usta (insan) yalnız belirsiz cevabı inceler; otomatik onay veya kalıcı kayıt yok."""
import hashlib
import json

def _bayt(v):
    return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')

def _ozet(v):return hashlib.sha256(_bayt(v)).hexdigest()

def inceleme_hazirla(karar, sorgu, ornek, adaylar):
    """Bilmiyorum ise insana yönelik, kesin olmayan bir denetim isteği döndürür.
    Bu istek zincire geri beslenmez; Usta onayı vermez, hafızaya yazmaz.
    """
    if karar.get('tur')!='bilmiyorum':return None
    kanit={'komut':sorgu,'ornek':ornek,'adaylar':adaylar,'neden':karar.get('neden')}
    r={'muhatap':'usta','durum':'denetim-bekliyor','kesin':False,'inceleme_id':_ozet(kanit),'kanit':kanit,'tam_icerik':True}
    # İnceleme çıktısı tek çağrının 64 KiB sınırını aşmasın. Bu durumda yönlendirme
    # korunur; tam özgün komut ve sonuçlar kullanıcıdan yeniden istenir, tahmin edilmez.
    if len(_bayt(r))>65536:
        r['tam_icerik']=False
        r['kanit']={'neden':karar.get('neden'),'komut_sha256':_ozet(sorgu),'ornek_sha256':_ozet(ornek),'adaylar_sha256':_ozet(adaylar),'aday_sayisi':len(adaylar)}
        r['not']='Tam içerik 64 KiB sınırını aşıyor; özgün komut ve adaylar Usta tarafından istenmelidir.'
    return r
