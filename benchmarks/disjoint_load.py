"""Benchmark-only harness; production matcher and archive are unchanged."""
import argparse, collections, concurrent.futures as cf, functools, hashlib, itertools, json, os, random, statistics, subprocess, sys, time
from pathlib import Path

def canon(x): return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def match(need,have):
    at=iter(have)
    return all(any(x==y for y in at) for x in need)
def psize(p):
    if 'baslangic' in p:return 0
    return 1+sum(psize(c) for c in p['adim']['girdiler'].values())
def paths(p):
    if 'baslangic' in p:return []
    a=p['adim']
    return [s for k in sorted(a['girdiler']) for s in paths(a['girdiler'][k])]+[a['paket']]
def linear(p):
    if 'baslangic' in p:return True
    cs=list(p['adim']['girdiler'].values())
    return sum('adim' in c for c in cs)<=1 and all(linear(c) for c in cs)
class TooLarge(Exception):pass

def generate(root):
    rows=[json.loads(s) for s in (root/'assets/arsiv.jsonl').read_text().splitlines() if s]
    labels=json.loads((root/'assets/sozluk.json').read_text())['etiketler']
    groups={g:[r for r in rows if r['kume'].startswith(g+'/')] for g in sorted({r['kume'].split('/')[0] for r in rows})}
    domains=['metin_araclari','mantik','uzay']
    memberships={g:{r['kimlik'] for r in groups[g]} for g in domains}
    assert all(not memberships[x]&memberships[y] for x,y in itertools.combinations(domains,2))
    def query(g,inputs,out,depth):
        return {'uygulama':g,'girdiler':{'x'+str(i):v for i,v in enumerate(inputs)},'cikti':out,'maks_derinlik':depth}
    def oracle(q):
        rs=groups[q['uygulama']]
        @functools.lru_cache(None)
        def search(target,depth):
            result=[{'baslangic':k} for k,v in q['girdiler'].items() if match(labels[target],labels[v])]
            if depth:
                for r in rs:
                    for f,t in sorted(r['cikti'].items()):
                        if not match(labels[target],labels[t]):continue
                        keys=sorted(r['girdi'])
                        alts=[search(r['girdi'][k],depth-1) for k in keys]
                        if not all(alts):continue
                        pkg,version=r['kimlik'].rsplit('@',1)
                        proof='archive_sha256' if r['ozet']['tur']=='zip' else 'manifest_sha256'
                        for children in itertools.product(*alts):
                            result.append({'adim':{'paket':pkg,'surum':version,proof:r['ozet']['sha256'],'cikti_alani':f,'girdiler':dict(zip(keys,children))}})
                            if len(result)>160:raise TooLarge
            return tuple(result)
        unique={canon(p):p for p in search(q['cikti'],q['maks_derinlik']) if 'adim' in p}
        res=[{'adim_sayisi':psize(p),'plan':p} for p in unique.values()]
        res.sort(key=lambda a:(a['adim_sayisi'],canon(a['plan'])))
        if len(canon(res).encode())>56000:raise TooLarge
        return {'adaylar':res,'kesildi':False}
    out=[]; seen=set()
    def add(q,kind):
        key=canon(q)
        if key in seen:return None
        try: expected=oracle(q)
        except TooLarge:return None
        if kind=='negative' and expected['adaylar']:return None
        if kind!='negative' and not expected['adaylar']:return None
        if kind=='deep' and max(a['adim_sayisi'] for a in expected['adaylar'])<2:return None
        seen.add(key)
        c={'name':f"{q['uygulama']}-{kind}-{len(out):04}","query":q,"kind":kind,"expected":expected}
        out.append(c);return c
    rng=random.Random(20261229)
    for g in domains:
        for r in groups[g]:
            ins=[r['girdi'][k] for k in sorted(r['girdi'])]
            for target in sorted(set(r['cikti'].values()))[:2]:
                add(query(g,ins,target,1),'direct')
        pairs=[]
        for r1,r2 in itertools.product(groups[g],repeat=2):
            for field,req in r2['girdi'].items():
                if not any(match(labels[req],labels[t]) for t in r1['cikti'].values()):continue
                ins=[r1['girdi'][k] for k in sorted(r1['girdi'])]+[v for k,v in sorted(r2['girdi'].items()) if k!=field]
                for target in sorted(set(r2['cikti'].values()))[:2]:
                    pairs.append((ins,target))
        rng.shuffle(pairs)
        count=0
        for ins,target in pairs:
            if count>=22:break
            depth=3 if count%3==0 else 2
            if add(query(g,ins,target,depth),'deep'):count+=1
    # Wrong domain: use exactly the other application's input/target, expect no chain.
    positives=list(out)
    for g in domains+['tablo_araclari']:
        count=0
        others=[c for c in positives if c['query']['uygulama']!=g]
        rng.shuffle(others)
        for c in others:
            if count>=12:break
            q={**c['query'],'uygulama':g}
            if add(q,'negative'):count+=1
    return out,groups,labels,domains

