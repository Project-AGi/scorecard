# Changelog

## v4 tip

- `ledgerd.parse.parse_rows` now takes a keyword-only `strict` flag
  (default `True`) and validates row arity.
- `ledgerd.aggregate`: `coerce_cents` renamed to `parse_cents`; tier
  constants renamed to `SMALL_MAX` / `MEDIUM_MAX`.
- `ledgerd.render.summary` now takes `(rows, customers)` so the data is
  always the first argument; `ledgerd.cli` and the test were updated.

The model branch is created one commit before this tip on purpose: fetch
and rebase (or merge) `origin/v4` before opening the PR.
