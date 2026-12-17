#!/usr/bin/env python3
"""Claude-style hand-drawn SVG animation: thick black marker line, loose flat colour fills,
frame-by-frame boil at 12 fps. Stdlib only.

  python3 claude_anim.py spec.json OUTDIR     # writes anim.svg, final.svg, frames/f###.svg
  from claude_anim import Scene, presets      # python API

Measured from claude.com's own Lottie files (1200x1200, 12 fps): ink #141413 ~22px, fills #E3DACC /
#D97757 / #DEDCD1 offset from the line, background #FAF9F5, draw-on ~1.2s then boil on twos."""
import math, random, json, sys, os, re, glob

INK, BG = '#141413', '#FAF9F5'
COL = {'ink': INK, 'sand': '#E3DACC', 'clay': '#D97757', 'sage': '#DEDCD1', 'bg': BG}
EASE = lambda t: t * t * (3 - 2 * t)

# ---------- geometry: everything becomes a list of (x, y) points ----------
def arc(cx, cy, rx, ry, a0=0, a1=360, n=None):
    n = n or max(12, int(abs(a1 - a0) / 6))
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def circle(cx, cy, r): return arc(cx, cy, r, r, -90, 270)
def poly(*p, close=False): return list(p) + ([p[0]] if close else [])
def rect(x, y, w, h, r=0):
    if not r: return poly((x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y), close=False)
    return (arc(x + w - r, y + r, r, r, -90, 0, 5) + arc(x + w - r, y + h - r, r, r, 0, 90, 5) +
            arc(x + r, y + h - r, r, r, 90, 180, 5) + arc(x + r, y + r, r, r, 180, 270, 5) + [(x + r, y)])
def spline(pts, closed=False, step=5):
    """Catmull-Rom through pts, resampled ~step px."""
    P = list(pts); out = []
    if closed: P = [P[-1]] + P + [P[0], P[1]]
    else: P = [P[0]] + P + [P[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        n = max(2, int(math.dist(p1, p2) / step))
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t +
                                   (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    out.append(P[-2] if not closed else out[0])
    return out
def path(d, step=5):
    """SVG path d (M L H V C S Q Z, abs+rel) -> list of subpaths."""
    toks = re.findall(r'[MmLlHhVvCcSsQqZz]|-?\d*\.?\d+(?:e-?\d+)?', d); subs, cur, i = [], [], 0
    x = y = sx = sy = 0; cmd = ''; lc = None
    def num(): nonlocal i; v = float(toks[i]); i += 1; return v
    def bez(pts):
        n = max(4, int(sum(math.dist(pts[k], pts[k + 1]) for k in range(len(pts) - 1)) / step)); out = []
        for k in range(1, n + 1):
            t = k / n; m = len(pts) - 1; q = list(pts)
            for r in range(m):
                q = [((1 - t) * q[j][0] + t * q[j + 1][0], (1 - t) * q[j][1] + t * q[j + 1][1]) for j in range(len(q) - 1)]
            out.append(q[0])
        return out
    while i < len(toks):
        if re.match(r'[A-Za-z]', toks[i]): cmd = toks[i]; i += 1
        rel = cmd.islower(); c = cmd.upper()
        if c == 'Z':
            if cur: cur.append((sx, sy)); subs.append(cur); cur = []
            x, y = sx, sy; continue
        if c == 'M':
            if cur: subs.append(cur)
            nx, ny = num(), num(); x, y = (x + nx, y + ny) if rel else (nx, ny); sx, sy = x, y; cur = [(x, y)]; cmd = 'l' if rel else 'L'; lc = None
        elif c == 'L': nx, ny = num(), num(); x, y = (x + nx, y + ny) if rel else (nx, ny); cur.append((x, y)); lc = None
        elif c == 'H': nx = num(); x = x + nx if rel else nx; cur.append((x, y)); lc = None
        elif c == 'V': ny = num(); y = y + ny if rel else ny; cur.append((x, y)); lc = None
        elif c == 'C':
            a = [num() for _ in range(6)]; a = [a[k] + (x if k % 2 == 0 else y) for k in range(6)] if rel else a
            cur += bez([(x, y), (a[0], a[1]), (a[2], a[3]), (a[4], a[5])]); lc = (a[2], a[3]); x, y = a[4], a[5]
        elif c == 'S':
            a = [num() for _ in range(4)]; a = [a[k] + (x if k % 2 == 0 else y) for k in range(4)] if rel else a
            c1 = (2 * x - lc[0], 2 * y - lc[1]) if lc else (x, y)
            cur += bez([(x, y), c1, (a[0], a[1]), (a[2], a[3])]); lc = (a[0], a[1]); x, y = a[2], a[3]
        elif c == 'Q':
            a = [num() for _ in range(4)]; a = [a[k] + (x if k % 2 == 0 else y) for k in range(4)] if rel else a
            cur += bez([(x, y), (a[0], a[1]), (a[2], a[3])]); lc = None; x, y = a[2], a[3]
    if cur: subs.append(cur)
    return subs

def resample(pts, step):
    out = [pts[0]]; acc = 0
    for a, b in zip(pts, pts[1:]):
        d = math.dist(a, b)
        while acc + d >= step and d > 0:
            t = (step - acc) / d; a = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t); out.append(a); d = math.dist(a, b); acc = 0
        acc += d
    if math.dist(out[-1], pts[-1]) > 1: out.append(pts[-1])
    return out
def length(pts): return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))

