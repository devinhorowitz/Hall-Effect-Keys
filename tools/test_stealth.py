"""How loud the player is for other mods: hall_keys.loudness(), and the mods that get it from hall_keys_stealth.script."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pretend_game import CORE, RUN, SCRIPTS, STEALTH, WALK, Game, check, near, run, source  # noqa: E402

F, H = SCRIPTS[CORE], SCRIPTS[STEALTH]
MUTANTS = {
    "always as loud": (F, "    return walk.share\n", "    return 1\n"),
    "quiet in a jump": (F, " or has(level.actor_moving_state(), JUMP + FALL + LANDING) then return 1 end", " then return 1 end"),
    "quiet on landing": (F, "JUMP + FALL + LANDING) then return 1", "JUMP + FALL) then return 1"),
    "quiet in a pause": (F, "or not_for_player() or has(level", "or has(level"),
    "quiet with the option off": (F, "if off or not (s and s.walk_quiet) or", "if off or not s or"),
    "quiet after an error": (F, "if off or not (s and s.walk_quiet) or", "if not (s and s.walk_quiet) or"),
    "asked before there is a player": (F, "if off or not (s and s.walk_quiet) or", "if off or not s.walk_quiet or"),
    "quiet at rest": (F, "walk.shown, walk.share = false, false, nil, 0, 1 end", "walk.shown = false, false, nil, 0 end"),
    "nobody asks": (H, "            mod[what] = function(...)", "            mod[what .. \"_\"] = function(...)"),
    "the question is lost": (H, "return change((...), ask(...))", "return change((...), ask())"),
    "the rest of the answer is lost": (H, "return state, quieter(loud, \"Extended MovementSFX\"), ...", "return state, quieter(loud, \"Extended MovementSFX\")"),
    "every option is a loudness": (H, "if option == \"noise_scale\" then value", "if value ~= nil then value"),
    "not a number": (H, "    if type(loud) ~= \"number\" then return loud end\n", "    if loud == nil then return loud end\n"),
    "a mod without the function": (H, "if type(ask) == \"function\" then", "if mod then"),
    "a mod by another's name": (H, "type(mod) == \"table\" and rawget(mod, what)", "mod and rawget(mod, what)"),
    "not in the log": (H, "    if not told[mod] then", "    if false then"),
    "in the log at every step": (H, "        told[mod] = true\n", ""),
    "in the log once for all": (H, "    if not told[mod] then", "    if not next(told) then"),
    "in the log before it asks": (H, "        if option == \"noise_scale\" then value = quieter(", "        quieter(1, \"Stealth Overhaul Reworked\")\n        if option == \"noise_scale\" then value = quieter("),
    "without the mod itself": (H, "if not (hall_keys and hall_keys.loudness) then return end", "if not hall_keys.loudness then return end"),
    "every step carries all the way": (H, "meters * loud)", "meters)"),
    "every step carries half as far": (H, "meters * loud)", "meters / 2)"),
    "the limit stays": (H, "    set_range(snd_type.monster_step, least, most)\n", ""),
    "the limit outlives the game": (H, "    RegisterScriptCallback(\"actor_on_net_destroy\", after_the_step)      -- the limit would outlive this game\n", ""),
    "another mod's limit is taken away": (H, "set_range(snd_type.monster_step, least, most)", "set_range(snd_type.monster_step, 0, 0)"),
    "another mod's limit isn't heard of": (H, "then least, most = from, to end", "then end"),
    "any limit is taken for one on steps": (H, "if kind == snd_type.monster_step then", "if kind then"),
    "another mod's limit isn't set": (H, "        set_range(kind, from, to)\n", ""),
    "it can't take its limits away": (H, "        clear()\n        least, most = 0, 0\n", "        least, most = 0, 0\n"),
    "its limit comes back": (H, "        clear()\n        least, most = 0, 0\n", "        clear()\n"),
    "another mod's steps carry no further": (H, "least > 0 and math.max(CARRIES, least) or CARRIES", "CARRIES"),
    "another mod's steps carry as far": (H, "        if most > 0 then meters = math.min(meters, most) end\n", ""),
    "a limit at full speed": (H, "    if loud >= 1 then return end\n", ""),
    "an older game": (H, "    if not set_range then return end\n", ""),
    "an older game's step": (H, "    if set_range then\n", "    if true then\n"),
    "every ear hears a crawl": (H, "power * loud < FAINTEST then", "false then"),
    "every crouched step is silent": (H, "power * loud < FAINTEST", "power < 0.2"),
    "a step without an answer": (H, "    elseif flags and type(power)", "    elseif type(power)"),
    "a step without a power": (H, "    elseif flags and type(power) == \"number\" and power", "    elseif flags and power"),
}
CROUCHED = RUN * 0.45

# The two mods in short. The first asks its own function at every step ...
STEPS = """
function get_move_state()
    local state = level.actor_moving_state()
    if bit_and(state, 4096) ~= 0 then return "sprint", 1.7, "more" end
    if bit_and(state, 16) ~= 0 then return "walk", bit_and(state, 32) ~= 0 and 0 or 0.5, "more" end
    return "walk", bit_and(state, 32) ~= 0 and 0.3 or 1, "more"
