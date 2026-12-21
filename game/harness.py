"""Runs the map in the game test tool (GAME_TEST_TOOL: its program) with no window, and reads the game's state.

The tool takes one JSON command a line. A map that was built with --test writes its variables into death counts (game.mirror).
"""
import json, math, os, subprocess
import game
from rules import *
from tables import *


class Tool:
    def __init__(self):
        self.p = subprocess.Popen([os.environ["GAME_TEST_TOOL"]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.sent = []
        self.read()

    def read(self):
        while True:
            line = self.p.stdout.readline()
            if not line:
                self.p.wait()
                raise RuntimeError("the tool ended: code %d, last commands %s, %s" % (self.p.returncode, self.sent[-6:], self.p.stderr.read()[-800:].decode("utf-8", "replace")))
            line = line.decode("utf-8", "replace").strip()
            if line.startswith("{"):
                r = json.loads(line)
                if r.get("crash"):          # the addresses are those of Hyperion's hyperion-headless.map, for the same build of the tool
                    raise RuntimeError("the game crashed at %s, reading %s, stack %s, last commands %s" % (r.get("at"), r.get("read"), r.get("stack", [])[:8], self.sent[-6:]))
                return r

    def __call__(self, cmd, **a):
        if cmd not in ("deaths", "units", "status", "players"):
            self.sent.append((cmd, a))
        self.p.stdin.write((json.dumps(dict(cmd=cmd, **a)) + "\n").encode())
        self.p.stdin.flush()
        return self.read()

    def close(self):
        self.p.kill()


class Game(Tool):
    def __init__(self, path, seed=1):
        super().__init__()
        self.seed = seed
        self.world = json.load(open(os.path.join(os.path.dirname(path), "..", "world.json")))
        self.names = {n: k for k, n in game.mirror(self.world).items()}
        self.loaded = self("load", map=path, ums=True, seed=seed)

    def step(self, n=1):
        return self("step", frames=n)

    def get(self, name):
        p, u = self.names[name]
        return self("deaths", player=int(p[1:]) - 1, unit=u)["value"]

    def state(self, *names):
        return {n: self.get(n) for n in names}

    def units(self, player=None):
        return [u for u in self("units")["units"] if player is None or u["player"] == player]

    def hero(self):
        h = [u for u in self.units(0) if u["type"] == GHOST]
        return h[0] if h else None

    def press(self, k, hold=3):
        self("key", key=ord(k), down=True)
        self.step(hold)
        self("key", key=ord(k), down=False)
        self.step(3)

    def go(self, x, y, order="move"):
        h = self.hero()
        if h:
            return self("order", id=h["id"], x=int(x), y=int(y), order=order)

    def aim(self, x, y):
        """The mouse over a point of the map."""
        self("view", x=int(x), y=int(y), center=True)
        v = self("status")["view"]
        self("mouse", x=int(x - v["x"]) if isinstance(v, dict) else int(x - v[0]), y=int(y - v["y"]) if isinstance(v, dict) else int(y - v[1]))
        self.step(3)

    def command(self, n, a=0, b=0):
        for u, v in ((91, a), (92, b), (90, n)):
            self("set_deaths", player=10, unit=u, value=v)
        self.step(2)

    def jump(self, x, y):
        """Moves the hero to a point."""
        self.command(1, int(x), int(y))

    def poke(self, name, value):
        self.command(10 + game.POKE.index(name), value)

    def button(self, k):
        """A click on an instant button of the command card."""
        h = self.hero()
        if not h:
            return
        self("select", ids=[h["id"]])
        self("train", unit=SIGNALS[k])
        self.step(3)

    def cast(self, k, x=0, y=0, target=None):
        """A click on a spell's button, then on the map (or on the unit target)."""
        h = self.hero()
        if not h:
            return
        self("select", ids=[h["id"]])
        s = SLOT_KEYS.index(k)
        how = SPELLS[self.get("sp[%d]" % s)]["cast"]
        order = CASTS[s, how][0]
        self("action", order=order, **(dict(target=target) if target else dict(x=int(x), y=int(y))))
        self.step(2)

    def begin(self, weapon=1):
        """Takes the first weapon: 1 storm (Q), 2 riot (W), 3 rail (E)."""
        self.step(30)
        self.press("QWE"[weapon - 1])
        self.step(10)

    def phase(self, phase, night=None):
        """Goes to the start of a phase: 0 day, 1 dusk, 2 night, 3 dawn."""
        if night:
            self.poke("night", night)
            self.command(2)
        self.poke("phase", (phase - 1) % 4)
        self.poke("phT", 1)
        self.step(3)

    def shot(self, file):
        self("screenshot", path=os.path.abspath(file))

    def heal(self):
        self.command(2)

    def node(self, i):
        """The unit of a resource node."""
        r = self.world["rocks"][i]
        return next((u for u in self.units(11) if u["type"] == NODE and abs(u["x"] - r["x"]) + abs(u["y"] - r["y"]) < 60), None)

    def mine(self, i):
        """A right-click on a resource node, as a player does it."""
        h, u = self.hero(), self.node(i)
        if h and u:
            self("select", ids=[h["id"]])
            self("right_click", target=u["id"], x=u["x"], y=u["y"])
            return u

    def spawn(self, **a):
        return self("spawn", **a)
