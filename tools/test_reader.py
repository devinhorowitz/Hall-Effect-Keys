"""Finding the keyboard and reading it: the reader for Xbox controllers, and what the mod promises other readers."""
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pretend_game import CORE, CROUCH, L, READER, ROOT, RUN, SCRIPTS, STAND, WALK, Game, check, near, run, source  # noqa: E402

C, X = SCRIPTS[CORE], SCRIPTS[READER]
MUTANTS = {
    "only the first controller": (X, "for i = 0, 3 do", "for i = 0, 0 do"),
    "stays with a resting controller": (X, "if find(shows_one, now) then", "if false then"),
    "a wrong find stays": (X, "part, control = held, auto[held] and USUAL[held] or map[held]", "part, control = held, map[held]"),
    "a worn stick counts": (X, "return v > (still and 0 or math.min(0.3, rest[control] or 0) + 0.03) and v or 0", "return v"),
    "only one key is looked for": (X, "if control and at[control] > 0.3 then return true end", "return control and at[control] > 0.3"),
    "a script's key is a finger's": (C, "    if by_hand(dik) then\n        hand[key[1]] = frame\n        read(now, key[1])\n    end", "    if true then\n        hand[key[1]] = frame\n        read(now, key[1])\n    end"),
    "a key without a depth changes the keyboard": (X, "        if moved(c) > (reader.presses and 0.3 or 0) then return end\n", ""),
    "a hidden key is up": (X, "d > 0 and d or -moved(OTHER_WAY[c])", "d"),
    "no jump key": (X, "\"crouch\", \"jump\" }\n-- the control", "\"crouch\" }\n-- the control"),
    "a worn stick is the keyboard": (X, "if control and at[control] > 0.3 then", "if control and at[control] > 0 then"),
    "chosen controller ignored": (X, "fixed = number > 0", "fixed = false"),
    "chosen controller off by one": (X, "if fixed then use(number - 1) elseif", "if fixed then use(number) elseif"),
    "leaves the chosen controller": (X, "if fixed or now < next_look then return end", "if now < next_look then return end"),
    "corner cut off": (X, "    k = (far + (1 - far) * k * near / far) / far\n", "    k = 1\n"),
    "up is down": (X, "at.ls_left, at.ls_right, at.ls_down, at.ls_up = -x, x, -y, y", "at.ls_left, at.ls_right, at.ls_down, at.ls_up = -x, x, y, -y"),
    "options ignored": (X, "local control = option(part, \"auto\")", "local control = \"auto\""),
    "none is the usual control": (X, "auto[part] = control == \"auto\"", "auto[part] = control == \"auto\" or control == \"none\""),
    "a depth without a key is kept quiet": (X, "        if not owner(control) then depths.other = math.max(depths.other, moved(control)) end\n", ""),
    "every depth is without a key": (X, "if not owner(control) then depths.other", "do depths.other"),
    "only the usual controls": (X, "        find_controls(fingers, now)\n", ""),
    "takes another key's control": (X, "local part = not known and began_with(control, lacks)", "local part = began_with(control, lacks)"),
    "takes one that hardly moves": (X, "if v <= 0.1 then", "if v <= 0 then"),
    "a slow press is an early one": (X, "elseif not began[control] or v > low[control] + 0.1 then", "elseif not began[control] then"),
    "only the first way down counts": (X, "low[control] = math.min(low[control], v)", "low[control] = math.max(low[control], v)"),
    "takes either of two": (X, "only = only == nil and control", "only = control"),
    "guesses between two controls": (X, "strange[part] = strange[part] == nil and control", "strange[part] = control"),
    "guesses between two keys": (X, "any = any == nil and part", "any = part"),
    "guesses between two at the same time": (X, "near = near == nil and part", "near = part"),
    "two keys are always a guess": (X, "return any or near", "return any"),
    "it is the newest key's": (X, "if since < pressed[part] + EARLY_MS then near", "if since > pressed[part] then near"),
    "a hidden key has no depth": (X, " and moved(OTHER_WAY[own]) == 0 then lacks", " then lacks"),
    "a guess is for good": (X, "if not (is_sure(alone) or is_sure(whose)) then", "if not whose then"),
    "a guess is as good as sure": (X, "if not (is_sure(alone) or is_sure(whose)) then", "if false then"),
    "what is sure is for good": (X, "if doubt[alone] >= DOUBT_MS then", "if false then"),
    "what is sure changes at once": (X, "SURE_MS, DOUBT_MS = 100, 300", "SURE_MS, DOUBT_MS = 100, 0"),
    "what is sure changes by a later movement": (X, "elseif began[only] < pressed[alone] + EARLY_MS then", "else"),
    "nothing is ever sure": (X, "SURE_MS, DOUBT_MS = 100, 300", "SURE_MS, DOUBT_MS = 1e9, 300"),
    "doubts add up for good": (X, "(sure[alone] or 0) + passed, {}", "(sure[alone] or 0) + passed, doubt"),
    "a resting finger gives its control away": (X, "local EARLY_MS = 250 ", "local EARLY_MS = 1e9 "),
    "so does a key on its way up": (X, "now - (seen[whose] or -1000) < UP_MS or", "fingers[whose] or"),
    "one control for two keys": (X, "    if other then map[other], sure[other] = nil, nil end\n", ""),
    "looks for a chosen control": (X, "elseif auto[alone] and moved(", "elseif moved("),
    "guesses a chosen control": (X, "if auto[part] and not is_sure(part)", "if not is_sure(part)"),
    "takes a chosen control away": (X, " and (auto[whose] or not whose)", ""),
    "guesses it away": (X, " or not auto[whose])", ")"),
    "two keys on a chosen control": (X, "if auto[part] and not owner(USUAL[part]) then", "if auto[part] then"),
    "new options need a restart": (X, "if map and all_options() ~= chosen then map = nil end", ""),
    "any mod's options undo it": (X, "if map and all_options() ~= chosen then", "if map then"),
    "looks for others every frame": (X, "next_look = now + 100", "next_look = 0"),
    "asks where none is every time": (X, "empty[i] = now + 3000", "empty[i] = now"),
    "one rim for all": (X, "    rims[i] = math.max(rims[i] or 1, out)\n    local k = 1 - (rims[i] - out) / 0.1", "    rims[1] = math.max(rims[1] or 1, out)\n    local k = 1 - (rims[1] - out) / 0.1"),
    "crashes without the library": (X, "if not lib then return false end", ""),
    "takes the name another mod needs": (X, "uint32_t hall_keys_get_state(uint32_t index, hall_keys_state* state) __asm__(\"XInputGetState\");",
                                         "uint32_t XInputGetState(uint32_t index, hall_keys_state* state);"),
    "a broken reader stops the mod": (C, "local ok, there = pcall(r.poll, depths, held, fingers)", "local ok, there = true, r.poll(depths, held, fingers)"),
    "a broken reader is asked again": (C, "if not readers[i].broken and ask(readers[i], held) then", "if ask(readers[i], held) then"),
    "never looks again": (C, "reader, next_search, keys = nil, now + SEARCH_MS, {}", "reader, next_search, keys = nil, now + 1e9, {}"),
    "looks for a keyboard every frame": (C, "        next_search = now + SEARCH_MS\n        for", "        for"),
    "wild values believed": (C, "depths[part] = d == d and max(0, min(1, d)) or 0", "depths[part] = d"),
    "old values stay": (C, "    for i = 1, #PARTS do depths[PARTS[i]] = 0 end\n    depths.other = 0\n", "    depths.other = 0\n"),
    "never at rest": (C, "        read(now)\n    end\n    if (s.show", "    end\n    if (s.show"),
    "read more than once a frame": (C, "    if read_at == frame and read_time == now then return end\n", ""),
    "the update takes the keys' turn": (C, "if read_at == frame and read_time == now then", "if read_time == now then"),
    "looks for keys before their letters come": (C, "fingers[part] = held and is_down(part) or nil", "fingers[part] = is_down(part) or nil"),
    "a long press is where it rests": (C, "    held = held or any\n", ""),
}


