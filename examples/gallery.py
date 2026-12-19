"""More README examples, one custom subject each: python3 examples/gallery.py  (writes examples/gifs/*.gif; needs rsvg-convert, ffmpeg)."""
import sys, os, math, subprocess, tempfile
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'scripts'))
from claude_anim import *
ease = lambda t: t * t * (3 - 2 * t)
lerp = lambda a, b, t: a + (b - a) * t

def arrow(sc, p0, p1, head=46, w=1.0):
    sc.stroke([p0, p1], w)
    a = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    for s in (-1, 1):
        sc.stroke([p1, (p1[0] - head * math.cos(a + s * 0.5), p1[1] - head * math.sin(a + s * 0.5))], w)

# 1. TLA+ state machine: a token hops Idle -> Heating -> Done
def state_machine(sc, x=600, y=600, k=1.0, flip=False, pose=0):
    N = [(320, 780), (880, 780), (600, 330)]
    R = 105
    leg, f = divmod(pose, 12)
    a, b = N[leg], N[(leg + 1) % 3]
    for i in range(3):
        p, q = N[i], N[(i + 1) % 3]
        d = math.dist(p, q); ux, uy = (q[0] - p[0]) / d, (q[1] - p[1]) / d
        arrow(sc, (p[0] + ux * (R + 20), p[1] + uy * (R + 20)), (q[0] - ux * (R + 28), q[1] - uy * (R + 28)))
    for i, c in enumerate(N):
        hold = f < 4 and i == leg
        sc.fill(circle(*c, R), 'clay' if hold else 'sand', dx=8, dy=6)
        sc.stroke(circle(*c, R))
    if f >= 4:
        t = ease((f - 4) / 8)
        tx, ty = lerp(a[0], b[0], t), lerp(a[1], b[1], t)
        sc.fill(circle(tx, ty, 40), 'clay'); sc.stroke(circle(tx, ty, 40), 0.8)
state_machine.n = 36

# 2. verified shield: checkmark draws in, sparks pop, check erases
def shield(sc, x=600, y=600, k=1.0, flip=False, pose=0):
    body = spline([(600, 190), (900, 290), (900, 560), (860, 720), (600, 960), (340, 720), (300, 560), (300, 290), (600, 190)], step=6)
    sc.fill(body, 'sand', dx=10, dy=8)
    sc.stroke(body)
    chk = [(430, 580), (545, 700), (790, 430)]
    pts = resample(chk, 6)
    t = pose / 36
    p = ease(min(1, max(0, (t - 0.1) / 0.3))) - ease(min(1, max(0, (t - 0.82) / 0.16)))
    if p > 0.02:
        n = max(2, int(len(pts) * p))
        if p < 0.999 and t < 0.8: pts = pts[:n]
        elif t >= 0.8: pts = pts[len(pts) - n:]
        sc.stroke(pts, 1.5, color='clay')
    s = min(1, max(0, (t - 0.4) / 0.12)) * (1 - min(1, max(0, (t - 0.65) / 0.15)))
    if s > 0:
        for ang in (-150, -110, -70, -30):
            c, sn = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            sc.stroke([(790 + 70 * c, 430 + 70 * sn), (790 + (70 + 60 * s) * c, 430 + (70 + 60 * s) * sn)], 0.8)
shield.n = 36

# 3. tiny CNN: a pulse runs through the layers
def cnn(sc, x=600, y=600, k=1.0, flip=False, pose=0):
    cols = [3, 5, 5, 2]
    xs = [230, 470, 710, 950]
    pos = []
    for ci, n in enumerate(cols):
        gap = 130 if n > 2 else 200
        ys = [600 + (j - (n - 1) / 2) * gap for j in range(n)]
        pos.append([(xs[ci], yy) for yy in ys])
    for ci in range(3):
        for i, p in enumerate(pos[ci]):
            for j, q in enumerate(pos[ci + 1]):
                if abs(i / max(1, len(pos[ci]) - 1) - j / max(1, len(pos[ci + 1]) - 1)) < 0.6:
                    sc.stroke([(p[0] + 44, p[1]), (q[0] - 44, q[1])], 0.38)
    act = (pose // 8) % 4
    for ci, col in enumerate(pos):
        for p in col:
            sc.fill(circle(*p, 44), 'clay' if ci == act else 'sand', dx=5, dy=5)
            sc.stroke(circle(*p, 44), 0.8)
cnn.n = 32

# 4. low-poly planet with an orbiting moon
def planet(sc, x=600, y=600, k=1.0, flip=False, pose=0):
    t = pose / 36
    cx, cy, R = 600, 600, 245
    ang = 2 * math.pi * t
    mx = cx + 430 * math.cos(ang)
    my = cy + 130 * math.sin(ang) - 0.25 * (mx - cx)
    behind = math.sin(ang) < 0
    def moon():
        sc.fill(circle(mx, my, 62), 'clay', dx=5, dy=4); sc.stroke(circle(mx, my, 62), 0.8)
    if behind: moon()
    sc.fill(circle(cx, cy, R), 'sand', dx=8, dy=8)
    sc.stroke(circle(cx, cy, R))
    P = [(cx + R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a))) for a in (200, 270, 340, 50, 120)]
    I = [(cx - 40, cy - 30), (cx + 70, cy + 40)]
    for a_, b_ in ((P[0], I[0]), (P[1], I[0]), (P[2], I[1]), (P[3], I[1]), (P[4], I[0]), (I[0], I[1]), (P[1], I[1]), (P[4], I[1])):
        sc.stroke([a_, b_], 0.7)
    sc.fill([P[1], P[2], I[1], I[0]], 'clay', dx=0, dy=0)
    if not behind: moon()
