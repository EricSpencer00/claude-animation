import sys, math
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', 'scripts'))
from claude_anim import *
def bulb(sc, x=600, y=600, k=1.0, flip=False, pose=None):
    cx, cy, r = x, y - 130 * k, 235 * k
    top = arc(cx, cy, r, r, 125, 415, 40)
    R = lambda p: p
    neck_r = [(cx + 135 * k, cy + 192 * k), (cx + 100 * k, cy + 270 * k), (cx + 92 * k, cy + 330 * k)]
    neck_l = [(cx - 135 * k, cy + 192 * k), (cx - 100 * k, cy + 270 * k), (cx - 92 * k, cy + 330 * k)]
    body = top[:-1] + spline([top[-1]] + neck_r, step=5)[1:] + [(cx - 92 * k, cy + 330 * k)] + spline(neck_l[::-1] + [top[0]], step=5)[1:]
    sc.fill(body, 'sand')
    sc.fill(circle(cx, cy + 10 * k, 82 * k), 'clay', dx=6, dy=6)
    sc.stroke(spline([top[-1]] + neck_r, step=5)); sc.stroke(top); sc.stroke(spline([top[0]] + neck_l, step=5))
    for dy, hw in ((330, 92), (385, 100), (440, 92)):
        sc.stroke([(cx - hw * k, cy + dy * k), (cx + hw * k, cy + (dy + 6) * k)])
    sc.stroke(spline([(cx - 92 * k, cy + 330 * k), (cx - 80 * k, cy + 490 * k), (cx, cy + 520 * k), (cx + 80 * k, cy + 490 * k), (cx + 92 * k, cy + 336 * k)]), 1.0)
    sc.stroke([(cx - 52 * k, cy + 330 * k), (cx - 52 * k, cy + 60 * k)], 0.75); sc.stroke([(cx + 52 * k, cy + 330 * k), (cx + 52 * k, cy + 60 * k)], 0.75)
    sc.stroke(spline([(cx - 52 * k, cy + 60 * k), (cx - 34 * k, cy - 34 * k), (cx - 10 * k, cy + 40 * k), (cx + 12 * k, cy - 34 * k), (cx + 34 * k, cy + 40 * k), (cx + 52 * k, cy + 60 * k)]), 0.75)
    angs = [-195, -160, -125, -90, -55, -20, 15]
    for i, a in enumerate(angs):
        t = 1.0 if pose is None else min(1, max(0, (pose - (2 + 2 * i)) / 2.0)) * (1 if pose < 20 else 0)
        if t <= 0: continue
        c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); r0, r1 = r + 55 * k, r + (55 + 95 * t) * k
        sc.stroke([(cx + r0 * c, cy + r0 * s_), (cx + r1 * c, cy + r1 * s_)], 0.9)
bulb.n = 24
sc = Scene(seed=5).cycle(bulb, x=600, y=640, k=1.0)
sc.write(sys.argv[1])
