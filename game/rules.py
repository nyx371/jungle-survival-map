"""Names, numbers and small block makers that all parts of the game use, and the game's variables.

The game runs one trigger cycle a frame (24 a second at Fastest). Times are in frames.
"""
import textwrap
from blocks import *
from tables import *

SEC = 24
DAY, DUSK, DAWN = 92 * SEC, 6 * SEC, 5 * SEC
SIZE = 6144                                 # the map in pixels
GHOST, CRITTER, BEACON, GATE, CRATE, DROP, WEB, CONTACT = 1, 90, 126, 189, 217, 218, 105, 61     # the Beacon: the crashed Norad II, with the rescue transmitter inside
L_HERO, L_POINT, L_SPAWN, L_BEACON, L_AREA, L_STEP, L_NEAR = range(1, 8)
LOCATIONS = [("Hero", 64, 64), ("Point", 32, 32), ("Spawn", 160, 160), ("Beacon", 160, 160), ("Area", 640, 576), ("Step", 32, 32), ("Near", 960, 768)]
HERO_HP = 120
REWIND = 3 * SEC
MINING, TO_NODE = 87, 85                    # orders of the game: at work on a mineral field, on the way to one
WALK, GUARD, FOLLOW = 6, 2, 49              # the orders of a click on the ground, of the frame after the walk, and of a right-click on a node
NOTHING = 23                                # an order that does nothing and looks for no target
IDLE = 3                                    # the order of a hero of a player that stands
NODE_AT = 46                                # how near to a node the work begins
CAGE, CAGE_FLINGY, CAGE_SPRITE, CAGE_IMAGE = 83, 47, 199, 101     # the cage over a survivor: a hero Reaver's place (a Dark Archon has energy, and the AI makes it cast: no such animation, and the game hangs), with the picture of the infested Command Center's overlay
CAGE_HP = 400
DUST, DUST_SCRIPT, DUST_OWN = 423, 338, 274   # burrow dust where a tentacle will strike: its picture, a quick loop of its frames, and its own script
BLOOD, BLOOD_SPRITE, BLOOD_IMAGE = 15, 226, 230      # a drop of blood on the ground: a Civilian's place, the picture of what a Ghost leaves. Its own script fades it in
BLOOD_LIFE, BLOOD_N = 144, 6   # 3 frames of 50 ticks and then the end; a unit whose picture ends crashes the game, so it goes at 144. A ring of 6 drops
TENT, TENT_SPRITE, TENT_IMAGE, TENT_SCRIPT = 82, 190, 506, 409     # the tentacle that strikes (a Gantrithor's place, a Sunken Colony's tentacle, out and back in again)
TENT_T = 20             # frames the tentacle is out
SCRIPT_OF = 0x66EC48    # images.dat in memory: the script of each image, 4 bytes
GROUP_FLAGS = 0x6637A0  # units.dat in memory: the group flags of each unit type, 1 byte
SPARKLER, SPARKLER_SPRITE, SPARKS = 47, 130, 526     # the unit that is the sparks of mining (a Scourge), its sprite, and the picture of what an SCV cuts
MARK, GLOW, BLAST, ORB, BEAST, SHRINE = 60, 69, 12, 219, 89, 216     # the ring of a shell, a glow, the unit whose end is the blast, the overdrive orb, the golden beast, the blood shrine
REDRAW = 94             # a Kakaru that is there for an instant, so the game draws the card again
BAR = 25                # marks of the harvest bar
MARKS = 10              # most rings on the ground
SHELL_T = 40            # frames from the ring to the blast
OPEN_B, OPEN_ALL, OPEN_V, LESSONS = 0, 0, 5, 6     # the quest with which Build, all of its buttons (and the add-ons), and Craft open; the last quest of the first day
NODE_SPRITE = 292                           # the sprite of the first kind of node (unit 220)
BEACON_HP = 1600
BLASTS = 8              # most explosions of Overflow in one cycle
STAY, AT_BEACON, AT_HERO = 0, 1, 2          # what a pack goes for
# Two bars on the minimap, of flyers (Artanis's place, drawn as nothing: the Map Revealer's graphics) along the edges of the map:
# the Beacon's health at the bottom for Player 5 (green, yellow, red), the time of day at the top for Player 4 (its color by the phase).
# Each shares its sight, and the minimap draws each flyer as big as its placement box. A player's minimap color is one byte at 0x581DD6 + player.
BARU, BAR_N, BAR_W, BAR_H = 88, 48, 128, 96          # a flyer is a dot of 2 pixels on the minimap, whatever its box: 48 of them make a line
BAR_COLORS = (117, 135, 111)
DAY_COLORS = (135, 185, 165, 159)           # day, sunset, night, dawn
INVISIBLE = 139                             # the Map Revealer's flingy
# The alarm: the game itself pings the minimap red, flashes the dot and says that the base is under attack when another player's weapon hits
# a unit of the player that is off the screen. So when the Beacon is hit, a flyer of Player 4 (no foe: the horde counts Player 7) in the corner behind the console shoots
# a flyer of Player 1 (a Vulture's place) that sits low, under the Beacon's picture, once. Something hidden cannot be a target.
ALARM, STRIKER = 2, 70           # a Vulture's place, and a Scout's that fires the marine's rifle, which hits at once
TIER_COLORS = (34, 5, 4, 0)                 # player colors of the tiers: black, brown, orange, red (Players 2 to 5 lend theirs)

