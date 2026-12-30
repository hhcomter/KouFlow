#!/usr/bin/env python3
"""Resolve explicit Kou aliases only; the AI handles semantic intent and permissions."""
import argparse, json, re, unicodedata
from pathlib import Path
from chain import resolve_chain, route_mode, route_reference
REG=Path(__file__).resolve().parents[1]/'references'/'commands.json'
def norm(s): return unicodedata.normalize('NFKC',s).casefold()
def context_reason(prefix, tail):
    # Distinguish referring to a command and stopping work from a task that
    # happens to mention "stop conditions" or "don't change the UI".
    before=prefix.strip(" \t,，。:：!?！？、;；")
    after=tail.strip(" \t,，。:：!?！？、;；")
    stop=r"(?:先)?(?:不要(?:再)?(?:執行|执行|做|用|跑)|别(?:再)?(?:執行|执行|做|用|跑)|別(?:再)?(?:執行|执行|做|用|跑)|停止|暫停|暂停|取消|不用|先不要|先不做|不執行|不执行)"
    english_stop=r"(?:do not(?:\s+(?:run|execute|use|do))?|don't(?:\s+(?:run|execute|use|do))?|stop|pause|cancel|no need to run)"
    if re.fullmatch(stop,before) or re.match(r"^"+stop+r"(?:$|[，,。!！\s])",after) or re.fullmatch(english_stop,before) or re.match(r"^"+english_stop+r"(?:$|[.!?,\s])",after):
        return "stop or negated command; do not infer permission"
    if re.match(r"^(?:是什麼|是什么|是什麼意思|是啥|怎麼用|怎么用|如何使用|是(?:個|个)?例子|只是(?:個|个)?例子|是(?:個|个)?指令|如何用)",after):
        return "command discussion; interpret intent"
    if re.fullmatch(r"(?:什麼是|什么是|怎麼用|怎么用|如何使用|幫我說明|帮我说明|只要解釋|只要解释|解釋|解释|說明|说明|what is|explain|how to use|how do i use)",before):
        return "command discussion; interpret intent"
    if re.search(r"(?:^|\s)(?:get|post|put|patch|delete|head|options|curl|wget|cd|ls|cat|type|dir|mkdir|rmdir|rm)\s*$",before):
        return "possible shell or HTTP path; interpret context"
    return None

