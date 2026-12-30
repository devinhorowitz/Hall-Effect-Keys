"""The pretend game (pretend_game.lua) for the tests, and the checks they share.

    g = Game()                        the mod in the game, with a keyboard that sends letters and depth
    g.key("W", 0.3).run(500)          W goes 30% down within 60 ms; half a second passes
    g.speed, g.eyes, g.tilt, g.has("WALK")

A test file ends with run(TESTS, MUTANTS). With the name of a mutant as its argument it runs against
a broken copy of the scripts, and must fail: tools/mutants.py does that for all of them.
"""
import os
import re
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lua_jit import L  # noqa: E402

ROOT = os.path.dirname(HERE)
GAMEDATA = os.path.join(ROOT, "gamedata")
SCRIPTS = {name: "scripts/%s.script" % name for name in ("hall_keys", "hall_keys_display", "hall_keys_mcm", "hall_keys_stealth", "hall_keys_xinput_mcm")}
CORE, DISPLAY, OPTIONS, STEALTH, READER = SCRIPTS        # their names in the game; SCRIPTS has their files
CONFIG = "configs/mod_system_hall_keys.ltx"
PICTURES = "textures/ui/hall_keys"
TEXTS = {lang: "configs/text/%s/st_hall_keys.xml" % lang for lang in ("eng", "rus")}
STATES = {"CROUCH": 16, "WALK": 32, "JUMP": 128, "FALL": 256, "CLIMB": 2048, "SPRINT": 4096, "LEAN": 24576}
# the player's lines in the game's own actor.ltx that matter here
ACTOR = {"ph_box0_center": "0.0, 0.90, 0.0", "ph_box0_size": "0.30, 0.90, 0.30", "ph_box1_center": "0.0, 0.67, 0.0",
         "ph_box1_size": "0.35, 0.67, 0.30", "ph_box2_center": "0.0, 0.22, 0.0", "ph_box2_size": "0.35, 0.22, 0.35",
         "camera_height_factor": "0.92"}
WALK, RUN = 11.5, 11.5 * 2.41
STAND, CROUCH, LOW = 0.92 * 1.8, 0.92 * 1.34, 0.92 * 0.44       # how high the eyes are

mutant = None                   # (file, text, replacement) while a broken copy is tested


def original(file):
    return open(os.path.join(GAMEDATA, file), "rb").read().decode("cp1251")


def source(file):
    """One of the mod's files, by its path under gamedata. This is where a broken copy gets its fault."""
    text = original(file)
    return text.replace(mutant[1], mutant[2]) if mutant and file == mutant[0] else text


def own_config():
    """The lines the mod adds to the player's config."""
    lines = [line.split(";")[0].strip() for line in source(CONFIG).splitlines()]
    assert [x for x in lines if x.startswith(("[", "!"))] == ["![actor]"], "one section, added to the game's own"
    return dict(re.split(r"\s*=\s*", x, maxsplit=1) for x in lines if "=" in x)


def strings(lang="eng"):
    return {s.get("id"): s.findtext("text") for s in ET.fromstring(source(TEXTS[lang]).split("?>", 1)[1]).iter("string")}


class Game:
    def __init__(self, mod=True, options=None, setup=None, others=(), config=True, pads=("keyboard",), scripts=None):
        self.lua = L.LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(open(os.path.join(HERE, "pretend_game.lua"), encoding="utf-8").read())
        w = self.w = self.lua.globals().W
        w.ini = self.lua.table_from({**ACTOR, **(own_config() if mod and config else {})})
        w.strings = self.lua.table_from(strings())
        w.textures = self.lua.table_from({"ui\\hall_keys\\" + f[:-4]: True for f in os.listdir(os.path.join(GAMEDATA, PICTURES))})
        w.pads = self.lua.table_from({i: self.lua.table_from(p) if isinstance(p, dict) else p for i, p in enumerate(pads, 1)})
        w.options = self.lua.table_from({"hall_keys/" + k: v for k, v in (options or {}).items()})
        if setup:
            self.lua.execute(setup)
        for name in others:
            self.lua.globals()[name] = self.lua.table()
        code = {name: source(file) for name, file in SCRIPTS.items()} if mod else {}
        code.update(scripts or {})
        names = sorted(code)                                    # the game starts them in this order
        for name in sorted(code, key=lambda n: n != CORE):      # and loads a script when another one asks for it
            w.load(name, code[name])
        w.begin(self.lua.table_from(names))
        self.run(600)

    def do(self, code):
        """Runs Lua in the game. W is the pretend game."""
        self.lua.execute(code)
        return self

    def key(self, name, depth, ms=60, point=0.12, off=0.04):
        self.w.move_key(name, depth, ms, point, off)
        return self

    def run(self, ms):
        end = self.w.clock + ms
        while self.w.clock < end:
            self.w.frame()
        if self.w.fatal:
            raise Failed("the game would have crashed: " + self.w.fatal)
        return self

    def frames(self, since=0):
        """What happened, one dict a frame, from this frame on (len(g.w.trace) is the number of the next one)."""
        return [dict(self.w.trace[i].items()) for i in range(since + 1, len(self.w.trace) + 1)]

    def has(self, state):
        return self.w.real & STATES[state] != 0

    def screen(self):
        """What scripts have drawn on the screen, one dict for each picture and text, the ones in front last."""
        return [dict(p.items()) for p in self.w.look_at_screen().values()]

    speed = property(lambda self: self.w.speed)
    accel = property(lambda self: self.w.walk_accel)
    eyes = property(lambda self: self.w.eye_goal)       # where the camera goes; it gets there a little later
    tilt = property(lambda self: self.w.tilt)
    log = property(lambda self: "\n".join(self.w.log.values()))


class Failed(Exception):
    pass


def check(what, ok, *seen):
    if not ok:
        raise Failed(what + (": " + ", ".join(map(str, seen)) if seen else ""))


def near(what, value, goal, by=0.02):
    check(what, abs(value - goal) <= by * max(1, abs(goal)), "%.3f, not %.3f" % (value, goal))


def run(tests, mutants):
    global mutant
    if len(sys.argv) > 1:
        mutant = mutants[sys.argv[1]]
        if original(mutant[0]).count(mutant[1]) != 1:
            print("the text of mutant %s isn't in %s exactly once" % (sys.argv[1], mutant[0]))
            sys.exit(3)
    bad = 0
    for t in tests:
        try:
            t()
        except Exception as e:
            bad += 1
            print("FAIL %s: %s" % (t.__name__, e if isinstance(e, Failed) else "%s: %s" % (type(e).__name__, str(e).splitlines()[0])))
            if mutant:
                break                                           # caught
    print("%d tests, %d failed" % (len(tests), bad))
    sys.exit(1 if bad else 0)
