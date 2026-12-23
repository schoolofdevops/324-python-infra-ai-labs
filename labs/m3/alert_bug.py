# Reproduces the silent string-comparison alert bug on raw telemetry
app_hostname = "app-node-01"
app_rack = "R02"

# Raw Use% text from `df -B1` (with "%" stripped, still stored as str)
raw_used_pct = "85"
raw_crit_ceiling = "100"

false_page = raw_used_pct > raw_crit_ceiling
print("host:", app_hostname, "rack:", app_rack)
print('str check ("85" > "100"):', false_page)

# Opposite failure: a 100% full volume compared against a "95"% threshold as str
full_used_pct = "100"
high_threshold = "95"
missed_outage = full_used_pct > high_threshold
print('str check ("100" > "95"):', missed_outage)
