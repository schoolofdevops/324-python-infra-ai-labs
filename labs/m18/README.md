# Lab m18 - Git and CI/CD release automation

You build `release_tool.py`, a small command that reads Git history, computes the next semantic version, writes a changelog section, checks the CI results of one exact commit on a local mock CI API (`mock_ci.py`, `127.0.0.1:8718`), and creates a release tag only when every required check passed. Everything runs against a seeded sample repository under `labs/m18/work/`. Start with `bash labs/m18/make_sample_repo.sh`, then follow the lab page.
