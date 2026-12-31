"""Random play: hundreds of things happen in any order, and what must always hold is checked in every frame.

    python tools/test_random.py             the games the build plays, always the same ones
    python tools/test_random.py 500 7000    game 7000 and the 499 after it, to look for something new

A problem names its game and the last things that happened, so it can be played again.
"""
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pretend_game import CORE, CROUCH, SCRIPTS, STAND, Failed, Game, run, strings  # noqa: E402
from test_display import above, keys  # noqa: E402
from test_head_look import FIRST, MAIN, VERSIONS  # noqa: E402

F = SCRIPTS[CORE]
GAMES, STEPS = 60, 40
KEYS = ("W", "S", "A", "D", "Q", "E", "Ctrl", "Space")
CONTROLS = ("ls_up", "ls_down", "ls_left", "ls_right", "rs_up", "rs_down", "rs_left", "rs_right", "lt", "rt")
USERS = dict(zip(KEYS, ("ls_up", "ls_down", "ls_left", "ls_right", "rs_left", "rs_right", "rs_down", "rs_up")))
PARTS = dict(zip(KEYS, ("forward", "back", "left", "right", "lean_left", "lean_right", "crouch", "jump")))
WAYS = {"W": 0, "D": 90, "S": 180, "A": 270}            # where a controller's stick goes for each

