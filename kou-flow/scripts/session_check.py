#!/usr/bin/env python3
"""Optional read-only guard for Go recommendations and distill cooldown.

Checks caller-supplied context; cannot observe an AI host, discover task
identity, enforce user consent, or make a stopped task runnable.
"""
import json
import math
import sys

IDENTITY_FIELDS = ("session", "project", "goal", "revision")


def result(action, reason):
    return {"action": action, "reason": reason, "authorizes_actions": False}


def known(value):
    return isinstance(value, str) and bool(value.strip())


def check_go(state, current):
    if not isinstance(state, dict) or not isinstance(current, dict):
        return result("refresh", "missing_or_invalid_context")
    if current.get("context_confirmed") is not True:
        return result("refresh", "unconfirmed_context")
    for field in IDENTITY_FIELDS:
        saved, live = state.get(field), current.get(field)
        if not known(saved) or not known(live) or saved != live:
            return result("refresh", f"{field}_unknown_or_changed")
    if "deadline" in state or "reserve_seconds" in state or "now" in current:
        deadline, now, reserve = state.get("deadline"), current.get("now"), state.get("reserve_seconds", 0)
        def numeric(value):
            return isinstance(value, (int,float)) and not isinstance(value,bool) and math.isfinite(value)
        if not all(numeric(v) for v in (deadline,now,reserve)) or reserve<0:
            return result("refresh","invalid_time_budget")
        if now>=deadline:
            return result("refresh","deadline_expired")
        if deadline-now<=reserve:
            return result("refresh","deadline_reserve")
    status = state.get("status")
    if status == "in_progress":
        return result("resume", "continue_current_goal_only")
    if status == "ready" and known(state.get("route")):
        return result("advance", "one_round_only")
    return result("refresh", "no_current_recommendation")


def check_distill(state, current):
    """Advisory cooldown over completed rounds in the same verified project."""
    if not isinstance(state,dict) or not isinstance(current,dict) or current.get("context_confirmed") is not True:
        return result("refresh","unknown_distill_context")
    project=state.get("project")
    if not known(project) or project!=current.get("project"):
        return result("refresh","distill_project_unknown_or_changed")
    round_no=state.get("completed_round")
    last=state.get("last_distill_round")
    if (type(round_no) is not int or round_no<1 or "last_distill_round" not in state
            or (last is not None and (type(last) is not int or not 1<=last<=round_no))):
        return result("refresh","invalid_distill_round_history")
    if current.get("new_evidence") is not True:
        return result("skip","no_new_reusable_evidence")
    if last is not None and round_no-last<3:
        return result("defer","three_completed_round_cooldown")
    return result("distill","eligible_only_record_after_real_completion")


def main():
    try:
        data = json.load(sys.stdin)
        if not isinstance(data, dict):
            raise ValueError("expected JSON object")
        outcome = (check_distill if data.get("mode")=="distill" else check_go)(data.get("state"), data.get("current"))
    except (ValueError, TypeError, OSError):
        outcome = result("refresh", "invalid_json")
    print(json.dumps(outcome, ensure_ascii=False))
    return 0 if outcome["action"] in ("advance", "resume", "distill") else 1


if __name__ == "__main__":
    sys.exit(main())
