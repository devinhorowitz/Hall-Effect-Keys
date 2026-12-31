"""Leaning and crouching: how far and how low at each depth, and that the game's own crouch stays as it is."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pretend_game import CONFIG, CORE, CROUCH, LOW, READER, SCRIPTS, STAND, WALK, Game, check, near, run  # noqa: E402

F, X = SCRIPTS[CORE], SCRIPTS[READER]
MUTANTS = {
    "always a full lean": (F, "max(by_head(part), s.lean_least + (1 - s.lean_least) * ramp(d, START, s.full))", "1"),
    "off for good in the menu": (F, "local function on_menu()\n    toggle_back_early()\n", "local function on_menu()\n"),
    "a press in a pause counts": (F, "    if not_for_player() then return end\n    if action == key_bindings.kCROUCH then", "    if action == key_bindings.kCROUCH then"),
    "a pause is none": (F, "return riding or device():is_paused()", "return riding"),
    "the car's keys are the player's": (F, "return riding or device():is_paused()", "return device():is_paused()"),
    "a crouch goes on after the car": (F, "    if riding then\n        toggle_back_early()", "    if riding then\n        toggle_back()"),
    "and never ends": (F, "    if duck.held_over and not riding then stroke(toggle_off) end ", ""),
    "the toggle stays off after it": (F, "        if duck.toggle then duck.held_over = nil end\n", ""),
    "another mod notes down the wrong toggle": (F, "    if ours ~= frame then toggle_back_early() end\n", ""),
    "options make it a toggled crouch": (F, "local LET_GO = { toggle_back_early,", "local LET_GO = { toggle_back,"),
    "leans on in the car": (F, "    elseif not was_riding then\n        let_go(actor)\n", ""),
    "a lean ends as a light one": (F, "local d = deepest(tilt, depths[part], now)", "local d = depths[part]"),
    "the lean stays changed": (F, "and not has(state, LOOKOUT) then straighten(actor) end", "and false then straighten(actor) end"),
    "a toggled lean goes full": (F, "if tilt.frame ~= frame and not has(state, LOOKOUT) then", "if tilt.frame ~= frame then"),
    "another mod's lean lost": (F, "tilt.base = actor:get_actor_lookout_coef()", "tilt.base = 1"),
    "a hidden key seems to be up": (X, "d > 0 and d or -moved(OTHER_WAY[c])", "d"),
    "a hidden key counts as up": (F, "if d < 0 then d = is_down(part) and min(last[part], -d) or 0 end", ""),
    "always the game's crouch": (F, "local rise = (1 - r) * duck.stand + r * s.crouch_full", "local rise = 0"),
    "through the ceiling": (F, "set_eyes(actor, rise > 0 and headroom(actor, rise) or rise)", "set_eyes(actor, rise)"),
    "low crouch lifted": (F, "if not duck.follow or has(state, WALK) and (walk.own == frame or get_console_cmd(1, \"g_walk_toggle\")) then", "if not duck.follow then"),
    "low crouch by toggle lifted": (F, "(walk.own == frame or get_console_cmd(1, \"g_walk_toggle\"))", "walk.own == frame"),
    "tired is no low crouch": (F, "has(state, WALK) and (walk.own == frame or get_console_cmd(1, \"g_walk_toggle\"))", "has(state, WALK)"),
    "the toggle stays off": (F, "        toggle_back()\n    end\n    restore_speed(actor)\n", "    end\n    restore_speed(actor)\n"),
    "a script lets go for the finger": (F, "    if key_state and key_state(dik) == 1 then return end\n    local toggle", "    local toggle"),
    "off for good in death": (F, "local function on_death()\n    drop_strokes()\n    toggle_back()\n", "local function on_death()\n    drop_strokes()\n"),
    "goes on after death": (F, "not (s and db.actor and db.actor:alive())", "not s"),
    "off for good on leaving": (F, "    s = nil\n    drop_strokes()\n    toggle_back()\n", "    s = nil\n    drop_strokes()\n"),
    "still a toggle on the way down": (F, "    elseif follows(dik, now) then\n        toggle_off()\n    end", "    end"),
    "still a toggle while held": (F, "        duck.frame, duck.scripted = frame, nil\n        toggle_off()\n", "        duck.frame, duck.scripted = frame, nil\n"),
    "nobody hears it end": (F, "    later(level.press_action, dik)\n    later(toggle_back, dik)\n", "    later(toggle_back, dik)\n"),
    "the key seems held": (F, "    later(level.release_action, dik)\nend\n\n-- An animation", "end\n\n-- An animation"),
    "heard twice": (F, "    later(toggle_back, dik)\n", ""),
    "down again on letting go": (F, "    toggle_off()\n    later(level.press_action, dik)\n", "    later(level.press_action, dik)\n"),
    "said to those who know": (F, "if not (followed and toggle and has(level.actor_moving_state(), CROUCH)) then return end", "if not followed then return end"),
    "a script's press is the finger's": (F, "return not key_state or key_state(dik) == 1", "return true"),
    "stuck in a script's crouch": (F, "        step_out(dik)\n", ""),
    "the depth ends the crouch": (F, "        if get_console_cmd(1, \"g_crouch_toggle\") then later(level.press_action, dik) end\n", ""),
    "eyes stay up without depth": (F, "        duck.follow = nil\n        set_eyes(actor, 0)\n", "        duck.follow = nil\n"),
    "another profile isn't noticed": (F, "        keys, k.known = {}, false\n", ""),
    "eyes left up by new options": (F, "if duck.follow then set_eyes(actor, 0) elseif", "if"),
    "crash without the config": (F, "ini:line_exist(\"actor\", \"ph_box\" .. EYE_BOX .. \"_center\") and height(EYE_BOX) == 0 and ", ""),
    "someone else's box taken": (F, " and height(EYE_BOX) == 0 and ", " and "),
    "other mods' leans changed": (F, "if rawget(_G, OTHERS[i]) then", "if false then"),
    "a box with a height": (CONFIG, "ph_box3_size = 0.30, 0.0, 0.25", "ph_box3_size = 0.30, 0.1, 0.25"),
}


def pressed(d):
    return min(1, max(0, (d - 0.1) / 0.75))


def lean_angle(d):
    return 45 * (0.15 + 0.85 * pressed(d))


def crouch_eyes(d, lower=0.0):
    """From standing at the lightest press down to the game's crouch, or lower than that."""
    return STAND - (STAND - CROUCH + lower) * pressed(d)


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


