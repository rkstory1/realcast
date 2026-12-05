"""build.py: How Stitches Really Work, the macro version (realcast example 4). One set, seven shots: a tanned forearm
against the sky, a needle sewing a running stitch that closes the cut, then swelling, the yellow layer, collagen
bridges, red-orange new tissue, the thread coming out and a thin scar. Every action on a spoken word."""
import bpy, os, sys
sys.path.insert(0, os.environ.get('REALCAST_ENGINE', os.path.expanduser('~/.claude/skills/realcast/blender')))
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import rc, macro as mc

S = rc.Story('timeline.json'); F = S.f
mc.daylight(S)
arm = mc.Limb(S, tone='tan')                                        # the cut is open from the first frame
st = mc.RunningStitch(arm)
st.sew('1:needle', '2:heal')                                        # sewn from the top down; the cut closes behind it
arm.swell('3:red', '3:swollen+0.6')                                 # the edges puff up pink
arm.colour('yellow', '3:protect', '3:wound', 1.0)                   # the bright layer in the gap
fib = mc.bridges(arm, '4:fibers', '4:gap')                          # collagen bridges across the gap
new = mc.tissue(arm, '5:vessels', '5:fills')                        # red-orange new tissue
arm.unswell('6:week', '6:thread')
arm.colour('pink', '6:week', '6:thread', 0.0); arm.colour('yellow', '6:week', '6:thread', 0.0)
st.remove('6:thread', '6:out+0.6')                                  # the thread slides out
mc.shrink(fib + new, '6:thin', '6:skin', S)                         # it settles into a thin scar
arm.colour('red', '6:thin', '6:skin', 0.6)

WIDE, LW = (0.004, -0.075, 0.175), (0.0, 0.004, -0.01)
TOP, LT = (0.002, -0.045, 0.085), (0.0, 0.0, 0.0)
LOW, LL = (0.034, -0.058, 0.026), (0.0, 0.004, 0.0)
plan = [
    (0, [(0, WIDE, LW), ('2:but', (0.003, -0.062, 0.15), LW)], {'lens': 40, 'fstop': 11, 'clip': 0.002}),
    ('2:they', [('2:they', TOP, LT), ('3:first', (0.002, -0.040, 0.075), LT)], {'lens': 40, 'fstop': 11, 'clip': 0.002}),
    ('3:first', [('3:first', LOW, LL), ('4:start', (0.030, -0.050, 0.022), LL)], {'lens': 45, 'fstop': 11, 'clip': 0.002}),
    ('4:start', [('4:start', (0.001, -0.030, 0.058), LT), ('5:start', (0.001, -0.026, 0.050), LT)], {'lens': 40, 'fstop': 11, 'clip': 0.002}),
    ('5:start', [('5:start', (-0.032, -0.055, 0.026), LL), ('6:start', (-0.028, -0.046, 0.022), LL)], {'lens': 45, 'fstop': 11, 'clip': 0.002}),
    ('6:start', [('6:start', TOP, LT), ('6:scar', (0.002, -0.052, 0.10), LT)], {'lens': 40, 'fstop': 11, 'clip': 0.002}),
    ('6:scar', [('6:scar', (0.004, -0.07, 0.16), LW), (S.end, (0.005, -0.09, 0.21), LW)], {'lens': 40, 'fstop': 11, 'clip': 0.002}),
]
rc.shots(S, plan, drift=0.0005)
rc.save('scene.blend')
