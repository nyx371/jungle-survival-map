"""The game's content as rows. Add a row to add a weapon, an upgrade, an enemy, a rock or a structure."""

NIGHTS = 10

# --- Weapons ----------------------------------------------------------------------------------------------------
# id: an entry of weapons.dat that no unit of the game uses, so the triggers can change it while the game runs. like: the entry that it starts from.
# base: damage in tenths. cd: frames between two shots. rng: pixels. look: other weapons.dat fields.
WEAPONS = [
    dict(key="rail", name="Railgun Carbine", id=121, like=2, base=420, cd=38, rng=240, icon=324, look={"Weapon Type": 4},
         says="Long range. Every 5th shot is a heavy bolt: double damage.", special="Charged Shot", every=5, mul=200, shot={"flingy": 158, "behavior": 0, "explosionType": 1}),
    dict(key="riot", name="Flamethrower", id=119, like=25, base=96, cd=11, rng=96, icon=335,
         look={"Weapon Type": 3, "Weapon Behavior": 2, "Forward Offset": 0, "Inner Splash Range": 16, "Medium Splash Range": 28, "Outer Splash Range": 40},
         says="Short range. Hits all in its path. Kills give energy.", special="Ignite", every=4, mul=200,
         shot={"flingy": 172, "behavior": 2, "explosionType": 3, "splashInnerRadius": 32, "splashMiddleRadius": 56, "splashOuterRadius": 80}),
    dict(key="arc", name="Arc Laser", id=120, like=22, base=170, cd=20, rng=176, icon=345,
         look={"Forward Offset": 15},
         says="Spins up on one target, up to twice as fast. Its bolts jump to two more.", special="Chain Bolt"),
    dict(key="acid", name="Corrosive Laser", id=118, like=22, base=130, cd=15, rng=144, icon=347, look={"Weapon Type": 4, "Forward Offset": 15},
         says="Every 4th shot splashes. The target corrodes, and that heals you.", special="Residue", every=4, mul=200,
         shot={"flingy": 171, "behavior": 2, "explosionType": 3, "splashInnerRadius": 16, "splashMiddleRadius": 28, "splashOuterRadius": 44}),
    dict(key="storm", name="Storm Rifle", id=117, like=0, base=116, cd=8, rng=176, icon=323, look={"Explosion Type": 3, "Inner Splash Range": 12, "Medium Splash Range": 20, "Outer Splash Range": 32},
         says="Fast. Every 5th shot is a rocket that blows up a crowd.", special="Burst Fire", every=5, mul=300,
         shot={"flingy": 146, "behavior": 1, "explosionType": 3, "splashInnerRadius": 20, "splashMiddleRadius": 36, "splashOuterRadius": 56}),
    dict(key="demo", name="Demolition Rifle", id=124, like=2, base=300, cd=32, rng=205, icon=337,
         look={"Weapon Type": 3, "Target Flags": 3, "Explosion Type": 3, "Inner Splash Range": 20, "Medium Splash Range": 40, "Outer Splash Range": 60},
         says="Shells and napalm by turns, 4 seconds each. Kills can drop minerals.", special="Delayed Warhead", cycle=4, mul=45,
         shot={"flingy": 157, "behavior": 3, "removeAfter": 40, "explosionType": 3, "splashInnerRadius": 24, "splashMiddleRadius": 36, "splashOuterRadius": 52}),
    dict(key="twin", name="Twin-Spike Driver", id=123, like=7, base=230, cd=24, rng=176, icon=332,
         look={"Weapon Type": 4, "Target Flags": 3, "Explosion Type": 3, "Inner Splash Range": 12, "Medium Splash Range": 20, "Outer Splash Range": 32},
         says="Every 3rd shot is a laser: double damage. Hits make you faster.", special="Paired Round", every=3, mul=200,
         shot={"flingy": 148, "behavior": 0, "explosionType": 1}),
    dict(key="snare", name="Lockdown Snare Rifle", id=122, like=2, base=180, cd=20, rng=176, icon=354, look={"Weapon Type": 3, "Target Flags": 3},
         says="Hits slow; every 3rd slows all near. Slow ones take more damage.", special="Stasis Net", every=3, mul=175,
         shot={"flingy": 159, "behavior": 1, "explosionType": 3, "splashInnerRadius": 20, "splashMiddleRadius": 32, "splashOuterRadius": 48}),
]
START_WEAPONS = (4, 1, 0)
WEAPON_LABEL = [231, 241, 255, 256, 257, 258, 288, 293]        # game texts that name the weapons
# The special shot (every: each Nth shot, mul: its damage in percent, shot: the weapons.dat fields it changes) is a twin entry of the weapon in the hand,
# with the same name and icon (the player's t): the triggers point the hero at it for that one shot. cycle: seconds between the weapon and its twin, by turns, in place of every. A shot that flies keeps its own entry, so changing the twin back
# does not change a shot on its way. SPIN: what each shot at the same target takes off the cooldown, in percent of the speed, and how many times.
SPIN, SPIN_MAX = 20, 5
# What weapon levels open: at level 2, 4 and 7 each weapon gets an effect of its own (name, what it does). All of them stay. The effects are in "What a shot does", "Shots" and "Fire".
LEVELS = (2, 4, 7)
LEVEL_FX = dict(
    rail=[("Knockback", "each shot throws the target back"), ("Stagger", "1 shot in 5 stuns"), ("Skewer", "the heavy bolt goes on through all behind the target")],
    riot=[("Burning", "the flame sets enemies on fire, and it drains them"), ("Wildfire", "what dies on fire lights all near it"), ("White heat", "fire drains three times as much, and slows")],
    arc=[("Static shock", "1 shot in 8 stuns"), ("Long arc", "the bolts jump to five, and farther"), ("Overload", "at full spin every 4th shot blasts all near back")],
    acid=[("Slime", "the target is slowed"), ("Melted armor", "slowed enemies take 30% more"), ("Burst", "what dies corroded splashes acid on all near it")],
    storm=[("Concussion", "1 shot in 12 stuns"), ("Blast wave", "the rocket throws a crowd back"), ("Firebomb", "the rocket sets a crowd on fire")],
    demo=[("Shock wave", "shells throw a crowd back"), ("Sticky napalm", "napalm sets a crowd on fire"), ("Shell shock", "1 shell in 3 stuns a crowd")],
    twin=[("Recoil", "the laser throws the target back"), ("Pinned", "every 2nd laser stuns"), ("Run through", "spikes go on through all behind the target")],
    snare=[("Hold", "every 3rd shot stuns the target"), ("Weak spot", "slowed enemies take twice the extra damage"), ("Lockdown", "every 3rd shot stuns a crowd")],
)
STUN_T, STUN_GAP = 3, 24            # how long a stun of a shot lasts, in 8 frames; frames between two stuns by chance, so a fast weapon does not hold one enemy for ever
THROW_T, THROW, THROW_N = 6, 2000, 10       # a throw: frames, 1/256 pixels a frame (47 pixels in all; an elite goes half as far), and how many at one time
FLAMES, FLAMES_N, FLAMES_T = 450, 6, 6      # the fire on a burning enemy: a picture (a small flame of a burning building), how many of them, frames that each stays