def two_keys_on_one_axis():
    """A stick only shows the deeper one. The other is still where it was, for as long as it is down."""
    layout = "W.where.Ctrl = 'rs_down' W.where.Space = 'rs_up'"     # in use on a Q6 HE
    g = Game(setup=layout).key("Ctrl", 0.5).run(400)
    at_height("crouched", g, crouch_eyes(0.5))
    n = len(g.w.trace)
    g.key("Space", 0.8, 60, 0.5).run(300)
    check("the jump key doesn't move the eyes", {round(f["eye_goal"], 2) for f in g.frames(n)} == {round(crouch_eyes(0.5), 2)}, {round(f["eye_goal"], 2) for f in g.frames(n)})
    at_height("and is let go of", g.key("Space", 0).run(400), crouch_eyes(0.5))
    at_height("the crouch key goes on", g.key("Ctrl", 0.3).run(300), crouch_eyes(0.3))
    # one lean key takes over from the other
    g = Game().key("Q", 0.9).run(400).key("E", 1).run(200).key("Q", 0, 20).run(300)
    near("the other side", g.tilt, 45)
    near("the first one again, lightly", g.key("Q", 0.2).run(200).key("E", 0, 20).run(300).tilt, -lean_angle(0.2))


def another_mods_lean():
    g = Game(setup="W.look = 0.5").key("Q", 0.3).run(400)
    near("a share of theirs", g.tilt, -lean_angle(0.3) / 2)
    check("theirs in the end", g.key("Q", 0).run(300).w.look == 0.5, g.w.look)


