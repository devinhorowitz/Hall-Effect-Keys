"""The keys on screen: what is drawn, where, and that it is gone in time."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draw_keys  # noqa: E402
from pretend_game import CORE, DISPLAY, GAMEDATA, PICTURES, SCRIPTS, WALK, Game, check, near, run, strings  # noqa: E402

F, V = SCRIPTS[CORE], SCRIPTS[DISPLAY]
NAMES = ["Q", "W", "E", "A", "S", "D", "Ctrl"]
BRIGHT, FILL = "255,255,255,255", "235,255,170,30"


def game(options=(), setup="", **more):
    return Game(options=dict(options), setup="W.where.Space = 'rs_up' W.where.Ctrl = 'rs_down' " + setup, **more)


def keys(g):
    """name -> its key: where it is, how far it is filled (0 to 1), its marks, and whether its edge is lit."""
    seen, out = g.screen(), {}
    backs = [p for p in seen if p.get("texture", "").endswith(("key", "wide"))]
    for b in backs:
        def inside(p):
            return p["x"] >= b["x"] - 0.01 and p["y"] >= b["y"] - 0.01 and p["x"] + p["w"] <= b["x"] + b["w"] + 0.01 and p["y"] + p["h"] <= b["y"] + b["h"] + 0.01

        white = [p for p in seen if p.get("texture", "").endswith("white") and inside(p)]
        fill, marks = [p for p in white if p["color"] == FILL], [p for p in white if p["color"] != FILL]
        check("the marks are in front of the fill", all(seen.index(b) < seen.index(m) and not (fill and seen.index(m) < seen.index(fill[0])) for m in marks))
        check("at both sides", sorted(round(m["x"] - b["x"], 3) for m in marks[::2]) == sorted(round(b["x"] + b["w"] - m["x"] - m["w"], 3) for m in marks[1::2]))
        edge, = [p for p in seen if p.get("texture", "").endswith("_edge") and inside(p)]
        shadow, name = [p for p in seen if p.get("text") and abs(p["x"] - b["x"]) < 1.01 and abs(p["y"] - b["y"]) < 1.01]
        check("the name and its shadow", name["text"] == shadow["text"] and name["color"] == BRIGHT and shadow["color"].endswith(",0,0,0"))
        check("in front of its key", seen.index(b) < seen.index(edge) < seen.index(shadow) < seen.index(name))
        if fill:
            check("the fill is behind the name and stands on the bottom", seen.index(b) < seen.index(fill[0]) < seen.index(edge))
            near("the bottom", b["y"] + b["h"] - fill[0]["y"] - fill[0]["h"], b["h"] * 0.08, 0.02)
        out[name["text"]] = dict(b, at=fill[0]["h"] / (b["h"] * 0.84) if fill else 0, lit=edge["color"] == BRIGHT, line=name["line"], count=len(fill),
                                 marks=[round(1 - ((m["y"] - b["y"]) / b["h"] - 0.08) / 0.84, 2) for m in marks[::2]])
    return out


def above(g):
    """The line of text above the keys (or below them), with its shadow left out."""
    got = [p for p in g.screen() if p.get("text") and p["h"] == 24]
    check("a line and its shadow, or nothing", len(got) in (0, 2) and len({p["text"] for p in got}) < 2, got)
    return got[1]["text"] if got else ""


def speed(g):
    return [p["text"] for p in g.screen() if p.get("text", "").endswith("m/s")][-1]


def there_at_once():
    """Whoever installs the mod sees the keys without setting anything, and one switch takes them away."""
    g = Game().key("W", 0.5).run(500)
    near("filled", keys(g)["W"]["at"], 0.5, 0.011)
    check("and nothing to complain about", above(g) == "", above(g))
    near("without MCM too", keys(Game(setup="ui_mcm = nil").key("W", 0.5).run(500))["W"]["at"], 0.5, 0.011)
    g = Game(options={"main/keys": False}).key("W", 0.5).run(500)
    check("switched off, nothing is drawn", len(g.w.windows) == 0 and not g.screen())


def follows_the_keys():
    g = game()
    check("all of them", list(keys(g)) == NAMES, list(keys(g)))
    check("at rest", all(k["at"] == 0 and not k["lit"] and not k["count"] for k in keys(g).values()))
    for name, others in (("W", "D"), ("S", "A"), ("Q", "W"), ("E", "S"), ("Ctrl", "W")):
        for d in (0.15, 0.4, 0.75, 1, 0.3):
            k = keys(g.key(name, d).key(others, 0.5).run(200))
            near("%s at %s" % (name, d), k[name]["at"], d, 0.011)
            near("%s beside it" % others, k[others]["at"], 0.5, 0.011)
            check("both are lit, and no other", {n for n in k if k[n]["lit"]} == {name, others})
        k = keys(g.key(name, 0).key(others, 0).run(200))
        check("%s let go of" % name, all(v["at"] == 0 and not v["lit"] for v in k.values()))


def in_the_same_frame():
    g = game().key("W", 1, 200)
    for _ in range(12):
        g.w.frame()
        near("not a frame late", keys(g)["W"]["at"], int(g.w["keys"].W.at * 40 + 0.001) / 40, 0.011)


def depth_and_letter():
    """They are two things, and both show: a finger that rests on a key, and a letter without a depth."""
    k = keys(game().key("W", 0.1, 60, 0.2).run(300))["W"]
    check("resting", 0.05 < k["at"] < 0.12 and not k["lit"], k)
    k = keys(game(setup="W.analog = false").key("W", 1).run(300))["W"]
    check("no depth", k["at"] == 0 and k["lit"], k)
    k = keys(game().key("W", 0.6).run(300).do("W.input_off = true").run(200))["W"]
    check("the game doesn't take keys just now", k["at"] > 0.5 and not k["lit"], k)


def marks():
    """Where the settings change something: a full press, and in the directions where running begins."""
    def at(g):
        return {name: k["marks"] for name, k in keys(g).items()}

    walk = {name: [0.85, 0.55] for name in "WASD"}
    check("as set at first", at(game({"main/jump_on": True})) == {**walk, "Q": [0.85], "E": [0.85], "Ctrl": [0.85], "Space": [0.85]}, at(game()))
    g = game({"main/full": 70, "main/walk_until": 40, "main/lean_on": False})
    check("as set by the player", at(g) == {**{name: [0.7, 0.4] for name in "WASD"}, "Q": [], "E": [], "Ctrl": [0.7]}, at(g))
    g = game({"main/walk_on": False, "main/crouch_on": False})
    check("none where the game's own way is used", at(g) == {**{name: [] for name in ("W", "A", "S", "D", "Ctrl")}, "Q": [0.85], "E": [0.85]}, at(g))
    # and they are true: just below the lower one the player walks, just above it they run
    g = game().key("W", 0.525).run(600)
    check("walks", g.speed <= WALK * 1.001 and keys(g)["W"]["at"] < 0.55, g.speed)
    check("runs", g.key("W", 0.575).run(600).speed > WALK * 1.2 and keys(g)["W"]["at"] > 0.55, g.speed)


def what_a_keyboard_leaves_out():
    """It has to send both, the letter and the depth. If a key sends only one, that is written above the keys."""
    no_depth, no_letter, nobody = (strings()["st_hall_keys_" + t] for t in ("no_depth", "no_letter", "none"))
    check("no keyboard", above(game(pads=())) == nobody, above(game(pads=())))
    g = game(pads=()).do("W.pads[1] = 'keyboard'").run(3000)
    check("found later", above(g) == "", above(g))

    g = game(setup="W.analog = false").key("W", 1).run(400)
    check("not at once: depth and letter may miss each other", above(g) == "", above(g))
    check("only the letter", above(g.run(400)) == no_depth % "W", above(g))
    check("still to be read after it", above(g.key("W", 0).run(2000)) == no_depth % "W", above(g))
    check("then it is gone", above(g.run(1500)) == "", above(g))
    g = game(setup="W.where.Ctrl = nil").key("Ctrl", 1).run(900)
    check("one key alone", above(g) == no_depth % "Ctrl", above(g))
    g = game().key("W", 1).run(300).key("W", 0).run(300).do("W.analog = false").key("W", 1).run(900)
    check("a key that had one: the keyboard is in another profile", above(g) == no_depth % "W", above(g))
    g = game(setup="W.where.Ctrl = nil").key("W", 0.5).run(300).key("Ctrl", 1).run(900)
    check("beside a key with a depth it may be hidden, so nothing is said", above(g) == "", above(g))
    g = game({"main/jump_on": True}).key("Space", 1, 60, 0.5, 0.47).key("Ctrl", 0.5).run(900)
    check("hidden by the jump key", above(g) == "", above(g))
    g = game().key("W", 0.3).run(300).key("W", 0.02, 60, 0.12, 0.01).run(2000)
    check("a finger that rests on a key", keys(g)["W"]["lit"] and keys(g)["W"]["at"] == 0 and above(g) == "", above(g))
    g = game(setup="W.bind.kFWD = { 17, 200 }").key("Up", 1).run(900)
    check("another key for the same thing isn't the one on the screen", above(g) == "", above(g))

    def silent(g, key, depth):                                  # its letter never comes
        return g.key(key, depth, 60, 9, 9)

    g = silent(game(), "W", 1).run(400)
    check("not at once either", above(g) == "", above(g))
    check("only the depth", above(g.run(400)) == no_letter % "W", above(g))
    check("not for a light press, whose letter may come later", above(silent(game(), "W", 0.6).run(1500)) == "")
    g = game().key("W", 1).run(300).do("W.input_off = true").run(1500)
    check("the game doesn't take letters just now, but they come", above(g) == "", above(g))
    g = silent(game(setup="key_state = nil"), "W", 1).run(900)
    check("a game that can't tell", above(g) == no_letter % "W", above(g))
    g = game(setup="W.analog = false").key("W", 1).run(900).do("W.send('on_option_change')").run(50)
    check("a new start with new options", above(g) == "", above(g))


def controls_still_to_be_found():
    """Until the mod knows which key is on which control, it can't say which of them lacks something."""
    # two at once, on controls that nobody has yet: the depths are there, just not whose they are
    g = game(setup="W.where.W = 'rt' W.where.Ctrl = 'rs_down'").key("W", 1).key("Ctrl", 1).run(1500)
    check("they have a depth", above(g) == "", above(g))
    # on the control that is usually another key's
    g = game(setup="W.where.Q, W.where.D, W.where.Space = 'rs_up', 'rs_left', 'rs_down'").key("W", 1).key("Space", 0.3).run(300)
    g.key("D", 1).key("Q", 1).run(300).key("Q", 0).run(1500)
    check("it isn't the other key's letter that is missing", above(g) == "", above(g))
    g = game({"main/jump_on": False}, "W.where.Q = nil W.where.Space = 'rs_left' W.where.W = nil").key("W", 1).key("Space", 1).run(1500)
    check("the jump key's, which isn't on the screen", above(g) == "", above(g))
    # nor while the game takes no letters: the keyboard still sends them, for a key that is on another's usual control
    for key, options in (("W", {}), ("Space", {"main/jump_on": True}), ("Space", {"main/jump_on": False})):
        g = game(options, "W.where.S = 'rt' W.where.%s = 'ls_down' W.input_off = true" % key).key(key, 1).run(1500)
        check("%s, in a scene, %s" % (key, options), above(g) == "", above(g))
    g = game({"main/jump_on": False}, "W.where.Space = 'rs_up' W.where.W = nil").key("Space", 1).run(300).key("W", 1).run(1500)
    check("the jump key may hide it", above(g) == "", above(g))
    check("until it is up", above(g.key("Space", 0).run(1500)) == strings()["st_hall_keys_no_depth"] % "W", above(g))


