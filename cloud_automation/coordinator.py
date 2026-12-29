"""General catalog routing and a bounded, read-only public-data pilot.

Unknown tasks are not executed. External cloud integration and real production
credentials must be added separately; no live cloud operation is implemented.
"""
import argparse
import hashlib
import json
import math
import resource
import statistics
import time
from pathlib import Path
from .data_automation import read_reference, validate, sql_rows
from .capacity import reference_curve, plan, ratio_str
from .standard_adapter import run_public_delivery, PRIVATE_STANDARD_SHA256

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REFERENCE = ROOT/'cloud_automation/reference_server.json'
DEFAULT_CATALOG = ROOT/'catalogs/cloud-automation-triplets.json'


def catalog_index(path=DEFAULT_CATALOG):
    cat = json.loads(Path(path).read_text())
    groups = cat['groups']; tasks = {}; references = []
    if len(groups)!=36 or len({g['group_id'] for g in groups})!=36:
        raise ValueError('invalid group count')
    for g in groups:
        if len(g['members'])!=3:
            raise ValueError('not a triplet')
        for m in g['members']:
            i=m['task_id']
            if m['role']=='primary':
                if i in tasks:
                    raise ValueError('duplicate primary')
                tasks[i]=g['group_id']
            elif m['role']=='reference':
                references.append(i)
            else:
                raise ValueError('unknown member role')
    if len(tasks)!=106 or len(references)!=2 or not all(i in tasks for i in references):
        raise ValueError('catalog coverage')
    return tasks


def route(task_id, tasks):
    if task_id not in tasks:
        return {'status':'UNKNOWN_TASK', 'executed':False}
    # Only operations whose precise pilot contract is implemented are bound.
    routes={'data.05':'validate_reference', 'database.03':'query_reference_sqlite',
            'data.12':'render_reference_report', 'economics.03':'reference_energy_calculation'}
    routes.update(getattr(tasks, 'bindings', {}))
    return {'task_id':task_id,'group_id':tasks[task_id], 'status':'PILOT_BINDING' if task_id in routes else 'BLOCKED_NO_EXECUTOR',
            'binding':routes.get(task_id), 'executed':False}


def dispatch(task_id, tasks, reference, rows=None):
    """Explicit allow-list routing; no arbitrary command, no auto-selected side effects."""
    info=route(task_id,tasks)
    if info['status']!='PILOT_BINDING':
        return info
    if task_id in getattr(tasks, 'bindings', {}):
        return dict(info, executed=True, result=tasks.perform(task_id, reference))
    if task_id=='data.05':
        result=validate(reference)
    elif task_id=='database.03':
        result=sql_rows(reference)
    elif task_id=='economics.03':
        if rows is None:
            raise ValueError('validated query rows required')
        result=[{'target_pct':r['target_pct'],'joules_per_60s':r['power_w']*60} for r in rows]
    elif task_id=='data.12':
        if rows is None:
            raise ValueError('validated query rows required')
        result=reference_curve(rows)
    else:
        raise RuntimeError('unbound route')
    return dict(info,executed=True,result=result)


def data_pipeline(reference,tasks):
    expected_rows=dispatch('data.05',tasks,reference)['result']
    rows=dispatch('database.03',tasks,reference)['result']
    energy=dispatch('economics.03',tasks,reference,rows)['result']
    curve=dispatch('data.12',tasks,reference,rows)['result']
    if rows!=expected_rows or len(curve)!=11 or curve[-1]['percent_of_measured_max_throughput']!='100.0000' or energy!=[{k:r[k] for k in ('target_pct','joules_per_60s')} for r in curve]:
        raise RuntimeError('data pipeline cross-check failed')
    return curve