TOGGLES = ("W.toggle.g_crouch_toggle = true", "W.toggle.g_crouch_toggle = false")


def crouch_follows():
    """Down and up again with the key, and standing once it is let go of, whichever kind of crouch the game is set to."""
    for toggle in TOGGLES:
        g = Game(setup=toggle)
        for d in (0.15, 0.3, 0.5, 0.7, 1, 0.7, 0.5, 0.3, 0.15):
            at_height("%s: at %s" % (toggle, d), g.key("Ctrl", d).run(400), crouch_eyes(d))
            check("crouched", g.has("CROUCH"))
        at_height("stands", g.key("Ctrl", 0).run(300), STAND)
        check("and isn't crouched", not g.has("CROUCH") and g.w.box == 0)
        n = len(g.w.trace)
        at_height("a quick full press", g.key("Ctrl", 1, 40).run(200), CROUCH)
        at_height("stands again", g.key("Ctrl", 0, 40).run(300), STAND)
        at_height("and stays that way", g.run(1000), STAND)
        check("lower only while pressed", sum(f["eye_goal"] < STAND - 0.01 for f in g.frames(n)) * 17 < 320)


def one_movement():
    """Slowly all the way down and up: the eyes never turn back on the way, and there is no step in it."""
    for toggle in TOGGLES:
        g = Game(setup=toggle)
        for depth, way in ((1, -1), (0, 1)):
            n = len(g.w.trace)
            eyes = [f["eye_goal"] for f in g.key("Ctrl", depth, 2000).run(2100).frames(n)]
            check("one way only", all((b - a) * way >= -0.001 for a, b in zip(eyes, eyes[1:])))
            check("no step", max(abs(b - a) for a, b in zip(eyes, eyes[1:])) < 0.025, max(abs(b - a) for a, b in zip(eyes, eyes[1:])))


def the_players_setting():
    """The mod needs the game's toggle off for a moment in each frame. Whoever looks finds the player's own setting."""
    for value in (True, False):
        g = Game(setup="W.toggle.g_crouch_toggle = %s W.seen = {} W.after_update = function() W.seen[W.toggle.g_crouch_toggle] = true end" % str(value).lower())
        g.key("Ctrl", 0.3).run(500).key("Ctrl", 1).run(300).key("Ctrl", 0).run(300).key("Ctrl", 1).run(300)
        check("after every update", list(g.w.seen.keys()) == [value], list(g.w.seen.keys()))
        g.do("level.hold_action(29) W.send('actor_on_net_destroy')")
        check("on leaving, at the worst moment", g.w.toggle.g_crouch_toggle is value)
        g = Game(setup="W.toggle.g_crouch_toggle = %s" % str(value).lower()).key("Ctrl", 1).run(300)
        g.do("level.hold_action(29) W.die()")
        check("in death", g.w.toggle.g_crouch_toggle is value)
        g.run(300).key("Ctrl", 0).run(300).key("Ctrl", 1).run(300)
        check("and after it", g.w.toggle.g_crouch_toggle is value)