def the_values_too():
    """With the values on, they have the line above the keys; without the keys they are where the game puts messages."""
    g = game({"main/show": True}).key("W", 0.3).run(800)
    check("above the keys", above(g).startswith("move 30 0 0 0 "), above(g))
    check("not over them as well", g.w.screen is None, g.w.screen)
    check("a hint comes first", above(game({"main/show": True}, "W.analog = false").key("W", 1).run(900)) == strings()["st_hall_keys_no_depth"] % "W")
    g = game({"main/show": True, "main/keys": False}).key("W", 0.3).run(800)
    check("without the keys", g.w.screen.startswith("move 30 0 0 0 "), g.w.screen)
    check("only if asked for", above(game().key("W", 0.3).run(800)) == "")


def the_jump_key():
    g = game({"main/jump_on": True})
    check("with the wind-up jump there is one more", list(keys(g)) == NAMES + ["Space"], list(keys(g)))
    k = keys(g.key("Space", 0.8, 60, 0.5, 0.47).run(300))["Space"]
    check("follows too", abs(k["at"] - 0.8) < 0.011 and k["lit"], k)


def the_real_speed():
    g = game()
    check("standing", speed(g) == "0.0 m/s", speed(g))
    for d, aside in ((0.3, 0), (1, 0), (1, 1)):                 # ahead, and across
        g.key("W", d).key("D", aside).run(900)
        check("at %s, %s" % (d, aside), speed(g) == "%.1f m/s" % g.w.drift, speed(g), g.w.drift)
    check("standing again", speed(g.key("W", 0).key("D", 0).run(900)) == "0.0 m/s", speed(g))