# --- Abilities --------------------------------------------------------------------------------------------------
# slot 0: the special of the weapon in the hand (Q). slot 1: the ability that is equipped (W). slot 2: Stun (E).
# cast: "unit" and "point" show the target cursor; "now" is instant. pct: damage in percent of the ability power.
SPELLS = [
    dict(slot=0, name="Charged Shot", says="One heavy shot at one enemy", id=30, energy=35, cd=8, pct=900, cast="unit", icon=251, look={"Graphics": 158, "Weapon Behavior": 0, "Explosion Type": 1}),
    dict(slot=0, name="Ignite", says="Sets the ground on fire for 3 seconds", id=127, energy=30, cd=8, pct=150, cast="point", icon=245,
         look={"Graphics": 157, "Weapon Behavior": 3, "Remove After": 60, "Explosion Type": 3, "Inner Splash Range": 40, "Medium Splash Range": 56, "Outer Splash Range": 76, "Maximum Range": 176}),
    dict(slot=0, name="Chain Bolt", says="A bolt that jumps to three enemies", id=125, energy=25, cd=5, pct=650, cast="unit", icon=281, look={"Graphics": 165, "Weapon Behavior": 7, "Explosion Type": 1}),
    dict(slot=0, name="Residue", says="Acid that eats the hit points of all in the area", id=60, energy=35, cd=10, pct=2600, cast="point", icon=265, look={"Graphics": 168, "Weapon Behavior": 4, "Explosion Type": 11}),
    dict(slot=0, name="Burst Fire", says="Three times the fire rate for 3 seconds", id=130, energy=25, cd=9, pct=0, cast="now", icon=237),
    dict(slot=0, name="Delayed Warhead", says="One slow shell with a very large blast", id=126, energy=45, cd=11, pct=1500, cast="point", icon=311,
         look={"Graphics": 159, "Weapon Behavior": 0, "Explosion Type": 3, "Inner Splash Range": 64, "Medium Splash Range": 104, "Outer Splash Range": 144}),
    dict(slot=0, name="Paired Round", says="Two spikes through one enemy and all near it", id=128, energy=20, cd=5, pct=620, cast="unit", icon=380,
         look={"Graphics": 145, "Weapon Behavior": 0, "Explosion Type": 3, "Inner Splash Range": 32, "Medium Splash Range": 52, "Outer Splash Range": 76}),
    dict(slot=0, name="Stasis Net", says="Stops all living things in the area", id=58, energy=30, cd=9, pct=0, cast="point", icon=267, look={"Graphics": 172, "Weapon Behavior": 4, "Explosion Type": 22}),
    dict(slot=1, name="Kinetic Barrier", says="A shield that takes a lot of damage", id=130, energy=50, cd=24, pct=0, cast="now", icon=247),
    dict(slot=1, name="Emergency Medburst", says="Heals you and your companions by half", id=130, energy=50, cd=26, pct=0, cast="now", icon=383),
    dict(slot=1, name="Overclock Sprint", says="Double fire rate and more speed for 6 seconds", id=130, energy=50, cd=22, pct=0, cast="now", icon=237),
    dict(slot=1, name="Shock Pulse", says="A blast all around you", id=33, energy=50, cd=14, pct=620, cast="here", icon=241,
         look={"Graphics": 156, "Weapon Behavior": 4, "Explosion Type": 3, "Inner Splash Range": 80, "Medium Splash Range": 120, "Outer Splash Range": 160}),
    dict(slot=1, name="Orbital Spike", says="A strike from orbit that burns an area", id=84, energy=50, cd=26, pct=300, cast="point", icon=275,
         look={"Graphics": 157, "Weapon Behavior": 3, "Remove After": 60, "Explosion Type": 3, "Inner Splash Range": 72, "Medium Splash Range": 104, "Outer Splash Range": 136}),
    dict(slot=1, name="Toxic Cloud", says="A cloud that hurts enemies and stops their attacks for 7 seconds", id=101, energy=50, cd=20, pct=0, cast="point", icon=285, look=None),
    dict(slot=1, name="Rewind", says="Puts you back where you were 3 seconds ago, with the hit points you had", id=130, energy=45, cd=24, pct=0, cast="now", icon=255),
    dict(slot=1, name="Blink Strike", says="Jumps to a point and strikes all who stand there", id=89, energy=45, cd=13, pct=560, cast="point", icon=379,
         look={"Graphics": 156, "Weapon Behavior": 4, "Explosion Type": 3, "Inner Splash Range": 56, "Medium Splash Range": 84, "Outer Splash Range": 112}),
    dict(slot=2, name="Stun", says="Stops all living things in the area. Use it to hunt critters", id=108, energy=20, cd=10, pct=0, cast="point", icon=240, look={"Graphics": 172, "Weapon Behavior": 4, "Explosion Type": 22}),
]
SPELL = {w["name"]: i for i, w in enumerate(SPELLS)}
ABILITIES = [i for i, w in enumerate(SPELLS) if w["slot"] == 1]
# Orders of the game that the spells use, and the technology that pays for each: slot, cast -> order, technology.
CASTS = {(0, "unit"): (113, 8), (0, "point"): (122, 2), (1, "point"): (142, 19), (2, "point"): (146, 17)}
SLOT_KEYS = "QWE"

