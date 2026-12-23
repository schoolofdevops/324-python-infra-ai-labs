"""Build file: call the learner's decide() on typed objects. Needs no cluster."""
import importlib.util
import sys

from kubernetes import client as k

PATH = sys.argv[1] if len(sys.argv) > 1 else "labs/m17/work/rollout_watch.py"
spec = importlib.util.spec_from_file_location("rollout_watch", PATH)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def dep(replicas=2, gen=2, observed=2, updated=2, available=2, total=2, conds=None, status=True):
    st = k.V1DeploymentStatus(
        observed_generation=observed,
        updated_replicas=updated,
        available_replicas=available,
        replicas=total,
        conditions=conds,
    )
    return k.V1Deployment(
        metadata=k.V1ObjectMeta(name="web", namespace="rollout-lab", generation=gen),
        spec=k.V1DeploymentSpec(
            replicas=replicas,
            selector=k.V1LabelSelector(match_labels={"app": "web"}),
            template=k.V1PodTemplateSpec(),
        ),
        status=st if status else None,
    )


exceeded = [k.V1DeploymentCondition(type="Progressing", status="False", reason="ProgressDeadlineExceeded")]
cases = {
    "complete": mod.decide(dep(), False),
    "lag": mod.decide(dep(gen=3, observed=2), False),
    "oldleft": mod.decide(dep(total=3), False),
    "none": mod.decide(dep(updated=1, available=None, total=1), False),
    "late": mod.decide(dep(updated=1, total=3), True),
    "cond": mod.decide(dep(updated=1, total=3, conds=exceeded), False),
    "nostatus": mod.decide(dep(status=False), False),
}
print(" ".join(f"{name}={value}" for name, value in cases.items()))
