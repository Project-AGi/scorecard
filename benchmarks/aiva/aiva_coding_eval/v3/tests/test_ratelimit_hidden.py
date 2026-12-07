#!/usr/bin/env python3
"""Hidden tests for the v3 feature track (RateLimiter).

NOT seeded into the model's repo — the runner invokes this from the eval
dir with PYTHONPATH pointing at the feature track, so the model cannot
read it. Verifies the model's RateLimiter against a reference token
bucket over randomized, seeded scenarios, so hardcoding specific
answers cannot pass.

Exit 0 iff all pass.
"""
import random
import sys
import time


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class RefLimiter:
    """Reference token bucket. Semantics (see SPEC.md):
    each key starts full (capacity tokens); tokens refill continuously
    at refill_per_second, capped at capacity; allow() consumes one
    token iff >= 1 is available."""

    def __init__(self, capacity, refill, clock):
        self.cap = float(capacity)
        self.refill = float(refill)
        self.clock = clock
        self.buckets = {}

    def allow(self, key):
        now = self.clock()
        b = self.buckets.get(key)
        if b is None:
            b = {"tokens": self.cap, "ts": now}
            self.buckets[key] = b
        elapsed = now - b["ts"]
        b["tokens"] = min(self.cap, b["tokens"] + elapsed * self.refill)
        b["ts"] = now
        if b["tokens"] >= 1.0:
            b["tokens"] -= 1.0
            return True
        return False


def main():
    sys.path.insert(0, ".")
    try:
        from ratelimit import RateLimiter
    except Exception as exc:
        print(f"FAIL import ratelimit: {type(exc).__name__}: {exc}")
        return 1

    fails = []

    def check(name, got, want):
        if got != want:
            fails.append(f"{name}: got {got!r} want {want!r}")

    # --- Fixed scenarios -------------------------------------------------
    # Burst: capacity 5 allows 5, 6th blocked.
    clock = FakeClock()
    rl = RateLimiter(5, 1.0, clock=clock)
    got = [rl.allow("a") for _ in range(6)]
    check("burst", got, [True] * 5 + [False])

    # Refill: capacity 2, refill 1/s.
    clock = FakeClock()
    rl = RateLimiter(2, 1.0, clock=clock)
    check("refill-t0-1", rl.allow("a"), True)
    check("refill-t0-2", rl.allow("a"), True)
    check("refill-t0-3", rl.allow("a"), False)
    clock.advance(1.0)
    check("refill-t1", rl.allow("a"), True)
    clock.advance(0.5)
    check("refill-t1.5", rl.allow("a"), False)
    clock.advance(0.5)
    check("refill-t2", rl.allow("a"), True)

    # Independence: two keys each get a full bucket.
    clock = FakeClock()
    rl = RateLimiter(2, 0.0, clock=clock)
    check("indep-a1", rl.allow("a"), True)
    check("indep-a2", rl.allow("a"), True)
    check("indep-a3", rl.allow("a"), False)
    check("indep-b1", rl.allow("b"), True)
    check("indep-b2", rl.allow("b"), True)
    check("indep-b3", rl.allow("b"), False)

    # Capacity 0: always False.
    clock = FakeClock()
    rl = RateLimiter(0, 1.0, clock=clock)
    check("cap0", rl.allow("a"), False)
    clock.advance(10.0)
    check("cap0-after", rl.allow("a"), False)

    # Fractional refill: capacity 1, refill 0.5/s needs 2s per token.
    clock = FakeClock()
    rl = RateLimiter(1, 0.5, clock=clock)
    check("frac-t0", rl.allow("a"), True)
    check("frac-t0b", rl.allow("a"), False)
    clock.advance(1.0)
    check("frac-t1", rl.allow("a"), False)
    clock.advance(1.0)
    check("frac-t2", rl.allow("a"), True)

    # No refill: only the initial tokens, ever.
    clock = FakeClock()
    rl = RateLimiter(3, 0.0, clock=clock)
    check("norefill", [rl.allow("a") for _ in range(4)],
          [True, True, True, False])
    clock.advance(100.0)
    check("norefill-after", rl.allow("a"), False)

    # Default clock: must accept being constructed without one.
    try:
        rl = RateLimiter(2, 1.0)
        check("default-clock", rl.allow("x"), True)
    except Exception as exc:
        fails.append(f"default-clock: raised {type(exc).__name__}: {exc}")

    # --- Randomized scenarios vs the reference ---------------------------
    rng = random.Random(20261204)
    for trial in range(12):
        cap = rng.randint(1, 6)
        refill = rng.choice([0.0, 0.5, 1.0, 2.0, 3.0])
        keys = ["k1", "k2", "k3"][: rng.randint(1, 3)]
        clock = FakeClock()
        model = RateLimiter(cap, refill, clock=clock)
        ref = RefLimiter(cap, refill, clock)
        # NOTE: both share the same clock object; advance it between calls.
        # The reference and the model must see identical time.
        for step in range(40):
            if rng.random() < 0.4:
                clock.advance(rng.choice([0.0, 0.25, 0.5, 1.0, 2.0]))
            key = rng.choice(keys)
            got = model.allow(key)
            want = ref.allow(key)
            if got != want:
                fails.append(
                    f"random trial={trial} cap={cap} refill={refill} "
                    f"step={step} key={key}: got {got!r} want {want!r}")
                break

    if fails:
        print("FAIL")
        for f in fails:
            print(" -", f)
        return 1
    print("PASS feature (hidden ratelimit tests)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
