#!/usr/bin/env python3
"""Offline aggregation only. Does not import a runner or launch a prover."""
import argparse,collections,csv,hashlib,importlib.util,json,math,re,statistics
from pathlib import Path
R=Path(__file__).resolve().parent
B=R/'sources/OMS-Reproduction-20261104'
def rows(p):
    with p.open(newline='') as f: return list(csv.DictReader(f))
def rss(p):
    m=re.search(r'Maximum resident set size \(kbytes\):\s*(\d+)',p.read_text())
    return int(m[1]) if m else None
def write(p,data):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,default=R/'qa/aggregate.json');a=ap.parse_args()
    recs=[(p,json.loads(p.read_text())) for p in sorted((B/'runs').glob('*/record.json'))]
    expected=[];raw_mismatches=[];cases=[]
    for p,r in recs:
        text=(p.parent/'stdout.log').read_text()
        parsed=[{'query':q,'verdict':v} for q,v in re.findall(r'^RESULT (.*?) is (true|false|cannot be proved)\.',text,re.M)]
        parsed += [{'query':q,'quantifier':qt,'verdict':v} for q,qt,v in re.findall(r'^\s+(\w+) \((all-traces|exists-trace)\):\s*(.*?)\s*$',text,re.M)]
        if parsed!=r['results']: raw_mismatches.append(str(p.relative_to(R)))
        for v in r['results']:
            expected.append({'run':r['label'],'query':v['query'],'quantifier':v.get('quantifier','ProVerif query'),'verdict':v['verdict'],'exit_code':str(r['exit_code']),'wall_s':str(r['wall_s']),'peak_rss_kib':str(rss(p.parent/'resources.txt'))})
    actual=rows(B/'all-verdicts.csv')
    normalized=lambda xs:collections.Counter(tuple(sorted(x.items())) for x in xs)
    group_qa=[]
    for g in rows(B/'measurements.csv'):
        rs=[(p,r) for p,r in recs if re.sub(r'-r\d+$','',r['label'])==g['group']]
        times=[r['wall_s'] for _,r in rs]
        # Historical metadata specifies statistics.quantiles default exclusive.
        def quantile(vals,q):
            vals=sorted(vals); x=(len(vals)-1)*q;i=int(x)
            return vals[i]+(vals[min(i+1,len(vals)-1)]-vals[i])*(x-i)
        quartiles=statistics.quantiles(times,n=4,method='exclusive')
        got={'repetitions':len(rs),'median_wall_s':statistics.median(times),'q1_wall_s':quartiles[0],'q3_wall_s':quartiles[2],'max_peak_rss_kib':max(rss(p.parent/'resources.txt') for p,_ in rs)}
        matches={k:math.isclose(float(v),float(g[k]),rel_tol=1e-12,abs_tol=1e-12) for k,v in got.items()}
        group_qa.append({'group':g['group'],'recomputed':got,'matches':matches})
    # Generator import has no __main__ side effect; only render strings.
    spec=importlib.util.spec_from_file_location('oms_gen',B/'baseline/generators/gen_p1_nfiles.py');gen=importlib.util.module_from_spec(spec);spec.loader.exec_module(gen)
    generated=[]
    for p in sorted((B/'generated').glob('*.pv')):
        m=re.fullmatch(r'p1_k(\d+)_(.*)\.pv',p.name)
        generated.append({'file':str(p.relative_to(R)),'identical_to_generator':p.read_text()==gen.gen(int(m[1]),m[2])})
    for p in sorted((R/'sources').rglob('results.json')):
        obj=json.loads(p.read_text())
        if isinstance(obj,dict) and isinstance(obj.get('cases'),list):
            for n,c in enumerate(obj['cases']):
                cases.append({'record':str(p.relative_to(R)),'case_index':n,'case':c.get('case',c.get('name','')),'checks_passed':c.get('checks_passed'),'observation':c.get('observation'),'scope':'recorded fixture; not general refinement'})
    all_records=[]
    for p in sorted((R/'sources').rglob('record.json')):
        o=json.loads(p.read_text())
        all_records.append({'record':str(p.relative_to(R)),'label':o.get('label',p.parent.name),'exit_code':o.get('exit_code',o.get('returncode')),'timeout':o.get('timeout'),'wall_s':o.get('wall_s',o.get('elapsed_seconds')),'model':o.get('model'),'query_count':len(o.get('results',o.get('statuses',[])))})
    q={'scope':'saved source records only; no experiment rerun','baseline_run_records':len(recs),'baseline_verdict_rows':len(actual),'baseline_measurement_groups':len(group_qa),'baseline_timeout_count':sum(bool(r['timeout']) for _,r in recs),'baseline_exit_zero_count':sum(r['exit_code']==0 for _,r in recs),'stdout_to_record_mismatches':raw_mismatches,'all_verdicts_exact_row_multiset_match':normalized(expected)==normalized(actual),'all_measurement_fields_match':all(all(g['matches'].values()) for g in group_qa),'measurement_groups':group_qa,'generator_files':generated,'all_generated_match':all(x['identical_to_generator'] for x in generated),'total_selected_record_json':len(all_records)}
    write(a.out,q);write(a.out.parent/'case-index.json',cases);write(a.out.parent/'run-index.json',all_records)
    with (a.out.parent/'recomputed-all-verdicts.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(actual[0]));w.writeheader();w.writerows(expected)
    assert q['all_verdicts_exact_row_multiset_match'] and q['all_measurement_fields_match'] and q['all_generated_match'] and not raw_mismatches, 'Aggregation mismatch; inspect report'
    print(json.dumps({k:v for k,v in q.items() if k not in ['measurement_groups','generator_files']},ensure_ascii=False,indent=2))
if __name__=='__main__': main()
