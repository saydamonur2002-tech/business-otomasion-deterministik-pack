"""Test adapter to unmodified public B delivery. The private STANDART archive is distinct."""
import hashlib
import json
import os
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path

PRIVATE_STANDARD_SHA256 = '5f5868e84664822a3af479451580cb88b0f79cab278dae9313355a9c7515a6e8'
PUBLIC_VALIDATOR_SHA256 = '5f42fca7e5e8c382fb69c49e1c909df374e65cf93a4236408d560c4111ff0403'
PUBLIC_DELIVERY_SHA256 = 'cad38653bd3881e4ac0d669b8476e9633ed10b953922a2a85b6d2a8842e35b43'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inspect_manifest(root):
    manifest = json.loads((root/'manifest.json').read_text())
    mismatches = []
    for rel, expected in manifest.get('files_sha256', {}).items():
        p = (root/rel).resolve()
        if not p.is_relative_to(root.resolve()):
            raise ValueError('manifest path escapes root')
        actual = sha(p) if p.is_file() else None
        if actual != expected:
            mismatches.append({'package':root.name,'path':rel,'expected':expected,'actual':actual})
    return manifest,mismatches


def verify_pinned_archive(root, archive, esl, dog, energy, driver):
    if sha(archive)!=PUBLIC_DELIVERY_SHA256:
        raise ValueError('not the exact public delivery archive')
    with zipfile.ZipFile(archive) as z:
        prefix='zincir-dogrulayici-6.2.1-b-teslim/'
        for base in (esl,energy):
            expected={n for n in z.namelist() if n.startswith(prefix+str(base.relative_to(root))+'/') and not n.endswith('/')}
            actual={prefix+str(p.relative_to(root)) for p in base.rglob('*') if p.is_file()}
            if expected!=actual or any(z.read(n)!=(root/n[len(prefix):]).read_bytes() for n in expected):
                raise ValueError('extracted public source differs from archive')
        if z.read(prefix+str(driver.relative_to(root)))!=driver.read_bytes():
            raise ValueError('extracted runner differs from archive')
    with zipfile.ZipFile(root/'dogrulayici/zincir-dogrulayici-6.2.1-b.zip') as z:
        expected={n for n in z.namelist() if not n.endswith('/')}
        actual={str(p.relative_to(dog.parent)) for p in dog.rglob('*') if p.is_file()}
        if expected!=actual or any(z.read(n)!=(dog.parent/n).read_bytes() for n in expected):
            raise ValueError('validator extraction differs from pinned source')


def run_public_delivery(root, rows, python='python3.13', repeats=1, diagnostic_archive=None):
    root = Path(root).resolve()
    esl = root/'eslestirici/skillpack-eslestirici-1.3.0-b'
    dog = root/'dog/skillpack-zincir-dogrulayici'
    packages = root/'paketler/paketler'
    energy = packages/'enerji-butcesi'
    driver = root/'yurutucu/dogrula.py'
    if sha(root/'dogrulayici/zincir-dogrulayici-6.2.1-b.zip') != PUBLIC_VALIDATOR_SHA256:
        raise ValueError('different validator archive')
    matcher_manifest,matcher_errors = inspect_manifest(esl)
    validator_manifest,validator_errors = inspect_manifest(dog)
    if matcher_manifest['version'] != '1.3.0-b' or validator_manifest['version'] != '6.2.1-b':
        raise ValueError('incorrect public B versions')
    if sha(energy/'manifest.json') != 'f268a7cd000b6f313d94eaca1bc1929ac359948b43a70afd674eee6ace6e7ba9':
        raise ValueError('wrong energy package')
    _,energy_errors=inspect_manifest(energy)
    errors=matcher_errors+validator_errors+energy_errors
    if errors and diagnostic_archive is None:
        return {'status':'BLOCKED_MANIFEST_INTEGRITY','variant':'PUBLIC_B_DELIVERY_NOT_PRIVATE_STANDARD','manifest_mismatches':errors,'cases':[],'production_admission':False}
    # Only allow an opt-in experimental diagnostic against the exact published archive.
    if diagnostic_archive is not None:
        verify_pinned_archive(root,diagnostic_archive,esl,dog,energy,driver)
    watched = sorted({p for d in (esl,dog,energy) for p in d.rglob('*') if p.is_file()} | {driver})
    before = {str(p):sha(p) for p in watched}
    env = {**os.environ, 'ESL':str(esl), 'DOG':str(dog), 'PAKETLER':str(packages), 'PYTHONDONTWRITEBYTECODE':'1'}
    interpreter = subprocess.run([python,'--version'], capture_output=True, text=True, check=True, timeout=5).stdout.strip()
    cases = []
    def single(row, repetition, wrong=False):
        expected = row['power_w']*60 + int(wrong)
        query = {'cikti':'enerji(J)', 'girdiler':{'kalemler':'enerji-kalem-listesi'}, 'uygulama':'uzay', 'maks_derinlik':1}
        example = {'girdi':{'kalemler':[[f"load{row['target_pct']}",'60',str(row['power_w'])]]},
                   'vektor':{'secim':['esle','a',['adaylar'],['al',['ad','a'],'sira']], 'yonerge':['esit',['deger'],str(expected)]}}
        with tempfile.TemporaryDirectory(prefix='cloud-b-test-') as td:
            p = Path(td); q=p/'query.json'; e=p/'example.json'
            q.write_text(json.dumps(query, separators=(',',':'))); e.write_text(json.dumps(example,separators=(',',':')))
            started = time.perf_counter_ns()
            proc = subprocess.run([python,'-B',str(driver),str(q),str(e),str(p/'state')], env=env, cwd=p, capture_output=True, text=True, timeout=35)
            elapsed_ns = time.perf_counter_ns()-started
            if proc.returncode != 0:
                raise RuntimeError(f'public B runner error: exit {proc.returncode}; {proc.stderr[:300]}')
            out = json.loads(proc.stdout)
        accepted = out['karar']['tur']=='dogrulandi'
        if wrong:
            passed = not accepted and out['karar']['neden']=='kurala-uyan-yok'
        else:
            passed = accepted and out['adaylar']==[{'anahtar':'0','durum':'gecti','adim_sayisi':1}]
        cases.append({'target_pct':row['target_pct'], 'repeat':repetition, 'negative_oracle':wrong, 'expected_J':expected,
                      'elapsed_ns':elapsed_ns, 'actual_decision':out['karar']['tur'], 'reason':out['karar']['neden'], 'pass':passed})
    for i in range(repeats):
        for row in rows:
            single(row,i+1)
    single(rows[-1],1,wrong=True)
    after = {str(p):sha(p) for p in watched}
    return {'status':('DIAGNOSTIC_PASS_MANIFEST_MISMATCH' if errors else 'DIAGNOSTIC_PASS') if all(c['pass'] for c in cases) and before==after else 'FAIL', 'manifest_mismatches':errors,'production_admission':False, 'variant':'PUBLIC_B_DELIVERY_NOT_PRIVATE_STANDARD',
            'matcher_version':matcher_manifest['version'], 'validator_version':validator_manifest['version'],
            'declared_python':validator_manifest['runtime']['python'], 'actual_python':interpreter,
            'public_delivery_archive_sha256':PUBLIC_DELIVERY_SHA256 if diagnostic_archive is not None else None,
            'integrity_files':len(watched), 'source_unchanged':before==after, 'private_memory_touched':False,
            'public_energy_package_status':'EXPERIMENTAL_NOT_RELEASE_READY', 'cases':cases}
