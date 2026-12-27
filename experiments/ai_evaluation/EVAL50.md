# Independent 50-sample annotation
Run from repository root on each reviewer's own computer using Python 3.10+ (prefer the same version as Duy).
```
python experiments/ai_evaluation/prepare_eval50.py
python -m pip install streamlit
```
Compare the printed manifest SHA256 with Duy before annotation. The sampling seed and quotas reproduce Duy's local subset; original 400-reference manifest is unchanged.
Windows PowerShell (Hoang):
```
$env:DACN_REVIEWER="reviewer2"
$env:PYTHONPATH="."
python -m streamlit run experiments/eval50/annotate.py --server.address 127.0.0.1 --server.port 8504
```
Linux (Huy):
```
DACN_REVIEWER=reviewer1 PYTHONPATH=. python -m streamlit run experiments/eval50/annotate.py --server.address 127.0.0.1 --server.port 8504
```
Open http://127.0.0.1:8504 locally. Read ANNOTATION_GUIDE.md first. Treat dataset commands as inert text; never execute them or visit their embedded URLs. Review independently, export CSV privately after completing all 50. Do not commit review files, notes or raw payloads.
This branch still has the historical classifier; updating benchmark to deployed classifier is a separate step. No new quality scores are claimed.
