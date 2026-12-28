"""Bounded classification cache and campaign snapshot draining.

Cache only validated per-command semantic output, never an observation or its
risk/adaptation facts. Keys partition by session, model, policy method and LLM
client identity. Cache lives only in this worker process. Repeated occurrences
still produce repeated analysis rows and retain their evidence count/order.
"""
from collections import OrderedDict
from copy import deepcopy
from threading import Lock

MAX_CACHE_ENTRIES = 512
_CACHE = OrderedDict()
_LOCK = Lock()
ALLOWED_ARTIFACTS = {"cloud_keys", "db_config", "backup_credentials"}


def clear_analysis_cache():
    with _LOCK:
        _CACHE.clear()


def analyze_cached(analyzer, observation):
    facts = observation.get("derived_facts", {})
    commands = facts.get("recent_attacker_commands") or []
    session_id = observation.get("sessions", {}).get("latest_root_session_id")
    if (not session_id or len(commands) != 1
            or not isinstance(commands[0], str)):
        return analyzer._analyze_batch(observation)

    method = analyzer._analyze_batch
    policy = getattr(method, "__func__", None)
    if policy is None:
        return method(observation)
    key = (str(session_id), analyzer.model, policy,
           id(analyzer.llm_client), commands[0],
           bool(getattr(analyzer, "session_context", False)),
           bool(getattr(analyzer, "rag", False)),
           tuple(observation.get("_analysis_prior_commands", ())))
    with _LOCK:
        entry = _CACHE.get(key)
        # Retain/check the client object to prevent object-ID reuse collisions.
        if entry is not None and entry["client"] is analyzer.llm_client:
            _CACHE.move_to_end(key)
            items = deepcopy(entry["items"])
            behaviors = list(entry["behaviors"])
        else:
            entry = None

    if entry is not None:
        for cached_item in items:
            cached_item["cache_hit"] = True
        current_facts = dict(facts)
        current_facts.update(
            detected_behaviors=behaviors,
            other_behaviors=[],
            suspicious_command_count=sum(
                item["suspicious"] is True for item in items
            ),
            overall_confidence=0.0,
        )
        print("[ANALYSIS CACHE] hit", flush=True)
        return {
            "command_analysis": items,
            "facts": current_facts,
            "evidence": list(behaviors),
            "evidence_count": len(behaviors),
        }

    result = method(observation)  # Exceptions/incomplete output are not cached.
    items = result.get("command_analysis")
    behaviors = result.get("facts", {}).get("detected_behaviors")
    if (isinstance(items, list) and len(items) == 1
            and isinstance(items[0], dict)
            and items[0].get("command") == commands[0]
            and isinstance(items[0].get("suspicious"), bool)
            and isinstance(behaviors, list)):
        with _LOCK:
            _CACHE[key] = {
                "client": analyzer.llm_client,
                "items": deepcopy(items),
                "behaviors": list(behaviors),
            }
            _CACHE.move_to_end(key)
            while len(_CACHE) > MAX_CACHE_ENTRIES:
                _CACHE.popitem(last=False)
    return result


def drain_pending_artifacts(agent, result, src_ip, session_id):
    """After one successful update, finish the other two from its snapshot.

Refresh real history before EACH decision, revalidate, and use the existing
executor (including the campaign runner's POST guard). Never fabricate history,
repeat an already-completed artifact, or invoke the LLM here. Other new command
telemetry remains the responsibility of the next watcher iteration.
"""
    if not isinstance(result, dict):
        raise RuntimeError("Agent cycle returned no result")
    if result.get("model_response") is not None or not agent.EXECUTE_ACTIONS:
        return result
    action = result.get("action_result") or {}
    decision = result.get("decision") or {}
    if (action.get("status") != "executed"
            or decision.get("recommended_action") != "update_artifact"):
        return result
    first = decision.get("action_params", {}).get("artifact_name")
    if first not in ALLOWED_ARTIFACTS:
        raise ValueError("Unexpected initial artifact")

    observation = deepcopy(result["observation"])
    if observation.get("sessions", {}).get("latest_root_session_id") != session_id:
        raise ValueError("Snapshot session does not match bound campaign")
    analysis = result["analysis"]
    completed = {first}
    latest = result

    for _ in range(len(ALLOWED_ARTIFACTS) - 1):
        agent.prepare_artifact_adaptation(observation, analysis, session_id)
        if not observation.get("pending_adaptation_behavior"):
            break
        next_decision = agent.DecisionAgent().decide(
            analysis=analysis, observation=observation,
        )
        valid, reason = agent.validate_decision(next_decision, observation)
        if not valid:
            raise ValueError(f"Pending artifact decision rejected: {reason}")
        if next_decision.get("recommended_action") != "update_artifact":
            break
        artifact = next_decision.get("action_params", {}).get("artifact_name")
        if artifact not in ALLOWED_ARTIFACTS or artifact in completed:
            raise ValueError("Pending history made no progress; duplicate blocked")

        print(
            f"[PENDING] snapshot update artifact={artifact} "
            f"fingerprint={observation.get('evidence_fingerprint')}",
            flush=True,
        )
        next_action = agent.execute_decision(
            decision=next_decision, src_ip=src_ip,
            session_id=session_id, observation=observation,
        )
        latest = dict(
            result, decision=next_decision, action_result=next_action,
            observation=deepcopy(observation),
        )
        if not isinstance(next_action, dict) or next_action.get("status") != "executed":
            raise RuntimeError(f"Pending artifact update did not execute: {artifact}")
        completed.add(artifact)
        print(f"[PENDING] executed artifact={artifact}", flush=True)

    return latest
