"""Read-only text classification benchmark. No shell execution or Tool API."""
import argparse
import contextlib
import hashlib
import io
import json
import time
from pathlib import Path
from urllib.request import urlopen

from metrics import load_gold, read_jsonl, LABELS
from reproduce import BASE, REFS
from agent.analysis_agent import AnalysisAgent
from agent.campaign_performance import clear_analysis_cache


class CountedClient:
    def __init__(self, client):
        self.client = client
        self.calls = 0

    def chat(self, **kwargs):
        self.calls += 1
        if self.client is None:
            raise AssertionError("Rule-only must never call a model")
        return self.client.chat(**kwargs)


def source_rows():
    sources = {}
    for period, expected in REFS:
        with urlopen(BASE + period + ".jsonl", timeout=90) as response:
            raw = response.read()
        actual = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        if actual != expected:
            raise ValueError("Source blob mismatch")
        sources[period] = (expected, [json.loads(line) for line in raw.decode("utf-8").splitlines()])
    return sources


def command_at(item, sources):
    ref = item["sources"][0]
    digest, rows = sources[ref["period"]]
    if digest != ref["blob_sha"] or not 1 <= ref["row"] <= len(rows):
        raise ValueError("Invalid sample reference")
    return rows[ref["row"]-1]["command"]


def evaluate(command, sid, mode, model, client):
    clear_analysis_cache()
    before = client.calls
    started = time.perf_counter()
    status, predicted = "ok", []
    try:
        # Suppress telemetry and model reasoning text from benchmark logs.
        with contextlib.redirect_stdout(io.StringIO()):
            analyzer = AnalysisAgent(llm_client=client, model=model, evaluation_mode=mode)
            result = analyzer.analyze({"sessions": {"latest_root_session_id": sid},
                "derived_facts": {"recent_attacker_commands": [command]}})
        if result.get("abstain"):
            status = "abstain"
        elif not result.get("command_analysis"):
            status = "error"
        else:
            predicted = sorted(set(result["facts"]["detected_behaviors"]))
            if not set(predicted) <= set(LABELS):
                raise ValueError("Unexpected label")
    except AssertionError:
        raise
    except Exception as error:
        status = "timeout" if "timeout" in type(error).__name__.lower() else "error"
        predicted = []
    return dict(id=sid, status=status, labels=predicted,
                seconds=round(time.perf_counter()-started,6), model_calls=client.calls-before)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["rule","llm","hybrid"], required=True)
    parser.add_argument("--model", choices=["qwen3:1.7b","qwen3:4b"], default="qwen3:1.7b")
    parser.add_argument("--host", default="http://192.168.255.1:11434")
    parser.add_argument("--annotations", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", type=float, default=120)
    args = parser.parse_args()
    manifest = read_jsonl(Path(__file__).with_name("sample_manifest.jsonl"))
    gold, _, _ = load_gold(args.annotations, manifest)
    sources = source_rows()
    if args.mode == "rule":
        client = CountedClient(None)
    else:
        from ollama import Client
        client = CountedClient(Client(host=args.host, timeout=args.timeout))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation avoids silently mixing or overwriting configurations.
    with args.output.open("x", encoding="utf-8") as out:
        for index, item in enumerate((x for x in manifest if x["id"] in gold), 1):
            row = evaluate(command_at(item,sources),item["id"],args.mode,args.model,client)
            out.write(json.dumps(row)+"\n")
            out.flush()
            print(f"{index}/{len(gold)} {row['id']} {row['status']}",flush=True)


if __name__ == "__main__":
    main()