# What must hold in every frame. own: what the player has set, or another mod.
LOOK = """
own = { speed = W.walk_accel, jump = W.jump_speed, look = W.look, toggle = {} }
for name, v in pairs(W.toggle) do own.toggle[name] = v end
problems, since, alone, space_at, walk_at, script_at, moved_at = {}, {}, {}, -1e9, -1e9, -1e9, -1e9
local band, abs, max = bit.band, math.abs, math.max
local function problem(what, ...)
    local seen = { ... }
    for i = 1, #seen do seen[i] = tostring(seen[i]) end
    problems[#problems + 1] = what .. ": " .. table.concat(seen, ", ")
end
local function lasts(what, wrong, ms, ...)
    if not wrong then since[what] = nil return end
    since[what] = since[what] or W.now
    if W.now - since[what] > ms then problem(what, ...) end
end
local function down(...)
    for _, action in ipairs({ ... }) do
        for _, dik in ipairs(W.bind[action]) do
            if key_state(dik) == 1 then return true end
        end
    end
    return false
end
-- Of several keys that are pressed for the first time at once, the mod can take one for another until either is pressed alone;
-- and a jump key without a depth for one that a finger rests on. Then the jump key has that other key's depth, and letting go
-- of that one is a jump. So this goes by what the reader takes to be the jump key's depth.
-- Where the mod presses the keys, each of them needs a depth: of the key itself, or of the controller's stick or trigger.
local function touched(name)
    local pad, k = W.pads[1], W.keys[name]
    if pad == "keyboard" then return W.analog and k and k.at >= 0.05 end
    local control = pad and controls[name]
    if control == "stick" then return (pad.lx or 0) ^ 2 + (pad.ly or 0) ^ 2 > (0.19 * 32767) ^ 2 end
    return control and (pad[control] or 0) >= 12
end
local jump_depth = 0
for i = 1, 250 do
    local name, reader = debug.getupvalue(hall_keys_xinput_mcm.on_game_start, i)
    if name == "reader" then
        local poll = reader.poll
        function reader.poll(depths, ...)
            local there = poll(depths, ...)
            jump_depth = there and depths.jump or 0
            return there
        end
        break
    end
    assert(name, "no reader to listen to")
end
local function look()
    if problems[1] then return end
    if W.fatal then problem("the game would have crashed", W.fatal) end
    for i = seen_log or 1, #W.log do
        if W.log[i]:find("!", 1, true) then problem("an error", W.log[i]) end
    end
    seen_log = #W.log + 1
    -- Head Look has its number for a step in place until its next update, which the game's menu can delay; and it is less where the
    -- game would run
    local steps = head_steps() and W.walk_accel > 0.29 / W.run * own.speed and W.walk_accel < own.speed
    if abs(W.walk_accel - own.speed) > 1e-6 and not steps then problem("the walking speed", W.walk_accel, own.speed) end
    for name, v in pairs(own.toggle) do
        -- a pause can come before the update that gives the setting back; nobody saves it in there, and the game's menu gives it back itself
        if W.toggle[name] ~= v and not W.paused then problem("the player's setting", name, W.toggle[name]) end
    end
    local loud, moves = hall_keys.loudness(), down("kFWD", "kBACK", "kL_STRAFE", "kR_STRAFE")
    if loud < 0.0499 / W.run or loud > 1 then problem("how loud", loud) end      -- in the first moment of a light press the player still runs
    if loud < 1 and (W.stopped() or W.vehicle or not moves and W.speed == 0 or ui_mcm.get("hall_keys/main/walk_on") == false or ui_mcm.get("hall_keys/main/walk_quiet") == false) then
        problem("quieter for no reason", loud)
    end
    if next(W.ranges) and not W.stopped() then problem("a limit on steps that stays") end
    if moves and not W.stopped() and abs(W.step(0.25) - 30 * loud) > 1e-6 then problem("how far a step is heard", loud) end
    if down("kJUMP") or W.keys.Space and W.keys.Space.at > 0 or W.air or W.vehicle or jump_depth > 0 then space_at = W.now end
    -- a step of the head's holds the walk key; and that of the last frame before a car still counts in the first one after it
    if W.vehicle or head_steps() then moved_at = W.now end
    if W.stopped() or W.vehicle then since = {} return end
    if down("kACCEL") then walk_at = W.now end
    for name, dik in pairs(KEYS) do
        alone[name] = key_state(dik) == 1 and not W.letters[dik] and not touched(name) and (alone[name] or 0) + 1 or 0
        if alone[name] > 2 * W.lag + 2 then problem("nobody presses " .. name) end          -- a depth can come that many frames late
    end
    local crouched, leans = band(W.real, 16) ~= 0, band(W.real, 24576) ~= 0
    lasts("the jump speed", W.jump_speed ~= own.jump, 320 + 2 * W.dt, W.jump_speed, own.jump)
    local wants_to = down("kL_LOOKOUT", "kR_LOOKOUT") or head_leans()
    lasts("the lean's number", W.look ~= own.look and not leans and not wants_to, 2 * W.dt, W.look)
    if W.look < -0.001 or W.look > own.look * 1.001 then problem("the lean's number", W.look) end
    local dip = W.options["hall_keys/main/jump_on"] and W.now - space_at < 2500 and W.options["hall_keys/main/jump_dip"] or 0
    lasts("standing, but not as high", not crouched and (W.eye_goal > stand + 0.002 or W.eye_goal < stand - dip / 100 - 0.002), 2 * W.dt, W.eye_goal, stand - dip / 100)
    if crouched and W.eye_goal > stand + 0.002 then problem("crouched, but higher than standing", W.eye_goal) end
    if W.box == 2 and box ~= 2 and W.now - walk_at > 300 and W.now - moved_at > 100 + W.dt and not (own.toggle.g_walk_toggle or W.ceiling) then problem("in low crouch") end
    box = W.box
    if W.now - script_at < 200 then since = {} return end
    lasts("walks by itself", W.speed > 0 and not moves and not head_steps(), 100 + 2 * W.dt, W.speed)
    lasts("leans by itself", leans and not own.toggle.g_lookout_toggle and not wants_to, 100 + 2 * W.dt, W.tilt)
    lasts("crouched by itself", crouched and not own.toggle.g_crouch_toggle and not down("kCROUCH") and not W.ceiling, 100 + 2 * W.dt)
    if W.y > 0 and W.now - space_at > 2500 then problem("jumps by itself", W.y) end
    if W.speed > max(own.speed, 1) * W.run * W.sprint * 1.001 then problem("too fast", W.speed) end
end
function head_leans() return head and abs(head.tilt) >= 9 end
function head_steps() return head and head_look_step and head_look_step.moving() end
local frame = W.frame
function W.frame()
    frame()
    look()
end
"""


