"""Deterministic summary tests; no model/service calls."""
import copy
import json
import unittest
from pathlib import Path
from benchmark_summary import summarize

ROOT = Path(__file__).resolve().parents[1]
RUBRICS = json.loads((ROOT / "evals/rubrics.json").read_text(encoding="utf-8"))

def run(arm, *, trial=1):
    return {
        "case_id": "daily-brief", "trial": trial, "arm": arm,
        "settings": {"model": "test-only", "reasoning": "medium", "fast": False,
                     "platform": "test", "toolset": ["local"], "initial_hash": "a"*64,
                     "followup_hash": "b"*64, "time_limit_seconds": 180},
        "quality": {"status": "completed", "required_pass": True, "blind": True, "score": 90},
        "metrics": {"wall_seconds": 100, "human_interventions": 1, "rework_rounds": 1,
                    "usage_complete": True,
                    "calls": [{"id": "main", "role": "main", "source": "native fixture",
                               "input_tokens": 100, "output_tokens": 30,
                               "cached_input_tokens": 20, "reasoning_output_tokens": 10},
                              {"id": "child", "role": "child", "source": "native fixture",
                               "input_tokens": 50, "output_tokens": 10},
                              {"id": "fix", "role": "rework", "source": "native fixture",
                               "input_tokens": 30, "output_tokens": 10}]}
    }

def report(*runs):
    return summarize({"schema_version": 1, "runs": list(runs)}, RUBRICS)

class CodexUsageTests(unittest.TestCase):
    def test_resume_total_not_double_counted(self):
        from codex_usage import summarize_logs
        def events(t,i,c,o,r):
            return [{"type":"thread.started","thread_id":t},
                    {"type":"turn.completed","usage":{"input_tokens":i,"cached_input_tokens":c,"output_tokens":o,"reasoning_output_tokens":r}}]
        a=events("thread-a",100,30,20,4)
        b=events("thread-a",170,80,35,7)
        c=events("thread-b",40,10,5,0)
        result=summarize_logs([a,b,c])
        self.assertTrue(result["usage_complete"])
        self.assertEqual(result["input_tokens"],210)
        self.assertEqual(result["output_tokens"],40)
        self.assertEqual(result["cached_input_tokens"],90)
        self.assertEqual(result["total_tokens"],250)
        self.assertEqual(result["uncached_input_tokens"],120)
        self.assertEqual(len(result["calls"]),2)
    def test_invalid_or_reset_usage_is_unknown(self):
        from codex_usage import summarize_logs
        def events(i,c,o):
            return [{"type":"thread.started","thread_id":"same"},
                    {"type":"turn.completed","usage":{"input_tokens":i,"cached_input_tokens":c,"output_tokens":o}}]
        for logs in ([events(100,30,20),events(80,20,10)],
                     [events(100,101,20)],
                     [[{"type":"thread.started","thread_id":"same"}]],
                     [[{"type":"turn.completed","usage":{"input_tokens":100,"output_tokens":20}}]],
                     [events(100,30,20), [{"type":"thread.started","thread_id":"other"},{"type":"turn.failed"}]]):
            with self.subTest(logs=logs):
                self.assertFalse(summarize_logs(logs)["usage_complete"])
                self.assertIsNone(summarize_logs(logs)["total_tokens"])

