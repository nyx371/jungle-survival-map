"""Triggers on every trigger cycle: the clock, day and night, the card, the hero, work in the jungle, the horde, bosses, the screen."""
from rules import *
import effects
from effects import fx, play, flame
from parts import TUNE_M, TUNE_E, FEED, PROTO, tip, PLAIN, TIPS


def spell_triggers(s, k):
    """The ability on a key. A targeted one is the game's own order, with the target cursor; that order fires the weapon of the spell (Open the keys).
    The cooldown starts when the hero pays the energy."""
    free = [ALIVE, STARTED]
    q = put("q", "sp[%d]" % s)
    cost = "sE[q] * energyM / 100"
    begin = [lst("cd", s, "sCd[q] * 100 / (100 + 12 * %s)" % aug("flux")), lst("busy", s, 24), inc("castN"), If(master("amp"), heal("hero", "hMax * 6 / 100")), put("dirty", 1)]
    pay = [setup("hero", "energy", cost, mod="Subtract"), put("eLow", 0), begin]
    now = {"Burst Fire": put("burstT", 3 * SEC), "Kinetic Barrier": [setup("hero", "defensiveMatrixHp", 250), put("barP", "hMax + power * 4 - 160"), setup("hero", "defensiveMatrixTimer", 168), snd("step")],
           "Emergency Medburst": [heal("hero", "hMax / 2"), [If(alive("comp%d" % i), heal("comp%d" % i, "60 + 20 * night")) for i in range(len(COMPANIONS))], snd("player_amplify")],
           "Rewind": [put("tmp", "clock %% %d" % REWIND), put("x", "rwX[tmp]"), put("y", "rwY[tmp]"), goto(L_STEP, "x", "y"), act("moveunit", count=1, unit=GHOST, player="P1", from_=L_HERO, to=L_STEP), show_hero(L_STEP),
                      If(cmp("rwH[tmp]", ">", "hpNow"), setup("hero", "hp", "rwH[tmp]")), put("bleedT", 0), setup("hero", "ensnareTimer", 0), snd("step")],
           "Overclock Sprint": [put("clockT", 6 * SEC), snd("breath")]}
    out = []
    instant = [(i, w) for i, w in enumerate(SPELLS) if w["slot"] == s and w["cast"] in ("now", "here")]
    if instant:
        out.append(trig("Instant " + k, free + [press(k), cmp("cd[%d]" % s, "==", 0)], q, If(Any(*[cmp("q", "==", i) for i, w in instant]),
                   IfElse(ucmp("hero", "energy", ">=", cost), [If(cmp("q", "==", i), [now[w["name"]], pay] if w["cast"] == "now" else act("unitorderxy", unit="hero", order=142, x="hx", y="hy")) for i, w in instant], toast("\x1eNot enough energy", "no")))))
    for (slot, cast), (order, tech) in CASTS.items():
        if slot == s:
            out.append(trig("Cast %s, %s" % (k, cast), free + [ucmp("hero", "order", "==", order)], q,
                            If([cmp("cd[%d]" % s, "==", 0), ucmp("hero", "energy", "<", "eLow")], [If(cmp("q", "==", SPELL["Toxic Cloud"]), [put("toxT", 7 * SEC), put("toxX", up("hero", "orderTargetX")), put("toxY", up("hero", "orderTargetY"))]),
                                If(cmp("q", "==", SPELL["Blink Strike"]), [fx("star", "hx", "hy"), put("x", up("hero", "orderTargetX")), put("y", up("hero", "orderTargetY")), goto(L_STEP, "x", "y"), act("moveunit", count=1, unit=GHOST, player="P1", from_=L_HERO, to=L_STEP), act("unitorderxy", unit="hero", order=1, x="x", y="y"), fx("star", "x", "y"), snd("lance")]), begin]),
                            # A second order that waited in the queue does not skip the cooldown.
                            If([cmp("cd[%d]" % s, ">", 0), cmp("busy[%d]" % s, "==", 0)], act("unitorder", unit="hero", order=1))))
    return out


# An add-on that works by triggers: the picture of its work, that picture's own script when it needs one that loops its four frames, and when it shows.
ADDON_LOOP = 209
ADDON_WORK = [(TOWER, 283, 0, []), (DECOY, 290, 0, [IN_NIGHT])]


def clock(world):
    return folder("Clock", [
        trig("Frame", [], act("setcurplayer", player="P1"), inc("t"), If(cmp("t", "==", 3), act("clearmessages", to="P1")),
             If(ALIVE, [put("wx", "hx"), put("wy", "hy"), put("hx", up("hero", "posX")), put("hy", up("hero", "posY")), put("vx", val("memory", addr="0x%X" % VIEW_X)), inc("vx", 426), put("vy", val("memory", addr="0x%X" % VIEW_Y)), inc("vy", 200), put("camN", 0), If([cmp(val("diff", a="hx", b="vx"), "<=", 560), cmp(val("diff", a="hy", b="vy"), "<=", 340)], put("camN", 1)), put("hpNow", up("hero", "hp")), act("unitlocation", where=L_HERO, unit="hero"),
                        IfElse([cmp("hx", "==", "wx"), cmp("hy", "==", "wy")], [inc("still"), If(cmp("moved", ">", 0), dec("moved"))], [put("still", 0), put("moved", 30)]),
                        put("vit", "hpNow"), If(cmp("sMax", ">", 0), inc("vit", up("hero", "shield"))), inc("calm"), If(cmp("vit", "<", "vitWas"), put("calm", 0)), put("vitWas", "vit"),
                        put("lowHp", 0), If(cmp("hpNow", "<", "hMax / 2"), put("lowHp", 1))]),
             put("beaconUp", 0), If(alive("beacon"), [put("beaconUp", 1), If(ucmp("beacon", "lastAttackingPlayer", "==", "P1"), [setup("beacon", "lastAttackingPlayer", "P12"), If(ucmp("beacon", "hp", "<", "beaconWas"), setup("beacon", "hp", "beaconWas"))]), put("beaconHp", up("beacon", "hp"))])),
        trig("No friendly fire", STARTED, [Each(u, "P6", If(ucmp(THE, "order", "!=", 0),
                 IfElse(ucmp(THE, "lastAttackingPlayer", "==", "P1"), [setup(THE, "lastAttackingPlayer", "P12"), put("tmp", up(THE, "killCount")), put("tmp", "tmp * 8"),
                        # A kill in this cycle adds 1. With more hit points than the most, the next hit freezes the game: it looks for one more place for a fire, for ever.
                        put("tmp2", "%d * (75 + 25 * night) / 100 * (5 + upWall) / 5" % hp), If(cmp("tmp", ">", "tmp2"), put("tmp", "tmp2")), If(cmp("tmp", ">", 0), setup(THE, "hp", "tmp"))],
                        [put("tmp", up(THE, "hp")), put("tmp", "tmp / 8"), setup(THE, "killCount", "tmp")]))) for u, hp in ((s[1], s[8]) for s in BUILDS if s[1] != MINE)],
             [[IfElse(alive("comp%d" % i), IfElse([ucmp("comp%d" % i, "lastAttackingPlayer", "==", "P1"), cmp("compH%d" % i, ">", 0)], [setup("comp%d" % i, "lastAttackingPlayer", "P12"), setup("comp%d" % i, "hp", "compH%d" % i)], put("compH%d" % i, up("comp%d" % i, "hp"))),
                       # A blow of the hero that kills a companion: it stands up again where it fell, as it was, also in fire that still burns there.
                       IfElse([cmp("compH%d" % i, ">", 0), ucmp("comp%d" % i, "lastAttackingPlayer", "==", "P1")], [goto(L_SPAWN, up("comp%d" % i, "posX"), up("comp%d" % i, "posY")), act("createunitvar", unit=c["u"], where=L_SPAWN, player="P6", var="comp%d" % i),
                              IfElse(alive("comp%d" % i), setup("comp%d" % i, "hp", "compH%d" % i), put("compH%d" % i, 0))], put("compH%d" % i, 0)))] for i, c in enumerate(COMPANIONS)],
             comment="Splash spares only the units of the one who shoots, and the Beacon and the squad are Player 6's. This gives them the hit points of the cycle before. A structure keeps its own, divided by 8, in its kill count."),
        trig("Timers", STARTED, inc("clock"), [If(cmp(n, ">", 0), dec(n)) for n in ("dashT", "clockT", "burstT", "spikeT", "growlT", "hurtS", "stT", "alarmT", "driveT", "focusT", "statT", "spiteT")], [If(cmp(n, ">", 0), dec(n), If(cmp(n, "==", 0), put("dirty", 1))) for n in ("cdH", "cdQ")],
             [[If(cmp("cd[%d]" % i, ">", 0), lst("cd", i, 1, "Subtract"), If(cmp("cd[%d]" % i, "==", 0), put("dirty", 1))), If(cmp("busy[%d]" % i, ">", 0), lst("busy", i, 1, "Subtract"))] for i in range(3)],
             If([cmp(aug("flux"), ">", 0), cmp("t %% (9 - %s)" % aug("flux"), "==", 0)], [[If(cmp(n, ">", 1), dec(n)) for n in ("cdH", "cdQ")], [If(cmp("cd[%d]" % i, ">", 1), lst("cd", i, 1, "Subtract")) for i in range(3)]])),
    ])


def mend():
    """All that the player has built is whole again."""
    return [Each(a[1], "P1", If(ucmp(THE, "statusFlags.Completed", "==", 1), heal(THE, 60000))) for a in ADDONS]


