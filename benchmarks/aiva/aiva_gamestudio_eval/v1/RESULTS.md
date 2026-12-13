# GameStudio v1 results

Layer-2 (finalist verification) suite. Human rubric in
[`RUBRIC.md`](RUBRIC.md) — human review still pending for all runs below;
Unity gate was not integrated (`not_integrated`) on any run, so scores are
static checks only. Runs publish the best-project snapshot to
`Project-AGi/rnd_lab` under `gamestudio/<date>-<model>-<theme>/` (branch + PR,
never merged by the harness).

| Run | Track | Status | Best | Passes used | Stop reason | Repairs / salvages | Published |
|---|---|---|---|---|---|---|---|
| `sc117-128k-t07-gamestudio-v1-scifi` (qwen4-gsq-iq3xxs-sc117, 128K/q4, t0.7) | scifi (33 checks) | complete | **31/33** (pass 3) | 5/20 | regression_2_passes | 0 / 3 | PR #5, `gamestudio/20261212-qwen4-gsq-iq3xxs-sc117-scifi/` (SLAGFALL, sci-fi JRPG) |
| `inkling-gsq-iq3s-128k-t07-gamestudio-v1-free` | free (19 checks) | complete | **16/19** (pass 5) | 8/8 planned | plateau_3_passes_no_gain | 0 / 7 | PR #9, `gamestudio/20261212-inkling-gsq-iq3s-free/` (Neon Drift, twin-stick roguelite) |
| `swift-128k-t07-gamestudio-v1-free` | free (19 checks) | complete | **19/19** (pass 3) | 4/4 planned | completed_budget | 0 / 0 | PR #10, `gamestudio/20261212-swift-free/` (Hollow Chord, rhythm platformer) |
| `sc117-128k-t07-gamestudio-v1-free` | free (19 checks) | **invalid** | — | 0 | invalid_declaration | — | not published (declaration truncated mid-JSON; raw preserved) |

Notes:

- Medieval track (default RPG) has not been run for any model yet; sci-fi
  has only run for qwen4-sc117.
- Five preserved failed sci-fi attempts from harness hardening
  (`…failed-parse-*`, `…failed-json-*`, `…failed-context-*`,
  `…failed-maxtok-*`, `…failed-no-salvage-*`) are kept in `results/` and
  were never published.
- All runs used `--max-tokens 65536` (32K truncates manifests mid-JSON),
  12-file-per-pass cap, parse repair (max 2/pass) and prefix salvage.
- Swift free track was resumed after a crash via `--resume`
  (`resumed: true, resumed_from_pass: 4` in its `checks.json`).

## Track map

| Track | Theme | Engine | Mode | Runs recorded |
|---|---|---|---|---|
| `1u` | medieval | Unity | text-only | none yet |
| `2u` | scifi | Unity | text-only | qwen4-sc117 (above) |
| `3u` | free | Unity | text-only | inkling, swift complete; qwen4 invalid |
| `4u` | medieval | Unity | assisted (Blender script execution) | none yet |
| `5u` | scifi | Unity | assisted (Blender script execution) | none yet |
| `6u` | free | Unity | assisted (Blender + image scripts) | none yet |
| `1g` | medieval | Godot | text-only | none yet |
| `2g` | scifi | Godot | text-only | none yet |
| `3g` | free | Godot | text-only | none yet |
| `4g` | medieval | Godot | assisted (Blender script execution) | none yet |
| `5g` | scifi | Godot | assisted (Blender script execution) | none yet |
| `6g` | free | Godot | assisted (Blender + image scripts) | none yet |
| `7u` | companion | Unity | text-only (focus-companion raising sim; free denominator) | none yet |
| `8u` | companion | Unity | assisted (Blender + image scripts) | none yet |
| `7g` | companion | Godot | text-only (focus-companion raising sim; free denominator) | none yet |
| `8g` | companion | Godot | assisted (Blender + image scripts) | none yet |

Godot tracks use GDScript prompts/checks and an optional `--godot-path`
headless import gate; assisted tracks execute
`tools/generate_assets.py` (Blender) and/or `tools/generate_images.py`
(Python) headlessly after each pass (see README).
Assisted and Godot results are never blended with the Unity text-only
denominators above.