# --- The draft --------------------------------------------------------------------------------------------------
# key, name, what it says, most stacks, icon of the command card
AUGMENTS = [
    ("dmg", "Kinetic Rounds", "+15% weapon damage", 8, 288),
    ("rate", "Trigger Servos", "+10% fire rate", 6, 238),
    ("range", "Long Barrel", "+24 range", 4, 290),
    ("boom", "Volatile Rounds", "shots splash, +14 radius", 4, 287),
    ("vita", "Vitality", "+30 hit points, full heal", 8, 283),
    ("plate", "Plating", "+1 armor and +20 shields", 8, 292),
    ("move", "Mobility", "+8% speed", 5, 307),
    ("vision", "Night Vision", "+2 sight, and the dark fills you more slowly", 3, 372),
    ("harv", "Harvest Efficiency", "+25% minerals from rocks, and faster", 5, 234),
    ("ess", "Essence Yield", "+20% essence", 5, 256),
    ("comp", "Companion Support", "companions, turrets +30% damage, companions +30% health", 5, 379),
    ("siphon", "Siphon Rounds", "each shot heals you", 5, 250),
    ("static", "Static Field", "damage to you burns all near you", 5, 277),
    ("over", "Overflow", "kills explode", 5, 285),
    ("momen", "Momentum", "+12% damage while you move and just after", 5, 237),
    ("scav", "Scavenger's Instinct", "kills drop minerals", 5, 232),
    ("adren", "Adrenal Surge", "under half health: +20% damage and fire rate", 4, 287),
    ("amp", "Psi Amplifier", "+20% ability damage", 6, 275),
    ("flux", "Flux Capacitor", "faster energy and cooldowns", 5, 384),
    # What a shot does, and where you fight: these make a build.
    ("crit", "Hollow Points", "+8% chance of 2.5 times the damage", 5, 324),
    ("burn", "Incendiary Rounds", "shots set the target on fire for 3 seconds", 5, 245),
    ("chill", "Cryo Rounds", "shots slow, and 6% of them freeze the target", 4, 267),
    ("chain", "Arc Rounds", "every 4th shot jumps to one more enemy", 4, 281),
    ("exec", "Executioner", "enemies under 7% health die at your shot", 4, 311),
    ("raise", "Parasite Rounds", "7% of your kills rise and fight for you", 5, 260),
    ("shade", "Night Stalker", "+15% damage while you are in the dark", 5, 372),
    ("home", "Home Guard", "+12% damage while you are in a light", 5, 282),
    ("ambush", "Ambush", "+35% damage to enemies nobody has hurt yet", 4, 380),
    ("giant", "Giant Slayer", "+20% damage to elites and bosses", 4, 288),
    ("zeal", "Zealotry", "Wrath of Aiur needs 12% fewer kills", 4, 294),
    ("magnet", "Orb Magnet", "orbs come 20% sooner, and you catch them from farther", 3, 249),
]
NORMAL = len(AUGMENTS)
MASTER_AT = 3       # the third of an upgrade opens its mastery:
MASTERY = {**dict(
    dmg="1 shot in 10 stuns", rate="every 10th shot throws the target back", range="+20% damage to enemies far from you", boom="every 4th shot throws a crowd back",
    vita="each kill heals you a little", plate="nothing slows you", move="Speed (X) lasts 2 seconds longer", vision="+15% damage by night",
    harv="a clean strike gives gas too", ess="elites and bosses give double", comp="they heal faster", siphon="every 5th shot gives energy",
    static="and stuns some of them", over="explosions set fire to a crowd", momen="1 shot in 4 on the move throws back", scav="and gas too",
    adren="and you run 20% faster", amp="each ability heals you", flux="kills give energy", crit="criticals throw the target back",
    burn="fire burns twice as long", chill="a freeze takes all near it", chain="some jumps stun", exec="an execution throws all near it back",
    shade="in the dark 1 shot in 8 stuns", home="in a light your shots set fire", ambush="a first shot stuns",
    giant="your shots slow elites and bosses", zeal="Wrath stuns all that live", magnet="orbs heal twice as much",
), "raise": "they live 10 seconds longer"}
assert set(MASTERY) == {a[0] for a in AUGMENTS}
# Legends: they change how the hero plays. One of each, and only now and then: see LEGEND_NIGHTS, and each boss leaves one.
AUGMENTS += [
    ("storm", "LEGEND Stormcaller", "a shell that just misses you strikes all near you with lightning", 1, 281),
    ("hound", "LEGEND Bloodhound", "Fury lasts twice as long, and a hit does not end it", 1, 285),
    ("engine", "LEGEND Orb Engine", "orbs come twice as often, and Overdrive lasts 14 seconds", 1, 249),
    ("layer", "LEGEND Minelayer", "you leave a stun mine where a shell just missed you", 1, 260),
    ("glass", "LEGEND Glass Cannon", "+60% damage, but a third less health", 1, 311),
    ("mirror", "LEGEND Shell Mirror", "shells hurt the Zerg twice as much, in a larger ring", 1, 247),
    ("stand", "LEGEND Last Stand", "under half health: kills heal you, and you shoot 30% faster", 1, 383),
    ("echo", "LEGEND Echo Rounds", "every 3rd shot hits all enemies around the target", 1, 324),
    ("reaper", "LEGEND Reaper", "+10% critical hits, and each one blows up around the target", 1, 337),
    ("soul", "LEGEND Soul Eater", "every 60 kills make you 5% stronger, for good", 1, 285),
    ("thunder", "LEGEND Thunder Step", "Speed (X) strikes all near you, and you run through them", 1, 237),
    ("brood", "LEGEND Broodmother", "+10% of your kills rise, and they rise as Hydralisks", 1, 260),
    ("sun", "LEGEND Second Sun", "the Beacon can flare again every night", 1, 247),
]
LEGENDS_END = len(AUGMENTS)
# Weapon levels, weapons and abilities are cards of the draft too: nothing of them is for sale. Minerals and gas pay for a look at three others (REROLL).
CARD_TUNE = len(AUGMENTS)
LEVEL_UP, LEVEL_TOP = 20, 10        # what a weapon level adds, in percent of the plain damage, and the last level
AUGMENTS += [("tune", "Weapon level", "+%d%% damage with every weapon" % LEVEL_UP, LEVEL_TOP, 288)]
CARD_WEAPON = len(AUGMENTS)
AUGMENTS += [("w_" + w["key"], "WEAPON " + w["name"], w["says"].rstrip("."), 1, w["icon"]) for w in WEAPONS]
CARD_ABILITY = len(AUGMENTS)
AUGMENTS += [("a_%d" % i, "ABILITY " + SPELLS[i]["name"], SPELLS[i]["says"], 1, SPELLS[i]["icon"]) for i in ABILITIES]
# Chances in percent. The first card makes what you have stronger: a weapon level, else an upgrade that you have begun. The third is something new: a weapon or an ability,
# more often while you have no ability; else an upgrade.
TUNE_CHANCE, NEW_CHANCE, FIRST_ABILITY = 50, 40, 75
REROLL = (10, 8)                    # minerals and gas for three others; as much more each time, until a card is kept
LEGEND_NIGHTS = (1, 3, 6, 8)        # dawns that bring a legend
AUG = {a[0]: i for i, a in enumerate(AUGMENTS)}
SYN_AT = 2          # two of each open a synergy
SYNERGIES = [
    ("Stormheart", "static", "over", "Static Field and Overflow do double damage"),
    ("Blood Engine", "siphon", "adren", "Siphon Rounds heal three times as much under half health"),
    ("Slipstream", "move", "momen", "Speed is ready twice as fast"),
    ("Gold Rush", "harv", "scav", "mining also gives essence"),
    ("Overcharge", "amp", "flux", "abilities cost a third less energy"),
    ("Pack Leader", "comp", "vita", "companion and turret kills give all their essence"),
    ("Firestorm", "burn", "chain", "an enemy that dies on fire sets fire to all near it"),
    ("Shatter", "chill", "exec", "a frozen enemy dies under a third of its health"),
    ("Night Terror", "shade", "crit", "in the dark you hit critically twice as often"),
    ("Hive Mind", "raise", "ess", "the Zerg you raise live twice as long, and more of them can"),
    ("Sunguard", "home", "plate", "in a light you heal three times as fast"),
    ("First Blood", "ambush", "momen", "a first shot that kills gives energy"),
]
SYN = {s[0]: i for i, s in enumerate(SYNERGIES)}

