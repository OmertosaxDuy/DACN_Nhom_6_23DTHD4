"""Score multilabel predictions against independently adjudicated labels.
Only reads CSV/JSONL; never executes telemetry or contacts tools.
"""
import argparse
import csv
import json
from pathlib import Path

LABELS = (
    "system_discovery", "account_discovery", "file_discovery", "file_write",
    "file_deletion", "database_discovery", "credential_discovery", "cloud_discovery",
    "network_discovery", "download_attempt", "execution", "persistence",
    "privilege_discovery",
)


def labels(value):
    if value == "[]":
        return set()
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Missing labels; use [] for an explicitly empty set")
    values = set(part.strip() for part in value.split(";"))
    if not values <= set(LABELS):
        raise ValueError("Unknown label")
    return values


def divide(a, b):
    return a / b if b else None


def f1(tp, fp, fn):
    return divide(2 * tp, 2 * tp + fp + fn)


def load_gold(path, manifest):
    ids = [row["id"] for row in manifest]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate manifest IDs")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != len(ids) or {r["id"] for r in rows} != set(ids):
        raise ValueError("Annotation IDs must exactly match the manifest")
    gold, excluded, agreement = {}, [], []
    for row in rows:
        sid = row["id"]
        if row["review_status"] not in {"adjudicated", "excluded"}:
            raise ValueError("Unfinished review: " + sid)
        a, b = row["labels_reviewer_1"], row["labels_reviewer_2"]
        if a != "uncertain" and b != "uncertain":
            agreement.append((labels(a), labels(b)))
        elif a != "uncertain":
            labels(a)
        elif b != "uncertain":
            labels(b)
        if row["review_status"] == "excluded":
            if not row["notes"].strip() or row["labels_final"].strip():
                raise ValueError("Excluded rows need a reason and no final label")
            excluded.append(sid)
        else:
            gold[sid] = labels(row["labels_final"])
    if not gold:
        raise ValueError("No adjudicated labels")
    kappas = {}
    n = len(agreement)
    for label in LABELS:
        if n:
            p = sum(label in a for a, b in agreement) / n
            q = sum(label in b for a, b in agreement) / n
            expected = p*q+(1-p)*(1-q)
            observed = sum((label in a)==(label in b) for a,b in agreement)/n
            kappas[label] = divide(observed-expected, 1-expected)
        else:
            kappas[label] = None
    return gold, excluded, dict(comparable=n, exact_agreement=divide(
        sum(a==b for a,b in agreement), n), kappa_by_label=kappas)


def score(gold, predictions):
    by_id = {}
    for row in predictions:
        sid = row["id"]
        if sid in by_id or sid not in gold:
            raise ValueError("Unexpected or duplicate prediction ID: " + sid)
        if row["status"] not in {"ok", "abstain", "error", "timeout"}:
            raise ValueError("Unknown prediction status")
        by_id[sid] = row
    if set(by_id) != set(gold):
        raise ValueError("Every included sample requires a prediction row, including failures")
    counts = {k: [0,0,0] for k in LABELS}
    exact = valid = 0
    statuses = {k: 0 for k in ("ok","abstain","error","timeout")}
    elapsed, calls = [], []
    for sid, expected in gold.items():
        row = by_id[sid]
        status = row["status"]
        statuses[status] += 1
        predicted = set()
        if status == "ok":
            raw = row["labels"]
            if not isinstance(raw, list) or not all(isinstance(x,str) for x in raw):
                raise ValueError("Prediction labels must be a list of strings")
            predicted = set(raw)
            if not predicted <= set(LABELS):
                raise ValueError("Unsupported prediction label")
            valid += 1
            exact += predicted == expected
        # Failures count as empty predictions for label recall but never exact matches.
        for label in LABELS:
            counts[label][0] += label in expected and label in predicted
            counts[label][1] += label not in expected and label in predicted
            counts[label][2] += label in expected and label not in predicted
        duration = row["seconds"]
        call_count = row["model_calls"]
        if type(duration) not in (float,int) or not 0 <= duration < float("inf"):
            raise ValueError("Invalid duration")
        if type(call_count) is not int or call_count < 0:
            raise ValueError("Invalid model call count")
        elapsed.append(duration)
        calls.append(call_count)
    per = {k: dict(tp=t,fp=p,fn=n,support=t+n,precision=divide(t,t+p),
                   recall=divide(t,t+n),f1=f1(t,p,n)) for k,(t,p,n) in counts.items()}
    t,p,n = map(sum,zip(*counts.values()))
    supported = [v["f1"] for v in per.values() if v["support"] and v["f1"] is not None]
    times = sorted(elapsed)
    import math
    return dict(samples=len(gold), exact_accuracy=exact/len(gold),
                coverage=valid/len(gold), statuses=statuses,
                micro_precision=divide(t,t+p), micro_recall=divide(t,t+n),
                micro_f1=f1(t,p,n), macro_f1_supported=divide(sum(supported),len(supported)),
                macro_label_count=len(supported), per_label=per,
                mean_seconds=sum(times)/len(times), p95_seconds=times[math.ceil(.95*len(times))-1],
                model_calls=sum(calls))


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annotations",type=Path,required=True)
    parser.add_argument("--predictions",type=Path,required=True)
    parser.add_argument("--manifest",type=Path,default=Path(__file__).with_name("sample_manifest.jsonl"))
    args=parser.parse_args()
    gold, excluded, agreement = load_gold(args.annotations,read_jsonl(args.manifest))
    print(json.dumps(dict(excluded=len(excluded), agreement=agreement,
                          metrics=score(gold,read_jsonl(args.predictions))),indent=2))


if __name__ == "__main__":
    main()