end
function step()
    how, loud, more = get_move_state()
    return loud
end
"""
# ... and the second one asks for its option when it works out how far the player is heard.
OPTIONS = """
local set = { noise_scale = 1.5, noise = true, handoff = false, other = 7 }
function get_config(option) return set[option], option end
"""
NOISE = """
function radius()
    local state = level.actor_moving_state()
    if bit_and(state, 15) == 0 then return 0 end
    local base = bit_and(state, 4096) ~= 0 and 30 or bit_and(state, 16) ~= 0 and 3 or bit_and(state, 32) ~= 0 and 10 or 20
    return base * stealth_mcm.get_config("noise_scale")
end
"""
MODS = {"footstep_sounds": STEPS, "stealth_mcm": OPTIONS, "stealth_noise": NOISE}
# GAMMA's own Stealth Overhaul has the same script and function, and goes by what is seen alone.
SEEN = """
local set = { memory = 1, crouch = 0.4, icon = true }
function get_config(option)
    if set[option] == nil then printf("!MCM given bad path:%s", option) return end
    return set[option]
end
"""


def loud(g):
    return g.lua.eval("hall_keys.loudness()")


def as_loud_as_fast():
    """What is left of the loudness is what is left of the speed, whatever the player does."""
    for name, setup, first, top in (("standing", None, None, None), ("aiming", "W.zoom = true", None, WALK), ("leaning", None, "Q", WALK),
                                    ("crouched", None, "Ctrl", CROUCHED), ("too tired to run", "W.tired = true", None, WALK)):
        g = Game(setup=setup)
        if first:
            g.key(first, 1).run(400)
        last = 0
        for d in (0.12, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1):
            g.key("W", d).run(400)
            near("%s at %s" % (name, d), loud(g), g.speed / (top or (WALK if g.has("WALK") else RUN)), 0.001)
            check("%s at %s: louder than before" % (name, d), top is None or d > 0.8 or loud(g) > last or last == 1, last, loud(g))
            last = loud(g)
        near("%s, all the way down" % name, last, 1, 0.001)
    near("a crawl", loud(Game().key("Ctrl", 1).run(400).key("W", 0.12).run(400)), 0.15 + 0.85 * 0.02 / 0.75, 0.15)


def louder_step_by_step():
    """For a mod that knows one distance for walking and one for running, the way down is one rise from the first to the last."""
    g, seen = Game(scripts=MODS), []
    for step in range(5, 41):
        g.key("W", step / 40, 30).run(220)
        seen.append(g.lua.eval("stealth_noise.radius()"))
    check("never quieter on the way down", all(b >= a - 0.2 for a, b in zip(seen, seen[1:])), ["%.1f" % x for x in seen])
    near("from half a walk", seen[0], 15 * 0.5, 0.1)
    near("to a full run", seen[-1], 30)


def no_loud_moment():
    """Pressing lightly and letting go, never a frame in which the player is heard further than at that depth."""
    for first, depth, far in ((None, 0.3, 15 * (0.5 + 0.5 * 0.2 / 0.45)), ("Ctrl", 0.3, 4.5 * (0.15 + 0.85 * 0.2 / 0.75))):
        for ms in (20, 60, 300):
            g = Game(scripts=MODS, setup="heard = 0 W.after_update = function() heard = math.max(heard, stealth_noise.radius()) end")
            g.key("W", depth).run(400).key("W", 0).run(300)             # its control is known from here on
            if first:
                g.key(first, 1).run(500)
            g.do("heard = 0")
            for _ in range(3):
                g.key("W", depth, ms).run(700).key("W", 0, ms).run(400)
            near("%s, %d ms" % (first or "standing", ms), g.lua.globals().heard, far, 0.03)


def all_of_it():
    """Whatever this mod has no say in is as loud as ever."""
    def light(**how):
        return Game(**how).key("W", 0.3).run(500)

    check("quieter to begin with", loud(light()) < 0.8)
    check("at rest", loud(Game()) == 1)
    check("let go of", loud(light().key("W", 0).run(300)) == 1)
    check("sprinting", loud(light().key("Shift", 1).run(200)) == 1)
    check("on a ladder", loud(light(setup="W.ladder = true")) == 1)
    check("in a car", loud(light().do("W.vehicle = true").run(100)) == 1)
    check("in a pause", loud(light().do("W.paused = true").run(100)) == 1)
    check("in the game's menu", loud(light().do("W.main_menu = 'opens'").run(100)) == 1)
    check("with the option off", loud(light(options={"main/walk_quiet": False})) == 1)
    check("with the speed left to the game", loud(light(options={"main/walk_on": False})) == 1)
    check("without a depth", loud(light(setup="W.analog = false")) == 1)
    check("walked by a script", loud(Game(setup="W.after_update = function() level.hold_action(17) end").run(500)) == 1)
    g = light(setup="local bad = false W.break_it = function() db.actor.get_actor_walk_accel = nil end").do("W.break_it()").run(100)
    check("after an error", "switched off after an error" in g.log and loud(g) == 1, g.log)
    check("on the way out", loud(light().do("W.send('actor_on_net_destroy')")) == 1)
    g = Game(setup="at_start = {} local real = RegisterScriptCallback function RegisterScriptCallback(...) at_start[#at_start + 1] = hall_keys.loudness() real(...) end")
    check("before there is a player", set(g.lua.globals().at_start.values()) == {1})
    g = light(setup="jumped = {} W.after_update = function() if bit_and(W.real, 896) ~= 0 then jumped[#jumped + 1] = hall_keys.loudness() end end")
    g.do("W.jump_speed = 12").key("Space", 1).run(3000)                 # far enough down for the game to call it a fall
    seen = list(g.lua.globals().jumped.values())
    check("in the air and on landing", len(seen) > 40 and set(seen) == {1}, seen)
    check("and quiet again", loud(g) < 0.8)


def named_in_the_log():
    """A player pastes these lines into a report. So a mod is in there, once, if it really asks how loud the player is."""
    def named(g):
        return [line.split("slower is quieter in ")[1] for line in g.log.splitlines() if "slower is quieter in " in line]

    g = Game(scripts=MODS)
    check("nobody has asked", named(g) == [], g.log)
    for _ in range(3):
        g.do("footstep_sounds.step() stealth_mcm.get_config('other')")
    check("a step", named(g) == ["Extended MovementSFX"], g.log)
    for _ in range(3):
        g.do("footstep_sounds.step() stealth_noise.radius()").key("W", 0.3).run(300)
    check("and a noise", named(g) == ["Extended MovementSFX", "Stealth Overhaul Reworked"], g.log)
    g = Game(scripts={"footstep_sounds": STEPS, "stealth_mcm": SEEN}).key("W", 0.3).run(500)
    g.do("seen = {} footstep_sounds.step() for _, o in ipairs({ 'memory', 'crouch', 'icon' }) do seen[#seen + 1] = stealth_mcm.get_config(o) end")
    check("GAMMA's Stealth Overhaul", named(g) == ["Extended MovementSFX"] and "!" not in g.log, g.log)
    check("has its own answers", list(g.lua.globals().seen.values()) == [1, 0.4, True], list(g.lua.globals().seen.values()))


def the_mods():
    g = Game(scripts=MODS)
    steps, config = g.lua.eval("footstep_sounds"), g.lua.eval("stealth_mcm.get_config")
    check("at rest all is as they say", steps.step() == 1 and config("noise_scale") == (1.5, "noise_scale"), steps.step(), config("noise_scale"))
    for first, depth, volume in ((None, 0.3, 0.3), (None, 0.7, 1), ("Ctrl", 0.3, 0.5)):
        g.key("Ctrl", 1 if first else 0).key("W", depth).run(900)
        near("the steps' volume at %s" % depth, steps.step(), volume * loud(g), 0.001)
        check("and the rest of the answer", steps.how == "walk" and steps.more == "more", steps.how, steps.more)
        near("how far they are heard at %s" % depth, config("noise_scale")[0], 1.5 * loud(g), 0.001)
        check("other options", [config(o) for o in ("noise", "handoff", "other", "none")] == [(True, "noise"), (False, "handoff"), (7, "other"), (None, "none")],
              [config(o) for o in ("noise", "handoff", "other", "none")])


def the_games_own_steps():
    """What stalkers and mutants hear: a step carries as far as the speed asks for, and nobody else's does."""
    def carries(g, power=0.1):
        return g.lua.eval("W.step(%s)" % power)

    def ranges(g):
        return [tuple(r.values()) for r in g.w.ranges.values()]

    for first in (None, "Ctrl"):
        g = Game()
        if first:
            g.key(first, 1).run(500)
        for depth in (0.12, 0.3, 0.5, 0.7, 1):
            near("%s at %s" % (first or "standing", depth), carries(g.key("W", depth).run(400)), 30 * loud(g), 0.001)
            check("only that step", ranges(g.run(20)) == [], ranges(g))
    check("with the option off", carries(Game(options={"main/walk_quiet": False}).key("W", 0.2).run(500)) == 30)
    g = Game().key("W", 0.2).run(500)
    carries(g)
    check("the game ends right after a step", ranges(g) != [] and ranges(g.do("W.send('actor_on_net_destroy')")) == [], ranges(g))

    for name, setting, meters in (("no further than 20 m", (0, 20), 20), ("no further than 50 m", (0, 50), 30), ("at least 45 m", (45, 0), 45), ("at least 10 m", (10, 0), 30),
                                  ("from 40 to 60 m", (40, 60), 40)):
        g = Game().do("set_sound_ai_range(snd_type.monster_step, %d, %d) set_sound_ai_range(7, 1, 2)" % setting)
        near("another mod's: " + name, carries(g.key("W", 0.2).run(500)), meters * loud(g), 0.001)
        check("another mod's is back: " + name, sorted(ranges(g.run(20))) == sorted([setting, (1, 2)]), ranges(g))
        near("and holds at full speed: " + name, carries(g.key("W", 1).run(500)), meters, 0.001)
    g.do("clear_sound_ai_ranges()").key("W", 0.2).run(500)
    near("it has taken it away", carries(g), 30 * loud(g), 0.001)
    check("and it stays away", ranges(g.run(20)) == [], ranges(g))


