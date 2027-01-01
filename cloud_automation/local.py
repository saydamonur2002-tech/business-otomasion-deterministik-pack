"""Local profile. Catalog ownership and V1/V2/V3 remain in the pilot."""
import json
import tempfile
from pathlib import Path
from . import coordinator as c, workflow as w, local_ops as ops

MEMORY = Path(__file__).with_name('local_methods.json')
BLOCKED = {}
DOMAINS = {
    'compute': (ops.compute,range(1,10)),
    'storage': (ops.storage,range(1,10)),
    'database': (ops.database,[1,2,4,5,6,7,8,9]),
    'data': (ops.data,[1,2,3,4,6,7,8,9,10,11]),
    'integration': (ops.integration,range(1,12)),
    'continuity': (ops.continuity,range(1,8)),
    'economics': (ops.economics,[1,2,4,5,6,7,8]),
    'security': (ops.security,range(1,11)),
    'deployment': (ops.deployment,range(1,12)),
    'monitoring': (ops.monitoring,range(1,11)),
    'network': (ops.network,range(1,11)),
}


class LocalCatalog(dict):
    def __init__(self):
        super().__init__(c.catalog_index())
        self.bindings = {f'{domain}.{i:02}':f'local.{domain}.{i:02}'
                         for domain,(_,ids) in DOMAINS.items() for i in ids}
        self.recipes = {**w.DEPENDENCIES, **dict.fromkeys(self.bindings,())}
        ops.check(set(self.recipes) == set(self)-set(BLOCKED))
        self.extension_hash = w.digest([ops.sha(Path(m.__file__).read_bytes()) for m in (ops, __import__('sys').modules[__name__])])

        self.extension_hash = w.digest([self.extension_hash]+[
            ops.sha(Path(__file__).with_name(name).read_bytes())
            for name in ('hardware.py','function_entry.py')])

    def perform(self, task, ref):
        domain, number = task.split('.')
        rows = c.validate(ref)
        b = w.canonical(ref['measurements']).encode()
        if len(b)>4096 or any(max(r.values()) >= 2**63 for r in rows):
            raise ValueError('local input limit')
        values = [(r['target_pct'],r['power_w']) for r in rows]
        if task in ('economics.02','economics.05','economics.06'):
            values = (self.rate,self.budget)
        with tempfile.TemporaryDirectory() as directory:
            return DOMAINS[domain][0](int(number),Path(directory),b,values)


def local_request(payload):
    if set(payload)-{'profile','task_ids','reference','rate','budget'}:
        raise ValueError('unexpected fields')
    tasks = LocalCatalog()
    goals = payload['task_ids']
    w.normalize_goals(goals,tasks)
    if len(goals)==102 and set(goals)==set(tasks.bindings):
        results = [local_request(dict(payload,task_ids=batch)) for batch in batches(tasks)]
        return {'executed':'reference' in payload,'batches':results}
    if set(goals) <= set(w.DEPENDENCIES):
        return w.request({k:v for k,v in payload.items() if k!='profile'})
    memory = w.Memory(tasks,json.loads(MEMORY.read_bytes()))
    if 'reference' not in payload:
        return {'executed':False,'method':memory.describe(goals)}
    if set(goals) & {'economics.02','economics.05','economics.06'}:
        tasks.rate,tasks.budget = payload.get('rate'),payload.get('budget')
        if not all(type(x) is int and 0 <= x < 2**63 for x in (tasks.rate,tasks.budget)):
            raise ValueError('rate and budget required in micro-units')
    return dict(memory.run(goals,payload['reference']),executed=True)


def batches(tasks):
    # Retain the previously verified 99-task group and the 100-node limit.
    additions = ['compute.04','compute.05','security.09']
    return [sorted(set(tasks.bindings)-set(additions)), additions]
