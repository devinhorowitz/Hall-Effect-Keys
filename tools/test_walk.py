"""Walking: how fast the player goes at each depth, and that everything else stays the game's own."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pretend_game import CORE, READER, RUN, SCRIPTS, WALK, Game, check, near, run  # noqa: E402

F, X = SCRIPTS[CORE], SCRIPTS[READER]
MUTANTS = {
    "never slower": (F, "walk.mine = walk.base * scale", "walk.mine = walk.base"),
    "no walk key": (F, "later(level.hold_action, walk.key)", ""),
    "walks at once": (F, "local SETTLE_MS = 100", "local SETTLE_MS = -1"),
    "speed not put back": (F, "    restore_speed(actor)\n    if walk.frame", "    if walk.frame"),
    "walking as fast as running": (F, "ramp(d, START, s.walk_until)) / run", "ramp(d, START, s.walk_until))"),
    "aiming like running": (F, "has(state, LOOKOUT) or axr_main.weapon_is_zoomed then", "has(state, LOOKOUT) then"),
    "leaning like running": (F, "if crouched or has(state, LOOKOUT) or", "if crouched or"),
    "crouching like running": (F, "if crouched or has(state, LOOKOUT) or", "if has(state, LOOKOUT) or"),
    "tired at running speed": (F, " or (has(state, WALK) and walk.held ~= frame - 1)", ""),
    "its own walk key counts": (F, "has(state, WALK) and walk.held ~= frame - 1", "has(state, WALK)"),
    "sprint slowed": (F, "has(state, SPRINT) or ", ""),
    "sprint key too late": (F, "now - sprint_at < 400", "false"),
    "ladder slowed": (F, "or has(state, CLIMB) or now", "or now"),
    "low crouch by accident": (F, " and now >= duck.wait and", " and"),
    "low crouch with the key half down": (F, " and duck.frame < frame - 1\n", "\n"),
    "walk key while crouched": (F, "and not crouched and now >= duck.wait and duck.frame < frame - 1", ""),
    "dead key ignored": (F, "if walk.blind >= frame - 1 or ", "if "),
    "no depth is a full press": (F, "    return k.known\n", "    return depths[part] > 0\n"),
    "a resting finger is a full press": (F, "elseif k.known and not k.shown and", "elseif k.known and"),
    "a resting finger is a worn stick": (X, "    if still then return end\n    still = true\n    for _, v in pairs(at) do still = still and v == 0 end\n", ""),
    "a key that is up counts": (F, "if is_down(PARTS[i]) then d = max", "if true then d = max"),
    "a hidden key is deeper than the one that hides it": (F, "min(last[part], -d) or 0", "last[part] or 0"),
    "stopped player moves": (F, "if now == 0 then return end", ""),
    "saved speed kept": (F, "if not (walk.mine and abs(now - walk.mine) < 0.001) then walk.base = now end", "walk.base = now"),
    "other mod's speed lost": (F, "walk.base = now end", "walk.base = walk.base or now end"),
    "hidden key stays": (F, "exec_console_cmd(\"unbind accel\")", ""),
    "own key replaced": (F, "if bind_to_dik(key_bindings.kACCEL) == 0 then exec", "if true then exec"),
    "own key taken away": (F, "if dik_to_bind(HIDDEN_KEY) == key_bindings.kACCEL then exec", "if true then exec"),
    "another action's key held": (F, "return dik_to_bind(dik) == key_bindings.kACCEL and dik or nil", "return dik"),
    "walk toggle ignored": (F, " or get_console_cmd(1, \"g_walk_toggle\") then return nil end", " then return nil end"),
    "errors not caught": (F, "if not ok then fail(result) end", "if not ok then error(result) end"),
    "values kept after an error": (F, "    for i = 1, #LET_GO do pcall(LET_GO[i], db.actor) end                -- one of them may be what fails\n", ""),
    "others' errors caught here": (F, "    later(level.hold_action, walk.key)\n", "    level.hold_action(walk.key)\n"),
    "flips at the line": (F, "local GAP = 0.05", "local GAP = -0.05"),
    "a quick press runs below the line": (F, "(walk.runs and d >= s.walk_until - GAP)", "(not walk.light and d >= s.walk_until - GAP)"),
    "runs on in the next press": (F, "walk.runs, walk.light, walk.since, walk.shown = false, false, nil, 0 end", "walk.light, walk.since, walk.shown = false, nil, 0 end"),
}


def walk_speed(d):
    return WALK * (0.5 + 0.5 * min(1, max(0, (d - 0.1) / 0.45)))


def run_speed(d):
    return RUN * (0.6 + 0.4 * min(1, max(0, (d - 0.55) / 0.3)))


def share(d):
    """Of the game's own speed while aiming, leaning or crouched."""
    return 0.3 + 0.7 * min(1, max(0, (d - 0.1) / 0.75))


