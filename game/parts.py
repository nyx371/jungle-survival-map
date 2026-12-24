"""Triggers in Definitions (the parts that others run), the triggers on map start, and the command card."""
from rules import *
from effects import fx

# --- The command card ------------------------------------------------------------------------------------------------
ALWAYS, RESEARCHED, USE_TECH, MAKE = 0x4282D0, 0x4294E0, 0x423F70, 0x4234B0
HIDDEN = 0x428480               # "It carries resources": never true for the hero, so the place is empty
NEVER = 12                      # a technology that nobody has: its button is gray
SET = 1                         # the Ghost's own button set
# Texts of the game (stat_txt.tbl) that become tooltips here: texts of buttons that this map never shows.
TIP_KEYS = (["spell%d" % i for i in range(len(SPELLS))] + ["slot%d" % i for i in range(3)] + ["aug%d" % i for i in (1, 2, 3)] + ["weap%d" % i for i in range(len(WEAPONS))] + ["abil%d" % i for i in ABILITIES] + ["first%d" % i for i in range(3)]
             + ["gate%d" % i for i in range(5)] + "heal heal0 speed speed0 draft craft build back reroll weapons abilities feed repair wake travel noab strike wrath status cheats cheat1 cheat2 cheat3 cheat4 cheat5".split()
            + ["addon%d" % i for i in range(len(BUILD_ADDONS + DEFENSES))] + ["addons", "scan", "process", "unconvert", "out"])
# A tooltip starts with two bytes that the game does not show: the key, and the kind of cost line (1: the unit's, and these cost nothing).
PLAIN = "\x01\x01"
TIPS = dict(zip(TIP_KEYS, range(575, 575 + len(TIP_KEYS))))
assert max(TIPS.values()) < 664            # from there on: texts of buttons that this map shows
MORE_TIPS = ["up_" + u[0] for u in UPGRADES] + ["nuke", "launch", "unheal", "deploy"] + ["gad%d" % i for i in range(len(GADGETS))] + ["gadwait%d" % i for i in range(len(GADGETS))]
MORE_TIPS += ["path%d" % i for i in range(1, len(PATHS))] + ["defend", "dare", "dare0", "militia"] + ["threat%d" % i for i in range(len(THREATS))]
TIPS.update(zip(MORE_TIPS, range(701, 701 + len(MORE_TIPS))))     # what units require
FEED = "15 + 8 * fed"            # gas


def effects_of(key):
    """The lines of a tooltip that tell what tuning opens for a weapon."""
    return "".join("\nLevel %d %s: %s" % (n, name, says) for n, (name, says) in zip(LEVELS, LEVEL_FX[key]))


def tip(k, text):
    return act("settbl", string=TIPS[k], text=PLAIN + text, lang="any")


def button(place, icon, do, what, text, off=None):
    """A button of the card; off: a gray one, with its own tooltip."""
    c, ca = (RESEARCHED, NEVER) if off else (ALWAYS, 0)
    return act("btnreplace", set=SET, index=place - 1, button="%s,%s,%d,%d,%s,%s,%s,%s" % (place, icon, c, do, ca, what, text, off or 0))


def signal(place, icon, k, text, off=None):
    return button(place, icon, MAKE, SIGNALS[k], text, off)


def none(p):
    return act("btnreplace", set=SET, index=p - 1, button="%d,230,%d,%d,0,0,0,0" % (p, HIDDEN, MAKE))


def card():
    back = signal(9, 236, "9", TIPS["back"])

    launch = lambda p: button(p, 262, 0x423A40, 0, TIPS["launch"])

    def pays(m, e, p, icon, k, t):
        return IfElse(has(m, e), signal(p, icon, k, TIPS[t]), signal(p, icon, k, TIPS[t], TIPS[t]))
    menus = {
        1: [[choose("a%d" % i, [(n, signal(i, a[4], str(i), TIPS["aug%d" % i])) for n, a in enumerate(AUGMENTS)]) for i in (1, 2, 3)], [none(p) for p in (4, 5, 6, 8)], pays("rrM", "rrE", 7, 238, "7", "reroll"), back],
        2: [signal(1, 324, "1", TIPS["weapons"]), signal(2, 275, "2", TIPS["abilities"]), pays(0, FEED, 3, 247, "3", "feed"), none(4), none(5),
            IfElse(Any(cmp("points", ">", 0), cmp("pathN", "==", 1)), signal(6, 249, "T", TIPS["draft"]), none(6)), IfElse([IN_DAY, cmp("dareN", "==", 0), cmp("night", ">=", 2)], signal(7, 294, "7", TIPS["dare"]), signal(7, 294, "7", TIPS["dare"], TIPS["dare0"])), none(8), back],
        3: [[IfElse(cmp("own[%d]" % i, "==", 1), signal(i + 1, w["icon"], str(i + 1), TIPS["weap%d" % i]), signal(i + 1, w["icon"], str(i + 1), TIPS["weap%d" % i], TIPS["weap%d" % i])) for i, w in enumerate(WEAPONS)], back],
        4: [[IfElse(cmp("ownAb[%d]" % i, "==", 1), signal(n, SPELLS[i]["icon"], str(n), TIPS["abil%d" % i]), signal(n, SPELLS[i]["icon"], str(n), TIPS["abil%d" % i], TIPS["abil%d" % i])) for n, i in enumerate(ABILITIES, 1)], back],
        # The add-ons are the only buildings: real build buttons, the Ghost places the add-on and builds it (0x423EB0: place a Terran building).
        5: [[button(i, s[6], 0x423EB0, s[1], TIPS["addon%d" % (i - 1)]) for i, s in enumerate(BUILD_ADDONS, 1)], signal(6, 124, "6", TIPS["defend"]), signal(7, 219, "7", TIPS["deploy"]), IfElse(cmp("armedN", "==", 1), launch(8), signal(8, 250, "8", TIPS["status"])), back],
        10: [[IfElse(cmp("dpC[%d]" % (i - 1), "==", 0), signal(i, g["icon"], str(i), TIPS["gad%d" % (i - 1)]), signal(i, g["icon"], str(i), TIPS["gad%d" % (i - 1)], TIPS["gadwait%d" % (i - 1)])) for i, g in enumerate(GADGETS, 1)], [none(p) for p in range(len(GADGETS) + 1, 8)], signal(8, 256, "8", TIPS["cheats"]), back],
        11: [[signal(i, p["icon"], str(i), TIPS["path%d" % i]) for i, p in enumerate(PATHS) if p], back],
        12: [[button(i, s[6], 0x423EB0, s[1], TIPS["addon%d" % (len(BUILD_ADDONS) + i - 1)]) for i, s in enumerate(DEFENSES, 1)], [none(p) for p in range(len(DEFENSES) + 1, 9)], back],
        9: [[signal(i, icon, str(i), TIPS["cheat%d" % i]) for i, icon in enumerate((234, 256, 283, 245, 324), 1)], [none(p) for p in (6, 7, 8)], back],
        6: [[IfElse([cmp("gOn[%d]" % i, "==", 1), cmp("gateAt", "!=", i)], signal(i + 1, 245, str(i + 1), TIPS["gate%d" % i]), none(i + 1)) for i in range(5)], [none(p) for p in (6, 7, 8)], back],
        7: [[signal(i + 1, WEAPONS[w]["icon"], SLOT_KEYS[i], TIPS["first%d" % i]) for i, w in enumerate(START_WEAPONS)], [signal(4 + i, icon, str(4 + i), TIPS["threat%d" % i]) for i, icon in enumerate((40, 37, 39))], [none(p) for p in range(7, 10)]],
    }
    # The grid of the keys: Q W E the abilities, A attack, S stop, D build, Z heal, X speed, C craft. R and F are keys for what is there (Interact).
    out = [act("btnreplace", set=SET, index=3, button="4,230,%d,%d,0,0,666,0" % (0x428F30, 0x424380)), IfElse(cmp("wrath", ">=", WRATH_NEED), signal(5, 294, "V", TIPS["wrath"]), IfElse(cmp("armedN", "==", 1), launch(5), act("btnreplace", set=SET, index=4, button="5,229,%d,%d,0,0,665,0" % (0x4283C0, 0x4233F0))))]
    for s, k in enumerate(SLOT_KEYS):
        place = (1, 2, 3)[s]

        def one(i, w):
            f = lambda off: signal(place, w["icon"], k, TIPS["spell%d" % i], off) if w["cast"] in ("now", "here") else button(place, w["icon"], USE_TECH, CASTS[s, w["cast"]][1], TIPS["spell%d" % i], off)
            return IfElse(cmp("cd[%d]" % s, "==", 0), f(None), f(TIPS["slot%d" % s]))
        rows = choose("sp[%d]" % s, [(i, one(i, w)) for i, w in enumerate(SPELLS) if w["slot"] == s])
        out.append(rows if s != 1 else IfElse(cmp("abil", "==", 0), signal(place, 275, k, TIPS["noab"], TIPS["noab"]), rows))
    out += [IfElse(cmp("cdH", "==", 0), signal(7, 383, "Z", TIPS["heal"]), signal(7, 383, "Z", TIPS["heal"], TIPS["heal0"])), IfElse(cmp("cdQ", "==", 0), signal(8, 237, "X", TIPS["speed"]), signal(8, 237, "X", TIPS["speed"], TIPS["speed0"])),
            IfElse(cmp("quest", ">=", OPEN_B), signal(6, 282, "D", TIPS["build"]), none(6)),
            IfElse(cmp("quest", ">=", OPEN_V), signal(9, 234, "C", TIPS["craft"]), IfElse(cmp("points", ">", 0), signal(9, 249, "T", TIPS["draft"]), none(9)))]
    return IfElse(cmp("menu", "==", 0), out, choose("menu", list(menus.items())))


# --- Definitions -----------------------------------------------------------------------------------------------------

