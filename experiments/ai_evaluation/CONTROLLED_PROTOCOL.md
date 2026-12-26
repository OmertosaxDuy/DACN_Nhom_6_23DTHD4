# Alternative evaluation protocol — controlled benchmark

Status: source screening completed; no external ground truth imported and no benchmark results yet.

## External references
- Atomic Red Team: https://github.com/redcanaryco/atomic-red-team — community test library mapped to ATT&CK, not real honeypot traffic.
- MITRE ATT&CK: https://attack.mitre.org/techniques/
- Candidate command dataset: https://huggingface.co/datasets/saretun/mitre-attack-commands — provenance and annotation reliability not yet verified; do not use as gold.
- Existing Cowrie corpus remains unchanged; session-level labels cannot be assigned to each command.

## Conservative mapping candidates
T1082 -> system_discovery
T1083 -> file_discovery
T1016 -> network_discovery
T1033 -> account_discovery
These are conceptual mappings, not validated row labels. Inspect each selected text for scope and additional operations before acceptance. Do not map all ATT&CK execution/persistence/credential techniques mechanically. Do not run any external test commands. Do not claim full coverage of DACN's 13 labels.

## Controlled Agent benchmark
Use synthetic observations with explicit evidence, eligible artifact sets, prior history, and mock tool replies. Freeze expected outcomes before running models. Evaluate allowed decision sets rather than one arbitrary action order. Separate schema/policy validity, task completion, confirmed writes, premature stopping, invalid or duplicate actions, ambiguous feedback handling, model calls and elapsed time. Distinguish a model's proposal from deterministic validation and execution. Use the same scenarios and settings for 1.7B and 4B; record model digests and code revision. Mock failures must not affect live Tool API. Do not count mocked results as real writes or attacker engagement.

Use a small reviewed controlled suite first, then a separately reported external text subset if its labels can be verified. Existing 400-row annotation work is preserved. No manual 400-row review required for this preliminary controlled suite, but no claims about real-world classification accuracy from synthetic cases alone.
