"""Conservative composable Kou command router. It never executes work or grants permission.

Use an explicit /Kou anchor and whitespace-separated registry commands, e.g.
  /kou <research> rush <plan> go: <human goal>
A colon separates the optional free-form goal. Ordinary single-command syntax
is left to route.py. Rush attaches to the nearest preceding substantive stage
or the next stage if first. More is prefix-only for the next stage, or all
stages of the current chain if prefixed by all. Go is terminal and bounded.
"""
import json
import re
import unicodedata
from pathlib import Path

REG=Path(__file__).resolve().parents[1]/"references"/"commands.json"
ACTION=("Check the current goal, scope, latest authorization, and actual capabilities "
        "before each ordered stage; if no goal exists, ask once. Reuse evidence; "
        "stop on cancellation, necessary blockers or changed authorization. "
        "Rush is only a bounded stage modifier, never recursive fan-out. "
        "More is temporary effort, never a permanent profile or paid quota change. "
        "Distill proposes reusable lessons only, not a Skill edit. Go accepts one bounded iteration only; never infer permissions from a chain.")


def norm(value):
    return unicodedata.normalize("NFKC",value).casefold()


def route_mode(row, token, default="task"):
    """Read a command-specific submode from the canonical registry."""
    key=norm(token)
    if not key.startswith("/kou"):
        key="/kou_"+key
    return next((mode for command,mode in row.get("modes",{}).items()
                 if norm(command)==key),default)


def route_reference(row, mode):
    return row.get("mode_references",{}).get(mode,row["reference"])


def context(reason):
    return {"status":"context","reason":reason,
            "action":"Interpret the user's actual intent; do not blindly run any chain."}


def registry():
    raw=json.loads(REG.read_text(encoding="utf-8"))
    table={}
    def add(name,row,kind):
        key=norm(name)
        item=(row,kind)
        if key in table and (table[key][0]["id"],table[key][1])!=(row["id"],kind):
            raise ValueError("Conflicting Kou chain alias: "+key)
        table[key]=item
    for row in raw["routes"]:
        if row["id"]=="navigate":
            # /Kou is a chain entry marker. Registry aliases, currently Go,
            # represent bounded continuation rather than a navigation stage.
            for alias in row["aliases"]:
                add(alias,row,"go")
                add("/Kou_"+alias,row,"go")
            continue
        kind="modifier" if row["id"]=="rush" else "stage"
        command=row["command"]
        add(command,row,kind)
        add(command.split("_",1)[1],row,kind)
        for alias in row["aliases"]:
            add(alias,row,kind)
            add("/Kou_"+alias,row,kind)
    for row in raw.get("modifiers",[]):
        if row["id"]!="more":
            continue
        add(row["command"],row,"modifier")
        for alias in row["aliases"]:
            add(alias,row,"modifier")
            add("/Kou_"+alias,row,"modifier")
    return table