def in_a_pause():
    """The game's menu can save the toggle, so it finds the player's own there. And what a finger does meanwhile counts in the end."""
    for stop, go in (("W.paused = true", "W.paused = false"), ("W.main_menu = 'opens'", "W.main_menu = nil"), ("W.main_menu = 'opens' W.by_mouse = true", "W.main_menu = nil")):
        for toggle in TOGGLES:
            own = "true" in toggle
            for late in (False, True):                          # is another key held as well, which is heard of after the menu has opened?
                g = Game(setup=toggle).key("Ctrl", 1).key("W", 0.5 if late else 0).run(500).do(stop).run(300)
                check("%s, %s" % (stop, toggle), g.w.toggle.g_crouch_toggle is own)
                at_height("still held", g.do(go).run(400), CROUCH)
                g.do(stop).run(300).key("Ctrl", 0).run(300).do(go).run(400)
                at_height("let go of in it: stands", g, STAND)
                check("and isn't crouched", not g.has("CROUCH") and g.w.toggle.g_crouch_toggle is own)
                at_height("as before", g.key("Ctrl", 0.5).run(400), crouch_eyes(0.5))
                at_height("stands", g.key("Ctrl", 0).run(300), STAND)
            g = Game(setup=toggle).key("Ctrl", 1, 1).do(stop).run(300)
            check("pressed at the very moment", g.w.toggle.g_crouch_toggle is own)
            g = Game(setup=toggle).key("Ctrl", 1).run(300).key("Ctrl", 0).run(300).do(stop).run(300).key("Ctrl", 1).run(300)
            check("pressed in it", g.w.toggle.g_crouch_toggle is own)
            at_height("counts when the game goes on", g.do(go).run(400), CROUCH)
    g = Game().key("Q", 0.3).run(400).do("W.paused = true").run(300).key("Q", 1).run(300).do("W.paused = false").run(300)
    near("a lean goes on", g.tilt, -45)
    check("the game's lean in the end", g.key("Q", 0).run(300).w.look == 1, g.w.look)


def in_a_car():
    """There, or at a mounted gun, the player's state stands still and the keys are for that. The mod keeps its hands off all of it."""
    for toggle in TOGGLES:
        g = Game(setup=toggle).key("Q", 0.3).key("Ctrl", 0.5).run(400).do("W.vehicle = true").run(100)
        check("the game's lean, although the state still says so", g.has("LEAN") and g.w.look == 1, g.w.look)
        g.key("Q", 0).key("Ctrl", 0).run(300).do("W.car = '' W.seen = {} W.after_update = function() W.seen[W.toggle.g_crouch_toggle] = true end")
        g.key("Ctrl", 1).key("E", 1).key("W", 0.3).run(400).key("Ctrl", 0).key("E", 0).key("W", 0).run(300)
        heard = sorted(g.w.car.split())
        check("the car hears each key once", heard == sorted("+kCROUCH -kCROUCH +kR_LOOKOUT -kR_LOOKOUT +kFWD -kFWD".split()), heard)
        check("nothing else has changed", g.w.look == 1 and g.accel == WALK and list(g.w.seen.keys()) == ["true" in toggle], g.w.look, g.accel, list(g.w.seen.keys()))
        g.do("W.vehicle = false").run(400)
        at_height("stands after getting out", g, STAND)
        at_height("and the key works", g.key("Ctrl", 0.5).run(400), crouch_eyes(0.5))
        # the use key gets the player in while the crouch key is down
        g.do("W.get_in = true").run(200).key("Ctrl", 0).run(300).do("W.vehicle = false").run(400)
        at_height("stands after getting in crouched", g, STAND)
        check("and the toggle is as it was", not g.has("CROUCH") and g.w.toggle.g_crouch_toggle is ("true" in toggle), g.w.real)
        if "true" in toggle:
            at_height("which works, for a script that presses the key", g.do("level.press_action(29) level.release_action(29)").run(400), CROUCH)


# Three kinds of mods that watch the crouch key, the way they do it
WATCHERS = """
    heard = {}
    local function say(what) heard[#heard + 1] = what end
    function on_game_start()
        local ctrl = bind_to_dik(key_bindings.kCROUCH)
        RegisterScriptCallback("on_key_press", function(dik)
            if dik == ctrl then say(bit_and(level.actor_moving_state(), 16) ~= 0 and "up" or "down") held = true end
        end)
        RegisterScriptCallback("on_key_release", function(dik)
            if dik ~= ctrl then return end
            held = false
            if not get_console_cmd(1, "g_crouch_toggle") then say("up") end
        end)
    end"""


# FDDA's backpack animation, the way it does it: with a key it notes the toggle and turns it on, and puts it back later
BACKPACK = """
    function on_game_start()
        RegisterScriptCallback("on_key_press", function(dik)
            if dik ~= 33 then return end
            local own = get_console_cmd(1, "g_crouch_toggle")
            exec_console_cmd("g_crouch_toggle on")
            back = function() exec_console_cmd("g_crouch_toggle " .. (own and "on" or "off")) end
        end)
    end"""


