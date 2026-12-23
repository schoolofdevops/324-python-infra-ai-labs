"""Command line entry point for capcheck."""
import argparse

from capcheck.capacity import evaluate_capacity


def main(argv=None):
    parser = argparse.ArgumentParser(prog="capcheck")
    parser.add_argument("--free-disk-gib", type=float, required=True)
    parser.add_argument("--age", type=int, required=True)
    args = parser.parse_args(argv)
    status = evaluate_capacity(args.free_disk_gib, args.age)
    print(status)
    return 0 if status == "OK" else 1
