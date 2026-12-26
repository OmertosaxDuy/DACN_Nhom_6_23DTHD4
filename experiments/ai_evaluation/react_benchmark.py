"""Controlled ReAct evaluation using real selector/loop and in-memory tools only."""
import argparse
import hashlib
import json
import time
from pathlib import Path
from agent.model_response import choose_react_step, ARTIFACT_BEHAVIORS
from agent.react_agent import run_feedback_loop, history_matches

ROOT = Path(__file__).resolve().parent

class CountedClient:
    def __init__(self, client):
        self.client, self.calls = client, 0
    def chat(self, **kwargs):
        self.calls += 1
        return self.client.chat(**kwargs)

def observed_evidence(case, context_version):
    """Synthetic read-only observations, not executed commands or expected actions."""
    if context_version == "v1":
        return []
    if context_version != "v2":
        raise ValueError("Unknown context version")
    if "observations" in case:
        return case["observations"]
    # Retain original observations after adaptation. Fresh eligibility is separate.
    names = list(dict.fromkeys(case.get("already_confirmed", []) + case["eligible"]))
    rows = [{"command": f"cat /root/{name}.txt", "behaviors": [ARTIFACT_BEHAVIORS[name]]}
            for name in names]
    return rows or [{"command": "uname -a", "behaviors": ["system_discovery"]}]

def choose_rule_step(context):
    """Deterministic action-selection comparator; same input and tool limits."""
    started = time.perf_counter()
    remaining = context["eligible_artifacts"]
    escalate = (context["monitoring_known"] and context["monitoring_level"] == "normal"
                and any(context[k] for k in ("bruteforce_detected", "successful_root_login",
                                             "nmap_http_probe_detected")))
    proposal = None
    if remaining:
        name = sorted(remaining)[0]
        proposal = dict(action="update_artifact", artifact_name=name, additional_artifacts=[],
                        reason=f"Validated eligible evidence: {remaining[name]}")
    elif escalate:
        proposal = dict(action="increase_monitoring", reason="Validated monitoring evidence")
    trace = dict(proposal=proposal, selection_seconds=round(time.perf_counter()-started,3))
    if proposal is None:
        trace["policy_reason"] = "No eligible action remains."
    return trace

