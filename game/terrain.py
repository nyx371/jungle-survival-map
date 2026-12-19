"""Makes the map's terrain with stardraft-cli: a camp in the middle, four biomes in the corners, jungle and cliffs between them."""
import json, math, os, random, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.environ.get("STARDRAFT_CLI") or os.path.expanduser("~/devel/scedit/build/Release/stardraft-cli.exe")
TILES = 192
SIZE = TILES * 32
R = random.Random(11)

MID = SIZE // 2
CAMP = (MID, MID)
# The four biomes, with the warp gate of each in its middle.
BIOMES = {"temple": (960, 960), "cinder": (5184, 960), "mire": (960, 5184), "crater": (5184, 5184)}
# The crossroads at the middle of each side.
CROSS = {"n": (MID, 900), "w": (900, MID), "e": (5244, MID), "s": (MID, 5244)}


def cli(*args, inp=None):
    r = subprocess.run([CLI, *args], capture_output=True, text=True, encoding="utf-8", input=inp)
    try:
        d = json.loads(r.stdout)
    except ValueError:
        raise SystemExit("stardraft-cli %s: %s %s" % (args[0], r.stdout[-500:], r.stderr[-500:]))
    if not d.get("ok"):
        raise SystemExit("stardraft-cli %s: %s" % (args[0], json.dumps(d)[:1500]))
    return d


def snap(x, y):
    return [max(64, min(SIZE - 64, round(x / 64) * 64)), max(64, min(SIZE - 64, round(y / 32) * 32))]


def stroke(terrain, pts, size, shape="circle", wobble=0):
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) // 160))
        for i in range(n):
            t = i / n
            w = wobble if 0 < i else 0
            out.append(snap(x0 + (x1 - x0) * t + R.uniform(-w, w), y0 + (y1 - y0) * t + R.uniform(-w, w)))
    out.append(snap(*pts[-1]))
    return {"op": "paint_terrain", "terrain": terrain, "points": out, "brush": {"shape": shape, "size": size}}


def blob(terrain, x, y, r, n=7, size=3):
    """An uneven round area."""
    ops = []
    for i in range(n):
        a = 2 * math.pi * i / n + R.uniform(-.3, .3)
        d = r * R.uniform(.35, .8)
        ops.append(stroke(terrain, [(x, y), (x + math.cos(a) * d, y + math.sin(a) * d * .85)], size))
    return ops


def arc(terrain, c, r, a0, a1, size, wobble=0, squash=.8):
    n = max(2, int(abs(a1 - a0) / 12))
    pts = [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), c[1] + r * squash * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    return stroke(terrain, pts, size, wobble=wobble)


def water():
    o = []
    # Two rivers that cut the diagonals; the paths bridge them.
    o.append(stroke("Water", [(2080, 60), (2000, 620), (2180, 1200), (1900, 1700), (1300, 1980), (640, 1900), (60, 2100)], 3, wobble=60))
    o.append(stroke("Water", [(6080, 4060), (5500, 4180), (4900, 4060), (4420, 4380), (4180, 4900), (4260, 5500), (4120, 6080)], 3, wobble=60))
    # The key blocks of StarDraft keep a helper unit at 128, 128. On open ground it lands and then takes no commands, so there is water.
    o.append(stroke("Water", [(64, 64), (260, 64), (260, 200), (64, 260), (128, 128)], 3))
    # The mire: pools.
    x, y = BIOMES["mire"]
    for dx, dy, r in ((-560, -420, 190), (520, -420, 210), (-560, 420, 210), (470, 480, 170), (-60, -640, 150), (40, 640, 130)):
        o += blob("Water", x + dx, y + dy, r, 6, 2)
    return o


TRAILS = []             # points of the ways between the places: doodads stay off them


def trail(pts, wobble):
    op = stroke("Dirt", pts, 2, wobble=wobble)
    TRAILS.extend(op["points"])
    return op


def ground():
    o = []
    o += blob("Dirt", *CAMP, 560, 12, 4)
    o += blob("Dirt", *CAMP, 300, 8, 4)
    for c in CROSS.values():
        o += blob("Dirt", *c, 300, 7, 3)
    for c in BIOMES.values():
        o += blob("Dirt", *c, 640, 12, 3)
    ring = [("n", "temple"), ("temple", "w"), ("w", "mire"), ("mire", "s"), ("s", "crater"), ("crater", "e"), ("e", "cinder"), ("cinder", "n")]
    at = dict(CROSS, **BIOMES)
    for c in CROSS.values():
        o.append(trail([CAMP, c], 70))
    for a, b in ring:
        (x0, y0), (x1, y1) = at[a], at[b]
        bend = ((x0 + x1) / 2 + R.uniform(-160, 160), (y0 + y1) / 2 + R.uniform(-160, 160))
        o.append(trail([at[a], bend, at[b]], 60))
    # A diagonal trail to each biome: the fast and narrow way.
    for c in BIOMES.values():
        o.append(trail([CAMP, ((CAMP[0] * 2 + c[0] * 3) / 5, (CAMP[1] * 2 + c[1] * 3) / 5 + R.uniform(-120, 120)), c], 40))
    x, y = BIOMES["temple"]
    o += blob("Ruins", x, y, 560, 12, 3)
    for dx, dy in ((-380, -300), (380, -300), (-380, 300), (380, 300)):
        o += blob("Temple", x + dx, y + dy, 90, 4, 1)
    x, y = BIOMES["cinder"]
    o += blob("Rocky Ground", x, y, 640, 14, 4)
    o += blob("Dirt", x, y, 160, 5, 2)
    x, y = BIOMES["mire"]
    o += blob("Mud", x, y, 420, 12, 3)
    x, y = BIOMES["crater"]
    o += blob("Dirt", x, y, 600, 14, 4)
    o += blob("Rocky Ground", x, y, 240, 8, 3)
    for c, t in (("n", "Ruins"), ("w", "Mud"), ("e", "Rocky Ground"), ("s", "Mud")):
        o += blob(t, *CROSS[c], 200, 6, 2)
    return o