# All the enemy rows in one table: normal units, elites, bosses, the nest. Row 0 is empty.
ROWS = [None] + [dict(e, kind=0, trait=0) for e in ENEMIES]
BY_UNIT = {e["u"]: e for e in ENEMIES}
for e in ELITES:
    b = BY_UNIT[e["of"]]
    ROWS.append(dict(e, names=b["names"], hp=b["hp"] * ELITE_HP, dmg=int(b["dmg"] * ELITE_DMG + .5), es=b["es"] * ELITE_ES, ar=b["ar"] + 1, fly=b.get("fly", 0), kind=1))
for e in BOSSES:
    ROWS.append(dict(e, names=(e["name"],) * 4, cd=None, kind=2, trait=0))
ROWS.append(dict(NEST, cd=None, kind=3, trait=0))
for e in [STALKER] + TALDARIM:
    ROWS.append(dict(e, names=(e["name"],) * 4, kind=4, trait=0))
LEAPERS = (54, 53)                          # the elites that jump at the hero
ELITE_OF = {e["of"]: e["u"] for e in ELITES}

WEAPON = {w["key"]: i for i, w in enumerate(WEAPONS)}
SIG = {k: i for i, k in enumerate(SIGNALS, 1)}
GAME = "sound\\"
OWN = "staredit\\wav\\"
SND = dict(level=GAME + "Misc\\TRescue.wav", loot=GAME + "Misc\\PRescue.wav", no=GAME + "Misc\\Buzz.wav", buy=GAME + "Misc\\TBldgPlc.wav", boss=GAME + "Misc\\ZRescue.wav", talk=GAME + "Misc\\Transmission.wav",
           step=GAME + "Misc\\PBldgPlc.wav", boom=GAME + "Misc\\ExploLrg.wav", burrow=GAME + "Zerg\\LURKER\\ZLuBurrw.wav", lash=GAME + "Zerg\\LURKER\\ZLuHit00.wav", small=GAME + "Misc\\ExploMed.wav", click=GAME + "Misc\\Button.wav", night=GAME + "Misc\\ZOvTra00.wav", crit=GAME + "Bullet\\LASRHIT2.wav", zap=GAME + "Bullet\\PArFir00.wav", rise=GAME + "Misc\\BurrowUp.wav", freeze=GAME + "Bullet\\psaHit00.wav", burnS=GAME + "Bullet\\Tfrhit.wav", stasis=GAME + "Misc\\PRescue.wav", elite=GAME + "Zerg\\Ultra\\ZUlYes00.wav",
           **{k + "What": GAME + "Terran\\bldg\\t%swht00.WAV" % f for k, f in dict(scanner="cs", shop="ms", silo="ns", mill="pl", tower="dd", decoy="gl", trap="mt", turret="mt", arc="ac").items()}, barracksWhat=GAME + "Terran\\MARINE\\TMaRdy00.WAV", omen=GAME + "Misc\\UNrWht00.wav", lance=GAME + "Bullet\\PSIBOLT.wav",      # what an add-on sounds like when selected
           growl1=GAME + "Zerg\\Zergling\\ZZeYes00.wav", growl2=GAME + "Zerg\\Hydra\\ZHyYes00.wav", growl3=GAME + "Zerg\\Ultra\\ZUlYes00.wav",
           **{k: OWN + k + ".ogg" for k in ("grass1", "grass2", "grass3", "grass4", "wood1", "wood2", "wood3", "wood4", "stone1", "stone2", "stone3", "stone4", "eat1", "eat2", "pop", "heartbeat", "breath", "player_amplify", "player_hurt_01", "player_hurt_02", "player_hurt_03", "player_hurt_04") + tuple("player_step_grass_0%d" % i for i in range(1, 7))})
OWN_SOUNDS = [k + ".ogg" for k, v in SND.items() if v.startswith(OWN)]


# Sounds of the menus, alerts and story: always heard. The rest are sounds of the world, heard only while the camera is near the Ghost (camN, see "The hero").
ALWAYS = {"omen", "click", "no", "buy", "talk", "level", "loot", "boss", "night", "elite", "stasis"}
VIEW_X, VIEW_Y = 0x62848C, 0x6284A8         # the top left corner of the screen, in pixels; each player's own


def snd(k):
    play = act("playsound", sound=SND[k], to="P1")
    return play if k in ALWAYS else If(cmp("camN", "==", 1), play)


def line(n, text):
    return act("showtext", text=text, where="line%d" % n, to="P1")


def toast(text, sound=None):
    """One line of news (line 8) for 5 seconds."""
    return [act("text.set", var="newsT", text=text), put("newsN", 6 * SEC), run("Push the news"), put("toastN", 5 * SEC), snd(sound) if sound else None]


