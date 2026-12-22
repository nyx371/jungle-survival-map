"""A scorecard for how the game plays: many bot games, and numbers for what makes a game fun.

    python fun.py <map built with --test> [--seeds 8] [--save file.json] [--old file.json]

It can not say that the game is fun. It finds what makes a game dull: nothing to do, one thing to do for too long, no danger, no moment of power,
nothing to find, play that does not matter, and weapons that do not matter. Each row has a target, and --old shows the numbers of an older map next to it.
"""
import argparse, json, math, sys
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
import play
from harness import *

SKILLS = ("clumsy", "careful", "expert")


def mean(v):
    v = list(v)
    return sum(v) / len(v) if v else 0


def streaks(line, pick):
    """The lengths in seconds of the runs of rows with the same pick. A gap in the rows (a night, a death) ends a run."""
    out, was, since, last = [], None, 0, 0
    for r in line + [(10 ** 9,) + line[-1][1:]] if line else []:
        k = pick(r)
        if k != was or r[0] - last > 3 * SEC:
            if was is not None:
                out.append((was, (last - since) / SEC + 1))
            was, since = k, r[0]
        last = r[0]
    return out


def quiet(line):
    """The longest time in each day and each night with no fight, find or kill."""
    best = {}
    beat = None
    for a, b in zip(line, line[1:]):
        if beat is None or b[3] in ("fight", "siege", "hunt", "menu") or b[5] != a[5] or b[6] != a[6]:
            beat = b[0]
        k = (b[1], b[2] == 2)
        best[k] = max(best.get(k, 0), (b[0] - beat) / SEC)
    return best


def look(b):
    """The numbers of one game."""
    line, d = b.line, {}
    q = quiet(line)
    d["lull day"] = mean(v for (n, dark), v in q.items() if not dark and n > 1)
    d["lull night"] = mean(v for (n, dark), v in q.items() if dark)
    day = [r for r in line if r[2] == 0 and r[1] > 1]
    n_day = max(1, len({r[1] for r in day}))
    share = {}
    for r in day:
        share[r[3]] = share.get(r[3], 0) + 1 / max(1, len(day))
    d["kinds"] = math.exp(-sum(p * math.log(p) for p in share.values() if p > 0)) if share else 0
    d["share"] = share
    d["same"] = mean(sorted(t for k, t in streaks(day, lambda r: (r[1], r[3])) if k[1] != "fight")[-n_day:])
    d["saves"] = mean(b.saves.get(n, 0) for n in range(1, b.s["night"] + 1))
    # Moments of power: 8 kills or more in 5 seconds.
    marks, last = 0, -999
    for i, r in enumerate(line):
        j = max(0, i - 5)
        if r[5] - line[j][5] >= 8 and r[0] - last > 15 * SEC:
            marks, last = marks + 1, r[0]
    d["power"] = marks / max(1, b.s["night"])
    finds = [b_[6] - a[6] for a, b_ in zip(day, day[1:]) if b_[1] == a[1]]
    d["finds"] = sum(max(0, f) for f in finds) / n_day
    seen, fresh = set(), []
    for n in sorted(b.cells):
        fresh.append(len(b.cells[n] - seen))
        seen |= b.cells[n]
    d["fresh"] = mean(fresh[1:])
    d["won"], d["night"], d["deaths"], d["weapon"] = b.s["over"] == 1, b.s["night"], len(b.deaths), WEAPONS[START_WEAPONS[b.seed % 3]]["key"]
    return d


def card(games):
    """games: skill -> list of looks."""
    all_ = [d for g in games.values() for d in g]
    mid = games[1]
    rate = lambda g: 100 * mean(d["won"] for d in g)
    row = {
        "longest lull by day, seconds": (mean(d["lull day"] for d in mid), "<", 12), "longest lull at night, seconds": (mean(d["lull night"] for d in mid), "<", 12),
        "longest time at one thing by day, seconds": (mean(d["same"] for d in mid), "<", 20), "kinds of things to do by day": (mean(d["kinds"] for d in mid), ">", 3.5),
        "finds a day": (mean(d["finds"] for d in mid), ">", 3), "new ground a day, screens": (mean(d["fresh"] for d in mid) / 3.75, ">", 3),
        "close calls a night": (mean(d["saves"] for d in mid), ">", .8), "moments of power a night": (mean(d["power"] for d in mid), ">", 1.5),
        "deaths in a game": (mean(d["deaths"] for d in mid), "<", 5),
        "clumsy wins, %": (rate(games[0]), "<", 30), "careful wins, %": (rate(games[1]), "~", 50), "expert wins, %": (rate(games[2]), ">", 75),
    }
    by = {}
    for d in all_:
        by.setdefault(d["weapon"], []).append(d["night"] if not d["won"] else 11)
    spread = [mean(v) for v in by.values()]
    row["nights between the best and the worst first weapon"] = (max(spread) - min(spread), "<", 1)
    return row, by


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("map")
    p.add_argument("--seeds", type=int, default=8)
    p.add_argument("--save")
    p.add_argument("--old")
    a = p.parse_args()
    play.camp(a.map)
    jobs = [(k, s) for k in (0, 1, 2) for s in range(1, a.seeds + 1)]

    def one(j):
        return play.one(SimpleNamespace(map=a.map, minutes=45, v=False, shots=None, style="normal", skill=j[0], path=0, dare=None, threat=1), j[1])
    games, trouble = {0: [], 1: [], 2: []}, []
    with ThreadPoolExecutor(12) as ex:
        for (k, s), b in zip(jobs, ex.map(one, jobs)):
            if isinstance(b, str):
                trouble.append(b)
            else:
                games[k].append(look(b))
                trouble += ["%s %d: %s" % (SKILLS[k], s, t) for t in set(b.trouble)]
    row, by = card(games)
    old = json.load(open(a.old)) if a.old else {}
    print("%-52s %7s %7s  target" % ("", "was" if old else "", "now"))
    for k, (v, op, want) in row.items():
        good = v < want if op == "<" else v > want if op == ">" else abs(v - want) <= 13
        print("%-52s %7s %7.1f  %s %s %s" % (k, "%.1f" % old[k] if k in old else "", v, op, want, "" if good else "   <-- not yet"))
    for k, g in games.items():
        print(SKILLS[k], "nights", [d["night"] if not d["won"] else "W" for d in g], "deaths", [d["deaths"] for d in g])
    share = {}
    for d in games[1]:
        for k, v in d["share"].items():
            share[k] = share.get(k, 0) + v / len(games[1])
    print("a careful day:", ", ".join("%s %d%%" % (k, v * 100) for k, v in sorted(share.items(), key=lambda q: -q[1])))
    print("first weapon, nights held:", {k: round(mean(v), 1) for k, v in by.items()})
    for t in trouble[:8]:
        print(t[-600:])
    if a.save:
        json.dump({k: v[0] for k, v in row.items()}, open(a.save, "w"))
