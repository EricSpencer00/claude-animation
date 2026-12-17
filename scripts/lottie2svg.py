#!/usr/bin/env python3
"""Convert an Anthropic frame-by-frame Lottie (one layer per frame, filled bezier shapes) to
(a) per-frame SVGs and (b) one self-contained animated SVG (SMIL, discrete frames).
usage: lottie2svg.py in.json outdir [--frames 0,10,20]  -> outdir/anim.svg, outdir/f###.svg"""
import json, sys, os

def rgb(c):
    return '#%02X%02X%02X' % tuple(round(x*255) for x in c[:3])

def bez(p):
    v, i, o, cl = p['v'], p['i'], p['o'], p.get('c', True)
    if not v: return ''
    d = 'M%.2f %.2f' % tuple(v[0])
    n = len(v)
    for k in range(1, n + (1 if cl else 0)):
        a, b = k - 1, k % n
        c1 = (v[a][0] + o[a][0], v[a][1] + o[a][1])
        c2 = (v[b][0] + i[b][0], v[b][1] + i[b][1])
        d += 'C%.2f %.2f %.2f %.2f %.2f %.2f' % (*c1, *c2, *v[b])
    return d + ('Z' if cl else '')

def val(k):
    if isinstance(k, dict) and 'k' in k: k = k['k']
    if isinstance(k, list) and k and isinstance(k[0], dict): k = k[0].get('s', k)
    return k

def layer_svg(layer):
    out = []
    for g in layer.get('shapes', []):
        its = g.get('it', [g])
        ds = [bez(val(s['ks'])[0] if isinstance(val(s['ks']), list) and val(s['ks']) and isinstance(val(s['ks'])[0], dict) else val(s['ks'])) for s in its if s.get('ty') == 'sh']
        fl = next((s for s in its if s.get('ty') == 'fl'), None)
        tr = next((s for s in its if s.get('ty') == 'tr'), None)
        if not ds or not fl: continue
        col = rgb(val(fl['c']))
        t = ''
        if tr:
            p = val(tr['p']); a = val(tr['a']); s = val(tr['s'])
            t = ' transform="translate(%g %g) scale(%g %g) translate(%g %g)"' % (p[0], p[1], s[0]/100, s[1]/100, -a[0], -a[1])
        out.append('<path fill="%s" fill-rule="nonzero"%s d="%s"/>' % (col, t, ''.join(ds)))
    return ''.join(out)

def main():
    src, outdir = sys.argv[1], sys.argv[2]
    d = json.load(open(src)); os.makedirs(outdir, exist_ok=True)
    W, H, fr = d['w'], d['h'], d.get('fr', 12)
    asset_layers = [l for a in d.get('assets', []) for l in a.get('layers', [])]
    comps = {a['id']: a for a in d.get('assets', []) if 'layers' in a}
    frames = {}  # frame -> list of svg strings (bottom->top)
    for L in reversed(d['layers']):
        refs = comps.get(L.get('refId'))
        subs = refs['layers'] if refs else [L]
        for s in subs:
            svg = layer_svg(s)
            for f in range(int(s.get('ip', 0)), int(s.get('op', 0))):
                frames.setdefault(f, []).append(svg)
    total = int(d['op'])
    only = None
    if '--frames' in sys.argv: only = {int(x) for x in sys.argv[sys.argv.index('--frames')+1].split(',')}
    hdr = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">' % (W, H, W, H)
    dur = total / fr
    body = []
    for f in range(total):
        s = ''.join(frames.get(f, []))
        if not only or f in only:
            open(os.path.join(outdir, 'f%03d.svg' % f), 'w').write(hdr + '<rect width="100%" height="100%" fill="#FAF9F5"/>' + s + '</svg>')
        body.append('<g visibility="hidden">%s<set attributeName="visibility" to="visible" begin="%.4fs" dur="%.4fs" repeatCount="1"/></g>' % (s, f/fr, 1/fr))
    # loop: use a repeating wrapper via begin chain
    anim = hdr + ''.join(body).replace('begin="', 'begin="t.begin+') + '<rect id="t" width="0" height="0"><animate attributeName="x" from="0" to="1" dur="%.4fs" begin="0s;t.end" /></rect></svg>' % dur
    open(os.path.join(outdir, 'anim.svg'), 'w').write(anim)
    print('frames', total, 'fps', fr, 'dur %.2fs' % dur, 'size', W, H)
main()
