"""Checks triggers.json against the block list of stardraft-cli (trigger-blocks): types, values, choices, variable and trigger names."""
import json, re, sys
import terrain

WORDS = {"counter", "and", "or"}


def check(path):
    blocks = {b["id"]: b for b in terrain.cli("trigger-blocks")["blocks"]}
    data = json.load(open(path, encoding="utf-8"))
    names, used, bad, params = {}, set(), [], {}

    def collect(n):
        if n["kind"] == "variable":
            if n["name"] in names:
                bad.append("two variables: " + n["name"])
            names[n["name"]] = n["type"]
        if n["kind"] == "trigger":
            blocks["own:" + n["name"]] = {"tier": "basic", "params": [{"name": "$" + p["name"], "type": p["type"]} for p in n.get("params", ())]}
        for c in n.get("children", ()):
            collect(c)
    collect(data["categories"][0])

    def words(text, where):
        for w in re.findall(r"[A-Za-z_]\w*", text):
            if w in names:
                used.add(w)
            elif w not in WORDS and w not in params:
                bad.append("%s: unknown name %s in %s" % (where, w, text))

    def block(b, where):
        d = blocks.get(b["type"])
        if not d:
            return bad.append("%s: no block %s" % (where, b["type"]))
        if d["tier"] == "hidden":
            bad.append("%s: hidden block %s" % (where, b["type"]))
        ps = {p["name"]: p for p in d["params"]}
        for k, v in b.get("args", {}).items():
            at = "%s: %s.%s" % (where, b["type"], k)
            if k not in ps:
                bad.append("%s is not a value of the block" % at)
                continue
            p = ps[k]
            if isinstance(v, dict):
                block(v, where)
            elif p["type"] in ("Number", "Index", "Count"):
                words(v, at)
            elif p["type"] in ("TextValues",):
                for e in re.findall(r"\{([^}]*)\}", v):
                    words(e, at)
                if len(re.findall(r"\{[^}]*\}", v)) > 2:
                    bad.append("%s: more than two values in %s" % (at, v))
            elif p["type"] in ("TextTarget", "NumberTarget", "ListTarget", "UnitTarget"):
                words(v, at)
            elif p.get("choices") and v not in [c["code"] for c in p["choices"]] and not v.isdigit():
                if v in names:
                    used.add(v)
                elif v not in params:
                    bad.append("%s: %s is not a choice" % (at, v))
            elif v in names:
                used.add(v)
        for k in ps:
            if k not in b.get("args", {}) and ps[k]["type"] not in ():
                bad.append("%s: %s has no %s" % (where, b["type"], k))
        for l in b.get("lists", ()):
            for c in l:
                block(c, where)

    def walk(n):
        if n["kind"] == "trigger":
            params.clear()
            params.update((p["name"], p["type"]) for p in n.get("params", ()))
            bad.extend("%s: the parameter %s is a variable too" % (n["name"], p) for p in params if p in names)
            for b in n["conditions"] + n["actions"]:
                block(b, n["name"])
        for c in n.get("children", ()):
            walk(c)
    for c in data["categories"]:
        walk(c)
    print("unused variables:", sorted(set(names) - used))
    return sorted(set(bad))


if __name__ == "__main__":
    b = check(sys.argv[1])
    print("\n".join(b[:80]) or "blocks: OK")
    sys.exit(bool(b))
