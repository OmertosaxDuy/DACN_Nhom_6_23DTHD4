# ReAct V3 integration candidate

The selector is copied verbatim from evaluation commit
c51eea25a98c9439fb9afd44ef75f29d4b8ac819. Production already sends actual
observed_commands and verified tool_feedback. Do not synthesize observations
from eligibility in production. No analysis classifier, artifact whitelist,
API validator, gateway, feedback loop, or deployment default is changed.
Set DACN_REACT_ENABLED=1 and DACN_REACT_PROMPT_VERSION=v3 to opt in.
The default remains v1. EXECUTE_ACTIONS=false is suitable for direct
run_agent_cycle dry runs; do not use the realtime watcher for read-only testing
because routing/pin side effects are separate. Do not change deployed services
until the worktree integration has been tested.

From repository root, using the existing project virtual environment:
    PYTHONPATH=. python -m unittest agent.test_react_prompt -v

For a known lab session, use the exact source IP and session ID from Tool API
telemetry. First test with EXECUTE_ACTIONS=false. Verify the selected proposal,
actual evidence and prompt_version. For a fresh authorized lab session, stop
the competing realtime agent before a direct live cycle, preserve artifact
state and restore the service afterward. Verify both the history and actual
decoy contents; history alone is not a physical-content verification.
A successful dry run does not prove multi-step live execution.
The budget is soft between steps, not a hard model timeout. Multi-IP processing
is sequential and physical decoy files are shared across sessions.
