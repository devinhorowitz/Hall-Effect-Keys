-- A pretend game for the tests. The player moves by the engine's own rules (CActor in the Modded Exes'
-- source, 2026.12.21): which keys make which state, when running turns into walking, sprinting or a
-- low crouch, and what speed, lean and eye height come of it. The mod's real scripts run on top, and
-- a pretend keyboard gives letters and controller values the way a Keychron Q6 HE does.
-- pretend_game.py loads it.

local band, bor, bnot, bxor = bit.band, bit.bor, bit.bnot, bit.bxor
local FWD, BACK, LEFT, RIGHT, CROUCH, ACCEL = 1, 2, 4, 8, 16, 32
local CLIMB, SPRINT, LLOOK, RLOOK = 2048, 4096, 8192, 16384
local MOVE, LOOK = 15, 24576
local function has(m, f) return band(m, f) ~= 0 end
local function without(m, f) return band(m, bnot(f)) end

W = {
    now = 5000, dt = 17, started = false,
    toggle = { g_crouch_toggle = true, g_sprint_toggle = true, g_walk_toggle = false, g_lookout_toggle = false },
    wish = 0, real = 0,                                     -- mstate_wishful, mstate_real
    walk_accel = 11.5, run = 2.41, run_back = 1.33, walk_back = 0.61, crouch = 0.45, climb = 0.5, sprint = 2.08, sprint_strafe = 0.8,
    look = 1, box = 0, boxes = {}, eyes = nil, lean = 0, speed = 0,
    zoom = false, tired = false, air = false, ladder = false, ceiling = nil,
    x = 3, z = 4, pitch = 0,                                -- where the player stands; how far they look up
    ini = {}, options = {}, log = {}, console = {}, trace = {}, screen = nil, input_off = false,
    keys = {}, queue = {}, pads = {}, lag = 0, analog = true, no_xinput = false, reads = 0,
}

---------------------------------------------------------------- the player, as CActor moves them

local function set_box(n, offset)
    local function y(what)
        local v = W.ini["ph_box" .. n .. "_" .. what]
        if not v then W.fatal = "no ph_box" .. n .. "_" .. what error("FATAL: " .. W.fatal) end
        return tonumber(v:match("^[^,]+,%s*([^,]+)"))
    end
    local center, size = offset or y("center"), y("size") + 0.025 + (offset or 0)
    W.boxes[n] = { low = center - size, high = center + size }
    W.aabb = W.boxes[n]                                     -- the engine makes a changed box the one in use for the camera
end
local function activate(n)                                  -- ActivateBoxDynamic
    if W.box == n then return true end
    if W.ceiling and W.boxes[n].high > W.ceiling then
        W.aabb = W.boxes[W.box]                             -- a failed try puts the old box back
        return false
    end
    W.box, W.aabb = n, W.boxes[n]
    return true
end
local function accelerated(m)                               -- isActorAccelerated: runs unless something says walk
    local run = not has(m, ACCEL)
    if has(m, CROUCH + CLIMB) then return run end
    return run and not (has(m, LOOK) or W.zoom)
end

