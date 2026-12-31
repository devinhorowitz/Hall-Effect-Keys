"""The wind-up jump: the jump key lowers the eyes on its way down, and letting go of it fast is the jump."""
import itertools
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pretend_game import CORE, RUN, SCRIPTS, STAND, Game, check, near, run  # noqa: E402

F = SCRIPTS[CORE]
ON = {"main/jump_on": True}
ON_A_STICK = "W.where.Space = 'rs_up' "                 # the crouch key can have the other half of that axis
JUMP = "local j = bind_to_dik(key_bindings.kJUMP) level.press_action(j) level.release_action(j)"


def eyes(d, dip=0.25):
    return STAND - dip * min(1, max(0, (d - 0.1) / 0.75))


def space(g, depth, ms=60, point=0.5, off=0.47):
    """On a Q6 HE as it comes, the letter is there from half of the way down."""
    return g.key("Space", depth, ms, point, off)


def game(setup="", options=(), **more):
    return Game(setup=ON_A_STICK + setup, options={**ON, **dict(options)}, **more)


def top(g, since):
    return max(f["y"] for f in g.frames(since))


def jump(g, depth=1, up=40, down=60, held=300, **letter):
    """A press and a release; how high that takes the player."""
    n = len(g.w.trace)
    space(g, depth, down, **letter).run(down + held)
    space(g, 0, up, **letter).run(1500)
    return top(g, n)


# the ways the game stops, and how it goes on: a pause, in which the scripts still hear of the keys, and its menu, in which they don't
STOPS = (("W.paused = true", "W.paused = false"), ("W.main_menu = 'opens'", "W.main_menu = nil"), ("W.main_menu = 'opens' W.by_mouse = true", "W.main_menu = nil"))


def the_games_own(setup=""):
    g = Game(mod=False, setup=setup)
    n = len(g.w.trace)
    space(g, 1).run(1500)
    return top(g, n)


def at_height(what, g, goal):
    near(what, g.eyes, goal, 0.003)


def winds_up():
    """The eyes go down with the key, for as long as it is held. That is all: no jump, no crouch, no slower step."""
    for point, off in ((0.5, 0.47), (0.12, 0.04)):
        g = game().key("W", 1).run(300)
        n = len(g.w.trace)
        for d in (0.55, 0.7, 1, 0.7, 0.55):
            at_height("at %s" % d, space(g, d, 100, point, off).run(500), eyes(d))
        at_height("held", space(g, 1, 100, point, off).run(5000), eyes(1))
        at_height("let go of slowly", space(g, 0, 700, point, off).run(900), STAND)
        frames = g.frames(n)
        check("stays on the ground", top(g, n) == 0)
        check("is no crouch", not any(int(f["real"]) & 16 for f in frames))
        check("runs on", min(f["speed"] for f in frames) > RUN * 0.99, min(f["speed"] for f in frames))
    at_height("as far as set", space(game(options={"main/jump_dip": 40}), 1).run(400), eyes(1, 0.40))


def let_go_suddenly():
    own = the_games_own()
    near("the game's jump", own, 1.2, 0.05)
    for up in (15, 40, 80):
        g = game()
        near("full press, up in %d ms" % up, jump(g, 1, up), own, 0.03)
        at_height("stands again", g, STAND)
        check("and is done", not g.has("JUMP") and g.w.jump_speed == 6.85, g.w.jump_speed)
        near("once more", jump(g, 1, up), own, 0.03)


def the_jump_comes_at_once():
    """Within a frame or two of the key passing half of its depth."""
    for dt in (7, 17, 28):
        g = game("W.dt = %d" % dt)
        space(g, 1).run(400)
        n = len(g.w.trace)
        space(g, 0, 40).run(400)
        first = next(f["t"] for f in g.frames(n) if f["y"] > 0) - g.frames(n)[0]["t"]
        check("%d ms a frame" % dt, first <= 20 + 2 * dt, first)


def slower_is_lower():
    own = the_games_own()
    heights = [jump(game(), 1, up) for up in (60, 110, 140, 170, 200, 230)]
    check("one after the other", all(a > b * 1.05 for a, b in zip(heights, heights[1:])), heights)
    check("a small hop at the least", own * 0.2 < heights[-1] < own * 0.4, heights[-1] / own)
    g = game()
    jump(g, 1, 200)
    check("the game's own speed again", g.w.jump_speed == 6.85, g.w.jump_speed)
    for up in (300, 500, 1500):
        check("%d ms only stands up" % up, jump(game(), 1, up) == 0)
    check("as set", jump(game(options={"main/jump_ms": 600}), 1, 500) > own * 0.2)
    check("as set, too", jump(game(options={"main/jump_ms": 100}), 1, 150) == 0)


