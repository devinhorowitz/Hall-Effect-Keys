"""Walking: how fast the player goes at each depth, and that everything else stays the game's own."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pretend_game import CORE, RUN, SCRIPTS, WALK, Game, check, near, run  # noqa: E402

F = SCRIPTS[CORE]
MUTANTS = {
    "never slower": (F, "walk.mine = walk.base * scale", "walk.mine = walk.base"),
    "no walk key": (F, "level.hold_action(walk.key)", ""),
    "walks at once": (F, "local SETTLE_MS = 100", "local SETTLE_MS = -1"),
    "speed not put back": (F, "    restore_speed(actor)\n    if walk.frame", "    if walk.frame"),
    "walking as fast as running": (F, "ramp(d, START, s.walk_until)) / run", "ramp(d, START, s.walk_until))"),
    "aiming at running speed": (F, "or axr_main.weapon_is_zoomed or", "or"),
    "leaning at running speed": (F, "local walks = quiet or has(state, LOOKOUT)", "local walks = quiet"),
    "tired at running speed": (F, " or (has(state, WALK) and walk.held ~= frame - 1)", ""),
    "its own walk key counts": (F, "has(state, WALK) and walk.held ~= frame - 1", "has(state, WALK)"),
    "sprint slowed": (F, "has(state, SPRINT) or ", ""),
    "sprint key too late": (F, "now - sprint_at < 400", "false"),
    "ladder slowed": (F, "has(state, CLIMB) or ", ""),
    "low crouch by accident": (F, " and now >= duck.wait\n", "\n"),
    "walk key while crouched": (F, "return false                                                    -- walking", "return walk.key ~= nil -- walking"),
    "dead key ignored": (F, "now - walk.blind < LATE_MS or ", ""),
    "late depth ignored": (F, "or now - (dir.held or -1000) > LATE_MS then", "then"),
    "early end of depth": (F, "elseif now - walk.seen < LATE_MS then", "elseif false then"),
    "stopped player moves": (F, "if now == 0 then return end", ""),
    "saved speed kept": (F, "if not (walk.mine and abs(now - walk.mine) < 0.001) then walk.base = now end", "walk.base = now"),
    "other mod's speed lost": (F, "walk.base = now end", "walk.base = walk.base or now end"),
    "hidden key stays": (F, "exec_console_cmd(\"unbind accel\")", ""),
    "own key replaced": (F, "if bind_to_dik(key_bindings.kACCEL) == 0 then exec", "if true then exec"),
    "own key taken away": (F, "if dik_to_bind(HIDDEN_KEY) == key_bindings.kACCEL then exec", "if true then exec"),
    "another action's key held": (F, "return dik_to_bind(dik) == key_bindings.kACCEL and dik or nil", "return dik"),
    "walk toggle ignored": (F, " or get_console_cmd(1, \"g_walk_toggle\") then return nil end", " then return nil end"),
    "errors not caught": (F, "if not ok then return fail(result) end", "if not ok then error(result) end"),
    "values kept after an error": (F, "    pcall(let_go, db.actor)\n", ""),
    "flips at the line": (F, "local GAP = 0.05", "local GAP = -0.05"),
}


def walk_speed(d):
    return WALK * (0.5 + 0.5 * min(1, max(0, (d - 0.1) / 0.45)))


def run_speed(d):
    return RUN * (0.6 + 0.4 * min(1, max(0, (d - 0.55) / 0.3)))


def full_press():
    g = Game().key("W", 1, 40).run(400)
    near("speed", g.speed, RUN)
    check("it runs", not g.has("WALK"))
    g.key("W", 0, 40).run(300)
    check("the walking speed is the game's again", g.accel == WALK, g.accel)
    check("no walking on the way down or up", not any(f["real"] & 32 for f in g.frames()))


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
    """A light press starts slow: no moment at running speed, but for the frames the depth comes late."""
    for lag in range(4):
        g = Game(setup="W.lag = %d" % lag)
        n = len(g.w.trace)
        g.key("W", 0.3).run(600)
        fast = [f for f in g.frames(n) if f["speed"] > walk_speed(0.3) * 1.05]
        check("depth %d frames late: at most %d fast frames" % (lag, lag), len(fast) <= lag, len(fast))
        near("speed", g.speed, walk_speed(0.3))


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


def sprinting():
    for depth in (1, 0.3):
        g = Game().key("W", depth).run(500).key("Shift", 1).run(150).key("Shift", 0).run(500)
        check("sprints at %s" % depth, g.has("SPRINT"))
        near("speed", g.speed, RUN * 2.08)
        g.key("Shift", 1).run(100).key("Shift", 0).run(700)
        near("back to the key's own speed", g.speed, RUN if depth == 1 else walk_speed(0.3))
    g = Game(setup="W.toggle.g_sprint_toggle = false").key("W", 0.3).run(500).key("Shift", 1).run(1200)
    near("holding the sprint key", g.speed, RUN * 2.08)


def crouching():
    """Crouching out of a light walk is the game's normal crouch, never the low one."""
    for ms in (20, 60, 200):
        g = Game().key("W", 0.3).run(500).key("Ctrl", 1, ms).run(300).key("Ctrl", 0).run(600)
        check("crouched", g.has("CROUCH"))
        check("never in low crouch", all(f["box"] != 2 for f in g.frames()))
        near("light press, crouched", g.speed, RUN * 0.45 * (0.4 + 0.6 * 0.2 / 0.75))
        g.key("W", 1).run(300)
        near("full press, crouched", g.speed, RUN * 0.45)


def aiming():
    g = Game(setup="W.zoom = true").key("W", 1).run(400)
    near("full press", g.speed, WALK)
    near("light press", g.key("W", 0.3).run(400).speed, walk_speed(0.3))


def leaning_and_walking():
    near("full press", Game().key("Q", 1).key("W", 1).run(500).speed, WALK)
    near("just past the line", Game().key("Q", 1).key("W", 0.6).run(500).speed, WALK)
    near("light press", Game().key("Q", 1).key("W", 0.3).run(500).speed, walk_speed(0.3))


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
    for when in (stop, "W.after_update = function() %s W.after_update = nil end" % stop):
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


def slow_and_fast_frames():
    for dt in (4, 8, 33, 66):
        g = Game(setup="W.dt = %d" % dt).key("W", 0.3).run(700)
        near("light press, %d ms a frame" % dt, g.speed, walk_speed(0.3))
        check("a walk", g.has("WALK"))
        near("full press", g.key("W", 1).run(400).speed, RUN)


TESTS = [full_press, light_press, running_press, deeper_is_faster, no_burst, letting_go, one_frame_jumps, holds_still_at_the_line,
         nothing_without_depth, dead_key, sprinting, crouching, aiming, leaning_and_walking, tired, ladder, diagonal,
         a_camera_stops_the_player, another_mod_sets_the_speed, walk_key, switched_off, options_change, an_error_stays_here,
         slow_and_fast_frames]

if __name__ == "__main__":
    run(TESTS, MUTANTS)
