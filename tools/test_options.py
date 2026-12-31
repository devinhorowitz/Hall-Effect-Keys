"""The options pages and the texts: complete in both languages, and safe at any setting."""
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pretend_game import CORE, DISPLAY, LOW, OPTIONS, READER, RUN, SCRIPTS, STAND, TEXTS, WALK, Game, check, near, run, source, strings  # noqa: E402

C, O, X, V = SCRIPTS[CORE], SCRIPTS[OPTIONS], SCRIPTS[READER], SCRIPTS[DISPLAY]
MUTANTS = {
    "a default outside its slider": (O, 'slider("walk_until", 20, 90)', 'slider("walk_until", 60, 90)'),
    "an option without a row": (O, '        check("lean_on"),\n', ""),
    "two rows for one option": (O, '        check("show"),\n', '        check("show"),\n        check("walk_on"),\n'),
    "a setting read too early": (O, "local D = hall_keys and hall_keys.DEFAULTS", 'local D = ui_mcm.get("hall_keys/main/full") and hall_keys.DEFAULTS'),
    "a page on its own": (X, 'gr = rows }, "hall_keys"', 'gr = rows }, "hall_keys_xinput"'),
    "a default not on its list": (X, 'val = 0, def = "auto"', 'val = 0, def = "automatic"'),
    "no English text": (TEXTS["eng"], 'id="ui_mcm_hall_keys_full"', 'id="ui_mcm_hall_keys_ful"'),
    "no Russian text": (TEXTS["rus"], 'id="ui_mcm_lst_hall_keys_rt"', 'id="ui_mcm_lst_hall_keys_r2"'),
    "a value missing on screen": (TEXTS["rus"], "присед %s", "присед"),
    "a stray percent sign": (TEXTS["eng"], "speed %s%%", "speed %s%"),
    "an empty text": (TEXTS["rus"], "<text>Наклон вправо</text>", "<text></text>"),
    "the line above the full press": (C, "n.walk_until = max(START + GAP, min(n.walk_until, n.full - 0.05))", ""),
    "needs MCM": (C, "if ui_mcm and ui_mcm.get then v", "do v"),
    "on screen all the time": (C, "    if not s[option] then return end\n", ""),
    "a hint without a text": (V, "\"st_hall_keys_no_letter\"", "\"st_hall_keys_no_leter\""),
    "a hint without the key's name": (TEXTS["rus"], "%s: нажатие есть", "нажатие есть"),
    "in the log all the time": (C, "if now - down_at > 300 then return end", ""),
    "a speed from long ago": (C, "if now - pace.at < 200 then return false end", "if now - pace.at < 200 or now - down_at > 300 then return false end"),
    "looking up hides the tilt": (C, "cam.cam_right.y / flat", "cam.cam_right.y"),
    "the eyes above sea level": (C, "cam.cam_pos.y - actor:position().y", "cam.cam_pos.y"),
    "an error in the values stops the mod": (C, "local ok, err = pcall(draw, ...)", "local ok, err = true, draw(...)"),
    "the jump stays changed": (C, "actor:set_actor_jump_speed(leap.speed)", "actor:get_actor_jump_speed()"),
    "the toggle stays off": (C, "        exec_console_cmd(\"g_crouch_toggle on\")\n", ""),
}


def pages():
    """What MCM gets: the page of each script, as Python."""
    g = Game()
    out = {}
    for name in (OPTIONS, READER):
        page, parent = g.lua.globals()[name].on_mcm_load()
        out[page.id] = (page, parent, [dict(row.items()) for row in page.gr.values()])
    return g, out


def rows_and_defaults():
    g, p = pages()
    check("both pages under one entry", all(parent == "hall_keys" for _, parent, _ in p.values()), [x[1] for x in p.values()])
    defaults = dict(g.lua.globals()[CORE].DEFAULTS.items())
    main = [r for r in p["main"][2] if "def" in r]
    check("one row for each option", sorted(r["id"] for r in main) == sorted(defaults), sorted(r["id"] for r in main))
    for r in main:
        check(r["id"] + ": the script's default", r["def"] == defaults[r["id"]])
        if r["type"] == "track":
            check(r["id"] + ": inside the slider", r["min"] <= r["def"] <= r["max"] and r["step"] == 1, r["min"], r["def"], r["max"])
    for r in p["xinput"][2]:
        if r["type"] == "list":
            values = [e[1] for e in r["content"].values()]
            check(r["id"] + ": the default is on the list", r["def"] in values, r["def"])