local function check_controls(wf)                           -- g_cl_CheckControls
    local x, z = 0, 0
    if has(wf, FWD) then z = z + 1 end
    if has(wf, BACK) then z = z - 1 end
    local side = has(wf, SPRINT) and 0.5 or 1
    if has(wf, LEFT) then x = x - side end
    if has(wf, RIGHT) then x = x + side end
    W.speed = 0
    if W.air then return end
    if not has(W.real, CROUCH) and has(wf, CROUCH) then
        if has(W.real, CLIMB) then
            wf = without(wf, CROUCH)
        elseif activate(accelerated(wf) and 1 or 2) then
            W.real = bor(W.real, CROUCH)
        end
    end
    local keep = MOVE + ACCEL
    if has(W.real, CROUCH) then
        if not accelerated(W.real) and accelerated(wf) and not activate(1) then keep = MOVE end
        if accelerated(W.real) and not accelerated(wf) and activate(2) then W.real = without(W.real, ACCEL) end
    end
    local can_sprint = not W.tired and not W.zoom and not has(W.real, LOOK) and has(wf, FWD)
    if has(wf, SPRINT) and not can_sprint then wf = without(wf, SPRINT) end
    W.real = bor(without(W.real, keep + SPRINT + LOOK), band(wf, keep + SPRINT + LOOK))
    if not has(W.real, FWD) or has(W.real, CROUCH + CLIMB) or not accelerated(wf) then
        W.real = without(W.real, SPRINT)
        if not (has(W.real, CROUCH) and not has(wf, CROUCH)) then W.wish = without(W.wish, SPRINT) end
    end
    local length = math.sqrt(x * x + z * z)
    if not has(W.real, MOVE) or length == 0 then return end
    local scale = W.walk_accel
    if accelerated(W.real) and not W.tired and not W.zoom then
        scale = scale * (has(W.real, BACK) and W.run_back or W.run)
    elseif has(W.real, BACK) then
        scale = scale * W.walk_back
    end
    if has(W.real, CROUCH) then scale = scale * W.crouch end
    if has(W.real, CLIMB) then scale = scale * W.climb end
    if has(W.real, SPRINT) then
        scale = scale * W.sprint
        if has(W.real, LEFT + RIGHT) then scale = scale * W.sprint_strafe end
    end
    W.speed = scale
end

local function validate()                                   -- g_cl_ValidateMState
    if W.ladder then
        W.real = without(bor(W.real, CLIMB), SPRINT)
    else
        W.real = without(W.real, CLIMB)
    end
    if has(W.real, CROUCH) and (not has(W.wish, CROUCH) or has(W.real, CLIMB)) and activate(0) then
        W.real = without(W.real, CROUCH)
    end
    if W.tired and accelerated(W.real) then W.real = bxor(W.real, ACCEL) end
end

local callbacks = {}
local function send(name, ...)
    for _, f in ipairs(callbacks[name] or {}) do f(...) end
end
W.send = send

local function update()                                     -- shedule_Update
    check_controls(W.wish)
    local tilt = has(W.real, LLOOK) and -45 or has(W.real, RLOOK) and 45 or 0
    if has(W.real, LLOOK) and has(W.real, RLOOK) then tilt = 0 end
    W.tilt = tilt * W.look
    W.lean = W.lean + (W.tilt - W.lean) * math.min(1, 0.008 * W.dt)
    W.x, W.z = W.x + W.speed * 0.2 * W.dt / 1000 * 0.6, W.z + W.speed * 0.2 * W.dt / 1000 * 0.8     -- 0.2: made up
    validate()
    W.wish = without(W.wish, MOVE)
    if not W.toggle.g_crouch_toggle then W.wish = without(W.wish, CROUCH) end
    if not W.toggle.g_walk_toggle then W.wish = without(W.wish, ACCEL) end
    if not W.toggle.g_sprint_toggle then W.wish = without(W.wish, SPRINT) end
    if not W.toggle.g_lookout_toggle then W.wish = without(W.wish, LOOK) end
    if not W.started then
        W.started = true
        send("actor_on_first_update")
    end
    send("actor_on_update")
    -- the camera goes to the height of the box in use, a little every frame
    W.eye_goal = tonumber(W.ini.camera_height_factor) * (W.aabb.high - W.aabb.low - 0.05)
    W.eyes = W.eyes and W.eyes + (W.eye_goal - W.eyes) * 0.004 * W.dt or W.eye_goal
end

---------------------------------------------------------------- the keys, as the engine hands them on