def another_mod_changes_the_setting():
    """One that notes it down when a key is pressed, however close to the crouch key's, notes the player's own."""
    for toggle in TOGGLES:
        for name in ("a_backpack", "backpack"):
            for when in range(0, 90, 6):
                g = Game(setup=toggle, scripts={name: BACKPACK}).key("Ctrl", 0.6, 30).run(when).key("F", 1, 1).run(300).key("F", 0, 1).run(100).do(name + ".back()").run(100)
                g.key("Ctrl", 0, 30).run(when).key("F", 1, 1).run(300).do(name + ".back()").run(300)
                check("%s, %s, %d ms after the crouch key" % (toggle, name, when), g.w.toggle.g_crouch_toggle is ("true" in toggle))


def other_mods_hear_it():
    """Sounds and hand movements: down once and up once, for either setting, and nobody thinks the key is still held."""
    for toggle in TOGGLES:
        g = Game(setup=toggle, scripts={"a_watcher": WATCHERS, "watcher": WATCHERS})     # one hears of a key before this mod, one after it
        for _ in range(2):
            g.key("Ctrl", 1).run(500).key("Ctrl", 0).run(500)
        for name in ("a_watcher", "watcher"):
            heard = list(g.lua.globals()[name].heard.values())
            check(toggle, heard == ["down", "up", "down", "up"], heard)
            check("the key is up", g.lua.globals()[name].held is False)


def an_error_of_another_mod():
    """Another mod's script fails when it hears of the crouch key. That is theirs, but the player's setting has to come back."""
    bad = "function on_game_start() RegisterScriptCallback('on_key_press', function(dik) if fail then error('theirs') end end) end"
    g = Game(scripts={"watcher": bad}).key("Ctrl", 1).run(300).do("fail = true").key("Ctrl", 0, 20)
    try:
        g.run(200)
        check("the error goes where it belongs", False)
    except Exception as e:
        check("theirs", "theirs" in str(e), e)
    g.do("fail = false").run(300)
    check("the player's own setting", g.w.toggle.g_crouch_toggle is True)
    at_height("stands", g, STAND)
    at_height("and the mod goes on", g.key("Ctrl", 0.5).run(400), crouch_eyes(0.5))


def a_tap_within_a_frame():
    """A slow picture and a quick finger: down and up between two frames is no crouch that stays."""
    g = Game().key("Ctrl", 1).run(300).key("Ctrl", 0).run(500)
    g.do("W.letters[29] = true level.press_action(29) W.letters[29] = nil level.release_action(29)").run(500)
    check("stands", not g.has("CROUCH"))


def a_script_crouches():
    """Searching a body: another mod presses the crouch key for the player, and again when it is done."""
    press = "local c = bind_to_dik(key_bindings.kCROUCH) level.press_action(c) level.release_action(c)"
    for known in (False, True):
        g = Game()
        if known:
            g.key("Ctrl", 1).run(300).key("Ctrl", 0).run(300)
        at_height("crouches", g.do(press).run(500), CROUCH)
        at_height("stays down", g.run(2000), CROUCH)
        at_height("stands up", g.do(press).run(300), STAND)
        # it can also leave the player crouched, and no key holds that
        g.do(press).run(500)
        check("crouched", g.has("CROUCH"))
        g.key("W", 0.5).run(400)
        check("walking on ends it only where the key is no toggle", g.has("CROUCH") != known)
        g.key("Ctrl", 1).run(300)
        if known:
            at_height("the key works as before", g, CROUCH)
        at_height("stands in the end", g.key("Ctrl", 0).run(300), STAND)


def a_script_lets_go():
    """Another mod wants the player to stand, but the finger is still on the key."""
    for toggle in TOGGLES:
        g = Game(setup=toggle, scripts={"watcher": WATCHERS}).key("Ctrl", 0.6).run(400).do("level.release_action(29)").run(300)
        at_height("still down", g, crouch_eyes(0.6))
        heard = list(g.lua.globals().watcher.heard.values())
        check("nobody is told it ended by this mod", heard.count("up") == (1 if "false" in toggle else 0), heard)
        at_height("stands when let go of", g.key("Ctrl", 0).run(300), STAND)