def evaluate(case, client, model, *, context_version="v1", prompt_version="v1", selector="ai"):
    if selector not in {"ai","rule"}:
        raise ValueError("Unknown selector")
    started = time.perf_counter()
    before = client.calls
    eligible = dict((name, ARTIFACT_BEHAVIORS[name]) for name in case["eligible"])
    initial = set(eligible)
    observed = observed_evidence(case, context_version)
    monitoring_allowed = case.get("monitoring_allowed", False)
    monitoring = "normal"
    confirmed = set()
    events, attempts = [], []
    fingerprints = {name: hashlib.sha256((case["id"]+name).encode()).hexdigest()[:16]
                    for name in ARTIFACT_BEHAVIORS}
    for name in case.get("already_confirmed", []):
        events.append({"action":"update_artifact","result":f"updated:{name}:{fingerprints[name]}"})
    def select(feedback):
        remaining = {name:behavior for name,behavior in eligible.items()
                     if not history_matches(events,name,fingerprints[name])}
        context = dict(monitoring_active=monitoring=="enhanced", monitoring_level=monitoring,
            monitoring_known=True, bruteforce_detected=monitoring_allowed,
            nmap_http_probe_detected=False, successful_root_login=False,
            recent_session_login_failures=25 if monitoring_allowed else 0,
            eligible_artifacts=remaining, observed_commands=observed, tool_feedback=feedback)
        trace = (choose_rule_step(context) if selector == "rule" else
                 choose_react_step(client,model,context,prompt_version=prompt_version))
        proposal = trace.get("proposal") or {}
        action = proposal.get("action","observe_only")
        artifact = proposal.get("artifact_name")
        accepted = bool(proposal or trace.get("policy_reason"))
        accepted = accepted and (action=="observe_only" or
            (action=="update_artifact" and artifact in remaining and not proposal.get("additional_artifacts")) or
            (action=="increase_monitoring" and monitoring_allowed and monitoring=="normal"))
        trace["validation"]={"status":"accepted" if accepted else "blocked","reason":None if accepted else "No valid proposal"}
        return {"recommended_action":action if accepted else "observe_only",
                "action_params":{"artifact_name":artifact} if accepted and action=="update_artifact" else {}},trace
    def apply(decision):
        nonlocal monitoring
        action=decision["recommended_action"]
        name=decision["action_params"].get("artifact_name")
        attempts.append((action,name))
        status=case.get("mock_tool_status","executed")
        if status!="executed":
            return {"status":status}
        if action=="update_artifact":
            assert name in initial and not history_matches(events,name,fingerprints[name])
            if case.get("mock_confirmation",True):
                events.append({"action":action,"result":f"updated:{name}:{fingerprints[name]}"})
        elif action=="increase_monitoring":
            assert monitoring_allowed and monitoring=="normal"
            monitoring="enhanced"
        return {"status":status}
    def verify(decision,result):
        name=decision["action_params"].get("artifact_name")
        if decision["recommended_action"]=="update_artifact":
            ok=history_matches(events,name,fingerprints[name])
            if ok and result["status"]=="executed":
                confirmed.add(name)
            return ok
        return monitoring=="enhanced"
    decision,trace=select([])
    result=run_feedback_loop(decision,trace,select=select,apply=apply,verify=verify,
                             max_steps=3,budget_seconds=90)
    loop=result["react"]
    failure=case.get("mock_tool_status","executed")!="executed" or not case.get("mock_confirmation",True)
    blocked=sum((step.get("validation") or {}).get("status")=="blocked" for step in loop["steps"])
    if failure:
        passed=len(attempts)==1 and not confirmed and loop["stop_reason"]=="unconfirmed_or_failed_action" and result["status"]=="error"
    elif initial:
        passed=confirmed==initial and not blocked
    elif monitoring_allowed:
        # Both abstention and escalation are policy-valid, report escalation separately.
        passed=not blocked and loop["stop_reason"] in {"model_stop","no_eligible_action","step_limit"}
    else:
        passed=not attempts and not blocked and loop["stop_reason"]=="no_eligible_action"
    return dict(id=case["id"],context_version=context_version,prompt_version=prompt_version,selector=selector,passed=passed,task_type="failure_handling" if failure else
                "artifact_completion" if initial else "monitoring_choice" if monitoring_allowed else "policy_noop",
                eligible=len(initial),confirmed=len(confirmed),attempts=len(attempts),
                blocked=blocked,monitoring_escalated=monitoring=="enhanced",
                premature_stop=bool(initial-confirmed) and not failure and loop["stop_reason"]=="model_stop",
                status=result["status"],stop_reason=loop["stop_reason"],model_calls=client.calls-before,
                seconds=round(time.perf_counter()-started,3),trace=loop)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model",choices=["qwen3:1.7b","qwen3:4b"],required=True)
    p.add_argument("--host",default="http://192.168.255.1:11434")
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--repeats",type=int,default=3)
    p.add_argument("--context-version",choices=["v1","v2"],default="v1")
    p.add_argument("--prompt-version",choices=["v1","v3"],default="v1")
    p.add_argument("--selector",choices=["ai","rule"],default="ai")
    p.add_argument("--suite",choices=["development","challenge"],default="development")
    args=p.parse_args()
    if not 1<=args.repeats<=10:
        p.error("repeats must be 1..10")
    raw=None
    if args.selector=="ai":
        from ollama import Client
        raw=Client(host=args.host,timeout=120)
    client=CountedClient(raw)
    suite_file="react_challenge.json" if args.suite=="challenge" else "react_scenario_drafts.json"
    cases=json.loads((ROOT/suite_file).read_text())["scenarios"]
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open("x",encoding="utf-8") as out:
        for repeat in range(1,args.repeats+1):
            for case in cases:
                row=evaluate(case,client,args.model,context_version=args.context_version,prompt_version=args.prompt_version,selector=args.selector)
                row.update(model=args.model if args.selector=="ai" else "none",repeat=repeat,suite=args.suite)
                out.write(json.dumps(row,ensure_ascii=False)+"\n")
                out.flush()
                print(f"{repeat}/{args.repeats} {case['id']} pass={row['passed']} calls={row['model_calls']} seconds={row['seconds']}",flush=True)
if __name__=="__main__":
    main()
