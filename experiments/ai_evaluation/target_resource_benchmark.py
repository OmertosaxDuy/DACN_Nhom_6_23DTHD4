"""TN2 draft functional check; command strings are never executed."""
import argparse
import hashlib
import json
import math
from pathlib import Path

TARGETS = {"database_discovery", "credential_discovery", "cloud_discovery"}
SOURCE = Path(__file__).with_name("target_resource_drafts.json")

def load_rows():
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))["samples"]
    if len(rows) != 80 or len({r["id"] for r in rows}) != 80 or len({r["command"] for r in rows}) != 80:
        raise ValueError("Invalid draft fixture count or duplicate")
    for r in rows:
        if not isinstance(r["command"], str) or not r["command"].strip() or not set(r["target_labels"]) <= TARGETS:
            raise ValueError("Invalid fixture")
    return rows

def summarize(rows, predictions):
    if len(predictions) != len(rows) or {p["id"] for p in predictions} != {r["id"] for r in rows}:
        raise ValueError("Incomplete predictions")
    by_id = {p["id"]: p for p in predictions}
    counts = {label: dict(tp=0, fp=0, fn=0, tn=0) for label in sorted(TARGETS)}
    exact = 0
    for r in rows:
        p = by_id[r["id"]]
        gold = set(r["target_labels"])
        actual = set(p["labels"]) & TARGETS if p["status"] == "ok" else set()
        exact += int(p["status"] == "ok" and actual == gold)
        for label, c in counts.items():
            c["tp" if label in gold and label in actual else "fn" if label in gold else "fp" if label in actual else "tn"] += 1
    for c in counts.values():
        tp, fp, fn = c["tp"], c["fp"], c["fn"]
        c["recall"] = tp/(tp+fn) if tp+fn else None
        c["precision"] = tp/(tp+fp) if tp+fp else None
        c["f1"] = 2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None
    seconds = sorted(p["seconds"] for p in predictions)
    return dict(n=len(rows), target_exact=exact/len(rows), per_target=counts,
                status_counts={s:sum(p["status"]==s for p in predictions) for s in ("ok","abstain","error","timeout")},
                mean_seconds=sum(seconds)/len(seconds), p95_seconds=seconds[math.ceil(.95*len(seconds))-1],
                model_calls=sum(p["model_calls"] for p in predictions))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--validate-only", action="store_true")
    p.add_argument("--mode", choices=["rule","llm","hybrid"], default="rule")
    p.add_argument("--model", default="qwen3:1.7b")
    p.add_argument("--host", default="http://192.168.255.1:11434")
    p.add_argument("--timeout", type=float, default=120)
    p.add_argument("--output-dir", type=Path)
    p.add_argument("--smoke", action="store_true")
    args = p.parse_args()
    rows = load_rows()
    print("Validated draft fixtures:",len(rows),flush=True)
    if args.validate_only:
        return
    if args.output_dir is None:
        p.error("--output-dir required")
    if args.smoke:
        rows = [next(r for r in rows if r["group"]==g) for g in ("database","credential","cloud","other")]
    from benchmark import evaluate, CountedClient
    raw = None
    if args.mode != "rule":
        from ollama import Client
        raw = Client(host=args.host, timeout=args.timeout)
    client = CountedClient(raw)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    predictions = []
    with (args.output_dir / (args.mode+".jsonl")).open("x",encoding="utf-8") as out:
        for r in rows:
            result = evaluate(r["command"],r["id"],args.mode,args.model,client)
            predictions.append(result)
            out.write(json.dumps(result)+"\n")
            out.flush()
            print(r["id"],result["status"],result["model_calls"],result["seconds"],flush=True)
    report = dict(reference="author-defined draft functional fixtures, not independent gold",
                  fixture_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),mode=args.mode,
                  model=args.model if raw is not None else None,smoke=args.smoke,metrics=summarize(rows,predictions))
    with (args.output_dir / (args.mode+"-metrics.json")).open("x",encoding="utf-8") as out:
        json.dump(report,out,indent=2)
    print(json.dumps(report,indent=2))

if __name__ == "__main__":
    main()
