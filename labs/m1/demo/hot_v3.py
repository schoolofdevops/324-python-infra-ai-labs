servers = [
    {"name": "rack-1", "temp_c": 41},
    {"name": "rack-2", "temp_c": 88},
    {"name": "rack-3"},
]
LIMIT_C = 80

for server in servers:
    temp = server.get("temp_c")
    if temp is None:
        print(server["name"], "has no reading, go and look")
    elif temp > LIMIT_C:
        print(server["name"], "is too hot")

print("checked", len(servers), "servers")
