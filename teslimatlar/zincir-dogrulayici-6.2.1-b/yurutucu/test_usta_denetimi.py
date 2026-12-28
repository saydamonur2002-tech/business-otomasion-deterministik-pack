import hashlib,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from usta_denetimi import inceleme_hazirla,_bayt

class UstaKuralTest(unittest.TestCase):
    def test_kesin_yanit_usta_yok(self):
        self.assertIsNone(inceleme_hazirla({'tur':'dogrulandi'}, {}, {}, []))
    def test_belirsiz_yanit_usta_bekler(self):
        r=inceleme_hazirla({'tur':'bilmiyorum','neden':'butce'}, {'cikti':'tatmin-karari'}, {'girdi':{'x':1}}, [{'dogrulanmamis_sonuc':False}])
        self.assertEqual(r['muhatap'],'usta');self.assertEqual(r['durum'],'denetim-bekliyor');self.assertIs(r['kesin'],False);self.assertIs(r['kanit']['adaylar'][0]['dogrulanmamis_sonuc'],False);self.assertNotIn('yansitma',r)
    def test_deterministik_ayrik(self):
        k={'tur':'bilmiyorum','neden':'kurala-uyan-yok'};a=inceleme_hazirla(k,{'uygulama':'mantik'},{},[]);b=inceleme_hazirla(k,{'uygulama':'uzay'},{},[])
        self.assertEqual(a,inceleme_hazirla(k,{'uygulama':'mantik'},{},[]));self.assertNotEqual(a['inceleme_id'],b['inceleme_id'])
    def test_buyuk_kanit_sinir(self):
        r=inceleme_hazirla({'tur':'bilmiyorum','neden':'butce'},{},{'girdi':{'x':'ç'*70000}},[])
        self.assertFalse(r['tam_icerik']);self.assertLessEqual(len(_bayt(r)),65536);self.assertEqual(r['durum'],'denetim-bekliyor')

@unittest.skipUnless(os.environ.get('SKILLPACK_REAL')=='1','Gerçek paket teslimatı gerekli')
class GercekUstaTest(unittest.TestCase):
    def setUp(self):
        import dogrula as D
        self.D=D;self.s={'uygulama':'mantik','girdiler':{'x0':'onerme-formulu@aima'},'cikti':'gecerlilik-karari','maks_derinlik':1}
    def ornek(self,v):return {'girdi':{'x0':'A | ~A'},'vektor':{'secim':['esle','a',['adaylar'],['al',['ad','a'],'sira']],'yonerge':['esit',['deger'],v]}}
    def test_kesin_usta_yok_belirsiz_usta_var(self):
        for v in (True,False):
            with tempfile.TemporaryDirectory() as d:
                r=self.D.dogrula(self.s,self.ornek(v),d)
                self.assertEqual('yansitma' in r,v);self.assertEqual('usta_denetimi' in r,not v)
                if not v:
                    self.assertEqual(r['usta_denetimi']['durum'],'denetim-bekliyor');self.assertIs(r['usta_denetimi']['kesin'],False);self.assertFalse((Path(d)/'kume-ilkeleri').exists())
    def test_hata_kaniti_korunur_ama_yansimaz(self):
        a=self.D.cagir
        def bozuk(kok,girdi,komut):
            k,r=a(kok,girdi,komut)
            if Path(kok).name=='totoloji-denetimi':r['result']={'durum':'bilmiyorum','neden':'butce'}
            return k,r
        with tempfile.TemporaryDirectory() as d,patch.object(self.D,'cagir',side_effect=bozuk):
            r=self.D.dogrula(self.s,self.ornek(True),d)
            self.assertNotIn('yansitma',r);self.assertEqual(r['karar']['tur'],'bilmiyorum');self.assertEqual(r['usta_denetimi']['kanit']['adaylar'][0]['adim']['dogrulanmamis_sonuc']['neden'],'butce');self.assertFalse((Path(d)/'kume-ilkeleri').exists())
    def test_gercek_cdcl_butce_usta_kaniti(self):
        # Native CDCL: zor, deterministik 800-değişkenli garantili SAT girdisi.
        import random
        rng=random.Random(29012026+100000+100*800);n=800;a=[rng.choice((-1,1)) for _ in range(n)];c=[]
        for _ in range(round(n*4.26)):
            v=rng.sample(range(1,n+1),3);cl=[x*rng.choice((-1,1)) for x in v]
            if not any(x*a[abs(x)-1]>0 for x in cl):cl[0]*=-1
            c.append(cl)
        p='cdcl-sat';adim={'paket':p,'surum':'0.1.1','cikti_alani':'tatmin','manifest_sha256':hashlib.sha256((self.D.PAKETLER/p/'manifest.json').read_bytes()).hexdigest()}
        with self.assertRaises(self.D.AdimHatasi) as cm:self.D.paket_calistir(adim,{'tumceler':c,'degisken_sayisi':n},{},{'paket_cagrisi':0})
        self.assertEqual(cm.exception.inceleme['dogrulanmamis_sonuc']['durum'],'bilmiyorum')
        r=inceleme_hazirla({'tur':'bilmiyorum','neden':'butce'},{'cikti':'tatmin-karari'},{},[cm.exception.inceleme]);self.assertEqual(r['durum'],'denetim-bekliyor')

if __name__=='__main__':unittest.main(verbosity=2)
