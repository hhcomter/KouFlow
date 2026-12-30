#!/usr/bin/env python3
"""Collect documented Codex exec JSONL thread totals; never estimate tokens.
Supply complete logs in chronological order, including every resume/worker.
Counter resets or missing completion => unknown. Do not mix with other totals.
"""
import argparse,json
from pathlib import Path

KEYS=("input_tokens","output_tokens","cached_input_tokens","reasoning_output_tokens","cache_write_input_tokens")
def valid(n):
    return isinstance(n,int) and not isinstance(n,bool) and n>=0

def summarize_logs(logs):
    totals={}
    def unknown(reason):
        return dict(usage_complete=False,reason=reason,calls=[],**{k:None for k in (*KEYS,"total_tokens","uncached_input_tokens")})
    for events in logs:
        thread=None
        completed=False
        started=0
        finished=0
        for e in events:
            if not isinstance(e,dict):return unknown("malformed event")
            kind=e.get("type")
            if kind=="thread.started":
                value=e.get("thread_id")
                if not isinstance(value,str) or not value or (thread is not None and thread!=value):
                    return unknown("invalid or mixed thread id")
                thread=value
            elif kind=="turn.started":
                started+=1
            elif kind=="turn.failed":
                return unknown("failed turn; partial usage not reliable")
            elif kind=="turn.completed":
                finished+=1
                u=e.get("usage")
                if thread is None or not isinstance(u,dict):
                    return unknown("missing thread or usage")
                if not all(valid(u.get(k)) for k in KEYS[:2]):
                    return unknown("missing input/output counter")
                if any(k in u and not valid(u[k]) for k in KEYS):
                    return unknown("invalid usage counter")
                if u.get("cached_input_tokens",0)>u["input_tokens"] or u.get("reasoning_output_tokens",0)>u["output_tokens"]:
                    return unknown("invalid usage subset")
                old=totals.get(thread,{})
                if any(k in old and k in u and u[k]<old[k] for k in KEYS):
                    return unknown("cumulative counter decreased; reset or unordered log")
                totals[thread]={k:u[k] for k in KEYS if k in u}
                completed=True
            elif kind=="error":
                # An error may be a failed transport attempt without token usage.
                return unknown("error event; usage completeness unverified")
        if not completed or (started and started!=finished):
            return unknown("missing turn completion")
    if not totals:return unknown("no complete logs")
    result={"usage_complete":True,"calls":[{"id":t,"role":"main","source":"Codex JSONL final documented thread total",**u} for t,u in totals.items()]}
    for k in KEYS:
        result[k]=sum(u[k] for u in totals.values()) if all(k in u for u in totals.values()) else None
    result["total_tokens"]=result["input_tokens"]+result["output_tokens"]
    result["uncached_input_tokens"]=None if result["cached_input_tokens"] is None else result["input_tokens"]-result["cached_input_tokens"]
    return result

def read_events(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8-sig").splitlines() if line.strip()]

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("logs",nargs="+",type=Path)
    a=p.parse_args()
    try:
        r=summarize_logs([read_events(x) for x in a.logs])
    except (OSError,ValueError) as ex:
        p.error(str(ex))
    print(json.dumps(r,indent=2))
    raise SystemExit(0 if r["usage_complete"] else 2)

