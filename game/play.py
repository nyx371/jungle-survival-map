"""A bot that plays the map in the game test tool, to balance the game and to find errors.

    python play.py <map built with --test> [--seeds 1,2,3] [--minutes 45] [--style normal] [--skill 1] [--shots folder] [-v]

Styles: normal; camper (buys and drafts, but never leaves the Beacon); idle (fights at the Beacon, buys and drafts nothing).
A camper must do worse than a normal player, and an idle one must lose early: if not, the choices in the game do not matter.

Skill 0 is slow and forgets its abilities and its way home, 1 is careful, 2 also steps back between its shots, jumps aside and stuns the dangerous ones.
Better play must win more: see fun.py.

Skill 1 plays like a careful beginner. By day it mines, hunts, opens places and burns nests; before dark it goes home, builds, and defends the Beacon.
"""
import argparse, math, os, random, sys
from concurrent.futures import ThreadPoolExecutor
from harness import *

WANT = ["reaper", "soul", "brood", "echo", "storm", "mirror", "engine", "hound", "stand", "layer", "glass", "sun", "thunder", "dmg", "crit", "raise", "rate", "burn", "exec", "vita", "siphon", "chain", "ambush", "giant", "home", "adren", "static", "over", "plate", "ess", "boom", "comp", "range", "amp", "flux", "momen", "harv", "scav", "move", "chill", "zeal", "shade", "magnet", "vision"]
B = {s[0]: (i, s) for i, s in enumerate(STRUCTURES, 1)}
FIELDS = ("aScan beaconMax fed protos clock night phase phT event hMax hpNow calm menu points pickN a1 a2 a3 c tune abil cdH cdQ dark dread beaconHp bossK bossHp bossMax kills drafts mined hunted rescued poiN gatesOn gateAt nestN nestsDown crateOn crateX crateY dropM dropE dropX dropY "
          "still rk aMill processed quest task taskS taskX taskY over wDmg wCd wRng foeN deadT gc leapW orbT orbX orbY driveT strT hvP hvZ perfects wrath wNeed hvN strikes sgK sgT sgPX sgPY sgN dodges hits furyB orbs power path pathN rank squadN milCap dareN aBarr aArc cd[0] cd[1] cd[2] sp[0] sp[1]").split()