ACTIONS = { "kCROUCH", "kACCEL", "kSPRINT_TOGGLE", "kFWD", "kBACK", "kL_STRAFE", "kR_STRAFE", "kL_LOOKOUT", "kR_LOOKOUT", "kUSE" }
key_bindings = {}
for i, name in ipairs(ACTIONS) do key_bindings[name] = i + 4 end
KEYS = { W = 17, S = 31, A = 30, D = 32, Q = 16, E = 18, Ctrl = 29, Shift = 42, X = 45, Up = 200, F = 33, Space = 57 }
W.bind = { kFWD = { 17, 200 }, kBACK = { 31, 0 }, kL_STRAFE = { 30, 0 }, kR_STRAFE = { 32, 0 }, kL_LOOKOUT = { 16, 0 }, kR_LOOKOUT = { 18, 0 },
    kCROUCH = { 29, 0 }, kSPRINT_TOGGLE = { 42, 0 }, kACCEL = { 0, 0 }, kUSE = { 33, 0 } }

function dik_to_bind(dik)
    for _, name in ipairs(ACTIONS) do
        local b = W.bind[name]
        if dik ~= 0 and (b[1] == dik or b[2] == dik) then return key_bindings[name] end
    end
    return 0
end
-- With one argument it is known to work; whether it then looks at the second slot too is not, so the
-- tests try both.
function bind_to_dik(action, ...)
    assert(select("#", ...) == 0, "No matching overload found")
    for name, b in pairs(W.bind) do
        if key_bindings[name] == action then return b[1] ~= 0 and b[1] or W.first_slot_only and 0 or b[2] end
    end
end

local function press(dik)
    if W.input_off then return end
    send("on_key_press", dik)
    if W.menu then return end
    local a = dik_to_bind(dik)
    if a == key_bindings.kSPRINT_TOGGLE and W.toggle.g_sprint_toggle then
        if W.toggle.g_walk_toggle then W.wish = without(W.wish, ACCEL) end
        if W.toggle.g_crouch_toggle then W.wish = without(W.wish, CROUCH) end
        W.wish = bxor(W.wish, SPRINT)
    elseif a == key_bindings.kCROUCH and W.toggle.g_crouch_toggle then W.wish = bxor(W.wish, CROUCH)
    elseif a == key_bindings.kACCEL and W.toggle.g_walk_toggle then W.wish = bxor(W.wish, ACCEL)
    elseif a == key_bindings.kL_LOOKOUT and W.toggle.g_lookout_toggle then W.wish = bxor(without(W.wish, RLOOK), LLOOK)
    elseif a == key_bindings.kR_LOOKOUT and W.toggle.g_lookout_toggle then W.wish = bxor(without(W.wish, LLOOK), RLOOK)
    end
end
local HOLD = { kFWD = FWD, kBACK = BACK, kL_STRAFE = LEFT, kR_STRAFE = RIGHT, kCROUCH = CROUCH, kACCEL = ACCEL,
    kSPRINT_TOGGLE = SPRINT, kL_LOOKOUT = LLOOK, kR_LOOKOUT = RLOOK }
local TOGGLE = { kCROUCH = "g_crouch_toggle", kACCEL = "g_walk_toggle", kSPRINT_TOGGLE = "g_sprint_toggle",
    kL_LOOKOUT = "g_lookout_toggle", kR_LOOKOUT = "g_lookout_toggle" }
local function hold(dik)
    if W.input_off then return end
    send("on_key_hold", dik)
    if W.menu then return end
    for name, bits in pairs(HOLD) do
        if key_bindings[name] == dik_to_bind(dik) and not (TOGGLE[name] and W.toggle[TOGGLE[name]]) then W.wish = bor(W.wish, bits) end
    end
end

---------------------------------------------------------------- the keyboard

-- moves a key to a depth (0 to 1) within so many ms; its letter comes and goes at "point"
function W.move_key(name, depth, ms, point)
    local k = W.keys[name] or { at = 0, letter = false }
    k.goal, k.rate, k.point = depth, math.abs(depth - k.at) / math.max(1, ms or 60), point or 0.12
    W.keys[name] = k
