"""Pressing the game's keys, for a keyboard that sends no letters while it acts as a controller, and for a controller."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pretend_game import CORE, CROUCH, DISPLAY, READER, RUN, SCRIPTS, STAND, WALK, Game, check, near, run, strings  # noqa: E402
from test_display import above, keys  # noqa: E402
from test_lean_crouch import crouch_eyes, lean_angle  # noqa: E402
from test_walk import run_speed, share, walk_speed  # noqa: E402

F, X, V = SCRIPTS[CORE], SCRIPTS[READER], SCRIPTS[DISPLAY]
KEYS = ("W", "S", "A", "D", "Q", "E", "Ctrl", "Space")
AXES = (("W", "S"), ("A", "D"), ("Q", "E"))                     # two keys on one axis: the stick shows only the deeper
ORDERS = ("W.keys_first = false ", "W.keys_first = true ")

# What other scripts hear of the keys: "+W" pressed, "W" held, "-W" let go of, with a ? if the game says that no finger is on
# it just then; and | at the end of each frame.
LISTEN = """
heard, W.asked_first = {}, key_state
function on_game_start()
    for _, e in ipairs({ { "on_key_press", "+" }, { "on_key_hold", "" }, { "on_key_release", "-" } }) do
        RegisterScriptCallback(e[1], function(dik)
            if W.names[dik] or dik == 42 then heard[#heard + 1] = e[2] .. (W.names[dik] or "Shift") .. (key_state(dik) == 1 and "" or "?") end
        end)
    end
    W.after_update = function() heard[#heard + 1] = "|" end
end
"""


# Another script that looks at the game's own numbers in every update, and at the crouch toggle when another key is pressed: how often
# it found something else
LOOKS = """
wrong, wrong_at_a_press = 0, 0
function on_game_start()
    local own = get_console_cmd(1, "g_crouch_toggle")
    RegisterScriptCallback("actor_on_update", function()
        if get_console_cmd(1, "g_crouch_toggle") ~= own or db.actor:get_actor_walk_accel() ~= 11.5 then wrong = wrong + 1 end
    end)
    RegisterScriptCallback("on_key_press", function(dik)
        if dik ~= 29 and get_console_cmd(1, "g_crouch_toggle") ~= own then wrong_at_a_press = wrong_at_a_press + 1 end
    end)
end
"""


def silent(options=(), setup="", **more):
    """A keyboard whose keys on the controller send no letters. The jump key has a control of its own, which has to be chosen."""
    return Game(options={"xinput/device": "silent", "xinput/jump": "rt", **dict(options)}, setup="W.types = false W.where.Space = 'rt' " + setup, **more)


def typing(options=(), setup="", **more):
    """The same one, if it typed."""
    return Game(options={"xinput/jump": "rt", **dict(options)}, setup="W.where.Space = 'rt' " + setup, **more)


def press(g, key, depth, ms=60):
    """With its letter, if it sends one, at the depth where the mod presses the key otherwise."""
    return g.key(key, depth, ms, 0.1, 0.05)


def stick(options=(), setup="", **more):
    """A controller."""
    return Game(options={"xinput/device": "stick", **dict(options)}, setup=setup, **{"pads": ({},), **more})


def push(g, degrees, far, ms=400, which="l", n=1):
    """Its stick is pushed that way, in degrees from straight ahead to the right, and that far."""
    return g.do("W.push(%s, %s, '%s', %d)" % (degrees, far, which, n)).run(ms)


def ways(g):
    """The directions that the player walks in, as keys."""
    return "".join(k for k, bit in zip("WSAD", (1, 2, 4, 8)) if g.w.real & bit)


def heard(g, since=0):
    """What other scripts heard in each frame."""
    out, now = [], []
    for what in list(g.lua.globals().listener.heard.values())[since:]:
        if what == "|":
            out.append(now)
            now = []
        else:
            now.append(what)
    return out


def depth(far):
    """How deep a key is for a stick that is pushed this far."""
    return 0.1 + 0.9 * (far - 0.24) / 0.76


def speed(d):
    return walk_speed(d) if d < 0.55 else run_speed(d)


def does_what_letters_do():
    """Each key at every depth, on its own and together: as on a keyboard that types."""
    for order in ORDERS:
        s, t = silent(setup=order), typing(setup=order)
        for key, d in (("W", 0.3), ("W", 0.7), ("W", 1), ("D", 0.4), ("W", 0), ("D", 1), ("D", 0), ("Ctrl", 0.4), ("S", 0.5), ("Ctrl", 1), ("Q", 0.3), ("S", 0),
                       ("Ctrl", 0), ("Q", 1), ("Q", 0.2), ("Q", 0), ("E", 0.5), ("A", 0.2), ("E", 0), ("A", 0)):
            for g in (s, t):
                press(g, key, d).run(500)
            what = "%s%s at %s: " % (order, key, d)
            near(what + "as fast", s.speed, t.speed, 0.001)
            near(what + "as high", s.eyes, t.eyes, 0.001)
            near(what + "as far over", s.tilt, t.tilt, 0.001)
            check(what + "the same for the game", s.w.real == t.w.real and s.w.look == t.w.look, s.w.real, t.w.real, s.w.look, t.w.look)
        check("nothing is left", s.speed == 0 and s.eyes == STAND and s.w.look == 1 and s.accel == WALK and s.w.wish == 0 and s.w.toggle.g_crouch_toggle is True, s.w.wish)
    near("and that is by the depth", press(silent(), "W", 0.3).run(500).speed, walk_speed(0.3))
    near("the lean", press(silent(), "E", 0.4).run(500).tilt, lean_angle(0.4), 0.03)
    near("the crouch", press(silent(), "Ctrl", 0.4).run(500).eyes, crouch_eyes(0.4), 0.006)
    near("both ways at once", press(press(silent(), "W", 1), "D", 1).run(500).speed, RUN)


def in_any_order():
    """Anything in any order, with whatever the game does meanwhile: the same comes of it as with letters."""
    for n in range(24):
        r = random.Random(n)
        setup = r.choice(ORDERS) + "W.dt = %d " % r.choice((7, 17, 33))
        for name in ("crouch", "sprint", "walk", "lookout"):
            setup += "W.toggle.g_%s_toggle = %s " % (name, r.choice(("true", "false")))
        options = {"main/" + o: r.random() < 0.8 for o in ("walk_on", "lean_on", "crouch_on", "walk_quiet")}
        s, t = games = [make(options, setup, scripts={"listener": LISTEN}) for make in (silent, typing)]
        down, done = {}, []
        for _ in range(30):
            key, d = r.choice(KEYS[:7]), r.choice((0, 0, 0.2, 0.45, 0.7, 1))
            now = r.choice((None, None, None, "zoom", "tired", "ladder", "menu", "vehicle", "paused", "input_off", "main_menu", "shift"))
            if now in ("paused", "main_menu"):                  # a toggle that is pressed in there: without letters the press comes after it
                key = r.choice(KEYS[:4])
            other = next((b if key == a else a for a, b in AXES if key in (a, b)), None)
            if d and down.get(other):
                d = 0
            down[key] = d
            done.append("%s %s%s" % (key, d, " " + now if now else ""))
            for g in games:
                if now in ("main_menu", "shift"):
                    g.do("W.main_menu = 'opens'" if now == "main_menu" else "").key("Shift", now == "shift" and 1 or 0, 10).run(100)
                elif now:
                    g.do("W.%s = true" % now).run(100)
                press(g, key, d).run(200)
                if now == "main_menu":
                    g.do("W.main_menu = nil")
                elif now == "shift":
                    g.key("Shift", 0, 10)
                elif now:
                    g.do("W.%s = false" % now)
                g.run(600)
            same = s.w.real == t.w.real and abs(s.speed - t.speed) < 0.01 and abs(s.eyes - t.eyes) < 0.001 and abs(s.tilt - t.tilt) < 0.01
            # a toggle's key that is still down after the game's menu is pressed once more by the engine, which only knows letters
            if now == "main_menu" and not same:
                break
            check("game %d" % n, same, done, (s.w.real, s.speed, s.eyes, s.tilt), (t.w.real, t.speed, t.eyes, t.tilt))
            check("game %d, the car" % n, sorted(set(s.w.car.split())) == sorted(set(t.w.car.split())), done, s.w.car, t.w.car)
        check("game %d: no error" % n, "!" not in s.log, s.log)


def jumps():
    """The jump key, too: by itself it jumps when it goes down, and with the option it winds up and jumps when let go of."""
    def top(g, down, up, held=400):
        n = len(g.w.trace)
        press(g, "Space", down, 40).run(held)
        low = min(f["eye_goal"] for f in g.frames(n))
        press(g, "Space", 0, up).run(1500)
        return max(f["y"] for f in g.frames(n)), low

    for order in ORDERS:
        own = top(typing(setup=order), 1, 40)[0]
        check("the game's own jump", own > 1.1, own)
        near("at once", top(silent(setup=order), 1, 40)[0], own, 0.03)
        near("however light", top(silent(setup=order), 0.2, 40)[0], own, 0.03)
        for down, up in ((1, 30), (1, 100), (1, 160), (0.6, 40)):
            s, t = (make({"main/jump_on": True}, order) for make in (silent, typing))
            for g in (s, t):                                    # the first one on a keyboard that types is on trust
                top(g, 1, 40)
            a, b = top(s, down, up), top(t, down, up)
            near("%s, %s down and up in %d ms: as high" % (order, down, up), a[0], b[0], 0.12)
            near("and as low before it", a[1], b[1], 0.003)
            check("and done", s.w.jump_speed == 6.85 and s.eyes == STAND and s.w.wish == 0, s.w.jump_speed, s.eyes, s.w.wish)
        s = silent({"main/jump_on": True}, order)
        high, low = top(s, 1, 900)
        check("let go of slowly: no jump", high == 0 and low < STAND - 0.24, high, low)
    # a key without a control stays the game's: nothing is wound up on trust
    g = silent({"main/jump_on": True, "xinput/jump": "none"}, "W.where.Space = nil ").key("Space", 1).run(200)
    check("a real jump key beside it jumps at once", max(f["y"] for f in g.frames()) > 0.5)


def what_others_hear():
    """Pressed once, held in every frame, let go of once; in a frame, all that change come before all that are held. A finger is on
    the key for as long, says the game. That is what a keyboard does, and what the other mods go by."""
    def play(g):
        for key, d, ms in (("W", 0.5, 100), ("D", 1, 100), ("W", 0, 30), ("Q", 1, 100), ("D", 0, 100), ("Ctrl", 0.6, 200), ("Q", 0, 20), ("Ctrl", 0, 100)):
            press(g, key, d, 20).run(ms)
        return g.run(200)

    def short(frames):
        """Without the order among those that change and those that are held, and each kind of frame once."""
        out = []
        for f in frames:
            f = sorted(x for x in f if x[0] in "+-") + sorted(x for x in f if x[0] not in "+-")
            if f and (not out or out[-1] != f):
                out.append(f)
        return out

    for order in ORDERS:
        for toggle in ("true", "false"):
            s, t = (play(make(setup=order + "W.toggle.g_crouch_toggle = %s " % toggle, scripts={"listener": LISTEN})) for make in (silent, typing))
            for f in heard(s):
                held = [x[0] not in "+-" for x in f if not x.endswith("Ctrl?")]         # the end of a toggled crouch has a press of its own
                check("what changes comes first", held == sorted(held), f)
            check(order + toggle, short(heard(s)) == short(heard(t)), short(heard(s)), short(heard(t)))
            now = heard(s)
            check("pressed and let go of once", [sum(f.count(x) for f in now) for x in ("+W", "-W?", "+D", "-D?", "+Q", "-Q?")] == [1] * 6, now)
            on = [i for i, f in enumerate(now) if "W" in f]
            check("held in every frame", on == list(range(on[0], on[0] + len(on))) and all(f.count("W") <= 1 for f in now) and "+W" in now[on[0]] and "-W?" in now[on[-1] + 1], on)


def only_if_asked():
    """Unless the player says so, the mod presses none of these keys, and the game's own function answers for them."""
    g = Game(setup="W.types = false W.where.Space = 'rs_up' ", options={"main/jump_on": True}, scripts={"listener": LISTEN})
    for key in KEYS:
        press(g, key, 1).run(300)
    check("nothing", not any(heard(g)), heard(g))
    check("the game's own", g.lua.eval("key_state == W.asked_first"))
    check("nobody moves", not any(f["speed"] or f["tilt"] or f["y"] for f in g.frames()))
    g = silent(scripts={"listener": LISTEN})
    check("nor before the first press", g.lua.eval("key_state == W.asked_first"))
    press(g, "W", 0.5).key("Shift", 1).run(100)
    seen = [g.lua.eval("key_state(%d)" % dik) for dik in (17, 42, 30)]
    check("then it is asked for all others", seen == [1, 1, 0], seen)
    check("and in the end for this one", press(g, "W", 0).run(200).lua.eval("key_state(17)") == 0)


def two_on_one_axis():
    """The deeper one hides the other, and nobody could tell whether that is still down. So only the deeper one is."""
    g = press(silent(), "A", 0.5).run(300)
    check("left", ways(g) == "A", ways(g))
    check("right, as soon as that is deeper", ways(press(g, "D", 0.8).run(300)) == "D", ways(g))
    check("left again", ways(press(g, "D", 0).run(300)) == "A", ways(g))
    g = press(press(press(silent(), "A", 0.5).run(300), "D", 0.8).run(300), "A", 0).run(300)
    check("not stuck if the first one was let go of meanwhile", ways(g) == "D", ways(g))


def against_a_wall():
    """Below 0.2 meters a second the engine takes the directions out of the player's state, whatever keys are down. They stay down."""
    for order in ORDERS:
        for name, make, go, stop in (("letters", typing, lambda g: press(g, "W", 0.35), lambda g: press(g, "W", 0)),
                                     ("silent", silent, lambda g: press(g, "W", 0.35), lambda g: press(g, "W", 0)),
                                     ("stick", stick, lambda g: push(g, 0, 0.45, 0), lambda g: push(g, 0, 0, 0))):
            g = go(make(setup=order, scripts={"listener": LISTEN})).run(400)
            check(name + ": walks", ways(g) == "W", ways(g))
            g.do("W.wall = true").run(500)
            check(name + ": gets nowhere", ways(g) == "" and g.w.drift == 0, ways(g), g.w.drift)
            g.do("W.wall = false").run(100)
            check(name + ": and on", ways(g) == "W", ways(g))
            stop(g).run(300)
            now = heard(g)
            on = [i for i, f in enumerate(now) if "W" in f]
            check(name + ": one press, held in every frame, let go of once", [sum(f.count(x) for f in now) for x in ("+W", "-W?")] == [1, 1] and on == list(range(on[0], on[0] + len(on))), now)


def round_the_stick():
    """The game walks in eight directions. Each of the four counts up to 65 degrees beside it, so there are two of them about
    halfway between, and it is as fast there."""
    for order in ORDERS:
        g = stick(setup=order)
        for degrees in range(0, 360, 3):
            push(g, 0, 0, 60)
            want = "".join(k for k, to in zip("WSAD", (0, 180, 270, 90)) if abs((degrees - to + 180) % 360 - 180) < 65)
            push(g, degrees, 1, 60)
            check("%sat %d degrees" % (order, degrees), ways(g) == want, ways(g), want)
        for degrees in (0, 30, 45, 60, 90, 270, 315):
            near("as fast at %d degrees" % degrees, push(g, degrees, 1, 500).speed, RUN)
            near("and pushed halfway", push(g, degrees, 0.55, 500).speed, walk_speed(depth(0.55)))


def no_flicker_between_two_ways():
    """A direction that counts goes on a little further than where it would begin."""
    g = stick()
    seen = []
    for degrees in list(range(0, 90)) + list(range(89, -1, -1)):
        push(g, degrees + 0.5, 0.9, 40)
        if not seen or seen[-1][1] != ways(g):
            seen.append((degrees + 0.5, ways(g)))
    check("over to the right and back", seen == [(0.5, "W"), (25.5, "WD"), (70.5, "D"), (64.5, "WD"), (19.5, "W")], seen)
    changes, last = 0, ways(push(g, 25, 0.9, 200))
    for i in range(100):
        now = ways(push(g, 25 + (2 if i % 2 else -2), 0.9, 17))
        changes, last = changes + (now != last), now
    check("a thumb that trembles", changes <= 1, changes)
    # but a new push begins anew, wherever the stick came to rest
    push(g, 0, 0.9, 200)
    push(g, 68, 0.1, 200)
    check("no longer straight ahead", ways(push(g, 68, 0.9, 200)) == "D", ways(g))


def as_far_as_it_is_pushed():
    """The speed goes from a crawl to a run, and the middle, where a stick never quite rests, is nothing."""
    g = stick()
    for far in (0.05, 0.15, 0.2, 0.23):
        check("%s is still the middle" % far, push(g, 200, far, 300).speed == 0 and g.w.wish == 0, g.speed)
    for degrees in (0, 45, 90):
        last = 0
        for far in (0.26, 0.35, 0.45, 0.55, 0.6, 0.65, 0.7, 0.8, 0.9, 1):
            near("%s at %d degrees" % (far, degrees), push(g, degrees, far, 500).speed, speed(depth(far)), 0.001)
            check("faster than before", g.speed > last or far == 1, last, g.speed)
            last = g.speed
        push(g, 0, 0)
    push(g, 0, 0.26, 300)
    check("held a little below where it begins", push(g, 0, 0.21, 300).speed > 0)
    check("then it ends", push(g, 0, 0.19, 300).speed == 0 and g.w.wish == 0)
    near("further than a circle", push(g, 45, 1.3, 400).speed, RUN)
    # quiet, crouched and aiming, as with a key
    g = push(stick(), 0, 0.45, 600)
    check("the game sees a walk", g.has("WALK"))
    near("aiming", g.do("W.zoom = true").run(400).speed, share(depth(0.45)) * WALK)
    near("and crouched, by a button", g.do("W.zoom = false").key("Ctrl", 1).run(500).speed, share(depth(0.45), 0.15) * RUN * 0.45)
    # sprinting, by a button as well
    g = push(stick(), 0, 1).key("Shift", 1).run(100).key("Shift", 0).run(400)
    near("sprints", g.speed, RUN * 2.08)


def the_rest_of_a_controller():
    """Its other stick is for the view and its triggers for the gun, unless the player chooses one for something."""
    everything = "W.pads[1] = { rx = -32767, ry = -32767, lt = 255, rt = 255 }"
    g = stick(scripts={"listener": LISTEN}).do(everything).run(500)
    check("nothing is pressed", not any(heard(g)), heard(g)[-1])
    k = keys(g)
    check("or shown", all(v["at"] == 0 and not v["lit"] for v in k.values()), k)
    g = stick({"xinput/crouch": "lt"}).do("W.pads[1] = { lt = 128 }").run(500)
    near("crouched by a trigger", g.eyes, crouch_eyes(128 / 255), 0.006)
    check("and up again", g.do("W.pads[1] = { lt = 10 }").run(500).eyes == STAND, g.eyes)
    g = push(stick({"xinput/lean_left": "rs_left", "xinput/lean_right": "rs_right"}), 90, 0.6, 500, "r")
    near("leans by the other stick", g.tilt, lean_angle(depth(0.6)), 0.03)
    near("not when it goes up", push(g, 10, 0.6, 500, "r").tilt, 0)
    right = {"xinput/forward": "rs_up", "xinput/back": "rs_down", "xinput/left": "rs_left", "xinput/right": "rs_right"}
    g = push(stick(right), 45, 0.9, 500, "r")
    check("walks by the right stick", ways(g) == "WD", ways(g))
    near("as fast as by the left one", g.speed, speed(depth(0.9)))
    g = push(stick(right), 45, 0.9)
    check("and not by the left one then", ways(g) == "", ways(g))
    g = push(stick({"xinput/left": "none"}), 270, 1)
    check("one that is left out", ways(g) == "", ways(g))


def beside_a_real_keyboard():
    """Whoever has both can use both. A letter has no depth then, so it is a full press; and the same key on both is the keyboard's."""
    g = push(stick(), 0, 0.4).key("A", 1).run(400)
    check("both", ways(g) == "WA", ways(g))
    near("a full press", g.speed, RUN)
    near("the stick alone again", g.key("A", 0).run(500).speed, walk_speed(depth(0.4)))
    for order in ORDERS:
        g = push(stick(setup=order, scripts={"listener": LISTEN}), 0, 0.4).key("W", 1).run(400)
        near("W on both", g.speed, RUN)
        near("W let go of", g.key("W", 0).run(500).speed, walk_speed(depth(0.4)))
        push(g.key("W", 1).run(300), 0, 0)
        near("the stick let go of", g.speed, RUN)
        check("and then W", g.key("W", 0).run(300).speed == 0 and g.w.wish == 0, g.speed)
        check("each time it was let go of, it was up", all("-W" not in f for f in heard(g)), heard(g))
    g = stick().key("Ctrl", 1).run(400)
    near("crouches as ever, by a key", g.eyes, CROUCH, 0.001)
    near("and stays down, as the player has set it", g.key("Ctrl", 0).run(400).eyes, CROUCH, 0.001)
    near("until the next press", g.key("Ctrl", 1).run(100).key("Ctrl", 0).run(400).eyes, STAND, 0.001)
    near("leans as ever", g.key("Q", 1).run(400).tilt, -45)
    # the crouch key on both
    for order in ORDERS:
        g = stick({"xinput/crouch": "lt"}, order).do("W.pads[1] = { lt = 153 }").run(500)
        near("by the trigger", g.eyes, crouch_eyes(0.6), 0.006)
        near("a real press is a whole one", g.key("Ctrl", 1).run(400).eyes, CROUCH, 0.001)
        near("and then it is the trigger's again", g.key("Ctrl", 0).run(400).eyes, crouch_eyes(0.6), 0.006)
        check("which ends it", g.do("W.pads[1] = {}").run(400).eyes == STAND and not g.has("CROUCH") and g.w.wish == 0, g.eyes, g.w.wish)
    # one key for two things
    g = stick({"xinput/lean_left": "lt"}, "W.bind.kL_LOOKOUT = { 17, 0 } ", scripts={"listener": LISTEN})
    for far, pull in ((1, 0), (1, 255), (0, 255), (1, 255), (1, 0), (0, 0), (0, 255), (0, 0)):
        push(g.do("W.pads[1].lt = %d" % pull), 0, far, 150)
        check("down as long as one of them needs it", (g.lua.eval("key_state(17)") == 1) == bool(far or pull), far, pull)
    both = [x for f in heard(g) for x in f if x.strip("+-?") == "W"]
    down = False
    for x in both:
        check("pressed, held and let go of in turn", {"+": not down, "W": down, "-": down}[x[0]], both)
        down = x[0] != "-"


def when_the_game_stops():
    """In a pause and in the game's menu nothing is updated, so what the finger does there shows right after it."""
    for stop, go in (("W.paused = true", "W.paused = false"), ("W.main_menu = 'opens'", "W.main_menu = nil"), ("W.main_menu = 'opens' W.by_mouse = true", "W.main_menu = nil")):
        g = push(stick(scripts={"listener": LISTEN}), 0, 0.4).do(stop).run(100)
        n = len(heard(g))
        push(g, 0, 0, 500).do(go).run(60)
        check("%s: let go of in there" % stop, g.speed == 0 and g.w.wish == 0, g.speed)
        check("heard once", sum(f.count("-W?") for f in heard(g)[n - 1:]) == 1, heard(g)[n - 1:])
        g.do(stop).run(100)
        n = len(g.lua.globals().listener.heard)
        push(g, 90, 0.4, 500)
        check("a press waits for the end of it, or the game would miss it", len(g.lua.globals().listener.heard) == n, stop)
        g.do(go).run(500)
        near("%s: pushed in there" % stop, g.speed, walk_speed(depth(0.4)))
        g.do(stop).run(500)
        n = len(g.w.trace)
        near("held all the time", g.do(go).run(500).speed, walk_speed(depth(0.4)))
        check("not a moment's rest after it", all(f["speed"] for f in g.frames(n)), stop)
        check("still to the right", ways(g) == "D", ways(g))


def crouched_when_the_game_stops():
    """The game's menu can save the player's settings, so it finds their own crouch toggle, although the key is down."""
    for toggle in ("true", "false"):
        for order in ORDERS:
            for stop, go in (("W.main_menu = 'opens'", "W.main_menu = nil"), ("W.main_menu = 'opens' W.by_mouse = true", "W.main_menu = nil"), ("W.paused = true", "W.paused = false")):
                g = press(silent(setup=order + "W.toggle.g_crouch_toggle = " + toggle), "Ctrl", 0.6).run(500).do(stop).run(300)
                what = "%s, %s, %s: " % (toggle, order, stop)
                check(what + "the player's setting", "main_menu" not in stop or g.w.toggle.g_crouch_toggle is (toggle == "true"))
                near(what + "still held", g.do(go).run(400).eyes, crouch_eyes(0.6), 0.006)
                press(g.do(stop).run(100), "Ctrl", 0).run(300).do(go).run(400)
                check(what + "let go of in there", g.eyes == STAND and not g.has("CROUCH") and g.w.wish == 0 and g.w.toggle.g_crouch_toggle is (toggle == "true"), g.eyes, g.w.wish)
                near(what + "pressed in there", press(g.do(stop).run(100), "Ctrl", 0.4).run(300).do(go).run(400).eyes, crouch_eyes(0.4), 0.006)
                check(what + "and up", press(g, "Ctrl", 0).run(400).eyes == STAND and not g.has("CROUCH"), g.eyes)
                # another mod says that options have changed, in the very frame before the key comes up
                press(g, "Ctrl", 0.6).run(300)
                press(g, "Ctrl", 0, 1).do("W.send('on_option_change')").run(400)
                check(what + "new options", g.eyes == STAND and not g.has("CROUCH") and g.w.toggle.g_crouch_toggle is (toggle == "true"), g.eyes)


def the_games_own_numbers():
    """What is changed for the keys is put back with the next update, as with a keyboard that types. So a script that looks after this
    one's never finds anything else; and nobody does who looks at the crouch toggle as a key is pressed."""
    for toggle in ("true", "false"):
        for order in ORDERS:
            setup = order + "W.toggle.g_crouch_toggle = " + toggle
            seen = {}
            for name in ("a_script", "script"):                 # it is updated before this mod, or after it
                for make in (silent, typing):
                    g = make(setup=setup, scripts={name: LOOKS})
                    for key, d in (("Ctrl", 0.6), ("W", 0.4), ("Ctrl", 0), ("W", 0)):
                        press(g, key, d).run(400)
                    press(g, "Ctrl", 0.6).run(300).do("W.vehicle = true").run(100)
                    before = g.lua.globals()[name].wrong
                    press(g, "Ctrl", 0).run(300)
                    check("in a car", g.lua.globals()[name].wrong == before, toggle, order, name)
                    seen[make] = g.do("W.vehicle = false").run(300).lua.globals()[name].wrong
                    for others in (("Space",), ("A", "Space")):         # all at once
                        for d in (0.6, 0):
                            for key in ("Ctrl", *others):
                                press(g, key, d, 1)
                            g.run(300)
                    press(g, "Ctrl", 0.6).run(200).key("F", 1, 1).run(100)
                    check("at a press", g.lua.globals()[name].wrong_at_a_press == 0, toggle, order, name)
                check("as often as with letters", abs(seen[silent] - seen[typing]) <= 3 and (name != "script" or seen[silent] == 0), toggle, order, name, list(seen.values()))


def in_a_car():
    """It gets the keys, each once, and nothing goes on afterwards."""
    g = push(stick(), 0, 0.4).do("W.vehicle = true").run(200).do("W.car = ''")
    push(g, 90, 1, 300)
    push(g, 0, 0, 300)
    check("the car's keys", sorted(g.w.car.split()) == sorted("-kFWD +kR_STRAFE -kR_STRAFE".split()), g.w.car)
    check("on foot again", g.do("W.vehicle = false").run(300).speed == 0 and g.accel == WALK, g.speed)
    for toggle in ("true", "false"):
        for order in ORDERS:
            for late in ("W.vehicle = true", "W.get_in = true"):
                g = press(silent(setup=order + "W.toggle.g_crouch_toggle = " + toggle), "Ctrl", 0.6).run(400).do(late).run(300)
                near("still crouched when out again", g.do("W.vehicle = false").run(400).eyes, crouch_eyes(0.6), 0.006)
                press(g.do(late).run(300), "Ctrl", 0).run(300).do("W.vehicle = false").run(400)
                check("the crouch key let go of in there", g.eyes == STAND and not g.has("CROUCH") and g.w.wish == 0 and g.w.toggle.g_crouch_toggle is (toggle == "true"), toggle, order, late, g.eyes)


def another_controller():
    """The one that is used is found, whichever Windows counts first."""
    g = stick(pads=({}, {}, {"lx": 3000, "ly": -4000})).run(1000)
    check("at rest", g.w.wish == 0)
    near("the second", push(g, 0, 0.4, 700, n=2).speed, walk_speed(depth(0.4)))
    check("in the log", "the one in use is Xbox controller 2" in g.log, g.log)
    push(g, 0, 0, 300, n=2)
    near("the first", push(g, 0, 0.4, 700, n=1).speed, walk_speed(depth(0.4)))
    push(g, 90, 1, 700, n=2)
    check("not while that is in use", ways(g) == "W", ways(g))
    g = stick(pads=({"lx": 5000, "ly": 5000}, {}))
    near("a worn stick doesn't keep it", push(g, 0, 1, 700, n=2).speed, RUN)
    g = push(stick({"xinput/pad": 1}, pads=({}, {})), 0, 1, 700, n=2)
    check("not if the player chose one", g.speed == 0, g.speed)
    near("which works", push(g, 0, 1, 500).speed, RUN)
    g = Game(options={"xinput/device": "silent"}, setup="W.types = false ", pads=({}, "keyboard"))
    near("a keyboard, too", press(g, "W", 0.5).run(700).speed, walk_speed(0.5))
    check("in the log, too", "the keyboard is Xbox controller 2" in g.log, g.log)
    near("each key", press(press(g, "W", 0).run(300), "Q", 0.5).run(700).tilt, -lean_angle(0.5), 0.03)


def unplugged():
    """Its keys come up at once, and it works again when it is back."""
    for options in ({}, {"main/keys": False}):
        g = push(stick(options, scripts={"listener": LISTEN}), 0, 1).do("W.pads[1] = nil").run(60)
        check("stops", g.speed == 0 and g.w.wish == 0 and g.lua.eval("key_state(17)") == 0, g.speed)
        check("the key is let go of once", sum(f.count("-W?") for f in heard(g)) == 1)
        push(g.do("W.pads[1] = {}"), 0, 1, 3500)
        near("back", g.speed, RUN)


def new_options():
    """They count at once, whatever is down."""
    g = push(stick(scripts={"listener": LISTEN}), 0, 1).do("W.options['hall_keys/xinput/device'] = 'types' W.send('on_option_change')").run(100)
    check("switched off: the key comes up", g.speed == 0 and g.w.wish == 0 and sum(f.count("-W?") for f in heard(g)) == 1, g.speed)
    near("and on again", g.do("W.options['hall_keys/xinput/device'] = 'stick' W.send('on_option_change')").run(400).speed, RUN)
    check("said in the log each time", g.log.count("this mod presses the keys, for a controller") == 2, g.log)
    g.do("W.send('on_option_change')").run(200)
    check("another mod's options are nothing to it", g.log.count("this mod presses the keys") == 2 and g.speed > RUN * 0.99, g.log)
    # where a worn stick rests was learned by a keyboard that types; without letters a press counts from the top
    g = Game(pads=({"ly": 6000},)).run(2500).do("W.options['hall_keys/xinput/device'] = 'silent' W.send('on_option_change')").run(300)
    near("a keyboard that doesn't type has no worn sticks", g.speed, walk_speed(6000 / 32767))
    g = silent({"main/walk_on": False, "main/lean_on": False, "main/crouch_on": False})
    near("walking the game's way", press(g, "W", 0.3).run(400).speed, RUN)
    near("leaning, too", press(press(g, "W", 0).run(200), "Q", 0.3).run(400).tilt, -45)
    press(press(g, "Q", 0).run(200), "Ctrl", 0.3).run(400)
    near("crouching, too", press(g, "Ctrl", 0).run(400).eyes, CROUCH, 0.001)


def the_end():
    """After the player's death, or on leaving, no key is down any more, and none is pressed."""
    for ends in ("W.die()", "W.send('actor_on_net_destroy')"):
        g = push(stick(scripts={"listener": LISTEN}), 0, 1)
        n = len(heard(g))
        g.do(ends)
        check(ends, g.lua.eval("key_state(17)") == 0)
        push(g, 90, 1, 300)
        check("nothing more is pressed", not any(heard(g)[n:]), heard(g)[n:])
    # one that another mod prevents
    g = push(stick(), 0, 1).do("W.send('actor_on_before_death', 0, { ret_value = false })").run(300)
    near("not the end after all", g.speed, RUN)


def an_error_stays_here():
    """Then all of it is let go of, and the game has its own values."""
    g = push(stick(scripts={"listener": LISTEN}), 45, 0.4)
    g.do("saved = db.actor.get_actor_run_coef db.actor.get_actor_run_coef = nil").run(60).do("db.actor.get_actor_run_coef = saved").run(300)
    check("one line in the log", g.log.count("switched off after an error") == 1, g.log)
    check("the keys are up", g.speed == 0 and g.w.wish == 0 and g.accel == WALK and g.lua.eval("key_state(17) + key_state(32)") == 0, g.speed)
    last = next(i for i, f in enumerate(heard(g)) if "-W?" in f)
    f = heard(g)[last]                                          # it came upon the hold of W, which goes on to the scripts after this one
    check("each once, and nothing after that", f[-3:] in (["-W?", "-D?", "W?"], ["-D?", "-W?", "W?"]) and not any(heard(g)[last + 1:]), heard(g)[last:last + 3])


def an_error_of_another_mod():
    """The keys go through the other mods' scripts. What fails there is theirs, and they hear of it."""
    bad = {"other": "function on_game_start() RegisterScriptCallback('on_key_hold', function(dik) if fail then error('theirs') end end) end"}
    g = push(stick(scripts=bad), 0, 1)
    try:
        g.do("fail = true").run(100)
        check("the error goes where it belongs", False)
    except Exception as e:
        check("theirs", "theirs" in str(e), e)
    check("not blamed on this mod", "switched off" not in g.log, g.log)
    near("and the mod goes on", g.do("fail = false").run(300).speed, RUN)


def without_the_games_help():
    """An older game can't say whether a key is down; an action may have no key, or only a second one."""
    g = push(stick(setup="key_state = nil "), 0, 0.4, 600)
    near("walks all the same", g.speed, walk_speed(depth(0.4)))
    check("nothing is made up", g.lua.eval("key_state") is None)
    check("and stops", push(g, 0, 0, 300).speed == 0)
    g = push(stick(setup="W.bind.kFWD = { 0, 0 } W.names[0] = 'none' ", scripts={"listener": LISTEN}), 0, 1)
    check("no key for it", g.speed == 0 and "!" not in g.log and not any(heard(g)), g.log, heard(g)[-1])
    near("the others work", push(g, 90, 1).speed, RUN)
    g = push(stick(setup="W.bind.kFWD = { 0, 200 } "), 0, 0.4, 600)
    near("the second one", g.speed, walk_speed(depth(0.4)))


def what_the_picture_says():
    """It says what is missing, but not what is as it has to be."""
    no_depth, no_letter, nobody = (strings()["st_hall_keys_" + t] for t in ("no_depth", "no_letter", "none"))
    g = press(Game(setup="W.types = false "), "W", 1).run(1500)
    check("a keyboard that doesn't type, before the player says so", above(g) == no_letter % "W", above(g))
    check("no controller", above(stick(pads=())) == nobody, above(stick(pads=())))
    g = press(silent(), "W", 1).run(1500)
    k = keys(g)["W"]
    check("then nothing is missing", above(g) == "" and k["at"] == 1 and k["lit"], above(g), k)
    g = push(stick(), 45, 1, 1500)
    k = keys(g)
    check("nor from a controller", above(g) == "" and k["W"]["at"] == k["D"]["at"] == 1 and k["W"]["lit"] and k["D"]["lit"] and not k["A"]["lit"], above(g), k)
    push(g, 0, 0).key("Q", 1).run(1500)
    check("a letter beside it has no depth, as it has to be", above(g) == "" and keys(g)["Q"]["lit"], above(g))
    g = silent(setup="W.where.Ctrl = nil ").key("Ctrl", 1).run(1500)
    check("a key that isn't on the keyboard's controller", above(g) == no_depth % "Ctrl", above(g))
    g = push(stick(setup="W.bind.kFWD = { 0, 0 } "), 0, 1, 1500)
    check("an action without a key isn't the keyboard's fault", above(g) == "", above(g))
    g = push(stick().do("W.input_off = true"), 0, 1, 1500)
    check("the game takes no keys, as in some scenes", above(g) == "" and g.speed == 0, above(g))
    near("and then it does", g.do("W.input_off = false").run(500).speed, RUN)


def few_looks():
    """One in every frame, and one more for the picture, unless the keys come just before that. The others that could be there are asked
    now and then: that takes long where none is."""
    for options in ({}, {"main/keys": False}):
        for order in ORDERS:
            looks = 1 if options or "true" in order else 2
            g = stick({**options, "main/jump_on": True}, order)
            for far in (0, 1):
                push(g, 45, far, 100)
                n, f = g.w.reads, len(g.w.trace)
                g.run(6000)
                frames, extra = len(g.w.trace) - f, 0 if far else 6000 / 3000 * 3 + 6000 / 100 + 4
                check("%s, %s, pushed %s" % (options, order, far), looks * frames - 2 <= g.w.reads - n <= looks * frames + 8 + extra, frames, g.w.reads - n)
    # and it is in time without the picture as well
    g = stick({"main/keys": False}).run(2000)
    n = len(g.w.trace)
    push(g, 0, 1, 200)
    first = [f["speed"] > 0 for f in g.frames(n)].index(True)
    check("walks in the next frame, as with a letter", first == 0, first)


TESTS = [does_what_letters_do, in_any_order, jumps, what_others_hear, only_if_asked, two_on_one_axis, against_a_wall, round_the_stick, no_flicker_between_two_ways,
         as_far_as_it_is_pushed, the_rest_of_a_controller, beside_a_real_keyboard, when_the_game_stops, crouched_when_the_game_stops, the_games_own_numbers, in_a_car,
         another_controller, unplugged, new_options,
         the_end, an_error_stays_here, an_error_of_another_mod, without_the_games_help, what_the_picture_says, few_looks]

MUTANTS = {
    # hall_keys.script
    "a letter from elsewhere has a depth": (F, "return typed[dik] ~= nil end", "return true end"),
    "a jump key without a depth winds up on trust": (F, " or reader and not reader.presses and leap.plain ~= dik", " or reader and leap.plain ~= dik"),
    "nobody vouches for its keys": (F, "                vouch()\n", ""),
    "it vouches for every key": (F, "if typed[dik] then return 1 end", "if next(typed) then return 1 end"),
    "lets go at a wall": (F, "presses and depths[part] or 0, typing[part]", "presses and (i > 4 or not typing[part] or level.actor_moving_state() % 16 > 0) and depths[part] or 0, typing[part]"),
    "it vouches from the start": (F, "local function plan_strokes()\n", "local function plan_strokes()\n    vouch()\n"),
    "a real key isn't noticed": (F, "if dik and by_letter(dik) then", "if false then"),
    "pressed beside a real key": (F, " and not typed[dik] and not by_letter(dik) then", " and not typed[dik] then"),
    "one key pressed twice": (F, " and not typed[dik] and not by_letter(dik) then", " and not by_letter(dik) then"),
    "a key that isn't there": (F, "if dik ~= 0 and not typed", "if not typed"),
    "comes up at the line": (F, "elseif dik and d < START / 2 then", "elseif dik and d < START then"),
    "stays down to the end": (F, "elseif dik and d < START / 2 then", "elseif dik and d <= 0 then"),
    "pressed by a touch": (F, "elseif not dik and d >= START then", "elseif not dik and d > 0 then"),
    "nobody hears it is let go of": (F, "            stroke(level.release_action, dik)\n", ""),
    "held before the others are pressed": (F, "                stroke(level.press_action, dik)\n", "                stroke(level.press_action, dik) stroke(level.hold_action, dik)\n"),
    "pressed again in every frame": (F, "if dik then stroke(level.hold_action, dik) end", "if dik then stroke(level.press_action, dik) stroke(level.hold_action, dik) end"),
    "another mod's error is ours": (F, "        my_turn()\n        type_strokes()\n", "        my_turn()\n        guarded(type_strokes)()\n"),
    "it doesn't hear of its own keys": (F, "        my_turn()\n        type_strokes()\n", "        my_turn()\n        ours = frame type_strokes() ours = -1\n"),
    "goes on after an error": (F, "        if strokes ~= list then return end                              -- one of them was the last\n", ""),
    "keys stay down after an error": (F, "    for dik in pairs(typed) do later(level.release_action, dik) end\n", ""),
    "seem to be, after an error": (F, "    drop_strokes()\n    pcall(drop_hidden_key)", "    pcall(drop_hidden_key)"),
    "seem to be, after death": (F, "local function on_death()\n    drop_strokes()\n", "local function on_death()\n"),
    "seem to be, after leaving": (F, "    s = nil\n    drop_strokes()\n", "    s = nil\n"),
    "looks now and then": (F, "    if reader and reader.presses then read(time_global()) end\n", ""),
    "types only once": (F, "        return false                                                    -- not the last time\n", "        return true\n"),
    "the toggle is off in the car": (F, "if duck.held_over and not riding then stroke", "if duck.held_over then stroke"),
    "the wrong toggle when a key is pressed": (F, "    if ours ~= frame then toggle_back_early() end\n", ""),
    # hall_keys_xinput_mcm.script
    "flickers between two directions": (X, "(pointed[part] and STAYS or BESIDE)", "BESIDE"),
    "a stick is never at rest": (X, "local MIDDLE = 0.24 ", "local MIDDLE = 0.05 "),
    "only straight ahead is a full press": (X, "    return pointed[part] and d or 0\n", "    return pointed[part] and d * along / far or 0\n"),
    "the view leans the player": (X, "        if reader.gamepad and i > 4 then break end ", "        "),
    "a worn stick keeps the other controller away": (X, "(reader.presses and 0.3 or 0)", "0"),
    "leaves the controller in use": (X, "(reader.presses and 0.3 or 0)", "(reader.presses and 2 or 0)"),
    "a new device isn't noticed": (X, "tostring(option(\"device\", \"types\")) }", "\"\" }"),
    "a hidden key may still be down": (X, "depths[part] = reader.gamepad and pushed(part, c) or moved(c) end", "depths[part] = moved(c) > 0 and moved(c) or -moved(OTHER_WAY[c]) end"),
    "where it rested counts for another device": (X, " elseif was and kind ~= was then use(pad) end", " end"),
    "a keyboard that doesn't type is left alone": (X, "reader.presses = reader.gamepad or kind == \"silent\"", "reader.presses = reader.gamepad"),
    # hall_keys_display.script
    "a letter beside a controller lacks its depth": (V, "or reader.gamepad or key_state", "or key_state"),
    "the mod's own key lacks its letter": (V, "not (typed or reader.presses)", "not typed"),
}

if __name__ == "__main__":
    run(TESTS, MUTANTS)
