# Literal analysis refinement

This change addresses incorrect directory-listing labels, relative decoy names,
and ambiguous punctuation in direct single-operand cat commands. Exact relative
names indicate attempted access to a decoy-like name, not proof of current
directory, file identity or successful reads. They retain suspicious evidence
for the existing lab adaptation policy; risk and eligibility can therefore
change relative to the old classifier. Punctuation variants are explicitly
unresolved and contribute no label or risk points on their own. This deliberately
trades recall for avoiding automatic adaptation from unverified spellings;
it does not establish benign intent. Arbitrary filenames, other directories,
complex syntax and other commands still fall back to the existing classifier.
No tool permissions, risk weights or gateway logic changed. The new rules
must not be interpreted as filesystem verification. The old measured pilot
belongs to the previous classifier version; rerun a separate comparison if
claiming performance gains. Cache regression fixtures now use stat rather
than ls because literal ls intentionally bypasses the cache.

Offline tests:
    PYTHONPATH=. python -m unittest agent.test_literal_analysis agent.test_campaign_performance agent.test_react_agent agent.test_react_prompt agent.test_model_response -v

Do not enable live writes merely because the offline tests pass. Run a direct
dry cycle on actual telemetry before a fresh authorized lab session.
