"""Build file: call the learner's restart() with fake API objects. Needs no cluster."""
import contextlib
import importlib.util
import io
import sys
from types import SimpleNamespace

sys.path.insert(0, "labs/m17/checks_support")
from decide_cases import dep  # noqa: E402  (also loads the learner module path from argv)

PATH = "labs/m17/work/rollout_watch.py"
spec = importlib.util.spec_from_file_location("rollout_watch", PATH)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class FakeApps:
    def __init__(self, deployment):
        self.deployment = deployment
        self.calls = []

    def read_namespaced_deployment(self, name, namespace, **kwargs):
        return self.deployment

    def patch_namespaced_deployment(self, name, namespace, body, **kwargs):
        self.calls.append("dry" if kwargs.get("dry_run") == "All" else "real")
        return None


class FakeCore:
    def list_namespaced_pod(self, *args, **kwargs):
        return SimpleNamespace(items=[])


def run(namespace, deployment, apply):
    apps = FakeApps(deployment)
    args = SimpleNamespace(
        namespace=namespace, name="web", apply=apply, deadline=5.0, interval=0.1,
        save_capture=None, stream=False, restart=True, list=False,
    )
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        rc = mod.restart(apps, FakeCore(), args)
    return rc, ",".join(apps.calls) or "none", out.getvalue()


rc, calls, text = run("kube-system", dep(), True)
print(f"outside rc={rc} calls={calls} refuse={'REFUSE kube-system/web' in text}")
rc, calls, text = run("rollout-lab", dep(updated=1, total=3), True)
print(f"stuck rc={rc} calls={calls} refuse={'REFUSE rollout-lab/web' in text}")
rc, calls, text = run("rollout-lab", dep(), False)
print(f"dryrun rc={rc} calls={calls}")
rc, calls, text = run("rollout-lab", dep(), True)
print(f"apply rc={rc} calls={calls}")
