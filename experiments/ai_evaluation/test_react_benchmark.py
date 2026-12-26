import json
import unittest
from react_benchmark import evaluate, CountedClient, ROOT

class Fixture:
    def chat(self, **kwargs):
        context=json.loads(kwargs["messages"][-1]["content"])
        eligible=context["eligible_artifacts"]
        if eligible:
            proposal=dict(action="update_artifact",artifact_name=sorted(eligible)[0],additional_artifacts=[],reason="Fixture")
        elif context["monitoring_level"]=="normal" and context["bruteforce_detected"]:
            proposal=dict(action="increase_monitoring",reason="Fixture")
        else:
            proposal=dict(action="observe_only",reason="Fixture")
        return {"message":{"content":json.dumps(proposal)}}

class StopFixture:
    def chat(self, **kwargs):
        return {"message":{"content":json.dumps({"action":"observe_only","reason":"Fixture"})}}

class ReactBenchmarkTests(unittest.TestCase):
    def test_all_scenarios(self):
        cases=json.loads((ROOT/"react_scenario_drafts.json").read_text())["scenarios"]
        for case in cases:
            with self.subTest(case=case["id"]):
                row=evaluate(case,CountedClient(Fixture()),"fixture")
                self.assertTrue(row["passed"],row)
    def test_premature_stop(self):
        row=evaluate(dict(id="test",eligible=["db_config"]),CountedClient(StopFixture()),"fixture")
        self.assertFalse(row["passed"])
        self.assertTrue(row["premature_stop"])
    def test_no_eligible_skips_model(self):
        row=evaluate(dict(id="test",eligible=[]),CountedClient(None),"fixture")
        self.assertTrue(row["passed"])
        self.assertEqual(row["model_calls"],0)