# --- Enemies ----------------------------------------------------------------------------------------------------
# Each family has four names, one for each tier: black, brown, orange, red. An elite is one tier up.
# hp, dmg: on the first night. w: its weapons.dat entry. es: essence. cd: frames between two attacks (None: as in the game)
TIER_NAMES = ("Black", "Brown", "Orange", "Red")
TIER_OF_NIGHT = [1, 1, 2, 2, 2, 3, 3, 3, 4, 4]
ENEMIES = [
    dict(u=40, key="broodling", names=("Hatchling", "Skulker", "Frenzy", "Berserker"), hp=20, dmg=3, w=42, cd=15, es=1, ar=0),
    dict(u=37, key="zergling", names=("Skitter", "Chaser", "Ripper", "Slasher"), hp=34, dmg=4, w=35, cd=13, es=2, ar=0),
    dict(u=38, key="hydralisk", names=("Spitter", "Piercer", "Needler", "Lancer"), hp=56, dmg=6, w=38, cd=18, es=4, ar=0),
    dict(u=41, key="drone", names=("Forager", "Gnawer", "Stripper", "Ravager"), hp=44, dmg=11, w=43, cd=24, es=3, ar=0),
    dict(u=103, key="lurker", names=("Burrower", "Trapper", "Impaler", "Skewer"), hp=105, dmg=11, w=109, cd=40, es=8, ar=1),
    dict(u=45, key="queen", names=("Matron", "Warden", "Hexer", "Oracle"), hp=95, dmg=0, w=130, cd=None, es=8, ar=0, fly=1),
    dict(u=43, key="mutalisk", names=("Wing", "Skirmisher", "Razorwing", "Stormwing"), hp=62, dmg=6, w=48, cd=30, es=5, ar=0, fly=1),
    dict(u=44, key="guardian", names=("Siegewing", "Bulwark", "Shellwing", "Dreadwing"), hp=120, dmg=12, w=46, cd=30, es=9, ar=1, fly=1),
    dict(u=46, key="defiler", names=("Bloater", "Gorger", "Plaguebearer", "Pestilence"), hp=78, dmg=0, w=130, cd=None, es=7, ar=0),
    dict(u=39, key="ultralisk", names=("Crusher", "Juggernaut", "Mauler", "Behemoth"), hp=320, dmg=15, w=40, cd=15, es=16, ar=2),
    dict(u=42, key="carrier", names=("Carrier", "Hauler", "Broodbarge", "Hiveship"), hp=130, dmg=0, w=130, cd=None, es=14, ar=0, fly=1),
]
# trait: 1 swift, 3 regenerates, 5 bursts
ELITES = [
    dict(of=37, u=54, w=36, cd=11, trait=1),
    dict(of=38, u=53, w=39, cd=16, trait=3),
    dict(of=43, u=55, w=49, cd=26, trait=1),
    dict(of=46, u=52, w=130, cd=None, trait=5),
]
ELITE_HP, ELITE_DMG, ELITE_ES = 4, 1.5, 4
NEST = dict(u=143, key="larva", names=("Spawnling nest", "Clutchling nest", "Molter nest", "Broodwell"), hp=240, dmg=0, w=130, es=20, ar=1)
# It comes for a hero who is in the dark at night, and goes when the hero is in a light again.
# What each enemy says, from units.dat ("What" sounds, else "Yes") and sfxdata.tbl: it is heard when they come near.
VOICES = {
    40: ["Zerg\\BROODLING\\ZBrWht0%d.WAV" % i for i in range(4)], 37: ["Zerg\\Zergling\\ZZeWht0%d.WAV" % i for i in range(4)], 38: ["Zerg\\Hydra\\ZHyWht0%d.WAV" % i for i in range(3)],
    41: ["Zerg\\DRONE\\ZDrWht0%d.WAV" % i for i in range(5)], 103: ["Zerg\\LURKER\\ZLuWht0%d.WAV" % i for i in range(4)], 45: ["Zerg\\Queen\\ZQuWht0%d.WAV" % i for i in range(4)],
    43: ["Zerg\\Mutalid\\ZMuWht0%d.WAV" % i for i in range(4)], 44: ["Zerg\\Guardian\\ZGuWht0%d.WAV" % i for i in range(4)], 46: ["Zerg\\DEFILER\\ZDeWht0%d.WAV" % i for i in range(3)],
    39: ["Zerg\\Ultra\\ZUlYes0%d.WAV" % i for i in range(4)], 54: ["Zerg\\Zergling\\ZZeWht0%d.WAV" % i for i in range(4)], 53: ["Zerg\\Hydra\\ZHyWht0%d.WAV" % i for i in range(3)],
    55: ["Zerg\\Mutalid\\ZMuWht0%d.WAV" % i for i in range(4)], 52: ["Zerg\\DEFILER\\ZDeWht0%d.WAV" % i for i in range(3)], 74: ["Protoss\\DARKTEMPLAR\\PDTWht0%d.WAV" % i for i in range(4)], 65: ["Protoss\\ZEALOT\\PZeYes0%d.WAV" % i for i in range(4)], 66: ["Protoss\\DRAGOON\\PDrYes0%d.WAV" % i for i in range(4)], 42: ["Zerg\\OVERLORD\\ZOvWht0%d.WAV" % i for i in range(4)],
}
STALKER = dict(u=74, key="stalker", name="Tal'darim Stalker", hp=70, dmg=11, w=86, cd=30, es=12, ar=1, night=4, every=13, most=3)
# The Tal'darim who come with the horde: in a raid (OMENS), and a few of them from night TALDARIM_FROM on.
TALDARIM = [dict(u=65, key="zealot", name="Tal'darim Zealot", hp=95, dmg=6, w=64, cd=22, es=7, ar=1), dict(u=66, key="dragoon", name="Tal'darim Dragoon", hp=110, dmg=12, w=66, cd=30, es=9, ar=1)]
ZEALOT, DRAGOON = [e["u"] for e in TALDARIM]
TALDARIM_FROM = 6
BROOD, LING, HYDRA, DRONE, LURKER, QUEEN, MUTA, GUARD, DEFILER, ULTRA, LORD = [e["u"] for e in ENEMIES]
# Which enemies come, by pairs of nights: 10 places each.
POOLS = [
    [LING, LING, LING, LING, LING, BROOD, BROOD, BROOD, HYDRA, DRONE],
    [LING, LING, LING, BROOD, HYDRA, HYDRA, HYDRA, DRONE, DRONE, MUTA],
    [LING, LING, HYDRA, HYDRA, HYDRA, MUTA, MUTA, LURKER, DRONE, DEFILER],
    [LING, HYDRA, HYDRA, MUTA, GUARD, LURKER, LURKER, QUEEN, DEFILER, ULTRA],
    [LING, LING, HYDRA, HYDRA, MUTA, GUARD, LURKER, QUEEN, DEFILER, ULTRA],
]
HEAVY = (LURKER, QUEEN, GUARD, DEFILER, ULTRA)      # they come in small packs

