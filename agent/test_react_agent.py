import unittest
from agent.react_agent import history_matches, run_feedback_loop


def decision(action="update_artifact", artifact="cloud_keys"):
    return {"recommended_action": action,
            "action_params": {"artifact_name": artifact} if action == "update_artifact" else {}}


def trace(accepted=True):
    return {"proposal": {"action": "update_artifact"},
            "validation": {"status": "accepted" if accepted else "blocked"}}


class FeedbackTests(unittest.TestCase):
    def run_loop(self, **kwargs):
        defaults = dict(select=lambda f: (decision("observe_only"), trace()),
                        apply=lambda d: {"status": "executed"}, verify=lambda d, r: True)
        defaults.update(kwargs)
        return run_feedback_loop(decision(), trace(), **defaults)

    def test_feedback_before_next_proposal(self):
        order = []
        def apply(d):
            order.append("apply")
            return {"status": "executed"}
        def verify(d, r):
            order.append("verify")
            return True
        def select(feedback):
            order.append("select")
            self.assertEqual(feedback[0]["confirmed"], True)
            return decision("observe_only"), trace()
        result = self.run_loop(apply=apply, verify=verify, select=select)
        self.assertEqual(order, ["apply", "verify", "select"])
        self.assertEqual(result["react"]["stop_reason"], "model_stop")

    def test_unconfirmed_write_stops(self):
        result = self.run_loop(verify=lambda d, r: False,
                               select=lambda f: self.fail("unexpected model call"))
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["react"]["stop_reason"], "unconfirmed_or_failed_action")

    def test_timeout_not_retried(self):
        def apply(d):
            raise TimeoutError()
        result = self.run_loop(apply=apply, select=lambda f: self.fail("unexpected retry"))
        self.assertEqual(result["status"], "error")

    def test_duplicate_stops(self):
        result = self.run_loop(select=lambda f: (decision(), trace()))
        self.assertEqual(len(result["artifact_results"]), 1)
        self.assertEqual(result["react"]["stop_reason"], "duplicate_attempt")

    def test_step_limit(self):
        result = self.run_loop(max_steps=1, select=lambda f: self.fail("extra step"))
        self.assertEqual(result["react"]["stop_reason"], "step_limit")

    def test_blocked(self):
        result = run_feedback_loop(decision(), trace(False), select=lambda f: None,
                                   apply=lambda d: self.fail("blocked write"), verify=lambda d,r: False)
        self.assertEqual(result["react"]["stop_reason"], "proposal_blocked")

    def test_history_exact(self):
        rows = [{"action": "update_artifact", "result": "updated:cloud_keys:abc"}]
        self.assertTrue(history_matches(rows, "cloud_keys", "abc"))
        self.assertFalse(history_matches(rows, "db_config", "abc"))

    def test_followup_state_failure(self):
        def select(f):
            raise ValueError("unavailable")
        result = self.run_loop(select=select)
        self.assertEqual(result["react"]["stop_reason"], "state_or_selection_error")
        self.assertEqual(result["status"], "partial")

    def test_budget_prevents_action(self):
        times = iter([0, 10, 10])
        result = self.run_loop(clock=lambda: next(times), budget_seconds=1,
                               apply=lambda d: self.fail("budget exceeded"))
        self.assertEqual(result["react"]["stop_reason"], "time_budget")


if __name__ == "__main__":
    unittest.main()
