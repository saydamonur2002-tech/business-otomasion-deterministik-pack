"""Explicit, repeatable pairing audit. Planning never runs host operations."""
import itertools
import json

from . import contracts, flows
from .local import LocalCatalog


def pair(a, b, shared):
    return {'version': 1, 'input': 'reference' if shared else 'pairs', 'steps': [
        {'id': 'a', 'task_id': a, 'from': 'input'},
        {'id': 'b', 'task_id': b, 'from': 'input' if shared else 'a'}]}


def main():
    local = sorted(LocalCatalog().bindings)
    planned = 0
    for a, b in itertools.combinations(local, 2):
        result = flows.plan(pair(a, b, True))
        if result['executed'] or result['method']['layers'] != [['a', 'b']]:
            raise RuntimeError((a, b))
        planned += 1
    executed = rejected = 0
    for a, b in itertools.product(contracts.PAIR_TASKS, repeat=2):
        spec = pair(a, b, False)
        if contracts.PAIR_TASKS[a] != 'pairs':
            try:
                flows.plan(spec)
            except ValueError as error:
                if 'incompatible input' not in str(error):
                    raise
                rejected += 1
                continue
            raise RuntimeError(f'Invalid edge accepted: {a} -> {b}')
        result = flows.run(spec, [[75, 300], [10, 129], [50, 249]])
        if not result['verified']:
            raise RuntimeError(result)
        executed += 1
    print(json.dumps({'shared_reference_planned_only': planned,
                      'ordered_pair_edges_executed': executed,
                      'invalid_edges_rejected': rejected}))


if __name__ == '__main__':
    main()
