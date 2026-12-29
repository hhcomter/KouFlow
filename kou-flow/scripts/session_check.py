#!/usr/bin/env python3
"""Optional read-only guard for an existing Go recommendation.

Checks caller-supplied context; cannot observe an AI host, discover task
identity, enforce user consent, or make a stopped task runnable.
"""
import json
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
    status = state.get("status")
    if status == "in_progress":
        return result("resume", "continue_current_goal_only")
    if status == "ready" and known(state.get("route")):
        return result("advance", "one_round_only")
    return result("refresh", "no_current_recommendation")


def main():
    try:
        data = json.load(sys.stdin)
        if not isinstance(data, dict):
            raise ValueError("expected JSON object")
        outcome = check_go(data.get("state"), data.get("current"))
    except (ValueError, TypeError, OSError):
        outcome = result("refresh", "invalid_json")
    print(json.dumps(outcome, ensure_ascii=False))
    return 0 if outcome["action"] in ("advance", "resume") else 1


if __name__ == "__main__":
    sys.exit(main())
