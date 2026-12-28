"""Read-only paired TN2 replay using the unmodified production classifier.
Rule-only stops at the first actual model boundary, not at a guessed rule list.
This is a development replay of the frozen author-labeled fixture.
"""
import argparse
import contextlib
import hashlib
import io
import json
from pathlib import Path
import time
import subprocess
from agent.analysis_agent import AnalysisAgent
from agent.campaign_performance import clear_analysis_cache

FIXTURE_SHA = "107b734e6ed26edb94c29711849f26deca74c6796897fd7c0b256344fe8b4c92"

class ModelRequired(Exception):
    pass

class CountedClient:
    def __init__(self, client):
        self.client = client
        self.calls = 0
    def chat(self, **kwargs):
        if self.client is None:
            raise ModelRequired()
        self.calls += 1
        return self.client.chat(**kwargs)

def evaluate(sample, mode, client, targets):
    clear_analysis_cache()
    counted = CountedClient(client if mode == "hybrid" else None)
    analyzer = AnalysisAgent(llm_client=counted, model="qwen3:1.7b")
    start = time.perf_counter()
    status = "ok"
    labels = []
    error = None
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            result = analyzer.analyze({
                "sessions": {"latest_root_session_id": sample["id"]},
                "derived_facts": {"recent_attacker_commands": [sample["command"]]}
            })
        if not result.get("command_analysis"):
            raise ValueError("Empty analysis")
        labels = sorted(set(result["facts"]["detected_behaviors"]) & targets)
    except ModelRequired:
        status = "abstain"
    except Exception as exc:
        status = "error"
        error = type(exc).__name__
    return dict(id=sample["id"], status=status, labels=labels,
                model_calls=counted.calls, seconds=time.perf_counter()-start,
                error=error)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--host", default="http://192.168.255.1:11434")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    raw = args.fixture.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == FIXTURE_SHA, "Fixture hash mismatch"
    fixture = json.loads(raw)
    targets = set(fixture["target_labels"])
    samples = fixture["samples"]
    assert len(samples) == len({s["id"] for s in samples}) == 80
    if args.smoke:
        samples = [next(s for s in samples if s["group"] == group and s["kind"] == "direct")
                   for group in ("database", "credential", "cloud")]
    gold = {s["id"]: set(s["target_labels"]) for s in samples}
    args.output_dir.mkdir(parents=True, exist_ok=False)
    from ollama import Client
    client = Client(host=args.host, timeout=60)
    rows = {}
    for mode in ("rule", "hybrid"):
        rows[mode] = {}
        with (args.output_dir / (mode + ".jsonl")).open("x") as out:
            for i, sample in enumerate(samples, 1):
                row = evaluate(sample, mode, client, targets)
                rows[mode][row["id"]] = row
                out.write(json.dumps(row) + "\n")
                out.flush()
                if i % 10 == 0 or i == len(samples):
                    print(mode, i, "/", len(samples), flush=True)
    def correct(mode, sid):
        r = rows[mode][sid]
        return r["status"] == "ok" and set(r["labels"]) == gold[sid]
    def ratio(n, d):
        return n/d if d else None
    correct_ids = {mode: {s for s in gold if correct(mode, s)} for mode in rows}
    missed = set(gold) - correct_ids["rule"]
    recovered = missed & correct_ids["hybrid"]
    assisted = {s for s in recovered if rows["hybrid"][s]["model_calls"] > 0}
    positive_missed = {s for s in missed if gold[s]}
    regressed = correct_ids["rule"] - correct_ids["hybrid"]
    summary = {
        "commit": subprocess.check_output(["git","rev-parse","HEAD"], text=True).strip(),
        "fixture_sha256": FIXTURE_SHA, "smoke": args.smoke, "samples": len(samples),
        "rule_missed": len(missed), "recovered": len(recovered),
        "slm_assisted_recovered": len(assisted), "regressed": len(regressed),
        "recovery_rate": ratio(len(recovered),len(missed)),
        "slm_assisted_recovery": ratio(len(assisted),len(missed)),
        "positive_missed": len(positive_missed),
        "positive_slm_assisted_recovered": len(assisted & positive_missed),
        "positive_slm_assisted_recovery": ratio(len(assisted & positive_missed),len(positive_missed)),
        "regression_rate": ratio(len(regressed),len(correct_ids["rule"])),
        "modes": {}
    }
    for mode, records in rows.items():
        values = list(records.values())
        summary["modes"][mode] = dict(
            exact_match=ratio(len(correct_ids[mode]),len(samples)),
            errors=sum(r["status"]=="error" for r in values),
            abstentions=sum(r["status"]=="abstain" for r in values),
            model_calls=sum(r["model_calls"] for r in values),
            mean_seconds=sum(r["seconds"] for r in values)/len(values))
    (args.output_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