def lighter_is_lower():
    own = the_games_own()
    heights = [jump(game(), d, 40 * d) for d in (0.9, 0.75, 0.65, 0.55)]
    check("one after the other", all(a > b * 1.05 for a, b in zip(heights, heights[1:])), heights)
    near("half a press, over half the height", heights[-1], own * 0.7, 0.05)
    # the letter ends on the way, and half of the depth is only passed some frames later
    near("in short frames", jump(game("W.dt = 4"), 0.65, 40), heights[2], 0.1)
    # its letter can come early as well, and a touch is no jump, once the key is known
    g = game()
    jump(g)
    check("a touch", jump(g, 0.2, 10, point=0.12, off=0.04) == 0)
    check("a light press", 0 < jump(game(), 0.35, 14, point=0.12, off=0.04) < own * 0.55)


def any_frame_rate():
    for up in (60, 140, 200):
        heights = [jump(game("W.dt = %d" % dt), 1, up) for dt in (4, 7, 17, 28)]
        check("up in %d ms" % up, max(heights) < min(heights) * 1.15, heights)


def every_look_counts():
    """Letting go can end the letter at once, long before the key is up. From then on every frame has a look at the key,
    and counts from the moment of the last one, wherever in the frame that was: so a sudden one is a full jump, and in the
    air within two frames after the key has passed half of its way."""
    own = the_games_own()
    for dt in (17, 28):
        for work in (0, 0.3, 0.6, 0.95):
            g = game("W.dt, W.work = %d, %s" % (dt, work))
            jump(g)
            for up, late in itertools.product((25, 40), (0, 0.3, 0.6, 0.9)):        # late: so much of a frame passes before the finger moves
                space(g, 1).run(400)
                n = len(g.w.trace)
                space(g, 0, up, off=0.9)
                g.w["keys"].Space.at = 1 + late * dt / up
                g.run(1300)
                at = 1 + [f["y"] > 0 for f in g.frames(n)].index(True)
                what = "up in %d ms, %s of a frame late, %d ms a frame, %s of it before the keys: " % (up, late, dt, work)
                check(what + "in the air soon", at <= math.ceil(late + up / 2 / dt) + 2, at)
                near(what + "as high as it gets", top(g, n), own, 0.03)


def a_quick_tap():
    own = the_games_own()
    for dt in (7, 17, 28, 45):
        check("%d ms a frame" % dt, jump(game("W.dt = %d" % dt), 1, 40, 40, 0) > own * 0.6)
    # down and up between two frames
    g = game()
    jump(g)
    n = len(g.w.trace)
    g.do("W.letters[57] = true level.press_action(57) W.letters[57] = nil level.release_action(57)").run(800)
    near("within a frame", top(g, n), own, 0.03)


def the_first_press_of_all():
    """The mod finds out which control the jump key is on while it is pressed for the first time, and only a depth of more
    than a tenth can tell. A letter that comes before that, or before any depth, winds up like any other, and is a jump."""
    own = the_games_own()
    for where, point, ms, late in itertools.product(("rs_up", "rt", "lt"), (0.01, 0.05, 0.1, 0.12, 0.5), (60, 300), (0, 0.3, 0.6, 0.9)):
        g = Game(setup="W.where.Space = '%s'" % where, options=ON)
        n = len(g.w.trace)
        space(g, 1, ms, point, point / 2)
        g.w["keys"].Space.at = -late * g.w.dt / ms              # so much of a frame passes before the finger moves
        what = "on %s, letter at %s, down in %d ms, %s of a frame late" % (where, point, ms, late)
        at_height(what, g.run(ms + 200), eyes(1))
        check(what + ": no jump by itself", top(g, n) == 0)
        space(g, 0, 40, point, point / 2).run(1500)
        near(what + ": as high as any", top(g, n), own, 0.03)
    # beside a finger that lies on another key, one that has no letter yet
    g = game().key("W", 1).run(400).key("W", 0).run(400).key("W", 0.3, 60, 0.5, 0.45).run(600)
    at_height("with a finger at rest on W", space(g, 1, 400, 0.12, 0.04).run(600), eyes(1))
    # in the air, on the way down: it winds up on the ground
    g = game("W.y = 1")
    n = len(g.w.trace)
    at_height("pressed in the air", space(g, 1, 200, 0.05, 0.02).run(1500), eyes(1))
    check("still no jump by itself", top(g, n) <= 1, top(g, n))


def the_letter_stays_down():
    """The jump is made at half of the depth. Its letter may end much later, or not at all: that is no second jump."""
    g = game()
    n = len(g.w.trace)
    space(g, 1, 60, 0.12, 0.04).run(400)
    space(g, 0.1, 40, 0.12, 0.04).run(3000)
    near("one jump", top(g, n), the_games_own(), 0.03)
    n = len(g.w.trace)
    space(g, 0, 40, 0.12, 0.04).run(1000)
    check("none at the end", top(g, n) == 0)


