"""B ön kuralı: parçanın yerel anlamı, işlemi ve doğrulanmış çıktısı.
Kayıt tutmaz; başka kümeleri okumaz; LLM/hakem yok. Bilinmeyen kuralda yansıtma yok.
"""
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

class YansitmaHatasi(Exception):
    pass

SIGMA = 5.670374e-8  # teslim edilen uzay paketinin sabiti

# statik, sürüme ve çıktı alanına özgü yerel işlev sözleşmeleri
YEREL = {
    ('totoloji-denetimi', '0.1.0', 'totoloji'): ({'ifade'}, 'gecerlilik-karari'),
    ('gecisli-kapanis', '0.1.0', 'kapanis'): ({'matris'}, 'komsuluk-matrisi'),
    ('atmosfer-kutlesi', '0.1.0', 'kutle_kg'): ({'R_m','g_ms2','p_bar'}, 'atmosfer-kutlesi(kg)'),
    ('denge-sicakligi', '0.1.0', 'T_K'): ({'S_Wm2','albedo'}, 'yuzey-sicakligi(K)'),
    ('isinim-farki', '0.1.0', 'zorlama_Wm2'): ({'T_K','T_hedef_K'}, 'isinim-zorlamasi(W/m2)'),
    ('cnf-donusumu', '0.1.1', 'sonuc'): ({'ifade'}, 'cnf-esdeger'),
    ('dpll-sat', '0.1.1', 'tatmin'): ({'ifade'}, 'tatmin-karari'),
    ('dpll-sat', '0.1.1', 'model'): ({'ifade'}, 'model-saglar'),
    ('cdcl-sat', '0.1.1', 'tatmin'): (None, 'tatmin-karari'),
    ('cdcl-sat', '0.1.1', 'model'): (None, 'model-saglar'),
}

def _okumalar(v):
    if not isinstance(v,list) or not v:return set()
    if v[0]=='girdi' and len(v)==2 and isinstance(v[1],str):return {v[1]}
    if v==['deger']:return {'@deger'}
    return set().union(*(_okumalar(x) for x in v[1:]))

def komutu_coz(adim, girdi, kurallar=None):
    """Yalnız o parçanın (paket, sürüm, girdi alanları, çıktı alanı) komutunu çözer."""
    kimlik=(adim['paket'],adim['surum'],adim['cikti_alani'])
    if kimlik in YEREL:
        alanlar,anlam=YEREL[kimlik]
        if alanlar is None:
            if set(girdi) not in ({'ifade'},{'tumceler'},{'tumceler','degisken_sayisi'}):
                raise YansitmaHatasi('CDCL komutunun anlamı belirlenemedi')
        elif set(girdi)!=alanlar:
            raise YansitmaHatasi('girdi alanları yerel işlevle eşleşmiyor')
        return {'kimlik':kimlik,'anlam':anlam,'girdi':girdi,'yonerge':None}
    # Yeni parçalar için komutun açık matematiksel yönergesi; kural yoksa tahmin yok.
    k=f'{kimlik[0]}@{kimlik[1]}:{kimlik[2]}'
    y=(kurallar or {}).get(k)
    if not isinstance(y,dict) or set(y)!={'anlam','girdiler','yonerge'}:
        raise YansitmaHatasi('yerel anlam kuralı yok: '+k)
    if not isinstance(y['anlam'],str) or not y['anlam'].strip() or not isinstance(y['girdiler'],list) or not all(isinstance(x,str) for x in y['girdiler']) or sorted(y['girdiler'])!=sorted(girdi):
        raise YansitmaHatasi('yerel komut alanları uyuşmuyor')
    if not set(girdi).union({'@deger'}).issubset(_okumalar(y['yonerge'])):
        raise YansitmaHatasi('yönerge girdiyi ve sonucu okumalı')
    return {'kimlik':kimlik,'anlam':y['anlam'],'girdi':girdi,'yonerge':y['yonerge']}

def _vektor(dog, girdi, deger, ad, yonerge, sure):
    # Var olan B vektör dilinin salt matematiksel değerlendirmesi; süreçteki kural.
    # Ayrı çağrı yalnız mevcut 10 s süre sınırını korumak içindir; durum/iz yazmaz.
    ham=json.dumps({'girdi':girdi,'deger':deger,'ad':ad,'yonerge':yonerge},ensure_ascii=False,separators=(',',':')).encode()
    if len(ham)>65536 or sure<=0:return False
    try:
        p=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--vektor',str(dog)],input=ham,capture_output=True,timeout=sure)
        return p.returncode==0 and p.stdout==b'true\n'
    except (subprocess.TimeoutExpired,OSError):return False

