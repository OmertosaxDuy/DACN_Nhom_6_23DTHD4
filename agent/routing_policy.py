from dataclasses import dataclass

DOWNLOAD_ATTEMPT_POINTS = 20


@dataclass
class RoutingDecision:
    risk_score: int
    risk_level: str
    route: str
    reason: str

def should_pin_to_honeypot(route: str, risk_level: str, command_rows: list[dict]) -> bool:
    return (
        route == "route_to_honeypot"
        and risk_level == "high"
        and any(row.get("suspicious") is True for row in command_rows)
    )


def calculate_risk_score(
    derived_facts: dict,
) -> int:
    behavior_points = {
        "system_discovery": 5,
        "account_discovery": 5,
        "network_discovery": 5,
        "file_discovery": 5,
        "database_discovery": 40,
        "credential_discovery": 40,
        "cloud_discovery": 40,
        "download_attempt": DOWNLOAD_ATTEMPT_POINTS,
    }
    detected_behaviors = set(derived_facts.get("detected_behaviors") or ())
    score = sum(behavior_points.get(behavior, 0) for behavior in detected_behaviors)
    return min(score, 100)


def decide_route(
    derived_facts: dict,
) -> RoutingDecision:
    score = calculate_risk_score(
        derived_facts
    )
    download_reason = (
        f" (download_attempt: +{DOWNLOAD_ATTEMPT_POINTS} before score cap)"
        if "download_attempt" in (derived_facts.get("detected_behaviors") or ())
        else ""
    )

    if score >= 60:
        return RoutingDecision(
            risk_score=score,
            risk_level="high",
            route="route_to_honeypot",
            reason=(
                "High-risk malicious behavior detected" + download_reason
            ),
        )

    if score >= 30:
        return RoutingDecision(
            risk_score=score,
            risk_level="medium",
            route="route_to_honeypot",
            reason=(
                "Suspicious behavior detected" + download_reason
            ),
        )

    return RoutingDecision(
        risk_score=score,
        risk_level="low",
        route="allow_normal",
        reason=(
            "No strong malicious evidence detected" + download_reason
        ),
    )
