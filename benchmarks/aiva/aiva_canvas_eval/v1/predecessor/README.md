# AIVA canvas eval — pre-v1 predecessor (recovered CanvasBench)

Recovered 2026-12-09 from commit `acea7913` (2026-11-15), the last state
of `benchmarks/canvas/` before it was renamed. Files restored exactly as
they were; not modernized. `README.original.md` is the original README.

Lineage: `benchmarks/canvas/` CanvasBench (initial implementation
`981e6ffc`, 2026-11-15; curve-point constraint `acea7913`) →
`benchmarks/grace_canvas_eval/` (rename `7416dc27`, 2026-11-15) →
`benchmarks/aiva_canvas_eval/` (rename `429562dc`, 2026-11-26) →
`benchmarks/aiva/aiva_canvas_eval/` (unification `df5c47f4`, 2026-12-02),
where the suite lived unversioned and evolved in place.
On 2026-12-09 the current suite moved into `v1/` as the
first-generation version; this prototype is preserved under
`v1/predecessor/`
(`aiva_canvas_eval.py` is now ~3x the size of `canvas_bench.py`).

This pre-v1 prototype was never formally versioned or tested at the
time; it is kept for lineage/comparability. Scores from it are not
comparable with the v1 suite.
