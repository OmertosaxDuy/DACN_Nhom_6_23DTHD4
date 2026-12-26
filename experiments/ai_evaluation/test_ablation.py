import unittest
from benchmark import CountedClient, evaluate
import json

class FakeClient:
    def chat(self, **kwargs):
        commands=kwargs["format"]["properties"]["command_analysis"]["items"]["properties"]["command"]["enum"]
        return {"message":{"content":json.dumps({"command_analysis":[
            {"command":c,"behaviors":["system_discovery"],"suspicious":False,
             "confidence":1.0,"reason":"Offline fixture"} for c in commands]})}}

class AblationTests(unittest.TestCase):
    def check_mode(self,command,mode,client):
        return evaluate(command,"sample",mode,"fixture",CountedClient(client))

    def test_rule_inventory_no_model(self):
        row=self.check_mode("uname -a","rule",None)
        self.assertEqual((row["status"],row["labels"],row["model_calls"]),
                         ("ok",["system_discovery"],0))

    def test_rule_abstains(self):
        row=self.check_mode("ls /opt","rule",None)
        self.assertEqual((row["status"],row["model_calls"]),("abstain",0))

    def test_rule_partial_compound_abstains(self):
        row=self.check_mode("uname -a; ls /opt","rule",None)
        self.assertEqual((row["status"],row["model_calls"]),("abstain",0))

    def test_llm_bypasses_known_rules(self):
        row=self.check_mode("cat /root/db_config.txt","llm",FakeClient())
        self.assertEqual((row["status"],row["labels"],row["model_calls"]),
                         ("ok",["system_discovery"],1))

    def test_hybrid_preserves_rule(self):
        row=self.check_mode("cat /root/db_config.txt","hybrid",None)
        self.assertEqual((row["status"],row["labels"],row["model_calls"]),
                         ("ok",["database_discovery"],0))

    def test_llm_bypasses_postprocessing(self):
        row=self.check_mode("sh /tmp/example.sh","llm",FakeClient())
        self.assertEqual((row["status"],row["labels"],row["model_calls"]),
                         ("ok",["system_discovery"],1))

    def test_hybrid_uses_model_fallback(self):
        row=self.check_mode("ls /opt","hybrid",FakeClient())
        self.assertEqual((row["status"],row["labels"],row["model_calls"]),
                         ("ok",["system_discovery"],1))
