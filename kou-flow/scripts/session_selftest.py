"""Deterministic checks for the optional Go-context guard (no AI calls)."""
import unittest
from session_check import check_go


def ready():
    return dict(session="s1", project="p1", goal="g1", revision="r1", status="ready", route="a1")


def live():
    return dict(session="s1", project="p1", goal="g1", revision="r1", context_confirmed=True)


class SessionTests(unittest.TestCase):
    def test_ready(self):
        self.assertEqual(check_go(ready(), live())["action"], "advance")

    def test_unfinished_resumes(self):
        self.assertEqual(check_go(dict(ready(), status="in_progress"), live())["action"], "resume")

    def test_stopped(self):
        for status in ("stopped", "paused", "cancelled", "done"):
            self.assertEqual(check_go(dict(ready(), status=status), live())["action"], "refresh")

    def test_project_switch(self):
        self.assertEqual(check_go(ready(), dict(live(), project="p2"))["action"], "refresh")

    def test_other_session(self):
        self.assertEqual(check_go(ready(), dict(live(), session="s2"))["action"], "refresh")

    def test_goal_change(self):
        self.assertEqual(check_go(ready(), dict(live(), goal="g2"))["action"], "refresh")

    def test_stale_revision(self):
        self.assertEqual(check_go(ready(), dict(live(), revision="r2"))["action"], "refresh")

    def test_context_loss(self):
        self.assertEqual(check_go(ready(), dict(live(), context_confirmed=False))["action"], "refresh")

    def test_cannot_infer_context(self):
        state = dict(ready(), session="")
        self.assertEqual(check_go(state, dict(live(), session=""))["action"], "refresh")

    def test_missing_route(self):
        self.assertEqual(check_go(dict(ready(), route=""), live())["action"], "refresh")

    def test_malformed(self):
        for state, current in ((None, live()), (ready(), []), (dict(ready(), revision=1), dict(live(), revision=1))):
            self.assertEqual(check_go(state, current)["action"], "refresh")

    def test_unknown_status(self):
        self.assertEqual(check_go(dict(ready(), status="surprise"), live())["action"], "refresh")

    def test_unfinished_does_not_need_new_route(self):
        self.assertEqual(check_go(dict(ready(), status="in_progress", route=""), live())["action"], "resume")

    def test_no_implicit_permission(self):
        self.assertFalse(check_go(ready(), live())["authorizes_actions"])


if __name__ == "__main__":
    unittest.main()