def percentile(v,p):return sorted(v)[min(len(v)-1,int((len(v)-1)*p))]
def cli_one(task):
    root,c=task
    q=c['query']
    t=time.perf_counter_ns()
    try:
        r=subprocess.run([sys.executable,str(root/'tool/main.py')],input=canon(q).encode(),capture_output=True,timeout=10)
        ms=(time.perf_counter_ns()-t)/1e6
        obj=json.loads(r.stdout)
        correct=r.returncode==0 and obj.get('ok') is True and obj.get('result')==c['expected']
        return (c['name'],correct,ms,len(r.stdout),'' if correct else str(obj)[:400],obj.get('result',{}).get('kesildi',False))
    except Exception as e:
        return c['name'],False,(time.perf_counter_ns()-t)/1e6,0,repr(e),False

def stress(root,cases,levels):
    case_map={c['name']:c for c in cases}
    for workers in levels:
        reqs=list(cases)
        random.Random(20261229+workers).shuffle(reqs)
        t=time.perf_counter()
        with cf.ThreadPoolExecutor(max_workers=workers) as pool:
            res=list(pool.map(cli_one,((root,c) for c in reqs)))
        elapsed=time.perf_counter()-t
        per={}
        for g in sorted({c['query']['uygulama'] for c in cases}):
            values=[r for r in res if case_map[r[0]]['query']['uygulama']==g]
            per[g]={'n':len(values),'correct':sum(r[1] for r in values),'p50_ms':round(statistics.median(r[2] for r in values),3)}
        result={'workers':workers,'n':len(res),'correct':sum(r[1] for r in res),'failed':sum(not r[1] for r in res),'cut':sum(r[5] for r in res),'elapsed_s':round(elapsed,3),'req_per_s':round(len(res)/elapsed,2),'p50_ms':round(statistics.median(r[2] for r in res),3),'p95_ms':round(percentile([r[2] for r in res],.95),3),'domains':per,'bytes':sum(r[3] for r in res)}
        print('STRESS_RESULT',canon(result),flush=True)
        errors=[r for r in res if not r[1]]
        if errors:print('STRESS_ERRORS',canon(errors[:10]),flush=True)
        if errors:raise RuntimeError('oracle mismatch / timeout')

def select_ape(cases,domains):
    selected=[]
    for g in domains:
        avail=[c for c in cases if c['query']['uygulama']==g and len(c['query']['girdiler'])<=4]
        direct=[c for c in avail if c['kind']=='direct' and len(c['expected']['adaylar'])<=5]
        deep=[c for c in avail if c['kind']=='deep' and len(c['expected']['adaylar'])<=8 and all(linear(x['plan']) and x['adim_sayisi']<=3 for x in c['expected']['adaylar'])]
        negative=[c for c in avail if c['kind']=='negative']
        rng=random.Random(2926);rng.shuffle(direct);rng.shuffle(deep);rng.shuffle(negative)
        # Prefer distinct source type signatures and targets, and diverse depths.
        picks=[]
        for seq,count in [(direct,4),(deep,3),(negative,1)]:
            for c in seq:
                if count==0:break
                if any((c['query']['cikti'],tuple(c['query']['girdiler'].values()))==(x['query']['cikti'],tuple(x['query']['girdiler'].values())) for x in picks):continue
                picks.append(c);count-=1
        selected+=picks
    return selected