class Bot:
    def __init__(self, path, seed, minutes, verbose=False, shots=None, style="normal", skill=1, way=0, dare=None, threat=1):
        self.dare, self.threat = (skill == 2 and seed % 2 == 0) if dare is None else dare, threat
        self.g, self.r, self.seed, self.v, self.shots = Game(path, seed), random.Random(seed), seed, verbose, shots
        self.w, self.limit = self.g.world, minutes * 60 * SEC
        self.log, self.deaths, self.trouble, self.marks, self.tries = [], [], [], {}, {}
        self.style, self.tel, self.was, self.beat, self.gaps = style, {}, None, 0, []
        self.skip, self.low, self.first, self.fights = set(), 0, {}, {}
        self.at, self.held = None, 0
        self.day, self.dawn = 0, 0
        self.seen, self.flash = {}, None
        if skill:        # a player who has seen a ring does not walk through it: it waits for the shell
            walk, self.free = self.g.go, False
            self.g.go = lambda x, y, order="move": walk(self.h["x"], self.h["y"]) if not self.free and getattr(self, "h", None) and self.ringed(x, y) else walk(x, y, order)
        self.path = way or 1 + seed % (len(PATHS) - 1)
        self.skill, self.doing, self.line, self.cells, self.danger, self.saves = skill, "", [], {}, 0, {}

    def read(self):
        self.s = self.g.state(*FIELDS)
        us = self.g.units()
        self.h = next((u for u in us if u["player"] == 0 and u["type"] == GHOST), None)
        self.foes = [u for u in us if u["player"] in (6, 7) and u["order"] != 0]
        self.mine = [u for u in us if u["player"] == 5]
        self.own = [u for u in us if u["player"] == 0]
        self.rings = [u for u in us if u["type"] == MARK and u["order"] != 0]
        self.beast = next((u for u in us if u["type"] == BEAST and u["order"] != 0), None)
        self.critters = [u for u in us if u["type"] == CRITTER and u["order"] != 0]
        r = next(q for q in self.g("players")["players"] if q.get("slot", q.get("player")) == 0)
        self.ore, self.gas = r["minerals"], r["gas"]

    def measure(self):
        """How tense each phase is, and how long nothing happens."""
        s, now = self.s, (self.s["sgN"], self.s["strikes"], self.s["kills"], self.s["drafts"], self.s["mined"], self.s["hunted"], self.s["rescued"], self.s["nestsDown"], self.s["gatesOn"], self.s["tune"], self.s["fed"], self.s["abil"], len(self.mine))
        row = self.tel.setdefault((s["night"], "day" if s["phase"] in (0, 1, 3) else "night"), dict(n=0, near=0, low=100, beacon=100, gap=0))
        row["n"] += 1
        hurt = self.was and s["hpNow"] < self.was[1] - 3
        if self.h:
            row["near"] += any(self.dist(u) < 320 for u in self.foes)
            row["low"] = min(row["low"], s["hpNow"] * 100 // max(1, s["hMax"]))
        row["beacon"] = min(row["beacon"], s["beaconHp"] * 100 // max(1, s["beaconMax"]))
        if not self.was or now != self.was[0] or hurt:
            self.beat = s["clock"]
        row["gap"] = max(row["gap"], (s["clock"] - self.beat) // SEC)
        self.was = (now, s["hpNow"])
        # What the player does, for fun.py: one row a second.
        if self.h and (not self.line or s["clock"] - self.line[-1][0] >= SEC):
            k = self.doing[:1]
            near = [u for u in self.foes if self.dist(u) < 300]
            # A nest or a cage stands still (order 23, Nothing): breaking one is its own kind of work, not a fight
            do = "fight" if any(u["order"] != 23 for u in near) else "siege" if near else "menu" if s["menu"] else "mine" if s["rk"] != 99 else "hunt" if self.doing == "hunt" else "sight" if k == "s" or self.doing == "orb" else "guard" if self.doing == "home" and self.dist(dict(x=CX, y=CY)) < 420 else "walk"
            found = s["poiN"] + s["nestsDown"] + s["gatesOn"] + s["hunted"] + s["sgN"]
            self.line.append((s["clock"], s["night"], s["phase"], do, s["hpNow"] * 100 // max(1, s["hMax"]), s["kills"], found, self.dist(dict(x=CX, y=CY)) // 1))
            self.cells.setdefault(s["night"], set()).add((self.h["x"] // 256, self.h["y"] // 256))
        # A close call: under a third of the hit points, and then well again without a death.
        if self.h:
            low = s["hpNow"] * 100 // max(1, s["hMax"])
            if low < 34:
                self.danger = 1
            elif low > 60 and self.danger:
                self.danger, self.saves[s["night"]] = 0, self.saves.get(s["night"], 0) + 1
        else:
            self.danger = 0
        # Held: an order to walk, nobody to fight, and no step.
        if self.h and self.h["order"] in (6, 14) and self.at and self.dist(dict(x=self.at[0], y=self.at[1])) < 6 and not any(self.dist(u) < 320 for u in self.foes):
            self.held = max(self.held, (s["clock"] - self.at[2]) // SEC)
        else:
            self.at = self.h and (self.h["x"], self.h["y"], s["clock"])

    def dist(self, u, x=None, y=None):
        return math.hypot(u["x"] - (self.h["x"] if x is None else x), u["y"] - (self.h["y"] if y is None else y))

    def count(self, k):
        return sum(u["type"] == B[k][1][1] for u in self.mine)

    def mark(self, k):
        self.marks.setdefault(k, round(self.s["clock"] / 1440, 1))

    def menu(self, *keys):
        for k in keys:
            self.g.button(k)
        self.g.step(2)
        if self.g.get("menu") in (2, 3, 4, 5):
            self.g.button("9")
            if self.g.get("menu"):
                self.g.button("9")

    def draft(self):
        g, s = self.g, self.s
        if s["pathN"]:
            if s["menu"] != 11:
                g.button("T")
            g.button(str(self.path))
            self.mark("path " + PATHS[self.path]["key"])
            return True
        if s["points"] and s["pickN"]:
            if s["menu"] != 1:
                g.button("T")
            best = min((1, 2, 3), key=lambda i: WANT.index(AUGMENTS[s["a%d" % i]][0]) + self.r.random() * (40, 8, 8)[self.skill])
            g.button(str(best))
            return True

    def shop(self):
        """Buys one thing. At the Beacon, by the needs of the night."""
        s = self.s
        if s["dark"]:
            return
        home = self.dist(dict(x=CX, y=CY)) < 330
        if home and s["beaconHp"] < s["beaconMax"] * .65 and self.ore >= 40 and self.dist(dict(x=CX, y=CY)) < 250:
            self.g.button("F")          # repair, at the Beacon
            return True
        if s["quest"] < LESSONS:                # the first day: what the goal asks for, and nothing else is open
            if s["quest"] == 1:                 # a Refinery, then a load of gas
                if home and not s["aMill"] and self.ore >= ADDONS[3][3]:
                    self.put_up(MILL)
                    return True
                if s["aMill"] and self.ore >= REFINE_M and self.make_gas():
                    return True
                return
            do = {5: (self.ore >= 20 and self.gas >= 5, "tune", "C", "3")}.get(s["quest"])
            if do and do[0]:
                self.menu(*do[2:])
                self.mark(do[1])
                return True
            if s["quest"] != 2:
                return
        if s["quest"] == 2:
            if home and self.ore >= ADDONS[0][3] and self.gas >= ADDONS[0][4] and not s["aScan"]:
                self.put_up(SCANNER)
                return True
            return
        if s["quest"] > LESSONS - 1 and self.ore >= 75 and self.gas < 90 + 30 * s["night"] and self.make_gas():
            return True
        if home and s["quest"] > LESSONS - 1 and s["night"] >= 2 and self.ore >= ADDONS[3][3] + 60 and sum(u["type"] == MILL for u in self.g.units(0)) < 2:
            self.put_up(MILL)        # a second Refinery: twice the gas
            return True
        if s["quest"] >= LESSONS and not s["abil"] and self.ore >= 110 and self.gas >= 60:
            self.menu("C", "2", "1" if self.seed % 2 else "3")
            self.mark("ability")
            return True
        if home and self.defend():
            return True
        if s["path"] in (PATH["smith"], PATH["captain"]) and self.gas < 60:        # these save for what they build
            return
        if self.gas >= 15 + 8 * s["fed"] + 10 and s["fed"] <= s["night"] and s["night"] > 1:
            self.menu("C", "4")
            self.mark("fed")
            return True
        if self.gas >= 60 + 20 * s["protos"]:
            self.menu("C", "5")
            return True
        if self.dare and s["phase"] == 0 and s["night"] >= 2 and not s["dareN"]:
            self.menu("C", "7")
            self.mark("dared")
            return True
        if self.ore >= 20 + 12 * s["tune"] + 40 and self.gas >= 5 + 6 * s["tune"]:
            self.menu("C", "3")
            self.mark("tune")
            return True

    def defend(self):
        """A trap, a turret, an Arc Tower or the Barracks, and militia: more of them on the paths that live by them."""
        s, us = self.s, self.g.units(0)
        n = {k: sum(u["type"] == t for u in us) for k, t in (("trap", TRAP), ("turret", TURRET), ("arc", ARC), ("barracks", BARRACKS))}
        keen = PATHS[s["path"]]["key"] if s["path"] else ""
        if n["barracks"] and sum(u["type"] == MILITIA for u in us) < s["milCap"] and self.ore >= MILITIA_COST[0] + 20:
            for u in us:
                if u["type"] == BARRACKS and self.g("eud_read", addr=0x59CCA8 + 336 * u["id"] + 0x98)["value"] & 0xFFFF == 0xE4:
                    self.g("select", ids=[u["id"]])
                    self.g("train", unit=MILITIA)
                    self.g.step(2)
                    return True
        if s["night"] < 2 or s["phase"] == 1 or s["phase"] == 0 and s["phT"] < 14 * SEC:
            return
        a = self.wanted(n, keen)
        if a:
            self.put_up(a[1])
            return True

    def wanted(self, n=None, keen=None):
        """The next thing to build that it can pay."""
        s = self.s
        if n is None:
            n = {k: sum(u["type"] == t for u in self.own) for k, t in (("trap", TRAP), ("turret", TURRET), ("arc", ARC), ("barracks", BARRACKS))}
            keen = PATHS[s["path"]]["key"] if s["path"] else ""
        want = dict(trap=2 + s["night"] // 3, arc=s["night"] // 3, turret=int(s["night"] >= 5), barracks=int(s["night"] >= 5))
        if keen == "smith":
            want = dict(trap=2 + s["night"] // 2, arc=1 + s["night"] // 2, turret=1 + int(s["night"] >= 5), barracks=0)
        if keen == "captain":
            want["barracks"] = 1
        for k in ("barracks", "arc", "turret", "trap"):
            a = next(a for a in ADDONS if a[0] == k)
            if n[k] < want[k] and self.ore >= a[3] and self.gas >= a[4] and self.tries.get(a[1], 0) < 30:
                return a
            if k == "barracks" and n[k] < want[k] and keen == "captain":        # it saves for them
                return

    def make_gas(self):
        """A load of gas at a Refinery that is not at work."""
        g = self.g
        for u in g.units(0):
            if u["type"] == MILL and g("eud_read", addr=0x59CCA8 + 336 * u["id"] + 0x98)["value"] & 0xFFFF == 0xE4:
                g("select", ids=[u["id"]])
                g("train", unit=PROCESS_UNIT)
                g.step(2)
                self.mark("gas")
                return True

    def put_up(self, unit):
        """The Ghost builds an add-on near the Beacon, and the bot waits until it stands."""
        g = self.g
        for k in range(8):
            a = (k + self.tries.get(unit, 0)) * 2.4
            n = sum(u["type"] == unit for u in g.units(0))
            g("select", ids=[self.h["id"]])
            g("build", unit=unit, x=int(CX + (210 + 60 * (self.tries.get(unit, 0) % 4)) * math.cos(a)) // 32, y=int(CY + (170 + 60 * (self.tries.get(unit, 0) % 4)) * math.sin(a)) // 32, order=30)
            g.step(60)
            if sum(u["type"] == unit for u in g.units(0)) > n:
                break
            self.tries[unit] = self.tries.get(unit, 0) + 1
        for _ in range(ADDON_TIME + 10):
            g.step(24)
            h = g.hero()
            if not h or h["order"] not in (33, 30):
                break
        self.mark("add-on")

    def walk(self, x, y, n):
        for _ in range(n // 12):
            h = self.g.hero()
            if not h or math.hypot(h["x"] - x, h["y"] - y) < 30:
                return
            self.g.go(x, y)
            self.g.step(12)

    def ringed(self, x, y):
        """A ring that it has seen is on the way from the hero to x, y."""
        h = self.h
        if not h:
            return False
        for k in range(1, 5):
            px, py = h["x"] + (x - h["x"]) * k / 4, h["y"] + (y - h["y"]) * k / 4
            if any(self.seen.get((u["id"], u["x"], u["y"])) and abs(u["x"] - px) < 64 and abs(u["y"] - py) < 50 for u in self.rings):
                return True

    def dodge(self):
        """Out of a red ring, when it sees it in time."""
        h = self.h
        bad = [u for u in self.rings if self.seen.setdefault((u["id"], u["x"], u["y"]), self.r.random() < (.35, .75, .97)[self.skill])]
        inside = lambda x, y, m: any(abs(u["x"] - x) < 50 + m and abs(u["y"] - y) < 36 + m for u in bad)
        if not inside(h["x"], h["y"], 8):
            near = [u for u in self.foes if self.dist(u) < self.s["wRng"] + 10]
            if self.skill and inside(h["x"], h["y"], 50) and near:        # it stands next to the ring and shoots at what is in range, until the shell is down: an attack-move would walk into it
                self.g("order", id=h["id"], target=min(near, key=self.dist)["id"], order="attack")
                self.g.step(6)
                return True
            return
        keep, ring = getattr(self, "escape", None), tuple(sorted((u["id"], u["x"], u["y"]) for u in bad))
        moved = keep and math.hypot(keep[3] - h["x"], keep[4] - h["y"]) > 6
        if self.skill and keep and keep[2] == ring and moved and not inside(keep[0], keep[1], 14) and math.hypot(keep[0] - h["x"], keep[1] - h["y"]) > 20:        # it keeps to the way out it chose: a new one each time goes around in the ring
            self.escape = keep[:3] + (h["x"], h["y"])
            self.free = True
            self.g.go(keep[0], keep[1])
            self.free = False
            self.g.step(9)
            return True
        block = (keep[0], keep[1]) if keep and keep[2] == ring and not moved else None        # it got nowhere that way: a building is there
        out = []
        for i in range(12):
            a = i * math.pi / 6
            x, y = h["x"] + 105 * math.cos(a), h["y"] + 90 * math.sin(a)
            # Away from what bites, and not far from the light at night.
            out.append((inside(x, y, 14) or bool(block) and math.hypot(x - block[0], y - block[1]) < 60, sum(self.dist(u, x, y) < 80 for u in self.foes) * 60 + max(0, math.hypot(x - CX, y - CY) - 300) * (self.s["phase"] == 2) / 4 + self.r.random() * 20, x, y))
        b, c, x, y = min(out)
        self.escape = (x, y, ring, h["x"], h["y"])
        self.free = True
        self.g.go(x, y)
        self.free = False
        self.g.step(9)
        return True

    def fight(self):
        s, g, h = self.s, self.g, self.h
        near = sorted((u for u in self.foes if self.dist(u) < 280), key=self.dist)
        if self.skill == 0:
            # Slow: it shoots by itself, and uses a key now and then.
            if near and self.r.random() > .12:
                return
        if s["wrath"] >= s["wNeed"] and sum(self.dist(u) < 300 for u in self.foes) >= (8, 5, 5)[self.skill]:      # Wrath of Aiur into a crowd
            g.button("V")
            return True
        if s["hpNow"] < s["hMax"] * .5 and not s["cdH"] and h["energy"] >= 20:
            g.button("Z")
            return True
        if not near:
            return
        e, big = h["energy"], next((u for u in near if u["type"] in [b["u"] for b in BOSSES]), None)
        t = big or near[0]
        q, crowd = SPELLS[s["sp[0]"]], len([u for u in near if self.dist(u) < 200])
        if not s["cd[0]"] and e >= q["energy"] + 5 and (crowd >= 3 or big or t["hp"] > 10 * s["wDmg"]):
            if q["cast"] == "now":
                g.button("Q")
            elif q["cast"] == "unit":
                g.cast("Q", target=t["id"])
            else:
                g.cast("Q", t["x"], t["y"])
            g.step(8)
            return True
        if s["abil"] and not (SPELLS[s["abil"]]["name"] == "Rewind" and s["hpNow"] > s["hMax"] * .4) and not s["cd[1]"] and e >= 55 and (crowd >= 5 or big or s["hpNow"] < s["hMax"] * .55):
            a = SPELLS[s["abil"]]
            if a["cast"] == "point":
                g.cast("W", t["x"], t["y"])
            else:
                g.button("W")
            g.step(8)
            return True
        if not s["cd[2]"] and e >= 25 and crowd >= 4 and s["hpNow"] < s["hMax"] * .6 and not big:
            g.cast("E", t["x"], t["y"])
            g.step(6)
            return True
        # A step back from strong enemies.
        if s["hpNow"] < s["hMax"] * .35 and crowd:
            a = math.atan2(h["y"] - t["y"], h["x"] - t["x"]) + self.r.uniform(-.6, .6)
            g.go(h["x"] + 150 * math.cos(a), h["y"] + 150 * math.sin(a))
            g.step(14)
            return True

    def goal(self):
        s, w = self.s, self.w
        home = ("home", CX, CY + 130)
        away = self.dist(dict(x=CX, y=CY))
        if s["quest"] in (1, 3) and self.style == "normal" or s["quest"] == 2 and self.ore >= 80:
            return ("home", CX + 60, CY + 130)
        if self.style != "normal":
            return home
        gate = next((i for i, (x, y) in enumerate(w["gates"]) if i and self.dist(dict(x=x, y=y)) < 700 and not self.g.get("gOn[%d]" % i) and "g%d" % i not in self.skip), 0)
        if gate and s["phase"] < 2 and self.ore >= 50 and self.gas >= 20:
            return ("g%d" % gate, w["gates"][gate][0], w["gates"][gate][1] + 60)
        if s["phase"] in (1, 2) or s["phase"] == 0 and s["phT"] < away / 3.4 + (2, 12, 12)[self.skill] * SEC:
            return home
        if s["phase"] == 3 or s["hpNow"] < s["hMax"] * (.2, .45, .45)[self.skill]:
            return home
        left = s["phT"] / SEC
        if s["dropM"] + s["dropE"] > 15 and self.dist(dict(x=s["dropX"], y=s["dropY"])) < left * 45:
            return ("drop", s["dropX"], s["dropY"])
        if s["night"] > 1 and s["path"] in (PATH["smith"], PATH["captain"]) and left > 30 and self.wanted():
            return home
        reach = lambda x, y, stay=10: (self.dist(dict(x=x, y=y)) + math.hypot(x - CX, y - CY)) / 100 + stay < left
        if s["crateOn"] and reach(s["crateX"], s["crateY"]):
            return ("crate", s["crateX"], s["crateY"])
        def worth(r, n):
            """Less is better: minus the minerals in a second, the walk counted."""
            k = ROCKS[r["kind"]]
            walk, work = self.dist(r) / 100, min(n * k["every"] / 24, 30)
            return -k["n"] * 24 / k["every"] * work / (walk * 1.3 + work)
        rocks = [(worth(r, n), i) for i, r in enumerate(w["rocks"]) for n in [self.g.get("rA[%d]" % i)] if n and (r["kind"] < 5 or s["hpNow"] > s["hMax"] * .7) and "r%d" % i not in self.skip and math.hypot(r["x"] - CX, r["y"] - CY) < 700 + 400 * s["night"] and reach(r["x"], r["y"])]
        if self.day != s["night"]:
            self.day, self.dawn = s["night"], s["mined"]
        first = s["mined"] - self.dawn < 75 + 20 * s["night"] and self.ore < 160      # a third of a day of work, then out
        if self.day != getattr(self, "edge_day", None):
            self.edge_day, self.perf0 = self.day, s["perfects"]
        hone = s["night"] > 1 and s["perfects"] - self.perf0 < (0, 2, 4)[self.skill] and left > 40      # a player who wants the honed edge mines for it
        purse = s["night"] < 2 or self.ore >= 50           # some minerals first, then the goal of the day
        if s["night"] > 1 and purse and s["taskS"] == 1 and s["taskX"] and TASKS[s["task"]]["key"] != "hunt" and "t%d" % s["night"] not in self.skip and reach(s["taskX"], s["taskY"], 12) and (TASKS[s["task"]]["key"] != "gate" or self.ore >= 50 and self.gas >= 20):
            if TASKS[s["task"]]["key"] == "convoy":
                return home
            return ("t%d" % s["night"], s["taskX"], s["taskY"] + 60)
        hunting = s["night"] > 1 and s["taskS"] == 1 and TASKS[s["task"]]["key"] == "hunt"
        # What turns up on the way, when there is time for it. A shrine only with blood to spare.
        if s["sgK"] and self.r.random() > (.5, 0, 0)[self.skill]:
            k, x, y = SIGHTS[s["sgK"]]["key"], s["sgPX"], s["sgPY"]
            d = self.dist(dict(x=x, y=y))
            if d / 95 < s["sgT"] / SEC and reach(x, y, 4) and (k != "shrine" or s["hpNow"] > s["hMax"] * .8) and (k not in ("wreck", "duel", "swarm") or s["hpNow"] > s["hMax"] * .6):
                if k == "beast":
                    if self.beast and not s["cd[2]"] and self.h["energy"] >= 25:
                        return ("hunt", self.beast["x"], self.beast["y"], self.beast["id"])
                elif k != "rain":
                    return ("s" + k, x, y)
        c = [u for u in self.critters if self.dist(u) < (1200 if hunting else 500) and reach(u["x"], u["y"])]
        if c and not s["cd[2]"] and self.h["energy"] >= 25 and (hunting or not (first and rocks) and self.tries.get("hunt", 0) < 4 * s["night"]):
            u = min(c, key=self.dist)
            return ("hunt", u["x"], u["y"], u["id"])
        if (first or hone or s["quest"] < LESSONS) and rocks:
            i = min(rocks)[1]
            return ("r%d" % i, w["rocks"][i]["x"], w["rocks"][i]["y"])
        todo = [(self.dist(p) * (1 if p["kind"] == 1 else .8), "p%d" % i, p["x"], p["y"] + 50) for i, p in enumerate(w["pois"]) if self.g.get("pState[%d]" % i) != 2]
        far = []
        if s["night"] > 1:
            todo += [(self.dist(dict(x=x, y=y)), "n%d" % i, x, y + 60) for i, (x, y) in enumerate(w["nests"]) if self.g.get("nOn[%d]" % i)]
            if self.ore >= 50 and self.gas >= 20:
                far += [(self.dist(dict(x=x, y=y)) * .9, "g%d" % i, x, y + 60) for i, (x, y) in enumerate(w["gates"]) if i and not self.g.get("gOn[%d]" % i)]
        todo = [t for t in todo if t[1] not in self.skip and reach(t[2], t[3], 14)]
        # A gate takes the hero home: only the way there counts.
        todo += [t for t in far if t[1] not in self.skip and self.dist(dict(x=t[2], y=t[3])) / 100 + 22 < left]
        if todo:
            return min(todo)[1:]
        if rocks:
            i = min(rocks)[1]
            return ("r%d" % i, w["rocks"][i]["x"], w["rocks"][i]["y"])
        return home

    def note(self):
        s = self.s
        row = dict(min=s["clock"] // 1440, night=s["night"], hp="%d/%d" % (s["hpNow"], s["hMax"]), dps=round(s["wDmg"] * 24 / max(1, s["wCd"])), kills=s["kills"], drafts=s["drafts"], ore=self.ore, gas=self.gas, foes=len(self.foes), nests=s["nestN"], beacon=s["beaconHp"], poi=s["poiN"], saved=s["rescued"], gates=s["gatesOn"],
                   tune=s["tune"], guns=sum(u["type"] in (TRAP, TURRET, ARC) for u in self.own), militia=sum(u["type"] == MILITIA for u in self.own), path="%s%d" % (PATHS[s["path"]]["key"] if s["path"] else "-", s["rank"]), fed=s["fed"], mined=s["mined"], work=s["processed"], quest=s["quest"], low=self.low, dead=len(self.deaths), held=self.held)
        return row

    def run(self):
        g = self.g
        g.step(20)
        if self.threat != 1:
            g.poke("threat", self.threat)
        g.begin(1 + self.seed % 3)
        phase, minute, where, since = -1, -1, None, 0
        while True:
            self.read()
            self.measure()
            s, h = self.s, self.h
            if os.environ.get("BOT_TRACE") and s["clock"] // (int(os.environ["BOT_TRACE"]) * SEC // 2) != getattr(self, "_tr", -1):
                self._tr = s["clock"] // (int(os.environ["BOT_TRACE"]) * SEC // 2)
                print("trace", self.seed, s["clock"] // SEC, s["night"], s["phase"], self.doing, h and (h["x"], h["y"]), "beacon", s["beaconHp"], "boss", s["bossK"], s["bossHp"], file=sys.stderr, flush=True)
            if os.environ.get("BOT_DEEP") and s["clock"] >= int(os.environ["BOT_DEEP"]) * SEC and h:
                print("deep", s["clock"], s["t"] if "t" in s else "", (h["x"], h["y"], h["order"]), sorted((u["type"], u["player"], u["x"], u["y"], u["order"]) for u in self.g.units() if abs(u["x"] - h["x"]) < 400 and abs(u["y"] - h["y"]) < 400), file=sys.stderr, flush=True)
            if g("status")["eud_halted"]:
                self.trouble.append("the triggers stopped")
                break
            if s["over"]:
                self.mark("WON" if s["over"] == 1 else "LOST")
                if self.shots:
                    g.step(30)
                    g.shot(os.path.join(self.shots, "s%d_end.png" % self.seed))
                break
            if self.held >= 10:
                self.trouble.append("held still for %d s at %d, %d" % (self.held, self.at[0], self.at[1]) if self.at else "held still")
                break
            if s["clock"] > self.limit:
                break
            if s["phase"] != phase:
                phase = s["phase"]
                if phase in (0, 2):
                    self.log.append((phase, self.note()))
                    self.low = 100
                    if self.v:
                        print("%s %s" % ("DAY  " if phase == 0 else "NIGHT", " ".join("%s=%s" % kv for kv in self.log[-1][1].items())), flush=True)
            if s["clock"] // 480 != minute:
                minute = s["clock"] // 480
                if self.shots and h:
                    g("view", x=h["x"], y=h["y"] + 30, center=True)
                    g.step(9)
                    g.shot(os.path.join(self.shots, "s%d_%03d.png" % (self.seed, minute)))
            for c, n in ((s["drafts"], "draft 1"), (s["drafts"] >= 5, "draft 5"), (s["rescued"], "rescue 1"), (s["nestsDown"], "nest 1"), (s["gatesOn"] > 1, "gate 1"), (s["hunted"], "hunt 1"), *[(s["bossK"] == i, "boss %d" % i) for i in range(1, len(BOSSES) + 1)], (s["kills"], "kill 1")):
                if c:
                    self.mark(n)
            if s["bossK"]:
                self.fights.setdefault(s["bossK"], [s["clock"], s["clock"]])[1] = s["clock"]
            if not h:
                if s["deadT"] == 0 or s["deadT"] < 30 and not self.first.get("dead"):
                    self.first["dead"] = 1
                    self.deaths.append("%s%d %s" % ("dxnd"[s["phase"]], s["night"], where))
                g.step(20)
                continue
            self.first["dead"] = 0
            self.low = min(self.low, s["hpNow"] * 100 // s["hMax"])
            if self.style != "idle" and self.rings and self.dodge():
                continue
            if self.style == "normal" and s["rk"] != 99 and not s["strT"] and s["hvZ"] <= s["hvP"] < s["hvZ"] + s["hvN"] - 1 and self.flash != (s["strikes"], s["hvZ"]):
                self.flash = (s["strikes"], s["hvZ"])        # one try for each green
                if self.r.random() < (.1, .4, .7)[self.skill]:
                    g.button("R")
                    continue
            if self.style != "idle" and self.draft():
                continue
            # The orb is worth a run.
            if self.style == "normal" and s["orbT"] > 30 and s["still"] < 72 and s["hpNow"] > s["hMax"] * (.7, .4, .4)[self.skill] and self.dist(dict(x=s["orbX"], y=s["orbY"])) < min(700, s["orbT"] * 3.5):
                self.doing = "orb"
                g.go(s["orbX"], s["orbY"])
                g.step(8)
                continue
            if self.fight():
                continue
            near = [u for u in self.foes if self.dist(u) < 300]
            if self.style != "idle" and not near and s["calm"] > 40 and self.shop():
                continue
            key, x, y, *more = self.goal()
            self.doing = key
            if self.skill == 0 and self.r.random() < .3:        # it thinks about what to do
                g.step(16)
                continue
            if key != where:
                where, since = key, s["clock"]
            d = self.dist(dict(x=x, y=y))
            if key == "home" and d < 420:
                # Holds the light: goes at what comes near it.
                at = [u for u in self.foes if self.dist(u, CX, CY) < 480]
                if at:
                    u = min(at, key=lambda u: self.dist(u, CX, CY) + self.dist(u) * .5)
                    tx, ty = (u["x"] * 2 + CX) / 3, (u["y"] * 2 + CY) / 3
                    if self.dist(u) <= s["wRng"] - 10:
                        if self.skill:        # in range: it shoots from where it stands, and an attack-move would not walk it into a ring
                            g("order", id=h["id"], target=u["id"], order="attack")
                    elif self.skill and self.ringed(tx, ty):
                        g.go(h["x"], h["y"])        # the way is red: it waits for the shell
                    else:
                        g.go(tx, ty, "attack")
                elif d > 60:
                    g.go(x, y, "attack")
                g.step(12)
                continue
            if key == "hunt":
                if d < 250:
                    self.tries["hunt"] = self.tries.get("hunt", 0) + 1        # a try is a cast, not each step there
                    g.cast("E", x, y)
                    g.step(26)
                    for _ in range(14):
                        u = next((u for u in g.units(11) if u["id"] == more[0]), None)
                        if not u:
                            break
                        g.go(u["x"], u["y"])
                        g.step(6)
                else:
                    g.go(x, y)
                    g.step(10)
                continue
            if s["clock"] - since > (110 if key[0] == "r" else 60) * SEC and key != "home":
                self.trouble.append("%s takes too long at %d, %d" % (key, h["x"], h["y"]))
                self.skip.add(key)
            if key[0] == "r" and not near:
                if s["rk"] != int(key[1:]) and (d > 70 or s["still"] > 24):
                    g.mine(int(key[1:]))
                g.step(24)
                continue
            if d < 46:
                if key[0] == "r":
                    g.step(6)
                elif key[0] == "g":
                    g.button("R")
                    if g.get("menu") == 6:
                        g.button("1")
                if near:
                    u = min(near, key=self.dist)
                    g.go(u["x"], u["y"], "attack")
                    g.step(12)
                elif key[0] != "r":
                    guard = [u for u in self.foes if self.dist(u) < 560]
                    if guard:
                        u = min(guard, key=self.dist)
                        g.go(u["x"], u["y"], "attack")
                    g.step(12)
                continue
            g.go(x, y, "move" if key == "home" and not near or key == "drop" and d < 200 else "attack")
            g.step(12)
        self.read()
        g.close()
        return self


def camp(path):
    global CX, CY
    CX, CY = json.load(open(os.path.join(os.path.dirname(path), "..", "world.json")))["camp"]


def one(a, seed):
    try:
        return Bot(a.map, seed, a.minutes, a.v, a.shots, a.style, a.skill, getattr(a, "path", 0), getattr(a, "dare", None), getattr(a, "threat", 1)).run()
    except Exception:
        import traceback
        return "seed %d: %s" % (seed, traceback.format_exc()[-1500:])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("map")
    p.add_argument("--seeds", default="1")
    p.add_argument("--minutes", type=int, default=45)
    p.add_argument("--style", default="normal", choices=("normal", "camper", "idle"))
    p.add_argument("--skill", type=int, default=1, choices=(0, 1, 2))
    p.add_argument("--path", type=int, default=0, help="a row of PATHS; 0: by the seed")
    p.add_argument("--dare", type=int, help="1: dares each night")
    p.add_argument("--threat", type=int, default=1, choices=(0, 1, 2))
    p.add_argument("--shots")
    p.add_argument("-v", action="store_true")
    a = p.parse_args()
    camp(a.map)
    sys.stdout.reconfigure(line_buffering=True)
    if a.shots:
        os.makedirs(a.shots, exist_ok=True)
    with ThreadPoolExecutor(12) as ex:
        for b in ex.map(lambda s: one(a, s), [int(s) for s in a.seeds.split(",")]):
            if isinstance(b, str):
                print(b)
                continue
            print("seed %d %s: %s" % (b.seed, WEAPONS[START_WEAPONS[b.seed % 3]]["name"] + ", " + PATHS[b.path]["name"], ", ".join("%s %s" % kv for kv in b.marks.items())))
            n = b.note()
            print("   last", " ".join("%s=%s" % kv for kv in n.items()), "| deaths:", ", ".join(b.deaths), "|", "; ".join(sorted(set(b.trouble)))[:300])
            print("   boss fights, seconds:", {k: (b_ - a_) // SEC for k, (a_, b_) in b.fights.items()}, "essence at dusk:", [r["gas"] for ph, r in b.log if ph == 2])
            print("   Beacon at each dusk:", [r["beacon"] for ph, r in b.log if ph == 2], "drafts", [r["drafts"] for ph, r in b.log if ph == 2], "dps", [r["dps"] for ph, r in b.log if ph == 2], "guns", [r["guns"] for ph, r in b.log if ph == 2], "militia", [r["militia"] for ph, r in b.log if ph == 2])
            for part in ("day", "night"):
                t = [v for k, v in sorted(b.tel.items()) if k[1] == part]
                print("   %-5s fight%%" % part, [v["near"] * 100 // v["n"] for v in t], "low hp%", [v["low"] for v in t], "Beacon%", [v["beacon"] for v in t], "longest lull s", [v["gap"] for v in t])
