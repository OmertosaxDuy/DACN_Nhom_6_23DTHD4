"""Offline CasinoLimit mapped-reference benchmark. Treat commands as text only."""
import argparse
import collections
import hashlib
import json
import math
import statistics
from pathlib import Path
from benchmark import evaluate, CountedClient

EXPECTED_SHA = "f3e759580e163ef28c39ad1d984023101ba76803f2cd2974e4fd2309173eb0e9"
EXPECTED = {"network_discovery":311,"file_discovery":61,"account_discovery":15,"system_discovery":10}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--mode", choices=["rule","llm","hybrid"], required=True)
    p.add_argument("--host", default="http://192.168.255.1:11434")
    p.add_argument("--timeout", type=float, default=120)
    p.add_argument("--smoke", action="store_true")
    a = p.parse_args()
    raw = a.input.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != EXPECTED_SHA:
        raise ValueError("Input digest differs from frozen mapped dataset")
    rows = [json.loads(line) for line in raw.splitlines()]
    counts = collections.Counter(r["reference_labels"][0] for r in rows)
    if counts != EXPECTED or len({r["id"] for r in rows}) != 397 or any(len(r["reference_labels"]) != 1 for r in rows):
        raise ValueError("Invalid reference manifest")
    if a.smoke:
        rows = [next(r for r in rows if r["reference_labels"] == [label]) for label in EXPECTED]
    if a.mode == "rule":
        client = CountedClient(None)
    else:
        from ollama import Client
        client = CountedClient(Client(host=a.host, timeout=a.timeout))
    a.output_dir.mkdir(parents=True, exist_ok=True)
    result_path = a.output_dir / (a.mode + ".jsonl")
    metrics_path = a.output_dir / (a.mode + "-metrics.json")
    if result_path.exists() or metrics_path.exists():
        raise FileExistsError("Use a fresh output directory")
    records = []
    with result_path.open("x", encoding="utf-8") as out:
        for i, row in enumerate(rows, 1):
            r = evaluate(row["command"], row["id"], a.mode, "qwen3:1.7b", client)
            ref = row["reference_labels"][0]
            r["reference_label"] = ref
            r["hit"] = r["status"] == "ok" and ref in r["labels"]
            r["additional_predictions"] = sorted(set(r["labels"]) - {ref})
            records.append(r)
            out.write(json.dumps(r) + "\n")
            out.flush()
            print(f"{i}/{len(rows)} {ref} {r['status']} hit={r['hit']} calls={r['model_calls']} seconds={r['seconds']}", flush=True)
    per = {}
    for label in EXPECTED:
        group = [r for r in records if r["reference_label"] == label]
        hits = sum(r["hit"] for r in group)
        per[label] = {"n":len(group),"hits":hits,"hit_rate":hits/len(group)}
    n = len(records)
    times = sorted(r["seconds"] for r in records)
    summary = {"dataset":"CasinoLimit mapped audit EXECVE candidates",
        "limitation":"Event-derived partial reference labels; additional predictions are not automatically false positives. Command text reconstructed from argv, not original shell input.",
        "input_sha256":digest,"mode":a.mode,"model":None if a.mode=="rule" else "qwen3:1.7b",
        "smoke":a.smoke,"n":n,"hits":sum(r["hit"] for r in records),
        "reference_hit_rate":sum(r["hit"] for r in records)/n,
        "macro_hit_rate":statistics.mean(v["hit_rate"] for v in per.values()),"per_label":per,
        "status_counts":{s:sum(r["status"]==s for r in records) for s in ("ok","abstain","error","timeout")},
        "mean_seconds":statistics.mean(times),"p95_seconds":times[math.ceil(.95*n)-1],
        "model_calls":sum(r["model_calls"] for r in records),
        "samples_with_additional_predictions":sum(bool(r["additional_predictions"]) for r in records)}
    with metrics_path.open("x", encoding="utf-8") as out:
        json.dump(summary,out,indent=2)
    print(json.dumps(summary,indent=2))

if __name__ == "__main__":
    main()