def make_ape(work,selected,groups,labels,domains):
    cfgs={}
    for g in domains:
        dest=work/g;dest.mkdir(parents=True,exist_ok=True)
        tasks=[c for c in selected if c['query']['uygulama']==g]
        rs=groups[g]
        types=sorted({t for r in rs for k in ('girdi','cikti') for t in r[k].values()}|{c['query']['cikti'] for c in tasks}|{t for c in tasks for t in c['query']['girdiler'].values()})
        ids={t:'T'+str(i) for i,t in enumerate(types)}
        parents={t:[p for p in types if p!=t and match(labels[p],labels[t]) and not any(q not in (p,t) and match(labels[p],labels[q]) and match(labels[q],labels[t]) for q in types)] for t in types}
        abstract={p for ps in parents.values() for p in ps}
        iri='http://example.org/skillpack#'
        owl=['<?xml version="1.0"?>','<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns:rdfs="http://www.w3.org/2000/01/rdf-schema#" xmlns:owl="http://www.w3.org/2002/07/owl#">','<owl:Ontology rdf:about="http://example.org/skillpack"/>']
        def cls(t,ps):
            owl.append('<owl:Class rdf:about="'+iri+t+'">'+''.join('<rdfs:subClassOf rdf:resource="'+(iri+p if p else 'http://www.w3.org/2002/07/owl#Thing')+'"/>' for p in ps or [None])+'</owl:Class>')
        cls('ToolsTaxonomy',[]);cls('TypesTaxonomy',[])
        for t in types:
            cls(ids[t],[ids[p] for p in parents[t]] or ['TypesTaxonomy'])
            if t in abstract:cls(ids[t]+'_exact',[ids[t]])
        def data(t,exact=False):return {'TypesTaxonomy':[ids[t]+'_exact' if exact and t in abstract else ids[t]]}
        funcs=[]
        for i,r in enumerate(rs):
            # APE row IDs unique even if the actual package has multiple variants.
            label='R'+str(i);op='OP'+str(i);cls(op,['ToolsTaxonomy'])
            funcs.append({'id':label,'label':label,'taxonomyOperations':[op],'inputs':[data(v) for k,v in sorted(r['girdi'].items())],'outputs':[data(v,True) for k,v in sorted(r['cikti'].items())]})
        owl.append('</rdf:RDF>')
        (dest/'domain.owl').write_text('\n'.join(owl))
        (dest/'tools.json').write_text(canon({'functions':funcs}))
        rowlabels={'R'+str(i):r['kimlik'].split('@')[0] for i,r in enumerate(rs)}
        cfgs[g]={'paths':[],'rowlabels':rowlabels}
        for c in tasks:
            q=c['query'];path=dest/(c['name']+'.json');sol=dest/c['name'];sol.mkdir(exist_ok=True)
            config={'ontology_path':str(dest/'domain.owl'),'ontologyPrefixIRI':iri,'toolsTaxonomyRoot':'ToolsTaxonomy','dataDimensionsTaxonomyRoots':['TypesTaxonomy'],'tool_annotations_path':str(dest/'tools.json'),'strict_tool_annotations':True,'solutions_dir_path':str(sol),'inputs':[data(v,True) for k,v in sorted(q['girdiler'].items())],'outputs':[data(q['cikti'])],'solution_length':{'min':1,'max':q['maks_derinlik']},'solutions':100,'number_of_execution_scripts':0,'number_of_generated_graphs':0,'number_of_cwl_files':0,'tool_seq_repeat':False,'timeout(sec)':10,'debug_mode':False,'use_workflow_input':'ONE','use_all_generated_data':'ONE'}
            path.write_text(canon(config))
            cfgs[g]['paths'].append(str(path))
        print('APE_DOMAIN',g,len(rs),'tools',len(types),'types',len(tasks),'tasks',flush=True)
    return cfgs

def warm_b_group(args):
    import importlib.util
    root,tasks=args
    spec=importlib.util.spec_from_file_location('bmatcher',root/'tool/main.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    results=[]
    for repeat in range(4):
        for c in tasks:
            t=time.perf_counter_ns();ans=m.aday_zincirleri_listele(c['query']);pp=sorted({'>'.join(paths(a['plan'])) for a in ans['adaylar']});ms=(time.perf_counter_ns()-t)/1e6
            if repeat: results.append((c['name'],ms,pp,ans==c['expected']))
    return results

def run_ape_group(args):
    g,conf,cp=args
    cmd=['java','-Xmx1500m','-cp',cp,'Bench']+conf['paths']
    t=time.perf_counter()
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=420)
    result=[]
    for line in p.stdout.splitlines():
        if not line.startswith('BENCH|'):continue
        _,phase,file,ms,raw=line.split('|',4)
        if phase=='warm':
            paths=[]
            for v in raw.split(';') if raw else []:
                paths.append('>'.join(conf['rowlabels'].get(x,x) for x in v.split('>')))
            result.append((Path(file).stem,float(ms),sorted(set(paths)),True))
        elif phase=='error':
            result.append((Path(file).stem,float(ms),[],False))
    if p.returncode or not result:print('APE_PROCESS_ERROR',g,p.returncode,(p.stderr+p.stdout)[-3000:],flush=True)
    print('APE_GROUP_FINISHED',g,'seconds',round(time.perf_counter()-t,3),'records',len(result),flush=True)
    return result