def resolve(text, active=False):
    composed=resolve_chain(text)
    if composed is not None:
        if composed.get('status')=='chain' and composed.get('goal'):
            reason=context_reason('',norm(composed['goal']))
            if reason:
                return {'status':'context','reason':reason}
        return composed
    registry=json.loads(REG.read_text(encoding='utf-8'))
    routes=registry['routes']
    modifiers=registry.get('modifiers',[])
    aliases={}
    for row in routes+modifiers:
        for value in [row['command']]+['/Kou_'+a for a in row['aliases']]:
            key=norm(value)
            if key in aliases and aliases[key]['id']!=row['id']:
                raise ValueError('duplicate aliases: '+key)
            aliases[key]=row
    inp=norm(text.strip())
    # A quoted example is not an instruction; if it is significant, defer to context.
    quoted=bool(re.search(r'["`「『“”]',inp))
    head=re.match(r'^\s*(?:使用\s*\$kou-flow\s*)?(/kou(?:_[\w\-]+)?)(?=$|[\s,，。:：!?！？、;；])',inp)
    bare=inp.rstrip('!.。').strip()
    if bare in ('kou','kou流'):
        row=aliases['/kou']
        return {'status':'explicit','id':row['id'],'command':row['command'],'reference':row['reference'],'mode':'navigate','action':'check user intent and authorization'}
    command=head
    prefix=""
    if not head:
        # Natural feedback can append an explicit command, including Chinese
        # without a space. Never interpret a URL/path segment as a command.
        postfix=re.search(r'(/kou(?:_[\w\-]+)?)(?=[\s,，。:：!?！？、;；]*$)',inp)
        if postfix and postfix.start()>0:
            prefix=inp[:postfix.start()]
            separated=prefix[-1].isspace() or prefix[-1] in ",，。:：!?！？、;；"
            cjk=bool(re.search(r'[\u3400-\u9fff\uf900-\ufaff\u3040-\u30ff]$',prefix))
            token=prefix.split()[-1] if prefix.split() else ""
            attached_path=not prefix[-1].isspace() and ("/" in token or "\\" in token or bool(re.fullmatch(r"[a-z]:",token)) or ":" in token[:-1] or "." in token[:-1])
            if (separated or cjk) and not attached_path:
                meta=bool(re.search(r'(?:舉例|举例|範例|范例|示例|引用|教我(?:如何|怎麼|怎么)?(?:用|使用)|如何使用|怎麼用|怎么用|指令|命令|用法|語法|语法)',prefix))
                if quoted or meta:
                    return {'status':'context','reason':'example, quoted language, or command discussion; interpret intent'}
                command=postfix
    if command:
        key=command[1]
        tail=inp[command.end():]
        reason=context_reason(prefix,tail)
        if reason:
            return {'status':'context','reason':reason}
        if key not in aliases: return {'status':'unknown','command':key,'action':'AI infer real intent or ask one clarification'}
        row=aliases[key]
        # Exact route is a suggestion, never a permission or script execution.
        tail=inp[command.end():]
        if re.search(r'/kou(?:_[\w\-]+)?',prefix+tail): return {'status':'context','reason':'multiple commands or quoted examples; interpret sequence and intent'}
        mode=route_mode(row,key,'more' if row['id']=='more' else 'continue' if key=='/kou_go' else 'rush' if row['id']=='rush' else 'navigate' if row['id']=='navigate' else 'task')
        action='check user intent and authorization'
        if mode in ('distill','market') and tail.strip()=='?':
            return {'status':'context','reason':'command question; interpret intent'}
        if mode=='distill':
            action+='; summarize evidenced reusable lessons and proposed improvements only; do not modify the installed Skill or publish'
        if mode=='market':
            action+='; identify topic and source/target markets, research actual evidence with scope, localize and validate; report uncertainty'
        return {'status':'explicit','id':row['id'],'command':row['command'],'reference':route_reference(row,mode),'mode':mode,'action':action}
    if active:
        for modifier in modifiers:
            if bare in {norm(a) for a in modifier["aliases"]}:
                return {'status':'active-alias','id':modifier['id'],'command':modifier['command'],'reference':modifier['reference'],'mode':'more','action':'temporarily strengthen the current stage or one bounded round using available authorized capability; not a permanent budget change'}
    if active and bare in ('go','go go','gogo','繼續','继续'):
        return {'status':'active-alias','id':'navigate','command':'/Kou_Go','reference':'references/session.md','mode':'continue','action':'check current task, latest recommendation, and authorization; no action on ambiguity'}
    if active and bare in ('rush','rush rush','rushrush','衝','沖','冲','衝衝','沖沖','冲冲','swarm'):
        row=next(r for r in routes if r['id']=='rush')
        return {'status':'active-alias','id':'rush','command':row['command'],'reference':row['reference'],'mode':'rush','action':'check current goal, budget, actual tools and authorization; clarify only if no useful context'}
    if active:
        row=next(r for r in routes if r['id']=='evolve')
        if route_mode(row,bare)=='distill':
            return {'status':'active-alias','id':row['id'],'command':row['command'],'reference':row['reference'],'mode':'distill','action':'check current work, evidence and authorization; summarize reusable lessons and proposed improvements only; do not modify the installed Skill or publish'}
    if active:
        row=next(r for r in routes if r['id']=='research')
        if route_mode(row,bare)=='market':
            return {'status':'active-alias','id':row['id'],'command':row['command'],'reference':route_reference(row,'market'),'mode':'market','action':'check current topic, source and target markets, evidence and authorization; do not infer missing jurisdiction'}
    if active and bare in ('犯錯','犯错'):
        row=next(r for r in routes if r['id']=='evolve')
        return {'status':'active-alias','id':'evolve','command':row['command'],'reference':row['reference'],'action':'check current task, actual error evidence and authorization; do not infer a fault from ordinary text'}
    if active and bare in ('token','省token','節流','节流','省額度','省额度'):
        row=next(r for r in routes if r['id']=='economy')
        return {'status':'active-alias','id':row['id'],'command':row['command'],'reference':row['reference'],'action':'check current task and intent'}
    if quoted: return {'status':'context','reason':'quoted language is not direct invocation'}
    return {'status':'semantic','action':'AI choose most relevant skill from context; do not auto-execute on keyword alone'}
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('text');p.add_argument('--active',action='store_true')
    a=p.parse_args()
    print(json.dumps(resolve(a.text,a.active),ensure_ascii=False,indent=2))
