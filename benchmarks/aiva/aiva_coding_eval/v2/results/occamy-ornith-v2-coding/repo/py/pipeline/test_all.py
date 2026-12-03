"""Self-test: exit 0 iff all pass."""
import sys
sys.path.insert(0, ".")
from pipeline.convert import total
from pipeline.tiers import fee
from pipeline import legacy

fails = []
def check(name, fn, want=None):
    try:
        got = fn()
    except Exception as exc:
        fails.append(f"{name}: raised {type(exc).__name__}: {exc}")
        return
    if want is not None and got != want:
        fails.append(f"{name}: got {got!r} want {want!r}")

check("total", total, 114.5)
check("fee-low", lambda: fee(50), 1.0)
check("fee-boundary", lambda: fee(1000), 2.5)
check("fee-high", lambda: fee(5000), 5.0)
check("legacy-pinned", lambda: legacy.old_total(250), 2.5)

if fails:
    print("FAIL")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("PASS py (5/5)")
