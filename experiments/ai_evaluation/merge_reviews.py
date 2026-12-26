"""Combine independent reviews without inventing final labels."""
import argparse
import csv
from pathlib import Path
from metrics import read_jsonl, labels

def read_review(path, expected):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows)!=len(expected) or {r["id"] for r in rows}!=expected:
        raise ValueError("Each reviewer must complete every manifest ID exactly once")
    for row in rows:
        if row["labels"]!="uncertain":
            labels(row["labels"])
    return {r["id"]:r for r in rows}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reviewer1",type=Path)
    p.add_argument("reviewer2",type=Path)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    ids=[r["id"] for r in read_jsonl(Path(__file__).with_name("sample_manifest.jsonl"))]
    a,b=read_review(args.reviewer1,set(ids)),read_review(args.reviewer2,set(ids))
    with args.output.open("x",encoding="utf-8",newline="") as stream:
        w=csv.DictWriter(stream,fieldnames=["id","labels_reviewer_1","labels_reviewer_2","labels_final","review_status","notes"])
        w.writeheader()
        for sid in ids:
            w.writerow(dict(id=sid,labels_reviewer_1=a[sid]["labels"],labels_reviewer_2=b[sid]["labels"],
                labels_final="",review_status="pending",notes=""))
    print("Combined; independent adjudication still required for every ID.")

if __name__=="__main__":
    main()
