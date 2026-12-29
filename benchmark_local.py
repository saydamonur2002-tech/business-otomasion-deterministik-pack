"""Run separately for each workload in a fresh process."""
import json
import sys
import time
import resource
from pathlib import Path
from cloud_automation import coordinator as c, workflow as w
from cloud_automation.anti_jepa import expected


def sample_usage():
    r = resource.getrusage(resource.RUSAGE_SELF)
    child = resource.getrusage(resource.RUSAGE_CHILDREN)
    io = dict(line.split(': ') for line in Path('/proc/self/io').read_text().splitlines())
    return [sum(x.ru_utime+x.ru_stime for x in (r,child)),int(io['read_bytes']),int(io['write_bytes'])]


def run(local,parallel):
    if local:
        from cloud_automation.local_exposure import LocalCatalog, MEMORY, sample, verify, batches
        tasks = LocalCatalog()
        memory = w.Memory(tasks,json.loads(MEMORY.read_bytes()))
        goals = sorted(tasks.bindings)
        cases = 4
    else:
        tasks = c.catalog_index()
        memory = w.Memory(tasks,json.loads(w.DEFAULT_MEMORY.read_bytes()))
        goals = ['data.12','economics.03']
        cases = 500
    ref = c.read_reference(c.DEFAULT_REFERENCE)
    count = correct = 0
    before = sample_usage()
    start = time.perf_counter()
    for i in range(cases):
        if local:
            ref = sample(i+7,tasks)
        result = [row for batch in (batches(tasks) if local else [goals])
                  for row in memory.run(batch,ref,parallel)['vector']]
        count += len(result)
        if local:
            correct += sum(verify(x['part'],x['output'],ref,tasks) for x in result)
        else:
            correct += len(result) if result==expected(ref,goals) else 0
    wall = time.perf_counter()-start
    cpu,read,write = [a-b for a,b in zip(sample_usage(),before)]
    print(json.dumps(dict(local=local,parallel=parallel,cases=cases,outputs=count,correct=correct,
            accuracy=correct*100/count,wall_s=wall,cpu_s=cpu,cpu_pct=cpu*100/wall,
            peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            child_peak_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
            read_bytes=read,write_bytes=write)))


if __name__=='__main__':
    run(sys.argv[1]=='local',sys.argv[2]=='parallel')
