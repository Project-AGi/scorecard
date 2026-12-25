"""Coerce string amounts to numbers before they are summed.

The pipeline is reader -> normalize -> convert. convert.total() sums
whatever normalize() hands it, so a lossy coercion here loses cents
for good: neither the producer (reader) nor the consumer (convert)
can recover them.
"""


def coerce(s):
    # float() preserves cents ("12.50" -> 12.5); int() would truncate.
    return float(s)


def normalize(records):
    return [{"item": r["item"], "amount": coerce(r["amount"])}
            for r in records]
