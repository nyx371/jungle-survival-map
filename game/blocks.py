"""A short way to write StarDraft EUD trigger blocks (triggers.json) in Python.

act("createunit", n=1, ...) is the block act.createunit. A trailing _ in a name is taken off (from_ is "from").
"""
import json
import re


def B(type_, lists=None, **args):
    b = {"type": type_}
    if args:
        b["args"] = {k.rstrip("_"): (v if isinstance(v, dict) else str(v)) for k, v in args.items()}
    if lists is not None:
        b["lists"] = lists
    return b


def act(t, **a):
    return B("act." + t, **a)


def cond(t, **a):
    return B("cond." + t, **a)


def val(t, **a):
    """A value from the game, used in the place of a number."""
    return B("val." + t, **a)


def flat(items):
    out = []
    for i in items:
        if i is None:
            continue
        if isinstance(i, (list, tuple)):
            out += flat(i)
        else:
            out.append(i)
    return out


THE = "the unit"


def conds(c):
    return flat([c])


def If(c, *then):
    return B("act.ifthen", lists=[conds(c), flat(then)])


def IfElse(c, then, els):
    return B("act.if", lists=[conds(c), flat([then]), flat([els])])


def Each(unit, player, *do):
    return B("act.foreachunit", lists=[flat(do)], unit=unit, player=player)


def Repeat(n, *do):
    return B("act.repeat", lists=[flat(do)], n=n)


def For(lo, hi, *do):
    return B("act.forrange", lists=[flat(do)], from_=lo, to=hi)


def While(limit, c, *do):
    return B("act.while", lists=[conds(c), flat(do)], limit=limit)


def Any(*c):
    return B("cond.anyof", lists=[flat(c)])


def Not(*c):
    return B("cond.not", lists=[flat(c)])


def cmp(a, op, b):
    return cond("compare", a=a, cmp=op, b=b)


def put(var, value):
    return act("setvar", mod="SetTo", value=value, var=var)


def inc(var, value=1):
    return act("setvar", mod="Add", value=value, var=var)


def dec(var, value=1):
    return act("setvar", mod="Subtract", value=value, var=var)


def rnd(var, lo, hi):
    return act("random", var=var, lo=lo, hi=hi)


def run(name, **values):
    """Runs a trigger of Definitions: the map's own action. values: what its parameters (see trig) get."""
    return B("own:" + name, **{"$" + k: v for k, v in values.items()})


def note(text):
    return act("comment", text=text)


def up(unit, prop):
    return val("unitprop", unit=unit, prop=prop)


def setup(unit, prop, value, mod="SetTo"):
    return act("unitprop", unit=unit, prop=prop, mod=mod, value=value)


def ucmp(unit, prop, op, value):
    return cond("unitprop", unit=unit, prop=prop, cmp=op, value=value)


def var(name, kind="number", initial="0", comment="", **kw):
    d = {"kind": "variable", "name": name, "type": kind, "size": kw.pop("size", 8), "initial": str(initial)}
    if comment:
        d["comment"] = comment
    d.update(kw)
    return d


def trig(name, conditions, *actions, comment="", params=None):
    """params: name -> type (Number, Player, UnitType, Location or UnitRef). In the trigger each is a variable of its own; each run gives it a value."""
    d = {"kind": "trigger", "name": name, "conditions": conds(conditions) or [cond("always")], "actions": flat(actions)}
    if params:
        d["params"] = [{"name": k, "type": v} for k, v in params.items()]
    if comment:
        d["comment"] = comment
    return d


def folder(name, *children):
    return {"kind": "folder", "name": name, "children": flat(children)}


def dump(path, definitions, start, cycle):
    data = {"format": "stardraft-triggers", "version": 4, "categories": [
        {"kind": "category", "id": "definitions", "name": "Definitions", "children": flat(definitions)},
        {"kind": "category", "id": "map_start", "name": "On map start", "children": flat(start)},
        {"kind": "category", "id": "trigger_cycle", "name": "On every trigger cycle", "children": flat(cycle)}]}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        # StarDraft reads "\\b" and "\\f" (the colors 8 and 12) as the letters b and f: write them as \\u0008 and \\u000c.
        f.write(re.sub(r'(?<!\\)((?:\\\\)*)\\([bf])', lambda m: m[1] + {"b": "\\u0008", "f": "\\u000c"}[m[2]], json.dumps(data, indent=1)))
