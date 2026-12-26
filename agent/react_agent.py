"""Bounded feedback orchestration. Never execute shell telemetry."""
import math
import time


def history_matches(events, artifact, fingerprint):
    expected = f"updated:{artifact}:{fingerprint}"
    return any(row.get("action") == "update_artifact" and row.get("result") == expected
               for row in events)


def run_feedback_loop(first_decision, first_trace, *, select, apply, verify,
                      max_steps=3, budget_seconds=90, clock=time.monotonic):
    if not 1 <= max_steps <= 4 or not math.isfinite(budget_seconds) or budget_seconds <= 0:
        raise ValueError("Invalid feedback budget")
    started = clock()
    decision, trace = first_decision, first_trace
    steps, feedback, results = [], [], []
    attempted = set()
    stop = "step_limit"
    for number in range(1, max_steps + 1):
        if clock() - started >= budget_seconds:
            stop = "time_budget"
            break
        action = decision.get("recommended_action")
        artifact = decision.get("action_params", {}).get("artifact_name")
        step = {"step": number, "proposal": trace.get("proposal"),
                "validation": trace.get("validation"), "action": action,
                "artifact_name": artifact, "selection_seconds": trace.get("selection_seconds")}
        steps.append(step)
        if (trace.get("validation") or {}).get("status") != "accepted":
            stop = "proposal_blocked"
            break
        if action == "observe_only":
            stop = "model_stop" if trace.get("proposal") else "no_eligible_action"
            break
        if action not in {"update_artifact", "increase_monitoring"}:
            stop = "unsupported_action"
            break
        key = (action, artifact)
        if key in attempted:
            stop = "duplicate_attempt"
            break
        attempted.add(key)
        try:
            result = apply(decision)
            if not isinstance(result, dict):
                raise ValueError("Invalid executor result")
        except AssertionError:
            raise
        except Exception as error:
            result = {"status": "error", "detail": type(error).__name__}
        result = dict(result, action=action)
        if artifact:
            result["artifact_name"] = artifact
        results.append(result)
        status = result.get("status", "error")
        confirmed = False
        try:
            confirmed = bool(verify(decision, result))
        except AssertionError:
            raise
        except Exception as error:
            step["verification_error"] = type(error).__name__
        entry = {"action": action, "artifact_name": artifact, "tool_status": status,
                 "confirmed": confirmed}
        step["observation"] = entry
        feedback.append(entry)
        # Never infer success solely from a POST response or retry an ambiguous write.
        if status not in {"executed", "already_applied", "unchanged"} or not confirmed:
            stop = "unconfirmed_or_failed_action"
            break
        if number == max_steps:
            break
        if clock() - started >= budget_seconds:
            stop = "time_budget"
            break
        try:
            decision, trace = select(list(feedback))
        except AssertionError:
            raise
        except Exception as error:
            steps.append({"step": number + 1, "selection_error": type(error).__name__})
            stop = "state_or_selection_error"
            break
    changed = [row for row in results if row.get("status") == "executed"]
    failures = [row for row in results if row.get("status") not in {"executed", "already_applied", "unchanged"}]
    failed_stop = stop in {"unconfirmed_or_failed_action", "proposal_blocked", "state_or_selection_error",
                           "duplicate_attempt", "unsupported_action"}
    representative = (changed or failures or results or [{"status": "no_action", "action": "observe_only"}])[0]
    if failed_stop:
        status = "partial" if changed and any(x["confirmed"] for x in feedback) else "error"
    else:
        status = representative.get("status", "error")
    return dict(representative, status=status,
                artifact_results=[row for row in results if row["action"] == "update_artifact"],
                react={"steps": steps, "feedback": feedback, "stop_reason": stop,
                       "elapsed_seconds": round(clock()-started, 3), "max_steps": max_steps,
                       "budget_seconds": budget_seconds, "budget_type": "soft_between_steps"})
