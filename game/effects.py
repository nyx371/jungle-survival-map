"""Tools for looks and shots that any trigger can use, and what the Ghost deploys with them.

fx(name, x, y)      an effect of the game (FX) that plays once and cleans itself up.
play(name, x, y)    a picture (FILMS) frame by frame, forwards or backwards, as fast and as often as you like.
fire(k, x, y)       a shot of GUNS[k] from any point at the unit gnT, by a unit that nobody sees, hits or bumps into.
"""
from rules import *

SPRITE_FX = 380         # the sprite that the script of a Scanner Sweep makes first, at its center


def fx(name, x, y):
    return run("Effect", image=FX[name], atX=x, atY=y)


def play(name, x, y, back=False, every=1, loops=1, first=None, last=None, level=18):
    """back: from the last frame to the first. every: frames of the game for each picture. loops: how many times. level: what it is drawn over (1 the ground, 18 all)."""
    image, n, script = FILMS[name]
    a, b = first or 0, n - 1 if last is None else last
    return run("Play frames", image=image, script=script, atX=x, atY=y, first=b if back else a, last=a if back else b, every=every, loops=loops, level=level)


def fire(k, x, y):
    return run("Fire a gun", missile=k, atX=x, atY=y)


def picture(image, x, y, level, time, turn=0):
    """An image for a moment, with its own script. level: its elevation. turn: the way it faces, 0 to 31, 0 is up."""
    return run("Picture", image=image, atX=x, atY=y, level=level, time=time, turn=turn)


def flame(x, y, turn):
    """The Firebat's flame, from x, y."""
    return picture(FLAME_IMAGE, x, y, 18, FLAME_T, turn)


