"""Checks each part of the map in the game test tool (GAME_TEST_TOOL).

    python test_game.py <map built with --test> [name ...]
"""
import json, math, os, struct, sys, traceback
from concurrent.futures import ThreadPoolExecutor
from harness import *
import cycle, parts, rules

TESTS = []
MAP = sys.argv[1]
W = json.load(open(os.path.join(os.path.dirname(MAP), "..", "world.json")))
CAMP = W["camp"]


def test(f):
    TESTS.append(f)
    return f


def eq(a, b, what):
    assert a == b, "%s: %s, not %s" % (what, a, b)


def ok(c, what):
    assert c, what


class Play(Game):
    def __init__(self, weapon=1, seed=1, lessons=False):
        super().__init__(MAP, seed)
        self.begin(weapon)
        if not lessons:                 # everything is open
            self.poke("quest", len(cycle.QUESTS))
            self.step(8)

    def purse(self, m=None, e=None):
        if m is not None:
            self("set_player", slot=0, minerals=m, gas=e)
        r = next(q for q in self("players")["players"] if q.get("slot", q.get("player")) == 0)
        return r["minerals"], r["gas"]

    def of(self, player, type_):
        return [u for u in self.units(player) if u["type"] == type_]

    def put(self, type_, dx, dy=0, player=6):
        h = self.hero()
        old = {u["id"] for u in self.units(player)}
        # Where a cliff is in the way, the first free place around the hero.
        for x, y in [(dx, dy), (-dx, dy), (dx, -dy), (-dx, -dy), (dy, dx), (dy, -dx), (0, 120), (0, -120), (120, 0), (-120, 0)]:
            r = self.spawn(unit=type_, player=player, x=h["x"] + x, y=h["y"] + y)
            if r.get("ids"):
                return [u for u in self.units(player) if u["id"] not in old][0]
        ok(False, "spawn %d: %s" % (type_, r))

    def jump_near(self, x, y, r=110):
        """The hero to a free place about r from x, y."""
        for dx, dy in [(0, r), (0, -r), (r, 0), (-r, 0), (r, r), (-r, r), (r, -r), (-r, -r)]:
            self.jump(x + dx, y + dy)
            h = self.hero()
            if abs(h["x"] - x - dx) + abs(h["y"] - y - dy) < 60:
                return
        ok(False, "no free place at %d, %d" % (x, y))

    def unit(self, id_):
        return next((u for u in self.units() if u["id"] == id_), None)

    def clear(self):
        for p in (6, 7):
            for u in self.units(p):
                if u["type"] != NEST["u"]:
                    self("remove", id=u["id"])

    def still(self, n, health=True):
        """Steps with a hero that nothing can kill."""
        for _ in range(n // 10):
            self.step(10)
            if health:
                self.command(2)


@test
def first_weapon():
    for k, w in enumerate(START_WEAPONS, 1):
        g = Play(k)
        eq(g.state("started", "menu", "c"), {"started": 1, "menu": 0, "c": w}, "start with " + WEAPONS[w]["name"])
        eq(g.hero()["hp"], HERO_HP, "hit points")
        eq(g.get("nestN"), 5, "nests")
        eq(len(g.of(5, BEACON)), 1, "the Beacon")
        eq(g.of(5, BEACON)[0]["hp"], BEACON_HP, "the Beacon's hit points")
        g.close()


def alone(g):
    """Takes the enemies away."""
    for u in g.units(6) + g.units(7):
        if u["type"] != NEST["u"]:
            g("remove", id=u["id"])


@test
def mining():
    """A right-click on each kind of node: the hero walks to it and works, and minerals come as the table says."""
    rates = []
    for kind, r in enumerate(ROCKS):
        g = Play()
        i = next(i for i, q in enumerate(W["rocks"]) if q["kind"] == kind)
        m = g.purse()[0]
        g.jump_near(W["rocks"][i]["x"], W["rocks"][i]["y"], 90)
        g.step(4)
        ok(g.mine(i), "the %s is there" % r["name"])
        hp, at = g.hero()["hp"], None
        for n in range(60 + r["every"] * 3):
            g.step(1)
            alone(g)
            if at is None and g.get("rk") == i:
                at = n
                g.aim(W["rocks"][i]["x"], W["rocks"][i]["y"]); g.shot(os.path.join(os.path.dirname(MAP), "node%d.png" % kind))
        ok(at is not None, "the hero works at the " + r["name"])
        n = r["amount"] - g.get("rA[%d]" % i)
        ok(2 <= n <= 4, "%s: %d times" % (r["name"], n))
        ok(g.purse()[0] - m >= n * r["n"], "minerals from the " + r["name"])
        eq(g.get("rk"), i, "still at work")
        if kind == len(ROCKS) - 1:
            ok(g.hero()["hp"] < hp, "the magma burns")
        rates.append(r["n"] * 24 / r["every"])
        g.close()
    ok(rates == sorted(rates), "the richer, the more: %s" % rates)


@test
def a_click_between_the_leaves():
    """The game takes a click on a node only on a solid pixel of its small picture. Anywhere else on the picture is a walk for the game, and work for the hero."""
    for kind, dx, dy in ((1, 34, -57), (1, 12, -30), (2, 10, -14), (0, -14, 8)):
        g = Play()
        i = next(i for i, q in enumerate(W["rocks"]) if q["kind"] == kind)
        r = W["rocks"][i]
        g.jump_near(r["x"], r["y"], 110)
        g.step(4)
        alone(g)
        g("select", ids=[g.hero()["id"]])
        g("right_click", x=r["x"] + dx, y=r["y"] + dy)
        for n in range(90):
            g.step(1)
            alone(g)
        eq(g.get("rk"), i, "a click %d, %d from the %s is work there" % (dx, dy, ROCKS[kind]["name"]))
        g("right_click", x=r["x"] + 120, y=r["y"] + 40)
        for n in range(70):
            g.step(1)
            alone(g)
        ok(g.get("rk") != i, "a click on the ground beside it ends the work")
        g.close()


@test
def node_runs_out():
    """An empty node goes, and the hero goes on with the next one. An order ends the work; it starts again after it."""
    g = Play()
    near = lambda a: [k for k, b in enumerate(W["rocks"]) if k != a and max(abs(b["x"] - W["rocks"][a]["x"]), abs(b["y"] - W["rocks"][a]["y"])) < 240]
    i = next(i for i, q in enumerate(W["rocks"]) if q["kind"] < 2 and near(i))
    q = W["rocks"][i]
    g.jump(q["x"] + 70, q["y"] + 40)
    g.step(3)
    g.mine(i)
    g.step(90)
    eq(g.get("rk"), i, "at work")
    g.go(q["x"] + 150, q["y"] + 40)
    g.step(60)
    eq(g.get("rk"), 99, "an order ends the work")
    g.mine(i)
    for _ in range(100):
        g.step(12)
        alone(g)
        if not g.get("rA[%d]" % i):
            break
    eq(g.get("rA[%d]" % i), 0, "an empty node")
    g.step(14)
    ok(g.node(i) is None, "the empty node is gone")
    for _ in range(40):
        g.step(6)
        alone(g)
        if g.get("rk") != 99:
            break
    ok(g.get("rk") not in (99, i), "it goes on with another: %d" % g.get("rk"))
    g("kill", id=g.hero()["id"])
    g.step(20)
    eq(g.get("rk"), 99, "a dead hero does not mine")
    g.step(400)
    g.phase(3)
    g.step(400)
    ok(not g("status")["eud_halted"], "the game goes on")
    g.close()


@test
def stalkers():
    """A Tal'darim comes for a hero in the dark of a later night, and goes when the hero is in a light."""
    g = Play()
    u = STALKER["u"]
    g.phase(2, 5)
    g.jump(CAMP[0] - 900, CAMP[1])
    seen = 0
    for n in range(STALKER["every"] + 25):
        g.step(24)
        g.heal()
        for e in g.units(6):
            if e["type"] not in (u, NEST["u"]):
                g("remove", id=e["id"])
        if g.of(6, u):
            seen = seen or n
            break
    ok(seen >= STALKER["every"] - 2, "a stalker comes, and not at once: %d" % seen)
    h = g.hero()
    g.aim(h["x"], h["y"]); g.shot(os.path.join(os.path.dirname(MAP), "stalker.png"))
    g.jump(CAMP[0], CAMP[1] + 110)
    for _ in range(40):
        g.step(24)
        g.heal()
        if not g.of(6, u):
            break
    eq(len(g.of(6, u)), 0, "the light drives it off")
    g.close()


@test
def corner_labels():
    """What the corner says is short enough for the line."""
    for color, text in cycle.corner_labels():
        ok(len(text) <= LABEL_MOST, text)
        ok(":" not in text and not any(len(w) == 1 and w.isupper() for w in text.split()), "no keys in the corner, they are in the news: " + text)
    for text in cycle.goal_lines():
        ok(len(text) <= 80, "one line: " + text)


def message(g, part):
    return part in json.dumps(g("text"))


def middle(g):
    """The text in the middle of the screen, above the console (the game's error line)."""
    lines = g("text")["lines"]
    return lines[11] if len(lines) > 11 else ""


@test
def goals_and_moments():
    """A goal is a number and a label in the corner, and news once: never in the middle of the screen. That place is for what happens right now."""
    g = Play(lessons=True)
    g.step(60)
    ok(message(g, cycle.QUESTS[0]["say"]), "the first lesson is news")
    eq(middle(g), "", "nothing in the middle")
    g.close()
    g = Play()
    g.phase(0, 3); g.poke("points", 0); g.step(200)
    for _ in range(6):
        g.poke("sgC", 9999); g.poke("sgK", 0); g.step(12)
    eq(middle(g), "", "a quiet day: nothing in the middle")
    g.phase(2, 5); g.jump(CAMP[0], CAMP[1] + 1500); g.clear()
    g.poke("dread", 600); g.step(26)
    ok("Get to a light" in middle(g), "the dark, while it fills the hero: %r" % middle(g))
    g.jump(CAMP[0], CAMP[1] + 150); g.poke("dread", 0); g.step(40)
    ok("light" not in middle(g), "gone in the light: %r" % middle(g))
    g.close()


@test
def drops_of_a_hurt_ghost():
    """Hurt, the Ghost loses a few small drops at its feet, one lot at a time, and none when nothing hurts it."""
    g = quiet_field()
    g.jump_near(CAMP[0] + 700, CAMP[1] + 500); g.clear(); g.step(60)
    eq(len(g.of(11, FRAME)), 0, "unhurt: no drops")
    u, most, shown = g.put(LING, 30), 0, 0
    for _ in range(120):
        if g.unit(u["id"]): g("set_unit", id=u["id"], hp=30)
        g("set_unit", id=g.hero()["id"], hp=119)
        g.step(1)
        n = len(g.of(11, FRAME))
        most, shown = max(most, n), shown + n
    ok(most == 1 and 20 <= shown <= 100, "one at a time (%d), and not always (%d of 120 frames)" % (most, shown))
    g.clear(); g.step(60)
    eq(len(g.of(11, FRAME)), 0, "gone after it")
    g.close()


@test
def the_veil_after_a_flame():
    """The picture unit has the sprite of the Veil: after a flame or a film the Veil must still be a ship. (It was a flame, and the game crashed when that ended.)"""
    for film in (False, True):
        g = quiet_field()
        g.jump_near(CAMP[0] + 700, CAMP[1] + 500); g.clear()
        g.poke("alt2", 1)
        if film:
            g.poke("c", 4)
            g.button("D"); g.step(4); g.button("7"); g.step(4); g.button("1"); g.step(60)
            ok(g.get("emT") > 0, "the psi emitter and its film")
        else:
            g.poke("c", 1); g.command(2); g.step(4)
            u = g.put(ULTRA, 85); n = g.get("shots")
            while g.get("shots") == n:
                g.step(1)
            g("remove", id=u["id"])
        g.phase(2, 7)
        g.step(60)
        eq(g.get("bossK"), 5, "the Veil is there")
        ok(not g("status")["eud_halted"], "the game runs")
        g.close()


@test
def flamethrower():
    """The Ghost's flame: a picture that faces the target and is gone again, damage to all on the way, and fire that goes on burning."""
    for dx, dy in ((85, 0), (0, 85), (-85, 0), (0, -85), (60, -60)):
        g = quiet_field()
        g.jump_near(CAMP[0] + 700, CAMP[1] + 500); g.clear()
        g.poke("c", 1); g.command(2); g.step(4)
        h = g.hero()
        far = g.spawn(unit=ULTRA, player=6, x=h["x"] + dx, y=h["y"] + dy, force=True)["ids"][0]
        near = g.spawn(unit=HYDRA, player=6, x=h["x"] + dx * 2 // 5, y=h["y"] + dy * 2 // 5, force=True)["ids"][0]
        way, most = set(), 0
        for _ in range(60):
            for i in (far, near):
                if g.unit(i): g("set_unit", id=i, hp=80)
            g("set_unit", id=g.hero()["id"], hp=119)
            g.step(1)
            f = g.of(11, FRAME)
            most = max(most, len(f))
            aim = g.unit(far), g.unit(near)
            way |= {g("eud_read", addr=0x59CCA8 + 336 * u["id"] + 0x20)["value"] >> 8 & 255 for u in f}
        ok(1 <= most <= 3, "flames at one time: %d" % most)
        want = round(math.atan2(dx, -dy) / math.pi * 128) % 256
        ok(any(min((w - want) % 256, (want - w) % 256) <= 24 for w in way), "it faces the enemy: %s, wanted %d" % (sorted(way), want))
        g.clear(); g.step(20)
        eq(len(g.of(11, FRAME)), 0, "gone with the enemy")
        g.close()
    # The one behind the target's line is spared, the one on it is not; and it burns after the last shot.
    g = quiet_field()
    g.jump_near(CAMP[0] + 700, CAMP[1] + 500); g.clear()
    g.poke("c", 1); g.poke("tune", LEVELS[0]); g.command(2); g.step(4)
    u = g.put(ULTRA, 85); n = g.get("shots")
    while g.get("shots") < n + 2:
        g.step(1)
    g.jump(CAMP[0], CAMP[1] + 150)
    g.step(6)
    hp = g.unit(u["id"])["hp"]
    g.step(40)
    ok(g.unit(u["id"])["hp"] < hp, "it burns on: %d, was %d" % (g.unit(u["id"])["hp"], hp))
    g.close()


@test
def night_one_is_told_once():
    """The goal of the first night is news once. It came every half second and filled the screen."""
    g = Play(lessons=True)
    text = dict(enumerate(t for c, t in cycle.QUESTS[-1]["other"]))[0]
    g.poke("quest", len(cycle.QUESTS) - 1); g.poke("points", 0)
    g.phase(2, 1)
    count, rows, told, was = 0, [], 0, 0
    for _ in range(100):                                   # 50 seconds: longer than the 40 after which a lesson of the day comes again
        g.heal(); g.step(12)
        eq(g.get("phase"), 2, "still night")
        count = json.dumps(g("text")).count(text)
        told += count > was
        was = count
        rows.append(count)
    eq((max(rows), told, rows[-1]), (1, 1, 0), "one line, once, and then it goes (most lines, times told, lines at the end): %s" % rows)
    g.close()


@test
def first_day():
    """Goal by goal, as a new player does it: each one opens the next button (Build is open from the start), and the sunset waits."""
    g = Play(lessons=True)
    say = lambda i: ok(message(g, cycle.QUESTS[i]["say"]), "the goal %d on the screen: %s" % (i, g("text")))
    corner = lambda: int.from_bytes(bytes.fromhex(g("read", va=0x6CA6DC, size=4)["hex"]), "little", signed=True)
    g.step(40)
    say(0)
    g.button("C"); g.step(4)
    eq(g.get("menu"), 0, "C is shut on the first day")
    g.button("D"); g.step(4)
    eq(g.get("menu"), 5, "D, the buildings and the add-ons are open from the start")
    g.button("9"); g.step(4)
    g.purse(0, 0)
    node = min((i for i, r in enumerate(W["rocks"]) if r["kind"] < 3), key=lambda i: math.dist((W["rocks"][i]["x"], W["rocks"][i]["y"]), CAMP))
    r = W["rocks"][node]
    g.jump_near(r["x"], r["y"])
    g.mine(node)
    for _ in range(40):
        g.step(24)
        if 0 < g.get("mined") < cycle.LEARN_M:
            g.step(12)
            ok(0 < corner() <= cycle.LEARN_M + 12, "the corner counts the goal: %d" % corner())
        if g.get("quest"):
            break
    eq(g.get("quest"), 1, "mined")
    ok(message(g, "#"), "the harvest bar in the status text while the hero works: %s" % g("text"))
    g.jump(CAMP[0] + 190, CAMP[1] + 130)
    g.step(30)
    say(1)
    g.button("D"); g.step(4)
    eq(g.get("menu"), 5, "Build is open")
    g.purse(200, 0)
    ok(card_texts(g).get(1, "").startswith("Build Comsat Station"), "the add-ons are open: %s" % card_texts(g).get(1))
    g.button("9")
    g("select", ids=[g.hero()["id"]])
    g("build", unit=MILL, x=(CAMP[0] - 220) // 32, y=(CAMP[1] + 200) // 32, order=30)
    for _ in range(ADDON_TIME + 12):
        g.step(24)
        if g.get("aMill"):
            break
    eq(g.get("aMill"), 1, "the Refinery is built")
    g("select", ids=[g.of(0, MILL)[0]["id"]])
    g("train", unit=PROCESS_UNIT)
    g.step((REFINE_T + 3) * 24)
    eq(g.get("quest"), 2, "gas made (R at the Refinery)")
    g.purse(0, 0); g.step(20)
    ok(message(g, "A Comsat costs"), "what is missing")
    g.purse(100, 30); g.step(20)
    say(2)
    g("select", ids=[g.hero()["id"]])
    g("build", unit=SCANNER, x=(CAMP[0] + 220) // 32, y=(CAMP[1] + 200) // 32, order=30)
    for _ in range(ADDON_TIME + 12):
        g.step(24)
        if g.get("quest") >= 3:
            break
    eq(g.get("quest"), 3, "the Comsat is built")
    for _ in range(60):
        g.step(24); g.heal()
        if g.get("quest") > 3:
            break
    eq(g.get("quest"), 4, "the first attack came, and it is dead")
    ok(g.get("points") > 0, "an upgrade for it")
    g.step(60)
    say(4)
    while g.get("points") and g.get("quest") == 4:
        g.button("T"); g.button("1"); g.step(8)
    if g.get("quest") == 4:
        g.step(80)
    eq(g.get("quest"), 5, "drafted")
    g.step(60)
    say(5)
    ok(g.get("points") > 0, "one more")
    g.button("C"); g.step(4)
    eq(g.get("menu"), 2, "Gear is open")
    g.button("9")
    while g.get("points"):
        g.button("T"); g.button("1"); g.step(8)
    g.step(90)
    eq(g.get("quest"), 6, "drafted again")
    eq((g.get("night"), g.get("phase")), (1, 0), "still the first day")
    g.close()


@test
def first_sunset():
    """The sun waits for a player that is slow, but not for ever."""
    g = Play(lessons=True)
    g.poke("phT", 50 * 24)
    g.step(20 * 24)
    ok(g.get("phase") == 0 and abs(g.get("phT") - 45 * 24) < 3, "it waits: %d" % g.get("phT"))
    g.poke("quest", LESSONS)
    g.step(48)
    ok(g.get("phT") < 45 * 24, "it goes on")
    g.close()


@test
def goals_of_the_days():
    """Every kind of goal for a day: it shows, it can be reached, and it pays once."""
    seen = set()
    for night, pair in DAYS.items():
        for seed in range(1, 12):
            if set(pair) <= seen:
                break
            g = Play(seed=seed)
            g.phase(2, night=night - 1)
            g.poke("phase", 3); g.poke("night", night); g.poke("phT", 2)
            g.step(30); g.heal()
            t = TASKS[g.get("task")]
            if t["key"] in seen:
                g.close()
                continue
            g.poke("points", 0); g.poke("bossK", 0)
            for _ in range(3):              # nothing else to see on this day
                g.poke("sgC", 9999); g.poke("sgK", 0); g.step(16)
            eq(g.get("taskS"), 1, "open: " + t["key"])
            ok(message(g, t["say"].split("{")[0]), "on the screen: %s" % g("text"))
            g.purse(0, 0)
            x, y = g.get("taskX"), g.get("taskY")
            if t["key"] == "nest":
                n = min(g.of(7, NEST["u"]), key=lambda u: math.dist((u["x"], u["y"]), (x, y)))
                ok(math.dist((n["x"], n["y"]), (x, y)) < 100, "a nest is where it says")
                g.jump_near(x, y)
                for _ in range(30):
                    if g.unit(n["id"]):
                        g("set_unit", id=n["id"], hp=2)
                    g.step(10); g.command(2)
                g.purse(0, 0) if g.get("taskS") == 1 else None
            elif t["key"] == "bounty":
                lead = [u for u in g.units(7) if u["type"] in ELITE_OF.values() and math.dist((u["x"], u["y"]), (x, y)) < 200]
                ok(lead, "the leader is there")
                for u in lead:
                    g("kill", id=u["id"])
            elif t["key"] == "convoy":
                g.poke("phT", DAY - 21 * 24)
                g.step(60)
                ok(len(g.of(6, DRONE)) >= 4, "drones on the way")
                eq(g.get("taskS"), 1, "still open")
                for u in g.of(6, DRONE):
                    g("kill", id=u["id"])
            elif t["key"] == "hunt":
                g.step(100)
                x, y = g.get("taskX"), g.get("taskY")
                ok(any(math.dist((u["x"], u["y"]), (x, y)) < 250 for u in g.of(11, CRITTER)), "a critter is at the ping")
            elif t["key"] == "rescue":
                ok(any(math.dist((p["x"], p["y"]), (x, y)) < 10 and p["kind"] >= 11 for p in W["pois"]), "a survivor is there")
            elif t["key"] == "gate":
                g.purse(50, 20)
                g.jump(x, y + 60); g.step(20); g.clear(); g.button("R"); g.step(10)
            if t["key"] in ("rescue", "hunt", "ore"):
                seen.add(t["key"])          # the rest of these is in the tests of their own parts
                g.close()
                continue
            g.step(80)
            eq(g.get("taskS"), 2, "done: " + t["key"])
            ok(g.purse()[0] >= 20 + 8 * night and g.purse()[1] >= 10 + 3 * night, "paid: %s" % (g.purse(),))
            ok(g.get("points") >= t.get("draft", 0), "the upgrade")
            seen.add(t["key"])
            g.close()
    eq(seen, {t["key"] for t in TASKS if t}, "all kinds")


def rings(g):
    return g.of(11, MARK)


def shell(g, night=2):
    """A shell that falls on the hero now."""
    g.phase(2, night=night)
    g.poke("surgeT", 0) if "surgeT" in game.POKE else None
    g.command(2)
    for u in g.units(6) + g.units(7):
        if u["type"] != NEST["u"]:
            g("remove", id=u["id"])
    g.poke("shellT", 1)
    g.step(2)
    ok(rings(g), "a ring")
    return rings(g)[0]


@test
def a_shell_hits_who_stands_in_the_ring():
    g = Play()
    u, h = shell(g), g.hero()
    ok(abs(u["x"] - h["x"]) < 20 and abs(u["y"] - h["y"]) < 20, "on the hero")
    hp = g.get("hpNow")
    g.step(SHELL_T + 4)
    eq((g.get("hits"), g.get("dodges")), (1, 0), "a hit")
    ok(hp - g.get("hpNow") >= g.get("hMax") * .12, "it hurts: %d of %d" % (g.get("hpNow"), hp))
    ok(not [r for r in rings(g) if r["id"] == u["id"]], "the ring is gone")
    ok(g.of(11, rules.TENT), "a tentacle strikes")
    eq(g("eud_read", addr=rules.SCRIPT_OF + 4 * rules.DUST)["value"] & 0xFFFF, rules.DUST_OWN, "the dust of a Lurker is its own again")
    g.step(rules.TENT_T + 2)
    ok(not g.of(11, rules.TENT), "and goes back into the ground")
    g.step(200)
    ok(g.hero(), "the game runs on")
    g.close()


@test
def a_step_aside_gives_focus():
    g = Play()
    cd = g.get("wCd")
    u, h = shell(g), g.hero()
    e = g.put(ULTRA, 30, 30)
    g.step(2)
    e0 = g.unit(e["id"])["hp"]
    g.go(h["x"] - 110, h["y"])
    g.step(SHELL_T + 2)
    eq((g.get("hits"), g.get("dodges")), (0, 1), "a near miss")
    ok(g.get("focusT") > 40 and g.get("wCd") < cd, "focus: %d, %d" % (g.get("focusT"), g.get("wCd")))
    e1 = g.unit(e["id"])
    ok(not e1 or e1["hp"] < e0 - 60, "the Zerg in the ring gets it")
    g.close()


@test
def the_beacon_flares_once():
    g = Play()
    g.phase(2, night=5)
    g.command(2)
    b = g.of(5, BEACON)[0]
    e = g.put(LING, 0, 200)
    for n in (1, 2):
        g("set_unit", id=b["id"], hp=g.get("beaconMax") // 5)
        g.step(3)
        hp = g.get("beaconHp") * 100 // g.get("beaconMax")
        ok(hp > 35 if n == 1 else hp < 25, "flare %d: %d%%" % (n, hp))
        eq(g.get("flareN"), 1, "once")
        if n == 1:
            u = g.unit(e["id"])
            ok(not u or not u["hp"], "it burns what is near")
    g.close()


@test
def no_shells_by_day_at_home():
    g = Play()
    g.poke("shellT", 1)
    g.step(40)
    ok(not rings(g), "none")
    g.close()


@test
def kills_in_a_row():
    g = Play()
    g.poke("fury", FURY[0] - 1)
    e = g.put(LING, 60)
    g("set_unit", id=e["id"], hp=1)
    g("select", ids=[g.hero()["id"]]); g("right_click", target=e["id"])        # the hero shoots first: not the Beacon's side
    cd = g.get("wCd")
    for _ in range(20):
        g.step(4)
        if g.get("furyL"):
            break
    eq(g.get("furyL"), 1, "the first level")
    g.step(2)
    ok(g.get("wCd") <= cd, "faster")
    g.step(5 * SEC)
    eq((g.get("fury"), g.get("furyL")), (0, 0), "it ends")
    g.close()


@test
def the_orb():
    g = Play()
    g.poke("orbK", 100)
    g.jump_near(CAMP[0] + 420, CAMP[1], 0)        # away from the camp: there the orb lies by the Beacon, next to a hero who stands there
    g.step(6)
    e = g.put(LING, 90)
    g("set_unit", id=e["id"], hp=1)
    for _ in range(30):
        g.step(3)
        if g.get("orbT"):
            break
    ok(g.get("orbT") > 0, "an orb falls")
    ok(g.of(11, ORB), "it lies there")
    g.go(g.get("orbX"), g.get("orbY"))
    g.step(50)
    eq((g.get("orbs"), g.get("orbT")), (1, 0), "taken")
    ok(g.get("driveT") > 100, "overdrive")
    ok(not g.of(11, ORB) and not g.of(11, GLOW), "nothing is left there")
    g.close()


@test
def an_orb_never_lies_in_the_beacon():
    """From the other side the hero could not walk to it."""
    for dx, dy in ((-24, 48), (40, 40), (-60, -30)):
        g = Play()
        g.poke("orbK", 100)
        g.jump(CAMP[0] + 40, CAMP[1] - 130); g.step(4)
        e = g.put(MUTA, 0, -60)                 # it flies, so it can die over the Beacon
        g("set_unit", id=e["id"], x=CAMP[0] + dx, y=CAMP[1] + dy)
        g("kill", id=e["id"], by=0)
        g.step(6)
        if not g.get("orbT"):
            g.poke("orbK", 100)
            e = g.put(LING, CAMP[0] + dx - g.hero()["x"], CAMP[1] + dy - g.hero()["y"])
            g("set_unit", id=e["id"], hp=1)
            for _ in range(40):
                g.step(2)
                if g.get("orbT"):
                    break
        x, y = g.get("orbX"), g.get("orbY")
        ok(g.get("orbT"), "an orb")
        ok(abs(x - CAMP[0]) > 70 or abs(y - CAMP[1]) > 60, "it lies beside the Beacon: %d, %d" % (x - CAMP[0], y - CAMP[1]))
        g.close()


@test
def near_misses_in_a_row():
    """Each near miss makes Focus stronger, up to five, and one hit ends the row."""
    g = Play()
    dmg = []
    for n in range(1, 7):
        shell(g)
        h = g.hero()
        g.go(h["x"] + (-110 if n % 2 else 110), h["y"])
        g.step(SHELL_T + 2)
        eq((g.get("flow"), g.get("hits")), (min(n, 5), 0), "near miss %d" % n)
        dmg.append(g.get("wDmg"))
        g.step(6)
    ok(dmg[4] > dmg[0] * 1.5, "stronger: %s" % dmg)
    shell(g); g.step(SHELL_T + 4)
    eq((g.get("flow"), g.get("focusT"), g.get("hits")), (0, 0, 1), "a hit ends it")
    g.close()


@test
def the_view_is_the_players_in_single_player():
    """In single player the map never moves the view: the game then holds its triggers, and the mouse stops. In multiplayer
    it does, at the start, after a death, and when the hero travels."""
    for multi in (False, True):
        g = Play.__new__(Play)
        Game.__init__(g, MAP, 1)        # the watch must start before the first frame
        g("say", multiplayer=multi)
        g("trig_watch", actions=[10], max=5000)
        seen = lambda: g("trig_log", clear=True)["seen"]
        g.step(40)
        n = [seen()]
        g.begin(1)
        g.poke("quest", len(cycle.QUESTS)); g.step(300)
        eq(seen(), 0, "not while nothing happens")
        g("kill", id=g.hero()["id"]); g.step(300)
        ok(g.hero(), "a new hero")
        n.append(seen())
        g.poke("abil", SPELL["Rewind"]); g.command(2); g.step(90)
        h = g.hero(); g("set_unit", id=h["id"], energy=200)
        g.go(h["x"] + 300, h["y"]); g.step(50)
        ok(g.hero()["x"] > h["x"] + 100, "the hero walked")
        g.button("W"); g.step(6)
        ok(g.hero()["x"] < h["x"] + 60, "Rewind")
        n.append(seen())
        x, y = W["gates"][2]
        open_place(g, x, y + 20)
        g.purse(50, 20)
        for k in "RR1":
            g.button(k); g.step(10)
        ok(math.dist((g.hero()["x"], g.hero()["y"]), (x, y)) > 500, "it travels")
        n.append(seen())
        eq([bool(k) for k in (n[1:] if multi else n)], [multi] * (3 if multi else 4), "multiplayer %s: start, death, Rewind, travel: %s" % (multi, n))
        g.close()


@test
def the_wait_at_home_is_short():
    """Near sunset the clock runs faster for a hero who waits at the Beacon, and it never skips the end of the day."""
    for night, at_home, fast in ((3, True, True), (3, False, False), (1, True, False)):
        g = Play()
        g.phase(0, night=night)
        g.command(2)
        g.jump(CAMP[0], CAMP[1] + 130) if at_home else g.jump_near(CAMP[0] + 700, CAMP[1] + 500)
        g.poke("phT", 20 * SEC)
        for _ in range(12):
            g.heal(); g.step(8)
            for u in g.units(6):
                g("kill", id=u["id"])
        gone = 20 * SEC - g.get("phT")
        ok(gone > 250 if fast else gone < 140, "day %d, home %s: %d frames in about 120" % (night, at_home, gone))
        if fast:
            for _ in range(60):
                if g.get("phase") == 1:
                    break
                g.step(4)
            eq(g.get("phase"), 1, "then the sunset")
        g.close()


@test
def a_pack_that_misses_hunts_on():
    g = Play()
    g.phase(0, night=3)
    g.poke("phT", 60 * SEC)
    g.jump_near(CAMP[0] + 700, CAMP[1] + 500)
    g.step(4)
    e = g.put(LING, 300, 0)
    g.step(90)              # the hunt starts on the pack's own beat, up to half a second late
    ok(not g.unit(e["id"]) or math.dist((g.unit(e["id"])["x"], g.unit(e["id"])["y"]), (g.hero()["x"], g.hero()["y"])) < 200, "it comes")
    g.close()


@test
def a_clean_strike():
    """While the hero works, an O goes to and fro on the harvest bar. E in the green pays more, and more in a row; E outside it ends the row."""
    g = Play()
    i = min(range(len(W["rocks"])), key=lambda i: math.dist((W["rocks"][i]["x"], W["rocks"][i]["y"]), CAMP))
    g.mine(i)
    inside = lambda: g.get("hvZ") + 1 <= g.get("hvP") < g.get("hvZ") + g.get("hvN") - 1
    for _ in range(200):
        g.step(1)
        if g.get("rk") == i:
            break
    eq(g.get("rk"), i, "at work")
    seen = {g.get("hvP")}
    for _ in range(30):
        g.step(1)
        seen.add(g.get("hvP"))
    ok(len(seen) >= 10, "the O goes along the bar: %s" % sorted(seen))
    for n in (1, 2):
        for _ in range(200):
            g.step(1)
            if inside():
                break
        m = g.purse()[0]
        g.button("R")
        eq((g.get("strikes"), g.get("chain")), (n, n), "in the green: in a row")
        ok(g.purse()[0] - m >= ROCKS[W["rocks"][i]["kind"]]["n"] * (1 + n), "minerals")
    ok(g.get("hvN") < 7 - W["rocks"][i]["kind"] // 2, "the green gets smaller: %d" % g.get("hvN"))
    for _ in range(200):
        g.step(1)
        if not g.get("hvZ") - 2 <= g.get("hvP") <= g.get("hvZ") + g.get("hvN") + 1:
            break
    g.button("R")
    eq(g.get("chain"), 0, "outside the green: the row ends")
    ok(g.get("strT") > 0, "and E rests for a moment")
    g.close()


@test
def no_fight_at_work():
    """At work the hero does not go for an enemy by itself: the work goes on until the player says otherwise."""
    g = Play()
    i = min(range(len(W["rocks"])), key=lambda i: math.dist((W["rocks"][i]["x"], W["rocks"][i]["y"]), CAMP))
    g.mine(i)
    for _ in range(200):
        g.step(1)
        if g.get("rk") == i:
            break
    eq(g.get("rk"), i, "at work")
    g.step(4)
    eq(g.hero()["order"], 23, "it stands and does nothing else")
    g.put(LING, 140)
    shot = 0
    for _ in range(60):
        g.step(1)
        shot += g.hero()["order"] == 10
    eq((g.get("rk"), shot), (i, 0), "an enemy near: it goes on working")
    g.close()


@test
def a_perfect_strike():
    """The middle of the green pays twice, the whole bar flashes, and a rich node now and then gives gas too."""
    g = Play()
    i = min((i for i, r in enumerate(W["rocks"]) if r["kind"] >= 4), key=lambda i: math.dist((W["rocks"][i]["x"], W["rocks"][i]["y"]), CAMP))
    r = W["rocks"][i]
    g.jump_near(r["x"], r["y"])
    g.mine(i)
    for _ in range(200):
        g.step(1)
        if g.get("rk") == i:
            break
    eq(g.get("hvN"), 3, "a narrow green on a rich node")
    found, lag = 0, None
    for n in range(1, 7):
        for d in ([lag] if lag is not None else []) + list(range(4)):       # the click comes a frame or two after it is sent: aim that far ahead
            for _ in range(300):
                g.step(1)
                mid = g.get("hvZ") + g.get("hvN") // 2
                if not g.get("strT") and 0 < mid - d * g.get("hvD") < 24 and g.get("hvP") == mid - d * g.get("hvD"):
                    break
            m, e = g.purse()
            g.button("R")
            if g.get("perfects") == n:
                lag = d
                break
        eq(g.get("perfects"), n, "in the middle: perfect")
        eq(g.get("edge"), min(n, 5), "each perfect hones the edge")
        ok(g.purse()[0] - m >= ROCKS[r["kind"]]["n"] * (1 + min(n, 5)) * 2, "twice as much")
        found += g.purse()[1] > e
        g.step(1)
        ok(message(g, "#"), "the bar")
        eq((g.get("hvS"), g.get("gainT") > 0), (3, True), "the bar flashes (the test tool shows no colors)")
    eq(found, g.get("finds"), "the finds are gas")
    g.close()


@test
def legends():
    """The first draft of a dawn with a legend offers legends, and the next one does not."""
    g = Play()
    g.poke("points", 0); g.step(10)
    g.poke("legN", 1); g.poke("points", 2)
    g.step(10)
    if not NORMAL <= g.get("a1") < LEGENDS_END:            # an older offer was on the table
        g.button("T"); g.button("1"); g.poke("points", 2); g.step(10)
    a = [g.get("a%d" % i) for i in (1, 2, 3)]
    ok(min(a) >= NORMAL and max(a) < LEGENDS_END and len(set(a)) == 3, "three legends: %s" % a)
    g.button("T"); g.button("2"); g.step(10)
    eq((g.get("aug[%d]" % a[1]), g.get("legN")), (1, 0), "kept")
    ok(not any(NORMAL <= g.get("a%d" % i) < LEGENDS_END for i in (1, 2, 3)), "then the usual ones")
    g.close()


@test
def sightings():
    """Each thing to come across: it appears, it can be done, and nothing of it is left."""
    for i, t in enumerate(SIGHTS):
        if not t:
            continue
        g = Play(seed=3)
        g.phase(0, night=3)
        g.poke("points", 0)
        g.step(40)
        g.jump_near(CAMP[0] + 700, CAMP[1] + 500)
        g.poke("sgWas", (i - 2) % (len(SIGHTS) - 1) + 1)
        for _ in range(150):
            g.poke("sgC", 1); g.step(3)
            if g.get("sgK") == i:
                break
            for u in g.units(11):
                if u["type"] in (GLOW, SHRINE, ORB, BEAST):
                    g("remove", id=u["id"])
            g.poke("sgK", 0)
        eq(g.get("sgK"), i, t["key"])
        g.step(14)
        ok(message(g, t["say"].split("{")[0]), "on the screen: " + t["key"])
        n = g.get("sgN")
        for _ in range(60):
            g.heal()
            for u in g.units(6) + g.units(7):
                if u["type"] != NEST["u"]:
                    g("kill", id=u["id"])
            k, x, y = g.get("sgK"), g.get("sgPX"), g.get("sgPY")
            if k != i:
                break
            if t["key"] == "beast":
                b = g.of(11, BEAST)[0]
                g("set_unit", id=b["id"], maelstrom=20)
                g.jump(b["x"] + 30, b["y"])
                h = g.hero()
                g.cast("E", b["x"], b["y"])
            elif t["key"] == "swarm":
                g.jump(g.get("orbX"), g.get("orbY"))
            elif t["key"] not in ("rain", "duel"):
                g.jump(x, y)
            g.step(12)
        eq(g.get("sgN"), n + 1, "done: " + t["key"])
        ok(g.get("sgK") != i, "over: " + t["key"])
        g.close()


@test
def a_goal_stays_one_more_day():
    g = Play()
    morning = lambda n: (g.poke("phase", 3), g.poke("night", n), g.poke("phT", 2), g.step(30), g.heal())
    g.phase(2, night=1)
    morning(2)
    eq((TASKS[g.get("task")]["key"], g.get("taskS")), ("nest", 1), "day 2")
    g.poke("phase", 2); g.poke("phT", 2000); g.step(30)
    eq(g.get("taskS"), 1, "open at night")
    morning(3)
    eq((TASKS[g.get("task")]["key"], g.get("taskS")), ("nest", 1), "still the same on day 3")
    morning(4)
    ok(TASKS[g.get("task")]["key"] in DAYS[4], "a new one on day 4")
    g.close()


@test
def no_quiet_night():
    """A hero who sees nobody for a while gets a visit."""
    g = Play()
    g.phase(2, night=2)
    g.clear()
    g.poke("spawnT", 5000) if "spawnT" in game.POKE else None
    g.jump(CAMP[0], CAMP[1] + 130)
    most = 0
    for _ in range(40):
        g.step(12); g.heal()
        most = max(most, g.get("quietT"))
    ok(most <= QUIET * 24, "never longer than that: %d" % most)
    g.close()


@test
def sparks():
    """The sparks of an SCV are on the node while the hero works, and nowhere after."""
    g = Play()
    at = lambda: [(u["x"], u["y"]) for u in g.of(5, SPARKLER)]
    r = W["rocks"][0]
    g.jump_near(r["x"], r["y"])
    eq(at(), [], "none before")
    g.mine(0)
    g.step(90)
    eq(g.get("rk"), 0, "at work")
    eq(len(at()), 1, "sparks")
    ok(math.dist(at()[0], (r["x"], r["y"])) < 30, "on the node: %s" % at())
    g.go(*CAMP); g.step(60)
    eq(at(), [], "none after")
    g.close()


@test
def own_name():
    """The player's Ghost has the player's name."""
    t = Tool()
    t("load", map=MAP, ums=True, seed=1, humans=[0], local=0, names={"0": "Nyx"})
    t("step", frames=20)
    h = next(u for u in t("units")["units"] if u["player"] == 0 and u["type"] == HEROES[0]["u"])
    t("select", ids=[h["id"]])
    for q in t("commands_take").get("commands", []):
        t("commands_queue", **{"as": 0, "hex": q["hex"]})
    t("step", frames=20)
    t("screenshot", path=os.path.join(os.path.dirname(MAP), "name.png"))
    eq(t("status")["eud_halted"], False, "it runs")
    t.close()


@test
def a_button_on_the_way_to_build():
    """A button clicked while the Ghost walks to place an add-on: it still builds it (a cleared queue would leave it nothing to build, and the game stopped)."""
    g = Play()
    g.poke("quest", OPEN_ALL)
    g.purse(500, 100)
    h = g.hero()
    g("select", ids=[h["id"]])
    g("build", unit=MILL, x=(h["x"] + 400) // 32, y=h["y"] // 32, order=30)
    g.step(6)
    eq(g.hero()["order"], 30, "on its way")
    g.button("Z")
    for _ in range(40):
        no_zerg(g, 1)
        if g.of(0, MILL):
            break
    ok(g.of(0, MILL), "and it builds the Refinery")
    g.close()


@test
def a_button_as_the_ghost_arrives():
    """A button clicked in the very frame the Ghost places the add-on: the engine once trained from the Ghost in that frame, and the game crashed."""
    def walk(press=None):
        g = Play()
        g.poke("quest", OPEN_ALL)
        g.purse(500, 100)
        h = g.hero()
        g("select", ids=[h["id"]])
        g("build", unit=MILL, x=(h["x"] + 400) // 32, y=h["y"] // 32, order=30)
        n = 0
        while g.hero()["order"] == 30 and n < 200:
            if n == press:
                g("select", ids=[h["id"]])
                g("train", unit=SIGNALS["T"])
            g.step(1)
            n += 1
        g.step(48)
        ok(g.of(0, MILL), "the Refinery is placed (a click in frame %s)" % press)
        g.close()
        return n
    there = walk()
    ok(4 < there < 200, "the Ghost arrives after %d frames" % there)
    for n in range(there - 3, there + 1):
        walk(n)


@test
def refinery():
    """A Refinery add-on trains a load: minerals in, and when it is done, gas out. Two Refineries work side by side, and the map has no other refinery."""
    g = Play()
    g.poke("quest", OPEN_ALL)
    eq(len(g.of(5, REFINERY)), 0, "no refinery on the map")
    b = g.of(5, BEACON)[0]
    ms = [g.spawn(unit=MILL, player=0, x=b["x"] + dx, y=b["y"] + 260, force=True)["ids"][0] for dx in (-200, 200)]
    g.step(24)
    eq(g.get("aMill"), 1, "a Refinery stands")
    g.purse(300, 0)
    for m in ms:
        g("select", ids=[m])
        g("train", unit=PROCESS_UNIT)
    no_zerg(g, 1)
    eq(g.purse(), (300 - 2 * REFINE_M, 0), "two loads are paid, at two Refineries")
    g.jump(b["x"], b["y"] + 200)
    g("select", ids=[ms[0]])
    no_zerg(g, REFINE_T // 2)
    sets = json.load(open(os.path.join(os.path.dirname(MAP), "dat", "buttons.json"), encoding="utf-8"))["sets"]
    mine = {b[0]: b for b in next(x for x in sets if x["set"] == MILL)["buttons"]}
    ok(mine[1][5] == PROCESS_UNIT and mine[1][1] == 233 and mine[9][3] == 0x423490, "the Refinery's card: convert, with the Return Cargo icon, and Esc cancels: %s" % mine)
    ok(tip_text(g, mine[1][6]).startswith("Convert (R)") and tip_text(g, mine[9][6]).startswith("Cancel the conversion (Esc)"), "their tooltips: %r %r" % (tip_text(g, mine[1][6]), tip_text(g, mine[9][6])))
    n = 0
    for _ in range((REFINE_T // 2 + 3) * 24):
        g.step(1)
        n += len(g.of(0, PROCESS_UNIT))
    ok(n <= len(ms), "a load is on the map for one frame at most, and has no picture: %d frames" % n)
    g.shot(os.path.join(os.path.dirname(MAP), "refinery.png"))
    eq((g.purse()[1], g.get("processed")), (2 * REFINE_E, 2), "the gas, from both")
    eq(len(g.of(0, PROCESS_UNIT)), 0, "and the loads are taken away")
    g.close()

@test
def weapons_hurt():
    for i, w in enumerate(WEAPONS):
        g = Play()
        g.poke("c", i)
        g.command(2)
        g.step(4)
        eq(g.get("wId"), w["id"], "entry of " + w["name"])
        for t in (ULTRA, GUARD):
            u = g.put(t, 80)
            for _ in range(14):
                g.step(10)
                g.command(2)
            v = g.unit(u["id"])
            v = v if v and v["type"] == t else None         # dead, and its id taken by another unit
            ok(v is None or v["hp"] < u["hp"], "%s does not hurt unit %d" % (w["name"], t))
            print("   %-22s on unit %-3d %.0f damage a second" % (w["name"], t, (u["hp"] - (v["hp"] if v else 0)) / 6))
            if v:
                g("remove", id=u["id"])
        g.close()


@test
def special_shots():
    """A weapon with a special shot fires it every Nth time, from a twin entry with more damage. The Demolition Rifle changes to napalm and back by turns.
    The Arc Laser spins up on one target."""
    for k in [w["key"] for w in WEAPONS if w.get("every")]:
        g = Play()
        i = [w["key"] for w in WEAPONS].index(k)
        g.poke("c", i)
        g.command(2)
        g.step(4)
        u = g.put(ULTRA, 90)
        hits, last, now, was = {0: [], 1: []}, g.get("shots"), 0, None
        for _ in range(max(300, 16 * WEAPONS[i]["cd"])):
            if was is not None and was < 150:
                g("set_unit", id=u["id"], hp=320)
                was = 320
            armed = g.get("armed")
            g.step(1)
            n = g.get("shots")
            if n != last:
                eq(armed, int(n % WEAPONS[i]["every"] == 0), "%s shot %d special" % (k, n))
                last, now = n, armed
                hits[now].append(0)
            v = g.unit(u["id"])
            if not v:
                break
            if was is not None and v["hp"] < was and hits[now]:
                hits[now][-1] += was - v["hp"]
            was = v["hp"]
        hits = {a: [x for x in h if x > 0] for a, h in hits.items()}
        ok(len(hits[1]) >= 2 and len(hits[0]) >= 5, "%s: %d special and %d normal hits" % (k, len(hits[1]), len(hits[0])))
        a, b = sum(hits[1]) / max(1, len(hits[1])), sum(hits[0]) / max(1, len(hits[0]))
        print("   %s: special %.0f, normal %.0f" % (k, a, b))
        # A slow missile can land after the next shot, so what counts is that such a hit is there: the greatest one against the usual one.
        each = sorted(hits[0] + hits[1])
        ok(a > b * 1.25 or each[-1] > each[len(each) // 2] * 1.4, "%s: the special shot hurts more" % k)
        g.close()
    g = Play()
    i = [w["key"] for w in WEAPONS].index("demo")
    g.poke("c", i)
    g.command(2)
    g.step(4)
    hurt = {0: 0, 1: 0}
    u = g.put(ULTRA, 110)
    for f in range(WEAPONS[i]["cycle"] * SEC * 4):
        g("set_unit", id=u["id"], hp=320)
        g.step(1)
        v = g.unit(u["id"])
        hurt[g.get("armed")] += 320 - v["hp"] if v and v["type"] == ULTRA else 0
    print("   demo: shells %d, napalm %d" % (hurt[0], hurt[1]))
    ok(hurt[0] > 0 and hurt[1] > 0, "shells and napalm by turns, and both hurt")
    g = Play()
    g.poke("c", [w["key"] for w in WEAPONS].index("arc"))
    g.command(2)
    g.step(4)
    cd0 = g.get("wCd")
    u = g.put(ULTRA, 90)
    for _ in range(40):
        g("set_unit", id=u["id"], hp=2000)
        g.step(6)
    eq(g.get("spin"), SPIN_MAX, "spun up")
    ok(g.get("wCd") < cd0 * 2 // 3, "faster: %d frames, was %d" % (g.get("wCd"), cd0))
    g("remove", id=u["id"])
    v = g.put(ULTRA, 90)
    low = SPIN_MAX
    for _ in range(100):                 # (now and then the hero takes two seconds to see the new one)
        g.step(1)
        low = min(low, g.get("spin"))
    eq(low, 0, "a new target starts over")
    g.close()


@test
def own_weapon_entries():
    """Each player's hero has a unit type and weapons.dat entries of its own. A weapon in the hand is a copy of its template in the player's entries,
    and the upgrades change the copy, not the template."""
    g = Play()

    def rd(base, entry, size):
        a = base + entry * size
        return (g("eud_read", addr=a & ~3)["value"] >> 8 * (a & 3)) & ((1 << 8 * size) - 1)
    gw = lambda u: rd(0x6636B8, u, 1)
    label, damage, icon = [lambda e, b=b: rd(b, e, 2) for b in (0x6572E0, 0x656EB0, 0x656780)]
    for k in ("rail", "demo"):
        i = [w["key"] for w in WEAPONS].index(k)
        g.poke("c", i)
        g.poke("tune", 3)
        g.command(2)
        g.step(4)
        t = WEAPONS[i]["id"]
        eq(gw(ME["u"]), ME["w"], "%s: the hero's weapon is its own entry" % k)
        eq((label(ME["w"]), icon(ME["w"])), (label(t), icon(t)), "%s: the copy has the template's name and icon" % k)
        ok(damage(ME["w"]) > damage(t), "%s: tuned damage %d in the copy, %d in the template" % (k, damage(ME["w"]), damage(t)))
        eq(damage(t), WEAPONS[i]["base"] // 10, "%s: the template keeps its damage" % k)
    eq(len({h["u"] for h in HEROES} | {h["w"] for h in HEROES} | {h["t"] for h in HEROES}), 3 * len(HEROES), "a unit type, a weapon and a twin for each player")
    g.close()


@test
def no_friendly_fire():
    for k in ("riot", "demo"):
        g = Play()
        g.poke("c", [w["key"] for w in WEAPONS].index(k))
        g.poke("aug[%d]" % AUG["boom"], 3)
        g.command(2)
        g.step(30)
        b = g.of(5, BEACON)[0]
        u = g.spawn(unit=ULTRA, player=6, x=b["x"], y=b["y"] + 75)["ids"][0]
        g("set_unit", id=b["id"], hp=1500)
        for _ in range(20):
            g("set_unit", id=u, hp=300)
            g.step(6)
        ok(g.get("shots") > 2, "the hero shoots")
        ok(g.unit(b["id"])["hp"] >= 1500, "%s hurts the Beacon" % k)
        g.close()


@test
def a_dead_unit_is_forgotten():
    """A slot counts its units from 0 to 31 and starts again. The unit that has a dead companion's slot and number after 32 more is not that companion: it gets no order of the squad."""
    g = Play()
    p = W["pois"][0]
    open_place(g, p["x"], p["y"])
    g.command(2)
    g.step(40)
    d = g.of(5, COMPANIONS[0]["u"])[0]
    at = 0x59CCA8 + 336 * d["id"] + 0xA4            # its byte 1 is the number
    old = g("eud_read", addr=at)["value"] >> 8 & 255
    g("remove", id=d["id"])
    g.step(20)
    h, new = g.hero(), []
    for _ in range(60):
        new += g.spawn(unit=42, player=3, x=h["x"] + (900 if h["x"] < rules.SIZE // 2 else -900), y=h["y"]).get("ids", [])
        if d["id"] in new:
            break
    ok(d["id"] in new, "nothing got the slot")
    v = g("eud_read", addr=at)["value"] & 0xFFFFFFFF
    g("eud_write", addr=at, value=v & ~0xFF00 | old << 8)
    seen = set()
    for _ in range(70):
        g.step(1)
        seen.add(g.unit(d["id"])["order"])
    ok(not seen & {6, 14}, "it has orders %s: it follows the hero as the companion did" % seen)
    g.close()


@test
def own_blast_spares_the_squad():
    """One blast of the hero is more than a weak companion has. It stands up again."""
    g = Play()
    p = W["pois"][0]
    open_place(g, p["x"], p["y"])
    g.poke("c", [w["key"] for w in WEAPONS].index("demo"))
    g.command(2)
    g.step(40)
    kind, seen = COMPANIONS[0]["u"], set()
    for _ in range(25):
        d = g.of(5, kind)
        ok(d, "the companion is dead")
        seen.add(d[0]["id"])
        g("set_unit", id=d[0]["id"], hp=5)
        g.step(1)
        for u in g.units(7):
            g("remove", id=u["id"])
        u = g.spawn(unit=DEFILER, player=6, x=d[0]["x"] + 26, y=d[0]["y"]).get("ids")
        if u:
            g("order", id=g.hero()["id"], target=u[0], order="attack")
        g.step(34)
    ok(len(seen) > 1, "no blast hit it")
    g.close()


@test
def spells():
    for i, w in enumerate(SPELLS):
        g = Play()
        k = SLOT_KEYS[w["slot"]]
        if w["slot"] == 0:
            g.poke("c", i)
        if w["slot"] == 1:
            g.poke("abil", i)
        g.command(2)
        g.step(40)
        eq(g.get("sp[%d]" % w["slot"]), i, "the spell on " + k)
        u = g.put(ULTRA, 120)
        g("set_unit", id=u["id"], hp=320)
        e = g.hero()["energy"]
        g("set_unit", id=g.hero()["id"], hp=65 if w["name"] == "Emergency Medburst" else 110)
        if w["cast"] in ("now", "here"):
            g.button(k)
        elif w["cast"] == "unit":
            g.cast(k, target=u["id"])
        else:
            g.cast(k, u["x"], u["y"])
        best = wait = top = 0
        for _ in range(30):
            g.step(4)
            best = max(best, e - g.hero()["energy"])
            wait = max(wait, g.get("cd[%d]" % w["slot"]))
            top = max(top, g.hero()["hp"])
        ok(best >= w["energy"] - 12, "%s costs %d of %d" % (w["name"], best, w["energy"]))
        ok(wait > (w["cd"] - 2) * SEC, w["name"] + " has no cooldown")
        v = g.unit(u["id"])
        lost = 320 - (v["hp"] if v else 0)
        if w["pct"]:
            ok(lost > 20, "%s hurts %d" % (w["name"], lost))
        if w["name"] == "Emergency Medburst":
            ok(top >= 110, "Medburst heals")
        print("   %-20s energy %d, damage %d" % (w["name"], best, lost))
        # While it is on cooldown it does nothing.
        e = g.hero()["energy"]
        if w["cast"] in ("now", "here") and g.get("cd[%d]" % w["slot"]) > 20:
            g.button(k)
            g.step(6)
            ok(g.hero()["energy"] >= e, w["name"] + " works twice")
        g.close()


@test
def heal_and_speed():
    g = Play()
    g("set_unit", id=g.hero()["id"], hp=40)
    g.step(2)
    g.press("Z")
    ok(g.hero()["hp"] >= 40 + 41, "Heal: %d" % g.hero()["hp"])
    ok(g.get("cdH") > 300, "Heal's cooldown")
    g.press("X")
    eq(g.get("dashT") > 60, True, "Speed")
    h = g.hero()
    g.go(h["x"], h["y"] + 500)
    g.step(60)
    fast = g.hero()["y"] - h["y"]
    g.step(60)
    h = g.hero()
    g.go(h["x"], h["y"] - 500)
    g.step(60)
    slow = h["y"] - g.hero()["y"]
    ok(fast > slow * 1.15, "fast %d, slow %d pixels" % (fast, slow))
    g.close()


@test
def menus():
    g = Play()
    for k, m in (("C", 2), ("1", 3), ("9", 2), ("2", 4), ("9", 2), ("9", 0), ("D", 5), ("9", 0)):
        g.button(k)
        g.step(4)
        eq(g.get("menu"), m, "menu after " + k)
    for k, m in (("C", 2), ("1", 2), ("9", 2)):
        g.press(k)
        eq(g.get("menu"), m, "menu after the key %s (numbers are no keys: the cards are clicked)" % k)
    g.close()


def take_card(g, card):
    """A draft with the card in the first place, taken."""
    g.poke("points", 1); g.step(8)
    g.poke("a1", card)
    g.button("T"); g.step(4)
    g.button("1"); g.step(4)
    eq(g.get("points"), 0, "the card is taken")


@test
def cards_of_weapons_and_abilities():
    """A weapon, an ability and a weapon level come as cards. The Gear card changes to what the hero has, for nothing, and to nothing else."""
    g = Play()
    first = g.get("c")
    g.purse(1000, 1000)
    for menu, items, name, card in (("1", range(len(WEAPONS)), "c", CARD_WEAPON), ("2", ABILITIES, "abil", CARD_ABILITY)):
        for n, i in enumerate(items):
            if name == "c" and i == first:
                continue
            g.button("C"); g.button(menu); g.button(str(n + 1)); g.step(4)
            ok(g.get(name) != i, "%s %d is not there yet" % (name, i))
            g.button("9"); g.button("9")
            take_card(g, card + n)
            eq(g.get(name), i, "the card puts it in the hand")
    g.button("C"); g.button("1"); g.button(str(first + 1)); g.step(4)
    eq((g.get("c"), g.get("menu")), (first, 0), "back to the first weapon")
    eq(g.purse(), (1000, 1000), "nothing was paid")
    d = g.get("wDmg")
    for n in range(1, 4):
        take_card(g, CARD_TUNE)
        eq(g.get("tune"), n, "a weapon level")
    ok(g.get("wDmg") > d, "it adds damage: %d, was %d" % (g.get("wDmg"), d))
    eq(g.get("wLv"), 1, "and opens an effect")
    g.close()


@test
def what_a_draft_offers():
    """The first card is something that the hero has, the third often a weapon or an ability, never one that it has. Three others cost more each time, and nothing when they can't be paid."""
    g = Play()
    g.poke("aug[%d]" % AUG["crit"], 2)
    g.poke("points", 1); g.step(8)
    g.button("T"); g.step(4)
    new, levels = 0, 0
    for n in range(24):
        g.poke("rrN", n % 3)
        g.purse(REROLL[0] * 9, REROLL[1] * 9)
        g.button("7"); g.step(4)
        a = [g.get("a%d" % i) for i in (1, 2, 3)]
        eq(len(set(a)), 3, "three different cards")
        ok(a[0] in (CARD_TUNE, AUG["crit"]), "the first is something it has: %d" % a[0])
        ok(a[1] < NORMAL, "an upgrade: %d" % a[1])
        ok(a[2] < NORMAL or a[2] >= CARD_WEAPON, "an upgrade or something new: %d" % a[2])
        ok(a[2] != CARD_WEAPON + g.get("c"), "not the weapon that it has")
        new += a[2] >= CARD_WEAPON; levels += a[0] == CARD_TUNE
    g.poke("tune", LEVEL_TOP)
    for _ in range(8):
        g.purse(99, 99); g.button("7"); g.step(4)
        eq(g.get("a1"), AUG["crit"], "no level past the last")
        g.poke("rrN", 0)
    ok(new > 5 and 4 < levels < 21, "new things %d, weapon levels %d of 24" % (new, levels))
    g.button("1"); g.step(4)
    g.poke("points", 1); g.step(8)
    eq(g.get("rrN"), 0, "a new draft starts cheap")
    g.button("T"); g.purse(100, 100); g.step(4)
    g.button("7"); g.step(4)
    eq(g.purse(), (100 - REROLL[0], 100 - REROLL[1]), "the first time")
    g.button("7"); g.step(4)
    eq(g.purse(), (100 - 3 * REROLL[0], 100 - 3 * REROLL[1]), "the second costs twice as much")
    g.purse(5, 5); g.step(30)
    a = [g.get("a%d" % i) for i in (1, 2, 3)]
    g.button("7"); g.step(4)
    eq((g.purse(), [g.get("a%d" % i) for i in (1, 2, 3)]), ((5, 5), a), "too poor")
    g.close()


@test
def beacon_repair():
    g = Play()
    g("set_unit", id=g.of(5, BEACON)[0]["id"], hp=500)
    g.purse(40, 0)
    g.button("F"); g.step(4)
    ok(g.of(5, BEACON)[0]["hp"] >= 795, "the repair")
    g.close()


@test
def beacon_on_the_minimap():
    """A row of Player 5's flyers at the bottom of the map, one for each tenth of the Beacon's health, which nothing hurts."""
    g = Play()
    g.step(20)
    bar = lambda: [u for u in g.of(4, rules.BARU)]
    eq(len(bar()), rules.BAR_N, "a full bar")
    ok(all(u["y"] > rules.SIZE - 100 for u in bar()), "at the bottom edge: %s" % [(u["x"], u["y"]) for u in bar()])
    b = g.of(5, BEACON)[0]
    g("set_unit", id=b["id"], hp=b["hp"] * 45 // 100)
    g.step(20)
    eq(len(bar()), (rules.BAR_N * 45 + 99) // 100, "less than half")
    ok(len(g.of(3, rules.BARU)) >= 1, "the day bar at the top")
    g.close()


@test
def a_stun_mine():
    """A stun mine burrows. An enemy that walks over it sets it off where it is, once, and the enemies there stop in a maelstrom. Left alone, it goes off after a minute."""
    g = Play()
    g.jump_near(CAMP[0] + 900, CAMP[1] + 500)
    g.step(10)
    h = g.hero()
    m = g.spawn(unit=rules.MINE, player=5, x=h["x"] - 250, y=h["y"])["ids"][0]
    g.step(90)              # it waits 60 frames before it burrows
    u = g.unit(m)
    eq(u["flags"] & 0x10, 0x10, "burrowed")
    ls = [i for k in range(5) for i in g.spawn(unit=LING, player=6, x=u["x"], y=u["y"] - 150 - 30 * k)["ids"]]
    ok(len(ls) >= 3, "zerglings to walk over it")
    for l in ls:
        g("order", id=l, x=u["x"], y=u["y"] + 300, order="move")
    for _ in range(30):
        g.step(4)
        if g.get("stunN") > 0:
            break
    ok(g.get("stunN") >= 1, "they stop")
    eq(g.of(5, rules.MINE), [], "it is gone")
    m = g.spawn(unit=rules.MINE, player=5, x=h["x"] - 250, y=h["y"] + 200)["ids"][0]
    g.step((rules.MINE_LIFE - 2) * rules.SEC)
    ok(g.unit(m) is not None, "still there before its time")
    g.step(4 * rules.SEC)
    eq(g.of(5, rules.MINE), [], "it goes off by itself")
    g.close()


@test
def the_alarm():
    """When the Beacon is hit away from the screen, a hidden flyer of Player 4 shoots the hidden one of Player 1 at the wreck, once, so the game warns as it does."""
    g = Play()
    g.jump(W["camp"][0] - 900, W["camp"][1]); g("view", x=W["camp"][0] - 900, y=W["camp"][1], center=True); g.step(30)
    eq(len(g.of(0, rules.ALARM)), 1, "the flyer at the wreck")
    s = g.of(3, rules.STRIKER)
    eq(len(s), 1, "the one that shoots")
    b = g.of(5, BEACON)[0]
    g("set_unit", id=b["id"], hp=b["hp"] - 200)
    g.step(2)
    eq(g.of(3, rules.STRIKER)[0]["order"], 10, "it shoots")
    g.step(20)
    ok(g.of(3, rules.STRIKER)[0]["order"] != 10, "once: it was hit, and the shooting stops")
    eq(g.of(0, rules.ALARM)[0]["hp"], 10000, "the flyer is whole again")
    g.close()


@test
def essence_and_draft():
    g = Play()
    g.jump(CAMP[0], CAMP[1] + 700)
    g.poke("bank", g.get("need") - 1)
    u = g.put(LING, 60)
    g("set_unit", id=u["id"], hp=1)
    g.step(40)
    eq(g.purse()[1], 0, "a kill gives no gas")
    eq(g.get("points"), 1, "a draft")
    g.step(10)
    a = [g.get("a%d" % i) for i in (1, 2, 3)]
    eq(len(set(a)), 3, "three different upgrades")
    g.button("T")
    g.step(4)
    eq(g.get("menu"), 1, "the draft is open")
    g.step(20)
    g.shot(os.path.join(os.path.dirname(MAP), "draft.png"))
    g.button("2")
    g.step(4)
    eq(g.get("aug[%d]" % a[1]), 1, "the upgrade")
    eq((g.get("points"), g.get("menu")), (0, 0), "the draft is done")
    g.close()


@test
def upgrades():
    """Each upgrade changes what it says."""
    g = Play()
    base = g.state("wDmg", "wCd", "wRng", "hMax", "sMax", "power")
    for k, field, up_ in (("dmg", "wDmg", 1), ("rate", "wCd", -1), ("range", "wRng", 1), ("vita", "hMax", 1), ("plate", "sMax", 1), ("amp", "power", 1)):
        g.poke("aug[%d]" % AUG[k], 3)
        g.command(2)
        g.step(3)
        ok((g.get(field) - base[field]) * up_ > 0, "%s: %s from %d to %d" % (k, field, base[field], g.get(field)))
    g.close()
    for k in ("siphon", "static", "over", "scav", "boom"):
        g = Play()
        g.poke("aug[%d]" % AUG[k], 5 if k != "boom" else 4)
        g.command(2)
        us = [g.put(LING, 60 + 8 * i, 10 * i) for i in range(4)] + [g.put(ULTRA, 90, -40)]
        g("set_unit", id=g.hero()["id"], hp=70)
        m, e = g.purse()
        g.step(90)
        gone = sum(g.unit(u["id"]) is None for u in us)
        print("   %-8s hp %s, %d of 5 dead, minerals +%d" % (k, (g.hero() or {}).get("hp"), gone, g.purse()[0] - m))
        ok(gone > 0, k)
        g.close()


@test
def synergy():
    for i, (n, a, b, _) in enumerate(SYNERGIES):
        g = Play()
        g.poke("aug[%d]" % AUG[a], 2)
        g.poke("aug[%d]" % AUG[b], 1)
        take_card(g, AUG[b])
        eq(g.get("syn[%d]" % i), 1, n)
        g.close()


@test
def the_day_goes_round():
    g = Play()
    g.phase(1)
    eq(g.get("phase"), 1, "dusk")
    g.phase(2)
    eq((g.get("phase"), g.get("night")), (2, 1), "night")
    for _ in range(30):
        g.step(20)
        g.command(2)
    ok(g.get("foeN") > 0 or g.get("kills") > 0, "the horde comes")
    g.phase(3)
    eq((g.get("phase"), g.get("night")), (3, 2), "dawn")
    ok(g.get("points") >= 1, "a draft for the night")
    g.step(DAWN + 12 * 24)
    eq(g.get("phase"), 0, "the next day")
    eq(len([u for u in g.units(6) if u["type"] != rules.CAGE]), 0, "the sun took the horde")
    ok(g.get("crateOn") == 1, "the supply drop of day 2")
    g.jump(g.get("crateX"), g.get("crateY"))
    g.step(12)
    eq(g.get("crateOn"), 0, "the crate is open")
    g.close()


@test
def light_and_dark():
    g = Play()
    sight = lambda: g("eud_read", addr=0x663238)["value"] >> 8 & 255       # units.dat: the sight range of unit type 1, the Ghost
    g.step(12)
    eq(sight(), 11, "by day the hero sees far")
    g.phase(2)
    g.step(12)
    eq(g.get("dark"), 0, "light at the Beacon")
    eq(sight(), 7, "at night less, also in a light")
    g.jump(W["nodes"][0] % 256 * 32, W["nodes"][0] // 256 * 32)
    x, y = g.hero()["x"], g.hero()["y"]
    g.step(16)
    eq(g.get("dark"), 1, "dark in the jungle")
    eq(sight(), 4, "and in the dark hardly anything")
    g.step(240)
    ok(g.get("dread") > 300, "the dark fills the hero")
    ok(g.get("bright") < 18, "the screen is dark")
    h = g.hero()
    g.put(LAMP, 90, 0, 5)
    g.step(240)
    eq((g.get("dark"), g.get("dread")), (0, 0), "a pylon makes light")
    g.close()


@test
def rewind():
    g = Play()
    g.poke("abil", SPELL["Rewind"])
    g.command(2)
    g.step(90)
    a = g.hero()
    g.go(a["x"] + 400, a["y"] + 60)
    g.step(60)
    b = g.hero()
    ok(b["x"] - a["x"] > 150, "the hero walked")
    g("set_unit", id=b["id"], hp=70)
    g.button("W")
    g.step(4)
    c = g.hero()
    ok(abs(c["x"] - a["x"]) < 60, "it is back at the old place: %d, %d, %d" % (a["x"], b["x"], c["x"]))
    ok(c["hp"] >= HERO_HP - 2, "with the old hit points")
    g.close()


@test
def stasis():
    g = Play()
    g("set_unit", id=g.hero()["id"], hp=12)
    g.step(4)
    ok(g.get("stasT") > 0, "it starts")
    u = [g.put(LING, 60, 20 * i) for i in range(4)]
    g.step(60)
    ok(g.hero() and g.hero()["hp"] > 20, "nothing hurts the hero")
    g.step(90)
    eq(g.get("stasT"), 0, "it ends")
    ok(g.get("stasCd") > 200 * SEC, "and it needs time")
    low = 100
    for _ in range(12):
        g.put(LING, 40, 0)
        g("set_unit", id=g.hero()["id"], hp=100)
        g.step(12)
        low = min(low, g.hero()["hp"])
    ok(low < 100, "the hero can be hurt again")
    g.close()


@test
def elites_jump():
    for dodge in (0, 1):
        g = Play()
        u = g.put(54, 220, 0)
        g("set_unit", id=g.hero()["id"], hp=HERO_HP)
        for _ in range(60):
            g.step(1)
            if g.get("leapW"):
                break
        ok(g.get("leapW") > 0, "it crouches")
        if dodge:
            h = g.hero()
            g.go(h["x"] - 300, h["y"])
        g.step(26)
        eq(g.get("bleedT") > 0, not dodge, "the hero bleeds, dodge %d" % dodge)
        if not dodge:
            h = g.hero()
            g.go(h["x"] + 200, h["y"])
            g.step(60)
            blood = lambda: [u for u in g.units(11) if u["type"] == BLOOD]
            ok(len(blood()) >= 2, "a trail of blood")
            g.button("Z")
            g.step(3)
            eq(g.get("bleedT"), 0, "Heal stops it")
            g.step(BLOOD_LIFE + 30)
            eq(blood(), [], "the blood fades")
            g.step(400)
        g.close()


@test
def wrath_of_aiur():
    """Kills fill it; when it is full, V burns every enemy around the hero, and it starts again."""
    g = Play()
    h = g.hero()
    zs = [g.put(LING, h["x"] + dx, h["y"] + dy, 6) for dx, dy in ((200, 0), (-200, 0), (0, 200), (0, -200), (150, 150), (-150, -150))]
    g.button("V")
    g.step(4)
    eq(len([u for u in g.units(6) if u["type"] == LING]), 6, "empty: nothing")
    g.poke("wrath", 40)
    g.step(4)
    g.button("V")
    g.step(6)
    eq([u for u in g.units(6) if u["type"] == LING and math.hypot(u["x"] - h["x"], u["y"] - h["y"]) < 300], [], "they burn")
    eq(g.get("wrath") <= 6, True, "it starts again: emptied, then a point for each of the six")
    g.step(200)
    g.close()


@test
def footsteps():
    """Grass under the feet while the hero walks, never the same sound twice in a row; quiet when it stands."""
    g = Play()
    h = g.hero()
    g.go(h["x"] + 600, h["y"])
    seen = []
    for _ in range(16):
        g.step(7)
        seen.append(g.get("stepL"))
    eq(all(a != b for a, b in zip(seen, seen[1:])), True, "never twice in a row: %s" % seen)
    ok(len(set(seen)) >= 4, "several sounds")
    g.go(g.hero()["x"], g.hero()["y"])
    g.step(60)
    t = g.get("stepL"), g.get("stepT")
    g.step(30)
    eq((g.get("stepL"), g.get("stepT") > 0), (t[0], t[1] > 0), "quiet when it stands")
    g.close()


@test
def sounds_near_the_camera():
    """The sounds of the world are heard only while the camera is on the hero or near it."""
    g = Play()
    h = g.hero()
    g("view", x=h["x"], y=h["y"], center=True)
    g.step(3)
    eq(g.get("camN"), 1, "the camera on the hero")
    g("view", x=h["x"] + 1400, y=h["y"], center=True)
    g.step(3)
    eq(g.get("camN"), 0, "the camera far away")
    g("view", x=h["x"] + 300, y=h["y"] - 150, center=True)
    g.step(3)
    eq(g.get("camN"), 1, "the hero at the edge of the screen")
    g.close()


@test
def the_jungle_stirs():
    """A day with nothing new for a while: a critter rustles out near the hero."""
    g = Play()
    g.jump(CAMP[0], CAMP[1] + 700)
    near = lambda: [u for u in g.units(11) if u["type"] == CRITTER and math.hypot(u["x"] - g.hero()["x"], u["y"] - g.hero()["y"]) < 650]
    for u in near():
        g("remove", id=u["id"])
    g.step(4 * rules.SEC)
    eq(len(near()), 0, "quiet")
    for _ in range(12):
        g.step(SEC)
        if near():
            break
    ok(near(), "something rustles")
    g.close()


@test
def critters():
    g = Play()
    g.jump(CAMP[0], CAMP[1] + 700)
    g.step(4)
    c = g.put(CRITTER, 130, 0, 11)
    e = g.get("score[0]")
    g.step(60)
    v = g.unit(c["id"])
    h = g.hero()
    ok(math.hypot(v["x"] - h["x"], v["y"] - h["y"]) > 170, "it flees")
    g.command(2)
    g.cast("E", v["x"], v["y"])
    g.step(50)
    v = g.unit(c["id"])
    g.go(v["x"], v["y"])
    for _ in range(30):
        g.step(6)
        if g.get("hunted"):
            break
    eq(g.get("hunted"), 1, "harvested")
    ok(g.get("score[0]") - e >= 22, "essence of the hunt")
    g.close()


def open_place(g, x, y):
    """Jumps there, kills the guards and stands on it."""
    g.jump(x, y + 60)
    for _ in range(60):
        g.step(10)
        g.command(2)
        for u in g.units(7) + g.units(6):
            if math.hypot(u["x"] - x, u["y"] - y) < 900:
                g("remove", id=u["id"])
    g.jump(x, y + 50)
    g.step(20)


@test
def rescue():
    g = Play()
    for i, p in enumerate(W["pois"][:5]):
        g.jump(p["x"], p["y"] + 60)
        g.step(40)
        ok(len(g.units(7)) > 5, "guards at " + COMPANIONS[i]["name"])
        open_place(g, p["x"], p["y"])
        eq(g.get("rescued"), i + 1, "rescued " + COMPANIONS[i]["name"])
        ok(g.of(5, COMPANIONS[i]["u"]), COMPANIONS[i]["name"] + " fights for you")
    g.jump(CAMP[0], CAMP[1] + 200)
    g.step(700)
    far = [u for u in g.units(5) if u["type"] in [c["u"] for c in COMPANIONS] and math.hypot(u["x"] - CAMP[0], u["y"] - CAMP[1]) > 900]
    print("   %d companions are still on the way" % len(far))
    g.close()


@test
def a_cage_holds_a_survivor():
    """Each survivor sits under a cage: the place opens when the cage is broken, not before."""
    g = Play()
    p = W["pois"][0]
    cages = [u for u in g.units(6) if u["type"] == rules.CAGE]
    eq(len(cages), sum(q["kind"] >= 11 for q in W["pois"]), "a cage for each survivor")
    cage = min(cages, key=lambda u: math.hypot(u["x"] - p["x"], u["y"] - p["y"]))
    ok(math.hypot(cage["x"] - p["x"], cage["y"] - p["y"]) < 48, "on the survivor: %s" % str(((cage["x"], cage["y"]), (p["x"], p["y"]))))
    g.jump(p["x"], p["y"] + 60)
    g.step(40)
    g.jump(p["x"] + 1200, p["y"])
    ok(g.unit(cage["id"]), "the guards are out, and the cage still stands")
    g("set_unit", id=cage["id"], hp=rules.CAGE_HP)
    for _ in range(3):
        for u in g.units(7) + g.units(6):
            if u["type"] != rules.CAGE and math.hypot(u["x"] - p["x"], u["y"] - p["y"]) < 900:
                g("remove", id=u["id"])
        g.step(10)
    g.jump(p["x"], p["y"] + 60)
    g.step(14)
    ok(g.unit(cage["id"]), "it stands")
    eq(g.get("rescued"), 0, "the cage holds")
    for _ in range(60):
        g.step(10)
        if g.get("rescued"):
            break
    ok(not g.unit(cage["id"]), "the hero breaks it %s" % str((g.unit(cage["id"]), g.hero())))
    eq(g.get("rescued"), 1, "and the survivor is free")
    g.close()


@test
def crates():
    g = Play()
    for i, p in enumerate(W["pois"][5:], 1):
        open_place(g, p["x"], p["y"])
        eq(g.get("poiN"), i, "crates open")
    print("  ", {n: g.get(n) for n in ["own[%d]" % i for i in range(8)] + ["ownAb[%d]" % i for i in ABILITIES]}, g.purse())
    g.close()


@test
def gates():
    g = Play()
    x, y = W["gates"][2]
    open_place(g, x, y + 20)
    eq(g.get("gateAt"), 2, "at the gate")
    g.purse(0, 0)
    g.button("R"); g.step(4)
    eq(g.get("gOn[2]"), 0, "a gate for nothing")
    g.purse(50, 20)
    g.button("R"); g.step(4)
    eq(g.get("gOn[2]"), 1, "the gate is awake")
    g.button("R"); g.step(6)
    eq(g.get("menu"), 6, "the travel menu")
    ok(any(t.startswith("Travel to") for t in card_texts(g).values()), "the travel buttons say %s" % card_texts(g))
    g.button("1")
    g.step(10)
    h = g.hero()
    ok(math.hypot(h["x"] - W["gates"][0][0], h["y"] - W["gates"][0][1]) < 160, "home")
    g.close()


@test
def nests():
    g = Play()
    n = next(u for u in g.units(7) if u["type"] == NEST["u"])
    g.jump_near(n["x"], n["y"])
    seen = 0
    for _ in range(25):
        g.step(10)
        g.command(2)
        seen = max(seen, len(g.units(6)))
    ok(seen > 0, "the nest spawns")
    g("set_unit", id=n["id"], hp=2) if g.unit(n["id"]) else None
    h = g.hero()
    for _ in range(30):
        g.step(10)
        g.command(2)
    eq(g.get("nestsDown"), 1, "the nest is gone")
    eq(g.get("nestN"), 4, "nests left")
    g.close()


@test
def death():
    g = Play()
    g.jump(CAMP[0] + 500, CAMP[1])
    g.step(4)
    g.purse(100, 40)
    h = g.hero()
    g("kill", id=h["id"])
    g.step(30)
    eq(g.purse(), (50, 20), "half is lost")
    g.step(8 * 24)
    ok(g.hero(), "the hero is back")
    eq(g.hero()["hp"], HERO_HP, "hit points")
    eq(g.purse(), (50, 20), "the pack does not come back on its own")
    g.jump(h["x"], h["y"] + 20)
    g.step(10)
    eq(g.purse(), (100, 40), "picked up again")
    g.close()


@test
def bosses():
    for i, b in enumerate(BOSSES, 1):
        g = Play(3)
        for a in ("alt1", "alt2"):
            g.poke(a, b.get("alt", 0))
        g.phase(2, night=b["night"])
        g.step(4)
        eq(g.get("bossK"), i, "boss of night %d" % b["night"])
        u = g.of(7, b["u"])
        eq(len(u), 1, b["name"])
        eq(g.get("bossMax"), b["hp"], "hit points")
        sp = 0
        for _ in range(190):
            if sp:
                break
            g.step(10)
            g.command(2)
            h, v = g.hero(), g.unit(u[0]["id"])
            if h and v and math.hypot(h["x"] - v["x"], h["y"] - v["y"]) < 300 and not sp:
                sp = 1
                g("view", x=(h["x"] + v["x"]) // 2, y=(h["y"] + v["y"]) // 2, center=True)
                g.step(8)
                g.shot(os.path.join(os.path.dirname(MAP), "boss%d.png" % i))
        ok(sp, b["name"] + " does not come")
        p = g.get("points")
        if g.unit(u[0]["id"]):
            g("kill", id=u[0]["id"])
        g.step(6)
        eq((g.get("bossK"), g.get("bossKills")), (0, 1), "the boss is down")
        ok(g.get("points") >= 2, "two drafts")
        g.close()


@test
def the_contact_watches():
    g = Play()
    g.phase(2, night=3)
    for _ in range(80):
        g.step(10)
        g.command(2)
        g.clear()
        if g.of(11, CONTACT):
            break
    u = g.of(11, CONTACT)
    eq(len(u), 1, "the contact")
    g("view", x=g.hero()["x"], y=g.hero()["y"], center=True)
    g.step(8)
    g.shot(os.path.join(os.path.dirname(MAP), "contact.png"))
    g.step(130)
    eq(len(g.of(11, CONTACT)), 0, "it is gone")
    g.close()


@test
def every_enemy():
    """Each enemy comes to the hero and does something."""
    for r in ROWS[1:]:
        if r["kind"] > 1:
            continue
        if r["u"] == DRONE:
            continue
        g = Play()
        g.jump(CAMP[0], CAMP[1] + 480)
        for i in range(1 if r["hp"] > 110 else 5):
            u = g.put(r["u"], 150, 40 + 20 * i)
        hp = HERO_HP
        hurt_ = 0
        for _ in range(26):
            g.step(10)
            h = g.hero()
            for v in g.units(6):            # it lives long enough to show what it does
                g("set_unit", id=v["id"], hp=r["hp"])
            if not h:
                hurt_ = 1
                break
            hurt_ = hurt_ or h["hp"] < hp - 1
            g("set_unit", id=h["id"], hp=HERO_HP)
        ok(hurt_ or r["dmg"] == 0, "%s does nothing" % r["names"][0])
        ok(g.get("kills") >= 0, "state")
        g.close()


@test
def drones_eat_buildings():
    g = Play()
    g.phase(2)
    g("kill", id=g.hero()["id"])
    g.step(30)
    g.spawn(unit=DRONE, player=6, x=CAMP[0], y=CAMP[1] + 420, count=3)
    g.step(240)
    ok(g.of(5, BEACON)[0]["hp"] < BEACON_HP, "the drones do nothing")
    g.close()


@test
def the_sky_mother_dives():
    """She flies over a turret to the hero, and to the Beacon when the hero is away."""
    g = Play(3)
    g.poke("alt2", 0)
    g.phase(2, night=7)
    g.step(4)
    u = g.of(7, BOSSES[1]["u"])[0]["id"]
    for k in range(4):
        g.spawn(unit=TURRET, player=5, x=CAMP[0] + (330, -330, 0, 0)[k], y=CAMP[1] + (0, 0, 330, -330)[k], count=1)
    ok(len(g.of(5, TURRET)) >= 2, "turrets stand")
    best = 9999
    for _ in range(90):
        g.step(12)
        g.command(2)
        h, v = g.hero(), g.unit(u)
        if h and v:
            best = min(best, math.hypot(h["x"] - v["x"], h["y"] - v["y"]))
    ok(best < 190, "she stays away: %d" % best)
    g.close()


@test
def no_hit_points_above_the_most():
    """A building with more than its most hit points freezes the game at the next hit: the engine looks for one more place for a fire."""
    g = Play(2)
    g.jump(CAMP[0] - 80, CAMP[1] + 300)
    g.step(5)
    kind, most = next((s[1], s[8]) for s in STRUCTURES if s[0] == "regen")
    h = g.hero()
    g.spawn(unit=kind, player=5, x=h["x"] - 46, y=h["y"] + 105, count=1)
    g.step(10)
    u = g.of(5, kind)[0]["id"]
    g.heal()
    g.cast("Q", h["x"] - 20, h["y"] + 110)
    hits = 0
    for _ in range(100):
        # As when the turret kills something in the cycle in which the hero's fire burns it.
        g("set_unit", id=u, bKillCount=most // 8 + 2)
        g.step(1)
        v = g.unit(u)
        ok(v and v["hp"] <= most, "the turret has %s of %d" % (v and v["hp"], most))
        hits += v["kills"] == most // 8 + 2
    ok(hits, "the fire did not burn it")
    g.close()


@test
def barrier_holds():
    """More than the 255 hit points of the game's shield. Half a hit point of each hit always goes through."""
    g = Play()
    g.poke("abil", SPELL["Kinetic Barrier"])
    g.poke("aug[%d]" % AUG["vita"], 4)
    g.command(2)
    g.step(30)
    g.button("W")
    g.step(6)
    full = g.hero()["hp"]
    g.spawn(unit=ULTRA, player=6, x=g.hero()["x"] + 60, y=g.hero()["y"], count=3)
    g.step(80)
    ok(g.hero() and g.hero()["hp"] >= full - 9, "the shield is thin: %s of %s" % (g.hero() and g.hero()["hp"], full))
    g.close()


@test
def same_ability_keeps_its_cooldown():
    g = Play()
    i = SPELL["Kinetic Barrier"]
    g.poke("abil", i)
    g.command(2)
    g.step(30)
    g.button("W")
    g.step(12)
    was = g.get("cd[1]")
    ok(was > 60, "the ability was cast: %d" % was)
    g.poke("ownAb[8]", 1)
    g.button("C"); g.button("2"); g.button(str(ABILITIES.index(8) + 1))
    eq(g.get("abil"), 8, "the other ability")
    ok(g.get("cd[1]") > was - 40, "the swap makes it ready: %d" % g.get("cd[1]"))
    g.close()


@test
def late_boss_makes_way():
    g = Play(3)
    g.poke("alt1", 0)
    g.phase(2, night=4)
    g.step(4)
    eq(g.get("bossK"), 1, "first boss")
    g.phase(2, night=10)
    g.step(6)
    eq((g.get("bossK"), len(g.of(7, BOSSES[0]["u"])), len(g.of(7, BOSSES[2]["u"]))), (3, 0, 1), "the last boss comes, the first one is gone")
    g.close()


@test
def slips_past_the_squad():
    """Units all around the hero do not hold it."""
    g = Play()
    g.jump(CAMP[0], CAMP[1] + 300)
    g.step(6)
    h = g.hero()
    for k in range(10):
        a = k * math.pi / 5
        g.spawn(unit=COMPANIONS[3]["u"], player=5, x=int(h["x"] + 26 * math.cos(a)), y=int(h["y"] + 26 * math.sin(a)), count=1)
    g.step(6)
    g.go(h["x"] + 260, h["y"])
    g.step(90)
    n = g.hero()
    ok(n["x"] - h["x"] > 150, "held: moved %d" % (n["x"] - h["x"]))
    g.close()


@test
def surge():
    for night, there in ((1, 1), (3, 1), (4, 0)):
        g = Play(3)
        g.phase(2, night=night)
        g.step(2)
        eq(g.get("surgeT") > 0, bool(there), "a surge in night %d" % night)
        if there:
            g.step(g.get("surgeT") - SURGE_WARN * SEC + 4)
            x, y = g.get("sgX"), g.get("sgY")
            ok(700 < max(abs(x - CAMP[0]), abs(y - CAMP[1])) < 1400, "the side is known: %d, %d" % (x, y))
            g.shot(os.path.join(os.path.dirname(MAP), "surge.png"))
            g.step(SURGE_WARN * SEC)
            n = sum(math.hypot(u["x"] - x, u["y"] - y) < 420 for u in g.units(6))
            ok(n >= 8, "the surge came: %d" % n)
        g.close()


@test
def corner_board():
    """The leaderboard in the corner: the hero's player alone, with the score of now, every player human again."""
    g = Play()
    rows = lambda: [int.from_bytes(bytes.fromhex(g("read", va=0x6CA6D8, size=64)["hex"])[i:i + 4], "little", signed=True) for i in range(0, 64, 8)]
    value = lambda: int.from_bytes(bytes.fromhex(g("read", va=0x6CA6DC, size=4)["hex"]), "little", signed=True)
    eq(rows(), [0] + [-1] * 7, "the rows")
    g.step(24)
    ok(value() > 0, "the number of the goal")
    eq([p["type"] for p in g("players")["players"]][:8], [2, 0, 0, 0, 0, 1, 1, 1], "the kinds of players")
    ok(len(BOARD_LABEL) <= 16, "the label fits beside a long score")
    g.poke("quest", 0)
    g.poke("phase", 0)
    was = value()
    g.jump(W["rocks"][0]["x"] + 60, W["rocks"][0]["y"] + 40)
    g.step(3)
    g.mine(0)
    g.step(130)
    g.jump(*W["camp"])
    g.step(40)
    ok(value() > 0 and value() == g.get("mined") or g.get("quest"), "what is mined: %d" % value())
    g.step(200)
    g.shot(os.path.join(os.path.dirname(MAP), "corner.png"))
    g.poke("points", 1)
    g.step(40)
    g.shot(os.path.join(os.path.dirname(MAP), "corner2.png"))
    eq(rows(), [0] + [-1] * 7, "the rows later")
    eq([p["type"] for p in g("players")["players"]][:8], [2, 0, 0, 0, 0, 1, 1, 1], "the kinds later")
    g.close()


@test
def win():
    g = Play()
    g.phase(2, night=10)
    g.step(5)
    g.poke("phT", 1)
    g.step(80)
    eq((g.get("over"), g.get("phase")), (0, 2), "the night waits for the boss")
    g("kill", id=g.of(7, BOSSES[2]["u"])[0]["id"])
    g.step(100)
    eq(g.get("over"), 1, "won")
    g.step(60)
    g.shot(os.path.join(os.path.dirname(MAP), "win.png"))
    g.step(20 * 24)
    s = g("status")
    ok(s["victory"] != 0 or s["eud_halted"] is False and not s["running"], "victory: %s" % s)
    g.close()


@test
def lose():
    g = Play()
    g("kill", id=g.of(5, BEACON)[0]["id"])
    g.step(10)
    eq(g.get("over"), 2, "lost")
    g.step(12 * 24)
    print("  ", g("status")["victory"])
    g.close()


@test
def long_run():
    """Two whole days with a hero that stands at the Beacon: no halt, no flood of units."""
    g = Play(1, seed=7)
    for _ in range(int((DAY * 2 + 70 * 24 * 2) / 50)):
        g.step(50)
        if g.get("points"):
            g.button("T"); g.button("1")
        if not g.hero():
            g.step(200)
    s = g("status")
    ok(not s["eud_halted"], "the triggers stopped")
    ok(len(g.units()) < 260, "%d units" % len(g.units()))
    print("  ", g.state("night", "phase", "kills", "beaconHp", "drafts", "over"))
    g.close()


def tip_text(g, i):
    """A text of the game's own table, as a tooltip shows it."""
    word = lambda a: g("eud_read", addr=a)["value"] & 0xFFFFFFFF
    raw = lambda a, n: b"".join(struct.pack("<I", word(x)) for x in range(a & ~3, a + n + 4, 4))[a & 3:][:n]
    texts = word(0x6D5A30)
    at = texts + struct.unpack("<H", raw(texts + 2 * i, 2))[0]
    return raw(at, 120)[2:].split(b"\0")[0].decode("utf-8", "replace")


def card_texts(g):
    """{place: the tooltip} of the command card, read from the game's own table of texts as StarCraft reads it."""
    word = lambda a: g("eud_read", addr=a)["value"] & 0xFFFFFFFF
    raw = lambda a, n: b"".join(struct.pack("<I", word(x)) for x in range(a & ~3, a + n + 4, 4))[a & 3:][:n]
    texts, out = word(0x6D5A30), {}
    for k in range(word(0x5187E8 + 12)):
        place, _, when, _, _, _, on, off = struct.unpack("<HHIIHHHH", raw(word(0x5187E8 + 16) + 20 * k, 20))
        if when != parts.HIDDEN:
            gray = when == parts.RESEARCHED
            at = texts + struct.unpack("<H", raw(texts + 2 * (off if gray else on), 2))[0]
            out[place] = raw(at, 150)[0 if gray else 2:].split(b"\0")[0].decode("utf-8", "replace").strip("\x01 ")    # an open button's first two bytes are not shown
    return out


@test
def buttons_say_what_they_do():
    g = Play()
    g.poke("points", 0)
    g.purse(100, 30)
    g.step(30)
    has = lambda want, menu: [ok(card.get(p, "").startswith(w), "%s, button %d says %r, not %r" % (menu, p, card.get(p), w)) for card in [card_texts(g)] for p, w in want.items()]
    has({2: "No ability yet", 3: "Stun (E)", 6: "Build (D)", 7: "Heal (Z)", 8: "Speed (X)", 9: "Gear (C)"}, "the first card")
    g.poke("points", 1)
    g.step(12)
    g.button("T")
    g.step(8)
    card = card_texts(g)
    for i in (1, 2, 3):
        ok(AUGMENTS[g.get("a%d" % i)][1] in card[i], "draft choice %d says %r" % (i, card[i]))
    has({7: "Three others", 9: "Back"}, "the draft")
    g.button("9")
    g.button("D")
    g.step(8)
    has({**{i + 1: "Build " + s[2] for i, s in enumerate(BUILD_ADDONS)}, 6: "Defenses", 7: "Deploy", 8: "Status", 9: "Back"}, "the build menu")
    g.button("9")
    g.button("C")
    g.step(30)
    has({1: "Weapons", 2: "Abilities", 3: "Feed", 9: "Back"}, "the gear menu")
    g.button("1")
    g.step(8)
    has({i + 1: w["name"] for i, w in enumerate(WEAPONS) if not g.get("own[%d]" % i)}, "the weapons")
    g.close()


@test
def the_first_weapon_is_a_click():
    for i, w in enumerate(START_WEAPONS):
        g = Game(MAP, 1)
        g.step(30)
        ok(card_texts(g)[i + 1].startswith(WEAPONS[w]["name"]), "button %d says %r" % (i + 1, card_texts(g)[i + 1]))
        g.button(SLOT_KEYS[i])
        g.step(5)
        eq((g.get("started"), g.get("c"), g.get("menu")), (1, w, 0), "started, weapon, menu after a click on button %d" % (i + 1))
        g.close()


@test
def cheats_in_the_deploy_menu():
    g = Play()
    g.poke("quest", OPEN_ALL)
    g.purse(0, 0)
    g.button("D"); g.step(4)
    g.button("7"); g.step(4)
    g.button("8"); g.step(4)
    eq(g.get("menu"), 9, "the cheats menu after D, Deploy, Cheats")
    g.button("1"); g.step(4)
    eq(g.purse(), (1000, 500), "minerals and gas from cheat 1")
    g.button("5"); g.step(4)
    ok(all(g.get("own[%d]" % i) for i in range(len(WEAPONS))), "all weapons from cheat 5")
    g.button("9"); g.step(4)
    eq(g.get("menu"), 5, "back to the build menu")
    g.close()


@test
def add_ons_show_their_work():
    """The add-ons that work by triggers show it: the tower all the time, Covert Ops at night."""
    g = Play()
    g.poke("quest", OPEN_ALL)
    b = g.of(5, BEACON)[0]
    ids = {k: g.spawn(unit=u, player=0, x=b["x"] + dx, y=b["y"] + 230, force=True)["ids"][0] for k, u, dx in (("tower", TOWER, 0), ("decoy", DECOY, 320))}

    def shown():
        on = [(p["x"], p["y"]) for p in g.of(0, SPARKLER)]
        at = {k: (g.unit(i)["x"], g.unit(i)["y"]) for k, i in ids.items()}
        return sorted(k for k, (x, y) in at.items() if any(abs(x - a) < 8 and abs(y - c) < 8 for a, c in on))
    g.step(60)
    eq(shown(), ["tower"], "by day: the tower")
    g.poke("phase", 2)
    g.step(48)
    eq(shown(), ["decoy", "tower"], "at night Covert Ops too")
    g("kill", id=ids.pop("tower"))
    g.step(60)
    eq(len(g.of(0, SPARKLER)), 1, "an add-on that fell leaves no picture")
    g.close()


def no_zerg(g, n):
    """n seconds without Zerg."""
    for _ in range(n):
        for z in g.units(6):
            g("kill", id=z["id"])
        g.step(24)


@test
def add_ons_from_the_start():
    """At the start of the game D is there, and its card has the add-ons, the only buildings."""
    g = Play()
    g.step(30)
    ok(card_texts(g).get(6, "").startswith("Build (D)"), "D on the first card: %s" % card_texts(g))
    g.button("D"); g.step(6)
    eq(g.get("menu"), 5, "the build card")
    card = card_texts(g)
    eq([card.get(p, "").split("\n")[0] for p in range(1, 8)], ["Build " + a[2] for a in BUILD_ADDONS] + ["Defenses", "Deploy"], "the add-ons, and no silo")
    g.button("6"); g.step(6)
    eq(g.get("menu"), 12, "the card of the defenses")
    card = card_texts(g)
    eq([card.get(p, "").split("\n")[0] for p in range(1, 5)], ["Build " + a[2] for a in DEFENSES], "the defenses")
    g.button("9"); g.step(4)
    eq(g.get("menu"), 5, "back to the build card")
    g.close()


@test
def zerg_go_for_the_worker():
    """Zerg that walk past a Ghost at work (mining) go for it; a click away ends the work, and the harvest bar goes."""
    g = Play()
    while g.hero() is None:
        g.step(12)
    i = min((i for i, q in enumerate(W["rocks"]) if q["kind"] == 1), key=lambda i: math.dist((W["rocks"][i]["x"], W["rocks"][i]["y"]), CAMP))
    r = W["rocks"][i]
    g.jump_near(r["x"], r["y"], 110)
    g.step(4)
    alone(g)
    g("select", ids=[g.hero()["id"]])
    g("right_click", x=r["x"], y=r["y"])
    for _ in range(90):
        g.step(1)
        alone(g)
    eq(g.get("rk"), i, "at work")
    h = g.hero()
    zs = [z for k in range(3) for z in g.spawn(unit=37, player=7, x=h["x"] - 250, y=h["y"] + 40 * k - 40).get("ids", [])]    # further than they look by themselves
    g.step(60)
    ok(all(g.unit(z) and g.unit(z)["order"] == 10 for z in zs), "they go for the Ghost: %s" % [(g.unit(z) or {}).get("order") for z in zs])
    g.step(60)
    ok(g.hero()["hp"] < h["hp"], "and bite: %d of %d" % (g.hero()["hp"], h["hp"]))
    for z in zs:
        g("remove", id=z)
    g("select", ids=[h["id"]])
    g("right_click", x=h["x"] + 30, y=h["y"] + 30)        # a short walk, that ends near the node
    g.step(6)
    eq(g.get("rk"), 99, "a click away ends the work")
    g.step(60)
    eq(g.get("rk"), 99, "and it does not begin again")
    ok(not any("\u25a0" in line for line in g("text")["lines"][-3:]), "and the harvest bar goes: %s" % g("text")["lines"][-3:])
    g.close()


@test
def med_tower():
    """In the Med Tower a Heal trains and heals the Ghost: whole, it comes out. With the Heal cancelled it comes out at once."""
    g = Play()
    b = g.of(5, BEACON)[0]
    no_zerg(g, 1)
    t = g.spawn(unit=TOWER, player=0, x=b["x"] + 200, y=b["y"] + 200, force=True)["ids"][0]
    no_zerg(g, 1)
    h = g.hero()["id"]
    for cancel in (False, True):
        g("set_unit", id=h, hp=20)
        g("select", ids=[h])
        g("right_click", target=t)
        for _ in range(6):
            no_zerg(g, 1)
            if g.hero() is None:
                break
        ok(g.hero() is None, "the Ghost goes in")
        no_zerg(g, 1)
        ok(g.get("medOn") == 1 and g.get("hpNow") > 20, "a Heal trains and heals: %d hit points" % g.get("hpNow"))
        if cancel:
            g("eud_write", addr=0x59CCA8 + 336 * t + 0x98, value=0xE400E4)         # the queue empty, as Esc (Cancel the Heal) leaves it
            g.step(16)
            ok(g.hero() is not None and g.get("hpNow") < g.get("hMax"), "cancelled: out at once, not whole")
        else:
            for _ in range(20):
                no_zerg(g, 1)
                if g.hero() is not None:
                    break
            ok(g.hero() is not None, "out again")
            eq(g.get("hpNow"), g.get("hMax"), "and whole")
        eq(g.get("medOn"), 0, "the tower heals no more")
        eq(len(g.of(0, HEAL_UNIT)), 0, "no Heal is left over")
    g.close()


@test
def machine_shop_upgrades():
    """The Machine Shop trains three upgrades: each does what it says, and the next one costs more."""
    g = Play()
    g.poke("quest", OPEN_ALL)
    b = g.of(5, BEACON)[0]
    s = g.spawn(unit=SHOP, player=0, x=b["x"] - 320, y=b["y"] + 260, force=True)["ids"][0]
    w = g.spawn(unit=WALL, player=5, x=b["x"] + 200, y=b["y"] + 260, force=True)["ids"][0]
    g.step(24)
    g("set_unit", id=w, hp=200)                    # (under a third it would burn down)
    top = g.get("hMax")
    for level in (1, 2):
        for k, u, v, name, *_ in UPGRADES:
            g.purse(1000, 1000)
            g("select", ids=[s])
            g("train", unit=u)
            no_zerg(g, 1)
            m, e = (c * (1 + level) // 2 for c in UP_COST[:2])
            eq(g.purse(), (1000 - m, 1000 - e), "%s %d is paid" % (name, level))
            no_zerg(g, UP_COST[2] + 2)
            eq(g.get(v), level, "%s is at level %d" % (name, level))
            eq(len(g.of(0, u)), 0, "and its unit is taken away")
    eq(g.get("hMax"), top + 30, "the suit gives hit points")
    ok(g.unit(w)["hp"] > 450, "the plating mends a wall and makes it stronger: %d" % g.unit(w)["hp"])
    g.close()


@test
def a_nuke():
    """The silo arms the game's own nuke, the Ghost launches it, and it kills what stands there. Then the Ghost is free again."""
    g = Play()
    g.poke("quest", OPEN_ALL)
    g.purse(1000, 1000)
    b = g.of(5, BEACON)[0]
    no_zerg(g, 1)
    g("select", ids=[g.hero()["id"]])
    g("build", unit=SILO, x=(b["x"] + 320) // 32, y=(b["y"] + 260) // 32, order=30)
    for _ in range(40):
        no_zerg(g, 1)
        if g.get("aSilo"):
            break
    eq(g.get("armedN"), 0, "an empty silo is not armed")
    g("select", ids=[g.of(0, SILO)[0]["id"]])
    g("train", unit=NUKE)
    no_zerg(g, NUKE_COST[2] + 3)
    eq(g.get("armedN"), 1, "the nuke is armed")
    x, y = b["x"] - 700, b["y"]
    zs = [i for dx in (-60, 60) for i in g.spawn(unit=NEST["u"], player=7, x=x + dx, y=y, force=True).get("ids", [])]      # (what walks would walk away)
    eq(len(zs), 2, "two targets")
    for z in zs:
        g("set_unit", id=z, hp=450)
    g("select", ids=[g.hero()["id"]])
    g("action", order=126, x=x, y=y)
    seen = set()
    for _ in range(40):
        no_zerg(g, 1)
        seen.add(g.hero()["order"])
        if not any(g.unit(z) for z in zs):
            break
    ok(129 in seen, "the Ghost guides it: %s" % sorted(seen))
    left = [z for z in zs if g.unit(z)]
    ok(not left, "the nuke kills what stands there: %d of %d left" % (len(left), len(zs)))
    eq(g.get("armedN"), 0, "the silo is empty again")
    h = g.hero()
    g.go(b["x"], b["y"] + 150)
    no_zerg(g, 4)
    n = g.hero()
    ok(abs(n["x"] - h["x"]) + abs(n["y"] - h["y"]) > 100, "and the Ghost walks on")
    ok(g.of(5, BEACON), "the Beacon stands")
    g.close()


@test
def new_places_to_search():
    """A crate that was opened comes back at another spot, and can be opened there."""
    g = Play()
    g.poke("quest", OPEN_ALL)
    i, p = next((i, p) for i, p in enumerate(W["pois"]) if p["kind"] == 1)
    g.jump(p["x"], p["y"])
    for _ in range(10):
        for z in g.units(6) + g.units(7):
            g("kill", id=z["id"])
        g.step(12)
        if g.get("pState[%d]" % i) == 2:
            break
    eq(g.get("pState[%d]" % i), 2, "a place is searched")
    was = {(c["x"], c["y"]) for c in g.units(11) if c["type"] == CRATE}
    for _ in range(PLACE_EVERY + 5):
        g.heal()
        no_zerg(g, 1)
        if g.get("freshN"):
            break
    eq(g.get("freshN"), 1, "a new place comes")
    eq(g.get("pState[%d]" % i), 0, "not yet searched")
    new = [c for c in g.units(11) if c["type"] == CRATE and (c["x"], c["y"]) not in was]
    eq(len(new), 1, "with a crate")
    g.jump(new[0]["x"], new[0]["y"])
    for _ in range(12):
        for z in g.units(6) + g.units(7):
            g("kill", id=z["id"])
        g.step(12)
        if g.get("pState[%d]" % i) == 2:
            break
    eq(g.get("pState[%d]" % i), 2, "which opens")
    g.close()


@test
def build_like_an_scv():
    """The Ghost builds an add-on as an SCV does: sparks on it while it works, a stop leaves it half built, and a right-click on it builds on."""
    g = Play()
    g.poke("quest", OPEN_ALL)
    g.purse(1000, 500)
    b = g.of(5, BEACON)[0]
    for z in g.units(6):
        g("kill", id=z["id"])
    g("select", ids=[g.hero()["id"]])
    g("build", unit=MILL, x=(b["x"] + 320) // 32, y=(b["y"] + 260) // 32, order=30)
    g.step(5 * 24)
    ok(len(g.of(5, SPARKLER)) == 1, "sparks on the add-on while the Ghost builds")
    g("select", ids=[g.hero()["id"]])
    g("action", order=1, x=b["x"], y=b["y"])
    g.step(24)
    t = g.of(0, MILL)[0]
    hp = g.unit(t["id"])["hp"]
    g.step(3 * 24)
    eq(g.unit(t["id"])["hp"], hp, "a stop leaves it half built")
    eq(len(g.of(5, SPARKLER)), 0, "with no sparks")
    g("select", ids=[g.hero()["id"]])
    g("right_click", target=t["id"])
    for _ in range(ADDON_TIME + 8):
        g.step(24)
        if g.get("aMill") == 1:
            break
    eq(g.get("aMill"), 1, "a right-click on it: the Ghost builds on, to the end")
    # Zerg that come hurt the Ghost at the work.
    g("select", ids=[g.hero()["id"]])
    g("build", unit=SHOP, x=(b["x"] - 320) // 32, y=(b["y"] + 260) // 32, order=30)
    for _ in range(30):
        g.step(12)
        if g.hero()["order"] == 33:
            break
    h = g.hero()
    for k in range(3):
        g.spawn(unit=37, player=6, x=h["x"] + 120, y=h["y"] + 20 * k)
    g.step(5 * 24)
    left = g.hero()["hp"] if g.hero() else 0            # (now and then they kill it)
    ok(left < h["hp"] - 30, "Zerg hurt the Ghost while it builds: %d to %d" % (h["hp"], left))
    g.close()


@test
def add_ons():
    """The Ghost builds six add-ons that stand alone, as an SCV builds: each with one use. The Comsat trains a scan, the Refinery gas."""
    g = Play()
    g.poke("quest", OPEN_ALL)
    g.purse(3000, 1000)
    b = g.of(5, BEACON)[0]
    spots = [(x, y) for y in (200, 330, 460, 590) for x in (-320, -110, 110, 320)]
    for a in ADDONS:
        while spots:
            dx, dy = spots.pop(0)
            for z in g.units(6):        # the first attack would pull the Ghost off its work
                g("kill", id=z["id"])
            g("select", ids=[g.hero()["id"]])
            g("build", unit=a[1], x=(b["x"] + dx) // 32, y=(b["y"] + dy) // 32, order=30)
            g.step(8 * 24)
            if [x for x in g.units(0) if x["type"] == a[1]]:
                break
        for _ in range(ADDON_TIME + 12):
            g.step(24)
            u = [x for x in g.units(0) if x["type"] == a[1]]
            if u and g.get(ADDON_VAR[a[0]]) == 1:
                break
        ok(u and g.get(ADDON_VAR[a[0]]) == 1, "the Ghost builds the %s" % a[2])
    ok(g.purse()[0] <= 3000 - sum(a[3] for a in ADDONS), "the add-ons cost: %d minerals left" % g.purse()[0])
    # The Med Tower: the Ghost goes in.
    t = g.of(0, TOWER)[0]
    g("set_unit", id=g.hero()["id"], hp=40)
    g("select", ids=[g.hero()["id"]])
    for z in g.units(6):
        g("kill", id=z["id"])
    g("right_click", target=t["id"])
    for _ in range(12):
        g.step(24)
        if g.hero() is None:
            break
    ok(g.hero() is None, "the Ghost is in the Med Tower")
    g("set_unit", id=t["id"], hp=60)               # near to falling: it lets the Ghost out (a tower that falls kills who is in it)
    g.step(48)
    ok(g.hero() is not None, "and comes out of a tower near to falling")
    # A scan: the Comsat trains it, and when it is done the nearest place not yet searched is shown.
    g.purse(500, 200)
    g("select", ids=[g.of(0, SCANNER)[0]["id"]])
    g("train", unit=SCAN_UNIT)
    g.step(24)
    eq(g.purse(), (500 - SCAN[0], 200 - SCAN[1]), "a scan is paid")
    g.step((SCAN[2] + 3) * 24)
    eq(g.get("scanN"), 1, "the scan finds a place")
    eq(len(g.of(0, SCAN_UNIT)), 0, "and is taken away")
    # A load of gas at the Refinery.
    g.purse(500, 0)
    g("select", ids=[g.of(0, MILL)[0]["id"]])
    g("train", unit=PROCESS_UNIT)
    g.step(24)
    eq(g.purse()[0], 500 - REFINE_M, "a load is paid")
    g.step((REFINE_T + 3) * 24)
    eq(g.purse()[1], REFINE_E, "and gas comes")
    g.close()

def count_of(g, type_, player=5):
    """How many the game counts of a unit type: also those that the tool does not list (sweeps, Map Revealers)."""
    return g("eud_read", addr=0x582324 + 48 * type_ + 4 * player)["value"]


@test
def floor_gun_trap():
    """The Ghost builds a Floor Gun Trap (the triggers swap the nearly built one for a finished one, or the game hangs), and it comes up and shoots the Zerg near it."""
    g = quiet_field()
    g.poke("quest", OPEN_ALL)
    g.purse(500, 200)
    g.jump_near(CAMP[0] + 700, CAMP[1] + 500)
    g.clear()
    h = g.hero()
    g("select", ids=[h["id"]])
    g("build", unit=TRAP, x=(h["x"] + 128) // 32, y=h["y"] // 32, order=30)
    for _ in range(ADDON_TIME + 10):
        g.step(24)
        if g.get("aTrap") == 1:
            break
    traps = g.of(0, TRAP)
    eq((len(traps), g.get("aTrap")), (1, 1), "one finished trap")
    cost = next(a for a in ADDONS if a[1] == TRAP)
    eq(g.purse(), (500 - cost[3], 200 - cost[4]), "the trap's cost")
    t = traps[0]
    z = [g.spawn(unit=37, player=6, x=t["x"] + dx, y=t["y"] + dy, force=True)["ids"][0] for dx, dy in ((90, 0), (100, 40))]
    orders, hurt = set(), False
    for _ in range(24):
        g.step(4)
        orders.add(g.unit(t["id"])["order"])
        hurt |= any(u is None or u["hp"] < 34 for u in (g.unit(i) for i in z))
    ok(19 in orders, "the trap attacks: orders %s" % sorted(orders))
    ok(hurt, "the Zerg near it are hit")
    g.close()


def deploy(g, i):
    """Deploy (D, then its button), and the gadget i: 1 emitter, 2 Interceptors, 3 barrage."""
    if g.get("menu") != 10:
        g.button("D")
        g.button("7")
    eq(g.get("menu"), 10, "the menu Deploy")
    g.button(str(i))


def quiet_field():
    g = Play()
    for u in g.units(6):
        g("remove", id=u["id"])
    return g


def refill(g, u, hp):
    """The unit must outlive the test."""
    g("eud_write", addr=0x59CCA8 + 336 * u["id"] + 8, value=256 * hp)


def films(g):
    """The picture units of films. (Drops of blood and flames are picture units too, but have a timer.)"""
    return [u for u in g.of(11, FRAME) if not g("eud_read", addr=0x59CCA8 + 336 * u["id"] + 0x110)["value"] & 0xFFFF]


@test
def psi_emitter():
    """It drags the Zerg to it, against their will, plays a film backwards and is gone after its time. Far from the Beacon: they would stop there."""
    near_it = {}
    for use in (True, False):
        g = quiet_field()
        g.jump_near(CAMP[0] + 700, CAMP[1] + 500)
        g.clear()
        h = g.hero()
        z = g.put(ULTRA, 230, 0)
        e = h["energy"]
        if use:
            deploy(g, 1)
            ok(g.hero()["energy"] < e - 30, "it costs energy")
            eq(len(g.of(11, EMITTER)), 1, "an emitter")
        g.go(h["x"] - 220, h["y"])
        film, close = [], 999
        for f in range(200):
            g.step()
            film += [g("eud_read", addr=0x59CCA8 + 336 * u["id"] + 0x20)["value"] >> 8 & 255 for u in films(g)[:1]]       # the newest: the one before it takes a frame to go
            u = g.unit(z["id"])
            close = min(close, abs(u["x"] - g.hero()["x"])) if f >= 60 else close      # the Ghost is there by then
            refill(g, z, 320)
            refill(g, g.hero(), 110)
        near_it[use] = close
        if use:
            frames = [film[0] // 8] + [b // 8 for a, b in zip(film, film[1:]) if a != b]
            ok(len(set(frames)) == 7 and sum(b == a - 1 or (a, b) == (4, 10) for a, b in zip(frames, frames[1:])) == len(frames) - 1, "the vortex runs backwards: %s" % frames[:20])
            g.step(70)
            eq((g.get("emT"), len(g.of(11, EMITTER)), len(films(g))), (0, 0, 0), "all of it is gone")
        g.close()
    ok(near_it[True] > 100 and near_it[False] < 60, "how close an Ultralisk gets to the Ghost, with and without: %s" % near_it)


@test
def interceptors():
    g = quiet_field()
    z = [g.put(HYDRA, 230, d) for d in (0, 50)]
    deploy(g, 2)
    most = 0
    for _ in range(14 * SEC // 4 + 6):
        g.step(4)
        most = max(most, len(g.of(0, INTERCEPTOR)))
        h = g.hero()
        g("eud_write", addr=0x59CCA8 + 336 * h["id"] + 8, value=256 * 110)
    eq(most, INTERCEPTORS, "Interceptors out")
    ok(not any(g.unit(u["id"]) and g.unit(u["id"])["type"] == HYDRA for u in z), "they are dead")
    eq((len(g.of(0, INTERCEPTOR)), len(g.of(0, CARRIER))), (0, 0), "all are gone after their time")
    g.close()


@test
def barrage():
    """Guns that nobody sees fire missiles that hurt more than the rifle alone, and nothing is left behind."""
    hurt = {}
    for use in (True, False):
        g = quiet_field()
        z = g.put(ULTRA, 230, 0)
        if use:
            deploy(g, 3)
        guns = hurt[use] = 0
        for _ in range(100):
            g.step()
            guns = max(guns, sum(count_of(g, u, 0) for u in GUN_UNITS))
            hurt[use] += 320 - g.unit(z["id"])["hp"]
            refill(g, z, 320)
        eq(guns >= 2, use, "guns: %d" % guns)
        eq((guns, count_of(g, SWEEP)), (4 if use else 0, 0), "four guns take turns, and are kept")
        g.close()
    ok(hurt[True] > 2 * hurt[False], "damage with and without: %s" % hurt)


@test
def barrage_spreads():
    """Each missile goes at another enemy."""
    hit = {}
    for use in (True, False):
        g = quiet_field()
        z = [g.put(ULTRA, dx, dy) for dx, dy in ((230, 0), (200, 150), (-220, 40), (0, -230))]
        if use:
            deploy(g, 3)
        hurt = hit[use] = [0] * 4
        for _ in range(100):
            g.step()
            for i, u in enumerate(z):
                hurt[i] += 320 - g.unit(u["id"])["hp"]
                refill(g, u, 320)
            refill(g, g.hero(), 110)
        g.close()
    ok(min(a - b for a, b in zip(hit[True], hit[False])) >= 20, "all four are hit more than by the rifle: %s" % hit)


@test
def gadgets_cool_down():
    g = quiet_field()
    deploy(g, 3)
    e = g.hero()["energy"]
    g.button("3")
    ok(g.hero()["energy"] >= e, "not twice in a row")
    g.button("9")
    eq(g.get("menu"), 5, "back to the add-ons")
    g.close()


def shoot(augs, foe=ULTRA, frames=300, dx=110, others=(), setup=None, health=300, weapon=1):
    """The hero shoots at one that does not die (it is made whole each time) with the upgrades augs. The damage to it, to the others, and the game."""
    g = Play(weapon)
    g.jump_near(CAMP[0] + 700, CAMP[1] + 500)
    g.clear()
    for k, n in augs.items():
        g.poke("aug[%d]" % AUG[k], n)
    if setup:
        setup(g)
    g.command(2)
    g.step(4)
    u = g.put(foe, dx)
    more = [g.put(foe, x, y) for x, y in others]
    hurt, side = 0, 0
    for _ in range(frames):
        for v in [u] + more:
            if g.unit(v["id"]) and g.unit(v["id"])["type"] == foe:
                g("set_unit", id=v["id"], hp=health)
        g("set_unit", id=g.hero()["id"], hp=119)
        g.step(1)
        v = g.unit(u["id"])
        hurt += health - (v["hp"] if v and v["type"] == foe else 0)
        side += sum(health - (w["hp"] if w and w["type"] == foe else 0) for w in (g.unit(m["id"]) for m in more))
    return hurt, side, g


@test
def upgrades_of_a_shot():
    """Critical hits, fire, jumps, first shots, big game: each hurts more than the bare rifle. Cold slows and freezes."""
    base, _, g = shoot({}, health=320)
    g.close()
    for k, n, least in (("crit", 5, 1.3), ("burn", 5, 1.2), ("ambush", 4, 1.2)):
        hurt, _, g = shoot({k: n}, health=320)
        print("  ", k, hurt, "bare", base, g.get("critsN"))
        ok(hurt > base * least, "%s hurts more: %d, bare %d" % (k, hurt, base))
        g.close()
    plain, one_, g = shoot({}, others=((170, 60), (170, -60)))
    g.close()
    _, jump, g = shoot({"chain": 4}, others=((170, 60), (170, -60)))
    ok(jump > one_ + 60, "Arc Rounds hurt the others: %d, bare %d" % (jump, one_))
    g.close()
    g = Play()
    g.jump_near(CAMP[0] + 700, CAMP[1] + 500)
    g.clear()
    g.poke("aug[%d]" % AUG["chill"], 4)
    g.command(2)
    u, froze, slow, step, at = g.put(ULTRA, 220), 0, 0, 0, None
    for _ in range(300):
        g("set_unit", id=u["id"], hp=300)
        g("set_unit", id=g.hero()["id"], hp=119)
        g.step(1)
        cold = g("eud_read", addr=0x59CCA8 + 336 * u["id"] + 0x124)["value"] & 255
        slow += (g("eud_read", addr=0x59CCA8 + 336 * u["id"] + 0x114)["value"] >> 16 & 255) > 0
        v = g.unit(u["id"])
        step += froze > 3 and cold > 0 and at is not None and (v["x"], v["y"]) != at
        froze, at = froze + (cold > 0), (v["x"], v["y"])
    print("   frames slowed %d, frozen %d, steps while frozen %d" % (slow, froze, step))
    ok(slow > 100 and froze > 20, "Cryo Rounds slow and freeze it")
    ok(step < froze * 2 // 5, "a frozen one hardly walks: %d of %d frames" % (step, froze))
    g.close()


@test
def executioner_and_the_raised():
    """A weak enemy dies at a shot. Some of the hero's kills rise as its own, follow it and fall after their time."""
    dead = {}
    for n in (0, 4):
        g = quiet_field()
        g.jump_near(CAMP[0] + 700, CAMP[1] + 500)
        g.clear()
        g.poke("aug[%d]" % AUG["exec"], n)
        g.command(2)
        u = g.put(ULTRA, 110)
        g("set_unit", id=u["id"], hp=80)
        first = g.get("shots")
        while g.get("shots") < first + 2 and g.get("deadT") == 0:
            g.step(1)
        g.step(2)
        v = g.unit(u["id"])
        dead[n] = not v or v["type"] != ULTRA or v["order"] == 0
        g.close()
    eq(dead, {0: False, 4: True}, "one with a quarter of its health left is dead after two shots, with and without Executioner")
    g = quiet_field()
    g.jump_near(CAMP[0] + 700, CAMP[1] + 500)
    g.clear()
    g.poke("aug[%d]" % AUG["raise"], 5)
    g.poke("aug[%d]" % AUG["brood"], 1)
    g.command(2)
    eq(g.get("raiseP"), 45, "in 100 kills")
    most = 0
    for k in range(14):
        g.put(LING, 100, 20 * (k % 3))
        for _ in range(4):
            g("set_unit", id=g.hero()["id"], hp=119)
            g.step(8)
        most = max(most, len(g.of(0, BROOD)) + len(g.of(0, HYDRA)))
    ok(g.get("raiseN") >= 2 and most >= 2, "Zerg rise: %d, at once %d" % (g.get("raiseN"), most))
    ok(len(g.of(0, HYDRA)) >= 1, "as Hydralisks, with Broodmother")
    g.aim(g.hero()["x"], g.hero()["y"]); g.shot(os.path.join(os.path.dirname(MAP), "raised.png"))
    for _ in range(RAISE_T + 10 + 3):          # 10 more: the mastery of Parasite Rounds
        g.clear()
        g.step(24)
    eq(len(g.of(0, BROOD)) + len(g.of(0, HYDRA)), 0, "after %d seconds they fall" % (RAISE_T + 10))
    g.close()


@test
def effects_are_drawn():
    """An effect is a Scanner Sweep that Create Unit has to make: without its availability flag, nothing shows."""
    from PIL import Image
    g = quiet_field()
    g.jump_near(CAMP[0] + 700, CAMP[1] + 500)
    g.step(20)
    h = g.hero()
    g.aim(h["x"] + 80, h["y"])
    f = os.path.join(os.path.dirname(MAP), "effect.png")
    look = lambda: (g.shot(f), Image.open(f).convert("RGB").crop((290, 180, 360, 230)).tobytes())[1]
    was = look()
    g("set_deaths", player=10, unit=93, value=FX["bolt"])
    g.step(4)
    ok(look() != was, "a bolt beside the hero")
    g.close()


@test
def paths_and_ranks():
    """After the first night T opens the paths. Each does what it says, and its deed makes it stronger."""
    def take(i, setup=None):
        g = quiet_field()
        g.phase(3, 1)
        g.poke("phT", 1)
        g.step(4)
        eq(g.get("pathN"), 1, "a path waits after the first night")
        g.button("T"); g.step(4)
        eq(g.get("menu"), 11, "T opens the paths")
        card = card_texts(g)
        eq([card.get(p, "").split("\n")[0] for p in range(1, 9)], [p["name"] for p in PATHS if p], "the card")
        g.button(str(i)); g.step(8)
        eq((g.get("path"), g.get("rank"), g.get("menu"), g.get("pathN")), (i, 1, 0, 0), "the path of the " + PATHS[i]["name"])
        return g
    was = {}
    g = quiet_field(); g.phase(3, 1); g.poke("phT", 1); g.step(4); g.command(2)
    for n in ("critP", "gunM", "squadM", "milCap", "raiseP"):
        was[n] = g.get(n)
    g.close()
    for k, n in (("deadeye", "critP"), ("smith", "gunM"), ("captain", "squadM"), ("captain", "milCap"), ("hive", "raiseP")):
        g = take(PATH[k])
        g.command(2)
        one_ = g.get(n)
        g.poke("rank", 3); g.command(2); g.step(2)
        ok(was[n] < one_ < g.get(n), "%s, %s: none %d, rank I %d, rank III %d" % (k, n, was[n], one_, g.get(n)))
        g.close()
    g = take(PATH["psion"])
    g.shot(os.path.join(os.path.dirname(MAP), "path.png"))
    drafts = g.get("points")
    g.poke("path", PATH["digger"])
    g.step(30)
    eq(g.get("deedA"), PATHS[PATH["digger"]]["at"][0], "what the next rank needs")
    i = next(i for i, q in enumerate(W["rocks"]) if q["kind"] == 1)
    g.poke("path", PATH["smith"])
    b = g.of(5, BEACON)[0]
    for k in range(PATHS[PATH["smith"]]["at"][0]):
        g.spawn(unit=SCANNER, player=0, x=b["x"] - 300 + 130 * k, y=b["y"] + 300, force=True)
    g.step(60)
    eq((g.get("rank"), g.get("points")), (2, drafts + 1), "five buildings: the second rank, and a draft")
    g.close()


@test
def the_beacon_of_a_warden_strikes():
    g = quiet_field()
    g.poke("path", PATH["warden"]); g.poke("rank", 3)
    g.jump(CAMP[0], CAMP[1] + 900)
    g.clear()
    z = g.spawn(unit=ULTRA, player=6, x=CAMP[0] + 380, y=CAMP[1], force=True)["ids"][0]
    g.step(40)
    ok(g.unit(z)["hp"] < 320, "the Beacon strikes what is near it: %d" % g.unit(z)["hp"])
    g.close()


@test
def omens_of_the_night():
    """Each omen does what it says, by night only, and is told in the morning."""
    def night(k, n=5):
        g = Play()
        g.phase(0, n)
        for i in range(1, len(OMENS)):
            g.poke("omOn[%d]" % i, int(k is not None and i == OMEN[k]))
        g.poke("omen", OMEN[k] if k else 0)
        g.phase(2)
        g.clear()
        return g
    def watch(g, sec, far=True):
        """What the horde sends in that time: types and where each was first seen."""
        seen = {}
        for _ in range(sec * 3):
            g("set_unit", id=g.hero()["id"], hp=100) if g.hero() else None
            g.step(8)
            for u in g.units(6):
                if u["type"] != rules.CAGE and u["order"] != 0:
                    seen.setdefault(u["id"], (u["type"], math.hypot(u["x"] - CAMP[0], u["y"] - CAMP[1])))
        return list(seen.values())
    g = night(None); hp = g.get("hpM"); plain = watch(g, 24); g.close()
    g = night("swarm")
    ok(g.get("hpM") < hp * .65, "the swarm is weaker: %d, not %d" % (g.get("hpM"), hp))
    many = watch(g, 24)
    ok(len(many) > len(plain) * 1.3, "and more: %d, not %d" % (len(many), len(plain)))
    g.close()
    g = night("raid"); seen = watch(g, 24)
    ok(sum(t in (ZEALOT, DRAGOON) for t, d in seen) >= 3, "Protoss come: %s" % sorted(t for t, d in seen))
    g.aim(*[g.units(6)[0][k] for k in "xy"]); g.shot(os.path.join(os.path.dirname(MAP), "raid.png"))
    g.close()
    g = night("wings"); seen = watch(g, 24)
    ok(sum(t in (MUTA, GUARD, QUEEN) for t, d in seen) > len(seen) * .4, "most fly: %s" % sorted(t for t, d in seen))
    g.close()
    g = night("below"); g.jump(CAMP[0], CAMP[1] + 1500); seen = watch(g, 24)
    ok(sum(d < 520 for t, d in seen) >= 3, "they come up near the Beacon: %s" % sorted(int(d) for t, d in seen))
    g.close()
    g = night("long"); g.jump(CAMP[0], CAMP[1] + 360); g.step(20)
    eq(g.get("dark"), 1, "360 from the Beacon it is dark in the long dark")
    g.close()
    g = night(None); g.jump(CAMP[0], CAMP[1] + 360); g.step(20)
    eq(g.get("dark"), 0, "and light in another night")
    g.close()
    armor = lambda g: g("eud_read", addr=0x65FEC8 + LING - LING % 4)["value"] >> 8 * (LING % 4) & 255
    a, b = night(None), night("hide")
    ok(armor(b) >= armor(a) + 3, "a thicker hide: %d, not %d" % (armor(b), armor(a)))
    b.phase(3); b.step(4)
    ok(armor(b) <= armor(a), "gone at dawn")
    a.close(); b.close()


@test
def a_dared_night():
    """Gear, Dare: a second omen. Survived, it gives a draft on top."""
    g = Play()
    g.phase(0, 3)
    g.step(8)
    g.button("C"); g.step(4)
    g.button("7"); g.step(6)
    eq(g.get("dareN"), 1, "dared")
    ok(g.get("omen2") > 0 and g.get("omen2") != g.get("omen"), "a second omen: %d and %d" % (g.get("omen"), g.get("omen2")))
    g.button("9")
    g.phase(2); g.step(10)
    p = g.get("points")
    g.poke("phT", 1); g.step(6)
    eq((g.get("points") - p, g.get("dareN"), g.get("dared")), (2, 0, 1), "at dawn: two drafts, not one")
    g.close()


@test
def defenses():
    """The Arc Tower strikes several, the Missile Turret only what flies, and the Barracks trains militia up to its room."""
    g = quiet_field()
    g.jump(CAMP[0], CAMP[1] + 1500)
    g.clear()
    x, y = CAMP[0] + 700, CAMP[1] + 500
    tower = g.spawn(unit=ARC, player=0, x=x, y=y, force=True)["ids"][0]
    z = [g.spawn(unit=ULTRA, player=6, x=x + 120, y=y + d, force=True)["ids"][0] for d in (-50, 60)]
    g.aim(x + 60, y); g.step(37); g.shot(os.path.join(os.path.dirname(MAP), "arc.png")); g.step(50)
    ok(all(g.unit(i)["hp"] < 320 for i in z), "lightning on both: %s" % [g.unit(i)["hp"] for i in z])
    for i in z + [tower]:
        g("remove", id=i)
    g.spawn(unit=TURRET, player=0, x=x, y=y, force=True)
    a = g.spawn(unit=GUARD, player=6, x=x + 200, y=y, force=True)["ids"][0]
    b = g.spawn(unit=ULTRA, player=6, x=x - 200, y=y, force=True)["ids"][0]
    g.step(100)
    ok(g.unit(a) is None or g.unit(a)["hp"] < 120, "the turret hits what flies")
    ok(g.unit(b)["hp"] == 320, "and not what walks")
    g.clear()
    c = g.spawn(unit=BARRACKS, player=0, x=CAMP[0] + 350, y=CAMP[1] + 200, force=True)["ids"][0]
    g.purse(1000, 100)
    g.step(30)
    for _ in range(3):
        for _ in range(2):
            g("select", ids=[c]); g("train", unit=MILITIA); g.step(4)
        for _ in range(MILITIA_COST[2] * 2 + 2):
            g.clear(); g.step(24)
    eq(len(g.of(0, MILITIA)), MILITIA_MOST, "militia, as many as there is room for")
    eq(g.purse()[0], 1000 - MILITIA_MOST * MILITIA_COST[0], "paid")
    m = g.of(0, MILITIA)[0]
    u = g.spawn(unit=LING, player=6, x=m["x"] + 90, y=m["y"] + 40, force=True)["ids"][0]
    g.aim(m["x"], m["y"]); g.shot(os.path.join(os.path.dirname(MAP), "militia.png"))
    for _ in range(12):
        g.step(6)
        v = g.unit(u)
        if v is None or v["type"] != LING or math.hypot(v["x"] - m["x"], v["y"] - m["y"]) > 400:        # (its place among the units can have a new one)
            break
    else:
        ok(False, "they shoot what comes")
    g.close()


@test
def brood_carriers():
    """It flies to the Beacon and drops a pack there. Shot down on the way, it drops nothing."""
    for shot in (False, True):
        g = quiet_field()
        g.jump(CAMP[0], CAMP[1] + 1500)
        g.phase(2, 4)
        g.clear()
        u = g.spawn(unit=LORD, player=6, x=CAMP[0] + 420, y=CAMP[1], force=True)["ids"][0]
        lings = near_it = 0
        for k in range(120):
            if shot and k == 3:
                g("kill", id=u)
            for z in g.units(6):
                if z["type"] == LING and math.hypot(z["x"] - CAMP[0], z["y"] - CAMP[1]) < 260:
                    lings += 1
            for z in g.units(6):
                if z["type"] not in (LORD, rules.CAGE):
                    g("remove", id=z["id"])
            v = g.unit(u)
            if v and v["type"] == LORD:
                near_it = v["x"] - CAMP[0]
            g.step(6)
        ok(lings >= 5 if not shot else lings == 0, "Zerglings at the Beacon: %d, shot down: %s, the carrier came to %d" % (lings, shot, near_it))
        g.close()


@test
def endless_nights():
    """After the last night T stays: the night after it comes, and worse."""
    g = Play()
    g.phase(2, night=NIGHTS)
    g.step(5)
    hp = g.get("hpM")
    g("kill", id=g.of(7, BOSSES[2]["u"])[0]["id"])
    g.poke("phT", 1)
    g.step(90)
    eq(g.get("over"), 1, "won")
    g.press("T")
    g.step(20)
    eq((g.get("over"), g.get("night")), (0, NIGHTS + 1), "the game goes on")
    ok(g.get("hpM") > hp, "a stronger horde: %d, was %d" % (g.get("hpM"), hp))
    g.phase(2, night=NIGHTS + 3)
    g.step(6)
    ok(g.get("bossK") > 0 and g.get("bossMax") > 9000, "a boss again: %d with %d" % (g.get("bossK"), g.get("bossMax")))
    ok(not g("status")["eud_halted"], "the triggers run")
    g.close()


@test
def how_hard():
    """The second row of the first card: Easy, Normal, Nightmare."""
    hp = {}
    for i, t in enumerate(THREATS):
        g = Game(MAP, 1)
        g.step(30)
        ok(card_texts(g)[4 + i].startswith(t[0]), "button %d says %r" % (4 + i, card_texts(g)[4 + i]))
        if i != 1:
            g.button(str(4 + i))
        if i == 2:
            g.step(14); g.shot(os.path.join(os.path.dirname(MAP), "threat.png"))
        g.begin(1)
        hp[i] = g.get("hpM")
        g.close()
    eq(hp, {i: t[1] for i, t in enumerate(THREATS)}, "the horde's hit points on the first night")


@test
def blink_strike():
    """It takes the hero to the point and hurts who stands there."""
    g = quiet_field()
    g.jump_near(CAMP[0] + 700, CAMP[1] + 500)
    g.clear()
    g.poke("abil", SPELL["Blink Strike"])
    g.command(2)
    g.step(30)
    h = g.hero()
    u = g.put(ULTRA, 200, 40)
    g.cast("W", h["x"] + 200, h["y"])
    far = 0
    for _ in range(40):
        g.step(1)
        far = max(far, math.hypot(g.hero()["x"] - h["x"], g.hero()["y"] - h["y"]))
    ok(far > 120, "the hero jumps: %d pixels" % far)
    ok(g.unit(u["id"])["hp"] < 300, "and strikes: %d" % g.unit(u["id"])["hp"])
    ok(g.get("cd[1]") > 0, "a cooldown")
    g.close()


def one(f):
    try:
        f()
        return f.__name__, None
    except Exception as e:
        return f.__name__, "%s\n%s" % (e, "".join(traceback.format_tb(e.__traceback__)[-2:]) if not isinstance(e, AssertionError) else "")


def byte(g, u, at):
    a = 0x59CCA8 + 336 * u["id"] + at
    return g("eud_read", addr=a & ~3)["value"] >> 8 * (a & 3) & 255


STUNNED, SLOWED, KILLS = 0x124, 0x116, 0x8F


def fight(weapon, tune, foe=ULTRA, frames=240, dx=110, others=(), setup=None, health=300):
    """The weapon at a level of tuning against some that do not die. What happened to the target and to the others."""
    r = dict(hurt=0, side=0, stun=0, slow=0, burn=0, far=0, flames=0)

    def prepare(g):
        g.poke("c", [w["key"] for w in WEAPONS].index(weapon))
        g.poke("tune", tune)
        if setup:
            setup(g)
    g = Play()
    g.jump_near(CAMP[0] + 700, CAMP[1] + 500)
    g.clear()
    prepare(g)
    g.command(2)
    g.step(4)
    u = g.put(foe, dx)
    more = [g.put(foe, x, y) for x, y in others]
    r["damage"] = g.get("wDmg")
    for _ in range(frames):
        for v in [u] + more:
            if g.unit(v["id"]) and g.unit(v["id"])["type"] == foe:
                g("set_unit", id=v["id"], hp=health)
        g("set_unit", id=g.hero()["id"], hp=119)
        g.step(1)
        v, h = g.unit(u["id"]), g.hero()
        r["hurt"] += health - v["hp"]
        r["side"] += sum(health - w["hp"] for w in (g.unit(m["id"]) for m in more))
        r["stun"] += byte(g, u, STUNNED) > 0
        r["slow"] += byte(g, u, SLOWED) > 0
        r["burn"] += byte(g, u, KILLS) > 0
        r["far"] = max(r["far"], abs(v["x"] - h["x"]), abs(v["y"] - h["y"]))
        r["flames"] = max(r["flames"], len(g.of(11, FRAME)))
    r["throws"] = g.get("knN")
    return r, g


@test
def levels_open_effects():
    """At Mk 2, 4 and 7 each weapon gets an effect. What each does to a target and to a crowd; below its level it does not."""
    crowd_ = ((130, 40), (130, -40))
    want = dict(rail=("throws", "stun", None), riot=("burn", None, "slow"), arc=("stun", None, None), acid=("slow", None, None), storm=("stun", "throws", "burn"),
                demo=("throws", "burn", "stun"), twin=("throws", "stun", None), snare=("stun", None, None))
    for k, effects_ in want.items():
        rows = []
        for tune in (0,) + LEVELS:
            r, g = fight(k, tune, others=crowd_)
            eq(g.get("wLv"), sum(tune >= n for n in LEVELS), "effects open at Mk %d" % tune)
            g.close()
            rows.append(r)
            print("  ", k, tune, r)
        for i, what in enumerate(effects_, 1):
            if what:
                ok(rows[i][what] > 0, "%s Mk %d: %s" % (k, LEVELS[i - 1], what))
                eq(rows[i - 1][what], 0, "%s below Mk %d: no %s" % (k, LEVELS[i - 1], what))
        ok(all(b["hurt"] + b["side"] > .8 * (a["hurt"] + a["side"]) for a, b in zip(rows, rows[1:])), "%s: no level makes it weaker: %s" % (k, [a["hurt"] + a["side"] for a in rows]))


@test
def fire_drains():
    """One that burns loses health with nobody shooting at it, and goes out."""
    r, g = fight("riot", 2, frames=60)
    u = g.of(6, ULTRA)[0]
    ok(r["flames"] > 0, "flames on it")
    h = g.hero()
    g.jump(CAMP[0], CAMP[1] + 150)
    hp = [g.unit(u["id"])["hp"]]
    for _ in range(12):
        g.step(12)
        hp.append(g.unit(u["id"])["hp"])
    print("   ", hp)
    ok(hp[0] - hp[4] >= 4, "it drains: %s" % hp)
    eq(byte(g, u, KILLS), 0, "it goes out")
    g.close()


@test
def thrown_onto_free_ground():
    """A throw moves a small enemy away from the hero, never onto ground where it can not walk, and it comes back."""
    g = Play()
    free = lambda x, y: g.world["walk"][y // 32 * 8 + x // 32 // 24] >> x // 32 % 24 & 1
    spots = [(x * 32 + 16, y * 32 + 16) for y in range(60, 130) for x in range(60, 130) if free(x * 32, y * 32) and free(x * 32 - 96, y * 32) and free(x * 32 - 32, y * 32) and free(x * 32 - 64, y * 32) and not free(x * 32 + 32, y * 32)]
    g.poke("c", 0)
    g.poke("tune", 2)
    far_, bad = 0, 0
    for x, y in spots[::max(1, len(spots) // 8)]:
        g.jump(x - 90, y)
        g.clear()
        g.command(2)
        r = g.spawn(unit=HYDRA, player=6, x=x - 10, y=y)
        if not r.get("ids"):
            continue
        i = r["ids"][0]
        for _ in range(90):
            v = g.unit(i)
            if not v or v["type"] != HYDRA:
                break
            g("set_unit", id=i, hp=50)
            g("set_unit", id=g.hero()["id"], hp=119)
            g.step(1)
            v = g.unit(i)
            if v and v["type"] == HYDRA:
                bad += not free(v["x"], v["y"])
    print("    throws", g.get("knN"), "frames on closed ground", bad)
    ok(g.get("knN") > 5, "they are thrown")
    ok(bad < 12, "frames on ground where it can not walk: %d" % bad)
    g.close()


@test
def masteries():
    """The third of each upgrade opens something more. All of them at once run a while without trouble, and some of them one by one."""
    for k, what, setup_ in (("dmg", "stun", None), ("rate", "throws", None), ("crit", "throws", None), ("ambush", "stun", None), ("over", None, None)):
        n = {}
        for stacks in (2, 3):
            r, g = fight("riot" if k == "ambush" else "storm", 0, setup=lambda g: g.poke("aug[%d]" % AUG[k], stacks), health=320)
            g.close()
            n[stacks] = r.get(what, 0)
        if what:
            ok(n[3] > 0 and n[2] == 0, "%s: %s" % (k, n))
    r, g = fight("storm", 7, others=((130, 40), (130, -40), (-120, 0)), setup=lambda g: [g.poke("aug[%d]" % i, 3) for i in range(NORMAL)], frames=400)
    print("    all:", r)
    ok(not g("status")["eud_halted"], "the triggers run")
    g.close()


@test
def suit_and_light():
    """From its third level on the suit throws all near a hurt hero back. The Beacon's light, fed three times, slows, and six times sets on fire."""
    for n in (2, 3):
        g = quiet_field()
        g.jump_near(CAMP[0] + 700, CAMP[1] + 500)
        g.clear()
        g.poke("upSuit", n)
        g.command(2)
        u, stunned = g.put(ULTRA, 60), 0
        for _ in range(60):
            g("set_unit", id=u["id"], hp=300)
            g("set_unit", id=g.hero()["id"], hp=50)
            g.step(1)
            stunned += byte(g, u, STUNNED) > 0
        eq(stunned > 0, n == 3, "the suit at %d: stunned %d frames" % (n, stunned))
        g.close()
    for n, slow, burn in ((2, False, False), (3, True, False), (6, True, True)):
        g = quiet_field()
        g.jump_near(CAMP[0] + 700, CAMP[1] + 500)
        g.poke("fed", n)
        g.command(2)
        i = g.spawn(unit=ULTRA, player=6, x=CAMP[0] + 200, y=CAMP[1] + 40, force=True)["ids"][0]
        g.step(40)
        u = g.unit(i)
        eq((byte(g, u, SLOWED) > 0, byte(g, u, KILLS) > 0), (slow, burn), "the light at %d" % n)
        g.close()


@test
def shields_have_a_picture():
    """A hit on a shield looks for its place on the unit's picture. A picture without one ends the game (a load of gas at the Refinery did)."""
    g = quiet_field()
    rd = lambda a, size: g("eud_read", addr=a & ~3)["value"] >> 8 * (a & 3) & (1 << 8 * size) - 1
    bad = []
    for u in range(228):
        if u == GHOST or rd(0x6647B0 + u, 1):               # the Ghost gets its shield from Plating
            image = rd(0x666160 + 2 * rd(0x6CA318 + 2 * rd(0x6644F8 + u, 1), 2), 2)
            if not rd(0x66C538 + 4 * image, 4):
                bad.append((u, image))
    eq(bad, [], "each unit with a shield has a picture for it (unit, image)")
    g.close()


if __name__ == "__main__":
    todo = [f for f in TESTS if not sys.argv[2:] or f.__name__ in sys.argv[2:]]
    bad = 0
    with ThreadPoolExecutor(8) as pool:
        for name, why in pool.map(one, todo):
            bad += why is not None
            print("ok  " if why is None else "BAD ", name, why or "", flush=True)
    print("%d of %d passed" % (len(todo) - bad, len(todo)))
    sys.exit(bad > 0)
