#!/usr/bin/env python3
"""Writes Grainfield's screen artwork, panel.svg.fragment, and its node and text
indices, panel.h. Black, white and greys only. python tools/make_panel.py"""
import math, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
P = "grainfield"
FONT = 'font-family="UniversNextPro-Light"'
POINTS = 64
out = [f'<g id="{P}_panel">']
nodes = {}
def node(name):
    nodes[name] = len(nodes)
    return f'{P}_node_{nodes[name]}'
def f(v): return f"{v:.4f}".rstrip("0").rstrip(".")
def path(pts): return "M" + " L".join(f"{f(x)},{f(y)}" for x, y in pts) + " Z"
W, L, M, D, DD, G = "#E6E6E6", "#B4B4B4", "#8C8C8C", "#5A5A5A", "#2A2A2A", "#1E1E1E"

# --- Mutable outlines first (nodes 0..3): the recording's two halves and the two
#     lines from the Time window down to the scope. The display reshapes them.
for q in range(4):
    # each quarter of the recording: 100 px wide, points within 64 px of its centre
    pts = [(-50 + i * 100 / 31, -1 - (i % 3) * 0.1) for i in range(32)] + [(50 - i * 100 / 31, 1 + (i % 3) * 0.1) for i in range(32)]
    out.append(f'<path id="{node(f"wave{q}")}" transform="matrix(1 0 0 1 {90 + 100 * q} 67)" d="{path(pts)}" fill="none" stroke="{M}" stroke-width="0.5"/>')

# --- The two-page header (SDK 1.4): eight bar nodes, text slots 0..15 ----------
out.append('<!-- SDK two-page header: keep this block before machine artwork below y=38. -->')
out.append('<path d="M0,0 L480,0 L480,38 L0,38 Z" fill="#000000"/>')
greys = ["#000000", "#323232", "#4B4B4B", "#646464", "#7D7D7D", "#969696", "#AFAFAF", "#CDCDCD"]
for i in range(8):
    out.append(f'<path id="{node(f"bar{i}")}" transform="matrix(1 0 0 1 {60 * i} 0)" d="M0,0 L60,0 L60,20 L0,20 Z" fill="{greys[i]}" stroke="{greys[i]}" stroke-width="0.5"/>')
texts = []
def text(x, y, fill, size, initial="-"):
    i = len(texts); texts.append(i)
    out.append(f'<text id="{P}_text_{i}" transform="matrix(1 0 0 1 {f(x)} {f(y)})" fill="{fill}" {FONT} font-size="{size}px">{initial}</text>')
    return i
for col in range(4): text(5 + 120 * col, 10, "#CBCBCB" if col < 2 else "#000000", 10)
for col in range(4): text(65 + 120 * col, 17.4, "#CBCBCB" if col < 2 else "#000000", 20)
for col in range(4): text(5 + 120 * col, 33, "#5A5A5A", 10)
for col in range(4): text(65 + 120 * col, 33, "#707070", 13)

# --- Static artwork -----------------------------------------------------------------
# The recording's frame.
out.append(f'<path d="M40,48 L440,48 L440,86 L40,86 Z" fill="none" stroke="{D}" stroke-width="0.8"/>')
# The scope: frame and graticule.
out.append(f'<path d="M60,106 L420,106 L420,196 L60,196 Z" fill="none" stroke="{L}" stroke-width="1"/>')
for k in range(1, 9):
    x = 60 + 40 * k
    out.append(f'<path d="M{f(x - 0.25)},106.5 L{f(x + 0.25)},106.5 L{f(x + 0.25)},195.5 L{f(x - 0.25)},195.5 Z" fill="none" stroke="{DD}" stroke-width="0.4"/>')
for k in range(1, 4):
    y = 106 + 22.5 * k
    out.append(f'<path d="M60.5,{f(y - 0.25)} L419.5,{f(y - 0.25)} L419.5,{f(y + 0.25)} L60.5,{f(y + 0.25)} Z" fill="none" stroke="{DD}" stroke-width="0.4"/>')
out.append(f'<text transform="matrix(1 0 0 1 64 116)" fill="{D}" {FONT} font-size="8px">grains</text>')
out.append(f'<text transform="matrix(1 0 0 1 44 96)" fill="{D}" {FONT} font-size="8px">now</text>')
out.append(f'<text transform="matrix(1 0 0 1 414 96)" fill="{D}" {FONT} font-size="8px">older</text>')
# The ruler.
out.append(f'<path d="M34,208 L446,208 L446,212 L34,212 Z" fill="#1A1A1A" stroke="{D}" stroke-width="0.6"/>')
for k in range(41):
    x = 40 + k * 10; t = 4 if k % 5 == 0 else 2
    out.append(f'<path d="M{f(x - 0.25)},{208 - t} L{f(x + 0.25)},{208 - t} L{f(x + 0.25)},208 L{f(x - 0.25)},208 Z" fill="none" stroke="{M if k % 5 == 0 else D}" stroke-width="0.4"/>')

