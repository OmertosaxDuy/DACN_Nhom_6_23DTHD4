import json
import unittest
from react_benchmark import evaluate, CountedClient, ROOT, observed_evidence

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

    def test_v1_preserves_empty_context(self):
        self.assertEqual(observed_evidence({"eligible":["db_config"]},"v1"),[])

    def test_v2_preserves_historical_evidence(self):
        case={"eligible":["cloud_keys"],"already_confirmed":["db_config"]}
        rows=observed_evidence(case,"v2")
        self.assertEqual([r["behaviors"] for r in rows],
                         [["database_discovery"],["cloud_discovery"]])

    def test_v2_feedback_context_does_not_reintroduce_eligibility(self):
        contexts=[]
        class Recorder(Fixture):
            def chat(self, **kwargs):
                contexts.append(json.loads(kwargs["messages"][-1]["content"]))
                return super().chat(**kwargs)
        row=evaluate({"id":"test","eligible":["db_config","cloud_keys"]},
                     CountedClient(Recorder()),"fixture",context_version="v2")
        self.assertTrue(row["passed"])
        self.assertEqual(len(contexts),2)
        self.assertEqual(len(contexts[1]["eligible_artifacts"]),1)
        self.assertEqual(contexts[0]["observed_commands"],contexts[1]["observed_commands"])
        self.assertTrue(contexts[1]["tool_feedback"][0]["confirmed"])

    def test_v2_does_not_force_action(self):
        row=evaluate({"id":"test","eligible":["db_config"]},
                     CountedClient(StopFixture()),"fixture",context_version="v2")
        self.assertFalse(row["passed"])
        self.assertTrue(row["premature_stop"])

    def test_v2_all_scenarios(self):
        cases=json.loads((ROOT/"react_scenario_drafts.json").read_text())["scenarios"]
        for case in cases:
            with self.subTest(case=case["id"]):
                self.assertTrue(evaluate(case,CountedClient(Fixture()),"fixture",
                                         context_version="v2")["passed"])