def slow(d):
    """The speed of a light press."""
    return WALK * (0.5 + 0.5 * (d - 0.1) / 0.45)


def low(d):
    """How high the eyes are with the crouch key this deep."""
    return STAND - (STAND - CROUCH) * (d - 0.1) / 0.75


VALUES = {"main/show": True, "main/keys": False}                # the values as a text where the game puts messages

KEYS = {"W": "forward", "S": "back", "A": "left", "D": "right", "Q": "lean_left", "E": "lean_right", "Ctrl": "crouch", "Space": "jump"}
CONTROLS = ("ls_up", "ls_down", "ls_left", "ls_right", "rs_up", "rs_down", "rs_left", "rs_right", "lt", "rt")


def controls(g):
    """key -> the control the mod takes it to be on."""
    found = g.lua.eval("""(function()
        local function inside(f, name)
            for i = 1, 250 do
                local n, v = debug.getupvalue(f, i)
                if n == name or not n then return v end
            end
        end
        return inside(inside(hall_keys_xinput_mcm.on_game_start, "reader").poll, "map") or {}
    end)()""")
    return {key: found[part] for key, part in KEYS.items()}


def every_control():
    """Each key's own control, as the keyboard's default settings and the options have them."""
    g = Game(options=VALUES, setup="W.where.Space = 'rs_up'")
    for i, key in enumerate(("W", "S", "A", "D", "Q", "E", "Ctrl", "Space")):
        g.key(key, 0.5).run(300)
        shown = [int(x) for x in re.findall(r"-?\d+", g.w.screen)][:8]
        check("%s on its own" % key, shown in ([50 if j == i else 0 for j in range(8)], [49 if j == i else 0 for j in range(8)]), g.w.screen)
        g.key(key, 0).run(300)


