"""Test-only, isolated Temporal workload with unmodified B planner and reference computations."""
import argparse, asyncio, concurrent.futures as cf, collections, hashlib, importlib.util, itertools, json, math, os, random, re, statistics, sys, time
from pathlib import Path
import disjoint_load as H

ROOT=None
CASES=None
RECIPES=None
MATCHER=None
SCHEMA=None
POOL=None
SINGLE_CASES=['metin_araclari-direct-0000','metin_araclari-direct-0004','metin_araclari-direct-0005','metin_araclari-deep-0014','mantik-direct-0019','mantik-direct-0089','uzay-direct-0154','uzay-direct-0157','uzay-deep-0202']
SIGMA=5.670374419e-8

def init(root_path,cases):
    global ROOT,CASES,RECIPES,MATCHER,SCHEMA
    ROOT=Path(root_path);CASES=cases; RECIPES=[next(c for c in cases if c['name']==x) for x in SINGLE_CASES]
    spec=importlib.util.spec_from_file_location('bmatcher',ROOT/'tool/main.py')
    MATCHER=importlib.util.module_from_spec(spec);spec.loader.exec_module(MATCHER)
    SCHEMA=json.loads((ROOT/'schema/input.schema.json').read_text())

def pick(i):
    if i%4==0:return CASES[(i//4)%len(CASES)],False
    return RECIPES[(i-i//4-1)%len(RECIPES)],True

def compute_inputs(case,i):
    name=case['name']; r=random.Random(902148+i); words=[f'w{r.randrange(10000):04}' for _ in range(5+i%10)]
    if name.endswith('0000') or name.endswith('0014'):
        raw=' \t '.join(words)
        return {'x0':raw}, words if name.endswith('0000') else sorted(words)
    if name.endswith('0004'):return {'x0':words},sorted(words)
    if name.endswith('0005'):return {'x0':words},' '.join(words)
    if name.endswith('0019'):
        a=f'P{i}';b=f'Q{i}'; is_true=i%2==0
        return {'x0':f'{a} | ~{a}' if is_true else f'{a} & {b}'}, is_true
    if name.endswith('0089'):
        n=4+i%5
        a=[[int(r.random()<.28) if j!=k else 0 for k in range(n)] for j in range(n)]
        expected=[]
        for s in range(n):
            reached={s};front=[s]
            while front:
                j=front.pop()
                for k in range(n):
                    if a[j][k] and k not in reached:reached.add(k);front.append(k)
            expected.append([int(k in reached) for k in range(n)])
        return {'x0':a},expected
    if name.endswith('0154'):
        radius=1e6+i%9000000; gravity=1+(i%100)/10; bar=.1+(i%50)/10
        return {'x0':radius,'x1':gravity,'x2':bar},(bar*100000/gravity)*4*math.pi*radius*radius
    if name.endswith('0157'):
        s=280+i%1800; albedo=(i%41)/100
        return {'x0':s,'x1':albedo},math.sqrt(math.sqrt(s*(1-albedo)/(4*SIGMA)))
    if name.endswith('0202'):
        s=350+i%1400; albedo=(i%41)/100;target=230+i%100
        return {'x0':s,'x1':albedo,'x2':target},SIGMA*target**4-s*(1-albedo)/4
    raise ValueError(name)

def reference_tool(name,g):
    if name=='metin-ayir':return {'kelimeler':re.findall(r'\S+',g['metin'])}
    if name=='liste-sirala':
        # independent insertion sort rather than oracle sorted().
        result=[]
        for x in g['liste']:
            p=0
            while p<len(result) and result[p]<=x:p+=1
            result.insert(p,x)
        return {'sirali':result}
    if name=='liste-birlestir':return {'metin':' '.join(g['liste'])}
    if name=='totoloji-denetimi':
        first,op,second=g['ifade'].split()
        names=sorted({first.lstrip('~'),second.lstrip('~')})
        values=[]
        for bits in itertools.product([False,True],repeat=len(names)):
            env=dict(zip(names,bits))
            def v(t):return not env[t[1:]] if t.startswith('~') else env[t]
            values.append(v(first) or v(second) if op=='|' else v(first) and v(second))
        return {'totoloji':all(values)}
    if name=='gecisli-kapanis':
        a=[v[:] for v in g['matris']];n=len(a)
        for i in range(n):a[i][i]=1
        for k in range(n):
            for i in range(n):
                for j in range(n):a[i][j]=int(a[i][j] or (a[i][k] and a[k][j]))
        return {'kapanis':a}
    if name=='atmosfer-kutlesi':return {'kutle_kg':4*math.pi*g['R_m']**2*(g['p_bar']*100000)/g['g_ms2']}
    if name=='denge-sicakligi':return {'T_K':((1-g['albedo'])*g['S_Wm2']/(4*SIGMA))**.25}
    if name=='isinim-farki':return {'zorlama_Wm2':SIGMA*(g['T_hedef_K']**4-g['T_K']**4)}
    raise ValueError('reference executor does not provide '+name)

def eval_plan(node,data):
    if 'baslangic' in node:return data[node['baslangic']]
    a=node['adim'];g={k:eval_plan(x,data) for k,x in a['girdiler'].items()}
    return reference_tool(a['paket'],g)[a['cikti_alani']]

def execute(i):
    t=time.perf_counter_ns();c,actual=pick(i);q=c['query']
    try:
        raw=H.canon(q).encode()
        if len(raw)>65536 or not MATCHER.uygun(SCHEMA,q):raise ValueError('input schema')
        plan=MATCHER.aday_zincirleri_listele(q)
        encoded=MATCHER.jcs({'ok':True,'result':plan}).encode()+b'\n'
        if len(encoded)>65536 or plan!=c['expected'] or plan['kesildi']:raise ValueError('plan or oracle mismatch')
        if actual:
            if len(plan['adaylar'])!=1:raise ValueError('ambiguous reference job')
            data,expect=compute_inputs(c,i)
            value=eval_plan(plan['adaylar'][0]['plan'],data)
            ok=math.isclose(value,expect,rel_tol=1e-10,abs_tol=1e-9) if isinstance(expect,float) else value==expect
            if not ok:raise ValueError('output oracle mismatch')
            out={'digest':hashlib.sha256(H.canon([plan,value]).encode()).hexdigest(),'kind':'calculation'}
        else:
            out={'digest':hashlib.sha256(encoded).hexdigest(),'kind':'planning'}
        ms=(time.perf_counter_ns()-t)/1e6
        if ms>10000:raise ValueError('B 10s deadline exceeded')
        return {'i':i,'domain':q['uygulama'],'ok':True,'ms':ms,'candidate_count':len(plan['adaylar']),**out}
    except Exception as e:return {'i':i,'domain':q['uygulama'],'ok':False,'ms':(time.perf_counter_ns()-t)/1e6,'kind':'calculation' if actual else 'planning','error':repr(e)[:300]}

def summary(label,results,elapsed,**extra):
    counts={}
    for g in sorted({r['domain'] for r in results}):
        group=[r for r in results if r['domain']==g]
        counts[g]={'jobs':len(group),'correct':sum(r['ok'] for r in group)}
    ordered=sorted(results,key=lambda r:r['i'])
    hashval=hashlib.sha256(H.canon([[r['i'],r.get('digest','ERROR')] for r in ordered]).encode()).hexdigest()
    lat=[r['latency_ms'] for r in results if 'latency_ms' in r]
    ms=[r['ms'] for r in results if 'ms' in r]
    result={'label':label,'jobs':len(results),'correct':sum(r['ok'] for r in results),'elapsed_s':round(elapsed,3),'jobs_per_s':round(len(results)/elapsed,2),'correct_per_s':round(sum(r['ok'] for r in results)/elapsed,2),'calc_jobs':sum(r['kind']=='calculation' for r in results),'plan_jobs':sum(r['kind']=='planning' for r in results),'domains':counts,'hash':hashval,'p50_activity_ms':round(statistics.median(ms),3) if ms else None,'p95_end_to_end_ms':round(H.percentile(lat,.95),3) if lat else None,**extra}
    print('CAPACITY_RESULT',H.canon(result),flush=True)
    errs=[r for r in results if not r['ok']]
    if errs:print('CAPACITY_ERRORS',H.canon(errs[:5]),flush=True)
    return result

async def temporal_stages(pool):
    from temporalio.client import Client
    from temporalio.worker import Worker
    from temporalio import activity
    from temporal_flow import AutomationWorkflow
    import contextlib
    from datetime import timedelta

    @activity.defn(name='compute_task')
    async def compute_task(i:int)->dict:
        return await asyncio.get_running_loop().run_in_executor(pool,execute,i)
    client=None
    for n in range(60):
        try:
            client=await Client.connect('127.0.0.1:7233')
            break
        except Exception:
            await asyncio.sleep(1)
    if client is None:raise RuntimeError('Temporal service did not start')
    queues=['metin_araclari','mantik','uzay','tablo_araclari']
    async with contextlib.AsyncExitStack() as stack:
        for q in queues:
            await stack.enter_async_context(Worker(client,task_queue='bench-'+q,workflows=[AutomationWorkflow],activities=[compute_task],max_concurrent_activities=64,max_concurrent_workflow_tasks=64))
        async def trial(label,concurrency,seconds):
            start=time.perf_counter();deadline=start+seconds;counter=itertools.count();results=[]
            async def actor():
                while time.perf_counter()<deadline:
                    i=next(counter);c,is_calc=pick(i);group=c['query']['uygulama'];t=time.perf_counter_ns()
                    try:
                        r=await client.execute_workflow(AutomationWorkflow.run,i,id=f'capacity-{label}-{i}',task_queue='bench-'+group,execution_timeout=timedelta(seconds=90))
                        if r['i']!=i or r['domain']!=group:raise ValueError('task identity or queue mismatch')
                    except Exception as e:
                        r={'i':i,'domain':group,'ok':False,'kind':'calculation' if is_calc else 'planning','error':repr(e)[:300]}
                    r['latency_ms']=(time.perf_counter_ns()-t)/1e6
                    results.append(r)
            await asyncio.gather(*(actor() for _ in range(concurrency)))
            return results,summary(label,results,time.perf_counter()-start,concurrency=concurrency,submission_window_s=seconds)
        # Warm-up and bounded capacity ramp. Choose according to measured correct throughput.
        await trial('temporal-warmup',8,5)
        ramp=[]
        for c in [16,64,128]:
            _,s=await trial('temporal-ramp-'+str(c),c,15)
            ramp.append(s)
        best=max(ramp,key=lambda s:s['correct_per_s'])
        print('TEMPORAL_RAMP_BEST',H.canon(best),flush=True)
        return await trial('temporal-sustained',best['concurrency'],60)

async def direct_trial(pool,label,count,concurrency=64):
    counter=itertools.count();results=[];start=time.perf_counter()
    async def actor():
        while True:
            i=next(counter)
            if i>=count:return
            t=time.perf_counter_ns()
            r=await asyncio.get_running_loop().run_in_executor(pool,execute,i)
            r['latency_ms']=(time.perf_counter_ns()-t)/1e6
            results.append(r)
    await asyncio.gather(*(actor() for _ in range(concurrency)))
    return results,summary(label,results,time.perf_counter()-start,concurrency=concurrency)

async def run(args):
    root=args.root.resolve();cases,groups,labels,domains=H.generate(root)
    init(root,cases)
    print('CAPACITY_CORPUS',len(cases),'planning_shapes',len(RECIPES),'calculation_recipes',flush=True)
    # Check every eligible reference recipe and representative varying values.
    for i in range(60):
        r=execute(i);assert r['ok'],r
    if args.dry:
        print('DRY_60_OK');return
    with cf.ProcessPoolExecutor(max_workers=4,initializer=init,initargs=(str(root),cases)) as pool:
        # Spawn all workers before measuring, same pool for both routes.
        await asyncio.gather(*(asyncio.get_running_loop().run_in_executor(pool,execute,i) for i in range(16)))
        temporal,t=await temporal_stages(pool)
        if not temporal:raise RuntimeError('Temporal completed no calls')
        # Stop Temporal workers, same B evaluator and process pool directly.
        same,b=await direct_trial(pool,'B-equivalent',len(temporal))
        td={r['i']:r.get('digest') for r in temporal if r['ok']}
        bd={r['i']:r.get('digest') for r in same if r['ok']}
        mismatches=sum(td[i]!=bd.get(i) for i in td)
        print('EQUIVALENCE_RESULT',H.canon({'temporal_submitted':len(temporal),'temporal_correct':len(td),'B_correct':len(bd),'shared_matching_output':len(td)-mismatches,'digest_mismatch':mismatches,'time_ratio':round(t['elapsed_s']/b['elapsed_s'],2)}),flush=True)
        if mismatches or b['correct']!=b['jobs']:raise RuntimeError('equivalence or B error')
        # Higher direct stress: 10k minimum, or 10x the actual 60s Temporal load, capped
        # at 50k for GitHub runner time. No tasks are skipped or cached.
        target=min(50000,max(10000,len(temporal)*10))
        _,high=await direct_trial(pool,'B-raised-load',target)
        if high['correct']!=target:raise RuntimeError('raised B load errors')
        print('FINAL_TARGET',target,'baseline',len(temporal),'multiplier',round(target/len(temporal),2),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--dry',action='store_true');args=p.parse_args()
    asyncio.run(run(args))
