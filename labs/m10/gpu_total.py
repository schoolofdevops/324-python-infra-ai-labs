import csv
import sys


def total_free_gpus(path):
    total = 0
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            total += int(row["free_gpus"])
    return total


if __name__ == "__main__":
    print(f"Free GPUs: {total_free_gpus(sys.argv[1])}")
