"""Leaning and crouching: how far and how low at each depth, and that the game's own crouch stays as it is."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pretend_game import CONFIG, CORE, CROUCH, LOW, SCRIPTS, STAND, WALK, Game, check, near, run  # noqa: E402

F = SCRIPTS[CORE]
MUTANTS = {
    "always a full lean": (F, "tilt.base * (s.lean_least + (1 - s.lean_least) * ramp(d, START, s.full))", "tilt.base"),
    "a lean ends as a light one": (F, "local d = deepest(tilt, depths[part], now)", "local d = depths[part]"),
    "the lean stays changed": (F, "and not has(state, LOOKOUT) then straighten(actor) end", "and false then straighten(actor) end"),
    "a toggled lean goes full": (F, "if tilt.frame ~= frame and not has(state, LOOKOUT) then", "if tilt.frame ~= frame then"),
    "another mod's lean lost": (F, "tilt.base = tilt.base or actor:get_actor_lookout_coef()", "tilt.base = 1"),
    "never above the game's crouch": (F, "if abs(rise - (duck.set or 0)) > 0.004 then set_eyes(actor, rise) end", ""),
    "a crouch ends as a light one": (F, "local d = deepest(duck, depths.crouch, now)", "local d = depths.crouch"),
    "height lost on letting go": (F, "if not duck.toggle and duck.frame ~= frame then", "if duck.frame ~= frame then"),
    "height kept with no room to stand": (F, "if not duck.toggle and duck.frame ~= frame then duck.rise = nil end", ""),
    "through the ceiling": (F, "if rise > 0 then rise = headroom(actor, rise) end", ""),
    "low crouch lifted": (F, "if has(state, WALK) and (walk.own == frame or get_console_cmd(1, \"g_walk_toggle\")) then", "if false then"),
    "low crouch by toggle lifted": (F, "(walk.own == frame or get_console_cmd(1, \"g_walk_toggle\"))", "walk.own == frame"),
    "tired is no low crouch": (F, "has(state, WALK) and (walk.own == frame or get_console_cmd(1, \"g_walk_toggle\"))", "has(state, WALK)"),
    "standing up moves the eyes": (F, "duck.follow = not (duck.toggle and has(level.actor_moving_state(), CROUCH))", "duck.follow = true"),
    "a jump forgets the height": (F, "if now >= duck.wait then duck.rise = nil end", "duck.rise = nil"),
    "eyes left up by new options": (F, "if duck.set and duck.set ~= 0 then set_eyes(actor, 0) end", ""),
    "crash without the config": (F, "ini:line_exist(\"actor\", \"ph_box\" .. EYE_BOX .. \"_center\") and height(EYE_BOX) == 0 and ", ""),
    "someone else's box taken": (F, " and height(EYE_BOX) == 0 and ", " and "),
    "other mods' leans changed": (F, "if rawget(_G, OTHERS[i]) then", "if false then"),
    "a box with a height": (CONFIG, "ph_box3_size = 0.30, 0.0, 0.25", "ph_box3_size = 0.30, 0.1, 0.25"),
}


def pressed(d):
    return min(1, max(0, (d - 0.1) / 0.75))


def lean_angle(d):
    return 45 * (0.15 + 0.85 * pressed(d))


def crouch_eyes(d, light=0.25, full=0.0):
    return CROUCH + light + (full - light) * pressed(d)


def at_height(what, g, goal):
    near(what, g.eyes, goal, 0.006)


def lean_follows():
    for key, side in (("Q", -1), ("E", 1)):
        g = Game()
        for d in (0.15, 0.3, 0.6, 1, 0.6, 0.3):
            near("%s at %s" % (key, d), g.key(key, d).run(400).tilt, side * lean_angle(d))


def letting_go_of_a_lean():
    """The way up isn't a light press: the angle holds until the letter ends."""
    for ms in (20, 40, 60):
        g = Game().key("Q", 1).run(500)
        n = len(g.w.trace)
        g.key("Q", 0, ms).run(500)
        seen = {round(abs(f["tilt"]), 3) for f in g.frames(n)}
        check("full or upright, nothing between", seen <= {45, 0}, sorted(seen))
        check("the game's lean is back", g.w.look == 1, g.w.look)


