"""Three tensor walks for the decoder's GF(2^12) multiplication gadget."""
import hashlib
import json
from pathlib import Path
import random
import time

import numpy as np

from tools.flip_tensor import Walk
from vqcc.bitsim import State
from vqcc.build import Builder
from vqcc.dqi_model import GF
from vqcc.gf_circuits import product_formula
from vqcc.kmx import parse_lines


def original():
    f = product_formula()
    return [(a, b, sum(((m>>t)&1)<<k for k,m in enumerate(f.w)))
            for t,(a,b) in enumerate(zip(f.u,f.v))]


def emit(terms):
    """Compute a*b into a dirty output with one CCX per term and zero scratch wires.

    Conjugate a CCX by linear maps on three disjoint registers. On the output,
    XOR from its pivot to each selected other bit before and after the CCX.
    This fans out the product and cancels each copy of the original pivot.
    """
    builder=Builder()
    regs=[builder.alloc(12) for _ in range(3)]
    for reg,name in zip(regs,("a","b","acc")):
        builder.register(name,reg)
    for term in terms:
        pivots, gates=[], []
        for axis,(mask,reg) in enumerate(zip(term,regs)):
            if not 0 < mask < 4096:
                raise ValueError("field mask out of range")
            pivot,*rest=[q for i,q in enumerate(reg) if (mask>>i)&1]
            pivots.append(pivot)
            gates.extend((pivot,q) if axis==2 else (q,pivot) for q in rest)
        for src,dst in gates:
            builder.cx(src,dst)
        builder.ccx(*pivots)
        for src,dst in reversed(gates):
            builder.cx(src,dst)
    return builder


def checked(terms):
    b=emit(terms)
    rng=random.Random(197)
    pairs=[(1<<i,1<<j) for i in range(12) for j in range(12)]
    pairs += [(0,0),(0,4095),(4095,0),(4095,4095)] + [(rng.randrange(4096),rng.randrange(4096)) for _ in range(64)]
    acc=[rng.randrange(4096) for _ in pairs]
    xs=np.array([x | y<<12 | z<<24 for (x,y),z in zip(pairs,acc)],dtype=np.uint64)
    gf=GF()
    want=np.array([x | y<<12 | (z^int(gf.mul(x,y)))<<24 for (x,y),z in zip(pairs,acc)],dtype=np.uint64)
    text=b.to_kmx()
    ops=parse_lines(text.splitlines())
    st=State(ops,b.num_qubits,xs,width=36).run()
    if not np.array_equal(st.register(0,36),want) or st.phase_units().any() or st.bad_reset.any():
        raise ValueError("independent field oracle disagrees with emitted gates")
    return text,dict(qubits=b.num_qubits,ccx=sum(op.name=="CCX" for op in ops),
                     cx=sum(op.name=="CX" for op in ops),basis_pairs=144,dirty_checks=len(xs),
                     sha256=hashlib.sha256(text.encode()).hexdigest())


def run(out,seconds=7200,steps_per_visit=24000):
    out.mkdir(parents=True,exist_ok=False)
    journal=out/"events.jsonl"
    start=time.monotonic()
    def log(kind,**fields):
        event=dict(kind=kind,utc=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),
                   elapsed_s=round(time.monotonic()-start,3),**fields)
        with journal.open("a") as h:
            h.write(json.dumps(event)+"\n")
        if kind!="visit" or fields["visit"]%30==0 or fields["visit"]<=3:
            print("FIELD",json.dumps(event),flush=True)
    best=original()
    text,initial=checked(best)
    if initial["ccx"]!=44 or initial["qubits"]!=36:
        raise ValueError("unexpected calibration")
    def archive(terms,text,data):
        key=data["sha256"][:16]
        (out/(key+".kmx")).write_text(text)
        (out/(key+".json")).write_text(json.dumps(terms)+"\n")
    archive(best,text,initial)
    log("open",initial=initial,search_seconds=seconds,steps_per_visit=steps_per_visit,
        seeds=[41,271,997],plateaus=[5000,30000,95000],growth_caps=[3,7,12])
    best_cost=(len(best),initial["cx"])
    islands=[Walk(best,random.Random(seed)) for seed in (41,271,997)]
    plateaus=[5000,30000,95000]
    caps=[3,7,12]
    ages=[0,0,0]
    total=visit=0
    while time.monotonic()-start < seconds or visit==0:
        slot=visit%len(islands)
        walk=islands[slot]
        imports=pluses=0
        parent=best_cost
        for _ in range(steps_per_visit):
            if not walk.flip():
                walk.plus_km()
                pluses+=1
            ages[slot]+=1
            if ages[slot]>=plateaus[slot] and len(walk)<=best_cost[0]+2:
                walk.plus_km()
                pluses+=1
                ages[slot]=0
            if len(walk)<best_cost[0]:
                cand=list(map(tuple,walk.terms.values()))
                text,metrics=checked(cand)
                archive(cand,text,metrics)
                best,best_cost=cand,(len(cand),metrics["cx"])
                log("record",slot=slot,visit=visit+1,metrics=metrics)
            if len(walk)>best_cost[0]+caps[slot]:
                walk=Walk(best,walk.rng)
                ages[slot]=0
                imports+=1
        islands[slot]=walk
        # When equal in rank, select shorter linear wiring at a visit boundary.
        if len(walk)==best_cost[0]:
            cand=list(map(tuple,walk.terms.values()))
            cx=2*sum(sum(v.bit_count()-1 for v in t) for t in cand)
            if cx<best_cost[1]:
                text,metrics=checked(cand)
                archive(cand,text,metrics)
                best,best_cost=cand,(len(cand),metrics["cx"])
                log("record",slot=slot,visit=visit+1,metrics=metrics)
        total+=steps_per_visit
        visit+=1
        log("visit",visit=visit,slot=slot,steps_total=total,starting_record=parent,
            current_terms=len(walk),best=best_cost,plus_moves=pluses,imports=imports)
    text,metrics=checked(best)
    log("closed",steps=total,visits=visit,metrics=metrics)
    (out/"summary.json").write_text(json.dumps(dict(steps=total,visits=visit,metrics=metrics,
        events_sha256=hashlib.sha256(journal.read_bytes()).hexdigest()),indent=2)+"\n")
