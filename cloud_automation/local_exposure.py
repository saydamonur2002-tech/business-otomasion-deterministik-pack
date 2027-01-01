import base64
import io
import math
import os
import zipfile
from .local import *
from .anti_jepa import expected


def verify(task, out, ref, tasks):
    b = w.canonical(ref['measurements']).encode()
    rows = sorted(ref['measurements'],key=lambda r:r['target_pct'])
    pairs = [(r['target_pct'],r['power_w']) for r in rows]
    domain, num = task.split('.')
    n = int(num)
    digest = ops.sha(b)
    if task=='compute.04':
        return out==1024**2
    if task=='compute.05':
        return out=={'watts_sum':sum(dict(pairs).values())}
    if task=='security.09':
        feed=json.loads(Path('/opt/tools/advisories.json').read_bytes())
        from email.parser import BytesParser
        import re
        records=[BytesParser().parsebytes(f.read_bytes()) for f in Path("/opt/tools/faas").glob("*.dist-info/METADATA")]
        actual={(re.sub("[-_.]+","-",r["Name"]).lower(),r["Version"]) for r in records}
        if actual != {(name,version) for name,version,url,ids in feed["rows"]}:
            return False
        return len(out['packages'])==20 and all(out['packages'][name]==(version,ids)
              for name,version,url,ids in feed['rows'])
    if task in ('storage.06','deployment.05'):
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(out))) as z:
            return z.read('input') == b
    if task in ('data.01','monitoring.01'):
        return out['Pid']==os.getpid() and out['Threads']>0 and out['VmRSS']>0
    if task in ('compute.01','deployment.11'):
        return out==['running','paused']
    if task=='deployment.02':
        return 'pip 24.0' in out and '/vendor/pip' in out
    if task=='network.06':
        return out[0]>0 and out[1]>0
    if task=='network.08':
        return 'inet localtest' in out and 'tcp dport 34211' in out
    if task=='network.02':
        return out=='127.0.0.'+str(2+int(digest[:2],16)%240)
    if task=='network.03':
        return out=='127.0.0.93'
    if domain=='database':
        return out==pairs
    if domain=='data':
        return out=={
            2:[(r['target_pct'],r['power_w']) for r in ref['measurements']],
            3:[f'{a},{v}' for a,v in pairs],
            4:[(a,1000*v) for a,v in pairs],
            6:pairs[5:],7:[(r['target_pct'],r['ssj_ops_s'],r['power_w']) for r in ref['measurements']],
            8:{str(a):('low' if v<250 else 'high') for a,v in pairs},
            9:sum(dict(pairs).values()),10:digest,11:''.join(f'{a},{v}\r\n' for a,v in pairs)
        }[n]
    if domain=='compute' and n in (6,7,8) or task in ('integration.05','integration.07'):
        return out==[ops.sha(b[j::4]) for j in range(4)]
    if domain=='monitoring':
        if n in (2,10):
            return len(out)==2 and out[0][1]==0 and out[1][1]!=0 and all(x[-1]==digest for x in out)
        if n==4:
            return len(out)==1 and out[0][1]!=0
        if n==6:
            return 0<out<15e9
        if n==7:
            return out['over_1ms']==(out['elapsed_ns']>10**6)
        if n==8:
            return 'missing' in out
    if domain=='economics':
        cost = math.ceil(len(b)*tasks.rate/2**30)
        if n==1:
            return out['cpu_ns']>0 and out['rss_kib']>0
        if n==8:
            return 0<out<len(b)
        return out=={2:cost,4:0,5:cost<=tasks.budget,
                     6:f'bytes,rate_per_GiB,total_micro\n{len(b)},{tasks.rate},{cost}\n',
                     7:['unused']}[n]
    if task=='security.06':
        return 'localhost' in out
    return out=={'deployment.01':ops.sha(Path(ops.__file__).read_bytes()),
                 'deployment.08':'v2 '+digest,'monitoring.03':0,
                 'compute.03':['1','67108864',digest],'storage.03':8388608,
                 'integration.03':pairs,'integration.08':['gzip','sha256sum'],
                 'integration.10':{'status':'complete','digest':digest},
                 'security.01':0,'security.02':0,'security.04':0,'security.10':384}.get(task,digest)


def sample(i,tasks):
    ref = c.read_reference(c.DEFAULT_REFERENCE)
    rows = ref['measurements']
    ref['measurements'] = rows[i:]+rows[:i]
    tasks.rate, tasks.budget = 1000000*(i+1), 2000
    return ref


def expose():
    tasks = LocalCatalog()
    memory = w.Memory(tasks)
    failures = {}
    for task in sorted(tasks.bindings):
        method = w.define([task],tasks)
        try:
            for i in range(8):
                ref = sample(i,tasks)
                out = w.execute(method,ref,tasks)[0]['output']
                ops.check(verify(task,out,ref,tasks))
            memory._remember(method)
        except Exception as e:
            failures[task] = str(e)+' '+str(getattr(e,'stderr',b''))[:300]
    if failures:
        raise RuntimeError(failures)
    for goals in [*batches(tasks),['data.02','database.01','compute.07']]:
        method = w.define(goals,tasks)
        for i in (8,9,10):
            ref = sample(i,tasks)
            for row in w.execute(method,ref,tasks,parallel=i!=8):
                ops.check(verify(row['part'],row['output'],ref,tasks))
        memory._remember(method)
    for domain in DOMAINS:
        goals = sorted(k[0] for k in memory.methods if len(k)==1 and k[0].startswith(domain+'.'))
        if goals:
            method = w.define(goals,tasks)
            ref = sample(10,tasks)
            for row in w.execute(method,ref,tasks):
                ops.check(verify(row['part'],row['output'],ref,tasks))
            memory._remember(method)
    print(json.dumps([failures,memory.export()]))


if __name__=='__main__':
    expose()