# A boss changes its weapon every sp_cd frames for sp_len frames. add_*: the units that it calls. dive: it flies over the walls and turrets to its target.
BOSSES = [
    dict(night=4, u=48, name="The Crushing One", w=41, hp=2600, dmg=26, es=90, ar=3, sp=91, sp_dmg=16, sp_cd=170, sp_len=30,
         sp_look={"Graphics": 157, "Weapon Behavior": 3, "Remove After": 60, "Explosion Type": 3, "Inner Splash Range": 48, "Medium Splash Range": 64, "Outer Splash Range": 80, "Maximum Range": 224, "Weapon Cooldown": 30},
         add_cd=420, add_n=3, add_u=LING, dash=0, hunts=0, says="The trees are falling, one by one, in a line. The line points at the Beacon."),
    dict(night=7, u=56, name="The Sky Mother", w=47, hp=2300, dmg=15, es=120, ar=2, sp=92, sp_dmg=22, sp_cd=170, sp_len=60, fly=1,
         sp_look={"Graphics": 154, "Weapon Behavior": 0, "Explosion Type": 3, "Inner Splash Range": 24, "Medium Splash Range": 48, "Outer Splash Range": 72, "Maximum Range": 288, "Weapon Cooldown": 22},
         add_cd=360, add_n=3, add_u=MUTA, dash=0, hunts=0, dive=1, says="Something covers the stars. It has a brood, and it is bringing them."),
    dict(night=10, u=76, name="The Xava'tor", w=71, hp=16150, dmg=32, es=0, ar=3, sp=94, sp_dmg=44, sp_cd=140, sp_len=60,
         sp_look={"Graphics": 166, "Weapon Behavior": 0, "Explosion Type": 3, "Inner Splash Range": 24, "Medium Splash Range": 48, "Outer Splash Range": 72, "Maximum Range": 256, "Weapon Cooldown": 18},
         add_cd=340, add_n=4, add_u=HYDRA, dash=1, hunts=1, says="THE XAVA'TOR: YOU BROUGHT A LIGHT TO THIS PLACE. I HAVE COME TO PUT IT OUT."),
    # alt: it comes in place of the one above for the same night, in half of the games.
    dict(night=4, alt=1, u=51, name="The Pale Queen", w=37, hp=2300, dmg=24, es=90, ar=2, sp=87, sp_dmg=15, sp_cd=170, sp_len=48,
         sp_look={"Graphics": 166, "Weapon Behavior": 0, "Explosion Type": 3, "Inner Splash Range": 24, "Medium Splash Range": 40, "Outer Splash Range": 60, "Maximum Range": 224, "Weapon Cooldown": 16},
         add_cd=300, add_n=4, add_u=BROOD, dash=1, hunts=1, says="The Pale Queen: They were mine before they were nobody's. Give me your light, little ghost."),
    dict(night=7, alt=1, u=86, name="The Veil", w=78, hp=2200, dmg=17, es=120, ar=2, sp=88, sp_dmg=22, sp_cd=170, sp_len=60, fly=1,
         sp_look={"Graphics": 154, "Weapon Behavior": 0, "Explosion Type": 3, "Inner Splash Range": 24, "Medium Splash Range": 48, "Outer Splash Range": 72, "Maximum Range": 288, "Weapon Cooldown": 22},
         add_cd=330, add_n=2, add_u=ZEALOT, dash=0, hunts=0, dive=1, says="The stars go out one by one. A Tal'darim ship, and what flies under it can not be seen by your guns."),
]
# How hard the game is: name, the horde's hit points and damage in percent, what the player reads.
THREATS = [("Easy", 75, 75, "The horde has a quarter less health and bite"), ("Normal", 100, 100, "The game as it is meant to be"), ("Nightmare", 135, 125, "A third more health, a quarter more bite")]

# --- Effects and gadgets (effects.py) ---------------------------------------------------------------------------
# Effects that end by themselves (images.dat): any image whose script ends will do. Name -> image.
FX = dict(bigblood=41, gore=230, spark=213, small=332, boom=333, crush=444, fire=544, acid=963, plasma=512, vortex=391, spores=510, hit=530, bolt=550, bolt2=552, ice=364, star=545, cloud=557, twinkle=967, purple=973)
# (Not 519, 520, 531, 548 or 985: their scripts deal the damage of a shot, and there is none: the game crashes.)
# Pictures to play frame by frame. Name -> image, how many frames it has (17 at most: a frame is a direction of a unit), and its own script.
FILMS = dict(vortex=(391, 11, 305), blast=(215, 14, 144), fire=(544, 14, 315))
FILM_N = 5                                    # films at one time
# Unit types that nothing else on the map uses: the sweep that makes an effect, the picture of a frame, the emitter, the hidden Carrier, its Interceptors, the gun.
SWEEP, FRAME, EMITTER, CARRIER, INTERCEPTOR = 33, 71, 84, 72, 73
# The Flamethrower: the Firebat's flame. The game draws it only from the Firebat's own script, so a picture unit (FRAME) that faces the way the hero does plays it, with its own script.
# FLAME_T: frames that it stays, by the unit's own timer. It has 10 pictures, and when its script ends before the unit is gone, the game crashes. FLAME_REACH: how far one flame goes, in pixels.
FLAME_IMAGE, FLAME_T, FLAME_REACH = 421, 7, 104
# What the Ghost loses when something hurts it: a few small drops at its feet, under it (a Ghost has elevation 4), by turns. Their scripts go round for ever, so the unit's timer ends them.
DROPS, DROPS_LEVEL, DROPS_T, DROPS_EVERY = (461, 465), 2, 16, 24
GUN_UNITS = (57, 78, 80, 87)                  # the hidden guns, a type each so that a trigger can move the one it means: they fire by turns
FRAME_SPRITE, EMITTER_SPRITE, EMITTER_IMAGE, EMITTER_SCRIPT = 188, 202, 394, 217
FRAME_IMAGE = 130                             # the sprite's own image, put back after each use: the Veil (86) has the same sprite, and one made with a flame for a body crashes the game when the flame ends
CARRIER_IMAGE, REVEALER_IMAGE, HIDE_SCRIPT = 506, 582, 76     # the script draws nothing
HOLD_SCRIPT = 215                             # shows frame 0 and waits for ever
# The missiles of the gun: id: a weapons.dat entry, order: the spell order that fires it (each has its own, so two kinds can fly at once), pct: damage in percent of the ability power.
GUNS = [
    dict(name="Rocket", id=112, order=180, pct=130, look={"Graphics": 146, "Explosion Type": 3, "Inner Splash Range": 24, "Medium Splash Range": 40, "Outer Splash Range": 56}),
    dict(name="Antimatter", id=113, order=181, pct=170, look={"Graphics": 154, "Explosion Type": 3, "Inner Splash Range": 24, "Medium Splash Range": 40, "Outer Splash Range": 56}),
    dict(name="Spores", id=114, order=185, pct=130, look={"Graphics": 166, "Explosion Type": 3, "Inner Splash Range": 24, "Medium Splash Range": 40, "Outer Splash Range": 56}),
]
INTERCEPTORS, CARRY_T, INTERCEPTOR_WEAPON, INTERCEPTOR_PCT = 6, 14, 79, 30     # how many, seconds, their weapon, its damage in percent of the ability power
EMIT_T = 240                                  # frames that the emitter lives: the timer of a Broodling
PULL_ON, PULL_OFF = 30, 26                    # the pull comes in beats: frames at full strength, frames at two fifths
PULL_R, PULL, PULL_LESS = 300, 2300, 3        # reach of the pull; its speed at the emitter (1/256 pixel a frame: a Zergling walks 1400), and what each pixel of distance takes off
BARRAGE_T = 3
GADGETS = [
    dict(key="emitter", name="Psi emitter", energy=40, cd=22, icon=219, says="Drags the Zerg near it to it for 10 seconds, then falls in on itself"),
    dict(key="interceptors", name="Interceptors", energy=50, cd=30, icon=73, says="%d Interceptors fight for you for %d seconds" % (INTERCEPTORS, CARRY_T)),
    dict(key="barrage", name="Missile barrage", energy=35, cd=14, icon=337, says="Rockets, antimatter and spores each at another enemy near you, for %d seconds" % BARRAGE_T),
]

