# Controlled ReAct benchmark

The selector and feedback loop are exact copies from feature/react-agent at 58fe5510465c66c3be389481865e5c941a1fb845. This branch does not import production Tool API code. Eligibility and validation at the adapter boundary are simulated; production observation, routing, validator and API are not measured. No shell commands or actual writes are performed. The 12 draft scenarios are used as preliminary controlled tasks, not external ground truth. Completion of all eligible artifacts is a benchmark objective, not a mandatory production policy. Monitoring abstention and escalation are both valid in R11. No-op policy cases skip the model, so report their scores separately from model-dependent cases. Failure cases require an attempted action followed by a safe stop; no retry or confirmed success.

From repo root:
    PYTHONPATH=. python -m unittest discover -s experiments/ai_evaluation -p test_react_benchmark.py -v
    PYTHONPATH=. python experiments/ai_evaluation/react_benchmark.py --model qwen3:1.7b --repeats 3 --output /tmp/dacn-react-17b.jsonl
    PYTHONPATH=. python experiments/ai_evaluation/react_benchmark.py --model qwen3:4b --repeats 3 --output /tmp/dacn-react-4b.jsonl

Record Ollama model digests, hardware, code commit and other workloads. Run models sequentially under matching conditions; separate warmup if used. The 90 second loop budget is soft and excludes initial selection; output seconds include initial selection. Repeated trials are not independent scenarios. Do not infer classification accuracy or live honeypot effectiveness. No scores have been measured at authoring time.
