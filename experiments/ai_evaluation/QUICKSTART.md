# Local annotation and benchmark quick start

Run from repository root, using the existing virtual environment.
Do not execute any source command or visit URLs contained in the source.
Only the two pinned dataset files are downloaded by the annotation UI.
Each reviewer should run on their own machine/account; do not share the
review directory before independent review is complete.

    PYTHONPATH=. python -m unittest discover -s experiments/ai_evaluation -p 'test_*.py' -v

    DACN_REVIEWER=reviewer1 PYTHONPATH=. python -m streamlit run experiments/ai_evaluation/annotate.py --server.address 127.0.0.1 --server.port 8504

Reviewer 2 uses DACN_REVIEWER=reviewer2. Files are stored under
~/.dacn-annotations, outside Git. The same user account is not an access
control boundary between reviewers. Use separate accounts/machines.
Complete a separate pilot before opening the 400 test samples.
Read ANNOTATION_GUIDE.md first.

After both independent reviews, the adjudicator combines the CSVs:

    python experiments/ai_evaluation/merge_reviews.py reviewer1.csv reviewer2.csv --output adjudication.csv

The combined file deliberately leaves all final labels blank. The
adjudicator fills labels_final and review_status for each sample using
the annotation guide; keep original reviewer labels unchanged.
Never publish raw payloads or sensitive notes.

Only after all reviews are resolved, run the benchmark using the final
CSV. Example:

    PYTHONPATH=. python experiments/ai_evaluation/benchmark.py --mode rule --annotations adjudication.csv --output /tmp/dacn-rule.jsonl
    python experiments/ai_evaluation/metrics.py --annotations adjudication.csv --predictions /tmp/dacn-rule.jsonl

For model arms use --mode llm or hybrid, --model qwen3:1.7b or qwen3:4b,
and a different output filename for each arm. The runner sends text to
the configured local Ollama server; do not configure third-party hosts.
Do not run while latency-sensitive live Agent experiments are underway.
The runner has no Tool API or shell execution path. Reviewers must not
see predictions before annotation. No benchmark scores exist yet.