end

-- which control each key is on, as set in the keyboard's software
W.where = { W = "ls_up", S = "ls_down", A = "ls_left", D = "ls_right", Q = "rs_left", E = "rs_right", Ctrl = "lt" }

-- what the keyboard's controller shows: 40 steps of travel, two keys to an axis, a circle for each stick
local function controller()
    local on = {}
    for name, control in pairs(W.where) do
        on[control] = W.analog and math.floor((W.keys[name] and W.keys[name].at or 0) * 40 + 0.001) / 40 or 0
    end
    local function d(control) return on[control] or 0 end
    local function stick(name)
        local left, right, up, down = d(name .. "_left"), d(name .. "_right"), d(name .. "_up"), d(name .. "_down")
        local x, y = right > left and right or -left, up > down and up or -down
        local out = math.sqrt(x * x + y * y)
        if out > 1.008 then x, y = x * 1.102 / out, y * 1.102 / out end
        local function int(v) return math.floor(math.max(-1, math.min(1, v)) * 32767) end
        return int(x), int(y)
    end
    local lx, ly = stick("ls")
    local rx, ry = stick("rs")
    return { lt = math.floor(d("lt") * 255), rt = math.floor(d("rt") * 255), lx = lx, ly = ly, rx = rx, ry = ry }
end