FACES = dict({"Dispatch": 8}, **{c["name"]: c["u"] for c in COMPANIONS})


def story(text, sound="talk"):
    """One or two lines of story (lines 9 and 10) for 10 seconds. The portrait of the one who speaks ("Name: ...") talks."""
    face = FACES.get(text.lstrip("\x1f\x06\x07\x11").split(":")[0])
    rows = textwrap.wrap(text, 88, break_on_hyphens=False, drop_whitespace=True)
    assert len(rows) < 3, text
    color = text[0] if text[0] < " " else "\x04"
    push = lambda row: [act("text.set", var="newsT", text=row), put("newsN", 10 * SEC), run("Push the news")]
    return [push(rows[0]), push(color + rows[1]) if len(rows) > 1 else None, put("storyN", 10 * SEC), snd(sound) if sound else None, act("portrait", unit=face, ms=4500) if face is not None else None]


def key(k):
    return cond("keydown", player="P1", key=k)


def press(k):
    """The key, or a click on its button of the command card (see the Card folder)."""
    return cmp("btn", "==", SIG[k])


def near(x, y, r, hx="hx", hy="hy"):
    return [cmp(val("diff", a=hx, b=x), "<=", r), cmp(val("diff", a=hy, b=y), "<=", r)]


def off(x, y, r, hx="hx", hy="hy"):
    """Not near. The block Not means "none of these", so Not(near(...)) would need both axes to be far."""
    return Any(cmp(val("diff", a=hx, b=x), ">", r), cmp(val("diff", a=hy, b=y), ">", r))


def unear(u, x, y, r):
    return near(x, y, r, up(u, "posX"), up(u, "posY"))


def close(a, d, b):
    return cond("near", a=a, d=d, b=b)


UNIT_VARS = []       # the names of all unit variables (variables() fills it)


def alive(u):
    return cond("unitalive", unit=u)


ALIVE, BALIVE = alive("hero"), alive("boss")
STARTED, IN_DAY, IN_NIGHT = cmp("started", "==", 1), cmp("phase", "==", 0), cmp("phase", "==", 2)


def lst(name, index, value, mod="SetTo"):
    return act("listset", list=name, index=index, mod=mod, value=value)