def full_press():
    g = Game().key("W", 1, 40).run(400)
    near("speed", g.speed, RUN)
    check("it runs", not g.has("WALK"))
    g.key("W", 0, 40).run(300)
    check("the walking speed is the game's again", g.accel == WALK, g.accel)
    check("no walking on the way down or up", not any(f["real"] & 32 for f in g.frames()))


def quick_or_slow():
    """The same depth is the same speed, however fast the finger gets there, and whatever it did before."""
    for step in (6, 12, 18, 20, 21, 22, 23, 24, 30, 34, 40):
        d, got = step / 40, []
        for ms in (20, 60, 800):
            got.append(Game().key("W", d, ms).run(ms + 500).speed)
        got.append(Game().key("W", 1, 40).run(300).key("W", 0, 1).run(300).key("W", d, 1).run(600).speed)     # within a frame
        near("at %s, from rest" % d, max(got), min(got), 0.001)
        near("at %s" % d, got[0], walk_speed(d) if d <= 0.55 else run_speed(d))      # a stick shows a hair less than 0.55


def light_press():
    for d in (0.15, 0.3, 0.5):
        g = Game().key("W", d).run(500)
        near("speed at %s" % d, g.speed, walk_speed(d))
        check("the game sees a walk", g.has("WALK"))


def running_press():
    for d in (0.6, 0.7, 0.8, 0.9):
        g = Game().key("W", d).run(500)
        near("speed at %s" % d, g.speed, run_speed(d))
        check("the game sees a run", not g.has("WALK"))


def sweep(g, keys=("W",), down=False):
    """The speed at every depth, slowly from one end to the other."""
    steps = [x / 40 for x in range(5, 41)]
    out = []
    for d in reversed(steps) if down else steps:
        for k in keys:
            g.key(k, d, 30)
        out.append(g.run(260).speed)
    return out


def deeper_is_faster():
    for setup in (None, "W.zoom = true", "W.tired = true", "W.zoom = true W.tired = true", "W.toggle.g_walk_toggle = true"):
        for keys in (("W",), ("S",), ("A", "S")):
            s = sweep(Game(setup=setup), keys)
            check("%s, %s: never slower on the way down" % (keys, setup), all(b >= a - 0.4 for a, b in zip(s, s[1:])), ["%.1f" % x for x in s])
            s = sweep(Game(setup=setup), keys, down=True)
            check("%s, %s: never faster on the way up" % (keys, setup), all(b <= a + 0.4 for a, b in zip(s, s[1:])), ["%.1f" % x for x in s])


def no_burst():
    """A light press starts slow. Only the very first one may be fast, for the frames its depth comes late."""
    for lag in range(4):
        g = Game(setup="W.lag = %d" % lag)
        for allowed in (lag, 0):
            n = len(g.w.trace)
            g.key("W", 0.3).run(600)
            fast = [f for f in g.frames(n) if f["speed"] > walk_speed(0.3) * 1.05]
            check("depth %d frames late: at most %d fast frames" % (lag, allowed), len(fast) <= allowed, len(fast))
            near("speed", g.speed, walk_speed(0.3))
            g.key("W", 0).run(600)


def feathering():
    """A finger that stays on the key and presses it as lightly as it can: never a moment at full speed."""
    g = Game()
    n = len(g.w.trace)
    g.key("W", 0.16, 60, 0.18).run(30000)                           # it rests on the key, and there is no letter yet
    check("stands", max(f["speed"] for f in g.frames(n)) == 0)
    for depth, off in ((0.2, 0.04), (0.08, 0.04), (0.18, 0.04), (0.05, 0.04), (0.2, 0), (0, 0), (0.3, 0), (0, 0), (0.1, 0)):
        g.key("W", depth, 60, 0.18, off).run(1000)                  # the letter stays, at the end even at a depth of 0
        near("slow at %s" % depth, g.speed, walk_speed(depth))
    check("never fast", max(f["speed"] for f in g.frames(n)) < walk_speed(0.3) * 1.02, max(f["speed"] for f in g.frames(n)))
    for key in ("A", "S", "D"):                                     # and with the others, one after the other
        n = len(g.w.trace)
        g.key("W", 0).key(key, 0.12, 60, 0.15).run(1200).key(key, 0.16, 30, 0.15).run(300).key(key, 0.08, 30, 0.15).run(300).key(key, 0).run(100)
        check("%s: never fast" % key, 0 < max(f["speed"] for f in g.frames(n)) < walk_speed(0.2), max(f["speed"] for f in g.frames(n)))


