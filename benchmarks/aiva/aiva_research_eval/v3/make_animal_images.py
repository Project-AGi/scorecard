#!/usr/bin/env python3
"""Generate the animal-identification test images for the research v3 eval.

Each image is a simple, bold, high-contrast illustration drawn with PIL —
no web downloads, fully reproducible. The distinctive features are drawn
large so a vision encoder can pick them up:

- robin.png (Image A): a thrush-sized bird with a brick-red breast, dark
  head and back, a white ring around the eye, and a yellow beak, perched
  on a branch.
- fox.png (Image B): a red fox — orange-red coat, pointed ears, black
  legs, and a bushy tail with a white tip.
- redpanda.png (Image C): a red panda — reddish-brown body, a long tail
  with alternating red and cream rings, a white face mask, and pointed
  ears.

Run: python3 make_animal_images.py [--out DIR]  (default: images/ next to this file)
"""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
OUT = HERE / "images"
W, H = 480, 360

SKY = (135, 206, 235)
GRASS = (110, 180, 90)
BROWN = (101, 67, 50)
DARK = (60, 60, 66)
CREAM = (245, 235, 210)


def robin():
    img = Image.new("RGB", (W, H), SKY)
    d = ImageDraw.Draw(img)
    # ground / branch
    d.rectangle([0, 300, W, H], fill=GRASS)
    d.line([(60, 300), (430, 265)], fill=BROWN, width=14)
    # body: dark grey-brown ellipse
    d.ellipse([170, 120, 330, 290], fill=(90, 80, 75))
    # brick-red breast: big red ellipse on the front
    d.ellipse([185, 165, 300, 285], fill=(178, 58, 40))
    # head: dark circle
    d.ellipse([235, 70, 315, 150], fill=(70, 68, 72))
    # white eye-ring: bold white circle around a black eye
    d.ellipse([272, 92, 296, 116], fill=(255, 255, 255))
    d.ellipse([279, 99, 289, 109], fill=(0, 0, 0))
    # yellow beak: triangle pointing right
    d.polygon([(312, 105), (345, 114), (312, 124)], fill=(230, 180, 40))
    # tail: dark rectangle angled down-left
    d.polygon([(180, 240), (120, 300), (140, 305), (195, 260)], fill=(70, 68, 72))
    # legs: thin dark lines to the branch
    d.line([(245, 288), (245, 268)], fill=DARK, width=5)
    d.line([(270, 288), (270, 268)], fill=DARK, width=5)
    return img


def fox():
    img = Image.new("RGB", (W, H), (150, 200, 140))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 290, W, H], fill=(120, 150, 80))
    # bushy tail: long orange ellipse sweeping left, white tip
    d.ellipse([40, 220, 210, 300], fill=(200, 90, 30))
    d.ellipse([40, 225, 95, 295], fill=(245, 245, 240))
    # body: orange ellipse
    d.ellipse([170, 170, 360, 300], fill=(205, 95, 35))
    # chest: white patch
    d.ellipse([300, 220, 360, 295], fill=(245, 240, 230))
    # head: orange circle
    d.ellipse([320, 110, 410, 200], fill=(205, 95, 35))
    # pointed ears: triangles with dark tips
    d.polygon([(330, 125), (345, 70), (365, 120)], fill=(205, 95, 35))
    d.polygon([(330, 125), (342, 82), (358, 118)], fill=(40, 30, 25))
    d.polygon([(375, 120), (395, 68), (408, 122)], fill=(205, 95, 35))
    d.polygon([(380, 118), (394, 80), (402, 120)], fill=(40, 30, 25))
    # eye + nose
    d.ellipse([375, 140, 387, 152], fill=(0, 0, 0))
    d.ellipse([398, 168, 410, 180], fill=(0, 0, 0))
    # black legs
    for x in (210, 250, 300, 335):
        d.rectangle([x, 285, x + 14, 320], fill=(30, 25, 22))
    return img


def red_panda():
    img = Image.new("RGB", (W, H), (90, 140, 90))
    d = ImageDraw.Draw(img)
    # branch
    d.line([(30, 290), (450, 250)], fill=BROWN, width=16)
    # ringed tail: thick arc with alternating red / cream bands
    # draw as a series of overlapping circles along an arc
    import math
    for i, ang in enumerate(range(200, 330, 12)):
        rad = math.radians(ang)
        cx = 330 + int(110 * math.cos(rad))
        cy = 210 + int(70 * math.sin(rad))
        col = (165, 60, 35) if (i % 2 == 0) else CREAM
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=col)
    # body: reddish-brown ellipse
    d.ellipse([150, 130, 310, 280], fill=(165, 60, 35))
    # belly: slightly lighter
    d.ellipse([175, 190, 285, 275], fill=(185, 80, 45))
    # head: round, reddish
    d.ellipse([250, 70, 340, 160], fill=(165, 60, 35))
    # white face mask: two white patches around the eyes
    d.ellipse([262, 95, 292, 125], fill=(245, 240, 230))
    d.ellipse([300, 95, 330, 125], fill=(245, 240, 230))
    d.ellipse([272, 105, 282, 115], fill=(0, 0, 0))
    d.ellipse([310, 105, 320, 115], fill=(0, 0, 0))
    # pointed ears with white tufts
    d.polygon([(258, 85), (268, 45), (285, 78)], fill=(165, 60, 35))
    d.polygon([(262, 80), (269, 55), (280, 76)], fill=(245, 240, 230))
    d.polygon([(308, 78), (322, 42), (335, 85)], fill=(165, 60, 35))
    d.polygon([(314, 76), (321, 52), (330, 80)], fill=(245, 240, 230))
    # dark legs
    for x in (180, 215, 260, 290):
        d.rectangle([x, 265, x + 16, 295], fill=(45, 30, 25))
    return img


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=OUT,
                    help="output directory (default: images/ next to this file)")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for name, fn in [("robin", robin), ("fox", fox), ("redpanda", red_panda)]:
        path = args.out / f"{name}.png"
        fn().save(path)
        print(f"wrote {path} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