def without_depth():
    """A jump key without depth is the game's, frame by frame, and so is one with depth while the option is off. Only the
    first press comes a little late, where there is a keyboard that could have shown its depth."""
    def play(mod, setup, options=None, **more):
        g = Game(mod=mod, setup=setup, options=options, **more)
        presses = []
        for held in (250, 250, 60, 2000):
            n = len(g.w.trace)
            space(g, 1).run(held)
            space(g, 0).run(900)
            presses.append([(f["real"], f["y"], f["eye_goal"]) for f in g.frames(n)])
        return presses

    def in_the_air(frames):
        return [y > 0 for _, y, _ in frames].index(True)

    own = play(False, "")
    check("jumps", max(y for _, y, _ in own[0]) > 1)
    check("no keyboard to ask", play(True, "", ON, pads=()) == own)
    check("option off", play(True, ON_A_STICK) == own)
    first, *others = play(True, "", ON)
    check("no depth", others == own[1:])
    check("the first press", 0 < in_the_air(first) - in_the_air(own[0]) < 180 / 17, in_the_air(first) - in_the_air(own[0]))
    near("as high", max(y for _, y, _ in first), the_games_own(), 0.03)
    check("and it looks no different", all(eye == STAND for _, _, eye in first), first)


def the_depth_goes_away():
    """The keyboard is unplugged, or in another profile: one jump comes a little late, then all is the game's own."""
    own = the_games_own()
    for how in ("W.analog = false", "W.pads[1] = nil"):
        for held in (300, 60):
            g = game()
            jump(g)
            near("still a jump", jump(g.do(how), 1, 30, 30, held), own, 0.03)
            n = len(g.w.trace)
            space(g, 1).run(100)
            check("at once again", top(g, n) > 0)
            check("and no eyes left low", abs(g.eyes - STAND) < 0.003)


def in_the_air():
    """A press in the air reaches the other mods as always. Held until the player lands, it winds up the next jump."""
    own = the_games_own()
    g = game()
    space(g, 1).run(400)
    space(g, 0, 40).run(300)
    check("in the air", g.w.y > 0.5)
    space(g, 1).run(100)
    check("the game's own press", int(g.w.wish) & 128)
    while g.w.y > 0:
        at_height("no wind-up yet", g, STAND)
        g.run(17)
    n = len(g.w.trace)
    at_height("winds up", g.run(500), eyes(1))
    check("no jump by itself", top(g, n) == 0)
    space(g, 0, 40).run(800)
    near("the next one", top(g, n), own, 0.03)
    # let go of before that: nothing is left of it
    space(g, 1).run(400)
    space(g, 0, 40).run(250)
    space(g, 1, 40).run(80)
    space(g, 0, 40).run(80)
    check("still in the air", g.w.y > 0)
    n = len(g.w.trace)
    g.run(800)
    check("landed", g.w.y == 0 and not int(g.w.wish) & 128)
    n = len(g.w.trace)
    at_height("and stands", g.run(500), STAND)
    check("no jump", top(g, n) == 0)


def right_after_landing():
    """The game allows no jump for 0.3 s then. One that comes too early waits for it, whether its letter has ended or not."""
    for point, off in ((0.5, 0.47), (0.12, 0.04)):
        g = game()
        space(g, 1, 60, point, off).run(400)
        space(g, 0, 40, point, off).run(300)
        while g.w.y > 0:
            g.run(17)
        n = len(g.w.trace)
        near("letter from %s" % point, jump(g, 1, 40, 40, 20, point=point, off=off), the_games_own(), 0.03)
        check("only one", sum(b["y"] > 0 and a["y"] == 0 for a, b in zip(g.frames(n), g.frames(n)[1:])) == 1)
        check("nothing left of it", g.w.jump_speed == 6.85 and not int(g.w.wish) & 128)


def as_always():
    """In a crouch, on a ladder and while aiming, the key does what it always did."""
    g = game().key("Ctrl", 1).run(400)
    n = len(g.w.trace)
    space(g, 1).run(120)
    check("out of a crouch", top(g, n) > 0)
    g = game("W.ladder = true")
    n = len(g.w.trace)
    space(g, 1).run(100)
    check("off a ladder", any(int(f["real"]) & 128 for f in g.frames(n)))
    g = game("W.zoom = true")
    n = len(g.w.trace)
    space(g, 1).run(400)
    check("aiming: the eyes stay", all(abs(f["eye_goal"] - STAND) < 0.003 for f in g.frames(n)))
    space(g, 0, 40).run(400)
    check("and no jump", top(g, n) == 0 and not int(g.w.wish) & 128)


