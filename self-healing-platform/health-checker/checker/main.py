"""Kubernetes health checker: detect unhealthy pods/services, heal, log, notify."""

import logging
import time
from kubernetes import client, config
from kubernetes.client.rest import ApiException

from checker.config import settings
from checker.healing import HealingResult, restart_pod, rollout_restart
from checker.incidents import log_incident, mark_healed
from checker.notifier import notify

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("health-checker")

UNHEALTHY_REASONS = {
    "CrashLoopBackOff",
    "Error",
    "ImagePullBackOff",
    "ErrImagePull",
    "OOMKilled",
}


def load_kube_config() -> None:
    try:
        config.load_incluster_config()
        log.info("Using in-cluster Kubernetes config")
    except config.ConfigException:
        config.load_kube_config()
        log.info("Using local kubeconfig")


def pod_issues(pod: client.V1Pod) -> list[tuple[str, str, str]]:
    """Return list of (severity, reason, message)."""
    issues: list[tuple[str, str, str]] = []
    ns = pod.metadata.namespace
    name = pod.metadata.name

    if not pod.status or not pod.status.container_statuses:
        return issues

    for cs in pod.status.container_statuses:
        state = cs.state
        if state and state.waiting and state.waiting.reason in UNHEALTHY_REASONS:
            issues.append(
                (
                    "critical",
                    state.waiting.reason,
                    f"Container {cs.name}: {state.waiting.message or state.waiting.reason}",
                )
            )
        if state and state.terminated and state.terminated.reason in ("Error", "OOMKilled"):
            issues.append(
                (
                    "critical",
                    state.terminated.reason,
                    f"Container {cs.name} exited {state.terminated.exit_code}",
                )
            )

    # Readiness failures (service becomes unhealthy)
    if pod.status.conditions:
        for cond in pod.status.conditions:
            if cond.type == "Ready" and cond.status == "False" and cond.reason == "ContainersNotReady":
                issues.append(("warning", "NotReady", cond.message or "Pod not ready"))

    phase = pod.status.phase
    if phase == "Failed":
        issues.append(("critical", "PodFailed", f"Pod {ns}/{name} is Failed"))

    return issues


def service_has_no_endpoints(
    core_v1: client.CoreV1Api,
    endpoints_api: client.CoreV1Api,
    namespace: str,
    svc_name: str,
) -> bool:
    try:
        ep = endpoints_api.read_namespaced_endpoints(svc_name, namespace)
        if not ep.subsets:
            return True
        for subset in ep.subsets:
            if subset.addresses:
                return False
        return True
    except ApiException as e:
        if e.status == 404:
            return False
        raise


def owner_deployment_name(pod: client.V1Pod) -> str | None:
    if not pod.metadata.owner_references:
        return None
    for ref in pod.metadata.owner_references:
        if ref.kind == "ReplicaSet":
            # rs name is deploy-hash; use labels instead
            labels = pod.metadata.labels or {}
            return labels.get("app")
    return pod.metadata.labels.get("app") if pod.metadata.labels else None


def handle_pod(
    core_v1: client.CoreV1Api,
    apps_v1: client.AppsV1Api,
    pod: client.V1Pod,
) -> None:
    if pod.metadata.labels and pod.metadata.labels.get("app") == "health-checker":
        return
    if pod.metadata.labels and pod.metadata.labels.get("app") == "backend":
        return

    issues = pod_issues(pod)
    if not issues:
        return

    ns = pod.metadata.namespace
    name = pod.metadata.name
    severity, reason, message = issues[0]
    full_msg = f"{ns}/{name}: {message}"

    result: HealingResult
    deploy = owner_deployment_name(pod)
    if deploy and severity == "critical":
        result = rollout_restart(apps_v1, ns, deploy)
        if not result.success:
            result = restart_pod(core_v1, ns, name)
    else:
        result = restart_pod(core_v1, ns, name)

    incident_id = log_incident(
        resource_type="pod",
        resource_name=name,
        namespace=ns,
        severity=severity,
        reason=reason,
        message=full_msg,
        action_taken=result.action,
        healed="yes" if result.success else "no",
    )

    notify(
        title=f"[{severity.upper()}] {reason} — {name}",
        body=f"{full_msg}\nAction: {result.action} ({result.detail})",
        severity=severity,
    )

    if incident_id and result.success:
        mark_healed(incident_id, "yes")


def check_services(core_v1: client.CoreV1Api, namespace: str) -> None:
    v1 = client.CoreV1Api()
    try:
        services = v1.list_namespaced_service(namespace=namespace)
    except ApiException as e:
        log.error("List services failed: %s", e)
        return

    for svc in services.items:
        name = svc.metadata.name
        if name in ("kubernetes", "backend", "frontend"):
            continue
        selectors = svc.spec.selector
        if not selectors:
            continue
        if service_has_no_endpoints(core_v1, v1, namespace, name):
            log_incident(
                resource_type="service",
                resource_name=name,
                namespace=namespace,
                severity="critical",
                reason="NoEndpoints",
                message=f"Service {name} has no ready endpoints",
                action_taken="none",
                healed="no",
            )
            notify(
                title=f"[CRITICAL] Service unhealthy — {name}",
                body=f"Service {namespace}/{name} has no endpoints. Check pod readiness.",
                severity="critical",
            )


def run_loop() -> None:
    load_kube_config()
    core_v1 = client.CoreV1Api()
    apps_v1 = client.AppsV1Api()
    ns = settings.namespace

    log.info("Health checker started for namespace=%s interval=%ss", ns, settings.watch_interval_seconds)

    while True:
        try:
            pods = core_v1.list_namespaced_pod(namespace=ns)
            for pod in pods.items:
                handle_pod(core_v1, apps_v1, pod)
            check_services(core_v1, ns)
        except ApiException as e:
            log.error("Kubernetes API error: %s", e)
        except Exception as e:
            log.error("Unexpected error: %s", e)

        time.sleep(settings.watch_interval_seconds)


if __name__ == "__main__":
    run_loop()
