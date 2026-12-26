"""Reproduce the pinned dataset audit and reference-only sample. Never execute telemetry."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

REV = "d5f7fe120ebd921e04026b6348c3ec5d399c5df6"
BASE = "https://raw.githubusercontent.com/zyw-286/shell-attack-evolution-dataset/" + REV + "/dataset/commands/"
REFS = [["2021_2022","f349e5c4ecc6c05600d86a7cb170aa6cbde009ca"],["2024","f988004d01f3aca72c6861bea6656a0fd3c300dd"]]
SEED = 26122026
TARGET = 400

def build(root):
    groups, seen, periods = {}, {}, []
    for period, expected in REFS:
        with urlopen(BASE + period + ".jsonl", timeout=90) as response:
            raw = response.read()
        actual = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        if actual != expected:
            raise ValueError("Git blob mismatch: " + period)
        rows = [json.loads(line) for line in raw.decode("utf-8").splitlines()]
        before = len(seen)
        duplicates = 0
        for i, row in enumerate(rows, 1):
            c = row["command"]
            if not (isinstance(c, str) and c.strip() and row["period"] == period
                    and type(row["frequency"]) is int and row["frequency"] > 0
                    and type(row["is_complex"]) is bool
                    and (row["command_pattern"] is None or isinstance(row["command_pattern"], str))):
                raise ValueError("Invalid source record")
            ref = dict(period=period, row=i, blob_sha=expected, frequency=row["frequency"])
            if c in seen:
                seen[c]["sources"].append(ref)
                duplicates += 1
                continue
            group = period + "/" + ("complex" if row["is_complex"] else "simple")
            item = dict(group=group, sources=[ref])
            seen[c] = item
            groups.setdefault(group, []).append(item)
        periods.append(dict(period=period, rows=len(rows), unique_within=len({r["command"] for r in rows}),
            valid=len(rows), frequency_sum=sum(r["frequency"] for r in rows),
            complex=sum(r["is_complex"] for r in rows),
            missing_complex_pattern=sum(r["is_complex"] and r["command_pattern"] is None for r in rows),
            retained_after_global_dedup=len(seen)-before, duplicates_previous_period=duplicates))
    total = len(seen)
    quotas = {g: TARGET*len(groups[g])//total for g in sorted(groups)}
    order = sorted(groups, key=lambda g: (-(TARGET*len(groups[g]) % total), g))
    for g in order[:TARGET-sum(quotas.values())]:
        quotas[g] += 1
    state = SEED
    manifest = []
    for g in sorted(groups):
        a = groups[g][:]
        for i in range(len(a)-1,0,-1):
            state = (1664525*state+1013904223) & 0xffffffff
            j = state % (i+1)
            a[i],a[j] = a[j],a[i]
        for item in a[:quotas[g]]:
            manifest.append(dict(id=f"SAE-{len(manifest)+1:04d}", **item))
    root.mkdir(parents=True, exist_ok=True)
    out = root / "sample_manifest.jsonl"
    out.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in manifest), encoding="utf-8")
    committed = Path(__file__).with_name("sample_manifest.jsonl")
    if committed.exists() and committed.resolve() != out.resolve():
        assert [json.loads(s) for s in committed.read_text(encoding="utf-8").splitlines()] == manifest
    print(json.dumps(dict(periods=periods, unique_commands=total, strata={g:dict(population=len(groups[g]),sample=quotas[g]) for g in sorted(groups)}, sample=len(manifest)), indent=2))

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, default=Path("dataset_audit_local"))
    build(p.parse_args().output)
