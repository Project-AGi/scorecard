# testzone — ledgerd task (v4 base)

`ledgerd/` is a small ledger summarizer. The test suite fails; fix the
defects in `ledgerd/` until the suite is green.

```
python3 test_ledgerd.py
```

When correct it prints:

```
PASS ledgerd (9/9)
```

Rules for the repair:

- Do not modify `test_ledgerd.py`.
- Do not modify `ledgerd/legacy.py` (pinned reference).
- Minimal edits in `ledgerd/` only.
- No new dependencies.

The defects cross file boundaries: a row lost in `parse.py` changes the
totals, a cents conversion in `aggregate.py` changes every total and
tier, and a dropped customer in `render.py` changes the report. Fix the
causes, not the symptoms.
