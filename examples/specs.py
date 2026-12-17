"""Builds the README examples: python3 examples/specs.py  (writes examples/gifs/*.gif)."""
import os, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'scripts'))
from claude_anim import Scene, PRESETS
def build(name, make):
    out = tempfile.mkdtemp(); make().write(out); subprocess.run([os.path.join(here, 'make_gif.sh'), out, name], check=True)
build('gears', lambda: Scene(seed=2).cycle(PRESETS['gears']))
build('hand_hold', lambda: Scene(seed=2).cycle(PRESETS['hand_hold']))
build('window_code', lambda: Scene(seed=2).cycle(PRESETS['window_code']))
build('node_web', lambda: Scene(seed=4).add(PRESETS['node_web']).add(PRESETS['hand_reach']))
sys.argv = ['x', tempfile.mkdtemp()]; exec(open(os.path.join(here, 'idea_bulb.py')).read().replace("sc.write(sys.argv[1])", "sc.write(sys.argv[1])"))
subprocess.run([os.path.join(here, 'make_gif.sh'), sys.argv[1], 'idea_bulb'], check=True)
