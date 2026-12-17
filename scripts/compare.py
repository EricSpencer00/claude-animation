#!/usr/bin/env python3
"""compare.py OURDIR REFDIR SHEET.png [N=8] : two rows (ours / real) of N frames sampled over the same fraction of the loop.
OURDIR/frames/f###.svg from claude_anim.py; REFDIR/f###.svg from lottie2svg.py. Needs rsvg-convert + ImageMagick."""
import sys, os, glob, subprocess, tempfile
def frames(d): return sorted(glob.glob(os.path.join(d, 'frames', 'f*.svg')) or glob.glob(os.path.join(d, 'f*.svg')))
N = int(sys.argv[4]) if len(sys.argv) > 4 else 8; tmp = tempfile.mkdtemp(); rows = []
for r, d in enumerate(sys.argv[1:3]):
    fs = frames(d); pngs = []
    for i in range(N):
        f = fs[min(len(fs) - 1, round(i * (len(fs) - 1) / (N - 1)))]; o = '%s/%d_%d.png' % (tmp, r, i)
        subprocess.run(['rsvg-convert', '-w', '300', '-b', '#FAF9F5', f, '-o', o], check=True); pngs.append(o)
    subprocess.run(['magick'] + pngs + ['+append', '%s/row%d.png' % (tmp, r)], check=True); rows.append('%s/row%d.png' % (tmp, r))
subprocess.run(['magick'] + rows + ['-append', sys.argv[3]], check=True); print(sys.argv[3])