def toggled_lean():
    """With toggle lean the angle stays after letting go."""
    g = Game(setup="W.toggle.g_lookout_toggle = true").key("Q", 0.3).run(300).key("Q", 0).run(500)
    near("stays", g.tilt, -lean_angle(0.3))
    g.key("Q", 0.3).run(100).key("Q", 0).run(400)
    check("upright, and the game's lean is back", g.tilt == 0 and g.w.look == 1, g.tilt, g.w.look)


def from_side_to_side():
    g = Game().key("Q", 1).run(400).key("Q", 0, 40).run(60).key("E", 0.2).run(400)
    near("the other side starts light", g.tilt, lean_angle(0.2))


def another_mods_lean():
    g = Game(setup="W.look = 0.5").key("Q", 0.3).run(400)
    near("a share of theirs", g.tilt, -lean_angle(0.3) / 2)
    check("theirs in the end", g.key("Q", 0).run(300).w.look == 0.5, g.w.look)


def crouch_follows():
    """Toggle crouch: the height follows while the key is down, and stays after letting go."""
    for d in (0.15, 0.3, 0.5, 0.7, 1):
        g = Game().key("Ctrl", d).run(400)
        at_height("held at %s" % d, g, crouch_eyes(d))
        g.key("Ctrl", 0).run(600)
        at_height("let go", g, crouch_eyes(d))
        g.key("Ctrl", 1, 40).run(100).key("Ctrl", 0, 40).run(400)
        check("stands", not g.has("CROUCH"))
        at_height("eyes", g, STAND)
        at_height("a full press is the game's own crouch", g.key("Ctrl", 1, 40).run(100).key("Ctrl", 0, 40).run(400), CROUCH)


def crouch_while_held():
    g = Game(setup="W.toggle.g_crouch_toggle = false")
    for d in (0.2, 0.5, 1, 0.5, 0.2):
        at_height("at %s" % d, g.key("Ctrl", d).run(500), crouch_eyes(d))
    n = len(g.w.trace)
    at_height("stands", g.key("Ctrl", 0).run(300), STAND)
    check("no dip on the way up", min(f["eye_goal"] for f in g.frames(n)) >= crouch_eyes(0.2) - 0.006)


def no_dip_on_the_way_down():
    g = Game()
    n = len(g.w.trace)
    g.key("Ctrl", 0.3).run(500)
    check("not lower than asked", min(f["eye_goal"] for f in g.frames(n)) >= crouch_eyes(0.3) - 0.006)


def the_games_own_crouch():
    """The script never changes the game's own three boxes: a crouch without depth is the game's."""
    def boxes(game):
        return [(game.w.boxes[i].low, game.w.boxes[i].high) for i in range(3)]

    g = Game().key("Ctrl", 0.3).run(400).key("Ctrl", 0).run(300).key("Ctrl", 1).run(100).key("Ctrl", 0).run(300)
    check("the same boxes", boxes(g) == boxes(Game(mod=False)), boxes(g))
    g.do("W.analog = false").key("Ctrl", 1).run(400)
    near("without depth", g.eyes, CROUCH, 0.001)


def low_ceiling():
    g = Game(setup="W.ceiling = 1.5").key("Ctrl", 0.15).run(400)
    at_height("stays below it", g, 1.35)
    at_height("and a lower one", g.do("W.ceiling = 1.42").run(200), 1.27)
    at_height("never below the game's crouch", g.do("W.ceiling = 1.36").run(200), CROUCH)
    at_height("up again behind it", g.do("W.ceiling = nil").run(200), crouch_eyes(0.15))


def no_room_to_stand():
    for toggle in ("true", "false"):
        g = Game(setup="W.toggle.g_crouch_toggle = " + toggle).key("Ctrl", 0.3).run(400).do("W.ceiling = 1.6")
        if toggle == "true":
            g.key("Ctrl", 0).run(200).key("Ctrl", 0.3).run(200)
        g.key("Ctrl", 0).run(100)
        n = len(g.w.trace)
        for ceiling in ("1.55", "1.5", "1.6"):
            g.do("W.ceiling = " + ceiling).run(100)
        seen = {round(f["eye_goal"], 3) for f in g.frames(n)}
        check("toggle %s: waits at the game's own height" % toggle, seen == {round(CROUCH, 3)}, seen)
        at_height("stands as soon as it can", g.do("W.ceiling = nil").run(200), STAND)