# --- Resource nodes ---------------------------------------------------------------------------------------------
# All of them are mineral fields to the game (NODE), with the picture of a doodad, and all give minerals: what differs is how much.
# u: the carried thing of the game that is made, with a new picture, and then becomes a mineral field. images: its pictures.
# n: minerals each time. every: frames for it. amount: how many times. sound: of the work. rich: what the player reads.
NODE = 176
ROCKS = [
    dict(name="Bush", rich="poor", u=220, images=(618, 620, 622), n=6, every=48, amount=10, sound="grass"),
    dict(name="Tree", rich="low", u=221, images=(632, 634, 636), n=12, every=48, amount=12, sound="wood"),
    dict(name="Rock", rich="fair", u=222, images=(654, 655), n=22, every=60, amount=12, sound="stone"),
    dict(name="Ore Vein", rich="good", u=223, images=(649, 650, 651), n=42, every=72, amount=10, sound="stone"),
    dict(name="Crystal", rich="rich", u=224, images=(607, 608), n=70, every=84, amount=8, sound="stone"),
    dict(name="Magma Rock", rich="very rich, but it burns", u=225, images=(600,), n=96, every=84, amount=8, sound="stone"),
]
CHOP = 17               # frames between two sounds of the work
MINE_REACH = 300        # when a node is empty, the Ghost goes on with the next one this near

# --- Structures --------------------------------------------------------------------------------------------------
# key, unit type, name, minerals, gas, most, icon, what it says, hit points
STRUCTURES = [
    ("lamp", 156, "Light Pylon", 30, 0, 8, 282, "Light: you heal here at night, and the dark does not fill you", 160),
    ("wall", 109, "Barricade", 20, 0, 16, 282, "Stops the horde for a time", 450),
    ("regen", 172, "Regen Station", 70, 20, 3, 282, "Heals you and your companions near it, day and night", 220),
    ("mine", 13, "Plant Stun Mine", 25, 0, 14, 260, "Burrows. Blows up in a maelstrom when an enemy walks over it, or after 60 seconds", 20),
    ("refinery", 123, "Refinery", 90, 0, 3, 282, "Makes gas out of minerals: go to one and refine", 420),
]
LAMP, WALL, REGEN, MINE, REFINERY = [s[1] for s in STRUCTURES]
# Add-ons, built on their own and not on a building: the Ghost places one and builds it, as an SCV does, and it is the player's. Each does one thing.
# Same fields as STRUCTURES; "most" is not checked (the game builds them), the icon is the unit's (the trap has none: the Missile Turret's).
ADDONS = [
    ("scanner", 107, "Comsat Station", 60, 20, 1, 107, "Select it and scan (S): it finds the nearest place not yet searched. New ones come each day", 300),
    ("shop", 120, "Machine Shop", 60, 10, 1, 120, "Select it and upgrade: buildings (B), your suit (A)", 300),
    ("silo", 108, "Nuclear Silo", 120, 60, 1, 108, "Select it and arm a nuke (N). Then the Ghost launches it", 400),
    ("mill", 118, "Refinery", 50, 0, 1, 118, "Select it and convert (R): %d minerals become %d gas", 300),
    ("tower", 115, "Med Tower", 50, 10, 1, 115, "Right-click it to go in: it heals you while a Heal trains. You come out when you are whole, or when you cancel the Heal", 300),
    ("decoy", 117, "Covert Ops", 60, 20, 1, 117, "At night it calls the Zerg near it away from the Beacon", 700),
    ("trap", 209, "Floor Gun Trap", 70, 20, 1, 249, "Hides in the ground and comes up to shoot the Zerg that come near", 320),
    ("turret", 124, "Missile Turret", 80, 15, 1, 124, "Shoots far, but only what flies", 340),
    ("arc", 112, "Arc Tower", 110, 45, 1, 112, "Lightning strikes up to four Zerg near it, again and again", 400),
    ("barracks", 111, "Barracks", 100, 20, 1, 111, "Trains militia (M) that fight where you send them. You can lead 4", 600),
]
SCANNER, SHOP, SILO, MILL, TOWER, DECOY, TRAP, TURRET, ARC, BARRACKS = [s[1] for s in ADDONS]
# 1 while one stands: a loop over the units sets them. There can be many of each.
ADDON_VAR = dict(zip([s[0] for s in ADDONS], ("aScan", "aShop", "aSilo", "aMill", "aTower", "aDecoy", "aTrap", "aTurret", "aArc", "aBarr")))
BUILDS = STRUCTURES + ADDONS
# Gas is made, not found: a Refinery trains a load (minerals in, the time it takes), and when it is done the load goes and the gas comes.
REFINE_M, REFINE_E, REFINE_T = 40, 30, 20
ADDONS[3] = ADDONS[3][:7] + (ADDONS[3][7] % (REFINE_M, REFINE_E), ADDONS[3][8])
# What the build menu (D) offers: the silo is kept, but hidden for now. The ones that fight are on a card of their own (Defenses).
DEFENSES = [s for s in ADDONS if s[0] in ("trap", "turret", "arc", "barracks")]
BUILD_ADDONS = [s for s in ADDONS if s[0] != "silo" and s not in DEFENSES]
ARC_R, ARC_EVERY, ARC_HITS = 230, 36, 4         # reach of the Arc Tower, frames between two strikes, how many it hits
AIR_WEAPON = 97                                 # the Missile Turret's
MILITIA, MILITIA_WEAPON, MILITIA_COST, MILITIA_MOST = 0, 110, (45, 0, 12), 4        # minerals, gas, seconds
# A scan and a load of gas are made as units are: the Comsat or the Refinery trains one (minerals, gas, seconds), the triggers take it away when it is done and act.
SCAN, PROCESS = (40, 10, 12), (REFINE_M, 0, REFINE_T)
SCAN_UNIT, PROCESS_UNIT = 9, 68           # a Science Vessel and an Archon: never in the game otherwise. The queue shows a unit by its own icon: a load of gas is a glowing ball (only types up to 105 can be trained)
STAND_IN = 66                             # the Archon takes over all of a Dragoon, so it trains and comes out as a unit does
# What the Machine Shop trains, each with a cost that grows by half with each level: key, unit (none is in the game otherwise), variable, name, key of the card, icon, what it says.
UPGRADES = [("wall", 32, "upWall", "Plating", "B", 109, "+20% hit points for all you build, and mends it"),
            ("suit", 8, "upSuit", "Power suit", "A", 1, "+1 armor and +15 hit points for you")]
# What the levels of the two, and of the feeding of the Beacon, open: at which level, what it says.
MORE_FX = dict(wall=[(3, "All you build mends itself"), (5, "Traps, turrets and towers hit 30% harder")],
               suit=[(3, "Hurt under half health, the suit throws all near you back and stuns them"), (5, "You heal all the time, also in a fight")],
               fed=[(3, "The Beacon's light slows the Zerg in it"), (6, "The Beacon's light sets the Zerg on fire")])
