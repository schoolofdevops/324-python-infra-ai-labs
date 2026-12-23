# Recorded run

This folder holds the real output of the lab, captured on a machine with a running Docker daemon (Docker Engine 29.5.2, Python 3.13.7, `docker` 7.2.0, `httpx` 0.29.0).

- `core-path.txt`: every command of the core path, in order, with the output it printed.
- `optional-path.txt`: the same for the three optional sections (retention, failed build, local registry).

Use it if you cannot run Docker on your machine. Read it next to the lab page: each `$` line is a command from the page, the lines under it are what it printed. Git short SHAs, image IDs, container IDs, digests and the number of health probes differ on every machine, because they come from your commits, your builds and your timing. The shape of each output is what to compare. The checks for this lab need a live Docker daemon, so they do not read this folder.
