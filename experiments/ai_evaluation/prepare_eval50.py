"""Prepare identical 50-reference annotation subset on each reviewer machine."""
import json
import random
import shutil
import hashlib
from collections import defaultdict, Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEST = ROOT.parent / "eval50"
QUOTAS = {"2021_2022/complex": 35, "2021_2022/simple": 3,
          "2024/complex": 10, "2024/simple": 2}

def main():
    rows = [json.loads(line) for line in
            (ROOT / "sample_manifest.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(rows) == len({r["id"] for r in rows}) == 400
    groups = defaultdict(list)
    for row in rows:
        groups[row["group"]].append(row)
    rng = random.Random(27122026)
    selected = []
    for group, count in QUOTAS.items():
        selected.extend(rng.sample(groups[group], count))
    assert len(selected) == len({r["id"] for r in selected}) == 50
    data = "".join(json.dumps(r) + "\n" for r in selected).encode("utf-8")
    DEST.mkdir(exist_ok=True)
    target = DEST / "sample_manifest.jsonl"
    if target.exists() and target.read_bytes().replace(b"\r\n", b"\n") != data:
        raise SystemExit("Existing subset differs; do not overwrite.")
    target.write_bytes(data)
    for name in ("benchmark.py", "metrics.py", "reproduce.py", "merge_reviews.py",
                 "ANNOTATION_GUIDE.md", "annotate.py"):
        content = (ROOT / name).read_text(encoding="utf-8")
        if name == "annotate.py":
            content = content.replace(".dacn-annotations", ".dacn-annotations-50")
        dest = DEST / name
        if dest.exists() and dest.read_text(encoding="utf-8") != content:
            raise SystemExit("Existing local file differs: " + name)
        dest.write_text(content, encoding="utf-8")
    print("Selected:", len(selected))
    print("Distribution:", dict(Counter(r["group"] for r in selected)))
    print("Manifest SHA256:", hashlib.sha256(data).hexdigest())
    print("Ready:", DEST)

if __name__ == "__main__":
    main()