# ---------- hand tremor ----------
class Tremor:
    """smooth 2-D noise = a few random sines; one instance per stroke per drawing."""
    def __init__(s, rng, amp, wl):
        s.w = [(rng.uniform(0.6, 1.4) * 2 * math.pi / wl, rng.uniform(0, 6.3), rng.uniform(0.5, 1) * amp, rng.uniform(0, 6.3), rng.uniform(0, 6.3)) for _ in range(3)]
    def __call__(s, d):
        return (sum(a * math.sin(f * d + p) for f, p, a, _, _ in s.w), sum(a * math.sin(f * d * 1.13 + q) for f, _, a, _, q in s.w))

def brush(pts, w, rng, wob, prog=1.0):
    """variable-width marker outline polygon along pts; prog<1 draws only the first part."""
    pts = resample(pts, 10)
    if len(pts) < 2: pts = pts * 2
    L = length(pts); T = Tremor(rng, wob * 0.5, 220); S = Tremor(rng, 0.07, 90); d = 0; line = []
    for k, p in enumerate(pts):
        if k: d += math.dist(pts[k - 1], p)
        o = T(d); line.append((p[0] + o[0], p[1] + o[1], d))
    keep = [q for q in line if q[2] <= L * prog] or line[:2]
    if len(keep) < 2: keep = line[:2]
    left, right, nrm = [], [], []; n = len(keep)
    for k, (x, y, d) in enumerate(keep):
        a, b = keep[max(0, k - 2)], keep[min(n - 1, k + 2)]
        tx, ty = b[0] - a[0], b[1] - a[1]; m = math.hypot(tx, ty) or 1; nx, ny = -ty / m, tx / m
        ww = w * (1 + S(d)[0]) / 2
        left.append((x + nx * ww, y + ny * ww)); right.append((x - nx * ww, y - ny * ww)); nrm.append((nx, ny, ww))
    def cap(k, sign):
        x, y = keep[k][0], keep[k][1]; nx, ny, r = nrm[k]; tx, ty = ny * sign, -nx * sign
        return [(x + r * (math.cos(th) * nx * sign + math.sin(th) * tx), y + r * (math.cos(th) * ny * sign + math.sin(th) * ty)) for th in [math.pi * i / 8 for i in range(1, 8)]]
    def orient(pl):
        ar = sum(pl[j][0] * pl[(j + 1) % len(pl)][1] - pl[(j + 1) % len(pl)][0] * pl[j][1] for j in range(len(pl)))
        return pl if ar >= 0 else pl[::-1]
    outline = [orient(left + cap(n - 1, 1) + right[::-1] + cap(0, -1))]
    corners = []
    for k in range(1, n - 1):
        v1 = (keep[k][0] - keep[k - 1][0], keep[k][1] - keep[k - 1][1]); v2 = (keep[k + 1][0] - keep[k][0], keep[k + 1][1] - keep[k][1])
        c = (v1[0] * v2[0] + v1[1] * v2[1]) / ((math.hypot(*v1) * math.hypot(*v2)) or 1)
        if c < 0.75: corners.append(orient(circle(keep[k][0], keep[k][1], nrm[k][2] * 0.98)[:-1:2]))
    return outline + corners
