"""Beside Head Look (https://github.com/devinhorowitz/Head-Look), which leans the player by the tilt of the head: with
the same keys and the same number. docs/OTHER-MODS.md says how the two share them.

It is played by a short stand-in here, and by its real scripts as well if there is a clone of it beside this one, or
where the environment variable HEAD_LOOK says.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pretend_game import CORE, CROUCH, DISPLAY, ROOT, SCRIPTS, STAND, Game, check, near, run, strings  # noqa: E402
from test_display import above, keys  # noqa: E402

F, V = SCRIPTS[CORE], SCRIPTS[DISPLAY]

# What it does about leaning, as far as this mod can tell: head_look_lean.script in short.
LEAN = """
local full, side, share, asked = nil, 0, 0, 0
local function running()
    local state = level.actor_moving_state()
    return bit_and(state, 15) ~= 0 and bit_and(state, 48) == 0 and not axr_main.weapon_is_zoomed
end
local function give_back(actor)
    if full then actor:set_actor_lookout_coef(full) end
    full, side = nil, 0
end
function let_go(actor)
    asked, side = 0, 0
    if bit_and(level.actor_moving_state(), 24576) == 0 then give_back(actor) end     -- while the game leans, it leans by that number
end
function pressed(actor, dik)
    local action = dik_to_bind(dik)
    if action == key_bindings.kL_LOOKOUT or action == key_bindings.kR_LOOKOUT then give_back(actor) end
end
function follow(actor, tilt, start, most)
    local way, by = tilt < 0 and -1 or 1, math.abs(tilt)
    if by < start or get_console_cmd(1, "g_lookout_toggle") or asked == 0 and running() then return let_go(actor) end
    asked, share = way, math.max(0.05, math.min(1, (by - 0.8 * start) / (most - 0.8 * start)))
    local left, right = bind_to_dik(key_bindings.kL_LOOKOUT), bind_to_dik(key_bindings.kR_LOOKOUT)
    local finger = key_state(left) == 1 and left or key_state(right) == 1 and right
    if finger then
        give_back(actor)
        if finger == (way < 0 and left or right) then level.hold_action(finger) end
        return
    end
    side = way
    level.hold_action(way < 0 and left or right)
    full = full or actor:get_actor_lookout_coef()
    actor:set_actor_lookout_coef(full * share)
end
function leaning() return side * share end
function wish() return asked * share end
"""
# The first release, 0.2.0, doesn't tell what the head asks for, lets go of a key under a finger, and leans in a run too.
FIRST = LEAN
for line, instead in (("function wish() return asked * share end\n", ""), ("        if finger == (way < 0 and left or right) then level.hold_action(finger) end\n", ""), (" or asked == 0 and running()", "")):
    assert FIRST.count(line) == 1
    FIRST = FIRST.replace(line, instead)

# and head_look_compat.script: the picture shows the head's lean as the key's depth
COMPAT = """
function leans_itself() return false end
function show_leans()
    local draw = hall_keys_display.draw
    hall_keys_display.draw = function(depths, down, frame, goes, s, ...)
        local lean = head_look_lean.leaning()
        if lean ~= 0 then
            depths = setmetatable({ lean_left = math.max(0, -lean) * s.full, lean_right = math.max(0, lean) * s.full }, { __index = depths })
        end
        return draw(depths, down, frame, goes, s, ...)
    end
end
"""

# The rest of it is about the view. This is what calls the above, as head_look.script does.
START, MOST = 12, 28
MAIN = """
tilt = 0
function on_game_start()
    RegisterScriptCallback("actor_on_first_update", function() head_look_compat.show_leans() end)
    RegisterScriptCallback("on_key_press", function(dik) head_look_lean.pressed(db.actor, dik) end)
    RegisterScriptCallback("actor_on_update", function()
        if actor_menu.is_hud_free() and not db.actor:get_attached_vehicle() and bit_and(level.actor_moving_state(), 4096) == 0 then
            head_look_lean.follow(db.actor, tilt, %d, %d)
        else
            head_look_lean.let_go(db.actor)
        end
    end)