def steps_in_an_older_game():
    """There they can only be heard or not: not, where no creature could hear one that quiet."""
    def heard(g, power):
        return g.lua.eval("W.step(%s)" % power) == 30

    def old(**how):
        return Game(setup="set_sound_ai_range, clear_sound_ai_ranges = nil", **how)

    standing, crouched = 0.25, 0.1                          # the power of a step in m_stalker.ltx
    g = old().key("Ctrl", 1).run(500)
    for depth, there in ((0.12, False), (0.2, False), (0.3, True), (0.6, True), (1, True)):
        check("a crouched step at %s" % depth, heard(g.key("W", depth).run(400), crouched) is there, loud(g))
    check("as quiet as some mod may have made it", heard(g, 0.01) is True)
    check("a light step", heard(old().key("W", 0.12).run(500), standing) is True)
    check("the lightest there is", heard(old(options={"main/walk_slowest": 5}).key("W", 0.12).run(500), standing) is False)
    check("the option is off", heard(old(options={"main/walk_quiet": False}).key("Ctrl", 1).run(400).key("W", 0.12).run(500), crouched) is True)
    check("other mods don't find the function either", old().lua.eval("set_sound_ai_range == nil and clear_sound_ai_ranges == nil"))
    g = old().key("Ctrl", 1).run(400).key("W", 0.12).run(500).do("W.send('actor_on_footstep', 'x') W.send('actor_on_footstep', 'x', 0.1, true) W.send('actor_on_footstep', 'x', nil, true, {})")


