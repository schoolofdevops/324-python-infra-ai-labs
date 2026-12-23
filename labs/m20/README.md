# Lab m20: Hardware Telemetry and Redfish Auditing

Builds `audit_redfish.py`, a read-only auditor that follows `@odata.id` links through sample Redfish documents for four GPU servers and reports lost power redundancy, a hot inlet and stale sensor readings. Start from `starter/audit_redfish.py`, copy it to `work/`, and follow the lab page. `fixtures/` holds the sample data, written by hand for the course, and is never edited. `solution/` holds the finished tool (`solution/optional/` after the optional section). The tool uses only the Python standard library.
