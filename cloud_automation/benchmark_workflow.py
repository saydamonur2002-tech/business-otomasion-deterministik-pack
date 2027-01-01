"""Local benchmark of the same four real pilot bindings, old direct vs new workflow."""
import argparse
import json
import platform
import resource
import statistics
import time
from pathlib import Path

from . import coordinator as c
from .anti_jepa import synthetic, expected
from .workflow import DEFAULT_MEMORY, Memory
from otomasyon_betigi import calistir

GOALS = ['data.12','economics.03']


def run(mode, count):
    tasks = c.catalog_index()
    start = time.perf_counter_ns()
    memory = Memory(tasks, json.loads(DEFAULT_MEMORY.read_text())) if mode == 'serial' else None
    if mode == 'entry':
        calistir({'task_ids': GOALS})
    load_ns = time.perf_counter_ns()-start
    samples = []
    cpu_samples = []
    for index in range(count):
        reference = synthetic(2000+index)
        oracle = expected(reference,GOALS)
        world = time.perf_counter_ns()
        cpu = time.process_time_ns()
        if mode == 'old':
            result = c.data_pipeline(reference,tasks)
        elif mode == 'serial':
            result = memory.run(GOALS,reference,parallel=False)['vector']
        else:
            result = calistir({'task_ids':GOALS,'reference':reference})['result']['vector']
        cpu_samples.append(time.process_time_ns()-cpu)
        samples.append(time.perf_counter_ns()-world)
        if (result != oracle[2]['output'] if mode == 'old' else result != oracle):
            raise RuntimeError('WRONG_OUTPUT')
    return {'mode':mode,'jobs':count,'correct':count,'parts_executed':count*4,
            'wall_ns':sum(samples),'process_cpu_ns':sum(cpu_samples),
            'wall_mean_us':round(statistics.mean(samples)/1000,3),
            'cpu_mean_us':round(statistics.mean(cpu_samples)/1000,3),
            'wall_median_us':round(statistics.median(samples)/1000,3),
            'wall_p95_us':round(sorted(samples)[(count*95+99)//100-1]/1000,3),
            'peak_rss_bytes_linux':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
            'initialization_ns':load_ns,'python':platform.python_version(),
            'system':platform.system(),'external_data_reads':0}


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=['old','serial','entry'],required=True)
    p.add_argument('--count',type=int,default=1000)
    a=p.parse_args()
    if not 1<=a.count<=1000000:
        p.error('count outside limits')
    print(json.dumps(run(a.mode,a.count),sort_keys=True))
