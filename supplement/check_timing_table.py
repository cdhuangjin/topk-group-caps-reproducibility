"""Derive Table 3 from the two archived timing runs without rerunning them."""
from pathlib import Path
from statistics import median
from math import prod
import argparse
import hashlib
import json

SUP=Path(__file__).resolve().parent
ROOT=SUP.parent

def load(name):
    return json.loads((SUP/name).read_text(encoding="utf-8-sig"))

def sha(name):
    return hashlib.sha256((SUP/name).read_bytes()).hexdigest()

def verify_medians(record, timings, summary, n):
    raw=record[timings]
    assert all(len(values)==n and min(values)>0 for values in raw.values())
    medians={name:median(values) for name, values in raw.items()}
    assert medians==record[summary]
    return medians

raw=load("attribution_results.json")
original=load("comparison_results.json")
labels={"mixed_shortage":"Capacity shortage","few_varying_caps":"Few varying caps",
        "mixed_short_and_full":"Full and short outputs","long_run":"One candidate run",
        "alternating":"Alternating one-item runs"}
name_map={"probe.py":"attribution_probe_snapshot.py","protocol.json":"attribution_protocol.json",
          "protocol.json_prior":"protocol.json"}
for name,digest in raw["sha256"].items():
    assert sha(name_map.get(name,name))==digest,(name,digest)
assert sha("protocol.json")==original["protocol_sha256"]
assert raw["primary_pass"]
rows=[]
previous={}
for record in original["configurations"]:
    med=verify_medians(record,"times_ns","medians_ns",7)
    assert len(record["profile"])==record["B"]+1
    previous[(record["family"],record["B"])]=(record["profile"],med)
for record in raw["gate"]+raw["confirmation"]:
    name,b=record["family"],record["B"]
    med=verify_medians(record,"timings_ns","median_ns",9)
    ratios=[med["repeat_cw"]/med["batch_rw"],med["repeat_rw"]/med["batch_rw"]]
    assert ratios==[record["ratios"]["legacy_headline"],record["ratios"]["aligned_batching"]]
    assert len(record["counts"])==b+1
    if (name,b) in previous:
        assert record["counts"]==previous[name,b][0]
    if (name,b)==("mixed_shortage",48):
        assert [f"{v:.2f}" for v in ratios]==["33.53","15.78"]
    rows.append(f"{labels[name]} & {b} & {ratios[0]:.2f} & {ratios[1]:.2f}"+r"\\")
rows.extend([r"\midrule",r"\multicolumn{4}{@{}l}{\textit{B. All interval queries, seven repeats}}\\",
             r"Family & \(B\) & \multicolumn{2}{r@{}}{Sweep / full-box enumeration}\\",
             r"\midrule"])
for (name,b),(_,med) in previous.items():
    if "direct_queries" in med:
        ratio=med["sweep_queries"]/med["direct_queries"]
        rows.append(f"{labels[name]} & {b} & "+rf"\multicolumn{{2}}{{r@{{}}}}{{{ratio:.2f}}}"+r"\\")
tiny=next(f for f in load("protocol.json")["performance_families"] if f["name"]=="mixed_short_and_full")
from itertools import product
upper=sum(tiny["upper"])
counts=[upper-sum(cap) for cap in product(*(range(a,b+1) for a,b in zip(tiny["lower"],tiny["upper"])))]
assert len(counts)==1248 and sum(d<=8 for d in counts)==164
assert sum(r["all_range_queries_against_oracle"] for r in original["configurations"])==2118
rows.append(r"\bottomrule")
target=ROOT/"timing_rows.tex"
expected="\n".join(rows)+"\n"
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--write",action="store_true")
if parser.parse_args().write:
    target.write_text(expected,encoding="utf-8")
else:
    assert target.read_text(encoding="utf-8")==expected,"Table 3 differs from the archived timings"
print("Verified Table 3 against archived timing samples, matching profiles and source hashes.")
