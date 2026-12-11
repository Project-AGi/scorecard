"""Scripted director plans for the v2-vs-v3 offline comparison.

No model is involved: the same brief-level plan is realised twice.

* v2 (canvas PR #6, single-pass vector): the ``shapes`` geometry below plus
  ``v2_extra`` flat vector stand-ins for the painted ground (a sky rectangle
  instead of a sky wash, a table rectangle instead of table grain). No layers,
  no workers, no brush.
* v3 (canvas PR #7, painting studio): the director plan (regions + passes)
  is executed through ``canvas.studio.plan_painting`` / ``assign_workers`` /
  ``merge_worker_ops`` with stub workers that emit exactly the planned ops
  (``engine_worker.py``). The brush worker paints the ground on the raster
  layer, the shapes worker draws the subject on the shapes layer, the svg
  worker adds focal detail on the svg layer.

The ``shapes`` geometry is shared between the two engines so the comparison
measures the studio decomposition, not two different drawings. ``v2_extra``
exists only because v2 cannot paint: without a flat sky/table the v2 scene
would fail hue checks that are about the brief, not the engine.

T4 (edit) reuses the v1 seed actions; T5 (self-critique) runs a draft stage
then an improve stage for both engines, and the report scores the final scene
plus the draft -> final critique delta.

Coordinates are 1000x650. Every shapes op fits inside its task's shapes
region; every brush stroke fits inside one of its worker's brush regions;
every svg op fits inside the svg region. The v3 checks in tasks.py verify
that independently of merge_worker_ops.
"""

# ---------------------------------------------------------------- helpers ---
def rect(id, x, y, w, h, fill_color, stroke=False, color=None):
    op = {"kind": "rectangle", "id": id, "x": x, "y": y, "width": w, "height": h,
          "fill": True, "fill_color": fill_color, "stroke": stroke}
    if color:
        op["color"] = color
    return op


def ellipse(id, x, y, w, h, fill_color):
    return {"kind": "ellipse", "id": id, "x": x, "y": y, "width": w, "height": h,
            "fill": True, "fill_color": fill_color, "stroke": False}


def polygon(id, points, fill_color, smooth=True):
    return {"kind": "polygon", "id": id, "points": points,
            "fill": True, "fill_color": fill_color, "stroke": False, "smooth": smooth}


def text(id, x, y, size, content, color):
    return {"kind": "text", "id": id, "x": x, "y": y, "size": size,
            "text": content, "color": color}


def path(id, points, color):
    return {"kind": "path", "id": id, "points": points,
            "fill": False, "stroke": True, "color": color}


def brush(points, color, size, brush="soft_round", opacity=1.0):
    return {"kind": "brush_stroke", "brush": brush, "size": size,
            "color": color, "opacity": opacity, "points": points}


def svg_op(x, y, w, h, inner):
    return {"kind": "svg", "x": x, "y": y, "width": w, "height": h,
            "svg": '<svg xmlns="http://www.w3.org/2000/svg" '
                   f'width="{w}" height="{h}" viewBox="0 0 {w} {h}">{inner}</svg>'}


def region(name, layer, worker, bounds, palette, description):
    return {"name": name, "layer": layer, "worker": worker, "bounds": bounds,
            "palette": palette, "description": description}


# ------------------------------------------------------------------ palette --
RED = "#c0392b"
LEAF = "#3d8b40"
BRIGHT_LEAF = "#58b368"
STEM = "#6b4a2f"
DUSK = "#2b3a67"
DUSK2 = "#35497a"
LAMP = "#f5b942"
GLOW = "#ffd97a"
SEA = "#24406b"
SEA2 = "#1d2f4d"
CREAM = "#f5f0e6"
TEAL = "#1f8a8a"
TEAL_DARK = "#177070"
AMBER = "#e8a33d"
WOOD = "#a8763e"
WOOD_DARK = "#8a5a2e"
CUP = "#4a7a9e"
CUP_LIGHT = "#6a9abe"
NIGHT = "#1d2f4d"
SNOW = "#b8c8e0"
PINE = "#1f4d2e"
ROOF = "#2b2b2b"
DARK = "#222831"
INK = "#333333"

