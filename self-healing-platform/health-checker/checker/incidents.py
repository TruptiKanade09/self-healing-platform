import logging

import requests

from checker.config import settings

log = logging.getLogger(__name__)


def log_incident(
    *,
    resource_type: str,
    resource_name: str,
    namespace: str,
    severity: str,
    reason: str,
    message: str,
    action_taken: str,
    healed: str = "pending",
) -> int | None:
    payload = {
        "resource_type": resource_type,
        "resource_name": resource_name,
        "namespace": namespace,
        "severity": severity,
        "reason": reason,
        "message": message,
        "action_taken": action_taken,
        "healed": healed,
        "cluster": settings.cluster_name,
    }
    url = f"{settings.backend_url.rstrip('/')}/api/incidents"
    try:
        r = requests.post(url, json=payload, timeout=10)
        r.raise_for_status()
        return r.json().get("id")
    except requests.RequestException as e:
        log.error("Failed to log incident to backend: %s", e)
        return None


def mark_healed(incident_id: int, healed: str = "yes") -> None:
    url = f"{settings.backend_url.rstrip('/')}/api/incidents/{incident_id}"
    try:
        requests.patch(url, params={"healed": healed}, timeout=10)
    except requests.RequestException as e:
        log.error("Failed to update incident %s: %s", incident_id, e)