def day_and_night(world):
    cam = world["camp"]
    n_rock = len(world["rocks"])
    dusk = [put("phase", 1), put("phT", DUSK), toast("\x11Sunset. Go to the Beacon, or stay out in the dark for more essence.", "night"),
            # Scouts, so the fight begins before the night does.
            find_spot(*cam, 450, 800), If(cmp("near1", "==", 1), wave("3 + night / 3", "P7", AT_BEACON))]
    nightfall = [put("phase", 2), put("phT", "(62 + 5 * night) * %d" % SEC), put("spawnT", 24), run("Apply the night"), toast("\x08Night {night}. They come for the light.", "boss"),
                 [If([cmp("night", "==", b["night"])] + ([cmp({4: "alt1", 7: "alt2"}[b["night"]], "==", b.get("alt", 0))] if b["night"] < NIGHTS else []), [If([cmp("bossK", ">", 0), BALIVE], act("unitremove", unit="boss")), put("bossK", i), run("Boss appears")]) for i, b in enumerate(BOSSES, 1)],
                 If([cmp("night", ">", NIGHTS), cmp("night % 3", "==", 1)], [If([cmp("bossK", ">", 0), BALIVE], act("unitremove", unit="boss")), rnd("bossK", 1, len(BOSSES)), run("Boss appears")]), put("surgeT", 0), If([cmp("bossK", "==", 0), cmp("night", ">=", SURGE_FROM)], put("surgeT", "phT / 2")), If(cmp(aug("sun"), "==", 1), put("flareN", 0)), run("Set the sight")]
    dawn = [
        put("phase", 3), put("phT", DAWN), put("edge", 0), give("25 + 12 * night", "10 + 8 * night"), inc("points"), If(Any(*[cmp("night", "==", n) for n in LEGEND_NIGHTS]), inc("legN")), put("pickN", 0), put("dirty", 1), points("%d * night" % SCORE_NIGHT), If(cmp("night", "==", 1), put("pathN", 1)),
        toast("\x07Night {night} survived. Salvage, and a draft (T).", "level"), If(cmp("dareN", "==", 1), [put("dareN", 0), inc("dared"), inc("points"), give("30 + 10 * night", "20 + 5 * night"), points("50 * night"), toast("\x11" + "You dared the night, and it lost: one more draft, minerals and gas", "player_amplify")]), inc("night"), put("seenT", 0),
        rnd("event", 1, 2 * len(EVENTS)), If(cmp("night", "==", 2), put("event", 2)), If(cmp("event", ">", len(EVENTS)), put("event", 1)),
        put("omenWas", "omen"), put("omen", 0), put("omen2", 0), For(0, len(OMENS) - 1, lst("omOn", "counter", 0)), If([cmp("event", "!=", 5), cmp("event", "!=", 6)], [run("Draw an omen"), put("omen", "roll")]), run("Apply the night"),
        For(0, n_rock - 1, If(cmp("rA[counter]", "==", 0), [rnd("roll", 1, 100), If(Any(cmp("roll", "<=", 80), cmp("event", "==", 4)), [put("i", "counter"), run("Make a node")])])),
        put("critN", val("countat", unit=CRITTER, player="P12", where=64)), put("tmp2", 20), If(cmp("event", "==", 3), put("tmp2", 28)), Repeat(22, If(cmp("critN", "<", "tmp2"), [inc("critN"), run("Make a critter")])),
        If(cmp("night % 2", "==", 1), run("Make a nest")), If(cmp("nestN", "<", 3), run("Make a nest")), run("Companions return"), If(cmp("beaconUp", "==", 1), heal("beacon", 160)), Each(229, "P6", If([ucmp(THE, "order", "!=", 0), ucmp(THE, "unitType", "!=", BEACON)], heal(THE, 2000))), mend(),
    ]
    supply = [If(cmp("crateOn", "==", 1), [clear(CRATE, "crateX", "crateY"), put("crateOn", 0)]), find_spot(*cam, 900, 1800), If(cmp("near1", "==", 1), [put("crateX", "x"), put("crateY", "y"), put("crateOn", 1), lay(CRATE), ping("x", "y")])]
    morning = [put("phase", 0), put("phT", DAY), put("roamT", 10 * SEC), put("sgC", 24), [If(cmp("night", "==", i), IfElse(cmp("bossK", ">", 0), story("\x06" + "Dispatch: It still lives. Finish it, before the next one comes."), story("\x1f" + s)) if i > 1 else story("\x1f" + s)) for i, s in enumerate(STORY, 1)], [If(cmp("event", "==", i), toast("\x1f" + text)) for i, text in EVENTS], If(cmp("event", "==", 2), supply), IfElse([cmp("taskS", "==", 1), cmp("taskD", "==", "night - 1")], [put("taskP", 4), toast("\x1f" + "Yesterday's goal is still open, for this day only.")], run("Set the goal of the day"))]
    sunlit = Any(cmp("phase", "==", 3), cmp("phT", ">", DAY - 12 * SEC))
    return folder("Day and night", [
        trig("The phase ends", [STARTED, cmp("phT", ">", 0), cmp("over", "==", 0)], dec("phT"), If([cmp("phase", "==", 0), cmp("night", ">=", 2), cmp("phT", "<", 24 * SEC), cmp("phT", ">", 2 * SEC), cmp("phT % 4", "!=", 0), cmp("menu", "==", 0), cmp("rk", "==", 99), cmp("calm", ">", 2 * SEC), near(*cam, 330)], [dec("phT", "phT % 4"), If(cmp("toastN", "==", 0), toast("\x11" + "You are home. The dark comes sooner", "night"))]), If(cmp("phT % 48", "==", 0), act("timer", mod="SetTo", s="phT / 16")),
             If([cmp("night", "==", 1), cmp("phase", "==", 0), cmp("quest", "<", LESSONS), cmp("phT", "==", 45 * SEC), cmp("clock", "<", 360 * SEC)], inc("phT")),
             If(cmp("phT", "==", 0), IfElse(cmp("phase", "==", 0), dusk, IfElse(cmp("phase", "==", 1), nightfall, IfElse(cmp("phase", "==", 2), IfElse([cmp("night", ">=", NIGHTS), cmp("endless", "==", 0)], IfElse([cmp("bossK", "!=", 0), BALIVE], [put("phT", 48), If(cmp("held", "==", 0), [put("held", 1), story("\x06THE SUN DOES NOT RISE WHILE I STAND HERE.", "boss")])], put("over", 1)), dawn), morning))))),
        # Splash of the hero's player spares only its own units, so its blasts hurt the Beacon (P6): one big enough kills it. A weapon that may not target buildings
        # splashes none, so near camp its shots spare them. Far out it must still hit nests.
        # Add-ons. Each stands alone, one of a kind.
        trig("Add-ons stand", cmp("t % 12", "==", 3), [[put("tmp", ADDON_VAR[a[0]]), put(ADDON_VAR[a[0]], 0), Each(a[1], "P1", If(ucmp(THE, "statusFlags.Completed", "==", 1), put(ADDON_VAR[a[0]], 1))),
                                                           If([cmp("tmp", "==", 0), cmp(ADDON_VAR[a[0]], "==", 1)], snd(a[0] + "What"))] for a in ADDONS],
             comment="The add-ons the Ghost has built and finished. One just finished makes the sound it makes when selected."),
        trig("Traps", [], Each(TRAP, "P1", If([ucmp(THE, "statusFlags.Completed", "==", 0), ucmp(THE, "remainingBuildTime", "<=", 2)],
                                               [put("x", up(THE, "posX")), put("y", up(THE, "posY")), act("unitremove", unit=THE), goto(L_STEP, "x", "y"),
                                                trap_building(0), act("createunit", n=1, unit=TRAP, where=L_STEP, player="P1"), trap_building(1)])),
             comment="A Floor Gun Trap that is nearly built becomes a finished one, made while the type is not a building: its picture has no animation for being finished, and the game would wait for it forever. "
                     "A finished one is as one put in the map: it hides in the ground until a Zerg comes near."),
        trig("Scan done", [STARTED, cond("bring", player="P1", cmp="AtLeast", n=1, unit=SCAN_UNIT, where=64)], Each(SCAN_UNIT, "P1", act("unitremove", unit=THE)),
             put("tmpU", 99999), put("j", 99), For(0, len(world["pois"]) - 1, If(cmp("pState[counter]", "!=", 2), [put("tmp", val("diff", a="pX[counter]", b="hx")), inc("tmp", val("diff", a="pY[counter]", b="hy")),
                 If(cmp("tmp", "<", "tmpU"), [put("tmpU", "tmp"), put("j", "counter")])])),
             IfElse(cmp("j", "!=", 99), [inc("scanN"), put("x", "pX[j]"), put("y", "pY[j]"), ping("x", "y"), run("Say where", atX="x", atY="y"), toast("\x1f" + "Scan done: a place to search, {dirT}. See the minimap", "loot")],
                    toast("\x1e" + "Scan done: nothing left to search", "no")),
             comment="The Comsat has trained a scan: it goes, and the nearest place not yet searched is shown."),
        trig("Gas made", [STARTED, cond("bring", player="P1", cmp="AtLeast", n=1, unit=PROCESS_UNIT, where=64)], Each(PROCESS_UNIT, "P1", [act("unitremove", unit=THE), give(None, REFINE_E), inc("processed")]),
             toast("\x07" + "%d gas made" % REFINE_E, "buy"), comment="A Refinery has trained a load: it goes, and the gas comes. Each Refinery trains on its own."),
        [trig("Upgrade: " + name, [STARTED, cond("bring", player="P1", cmp="AtLeast", n=1, unit=u, where=64)], Each(u, "P1", act("unitremove", unit=THE)), inc(v),
              act("prop.unittype", type=u, prop="mineralCost", mod="SetTo", value="%d * (2 + %s) / 2" % (UP_COST[0], v)), act("prop.unittype", type=u, prop="gasCost", mod="SetTo", value="%d * (2 + %s) / 2" % (UP_COST[1], v)),
              run("Apply the hero"), Each(229, "P6", If([ucmp(THE, "order", "!=", 0), ucmp(THE, "unitType", "!=", BEACON)], heal(THE, 2000))) if k == "wall" else [], mend() if k == "wall" else [], toast("\x07" + "%s {%s}: %s" % (name, v, says), "buy"), opened(v, k),
              comment="The Machine Shop has trained an upgrade: it goes, the level rises, and the next one costs more.") for k, u, v, name, key, icon, says in UPGRADES],
        trig("Nuke armed", [STARTED, cmp("t % 6", "==", 0)], put("tmp", 0), Each(SILO, "P1", If([ucmp(THE, "ghostNukeDot", "!=", 0), cond("queueempty", unit=THE)], put("tmp", 1))), If(cmp("tmp", "!=", "armedN"), [put("armedN", "tmp"), put("dirty", 1),
             If(cmp("tmp", "==", 1), toast("\x07" + "The nuke is armed. N: choose where it lands. Not on the Beacon", "buy"))]),
             comment="While a silo holds a nuke, the Ghost's card has the game's own button to launch it. Armed: the silo has its missile and builds no more (its own mark, siloReady, reads 0)."),
        trig("Face the target", [ALIVE, ucmp("hero", "order", "==", 128), cmp("still", ">", 2)], goto(L_HERO, "hx", "hy"), goto(L_POINT, up("hero", "orderTargetX"), up("hero", "orderTargetY")), put("tmp", val("locangle", a=L_HERO, b=L_POINT)),
             put("tmp", "(tmp + 255 + t % 3) % 256"), setup("hero", "currentDirection1", "tmp"),
             comment="In range of the target of a nuke the game waits until the Ghost faces it to 1 of 256. This Ghost does not turn while it stands (its speed is the triggers'), so they turn it, with a step to each side."),
        trig("New places", [STARTED, IN_DAY, cmp("quest", ">=", OPEN_ALL), cmp("t %% %d" % SEC, "==", 11)], inc("freshT"), If(cmp("freshT", ">=", PLACE_EVERY), [put("freshT", 0), put("j", 99),
             Repeat(12, If(cmp("j", "==", 99), [rnd("i", 0, len(world["pois"]) - 1), If([cmp("pState[i]", "==", 2), cmp("pKind[i]", "==", 1)], put("j", "i"))])),
             If(cmp("j", "!=", 99), [find_spot(*world["camp"], 1000, 3000), If(near("x", "y", 700), put("near1", 0)),
                For(0, len(world["pois"]) - 1, If([cmp("pState[counter]", "!=", 2), cmp("pX[counter]", ">", "x - 300"), cmp("pX[counter]", "<", "x + 300"), cmp("pY[counter]", ">", "y - 300"), cmp("pY[counter]", "<", "y + 300")], put("near1", 0))),
                IfElse(cmp("near1", "==", 0), put("freshT", PLACE_EVERY - 3), [lay(CRATE),
                If(alive("made"), [lst("pX", "j", "x"), lst("pY", "j", "y"), lst("pState", "j", 0), inc("freshN"), If(cmp("toastN", "==", 0), toast("\x1f" + "Something came down in the jungle. A Comsat scan finds it", "loot"))])])])]),
             comment="A crate already opened comes back at another spot, with guards when the hero comes near: there is always something to search for. Not in sight of the hero and not on another place: then it tries again 3 seconds later."),
        trig("Covert Ops calls", [STARTED, IN_NIGHT, cmp("t %% %d" % (2 * SEC), "==", 21), cmp("aDecoy", "==", 1)],
             Each(DECOY, "P1", [put("x", up(THE, "posX")), put("y", up(THE, "posY"))]), goto(L_AREA, "x", "y", 64),
             foes("P7", [ucmp(THE, "order", "!=", 0), unear(THE, "x", "y", DECOY_R), Not(close(THE, 300, "beacon"))], act("unitorderat", unit=THE, order=14, where=L_AREA)),
             comment="The Zerg near it go for it, so not for the Beacon. Not those already at the Beacon."),
        trig("Spare the camp", cmp("t % 8", "==", 6), put("tmp", 0), If(near(*cam, 520), put("tmp", 1)), If(cmp("tmp", "!=", "homeF"),
             [put("homeF", "tmp"), IfElse(cmp("homeF", "==", 1), [act("prop.weapon", weapon=ME[k], prop="targetFlags.NonBuilding", mod="SetTo", value=1) for k in ("w", "t")],
                                          [act("prop.weapon", weapon=ME[k], prop="targetFlags.NonBuilding", mod="SetTo", value=0) for k in ("w", "t")])])),
        trig("Light", cmp("t % 8", "==", 2), put("lit", 0), put("tmp2", 430), If(om("long"), put("tmp2", 270)), If([cmp("beaconUp", "==", 1), near(*cam, "tmp2")], put("lit", 1)), Each(LAMP, "P6", If(unear(THE, "hx", "hy", 240), put("lit", 1))), [If([cmp("gOn[%d]" % i, "==", 1), near(x, y, 230)], put("lit", 1)) for i, (x, y) in enumerate(world["gates"])],
             put("tmp", 0), If([IN_NIGHT, cmp("lit", "==", 0)], put("tmp", 1)), If(cmp("tmp", "!=", "dark"), put("dark", "tmp")), run("Set the sight"),
             IfElse([cmp("dark", "==", 1), ALIVE], [inc("dread", "16 - 4 * %s" % aug("vision")), If(om("long"), inc("dread", "16 - 4 * %s" % aug("vision"))), If([path("walker"), cmp("dread", ">", 500)], put("dread", 500)), If(cmp("dread", ">", 1000), put("dread", 1000))], IfElse(cmp("dread", ">", 60), dec("dread", 60), put("dread", 0))),
             If([cmp("dread", ">=", 1000), ALIVE, cmp("t % 24", "==", 2)], [put("amt", "hMax / 25"), harm("amt")]), If([cmp("dread", ">", 550), ALIVE, cmp("t % 72", "==", 2)], snd("heartbeat")),
             comment="The Beacon, light pylons and gates make light. Outside it, at night, the dark fills the hero and then hurts."),
        trig("Brightness", [cmp("t % 3", "==", 0), ALIVE, cmp("over", "==", 0)], put("tmp", 31), If(cmp("phase", "==", 1), put("tmp", 25)), If(IN_NIGHT, put("tmp", 21)), If(cmp("dark", "==", 1), put("tmp", 14)), If(cmp("phase", "==", 3), put("tmp", 28)),
             If(cmp("bright", ">", "tmp"), dec("bright")), If(cmp("bright", "<", "tmp"), inc("bright")), act("brightness", n="bright", to="P1")),
        trig("The sun burns them", [STARTED, cmp("t % 12", "==", 7), Any(cmp("phase", "==", 3), cmp("phase", "==", 0)), sunlit, cmp("night", ">", 1)], put("amt", "16 * hpM / 100"), foes("P7", ucmp(THE, "order", "!=", 0), IfElse(ucmp(THE, "hp", "<=", "amt"), [setup(THE, "lastAttackingPlayer", "P12"), act("unitkill", unit=THE)], setup(THE, "hp", "amt", mod="Subtract"))),
             comment="What is left of the horde dies in the first light."),
        trig("The contact watches", [IN_NIGHT, ALIVE, cmp("bossK", "==", 0), Any(cmp("night", "==", 3), cmp("night", "==", 6), cmp("night", "==", 8))], inc("seenT"),
             If(cmp("seenT", "==", 25 * SEC), [goto(L_SPAWN, "hx + 190", "hy - 60"), act("createunitvar", unit=CONTACT, where=L_SPAWN, player="P6", var="ghostly"), If(alive("ghostly"), [act("unitgive", unit="ghostly", player="P12"), act("unitinvincible", unit="ghostly", state="set_invincible()"), story("\x1fA Protoss stands there, outside the light. It does not move. It looks at you.", "growl3")])]),
             If([cmp("seenT", "==", 30 * SEC), alive("ghostly")], act("unitremove", unit="ghostly"), snd("breath"))),
        trig("The Tal'darim hunt", [STARTED, cmp("t % 24", "==", 9)], put("tmp", val("unitcount", unit=STALKER["u"], player="P7")),
             If([IN_NIGHT, ALIVE, cmp("dark", "==", 1), cmp("dread", ">", 250), cmp("night", ">=", STALKER["night"]), cmp("bossK", "==", 0)], [inc("talT"), If([cmp("talT", ">=", STALKER["every"]), cmp("tmp", "<", STALKER["most"])], [
                 put("talT", 0), rnd("roll", 0, 3), put("x", "hx + 230"), put("y", "hy + 150"), If(cmp("roll % 2", "==", 1), put("x", "hx - 230")), If(cmp("roll", ">=", 2), put("y", "hy - 150")),
                 goto(L_SPAWN, "x", "y"), act("createunitvar", unit=STALKER["u"], where=L_SPAWN, player="P7", var="made"), If(alive("made"), [act("unitorderat", unit="made", order=14, where=L_HERO), snd("growl3"), toast("\x11" + "A Tal'darim steps out of the dark", "no")])])]),
             If([cmp("tmp", ">", 0), cmp("dark", "==", 0), cmp("dread", "==", 0)], [Each(STALKER["u"], "P7", If(ucmp(THE, "order", "!=", 0), act("unitremove", unit=THE))), snd("breath"), toast("\x1f" + "The Tal'darim is gone. It does not like the light.")]),
             comment="They come for a hero who stays in the dark at night. A light drives them off."),
        trig("The Beacon", [STARTED, cmp("over", "==", 0)], If(cmp("beaconUp", "==", 0), put("over", 2)), If([cmp("beaconHp", "<", "beaconWas"), cmp("alarmT", "==", 0), off(*cam, 500)], [put("alarmT", 14 * SEC), toast("\x08The Beacon is under attack!"), If([alive("strikeU"), alive("alarmU")], [act("sharevision", state="Enable", player="P1", other="P4"), act("unitorderunit", unit="strikeU", order=10, target="alarmU")])]), put("beaconWas", "beaconHp")),
        trig("The Beacon on the minimap", [STARTED, cmp("t % 12", "==", 4)], put("seg", "(beaconHp * %d + beaconMax - 1) / beaconMax" % BAR_N), If(cmp("beaconUp", "==", 0), put("seg", 0)), edge_bar("bar", "P5", SIZE - 24),
             put("tmp", 0), If(cmp("seg * 10", "<", BAR_N * 6), put("tmp", 1)), If(cmp("seg * 10", "<", BAR_N * 3), put("tmp", 2)),
             [If(cmp("tmp", "==", k), minimap_color(5, c)) for k, c in enumerate(BAR_COLORS)],
             comment="The health of the Beacon as a bar along the bottom of the minimap: one flyer of Player 5 for each 48th, in green, then yellow, then red."),
        trig("The day on the minimap", [STARTED, cmp("t % 12", "==", 10)], If(Any(cmp("phase", "!=", "phWas"), cmp("phT", ">", "phMax")), [put("phWas", "phase"), put("phMax", "phT")]),
             put("seg", 0), If(cmp("phMax", ">", 0), put("seg", "%d - phT * %d / phMax" % (BAR_N, BAR_N))), edge_bar("day", "P4", 24),
             [If(cmp("phase", "==", k), minimap_color(4, c)) for k, c in enumerate(DAY_COLORS)],
             comment="How far the day, the sunset, the night or the dawn has come, as a bar along the top of the minimap in the color of the phase."),
        trig("The alarm", [STARTED, cmp("t % 12", "==", 6)],
             If(Not(alive("alarmU")), [goto(L_STEP, *cam), act("createunitvar", unit=ALARM, where=L_STEP, player="P1", var="alarmU")]),
             If(Not(alive("strikeU")), [goto(L_STEP, 24, SIZE - 24), act("createunitvar", unit=STRIKER, where=L_STEP, player="P4", var="strikeU"), If(alive("strikeU"), setup("strikeU", "statusFlags.Invincible", 1))]),
             If([alive("alarmU"), ucmp("alarmU", "lastAttackingPlayer", "!=", "P12")], [setup("alarmU", "lastAttackingPlayer", "P12"), setup("alarmU", "hp", 10000), If(alive("strikeU"), act("unitorder", unit="strikeU", order=1)), act("sharevision", state="Disable", player="P1", other="P4")]),
             comment="The hidden pair of the alarm stays, and after a hit the marine stops and the flyer is whole again. The flyer knows it was hit: its last attacking player is set."),
        trig("The Beacon flares", [STARTED, cmp("over", "==", 0), cmp("flareN", "==", 0), alive("beacon"), cmp("beaconHp", ">", 0), cmp("beaconHp * 4", "<", "beaconMax")],
             put("flareN", 1), [foes(p, [ucmp(THE, "order", "!=", 0), unear(THE, *cam, 620)], [put("amt", "400 + 60 * night"), hurt(THE, "amt")]) for p in ("P7", "P8")], heal("beacon", "beaconMax / 4"), put("beaconHp", up("beacon", "hp")), put("beaconWas", "beaconHp"), ping(*cam),
             [[goto(L_SPAWN, "%d + %d" % (cam[0], dx), "%d + %d" % (cam[1], dy)), act("createunitvar", unit=BLAST, where=L_SPAWN, player="P6", var="made"), If(alive("made"), act("unitkill", unit="made"))] for dx, dy in ((150, 0), (-150, 0), (0, 130), (0, -130))], snd("boom"), story("\x11The Beacon flares, and burns all around it. It can do that only once."), comment="A way back from a bad minute: the Beacon falls in half a minute when nobody is there."),
        trig("The Beacon burns", [cmp("beaconUp", "==", 1), cmp("t % 16", "==", 3)], put("amt", "3 + night * 2 + fed * 2"), [foes(p, [ucmp(THE, "order", "!=", 0), unear(THE, *cam, 170)], hurt(THE, "amt", "P6")) for p in ("P7", "P8")], comment="Its light hurts the enemies that stand at it."),
        trig("The end", cmp("over", "!=", 0), inc("overT"),
             If(cmp("overT", "==", 1), [act("clearmessages", to="P1"), IfElse(cmp("over", "==", 1), [act("brightness", n=31, to="P1"), snd("level"), act("killall", unit=230, player="P7"), If(BALIVE, act("unitkill", unit="boss"))], [act("brightness", n=10, to="P1"), snd("boss")])]),
             If(cmp("t % 12", "==", 0), [IfElse(cmp("over", "==", 1), [line(3, "\x07" + "DAWN. Ten nights, and the Beacon is still lit."), line(4, "\x1f" + "Dispatch: We see your light, Ghost. We see it."), line(9, "\x17T\x04: stay for endless nights, each worse than the last. Or wait, and go home")], [line(3, "\x08The Beacon is out."), line(4, "\x04You held until night {night}. Aiur keeps what it takes.")]),
                                         line(6, "\x04Kills: \x17{kills}\x04   Drafts: \x17{drafts}"), line(7, "\x04Nests burned: \x17{nestsDown}\x04   Survivors: \x17{rescued}")]),
             If(cmp("overT", "==", 20 * SEC), IfElse(cmp("over", "==", 1), act("victory", who="P1"), act("defeat", who="P1")))),
    ])


def zerg_flag(on):
    """units.dat, the Staredit Group Flags of the hero's unit type: bit 0."""
    a = GROUP_FLAGS + ME["u"]
    bit = 1 << 8 * (a & 3)
    return act("setmemoryx", mod="SetTo", n=bit if on else 0, addr="0x%X" % (a & ~3), mask=bit)


def trap_building(on):
    """units.dat, the Special Ability Flags of the Floor Gun Trap: bit 0, a building. The Ghost places it as one; a trap made as one hangs the game."""
    return act("setmemoryx", mod="SetTo", n=1 if on else 0, addr="0x%X" % (0x664080 + 4 * TRAP), mask=1)


def build_time(u, sec):
    """units.dat, the Build Time of a type: 2 bytes."""
    a = 0x660428 + 2 * u
    return act("setmemoryx", mod="SetTo", n=sec * 24 << 8 * (a & 3), addr="0x%X" % (a & ~3), mask=0xFFFF << 8 * (a & 3))