def ends_early():
    """A crouch, a ladder, a menu or a climb ends the wind-up: the eyes come back, and letting go does nothing."""
    pressed = "RegisterScriptCallback('on_key_press', function(dik) if dik == 57 then W.presses = (W.presses or 0) + 1 end end)"
    for what, begins, ends in (("crouch", None, None), ("ladder", "W.ladder = true", "W.ladder = false"),
                               ("menu", "W.menu = true", "W.menu = false"), ("no input", "W.input_off = true", "W.input_off = false"), ("climb", "W.events.actor_climbing = true", "W.events.actor_climbing = nil")):
        for still_there in (True, False):
            g = game(pressed)
            space(g, 1).run(400)
            at_height("winds up", g, eyes(1))
            if what == "crouch":
                g.key("Ctrl", 1).run(200).key("Ctrl", 0).run(200)
            else:
                g.do(begins).run(200)
                if not still_there:
                    g.do(ends).run(200)
            at_height("%s: the eyes come back" % what, g, STAND)
            n, presses = len(g.w.trace), g.w.presses
            space(g, 0, 40).run(800)
            check("%s: no jump" % what, top(g, n) == 0 and g.w.presses == presses)
            if begins:
                g.do(ends).run(300)
            check("%s: works again" % what, jump(g) > 1)
    # it comes in the very moment the key is let go of
    g = game(pressed)
    space(g, 1).run(400)
    g.do("W.menu, W.work = true, 0.9")
    n = len(g.w.trace)
    space(g, 0, 10).run(800)
    check("a menu at the last moment", top(g, n) == 0 and g.w.presses == 1)


def too_tired():
    g = game("W.tired = true")
    check("no jump", jump(g) == 0)
    check("nothing left of it", g.w.jump_speed == 6.85 and not int(g.w.wish) & 128)
    n = len(g.w.trace)
    g.do("W.tired = false").run(1000)
    check("nor later", top(g, n) == 0)


def other_mods_speed():
    """Mods change how high the player jumps, for a heavy backpack for example. That counts, and it stays theirs."""
    heavy = the_games_own("W.jump_speed = 5")
    g = game("W.jump_speed = 5")
    near("their height", jump(g), heavy, 0.03)
    check("still theirs", g.w.jump_speed == 5, g.w.jump_speed)
    g = game("RegisterScriptCallback('actor_on_jump', function() W.jump_speed = 4 end)")
    jump(g)
    check("set during the jump", g.w.jump_speed == 4, g.w.jump_speed)


def what_others_hear():
    """Every press they hear of ends, and the press that makes the jump is one of them."""
    heard = """RegisterScriptCallback('on_key_press', function(dik) if dik == 57 then W.heard = (W.heard or '') .. 'p' end end)
               RegisterScriptCallback('on_key_release', function(dik) if dik == 57 then W.heard = (W.heard or '') .. 'r' end end)"""
    g = game(heard)
    jump(g)
    check("a jump", re.fullmatch("(pr+){2}", g.w.heard), g.w.heard)
    space(g.do("W.heard = nil"), 1).run(400)
    space(g, 0, 700).run(900)
    check("none", re.fullmatch("pr+", g.w.heard), g.w.heard)


def a_script_jumps():
    """Another mod presses the jump key for the player, or lets go of it while the finger is on it."""
    g = game("RegisterScriptCallback('on_key_press', function(dik) if dik == 57 then W.presses = (W.presses or 0) + 1 end end)")
    jump(g)
    presses = g.w.presses
    g.do("W.tired = true " + JUMP).run(500).do("W.tired = false").run(100)
    check("one press is one press", g.w.presses == presses + 1, g.w.presses - presses)
    n = len(g.w.trace)
    g.do(JUMP.replace("level.release_action(j)", "")).run(100).do("level.release_action(57)").run(700)
    near("the game's own", top(g, n), the_games_own(), 0.03)
    space(g, 1).run(300)
    n = len(g.w.trace)
    at_height("winds up all the same", g.do("level.release_action(57)").run(300), eyes(1))
    space(g, 0, 40).run(800)
    near("and jumps", top(g, n), the_games_own(), 0.03)


def a_low_ceiling():
    """The game's own business. The eyes only go down for this, and come back to where they were."""
    g = game("W.ceiling = 1.95")
    check("a little hop", 0 < jump(g) < 0.2)
    at_height("stands", g, STAND)


def options_change():
    g = game()
    space(g, 1).run(400)
    g.do("W.options['hall_keys/main/jump_on'] = false W.send('on_option_change')").run(200)
    at_height("off in the middle of it", g, STAND)
    n = len(g.w.trace)
    space(g, 0, 40).run(500)
    check("no jump", top(g, n) == 0)
    space(g, 1).run(100)
    check("the game's own again", top(g, n) > 0)


def an_error_stays_here():
    for fails in ("get_actor_jump_speed", "set_actor_jump_speed"):
        g = game()
        space(g, 1).run(400)
        g.do("local works = db.actor.%s db.actor.%s = function(...) if not W.works then error('gone') end return works(...) end" % (fails, fails))
        space(g, 0, 40).run(200)
        check("switched off", "switched off after an error" in g.log and "gone" in g.log, g.log)
        at_height("the eyes are back", g, STAND)
        g.do("W.works = true")
        near("the game's own jump", jump(g), the_games_own(), 0.03)


# ---------------------------------------------------------------- ledges

# What is needed of Ledge Grabbing here. Whether there is something to climb is told by the test.
LEDGES = """
    settings = { enable = true, keybind = 57, inputMethod = "jumpHold", climbTriggerDistance = 1.3, alternativeClimbDetection = true, second_key = 0 }
    function getMaxClimbHeight() return 2.53 end
    function getMinClimbHeight() return 1.4 end
    function on_game_start()
        RegisterScriptCallback("on_key_press", function(dik) if dik == 57 and W.climbs then W.events.actor_climbing = true end end)
    end"""


