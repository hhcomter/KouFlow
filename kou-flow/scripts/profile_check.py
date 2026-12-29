#!/usr/bin/env python3
"""Validate a supplied profile against its recorded capabilities (not live service access)."""
import json,sys
from pathlib import Path
ROLES={'research','plan','build','debug','review','verify','compare','handoff_evolve'}
MODES={'economy','balanced','max'}
EFFORTS={'none','minimal','low','medium','high','xhigh','max','ultra','inherit'}
def validate(p):
    e=[]
    if not isinstance(p,dict):return ['profile must be object']
    if p.get('schema_version')!=1:e.append('schema_version must be 1')
    if p.get('budget') not in MODES:e.append('unsupported budget')
    if not isinstance(p.get('platform'),str) or not p['platform'].strip():e.append('platform required')
    if not isinstance(p.get('confirmed'),bool):e.append('confirmed must be boolean')
    c=p.get('capabilities')
    if not isinstance(c,dict):return e+['capabilities required']
    for k in ['tools','subagents','fast']:
        if c.get(k) not in (True,False,'unknown'):e.append(k+' must be true, false or unknown')
    known={}
    models=c.get('models')
    if not isinstance(models,list):return e+['models must be list']
    for m in models:
        if not isinstance(m,dict) or not isinstance(m.get('id'),str) or not m['id'] or not isinstance(m.get('efforts'),list) or not all(x in EFFORTS-{'inherit'} for x in m['efforts']) or not isinstance(m.get('fast'),bool):
            e.append('invalid model record');continue
        if m['id'] in known:e.append('duplicate model '+m['id'])
        known[m['id']]=m
    roles=p.get('roles')
    if not isinstance(roles,dict) or set(roles)!=ROLES:return e+['roles must match the eight named role keys']
    for name,v in roles.items():
        if not isinstance(v,dict):e.append(name+': invalid');continue
        model,effort,fast=v.get('model'),v.get('effort'),v.get('fast')
        if not isinstance(model,str) or effort not in EFFORTS or not isinstance(fast,bool):
            e.append(name+': invalid model/effort/fast');continue
        if model in ('inherit','tool'):
            if effort!='inherit':e.append(name+': inherit/tool cannot claim a specific effort')
            if fast:e.append(name+': inherit/tool cannot claim Fast')
        elif model not in known:e.append(name+': unavailable or unconfirmed model '+model)
        else:
            if effort!='inherit' and effort not in known[model]['efforts']:e.append(name+': unsupported effort')
            if fast and (not known[model]['fast'] or c.get('fast') is not True):e.append(name+': Fast not confirmed')
    return e
if __name__=='__main__':
    try:
        p=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
        errors=validate(p)
    except (OSError,ValueError,IndexError,TypeError) as exc: errors=[str(exc)]
    print(json.dumps({'valid':not errors,'errors':errors,'live_capability_verified':False},ensure_ascii=False,indent=2));sys.exit(bool(errors))