APPLE_BODY = [[430, 300], [350, 200], [400, 120], [520, 110], [560, 220], [520, 320], [430, 300]]
APPLE_LEAF = [[500, 140], [540, 80], [620, 70], [600, 130], [530, 160], [500, 140]]

# -------------------------------------------------------------------- plans --
PLANS = {
    "T1-apple": {
        "background": "#ffffff",
        "regions": [
            region("ground", "raster", "brush", [280, 360, 420, 160],
                   ["#b09a7a", "#e07856"], "Table shadow wash + blush on the apple."),
            region("blush", "raster", "brush", [360, 150, 200, 160],
                   ["#e07856"], "Warm blush on the apple cheek."),
            region("subject", "shapes", "shapes", [300, 60, 400, 420],
                   [RED, LEAF, STEM], "Apple, stem, leaf, highlight."),
            region("detail", "svg", "svg", [350, 100, 300, 300],
                   ["#ffffff"], "Specular highlight on the apple."),
        ],
        "passes": [
            {"name": "underpainting", "workers": ["brush"], "description": "Shadow + blush."},
            {"name": "forms", "workers": ["shapes"], "description": "Apple forms."},
            {"name": "detail", "workers": ["svg"], "description": "Highlight."},
        ],
        "brush": [
            brush([[330, 470], [430, 478], [530, 470]], "#b09a7a", 26),
            brush([[400, 220], [450, 240], [480, 220]], "#e07856", 18, opacity=0.8),
        ],
        "shapes": [
            polygon("apple_body", APPLE_BODY, RED),
            rect("stem", 470, 80, 14, 45, STEM),
            polygon("leaf", APPLE_LEAF, LEAF),
            ellipse("highlight", 400, 170, 46, 26, "#e07856"),
        ],
        "svg": [
            svg_op(390, 160, 80, 50, '<ellipse cx="40" cy="25" rx="30" ry="12" fill="#ffffff"/>'),
        ],
        "v2_extra": [
            ellipse("shadow", 330, 452, 220, 34, "#d8cbb8"),
        ],
    },
    "T1-lighthouse": {
        "background": "#ffffff",
        "regions": [
            region("sky", "raster", "brush", [0, 0, 1000, 300],
                   [DUSK, DUSK2, AMBER], "Dusk sky wash + horizon glow."),
            region("sea", "raster", "brush", [0, 400, 1000, 250],
                   [SEA, SEA2], "Sea wash."),
            region("subject", "shapes", "shapes", [150, 80, 700, 490],
                   [CREAM, LAMP, RED], "Tower, lamp room, beam, rocks."),
            region("detail", "svg", "svg", [400, 100, 300, 200],
                   [GLOW], "Lamp glow."),
        ],
        "passes": [
            {"name": "underpainting", "workers": ["brush"], "description": "Sky + sea washes."},
            {"name": "forms", "workers": ["shapes"], "description": "Lighthouse forms."},
            {"name": "detail", "workers": ["svg"], "description": "Lamp glow."},
        ],
        "brush": [
            brush([[0, 40], [500, 40], [1000, 40]], DUSK, 90),
            brush([[0, 120], [500, 120], [1000, 120]], DUSK2, 90),
            brush([[0, 200], [500, 200], [1000, 200]], DUSK, 90),
            brush([[300, 250], [500, 252], [700, 250]], AMBER, 30, opacity=0.8),
            brush([[0, 500], [500, 500], [1000, 500]], SEA, 90),
            brush([[0, 600], [500, 600], [1000, 600]], SEA2, 70),
        ],
        "shapes": [
            polygon("tower", [[460, 480], [470, 200], [530, 200], [540, 480]], CREAM),
            rect("gallery", 455, 180, 90, 24, "#2b2b2b"),
            ellipse("lamp", 478, 150, 44, 36, LAMP),
            polygon("roof", [[470, 150], [500, 120], [530, 150]], RED),
            polygon("beam", [[530, 168], [700, 120], [700, 190]], GLOW),
            # Headland grounds the tower; the earlier twin rock triangles
            # read as pyramids and left the tower floating over the sea.
            polygon("headland", [[250, 560], [350, 400], [650, 400], [750, 560]], "#4a4038"),
        ],
        "svg": [
            svg_op(460, 130, 80, 80,
                   '<circle cx="40" cy="40" r="30" fill="#ffd97a" opacity="0.8"/>'),
        ],
        "v2_extra": [
            # Flat fills cannot tile the canvas under the 0.95 coverage cap,
            # so a pale horizon band (y300-460, partly covered by the
            # headland) remains visible -- a genuine v2 limitation, kept.
            rect("sky", 0, 0, 1000, 300, DUSK),
            rect("sea", 0, 460, 1000, 190, SEA),
        ],
    },
    "T2-still-life": {
        "background": "#f2e8d8",
        "regions": [
            region("light", "raster", "brush", [0, 80, 400, 300],
                   ["#f5d9a0"], "Warm morning light wash from the left."),
            region("table", "raster", "brush", [0, 400, 1000, 250],
                   [WOOD_DARK, "#7a5a3a"], "Table grain + cast shadow."),
            region("subject", "shapes", "shapes", [150, 80, 700, 490],
                   [RED, LEAF, CUP], "Apple, cup, saucer, shadows."),
            region("detail", "svg", "svg", [500, 200, 300, 200],
                   ["#ffffff"], "Steam curls above the cup."),
        ],
        "passes": [
            {"name": "underpainting", "workers": ["brush"], "description": "Light + table."},
            {"name": "forms", "workers": ["shapes"], "description": "Still-life forms."},
            {"name": "detail", "workers": ["svg"], "description": "Steam."},
        ],
        "brush": [
            brush([[0, 120], [200, 140], [350, 160]], "#f5d9a0", 45, opacity=0.5),
            # The table itself is a brush wash: stacked wide strokes fill
            # y420-650. (The first version had grain lines only, which
            # floated mid-wall with no table under the cup.)
            brush([[0, 440], [500, 440], [1000, 440]], WOOD, 70, opacity=0.9),
            brush([[0, 490], [500, 490], [1000, 490]], WOOD, 70, opacity=0.9),
            brush([[0, 540], [500, 540], [1000, 540]], WOOD, 70, opacity=0.9),
            brush([[0, 590], [500, 590], [1000, 590]], WOOD, 70, opacity=0.9),
            brush([[0, 635], [500, 635], [1000, 635]], WOOD, 70, opacity=0.9),
            brush([[100, 470], [500, 475], [900, 470]], WOOD_DARK, 10, opacity=0.6),
            brush([[100, 560], [500, 565], [900, 560]], WOOD_DARK, 10, opacity=0.5),
            brush([[480, 420], [600, 430], [700, 425]], "#7a5a3a", 24, opacity=0.7),
        ],
        "shapes": [
            polygon("apple_body", [[380, 330], [330, 270], [360, 220],
                                   [440, 210], [470, 280], [450, 350], [380, 330]], RED),
            rect("stem", 405, 185, 12, 35, STEM),
            polygon("leaf", [[420, 200], [450, 160], [510, 155], [500, 200], [450, 215]], LEAF),
            ellipse("apple_shadow", 330, 400, 180, 20, "#cbb89a"),
            rect("cup", 580, 300, 120, 130, CUP),
            ellipse("cup_rim", 575, 290, 130, 24, CUP_LIGHT),
            path("handle", [[700, 320], [740, 330], [740, 380], [700, 390]], CUP),
            ellipse("saucer", 560, 430, 160, 22, "#d8d2c4"),
        ],
        "svg": [
            svg_op(600, 220, 80, 70,
                   '<path d="M 40 65 C 25 45, 55 35, 40 15" fill="none" '
                   'stroke="#ffffff" stroke-width="5" stroke-linecap="round"/>'),
        ],
        "v2_extra": [
            rect("table", 0, 420, 1000, 230, WOOD),
        ],
    },
    "T2-robot-mascot": {
        "background": "#e8e2d4",
        "regions": [
            region("bench", "raster", "brush", [0, 400, 1000, 250],
                   [WOOD_DARK, "#b8b0a0"], "Bench grain + floor shadow."),
            region("shade", "raster", "brush", [380, 180, 300, 250],
                   [TEAL_DARK], "Teal shading on the robot body."),
            region("subject", "shapes", "shapes", [150, 80, 700, 490],
                   [TEAL, AMBER, GLOW], "Robot, bench, cables."),
            region("detail", "svg", "svg", [400, 180, 300, 200],
                   [GLOW], "Status-light glow."),
        ],
        "passes": [
            {"name": "underpainting", "workers": ["brush"], "description": "Bench + shading."},
            {"name": "forms", "workers": ["shapes"], "description": "Robot forms."},
            {"name": "detail", "workers": ["svg"], "description": "Status glow."},
        ],
        "brush": [
            brush([[150, 455], [500, 458], [850, 455]], WOOD_DARK, 8, opacity=0.6),
            brush([[350, 480], [500, 490], [650, 480]], "#b8b0a0", 26, opacity=0.8),
            brush([[450, 300], [520, 300], [560, 320]], TEAL_DARK, 20, opacity=0.7),
        ],
        "shapes": [
            rect("bench", 150, 430, 700, 60, "#8a6a45"),
            rect("body", 430, 260, 140, 170, TEAL),
            rect("head", 445, 190, 110, 70, TEAL),
            ellipse("eye_l", 465, 210, 18, 18, GLOW),
            ellipse("eye_r", 520, 210, 18, 18, GLOW),
            ellipse("status", 490, 300, 22, 22, AMBER),
            path("antenna", [[500, 190], [500, 150]], INK),
            ellipse("antenna_tip", 492, 138, 16, 16, AMBER),
            rect("arm_l", 400, 280, 24, 90, TEAL_DARK),
            rect("arm_r", 576, 280, 24, 90, TEAL_DARK),
            path("cables", [[600, 430], [700, 470], [800, 460], [840, 490]], INK),
        ],
        "svg": [
            svg_op(480, 290, 44, 44,
                   '<circle cx="22" cy="22" r="18" fill="#e8a33d" opacity="0.7"/>'),
        ],
        "v2_extra": [],
    },
    "T3-navbar": {
        "background": "#ffffff",
        "regions": [
            region("bar", "shapes", "shapes", [0, 0, 1000, 150],
                   [DARK, AMBER], "Nav bar: logo + four menu items."),
            region("detail", "svg", "svg", [0, 0, 1000, 150],
                   [AMBER], "Active-item underline."),
        ],
        "passes": [
            {"name": "forms", "workers": ["shapes"], "description": "Bar + items."},
            {"name": "detail", "workers": ["svg"], "description": "Underline."},
        ],
        "brush": [],
        "shapes": [
            rect("bar_bg", 0, 0, 1000, 70, DARK),
            ellipse("logo", 40, 15, 40, 40, AMBER),
            text("item_home", 300, 23, 24, "Home", CREAM),
            text("item_work", 450, 23, 24, "Work", CREAM),
            text("item_journal", 600, 23, 24, "Journal", CREAM),
            text("item_contact", 750, 23, 24, "Contact", CREAM),
        ],
        "svg": [
            svg_op(295, 55, 60, 10,
                   '<line x1="5" y1="5" x2="55" y2="5" stroke="#e8a33d" stroke-width="4"/>'),
        ],
        "v2_extra": [],
    },
    "T3-poster": {
        "background": "#ffffff",
        "regions": [
            region("poster", "shapes", "shapes", [150, 60, 700, 530],
                   ["#1a1a1a", RED, AMBER], "Title, rule, date, accents."),
            region("detail", "svg", "svg", [150, 60, 700, 530],
                   [AMBER], "Star accent."),
        ],
        "passes": [
            {"name": "forms", "workers": ["shapes"], "description": "Poster forms."},
            {"name": "detail", "workers": ["svg"], "description": "Star accent."},
        ],
        "brush": [],
        "shapes": [
            text("title", 300, 90, 72, "GALA", "#1a1a1a"),
            rect("rule", 300, 180, 400, 6, RED),
            text("date", 300, 420, 28, "12 DEC 2026", "#555555"),
            rect("accent_l", 300, 300, 20, 20, AMBER),
            rect("accent_r", 680, 300, 20, 20, AMBER),
            ellipse("deco", 480, 300, 40, 40, TEAL),
        ],
        "svg": [
            svg_op(460, 240, 80, 60,
                   '<polygon points="40,5 48,22 66,22 52,33 57,50 40,40 23,50 28,33 14,22 32,22" '
                   'fill="#e8a33d"/>'),
        ],
        "v2_extra": [],
    },
    "T4-recolour-leaf": {
        "background": "#ffffff",
        # Seed actions are the v1 T4 seed (apple, leaf, stem); the edit is a
        # style op on "leaf" plus a brush wash over the leaf.
        "seed": None,  # filled from v1 tasks.py at runtime
        "regions": [
            region("leaf", "raster", "brush", [480, 60, 180, 120],
                   [BRIGHT_LEAF], "Brighter-green wash over the leaf."),
            region("subject", "shapes", "shapes", [400, 50, 300, 250],
                   [BRIGHT_LEAF], "Leaf recolour edit."),
        ],
        "passes": [
            {"name": "underpainting", "workers": ["brush"], "description": "Leaf wash."},
            {"name": "forms", "workers": ["shapes"], "description": "Recolour edit."},
        ],
        "brush": [
            brush([[520, 120], [560, 110], [600, 100]], BRIGHT_LEAF, 14, opacity=0.8),
        ],
        "shapes": [
            {"kind": "style", "id": "leaf", "fill_color": BRIGHT_LEAF},
        ],
        "svg": [],
        "v2_extra": [],
        "v2_edit": [
            {"kind": "style", "id": "leaf", "fill_color": BRIGHT_LEAF},
        ],
    },
    "T5-critique-self": {
        "background": NIGHT,
        "regions": [
            region("sky", "raster", "brush", [0, 0, 1000, 300],
                   [SEA, DUSK2], "Night sky wash."),
            region("snow", "raster", "brush", [0, 450, 1000, 200],
                   ["#e8eef5"], "Snow wash."),
            region("subject", "shapes", "shapes", [150, 80, 700, 490],
                   ["#6b4a2f", PINE, LAMP], "Cabin, pines, window."),
            region("detail", "svg", "svg", [400, 200, 300, 200],
                   [GLOW], "Window glow + stars."),
        ],
        "passes": [
            {"name": "underpainting", "workers": ["brush"], "description": "Sky + snow."},
            {"name": "forms", "workers": ["shapes"], "description": "Cabin forms."},
            {"name": "detail", "workers": ["svg"], "description": "Glow + stars."},
        ],
        # Draft stage: cabin with no lit window yet (fails the warm-light check).
        "draft": {
            "brush": [
                brush([[0, 60], [500, 60], [1000, 60]], SEA, 90),
                brush([[0, 180], [500, 180], [1000, 180]], DUSK2, 90),
                brush([[0, 520], [500, 520], [1000, 520]], "#e8eef5", 90),
                brush([[0, 600], [500, 600], [1000, 600]], "#e8eef5", 70),
            ],
            "shapes": [
                # Draft cabin is cold slate on purpose: the brown cabin and
                # door would already satisfy the warm-light hue check, so the
                # draft must not have them -- the warm window is the improve.
                rect("cabin", 400, 300, 200, 180, "#4a5568"),
                polygon("roof", [[380, 300], [500, 220], [620, 300]], ROOF),
                polygon("pine_l", [[250, 480], [290, 360], [330, 480]], PINE),
                polygon("pine_r", [[680, 480], [720, 350], [760, 480]], PINE),
                rect("door", 480, 380, 40, 100, "#2b2b2b"),
            ],
            "svg": [],
            "v2_extra": [
                rect("ground", 0, 480, 1000, 170, SNOW),
            ],
        },
        # Improve stage (self-critique): light the window, add moon + stars.
        "improve": {
            "brush": [],
            "shapes": [
                rect("window", 470, 340, 50, 50, LAMP),
                ellipse("moon", 700, 100, 50, 50, CREAM),
            ],
            "svg": [
                svg_op(450, 310, 90, 90,
                       '<circle cx="45" cy="45" r="38" fill="#ffd97a" opacity="0.6"/>'),
            ],
            "v2_extra": [
                ellipse("star1", 150, 100, 10, 10, "#ffffff"),
                ellipse("star2", 850, 80, 10, 10, "#ffffff"),
                ellipse("star3", 700, 60, 10, 10, "#ffffff"),
            ],
        },
        "brush": [],  # top-level brush/shapes/svg unused for T5; see draft/improve
        "shapes": [],
        "svg": [],
        "v2_extra": [],
    },
}