def other_controls():
    options = {"xinput/lean_left": "rt", "xinput/forward": "rs_down", "xinput/crouch": "none"}
    g = Game(options=options, pads=({},)).key("W", 1).run(100).do("W.pads[1] = { ry = -9830 }").run(500)
    near("forward on another stick", g.speed, slow(0.3))
    g = Game(options=options, pads=({},)).key("Q", 1).run(100).do("W.pads[1] = { rt = 140 }").run(300)
    check("leaning on another trigger", 20 < -g.tilt < 40, g.tilt)
    g = Game(options=options).key("Ctrl", 0.3).run(400)
    near("crouch left out: the game's own", g.eyes, CROUCH, 0.001)


LAYOUT = "W.where.Ctrl = 'rs_down' W.where.Space = 'rs_up' "       # in use on a Q6 HE: the right stick has four keys


def keys_on_other_controls():
    """Nothing is set in the options: the mod sees which control the crouch key moves."""
    g = Game(setup=LAYOUT).key("Ctrl", 0.3).run(400)
    near("the first press counts already", g.eyes, low(0.3), 0.006)
    check("in the log", "crouch is on rs_down" in g.log, g.log)
    near("deeper", g.key("Ctrl", 1).run(400).eyes, CROUCH, 0.001)
    near("a full lean at the same time", g.key("Q", 1).run(400).tilt, -45)
    near("and still crouched", g.eyes, CROUCH, 0.001)
    g.key("Q", 0).key("Ctrl", 0).run(300).key("W", 0.3).run(500)
    near("walking is as before", g.speed, slow(0.3))
    # the jump key moves the same stick the other way, and the deeper of the two hides the other
    g = Game(setup=LAYOUT).key("Space", 1).run(700).key("Ctrl", 0.3).run(300)
    near("jump key held, a crouch key that has never shown a depth: the game's crouch", g.eyes, CROUCH, 0.001)
    near("jump key up again", g.key("Space", 0).run(400).eyes, low(0.3), 0.006)
    g = Game(setup=LAYOUT).key("Ctrl", 1).run(300).key("Ctrl", 0).run(300)
    near("one that has: as if it were hardly pressed", g.key("Space", 1).run(700).key("Ctrl", 0.3).run(300).eyes, STAND, 0.001)
    near("jump key up again", g.key("Space", 0).run(400).eyes, low(0.3), 0.006)
    near("and hidden while it is down: it stays as it was", g.key("Space", 0.6).run(700).eyes, low(0.3), 0.006)


def a_first_press_beside_another_key():
    """The first press of a key is followed even if its depth comes a little after its letter, while others are down."""
    for lag in (0, 1, 3):
        for others in ("W", "WQ", "SE"):
            g = Game(setup=LAYOUT + "W.lag = %d" % lag)
            for key in others:
                g.key(key, 0.5)
            g.run(500).key("Ctrl", 0.3).run(400)
            near("%s held, %d frames late" % (others, lag), g.eyes, low(0.3), 0.006)
            near("and let go of", g.key("Ctrl", 0).run(500).eyes, STAND, 0.001)
    # a key without a depth: another controller isn't taken for the keyboard while one of its keys shows a depth
    g = Game(setup="W.where.Ctrl = nil", pads=("keyboard", {"lt": 255})).key("W", 0.3).run(500).key("Ctrl", 1).run(900)
    check("still the first controller", "the keyboard is" not in g.log, g.log)
    near("and W keeps its depth", g.key("Ctrl", 0).run(300).key("Ctrl", 1).run(300).key("Ctrl", 0).run(600).speed, slow(0.3))


def lean_on_the_triggers():
    """The left trigger is usually the crouch key's, but a lean key that is pressed alone there has it at once."""
    third = 45 * (0.15 + 0.85 * 0.2 / 0.75)
    g = Game(setup=LAYOUT + "W.where.Q = 'lt' W.where.E = 'rt'")
    near("the right one is free", g.key("E", 0.3).run(300).tilt, third)
    near("the left one is too", g.key("E", 0).run(300).key("Q", 0.3).run(300).tilt, -third)
    g.key("Q", 0).run(300).key("Ctrl", 1).run(300).key("Ctrl", 0).run(300)
    near("and still is after a crouch", g.key("Q", 0.3).run(300).tilt, -third)