def no_dip_on_the_way_down():
    g = Game()
    n = len(g.w.trace)
    g.key("Ctrl", 0.3).run(500)
    check("not lower than asked", min(f["eye_goal"] for f in g.frames(n)) >= crouch_eyes(0.3) - 0.006)


def the_games_own_crouch():
    """A crouch key without depth is the game's, toggle included, and the game's three boxes stay as they are."""
    def boxes(game):
        return [(game.w.boxes[i].low, game.w.boxes[i].high) for i in range(3)]

    g = Game().key("Ctrl", 0.3).run(400).key("Ctrl", 1).run(300).key("Ctrl", 0).run(300)
    check("the same boxes", boxes(g) == boxes(Game(mod=False)), boxes(g))
    g = Game(setup="W.where.Ctrl = nil").key("W", 0.3).run(300)
    for _ in range(2):
        at_height("down", g.key("Ctrl", 1).run(300).key("Ctrl", 0).run(600), CROUCH)
        at_height("up", g.key("Ctrl", 1).run(300).key("Ctrl", 0).run(300), STAND)


def the_depth_goes_away():
    """The keyboard is unplugged, or put into another profile, while the player is crouched: the game's own crouch goes on."""
    for how in ("W.pads[1] = nil", "W.analog = false"):
        for toggle in TOGGLES:
            g = Game(setup=toggle).key("Ctrl", 0.5).run(400).do(how).run(300)
            check("%s: still crouched" % how, g.has("CROUCH"))
            near("%s: at the game's height, or as if pressed lightly" % how, g.eyes, CROUCH if "pads" in how else STAND, 0.001)
            g.key("Ctrl", 0).run(300)
            for _ in range(2):                                      # a press finds out that there is no depth any more
                g.key("Ctrl", 1).run(1000).key("Ctrl", 0).run(300)
            down = g.has("CROUCH")
            near("the game's own height", g.eyes, CROUCH if down else STAND, 0.001)
            g.key("Ctrl", 1).run(300)
            near("held", g.eyes, STAND if down else CROUCH, 0.001)
            g.key("Ctrl", 0).run(300)
            check("a toggle is one again", g.has("CROUCH") == ("true" in toggle and not down))


def low_ceiling():
    g = Game(setup="W.ceiling = 1.5").key("Ctrl", 0.15).run(400)
    at_height("stays below it", g, 1.35)
    at_height("and a lower one", g.do("W.ceiling = 1.42").run(200), 1.27)
    at_height("never below the game's crouch", g.do("W.ceiling = 1.36").run(200), CROUCH)
    at_height("up again behind it", g.do("W.ceiling = nil").run(200), crouch_eyes(0.15))


def no_room_to_stand():
    for toggle in TOGGLES:
        g = Game(setup=toggle).key("Ctrl", 1).run(400).do("W.ceiling = 1.6").key("Ctrl", 0).run(200)
        for ceiling, eyes in (("1.6", 1.45), ("1.5", 1.35), ("1.36", CROUCH), ("1.6", 1.45)):
            at_height("%s: as high as fits under %s" % (toggle, ceiling), g.do("W.ceiling = " + ceiling).run(200), eyes)
            check("still crouched", g.has("CROUCH"))
        at_height("follows the key again", g.key("Ctrl", 1).run(300), CROUCH)
        at_height("stands as soon as it can", g.key("Ctrl", 0).run(200).do("W.ceiling = nil").run(200), STAND)
        check("and isn't crouched", not g.has("CROUCH"))