class Player:
    def __init__(self, seed):
        self.r, self.seed, self.done = random.Random(seed), seed, []
        r = self.r
        self.point = r.choice((0.05, 0.12, 0.12, 0.3, 0.5))
        self.off = self.point * r.choice((0.3, 0.7, 0.95))
        # its layout: the user's, the usual one, or any; and in some games keys that aren't on the controller
        self.where = dict(r.choice((USERS, dict(USERS, Ctrl="lt", Space=r.choice(("rt", None))), dict(zip(KEYS, r.sample(CONTROLS, 8))))))
        if r.random() < 0.2:
            self.where[r.choice(KEYS)] = None
        self.options = {"main/jump_on": r.random() < 0.6, "main/jump_dip": 25, "main/keys": r.random() < 0.7}
        # Most games are played on a keyboard that types. In the others the mod presses the keys: for a keyboard that doesn't, or for
        # a controller. That one has a stick and maybe its triggers for them, and beside it there is an ordinary keyboard.
        self.device, self.on_pad = {3: "silent", 4: "stick"}.get(seed % 5, "types"), {}
        if self.device == "stick":
            self.where = dict.fromkeys(KEYS)
            self.on_pad = {**dict.fromkeys(WAYS, "stick"), **r.choice(({}, {"Ctrl": "lt"}, {"Ctrl": "lt", "Space": "rt"}))}
            self.options.update({"xinput/" + PARTS[k]: c for k, c in self.on_pad.items() if c != "stick"})
        elif self.device == "silent":
            self.options.update({"xinput/" + PARTS[k]: c or "none" for k, c in self.where.items()})
        if self.device != "types":
            self.options["xinput/device"] = self.device
        self.pad = "{}" if self.on_pad else "'keyboard'"
        setup = "stand = %r " % STAND + "".join("W.where.%s = %s " % (k, "'%s'" % c if c else "nil") for k, c in self.where.items())
        setup += "W.types, W.pads[1] = %s, %s " % ("false" if self.device == "silent" else "true", self.pad)
        setup += "controls = { %s } " % ", ".join("%s = '%s'" % c for c in self.on_pad.items())
        setup += "W.dt, W.lag, W.work = %d, %d, %s " % (r.choice((7, 17, 17, 33)), r.choice((0, 0, 1, 2)), r.choice((0, 0.1, 0.3, 0.6, 0.95)))
        setup += "W.keys_first = %s " % r.choice(("false", "false", "false", "true"))
        for name, usual in (("crouch", 0.6), ("sprint", 0.6), ("walk", 0.1), ("lookout", 0.15)):
            setup += "W.toggle.g_%s_toggle = %s " % (name, "true" if r.random() < usual else "false")
        # a second key for something, or a walk key of the player's own
        self.second = r.choice((None, None, "kACCEL", "kCROUCH", "kR_LOOKOUT", "kJUMP"))
        if self.second:
            setup += "W.bind.%s[%d] = 45 " % (self.second, 2 if self.second != "kACCEL" else r.choice((1, 2)))
        scripts = None
        self.head_look = r.random() < 0.5
        if self.head_look:
            self.name = r.choice(("a_head_look", "head_look"))
            _, theirs = VERSIONS[r.choice((-1, -1, 0))]
            self.first, self.steps = theirs["head_look_lean"] == FIRST, "head_look_step" in theirs
            scripts = {**theirs, self.name: MAIN}
            # its first release knows neither lean keys that toggle nor a second one, and the stand-in not the latter
            setup += "W.toggle.g_lookout_toggle = false "
            if self.second == "kR_LOOKOUT":
                self.second = None
                setup += "W.bind.kR_LOOKOUT[2] = 0 "
        self.g = Game(options=self.options, setup=setup, scripts=scripts)
        self.lost = self.g.lua.eval("function() for _, k in pairs(W.keys) do if k.lost then return true end end end")
        self.w = self.g.w
        self.g.do(LOOK)
        if self.head_look:
            self.g.do("head = %s" % self.name)
        self.excused = -1e9                                 # when something was last wrong with the keyboard itself

    def fail(self, what, *seen):
        raise Failed("game %d, %s (%s) after %s" % (self.seed, what, ", ".join("%.3f" % s if isinstance(s, float) else str(s) for s in seen), "; ".join(self.done[-10:])))

    def pass_time(self, ms):
        self.g.run(ms)
        problem = self.g.lua.globals().problems[1]
        if problem:
            self.fail(problem)

    def own(self, what):
        return self.g.lua.eval("own." + what)

    # ------------------------------------------------------------------ what can happen

    def press(self, name=None, depth=None):
        name = name or self.r.choice(KEYS)
        depth = self.r.choice((0.15, 0.3, 0.5, 0.6, 0.8, 1, 1, 1)) if depth is None else depth
        ms = self.r.choice((10, 30, 60, 150, 400))
        self.done[-1] += " %s %s %d" % (name, depth, ms)
        if name in self.on_pad and self.r.random() < 0.8:
            self.move(name, depth, turn=self.r.choice((0, 0, 20, 45, 66, -30)))
            self.done[-1] += " by the controller"
        else:
            self.g.key(name, depth, ms, self.point, self.off)

    def move(self, name, depth, ms=0, off=0.04, turn=0):
        """What has this key's depth: the key itself, or the controller's stick or trigger, which is there at once."""
        control = self.on_pad.get(name)
        if control == "stick":
            self.g.do("if W.pads[1] then W.push(%s, %r) end" % (WAYS[name] + turn, depth and 0.24 + (depth - 0.1) * 0.76 / 0.9))
        elif control:
            self.g.do("if W.pads[1] then W.pads[1].%s = %d end" % (control, depth * 255))
        else:
            self.g.key(name, depth, ms, self.point, off)

    def lift(self):
        for name in self.r.sample(KEYS, 3):
            self.press(name, 0)

    def tap(self):
        name = self.r.choice(KEYS)
        self.press(name, self.r.choice((0.6, 1)))
        self.pass_time(self.r.choice((30, 60, 120, 400)))
        self.press(name, 0)

    def other_key(self):
        name = self.r.choice(("Shift", "Shift", "Up", "F") + (("X",) * 3 if self.second else ()))
        self.done[-1] += " " + name
        self.g.key(name, 1, 10).run(self.r.choice((30, 100, 700)))
        if self.r.random() < 0.8:
            self.g.key(name, 0, 10)

    def head(self):
        if self.head_look:
            degrees = self.r.choice((0, 0, -11, 13, 20, -20, 30, -40))
            self.done[-1] += " %d" % degrees
            self.g.do("head.tilt = %d" % degrees)
            if self.steps:
                shift = self.r.choice((0, 0, 0, 5, 8, -8, 14, -25, 60))
                self.done[-1] += ", %d cm" % shift
                self.g.do("head.shift = %d" % shift)

    def state(self):
        """Something that changes what the player can do, for a while."""
        what = self.r.choice(("zoom", "zoom", "tired", "ladder", "air", "menu", "vehicle", "paused"))
        self.done[-1] += " " + what
        self.g.do("W.%s = true" % ("get_in" if what == "vehicle" and self.seed % 2 else what))
        self.play_on()
        self.g.do("W.%s = false" % what)

    def climbing(self):
        self.g.do("W.events.actor_climbing = true")
        self.play_on()
        self.g.do("W.events.actor_climbing = nil")

    def ceiling(self):
        self.w.ceiling = self.r.choice((1.4, 1.6, 2, 2.5, 3))
        self.play_on()
        self.w.ceiling = None

    def wall(self):
        self.w.wall = True
        self.play_on()
        self.w.wall = False

    def level_head(self):
        """Head Look's first release has no way to give the lean's number back for a press that nobody heard of."""
        if self.head_look and self.first:
            self.g.do("head.tilt = 0")
            self.pass_time(200)

    def main_menu(self):
        self.level_head()
        self.g.do("W.main_menu = 'opens'")
        self.play_on()
        if self.r.random() < 0.3:
            self.option()
        self.g.do("W.main_menu, W.by_mouse = nil, %s" % self.r.choice(("true", "false")))

    def focus(self):
        self.level_head()
        self.excused = self.w.clock
        stops = self.r.random() < 0.5
        self.g.do("W.lose_focus() W.paused = %s" % ("true" if stops else "false"))
        self.play_on()
        self.g.do("W.paused = false")
        self.pass_time(1)

    def play_on(self):
        """Keys go up and down meanwhile."""
        for _ in range(self.r.choice((0, 1, 2, 4))):
            if self.r.random() < 0.6:
                self.press(depth=self.r.choice((0, 0, 0.3, 1)))
            self.pass_time(self.r.choice((20, 100, 300, 900)))
        self.pass_time(self.r.choice((20, 300)))

    def another_mod(self):
        r = self.r
        what = r.choice(("speed", "stop", "jump speed", "options", "press", "hold", "crouch"))
        self.done[-1] += " " + what
        if what == "speed":
            self.g.do("own.speed = %s db.actor:set_actor_walk_accel(own.speed)" % r.choice((11.5, 9.137, 14.21)))
        elif what == "stop":                                # a camera stops the player, and puts back what it found
            speed = self.own("speed")                       # which can be Head Look's, for a step: that mod knows it again then
            self.g.do("saved, own.speed = db.actor:get_actor_walk_accel(), 0 db.actor:set_actor_walk_accel(0)")
            self.play_on()
            self.g.do("own.speed = %r db.actor:set_actor_walk_accel(saved)" % speed)
        elif what == "jump speed":
            self.g.do("own.jump = %s db.actor:set_actor_jump_speed(own.jump)" % r.choice((6.85, 5, 8)))
        elif what == "options":
            self.g.do("W.send('on_option_change')")
        elif what == "press":
            self.g.do("local dik = bind_to_dik(key_bindings.%s) level.press_action(dik) level.release_action(dik)" % r.choice(("kUSE", "kSPRINT_TOGGLE", "kFWD")))
        elif what == "crouch" and self.own("toggle.g_crouch_toggle"):
            self.g.do("local dik = bind_to_dik(key_bindings.kCROUCH) level.press_action(dik) level.release_action(dik)")
        elif what == "crouch":
            for _ in range(r.choice((3, 30))):
                self.g.do("script_at = W.now level.hold_action(bind_to_dik(key_bindings.kCROUCH))")
                self.pass_time(1)
        else:
            action = r.choice(("kFWD", "kL_LOOKOUT", "kR_STRAFE"))
            for _ in range(r.choice((3, 30))):
                self.g.do("script_at, moved_at = W.now, W.now level.hold_action(bind_to_dik(key_bindings.%s))" % action)
                self.pass_time(1)

    def option(self):
        r = self.r
        name, value = r.choice((
            ("walk_on", r.random() < 0.8), ("lean_on", r.random() < 0.8), ("crouch_on", r.random() < 0.8), ("jump_on", r.random() < 0.6),
            ("walk_quiet", r.random() < 0.7), ("walk_until", r.choice((40, 55, 80))), ("walk_slowest", r.choice((5, 50, 100))), ("run_slowest", r.choice((50, 100))),
            ("aim_slowest", r.choice((5, 60))), ("crouch_slowest", r.choice((5, 60))), ("lean_least", r.choice((0, 60))), ("full", r.choice((60, 85, 100))), ("jump_dip", r.choice((10, 40))),
            ("jump_ms", r.choice((100, 600))), ("keys", r.random() < 0.7), ("show", r.random() < 0.3), ("keys_size", r.choice((50, 200))), ("crouch_full", r.choice((0, 20)))))
        self.done[-1] += " %s=%s" % (name, value)
        self.w.options["hall_keys/main/" + name] = value
        self.g.do("W.send('on_option_change')")

    def nobody_listens(self):
        """The game takes no keys just now, as in some scenes. What the keyboard sends is all there, so nothing is said to be missing."""
        self.pass_time(450)                                 # a finger that lifts in the very frame would be too much of a coincidence
        self.g.do("W.input_off = true")
        self.pass_time(50)
        self.play_on()
        self.g.do("W.input_off = false")

    def keyboard(self):
        """It is unplugged, or goes to a profile without a depth, or the player plugs in a gamepad."""
        self.excused = self.w.clock
        what = self.r.choice(("W.pads[1] = nil", "W.analog = false", "W.pads[2] = { lx = 3000, ry = -2000 }"))
        self.g.do(what)
        self.play_on()
        self.g.do("W.pads[1], W.pads[2], W.analog = %s, nil, true" % self.pad)
        self.excused = self.w.clock

    def slow(self):
        self.w.dt = self.r.choice((4, 7, 17, 17, 33, 120))

    ACTIONS = [press] * 10 + [tap] * 6 + [lift] * 5 + [head] * 4 + [other_key] * 3 + [state] * 4 + [another_mod] * 3 + [option] * 2 + [
        climbing, ceiling, wall, main_menu, focus, nobody_listens, keyboard, slow]

    # ------------------------------------------------------------------ what must hold in the end

    def up(self):
        for name in KEYS + ("Shift", "Up", "F", "X"):
            self.g.key(name, 0, 20, self.point, self.off)
        for name in self.on_pad:
            self.move(name, 0)

    def rest(self):
        """Whatever has happened: with all keys up, everything is as if the mod weren't there. And then it works."""
        self.done.append("rest")
        g, w = self.g, self.w
        self.up()
        w.dt = 17
        if self.head_look:
            g.do("head.tilt, head.shift = 0, 0")
        self.pass_time(2200 if self.head_look and self.steps else 1200)         # whoever was in the air has yet to step back
        if g.has("CROUCH"):                                 # a toggle that was left on is the player's to end
            if not self.own("toggle.g_crouch_toggle"):
                self.fail("still crouched")
            g.do("local dik = bind_to_dik(key_bindings.kCROUCH) level.press_action(dik) level.release_action(dik)")
            self.pass_time(1200)
        if self.own("toggle.g_lookout_toggle") and g.has("LEAN"):
            g.do("local left = bit.band(W.wish, 8192) ~= 0 local dik = bind_to_dik(left and key_bindings.kL_LOOKOUT or key_bindings.kR_LOOKOUT) level.press_action(dik) level.release_action(dik)")
            self.pass_time(500)
        if self.own("toggle.g_walk_toggle"):                # and a walk that a key of the player's has switched on
            g.do("W.wish = bit.band(W.wish, bit.bnot(32))")
            self.pass_time(100)
        left = {name for name in ("CROUCH", "LEAN", "WALK", "JUMP", "SPRINT") if g.has(name)}
        if left or g.speed or abs(g.eyes - STAND) > 0.002 or w.look != self.own("look") or w.jump_speed != self.own("jump") or w.y:
            self.fail("at rest", left, g.speed, g.eyes, w.look, w.jump_speed, w.y)
        self.keyboard_works()

    def keyboard_works(self):
        """Each key alone, so all of them are known; then the depth has to count for what is switched on."""
        g, w = self.g, self.w
        o = {k: g.lua.eval("ui_mcm.get('hall_keys/main/%s')" % k) for k in ("walk_on", "lean_on", "crouch_on", "jump_on", "full", "walk_until", "walk_slowest", "lean_least", "crouch_full", "jump_ms", "keys")}
        self.pass_time(2100)                                # it may still have to be found
        for name in self.on_pad or KEYS:
            self.move(name, 1, 30, self.off)
            self.pass_time(500)
            self.move(name, 0, 30, self.off)
            self.pass_time(1300 if name == "Space" else 400)
        has_depth = {**self.where, **self.on_pad}
        if g.has("CROUCH") or g.has("LEAN"):                # keys that only the game knows, and they toggle
            return
        full = max(o["full"] / 100, 0.2)
        until = max(0.13, min(o["walk_until"] / 100, full - 0.05))

        def share(d, top):
            return min(1, max(0, (d - 0.1) / (top - 0.1)))

        def like(what, value, goal):
            if abs(value - goal) > 0.03 * max(1, abs(goal)):
                self.fail("then " + what, value, goal, o)

        speed = self.own("speed")
        if o["walk_on"] and has_depth["W"]:
            self.move("W", 0.3, 40)
            self.pass_time(100)
            if g.lua.eval("key_state(17)") == 1:
                self.pass_time(500)
                walk = speed * (o["walk_slowest"] + (100 - o["walk_slowest"]) * share(0.3, until)) / 100
                like("a light press walks", g.speed, walk if not self.own("toggle.g_walk_toggle") else g.speed)
            elif self.device != "types":
                self.fail("then it walks", o)
            self.move("W", 1, 40)
            self.pass_time(500)
            like("a full press runs", g.speed, speed * 2.41)
            self.move("W", 0, 40)
            self.pass_time(300)
        if has_depth["Q"] and not self.own("toggle.g_lookout_toggle"):
            self.move("Q", 0.55, 40)
            self.pass_time(500)
            like("it leans", g.tilt, -45 * ((o["lean_least"] + (100 - o["lean_least"]) * share(0.55, full)) / 100 if o["lean_on"] else 1))
            self.move("Q", 0, 40)
            self.pass_time(300)
        if has_depth["Ctrl"] and o["crouch_on"]:
            self.move("Ctrl", 0.55, 40)
            self.pass_time(500)
            r = share(0.55, full)
            like("it crouches", g.eyes, STAND - r * (STAND - CROUCH) - r * o["crouch_full"] / 100)
            self.move("Ctrl", 0, 40)
            self.pass_time(500)
            like("it stands up", g.eyes, STAND)
        if has_depth["Space"] and o["jump_on"]:
            self.move("Space", 1, 40)
            self.pass_time(400)
            if w.y or g.eyes > STAND - 0.09:
                self.fail("then it winds up", w.y, g.eyes)
            self.move("Space", 0, 30)
            n = len(w.trace)
            self.pass_time(1500)
            top, own = max(f["y"] for f in g.frames(n)), self.own("jump") ** 2 / 2 / 19.62
            # in full presses a second: up in 30 ms is this fast at least, for someone who looks once a frame
            seen, rate = 0.4 / (0.4 * 30 + w.dt) * 1000, 1000 / o["jump_ms"]
            if not own * (0.25 + 0.75 * min(1, (seen - rate) / (2 * rate))) * 0.97 <= top <= own * 1.03:
                self.fail("then it jumps", top, own, o)
        if o["keys"]:
            if above(g) and not above(g).startswith("move ") and self.all_there():
                self.fail("a line above the keys", above(g))
            if any(k["at"] or k["lit"] for k in keys(g).values()):
                self.fail("the keys on the screen", keys(g))

    def all_there(self):
        """Nothing is missing: every key is on the keyboard's controller. A controller has no keys to miss."""
        return self.device == "stick" or all(self.where.values())

    def notices(self):
        """What the picture says about the keyboard has to be true."""
        g = self.g
        if self.lost():                                     # held through a change of windows, for as long as it stays down
            self.excused = self.w.clock
        if not g.lua.eval("ui_mcm.get('hall_keys/main/keys')") or not self.all_there() or self.w.clock - self.excused < 8000 or self.w.menu:
            return
        said, s = above(g), strings()
        if said and not said.startswith("move "):
            self.fail("a false notice", said, s["st_hall_keys_none"] == said)

    def play(self, steps):
        for i in range(steps):
            action = self.r.choice(self.ACTIONS)
            self.done.append(action.__name__)
            action(self)
            self.pass_time(self.r.choice((0, 20, 60, 150, 300, 900)))
            self.notices()
            if i % 20 == 19:
                self.rest()
        # the end: nothing of the player's may stay changed, whatever is going on
        for _ in range(3):
            self.press()
        self.pass_time(self.r.choice((20, 200)))
        if self.r.random() < 0.5:
            self.done.append("dies")
            self.g.do("W.die()")
        else:
            self.done.append("leaves")
            self.g.do("W.send('actor_on_net_destroy')")
            if self.w.bind.kACCEL[1] > 1000 or self.w.bind.kACCEL[2] > 1000:
                self.fail("the hidden key stays", self.w.bind.kACCEL[1])
        for name in ("crouch", "sprint", "walk", "lookout"):
            if self.w.toggle["g_%s_toggle" % name] != self.own("toggle.g_%s_toggle" % name):
                self.fail("the player's setting", name)