def run(reference_path=DEFAULT_REFERENCE,catalog_path=DEFAULT_CATALOG,loops=1000,public_delivery=None,python='python3.13',repeats=1,diagnostic_archive=None):
    if type(loops) is not int or not 1<=loops<=100000 or type(repeats) is not int or not 1<=repeats<=10:
        raise ValueError('bounded test loop count')
    reference=read_reference(reference_path); rows=validate(reference); tasks=catalog_index(catalog_path)
    expected=data_pipeline(reference,tasks)
    samples=[]; cpu_start=time.process_time_ns(); wall_start=time.perf_counter_ns()
    for _ in range(loops):
        started=time.perf_counter_ns()
        result=data_pipeline(reference,tasks)
        if result!=expected:
            raise RuntimeError('deterministic replay mismatch')
        samples.append(time.perf_counter_ns()-started)
    cpu_ns=time.process_time_ns()-cpu_start; wall_ns=time.perf_counter_ns()-wall_start
    # Measured only on this local process; physical-server capacity ratio is conditional, not a benchmark of it.
    cpu_ms_s=math.ceil(cpu_ns*1000/wall_ns)
    rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024 # Linux
    stats={'loops':loops,'data_rows_per_loop':len(rows),'correct_loops':loops,
           'total_wall_ns':wall_ns,'total_process_cpu_ns':cpu_ns,'local_pipeline_runs_per_s':ratio_str(loops*10**9,wall_ns,3),
           'local_cpu_ms_per_pipeline':ratio_str(cpu_ns,loops*10**6,6),
           'local_median_wall_ms':ratio_str(int(statistics.median(samples)),10**6,6),
           'local_p95_wall_ms':ratio_str(sorted(samples)[math.ceil(.95*loops)-1],10**6,6),
           'local_process_peak_rss_bytes':rss_bytes, 'local_measurement_only':True}
    resources=plan(reference['server'], {'cpu_core_ms_s':cpu_ms_s,'memory_bytes':rss_bytes})
    routing=[route(i,tasks) for i in sorted(tasks)]
    standard=run_public_delivery(public_delivery, rows, python, repeats, diagnostic_archive) if public_delivery else {'status':'NOT_RUN','variant':'PUBLIC_B_DELIVERY_NOT_PRIVATE_STANDARD'}
    return {'reference':{'source':reference['source'],'test_date':reference['test_date'],'publication_date':reference['publication_date'],'server':reference['server'],
                         'source_snapshot_sha256':hashlib.sha256(Path(reference_path).read_bytes()).hexdigest()},
            'benchmark_curve':expected,'local_data_pipeline':stats,'conditional_nominal_resource_ratio':resources,
            'catalog':{'groups':36,'unique_tasks':len(tasks),'pilot_bindings':sum(r['status']=='PILOT_BINDING' for r in routing),'unimplemented':sum(r['status']=='BLOCKED_NO_EXECUTOR' for r in routing),'routing':routing},
            'public_B_validation':standard,
            'private_621_standard':{'status':'BLOCKED_MISSING_EXACT_PACKAGE','required_sha256':PRIVATE_STANDARD_SHA256},
            'live_cloud_actions':0,'production_tested':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference',type=Path,default=DEFAULT_REFERENCE)
    parser.add_argument('--catalog',type=Path,default=DEFAULT_CATALOG)
    parser.add_argument('--loops',type=int,default=1000)
    parser.add_argument('--public-delivery',type=Path)
    parser.add_argument('--python',default='python3.13')
    parser.add_argument('--repeats',type=int,default=1)
    parser.add_argument('--diagnostic-archive',type=Path,help='Opt-in diagnostic using exact pinned public archive; never production admission')
    parser.add_argument('--out',type=Path)
    a=parser.parse_args()
    result=run(a.reference,a.catalog,a.loops,a.public_delivery,a.python,a.repeats,a.diagnostic_archive)
    rendered=json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n'
    if a.out:
        a.out.write_text(rendered,encoding='utf-8')
    else:
        print(rendered,end='')
    return 1 if result['public_B_validation']['status'] in ('FAIL','BLOCKED_MANIFEST_INTEGRITY') else 0

if __name__=='__main__':
    raise SystemExit(main())