local function input()
    for name, k in pairs(W.keys) do
        local step = k.rate * W.dt
        k.at = math.abs(k.goal - k.at) <= step and k.goal or k.at + (k.goal > k.at and step or -step)
        local letter = k.at >= k.point
        if letter ~= k.letter then
            k.letter = letter
            if letter then press(KEYS[name]) end
        end
    end
    local down = {}
    for name, k in pairs(W.keys) do if k.letter then down[#down + 1] = KEYS[name] end end
    table.sort(down)
    -- lag > 0: the values come that many frames after the letters
    W.pad_log = W.pad_log or {}
    table.insert(W.pad_log, controller())
    if #W.pad_log > 4 then table.remove(W.pad_log, 1) end
    for _, dik in ipairs(down) do hold(dik) end
end

function W.frame()
    W.now = W.now + W.dt
    axr_main.weapon_is_zoomed = W.zoom
    update()
    if W.after_update then W.after_update() end
    W.trace[#W.trace + 1] = { t = W.now, speed = W.speed, real = W.real, box = W.box, eyes = W.eyes, eye_goal = W.eye_goal, tilt = W.tilt,
        lean = W.lean, accel = W.walk_accel }
    input()
end

---------------------------------------------------------------- what scripts see

package.loaded.ffi = {
    cdef = function() end,
    load = function(name)
        if W.no_xinput then error("no " .. name) end
        return { hall_keys_get_state = function(i, st)
            W.reads = W.reads + 1
            local pad = W.pads[i + 1]
            if not pad then return 1167 end
            if pad == "keyboard" then pad = W.pad_log and W.pad_log[math.max(1, #W.pad_log - W.lag)] or controller() end
            for k, v in pairs({ lt = 0, rt = 0, lx = 0, ly = 0, rx = 0, ry = 0 }) do st.pad[k] = pad[k] or v end
            return 0
        end }
    end,
    new = function() return { packet = 0, pad = {} } end,
}

function time_global() return W.now end
function bit_and(a, b) return band(a, b) end
function printf(fmt, ...)
    local args, i = { ... }, 0
    W.log[#W.log + 1] = (fmt:gsub("%%s", function() i = i + 1 return tostring(args[i]) end))
end
function RegisterScriptCallback(name, f)
    callbacks[name] = callbacks[name] or {}
    table.insert(callbacks[name], f)
end
function get_console_cmd(kind, name)
    assert(kind == 1 and W.toggle[name] ~= nil, "unknown console variable " .. tostring(name))
    return W.toggle[name]
end
function exec_console_cmd(cmd)
    W.console[#W.console + 1] = cmd
    local verb, action, key = cmd:match("^(%S+) (%S+) ?(%S*)$")
    assert(action == "accel", cmd)
    if verb == "bind" then W.bind.kACCEL[1] = 1000 + assert(tonumber(key:match("^kCUSTOM(%d%d?)$")), "unknown key " .. key)
    elseif verb == "unbind" then W.bind.kACCEL[1] = 0
    else error("unknown command " .. cmd) end
end
level = {
    actor_moving_state = function() return W.real end,
    hold_action = function(dik) hold(dik) end,
}
local function vec(x, y, z)
    return { x = x or 0, y = y or 0, z = z or 0, set = function(self, a, b, c) self.x, self.y, self.z = a, b, c return self end }
end
vector = vec
function ray_pick()
    local r = {}
    function r:set_flags(f) self.flags = f end
    function r:set_range(v) self.range = v end
    function r:set_position(v) self.y = v.y end
    function r:set_direction(v) assert(v.x == 0 and v.y == 1 and v.z == 0) end
    function r:query()
        assert(self.flags == 2)
        self.d = W.ceiling and W.ceiling + 10 - self.y          -- the player stands 10 m up
        return self.d ~= nil and self.d >= 0 and self.d <= self.range
    end
    function r:get_distance() return self.d end
    return r
end
function system_ini()
    return {
        line_exist = function(_, section, key) return section == "actor" and W.ini[key] ~= nil end,
        r_string = function(_, _, key) return assert(W.ini[key], "FATAL: no line " .. key) end,
        r_float = function(_, _, key) return tonumber((assert(W.ini[key], "FATAL: no line " .. key))) end,
    }
end
function device()                                           -- the camera: it tilts by a quarter of the lean (cam_Update)
    local tilt, up = math.rad(W.lean / 4), W.pitch
    return { cam_pos = vec(W.x, 10 + (W.eyes or 0), W.z), cam_dir = vec(0, math.sin(up), math.cos(up)),
        cam_right = vec(math.cos(tilt), math.sin(tilt) * math.cos(up), -math.sin(tilt) * math.sin(up)) }
end
axr_main = { weapon_is_zoomed = false }
actor_menu = { set_msg = function(kind, text, seconds) assert(kind == 1 and seconds < 1) W.screen = text end }
game = { translate_string = function(id) return W.strings[id] or id end }
db = { actor = {
    position = function() return vec(W.x, 10, W.z) end,
    get_actor_walk_accel = function() return W.walk_accel end,
    set_actor_walk_accel = function(_, v) W.walk_accel = v end,
    get_actor_run_coef = function() return W.run end,
    get_actor_lookout_coef = function() return W.look end,
    set_actor_lookout_coef = function(_, v) W.look = v end,
    set_actor_box_y_offset = function(_, n, offset) set_box(n, offset) end,
} }

-- MCM: the options' defaults come from the scripts' own pages; W.options has what the player changed
W.defs = {}
ui_mcm = { get = function(path)
    assert(W.defs[path] ~= nil, "no such option: " .. path)
    local v = W.options[path]
    if v == nil then return W.defs[path] end
    return v
end }

function W.load(name, source)
    local env = setmetatable({}, { __index = _G })
    _G[name] = env
    setfenv(assert(loadstring(source, name .. ".script")), env)()
    return env
end

function W.begin(names)
    for n = 0, 2 do set_box(n) end
    W.aabb = W.boxes[0]
    for _, name in ipairs(names) do
        local page, collection = nil, nil
        if _G[name].on_mcm_load then page, collection = _G[name].on_mcm_load() end
        for _, o in ipairs(page and page.gr or {}) do
            if o.def ~= nil then W.defs[collection .. "/" .. page.id .. "/" .. o.id] = o.def end
        end
    end
    for _, name in ipairs(names) do
        if _G[name].on_game_start then _G[name].on_game_start() end
    end
end