def texts():
    """Every text a page or a script asks for is there in both languages, and nothing is left over."""
    _, p = pages()
    need, may = {"ui_mcm_menu_hall_keys"}, set()
    for page, _, rows in p.values():
        need.add(page.text)
        for r in rows:
            if r.get("text"):
                need.add(r["text"])
            if r.get("hint"):
                need.add("ui_mcm_" + r["hint"])
                may.add("ui_mcm_" + r["hint"] + "_desc")
            if r.get("content"):
                need |= {"ui_mcm_lst_" + e[2] for e in r["content"].values()}
    need |= set(re.findall(r'"(st_hall_keys_\w+)"', source(C) + source(X) + source(V)))
    for lang in TEXTS:
        have = strings(lang)
        check(lang + ": all there", need <= set(have), sorted(need - set(have)))
        check(lang + ": nothing left over", set(have) <= need | may, sorted(set(have) - need - may))
        check(lang + ": none is empty", all((t or "").strip() for t in have.values()), [i for i, t in have.items() if not (t or "").strip()])
        check(lang + ": ten values on screen", (have["st_hall_keys_values"] % tuple(range(10))).count("%") == 1, have["st_hall_keys_values"])
        for t in ("speed", "no_depth", "no_letter"):
            check(lang + ": one thing to fill in", have["st_hall_keys_" + t].count("%s") == 1 and "%" not in have["st_hall_keys_" + t] % "", have["st_hall_keys_" + t])
    eng, rus = strings("eng"), strings("rus")
    check("the same texts in both", set(eng) == set(rus), sorted(set(eng) ^ set(rus)))
    check("the Russian file is Russian", sum(bool(re.search("[а-я]", t)) for t in rus.values()) >= len(rus) - 1)


def without_mcm():
    g = Game(setup="ui_mcm = nil").key("W", 0.3).run(500)
    near("the script's own defaults", g.speed, WALK * (0.5 + 0.5 * 0.2 / 0.45))
    check("no error", "!" not in g.log, g.log)


def on_screen():
    g = Game().key("W", 0.3).run(500)
    check("nothing unless asked for", g.w.screen is None, g.w.screen)
    g = Game(options={"main/show": True, "main/keys": False}).key("W", 0.3).key("Ctrl", 0.3).run(800)
    check("the values", re.fullmatch(r"move (29|30) 0 0 0  lean 0 0  crouch (29|30)  jump 0  speed 38%  eyes -11 cm", g.w.screen), g.w.screen)


LINE = r"\[Hall Effect Keys\] keys (\d+) (\d+) (\d+) (\d+) (\d+) (\d+) (\d+) (\d+), speed (\d+), eyes (-?\d+);" \
       r" measured ([\d.]+) m/s, tilt (-?[\d.]+), eyes (\d+); state (\d+), walk speed ([\d.]+), loudness (\d+)"


def in_the_log():
    """With the values on screen, the log gets what the keys ask for and what the game made of it."""
    def lines(g, since=0):
        return [[float(v) for v in m] for m in re.findall(LINE, "\n".join(list(g.w.log.values())[since:]))]

    check("nothing unless asked for", not lines(Game().key("W", 0.3).run(1000)))
    g = Game(options={"main/show": True}).run(3000)
    check("nothing while no key is down", not lines(g), g.log)
    got = lines(g.key("W", 0.3).run(1500))
    check("five lines a second", 6 <= len(got) <= 8, len(got))
    first, last = got[0], got[-1]
    check("the keys", 29 <= last[0] <= 30 and last[1:8] == [0] * 7, last)
    near("the speed asked for", last[8], 100 * g.speed / RUN, 0.05)
    near("the speed measured", last[10], g.w.drift)
    check("the first line looks back 200 ms, not to the last time", first[10] > 0.1 * last[10], first)
    check("walking", int(last[13]) == 1 + 32 and last[14] == WALK, last)
    near("as loud as it is fast", last[15], 100 * g.speed / WALK)
    near("the eyes", last[12], 100 * STAND, 0.01)
    n = len(g.w.log)
    for pitch in (0, 0.9, -1.2):
        g.do("W.pitch = %s" % pitch).key("W", 0).key("E", 1).run(1500)
        near("the tilt, looking %s" % pitch, lines(g, n)[-1][11], 45 / 4, 0.01)
    g.key("E", 0).run(600).key("Ctrl", 0.3).run(2000)
    last = lines(g, n)[-1]
    near("the eyes in a crouch", last[12], 100 * g.w.eyes, 0.01)
    near("as high as asked for", last[9], 100 * (g.eyes - STAND), 0.05)
    g = Game(options={"main/show": True, "main/keys": False}, setup="local own = device function device() local d = own() d.cam_right = nil return d end").key("W", 0.3).run(1500)
    check("an error there stops only that", g.log.count("can't show the values") == 1 and "switched off" not in g.log, g.log)
    near("the mod goes on", g.speed, WALK * (0.5 + 0.5 * 0.2 / 0.45))