def low_crouch():
    """The player's own walk key makes the crouch a low one, as always."""
    for setup in ("W.bind.kACCEL = { 45, 0 }", "W.bind.kACCEL = { 45, 0 } W.toggle.g_walk_toggle = true"):
        g = Game(setup=setup).key("Ctrl", 0.3).run(400).key("Ctrl", 0).run(300).key("X", 1, 30).run(200)
        if "toggle" in setup:
            g.key("X", 0, 30).run(100)
        at_height("low", g.run(200), LOW)
        g.key("X", 0, 30).run(200)
        if "toggle" in setup:
            g.key("X", 1, 30).run(100).key("X", 0, 30).run(100)
        at_height("and back", g.run(200), crouch_eyes(0.3))


def tired_crouch():
    at_height("follows as well", Game(setup="W.tired = true").key("Ctrl", 0.3).run(500), crouch_eyes(0.3))


def crouch_from_a_jump():
    g = Game().do("W.air = true").key("Ctrl", 0.3).run(200).key("Ctrl", 0).run(500).do("W.air = false").run(300)
    check("crouched on landing", g.has("CROUCH"))
    at_height("as high as pressed", g, crouch_eyes(0.3))


def other_heights():
    g = Game(options={"main/crouch_light": 10, "main/crouch_full": 40})
    for d in (0.2, 0.5, 1):
        at_height("at %s" % d, g.key("Ctrl", d).run(400), crouch_eyes(d, 0.10, -0.40))
    g = Game(options={"main/crouch_on": False, "main/lean_on": False}).key("Ctrl", 0.3).key("Q", 0.3).run(400)
    near("crouch off", g.eyes, CROUCH, 0.001)
    near("lean off", g.tilt, -45)


def options_change():
    g = Game().key("Ctrl", 0.3).run(300).key("Ctrl", 0).run(300)
    g.do("W.options['hall_keys/main/crouch_light'] = 10 W.send('on_option_change')").run(200)
    near("back to the game's own height", g.eyes, CROUCH, 0.001)
    g.key("Ctrl", 1).run(100).key("Ctrl", 0).run(300).key("Ctrl", 0.3).run(300)
    at_height("then the new one", g, crouch_eyes(0.3, 0.10))


def without_the_config():
    """If another mod replaces the player's config, crouching stays the game's."""
    for g in (Game(config=False), Game(setup="W.ini.ph_box3_size = '0.3, 0.5, 0.3'")):
        g.key("Ctrl", 0.3).key("Q", 0.3).run(400)
        near("the game's crouch", g.eyes, CROUCH, 0.001)
        near("leaning still follows", g.tilt, -lean_angle(0.3))
        check("said in the log", "crouch box missing" in g.log, g.log)


def beside_other_mods():
    for name in ("dlac", "dynamic_leans_and_crouch"):
        g = Game(others=(name,)).key("Ctrl", 0.3).key("Q", 0.3).run(400)
        near("the lean is theirs", g.tilt, -45)
        near("the crouch too", g.eyes, CROUCH, 0.001)
        g = Game(others=(name,)).key("W", 0.3).run(500)
        check("walking still follows", g.speed < WALK * 0.8, g.speed)


def an_error_stays_here():
    g = Game().key("Q", 0.3).key("Ctrl", 0.3).run(300).do("saved = db.actor.position db.actor.position = nil").run(60).do("db.actor.position = saved").run(300)
    check("one line in the log", g.log.count("switched off after an error") == 1, g.log)
    near("the game's crouch", g.eyes, CROUCH, 0.001)
    near("the game's lean", g.tilt, -45)


TESTS = [lean_follows, letting_go_of_a_lean, toggled_lean, from_side_to_side, another_mods_lean, crouch_follows, crouch_while_held,
         no_dip_on_the_way_down, the_games_own_crouch, low_ceiling, no_room_to_stand, low_crouch, tired_crouch, crouch_from_a_jump,
         other_heights, options_change, without_the_config, beside_other_mods, an_error_stays_here]

if __name__ == "__main__":
    run(TESTS, MUTANTS)