def a_script_holds_a_key():
    """Head Look, for one, holds Q or E down by script. No finger is on the key then, so its control isn't the one that moves."""
    hold = "function on_game_start() RegisterScriptCallback('actor_on_update', function() if holds then level.hold_action(bind_to_dik(key_bindings.kL_LOOKOUT)) end end) end"
    for name in ("a_script", "script"):                         # it hears of an update before this mod, or after it
        g = Game(setup=LAYOUT, scripts={name: hold}).do(name + ".holds = true").run(300)
        near("leans", g.tilt, -45)
        near("the first press of another key", g.key("Ctrl", 0.3).run(400).eyes, low(0.3), 0.006)
        g.key("Ctrl", 0).run(300).do(name + ".holds = false").run(300)
        near("and the next", g.key("Ctrl", 0.3).run(400).eyes, low(0.3), 0.006)
        check("nothing was found for the key that no finger is on", "lean_left is on" not in g.log, g.log)


def a_guess_is_put_right():
    """With two keys down it can be a guess which one moves a control. The first press of one alone settles it."""
    # the jump key isn't on the controller, and the depth of the lean key comes long before its letter
    g = Game(setup="W.where.Space = nil W.where.E = 'rt'").key("W", 1).run(300).key("Space", 1).run(50).key("E", 0.45, 60, 0.5).run(200)
    check("it can be the jump key's", controls(g)["Space"] == "rt", controls(g))
    g.key("E", 1, 60, 0.5).run(300)
    check("and still can, with both down", controls(g)["Space"] == "rt", controls(g))
    g.key("E", 0).key("W", 0).key("Space", 0).run(400).key("E", 1, 60, 0.5).run(100)
    check("it is the lean key's", controls(g)["E"] == "rt" and controls(g)["Space"] is None, controls(g))
    near("which leans by it", g.key("E", 0.3, 60, 0.5).run(400).tilt, 45 * (0.15 + 0.85 * 0.2 / 0.75))
    # two keys without a depth, pressed at about the same time, and one control moves: whose it is shows when one comes up
    g = Game(setup="W.where.Space = nil W.where.Ctrl = 'rs_down'").key("Space", 1).run(50).key("Ctrl", 1).run(300)
    check("no guess", controls(g)["Ctrl"] == "lt" and controls(g)["Space"] is None, controls(g))
    check("the crouch key's", controls(g.key("Space", 0).run(300))["Ctrl"] == "rs_down", controls(g))
    # and pressed one after the other: it is the one's that was pressed when it began to move
    g = Game(setup="W.where.W = nil W.where.S = nil W.where.Ctrl = 'rs_down'").key("W", 1).run(300).key("S", 1).run(500).key("Ctrl", 0.6).run(300)
    check("the newest", controls(g)["Ctrl"] == "rs_down" and controls(g)["W"] == "ls_up" and controls(g)["S"] == "ls_down", controls(g))
    g = Game(setup="W.where.Ctrl = nil W.where.D = 'rt' W.lag = 3").key("D", 1).run(17).key("S", 0.5).run(200).key("Ctrl", 1).run(400)
    check("not the newest", controls(g)["D"] == "rt" and controls(g)["Ctrl"] == "lt", controls(g))
    # one lean key hides the other, which doesn't mean that this one has no depth
    g = Game(setup=LAYOUT).key("E", 0.6).run(200).key("Q", 0.3).run(200).key("Ctrl", 1).run(200)
    check("beside a hidden key", controls(g)["Ctrl"] == "rs_down" and controls(g)["Q"] == "rs_left", controls(g))
    # one that was just let go of is still on its way up
    g = Game(setup="W.where.Space = nil W.lag = 3").key("W", 1).run(300).key("Q", 1).run(150).key("Q", 0, 17).key("Space", 1, 17).run(40)
    check("a key on its way up", controls(g.run(200))["Q"] == "rs_left", controls(g))


def a_slow_first_press():
    """The letter can come long after the key began to move. What tells is that its control goes deeper just then."""
    for ms in (800, 4000):
        g = Game(setup=LAYOUT).key("Ctrl", 1, ms, 0.5).run(ms + 200)
        check("all the way in %d ms" % ms, controls(g)["Ctrl"] == "rs_down", controls(g))
    g = Game(setup=LAYOUT)
    for depth in (0.45, 0.2, 0.54):
        g.key("Ctrl", depth, 60, 0.5).run(600)
    check("halfway, up a little, and down again", controls(g)["Ctrl"] == "rs_down", controls(g))