def definitions(world):
    d = []
    T = lambda name, c, *a, **k: d.append(trig(name, c, *a, **k))
    T("Effect", near("atX", "atY", 620), act("prop.sprite", sprite=SPRITE_FX, prop="image", mod="SetTo", value="image"), goto(L_STEP, "atX", "atY"),
      act("createunitvar", unit=SWEEP, where=L_STEP, player="P6", var="fxU"), If(alive("fxU"), setup("fxU", "orderSignal", 4)),
      act("prop.sprite", sprite=SPRITE_FX, prop="image", mod="SetTo", value=546),
      params={k: "Number" for k in "image atX atY".split()}, comment="An image of the game at a place, once. A Scanner Sweep's script makes the sprite %d at its center the moment it is created; that sprite takes the image that sprites.dat has then, plays it to its end and is gone. The sprite gets its own image back at once, so a real scan looks as it should. "
              "The signal 4 is what the sweep waits for at its end: it goes in the next frame, before it makes the eight others." % SPRITE_FX)

    T("Show a frame", [],
      act("prop.sprite", sprite=FRAME_SPRITE, prop="image", mod="SetTo", value="image"), act("prop.image", image="image", prop="isTurnable", mod="SetTo", value=1), act("prop.image", image="image", prop="iscript", mod="SetTo", value=HOLD_SCRIPT),
      act("prop.unittype", type=FRAME, prop="startDirection", mod="SetTo", value="frame"), act("prop.unittype", type=FRAME, prop="elevation", mod="SetTo", value="level"),
      goto(L_STEP, "atX", "atY"), act("createunitvar", unit=FRAME, where=L_STEP, player="P6", var="frU"), act("prop.sprite", sprite=FRAME_SPRITE, prop="image", mod="SetTo", value=FRAME_IMAGE), If(alive("frU"), setup("frU", "statusFlags.NoCollide", 1), act("unitgive", unit="frU", player="P12")),
      act("prop.image", image="image", prop="isTurnable", mod="SetTo", value=0), act("prop.image", image="image", prop="iscript", mod="SetTo", value="script"),
      params={k: "Number" for k in "image script atX atY frame level".split()}, comment="A frame (0 to 16) of an image, as the unit frU. script: the image's own. The image is told that it turns, so the game draws the frame of the unit's direction, and the direction is the one that units.dat gives a new unit. "
              "Its script holds still. All is put back in the same cycle, so nothing else sees it.")
    T("Play frames", [], put("j", 99), For(0, FILM_N - 1, If([cmp("j", "==", 99), cmp("anL[counter]", "==", 0)], put("j", "counter"))),
      If(cmp("j", "!=", 99), [lst(a, "j", v) for a, v in (("anI", "image"), ("anS", "script"), ("anX", "atX"), ("anY", "atY"), ("anA", "first"), ("anB", "last"), ("anW", "every"), ("anV", "level"), ("anF", "first"), ("anT", 0), ("anL", "loops"))]),
      params={k: "Number" for k in "image script atX atY first last every loops level".split()}, comment="Starts a film in a free place, from the frame first to last (backwards when last is the smaller). every: frames of the game for each. The trigger Films shows it.")

    T("Picture", [],
      act("prop.sprite", sprite=FRAME_SPRITE, prop="image", mod="SetTo", value="image"), act("prop.unittype", type=FRAME, prop="startDirection", mod="SetTo", value="turn"), act("prop.unittype", type=FRAME, prop="elevation", mod="SetTo", value="level"),
      goto(L_STEP, "atX", "atY"), act("createunitvar", unit=FRAME, where=L_STEP, player="P6", var="flU"), act("prop.sprite", sprite=FRAME_SPRITE, prop="image", mod="SetTo", value=FRAME_IMAGE),
      If(alive("flU"), [setup("flU", "statusFlags.NoCollide", 1), setup("flU", "removeTimer", "time"), act("unitgive", unit="flU", player="P12")]),
      params={k: "Number" for k in "image atX atY level time turn".split()}, comment="An image at an elevation (level), for time frames. A picture unit (FRAME) with the image's own script. An image that turns, such as the Firebat's flame, faces turn (0 to 31, 0 is up): the game picks the frames for the way the unit faces. "
              "The unit's own timer, that of a Broodling, takes it away. It must go before a script that ends does: a unit whose picture is gone crashes the game.")
    T("Find a target", [], put("gnB", 9999), [foes(p, [ucmp(THE, "order", "!=", 0), ucmp(THE, "statusFlags.Burrowed", "==", 0), ucmp(THE, "statusFlags.Invincible", "==", 0), unear(THE, "hx", "hy", "gnR")],
        [put("tmp", val("diff", a=up(THE, "posX"), b="hx")), inc("tmp", val("diff", a=up(THE, "posY"), b="hy")), If(cmp("tmp", "<", "gnB"), [put("gnB", "tmp"), act("setunitvar", unit=THE, var="gnT")])]) for p in ("P7", "P8")],
      comment="gnT: the enemy nearest to the hero, not farther than gnR. gnB is 9999 when there is none.")
    T("Next target", [], inc("gnW"), put("gnN", 0), [foes(p, [ucmp(THE, "order", "!=", 0), ucmp(THE, "statusFlags.Burrowed", "==", 0), ucmp(THE, "statusFlags.Invincible", "==", 0), unear(THE, "hx", "hy", "gnR")],
        [inc("gnN"), If(Any(cmp("gnN", "==", 1), cmp("gnN", "==", "gnW")), act("setunitvar", unit=THE, var="gnT"))]) for p in ("P7", "P8")], If(cmp("gnW", ">", "gnN"), put("gnW", 1)),
      comment="gnT: the enemies not farther than gnR from the hero, by turns: number gnW of them, and after the last the first again. gnN is how many there are.")
    T("Fire a gun", alive("gnT"), put("gnB", 0), goto(L_STEP, "atX", "atY"), inc("gnS"), If(cmp("gnS", ">=", len(GUN_UNITS)), put("gnS", 0)), [If(cmp("gnS", "==", i), [
      IfElse(alive("gun%d" % i), act("moveunit", count=1, unit=u, player="P1", from_=64, to=L_STEP), act("createunitvar", unit=u, where=L_STEP, player="P1", var="gun%d" % i)),
      If([alive("gun%d" % i), close("gun%d" % i, 60, "hero")], [act("setunitvar", unit="gun%d" % i, var="gunU"), put("gnB", 1)])]) for i, u in enumerate(GUN_UNITS)],
      If(cmp("gnB", "==", 1), [act("unitorderunit", unit="gunU", order=GUNS[0]["order"], target="gnT"), [If(cmp("missile", "==", k), setup("gunU", "order", g["order"])) for k, g in enumerate(GUNS) if k]]),
      params={k: "Number" for k in "missile atX atY".split()}, comment="One shot of a row of GUNS from a place at the unit gnT, for Player 1. Only this one block may have gnT as the target of an order: "
              "with more, the game can get another unit than the variable has (eudplib keeps one address for all of them), one that is long gone, and a missile at that crashes the game. Four guns, made once, take turns: a cast takes 8 frames. They have the data of a Map Revealer: no picture, no place taken, nothing can hit them. "
              "They cast a spell order, and the order's weapon is the missile. They must not be real Map Revealers, and must never die: see GUN_UNITS in build.py. One that could not come along does not fire: from too far off the cast never ends.")
    return d


