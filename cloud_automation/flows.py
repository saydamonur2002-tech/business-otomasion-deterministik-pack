"""User-defined plans. No shell, code strings or implicit task selection."""
import hashlib
import os
import re
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import anti_jepa, contracts, coordinator as c, local_exposure, workflow as w
from .local import LocalCatalog, MEMORY

NAME = re.compile(r'[a-zA-Z][a-zA-Z0-9_-]{0,47}')
STEP_KEYS = {'id', 'task_id', 'from', 'after', 'check'}


def _check_shape(spec):
    if not isinstance(spec, dict) or set(spec) != {'version', 'input', 'steps'}:
        raise ValueError('Expected version, input, steps')
    if type(spec['version']) is not int or spec['version'] != 1:
        raise ValueError('Unsupported workflow version')
    if spec['input'] not in ('reference', 'pairs'):
        raise ValueError('Expected reference or pairs input')
    if not isinstance(spec['steps'], list) or not 1 <= len(spec['steps']) <= 100:
        raise ValueError('Expected 1..100 steps')
    steps = {}
    for s in spec['steps']:
        if not isinstance(s, dict) or set(s) - STEP_KEYS:
            raise ValueError('Unexpected step fields')
        name = s.get('id')
        if not isinstance(name, str) or not NAME.fullmatch(name) or name in steps or name == 'input':
            raise ValueError(f'Invalid or duplicate step id: {name}')
        if not isinstance(s.get('task_id'), str):
            raise ValueError(f'{name}: task_id required')
        after = s.get('after', [])
        if (not isinstance(after, list) or not all(isinstance(a, str) for a in after)
                or len(set(after)) != len(after) or not isinstance(s.get('from'), str)):
            raise ValueError(f'{name}: invalid from/after')
        if s.get('check', 'verified') not in ('verified', 'nonempty'):
            raise ValueError(f'{name}: unsupported check')
        steps[name] = s
    return steps


class Graph(dict):
    """Give the existing V1/V2 planner step names, including repeated tasks."""
    def __init__(self, spec):
        steps = _check_shape(spec)
        tasks = LocalCatalog()
        super().__init__()
        self.bindings = {}
        self.recipes = {}
        self.types = {'input': spec['input']}
        for name, s in steps.items():
            task = s['task_id']
            route = c.route(task, tasks)
            if not route.get('binding'):
                raise ValueError(f"{name}: {route['status']} {task}")
            self[name] = tasks[task]
            self.bindings[name] = route['binding']
            self.types[name] = contracts.contract(task)['returns']
        for name, s in steps.items():
            source = s['from']
            deps = set(s.get('after', []))
            if source != 'input':
                deps.add(source)
            if not deps <= steps.keys():
                raise ValueError(f'{name}: unknown dependency')
            if self.types[source] not in contracts.contract(s['task_id'])['accepts']:
                raise ValueError(f'{name}: incompatible input from {source} ({self.types[source]})')
            self.recipes[name] = sorted(deps)
        # Bind the proof to the exact graph (including which edge carries data)
        # and the implementation. Do not persist inputs or expected outputs.
        paths = [Path(__file__), Path(contracts.__file__), Path(anti_jepa.__file__),
                 Path(local_exposure.__file__), MEMORY, w.DEFAULT_MEMORY]
        self.extension_hash = w.digest([tasks.extension_hash, spec,
                                       [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]])


def plan(spec):
    graph = Graph(spec)
    method = w.define(list(graph), graph)
    return {'method': method, 'types': graph.types, 'executed': False}


def _save(path, record):
    # Publish a complete method once. Concurrent writers cannot clobber a file.
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write((w.canonical(record) + '\n').encode())
            f.flush()
            os.fsync(f.fileno())
            os.link(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def run(spec, data, *, price=None, expected=None, serial=False, save=None, stored=None):
    graph = Graph(spec)
    steps = {s['id']: s for s in spec['steps']}
    if stored is not None and save is not None:
        raise ValueError('Choose verification or replay')
    memory = w.Memory(graph, stored)
    method = memory.describe(list(graph)) if stored is not None else w.define(list(graph), graph)
    if expected is not None and (not isinstance(expected, dict) or not expected or not expected.keys() <= steps.keys()):
        raise ValueError('Expected outputs must name existing steps')
    if spec['input'] == 'pairs':
        data = contracts.pairs(data)
    else:
        c.validate(data)
    runtime = contracts.Runtime(steps.values(), price)
    results = {}

    def invoke(name):
        s = steps[name]
        source = s['from']
        entry = {'id': name, 'task_id': s['task_id'], 'from': source,
                 'binding': method['bindings'][name]}
        failed = [p for p in method['dependencies'][name] if results[p]['status'] != 'PASS']
        if failed:
            return dict(entry, status='BLOCKED', blocked_by=failed)
        try:
            value = data if source == 'input' else results[source]['output']
            out = runtime.invoke(s['task_id'], entry['binding'], graph.types[source], value, data)
            if s.get('check') == 'nonempty' and (out is None or
                    isinstance(out, (list, tuple, str, dict)) and not out):
                raise ValueError('Empty result')
            if expected is not None and name in expected and w.canonical(out) != w.canonical(expected[name]):
                raise ValueError('Expected output mismatch')
            return dict(entry, status='PASS', output=out)
        except Exception as exc:
            return dict(entry, status='FAIL', error=f'{type(exc).__name__}: {exc}')

    with ThreadPoolExecutor(max_workers=2) as pool:
        for layer in method['layers']:
            values = list(map(invoke, layer) if serial or len(layer) == 1 else pool.map(invoke, layer))
            results.update(zip(layer, values))
    vector = [results[k] for k in method['order']]
    ok = all(item['status'] == 'PASS' for item in vector)
    if ok and save is not None:
        memory._remember(method)
        _save(save, {'workflow': spec, 'memory': memory.export()})
    return {'method': method, 'executed': True, 'verified': ok, 'vector': vector,
            'saved': ok and save is not None, 'replayed': stored is not None}


def replay(record, data, **kwargs):
    if (not isinstance(record, dict) or set(record) != {'workflow', 'memory'}
            or not isinstance(record['memory'], dict)):
        raise ValueError('Invalid saved method')
    return run(record['workflow'], data, stored=record['memory'], **kwargs)