def on_every_screen():
    """Whole, square, side by side and nowhere over each other, for any size, place and screen."""
    dice = random.Random(1)
    for i, (w, h) in enumerate([(2560, 1440), (1920, 1080), (1920, 1200), (1024, 768), (3440, 1440), (5120, 1440), (3840, 2160), (1280, 720)] * 3):
        jump = i % 2 == 0
        o = {"main/keys_size": dice.choice([50, 100, 200, dice.randint(50, 200)]), "main/keys_x": dice.choice([0, 100, 50, dice.randint(0, 100)]),
             "main/keys_y": dice.choice([0, 100, 97, dice.randint(0, 100)]), "main/jump_on": jump}
        g = game(o, "W.width, W.height = %d, %d" % (w, h))
        what = "%s on %dx%d" % (o, w, h)
        k = keys(g)
        for p in g.screen():
            slack = 1.01 if "text" in p else 0.01               # a shadow is one unit further down
            check(what + ": on the screen", p["x"] >= -0.01 and p["y"] >= -0.01 and p["x"] + p["w"] <= 1024 + slack and p["y"] + p["h"] <= 768 + slack, p)
        side = 54 * o["main/keys_size"] / 100 * h / 768
        for name, b in k.items():
            near(what + ": height", b["h"] * h / 768, side)
            near(what + ": width", b["w"] * w / 1024, side * (1.55 if name in ("Ctrl", "Space") else 1))
            check(what + ": the name fits", b["line"] <= b["h"] and len(name) * (8.3 if b["line"] < 20 else 14) * h * 1024 / w / 768 <= b["w"], name, b)
        all_keys = list(k.values())
        for n, a in enumerate(all_keys):
            for b in all_keys[n + 1:]:
                check(what + ": apart", a["x"] + a["w"] < b["x"] or b["x"] + b["w"] < a["x"] or a["y"] + a["h"] < b["y"] or b["y"] + b["h"] < a["y"])
        check(what + ": as on the keyboard", k["Q"]["x"] < k["W"]["x"] < k["E"]["x"] and k["A"]["x"] < k["S"]["x"] < k["D"]["x"] and k["Q"]["y"] < k["A"]["y"] < k["Ctrl"]["y"])
        text = [p for p in g.screen() if p.get("text", "").endswith("m/s")][-1]
        g.do("W.pads = {}").run(100)
        check(what + ": the line of text", above(g))
        line = [p for p in g.screen() if p.get("text") == above(g)][-1]
        for p in g.screen():
            check(what + ": with a line of text, on the screen", p["x"] >= -0.01 and p["y"] >= -0.01 and p["x"] + p["w"] <= 1025.01 and p["y"] + p["h"] <= 769.01, p)
        for name, b in k.items():
            check(what + ": the speed is beside them", text["x"] >= b["x"] + b["w"] or text["y"] >= b["y"] + b["h"], name)
            check(what + ": the line is above them or below", line["y"] + line["h"] <= b["y"] + 0.01 or line["y"] >= b["y"] + b["h"] - 0.01, name)
        check(what + ": and not over the speed", line["y"] + line["h"] <= text["y"] + 0.01 or line["y"] >= text["y"] + text["h"] - 0.01)


