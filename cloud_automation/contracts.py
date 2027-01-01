"""Typed edges for the local catalog. Reuse existing operations and their checks."""
import json
import tempfile
from pathlib import Path

from . import anti_jepa, coordinator as c, local_exposure, workflow as w
from .local import DOMAINS, LocalCatalog, MEMORY

# Pair operations consume integer (key, value) rows. Other local operations
# need the original reference schema, not a reinterpretation of two columns.
PAIR_TASKS = {
    'data.03': 'lines', 'data.04': 'pairs', 'data.06': 'pairs',
    'data.08': 'labels', 'data.11': 'csv', 'integration.03': 'pairs',
    **{f'database.{i:02d}': 'pairs' for i in (1, 2, 4, 5, 6, 7, 8, 9)},
}
OUTPUT = {
    **PAIR_TASKS, 'data.02': 'pairs', 'data.05': 'measurements',
    'database.03': 'measurements', 'data.12': 'report', 'economics.03': 'energy',
}
PRICE_TASKS = {'economics.02', 'economics.05', 'economics.06'}
MAX_INT = 2**63 - 1


def contract(task):
    inputs = ['reference', 'measurements']
    if task in PAIR_TASKS:
        inputs.append('pairs')
    return {'accepts': inputs, 'returns': OUTPUT.get(task, 'result'),
            'needs_price': task in PRICE_TASKS}


def catalog():
    tasks = LocalCatalog()
    groups = json.loads(c.DEFAULT_CATALOG.read_text(encoding='utf-8'))['groups']
    return [{'task_id': m['task_id'], 'task': m['task'], 'domain': m['domain_id'],
             'group': tasks[m['task_id']], **contract(m['task_id'])}
            for g in groups for m in g['members'] if m['role'] == 'primary']


def pairs(value):
    if not isinstance(value, list) or len(value) > 4096:
        raise ValueError('Expected at most 4096 integer pairs')
    rows = []
    for row in value:
        if (not isinstance(row, (list, tuple)) or len(row) != 2 or
                any(type(v) is not int or not -2**63 <= v <= MAX_INT for v in row)):
            raise ValueError('Expected two signed 64-bit integers per row')
        rows.append(tuple(row))
    return rows


def check_pairs(task, rows, out):
    """Check the actual upstream rows, including empty and unordered inputs."""
    if task.startswith('database.'):
        target = sorted(rows)
    elif task == 'data.03':
        target = list(dict.fromkeys(f'{k},{v}' for k, v in rows))
    elif task == 'data.04':
        target = [(k, v * 1000) for k, v in rows]
    elif task == 'data.06':
        target = [(k, v) for k, v in rows if k >= 50]
    elif task == 'data.08':
        target = {str(k): 'high' if v >= 250 else 'low' for k, v in rows}
    elif task == 'data.11':
        target = ''.join(f'{k},{v}\r\n' for k, v in rows)
    elif task == 'integration.03':
        target = rows
    else:
        raise ValueError('No pair verifier')
    if w.canonical(out) != w.canonical(target):
        raise ValueError('Pair output mismatch')
    if OUTPUT[task] == 'pairs':
        pairs(out)


class Runtime(LocalCatalog):
    """One runtime per run. Inputs are passed explicitly, never via shared state."""
    def __init__(self, steps, price):
        super().__init__()
        local = w.Memory(self, json.loads(MEMORY.read_bytes()))
        for task in {s['task_id'] for s in steps}:
            if task in self.bindings:
                local.describe([task])
            else:
                w.request({'task_ids': [task]})
        if any(s['task_id'] in PRICE_TASKS for s in steps):
            if (not isinstance(price, dict) or set(price) != {'rate', 'budget'} or
                    not all(type(v) is int and 0 <= v <= MAX_INT for v in price.values())):
                raise ValueError('Nonnegative integer rate and budget required')
            self.rate, self.budget = price['rate'], price['budget']
        elif price is not None:
            raise ValueError('Unexpected price')

    def perform(self, task, ref):
        if not isinstance(ref, list):
            return super().perform(task, ref)
        if task not in PAIR_TASKS:
            raise ValueError('No pair adapter')
        domain, number = task.split('.')
        rows = pairs(ref)
        if task.startswith('database.') or task == 'data.08':
            if len({k for k, _ in rows}) != len(rows):
                raise ValueError('Duplicate row key')
        # The schema migration verifies the default unit on a real row.
        if task == 'database.09' and not rows:
            raise ValueError('database.09 requires at least one row to check migration')
        if task == 'database.02' and any(k == -1 for k, _ in rows):
            raise ValueError('Key -1 is reserved by database.02')
        with tempfile.TemporaryDirectory() as directory:
            return DOMAINS[domain][0](int(number), Path(directory), b'', rows)

    def invoke(self, task, binding, kind, value, root):
        if kind == 'measurements':
            value = dict(root, measurements=value)
        if kind == 'pairs':
            value = pairs(value)
        elif task in w.DEPENDENCIES:
            # Use the verified pilot with the supplied measurements. This also
            # runs its fixed prerequisites and its existing consistency checks.
            target = anti_jepa.expected(value, [task])
            result = w.request({'task_ids': [task], 'reference': value})
            if (not result['executed'] or result['method']['bindings'][task] != binding
                    or w.canonical(result['vector']) != w.canonical(target)):
                raise ValueError('Pilot output mismatch')
            return next(r['output'] for r in result['vector'] if r['part'] == task)
        result = c.dispatch(task, self, value)
        if not result.get('executed') or result.get('binding') != binding:
            raise RuntimeError('Coordinator binding mismatch')
        out = result['result']
        if kind == 'pairs':
            check_pairs(task, value, out)
        elif not local_exposure.verify(task, out, value, self):
            raise ValueError('Local output mismatch')
        return out