# --- Moving parts ---------------------------------------------------------------------
# The Time window: two brackets, placed apart by Size.
out.append(f'<path id="{node("bracket0")}" transform="matrix(1 0 0 1 200 0)" d="M0,45 L5,45 L5,46.4 L1.4,46.4 L1.4,87.6 L5,87.6 L5,89 L0.9,89 L0.9,105.5 L0.5,105.5 L0.5,89 L0,89 Z" fill="{W}" stroke="{W}" stroke-width="0.4"/>')
out.append(f'<path id="{node("bracket1")}" transform="matrix(1 0 0 1 260 0)" d="M0,45 L-5,45 L-5,46.4 L-1.4,46.4 L-1.4,87.6 L-5,87.6 L-5,89 L-0.9,89 L-0.9,105.5 L-0.5,105.5 L-0.5,89 L0,89 Z" fill="{W}" stroke="{W}" stroke-width="0.4"/>')
# Frozen: a padlock by the recording.
out.append(f'<path id="{node("lock")}" transform="matrix(1 0 0 1 452 60)" d="M-5,8 L5,8 L5,0 L3.2,0 L3.2,-3.5 L2.3,-5.6 L0,-6.4 L-2.3,-5.6 L-3.2,-3.5 L-3.2,0 L-5,0 Z" fill="{W}" stroke="{W}" stroke-width="0.5"/>')
# Reverb: a long low tail behind the grains.
tail = []
for i in range(48):
    t = i / 47
    a = (1 - math.exp(-t * 18)) * math.exp(-t * 3.2)
    tail.append((-170 + t * 340, -a * 26))
out.append(f'<path id="{node("tail")}" transform="matrix(1 0 0 1 240 194)" d="{path(tail)}" fill="none" stroke="{D}" stroke-width="0.8"/>')
# Shimmer: small sparkles above the grains.
for k in range(6):
    out.append(f'<path id="{node(f"spark{k}")}" transform="matrix(1 0 0 1 100 120)" d="M-3,-0.35 L-0.35,-0.35 L-0.35,-3 L0.35,-3 L0.35,-0.35 L3,-0.35 L3,0.35 L0.35,0.35 L0.35,3 L-0.35,3 L-0.35,0.35 L-3,0.35 Z" fill="{W}" stroke="{W}" stroke-width="0.3"/>')
# Feedback: small grains rising back up into the recording.
def envelope(peak, width, height, steps=24):
    pts = []
    for k in range(steps + 1):
        t = k / steps
        a = math.sin(math.pi / 2 * t / peak) ** 2 if t < peak else math.cos(math.pi / 2 * (t - peak) / (1 - peak)) ** 2
        pts.append((-width / 2 + t * width, -max(a * height, 0.0)))
    # close along the base, a hair below, so every point is distinct
    return path(pts + [(width / 2, 0.4), (-width / 2, 0.4)])
for k in range(4):
    out.append(f'<path id="{node(f"riser{k}")}" transform="matrix(1 0 0 1 240 100)" d="{envelope(0.4, 12, 7, 12)}" fill="none" stroke="{M}" stroke-width="0.7"/>')
# Grains: sixteen slots, each drawn in five shapes (fast attack .. slow attack); one shows.
PEAKS = [0.12, 0.31, 0.5, 0.69, 0.88]
for slot in range(16):
    for v, peak in enumerate(PEAKS):
        out.append(f'<path id="{node(f"grain{slot}_{v}")}" transform="matrix(1 0 0 1 240 194)" d="{envelope(peak, 40, 60)}" fill="none" stroke="{W}" stroke-width="0.9"/>')
frozen_text = text(44, 44, "#B4B4B4", 8, "-")

# --- Palette: greys only, parked off screen ---------------------------------------------
palette = [("black", "#000000", "#000000", 0.6)]
for i, c in enumerate(["#E6E6E6", "#C8C8C8", "#AAAAAA", "#8C8C8C", "#707070", "#555555", "#3C3C3C"]):
    palette.append((f"grey{i}", "#000000", c, 0.9))
palette += [("wave", "#000000", "#8C8C8C", 0.6), ("wave_frozen", "#000000", "#E6E6E6", 0.7),
            ("solid", "#E6E6E6", "#E6E6E6", 0.4)]
for i, (_, fill, stroke, width) in enumerate(palette):
    out.append(f'<circle id="{P}_palette_{i}" cx="640" cy="0" r="1" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')
out.append('</g>')
(ROOT / "panel.svg.fragment").write_text("\n".join(out) + "\n")

h = ["#pragma once", "// Written by tools/make_panel.py: the artwork's node, text and palette indices.", "namespace grainfield { namespace panel {"]
for name in ("wave0", "bar0", "bracket0", "bracket1", "lock", "tail", "spark0", "riser0", "grain0_0"):
    h.append(f"const unsigned {name} = {nodes[name]};")
h.append(f"const unsigned shapes = {len(PEAKS)}, slots = 16, sparks = 6, risers = 4;")
h.append(f"const unsigned node_count = {len(nodes)};")
h.append(f"const unsigned frozen_text = {frozen_text}, text_count = {len(texts)};")
for i, (name, *_ ) in enumerate(palette): h.append(f"const unsigned shade_{name} = {i};")
h.append(f"const unsigned palette_count = {len(palette)};")
h.append("}}")
(ROOT / "panel.h").write_text("\n".join(h) + "\n")
print(len(nodes), "nodes,", len(texts), "texts,", len(palette), "palette")