def triggers(world):
    """Each cycle: the films, and the things that the Ghost has deployed."""
    slots = [[If(cmp("anL[%d]" % k, ">", 0), IfElse(cmp("anT[%d]" % k, ">", 0), lst("anT", k, 1, "Subtract"), [
        If(alive("an%d" % k), act("unitremove", unit="an%d" % k)),
        put("frF", "anF[%d]" % k),
        IfElse(cmp("frF", "==", 99), lst("anL", k, 0), [run("Show a frame", frame="frF", **{p: "%s[%d]" % (a, k) for p, a in (("image", "anI"), ("script", "anS"), ("atX", "anX"), ("atY", "anY"), ("level", "anV"))}), If(alive("frU"), act("setunitvar", unit="frU", var="an%d" % k)), lst("anT", k, "anW[%d] - 1" % k),
            IfElse(cmp("frF", "==", "anB[%d]" % k), IfElse(cmp("anL[%d]" % k, ">", 1), [lst("anL", k, 1, "Subtract"), lst("anF", k, "anA[%d]" % k)], lst("anF", k, 99)),
                   IfElse(cmp("anA[%d]" % k, ">", "anB[%d]" % k), lst("anF", k, 1, "Subtract"), lst("anF", k, 1, "Add")))])]))] for k in range(FILM_N)]
    # The pull, along one axis: the exact place of the unit (1/256 of a pixel) goes toward the emitter. The unit's own steps come on top.
    drag = lambda halt, pos, at, d: IfElse(cmp(at, ">", up(THE, pos)), setup(THE, halt, "puS * %s / puD" % d, mod="Add"), setup(THE, halt, "puS * %s / puD" % d, mod="Subtract"))
    pull = lambda p: foes(p, [ucmp(THE, "order", "!=", 0), cmp("uT", "!=", NEST["u"]), ucmp(THE, "statusFlags.Burrowed", "==", 0), unear(THE, "emX", "emY", PULL_R)], [
        put("puX", val("diff", a=up(THE, "posX"), b="emX")), put("puY", val("diff", a=up(THE, "posY"), b="emY")), put("puD", val("max", a="puX", b="puY")),
        If(cmp("puD", ">", 20), [
            put("puS", "%d - puD * %d" % (PULL, PULL_LESS)), If(cmp("emT %% %d" % (PULL_ON + PULL_OFF), "<", PULL_OFF), put("puS", "puS * 2 / 5")), If(cmp("eKind[rowOf[uT]]", "==", 2), put("puS", "puS / 3")),
            put("tmp", up(THE, "haltX")), put("tmp", "tmp / 256"), put("tmp", val("diff", a="tmp", b=up(THE, "posX"))), put("tmp2", up(THE, "haltY")), put("tmp2", "tmp2 / 256"), inc("tmp", val("diff", a="tmp2", b=up(THE, "posY"))),
            # One that stands (it bites or shoots) does not take over its new place until it walks: it is torn off its feet.
            IfElse(cmp("tmp", "<", 8), [drag("haltX", "posX", "emX", "puX"), drag("haltY", "posY", "emY", "puY")],
                   If([ucmp(THE, "order", "!=", WALK), ucmp(THE, "maelstromTimer", "==", 0)], act("unitorderxy", unit=THE, order=WALK, x="emX", y="emY")))]),
        If([cmp("t % 24", "==", 6), ucmp(THE, "order", "==", WALK), ALIVE], act("unitorderat", unit=THE, order=14, where=L_HERO))])
    return folder("Effects and gadgets", [
        trig("Blood", [], IfElse(cmp("dropT", ">", 0), dec("dropT"), If([ALIVE, STARTED, cmp("calm", "<", 8)], [put("dropT", DROPS_EVERY), put("dropI", "1 - dropI"), [If(cmp("dropI", "==", k), picture(v, "hx - 6", "hy + 2", DROPS_LEVEL, DROPS_T)) for k, v in enumerate(DROPS)]])),
             comment="The Ghost loses a few drops when something hurts it: small, at its feet and under it, so they never hide it."),
        trig("Films", [], slots, comment="Shows the next frame of each film: the unit of the last frame goes, and one that faces the next way comes. A frame is a direction, so a film can go backwards, wait or start in the middle."),
        trig("Deploy", [cmp("menu", "==", 10), ALIVE, cmp("btn", "!=", 0)], If(press("8"), [put("btn", 0), put("menu", 9), put("dirty", 1), snd("click")]), [If(press(str(i)), [put("btn", 0), IfElse(cmp("dpC[%d]" % (i - 1), ">", 0), snd("no"),
             IfElse(ucmp("hero", "energy", "<", "%d * energyM / 100" % g["energy"]), toast("\x1eNot enough energy", "no"), [setup("hero", "energy", "%d * energyM / 100" % g["energy"], mod="Subtract"), put("eLow", 0), lst("dpC", i - 1, g["cd"] * SEC), put("dirty", 1), run("Deploy " + g["key"])]))])
             for i, g in enumerate(GADGETS, 1)]),
        trig("Gadgets cool down", STARTED, For(0, len(GADGETS) - 1, If(cmp("dpC[counter]", ">", 0), [lst("dpC", "counter", 1, "Subtract"), If(cmp("dpC[counter]", "==", 0), put("dirty", 1))]))),
        trig("The psi emitter", cmp("emT", ">", 0), dec("emT"),
             If(alive("emU"), [pull("P7"), pull("P8")]),
             If(cmp("emT", "==", 14), play("blast", "emX", "emY", back=True)),
             If(Any(cmp("emT", "==", 0), Not(alive("emU"))), [put("emT", 0), fx("crush", "emX", "emY"), snd("boom"), put("amt", "power * 8"), [foes(p, [ucmp(THE, "order", "!=", 0), unear(THE, "emX", "emY", 80)], hurt(THE, "amt")) for p in ("P7", "P8")]]),
             comment="Each cycle it moves the exact place (halt x and y) of every Zerg near it a little toward it, less from farther off. They still walk to the Ghost, so they struggle: the pull comes in beats, and between two they gain ground. "
                     "It has the timer of a Broodling; when that ends it falls in on itself and hurts those at it."),
        trig("Interceptors", cmp("caT", ">", 0), dec("caT"), IfElse(Any(cmp("caT", "==", 0), Not(alive("caU")), Not(ALIVE)), [put("caT", 0), If(alive("caU"), act("unitremove", unit="caU")),
                 Each(INTERCEPTOR, "P1", [fx("spark", up(THE, "posX"), up(THE, "posY")), act("unitremove", unit=THE)])],
             [If([cmp("caT % 4", "==", 1), Not(close("caU", 24, "hero"))], act("moveunit", count=1, unit=CARRIER, player="P1", from_=64, to=L_HERO)),
              If(cmp("caT % 12", "==", 3), [put("gnR", 330), run("Find a target"), If(cmp("gnB", "!=", 9999), [act("setunitvar", unit="gnT", var="caG"), act("unitorderunit", unit="caU", order=53, target="caG")])])]),
             comment="A Carrier that nobody sees goes with the Ghost, and its Interceptors do what the game's do. It is sent at the nearest enemy twice a second."),
        trig("Barrage", [cmp("baT", ">", 0), ALIVE], dec("baT"), If(cmp("baT % 5", "==", 0), [put("gnR", 330), run("Next target"), If(cmp("gnN", ">", 0), [put("tmp", "baT / 5"),
             [If(cmp("tmp %% %d" % len(GUNS), "==", k), IfElse(cmp("tmp % 2", "==", 0), fire(k, "hx + 16", "hy - 10"), fire(k, "hx - 16", "hy - 10"))) for k in range(len(GUNS))], snd("small")])]),
             comment="A missile each 5 frames from the left and the right shoulder, of each kind by turns, each at another enemy in reach."),
    ])


