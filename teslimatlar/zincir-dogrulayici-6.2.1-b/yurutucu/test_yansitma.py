import hashlib, json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import yansitma as Y

def adim(p,a,v='0.1.0'):
    return {'paket':p,'surum':v,'cikti_alani':a}

class YerelKuralTest(unittest.TestCase):
    def test_dogru_sicaklik(self):
        c=Y.komutu_coz(adim('denge-sicakligi','T_K'),{'S_Wm2':'1361','albedo':'0.3'})
        v=(1361*0.7/(4*Y.SIGMA))**.25
        self.assertEqual(Y.yansit(c,{'T_K':str(v)},'.'),str(v))
    def test_yanlis_sicaklik(self):
        c=Y.komutu_coz(adim('denge-sicakligi','T_K'),{'S_Wm2':'1361','albedo':'0.3'})
        with self.assertRaises(Y.YansitmaHatasi):Y.yansit(c,{'T_K':'17'},'.')
    def test_bilinmeyen_paket(self):
        with self.assertRaises(Y.YansitmaHatasi):Y.komutu_coz(adim('bilinmeyen','x'),{'x':1})
    def test_eksik_girdi(self):
        with self.assertRaises(Y.YansitmaHatasi):Y.komutu_coz(adim('denge-sicakligi','T_K'),{'S_Wm2':'1361'})
    def test_bilinmeyen_cikti(self):
        with self.assertRaises(Y.YansitmaHatasi):Y.komutu_coz(adim('denge-sicakligi','baska'),{'S_Wm2':'1361','albedo':'0.3'})
    def test_kapanis(self):
        c=Y.komutu_coz(adim('gecisli-kapanis','kapanis'),{'matris':[[0,1],[0,0]]})
        self.assertEqual(Y.yansit(c,{'kapanis':[[1,1],[0,1]]},'.'),[[1,1],[0,1]])
        with self.assertRaises(Y.YansitmaHatasi):Y.yansit(c,{'kapanis':[[1,0],[0,1]]},'.')
    def test_sat_model(self):
        c=Y.komutu_coz(adim('cdcl-sat','tatmin','0.1.1'),{'tumceler':[[1,-2],[2]],'degisken_sayisi':2})
        self.assertIs(Y.yansit(c,{'durum':'tamam','tatmin':True,'model':[1,2]},'.'),True)
        with self.assertRaises(Y.YansitmaHatasi):Y.yansit(c,{'durum':'tamam','tatmin':True,'model':[-1,2]},'.')
    def test_butce(self):
        c=Y.komutu_coz(adim('cdcl-sat','tatmin','0.1.1'),{'tumceler':[[1]]})
        with self.assertRaises(Y.YansitmaHatasi):Y.yansit(c,{'durum':'bilmiyorum','neden':'butce'},'.')
    def test_unsat_dogru_ve_yanlis(self):
        c=Y.komutu_coz(adim('cdcl-sat','tatmin','0.1.1'),{'tumceler':[[1],[-1]]})
        self.assertIs(Y.yansit(c,{'durum':'tamam','tatmin':False,'model':None},'.'),False)
        c=Y.komutu_coz(adim('cdcl-sat','tatmin','0.1.1'),{'tumceler':[[1]]})
        with self.assertRaises(Y.YansitmaHatasi):Y.yansit(c,{'durum':'tamam','tatmin':False,'model':None},'.')
    def test_sahte_yonerge(self):
        with self.assertRaises(Y.YansitmaHatasi):Y.komutu_coz(adim('o','sonuc'),{'x':1},{'o@0.1.0:sonuc':{'anlam':'o','girdiler':['x'],'yonerge':True}})
    def test_sure_bitti(self):
        c=Y.komutu_coz(adim('cdcl-sat','tatmin','0.1.1'),{'tumceler':[[1]]})
        with self.assertRaises(Y.YansitmaHatasi):Y.yansit(c,{'tatmin':True,'model':[1]},'.',sure=0)

