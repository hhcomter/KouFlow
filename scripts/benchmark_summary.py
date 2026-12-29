#!/usr/bin/env python3
"""Summarize manually collected, matched A/B runs without calling AI or estimating tokens."""
import argparse
import json
import math
import re
import statistics
from collections import defaultdict, Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = ("model", "reasoning", "fast", "platform", "toolset",
            "initial_hash", "followup_hash", "time_limit_seconds")


def count(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0


def known(value):
    return isinstance(value, str) and bool(value.strip()) and value.strip().lower() not in {"unknown", "unverified", "inherit"}


def resource_known(value):
    """All explicitly recorded resource values, including nested extras, must be known."""
    if isinstance(value, str):
        return known(value)
    if isinstance(value, (bool, int)):
        return True
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, list):
        return all(resource_known(item) for item in value)
    if isinstance(value, dict):
        return all(known(key) and resource_known(item) for key, item in value.items())
    return False


def settings_known(settings):
    if not isinstance(settings, dict):
        return False
    for name in ("model", "reasoning", "platform"):
        if not known(settings.get(name)):
            return False
    if not (isinstance(settings.get("fast"), bool) or settings.get("fast") == "unsupported"):
        return False
    tools = settings.get("toolset")
    if not isinstance(tools, list) or not all(known(x) for x in tools) or len(set(tools)) != len(tools):
        return False
    for name in ("initial_hash", "followup_hash"):
        if not isinstance(settings.get(name), str) or not re.fullmatch(r"[0-9a-f]{64}", settings[name]):
            return False
    return (number(settings.get("time_limit_seconds")) and settings["time_limit_seconds"] > 0
            and all(known(name) and resource_known(value)
                    for name, value in settings.items() if name not in SETTINGS))


def normalized_settings(settings):
    normalized = dict(settings)
    normalized["toolset"] = sorted(normalized["toolset"])
    # JSON comparison retains boolean versus numeric types (Python dict equality does not).
    return json.dumps(normalized, sort_keys=True, separators=(",", ":"), allow_nan=False)


def run_metrics(run):
    m = run.get("metrics") or {}
    result = {
        "wall_seconds": m.get("wall_seconds") if number(m.get("wall_seconds")) else None,
        "human_interventions": m.get("human_interventions") if count(m.get("human_interventions")) else None,
        "rework_rounds": m.get("rework_rounds") if count(m.get("rework_rounds")) else None,
        "input_tokens": None, "output_tokens": None, "total_tokens": None,
        "cached_input_tokens": None, "reasoning_output_tokens": None,
    }
    calls = m.get("calls")
    if m.get("usage_complete") is not True or not isinstance(calls, list) or not calls:
        return result
    ids = set()
    for c in calls:
        if not isinstance(c, dict) or not known(c.get("id")) or not known(c.get("source")):
            return result
        if c["id"] in ids or c.get("role") not in {"main", "child", "rework", "aggregate"}:
            return result
        ids.add(c["id"])
        if not count(c.get("input_tokens")) or not count(c.get("output_tokens")):
            return result
        for subset, parent in (("cached_input_tokens", "input_tokens"), ("reasoning_output_tokens", "output_tokens")):
            if c.get(subset) is not None and (not count(c[subset]) or c[subset] > c[parent]):
                return result
    # An aggregate is allowed only on its own, never added to its component calls.
    if any(c["role"] == "aggregate" for c in calls) and len(calls) != 1:
        return result
    if not any(c["role"] in {"main", "aggregate"} for c in calls):
        return result
    for key in ("input_tokens", "output_tokens", "cached_input_tokens", "reasoning_output_tokens"):
        if all(count(c.get(key)) for c in calls):
            result[key] = sum(c[key] for c in calls)
    result["total_tokens"] = result["input_tokens"] + result["output_tokens"]
    return result


def quality_ok(run, rubric):
    q = run.get("quality") or {}
    score = q.get("score")
    wall = run_metrics(run)["wall_seconds"]
    return (q.get("status") == "completed" and q.get("required_pass") is True
            and q.get("blind") is True and number(score)
            and rubric["min_score"] <= score <= 100 and wall is not None
            and wall <= run["settings"]["time_limit_seconds"])


