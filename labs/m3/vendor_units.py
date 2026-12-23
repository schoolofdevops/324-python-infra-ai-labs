# Side-by-side vendor decimal GB vs Linux binary GiB table + round() midpoints
BYTES_PER_GB = 1000 ** 3
BYTES_PER_GIB = 1024 ** 3

nvme_500g = 500_000_000_000
nvme_1tb = 1_000_000_000_000
nvme_2tb = 2_000_000_000_000

print("Drive Spec | Decimal (GB) | Binary (GiB) | Apparent Gap")
print("-----------+--------------+--------------+-------------")

gap_pct = (1 - (BYTES_PER_GB / BYTES_PER_GIB)) * 100
print(f"500 GB NVMe| {nvme_500g / BYTES_PER_GB:9.2f} GB | {nvme_500g / BYTES_PER_GIB:8.2f} GiB | {gap_pct:10.2f}%")
print(f"1 TB NVMe  | {nvme_1tb / BYTES_PER_GB:9.2f} GB | {nvme_1tb / BYTES_PER_GIB:8.2f} GiB | {gap_pct:10.2f}%")
print(f"2 TB NVMe  | {nvme_2tb / BYTES_PER_GB:9.2f} GB | {nvme_2tb / BYTES_PER_GIB:8.2f} GiB | {gap_pct:10.2f}%")
print("---")
print(f"round-half-to-even: round(1.5) -> {round(1.5)}, round(2.5) -> {round(2.5)}, round(3.5) -> {round(3.5)}, round(4.5) -> {round(4.5)}")