def what_the_keys_are_called():
    """The player's own keys, with the names the game has for them."""
    k = keys(game(setup="W.bind.kFWD = { 200, 0 } W.names[200] = 'Up' W.names[29] = 'Left Ctrl'"))
    check("other keys", "Up" in k and "W" not in k and "Left Ctrl" in k, list(k))
    k = keys(game({"main/keys_size": 50}, "W.names[29] = 'Left Ctrl' W.names[17] = 'Mouse 4'"))
    check("no room for all of it", "Ctrl" in k and "4" in k, list(k))
    check("a game that can't tell", list(keys(game(setup="dik_to_keyname = nil"))) == NAMES)
    check("a key without a name", list(keys(game(setup="W.names = { [16] = '' }"))) == NAMES)
    check("no key at all", list(keys(game(setup="W.bind.kL_LOOKOUT = { 0, 0 }"))) == NAMES)


def not_in_front_of_menus():
    g = game().key("W", 0.5).run(300)
    check("hidden", not g.do("W.menu = true").run(100).screen())
    check("back", keys(g.do("W.menu = false").run(100))["W"]["at"] > 0.4)
    check("still one window", len(g.w.windows) == 1)


def gone_in_time():
    """A window that is still there when another level loads would crash the game."""
    for what, code in (("leaving", "W.send('actor_on_net_destroy')"), ("death", "W.die()"), ("switched off", "W.options['hall_keys/main/keys'] = false W.send('on_option_change')")):
        g = game().key("W", 0.5).run(300)
        check("there", len(g.w.windows) == 1)
        check(what, len(g.do(code).w.windows) == 0)
        g.w.frame()
        check(what + ": stays away", len(g.w.windows) == 0)
    # after an error too, wherever it comes from
    g = game().key("W", 0.5).run(300)
    g.do("db.actor.set_actor_walk_accel = function() error('gone') end").run(100)
    check("switched off after an error", "switched off" in g.log and len(g.w.windows) == 0)
    g = game().do("W.die() W.dead = false").run(100)
    check("saved from death by another mod: there again", len(g.w.windows) == 1 and g.screen())
    g = game(scripts={"hall_keys_mcm": "", "hall_keys": "function on_game_start() end"})
    check("alone it does nothing", len(g.do("W.send('actor_on_net_destroy')").w.windows) == 0 and not g.log)