def what_is_known_stays():
    """A key that isn't on the controller doesn't get the control of one that is, whatever the other fingers do."""
    def rests(g, depth=0.4):                                    # deep, but not far enough for its letter
        return g.key("W", depth, 60, 0.5, 0.45)

    for known in (True, False):
        g = Game(setup="W.where.Space = nil")
        if known:
            rests(g, 1).run(300)
        rests(g).run(600)
        for _ in range(5):
            g.key("Space", 1).run(300).key("Space", 0).run(100)
        check("beside a finger that rests on a key", controls(g)["W"] == "ls_up" and controls(g)["Space"] is None, controls(g))
    for others in ("", "D"):
        g = rests(Game(setup="W.where.Space = nil"), 1).run(400)
        rests(g, 0).run(400)
        for key in others:
            g.key(key, 1).run(400)
        rests(g.key("Space", 1)).run(200)
        check("both at once, %s held" % (others or "nothing"), controls(g)["W"] == "ls_up" and controls(g)["Space"] is None, controls(g))
    for _ in range(5):
        rests(g.key("D", 0).key("Space", 0), 0).run(400).key("W", 1, 60, 0.5).run(200).key("W", 0).run(400)
        rests(g.key("Space", 1)).run(150)
        check("again and again", controls(g)["W"] == "ls_up", controls(g))
    for others in ("", "D"):
        g = Game(setup="W.where.Space = nil", options={"xinput/forward": "ls_up"})
        for key in others:
            g.key(key, 1).run(400)
        rests(g.key("Space", 1)).run(600)
        check("nor one that the player has chosen, %s held" % (others or "nothing"), controls(g)["W"] == "ls_up" and controls(g)["Space"] is None, controls(g))
    # the other lean key goes deeper, but not far enough for its letter: all that moves is on the other side
    g = Game(setup=LAYOUT).key("E", 1).run(400).key("E", 0.3).run(400).key("Q", 0.4, 60, 0.5).run(600)
    check("a lean key that the other one hides", controls(g)["E"] == "rs_right" and controls(g)["Q"] == "rs_left", controls(g))


def new_settings_in_the_keyboard():
    """Its own program can put a key on another control while the game runs."""
    g = Game().key("Q", 1).run(400).key("Q", 0).run(400).do("W.where.Q = 'rt'").key("Q", 1).run(600)
    near("followed again", g.key("Q", 0.3).run(300).tilt, -45 * (0.15 + 0.85 * 0.2 / 0.75))
    g = Game()
    for swapped in (False, True):
        if swapped:
            g.do("W.where.Q, W.where.E = 'rs_right', 'rs_left'")
        for key in "QE":
            g.key(key, 1).run(600).key(key, 0).run(400)
    check("two change places", (controls(g)["Q"], controls(g)["E"]) == ("rs_right", "rs_left"), controls(g))