def games(first, count):
    def random_play():
        for seed in range(first, first + count):
            Player(seed).play(STEPS)
    return random_play


def problem(seed):
    try:
        Player(seed).play(STEPS)
    except Exception as e:
        return "%s%s" % ("" if isinstance(e, Failed) else "game %d, %s: " % (seed, type(e).__name__), e)


MUTANTS = {
    "the walking speed isn't given back": (F, "if walk.mine and abs(actor:get_actor_walk_accel() - walk.mine) < 0.001 then", "if false then"),
    "a camera that stops the player is overruled": (F, "    if now == 0 then return end ", "    if now == 0 then now = walk.base or 11.5 end "),
    "the crouch key stays no toggle": (F, "        duck.toggle = nil\n        exec_console_cmd(\"g_crouch_toggle on\")", "        duck.toggle = nil"),
    "the lean's number isn't given back": (F, "        actor:set_actor_lookout_coef(tilt.base)\n", ""),
    "a low crouch out of a light walk": (F, " and now >= duck.wait and duck.held < frame - 1", ""),
    "the eyes stay down after a wind-up": (F, "if duck.base and (leap.dip > 0 or leap.low) then", "if duck.base and leap.dip > 0 then"),
    "the jump speed stays": (F, "if abs(actor:get_actor_jump_speed() - leap.mine) < 0.001 then", "if false then"),
    "the pause goes on": (F, "return riding or device():is_paused()", "return riding"),
    "quiet in the game's menu": (F, "or not_for_player() or has(level", "or has(level"),
    "the hidden key stays bound": (F, "    toggle_back()\n    drop_hidden_key()\nend", "    toggle_back()\nend"),
}

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1].isdigit():
        count, first = int(sys.argv[1]), int(sys.argv[2])
        with ProcessPoolExecutor(max(2, (os.cpu_count() or 4) // 2)) as pool:
            problems = [p for p in pool.map(problem, range(first, first + count), chunksize=5) if p]
        for p in problems[:20]:
            print(p)
        print("%d games, %d with a problem" % (count, len(problems)))
        sys.exit(1 if problems else 0)
    run([games(1, GAMES)], MUTANTS)
