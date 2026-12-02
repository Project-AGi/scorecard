"""Self-test: exit 0 iff all pass."""
import sys
sys.path.insert(0, ".")
from rates import convert, fee, total

fails = []
def check(name, got, want):
    if got != want:
        fails.append(f"{name}: got {got!r} want {want!r}")

check("half-up-1", convert(1.0, 0.925), 0.93)
check("half-up-2", convert(2.5, 1.0), 2.5)
check("half-up-3", convert(1.015, 1.0), 1.02)
check("fee-low", fee(50), 1.0)
check("fee-boundary", fee(100), 1.0)
check("fee-mid", fee(500), 2.5)
check("fee-high", fee(1000), 5.0)
check("total", total(100.0), round(100 * 0.92, 2) + 1.0)

if fails:
    print("FAIL")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("PASS py (8/8)")