@unittest.skipUnless(os.environ.get('SKILLPACK_REAL')=='1','Gerçek paket teslimatı gerekli')
class GercekYurutucuTest(unittest.TestCase):
    def setUp(self):
        import dogrula as D
        self.D=D
        self.s={'uygulama':'mantik','girdiler':{'x0':'onerme-formulu@aima'},'cikti':'gecerlilik-karari','maks_derinlik':1}
    def _plan(self,p,a,v,g):
        return {'adim':{'paket':p,'surum':v,'manifest_sha256':hashlib.sha256((self.D.PAKETLER/p/'manifest.json').read_bytes()).hexdigest(),'cikti_alani':a,'girdiler':g}}
    def test_gercek_tam_zincir_yansitma(self):
        for beklenen in (True,False):
            with tempfile.TemporaryDirectory() as d:
                o={'girdi':{'x0':'A | ~A'},'vektor':{'secim':['esle','a',['adaylar'],['al',['ad','a'],'sira']],'yonerge':['esit',['deger'],beklenen]}}
                a=self.D.dogrula(self.s,o,d)
                self.assertEqual('yansitma' in a,beklenen)
                self.assertEqual(a['karar']['tur'],'dogrulandi' if beklenen else 'bilmiyorum')
                if beklenen:self.assertIs(a['yansitma']['deger'],True)
                else:self.assertFalse((Path(d)/'kume-ilkeleri').exists())
    def test_gercek_iki_parca(self):
        p=self._plan('denge-sicakligi','T_K','0.1.0',{'S_Wm2':{'baslangic':'s'},'albedo':{'baslangic':'a'}})
        q=self._plan('isinim-farki','zorlama_Wm2','0.1.0',{'T_K':p,'T_hedef_K':{'baslangic':'t'}})
        s={'paket_cagrisi':0};g={'s':'1000','a':'0.3','t':'260'}
        z=self.D.degerlendir(q,g,{},s)
        self.assertEqual(s['paket_cagrisi'],2);self.assertTrue(float(z)>0)
        # Gerçek ilk paketin sonucu bozulursa ikinci paket hiç çağrılmamalı.
        cagir=self.D.cagir
        def bozuk(kok,girdi,komut):
            code,out=cagir(kok,girdi,komut)
            if Path(kok).name=='denge-sicakligi':out['result']['T_K']='17'
            return code,out
        s={'paket_cagrisi':0}
        with patch.object(self.D,'cagir',side_effect=bozuk):
            with self.assertRaises(self.D.AdimHatasi):self.D.degerlendir(q,g,{},s)
        self.assertEqual(s['paket_cagrisi'],1)
    def test_gercek_cdcl_dpll_cnf(self):
        for p in ('cdcl-sat','dpll-sat'):
            for f,w in [('A | B',True),('A & ~A',False)]:
                a=self._plan(p,'tatmin','0.1.1',{'ifade':{'baslangic':'f'}})
                self.assertIs(self.D.degerlendir(a,{'f':f},{},{'paket_cagrisi':0}),w)
        a=self._plan('cnf-donusumu','sonuc','0.1.1',{'ifade':{'baslangic':'f'}})
        self.assertIsInstance(self.D.degerlendir(a,{'f':'A ==> B'},{},{'paket_cagrisi':0}),str)
    def test_gercek_dimacs(self):
        a=self._plan('cdcl-sat','tatmin','0.1.1',{'tumceler':{'baslangic':'c'},'degisken_sayisi':{'baslangic':'n'}})
        for cl,n,w in [([[1,-2],[2]],2,True),([[1],[-1]],1,False)]:
            self.assertIs(self.D.degerlendir(a,{'c':cl,'n':n},{},{'paket_cagrisi':0}),w)
    def test_komuttan_yerel_yonerge(self):
        c=Y.komutu_coz(adim('ornek','sonuc'),{'a':5,'b':2},{'ornek@0.1.0:sonuc':{'anlam':'fark','girdiler':['a','b'],'yonerge':['esit',['deger'],['fark',['girdi','a'],['girdi','b']]]}})
        self.assertEqual(Y.yansit(c,{'sonuc':3},self.D.DOG),3)
        with self.assertRaises(Y.YansitmaHatasi):Y.yansit(c,{'sonuc':4},self.D.DOG)

if __name__=='__main__':unittest.main(verbosity=2)