def letting_go():
    """The depth may be gone a few frames before the letter: that is no full press."""
    g = Game().key("W", 0.3).run(500)
    n = len(g.w.trace)
    g.do("W.pads[1] = {}").run(100)                                 # at rest, but the letter is still down
    check("no burst at the end", max(f["speed"] for f in g.frames(n)) < walk_speed(0.3) * 1.05)


def one_frame_jumps():
    """Between walking and running the speed goes straight to where it belongs."""
    g = Game().key("W", 0.5).run(500)
    n = len(g.w.trace)
    g.key("W", 0.6, 20).run(300)
    check("no peak on the way up", max(f["speed"] for f in g.frames(n)) < run_speed(0.6) * 1.05, max(f["speed"] for f in g.frames(n)))


def holds_still_at_the_line():
    """A key that rests near the line doesn't flip between walking and running, however fast it wobbles."""
    for ms in (60, 250):
        g = Game().key("W", 0.58).run(400)
        check("it runs", not g.has("WALK"))
        n = len(g.w.trace)
        for i in range(20):
            g.key("W", 0.58 if i % 2 else 0.53, 20).run(ms)
        changes = [f["real"] & 32 for f in g.frames(n)]
        check("every %d ms: walk and run don't take turns" % ms, sum(a != b for a, b in zip(changes, changes[1:])) <= 1)


def nothing_without_depth():
    """No keyboard with depth: frame by frame the same game as without the mod."""
    for seed in range(4):
        for pads, more in (((), ""), (("keyboard",), "W.analog = false"), ((), "W.no_xinput = true")):
            games = [Game(mod, setup=more, pads=pads) for mod in (True, False)]
            for g in games:
                r = random.Random(seed)
                for _ in range(120):
                    g.key(r.choice(["W", "A", "S", "D", "Q", "E", "Ctrl", "Shift", "Up"]), r.choice([0, 0, 1, 1, 0.5]), r.choice([20, 60, 150]))
                    g.do(r.choice(["W.zoom = not W.zoom", "W.tired = not W.tired", "", "", "", "W.ceiling = W.ceiling == nil and 1.5 or nil",
                                   "W.ladder = not W.ladder", "W.air = not W.air"]))
                    g.run(r.choice([50, 200, 400]))
            a, b = games[0].frames(), games[1].frames()
            check("seed %d %s: as many frames" % (seed, more), len(a) == len(b))
            for x, y in zip(a, b):
                check("seed %d %s: the same at %d" % (seed, more, x["t"]), x == y, x, y)


def dead_key():
    """A direction without depth counts as pressed all the way, beside one that has it too."""
    g = Game().key("Up", 1).run(400)
    near("alone", g.speed, RUN)
    g = Game().key("D", 0.3).run(400)
    near("the other one alone", g.speed, walk_speed(0.3))
    g.key("Up", 1).run(400)
    near("both", g.speed, RUN)


def keys_that_are_up():
    """Only the keys the game moves by count, not one that is down but hasn't sent its letter, or one another key hides."""
    g = Game().key("W", 0.2).key("D", 0.45, 60, 0.5).run(500)
    near("no letter from it yet", g.speed, walk_speed(0.2))
    g = Game().key("S", 1).run(300).key("W", 1).run(200).key("S", 0, 20).run(200).key("W", 0.2).run(500)
    near("let go of behind another one", g.speed, walk_speed(0.2))
    g = Game().key("S", 1).run(300).key("W", 1).run(200).key("S", 0.06).run(200).key("W", 0.2).key("D", 0.2).run(500)
    near("almost let go of", g.speed, walk_speed(0.2))


def sprinting():
    for depth in (1, 0.3):
        g = Game().key("W", depth).run(500).key("Shift", 1).run(150).key("Shift", 0).run(500)
        check("sprints at %s" % depth, g.has("SPRINT"))
        near("speed", g.speed, RUN * 2.08)
        g.key("Shift", 1).run(100).key("Shift", 0).run(700)
        near("back to the key's own speed", g.speed, RUN if depth == 1 else walk_speed(0.3))
    g = Game(setup="W.toggle.g_sprint_toggle = false").key("W", 0.3).run(500).key("Shift", 1).run(1200)
    near("holding the sprint key", g.speed, RUN * 2.08)