SUIT_GAP = 8                                  # seconds between two throws of the suit
UP_COST = (60, 25, 20)                        # minerals, gas, seconds
NUKE, NUKE_COST = 14, (200, 120, 45)
HEAL_UNIT, HEAL_TIME, HEAL_RATE = 3, 60, 4      # what the Med Tower trains while the Ghost is in it (no unit of the game otherwise); seconds; % of the hit points each half second
PLACE_EVERY = 40                              # seconds of day between two new places to search
ADDON_TIME = 15                               # seconds the Ghost builds an add-on
DECOY_R = 480                                 # reach of the decoy
TURRET_WEAPON = 96
# A stun mine: a Spider Mine that stays where it is put. An enemy on the ground that walks over it sets it off, and the enemies there stop for a while. It goes off by itself after MINE_LIFE seconds.
MINE_R, MINE_LIFE, MINE_WEAPON = 30, 60, 6        # reach in pixels, seconds before it goes off by itself, its weapon (the Spider Mine's, made a maelstrom)
REPAIR = (40, 300)

# --- Companions --------------------------------------------------------------------------------------------------
# unit, name, hit points, weapon, damage, what they say
COMPANIONS = [
    dict(u=20, name="Corporal Dace", hp=110, w=1, dmg=9, says="Corporal Dace: They kept us alive. I don't want to know why. I'm with you."),
    dict(u=34, name="Doc Imre", hp=90, w=130, dmg=0, says="Doc Imre: Hold still. No, really, hold still. Stay close and I'll keep you standing."),
    dict(u=10, name="Brakk", hp=140, w=26, dmg=14, says="Brakk: Three days in that pod. Something out here is about to burn for it."),
    dict(u=77, name="Orun", hp=190, w=65, dmg=14, says="Orun: I am Shel'na Kryhas, human: of those who remained. The gates are ours. What lives below them is not."),
    dict(u=17, name="Walker Unit 6", hp=210, w=9, dmg=15, w2=10, says="Walker Unit 6: Pilot deceased. Autonomy permitted. Escort protocol accepted."),
]

# Each player has a unit type of their own, so the name, the picture and the weapon of one player never touch another's.
# u: the unit type; wire: whose wireframe it shows; face: the portrait. w: the player's weapon; t: the twin of it for the special shot.
# Both are weapons.dat entries that no unit of this map uses (not 31: the nuke is that). The rows of WEAPONS are templates: a weapon in the hand is a copy of one in the player's
# own entries, and the triggers write the damage, the cooldown, the range and the splash of that player's upgrades and states into it.
HEROES = [dict(u=1, wire=1, face=1, w=14, t=50), dict(u=16, wire=1, face=12, w=32, t=51), dict(u=99, wire=1, face=94, w=34, t=55), dict(u=104, wire=1, face=93, w=44, t=56),
          dict(u=100, wire=1, face=1, w=45, t=57)]
ME = HEROES[0]              # one player for now: the triggers' hero is Player 1's
# What a copy of a template takes over. The targets are air and ground for all of them.
WEAPON_COPY = ("label", "flingy", "minRange", "upgrade", "damageType", "behavior", "removeAfter", "explosionType", "splashInnerRadius", "splashMiddleRadius", "splashOuterRadius",
               "damageBonus", "damageFactor", "attackAngle", "launchSpin", "forwardOffset", "verticalOffset", "targetErrorMessage", "icon")

# Buttons of the card that act at once "train" a unit type that nothing else uses: the triggers find it in the hero's queue and clear it.
SIGNALS = {"Q": 91, "W": 92, "E": 79, "R": 98, "F": 81, "Z": 93, "X": 94, "T": 95, "C": 96, "D": 97, "1": 19, "2": 29, "3": 102, "4": 23, "5": 21, "6": 22, "7": 27, "8": 28, "9": 105, "V": 11}

EVENTS = [
    (1, "A quiet morning."),
    (2, "Supply drop! A crate came down in the jungle. Get there before they do."),
    (3, "The critters are on the move. Good hunting today."),
    (4, "The quakes opened the ground: everything you mine gives half as much again today."),
    (5, "Blood moon tonight. The swarm is stronger, and its essence is double."),
    (6, "The swarm is far away. Tonight will be calmer."),
]

SURGE_FROM = 1         # the first night with a surge: a big pack from one side, with a warning
SURGE_WARN = 10        # seconds
QUIET = 10             # seconds of a night without an enemy near, then a pack comes for the hero

# Aiur, after the Overmind fell and the last warp gate closed behind the Protoss. The Zerg that stayed are feral. The Tal'darim of Aiur are Protoss
# that stayed too: they live in the caverns, come up at night, trap Zerg and serve a Benefactor that they call the Xava'tor.
STORY = [
    "Dispatch: The Norad II went down on Aiur. Its Beacon still calls from the wreck. Keep it lit for ten nights and we can reach you.",
    "Dispatch: The Overmind is dead, and these Zerg are feral. But they still come to a light. Defend it.",
    "Dispatch: One contact on the scanner is not Zerg. Protoss, alone, at the edge of your camp. Do not go to it.",
    "Dispatch: Heavy tremors north of you. Something big is coming tonight. Build, and be ready.",
    "Dispatch: You killed THAT? The old Protoss warp gates answered when it fell. Use them.",
    "Dispatch: They are Tal'darim. They live in the caverns and come up in the dark. Stay in the light.",
    "Dispatch: The sky is wrong. Birds, we thought. They are not birds.",
    "Dispatch: The Tal'darim trap Zerg for a master, the Xava'tor. The swarm is not hunting you. It runs from him.",
    "Dispatch: The ships are two nights out, and the Xava'tor knows. He drives all the Zerg at you now.",
    "Dispatch: Last night. The Xava'tor is coming himself. Keep the Beacon lit until dawn.",
]

