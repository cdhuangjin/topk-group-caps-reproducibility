from pathlib import Path
from statistics import median
from time import perf_counter_ns
import hashlib, json, platform, sys
root=Path(__file__).resolve().parent
package=root
sys.path.insert(0,str(package))
import budget_profile as batch_rw
import budget_candidatewise as batch_cw
from count_incremental import add_group, remove_group, count_incremental, count_by_bounds
from verify_comparison import explicit

def runwise_fixed(runs, lower, upper, k, d):
    if k==0:
        return 1
    capped,prefix=[0]*len(upper),[0]*len(upper)
    seen=total=0
    table=None
    for g,length in runs:
        prefix[g]+=length
        old_run=capped[g]
        survivors=min(length,upper[g]-old_run)
        first=max(1,k-seen)
        last=min(survivors,k+d-seen)
        if first<=last:
            if table is None:
                capped[g]+=first-1
                table=[[0]*(d+1) for _ in range(d+1)]
                table[0][0]=1
                slack=0
                for q,l,u in zip(capped,lower,upper):
                    table=add_group(table,q,l,u,False)
                    slack+=u-max(l,q)
            l,u=lower[g],upper[g]
            block=remove_group(table,capped[g],l,u)
            others=slack-u+max(l,capped[g])
            for offset in range(first,last+1):
                new=old_run+offset
                loss=seen+offset-k
                if others+u-max(l,new)+loss>=d:
                    total+=sum(block[loss])
            final=old_run+last
            slack=others+u-max(l,final)
            table=add_group(block,final,l,u,False)
        capped[g]=old_run+survivors
        seen+=survivors
    first=max(0,seen-k+1)
    last=min(seen,d)
    if first<=last:
        total+=count_by_bounds(prefix,lower,upper,d,None,first,last)
    return total

def trial(name,runs,lo,hi,k,b,oracle):
    upper=sum(hi)
    methods={
      "repeat_cw": lambda: [count_incremental(runs,lo,hi,upper-d,k) for d in range(b+1)],
      "repeat_rw": lambda: [runwise_fixed(runs,lo,hi,k,d) for d in range(b+1)],
      "batch_cw": lambda: batch_cw.count_profile(batch_cw.build_budget_index(runs,lo,hi,k,b)),
      "batch_rw": lambda: batch_rw.count_profile(batch_rw.build_budget_index(runs,lo,hi,k,b)),
    }
    expected=methods["repeat_cw"]()
    assert all(fn()==expected for fn in methods.values())
    assert batch_cw.build_budget_index(runs,lo,hi,k,b)==batch_rw.build_budget_index(runs,lo,hi,k,b)
    if oracle:
        assert expected==explicit(runs,lo,hi,k,b)[0]
    times={name:[] for name in methods}
    order=list(methods)
    for i in range(9):
        shift=i%len(order)
        for method in order[shift:]+order[:shift]:
            start=perf_counter_ns()
            got=methods[method]()
            times[method].append(perf_counter_ns()-start)
            assert got==expected
    med={m:median(t) for m,t in times.items()}
    return {"family":name,"B":b,"counts":expected,"timings_ns":times,"median_ns":med,
            "ratios":{"legacy_headline":med["repeat_cw"]/med["batch_rw"],
                      "aligned_batching":med["repeat_rw"]/med["batch_rw"],
                      "aligned_runwise_for_batching":med["batch_cw"]/med["batch_rw"],
                      "aligned_runwise_for_repeated":med["repeat_cw"]/med["repeat_rw"]}}

schema=root/'attribution_protocol.json'
plan=json.loads(schema.read_text(encoding="utf-8-sig"))
orig=json.loads((package/'protocol.json').read_text(encoding="utf-8-sig"))
families={f["name"]:f for f in orig["performance_families"]}
families["long_run"]={"runs":[(0,96),(1,16)],"lower":[0,0],"upper":[96,16],"k":32,"explicit_oracle":True}
families["alternating"]={"runs":[(i%2,1) for i in range(112)],"lower":[0,0],"upper":[56,56],"k":32,"explicit_oracle":True}
def run(f,bs):
    args=[families[f][key] for key in ("runs","lower","upper","k")]
    return [trial(f,*args,b,families[f]["explicit_oracle"]) for b in bs]
gate=[]
for f, b in plan["gate"].items():
    gate.extend(run(f,b if isinstance(b,list) else [b]))
primary=next(r for r in gate if r["family"]=="mixed_shortage" and r["B"]==48)
passed=primary["ratios"]["aligned_batching"]>=1.2
confirmation=[]
if passed:
    for f,b in plan["confirmation"].items():
        confirmation.extend(run(f,b))
paths=[schema,Path(__file__),*(package/n for n in ("count_incremental.py","verify_distinct_counts.py","budget_profile.py","budget_candidatewise.py","protocol.json"))]
print(json.dumps({"gate":gate,"confirmation":confirmation,"primary_pass":passed,
                  "python":platform.python_version(),"platform":platform.platform(),
                  "sha256":{str(p.name)+("_prior" if p==package/"protocol.json" else ""):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}},indent=2))
