#!/usr/bin/env python3
"""Resolve explicit Kou aliases only; the AI handles semantic intent and permissions."""
import argparse, json, re, unicodedata
from pathlib import Path
REG=Path(__file__).resolve().parents[1]/'references'/'commands.json'
def norm(s): return unicodedata.normalize('NFKC',s).casefold()
def resolve(text, active=False):
    routes=json.loads(REG.read_text(encoding='utf-8'))['routes']
    aliases={}
    for row in routes:
        for value in [row['command']]+['/Kou_'+a for a in row['aliases']]:
            key=norm(value)
            if key in aliases and aliases[key]['id']!=row['id']:
                raise ValueError('duplicate aliases: '+key)
            aliases[key]=row
    inp=norm(text.strip())
    # A quoted example is not an instruction; if it is significant, defer to context.
    quoted=bool(re.search(r'["`「『“”]',inp))
    head=re.match(r'^\s*(?:使用\s*\$kou-flow\s*)?(/kou(?:_[\w\-]+)?)(?=$|[\s,，。:：!?！？、;；])',inp)
    if head:
        key=head[1]
        if key not in aliases: return {'status':'unknown','command':key,'action':'AI infer real intent or ask one clarification'}
        row=aliases[key]
        # Exact route is a suggestion, never a permission or script execution.
        tail=inp[head.end():]
        if re.search(r'/kou(?:_[\w\-]+)?',tail): return {'status':'context','reason':'multiple commands or quoted examples; interpret sequence and intent'}
        return {'status':'explicit','id':row['id'],'command':row['command'],'reference':row['reference'],'mode':'continue' if key=='/kou_go' else 'rush' if row['id']=='rush' else 'navigate' if row['id']=='navigate' else 'task','action':'check user intent and authorization'}
    if active and inp in ('go','go go','gogo','繼續','继续'):
        return {'status':'active-alias','id':'navigate','command':'/Kou_Go','reference':'references/session.md','mode':'continue','action':'check current task, latest recommendation, and authorization; no action on ambiguity'}
    if active and inp in ('rush','rush rush','rushrush','衝','沖','冲','衝衝','沖沖','冲冲','swarm'):
        row=next(r for r in routes if r['id']=='rush')
        return {'status':'active-alias','id':'rush','command':row['command'],'reference':row['reference'],'mode':'rush','action':'check current goal, budget, actual tools and authorization; clarify only if no useful context'}
    if active and inp in ('犯錯','犯错'):
        row=next(r for r in routes if r['id']=='evolve')
        return {'status':'active-alias','id':'evolve','command':row['command'],'reference':row['reference'],'action':'check current task, actual error evidence and authorization; do not infer a fault from ordinary text'}
    if active and inp in ('token','省token','節流','省額度'):
        row=next(r for r in routes if r['id']=='economy')
        return {'status':'active-alias','id':row['id'],'command':row['command'],'reference':row['reference'],'action':'check current task and intent'}
    if quoted: return {'status':'context','reason':'quoted language is not direct invocation'}
    return {'status':'semantic','action':'AI choose most relevant skill from context; do not auto-execute on keyword alone'}
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('text');p.add_argument('--active',action='store_true')
    a=p.parse_args()
    print(json.dumps(resolve(a.text,a.active),ensure_ascii=False,indent=2))