def changes_at_once():
    g = game().key("W", 0.5).run(300)
    before = keys(g)["W"]
    g.do("W.options['hall_keys/main/keys_size'] = 150 W.options['hall_keys/main/keys_x'] = 10 W.send('on_option_change')").run(100)
    after = keys(g)["W"]
    check("bigger, further left", after["h"] > before["h"] * 1.4 and after["x"] < before["x"] and len(g.w.windows) == 1)
    near("and goes on", after["at"], 0.5)
    g.do("W.width, W.height = 1024, 768").run(100)
    b = keys(g)["W"]
    near("another screen", b["w"], b["h"])
    check("one window", len(g.w.windows) == 1)


def an_error_stays_here():
    """The display fails: it goes away and says so once. Walking still follows the key."""
    for breaks in ("GetFontLetterica16Russian = nil", "W.textures = {}", "get_hud = function() return {} end"):
        g = game(setup=breaks).key("W", 0.3).run(600)
        check("says so once", g.log.count("can't show the keys") == 1, g.log)
        check("nothing half done", len(g.w.windows) == 0)
        check("the rest goes on", g.speed < 12 and "switched off" not in g.log, g.speed)
    g = game().key("W", 0.3).run(300).do("CUIStatic = nil game.translate_string = function() error('gone') end").key("W", 1).run(900)
    check("in the middle of it", g.log.count("can't show the keys") == 1 and len(g.w.windows) == 0, g.log)