def any_setting_is_safe():
    """Random settings, random keys: no error, and never faster, higher or further over than the game allows."""
    _, p = pages()
    r = random.Random(5)
    for n in range(60):
        options = {}
        for page, (_, _, rows) in p.items():
            for row in rows:
                if row["type"] == "track":
                    options[page + "/" + row["id"]] = r.choice([row["min"], row["max"], r.randint(row["min"], row["max"])])
                elif row["type"] == "check":
                    options[page + "/" + row["id"]] = r.random() < 0.8
        toggle, crouch = r.random() < 0.5, r.choice(["lt", "rs_down"])
        types = n % 3 != 2                                  # else it sends no letters, and the mod presses the keys
        if not types:
            options.update({"xinput/device": "silent", "xinput/crouch": crouch, "xinput/jump": "rs_up"})
        g = Game(options=options, setup="W.types, W.toggle.g_crouch_toggle = %s, %s W.where.Space = 'rs_up' W.where.Ctrl = '%s'" % (str(types).lower(), str(toggle).lower(), crouch))
        if options["main/crouch_on"]:                       # once alone: Space may hide it on their axis, and as long as it shows no depth it is the game's
            g.key("Ctrl", 1).run(300).key("Ctrl", 0).run(300)
        for _ in range(40):
            g.key(r.choice(["W", "A", "S", "D", "Q", "E", "Ctrl", "Shift", "Space"]), r.choice([0, 0.2, 0.4, 0.6, 0.8, 1]), r.choice([20, 60, 150])).run(r.choice([60, 200]))
        check("no error", "!" not in g.log, options, g.log)
        for f in g.frames():
            check("speed", 0 <= f["speed"] <= RUN * 2.08 + 0.001, options, f)
            check("lean", abs(f["tilt"]) <= 45.001, options, f)
            check("eyes", LOW - 0.001 <= f["eye_goal"] <= STAND + 0.001, options, f)
            check("jump", f["y"] <= 1.26, options, f)
        for k in ("W", "A", "S", "D", "Q", "E", "Shift", "Ctrl", "Space"):
            g.key(k, 0)
        g.run(2000)
        check("the game's own values in the end", g.accel == WALK and g.w.look == 1 and g.w.jump_speed == 6.85 and g.w.toggle.g_crouch_toggle is toggle,
              options, g.accel, g.w.look, g.w.jump_speed, g.w.toggle.g_crouch_toggle)
        if options["main/crouch_on"] or not toggle:
            check("standing", not g.has("CROUCH") and abs(g.eyes - STAND) < 0.001, options, g.eyes)


def deeper_is_faster():
    """Whatever the sliders say, pressing further never slows the player down."""
    r = random.Random(7)
    for n in range(12):
        options = {"main/full": r.randint(50, 100), "main/walk_until": r.randint(20, 90), "main/walk_slowest": r.randint(5, 100),
                   "main/run_slowest": r.randint(42, 100)}
        g, last = Game(options=options), 0
        for step in range(5, 41):
            g.key("W", step / 40, 30).run(220)
            check("at %s" % (step / 40), g.speed >= last - 0.12, options, last, g.speed)
            last = g.speed
        near("a full press runs", last, RUN)


TESTS = [rows_and_defaults, texts, without_mcm, on_screen, in_the_log, any_setting_is_safe, deeper_is_faster]

if __name__ == "__main__":
    run(TESTS, MUTANTS)
