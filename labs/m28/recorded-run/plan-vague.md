# Plan from the agent (turn 1, read-only), for the spec with "Keep the code clean."

I have read labs/m28/work/classifier.py and the spec. No files have been changed.

1. Move the 10.0 and 25.0 thresholds into named constants.
2. Extract a helper, _is_valid, that decides whether the telemetry can be trusted.
3. Add a docstring to classify_host and read in_maintenance with bool().
4. Return "OK" for maintenance hosts after the helper has run.
5. Run PYTHONPATH=labs/m28/work pytest labs/m28/work/tests -q.

Files to edit: labs/m28/work/classifier.py only.
Waiting for your approval before editing.