def blob(pts, rng, wob, dx, dy, scale):
    cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
    pts = resample(pts, 7); per = length(pts); T = Tremor(rng, min(wob, per / 60), max(50, per / 3)); d = 0; out = []
    for k, p in enumerate(pts):
        if k: d += math.dist(pts[k - 1], p)
        o = T(d); out.append((cx + (p[0] - cx) * scale + dx + o[0], cy + (p[1] - cy) * scale + dy + o[1]))
    return [out]
def d_of(polys):
    """compact path data: absolute M then relative l deltas."""
    out = []
    for pl in polys:
        q = [(round(p[0]), round(p[1])) for p in pl]; out.append('M%d %dl' % q[0] + ' '.join('%d %d' % (b[0] - a[0], b[1] - a[1]) for a, b in zip(q, q[1:])) + 'z')
    return ''.join(out)

# ---------- scene ----------
class Scene:
    def __init__(s, size=1200, ink=21, seed=1, fps=12, draw=0, hold=3.2, loop=True, wobble=1.6, bg=BG, boil=12, twos=False):
        s.size, s.ink, s.seed, s.fps, s.draw, s.hold, s.loop, s.wob, s.bg, s.boil, s.twos = size, ink, seed, fps, draw, hold, loop, wobble, bg, boil, twos
        s.items = []; s.cyc = []
    def stroke(s, pts, w=1.0, at=None, color='ink'):
        """ink line. pts: points, or an SVG path d string (all subpaths drawn). at: start 0..1 within draw-on."""
        for sub in (path(pts) if isinstance(pts, str) else [pts]): s.items.append(('ink', sub, w, at, COL.get(color, color)))
        return s
    def fill(s, pts, color='sand', dx=0, dy=0, scale=1.0, at=None):
        """loose colour patch, offset from the line it belongs with (misregistration is the look)."""
        for sub in (path(pts) if isinstance(pts, str) else [pts]): s.items.append(('fill', sub, COL.get(color, color), dx, dy, scale, at))
        return s
    def add(s, preset, *a, **k): preset(s, *a, **k); return s
    def cycle(s, preset, **k):
        """animate a preset through its measured state cycle (preset.n frames at 12 fps); the scene loops seamlessly over it."""
        s.cyc.append((preset, k)); return s
    def drawing(s, f, prog):
        """one hand-made drawing: fresh tremor seed f. prog = draw-on progress 0..1."""
        rng = random.Random(s.seed * 1000 + f); out = []
        ink = [i for i in s.items if i[0] == 'ink']; n = max(1, len(ink)); k = 0
        for it in sorted(s.items, key=lambda i: i[0] != 'fill'):
            if it[0] == 'fill':
                _, pts, col, dx, dy, sc, at = it
                a = (at if at is not None else 0.2); t = min(1, max(0, (prog - a) / 0.2))
                if t <= 0: continue
                out.append('<path fill="%s" d="%s"/>' % (col, d_of(blob(pts, rng, s.wob * 0.8, dx * s.size / 1200, dy * s.size / 1200, sc * (0.6 + 0.4 * EASE(t))))))
            else:
                _, pts, w, at, col = it
                a = at if at is not None else k / n * 0.6; span = 1 - 0.6 * (n - 1) / n if at is None else 0.4
                span = max(span, 0.15); p = min(1, max(0, (prog - a) / span)); k += 1
                if p <= 0: continue
                out.append('<path fill="%s" d="%s"/>' % (col, d_of(brush(pts, w * s.ink * s.size / 1200, rng, s.wob * s.size / 1200, EASE(p)))))
        return ''.join(out)
    def frames(s):
        """list of (svg_body) per frame at s.fps; draw-on on ones, hold on twos, optional gap before loop."""
        if s.cyc: return s.cycle_frames()
        D, H = round(s.draw * s.fps), round(s.hold * s.fps); fr = []; f = 0
        for i in range(D): fr.append(s.drawing(f, (i + 1) / D)); f += 1
        v = [s.drawing(100 + j, 1) for j in range(s.boil)]
        for i in range(H): fr.append(v[(i // (1 + s.twos)) % s.boil])
        if s.loop and D: fr += [''] * 3
        return fr
    def cycle_frames(s):
        """one drawing per frame; a held pose is redrawn on twos (odd frames repeat the even one)."""
        base = list(s.items); N = max(p.n for p, _ in s.cyc); fr = []; prev = None
        for i in range(N):
            s.items = list(base); tmp = Scene(size=s.size); [p(tmp, pose=i % p.n, **k) for p, k in s.cyc]; s.items += tmp.items
            fr.append(fr[-1] if i % 2 and s.items == prev else s.drawing(i, 1)); prev = s.items
        s.items = base; return fr
    def svg(s, body, extra='', fit=False):
        bg = '<rect width="%d" height="%d" fill="%s"/>' % (s.size, s.size, s.bg) if s.bg else ''
        return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d"%s>%s%s%s</svg>' % (s.size, s.size, '' if fit else ' width="%d" height="%d"' % (s.size, s.size), extra, bg, body)
    def write(s, outdir):
        os.makedirs(os.path.join(outdir, 'frames'), exist_ok=True); [os.remove(f) for f in glob.glob(os.path.join(outdir, 'frames', 'f*.svg'))]; fr = s.frames(); n = len(fr); T = n / s.fps; defs = {}; uses = []; css = []
        for i, b in enumerate(fr):
            open(os.path.join(outdir, 'frames', 'f%03d.svg' % i), 'w').write(s.svg(b))
            if not b: continue
            key = hash(b)
            if key not in defs: defs[key] = 'd%d' % len(defs); uses.append('<g id="%s">%s</g>' % (defs[key], b))
        # each distinct frame-slot becomes a CSS step-animated <use>
        slots = []
        for i, b in enumerate(fr):
            if b: slots.append('<use href="#%s" class="s" style="animation-name:k%d"/>' % (defs[hash(b)], i)); css.append('@keyframes k%d{0%%{opacity:0}%.3f%%{opacity:1}%.3f%%{opacity:0}100%%{opacity:0}}' % (i, i / n * 100, (i + 1) / n * 100))
        style = '<style>.s{opacity:0;animation-duration:%.3fs;animation-iteration-count:%s;animation-timing-function:step-end}%s</style>' % (T, 'infinite' if s.loop else '1;animation-fill-mode:forwards', ''.join(css))
        open(os.path.join(outdir, 'anim.svg'), 'w').write(s.svg(''.join(slots), style + '<defs>' + ''.join(uses) + '</defs>', fit=True))
        open(os.path.join(outdir, 'final.svg'), 'w').write(s.svg(s.drawing(100, 1)))
        print('frames', n, 'fps', s.fps, 'dur %.2fs' % T, '->', outdir)

# ---------- presets (canvas layout as in the real art: defaults reproduce it; x,y = centre, k = scale, flip = mirror) ----------
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hands.json')))   # centrelines traced from the real hands
def smooth(pts, n=2):
    for _ in range(n):
        q = [pts[0]]
        for a, b in zip(pts, pts[1:]): q += [(.75 * a[0] + .25 * b[0], .75 * a[1] + .25 * b[1]), (.25 * a[0] + .75 * b[0], .25 * a[1] + .75 * b[1])]
        pts = q + [pts[-1]]
    return pts
def _xf(x, y, k, flip): return lambda p: (x + (-1 if flip else 1) * (p[0] - 600) * k, y + (p[1] - 600) * k)
def _lines(sc, name, T, skip=()):
    for i, p in enumerate(H[name]):
        if i not in skip: sc.stroke(smooth([T(q) for q in p], 1))
HOLD = [[594,546,0.0,0,0,0.0],[594,547,0.0,0,0,0.0],[594,547,0.0,-4,-2,-0.6],[593,548,-0.6,-4,-2,-0.6],[596,521,-5.8,27,-12,1.8],[600,498,-11.3,61,-44,-1.9],[604,486,-14.3,72,-50,-6.0],[606,478,-14.6,71,-60,-8.5],[607,477,-15.7,75,-60,-9.8],[607,477,-15.6,75,-60,-9.8],[604,478,-15.9,74,-62,-8.9],[604,478,-15.9,74,-62,-8.9],[616,472,1.2,74,-62,-8.7],[617,466,22.6,76,-62,-8.8],[617,470,37.0,76,-56,-10.0],[617,471,42.9,76,-56,-10.0],[617,472,42.3,77,-62,-8.5],[615,471,41.8,77,-62,-8.5],[616,471,41.4,76,-60,-8.9],[617,473,40.5,76,-60,-8.9],[596,487,41.6,68,-46,-8.4],[527,547,43.2,-34,12,-4.9],[441,603,45.0,-139,60,-3.2],[425,601,48.0,-173,58,-0.8],[423,603,50.4,-182,64,-0.8],[423,603,50.4,-182,64,-0.8],[418,603,50.3,-184,62,-0.8],[413,602,46.0,-184,62,-0.8],[405,602,36.1,-184,60,-1.4],[399,602,29.0,-184,60,-1.4],[397,604,26.6,-182,62,-0.8],[397,605,26.6,-182,62,-0.8],[397,604,26.3,-183,64,0.3],[397,605,26.3,-183,64,0.3],[443,591,20.1,-146,52,-1.6],[505,571,10.9,-82,38,-1.6],[550,559,5.0,-47,30,1.3],[576,551,1.9,-21,14,-1.4],[590,549,0.0,-13,4,-0.0],[594,548,0.0,-9,0,-0.0],[594,548,0.0,-3,2,-1.6],[593,548,0.0,-3,2,-1.6],[595,547,-1.0,-3,2,-0.4],[594,547,-1.0,-3,2,-0.4]]   # per frame (claude.com 9611ad6a): square cx, cy, tilt deg, hand dx, dy, tilt deg
def _rot(p, c, a): a = math.radians(a); x, y = p[0] - c[0], p[1] - c[1]; return (c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a))
def hand_hold(sc, x=600, y=600, k=1.0, flip=False, pose=None):
    """flat hand gripping a square, a circle linked to it (claude.com 'connect' art). pose 0..43: the square lifts, tilts, is carried to the thumb and returns."""
    T = _xf(x, y, k, flip); cx, cy, th, hx, hy, hr = HOLD[pose] if pose is not None else (594, 547, 0, 0, 0, 0); C = (594, 547)
    S = lambda p: T((_rot(p, C, th)[0] + cx - 594, _rot(p, C, th)[1] + cy - 547)); Hd = lambda p: T((_rot(p, (718, 1024), hr)[0] + hx, _rot(p, (718, 1024), hr)[1] + hy))
    sc.fill([S(q) for q in ((704, 440), (483, 444), (490, 652), (699, 647))], 'sand')
    for i, p in enumerate(H['hold']):
        if i == 1: sc.stroke(smooth([T(p[0] if p[0][0] < p[-1][0] else p[-1]), S((482, 445))], 1))
        else: sc.stroke(smooth([(S if i in (2, 3, 4, 6, 8) else T if i == 10 else Hd)(q) for q in p], 1))
hand_hold.n = len(HOLD)
def hand_eye(sc, x=600, y=600, k=1.0, flip=False):
    """OK-sign hand with an eye in the ring."""
    T = _xf(x, y, k, flip); sc.fill(spline([T(q) for q in arc(655, 698, 60, 78, 0, 360, 14)], closed=True), 'sand'); _lines(sc, 'eye', T)
def hand_reach(sc, x=600, y=600, k=1.0, flip=False, dot=True):
    """hand cupping a node, entering from lower left (hero art). Pair with node_web."""
    T = _xf(x, y, k, flip)
    if dot: sc.fill(spline([T((559 + 64 * math.cos(t), 785 + 64 * math.sin(t))) for t in [j * .7 for j in range(9)]], closed=True), 'clay')
    _lines(sc, 'reach', T)
def node_web(sc, x=600, y=600, k=1.0, flip=False, color='clay',
             nodes=((592, 161), (920, 178), (401, 437), (747, 468), (1062, 471), (921, 782)),
             links=((0, 1), (0, 2), (0, 3), (1, 3), (1, 4), (2, 3), (3, 4), (3, 5), (4, 5)), r=64):
    T = _xf(x, y, k, flip)
    for a, b in links: sc.stroke([T(nodes[a]), T(nodes[b])], 22 / sc.ink, color=color)
    for n in nodes: sc.fill(spline([T((n[0] + r * math.cos(t), n[1] + r * math.sin(t))) for t in [j * .7 for j in range(9)]], closed=True), color)
def _at(tab, f): return tab[max(k for k in tab if k <= f)]
ARW = {0: 394, 1: 328, 2: 273, 3: 241, 4: 223, 5: 214, 6: 211, 21: 276, 22: 332, 23: 364, 24: 384, 25: 393, 26: 394}   # left `<` x (right `>` = 1089 - x), 029933bf
WIN = {0: (0, 0), 1: (-32, 27), 2: (-63, 46), 3: (-78, 60), 4: (-89, 69), 5: (-91, 74), 6: (-90, 75), 21: (-59, 50), 22: (-31, 28), 23: (-14, 18), 24: (-3, 9), 25: (-1, 4), 26: (0, 0)}   # frame widens: left/right edge dx
MID = {0: [('/', 540)], 2: [('q', 520)], 3: [('q', 443), ('o', 617)], 4: [('q', 403), ('o', 578)], 5: [('q', 388), ('o', 563), ('_', 716)], 6: [('q', 385), ('o', 559), ('_', 714)], 22: [('o', 559)], 23: [('/', 540)]}
def window_code(sc, x=600, y=600, k=1.0, flip=False, pose=None):
    """browser window with </> (claude.com code art). pose 0..44: `</>` spreads and types `<[]o_>`, holds, folds back."""
    T0 = _xf(x, y, k, False); f = 0 if pose is None else pose if pose < 7 or pose > 20 else 6; f = min(f, 26); dl, dr = _at(WIN, f)
    T = lambda p: T0((p[0] + dl + (dr - dl) * (p[0] - 213) / 773, p[1])); S = lambda *p: sc.stroke([T(q) for q in p])
    sc.fill([T(q) for q in ((222, 389), (982, 391), (974, 931), (213, 921))], 'sand')
    S((222, 389), (222, 270), (228, 266), (257, 262), (326, 263)); S((222, 389), (327, 388)); S((222, 389), (213, 577), (213, 921), (217, 935), (966, 943), (971, 941), (974, 931), (986, 600), (982, 391))
    S((327, 388), (326, 263)); S((327, 388), (982, 391)); S((982, 391), (985, 269), (978, 252), (964, 247), (326, 263))
    L = _at(ARW, f); R = 1089 - L; arrow = lambda x0, pts: sc.stroke([T0((x0 + a, 575 + b)) for a, b in pts])
    arrow(L, ((86, 11), (25, 62), (16, 78), (24, 88), (95, 125))); arrow(R, ((22, 11), (83, 62), (92, 78), (84, 88), (13, 125)))
    for g, x0 in _at(MID, f):
        if g == '/': sc.stroke([T0((x0 + 98, 552)), T0((x0 + 12, 755))])
        elif g == 'q': sc.stroke(smooth([T0(q) for q in rect(x0 + 11, 599, 89, 89, 12) + rect(x0 + 11, 599, 89, 89, 12)[:1]], 1))
        elif g == 'o': sc.stroke(smooth([T0(q) for q in circle(x0 + 53, 643, 42)], 1))
        else: sc.stroke([T0((x0 + 11, 682)), T0((x0 + 91, 682))])
window_code.n = 45
def gear(sc, x=600, y=600, k=1.0, flip=False, r=240, teeth=9, fill=None, hub=.32, rot=0):
    """gear: rounded trapezoid teeth, hub ring. r = tooth-tip radius at k=1."""
    pts = []
    for i in range(teeth):
        a = 2 * math.pi * i / teeth + rot; P = 2 * math.pi / teeth
        for rr, da in ((.73, -.37), (1, -.26), (1, .26), (.73, .37), (.73, .5)): pts.append((x + r * k * rr * math.cos(a + P * da), y + r * k * rr * math.sin(a + P * da)))
    pts = smooth(pts + pts[:1], 1)
    if fill: sc.fill(pts, fill); sc.fill(circle(x, y, r * hub * k), 'bg')
    sc.stroke(pts); sc.stroke(circle(x, y, r * hub * k))
def gears(sc, x=600, y=600, k=1.0, flip=False, pose=None):
    """big gear + small sand gear meshing at its upper right (claude.com 'settings' art). pose 0..29: both turn 6 deg/frame (8 teeth each, 180 deg = 4 pitches so it loops), small one counter-rotating."""
    T = _xf(x, y, k, flip); d = 0 if pose is None else math.radians(6 * (pose - 15))
    gear(sc, *T((391, 694)), k=k, r=366, teeth=8, rot=-1.4 + d); gear(sc, *T((905, 386)), k=k, r=240, teeth=8, fill='sand', rot=-1.57 - d)
gears.n = 30
def cloud(sc, x=600, y=600, k=1.0, flip=False):
    sc.stroke(spline([(x - 260 * k, y + 60 * k), (x - 300 * k, y - 20 * k), (x - 190 * k, y - 60 * k), (x - 130 * k, y - 150 * k), (x - 20 * k, y - 160 * k), (x + 40 * k, y - 90 * k), (x + 130 * k, y - 120 * k), (x + 210 * k, y - 50 * k), (x + 190 * k, y + 20 * k), (x + 270 * k, y + 60 * k), (x + 200 * k, y + 110 * k), (x - 200 * k, y + 110 * k), (x - 260 * k, y + 60 * k)]))
PRESETS = dict(hand_hold=hand_hold, hand_eye=hand_eye, hand_reach=hand_reach, node_web=node_web, window_code=window_code, gear=gear, gears=gears, cloud=cloud)

def from_spec(spec):
    sc = Scene(**{k: v for k, v in spec.items() if k != 'items'})
    for it in spec['items']:
        t = it['t']
        if t == 'stroke': sc.stroke(it['d'] if isinstance(it['d'], str) else [tuple(p) for p in it['d']], it.get('w', 1.0), it.get('at'), it.get('c', 'ink'))
        elif t == 'fill': sc.fill(it['d'] if isinstance(it['d'], str) else [tuple(p) for p in it['d']], it.get('c', 'sand'), it.get('dx', 0), it.get('dy', 0), it.get('scale', 1.0), it.get('at'))
        elif t == 'preset':
            kw = {k: v for k, v in it.items() if k not in ('t', 'name', 'cycle')}
            sc.cycle(PRESETS[it['name']], **kw) if it.get('cycle') else PRESETS[it['name']](sc, **kw)
    return sc
if __name__ == '__main__':
    from_spec(json.load(open(sys.argv[1]))).write(sys.argv[2])
