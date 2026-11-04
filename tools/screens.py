#!/usr/bin/env python3
"""Renders Strata's real frames, from tools/shot.cpp, onto its artwork for review.
screens.py <shot binary> <out.html>"""
import html, json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
Q = 1024
ART = (ROOT / 'panel.svg.fragment').read_text()
PALETTE = re.findall(r'id="grainfield_palette_\d+"[^>]*fill="([^"]+)" stroke="([^"]+)" stroke-width="([^"]+)"', ART)

def apply(frame):
    art = re.sub(r'<circle id="grainfield_palette[^>]*/>', '', ART)
    def node(m):
        i = int(m.group(2)); tag = m.group(0)
        x, y, scale, c, s, shade, paint = frame['nodes'][i]
        matrix = f'matrix({scale*c/Q/Q:.4f} {scale*s/Q/Q:.4f} {-scale*s/Q/Q:.4f} {scale*c/Q/Q:.4f} {x/Q:.3f} {y/Q:.3f})'
        tag = re.sub(r'transform="[^"]*"', f'transform="{matrix}"', tag)
        if i < 4:
            pts = frame['paths'][i]
            tag = re.sub(r' d="[^"]*"', ' d="M' + ' L'.join(f'{a/Q:.3f},{b/Q:.3f}' for a, b in pts) + ' Z"', tag)
        if paint:
            fill, stroke, width = PALETTE[shade]
            tag = re.sub(r'stroke="[^"]*"', f'stroke="{stroke}"', tag, count=1)
            tag = re.sub(r'stroke-width="[^"]*"', f'stroke-width="{width}"', tag)
            if paint == 2 and 'fill="none"' not in tag:
                tag = re.sub(r'fill="[^"]*"', f'fill="{fill}"', tag, count=1)
        return tag
    art = re.sub(r'<(path|circle) id="grainfield_node_(\d+)"[^>]*/>', node, art)
    def text(m):
        i = int(m.group(1)); x, y, scale, chars = frame['texts'][i]
        tag = re.sub(r'transform="[^"]*"', f'transform="matrix({scale/Q:.3f} 0 0 {scale/Q:.3f} {x/Q:.3f} {y/Q:.3f})"', m.group(0))
        return re.sub(r'>[^<]*</text>', f'>{html.escape(chars)}</text>', tag)
    art = re.sub(r'<text id="grainfield_text_(\d+)"[^>]*>[^<]*</text>', text, art)
    art = art.replace('UniversNextPro-Light', 'Helvetica Neue, Arial')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="480" height="220" viewBox="0 0 480 220"><rect width="480" height="220" fill="#000"/>{art}</svg>'

# seconds, then the eight controls (time density dry size shape freeze feedback reverb), then page
D = [.25, .35, .5, .5, .65, 0, 0, 0]
def at(seconds, page=0, **kw):
    names = ["time", "density", "dry", "size", "shape", "freeze", "feedback", "reverb"]
    r = [D[i] if n not in kw else kw[n] for i, n in enumerate(names)]
    return (seconds, *r, page)
script = [
    at(3),                                                   # 0: the default
    at(3, density=.9, size=.85, shape=.3, time=.55, feedback=.6),   # 1: dense, long, feedback
    at(0.5, density=.6, time=.4),
    at(2.5, page=1, density=.6, time=.4, freeze=.4, feedback=.5),   # 3: frozen, scanning
    at(3, page=1, time=.7, density=.5, size=.6, shape=.5, reverb=.85, feedback=.2),  # 4: reverb shimmer
    at(3, density=.15, size=.15, shape=.9, time=.1),                # 5: sparse, short
]
shots = [0, 1, 3, 4, 5]
captions = ["the default", "Density, Size and Feedback up, Shape down", "frozen, Feedback scanning", "Reverb at 85", "sparse, short grains, Shape up"]
lines = '\n'.join(' '.join(str(x) for x in r) for r in script)
frames = json.loads(subprocess.run([sys.argv[1]], input=lines, capture_output=True, text=True, check=True).stdout)
body = ''.join(f'<div style="margin:0 0 10px">{apply(frames[i])}<div>{c}</div></div>' for i, c in zip(shots, captions))
pathlib.Path(sys.argv[2]).write_text(f'<html><body style="margin:0;padding:8px;background:#111;color:#ccc;font:13px Helvetica;width:480px">{body}</body></html>')