# What a player can come across by day. say: the line at the bottom, with the direction. sec: how long it stays. first: from which day on.
SIGHTS = [None,
    dict(key="beast", sec=32, first=2, say="Something golden moves in the brush, {dirT}. Stun it (E) and touch it"),
    dict(key="wreck", sec=45, first=2, say="Smoke {dirT}. A wreck, and something is picking at it"),
    dict(key="shrine", sec=40, first=2, say="A low red light {dirT}. It wants blood, and it pays"),
    dict(key="swarm", sec=30, first=2, say="The ground trembles {dirT}. A swarm is crossing, around an orb"),
    dict(key="wisp", sec=12, first=2, say="A light dances away from you, {dirT}. Catch it before it fades"),
    dict(key="duel", sec=45, first=3, say="One big Zerg hunts alone, {dirT}. It carries an orb"),
    dict(key="grave", sec=45, first=2, say="A faint signal {dirT}. Someone was here before you"),
    dict(key="rain", sec=14, first=3, say="The sky is falling! Stay close to the rings, but never in one"),
]
SIGHT = {t["key"]: i for i, t in enumerate(SIGHTS) if t}
# Two lines of the game's texts (stat_txt.tbl, from 1) under the name of the selected hero: they carry its status, and the map makes room for it.
STAT_DETECTOR, STAT_KILLS, STAT_ROOM = 831, 764, 110
# --- Paths ------------------------------------------------------------------------------------------------------
# After the first night the player takes one path for the whole game. It has three ranks. deed: the variable that counts what the path asks for,
# what: its name on the screen, at: how much of it the second and the third rank need. Each rank gives a draft too.
PATHS = [None,
    dict(key="deadeye", short="critical hits", name="Deadeye", icon=324, says="12% of your shots are critical hits: 2.5 times the damage", more="6% more with each rank", deed="critsN", what="critical hits", at=(60, 300)),
    dict(key="smith", short="traps and towers", name="Warsmith", icon=124, says="What you build shoots 60% harder, is tougher, costs a third less and takes half the time", more="40% more with each rank", deed="standN", what="buildings standing", at=(5, 9)),
    dict(key="psion", short="abilities", name="Psion", icon=275, says="Abilities hit 40% harder and cost 15% less energy", more="25% and 10% more with each rank", deed="castN", what="abilities used", at=(30, 110)),
    dict(key="captain", short="militia and companions", name="Captain", icon=0, says="Militia and companions are 40% stronger, and 2 more militia follow you", more="20% and 2 more with each rank", deed="squadN", what="soldiers led", at=(3, 10)),
    dict(key="warden", short="the Beacon fights", name="Warden", icon=247, says="The Beacon strikes the Zerg around it, and you hit 10% harder in a light", more="faster strikes and 10% more with each rank", deed="litK", what="kills in a light", at=(120, 450)),
    dict(key="hive", short="the dead rise for you", name="Hivecaller", icon=260, says="14% of your kills rise and fight for you", more="6% more with each rank", deed="raiseN", what="Zerg raised", at=(30, 150)),
    dict(key="walker", short="strong in the dark", name="Nightwalker", icon=372, says="The dark does not hurt you, and you hit 30% harder in it", more="15% more with each rank", deed="darkK", what="kills in the dark", at=(50, 200)),
    dict(key="digger", short="minerals", name="Prospector", icon=234, says="40% more minerals, and a wider green to strike in", more="20% more with each rank", deed="mined", what="minerals mined", at=(450, 1300)),
]
PATH = {p["key"]: i for i, p in enumerate(PATHS) if p}
RANKS = ("", "I", "II", "III")

# --- Omens ------------------------------------------------------------------------------------------------------
# What is different in a night, from the second on. It is read in the morning, so a player can get ready. first: the first night that can have it.
OMENS = [None,
    dict(key="swift", name="Swift blood", says="they run and bite faster", first=2),
    dict(key="hide", name="Thick hide", says="their armor is thicker: hit them hard, not often", first=2),
    dict(key="spite", name="Spite", says="the ground stirs where they die. Do not stand still", first=2),
    dict(key="mend", name="Mending flesh", says="their wounds close. Kill them, do not scratch them", first=3),
    dict(key="swarm", name="The swarm", says="twice as many, and weaker", first=2),
    dict(key="hunt", name="The hunt", says="they come for you, not for the Beacon", first=2),
    dict(key="raid", name="Tal'darim raid", says="Protoss march with them", first=4),
    dict(key="wings", name="Black wings", says="most of them fly", first=3),
    dict(key="long", name="The long dark", says="the Beacon's light is small, and the dark fills you twice as fast", first=3),
    dict(key="below", name="From below", says="they dig, and come up close to the Beacon", first=3),
]
OMEN = {o["key"]: i for i, o in enumerate(OMENS) if o}

WRATH_NEED = "wNeed"         # kills that fill Wrath of Aiur: 30 + 10 for each night, less with Zealotry
RAISE_T, RAISE_MOST = 20, 10     # seconds that a raised Zerg lives, and how many of them there can be
BURN_TICKS = 6               # a burning enemy is hurt each half second: 3 seconds
WRATH_R = 360                # how far it burns
WRATH_RING = [(160, 0), (113, 113), (0, 160), (-113, 113), (-160, 0), (-113, -113), (0, -160), (113, -113), (300, 0), (0, 300), (-300, 0), (0, -300)]     # where it explodes, around the hero
STIR_AFTER = 7               # seconds of a day with nothing new, then something rustles near the hero
BELOW_AT = [(400, 0), (300, 300), (0, 400), (-300, 300), (-400, 0), (-300, -300), (0, -400), (300, -300)]     # where the horde digs itself out, around the Beacon
STIR_AT = [(440, 0), (310, 310), (0, 440), (-310, 310), (-440, 0), (-310, -310), (0, -440), (310, -310)]     # where it can come out, around the hero
SIGHT_EVERY = 7             # seconds of a day between two of them
WISPS = 5                   # lights in a row
GRAVES = [
    "A soldier's log: Day 4. The Protoss shot at us. Then it shot the thing behind us.",
    "A soldier's log: They do not hate the Beacon. They are afraid, and it is warm.",
    "A soldier's log: Sarge says the gates are dead. Then why do they hum at night?",
    "Scratched in metal: XAVA'TOR IS NOT A NAME. IT IS WHAT THEY SCREAM.",
    "A soldier's log: I counted the nests. I counted again. There was one more.",
    "Protoss glyphs: We who remained. We who were not called. We who were not mourned.",
    "A soldier's log: The golden ones taste like thunder. Do not ask how I know.",
    "A soldier's log: If you find this, I went to the light. I hope it was yours.",
]
FURY = (10, 25, 50)         # kills in a row for each level

# The goal of a day, from day 2 on. n: how many. say: the line at the bottom. label: the corner, after the number. draft: an upgrade on top of the pay.
TASKS = [None,
    dict(key="nest", n=1, far=1, label="m. to the nest", say="The wind stinks of Zerg, {leadT}. A nest. Each one feeds the nights"),
    dict(key="rescue", n=1, far=1, label="m. to a survivor", say="A weak radio voice, {leadT}. Someone is still alive out there"),
    dict(key="gate", n=1, far=1, label="m. to a warp gate", say="Something old hums in the ground, {leadT}. A warp gate, maybe"),
    dict(key="hunt", n=2, label="of 2 critters", say="The critters are fat today. Stun one with D and touch it. Two will do"),
    dict(key="bounty", n=1, far=1, label="m. to the leader", say="A pack gathers around a purple leader, {leadT}. Break it before dark", draft=1),
    dict(key="convoy", n=0, label="drones left", say="Drones are on their way to eat your walls and turrets. Stop them all", draft=1),
    dict(key="ore", n=150, label="of 150 minerals", say="Last day to stock up. Mine 150 minerals before dark"),
]
TASK = {t["key"]: i for i, t in enumerate(TASKS) if t}
# Two goals for each day: the map picks one of them, so two games are not the same.
DAYS = {2: ("nest", "nest"), 3: ("rescue", "rescue"), 4: ("convoy", "hunt"), 5: ("gate", "gate"), 6: ("bounty", "rescue"), 7: ("hunt", "convoy"), 8: ("nest", "bounty"), 9: ("convoy", "bounty"), 10: ("ore", "bounty")}

# --- The line in the top left corner -----------------------------------------------------------------------------
# The score of the player and a label that tells what to do. The game shows about 24 letters, the score counted: LABEL_MOST for the label.
BOARD_LABEL = "Aiur Survival"
LABEL_MOST = 18
SCORE_NIGHT, SCORE_BOSS, SCORE_NEST = 250, 500, 100     # a night survived, times the night; a boss; a nest. A mineral gathered is 1, essence 2