planet.n = 36

# 5. terrain with a bobbing sun and drifting cloud
def terrain(sc, x=600, y=600, k=1.0, flip=False, pose=0):
    t = pose / 36
    sy = 640 - 110 * (0.5 - 0.5 * math.cos(2 * math.pi * t))
    sc.fill(circle(720, sy, 120), 'clay')
    m1 = [(170, 860), (380, 520), (470, 640), (600, 440), (790, 700), (860, 600), (1030, 860)]
    sc.fill(m1 + [(170, 860)], 'sand', dx=8, dy=6)
    sc.stroke(m1, 1.0)
    sc.stroke([(110, 860), (1090, 860)], 1.0)
    sc.stroke([(600, 440), (545, 530), (600, 560), (650, 520)], 0.7)
    cx = 600 + 130 * math.sin(2 * math.pi * t)
    cloud(sc, x=cx, y=290, k=0.55)
terrain.n = 36

# 6. audio bars
def wave(sc, x=600, y=600, k=1.0, flip=False, pose=0):
    t = pose / 24
    for i in range(9):
        h = 90 + 330 * (0.5 + 0.5 * math.sin(2 * math.pi * t + i * 0.75))
        cx = 200 + i * 100
        r = rect(cx - 32, 600 - h / 2, 64, h, 18)
        sc.fill(r, 'clay' if i % 2 == 0 else 'sand', dx=8, dy=6)
        sc.stroke(r)
wave.n = 24

# 9. glucose trace with a moving reading
def cgm(sc, x=600, y=600, k=1.0, flip=False, pose=0):
    t = pose / 36
    sc.fill(rect(140, 520, 920, 190, 10), 'sage', dx=0, dy=0)
    sc.stroke([(140, 520), (1060, 520)], 0.4); sc.stroke([(140, 710), (1060, 710)], 0.4)
    curve = spline([(170, 640), (300, 560), (420, 470), (520, 380), (630, 440), (730, 620), (830, 700), (930, 630), (1030, 580)], step=5)
    sc.stroke(curve, 1.1)
    u = 0.5 - 0.5 * math.cos(2 * math.pi * t)
    L = length(curve); acc = 0; pt = curve[-1]
    for a_, b_ in zip(curve, curve[1:]):
        d = math.dist(a_, b_)
        if acc + d >= u * L:
            f = (u * L - acc) / d if d else 0
            pt = (lerp(a_[0], b_[0], f), lerp(a_[1], b_[1], f)); break
        acc += d
    sc.fill(circle(*pt, 40), 'clay'); sc.stroke(circle(*pt, 40), 0.8)
    sc.stroke([(pt[0], pt[1] + 62), (pt[0], 820)], 0.5)
cgm.n = 36

# 10. connect-4 board, a disc drops in
def connect4(sc, x=600, y=600, k=1.0, flip=False, pose=0):
    xs = [320 + 140 * c for c in range(5)]
    ys = [480 + 140 * r for r in range(4)]
    board = rect(230, 390, 740, 590, 30)
    filled = {(0, 3): 'sand', (1, 3): 'clay', (3, 3): 'clay', (4, 3): 'sand', (1, 2): 'sand', (3, 2): 'sand'}
    sc.fill(board, 'sand', dx=8, dy=8)
    for r in range(4):
        for c in range(5):
            if (c, r) not in filled: sc.fill(circle(xs[c], ys[r], 54), 'bg')
    for (c, r), col in filled.items():
        sc.fill(circle(xs[c], ys[r], 54), col, dx=3, dy=3)
    sc.stroke(board)
    for r in range(4):
        for c in range(5):
            sc.stroke(circle(xs[c], ys[r], 54), 0.6)
    f = pose
    if f < 12: t = (f / 11) ** 2
    elif f < 20: t = 1
    else: t = 1 - ease((f - 20) / 11)
    dy = lerp(210, ys[3], t)
    sc.fill(circle(xs[2], dy, 54), 'clay'); sc.stroke(circle(xs[2], dy, 54), 0.9)
connect4.n = 32

SPECS = [('state_machine', state_machine), ('verified_shield', shield), ('tiny_cnn', cnn), ('low_poly_planet', planet),
         ('terrain', terrain), ('audio_bars', wave), ('glucose_trace', cgm), ('connect_four', connect4)]
if __name__ == '__main__':
    for i, (name, fn) in enumerate(SPECS):
        out = tempfile.mkdtemp(); Scene(seed=i + 3, bg='').cycle(fn).write(out)
        subprocess.run([os.path.join(here, 'make_gif.sh'), out, name], check=True)