def mods_that_differ():
    """Another version, or another mod of that name: nothing happens to it, and nothing goes wrong here."""
    for name, scripts, setup in (("none", {}, None), ("no such function", {"footstep_sounds": "x = 1", "stealth_mcm": "get_config = 5"}, None),
                                 ("not a script", {}, "footstep_sounds, stealth_mcm = true, 'stealth'")):
        g = Game(scripts=scripts, setup=setup).key("W", 0.3).run(500)
        check(name + ": no error, and nothing in the log", "!" not in g.log and "quieter" not in g.log, g.log)
    g = Game(scripts={"footstep_sounds": "function get_move_state() return 'walk' end", "stealth_mcm": "function get_config() return 'high' end"}).key("W", 0.3).run(500)
    check("answers without a number", g.lua.eval("footstep_sounds.get_move_state()")[:2] == ("walk", None) and g.lua.eval("stealth_mcm.get_config('noise_scale')") == "high")
    Game(mod=False, scripts={"hall_keys_stealth": source(H), **MODS}).run(500)


TESTS = [as_loud_as_fast, louder_step_by_step, no_loud_moment, all_of_it, named_in_the_log, the_mods, the_games_own_steps, steps_in_an_older_game, mods_that_differ]

if __name__ == "__main__":
    run(TESTS, MUTANTS)