end
""" % (START, MOST)


def real_scripts():
    """The scripts of a clone, or nothing."""
    for place in (os.environ.get("HEAD_LOOK"), os.path.join(os.path.dirname(ROOT), "Head-Look")):
        if place and os.path.isdir(os.path.join(place, "gamedata", "scripts")):
            return [open(os.path.join(place, "gamedata", "scripts", name + ".script"), "rb").read().decode("cp1251") for name in ("head_look_lean", "head_look_compat")]
    assert not os.environ.get("HEAD_LOOK"), "HEAD_LOOK is set, but there is no Head Look"


VERSIONS = [("its first release", FIRST, COMPAT), ("the newest", LEAN, COMPAT)]
if real_scripts():
    VERSIONS.append(("its real scripts", *real_scripts()))
OWN = 1.2                       # the game's own number for the lean; 1 unless some mod sets it


class Both(Game):
    """name: of its main script. The game goes by the alphabet, so a name says who hears of things first.
    types: False for a keyboard that sends no letters, so this mod presses the keys."""
    def __init__(self, version, name="head_look", setup="", options=None, types=True):
        self.what, lean, compat = version
        self.what += "" if types else ", keys pressed by this mod"
        self.name, self.knows = name, "function wish()" in lean
        more = {} if types else {"xinput/device": "silent", "xinput/crouch": "rs_down", "xinput/jump": "rs_up"}
        super().__init__(setup="W.look, W.types = %s, %s W.where.Ctrl = 'rs_down' W.where.Space = 'rs_up' " % (OWN, str(types).lower()) + setup,
                         options={**more, **(options or {})}, scripts={"head_look_lean": lean, "head_look_compat": compat, name: MAIN})

    def head(self, degrees):
        return self.do("%s.tilt = %s" % (self.name, degrees))

    def rest(self):
        self.head(0).run(500)
        check("%s: upright in the end, and the number is the game's" % self.what, not self.has("LEAN") and self.w.look == OWN, self.w.look)
        check("no error", "!" not in self.log, self.log)


def by_head(degrees):
    return 45 * OWN * max(0.05, min(1, (abs(degrees) - 0.8 * START) / (MOST - 0.8 * START)))


def by_finger(depth):
    return 45 * OWN * (0.15 + 0.85 * min(1, max(0, (depth - 0.1) / 0.75)))


def games(kinds=(True, False), **more):
    for version in VERSIONS:
        for name in ("a_head_look", "head_look"):               # before this mod, and after it
            for types in kinds:
                yield Both(version, name, types=types, **more)


def another_key():
    """The key that the head holds isn't the one under the finger, so what moves isn't its control."""
    for g in games():
        near("%s: the head leans" % g.what, g.head(-20).run(500).tilt, -by_head(20))
        near("the crouch key's first press", g.key("Ctrl", 0.6).run(400).eyes, STAND - (STAND - CROUCH) * 0.5 / 0.75, 0.006)
        near("the lean goes on", g.tilt, -by_head(20))
        near("and by the finger", g.head(0).run(300).key("Q", 0.4).run(400).tilt, -by_finger(0.4))
        g.key("Ctrl", 0).key("Q", 0).run(400).rest()


def the_same_side():
    """The further of the two counts, and none of it shows when one takes over from the other."""
    for degrees, depth in ((24, 0.25), (14, 0.6), (-24, 0.25), (-14, 0.6)):
        key, side = ("Q", -1) if degrees < 0 else ("E", 1)
        for g in games():
            head, finger = by_head(degrees), by_finger(depth)
            both = max(head, finger) if g.knows else finger
            n = len(g.head(degrees).run(500).w.trace)
            near("%s: head at %d, finger at %s" % (g.what, degrees, depth), side * g.key(key, depth).run(400).tilt, both)
            way = [side * f["tilt"] for f in g.frames(n)]
            check("no further than that on the way", max(way) <= max(both, head) * 1.001 and min(way) > min(head, 45 * OWN * 0.15) * 0.999, way[:12])
            n = len(g.w.trace)
            near("the head again", side * g.key(key, 0).run(400).tilt, head)
            way = [side * f["tilt"] for f in g.frames(n)]
            check("nor when it is let go of", max(way) <= max(both, head) * 1.001, way[:16])
            if g.knows:
                check("nor upright in between", min(way) >= min(both, head) * 0.999, way[:16])
            g.rest()


def the_other_side():
    """The finger wins."""
    for g in games():
        n = len(g.head(24).run(500).w.trace)
        near(g.what, g.key("Q", 0.5).run(400).tilt, -by_finger(0.5))
        near("the head again", g.key("Q", 0).run(400).tilt, by_head(24))
        way = [f["tilt"] for f in g.frames(n)]
        check("no further than that on the way, either way", max(way) <= by_head(24) * 1.001 and min(way) >= -by_finger(0.5) * 1.001, max(way), min(way))
        g.rest()


def walking_and_running():
    """The head doesn't begin a lean in a run. A light press is a walk for the game too, so there it does."""
    for g in games():
        if g.knows:
            check("%s: not out of a run" % g.what, not g.key("W", 1).run(500).head(-20).run(500).has("LEAN"), g.tilt)
            near("out of a light press", g.key("W", 0.3).run(600).tilt, -by_head(20))
            near("and there it goes on", g.key("W", 1).run(600).tilt, -by_head(20))
            g.key("W", 0).run(300).rest()