def slower_stances():
    """Aiming, leaning and crouching have one speed in the game. It goes over the whole press, not just the walking part."""
    for name, setup, first, top in (("aiming", "W.zoom = true", None, WALK), ("leaning", None, "Q", WALK), ("crouched", None, "Ctrl", RUN * 0.45),
                                    ("aiming in a crouch", "W.zoom = true", "Ctrl", WALK * 0.45)):
        g, seen = Game(setup=setup), []
        if first:
            g.key(first, 1).run(400)
        for d in (0.15, 0.3, 0.5, 0.6, 0.7, 0.8, 0.9):
            near("%s at %s" % (name, d), g.key("W", d).run(400).speed, top * share(d))
            seen.append(g.speed)
        check("%s: faster with each step" % name, all(b > a * 1.05 for a, b in zip(seen, seen[1:6])), seen)
    near("as slow as asked for", Game(setup="W.zoom = true", options={"main/aim_slowest": 60}).key("W", 0.12).run(400).speed, WALK * 0.6, 0.05)


def crouching():
    """Crouching out of a light walk is the game's normal crouch, never the low one."""
    for ms in (20, 60, 200):
        for toggle in ("true", "false"):
            g = Game(setup="W.toggle.g_crouch_toggle = " + toggle).key("W", 0.3).run(500).key("Ctrl", 1, ms).run(700)
            check("crouched", g.has("CROUCH"))
            near("light press, crouched", g.speed, RUN * 0.45 * share(0.3))
            near("full press, crouched", g.key("W", 1).run(300).speed, RUN * 0.45)
            near("walks on", g.key("W", 0.3).run(300).key("Ctrl", 0, ms).run(700).speed, walk_speed(0.3))
            check("never in low crouch", all(f["box"] != 2 for f in g.frames()))
    for where in ("ladder", "air"):
        g = Game(setup="W.%s = true" % where).key("W", 0.3).key("Ctrl", 1).run(3000).do("W.%s = false" % where).run(500)
        check("%s: nor with the key down for long before" % where, g.has("CROUCH") and all(f["box"] != 2 for f in g.frames()))


def tired():
    near("full press", Game(setup="W.tired = true").key("W", 1).run(400).speed, WALK)
    near("light press", Game(setup="W.tired = true").key("W", 0.3).run(400).speed, walk_speed(0.3))


def ladder():
    near("the game's own speed", Game(setup="W.ladder = true").key("W", 0.3).run(400).speed, RUN * 0.5)


def diagonal():
    """Two keys share one stick, and a stick stays in a circle: all the way down is still full speed."""
    g = Game().key("W", 1).key("D", 1).run(400)
    near("both all the way", g.speed, RUN)
    near("both lightly", g.key("W", 0.3).key("D", 0.3).run(500).speed, walk_speed(0.3))


def a_camera_stops_the_player():
    """Another mod saves the speed, sets 0, and puts it back later, whichever moment it picks."""
    stop, back = "saved = db.actor:get_actor_walk_accel() db.actor:set_actor_walk_accel(0)", "db.actor:set_actor_walk_accel(saved)"
    for when in (stop, "W.after_update = function() %s W.after_update = nil end" % stop,
                 "local done RegisterScriptCallback('on_key_hold', function() if not done then done = true %s end end)" % stop):
        g = Game().key("W", 0.3).run(500).do(when).run(500)
        check("the player stands", g.speed == 0, g.speed)
        g.do(back).run(300)
        near("walks on", g.speed, walk_speed(0.3))
        near("runs", g.key("W", 1).run(300).speed, RUN)
        g.key("W", 0).run(200)
        check("the game's speed in the end", g.accel == WALK, g.accel)


def another_mod_sets_the_speed():
    g = Game().key("W", 0.3).run(500).do("db.actor:set_actor_walk_accel(9.2)").run(300)
    near("light press", g.speed, walk_speed(0.3) * 0.8)
    near("full press", g.key("W", 1).run(300).speed, RUN * 0.8)
    g.key("W", 0).run(200)
    check("theirs in the end", g.accel == 9.2, g.accel)
    # whoever looks at the speed after an update sees the game's own
    g = Game(setup="W.seen = {} W.after_update = function() W.seen[db.actor:get_actor_walk_accel()] = true end").key("W", 0.3).run(500)
    check("others see the game's own speed", list(g.w.seen.keys()) == [WALK], list(g.w.seen.keys()))


