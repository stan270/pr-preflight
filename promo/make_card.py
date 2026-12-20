#!/usr/bin/env python3
"""Render the pr-preflight launch card from a REAL run (alacritty banned case)."""
from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 1040
BG = (13, 17, 23)
CARD = (22, 27, 34)
BORDER = (48, 54, 61)
TEXT = (230, 237, 243)
MUTED = (139, 148, 158)
GREEN = (63, 185, 80)
RED = (248, 81, 73)
YELLOW = (210, 153, 34)
ACCENT = (88, 166, 255)

mono = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
mono_b = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
F_CMD = ImageFont.truetype(mono_b, 40)
F_LINE = ImageFont.truetype(mono, 36)
F_SMALL = ImageFont.truetype(mono, 30)
F_VERDICT = ImageFont.truetype(mono_b, 64)

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

# window card
d.rounded_rectangle([40, 40, W - 40, H - 40], radius=28, fill=CARD, outline=BORDER, width=2)
# traffic dots
for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
    x = 92 + i * 52
    d.ellipse([x, 84, x + 28, 84 + 28], fill=c)
d.text((240, 78), "pr-preflight — check before you open the PR", font=F_SMALL, fill=MUTED)

x, y = 92, 170
d.text((x, y), "$ ", font=F_CMD, fill=GREEN)
d.text((x + 52, y), "pr-preflight check --repo alacritty/alacritty --issue 9132", font=F_CMD, fill=TEXT)
y += 96

lines = [
    ("POLICY      ", RED, "STOP", "tier: banned — AI/agent contributions not allowed"),
    ("DUPLICATES  ", YELLOW, "CHECK", "three-state search: open / closed / merged + claim comments"),
    ("EVIDENCE    ", YELLOW, "CHECK", "reproduction / baseline tests / patched tests"),
]
for label, color, status, desc in lines:
    d.text((x, y), label, font=F_LINE, fill=MUTED)
    d.text((x + 330, y), status, font=F_LINE, fill=color)
    y += 58
    d.text((x + 330, y), desc, font=F_SMALL, fill=TEXT)
    y += 84

y += 10
d.line([x, y, W - 92, y], fill=BORDER, width=2)
y += 44
d.text((x, y), "Verdict: ", font=F_VERDICT, fill=TEXT)
d.text((x + 430, y), "STOP", font=F_VERDICT, fill=RED)
d.text((x + 700, y + 14), "exit code 3", font=F_LINE, fill=MUTED)
y += 120
d.text((x, y), "source: alacritty/CONTRIBUTING.md — registry of 36 repos, source-linked", font=F_SMALL, fill=MUTED)
y += 52
d.text((x, y), "github.com/stan270/pr-preflight", font=F_SMALL, fill=ACCENT)

img.save("/home/hatch/workspace/pr-preflight/promo/launch-card-stop.png")
print("saved")