def compare(root,work,jar,cases,groups,labels,domains):
    selected=select_ape(cases,domains)
    print('APE_SELECTED',canon([{'name':c['name'],'query':c['query'],'expected':sorted({'>'.join(paths(a['plan'])) for a in c['expected']['adaylar']})} for c in selected]),flush=True)
    conf=make_ape(work,selected,groups,labels,domains)
    cp=str(jar)+os.pathsep+str(work)
    with cf.ProcessPoolExecutor(max_workers=3) as pool:
        b=list(itertools.chain.from_iterable(pool.map(warm_b_group,[(root,[c for c in selected if c['query']['uygulama']==g]) for g in domains])))
    with cf.ThreadPoolExecutor(max_workers=3) as pool:
        a=list(itertools.chain.from_iterable(pool.map(run_ape_group,[(g,conf[g],cp) for g in domains])))
    for c in selected:
        name=c['name'];expected=sorted({'>'.join(paths(x['plan'])) for x in c['expected']['adaylar']})
        result={'name':name,'cluster':c['query']['uygulama'],'kind':c['kind'],'depth':c['query']['maks_derinlik'],'inputs':len(c['query']['girdiler']),'expected':expected}
        for system,records in [('B',b),('APE',a)]:
            r=[x for x in records if x[0]==name]
            result[system]={'n':len(r),'correct':sum(x[3] and x[2]==expected for x in r),'median_ms':round(statistics.median(x[1] for x in r),4) if r else None,'paths':r[0][2] if r else None}
        result['comparable']=all(result[s]['n']==3 and result[s]['correct']==3 for s in ('B','APE'))
        if result['comparable']:result['speedup']=round(result['APE']['median_ms']/result['B']['median_ms'],3)
        print('APE_RESULT',canon(result),flush=True)
    print('COMPARE_FINISHED',len(selected),len(b),len(a),flush=True)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,required=True);parser.add_argument('--work',type=Path,required=True);parser.add_argument('--jar',type=Path);parser.add_argument('--levels',default='1,4,16');parser.add_argument('--dry',action='store_true');a=parser.parse_args()
    root=a.root.resolve();a.work.mkdir(parents=True,exist_ok=True)
    cases,groups,labels,domains=generate(root)
    summary={g:{'archive_rows':len(groups[g]),'unique_packages':len({r['kimlik'] for r in groups[g]}),'tasks':dict(collections.Counter(c['kind'] for c in cases if c['query']['uygulama']==g))} for g in groups}
    print('CORPUS',canon(summary),flush=True)
    print('TASKS',len(cases),'positive',sum(c['kind']!='negative' for c in cases),'negative',sum(c['kind']=='negative' for c in cases),'max_candidates',max(len(c['expected']['adaylar']) for c in cases),flush=True)
    print('DEPTHS',canon(dict(collections.Counter(str(c['query']['maks_derinlik']) for c in cases))),flush=True)
    # Prove isolation from independent oracle before load: every returned package belongs to its own archive prefix.
    for c in cases:
        allowed={r['kimlik'].rsplit('@',1)[0] for r in groups[c['query']['uygulama']]}
        assert all(set(paths(x['plan']))<=allowed for x in c['expected']['adaylar'])
    (a.work/'cases.json').write_text(canon(cases))
    print('CASE_SHA256',hashlib.sha256((a.work/'cases.json').read_bytes()).hexdigest(),flush=True)
    if a.dry:return
    stress(root,cases,[int(x) for x in a.levels.split(',')])
    if a.jar:compare(root,a.work,a.jar,cases,groups,labels,domains)
if __name__=='__main__':main()