def by_a_ledge(blocks="", setup="", ledges=LEDGES, name="demonized_ledge_grabbing", **more):
    g = game(setup, scripts={name: ledges}, **more)
    jump(g)                                             # the key is known from here on
    return g.do(blocks)


def what_it_does(g, before=0):
    """Presses the key and holds it: 'jump' or 'wind-up'."""
    g.run(before)
    n = len(g.w.trace)
    space(g, 1).run(100)
    if top(g, n) > 0:
        check("as always: the press stays until the key is let go of", int(g.w.wish) & 128)
        check("and the eyes stay up", all(abs(f["eye_goal"] - STAND) < 0.003 for f in g.frames(n)))
        return "jump"
    at_height("winds up", g, eyes(1))
    return "wind-up"


def a_pause():
    """The game's clock stands still in a pause, and in its menu. What the key does there is no jump, however fast it looks."""
    for stop, go in STOPS:
        for up in (20, 400):
            g = game()
            space(g, 1).run(400)
            n = len(g.w.trace)
            space(g.do(stop).run(300), 0, up).run(2000).do(go).run(1500)
            check("%s, let go of in %d ms" % (stop, up), top(g, n) == 0, top(g, n))
            at_height("stands", g, STAND)
            check("and nothing is left of it", g.w.jump_speed == 6.85, g.w.jump_speed)
            space(g.do(stop).run(300), 1).run(400)
            space(g, 0, up).run(400).do(go).run(1500)
            check("a whole press in it", top(g, n) == 0, top(g, n))
            space(g.do(stop).run(300), 1).run(400).do(go).run(400)
            space(g, 0, 700).run(1500)
            check("a press that begins in it", top(g, n) == 0, top(g, n))
            near("then a jump", jump(g), the_games_own(), 0.03)
        # so short a stop that a finger still seems fast enough for a jump
        g = game()
        space(g, 1).run(400)
        n = len(g.w.trace)
        space(g.do(stop).run(17), 0, 20).run(51).do(go).run(1500)
        check("%s, a short one" % stop, top(g, n) == 0, top(g, n))


def in_a_car():
    """There, or at a mounted gun, the keys aren't the player's. The jump key is a car's handbrake, for as long as it is held."""
    for options in (ON, {}):
        g = game(options=options)
        jump(g)
        n = len(g.w.trace)
        space(g.do("W.vehicle = true").run(200), 1).run(900)
        check("on", g.w.car == "+kJUMP ", g.w.car)
        at_height("nothing winds up", g, STAND)
        space(g, 0, 40).run(300)
        check("off", g.w.car == "+kJUMP -kJUMP ", g.w.car)
        check("no jump", top(g, n) == 0)
        near("and one after getting out", jump(g.do("W.vehicle = false").run(300)), the_games_own(), 0.03)
    g = game()
    n = len(g.w.trace)
    space(g, 1).run(400).do("W.vehicle = true").run(300)
    space(g, 0, 40).run(500).do("W.vehicle = false").run(1000)
    at_height("getting in ends the wind-up", g, STAND)
    check("with no jump", top(g, n) == 0)


def climbs_first():
    """Something to climb right ahead: the press belongs to the climb, whichever of the two mods hears of it first."""
    for name in ("demonized_ledge_grabbing", "z_ledges"):
        g = by_a_ledge(name=name)
        n = len(g.w.trace)
        space(g.do("W.climbs = true"), 1).run(300)
        check("%s: the eyes stay up" % name, all(abs(f["eye_goal"] - STAND) < 0.003 for f in g.frames(n)))
        space(g, 0, 40).run(300)
        g.do("W.climbs, W.events.actor_climbing = nil, nil").run(700)
        n = len(g.w.trace)
        at_height("stands", g.run(500), STAND)
        check("%s: no jump after it" % name, top(g, n) == 0)
        check("%s: and then it winds up again" % name, what_it_does(g) == "wind-up")
    # in reach only while it winds up
    g = by_a_ledge()
    space(g, 1).run(300)
    at_height("the climb ends it", g.do("W.events.actor_climbing = true").run(300), STAND)
    n = len(g.w.trace)
    space(g, 0, 40).run(500)
    check("no jump", top(g, n) == 0)
    # and out of a jump, with a second press in the air
    g = by_a_ledge()
    space(g, 1).run(300)
    space(g, 0, 40).run(200)
    space(g.do("W.climbs = true"), 1).run(100)
    check("the climb begins", g.w.events.actor_climbing)
    g.do("W.climbs = nil").run(900)
    at_height("no wind-up at the top, with the key still down", g, STAND)
    at_height("nor when the climb is over", g.do("W.events.actor_climbing = nil").run(500), STAND)