def deploys(world):
    d = []
    T = lambda name, c, *a, **k: d.append(trig(name, c, *a, **k))
    T("Deploy emitter", [], goto(L_STEP, "hx", "hy"), If(alive("emU"), act("unitremove", unit="emU")), act("createunitvar", unit=EMITTER, where=L_STEP, player="P6", var="emU"),
      If(alive("emU"), [put("emX", up("emU", "posX")), put("emY", up("emU", "posY")), put("emT", EMIT_T), setup("emU", "removeTimer", EMIT_T), setup("emU", "statusFlags.NoCollide", 1), act("unitgive", unit="emU", player="P12"), snd("step"),
                        play("vortex", "emX", "emY", back=True, every=2, loops=EMIT_T // 14 - 1, first=4, level=1), toast("\x07" + "Psi emitter out: it drags the Zerg to it. Walk away from it")]),
      comment="At the Ghost's feet. removeTimer is the timer of a Broodling, in frames.")
    T("Deploy interceptors", [], If(alive("caU"), act("unitremove", unit="caU")), goto(L_STEP, "hx", "hy", 64), act("createunitvar", unit=CARRIER, where=L_STEP, player="P1", var="caU"),
      If(alive("caU"), [setup("caU", "statusFlags.Invincible", 1), setup("caU", "statusFlags.NoCollide", 1), act("upgrade", mod="SetTo", n=1, upgrade=43, player="P1"), act("modifyhangar", n=INTERCEPTORS, count=1, unit=CARRIER, player="P1", where=L_STEP), put("caT", CARRY_T * SEC), snd("step")]))
    T("Deploy barrage", [], put("baT", BARRAGE_T * SEC), put("gnW", 0), snd("step"))
    return d
