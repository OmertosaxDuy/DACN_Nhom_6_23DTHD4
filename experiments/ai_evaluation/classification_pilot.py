"""Small controlled classification comparison; never execute command text."""
import argparse
import json
from pathlib import Path

from benchmark import evaluate, CountedClient
from metrics import LABELS, score, read_jsonl

ROOT = Path(__file__).resolve().parent

def load_samples():
    rows = json.loads((ROOT / "classification_pilot.json").read_text(encoding="utf-8"))["samples"]
    if not rows or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Missing or duplicate sample IDs")
    if len({r["command"] for r in rows}) != len(rows):
        raise ValueError("Duplicate command text")
    for row in rows:
        if not isinstance(row["command"], str) or not row["command"].strip():
            raise ValueError("Missing command")
        if not isinstance(row["labels"], list) or not set(row["labels"]) <= set(LABELS):
            raise ValueError("Invalid reference labels")
        if not row["rationale"].strip():
            raise ValueError("Missing rationale")
    return rows

def run_mode(rows, mode, model, client, path):
    with path.open("x", encoding="utf-8") as out:
        for i, row in enumerate(rows, 1):
            result = evaluate(row["command"], row["id"], mode, model, client)
            out.write(json.dumps(result, ensure_ascii=False) + "\n")
            out.flush()
            print(f"{mode} {i}/{len(rows)} {row['id']} {result['status']} calls={result['model_calls']} seconds={result['seconds']}", flush=True)
    gold = {row["id"]: set(row["labels"]) for row in rows}
    return score(gold, read_jsonl(path))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode", choices=["rule","llm","hybrid","all"], default="all")
    p.add_argument("--model", choices=["qwen3:1.7b","qwen3:4b"], default="qwen3:1.7b")
    p.add_argument("--host", default="http://192.168.255.1:11434")
    p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--timeout", type=float, default=120)
    args = p.parse_args()
    rows = load_samples()
    modes = ["rule","llm","hybrid"] if args.mode == "all" else [args.mode]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for mode in modes:
        if (args.output_dir / f"{mode}.jsonl").exists() or (args.output_dir / f"{mode}-metrics.json").exists():
            p.error(f"Output already exists for {mode}; use a fresh directory")
    for mode in modes:
        raw = None
        if mode != "rule":
            from ollama import Client
            raw = Client(host=args.host, timeout=args.timeout)
        metrics = run_mode(rows, mode, args.model, CountedClient(raw),
                           args.output_dir / f"{mode}.jsonl")
        record = dict(mode=mode, model=args.model if mode != "rule" else None,
                      reference="synthetic author-defined pilot", metrics=metrics)
        with (args.output_dir / f"{mode}-metrics.json").open("x", encoding="utf-8") as out:
            json.dump(record, out, indent=2)
        print(json.dumps(record, ensure_ascii=False), flush=True)

if __name__ == "__main__":
    main()