def any_keyboard():
    """Any layout, with nothing set in the options. Once each key was pressed alone the mod has them all, whatever was
    typed before that, and nothing that is typed later changes it."""
    for n in range(20):
        r = random.Random(n)
        where = dict(zip(KEYS, r.sample(CONTROLS, 8)))
        if n % 2:
            where[r.choice(list(KEYS))] = None                  # a key that isn't on the controller
        dt = r.choice([8, 17, 28])
        g = Game(setup="".join("W.where.%s = %s " % (k, "'%s'" % c if c else "nil") for k, c in where.items()) + "W.dt = %d W.lag = %d" % (dt, r.randint(0, 40 // dt)))

        def type_on():
            for key in r.sample(list(KEYS), r.choice([1, 1, 2, 3])):
                g.key(key, r.choice([0, 0.3, 0.6, 1]), r.choice([20, 40, 90]))
            g.run(r.choice([30, 60, 150, 400]))

        def wrong():
            return {key: c for key, c in controls(g).items() if where[key] and c != where[key]}

        for _ in range(25):
            type_on()
        for key in KEYS:
            g.key(key, 0)
        g.run(400)
        for key in r.sample(list(KEYS), 8):
            g.key(key, r.choice([0.4, 0.7, 1])).run(200).key(key, 0).run(350)
        check("keyboard %d: all known" % n, not wrong(), wrong(), where)
        for _ in range(15):
            type_on()
            check("keyboard %d: and they stay" % n, not wrong(), wrong(), where)


def controls_that_are_not_the_keys():
    """A key without depth doesn't take what belongs to another key, or what moves by itself."""
    g = Game(setup="W.where.W = nil").key("W", 1).run(400).key("D", 0.3).run(400)
    near("another key's control", g.speed, RUN)
    for pad in ({"rt": 255}, {"rt": 128}, {"ry": 16000}):
        g = Game(pads=(pad,)).key("W", 1).run(400)
        near("one that is never at rest", g.speed, RUN)
    g = Game(pads=({},)).key("W", 1).run(100).do("W.pads[1] = { rt = 100, ry = -20000 }").run(400)
    near("two at once", g.speed, RUN)
    g = Game(setup=LAYOUT, options={"xinput/crouch": "lt"}).key("Ctrl", 0.3).run(400)
    near("a chosen control stays", g.eyes, CROUCH, 0.001)
    g = Game(setup=LAYOUT, options={"xinput/crouch": "lt"}).key("W", 1).run(300).key("Ctrl", 0.3).run(400)
    near("beside another key too", g.eyes, CROUCH, 0.001)
    g = Game(setup="W.where.W = 'rs_left' W.where.Q = 'rs_up'", options={"xinput/forward": "rs_left"}).key("W", 1).run(300).key("Q", 0.3).run(300)
    near("nor has it two keys", g.tilt, -45 * (0.15 + 0.85 * 0.2 / 0.75), 0.06)
    # someone moves a gamepad while W is down and the keyboard is in a profile without depth
    g = Game(pads=({}, "keyboard"), setup="W.analog = false").key("W", 1).run(300).do("W.pads[1] = { ry = 20000 }").run(300)
    g.do("W.pads[1] = {} W.analog = true").key("W", 0).run(1500).key("W", 0.5).run(400).key("W", 0.3).run(500)
    near("the keyboard is found all the same", g.speed, slow(0.3))


def new_options():
    g = Game(pads=({"rt": 0},)).run(300).do("W.options['hall_keys/xinput/forward'] = 'rt' W.send('on_option_change')").key("W", 1).run(100)
    near("used at once", g.do("W.pads[1] = { rt = 77, ry = 20000 }").run(500).speed, slow(0.3))     # on its own the mod couldn't tell
    g = Game(setup=LAYOUT).key("Ctrl", 1).run(300).key("Ctrl", 0).run(300).do("W.send('on_option_change')").run(100)
    check("another mod's options: what was found stays", controls(g)["Ctrl"] == "rs_down", controls(g))


def second_controller():
    """A gamepad is plugged in as well, and Windows counts it first."""
    for pad in ({}, {"lx": 2500, "ly": 3000, "lt": 9}, {"lx": -4000, "ly": -9000}):
        g = Game(pads=(pad, "keyboard")).key("W", 1).run(300)
        near("a full press finds the keyboard", g.speed, RUN)
        check("in the log", "the keyboard is Xbox controller 2" in g.log, g.log)
        near("then a light one works", g.key("W", 0.3).run(500).speed, slow(0.3))
    for first, second in (("Q", "Ctrl"), ("Ctrl", "Q")):
        g = Game(pads=({}, "keyboard"), setup="W.where.%s = nil" % first).key(first, 1).run(300).key(second, 1).run(300)
        check("%s will do, beside a key without a depth" % second, "the keyboard is Xbox controller 2" in g.log, g.log)
    g = Game(pads=({}, {"ly": 5000}, "keyboard")).key("W", 1).run(300)
    check("a worn stick doesn't pass for the keyboard", "the keyboard is Xbox controller 3" in g.log, g.log)
    near("full speed", g.speed, RUN)


def worn_controller_alone():
    """A gamepad with a worn stick and a keyboard without depth: the game's own speed."""
    g = Game(pads=({"ly": 6000, "lx": 3000, "rx": 5000},)).key("W", 1).key("Q", 1).run(400)
    near("the game's own walk", g.speed, WALK)
    near("the game's own lean", g.tilt, -45)
    g = Game(pads=({},)).run(300).do("W.pads[1] = { rx = 2500 }").key("W", 1).run(400)
    near("one that trembles", g.speed, RUN)
    # where a control rests is learned while no key is down, not from a long press
    g = Game(setup="W.where.W = nil", pads=({"lx": 2000},)).run(3000).do("W.pads[1].ly = 9830").key("W", 1).run(60000)
    near("a worn one held for a minute", g.speed, slow(0.3), 0.03)


def chosen_controller():
    g = Game(pads=("keyboard", {}), options={"xinput/pad": 2}).key("W", 0.5).run(400)
    near("only that one counts", g.speed, RUN)
    g = Game(pads=({}, {}, "keyboard"), options={"xinput/pad": 3}).key("W", 0.3).run(400)
    near("found by its number", g.speed, slow(0.3))
    g = Game(pads=("keyboard",), options={"xinput/pad": 4}).key("W", 0.3).run(400)
    near("not there: the game's own speed", g.speed, RUN)


def unplugged():
    g = Game().key("W", 0.3).run(400).do("W.pads[1] = nil").run(400)
    near("the game's own speed", g.speed, RUN)
    g.do("W.pads[3] = 'keyboard'").run(2500)
    near("found again under another number", g.speed, slow(0.3))


def corners():
    """Two keys on one stick: what the circle takes is given back, and one key alone stays as it is."""
    g = Game(options={**VALUES, "main/full": 100})
    g.key("W", 1).key("D", 1).run(400)
    shown = [int(x) for x in re.findall(r"-?\d+", g.w.screen)][:4]
    check("both all the way", shown[0] >= 97 and shown[3] >= 97, g.w.screen)
    g.key("D", 0.3).run(400)
    shown = [int(x) for x in re.findall(r"-?\d+", g.w.screen)][:4]
    check("one light, one full", shown[0] >= 97 and 25 <= shown[3] <= 36, g.w.screen)
    # a gamepad whose stick goes further than a circle is not the measure for the keyboard
    g = Game(pads=({"lx": 32767, "ly": 32767}, "keyboard")).run(300).do("W.pads[1] = {}").run(300).key("W", 1).run(300).key("D", 1).run(500)
    near("beside a gamepad", g.speed, RUN)


def the_keys_turn():
    """In every frame the player's update comes first and then the keys, both at the same game time; or the other way around.
    A look from the update must not take the place of the one for the keys, or no key's control is ever found."""
    for shown in ({}, {"main/keys": False}, {"main/keys": False, "main/show": True}):
        for work, first in ((0, "false"), (0.2, "false"), (0.95, "false"), (0.2, "true")):
            g = Game(setup=LAYOUT + "W.work, W.keys_first = %s, %s" % (work, first), options={"main/jump_on": True, **shown}).key("Ctrl", 0.3).run(400)
            what = "%s, %s of the frame before the keys, keys first: %s" % (shown, work, first)
            near("the first press of the crouch key, " + what, g.eyes, low(0.3), 0.006)
            g.key("Ctrl", 0).run(400).key("Space", 1, 60, 0.5).run(400)
            near("and of the jump key, " + what, g.eyes, STAND - 0.25, 0.006)


def few_reads():
    """Reading takes time: once a frame for the keys and once for the picture, and hardly ever while there is neither."""
    g = Game()
    n, f = g.w.reads, len(g.w.trace)
    g.run(1000)
    check("with the keys on the screen", abs(len(g.w.trace) - f - (g.w.reads - n)) <= 5, g.w.reads - n)
    n, f = g.w.reads, len(g.w.trace)
    g.key("W", 1).key("Q", 1).run(1000)
    check("and pressed", g.w.reads - n <= 2 * (len(g.w.trace) - f), g.w.reads - n)
    g = Game(options={"main/keys": False})
    n = g.w.reads
    g.run(5000)
    check("at rest", 1 <= g.w.reads - n <= 10, g.w.reads - n)
    n, f = g.w.reads, len(g.w.trace)
    g.key("W", 1).key("D", 1).key("Ctrl", 1).key("Q", 1).run(1000)
    check("with four keys down", g.w.reads - n <= len(g.w.trace) - f + 5, g.w.reads - n)
    g = Game(pads=({},))
    n, f = g.w.reads, len(g.w.trace)
    g.key("W", 1).run(5000)
    check("looking for others, but hardly ever where none is: that takes long", g.w.reads - n <= 2 * (len(g.w.trace) - f) + 70, g.w.reads - n)
    g = Game(pads=())
    n = g.w.reads
    g.key("W", 1).run(10000)
    check("nothing connected", g.w.reads - n <= 40, g.w.reads - n)


def no_library():
    g = Game(setup="W.no_xinput = true", options=VALUES).key("W", 0.3).run(500)
    near("the game's own speed", g.speed, RUN)
    check("no error", "!" not in g.log, g.log)
    check("said on screen", g.w.screen == g.w.strings.st_hall_keys_none, g.w.screen)


def the_guides_example():
    """The reader in docs/ADD-A-KEYBOARD.md works as it stands."""
    guide = open(os.path.join(ROOT, "docs", "ADD-A-KEYBOARD.md"), encoding="utf-8").read()
    example = re.search(r"```lua\n(.*?)```", guide, re.S).group(1)
    setup = "polls = 0 function read_my_keyboard() polls = polls + 1 return there end there = { W = 0.3, S = 0, A = 0, D = 0, Q = 0, E = 0.3, Ctrl = 0.3, Space = 0.7 } "
    g = Game(pads=(), setup=setup, scripts={"hall_keys_example": example})
    check("found", "found my keyboard" in g.log, g.log)
    near("walks", g.key("W", 1).run(500).speed, slow(0.3))
    near("leans", g.key("E", 1).run(300).tilt, 45 * (0.15 + 0.85 * 0.2 / 0.75))
    near("crouches", g.key("Ctrl", 1).run(300).eyes, low(0.3), 0.006)
    g = Game(pads=(), setup=setup, scripts={"hall_keys_example": example}, options={"main/jump_on": True}).key("Space", 1).run(300)
    near("winds up", g.eyes, STAND - 0.25 * 0.6 / 0.75, 0.006)
    g = Game(pads=("keyboard",), setup=setup + "there = nil", scripts={"hall_keys_example": example}).key("W", 0.3).run(500)
    near("not there: the next reader", g.speed, slow(0.3))
    check("asked before the one for controllers", "found an Xbox controller" in g.log and g.lua.globals().polls >= 1, g.log)


def a_depth_without_a_key():
    """What moves while nobody can tell whose it is: the picture says no key lacks its depth then."""
    listen = "function on_game_start() local draw = hall_keys_display.draw hall_keys_display.draw = function(depths, ...) other = depths.other return draw(depths, ...) end end"
    g = Game(setup="W.where.W = 'rt' W.where.Ctrl = 'rs_down'", scripts={"listener": listen}).key("W", 0.6).key("Ctrl", 0.6).run(400)
    near("two keys at once, on controls that nobody has", g.lua.eval("listener.other"), 0.6)
    check("known after one alone", g.key("Ctrl", 0).run(500).lua.eval("listener.other") == 0 and controls(g)["W"] == "rt", controls(g))
    check("none at rest", g.key("W", 0).run(500).lua.eval("listener.other") == 0)


def bad_readers():
    def reader(body):
        return "local r = { name = 'bad' } function r.poll(depths, held) %s end function on_game_start() hall_keys.add_reader(r) end" % body
    broken = {"hall_keys_bad": reader("_G.calls = (_G.calls or 0) + 1 error('oops')")}
    g = Game(scripts=broken).key("W", 0.3).run(1000)
    near("an error leaves it out", g.speed, slow(0.3))
    g = Game(scripts=broken, pads=()).key("W", 0.3).run(7000)
    check("one line in the log", g.log.count("bad failed and is not used any more") == 1, g.log)
    check("not asked again", g.lua.globals().calls == 1, g.lua.globals().calls)
    parts = ("forward", "back", "left", "right", "lean_left", "lean_right", "crouch", "jump")
    for value in ("7", "-3", "0/0", "'much'", "true", "nil"):
        same = {"hall_keys_bad": reader(" ".join("depths.%s = %s" % (part, value) for part in parts) + " return true")}
        for key, what, own in (("W", "speed", RUN), ("D", "speed", RUN), ("Q", "tilt", -45), ("E", "tilt", 45), ("Ctrl", "eyes", CROUCH)):
            g = Game(pads=(), scripts=same).key(key, 1).run(400)
            near("%s with a depth of %s" % (key, value), getattr(g, what), own)
            check("no key on the screen is more than full", all(0 < p["h"] <= 54.01 for p in g.screen()), [p for p in g.screen() if not 0 < p["h"] <= 54.01])
            check("no error", "!" not in g.log, g.log)
    g = Game(pads=(), scripts={"hall_keys_bad": reader("depths.forward = '0.3' return true")}).key("W", 1).run(500)
    near("a number in quotes", g.speed, slow(0.3))
    # it reports a depth once and then leaves it out
    g = Game(pads=(), scripts={"hall_keys_bad": reader("if not done then depths.forward = 0.3 done = held end return true")}).key("W", 1).run(800)
    near("left out means not pressed deep", g.speed, WALK * 0.5)
    near("left out for a whole press means not known", g.key("W", 0).run(300).key("W", 1).run(1000).speed, RUN)


def the_real_library():
    """Windows' own XInput, called the way the game will: no error, beside a mod that declares it its own way."""
    if os.name != "nt":
        return
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
        require("ffi").cdef("typedef struct { int other; } OTHER_STATE; unsigned long XInputGetState(unsigned long i, OTHER_STATE* s);")
        hall_keys = { add_reader = function(r) reader = r end }
        function RegisterScriptCallback() end
        function time_global() return 1000 end
        function printf() end""")
    lua.execute(source(X))
    ok = lua.eval("""(function()
        on_game_start()
        local depths = {}
        for _, held in ipairs({ false, "forward", "crouch" }) do
            local fine, there = pcall(reader.poll, depths, held or nil, held and { [held] = true } or {})
            if not fine then return tostring(there) end
            if there then
                for k, v in pairs(depths) do if not (v >= -1 and v <= 1.01) then return k .. " " .. v end end
            end
        end
        local declared, err = pcall(function() return require("ffi").load("xinput1_4").hall_keys_get_state end)
        return declared and "fine" or err
    end)()""")
    check("reads without an error", ok == "fine", ok)


TESTS = [a_slow_first_press, a_depth_without_a_key, every_control, other_controls, keys_on_other_controls, a_first_press_beside_another_key, lean_on_the_triggers, a_script_holds_a_key, a_guess_is_put_right,
         what_is_known_stays, new_settings_in_the_keyboard, any_keyboard, controls_that_are_not_the_keys, new_options, second_controller, worn_controller_alone, chosen_controller, unplugged, corners,
         the_keys_turn, few_reads, no_library, the_guides_example, bad_readers, the_real_library]

if __name__ == "__main__":
    run(TESTS, MUTANTS)
