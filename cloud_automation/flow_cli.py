"""JSON-only local workflow CLI. The public MCP tool keeps its original scope."""
import argparse
import json
import sys
from pathlib import Path

from . import contracts, flows


def read(path):
    def unique(items):
        obj = dict(items)
        if len(obj) != len(items):
            raise ValueError('Duplicate JSON key')
        return obj

    def invalid(value):
        raise ValueError(f'Invalid JSON number: {value}')

    with path.open('rb') as stream:
        raw = stream.read(1_048_577)
    if len(raw) > 1_048_576:
        raise ValueError('JSON file size exceeds 1 MiB')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique, parse_constant=invalid)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Kullanıcı tanımlı yerel otomasyon')
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--katalog', action='store_true', help='Görevleri ve veri türlerini listele')
    source.add_argument('--akis', type=Path, help='JSON akışı. Veri yoksa yalnızca planlar')
    source.add_argument('--yontem', type=Path, help='Doğrulanmış yöntemi yeniden kullan')
    parser.add_argument('--veri', type=Path, help='Girdi JSON dosyası')
    parser.add_argument('--beklenen', type=Path, help='Adım adına göre beklenen çıktılar')
    parser.add_argument('--fiyat', type=Path, help='Ekonomi görevleri için rate ve budget')
    parser.add_argument('--kaydet', type=Path, help='Başarılı yöntemi yeni bir dosyaya kaydet')
    parser.add_argument('--seri', action='store_true', help='Tek çalışanla yürüt')
    args = parser.parse_args(argv)
    if args.katalog and args.veri:
        parser.error('--katalog does not execute')
    if args.yontem and args.kaydet:
        parser.error('Cannot overwrite a saved method')
    if not args.veri and (args.yontem or args.beklenen or args.kaydet or args.fiyat or args.seri):
        parser.error('--veri required')
    try:
        if args.katalog:
            result = contracts.catalog()
        elif not args.veri:
            result = flows.plan(read(args.akis))
        else:
            kw = {'serial': args.seri}
            for key, path in [('expected', args.beklenen), ('price', args.fiyat)]:
                if path:
                    kw[key] = read(path)
                    if not isinstance(kw[key], dict):
                        raise ValueError(f'{key} must be a JSON object')
            data = read(args.veri)
            if args.yontem:
                result = flows.replay(read(args.yontem), data, **kw)
            else:
                if args.kaydet and args.kaydet.exists():
                    raise FileExistsError(args.kaydet)
                result = flows.run(read(args.akis), data, save=args.kaydet, **kw)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0 if args.katalog or result.get('verified', True) else 1
    except (OSError, ValueError, RuntimeError, TypeError, KeyError, OverflowError) as exc:
        print(json.dumps({'error': f'{type(exc).__name__}: {exc}'}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