def card_triggers(world):
    cam = world["camp"]
    click = lambda k, *do: If(press(k), [put("btn", 0), put("dirty", 1), snd("click"), do])
    CHEATS = [("1000 minerals and 500 gas", give(1000, 500)), ("essence for a draft", essence("need - bank")),
              ("full health and energy, and the Beacon repaired", [If(ALIVE, [setup("hero", "hp", "hMax"), setup("hero", "energy", 200)]), If(alive("beacon"), setup("beacon", "hp", "beaconMax"))]),
              ("on to the next day or night", put("phT", 1)), ("all weapons and abilities", [[lst("own", i, 1) for i in range(len(WEAPONS))], [lst("ownAb", i, 1) for i in ABILITIES]])]
    return folder("Card", [
        trig("Buttons and keys", [], put("btn", 0), If(ALIVE, [put("bq", 0), If(ucmp("hero", "order", "==", 30), put("bq", up("hero", "buildQueue1"))),
             # While it walks to place, its unit type counts as Zerg: the engine's train order then ends at once. Else a button clicked in the frame it places trains from the Ghost, and the game crashes.
             # Only then: the Med Tower is a bunker, and lets no Zerg in.
             IfElse(cmp("bq", "!=", 0), zerg_flag(1), zerg_flag(0)),
             [If(cond("trains", unit="hero", type=u), put("btn", SIG[k]), act("unitclearq", unit="hero")) for k, u in SIGNALS.items()],
             # A button clicked while the Ghost walks to place an add-on: the add-on it carries in its queue stays (without it, it would build nothing and the game would stop).
             If([cmp("bq", "!=", 0), cmp("btn", "!=", 0)], setup("hero", "buildQueue1", "bq"))]),
             [If([cmp("btn", "==", 0), key(k)], put("btn", SIG[k])) for k in SIGNALS if not k.isdigit()], If(cmp("over", "!=", 0), [If([cmp("over", "==", 1), press("T"), cmp("overT", ">", SEC)], [put("over", 0), put("overT", 0), put("held", 0), put("endless", 1), put("phase", 2), put("phT", 1), act("clearmessages", to="P1"), story("\x1f" + "Dispatch: You stay? Then we wait. As long as your light burns, there is a way home.")]), put("btn", 0)]),
             comment="A click on an instant button puts its unit type in the hero's queue. A letter key of the first card does the same without a selection. The buttons of the other cards have no keys: they are clicked."),
        trig("Select the first weapon", [cmp("started", "==", 0), cmp("menu", "==", 7)], [If(press(SLOT_KEYS[i]), [put("btn", 0), put("c", w), run("Use a weapon"), put("started", 1), put("menu", 0), put("phT", DAY + 20 * SEC), put("roamT", 45 * SEC), act("clearmessages", to="P1"), run("Apply the night"), story("\x1f" + STORY[0])]) for i, w in enumerate(START_WEAPONS)], [If(press(str(4 + i)), [put("btn", 0), put("threat", i), snd("click")]) for i in range(len(THREATS))],
             If([cmp("started", "==", 0), cmp("t % 12", "==", 0)], line(1, "\x1f" + "AIUR SURVIVAL"), line(2, "\x04" + "Aiur, after the Overmind. Keep the Beacon lit for ten nights."), line(4, "\x04Select your first weapon (\x17Q\x04, \x17W\x04 or \x17E\x04):"), [line(5 + i, "\x17%s\x04 %s: %s" % (SLOT_KEYS[i], WEAPONS[w]["name"], WEAPONS[w]["says"])) for i, w in enumerate(START_WEAPONS)],
                [If(cmp("threat", "==", i), line(9, "\x04How hard: \x17%s\x04. %s. The buttons in the second row change it" % (t[0], t[3]))) for i, t in enumerate(THREATS)])),
        trig("Back", [STARTED, cmp("menu", "!=", 0)], click("9", IfElse(Any(cmp("menu", "==", 3), cmp("menu", "==", 4)), put("menu", 2), IfElse(Any(cmp("menu", "==", 9), cmp("menu", "==", 10), cmp("menu", "==", 12)), put("menu", 5), put("menu", 0))))),
        trig("Open a menu", [STARTED, cmp("btn", "!=", 0)], [If(cmp("quest", ">=", q), click(k, put("menu", m))) for k, m, q in (("C", 2, OPEN_V), ("D", 5, OPEN_B))], If(Any(cmp("points", ">", 0), cmp("pathN", "==", 1)), click("T", IfElse(cmp("pathN", "==", 1), put("menu", 11), put("menu", 1))))),
        trig("Wrath of Aiur", [STARTED, cmp("btn", "!=", 0)], click("V", If([ALIVE, cmp("wrath", ">=", WRATH_NEED)], [put("wrath", 0), put("amt", "power * 30"), [foes(p, [ucmp(THE, "order", "!=", 0), unear(THE, "hx", "hy", WRATH_R)], If(master("zeal"), stun(THE, 6)), hurt(THE, "amt")) for p in ("P7", "P8")],
            [If([cmp("hx", ">", 320), cmp("hy", ">", 320), cmp("hx", "<", SIZE - 320), cmp("hy", "<", SIZE - 320)], [[goto(L_SPAWN, "hx %s %d" % ("+-"[dx < 0], abs(dx)), "hy %s %d" % ("+-"[dy < 0], abs(dy))), act("createunitvar", unit=BLAST, where=L_SPAWN, player="P6", var="made"), If(alive("made"), act("unitkill", unit="made"))] for dx, dy in WRATH_RING])],
            heal("hero", "hMax / 5"), snd("boom"), toast("\x11" + "WRATH OF AIUR!")])), comment="Kills fill it (WRATH_NEED): V burns every enemy around the hero."),
        trig("Craft", [cmp("menu", "==", 2), cmp("btn", "!=", 0)], If(press("3"), buy(TUNE_M, TUNE_E, inc("tune"), inc("crafted"), put("tmp", "wLv"), run("Apply the weapon"), run("Name the next effect"), IfElse(cmp("tmp", "==", "wLv"), toast("\x07Tuned to Mk {tune}: +12% damage. \x1eNext: {perkT}", "buy"),
             [snd("buy"), [If(level(k, n), If(cmp("wLv", "==", n), story("\x11" + "Mk %d %s:\x04 %s" % (LEVELS[n - 1], name, says), "player_amplify"))) for k in LEVEL_FX for n, (name, says) in enumerate(LEVEL_FX[k], 1)]]))),
             If(press("4"), buy(0, FEED, inc("fed"), inc("crafted"), run("Apply the hero"), opened("fed", "fed"), heal("beacon", 350), toast("\x07The Beacon drinks it. It is stronger, and it burns hotter.", "player_amplify"))),
             If(press("5"), buy(0, PROTO, inc("protos"), inc("points"), toast("\x07" + "A prototype: one more draft (T)", "buy"))), [click(k, put("menu", m)) for k, m in (("1", 3), ("2", 4))],
             If(press("7"), [put("btn", 0), IfElse([IN_DAY, cmp("dareN", "==", 0), cmp("night", ">=", 2)], [put("dareN", 1), run("Draw an omen"), put("omen2", "roll"), put("q", "roll"), run("Name an omen"), put("dirty", 1), toast("You dare the night. {omT}", "omen")], toast("\x1eOnly by day, and once a day", "no"))])),
        trig("Take a path", [cmp("menu", "==", 11), cmp("pathN", "==", 1), cmp("btn", "!=", 0)], [If(press(str(i)), [put("btn", 0), put("path", i), put("rank", 1), put("pathN", 0), put("menu", 0), put("flagsWas", 99), act("text.set", var="pathT", text=p["name"] + " I"), run("Apply the hero"), run("Open the keys"),
             [[build_time(a[1], ADDON_TIME // 2), act("prop.unittype", type=a[1], prop="mineralCost", mod="SetTo", value=a[3] * 2 // 3), act("prop.unittype", type=a[1], prop="gasCost", mod="SetTo", value=a[4] * 2 // 3)] for a in ADDONS] if p["key"] == "smith" else [], fx("vortex", "hx", "hy"), story("\x11" + "The path of the %s\x04 - %s; %s. It grows with what you do." % (p["name"], p["says"], p["more"]), "player_amplify")]) for i, p in enumerate(PATHS) if p],
             comment="One path for the whole game, after the first night. See PATHS."),
        trig("Weapons", [cmp("menu", "==", 3), cmp("btn", "!=", 0)], [If(press(str(i + 1)), [put("btn", 0), IfElse(cmp("own[%d]" % i, "==", 1), [put("c", i), run("Use a weapon"), put("menu", 0)], buy(w["m"], w["e"], put("c", i), run("Use a weapon"), snd("buy"), inc("crafted"), put("menu", 0)))]) for i, w in enumerate(WEAPONS)]),
        trig("Abilities", [cmp("menu", "==", 4), cmp("btn", "!=", 0)], [If(press(str(n)), [put("btn", 0), IfElse(cmp("ownAb[%d]" % i, "==", 1), [put("abil", i), run("Use an ability"), put("menu", 0)], buy(SPELLS[i]["m"], SPELLS[i]["e"], put("abil", i), run("Use an ability"), snd("buy"), inc("crafted"), put("menu", 0)))]) for n, i in enumerate(ABILITIES, 1)]),
        trig("Build", [cmp("menu", "==", 5), ALIVE, cmp("btn", "!=", 0)], click("6", put("menu", 12)), click("7", put("menu", 10)), If(press("8"), put("statT", 6 * SEC))),
        trig("Cheats", [cmp("menu", "==", 9), cmp("btn", "!=", 0)], [If(press(str(i)), [put("btn", 0), do, toast("\x1f" + "Cheat: " + say, "buy")]) for i, (say, do) in enumerate(CHEATS, 1)],
             comment="For a playtest (Build, then Cheats)."),
        trig("Interact", [STARTED, ALIVE, cmp("menu", "==", 0), cmp("btn", "!=", 0), cmp("gateAt", "==", 99), cmp("rk", "==", 99)],
             If([press("F"), near(*cam, 260)], [put("btn", 0), IfElse(cmp("beaconHp", ">=", "beaconMax"), toast("\x1eThe Beacon has no damage", "no"), IfElse(near(*cam, 260), buy(REPAIR[0], 0, heal("beacon", REPAIR[1]), toast("\x07The Beacon is repaired", "buy")), toast("\x1eGo to the Beacon to repair it", "no")))]),
             comment="R does what there is to do where the hero is: a gate travels or wakes, a node strikes. F is the second thing: at the Beacon it repairs it."),
        trig("Draft", [STARTED, cmp("points", ">", 0), cmp("pickN", "==", 0)], run("Offer upgrades"), If(cmp("toastN", "==", 0), IfElse(cmp("legN", ">", 0), toast("\x11" + "A LEGEND waits. \x17T\x04: keep 1 of 3. It changes how you play", "player_amplify"), toast("\x07" + "A draft is ready. \x17T\x04: keep 1 of 3", "level")))),
        trig("Pick", [cmp("menu", "==", 1), cmp("pickN", "==", 1), cmp("btn", "!=", 0)], [If([press(str(i)), cmp("pickN", "==", 1)], [put("q", "a%d" % i), put("btn", 0), run("Take the upgrade")]) for i in (1, 2, 3)],
             If(press("7"), IfElse(has(0, 8), [take(0, 8), run("Offer upgrades"), snd("click")], toast("\x08Not enough gas", "no")))),
        trig("No more drafts", [cmp("menu", "==", 1), cmp("points", "==", 0)], put("menu", 0), put("dirty", 1)),
        trig("New prices", [cmp("menu", ">=", 1), cmp("menu", "<=", 5), cmp("t % 24", "==", 2)], put("dirty", 1)),
        trig("Draw", [cmp("t", ">", 8), ALIVE, cmp("dirty", "==", 1), cmp("t % 3", "==", 0)], run("Draw the card")),
        trig("Tooltips", [STARTED, cmp("t % 24", "==", 4)], [[put("tmp", n + " / 24 + 1"), tip(k, "Ready in {tmp} s      ")] for n, k in [("cd[%d]" % i, "slot%d" % i) for i in range(3)] + [("cdH", "heal0"), ("cdQ", "speed0")]],
             put("tmp", TUNE_M), put("tmp2", TUNE_E), tip("tune", "Tune all weapons: +12% damage\n{perkT}\n{tmp} minerals, {tmp2} gas    "),
             put("tmp", FEED), tip("feed", "Feed the Beacon: +250 hit points, a hotter light\n{tmp} gas    "), put("tmp", PROTO), tip("proto", "Prototype: one more draft\n{tmp} gas    ")),
    ])


def thrown(i):
    u = "kn%d" % i
    # 20 pixels on, the way it goes: is that a tile where units can walk?
    side = lambda v, way, speed, pos: [put(v, up(u, pos)), IfElse(cmp("%s[%d]" % (way, i), "==", 1), inc(v, "%s[%d] / 100" % (speed, i)), dec(v, "%s[%d] / 100" % (speed, i)))]
    push = lambda way, speed, halt: IfElse(cmp("%s[%d]" % (way, i), "==", 1), setup(u, halt, "%s[%d]" % (speed, i), mod="Add"), setup(u, halt, "%s[%d]" % (speed, i), mod="Subtract"))
    return [lst("tkT", i, 1, "Subtract"), IfElse([alive(u), ucmp(u, "order", "!=", 0)], [
        side("knX", "tkA", "tkX", "posX"), side("knY", "tkB", "tkY", "posY"), put("knG", 0),
        If([cmp("knX", "<", SIZE), cmp("knY", "<", SIZE)], [put("knX", "knX / 32"), put("knY", "knY / 32"), put("knD", "walk[knY * 8 + knX / 24]"), put("knG", "knD / pow2[knX % 24] % 2")]),
        put("knU", up(u, "unitType")), If(cmp("knU", "<", 228), If(cmp("eFly[rowOf[knU]]", "==", 1), put("knG", 1))),
        IfElse(cmp("knG", "==", 1), [If([cmp("tkT[%d]" % i, "==", THROW_T - 1), ucmp(u, "maelstromTimer", "==", 0)], [put("knX", "knX * 32 + 16"), put("knY", "knY * 32 + 16"), act("unitorderxy", unit=u, order=WALK, x="knX", y="knY")]),
                                     push("tkA", "tkX", "haltX"), push("tkB", "tkY", "haltY")], lst("tkT", i, 0)),
        If([cmp("tkT[%d]" % i, "==", 0), ucmp(u, "order", "==", WALK)], act("unitorderat", unit=u, order=14, where=L_HERO))], lst("tkT", i, 0))]


def hero(world):
    siph = aug("siphon")
    ready = lambda c, e, *do: IfElse(cmp(c, ">", 0), toast("\x1eIt is not ready", "no"), IfElse(ucmp("hero", "energy", ">=", e), [setup("hero", "energy", e, mod="Subtract"), put("eLow", 0), do, put("dirty", 1)], toast("\x1eNot enough energy", "no")))
    static = [ucmp(THE, "order", "!=", 0), unear(THE, "hx", "hy", 110)]
    return folder("Hero", [
        trig("Slip past", [STARTED, ALIVE], If(cmp("slipT", ">", 0), dec("slipT"), If(cmp("slipT", "==", 0), [setup("hero", "statusFlags.IsGathering", 0), put("stuckT", 0),
                 # Still there: it stands a pixel inside a building, and then no order moves it any more. A move to its own place sets it free; its order goes on.
                 If([Any(*[ucmp("hero", "order", "==", o) for o in (6, 14, 10, FOLLOW, TO_NODE)]), cmp("gc", "==", 0), near("ax", "ay", 24)],
                    [put("x", up("hero", "orderTargetX")), put("y", up("hero", "orderTargetY")), put("tmp", up("hero", "order")), act("moveunit", count=1, unit=GHOST, player="P1", from_=L_HERO, to=L_HERO),
                     goto(L_STEP, "x", "y"), IfElse(cmp("tmp", "==", 6), act("unitorderat", unit="hero", order=6, where=L_STEP), act("unitorderat", unit="hero", order=14, where=L_STEP))])])),
             IfElse([Any(*[ucmp("hero", "order", "==", o) for o in (6, 14, 10, FOLLOW, TO_NODE)]), cmp("gc", "==", 0), near("ax", "ay", 24)], inc("stuckT"), [put("stuckT", 0), put("ax", "hx"), put("ay", "hy")]),
             # Rung in by the squad: the game gives up on a walk at once, with no order left to watch, so it slips while four of them stand close and it walks or stands.
             put("inRing", 0), goto(L_STEP, "hx", "hy", 80), If([Any(*[ucmp("hero", "order", "==", o) for o in (2, 3, 6, 14)]), cond("bring", player="P6", cmp="AtLeast", n=4, unit=229, where=L_STEP)], put("inRing", 1)),
             If(cmp("stuckT", ">=", 4), For(0, MARKS - 1, If([cmp("mT[counter]", ">", 0), near("mX[counter]", "mY[counter]", 60)], put("inRing", 1)))),
             If(cmp("stuckT", ">=", 16), put("inRing", 1)), If([cmp("inRing", "==", 1), cmp("slipT", "==", 0)], [put("slipT", 36), setup("hero", "statusFlags.IsGathering", 1)]),
             comment="The squad can press the hero into a corner. When it has an order to walk (also to an enemy, a node or a unit it follows) and gets nowhere, it goes through the units in the way for a moment, as workers do; at once when a shell is about to fall on it."),
        trig("What changes the weapon", [STARTED, ALIVE], put("flags", "lowHp"), [If(cmp(v, ">", 0), inc("flags", b)) for v, b in (("moved", 2), ("dashT", 4), ("clockT", 8), ("burstT", 16), ("spikeT", 32), ("driveT", 64), ("focusT", 2048))], inc("flags", "furyL * 128"), inc("flags", "dark * %d" % (1 << 20)), inc("flags", "lit * %d" % (1 << 21)), inc("flags", "flow * 4096"), inc("flags", "edge * 65536"), put("stride", 0), If([IN_DAY, cmp("calm", ">", 3 * SEC)], put("stride", 1)), inc("flags", "stride * 1024"), If(IN_NIGHT, inc("flags", 1 << 22)), If(cmp("flags", "!=", "flagsWas"), [put("flagsWas", "flags"), run("Apply the weapon")])),
        trig("H Heal", [press("Z"), STARTED, ALIVE], IfElse(cmp("hpNow", ">=", "hMax"), toast("\x1eNo damage to heal", "no"), ready("cdH", "20 * energyM / 100", heal("hero", "hMax * 35 / 100"), put("bleedT", 0), put("cdH", "%d / (100 + 12 * %s)" % (15 * SEC * 100, aug("flux"))), snd("player_amplify")))),
        trig("Q Speed", [press("X"), STARTED, ALIVE], ready("cdQ", "12 * energyM / 100", put("dashT", 4 * SEC), If(master("move"), put("dashT", 6 * SEC)), setup("hero", "ensnareTimer", 0), put("cdQ", "%d / (100 + 12 * %s)" % (11 * SEC * 100, aug("flux"))), If(cmp(syn("Slipstream"), "==", 1), put("cdQ", "cdQ / 2")), snd("breath"),
             If(cmp(aug("thunder"), "==", 1), [put("slipT", 4 * SEC), setup("hero", "statusFlags.IsGathering", 1), put("amt", "power * 6"), fx("crush", "hx", "hy"), snd("boom"), [foes(p, [ucmp(THE, "order", "!=", 0), unear(THE, "hx", "hy", 150)], hurt(THE, "amt")) for p in ("P7", "P8")]]))),
        [spell_triggers(s, k) for s, k in enumerate(SLOT_KEYS)],
        trig("Energy", ALIVE, put("eWas", up("hero", "energy")), put("eLow", 0), If(cmp("eWas", ">", 3), put("eLow", "eWas - 3"))),
        trig("Shots", [ALIVE, STARTED], put("gc", val("max", a=up("hero", "groundWeaponCooldown"), b=up("hero", "airWeaponCooldown"))), If(cmp("gc", ">", "gcWas"), [
            inc("shots"), put("amt", 0), act("setunitvartarget", unit="hero", var="aim"),
            If([cmp(aug("echo"), "==", 1), cmp("shots % 3", "==", 0), alive("aim")], [put("ox", up("aim", "posX")), put("oy", up("aim", "posY")), [foes(p, [ucmp(THE, "order", "!=", 0), unear(THE, "ox", "oy", 70)], hurt(THE, "wDmg")) for p in ("P7", "P8")]]),
            # The Flamethrower: the weapon hits the target and what is near it, and this all on the way there. The flame starts at the hero; for a target farther than one flame goes, a second one starts halfway.
            If([cmp("c", "==", 1), alive("aim")], [put("ox", up("aim", "posX")), put("oy", up("aim", "posY")), put("flD", up("hero", "currentDirection1")), put("flD", "(flD + 4) / 8 % 32"), flame("hx", "hy", "flD"),
                If(Not(near("hx", "hy", FLAME_REACH, "ox", "oy")), flame("(hx + ox) / 2", "(hy + oy) / 2", "flD")),
                put("q", "wDmg * (1 + armed)"), put("x", "(hx * 2 + ox) / 3"), put("y", "(hy * 2 + oy) / 3"), put("tmp", "(hx + ox * 2) / 3"), put("tmp2", "(hy + oy * 2) / 3"),
                [foes(p, [ucmp(THE, "order", "!=", 0), Any(unear(THE, "x", "y", 28), unear(THE, "tmp", "tmp2", 28)), Not(unear(THE, "ox", "oy", 32))], If(cmp("igS", "==", 1), BURNS), hurt(THE, "q")) for p in ("P7", "P8")]]),
            If([cmp("c", "==", 3), alive("aim")], act("setunitvar", unit="aim", var="dotU"), put("dotT", 3 * SEC), put("dotX", up("aim", "posX")), put("dotY", up("aim", "posY"))), If(cmp("c", "==", 6), put("spikeT", 2 * SEC)),
            If([cmp("c", "==", 7), cmp("armed", "==", 1), alive("aim")], [put("ox", up("aim", "posX")), put("oy", up("aim", "posY")), [foes(p, unear(THE, "ox", "oy", 56), If(ucmp(THE, "ensnareTimer", "<", 10), setup(THE, "ensnareTimer", 12))) for p in ("P7", "P8")]]),
            If(cmp(siph, ">", 0), [put("tmp", "(%s * 2 + wCd / 10) * wCd / 24 + 1" % siph), If([cmp(syn("Blood Engine"), "==", 1), cmp("lowHp", "==", 1)], put("tmp", "tmp * 3")), heal("hero", "tmp")]),
            If(alive("aim"), [put("tmpU", up("aim", "unitType")), If(cmp("tmpU", "<", 228), If(cmp("rowOf[tmpU]", "!=", 0), [
                If(cmp("c", "==", 7), [If(ucmp("aim", "ensnareTimer", "<", 10), setup("aim", "ensnareTimer", 12)), put("amt", "wDmg * 35 / 100"), If(level("snare", 2), put("amt", "wDmg * 70 / 100"))]), run("What a shot does"), If(cmp("amt", ">", 0), hurt("aim", "amt"))]))]),
            # The next shot: the special one of the weapon, or the shot faster when it keeps to one target.
            put("tmp", "armed"), If(cmp("cEvery[c]", ">", 0), [put("armed", 0), If(cmp("(shots + 1) % cEvery[c]", "==", 0), put("armed", 1))]),
            put("tmp2", "spin"), put("ox", -1), If(alive("aim"), [put("ox", up("aim", "posX")), put("oy", up("aim", "posY"))]),
            IfElse([cmp("c", "==", 2), alive("spinU"), ucmp("spinU", "posX", "==", "ox"), ucmp("spinU", "posY", "==", "oy")], If(cmp("spin", "<", SPIN_MAX), inc("spin")), [put("spin", 0), If(alive("aim"), act("setunitvar", unit="aim", var="spinU"))]),
            If(Any(cmp("tmp", "!=", "armed"), cmp("tmp2", "!=", "spin")), run("Apply the weapon"))]), put("gcWas", "gc"),
            comment="The weapon's cooldown goes up when it fires. The passive of each weapon acts on the target, and then the next shot is set: the special shot of the weapon, or faster."),
        trig("Ammo cycle", [ALIVE, STARTED, cmp("cCycle[c]", ">", 0)], inc("cycT"), If(cmp("cycT", ">=", "cCycle[c]"), [put("cycT", 0), put("armed", "1 - armed"), run("Apply the weapon"), snd("click")]),
             comment="A weapon with a cycle changes to its twin and back by turns."),
        trig("Fire", [STARTED, cmp("t % 12", "==", 10)], If(cmp("igN", ">", 0), [For(0, BLASTS - 1, If(cmp("counter", "<", "igN"), [put("ox", "igX[counter]"), put("oy", "igY[counter]"), fx("fire", "ox", "oy"), [foes(p, [ucmp(THE, "order", "!=", 0), unear(THE, "ox", "oy", 80)], BURNS) for p in ("P7", "P8")]])), put("igN", 0)]),
             If(cmp("burnL", ">", 0), [put("amt", "power * burnL * 22 / 100 + 1"), put("j", 0), [foes(p, [ucmp(THE, "order", "!=", 0), ucmp(THE, "killCount", ">", 0)], [setup(THE, "killCount", 1, mod="Subtract"), If([cmp("j", "<", 3), cmp("t % 24", "==", 10)], [inc("j"), fx("hit", up(THE, "posX"), up(THE, "posY"))]), If([level("riot", 3), ucmp(THE, "ensnareTimer", "<", 4)], setup(THE, "ensnareTimer", 5)), hurt(THE, "amt")]) for p in ("P7", "P8")]]),
             comment="A burning enemy keeps the half seconds that it burns in its kill count, which the horde does not need. With Firestorm, one that died on fire sets fire to those near it. At most three flames a second are drawn."),
        trig("Flames", [STARTED, cmp("burnL", ">", 0), cmp("t %% %d" % FLAMES_T, "==", 3)], put("j", 0), [foes(p, [cmp("j", "<", FLAMES_N), ucmp(THE, "order", "!=", 0), ucmp(THE, "killCount", ">", 0), unear(THE, "vx", "vy", 420)], [inc("j"), effects.picture(FLAMES, up(THE, "posX"), up(THE, "posY"), 18, FLAMES_T)]) for p in ("P7", "P8")],
             comment="A small flame on each burning enemy on the screen, where it is now, again and again."),
        trig("Thrown back", STARTED, If(cmp("stunC", ">", 0), dec("stunC")), If(cmp("suitC", ">", 0), dec("suitC")), [If(cmp("tkT[%d]" % i, ">", 0), thrown(i)) for i in range(THROW_N)],
             comment="Moves the exact place (halt x and y) of each thrown enemy, as the psi emitter does, but never onto ground where it could not walk. At the end it comes for the hero again."),
        trig("The suit strikes back", [STARTED, ALIVE, cmp("upSuit", ">=", 3), cmp("lowHp", "==", 1), cmp("calm", "==", 0), cmp("suitC", "==", 0)], put("suitC", SUIT_GAP * SEC), fx("ice", "hx", "hy"), snd("boom"), crowd(130, throw(THE), stun(THE), x="hx", y="hy")),
        trig("Light that bites", [STARTED, cmp("beaconUp", "==", 1), cmp("fed", ">=", 3), cmp("t % 24", "==", 9)], crowd(260, If(ucmp(THE, "ensnareTimer", "<", 4), setup(THE, "ensnareTimer", 5)), If(cmp("fed", ">=", 6), BURNS), x=str(world["camp"][0]), y=str(world["camp"][1])), comment="The Beacon, fed three times and more."),
        trig("It mends itself", [STARTED, cmp("upWall", ">=", 3), cmp("t % 24", "==", 21)], [Each(a[1], "P1", If(ucmp(THE, "statusFlags.Completed", "==", 1), heal(THE, "3 + night"))) for a in ADDONS]),
        trig("Nothing slows it", [ALIVE, master("plate")], If(ucmp("hero", "ensnareTimer", ">", 1), setup("hero", "ensnareTimer", 1))),
        trig("The raised", cmp("raN", ">", 0), For(0, BLASTS - 1, If([cmp("counter", "<", "raN"), cmp(val("unitcount", unit=BROOD, player="P1") , "<", "raiseM")], [goto(L_SPAWN, "raX[counter]", "raY[counter]"), put("tmpU", BROOD), If(cmp(aug("brood"), "==", 1), If(cmp(val("unitcount", unit=HYDRA, player="P1"), "<", "raiseM / 2"), put("tmpU", HYDRA))),
             act("createunitvar", unit="tmpU", where=L_SPAWN, player="P1", var="made"), If(alive("made"), [inc("raiseN"), setup("made", "removeTimer", "%d * (1 + %s)" % (RAISE_T * SEC, syn("Hive Mind"))), If(master("raise"), setup("made", "removeTimer", 10 * SEC, mod="Add")), act("unitorderat", unit="made", order=14, where=L_HERO), fx("spores", "raX[counter]", "raY[counter]"), snd("rise")])])), put("raN", 0),
             comment="A Zerg that the hero killed rises, on the hero's side, with the hit points and claws of tonight's horde, for RAISE_T seconds. It is Player 1's, so the hero's splash spares it and what it kills counts as the hero's."),
        trig("The raised follow", [ALIVE, cmp("t % 24", "==", 14)], [Each(u, "P1", If(Not(close(THE, 200, "hero")), If(Any(ucmp(THE, "order", "==", IDLE), ucmp(THE, "order", "==", GUARD), Not(close(THE, 520, "hero"))), act("unitorderat", unit=THE, order=14, where=L_HERO)))) for u in (BROOD, HYDRA)]),
        trig("Corrosion", cmp("dotT", ">", 0), dec("dotT"), If(Not(alive("dotU")), [put("dotT", 0), If(level("acid", 3), [put("amt", "wDmg * 2"), fx("acid", "dotX", "dotY"), snd("small"), crowd(70, hurt(THE, "amt"), x="dotX", y="dotY")])]), If([cmp("dotT", ">", 0), cmp("dotT % 12", "==", 0)], [put("amt", "wDmg * 35 / 100 + 1"), put("tmpU", up("dotU", "unitType")), If(cmp("tmpU", "<", 228), If(cmp("rowOf[tmpU]", "!=", 0), [put("dotX", up("dotU", "posX")), put("dotY", up("dotU", "posY")), hurt("dotU", "amt"), If(ALIVE, heal("hero", "1 + night / 3"))]))])),
        trig("Static Field", [ALIVE, cmp(aug("static"), ">", 0), cmp("calm", "==", 0), cmp("stT", "==", 0)], put("stT", 9), put("amt", "power * %s * 70 / 100 + 2" % aug("static")), If(cmp(syn("Stormheart"), "==", 1), put("amt", "amt * 2")), [foes(p, static, If([master("static"), cmp("shots % 3", "==", 0)], stun(THE)), hurt(THE, "amt")) for p in ("P7", "P8")]),
        trig("Kinetic Barrier holds", [ALIVE, cmp("barP", ">", 0)], IfElse(ucmp("hero", "defensiveMatrixTimer", ">", 0), [put("tmp", up("hero", "defensiveMatrixHp")), If(cmp("tmp", "<", 250), [put("tmp", "250 - tmp"), If(cmp("tmp", ">", "barP"), put("tmp", "barP")), setup("hero", "defensiveMatrixHp", "tmp", mod="Add"), dec("barP", "tmp")])], put("barP", 0)),
             comment="The game's shield holds 255 at most. This fills it again from what the ability has left."),
        trig("Overflow", cmp("oN", ">", 0), put("oD", "power * %s * 60 / 100 + 2" % aug("over")), If(cmp(syn("Stormheart"), "==", 1), put("oD", "oD * 2")), For(0, BLASTS - 1, If(cmp("counter", "<", "oN"), [put("ox", "oX[counter]"), put("oy", "oY[counter]"), [foes(p, [ucmp(THE, "order", "!=", 0), unear(THE, "ox", "oy", 80)], If(master("over"), BURNS), hurt(THE, "oD")) for p in ("P7", "P8")]])), put("oN", 0)),
        trig("Toxic Cloud", cmp("toxT", ">", 0), dec("toxT"), If(cmp("toxT % 12", "==", 0), [put("amt", "power * 55 / 100 + 1"), [foes(p, [ucmp(THE, "order", "!=", 0), unear(THE, "toxX", "toxY", 96)], hurt(THE, "amt")) for p in ("P7", "P8")]]), If(cmp("toxT", "==", 0), act("removeall", unit=WEB, player="P1"))),
        trig("Heal with time", [ALIVE, cmp("t % 24", "==", 0)],
             put("tmp", 0), If(cmp("calm", ">", 4 * SEC), inc("tmp", 2)), If([cmp("lit", "==", 1), cmp("calm", ">", 2 * SEC)], inc("tmp", "2 + 4 * %s" % syn("Sunguard"))), put("f1", 0), Each(REGEN, "P6", If(unear(THE, "hx", "hy", 220), put("f1", 4))), If(alive("comp1"), If(close("comp1", 260, "hero"), inc("f1", 2))),
             If(cmp("upSuit", ">=", 5), inc("tmp")), If(cmp("dark", "==", 1), put("tmp", 0)), inc("tmp", "f1"), If(cmp("tmp", ">", 0), heal("hero", "1 + hMax * tmp / 100")), act("unitvital", mod=1, unit="hero", vital=2, n="3 + %s" % aug("flux")),
             [If(alive("comp%d" % i), [put("f1", 0), Each(REGEN, "P6", If(close(THE, 220, "comp%d" % i), put("f1", 4))), If(alive("comp1"), If(close("comp1", 260, "comp%d" % i), inc("f1", 2))), heal("comp%d" % i, "(2 + f1 * night / 2) * (1 + %s / 3)" % aug("comp"))]) for i in range(len(COMPANIONS))]),
        trig("Remember the way", [STARTED, ALIVE], put("tmp", "clock %% %d" % REWIND), lst("rwX", "tmp", "hx"), lst("rwY", "tmp", "hy"), lst("rwH", "tmp", "hpNow"), comment="The last 3 seconds, for Rewind."),
        trig("Resurrection Stasis", [STARTED, ALIVE], If(cmp("stasCd", ">", 0), dec("stasCd")),
             If([cmp("stasCd", "==", 0), cmp("hpNow", "<=", "hMax * 15 / 100")], [put("stasT", 5 * SEC), put("stasCd", 240 * SEC), put("bleedT", 0), setup("hero", "statusFlags.Invincible", 1), toast("\x1fResurrection Stasis: nothing can hurt you for a moment. Get out!", "stasis")]),
             If(cmp("stasT", ">", 0), [dec("stasT"), If(cmp("t % 2", "==", 0), heal("hero", 1)), If(Any(cmp("stasT", "==", 0), cmp("hpNow", ">=", "hMax * 65 / 100")), [put("stasT", 0), setup("hero", "statusFlags.Invincible", 0)])]),
             comment="At 15% of the hit points. Once in 4 minutes."),
        trig("Bleeding", [ALIVE, cmp("bleedT", ">", 0)], dec("bleedT"), If(cmp("bleedT % 24", "==", 0), [put("amt", "2 + night / 2"), harm("amt"),
             goto(L_SPAWN, "hx", "hy"), choose("bloodI", [(k, [If(alive("bl%d" % k), act("unitremove", unit="bl%d" % k)), act("createunitvar", unit=BLOOD, where=L_SPAWN, player="P6", var="bl%d" % k),
                 If(alive("bl%d" % k), [setup("bl%d" % k, "statusFlags.NoCollide", 1), act("unitgive", unit="bl%d" % k, player="P12"), put("bl%dT" % k, BLOOD_LIFE)])]) for k in range(BLOOD_N)]), inc("bloodI"), If(cmp("bloodI", ">=", BLOOD_N), put("bloodI", 0))])),
        trig("The blood fades", [], [If(cmp("bl%dT" % k, ">", 0), [dec("bl%dT" % k), If(cmp("bl%dT" % k, "==", 0), act("unitremove", unit="bl%d" % k))]) for k in range(BLOOD_N)],
             comment="A trail of blood behind a bleeding hero. Each drop fades by its own picture, and goes before that ends."),
        trig("Heartbeat", [ALIVE, cmp("hpNow * 100", "<=", "hMax * 30")], If(cmp("beatT", ">", 0), dec("beatT")), If(cmp("beatT", "==", 0), [put("beatT", 48), snd("heartbeat")]), comment="Under 30% health the hero hears its heart, as in the first map."),
        trig("Footsteps", [ALIVE, Any(ucmp("hero", "order", "==", 6), ucmp("hero", "order", "==", 14))], If(cmp("stepT", ">", 0), dec("stepT")), If(cmp("stepT", "==", 0), [put("stepT", 7), rnd("tmp", 0, 4), If(cmp("tmp", ">=", "stepL"), inc("tmp")), put("stepL", "tmp"),
             choose("tmp", [(i, snd("player_step_grass_0%d" % (i + 1))) for i in range(6)])]), comment="Grass under the hero's feet while it walks, as in the first map: six steps, never the same one twice."),
        trig("It hurts", [ALIVE, cmp("calm", "==", 0), cmp("hurtS", "==", 0)], put("hurtS", 5 * SEC), [If(cmp("t % 4", "==", i), snd("player_hurt_0%d" % (i + 1))) for i in range(4)]),
        trig("The hero dies", [STARTED, Not(ALIVE), cmp("over", "==", 0)], inc("deadT"),
             If(cmp("deadT", "==", 1), [If(cmp("dropM + dropE", ">", 0), clear(DROP, "dropX", "dropY")),
                                        put("dropM", val("resources", res="Ore", player="P1")), put("dropE", val("resources", res="Gas", player="P1")), put("dropM", "dropM / 2"), put("dropE", "dropE / 2"), take("dropM", "dropE"),
                                        put("dropX", "hx"), put("dropY", "hy"), If(cmp("dropM + dropE", ">", 0), lay(DROP, "hx", "hy")), put("menu", 0), put("dotT", 0), put("bleedT", 0), put("barP", 0), put("stasT", 0), toast("\x08You are down. Half of what you carried lies there.", "no")]),
             If(cmp("deadT", "<=", 60), act("brightness", n="31 - deadT / 3", to="P1")), If(cmp("deadT", "==", 8 * SEC), [run("Make the hero"), IfElse(ALIVE, [For(0, REWIND - 1, [lst("rwX", "counter", world["camp"][0]), lst("rwY", "counter", world["camp"][1] + 126), lst("rwH", "counter", 0)]), put("deadT", 0), put("bright", 12), snd("step")], put("deadT", 7 * SEC))]), comment="The Beacon brings the hero back. What was drafted and crafted stays."),
        trig("Pick it up again", [ALIVE, cmp("dropM + dropE", ">", 0), near("dropX", "dropY", 150)], give("dropM", "dropE"), toast("\x07" + "You have it back: {dropM} minerals, {dropE} gas", "loot"), put("dropM", 0), put("dropE", 0), clear(DROP, "dropX", "dropY")),
    ])


def paths(world):
    cam = world["camp"]
    strike = lambda n, *do: [foes(p, [ucmp(THE, "order", "!=", 0), cmp("j", "<", n), unear(THE, "x", "y", "tmp2")], [inc("j"), *do, hurt(THE, "amt")]) for p in ("P7", "P8")]
    return folder("Paths, omens and what is built", [
        trig("The path", [STARTED, cmp("path", ">", 0), cmp("t % 24", "==", 15)], put("deed", 0), put("deedA", 0), choose("path", [(i, [put("deed", p["deed"]), If(cmp("rank", "==", 1), put("deedA", p["at"][0])), If(cmp("rank", "==", 2), put("deedA", p["at"][1])),
                 choose("rank", [(r, act("text.set", var="pathT", text="%s %s" % (p["name"], RANKS[r]))) for r in (1, 2, 3)]), IfElse(cmp("deedA", ">", 0), act("text.set", var="deedT", text="{pathT}: {deed} of {deedA} %s to the next rank" % p["what"]), act("text.set", var="deedT", text="{pathT}: the highest rank"))]) for i, p in enumerate(PATHS) if p]),
             If([cmp("deedA", ">", 0), cmp("deed", ">=", "deedA")], [inc("rank"), inc("points"), put("dirty", 1), run("Apply the hero"), run("Open the keys"), put("flagsWas", 99), fx("vortex", "hx", "hy"), story("\x11" + "Your path deepens: rank {rank}.\x04 One more draft (T).", "player_amplify")]),
             comment="Counts what the path asks for. A rank makes the path stronger, see Apply the weapon and Apply the hero, and gives a draft."),
        trig("The morning's omen", [STARTED, IN_DAY, cmp("omen", ">", 0), Any(cmp("phT", "==", DAY - 14 * SEC), cmp("phT", "==", 30 * SEC))], put("q", "omen"), run("Name an omen"), toast("\x11" + "Tonight: {omT}", "omen")),
        trig("Omen text", [STARTED, cmp("t % 24", "==", 3)], act("text.set", var="omenT", text="\x1eNo omen for the night"), If(cmp("omen", ">", 0), [put("q", "omen"), run("Name an omen"), act("text.set", var="omenT", text="{omT}")]), If(cmp("omen2", ">", 0), [put("q", "omen2"), run("Name an omen"), act("text.add", var="omenT", text="  And: {omT}")])),
        trig("Omens at work", [STARTED, IN_NIGHT, cmp("t % 24", "==", 13)], If(om("swift"), foes("P7", [ucmp(THE, "order", "!=", 0), cmp("eKind[rowOf[uT]]", "!=", 2)], setup(THE, "stimTimer", 6))),
             If(om("mend"), foes("P7", [ucmp(THE, "order", "!=", 0), cmp("uT", "<", 228)], heal(THE, "3 * hpM / 100")))),
        trig("Brood carriers", [cmp("t % 12", "==", 6)], put("x", 0), Each(LORD, "P7", If([ucmp(THE, "order", "!=", 0), unear(THE, *cam, 210)], [put("x", up(THE, "posX")), put("y", up(THE, "posY")), setup(THE, "lastAttackingPlayer", "P12"), act("unitkill", unit=THE)])),
             If(cmp("x", ">", 0), [pack("4 + night / 2", LING, "P7", AT_BEACON), fx("bigblood", "x", "y"), snd("growl1"), If(cmp("toastN", "==", 0), toast("\x08" + "A brood carrier has come through. Shoot the next one down on its way"))]),
             comment="It flies to the Beacon and drops a pack there. Shot down on the way, it drops nothing."),
        trig("The Beacon strikes", [path("warden"), cmp("beaconUp", "==", 1), cmp("t % (54 - 12 * rank)", "==", 0)], put("x", cam[0]), put("y", cam[1]), put("j", 0), put("tmp2", 460), put("amt", "14 * grow / 100"), strike("rank", fx("star", up(THE, "posX"), up(THE, "posY"))), If(cmp("j", ">", 0), snd("lance")),
             comment="The path of the Warden: as many at once as its rank."),
        trig("Arc Towers", [cmp("aArc", "==", 1), cmp("t %% %d" % ARC_EVERY, "==", 20)], put("arN", 0), Each(ARC, "P1", If([ucmp(THE, "statusFlags.Completed", "==", 1), cmp("arN", "<", 12)], [lst("tX", "arN", up(THE, "posX")), lst("tY", "arN", up(THE, "posY")), inc("arN")])),
             put("tmp", 0), For(0, 11, If(cmp("counter", "<", "arN"), [put("x", "tX[counter]"), put("y", "tY[counter]"), put("j", 0), put("tmp2", ARC_R), put("amt", "15 * gunM / 100 * (100 + 20 * %s) / 100" % aug("amp")), strike(ARC_HITS, fx("bolt", up(THE, "posX"), up(THE, "posY"))), If(cmp("j", ">", 0), [put("tmp", 1), fx("star", "x", "y - 30")])])), If(cmp("tmp", "==", 1), snd("zap"))),
        trig("What stands", [STARTED, cmp("t % 24", "==", 19)], put("standN", 0), [Each(a[1], "P1", If(ucmp(THE, "statusFlags.Completed", "==", 1), inc("standN"))) for a in ADDONS],
             Each(MILITIA, "P1", If([ucmp(THE, "statusFlags.Completed", "==", 1), ucmp(THE, "unknown0x106", "!=", 1)], [setup(THE, "unknown0x106", 1), setup(THE, "hp", "70 * squadM / 100"), inc("milN")])), put("squadN", "milN + rescued"),
             [act("setmemory", mod="SetTo", n="milCap * 2", addr="0x%X" % a) for a in (0x5821D4, 0x582234)],
             comment="The room for militia is the Terran supply: the game itself says when there is no more."),
    ])


def jungle(world):
    n_poi, n_rock = len(world["pois"]), len(world["rocks"])
    quiet = cond("bring", player="P8", cmp="Exactly", n=0, unit=230, where=L_AREA)
    flee = lambda o, h: [IfElse(cmp(o, ">=", h), inc(o, 190), If(cmp(o, ">", 250), dec(o, 190))), If(cmp(o, ">", SIZE - 60), put(o, SIZE - 60))]
    free = lambda k, c: [clear(c["u"]), lst("joined", k, 1), inc("rescued"), goto(L_SPAWN, "x", "y"), act("createunitvar", unit=c["u"], where=L_SPAWN, player="P6", var="comp%d" % k), story("\x1f" + c["says"], "level")]
    travel = lambda i, x, y: [goto(L_STEP, x, y + 70), [If(alive("comp%d" % k), If(close("comp%d" % k, 420, "hero"), [act("unitlocation", where=L_POINT, unit="comp%d" % k), act("moveunit", count=1, unit=c["u"], player="P6", from_=L_POINT, to=L_STEP)])) for k, c in enumerate(COMPANIONS)],
                              act("moveunit", count=1, unit=GHOST, player="P1", from_=L_HERO, to=L_STEP), show_hero(L_STEP), put("menu", 0), put("btn", 0), put("dirty", 1), snd("step")]
    # The maelstrom where a stun mine went off: the hidden flyer of the alarm drops it on an enemy there (the mine's own blast is no maelstrom in the game).
    stun = If(alive("strikeU"), [put("j", 0), [foes(p, [cmp("j", "==", 0), ucmp(THE, "statusFlags.InAir", "==", 0), unear(THE, "mx", "my", 110)], put("j", 1), act("unitorderunit", unit="strikeU", order=10, target=THE), put("stkT", 10)) for p in ("P7", "P8")]])
    return folder("Jungle", [
        trig("A click on a picture", [ALIVE, STARTED], If(ucmp("hero", "order", "==", FOLLOW), [act("setunitvartarget", unit="hero", var="aim"), If(alive("aim"), If(ucmp("aim", "unitType", "==", NODE), [
                 put("clN", up("aim", "unknown0x106")), put("clX", "rX[clN]"), put("clY", "rY[clN] + 18"), act("unitorderxy", unit="hero", order=WALK, x="clX", y="clY")]))]), If([ucmp("hero", "order", "==", WALK), Any(ucmp("hero", "orderTargetX", "!=", "clX"), ucmp("hero", "orderTargetY", "!=", "clY"))], [
                 put("clX", up("hero", "orderTargetX")), put("clY", up("hero", "orderTargetY")), put("clN", 99),
                 For(0, len(world["rocks"]) - 1, If([cmp("rA[counter]", ">", 0), near("rX[counter] + 12", "rY[counter]", 64, "clX", "clY + 26")], [put("tmp", 34), If(cmp("rK[counter]", "==", 1), put("tmp", 42)),
                     IfElse(cmp("rK[counter]", "==", 1), [put("x", "rX[counter] + 12"), put("y", "rY[counter] - 26")], [put("x", "rX[counter]"), put("y", "rY[counter] - 4")]), If(near("x", "y", "tmp", "clX", "clY"), put("clN", "counter"))]))]),
             If(cmp("clN", "!=", 99), IfElse(ucmp("hero", "order", "==", IDLE), If([cmp("rA[clN]", ">", 0), near("rX[clN]", "rY[clN]", NODE_AT + 20, up("hero", "posX"), up("hero", "posY"))], [put("wk", "clN"), put("clN", 99)]), If([ucmp("hero", "order", "!=", WALK), ucmp("hero", "order", "!=", GUARD)], put("clN", 99)))),
             comment="A right-click on a node is a walk to it. The game takes a click on a node only on a solid pixel of its old, small picture: between two leaves it is a walk. So a walk that ends on the picture of a node is work there."),
        trig("Mine", [], put("j", 99), IfElse([ALIVE, STARTED], [
             If([ucmp("hero", "order", ">=", TO_NODE), ucmp("hero", "order", "<=", MINING)], [act("setunitvartarget", unit="hero", var="aim"), If(alive("aim"), If(ucmp("aim", "unitType", "==", NODE), [
                 put("i", up("aim", "unknown0x106")), If(Any(Not(off("rX[i]", "rY[i]", NODE_AT)), ucmp("hero", "order", "!=", TO_NODE)), [put("wk", "i"), act("unitorderxy", unit="hero", order=1, x="hx", y="hy")])]))]),
             If(cmp("wk", "!=", 99), If(Any(cmp("rA[wk]", "==", 0), off("rX[wk]", "rY[wk]", NODE_AT + 20)), put("wk", 99))),
             # Any other order of the player (a walk that is not to a node, an attack, a stop) ends the work, also a short walk that ends near the node: the next work begins with a click on a node.
             If([cmp("wk", "!=", 99), cmp("clN", "==", 99), Not(Any(*[ucmp("hero", "order", "==", o) for o in (IDLE, NOTHING, GUARD, TO_NODE, TO_NODE + 1, MINING)]))], put("wk", 99)),
             If([cmp("wk", "!=", 99), Any(ucmp("hero", "order", "==", IDLE), ucmp("hero", "order", "==", NOTHING))], [put("j", "wk"), If(ucmp("hero", "order", "==", IDLE), act("unitorderxy", unit="hero", order=NOTHING, x="hx", y="hy"))])], put("wk", 99)),
             If([cmp("j", "==", 99), cmp("rk", "!=", 99)], put("midOn", 1)),
             If(cmp("j", "!=", "rk"), [put("rk", "j"), put("mineT", 0), put("chopT", 0), put("hvP", 0), put("hvD", 1), put("strT", 0), run("Green")]),
             comment="The game's own order to mine only brings the hero to the node. Then the hero stands there, and the triggers do the work: the game must never begin to mine. It keeps the node where a Ghost keeps the target of its nuke, and freezes when the Ghost dies. A walk ends it. At work the hero does nothing else (order 23): it does not go for an enemy by itself."),
        trig("Work", cmp("rk", "!=", 99), inc("mineT"), put("k", "rK[rk]"),
             If(cmp("chopT", "==", 0), [put("chopT", CHOP), rnd("roll", 1, 4), choose("k", [(k, [If(cmp("roll", "==", i), snd("%s%d" % (r["sound"], i))) for i in (1, 2, 3, 4)]) for k, r in enumerate(ROCKS)])]), dec("chopT"),
             If(cmp("mineT", ">=", "rEvery[k] * 100 / (100 + 12 * %s)" % aug("harv")), [
             put("mineT", 0), put("amt", "rN[k] * (100 + 25 * %s) / 100" % aug("harv")), If(path("digger"), put("amt", "amt * (120 + 20 * rank) / 100")), If(cmp("event", "==", 4), put("amt", "amt * 3 / 2")), give("amt"), points("amt"), inc("mined", "amt"), lst("rA", "rk", 1, "Subtract"), If(cmp(syn("Gold Rush"), "==", 1), essence(2)),
             holds("rX[rk]", "rY[rk]", "rA[rk] * rN[k]"), 
             If(cmp("k", "==", len(ROCKS) - 1), [put("amt", "hMax / 18 + 1"), harm("amt")]),
             # The noise of the rich ones brings company.
             If(cmp("k", ">=", 3), [rnd("roll", 1, 100), If([cmp("roll", "<=", 16), cmp("roamT", ">", 24)], put("roamT", 24))]),
             If(cmp("rA[rk]", "==", 0), [put("offI", "rk"), put("offT", 10), put("rk", 99), put("wk", 99), snd("pop"), act("unitorderxy", unit="hero", order=1, x="hx", y="hy")])]),
             comment="Minerals come from here, not from the game: rN each rEvery frames, rA times."),
        trig("A clean strike", [STARTED, cmp("over", "==", 0)], IfElse(cmp("rk", "==", 99), If(cmp("still", "==", 0), put("chain", 0)), [
             put("tmp", "2 + rK[rk] / 2 + chain / 2"), If(cmp("tmp", ">", 4), put("tmp", 4)), inc("hvA", "tmp"), [If(cmp("hvA", ">=", 4), [dec("hvA", 4), inc("hvP", "hvD"), If(cmp("hvP", ">=", BAR - 1), [put("hvP", BAR - 1), put("hvD", -1)]), If(cmp("hvP", "<=", 0), [put("hvP", 0), put("hvD", 1)])]) for _ in range(2)],
             If(cmp("strT", ">", 0), dec("strT")),
             If(press("R"), [put("btn", 0), IfElse([cmp("strT", "==", 0), cmp("hvP", ">=", "hvZ"), cmp("hvP", "<", "hvZ + hvN")], [
                 inc("strikes"), If(cmp("chain", "<", 5), inc("chain")), put("amt", "rN[rK[rk]] * (1 + chain)"), put("hvS", 1),
                 # The middle of the green is a perfect strike: twice as much, and from a rich node now and then gas too.
                 If(cmp("hvP", "==", "hvZ + hvN / 2"), [put("hvS", 3), inc("perfects"), put("amt", "amt * 2"), If(cmp("edge", "<", 5), inc("edge")), rnd("roll", 1, 100), If(cmp("roll", "<=", "15 + 12 * rK[rk]"), [inc("finds"), give(None, "2 + 2 * rK[rk]"), snd("buy")])]),
                 give("amt"), If(master("harv"), give(None, 1)), points("amt"), inc("mined", "amt"), snd("loot"), put("gain", "amt"), put("gainT", 40), run("Green")],
                 [put("chain", 0), put("strT", SEC), snd("no"), put("gainT", SEC), put("hvS", 2), run("Green")])])]),
             comment="While the hero works, a white square goes to and fro on the harvest bar in the status text, faster on a richer node and with the row. E while it is in the green gives minerals on top, and more with each one in a row; in the middle of the green twice as much, and sometimes gas. E outside it ends the row, and E does nothing for a second."),
        trig("The harvest bar", [STARTED, cmp("over", "==", 0), cmp("rk", "!=", 99), cmp("t % 2", "==", 1)], put("k", "rK[rk]"),
             # The name says how the last stroke went: green a clean strike, yellow and white in turn a perfect one, red a miss. The bar itself only says where to press.
             put("tmp", 4), If(cmp("gainT", ">", 0), [dec("gainT", 2), choose("hvS", [(1, put("tmp", 7)), (2, put("tmp", 8)), (3, IfElse(cmp("t / 4 % 2", "==", 0), put("tmp", 0x17), put("tmp", 4)))])]),
             choose("k", [(k, choose("tmp", [(c, act("text.set", var="mineS", text="%s%s  " % (chr(c), r["name"]))) for c in (4, 7, 8, 0x17)])) for k, r in enumerate(ROCKS)]),
             # One square for each place and the same square for the target, only in other colours, and pips for the row: the line never changes its width, so it stays where it is.
             Repeat(BAR, IfElse(cmp("counter", "==", "hvP"), IfElse(cmp("strT", ">", 0), act("text.add", var="mineS", text="\x08\u25a0"), act("text.add", var="mineS", text="\x04\u25a0")),
                 IfElse(cmp("counter", "==", "hvZ + hvN / 2"), act("text.add", var="mineS", text="\x17\u25a0"),
                     IfElse([cmp("counter", ">=", "hvZ"), cmp("counter", "<", "hvZ + hvN")], act("text.add", var="mineS", text="\x07\u25a0"), act("text.add", var="mineS", text="\x1e\u25a1"))))),
             act("text.add", var="mineS", text="  "),
             Repeat(5, IfElse(cmp("counter", "<", "chain"), act("text.add", var="mineS", text="\x17\u25cf"), act("text.add", var="mineS", text="\x1e\u25cb"))),
             act("text.add", var="mineS", text="  "),
             Repeat(5, IfElse(cmp("counter", "<", "edge"), act("text.add", var="mineS", text="\x04\u25c6"), act("text.add", var="mineS", text="\x1e\u25c7"))),
             act("showtext", text="{mineS}", where="middle", to="P1"),
             comment="The status text while the hero works: the node, the bar and the row of clean strikes. The bar: hollow pale squares (not \\x05: in StarCraft: Remastered that grey takes the colour of all that follows it), the green zone with its yellow middle, and the white target, red after a miss while R rests."),
        trig("The sparks", cmp("sparkAt", "!=", "rk"), run("Sparks")),
        trig("Build on", [ALIVE, ucmp("hero", "order", "!=", 33)], [put("tmp", up("hero", "moveTargetX")), put("tmp2", up("hero", "moveTargetY")),
             [Each(a[1], "P1", If([ucmp(THE, "statusFlags.Completed", "==", 0), ucmp(THE, "posX", "==", "tmp"), ucmp(THE, "posY", "==", "tmp2")], act("unitorderunit", unit="hero", order=33, target=THE))) for a in ADDONS],
             If(ucmp("hero", "order", "==", FOLLOW), [act("setunitvartarget", unit="hero", var="aim"), If(alive("aim"), If([ucmp("aim", "unitType", "==", TOWER), ucmp("aim", "statusFlags.Completed", "==", 1)], act("unitorderunit", unit="hero", order=92, target="aim")))])],
             comment="A right-click on an add-on left half built: the Ghost builds on, as an SCV does (the click leaves the add-on's middle as where the Ghost goes, even when the Ghost stands by it already). On the Med Tower: it goes in."),
        trig("Done building", ALIVE, [If([cmp("wasB", "==", 1), ucmp("hero", "order", "!=", 33)], [put("slipT", 0), put("stuckT", 0), setup("hero", "statusFlags.IsGathering", 0)]),
             IfElse(Any(ucmp("hero", "order", "==", 33), ucmp("hero", "order", "==", 30)), put("wasB", 1), put("wasB", 0)),
             If([cmp("t % 8", "==", 6), ucmp("hero", "order", "!=", 33), ucmp("hero", "pathingFlags.IsStacked", "==", 1), cmp("bx", ">", 0), near("bx", "by", 90)],
                [put("x", "hx * 2 - bx"), put("y", "hy * 2 - by"), put("x", "(x + hx * 3) / 4"), put("y", "(y + hy * 3) / 4"), goto(L_STEP, "x", "y"), act("moveunit", count=1, unit=GHOST, player="P1", from_=L_HERO, to=L_STEP)])],
             comment="The game's order to build marks the Ghost as a worker that gathers (it reads the Ghost's own field as an SCV's): the mark off when it builds no more. "
                     "And the Ghost is bigger than an SCV: it can end a few pixels inside the add-on it built, and then cannot walk. A step away from the add-on sets it free."),
        trig("Hidden in the tower", [ALIVE, ucmp("hero", "statusFlags.InTransport", "==", 1), ucmp("hero", "order", "==", 5)], setup("hero", "orderID", 23),
             comment="In the Med Tower the Ghost hides and does not shoot: the game gives a unit in a building the order to guard as from a Bunker (5), and its shots from a Control Tower crash the game. Nothing (23) in its place."),
        trig("Med Tower", [ALIVE, cmp("aTower", "==", 1), cmp("t % 12", "==", 5)], IfElse(ucmp("hero", "statusFlags.InTransport", "==", 1), Each(TOWER, "P1", If(unear(THE, "hx", "hy", 48), [
                 If([cmp("medOn", "==", 0), cond("queueempty", unit=THE)], [put("medOn", 1), act("unittrain", unit=THE, type=HEAL_UNIT)]),
                 If([cmp("medOn", "==", 1), cond("trains", unit=THE, type=HEAL_UNIT)], heal("hero", "hMax * %d / 100 + 1" % HEAL_RATE)),
                 If([cmp("medOn", "==", 1), Any(cmp("hpNow", ">=", "hMax"), Not(cond("trains", unit=THE, type=HEAL_UNIT)))], [put("medOn", 0), act("unitclearq", unit=THE), act("unitorder", unit=THE, order=111),
                    If(cmp("hpNow", ">=", "hMax"), toast("\x07" + "You are whole again", "pop"))])])), put("medOn", 0)),
             Each(HEAL_UNIT, "P1", act("unitremove", unit=THE)),
             comment="In the Med Tower a Heal trains, and it heals the Ghost. Whole, or the Heal cancelled: the tower lets the Ghost out (111, unload all)."),
        trig("Out of a falling tower", [ALIVE, ucmp("hero", "statusFlags.InTransport", "==", 1), cmp("aTower", "==", 1)], Each(TOWER, "P1", If(ucmp(THE, "hp", "<", dict((a[0], a[8]) for a in ADDONS)["tower"] // 4), act("unitorder", unit=THE, order=111))),
             comment="A tower that falls kills who is in it (only a Bunker lets them out): at a quarter of its hit points it lets the Ghost out."),
        trig("Add-ons at work", [STARTED, cmp("t % 24", "==", 9)], act("removeall", unit=SPARKLER, player="P1"),
             [If(when or cmp("t", ">", 0), [act("prop.sprite", sprite=SPARKLER_SPRITE, prop="image", mod="SetTo", value=image), act("prop.image", image=image, prop="iscript", mod="SetTo", value=ADDON_LOOP) if loop else [],
                        Each(u, "P1", If(ucmp(THE, "statusFlags.Completed", "==", 1), [put("x", up(THE, "posX")), put("y", up(THE, "posY")), goto(L_STEP, "x", "y"), act("createunit", n=1, unit=SPARKLER, where=L_STEP, player="P1")])),
                        act("prop.image", image=image, prop="iscript", mod="SetTo", value=loop) if loop else []])
              for u, image, loop, when in ADDON_WORK],
             act("prop.sprite", sprite=SPARKLER_SPRITE, prop="image", mod="SetTo", value=SPARKS),
             comment="The game shows an add-on at work only while something is made in it (the Comsat, the lab, the shop, the silo). The others work by triggers: the picture of their work goes on top, on the unit of the sparks. "
                     "Lights blink (their own script does it): the Watchtower's all the time, Covert Ops' at night."),
        trig("Hit at the work", [STARTED, ALIVE, cmp("t % 12", "==", 4), Any(cmp("rk", "!=", 99), ucmp("hero", "order", "==", 33))], [put("tmp2", 0),
             [foes(p, [ucmp(THE, "order", "==", 10), ucmp(THE, "statusFlags.InAir", "==", 0), unear(THE, "hx", "hy", 64)], inc("tmp2")) for p in ("P7", "P8")],
             If(cmp("tmp2", ">", 0), [put("amt", "tmp2 * (4 + night)"), harm("amt")])],
             comment="The Ghost builds inside the add-on's ground, as an SCV does, and mines up against a node, where the Zerg that bite can hardly reach it: each that is at it and on the ground hits it anyway."),
        trig("They come for the worker", [STARTED, ALIVE, cmp("t % 12", "==", 8), Any(cmp("rk", "!=", 99), ucmp("hero", "order", "==", 33))],
             [foes(p, [ucmp(THE, "order", "!=", 0), cmp("uT", "!=", DRONE), cmp("uT", "!=", GUARD), unear(THE, "hx", "hy", 300), Any(ucmp(THE, "order", "!=", 10), off("hx", "hy", 64, up(THE, "posX"), up(THE, "posY")))], act("unitorderunit", unit=THE, order=10, target="hero")) for p in ("P7", "P8")],
             comment="A Ghost at work (it mines or builds) does not shoot, and the Zerg that walk by take no note of a unit that does not shoot at them: those near go for it, as they go for an SCV at work. At the node or in the add-on a biter can hardly reach it and turns to something else: it is sent back (Hit at the work does the biting)."),
        trig("Building sparks", [cmp("t % 12", "==", 5), cmp("rk", "==", 99)], [put("bk", 0),
             If(ucmp("hero", "order", "==", 33), [Each(a[1], "P1", If([ucmp(THE, "statusFlags.Completed", "==", 0), unear(THE, "hx", "hy", 140)], [put("bk", 1), put("bx", up(THE, "posX")), put("by", up(THE, "posY"))])) for a in ADDONS]),
             If(Any(cmp("bk", "==", 1), cmp("bWas", "==", 1)), act("removeall", unit=SPARKLER, player="P6")),
             If(cmp("bk", "==", 1), [rnd("roll", 0, 48), rnd("tmp", 0, 32), goto(L_STEP, "bx - 24 + roll", "by - 20 + tmp"), act("createunit", n=1, unit=SPARKLER, where=L_STEP, player="P6")]), put("bWas", "bk")],
             comment="While the Ghost builds an add-on, the sparks of an SCV's cut move about on it, as on a node it mines."),
        trig("An empty node", cmp("offT", ">", 0), dec("offT"), If(cmp("offT", "==", 0), [run("Take the node away"), put("j", 99), put("tmp2", MINE_REACH),
             For(0, n_rock - 1, If([cmp("rA[counter]", ">", 0), near("rX[counter]", "rY[counter]", "tmp2")], [put("j", "counter"), put("tmp2", val("max", a=val("diff", a="rX[j]", b="hx"), b=val("diff", a="rY[j]", b="hy")))])),
             If([cmp("j", "!=", 99), ALIVE, cmp("calm", ">", 48), Any(cmp("still", ">", 3), ucmp("hero", "order", "!=", 6))], [put("clN", "j"), put("clX", "rX[j]"), put("clY", "rY[j] + 18"), act("unitorderxy", unit="hero", order=WALK, x="clX", y="clY")])]),
             comment="The hero first lets go of it, then walks to the nearest one, and the work goes on there. A walk, not the game's order to mine: see A click on a picture."),
        trig("Name of a node", [STARTED, cmp("t % 4", "==", 1)], put("k", 99), B("act.foreachselected", lists=[[If(ucmp(THE, "unitType", "==", NODE), [put("i", up(THE, "unknown0x106")), put("k", "rK[i]")])]], player="P1"),
             If([cmp("k", "!=", 99), cmp("k", "!=", "selN")], [put("selN", "k"), choose("k", [(k, act("unitname", unit=NODE, text="%s (%s)" % (r["name"], r["rich"]), lang="any")) for k, r in enumerate(ROCKS)])])),
        trig("Stun mines", [STARTED], Each(MINE, "P6", [
             # It goes off as soon as it has a target and comes up, before the game sends it running after it; or when its time is up. Its kill count counts the seconds.
             If([ucmp(THE, "order", "==", 20), ucmp(THE, "orderState", "==", 4), ucmp(THE, "rankIncrease", "!=", 77)], [setup(THE, "rankIncrease", 77), put("mx", up(THE, "posX")), put("my", up(THE, "posY")), act("unitkill", unit=THE), snd("small"), stun]),
             If(cmp("t % " + str(SEC), "==", 0), setup(THE, "killCount", 1, mod="Add")),
             If([ucmp(THE, "killCount", ">=", MINE_LIFE), ucmp(THE, "rankIncrease", "!=", 77)], [setup(THE, "rankIncrease", 77), put("mx", up(THE, "posX")), put("my", up(THE, "posY")), act("unitkill", unit=THE), snd("small"), stun]),
             # One that the game blew up all the same
             If([ucmp(THE, "order", "==", 0), ucmp(THE, "rankIncrease", "!=", 77)], [setup(THE, "rankIncrease", 77), put("mx", up(THE, "posX")), put("my", up(THE, "posY")), stun])]),
             If(cmp("stkT", ">", 0), [dec("stkT"), If([cmp("stkT", "==", 0), alive("strikeU")], act("unitorder", unit="strikeU", order=1))]),
             If([ALIVE, ucmp("hero", "maelstromTimer", ">", 1)], setup("hero", "maelstromTimer", 1)),
             If(cmp("t % 8", "==", 3), [put("stunN", 0), [foes(p, ucmp(THE, "maelstromTimer", ">", 0), inc("stunN")) for p in ("P7", "P8")]]),
             comment="A stun mine goes off where it is, once: when an enemy comes over it, or after MINE_LIFE seconds. The enemies there stop."),
        trig("Critters", [STARTED, cmp("t % 6", "==", 4)], put("hunt", 0), Each(CRITTER, "P12",
             If([ucmp(THE, "order", "!=", 0), unear(THE, "hx", "hy", 210), ALIVE], IfElse(ucmp(THE, "maelstromTimer", ">", 0), If(unear(THE, "hx", "hy", 64), [inc("hunt"), act("unitremove", unit=THE)]),
                [put("x", up(THE, "posX")), put("y", up(THE, "posY")), flee("x", "hx"), flee("y", "hy"), act("unitorderxy", unit=THE, order=6, x="x", y="y")]))),
             If(cmp("hunt", ">", 0), [inc("hunted", "hunt"), essence("(11 + 3 * night) * hunt"), give("(6 + 2 * night) * hunt"), heal("hero", "hMax / 5"), toast("\x07" + "A clean harvest: {es} essence, and you eat.", "eat1")]), comment="They flee. Stun one and touch it to harvest it."),
        trig("Critters shot", STARTED, put("hunt", 0), Each(CRITTER, "P12", If([ucmp(THE, "order", "==", 0), ucmp(THE, "rankIncrease", "!=", 77), ucmp(THE, "lastAttackingPlayer", "==", "P1")], setup(THE, "rankIncrease", 77), inc("hunt"))),
             If(cmp("hunt", ">", 0), [essence("(3 + night) * hunt"), toast("\x1eShot to pieces: {es} essence. Stun it (E) first for more.", "eat2")])),
        trig("Places wake", [STARTED, ALIVE, cmp("t % 4", "==", 0)], inc("poi"), If(cmp("poi", ">=", n_poi), put("poi", 0)), If([cmp("pState[poi]", "==", 0), near("pX[poi]", "pY[poi]", 720)], [lst("pState", "poi", 1), run("Guards", atX="pX[poi]", atY="pY[poi]")])),
        trig("Open a place", [ALIVE, cmp("t % 6", "==", 2)], put("i", 99), For(0, n_poi - 1, If([cmp("pState[counter]", "==", 1), near("pX[counter]", "pY[counter]", 100)], put("i", "counter"))),
            # A survivor sits in a cage: the place opens when the cage is broken, from as far as the hero shoots, and not before.
            For(0, n_poi - 1, If([cmp("pState[counter]", "==", 1), cmp("pKind[counter]", ">=", 11), near("pX[counter]", "pY[counter]", 420)], [goto(L_STEP, "pX[counter]", "pY[counter]", 112), If(cmp(val("countat", unit=CAGE, player="P7", where=L_STEP), "==", 0), put("i", "counter"))])),
            If(cmp("i", "!=", 99), [goto(L_STEP, "pX[i]", "pY[i]", 112), If(cmp(val("countat", unit=CAGE, player="P7", where=L_STEP), ">", 0), [put("i", 99), If(cmp("toastN", "==", 0), toast("\x1eBreak the cage to free them"))])]),
            If(cmp("i", "!=", 99), [goto(L_AREA, "pX[i]", "pY[i]", 600),
            IfElse(quiet, [lst("pState", "i", 2), inc("poiN"), put("x", "pX[i]"), put("y", "pY[i]"), put("k", "pKind[i]"), IfElse(cmp("k", "==", 1), [clear(CRATE), run("Loot")], choose("k", [(11 + k, free(k, c)) for k, c in enumerate(COMPANIONS)]))],
                   If(cmp("toastN", "==", 0), toast("\x1eThe guards are still here")))])),
        trig("The jungle stirs", [STARTED, cmp("t % 8", "==", 5)], put("tmp", "kills + hunted + poiN + nestsDown + gatesOn + sgN"), IfElse(cmp("tmp", "!=", "stirW"), [put("stirW", "tmp"), put("stirC", 0)], inc("stirC", 8)),
             If([IN_DAY, ALIVE, cmp("quest", ">=", LESSONS), cmp("stirC", ">=", STIR_AFTER * SEC)], [put("stirC", 0), put("near1", 0), rnd("roll", 0, 7),
                Repeat(4, If(cmp("near1", "==", 0), [inc("roll", 2), If(cmp("roll", ">", 7), dec("roll", 8)), choose("roll", [(k, [put("x", "hx %s %d" % ("+-"[dx < 0], abs(dx))), put("y", "hy %s %d" % ("+-"[dy < 0], abs(dy)))]) for k, (dx, dy) in enumerate(STIR_AT)]),
                    If([cmp("x", ">", 64), cmp("y", ">", 64), cmp("x", "<", SIZE - 64), cmp("y", "<", SIZE - 64)], [lay(CRITTER), If(alive("made"), put("near1", 1))])])),
                If(cmp("near1", "==", 1), [snd("grass2"), If(cmp("night", ">=", 2), pack(1, LING, "P7", AT_HERO))])]),
             comment="Pacing: a day never goes quiet for long. After STIR_AFTER seconds with no kill, find, hunt or sight, a critter rustles out of the brush nearby, and from day 2 a lone Zergling with it, for the hero."),
        trig("Cages stay", cmp("t % 8", "==", 3), [[goto(L_STEP, p["x"], p["y"], 400), goto(L_POINT, p["x"], p["y"]), act("moveunit", count=1, unit=CAGE, player="P7", from_=L_STEP, to=L_POINT)] for p in world["pois"] if p["kind"] >= 11],
             comment="A cage has no weapon, so the game makes it run when it is shot: it goes back to its place."),
        trig("Supply drop", [cmp("crateOn", "==", 1), ALIVE, near("crateX", "crateY", 60)], put("crateOn", 0), clear(CRATE, "crateX", "crateY"), run("Loot")),
        trig("Gates", [ALIVE, STARTED, cmp("t % 6", "==", 5)], put("j", 99), [If(near(x, y + 20, 100), put("j", i)) for i, (x, y) in enumerate(world["gates"])], If(cmp("j", "!=", "gateAt"), [put("gateAt", "j"), put("dirty", 1), If(cmp("menu", "==", 6), put("menu", 0))]),
             [If([cmp("gWake[%d]" % i, "==", 0), near(x, y, 720)], [lst("gWake", i, 1), run("Guards", atX=x, atY=y + 90)]) for i, (x, y) in enumerate(world["gates"]) if i]),
        trig("Use a gate", [press("R"), ALIVE, STARTED, cmp("gateAt", "!=", 99), cmp("menu", "==", 0)], put("btn", 0), IfElse(cmp("gOn[gateAt]", "==", 1), [put("menu", 6), put("dirty", 1), snd("click")], [goto(L_AREA, "gX[gateAt]", "gY[gateAt]", 640), IfElse(quiet,
            IfElse(has(50, 20), [take(50, 20), lst("gOn", "gateAt", 1), inc("gatesOn"), inc("points"), put("dirty", 1), toast("\x07The gate hums. It gives light, and a way home. One more draft.", "step")], toast("\x1eThe gate needs 50 minerals and 20 gas", "no")), toast("\x1eThe guards are still here", "no"))])),
        trig("Travel", [cmp("menu", "==", 6), ALIVE, cmp("btn", "!=", 0)], [If([press(str(i + 1)), cmp("gOn[%d]" % i, "==", 1)], travel(i, x, y)) for i, (x, y) in enumerate(world["gates"])]),
        trig("Companions", [ALIVE, cmp("t % 30", "==", 9)], [If(alive("comp%d" % k), If(Not(close("comp%d" % k, 170, "hero")), IfElse(Any(Not(close("comp%d" % k, 620, "hero")), cmp(c["dmg"], "==", 0)), act("unitorderat", unit="comp%d" % k, order=6, where=L_HERO), If(ucmp("comp%d" % k, "order", "!=", 10), act("unitorderat", unit="comp%d" % k, order=14, where=L_HERO))))) for k, c in enumerate(COMPANIONS)]),
    ])


def skill(world):
    """Shells to step out of, kills in a row, the orb, and what there is to come across by day."""
    cam = world["camp"]
    quiet = cond("bring", player="P8", cmp="Exactly", n=0, unit=230, where=L_AREA)
    here = lambda r: near("sgPX", "sgPY", r)
    flee = lambda o, h: [IfElse(cmp(o, ">=", h), inc(o, 200), If(cmp(o, ">", 260), dec(o, 200))), If(cmp(o, ">", SIZE - 60), put(o, SIZE - 60))]
    done = lambda *a: [give("20 + 10 * night", "8 + 4 * night"), a, inc("sgN"), run("End the sighting"), put("dirty", 1)]
    K = lambda k: cmp("sgK", "==", SIGHT[k])
    return folder("Skill", [
        trig("Near a den", [STARTED, cmp("t % 24", "==", 3)], put("den", 0), If([IN_DAY, ALIVE, cmp("night", ">=", 2)], [For(0, len(world["nests"]) - 1, If([cmp("nOn[counter]", "==", 1), near("nX[counter]", "nY[counter]", 430)], put("den", 1))),
             For(0, len(world["pois"]) - 1, If([cmp("pState[counter]", "==", 1), near("pX[counter]", "pY[counter]", 400)], put("den", 1))), If([cmp("taskS", "==", 1), cmp("task", "==", TASK["bounty"]), near("taskX", "taskY", 420)], put("den", 1))])),
        trig("Shells", [STARTED, ALIVE, cmp("over", "==", 0), Any(IN_NIGHT, cmp("den", "==", 1)), cmp("stasT", "==", 0)], If(cmp("shellT", ">", 0), dec("shellT")), If(cmp("shellT", "==", 0), [
             put("shellT", "300 - 12 * night"), If(cmp("bossK", "!=", 0), inc("shellT", 90)), If([cmp("night", "==", 1), cmp("hits + dodges", "<", 3)], toast("\x08" + "Dust stirs: a tentacle strikes there. Step away, and let the Zerg stand in it", "no")),
             mark("hx", "hy"),
             If(cmp("night", ">=", 3), [put("x", "hx * 25 - wx * 24"), put("y", "hy * 25 - wy * 24"), If(off("hx", "hy", 60, "x", "y"), mark("x", "y"))]),
             If(cmp("night", ">=", 6), [rnd("roll", 0, 3), put("x", "hx + 100"), put("y", "hy + 70"), If(cmp("roll % 2", "==", 1), put("x", "hx - 100")), If(cmp("roll", ">=", 2), put("y", "hy - 70")), mark("x", "y")])]),
             comment="At night, and near a nest or guards: one on the hero, from night 3 on one where the hero is going, and from night 6 on one more."),
        trig("Tentacles go back", cmp("tentT", ">", 0), dec("tentT"), If(cmp("tentT", "==", 0), Each(TENT, "P12", act("unitremove", unit=THE)))),
        trig("Shells fall", [], For(0, MARKS - 1, If(cmp("mT[counter]", ">", 0), [lst("mT", "counter", 1, "Subtract"), If(cmp("mT[counter]", "==", 0), [put("mk", "counter"), run("Blast")])]))),
        trig("Kills in a row", cmp("furyT", ">", 0), dec("furyT"), If(cmp("furyT", "==", 0), [put("fury", 0), put("furyL", 0)])),
        trig("The orb", cmp("orbT", ">", 0), dec("orbT"), IfElse([ALIVE, near("orbX", "orbY", "52 + 60 * %s" % aug("magnet"))], [
             run("Take the orb away"), inc("orbs"), put("driveT", "%d + %d * %s" % (8 * SEC, 6 * SEC, aug("engine"))), heal("hero", "hMax / 4 * (1 + %s / 3)" % aug("magnet")), toast("\x11" + "OVERDRIVE! Burn them all", "level"),
             Repeat(2, [find_spot("hx", "hy", 430, 700), If(cmp("near1", "==", 1), pack("6 + night / 2", BROOD, "P7", AT_HERO))])],
             If(cmp("orbT", "==", 0), run("Take the orb away"))), comment="Twice the fire rate and half as much damage again for 8 seconds, and a crowd to use it on."),
        trig("Sightings", [STARTED, ALIVE, cmp("over", "==", 0), cmp("night", ">=", 2)], IfElse(cmp("sgK", "==", 0), If([IN_DAY, cmp("phT", ">", 16 * SEC), Any(off(*cam, 420), cmp("phT", ">", DAY - 6 * SEC))], [If(cmp("sgC", ">", 0), dec("sgC")), If(cmp("sgC", "==", 0), run("A sighting"))]), [
             dec("sgT"), If(cmp("sgT", "==", 0), run("End the sighting")),
             If([K("beast"), cmp("t % 6", "==", 1)], [put("tmp2", 0), Each(BEAST, "P12", If(ucmp(THE, "order", "!=", 0), [put("sgPX", up(THE, "posX")), put("sgPY", up(THE, "posY")), IfElse(ucmp(THE, "maelstromTimer", ">", 0), If(unear(THE, "hx", "hy", 70), put("tmp2", 1)),
                 If(unear(THE, "hx", "hy", 230), [put("x", "sgPX"), put("y", "sgPY"), flee("x", "hx"), flee("y", "hy"), act("unitorderxy", unit=THE, order=6, x="x", y="y")]))])),
                 If(cmp("tmp2", "==", 1), done(inc("points"), heal("hero", "hMax / 2"), toast("\x17" + "A golden harvest! One upgrade (T)", "eat1")))]),
             If([K("wreck"), here(80), cmp("t % 6", "==", 3)], [goto(L_AREA, "sgPX", "sgPY", 560), IfElse(quiet, done(run("End the sighting"), run("Loot")), If(cmp("toastN", "==", 0), toast("\x1eThe guards are still here")))]),
             If(K("shrine"), IfElse(here(60), [inc("sgW"), If(cmp("sgW % 12", "==", 1), toast("\x08" + "It drinks. Stay for an upgrade, or step away")), If(cmp("sgW", "==", 2 * SEC), done(put("amt", "hpNow * 2 / 5"), harm("amt"), inc("points"), toast("\x11" + "Your blood for its gift: one upgrade (T)", "player_amplify")))], put("sgW", 0))),
             If([K("grave"), here(56)], done(essence("4 + 2 * night"), heal("hero", "hMax"), rnd("roll", 0, len(GRAVES) - 1), choose("roll", [(i, story("\x1f" + s, "talk")) for i, s in enumerate(GRAVES)]))),
             If(K("swarm"), If(cmp("orbT", "==", 0), done())),
             If(K("duel"), [If(alive("duel"), [put("sgPX", up("duel", "posX")), put("sgPY", up("duel", "posY"))]), If(Not(alive("duel")), done(give("10 + 5 * night", "10 + 4 * night")))]),
             If([K("wisp"), here(60)], [inc("sgI"), clear(GLOW, "sgPX", "sgPY"), essence("(2 + night / 2) * sgI"), put("amt", "6 * sgI"), give("amt"), snd("pop"),
                 IfElse(cmp("sgI", ">=", WISPS), done(give(None, "10 + 4 * night"), put("dashT", 6 * SEC), toast("\x17" + "All %d lights! Gas, and you run like the wind" % WISPS, "loot")), [put("sgT", 6 * SEC), run("Wisp"), act("text.set", var="sightT", text="\x17" + SIGHTS[SIGHT["wisp"]]["say"]), toast("\x17" + "Light {sgI} of %d. The next is {dirT}" % WISPS)])]),
             If([K("rain"), cmp("sgT", ">", 2 * SEC), cmp("sgT % 12", "==", 0)], [rnd("roll", 0, 240), put("x", "hx + roll"), rnd("roll", 0, 160), put("y", "hy + roll"), If([cmp("x", ">", 200), cmp("y", ">", 200)], [dec("x", 120), dec("y", 80)]), mark("x", "y"), put("sgI", "dodges")]),
             If([K("rain"), cmp("sgT", "==", 12)], done(give("30 + 10 * night"), toast("\x17" + "It is over. The craters glitter: minerals", "loot"))),
             ])),
    ])


def horde(world):
    cam = world["camp"]
    both = ("P7", "P8")
    downs = lambda p: foes(p, [ucmp(THE, "order", "==", 0), ucmp(THE, "rankIncrease", "!=", 77)], [setup(THE, "rankIncrease", 77), put("dType", "uT"), put("dX", up(THE, "posX")), put("dY", up(THE, "posY")), put("dBurn", 0), If(ucmp(THE, "killCount", ">", 0), put("dBurn", 1)), put("dBy", 0), If(ucmp(THE, "lastAttackingPlayer", "==", "P1"), put("dBy", 1)), If(ucmp(THE, "lastAttackingPlayer", "==", "P6"), put("dBy", 2)), run("Enemy down")])
    lurk = lambda p: Each(LURKER, p, IfElse(ucmp(THE, "statusFlags.Burrowed", "==", 0), If(Any(close(THE, 180, "hero"), close(THE, 190, "beacon")), act("unitorder", unit=THE, order=116)), If(Not(close(THE, 270, "hero"), ), If(Not(close(THE, 230, "beacon")), act("unitorder", unit=THE, order=118)))))
    count = put("foeN", val("countat", unit=230, player="P7", where=64))
    surge_from = lambda side: toast("\x08They mass in the %s. A surge comes in %d seconds!" % (side, SURGE_WARN), "boss")
    free = [ucmp(THE, "order", "!=", 0), ucmp(THE, "order", "!=", 10), ucmp(THE, "statusFlags.Burrowed", "==", 0), ucmp(THE, "maelstromTimer", "==", 0)]
    trait = lambda u: heal(THE, "4 * hpM / 100") if u["trait"] == 3 else setup(THE, "topSpeed", 2400) if u["of"] == MUTA else setup(THE, "stimTimer", 8)
    return folder("Horde", [
        trig("Deaths", [], downs("P7"), downs("P8"), comment="A unit is in the order Die for a moment when it dies. rankIncrease 77 marks one that is counted."),
        trig("The horde comes", [IN_NIGHT, cmp("over", "==", 0)], If(cmp("spawnT", ">", 0), dec("spawnT")), If(cmp("spawnT", "==", 0), [put("spawnT", "(152 - 7 * night) * 100 / (85 + 5 * nestN)"), If(cmp("event", "==", 6), put("spawnT", "spawnT * 3 / 2")), count, If(cmp("foeN", "<", "22 + 4 * night"), [
            rnd("roll", 1, 100), If(cmp("omOn[%d]" % OMEN["hunt"], "==", 1), put("roll", 100)), IfElse(Any(cmp("roll", "<=", 55), Not(ALIVE)), [put("spG", AT_BEACON), find_spot(*cam, 800, 1400)], [put("spG", AT_HERO), find_spot("hx", "hy", 480, 1000)]),
            If(cmp("near1", "==", 1), [put("tmp", "2 + night / 2"), If(cmp("night", "==", 1), inc("tmp")), pick("tmp"), If(cmp("omOn[%d]" % OMEN["swarm"], "==", 1), put("spN", "spN * 2")),
                If([cmp("omOn[%d]" % OMEN["below"], "==", 1), cmp("spG", "==", AT_BEACON)], [rnd("roll", 0, 7), choose("roll", [(i, [put("x", cam[0] + dx), put("y", cam[1] + dy)]) for i, (dx, dy) in enumerate(BELOW_AT)]), fx("cloud", "x", "y"), fx("gore", "x", "y"), snd("rise")]),
                pack("spN", "spU", "P7", "spG"), rnd("roll", 1, 100), If([cmp("roll", "<=", "3 * night"), cmp("night", ">=", 2)], elite("P7", "spG")), rnd("roll", 1, 100), If([cmp("night", ">=", 3), cmp("roll", "<=", "8 + night")], [find_spot(*cam, 1000, 1600), If(cmp("near1", "==", 1), pack(1, LORD, "P7", AT_BEACON))])])])]),
            comment="More nests make the packs come faster."),
        trig("No quiet night", [IN_NIGHT, cmp("over", "==", 0), ALIVE, cmp("bossK", "==", 0)], inc("quietT"), If(cmp("t % 12", "==", 5), foes("P7", [ucmp(THE, "order", "!=", 0), unear(THE, "hx", "hy", 420)], put("quietT", 0))),
             If(cmp("quietT", ">=", QUIET * SEC), [put("quietT", 0), find_spot("hx", "hy", 440, 800), If(cmp("near1", "==", 1), wave("2 + night / 3", "P7", AT_HERO))]),
             comment="A pack goes for a hero who has seen no enemy for a while."),
        trig("The surge", [IN_NIGHT, cmp("over", "==", 0), cmp("surgeT", ">", 0)], dec("surgeT"),
             If(cmp("surgeT", "==", SURGE_WARN * SEC), [find_spot(*cam, 900, 1300), IfElse(cmp("near1", "==", 1), [
                 put("sgX", "x"), put("sgY", "y"), ping("sgX", "sgY"), IfElse(cmp(val("diff", a="x", b=cam[0]), ">", val("diff", a="y", b=cam[1])),
                     IfElse(cmp("x", ">", cam[0]), surge_from("EAST"), surge_from("WEST")), IfElse(cmp("y", ">", cam[1]), surge_from("SOUTH"), surge_from("NORTH")))], put("surgeT", 0))]),
             If([cmp("surgeT", "==", 0), cmp("sgX", ">", 0)], [put("x", "sgX"), put("y", "sgY"), put("sgX", 0),
                 pack("2 + night / 2", DRONE, "P7", AT_BEACON), Repeat(2, wave("3 + night / 2", "P7", AT_BEACON)), If(cmp("night", ">=", 2), pack("1 + night / 3", GUARD, "P7", AT_BEACON)), If(cmp("night", ">=", 3), elite("P7", AT_BEACON)), snd("growl3")]),
             comment="In the middle of a night without a boss: a warning that names the side, then a big pack from there that goes for the Beacon. From night 2 on, its guardians shell the Beacon from outside the light."),
        trig("They follow you home", [STARTED, IN_DAY, ALIVE, cmp("night", ">=", 2), Any(cmp("phT", "==", 19 * SEC), cmp("phT", "==", 8 * SEC))], find_spot("hx", "hy", 430, 700), If(cmp("near1", "==", 1), [
             wave("3 + night / 2", "P7", AT_HERO), snd("growl1"), If(cmp("phT", ">", 10 * SEC), toast("\x11" + "The light is going, and something follows you", "night"))]), comment="The way home is not a walk."),
        trig("Stragglers", [STARTED, IN_DAY, ALIVE, cmp("night", ">=", 2), cmp("phT", "==", DAY - SEC)], find_spot("hx", "hy", 430, 620), If(cmp("near1", "==", 1), [
             wave("2 + night / 3", "P7", AT_HERO)]), comment="A last pack of the night, so the day starts with a fight."),
        trig("Quiet", [STARTED, ALIVE, Any(IN_DAY, cmp("phase", "==", 3)), cmp("t % 12", "==", 7)], inc("quiet", 12), [foes(p, unear(THE, "hx", "hy", 420), put("quiet", 0)) for p in ("P7", "P8")], comment="How long no enemy was near by day. The next pack comes sooner for it."),
        # 3 s of quiet and one pack each 14 s at most: time for sights, critters and rocks between fights. 5 s and 16 s left experts too weak for the last night.
        trig("Roamers", [STARTED, IN_DAY, ALIVE, off(*cam, 340)], If([cmp("quiet", ">", 3 * SEC), cmp("roamT", ">", 1)], put("roamT", 1)), If(cmp("roamT", ">", 0), dec("roamT")), If(cmp("roamT", "==", 0), [put("roamT", "(14 - night / 3) * %d" % SEC), put("tmp", "5 + night"), If(cmp("quiet", ">", 3 * SEC), inc("tmp", 14)), put("quiet", 0), count, If(cmp("foeN", "<", "tmp"), [
            # Ahead of a hero who walks, else the pack runs after them for a long time.
            find_spot("hx * 121 - wx * 120", "hy * 121 - wy * 120", 0, 380), If(cmp("near1", "==", 0), [find_spot("hx", "hy", 430, 660)]),
            If(cmp("near1", "==", 1), wave("1 + (night + 1) / 3", "P7", AT_HERO))])])),
        trig("They go on", [STARTED, cmp("t % 48", "==", 11)], foes("P7", free, [put("j", 0), put("tmp", 260), If([IN_DAY, off(*cam, 200)], put("tmp", 1000)), If([ALIVE, unear(THE, "hx", "hy", "tmp"), cmp("uT", "!=", DRONE), cmp("uT", "!=", GUARD)], put("j", 1)),
             IfElse(cmp("j", "==", 1), act("unitorderat", unit=THE, order=14, where=L_HERO), If(IN_NIGHT, act("unitorderat", unit=THE, order=14, where=L_BEACON)))])),
        trig("Lurkers dig", [cmp("t % 24", "==", 17), ALIVE, cmp("beaconUp", "==", 1)], lurk("P7"), lurk("P8")),
        trig("Queens", [cmp("t % 90", "==", 31), ALIVE], [Each(QUEEN, p, If([ucmp(THE, "order", "!=", 0), unear(THE, "hx", "hy", 330)], [setup("hero", "ensnareTimer", 10), act("unitlocation", where=L_SPAWN, unit=THE), act("createunit", n=2, unit=BROOD, where=L_SPAWN, player="P7")])) for p in both]),
        trig("Nests", [cmp("t % 120", "==", 47), ALIVE, STARTED], put("j", 0), Each(NEST["u"], "P8", If([ucmp(THE, "order", "!=", 0), unear(THE, "hx", "hy", 480)], [put("j", 1), put("x", up(THE, "posX")), put("y", up(THE, "posY")), inc("y", 44)])), If(cmp("j", "==", 1), pack("2 + night / 4", BROOD, "P7", AT_HERO))),
        trig("Elite traits", cmp("t % 24", "==", 5), [[Each(u["u"], p, trait(u)) for p in both] for u in ELITES if u["trait"] in (1, 3)]),
        trig("An elite jumps", [ALIVE, STARTED], If(cmp("leapT", ">", 0), dec("leapT")),
             If([cmp("leapT", "==", 0), cmp("t % 6", "==", 3)], [[Each(u, p, If([cmp("leapT", "==", 0), ucmp(THE, "order", "!=", 0), ucmp(THE, "maelstromTimer", "==", 0), unear(THE, "hx", "hy", 340), off("hx", "hy", 130, up(THE, "posX"), up(THE, "posY"))],
                 [act("setunitvar", unit=THE, var="leapU"), put("leapT", 8 * SEC), put("leapW", 24), put("leapX", "hx"), put("leapY", "hy")])) for u in LEAPERS for p in both], If(cmp("leapW", "==", 24), toast("\x08It crouches to jump. Move!", "elite"))]),
             If(cmp("leapW", ">", 0), [dec("leapW"), If([cmp("leapW", "==", 0), alive("leapU")], If(ucmp("leapU", "maelstromTimer", "==", 0), [
                 act("unitlocation", where=L_POINT, unit="leapU"), goto(L_STEP, "leapX", "leapY"), put("tmpU", up("leapU", "unitType")), [act("moveunit", count=1, unit="tmpU", player=p, from_=L_POINT, to=L_STEP) for p in both], snd("small"),
                 If(near("leapX", "leapY", 80), [put("amt", "hMax / 4 + 2 * night"), harm("amt"), put("bleedT", 5 * SEC), setup("hero", "ensnareTimer", 12), toast("\x08It opens you up. You bleed: Heal (Z) stops it.", "player_hurt_01")])]))]),
             comment="One second of warning, then it lands where the hero was: it hurts, slows and makes the hero bleed. Stun (E) stops it."),
        trig("They growl", [ALIVE, cmp("growlT", "==", 0), cmp("t % 12", "==", 1), STARTED], act("unitlocation", where=L_NEAR, unit="hero"), act("dilateloc", where=L_NEAR, x=300, y=240), put("tmp", val("countat", unit=230, player="P7", where=L_NEAR)), If(cmp("tmp", ">", 0), [put("growlT", 11 * SEC), put("tmpU", 0),
             # The strongest one that is near speaks: the later ones in the list win.
             [If(Any(*[cmp(val("countat", unit=u, player=p, where=L_NEAR), ">", 0) for p in both]), put("tmpU", u)) for u in list(VOICES)],
             rnd("roll", 0, 4), [If(cmp("tmpU", "==", u), [If(cmp("roll %% %d" % len(v), "==", n), act("playsound", sound=GAME + w, to="P1")) for n, w in enumerate(v)]) for u, v in VOICES.items()]]),
             comment="A warning when they come near, in the voice of the strongest one of them, from units.dat. At most one in 11 seconds."),
        trig("Companions shake it off", [STARTED], [If(alive("comp%d" % i), [If(ucmp("comp%d" % i, f, ">", 1), setup("comp%d" % i, f, 1)) for f in ("stasisTimer", "lockdownTimer", "maelstromTimer", "ensnareTimer", "plagueTimer", "irradiateTimer")]) for i in range(len(COMPANIONS))],
             comment="Stun, stasis and the like end at once for the survivors who walk with the hero. 1, not 0: the game ends the effect when the time runs out, and 0 would keep it."),
    ])


def bosses(world):
    fights = [cmp("bossK", "!=", 0), BALIVE]
    weapon = lambda k: [put("tmpU", "kU[bossK]"), act("prop.unittype", type="tmpU", prop="groundWeapon", mod="SetTo", value=k)]
    return folder("Bosses", [
        trig("Boss hit points", fights, put("bossHp", up("boss", "hp")), put("bossX", up("boss", "posX")), put("bossY", up("boss", "posY"))),
        trig("The boss is dead", [cmp("bossK", "!=", 0), Not(BALIVE)], inc("bossKills"), points(SCORE_BOSS), inc("points", 2), inc("legN"), put("pickN", 0), put("dirty", 1), give("60 + 10 * night", 40), story("\x11It is down. A LEGEND, an upgrade, and silence for a moment.", "level"), put("bossK", 0)),
        trig("Boss changes its weapon", fights, If(cmp("bL", ">", 0), [dec("bL"), If(cmp("bL", "==", 0), weapon("kW[bossK]"))]), inc("bT1"), If([cmp("bossHp", "<", "bossMax / 2"), cmp("t % 2", "==", 0)], inc("bT1")),
             If([cmp("bT1", ">=", "kSpCd[bossK]"), Any(close("boss", 340, "hero"), close("boss", 300, "beacon"))], [put("bT1", 0), put("bL", "kSpLen[bossK]"), weapon("kSp[bossK]"), setup("boss", "groundWeaponCooldown", 0), If(cmp("kDive[bossK]", "==", 1), act("unitorderat", unit="boss", order=14, where=L_HERO)), snd("boom")]),
             comment="Now and then the boss has its second weapon for a moment: shots that fly to where the target was, or a storm."),
        trig("Boss calls", fights, inc("bT2"), If(cmp("bT2", ">=", "kAddCd[bossK]"), [put("bT2", 0), put("foeN", val("countat", unit=230, player="P7", where=64)), If(cmp("foeN", "<", 40), [put("spU", "kAddU[bossK]"), pack("kAddN[bossK]", "spU", "P7", AT_HERO, "bossX", "bossY")])])),
        trig("Boss dash", [fights, ALIVE, cmp("kDash[bossK]", "==", 1)], inc("bT3"),
             If(cmp("bT3", "==", 300 - SHELL_T), IfElse(close("boss", 150, "hero"), put("bT3", 0), [put("dashX", "hx"), put("dashY", "hy"), mark("dashX", "dashY")])),
             If(cmp("bT3", ">=", 300), [put("bT3", 0), act("unitlocation", where=L_POINT, unit="boss"), put("tmpU", "kU[bossK]"), goto(L_STEP, "dashX", "dashY"), fx("star", "bossX", "bossY"), act("moveunit", count=1, unit="tmpU", player="P8", from_=L_POINT, to=L_STEP), fx("star", "dashX", "dashY"), snd("lance")]),
             comment="The ground stirs where it will stand, then it is there."),
        trig("No spells", fights, If(ucmp("boss", "energy", ">", 0), setup("boss", "energy", 0)), comment="The Queen and the Veil have energy, and the game's AI would make them cast."),
        trig("Boss dives", [fights, cmp("bL", "==", 0), cmp("kDive[bossK]", "==", 1), cmp("t % 18", "==", 7)], IfElse([ALIVE, near(*world["camp"], 760)],
             IfElse(close("boss", 170, "hero"), act("unitorderat", unit="boss", order=14, where=L_HERO), act("unitorderat", unit="boss", order=6, where=L_HERO)),
             IfElse(close("boss", 170, "beacon"), act("unitorderat", unit="boss", order=14, where=L_BEACON), act("unitorderat", unit="boss", order=6, where=L_BEACON))),
             comment="She does not stop at the first turret: she flies to the hero, or to the Beacon when the hero is away."),
        trig("Boss hunts", [fights, cmp("bL", "==", 0), cmp("kDive[bossK]", "==", 0), cmp("t % 36", "==", 7)], IfElse([ALIVE, Any(cmp("kHunts[bossK]", "==", 1), close("boss", 420, "hero"))], act("unitorderat", unit="boss", order=14, where=L_HERO), act("unitorderat", unit="boss", order=14, where=L_BEACON))),
    ])


LESSON_FIGHT = 3
# The first day teaches one thing at a time, and each step opens the next button: see OPEN_B, OPEN_ALL and OPEN_V. Its sunset waits for the player.
# say: how it is done, with the keys: news, when the goal comes and every 40 seconds after that. done: when the goal is reached. num and label: the corner, "22 of 60 minerals"
# (LABEL_MOST letters). gives: minerals, gas. new: what opens with it. other: another line when a condition is true.
LEARN_M, LEARN_K = 60, 8
QUESTS = [
    dict(say="Right-click a tree, a bush or a rock to mine it", done=cmp("mined", ">=", LEARN_M), num="mined", label="of %d minerals" % LEARN_M, gives=(0, 0)),
    dict(say="Make gas: build a Refinery (D), then select it and convert (R)", done=cmp("processed", ">", 0), num="processed", label="of 1 load of gas", gives=(0, 0)),
    dict(say="Build a Comsat Station: press D, click it, and place it", done=cmp(ADDON_VAR["scanner"], "==", 1), num="0", label="of 1 Comsat built", gives=(0, 0),
         other=[(Not(cmp(val("resources", player="P1", res="Ore"), ">=", ADDONS[0][3])), "A Comsat costs %d minerals and %d gas. Mine some more" % ADDONS[0][3:5]), (Not(cmp(val("resources", player="P1", res="Gas"), ">=", ADDONS[0][4])), "Your Refinery makes gas (R). A Comsat needs %d" % ADDONS[0][4])]),
    dict(say="Zerg! Defend the Beacon", done=cmp("kills - questK", ">=", LEARN_K), num="kills - questK", label="of %d Zerg killed" % LEARN_K, gives=(40, 15), new="New: Upgrades (T)"),
    dict(say="Kills give essence, and essence gives upgrades. Press T and keep 1 of 3", done=cmp("points", "==", 0), num="0", label="of 1 upgrade taken", gives=(0, 0), new="New: Craft (C)"),
    dict(say="Make your weapon stronger: press C, then click Tune", done=cmp("crafted", ">=", 1), num="0", label="of 1 weapon tuned", gives=(25, 0)),
    dict(say="Night comes. Mine and build until then, and stay in the light at the Beacon", done=cmp("night", ">=", 2), num="phT / 16", label="sec. to night", gives=(20, 10),
         other=[(IN_NIGHT, "Night 1. Keep the Beacon alive until dawn")]),
]
# What goes before the quest, the last one that is true: when, color, number, label, and a sentence with the keys that the news tells once, when this becomes the goal (None: other news says it).
GOALS = [
    ([cmp("quest", ">=", len(QUESTS)), cmp("phase", "==", 0)], "\x04", "nestN", "Zerg nests left", "Done for today: mine, upgrade and burn nests before it gets dark"),
    *[([cmp("night", ">=", 2), cmp("phase", "==", 0), cmp("taskS", "==", 1), cmp("task", "==", i)], "\x17", "taskM" if t.get("far") else "taskN", t["label"], t["say"]) for i, t in enumerate(TASKS) if t],
    ([cmp("night", ">=", 2), cmp("phase", "==", 1)], "\x11", "phT / 16", "sec. to night", None),
    ([cmp("phase", "==", 2)], "\x08", "phT / 16", "sec. to dawn", None),
    ([cmp("phase", "==", 3)], "\x1f", "score[0]", "points", None),
    ([cmp("points", ">", 0), cmp("phase", "==", 0), cmp("night", ">=", 2)], "\x07", "points", "upgrades to pick", None),
    ([cmp("pathN", "==", 1), cmp("phase", "==", 0)], "\x11", "1", "path to choose", "Choose your path: press T. Point at a button to read about it"),
    ([cmp("bossK", "!=", 0), BALIVE], "\x08", "bossHp * 100 / bossMax", "% boss left", None),
    ([cmp("beaconHp * 3", "<", "beaconMax"), cmp("phase", "!=", 2)], "\x08", "beaconHp * 100 / beaconMax", "% Beacon left", "The Beacon is failing. Go there and press F to repair it"),
]
# The middle of the screen, above the console: only what happens right now and wants an answer. The last one that is true; {goalM} is the number. Else it is empty.
MOMENTS = [
    ([cmp("sgK", "!=", 0)], "\x17", "sgT / 24", "{sightT} ({goalM})"),
    ([cmp("dark", "==", 1), cmp("dread", ">", 250)], "\x08", "dread / 10", "The dark fills you: {goalM} of 100. Get to a light"),
    ([cmp("alarmT", ">", 0)], "\x08", "beaconHp * 100 / beaconMax", "The Beacon is under attack: {goalM}% left. Go back"),
    ([cmp("deadT", ">", 0)], "\x08", "8 - deadT / 24", "You are down. Back at the Beacon in {goalM}"),
]


def corner_labels():
    """Every label with its color, for the triggers and the tests."""
    return [("\x17", q["label"]) for q in QUESTS] + [(a[1], a[3]) for a in GOALS]


def goal_lines():
    """The sentences for the goals, and those in the middle of the screen."""
    return [q["say"] for q in QUESTS] + [t for q in QUESTS for c, t in q.get("other", [])] + [a[4] for a in GOALS if a[4]] + [m[3] for m in MOMENTS]


def screen(world):
    cam = world["camp"]
    shown = [STARTED, cmp("over", "==", 0)]
    rock = min(world["rocks"], key=lambda r: abs(r["x"] - cam[0]) + abs(r["y"] - cam[1]))
    pings = {0: ping(rock["x"], rock["y"]), 1: ping(cam[0] + 190, cam[1] + 40)}
    phases = ("\x07" + "Day {night}\x04{ofS}", "\x11Sunset {night}\x04{ofS}", "\x08Night {night}\x04{ofS}", "\x1f" + "Dawn")
    return folder("Screen", [
        trig("Status lines", [shown, cmp("t % 8", "==", 0)], IfElse(cmp("night", ">", NIGHTS), act("text.set", var="ofS", text=""), act("text.set", var="ofS", text="/%d" % NIGHTS)), [If(cmp("phase", "==", i), act("text.set", var="hud1", text=s)) for i, s in enumerate(phases)],
             IfElse([cmp("bossK", "!=", 0), BALIVE], [put("seg", "bossHp * 8 / bossMax"), act("text.add", var="hud1", text="  \x06{bossT} "), bar(8, "\x08", "\x1e", "hud1")],
                    [put("seg", "beaconHp * 8 / beaconMax"), act("text.add", var="hud1", text="  \x04" + "Beacon "), bar(8, "\x07", "\x1e", "hud1")]),
             act("text.add", var="hud1", text="\x14"),
             act("text.set", var="hud2", text=""),
             IfElse(cmp("bleedT", ">", 0), act("text.add", var="hud2", text="\x08" + "Bleeding"),
                    IfElse(cmp("dread", ">=", 1000), act("text.add", var="hud2", text="\x08" + "The dark has you"),
                           IfElse(cmp("dread", ">", 0), [put("seg", "dread / 167"), act("text.add", var="hud2", text="\x15" + "Dark "), bar(6, "\x15", "\x1e", "hud2")],
                                  If(cmp("quest", ">", LESSON_FIGHT), [put("seg", "bank * 6 / need"), act("text.add", var="hud2", text="\x1f" + "Essence "), bar(6, "\x1f", "\x1e", "hud2")])))),
             IfElse(cmp("points", ">", 0), act("text.add", var="hud2", text=" \x07" + "Drafts {points}"),
                    If(cmp("quest", ">", LESSON_FIGHT), [put("seg", "wrath * 6 / (%s)" % WRATH_NEED), IfElse(cmp("seg", ">=", 6), act("text.add", var="hud2", text=" \x11WRATH"), [act("text.add", var="hud2", text=" \x11" + "Wrath "), bar(6, "\x11", "\x1e", "hud2")])])),
             act("text.add", var="hud2", text="\x14"),
             act("text.set", var="statS", text=PLAIN + "Status\n" + "\n".join(r[1:].replace("   ", "\n") for r in ("\x04Day {night}   Beacon {beaconHp} of {beaconMax}   Nests left {nestN}", "\x04Kills {kills}   Drafts {drafts}   Essence {bank} of {need}   Wrath {wrath} of {%s}" % WRATH_NEED, "\x04Survivors {rescued} of %d   Gates {gatesOn} of 5   Nests burned {nestsDown}" % len(COMPANIONS), "\x04{deedT}")) + "\n{omenT}"),
             act("settbl", string=TIPS["status"], text="{statS}", lang="any"),
             IfElse(cmp("statT", ">", 0), [line(0, "\x04Day {night}   Beacon {beaconHp} of {beaconMax}   Nests left {nestN}"), line(1, "\x04Kills {kills}   Drafts {drafts}   Essence {bank} of {need}   Wrath {wrath} of {%s}" % WRATH_NEED), line(2, "\x04{deedT}"), line(3, "\x04Survivors {rescued} of %d   Gates {gatesOn} of 5   Nests burned {nestsDown}" % len(COMPANIONS)), line(4, "{omenT}")], If(cmp("statWas", ">", 0), [line(i, "") for i in range(5)])), put("statWas", "statT"),
             act("settbl", string=STAT_DETECTOR, text="{hud1}", lang="any"), act("settbl", string=STAT_KILLS, text="{hud2}", lang="any"),
             comment="The status of the hero, in the two lines of the selected hero under its name, which the game keeps for Detector and Kills: the message area stays free. The line has room for about 28 letters: a warning takes the place of the essence. The invisible color at the end hides the number of kills."),
        trig("Quests", [shown, cmp("t % 8", "==", 6)], If([cmp("night", ">=", 2), cmp("quest", "<=", LESSONS)], put("quest", LESSONS + 1), put("questN", 0), put("questT", 0), put("dirty", 1)),
             put("tmp2", 0),
             # A goal stays for three seconds, also when it is done already: else a few of them go by unread.
             [If([cmp("quest", "==", i), cmp("questN", ">=", 9), q["done"]], [put("tmp2", i + 1), give(*[n or None for n in q["gives"]]), snd("loot"), toast("\x07" + ("Done. " + q["new"] if q.get("new") else "Done.") + "".join("  +%d %s" % (n, w) for n, w in zip(q["gives"], ("minerals", "gas")) if n)),
                 If([cmp("quest", "==", LESSON_FIGHT), cmp("points", "==", 0)], inc("points")), put("dirty", 1)]) for i, q in enumerate(QUESTS)],
             If(cmp("tmp2", ">", "quest"), [put("quest", "tmp2"), put("questN", 0), put("questT", 0), put("questK", "kills"), If([cmp("quest", "==", LESSONS), cmp("phT", ">", 40 * SEC)], put("phT", 40 * SEC))]),
             If([cmp("quest", "==", LESSON_FIGHT), cmp("questN", "==", 2)], run("The first attack")),
             If([cmp("quest", "==", LESSON_FIGHT), cmp("questN % 75", "==", 74)], run("The first attack")),
             IfElse(cmp("quest", "<", len(QUESTS)), [inc("questN"), If(cmp("questT", "==", 0), choose("quest", list(pings.items()))), inc("questT"), If(cmp("questT", ">=", 120), put("questT", 0))], If(cmp("statT", "==", 0), line(2, "")))),
        trig("The goal of the day", [shown, cmp("t % 24", "==", 21), cmp("taskS", "==", 1), cmp("night", ">=", 2)],
             IfElse([cmp("phase", ">=", 2), cmp("task", ">=", TASK["hunt"]), cmp("task", "!=", TASK["bounty"])], put("taskS", 3), [
                 run("Say where", atX="taskX", atY="taskY"), act("text.set", var="leadT", text="{dirT}"), put("taskM", val("max", a=val("diff", a="taskX", b="hx"), b=val("diff", a="taskY", b="hy"))), put("taskM", "taskM / 8"), put("tmp2", 0),
                 run("Count the goal of the day"), put("taskN", "taskC - taskB"), put("tmp", 0), [If([cmp("task", "==", i), cmp("taskN", ">=", t["n"])], put("tmp", 1)) for i, t in enumerate(TASKS) if t and t["key"] not in ("bounty", "convoy")],
                 If([cmp("task", "==", TASK["bounty"]), Not(alive("leader"))], put("tmp", 1)),
                 If(cmp("task", "==", TASK["convoy"]), [put("taskN", val("unitcount", unit=DRONE, player="P7")), If([cmp("taskX", "==", 0), cmp("phT", "<", DAY - 20 * SEC), cmp("phase", "==", 0)], [run("The drones come"), put("taskN", "4 + night / 2"), put("tmp2", 1)]), If([cmp("taskX", "!=", 0), cmp("tmp2", "==", 0), cmp("taskN", "==", 0)], put("tmp", 1)), put("tmp2", 0)]),
                 If([cmp("task", "==", TASK["hunt"]), cmp("taskP", "==", 0)], [put("tmpU", 99999), Each(CRITTER, "P12", If(ucmp(THE, "order", "!=", 0), [put("tmp2", val("diff", a=up(THE, "posX"), b="hx")), inc("tmp2", val("diff", a=up(THE, "posY"), b="hy")), If(cmp("tmp2", "<", "tmpU"), [put("tmpU", "tmp2"), put("taskX", up(THE, "posX")), put("taskY", up(THE, "posY"))])])), put("tmp2", 0)]),
                 If([cmp("taskX", "!=", 0), cmp("taskP", "==", 0)], [ping("taskX", "taskY"), put("taskP", 12)]), If(cmp("taskP", ">", 0), dec("taskP")),
                 If(cmp("tmp", "==", 1), [put("taskS", 2), give("20 + 8 * night", "10 + 3 * night"), points("10 * night"), snd("loot"), put("dirty", 1), IfElse(Any(*[cmp("task", "==", i) for i, t in enumerate(TASKS) if t and t.get("draft")]), [inc("points"), toast("\x07The goal of the day is done: minerals, gas and an upgrade (T)")], toast("\x07The goal of the day is done: minerals and gas"))])])),
        trig("Prompts", [shown, cmp("t % 8", "==", 2)], IfElse(cmp("menu", "==", 1), [line(4, "{o1}"), line(5, "{o2}"), line(6, "{o3}"), line(7, "\x1e" + "Three others: 8 gas. Back: later"), put("shown", 1)], IfElse(cmp("menu", "==", 11), [put("shown", 1),
             [line(4 + r, "      ".join("\x17%d\x04 %s: \x1e%s" % (i, PATHS[i]["name"], PATHS[i]["short"]) for i in range(1 + 2 * r, 3 + 2 * r))) for r in range(4)]], [If(cmp("shown", "==", 1), [[line(i, "") for i in (4, 5, 6)], put("shown", 0)]),
             IfElse(cmp("gateAt", "!=", 99), IfElse(cmp("gOn[gateAt]", "==", 1), line(7, "\x04" + "A warp gate. \x17" + "R\x04: travel"), line(7, "\x04" + "A dead warp gate. \x17" + "R\x04: wake it for 50 minerals and 20 gas")), IfElse(cmp("rk", "!=", 99), line(7, ""), IfElse([ALIVE, cond("memory", addr=0x6284B8, cmp="Exactly", n=0)], line(7, "\x1e" + "Click your Ghost to see its command card"), line(7, ""))))]))),
        trig("News", [shown], [If(cmp(n, ">", 0), dec(n)) for n in ("toastN", "storyN", "nw0T", "nw1T", "nw2T")],
             If([cmp("t % 8", "==", 3)], [IfElse(cmp("nw%dT" % i, ">", 0), line(8 + i, "{nw%d}" % i), line(8 + i, "")) for i in range(3)])),
    ])


SEATS = range(5)                # the slots that people can have: Players 6 to 8 are the computer's
KIND = 0x57EEE8                 # the kind of player of slot 1 (2 human), 36 bytes a slot: the low byte
STAND_IN = 7                    # neutral. Not 1 (its units would think) and not 4 (others follow its units in another way)
FRAMES = 0x57F23C               # the game's frames


def corner_undo(world):
    return trig("Corner board: undo", [], For(0, len(SEATS) - 1, If(cmp("faked[counter]", "==", 1), [lst("faked", "counter", 0), [If(cmp("counter", "==", i), act("setmemoryx", mod="SetTo", n=2, addr="0x%X" % (KIND + 36 * i), mask=255)) for i in SEATS]])),
                comment="Before all else in the cycle after the fake: everybody is human again.")


def corner(world):
    """The line in the top left corner: each player sees one row, with their own custom score and a label that the triggers write.

    It is the leaderboard of custom scores. Its label is a text variable, and each computer has its own copy. The board lists every human, so each
    computer takes the others for something else (STAND_IN) for the one frame in which the game fills the rows. That is two frames
    after Show a leaderboard, which also starts the time to the next fill again: shown in every cycle, the board keeps its rows until a score changes.
    What else the game does with the kind of a player must not happen in that frame: see README.md."""
    fake = [If([cond("memoryx", addr="0x%X" % (KIND + 36 * i), cmp="Exactly", n=2, mask=255), cmp(val("localplayer"), "!=", i)], [lst("faked", i, 1), act("setmemoryx", mod="SetTo", n=STAND_IN, addr="0x%X" % (KIND + 36 * i), mask=255)]) for i in SEATS]
    say = lambda s: act("text.set", var="cornerT", text=s)
    goal = lambda color, num, label, row=None: [put("goalN", num), row is not None and put("goalR", row) or None, say(color + label)]
    tell = lambda text: [act("text.set", var="goalT", text=text), put("tmp", 1)]
    # The rows that are told: a lesson 0 to 9, its other sentences from 10 and 20 on, a goal from 40 on.
    how = [If(cmp("goalR", "==", i), tell("\x04" + q["say"])) for i, q in enumerate(QUESTS)] + [If(cmp("goalR", "==", 10 * k + i), tell("\x04" + text)) for i, q in enumerate(QUESTS) for k, (when, text) in enumerate(q.get("other", []), 1)]
    how += [If(cmp("goalR", "==", 40 + i), tell(color + text)) for i, (when, color, num, label, text) in enumerate(GOALS) if text]
    each = lambda *a: B("act.foreachplayer", lists=[list(a)], players="AllPlayers")
    return folder("Corner board", [
        trig("The goal now", cmp("t % 12", "==", 7), each(say("\x04" + BOARD_LABEL)), put("goalN", 0), put("goalR", 99), If(IN_NIGHT, put("goalWas", 99)), If([STARTED, cmp("over", "==", 0)], [
                 [If(cmp("quest", "==", i), [goal("\x17", q["num"], q["label"], i), [If(when, put("goalR", 10 * k + i)) for k, (when, text) in reversed(list(enumerate(q.get("other", []), 1)))]]) for i, q in enumerate(QUESTS)],
                 [If(when, goal(color, num, label, 40 + i if text else None)) for i, (when, color, num, label, text) in enumerate(GOALS)]]), If(cmp("over", "!=", 0), goal("\x04", "score[0]", "points", 99)), lst("show", 0, "goalN"), act("setcurplayer", player="P1"),
             comment="What Player 1 has to do now: a number and a label in the corner. The corner has room for about 24 letters, the number counted, and leaves out a word that does not fit."),
        trig("A new goal", [STARTED, cmp("over", "==", 0), cmp("t % 12", "==", 8), cmp("goalR", "!=", 99), Any(cmp("goalR", "!=", "goalWas"), Not(Any(cmp("goalR", ">=", 40), cmp("goalK", "<", 80))))], put("goalWas", "goalR"), put("goalK", 0), put("tmp", 0), how, If(cmp("tmp", "==", 1), toast("{goalT}")),
             comment="How a goal is done, with the keys, is news: told once when the goal comes. The lessons of the first day are told again every 40 seconds."),
        trig("The moment", [STARTED, cmp("t % 12", "==", 9)], inc("goalK"), put("goalM", 999), act("text.set", var="midT", text=""), If(cmp("over", "==", 0), [If(when, [put("goalM", num), act("text.set", var="midT", text=color + text)]) for when, color, num, text in MOMENTS]),
             If(cmp("rk", "==", 99), IfElse(cmp("goalM", "!=", 999), [act("showtext", text="{midT}", where="middle", to="P1"), put("midOn", 1)], If(cmp("midOn", "==", 1), [act("showtext", text="", where="middle", to="P1"), put("midOn", 0)]))),
             comment="The middle of the screen is for what happens right now: a sighting that will go, the dark, an attack on the Beacon. While the hero mines, the harvest bar has it. A goal never stands there."),
        trig("Corner board: show", cmp("boardF", "==", 0), act("lb.computers", state="Disable"), act("lb.score", label="{cornerT}", score="Custom")),
        trig("Corner board: fake", cmp("boardF", "==", 1), each(B("act.local", lists=[fake]))),
        trig("Corner board: new scores", [], put("boardF", 0), put("tmp", val("memory", addr="0x%X" % FRAMES)), put("tmp", "tmp % 100"),
             If([cmp("t % 12", "==", 0), cmp("tmp", ">=", 5), cmp("tmp", "<=", 90)], [[If(cmp("show[%d]" % i, "!=", "scoreWas[%d]" % i), [lst("scoreWas", i, "show[%d]" % i), act("setscore", mod="SetTo", n="show[%d]" % i, score="Custom", player="P%d" % (i + 1)), put("boardF", 1)]) for i in SEATS]]),
             comment="Twice a second, when a score is another one. Not near the frame in which the game renews the fog (one in 100)."),
    ])


def forget(world):
    """The game counts the units that a slot has had only from 0 to 31. A variable with a dead unit in it would be "alive" again when its slot has had 32 more, as another unit:
    a companion that was long dead was a dot of the minimap's bar, was told to follow the hero, and a dot has no walk: the game froze. 255 is never a unit's number."""
    return folder("Dead units", [trig("Forget the dead", [], [If(cmp("t % 8", "==", k), [If(Not(alive(n)), act("raw", code="v_%s_gen = 255;" % n)) for n in UNIT_VARS[k::8]]) for k in range(8)],
                                      comment="A slot counts to 31 and starts again. A dead unit's variable must not become the unit that has its slot then.")])


def every(world):
    return [f(world) for f in (corner_undo, clock, day_and_night, card_triggers, hero, paths, jungle, skill, effects.triggers, horde, bosses, screen, corner, forget)]
