"""Command-line entry point: python3 -m ledgerd.cli FILE."""
import sys

from .parse import load
from .render import summary


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python3 -m ledgerd.cli FILE", file=sys.stderr)
        return 2
    rows = load(argv[1])
    customers = sorted({r["customer"] for r in rows})
    print(summary(rows, customers))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
