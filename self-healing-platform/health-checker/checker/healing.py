import logging
import time
from dataclasses import dataclass

from kubernetes import client
from kubernetes.client.rest import ApiException

log = logging.getLogger(__name__)

# Avoid healing the same pod twice within this window
_COOLDOWN: dict[str, float] = {}
COOLDOWN_SECONDS = 120


@dataclass
class HealingResult:
    action: str
    success: bool
    detail: str


def _cooldown_key(namespace: str, name: str) -> str:
    return f"{namespace}/{name}"


def _in_cooldown(namespace: str, name: str) -> bool:
    key = _cooldown_key(namespace, name)
    last = _COOLDOWN.get(key, 0)
    return (time.time() - last) < COOLDOWN_SECONDS


def _mark_cooldown(namespace: str, name: str) -> None:
    _COOLDOWN[_cooldown_key(namespace, name)] = time.time()


def restart_pod(core_v1: client.CoreV1Api, namespace: str, pod_name: str) -> HealingResult:
    if _in_cooldown(namespace, pod_name):
        return HealingResult("restart_pod", False, "cooldown active")

    try:
        core_v1.delete_namespaced_pod(
            name=pod_name,
            namespace=namespace,
            grace_period_seconds=0,
            body=client.V1DeleteOptions(),
        )
        _mark_cooldown(namespace, pod_name)
        log.info("Deleted pod %s/%s to trigger restart", namespace, pod_name)
        return HealingResult("restart_pod", True, f"deleted pod {pod_name}")
    except ApiException as e:
        log.error("Failed to delete pod %s: %s", pod_name, e)
        return HealingResult("restart_pod", False, str(e.reason))


def rollout_restart(apps_v1: client.AppsV1Api, namespace: str, deployment_name: str) -> HealingResult:
    key = _cooldown_key(namespace, f"deploy/{deployment_name}")
    if _COOLDOWN.get(key, 0) and (time.time() - _COOLDOWN[key]) < COOLDOWN_SECONDS:
        return HealingResult("rollout_restart", False, "cooldown active")

    try:
        deploy = apps_v1.read_namespaced_deployment(deployment_name, namespace)
        template = deploy.spec.template.metadata
        annotations = template.annotations or {}
        annotations["self-healing/rollout"] = str(int(time.time()))
        template.annotations = annotations
        deploy.spec.template.metadata = template
        apps_v1.patch_namespaced_deployment(deployment_name, namespace, deploy)
        _COOLDOWN[key] = time.time()
        log.info("Rollout restart for deployment %s/%s", namespace, deployment_name)
        return HealingResult("rollout_restart", True, f"patched deployment {deployment_name}")
    except ApiException as e:
        return HealingResult("rollout_restart", False, str(e.reason))
