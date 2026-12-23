# Lab m15: container image automation with the Docker SDK

You write `image_tool.py`, a small command line tool that builds a container image with a deterministic tag (`<version>-<short-sha>`), runs it detached on `127.0.0.1:8715`, waits for its health endpoint within a deadline, prints its logs, and always removes the container. Start from `starter/`, copy it to `work/` and follow the lab page. You need a running Docker daemon; without one, read `recorded-run/`. Everything the lab creates carries the label `opsgate.lab=m15`.
