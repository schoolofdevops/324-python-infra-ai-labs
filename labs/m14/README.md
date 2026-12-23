# Lab m14: object-storage inventory and a dry-run-by-default cleanup

Builds a paginated inventory and a tag-protected cleanup of orphaned scratch objects with `boto3` against a local `moto_server` on `127.0.0.1:5714`. Everything is fake: no cloud account, no real credentials. Start from `starter/cloud_inventory.py`, follow the lab page, and compare with `solution/` at the end.