def definitions(world):
    d = []
    T = lambda name, c, *a, **k: d.append(trig(name, c, *a, **k))
    cam = world["camp"]

    T("Apply the weapon", [], [
        put("wLv", 0), [If(cmp("tune", ">=", n), put("wLv", i)) for i, n in enumerate(LEVELS, 1)], [lst("lv", i, 0) for i in range(len(WEAPONS))], lst("lv", "c", "wLv"),
        put("pow", "(100 + %d * tune) * (100 + 15 * %s) / 100" % (LEVEL_UP, aug("dmg"))),
        put("power", "12 * pow * (100 + 20 * %s) / 10000" % aug("amp")), If(path("psion"), put("power", "power * (115 + 25 * rank) / 100")),
        If(cmp("moved", ">", 0), put("pow", "pow * (100 + 12 * %s) / 100" % aug("momen"))), If(cmp("lowHp", "==", 1), put("pow", "pow * (100 + 20 * %s) / 100" % aug("adren"))),
        If(cmp(aug("glass"), "==", 1), put("pow", "pow * 8 / 5")), If(cmp("driveT", ">", 0), put("pow", "pow * 3 / 2")), If(cmp("focusT", ">", 0), put("pow", "pow * (4 + flow) / 4")), If(cmp("edge", ">", 0), put("pow", "pow * (100 + 5 * edge) / 100")),
        If(cmp("dark", "==", 1), put("pow", "pow * (100 + 15 * %s) / 100" % aug("shade"))), If(cmp("lit", "==", 1), put("pow", "pow * (100 + 12 * %s) / 100" % aug("home"))), If(cmp(aug("soul"), "==", 1), put("pow", "pow * (100 + soulK / 60 * 5) / 100")),
        If([path("walker"), cmp("dark", "==", 1)], put("pow", "pow * (115 + 15 * rank) / 100")), If([path("warden"), cmp("lit", "==", 1)], put("pow", "pow * (100 + 10 * rank) / 100")),
        put("critP", "8 * %s + 10 * %s" % (aug("crit"), aug("reaper"))), If(path("deadeye"), inc("critP", "6 + 6 * rank")), If([cmp("dark", "==", 1), cmp(syn("Night Terror"), "==", 1)], put("critP", "critP * 2")),
        If([IN_NIGHT, master("vision")], put("pow", "pow * 115 / 100")),
        # The chances of a shot to stun and to throw back.
        put("stP", 0), put("thP", 0), [If(level(k, n), put("stP", p)) for k, n, p in (("rail", 2, 20), ("arc", 1, 12), ("storm", 1, 8))], If(level("rail", 1), put("thP", 100)),
        If(master("dmg"), inc("stP", 10)), If([master("shade"), cmp("dark", "==", 1)], inc("stP", 12)), If([master("momen"), cmp("moved", ">", 0)], inc("thP", 25)),
        # f1: the exact cooldown x 20. What the whole frames lose goes into the damage.
        put("f1", "cCd[c] * 2000 / (100 + 10 * %s)" % aug("rate")), If(cmp("lowHp", "==", 1), put("f1", "f1 * 100 / (100 + 20 * %s)" % aug("adren"))),
        If(cmp("clockT", ">", 0), put("f1", "f1 / 2")), If(cmp("burstT", ">", 0), put("f1", "f1 / 3")), If(cmp("furyL", ">", 0), put("f1", "f1 * 100 / (100 + 15 * furyL)")), If(cmp("driveT", ">", 0), put("f1", "f1 / 2")), If(cmp("focusT", ">", 0), put("f1", "f1 * 2 / 3")), If([cmp(aug("stand"), "==", 1), cmp("lowHp", "==", 1)], put("f1", "f1 * 10 / 13")), If(cmp("spin", ">", 0), put("f1", "f1 * 100 / (100 + %d * spin)" % SPIN)), put("wCd", "(f1 + 10) / 20"), If(cmp("wCd", "<", 3), put("wCd", 3)), put("wDmg", "cBase[c] * pow / 1000 * wCd * 20 / f1"),
        put("wRng", "cRng[c] + 24 * %s" % aug("range")), put("burnL", aug("burn")), put("igS", 0), put("burnN", BURN_TICKS), If(master("burn"), put("burnN", 2 * BURN_TICKS)), If(level("riot", 1), inc("burnL")), If([master("home"), cmp("lit", "==", 1)], inc("burnL")), If(cmp("burnL", ">", 0), put("igS", 1)),
        # From here on it burns, but not by each shot.
        If(level("riot", 3), inc("burnL", 2)), If(Any(level("storm", 3), level("demo", 2)), inc("burnL")), If([cmp("burnL", "==", 0), Any(master("over"), cmp("fed", ">=", 6))], put("burnL", 1)),
        [act("prop.weapon", weapon=ME["w"], prop=p, mod="SetTo", value=n) for p, n in (("damage", "wDmg"), ("cooldown", "wCd"), ("maxRange", "wRng"))],
        [act("prop.weapon", weapon=ME["t"], prop=p, mod="SetTo", value=n) for p, n in (("damage", "wDmg * cMul[c] / 100"), ("cooldown", "wCd"), ("maxRange", "wRng"))],
        put("tmp", ME["w"]), If(cmp("armed", "==", 1), put("tmp", ME["t"])), [act("prop.unittype", type=ME["u"], prop=p, mod="SetTo", value="tmp") for p in ("groundWeapon", "airWeapon")],
        put("tmp", "cSpl[c] + 14 * %s" % aug("boom")),
        If(cmp("tmp", ">", 0), act("prop.weapon", weapon=ME["w"], prop="explosionType", mod="SetTo", value=3), act("prop.weapon", weapon=ME["w"], prop="splashInnerRadius", mod="SetTo", value="tmp / 3 + 4"),
           act("prop.weapon", weapon=ME["w"], prop="splashMiddleRadius", mod="SetTo", value="tmp * 2 / 3 + 4"), act("prop.weapon", weapon=ME["w"], prop="splashOuterRadius", mod="SetTo", value="tmp + 4")),
        For(0, len(SPELLS) - 1, If(cmp("sP[counter]", ">", 0), act("prop.weapon", weapon="sW[counter]", prop="damage", mod="SetTo", value="power * sP[counter] / 100"))),
        [act("prop.weapon", weapon=w, prop="damage", mod="SetTo", value="power * %d / 100" % pct) for w, pct in [(g["id"], g["pct"]) for g in GUNS] + [(INTERCEPTOR_WEAPON, INTERCEPTOR_PCT)]],
        put("tmp", "1080 * (100 + 8 * %s) / 100" % aug("move")), If(cmp("dashT", ">", 0), put("tmp", "tmp * 17 / 10")), If(cmp("clockT", ">", 0), put("tmp", "tmp * 13 / 10")), If(cmp("spikeT", ">", 0), put("tmp", "tmp * 125 / 100")), If([master("adren"), cmp("lowHp", "==", 1)], put("tmp", "tmp * 6 / 5")), If(cmp("driveT", ">", 0), put("tmp", "tmp * 120 / 100")), put("tmp", "tmp * (100 + 4 * furyL) / 100"), If([cmp("stride", "==", 1), cmp("dashT", "==", 0)], put("tmp", "tmp * 135 / 100")),
        act("prop.flingy", flingy=74, prop="topSpeed", mod="SetTo", value="tmp"), If(ALIVE, setup("hero", "topSpeed", "tmp")),
    ], comment="Writes the weapon's damage, cooldown and range, the abilities' damage and the hero's speed, from all that changes them now.")

    T("Set the sight", [], put("tmp", 11), If(IN_NIGHT, put("tmp", 7)), If(cmp("dark", "==", 1), put("tmp", 4)), inc("tmp", "2 * %s" % aug("vision")), If(cmp("tmp", ">", 11), put("tmp", 11)),
      If(cmp("tmp", "!=", "sightN"), [put("sightN", "tmp"), act("prop.unittype", type=GHOST, prop="sightRange", mod="SetTo", value="tmp")]),
      comment="11 by day, 7 at night in a light, 4 in the dark; the Vision upgrade gives 2 more.")

    T("Apply the hero", [], [
        put("beaconMax", "%d + 150 * fed" % BEACON_HP), act("prop.unittype", type=BEACON, prop="maxHp", mod="SetTo", value="beaconMax"),
        put("tmp2", "hMax"), put("hMax", "%d + 30 * %s + 6 * (night - 1) + 15 * upSuit" % (HERO_HP, aug("vita"))), If(cmp(aug("glass"), "==", 1), put("hMax", "hMax * 2 / 3")), act("prop.unittype", type=GHOST, prop="maxHp", mod="SetTo", value="hMax"), If([ALIVE, cmp("hMax", ">", "tmp2")], setup("hero", "hp", "hMax - tmp2", mod="Add")),
        put("sMax", "20 * %s" % aug("plate")), If(cmp("sMax", ">", 0), act("prop.unittype", type=GHOST, prop="hasShield", mod="SetTo", value=1), act("prop.unittype", type=GHOST, prop="maxShield", mod="SetTo", value="sMax")),
        act("prop.unittype", type=GHOST, prop="armor", mod="SetTo", value="%s + upSuit" % aug("plate")),
        put("energyM", 100), If(cmp(syn("Overcharge"), "==", 1), put("energyM", 67)),
        If(path("psion"), put("energyM", "energyM * (95 - 10 * rank) / 100")),
        put("wNeed", "(30 + 10 * night) * (100 - 12 * %s) / 100" % aug("zeal")), put("raiseP", "7 * %s + 10 * %s" % (aug("raise"), aug("brood"))), If(path("hive"), inc("raiseP", "8 + 6 * rank")), put("raiseM", "%d * (1 + %s)" % (RAISE_MOST, syn("Hive Mind"))),
        # What shoots for the player grows with the horde, at two fifths of its pace, and with Companion Support.
        put("gunM", "(100 + (grow - 100) * 2 / 5) * (100 + 30 * %s) / 100" % aug("comp")), put("squadM", "gunM"), put("milCap", MILITIA_MOST),
        If(path("smith"), put("gunM", "gunM * (120 + 40 * rank) / 100")), If(path("captain"), [put("squadM", "squadM * (120 + 20 * rank) / 100"), inc("milCap", "2 * rank")]), If(cmp("upWall", ">=", 5), put("gunM", "gunM * 13 / 10")),
        [act("prop.weapon", weapon=w, prop="damage", mod="SetTo", value="%d * %s / 100" % (n, m)) for w, n, m in ((TURRET_WEAPON, 9, "gunM"), (AIR_WEAPON, 16, "gunM"), (MILITIA_WEAPON, 7, "squadM"))], act("prop.unittype", type=MILITIA, prop="maxHp", mod="SetTo", value="70 * squadM / 100"),
        # Companions grow with the nights and with Companion Support.
        put("tmp", "(100 + 18 * (night - 1)) * (100 + 30 * %s) / 100" % aug("comp")), If(path("captain"), put("tmp", "tmp * (120 + 20 * rank) / 100")), put("tmp2", 5), If(path("smith"), put("tmp2", "5 + rank * 2")),
        [[act("prop.unittype", type=c["u"], prop="maxHp", mod="SetTo", value="%d * tmp / 100" % c["hp"])] + [act("prop.weapon", weapon=w, prop="damage", mod="SetTo", value="%d * tmp / 100" % c["dmg"]) for w in sorted({c["w"], c.get("w2", 130)} - {130})] for c in COMPANIONS],
        [act("prop.unittype", type=s[1], prop="maxHp", mod="SetTo", value="%d * (75 + 25 * night) / 100 * (5 + upWall) / 5" % s[8]) for s in STRUCTURES], [act("prop.unittype", type=s[1], prop="maxHp", mod="SetTo", value="%d * (60 + 40 * night) / 100 * (5 + upWall) / 5 * tmp2 / 5" % s[8]) for s in ADDONS], act("prop.weapon", weapon=6, prop="damage", mod="SetTo", value="70 * tmp / 100"),
        run("Apply the weapon"), run("Set the sight"), put("dirty", 1),
    ], comment="Writes the hero's hit points, shields and armor, and what the companions and the structures are worth.")

    def names(t):
        return [act("unitname", unit=r["u"], text="%s %s" % (TIER_NAMES[i], r["names"][i]), lang="any") for r in ROWS[1:] if r["kind"] in (0, 1, 3) for i in [min(t + (r["kind"] == 1), 4) - 1]]

    T("Apply the night", [], [
        put("n", "night - 1"), put("band", "n / 2"), [If(cmp("night", "==", i), put("tier", t)) for i, t in enumerate(TIER_OF_NIGHT, 1)],
        put("hpM", "100 + 100 * n + 14 * n * n"), put("grow", "hpM"), If(cmp("band", ">", 4), put("band", 4)), [If(cmp("threat", "==", i), [put("hpM", "hpM * %d / 100" % t[1])]) for i, t in enumerate(THREATS) if t[1] != 100], If(om("swarm"), put("hpM", "hpM * 3 / 5")), put("dmM", "100 + 21 * n"), [If(cmp("threat", "==", i), [put("dmM", "dmM * %d / 100" % t[2])]) for i, t in enumerate(THREATS) if t[2] != 100], If(cmp("event", "==", 5), put("hpM", "hpM * 5 / 4")),
        put("tmp2", 0), If(om("hide"), put("tmp2", "2 + night / 2")),
        For(1, len(ROWS) - 1, [
            put("tmpU", "eType[counter]"), put("tmp", "hpM"), If(cmp("eKind[counter]", "==", 2), [put("tmp", 100), If(cmp("night", ">", NIGHTS), put("tmp", "500 + 150 * (night - %d)" % NIGHTS))]),
            act("prop.unittype", type="tmpU", prop="maxHp", mod="SetTo", value="eHp[counter] * tmp / 100"), act("prop.unittype", type="tmpU", prop="armor", mod="SetTo", value="eAr[counter] + n / 3 + tmp2"),
            put("tmp", "dmM"), If(cmp("eKind[counter]", "==", 2), put("tmp", 100)), If(cmp("eW[counter]", "!=", 130), act("prop.weapon", weapon="eW[counter]", prop="damage", mod="SetTo", value="eDmg[counter] * tmp / 100")),
        ]), [If(cmp("tier", "==", t), names(t)) for t in (1, 2, 3, 4)], run("Apply the hero"),
    ], comment="The horde's hit points, armor, damage and names for the night.")

    def point(s, i, w):
        if w["cast"] == "now":
            return None
        o, t = CASTS[s, "point" if w["cast"] == "here" else w["cast"]]
        return If(cmp("sp[%d]" % s, "==", i), act("prop.order", order=o, prop="weapon", mod="SetTo", value=w["id"]), act("prop.tech", tech=t, prop="energyCost", mod="SetTo", value="%d * energyM / 100" % w["energy"]))

    T("Open the keys", [], [
        lst("sp", 0, "c"), lst("sp", 1, "abil"), lst("sp", 2, SPELL["Stun"]), [[point(s, i, w) for i, w in enumerate(SPELLS) if w["slot"] == s] for s in range(3)], put("dirty", 1),
    ], comment="Points the order of each key at the weapon of its spell.")

    T("Put something", [], [
        goto(L_SPAWN, "atX", "atY"), act("createunitvar", unit="kind", where=L_SPAWN, player="P6", var="made"), If(alive("made"), If(Any(cmp("kind", "==", MARK), cmp("kind", "==", GLOW), cmp("kind", "==", TENT), cmp("kind", "==", BLOOD)), setup("made", "statusFlags.NoCollide", 1)), act("unitgive", unit="made", player="P12")),
    ], params=dict(kind="UnitType", atX="Number", atY="Number"), comment="A neutral unit. A ring or a glow is only a picture: nothing bumps into it.")
    T("Take something away", [], Each(229, "P12", If([ucmp(THE, "unitType", "==", "kind"), unear(THE, "atX", "atY", 40)], act("unitremove", unit=THE))), params=dict(kind="UnitType", atX="Number", atY="Number"), comment="Removes the neutral units of a type at a place.")
    look = lambda k, r: [rnd("roll", 0, len(r["images"]) - 1), [If(cmp("roll", "==", j), act("prop.sprite", sprite=NODE_SPRITE + k, prop="image", mod="SetTo", value=n)) for j, n in enumerate(r["images"])]]
    T("Make a node", [], lst("rA", "i", "rAmount[rK[i]]"), put("k", "rK[i]"), choose("k", [(k, look(k, r)) for k, r in enumerate(ROCKS)]), put("tmpU", "rUnit[k]"), lay("tmpU", "rX[i]", "rY[i]"),
      IfElse(alive("made"), [setup("made", "unknown0x106", "i"), setup("made", "unitType", NODE), holds("rX[i]", "rY[i]", "rA[i] * rN[k]")], lst("rA", "i", 0)),
      comment="i: the place. The unit gets its picture from its sprite when it is made. Then it becomes a mineral field, so the game lets the hero mine it. It keeps its place in a byte that the game does not use.")
    T("Green", [], [put("hvN", "7 - rK[rk] / 2 * 2"), If(path("digger"), inc("hvN", 2)), If(cmp("chain", ">=", 3), dec("hvN", 2)), If(cmp("hvN", "<", 3), put("hvN", 3)), rnd("hvZ", 1, BAR - 1 - 6), If(cmp("hvZ + hvN", ">", BAR - 1), put("hvZ", "BAR - 1 - hvN".replace("BAR", str(BAR))))],
      comment="A new green on the harvest bar, always an odd number of places so that it has a middle: 7 on a bush or a tree, 5 on a rock or an ore vein, 3 on a crystal or magma, and 2 fewer from the third clean strike in a row.")
    T("Take the node away", [], put("tmpU", "rUnit[rK[offI]]"), Each(NODE, "P12", If(ucmp(THE, "unknown0x106", "==", "offI"), [setup(THE, "unitType", "tmpU"), act("unitremove", unit=THE)])), comment="offI: the place. It is again what it was made as, so the game's counts stay right.")

    T("Push the news", [], [act("text.set", var="nw0", text="{nw1}"), put("nw0T", "nw1T"), act("text.set", var="nw1", text="{nw2}"), put("nw1T", "nw2T"),
                             act("text.set", var="nw2", text="{newsT}"), put("nw2T", "newsN")],
      comment="The news log on message lines 8 to 10: the new line comes in at the bottom and pushes the others up, as messages do.")
    T("Earn essence", [], [
        put("es", "many * (100 + 20 * %s) / 100" % aug("ess")), If([cmp("event", "==", 5), IN_NIGHT], put("es", "es * 2")), If(cmp("dark", "==", 1), put("es", "(es * 3 + 1) / 2")),
        points("es * 2"), inc("bank", "es"), While(4, [cmp("bank", ">=", "need")], [dec("bank", "need"), inc("drafts"), inc("points"), put("need", "22 + 12 * drafts + drafts * drafts / 2"), put("dirty", 1)]),
    ], params=dict(many="Number"), comment="Essence for the hero. It is no money: enough of it opens a draft. es is what it came to.")

    T("Enemy down", [cmp("rowOf[dType]", "!=", 0)], [
        put("k", "rowOf[dType]"), If([cmp("dBy", "==", 1), cmp(aug("over"), ">", 0), cmp("oN", "<", BLASTS)], [lst("oX", "oN", "dX"), lst("oY", "oN", "dY"), inc("oN")]), If([cmp("eFly[k]", "==", 1), cmp("dBy", "==", 1)], put("dX", "hx"), put("dY", "hy")),
        If([cmp("dBurn", "==", 1), Any(cmp(syn("Firestorm"), "==", 1), level("riot", 2)), cmp("igN", "<", BLASTS)], [lst("igX", "igN", "dX"), lst("igY", "igN", "dY"), inc("igN")]),
        If(cmp("dBy", "!=", 0), [
            inc("kills"), put("es", "eEs[k] + eEs[k] * (night - 1) / 13"), If([master("ess"), Any(cmp("eKind[k]", "==", 1), cmp("eKind[k]", "==", 2))], put("es", "es * 2")), If([cmp("dBy", "==", 2), cmp(syn("Pack Leader"), "==", 0)], put("es", "(es + 1) / 2")), essence("es"),
            If(cmp(aug("scav"), ">", 0), [rnd("roll", 1, 100), If(cmp("roll", "<=", "10 + 10 * %s" % aug("scav")), [give("2 + 2 * %s" % aug("scav")), If(master("scav"), give(None, "1 + night / 3"))])]),
            inc("orbK"), put("tmp", "80 - 16 * %s" % aug("magnet")), If(cmp("eKind[k]", "==", 1), put("tmp", 30)), If(cmp(aug("engine"), "==", 1), put("tmp", "tmp / 2")), If([cmp("orbT", "==", 0), cmp("driveT", "==", 0), cmp("quest", ">=", LESSONS), cmp("orbK", ">=", "tmp")], run("Drop an orb", atX="dX", atY="dY")),
            If(cmp("dBy", "==", 1), [
                If(cmp("wrath", "<", WRATH_NEED), [inc("wrath"), If(cmp("wrath", "==", WRATH_NEED), [put("dirty", 1), toast("\x11" + "WRATH OF AIUR is ready (V): it burns all around you", "player_amplify")])]),
                If(cmp(aug("soul"), "==", 1), [inc("soulK"), If(cmp("soulK % 60", "==", 0), [put("flagsWas", 99), fx("vortex", "hx", "hy"), toast("\x11" + "Your rifle drinks: 5% stronger, for good", "player_amplify")])]),
                If([cmp("raiseP", ">", 0), cmp("raN", "<", BLASTS), cmp("eKind[k]", "!=", 3)], [rnd("roll", 1, 100), If(cmp("roll", "<=", "raiseP"), [lst("raX", "raN", "dX"), lst("raY", "raN", "dY"), inc("raN")])]),
                If([master("vita"), ALIVE], heal("hero", "1 + hMax / 80")), If([master("flux"), ALIVE], setup("hero", "energy", 1, mod="Add")),
                If(cmp("lit", "==", 1), inc("litK")), If(cmp("dark", "==", 1), inc("darkK")),
                inc("fury"), put("furyT", "%d * (1 + %s)" % (4 * SEC, aug("hound"))), If([cmp(aug("stand"), "==", 1), cmp("lowHp", "==", 1), ALIVE], heal("hero", "hMax / 30 + 1")), If(cmp("fury", ">", "furyB"), put("furyB", "fury")),
                [If(cmp("fury", "==", n), [put("furyL", i), essence("(4 + night) * %d" % i), toast("\x11" + "FURY %d: %d kills in a row! You shoot %d%% faster" % (i, n, 15 * i), "player_amplify")]) for i, n in enumerate(FURY, 1)],
                If([cmp("c", "==", 1), ALIVE], setup("hero", "energy", 4, mod="Add")),
                If(cmp("c", "==", 5), [rnd("roll", 1, 4), If(cmp("roll", "==", 1), give("4 + night"))]),
            ]),
        ]),
        If([om("spite"), cmp("spiteT", "==", 0), ALIVE, near("dX", "dY", 260), cmp("eKind[k]", "<", 2)], [put("spiteT", 40), mark("dX", "dY")]),
        If(Any(cmp("dType", "==", DEFILER), cmp("dType", "==", 52)), [snd("small"), If([near("dX", "dY", 110), ALIVE], [put("amt", "14 * dmM / 100"), harm("amt"), toast("\x08It bursts!")])]),
        If(cmp("dType", "==", NEST["u"]), [inc("nestsDown"), points(SCORE_NEST), dec("nestN"), For(0, len(world["nests"]) - 1, If(near("nX[counter]", "nY[counter]", 90, "dX", "dY"), lst("nOn", "counter", 0))), toast("\x07" + "A nest is gone. The nights get easier.", "loot"), If(cmp("dBy", "==", 1), give("15 + 5 * night"))]),
    ], comment="dType, dX, dY: a unit that died, and where. dBy 1: the hero killed it, 2: a companion or a structure, 0: nobody.")

    special, plain = cmp("armed", "==", 1), cmp("armed", "==", 0)
    T("Stun a unit", alive("who"), put("knU", up("who", "unitType")), If([cmp("knU", "<", 228), ucmp("who", "order", "!=", 0)], [put("knK", "eKind[rowOf[knU]]"), If([cmp("rowOf[knU]", "!=", 0), Any(cmp("knK", "<", 2), cmp("knK", "==", 4)), ucmp("who", "maelstromTimer", "<", "time")],
        [setup("who", "maelstromTimer", "time"), If(cmp("iceT", "!=", "t"), [put("iceT", "t"), fx("ice", up("who", "posX"), up("who", "posY")), snd("freeze")])])]), params=dict(who="UnitRef", time="Number"), comment="The enemy stands still for time x 8 frames. Never a boss or a nest. A crowd gets one flash, so it can be seen.")
    T("Throw a unit back", alive("who"), put("knU", up("who", "unitType")), If([cmp("knU", "<", 228), ucmp("who", "order", "!=", 0), ucmp("who", "statusFlags.Burrowed", "==", 0)], [put("knK", "eKind[rowOf[knU]]"), If([cmp("rowOf[knU]", "!=", 0), Any(cmp("knK", "<", 2), cmp("knK", "==", 4))], [
        put("knS", THROW), If(cmp("knK", "==", 1), put("knS", THROW // 2)), put("knX", val("diff", a=up("who", "posX"), b="hx")), put("knY", val("diff", a=up("who", "posY"), b="hy")), put("knD", val("max", a="knX", b="knY")), If(cmp("knD", "==", 0), [put("knD", 1), put("knX", 1)]), put("knK", 0),
        [If([cmp("knK", "==", 0), cmp("tkT[%d]" % i, "==", 0)], [put("knK", 1), inc("knN"), act("setunitvar", unit="who", var="kn%d" % i), lst("tkT", i, THROW_T), lst("tkX", i, "knS * knX / knD"), lst("tkY", i, "knS * knY / knD"), lst("tkA", i, 0), lst("tkB", i, 0),
            If(ucmp("who", "posX", ">=", "hx"), lst("tkA", i, 1)), If(ucmp("who", "posY", ">=", "hy"), lst("tkB", i, 1))]) for i in range(THROW_N)]])]),
      params=dict(who="UnitRef"), comment="Away from the hero, for THROW_T frames: the trigger Thrown back moves it. An elite goes half as far; a boss, a nest and what is dug in stand.")
    T("Hit what is behind", [], [If([cmp("ox * %d" % a, ">", "hx * %d" % b), cmp("oy * %d" % a, ">", "hy * %d" % b)], [put("x", "(ox * %d - hx * %d) / 4" % (a, b)), put("y", "(oy * %d - hy * %d) / 4" % (a, b)),
        [foes(p, [ucmp(THE, "order", "!=", 0), unear(THE, "x", "y", 26), off("ox", "oy", 10, up(THE, "posX"), up(THE, "posY"))], hurt(THE, "wDmg")) for p in ("P7", "P8")], fx("hit", "x", "y")]) for a, b in ((5, 1), (6, 2))],
      comment="Two places behind the target (ox, oy) on the line of the shot, a quarter and a half as far again from the hero.")
    both = lambda c, *do: [foes(p, [ucmp(THE, "order", "!=", 0), c], *do) for p in ("P7", "P8")]
    T("What a shot does", [], [
        put("k", "rowOf[tmpU]"), put("ox", up("aim", "posX")), put("oy", up("aim", "posY")), put("tmp2", val("prop.unittype", type="tmpU", prop="maxHp")), put("q", up("aim", "hp")),
        put("stN", "stP"), put("thN", "thP"),
        If([cmp(aug("ambush"), ">", 0), cmp("q", ">=", "tmp2")], [If(master("ambush"), put("stN", 100)), inc("amt", "wDmg * 35 * %s / 100" % aug("ambush")), If([cmp(syn("First Blood"), "==", 1), cmp("q", "<=", "wDmg + amt")], setup("hero", "energy", 3, mod="Add"))]),
        If([cmp(aug("giant"), ">", 0), Any(cmp("eKind[k]", "==", 1), cmp("eKind[k]", "==", 2))], inc("amt", "wDmg * %s / 5" % aug("giant"))),
        If([master("range"), off("ox", "oy", 140)], inc("amt", "wDmg / 5")), If([level("acid", 2), ucmp("aim", "ensnareTimer", ">", 0)], inc("amt", "wDmg * 3 / 10")),
        If(cmp("igS", "==", 1), setup("aim", "killCount", "burnN")),
        If([Any(level("acid", 1), master("giant")), Any(level("acid", 1), cmp("eKind[k]", "==", 1), cmp("eKind[k]", "==", 2)), ucmp("aim", "ensnareTimer", "<", 6)], setup("aim", "ensnareTimer", 8)),
        If([cmp(aug("chill"), ">", 0), cmp("eKind[k]", "<", 2)], [If(ucmp("aim", "ensnareTimer", "<", 6), setup("aim", "ensnareTimer", 8)), rnd("roll", 1, 100), If([cmp("roll", "<=", "6 * %s" % aug("chill")), ucmp("aim", "maelstromTimer", "==", 0)], [setup("aim", "maelstromTimer", 6), fx("ice", "ox", "oy"), snd("freeze"), If(master("chill"), crowd(70, stun(THE, 6)))])]),
        If(cmp("critP", ">", 0), [rnd("roll", 1, 100), If(cmp("roll", "<=", "critP"), [inc("critsN"), If(master("crit"), put("thN", 100)), inc("amt", "wDmg * 3 / 2"), fx("hit", "ox", "oy"), snd("crit"),
            If(cmp(aug("reaper"), "==", 1), [fx("small", "ox", "oy"), both(unear(THE, "ox", "oy", 70), hurt(THE, "wDmg * 3 / 2"))])])]),
        If([cmp(aug("chain"), ">", 0), cmp("shots % 4", "==", 0)], [put("j", 0), snd("zap"), both([cmp("j", "<=", aug("chain")), unear(THE, "ox", "oy", 170)], [inc("j"), fx("bolt", up(THE, "posX"), up(THE, "posY")), If([master("chain"), cmp("shots % 8", "==", 0)], stun(THE)), hurt(THE, "wDmg * 3 / 4")])]),
        # The effects of the weapon's levels (LEVEL_FX). armed: this was the special shot of the weapon.
        If([level("twin", 1), special], put("thN", 100)), If([level("twin", 2), special], inc("stN", 50)), If([level("snare", 1), special], [put("stN", 100), put("stunC", 0)]), If([master("rate"), cmp("shots % 10", "==", 0)], put("thN", 100)),
        # The Arc Laser's jumps are made here: with the game's own bouncing bullet, a laser hurts only the last one it reaches.
        If(cmp("c", "==", WEAPON["arc"]), [put("j", 0), put("tmp", 2), put("n", 100), If(level("arc", 2), [put("tmp", 5), put("n", 170)]), both([cmp("j", "<", "tmp"), unear(THE, "ox", "oy", "n"), off("ox", "oy", 6, up(THE, "posX"), up(THE, "posY"))], [inc("j"), fx("bolt", up(THE, "posX"), up(THE, "posY")), hurt(THE, "wDmg / 2")])]),
        If([level("arc", 3), cmp("spin", "==", SPIN_MAX), cmp("shots % 4", "==", 0)], [fx("small", "ox", "oy"), snd("small"), crowd(70, throw(THE), hurt(THE, "wDmg"))]),
        If([level("storm", 2), special], crowd(64, throw(THE))), If([level("storm", 3), special], crowd(64, BURNS)),
        If([level("demo", 1), plain], crowd(60, throw(THE))), If([level("demo", 2), special], crowd(60, BURNS)), If([level("demo", 3), plain], [rnd("roll", 1, 3), If(cmp("roll", "==", 1), crowd(60, stun(THE)))]),
        If([level("snare", 3), special], crowd(56, stun(THE))),
        If([Any(level("rail", 3), level("twin", 3)), Any(level("twin", 3), special)], run("Hit what is behind")),
        If([master("boom"), cmp("shots % 4", "==", 0)], crowd(50, throw(THE))), If([master("siphon"), cmp("shots % 5", "==", 0)], setup("hero", "energy", 1, mod="Add")),
        If([cmp("stN", ">", 0), cmp("stunC", "==", 0)], [rnd("roll", 1, 100), If(cmp("roll", "<=", "stN"), [put("stunC", STUN_GAP), stun("aim")])]),
        If(cmp("thN", ">", 0), [rnd("roll", 1, 100), If(cmp("roll", "<=", "thN"), throw("aim"))]),
        # The weakest die at once, bosses never.
        If([cmp(aug("exec"), ">", 0), cmp("eKind[k]", "!=", 2)], [put("tmp", "7 * %s" % aug("exec")), If([cmp(syn("Shatter"), "==", 1), ucmp("aim", "maelstromTimer", ">", 0), cmp("tmp", "<", 33)], put("tmp", 33)), If(cmp("q * 100", "<=", "tmp2 * tmp"), [put("amt", "q + 1"), fx("bigblood", "ox", "oy"), If(master("exec"), crowd(90, throw(THE)))])]),
    ], comment="The hero has shot at the unit aim, of the type tmpU: amt is the damage on top. Critical hits, fire, cold, jumps and the last blow.")

    # --- Play that skill makes better ---
    T("Mark the ground", [], [put("i", 99), For(0, MARKS - 1, If([cmp("mT[counter]", "==", 0), cmp("i", "==", 99)], put("i", "counter"))),
      If([cmp("i", "!=", 99), cmp("atX", ">", 64), cmp("atY", ">", 64), cmp("atX", "<", SIZE - 64), cmp("atY", "<", SIZE - 64)], [lst("mT", "i", SHELL_T), lst("mX", "i", "atX"), lst("mY", "i", "atY"),
          act("setmemoryx", mod="SetTo", n=DUST_SCRIPT, addr="0x%X" % (SCRIPT_OF + 4 * DUST), mask=0xFFFF), lay(MARK, "atX", "atY"), act("setmemoryx", mod="SetTo", n=DUST_OWN, addr="0x%X" % (SCRIPT_OF + 4 * DUST), mask=0xFFFF), snd("burrow")])],
      params=dict(atX="Number", atY="Number"), comment="Dust: something digs there, and SHELL_T frames later a tentacle strikes. An image takes its script when it is made: the dust loops only here, a Lurker's stays its own.")
    T("Blast", [], [
        put("x", "mX[mk]"), put("y", "mY[mk]"), clear(MARK), lay(TENT), If(alive("made"), put("tentT", TENT_T)), snd("lash"),
        put("amt", "power * 12 * (1 + %s)" % aug("mirror")), put("tmp2", "76 + 44 * %s" % aug("mirror")), [foes(p, [ucmp(THE, "order", "!=", 0), unear(THE, "x", "y", "tmp2")], hurt(THE, "amt")) for p in ("P7", "P8")],
        If(ALIVE, IfElse([cmp(val("diff", a="hx", b="x"), "<=", 50), cmp(val("diff", a="hy", b="y"), "<=", 36)],
            [inc("hits"), If(cmp(aug("hound"), "==", 0), [put("fury", 0), put("furyL", 0)]), put("chain", 0), put("amt", "hMax * (32 + 2 * night) / 100"), harm("amt"), setup("hero", "ensnareTimer", 14), put("focusT", 0), put("flow", 0), toast("\x08" + "Lashed! Step away from the stirring dust", "player_hurt_02")],
            If(near("x", "y", 140), [inc("dodges"), If(cmp("flow", "<", 5), inc("flow")), put("focusT", 6 * SEC), If(cmp(aug("storm"), "==", 1), [put("amt", "power * 4"), snd("boom"), [foes(p, [ucmp(THE, "order", "!=", 0), unear(THE, "hx", "hy", 170)], hurt(THE, "amt")) for p in ("P7", "P8")]]),
                If(cmp(aug("layer"), "==", 1), If(cmp(val("unitcount", unit=MINE, player="P6"), "<", 24), [goto(L_STEP, "hx", "hy"), act("createunit", n=1, unit=MINE, where=L_STEP, player="P6")])), [If(cmp("flow", "==", n), toast("\x17" + t)) for n, t in ((1, "Close! FOCUS: faster, harder shots. Dodge again for more"), (3, "FLOW x3: three near misses and no hit. Shots +75%"), (5, "FLOW x5! Shots more than twice as hard, until a shell hits you"))], setup("hero", "energy", 8, mod="Add"), essence("1 + night / 3")]))),
    ], comment="mk: the place in the list. The blast hurts whoever stands in the ring, the Zerg too: a hero who lures them into it has a big gun for nothing.")
    T("Drop an orb", [], [put("orbK", 0), put("orbX", "atX"), put("orbY", "atY"), If(near(*cam, 110, "orbX", "orbY"), [put("orbX", cam[0]), put("orbY", cam[1] + 150)]), put("orbT", 13 * SEC), lay(GLOW, "orbX", "orbY"), lay(ORB, "orbX", "orbY"), IfElse(alive("made"), toast("\x17" + "An orb! Touch it for OVERDRIVE before it fades", "step"), [put("orbT", 0), clear(GLOW, "orbX", "orbY")])],
      params=dict(atX="Number", atY="Number"), comment="Never on the Beacon: then a little below it.")
    T("Take the orb away", [], [put("orbT", 0), clear(GLOW, "orbX", "orbY"), clear(ORB, "orbX", "orbY")])
    T("Say where", [], [put("tmp", val("diff", a="atX", b="hx")), put("tmp2", val("diff", a="atY", b="hy")), act("text.set", var="dirT", text="to the "),
        If(cmp("tmp2 * 2", ">", "tmp"), IfElse(cmp("atY", "<", "hy"), act("text.add", var="dirT", text="north"), act("text.add", var="dirT", text="south"))),
        If(cmp("tmp * 2", ">", "tmp2"), IfElse(cmp("atX", "<", "hx"), act("text.add", var="dirT", text="west"), act("text.add", var="dirT", text="east")))], params=dict(atX="Number", atY="Number"), comment="dirT: the direction from the hero to a place, as a text.")
    T("Wisp", [], [put("near1", 0), While(50, [cmp("near1", "==", 0)], [
            rnd("n", 0, len(world["nodes"]) - 1), put("x", "node[n] % 256 * 32 + 16"), put("y", "node[n] / 256 * 32 + 16"), put("tmp", val("max", a=val("diff", a="x", b="hx"), b=val("diff", a="y", b="hy"))), If([cmp("tmp", ">=", 220), cmp("tmp", "<=", 420)], put("near1", 1))]),
        If(cmp("near1", "==", 1), [put("sgPX", "x"), put("sgPY", "y"), lay(GLOW), ping("x", "y"), run("Say where", atX="x", atY="y")])], comment="The next light, a short run away.")
    T("A sighting", [], [
        rnd("roll", 1, len(SIGHTS) - 1), If(cmp("roll", "==", "sgWas"), [inc("roll"), If(cmp("roll", ">", len(SIGHTS) - 1), put("roll", 1))]), [If([cmp("roll", "==", i), cmp("night", "<", s["first"])], put("roll", SIGHT["grave"])) for i, s in enumerate(SIGHTS) if s],
        put("sgK", "roll"), put("sgI", 0), put("sgW", 0),
        # Around a point a third farther from camp than the hero, so a sighting leads out, onto new ground. Near the map's edge, around the hero.
        put("cx", "hx"), put("cy", "hy"), If(cmp("hx", ">", cam[0] // 4 + 32), put("cx", "hx * 4 / 3 - %d" % (cam[0] // 3))), If(cmp("hy", ">", cam[1] // 4 + 32), put("cy", "hy * 4 / 3 - %d" % (cam[1] // 3))),
        IfElse(cmp("sgK", "==", SIGHT["wisp"]), run("Wisp"), IfElse(cmp("sgK", "==", SIGHT["rain"]), [put("near1", 1), put("x", "hx"), put("y", "hy")], [find_spot("cx", "cy", 420, 800), If(cmp("near1", "==", 0), find_spot("hx", "hy", 420, 800))])),
        IfElse(cmp("near1", "==", 0), [put("sgK", 0), put("sgC", 48)], [
            put("sgWas", "sgK"), put("sgPX", "x"), put("sgPY", "y"), run("Say where", atX="x", atY="y"), If(cmp("sgK", "!=", SIGHT["rain"]), ping("sgPX", "sgPY")), snd("breath"),
            choose("sgK", [(i, [put("sgT", s["sec"] * SEC), act("text.set", var="sightT", text="\x17" + s["say"])]) for i, s in enumerate(SIGHTS) if s]),
            If(cmp("sgK", "==", SIGHT["beast"]), [lay(BEAST), If(alive("made"), act("unitcolor", unit="made", player="P3"))]),
            If(cmp("sgK", "==", SIGHT["wreck"]), [lay(CRATE), pick("4 + night"), If(cmp("spU", "==", DRONE), put("spU", LING)), pack("spN", "spU", "P8", STAY, "sgPX", "sgPY + 90")]),
            If(cmp("sgK", "==", SIGHT["shrine"]), [lay(GLOW), lay(SHRINE)]),
            If(cmp("sgK", "==", SIGHT["grave"]), lay(DROP)),
            If(cmp("sgK", "==", SIGHT["swarm"]), [If(cmp("orbT", ">", 0), run("Take the orb away")), run("Drop an orb", atX="sgPX", atY="sgPY"), put("orbT", 30 * SEC), pack("9 + night", BROOD, "P7", STAY, "sgPX", "sgPY")]),
            If(cmp("sgK", "==", SIGHT["duel"]), [elite("P7", AT_HERO, "sgPX", "sgPY"), If(alive("made"), act("setunitvar", unit="made", var="duel"))])])],
      comment="Something to come across, 420 to 800 pixels from the hero. See the trigger Sightings for what happens there.")
    T("End the sighting", [], [[If(cmp("sgK", "==", SIGHT[k]), [clear(u, "sgPX", "sgPY") for u in us]) for k, us in (("wreck", [CRATE]), ("shrine", [GLOW, SHRINE]), ("grave", [DROP]), ("wisp", [GLOW]))],
        If(cmp("sgK", "==", SIGHT["beast"]), Each(BEAST, "P12", act("unitremove", unit=THE))), put("sgK", 0), put("sgT", 0), put("sgC", SIGHT_EVERY * SEC)])

    T("Find a spawn point", [], [
        put("near1", 0), put("n", 0),
        While(50, [cmp("near1", "==", 0)], [
            rnd("n", 0, len(world["nodes"]) - 1), put("x", "node[n] % 256 * 32 + 16"), put("y", "node[n] / 256 * 32 + 16"),
            put("tmp", val("max", a=val("diff", a="x", b="aroundX"), b=val("diff", a="y", b="aroundY"))), put("tries", val("max", a=val("diff", a="x", b="hx"), b=val("diff", a="y", b="hy"))),
            If([cmp("tmp", ">=", "least"), cmp("tmp", "<=", "most"), cmp("tries", ">=", 420)], put("near1", 1)),
        ]),
    ], params=dict(aroundX="Number", aroundY="Number", least="Number", most="Number"), comment="A random spawn point, least to most pixels from a place and not in sight: near1 is 1 when there is one, at x, y.")

    T("Spawn a pack", [], [
        goto(L_SPAWN, "atX", "atY"),
        Repeat("many", [act("createunitvar", unit="kind", where=L_SPAWN, player="who", var="made"), If(alive("made"), [
            put("tmp", "tier"), put("tmp2", "rowOf[kind]"), If(cmp("eKind[tmp2]", "==", 1), inc("tmp")), [If(cmp("tmp", "==", i), act("unitcolor", unit="made", player="P%d" % (i + 1))) for i in (1, 2, 3)], If(cmp("tmp", ">=", 4), act("unitcolor", unit="made", player="P5")),
            If(cmp("goal", "==", AT_BEACON), act("unitorderat", unit="made", order=14, where=L_BEACON)), If(cmp("goal", "==", AT_HERO), act("unitorderat", unit="made", order=14, where=L_HERO))])]),
    ], params=dict(many="Number", kind="UnitType", who="Player", goal="Number", atX="Number", atY="Number"), comment="Units of the horde. goal: 1 they go for the Beacon, 2 for the hero, 0 they stay.")

    T("Pick a kind", [], [put("spN", "many"), rnd("roll", 0, 9), If(cmp("band", ">", 4), put("band", 4)), put("spU", "pool[band * 10 + roll]"), If(cmp("heavy[spU]", "==", 1), put("spN", "1 + spN / 5")), If(cmp("spU", "==", BROOD), inc("spN", 2)),
        If(om("wings"), [rnd("roll", 1, 100), If(cmp("roll", "<=", 65), [put("spU", MUTA), put("spN", "2 + night / 3"), If([cmp("night", ">=", 5), cmp("roll", "<=", 22)], [put("spU", GUARD), put("spN", "1 + night / 5")])])]),
        If(IN_NIGHT, [rnd("roll", 1, 100), put("tmp", 0), If(cmp("night", ">=", TALDARIM_FROM), put("tmp", 10)), If(om("raid"), put("tmp", 55)), If(cmp("roll", "<=", "tmp"), IfElse(cmp("roll % 2", "==", 0), [put("spU", ZEALOT), put("spN", "2 + night / 3")], [put("spU", DRAGOON), put("spN", "1 + night / 3")]))])], params=dict(many="Number"), comment="What a pack of so many is on this night: spN units of the type spU, fewer when it is a heavy one.")
    T("Spawn an elite", [], [rnd("roll", 0, 9), put("tmpU", "pool[band * 10 + roll]"), put("spU", "eliteOf[tmpU]"), If(cmp("spU", "==", 0), put("spU", ELITE_OF[LING])), pack(1, "spU", "who", "goal", "atX", "atY")], params=dict(who="Player", goal="Number", atX="Number", atY="Number"))
    T("Guards", [], [[[pick(n), If(cmp("spU", "==", DRONE), put("spU", LING)), pack("spN", "spU", "P8", STAY, "atX", "atY + 64")] for n in ("3 + night / 2", "2 + night / 2")], If(cmp("night", ">=", 2), elite("P8", STAY, "atX", "atY + 64"))], params=dict(atX="Number", atY="Number"), comment="Guards a little below a place: on the place itself sit a survivor and a cage, and making units on top of both never ends. No drones: they stand idle and the hero does not see them as a danger, so the place would stay shut.")

    T("Name an omen", [], choose("q", [(i, act("text.set", var="omT", text="\x11%s\x04: %s" % (o["name"], o["says"]))) for i, o in enumerate(OMENS) if o]), comment="q: a row of OMENS. Gives the text omT.")
    T("Draw an omen", [], [rnd("roll", 1, len(OMENS) - 1), [[If([cmp("roll", "==", i), cmp("night", "<", o["first"])], put("roll", "roll % 3 + 1")) for i, o in enumerate(OMENS) if o and o["first"] > 2]],
        [[If(Any(cmp("roll", "==", "omen"), cmp("roll", "==", "omenWas")), inc("roll")), If(cmp("roll", ">", len(OMENS) - 1), put("roll", 1))] for _ in range(3)], lst("omOn", "roll", 1)],
      comment="roll: an omen for the coming night. Not the one of the last night, and not one that is drawn already.")

    T("Make a nest", [], [
        put("near1", 0), While(20, [cmp("near1", "==", 0)], [rnd("i", 0, len(world["nests"]) - 1), If([cmp("nOn[i]", "==", 0), off("nX[i]", "nY[i]", 700)], put("near1", 1))]),
        If(cmp("near1", "==", 1), [goto(L_SPAWN, "nX[i]", "nY[i]"), act("createunitvar", unit=NEST["u"], where=L_SPAWN, player="P8", var="made"), If(alive("made"), [lst("nOn", "i", 1), inc("nestN"), act("unitcolor", unit="made", player="P3")])]),
    ])
    T("Make a critter", [], [find_spot(*cam, 560, 2400), If(cmp("near1", "==", 1), lay(CRITTER))])
    T("Companions return", [], [[If([cmp("joined[%d]" % i, "==", 1), Not(alive("comp%d" % i))], [goto(L_SPAWN, cam[0] - 96 + 48 * i, cam[1] + 110), act("createunitvar", unit=c["u"], where=L_SPAWN, player="P6", var="comp%d" % i)]) for i, c in enumerate(COMPANIONS)]])

    T("Name an upgrade", [], choose("q", [(i, [act("text.set", var="augT", text="\x1f%s\x04: %s" % (a[1], a[2])), act("text.set", var="masT", text=MASTERY.get(a[0], ""))]) for i, a in enumerate(AUGMENTS)]), comment="q: the upgrade. Gives the text augT.")
    last, all_, end = NORMAL - 1, LEGENDS_END - 1, len(AUGMENTS) - 1
    T("Offer legends", [], [rnd("a1", NORMAL, all_), While(60, [cmp("aug[a1]", ">=", 1)], rnd("a1", NORMAL, all_)), rnd("a2", NORMAL, all_), While(80, [Any(cmp("a2", "==", "a1"), cmp("aug[a2]", ">=", 1))], rnd("a2", NORMAL, all_)),
        rnd("a3", NORMAL, all_), While(99, [Any(cmp("a3", "==", "a1"), cmp("a3", "==", "a2"), cmp("aug[a3]", ">=", 1))], rnd("a3", NORMAL, all_))])
    T("Offer upgrades", [], [
        # What the hero has: the cards of weapons and abilities follow the lists of both, for crates give them too.
        lst("aug", CARD_TUNE, "tune"), For(0, len(WEAPONS) - 1, lst("aug", "%d + counter" % CARD_WEAPON, "own[counter]")), [lst("aug", CARD_ABILITY + n, "ownAb[%d]" % i) for n, i in enumerate(ABILITIES)],
        # The first makes what the hero has stronger, so no draft is a waste: a weapon level, else an upgrade that it has begun.
        rnd("a1", 0, last), While(40, [cmp("aug[a1]", ">=", "augMax[a1]")], rnd("a1", 0, last)), put("tries", 0), rnd("roll", 1, 100), If(Any(cmp("roll", ">", TUNE_CHANCE), cmp("tune", ">=", LEVEL_TOP)), [While(40, [cmp("tries", "==", 0)], [rnd("q", 0, last), If([cmp("aug[q]", ">", 0), cmp("aug[q]", "<", "augMax[q]")], [put("a1", "q"), put("tries", 1)])]),
            # Few are begun and luck missed them: one after the other, so one that is there is always found.
            While(NORMAL, [cmp("tries", "==", 0)], [inc("q"), If(cmp("q", ">", last), put("q", 0)), If([cmp("aug[q]", ">", 0), cmp("aug[q]", "<", "augMax[q]")], [put("a1", "q"), put("tries", 1)])])]), If([cmp("tries", "==", 0), cmp("tune", "<", LEVEL_TOP)], put("a1", CARD_TUNE)),
        rnd("a2", 0, last), While(60, [Any(cmp("a2", "==", "a1"), cmp("aug[a2]", ">=", "augMax[a2]"))], rnd("a2", 0, last)),
        rnd("a3", 0, last), While(80, [Any(cmp("a3", "==", "a1"), cmp("a3", "==", "a2"), cmp("aug[a3]", ">=", "augMax[a3]"))], rnd("a3", 0, last)),
        # The third is something new, when there is something: a weapon or an ability.
        rnd("roll", 1, 100), IfElse(cmp("abil", "==", 0), If(cmp("roll", "<=", FIRST_ABILITY), [rnd("q", CARD_ABILITY, end), put("a3", "q")]),
            If(cmp("roll", "<=", NEW_CHANCE), [put("tries", 0), While(40, [cmp("tries", "==", 0)], [rnd("q", CARD_WEAPON, end), If(cmp("aug[q]", "==", 0), [put("a3", "q"), put("tries", 1)])])])),
        If(cmp("legN", ">", 0), run("Offer legends")), put("pickN", 1), put("dirty", 1), put("rrM", "%d * (rrN + 1)" % REROLL[0]), put("rrE", "%d * (rrN + 1)" % REROLL[1]), run("Name the next effect"),
        [[put("q", "a%d" % i), run("Name an upgrade"), put("tmp", "aug[q]"),
          IfElse(cmp("q", ">=", LEGENDS_END), [act("text.set", var="o%d" % i, text="\x17%d\x04  {augT}" % i), tip("aug%d" % i, "{augT}      ")],
                 [act("text.set", var="o%d" % i, text="\x17%d\x04  {augT} \x1e(you have {tmp})" % i), If([cmp("tmp", "==", MASTER_AT - 1), cmp("q", "<", NORMAL)], act("text.set", var="o%d" % i, text="\x17%d\x04  {augT} \x11At %d: {masT}" % (i, MASTER_AT))), tip("aug%d" % i, "{augT}      "), If(cmp("q", "<", NORMAL), tip("aug%d" % i, "{augT}\nAt %d: {masT}      " % MASTER_AT))]),
          If(cmp("q", "==", CARD_TUNE), [put("tmp", "tune + 1"), act("text.set", var="o%d" % i, text="\x17%d\x04  \x1fWeapon level %s\x04: +%d%% damage. \x1e{perkT}" % (i, "{tmp}", LEVEL_UP)), tip("aug%d" % i, "\x1fWeapon level {tmp}\x04: +%d%% damage\nwith every weapon. Next:\n{perkT}      " % LEVEL_UP)])] for i in (1, 2, 3)],
    ], comment="Three different cards: something you have, any upgrade, something new. A legend's draft has three legends.")
    T("Check the synergies", [], [If([cmp(syn(n), "==", 0), cmp(aug(a), ">=", SYN_AT), cmp(aug(b), ">=", SYN_AT)], [lst("syn", i, 1), story("\x11SYNERGY: %s\x04 - %s" % (n, says), "player_amplify")]) for i, (n, a, b, says) in enumerate(SYNERGIES)])
    T("Take the upgrade", [], [
        If(cmp("aug[q]", "<", "augMax[q]"), lst("aug", "q", 1, "Add")), dec("points"), put("pickN", 0), put("rrN", 0), If([cmp("q", ">=", NORMAL), cmp("q", "<", LEGENDS_END)], dec("legN")), If(cmp("points", "==", 0), put("menu", 0)), run("Check the synergies"), run("Apply the hero"), run("Open the keys"), run("Name an upgrade"), If(cmp("q", "<", LEGENDS_END), toast("{augT}", "level")), If([cmp("q", "<", NORMAL), cmp("aug[q]", "==", MASTER_AT)], toast("\x11" + "MASTERY. {masT}", "player_amplify")),
        If(ALIVE, [If(cmp("q", "==", AUG["vita"]), setup("hero", "hp", "hMax")), If(cmp("q", "==", AUG["plate"]), setup("hero", "shield", "sMax"))]),
        # A weapon or an ability is in the hand at once: the Gear card changes it back.
        If(cmp("q", ">=", CARD_ABILITY), [snd("level"), [If(cmp("q", "==", CARD_ABILITY + n), put("abil", i)) for n, i in enumerate(ABILITIES)], run("Use an ability")]),
        If([cmp("q", ">=", CARD_WEAPON), cmp("q", "<", CARD_ABILITY)], [snd("level"), put("c", "q - %d" % CARD_WEAPON), run("Use a weapon")]),
        If(cmp("q", "==", CARD_TUNE), [inc("tune"), put("tmp", "wLv"), run("Apply the weapon"), run("Name the next effect"), IfElse(cmp("tmp", "==", "wLv"), toast("\x07Weapon level {tune}: +%d%% damage. \x1e{perkT}" % LEVEL_UP, "level"),
            [snd("level"), [If(level(k, n), If(cmp("wLv", "==", n), story("\x11" + "Weapon level %d, %s:\x04 %s" % (LEVELS[n - 1], name, says), "player_amplify"))) for k in LEVEL_FX for n, (name, says) in enumerate(LEVEL_FX[k], 1)]])]),
    ], comment="q: the upgrade.")

    def copy(p):
        """Writes tmp into the player's weapon and twin. The kinds of a value (weapon type, behavior, explosion) take only a constant: one branch for each."""
        to = lambda v: [act("prop.weapon", weapon=s, prop=p, mod="SetTo", value=v) for s in (ME["w"], ME["t"])]
        kinds = dict(damageType=5, behavior=10, explosionType=25)
        return [If(cmp("tmp", "==", v), to(v)) for v in range(kinds[p])] if p in kinds else to("tmp")

    def twin(i, w):
        """The special shot of the weapon: the twin, a copy of the template, gets the fields of the shot."""
        if not w.get("every") and not w.get("cycle"):
            return []
        row = dict(dict(splashInnerRadius=0, splashMiddleRadius=0, splashOuterRadius=0, attackAngle=32), **w["shot"])
        return [act("prop.weapon", weapon=ME["t"], prop=k, mod="SetTo", value=v) for k, v in row.items()]

    weapon_tip = lambda i, w: tip("weap%d" % i, "Use the %s\n%s" % (w["name"], w["says"]) + effects_of(w["key"]))
    T("Name the next effect", [], act("text.set", var="perkT", text="All its effects are open"), choose("c", [(i, [If(cmp("wLv", "==", n), act("text.set", var="perkT", text="Level %d %s: %s" % (LEVELS[n], name, says))) for n, (name, says) in enumerate(LEVEL_FX[w["key"]])]) for i, w in enumerate(WEAPONS)]), comment="perkT: what tuning opens next for the weapon in the hand.")
    T("Use a weapon", [], [lst("own", "c", 1), put("wId", "cId[c]"),
                           [[put("tmp", val("prop.weapon", weapon="wId", prop=p)), copy(p)] for p in WEAPON_COPY], choose("c", [(i, [toast("\x07%s\x04: %s Q: %s." % (w["name"], w["says"], w["special"]), "click"), weapon_tip(i, w), twin(i, w)]) for i, w in enumerate(WEAPONS)]), put("armed", 0), put("spin", 0), put("cycT", 0), put("flagsWas", 99), If(cmp("cd[0]", "<", 24), lst("cd", 0, 24)), run("Apply the weapon"), run("Name the next effect"), run("Open the keys")], comment="c: the weapon.")
    T("Use an ability", [], [lst("ownAb", "abil", 1), choose("abil", [(i, [toast("\x07%s\x04 (W): %s." % (SPELLS[i]["name"], SPELLS[i]["says"]), "click"), tip("abil%d" % i, "Use %s\n%s" % (SPELLS[i]["name"], SPELLS[i]["says"]))]) for i in ABILITIES]), If(cmp("cd[1]", "<", 24), lst("cd", 1, 24)), run("Open the keys")], comment="abil: the ability.")
    T("Loot", [], [
        give("35 + 8 * night", "15 + 5 * night"), essence("10 + 4 * night"), rnd("roll", 1, 100), put("near1", 0),
        If(cmp("roll", "<=", 45), [While(14, [cmp("near1", "==", 0)], [rnd("q", 0, len(WEAPONS) - 1), If(cmp("own[q]", "==", 0), put("near1", 1))]), If(cmp("near1", "==", 1), [lst("own", "q", 1), choose("q", [(i, [toast("\x11" + "The crate has a %s! Gear (C): use it" % w["name"], "loot"), weapon_tip(i, w)]) for i, w in enumerate(WEAPONS)])])]),
        If([cmp("roll", ">", 45), cmp("roll", "<=", 75)], [While(14, [cmp("near1", "==", 0)], [rnd("q", ABILITIES[0], ABILITIES[-1]), If(cmp("ownAb[q]", "==", 0), put("near1", 1))]), If(cmp("near1", "==", 1), [lst("ownAb", "q", 1), If(cmp("abil", "==", 0), [put("abil", "q"), run("Use an ability")]), choose("q", [(i, [toast("\x11" + "The crate has %s! Gear (C): use it" % SPELLS[i]["name"], "loot"), tip("abil%d" % i, "Use %s\n%s" % (SPELLS[i]["name"], SPELLS[i]["says"]))]) for i in ABILITIES])])]),
        If(cmp("near1", "==", 0), [inc("points"), toast("\x11" + "The crate has a prototype: one more upgrade (T)", "loot")]), put("dirty", 1),
    ], comment="What a supply crate holds.")

    T("Sparks", [], [act("removeall", unit=SPARKLER, player="P6"), put("sparkAt", "rk"), If(cmp("rk", "!=", 99), [goto(L_STEP, "rX[rk]", "rY[rk] - 4"), act("createunit", n=1, unit=SPARKLER, where=L_STEP, player="P6")])],
      comment="The sparks of an SCV on the node that the hero works at: a unit that is only their picture, and that nothing can select, hit or block.")

    count_task = choose("task", [(TASK["nest"], put("taskC", "nestsDown")), (TASK["rescue"], put("taskC", "rescued")), (TASK["gate"], put("taskC", "gatesOn")), (TASK["hunt"], put("taskC", "hunted")), (TASK["ore"], put("taskC", "mined"))])
    T("Count the goal of the day", [], [put("taskC", 0), count_task], comment="taskC: the counter that this goal looks at.")
    out = lambda lo, hi: find_spot(*cam, lo, hi)
    T("Set the goal of the day", [], [
        rnd("roll", 0, 1), [If(cmp("night", "==", n), IfElse(cmp("roll", "==", 0), put("task", TASK[a]), put("task", TASK[b]))) for n, (a, b) in DAYS.items()],
        If(cmp("night", ">", NIGHTS), IfElse(cmp("roll", "==", 0), put("task", TASK["bounty"]), put("task", TASK["convoy"]))),
        put("taskX", 0), put("taskY", 0), put("taskN", 0), put("taskS", 1), put("taskP", 4), put("taskD", "night"),
        If(cmp("task", "==", TASK["rescue"]), [[If([cmp("taskX", "==", 0), cmp("pState[%d]" % i, "!=", 2)], [put("taskX", p["x"]), put("taskY", p["y"])]) for i, p in sorted(((i, p) for i, p in enumerate(world["pois"]) if p["kind"] >= 11), key=lambda q: abs(q[1]["x"] - cam[0]) + abs(q[1]["y"] - cam[1]))], If(cmp("taskX", "==", 0), put("task", TASK["bounty"]))]),
        If(cmp("task", "==", TASK["gate"]), [[If([cmp("taskX", "==", 0), cmp("gOn[%d]" % i, "==", 0)], [put("taskX", x), put("taskY", y)]) for i, (x, y) in sorted(enumerate(world["gates"]), key=lambda q: abs(q[1][0] - cam[0]) + abs(q[1][1] - cam[1])) if i], If(cmp("taskX", "==", 0), put("task", TASK["bounty"]))]),
        If(cmp("task", "==", TASK["nest"]), [put("tmpU", 99999), For(0, len(world["nests"]) - 1, If(cmp("nOn[counter]", "==", 1), [put("tmp", val("diff", a="nX[counter]", b=cam[0])), inc("tmp", val("diff", a="nY[counter]", b=cam[1])), If(cmp("tmp", "<", "tmpU"), [put("tmpU", "tmp"), put("taskX", "nX[counter]"), put("taskY", "nY[counter]")])])), If(cmp("taskX", "==", 0), put("task", TASK["bounty"]))]),
        If(cmp("task", "==", TASK["bounty"]), [out(1000, 1600), IfElse(cmp("near1", "==", 1), [
            put("taskX", "x"), put("taskY", "y"), run("Guards", atX="x", atY="y"), rnd("roll", 0, 9), put("tmpU", "pool[band * 10 + roll]"), put("spU", "eliteOf[tmpU]"), If(cmp("spU", "==", 0), put("spU", ELITE_OF[LING])),
            goto(L_SPAWN, "taskX", "taskY"), act("createunitvar", unit="spU", where=L_SPAWN, player="P8", var="leader"), If(alive("leader"), act("unitcolor", unit="leader", player="P7"))], put("task", TASK["hunt"]))]),
        If(cmp("task", "==", TASK["hunt"]), Repeat(6, [out(420, 1000), If(cmp("near1", "==", 1), lay(CRITTER))])),
        run("Count the goal of the day"), put("taskB", "taskC"),
    ], comment="What to do on this day, and where. When a kind has nothing left, there is a leader to kill.")
    T("The drones come", [], [out(1500, 2400), If(cmp("near1", "==", 1), [put("taskX", "x"), put("taskY", "y"), put("taskP", 0), pack("4 + night / 2", DRONE, "P7", AT_BEACON), wave("1 + night / 3", "P7", AT_BEACON), snd("growl3")])])

    T("The first attack", [], [Repeat(2, [find_spot(*cam, 700, 1100), If(cmp("near1", "==", 1), [pack(4, LING, "P7", AT_BEACON), ping("x", "y")])]), snd("growl3")],
      comment="Eight of them, from two sides: the player's first fight at the Beacon.")

    T("Make the hero", [], [
        goto(L_STEP, cam[0], cam[1] + 110), act("createunitvar", unit=GHOST, where=L_STEP, player="P1", var="hero"),
        If(ALIVE, [snd("breath"), put("hx", cam[0]), put("hy", cam[1] + 110), put("wx", "hx"), put("wy", "hy"), run("Apply the hero"), setup("hero", "hp", "hMax"), setup("hero", "energy", 150), [act("unithotkey", unit="hero", player="P1", group=g, slot=0) for g in (1, 2, 3)], act("qgc.select", player="P1", unit="hero"), If(cmp("started", "==", 1), show_hero(L_STEP), show_hero(L_STEP, False)), put("dread", 0), put("flagsWas", 99), put("vitWas", 0)]),
    ], comment="A new hero at the Beacon, on the keys 1, 2 and 3. The panel of the screen shows it after one of them, or a click.")

    T("Boss appears", [], [
        find_spot(*cam, 900, 1400), Repeat(5, If(cmp("near1", "==", 0), find_spot(*cam, 700, 2600))),
        If(cmp("near1", "==", 1), [goto(L_SPAWN, "x", "y"), put("tmpU", "kU[bossK]"), act("prop.unittype", type="tmpU", prop="groundWeapon", mod="SetTo", value="kW[bossK]"), act("createunitvar", unit="tmpU", where=L_SPAWN, player="P8", var="boss")]),
        IfElse([cmp("near1", "==", 1), BALIVE], [put("bT1", 0), put("bT2", 0), put("bT3", 0), put("bL", 0), put("bossMax", up("boss", "hp")), act("unitcolor", unit="boss", player="P5"), ping("x", "y"),
                           choose("bossK", [(i, [act("text.set", var="bossT", text=b["name"]), story("\x06" + b["says"], "boss")]) for i, b in enumerate(BOSSES, 1)])], put("bossK", 0)),
    ])

    for k, u, name, m, e, most, icon, says, hp in STRUCTURES:
        shift = lambda v, n: "%s + %d" % (v, n) if n >= 0 else "%s - %d" % (v, -n)
        tries = [If(cmp("near1", "==", 0), [goto(L_STEP, shift("hx", dx), shift("hy", dy)), act("createunitvar", unit=u, where=L_STEP, player="P6", var="made"), If(alive("made"), put("near1", 1))]) for dx, dy in ((0, 72), (80, 0), (-80, 0), (0, -80), (80, 72), (-80, 72), (0, 150), (160, 0), (-160, 0), (0, -150), (160, 110), (-160, 110), (160, -110), (-160, -110))]
        if k == "mine":         # at the hero's feet
            tries = [If(cmp("near1", "==", 0), [goto(L_STEP, shift("hx", dx), shift("hy", dy)), act("createunitvar", unit=u, where=L_STEP, player="P6", var="made"), If(alive("made"), put("near1", 1))]) for dx, dy in ((0, 0), (0, 32), (32, 0), (-32, 0), (0, -32))]
        more = None
        # A place that is taken makes the game write "WARNING: Unit unplaceable!" on the screen, so the free lines are wiped after the tries.
        T("Build %s" % k, [], IfElse(cmp(val("unitcount", unit=u, player="P6"), ">=", most), toast("\x1eYou have the most you can have: %d" % most, "no"),
                                    buy(m, e, put("near1", 0), tries, [line(i, "") for i in (4, 5, 6, 7)], IfElse(cmp("near1", "==", 1), [more, inc("built"), toast("\x07%s" % name, "buy")], [give(m, e), toast("\x1eNo room here", "no")]))))
    # StarCraft: Remastered keeps a copy of a button set and reads the set again only when its pointer is written: 0 is added to it.
    touch = act("raw", code="SetMemory(0x%X, Add, 0);" % (0x5187EC + 12 * SET))
    # It draws the card again when a unit of a player comes or goes. A unit of Player 12 can't be created, so it is one of the Beacon's player, gone at once.
    again = act("raw", code="CreateUnit(1, %d, %d, $P6); RemoveUnit(%d, $P6);" % (REDRAW, L_HERO, REDRAW))
    T("Draw the card", [], [touch, card(), touch, again, put("dirty", 0)], comment="The nine buttons of the hero, from what they can do now.")
    return d


# --- On map start -------------------------------------------------------------------------------------------------

def start(world):
    boss_lists = (("kU", "u"), ("kW", "w"), ("kSp", "sp"), ("kSpCd", "sp_cd"), ("kSpLen", "sp_len"), ("kAddCd", "add_cd"), ("kAddN", "add_n"), ("kAddU", "add_u"), ("kDash", "dash"), ("kHunts", "hunts"), ("kDive", "dive"))
    tables = [
        trig("Weapon table", [], [[lst("cId", i, w["id"]), lst("cBase", i, w["base"]), lst("cCd", i, w["cd"]), lst("cRng", i, w["rng"]), lst("cSpl", i, w["look"].get("Outer Splash Range", 0)), lst("cEvery", i, w.get("every", 0)), lst("cMul", i, w.get("mul", 100)), lst("cCycle", i, w.get("cycle", 0) * SEC)] for i, w in enumerate(WEAPONS)]),
        trig("Upgrade table", [], [lst("augMax", i, a[3]) for i, a in enumerate(AUGMENTS)]),
        trig("Enemy table", [], [[lst("eType", i, e["u"]), lst("eHp", i, e["hp"]), lst("eDmg", i, e["dmg"]), lst("eW", i, e["w"]), lst("eEs", i, e["es"]), lst("eAr", i, e["ar"]), lst("eKind", i, e["kind"]), lst("eFly", i, e.get("fly", 0)), lst("rowOf", e["u"], i)] for i, e in enumerate(ROWS) if e],
             [lst("eliteOf", k, u) for k, u in ELITE_OF.items()], [lst("heavy", u, 1) for u in HEAVY], [lst("pool", i * 10 + j, u) for i, row in enumerate(POOLS) for j, u in enumerate(row)]),
        trig("Boss table", [], [[lst(n, i, b.get(f, 0)) for n, f in boss_lists] for i, b in enumerate(BOSSES, 1)]),
        trig("Spell table", [], [[lst("sW", i, w["id"]), lst("sE", i, w["energy"]), lst("sCd", i, w["cd"] * SEC), lst("sP", i, w["pct"])] for i, w in enumerate(SPELLS)], [act("tech", tech=t, state=1, player="P1") for o, t in CASTS.values()]),
        trig("Cages", [], Each(CAGE, "P7", heal(THE, CAGE_HP)), comment="A unit of the map is made before the game reads the new units.dat: a cage has the hit points of the unit it stands in for until it is healed up to its own."),
        trig("Places", [], [[lst("pX", i, p["x"]), lst("pY", i, p["y"]), lst("pKind", i, p["kind"])] for i, p in enumerate(world["pois"])], [[lst("gX", i, x), lst("gY", i, y)] for i, (x, y) in enumerate(world["gates"])], [[lst("nX", i, x), lst("nY", i, y)] for i, (x, y) in enumerate(world["nests"])],
             [[lst("rX", i, r["x"]), lst("rY", i, r["y"]), lst("rK", i, r["kind"])] for i, r in enumerate(world["rocks"])], [[lst("rUnit", i, r["u"]), lst("rN", i, r["n"]), lst("rEvery", i, r["every"]), lst("rAmount", i, r["amount"])] for i, r in enumerate(ROCKS)], comment="Supply crates (kind 1) and trapped warriors (kinds 11 to 15), gates, nests and rocks."),
        trig("Where units can walk", [], [lst("pow2", i, 1 << i) for i in range(24)], [lst("walk", i, n) for i, n in enumerate(world["walk"])]),
        trig("Spawn points", [], [lst("node", i, n) for i, n in enumerate(world["nodes"])], comment="x in tiles + y in tiles x 256."),
    ]
    cam = world["camp"]
    begin = trig("Begin", [], [
        rnd("alt1", 0, 1), rnd("alt2", 0, 1),
        act("setcurplayer", player="P1"), [act("alliance", who=a, player=b, status="AlliedVictory") for a, b in (("P1", "P6"), ("P6", "P1"))], [act("alliance", who=a, player=b, status="Ally") for a, b in (("P7", "P8"), ("P8", "P7"))],
        [[act("alliance", who=a, player=b, status="Enemy"), act("alliance", who=b, player=a, status="Enemy")] for a in ("P7", "P8") for b in ("P1", "P6")], act("sharevision", state="Enable", player="P6", other="P1"), act("sharevision", state="Enable", player="P6", other="P4"), [act("sharevision", state="Enable", player=p, other="P1") for p in ("P4", "P5")],
        [[act("alliance", who=a, player=b, status="Ally"), act("alliance", who=b, player=a, status="Ally")] for a in ("P1", "P6", "P7", "P8") for b in ("P4", "P5")],
        [act("prop.player", player="P%d" % (i + 2), prop="unitColor", mod="SetTo", value=n) for i, n in enumerate(TIER_COLORS)],
        # Each player's hero has a unit type of its own, with the player's name on it.
        [[act("text.set", var="nameT%d" % i, text="{%d:n}" % i), act("unitnamevar", unit=h["u"], var="nameT%d" % i), act("wireframe", unit=h["u"], to=h["wire"])] for i, h in enumerate(HEROES)],
        goto(L_BEACON, *cam, 160), act("createunitvar", unit=BEACON, where=L_BEACON, player="P6", var="beacon"), If(alive("beacon"), put("beaconUp", 1), put("beaconHp", BEACON_HP)),
        put("hx", cam[0]), put("hy", cam[1]), run("Apply the night"), run("Open the keys"), run("Make the hero"), lst("gOn", 0, 1), goto(L_SPAWN, cam[0] + 190, cam[1] + 40), put("rk", 99), put("wk", 99), put("clN", 99), put("selN", 99), [lst("scoreWas", i, 1) for i in range(5)],
        For(0, len(world["rocks"]) - 1, [put("i", "counter"), run("Make a node")]), Repeat(5, run("Make a nest")), Repeat(9, run("Make a critter")),
        act("setresources", mod="SetTo", n=40, res="Ore", player="P1"), act("setresources", mod="SetTo", n=0, res="Gas", player="P1"), act("clearmessages", to="P1"),
        act("objectives", text="Keep the Beacon lit for ten nights.\n\nDay: right-click a bush, tree, rock or crystal to mine it, make gas, hunt critters, free survivors, burn nests, wake the gates.\nNight: defend the Beacon. In the dark, kills give more essence, but the dark fills you, and the Tal'darim hunt there.\n\nOnly kills give essence. Enough essence brings an upgrade (T): keep 1 of 3, or pay minerals and gas for three others.\n\nQ: weapon special   W: ability   E: stun\nA: attack   S: stop   D: build\nZ: heal   X: speed   C: gear   T: upgrade\nR: use what is here (node, gate)   F: repair the Beacon", to="P1"),
    ])
    return [folder("Tables", tables), begin]
