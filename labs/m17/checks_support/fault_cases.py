"""Build file (optional checks): call the learner's main() with fake faults."""
import contextlib
import importlib.util
import io

import urllib3
from kubernetes.client.exceptions import ApiException

spec = importlib.util.spec_from_file_location("rollout_watch", "labs/m17/work/rollout_watch.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class Sink(io.StringIO):
    def reconfigure(self, **kwargs):  # main() asks stdout for line buffering
        pass


class Boom:
    def __init__(self, exc):
        self.exc = exc

    def read_namespaced_deployment(self, *args, **kwargs):
        raise self.exc


def run(exc):
    mod.connect = lambda args: (Boom(exc), None)
    err = io.StringIO()
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(Sink()):
        rc = mod.main(["--kubeconfig", "unused"])
    return rc, err.getvalue().strip()


print("api404 rc=%d msg=%s" % run(ApiException(status=404, reason="Not Found")))
print("conn rc=%d msg=%s" % run(urllib3.exceptions.MaxRetryError(None, "/apis/apps/v1")))
