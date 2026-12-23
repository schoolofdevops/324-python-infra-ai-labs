# m30 lab: verify, repair and own an agent patch

You review two supplied agent patches for a small disk capacity checker (`capcheck`), run layered checks, catch a defect with withheld fixtures, repair it by hand, and revert a second bad patch. Follow `site/docs/m30-verifying-owning-changes/lab.md`. Start with the setup block: it creates `labs/m30/.venv` and a scratch repository in `labs/m30/work/`.

- `starter/` is the baseline project the scratch repository starts from.
- `recorded-run/` holds the two agent patches and the recorded edge-case suggestions (no live agent is needed).
- `withheld/` holds the adversarial fixtures. The agent never sees them.
- `solution/` holds finished reference copies to compare against.
