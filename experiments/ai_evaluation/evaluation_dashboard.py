"""Read-only standalone evaluation dashboard; no live agent imports."""
import json
import tarfile
import statistics
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="DeceptAI | AI Evaluation", layout="wide")
st.title("DeceptAI | AI Evaluation")
st.caption("Offline functional evaluation · independent of live ReAct services")
st.warning("TN2: author-designed draft functional fixtures, not independent ground truth. TN1 CasinoLimit: pending.")
archive = st.file_uploader("Upload dacn-tn2-results.tar.gz", type=["gz"])
if archive is None:
    st.info("Upload the saved benchmark archive. No inference or tool execution is performed.")
    st.stop()

modes = {"rule": "Rule-only", "llm": "SLM-only", "hybrid": "Hybrid"}
target = {"database_discovery", "credential_discovery", "cloud_discovery"}
try:
    with tarfile.open(fileobj=archive, mode="r:gz") as tar:
        def read(name):
            member = tar.getmember(name)
            if not member.isfile() or member.size > 2_000_000:
                raise ValueError("Invalid archive member")
            return tar.extractfile(member).read()
        summary, details, per_label = [], [], []
        hashes = set()
        for mode, name in modes.items():
            prefix = "dacn-tn2-full-01/" + mode
            report = json.loads(read(prefix + "-metrics.json"))
            rows = [json.loads(line) for line in read(prefix + ".jsonl").splitlines()]
            m = report["metrics"]
            hashes.add(report["fixture_sha256"])
            if report["smoke"] or report["mode"] != mode or len(rows) != 80 or len({r["id"] for r in rows}) != 80 or m["n"] != 80:
                raise ValueError("Unexpected result set")
            if sum(r["model_calls"] for r in rows) != m["model_calls"]:
                raise ValueError("Model call count mismatch")
            summary.append({"Method": name, "Exact match (%)": 100*m["target_exact"],
                "Macro F1 (%)": 100*statistics.mean(v["f1"] for v in m["per_target"].values()),
                "Coverage (%)": 100*m["status_counts"]["ok"]/m["n"],
                "Mean latency (s)": m["mean_seconds"], "P95 (s)": m["p95_seconds"],
                "SLM calls": m["model_calls"], "Abstain": m["status_counts"]["abstain"],
                "Errors": m["status_counts"]["error"], "Timeouts": m["status_counts"]["timeout"]})
            for label, values in m["per_target"].items():
                per_label.append({"Method":name,"Label":label,"Recall (%)":100*values["recall"],
                    "F1 (%)":100*values["f1"],"TP":values["tp"],"FP":values["fp"],"FN":values["fn"]})
            details.extend({"Method":name, **r, "labels":", ".join(r["labels"])} for r in rows)
        if len(hashes) != 1:
            raise ValueError("Fixture hashes differ")
except Exception as exc:
    st.error("Unable to read benchmark archive: " + str(exc))
    st.stop()

df = pd.DataFrame(summary).set_index("Method")
a,b,c,d = st.columns(4)
a.metric("Functional samples",80)
b.metric("Evaluations",240)
c.metric("Hybrid exact match",f'{df.loc["Hybrid","Exact match (%)"]:.2f}%')
d.metric("Hybrid SLM calls",int(df.loc["Hybrid","SLM calls"]))
st.subheader("Classification comparison")
st.bar_chart(df[["Exact match (%)","Macro F1 (%)","Coverage (%)"]])
st.dataframe(df.round(6))
left,right=st.columns(2)
with left:
    st.subheader("Mean latency (seconds)")
    st.bar_chart(df["Mean latency (s)"])
with right:
    st.subheader("SLM calls")
    st.bar_chart(df["SLM calls"])
st.subheader("Target behavior recall")
labels=pd.DataFrame(per_label)
st.bar_chart(labels.pivot(index="Label",columns="Method",values="Recall (%)"))
st.dataframe(labels.round(3),hide_index=True)
st.subheader("Prediction evidence")
selected=st.selectbox("Method",list(modes.values()))
st.dataframe(pd.DataFrame(details).query("Method == @selected"),hide_index=True)
st.caption("Fixture SHA-256: "+next(iter(hashes)))
st.caption("Read-only archived results. No live telemetry, routing, database writes, shell execution or Ollama calls.")
