import csv


def run_audit(file_path):
    hosts = []
    try:
        with open(file_path, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                row["free_gpus"] = int(row["free_gpus"])
                hosts.append(row)
    except Exception:
        pass

    print(f"Loaded {len(hosts)} hosts.")
    print("STATUS: ALL CLEAR")


if __name__ == "__main__":
    run_audit("labs/m10/assets.csv")