def ledges_from_a_jump():
    """Too high from the ground, in reach of a jump with the key held: it has to jump at once, or there is no climb."""
    for what, blocks, setup in (
            ("eye level", "W.block(0.6, 3, 0, 1.6)", ""),
            ("higher, looking up at it", "W.block(0.6, 3, 0, 3.4)", "W.pitch = 0.9 "),
            ("a balcony", "W.block(0.8, 3, 2.2, 2.6)", "W.pitch = 0.5 "),
            ("a thin wall", "W.block(0.8, 1.0, 0, 2.2)", ""),
            ("at the end of its reach", "W.block(1.2, 3, 0, 2.2)", "W.pitch = 0.3 "),
            ("from a step", "W.block(0.4, 5, 0, 0.4) W.block(1, 5, 0, 1.9)", ""),
            ("behind a slope", "W.block(0.3, 5, 0, 0.3, nil, 0.7) W.block(0.6, 5, 0, 0.6, nil, 0.7) W.block(1.1, 5, 0, 2.4)", ""),
            ("under a ceiling that leaves room for it", "W.block(0.8, 3, 0, 1.6) W.ceiling = 3.4", "")):
        check(what, what_it_does(by_a_ledge(blocks, setup)) == "jump")
    g = by_a_ledge().key("W", 1).run(500).do("W.block(2.6, 5, 0, 1.9)")
    check("running up to it", what_it_does(g) == "jump")
    g = by_a_ledge().do("W.block(2.6, 5, 0, 1.9)")
    check("the same from standing", what_it_does(g) == "wind-up")


def nothing_to_climb():
    """All of these are no ledge for Ledge Grabbing, so the key winds up."""
    for what, blocks, setup in (
            ("open ground", "", ""),
            ("a high wall", "W.block(0.6, 3, 0, 9)", ""),
            ("a high ledge, looking level", "W.block(0.6, 3, 0, 3.4)", ""),
            ("a high ledge, looking up over it", "W.block(1, 3, 0, 3.4)", "W.pitch = 0.9 "),
            ("too far", "W.block(1.6, 3, 0, 1.8)", ""),
            ("behind the player", "W.block(-3, -0.5, 0, 1.8)", ""),
            ("a table", "W.block(0.6, 3, 0, 1.1)", ""),
            ("a slope", "W.block(0.2, 5, 0, 0.5, nil, 0.7) W.block(0.5, 5, 0, 1.0, nil, 0.7) W.block(0.8, 5, 0, 1.5, nil, 0.7) W.block(1.1, 5, 0, 2, nil, 0.7)", ""),
            ("stairs", "for i = 1, 6 do W.block(0.2 * i, 5, 0, 0.3 * i) end", ""),
            ("a bush", "W.block(0.6, 3, 0, 1.8, 'bush_dry')", ""),
            ("water", "W.block(0.6, 3, 0, 1.8, 'water')", ""),
            ("a steep roof", "W.block(0.6, 3, 0, 1.8, nil, 0.7)", ""),
            ("no room on top", "W.block(0.6, 3, 0, 1.6) W.block(0.6, 3, 2.6, 9)", ""),
            ("a low ceiling", "W.block(0.6, 3, 0, 1.6) W.ceiling = 2", ""),
            ("the floor above", "W.block(-5, 5, 2.3, 2.5)", "W.pitch = 0.5 "),
            ("a grating in front of it", "W.block(0.4, 0.42, 1.65, 9) W.block(0.8, 3, 0, 1.8)", ""),
            ("looking straight up", "W.block(0.6, 3, 0, 1.8)", "W.pitch = 1.5 "),
            ("looking straight down", "W.block(0.6, 3, 0, 1.8)", "W.pitch = -1.5 ")):
        check(what, what_it_does(by_a_ledge(blocks, setup)) == "wind-up")


def without_ledge_grabbing():
    """Switched off, on another key or missing, it climbs nothing, and the key winds up in front of everything."""
    ledge = "W.block(0.6, 3, 0, 1.6)"
    check("on", what_it_does(by_a_ledge(ledge)) == "jump")
    for what, old, new in (("off", "enable = true", "enable = false"), ("another key", "keybind = 57", "keybind = 47"),
                           ("only on a press", '"jumpHold"', '"buttonPress"'), ("only with Shift", "second_key = 0", "second_key = 1"),
                           ("a shorter reach", "climbTriggerDistance = 1.3", "climbTriggerDistance = 0.6")):
        check(what, what_it_does(by_a_ledge(ledge, ledges=LEDGES.replace(old, new))) == "wind-up")
    check("both ways", what_it_does(by_a_ledge(ledge, ledges=LEDGES.replace("jumpHold", "both"))) == "jump")
    check("missing", what_it_does(by_a_ledge(ledge, name="another_script")) == "wind-up")
    higher = LEDGES.replace("alternativeClimbDetection = true", "alternativeClimbDetection = false")
    check("its older way of looking goes higher", what_it_does(by_a_ledge("W.block(1, 3, 0, 3.4)", ledges=higher)) == "jump")
    g = by_a_ledge(ledge, ledges=LEDGES.replace("climbTriggerDistance", "distance"))
    check("a version with other names", what_it_does(g) == "wind-up")
    check("says so once, and goes on", g.log.count("can't look for ledges") == 1 and "switched off" not in g.log, g.log)
    space(g, 0, 40).run(1000)
    check("jumps", jump(g) > 1 and g.log.count("can't look for ledges") == 1)


