import json

# Side effect on import!
print("Loading inventory from disk...")
with open("labs/m11/inventory.json", "r", encoding="utf-8") as f:
    RAW_INVENTORY = json.load(f)

def parse_inventory(raw_data):
    records = []
    for item in raw_data:
        # Just returning dictionaries for now
        records.append(item)
    return records

parsed = parse_inventory(RAW_INVENTORY)
print(f"Loaded {len(parsed)} hosts.")