# High ground between the paths: x, y, half length, angle (degrees), width.
CLIFFS = [(1500, 1480, 200, 130, 2), (2560, 420, 240, 10, 3), (3700, 360, 280, 170, 2), (3720, 1500, 300, 70, 2), (2500, 1560, 220, 100, 2),
          (4450, 1650, 240, 40, 2), (5800, 1700, 240, 60, 2), (330, 1500, 200, 160, 2), (1560, 2560, 280, 150, 2), (1640, 3620, 260, 30, 2),
          (330, 3620, 220, 10, 2), (330, 2560, 200, 100, 2), (4580, 2540, 260, 20, 2), (4560, 3660, 240, 165, 2), (5800, 2560, 240, 100, 2),
          (5800, 3560, 220, 20, 2), (1700, 4420, 240, 45, 2), (330, 4420, 200, 120, 2), (2420, 5780, 260, 165, 2), (2540, 4560, 260, 100, 2),
          (3640, 4620, 240, 70, 2), (3640, 5780, 240, 10, 2), (2200, 5200, 180, 80, 2), (4400, 420, 180, 100, 2),
          (5880, 300, 180, 150, 2), (300, 5860, 180, 30, 2), (5860, 5860, 200, 150, 2)]


def cliffs():
    o = []
    for x, y, half, deg, s in CLIFFS:
        a = math.radians(deg)
        dx, dy = math.cos(a) * half, math.sin(a) * half * .75
        bend = R.uniform(-80, 80)
        pts = [(x - dx, y - dy), (x - dy * bend / 200, y + dx * bend / 200), (x + dx, y + dy)]
        o.append(stroke("High Dirt", pts, s))
        o.append(stroke("High Jungle", [(x - dx * .6, y - dy * .6), (x + dx * .5, y + dy * .5)], 1))
    # The camp's bluffs: cover at its corners, open at the eight ways in.
    for a in (22, 68, 112, 158, 202, 248, 292, 338):
        o.append(arc("High Dirt", CAMP, 900, a - 7, a + 7, 1))
    # The crater's rim, with gaps.
    for a in (0, 60, 120, 180, 240, 300):
        o.append(arc("High Dirt", BIOMES["crater"], 800, a + 8, a + 34, 1))
    return o


def spots(keep):
    """Small patches so that no area is one flat color."""
    o = []
    for _ in range(230):
        x, y = R.uniform(150, SIZE - 150), R.uniform(150, SIZE - 150)
        if math.hypot(x, y) < 600 or math.hypot(x - CAMP[0], y - CAMP[1]) < 1000 or min(math.hypot(x - cx, y - cy) for cx, cy, *_ in CLIFFS) < 470:
            continue
        if min(math.hypot(x - bx, y - by) for bx, by in BIOMES.values()) < 900:
            continue
        t = R.choice(["Raised Jungle", "Raised Jungle", "Rocky Ground", "Mud", "Jungle", "Dirt"])
        o.append({"op": "paint_terrain", "terrain": t, "points": [snap(x, y)], "brush": {"shape": "circle", "size": R.choice([1, 2, 2])}})
    return o


# No doodad covers the camp and the gates.
CLEAR = [[CAMP[0] - 520, CAMP[1] - 440, CAMP[0] + 520, CAMP[1] + 440]] + [[x - 200, y - 170, x + 200, y + 170] for x, y in BIOMES.values()]


def make(out):
    if os.path.exists(out):
        os.remove(out)
    cli("new", out, "--size", "%d,%d" % (TILES, TILES), "--tileset", "jungle", "--terrain", "Jungle")
    cli("open", out, "--reopen")
    for label, group in (("water", water()), ("ground", ground()), ("cliffs", cliffs()), ("spots", spots(None))):
        cli("apply", out, "-", "--label", label, inp=json.dumps({"ops": group}))
    clear = CLEAR + [[x - 96, y - 80, x + 96, y + 80] for x, y in TRAILS]
    # More doodads than this leave the game no room for new sprites: deaths, blood and hits stop showing.
    for i, level in enumerate((2, 2)):
        cli("apply", out, "-", "--label", "doodads", inp=json.dumps({"ops": [{"op": "decorate", "level": level, "seed": 21 + i, "keep_clear": clear}]}))
    cli("save", out, "--anyway")            # until here the changes are only in the open document


if __name__ == "__main__":
    make(sys.argv[1])
    cli("render", sys.argv[1], "-o", sys.argv[1][:-4] + ".png", "--size", "1200,1200")
