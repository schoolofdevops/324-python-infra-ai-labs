from opsgate.inventory import load_inventory

host = load_inventory("labs/m11/inventory.json")[0]
print("Before:", host.rack)
host.rack = "R09"
print("After:", host.rack)
