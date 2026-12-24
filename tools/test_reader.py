"""Finding the keyboard and reading it: the reader for Xbox controllers, and what the mod promises other readers."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pretend_game import CORE, CROUCH, L, READER, ROOT, RUN, SCRIPTS, STAND, WALK, Game, check, near, run, source  # noqa: E402

C, X = SCRIPTS[CORE], SCRIPTS[READER]
MUTANTS = {
    "only the first controller": (X, "for i = 0, 3 do", "for i = 0, 0 do"),
    "stays with a resting controller": (X, "if control and find(", "if false and find("),
    "a wrong find stays": (X, "local control = auto[part] and USUAL[part] or map[part]", "local control = map[part]"),
    "a worn stick counts": (X, "return v > (still and 0 or math.min(0.3, rest[control] or 0) + 0.03) and v or 0", "return v"),
    "only the first key is looked for": (C, "        if is_down(PARTS[i]) and last[PARTS[i]] == 0 then held = PARTS[i] end\n", ""),
    "a key without a depth changes the keyboard": (X, "        if moved(c) > 0 then return end\n", ""),
    "a hidden key is up": (X, "d > 0 and d or -moved(OTHER_WAY[c])", "d"),
    "no jump key": (X, "\"crouch\", \"jump\" }\n-- the control", "\"crouch\" }\n-- the control"),
    "a worn stick is the keyboard": (X, "(at[control] or 0) > 0.3 end", "(at[control] or 0) > 0 end"),
    "chosen controller ignored": (X, "fixed = number > 0", "fixed = false"),
    "chosen controller off by one": (X, "if fixed then use(number - 1) end", "if fixed then use(number) end"),
    "leaves the chosen controller": (X, "if moved(map[held]) == 0 and not fixed and", "if moved(map[held]) == 0 and"),
    "corner cut off": (X, "    k = (far + (1 - far) * k * near / far) / far\n", "    k = 1\n"),
    "up is down": (X, "at.ls_left, at.ls_right, at.ls_down, at.ls_up = -x, x, -y, y", "at.ls_left, at.ls_right, at.ls_down, at.ls_up = -x, x, y, -y"),
    "options ignored": (X, "local control = option(part, \"auto\")", "local control = \"auto\""),
    "none is the usual control": (X, "auto[part] = control == \"auto\"", "auto[part] = control == \"auto\" or control == \"none\""),
    "only the usual controls": (X, "        if auto[held] then find_control(held) end\n", ""),
    "takes another key's control": (X, "+ 0.1 and not taken(control) then", "+ 0.1 then"),
    "takes one that is never at rest": (X, "if v > (rest[control] or 0) + 0.1 and", "if v > 0.1 and"),
    "takes either of two": (X, "            if found then return end\n", ""),
    "looks for a chosen control": (X, "if auto[held] then find_control", "if true then find_control"),
    "two keys on a chosen control": (X, "if auto[part] and not taken(USUAL[part]) then", "if auto[part] then"),
    "new options need a restart": (X, "RegisterScriptCallback(\"on_option_change\", function() map = nil end)", ""),
    "looks for others every frame": (X, "next_look = time_global() + 100", "next_look = 0"),
    "crashes without the library": (X, "if not lib then return false end", ""),
    "takes the name another mod needs": (X, "uint32_t hall_keys_get_state(uint32_t index, hall_keys_state* state) __asm__(\"XInputGetState\");",
                                         "uint32_t XInputGetState(uint32_t index, hall_keys_state* state);"),
    "a broken reader stops the mod": (C, "local ok, there = pcall(r.poll, depths, held)", "local ok, there = true, r.poll(depths, held)"),
    "a broken reader is asked again": (C, "if not readers[i].broken and ask(readers[i], held) then", "if ask(readers[i], held) then"),
    "never looks again": (C, "reader, next_search, keys = nil, now + SEARCH_MS, {}", "reader, next_search, keys = nil, now + 1e9, {}"),
    "looks for a keyboard every frame": (C, "        next_search = now + SEARCH_MS\n        for", "        for"),
    "wild values believed": (C, "depths[part] = d == d and max(0, min(1, d)) or 0", "depths[part] = d"),
    "old values stay": (C, "    for i = 1, #PARTS do depths[PARTS[i]] = 0 end\n    local ok", "    local ok"),
    "never at rest": (C, "        read(now)\n    end\n    if (s.show", "    end\n    if (s.show"),
    "read more than once a frame": (C, "if read_at == frame then return end", ""),
}


def slow(d):
    """The speed of a light press."""
    return WALK * (0.5 + 0.5 * (d - 0.1) / 0.45)


def low(d):
    """How high the eyes are with the crouch key this deep."""
    return STAND - (STAND - CROUCH) * (d - 0.1) / 0.75


VALUES = {"main/show": True, "main/keys": False}                # the values as a text where the game puts messages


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
    """The left trigger is the crouch key's until that is seen on another control."""
    third = 45 * (0.15 + 0.85 * 0.2 / 0.75)
    g = Game(setup=LAYOUT + "W.where.Q = 'lt' W.where.E = 'rt'")
    near("the right one is free", g.key("E", 0.3).run(300).tilt, third)
    near("the left one isn't yet", g.key("E", 0).run(300).key("Q", 0.3).run(300).tilt, -45)
    g.key("Q", 0).run(300).key("Ctrl", 1).run(300).key("Ctrl", 0).run(300)
    near("and is after a crouch", g.key("Q", 0.3).run(300).tilt, -third)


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
    g = Game(setup="W.where.W = 'rs_left' W.where.Q = 'rs_up'", options={"xinput/forward": "rs_left"}).key("W", 1).run(300).key("Q", 0.3).run(300)
    near("nor has it two keys", g.tilt, -45 * (0.15 + 0.85 * 0.2 / 0.75), 0.06)
    # someone moves a gamepad while W is down and the keyboard is in a profile without depth
    g = Game(pads=({}, "keyboard"), setup="W.analog = false").key("W", 1).run(300).do("W.pads[1] = { ry = 20000 }").run(300)
    g.do("W.pads[1] = {} W.analog = true").key("W", 0).run(1500).key("W", 0.5).run(400).key("W", 0.3).run(500)
    near("the keyboard is found all the same", g.speed, slow(0.3))