def saving(a, b):
    return None if a is None or b is None or a == 0 else round((a-b)*100/a, 4)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def frozen_budgets(cases):
    if cases.get("schema_version") != 1 or not isinstance(cases.get("cases"), list):
        raise ValueError("invalid frozen case schema")
    budgets = {}
    for case in cases["cases"]:
        case_id, limit = case.get("id"), case.get("time_limit_seconds")
        if not known(case_id) or case_id in budgets or not number(limit) or limit <= 0:
            raise ValueError("invalid or duplicate frozen case budget")
        budgets[case_id] = limit
    return budgets


def summarize(data, rubrics, cases=None):
    budgets = frozen_budgets(read_json(ROOT / "evals/cases.json") if cases is None else cases)
    if data.get("schema_version") != 1 or rubrics.get("schema_version") != 1:
        raise ValueError("unsupported schema")
    rules = {}
    for r in rubrics["cases"]:
        if r["id"] in rules or not number(r["min_score"]) or r["min_score"] > 100 or not number(r["quality_margin"]) or r["quality_margin"] > 100:
            raise ValueError("invalid rubric")
        rules[r["id"]] = r
    if set(budgets) != set(rules):
        raise ValueError("frozen cases and rubrics must have the same case IDs")
    pairs = defaultdict(dict)
    for run in data["runs"]:
        case = run.get("case_id")
        trial = run.get("trial")
        arm = run.get("arm")
        if case not in rules or not count(trial) or trial == 0 or arm not in {"baseline", "kou"}:
            raise ValueError("invalid case/trial/arm")
        if arm in pairs[(case, trial)]:
            raise ValueError("duplicate run")
        pairs[(case, trial)][arm] = run
    output = []
    for (case, trial), arms in sorted(pairs.items()):
        a, b = arms.get("baseline"), arms.get("kou")
        row = {"case_id": case, "trial": trial,
               "baseline": run_metrics(a) if a else None, "kou": run_metrics(b) if b else None,
               "baseline_quality": a.get("quality") if a else None, "kou_quality": b.get("quality") if b else None,
               "status": "incomplete_pair", "token_saving_percent": None, "time_saving_percent": None}
        if a and b:
            sa, sb = a.get("settings"), b.get("settings")
            if not settings_known(sa) or not settings_known(sb):
                row["status"] = "settings_unknown"
            elif sa["time_limit_seconds"] != budgets[case] or sb["time_limit_seconds"] != budgets[case]:
                row["status"] = "case_budget_mismatch"
            elif normalized_settings(sa) != normalized_settings(sb):
                row["status"] = "settings_mismatch"
            else:
                rubric = rules[case]
                if not quality_ok(a, rubric) or not quality_ok(b, rubric) or abs(a["quality"]["score"]-b["quality"]["score"]) > rubric["quality_margin"]:
                    row["status"] = "quality_gate"
                else:
                    row["status"] = "comparable"
                    row["token_saving_percent"] = saving(row["baseline"]["total_tokens"], row["kou"]["total_tokens"])
                    row["time_saving_percent"] = saving(row["baseline"]["wall_seconds"], row["kou"]["wall_seconds"])
        output.append(row)
    token = [p["token_saving_percent"] for p in output if p["token_saving_percent"] is not None]
    elapsed = [p["time_saving_percent"] for p in output if p["time_saving_percent"] is not None]
    return {
        "schema_version": 1,
        "summary": {"pairs_seen": len(output), "case_ids_seen": sorted({p["case_id"] for p in output}),
                    "cases_defined": len(rules), "status_counts": dict(Counter(p["status"] for p in output)),
                    "token_pairs": len(token), "time_pairs": len(elapsed),
                    "median_token_saving_percent": statistics.median(token) if token else None,
                    "median_time_saving_percent": statistics.median(elapsed) if elapsed else None,
                    "note": "Exploratory paired results only; excluded and unknown metrics are not savings. No generalization."},
        "pairs": output,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path)
    parser.add_argument("--rubrics", type=Path, default=ROOT/"evals/rubrics.json")
    parser.add_argument("--cases", type=Path, default=ROOT/"evals/cases.json",
                        help="explicitly frozen case definitions; defaults to shipped cases")
    args = parser.parse_args()
    try:
        # All case and rubric definitions are supplied independently of run records.
        result = summarize(read_json(args.runs), read_json(args.rubrics), read_json(args.cases))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError) as err:
        parser.error(str(err))
    # ASCII JSON escapes retain all Unicode data and work on non-UTF-8 Windows pipes.
    print(json.dumps(result, indent=2, ensure_ascii=True, allow_nan=False))


if __name__ == "__main__":
    main()