class BenchmarkTests(unittest.TestCase):
    def test_matched_totals_include_children_rework_not_subsets(self):
        a, b = run("baseline"), run("kou")
        b["metrics"]["calls"] = b["metrics"]["calls"][:1]
        r = report(a,b)
        p = r["pairs"][0]
        self.assertEqual(p["status"],"comparable")
        self.assertEqual(p["baseline"]["total_tokens"],230)
        self.assertEqual(p["kou"]["total_tokens"],130)
        self.assertEqual(r["summary"]["token_pairs"],1)
        self.assertAlmostEqual(p["token_saving_percent"],100*100/230,places=2)

    def test_mismatched_setting(self):
        a,b = run("baseline"),run("kou")
        b["settings"]["model"] = "different"
        p = report(a,b)["pairs"][0]
        self.assertEqual(p["status"],"settings_mismatch")
        self.assertIsNone(p["token_saving_percent"])

    def test_unknown_setting_does_not_match(self):
        a,b = run("baseline"),run("kou")
        a["settings"]["model"] = b["settings"]["model"] = None
        self.assertEqual(report(a,b)["pairs"][0]["status"],"settings_unknown")

    def test_incomplete_usage_unknown_not_zero(self):
        a,b = run("baseline"),run("kou")
        b["metrics"]["usage_complete"] = False
        p = report(a,b)["pairs"][0]
        self.assertIsNone(p["kou"]["total_tokens"])
        self.assertIsNone(p["token_saving_percent"])
        self.assertEqual(p["time_saving_percent"],0)

    def test_missing_call_metrics_are_unknown(self):
        a,b = run("baseline"),run("kou")
        del b["metrics"]["calls"][1]["output_tokens"]
        self.assertIsNone(report(a,b)["pairs"][0]["token_saving_percent"])

    def test_failed_quality_no_savings(self):
        a,b = run("baseline"),run("kou")
        b["quality"]["required_pass"] = False
        p = report(a,b)["pairs"][0]
        self.assertEqual(p["status"],"quality_gate")
        self.assertIsNone(p["token_saving_percent"])
        self.assertIsNone(p["time_saving_percent"])

    def test_quality_gap_blocks_claim(self):
        a,b = run("baseline"),run("kou")
        b["quality"]["score"] = 84
        self.assertEqual(report(a,b)["pairs"][0]["status"],"quality_gate")

    def test_unblinded_quality_blocks_claim(self):
        a,b = run("baseline"),run("kou")
        b["quality"]["blind"] = False
        self.assertEqual(report(a,b)["pairs"][0]["status"],"quality_gate")

    def test_partial_pair_not_counted(self):
        r = report(run("baseline"))
        self.assertEqual(r["pairs"][0]["status"],"incomplete_pair")
        self.assertEqual(r["summary"]["token_pairs"],0)
        self.assertIsNone(r["summary"]["median_token_saving_percent"])

    def test_duplicate_call_ids_not_double_counted(self):
        a,b = run("baseline"),run("kou")
        a["metrics"]["calls"].append(copy.deepcopy(a["metrics"]["calls"][0]))
        self.assertIsNone(report(a,b)["pairs"][0]["baseline"]["total_tokens"])

    def test_duplicate_run_refused(self):
        with self.assertRaises(ValueError):
            report(run("baseline"),run("baseline"))

    def test_zero_denominator_unknown(self):
        a,b = run("baseline"),run("kou")
        for c in a["metrics"]["calls"]:
            c["input_tokens"] = c["output_tokens"] = 0
            c.pop("cached_input_tokens",None)
            c.pop("reasoning_output_tokens",None)
        self.assertIsNone(report(a,b)["pairs"][0]["token_saving_percent"])

    def test_aggregate_cannot_be_added_to_its_components(self):
        a,b = run("baseline"),run("kou")
        a["metrics"]["calls"][0]["role"] = "aggregate"
        self.assertIsNone(report(a,b)["pairs"][0]["baseline"]["total_tokens"])
        a["metrics"]["calls"] = a["metrics"]["calls"][:1]
        self.assertEqual(report(a,b)["pairs"][0]["baseline"]["total_tokens"],130)

    def test_invalid_subset_cannot_inflate_total(self):
        a,b = run("baseline"),run("kou")
        b["metrics"]["calls"][0]["cached_input_tokens"] = 101
        self.assertIsNone(report(a,b)["pairs"][0]["token_saving_percent"])

    def test_time_limit_enforced(self):
        a,b = run("baseline"),run("kou")
        b["metrics"]["wall_seconds"] = 181
        self.assertEqual(report(a,b)["pairs"][0]["status"],"quality_gate")

    def test_partial_coverage_visible(self):
        a,b = run("baseline"),run("kou")
        r = report(a,b,run("baseline",trial=2),run("kou",trial=3))
        self.assertEqual(r["summary"]["pairs_seen"],3)
        self.assertEqual(r["summary"]["token_pairs"],1)
        self.assertEqual(r["summary"]["status_counts"]["incomplete_pair"],2)

    def test_cases_and_rubrics_cover_same_unique_ids(self):
        cases = json.loads((ROOT / "evals/cases.json").read_text(encoding="utf-8"))["cases"]
        self.assertEqual(len(cases),8)
        self.assertEqual(len(set(c["id"] for c in cases)),8)
        self.assertTrue({"office","crypto"}.issubset({c["category"] for c in cases}))
        self.assertEqual({c["id"] for c in cases},{r["id"] for r in RUBRICS["cases"]})
        for case in cases:
            self.assertTrue(case["prompt"])
            self.assertTrue(case["followup"])
            self.assertGreater(case["time_limit_seconds"],0)
            for path in case["inputs"]:
                p = ROOT / "evals" / path
                self.assertTrue(p.is_file())
                self.assertTrue(p.resolve().is_relative_to((ROOT/"evals/fixtures").resolve()))


    def test_office_fixture_ground_truth(self):
        import csv
        from decimal import Decimal
        with (ROOT / "evals/fixtures/office-orders.csv").open(encoding="utf-8", newline="") as stream:
            rows = {r["order_id"]:r for r in csv.DictReader(stream)}
        shipped = [r for r in rows.values() if r["status"] == "shipped"]
        known = sum(Decimal(r["qty"])*Decimal(r["unit_price"]) for r in shipped if r["unit_price"])
        self.assertEqual(known, Decimal("139"))
        self.assertEqual([r["order_id"] for r in shipped if not r["unit_price"]], ["O-104"])
        self.assertEqual(known + Decimal(rows["O-104"]["qty"])*12, Decimal("163"))

    def test_crypto_fixture_ground_truth(self):
        from decimal import Decimal as D
        data = json.loads((ROOT / "evals/fixtures/crypto-events.json").read_text(encoding="utf-8"))
        fills = {r["id"]:r for r in data["events"] if r["type"] == "fill"}
        def gross(r):
            return D(r["qty"]) * D(r["price"])
        a,b,c = [fills[k] for k in ("F-1","F-2","F-3")]
        self.assertEqual(gross(b)-D(b["fee_Q"])-gross(a)-D(a["fee_Q"]),D("9.59"))
        self.assertEqual(gross(c)+D(c["fee_Q"]),D("40.04"))
        self.assertEqual(D("1")-D(c["qty"]),D("0.6"))
        self.assertNotEqual(data["market_sequence"][-1]-data["market_sequence"][-2],1)

    def test_unknown_optional_resource_settings_block_comparison(self):
        for unknown in (None, "", "unknown", {"agents": ["inherit"]}, ["unverified"]):
            with self.subTest(unknown=unknown):
                a,b = run("baseline"),run("kou")
                a["settings"]["agent_budget"] = b["settings"]["agent_budget"] = unknown
                p = report(a,b)["pairs"][0]
                self.assertEqual(p["status"],"settings_unknown")
                self.assertIsNone(p["token_saving_percent"])
                self.assertIsNone(p["time_saving_percent"])

    def test_known_optional_settings_remain_supported(self):
        a,b = run("baseline"),run("kou")
        a["settings"]["agent_budget"] = b["settings"]["agent_budget"] = {"workers": 2, "enabled": True}
        self.assertEqual(report(a,b)["pairs"][0]["status"],"comparable")
        b["settings"]["agent_budget"] = {"workers": 2, "enabled": 1}
        self.assertEqual(report(a,b)["pairs"][0]["status"],"settings_mismatch")

    def test_both_arms_cannot_change_frozen_time_budget(self):
        a,b = run("baseline"),run("kou")
        a["settings"]["time_limit_seconds"] = b["settings"]["time_limit_seconds"] = 999
        p = report(a,b)["pairs"][0]
        self.assertEqual(p["status"],"case_budget_mismatch")
        self.assertIsNone(p["token_saving_percent"])
        self.assertIsNone(p["time_saving_percent"])

    def test_explicit_custom_frozen_cases(self):
        a,b = run("baseline"),run("kou")
        a["settings"]["time_limit_seconds"] = b["settings"]["time_limit_seconds"] = 999
        cases = json.loads((ROOT / "evals/cases.json").read_text(encoding="utf-8"))
        cases["cases"][0]["time_limit_seconds"] = 999
        result = summarize({"schema_version": 1, "runs": [a,b]}, RUBRICS, cases)
        self.assertEqual(result["pairs"][0]["status"],"comparable")

    def test_frozen_case_definitions_must_match_rubrics(self):
        cases = json.loads((ROOT / "evals/cases.json").read_text(encoding="utf-8"))
        cases["cases"].pop()
        with self.assertRaises(ValueError):
            summarize({"schema_version": 1, "runs": []}, RUBRICS, cases)


    def test_cli_custom_case_file_and_non_ascii_evidence(self):
        import os
        import subprocess
        import sys
        import tempfile
        a,b = run("baseline"),run("kou")
        a["settings"]["time_limit_seconds"] = b["settings"]["time_limit_seconds"] = 999
        a["quality"]["evidence"] = "\u4e2d\u6587"
        cases = json.loads((ROOT / "evals/cases.json").read_text(encoding="utf-8"))
        cases["cases"][0]["time_limit_seconds"] = 999
        with tempfile.TemporaryDirectory() as tmp:
            runs_path = Path(tmp) / "runs.json"
            cases_path = Path(tmp) / "cases.json"
            runs_path.write_text(json.dumps({"schema_version":1, "runs":[a,b]}),encoding="utf-8")
            cases_path.write_text(json.dumps(cases),encoding="utf-8")
            cli = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/benchmark_summary.py"),
                                  str(runs_path), "--cases", str(cases_path)],
                                 capture_output=True, env=dict(os.environ, PYTHONIOENCODING="ascii"))
            self.assertEqual(cli.returncode,0,cli.stderr)
            p = json.loads(cli.stdout)["pairs"][0]
            self.assertEqual(p["status"],"comparable")
            self.assertEqual(p["baseline_quality"]["evidence"],a["quality"]["evidence"])


if __name__ == "__main__":
    unittest.main()
