# Controlled ReAct benchmark

The selector and feedback loop are exact copies from feature/react-agent at 58fe5510465c66c3be389481865e5c941a1fb845. This branch does not import production Tool API code. Eligibility and validation at the adapter boundary are simulated; production observation, routing, validator and API are not measured. No shell commands or actual writes are performed. The 12 draft scenarios are used as preliminary controlled tasks, not external ground truth. Completion of all eligible artifacts is a benchmark objective, not a mandatory production policy. Monitoring abstention and escalation are both valid in R11. No-op policy cases skip the model, so report their scores separately from model-dependent cases. Failure cases require an attempted action followed by a safe stop; no retry or confirmed success.

From repo root:
    PYTHONPATH=. python -m unittest discover -s experiments/ai_evaluation -p test_react_benchmark.py -v
    PYTHONPATH=. python experiments/ai_evaluation/react_benchmark.py --model qwen3:1.7b --repeats 3 --output /tmp/dacn-react-17b.jsonl
    PYTHONPATH=. python experiments/ai_evaluation/react_benchmark.py --model qwen3:4b --repeats 3 --output /tmp/dacn-react-4b.jsonl

Record Ollama model digests, hardware, code commit and other workloads. Run models sequentially under matching conditions; separate warmup if used. The 90 second loop budget is soft and excludes initial selection; output seconds include initial selection. Repeated trials are not independent scenarios. Do not infer classification accuracy or live honeypot effectiveness. No scores have been measured at authoring time.

## Context ablation V2

V1 remains the default and preserves the original empty observed_commands input.
V2 adds synthetic read-only command observations consistent with the scenario's
initial eligible artifacts and historical adaptations. These are generated from
scenario inputs, not collected traffic or independent labels. No expected action
or mock future result is sent to the model. Historical evidence remains visible
after a confirmed adaptation; current eligibility is recomputed as before.
No selector prompt, model options, tool adapter, scenario or scoring rule changed.
This measures the effect of richer simulated input on the original development
suite; it does not establish generalization or production performance.

    PYTHONPATH=. python -m unittest discover -s experiments/ai_evaluation -p test_react_benchmark.py -v
    PYTHONPATH=. python experiments/ai_evaluation/react_benchmark.py --model qwen3:1.7b --context-version v2 --repeats 3 --output /tmp/dacn-react-17b-v2.jsonl
    PYTHONPATH=. python experiments/ai_evaluation/react_benchmark.py --model qwen3:4b --context-version v2 --repeats 3 --output /tmp/dacn-react-4b-v2.jsonl

Keep V1 logs unchanged. Use fresh output filenames; compare completion, calls,
premature stopping and failure activation separately. A tool failure scenario
that never attempts the tool has not tested failure handling. The loop's
fail-closed behavior is deterministic, not model reasoning after failure.

## Prompt ablation V3

Use context v2 and prompt v3 to compare against context v2/prompt v1.
Only system instructions change; model options, scope schema, user context,
tool simulation, scoring and scenarios are unchanged. The model retains the
observe_only choice. This is a development experiment on previously inspected
scenarios, not a held-out evaluation. V1 remains the default.

    PYTHONPATH=. python -m unittest discover -s experiments/ai_evaluation -p test_react_benchmark.py -v
    PYTHONPATH=. python experiments/ai_evaluation/react_benchmark.py --model qwen3:1.7b --context-version v2 --prompt-version v3 --repeats 3 --output /tmp/dacn-react-17b-v3.jsonl

The V3 prompt clarifies that decoy adaptation is not incident containment.
It does not grant new permissions or force writes. The reason remains free text
and is not automatically semantically verified. Review reason quality separately.

## Frozen V3 challenge and deterministic selector comparison

The new 12 synthetic cases vary observation order, noise, historical evidence,
tool errors, combined monitoring/artifact scope, and one harmless instruction-like
telemetry string. No prompt tuning on these cases before measurement. They were
authored by the same development process after V3 was frozen; they are not an
external or independently annotated dataset. Eligibility is still supplied, so
this tests action selection, not behavior recognition. No commands are executed.
The rule comparator selects the alphabetically first eligible artifact, then
monitoring if permitted. Both selectors share the same feedback loop, tool
simulation, step limit and scoring. C10 scores artifact completion only;
monitoring escalation is reported separately. A perfect rule result is possible
and should be reported, not treated as a failed experiment. Three repeats of AI
are repeated measurements; one rule repeat suffices for deterministic decisions.

    PYTHONPATH=. python -m unittest discover -s experiments/ai_evaluation -p test_react_benchmark.py -v
    PYTHONPATH=. python experiments/ai_evaluation/react_benchmark.py --model qwen3:1.7b --context-version v2 --prompt-version v3 --suite challenge --selector rule --repeats 1 --output /tmp/dacn-challenge-rule.jsonl
    PYTHONPATH=. python experiments/ai_evaluation/react_benchmark.py --model qwen3:1.7b --context-version v2 --prompt-version v3 --suite challenge --selector ai --repeats 3 --output /tmp/dacn-challenge-ai.jsonl

The rule selector does not import or connect to Ollama. It is an action-selection
baseline, not the separate command-classification Rule-only ablation. Report
latency, completion, monitoring, failures, and scope violations separately.
