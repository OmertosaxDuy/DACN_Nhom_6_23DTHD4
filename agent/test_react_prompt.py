"""Check the opt-in production selector without model or Tool API access."""
import json
import unittest
from agent.model_response import choose_react_step

class Recorder:
    def __init__(self, proposal):
        self.proposal=proposal
        self.calls=[]
    def chat(self, **kwargs):
        self.calls.append(kwargs)
        return {"message":{"content":json.dumps(self.proposal)}}

class ReactPromptTests(unittest.TestCase):
    def setUp(self):
        self.context=dict(eligible_artifacts={"db_config":"database_discovery"},
            observed_commands=[{"command":"cat /root/db_config.txt","behaviors":["database_discovery"]}],
            monitoring_known=True,monitoring_level="normal",tool_feedback=[])

    def test_prompt_only_ablation(self):
        proposal=dict(action="update_artifact",artifact_name="db_config",additional_artifacts=[],reason="Fixture")
        a,b=Recorder(proposal),Recorder(proposal)
        self.assertEqual(choose_react_step(a,"fixture",self.context)["proposal"],proposal)
        self.assertEqual(choose_react_step(b,"fixture",self.context,prompt_version="v3")["proposal"],proposal)
        x,y=a.calls[0],b.calls[0]
        self.assertNotEqual(x["messages"][0],y["messages"][0])
        self.assertEqual(x["messages"][1],y["messages"][1])
        self.assertEqual(x["format"],y["format"])
        self.assertEqual(x["options"],y["options"])

    def test_stop_remains_allowed(self):
        c=Recorder(dict(action="observe_only",reason="Fixture"))
        self.assertEqual(choose_react_step(c,"fixture",self.context,prompt_version="v3")["proposal"]["action"],"observe_only")

    def test_outside_scope_rejected(self):
        c=Recorder(dict(action="update_artifact",artifact_name="cloud_keys",additional_artifacts=[],reason="Fixture"))
        self.assertIsNone(choose_react_step(c,"fixture",self.context,prompt_version="v3")["proposal"])

    def test_no_eligible_no_model(self):
        c=Recorder(None)
        result=choose_react_step(c,"fixture",dict(eligible_artifacts={}),prompt_version="v3")
        self.assertIsNone(result["proposal"])
        self.assertEqual(c.calls,[])

    def test_invalid_version_rejected(self):
        with self.assertRaises(ValueError):
            choose_react_step(None,"fixture",self.context,prompt_version="invalid")