def few_looks():
    """The search for a ledge runs once a press, not every frame, and stays small."""
    g = by_a_ledge("W.block(1.2, 3, 0, 0.5) W.rays = 0")
    space(g, 1).run(1000)
    check("rays", 0 < g.w.rays < 60, g.w.rays)
    g = by_a_ledge("W.block(1.2, 3, 0, 0.5) W.rays = 0", options={"main/jump_on": False})
    space(g, 1).run(1000)
    check("none while the option is off", g.w.rays == 0, g.w.rays)


TESTS = [winds_up, let_go_suddenly, the_jump_comes_at_once, slower_is_lower, lighter_is_lower, any_frame_rate, every_look_counts, a_quick_tap,
         the_first_press_of_all, the_letter_stays_down, without_depth, the_depth_goes_away, in_the_air, right_after_landing, as_always, ends_early, too_tired,
         other_mods_speed, what_others_hear, a_script_jumps, a_low_ceiling, options_change, an_error_stays_here,
         a_pause, in_a_car, climbs_first, ledges_from_a_jump, nothing_to_climb, without_ledge_grabbing, few_looks]

MUTANTS = {
    "a pause is none": (F, "return riding or device():is_paused()", "return riding"),
    "the car's keys are the player's": (F, "return riding or device():is_paused()", "return device():is_paused()"),
    "a pause leaves it wound up": (F, "if not_for_player() then return wind_down() end", "if not_for_player() then return end"),
    "stops short of the reach": (F, "local d = far * i / steps", "local d = far * (i - 1) / steps"),
    "jumps on the way down": (F, "        leap.fresh = false\n        if GetEvent(\"actor_climbing\") then return wind_down() end       -- the press was for a climb: all is as always\n        later(level.release_action, dik)\n", ""),
    "the eyes stay up": (F, "leap.dip = s.jump_dip * ramp(d, START, s.full)", "leap.dip = 0"),
    "the eyes stay down": (F, "(leap.dip > 0 or leap.low) then", "leap.dip > 0 then"),
    "a slow finger jumps": (F, "d >= leap.top - s.jump_rate * (moment - leap.at) / 1000 then", "d >= leap.top then"),
    "always as high": (F, "leap.mine = leap.speed * sqrt(height)", "leap.mine = leap.speed"),
    "speed isn't height": (F, "leap.speed * sqrt(height)", "leap.speed * height"),
    "how deep doesn't matter": (F, "ramp(rate, s.jump_rate, 3 * s.jump_rate) * ramp(leap.top, START, s.full)", "ramp(rate, s.jump_rate, 3 * s.jump_rate)"),
    "how fast doesn't matter": (F, "ramp(rate, s.jump_rate, 3 * s.jump_rate) * ramp(leap.top, START, s.full)", "ramp(leap.top, START, s.full)"),
    "counts in frames": (F, "return leap.time + (moment - leap.time) * (leap.last - depth) / (leap.last - d)", "return moment"),
    "counts in the game's time": (F, "read_at, read_time, moment = frame, now, time_global_async()", "read_at, read_time, moment = frame, now, now"),
    "a look every second frame": (F, "if read_at == frame and read_time == now then", "if read_at == frame then"),
    "skips the frame after the letter": (F, "if not leap.dik or leap.letter and leap.frame == frame then", "if not leap.dik or leap.frame == frame then"),
    "a touch jumps": (F, " and leap.top >= LEAST_WIND then", " then"),
    "the game lets go too early": (F, "        if letting_go(dik) then flags.ret_value = false end", "        letting_go(dik)"),
    "lets go before it may jump": (F, "    if leap.going == dik then return true end                           -- it still waits for the game to allow it\n", ""),
    "the jump speed stays": (F, "if abs(actor:get_actor_jump_speed() - leap.mine) < 0.001 then actor:set_actor_jump_speed(leap.speed) end", ""),
    "another mod's jump speed lost": (F, "if abs(actor:get_actor_jump_speed() - leap.mine) < 0.001 then", "if true then"),
    "the jump key stays down": (F, "        later(level.release_action, leap.going)\n", ""),
    "waits for good": (F, " or now >= leap.give_up) then", ") then"),
    "waits for depth": (F, "    if not leap.seen and (not letter or moment - leap.began > LATE_MS) then", "    if false then"),
    "late every time": (F, "        height, leap.plain, keys[leap.dik] = 1, leap.dik, nil ", "        height, leap.plain = 1, leap.dik "),
    "no trust in a first press": (F, " or reader and not reader.presses and leap.plain ~= dik", ""),
    "trust in every press": (F, " or reader and not reader.presses and leap.plain ~= dik", " or reader"),
    "trust without a keyboard": (F, " or reader and not reader.presses and leap.plain ~= dik", " or leap.plain ~= dik"),
    "a letter that ends is up": (F, "        if d == 0 and not letter then wind_down() end", "        if not letter then wind_down() end"),
    "only while the letter is there": (F, "    read(now, \"jump\")\n    wind(actor, now, false)\nend", "    wind_down()\nend"),
    "crouched as well": (F, "return has(state, CROUCH + JUMP + CLIMB) or down.crouch == frame", "return has(state, JUMP + CLIMB)"),
    "on a ladder as well": (F, "return has(state, CROUCH + JUMP + CLIMB)", "return has(state, CROUCH + JUMP)"),
    "in a menu as well": (F, " or not actor_menu.is_hud_free()", ""),
    "in a climb as well": (F, " or not actor_menu.is_hud_free() or GetEvent(\"actor_climbing\")", " or not actor_menu.is_hud_free()"),
    "on after a menu": (F, "    if by_hand(leap.dik) or busy(state) then return wind_down() end", "    if busy(state) then return wind_down() end"),
    "a menu at the last moment": (F, "    if busy(level.actor_moving_state()) then\n        wind_down()\n        return false\n    end\n", ""),
    "aiming as well": (F, "    if not may or axr_main.weapon_is_zoomed then return end\n", "    if not may then return end\n"),
    "in the air as well": (F, "    if has(state, JUMP + FALL) then\n        leap.air = dik\n    elseif not busy(state)", "    if not has(state, CROUCH + CLIMB)"),
    "a press in the air is lost": (F, "        leap.air = dik\n", ""),
    "winds up at the top of a climb": (F, "if leap.air == dik and (GetEvent(\"actor_climbing\") or not has(state, JUMP + FALL)) then", "if leap.air == dik and not has(state, JUMP + FALL) and not GetEvent(\"actor_climbing\") then"),
    "a script's press winds up": (F, "    if not (s.jump_on and by_hand(dik)) then return end\n    end_jump", "    if not s.jump_on then return end\n    end_jump"),
    "switched on for all": (F, "    if not (s.jump_on and by_hand(dik)) then return end\n    end_jump", "    if not by_hand(dik) then return end\n    end_jump"),
    "the eyes stay low after an error": (F, "local LET_GO = { toggle_back_early, restore_speed, straighten, eyes_back, end_jump }", "local LET_GO = { toggle_back_early, restore_speed, straighten, end_jump }"),
    "ledges don't matter": (F, " and not ledge(actor, dik) then", " then"),
    "looks where it is switched off": (F, "set and set.enable and", "set and"),
    "looks for any key": (F, " and set.keybind == dik", ""),
    "looks where it isn't held": (F, " and set.inputMethod ~= \"buttonPress\"", ""),
    "looks without the second key": (F, " and ui_mcm.get_mod_key(set.second_key)", ""),
    "looks no higher than from the ground": (F, "max(0, min(1.2, over - 0.3))", "0"),
    "looks as high as it could": (F, "    if set.alternativeClimbDetection then high = min(high, tall + reach * max(0, look.y / flat)) end\n", ""),
    "only ever at eye level": (F, "high = min(high, tall + reach * max(0, look.y / flat))", "high = tall"),
    "looks through the ceiling": (F, "    local over = free(eye.x, eye.y, eye.z, UP, 4)\n", "    local over = 4\n"),
    "the same reach on the run": (F, "reach * flat + 0.6 * max(0, pace.x * AHEAD.x + pace.z * AHEAD.z)", "reach * flat"),
    "the same reach looking up": (F, "local far = reach * flat", "local far = reach"),
    "a table is a ledge": (F, "y - ground >= mod.getMinClimbHeight()", "y - ground >= 0.6"),
    "a slope is a ledge": (F, "            ground = max(ground, y)                                     -- a slope, or stairs\n", ""),
    "a roof is a ledge": (F, "abs(ray:get_normal().y) > 0.86", "true"),
    "a bush is a ledge": (F, "string.find(what, \"bush\") or ", ""),
    "water is a ledge": (F, " or string.find(what, \"water\")", ""),
    "no room to stand there": (F, "free(x, y + 0.1, z, UP, tall) >= tall and ", ""),
    "something in the way": (F, " and free(eye.x, y + 0.15, eye.z, AHEAD, d) >= d", ""),
    "an unknown version ends it all": (F, "local ok, result = pcall(ledge_ahead, actor, dik)", "local ok, result = true, ledge_ahead(actor, dik)"),
    "asks an unknown version again": (F, "        leap.no_ledges = true\n", ""),
    "looks every frame": (F, "    if busy(state) then return wind_down() end\n    wind(actor, now, true)", "    if busy(state) then return wind_down() end\n    ledge(actor, dik)\n    wind(actor, now, true)"),
}

if __name__ == "__main__":
    run(TESTS, MUTANTS)
