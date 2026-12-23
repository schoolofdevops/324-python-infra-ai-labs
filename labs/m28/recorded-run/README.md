# Recorded counterpart run

These files let you do the review steps without a coding agent.

- plan-wrong.md: a plan with the maintenance check placed first. This is the
  mistake the review step is meant to catch.
- plan-approved.md: the corrected plan you would approve.
- classifier.diff: the minimal patch that follows the approved plan.
- wrong-order.diff: the patch that follows plan-wrong.md.
- vague.diff: the patch produced from a spec with one vague clause (optional section).

These are worked examples prepared for this course, not transcripts of a live
agent session (Claude Code or Codex CLI). Wording from a live agent will differ
from these files; the logic should match.
