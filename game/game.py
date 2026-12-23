"""Puts the game's triggers together and writes triggers.json. With test=True, the map also shows its state to the game test tool."""
from rules import *
import json, parts, cycle, effects

POKE = "phT night c abil tune points bank event phase quest own[0] ownAb[8] dread gOn[1] bossK seenT stasCd leapT task taskS shellT orbK sgC sgWas sgK chain legN fury wrath bleedT baT path rank pathN omen spiteT alt1 alt2 threat endless upSuit upWall fed".split() + ["omOn[%d]" % i for i in range(1, len(OMENS))] + ["aug[%d]" % i for i in range(len(AUGMENTS))]
STATE = ("t clock started phase phT night tier hpM dmM event over hMax sMax hpNow calm deadT eWas power cdH cdQ dashT btn dirty menu points drafts bank need pickN a1 a2 a3 c tune abil wDmg wCd wRng wId shots gc dotT "
         "poiN rescued gatesOn gateAt nestN nestsDown hunted mined mineT built crafted kills foeN rk dropM dropE dropX dropY crateX crateY crateOn quest surgeT sgX sgY lit dark dread bright beaconUp beaconHp bossK bossHp bossMax bossKills toxT still lowHp seenT roamT spawnT beaconMax fed protos stasT stasCd bleedT leapT leapW offT goalN questN task taskS taskN taskX taskY quietT").split()


MORE = "dodges hits fury furyL furyB orbT orbX orbY driveT orbs strT hvP hvD hvZ hvN hvS gainT chain strikes perfects finds sgK sgT sgPX sgPY sgN sgI shellT den focusT legN flareN flow quiet roamT near1 clN clX clY wk".split()

MORE2 = "edge stepT stepL bleedT bloodI wrath mc stunN armed spin aScan aShop aSilo aMill aTower aDecoy aTrap scanN processed bk slipT stuckT inRing wasB bx by upWall upSuit medOn armedN freshT freshN emT emX emY caT baT gnB gnN camN critP critsN raiseP raiseN soulK wNeed path pathN rank deed deedA standN castN milN squadN litK darkK gunM squadM milCap omen omen2 dareN dared aTurret aArc aBarr".split()          # Player 9 has no room left from 20 on: these go from 150 on


def mirror(world):
    """Death counts of Players 10 and 11 that show the variables to the test tool."""
    m = {("P11", 94 + i): n for i, n in enumerate(STATE)}
    rows = [("P11", 200, "cd", range(3)), ("P11", 204, "sp", range(3)), ("P11", 210, "gOn", range(5)), ("P10", 40, "syn", range(len(SYNERGIES))), ("P10", 60, "own", range(len(WEAPONS))), ("P9", 60, "aug", range(len(AUGMENTS))), ("P10", 20, "ownAb", ABILITIES), ("P11", 216, "score", [0]),
            ("P10", 70, "omOn", range(len(OMENS))), ("P10", 85, "nOn", range(len(world["nests"]))), ("P10", 100, "pState", range(len(world["pois"]))), ("P10", 130, "rA", range(len(world["rocks"])))]
    m.update({("P11", 221 + i): n for i, n in enumerate(("wLv", "stP", "thP", "knN", "burnL", "stunC"))})
    m.update({("P9", 20 + i): n for i, n in enumerate(MORE)})
    m.update({("P9", 150 + i): n for i, n in enumerate(MORE2)})
    for p, base, name, items in rows:
        for i in items:
            assert (p, base + i) not in m and base + i < 228, (name, i)
            m[p, base + i] = "%s[%d]" % (name, i)
    return m


def test_hooks(world):
    D = lambda u: val("deaths", unit=u, player="P11")
    commands = trig("Commands of the test tool", [cond("deaths", player="P11", cmp="AtLeast", n=1, unit=90)],
                    If(cmp(D(90), "==", 1), [goto(L_STEP, D(91), D(92)), act("moveunit", count=1, unit=GHOST, player="P1", from_=L_HERO, to=L_STEP)]),
                    If(cmp(D(90), "==", 2), [run("Apply the night"), run("Use a weapon"), put("flagsWas", 99), setup("hero", "hp", "hMax"), setup("hero", "energy", 200)]),
                    If(cmp(D(90), "==", 3), run("Loot")),
                    [If(cmp(D(90), "==", 10 + i), put(n, D(91))) for i, n in enumerate(POKE)], act("setdeaths", mod="SetTo", n=0, unit=90, player="P11"),
                    comment="Deaths of Player 11 for unit 90: 1 moves the hero, 2 takes the weapon c, applies and heals, 3 opens a crate, 10 and up set a variable.")
    return commands, trig("State for the test tool", [], [act("setdeaths", mod="SetTo", n=e, unit=u, player=p) for (p, u), e in mirror(world).items()],
                          If(cmp(D(93), ">", 0), [run("Effect", image=D(93), atX="hx + 80", atY="hy"), act("setdeaths", mod="SetTo", n=0, unit=93, player="P11")]), comment="Deaths of Player 11 for unit 93: an image to show as an effect beside the hero.")


def in_order(triggers):
    """A trigger that another one runs comes before it."""
    by_name, out, seen = {t["name"]: t for t in triggers}, [], set()

    def runs(x):
        if isinstance(x, dict):
            if str(x.get("type")).startswith("own:"):
                yield x["type"][4:]
            x = list(x.values())
        if isinstance(x, list):
            for v in x:
                yield from runs(v)

    def visit(n):
        if n not in seen:
            seen.add(n)
            for m in runs(by_name[n]):
                visit(m)
            out.append(by_name[n])
    for n in by_name:
        visit(n)
    return out


def lab(world):
    """A place to look at one thing: the hero starts by a caged survivor, by day, and a tentacle strikes beside it every four seconds."""
    p = next(p for p in world["pois"] if p["kind"] >= 11)
    return folder("Lab", [
        trig("Lab: to the cage", [STARTED, ALIVE, cmp("labT", "==", 0)], put("labT", 1), put("quest", len(cycle.QUESTS)), put("dirty", 1),
             goto(L_STEP, p["x"], p["y"] + 120), act("moveunit", count=1, unit=GHOST, player="P1", from_=L_HERO, to=L_STEP), act("centerview", where=L_STEP, to="P1")),
        trig("Lab: a tentacle", [STARTED, ALIVE, cmp("labT", "==", 1), cmp("t %% %d" % (4 * SEC), "==", 30)], mark("hx + 90", "hy")),
    ])


TEST_GLYPHS = {"\u25a0": "#", "\u25a1": "=", "\u25cf": "o", "\u25cb": ".", "\u25c6": "+", "\u25c7": "-"}


def build(world, path, test=False, lab_=False):
    defs = [variables(world), folder("Parts", in_order(parts.definitions(world) + effects.definitions(world) + effects.deploys(world)))]
    cyc = cycle.every(world) + ([lab(world)] if lab_ else [])
    if test:
        first, last = test_hooks(world)
        cyc = [first] + cyc + [last]
    dump(path, defs, parts.start(world), cyc)
    if test:        # the test tool's font has no such signs: plain ones in their place
        with open(path, encoding="utf-8") as f:
            s = f.read()
        for k, v in TEST_GLYPHS.items():
            s = s.replace(k, v).replace(json.dumps(k)[1:-1], v)
        with open(path, "w", encoding="utf-8") as f:
            f.write(s)