def new_options():
    g = Game(pads=({"rt": 0},)).run(300).do("W.options['hall_keys/xinput/forward'] = 'rt' W.send('on_option_change')").key("W", 1).run(100)
    near("used at once", g.do("W.pads[1] = { rt = 77, ry = 20000 }").run(500).speed, slow(0.3))     # on its own the mod couldn't tell


def second_controller():
    """A gamepad is plugged in as well, and Windows counts it first."""
    for pad in ({}, {"lx": 2500, "ly": 3000, "lt": 9}, {"lx": -4000, "ly": -9000}):
        g = Game(pads=(pad, "keyboard")).key("W", 1).run(300)
        near("a full press finds the keyboard", g.speed, RUN)
        check("in the log", "the keyboard is Xbox controller 2" in g.log, g.log)
        near("then a light one works", g.key("W", 0.3).run(500).speed, slow(0.3))
    g = Game(pads=({}, {"ly": 5000}, "keyboard")).key("W", 1).run(300)
    check("a worn stick doesn't pass for the keyboard", "the keyboard is Xbox controller 3" in g.log, g.log)
    near("full speed", g.speed, RUN)


def worn_controller_alone():
    """A gamepad with a worn stick and a keyboard without depth: the game's own speed."""
    g = Game(pads=({"ly": 6000, "lx": 3000, "rx": 5000},)).key("W", 1).key("Q", 1).run(400)
    near("the game's own walk", g.speed, WALK)
    near("the game's own lean", g.tilt, -45)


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


def few_reads():
    """Reading takes time: once a frame at most, and hardly ever while no key is down and none is on the screen."""
    g = Game()
    n, f = g.w.reads, len(g.w.trace)
    g.run(1000).key("W", 1).key("Q", 1).run(1000)
    check("with the keys on the screen", 0 <= len(g.w.trace) - f - (g.w.reads - n) <= 5, g.w.reads - n)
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
    check("looking at the others ten times a second", g.w.reads - n <= (len(g.w.trace) - f) + 300, g.w.reads - n)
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
            local fine, there = pcall(reader.poll, depths, held or nil)
            if not fine then return tostring(there) end
            if there then
                for k, v in pairs(depths) do if not (v >= -1 and v <= 1.01) then return k .. " " .. v end end
            end
        end
        local declared, err = pcall(function() return require("ffi").load("xinput1_4").hall_keys_get_state end)
        return declared and "fine" or err
    end)()""")
    check("reads without an error", ok == "fine", ok)


TESTS = [every_control, other_controls, keys_on_other_controls, a_first_press_beside_another_key, lean_on_the_triggers, controls_that_are_not_the_keys, new_options, second_controller, worn_controller_alone, chosen_controller, unplugged, corners,
         few_reads, no_library, the_guides_example, bad_readers, the_real_library]

if __name__ == "__main__":
    run(TESTS, MUTANTS)
