"""Builds the map: terrain, units, locations, .dat values and triggers, then the EUD build.

    python build.py <new folder> [--test] [--terrain file.scx]

--test adds one trigger that writes the game's state into death counts, for test_game.py. The map for players has none of it.
"""
import argparse, json, math, os, random, shutil, subprocess
import game, terrain
from rules import *
from parts import effects_of, PLAIN, TIPS, TIP_KEYS, NEVER, SET, RESEARCHED
from terrain import CAMP, BIOMES, CROSS, TILES, cli

TITLE = "Aiur Survival"
SND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "snd")
LABEL = WEAPON_LABEL
HERO_NAME = "Terran Ghost"
R = random.Random(5)


class Ground:
    """Where a unit can walk, from the terrain."""

    def __init__(self, rows):
        ok = [[c != "#" for c in r] for r in rows]
        self.tile = [[all(ok[y * 4 + j][x * 4 + i] for j in range(4) for i in range(4)) for x in range(TILES)] for y in range(TILES)]

    def reach(self, x, y):
        todo = [(x // 32, y // 32)]
        seen = set(todo)
        while todo:
            x, y = todo.pop()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n not in seen and 0 <= n[0] < TILES and 0 <= n[1] < TILES and self.tile[n[1]][n[0]]:
                    seen.add(n)
                    todo.append(n)
        return seen


far = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1])


def plan(ground):
    reach = ground.reach(*CAMP)
    wide = lambda tx, ty, n: all((tx + i, ty + j) in reach for i in range(-n, n + 1) for j in range(-n, n + 1))
    free = [(x, y) for x, y in sorted(reach) if 4 < x < TILES - 5 and 4 < y < TILES - 5 and wide(x, y, 1)]
    px = [(x * 32 + 16, y * 32 + 16) for x, y in free]
    roomy = [p for p, t in zip(px, free) if wide(*t, 2)]
    for n, p in list(BIOMES.items()) + list(CROSS.items()):
        if min(far(p, q) for q in px) > 200:
            raise SystemExit("no way from the camp to " + n)
    stand = lambda x, y, of=roomy: min(of, key=lambda p: far(p, (x, y)))
    gates = [stand(CAMP[0] - 290, CAMP[1] - 150)] + [stand(*p) for p in BIOMES.values()]
    used = [CAMP] + gates

    def spread(n, lo, hi, apart, of=roomy):
        """n places, lo to hi from the camp, as far from each other as they can be."""
        spots = [p for p in of if lo < far(p, CAMP) < hi and all(far(p, q) > apart for q in used)]
        out = []
        while len(out) < n:
            best = max(spots, key=lambda p: min([far(p, q) for q in used + out]) + R.random() * 60)
            out.append(best)
        used.extend(out)
        return out
    people = spread(5, 1500, 2900, 600)
    crates = spread(6, 1100, 3600, 500)
    nests = spread(8, 1150, 2700, 450)
    # The first warrior is the nearest one.
    people.sort(key=lambda p: far(p, CAMP))
    pois = [dict(x=p[0], y=p[1], kind=11 + i) for i, p in enumerate(people)] + [dict(x=p[0], y=p[1], kind=1) for p in crates]
    rocks = []

    def rock(kind, near_, lo, hi, n):
        for _ in range(n):
            spots = [p for p in roomy if lo < far(p, near_) < hi and all(far(p, (r["x"], r["y"])) > 130 for r in rocks) and all(far(p, q) > 170 for q in used)]
            if spots:
                p = R.choice(spots)
                rocks.append(dict(x=p[0], y=p[1], kind=kind))
    # The poor ones are at the camp. The further out, the richer: ore at the crossroads, crystal and magma in the corners.
    for kind, lo, hi, n in ((0, 280, 700, 7), (1, 330, 1000, 9), (2, 650, 1400, 8), (1, 1100, 2600, 7), (0, 1100, 2600, 4), (2, 1300, 2600, 10)):
        rock(kind, CAMP, lo, hi, n)
    for c in CROSS.values():
        rock(3, c, 100, 700, 3)
        rock(2, c, 200, 900, 1)
    for b, kinds in (("temple", (4, 4, 3)), ("mire", (4, 4, 3)), ("cinder", (5, 4, 3)), ("crater", (5, 5, 4))):
        for k in kinds:
            rock(k, BIOMES[b], 150, 800, 2)
    # Three near the camp, so the first day's work is all on one screen.
    mill = (CAMP[0] + 190, CAMP[1] + 40)
    near = sorted((p for p in roomy if 110 < far(p, mill) < 330 and far(p, CAMP) > 240), key=lambda p: far(p, mill))
    for kind in (1, 1, 2):
        p = next((p for p in near if all(far(p, (r["x"], r["y"])) > 100 for r in rocks)), None)
        assert p, "no room for a node at the refinery"
        rocks.append(dict(x=p[0], y=p[1], kind=kind))
    assert len(rocks) < 99, len(rocks)
    nodes = [x + y * 256 for x, y in free if x % 5 == 2 and y % 5 == 2 and far((x * 32, y * 32), CAMP) > 620]
    return dict(camp=list(CAMP), gates=gates, pois=pois, nests=nests, rocks=rocks, nodes=nodes)


COLORS = ["Teal", "White", "Yellow", "Orange", "Red", "Blue", "Purple", "Brown"]
PLAYERS = {1: ("human", "terran", 1), 6: ("computer", "terran", 2), 7: ("computer", "zerg", 3), 8: ("computer", "zerg", 3)}