def goto(loc, x, y, size=None):
    """Moves a location to a point. The block leaves it with no size; size gives it one again."""
    return [act("setloc", where=loc, x=x, y=y), act("dilateloc", where=loc, x=size // 2, y=size // 2) if size else None]


def holds(x, y, n):
    """What the panel of the screen says that a node still has."""
    return [goto(L_STEP, x, y, 32), act("modifyresource", count=0, player="P12", where=L_STEP, n=n)]


def show_hero(where, hint=True):
    """The view goes to a location, in multiplayer only. In single player the game holds the triggers while it scrolls to
    the place: that comes back in every cycle, and the mouse and the clicks do nothing. There the map shows the place instead."""
    return IfElse(cond("multiplayer"), act("centerview", where=where, to="P1"),
                  [act("ping", where=where, to="P1"), toast("\x07" + "Your Ghost is at the mark on the map. Press 1 twice to look")] if hint else None)


def minimap_color(p, c):
    """Player p's (1 to 12) color on the minimap, a palette index: one byte of the dword at 0x581DD4 + p rounded down to 4."""
    a = 0x581DD6 + p - 1
    return act("setmemoryx", mod="SetTo", n=c << 8 * (a % 4), addr="0x%X" % (a - a % 4), mask=0xFF << 8 * (a % 4))


def edge_bar(name, player, y):
    """seg of BAR_N flyers of a bar on the minimap, along a top or bottom edge of the map: those past seg go, the missing ones come."""
    return [[If([cmp("seg", ">", i), Not(alive("%s%d" % (name, i)))], [goto(L_STEP, BAR_W // 2 + BAR_W * i, y), act("createunitvar", unit=BARU, where=L_STEP, player=player, var="%s%d" % (name, i)),
                                                               If(alive("%s%d" % (name, i)), setup("%s%d" % (name, i), "statusFlags.Invincible", 1))]),
              If([cmp("seg", "<=", i), alive("%s%d" % (name, i))], act("unitremove", unit="%s%d" % (name, i)))] for i in range(BAR_N)]


def ping(x, y):
    return [goto(L_POINT, x, y), act("ping", where=L_POINT, to="P1")]


def foes(p, c, *do):
    """Each enemy of a player that has a row in the tables."""
    return Each(229, p, put("uT", up(THE, "unitType")), If([cmp("rowOf[uT]", "!=", 0), c], do))


def hurt(u, amount, by="P1"):
    """Damage to an enemy that counts as the hero's (the kill gives essence)."""
    return [setup(u, "lastAttackingPlayer", by), IfElse(ucmp(u, "hp", "<=", amount), act("unitkill", unit=u), setup(u, "hp", amount, mod="Subtract"))]


def harm(amount):
    """Damage to the hero."""
    return If(cmp("stasT", "==", 0), IfElse(ucmp("hero", "hp", "<=", amount), IfElse(cmp("stasCd", "==", 0), setup("hero", "hp", 1), act("unitkill", unit="hero")), setup("hero", "hp", amount, mod="Subtract")))


def heal(u, n):
    return act("unitvital", mod=1, unit=u, vital=0, n=n)


def choose(v, rows):
    """rows: value -> blocks."""
    return [If(cmp(v, "==", k), a) for k, a in rows]


def ore(op, n):
    return cmp(val("resources", res="Ore", player="P1"), op, n)


def gas(op, n):
    return cmp(val("resources", res="Gas", player="P1"), op, n)


def has(m, e=0):
    return [ore(">=", m) if m else None, gas(">=", e) if e else None]


def give(m=None, e=None):
    return [act("setresources", mod="Add", n=m, res="Ore", player="P1") if m else None, act("setresources", mod="Add", n=e, res="Gas", player="P1") if e else None]


def take(m=None, e=None):
    return [act("setresources", mod="Subtract", n=m, res="Ore", player="P1") if m else None, act("setresources", mod="Subtract", n=e, res="Gas", player="P1") if e else None]


def find_spot(x, y, lo, hi):
    """A random spawn point lo to hi from x, y, out of sight: near1 is 1 when there is one, at x, y."""
    return run("Find a spawn point", aroundX=x, aroundY=y, least=lo, most=hi)


def pack(n, kind, who, goal, x="x", y="y"):
    """n units of a type. goal: AT_BEACON, AT_HERO or STAY."""
    return run("Spawn a pack", many=n, kind=kind, who=who, goal=goal, atX=x, atY=y)


def pick(n):
    """What a pack of n is made of on this night: spN units of the type spU."""
    return run("Pick a kind", many=n)


def wave(n, who, goal, x="x", y="y"):
    """A pack of the kind that fits the night."""
    return [pick(n), pack("spN", "spU", who, goal, x, y)]


def elite(who, goal, x="x", y="y"):
    return run("Spawn an elite", who=who, goal=goal, atX=x, atY=y)


def lay(kind, x="x", y="y"):
    """Puts a neutral thing down (the unit made)."""
    return run("Put something", kind=kind, atX=x, atY=y)


def clear(kind, x="x", y="y"):
    return run("Take something away", kind=kind, atX=x, atY=y)


def mark(x, y):
    """Dust: a tentacle strikes there."""
    return run("Mark the ground", atX=x, atY=y)


def essence(n):
    """es is what it came to, with all that adds to it."""
    return run("Earn essence", many=n)


def buy(m, e, *do):
    """Pays and does it, when the hero has enough and is not in the dark."""
    return IfElse(cmp("dark", "==", 1), toast("\x08Too dark to work here. Go to a light.", "no"), IfElse(has(m, e), [take(m, e), do, put("dirty", 1)], toast("\x08Not enough minerals or gas", "no")))


def points(n, seat=0):
    """Adds to a player's score: the number in the top left corner."""
    return lst("score", seat, n, "Add")


def aug(k):
    return "aug[%d]" % AUG[k]


def om(k):
    """The omen is on, by night."""
    return [IN_NIGHT, cmp("omOn[%d]" % OMEN[k], "==", 1)]


def level(k, n):
    """The weapon k is in the hand, and its effect n (1 to 3, see LEVEL_FX) is open."""
    return cmp("lv[%d]" % WEAPON[k], ">=", n)


def master(k):
    """The mastery of an upgrade is open."""
    return cmp(aug(k), ">=", MASTER_AT)


def crowd(r, *do, x="ox", y="oy"):
    """All enemies near a point, the hero's target too."""
    return [foes(p, [ucmp(THE, "order", "!=", 0), unear(THE, x, y, r)], *do) for p in ("P7", "P8")]


def stun(u, time=STUN_T):
    return run("Stun a unit", who=u, time=time)


def throw(u):
    """Away from the hero."""
    return run("Throw a unit back", who=u)


BURNS = setup(THE, "killCount", "burnN")


def opened(v, k):
    """The news of what this level of an upgrade (MORE_FX) opens."""
    return [If(cmp(v, "==", n), story("\x11" + "NEW: " + says, "player_amplify")) for n, says in MORE_FX[k]]


def path(k):
    return cmp("path", "==", PATH[k])


def syn(k):
    return "syn[%d]" % SYN[k]


def bar(n, on, off, target):
    """A bar of n marks in the text variable `target`; seg of them are full."""
    return [act("text.add", var=target, text=on), Repeat(n, [If(cmp("counter", "==", "seg"), act("text.add", var=target, text=off)), act("text.add", var=target, text="|")])]


def variables(world):
    v = []

    def num(group, names):
        v.append(folder(group, [var(n.split("=")[0], initial=(n.split("=") + ["0"])[1], comment=c) for n, c in names]))
    num("Clock", [("t", "Frames since the map started"), ("clock", "Frames since the game began (a weapon was selected)"), ("started", "1 when the game runs"),
                  ("phase", "0 day, 1 dusk, 2 night, 3 dawn"), ("phT", "Frames that the phase has left"), ("night=1", "The night that comes, or that it is now"), ("tier=1", "The horde's tier: 1 black, 2 brown, 3 orange, 4 red"), ("band", "The row of the enemy pools"),
                  ("hpM=100", "The enemies' hit points in percent"), ("dmM=100", "The enemies' damage in percent"), ("event", "What is different today: see EVENTS"), ("over", "1 won, 2 lost"), ("overT", ""), ("held", "1: the last night waits for the boss"), ("threat=1", "How hard: a row of THREATS"), ("endless", "1: the player stays after the last night"), ("alt1", "Which boss comes in night 4"), ("alt2", "Which one in night 7"), ("dashX", "Where a boss lands"), ("dashY", "")])
    num("Hero", [("hx", "The hero's place"), ("hy", ""), ("vx", "The middle of the screen"), ("vy", ""), ("camN", "1 while the hero is on the screen or near it, so its sounds are heard"), ("wx", "The place one cycle ago"), ("wy", ""), ("still", "Frames without a step"), ("moved", "Frames that the hero walked, and a moment after"), ("hMax=%d" % HERO_HP, "Most hit points"), ("sMax", "Most shields"), ("hpNow", ""),
                 ("vit", "Hit points and shields"), ("vitWas", ""), ("calm", "Frames without damage"), ("deadT", "Frames since the hero died"), ("eWas", "The energy one cycle ago"), ("eLow", "eWas less 3: below it, a spell paid"), ("energyM=100", "The price of abilities in percent"),
                 ("power=12", "The damage that abilities are based on"), ("cdH", "Cooldown of Heal"), ("cdQ", "Cooldown of Speed"), ("dashT", "Frames of Speed left"), ("clockT", "Frames of Overclock Sprint left"), ("burstT", "Frames of Burst Fire left"), ("spikeT", "Frames of the Twin-Spike's speed left"),
                 ("flags", "What changes the weapon and the speed now"), ("flagsWas=99", ""), ("lowHp", "1 under half health"), ("hurtS", "Frames to the next cry"), ("stT", "Frames to the next Static Field"), ("barP", "What the Kinetic Barrier has left behind the 250 hit points of the game's shield"), ("stasT", "Frames of Resurrection Stasis left"), ("stasCd", "Frames until it is ready again"), ("slipT", "Frames that the hero goes through units"), ("stuckT", "Frames that it wants to walk and gets nowhere"), ("ax", "Where that began"), ("ay", ""), ("bleedT", "Frames that the hero bleeds"), ("leapT", "Frames to the next jump of an elite"), ("leapW", "Frames until it lands"), ("leapX", "Where it lands"), ("leapY", ""), ("toxT", "Frames that the Toxic Cloud has left"), ("toxX", ""), ("toxY", "")])
    num("Card and draft", [("btn", "The instant button or key of this cycle"), ("statWas", ""), ("statT", "Frames for which the status shows on the message lines (Status, in the build menu)"), ("dirty=1", "1: draw the command card again"), ("menu=7", "0 none, 1 draft, 2 craft, 3 weapons, 4 abilities, 5 build, 6 gates, 7 first weapon"),
                           ("points", "Drafts to make"), ("drafts", "Essence thresholds passed"), ("bank", "Essence on the way to the next draft"), ("need=22", ""), ("pickN", "1 when a draft is on the table"), ("rrN", "How often this draft was rolled again"), ("rrM", "What the next time costs: minerals"), ("rrE", "and gas"), ("legN", "Drafts that offer legends"), ("a1", "The three upgrades of the draft"), ("a2", ""), ("a3", ""), ("shown", "")])
    num("Path and omens", [("path", "The path taken: a row of PATHS, 0 none yet"), ("pathN", "1 when a path is to be chosen"), ("rank", "1 to 3"), ("deed", "How much of what the path asks for"), ("deedA", "How much the next rank needs, 0: none"), ("standN", "Add-ons that stand"), ("castN", "Abilities used"), ("milN", "Militia trained"), ("squadN", "Militia trained and survivors freed"), ("litK", "Kills in a light"), ("darkK", "Kills in the dark"),
                           ("grow=100", "How strong the horde is tonight, in percent, without event and omen"), ("gunM=100", "The damage of traps, turrets and towers, in percent"), ("squadM=100", "The strength of the militia, in percent"), ("milCap=4", "Militia that can be led"), ("arN", "Arc Towers that strike in this cycle"),
                           ("omen", "What is different tonight: a row of OMENS, 0 nothing"), ("omen2", "The second omen of a night that was dared"), ("omenWas", ""), ("dareN", "1 when tonight was dared"), ("dared", "Nights dared and survived"), ("spiteT", "Frames until the ground can stir again")])
    num("Weapon", [("c=4", "The weapon in the hand"), ("tune", "The level of the weapons"), ("abil", "The ability: its row in the spells, 0 none"), ("wDmg", "The damage now"), ("wCd", ""), ("wRng", ""), ("wId", ""), ("pow", ""), ("shots", ""), ("gc", "Frames to the next shot"), ("gcWas", ""), ("dotT", "Frames that the corroded target has left"), ("armed", "1: the next shot is the special shot of the weapon"), ("spin", "Shots in a row at the same target"), ("cycT", "Frames since the weapon changed to its twin or back"),
                   ("wLv", "How many of its effects (LEVEL_FX) are open"), ("stP", "Chance of a shot to stun, in percent"), ("thP", "Chance of a shot to throw back"), ("stN", "The same for this shot"), ("thN", ""), ("stunC", "Frames until chance can stun again"), ("igS", "1: shots set the target on fire"), ("burnN=6", "Half seconds that fire burns"), ("dotX", "Where the corroded target is"), ("dotY", ""), ("iceT", "When a stun last showed"), ("suitC", "Frames until the suit can throw again")])
    num("Throws", [("knU", "The type of the unit"), ("knK", "Its kind; then 1 when it has a place"), ("knS", "How far a frame"), ("knX", ""), ("knY", ""), ("knD", ""), ("knG", "1: the ground there is free"), ("knN", "Throws, all in all")])
    num("Work values", [(n, "") for n in "k i j n x y q roll tmp tmp2 tmpU tries near1 amt dType dX dY dBy spU spN spG cx cy uT rk ox oy oN oD es hunt clX clY clN inRing".split()])
    num("World", [("poi", "The place that this cycle looks at"), ("poiN", "Places opened"), ("rescued", ""), ("gatesOn=1", ""), ("gateAt=99", "The gate that the hero stands at"), ("nestN", "Nests alive"), ("nestsDown", ""), ("critN", ""), ("hunted", ""), ("mined", "Minerals from rocks"), ("mineT", ""), ("built", ""),
                  ("kills", ""), ("foeN", ""), ("quiet", "Frames by day without an enemy near the hero"), ("flareN", "1 when the Beacon has flared: once in a game"), ("surgeT", "Frames to the surge of this night, 0: none"), ("sgX", "Where it comes from"), ("sgY", ""), ("spawnT", "Frames to the next pack of the night"), ("roamT", "Frames to the next pack of the day"), ("growlT", ""), ("dropM", "What the hero dropped"), ("dropE", ""), ("dropX", ""), ("dropY", ""), ("crateX", "The supply drop of the day"), ("crateY", ""), ("crateOn", ""), ("seenT", ""), ("quest", ""), ("questT", "")])
    num("Light", [("talT", "Seconds to the next Tal'darim"), ("lit", "1 when the hero is in a light"), ("homeF", "1 when the hero's shots spare buildings: near camp, so its splash cannot hit the Beacon, turrets or walls"), ("aScan", "1 while a finished Comsat Station stands"), ("bk", "1 while the Ghost builds an add-on"), ("bWas", "bk a moment ago"), ("wasB", "1 when the Ghost was building a moment ago"), ("bx", "Where the add-on is that the Ghost builds"), ("by", ""), ("scanN", "Scans the Comsat made"), ("processed", "Loads of gas the Refineries made"), ("medOn", "1 while the Med Tower heals the Ghost"), ("upWall", "Level of the plating"), ("upSuit", "Level of the power suit"), ("armedN", "1 while a silo holds a nuke"), ("freshT", "Seconds of day since a new place came"), ("freshN", "New places that came"), ("aShop", "1 while a Machine Shop stands"), ("aSilo", "1 while a Nuclear Silo stands"), ("aMill", "1 while a Refinery stands"), ("bq", "The add-on the Ghost walks to place, while a button is read"), ("aTower", "1 while a finished Watchtower stands"), ("aDecoy", "1 while a Covert Ops stands"), ("aTurret", ""), ("aArc", ""), ("aBarr", ""), ("aTrap", "1 while a Floor Gun Trap stands"), ("stirW", "Kills and finds when the jungle last stirred"), ("stirC", "Frames of a day with nothing new"), ("stepT", "Frames to the next footstep"), ("wrath", "Kills toward Wrath of Aiur"), ("bloodI", "The slot of the next drop of blood"), ("bl0T", ""), ("bl1T", ""), ("bl2T", ""), ("bl3T", ""), ("bl4T", ""), ("bl5T", ""), ("beatT", "Frames to the next heartbeat"), ("stepL", "The last footstep sound: never twice in a row"), ("edge", "Honed edge: perfect strikes this day, each 5% harder shots until dawn"), ("labT", "The lab build: 1 once the hero is at the cage"), ("tentT", "Frames until the tentacles go back into the ground"), ("sightN", "The sight of the hero now, in tiles"), ("dark", "1 at night outside the lights"), ("dread", "0 to 1000: the dark fills the hero"), ("bright=31", ""), ("beaconUp", ""), ("beaconHp", ""), ("beaconWas", ""), ("beaconMax=%d" % BEACON_HP, "Most hit points of the Beacon"), ("fed", "Times that the Beacon was fed"), ("alarmT", "")])
    num("Boss", [("bossK", "The boss that fights: 1 to 3, 0 none"), ("bossHp", ""), ("bossMax", ""), ("bossX", ""), ("bossY", ""), ("bT1", ""), ("bT2", ""), ("bT3", ""), ("bL", "Frames that the boss keeps its second weapon"), ("bossKills", "")] + [("compH%d" % i, "Hit points one cycle ago: " + c["name"]) for i, c in enumerate(COMPANIONS)])
    num("Skill", [("shellT=200", "Frames to the next shell"), ("den", "1 by day near a nest or near guards: they shell the hero too"), ("mk", ""), ("dodges", "Shells that fell next to the hero"), ("hits", "Shells that hit the hero"),
                  ("fury", "Kills in a row"), ("furyT", "Frames until the row ends"), ("furyL", "Its level: 0 to 3"), ("furyB", "The longest row"), ("stride", "1 by day when nothing has hurt the hero for 3 seconds: it walks faster"), ("orbT", "Frames that the orb still lies there"), ("orbX", ""), ("orbY", ""), ("orbK", "Kills since the last orb"), ("driveT", "Frames of Overdrive left"), ("flow", "Near misses since the last hit, 5 at most: how strong Focus is"), ("focusT", "Frames of Focus left: a shell fell just next to the hero"), ("orbs", ""), ("critP", "Chance of a critical hit now, in percent"), ("critsN", "Critical hits"), ("raiseP", "How many of the hero's kills in 100 rise"), ("raiseM", "How many can live at once"), ("raiseN", "Zerg that rose"), ("raN", "Zerg that rise in this cycle"), ("igN", "Fires that spread in this cycle"), ("dBurn", "1: the enemy that died was on fire"), ("soulK", "Kills since Soul Eater"), ("wNeed=40", "Kills that fill Wrath of Aiur"),
                  ("strT", "Frames that E does nothing after a strike outside the green"), ("chain", "Clean strikes in a row"), ("strikes", ""),
                  ("hvP", "Where the O of the harvest bar is: 0 to BAR - 1"), ("hvD=1", "Its way: 1 or -1"), ("hvZ", "The first mark of the green"), ("hvN=6", "Marks of green"), ("gain", "Minerals of the last stroke"), ("gainT", "Frames that the status text shows them"), ("hvS", "What they were: 0 work, 1 a clean strike, 2 a miss, 3 a perfect one"), ("hvA", "Quarter places that the O has gone and not yet shown"), ("perfects", ""), ("finds", "")])
    num("Sightings", [("sgK", "What there is to see now: a row of SIGHTS, 0 none"), ("sgT", "Frames that it stays"), ("sgC=480", "Frames to the next one"), ("sgPX", "Where"), ("sgPY", ""), ("sgWas", "The last kind"), ("sgN", "Found"), ("sgI", "A step of it"), ("sgW", "Frames")])
    num("Effects and gadgets", [("flD", "The way it goes: 0 to 31, 0 is up"), ("dropT", "Frames until the hurt Ghost loses drops again"), ("dropI", "Which drops"), ("burnL", "How strong the hero's fire is: the upgrade, and 1 for the Flamethrower"), ("frF", "The frame to show"),
                               ("gnS", "The gun whose turn it is"), ("gnR", "How far to look for a target"), ("gnB", "How far the nearest is, 9999: none"), ("gnW", "Whose turn it is to be shot at"), ("gnN", "How many enemies are in reach"), ("emT", "Frames that the psi emitter has left"), ("emX", ""), ("emY", ""), ("puX", ""), ("puY", ""), ("puD", ""), ("puS", "The speed of the pull"), ("caT", "Frames that the Interceptors have left"), ("baT", "Frames of missiles left")])
    num("Screen", [("goalK", "Half seconds since the goal was told"), ("goalM=999", "The number in the middle of the screen, 999 none"), ("midOn", "1 when the middle of the screen has a text"), ("goalR", "The row of the goal now: a new one is told once, as news"), ("goalWas=99", "The row that was told last"), ("toastN", ""), ("storyN", ""), ("newsN", "How long the next news stays"), ("phWas", "The phase when the day bar last looked"), ("mx", "Where a stun mine went off"), ("my", ""), ("mc", "Its stuns"), ("stunN", "Enemies stunned now"), ("stkT", "Frames the hidden flyer shoots for a mine"), ("phMax", "The length of that phase"), ("nw0T", "Frames each row of the news log stays"), ("nw1T", ""), ("nw2T", ""), ("seg", ""), ("f1", ""), ("offI", "A node that is empty"), ("offT", "Frames until it goes"), ("chopT", ""), ("sparkAt=99", "The node that the sparks are at, 99: none"), ("wk", "The node that the hero works at, 99: none"), ("questN", "Times that the long text of the quest was on the screen"), ("questK", "Kills when the quest began"), ("goalN", "The number of the goal now"), ("task", "The goal of the day, a row of TASKS"), ("taskS", "0 none, 1 open, 2 done, 3 too late"), ("taskN", "How far it is"), ("taskB", "The counter when it began"), ("taskC", "The counter now"), ("taskD", "The day that it began"), ("taskM", "How far it is"), ("taskX", "Where it is, 0: nowhere"), ("taskY", ""), ("taskP", "Seconds to the next ping"), ("quietT", "Frames of the night without an enemy near the hero"), ("selN", "The kind of the node that is selected, 99: none"), ("boardF", "1 in the cycle before the game fills the corner board")])
    units = [var(n, "unit") for n in ("hero", "beacon", "boss", "made", "leader", "aim", "dotU", "ghostly", "leapU", "duel", "mnU")] + [var("bl%d" % i, "unit") for i in range(BLOOD_N)] + [var("%s%d" % (b, i), "unit") for b in ("bar", "day") for i in range(BAR_N)] + [var("an%d" % i, "unit") for i in range(FILM_N)] + [var(n, "unit") for n in ("fxU", "frU", "flU", "gun0", "gun1", "gun2", "gun3", "gunU", "caG", "gnT", "emU", "caU")] + [var("kn%d" % i, "unit") for i in range(THROW_N)] + [var("alarmU", "unit"), var("strikeU", "unit"), var("spinU", "unit", comment="The target that the weapon spins up on")], [var("comp%d" % i, "unit", comment=c["name"]) for i, c in enumerate(COMPANIONS)]
    v.append(folder("Units", *units))
    UNIT_VARS[:] = [u["name"] for part in units for u in part]
    arr = lambda names, size, comment="": [var(n, "array", size=size, comment=comment) for n in names.split()]
    v.append(folder("Lists", [
        arr("aug", len(AUGMENTS), "Stacks of each upgrade"), arr("augMax", len(AUGMENTS)), arr("syn", len(SYNERGIES), "1 when the synergy is open"),
        arr("own", len(WEAPONS), "1: the hero has the weapon"), arr("ownAb", len(SPELLS), "1: the hero has the ability"), arr("cId cBase cCd cRng cSpl cEvery cMul cCycle", len(WEAPONS)),
        arr("anI anS anX anY anA anB anW anV anF anT anL", FILM_N, "The films: image, its own script, place, first and last frame, frames for each, elevation, the frame now, frames until the next, times left"), arr("dpC", len(GADGETS), "Cooldown of each gadget"),
        arr("eType eHp eDmg eW eEs eAr eKind eFly", len(ROWS)), arr("rowOf", 228, "A unit type's row in the enemy lists"), arr("eliteOf", 228, "A unit type's elite"), arr("heavy", 228, "1: comes in small packs"),
        arr("pool", len(POOLS) * 10, "Pair of nights x 10 unit types"), arr("sp", 3, "The spell on each key: C, R, D"), arr("cd", 3, "Its cooldown"), arr("busy", 3, "Frames that the cast goes on"), arr("tkX tkY tkA tkB tkT", THROW_N, "Those that are thrown back: speed along x and y, 1 when it goes up, frames left"), arr("lv", len(WEAPONS), "wLv for the weapon in the hand, 0 for the others"), arr("walk", len(world["walk"]), "Where a unit can walk: 24 tiles a number"), arr("pow2", 24), arr("sW sE sCd sP", len(SPELLS)),
        arr("kU kW kSp kSpCd kSpLen kAddCd kAddN kAddU kDash kHunts kDive", len(BOSSES) + 1), arr("pX pY pKind pState", len(world["pois"])), arr("rX rY rK rA", len(world["rocks"])), arr("rUnit rN rEvery rAmount", len(ROCKS)),
        arr("mT mX mY", MARKS, "Shells that fall: frames left, and where"), arr("oX oY", BLASTS, "Where Overflow explodes in this cycle"), arr("raX raY", BLASTS, "Where a Zerg rises"), arr("igX igY", BLASTS, "Where fire spreads"), arr("rwX rwY rwH", REWIND, "Where the hero was, and the hit points, in the last 3 seconds"), arr("gX gY gOn gWake", 5), arr("nX nY nOn", len(world["nests"])), arr("joined", len(COMPANIONS)), arr("omOn", len(OMENS), "1: this omen is on for the coming night, or this one"), arr("tX tY", 12, "Arc Towers"), arr("score", 5, "Each player's score, for the corner board"), arr("show", 5, "The number in each player's corner: how far the goal is"), arr("scoreWas", 5), arr("faked", 5, "1: this computer took the slot for no human for a frame"), arr("node", len(world["nodes"]), "Spawn points"),
    ]))
    v.append(folder("Texts", [var(n, "text", size=s, initial="") for n, s in [("hud1", 220), ("statS", 460), ("newsT", 160), ("nw0", 160), ("nw1", 160), ("nw2", 160), ("hud2", 200), ("omT", 130), ("omenT", 130), ("pathT", 60), ("ofS", 8), ("deedT", 120), ("o1", 130), ("o2", 130), ("o3", 130), ("augT", 120), ("masT", 90), ("perkT", 130), ("bossT", 40), ("darkS", 160), ("dirT", 30), ("sightT", 180), ("leadT", 30), ("cornerT", 60), ("goalT", 180), ("midT", 180), ("mineS", 260)] + [("nameT%d" % i, 40) for i in range(len(HEROES))]]))
    return folder("Variables", v)