def _vektor_ici(dog):
    d=json.load(sys.stdin)
    spec=importlib.util.spec_from_file_location('yerel_b_vektor',Path(dog)/'tool/main.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    v=d['yonerge']
    if v is None:v=json.loads((Path(dog)/'assets/vektorler.json').read_text())['vektorler'][d['ad']]['yonerge']
    m.vektor_denetle(v,d['girdi'],okur='deger')
    return m.vektore_uyar(v,d['girdi'],d['deger'])

def _sayi(x):
    if type(x) not in (int,float,str):raise ValueError('sayı değil')
    v=float(x)
    if not math.isfinite(v):raise ValueError('sonlu değil')
    return v

def _yaklasik(v, beklenen):
    return math.isclose(_sayi(v),beklenen,rel_tol=2e-8,abs_tol=1e-7)

def _kapanis(g,v):
    a=g['matris'];n=len(a)
    if not 1<=n<=64 or any(len(r)!=n or any(type(x)!=int or x not in (0,1) for x in r) for r in a):return False
    bek=[]
    for i in range(n):
        s={i};kuyruk=[i]
        while kuyruk:
            j=kuyruk.pop()
            for k,b in enumerate(a[j]):
                if b and k not in s:s.add(k);kuyruk.append(k)
        bek.append([int(k in s) for k in range(n)])
    return v==bek and isinstance(v,list) and all(type(x)==int for row in v for x in row)

def _dimacs_vektor(g,s, sure):
    c=g['tumceler']; n=g.get('degisken_sayisi',max((abs(x) for cl in c for x in cl),default=0))
    if type(n)!=int or n<0 or n>10000 or any(type(x)!=int or not 1<=abs(x)<=n for cl in c for x in cl):return False
    if s.get('tatmin') is True:
        model=s.get('model')
        if not isinstance(model,list) or len(model)!=n or any(type(x)!=int for x in model):return False
        atama=set(model)
        return set(map(abs,atama))==set(range(1,n+1)) and all(atama.intersection(cl) for cl in c)
    if s.get('tatmin') is not False or s.get('model') is not None:return False
    # UNSAT kararını sertifika olmadan doğru sayma. Mevcut 10 s sınırı içinde
    # matematiksel olarak tüm olasılıkları dışla; dolarsa "bilmiyorum".
    if any(not cl for cl in c):return True
    birim={cl[0] for cl in c if len(cl)==1}
    if any(-x in birim for x in birim):return True
    if sure<=0:return False
    ham=json.dumps({'n':n,'c':c},separators=(',',':')).encode()
    if len(ham)>65536:return False
    try:
        r=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--unsat'],input=ham,capture_output=True,timeout=sure)
        return r.returncode==0 and r.stdout==b'true\n'
    except (subprocess.TimeoutExpired,OSError):return False

def yansit(komut, sonuc, dog, sure=10.0):
    """Çıktıyı ancak bu parçanın yerel matematiksel yönergesi sağlanınca ilet."""
    p,s,alan=komut['kimlik'];g=komut['girdi'];a=komut['anlam']
    if sure<=0 or not isinstance(sonuc,dict) or ('durum' in sonuc and sonuc['durum']!='tamam') or alan not in sonuc:
        raise YansitmaHatasi('iş tamamlanmadı; yansıtma yok')
    v=sonuc[alan]
    try:
        if komut['yonerge'] is not None:ok=_vektor(dog,g,v,None,komut['yonerge'],sure)
        elif p=='gecisli-kapanis':ok=_kapanis(g,v)
        elif p=='atmosfer-kutlesi':
            r=_sayi(g['R_m']);gg=_sayi(g['g_ms2']);pr=_sayi(g['p_bar']);ok=r>0 and gg>0 and pr>=0 and _yaklasik(v,4*math.pi*r*r*pr*100000/gg)
        elif p=='denge-sicakligi':
            ak=_sayi(g['S_Wm2']);al=_sayi(g['albedo']);ok=ak>=0 and 0<=al<=1 and _yaklasik(v,(ak*(1-al)/(4*SIGMA))**0.25)
        elif p=='isinim-farki':
            t=_sayi(g['T_K']);h=_sayi(g['T_hedef_K']);ok=t>=0 and h>=0 and _yaklasik(v,SIGMA*(h**4-t**4))
        elif p=='cdcl-sat' and 'tumceler' in g:ok=_dimacs_vektor(g,sonuc,sure)
        elif p in ('cdcl-sat','dpll-sat'):
            # Doğru karar ile model birbiriyle tutarlı olmalı; model varsa onu da denetle.
            if type(sonuc.get('tatmin')) is not bool:ok=False
            elif sonuc['tatmin'] is True and isinstance(sonuc.get('model'),dict):
                ok=_vektor(dog,g,sonuc['model'],'model-saglar',None,sure)
            elif sonuc['tatmin'] is False and sonuc.get('model') is None:
                ok=_vektor(dog,g,False,'tatmin-karari',None,sure)
            else:ok=False
        elif p=='totoloji-denetimi':ok=_vektor(dog,g,v,'gecerlilik-karari',None,sure)
        elif p=='cnf-donusumu':ok=_vektor(dog,g,v,'cnf-esdeger',None,sure)
        else:ok=False
    except (TypeError,ValueError,KeyError,ArithmeticError,IndexError,RecursionError):ok=False
    if ok is not True:raise YansitmaHatasi('yerel anlam-işlev yönergesi sağlanmadı; yansıtma yok: '+p)
    return v

if __name__=='__main__':
    try:
        if sys.argv[1]=='--vektor':ok=_vektor_ici(sys.argv[2])
        elif sys.argv[1]=='--unsat':
            # Yalnız mevcut girdide kullanılan değişkenler (boşta kalanlar sonucu değiştirmez).
            d=json.load(sys.stdin);c=d['c'];ids=sorted({abs(x) for cl in c for x in cl});idx={x:i for i,x in enumerate(ids)}
            cc=[[(idx[abs(x)],x>0) for x in cl] for cl in c]
            ok=not any(all(any(bool((a>>i)&1)==b for i,b in cl) for cl in cc) for a in range(1<<len(ids)))
        else:ok=False
        print('true' if ok else 'false')
    except Exception:sys.exit(2)
