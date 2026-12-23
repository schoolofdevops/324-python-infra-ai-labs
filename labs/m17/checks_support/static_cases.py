"""Build file: static facts about the learner's script."""
import ast
import sys

tree = ast.parse(open("labs/m17/work/rollout_watch.py").read())
explicit = True
loads = 0
monotonic = False
wall = False
dry_all = False
shell_true = False
for node in ast.walk(tree):
    if isinstance(node, ast.Call):
        name = ast.unparse(node.func)
        kws = {kw.arg: kw.value for kw in node.keywords}
        if name.endswith("load_kube_config"):
            loads += 1
            explicit = explicit and "config_file" in kws and "context" in kws
        if name == "time.monotonic":
            monotonic = True
        if name == "time.time":
            wall = True
        if "dry_run" in kws and isinstance(kws["dry_run"], ast.Constant) and kws["dry_run"].value == "All":
            dry_all = True
        if kws.get("shell") is not None and isinstance(kws["shell"], ast.Constant) and kws["shell"].value is True:
            shell_true = True
print(f"explicit_kubeconfig={explicit and loads >= 1} monotonic={monotonic} wall_clock={wall} dry_run_all={dry_all} shell_true={shell_true}")
