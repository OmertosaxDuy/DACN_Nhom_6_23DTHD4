# Small classification pilot

24 synthetic command texts, seven supported behavior labels and three negative
examples. The reference labels are design-time author labels, not independently
reviewed gold or a representative sample of actual attacks. Inspect the JSON
and rationales before running; preserve this version for comparison. A human
reviewer should flag ambiguous labels without seeing model predictions. Do not
silently change reference labels after scoring. No command is executed, no
external dataset is downloaded, and no Tool API is called.

This runner reuses benchmark.evaluate and metrics.score without changing the
classifier or the existing 400-sample study. Reference labels are never passed
to the analyzer. Rule-only abstains when its rules do not cover a sample;
abstention is not the same as a correct empty label. Report coverage as well as
exact match, micro-F1, supported-label macro-F1, latency and model calls. The
existing LLM-only mode processes whole commands while hybrid may decompose them,
so results compare complete pipelines, not a pure single-variable model ablation.
The small set emphasizes interpretable discovery tasks and cannot establish
performance on all 13 labels, real attacks, or deception effectiveness.
Fixed execution order and model warmup may affect latency comparisons.

From repository root:
    PYTHONPATH=. python -m unittest discover -s experiments/ai_evaluation -p test_classification_pilot.py -v
    PYTHONPATH=. python -u experiments/ai_evaluation/classification_pilot.py --mode all --output-dir /tmp/dacn-classification-pilot

The output directory contains three prediction JSONL files and three metrics
JSON files. If interrupted, preserve partial results and use a fresh directory
or run only the missing mode. Never infer that an unrun test passed.
