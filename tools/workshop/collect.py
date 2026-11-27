"""Collect pinned Kaggle editions and independently rebuild selected recorded circuits."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import time

from tools.workshop.circuits import Design, compile_design, panels, screen
from tools.workshop.field import checked
from tools.workshop.search import save, utc

ARMS = ("control", "inheritance", "council", "field")
TERMINAL_FAILURES = {"ERROR","FAILED","CANCELED","CANCELLED","CANCEL_ACKNOWLEDGED"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit(folder, arm):
    summary=json.loads((folder/"summary.json").read_text())
    journal=folder/"events.jsonl"
    with journal.open("rb") as handle:
        digest=hashlib.file_digest(handle,"sha256").hexdigest()
    require(digest==summary["events_sha256"],"journal checksum mismatch")
    rows=[json.loads(line) for line in journal.read_text().splitlines()]
    require(rows[0]["kind"]=="open" and rows[-1]["kind"]=="closed","incomplete journal")
    require(all(a["elapsed_s"]<=b["elapsed_s"] for a,b in zip(rows,rows[1:])),"event order mismatch")
    report=dict(arm=arm, start=rows[0]["utc"], finish=rows[-1]["utc"], journal_sha256=digest)
    if arm=="field":
        visits=[r for r in rows if r["kind"]=="visit"]
        require(len(visits)==summary["visits"],"missing visits")
        for i,row in enumerate(visits,1):
            require((row["visit"],row["slot"],row["steps_total"])==
                    (i,(i-1)%3,i*rows[0]["steps_per_visit"]),"bad walk counters")
        require(visits[-1]["steps_total"]==summary["steps"]==rows[-1]["steps"],"step total mismatch")
        records=[rows[0]["initial"]]+[r["metrics"] for r in rows if r["kind"]=="record"]
        for metric in records:
            stem=metric["sha256"][:16]
            src,data=checked(json.loads((folder/f"{stem}.json").read_text()))
            require(data==metric and src==(folder/f"{stem}.kmx").read_text(),"field circuit replay mismatch")
        require(records[-1]==summary["metrics"]==rows[-1]["metrics"],"field close mismatch")
        return dict(report,steps=summary["steps"],visits=len(visits),initial=records[0],final=records[-1])
    counts=Counter(r["kind"] for r in rows)
    require(summary["counts"]==dict(counts) and summary["arm"]==rows[0]["arm"]==arm,"wrong edition totals")
    ds=[r for r in rows if r["kind"]=="design"]
    require(len(ds)==rows[-1]["trials"],"wrong trial count")
    known={Design(14,37).key()}
    designs={}
    for i,event in enumerate(ds,1):
        s=event["spec"]
        d=Design(s["j"],s["steps"],tuple(tuple(t) for t in s["terms"]))
        require(event["trial"]==i and d.key()==event["key"] and d.key() not in known,"bad trial or duplicate")
        require(set(event["parents"])<=known,"unknown parent")
        if event["logits"] is not None:
            require(d.key()==event["menu"][event["logits"].index(max(event["logits"]))] or
                    max(event["logits"])-event["logits"][event["menu"].index(d.key())]<=0.00001,
                    "model choice does not match logits")
        known.add(d.key())
        designs[d.key()]=(d,event)
    board=panels(summary["seed"],768)
    for i in sorted({0,len(ds)//2,len(ds)-1}):
        s=ds[i]
        c=compile_design(designs[s["key"]][0])
        again=screen(c,board,"random",summary["seed"])
        prior=s["reading"]
        require(again.keys()==prior.keys() and all(
            math.isclose(v,prior[k],rel_tol=1e-12,abs_tol=1e-12) if isinstance(v,float)
            else v==prior[k] for k,v in again.items()),"sampled gate replay disagrees")
    for event in (r for r in rows if r["kind"]=="promotion"):
        c=compile_design(designs[event["key"]][0])
        require(c[1]==event["digest"] and c[0]==(folder/(c[1][:16]+".kmx")).read_text(),
                "promotion digest or saved gates differ")
    official=[]
    for path in sorted(folder.glob("official-*.json")):
        receipt=json.loads(path.read_text())
        sha=receipt["sha256"]
        data=(folder/(sha[:16]+".kmx")).read_bytes()
        require(hashlib.sha256(data).hexdigest()==sha,"official receipt artifact mismatch")
        events=[r for r in rows if r["kind"]=="official_result" and r["digest"]==sha]
        require(all(any(all(e.get(k)==v for k,v in result.items()) for e in events)
                    for result in receipt["results"]),"receipt disagrees with official-result events")
        passed=({r["salt"] for r in receipt["results"]}=={"","involute-workshop-second-salt"}
                and all(r.get("status")=="PASS" and float(r.get("score") or 0)>0 for r in receipt["results"]))
        official.append(dict(**receipt,passed_both=passed))
    return dict(report,designs=len(ds),tests=counts["test"],actors=dict(Counter(r["actor"] for r in ds)),
           best_sampled=rows[-1]["contender"],official=official,official_errors=counts["official_error"])


def collect(out, owner, watch):
    from kaggle import api
    from requests.exceptions import ConnectionError, HTTPError, Timeout

    out.mkdir(parents=True,exist_ok=True)
    completed={}
    while True:
        for arm in ARMS:
            if arm in completed:
                continue
            ref=f"{owner}/involute-circuit-world-{arm}/1"
            try:
                status=api.kernels_status(ref)
            except (ConnectionError, Timeout, HTTPError) as exc:
                if not watch:
                    raise
                print(utc(),ref,"status read failed",type(exc).__name__,flush=True)
                continue
            state=status.status.name
            target=out/arm
            target.mkdir(exist_ok=True)
            save(target/"status.json",dict(ref=ref,state=state,at=utc(),message=status.failure_message))
            if state in TERMINAL_FAILURES:
                completed[arm]={"status":state,"ref":ref,"message":status.failure_message}
            if state=="COMPLETE":
                page=None
                try:
                    while True:
                        _,page=api.kernels_output(ref,str(target),file_pattern=r"(^|/)workshop/.*",force=True,
                                                  page_token=page,page_size=100)
                        if not page:
                            break
                except (ConnectionError, Timeout, HTTPError) as exc:
                    if not watch:
                        raise
                    print(utc(),ref,"output read failed",type(exc).__name__,flush=True)
                    continue
                folders=[p.parent for p in target.rglob("summary.json") if (p.parent/"events.jsonl").exists()]
                if not folders and watch:
                    print(utc(),ref,"waiting for completed output listing",flush=True)
                    continue
                require(len(folders)==1,"expected one complete workshop output")
                result=audit(folders[0],arm)
                completed[arm]=dict(ref=ref,status=state,**result)
                save(target/"verified.json",completed[arm])
        print(utc(),{arm:r["status"] for arm,r in completed.items()},flush=True)
        if len(completed)==len(ARMS):
            save(out/"editions.json",completed)
            inv=[a for a in ARMS[:3] if completed[a]["status"]=="COMPLETE"]
            if len(inv)==3:
                limit=min(completed[a]["designs"] for a in inv)
                comparison={}
                for a in inv:
                    journal,=out.joinpath(a).rglob("events.jsonl")
                    best=None
                    passed=0
                    with journal.open() as handle:
                        for line in handle:
                            row=json.loads(line)
                            if row["kind"]!="design" or row["trial"]>limit:
                                continue
                            cost=row["reading"]["proxy_cost"]
                            if cost is not None:
                                passed+=1
                                if best is None or cost<best["sampled_cost"]:
                                    best=dict(trial=row["trial"],key=row["key"],sampled_cost=cost)
                    comparison[a]=dict(best=best,screened_clean_and_in_tolerance=passed)
                save(out/"comparison.json",dict(equal_trials=limit, common_panel_seed=2711,
                                                metric="sampled discovery-panel cost",arms=comparison))
            return
        if not watch:
            return
        time.sleep(60)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("out",type=Path)
    p.add_argument("--owner",required=True)
    p.add_argument("--watch",action="store_true")
    a=p.parse_args(); collect(a.out,a.owner,a.watch)