def a_press_that_nobody_heard():
    """It came while the game's menu was open, or while the game took no keys, as in some scenes; or another mod keeps it to
    itself. Then the finger is there all at once, and the number is still Head Look's."""
    taken = "RegisterScriptCallback('on_before_key_press', function(dik, bind, off, flags) if W.taken then flags.ret_value = false end end) "
    for stop, go in (("W.main_menu = 'opens'", "W.main_menu = nil"), ("W.main_menu = 'opens' W.by_mouse = true", "W.main_menu = nil"),
                     ("W.input_off = true", "W.input_off = false"), ("W.taken = true", "W.taken = false")):
        for g in games(setup=taken):
            if g.knows:
                g.head(-20).run(500).do(stop).run(100).key("Q", 0.6).run(200).do(go).run(400)
                near("%s, %s: by the finger" % (stop, g.what), g.tilt, -by_finger(0.6))
                near("by the head", g.key("Q", 0).run(400).tilt, -by_head(20))
                g.rest()


def a_key_without_a_depth():
    for g in games(setup="W.where.E = nil "):
        near("%s: the game's own lean" % g.what, g.head(14).run(500).key("E", 1).run(400).tilt, 45 * OWN)
        near("the head again", g.key("E", 0).run(400).tilt, by_head(14))
        g.rest()


def the_option_is_off():
    """Then this mod keeps out of the lean, and the number is Head Look's alone."""
    for g in games(options={"main/lean_on": False}):
        near(g.what, g.head(-20).run(500).tilt, -by_head(20))
        near("the finger's is the game's", g.key("Q", 0.4).run(400).tilt, -45 * OWN)
        near("the head again", g.key("Q", 0).run(400).tilt, -by_head(20))
        g.rest()


def an_error_of_theirs():
    """Or another mod with a script of that name: whatever it answers, the finger's lean stays as it is."""
    for body in ("function wish() error('theirs') end", "function wish() return 0 / 0 end", "function wish() end", "function wish() return 'left' end", "wish = 7", ""):
        g = Game(scripts={"head_look_lean": body, "another": "function on_game_start() local loaded = head_look_lean.wish end"}).key("Q", 0.4).run(400)
        near(body, g.tilt, -45 * (0.15 + 0.85 * 0.3 / 0.75))
        check("no error", "!" not in g.log, g.log)
    near("not a script at all", Game(setup="head_look_lean = 7").key("Q", 0.4).run(400).tilt, -45 * (0.15 + 0.85 * 0.3 / 0.75))
    for answer, tilt in (("-5", -45), ("5", -45 * (0.15 + 0.85 * 0.3 / 0.75))):
        near("from -1 to 1", Game(scripts={"head_look_lean": "function wish() return %s end" % answer, "another": "function on_game_start() local loaded = head_look_lean.wish end"})
             .key("Q", 0.4).run(400).tilt, tilt)