def resolve_chain(text):
    """Return None for ordinary non-chains, or an advisory chain/context dict."""
    if not isinstance(text,str):
        return None
    raw=text.strip()
    # Preserve goal spelling/case; normalize command tokens independently.
    pieces=re.split(r"[:\uff1a]",raw,maxsplit=1)
    command_head=norm(pieces[0]).split()
    goal=pieces[1].strip() if len(pieces)==2 else None
    if command_head[:2]==["\u4f7f\u7528","$kou-flow"]:
        command_head=command_head[2:]
    elif command_head[:1]==["$kou-flow"]:
        command_head=command_head[1:]
    if not command_head:
        return None
    first=command_head[0]
    if not re.fullmatch(r"/kou(?:_[\w\-]+)?",first):
        return None
    anchor=first=="/kou"
    tokens=command_head[1:] if anchor else command_head
    if not tokens:
        return None
    table=registry()
    all_tokens={"all","\u5168\u90e8"}
    known=[token in table or token in all_tokens for token in tokens]
    # Do not intercept ordinary '/Kou_task <free-form task>'. The explicit
    # anchor is the user's opt-in for a structured chain.
    if not anchor and (len(tokens)<2 or not (any(known[1:]) or
                       any(t.startswith("/kou") for t in tokens[1:]))):
        return None
    if anchor and not any(known) and not any(t.startswith("/kou_") for t in tokens):
        return None
    if not all(known):
        return context("Unrecognized, quoted, path-like, instructional or ambiguous chain token; separate a free-form goal with a colon")
    if goal is not None:
        if not goal:
            return context("Missing goal after colon")
        lower_goal=norm(goal)
        # Clear task cancellation, deliberate non-execution, or a command
        # discussion is not a request to execute the chain. Do not mistake
        # ordinary project constraints ('do not change UI') for cancellation.
        if re.match(r"^(?:\u5148)?(?:\u505c\u6b62|\u6682\u505c|\u66ab\u505c|\u53d6\u6d88|\u5148\u5225\u57f7\u884c|\u5148\u522b\u6267\u884c|\u4e0d\u8981(?:\u57f7\u884c|\u6267\u884c|\u555f\u52d5|\u542f\u52a8)|do not (?:run|execute|start)|don't (?:run|execute|start)|stop\b|cancel\b)",lower_goal):
            return context("Cancellation or non-execution request overrides command chain")
        if re.search(r"/kou(?:_[\w\-]+)?",lower_goal):
            return context("Goal contains an additional command or command-like path; interpret before action")
    steps=[]
    pending=set()
    all_more=False
    index=0
    while index<len(tokens):
        token=tokens[index]
        if token in all_tokens:
            # Global scope is deliberately explicit and decided before any
            # stages; never retroactively expand effort or change a profile.
            if (steps or "more" in pending or all_more or index+1>=len(tokens)
                    or tokens[index+1] not in table
                    or table[tokens[index+1]][0]["id"]!="more"):
                return context("All must immediately precede More before the first stage")
            all_more=True
            index+=2
            continue
        row,kind=table[token]
        if kind=="go":
            if index!=len(tokens)-1:
                return context("Go must occur at most once and only at the end")
            if pending-{"more"}:
                return context("Rush needs a substantive stage before Go")
            if all_more and not steps:
                return context("All More needs a substantive stage, not an unscoped round")
            steps.append({"id":"navigate","command":"/Kou_Go","mode":"continue",
                          "rush":False,"more":all_more or "more" in pending})
            pending.clear()
        elif kind=="modifier":
            modifier=row["id"]
            if modifier=="more":
                # Prefix only. Repeated synonyms are idempotent.
                pending.add("more")
            elif steps:
                stage=steps[-1]
                if stage["mode"] not in ("task","distill","market"):
                    return context("A modifier cannot change a completed Go")
                if stage["rush"]:
                    return context("Repeated Rush cannot spawn another wave on the same stage")
                stage["rush"]=True
            else:
                if "rush" in pending:
                    return context("Repeated Rush cannot spawn another wave on the same stage")
                pending.add("rush")
        else:
            use_more=all_more or "more" in pending
            if use_more and row["id"]=="economy":
                return context("More and economy conflict on the same stage")
            step={"id":row["id"],"command":row["command"],"mode":route_mode(row,token),
                  "rush":"rush" in pending,"more":use_more}
            reference=route_reference(row,step["mode"])
            if reference!=row["reference"]:
                step["reference"]=reference
            steps.append(step)
            pending.clear()
        index+=1
    if pending:
        if pending=={"more"} and not steps and not all_more:
            # Explicit standalone More: temporary current-round modifier,
            # never Go. A trailing More after a stage is ambiguous.
            row=table[tokens[0]][0]
            steps.append({"id":"more","command":row["command"],"mode":"modifier",
                          "rush":False,"more":True})
        elif pending=={"rush"} and len(tokens)==1:
            return None
        else:
            return context("Modifier chain needs a following substantive stage")
    if all_more and not steps:
        return context("All More needs a bounded chain of substantive stages")
    if not steps:
        return None
    return {"status":"chain","steps":steps,"goal":goal,"action":ACTION}
