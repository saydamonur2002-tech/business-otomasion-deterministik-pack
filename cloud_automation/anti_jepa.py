"""Synthetic exposure to known read-only automation methods; no rewards or penalties."""
import argparse
import itertools
import json
import resource
import time
from pathlib import Path

from . import coordinator as c
from .workflow import DEPENDENCIES, DEFAULT_MEMORY, Memory, define, execute, canonical


def synthetic(seed):
    """Entirely invented 11-point micro inputs; never loads the public or live data."""
    rows = [{'target_pct': i*10, 'actual_pct_tenths': i*100,
             'ssj_ops_s': i*(100000+seed*700)+i*i*(1+seed%13)*113, 'power_w': 20+seed+i*(seed%9+1)}
            for i in range(11)]
    overall = round(sum(r['ssj_ops_s'] for r in rows)/sum(r['power_w'] for r in rows))
    # Distinct permutations and nonlinear curves; the input has no real-world records.
    shift = seed % 11
    rows = rows[shift:] + rows[:shift]
    if seed % 2:
        rows.reverse()
    return {'schema_version': '1.0.0', 'source': 'synthetic', 'test_date': 'synthetic',
            'publication_date': 'synthetic', 'measurements': rows,
            'server': {'model': 'synthetic', 'cpu': 'synthetic', 'nodes': 1,
                       'physical_cores': 4, 'hardware_threads': 8, 'memory_reported_gb': 8,
                       'disk_reported_gb': 64, 'network_reported_mbit_s': 1000,
                       'os': 'synthetic', 'benchmark': 'SPECpower_ssj2008',
                       'overall_ssj_ops_per_watt': overall}}


def ratio(n, d, digits):
    """Independent integer half-even oracle (not the target Decimal helper)."""
    if d == 0:
        return None
    q, r = divmod(n*10**digits, d)
    q += int(2*r > d or (2*r == d and q % 2))
    whole, fraction = divmod(q, 10**digits)
    return f'{whole}.{fraction:0{digits}d}'


def expected(reference, goals):
    rows = sorted(reference['measurements'], key=lambda r:r['target_pct'])
    energy = [{'target_pct': r['target_pct'], 'joules_per_60s': 60*r['power_w']} for r in rows]
    peak = rows[-1]
    report = [{**r, 'percent_of_measured_max_throughput': ratio(100*r['ssj_ops_s'],peak['ssj_ops_s'],4),
               'percent_of_measured_max_power': ratio(100*r['power_w'],peak['power_w'],4),
               'joules_per_ssj_op': ratio(r['power_w'],r['ssj_ops_s'],9),
               'joules_per_60s': 60*r['power_w']} for r in rows]
    needed = set(goals)
    if needed & {'data.12','economics.03'}:
        needed.add('database.03')
    if 'database.03' in needed:
        needed.add('data.05')
    return [{'part': k,'output': v} for k,v in [('data.05',rows),('database.03',rows),
             ('data.12',report),('economics.03',energy)] if k in needed]


def expose():
    tasks = c.catalog_index()
    memory = Memory(tasks)
    train_total = hold_total = parts_total = 0
    start = time.perf_counter_ns()
    cpu = time.process_time_ns()
    for size in range(1, len(DEPENDENCIES)+1):
        for goals in itertools.combinations(sorted(DEPENDENCIES), size):
            method = define(list(goals), tasks)
            index = len(memory.methods)
            for i in range(24):
                reference = synthetic(10+index*24+i)
                if i == 16:
                    memory._remember(method)
                actual = (execute(method, reference, tasks) if i < 16 else
                          memory.run(list(goals), reference)['vector'])
                parts_total += len(actual)
                if actual != expected(reference, goals):
                    raise RuntimeError('Incorrect output; method not accepted')
                if i < 16:
                    train_total += 1
                else:
                    hold_total += 1
    return memory, {'training_inputs': train_total, 'held_out_inputs':hold_total,
            'correct':train_total+hold_total,'output_accuracy_percent':100,
            'parts_executed':parts_total,'verified_methods':len(memory.methods),'wall_ns':time.perf_counter_ns()-start,
            'process_cpu_ns':time.process_time_ns()-cpu,
            'peak_rss_bytes_linux':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
            'external_data_reads':0,'reward_or_penalty':False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--memory-out', type=Path, required=True)
    a = p.parse_args()
    memory, report = expose()
    a.memory_out.write_text(json.dumps(memory.export(), indent=2, sort_keys=True)+'\n')
    print(canonical(report))


if __name__ == '__main__':
    main()
