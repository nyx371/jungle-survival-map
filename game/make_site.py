"""Writes the parts of the website that come from the game's tables: python game/make_site.py (from the repository's root).

data/guide.json has the numbers of the upgrade guide (guide.js). In data/site-content.json the weapons, the abilities, the upgrades,
the legends, the paths, the omens, the bosses, the buildings and more are written again; the rest of that file is written by hand."""
import json, os
import tables as t

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATS = "dmg rate range vita plate move vision harv ess comp amp flux".split()      # upgrades of the second family on the site; the others are of the third
SOURCES = [("A full essence bar", "Kills, critters and crates give essence. The bar needs 22, then 34, 48, 62, 78 and so on."), ("Every dawn", "One for each night survived."),
           ("Each boss", "Two, one of them a legend."), ("Your path", "One each time your path reaches a new rank."), ("Waking a warp gate", "Costs 50 minerals and 20 gas."),
           ("Some day goals", "Killing the pack leader, or stopping the drones."), ("Dare the night", "One more if you survive the extra omen (Gear, then Dare)."),
           ("Out in the jungle", "A golden beast, or a shrine that takes 40% of your current health.")]
BOSS_SAYS = {"The Crushing One": "It breaks its way through the trees, straight at the Beacon.", "The Pale Queen": "She rises where the ground stirred, and she hunts you.", "The Sky Mother": "She flies over the walls with her brood, and dives at you.",
             "The Veil": "A Tal'darim ship. What flies and walks under it can't be seen.", "The Xava'tor": "The master of the caverns comes to put out the light."}
BOSS_ICON = {"The Crushing One": "Kaiser Blades", "The Pale Queen": "Infestation", "The Sky Mother": "Dark Swarm", "The Veil": "Cloak", "The Xava'tor": "Maelstrom"}
cap = lambda s: s[:1].upper() + s[1:]
at = lambda *p: os.path.join(ROOT, *p)
read = lambda *p: open(at(*p), encoding="utf-8").read()


def write(text, *p):
    with open(at(*p), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main():
    normal, legends = t.AUGMENTS[:t.NORMAL], t.AUGMENTS[t.NORMAL:t.LEGENDS_END]
    icons = {i["index"]: i["title"] for i in json.loads(read("data", "cmdicons.json"))}
    site = json.loads(read("data", "site-content.json"))
    spell = {s["name"]: s for s in t.SPELLS}
    site["weapons"] = [dict(title=w["name"], body=w["says"], passive=" ".join("Level %d %s: %s." % (n, *f) for n, f in zip(t.LEVELS, t.LEVEL_FX[w["key"]])), special="%s (Q): %s." % (w["special"], spell[w["special"]]["says"]), icon=icons.get(w["icon"], ""),
                            specialIcon=icons.get(spell[w["special"]]["icon"], "")) for w in t.WEAPONS]
    site["activeAbilities"] = [dict(title=s["name"], body=s["says"] + ".", icon=icons.get(s["icon"], ""), cost=dict(energy=s["energy"])) for s in t.SPELLS if s["slot"] == 1]
    card = lambda a, more="": dict(title=a[1].replace("LEGEND ", ""), body=cap(a[2]) + "." + (" At %d: %s." % (t.MASTER_AT, t.MASTERY[a[0]]) if a[0] in t.MASTERY else "") + more, icon=icons.get(a[4], ""))
    most = lambda a: card(a, " Up to %d times." % a[3])
    site["survival"] = [most(a) for a in normal if a[0] in STATS]
    site["passives"] = [most(a) for a in normal if a[0] not in STATS]
    site["legends"] = [card(a) for a in legends]
    icon = lambda i, name="": icons.get(i, name)
    site["paths"] = [dict(title=p["name"], body="%s. %s. Grows with %s: %d, then %d." % (p["says"], cap(p["more"]), p["what"], *p["at"]), icon=icon(p["icon"])) for p in t.PATHS if p]
    site["omens"] = [dict(title=o["name"], body=cap(o["says"]) + ". From night %d." % o["first"], icon="Dark Swarm") for o in t.OMENS if o]
    site["bosses"] = [dict(title=b["name"], body="Night %d. %s" % (b["night"], BOSS_SAYS[b["name"]]), icon=BOSS_ICON[b["name"]]) for b in sorted(t.BOSSES, key=lambda b: b["night"])]
    site["difficulty"] = [dict(title=n, body=says + ".", icon="Hold Position") for n, _, _, says in t.THREATS]
    site["buildings"] = [dict(title=b[2], body=b[7] + ".", icon=icon(b[1], "Terran Basic Buildings"), cost=dict(minerals=b[3], gas=b[4])) for b in list(t.BUILD_ADDONS) + list(t.DEFENSES)]
    site["deploy"] = [dict(title=g["name"], body=g["says"] + ".", icon=icon(g["icon"]), cost=dict(energy=g["energy"])) for g in t.GADGETS]
    write(json.dumps(site, indent=2, ensure_ascii=False) + "\n", "data", "site-content.json")
    data = dict(augs=[a[:4] for a in normal], syns=t.SYNERGIES, levels=t.LEVELS, mast=t.MASTERY, more=[("Power suit (Machine Shop)", t.MORE_FX["suit"]), ("Plating (Machine Shop)", t.MORE_FX["wall"]), ("The Beacon, fed (Gear, then Feed)", t.MORE_FX["fed"])], weps=[{k: w[k] for k in ("name", "base", "cd", "says")} | dict(fx=t.LEVEL_FX[w["key"]]) for w in t.WEAPONS], abils=[dict(name=t.SPELLS[i]["name"], says=t.SPELLS[i]["says"]) for i in t.ABILITIES],
                chance=dict(tune=t.TUNE_CHANCE, new=t.NEW_CHANCE, first=t.FIRST_ABILITY), sources=SOURCES, reroll=t.REROLL, up=t.LEVEL_UP, top=t.LEVEL_TOP)
    write(json.dumps(data, ensure_ascii=False) + "\n", "data", "guide.json")


if __name__ == "__main__":
    main()
