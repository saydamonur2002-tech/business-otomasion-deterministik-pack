"""Rebuild the optional sibling runtime from pinned Ubuntu and PyPI packages."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent
REPORT = ROOT / 'raporlar/yerel-106'


def prepare(cache=None):
    target = ROOT.parent / 'runtime'
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    manifest = json.loads((REPORT / 'paketler.json').read_bytes())
    with tempfile.TemporaryDirectory(dir=ROOT.parent) as temp:
        stage = Path(temp)
        runtime = stage / 'runtime'
        wheels = stage / 'wheels'
        wheels.mkdir()
        for group, packages in manifest.items():
            for name, digest in packages.items():
                if Path(name).name != name:
                    raise ValueError(name)
                deb = name.endswith('.deb')
                dest = (stage if deb else wheels) / name
                if cache:
                    shutil.copyfile(cache / name, dest)
                elif deb:
                    package, version, arch = name.split('_')
                    subprocess.run(['apt-get', 'download', package+'='+unquote(version)],
                                   cwd=stage, check=True)
                else:
                    package, version = name.split('-')[:2]
                    url = f'https://pypi.org/pypi/{package}/{version}/json'
                    data = json.loads(subprocess.check_output(['curl','-fsSL',url]))
                    link = next(x['url'] for x in data['urls'] if x['filename']==name)
                    subprocess.run(['curl','-fsSL','--proto','=https',link,'-o',dest],check=True)
                if hashlib.sha256(dest.read_bytes()).hexdigest() != digest:
                    raise ValueError('checksum mismatch: '+name)
                if deb:
                    subprocess.run(['dpkg-deb','-x',dest,runtime],check=True)
        usr = runtime / 'usr'
        (usr/'faas').mkdir()
        subprocess.run([
            'bwrap','--unshare-all','--die-with-parent','--clearenv',
            '--ro-bind','/usr','/usr','--symlink','usr/lib','/lib',
            '--symlink','usr/lib64','/lib64','--proc','/proc','--dev','/dev',
            '--tmpfs','/tmp','--ro-bind',wheels,'/wheels',
            '--ro-bind',usr/'share/python-wheels','/pip','--bind',usr/'faas','/target',
            '--chdir','/tmp','--setenv','PYTHONPATH','/pip/pip-24.0-py3-none-any.whl',
            '--setenv','HOME','/tmp','/usr/bin/python3','-m','pip','install',
            '--disable-pip-version-check','--no-index','--no-compile','--target','/target',
            '--find-links','/wheels','functions-framework'],check=True)
        shutil.copyfile(REPORT/'pypi.json',usr/'advisories.json')
        runtime.rename(target)


if __name__ == '__main__':
    prepare(Path(sys.argv[1]) if len(sys.argv)==2 else None)
