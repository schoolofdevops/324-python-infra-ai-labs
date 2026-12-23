import argparse


def needs_attention(free_gb: int | None, minimum: int = 20) -> bool:
    if free_gb is None:
        return True
    return free_gb < minimum


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="opsgate", description="Disk headroom check for CloudPulse hosts."
    )
    parser.add_argument(
        "--free-gb", type=int, default=None, help="free disk in GB (omit if unknown)"
    )
    args = parser.parse_args(argv)
    if needs_attention(args.free_gb):
        print(f"ATTENTION free_gb={args.free_gb}")
        return 1
    print(f"OK free_gb={args.free_gb}")
    return 0