def on_the_screen():
    """The key that the head holds shows how far the head leans. There is nothing missing, so nothing is said to be."""
    for g in games():
        k = keys(g.head(-20).run(500))
        near("%s: as far as the head leans" % g.what, k["Q"]["at"], 0.85 * by_head(20) / (45 * OWN), 0.011)
        check("as a key that is down", k["Q"]["lit"] and not k["E"]["lit"] and k["E"]["at"] == 0, k["Q"])
        check("all the way", keys(g.head(-40).run(3000))["Q"]["at"] >= 0.84, keys(g)["Q"]["at"])
        check("no key lacks anything", above(g) == "", above(g))
        near("a finger on it: its own depth", keys(g.key("Q", 0.4).run(1500))["Q"]["at"], 0.4, 0.011)
        check("nor now", above(g) == "", above(g))
        g.key("Q", 0).run(300).rest()
        check("at rest", keys(g)["Q"]["at"] == 0 and not keys(g)["Q"]["lit"])


def what_a_key_lacks():
    """That goes by what the keyboard sends. The head's lean is no depth of a key, though it looks like one on the screen."""
    for g in games():
        g.head(-40).run(1000).do("W.input_off = true").run(1500)
        check("%s: the game takes no keys, as in some scenes" % g.what, above(g) == "", above(g))
    for g in games((True,), setup="W.zoom, W.analog = true, false "):   # aiming, because no lean begins in a run
        g.head(-40).run(1000).key("W", 1).run(1500)
        check("%s: a key without a depth, beside it" % g.what, g.has("LEAN") and above(g) == strings()["st_hall_keys_no_depth"] % "W", above(g))


TESTS = [another_key, the_same_side, the_other_side, walking_and_running, a_press_that_nobody_heard, a_key_without_a_depth, the_option_is_off, an_error_of_theirs, on_the_screen, what_a_key_lacks]

MUTANTS = {
    "the head doesn't count beside a finger": (F, "max(by_head(part), s.lean_least", "max(0, s.lean_least"),
    "it counts on the wrong side": (F, "part == \"lean_left\" and -wish or wish", "part == \"lean_right\" and -wish or wish"),
    "the two add up": (F, "tilt.base * max(by_head(part), s.lean_least + (1 - s.lean_least) * ramp(d, START, s.full))", "tilt.base * min(1, by_head(part) + s.lean_least + (1 - s.lean_least) * ramp(d, START, s.full))"),
    "an error of theirs is ours": (F, "local ok, answer = pcall(type(mod) == \"table\" and rawget(mod, what), ...)", "local ok, answer = true, type(mod) == \"table\" and rawget(mod, what) and mod[what](...)"),
    "it has to be a script": (F, "type(mod) == \"table\" and rawget(mod, what)", "mod and rawget(mod, what)"),
    "the head's number is taken for the game's": (F, "        head_look(\"pressed\", actor, dik)", "        --"),
    "a light press is a run": (F, "        later(level.hold_action, walk.key)\n", ""),
    "wild wishes come true": (F, "wish == wish and max(0, min(1, part == \"lean_left\" and -wish or wish)) or 0", "part == \"lean_left\" and -wish or wish"),
    "the key that the head holds is under a finger": (F, "    if by_hand(dik) then\n        hand[key[1]] = frame\n        read(now, key[1])\n    end\n    if not_for_player()", "    hand[key[1]] = frame\n    read(now, key[1])\n    if not_for_player()"),
    "the head's lean is a key's depth": (V, "look_for_lacks(own or depths,", "look_for_lacks(depths,"),
    "the keyboard's own depths are missing": (F, ", s.show and line or nil, depths)", ", s.show and line or nil)"),
    "the number stays after the finger": (F, "if not (by_hand(dik) and has_depth(dik, part, now)) then return straighten(actor) end", "if not (by_hand(dik) and has_depth(dik, part, now)) then return end"),
}

if __name__ == "__main__":
    run(TESTS, MUTANTS)