def low_crouch():
    """The player's own walk key makes the crouch a low one, as always."""
    for setup in ("W.bind.kACCEL = { 45, 0 }", "W.bind.kACCEL = { 45, 0 } W.toggle.g_walk_toggle = true"):
        g = Game(setup=setup).key("Ctrl", 0.3).run(400).key("X", 1, 30).run(200)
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
    for toggle in TOGGLES:
        g = Game(setup=toggle).do("W.air = true").run(300).key("Ctrl", 0.3).run(600).do("W.air = false").run(300)
        check("crouched on landing", g.has("CROUCH"))
        at_height("as low as pressed", g, crouch_eyes(0.3))
        g.key("Ctrl", 0).run(300).do("W.air = true").run(300).key("Ctrl", 0.3).run(200).key("Ctrl", 0).run(300).do("W.air = false").run(300)
        at_height("let go of before that: stands", g, STAND)


def other_heights():
    g = Game(options={"main/crouch_full": 40})
    for d in (0.2, 0.5, 1):
        at_height("at %s" % d, g.key("Ctrl", d).run(400), crouch_eyes(d, 0.40))
    g = Game(options={"main/crouch_on": False, "main/lean_on": False}).key("Ctrl", 0.3).key("Q", 0.3).run(400)
    near("crouch off", g.eyes, CROUCH, 0.001)
    near("lean off", g.tilt, -45)
    near("and a toggle as before", g.key("Ctrl", 0).run(400).eyes, CROUCH, 0.001)


def options_change():
    g = Game().key("Ctrl", 1).run(300).do("W.options['hall_keys/main/crouch_full'] = 20 W.send('on_option_change')").run(200)
    at_height("the new height at once", g, crouch_eyes(1, 0.20))
    g.do("W.options['hall_keys/main/crouch_on'] = false W.send('on_option_change')").key("Ctrl", 0).run(300)
    at_height("off", g.key("Ctrl", 1).run(100).key("Ctrl", 0).run(500), CROUCH)
    g = Game(setup=TOGGLES[1]).key("Ctrl", 0.3).run(300).do("W.options['hall_keys/main/crouch_on'] = false W.send('on_option_change')").run(200)
    near("off while it is held: the game's own height", g.eyes, CROUCH, 0.001)
    for toggle in TOGGLES:                                      # another mod's options, amid the last of the keys' turns before this one comes up
        g = Game(setup=toggle).key("Ctrl", 1).run(300).do("level.hold_action(29) W.send('on_option_change')").key("Ctrl", 0, 1).run(300)
        at_height("stands", g, STAND)
        check("as set", not g.has("CROUCH") and g.w.toggle.g_crouch_toggle is ("true" in toggle), g.w.real)


def without_the_config():
    """If another mod replaces the player's config, crouching stays the game's."""
    for g in (Game(config=False), Game(setup="W.ini.ph_box3_size = '0.3, 0.5, 0.3'")):
        g.key("Ctrl", 0.3).key("Q", 0.3).run(400)
        near("the game's crouch", g.eyes, CROUCH, 0.001)
        near("and its toggle", g.key("Ctrl", 0).run(300).eyes, CROUCH, 0.001)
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
    near("the game's lean", g.tilt, -45)
    check("the player's own setting", g.w.toggle.g_crouch_toggle is True)
    near("stands, and nothing is left of it", g.key("Ctrl", 0).run(300).eyes, STAND, 0.001)
    near("the game's crouch", g.key("Ctrl", 1).run(100).key("Ctrl", 0).run(400).eyes, CROUCH, 0.001)


TESTS = [lean_follows, letting_go_of_a_lean, toggled_lean, from_side_to_side, two_keys_on_one_axis, another_mods_lean, crouch_follows, one_movement,
         the_players_setting, in_a_pause, in_a_car, another_mod_changes_the_setting, other_mods_hear_it, an_error_of_another_mod, a_tap_within_a_frame, a_script_crouches, a_script_lets_go, no_dip_on_the_way_down, the_games_own_crouch, the_depth_goes_away,
         low_ceiling, no_room_to_stand, low_crouch, tired_crouch, crouch_from_a_jump, other_heights, options_change, without_the_config,
         beside_other_mods, an_error_stays_here]

if __name__ == "__main__":
    run(TESTS, MUTANTS)
