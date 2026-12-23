"""Writes the parts of the website that come from the game's tables: python game/make_site.py (from the repository's root).

upgrades.html is site_guide.html with the numbers put in. In data/site-content.json the weapons, the abilities, the upgrades and
the legends are written again; the rest of that file is written by hand."""
import json, os
import tables as t

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATS = "dmg rate range vita plate move vision harv ess comp amp flux".split()      # upgrades of the second family on the site; the others are of the third
cap = lambda s: s[:1].upper() + s[1:]
at = lambda *p: os.path.join(ROOT, *p)
read = lambda *p: open(at(*p), encoding="utf-8").read()


def write(text, *p):
    with open(at(*p), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main():
    normal, legends = t.AUGMENTS[:t.NORMAL], t.AUGMENTS[t.NORMAL:]
    icons = {i["index"]: i["title"] for i in json.loads(read("data", "cmdicons.json"))}
    site = json.loads(read("data", "site-content.json"))
    spell = {s["name"]: s for s in t.SPELLS}
    site["weapons"] = [dict(title=w["name"], body=w["says"], passive=" ".join("Mk %d %s: %s." % (n, *f) for n, f in zip(t.LEVELS, t.LEVEL_FX[w["key"]])), special="%s (Q): %s." % (w["special"], spell[w["special"]]["says"]), icon=icons.get(w["icon"], ""),
                            specialIcon=icons.get(spell[w["special"]]["icon"], ""), cost=dict(minerals=w["m"], gas=w["e"])) for w in t.WEAPONS]
    site["activeAbilities"] = [dict(title=s["name"], body=s["says"] + ".", icon=icons.get(s["icon"], ""), cost=dict(minerals=s["m"], gas=s["e"], energy=s["energy"])) for s in t.SPELLS if s["slot"] == 1]
    card = lambda a, more="": dict(title=a[1].replace("LEGEND ", ""), body=cap(a[2]) + "." + (" At %d: %s." % (t.MASTER_AT, t.MASTERY[a[0]]) if a[0] in t.MASTERY else "") + more, icon=icons.get(a[4], ""))
    most = lambda a: card(a, " Up to %d times." % a[3])
    site["survival"] = [most(a) for a in normal if a[0] in STATS]
    site["passives"] = [most(a) for a in normal if a[0] not in STATS]
    site["legends"] = [card(a) for a in legends]
    write(json.dumps(site, indent=2, ensure_ascii=False) + "\n", "data", "site-content.json")
    data = dict(augs=[a[:4] for a in normal], legs=[a[:4] for a in legends], syns=t.SYNERGIES, levels=t.LEVELS, mast=t.MASTERY, more=[("Power suit (Machine Shop)", t.MORE_FX["suit"]), ("Plating (Machine Shop)", t.MORE_FX["wall"]), ("The Beacon, fed (C, then Feed)", t.MORE_FX["fed"])], weps=[{k: w[k] for k in ("name", "m", "e", "base", "cd", "says")} | dict(fx=t.LEVEL_FX[w["key"]]) for w in t.WEAPONS])
    write(read("game", "site_guide.html").replace("/*DATA*/", json.dumps(data, ensure_ascii=False)), "upgrades.html")


if __name__ == "__main__":
    main()
