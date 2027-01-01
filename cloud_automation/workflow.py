"""Explicit automation workflow. No matcher, language model, factory or external data."""
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

from . import coordinator as c
from .skills.rule_forward_chain import perform as forward_chain
from .skills.workflow_topological_order import perform as topological_order

DEPENDENCIES = {
    'data.05': (),
    'database.03': ('data.05',),
    'data.12': ('database.03',),
    'economics.03': ('database.03',),
}
DEFAULT_MEMORY = Path(__file__).with_name('verified_methods.json')
# Reuse the two workers for independent ready parts; no per-job thread creation.
_POOL = ThreadPoolExecutor(max_workers=2)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def source_fingerprint():
    root = Path(__file__).parent
    paths = ('workflow.py', 'anti_jepa.py', 'coordinator.py', 'data_automation.py', 'capacity.py',
             'skills/rule_forward_chain.py', 'skills/workflow_topological_order.py')
    return digest({name: hashlib.sha256((root/name).read_bytes()).hexdigest() for name in (*paths, '../catalogs/cloud-automation-triplets.json')})


def normalize_goals(goals, tasks):
    if not isinstance(goals, list) or not 1 <= len(goals) <= len(tasks) or not all(isinstance(g, str) for g in goals):
        raise ValueError('Explicit task_ids list required')
    if len(set(goals)) != len(goals):
        raise ValueError('Duplicate task ID')
    for g in goals:
        route = c.route(g, tasks)
        if route['status'] != 'PILOT_BINDING' or g not in getattr(tasks, 'recipes', DEPENDENCIES):
            raise ValueError(route['status'] if route['status'] != 'PILOT_BINDING' else 'BLOCKED_NO_RECIPE')
    return sorted(goals)


def define(goals, tasks):
    """V1: expand explicit task definitions; V2: order causal dependencies."""
    goals = normalize_goals(goals, tasks)
    recipes = getattr(tasks, 'recipes', DEPENDENCIES)
    rules = [{'if': [node], 'then': dep} for node, deps in recipes.items() for dep in deps]
    nodes = forward_chain({'facts': goals, 'rules': rules})['facts']
    edges = [[dep, node] for node in nodes for dep in recipes[node]]
    order = topological_order({'nodes': nodes, 'edges': edges})['order']
    depth = {}
    for node in order:
        depth[node] = max((depth[d] + 1 for d in recipes[node]), default=0)
    layers = [[n for n in order if depth[n] == i] for i in range(max(depth.values()) + 1)]
    return {'goals': goals, 'order': order, 'layers': layers,
            'dependencies': {n: list(recipes[n]) for n in order},
            'bindings': {n: c.route(n, tasks)['binding'] for n in order}}


def execute(method, reference, tasks, parallel=True):
    """V3: execute the existing coordinator's bindings, combine results in V2 order."""
    results = {}

    def run(node):
        deps = method['dependencies'][node]
        rows = results['database.03'] if 'database.03' in deps else None
        out = c.dispatch(node, tasks, reference, rows)
        if not out.get('executed') or out.get('binding') != method['bindings'][node]:
            raise RuntimeError('Existing coordinator did not execute binding')
        return out['result']

    for layer in method['layers']:
        if parallel and len(layer) > 1:
            values = list(_POOL.map(run, layer))
        else:
            values = [run(node) for node in layer]
        results.update(zip(layer, values))
    # Preserve the existing pilot's inexpensive result consistency checks.
    if 'database.03' in results and results['database.03'] != results['data.05']:
        raise RuntimeError('data pipeline cross-check failed')
    if 'data.12' in results:
        curve = results['data.12']
        if len(curve) != 11 or curve[-1]['percent_of_measured_max_throughput'] != '100.0000':
            raise RuntimeError('report cross-check failed')
        if 'economics.03' in results and results['economics.03'] != [
                {k:r[k] for k in ('target_pct','joules_per_60s')} for r in curve]:
            raise RuntimeError('energy cross-check failed')
    return [{'part': n, 'output': results[n]} for n in method['order']]


class Memory:
    """Only trusted, independently verified method definitions are retained."""
    def __init__(self, tasks, records=None):
        self.tasks = tasks
        self.fingerprint = source_fingerprint()
        if hasattr(tasks, 'extension_hash'):
            self.fingerprint = digest([self.fingerprint, tasks.extension_hash])
        self.methods = {}
        if records is not None:
            if not isinstance(records, dict) or set(records) != {'schema_version', 'source_sha256', 'methods'}:
                raise ValueError('Invalid method memory')
            if records['source_sha256'] != self.fingerprint or records['schema_version'] != 1:
                raise ValueError('Method memory requires exposure against current code')
            if not isinstance(records['methods'], list):
                raise ValueError('Invalid methods')
            for method in records['methods']:
                if not isinstance(method, dict) or method != define(method.get('goals'), tasks):
                    raise ValueError('Untrusted method definition')
                self._remember(method)

    def _remember(self, method):
        self.methods[tuple(method['goals'])] = json.loads(canonical(method))

    def export(self):
        return {'schema_version': 1, 'source_sha256': self.fingerprint,
                'methods': [self.methods[k] for k in sorted(self.methods)]}

    def describe(self, goals):
        key = tuple(normalize_goals(goals, self.tasks))
        stored = self.methods.get(key)
        if stored is None:
            raise ValueError('BLOCKED_UNEXPOSED_METHOD')
        return json.loads(canonical(stored))

    def run(self, goals, reference, parallel=True):
        method = self.describe(goals)
        return {'method': method, 'vector': execute(method, reference, self.tasks, parallel)}


@lru_cache(maxsize=1)
def _load_memory(raw):
    # Cache only immutable method definitions for the current process, never input data.
    return Memory(c.catalog_index(), json.loads(raw))


def request(payload, memory_path=DEFAULT_MEMORY):
    if isinstance(payload, dict) and payload.get('profile') == 'local':
        from .local import local_request
        return local_request(payload)
    if not isinstance(payload, dict) or set(payload) not in ({'task_ids'}, {'task_ids', 'reference'}):
        raise ValueError('Only task_ids and optional reference accepted')
    memory = _load_memory(Path(memory_path).read_bytes())
    if 'reference' not in payload:
        return {'method': memory.describe(payload['task_ids']), 'executed': False}
    return dict(memory.run(payload['task_ids'], payload['reference']), executed=True)