def fit(path, type_, x, y):
    """The nearest place where the building fits."""
    for r in range(0, 500, 48):
        for i in range(12 if r else 1):
            a = i * math.pi / 6
            op = {"op": "place_unit", "type": type_, "player": 12, "x": round(x + r * math.cos(a)), "y": round(y + r * math.sin(a)), "correct": True}
            p = subprocess.run([terrain.CLI, "apply", path, "-", "--dry-run"], capture_output=True, text=True, encoding="utf-8", input=json.dumps({"ops": [op]}))
            d = json.loads(p.stdout)
            if d.get("ok"):
                return d["results"][0]["x"], d["results"][0]["y"]
    raise SystemExit("no place for unit %d at %d, %d" % (type_, x, y))


def furnish(path, world):
    ops = []
    unit = lambda t, p, x, y: ops.append({"op": "place_unit", "type": t, "player": p, "x": x, "y": y, "correct": True})
    for p in range(1, 9):
        c, r, f = PLAYERS.get(p, ("inactive", "terran", 4))
        ops.append({"op": "set_player", "player": p, "controller": c, "race": r, "force": f, "color": COLORS[p - 1]})
    # Null terrain (black) under the two bars of the minimap, the top two rows of tiles and the bottom two
    for y0 in (0, TILES - 2):
        ops.append({"op": "place_tiles", "tiles": [0, y0, TILES - 1, y0 + 1], "value": 0})
    for f, n in ((1, "Ghosts"), (2, "The Beacon"), (3, "Feral Zerg"), (4, "-")):
        ops.append({"op": "set_force", "force": f, "name": n, "allies": True, "allied_victory": True, "shared_vision": f != 4, "random_start": False})
    for p, (dx, dy) in {1: (0, 110), 6: (0, 0), 7: (64, 0), 8: (-64, 0)}.items():
        unit(214, p, CAMP[0] + dx, CAMP[1] + dy)
    for x, y in world["gates"]:
        unit(GATE, 12, x, y)
    for p in world["pois"]:
        unit(CRATE if p["kind"] == 1 else COMPANIONS[p["kind"] - 11]["u"], 12, p["x"], p["y"])
    for p in world["pois"]:
        if p["kind"] >= 11:
            unit(CAGE, 7, p["x"], p["y"])         # over the survivor: it has to be broken first
    for name, w, h in LOCATIONS:
        x, y = CAMP
        ops.append({"op": "create_location", "area": [x - w // 2, y - h // 2, x + w // 2, y + h // 2], "name": name})
    names = {**{h["u"]: HERO_NAME for h in HEROES}, SCAN_UNIT: "Scan", PROCESS_UNIT: "Gas", **{u[1]: u[3] for u in UPGRADES}, NUKE: "Nuke", HEAL_UNIT: "Heal", CRITTER: "Neural critter", BEACON: "Crashed Norad II", GATE: "Warp Gate", CRATE: "Supply crate", DROP: "Your pack", CONTACT: "Tal'darim", **{e["u"]: e["name"] for e in [STALKER] + TALDARIM}, MILITIA: "Militia"}
    names.update({s[1]: s[2].replace(" (2)", "") for s in BUILDS})
    names.update({c["u"]: c["name"] for c in COMPANIONS})
    names.update({r["u"]: r["name"] for r in ROCKS + BOSSES})
    names[NODE] = "Resource"
    names.update({r["u"]: "%s %s" % (TIER_NAMES[r["kind"] == 1], r["names"][r["kind"] == 1]) for r in ROWS[1:] if r["kind"] not in (2, 4)})
    for u, n in names.items():
        ops.append({"op": "set_unit_settings", "unit": u, "name": n})
    ops.append({"op": "set_tech_settings", "tech": "Lockdown", "use_default": False, "available": False, "researched": False})
    ops.append({"op": "set_scenario", "name": TITLE, "description": "Aiur, after the Overmind fell. The Norad II is down in the jungle, the Zerg are feral, and the Tal'darim watch from the dark. Keep the rescue Beacon in its wreck lit for ten nights. Mine, make gas, hunt and build by day. Hold the light by night."})
    ops.append({"op": "set_briefings", "briefings": [{"players": [1], "actions": [
        {"type": "objectives", "text": "Keep the Beacon lit for ten nights."},
        {"type": "text", "text": "Aiur. The Overmind is dead, the Protoss are gone, and the Zerg they left behind are feral. The Norad II went down here with a squad of Ghosts. The rescue Beacon in the wreck still runs, and everything in the jungle can see it. Ten nights.", "time": 12000}]}]})
    cli("apply", path, "-", "--label", "furnish", inp=json.dumps({"ops": ops}))


COPY = ("Graphics", "Target Flags", "Weapon Behavior", "Remove After", "Explosion Type", "Inner Splash Range", "Medium Splash Range", "Outer Splash Range", "Attack Angle", "Launch Spin", "Forward Offset", "Upward Offset", "Icon",
        "Target Error Message", "Damage Upgrade")


def tooltips():
    """The texts of the command card. Those that the triggers write have room for the longest text, and each starts as its own text:
    equal texts share their bytes."""
    cap = lambda s: s[0].upper() + s[1:]
    tips = {k: PLAIN + k + " " * 190 for k in TIP_KEYS if k.startswith(("slot", "aug", "weap", "abil", "feed", "reroll", "heal0", "speed0"))}
    for i, w in enumerate(SPELLS):
        k = SLOT_KEYS[w["slot"]]
        native = w["cast"] in ("unit", "point")
        tips["spell%d" % i] = (k.lower() + "\x03" if native else PLAIN) + "%s (%s)\n%s." % (w["name"], k, cap(w["says"])) + ("" if native else "\nEnergy: %d" % w["energy"])
    room = lambda s, n=100: s + " " * max(0, n - len(s))
    for i, w in enumerate(WEAPONS):
        tips["weap%d" % i] = room(PLAIN + "%s\n%s\nNot yours yet: upgrades (T) and crates bring it" % (w["name"], w["says"]) + effects_of(w["key"]), 330)
    for i in ABILITIES:
        tips["abil%d" % i] = room(PLAIN + "%s\n%s\nNot yours yet: upgrades (T) and crates bring it" % (SPELLS[i]["name"], SPELLS[i]["says"]), 160)
    for i, w in enumerate(START_WEAPONS):
        tips["first%d" % i] = PLAIN + "%s (%s)\n%s" % (WEAPONS[w]["name"], SLOT_KEYS[i], WEAPONS[w]["says"]) + effects_of(WEAPONS[w]["key"])
    # A tooltip's first byte is the button's key, the second the kind of cost line: 1, the unit's, from units.dat.
    for i, s in enumerate(BUILD_ADDONS + DEFENSES):
        tips["addon%d" % i] = PLAIN + "Build %s\n%s\nStop, and right-click it later to build on" % (s[2], s[7])
    tips["addons"] = PLAIN + "Add-ons\nBuildings that stand on their own, each with one use."
    tips["scan"] = "S\x01Scan (S)\nFinds the nearest place not yet searched"
    tips["process"] = "R\x01Convert (R)\n%d minerals become %d gas" % (REFINE_M, REFINE_E)
    tips["unconvert"] = "\x1b\x01Cancel the conversion (Esc)\nYou get the minerals back"
    for k, u, v, name, key, icon, says in UPGRADES:
        tips["up_" + k] = "%s\x01%s (%s)\n%s" % (key, name, key, says)
    tips["nuke"] = "N\x01Arm a nuke (N)\nThe Ghost launches it. The silo holds one"
    tips["launch"] = "n\x03Nuclear strike (N)\nChoose a place and stand still until it lands.\nIt spares nobody: not you, not the Beacon"
    tips["deploy"] = PLAIN + "Deploy\n" + ", ".join(g["name"] for g in GADGETS)
    for i, g in enumerate(GADGETS):
        tips["gad%d" % i] = PLAIN + "%s\n%s.\nEnergy: %d" % (g["name"], g["says"], g["energy"])
        tips["gadwait%d" % i] = PLAIN + "%s\nNot ready yet: it takes %d seconds" % (g["name"], g["cd"])
    for i, p in enumerate(PATHS):
        if p:
            tips["path%d" % i] = PLAIN + "%s\n%s.\n%s.\nRanks grow with: %s" % (p["name"], p["says"], cap(p["more"]), p["what"])
    for i, t in enumerate(THREATS):
        tips["threat%d" % i] = PLAIN + "%s\n%s" % (t[0], t[3])
    tips["defend"] = PLAIN + "Defenses\n" + ", ".join(s[2] for s in DEFENSES)
    tips["dare"] = PLAIN + "Dare the night\nA second omen for tonight, the Zerg get\nstronger by it. Survive: one more draft,\nminerals and gas"
    tips["dare0"] = PLAIN + "Dare the night: by day, once, from day 2 on"
    tips["militia"] = "M\x01Train militia (M)\nIt fights where you send it.\nIt stays until it falls"
    tips["unheal"] = "\x1b\x01Cancel the Heal (Esc)\nYou come out"
    tips["out"] = "U\x01Out (U)\nThe Ghost comes out of the tower"
    for i, n in enumerate(("the camp", "the temple (northwest)", "the cinder fields (northeast)", "the mire (southwest)", "the crater (southeast)")):
        tips["gate%d" % i] = PLAIN + "Travel to " + n
    tips.update(heal=PLAIN + "Heal (Z)\nGives back a third of your hit points.\nEnergy: 20", speed=PLAIN + "Speed (X)\nRun for 4 seconds.\nEnergy: 12", draft=PLAIN + "Upgrade (T)\nKeep 1 of 3.", craft=PLAIN + "Gear (C)\nChange your weapon or ability, feed the\nBeacon, dare the night.",
                build=PLAIN + "Build (D)\nThe add-ons: " + ", ".join(s[2] for s in BUILD_ADDONS) + ".", back=PLAIN + "Back", status=PLAIN + "status" + " " * 440, weapons=PLAIN + "Weapons", abilities=PLAIN + "Abilities", repair=PLAIN + "Repair the Beacon\n%d minerals" % REPAIR[0],
                wake=PLAIN + "Wake the gate (R)\n50 minerals, 20 gas", travel=PLAIN + "Travel (R)", strike=PLAIN + "Clean strike (R)\nPress it in the green: more minerals", wrath=PLAIN + "Wrath of Aiur (V)\nBurns every enemy around you.\nKills fill it again.", noab=PLAIN + "No ability yet (W)\nUpgrades (T) and crates bring one.",
                cheats=PLAIN + "Cheats\nFor a playtest.", cheat1=PLAIN + "Money\n1000 minerals and 500 gas", cheat2=PLAIN + "Essence\nEnough for a draft", cheat3=PLAIN + "Heal\nFull health and energy, and the Beacon repaired",
                cheat4=PLAIN + "Skip ahead\nOn to the next day or night", cheat5=PLAIN + "Everything\nAll weapons and abilities")
    return tips


def dat(project):
    # set_string counts the game texts from 0, the game itself (labels, buttons, Change a game text) from 1.
    get = lambda table, entry: {f["field"]: f["value"] for f in cli("project-data", project, table, "--entry", str(entry))["fields"]}
    ops = []
    field = lambda table, entry, name, value: ops.append({"op": "set_field", "table": table, "entry": entry, "field": name, "value": value})
    fields = lambda table, entry, row: [field(table, entry, k, v) for k, v in row.items()]
    for w, label in zip(WEAPONS, LABEL):
        like = get("weapons", w["like"])
        row = {k: like[k] for k in COPY if k in like}
        row.update({"Weapon Type": 3, "Target Flags": 3, "Minimum Range": 0, "Damage Factor": 1, "Damage Bonus": 0, "Damage Amount": w["base"] // 10, "Weapon Cooldown": w["cd"], "Maximum Range": w["rng"], "Label": label})
        row.update(w["look"])
        ops.append({"op": "set_string", "index": label - 1, "text": w["name"]})
        fields("weapons", w["id"], row)
        if w["key"] == "storm":         # each player's weapon and its twin start as the Storm Rifle: the triggers copy the one in the hand
            for h in HEROES:
                fields("weapons", h["w"], row)
                fields("weapons", h["t"], row)
    for w in SPELLS:                                # type 4 ignores armor and size
        if w["id"] != 130:
            row = {"Target Flags": 3, "Minimum Range": 0, "Maximum Range": 320, "Damage Factor": 1, "Damage Bonus": 0, "Weapon Type": 4, "Remove After": 255, "Attack Angle": 128, "Damage Amount": 12 * w["pct"] // 100}
            if w["look"] is None:
                row = {"Maximum Range": 320}
            row.update(w["look"] or {})
            fields("weapons", w["id"], row)
    for b in BOSSES:
        row = {"Target Flags": 3, "Minimum Range": 0, "Damage Factor": 1, "Damage Bonus": 0, "Weapon Type": 4, "Remove After": 255, "Attack Angle": 64, "Damage Amount": b["sp_dmg"]}
        row.update(b["sp_look"])
        fields("weapons", b["sp"], row)
    for f in (154, 166):                            # slow shots: a step to the side saves the hero
        fields("flingy", f, {"Speed": 1700, "Acceleration": 400})
    for r in ROWS[1:]:
        if r["w"] != 130:
            fields("weapons", r["w"], {"Damage Factor": 1, "Damage Bonus": 0})
            if r.get("cd"):
                field("weapons", r["w"], "Weapon Cooldown", r["cd"])
    for c in COMPANIONS:
        for w in {c["w"], c.get("w2", 130)} - {130}:
            fields("weapons", w, {"Damage Factor": 1, "Damage Bonus": 0})
    # The turret's weapon is an entry of its own, for ground and air.
    like = get("weapons", 8)
    # The trap keeps its place in weapons.dat, 96. The Missile Turret shoots at what flies, far, with a splash. The militia's rifle is an entry of its own: the marine's is the alarm's.
    fields("weapons", AIR_WEAPON, dict({k: like[k] for k in COPY if k in like}, **{"Weapon Type": 3, "Target Flags": 1, "Minimum Range": 0, "Damage Factor": 1, "Damage Bonus": 0, "Damage Amount": 16, "Weapon Cooldown": 15, "Maximum Range": 288, "Explosion Type": 3, "Inner Splash Range": 12, "Medium Splash Range": 28, "Outer Splash Range": 44}))
    rifle = get("weapons", 0)
    fields("weapons", MILITIA_WEAPON, dict({k: rifle[k] for k in COPY if k in rifle}, **{"Weapon Type": 3, "Target Flags": 3, "Minimum Range": 0, "Damage Factor": 1, "Damage Bonus": 0, "Damage Amount": 7, "Weapon Cooldown": 14, "Maximum Range": 160, "Label": rifle["Label"]}))
    fields("units", MILITIA, {"Ground Weapon": MILITIA_WEAPON, "Air Weapon": MILITIA_WEAPON, "Hit Points": 70, "Mineral Cost": MILITIA_COST[0], "Vespene Cost": MILITIA_COST[1], "Build Time": MILITIA_COST[2] * 24, "Supply Required": 2, "Sight Range": 9})
    # The room for militia is the Terran supply: nothing else takes any.
    for u in [h["u"] for h in HEROES] + [ALARM, HYDRA, BROOD]:
        field("units", u, "Supply Required", 0)
    for e in TALDARIM:
        field("units", e["u"], "Shield Enable", 0)
    for u in (ARC, BARRACKS):
        field("units", u, "Supply Provided", 0)
    for s in DEFENSES:
        field("units", s[1], "Armor", 3)
    fields("weapons", TURRET_WEAPON, dict({k: like[k] for k in COPY if k in like}, **{"Weapon Type": 3, "Target Flags": 3, "Minimum Range": 0, "Damage Factor": 1, "Damage Bonus": 0, "Damage Amount": 10, "Weapon Cooldown": 16, "Maximum Range": 200, "Explosion Type": 1}))
    for u in (TURRET, get("units", TURRET)["Subunit 1"]):
        if u != 228:
            fields("units", u, {"Ground Weapon": 130, "Air Weapon": AIR_WEAPON, "Max Ground Hits": 0, "Max Air Hits": 1, "Target Acquisition Range": 9})
    fields("units", TRAP, {"Ground Weapon": TURRET_WEAPON})
    # The Ghost moves by its flingy values, so the triggers can change its speed. Its animation sets the speed back to 1024 each frame, so the acceleration has to be large.
    fields("flingy", 74, {"Movement Control": 0, "Speed": 1080, "Acceleration": 1500, "Halt Distance": 1, "Turn Radius": 127})
    # All players' heroes are Ghosts, whatever the unit type was. The flag: it sees the burrowed. Right-click 4: a mineral field is an order to mine it.
    # A right-click on a node is a walk to it (Right-click Action 1), and the triggers do the work. StarCraft: Remastered lets only a worker harvest, and a worker that harvests
    # writes where a Ghost keeps its nuke target: the game crashes.
    ghost = get("units", GHOST)
    for h in HEROES:
        fields("units", h["u"], dict({k: v for k, v in ghost.items() if h["u"] != GHOST and k not in ("Unit Map String", "Broodwar Unit Flag", "Staredit Group Flags", "Staredit Availability Flags")},
                                     **{"Sight Range": 11, "Special Ability Flags": ghost["Special Ability Flags"] | 1 << 15, "Right-click Action": 1, "Portrait": h["face"],
                                        "Ground Weapon": h["w"], "Air Weapon": h["w"], "Max Ground Hits": 1, "Max Air Hits": 1}))
    # Hit points, no shields, no power needed, no permanent cloak.
    flags = lambda u, off: field("units", u, "Special Ability Flags", get("units", u)["Special Ability Flags"] & ~off)
    for u, hp in [(s[1], s[8]) for s in BUILDS] + [(BEACON, BEACON_HP)]:
        fields("units", u, {"Hit Points": hp, "Shield Enable": 0})
        flags(u, 1 << 19)
    field("units", BEACON, "Portrait", 65535)          # the wreck has no face
    # Add-ons stand on their own: without the add-on flag the Ghost can place one anywhere, and it stays the player's. The game takes the cost and the time.
    for s in ADDONS:
        fields("units", s[1], {"Special Ability Flags": get("units", s[1])["Special Ability Flags"] & ~(1 << 1), "Mineral Cost": s[3], "Vespene Cost": s[4], "Build Time": ADDON_TIME * 24})
    # A scan and a load of gas: trained, with a cost and a time, then taken away by the triggers.
    fields("units", PROCESS_UNIT, {k: v for k, v in get("units", STAND_IN).items() if "Sound" not in k})       # (a building has no sounds of its own)
    # What a building trains here is never seen: it has the Map Revealer's empty picture, and the triggers take it away in the frame it comes out.
    for u in [SCAN_UNIT, PROCESS_UNIT] + [u[1] for u in UPGRADES]:
        fields("units", u, {"Graphics": get("units", 101)["Graphics"], "Shield Enable": 0})      # (a hit on a shield looks for its place on the picture: with an empty one the game crashes)
    for u, (m, e, sec) in [(SCAN_UNIT, SCAN), (PROCESS_UNIT, PROCESS), (NUKE, NUKE_COST), (HEAL_UNIT, (0, 0, HEAL_TIME))] + [(u[1], UP_COST) for u in UPGRADES]:
        fields("units", u, {"Mineral Cost": m, "Vespene Cost": e, "Supply Required": 0, "Build Time": sec * 24, **({"Ready Sound": 0} if u < 106 else {})})      # (only the units before the buildings have sounds)
    # The Watchtower sees far and finds what hides (a detector).
    # The Watchtower: the Ghost goes in and hides (only a Bunker lets the one in it shoot). It sees far and finds what hides.
    # The Floor Gun Trap: a building of the Terrans, so the Ghost can place it, with the Comsat's picture while it is built, and one the triggers can make. Its own orders hide it in the ground until a Zerg comes near.
    fields("units", TRAP, {"Special Ability Flags": get("units", TRAP)["Special Ability Flags"] | 1, "Staredit Group Flags": 18, "Construction Animation": get("units", SCANNER)["Construction Animation"],
                           "Staredit Availability Flags": get("units", TRAP)["Staredit Availability Flags"] | 2})        # (the triggers make the finished one: see "Traps")
    fields("units", TOWER, {"Sight Range": 11, "Special Ability Flags": get("units", TOWER)["Special Ability Flags"] & ~(1 << 1) | 1 << 15, "Space Provided": 1})
    # A stun mine is a Spider Mine as the game has it: it burrows, pops up at an enemy near and goes off. Its blast is a maelstrom on the area, with no damage
    # (the triggers put a new mine in its place, see "Stun mines")
    fields("weapons", MINE_WEAPON, {"Damage Amount": 0, "Damage Bonus": 0, "Explosion Type": 22, "Graphics": 172, "Weapon Behavior": 4, "Target Flags": 1, "Minimum Range": 0, "Maximum Range": 2 * SIZE})
    field("units", MINE, "Special Ability Flags", get("units", MINE)["Special Ability Flags"] | 1 << 29)
    flags(GATE, 1 << 19)
    flags(CONTACT, 1 << 22)
    flags(DRONE, 1 << 3)            # a worker takes rocks and packs with it, and the game stops when it dies with one
    for b in BOSSES:
        field("units", b["u"], "Shield Enable", 0)
    field("units", COMPANIONS[3]["u"], "Shield Amount", 60)
    # The sparks of mining: a unit that nothing can hit, block or select, with the picture of an SCV's cut. Its own script (237) deals the SCV's damage,
    # which crashes the game without an SCV; 374 goes around, but three ticks a frame. 339 (image 680's) shows frames 0 to 7 one tick each, again and again, and does nothing else.
    fields("units", SPARKLER, {"Special Ability Flags": 1 << 2 | 1 << 29, "Comp AI Idle": 23, "Human AI Idle": 23, "Return to Idle": 23, "Attack Unit": 23, "Attack Move": 23, "Air Weapon": 130, "Max Air Hits": 0, "Right-click Action": 0, "Sight Range": 0, "Target Acquisition Range": 0})
    fields("sprites", SPARKLER_SPRITE, {"Image File": SPARKS, "Health Bar": 0, "Sel.Circle Image": 0})
    fields("images", SPARKS, {"Iscript ID": 339, "Use Full Iscript": 0})
    # The cage over a survivor: it stands, does nothing and can be shot to pieces. Its picture is the overlay of an infested Command Center (image 101, a loop of three frames).
    fields("units", CAGE, {"Special Ability Flags": 1 << 2, "Hit Points": CAGE_HP, "Shield Enable": 0, "Armor": 0, "Elevation Level": 5, "Unit Size Left": 8, "Unit Size Up": 8, "Unit Size Right": 8, "Unit Size Down": 8,
                           "Comp AI Idle": 23, "Human AI Idle": 23, "Return to Idle": 23, "Attack Unit": 23, "Attack Move": 23, "Ground Weapon": 130, "Max Ground Hits": 0, "Air Weapon": 130, "Max Air Hits": 0,
                           "Right-click Action": 0, "Sight Range": 0, "Target Acquisition Range": 0})
    # (it runs when shot, whatever flingy.dat says: the trigger "Cages stay" brings it back)
    fields("sprites", CAGE_SPRITE, {"Image File": CAGE_IMAGE})
    # Its own script (60) has no walk: when the Zerg's AI tells it to move, the game hangs. 135 loops the same three frames and has every animation a unit that walks asks for.
    fields("images", CAGE_IMAGE, {"Iscript ID": 135, "Use Full Iscript": 1})
    fields("images", CAGE_IMAGE, {"Clickable": 1})
    ops.append({"op": "set_string", "index": CAGE, "text": "Zerg Cage"})
    # Two more units that are only a picture: the ring of a shell that falls, and a glow.
    # The tentacle that strikes where the dust was: a Sunken Colony's, out of the ground and back, with a script that only plays frames (the Sunken's own deals damage).
    fields("images", TENT_IMAGE, {"Iscript ID": TENT_SCRIPT, "Use Full Iscript": 0})
    for u, sprite, image, anim in ((MARK, 487, DUST, None), (GLOW, 196, 998, 374), (TENT, TENT_SPRITE, TENT_IMAGE, None), (BLOOD, BLOOD_SPRITE, BLOOD_IMAGE, None)):
        fields("units", u, {"Elevation Level": 1, "Unit Size Left": 0, "Unit Size Up": 0, "Unit Size Right": 0, "Unit Size Down": 0, "Special Ability Flags": 1 << 2 | 1 << 29, "Comp AI Idle": 23, "Human AI Idle": 23, "Return to Idle": 23, "Attack Unit": 23, "Attack Move": 23, "Air Weapon": 130, "Ground Weapon": 130,
                            "Max Air Hits": 0, "Right-click Action": 0, "Sight Range": 0, "Target Acquisition Range": 0, "Shield Enable": 0})
        fields("sprites", sprite, {"Image File": image, "Health Bar": 0, "Sel.Circle Image": 0})
        if anim:
            fields("images", image, {"Iscript ID": anim, "Use Full Iscript": 0})
    field("units", TENT, "Elevation Level", 12)
    fields("units", BARU, {"Graphics": INVISIBLE, "Shield Enable": 0, "StarEdit Placement Box Width": min(BAR_W, 255), "StarEdit Placement Box Height": BAR_H, "Sight Range": 1, "Target Acquisition Range": 0, "Comp AI Idle": 23, "Human AI Idle": 23})
    fields("units", ALARM, {"Special Ability Flags": 1 << 2, "Elevation Level": 1, "StarEdit Placement Box Width": 32, "StarEdit Placement Box Height": 32, "Sight Range": 2, "Target Acquisition Range": 0, "Comp AI Idle": 23, "Human AI Idle": 23, "Hit Points": 10000})
    fields("units", STRIKER, {"Air Weapon": 0, "Max Air Hits": 1, "Ground Weapon": MINE_WEAPON, "Max Ground Hits": 1, "Sight Range": 0, "Target Acquisition Range": 0, "Comp AI Idle": 23, "Human AI Idle": 23})
    fields("weapons", 0, {"Damage Amount": 1, "Maximum Range": 2 * SIZE})         # over the hero it strikes
    # Effects and gadgets (effects.py). The picture of a frame needs the flag 1 << 28: without it a new unit always faces up, and only frame 0 would show.
    ghostly = {"Unit Size Left": 0, "Unit Size Up": 0, "Unit Size Right": 0, "Unit Size Down": 0, "Comp AI Idle": 23, "Human AI Idle": 23, "Return to Idle": 23, "Attack Unit": 23, "Attack Move": 23, "Air Weapon": 130, "Ground Weapon": 130,
               "Max Air Hits": 0, "Max Ground Hits": 0, "Right-click Action": 0, "Sight Range": 0, "Target Acquisition Range": 0, "Shield Enable": 0, "Supply Required": 0}
    fields("units", FRAME, dict(ghostly, **{"Special Ability Flags": 1 << 2 | 1 << 28 | 1 << 29, "Elevation Level": 18}))
    assert get("sprites", FRAME_SPRITE)["Image File"] == FRAME_IMAGE
    fields("sprites", FRAME_SPRITE, {"Health Bar": 0, "Sel.Circle Image": 0})
    for image, n, script in FILMS.values():
        assert n <= 17 and get("images", image)["Iscript ID"] == script and get("images", image)["Gfx Turns"] == 0 and get("images", image)["Use Full Iscript"] == 0, image
    fields("units", EMITTER, dict(ghostly, **{"Special Ability Flags": 1 << 2 | 1 << 29, "Elevation Level": 4}))
    fields("sprites", EMITTER_SPRITE, {"Image File": EMITTER_IMAGE, "Health Bar": 0, "Sel.Circle Image": 0})
    fields("units", SWEEP, {"Sight Range": 0, "Staredit Availability Flags": get("units", SWEEP)["Staredit Availability Flags"] | 2})      # (without it Create Unit makes no sweep, and no effect shows)
    fields("images", CARRIER_IMAGE, {"Iscript ID": HIDE_SCRIPT, "Use Full Iscript": 0, "Shield Overlay": 0, "Clickable": 0})
    # The Map Revealer has a picture, a grey dish of 4 frames. It must keep its script: the cast (animation 32) works in no other. A picture that turns shows the frame plus the
    # direction, and one that faces 8 or more has no such frame: nothing is drawn.
    fields("images", REVEALER_IMAGE, {"Gfx Turns": 1, "Clickable": 0})
    # The gun is a Map Revealer in all but its type. The game keeps Map Revealers (101) and sweeps (33) in a list of their own, and when a unit dies it does not make those forget it:
    # a real one shoots at the dead unit, and the game crashes when the missile looks for it. A unit of any other type is told. It must never die either: its death is an
    # "end" with no wait, and the game hangs.
    revealer = get("units", 101)
    for gun in GUN_UNITS:
        fields("units", gun, {k: v for k, v in revealer.items() if v != get("units", gun).get(k) and k != "Unit Map String"})
        fields("units", gun, dict(ghostly, **{"Unit Direction": 8, "Sight Range": 1, "Special Ability Flags": revealer["Special Ability Flags"] | 1 << 28 | 1 << 29 | 1 << 2}))
    fields("units", CARRIER, {"Unit Size Left": 0, "Unit Size Up": 0, "Unit Size Right": 0, "Unit Size Down": 0, "Sight Range": 1, "Supply Required": 0, "Shield Enable": 0, "Special Ability Flags": get("units", CARRIER)["Special Ability Flags"] | 1 << 29})
    fields("units", INTERCEPTOR, {"Supply Required": 0, "Sight Range": 1, "Special Ability Flags": get("units", INTERCEPTOR)["Special Ability Flags"] | 1 << 29})
    fields("weapons", INTERCEPTOR_WEAPON, {"Weapon Type": 4, "Damage Bonus": 0})
    for g in GUNS:                 # the spell orders of the Medic and the Corsair, free of energy and technology (44), with the cast of a Map Revealer (animation 32)
        fields("weapons", g["id"], dict({"Weapon Type": 4, "Target Flags": 3, "Weapon Behavior": 1, "Remove After": 120, "Minimum Range": 0, "Maximum Range": 420, "Damage Factor": 1, "Damage Bonus": 0, "Damage Amount": 12 * g["pct"] // 100,
                                         "Attack Angle": 128, "Launch Spin": 0, "Forward Offset": 0, "Upward Offset": 0, "Damage Upgrade": 60}, **g["look"]))
        fields("orders", g["order"], {"Targeting": g["id"], "Energy": 44, "Animation": 32, "Use Weapon Targeting": 0})
    for s, r in enumerate(ROCKS, NODE_SPRITE):       # triggers can create only what the editor can place
        field("sprites", s, "Image File", r["images"][0])
        for n in r["images"]:
            field("images", n, "Clickable", 1)
        fields("units", r["u"], {"Staredit Availability Flags": 343, "Special Ability Flags": 545261568 & ~0x800})  # not a pick-up: the game would keep its place in the bytes where a mineral field has its queue, and freeze when the hero dies at it
    for u in SIGNALS.values():
        fields("units", u, {"Mineral Cost": 0, "Vespene Cost": 0, "Supply Required": 0, "Build Time": 30000})
    # StarCraft keeps its own table of texts, so ours must fit in it: what buildings and upgrades ask for, which this map never shows, goes.
    # (and the names of the campaigns' AI scripts). When it does not fit, every text falls back to the game's own.
    for i in [*range(500, 549), *range(700, 758), *range(1047, 1145), *range(1342, 1516), *range(1520, 1536)]:
        ops.append({"op": "set_string", "index": i, "text": "-"})
    for n, i in enumerate((STAT_DETECTOR, STAT_KILLS)):        # not the same text: the table would keep one for both
        ops.append({"op": "set_string", "index": i - 1, "text": " " * (STAT_ROOM + n)})
    for k, text in tooltips().items():
        ops.append({"op": "set_string", "index": TIPS[k] - 1, "text": text})
    folder_ = os.path.join(os.path.dirname(project), "dat")
    os.makedirs(folder_, exist_ok=True)
    is_ghost = [0xFF02, GHOST]
    lists = [{"kind": "tech use", "entry": t, "used": True, "ops": [is_ghost]} for t in sorted({t for o, t in CASTS.values()} | {10})] + [{"kind": "tech use", "entry": NEVER, "used": True, "ops": [[0xFF0F], is_ghost]}]
    # The game has room for 4260 bytes of these lists, and a full block breaks the key presses: technologies that nobody has here give theirs.
    lists += [{"kind": "tech use", "entry": t, "used": False, "ops": []} for t in (0, 1, 3, 5, 7, 11)]
    # The same for the units: nobody builds a Protoss building here (the triggers make the lights and the Regen Stations). Without their lists all of the
    # units' lists fit where the game keeps them: the Floor Gun Trap's was past it, and Hyperion, which copies only that room, would not build it.
    lists += [{"kind": "units", "entry": u, "used": False, "ops": []} for u in (154, 155, 156, 157, 159, 160, 162, 163, 164, 165, 166, 167, 169, 170, 171, 172)]
    lists += [{"kind": "units", "entry": u, "used": False, "ops": []} for u in [106, 109, 110, 113, 114, 116, 122, 123, 125] + list(range(130, 143)) + [144, 146, 149, 5, 12, 58] if u not in {s[1] for s in ADDONS}]
    lists += [{"kind": "units", "entry": u, "used": True, "ops": [is_ghost]} for u in SIGNALS.values()]
    lists += [{"kind": "units", "entry": MILITIA, "used": True, "ops": [[0xFF02, BARRACKS]]}]
    lists += [{"kind": "units", "entry": s[1], "used": True, "ops": [is_ghost]} for s in ADDONS]
    lists += [{"kind": "units", "entry": SCAN_UNIT, "used": True, "ops": [[0xFF02, SCANNER]]}, {"kind": "units", "entry": PROCESS_UNIT, "used": True, "ops": [[0xFF02, MILL]]}, {"kind": "units", "entry": HEAL_UNIT, "used": True, "ops": [[0xFF02, TOWER]]}]
    lists += [{"kind": "units", "entry": u[1], "used": True, "ops": [[0xFF02, SHOP]]} for u in UPGRADES] + [{"kind": "units", "entry": NUKE, "used": True, "ops": [[0xFF02, SILO], [0xFF10]]}]
    # The order to paint a target for a nuke.
    lists += [{"kind": "orders", "entry": 126, "used": True, "ops": [is_ghost]}]
    # A right-click on a mineral field: the game asks this of the order it makes.
    lists += [{"kind": "orders", "entry": 85, "used": True, "ops": [is_ghost]}]
    # The Ghost builds the add-ons as an SCV does: order 30, build a Terran building.
    lists += [{"kind": "orders", "entry": 30, "used": True, "ops": [is_ghost]}]
    with open(os.path.join(folder_, "requirements.json"), "w", encoding="utf-8") as h:
        json.dump({"version": 1, "lists": lists}, h)
    first = [[1, 230, 0x428F30, 0x424380, 0, 0, 666, 0]] + [[i, 230, RESEARCHED, 0x424380, NEVER, 0, 666, 0] for i in range(2, 10)]
    with open(os.path.join(folder_, "buttons.json"), "w", encoding="utf-8") as h:
        # The Comsat and the lab: one button each, that trains a scan or a research (0x4282D0: always there, 0x4234B0: make a unit).
        own = [{"set": u, "buttons": [[1, icon, 0x4282D0, 0x4234B0, 0, made, TIPS[k], 0]]} for u, icon, made, k in ((SCANNER, SCANNER, SCAN_UNIT, "scan"), (MILL, 233, PROCESS_UNIT, "process"))]      # 233: Return Cargo
        own.append({"set": SHOP, "buttons": [[i, u[5], 0x4282D0, 0x4234B0, 0, u[1], TIPS["up_" + u[0]], 0] for i, u in enumerate(UPGRADES, 1)]})
        own.append({"set": SILO, "buttons": [[1, NUKE, 0x428960, 0x4234B0, NUKE, NUKE, TIPS["nuke"], 0]]})
        # The Watchtower: one button, out (0x423B00: unload, all from a building).
        own.append({"set": TOWER, "buttons": [[1, 309, 0x4282D0, 0x423B00, 0, 0, TIPS["out"], 0], [9, 236, 0x428530, 0x423490, 0, 0, TIPS["unheal"], 0]]})      # Esc: cancel the Heal (the last one in the queue)
        own[1]["buttons"].append([9, 236, 0x428530, 0x423490, 0, 0, TIPS["unconvert"], 0])      # Esc: cancel the last load in the queue
        own.append({"set": BARRACKS, "buttons": [[1, MILITIA, 0x4282D0, 0x4234B0, 0, MILITIA, TIPS["militia"], 0], [9, 236, 0x428530, 0x423490, 0, 0, TIPS["unconvert"], 0]]})
        json.dump({"version": 1, "sets": [{"set": SET, "buttons": first}] + own}, h)
    f = os.path.join(os.path.dirname(project), "dat-ops.json")
    with open(f, "w", encoding="utf-8") as h:
        json.dump(ops, h)
    cli("project-data-apply", project, f)
    os.remove(f)


def make(folder, test=False, base=None, lab=False):
    os.makedirs(folder)
    path = os.path.join(folder, "base.scx")
    if base:
        shutil.copyfile(base, path)
        cli("open", path)
    else:
        terrain.make(path)
    ground = Ground(cli("get", path, "walk")["walk"]["rows"])
    if sum(map(sum, ground.tile)) > TILES * TILES * .95:
        raise SystemExit("the terrain is blank: was it saved?")
    cli("save", path, "--anyway")
    shutil.copyfile(path, os.path.join(folder, "terrain.scx"))        # for --terrain: base.scx has its units already, and would get them twice
    world = plan(ground)
    world["walk"] = [sum(ground.tile[y][x + i] << i for i in range(24)) for y in range(TILES) for x in range(0, TILES, 24)]
    world["gates"] = [fit(path, GATE, *p) for p in world["gates"]]
    furnish(path, world)
    cli("save", path)
    for s in OWN_SOUNDS:
        cli("add-file", path, "staredit\\wav\\" + s, os.path.join(SND_DIR, s))
    cli("project-new", folder, TITLE, path)
    project = os.path.join(folder, TITLE, "project.stardraft")
    dat(project)
    game.build(world, os.path.join(folder, TITLE, "triggers.json"), test, lab)
    r = subprocess.run([terrain.CLI, "project-build", project], capture_output=True, text=True, encoding="utf-8")
    d = json.loads(r.stdout)
    with open(os.path.join(folder, TITLE, "generated", "strings.eps"), encoding="utf-8") as f:
        assert "f_repmovsd_epd(f_epdread_epd" in f.read(), "the texts take more room than the game's own table: StarCraft: Remastered would show its own texts. Free some in dat()"
    out = os.path.join(folder, TITLE, TITLE + "_EUD.scx")
    if not d.get("built") or not os.path.exists(out):
        raise SystemExit(json.dumps(d, indent=1)[:8000])
    for k in ("trigger_problems", "warnings"):
        if d.get(k):
            print(k, json.dumps(d[k])[:3000])
    with open(os.path.join(folder, "world.json"), "w") as f:
        json.dump(world, f)
    return out, world


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("folder")
    a.add_argument("--test", action="store_true")
    a.add_argument("--terrain")
    a.add_argument("--lab", action="store_true", help="the hero starts by a cage, and tentacles strike beside it: to look at one thing")
    a = a.parse_args()
    out, world = make(a.folder, a.test, a.terrain, a.lab)
    print(out, {k: len(v) for k, v in world.items()})
