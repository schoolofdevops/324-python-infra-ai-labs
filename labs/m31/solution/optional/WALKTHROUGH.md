# Walkthrough notes: release readiness CLI (5 minutes)

| Time | Say | Show |
|---|---|---|
| 0:00 | The question: can support-llm deploy on two whole GPUs on one node? | Four GPUs in the room, three problems. |
| 0:45 | Five kinds of evidence become one list of findings. | `python -m opsgate.adapters` on s5. |
| 1:45 | BLOCKED beats UNKNOWN, both stop the release, and the unknowns stay in the report. | The s5 text report and its exit code. |
| 2:45 | One bounded job went to a coding agent. The tests and decision.py stayed out of its reach. | The task brief and the checksum check. |
| 3:45 | My review found the agent dropped the unknowns. I fixed it by hand. | The failing test, then the fix. |
| 4:30 | What is left: readings go stale, and the revert steps are in the runbook. | RUNBOOK.md. |

## Rubric self-score
| Area | Weight | Evidence I will point to |
|---|---:|---|
| Correctness | 30% | Five scenario tests and the withheld edge fixtures. |
| Tests | 25% | `pytest -q`, the s5 test that keeps the unknowns. |
| Failure handling | 15% | Exit 2 for unreadable evidence, UNKNOWN for stale readings. |
| Agent review | 15% | The rejected first attempt and the hand fix. |
| Explanation | 15% | This walkthrough and the runbook. |

Any false READY means rework before submitting.
