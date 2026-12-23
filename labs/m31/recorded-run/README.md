# Recorded run: Markdown formatter

`markdown_report.py` is the formatter to use when you do not run a coding agent. It answers the brief in
`TASK.md` (the file you create in the lab): a first attempt at `render_markdown(report)` that stays
inside `src/opsgate/markdown_report.py`.

It is a worked example prepared for this course, not a transcript of one agent session. A live agent will
word things differently and may make different mistakes. This one makes a realistic one: it picks a
single section from the decision, so a blocked release loses its unknowns. The protected test
`test_unknowns_are_still_listed_when_the_release_is_blocked` catches it, and the lab has you fix it by hand.

Nothing here contains a token, an account detail or a local path.
