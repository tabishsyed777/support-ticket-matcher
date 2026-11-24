"""Evaluate grounded resolutions through the CLI. Exit nonzero on a missed gate."""
import concurrent.futures
import hashlib
import json
import math
from pathlib import Path
import resource
from statistics import mean,median
import subprocess
import sys
import tempfile
import threading
from time import perf_counter,process_time
from unittest.mock import patch
import matcher as m

ROOT=Path(__file__).resolve().parent
QA=ROOT/'qa'
def read(p):return json.loads(p.read_text())
def save(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def latency(x):return dict(p50=median(x),p95=sorted(x)[math.ceil(.95*len(x))-1])
def invoke(*args):
    p=subprocess.run([sys.executable,'-I',str(ROOT/'matcher.py'),*map(str,args)],capture_output=True,text=True,check=True,timeout=10)
    return json.loads(p.stdout) if p.stdout else None

def evaluate(name,gold,tickets,db):
    source={x['id']:x for x in tickets}
    rows=[];times=[];ranks=[];ctx=[];prec=[];recall=[];ndcg=[];grounds=[];accurate=[];wrong=0
    for x in gold:
        start=perf_counter()
        ans=invoke('ask',x['query'],'--product',x['product'],'--db',db)
        times.append((perf_counter()-start)*1000)
        ids=[h['ticket'] for h in ans['retrieved']]
        c=ans['citation']
        correct=ans['answer']==x['answer'] and ((c and c['ticket'] in x['ids']) if x['ids'] else c is None)
        rows.append(dict(**x,actual=ans,correct=bool(correct)))
        if x['ids']:
            relevant=[int(i in x['ids']) for i in ids]
            r=next((i for i,v in enumerate(relevant,1) if v),None)
            ranks.append(1/r if r else 0);ndcg.append(1/math.log2(1+r) if r else 0)
            recall.append(sum(relevant)/len(x['ids']));prec.append(sum(relevant)/3);ctx.append(sum(relevant)/max(1,len(ids)))
        if c:
            t=source.get(c['ticket'],{})
            grounded=c['quote']==ans['answer']==t.get('resolution') and t.get('verified') and t.get('status')=='resolved'
            grounds.append(grounded);accurate.append(grounded and c['ticket'] in x['ids'])
        wrong+=int(any(source[i]['product']!=x['product'] for i in ids) or bool(c and c['product']!=x['product']))
    negatives=[r for r in rows if not r['ids']]
    metrics=dict(recall_at_3=mean(recall),precision_at_3=mean(prec),mrr=mean(ranks),ndcg_at_3=mean(ndcg),
        context_relevance=mean(ctx),answer_relevance=mean([bool(r['actual']['citation'] and r['actual']['citation']['ticket'] in r['ids']) for r in rows if r['ids']]),
        answer_correctness=mean(r['correct'] for r in rows),faithfulness=mean(grounds) if grounds else None,
        citation_accuracy=mean(accurate) if accurate else None,hallucination_rate=1-mean(grounds) if grounds else None,
        refusal_correctness=mean(r['correct'] for r in negatives),wrong_product=wrong)
    save(QA/(name+'-cases.json'),rows)
    return dict(metrics=metrics,cli_ms=latency(times),passed=sum(r['correct'] for r in rows),cases=len(rows),
                negative_pass=sum(r['correct'] for r in negatives),negative_count=len(negatives))
def run():
    for line in (QA/'freeze.sha256').read_text().splitlines():
        h,path=line.split(maxsplit=1)
        if h!=hashlib.sha256((ROOT/path).read_bytes()).hexdigest(): raise ValueError('freeze mismatch')
    tickets=read(ROOT/'data/tickets.json');gold=read(QA/'gold.json');gates=read(QA/'gates.json')
    with tempfile.TemporaryDirectory() as t:
        src=Path(t)/'tickets.json';db=Path(t)/'tickets.db'
        save(src,tickets);invoke('build',src,'--db',db)
        report={s:evaluate(s,read(QA/(s+'.json')),tickets,db) for s in ('gold','challenge')}
        profiles={k:[] for k in ['read','rank','answer_total']}
        def timer(key,func):
            def wrapper(*a,**kw):
                start=perf_counter()
                try:return func(*a,**kw)
                finally:profiles[key].append((perf_counter()-start)*1000)
            return wrapper
        with patch.object(m,'records',timer('read',m.records)),patch.object(m,'rank',timer('rank',m.rank)):
            for row in gold:timer('answer_total',m.match)(row['query'],row['product'],db)
        report['stage_ms']={k:latency(v) for k,v in profiles.items()}
        for i in range(2000):
            t=dict(tickets[i%17],id=f'X{i}',code='',symptom=f'Extension {i} calibration drift',resolution=f'Reset extension {i}.')
            tickets.append(t)
        src.write_text(json.dumps(tickets,separators=(',',':')))
        invoke('build',src,'--db',db)
        report['scale']=evaluate('scale',gold,tickets,db)
        report['scale']['indexed']=sum(t['verified'] and t['status']=='resolved' for t in tickets)
        barrier=threading.Barrier(50)
        def worker(_):
            barrier.wait(timeout=20);start=perf_counter()
            a=m.match('PR-104','PrintDesk',db)
            return (perf_counter()-start)*1000,a['citation']['ticket']=='T001'
        start=process_time()
        with concurrent.futures.ThreadPoolExecutor(50) as ex:load=list(ex.map(worker,range(50)))
        report['load']=dict(users=50,passed=sum(ok for _,ok in load),ms=latency([v for v,_ in load]),
            cpu_seconds=process_time()-start,peak_process_rss_linux_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    failures=[]
    for s in ('gold','challenge','scale'):
        a=report[s]
        for k in ('recall_at_3','answer_correctness','faithfulness','citation_accuracy','refusal_correctness'):
            if a['metrics'][k] is None or a['metrics'][k]<gates[k]: failures.append([s,k])
        if a['metrics']['wrong_product'] or a['cli_ms']['p95']>gates['max_p95_cli_ms']: failures.append([s,'scope or latency'])
    if report['gold']['metrics']['answer_correctness']-report['scale']['metrics']['answer_correctness']>gates['max_scale_accuracy_drop']: failures.append(['scale','accuracy drop'])
    if report['load']['passed']!=50:failures.append(['load','correct responses'])
    baseline=QA/'baseline.json'
    if baseline.exists():
        for s,metrics in read(baseline).items():
            for k,v in metrics.items():
                now=report[s]['metrics'][k]
                if now is None or ((now-v) if k in ('hallucination_rate','wrong_product') else (v-now))>1e-9:
                    failures.append([s,'regression '+k])
    report['failures']=failures;save(QA/'results.json',report)
    print(json.dumps({s:report[s]['passed'] for s in ('gold','challenge','scale')}),failures)
    return bool(failures)
if __name__=='__main__':sys.exit(run())