def walk_key():
    g = Game()
    check("a hidden key while playing", list(g.w.console.values()) == ["bind accel kCUSTOM77"], list(g.w.console.values()))
    g.do("W.send('actor_on_net_destroy')")
    check("taken away on leaving", g.w.bind.kACCEL[1] == 0)
    g.key("W", 0.3).run(200)
    # the player's own, in either slot, however the game answers
    for keys in ([45, 0], [0, 45], [45, 46]):
        for one in ("true", "false"):
            g = Game(setup="W.first_slot_only = %s W.bind.kACCEL = { %s, %s }" % (one, *keys)).key("W", 0.3).run(500)
            check("a walk", g.has("WALK"))
            near("speed", g.speed, walk_speed(0.3))
            check("the player's own keys stay", all(k in g.w.bind.kACCEL.values() for k in keys if k), list(g.w.bind.kACCEL.values()))
            check("theirs is used", len(g.w.console) == 0 or (one == "true" and keys == [0, 45]), list(g.w.console.values()))
            g.do("W.send('actor_on_net_destroy')")
            check("and are all there is in the end", list(g.w.bind.kACCEL.values()) == keys, list(g.w.bind.kACCEL.values()))
    # a key that does something else as well would do that instead
    g = Game(setup="W.bind.kACCEL = { 33, 0 } W.bind.kCROUCH = { 33, 0 } W.toggle.g_crouch_toggle = false").key("W", 0.3).run(500)
    check("a shared key isn't used", all(f["box"] == 0 for f in g.frames()))
    for setup, options in (("W.toggle.g_walk_toggle = true", {}), (None, {"main/walk_quiet": False})):
        g = Game(setup=setup, options=options).key("W", 0.3).run(500)
        check("no walk key wanted", not g.has("WALK") and len(g.w.console) == 0, list(g.w.console.values()))
        near("as slow", g.speed, walk_speed(0.3))


def switched_off():
    g = Game(options={"main/walk_on": False}).key("W", 0.3).run(500)
    near("the game's own speed", g.speed, RUN)
    check("no key taken", len(g.w.console) == 0)


def options_change():
    g = Game().key("W", 0.3).run(500).do("W.options['hall_keys/main/walk_slowest'] = 100 W.send('on_option_change')").run(400)
    near("takes effect at once", g.speed, WALK)
    g.do("W.options['hall_keys/main/walk_on'] = false W.send('on_option_change')").run(400)
    near("off", g.speed, RUN)
    check("the hidden key is gone", g.w.bind.kACCEL[1] == 0)


def an_error_stays_here():
    g = Game().key("W", 0.3).key("Q", 0.3).run(500)
    g.do("saved = db.actor.get_actor_run_coef db.actor.get_actor_run_coef = nil").run(60).do("db.actor.get_actor_run_coef = saved").run(300)
    check("one line in the log", g.log.count("switched off after an error") == 1, g.log)
    near("the game's own speed", g.speed, WALK)
    near("the game's own lean", abs(g.tilt), 45)
    check("everything is put back", g.accel == WALK and g.w.look == 1 and g.w.bind.kACCEL[1] == 0)


def an_error_of_another_mod():
    """The walk key goes through the other mods' scripts as well. What fails there is theirs, and they hear of it."""
    bad = {"other": "function on_game_start() RegisterScriptCallback('on_key_hold', function(dik) if dik == 1077 and fail then error('theirs') end end) end"}
    g = Game(scripts=bad).key("W", 0.3).run(400)
    try:
        g.do("fail = true").run(100)
        check("the error goes where it belongs", False)
    except Exception as e:
        check("theirs", "theirs" in str(e), e)
    check("not blamed on this mod", "switched off" not in g.log, g.log)
    near("and the mod goes on", g.do("fail = false").run(300).speed, walk_speed(0.3))


def slow_and_fast_frames():
    for dt in (4, 8, 33, 66):
        g = Game(setup="W.dt = %d" % dt).key("W", 0.3).run(700)
        near("light press, %d ms a frame" % dt, g.speed, walk_speed(0.3))
        check("a walk", g.has("WALK"))
        near("full press", g.key("W", 1).run(400).speed, RUN)


TESTS = [full_press, quick_or_slow, light_press, running_press, deeper_is_faster, no_burst, feathering, letting_go, one_frame_jumps, holds_still_at_the_line,
         nothing_without_depth, dead_key, keys_that_are_up, sprinting, slower_stances, crouching, tired, ladder, diagonal,
         a_camera_stops_the_player, another_mod_sets_the_speed, walk_key, switched_off, options_change, an_error_stays_here, an_error_of_another_mod,
         slow_and_fast_frames]

if __name__ == "__main__":
    run(TESTS, MUTANTS)