def little_work():
    """A key that doesn't move costs nothing."""
    g = game().key("W", 0.5).run(1000)
    before = g.w.changes
    g.run(1000)
    check("no changes", g.w.changes - before <= 4, g.w.changes - before)


def the_pictures():
    folder = os.path.join(GAMEDATA, PICTURES)
    files = draw_keys.files()
    check("all of them, and no others", sorted(os.listdir(folder)) == sorted(files), os.listdir(folder))
    for name, data in files.items():
        check("%s is what tools/draw_keys.py draws" % name, open(os.path.join(folder, name), "rb").read() == data)
        width, height = int.from_bytes(data[16:20], "little"), int.from_bytes(data[12:16], "little")
        check("%s has all its pixels" % name, len(data) == 128 + 4 * width * height)
        solid = data[128 + 3::4]
        middle, corner = solid[(height // 2) * width + width // 2], solid[0]
        check("%s looks right" % name, (middle, corner) == {"key": (255, 0), "key_edge": (0, 0), "wide": (255, 0), "wide_edge": (0, 0), "white": (255, 255)}[name[:-4]], middle, corner)


TESTS = [there_at_once, follows_the_keys, in_the_same_frame, depth_and_letter, marks, what_a_keyboard_leaves_out, controls_still_to_be_found, the_values_too, the_jump_key, the_real_speed, on_every_screen, what_the_keys_are_called,
         not_in_front_of_menus, gone_in_time, changes_at_once, an_error_stays_here, little_work, the_pictures]

MUTANTS = {
    "off until switched on": (F, "    keys = true, ", "    keys = false, "),
    "no marks": (V, "                if s[option] then\n", "                if false then\n"),
    "marks without a meaning": (V, "                if s[option] then\n", "                do\n"),
    "marks upside down": (V, "k.y + (1 - depth) * k.h, TICK", "k.y + depth * k.h, TICK"),
    "a mark at one side": (V, "    picture(\"white\", MARK, k.x + k.w - w, y, w, h)\n", ""),
    "the run mark in every key": (V, "if option == \"walk_on\" then mark(k, s.walk_until", "if true then mark(k, s.walk_until"),
    "no hints": (V, " or look_for_lacks(own or depths, down, frame, s, reader) or values", " or values"),
    "hints at once": (V, "now - k.since >= LACKS_MS", "true"),
    "hints for good": (V, "if now - lack.at < READ_MS then", "if lack.what then"),
    "hints too short to read": (V, "LACKS_MS, READ_MS = 600, 3000", "LACKS_MS, READ_MS = 600, 1"),
    "a resting finger has no depth": (V, "k.had = on and (k.had or depths[part] > 0)", "k.had = depths[part] > 0"),
    "it had one once": (V, "k.had = on and (k.had or depths[part] > 0)", "k.had = k.had or depths[part] > 0"),
    "a hidden key has none": (V, "not (k.had or deep or", "not (k.had or"),
    "a depth that isn't told apart is none": (V, "time_global(), depths.other > 0, false", "time_global(), false, false"),
    "only what is on the screen counts": (V, "    for part, dik in pairs(diks) do\n        deep", "    for part in pairs(keys) do\n        local dik = diks[part]\n        deep"),
    "it is the other key's letter": (V, "s.full and not (typed or", "s.full and not (on or"),
    "the wrong key is named": (V, " or key_state and key_state(diks[part]) == 0)", ")"),
    "a light press without its letter": (V, "depths[part] >= s.full and not (typed", "depths[part] > 0 and not (typed"),
    "what the game doesn't take is missing": (V, " or key_state and key_state(dik) == 1\n", "\n"),
    "only its own letter counts then": (V, " or key_state and key_state(dik) == 1\n", " or key_state and key_state(dik) == 1 and depths[part] >= s.full\n"),
    "needs key_state": (V, " or key_state and key_state(dik) == 1\n", " or key_state(dik) == 1\n"),
    "an old hint in a new window": (V, "    lack.at = -1e9\n", ""),
    "no keyboard, not a word": (V, "not reader and game.translate_string(\"st_hall_keys_none\") or ", "reader and "),
    "no values": (V, " or values or \"\"", " or \"\""),
    "values over the keys": (F, "if not line then actor_menu.set_msg", "do actor_menu.set_msg"),
    "values nowhere": (F, "line = s.keys and text or nil", "line = text"),
    "the line is off the screen": (V, "top >= LINE and top - LINE or top + rows * side", "top - LINE"),
    "the line goes over the side": (V, "max(0, min(1024 - w, left + (1.5 + GAP) * across - w / 2))", "left + (1.5 + GAP) * across - w / 2"),
    "nothing is filled": (V, "k.fill:SetWndSize(at(k.w, d * k.h))", "k.fill:SetWndSize(at(k.w, 0.01))"),
    "filled from the top": (V, "k.y + (1 - d) * k.h", "k.y"),
    "always a little filled": (V, "k.fill:Show(d > 0)", ""),
    "never lit": (V, "on and PRESSED or AT_REST", "AT_REST"),
    "lit by the depth": (V, "local on = down[part] == frame", "local on = depths[part] > 0"),
    "lit for good": (V, "local on = down[part] == frame", "local on = down[part] ~= nil"),
    "only looks now and then": (F, "    if s.show or s.keys or (now - down_at", "    if s.show or (now - down_at"),
    "always the jump key": (V, "if part ~= \"jump\" or s.jump_on then", "if true then"),
    "never the jump key": (V, "if part ~= \"jump\" or s.jump_on then", "if part ~= \"jump\" then"),
    "the speed isn't measured": (F, "(s.show or s.keys or s.jump_on) and measure", "(s.show or s.jump_on) and measure"),
    "only the way ahead counts": (F, "sqrt(pace.x ^ 2 + pace.z ^ 2), s, reader", "abs(pace.z), s, reader"),
    "the speed is behind the jump key": (V, "top + (3 + 3 * GAP) * side", "top + 2 * (1 + GAP) * side"),
    "as if every screen were square": (V, "side * (height * 1024) / (width * 768)", "side"),
    "over the edge": (V, "s.keys_x * (1024 - (3 + 2 * GAP) * across)", "s.keys_x * 1024"),
    "over the edge at the bottom": (V, " + (s.jump_on and GAP + TEXT or 0)", ""),
    "always the same size": (V, "local side = SIDE * s.keys_size", "local side = SIDE"),
    "always the big letters": (V, "if side >= 40 and letters <= 2 then", "if true then"),
    "the default names": (V, "    if not name or name == \"\" then name = KEYS[part][2] end", "    name = KEYS[part][2]"),
    "no name": (V, " or name == \"\" then", " then"),
    "needs the newest game": (V, "dik_to_keyname and dik ~= 0 and", "dik ~= 0 and"),
    "long names": (V, "#name * LETTER > room and string.match(name, \"%S+$\") or name", "name"),
    "in front of menus": (V, "local free = actor_menu.is_hud_free()", "local free = true"),
    "still there on leaving": (V, "    RegisterScriptCallback(\"actor_on_net_destroy\", hide)\n", ""),
    "still there in death": (V, "    RegisterScriptCallback(\"actor_on_before_death\", hide)\n", ""),
    "a new one each time": (V, "    get_hud():RemoveDialogToRender(old)\n", ""),
    "still there after an error": (F, "    pcall(hide_keys)\n", ""),
    "half of it after an error": (F, "        if option == \"keys\" then pcall(hall_keys_display.hide) end\n", ""),
    "old options": (F, "    walk.key = find_walk_key()\n    hide_keys()\n", "    walk.key = find_walk_key()\n"),
    "the old screen": (V, "    if panel and (screen.width ~= width or screen.height ~= height) then hide() end\n", ""),
    "an error ends it all": (F, "local ok, err = pcall(draw, ...)", "local ok, err = true, draw(...)"),
    "work in every frame": (V, "if d ~= k.d then", "if true then"),
    "texts in every frame": (V, "if now ~= said then", "if true then"),
    "no shadow": (V, "i == 1 and SHADOW or WHITE", "WHITE"),
}

if __name__ == "__main__":
    run(TESTS, MUTANTS)
